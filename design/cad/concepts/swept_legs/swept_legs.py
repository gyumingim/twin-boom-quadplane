"""swept_legs.py — 개념: 뒤로 45° 꺾은 맨 카본 다리 + 45° 붐 클램프 (CR-L2, 사용자 2026-10-10)

PLA 엘보·발·덮개 없이: 붐(Ø25) 에 45° 클램프(구입품 가정 [확인 필요]) → 카본 Ø18/16 다리 → 고무 캡.
다리 위치 x 27 / 945 (지금 다리 자리), 땅 높이 = 지금 발 바닥 z (geom), 다리는 뒤(+x)로 45°.
개념 확인용 (뷰어·Fusion 표시). 본 CAD 반영은 다음 리비전에서 통합 담당.
실행: python swept_legs.py  → swept_legs.step, parts/*.step, swept_legs_report.json
"""
import json, math, os, sys
from build123d import *

HERE = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.dirname(os.path.dirname(HERE))
g = json.load(open(os.path.join(CAD, "geom_2050.json"), encoding="utf-8"))
L = g["G"]["fus"]["gear"]["legs"]
man = json.load(open(os.path.join(CAD, "out", "manifest.json"), encoding="utf-8"))
bb = man["refs"]["nodes_ref_boom_R"]["bbox_datum"]
BOOM_D = bb["size"][2]                       # 25
BOOM_Z = (bb["min"][2] + bb["max"][2]) / 2   # 54.5
Y = L["y"]                                   # 365
Z_GROUND = man["parts"]["gear_foot_front_R"]["bbox_datum"]["min"][2]   # 지금 발 바닥 (땅)
TUBE_D, TUBE_d = L["tube"]["D"], L["tube"]["d"]
SWEEP = 45.0
CL_LEN, CL_WALL = 30.0, 4.0                  # 붐 고리 길이·벽 (알루미늄 클램프 가정)
SOCK_LEN, SOCK_WALL = 35.0, 4.0              # 다리 소켓
CAP_H = 12.0                                 # 고무 캡 (관 끝 덮개)
s, c = math.sin(math.radians(SWEEP)), math.cos(math.radians(SWEEP))
d = Vector(s, 0, -c)                         # 다리 방향 (아래·뒤)

def along(p0, length, r_out, r_in=0.0):
    """p0 에서 d 방향 원통 (속 빈)"""
    pl = Plane(origin=p0, z_dir=d)
    sol = pl * Cylinder(r_out, length, align=(Align.CENTER, Align.CENTER, Align.MIN))
    if r_in > 0:
        sol -= pl * Cylinder(r_in, length, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return sol

parts, rep = {}, {"sweep_deg": SWEEP, "boom_D": BOOM_D, "boom_z": BOOM_Z, "z_ground": Z_GROUND, "legs": []}
for tag, x in (("front", L["x"][0]), ("rear", L["x"][1])):
    for side, sy in (("R", 1), ("L", -1)):
        y = sy * Y
        # 클램프: 붐 고리 + 아래로 45° 소켓
        ring = Pos(x, y, BOOM_Z) * Rot(0, 90, 0) * Cylinder(BOOM_D / 2 + CL_WALL, CL_LEN)
        p_sock = Vector(x, y, BOOM_Z - BOOM_D / 2 - 2.0)          # 소켓 시작 = 붐 바로 아래
        sock = along(p_sock - d * 6, SOCK_LEN + 6, TUBE_D / 2 + SOCK_WALL)
        web = Pos(x + 4, y, BOOM_Z - BOOM_D / 2 - 4) * Box(CL_LEN, 2 * (TUBE_D / 2 + SOCK_WALL), 14)
        clamp = ring + sock + web
        clamp -= Pos(x, y, BOOM_Z) * Rot(0, 90, 0) * Cylinder(BOOM_D / 2 + 0.1, CL_LEN + 80)
        clamp -= along(p_sock, SOCK_LEN + 1, TUBE_D / 2 + 0.1)
        # 다리 길이: 캡 바닥이 땅에 닿게
        z_tube_top = p_sock.Z
        leg_len = (z_tube_top - Z_GROUND - CAP_H * c) / c
        tube = along(p_sock, leg_len, TUBE_D / 2, TUBE_d / 2)
        p_end = p_sock + d * leg_len
        cap = along(p_end - d * 15, 15 + CAP_H, TUBE_D / 2 + 1.5)
        cap = fillet(cap.edges().group_by(Axis(p_end, d))[-1], 4) if False else cap
        n = f"{tag}_{side}"
        parts[f"swept_clamp_{n}"] = clamp
        parts[f"swept_leg_{n}"] = tube
        parts[f"swept_cap_{n}"] = cap
        rep["legs"].append({"leg": n, "x_top": x, "len_mm": round(leg_len, 1),
                            "foot_x": round(p_end.X + d.X * CAP_H, 1), "foot_z": round(p_end.Z + d.Z * CAP_H, 1)})

os.makedirs(os.path.join(HERE, "parts"), exist_ok=True)
for n, sol in parts.items():
    export_step(sol, os.path.join(HERE, "parts", n + ".step"))
export_step(Compound(list(parts.values())), os.path.join(HERE, "swept_legs.step"))
Lsum = sum(l["len_mm"] for l in rep["legs"])
rep["carbon_g"] = round(Lsum * math.pi / 4 * (TUBE_D**2 - TUBE_d**2) * 1.55e-3, 1)
rep["carbon_g_now"] = round(4 * L["h"] * math.pi / 4 * (TUBE_D**2 - TUBE_d**2) * 1.55e-3, 1)
rep["clamp_vol_cm3_each"] = round(parts["swept_clamp_front_R"].volume / 1000, 1)
rep["clamp_g_each_alu_est"] = round(parts["swept_clamp_front_R"].volume / 1000 * 2.7, 1)
json.dump(rep, open(os.path.join(HERE, "swept_legs_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(rep, ensure_ascii=False, indent=1))
