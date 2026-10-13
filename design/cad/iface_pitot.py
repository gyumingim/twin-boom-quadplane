"""iface_pitot.py — 양쪽 날개 대기속도계(피토) 2개: 센서 · 피토 위치 · 센서 칸 · 덮개 · 소켓 · 튜브 · 배선 통로 · FC 연결

소유: 통합 담당 (CLAUDE.md 4장). 날개 담당(parts_wing.py)·동체 담당(parts_fus_shell.py)·CAD 점검 도구 담당(tools/mass_cg.py)이 읽기만 한다.
상태: **인터페이스 제안 (2026-10-07)** — 리비전 도중 들어온 새 요구라 CHANGE_REQUESTS 'rev3.3 대기' 항목.
  parts_wing (WING_PITOT=1) · parts_fus_shell (FUS_PITOT=1) 에 **스위치로만** 들어가 있고 기본은 꺼짐 (out/ = 승인된 rev3.1/3.2).
  피토판 결과는 design/cad/out_pitot/. 값이 정해지지 않은 것은 [확인 필요].
  2026-10-07 통합: 날개 리뷰 수정 값 반영 (reviews/pitot_wing_build.md 7.4 — 관 끝 446 · 멈춤 턱 · 칸 안쪽 벽 698 · 지붕 = 윗면 − 2 · radial 바브 · 튜브 수평 R 10).
  **rev3.3 (2026-10-08, DECISIONS "전부 추천대로")**: 피토 **기본 설치** — PITOT_DEFAULT_ON = True, 연장관 150 mm 돌출 허용 (REQUIREMENTS 겉면 돌출 줄),
  날개 관문 1170 g (rev3.3b 날개 자이로이드 3 %, 이전 1375 @ 5 % — cadlib.MASS_BUDGET_G). 스위치 기본값은 enabled("WING_PITOT") / enabled("FUS_PITOT") 로 읽는다 (환경변수 "0" 이면 끔).
  날개 담당 parts_wing.PITOT_ON, 동체 담당 parts_fus_shell.PITOT_ENTRY 를 이 함수로 바꿔야 out/ 기본판에 피토가 들어감 (지금은 두 파일 모두 기본 "0").
근거: design/research/pitot/placement_ardupilot.md (출처 URL), geom_2050.json (computeDesign), iface_split / iface_wing_node / iface_wing_fus.

좌표: x 코 끝 기준 뒤로 +, y 오른쪽 +, z 위 + (mm). 오른쪽(s=+1) 기준, 왼쪽(s=−1)은 y 부호만 바꾼다.

조사안과 달라진 점 (통합 담당 판단, 이유는 summary()['changes_vs_research'])
  1. 배선 통로: 조사 B안(스파 아래 5.5 × 10 장공 → 서보칸 → 기존 Ø13)은 스파 구멍 바닥 z 76.35 ↔ 아랫면 z 69.1 사이 7.25 mm 에서
     5.5 장공을 빼면 벽이 위·아래 합쳐 1.75 mm 뿐이라 버림. → **스파 앞 전용 Ø10 통로 (x 440, z 84)** 를 칸에서 날개 뿌리 끝 리브까지
     날개폭 방향 직선으로 (A안 변형). 스파를 건너지 않고, 모든 조각 이음에서 같은 (x, z) 라 자동 정렬. 노드 클램프 창(x ≥ 451.45)보다 6.45 앞.
  2. 조각 경계: 실제 분할선은 637.3 / 831.2 (iface_split.wing_y) — 조사 문서의 585/805 는 옛 값. y 745 는 OR2 (637.3–831.2) 안, 이음까지 86.
  3. 피토 축 z 80 (조사 76): Ø10 소켓이 앞전 코(x ≥ 420)에서 아랫면 벽 ≥ 2 를 갖도록 4 mm 올림. 축은 동체 x 축과 평행 (0°) 그대로.
  4. 튜브 길이: 연장관을 쓰면 실리콘 튜브가 관 속을 지나 쪽당 약 180 mm (조사의 ≤ 80 은 연장관 없을 때). 한계 200 으로 둠.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cadlib as cl  # noqa: E402

# ------------------------------------------------------------------ rev3.3 기본 설치 스위치 (통합 담당 2026-10-08)
PITOT_DEFAULT_ON = True    # DECISIONS 2026-10-08: 피토 기본 설치 (rev3.2 까지는 꺼짐, out_pitot/ 에만)
PITOT_FLAGS = ("WING_PITOT", "FUS_PITOT")


def enabled(flag: str = "WING_PITOT") -> bool:
    """피토 스위치. 환경변수 flag 가 "1"/"0" 이면 그 값, 없으면 PITOT_DEFAULT_ON. parts_wing · parts_fus_shell 이 같은 함수를 써야
    날개 소켓·통로와 동체 끝 리브 구멍이 늘 함께 켜지고 꺼진다 (한쪽만 켜지면 통로가 막힘)."""
    import os
    assert flag in PITOT_FLAGS, flag
    v = os.environ.get(flag)
    return PITOT_DEFAULT_ON if v is None or v.strip() == "" else v.strip() == "1"

# ------------------------------------------------------------------ 센서 (DeviceMart 판매품)
SENSOR = {
    "model": "Matek ASPD-DLVR (DroneCAN + I2C 0x28, DLVR-L10D ±2500 Pa)",
    "shop": "DeviceMart 193,600원/개 https://www.devicemart.co.kr/goods/view?no=16082095",
    "maker": "http://www.mateksys.com/?portfolio=aspd-dlvr",
    "board_LWH": (23.0, 23.0, 12.5),   # 판 + 압력 센서 높이 (조사 22~23 × 22~23 × 12.5) [확인 필요: 구매 후 실측]
    "mass_g": 4.0,
    "ports": "바브 2개 (전압 / 정압). DLVR-L10D 는 판과 나란한 radial 바브 패키지(E1BS/E1BD)로 팔림 — Matek 판의 바브 방향·높이·커넥터 위치 [확인 필요: 구매 후 실측]. "
             "칸 지붕은 위로 선 바브도 x ≥ 441 이면 받음 (https://se.farnell.com/en-SE/amphenol-all-sensors/dlvr-l10d-e1bs-c-ni3f/pressure-sensor-diff-10inch-h2o/dp/3776079). 실리콘 튜브 동봉 40 cm",
    "connector": "JST-GH 4P (CAN) + JST-GH 4P (I2C) — CAN 쪽 사용",
    "mount": "덮개 안쪽 면에 양면 폼 테이프 (덮개와 함께 빠짐) — 칸 안에 나사 없음",
    "count": 2,
    "confirmed": False,
}
PITOT = {
    "head": "Matek 동봉 피토 (치수 비공개) 또는 Holybro PT60 단품 (노출 60, 전체 92, 15.8 g) https://www.devicemart.co.kr/goods/view?no=16114525",
    "head_exposed": 60.0,              # 피토 머리 노출 길이 [확인 필요: 구매 후 실측]
    "head_mass_g": 16.0,
    "ext_od": 10.0, "ext_id": 8.0,     # 연장 카본관 (실리콘 튜브 2가닥 Ø3.5 가 ID 8 속을 지남) [확인 필요: 피토 뒤쪽 외경 실측 후 확정]
    "ext_mass_g_per_m": 32.0,          # 카본관 10×8 약 32 g/m (추정)
    "protrusion_rule": "REQUIREMENTS 형상 '피토관 돌출 허용' — 연장 카본관 포함 여부 [확인 필요: 사용자]",
}

# ------------------------------------------------------------------ 피토 위치 (오른쪽, 왼쪽 = y 반대)
STATION_Y = 745.0          # 반폭 73 %, OR2 안 (조사 §1.3)
AXIS_Z = 80.0              # 피토·소켓 축 높이 (동체 x 축과 평행)
AXIS_DEG = 0.0             # 동체 기준선 대비, 제작 허용 ±2°
TIP_AHEAD = 150.0          # 피토 끝 = 앞전 − 150 (0.64c)
STATIC_AHEAD_MIN = 0.5     # 정압 구멍 ≥ 0.5c 앞 (NACA TN 2311 정리, 조사 §1.4)

# ------------------------------------------------------------------ 소켓 (앞전 → 칸)
SOCKET_X_END = 446.0       # 연장관 뒤끝 (칸 안) — 날개 리뷰 D1: 452 → 446 (튜브가 칸 안에서 R 10 으로 돌 자리)
STOP = {"x": (446.0, 448.0), "d": 8.4, "note": "멈춤 턱 Ø ext_id + 0.4 (리뷰 D6): 관(외경 10)은 걸리고 튜브 2가닥(관 속 ID 8)은 지남"}
SOCKET_RING = 3.0          # 소켓 둘레 modifier 100 % 두께
SOCKET_MIN_WALL_X = 425.0  # 이 x 부터 소켓 ↔ 겉면 벽 ≥ 2 (그 앞 x 415–425 는 앞전 코 — Ø10.2 구멍이 코 겉면으로 열리는 입구, 링 modifier 100 %)

# ------------------------------------------------------------------ 센서 칸 · 덮개 (오른쪽, 아랫면 해치)
BAY_X = (434.0, 461.0)     # 칸 안쪽 x (앞벽 ↔ 스파 구멍 앞 464.6 사이)
BAY_Y = (698.0, 752.0)     # 칸 안쪽 y: 커넥터·선 자리 698–712 (리뷰 D2) + 센서 구역 712–736 + 소켓 받침 구역 739–752
BAY_ROOF_Z = 92.0          # 칸 지붕 최저 z — 실제 지붕 = 윗면 − BAY_ROOF_WALL (x 따라 올라감, 리뷰 D1·D2)
BAY_ROOF_WALL = 2.0
PLUG_ZONE = {"y": (698.0, 712.0), "need": 13.5, "note": "JST-GH 4P 꽂힌 플러그 6 + 선 S굽힘 R 5 (추정) — 센서 판의 CAN 커넥터를 칸 안쪽(−y)으로 [확인 필요: 실측]"}
SENSOR_ZONE_Y = (712.0, 736.0)
CRADLE = {"x": (BAY_X[0], SOCKET_X_END), "y": (739.0, BAY_Y[1]),
          "note": "칸 안 x 434–446 에서 소켓 윗반원은 칸 지붕에서 내려온 받침(cradle, 날개 일체, modifier 100 %), "
                  "아랫반원은 덮개 안장(saddle, 덮개 일체) — 덮개 나사 2개가 연장관을 물어 고정 (지름 −0.2 → 0.2 조임). 접착 없음"}
COVER_T = 1.2              # parts_wing T_COVER 과 같은 값 (서보 덮개 방식)
COVER_LIP = 3.0            # 칸 둘레 받침 턱 (parts_wing COVER_LIP)
COVER_SCREW_IN = 6.2       # 칸 y 끝 → 덮개 나사. rev3.3 날개 리뷰 D1: 보스 자리 반경 (Ø9.6/2 + 0.2) + 칸 벽 1.2 = 6.2 (전 5.0, 날개 0d7c1b0 이 이미 6.2 로 빌드)
BAY_MOUTH_CHAMFER = 0.4    # rev3.3 날개 리뷰 D2: 칸 입구 챔퍼 (칸 앞벽까지 0.6 남김, parts_wing 과 같은 값)
COVER_EDGE = 6.0           # 나사 → 덮개 끝
COVER_SCREW_X = 455.0      # 덮개 나사 x (배선 통로 x 435–445 와 소켓을 피함)
DRAIN = {"d": 1.5, "pos_xy": (456.0, STATION_Y), "note": "덮개 가장 낮은 곳 (소켓 뒤끝 뒤) — 연장관·칸에 든 물이 빠짐"}

# ------------------------------------------------------------------ 실리콘 튜브
TUBE = {"od": 3.5, "id": 2.0, "len_max": 200.0, "bend_r_min": 10.0,
        "rule": "피토(z 80) → 연장관 속 → 관 뒤끝(x 446) → 멈춤 턱 → 수평면 R 10 90° (2가닥 위아래 겹침 z 78.25/81.75) → radial 바브 (z ≈ 80): "
                 "수평 또는 오르막만, U자 처짐·꺾임 없음. 전압 ↔ 전압 포트 라벨 (TUBE_ORDR=2 자동 판별이어도)",
        "material": "투명 실리콘 (물 고임 육안 점검, DeltaQuad 정비 문서 https://docs.deltaquad.com/tac/maintenance/pitot-tube)"}

# ------------------------------------------------------------------ 배선 통로 (칸 → 날개 뿌리 → 동체)
CONDUIT = {"d": 10.0, "x": 440.0, "z": 84.0, "chamfer": 0.8,
           "why_d": "JST-GH 4P 하우징 약 7 × 4.3 (대각 약 8.2, 추정) 이 지나가야 함 → Ø10. 케이블만은 약 Ø3",
           "joint_rule": "모든 조각 이음 면에서 같은 (x, z) · 같은 Ø, 양쪽 면 입구 0.8 × 45° 챔퍼 (당김줄로 끌어 넣을 때 걸림 방지)"}
CONDUIT_SKIN_MIN = 3.0     # 통로 ↔ 겉면 최소 (위·아래)
CONDUIT_GAP_MIN = 3.0      # 통로 ↔ 스파 구멍·슬리브·클램프 창·혀/패드 최소
GROMMET = {"type": "PLA 나팔 입구 (bell-mouth) R 2.0, 끝 리브 동체 쪽 — 고무 그로밋 없음 (전부 PLA)",
           "rib_hole_d": 10.0, "flare_r": 2.0, "cable_sleeve": "케이블 끝리브 통과 구간 수축튜브 1겹 (구입품)"}

# ------------------------------------------------------------------ FC 연결 · 버스
FC = {"board": "Pixhawk 6X (Holybro baseboard v2)",
      "ports": {"R": "CAN2", "L": "CAN1"},
      "connector": "JST-GH 4P 직접 연결 (FC 포트) — 중간 연결 없음. 바깥 날개를 떼려면 FC 쪽 플러그를 뽑고 날개 쪽으로 빼냄 (서보선과 같은 방식)",
      "params": {"CAN_P1_DRIVER": 1, "CAN_P2_DRIVER": 1, "CAN_D1_PROTOCOL": 1, "ARSPD_TYPE": 8, "ARSPD2_TYPE": 8,
                 "ARSPD_USE": 1, "ARSPD2_USE": 1, "ARSPD_PRIMARY": 0, "ARSPD_OPTIONS": 11, "ARSPD_WIND_GATE": 5,
                 "ARSPD_TUBE_ORDR": 2, "ARSPD2_TUBE_ORDR": 2, "ARSPD_SKIP_CAL": 0, "ARSPD_AUTOCAL": 0, "ARSPD_RATIO": 2.0,
                 "AHRS_EKF_TYPE": 3},
      "i2c_fallback": {"note": "같은 주소 0x28 두 개는 한 버스에 못 단다 → 버스를 나눔. ARSPD_TYPE=9 (I2C-DLVR-10in)",
                       "L": {"port": "I2C 포트 (I2C3)", "ARSPD_BUS": 3}, "R": {"port": "GPS2 포트 (I2C2)", "ARSPD2_BUS": 2},
                       "warn": "날개 배선 약 1 m — I2C 100 kHz 한계 근처라 예비안만",
                       "src": "https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_HAL_ChibiOS/hwdef/Pixhawk6X/hwdef.dat"},
      "instance_order": "DroneCAN 대기속도계는 발견 순서대로 1·2번 — 설치 후 한쪽 피토만 불어 ARSP/ASP2 가 어느 쪽인지 확인해 빌드 노트에 적음 "
                        "(https://discuss.ardupilot.org/t/two-can-airspeed-sensors-ordering/145062)",
      "src": "https://github.com/ArduPilot/ardupilot/blob/ArduPlane-stable/libraries/AP_Airspeed/AP_Airspeed_Params.cpp"}
CABLE_SLACK = 100.0        # 칸 안 · FC 쪽 여유 (mm)
CABLE_STD = (1000.0, 1200.0, 1500.0)


def _sd(side) -> int:
    return 1 if side in (1, "R", "r", +1) else -1


def _yy(y, side):
    return _sd(side) * y


# ------------------------------------------------------------------ 위치 계산
def station(g, side="R") -> dict:
    W = g.wing
    xle = float(W.xLE)
    c = float(g.chord(STATION_Y))
    tip_x = xle - TIP_AHEAD
    return {"side": "R" if _sd(side) > 0 else "L", "y": _yy(STATION_Y, side), "z_axis": AXIS_Z, "axis_deg": AXIS_DEG,
            "axis_dir": (-1.0, 0.0, 0.0), "tip_x": tip_x, "tip_ahead_c": round(TIP_AHEAD / c, 3),
            "static_x_max": round(xle - STATIC_AHEAD_MIN * c, 1), "le_x": xle, "chord": c,
            "ext_tube_len": round(TIP_AHEAD - PITOT["head_exposed"] + (SOCKET_X_END - xle), 1)}


def socket(g, side="R") -> dict:
    W = g.wing
    d = PITOT["ext_od"] + cl.BORE_CLR
    return {"axis": "x", "y": _yy(STATION_Y, side), "z": AXIS_Z, "d": d, "x": (float(W.xLE) - 3.0, SOCKET_X_END),
            "ring_mod100": SOCKET_RING, "full_bore_x": (float(W.xLE) - 3.0, BAY_X[0]), "cradle": CRADLE,
            "note": "앞전 코를 지나 칸까지 꽉 찬 원통 구멍 (x LE−3 시작 → 코 겉면에서 열림), 둘레 3 mm modifier 100 %. 칸 안 구간은 받침 + 덮개 안장"}


def bay(g, side="R") -> dict:
    s = _sd(side)
    ylo, yhi = sorted((s * BAY_Y[0], s * BAY_Y[1]))
    sz_lo, sz_hi = sorted((s * SENSOR_ZONE_Y[0], s * SENSOR_ZONE_Y[1]))
    return {"x": BAY_X, "y": (ylo, yhi), "z": ("lower OML + COVER_T", BAY_ROOF_Z), "sensor_zone_y": (sz_lo, sz_hi),
            "piece": piece_at(g, STATION_Y, side), "opening": "아랫면 (덮개 = 아랫면과 같은 높이, REQUIREMENTS 해치 규칙)",
            "wall_mod100": 0.9, "note": "꽉 찬 날개(gyroid 5 %)에서 파낸 칸 — 둘레 0.9 modifier 100 % (parts_wing T_BAY 와 같음)"}


def cover(g, side="R") -> dict:
    s = _sd(side)
    sy = (BAY_Y[0] - COVER_SCREW_IN, BAY_Y[1] + COVER_SCREW_IN)
    cy = (sy[0] - COVER_EDGE, sy[1] + COVER_EDGE)
    cx = (BAY_X[0] - COVER_LIP, BAY_X[1] + COVER_LIP)
    screws = []
    for k, yv in enumerate(sy):
        _, lo = g.wing_surf(yv)
        screws.append({"id": f"pitot_{'R' if s > 0 else 'L'}-cov-{k + 1}", "pos": (COVER_SCREW_X, s * yv, round(lo(COVER_SCREW_X), 2)),
                       "dir": (0.0, 0.0, 1.0), "screw_len": 8, "head_surface": "lower",
                       "hw": "HwLog.add('screw', pos, dir, screw_len=8, head_surface='lower', counterbore=[6.0, 3.2]) + 날개 쪽 인서트 보스 Ø≥8.2 (100 %)"})
    return {"x": cx, "y": tuple(sorted((s * cy[0], s * cy[1]))), "t": COVER_T, "lip": COVER_LIP, "screws": screws,
            "saddle": "덮개 위 안장: x 436–446 (+ 멈춤 턱 446–448), 소켓 아랫반원 (지름 ext_od + 0.2 − 0.2 → 0.2 조임)",
            "drain": {"d": DRAIN["d"], "pos": (DRAIN["pos_xy"][0], s * DRAIN["pos_xy"][1])},
            "sensor": "센서 판을 덮개 안쪽 센서 구역에 폼 테이프로 (바브 위쪽)", "part": f"pitot_cover_{'R' if s > 0 else 'L'}", "rule": "block"}


def piece_at(g, y, side="R") -> str:
    import iface_split as SP
    sd = "R" if _sd(side) > 0 else "L"
    wy = SP.wing_y(g)
    o = wy["outer"]
    for k, (a, b) in enumerate(zip(o, o[1:])):
        if a <= abs(y) <= b:
            return f"wing_O{sd}{k + 1}"
    if wy["node"][0] <= abs(y) <= wy["node"][1]:
        return f"wing_N{sd}"
    if wy["centre"][0] <= abs(y) <= wy["centre"][1]:
        return f"wing_C{sd}"
    return "fus_centre"


def conduit(g, side="R") -> dict:
    """칸 안쪽 면 → 날개 뿌리 끝 리브 (동체 합친 중앙 조각) 까지 직선 Ø10. 이음마다 같은 (x, z)."""
    import iface_split as SP
    import iface_wing_fus as IF
    s = _sd(side)
    wy = SP.wing_y(g)
    y0 = BAY_Y[0]
    # 조각 이음 면 (오른쪽 |y|): OR 분할선 중 칸 안쪽, OR1 뿌리, 노드 바깥/안쪽, 중앙날개 뿌리, 스텁 끝면
    faces = []
    for c in wy["outer_cuts"]:
        if c < y0:
            faces.append({"y": c, "between": f"{piece_at(g, c - 1, side)} / {piece_at(g, c + 1, side)}", "gap": 0.0})
    faces += [{"y": wy["node"][1], "y_b": wy["outer"][0], "between": f"{piece_at(g, wy['node'][1] - 1, side)} / {piece_at(g, wy['outer'][0] + 1, side)}", "gap": wy["outer"][0] - wy["node"][1]},
              {"y": wy["node"][0], "y_b": wy["centre"][1], "between": f"{piece_at(g, wy['centre'][1] - 1, side)} / {piece_at(g, wy['node'][0] + 1, side)}", "gap": wy["node"][0] - wy["centre"][1]},
              {"y": IF.STUB_FACE_Y, "y_b": IF.YS, "between": f"fus_centre (end rib) / {piece_at(g, IF.YS + 1, side)}", "gap": IF.GAP}]
    pieces = []
    edges = sorted({y0, *[f["y"] for f in faces], *[f.get("y_b", f["y"]) for f in faces]}, reverse=True)
    for a, b in zip(edges, edges[1:]):
        if a - b > 1.0:
            pieces.append({"piece": piece_at(g, (a + b) / 2, side), "y": (round(s * b, 2), round(s * a, 2)), "len": round(a - b, 1)})
    for f in faces:
        f["y"] = round(s * f["y"], 2)
        if "y_b" in f:
            f["y_b"] = round(s * f["y_b"], 2)
    length = y0 - IF.STUB_FACE_Y
    return {"d": CONDUIT["d"], "x": CONDUIT["x"], "z": CONDUIT["z"], "axis": "y", "y": tuple(sorted((s * IF.STUB_FACE_Y, s * y0))),
            "len": round(length, 1), "joint_faces": faces, "pieces": pieces, "chamfer": CONDUIT["chamfer"], "joint_rule": CONDUIT["joint_rule"],
            "entry": {"pos": (CONDUIT["x"], s * IF.STUB_FACE_Y, CONDUIT["z"]), "grommet": GROMMET,
                      "inside": "끝 리브 → 날개 뿌리 속 = 동체 속 (한 공간) → 옆벽 따라 아래로 → FC"},
            "cables": "CAN JST-GH 4P 1가닥/쪽 (서보선은 기존 Ø13 x 514.9 그대로, 섞지 않음)"}


def cable_len(g, side="R") -> dict:
    import fus_common as fc
    import iface_wing_fus as IF
    cols = fc.fc_columns(g)
    xm = sum(x for x, _ in cols) / len(cols)
    in_bay = (BAY_Y[0] - SENSOR_ZONE_Y[0]) + 40.0
    wing = BAY_Y[0] - IF.STUB_FACE_Y
    fus = abs(xm - CONDUIT["x"]) + (IF.STUB_FACE_Y - 20.0) + (CONDUIT["z"] - (-16.7))   # FC 판 윗면 z −16.7 (out/fus_rev3_check.json)
    tot = in_bay + wing + fus + CABLE_SLACK
    std = next(v for v in CABLE_STD if v >= 1.1 * tot)     # 10 % 여유
    return {"in_bay": round(in_bay), "wing": round(wing), "fuselage": round(fus), "slack": CABLE_SLACK, "total_est": round(tot),
            "buy": f"JST-GH 4P CAN 선 {std / 1000:g} m × 1/쪽 (동봉 20 cm 는 짧음) [확인 필요: 판매처]", "fc_x": xm}


def mass_items(g, side="R") -> list[dict]:
    """tools/mass_cg.py 에 넣을 구입품 질량 (추정). 출력물 변화(칸·덮개·통로)는 슬라이스에서 따로."""
    s = _sd(side)
    st = station(g, side)
    ext_len = st["ext_tube_len"]
    cl_ = cable_len(g, side)
    return [
        {"what": "airspeed sensor ASPD-DLVR", "g": SENSOR["mass_g"], "pos": ((BAY_X[0] + BAY_X[1]) / 2, s * sum(SENSOR_ZONE_Y) / 2, 78.0)},
        {"what": "pitot head", "g": PITOT["head_mass_g"], "pos": (st["tip_x"] + PITOT["head_exposed"] / 2, s * STATION_Y, AXIS_Z)},
        {"what": "carbon extension tube 10x8", "g": round(PITOT["ext_mass_g_per_m"] * ext_len / 1000, 1),
         "pos": (st["tip_x"] + PITOT["head_exposed"] + ext_len / 2, s * STATION_Y, AXIS_Z)},
        {"what": "silicone tubes", "g": 2.0, "pos": ((st["tip_x"] + SOCKET_X_END) / 2, s * STATION_Y, AXIS_Z)},
        {"what": "CAN cable JST-GH 4P", "g": round(cl_["total_est"] / 1000 * 10.0, 1),
         "pos": (CONDUIT["x"], s * (BAY_Y[0] + 104.2) / 2, CONDUIT["z"])},
    ]


# ------------------------------------------------------------------ 점검 (숫자만, build123d 없음)
def checks(g) -> dict:
    import iface_ctrl as IC
    import iface_split as SP
    import iface_wing_node as WN
    W, S, n = g.wing, g.spar, g.K.node
    out, fails = {}, []

    def ok(name, cond, val):
        out[name] = {"ok": bool(cond), "val": val}
        if not cond:
            fails.append(name)

    c = float(g.chord(STATION_Y))
    # 1. 칸 지붕 ↔ 윗면, 칸 뒤벽 ↔ 바깥 스파 구멍
    roof = min(g.wing_surf(y)[0](x) - BAY_ROOF_Z for y in (BAY_Y[0], STATION_Y, BAY_Y[1]) for x in (BAY_X[0], BAY_X[1]))
    ok("bay_roof_wall>=2", roof >= 2.0, round(roof, 2))
    spar_front = float(W.xTube) - (float(S.outer.D) + cl.BORE_CLR) / 2
    ok("bay_to_spar_bore>=2", spar_front - BAY_X[1] >= 2.0, round(spar_front - BAY_X[1], 2))
    ok("sensor_fits_x", BAY_X[1] - BAY_X[0] >= SENSOR["board_LWH"][0] + 3.0, BAY_X[1] - BAY_X[0])
    ok("sensor_fits_y", SENSOR_ZONE_Y[1] - SENSOR_ZONE_Y[0] >= SENSOR["board_LWH"][1] + 1.0, SENSOR_ZONE_Y[1] - SENSOR_ZONE_Y[0])
    ok("plug_zone>=need", PLUG_ZONE["y"][1] - PLUG_ZONE["y"][0] >= PLUG_ZONE["need"], PLUG_ZONE["y"][1] - PLUG_ZONE["y"][0])
    ok("bay_inner_wall_is_plug_zone", abs(BAY_Y[0] - PLUG_ZONE["y"][0]) < 1e-6, BAY_Y[0])
    tr = SOCKET_X_END + (STOP["x"][1] - STOP["x"][0]) + TUBE["bend_r_min"] + TUBE["od"] / 2
    ok("tube_bend_inside_bay(x)", tr <= BAY_X[1] - 0.5, round(tr, 2))
    up, lo = g.wing_surf(STATION_Y)
    h_sensor = BAY_ROOF_Z - (max(lo(x) for x in BAY_X) + COVER_T) - SENSOR["board_LWH"][2]
    ok("bay_height_above_sensor>=5", h_sensor >= 5.0, round(h_sensor, 2))
    # 2. 소켓 벽 (x ≥ 420)
    r = (PITOT["ext_od"] + cl.BORE_CLR) / 2
    sw = min(min(up(x) - (AXIS_Z + r), (AXIS_Z - r) - lo(x)) for x in (SOCKET_MIN_WALL_X, 425.0, 430.0, BAY_X[0]))
    ok("socket_wall>=2_from_x425", sw >= 2.0, round(sw, 2))
    sock_side = (STATION_Y - r) - CRADLE["y"][0]
    ok("socket_inside_cradle_y", sock_side >= 0.5, round(sock_side, 2))
    ok("socket_to_sensor_zone>=2", (STATION_Y - r) - SENSOR_ZONE_Y[1] >= 2.0, round((STATION_Y - r) - SENSOR_ZONE_Y[1], 2))
    # 3. 덮개 나사 보스 ↔ 통로 · 소켓 · 스파
    rb = cl.INSERT_BOSS_D / 2
    rc = CONDUIT["d"] / 2
    ok("cover_boss_to_conduit>=2", (COVER_SCREW_X - rb) - (CONDUIT["x"] + rc) >= 2.0, round((COVER_SCREW_X - rb) - (CONDUIT["x"] + rc), 2))
    d_sock = math.hypot(max(0.0, COVER_SCREW_X - SOCKET_X_END), (BAY_Y[1] + COVER_SCREW_IN) - STATION_Y) - rb - r
    ok("cover_boss_to_socket>=2", d_sock >= 2.0, round(d_sock, 2))
    ok("cover_boss_to_spar_bore>=2", spar_front - (COVER_SCREW_X + rb) >= 2.0, round(spar_front - (COVER_SCREW_X + rb), 2))
    # 4. 칸 · 덮개가 한 조각 안 (이음에서 ≥ 10)
    wy = SP.wing_y(g)
    o = wy["outer"]
    cy = (BAY_Y[0] - COVER_SCREW_IN - COVER_EDGE, BAY_Y[1] + COVER_SCREW_IN + COVER_EDGE)
    seg = next((a, b) for a, b in zip(o, o[1:]) if a <= STATION_Y <= b)
    ok("cover_inside_one_piece(>=10)", cy[0] - seg[0] >= 10 and seg[1] - cy[1] >= 10, [round(cy[0] - seg[0], 1), round(seg[1] - cy[1], 1)])
    # 5. 서보 칸 · 덮개와 겹치지 않음 (x 로 떨어짐)
    a = IC.aileron(g)
    sc = IC.SERVO_CLASS["aileron"]
    servo_x0 = a["servo_x"] - (sc["ear"] / 2 + IC.SERVO_CLEAR + 3.0)      # parts_wing cu = hu + COVER_LIP
    ok("cover_to_servo_cover_x>=5", servo_x0 - (BAY_X[1] + COVER_LIP) >= 5.0, round(servo_x0 - (BAY_X[1] + COVER_LIP), 2))
    # 6. 통로: 겉면 · 스파 · 클램프 창 · 혀/패드
    ys = [BAY_Y[0], 637.3, 600, 500, 443.5, 443.0, 400, 365, 300, 287.0, 286.5, 200, 104.5]
    skin = min(min(g.wing_surf(y)[0](CONDUIT["x"]) - (CONDUIT["z"] + rc), (CONDUIT["z"] - rc) - g.wing_surf(y)[1](CONDUIT["x"])) for y in ys)
    ok("conduit_skin>=3", skin >= CONDUIT_SKIN_MIN, round(skin, 2))
    sleeve_front = float(n.xT) - float(n.bC) / 2 - WN.SLEEVE_WALL
    ok("conduit_to_centre_spar_sleeve>=3", sleeve_front - (CONDUIT["x"] + rc) >= CONDUIT_GAP_MIN, round(sleeve_front - (CONDUIT["x"] + rc), 2))
    ok("conduit_to_outer_spar_bore>=3", spar_front - (CONDUIT["x"] + rc) >= CONDUIT_GAP_MIN, round(spar_front - (CONDUIT["x"] + rc), 2))
    cm = WN.node_clamps(g)["main"]
    win = cm["x"][0] - WN.CLAMP_WIN_CLR
    ok("conduit_to_clamp_window>=3", win - (CONDUIT["x"] + rc) >= CONDUIT_GAP_MIN, round(win - (CONDUIT["x"] + rc), 2))
    pad0 = min(WN.TONGUE_X) - WN.PW / 2
    ok("conduit_to_lap_pads>=3", pad0 - (CONDUIT["x"] + rc) >= CONDUIT_GAP_MIN, round(pad0 - (CONDUIT["x"] + rc), 2))
    # 7. 공력 위치
    L = g.lift
    disc_gap = STATION_Y - (float(g.boom.y) + float(L.R))
    ok("prop_disc_span_gap>=0.3D", disc_gap >= 0.3 * float(L.D), round(disc_gap, 1))
    ok("tip_dist>=1c", float(W.b) / 2 - STATION_Y >= c, round(float(W.b) / 2 - STATION_Y, 1))
    st = station(g)
    ok("static_ahead>=0.5c", st["tip_x"] + PITOT["head_exposed"] * 0.5 <= st["static_x_max"], [st["tip_x"], st["static_x_max"]])
    tube_len = (SOCKET_X_END - (st["tip_x"] + PITOT["head_exposed"])) + 40.0     # 피토 머리 뒤끝 바브 → 관 뒤끝 + 칸 안 굽힘 40
    ok("silicone_tube_len<=max", tube_len <= TUBE["len_max"], round(tube_len, 1))
    return {"ok": not fails, "fails": fails, "items": out}


def summary(g) -> dict:
    return {
        "status": "인터페이스 제안 2026-10-07 — CHANGE_REQUESTS rev3.3 대기, parts_* 반영 전 사용자 확인",
        "sensor": SENSOR, "pitot": PITOT, "tube": TUBE,
        "R": {"station": station(g, "R"), "socket": socket(g, "R"), "bay": bay(g, "R"), "cover": cover(g, "R"), "conduit": conduit(g, "R"),
              "cable": cable_len(g, "R"), "fc_port": FC["ports"]["R"], "mass": mass_items(g, "R")},
        "L": {"station": station(g, "L"), "bay": bay(g, "L"), "cover": cover(g, "L"), "conduit": {"y": conduit(g, "L")["y"], "x": CONDUIT["x"], "z": CONDUIT["z"]},
              "fc_port": FC["ports"]["L"]},
        "fc": FC,
        "mass_total_g": round(2 * sum(m["g"] for m in mass_items(g, "R")), 1),
        "checks": checks(g),
        "handoff": {
            "wing (parts_wing.py)": "OR2 L/R: 소켓 · 받침 · 칸 · 덮개 파트 pitot_cover_R/L (block) · 나사 2 + 인서트 2 HwLog · 배수 Ø1.5 · 통로 Ø10 (OR2·OR1·N·C) 이음 챔퍼; "
                                     "export_part modifiers = 소켓 링 3 mm, 칸 벽 0.9, 받침, 인서트 보스",
            "fuselage (parts_fus_shell.py)": "합친 중앙 조각 끝 리브 L/R 구멍 Ø10 @ (440, ±104.2, 84) + 동체 쪽 나팔 R2",
            "small / iface_split": "part_list 에 pitot_cover_R/L 추가 (통합 담당, 반영 시)",
            "tools (mass_cg.py)": "mass_items(g, side) 구입품 질량 추가",
            "guide (modules/flight.js, wiring.js)": "코 피토 1개 → 날개 피토 2개, ARSPD2_* · CAN_* 줄, CAN1=L / CAN2=R, 한쪽 불어 순서 확인",
        },
        "changes_vs_research": [
            "배선: 스파 아래 장공(B안) 폐기 — 벽 1.75 mm. 스파 앞 전용 Ø10 직선 통로 (x 440, z 84)",
            "분할선 637.3 / 831.2 (옛 585/805 아님), y 745 는 OR2 안",
            "피토 축 z 80 (76 → 80, 소켓 아랫면 벽 ≥ 2)",
            "칸 x 434–461 · y 711–752 (센서 구역 + 소켓 받침 구역), 덮개 나사 x 455",
            "실리콘 튜브 ≤ 200 (연장관 속 통과 포함)",
        ],
    }


if __name__ == "__main__":
    import json
    import geom
    txt = json.dumps(summary(geom.load()), indent=1, ensure_ascii=False, default=float)
    if "--json" in sys.argv:      # 설명서(build_guide.js)가 읽는 사본: out_pitot/pitot_iface.json (통합 담당이 다시 씀)
        dst = Path(__file__).resolve().parent / "out_pitot" / "pitot_iface.json"
        dst.parent.mkdir(exist_ok=True)
        dst.write_text(txt, encoding="utf-8")
        print(dst)
    else:
        print(txt)
