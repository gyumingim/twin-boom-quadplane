"""build_all.py — 모든 파트 모듈 실행 + 조립 STEP + 간섭·베드·구멍 검사 + 그림 + 출력 목록

    python build_all.py                              # 기본 설계 (geom.DEFAULT_INPUTS: rev3.1 b 2050, mPlane 6.95, mVtol 8.55) → out/
    python build_all.py --b 1500 --mv 2.4 --mp 1.7   # 다른 날개폭 → out_b1500_mp1.7_mv2.4/
    python build_all.py --skip-build                 # 파트는 다시 만들지 않고 조립·검사·그림·목록만
    python build_all.py --only wing,tail             # 일부 모듈만 다시 만들고 조립·검사
    python build_all.py --reuse-fus                  # 동체는 저장해 둔 BREP 캐시 사용 (약 5분 절약)

결과 (출력 폴더 OUT):
    OUT/stl/*.stl          출력 방향 STL (베드 원점)
    OUT/step/*.step        기체 좌표 STEP, OUT/step/ref/*.step 카본 참조
    OUT/quadplane_assembly.step   출력 파트 + 카본 참조 전체 조립 (기체 좌표)
    OUT/assembly_report.json      간섭 · 베드 · 구멍 검사 결과
    OUT/img/assembly_{iso,top,side}.png
    print_list.html (기본 설계일 때 cad/ 에, 다른 설계는 OUT/ 에)
좌표: x 코 끝 0 → 뒤 +, y 오른쪽 +, z 위 +, mm.  Fusion · MCP 안 씀.
"""
from __future__ import annotations

import argparse
import datetime
import html
import json
import math
import os
import re
import struct
import subprocess
import sys
import time
from pathlib import Path

CAD_DIR = Path(__file__).resolve().parent
MODULES = [  # (이름, 스크립트, 추가 인자)
    ("wing", "parts_wing.py"),
    ("nodes", "parts_nodes.py"),
    ("tail", "parts_tail.py"),
    ("fuselage", "parts_fuselage.py"),
    ("small", "parts_small.py"),
]
sys.path.insert(0, str(CAD_DIR))
import geom as _geom  # noqa: E402
# rev3.1 통합: geom.DEFAULT_INPUTS 에서 읽음 (rev3.1 = 8.55 / 6.95 — 예전 상수 8.1 / 6.5 가 무게 보고에 남아 있었음)
DEFAULT = {k: _geom.DEFAULT_INPUTS[k] for k in ("b", "mPlane", "mVtol")}

# 같은 구입품을 여러 모듈이 참조로 내보낸 것 — 조립·절단 목록에서는 하나만 씀
REF_DUPLICATES = {
    "nodes_ref_centre_spar": "wing_ref_centre_spar",
    "nodes_ref_outer_spar_R": "wing_ref_outer_spar_R",
    "nodes_ref_outer_spar_L": "wing_ref_outer_spar_L",
    # rev3.1 통합: 뒤 튜브 참조는 날개 쪽이 기준 (노드 참조의 바깥 뒤 튜브 z 는 중앙 zR 81.27 로 잡혀 날개 실제 84.0 과 2.7 다름 → 겹침 8 건)
    "nodes_ref_rear_in": "wing_ref_rear_rod_C",
    "nodes_ref_rear_out_R": "wing_ref_rear_rod_R",
    "nodes_ref_rear_out_L": "wing_ref_rear_rod_L",
    "tail_ref_boom_end_R": "nodes_ref_boom_R",
    "tail_ref_boom_end_L": "nodes_ref_boom_L",
}
INTERFERENCE_TOL = 1.0      # mm³
TIME_LIMIT_S = 150.0       # 간섭 검사: 이 시간을 넘으면 OCC 정확 계산 대신 메시 값 사용
REF_TOL = 1.0               # mm³ (출력 파트와 카본 참조가 겹치면 구멍이 빠진 것)


def _pm(e) -> float:
    """파트 출력 무게 g = est_mass_g + meta.modifier_extra_g — cadlib.entry_mass_g 와 같은 장부 (rev3.3 꼬리 리뷰 D4)"""
    return float(e.get("est_mass_g") or 0) + float((e.get("meta") or {}).get("modifier_extra_g") or 0)


def module_of(name: str, e: dict) -> str:
    m = e.get("meta", {}).get("module")
    if m:
        return m.replace("parts_", "").replace(".py", "")
    if name.startswith("tail_"):
        return "tail"
    if name.startswith(("node_", "lift_", "firewall", "nodes_")):
        return "nodes"
    if name.startswith(("wing_", "ail_", "servo_")):
        return "wing"
    if name.startswith("fus_"):
        return "fuselage"
    return "small"


# ====================================================================== 1) 모듈 실행
def run_modules(mods, env, out_dir: Path, reuse_fus=False):
    logd = out_dir / "logs"
    logd.mkdir(parents=True, exist_ok=True)
    res = {}
    for key, script in MODULES:
        if key not in mods:
            continue
        cmd = [sys.executable, str(CAD_DIR / script)]
        if key == "fuselage" and reuse_fus:
            cmd.append("--reuse")
        t0 = time.time()
        print(f"[build] {script} ...", flush=True)
        r = subprocess.run(cmd, cwd=str(CAD_DIR), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        dt = time.time() - t0
        (logd / f"{key}.log").write_text(r.stdout + "\n--- stderr ---\n" + r.stderr, encoding="utf-8")
        tail = [l for l in r.stdout.splitlines() if l.strip()][-3:]
        print(f"        종료 코드 {r.returncode}, {dt:.0f} s  " + " | ".join(tail), flush=True)
        if r.returncode != 0:
            print(r.stderr[-2000:], file=sys.stderr)
        res[key] = {"rc": r.returncode, "time_s": round(dt, 1), "tail": tail}
    return res


# ====================================================================== 2) 조립 · 검사
def load_shapes(out_dir: Path, man: dict):
    from build123d import import_step
    parts, refs = {}, {}
    for n, e in man["parts"].items():
        if n.startswith("_") or e.get("meta", {}).get("local_coords"):
            continue                     # 조종 혼 등 국부 좌표 파트는 조립에서 뺌
        p = out_dir / e["step"]
        if p.exists():
            parts[n] = import_step(str(p))
    for n, e in man.get("refs", {}).items():
        if n in REF_DUPLICATES:
            continue
        p = out_dir / e["step"]
        if p.exists():
            refs[n] = import_step(str(p))
    return parts, refs


def _solid(shape):
    s = shape.solids()
    return s[0] if len(s) == 1 else shape


def _bb_overlap(a, b, pad=0.01):
    amin, amax, bmin, bmax = tuple(a.min), tuple(a.max), tuple(b.min), tuple(b.max)
    return all(amin[i] < bmax[i] - pad and bmin[i] < amax[i] - pad for i in range(3))


def common_volume(a, b) -> float:
    """겹친 부피 — cadlib.common_volume (OCC Common + 절대 처짐 메시 부피, 리뷰 rev3_2 D2)"""
    import cadlib as cl
    return cl.common_volume(a, b)


def interferences(shapes: dict, tol: float, against: dict | None = None, log=None):
    """메시(manifold3d)로 먼저 교차 부피를 거르고, 의심 쌍만 OCC 정확 계산. 결과 [{a, b, volume_mm3}]"""
    names = list(shapes)
    other = shapes if against is None else against
    bbs = {n: shapes[n].bounding_box() for n in names}
    bbo = bbs if against is None else {n: s.bounding_box() for n, s in other.items()}
    if against is None:
        pairs = [(names[i], names[j]) for i in range(len(names)) for j in range(i + 1, len(names))]
    else:
        pairs = [(a, b) for a in names for b in other]
    pairs = [(a, b) for a, b in pairs if _bb_overlap(bbs[a], bbo[b])]
    import cadlib as cl
    cache = {}

    def M(n, src):
        k = (id(src), n)
        if k not in cache:
            try:
                cache[k] = cl.to_manifold(src[n], 0.01)
            except Exception:
                cache[k] = None
        return cache[k]
    hits = []
    t_start = time.time()
    for a, b in pairs:
        ma, mb = M(a, shapes), M(b, other)
        vm = th = None
        if ma is not None and mb is not None:
            vm, th = cl.mesh_overlap(ma, mb)
            if vm < 0.5 * tol or th < 0.15:          # 없음 또는 맞닿은 면의 메시 오차 (평균 두께 0.15 미만 = 면 접촉)
                continue
        t0 = time.time()
        # 메시로 확실히 겹치면 (50 mm³ 이상) 그 값, 경계값이거나 메시 실패면 OCC 정확 계산
        over = time.time() - t_start > TIME_LIMIT_S
        v = vm if (vm is not None and ((vm >= 50 and th >= 0.6) or over)) else common_volume(shapes[a], other[b])   # 얇은 막(메시 현 오차)은 정확 계산
        if log:
            log(f"        {a} × {b}: 메시 {vm if vm is None else round(vm, 1)} (두께 {th if th is None else round(th, 3)}) → {v:.1f} mm³ ({time.time() - t0:.0f} s)")
        if not (v <= tol):
            hits.append({"a": a, "b": b, "volume_mm3": round(v, 2), "mesh_thick_mm": th and round(th, 3)})
    return hits, len(pairs)


def stl_dims(path: Path):
    data = path.read_bytes()
    n = struct.unpack_from("<I", data, 80)[0]
    lo, hi = [1e9] * 3, [-1e9] * 3
    import array
    for i in range(n):
        v = struct.unpack_from("<12f", data, 84 + 50 * i)
        for k in range(3):
            for c in (v[3 + k], v[6 + k], v[9 + k]):
                if c < lo[k]:
                    lo[k] = c
                if c > hi[k]:
                    hi[k] = c
    return [round(hi[k] - lo[k], 2) for k in range(3)], n


def bed_check(out_dir: Path, man: dict, bed=250.0, margin=5.0):
    lim = bed - 2 * margin
    rows = {}
    for n, e in man["parts"].items():
        if n.startswith("_"):
            continue
        p = out_dir / e["stl"]
        if not p.exists():
            rows[n] = {"ok": False, "why": "STL 없음"}
            continue
        d, ntri = stl_dims(p)
        rows[n] = {"ok": all(v <= lim + 1e-3 for v in d) and ntri > 0, "dims": d, "tris": ntri, "slack": round(lim - max(d), 1)}
    return rows


# --------------------------------------------------------------- 구멍 실측
RULE = {"insert_d": 4.2, "insert_depth": 6.7, "insert_chamfer": 1.0, "screw_d": 3.5, "cb_d": 6.0, "cb_depth": 3.2, "bore_clr": 0.2}


def _perp(d):
    import numpy as np
    d = np.asarray(d, float); d = d / np.linalg.norm(d)
    a = np.array([1.0, 0, 0]) if abs(d[0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(d, a); u /= np.linalg.norm(u)
    v = np.cross(d, u)
    return d, u, v


class Probe:
    def __init__(self, shape):
        from OCP.BRepClass3d import BRepClass3d_SolidClassifier
        self.cls = BRepClass3d_SolidClassifier(shape.wrapped)

    def solid(self, p) -> bool:
        from OCP.gp import gp_Pnt
        from OCP.TopAbs import TopAbs_IN, TopAbs_ON
        self.cls.Perform(gp_Pnt(float(p[0]), float(p[1]), float(p[2])), 1e-4)
        return self.cls.State() in (TopAbs_IN, TopAbs_ON)


def measure_d_any(probe: Probe, pos, direction, t, d_guess, length=None):
    """t 에서 못 재면 축을 따라 여러 깊이에서 다시 잼. 반환 (지름, 상태) — 상태 'ok' | 'open' (열린 홈) | 'solid' (축이 모두 막힘)"""
    L = float(length or max(2 * t, 20.0))
    ts = [t] + [L * f for f in (0.1, 0.25, 0.4, 0.6, 0.75, 0.9)] + [1.0, 2.0, 4.0, 8.0, 15.0, 30.0]
    any_void = False
    for tt in ts:
        if tt <= 0 or tt > max(L, t):
            continue
        d, void = measure_d(probe, pos, direction, tt, d_guess)
        any_void |= void
        if d is not None:
            return d, "ok"
    return None, ("open" if any_void else "solid")


def measure_d(probe: Probe, pos, direction, t, d_guess, n=12):
    """축 위 깊이 t 에서 n 방향으로 재료가 시작되는 반지름 → 실측 지름 (가운데값), 축 위가 비었는지"""
    import numpy as np
    d, u, v = _perp(direction)
    c = np.asarray(pos, float) + d * t
    if probe.solid(c):
        return None, False
    radii = []
    r0, r1 = max(0.2, d_guess / 2 - 0.6), d_guess / 2 + 0.6
    for k in range(n):
        a = 2 * math.pi * k / n
        w = u * math.cos(a) + v * math.sin(a)
        if probe.solid(c + w * r0):
            continue
        if not probe.solid(c + w * r1):
            continue                                  # 열린 쪽 (티어드롭·슬롯·가장자리)
        lo, hi = r0, r1
        for _ in range(14):
            m = (lo + hi) / 2
            if probe.solid(c + w * m):
                hi = m
            else:
                lo = m
        radii.append((lo + hi) / 2)
    if len(radii) < 3:
        return None, True
    radii.sort()
    return 2 * radii[len(radii) // 2], True


def nominal_of(label: str):
    m = re.search(r"Ø\s*(\d+(?:\.\d+)?)", label or "")
    return float(m.group(1)) if m else None


HOLE_SAMPLE = 3          # 파트마다 종류별로 재는 구멍 수 (표본)
HOLE_TIME_S = 240.0      # 구멍 실측 전체 시간 제한


def hole_check(shapes: dict, man: dict, per_kind_max=HOLE_SAMPLE, time_limit=HOLE_TIME_S):
    rows, bad = [], []
    t0 = time.time()
    # 작은 파트부터 (큰 외피는 분류기가 느림)
    order = sorted((n for n in man["parts"] if not n.startswith("_") and n in shapes),
                   key=lambda n: len(_solid(shapes[n]).faces()))
    for n in order:
        e = man["parts"][n]
        if time.time() - t0 > time_limit:
            break
        S = _solid(shapes[n])
        pr = Probe(S)
        seen = {}
        for h in e.get("hardware_detail", []):
            k = h.get("kind")
            if k not in ("insert", "screw", "bore", "dowel"):
                continue
            seen[k] = seen.get(k, 0) + 1
            if per_kind_max and seen[k] > per_kind_max:
                continue
            if time.time() - t0 > time_limit:
                break
            row = {"part": n, "kind": k, "label": h.get("label"), "pos": [round(v, 2) for v in h["pos"]], "rec_d": h.get("d")}
            errs = []
            if k == "insert":
                if abs(h["d"] - RULE["insert_d"]) > 1e-6 or abs(h.get("depth", 0) - RULE["insert_depth"]) > 1e-6 or abs(h.get("chamfer", 0) - RULE["insert_chamfer"]) > 1e-6:
                    errs.append("기록값이 규칙과 다름")
                md, void = measure_d(pr, h["pos"], h["dir"], 3.5, 4.2)
                mc, _ = measure_d(pr, h["pos"], h["dir"], 0.3, 5.6)       # 챔퍼: 입구 0.3 아래 Ø 6.2-0.6 = 5.6
                mb, vb = measure_d(pr, h["pos"], h["dir"], 6.4, 4.2)
                row.update(meas_d=md and round(md, 3), meas_chamfer_d_at_0p3=mc and round(mc, 3), void_at_6p4=vb)
                if md is None or abs(md - 4.2) > 0.05:
                    errs.append(f"지름 실측 {md}")
                if mc is not None and abs(mc - 5.6) > 0.1:
                    errs.append(f"챔퍼 실측 {mc}")
                if not vb:
                    errs.append("깊이 6.7 부족")
            elif k == "screw":
                if abs(h["d"] - RULE["screw_d"]) > 1e-6:
                    errs.append("통과 지름 기록값이 3.5 아님")
                cb = h.get("counterbore")
                L = float(h.get("length") or 10)
                t = (cb[1] + (L - cb[1]) / 2) if cb else L / 2
                md, st = measure_d_any(pr, h["pos"], h["dir"], t, 3.5, L)
                row["meas_d"] = md and round(md, 3)
                row["probe"] = st
                if (md is None and st == "solid") or (md is not None and abs(md - 3.5) > 0.05):
                    errs.append(f"지름 실측 {md}")
                if cb:
                    if abs(cb[0] - RULE["cb_d"]) > 1e-6:
                        errs.append("카운터보어 지름 기록값이 6.0 아님")
                    if abs(cb[1] - RULE["cb_depth"]) > 1e-6:
                        row["note"] = f"카운터보어 깊이 {cb[1]:.1f} (규칙 3.2 보다 깊음 — 설계 의도, meta 참고)"
                    mcb, _ = measure_d(pr, h["pos"], h["dir"], min(1.6, cb[1] / 2), 6.0)
                    row["meas_cb_d"] = mcb and round(mcb, 3)
                    if mcb is None or abs(mcb - 6.0) > 0.05:
                        errs.append(f"카운터보어 실측 {mcb}")
            else:
                nom = nominal_of(h.get("label", ""))
                dd = float(h["d"])
                if nom is not None and nom < dd and abs(dd - nom - RULE["bore_clr"]) > 1e-3:
                    errs.append(f"공차 {dd - nom:+.2f} (규칙 +0.2)")
                L = h.get("length") or h.get("depth")
                t = min(float(L) / 2, 5.0) if L else 5.0
                md, st = measure_d_any(pr, h["pos"], h["dir"], t, dd, L)
                row.update(nominal=nom, meas_d=md and round(md, 3), probe=st)
                if (md is None and st == "solid") or (md is not None and abs(md - dd) > 0.08):
                    errs.append(f"지름 실측 {md}")
            row["ok"] = not errs
            row["errs"] = errs
            rows.append(row)
            if errs:
                bad.append(row)
    return rows, bad


# --------------------------------------------------------------- 조립 STEP
# 재료별 색: LW-PLA 외피 = 연한 베이지, 일반 PLA = 파랑, 카본 = 검정, 구입품(모터 마운트 등) = 주황
COLORS = {"LW": (0.85, 0.79, 0.64), "PLA": (0.23, 0.51, 0.96), "REF": (0.08, 0.08, 0.08), "BOUGHT": (0.95, 0.55, 0.10),
          "PETG": (0.23, 0.51, 0.96), "PACF": (0.22, 0.25, 0.32), "ASA": (0.92, 0.35, 0.05), "TPU": (0.1, 0.65, 0.3),
          "PCF": (0.3, 0.3, 0.3)}
PLA_ONLY = True             # 사용자 요청: 출력물은 100 % PLA (외피 LW-PLA, 나머지 일반 PLA)
RHO = {"LW": 0.60, "PLA": 1.24, "PETG": 1.27, "ASA": 1.07, "PCF": 1.30, "PACF": 1.20, "TPU": 1.21}


def is_bought(n: str, e: dict) -> bool:
    return n.startswith("bought_") or (e.get("meta") or {}).get("kind") == "bought"


def enforce_pla(man: dict, path: Path) -> list:
    """LW · PLA 가 아닌 출력 재료를 일반 PLA 로 바꾸고 질량을 밀도 비로 다시 계산 (manifest 에 기록)"""
    changed = []
    for n, e in man["parts"].items():
        m = e.get("material")
        if m in ("LW", "PLA") or n.startswith("_"):
            continue
        r0 = e.get("rho") or RHO.get(m, 1.24)
        e["est_mass_g"] = round(e["est_mass_g"] * RHO["PLA"] / r0, 1)
        e.setdefault("meta", {})["material_from"] = m
        e["material"], e["material_name"], e["rho"] = "PLA", "PLA", RHO["PLA"]
        changed.append((n, m))
    if changed:
        path.write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    return changed


def write_assembly(parts, refs, man, path: Path):
    from build123d import Compound, Color, export_step
    kids = []
    for n, s in parts.items():
        s = _solid(s)
        s.label = n
        s.color = Color(*COLORS.get(man["parts"][n]["material"], (0.7, 0.7, 0.7)))
        kids.append(s)
    pk = Compound(children=kids); pk.label = "printed"
    rk = []
    for n, s in refs.items():
        s.label = n
        s.color = Color(*COLORS["BOUGHT" if is_bought(n, man.get("refs", {}).get(n, {})) else "REF"])
        rk.append(s)
    rc = Compound(children=rk); rc.label = "carbon_reference"
    asm = Compound(children=[pk, rc]); asm.label = "quadplane"
    export_step(asm, str(path))
    return path


# --------------------------------------------------------------- 그림
def render(parts, refs, man, img_dir: Path, tag=""):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    from matplotlib.patches import Patch
    matplotlib.rcParams["font.family"] = ["Malgun Gothic", "DejaVu Sans"]
    matplotlib.rcParams["axes.unicode_minus"] = False
    img_dir.mkdir(parents=True, exist_ok=True)
    hexc = {k: "#%02x%02x%02x" % tuple(int(255 * c) for c in v) for k, v in COLORS.items()}
    mesh = []
    for n, s in list(parts.items()) + list(refs.items()):
        mat = man["parts"][n]["material"] if n in parts else ("BOUGHT" if is_bought(n, man.get("refs", {}).get(n, {})) else "REF")
        tris = []
        for sol in s.solids():
            try:
                pieces = [sol.tessellate(0.8, 0.5)]
            except AttributeError:      # 메시 커널 BRep(평면 삼각형 면)에서 삼각분할이 빠진 면이 있으면 면마다 따로, 실패한 면은 그림에서만 뺌
                pieces = []
                for fc in sol.faces():
                    try:
                        pieces.append(fc.tessellate(0.8, 0.5))
                    except AttributeError:
                        pass
            for vs, fs in pieces:
                tris += [[(vs[i].X, vs[i].Y, vs[i].Z) for i in f] for f in fs]
        mesh.append((n, mat, tris))
    allp = [p for _, _, t in mesh for tri in t for p in tri]
    lo = [min(p[i] for p in allp) for i in range(3)]
    hi = [max(p[i] for p in allp) for i in range(3)]
    ctr = [(lo[i] + hi[i]) / 2 for i in range(3)]
    R = max(hi[i] - lo[i] for i in range(3)) / 2
    names = {"LW": "LW-PLA (외피)", "PLA": "PLA", "REF": "카본 (구입)", "BOUGHT": "구입품 (모터 마운트)"}
    used = {m for _, m, _ in mesh}
    legend = [Patch(color=hexc[k], label=names.get(k, k)) for k in ("LW", "PLA", "REF", "BOUGHT", "PETG", "PACF", "ASA", "TPU") if k in used]
    out = []
    for nm, elev, azim, title in [("iso", 24, -52, "등각"), ("top", 90, -90, "위에서 (x 오른쪽 = 뒤)"), ("side", 0, -90, "옆에서 (오른쪽 날개 쪽)"), ("front", 0, 180, "앞에서 (코 쪽)")]:
        fig = plt.figure(figsize=(16, 11), dpi=110)
        ax = fig.add_subplot(1, 1, 1, projection="3d")
        for n, mat, tris in mesh:
            alpha = 0.55 if mat == "LW" else 1.0
            ax.add_collection3d(Poly3DCollection(tris, facecolors=hexc[mat], edgecolors=hexc[mat], linewidths=0, alpha=alpha,
                                                 shade=True, lightsource=matplotlib.colors.LightSource(azdeg=225, altdeg=50)))
        ax.set_xlim(ctr[0] - R, ctr[0] + R); ax.set_ylim(ctr[1] - R, ctr[1] + R); ax.set_zlim(ctr[2] - R, ctr[2] + R)
        ax.set_box_aspect((1, 1, 1))
        if nm != "iso":
            ax.set_proj_type("ortho")
        ax.view_init(elev=elev, azim=azim)
        ax.set_axis_off()
        ax.set_title(f"쿼드플레인 조립 {tag} — {title}", fontsize=14)
        ax.legend(handles=legend, loc="lower left", fontsize=10)
        fig.tight_layout()
        p = img_dir / f"assembly_{nm}.png"
        fig.savefig(p); plt.close(fig)
        out.append(str(p))
    return out


# ====================================================================== 3) 출력 목록 (print_list.html)
QTY_RE = re.compile(r"M3\s*[x×]\s*(\d+)", re.I)
STD_LEN = [6, 8, 10, 12, 16, 20, 25, 30, 35, 40, 45, 50]


def _std(L):
    for s in STD_LEN:
        if L <= s + 0.3:
            return s
    return STD_LEN[-1]


def fastener_bom(man):
    """인서트마다 볼트 1개 (같은 축의 통과 구멍에서 길이 계산), 인서트와 짝 없는 볼트 구멍은 따로."""
    import numpy as np
    ins, scr = [], []
    for n, e in man["parts"].items():
        if n.startswith("_"):
            continue
        q = int(e.get("meta", {}).get("qty", 1) or 1)
        for h in e.get("hardware_detail", []):
            if h["kind"] == "insert":
                ins.append((n, q, h))
            elif h["kind"] == "screw":
                scr.append((n, q, h))
    used = set()
    bolts = []
    for n, q, h in ins:
        p, d = np.array(h["pos"], float), np.array(h["dir"], float)
        best = None
        for j, (sn, sq, s) in enumerate(scr):
            if sn == n:
                continue
            ps, ds = np.array(s["pos"], float), np.array(s["dir"], float)
            if np.dot(ds, d) < 0.95:
                continue
            w = p - ps
            along = float(np.dot(w, ds))
            off = float(np.linalg.norm(w - along * ds))
            if off > 1.0 or along < -0.5 or along > 80:
                continue
            seat = (s["counterbore"][1] if s.get("counterbore") else 0.0)
            grip = along - seat
            if best is None or grip > best[0]:
                best = (grip, j)
        lab = h.get("label", "")
        m = QTY_RE.search(lab)
        if best:
            grip, j = best
            # 같은 축의 다른 통과 구멍도 사용 처리
            ps, ds = np.array(scr[j][2]["pos"], float), np.array(scr[j][2]["dir"], float)
            for jj, (sn, sq, s) in enumerate(scr):
                w = np.array(s["pos"], float) - ps
                if np.dot(np.array(s["dir"]), ds) > 0.95 and np.linalg.norm(w - np.dot(w, ds) * ds) < 1.0:
                    used.add(jj)
            extra = 2.5 if "기어" in lab else 0.0          # 카본 아치판 2.5 (구멍 없이 볼트가 지남)
            L = _std(grip + extra + 5.0)
            m2 = QTY_RE.search(scr[j][2].get("label", ""))
            if m2:
                L = int(m2.group(1))
            bolts.append({"len": L, "qty": q, "joint": f"{scr[j][0]} → {n}", "label": lab})
        else:
            L = int(m.group(1)) if m else 8          # rev3: 나사는 M3×8/12/20 만 — 길이가 안 적힌 바깥 나사는 8 (붐 벽 관통 마개 등)
            bolts.append({"len": L, "qty": q, "joint": f"(밖에서) → {n}", "label": lab})
    for j, (sn, q, s) in enumerate(scr):
        if j in used:
            continue
        lab = s.get("label", "")
        if "통과" in lab and ("날개 볼트" in lab or "방화벽 반경" in lab or "기어" in lab):
            continue                        # 다른 파트의 볼트가 지나가는 외피 구멍
        m = QTY_RE.search(lab)
        if m:
            L = int(m.group(1))
        else:
            cb = s["counterbore"][1] if s.get("counterbore") else 0.0
            L = _std(float(s.get("length") or 10) - cb + (2.5 if "아치" in lab else 0) + 5.0)
        nut = "나일록" if ("nyloc" in lab or "관통" in lab) else ("모터 나사산" if "motor" in lab or "모터" in lab else "")
        bolts.append({"len": L, "qty": q, "joint": f"{sn}" + (f" ({nut})" if nut else ""), "label": lab})
    summary = {}
    for b in bolts:
        summary[b["len"]] = summary.get(b["len"], 0) + b["qty"]
    n_ins = sum(q for _, q, _ in ins)
    return bolts, dict(sorted(summary.items())), n_ins


def carbon_list(man):
    rows = []
    for n, e in man.get("refs", {}).items():
        if n in REF_DUPLICATES or is_bought(n, e):
            continue
        w = e.get("what", "")
        sz = e["bbox_datum"]["size"]
        m = re.search(r"L\s*(\d+(?:\.\d+)?)", w) or re.search(r"×\s*(\d+(?:\.\d+)?)\s*(?:\(|$|mm)", w) or re.search(r"길이\s*(\d+)", w)
        L = float(m.group(1)) if m else max(sz)
        if "gimbal" in n or "짐벌" in w:
            continue
        qty = 1
        if "×2" in w and "롱저론" in w:
            qty, L = 2, L
        if "dowels" in n:
            qty, L = 2, 20
        rows.append({"name": n, "what": w, "len": round(L), "qty": qty, "bbox": sz})
    return rows


PRINT_Q = {"LW": 3.5, "PETG": 6.0, "PACF": 5.0, "ASA": 7.0, "TPU": 2.0, "PLA": 8.0, "PCF": 5.0}   # mm³/s 실효 압출량


def est_time_h(e):
    """대략: 압출 부피 / 실효 압출량 + 층 바꿈 · 이동 30 % + 준비 6 분"""
    vext = e["est_mass_g"] * 1000 / e["rho"]
    q = PRINT_Q.get(e["material"], 5.0)
    return vext / q / 3600 * 1.3 + 0.1


ASSEMBLY_ORDER = [   # rev3.8 (b 2050). 나사는 M3×8 / ×12 / ×20 만, 모두 겉면에서 일직선. 접착은 동체 외피 조각 사이 3곳만 (CR-B1, REQUIREMENTS 32행 예외)
    ("인서트 넣기", "모든 인서트 자리(Ø4.2 × 6.7 막힌 구멍, 입구 1×45° 챔퍼)에 M3 열압입 인서트를 인두로 넣어요. PLA 는 약 190–200 °C 로 천천히, 수직으로. 동체 외피 이음 3곳에만 접착제를 써요(아래)."),
    ("동체 외피 (접착, CR-B1)", "먼저 폰·STM32 보드·수신기·푸셔 ESC·배선을 넣고 벤치 시험해요(접착 뒤에는 동체를 못 뗌, 장비는 해치 밑이라 해치로 정비). 마른 끼움을 확인한 뒤 2액 에폭시 30분형으로 3곳을 붙여요: x 207 = 따로 출력한 U 띠(fus_bond_band_x207)를 코 1·코 2 속에 반씩, x 414 = 코 2 슬리브 → 합친 중앙 조각(fus_centre), x 651 = 꼬리(fus_tail) 슬리브 → 중앙 조각. 겹침 12, 틈 0.15 [확인 필요 Q5·Q6 — 사용자 시편 design/cad/coupons]. 슬리브 바깥 P120~P180·외피 안쪽 P220~P320 사포 → IPA. 이음마다 24 h 경화."),
    ("배터리 받침 · 전자장비 칸", "배터리 받침은 코 조각 외피와 한 몸이에요(따로 트레이 없음). FC 판은 없어요(CR-E1 폰 + STM32). 폰 홀스터(오른쪽 벽)·STM32 보드(Matek H743-WING V3 권장, 폼 패드)·수신기 레일·ESC 선반은 코 2 일체 받침이고 벨크로 + 끈으로 묶어요(나사 없음). ESC 는 수신기를 먼저 빼야 꺼낼 수 있어요."),
    ("방화벽 · 푸셔", "방화벽(fus_firewall, PLA)을 꼬리 조각 뒤에서 멈춤턱까지 밀어 넣고 옆면 바깥에서 반경 M3×8 4개로 조여요. AT3520 은 시판 마운트로 달고(구멍 패턴 [확인 필요 B9] — 지금 방화벽은 가운데 Ø56 패드만 있고 구멍 없음), 마운트와 방화벽 사이에 공기 틈 ≥ 5 mm 스페이서와 1 mm 알루미늄(또는 G10) 열차단판을 넣어요. PLA 는 약 55 °C 에서 물러져요."),
    ("해치 A·B · 걸쇠", "넓은 해치 두 장(fus_hatch_A x 7~207, fus_hatch_B x 195~390)을 둘레 턱에 얹어요. 닫기: A 앞 혀를 기수 지붕 덧판 밑에 넣고 A 를 내림 → B 뒤 혀를 지붕 덧판 밑에 넣고 B 앞을 내려 A 뒤 혀를 덮음 → 토글 걸쇠 2개(Savigny 40018 IB 류, 구입품)를 걸어요. 걸쇠는 M3×8 4개씩 인서트에 고정(머리는 걸쇠 판 위, REQUIREMENTS 13행 돌출 예외). 열기는 거꾸로."),
    ("중앙 날개 · 노드 구간", "중앙 스파와 중앙 뒤 튜브(클램프 관통, 끝 y ±400)를 wing_CR/CL · wing_NR/NL 에 꿰어요. wing_C* 안쪽 끝은 합친 중앙 조각의 혀 2개를 덮고, wing_N 안쪽 혀 2개는 wing_C 패드에, 바깥 혀 2개는 wing_O1 패드에 들어가 아랫면에서 M3×8 로 조여요(머리 플러시). 바깥 스파는 스파 고리(node_spar_ring_in/out_R/L) 2개를 끼워 중앙 스파 속으로 75 mm 겹쳐 넣어요 [확인 필요 R2]. 스파·붐 회전 고정은 [확인 필요 B1]."),
    ("노드 클램프 · 붐 · 리프트 모터", "붐을 주 클램프(node_clamp_main_R/L, 스파 소켓)와 뒤 클램프(node_clamp_rear_R/L, 뒤 튜브 관통) 안장에 얹고, 캡(node_cap_main/rear_R/L)을 아래에서 M3×20 (주 4개 · 뒤 2개) 수직으로 조여요. 클램프 윗면은 wing_N 창 안에서 날개 겉면이 돼요. 붐 앞끝 마개(node_boom_nose_R/L)는 아래에서 M3×8. MN501-S 는 구입한 붐 클램프 모터 마운트 4개에 달아요(바닥 PCD [확인 필요 B5]). 캡 나사는 정기적으로 다시 조여요(붐 회전 고정 B1 전까지)."),
    ("꼬리 (GV293식, 21조각)", "붐 끝에 붐 플러그(tail_boom_plug_R/L)를 넣고 기운 핀 + 굽힘 + 포드 조각(tail_fin_R/L)을 끼운 뒤 포드 아랫면에서 M3×12 로 붐 벽을 지나 플러그 인서트에 조여요. 수평판 봉(Ø10)을 tail_stab_L/C/R 에 꿰고 이음 혀 4곳을 아랫면에서 M3×8 2개씩 조여요. 핀 스파·방향타 봉 위끝은 마개 2종(tail_rod_cap_R/L · tail_rod_cap2_R/L)을 M3×8 로 덮어요. 승강타는 가운데에서 둘로 나뉘어요: 반쪽마다 서보 1(y ±154, 덮개 tail_servo_cover_ER/EL) · D컷 힌지봉 1(가운데 끝 막힘). 바깥 조각(tail_elev_out_*)을 먼저 너클에 끼우고 안쪽 조각(tail_elev_in_*)을 토크 키에 물려요. 서보선은 Ø6 통로로 핀 → 포드 → 붐. 두 승강타 서보의 중립·방향을 지상에서 맞춰요."),
    ("바깥 날개 · 보조익", "바깥 스파·뒤봉을 wing_OR/OL 1–3 에 꿰고, 안쪽 조각 혀 위에 바깥 조각 패드를 덮어 아랫면에서 M3×8 2개로 조여요. OR1/OL1 뿌리는 노드블록 바깥 혀를 덮어요. 보조익 조각(ail_*1–3)은 Ø3 카본 힌지봉에 꿰고 조각끼리 Ø3×30 카본 핀으로 같이 돌게 해요. 서보 덮개(servo_cover_R/L)는 M3×8 2개."),
    ("조종 혼 · 푸시로드", "혼(horn_ail_R/L · horn_ele_R/L · horn_rud_R/L)은 겉으로 나와요(돌출 ≤ 5, 승강타 약 5.1 [확인 필요 R3]). 혼 바닥을 조종면 주머니에 끼우고 반대쪽 겉면 카운터보어에서 M3×8 1개로 혼 속 인서트에 조여요. 보조익은 Ø3 카본 힌지봉 [확인 필요 R1] 을 O1 뿌리면에서 너클·보조익 앞전에 꿰어요(wing_N 붙이기 전). 푸시로드 Ø2, 링크 부품 [확인 필요 R4]."),
    ("착륙장치", "붐 다리 4개 (rev3.5): 양쪽 카본 붐의 리프트 모터 마운트 바로 안쪽 (앞 x 27 · 뒤 x 945) 에 두 반쪽 안장 엘보 (gear_elbow_*_low/cap) 를 위 반쪽 날개판에서 M3×12 4개로 조이고, 아래 반쪽 패드 면에서 강철 M3×12 나사 핀 2개 (±45°) 를 붐 벽 Ø3.5 구멍 (legF/legR _o·_i, 드릴 지그 J-leg45) 까지 넣어 돌림을 막아요. 아래 반쪽은 눕혀서 출력 (소켓 축이 층 평면 안, FEA 74b6cb5). 카본 다리 Ø18/16 을 엘보 소켓과 발 (gear_foot_*) 에 넣고 홈 조임 M3×12 로 조여요 (iface_legs)."),
    ("마무리", "배터리(Tattu G-Tech 6S 22000)를 받침에 넣고 벨크로 끈 2개를 받침 창으로 둘러 묶어요. 앞뒤로 밀어 무게중심을 맞춰요(설계 30 % MAC). 배선 정리, 조종면 방향·각도 확인."),
]

SIMPLIFY = [  # (묶음, rev2 파트 수, 매니페스트 모듈 이름, rev3 에서 바뀐 것) — rev3 수는 매니페스트에서 셈
    ("동체", 12, "fuselage", "동체 + 날개 뿌리를 합친 중앙 조각, 외피 조각 사이 접착 이음 3곳(rev3.8 CR-B1), 넓은 해치 A·B + 토글 걸쇠 2(CR-H1·H2), 배터리 받침·전자장비 받침 외피 일체"),
    ("주익", 15, "wing", "중앙날개 C 한 조각(좌우), 바깥 3조각, 보조익 3조각, 서보 덮개"),
    ("노드 · 모터 마운트", 6, "nodes", "노드블록 = 날개 전체 시위 한 조각, 붐 앞끝 마개 추가, 리프트 마운트는 구입품"),
    ("꼬리", 12, "tail", "GV293식 기운 핀 ∩(rev3.8 CR-T1): 핀 + 굽힘 + 포드 한 조각, 수평판 3조각, 승강타 2분할 4조각 · 서보 2, 붐 플러그 · 봉 마개 2종 · 서보 덮개 4"),
    ("작은 파트", 6, "small", "카본 아치판 → PLA 아치 3조각 ×2 → (rev3.4) 붐 다리 엘보 · 발, 숨은 혼"),
]

# 슬라이서 설정 (방식별). PLA, 노즐 0.4, 층 0.2. 값은 cadlib.LIGHT_RULES / SLICER_PROFILES 와 같은 뜻 — 파트별 값은 manifest 'slicer_profile',
# 예외는 표의 '출력 메모'(manifest meta.print). rev3.1: 날개·블록류 = gyroid (사용자 결정 2026-10-05), modifier STL = out/stl/<파트>__mod100.stl
SLICER = [  # (방식, 쓰는 파트, 벽, 윗/아랫면, 채움, modifier · 서포트)
    ("gyroid (wing)", "날개 조각 C · N · O · 보조익 (rev3.1)", "1줄 (기본, 0.42/0.45) — 2줄은 +38 % 무게", "5 / 3",
     "자이로이드 3 % (rev3.3b, DECISIONS 2026-10-08)", "<파트>__mod100.stl 을 modifier 로 겹치고 채움 100 % (혀·패드·인서트 보스·너클·혼 자리). 세워 출력, 서포트 없음"),
    ("gyroid (block)", "노드 클램프·캡·부싱 · 붐 마개 · 방화벽 · FC 판 · 붐 플러그 · 혼 · 착륙장치 (rev3.1)", "3~5줄 (착륙장치 4줄)", "5 / 3",
     "자이로이드 5 %", "인서트 보스 · 소켓 · 클램프 · 볼트 자리 = __mod100.stl 채움 100 %"),
    ("shell", "수평판 · 핀 · 동체 외피 (rev3 유지)", "외피가 모델에 0.45 (1줄) 로 들어 있음 → 벽 2 이상이면 그대로 1줄",
     "3 / 3", "100 % (속은 이미 비어 있고, 혀·패드·보스만 꽉 참)", "서포트 없음이 기본. 굽힘·포드 아랫면만 tree 서포트 + 브림 8 (manifest meta.print.supports)"),
    ("vase", "승강타 · 방향타 (rev3 유지)", "1줄 0.45 (단일 벽)", "0 / 0 (끝 리브는 모델에 있음)", "0 %",
     "힌지 띠 · 혼 보스 · 토크 키 둘레 modifier 100 %"),
    ("light", "방화벽 · FC 판 (rev3 그대로 남은 2개 — 동체 담당이 gyroid 로 옮길 것)", "3줄 1.2 (착륙장치 4줄 1.6)", "4 / 4",
     "15 % 자이로이드 (착륙장치 25 %)", "인서트 보스 · 소켓 · 볼트 자리 둘레 modifier 100 %"),
]
SLICER_COMMON = ("공통: 재료는 일반 PLA 하나, 노즐 0.4, 층 0.2, 노즐 205–215 °C, 베드 60 °C, 냉각 100 %, 이음면은 솔기(seam) 뒤쪽. "
                 "STL 은 이미 출력 방향으로 놓여 있으니 돌리지 마세요(대각 배치 파트는 rz 각도대로). "
                 "gyroid 무게는 Bambu Studio 슬라이스로 보정(날개 ±3 %, 블록 ±5 %, tools/slice_calibrate.py), 그 밖은 추정 ±15 %.")

POWER = [  # (품목, 사양, 기체 쪽 자리, 상태)
    ("리프트 모터 ×4", "T-MOTOR MN501-S 360KV, 6S, 18″ 프롭 (사용자 보유)", "구입 붐 클램프 모터 마운트 (bought_lift_mount_M1–M4 참조)", "바닥 PCD [확인 필요 B5]"),
    ("푸셔 모터", "T-MOTOR AT3520 KV550, 6S, APC 12×10E", "시판 마운트 + PLA 방화벽 (fus_firewall)", "마운트 구멍 패턴 [확인 필요 B9]"),
    ("배터리", "Tattu G-Tech 6S 22000 mAh 30C LiPo 1개, 약 2460 g, 제조사 206 × 91 × 61 mm, XT90-S", "코 조각 외피 일체 받침 (길이 215 · 폭 91 로 잡음) + 벨크로 끈 2", "치수 [확인 필요 B10] (computeDesign 프리셋 215 × 95 × 65)"),
    ("서보", "보조익 25 g급 ≥ 5 kg·cm, 승강타·방향타 9–13 g 슬림 ≥ 1.5 kg·cm (iface_ctrl.SERVO_CLASS)", "조종면 앞 고정면 속 자리 + 나사 덮개", "모델 [확인 필요 B11]"),
]


def mass_budget(man: dict, inputs: dict) -> dict:
    """전체 무게 예산: 출력물 = CAD 매니페스트 합, 카본·전자·배터리 = computeDesign 항목, 볼트·인서트 = 개수 × 단위 무게.
    제자리 비행 · 순항 시간은 computeDesign 의 전력(PhovE, Pcr)을 무게 비로 다시 맞춘 추정값."""
    import geom
    g = geom.load(**{k: v for k, v in inputs.items() if k in ("b", "mPlane", "mVtol")})
    P = g.parts
    items = P["items"]
    printed = {}
    for n, e in man["parts"].items():
        if n.startswith("_"):
            continue
        q = int(e.get("meta", {}).get("qty", 1) or 1)
        k = "LW-PLA" if e["material"] == "LW" else "PLA"
        printed[k] = printed.get(k, 0.0) + _pm(e) * q
    bought = sum(float((e.get("meta") or {}).get("mass_g", 0)) for n, e in man.get("refs", {}).items() if is_bought(n, e))
    n_bought = sum(1 for n, e in man.get("refs", {}).items() if is_bought(n, e))
    _, bsum, n_ins = fastener_bom(man)
    n_scr = sum(bsum.values())
    hw = n_ins * 0.45 + sum(q * (0.35 + 0.045 * L) for L, q in bsum.items())   # 인서트 0.45 g, M3 강 볼트 ≈ 0.35 + 0.045·L g
    rows = [("출력물 일반 PLA", printed.get("PLA", 0.0) + printed.get("LW-PLA", 0.0)),
            (f"구입 리프트 모터 마운트 ×{n_bought}", bought), (f"M3 볼트 {n_scr} + 인서트 {n_ins}", hw)]
    rows += [(it["n"], it["g"]) for it in items if it["n"].startswith("카본")]
    skip = ("출력물", "동체 내부", "붐 리브", "조인트블록", "방화벽", "리프트 모터 마운트", "접착제", "카본", "배터리")
    rows += [(it["n"], it["g"]) for it in items if not any(k in it["n"] for k in skip)]
    bat = next(it for it in items if it["n"].startswith("배터리"))
    rows.append((bat["n"], bat["g"]))
    tot = sum(v for _, v in rows)
    m0 = float(g.inputs["mVtol"]) * 1000
    E = float(P["cells"]) * 3.7 * float(P["mAh"]) / 1000            # Wh (공칭)
    Euse = 0.8 * E
    Ph = 4 * float(P["PhovE"]) * (tot / m0) ** 1.5                    # 제자리 비행 전력 (W, 전기)
    Pc = float(P["Pcr"]) * (tot / m0)                                 # 순항 전력 (W)
    o = P["o"]
    t_hov = Euse / Ph * 60
    t_cr = max(0.0, Euse - Ph * float(o["hoverS"]) / 3600) / Pc * 60
    return {"rows": [(n, round(v)) for n, v in rows], "total_g": round(tot), "design_mVtol_g": round(m0),
            "battery": f"{int(P['cells'])}S {int(P['mAh'])} mAh LiPo ({E:.0f} Wh, 80 % 사용 {Euse:.0f} Wh, {bat['g']:.0f} g)",
            "P_hover_W": round(Ph), "P_cruise_W": round(Pc), "V_cruise": P["Vcr"],
            "t_hover_only_min": round(t_hov, 1), "t_cruise_min_after_hover": round(t_cr, 1), "hover_s": o["hoverS"],
            "note": "출력물 무게는 슬라이서 설정(벽·채움)에 따라 ±15 %. 전력은 computeDesign 값(설계 무게 기준)을 무게 비로 환산 — 제자리 ∝ m^1.5, 순항 ∝ m"}



def _slice_lookup(out_dir: Path) -> dict:
    """out/slice_rev3_1.json (tools/slice_mod.py) → {파트: (modifier 포함 슬라이스 g, 슬라이스 시각 epoch)}. 없으면 {}.
    rev3.3b: out/slice_wing3.json (날개 3 % 다시 슬라이스) 이 있으면 그 값을 덮어씀. 시각은 STALE 표시용 (STL 이 더 새로우면)."""
    res = {}
    for fn in ("slice_rev3_1.json", "slice_wing3.json"):
        try:
            d = json.loads((out_dir / fn).read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        try:
            ts = time.mktime(time.strptime(d.get("time", ""), "%Y-%m-%dT%H:%M:%S"))
        except Exception:  # noqa: BLE001
            ts = 0.0
        for r in d.get("parts", d.get("rows", [])) if isinstance(d.get("parts", d.get("rows")), list) else []:
            g = r.get("mod_g") if r.get("mod_g") is not None else r.get("plain_g")
            if g is not None:
                res[r["name"]] = (g, ts)
    return res


def _mirror_name(n: str) -> str:
    """왼쪽 파트 이름 → 오른쪽 짝 (ail_L1 → ail_R1, wing_OL2 → wing_OR2, tail_fin_L → tail_fin_R)"""
    m = re.sub(r"_L(\d*)$", lambda g: "_R" + g.group(1), n)
    return m if m != n else re.sub(r"_([A-Z])L(\d*)$", lambda g: "_" + g.group(1) + "R" + g.group(2), n)


def _part_slicer_rows(items, modname, out_dir: Path, E) -> str:
    """파트별 슬라이서 설정 표 행: 벽 · 윗/아랫면 · 채움 · modifier · 모델 g · 슬라이스 g"""
    sl = _slice_lookup(out_dir)
    rows = []
    for mod, n, e in items:
        sp = e.get("slicer_profile") or {}
        con = e.get("construction", "")
        if con == "solid" or not sp:
            walls, tb, fill = "4", "5 / 5", "100 %"
        else:
            walls = str(sp.get("walls", "-"))
            tb = f"{sp['top']} / {sp['bottom']}" if "top" in sp else ("3 / 3" if con == "shell" else "4 / 4")
            f = float(sp.get("infill", 0) or 0)
            pat = sp.get("pattern", "-")
            fill = (f"{pat} {f * 100:.0f} %" if pat not in ("-", "", None) else f"{f * 100:.0f} %")
            if con == "shell":
                fill += " (모델이 실제 외피 · 리브)"
            elif con == "vase":
                fill += " (단일 벽)"
        mstl = e.get("modifier_stl")
        mtxt = (f"{mstl.split('/')[-1]} ({float(e.get('modifier_mm3') or 0) / 1000:.1f} cm³)" if mstl else "—")
        sg = sl.get(n) or sl.get(_mirror_name(n))
        sgt = "—"
        if sg is not None and isinstance(sg[0], (int, float)):
            sgt = f"{sg[0]:.1f}"
            stl = out_dir / "stl" / f"{n}.stl"
            if stl.exists() and sg[1] and stl.stat().st_mtime > sg[1] + 60:
                sgt += " (STALE)"   # rev3.3b: 슬라이스가 STL 보다 오래됨 (날개 출력 리뷰 D2)
        rows.append(f"<tr data-mod='{mod}'><td>{E(modname.get(mod, mod))}</td><td class='mono'>{E(n)}</td><td>{E(con)}</td>"
                    f"<td class='num'>{E(walls)}</td><td class='num'>{E(tb)}</td><td>{E(fill)}</td><td class='mono'>{E(mtxt)}</td>"
                    f"<td class='num'>{_pm(e):.1f}</td><td class='num'>{sgt}</td></tr>")
    return "".join(rows)

def pitot_print_html(E) -> str:
    """피토 구입품 (rev3.3b: 파트는 기본 out/ 표에 있음, out_pitot 표는 뺌) — out_pitot/pitot_variant.json · pitot_iface.json 이 있을 때만 (통합 담당)"""
    d = CAD_DIR / "out_pitot"
    try:
        v = json.loads((d / "pitot_variant.json").read_text(encoding="utf-8"))
        pi = json.loads((d / "pitot_iface.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    s, p, c = pi["sensor"], pi["pitot"], pi["R"]["cable"]
    buy = [(s["model"], "2", s["shop"]), ("피토 머리", "2", p["head"]),
           (f"카본관 {p['ext_od']:g}×{p['ext_id']:g} (연장관)", f"2 × {pi['R']['station']['ext_tube_len']} mm", p["protrusion_rule"]),
           (f"실리콘 튜브 ID {pi['tube']['id']:g} / OD {pi['tube']['od']:g}", "4가닥", "센서 동봉 40 cm 로 모자라면"),
           ("JST-GH 4P CAN 선", "2", c["buy"]), ("M3×8 + 인서트 (덮개)", "4 + 4", "덮개 2개 × 2 — 위 볼트 표에는 없음 (기본판 기준)")]
    brow = "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td><td>{E(cc)}</td></tr>" for a, b, cc in buy)
    return f"""
<h2>대기속도계 2개 — 양쪽 날개 피토 (기본 빌드에 포함, rev3.3)</h2>
<p class="mut">피토 파트(OR2/OL2 소켓 · 통로, <span class="mono">pitot_cover_R/L</span>, 동체 통로)는 <b>위 표(out/)에 이미 들어 있어요</b> — 날개 3 % 무게 · 슬라이스도 위 표 값.
끄려면 <span class="mono">WING_PITOT=0 FUS_PITOT=0</span>. 옛 스위치판 결과 <span class="mono">out_pitot/</span>(5 % 시절)은 쓰지 마세요. 구입품 +{pi['mass_total_g']} g (추정). 설치·배선: build_guide.html 4-12.</p>
<div class="wrap"><table><thead><tr><th>구입품 (대기속도계 2개)</th><th>수량</th><th>메모 · 출처</th></tr></thead><tbody>{brow}</tbody></table></div>
"""


def write_print_list(man, rep, path: Path, inputs, out_dir: Path):
    E = lambda s: html.escape(str(s))
    rows = []
    tot_mass, tot_time, tot_n = {}, 0.0, 0
    mods = ["wing", "nodes", "fuselage", "tail", "small"]
    modname = {"wing": "주익", "nodes": "노드 · 모터 마운트 · 방화벽", "fuselage": "동체", "tail": "꼬리", "small": "작은 파트"}
    items = sorted(((module_of(n, e), n, e) for n, e in man["parts"].items() if not n.startswith("_")),
                   key=lambda r: (mods.index(r[0]) if r[0] in mods else 9, r[1]))
    for mod, n, e in items:
        q = int(e.get("meta", {}).get("qty", 1) or 1)
        th = est_time_h(e)
        tot_time += th * q
        tot_n += q
        tot_mass[e["material"]] = tot_mass.get(e["material"], 0) + _pm(e) * q
        o = e["orientation"]
        meta = e.get("meta", {})
        note = meta.get("print_note") or meta.get("print") or ""
        if not isinstance(note, str):
            note = ""
        ok = rep["bed"].get(n, {}).get("ok", False)
        rzs = f" rz {float(e['rz']):.0f}°" if e.get("rz") else ""
        rows.append(f"<tr data-mod='{mod}'><td>{E(modname.get(mod, mod))}</td><td class='mono'>{E(e['stl'].split('/')[-1])}</td><td>{E(e['material_name'])}</td>"
                    f"<td>{E(e['construction'])}</td><td class='num'>{q}</td><td class='mono'>{E(o if len(str(o)) < 12 else '회전')}"
                    f"{rzs}</td>"
                    f"<td class='num'>{'×'.join(f'{v:.0f}' for v in e['bbox_print'])}</td><td class='num'>{_pm(e):.1f}</td>"
                    f"<td class='num'>{th:.1f}</td><td class='{'ok' if ok else 'bad'}'>{'통과' if ok else '초과'}</td><td class='note'>{E(note)}</td></tr>")
    bolts, bsum, n_ins = fastener_bom(man)
    carb = carbon_list(man)
    other = {}
    for n, e in man["parts"].items():
        if n.startswith("_"):
            continue
        q = int(e.get("meta", {}).get("qty", 1) or 1)
        for h in e.get("hardware_detail", []):
            if h["kind"] in ("magnet", "nut", "dowel"):
                key = {"magnet": "자석 Ø6×3 N52", "nut": "M3 나일록 너트", "dowel": "정렬봉 Ø3×20 (카본봉 잘라 씀)"}[h["kind"]]
                other[key] = other.get(key, 0) + q
    other["자석 Ø6×3 N52"] = other.get("자석 Ø6×3 N52", 0)
    if "M3 나일록 너트" in other:
        pass
    n_nyloc = sum(b["qty"] for b in bolts if "나일록" in b["joint"])
    other["M3 나일록 너트"] = max(other.get("M3 나일록 너트", 0), n_nyloc)
    if other.get("정렬봉 Ø3×20 (카본봉 잘라 씀)"):
        other["정렬봉 Ø3×20 (카본봉 잘라 씀)"] //= 2       # 구멍 2개 = 봉 1개
    chk = rep["summary"]
    tot_mass_s = " · ".join(f"{k} {v:.0f} g" for k, v in sorted(tot_mass.items(), key=lambda x: -x[1]))
    total_mass = sum(tot_mass.values())
    bolt_rows = "".join(f"<tr><td>M3×{L}</td><td class='num'>{q}</td></tr>" for L, q in bsum.items())
    bolt_detail = "".join(f"<tr><td>M3×{b['len']}</td><td class='num'>{b['qty']}</td><td class='mono'>{E(b['joint'])}</td><td>{E(b['label'])}</td></tr>" for b in bolts)
    carb_rows = "".join(f"<tr><td>{E(c['what'])}</td><td class='num'>{c['len']}</td><td class='num'>{c['qty']}</td><td class='mono'>{E(c['name'])}</td></tr>" for c in carb)
    oth_rows = "".join(f"<tr><td>{E(k)}</td><td class='num'>{v}</td></tr>" for k, v in other.items() if v)
    n_mod = {}
    for mod, n, e in items:
        n_mod[mod] = n_mod.get(mod, 0) + int(e.get("meta", {}).get("qty", 1) or 1)
    simp_rows = "".join(f"<tr><td>{E(a)}</td><td class='num'>{b}</td><td class='num'>{n_mod.get(c, 0)}</td><td>{E(d)}</td></tr>" for a, b, c, d in SIMPLIFY) + f"<tr><td><b>합계</b></td><td class='num'><b>{sum(r[1] for r in SIMPLIFY)}</b></td><td class='num'><b>{sum(n_mod.get(r[2], 0) for r in SIMPLIFY)}</b></td><td></td></tr>"
    part_slicer_rows = _part_slicer_rows(items, modname, out_dir, E)
    slicer_rows = "".join(f"<tr><td class='mono'>{E(a)}</td><td>{E(b)}</td><td>{E(c)}</td><td>{E(d)}</td><td>{E(e_)}</td><td>{E(f_)}</td></tr>" for a, b, c, d, e_, f_ in SLICER)
    pitot_html = pitot_print_html(E)
    power_rows = "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td><td>{E(c)}</td><td>{E(d)}</td></tr>" for a, b, c, d in POWER)
    steps = "".join(f"<li><b>{E(a)}</b> — {E(b)}</li>" for a, b in ASSEMBLY_ORDER)
    mb = rep.get("mass_budget")
    if mb:
        budget_html = ("<div class='wrap'><table><thead><tr><th>항목</th><th>g</th></tr></thead><tbody>"
                       + "".join(f"<tr><td>{E(n)}</td><td class='num'>{v}</td></tr>" for n, v in mb["rows"])
                       + f"<tr><td><b>합계 (VTOL 이륙 무게)</b></td><td class='num'><b>{mb['total_g']}</b></td></tr></tbody></table></div>"
                       + f"<p class='mut'>배터리 {E(mb['battery'])} · 제자리 비행 전력 ≈ {mb['P_hover_W']} W → 제자리만 ≈ {mb['t_hover_only_min']} 분 · "
                       f"순항 {mb['V_cruise']} m/s 전력 ≈ {mb['P_cruise_W']} W → 이착륙 제자리 {mb['hover_s']} 초 뒤 순항 ≈ {mb['t_cruise_min_after_hover']} 분. {E(mb['note'])}</p>")
    else:
        budget_html = ""
    inp = ", ".join(f"{k} {v}" for k, v in inputs.items())
    imgs = "".join(f"<figure><img src='{E(os.path.relpath(out_dir / 'img' / f'assembly_{v}.png', path.parent).replace(os.sep, '/'))}' alt='{v}'><figcaption>{c}</figcaption></figure>"
                   for v, c in (("iso", "등각"), ("top", "위"), ("side", "옆"), ("front", "앞")))
    doc = f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>쿼드플레인 출력 목록</title>
<style>
:root{{--bg:#f7f7f5;--fg:#1d1d1f;--mut:#6b6b70;--line:#dcdcd8;--card:#fff;--ok:#167a3e;--bad:#b42318;--acc:#2b59c3}}
@media (prefers-color-scheme: dark){{:root:not([data-theme="light"]){{--bg:#151517;--fg:#ececee;--mut:#9a9aa2;--line:#33333a;--card:#1d1d21;--ok:#4cc27a;--bad:#ff6b5e;--acc:#7da2ff}}}}
:root[data-theme="dark"]{{--bg:#151517;--fg:#ececee;--mut:#9a9aa2;--line:#33333a;--card:#1d1d21;--ok:#4cc27a;--bad:#ff6b5e;--acc:#7da2ff}}
body{{background:var(--bg);color:var(--fg);font:15px/1.55 "Pretendard","Malgun Gothic",system-ui,sans-serif;margin:0;padding:24px 16px}}
main{{max-width:1200px;margin:0 auto}} h1{{font-size:26px;margin:0 0 4px}} h2{{font-size:19px;margin:32px 0 10px;border-bottom:1px solid var(--line);padding-bottom:6px}}
.mut{{color:var(--mut)}} .kpi{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;margin:16px 0}}
.kpi div{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 12px}} .kpi b{{display:block;font-size:20px}}
.wrap{{overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:8px}}
table{{border-collapse:collapse;width:100%;font-size:13px}} th,td{{padding:5px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}}
th{{position:sticky;top:0;background:var(--card)}} .num{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
.mono{{font-family:Consolas,monospace;font-size:12px}} .ok{{color:var(--ok)}} .bad{{color:var(--bad);font-weight:600}} .note{{color:var(--mut);font-size:12px;min-width:220px}}
.grid2{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}}
figure{{margin:0}} img{{max-width:100%;border:1px solid var(--line);border-radius:8px;background:#fff}} .figs{{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:10px}}
ol li{{margin:4px 0}} select{{font:inherit;padding:3px 6px}}
</style></head><body><main>
<h1>쌍붐 쿼드플레인 — 출력 목록</h1>
<p class="mut">설계 입력: {E(inp)} · 만든 때 {E(datetime.datetime.now().strftime('%Y-%m-%d %H:%M'))} · build123d 코드 CAD (Fusion · MCP 안 씀) · 출력 한계 240×240×240 (대각 배치 허용)</p>
<div class="kpi">
<div>출력 파트<b>{tot_n} 개</b><span class="mut">STL {len(items)} 종</span></div>
<div>추정 무게<b>{total_mass:.0f} g</b><span class="mut">{E(tot_mass_s)}</span></div>
<div>추정 출력 시간<b>{tot_time:.0f} 시간</b><span class="mut">대략값</span></div>
<div>M3 인서트<b>{n_ins} 개</b><span class="mut">Ø4.2 · 깊이 6.7 · 챔퍼 1×45°</span></div>
<div>M3 볼트<b>{sum(bsum.values())} 개</b><span class="mut">통과 Ø3.5 · 머리 Ø6.0×3.2</span></div>
<div>검사<b class="{'ok' if chk['all_ok'] else 'bad'}">{'모두 통과' if chk['all_ok'] else '문제 있음'}</b><span class="mut">간섭 {chk['n_interf']} · 베드 초과 {chk['n_bed_bad']} · 구멍 {chk['n_hole_bad']}/{chk['n_holes']}</span></div>
</div>
<div class="figs">{imgs}</div>

<h2>출력 파트 (STL)</h2>
<p class="mut">무게 = 부피 × 밀도 × 채움 (vase 는 겉넓이 × 벽 두께). 시간은 압출 부피 ÷ 실효 압출량(PLA 8 mm³/s) × 1.3 + 6 분 — 슬라이서 값과 다를 수 있어요. 방향: Z = 모델 그대로, X / Y = 그 축을 위로, 회전 = 모듈이 정한 방향 (STL 은 이미 출력 방향으로 놓여 있어요).
<label>묶음 <select id="f"><option value="">전체</option>{''.join(f'<option value="{m}">{modname[m]}</option>' for m in mods)}</select></label></p>
<div class="wrap"><table id="t"><thead><tr><th>묶음</th><th>STL</th><th>재료</th><th>방식</th><th>수량</th><th>방향</th><th>출력 크기 mm</th><th>g/개</th><th>시간 h/개</th><th>베드</th><th>출력 메모</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>

<h2>슬라이서 설정 (방식별)</h2>
<div class="wrap"><table><thead><tr><th>방식</th><th>파트</th><th>벽</th><th>윗/아랫면 층</th><th>채움</th><th>modifier · 서포트</th></tr></thead><tbody>{slicer_rows}</tbody></table></div>
<p class="mut">{E(SLICER_COMMON)}</p>
<h3>파트별 슬라이서 설정</h3>
<p class="mut">manifest 의 <span class="mono">slicer_profile</span> 그대로예요. modifier 칸에 STL 이 있으면 같은 원점으로 불러와 그 부피만 채움 100 % 로 바꾸세요(Bambu/Orca: 파트 오른쪽 클릭 → 수정자 추가 → STL 불러오기 → 채움 100 %).
슬라이스 g = Bambu Studio 2.5 CLI 계산값(modifier 포함, <span class="mono">out/slice_rev3_1.json</span>, 날개는 3 % 로 다시 슬라이스한 <span class="mono">out/slice_wing3.json</span>, 왼쪽은 오른쪽 값) — 실제 출력해서 잰 값이 아니에요. (STALE) = 슬라이스가 지금 STL 보다 오래된 값.</p>
<div class="wrap"><table><thead><tr><th>묶음</th><th>파트</th><th>방식</th><th>벽 (줄)</th><th>윗/아랫면 층</th><th>채움</th><th>modifier 100 %</th><th>모델 g</th><th>슬라이스 g</th></tr></thead><tbody>{part_slicer_rows}</tbody></table></div>

<h2>모터 · 배터리 · 서보 (구입품)</h2>
<div class="wrap"><table><thead><tr><th>품목</th><th>사양</th><th>기체 쪽 자리</th><th>상태</th></tr></thead><tbody>{power_rows}</tbody></table></div>
{pitot_html}

<h2>볼트 · 인서트 · 기타 하드웨어</h2>
<div class="grid2">
<div class="wrap"><table><thead><tr><th>M3 볼트 길이</th><th>수량</th></tr></thead><tbody>{bolt_rows}
<tr><td><b>M3 열압입 인서트</b> (M3×5.7)</td><td class="num"><b>{n_ins}</b></td></tr></tbody></table></div>
<div class="wrap"><table><thead><tr><th>기타</th><th>수량</th></tr></thead><tbody>{oth_rows}</tbody></table></div>
</div>
<details><summary>볼트별 자리 ({len(bolts)})</summary><div class="wrap"><table><thead><tr><th>볼트</th><th>수</th><th>자리</th><th>구멍 이름</th></tr></thead><tbody>{bolt_detail}</tbody></table></div></details>
<p class="mut">볼트 길이는 같은 축의 통과 구멍 → 인서트 거리 + 물림 5 mm 로 계산해 표준 길이로 올렸어요 (구멍 이름에 길이가 적힌 것은 그 값). 서보 탭 M2 태핑, FC 20×20 M2 는 따로예요.</p>

<h2>전체 무게 예산 · 비행 시간 (추정)</h2>
{budget_html}
<h2>카본 절단 목록</h2>
<div class="wrap"><table><thead><tr><th>품목</th><th>길이 mm</th><th>수량</th><th>참조 STEP</th></tr></thead><tbody>{carb_rows}</tbody></table></div>
<p class="mut">길이는 참조 솔리드 기준이에요. 자르기 전에 실물 맞춤으로 1–2 mm 여유를 두세요. 정렬봉 Ø3×20 은 위 하드웨어 표에 있어요.</p>

<h2>rev2 → rev3 파트 수</h2>
<div class="wrap"><table><thead><tr><th>묶음</th><th>rev2 (개)</th><th>rev3 (개)</th><th>바꾼 것</th></tr></thead><tbody>{simp_rows}</tbody></table></div>
<p class="mut">접착 이음: rev3.8 부터 동체 외피 조각 사이 3곳만 (CR-B1, 2액 에폭시). 나머지는 모두 M3 나사 + 인서트(핀·스파로 정렬). 구입품으로 바꾼 리프트 모터 마운트 4개는 출력 파트 수에서 뺐어요. 지금 볼트 길이 {len(bsum)}종 · {sum(bsum.values())}개.</p>

<h2>조립 순서</h2>
<ol>{steps}</ol>

<h2>검사 결과</h2>
<ul>
<li>출력 파트끼리 겹침 (교차 부피 &gt; {INTERFERENCE_TOL} mm³): <b class="{'ok' if not rep['interf'] else 'bad'}">{len(rep['interf'])} 쌍</b> (bbox 가 겹치는 {rep['n_pairs']} 쌍을 계산)</li>
<li>출력 파트와 카본 참조 겹침: <b class="{'ok' if not rep['interf_ref'] else 'bad'}">{len(rep['interf_ref'])} 쌍</b></li>
<li>베드 240 초과 (대각 배치 허용): <b class="{'ok' if not chk['n_bed_bad'] else 'bad'}">{chk['n_bed_bad']}</b> · 가장 빠듯한 파트 {E(chk['tightest'])}</li>
<li>구멍 실측 (인서트 · 볼트 · 봉 구멍 {chk['n_holes']}개를 단면에서 재봄): 규칙과 다름 <b class="{'ok' if not chk['n_hole_bad'] else 'bad'}">{chk['n_hole_bad']}</b></li>
</ul>
{('<div class="wrap"><table><thead><tr><th>A</th><th>B</th><th>mm³</th></tr></thead><tbody>' + ''.join(f"<tr><td class='mono'>{E(h['a'])}</td><td class='mono'>{E(h['b'])}</td><td class='num'>{h['volume_mm3']}</td></tr>" for h in rep['interf'] + rep['interf_ref']) + '</tbody></table></div>') if rep['interf'] or rep['interf_ref'] else ''}
<p class="mut">파일: STL = out/stl (출력 방향), STEP = out/step (기체 좌표), 전체 조립 = out/quadplane_assembly.step, 자세한 검사 = out/assembly_report.json</p>
</main>
<script>
const f=document.getElementById('f');
try{{const v=localStorage.getItem('plf');if(v)f.value=v;}}catch(e){{}}
function ap(){{for(const r of document.querySelectorAll('#t tbody tr'))r.style.display=(!f.value||r.dataset.mod===f.value)?'':'none';try{{localStorage.setItem('plf',f.value)}}catch(e){{}}}}
f.addEventListener('change',ap);ap();
</script></body></html>"""
    path.write_text(doc, encoding="utf-8")
    return path


# ====================================================================== main
def main(argv=None):
    ap = argparse.ArgumentParser(description="전체 빌드 + 조립 + 검사")
    ap.add_argument("--b", type=float, default=None, help="날개폭 mm (기본 2050)")
    ap.add_argument("--mp", default=None, help="고정익 무게 kg (기본 geom.DEFAULT_INPUTS)")
    ap.add_argument("--mv", default=None, help="VTOL 무게 kg (기본 geom.DEFAULT_INPUTS, 'auto' 가능)")
    ap.add_argument("--only", default="", help="다시 만들 모듈: wing,nodes,tail,fuselage,small")
    ap.add_argument("--skip-build", action="store_true", help="모듈 실행 없이 조립 · 검사만")
    ap.add_argument("--reuse-fus", action="store_true", help="동체 BREP 캐시 사용")
    ap.add_argument("--no-img", action="store_true")
    ap.add_argument("--no-holes", action="store_true")
    a = ap.parse_args(argv)

    inputs = dict(DEFAULT)
    if a.b is not None:
        inputs["b"] = a.b
    if a.mp is not None:
        inputs["mPlane"] = float(a.mp)
    if a.mv is not None:
        inputs["mVtol"] = a.mv if a.mv == "auto" else float(a.mv)
    is_default = inputs == DEFAULT
    if is_default:
        out_dir = CAD_DIR / "out"
    else:
        out_dir = CAD_DIR / f"out_b{inputs['b']:g}_mp{inputs.get('mPlane', 'auto')}_mv{inputs['mVtol']}"
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["MPLBACKEND"] = "Agg"
    if not is_default:
        gi = {k: (int(v) if k == "b" and float(v).is_integer() else v) for k, v in inputs.items()}
        if gi.get("mVtol") == "auto":
            gi.pop("mPlane", None)
        env["CAD_INPUTS"] = json.dumps(gi)
        env["CAD_OUT"] = str(out_dir)
        os.environ.update({"CAD_INPUTS": env["CAD_INPUTS"], "CAD_OUT": env["CAD_OUT"]})
    else:
        env.pop("CAD_INPUTS", None); env.pop("CAD_OUT", None)
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"설계 입력 {inputs} → {out_dir}")
    t0 = time.time()
    build_res = {}
    if not a.skip_build:
        mods = [m for m in a.only.split(",") if m] or [k for k, _ in MODULES]
        build_res = run_modules(mods, env, out_dir, reuse_fus=a.reuse_fus)

    sys.path.insert(0, str(CAD_DIR))
    man = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
    if PLA_ONLY:
        ch = enforce_pla(man, out_dir / "manifest.json")
        if ch:
            print(f"[재료] PLA 로 바꿈 {len(ch)} 파트: " + ", ".join(f"{n}({m})" for n, m in ch), flush=True)
    print("[조립] STEP 읽기 ...", flush=True)
    parts, refs = load_shapes(out_dir, man)
    print(f"        출력 파트 {len(parts)}, 카본 참조 {len(refs)}", flush=True)
    asm = write_assembly(parts, refs, man, out_dir / "quadplane_assembly.step")
    print(f"        → {asm}", flush=True)

    print("[검사] 간섭 ...", flush=True)
    P = {n: _solid(s) for n, s in parts.items()}
    lg = lambda m: print(m, flush=True)
    interf, n_pairs = interferences(P, INTERFERENCE_TOL, log=lg)
    Rf = {n: _solid(s) for n, s in refs.items()}
    interf_ref, _ = interferences(P, REF_TOL, against=Rf, log=lg)
    for h in interf + interf_ref:
        print(f"        겹침 {h['a']} × {h['b']}: {h['volume_mm3']} mm³")
    print(f"        bbox 겹침 {n_pairs} 쌍 중 실제 겹침 {len(interf)}, 참조와 {len(interf_ref)}", flush=True)
    bed = bed_check(out_dir, man)
    bed_bad = {n: r for n, r in bed.items() if not r["ok"]}
    tight = min(bed.items(), key=lambda kv: kv[1].get("slack", 1e9)) if bed else ("", {})
    print(f"[검사] 베드: {len(bed) - len(bed_bad)}/{len(bed)} 통과, 가장 빠듯 {tight[0]} 여유 {tight[1].get('slack')}", flush=True)
    holes, hole_bad = ([], []) if a.no_holes else hole_check(P, man)
    print(f"[검사] 구멍 실측 {len(holes)} 개, 문제 {len(hole_bad)}", flush=True)
    for r in hole_bad[:40]:
        print("        ", r["part"], r["kind"], r["label"], r["pos"], r["errs"])
    rep = {"inputs": inputs, "out_dir": str(out_dir), "build": build_res, "n_parts": len(parts), "n_refs": len(refs),
           "interf": interf, "interf_ref": interf_ref, "n_pairs": n_pairs, "bed": bed, "holes": holes,
           "summary": {"n_interf": len(interf) + len(interf_ref), "n_bed_bad": len(bed_bad), "n_holes": len(holes),
                       "n_hole_bad": len(hole_bad), "tightest": f"{tight[0]} (여유 {tight[1].get('slack')} mm)",
                       "build_fail": [k for k, v in build_res.items() if v["rc"] != 0]}}
    rep["summary"]["all_ok"] = not (interf or interf_ref or bed_bad or hole_bad or rep["summary"]["build_fail"])
    try:
        rep["mass_budget"] = mass_budget(man, inputs)
        mb = rep["mass_budget"]
        print(f"[무게] 합계 {mb['total_g']} g (설계 {mb['design_mVtol_g']}), 제자리만 {mb['t_hover_only_min']} 분, 순항 {mb['t_cruise_min_after_hover']} 분", flush=True)
    except Exception as ex:  # noqa: BLE001
        print("[무게] 계산 실패:", ex, flush=True)
    try:   # 모듈별 출력물 무게 예산 (cadlib.MASS_BUDGET_G) + 전체 관문 (rev3.3: 목표 2300 · 관문 2500 @ b 2050, cadlib.printed_gate)
        import cadlib as _cl
        rep["module_budget"] = _cl.budget_report(man, float(inputs["b"]))
        mbr = rep["module_budget"]
        print(f"[예산] 출력물 {mbr['total_g']} g (목표 {mbr['target_g']} · 관문 {mbr['gate_g']}): "
              + ", ".join(f"{k} {v['g']:.0f}/{v['target']} {v['status']}" for k, v in mbr["modules"].items()), flush=True)
        rep["summary"]["printed_over_gate"] = mbr["total_g"] > mbr["gate_g"]
    except Exception as ex:  # noqa: BLE001
        print("[예산] 계산 실패:", ex, flush=True)
    (out_dir / "assembly_report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    if not a.no_img:
        tag = f"(b {inputs['b']:g})"
        print("[그림]", *render(P, Rf, man, out_dir / "img", tag), sep="\n        ", flush=True)
    pl = (CAD_DIR / "print_list.html") if is_default else (out_dir / "print_list.html")
    write_print_list(man, rep, pl, inputs, out_dir)
    print(f"[목록] {pl}")
    print(f"끝 {time.time() - t0:.0f} s — {'모두 통과' if rep['summary']['all_ok'] else '문제 있음'}: {rep['summary']}")
    return 0 if rep["summary"]["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
