"""build.py — GV293식 ∩ 꼬리 개념 CAD 만들기 + 점검 + 내보내기 (저장소 파일은 읽기만)

    python build.py            → concept/tail.step, concept/parts/*.step, concept/mesh.npz, concept/work/build.json
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np
from build123d import Compound, Plane, Solid, Vector, export_step, import_step

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
REPO = Path(r"C:\Users\a3162\Desktop\비행기")
sys.path.insert(0, str(HERE))
import tailgen as G  # noqa: E402

T0 = time.time()
P = G.TP()
yb, zB = P.yb, P.zB
log = {"params": {k: (list(v) if isinstance(v, tuple) else v) for k, v in P.__dict__.items()
                  if isinstance(v, (int, float, str, bool, tuple))}}
SCREWS = []
DEFER = []      # 개념 모델에 모양만 두고 세부(나사 lobe 등)는 지금 코드 재사용


def tick(msg):
    print(f"[{time.time() - T0:6.1f}s] {msg}", flush=True)


# ---------------------------------------------------------------- 공통 위치
x_sp = lambda z: P.x_le(z) + P.rod_frac * (P.x_te(z) - P.x_le(z))
y_fin = lambda z: yb - (z - zB) * math.tan(P.a)
x_rr = lambda z: P.x_le(z) + (1 - P.rud_frac) * (P.x_te(z) - P.x_le(z)) + G.HGAP / 2 + 3.0   # 방향타 힌지봉 축
x_er = P.elev_x + G.HGAP / 2 + 3.0                                                          # 승강타 힌지봉 축
z_bot = zB - P.rp                                                                            # 포드 아랫면
TONGUE_X = [P.xs + u * P.ch for u in P.tongue_u]
KN_Y = (40.0, 125.0, 200.0, 250.0)       # 승강타 너클 |y| (v2: 모두 수평판 조각. 40 = 가운데, 125·200·250 = 바깥)
KN_W, KN_CLR = 6.0, 1.0


def line_pt(f, z):
    return (f(z), y_fin(z), z)


# v2 (검토 A1): 이음 규칙을 지금 parts_tail.lap_joint 와 같게 — 혀 윗면 = 아랫면 + CBORE_DEPTH 3.2 + SEAT 1.2,
# 카운터보어 Ø6.0 (cadlib CBORE_D), 인서트 Ø4.2 × 6.7 은 홈 천장(혀 윗면 + CLR) 바로 위. 물림 = 8 − 1.2 − 0.15 = 6.65
G.C_CBORE, G.C_CBORE_D = 3.2, 6.0
SEAT, LAP_CLR, INS_D, INS_L = 1.2, 0.15, 4.2, 6.7


def zlo(x):
    return P.zm - float(P.stab_half(x))


def zup(x):
    return P.zm + float(P.stab_half(x))


def tongue_top(x):
    return zlo(x) + G.C_CBORE + SEAT


def zl_min(x):
    return min(zlo(x - P.FW / 2), zlo(x + P.FW / 2))


def tongue_parts(y0, y1):
    """반겹침 혀 (아래쪽 얇은 판, 두께 = 카운터보어 3.2 + 받침 1.2): 수평판 단면 ∩ x 폭 FW ∩ z ≤ 혀 윗면"""
    S = P.stab_extrude(min(y0, y1), max(y0, y1))
    out = []
    for x in TONGUE_X:
        b = G.box(x - P.FW / 2, x + P.FW / 2, min(y0, y1) - 1, max(y0, y1) + 1, zl_min(x) - 3, tongue_top(x))
        out.append(G.one(S.intersect(b)))
    return out


def tongue_slot(y0, y1, c=LAP_CLR):
    lo, hi = min(y0, y1), max(y0, y1)
    return [G.box(x - P.FW / 2 - c, x + P.FW / 2 + c, lo - c, hi + c, zl_min(x) - 3, tongue_top(x) + c) for x in TONGUE_X]


def lap_screws(y_mid, tongue_part, insert_part, tag):
    """M3×8 아랫면에서 +z: 혀 아랫면(겉면) 카운터보어 Ø6 × 3.2 → 받침 1.2 → 받는 조각 홈 천장 위 인서트"""
    tools_t, tools_i = [], []
    for k, x in enumerate(TONGUE_X):
        zl, zt = zlo(x), tongue_top(x)
        seat = zl + G.C_CBORE
        z_ins0 = zt + LAP_CLR
        tools_t += [G.cyl((x, y_mid, zl - 5), (x, y_mid, seat), G.C_CBORE_D),
                    G.cyl((x, y_mid, zl - 5), (x, y_mid, zt + 0.2), 3.4)]
        tools_i += [G.cyl((x, y_mid, z_ins0 - 0.01), (x, y_mid, z_ins0 + INS_L), INS_D)]
        SCREWS.append({"id": f"{tag}-{k + 1}", "len": 8, "pos": [x, y_mid, zl], "dir": [0, 0, 1], "head_part": tongue_part,
                       "insert_part": insert_part, "head_surface": "lower", "seat_z": seat, "tongue_top_z": zt,
                       "tip_z": seat + 8, "reach_into_insert_part": seat + 8 - z_ins0,
                       "insert_top_z": z_ins0 + INS_L, "skin_above_insert": zup(x) - (z_ins0 + INS_L),
                       "upper_surface_z": zup(x)})
    return tools_t, tools_i

# ---------------------------------------------------------------- 핀 R (포드 + 핀 + 굽힘 + 토막)
tick("fin loft")
fin_raw = P.fin_loft()
pod = P.pod_solid()
finR = G.fuse(fin_raw, pod)
A_out = {"fin_piece_outer_area": finR.area, "fin_piece_outer_vol": finR.volume}

# 방향타 (fin_raw 에서 V 앞 영역)
tick("rudder")
rudR = G.inter(fin_raw, P.rudder_tool(nose=True))
s_r0, s_r1 = P.s_of_z(P.rud_z0), P.s_of_z(P.rud_z1)
rr_lo, rr_hi = line_pt(x_rr, P.rud_z0 - 8.0), line_pt(x_rr, 330.0)
rud_rod_bore = G.cyl(rr_lo, rr_hi, 2.0 + G.BORE_CLR)
rudR = G.cut(rudR, rud_rod_bore)


def exit_point(solid, f, z0=200.0, z1=330.0):
    """선 (x=f(z), y=y_fin(z), z) 이 solid 겉면을 뚫고 나가는 점 (위쪽)"""
    zs = np.linspace(z0, z1, 1301)
    inside = [solid.is_inside(Vector(*line_pt(f, z))) for z in zs]
    last = max(i for i, v in enumerate(inside) if v)
    return line_pt(f, float(zs[last])), float(zs[last])


sp_exit, z_sp_exit = exit_point(fin_raw, x_sp)
rr_exit, z_rr_exit = exit_point(fin_raw, x_rr)
log["spar_exit"], log["rud_rod_exit"] = sp_exit, rr_exit
spar_lo = line_pt(x_sp, 84.0)
spar_bore = G.cyl(line_pt(x_sp, 82.0), line_pt(x_sp, 330.0), P.fin_rod_D + G.BORE_CLR)
L_spar = math.dist(spar_lo, sp_exit) - 2.5
L_rudrod = math.dist(line_pt(x_rr, P.rud_z0 - 6.0), rr_exit) - 2.5


def axis_dir(f):
    a, b = np.array(line_pt(f, 100.0)), np.array(line_pt(f, 300.0))
    return (b - a) / np.linalg.norm(b - a)


def cap_tool(pt, f, d, depth=2.5):
    u = axis_dir(f)
    p0 = np.array(pt) - u * depth
    return G.cyl(tuple(p0), tuple(np.array(pt) + u * 25), d)


tick("caps")
cap_sp_tool = cap_tool(sp_exit, x_sp, 16.0)
cap_rr_tool = cap_tool(rr_exit, x_rr, 8.0)
capR = G.cut(G.inter(fin_raw, cap_sp_tool), spar_bore)
capR2 = G.cut(G.inter(fin_raw, cap_rr_tool), rud_rod_bore)

# 방향타 서보 자리 (안쪽 면 = −w) + 덮개
tick("rudder servo")
s_sv = P.s_of_z(P.rud_servo_z)
xs0 = x_sp(P.rud_servo_z) + (P.fin_rod_D + G.BORE_CLR) / 2 + 2.0
xs1 = xs0 + 23.5 + 0.8
pts = P.sec2d(s_sv, 400)
up = pts[pts[:, 1] > 0]
hmin_r = float(np.interp([xs0, xs1], up[::-1, 0], up[::-1, 1]).min())
w_cov = -(hmin_r - 1.5)
rs_box = P.frame_box(s_sv - 12.4, s_sv + 12.4, xs0, xs1, -40.0, 5.4)
rs_cov_box = P.frame_box(s_sv - 12.4, s_sv + 12.4, xs0, xs1, -40.0, w_cov)
covRud = G.inter(fin_raw, rs_cov_box)
log["rudder_servo"] = {"x": [xs0, xs1], "z_c": P.rud_servo_z, "w_space": [w_cov, 5.4], "hmin": hmin_r}

# 수평판 이음 (핀 토막 ← stab_R 혀)
tick("fin cuts")
yjm = P.y_j + P.LT / 2
st_t, st_i = lap_screws(yjm, "tail_stab_R", "tail_fin_R", "lap_fin_R")
boom_bore = G.cyl((P.pod_x0 - 5, yb, zB), (P.tube_end_x + 0.5, yb, zB), 25.0 + G.BORE_CLR)
pod_tools = []
for k, x in enumerate(P.pod_screw_x):
    pod_tools += [G.cyl((x, yb, z_bot - 5), (x, yb, zB), 3.4), G.cyl((x, yb, z_bot - 5), (x, yb, z_bot + 3.2), G.C_CBORE_D)]
    SCREWS.append({"id": f"tail_pod_R-{k + 1}", "len": 12, "pos": [x, yb, z_bot], "dir": [0, 0, 1], "head_part": "tail_fin_R",
                   "insert_part": "tail_boom_plug_R (지금 그대로)", "head_surface": "lower", "seat_z": z_bot + 3.2,
                   "tip_z": z_bot + 3.2 + 12, "note": "지금과 같은 x·z → 붐 구멍·플러그 그대로"})
stab_socket = G.cyl((P.x_rod, P.y_j - 1, P.zm), (P.x_rod, P.stab_rod_end + 0.5, P.zm), P.stab_rod_D + G.BORE_CLR)
elev_fixed_stub = P.elev_tool(P.y_j - 1, P.y_elev_end + G.EGAP, nose=False)
# v2 (검토 A3): 승강타 힌지봉 Ø3 을 y 0 에서 둘로 나눔 (반쪽마다 D컷 봉 1개, 서로 묶이지 않음).
#   구멍은 y ±2.0 에서 막힘 → 승강타 안 조각 가운데 끝 벽 1.5 mm 가 두 봉 끝을 떼어 놓음
ER_Y0 = 2.0
elev_rod_bore_R = G.cyl((x_er, ER_Y0, P.zm), (x_er, P.T2[0] + 6, P.zm), 3.0 + G.BORE_CLR)
elev_rod_bore_L = elev_rod_bore_R.mirror(Plane.XZ)
finR = G.cut(finR, boom_bore, *pod_tools, stab_socket, spar_bore, P.rudder_tool(nose=False), rud_rod_bore,
             elev_fixed_stub, *tongue_slot(P.y_j, P.y_j + P.LT), *st_i, rs_box, cap_sp_tool, cap_rr_tool, elev_rod_bore_R)
tick(f"finR valid {finR.is_valid} vol {finR.volume / 1000:.1f} cm3")

# ---------------------------------------------------------------- 수평판 C / R / L (v2: 이음 |y| = y_c 100, 핀 토막 y_j 270)
#   이음 규칙 = 지금 parts_tail: 안쪽 조각이 혀 + 나사 머리, 바깥 조각이 홈 + 인서트
tick("stab")
stab_out = P.stab_extrude(0, P.y_j)              # 반쪽 외형 (넓이·무게 비율용)
A_out["stab_half_outer_area"], A_out["stab_half_outer_vol"] = stab_out.area, stab_out.volume
ycm = P.y_c + P.LT / 2
cR_t, cR_i = lap_screws(ycm, "tail_stab_C", "tail_stab_R", "lap_C_R")
cL_t, cL_i = lap_screws(-ycm, "tail_stab_C", "tail_stab_L", "lap_C_L")
# 승강타 서보 자리 (아랫면, 바깥 조각 R) + 덮개
xe0 = P.x_rod + (P.stab_rod_D + G.BORE_CLR) / 2 + 2.0
xe1 = xe0 + 23.5 + 0.8
hmin_e = float(min(P.stab_half(xe0), P.stab_half(xe1)))
ze_cov = P.zm - (hmin_e - 1.5)
es_box = G.box(xe0, xe1, P.elev_servo_y - 12.4, P.elev_servo_y + 12.4, P.zm - 40, P.zm + 5.4)
covElev = G.inter(stab_out, G.box(xe0, xe1, P.elev_servo_y - 12.4, P.elev_servo_y + 12.4, P.zm - 40, ze_cov))
log["elev_servo"] = {"x": [xe0, xe1], "y_c": P.elev_servo_y, "z_space": [ze_cov, P.zm + 5.4], "hmin": hmin_e}
stab_rod = G.cyl((P.x_rod, -P.stab_rod_end - 1, P.zm), (P.x_rod, P.stab_rod_end + 1, P.zm), P.stab_rod_D + G.BORE_CLR)
elev_fixed_all = P.elev_tool(-P.y_j - P.LT - 2, P.y_j + P.LT + 2, nose=False)


def knuckle(y):
    return G.inter(P.stab_extrude(y - KN_W / 2, y + KN_W / 2), G.box(P.elev_x - 1.0, x_er + 3.6, -400, 400, P.zm - 30, P.zm + 30))


# 바깥 조각 R: y_c → y_j + 핀 쪽 혀
stabR = G.fuse(P.stab_extrude(P.y_c, P.y_j), *tongue_parts(P.y_j, P.y_j + P.LT))
stabR = G.cut(stabR, elev_fixed_all, stab_rod, es_box, *st_t, *tongue_slot(P.y_c, P.y_c + P.LT), *cR_i)
for y in KN_Y:
    if P.y_c + P.LT + 2 < y < P.y_j - 2:
        stabR = G.fuse(stabR, knuckle(y))
stabR = G.cut(stabR, elev_rod_bore_R)
stabL = stabR.mirror(Plane.XZ)
# 가운데 조각 C: −y_c → y_c + 양쪽 혀
stabC = G.fuse(P.stab_extrude(-P.y_c, P.y_c), *tongue_parts(P.y_c, P.y_c + P.LT), *tongue_parts(-P.y_c - P.LT, -P.y_c))
stabC = G.cut(stabC, elev_fixed_all, stab_rod, *cR_t, *cL_t)
for y in KN_Y:
    if y < P.y_c - 2:
        stabC = G.fuse(stabC, knuckle(y), knuckle(-y))
stabC = G.cut(stabC, elev_rod_bore_R, elev_rod_bore_L)
tick(f"stabC {stabC.is_valid} {stabC.volume / 1000:.1f}  stabR {stabR.is_valid} {stabR.volume / 1000:.1f}")
# 거울 나사 (왼쪽 핀 이음, 왼쪽 포드)
for s in list(SCREWS):
    if s["id"].startswith(("lap_fin_R", "tail_pod_R")):
        d = dict(s); d["pos"] = [s["pos"][0], -s["pos"][1], s["pos"][2]]
        d["id"] = s["id"].replace("_R", "_L"); d["head_part"] = s["head_part"].replace("_R", "_L")
        d["insert_part"] = s["insert_part"].replace("_R", "_L"); SCREWS.append(d)

# ---------------------------------------------------------------- 승강타 (반쪽마다 서보 1, 반쪽 = 안 + 바깥 조각, 나눔 y_es)
tick("elevators")
elev_half = G.inter(P.stab_extrude(G.EGAP / 2, P.y_elev_end), P.elev_tool(0, P.T2[0], nose=True))
A_out["elev_half_outer_area"] = elev_half.area
notch = [G.box(P.elev_x - 2, x_er + 3.6 + KN_CLR, y - KN_W / 2 - KN_CLR, y + KN_W / 2 + KN_CLR, P.zm - 30, P.zm + 30) for y in KN_Y]
elev_in = G.cut(G.inter(elev_half, G.box(1300, 1500, 0, P.y_es - 0.15, 200, 330)), *notch, elev_rod_bore_R)
elev_out = G.cut(G.inter(elev_half, G.box(1300, 1500, P.y_es + 0.15, 400, 200, 330)), *notch, elev_rod_bore_R)

# ---------------------------------------------------------------- 부품 모음
parts = {
    "tail_fin_R": finR, "tail_fin_L": finR.mirror(Plane.XZ),
    "tail_stab_C": stabC, "tail_stab_R": stabR, "tail_stab_L": stabL,
    "tail_elev_in_R": elev_in, "tail_elev_in_L": elev_in.mirror(Plane.XZ),
    "tail_elev_out_R": elev_out, "tail_elev_out_L": elev_out.mirror(Plane.XZ),
    "tail_rudder_R": rudR, "tail_rudder_L": rudR.mirror(Plane.XZ),
    "tail_servo_cover_ER": covElev, "tail_servo_cover_EL": covElev.mirror(Plane.XZ),
    "tail_servo_cover_R": covRud, "tail_servo_cover_L": covRud.mirror(Plane.XZ),
    "tail_rod_cap_R": G.fuse(capR, capR2) if capR.distance_to(capR2) < 0.01 else capR,
}
parts["tail_rod_cap_L"] = parts["tail_rod_cap_R"].mirror(Plane.XZ)
if capR.distance_to(capR2) >= 0.01:
    parts["tail_rod_cap2_R"] = capR2
    parts["tail_rod_cap2_L"] = capR2.mirror(Plane.XZ)
for side in "RL":
    p = REPO / "design/cad/out/step" / f"tail_boom_plug_{side}.step"
    parts[f"tail_boom_plug_{side}"] = Solid(G.one(import_step(str(p))).wrapped)   # 지금 플러그 그대로 (나사 x 같음)
tick("parts done: " + ", ".join(f"{k}:{'ok' if v.is_valid else 'BAD'}" for k, v in parts.items()))

# ---------------------------------------------------------------- 카본 (참고 솔리드)
carbon = {
    "ref_stab_rod": G.cyl((P.x_rod, -P.stab_rod_end, P.zm), (P.x_rod, P.stab_rod_end, P.zm), P.stab_rod_D),
    "ref_fin_spar_R": G.cyl(spar_lo, tuple(np.array(spar_lo) + axis_dir(x_sp) * L_spar), P.fin_rod_D),
    "ref_elev_rod_R": G.cyl((x_er, ER_Y0 + 0.5, P.zm), (x_er, P.T2[0] + 3, P.zm), 3.0),
    "ref_rud_rod_R": G.cyl(line_pt(x_rr, P.rud_z0 - 6.0), tuple(np.array(line_pt(x_rr, P.rud_z0 - 6.0)) + axis_dir(x_rr) * L_rudrod), 2.0),
}
carbon["ref_fin_spar_L"] = carbon["ref_fin_spar_R"].mirror(Plane.XZ)
carbon["ref_rud_rod_L"] = carbon["ref_rud_rod_R"].mirror(Plane.XZ)
carbon["ref_elev_rod_L"] = carbon["ref_elev_rod_R"].mirror(Plane.XZ)
log["carbon_len"] = {"stab_rod_D10_solid": 2 * P.stab_rod_end, "fin_spar_D10_8_each": L_spar,
                     "elev_rod_D3_each": P.T2[0] + 3 - (ER_Y0 + 0.5), "elev_rod_D3_n": 2, "rud_rod_D2_each": L_rudrod}

# ---------------------------------------------------------------- 내보내기
tick("export")
(OUT / "parts").mkdir(parents=True, exist_ok=True)
for k, v in parts.items():
    export_step(v, str(OUT / "parts" / f"{k}.step"))
export_step(Compound(children=list(parts.values())), str(OUT / "tail.step"))

tris, pidx, names = [], [], []
for i, (k, v) in enumerate(list(parts.items()) + list(carbon.items())):
    vv, tt = v.tessellate(0.15, 0.25)
    V = np.array([tuple(p) for p in vv])
    T = V[np.array(tt)]
    tris.append(T); pidx.append(np.full(len(T), i)); names.append(k)
np.savez_compressed(OUT / "mesh.npz", tri=np.concatenate(tris).astype(np.float32), part=np.concatenate(pidx).astype(np.int16),
                    names=np.array(names), n_printed=len(parts))
tick("mesh saved")

# ---------------------------------------------------------------- 지금 꼬리 근사 외형 (무게 비율용, 같은 생성기)
tick("current-equivalent")
kL_cur = (145.0 - 120.0) / (261.7 - 67.0)
Pc = G.TP(name="current_equiv", cant=0.0, swLE=math.degrees(math.atan(kL_cur)), te_vertical=True, X0=1265.0, ch=120.0,
          z_stab_top=261.7 + 7.2, y_j=325.0, pod_x0=1193.4, elev_frac=0.30, rud_frac=48.0 / 132.5)
fc = G.fuse(Pc.fin_loft(), Pc.pod_solid())
sc = Pc.stab_extrude(0, Pc.y_j)
ec = G.inter(Pc.stab_extrude(1, Pc.y_elev_end), Pc.elev_tool(0, Pc.T2[0], nose=True))
rc = G.inter(Pc.fin_loft(), Pc.rudder_tool(nose=True))
sc_fixed = G.cut(sc, Pc.elev_tool(-1, 400, nose=False))
s_fixed_new = G.cut(stab_out, P.elev_tool(-1, 400, nose=False))
ac = {"fin_piece": fc.area, "stab_fixed_half": sc_fixed.area, "stab_fixed_half_vol": sc_fixed.volume,
      "elev_half": ec.area, "rudder": rc.area, "fin_centroid_x": fc.center().X, "stab_c_x": sc.center().X}
an = {"fin_piece": A_out["fin_piece_outer_area"], "stab_fixed_half": s_fixed_new.area, "stab_fixed_half_vol": s_fixed_new.volume,
      "elev_half": elev_half.area, "rudder": G.inter(fin_raw, P.rudder_tool(nose=True)).area,
      "fin_centroid_x": G.fuse(fin_raw, pod).center().X, "stab_c_x": stab_out.center().X}
log["areas_current_equiv"], log["areas_new"] = ac, an
log["current_equiv_params"] = {"xs": Pc.xs, "zm": Pc.zm, "c_root": Pc.c_root, "Bfc": Pc.Bfc}
log["derived"] = {k: getattr(P, k) for k in ("xs", "zm", "z_r", "c_root", "yI", "Bfc", "T1", "T2", "C", "s1", "s2", "s_end",
                                             "z_pt", "xc", "z_tan", "te_root", "x_h0", "elev_x", "x_rod", "rud_z1",
                                             "y_elev_end", "t", "Lt")}
log["x_er"], log["tongue_x"], log["knuckle_y"] = x_er, TONGUE_X, KN_Y
log["screws"] = SCREWS
log["time_s"] = time.time() - T0
(OUT / "work").mkdir(exist_ok=True)
json.dump(log, open(OUT / "work" / "build.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
tick("done")
