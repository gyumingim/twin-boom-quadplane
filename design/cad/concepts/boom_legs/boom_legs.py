"""boom_legs.py — 붐 끝 PLA 엘보 + 카본 다리 착륙장치 개념 (검토용, 기존 모듈은 읽기만)

옆에서 본 모양 ㄷ/冂: 붐(위) + 앞·뒤 다리(아래로). 동체 아래 PLA 착륙장치(gear_*)는 없앤다고 보고 계산.

    cd design/cad && python concepts/boom_legs/boom_legs.py            # 파트 + 점검 + STEP + 그림
    python concepts/boom_legs/boom_legs.py --no-img                     # 그림 빼고

만드는 것 (이 폴더 안만):
  boom_legs_concept.step   엘보·캡·발·카본 다리·카본 붐(참조) — 기체 좌표
  boom_legs_report.json    치수·점검·나사·무게·하중 추정
  img/*.png                전체 등각·옆, 앞/뒤 엘보 확대
  cache/*.npz              기체 메쉬 캐시 (out/stl 에서, 지워도 됨)

좌표: x 코 끝 0 → 뒤 +, y 오른쪽 +, z 위 +, mm. 오른쪽(R)을 만들고 XZ 거울로 왼쪽(L).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

from build123d import Compound, Plane, Pos, Solid, Vector, export_step, mirror, Box, Align

HERE = Path(__file__).resolve().parent
CAD = HERE.parents[1]
sys.path.insert(0, str(CAD))
import cadlib as cl  # noqa: E402
import geom  # noqa: E402
import iface_boom as IB  # noqa: E402
import iface_tail as IT  # noqa: E402

# ------------------------------------------------------------------ 개념 상수 (이 파일만)
GROUND_CLR_MIN = 40.0     # 요구: 동체 바닥 · 푸셔 프롭 끝 ≥ 40 (현재 동체 착륙장치 없앤 상태)
Z_GROUND = -165.0         # 고른 땅 높이 (푸셔 끝 −119.9 → 45.1, 여유 5 = 발 패드 눌림·붐 처짐 일부)
LEG_OD, LEG_ID = 16.0, 14.0   # 카본 롤랩 튜브 Ø16/14 (표준 규격)
SOCK = 40.0               # 다리 소켓 깊이 (2.5 D)
BOSS_R = 12.5             # 다리 소켓 보스 반경 (벽 4.4)
SLEEVE_T = 3.0            # 앞 엘보 바깥 슬리브 벽
FRONT_LEG_DX = 14.0       # 앞 다리 축 = 붐 앞끝 − 14 (붐 끝면 ↔ 소켓 구멍 사이 벽 5.9)
SPIGOT_L = 36.0           # 앞 엘보 속 스피곳 (붐 속, 맞물림 ≥ 1.2 OD = 30)
PLATE_CLR_Z = 65.8         # 모터 판 아랫면(가장 낮은 곳 ≈ 66.2, 3° 기울기) 아래
MOUNT_GAP = 2.0           # 앞 엘보 슬리브 끝 ↔ 구입 모터 마운트
X_REAR_LEG = 1150.0       # 뒤 다리 축 x (포드 앞끝 1193.4 앞, 뒤 모터 마운트 뒤끝 1018.5 뒤)
RCLAMP_L = 50.0           # 뒤 클램프 x 길이
RCLAMP_HW = 22.5          # 뒤 클램프 y 반폭 (노드 캡과 같음: 나사 18 + 인서트 2.1 + 벽 2.4)
RCLAMP_SCREW_Y = 18.0
RCLAMP_SCREW_DX = 15.0
SPLIT_GAP = 1.0           # 뒤 클램프 두 반쪽 사이 틈 (조이면 붐을 잡음)
CLAMP_BORE = 25.2         # 뒤 클램프 붐 구멍 (노드 bC 와 같음)
PIN_D = 3.2               # 회전 방지 PLA 핀 (붐 Ø3.5 구멍) — REQUIREMENTS 25 줄
PIN_DX = -22.0            # 뒤 핀 x = 다리 축 − 22 (소켓 구멍과 떨어짐)
FOOT_D, FOOT_T = 40.0, 6.0    # 발 원판
FOOT_SOCK = 20.0          # 발 소켓 깊이
SLIT_W = 1.2              # 소켓 조임 홈
RHO_CF = 1.55             # 카본 튜브 g/cm³ (추정)
E_CF = 70000.0            # 카본 롤랩 튜브 굽힘 탄성계수 MPa (보수 추정)


def xcyl(r, x0, x1, y, z):
    return Solid.make_cylinder(r, x1 - x0, Plane(origin=(x0, y, z), z_dir=(1, 0, 0)))


def zcyl(r, z0, z1, x, y):
    return Solid.make_cylinder(r, z1 - z0, Plane(origin=(x, y, z0)))


def zcone(r0, r1, z0, z1, x, y):
    return Solid.make_cone(r0, r1, z1 - z0, Plane(origin=(x, y, z0)))


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def single(s, what):
    sol = s.solids() if hasattr(s, "solids") else [s]
    if len(sol) != 1:
        sol = sorted(sol, key=lambda q: q.volume, reverse=True)
        print(f"[경고] {what}: 솔리드 {len(sol)}개 → 가장 큰 것", file=sys.stderr)
    return sol[0]


def try_fillet(s, r, sel):
    try:
        e = sel(s)
        return s.fillet(r, e) if e else s
    except Exception:  # noqa: BLE001
        return s


# ------------------------------------------------------------------ 기하 값
def dims(g) -> dict:
    B = g.boom
    zc, ro, ri = float(B.z), float(B.OD) / 2, float(B.ID) / 2
    x0 = float(B.x0)
    m = g.K.mot
    mount_f0 = float(g.lift.xf) - float(m.cL) / 2
    mount_r1 = float(g.lift.xr) + float(m.cL) / 2
    plate_x0 = float(g.lift.xf) - float(m.mpl) / 2
    td = IT.dims(g)
    push_tip = float(g.push.z) - float(g.push.R)
    fus_bot = min(s["zb"] for s in g.fus.st)
    z_bore_top = zc - ro - 3.0          # 다리 소켓 구멍 위끝 (앞·뒤 같게 → 다리 4개 같은 길이)
    z_bb = z_bore_top - SOCK            # 엘보 아래끝 (소켓 입구)
    z_rod_bot = Z_GROUND + FOOT_T       # 다리 아래끝 (발 소켓 바닥)
    L_rod = z_bore_top - z_rod_bot
    return {"boom_OD": ro * 2, "boom_ID": ri * 2, "boom_y": float(B.y), "boom_z": zc, "boom_x_front": x0,
            "boom_x_rear": float(td["tube_end_x"]), "pod_x0": float(td["pod_x0"]),
            "mount_front_x1": mount_f0, "plate_x0": plate_x0, "mount_rear_x1": mount_r1, "lift_prop_z": float(g.lift.zProp),
            "lift_xf": float(g.lift.xf), "lift_xr": float(g.lift.xr), "lift_R": float(g.lift.R),
            "push_x": float(g.push.x), "push_z": float(g.push.z), "push_R": float(g.push.R), "push_tip_z": push_tip,
            "fus_bottom_z": fus_bot, "gear_ground_z_now": float(g.K.gear.zG),
            "x_leg_front": x0 - FRONT_LEG_DX, "x_leg_rear": X_REAR_LEG,
            "z_bore_top": z_bore_top, "z_elbow_bottom": z_bb, "z_ground": Z_GROUND, "z_rod_bottom": z_rod_bot,
            "rod_L": L_rod, "rod_exposed": (z_bb) - (Z_GROUND + FOOT_T + FOOT_SOCK),
            "clr_push_tip": push_tip - Z_GROUND, "clr_fus_bottom": fus_bot - Z_GROUND,
            "clr_push_now": push_tip - float(g.K.gear.zG), "clr_fus_now": fus_bot - float(g.K.gear.zG),
            "ground_z_needed": min(push_tip, fus_bot) - GROUND_CLR_MIN,
            "nose_hole_x": x0 + IB.BOOM_NOSE_HOLE_FROM_END, "node_x_main": float(g.wing.xTube), "node_x_rear": float(g.K.node.xR),
            "mass_vtol_kg": float(g.inputs.mVtol), "FfootU": float(g.G.struct.FfootU) if hasattr(g, "G") else float(g.struct.FfootU)}


# ------------------------------------------------------------------ 소켓 조임 귀 (다리 · 발 공용)
def slit_clamp(body, hw, pid, xa, ya, z_lo, z_hi, z_screw, side_y=1, ear_out=True):
    """소켓 보스 (축 xa, ya) 의 바깥(+y·side_y) 쪽에 세로 홈 + 귀 2개, M3×12 1개 (x 방향, 뒤 → 앞).
    홈 = x 평면 xa 에서 폭 SLIT_W, 구멍 반경 → 귀 끝까지, z_lo..z_hi."""
    rb = (LEG_OD + cl.BORE_CLR) / 2
    sy = side_y
    ear_y0, ear_y1 = rb + 1.75 + 0.5, rb + 1.75 + 0.5 + 9.0        # 귀 y (축에서) — 나사 축 y = rb + 1.75 + 3.5
    ys = ya + sy * (rb + 1.75 + 3.5 + 0.5)
    ear = box(xa - 10.0, xa + 8.5, *sorted((ya + sy * (BOSS_R - 2.0), ya + sy * ear_y1)), z_screw - 7.0, z_screw + 7.0)
    body = body.fuse(ear)
    slit = box(xa - SLIT_W / 2, xa + SLIT_W / 2, *sorted((ya + sy * (rb - 0.5), ya + sy * (ear_y1 + 1))), z_lo - 1, z_hi)
    body = body.cut(slit)
    # 나사: 머리 = 귀 뒤면 (x = xa + 8.5) → −x, 카운터보어 3.2 → 자리 xa + 5.3, 끝 xa − 6.7. 인서트 = 홈 앞면 xa − 0.6 → −x 6.7 (물림 6.1)
    head = Vector(xa + 8.5, ys, z_screw)
    body = body.cut(cl.clearance_hole(head, (-1, 0, 0), length=8.5 - SLIT_W / 2 + 0.3, log=hw, label="M3x12 socket slit clamp",
                                      id=f"{pid}-slit", screw_len=12, head_surface="rear"))
    body = body.cut(cl.insert_hole(Vector(xa - SLIT_W / 2, ys, z_screw), (-1, 0, 0), log=hw, label="M3 insert (slit clamp)"))
    return body


# ------------------------------------------------------------------ 앞 엘보 (붐 앞끝, 앞끝 마개 대신)
def front_elbow(g, D):
    hw = cl.HwLog()
    pid = "leg_elbow_front_R"
    yc, zc, x0 = D["boom_y"], D["boom_z"], D["boom_x_front"]
    ro, ri = D["boom_OD"] / 2, D["boom_ID"] / 2
    xl = D["x_leg_front"]
    rs = ro + SLEEVE_T
    x_sleeve_end = D["mount_front_x1"] - MOUNT_GAP
    z_bt, z_bb = D["z_bore_top"], D["z_elbow_bottom"]
    # 몸통: 가로 슬리브 (다리 축 ~ 마운트 앞) + 위 둥근 머리 + 원뿔 + 아래 소켓 보스
    s = xcyl(rs, xl, x_sleeve_end, yc, zc)
    s = s.fuse(zcyl(rs, z_bt + 1.0, zc, xl, yc))
    s = s.fuse(single((Pos(xl, yc, zc) * Solid.make_sphere(rs)).intersect(box(xl - rs - 1, xl + rs + 1, yc - rs - 1, yc + rs + 1, zc, zc + rs + 1)), "dome"))
    s = s.fuse(zcone(BOSS_R, rs, z_bt - 14.0, z_bt + 1.0, xl, yc))
    s = s.fuse(zcyl(BOSS_R, z_bb, z_bt - 14.0 + 0.01, xl, yc))
    # 나사 패드 (붐 앞끝 구멍 아래)
    xs = D["nose_hole_x"]
    z_pad = zc - rs - 4.0
    s = s.fuse(box(xs - 6.0, xs + 6.0, yc - 7.0, yc + 7.0, z_pad, zc - ro))
    s = single(s, "front body")
    # 붐 벽 홈 (스피곳과 슬리브 사이 고리 틈) + 스피곳을 슬리브 뒤로 연장
    r_sp = (D["boom_ID"] - 0.2) / 2
    ring = xcyl(ro + 0.1, x0, x_sleeve_end + 1, yc, zc).cut(xcyl(r_sp, x0 - 1, x_sleeve_end + 2, yc, zc))
    s = s.cut(ring)
    s = s.fuse(xcyl(r_sp, x_sleeve_end - 0.5, x0 + SPIGOT_L, yc, zc))
    # 구입 모터 마운트 윗판 (68×68, 아랫면 z ≈ 66.2~68, x −63 부터) 아래로 비킴: x ≥ 판 앞끝 − 2 에서 z > PLATE_CLR_Z 잘라냄
    #   → 그 구간 슬리브는 위가 열린 C 모양 (붐 윗면은 판이 덮음)
    s = s.cut(box(D["plate_x0"] - 2.0, x_sleeve_end + 5, yc - 40, yc + 40, PLATE_CLR_Z, zc + 40))
    s = try_fillet(s, 1.5, lambda q: q.edges().filter_by_position("X", x0 + SPIGOT_L - 0.1, x0 + SPIGOT_L + 0.1))
    # 다리 소켓
    s = s.cut(cl.bore(Vector(xl, yc, z_bb), (0, 0, 1), SOCK, LEG_OD, log=hw, label=f"carbon leg Ø{LEG_OD:g}/{LEG_ID:g} socket"))
    s = slit_clamp(s, hw, pid, xl, yc, z_bb, z_bb + 26.0, z_bb + 12.0, side_y=1)
    # 붐 앞끝 구멍 (기존 Ø3.5, 앞끝 + 6) 으로 M3×12: 머리 = 패드 아랫면, 인서트 = 스피곳 아랫면
    head = Vector(xs, yc, z_pad)
    s = s.cut(cl.clearance_hole(head, (0, 0, 1), length=(zc - r_sp) - z_pad + 0.5, log=hw,
                                label="M3x12 through existing boom nose hole (Ø3.5) = anti-rotation + retention",
                                id=f"{pid}-nose", screw_len=12, head_surface="lower"))
    s = s.cut(cl.insert_hole(Vector(xs, yc, zc - r_sp), (0, 0, 1), log=hw, label="M3 insert (spigot, radial from below)"))
    s = s.cut(Solid.make_cylinder(1.5, cl.INSERT_DEPTH + 1.5, Plane(origin=(xs, yc, zc - r_sp))))
    seat = z_pad + cl.CBORE_DEPTH
    info = {"screw_seat_z": seat, "screw_tip_z": seat + 12, "insert_entry_z": zc - r_sp,
            "engage_in_insert": round(seat + 12 - (zc - r_sp), 2), "sleeve_x": [xl, x_sleeve_end], "spigot_x": [x0, x0 + SPIGOT_L],
            "grip_outer": round(x_sleeve_end - x0, 1), "grip_inner": SPIGOT_L}
    return single(s, "front elbow"), hw, info


# ------------------------------------------------------------------ 뒤 클램프 엘보 (포드 앞, 두 반쪽)
def rear_elbow(g, D):
    hw_l, hw_c = cl.HwLog(), cl.HwLog()
    yc, zc = D["boom_y"], D["boom_z"]
    ro = D["boom_OD"] / 2
    xl = D["x_leg_rear"]
    xa, xb = xl - RCLAMP_L / 2, xl + RCLAMP_L / 2
    rbore = CLAMP_BORE / 2
    z_bt, z_bb = D["z_bore_top"], D["z_elbow_bottom"]
    z_low_bot = zc - ro - 4.0
    zs = zc - SPLIT_GAP / 2
    # 아래 반쪽
    lo = box(xa, xb, yc - RCLAMP_HW, yc + RCLAMP_HW, z_low_bot, zs)
    lo = try_fillet(lo, 4.0, lambda q: q.edges().filter_by_position("Z", z_low_bot - 0.1, z_low_bot + 0.1))
    lo = lo.fuse(zcone(BOSS_R, RCLAMP_HW - 1.0, z_bt - 14.0, z_low_bot + 0.5, xl, yc))
    lo = lo.fuse(zcyl(BOSS_R, z_bb, z_bt - 14.0 + 0.01, xl, yc))
    lo = single(lo, "rear lower")
    lo = lo.cut(xcyl(rbore, xa - 1, xb + 1, yc, zc))
    lo = lo.cut(cl.bore(Vector(xl, yc, z_bb), (0, 0, 1), SOCK, LEG_OD, log=hw_l, label=f"carbon leg Ø{LEG_OD:g}/{LEG_ID:g} socket"))
    lo = slit_clamp(lo, hw_l, "leg_clamp_rear_low_R", xl, yc, z_bb, z_bb + 26.0, z_bb + 12.0, side_y=1)
    ins = [(xl + dx, yc + dy) for dx in (-RCLAMP_SCREW_DX, RCLAMP_SCREW_DX) for dy in (-RCLAMP_SCREW_Y, RCLAMP_SCREW_Y)]
    for (x, y) in ins:
        lo = lo.cut(cl.insert_hole(Vector(x, y, zs), (0, 0, -1), log=hw_l, label="M3 insert (rear clamp, from split face)"))
    # 회전 방지 PLA 핀 Ø3.2 → 새 붐 구멍 Ø3.5 (아래 벽, x = 다리 − 22)
    xp = xl + PIN_DX
    z_in = zc - D["boom_ID"] / 2
    pin = zcyl(PIN_D / 2, zc - rbore - 1.0, z_in + 0.5 - 0.5, xp, yc)
    pin = pin.fuse(zcone(PIN_D / 2, PIN_D / 2 - 0.5, z_in - 0.5 + 0.0, z_in + 0.5, xp, yc))
    lo = single(lo.fuse(pin), "rear lower + pin")
    # 위 반쪽 (캡)
    z_cap_top = zc + ro + 5.0
    cap = box(xa, xb, yc - RCLAMP_HW, yc + RCLAMP_HW, zc + SPLIT_GAP / 2, z_cap_top)
    cap = try_fillet(cap, 8.0, lambda q: q.edges().filter_by_position("Z", z_cap_top - 0.1, z_cap_top + 0.1).filter_by(lambda e: abs(e.tangent_at(0.5).X) > 0.9))
    cap = single(cap, "cap").cut(xcyl(rbore, xa - 1, xb + 1, yc, zc))
    seat = (zs - 6.2) + 20.0       # 나사 끝 = 인서트 입구 − 6.2 (물림 6.2), 길이 20 → 머리 자리
    for i, (x, y) in enumerate(ins):
        # 캡 윗면 (둥근 모서리 아래라도 카운터보어 Ø6 를 자리까지 뚫음)
        cb_len = z_cap_top + 1.0 - seat
        cap = cap.cut(Solid.make_cylinder(cl.CBORE_D / 2, cb_len, Plane(origin=(x, y, seat))))
        cap = cap.cut(Solid.make_cylinder(cl.SCREW_D / 2, seat - zc, Plane(origin=(x, y, zc))))
        hw_c.add("screw", (x, y, seat), (0, 0, -1), label="M3x20 rear clamp cap -> lower insert", id=f"leg_clamp_rear_R-{i + 1}",
                 screw_len=20, head_surface="upper", d=cl.SCREW_D)
    info = {"x": [xa, xb], "screw_seat_z": seat, "screw_tip_z": seat - 20, "insert_entry_z": zs,
            "engage_in_insert": round(zs - (seat - 20), 2), "pin_x": xp, "new_boom_hole_from_rear": round(D["boom_x_rear"] - xp, 2),
            "gap_to_pod": round(D["pod_x0"] - xb, 1), "gap_to_rear_mount": round(xa - D["mount_rear_x1"], 1)}
    return single(lo, "rear lower"), single(cap, "rear cap"), hw_l, hw_c, info


# ------------------------------------------------------------------ 발
def foot(D, x, y):
    hw = cl.HwLog()
    zg = Z_GROUND
    s = zcyl(FOOT_D / 2, zg, zg + FOOT_T, x, y)
    s = try_fillet(s, 2.0, lambda q: q.edges().filter_by_position("Z", zg - 0.1, zg + 0.1))
    s = s.fuse(zcone(FOOT_D / 2 - 2, BOSS_R, zg + FOOT_T - 0.01, zg + FOOT_T + 6, x, y))
    s = s.fuse(zcyl(BOSS_R, zg + FOOT_T + 5.99, zg + FOOT_T + FOOT_SOCK + 2.0, x, y))
    s = single(s, "foot")
    s = s.cut(cl.bore(Vector(x, y, zg + FOOT_T + FOOT_SOCK + 2.0), (0, 0, -1), FOOT_SOCK + 2.0, LEG_OD, log=hw, label="leg socket"))
    s = slit_clamp(s, hw, "leg_foot", x, y, zg + FOOT_T + 2, zg + FOOT_T + FOOT_SOCK + 3, zg + FOOT_T + 13.0, side_y=1)
    return single(s, "foot"), hw


# ------------------------------------------------------------------ 하중 추정
def load_estimate(D):
    """추정: 8.9 kg, 수직 1.5 m/s, 다리 4개. 붐(외팔보)과 다리의 굽힘이 스프링 — 측정 아님."""
    m = D["mass_vtol_kg"]
    v = 1.5
    g0 = 9.81
    E_kin = 0.5 * m * v * v * 1000.0                    # N·mm
    OD, ID = 25.0, 23.0
    Ib = math.pi / 64 * (OD ** 4 - ID ** 4)
    Zb = Ib / (OD / 2)
    arm_f = D["node_x_main"] - D["x_leg_front"]           # 앞 다리 ↔ 주 노드 클램프 (붐 외팔보 길이)
    arm_r = D["x_leg_rear"] - D["node_x_rear"]           # 뒤 다리 ↔ 뒤 노드 클램프
    k_f = 3 * E_CF * Ib / arm_f ** 3
    k_r = 3 * E_CF * Ib / arm_r ** 3
    out = {"assume": {"mass_kg": m, "v_sink_m_s": v, "E_carbon_MPa": E_CF, "legs": 4,
                      "spring": "붐 외팔보 (노드 클램프 고정) 굽힘만, 다리·PLA·발 눌림은 더 부드럽게 함 → 아래 값은 위쪽(보수) 추정"},
           "E_kin_J": round(E_kin / 1000, 2), "boom_I_mm4": round(Ib, 0), "boom_Z_mm3": round(Zb, 1),
           "arm_front_mm": round(arm_f, 1), "arm_rear_mm": round(arm_r, 1),
           "k_front_N_mm": round(k_f, 2), "k_rear_N_mm": round(k_r, 2)}
    cases = {}
    for name, ks in (("4legs", 2 * k_f + 2 * k_r), ("2legs_same_end", 2 * max(k_f, k_r))):
        # 0.5 k δ² − m g δ = E_kin
        a, b, c = 0.5 * ks, -m * g0, -E_kin
        dlt = (-b + math.sqrt(b * b - 4 * a * c)) / (2 * a)
        F = ks * dlt
        Fleg = F / (4 if name == "4legs" else 2)
        cases[name] = {"defl_mm": round(dlt, 1), "F_total_N": round(F, 0), "n_g": round(F / (m * g0), 1),
                       "F_leg_N": round(Fleg, 0),
                       "boom_root_M_Nm": round(Fleg * max(arm_f, arm_r) / 1000, 1),
                       "boom_sigma_MPa": round(Fleg * max(arm_f, arm_r) / Zb, 0)}
    Fp = D["FfootU"]
    cases["project_4g_x1.5"] = {"F_leg_N": round(Fp, 0), "n_g": 4 * 1.5, "note": "computeDesign struct.FfootU (현재 착륙장치 설계 하중 = 4 g × 1.5 / 발 4개)",
                                "boom_root_M_Nm": round(Fp * max(arm_f, arm_r) / 1000, 1), "boom_sigma_MPa": round(Fp * max(arm_f, arm_r) / Zb, 0),
                                "defl_mm": round(Fp / min(k_f, k_r), 1)}
    out["cases"] = cases
    F = cases["2legs_same_end"]["F_leg_N"]
    # 다리 튜브
    Il = math.pi / 64 * (LEG_OD ** 4 - LEG_ID ** 4)
    Zl = Il / (LEG_OD / 2)
    L = D["z_elbow_bottom"] - D["z_ground"]              # 소켓 입구 ↔ 땅 (외팔보 길이)
    Pcr = math.pi ** 2 * E_CF * Il / (2 * L) ** 2        # 한 끝 고정 · 한 끝 자유 (K = 2, 보수)
    mu = 0.5
    M_leg = mu * F * L
    out["leg"] = {"tube": f"Ø{LEG_OD:g}/{LEG_ID:g}", "I_mm4": round(Il, 0), "Z_mm3": round(Zl, 1), "L_cantilever_mm": round(L, 1),
                  "Euler_Pcr_N_K2": round(Pcr, 0), "buckling_margin": round(Pcr / F, 1),
                  "side_mu": mu, "M_side_Nm": round(M_leg / 1000, 1), "sigma_side_MPa": round(M_leg / Zl, 0),
                  "tip_side_defl_mm": round(mu * F * L ** 3 / (3 * E_CF * Il), 1),
                  "torque_on_boom_Nm": round(mu * F * (D["boom_z"] - D["z_ground"]) / 1000, 1)}
    for od, idd in ((12.0, 10.0), (14.0, 12.0), (16.0, 14.0), (12.0, 0.0)):
        I2 = math.pi / 64 * (od ** 4 - idd ** 4)
        out.setdefault("leg_alternatives", {})[f"Ø{od:g}/{idd:g}" if idd else f"Ø{od:g} rod"] = {
            "sigma_side_MPa": round(M_leg / (I2 / (od / 2)), 0), "Pcr_N": round(math.pi ** 2 * E_CF * I2 / (2 * L) ** 2, 0),
            "g_per_m": round(math.pi / 4 * (od ** 2 - idd ** 2) * RHO_CF, 1)}
    # 다리 x 위치에 따른 붐 응력 (프로젝트 기준 하중 FfootU, 허용 150 MPa = computeDesign boom allow)
    sweep = []
    for xl in (D["x_leg_front"], -11.5 - 12.0, 100.0, 250.0):
        arm = D["node_x_main"] - xl
        sweep.append({"leg": "front", "x": round(xl, 1), "arm": round(arm, 1), "sigma_proj_MPa": round(Fp * arm / Zb, 0),
                      "sigma_4legs_energy_MPa": round(cases["4legs"]["F_leg_N"] * arm / Zb, 0)})
    for xl in (D["x_leg_rear"], 1018.5 + 12.0, 900.0, 750.0):
        arm = xl - D["node_x_rear"]
        sweep.append({"leg": "rear", "x": round(xl, 1), "arm": round(arm, 1), "sigma_proj_MPa": round(Fp * arm / Zb, 0),
                      "sigma_4legs_energy_MPa": round(cases["4legs"]["F_leg_N"] * arm / Zb, 0)})
    out["boom_sigma_vs_leg_x"] = sweep
    out["boom_allow_MPa"] = 150
    h = D["boom_z"] - D["z_ground"]
    out["torsion"] = {"h_axis_to_ground_mm": round(h, 1),
                      "T_proj_mu03_Nm": round(0.3 * Fp * h / 1000, 1), "T_energy_mu05_Nm": round(0.5 * F * h / 1000, 1),
                      "pin_PLA_d3.2_cap_Nm_est": round(30 * math.pi / 4 * 3.2 ** 2 * 12.5 / 1000, 1),
                      "screw_M3_bearing_CF_cap_Nm_est": round(3.0 * 1.0 * 300 * 12.5 / 1000, 1),
                      "note": "옆 마찰 × (붐 축 ↔ 땅) = 붐 비틀림. PLA 핀 Ø3.2 전단 30 MPa, 카본 벽 1 mm 지압 300 MPa (추정)"}
    # 주 노드 클램프 짝힘 (노드 주 ↔ 뒤 클램프 간격)
    pitch = D["node_x_rear"] - D["node_x_main"]
    out["node_couple_N"] = round(cases["4legs"]["F_leg_N"] * arm_f / pitch, 0)
    out["node_pitch_mm"] = pitch
    return out


# ------------------------------------------------------------------ 점검
def check_part(name, s):
    fb = cl.fits_bed(s)
    return {"name": name, "valid": bool(s.is_valid), "n_solids": len(s.solids()), "vol_cm3": round(s.volume / 1000, 2),
            "bbox": [round(v, 1) for v in (s.bounding_box().size.X, s.bounding_box().size.Y, s.bounding_box().size.Z)],
            "fits_240": fb["ok"], "print_dims": fb["dims"], "orientation": fb["orientation"], "rz": fb["rz"]}


def mass_est(s, orientation="Z", profile="gear"):
    P = cl.SLICER_PROFILES[profile]
    pr = cl.orient(s, orientation)
    a = cl.print_areas(pr)
    gm = cl.gyroid_mass(s.volume, a, walls=P["walls"], infill=P["infill"], top=P["top"], bottom=P["bottom"])
    return {"profile": profile, "g_gyroid": gm["g"], "g_solid100": round(s.volume * 1.24 / 1000, 1)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-img", action="store_true")
    a = ap.parse_args(argv)
    t0 = time.time()
    g = geom.load()
    D = dims(g)
    print(json.dumps({k: (round(v, 2) if isinstance(v, float) else v) for k, v in D.items()}, ensure_ascii=False))
    fe, hw_fe, fe_info = front_elbow(g, D)
    rl, rc, hw_rl, hw_rc, re_info = rear_elbow(g, D)
    ft_f, hw_ft = foot(D, D["x_leg_front"], D["boom_y"])
    ft_r, _ = foot(D, D["x_leg_rear"], D["boom_y"])
    parts_R = {"leg_elbow_front": fe, "leg_clamp_rear_low": rl, "leg_clamp_rear_cap": rc, "leg_foot_front": ft_f, "leg_foot_rear": ft_r}
    parts = {}
    for k, s in parts_R.items():
        parts[f"{k}_R"] = s
        parts[f"{k}_L"] = single(mirror(s, Plane.XZ), k + " L")
    yb, zc = D["boom_y"], D["boom_z"]
    refs = {}
    for sd, nm in ((1, "R"), (-1, "L")):
        tb = cl.ref_tube((D["boom_x_front"], sd * yb, zc), (D["boom_x_rear"], sd * yb, zc), D["boom_OD"], D["boom_ID"])
        holes = [Solid.make_cylinder(1.75, 3.0, Plane(origin=(hx, sd * yb, zc - D["boom_OD"] / 2 - 1.0)))
                 for hx in (D["nose_hole_x"], re_info["pin_x"])]   # 기존 앞끝 구멍 + 새 뒤 다리 핀 구멍 (Ø3.5)
        refs[f"ref_boom_{nm}"] = single(tb.cut(*holes), "boom ref")
        for xl, fr in ((D["x_leg_front"], "front"), (D["x_leg_rear"], "rear")):
            refs[f"ref_leg_{fr}_{nm}"] = cl.ref_tube((xl, sd * yb, D["z_rod_bottom"]), (xl, sd * yb, D["z_bore_top"]), LEG_OD, LEG_ID)
    # 점검
    checks = {k: check_part(k, s) for k, s in parts.items()}
    inter = {}
    for k, s in parts.items():
        side = k[-1]
        inter[f"{k} ∩ boom"] = round(cl.common_volume(s, refs[f"ref_boom_{side}"]), 2)
        for fr in ("front", "rear"):
            inter[f"{k} ∩ leg_{fr}"] = round(cl.common_volume(s, refs[f"ref_leg_{fr}_{side}"]), 2)
    inter = {k: v for k, v in inter.items() if v > 0.01}
    # 구입 마운트 참조와 간섭
    try:
        import parts_nodes as PN
        mf = PN.bought_mount(g, float(g.lift.xf), 1)
        mr = PN.bought_mount(g, float(g.lift.xr), 1)
        inter_mount = {"front_elbow ∩ mount_front": round(cl.common_volume(fe, mf), 2),
                       "rear_low ∩ mount_rear": round(cl.common_volume(rl, mr), 2), "rear_cap ∩ mount_rear": round(cl.common_volume(rc, mr), 2)}
    except Exception as ex:  # noqa: BLE001
        mf = mr = None
        inter_mount = {"error": str(ex)}
    mass = {k: mass_est(s) for k, s in parts.items()}
    L_rod = D["rod_L"]
    rod_g = math.pi / 4 * (LEG_OD ** 2 - LEG_ID ** 2) * L_rod * RHO_CF / 1000
    printed_g = sum(v["g_gyroid"] for v in mass.values())
    printed_solid = sum(v["g_solid100"] for v in mass.values())
    m_old_gear = 0.0
    m_nose = 0.0
    try:
        man = json.load(open(CAD / "out" / "manifest.json", encoding="utf-8"))["parts"]
        m_old_gear = sum(cl.entry_mass_g(e) for n, e in man.items() if n.startswith("gear_"))
        m_nose = sum(cl.entry_mass_g(e) for n, e in man.items() if n.startswith("node_boom_nose"))
    except Exception:  # noqa: BLE001
        pass
    hw_all = []
    for nm, h in (("leg_elbow_front_R", hw_fe), ("leg_clamp_rear_low_R", hw_rl), ("leg_clamp_rear_cap_R", hw_rc), ("leg_foot_R", hw_ft)):
        for it in h.items:
            hw_all.append({"part": nm, **it})
    scr = {}
    for it in hw_all:
        if it["kind"] == "screw":
            n = (2 if "foot" not in it["part"] else 4)   # 오른쪽 기록 → 양쪽 (발은 앞·뒤 × 양쪽)
            scr[f"M3x{it['screw_len']}"] = scr.get(f"M3x{it['screw_len']}", 0) + n
    n_ins = sum((2 if "foot" not in it["part"] else 4) for it in hw_all if it["kind"] == "insert")
    hw_g = (scr.get("M3x12", 0) * 0.9 + scr.get("M3x20", 0) * 1.3 + n_ins * 0.4)   # 추정 g (강 소켓헤드, 황동 인서트)
    old_hw_g = 8 * 1.3 + 8 * 0.4   # 현재 착륙장치 M3×20 × 8 + 인서트 8 (추정)
    loads = load_estimate(D)
    rep = {"generated": time.strftime("%Y-%m-%d %H:%M:%S"), "inputs": dict(g.inputs),
           "geom_json": "geom_2050.json", "dims": D, "front_elbow": fe_info, "rear_elbow": re_info,
           "leg": {"tube": f"carbon roll-wrapped Ø{LEG_OD:g}/{LEG_ID:g}", "L_mm": round(L_rod, 1), "n": 4, "g_each_est": round(rod_g, 1),
                   "socket_depth": SOCK, "foot_socket": FOOT_SOCK},
           "checks": checks, "interference_mm3": inter, "interference_mount_mm3": inter_mount,
           "mass": mass, "mass_sum": {"printed_gyroid_g": round(printed_g, 1), "printed_solid100_g": round(printed_solid, 1),
                                      "rods_g": round(4 * rod_g, 1), "hardware_g_est": round(hw_g, 1),
                                      "added_total_g": round(printed_g + 4 * rod_g + hw_g, 1),
                                      "removed_gear_printed_g": round(m_old_gear, 1), "removed_gear_hw_g_est": old_hw_g,
                                      "removed_nose_plugs_g": round(m_nose, 1),
                                      "net_change_g": round(printed_g + 4 * rod_g + hw_g - m_old_gear - old_hw_g - m_nose, 1)},
           "screws_total": scr, "inserts_total": n_ins, "hardware_R": hw_all, "loads": loads,
           "elapsed_s": round(time.time() - t0, 1)}
    (HERE / "boom_legs_report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    # STEP
    items = []
    for k, s in parts.items():
        s.label = k
        items.append(s)
    for k, s in refs.items():
        s.label = k
        items.append(s)
    if mf is not None:
        for sd, nm in ((1, "R"), (-1, "L")):
            for xx, fr in ((float(g.lift.xf), "front"), (float(g.lift.xr), "rear")):
                q = PN.bought_mount(g, xx, sd)
                q.label = f"ref_lift_mount_{fr}_{nm}"
                items.append(q)
    export_step(Compound(children=items), str(HERE / "boom_legs_concept.step"))
    print(json.dumps({"checks": {k: (v["valid"], v["n_solids"], v["fits_240"], v["print_dims"]) for k, v in checks.items()},
                      "inter": inter, "inter_mount": inter_mount, "mass_sum": rep["mass_sum"], "screws": scr, "inserts": n_ins,
                      "loads": loads, "front": fe_info, "rear": re_info}, ensure_ascii=False, indent=1))
    if not a.no_img:
        import render_legs
        render_legs.render_all(parts, refs, D, mounts=[m for m in (mf, mr) if m is not None])
    print(f"done {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
