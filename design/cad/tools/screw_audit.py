"""screw_audit.py — 기체 전체 나사 점검 도구

읽는 것
  out/manifest.json            parts.<name>.hardware_detail[] 중 kind == "screw"
  out/hw/*.json, out/*hardware*.json (선택)   모듈별 하드웨어 로그.
        형식: [{"part":..., "kind":"screw", "pos":[x,y,z], "axis"|"dir":[..], "screw_len":12, ...}, ...]
        또는 {"screws":[...]} / {"items":[...]}

나사 기록 규약 (모든 모듈 공통, cadlib.HwLog.add("screw", pos, direction, **spec))
  id            고유 이름 (없으면 "<part>#<n>" 으로 자동)
  pos           [x,y,z] 기체 좌표, 나사 구멍 입구(카운터보어 입구 = 겉면) 점
  dir / axis    단위 벡터, 머리 → 부품 안쪽 (나사가 들어가는 방향). cadlib.clearance_hole 의 direction 과 같음
  screw_len     공칭 나사 길이 mm — 8, 12, 20 중 하나 (필수). "length" 는 통과 구멍 길이라서 나사 길이로 쓰지 않음
  head_surface  머리 카운터보어가 있는 면 이름 (예 "lower", "side", "upper", "front") (권장)
  counterbore   [Ø, 깊이] 또는 None

점검 항목
  위반(violation): 나사 길이가 {8,12,20} 이 아님 / 길이·위치·축 정보 없음 / 축이 단위벡터 아님
  경고(warning) : screw_len 필드 없이 라벨에서 길이를 읽음 / head_surface 없음 /
                  카운터보어 없음(머리 돌출) / 축선 위에 맞는 M3 인서트가 없음 / 인서트 물림 < 3 mm / 인서트 바닥(6.7)보다 깊게 들어감

rev3.8 기대 목록 (tools/rev38_expect.py, 계획서 B-4 · C-5)
  걸쇠 부착 나사 8 (fus_common.latch_sites), 해치 자체 나사 0 (hatch_screws legacy=False), BOND=True 이면 fus-lap-* 0,
  꼬리 포드 4 · 수평판 이음 8 (iface_tail). 그 부분이 manifest 에 rev3.8 로 빌드됐을 때만 빠짐·남음을 위반으로 셈 (빌드 전은 pending).
  걸쇠 나사 (id latch_*) 는 머리가 구입 걸쇠 판 위 → '카운터보어 없음' 경고 대신 예외 목록 (REQUIREMENTS 14행 CR-H2) 으로 따로 셈.

사용
  python tools/screw_audit.py                 # 표 출력 + out/screw_audit.json + out/img/tool-screw_map.png
  python tools/screw_audit.py --no-png --strict   # 위반이 있으면 종료코드 1
  python tools/screw_audit.py --access         # + 드라이버 경로 검사: 머리 입구에서 바깥(-axis)으로 80 mm,
                                               #   Ø4 원통(광선 7개)이 다른 부품·자기 부품·카본 참조에 막히면 위반
  python tools/screw_audit.py --manifest other.json --out other_audit.json
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.dirname(HERE)
OUT = os.path.join(CAD, "out")

sys.path.insert(0, HERE)
import rev38_expect as _RX   # noqa: E402

ALLOWED = (8, 12, 20)
INSERT_DEPTH = 6.7
MIN_ENGAGE = 3.0            # 인서트 나사산 최소 물림
LABEL_RE = re.compile(r"M3\s*[x×X\*]\s*(\d+(?:\.\d+)?)")
LEN_KEYS = ("screw_len", "screw_length", "nominal_len", "nominal_length", "L_nom")
SURF_KEYS = ("head_surface", "cb_surface", "head_face", "surface")


# ------------------------------------------------------------------ 벡터
def _v(a):
    return [float(x) for x in a]


def _sub(a, b):
    return [a[i] - b[i] for i in range(3)]


def _add(a, b):
    return [a[i] + b[i] for i in range(3)]


def _mul(a, s):
    return [x * s for x in a]


def _dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def _norm(a):
    return math.sqrt(_dot(a, a))


def _unit(a):
    n = _norm(a)
    return [x / n for x in a] if n > 1e-12 else a


# ------------------------------------------------------------------ 읽기
def _derive_surface(axis):
    """머리 쪽 바깥 법선 = -axis 로 면 분류"""
    o = _mul(axis, -1)
    ax = max(range(3), key=lambda i: abs(o[i]))
    if abs(o[ax]) < 0.7:
        tag = "oblique"
    else:
        tag = {(0, 1): "rear", (0, -1): "front", (1, 1): "side+Y", (1, -1): "side-Y",
               (2, 1): "upper", (2, -1): "lower"}[(ax, 1 if o[ax] > 0 else -1)]
    return tag


def _nominal_len(h):
    for k in LEN_KEYS:
        if h.get(k) is not None:
            try:
                return float(h[k]), k
            except (TypeError, ValueError):
                pass
    m = LABEL_RE.search(str(h.get("label") or ""))
    if m:
        return float(m.group(1)), "label"
    return None, None


def load_records(manifest_path, extra_globs=None):
    """→ (screws, inserts, sources). 부품 이름이 '_' 로 시작하면(자체시험용) 제외."""
    screws, inserts, sources = [], [], []
    man = json.load(open(manifest_path, encoding="utf-8"))
    sources.append(os.path.relpath(manifest_path, CAD))
    for pname, e in man.get("parts", {}).items():
        if pname.startswith("_"):
            continue
        n = 0
        for h in e.get("hardware_detail", []) or []:
            k = h.get("kind")
            if k == "screw":
                n += 1
                screws.append(dict(h, part=pname, _src="manifest", _idx=n))
            elif k == "insert":
                inserts.append(dict(h, part=pname))
    pats = extra_globs if extra_globs is not None else [os.path.join(OUT, "hw", "*.json"),
                                                         os.path.join(OUT, "*hardware*.json")]
    for pat in pats:
        for f in sorted(glob.glob(pat)):
            try:
                d = json.load(open(f, encoding="utf-8"))
            except Exception as ex:   # noqa: BLE001
                print(f"[경고] {f} 읽기 실패: {ex}", file=sys.stderr)
                continue
            items = d if isinstance(d, list) else (d.get("screws") or d.get("items") or [])
            sources.append(os.path.relpath(f, CAD))
            for i, h in enumerate(items, 1):
                if not isinstance(h, dict):
                    continue
                k = h.get("kind", "screw")
                if k == "screw":
                    screws.append(dict(h, part=h.get("part", os.path.basename(f)), _src=os.path.basename(f), _idx=i))
                elif k == "insert":
                    inserts.append(dict(h, part=h.get("part", os.path.basename(f))))
    return screws, inserts, sources


# ------------------------------------------------------------------ 인서트 짝 찾기
def match_insert(pos, axis, seat_t, L, inserts):
    """나사 축선 위 인서트 (같은 방향, 축선 거리 < 0.6). 반환 (insert, 물림 mm, 인서트 입구 거리 t)"""
    best = None
    for ins in inserts:
        try:
            ip, idir = _v(ins["pos"]), _unit(_v(ins["dir"]))
        except (KeyError, TypeError):
            continue
        if ins.get("reverse"):
            # rev3.5: 반대쪽(붐 홈 쪽)에서 눌러 넣은 인서트 — 나사가 인서트 뒤끝으로 들어가 관통 (다리 엘보 강철 나사 핀).
            # 나사 쪽에서 본 입구 = 인서트 바닥 (pos + dir × depth), 방향 반대. 뒤가 열려 있어 '바닥보다 깊게' 경고는 아래에서 뺌.
            dep = float(ins.get("depth") or INSERT_DEPTH)
            ip, idir = _add(ip, _mul(idir, dep)), _mul(idir, -1.0)
        if _dot(idir, axis) < 0.98:
            continue
        r = _sub(ip, pos)
        t = _dot(r, axis)
        lat = _norm(_sub(r, _mul(axis, t)))
        if lat > 0.6 or t < -1.0 or t > seat_t + L + 5:
            continue
        if best is None or t < best[2]:
            depth = float(ins.get("depth") or INSERT_DEPTH)
            tip = seat_t + L
            engage = min(tip - t, depth)
            best = (ins, engage, t, tip - t, depth)
    return best


# ------------------------------------------------------------------ 감사
def audit(screws, inserts, meshes=None):
    rows, viol, warn = [], [], []
    seen = []      # 같은 나사가 두 부품에 기록된 경우 합치기
    # 길이가 적힌 기록을 먼저 → 길이 없는 '통과 구멍' 기록(조여지는 다른 부품)은 같은 축선의 나사에 합쳐짐
    screws = sorted(screws, key=lambda h: _nominal_len(h)[0] is None)
    for h in screws:
        sid = h.get("id") or f"{h['part']}#{h['_idx']}"
        errs, warns = [], []
        pos = h.get("pos")
        axis = h.get("axis") or h.get("dir")
        if not (isinstance(pos, (list, tuple)) and len(pos) == 3):
            errs.append("위치(pos) 없음")
            pos = None
        else:
            pos = _v(pos)
        if not (isinstance(axis, (list, tuple)) and len(axis) == 3):
            errs.append("축(axis/dir) 없음")
            axis = None
        else:
            axis = _v(axis)
            if abs(_norm(axis) - 1) > 0.01:
                errs.append(f"축이 단위벡터 아님 |a|={_norm(axis):.3f}")
            axis = _unit(axis)
        L, Lsrc = _nominal_len(h)
        if L is None:
            errs.append("나사 길이 정보 없음 (screw_len 필드도 라벨 M3xN 도 없음)")
        else:
            if Lsrc == "label":
                warns.append("screw_len 필드 없음 — 라벨에서 길이 읽음")
            if not any(abs(L - a) < 1e-6 for a in ALLOWED):
                errs.append(f"허용 외 길이 M3x{L:g} (허용 8/12/20)")
        surf = next((h[k] for k in SURF_KEYS if h.get(k)), None)
        surf_src = "field" if surf else None
        if axis is not None and not surf:
            surf = _derive_surface(axis)
            surf_src = "derived"
            warns.append("head_surface 필드 없음 — 축에서 추정")
        cb = h.get("counterbore")
        if not cb:
            warns.append("카운터보어 없음 — 머리가 겉면 위로 돌출될 수 있음 (항목 I)")
        cb_depth = float(cb[1]) if isinstance(cb, (list, tuple)) and len(cb) == 2 else 0.0

        # 중복 (같은 위치·같은 축) → 하나의 물리 나사
        dup = None
        if pos is not None and axis is not None:
            for r0 in seen:
                if _dot(r0["axis"], axis) <= 0.98:
                    continue
                rr = _sub(pos, r0["pos"])
                along = _dot(rr, r0["axis"])
                lat = _norm(_sub(rr, _mul(r0["axis"], along)))
                if _norm(rr) < 1.0 or (L is None and lat < 0.6 and -2.0 < along < (r0["length"] or 0) + 30):
                    dup = r0
                    break
        if dup is not None:
            dup["also_logged_in"].append(h["part"])
            continue

        ins_part, engage, bottom = None, None, None
        if pos is not None and axis is not None and L is not None:
            m = match_insert(pos, axis, cb_depth, L, inserts)
            if m is None:
                warns.append("축선 위 짝 인서트 없음 (모터 나사산·너트·외부 부품이면 무시)")
            else:
                ins, engage, t_ins, reach, depth = m
                ins_part = ins["part"]
                if reach < MIN_ENGAGE:
                    warns.append(f"인서트 물림 {reach:.1f} mm < {MIN_ENGAGE} (나사가 짧음)")
                if reach > depth + 0.3 and not ins.get("reverse"):
                    warns.append(f"나사 끝이 인서트 바닥보다 {reach - depth:.1f} mm 더 들어감 (뒤가 막혔으면 길이 줄일 것)")
                bottom = round(reach, 2)
        row = {
            "id": sid, "part": h["part"], "source": h["_src"], "label": h.get("label"),
            "pos": [round(x, 2) for x in pos] if pos else None,
            "axis": [round(x, 4) for x in axis] if axis else None,
            "length": L, "length_src": Lsrc, "head_surface": surf, "head_surface_src": surf_src,
            "counterbore": cb, "hole_length": h.get("length"),
            "insert_part": ins_part, "insert_reach_mm": bottom,
            "engagement_mm": round(engage, 2) if engage is not None else None,
            "also_logged_in": [], "violations": errs, "warnings": warns, "ok": not errs,
        }
        if pos is not None and axis is not None:
            seen.append(row)
        rows.append(row)
        viol += [f"{sid}: {e}" for e in errs]
        warn += [f"{sid}: {w}" for w in warns]
    # rev3.8: 걸쇠 부착 나사는 머리가 구입 걸쇠 판 위 (REQUIREMENTS 14행 돌출 예외, CR-H2) → 카운터보어 경고를 예외 목록으로 옮김
    exceptions = []
    for r in rows:
        if str(r["id"]).startswith("latch_") or str(r.get("head_surface") or "").startswith("latch_"):
            keep = [w for w in r["warnings"] if not w.startswith("카운터보어 없음")]
            if len(keep) != len(r["warnings"]):
                r["exception"] = _RX.LATCH_EXCEPTION
                exceptions.append(f"{r['id']}: {_RX.LATCH_EXCEPTION}")
                warn = [w for w in warn if not (w.startswith(f"{r['id']}: ") and "카운터보어 없음" in w)]
            r["warnings"] = keep
    if meshes:
        access_check(rows, meshes)
        for r in rows:
            viol += [f"{r['id']}: {e}" for e in r["violations"] if e.startswith("드라이버 경로")]
    cnt = Counter(("M3x%g" % r["length"]) if r["length"] is not None else "unknown" for r in rows)
    per_part = defaultdict(Counter)
    for r in rows:
        per_part[r["part"]]["M3x%g" % r["length"] if r["length"] is not None else "unknown"] += 1
    return {
        "allowed_lengths": list(ALLOWED),
        "n_screws": len(rows),
        "counts_by_length": dict(sorted(cnt.items(), key=lambda kv: (len(kv[0]), kv[0]))),
        "counts_by_part": {k: dict(v) for k, v in sorted(per_part.items())},
        "n_violations": len(viol), "n_warnings": len(warn),
        "violations": viol, "warnings": warn,
        "n_exceptions": len(exceptions), "exceptions": exceptions,
        "ok": not viol,
        "screws": rows,
    }


# ------------------------------------------------------------------ 드라이버 접근 (선택, --access)
ACCESS_LEN = 80.0           # 항목 A: 바깥에서 곧게 ≥ 80 mm
DRIVER_R = 2.0              # 드라이버 축 반지름 (Ø4 대략) — 중심 + 둘레 6 광선
_ORI_RE = re.compile(r"(Rotation|Location):\s*\(position=\(([^)]*)\),\s*orientation=\(([^)]*)\)\)")


def _read_stl(path):
    import numpy as np
    b = open(path, "rb").read()
    n = int.from_bytes(b[80:84], "little")
    if 84 + 50 * n == len(b):
        d = np.frombuffer(b, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
        return d["v"].astype(float)
    vs = [list(map(float, ln.split()[1:4])) for ln in b.decode("ascii", "ignore").splitlines() if ln.strip().startswith("vertex")]
    return np.array(vs, float).reshape(-1, 3, 3)


def _print_rot(orientation, rz):
    """export_part 의 출력 회전 행렬 (3x3) — cadlib.orient 와 같은 순서 Rot(0,0,rz) * loc"""
    import numpy as np
    from build123d import Location, Rot, Rotation
    o = str(orientation)
    m = _ORI_RE.match(o)
    if m:
        pos = tuple(float(x) for x in m.group(2).split(","))
        ang = tuple(float(x) for x in m.group(3).split(","))
        loc = Rotation(*ang) if m.group(1) == "Rotation" else Location(pos, ang)
    else:
        loc = {"Z": Rot(0, 0, 0), "X": Rot(0, -90, 0), "Y": Rot(90, 0, 0)}.get(o.upper())
        try:                                    # cadlib 정의가 있으면 그것을 씀
            sys.path.insert(0, CAD)
            import cadlib
            loc = cadlib._ORIENT[o.upper()]
        except Exception:   # noqa: BLE001
            pass
    t = (Rot(0, 0, float(rz or 0)) * loc).wrapped.Transformation()
    return np.array([[t.Value(i, j) for j in (1, 2, 3)] for i in (1, 2, 3)])


def load_datum_meshes(man, out_dir=OUT, with_refs=True):
    """출력 STL(출력 방향) → 기체 좌표 삼각형. 이동량은 bbox_datum 에 맞춤. 참조(카본·붐)는 STEP 테셀레이션."""
    import numpy as np
    meshes, notes = {}, []
    for name, e in man.get("parts", {}).items():
        if name.startswith("_") or not e.get("stl"):
            continue
        p = os.path.join(out_dir, e["stl"])
        if not os.path.exists(p):
            notes.append(f"{name}: STL 없음")
            continue
        tri = _read_stl(p)
        R = _print_rot(e.get("orientation", "Z"), e.get("rz", 0))
        v = tri.reshape(-1, 3) @ R          # R^T · v  (행벡터)
        bd = e["bbox_datum"]
        v = v + (np.array(bd["min"]) - v.min(0))
        err = float(np.abs((v.max(0) - v.min(0)) - np.array(bd["size"])).max())
        if err > 1.0:
            notes.append(f"{name}: 출력→기체 좌표 복원 오차 {err:.1f} mm (방향 해석 확인)")
        meshes[name] = v.reshape(-1, 3, 3)
    if with_refs:
        try:
            from build123d import import_step
            for name, e in man.get("refs", {}).items():
                p = os.path.join(out_dir, e.get("step", ""))
                if not os.path.exists(p):
                    continue
                s = import_step(p)
                vs, fs = s.tessellate(0.2, 0.3)
                V = np.array([[q.X, q.Y, q.Z] for q in vs])
                meshes["ref:" + name] = V[np.array(fs)]
        except Exception as ex:   # noqa: BLE001
            notes.append(f"참조 STEP 읽기 실패: {ex}")
    return meshes, notes


def _ray_hits(o, d, tri, tmax):
    """Möller–Trumbore, 가장 가까운 t (없으면 None)"""
    import numpy as np
    v0, e1, e2 = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    p = np.cross(d, e2)
    det = (e1 * p).sum(1)
    ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1.0 / np.where(ok, det, 1), 0)
    s = o - v0
    u = (s * p).sum(1) * inv
    q = np.cross(s, e1)
    v = (q * d).sum(1) * inv
    t = (e2 * q).sum(1) * inv
    h = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (t < tmax)
    return float(t[h].min()) if h.any() else None


def access_check(rows, meshes, length=ACCESS_LEN, r=DRIVER_R, start=0.3):
    """각 나사: 머리 입구에서 -axis 방향 length 만큼 원통(반지름 r) 경로가 비었는지."""
    import numpy as np
    boxes = {k: (m.reshape(-1, 3).min(0), m.reshape(-1, 3).max(0)) for k, m in meshes.items()}
    for row in rows:
        if not (row["pos"] and row["axis"]):
            continue
        a = np.array(row["axis"], float)
        d = -a / np.linalg.norm(a)
        p0 = np.array(row["pos"], float) + d * start
        u = np.cross(d, [1, 0, 0] if abs(d[0]) < 0.9 else [0, 1, 0])
        u /= np.linalg.norm(u)
        w = np.cross(d, u)
        origins = [p0] + [p0 + r * (math.cos(k * math.pi / 3) * u + math.sin(k * math.pi / 3) * w) for k in range(6)]
        seg_lo = np.minimum(p0, p0 + d * length) - r - 0.5
        seg_hi = np.maximum(p0, p0 + d * length) + r + 0.5
        best, who = None, None
        for k, m in meshes.items():
            lo, hi = boxes[k]
            if (hi < seg_lo).any() or (lo > seg_hi).any():
                continue
            c = m.reshape(-1, 3, 3)
            tl, th = c.min(1), c.max(1)
            sel = ~((th < seg_lo).any(1) | (tl > seg_hi).any(1))
            if not sel.any():
                continue
            tri = c[sel]
            for o in origins:
                t = _ray_hits(o, d, tri, length)
                if t is not None and (best is None or t < best):
                    best, who = t, k
        clear = length if best is None else round(best + start, 1)
        row["access_clear_mm"] = clear
        row["access_blocker"] = who
        if best is not None and who.startswith("ref:") and best < 12:
            row["warnings"].append(f"드라이버 축선에 구입품 {who[4:]} ({clear:.0f} mm) — 나사가 이 부품을 조이는 것이면 정상, 직접 확인")
        elif best is not None:
            msg = f"드라이버 경로 막힘: {clear:.0f} mm 에서 {who} (필요 ≥ {length:.0f} mm, 바깥에서 곧게)"
            row["violations"].append(msg)
            row["ok"] = False


# ------------------------------------------------------------------ 출력
def print_table(rep, file=sys.stdout):
    hdr = f"{'id':28s} {'part':22s} {'pos (x,y,z)':26s} {'axis':20s} {'L':>4s} {'head':10s} {'insert→':18s} {'eng':>5s} {'drv':>4s}  상태"
    print(hdr, file=file)
    print("-" * len(hdr), file=file)
    for r in rep["screws"]:
        p = "(%7.1f,%7.1f,%6.1f)" % tuple(r["pos"]) if r["pos"] else "-"
        a = "(%5.2f,%5.2f,%5.2f)" % tuple(r["axis"]) if r["axis"] else "-"
        L = "%g" % r["length"] if r["length"] is not None else "?"
        st = "위반: " + "; ".join(r["violations"]) if r["violations"] else ("경고 %d" % len(r["warnings"]) if r["warnings"] else "OK")
        eng = "%.1f" % r["engagement_mm"] if r["engagement_mm"] is not None else "-"
        drv = "%.0f" % r["access_clear_mm"] if r.get("access_clear_mm") is not None else "-"
        print(f"{r['id'][:28]:28s} {r['part'][:22]:22s} {p:26s} {a:20s} {L:>4s} {str(r['head_surface'])[:10]:10s} "
              f"{str(r['insert_part'] or '-')[:18]:18s} {eng:>5s} {drv:>4s}  {st}", file=file)
    print(file=file)
    print(f"나사 총 {rep['n_screws']} 개   길이별: " + ", ".join(f"{k} ×{v}" for k, v in rep["counts_by_length"].items()), file=file)
    print(f"위반 {rep['n_violations']} 건, 경고 {rep['n_warnings']} 건  →  {'통과' if rep['ok'] else '불합격'}", file=file)
    bad = Counter(re.sub(r"M3x[\d.]+", "M3xN", v.split(": ", 1)[1]) for v in rep["violations"])
    for k, v in bad.most_common():
        print(f"  위반 유형 ×{v}: {k}", file=file)
    wk = Counter(w.split(": ", 1)[1].split(" (")[0].split(" — ")[0] for w in rep["warnings"])
    for k, v in wk.most_common():
        print(f"  경고 유형 ×{v}: {k}", file=file)


def render_png(rep, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for fn in ("Malgun Gothic", "NanumGothic", "AppleGothic"):
        if any(f.name == fn for f in font_manager.fontManager.ttflist):
            plt.rcParams["font.family"] = fn
            break
    plt.rcParams["axes.unicode_minus"] = False
    col = {8: "#2a9d8f", 12: "#e9c46a", 20: "#264653"}
    fig, axs = plt.subplots(1, 2, figsize=(16, 7.5), gridspec_kw={"width_ratios": [1.15, 1]})
    views = [(0, 1, "위에서 본 나사 위치 (X 앞→뒤, Y 좌우)", "X [mm]", "Y [mm]"),
             (0, 2, "옆에서 본 나사 위치 (X, Z)", "X [mm]", "Z [mm]")]
    for ax, (i, j, title, xl, yl) in zip(axs, views):
        for r in rep["screws"]:
            if not r["pos"]:
                continue
            L = r["length"]
            bad = bool(r["violations"])
            c = "#d62828" if bad else col.get(int(L) if L else -1, "#888")
            x, y = r["pos"][i], r["pos"][j]
            ax.scatter([x], [y], s=40 if not bad else 60, c=c, marker="x" if bad else "o", zorder=3,
                       edgecolors="none" if not bad else None)
            if r["axis"]:
                # 머리 쪽(-axis)으로 짧은 선 = 드라이버가 들어오는 방향
                ax.plot([x, x - r["axis"][i] * 25], [y, y - r["axis"][j] * 25], c=c, lw=0.8, alpha=0.7, zorder=2)
        ax.set_title(title)
        ax.set_xlabel(xl)
        ax.set_ylabel(yl)
        ax.set_aspect("equal", adjustable="datalim")
        ax.grid(alpha=0.3)
    from matplotlib.lines import Line2D
    h = [Line2D([], [], marker="o", ls="", c=col[k], label=f"M3x{k}  ×{rep['counts_by_length'].get(f'M3x{k}', 0)}") for k in ALLOWED]
    nbad = sum(1 for r in rep["screws"] if r["violations"])
    h.append(Line2D([], [], marker="x", ls="", c="#d62828", label=f"위반 (허용 외 길이·정보 없음) ×{nbad}"))
    h.append(Line2D([], [], c="#555", lw=0.8, label="선 = 드라이버 접근 방향(머리 쪽)"))
    fig.legend(handles=h, loc="lower center", ncol=5, frameon=False)
    fig.suptitle(f"나사 점검: 총 {rep['n_screws']}개, 위반 {rep['n_violations']}건, 경고 {rep['n_warnings']}건 — "
                 f"{'통과' if rep['ok'] else '불합격'}", fontsize=14)
    fig.tight_layout(rect=(0, 0.06, 1, 0.95))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, dpi=110)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(description="M3 나사 점검 (길이 8/12/20만 허용)")
    ap.add_argument("--manifest", default=os.path.join(OUT, "manifest.json"))
    ap.add_argument("--hw", action="append", help="추가 하드웨어 로그 glob (여러 번 가능)")
    ap.add_argument("--out", default=os.path.join(OUT, "screw_audit.json"))
    ap.add_argument("--png", default=os.path.join(OUT, "img", "tool-screw_map.png"))
    ap.add_argument("--no-png", action="store_true")
    ap.add_argument("--access", action="store_true", help="STL 로 드라이버 접근 경로(≥80 mm) 검사 (느림)")
    ap.add_argument("--no-refs", action="store_true", help="--access 때 카본·붐 참조 STEP 제외")
    ap.add_argument("--quiet", action="store_true", help="표 없이 요약만")
    ap.add_argument("--strict", action="store_true", help="위반 있으면 종료코드 1")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:   # noqa: BLE001
        pass
    screws, inserts, sources = load_records(a.manifest, a.hw)
    meshes, notes = None, []
    if a.access:
        man = json.load(open(a.manifest, encoding="utf-8"))
        meshes, notes = load_datum_meshes(man, os.path.dirname(os.path.abspath(a.manifest)), with_refs=not a.no_refs)
        for n_ in notes:
            print("[접근검사] " + n_, file=sys.stderr)
    rep = audit(screws, inserts, meshes)
    rep["access_check"] = ({"done": True, "length_mm": ACCESS_LEN, "driver_r_mm": DRIVER_R,
                            "n_meshes": len(meshes), "notes": notes} if meshes else {"done": False})
    rep["sources"] = sources
    rep["n_inserts_seen"] = len(inserts)
    # rev3.8 기대 목록 (걸쇠·해치·접착·꼬리) — 빌드된 부분만 판정
    man_parts = list(json.load(open(a.manifest, encoding="utf-8")).get("parts", {}))
    rx = _RX.check(screws, man_parts)
    rep["rev38"] = rx
    if rx["violations"]:
        rep["violations"] += rx["violations"]
        rep["n_violations"] = len(rep["violations"])
        rep["ok"] = False
    rep["argv"] = sys.argv[1:] if argv is None else list(argv)
    rep["manifest"] = os.path.abspath(a.manifest)
    if a.quiet:
        print(f"나사 {rep['n_screws']}개 {rep['counts_by_length']} 위반 {rep['n_violations']} 경고 {rep['n_warnings']}")
    else:
        print_table(rep)
    for ln in _RX.summary_lines(rx):
        print(ln)
    for p_ in rx["pending"]:
        print("  대기: " + p_)
    if rep["n_exceptions"]:
        print(f"  걸쇠 돌출 예외 {rep['n_exceptions']}개 (REQUIREMENTS 14행)")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=1)
    print(f"→ {a.out}")
    if not a.no_png:
        render_png(rep, a.png)
        print(f"→ {a.png}")
    return 1 if (a.strict and not rep["ok"]) else 0


if __name__ == "__main__":
    sys.exit(main())
