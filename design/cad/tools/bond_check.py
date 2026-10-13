"""bond_check.py — 동체 조각 접착 이음 점검 (CR-B1, 계획서 C-5 1~8 · H3)

무엇을 보나 (이음 3곳 = iface_wing_fus.fus_cuts(g): x 207 · 414 · 651)
  x 207  σ 0  : 따로 출력한 U 띠 (fus_bond_band_x207, 옛 이름 fus_coupler_x207) ↔ 받는 조각 fus_nose_1 · fus_nose_2 (양쪽)
  x 414  σ +1 : fus_nose_2 뒤끝 슬리브 → fus_centre 속
  x 651  σ −1 : fus_tail 앞끝 슬리브 → fus_centre 속
  (σ 와 조각은 parts_fus_shell.joint_dir 와 같은 규칙 — 합친 중앙 조각 앞 = 코 마지막 조각 슬리브, 뒤 = 꼬리 슬리브)

  1 틈       슬리브(띠) 바깥면 ↔ 받는 조각 외피 안쪽면, 겹침 안 3 단면 × 둘레 64 광선, 법선 거리 = BOND_GAP ± 0.05
  2 겹침     슬리브가 분할면에서 BOND_L − 0.5 이상 나감 (bbox + 끝 단면에 슬리브가 가운데 단면의 90 % 이상 남음)
  3 덧붙임   받는 조각에서 분할면 ~ BOND_L + 2 안에 슬리브와 겹치는 것 없음: 겹침 부피 ≤ 0.1 mm³ (메시 불리언)
             + 슬리브가 있는 광선에서 받는 외피 안쪽으로 다른 면 (리브·패드·클립) 이 없음
  4 띠 윗끝  x 207 띠 max z ≤ 이음선 seamZ − 1.6
  5 접착 면적 (mm², 슬리브 바깥 둘레 × 겹침 — 기록만) + 렌즈 맞대기 면적
  6 렌즈      렌즈 구간 (실제 외형 − 포드 외형, parts_fus_shell.Oml 단면) 안 슬리브 부피 = 0 (≤ 0.05 mm³)
  7 연결     슬리브 주인 조각 = 솔리드 1개, 깃 단면 (분할면에서 1.5 안쪽) 에서 외피 겉 ↔ 슬리브 안 사이에 빈 틈 없음
  8 두께     슬리브 최소 두께 ≥ BOND_MIN_T (법선 거리, 360 광선), 1 mm² 미만 얇은 조각 없음

단면은 STEP (기체 좌표) 을 OCC 로 정확히 자른다 (BRepAlgoAPI_Section, 처짐 0.003). 부피는 manifold3d (메시 처짐 0.02).
BOND=False (rev3.7 나사 이음) 출력물에 돌리면 슬리브가 없으므로 FAIL 이 기대값이다 (계획서 3c '기대 FAIL').

사용
  python tools/bond_check.py                        # out/manifest.json → out/bond_check.json
  python tools/bond_check.py --out <경로>.json       # 다른 곳에 결과 (시험용, out/ 에 안 씀)
  python tools/bond_check.py --strict               # 불합격이면 종료코드 1
"""
from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CAD = HERE.parent
OUT = CAD / "out"
sys.path.insert(0, str(CAD))
sys.path.insert(0, str(HERE))
import asm_mesh as AM   # noqa: E402

GAP_TOL = 0.05          # 계획서 C-5 1
L_TOL = 0.5             # C-5 2
VOL_TOL = 0.1           # C-5 3 (mm³)
LENS_TOL = 0.05         # C-5 6 (mm³, 0 이어야 함 — 메시 오차만 허용)
N_RAYS = 64
N_RAYS_T = 360
SEC_DEFL = 0.003
MIN_HITS = 16           # 한 단면에서 슬리브를 만난 광선 수가 이보다 적으면 '슬리브 없음'
BAND_NAMES = ("fus_bond_band_x207", "fus_coupler_x207")


# ------------------------------------------------------------------ OCC 단면
def section_segments(shape, x, defl=SEC_DEFL):
    """x = const 평면 단면 → 선분 (M, 2, 2) [(y, z)]"""
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.GCPnts import GCPnts_QuasiUniformDeflection
    from OCP.gp import gp_Dir, gp_Pln, gp_Pnt
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    s = getattr(shape, "wrapped", shape)
    sec = BRepAlgoAPI_Section(s, gp_Pln(gp_Pnt(float(x), 0, 0), gp_Dir(1, 0, 0)), False)
    sec.Approximation(True)
    sec.Build()
    segs = []
    ex = TopExp_Explorer(sec.Shape(), TopAbs_EDGE)
    while ex.More():
        e = TopoDS.Edge_s(ex.Current())
        c = BRepAdaptor_Curve(e)
        d = GCPnts_QuasiUniformDeflection(c, defl)
        if d.IsDone() and d.NbPoints() >= 2:
            P = np.array([[d.Value(i).Y(), d.Value(i).Z()] for i in range(1, d.NbPoints() + 1)])
            segs.append(np.stack([P[:-1], P[1:]], 1))
        ex.Next()
    return np.concatenate(segs) if segs else np.zeros((0, 2, 2))


def ray_hits(segs, O, d):
    """O + t d 와 선분들의 교점 t (오름차순)"""
    if len(segs) == 0:
        return np.zeros(0)
    A, B = segs[:, 0], segs[:, 1]
    e = B - A
    den = d[0] * e[:, 1] - d[1] * e[:, 0]
    ok = np.abs(den) > 1e-12
    w = A - O
    t = np.where(ok, (w[:, 0] * e[:, 1] - w[:, 1] * e[:, 0]) / np.where(ok, den, 1), -1)
    u = np.where(ok, (w[:, 0] * d[1] - w[:, 1] * d[0]) / np.where(ok, den, 1), -1)
    h = ok & (t > 0) & (u >= -1e-9) & (u <= 1 + 1e-9)
    ts = np.sort(t[h])
    if len(ts) > 1:   # 선분 끝점에서 두 번 잡힌 것 합치기
        keep = np.r_[True, np.diff(ts) > 1e-6]
        ts = ts[keep]
    return ts


def seg_dist(p, segs):
    """점 p 에서 선분들까지 최소 거리"""
    if len(segs) == 0:
        return float("inf")
    A, B = segs[:, 0], segs[:, 1]
    e = B - A
    L2 = (e * e).sum(1)
    t = np.clip(((p - A) * e).sum(1) / np.where(L2 > 0, L2, 1), 0, 1)
    q = A + e * t[:, None]
    return float(np.sqrt(((q - p) ** 2).sum(1)).min())


def rays(n):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.c_[np.cos(a), np.sin(a)]


def sleeve_outer(segs, O, n=N_RAYS, max_t=None):
    """광선마다 가장 바깥 교점 (슬리브 바깥면) 과 그 다음 안쪽 교점 → [(k, p_out, p_in|None, n_hits)]"""
    out = []
    for k, d in enumerate(rays(n)):
        ts = ray_hits(segs, O, d)
        if max_t is not None:
            ts = ts[ts < max_t]
        if len(ts) == 0:
            continue
        p_out = O + d * ts[-1]
        p_in = O + d * ts[-2] if len(ts) >= 2 else None
        out.append((k, p_out, p_in, len(ts), ts))
    return out


# ------------------------------------------------------------------ 기준 외형 (렌즈)
def lens_tools(g):
    """(real Oml, pod Oml) — parts_fus_shell (동체 담당 소유, 읽기만). 포드 = lens_poly 없음 (계획서 C-2 H3 와 같은 정의)"""
    import parts_fus_shell as SH

    class _Pod(SH.Oml):
        def lens_poly(self, x):
            return None
    return SH.Oml(g), _Pod(g), SH


def lens_area(real, pod, x):
    """x 단면의 렌즈 구간 (실제 − 포드) shapely 도형"""
    return real.section(x).difference(pod.section(x))


def mslice(m, x):
    """manifold 메시를 x = const 로 자른 단면 → shapely (y, z). 넓이·얇은 조각·렌즈 겹침용 (메시 처짐 0.02)"""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    if m is None:
        return None
    cs = m.transform([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]]).slice(float(x))
    outer, holes = [], []
    for ring in cs.to_polygons():
        r = np.asarray(ring, float)
        if len(r) < 3:
            continue
        a = 0.5 * float(np.sum(r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1]))
        (outer if a > 0 else holes).append(Polygon(r).buffer(0))
    if not outer:
        return Polygon()
    return unary_union(outer).difference(unary_union(holes)) if holes else unary_union(outer)


def lens_ray(real, pod, x, O, d, inset):
    """이 광선이 렌즈 구간을 지나는가: 실제 외형과 포드 외형 (inset 안쪽) 의 가장 바깥 교점이 0.05 넘게 다름"""
    if real is None:
        return False
    from shapely.geometry import LineString
    ln = LineString([tuple(O), tuple(O + d * 600.0)])

    def far(poly):
        h = ln.intersection(poly.exterior)
        pts = [h] if h.geom_type == "Point" else list(getattr(h, "geoms", []))
        pts = [q for q in pts if q.geom_type == "Point"]
        return max((float(np.hypot(q.x - O[0], q.y - O[1])) for q in pts), default=None)
    a, b = far(real.section(x, inset)), far(pod.section(x, inset))
    return a is None or b is None or abs(a - b) > 0.05


# ------------------------------------------------------------------ 이음 정의
def joints(g, asm):
    import iface_wing_fus as IF
    cuts = [float(c) for c in IF.fus_cuts(g)]
    xc0, _ = IF.centre_x(g)
    nose = [q for q in cuts if q < xc0 - 1e-6]
    out = []
    pieces = ["fus_nose_%d" % (i + 1) for i in range(len(nose) + 1)] + ["fus_centre", "fus_tail"]
    edges = [0.0] + cuts
    for i, c in enumerate(cuts):
        if abs(c - xc0) < 1e-6:
            sig = +1 if nose else 0
        elif c > xc0 + 1e-6:
            sig = -1
        else:
            sig = 0
        front, rear = pieces[i], pieces[i + 1]
        if sig == 0:
            band = next((n for n in BAND_NAMES if asm.has(n)), None)
            out.append({"x": c, "sig": 0, "kind": "band", "owner": band, "owner_expected": BAND_NAMES[0],
                        "receivers": [(front, -1), (rear, +1)]})
        elif sig > 0:
            out.append({"x": c, "sig": +1, "kind": "sleeve", "owner": front, "receivers": [(rear, +1)]})
        else:
            out.append({"x": c, "sig": -1, "kind": "sleeve", "owner": rear, "receivers": [(front, -1)]})
        _ = edges
    return out


# ------------------------------------------------------------------ 점검
def check_side(asm, g, J, recv, s, K, real, pod, notes):
    """한 쪽 겹침 (s = 슬리브가 나가는 방향 ±1) → 결과 dict"""
    c, owner = J["x"], J["owner"]
    L, gap, minT = K["L"], K["gap"], K["minT"]
    zc = lambda x: (float(g.fus_at(x).zt) + float(g.fus_at(x).zb)) / 2   # noqa: E731
    sh_o, sh_r = asm.shape(owner), asm.shape(recv)
    res = {"receiver": recv, "dir": s, "checks": {}}
    stations = [c + s * f for f in (1.0, L / 2, L - 1.0)]
    zcap = K.get("band_top") if J["kind"] == "band" else None      # U 띠 윗끝 (끝면·멈춤 혀) 근처 광선은 바깥면이 아님 → 뺌
    T = real.T if real is not None else 0.62
    # ---- 1 틈 · 8 두께 · 3b 덧붙임 (단면)
    gaps, thick, attach, perim, hits_mid = [], [], [], [], None
    st_rows = []
    for x in stations:
        O = np.array([0.0, zc(x)])
        so = section_segments(sh_o, x)
        sr = section_segments(sh_r, x) if sh_r is not None else np.zeros((0, 2, 2))
        lens = lens_area(real, pod, x) if real is not None else None
        hits = sleeve_outer(so, O)
        row = {"x": round(x, 2), "n_sleeve_rays": len(hits), "gaps": [], "attach_rays": 0, "lens_rays": 0}
        pts_out = []
        R = rays(N_RAYS)
        for k, p_out, p_in, nh, ts in hits:
            if zcap is not None and p_out[1] > zcap - 0.8:
                continue
            if lens is not None and not lens.is_empty and lens_ray(real, pod, x, O, R[k], T):
                row["lens_rays"] += 1
                continue
            gd = seg_dist(p_out, sr)
            row["gaps"].append(round(gd, 3))
            pts_out.append((k, p_out))
            # 받는 조각: 슬리브 바깥 ~ 외피 안쪽 사이, 그리고 슬리브 안쪽에 받는 조각 면이 있으면 덧붙임
            d = (p_out - O) / max(1e-9, np.linalg.norm(p_out - O))
            tr = ray_hits(sr, O, d)
            t_out = float(np.linalg.norm(p_out - O))
            inner = tr[tr < t_out + gap - GAP_TOL]
            if len(inner):
                row["attach_rays"] += 1
        gaps += row["gaps"]
        attach.append(row["attach_rays"])
        # 둘레 (연속한 광선끼리)
        pts_out.sort(key=lambda q: q[0])
        per = 0.0
        for (k1, p1), (k2, p2) in zip(pts_out, pts_out[1:] + pts_out[:1]):
            if (k2 - k1) % N_RAYS == 1:
                per += float(np.linalg.norm(p2 - p1))
        perim.append(per)
        # 8 두께: 360 광선 바깥·안 교점 → 바깥 점에서 안쪽 점 꺾은선까지 거리
        hT = sleeve_outer(so, O, N_RAYS_T)
        inn = {k: p_in for k, _, p_in, _, _ in hT if p_in is not None}
        iseg = [np.stack([inn[k], inn[(k + 1) % N_RAYS_T]]) for k in inn if (k + 1) % N_RAYS_T in inn]
        iseg = np.array(iseg) if iseg else np.zeros((0, 2, 2))
        tmin = min((seg_dist(p_out, iseg) for k, p_out, p_in, _, _ in hT
                    if p_in is not None and not (zcap is not None and p_out[1] > zcap - 0.8)), default=None)
        if tmin is not None:
            thick.append(tmin)
        row["t_min"] = None if tmin is None else round(tmin, 3)
        row["perimeter_mm"] = round(per, 1)
        if x == stations[1]:
            hits_mid = len(hits)
            A = mslice(asm.get(owner), x)
            if A is not None:
                parts = list(getattr(A, "geoms", [A]))
                row["sleeve_section_mm2"] = round(A.area, 1)
                row["slivers"] = [round(p.area, 3) for p in parts if p.area < 1.0]
        st_rows.append(row)
    res["stations"] = st_rows
    ok1 = bool(gaps) and all(abs(v - gap) <= GAP_TOL for v in gaps) and min(len(r["gaps"]) for r in st_rows) >= MIN_HITS
    res["checks"]["1_gap"] = {"ok": ok1, "nominal": gap, "tol": GAP_TOL, "n": len(gaps),
                              "min": round(min(gaps), 3) if gaps else None, "max": round(max(gaps), 3) if gaps else None,
                              "n_out_of_tol": sum(1 for v in gaps if abs(v - gap) > GAP_TOL)}
    # ---- 2 겹침 길이
    bb = asm.get(owner).bounding_box() if asm.get(owner) is not None else None
    ext = None
    if bb is not None:
        ext = (bb[3] - c) if s > 0 else (c - bb[0])
    so_end = section_segments(sh_o, c + s * (L - L_TOL - 0.05))
    n_end = len(sleeve_outer(so_end, np.array([0.0, zc(c + s * (L - L_TOL))])))
    ok2 = ext is not None and ext >= L - L_TOL - 1e-6 and hits_mid and n_end >= 0.9 * hits_mid
    res["checks"]["2_overlap"] = {"ok": bool(ok2), "need": L - L_TOL, "bbox_ext": None if ext is None else round(ext, 2),
                                  "rays_at_end": n_end, "rays_mid": hits_mid}
    # ---- 3 덧붙임 (부피 + 광선)
    slab = AM.box(c, c + s * (L + 2.0), -400, 400, -400, 400)
    mo, mr = asm.get(owner), asm.get(recv)
    v3 = AM.inter_vol(mo ^ slab, mr) if (mo is not None and mr is not None) else None
    ok3 = v3 is not None and v3 <= VOL_TOL and sum(attach) == 0
    res["checks"]["3_attachments"] = {"ok": bool(ok3), "overlap_mm3": v3, "tol_mm3": VOL_TOL, "attach_rays_per_station": attach,
                                      "window_x": sorted([round(c, 2), round(c + s * (L + 2.0), 2)])}
    # ---- 5 면적
    res["bond_area_mm2"] = round(float(np.mean(perim)) * L, 0) if perim else 0.0
    # ---- 6 렌즈 안 슬리브 부피 (단면 넓이 적분, dx 0.5)
    lv, n_lens_st = 0.0, 0
    if real is not None:
        xs = np.arange(c + s * 0.25, c + s * L, s * 0.5)
        for x in xs:
            lens = lens_area(real, pod, float(x))
            if lens.is_empty:
                continue
            n_lens_st += 1
            A = mslice(mo, float(x))
            if A is not None:
                lv += A.intersection(lens).area * 0.5
    res["checks"]["6_lens"] = {"ok": real is not None and lv <= LENS_TOL, "sleeve_in_lens_mm3": round(lv, 3), "tol_mm3": LENS_TOL,
                               "stations_with_lens": n_lens_st,
                               "lens_def": "parts_fus_shell.Oml.section − 렌즈 없는 포드 단면 (lens_poly=None)"}
    # ---- 8 두께
    sl = [v for r in st_rows for v in (r.get("slivers") or [])]
    ok8 = bool(thick) and min(thick) >= minT - 1e-3 and not sl
    res["checks"]["8_thickness"] = {"ok": ok8, "min_mm": round(min(thick), 3) if thick else None, "need": minT, "slivers_mm2": sl}
    return res


def check_joint(asm, g, J, K, real, pod, SH, notes):
    c, owner = J["x"], J["owner"]
    r = {"x": round(c, 2), "kind": J["kind"], "sig": J["sig"], "owner": owner, "sides": [], "checks": {}}
    if owner is None or asm.get(owner) is None:
        r["ok"] = False
        r["error"] = f"슬리브·띠 파트 없음 ({J.get('owner_expected') or owner})"
        return r
    if J["kind"] == "band" and owner != BAND_NAMES[0]:
        notes.append(f"x {c:.1f}: 접착 띠 {BAND_NAMES[0]} 없음 → 옛 {owner} 로 측정 (rev3.7 U 링, 기대 FAIL)")
    for recv, s in J["receivers"]:
        if asm.get(recv) is None:
            r["sides"].append({"receiver": recv, "error": "받는 조각 없음", "checks": {}})
            continue
        r["sides"].append(check_side(asm, g, J, recv, s, K, real, pod, notes))
    # ---- 4 띠 윗끝
    if J["kind"] == "band":
        import fus_common as FC
        m = asm.get(owner)
        tab = float(FC.BOND_STOP_RIDGE[0]) / 2 + 0.5      # 멈춤 혀 (x c ± 1, 해치 둘레 턱 홈에 앉음 — 동체 담당 설계) 는 따로
        zs = [float((m ^ AM.box(x0, x1, -400, 400, -400, 400)).bounding_box()[5]) for x0, x1 in ((c - 100, c - tab), (c + tab, c + 100))]
        zmax = max(zs)
        ztab = float(m.bounding_box()[5])
        lim = FC.hatch_seam_z(g) - 1.6
        r["checks"]["4_band_top"] = {"ok": zmax <= lim + 1e-3, "z_top": round(zmax, 2), "limit": round(lim, 2),
                                     "z_top_with_tabs": round(ztab, 2), "tab_x": [round(c - tab, 2), round(c + tab, 2)],
                                     "note": "멈춤 혀는 해치 둘레 턱 홈 안 — 간섭은 hatch_motion 닫힘 점검이 봄"}
    # ---- 7 연결 (솔리드 수 + 깃 단면)
    from OCP.TopAbs import TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    ex = TopExp_Explorer(asm.shape(owner).wrapped, TopAbs_SOLID)
    n_sol = 0
    while ex.More():
        n_sol += 1
        ex.Next()
    c7 = {"n_solids": n_sol}
    ok7 = n_sol == 1
    if J["kind"] == "sleeve":
        s = J["sig"]
        xc = c - s * 1.5
        zc = (float(g.fus_at(xc).zt) + float(g.fus_at(xc).zb)) / 2
        O = np.array([0.0, zc])
        seg_c = section_segments(asm.shape(owner), xc)
        seg_m = section_segments(asm.shape(owner), c + s * K["L"] / 2)
        mid = {k: (float(np.linalg.norm(p_in - O)) if p_in is not None else None) for k, _, p_in, _, _ in sleeve_outer(seg_m, O)}
        voids, n = 0, 0
        n_lens = 0
        for k, d in enumerate(rays(N_RAYS)):
            if mid.get(k) is None:
                continue
            if real is not None and lens_ray(real, pod, xc, O, d, 0.0):
                n_lens += 1
                continue
            ts = ray_hits(seg_c, O, d)
            if len(ts) == 0:
                voids += 1
                continue
            n += 1
            t0, t_in = ts[-1], mid[k]
            if any(t_in + 0.05 < t < t0 - 0.05 for t in ts):
                voids += 1
        A = mslice(asm.get(owner), xc)
        c7.update({"collar_x": round(xc, 2), "rays_checked": n, "rays_with_void": voids, "lens_rays_skipped": n_lens,
                   "collar_section_mm2": round(A.area, 1) if A is not None else None})
        ok7 = ok7 and n >= MIN_HITS and voids == 0
    c7["ok"] = ok7
    r["checks"]["7_connected"] = c7
    allc = [v["ok"] for v in r["checks"].values()] + [v["ok"] for sd in r["sides"] for v in sd.get("checks", {}).values()]
    r["ok"] = bool(allc) and all(allc) and all("error" not in sd for sd in r["sides"])
    r["bond_area_mm2"] = sum(sd.get("bond_area_mm2", 0) for sd in r["sides"])
    # 렌즈 맞대기 면적 (분할면에서 렌즈 구간 외피 넓이, 기록만)
    if real is not None and J["kind"] == "sleeve":
        T = real.T
        face = real.section(c).difference(real.section(c, T))
        r["lens_butt_mm2"] = round(max(0.0, face.area - face.intersection(pod.section(c)).area), 1)
    return r


def main(argv=None):
    ap = argparse.ArgumentParser(description="동체 접착 이음 점검 (CR-B1, 계획서 C-5)")
    ap.add_argument("--manifest", default=str(OUT / "manifest.json"))
    ap.add_argument("--out", default=str(OUT / "bond_check.json"))
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:   # noqa: BLE001
        pass
    t0 = time.time()
    g = AM.load_geom()
    import fus_common as FC
    K = {"gap": FC.BOND_GAP, "L": FC.BOND_L, "t": FC.BOND_T, "minT": FC.BOND_MIN_T, "collar": FC.BOND_COLLAR_L,
         "band_top": FC.hatch_seam_z(g) - FC.BOND_BAND_TOP_DZ}
    asm = AM.Assembly(a.manifest, refs=False)
    notes = []
    try:
        real, pod, SH = lens_tools(g)
    except Exception as ex:   # noqa: BLE001
        real = pod = SH = None
        notes.append(f"렌즈 기준 (parts_fus_shell.Oml) 읽기 실패: {ex} → 6번 점검 불가 (FAIL)")
    Js = joints(g, asm)
    rows = []
    for J in Js:
        print(f"x {J['x']:.1f} {J['kind']} 주인 {J['owner']} ← {[r for r, _ in J['receivers']]}", flush=True)
        try:
            rows.append(check_joint(asm, g, J, K, real, pod, SH, notes))
        except Exception as ex:   # noqa: BLE001
            rows.append({"x": round(J["x"], 2), "kind": J["kind"], "owner": J["owner"], "ok": False, "error": f"점검 오류: {ex}"})
    ok = all(r.get("ok") for r in rows)
    bond_flag = bool(FC.BOND)
    rep = AM.stamp(argv, {
        "about": "동체 접착 이음 점검 (계획서 C-5 1~8). 틈·두께 = OCC 정확 단면, 부피 = manifold3d 메시",
        "manifest": str(Path(a.manifest).resolve()), "BOND": bond_flag, "constants": K,
        "expected_fail": not bond_flag,
        "ok": ok, "joints": rows, "total_bond_area_mm2": round(sum(r.get("bond_area_mm2", 0) or 0 for r in rows)),
        "notes": notes + asm.notes, "time_s": round(time.time() - t0, 1)})
    if not bond_flag:
        rep["notes"].append("fus_common.BOND=False — rev3.7 나사 이음 출력물이므로 FAIL 이 기대값 (접착 빌드 뒤 다시 돌릴 것)")
    AM.write_json(a.out, rep)
    for r in rows:
        print(f"x {r['x']:7.1f} {r['kind']:6s} {'통과' if r.get('ok') else '불합격'}  {r.get('error', '')}")
        for k, v in r.get("checks", {}).items():
            print(f"    {k:14s} {'OK ' if v.get('ok') else 'BAD'} " + ", ".join(f"{kk}={vv}" for kk, vv in v.items() if kk != "ok"))
        for sd in r.get("sides", []):
            print(f"   ← {sd.get('receiver')} (방향 {sd.get('dir')}) {sd.get('error', '')} 면적 {sd.get('bond_area_mm2')}")
            for k, v in sd.get("checks", {}).items():
                print(f"    {k:14s} {'OK ' if v.get('ok') else 'BAD'} " + ", ".join(f"{kk}={vv}" for kk, vv in v.items() if kk not in ("ok", "lens_def")))
    for n_ in rep["notes"]:
        print("[메모]", n_)
    print(f"결과: {'통과' if ok else '불합격'}{' (BOND=False — 기대 FAIL)' if not bond_flag and not ok else ''}  {rep['time_s']} s → {a.out}")
    return 1 if (a.strict and not ok) else 0


if __name__ == "__main__":
    sys.exit(main())
