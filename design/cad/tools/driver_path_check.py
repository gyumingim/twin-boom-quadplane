"""driver_path_check.py — 나사 드라이버 접근 경로 점검 (기체 전체 조립 기준)

무엇을 보나
  manifest 의 모든 나사 (parts.<name>.hardware_detail[] kind=="screw", 그리고 out/hw/*.json) 에 대해
  1) 드라이버 경로: 머리 위치 pos 에서 바깥쪽(-axis)으로 길이 80 mm, 지름 Ø6 원기둥을 만들어
     조립된 다른 모든 파트 + 카본/구입품 참조와 교차 부피를 잼 (bbox 로 먼저 거름).
     자기 파트(머리가 앉는 파트)는 Ø5.6 원기둥으로 잼 (Ø6 카운터보어 벽과 맞닿는 것은 막힘이 아님).
     교차 부피 > 0.05 mm³ 이면 '막힘'.
  2) 머리 자리(카운터보어)가 바깥면인가:
     - 축선 위 반직선(-axis, 3000 mm)이 조립품 어디에도 안 닿으면 '바깥 (열린 하늘)'.
     - 80 mm 안은 비었지만 그 너머에서 다른 파트에 닿으면 '바깥 (먼 곳에 파트)' — 정보.
     - 자기 파트 겉면에서 머리 자리까지 깊이(recess) 를 재서, 카운터보어 없이 바깥면이면
       '머리 돌출' 경고, recess > 3.2 + 0.5 이면 '깊은 머리 자리' 정보.
  3) 기록 규약 확인: 축 단위벡터, 나사 길이 8/12/20, head_surface 기록 여부.

기록 규약 (cadlib.HwLog.add("screw", pos, dir, ...))
  pos  = 나사 구멍 입구 (카운터보어 입구 = 겉면) 또는 머리 자리, 기체 좌표
  dir  = 단위벡터, 머리 → 부품 안쪽.  드라이버는 -dir 쪽에서 들어옴.
  screw_len = 8 | 12 | 20,  head_surface = "lower"/"side"/... ,  counterbore = [6.0, 3.2]

국부 좌표 파트 (meta.local_coords, 예: 조종 혼) 는 조립 위치를 몰라서 '건너뜀' 으로 보고.

rev3.8 (계획서 B-4 · C-5)
  - 기대 목록 tools/rev38_expect.py (screw_audit 와 같음): 걸쇠 부착 나사 8, 해치 나사 0, BOND 이면 fus-lap 0, 꼬리 포드·수평판 이음.
    빌드된 부분만 판정 (빌드 전 = pending). 빠짐·남음은 '기록오류' 와 같이 불합격.
  - 걸쇠 나사 (id latch_*): 머리가 구입 걸쇠 판 위 (걸쇠 몸체는 CAD 에 없음 → 경로는 레버를 연 상태로 봄).
    '카운터보어 없음 — 돌출' 메모는 n_head_protrudes 에서 빼고 n_latch_exception 으로 따로 셈 (REQUIREMENTS 14행 CR-H2).

사용
  python tools/driver_path_check.py                  # 표 + out/driver_path_check.json + out/img/tool-path_*.png
  python tools/driver_path_check.py --no-png --strict  # 막힌 나사가 있으면 종료코드 1
  python tools/driver_path_check.py --only fus_       # 이름이 fus_ 로 시작하는 파트의 나사만
  python tools/driver_path_check.py --render-only     # out/driver_path_check.json 으로 그림만 다시
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAD = HERE.parent
OUT = CAD / "out"
sys.path.insert(0, str(CAD))
sys.path.insert(0, str(HERE))

PATH_LEN = 80.0          # 드라이버 직선 경로 길이
PATH_D = 6.0             # 드라이버/머리 지름
OWN_D = 5.6              # 자기 파트 검사 지름 (Ø6 카운터보어 벽 접촉 무시)
VOL_TOL = 0.5            # mm³ (이보다 작으면 메시·불리언 오차로 봄)
ESC_MIN = 4              # 바깥면 판정: 26 방향 중 최소 열린 방향 수
TIGHT_VOL = 5.0          # 자기 파트에만 이만큼 미만 걸리면 'tight' (경고)
SKY_LEN = 3000.0         # 열린 하늘 판정 반직선 길이
CB_DEPTH = 3.2
ALLOWED = (8, 12, 20)

import rev38_expect as _RX   # noqa: E402

try:
    from build_all import REF_DUPLICATES
except Exception:   # noqa: BLE001
    REF_DUPLICATES = {}


# ------------------------------------------------------------------ 기하 도구
def _unit(a):
    n = math.sqrt(sum(x * x for x in a))
    return [x / n for x in a] if n > 1e-12 else None


def _add(a, b, s=1.0):
    return [a[i] + s * b[i] for i in range(3)]


def cylinder(p0, direction, length, d):
    """p0 에서 direction 으로 length 만큼, 지름 d 원기둥 (OCP TopoDS_Shape)"""
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
    ax = gp_Ax2(gp_Pnt(*map(float, p0)), gp_Dir(*map(float, direction)))
    return BRepPrimAPI_MakeCylinder(ax, d / 2.0, float(length)).Shape()


def bbox_of(shape_wrapped, gap=0.0):
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    b = Bnd_Box()
    BRepBndLib.Add_s(shape_wrapped, b)
    if gap:
        b.Enlarge(gap)
    return b


def common_volume(a, b) -> float:
    """겹친 부피 — cadlib.common_volume (OCC Common + 절대 처짐 메시 부피, 리뷰 rev3_2 D2)"""
    import cadlib as cl
    return cl.common_volume(a, b)


class Body:
    """조립 파트 하나: 형상 + bbox + 반직선 교차기 + 점 분류기"""

    def __init__(self, name, shape, kind):
        self.name, self.kind = name, kind
        self.shape = shape
        self.w = shape.wrapped
        self.box = bbox_of(self.w)
        self._ix = None
        self._cls = None

    def ray_hits(self, p0, d, tmax):
        """p0 + t·d (0<t<tmax) 가 겉면과 만나는 t 목록 (오름차순)"""
        from OCP.gp import gp_Dir, gp_Lin, gp_Pnt
        if self._ix is None:
            from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
            self._ix = IntCurvesFace_ShapeIntersector()
            self._ix.Load(self.w, 1e-4)
        lin = gp_Lin(gp_Pnt(*map(float, p0)), gp_Dir(*map(float, d)))
        self._ix.Perform(lin, 0.0, float(tmax))
        if not self._ix.IsDone():
            return []
        return sorted(self._ix.WParameter(i) for i in range(1, self._ix.NbPnt() + 1))

    def inside(self, p) -> bool:
        from OCP.BRepClass3d import BRepClass3d_SolidClassifier
        from OCP.gp import gp_Pnt
        from OCP.TopAbs import TopAbs_IN
        if self.box.IsOut(gp_Pnt(*map(float, p))):
            return False
        if self._cls is None:
            self._cls = BRepClass3d_SolidClassifier(self.w)
        self._cls.Perform(gp_Pnt(*map(float, p)), 1e-4)
        return self._cls.State() == TopAbs_IN

    def ray_box(self, p0, d, tmax) -> bool:
        """반직선이 bbox 를 지나는지 (빠른 거름)"""
        from OCP.gp import gp_Dir, gp_Lin, gp_Pnt
        lin = gp_Lin(gp_Pnt(*map(float, p0)), gp_Dir(*map(float, d)))
        if self.box.IsOut(lin):
            return False
        return True


# ------------------------------------------------------------------ 읽기
def load_assembly(man):
    from build123d import import_step
    bodies, skipped = {}, []
    for n, e in man.get("parts", {}).items():
        if n.startswith("_"):
            continue
        if (e.get("meta") or {}).get("local_coords"):
            skipped.append(n)
            continue
        p = OUT / e["step"]
        if p.exists():
            bodies[n] = Body(n, import_step(str(p)), "part")
    for n, e in man.get("refs", {}).items():
        if n in REF_DUPLICATES:
            continue
        p = OUT / e["step"]
        if p.exists():
            bodies[n] = Body(n, import_step(str(p)), "ref")
    return bodies, skipped


def load_screws(manifest_path):
    try:
        from screw_audit import _nominal_len, load_records
        screws, _, _ = load_records(str(manifest_path))
    except Exception as ex:   # noqa: BLE001
        print(f"[경고] screw_audit 읽기 실패 ({ex}) — manifest 만 읽음", file=sys.stderr)
        man = json.load(open(manifest_path, encoding="utf-8"))
        screws = []
        for pn, e in man.get("parts", {}).items():
            if pn.startswith("_"):
                continue
            for i, h in enumerate([h for h in e.get("hardware_detail") or [] if h.get("kind") == "screw"], 1):
                screws.append(dict(h, part=pn, _idx=i))

        def _nominal_len(h):    # noqa: E306
            v = h.get("screw_len")
            return (float(v), "screw_len") if v is not None else (None, None)
    return screws, _nominal_len


# ------------------------------------------------------------------ 점검
def check_screw(s, bodies, nominal_len, local_parts):
    sid = s.get("id") or f"{s['part']}#{s.get('_idx', 0)}"
    r = {"id": sid, "part": s["part"], "label": s.get("label"), "pos": s.get("pos"),
         "axis": None, "length": None, "head_surface": s.get("head_surface"),
         "counterbore": s.get("counterbore"), "status": None, "blocked_by": [], "notes": []}
    L, _src = nominal_len(s)
    r["length"] = L
    if L is None or int(round(L)) not in ALLOWED or abs(L - round(L)) > 1e-6:
        r["notes"].append(f"나사 길이 {L} — 8/12/20 아님")
    if not s.get("head_surface"):
        r["notes"].append("head_surface 기록 없음")
    if s["part"] in local_parts:
        r["status"] = "skipped"
        r["notes"].append("국부 좌표 파트 — 조립 위치 없음, 건너뜀")
        return r
    ax = _unit(s.get("axis") or s.get("dir") or [0, 0, 0])
    if ax is None or s.get("pos") is None:
        r["status"] = "invalid"
        r["notes"].append("pos/axis 없음")
        return r
    r["axis"] = [round(v, 4) for v in ax]
    pos = [float(v) for v in s["pos"]]
    out = [-v for v in ax]           # 드라이버가 들어오는 쪽 (바깥)

    # 머리 파트 = pos 바로 안쪽(+axis 0.5 mm)에 있는 파트. 기록 파트와 다르면 메모.
    own = s["part"] if s["part"] in bodies else None
    probe = _add(pos, ax, 0.5)
    holders = [n for n, b in bodies.items() if b.kind == "part" and b.inside(probe)]
    if own not in holders and holders:
        if own is not None:
            r["notes"].append(f"pos 바로 안쪽은 {holders} (기록 파트 {own} 아님)")
        own = holders[0]

    # 층 건너뛰기: pos 바로 바깥에 통과 구멍(Ø3.5)이 뚫린 다른 파트가 있으면 그 파트가 머리 쪽 층 →
    # 그 파트의 바깥 겉면(또는 카운터보어 바닥)으로 머리 위치를 옮겨 다시 봄 (최대 3층)
    stack = []
    for _ in range(3):
        moved = False
        for n, b in bodies.items():
            if n == own or b.box.IsOut(_gp(_add(pos, out, 1.0))):
                continue
            ring_in = [p for p in _ring(_add(pos, out, 0.6), out, 2.3, 8) if b.inside(p)]
            if len(ring_in) < 6:
                continue
            if b.inside(_add(pos, out, 0.6)):        # 축선이 막힘 = 구멍 없음 → 진짜 막힘 (아래 원기둥 검사가 잡음)
                continue
            ts = sorted(t for t in (_exit(b, p, out) for p in ring_in) if t is not None)
            if not ts:
                continue
            t = ts[len(ts) // 2]
            stack.append(n)
            pos = _add(pos, out, 0.6 + t)
            own = n
            moved = True
            break
        if not moved:
            break
    if stack:
        r["notes"].append(f"기록 위치는 안쪽 층 — 나사가 {stack} 를 지나 머리는 {own} 쪽 "
                          f"(머리 자리 ({pos[0]:.1f}, {pos[1]:.1f}, {pos[2]:.1f}))")
    r["head_part"] = own
    r["head_pos"] = [round(v, 2) for v in pos]
    r["stack"] = stack

    # 1) 80 mm Ø6 원기둥
    p0 = _add(pos, out, 0.1)
    cyl = cylinder(p0, out, PATH_LEN, PATH_D)
    cyl_own = cylinder(p0, out, PATH_LEN, OWN_D)
    cbox = bbox_of(cyl, 0.01)
    for n, b in bodies.items():
        if cbox.IsOut(b.box):
            continue
        v = common_volume(cyl_own if n == own else cyl, b.w)
        if v != v:          # NaN
            r["notes"].append(f"{n}: 불리언 실패")
            continue
        if v > VOL_TOL:
            r["blocked_by"].append({"name": n, "kind": b.kind, "volume_mm3": round(v, 2),
                                    "at_mm": _first_hit(b, pos, out, PATH_D / 2 if n != own else OWN_D / 2)})
    r["blocked_by"].sort(key=lambda h: (h["at_mm"] if h["at_mm"] is not None else 1e9))

    # 2) 머리 자리 깊이: 카운터보어 바로 바깥 둘레(r 3.6) 8점이 자기 파트 안이면, 바깥쪽으로 빠져나가는 거리의 중앙값
    recess = 0.0
    if own in bodies:
        ts = [t for t in (_exit(bodies[own], _add(p, ax, 0.05), out) for p in _ring(pos, out, 3.6, 8)
                          if bodies[own].inside(_add(p, ax, 0.05))) if t is not None]
        if len(ts) >= 4:
            ts.sort()
            recess = round(ts[len(ts) // 2] - 0.05, 2)
    r["recess_mm"] = recess

    # 3) 축선 반직선 (3000 mm) 과 둘러싸임 검사
    sky_hit = None
    for n, b in bodies.items():
        if not b.ray_box(p0, out, SKY_LEN):
            continue
        hs = [t for t in b.ray_hits(p0, out, SKY_LEN) if t > (recess + 0.2 if n == own else 0.0)]
        if hs and (sky_hit is None or hs[0] < sky_hit[1]):
            sky_hit = (n, round(hs[0], 1))
    r["sky_hit"] = sky_hit
    # 머리 바깥 한 점에서 26 방향(구 전체)으로 반직선 — 빠져나가는 방향이 ESC_MIN 개 미만이면
    # 닫힌 공간(동체 속 등) 또는 좁은 틈 안. 겉면 위 점은 보통 반구 ≈ 13 방향이 빠져나감.
    q = _add(pos, out, min(recess + 1.5, 6.0))
    n_esc = sum(1 for d in _DIRS if not any(b.ray_box(q, d, SKY_LEN) and b.ray_hits(q, d, SKY_LEN)
                                           for b in bodies.values()))
    r["escape_dirs"] = n_esc
    enclosed = n_esc < ESC_MIN

    vol = sum(h["volume_mm3"] for h in r["blocked_by"])
    own_only_small = r["blocked_by"] and all(h["name"] == own for h in r["blocked_by"]) and vol < TIGHT_VOL
    if r["blocked_by"] and not own_only_small:
        r["status"] = "BLOCKED"
    elif enclosed:
        r["status"] = "INTERNAL"
        r["notes"].append(f"머리가 닫힌 공간/좁은 틈 안 (26 방향 중 {n_esc} 방향만 밖으로 열림) — 바깥면 아님")
    elif own_only_small:
        r["status"] = "tight"
        r["notes"].append(f"머리 둘레가 자기 파트에 {vol:.1f} mm³ 걸림 (Ø6 머리 자리 가장자리 정리 필요)")
    else:
        r["status"] = "ok"
    r["exterior"] = r["status"] in ("ok", "tight")
    if r["status"] == "ok" and sky_hit is not None:
        r["notes"].append(f"축선 {sky_hit[1]} mm 에 {sky_hit[0]} (80 mm 밖)")
    cb = s.get("counterbore")
    if r["status"] in ("ok", "tight"):
        if not cb and recess < CB_DEPTH - 0.2 and _RX.is_latch_screw(s):
            r["latch_exception"] = True
            r["notes"].append("머리는 구입 걸쇠 판 위 (REQUIREMENTS 14행 걸쇠 돌출 예외) — 레버를 연 상태에서 드라이버")
        elif not cb and recess < CB_DEPTH - 0.2:
            r["notes"].append("카운터보어 없음 — 머리가 겉면 위로 돌출")
        elif recess > CB_DEPTH + 0.5:
            r["notes"].append(f"머리 자리 깊이 {recess} mm (> {CB_DEPTH}, 긴 드라이버 필요)")
    return r


def _gp(p):
    from OCP.gp import gp_Pnt
    return gp_Pnt(*map(float, p))


def _exit(body, p, d, tmax=60.0):
    """p (body 안) 에서 d 로 가다가 body 를 빠져나가는 거리"""
    hs = body.ray_hits(p, d, tmax)
    return hs[0] if hs else None


def _fib_dirs(n=26):
    g = math.pi * (3 - math.sqrt(5))
    out = []
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        rr = math.sqrt(1 - z * z)
        out.append([rr * math.cos(g * i), rr * math.sin(g * i), z])
    return out


_DIRS = _fib_dirs(26)


def _ring(pos, out, rad, n):
    a = [1.0, 0, 0] if abs(out[0]) < 0.9 else [0, 1.0, 0]
    u = _unit([out[1] * a[2] - out[2] * a[1], out[2] * a[0] - out[0] * a[2], out[0] * a[1] - out[1] * a[0]])
    v = [out[1] * u[2] - out[2] * u[1], out[2] * u[0] - out[0] * u[2], out[0] * u[1] - out[1] * u[0]]
    return [[pos[i] + rad * (math.cos(2 * math.pi * k / n) * u[i] + math.sin(2 * math.pi * k / n) * v[i]) for i in range(3)]
            for k in range(n)]


def _first_hit(body, pos, out, rad):
    """중심선과 반지름 rad 둘레 8선에서 처음 닿는 거리 (못 찾으면 None)"""
    best = None
    for p in [pos] + _ring(pos, out, rad * 0.98, 8):
        hs = body.ray_hits(_add(p, out, 0.1), out, PATH_LEN)
        if hs:
            t = hs[0] + 0.1
            best = t if best is None else min(best, t)
    return None if best is None else round(best, 1)


# ------------------------------------------------------------------ 출력
def print_table(rep):
    print(f"\n드라이버 경로 점검 (Ø{PATH_D} × {PATH_LEN} mm, 바깥쪽 -axis) — 나사 {rep['n_screws']}개")
    print(f"{'상태':8} {'id':28} {'L':>4} {'pos (x,y,z)':>26} {'axis':>18} {'깊이':>5}  막는 파트 / 메모")
    for r in rep["screws"]:
        pos = "" if not r["pos"] else "(%.0f,%.0f,%.0f)" % tuple(r["pos"])
        ax = "" if not r["axis"] else "(%.2f,%.2f,%.2f)" % tuple(r["axis"])
        L = "" if r["length"] is None else ("%g" % r["length"])
        bl = ", ".join(f"{h['name']}@{h['at_mm']}" for h in r["blocked_by"])
        msg = "; ".join(x for x in [bl] + r["notes"] if x)
        print(f"{r['status']:8} {r['id'][:28]:28} {L:>4} {pos:>26} {ax:>18} {r.get('recess_mm', ''):>5}  {msg}")
    print(f"\n요약: ok {rep['n_ok']}, 빠듯 {rep['n_tight']}, 막힘 {rep['n_blocked']}, 닫힌 공간 {rep['n_internal']}, 건너뜀 {rep['n_skipped']}, 기록오류 {rep['n_invalid']}, "
          f"바깥면 머리 {rep['n_exterior']}, 시간 {rep['time_s']} s → {'통과' if rep['ok'] else '불합격'}")


def render_png(rep, bodies, img_dir: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    from matplotlib.lines import Line2D
    matplotlib.rcParams["font.family"] = ["Malgun Gothic", "DejaVu Sans"]
    matplotlib.rcParams["axes.unicode_minus"] = False
    img_dir.mkdir(parents=True, exist_ok=True)
    tris = []
    for n, b in bodies.items():
        try:
            vs, fs = b.shape.tessellate(0.6, 0.4)
        except Exception:   # noqa: BLE001
            continue
        P = [(v.X, v.Y, v.Z) for v in vs]
        tris += [[P[i] for i in f] for f in fs]
    col = {"ok": "#2a9d8f", "tight": "#e9c46a", "BLOCKED": "#d62828", "INTERNAL": "#9b5de5", "skipped": "#999999", "invalid": "#f4a261"}
    views = [("top", 0, 1, "위에서 (x 뒤 +, y 오른쪽 +)"), ("side", 0, 2, "옆에서 (x, z)"), ("front", 1, 2, "앞에서 (y, z)")]
    paths = []

    def draw(ax, i, j, items, lim=None, slab=None):
        if slab is None:
            polys = [[(p[i], p[j]) for p in t] for t in tris]
            ax.add_collection(PolyCollection(polys, facecolors="#c8c8c8", edgecolors="none", alpha=0.25, zorder=1))
        else:   # 확대: 나사 축을 지나는 두께 ±slab 판 안의 삼각형만 (단면처럼 보임)
            k = 3 - i - j
            c = slab[0]
            (x0, x1), (y0, y1) = lim
            polys = [[(p[i], p[j]) for p in t] for t in tris
                     if all(abs(p[k] - c) < slab[1] for p in t)
                     and any(x0 <= p[i] <= x1 and y0 <= p[j] <= y1 for p in t)]
            ax.add_collection(PolyCollection(polys, facecolors="#9a9a9a", edgecolors="#6e6e6e", linewidths=0.2,
                                             alpha=0.6, zorder=1))
        for r in items:
            if not r["pos"] or not r["axis"]:
                continue
            c = col.get(r["status"], "#888")
            P = r.get("head_pos") or r["pos"]
            x, y = P[i], P[j]
            ex, ey = x - r["axis"][i] * PATH_LEN, y - r["axis"][j] * PATH_LEN
            ax.plot([x, ex], [y, ey], c=c, lw=1.4 if r["status"] == "BLOCKED" else 0.9, zorder=3)
            ax.scatter([x], [y], s=26, c=c, zorder=4, marker="x" if r["status"] == "BLOCKED" else "o")
        if lim:
            ax.set_xlim(*lim[0]); ax.set_ylim(*lim[1])
            ax.set_aspect("equal", adjustable="box")
        else:
            ax.autoscale_view()
            ax.set_aspect("equal", adjustable="datalim")
        ax.grid(alpha=0.25)

    fig, axs = plt.subplots(3, 1, figsize=(15, 17))
    for ax, (nm, i, j, title) in zip(axs, views):
        draw(ax, i, j, rep["screws"])
        ax.set_title(title)
    h = [Line2D([], [], c=col["ok"], marker="o", label=f"경로 비었음 ×{rep['n_ok']}"),
         Line2D([], [], c=col["BLOCKED"], marker="x", label=f"막힘 ×{rep['n_blocked']}"),
         Line2D([], [], c=col["tight"], marker="o", label=f"빠듯 (머리 자리 가장자리) ×{rep['n_tight']}"),
         Line2D([], [], c=col["INTERNAL"], marker="o", label=f"닫힌 공간 안 ×{rep['n_internal']}"),
         Line2D([], [], c=col["skipped"], marker="o", label=f"건너뜀 (국부 좌표) ×{rep['n_skipped']}")]
    fig.legend(handles=h, loc="lower center", ncol=5, frameon=False, fontsize=12)
    fig.suptitle(f"드라이버 경로 Ø{PATH_D:g} × {PATH_LEN:g} mm (선 = 머리에서 바깥쪽) — "
                 f"{'통과' if rep['ok'] else '불합격'}", fontsize=15)
    fig.tight_layout(rect=(0, 0.03, 1, 0.97))
    p = img_dir / "tool-path_overview.png"
    fig.savefig(p, dpi=100)
    plt.close(fig)
    paths.append(str(p))

    # 막힌 나사 확대 (파트별 최대 12개)
    bad = [r for r in rep["screws"] if r["status"] in ("BLOCKED", "INTERNAL")]
    if bad:
        n = min(len(bad), 12)
        cols = 3
        rows = math.ceil(n / cols)
        fig, axs = plt.subplots(rows, cols, figsize=(5.2 * cols, 5.0 * rows), squeeze=False)
        for k in range(rows * cols):
            ax = axs[k // cols][k % cols]
            if k >= n:
                ax.axis("off")
                continue
            r = bad[k]
            a = [abs(v) for v in r["axis"]]
            # 축과 가장 수직인 두 좌표로 보지 말고, 축이 보이도록 축 성분이 큰 좌표 + 다른 하나
            m = max(range(3), key=lambda q: a[q])
            o = [q for q in range(3) if q != m]
            i, j = (o[0], m) if m == 2 else (m, o[1] if o[1] != m else o[0])
            if i == j:
                j = (i + 1) % 3
            P = r.get("head_pos") or r["pos"]
            x, y = P[i], P[j]
            lim = ((x - 90, x + 90), (y - 90, y + 90))
            draw(ax, i, j, [r], lim, slab=(P[3 - i - j], 6.0))
            for hb in r["blocked_by"][:1]:
                if hb["at_mm"] is not None:
                    hx, hy = x - r["axis"][i] * hb["at_mm"], y - r["axis"][j] * hb["at_mm"]
                    ax.scatter([hx], [hy], s=90, facecolors="none", edgecolors="#d62828", zorder=5)
            who = ", ".join(f"{hb['name']}@{hb['at_mm']}" for hb in r["blocked_by"][:3])
            ax.set_title(f"{r['id']}\n{'xyz'[i]}–{'xyz'[j]} 단면 ±6 mm [{r['status']}], 막힘: {who or '닫힌 공간 (경로는 빔)'}", fontsize=9)
        fig.suptitle(f"막힌 나사 {len(bad)}개 중 {n}개 확대 (○ = 처음 닿는 곳)", fontsize=14)
        fig.tight_layout(rect=(0, 0, 1, 0.96))
        p = img_dir / "tool-path_blocked.png"
        fig.savefig(p, dpi=95)
        plt.close(fig)
        paths.append(str(p))
    return paths


def main(argv=None):
    ap = argparse.ArgumentParser(description="나사 드라이버 직선 경로 점검 (Ø6 × 80 mm)")
    ap.add_argument("--manifest", default=str(OUT / "manifest.json"))
    ap.add_argument("--out", default=str(OUT / "driver_path_check.json"))
    ap.add_argument("--img", default=str(OUT / "img"))
    ap.add_argument("--only", help="이 접두어로 시작하는 파트의 나사만 (쉼표로 여러 개)")
    ap.add_argument("--no-png", action="store_true")
    ap.add_argument("--render-only", action="store_true", help="검사 없이 --out JSON 결과로 그림만 다시 그림")
    ap.add_argument("--strict", action="store_true", help="막힘/기록오류가 있으면 종료코드 1")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:   # noqa: BLE001
        pass
    t0 = time.time()
    man = json.load(open(a.manifest, encoding="utf-8"))
    bodies, local_parts = load_assembly(man)
    if a.render_only:
        rep = json.load(open(a.out, encoding="utf-8"))
        for p in render_png(rep, bodies, Path(a.img)):
            print(f"→ {p}")
        return 0
    print(f"조립: 파트 {sum(b.kind == 'part' for b in bodies.values())}, 참조 {sum(b.kind == 'ref' for b in bodies.values())}, "
          f"국부 좌표(건너뜀) {local_parts}  ({time.time() - t0:.0f} s)")
    screws, nominal_len = load_screws(a.manifest)
    all_screws = list(screws)
    if a.only:
        pre = tuple(x.strip() for x in a.only.split(",") if x.strip())
        screws = [s for s in screws if s["part"].startswith(pre)]
    res = []
    for s in screws:
        try:
            res.append(check_screw(s, bodies, nominal_len, set(local_parts)))
        except Exception as ex:   # noqa: BLE001
            res.append({"id": s.get("id") or f"{s['part']}#{s.get('_idx')}", "part": s["part"], "pos": s.get("pos"),
                        "axis": None, "length": None, "status": "invalid", "blocked_by": [],
                        "notes": [f"검사 오류: {ex}"]})
    rep = {
        "about": f"드라이버 경로 Ø{PATH_D} × {PATH_LEN} mm (머리 → -axis), 자기 파트 Ø{OWN_D}, 교차 > {VOL_TOL} mm³ = 막힘",
        "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "n_screws": len(res),
        "n_ok": sum(r["status"] == "ok" for r in res),
        "n_blocked": sum(r["status"] == "BLOCKED" for r in res),
        "n_internal": sum(r["status"] == "INTERNAL" for r in res),
        "n_tight": sum(r["status"] == "tight" for r in res),
        "n_skipped": sum(r["status"] == "skipped" for r in res),
        "n_invalid": sum(r["status"] == "invalid" for r in res),
        "n_exterior": sum(bool(r.get("exterior")) for r in res),
        "n_head_protrudes": sum(any("돌출" in x for x in r.get("notes", [])) for r in res),
        "n_latch_exception": sum(bool(r.get("latch_exception")) for r in res),
        "skipped_local_parts": local_parts,
        "screws": res,
    }
    rx = _RX.check(all_screws, list(man.get("parts", {})))
    rep["rev38"] = rx
    rep["n_rev38_violations"] = len(rx["violations"])
    rep["argv"] = sys.argv[1:] if argv is None else list(argv)
    rep["ok"] = rep["n_blocked"] == 0 and rep["n_internal"] == 0 and rep["n_invalid"] == 0 and not rx["violations"]
    rep["time_s"] = round(time.time() - t0, 1)
    print_table(rep)
    for ln in _RX.summary_lines(rx):
        print(ln)
    for p_ in rx["pending"]:
        print("  대기: " + p_)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=1)
    print(f"→ {a.out}")
    if not a.no_png:
        for p in render_png(rep, bodies, Path(a.img)):
            print(f"→ {p}")
    return 1 if (a.strict and not rep["ok"]) else 0


if __name__ == "__main__":
    sys.exit(main())
