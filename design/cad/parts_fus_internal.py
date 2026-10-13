"""parts_fus_internal.py — rev3 동체 내부: 배터리 받침(코 조각 일체) · 전자장비 판 (FC 판)
rev3.4 (2026-10-08, REQUIREMENTS "착륙장치: 붐 다리"): 동체 아래 PLA 아치를 없앰 → 착륙장치 인서트 보스 8 · 반 격벽 2 (x 370 / 600) 를 지움.
  배터리 바닥 z = max(K.bat.z1, 바닥 이음 혀 윗면 + 0.5). 옛 코드는 git 기록 (cad-rev3.3).

    python parts_fuselage.py          # 동체 모듈 전체 (이 파일은 parts_fuselage 가 부름)

배터리 (REQUIREMENTS rev3: Tattu G-Tech 6S 22000 30C 1개, 2460 g):
  * 치수: 제조사 206 × 91 × 61 mm, 2460 ± 20 g (https://genstattu.com/tattu-22-2v-30c-6s-22000mah-lipo-battery-with-xt90-s-plug-for-uav.html).
    computeDesign 프리셋은 215 × 95(K.bat.bw 88) × 65 [확인 필요 B10] → 받침은 둘 중 큰 값(길이 215, 폭 91)으로 잡음.
  * 위치: 중심 x = fus_common.battery_tray(g)["x_bat"] (computeDesign 이 비행 CG `xCGfly` 로 정한 값 — rev3.3 부터, 전에는 30 % MAC) ± cg_slide 밀어 맞춤.
  * 받침 = 코 1·코 2 외피와 한 몸으로 출력한 세로 리브 2 (y ±26) + 옆 가이드 2 (y ±(W/2 + 1)) — 따로 출력하는 트레이·나사 없음.
    배터리 바닥면 z = max(K.bat.z1, 바닥 이음 혀 윗면 + 0.5). 벨크로 끈 창 2 (리브·가이드 아래, 폭 30).
    (REV3 4-2 4번의 트레이 나사 x 134/392 는 배터리 이동 구간 안이라 인서트 보스(높이 ≥ 8)가 배터리 바닥을 뚫음 → 받침 일체형으로 바꿈, 보고서 참고)
피토 CAN 선 (CR-P1): FC 판 앞 옆 탭 L/R + 탭 아래 눌러 끼우는 U 클립 (타이 없음, 리뷰 D1) — 끝 리브 입구·옆벽 클립은 parts_fus_shell.pitot_entry.
전자장비 판 fus_fc_plate: fc_columns(g) 4 기둥 (x 447/525, y ±20), 기둥 아래 끝 인서트 ← 합친 조각 바닥 패드 (카운터보어, 아래 겉면에서
  M3×8 곧게). 판 윗면 z = 바닥 + FC_H. FC 는 30.5 패턴 구멍 Ø3.2 (나일론 스탠드오프, 구입품).
rev3.8 (2026-10-11, 동체 담당 — fus_common.BOND = True 일 때, CR-E1 · CR-B1):
  * ArduPilot FC 판 (fus_fc_plate) 과 합친 조각 바닥 패드·FC 나사 4 를 없앰 (comp.fc = legacy). 비행 제어 = 폰 (Samsung Galaxy S24) + STM32 보드
    (Matek H743-WING V3, STM32H743 — 조사 design/research/avionics/PHONE_STM32.md 2절) → 넓은 해치 밑 전자장비 칸 (avionics_mounts).
  * 전자장비 칸 = 코 2 외피와 한 몸으로 출력하는 받침 (나사·인서트 없음, 벨크로 끈 + 구입 폼 패드): 장비마다 바닥 선반 + 안쪽 턱 + 벽 쪽 받침 레일,
    앞끝 45° (출력 위 = +x 에서 서포트 없음), 끈 창 2 (선반). 폰은 앞·뒤 멈춤 (뒤 멈춤 45° 경사), 위로 뽑음. 치수 원천 computeDesign fus.comp.
  * 배터리 받침 리브·가이드: 접착 이음 받는 쪽 (슬리브·띠가 들어오는 곳) 은 분할면에서 BOND_L + 0.5 안을 비움 (rev3.7 리뷰 M2 를 접착 이음 3곳으로 넓힘).
  * 배선 통로 = 배터리 받침 밑 (리브 y ±26 사이, 높이 = 배터리 바닥 − 바닥 외피). 접착 전에 여분 당김줄 2 · 서보 연장선 1 (fus_common.avionics_bay).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cadlib as cl  # noqa: E402
import fus_common as fc  # noqa: E402
import parts_fus_shell as SH  # noqa: E402
from build123d import Face, Solid, Vector, Wire  # noqa: E402

BAT_REAL = (206.0, 91.0, 61.0)   # 제조사 표기 (genstattu.com), 무게 2460 g
RIB_T = 1.2
RIB_Y = (26.0,)
GUIDE_H = 8.0                    # 옆 가이드 높이 (배터리 바닥 위)
STRAP_W = 30.0                   # 끈 창 길이 (x)
STRAP_H = 4.0                    # 끈 창 높이 (외피 안쪽 위)
FLOOR_PAD_D, FLOOR_PAD_T = 11.0, 5.2
FC_LEG_D = 8.4                   # 인서트 Ø4.2 + 벽 2.1 (C4 ≥ 8)
FC_H = 45.0                      # 판 아랫면 = 바닥 패드 윗면 + FC_H
FC_PLATE_T = 2.0
FC_PAT = 30.5
PT_TAB = (18.0, 8.0)             # 피토 CAN 선 고정 탭 (x 길이, 판 옆 y 돌출) — CR-P1
PT_TAB_CLIP = (9.0, 27.0, 33.0)  # 탭 아래 U 클립: 탭 앞끝에서 가운데 x, |y| 구간 (홈 축 y, 목 = 아래 −z, 리뷰 D1)


def bat_layout(g, oml):
    bt = fc.battery_tray(g)
    Lb = max(BAT_REAL[0], bt["bat_LWH"][0])
    Wb = max(BAT_REAL[1], bt["bat_LWH"][1])
    xa = bt["x_bat"] - bt["cg_slide"] - Lb / 2
    xb = bt["x_bat"] + bt["cg_slide"] + Lb / 2
    return bt, Lb, Wb, xa, xb


def add_internal(g, oml, shells, log=print):
    """동체 조각에 받침 리브 · FC 바닥 패드를 더하고, FC 판 Part 를 돌려줌 (rev3.4: 착륙장치 보스·반 격벽 없음)"""
    from build123d import Rot
    T = oml.T
    bt, Lb, Wb, xa, xb = bat_layout(g, oml)
    z_lap = max([SH.bottom_lap_top(oml, c) for c in sorted({b for _, b in [d["x"] for d in shells.values()]}) if xa - 5 < c < xb + 5] or [-1e9])
    z_cr = max(bt["z_floor"], z_lap + 0.5)
    strap_x = [bt["x_bat"] - Lb / 4, bt["x_bat"] + Lb / 4]
    cuts = [d["x"] for d in shells.values()]
    strap_nom = list(strap_x)
    for c in sorted({b for a, b in cuts}):           # 끈 창이 분할선 ± 20 에 걸리면 옮김
        strap_x = [x if abs(x - c) > 20 + STRAP_W / 2 else (c - 22 - STRAP_W / 2 if x < c else c + 22 + STRAP_W / 2) for x in strap_x]
    # rev3.3 리뷰 D4: 이 규칙은 불연속 (공칭 창이 분할선 앞/뒤 어느 쪽이냐에 따라 앞·뒤로 약 74 mm 튐) → 옮긴 값을 기록·로그
    strap_shift = [{"nominal": round(a0, 1), "used": round(a1, 1), "shift": round(a1 - a0, 1)} for a0, a1 in zip(strap_nom, strap_x) if abs(a1 - a0) > 0.05]
    for sh_ in strap_shift:
        log(f"끈 창 x {sh_['nominal']} → {sh_['used']} ({sh_['shift']:+.1f}, 분할선 ± {20 + STRAP_W / 2:g} 피함 — 규칙 불연속, 배터리가 옮겨지면 다시 확인)")
    yg = Wb / 2 + 1.0
    info = {"bat_LWH_used": [Lb, Wb], "bat_real": BAT_REAL, "x_bat": round(bt["x_bat"], 1), "slide": bt["cg_slide"],
            "x_range": [round(xa, 1), round(xb, 1)], "z_bottom": round(z_cr, 2), "strap_x": [round(v, 1) for v in strap_x], "strap_shift": strap_shift,
            "z_bottom_why": {"K.bat.z1": bt["z_floor"], "bottom_lap_top": round(z_lap, 2)},
            "gear_inserts": [], "gear_removed": "rev3.4 붐 다리 — 동체 착륙장치 보스·반 격벽 없음"}
    import iface_split as IF
    _all_cuts = IF.fus_cuts(g)
    ring_cuts = [q for q in _all_cuts if SH.joint_dir(_all_cuts, IF.centre_x(g)[0], q) == 0]
    bond = SH.bond_on()
    for name, d in shells.items():
        a, b = d["x"]
        hwl, add, tools = d["hw"], [], []
        # ---- 배터리 받침 (리브 + 가이드)
        # rev3.7 리뷰 M2: U 커플러 링 (σ = 0 분할면) 자리에서는 리브·가이드를 링 밖에서 멈춤 (링 바닥 띠와 겹침 0.19 mm 였음)
        ea = SH.LAP_LT + 0.5 if any(abs(a - q) < 1e-6 for q in ring_cuts) else 2.0
        eb = SH.LAP_LT + 0.5 if any(abs(b - q) < 1e-6 for q in ring_cuts) else 2.0
        if bond:      # rev3.8: 슬리브·띠가 들어오는 쪽은 BOND_L + 0.5 비움 (자기 슬리브 깃 쪽은 2.0 그대로)
            recv = {r["x"] for r in d.get("bond", []) if r["kind"] in ("band_receiver", "sleeve_receiver")}
            ea = fc.BOND_L + 0.5 if any(abs(a - q) < 1e-6 for q in recv) else 2.0
            eb = fc.BOND_L + 0.5 if any(abs(b - q) < 1e-6 for q in recv) else 2.0
        x0, x1 = max(a + ea, xa), min(b - eb, xb)
        if x1 - x0 > 10:
            for yy in RIB_Y:
                for s in (1, -1):
                    add.append(SH.box(x0, x1, s * yy - RIB_T / 2, s * yy + RIB_T / 2, -150, z_cr))
            for s in (1, -1):
                add.append(SH.box(x0, x1, s * yg, s * (yg + RIB_T), -150, z_cr + GUIDE_H))
            for xs in strap_x:
                if x0 + 5 < xs < x1 - 5:
                    for yy in (*RIB_Y, yg + RIB_T / 2):
                        for s in (1, -1):
                            zi = oml.surf_bot(xs, s * yy, T)
                            tools.append(SH.box(xs - STRAP_W / 2, xs + STRAP_W / 2, s * yy - 2, s * yy + 2, zi + 0.3, zi + 0.3 + STRAP_H))
            d["notes"].append(f"배터리 받침 x {x0:.0f}–{x1:.0f}: 리브 y ±{RIB_Y[0]:g} (윗면 z {z_cr:.1f}), 옆 가이드 y ±{yg:.1f} "
                              f"(높이 +{GUIDE_H:g}), 끈 창 x {', '.join(f'{v:.0f}' for v in strap_x if x0 < v < x1) or '-'}")
        # ---- FC 바닥 패드 (합친 조각) — rev3.8 (BOND) 은 FC 판 없음 (CR-E1)
        for (x, y) in ([] if bond else fc.fc_columns(g)):
            if a + 8 < x < b - 8:
                zb = oml.surf_bot(x, y)
                add.append(fc.cyl((x, y, zb - 2.0), (0, 0, 1), FLOOR_PAD_T + 2.0, FLOOR_PAD_D))
                tools.append(cl.clearance_hole((x, y, zb), (0, 0, 1), length=FLOOR_PAD_T, counterbore=True, log=hwl,
                                               id=f"fus-fc-{x:.0f}{'R' if y > 0 else 'L'}", screw_len=8, head_surface="lower",
                                               label="M3×8 FC 판 기둥 (아래 겉면에서 곧게, 머리 Ø6×3.2 묻힘)"))
        if add:
            d.setdefault("add", []).append(SH.clip_o(oml, add))
        if tools:
            d.setdefault("tools", []).extend(tools)
        if add or tools:
            log(f"{name}: 내부 (받침·패드)")
    if bond:      # rev3.8 CR-E1: FC 판 대신 해치 밑 전자장비 칸
        info["avionics"] = avionics_mounts(g, oml, shells, log=log)
        info["fc_plate"] = "rev3.8 없음 (CR-E1: 폰 + STM32 보드, 해치 밑 전자장비 칸)"
        return None, info
    # ---- FC 판
    cols = fc.fc_columns(g)
    hw_p = cl.HwLog()
    zpad = max(oml.surf_bot(x, y) + FLOOR_PAD_T for x, y in cols)
    zp0 = zpad + FC_H
    xs = [x for x, _ in cols]
    xm = (min(xs) + max(xs)) / 2
    plate = SH.box(min(xs) - 6, max(xs) + 6, -26, 26, zp0, zp0 + FC_PLATE_T)
    legs, tools, ins = [], [], []
    tabs = []
    if SH.PITOT_ENTRY:          # 피토 CAN 선 탭 L/R (CR-P1) + 탭 아래 눌러 끼우는 U 클립 (타이 없음, 리뷰 D1)
        tx0 = min(xs) - 6
        cx = tx0 + PT_TAB_CLIP[0]
        sl, cd, sinfo = SH.snap_slot_2d(a_closed=0.2)            # a = 판 아랫면에서 아래로 (−z), b = x
        hb = sinfo["half_diag"] + 1.4
        for s in (1, -1):
            legs.append(SH.box(tx0, tx0 + PT_TAB[0], s * 25.0, s * (26.0 + PT_TAB[1]), zp0, zp0 + FC_PLATE_T))
            ya, yb = s * PT_TAB_CLIP[1], s * PT_TAB_CLIP[2]
            legs.append(SH.box(cx - hb, cx + hb, min(ya, yb), max(ya, yb), zp0 - cd, zp0 + 0.2))   # 클립 몸통 (출력: 판이 베드, 클립이 위로)
            y0 = min(ya, yb) - 1.0
            tools.append(Solid.extrude(Face(Wire.make_polygon([Vector(cx + pb, y0, zp0 - pa) for pb, pa in sl], close=True)),
                                       Vector(0, abs(yb - ya) + 2.0, 0)))
            tabs.append({"x": [tx0, tx0 + PT_TAB[0]], "y": sorted([s * 26.0, s * (26.0 + PT_TAB[1])]),
                         "clip": {"x": [round(cx - hb, 2), round(cx + hb, 2)], "y": sorted([ya, yb]), "z": [round(zp0 - cd, 2), round(zp0, 2)],
                                  "seat_center_z": round(zp0 - sinfo["seat_center_a"], 2)}, "cable_x": cx})
    for (x, y) in cols:
        z0 = oml.surf_bot(x, y) + FLOOR_PAD_T
        legs.append(fc.cyl((x, y, z0), (0, 0, 1), zp0 - z0 + 0.5, FC_LEG_D))
        tools.append(cl.insert_hole((x, y, z0), (0, 0, 1), log=hw_p, label="M3 인서트 FC 판 기둥 아래 끝 (막힌 구멍)"))
        hw_p.items[-1]["id"] = f"fus-fc-{x:.0f}{'R' if y > 0 else 'L'}-ins"
        ins.append(((x, y, z0), (0, 0, 1)))
    for dx in (-FC_PAT / 2, FC_PAT / 2):
        for dy in (-FC_PAT / 2, FC_PAT / 2):
            tools.append(fc.cyl((xm + dx, dy, zp0 - 1), (0, 0, 1), FC_PLATE_T + 2, 3.2))
    tools.append(SH.box(xm - 12, xm + 12, -8, 8, zp0 - 1, zp0 + FC_PLATE_T + 1))          # 배선 창
    for xx in (min(xs) + 14, max(xs) - 14):                                                # 경량 창 (기둥·FC 구멍 피함)
        for yy in (-17.0, 17.0):
            tools.append(SH.box(xx - 6, xx + 6, yy - 5, yy + 5, zp0 - 1, zp0 + FC_PLATE_T + 1))
    P = fc.cut(fc.fuse(plate, *legs), fc.fuse(None, *tools))
    rule = cl.LIGHT_RULES["block"]
    leg_v = 4 * math.pi * ((FC_LEG_D / 2) ** 2 - (cl.INSERT_D / 2) ** 2) * 8.0
    fcp = fc.Part("fus_fc_plate", P, "PLA", "light", Rot(180, 0, 0), hw_p, inserts=ins, fill=rule["infill"],
                  meta={"x_range": [min(xs) - 6, max(xs) + 6], "print": "판을 베드에 (뒤집어), 기둥이 위로 — 서포트 없음",
                        "notes": [f"전자장비 판 {max(xs) - min(xs) + 12:.0f} × 52 × {FC_PLATE_T:g}, 윗면 z {zp0 + FC_PLATE_T:.1f}, 기둥 Ø{FC_LEG_D:g} 4 "
                                  f"(fc_columns x {min(xs):g}/{max(xs):g}, y ±20), 기둥 아래 인서트 4 ← 바닥 M3×8",
                                  "FC 30.5 패턴 Ø3.2 (나일론 스탠드오프 구입품), 가운데 배선 창 24 × 16",
                                  "합친 조각 앞 열린 끝(코 2 를 잇기 전)으로 넣음",
                                  *([f"피토 CAN 선 탭 L/R {PT_TAB[0]:g} × {PT_TAB[1]:g} (판 앞 옆) + 탭 아래 눌러 끼우는 U 클립 (케이블 x {tabs[0]['cable_x']:g}, "
                                     f"자리 {SH.PT_SEAT_D:g} · 목 {SH.PT_NECK:g}, 목 = 아래) — 옆벽 클립에서 내려온 선을 끼우고 판 앞끝을 돌아 "
                                     "FC CAN1 (L) / CAN2 (R) 로 (CR-P1, 타이 없음)"] if tabs else []),
                                  f"출력: light (벽 {rule['wall']:g} + 채움 {rule['infill'] * 100:g} %), 기둥 아래 끝 8 mm 채움 100 % (modifier)"],
                        "light": {"wall": rule["wall"], "infill": rule["infill"], "rule": "LIGHT_RULES block"},
                        "modifier_100": {"legs_mm3": round(leg_v, 1), "note": "기둥 아래 끝 8 mm 채움 100 % — out/stl/fus_fc_plate__mod100.stl, manifest 무게에 포함 (rev3.3 리뷰 D1)"}})
    # rev3.3 리뷰 D1: modifier 100 % 솔리드 (기체 좌표, 기둥 아래 끝 8 mm 원통) → export_part(modifiers=)
    fcp.modifiers = [fc.cyl((x, y, oml.surf_bot(x, y) + FLOOR_PAD_T), (0, 0, 1), 8.0, FC_LEG_D) for (x, y) in cols]
    info["fc_plate_top_z"] = round(zp0 + FC_PLATE_T, 1)
    if tabs:
        info["pitot_cable_tabs"] = tabs
    return fcp, info


# ====================================================================== rev3.8 전자장비 칸 (CR-E1, 넓은 해치 밑 — 동체 담당 2026-10-11)
# 장비 상자 = computeDesign fus.comp (fus_common.avionics_bay 가 개구부 안 · 수신기 z ≤ 이음선 − 3 · 걸쇠 보스와 안 겹침을 확인).
# 받침은 코 2 외피와 한 몸 (출력 위 = +x): 바닥 선반 (두께 AV_SHELF_T) + 안쪽 턱 (AV_LIP) + 벽 쪽 받침 레일 (AV_RAIL_T, 장비 바깥면 + 패드에서 멈춤).
# 앞끝은 벽에서 45° 로 자라게 깎음 (출력 서포트 없음). 장비는 벨크로 + 끈 (선반 끈 창) 으로 잡고, 위 (해치 쪽) 로 뽑음.
AV_SHELF_T = 1.6
AV_LIP = (1.2, 7.6)             # 안쪽 턱 두께, 선반 위 높이
AV_RAIL_T = 1.6
AV_STRAP = (20.0, 2.5)          # 끈 창 (x 길이, y 폭)
AV_STOP_T, AV_STOP_H = 2.0, 30.0   # 폰 앞·뒤 멈춤 판 두께 (x), 장비 아래에서 높이
AV_DEV = {   # 장비별: 벽 쪽 패드 (장비 바깥면 ↔ 레일, 구입 폼/벨크로), 레일 z (장비 아래에서 띄운 값), 선반 구간 (장비 앞·뒤끝 기준), 멈춤
    "phone": {"pad": 0.0, "rails_dz": (20.0, 60.0), "segs": ((0.0, 36.0), (-36.0, 0.0)), "stops": True,
              "why": "폰 상자 y 12 = 폰 7.6 + 패드 2 + 여유 2.4 (computeDesign) — 패드는 상자 안"},
    "mcu": {"pad": 2.0, "rails_dz": (8.0, 28.0), "segs": None, "stops": False,
            "why": "진동 격리 폼 패드 2 (Holybro 폼 · Moongel 류, 구입품) 를 레일과 보드 사이에"},
    "rx": {"pad": 1.5, "rails_dz": (3.0, 15.0), "segs": None, "stops": False, "shelf": False,
           "why": "레일 2 + 벨크로 (선반·턱 없음 — 바로 밑 ESC 를 위로 뽑을 길, 2026-10-11 열기 점검: 선반이면 ESC 들기 380 mm³ 간섭)"},
    "esc": {"pad": 0.5, "rails_dz": (8.0, 27.0), "segs": None, "stops": False,
            "why": "벨크로 0.5 (바닥 모서리 원호라 벽이 가까움)"},
}


def _wedge(x0, Yw, s, z0=-300.0, z1=300.0):
    """앞끝 45° 깎기 도구: {x ≥ x0 − 1, 0 ≤ s·y ≤ Yw − (x − x0)} — 벽 (|y| = Yw) 에서 안쪽으로 45° 로 자람 (출력 위 = +x)"""
    pts = [(x0 - 1.0, s * (Yw + 1.0)), (x0 + Yw + 1.0, 0.0), (x0 - 1.0, 0.0)]
    return Solid.extrude(Face(Wire.make_polygon([Vector(px, py, z0) for px, py in pts], close=True)), Vector(0, 0, z1 - z0))


def _segs(cfg, x1, x2):
    if not cfg["segs"]:
        return [(x1 - 1.0, x2 + 1.0)]
    out = []
    for a_, b_ in cfg["segs"]:
        if a_ >= 0:
            out.append((x1 + a_ - 1.0, x1 + b_))
        else:
            out.append((x2 + a_, x2 + b_ + 1.0))
    return out


def avionics_mounts(g, oml, shells, log=print):
    """폰 홀스터 (오른쪽 벽) · STM32 보드 · 수신기 · 푸셔 ESC 받침 (왼쪽 벽) → 코 2 조각 'add' / 'tools'. 반환 = 기록 (x·y·z·무게 추정)"""
    T = oml.T
    bay = fc.avionics_bay(g)
    out = {"board": bay["mcu"].get("name"), "phone": bay["phone"].get("name"), "devices": {},
           "spare": {"pull_cords": bay["spare_pull_cords"], "servo_ext": bay["spare_servo_ext"]}}
    W = 200.0
    lt, lh = AV_LIP
    for k, bx in bay["boxes"].items():
        cfg = AV_DEV[k]
        (x1, x2), (ya, yb), (z1, z2) = bx["x"], bx["y"], bx["z"]
        s = 1 if ya + yb > 0 else -1
        yi, yo = min(abs(ya), abs(yb)), max(abs(ya), abs(yb))
        Yw = max(oml.surf_side(0.5 * (x1 + x2), z, s, T) for z in (z1 - AV_SHELF_T, z1, 0.5 * (z1 + z2), z2))
        piece = next((n for n, d in shells.items() if d["x"][0] + 1 < x1 and x2 < d["x"][1] - 1), None)
        assert piece is not None, f"{k} 가 한 조각 안에 없음"
        d = shells[piece]
        segs = _segs(cfg, x1, x2)
        feats, tools, vol_est = [], [], 0.0
        rails_z = [min(z1 + dz, z2 - 3.0) for dz in cfg["rails_dz"]]
        shelf = cfg.get("shelf", True)
        for (sa, sb) in segs:
            f = [SH.box(sa, sb, s * (yi - lt), s * W, z1 - AV_SHELF_T, z1),                       # 선반
                 SH.box(sa, sb, s * (yi - lt), s * yi, z1 - AV_SHELF_T, z1 + lh)] if shelf else []   # 안쪽 턱
            f += [SH.box(sa, sb, s * (yo + cfg["pad"]), s * W, zr - AV_RAIL_T / 2, zr + AV_RAIL_T / 2) for zr in rails_z]   # 받침 레일
            feats.append(fc.cut(fc.fuse(None, *f), _wedge(sa, Yw, s)))
            # 끈 창: 선반이 벽 ~ 안쪽 턱까지 다 찬 구간 (앞끝 45° 뒤) 가운데, 양 끝 3 mm 남김 (끝까지 뚫으면 선반 가운데 띠가 떨어진 섬이 됨 — 2026-10-11)
            fa, fb = sa + (Yw - yi + lt) + 3.0, sb - 3.0
            Ls = min(AV_STRAP[0], fb - fa)
            xm = 0.5 * (fa + fb)
            for ys0 in ((yi + 0.5, yo - 0.5 - AV_STRAP[1]) if (shelf and Ls >= 8.0) else ()):                       # 끈 창 (선반, 장비 안쪽 · 바깥쪽)
                tools.append(SH.box(xm - Ls / 2, xm + Ls / 2, s * ys0, s * (ys0 + AV_STRAP[1]), z1 - AV_SHELF_T - 1, z1 + 0.5))
            vol_est += (sb - sa) * ((AV_SHELF_T * (Yw - yi + lt) + lt * lh if shelf else 0.0) + AV_RAIL_T * len(rails_z) * max(0.0, Yw - yo - cfg["pad"]))
        stops = []
        if cfg["stops"]:
            # 폰 앞·뒤 멈춤 = 벽에서 장비 안쪽 모서리까지 비스듬한 판 (두께 AV_STOP_T, z 선반 ~ 장비 아래 + AV_STOP_H — USB-C 직각 플러그는 그 위).
            # 뒤: 45° (출력 위 = +x 에서 서포트 없음). 앞: 벽 쪽 끝이 x 207 접착 띠 자리 (분할선 + BOND_L + 2) 뒤라야 해서 벽 끝 x 를 그 값으로 —
            #     기울기 = atan(Δx / Δy) (b 2050 에서 약 33°, 아랫면 오버행 약 57° — 서포트 없이 시험, 안 되면 그 판만 나무 서포트) [추정]
            zt_ = z1 + AV_STOP_H
            e = Yw - yi + lt
            xw_front = max(x1 - e, max([q for q in SH.IF.fus_cuts(g) if q < x1] or [-1e9]) + fc.BOND_L + 2.0)
            ys_in, ys_w = s * (yi - lt), s * (Yw + 2.0)
            Ts = AV_STOP_T
            xr_w = x2 + e + 2.0
            for pts in ([(x1, ys_in), (xw_front, ys_w), (xw_front - Ts, ys_w), (x1 - Ts, ys_in)],
                        [(x2, ys_in), (xr_w, ys_w), (xr_w + Ts, ys_w), (x2 + Ts, ys_in)]):
                stops.append(Solid.extrude(Face(Wire.make_polygon([Vector(px, py, z1 - AV_SHELF_T) for px, py in pts], close=True)),
                                           Vector(0, 0, zt_ - z1 + AV_SHELF_T)))
            vol_est += 2 * AV_STOP_T * (e + 2.0) * (zt_ - z1 + AV_SHELF_T)
            out.setdefault("phone_stops", {"front_wall_x": round(xw_front, 1), "front_deg_from_y": round(math.degrees(math.atan2(x1 - xw_front, e)), 1),
                                           "rear_deg_from_y": 45.0, "z_top": zt_})
        d.setdefault("add", []).append(SH.clip_o(oml, feats + stops))
        d.setdefault("tools", []).extend(tools)
        d["notes"].append(f"rev3.8 전자장비 받침 {k} ({bx['name']}): x {x1:g}–{x2:g}, {'오른쪽' if s > 0 else '왼쪽'} 벽 |y| {yi:g}–{yo:g}, z {z1:g}–{z2:g} — "
                          f"선반 {AV_SHELF_T:g} + 안쪽 턱 {lt:g}×{lh:g} + 레일 z {', '.join(f'{v:g}' for v in rails_z)} (패드 {cfg['pad']:g}), "
                          f"끈 창 {2 * len(segs)}, 앞끝 45°{', 앞·뒤 멈춤' if cfg['stops'] else ''} — 나사 없음")
        out["devices"][k] = {"name": bx["name"], "piece": piece, "x": [x1, x2], "y": [ya, yb], "z": [z1, z2], "wall_y": round(Yw, 2),
                             "segments": [[round(a_, 1), round(b_, 1)] for a_, b_ in segs], "rails_z": rails_z, "pad": cfg["pad"], "why": cfg["why"],
                             "stops": bool(cfg["stops"]), "shelf": shelf, "strap_slots": 2 * len(segs) if shelf else 0, "est_cm3": round(vol_est / 1000, 2),
                             "est_g": round(vol_est / 1000 * 1.24, 1)}
        log(f"{piece}: 전자장비 받침 {k}")
    out["est_g_total"] = round(sum(v["est_g"] for v in out["devices"].values()), 1)
    out["wire_path"] = ("배터리 받침 밑 (리브 y ±26 사이, 바닥 외피 ~ 배터리 바닥) — 해치 밑 장비 ↔ 날개 뿌리 · 꼬리 · 방화벽. "
                        "푸셔 3상선은 꼬아서 이 통로로 (배터리선은 짧게, 조사 5-4). 접착 전에 여분 당김줄 2 · 서보 연장선 1")
    return out
