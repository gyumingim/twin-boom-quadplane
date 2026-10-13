"""iface_legs.py — 붐 다리 착륙장치 인터페이스 (rev3.4, 2026-10-08, 통합 담당)

근거: REQUIREMENTS "착륙장치: 붐 다리" 줄 (2026-10-08 사용자 지시), DECISIONS 2026-10-08, 개념 concepts/boom_legs (README · boom_legs_report.json).
소유: 통합 담당. 읽는 쪽: 소품 담당 (parts_small.py: 엘보 · 발 · 카본 다리 참조), iface_boom (붐 핀 구멍 → 드릴 지그), 조립 설명서.
동체 아래 PLA 아치 (iface_gear.py) 는 없앴다 — iface_gear 는 옛 rev3.3 기록으로만 남김 (아무도 읽지 않음).

설계값 원천 = computeDesign F.gear.legs (geom g.fus.gear.legs): 다리 x · 관 · 관 길이 · 땅 z · 클램프 길이 · 소켓 깊이 · 발 두께.
이 파일은 CAD 상세 (클램프 단면 · 나사 · 핀 · 발 모양) 만 정한다. 숫자를 computeDesign 과 따로 적지 않는다.

옆에서 보면 冂: 붐(위) + 다리 4개. 다리 = 리프트 모터 마운트 '바로 안쪽' (모터 사이 쪽) —
  앞 x = 앞 모터 x + 마운트 윗판 반(= (motorD + 12)/2 = K.mot.mpl/2) + 틈 2 + 클램프 반 20 = 27,
  뒤 x = 뒤 모터 x − 같은 값 = 945 (b 2050).
  (개념의 '모터 바깥 끝 x −78 / 1150' 은 붐 응력 166–179 MPa > 150, '−23 / 1030' 은 구입 마운트 클램프·윗판 (x −63…5 / 967…1035) 과 겹쳐 못 둠.)
엘보 = 두 반쪽 안장 클램프 (앞·뒤 같은 모양, 길이 clampL 40, 다리 소켓이 가운데):
  * 위 반쪽 (cap): 붐 위 아치 (홈 + 벽 CAP_TOP) + 나사 자리 낮은 날개판 (분할면 위 CAP_FLANGE_T 8).
    날개판 윗면 카운터보어에서 M3×12 4개를 아래로 → 아래 반쪽 인서트 (분할면에서 아래로, 물림 6.2).
    (rev3.4b 감량 2026-10-09: 옛 cap = 붐 위 + 4 까지 꽉 찬 상자 + M3×20 — 나사 자리를 아치 높이에서 날개판 높이로 내려 cap 약 −40 % 부피.
     물림·머리 밑 두께 4.8 (modifier 100 % r 5) · 아치 벽 3.9 (100 %) 그대로 — 착지 하중은 아래 반쪽 → 붐 바닥으로 바로 가고 cap 은 조임·되튐만 받음)
    (나사를 위에서 넣는 이유: 아래 반쪽을 서포트 없이 그린 그대로 출력하려면 밑면이 45° 모따기여야 하고 머리 자리를 둘 수 없음.
     조립은 프롭을 달기 전 — 앞 엘보 나사 x 17 은 모터 옆면 x −1 과 18 mm 떨어짐)
  * 아래 반쪽 (low): 붐 아래 + 원뿔 + 다리 소켓 보스 R BOSS_R, 소켓 Ø(관 + 0.2) 깊이 sock (위끝 = 붐 아래 − sockTop).
    rev3.5 (FEA design/fea/FEA_REPORT.md 74b6cb5 4절 · 6절 A, CHANGE_REQUESTS 'FEA 반영 묶음' A·C·D):
      - 출력 방향: 소켓 축(기체 z)이 층 평면 안에 오게 **눕혀서** — 클램프 앞끝 면(x0)을 베드 (orientation 'X'). 보스 굽힘이 층 사이(31 MPa) 대신 층 안(63) 강도로 버팀.
        붐 홈은 세로(x = 출력 z) 라 서포트 없음, 소켓은 가로 구멍 → +x 쪽 평평한 티어드롭 지붕 (SOCK_TD_FLAT), 보스·원뿔 −x 쪽 45° 용골이 베드까지.
      - BOSS_R 12.5 → 16 (벽 4.4 → 6.9, 단면계수 약 2.4배), 보스↔원뿔 접합 필렛 CONE_FILLET 4, 보스·원뿔 전체 modifier 100 %.
      - 다리 관 Ø16/14 → Ø18/16 (computeDesign LEG.tube).
      - 회전 방지: PLA 핀 → **강철 M3×12 나사 핀 2개** (PIN_*): 클램프 x0 쪽 x = 다리 x + PIN_DX, 붐 아래에서 ±45° (안쪽·바깥쪽) 지름 방향.
        머리 = 아래 반쪽 45° 패드 면 카운터보어, 인서트 = 붐 홈 쪽에서 눌러 넣음 (홈 면이 입구, 나사가 뒤에서 관통) → 나사 끝이 붐 벽 Ø3.5 구멍을 지나
        붐 안쪽 면 + PIN_TIP_PAST. 붐 구멍 legF_i/_o · legR_i/_o (iface_boom, 지그 J-leg45 쌍). 버티는 돌림 약 20 N·m (FEA 4.1절, 설계 여유 1.29).
  * 소켓 조임: 바깥(+y, 붐 밖 쪽) 세로 홈 1.2 + 귀 + M3×12 1개 (x 방향). 다리 관에는 구멍을 뚫지 않는다.
발 = 원판 Ø36 × footT + 원뿔 + 소켓 보스 (깊이 footSock), 같은 홈 조임 M3×12.
붐 앞끝 마개 node_boom_nose 는 그대로 (노드 담당).

rev3.6 (2026-10-09, 통합 담당 — DECISIONS 2026-10-09 위임 결정 '다리 덮개 + 엘보·발 다듬기', 근거 design/sim/SITL_REPORT.md 6절 S7 ·
design/research/pusher2/PUSHER_TRANSITION.md 2-2 B안 · design/analysis/aero_report.html 7·9절):
  * 덮개 gear_fair_{front,rear}_{R,L}: 노출 관을 감싸는 눈물방울 소매 (NACA 00xx 두께 분포, 바깥 두께 computeDesign legs.fairT 20 = 관 18 + 틈 0.4 + 벽 0.8×2,
    시위 legs.fairC 60 → t/c 0.33, 관 축 = 앞전 + FAIR_XT·c, 뒷전이 뒤 +x). 세워 출력 (길이 약 155 < 240), 벽 1줄 · 위/아래 0 · 채움 0 (vase 같은 얇은 벽).
    나사 없음: 위끝 = 엘보 보스 밑 − FAIR_GAP, 아래끝 = 발 보스 위 + FAIR_GAP 사이에 갇힘. 회전 방지 = 양 끝 뒤쪽 홈 (y = 0 면, 폭 KEY_T + 2·SLOT_CLR)
    에 엘보 꼬리 · 발 꼬리의 키 (두께 KEY_T, 길이 KEY_X, 높이 KEY_H) 가 들어감 → 덮개 방향은 엘보 (붐에 강철 핀 2개로 고정) 를 따름.
    조립: 덮개를 관에 끼움 → 관을 엘보 소켓에 (위 키가 덮개 홈에) → 발을 관에 (아래 키가 덮개 홈에) → 발 홈 조임 M3×12.
  * 엘보 다듬기 (아래 반쪽): 보스·원뿔 뒤 꼬리 (TAIL_*: 보스 안 x +8 반폭 TAIL_HW0 → 뒷전 x + TAIL_TE_DX 반폭 TAIL_TE_HW, 높이 = 소켓 보스 밑 ~ 원뿔 시작 — 원뿔 위까지면 +4 g/개),
    앞은 지금 45° 용골 (V 코). 클램프 몸 앞뒤 세로 모서리 45° 모따기 CLAMP_CH (아래 · 위 반쪽 모두).
    보스 R16 · 필렛 · 원뿔 · modifier 100 % (FEA 74b6cb5) 는 그대로 — 꼬리는 보스에 덧붙기만 함 (보스 단면을 깎지 않음).
    꼬리 반폭은 홈 조임 나사 머리 (y = 축 ± 14.85, 드라이버 Ø6 → 11.85) 보다 안쪽 (x ≥ +11.7 에서 ≤ 10.7) → 드라이버 길 그대로.
  * 발 다듬기: 소켓 보스 뒤 꼬리 (같은 뒷전 x) + 위 키. 원판 Ø36 (땅 닿는 면) 그대로.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import iface_wing_node as IF  # noqa: E402

# ------------------------------------------------------------------ 엘보 단면 (CAD 상세)
CLAMP_HALF_W = 22.5       # 클램프 y 반폭 = 나사 18 + 인서트 2.1 + 벽 2.4 (노드 캡과 같음)
SCREW_DX = 12.0           # 클램프 나사 x = 다리 x ± 12 (클램프 길이 40)
SCREW_DY = IF.CAP_SCREW_DY   # 18 — 나사 y = 붐 축 ± 18
SCREW_LEN = 12               # rev3.4b: 날개판 나사 M3×12 (옛 IF.CLAMP_SCREW 20 — 상자 cap 높이)
SPLIT_GAP = IF.CLAMP_SPLIT_GAP   # 1.0 (조이면 붐을 잡음, 노드 시편과 같은 값)
CAP_TOP = 4.0             # 위 반쪽 아치 윗면 = 붐 위 + 4 (홈 위 벽 3.9)
CAP_FLANGE_T = 8.0        # rev3.4b: 나사 날개판 두께 (분할면 위) → 머리 자리 = 윗면 − 3.2, M3×12 끝 = 인서트 물림 6.2 (막힌 6.7 안)
LOW_BELOW = 6.0           # 아래 반쪽 밑면 = 붐 아래 − 6 (인서트 바닥 ↔ 45° 아랫모따기 면 벽 약 2.6)
BOSS_R = 16.0             # rev3.5: 다리 소켓 보스 반경 (Ø18.2 소켓 벽 6.9) — computeDesign LEG.bossR 과 같아야 함 (checks). 옛 12.5
CONE_FILLET = 4.0         # rev3.5: 보스 ↔ 원뿔 접합 필렛 (FEA: 응력 최대 z 25~36)
SOCK_TD_FLAT = 1.6        # rev3.5: 눕혀 출력 → 소켓 가로 구멍 +x 쪽 티어드롭 지붕을 r + 1.6 에서 평평하게 (지붕 벽 ≥ 5)
PRINT_ORIENT = "X"        # rev3.5: 아래 반쪽 출력 = 기체 +x 가 위 (클램프 앞끝 면 x0 이 베드) — 소켓 축이 층 평면 안
FOOT_BOSS_R = 13.5        # rev3.5: 발 소켓 보스 반경 (Ø18.2 소켓 벽 4.4 — 옛 엘보·발 공용 12.5 와 같은 벽)
# rev3.5 강철 나사 핀 (FEA 6절 C): 엘보마다 2개, 같은 x 에서 붐 아래 ±45°
PIN_DX = -14.0            # 핀 x = 다리 x + PIN_DX (클램프 x0 쪽 = 베드 쪽 → 패드가 베드까지 짧은 기둥; 원뿔 r 21.5 · 클램프 나사 x ±12 와 떨어짐)
PIN_ANGLES = (45.0, -45.0)   # 붐 아래 수직에서 +y 쪽 / −y 쪽 (도) — 대칭이라 왼쪽·오른쪽 붐이 같은 구멍 · 같은 지그
PIN_SCREW = 12            # M3×12 (구입 세트 8/12/20 중)
PIN_TIP_PAST = 0.2        # 나사 끝 = 붐 안쪽 면 + 0.2 (벽 1 mm 전체를 지남, 붐 속 배선에 안 닿게 짧게)
PIN_PAD_HALF = 5.0        # 패드 면 반폭 (카운터보어 Ø6 + 벽 2)
PIN_PAD_DEPTH = 8.0       # 패드 두께 (면에서 안쪽)
CONE_H = 14.0             # 보스 → 클램프 몸 원뿔 높이
SLIT_W = 1.2              # 소켓 조임 홈 폭
SLIT_SCREW = 12           # 소켓 조임 M3×12
FOOT_D = 36.0             # 발 원판 지름
FOOT_CONE = 6.0           # 원판 → 소켓 보스 원뿔 높이
FOOT_FILLET = 2.0
MOD_SOCKET_WALL = 3.0     # modifier 100 %: 소켓 둘레 (구멍 + 3), 인서트 보스 r 5, 핀 r 3
RHO_CF = 1.55             # g/cm³ 카본 롤랩 (추정, cadlib/mass_cg 와 같음)
# rev3.6 덮개 · 다듬기 (위 머리말). 덮개 두께·시위는 computeDesign legs.fairT · fairC (geom), 나머지는 CAD 상세
FAIR_XT = 0.30            # 관 축 = 앞전 + 0.30 c (NACA 4자리 최대 두께 자리)
FAIR_BORE_CLR = 0.4       # 덮개 구멍 = 관 + 0.4 (미끄럼 끼움, 소켓 0.2 보다 헐겁게)
FAIR_GAP = 0.5            # 덮개 양 끝 ↔ 엘보 보스 밑 · 발 보스 위
FAIR_WALL = 0.45          # 벽 1줄 (vase 계열 무게 = 겉넓이 × 벽)
FAIR_TE_T = 0.6           # 덮개 뒷전 두께 (뭉툭하게 끝냄, 출력 가능)
FAIR_N = 48               # 단면 한쪽 점 수 (코사인 간격)
KEY_T = 2.8               # 키 두께 (y)
KEY_H = 8.0               # 키 높이 (z, 덮개 안으로)
KEY_X = (11.0, 24.0)      # 키 x 범위 (다리 축에서 뒤로) — 관 구멍 r 9.2 뒤
SLOT_CLR = 0.2            # 덮개 홈 = 키 + 0.2 (한쪽)
TAIL_X0 = 8.0             # 꼬리 시작 x (보스 안)
TAIL_HW0 = 11.0           # 엘보 꼬리 시작 반폭 (보스 R16 안, 나사 머리 드라이버 Ø6 피함)
TAIL_HW0_FOOT = 10.5      # 발 꼬리 시작 반폭 (발 보스 R13.5 안), 시작 x = TAIL_X0 − 2
TAIL_TE_HW = 1.2          # 꼬리 뒷전 반폭
CLAMP_CH = 4.0            # 엘보 아래 · 위 반쪽 클램프 몸 앞뒤 세로 모서리 45° 모따기 (강철 핀 머리 자리와 떨어짐)


def legs(g) -> dict:
    """computeDesign F.gear.legs + 붐 · 땅 값 (모두 geom 에서)."""
    F = g.fus.gear
    assert F.type == "legs", f"geom fus.gear.type = {F.type} — rev3.4 는 붐 다리 (computeDesign I.gear 'legs')"
    L = F.legs
    B = g.boom
    return {"x_front": float(L.x[0]), "x_rear": float(L.x[1]), "y": float(L.y), "z_ground": float(F.zG),
            "tube_D": float(L.tube.D), "tube_d": float(L.tube.d), "tube_L": float(L.h), "clamp_L": float(L.clampL),
            "gap": float(L.gap), "sock": float(L.sock), "sock_top": float(L.sockTop), "foot_t": float(L.footT),
            "foot_sock": float(L.footSock), "clr_min": float(L.clrMin), "z_sock_top": float(L.zSockTop),
            "boom_z": float(B.z), "boom_OD": float(B.OD), "boom_ID": float(B.ID), "boom_t": float(B.t),
            "hard": dict(L.hard), "sigLand": list(L.sigLand), "arm": list(L.arm), "FfootU": float(L.FfootU),
            "boss_R": float(L.get("bossR", 12.5)), "fea": dict(L.get("fea") or {}),
            "fair": bool(L.get("fair", False)), "fair_T": float(L.get("fairT", 20.0)), "fair_C": float(L.get("fairC", 60.0)),
            "cad_dims": dict(L.get("cadDims") or {}), "drag": dict(L.get("drag") or {})}


def pin_screws(g, x_leg: float, D: dict | None = None) -> list[dict]:
    """rev3.5 강철 나사 핀 2개 (오른쪽 붐 기준 y; 왼쪽 = y 부호 반대, 각도 쌍이 대칭이라 같은 모양).
    u = 붐 축 → 바깥 단위 벡터 (0, sin a, −cos a). 머리 면 거리 D_face = 끝 거리 + 나사 길이 + 카운터보어 깊이."""
    import cadlib as cl
    D = D or legs(g)
    zc, yb = D["boom_z"], D["y"]
    rG = IF.boom_groove_d(g) / 2
    r_tip = D["boom_ID"] / 2 - PIN_TIP_PAST
    seat = r_tip + PIN_SCREW
    face = seat + cl.CBORE_DEPTH
    r_ins_end = rG + cl.INSERT_DEPTH
    out = []
    for a in PIN_ANGLES:
        ar = math.radians(a)
        u = (0.0, math.sin(ar), -math.cos(ar))
        P = lambda r: (x_leg + PIN_DX, yb + r * u[1], zc + r * u[2])  # noqa: E731
        out.append({"angle": a, "u": u, "x": x_leg + PIN_DX, "r_groove": round(rG, 3), "r_tip": round(r_tip, 3), "r_seat": round(seat, 3),
                    "r_face": round(face, 3), "r_insert_end": round(r_ins_end, 3), "head": P(face), "groove_pt": P(rG),
                    "clear_len": round(face - r_ins_end + 0.2, 3), "thread_len": round(min(cl.INSERT_DEPTH, r_ins_end - r_tip), 3),
                    "past_boom_outer": round(D["boom_OD"] / 2 - r_tip, 3), "screw_len": PIN_SCREW})
    return out


def stations(g) -> list[dict]:
    """다리 2곳 (오른쪽 기준, 왼쪽 = y 부호 반대). 높이 · 나사 · 핀 자리."""
    D = legs(g)
    zc, ro = D["boom_z"], D["boom_OD"] / 2
    rG = IF.boom_groove_d(g) / 2
    z_sock_top = zc - ro - D["sock_top"]
    assert abs(z_sock_top - D["z_sock_top"]) < 0.01, (z_sock_top, D["z_sock_top"])
    z_elbow_bot = z_sock_top - D["sock"]
    z_rod_bot = D["z_ground"] + D["foot_t"]
    rod_L = z_sock_top - z_rod_bot
    assert abs(rod_L - D["tube_L"]) <= 0.6, f"다리 관 길이 CAD {rod_L} ↔ computeDesign {D['tube_L']}"
    z_low_bot = zc - ro - LOW_BELOW
    z_split_low = zc - SPLIT_GAP / 2
    z_split_cap = zc + SPLIT_GAP / 2
    z_cap_top = zc + ro + CAP_TOP
    out = []
    for tag, x in (("front", D["x_front"]), ("rear", D["x_rear"])):
        z_flange_top = z_split_cap + CAP_FLANGE_T
        seat = z_flange_top - 3.2                   # 머리 자리 (날개판 윗면 카운터보어 바닥) — 나사는 위에서 아래로
        tip = seat - SCREW_LEN
        out.append({"tag": tag, "x": x, "y": D["y"], "x0": x - D["clamp_L"] / 2, "x1": x + D["clamp_L"] / 2,
                    "z_axis": zc, "groove_r": rG, "z_low_bot": z_low_bot, "z_split_low": z_split_low, "z_split_cap": z_split_cap,
                    "z_cap_top": z_cap_top, "z_flange_top": z_flange_top, "z_sock_top": z_sock_top, "z_elbow_bot": z_elbow_bot, "z_cone_top": z_low_bot + 0.5,
                    "z_cone_bot": z_sock_top - CONE_H, "z_rod_bot": z_rod_bot, "rod_L": round(rod_L, 2), "z_ground": D["z_ground"],
                    "screws": [(x + dx, D["y"] + dy) for dx in (-SCREW_DX, SCREW_DX) for dy in (-SCREW_DY, SCREW_DY)],
                    "screw_seat_z": seat, "screw_tip_z": tip, "insert_entry_z": z_split_low,
                    "engage": round(z_split_low - tip, 2), "pin_x": x + PIN_DX, "pins": pin_screws(g, x, D),
                    "z_foot_top": z_rod_bot + D["foot_sock"] + 2.0, "fair": fairing(D, x, z_rod_bot + D["foot_sock"] + 2.0, z_elbow_bot)})
    return out


def naca_half(xc: float, t: float) -> float:
    """NACA 4자리 대칭 두께 반값 / c (닫힌 뒷전 계수 −0.1036)"""
    xc = min(max(xc, 0.0), 1.0)
    return 5 * t * (0.2969 * math.sqrt(xc) - 0.1260 * xc - 0.3516 * xc ** 2 + 0.2843 * xc ** 3 - 0.1036 * xc ** 4)


def fairing(D: dict, x_leg: float, z_foot_top: float, z_elbow_bot: float) -> dict:
    """rev3.6 덮개 치수 (다리 축 x_leg 기준 국부 x, y = 붐 y 기준). 단면 점 = 위쪽 (앞전 → 뒷전), 아래는 y 부호 반대."""
    T, Cc = D["fair_T"], D["fair_C"]
    t = T / Cc / (2 * naca_half(FAIR_XT, 1.0))           # 공칭 t/c 를 0.30c 에서 바깥 두께 T 가 되게 맞춤
    le = -FAIR_XT * Cc
    pts = []
    for i in range(FAIR_N + 1):
        xc = 0.5 * (1 - math.cos(math.pi * i / FAIR_N))
        pts.append((le + xc * Cc, max(naca_half(xc, t) * Cc, FAIR_TE_T / 2 if xc > 0.5 else 0.0)))
    r_bore = (D["tube_D"] + FAIR_BORE_CLR) / 2
    z0, z1 = z_foot_top + FAIR_GAP, z_elbow_bot - FAIR_GAP
    hw = lambda xl: naca_half((xl - le) / Cc, t) * Cc  # noqa: E731
    slot_hw = KEY_T / 2 + SLOT_CLR
    return {"x_leg": x_leg, "T": T, "C": Cc, "tc": round(T / Cc, 3), "t_naca": round(t, 4), "le": le, "te": le + Cc, "pts": pts,
            "r_bore": r_bore, "wall_at_bore": round(T / 2 - r_bore, 2), "z0": z0, "z1": z1, "L": round(z1 - z0, 2),
            "slot": {"x": (KEY_X[0] - SLOT_CLR - 0.4, KEY_X[1] + SLOT_CLR + 0.4), "hw": slot_hw, "depth": KEY_H + FAIR_GAP + 0.5},
            "slot_skin_min": round(min(hw(x) for x in (KEY_X[0], KEY_X[1] + SLOT_CLR + 0.4)) - slot_hw, 2),
            "key": {"x": KEY_X, "t": KEY_T, "h": KEY_H}, "tail_te_dx": le + Cc}


def boom_leg_holes(g) -> list[dict]:
    """붐 벽 Ø3.5 강철 나사 핀 구멍 (오른쪽 붐; 왼쪽 같은 x · 같은 각도 쌍). iface_boom.boom_holes 가 읽음. ref_end: 앞 다리 = 앞끝, 뒤 다리 = 뒤끝.
    rev3.5: 엘보마다 2개 (±45°, 같은 x) — 옛 rev3.4 는 아래 벽 1개 (PLA 핀)."""
    S = stations(g)
    out = []
    for s_, hid, ref in ((S[0], "legF", "front"), (S[1], "legR", "rear")):
        for p in s_["pins"]:
            tag = "o" if p["angle"] > 0 else "i"
            out.append({"hid": f"{hid}_{tag}", "x": p["x"], "angle_deg": p["angle"], "ref_end": ref,
                        "what": f"{'앞' if ref == 'front' else '뒤'} 다리 엘보 강철 M3×{PIN_SCREW} 나사 핀 ({'+y' if p['angle'] > 0 else '−y'} 45°, 인서트는 홈 쪽)",
                        "part": f"gear_elbow_{s_['tag']}_low_R", "clamp_x": (s_["x0"], s_["x1"])})
    return out


def _pin_insert_gap(S: dict, D: dict) -> float:
    """핀 인서트 구멍 (축 선분, r 2.1) ↔ 클램프 나사 인서트 구멍 (세로 선분, r 2.1 + 모따기 1) 사이 최소 벽 (점 표본, mm)."""
    import cadlib as cl
    best = 1e9
    zc = D["boom_z"]
    for p in S["pins"]:
        u = p["u"]
        pa = [(p["x"], D["y"] + r * u[1], zc + r * u[2]) for r in [p["r_groove"] + k * (p["r_insert_end"] - p["r_groove"]) / 20 for k in range(21)]]
        for (xs, ys) in S["screws"]:
            pb = [(xs, ys, S["z_split_low"] - k * (cl.INSERT_DEPTH + 0.5) / 20) for k in range(21)]
            d = min(math.dist(a, b) for a in pa for b in pb)
            best = min(best, d - cl.INSERT_D / 2 - cl.INSERT_D / 2 - cl.INSERT_CHAMFER)
    return best


def clearances(g) -> dict:
    D = legs(g)
    push_tip = float(g.push.z) - float(g.push.R)
    fus_bot = min(float(s["zb"]) for s in g.fus.st)
    zG = D["z_ground"]
    return {"push_tip_z": round(push_tip, 2), "fus_bottom_z": fus_bot, "z_ground": zG,
            "push_static": round(push_tip - zG, 1), "fus_static": round(fus_bot - zG, 1),
            "push_hard": round(push_tip - zG - D["hard"]["dropPush"], 1), "drop_at_pusher_hard": D["hard"]["dropPush"],
            "boom_defl_hard_4legs": D["hard"]["d4"], "boom_defl_hard_rear2": D["hard"]["dRear2"], "clr_min": D["clr_min"]}


def mass_tube_g(g) -> float:
    D = legs(g)
    return round(math.pi / 4 * (D["tube_D"] ** 2 - D["tube_d"] ** 2) * D["tube_L"] * RHO_CF / 1000, 1)


def checks(g) -> list[tuple[str, bool, str]]:
    D = legs(g)
    S = stations(g)
    m = g.K.mot
    out = []
    plate_half = float(m.mpl) / 2
    for s, xm, sgn in ((S[0], float(g.lift.xf), 1), (S[1], float(g.lift.xr), -1)):
        edge = (s["x0"] - (xm + plate_half)) if sgn > 0 else ((xm - plate_half) - s["x1"])
        out.append((f"{s['tag']} clamp clear of mount plate", edge >= 1.9, f"클램프 끝 ↔ 마운트 윗판 {edge:.1f} mm (≥ 2)"))
        r = IF.ANTI_ROT_HOLE_D / 2
        e = min(s["pin_x"] - r - s["x0"], s["x1"] - (s["pin_x"] + r))
        out.append((f"{s['tag']} pin hole inside clamp", e >= 3.0, f"핀 구멍 ↔ 클램프 끝 {e:.2f} (≥ 3)"))
        p0 = s["pins"][0]
        out.append((f"{s['tag']} steel pin through boom wall", p0["r_tip"] < D["boom_ID"] / 2 and p0["past_boom_outer"] >= 1.0,
                    f"나사 끝 r {p0['r_tip']} < 붐 안쪽 {D['boom_ID'] / 2} (벽 {D['boom_t']} 를 지남)"))
        out.append((f"{s['tag']} steel pin thread in insert", p0["thread_len"] >= 5.0, f"인서트 안 나사산 {p0['thread_len']} (≥ 5)"))
        dmin = _pin_insert_gap(s, D)
        out.append((f"{s['tag']} steel pin clear of clamp-screw inserts", dmin >= 1.5,
                    f"핀 인서트 ↔ 클램프 나사 인서트 벽 {dmin:.1f} mm (≥ 1.5, 두 구멍 Ø4.2 + 모따기 1)"))
        out.append((f"{s['tag']} clamp screw engage", 5.0 <= s["engage"] <= 6.6, f"인서트 물림 {s['engage']} (5 ~ 6.6)"))
    out.append(("boom landing stress ≤ 150", max(D["sigLand"]) <= 150.0, f"앞 {D['sigLand'][0]} · 뒤 {D['sigLand'][1]} MPa"))
    out.append(("BOSS_R == computeDesign LEG.bossR", abs(BOSS_R - D["boss_R"]) < 1e-6, f"{BOSS_R} vs {D['boss_R']}"))
    # rev3.6: computeDesign 다리 항력 식이 쓰는 CAD 단면 값 = 이 파일 값
    cd = D["cad_dims"]
    if cd:
        mine = {"clampW": 2 * CLAMP_HALF_W, "lowBelow": LOW_BELOW, "flangeT": SPLIT_GAP / 2 + CAP_FLANGE_T, "capTop": CAP_TOP, "coneH": CONE_H,
                "footD": FOOT_D, "footBossR": FOOT_BOSS_R, "footCone": FOOT_CONE}
        bad = {k: (v, cd.get(k)) for k, v in mine.items() if cd.get(k) is None or abs(float(cd[k]) - v) > 1e-6}
        out.append(("computeDesign LEG drag dims == iface_legs", not bad, "같음" if not bad else f"다름 {bad}"))
    if D["fair"]:
        f = S[0]["fair"]
        out.append(("fairing t/c ≈ 0.33", 0.30 <= f["tc"] <= 0.36, f"t {f['T']} / c {f['C']} = {f['tc']}"))
        out.append(("fairing wall at tube ≥ 0.6", f["wall_at_bore"] >= 0.6, f"{f['wall_at_bore']} mm"))
        out.append(("fairing length ≤ 240 (세워 출력)", max(s_["fair"]["L"] for s_ in S) <= 240, f"{[s_['fair']['L'] for s_ in S]}"))
        out.append(("fairing slot inside skin (≥ 0.8)", f["slot_skin_min"] >= 0.8, f"홈 ↔ 겉면 {f['slot_skin_min']} mm"))
        hw_at = lambda xx: TAIL_HW0 + (TAIL_TE_HW - TAIL_HW0) * (xx - TAIL_X0) / (f["tail_te_dx"] - TAIL_X0)  # noqa: E731
        rb = (D["tube_D"] + 0.2) / 2
        y_head = rb + 1.75 + 3.5 + 0.5
        x_head = 8.5                                   # 홈 조임 머리 x (parts_small SLIT_EAR_DX[1]) — 드라이버는 그 뒤 (+x) 에서
        out.append(("elbow/foot tail clear of slit-screw driver (Ø6)", hw_at(x_head) <= y_head - 3.0,
                    f"꼬리 반폭 @x {x_head}: {hw_at(x_head):.2f} ≤ 머리 y {y_head:.2f} − 3 (그 뒤로 더 좁아짐)"))
    c = clearances(g)
    out.append(("pusher ground clearance (hard landing) ≥ 40", c["push_hard"] >= c["clr_min"], f"정지 {c['push_static']} · 단단한 착지 {c['push_hard']}"))
    out.append(("fuselage ground clearance ≥ 40", c["fus_static"] >= c["clr_min"], f"{c['fus_static']}"))
    return out


def summary(g) -> dict:
    return {"legs": legs(g), "stations": stations(g), "boom_holes": boom_leg_holes(g), "clearances": clearances(g),
            "tube_g_each": mass_tube_g(g), "checks": [{"name": n, "ok": ok, "detail": d} for n, ok, d in checks(g)]}


if __name__ == "__main__":
    import json
    import geom
    s_ = summary(geom.load())
    print(json.dumps(s_, indent=1, ensure_ascii=False, default=float))
    bad = [c for c in s_["checks"] if not c["ok"]]
    print(f"checks {len(s_['checks']) - len(bad)}/{len(s_['checks'])}", file=sys.stderr)
    sys.exit(1 if bad else 0)
