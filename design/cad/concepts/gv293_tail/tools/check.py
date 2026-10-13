"""check.py — 개념 꼬리 점검·지표 → concept/metrics.json (STEP 다시 읽어서 확인)"""
from __future__ import annotations

import itertools
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np
from build123d import Vector, import_step

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
sys.path.insert(0, str(HERE))
import rlib as R  # noqa: E402
import tailgen as TG  # noqa: E402

B = json.load(open(OUT / "work" / "build.json", encoding="utf-8"))
CUR = json.load(open(OUT.parent / "current.json", encoding="utf-8"))
Gm = R.G
W, L, PU, BO = Gm["wing"], Gm["lift"], Gm["push"], Gm["boom"]
P = TG.TP()
d = B["derived"]
M = {"meta": {"made": time.strftime("%Y-%m-%dT%H:%M:%S"), "by": "gv293tail/concept/tools/check.py",
              "inputs": ["concept/parts/*.step", "concept/mesh.npz", "concept/work/build.json", "gv293tail/current.json",
                         "design/cad/geom_2050.json (읽기만)", "viewer/cache/tail_*.npz (지금 꼬리 메시)"],
              "units": "mm, g, deg, dm²", "note": "무게·Vv 실효값은 추정. 모양은 개념 CAD (속 구조 = 지금 코드 재사용 전제)"}}

# ---------------------------------------------------------------- 부품 다시 읽기
parts = {}
for f in sorted((OUT / "parts").glob("*.step")):
    s = import_step(str(f))
    sol = s.solids()
    parts[f.stem] = max(sol, key=lambda q: q.volume) if sol else s
tri, pidx, names, npr = R.load_concept()
mesh = {n: tri[pidx == i] for i, n in enumerate(names)}

piece = {}
for k, s in parts.items():
    t = mesh[k]
    v = t.reshape(-1, 3)
    bb = (v.max(0) - v.min(0)).round(1).tolist()
    piece[k] = {"valid": bool(s.is_valid), "n_solids": len(s.solids()), "vol_cm3": round(s.volume / 1000, 2),
                "bbox_xyz": bb}


def best_rot_z(v):
    """좌표계를 th 돌린 x' = x cos th + y sin th → 물체를 판 위에서 −th 돌린 것과 같다. th ∈ [−45, 45]"""
    best = None
    for th in np.arange(-45, 45.1, 1.0):
        c, s_ = math.cos(math.radians(th)), math.sin(math.radians(th))
        x = v[:, 0] * c + v[:, 1] * s_
        y = -v[:, 0] * s_ + v[:, 1] * c
        dims = (x.max() - x.min(), y.max() - y.min(), v[:, 2].max() - v[:, 2].min())
        if best is None or max(dims[:2]) < max(best[1][:2]):
            best = (th, dims)
    return best


def rot_x(v, deg):
    c, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.c_[v[:, 0], v[:, 1] * c - v[:, 2] * s_, v[:, 1] * s_ + v[:, 2] * c]


PRINT_MAX = 240.0
for k in piece:
    v = mesh[k].reshape(-1, 3)
    if k.startswith("tail_fin"):
        th, dims = best_rot_z(v)
        rot = -th + 0.0
        piece[k]["print"] = {"orient": f"z 위로 세움 (지금처럼), 판 위에서 물체를 +z 축 둘레로 {rot:+.0f}° 돌려 놓음 (+ = 위에서 볼 때 반시계)",
                             "rot_z_object_deg": rot, "dims": [round(x, 1) for x in dims]}
    elif k.startswith(("tail_stab", "tail_elev")):
        dd = v.max(0) - v.min(0)
        piece[k]["print"] = {"orient": "y 위로 세움 (지금 수평판·승강타와 같음)", "dims": [round(dd[0], 1), round(dd[2], 1), round(dd[1], 1)]}
    elif k.startswith("tail_rudder"):
        vv = rot_x(v, 15 if k.endswith("_R") else -15)
        dd = vv.max(0) - vv.min(0)
        piece[k]["print"] = {"orient": "핀 기울기만큼 x 축으로 15° 돌려 세움", "dims": [round(x, 1) for x in dd]}
    else:
        dd = v.max(0) - v.min(0)
        piece[k]["print"] = {"orient": "임의", "dims": [round(x, 1) for x in dd]}
    piece[k]["print"]["max"] = max(piece[k]["print"]["dims"])
    piece[k]["print"]["fits_240"] = piece[k]["print"]["max"] <= PRINT_MAX
M["pieces"] = piece

# ---------------------------------------------------------------- 겹침 (부품끼리, 붐 튜브)
from build123d import Solid, Plane  # noqa: E402


def cylsol(p0, p1, d):
    p0, p1 = Vector(*p0), Vector(*p1)
    v = p1 - p0
    return Solid.make_cylinder(d / 2, v.length, Plane(origin=p0, z_dir=v.normalized()))


tubes = {}
for sgn, nm in ((1, "R"), (-1, "L")):
    o = cylsol((BO["x0"], sgn * BO["y"], BO["z"]), (P.tube_end_x, sgn * BO["y"], BO["z"]), BO["OD"])
    i = cylsol((BO["x0"] - 1, sgn * BO["y"], BO["z"]), (P.tube_end_x + 1, sgn * BO["y"], BO["z"]), BO["ID"])
    tubes["boom_tube_" + nm] = o.cut(i)
carb = {}
for n in names[npr:]:
    pass
inter = []
allp = dict(parts)
allp.update(tubes)
keys = list(allp)
for a, b in itertools.combinations(keys, 2):
    A, Bs = allp[a], allp[b]
    ba, bb_ = A.bounding_box(), Bs.bounding_box()
    if (ba.min.X > bb_.max.X or bb_.min.X > ba.max.X or ba.min.Y > bb_.max.Y or bb_.min.Y > ba.max.Y or
            ba.min.Z > bb_.max.Z or bb_.min.Z > ba.max.Z):
        continue
    try:
        rr = A.intersect(Bs)
        v = 0.0 if rr is None else float(sum(q.volume for q in rr.solids()))
    except Exception as e:  # noqa: BLE001
        print("intersect err", a, b, e)
        v = float("nan")
    if not (v < 1.0):
        inter.append({"a": a, "b": b, "vol_mm3": round(v, 2)})
M["interference"] = {"pairs_over_1mm3": inter, "note": "부품끼리 + 붐 튜브(지금 길이 그대로) 겹침 부피 1 mm³ 넘는 쌍"}

# ---------------------------------------------------------------- 틈: 뒤 리프트 원판, 푸셔
def disk_gap(pts):
    best = (1e9, None)
    for sgn in (1, -1):
        dx, dy = pts[:, 0] - L["xr"], pts[:, 1] - sgn * W["yb"]
        r = np.hypot(dx, dy)
        dz = pts[:, 2] - L["zProp"]
        dd = np.where(r <= L["R"], np.abs(dz), np.hypot(r - L["R"], dz))
        i = int(np.argmin(dd))
        if dd[i] < best[0]:
            best = (float(dd[i]), pts[i].round(1).tolist())
    return best


printed = np.concatenate([mesh[k] for k in names[:npr]])
fine = R.subdivide(printed[printed[:, :, 0].min(1) < 1320], 1.5, it=10)
g_new = disk_gap(fine.reshape(-1, 3))
cur_t = R.load_cache(["tail_*.npz"])
cur_fine = R.subdivide(cur_t[cur_t[:, :, 0].min(1) < 1300], 1.5, it=10)
g_cur = disk_gap(cur_fine.reshape(-1, 3))
# x 방향: 뒤 디스크 끝 → 핀 뿌리 LE (붐 윗면 높이)
tip_z = PU["z"] + PU["R"]
hor = np.concatenate([mesh[k] for k in names[:npr] if k.startswith(("tail_stab", "tail_elev", "tail_fin"))]).reshape(-1, 3)
under = hor[(hor[:, 2] > 200) & (np.abs(hor[:, 1]) < P.T2[0])]
z_under_min = float(under[:, 2].min())
wake_need = PU["z"] + PU["R"] + 20 + (P.xs - PU["x"]) * math.tan(math.radians(6))
M["clearance"] = {
    "rear_disk_3D_min_gap": {"new": round(g_new[0], 1), "at": g_new[1], "current": round(g_cur[0], 1), "current_at": g_cur[1],
                             "need_ge_current": round(g_cur[0], 1), "ok": g_new[0] >= g_cur[0] - 0.05},
    "rear_disk_edge_to_fin_root_LE_x": {"new": round(P.X0 - (L["xr"] + L["R"]), 1), "current": 35.4},
    "rear_disk_edge_to_fin_LE_at_disk_height_x": round(P.x_le(L["zProp"]) - (L["xr"] + L["R"]), 1),
    "stab_under_above_pusher_tip": {"new": round(z_under_min - tip_z, 1), "current": 69.6, "ok": z_under_min - tip_z >= 69.6,
                                    "z_under_min": round(z_under_min, 1), "pusher_tip_z": round(tip_z, 1)},
    "pusher_wake_6deg_plus20_need_z_under": round(wake_need, 1),
    "pusher_wake_ok": z_under_min >= wake_need,
    "pusher_wake_margin_at_stab_LE": round(z_under_min - wake_need, 1),
    "pusher_wake_6deg_plus20_at_stab_TE": round(PU["z"] + PU["R"] + 20 + (P.xs + P.ch - PU["x"]) * math.tan(math.radians(6)), 1),
    "pusher_wake_note": "지금 설계와 같은 정의(수평판 LE 에서 평가)라 여유는 작다. 수평판 TE 에서 재면 6°+20 선이 아랫면보다 위 — 지금 꼬리도 같음 (개선 아님, 퇴보 아님)",
}

# ---------------------------------------------------------------- 출력성: 핀 조각 아래 향 면 (검토 A2, z 위로 세워 출력)
def overhang(t, zmin=150.0):
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    vol = float(np.einsum("ij,ij->i", t[:, 0], n).sum() / 6)
    if vol < 0:
        n = -n
    a = np.linalg.norm(n, axis=1) / 2
    nz = n[:, 2] / np.maximum(2 * a, 1e-12)
    c = t.mean(1)
    up = c[:, 2] > zmin
    o45 = up & (nz < -math.cos(math.radians(45)))
    flat = up & (nz < -math.cos(math.radians(15)))
    yy = np.abs(c[flat, 1])
    return {"area_over45_cm2": round(float(a[o45].sum()) / 100, 1), "area_flat15_cm2": round(float(a[flat].sum()) / 100, 1),
            "flat15_abs_y_range": [round(float(yy.min()), 1), round(float(yy.max()), 1)] if len(yy) else None,
            "flat15_z_range": [round(float(c[flat, 2].min()), 1), round(float(c[flat, 2].max()), 1)] if len(yy) else None}


oh_new = overhang(mesh["tail_fin_R"])
oh_cur = overhang(R.load_cache(["tail_fin_R.npz"]))
fin_bottom = float(mesh["tail_fin_R"].reshape(-1, 3)[:, 2].min())
M["printability_fin"] = {
    "new": oh_new, "current": oh_cur, "fin_print_bottom_z": round(fin_bottom, 1),
    "stub_flat_len_y": round(P.T2[0] - P.y_j, 1), "stub_flat_len_y_prev_concept": round(P.T2[0] - 215.0, 1),
    "stub_height_above_bed": round(P.zm - P.t / 2 - fin_bottom, 1),
    "note": "z 위로 세워 출력할 때 높이 150 위에서 아래를 보는 면. over45 = 서포트 필요 (45° 넘음), flat15 = 거의 수평 (15° 안). "
            "굽힘 안쪽 아랫면은 지금 꼬리도 같은 R 30 굽힘이라 비슷. v2 는 수평판 토막을 70 → 16 mm 로 줄임",
}

# ---------------------------------------------------------------- 꼬리 용적
S, MAC, b, xAC = W["S"], W["MAC"], W["b"], W["xTube"]
Bfc, ch = P.Bfc, P.ch
lh = P.xs + 0.25 * ch - xAC
Sh = Bfc * ch
Vh = Sh * lh / (S * MAC)
hf = (P.zm - P.t / 2) - P.zB                     # 붐 중심 → 수평판 아랫면 (computeDesign 정의)
c_mid_root = P.x_te(P.zB) - P.x_le(P.zB)
c_mid_top = ch
Sv_proj = 2 * hf * (c_mid_root + c_mid_top) / 2   # 옆 투영 (computeDesign 정의와 같음)
z_mid = P.zB + hf / 2
x_ac_f = P.x_le(z_mid) + 0.25 * (P.x_te(z_mid) - P.x_le(z_mid))
lv = x_ac_f - xAC
Vv_proj = Sv_proj * lv / (S * b)
Vv_eff = Vv_proj * math.cos(P.a)
Sh_fin_proj = 2 * hf / math.cos(P.a) * (c_mid_root + c_mid_top) / 2 * math.sin(P.a) ** 2
cur_g = CUR["current_geom_tail"]
M["tail_volume"] = {
    "Vh": {"new": round(Vh, 4), "current": round(cur_g["Vh"], 4), "ok": Vh >= cur_g["Vh"],
           "def": "Sh·lh/(S·MAC), Sh = 핀 중심 사이(수평판 시위면) × 시위, lh = 수평판 c/4 − 날개 AC (computeDesign 정의)"},
    "Vv_proj": {"new": round(Vv_proj, 4), "current": round(cur_g["Vv"], 4), "def": "Sv = 2·h_f·(뿌리+위 시위)/2 옆 투영, l_v = 핀 c/4(가운데 높이) − 날개 AC"},
    "Vv_eff_cant": {"new": round(Vv_eff, 4), "current": round(cur_g["Vv"], 4), "ok": Vv_eff >= cur_g["Vv"],
                    "def": "기울기 15° 보정: 기운 면의 옆힘 ∝ 실제 면적·cos²15 = 옆 투영·cos15 (추정, 보수적)"},
    "Sh_dm2": round(Sh / 1e4, 3), "Sh_current_dm2": round(cur_g["Sht"] / 1e4, 3),
    "Sv_proj_dm2": round(Sv_proj / 1e4, 3), "Sv_current_dm2": round(cur_g["Sv"] / 1e4, 3),
    "Sh_extra_from_cant_fins_dm2_not_counted": round(Sh_fin_proj / 1e4, 3),
    "lh": round(lh, 1), "lh_current": round(cur_g["lh"], 1), "lv": round(lv, 1), "lv_current": round(cur_g["lv"], 1),
    "stab_AR_fin_cc": round(Bfc / ch, 2), "stab_AR_current": round(cur_g["ARt"], 2),
    "h_f_boomC_to_stab_under": round(hf, 1),
    "elev_area_dm2": {"new": round(P.elev_frac * ch * 2 * (P.y_elev_end - 0.5) / 1e4, 3),
                      "current": round(36 * 2 * 329 / 1e4, 3)},
    "rud_area_dm2_each": {"new": round((P.rud_z1 - P.rud_z0) / math.cos(P.a) * P.rud_frac * (P.x_te(160) - P.x_le(160)) / 1e4, 3),
                          "current": round(48 * 139 / 1e4, 3)},
}
# 승강타 힘 (추정): 면적 × τ(비율) × 팔
def tau(f):
    return 1.0 - (1.0 - f) ** 1.6 if f < 0.7 else 1.0   # 거친 근사 (얇은 날개 이론 곡선 비슷)


e_new = M["tail_volume"]["elev_area_dm2"]["new"] * tau(P.elev_frac) * lh
e_cur = M["tail_volume"]["elev_area_dm2"]["current"] * tau(0.30) * cur_g["lh"]
M["tail_volume"]["elev_power_ratio_est"] = round(e_new / e_cur, 3)
M["tail_volume"]["elev_power_ratio_by_frac_est"] = {
    f"{f:.2f}": round(f * ch * 2 * (P.y_elev_end - 0.5) / 1e4 * tau(f) * lh / e_cur, 3) for f in (0.22, 0.25, 0.30)}
# 방향타 (검토 A4): 면적 × τ(비율) × l_v × cos(기울기) — 지금 방향타 비율 48/132.5 = 0.36 (핀 가운데 높이)
RUD_FRAC_CUR = 48.0 / 132.5
rud_cur = M["tail_volume"]["rud_area_dm2_each"]["current"] * tau(RUD_FRAC_CUR) * cur_g["lv"]
rud_h = (P.rud_z1 - P.rud_z0) / math.cos(P.a)
c160 = P.x_te(160) - P.x_le(160)
M["tail_volume"]["rud_power_ratio_by_frac_est"] = {
    f"{f:.2f}": {"area_dm2_each": round(rud_h * f * c160 / 1e4, 3),
                 "ratio": round(rud_h * f * c160 / 1e4 * tau(f) * lv * math.cos(P.a) / rud_cur, 3)} for f in (0.20, 0.25, 0.30)}
M["tail_volume"]["rud_power_ratio_est"] = M["tail_volume"]["rud_power_ratio_by_frac_est"][f"{P.rud_frac:.2f}"]["ratio"]
M["tail_volume"]["control_power_def"] = ("면적 × τ(조종면 시위비) × 꼬리 팔 (방향타는 × cos15). τ(f) = 1 − (1 − f)^1.6 거친 근사 (얇은 날개 이론 비슷). "
                                         "지금: 승강타 0.30, 방향타 0.36. 추정 — AVL 로 확인")

# ---------------------------------------------------------------- 무게 추정 (지금 출력 방식 그대로, 같은 생성기 근사 외형 비율)
ac, an = B["areas_current_equiv"], B["areas_new"]
r = {k: an[k] / ac[k] for k in ("fin_piece", "stab_fixed_half", "elev_half", "rudder")}
rv = an["stab_fixed_half_vol"] / ac["stab_fixed_half_vol"]
# 지금 수평판 = 3 조각 (가운데 + 바깥 2), 반쪽 넓이 = 0..325. 새 수평판 반쪽 = 0..215 (토막이 핀 조각으로 감)
cur_mass = {"fin_x2": 135.0, "stab": 125.0, "elev": 40.8, "rudder_x2": 25.2, "plug_x2": 16.8, "covers": 7.6, "caps": 5.4}
stab_mix = 0.7 * r["stab_fixed_half"] + 0.2 * rv + 0.1 * 1.0
new_mass = {"fin_x2": 135.0 * r["fin_piece"], "stab": 125.0 * stab_mix, "elev": 40.8 * r["elev_half"],
            "rudder_x2": 25.2 * r["rudder"], "plug_x2": 16.8, "covers": 2 * 2.2 + 2 * 2.7, "caps": 5.4 + 2 * 0.6}
tot_new = sum(new_mass.values())
cl = B["carbon_len"]
carbon_new = {"stab_rod_D10_solid": cl["stab_rod_D10_solid"] * 83.8 / 688, "fin_spar_D10_8_x2": 2 * cl["fin_spar_D10_8_each"] * 7.3 / 167,
              "elev_rod_D3_total": cl["elev_rod_D3_n"] * cl["elev_rod_D3_each"] * 7.2 / 660, "rud_rod_D2_x2": 2 * cl["rud_rod_D2_each"] * 0.375 / 154}
carbon_cur = {"stab_rod_D10_solid": 83.8, "fin_spar_D10_8_x2": 14.6, "elev_rod_D3_total": 7.2, "rud_rod_D2_x2": 0.75}
M["mass_est"] = {
    "method": "지금 부품 무게(current.json, tail_check) × (새 외형 넓이 / 같은 생성기로 만든 지금 꼬리 근사 외형 넓이). 핀·조종면 = 넓이 비례 (셸·단일벽), "
              "수평판 = 0.7·넓이비 + 0.2·부피비 + 0.1 (자이로이드 3 % + 벽 1, 기능 자리 수 같음). 플러그 그대로, 덮개 4 개(지금 3), 마개 2 + 작은 마개 2. 추정",
    "area_ratio": {k: round(v, 3) for k, v in r.items()}, "stab_vol_ratio": round(rv, 3),
    "printed_current_g": {k: round(v, 1) for k, v in cur_mass.items()}, "printed_current_total_g": round(sum(cur_mass.values()), 1),
    "printed_new_g": {k: round(v, 1) for k, v in new_mass.items()}, "printed_new_total_g": round(tot_new, 1),
    "printed_delta_g": round(tot_new - sum(cur_mass.values()), 1),
    "gate_tail_g": [200, 355], "gate_alt_g": 356,
    "carbon_current_g": {k: round(v, 1) for k, v in carbon_cur.items()}, "carbon_new_g": {k: round(v, 1) for k, v in carbon_new.items()},
    "carbon_delta_g": round(sum(carbon_new.values()) - sum(carbon_cur.values()), 1),
    "servo_delta": "+1 승강타 서보 (9~13 g 급, 지금 1 → 2개) + 배선 약 2~3 g (추정)",
    "aircraft_printed_total_g_est": round(2658.7 + tot_new - sum(cur_mass.values()), 1), "aircraft_printed_gate_g": 2660,
}
# 무게중심 영향 (추정): 꼬리 부품 무게중심 x 이동
xc_new = {"fin": an["fin_centroid_x"], "stab": an["stab_c_x"]}
xc_cur = {"fin": ac["fin_centroid_x"], "stab": ac["stab_c_x"]}
dmom = (new_mass["fin_x2"] * xc_new["fin"] - cur_mass["fin_x2"] * xc_cur["fin"]) + \
       (new_mass["stab"] + new_mass["elev"]) * (P.xs + 0.45 * P.ch) - (cur_mass["stab"] + cur_mass["elev"]) * (1290 + 0.45 * 120) + \
       (new_mass["rudder_x2"] - cur_mass["rudder_x2"]) * 1400 + \
       sum(carbon_new.values()) * (P.x_rod) - sum(carbon_cur.values()) * 1326 + 11.0 * (P.xs + 60)
M["mass_est"]["cg_shift_x_mm_est"] = round(dmom / 8324.5, 1)
_dp, _dc = M["mass_est"]["printed_delta_g"], M["mass_est"]["carbon_delta_g"]
M["mass_est"]["tail_total_delta_g_est"] = [round(_dp + _dc + 9 + 2, 1), round(_dp + _dc + 13 + 3, 1)]
M["mass_est"]["tail_total_note"] = "출력물 Δ + 카본 Δ + 승강타 서보 1개 (9~13 g) + 배선 (2~3 g). 모두 추정 — 가벼워지지 않음"
M["mass_est"]["cg_note"] = "기체 8324.5 g, CG x 494 (mass_cg.json) 기준. +는 뒤로. 서보 1개 11 g 포함 (추정)"

# ---------------------------------------------------------------- 나사 점검
sc_out = []
for s in B["screws"]:
    ok = True
    note = []
    if s["len"] not in (8, 12, 20):
        ok = False; note.append("길이")
    if "upper_surface_z" in s:
        if s["tip_z"] > s["upper_surface_z"] - 0.8:
            ok = False; note.append("끝이 윗면 0.8 안쪽을 넘음")
    # 머리 자리 = 겉면에서 열린 카운터보어 (pos 아래 1 mm 는 부품 밖이어야)
    part = parts.get(s["head_part"])
    if part is not None:
        p = Vector(s["pos"][0], s["pos"][1], s["pos"][2] - 1.0)
        if part.is_inside(p):
            ok = False; note.append("머리 자리가 겉면에서 열리지 않음")
        q = Vector(s["pos"][0] + 4.0, s["pos"][1], s["pos"][2] + 1.5)
        if not part.is_inside(q) and not s["id"].startswith("tail_pod"):
            note.append("확인: 카운터보어 옆 4 mm 에 살 없음")
        if "tongue_top_z" in s:   # 머리 받침 (카운터보어 바닥 위, 구멍 Ø3.4 와 Ø6 사이) 에 살이 있어야
            if not part.is_inside(Vector(s["pos"][0] + 2.4, s["pos"][1], s["seat_z"] + 0.6)):
                ok = False; note.append("머리 받침에 살 없음")
    ip = parts.get(s["insert_part"])
    if ip is not None and "tongue_top_z" in s:
        if not ip.is_inside(Vector(s["pos"][0] + 3.2, s["pos"][1], s["tip_z"] - 1.0)):
            ok = False; note.append("인서트 둘레 살 없음")
        if ip.is_inside(Vector(s["pos"][0], s["pos"][1], s["tip_z"] - 1.0)):
            ok = False; note.append("인서트 구멍 없음")
    if "reach_into_insert_part" in s and s["reach_into_insert_part"] < 6.5:
        ok = False; note.append(f"물림 {s['reach_into_insert_part']:.2f} < 6.5 (지금 규칙 6.65)")
    e = {"id": s["id"], "len": s["len"], "pos": [round(x, 1) for x in s["pos"]], "dir": s["dir"],
         "head_part": s["head_part"], "insert_part": s["insert_part"], "ok": ok, "note": "; ".join(note)}
    for k in ("seat_z", "tongue_top_z", "tip_z", "reach_into_insert_part", "insert_top_z", "skin_above_insert", "upper_surface_z"):
        if k in s:
            e[k] = round(s[k], 2)
    sc_out.append(e)
M["screws"] = {"list": sc_out, "all_ok": all(x["ok"] for x in sc_out),
               "scope": "점검한 나사 = 수평판 이음 M3×8 8개 (C↔R, C↔L, R↔핀 R, L↔핀 L 이음마다 혀 2개) + 포드 M3×12 4개. 덮개·마개·혼 나사는 모델에 없음 (점검 안 함)",
               "rule": "지금 parts_tail.lap_joint 와 같음: 카운터보어 Ø6.0 × 3.2 → 받침 1.2 → 홈 틈 0.15 → 인서트 Ø4.2 × 6.7, 물림 6.65",
               "deferred": "덮개 4·봉 마개 4 의 M3×8 (lobe 두께 4.4) 와 조종면 혼 나사는 지금 parts_tail 코드 그대로 쓸 예정 — 개념 모델엔 없음. "
                           "마개가 2 → 4 개로 느는 lobe 자리 (기운 핀 굽힘 윗면) 는 확인 안 됨",
               "pod_note": "포드 카운터보어 Ø6.0 × 3.2 가 포드 벽 3.0 을 다 뚫어 머리가 카본 붐 겉면에 닿음 — 지금 꼬리 STEP 도 같음 (기존 사항, 통합 담당에 알림)"}

# ---------------------------------------------------------------- 형상 요약 / GV293 비율 비교
gv = json.load(open(OUT.parent / "ref" / "gv293_tail.json", encoding="utf-8"))
stab_top = P.zm + P.t / 2
yy = np.concatenate([mesh[k] for k in names[:npr] if k.startswith(("tail_stab", "tail_fin", "tail_elev"))]).reshape(-1, 3)
outer = yy[yy[:, 2] > P.zm]
outer_w = float(outer[:, 1].max() - outer[:, 1].min())
# GV293 측정과 같은 정의: 핀 바깥면 선(최대 두께)을 수평판 윗면 높이까지 연장한 폭
_zt = P.zm + P.t / 2
OW = 2 * ((P.yb - (_zt - P.zB) * math.tan(P.a)) + 0.06 * P.ch / math.cos(P.a))
M["geometry"] = {
    "fin_cant_deg": P.cant, "fin_sweep_LE_deg": P.swLE, "fin_sweep_TE_deg": P.swTE,
    "fin_root_chord_at_boomtop": round(P.c_root, 1), "fin_top_chord": P.ch, "fin_root_over_top": round(P.c_root / P.ch, 3),
    "fin_root_LE_x": P.X0, "fin_root_TE_x": round(P.te_root, 1),
    "stab_chord": P.ch, "stab_LE_x": round(P.xs, 1), "stab_TE_x": round(P.xs + P.ch, 1), "stab_rect_no_sweep": True,
    "stab_span_fin_cc": round(Bfc, 1), "stab_outer_width_mesh_above_chordline": round(outer_w, 1),
    "stab_outer_width_fin_lines": round(OW, 1),
    "stab_top_z": round(stab_top, 1), "stab_under_z": round(P.zm - P.t / 2, 1), "stab_chordline_z": round(P.zm, 1),
    "fin_h_boomtop_to_stabtop": round(stab_top - (P.zB + P.rB), 1), "fin_h_boombottom_to_stabtop": round(stab_top - (P.zB - P.rB), 1),
    "bend_R_centerline": P.Rb, "bend_R_outer": round(P.Rb + P.t / 2, 1), "bend_turn_deg": round(90 - P.cant, 1),
    "airfoil": "NACA 0012 (핀·굽힘·수평판 같은 단면)", "elev_chord_frac": P.elev_frac, "elev_chord": round(P.elev_frac * ch, 1),
    "elev_split": "가운데 y 0 에서 2 분할, 반쪽마다 서보 1 (y ±154 ≈ 폭의 1/4·3/4)", "rud_chord_frac": P.rud_frac,
    "rud_height_frac_of_exposed": round((P.rud_z1 - P.rud_z0) / ((P.zm - P.t / 2) - P.z_pt), 3),
    "pod_x": [P.pod_x0, round(P.te_root, 1)], "pod_D": P.pod_D, "boom_tube_end_x": P.tube_end_x,
    "stab_rod": f"카본 Ø10 꽉 찬 봉 {2 * P.stab_rod_end:.0f} (x {P.x_rod:.1f}, z {P.zm:.1f})",
    "fin_spar": f"카본 Ø10/8 튜브 {B['carbon_len']['fin_spar_D10_8_each']:.0f} × 2 (기운 핀 면 안, 시위 30 %)",
}
ratios = {
    "stab_chord/MAC": (P.ch / MAC, gv["ratios"]["stab_chord_over_MAC"], CUR["proportions"]["current"]["stab_chord/MAC"]),
    "fin_h_boomtop_to_stabtop/MAC": ((stab_top - P.zB - P.rB) / MAC, gv["ratios"]["fin_h_boomtop_over_MAC"], CUR["proportions"]["current"]["fin_h_boomTop_to_stabTop/MAC"]),
    "stab_outer/boom_spacing": (OW / (2 * W["yb"]), gv["ratios"]["stab_outer_over_boom_spacing"], CUR["proportions"]["current"]["stab_outer_span/boom_spacing"]),
    "fin_h_boomtop/stab_span_cc": ((stab_top - P.zB - P.rB) / Bfc, gv["ratios"]["fin_h_over_stab_span"], 201.9 / 730),
    "stab_AR_cc": (Bfc / ch, 804.7 / 208, 730 / 120),
    "fin_root/top_chord": (P.c_root / ch, 219.9 / 208.3, 145 / 120),
    "fin_top_chord/stab_chord": (1.0, 208.3 / 208, 1.0),
    "Sh/Sw": (Sh / S, gv["ratios"]["Sh_over_Sw"], CUR["proportions"]["current"]["stab_area/wing_area"]),
    "tail_arm/MAC": (lh / MAC, gv["ratios"]["tail_arm_over_MAC"], CUR["proportions"]["current"]["tail_arm_lh/MAC"]),
    "cant_deg": (P.cant, 15, 0), "sweep_LE_deg": (P.swLE, 13.7, 8.6), "sweep_TE_deg": (P.swTE, 11.7, 0),
    "elev_frac": (P.elev_frac, 0.22, 0.30), "rud_frac": (P.rud_frac, 0.20, 0.33),
    "corner_R_outer/stab_chord": ((P.Rb + P.t / 2) / ch, 45.7 / 208, (30 + 7.2) / 120),
    "t/c": (0.12, 0.16, 0.12),
}
M["ratios_new_gv293_current"] = {k: [round(a, 3), round(b_, 3), round(c, 3)] for k, (a, b_, c) in ratios.items()}

# ---------------------------------------------------------------- 제약 요약
viol = []
if not M["tail_volume"]["Vh"]["ok"]: viol.append("Vh")
if not M["tail_volume"]["Vv_eff_cant"]["ok"]: viol.append("Vv")
if not all(p["print"]["fits_240"] for p in piece.values()): viol.append("출력 240")
if not M["clearance"]["rear_disk_3D_min_gap"]["ok"]: viol.append("리프트 원판 틈")
if not M["clearance"]["stab_under_above_pusher_tip"]["ok"]: viol.append("푸셔 높이차")
if not M["clearance"]["pusher_wake_ok"]: viol.append("푸셔 후류 6°+20")
if inter: viol.append("겹침")
if not M["screws"]["all_ok"]: viol.append("나사")
if not all(p["valid"] and p["n_solids"] == 1 for p in piece.values()): viol.append("솔리드")
soft = []
me = M["mass_est"]
if me["printed_new_total_g"] > me["gate_alt_g"]:
    soft.append(f"출력물 무게 추정 {me['printed_new_total_g']:.1f} g > 꼬리 관문 {me['gate_alt_g']} (+{me['printed_new_total_g'] - me['gate_alt_g']:.1f}), "
                f"기체 {me['aircraft_printed_total_g_est']:.1f} > {me['aircraft_printed_gate_g']} — 추정 (넓이 비례), 슬라이스로 확인 필요. 카본은 {me['carbon_delta_g']:+.1f} g")
if M["tail_volume"]["elev_power_ratio_est"] < 0.8:
    soft.append(f"승강타 조종력 (면적×효율×팔) 지금의 약 {M['tail_volume']['elev_power_ratio_est']:.2f} 배 (추정) — GV293 비율 0.22 를 따른 결과")
if M["tail_volume"]["rud_power_ratio_est"] < 0.8:
    soft.append(f"방향타 조종력 (면적×효율×팔×cos15) 지금의 약 {M['tail_volume']['rud_power_ratio_est']:.2f} 배 (추정) — 방향타 면적 "
                f"{M['tail_volume']['rud_area_dm2_each']['new']:.3f} vs 지금 {M['tail_volume']['rud_area_dm2_each']['current']:.3f} dm² (개당), "
                f"GV293 비율 0.20 을 따른 결과. [확인 필요] rudFrac 0.20 / 0.30")
soft.append("꼬리 전체 무게 (출력물 + 카본 + 서보 1개 + 배선) 약 %+.0f ~ %+.0f g (추정)" % tuple(me["tail_total_delta_g_est"]))
soft.append("CG 약 +%.1f mm 뒤로 (추정, 꼬리 무게중심 이동 + 서보 1개)" % me["cg_shift_x_mm_est"])
M["constraints"] = {"violations": viol, "n_violations": len(viol), "soft_flags": soft,
                    "checked": ["Vh ≥ 지금", "Vv(기울기 보정) ≥ 지금", "출력 조각 ≤ 240 (세움 시위 250 안 씀)", "뒤 리프트 원판 3D 틈 ≥ 지금",
                                "수평판 아랫면 − 푸셔 끝 ≥ 지금 69.6", "푸셔 후류 6° + 20", "부품·붐 겹침 없음",
                                "나사 M3×8/12/20, 겉면 카운터보어에서 일직선, 끝이 겉면 안, 이음 물림 ≥ 6.5, 받침·인서트 둘레 살", "솔리드 하나씩 유효", "100 % PLA + 카본 봉, 접착 없음 (모양상)"]}
pe = OUT / "work" / "param_eval.json"
if pe.exists():
    M["computeDesign_param_eval"] = {"by": "tools/cd/param_eval.py (computeDesign b = 1500/1800/2050/2200 결과에 새 꼬리 식을 넣음, 읽기만)",
                                     "result": json.load(open(pe, encoding="utf-8"))}
M["revision"] = {
    "v": 2, "after_review": "gv293tail/check.md (조건부 통과)",
    "fixed": {
        "A1": "이음 M3×8: 지금 parts_tail 규칙 그대로 (혀 = 아랫면 + 3.2 + 1.2, 카운터보어 Ø6.0, 인서트는 홈 천장 위). 물림 3.5 → 6.65, 인서트 위 외피 0.8~1.05 → 3.9~4.2",
        "A2": "핀 토막 이음 y 215 → 270 (평평한 토막 70.8 → 15.8 mm), 수평판 3조각 C(±100) / R / L. 조각 20 → 21",
        "A3": "승강타 힌지봉 Ø3 을 y 0 에서 둘로 (각 286.3), 구멍은 y ±2.0 에서 막힘 → 반쪽끼리 묶이지 않음",
        "A4": "방향타 조종력 약 0.38 배 (추정) soft flag + [확인 필요] rudFrac 0.20 / 0.30",
        "B4": "핀 회전 방향: 물체 기준 R −28°, L +28° (토막이 짧아져 18° → 28°)",
        "B5": "무게 표현: 꼬리 전체 (서보·배선 포함) +6 ~ +11 g (추정)",
        "B6": "computeDesign 스펙: b=2050 상수 없앰, 고정점 반복, ch 하한·올림 명시 — notes 6-1, work/param_eval.json",
    }}
json.dump(M, open(OUT / "metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
print(json.dumps({k: M[k] for k in ("clearance", "tail_volume", "constraints")}, ensure_ascii=False, indent=1, default=float))
print(json.dumps(M["mass_est"], ensure_ascii=False, indent=1))
for k, p in piece.items():
    print(k, p["valid"], p["n_solids"], p["vol_cm3"], p["print"])
print(inter)
print([ (s["id"], s["ok"], s["note"]) for s in sc_out])
