"""fus_common.py — 동체 모듈 공용 (build123d 0.11, Fusion/MCP 없음)

parts_fuselage.py 를 나눈 것:
  fus_common.py         단면·로프트·블렌드 형상 (Fus), 불리언 도구, Part, 공유 상수·인터페이스 (make_ctx),
                        겹침 정리 · 검사 · 내보내기 · 그림 · 캐시
  parts_fus_shell.py    외피 조각 + 블렌드 필렛 + 코
  parts_fus_internal.py 기어 마운트 · 뒤 쐐기 · 배터리 트레이 · 새들/FC 유닛 · 롱저론(참조)
  parts_fus_hatch.py    해치 + 방화벽
  parts_fuselage.py     위 셋을 부르는 얇은 래퍼 (build_all.py 가 실행)

좌표: x 코 끝 0 → 뒤 +, y 오른쪽 +, z 위 +, mm.
"""
from __future__ import annotations

import math
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

CAD_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(CAD_DIR))

import geom  # noqa: E402
import cadlib as cl  # noqa: E402
import iface_wing_fus as IF  # noqa: E402
from build123d import (Compound, Edge, Face, Location, Plane, Pos, RectangleRounded, Rot, Solid,  # noqa: E402
                       Vector, Vertex, Wire)

NOSE_UP = Rot(0, 90, 0)      # 모델 x → 아래 (코가 위, 뒤 분할면이 베드)
NOSE_DOWN = Rot(0, -90, 0)   # 모델 x → 위
FLIP = Rot(180, 0, 0)        # 위아래 뒤집기
UPRIGHT = Rot(0, 0, 0)
NOSE_X0 = 0.05               # 코 끝 평면 마개 위치 (x 0 의 꼭지점 대신, 지름 ≈ 3)


# ====================================================================== rev3 인터페이스 (통합 담당, 2026-10-05)
# 동체 담당·소품 담당이 읽는 위치 값. 모두 geom(computeDesign) 에서 계산 — 숫자를 파일마다 따로 적지 않는다.
# REQUIREMENTS rev3: 해치 = 면과 같은 높이 · 나사 고정 (자석 없음), 배터리 = Tattu G-Tech 6S 22000 (2460 g, 치수 [확인 필요]),
#                    푸셔 = AT3520 + 시판 마운트 + PLA 방화벽, 나사는 겉면에서 일직선 (M3×8/12/20).
HATCH_MAGNETS = False          # rev3: 자석 금지 → make_ctx 의 mags/MG 는 옛 rev2 값(호환용). 새 코드는 hatch_screws(g) 를 쓴다
HATCH_LEN_MAX = 235.0          # 해치 한 장 길이 상한 (출력 240, 여유 5) — rev3.8: 장마다 (A·B) 적용
HATCH_BAT_CLR = 15.0           # (rev3.7 이전, legacy 경로만) 해치 길이 ≥ 배터리 길이 + 15
HATCH_EDGE_SCREW = 12.0        # (rev3.7 이전, legacy 경로만) 해치 끝에서 나사까지
HATCH_SIDE_IN = 6.0            # (rev3.7 이전, legacy 경로만) 해치 옆 가장자리에서 나사까지 (반폭 − 6)
HATCH_SCREW = 8                # M3×8, 해치 카운터보어(플러시) → 동체 패드 인서트 (보스 Ø8 100 %). rev3.8 걸쇠 나사도 M3×8
TRAY_SCREW = 8                 # 배터리 트레이 → 바닥 패드 M3×8 (아래 겉면에서 위로 곧게)
TRAY_T = 1.6                   # 트레이 판 두께 (computeDesign K.bat.t)
JOINT_KEEPOUT = 20.0           # 동체 분할선 ± 이 안에 패드·해치 끝·기어·걸쇠 자리를 두지 않음 (SHAPE R-C6).
#                                예외: 해치 A·B 경계 = 코 분할선 (접착 띠가 받침), CR-H1 (2026-10-11)
FW_AIR_GAP = 5.0               # 알루미늄 마운트 ↔ PLA 방화벽 공기 틈 ≥ 5 (SHAPE R-P5)
FW_MOTOR_PATTERN = None        # AT3520 시판 마운트 볼트 패턴 [확인 필요: 마운트 제품·캘리퍼]. 정해지기 전에는 방화벽 가운데에
FW_PAD_D = 56.0                #   Ø56 꽉 찬 패드(100 %)만 만들고 구멍은 뚫지 않는다 (CLAUDE.md 3장: [확인 필요] 값에 기대는 CAD 금지)

# ====================================================================== rev3.8 인터페이스 (통합 담당, 2026-10-11 — 계획서 design/cad/REV3_8_PLAN.md B-1 · C-1)
# 2단계 규칙 (H4): 새 이름을 더하고 옛 경로를 남긴다 — hatch_span/hatch_screws 는 legacy=True 가 기본 (rev3.7 parts_fus_hatch 가 그대로 빌드됨),
# 동체 담당 (3b) 이 새 해치를 만들면 legacy=False 로 부르고, 4단계에서 legacy 경로를 지운다.
# ---- 동체 조각 접착 이음 (CR-B1, DECISIONS 2026-10-11, 근거 design/research/bonding/BOND_DESIGN.md — 값은 모두 추정)
BOND = True                    # rev3.8 4단계 (통합 담당, 동체 담당 a8dfa69 요청 1): 접착 이음 + 넓은 해치 A·B + 걸쇠 켬. False = rev3.7a 나사 이음 (되돌리기 스위치, rev3.9 에서 옛 경로 지움)
BOND_GAP = 0.15                # 접착 틈 한쪽 [확인 필요 Q5: 임시 — 사용자 시편 0.10 / 0.15 / 0.20 (design/cad/coupons) 결과로 확정]
BOND_T = 1.2                   # 슬리브·띠 두께 (벽 3줄). 0.8 은 BOND_MIN_T 위반·깨지기 쉬움 (BOND_DESIGN 3절)
BOND_L = 12.0                  # 겹침 길이 [확인 필요 Q6: 시편 L 6 / 9 / 12]. 외피가 이음보다 먼저 끊어지려면 L ≥ 11.1 (결함 30 % 가정, 추정)
BOND_COLLAR_L = 3.0            # 슬리브 뿌리 깃 길이 (자기 조각 외피 ↔ 슬리브 잇기, H3)
BOND_MIN_T = 1.0               # 슬리브 최소 두께 (bond_check 8)
BOND_ADHESIVE = "2액 에폭시 30분형 인성형 (예: Araldite 2011)"   # [확인 필요 Q4] 이름만 — 무게는 computeDesign BOND38 → geom print.mBond (원천 하나, M8)
BOND_STOP_RIDGE = (2.0, 0.6)   # x 207 띠 가운데 멈춤 띠 (폭, 높이)
BOND_BAND_TOP_DZ = 0.15 + 1.6  # 띠 윗끝 z = 해치 이음선 − (틈 0.15 + 둘레 턱 1.6) = 18.25 @ seamZ 20 (HN 4-4)
BOND_SURFACE = "슬리브 바깥 P120~P180 · 외피 안쪽 P220~P320 사포 → IPA 로 닦고 5 분 말림"   # Yap 2020 (BOND_DESIGN 출처)
# ---- 해치 토글 걸쇠 (CR-H2, DECISIONS 2026-10-11, 조사 design/research/hatch_latch/LATCH_OPTIONS.md — Savigny 40018 IB, RS 687-231)
#      본체 = 동체 쪽 (이음선 아래), 걸이판 = 해치 B 쪽, 아래에서 위로 당김 (걸쇠 축 = z). 구멍 Ø3.2 → M3×8 + 인서트, 나사는 옆 겉면 법선으로 곧게.
LATCH = {"product": "Savigny 40018 IB 스테인리스 소형 토글 걸쇠 (RS 687-231)", "confirmed": False,   # 국내 재고·실물 치수 [확인 필요]
         "body_LWH": (30.0, 19.5, 6.5),        # 본체 길이(z) × 폭(x) × 돌출 (측정, 데이터시트)
         "body_base_w": 16.0,                  # 바닥판 폭 (추정, 도면 비례)
         "body_holes": 2, "body_pitch": 8.5,   # Ø3.2 × 2, 피치 8.5 (측정) — 폭 방향 (x)
         "keeper_WH": (19.5, 8.5), "keeper_t": 1.0, "keeper_hook_h": 4.0,   # 걸이판 외형 (추정 [확인 필요])
         "keeper_holes": 2, "keeper_pitch": 10.5,   # Ø3.2 × 2, 피치 10.5 (측정)
         "hole_d": 3.2, "row_dist_locked": 31.1,    # 잠근 상태 두 구멍줄 거리 (이 거리에서 147 N, 측정)
         "stroke": 3.0, "lever_swing_r": 20.0,      # 행정 약 3 (2~4 가정), 열린 레버 반경 약 20 (추정 [확인 필요])
         "protrude": 6.5, "wire_d": 1.5, "g_each": 6.5,   # 돌출 6.5 · 고리 Ø1.5 (측정), 1조 무게 6.5 g (추정)
         "screw_len": 8, "boss_d_min": 8.0, "boss_depth_min": 7.7}   # 인서트 보스 Ø ≥ 8, 겉면에서 깊이 7.7 = 막힌 구멍 6.7 + 바닥 1.0 (REQUIREMENTS 33행; 조사 추정 6 → 규칙으로 올림)


def _cuts_and_centre(g):
    import iface_wing_fus as _IF
    return _IF.fus_cuts(g), _IF.centre_x(g)


def battery_tray(g) -> dict:
    """배터리 베이·트레이 (computeDesign fus.bay / K.bat). 배터리 중심 x = 무게예산이 정한 CG 맞춤 위치, ± cgRange 로 밀어 맞춤"""
    K, F, p = g.K.bat, g.fus, g.parts
    cuts, (xc0, _) = _cuts_and_centre(g)
    x1, x2 = float(K.x1), float(K.x2)
    screws_x = [x1 + 15.0, min(x2 - 15.0, xc0 - JOINT_KEEPOUT - 2.0)]
    for c in cuts:
        screws_x = [x if abs(x - c) >= JOINT_KEEPOUT else (c - JOINT_KEEPOUT if x < c else c + JOINT_KEEPOUT) for x in screws_x]
    return {"x1": x1, "x2": x2, "z_floor": float(K.z1), "t": float(K.t), "x_bat": float(p.xBat), "cg_slide": float(F.cgRange),
            "bat_LWH": (float(p.batLen), float(K.bw), float(K.bh)), "bat_g": float(p.mBat), "screws_x": screws_x,
            "screw_len": TRAY_SCREW, "strap_L": float(K.get("strapL", 0.0)), "note": "배터리 치수는 [확인 필요] (제조사 무게 2460 g, 치수는 유사품 추정)"}


def hatch_span(g, legacy: bool = True) -> tuple[float, float]:
    """해치 x 구간.
    legacy=False (rev3.8 CR-H1): computeDesign fus.hatch 를 읽기만 함 (x1 = 기수 끝 7, x2 = 날개 앞전 − 25) — 숫자를 새로 정하지 않음 (계획서 B-0).
    legacy=True (rev3.7 이전, 2단계 기본 — H4): 배터리 중심을 가운데로, 길이 = clamp(배터리 + 15, ≤ 235), 합친 중앙 조각 앞(분할선 − 20)에서 멈춤."""
    if not legacy:
        h = g.fus.hatch
        return (round(float(h.x1), 1), round(float(h.x2), 1))
    bt = battery_tray(g)
    _, (xc0, _) = _cuts_and_centre(g)
    L = min(HATCH_LEN_MAX, bt["bat_LWH"][0] + HATCH_BAT_CLR)
    assert bt["bat_LWH"][0] + HATCH_BAT_CLR <= HATCH_LEN_MAX + 1e-6, "배터리가 해치보다 김"
    x2 = min(bt["x_bat"] + L / 2, xc0 - JOINT_KEEPOUT)
    x1 = x2 - L
    return (round(x1, 1), round(x2, 1))


def hatch_seam_z(g) -> float:
    """rev3.8 해치 옆 이음선 z (어깨선 아래) — 원천 computeDesign fus.hatch.seamZ (b 2050: 20)"""
    return float(g.fus.hatch.seamZ)


def hatch_panels(g) -> list[tuple[str, float, float]]:
    """rev3.8 해치 두 장 [("A", x1, cut), ("B", cut, x2)]. 경계 = CAD 코 분할선 (iface_wing_fus.fus_cuts()[0], b 2050: 207.1) —
    computeDesign fus.hatch.cut 과 1 mm 안으로 같아야 함 (계산기 추정 식 비교). 장마다 길이 ≤ HATCH_LEN_MAX.
    실제 판 범위 (동체 담당 a8dfa69, 4단계에서 문구 반영): A = x1 ~ cut (A 뒤 혀는 경계 앞 cut − 12 ~ cut, B 외피가 그 위를 덮음),
    B = cut − 12 (보이는 A·B 이음선 x 195.1 @ b 2050) ~ x2 (390), 뒤 혀까지 x2 + 5.75 (395.75, 닫힌 지붕 덧판 밑)."""
    x1, x2 = hatch_span(g, legacy=False)
    cuts, _ = _cuts_and_centre(g)
    cut = float(cuts[0])
    assert abs(cut - float(g.fus.hatch.cut)) <= 1.0, f"해치 경계 {cut} ≠ computeDesign {g.fus.hatch.cut}"
    assert x1 < cut < x2, "해치 경계가 해치 밖"
    out = [("A", x1, cut), ("B", cut, x2)]
    assert cut - x1 <= HATCH_LEN_MAX and (x2 + HATCH_B_REAR_TONGUE_DX) - (cut - HATCH_AB_TONGUE["L"]) <= HATCH_LEN_MAX, f"해치 한 장 > {HATCH_LEN_MAX}: {out}"
    return out


# rev3.8 해치 A·B 물림 (DECISIONS 2026-10-11, 조사 의견 (b)): A 뒤끝 혀가 B 앞 가장자리 밑으로 들어가 B 가 A 뒤를 누름 → 걸쇠 2개 (B 앞쪽) 로 두 장 고정.
# 혀 두께·틈은 개념 B 앞 혀 (1.2 × 12, 틈 0.3) 와 같은 값, 방향만 반대. A 앞 = 기수 지붕 밑 혀 (개념 그대로, HN 1절).
HATCH_AB_TONGUE = {"on": "A", "L": 12.0, "t": 1.2, "clr": 0.3,
                   "note": "A 뒤 혀 = x cut − 12 ~ cut (경계 앞), B 외피가 덮음 — 보이는 A·B 이음선 x cut − 12 (동체 담당 a8dfa69: 경계 뒤면 A 를 뒤끝 베드로 출력 못 함)"}
HATCH_B_REAR_TONGUE_DX = 5.75   # B 뒤 혀가 닫힌 지붕 덧판 밑으로 x2 뒤까지 들어가는 길이 (동체 담당 a8dfa69, 걸쇠가 B 앞에만 있어 B 뒤를 잡음)
HATCH_NOSE_TONGUE = {"x": (7.0, 24.0), "y_half": 8.0, "inset": (1.95, 3.95), "neck_x_min": 13.6, "roof_plate_x": (6.0, 12.6), "roof_plate_y_half": 11.0,
                     "roof_plate_t": 1.0, "clr": 0.5, "note": "개념 wide_hatch P 그대로 (HN 1·4절) — 시편 coupons/hatch_nose_* 로 틈 확인"}
HATCH_LEDGE = {"w": 3.5, "t": 1.6, "skip_x_lt": 24.5, "skip_y_half": 8.5, "uprights_x": ((60, 90), (140, 170), (230, 260), (330, 360)),
               "upright_wh": (1.2, 6.0), "rear_ledge_dx": (-5.0, 3.0), "rear_gap_y_half": 15.5,
               "note": "Q18 = 둠. 세움턱 토막 4개/쪽 (개념 v2), 뒤 턱 x2 − 5 ~ x2 + 3 — 뒤 턱은 |y| < 15.5 에서 끊김 (B 뒤 혀·지붕 덧판 자리, 동체 담당 a8dfa69)"}


def latch_sites(g) -> list[dict]:
    """rev3.8 해치 토글 걸쇠 2개 (CR-H2): B 앞쪽 좌우. x = computeDesign fus.hatch.latch.x (= 코 분할선 + 20 + 6).
    본체 = 동체 옆 겉면 (이음선 아래), 구멍줄 z = zBody; 걸이판 = 해치 B 옆 겉면, 구멍줄 z = zKeeper (= 이음선 + 5). 두 줄 거리 = 잠근 상태 31.1.
    나사 M3×8 4개/걸쇠 (본체 2 → 동체 인서트, 걸이판 2 → 해치 B 인서트), 옆 겉면 법선 (±y) 으로 곧게 → HwLog.add("screw", pos, dir, screw_len=8,
    head_surface="latch_body" | "latch_keeper"). 인서트 보스 Ø ≥ 8, 외피 포함 깊이 ≥ 6. pos 의 y 는 반폭 (겉면) — 동체 담당이 OML 겉면에 맞춤"""
    h = g.fus.hatch
    L = h.latch
    x = float(L.x)
    cuts, _ = _cuts_and_centre(g)
    half = max(LATCH["body_pitch"], LATCH["keeper_pitch"]) / 2
    for c in cuts:   # 걸쇠 나사 (가장 가까운 구멍) 는 분할선 ± JOINT_KEEPOUT 밖 (SHAPE R-C6)
        assert abs(x - c) - half >= JOINT_KEEPOUT - 1e-6, f"걸쇠 나사 x {x} ± {half} 가 분할선 {c} 금지 구역 안"
    edges = [0.0, *cuts, float(g.fus.L)]
    body_piece = next(i for i in range(len(edges) - 1) if edges[i] <= x < edges[i + 1])
    piece_name = f"fus_nose_{body_piece + 1}" if x < cuts[-2] else "fus_centre"
    zb, zk = float(L.zBody), float(L.zKeeper)
    assert abs((zk - zb) - LATCH["row_dist_locked"]) < 0.05
    assert zk - LATCH["keeper_WH"][1] / 2 > hatch_seam_z(g) + 0.3, "걸이판이 이음선 아래로 내려옴"
    out = []
    for sd, s in (("R", 1), ("L", -1)):
        y = s * float(g.fus_at(x).w)
        holes = ([("body", x + k * LATCH["body_pitch"] / 2, zb) for k in (-1, 1)]
                 + [("keeper", x + k * LATCH["keeper_pitch"] / 2, zk) for k in (-1, 1)])
        out.append({"id": f"latch_{sd}", "x": x, "side": s, "z_body_row": zb, "z_keeper_row": zk, "y_skin": y,
                    "screws": [{"id": f"latch_{sd}-{kind}{i + 1}", "pos": (hx, y, hz), "dir": (0.0, -s, 0.0), "screw_len": LATCH["screw_len"],
                                "head_surface": f"latch_{kind}", "insert_in": piece_name if kind == "body" else "fus_hatch_B"}
                               for i, (kind, hx, hz) in enumerate(holes)],
                    "protrude": LATCH["protrude"], "lever_swing_r": LATCH["lever_swing_r"], "product": LATCH["product"]})
    return out


def hatch_screws(g, legacy: bool = True) -> list[dict]:
    """해치 고정 나사.
    legacy=True (2단계 기본, rev3.7 parts_fus_hatch 용): M3×8 4개 (좌우 2개씩), 축은 그 점의 외피 안쪽 법선, 머리 해치 쪽 카운터보어 플러시.
    legacy=False (rev3.8, Q3 = 걸쇠 CR-H2): 해치 자체 나사는 없음 → [] . 걸쇠 나사는 latch_sites(g)['screws']."""
    if not legacy:
        return []
    x1, x2 = hatch_span(g, legacy=True)
    out = []
    for i, x in enumerate((x1 + HATCH_EDGE_SCREW, x2 - HATCH_EDGE_SCREW)):
        for s in (1, -1):
            out.append({"id": f"hatch-{i + 1}{'R' if s > 0 else 'L'}", "x": x, "side": s, "side_in": HATCH_SIDE_IN,
                        "screw_len": HATCH_SCREW, "head_surface": "hatch_outer"})
    return out


def avionics_bay(g) -> dict:
    """rev3.8 전자장비 칸 (CR-E1, Q20 — 넓은 해치 바로 밑, 배터리 옆 벽에 세움). 원천 computeDesign fus.comp (phone · mcu · rx · esc), y + = 오른쪽.
    해치 개구부 (open.x1 ~ open.x2) 안에서 위로 뽑을 수 있어야 하고, 수신기 z2 ≤ 이음선 − 3, 걸쇠 본체 보스 (x ± 8.25, |y| ≥ 반폭 − 6.45) 와 겹치지 않아야 함.
    닫힌 동체 속 (해치 밖) 에는 배선·여분 당김줄만 (접착 뒤 정비 불가)"""
    c = g.fus.comp
    h = g.fus.hatch
    seam = hatch_seam_z(g)
    ox1, ox2 = float(h.open.x1), float(h.open.x2)
    boxes = {}
    for k in ("phone", "mcu", "rx", "esc"):
        b = c[k]
        boxes[k] = {"x": (float(b.x1), float(b.x2)), "y": (float(b.y1), float(b.y2)), "z": (float(b.z1), float(b.z2)),
                    "side": b.get("side"), "name": b.get("name", k)}
        assert ox1 <= b.x1 and b.x2 <= ox2 + 1e-6, f"{k} 가 해치 개구부 밖"
    assert boxes["rx"]["z"][1] <= seam - 3 + 1e-6, "수신기가 이음선 위 (H2)"
    lx = float(h.latch.x)
    for k, b in boxes.items():
        half_w = float(g.fus_at(lx).w)
        hit_x = b["x"][0] < lx + LATCH["keeper_pitch"] / 2 + LATCH["boss_d_min"] / 2 and b["x"][1] > lx - LATCH["keeper_pitch"] / 2 - LATCH["boss_d_min"] / 2
        hit_y = max(abs(b["y"][0]), abs(b["y"][1])) > half_w - 0.45 - LATCH["boss_depth_min"]
        assert not (hit_x and hit_y), f"{k} 가 걸쇠 보스와 겹침"
    return {"boxes": boxes, "open_x": (ox1, ox2), "seam_z": seam,
            "phone": dict(g.fus.comp.phone), "mcu": dict(g.fus.comp.mcu),
            "spare_pull_cords": 2, "spare_servo_ext": 1,
            "note": "폰 = 오른쪽 벽 홀스터 (윗변 위, 해치 열고 위로 뽑음, 벨크로 + 직각 USB-C), STM32 · 수신기 · 푸셔 ESC = 왼쪽 벽. 접착 전에 여분 당김줄 2 · 서보 연장선 1"}


def bond_iface_check(g) -> dict:
    """rev3.8: fus_common BOND_* 와 computeDesign fus.bond (BOND38, 접착제 무게 원천) 가 같은지"""
    b = g.fus.get("bond") or {}
    pairs = {"gap": BOND_GAP, "L": BOND_L, "t": BOND_T, "collar": BOND_COLLAR_L, "minT": BOND_MIN_T}
    diffs = {k: (v, b.get(k)) for k, v in pairs.items() if b.get(k) is None or abs(float(b[k]) - v) > 1e-9}
    return {"ok": not diffs, "diffs": diffs, "mBond_g": float(g.print.get("mBond", float("nan"))), "BOND": BOND,
            "band_top_z": hatch_seam_z(g) - BOND_BAND_TOP_DZ}


def fc_columns(g) -> list[tuple[float, float]]:
    """FC 판 기둥 4개 (x, y) — computeDesign K.fc 구간 안 (합친 중앙 조각 바닥)"""
    K = g.K.fc
    return [(float(K.x1) + 15.0, s * 20.0) for s in (1, -1)] + [(float(K.x2) - 15.0, s * 20.0) for s in (1, -1)]


def firewall_pattern(g) -> dict:
    """푸셔 방화벽: 외피 ↔ 방화벽 반경 나사 (K.fw.scr, parts.js), 모터 마운트 패턴 [확인 필요]"""
    fw = g.K.fw
    return {"x0": float(fw.x0), "x1": float(fw.x1), "t": float(fw.t), "zc": float(fw.zc), "standoff": float(fw.standoff),
            "radial_screws_yz": [(float(a), float(b)) for a, b in fw.scr], "radial_screw_len": 8,
            "centre_bore": float(fw.dCtr), "motor_pattern": FW_MOTOR_PATTERN, "pad_D": FW_PAD_D, "air_gap": FW_AIR_GAP,
            "motor": f"{g.push.motor.name} Ø{g.push.motorD} (프롭면 x {g.push.x})"}


def rev3_summary(g) -> dict:
    return {"battery_tray": battery_tray(g), "hatch_span": hatch_span(g), "hatch_screws": hatch_screws(g),
            "fc_columns": fc_columns(g), "firewall": firewall_pattern(g)}


def rev38_summary(g) -> dict:
    """rev3.8 새 인터페이스 한눈에 (계획서 B-1 · C-1, CR-E1)"""
    return {"hatch_span": hatch_span(g, legacy=False), "seam_z": hatch_seam_z(g), "panels": hatch_panels(g),
            "ab_tongue": HATCH_AB_TONGUE, "nose_tongue": HATCH_NOSE_TONGUE, "ledge": HATCH_LEDGE,
            "latch": LATCH, "latch_sites": latch_sites(g), "hatch_screws_new": hatch_screws(g, legacy=False),
            "avionics_bay": avionics_bay(g), "bond": bond_iface_check(g)}


# ====================================================================== 기본 도구
def _s(shape):
    """불리언 결과 → Solid (하나) 또는 Compound (여러 개)"""
    if shape is None:
        return None
    sols = shape.solids() if hasattr(shape, "solids") else [shape]
    if len(sols) == 1:
        return sols[0]
    return Compound(list(sols))


CUT_WARN = []


def cut(a, *bs):
    """a − b … ; 결과 부피가 늘면 (OCC 불리언 실패) 경고 기록"""
    for b in bs:
        if b is not None:
            v0 = a.volume
            r = _s(a.cut(b))
            if r.volume > v0 * (1 + 1e-6) + 1e-3:
                rf = _fuzzy_cut(a, b)
                if rf is not None and rf.is_valid and rf.volume <= v0 * (1 + 1e-6):
                    r = rf
                else:
                    CUT_WARN.append(f"cut 전후 부피 계산 불일치 (OCC 적분; 구멍은 check 의 점 검사로 확인) {v0:.1f} → {r.volume:.1f} @ {b.bounding_box().center()}")
            if a.is_valid and not r.is_valid:              # 결과가 무효면 퍼지 → 아주 작게 옮긴 도구 순으로 다시
                for alt in (lambda: _fuzzy_cut(a, b, 1e-3), lambda: _s(a.cut(Pos(0.013, 0.007, 0.011) * b)),
                            lambda: _s(a.cut(Pos(-0.011, 0.0, -0.009) * b))):
                    r2 = alt()
                    if r2 is not None and r2.is_valid:
                        r = r2
                        break
                else:
                    CUT_WARN.append(f"cut 결과 무효 @ {b.bounding_box().center()}")
            a = r
    return a


def _fuzzy_cut(a, b, tol=1e-3):
    """OCC 퍼지 불리언 (거의 겹치는 면에서 일반 cut 이 실패할 때)"""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.TopTools import TopTools_ListOfShape
    try:
        op = BRepAlgoAPI_Cut()
        la, lb = TopTools_ListOfShape(), TopTools_ListOfShape()
        la.Append(a.wrapped); lb.Append(b.wrapped)
        op.SetArguments(la); op.SetTools(lb); op.SetFuzzyValue(tol); op.Build()
        if not op.IsDone():
            return None
        return _s(Compound(op.Shape()))
    except Exception:
        return None


def fuse(a, *bs):
    for b in bs:
        if b is not None:
            if a is None:
                a = b
                continue
            r = _s(a.fuse(b))
            bad = lambda r_: (not r_.solids()) or any(s_.volume < 0 for s_ in r_.solids()) or not r_.is_valid  # noqa: E731
            if a.is_valid and b.is_valid and bad(r):              # 무효 · 빈 결과 · 뒤집힘이면 아주 작게 옮겨 다시
                for d in ((0.013, 0.007, 0.011), (-0.011, 0.0, -0.009)):
                    r2 = _s(a.fuse(Pos(*d) * b))
                    if not bad(r2):
                        r = r2
                        break
            a = r
    if a is None:
        return None
    if any(s_.volume < 0 for s_ in a.solids()):
        CUT_WARN.append(f"fuse 결과에 뒤집힌(음의 부피) 솔리드 — 닫힌 빈 공간/겹친 면 확인 @ {a.bounding_box().center()}")
    c = _s(a.clean())
    return c if (c.is_valid or not a.is_valid) else a


def common(a, b):
    return _s(a.intersect(b))


def box(x0, x1, y0, y1, z0, z1) -> Solid:
    return Solid.make_box(x1 - x0, y1 - y0, z1 - z0, Plane((x0, y0, z0)))


def cyl(p0, direction, length, d) -> Solid:
    """p0 에서 direction 으로 length, 지름 d"""
    return Solid.make_cylinder(d / 2, length, Plane(origin=Vector(p0), z_dir=Vector(direction).normalized()))


def join_lofts(a, b, xj):
    """같은 단면 와이어를 공유하는 두 로프트를 이음면(x = xj 평면 마개)을 빼고 꿰매 하나의 솔리드로 (불리언 fuse 대신)"""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Sewing, BRepBuilderAPI_MakeSolid
    from OCP.TopoDS import TopoDS
    from OCP.TopAbs import TopAbs_SHELL
    from OCP.TopExp import TopExp_Explorer

    def keep(f):
        bb = f.bounding_box()
        return not (abs(bb.min.X - xj) < 1e-4 and abs(bb.max.X - xj) < 1e-4)
    sw = BRepBuilderAPI_Sewing(1e-4)
    for f in [f for f in a.faces() if keep(f)] + [f for f in b.faces() if keep(f)]:
        sw.Add(f.wrapped)
    sw.Perform()
    ex = TopExp_Explorer(sw.SewedShape(), TopAbs_SHELL)
    mk = BRepBuilderAPI_MakeSolid()
    while ex.More():
        mk.Add(TopoDS.Shell_s(ex.Current()))
        ex.Next()
    s = Solid(mk.Solid())
    if s.volume < 0:
        s = Solid(s.wrapped.Reversed())
    if not s.is_valid or abs(s.volume - (a.volume + b.volume)) > 1e-3 * (a.volume + b.volume):
        s = fuse(a, b)                                     # 꿰매기 실패 시 불리언
    return s


def mirror_y(shape):
    return shape.mirror(Plane.XZ)


def largest(shape):
    sols = shape.solids()
    return max(sols, key=lambda s: s.volume) if sols else shape


@dataclass
class Part:
    name: str
    shape: object
    material: str
    construction: str
    orient: object = UPRIGHT
    hw: cl.HwLog = field(default_factory=cl.HwLog)
    meta: dict = field(default_factory=dict)
    inserts: list = field(default_factory=list)     # [(pos, dir)] → 벽 검사
    fill: float | None = None


# ====================================================================== 동체 기하
class Fus:
    """동체 단면·로프트 도구 (geom.Geom 기반)"""

    # ---- Mugin 식 외형 상수 ----
    XN = 100.0          # 타원 코 길이 (옆·바닥·폭) — 코 끝에서 접선 연속
    XT = 330.0          # 등 페어링(윗면) 타원이 최고 높이에 닿는 x (해치 자석 x 295 와 떨어지게)
    WING_CLR = 0.5      # 등 페어링 앞면 ↔ 날개 앞전 (x), 예전 새들 틈
    OVL = 0.5           # 항목 F: 센터바디 포드 윗면·필렛을 날개 스텁 속으로 이만큼 올림 (얇은 뒷전 쪽은 두께 × 0.35 까지만)
    DELTA0 = 10.0       # 날개 아래 로프트 윗면을 날개 아랫면보다 이만큼 올려 그린 뒤 날개 모양으로 잘라냄
    RF_MAX, RF_END = 26.0, 9.0   # 날개 뿌리 필렛(오목) 반경: 가운데 / 앞·뒤 끝

    def __init__(self, g):
        self.g = g
        self.F = g.fus
        self.K = g.K
        self.T = float(g.K.tF)                 # 외피 두께 (LW 2줄 = 0.88)
        self.x_n = self.F.st[1].x
        self._cache = {}
        # 날개 y=0 단면 (중앙날개는 비틀림·상반각 없음 → x 만의 함수)
        pts = g.wing_section_xz(0.0)
        i0 = min(range(len(pts)), key=lambda i: pts[i][0])
        lo = pts[i0:]                                       # LE → TE 아랫면 (x 증가)
        self.wx0, self.wz0 = pts[i0]                        # 앞전 최전방점
        self.wx1 = max(p[0] for p in pts)                   # 뒷전
        self._lo = lo
        up = pts[:i0 + 1][::-1]                             # LE → TE 윗면
        self._upx, self._upz = [p[0] for p in up], [p[1] for p in up]
        self._lox, self._loz = [p[0] for p in lo], [p[1] for p in lo]
        self.cutsF = [float(c) for c in IF.fus_cuts(g)]
        self.xLEf = self.wx0 - self.WING_CLR                # 페어링 앞면 (날개 앞전 앞 0.5)
        self.xTEf = self.wx1 + self.WING_CLR
        self.zH = self.lower(self.xLEf, self.WING_CLR)            # 등 페어링 높이 = 날개 앞전 높이 (계단 없이 앞전으로 흘러듦)
        f100 = g.fus_at(self.XN)
        self._n_end = (f100.w, f100.zb, f100.rc)

    # ---- 날개 아랫면 ----
    def lower(self, x, off=0.0):
        """날개(y=0) 아랫면을 법선 방향으로 off 만큼 띄운 곡선의 z (x 가 날개 범위 밖이면 None)"""
        P = self._lo_off(off)
        if x < P[0][0] or x > P[-1][0]:
            return None
        return geom._interp([p[0] for p in P], [p[1] for p in P], x)

    def _lo_off(self, off):
        key = ("lo", round(off, 3))
        if key in self._cache:
            return self._cache[key]
        lo = self._lo
        out = []
        n = len(lo)
        for i in range(n):
            a, b = lo[max(0, i - 1)], lo[min(n - 1, i + 1)]
            tx, tz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(tx, tz) or 1.0
            nx, nz = tz / L, -tx / L                         # 아랫면의 바깥(아래·앞) 법선
            if i == 0:
                nx, nz = -1.0, 0.0
            out.append((lo[i][0] + nx * off, lo[i][1] + nz * off))
        # x 단조 보장
        mono = [out[0]]
        for p in out[1:]:
            if p[0] > mono[-1][0] + 1e-6:
                mono.append(p)
        mono[-1] = (lo[-1][0] + off, mono[-1][1])
        self._cache[key] = mono
        return mono

    def thk(self, x):
        """날개(y=0) 두께 (x 가 날개 밖이면 0)"""
        if x <= self.wx0 or x >= self.wx1:
            return 0.0
        return max(0.0, geom._interp(self._upx, self._upz, x) - geom._interp(self._lox, self._loz, x))

    TE_UP = 0.2         # 뒷전에서 포드 윗면이 뒷전 선보다 이만큼 위 (뾰족한 뒷전과 면이 겹치는 퇴화 접촉 방지, OML 허용 0.3 안)
    STRAKE_TE = 4.0     # 필렛은 뒷전 앞 이만큼에서 끝 (거기서 반경 RF_END × 0.25 로 줄어 있음)

    def ovl(self, x):
        """포드가 스텁 속으로 들어가는 높이 (앞전 근처 두께 × 0.35, 뒷전 마지막 8 mm 는 TE_UP 으로)"""
        if x >= self.wx1:
            return self.TE_UP
        return min(self.OVL, max(0.35 * self.thk(x), self.TE_UP * self._ss((x - (self.wx1 - 8.0)) / 8.0)))

    LE_BLEND = 8.0      # 앞전 뒤 이 길이 동안 포드 윗면을 앞전 높이에서 부드럽게 내림 (날개 앞전 속, 급경사 로프트 방지)

    def pod_top(self, x):
        """센터바디 포드 바깥 윗면 z (x 날개 구간): 날개 아랫면 + ovl, 앞전 뒤 LE_BLEND 는 앞전 높이에서 매끈하게"""
        xc = min(max(x, self.wx0), self.wx1)
        z = self.cut_z(xc, 0.0)
        if xc < self.wx0 + self.LE_BLEND:
            xe = self.wx0 + self.LE_BLEND
            ze = self.cut_z(xe, 0.0)
            zb = self.wz0 + (ze - self.wz0) * self._ss((xc - self.wx0) / self.LE_BLEND)
            z = max(z, min(zb, geom._interp(self._upx, self._upz, xc) - 0.3))
        return z

    def cut_z(self, x, inset=0.0):
        """포드 윗면 z (날개 구간, inset 만큼 안쪽 면). 항목 F: 바깥면(inset 0)은 날개 아랫면 + ovl (스텁 속),
        inset ≥ T 면 날개 아랫면에서 법선으로 inset 아래. 날개 범위 밖이면 None"""
        z = self.lower(x, inset)
        if z is None:
            return None
        return z + self.ovl(x) * max(0.0, 1.0 - inset / self.T)

    @staticmethod
    def _ss(t):
        t = min(1.0, max(0.0, t))
        return t * t * (3 - 2 * t)

    # ---- 외형 (Mugin 식) ----
    RT_W = 8.0          # 날개 아래 동체 윗모서리 반경 (새들을 넓게, 필렛이 나머지를 메움)
    RT_IN = 25.0        # 앞전 뒤 이 길이 동안 윗모서리 반경을 rc → RT_W 로

    def region(self, x, inset=0.0):
        return "front" if x <= self.xLEf + 1e-9 else "rear"

    def prof(self, x, region=None):
        """바깥 단면 (w, zt, zb, rc, rt).  rc = 아래 모서리 반경, rt = 위 모서리 반경.
        코: 타원 (접선 연속). 윗면: 코 끝 → XT 타원으로 올라 날개 앞전까지 수평(zH) = 등 페어링 (region 'front').
        날개 구간 (region 'rear', 앞전 뒤): 윗면 = 날개 아랫면 − 0.5 (새들), 위 모서리 반경 RT_W.
        뒷전 뒤 40 mm: 원래 꼬리콘 높이·반경으로 매끈하게."""
        g = self.g
        x = min(max(x, 0.0), float(self.F.L))
        region = region or self.region(x)
        f = g.fus_at(x)
        w, zt, zb, rc = f.w, f.zt, f.zb, f.rc
        z0 = float(self.F.st[0].zt)                          # 코 끝 높이 (-5)
        if x < self.XN:                                      # 코 (옆·바닥·폭): 타원 사분원, 끝에서 기울기 0
            e = math.sqrt(max(0.0, 1 - (1 - x / self.XN) ** 2))
            wN, zbN, rcN = self._n_end
            w = wN * e
            zb = z0 + (zbN - z0) * e
        rt = None
        if region == "front":
            if x < self.XT:
                zt = z0 + (self.zH - z0) * math.sqrt(max(0.0, 1 - (1 - x / self.XT) ** 2))
            else:
                zt = self.zH
        else:
            if x <= self.wx1:
                zt = self.pod_top(x)
                rt = rc + (self.RT_W - rc) * self._ss((x - self.xLEf) / self.RT_IN)
            elif x <= self.wx1 + 40:
                zte = self.cut_z(self.wx1, 0.0)
                s_ = self._ss((x - self.wx1) / 40.0)
                zt = zte * (1 - s_) + f.zt * s_
        hh = (zt - zb) / 2
        if x < self.XN:
            full = min(w, hh)
            rc = full + (min(self._n_end[2], full) - full) * self._ss(x / self.XN) if full > 0 else 0.0
        rc = min(rc, w, hh)
        if rt is None:
            rt = rc
            if region == "rear" and x > self.wx1:              # 뒷전 뒤 LT 동안 RT_W → rc
                rt = self.RT_W + (rc - self.RT_W) * self._ss((x - self.wx1) / self.RT_OUT)
        rt = min(rt, w, hh)
        return w, zt, zb, rc, rt

    # ---- 단면 ----
    def sec2(self, x, inset=0.0, region=None):
        """(w, zt, zb, r_bottom, r_top) — inset 만큼 안쪽"""
        w, zt, zb, rc, rt = self.prof(x, region)
        w, zt, zb = w - inset, zt - inset, zb + inset
        hh = (zt - zb) / 2
        return w, zt, zb, max(0.8, min(rc - inset, w, hh)), max(0.8, min(rt - inset, w, hh))

    def sec(self, x, inset=0.0, region=None):
        """(w, zt, zb, r) — r 는 위 모서리 반경 (윗면 관련 계산용; 아래는 bot_z 가 sec2 사용)"""
        w, zt, zb, rb, rt = self.sec2(x, inset, region)
        return w, zt, zb, rt

    def pts(self, x, inset=0.0, n=96, region=None):
        w, zt, zb, rb, rt = self.sec2(x, inset, region)
        q = math.pi / 2
        lzt = (zt - rt)          # 옆벽 위끝 z
        lzb = (zb + rb)          # 옆벽 아래끝 z
        segs = [
            (max(0.0, lzt - (lzt + lzb) / 2), lambda t: (w, (lzt + lzb) / 2 + t * (lzt - (lzt + lzb) / 2))),
            (q * rt, lambda t: (w - rt + rt * math.cos(t * q), lzt + rt * math.sin(t * q))),
            (2 * (w - rt), lambda t: (w - rt - 2 * (w - rt) * t, zt)),
            (q * rt, lambda t: (-(w - rt) - rt * math.sin(t * q), lzt + rt * math.cos(t * q))),
            (max(0.0, lzt - lzb), lambda t: (-w, lzt - (lzt - lzb) * t)),
            (q * rb, lambda t: (-(w - rb) - rb * math.cos(t * q), lzb - rb * math.sin(t * q))),
            (2 * (w - rb), lambda t: (-(w - rb) + 2 * (w - rb) * t, zb)),
            (q * rb, lambda t: ((w - rb) + rb * math.sin(t * q), lzb - rb * math.cos(t * q))),
            (max(0.0, (lzt + lzb) / 2 - lzb), lambda t: (w, lzb + t * ((lzt + lzb) / 2 - lzb))),
        ]
        P = sum(s_[0] for s_ in segs)
        out = []
        for i in range(n):
            s_ = P * i / n
            y = z = None
            for L, fn in segs:
                if L > 1e-9 and s_ <= L + 1e-12:
                    y, z = fn(s_ / L)
                    break
                s_ -= L
            if y is None:
                y, z = w, (lzt + lzb) / 2
            out.append(Vector(x, y, z))
        return out

    def wire(self, x, inset=0.0, region=None):
        return Wire([Edge.make_spline(self.pts(x, inset, region=region), periodic=True)])

    def top_z(self, x, y, inset=0.0):
        w, zt, zb, r = self.sec(x, inset)
        a = abs(y)
        if a <= w - r:
            z = zt
        else:
            d = min(a - (w - r), r)
            z = zt - r + math.sqrt(max(0.0, r * r - d * d))
        c = self.cut_z(x, inset)
        return min(z, c) if c is not None else z

    def bot_z(self, x, y, inset=0.0):
        w, zt, zb, r, _rt = self.sec2(x, inset)
        a = abs(y)
        if a <= w - r:
            return zb
        d = min(a - (w - r), r)
        return zb + r - math.sqrt(max(0.0, r * r - d * d))

    def arc_normal(self, x, y, inset):
        """윗면 모서리 원호 위 점(y 기준)과 바깥 법선 (y,z). 원호 중심은 inset 과 무관 (동심)."""
        w, zt, zb, r = self.sec(x, inset)
        yc, zc = w - r, zt - r
        s = 1 if y >= 0 else -1
        a = abs(y)
        if a <= yc:
            return Vector(x, y, zt), Vector(0, 0, 1)
        sn = min(1.0, (a - yc) / r)
        cs = math.sqrt(1 - sn * sn)
        return Vector(x, s * (yc + r * sn), zc + r * cs), Vector(0, s * sn, cs)

    # ---- 로프트 ----
    def _grid(self):
        """전역 로프트 단면 위치 (모든 바디가 같은 단면을 써야 안·밖 로프트 차집합이 안정적 — 다르면 OCC 불리언이 틀림)"""
        if "grid" in self._cache:
            return self._cache["grid"]
        L = float(self.F.L)
        xs = {float(s.x) for s in self.F.st}
        xs.update(self.cutsF)
        xs.update((0.5, 1, 2, 3.5, 5, 7, 9.5, 12, 15, 20, 26, 33, 41, 50, 60, 72, 86))
        k = 0
        while k * 12.0 < L:
            xs.add(k * 12.0)
            k += 1
        dense = [(self.xLEf - 24, self.xLEf + 30, 3.0), (self.wx1 - 50, self.wx1 + 45, 5.0), (self.xLEf + 30, self.wx1 - 50, 8.0)]
        for d0, d1, st in dense:
            k = 0
            while d0 + k * st <= d1:
                xs.add(round(d0 + k * st, 3))
                k += 1
        xs.update((self.xLEf, self.wx1, self.xTEf))
        xs = sorted(x for x in xs if 0 < x < L)
        out = [xs[0]]
        for x in xs[1:]:
            if x - out[-1] >= 1.5:
                out.append(x)
        self._cache["grid"] = out
        return out

    def _xs(self, xa, xb, step=12.0):
        return [xa] + [x for x in self._grid() if xa + 0.75 < x < xb - 0.75] + [xb]

    def body(self, inset, xa, xb, fillet=True):
        """동체 겉면을 inset 만큼 안쪽으로 줄인 솔리드, x xa..xb (xa <= 0 이면 코 끝 꼭지점). fillet=False: 날개 뿌리 필렛 없이"""
        key = (round(inset, 3), round(xa, 3), round(xb, 3), fillet)
        if key in self._cache:
            return self._cache[key]
        if xa <= 0:
            # 코 끝: 꼭지점 로프트는 메시 균열 → x = NOSE_X0 (+inset) 의 아주 작은 평면 마개 (Ø ≈ 3, 타원 코라 눈에 안 띔)
            xt = NOSE_X0 + max(0.0, inset)
            xs = [xt] + [x for x in self._xs(0.0, xb) if x > xt + 0.4]
        else:
            xs = self._xs(xa, xb)
        # 등 페어링(앞) / 날개 새들(뒤) 은 x = xLEf 에서 나눠 따로 로프트 (같은 단면을 공유, 윗면 기울기만 꺾임 —
        # 한 로프트로 하면 꺾인 곳에서 스플라인이 출렁임)
        xsp = self.xLEf
        if xs[0] < xsp - 0.3 and xs[-1] > xsp + 0.3:
            fr = ([x for x in xs if x < xsp - 0.75] or [xs[0]]) + [xsp]
            rr = [xsp] + ([x for x in xs if x > xsp + 0.75] or [xs[-1]])
            wj = self.wire(xsp, inset, "front")                # 이음 단면 와이어 하나를 두 로프트가 같이 씀
            a = Solid.make_loft([self.wire(x, inset, "front") for x in fr[:-1]] + [wj], ruled=False)
            b = Solid.make_loft([wj] + [self.wire(x, inset, "rear") for x in rr[1:]], ruled=False)
            s = join_lofts(a, b, xsp)
        else:
            reg = "front" if xs[-1] <= xsp + 0.3 else "rear"
            s = Solid.make_loft([self.wire(x, inset, reg) for x in xs], ruled=False)
        # 날개 뿌리 필렛 (좌우)
        xs0, xs1 = self.wx0 + 1.0 + inset, self.wx1 - self.STRAKE_TE - inset
        if fillet and xa < xs1 and xb > xs0 and inset <= self.T + 0.15:     # 더 깊은 안쪽 바디(내부 파트용)는 필렛 없이 (필렛 속은 빈 공간)
            s0 = s
            for d in (0.0, 0.02, 0.05, 0.1, -0.03):             # OCC 가 특정 간격에서 틀린 솔리드를 내면 필렛을 아주 조금 바꿔 다시
                s = s0
                for sr in self.strake(inset + d, max(xa, xs0), min(xb, xs1)):
                    s = fuse(s, sr, mirror_y(sr))
                if s.is_valid and len(s.solids()) == 1 and _closed_mesh(s)[0] == 0:
                    break
            else:
                CUT_WARN.append(f"필렛 합치기 실패 (메시 열림/무효) inset {inset} x {xa:.0f}–{xb:.0f}")
        s = largest(s) if len(s.solids()) > 1 else s
        self._cache[key] = s
        return s

    # ---- 날개 뿌리 필렛 ----
    def rf(self, x):
        return self.RF_END + (self.RF_MAX - self.RF_END) * self._ss((x - self.wx0) / 45.0) * self._ss((self.wx1 - x) / 70.0)

    @staticmethod
    def _pod_y(sec_, z):
        w, zt, zb, r = sec_
        if z > zt - r:
            dz = min(z - (zt - r), r)
            return (w - r) + math.sqrt(max(0.0, r * r - dz * dz))
        if z < zb + r:
            dz = min((zb + r) - z, r)
            return (w - r) + math.sqrt(max(0.0, r * r - dz * dz))
        return w

    LF, LT = 0.0, 0.0            # 필렛은 날개 앞전~뒷전 구간만 (앞·뒤로 늘리면 불리언 실패)
    RT_OUT = 55.0                # 뒷전 뒤 이 길이 동안 동체 윗모서리 반경 RT_W → 원래 rc

    def s_rf(self, x):
        """필렛 반경: 앞전 앞 LF 에서 0 → 앞전 RF_END → 가운데 RF_MAX → 뒷전 RF_END → 뒷전 뒤 LT 에서 0"""
        if x < self.wx0 + 1.0:
            return self.RF_END
        xe = self.wx1 - self.STRAKE_TE
        m = 0.5                  # 1/4 까지 줄이면 안쪽(inset T) 필렛 로프트가 무효 → 1/2
        if x > xe:
            return self.RF_END * m
        # 항목 F: 앞전 뒤 15 mm · 끝 앞 25 mm 동안 반경을 절반까지 줄여 필렛 끝면이 작게
        return self.rf(x) * (m + (1 - m) * self._ss((x - self.wx0 - 1.0) / 15.0)) * (m + (1 - m) * self._ss((xe - x) / 25.0))

    def s_level(self, x, inset):
        """필렛 윗면 높이: 날개 구간 = 날개 아랫면 −0.5, 앞: 앞전 높이 유지, 뒤: 동체 모서리 속으로 내려감"""
        if x < self.wx0 + 1.0:
            return self.cut_z(self.wx0 + 1.0, 0.0) - inset
        if x > self.wx1:
            r = self.sec(x, 0.0)[3]
            return self.cut_z(self.wx1, 0.0) - (0.75 * r + 0.5) * self._ss((x - self.wx1) / self.LT) - inset
        return self.cut_z(x, inset)

    def strake_pts(self, x, inset):
        """오른쪽 필렛 단면 (점 20개). 동체 옆면에서 날개 아랫면(또는 앞·뒤 연장부 윗면)까지 오목 원호."""
        so = self.sec(x, 0.0)
        si = self.sec(x, inset)
        zc0 = self.s_level(x, 0.0)
        zc = self.s_level(x, inset)
        Rf = self.s_rf(x)
        # 항목 F: 바깥 원호 끝이 날개 아랫면 + ov/2 (스텁 속) 에 오도록 원 중심을 내림 → 필렛이 날개에 틈 없이 ~14° 로 붙음
        xo = min(max(x, self.wx0 + 1.0), self.wx1)
        ov = self.ovl(xo)
        zlo = zc0 - ov                           # 날개 아랫면
        Cz = zlo + 0.5 * ov - 0.97 * Rf
        yw0 = self._pod_y(so, Cz)
        Cy = yw0 + Rf - 0.6                      # 원호 시작을 동체 벽 0.6 안쪽에 (접선 접촉은 불리언 실패)
        R = Rf + inset
        if inset <= 1e-9:
            se = 0.97
            ztop = zlo + 0.25 * ov               # 날개 속 (포드 윗면 zlo + ov 와 다른 높이 — 같으면 불리언이 접면에서 실패)
        else:
            lip = min(1.2, 0.12 * Rf + 0.1)
            se = min(0.97, max(0.2, (zc - lip - Cz) / R))
            ztop = zc - 0.5
        fe = math.asin(se)
        pts = []
        zbot = Cz - 3.0
        for k in range(8):                       # 동체 안쪽 경계 (외피 안쪽 1.5): 위 → 아래
            z = ztop + (zbot - ztop) * k / 7
            y = self._pod_y(si, min(z, si[1] - 0.01)) - 1.5
            if z > si[1]:
                y = si[0] - si[3] - 1.5
            pts.append((y, z))
        for k in range(11):                      # 오목 원호 (벽 → 날개)
            f = fe * k / 10
            pts.append((Cy - R * math.cos(f), Cz + R * math.sin(f)))
        pts.append((pts[-1][0], ztop))
        return [Vector(x, y, z) for y, z in pts]

    def strake_wire(self, x, inset):
        """필렛 단면 와이어: 안쪽 경계 스플라인 + 선 + 오목 원호 스플라인 + 립 선 + 윗선 (모서리 5개 → 로프트 면 5개)"""
        P = self.strake_pts(x, inset)
        inn, arc, top = P[:8], P[8:19], P[19]
        if inset <= 1e-9:            # 항목 F 바깥 필렛: 원호 끝(날개 속) → 안쪽 경계 위끝 (모서리 4개)
            es = [Edge.make_spline(inn), Edge.make_line(inn[-1], arc[0]), Edge.make_spline(arc), Edge.make_line(arc[-1], inn[0])]
        else:
            es = [Edge.make_spline(inn), Edge.make_line(inn[-1], arc[0]), Edge.make_spline(arc),
                  Edge.make_line(arc[-1], top), Edge.make_line(top, inn[0])]
        return Wire(es)

    def strake(self, inset, x0, x1):
        """필렛 솔리드 목록 (앞 연장 / 날개 구간 / 뒤 연장 을 따로 로프트 — 한 번에 하면 동체와 합칠 때 불리언 실패)"""
        brk = [x0] + [v for v in (self.wx0 + 1.0, self.wx1) if x0 + 2 < v < x1 - 2] + [x1]
        out = []
        for a, b in zip(brk[:-1], brk[1:]):
            n = max(2, int(math.ceil((b - a) / 12.0)) + 1)
            xs = [a + (b - a) * i / (n - 1) for i in range(n)]
            try:
                out.append(Solid.make_loft([self.strake_wire(x, inset) for x in xs], ruled=False))
            except Exception as e:  # noqa: BLE001
                CUT_WARN.append(f"필렛 로프트 실패 inset {inset} x {a:.0f}–{b:.0f}: {e}")
        return out

    def wing_tool(self, inset):
        """날개(y=0 단면)를 위로 쓸어 올린 영역 — 아랫면에서 (0.5 + inset) 아래부터 위 전부"""
        key = ("tool", round(inset, 3))
        if key in self._cache:
            return self._cache[key]
        P = self._lo_off(self.WING_CLR + inset)
        top = 400.0
        cv = [Vector(px, -160, pz) for px, pz in P]
        a, b = Vector(P[0][0], -160, top), Vector(P[-1][0], -160, top)
        f = Face(Wire([Edge.make_line(a, cv[0]), Edge.make_spline(cv), Edge.make_line(cv[-1], b), Edge.make_line(b, a)]))
        t = Solid.extrude(f, Vector(0, 320, 0))
        self._cache[key] = t
        return t

    SKIN_PADS = ((1.0, 1.0), (0.5, 0.5), (1.5, 1.2), (0.7, 1.7), (2.0, 2.0))

    def skin(self, a, b, xa, xb, fillet=True, extra_outer=None, extra_inner=None, depth=0):
        """겉면에서 a ~ b 깊이 사이의 껍질 (x xa..xb). 안쪽 바디 x 범위를 몇 가지로 바꿔 가며 OCC cut 이 조용히 실패
        (결과 = 바깥 그대로) 하는 경우를 피함. extra_outer/extra_inner: 함께 합칠 솔리드 (센터바디 스텁 · 속)"""
        o = self.body(a, xa, xb, fillet)
        if extra_outer is not None:
            o = fuse(o, extra_outer)
        r = None
        for da, db in self.SKIN_PADS:
            i = self.body(b, xa - da if xa > 0 else 0.0, xb + db, fillet)
            if extra_inner is not None:
                i = fuse(i, extra_inner)
            r = cut(o, i)
            if len(r.solids()) > 1:                  # 접선 근처 부피 0 조각 버림
                big = largest(r)
                if big.volume > 0.995 * r.volume:
                    r = big
            if r.is_valid and r.volume < 0.6 * o.volume and _closed_mesh(r)[0] == 0:
                return r
        if xb - xa > 40 and depth < 2:               # 마지막 수단: 반으로 나눠 따로 깎고 합침
            xm = round((xa + xb) / 2, 1)
            r = fuse(self.skin(a, b, xa, xm, fillet, depth=depth + 1), self.skin(a, b, xm, xb, fillet, depth=depth + 1))
            if extra_outer is None and r.is_valid and r.volume < 0.6 * o.volume:
                return r
        CUT_WARN.append(f"껍질 cut 실패 (모든 안쪽 범위) inset {a}–{b} x {xa:.0f}–{xb:.0f}")
        return r

    def band(self, a, b, xa, xb, fillet=True):
        """겉면에서 a ~ b 깊이 사이의 띠 (x xa..xb)"""
        return self.skin(a, b, xa, xb, fillet)

    # ---- 날개 뿌리 스텁 (항목 F) ----
    def stub_wire(self, y, d):
        """y 단면 날개(SD7062)를 d 만큼 안으로 줄인 닫힌 Wire (shapely buffer)"""
        from shapely.geometry import Polygon
        P_ = Polygon(self.g.wing_section_xz(y)).buffer(0)
        Q = P_.buffer(-d, join_style=2, mitre_limit=10).simplify(0.02)
        if Q.geom_type != "Polygon":
            Q = max(Q.geoms, key=lambda q: q.area)
        c = list(Q.exterior.coords)[:-1]
        i = max(range(len(c)), key=lambda k: c[k][0])
        c = c[i:] + c[:i]
        if c[1][1] < c[-1][1]:
            c = [c[0]] + c[1:][::-1]
        return cl.section_wire([Vector(x, y, z) for x, z in c] + [Vector(c[0][0], y, c[0][1])])

    def stub(self, ya, yb):
        """날개 스텁 겉형 (cadlib.wing_station — 날개 모듈과 같은 OML)"""
        key = ("stub", round(ya, 3), round(yb, 3))
        if key not in self._cache:
            self._cache[key] = cl.wing_segment(self.g, ya, yb)
        return self._cache[key]

    def stub_cavity(self, ya, yb, d):
        key = ("stubcav", round(ya, 3), round(yb, 3), round(d, 3))
        if key not in self._cache:
            self._cache[key] = Solid.make_loft([self.stub_wire(ya, d), self.stub_wire(yb, d)], ruled=True)
        return self._cache[key]

    # ---- 해치 윤곽 ----
    def hw(self, x):
        return max(4.0, self.g.fus_at(x).w - 6.0)

    def outline_prism(self, d, xa, xb, z0=0.0, z1=150.0, step=4.0):
        n = max(8, int(math.ceil((xb - xa) / step)))
        xs = [xa + (xb - xa) * i / n for i in range(n + 1)]
        up = [Vector(x, self.hw(x) + d, z0) for x in xs]
        lo = [Vector(x, -(self.hw(x) + d), z0) for x in reversed(xs)]
        f = Face(Wire.make_polygon(up + lo, close=True))
        return Solid.extrude(f, Vector(0, 0, z1 - z0))


def rrect_prism(x0, x1, w, zt, zb, r):
    """정확한 둥근 사각형(YZ) 프리즘 x0..x1"""
    f = RectangleRounded(2 * w, zt - zb, r).faces()[0]
    pl = Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    f = pl.location * Pos(0, (zt + zb) / 2, 0) * f
    return Solid.extrude(f, Vector(x1 - x0, 0, 0))



# ====================================================================== 공유 상수 · 인터페이스
class Ctx(dict):
    """make_ctx 결과 — 모듈들이 같이 쓰는 값. ctx.get("a b c") → (a, b, c)"""

    def get(self, names, default=None):
        ks = names.split()
        if len(ks) == 1:
            return dict.get(self, ks[0], default)
        return tuple(self[k] for k in ks)

    def __getattr__(self, k):
        try:
            return self[k]
        except KeyError as e:
            raise AttributeError(k) from e


def make_ctx(g=None, verbose=True):
    """외피·해치·내부 파트가 같이 쓰는 값: 분할면 이음 (금지영역 keepout), 바닥 나사 패드, 해치 자석, 방화벽 볼트 자리,
    기어 프레임 x · 롱저론"""
    g = g or geom.load()
    t_start = time.time()
    fz = Fus(g)
    F, K, W, P = g.fus, g.K, g.wing, g.payload
    T = fz.T
    L = float(F.L)
    cutsF = list(fz.cutsF)                     # 항목 F: iface_wing_fus.fus_cuts (센터바디 앞·뒤)
    xc0, xc1 = IF.centre_x(g)
    SF = IF.STUB_FACE_Y
    hx1, hx2 = float(K.hatch.x1), float(K.hatch.x2)
    sad = K.sad
    zSad = float(F.zSad)
    zPl = float(sad.zPl)                       # 보강판 윗면 (= zSad − tF)
    fw = K.fw
    gear = K.gear

    def log(msg):
        if verbose:
            print(f"  [{time.time() - t_start:6.1f}s] {msg}", flush=True)

    # ------------------------------------------------------------ 공통: 위쪽 비움(해치 자리) — 새들판은 항목 F 로 없어짐
    def top_clear(x, grow=0.0):
        """x 위치 내부 링 부품이 해치 칼선/립과 겹치지 않게 지울 영역"""
        if hx1 - 12 <= x <= hx2 + 12:
            h = fz.hw(min(max(x, hx1), hx2)) + 4.5 - grow
            zs = fz.top_z(x, h, T) - 3.0
            return box(x - 30, x + 30, -h, h, zs + grow, 200)
        return None

    # ------------------------------------------------------------ 분할면 이음: 외피 일체 플랜지 + M3 나사 (접착 없음)
    # 앞 조각(A, x ≤ c): 링 x c−4..c + 나사 보스 Ø12 x c−6..c (Ø3.5 + 앞면 카운터보어 Ø6×3.2) + 핀 소켓 Ø4.3×4.5
    # 뒤 조각(B, x ≥ c): 링 x c..c+3 (깊이 4.5) + 인서트 보스 Ø12 x c..c+8 (Ø4.2×6.7, 맞댐면에서 압입) + 출력 핀 Ø4×4
    # 나사 3개 = 좌우 옆 가운데 + 바닥 가운데, 핀 2개 = 아래 모서리 45°. 위(해치·새들)는 비움 → U 자 링.
    J_RING, J_BOSS_D, J_PIN_D, J_IN = 6.0, 12.0, 10.0, T + 5.0
    JA_T, JB_T, JA_BOSS, JB_BOSS = 4.0, 3.0, 6.0, 8.0
    PIN_D, PIN_L, SOCK_D, SOCK_L = 4.0, 4.0, 4.3, 4.5

    J_ZTOP = min(fz.lower(fz.wx0 + 10.0 + 5.0 * i) for i in range(int((fz.wx1 - fz.wx0 - 20.0) / 5.0))) - T - 4.0

    def joint_pts(c):
        w, zt, zb, rb, rt = fz.sec2(c, J_IN)
        zmid = ((zt - rt) + (zb + rb)) / 2
        scr = [(w, zmid), (-w, zmid), (0.0, zb)]
        q = math.sqrt(0.5)
        pins = [(s * ((w - rb) + rb * q), (zb + rb) - rb * q) for s in (1, -1)]
        return scr, pins

    def joint_top_cut(c, grow=0.0):
        return top_clear(c, grow)

    def joint_body(c, side, grow=0.0):
        """이음 덩어리 (구멍 전). side 'A' (앞 조각 뒤끝) / 'B' (뒤 조각 앞끝)"""
        scr, pins = joint_pts(c)
        if side == "A":
            x0r, x1r = c - JA_T - grow, c + grow
            sh = [fz.band(T * 0.5, T + J_RING + grow, x0r, x1r, False)]
            for (y, z) in scr:
                sh.append(cyl((c - JA_BOSS - grow, y, z), (1, 0, 0), JA_BOSS + 2 * grow, J_BOSS_D + 2 * grow))
            for (y, z) in pins:
                sh.append(cyl((c - JA_BOSS - grow, y, z), (1, 0, 0), JA_BOSS + 2 * grow, J_PIN_D + 2 * grow))
            xa_, xb_ = c - JA_BOSS - 1 - grow, c + grow
        else:
            sh = [fz.band(T * 0.5, T + 4.5 + grow, c - grow, c + JB_T + grow, False)]     # 깊이 4.5 (출력 시 오버행 ≤ 4)
            for (y, z) in scr:
                sh.append(cyl((c - grow, y, z), (1, 0, 0), JB_BOSS + 2 * grow, J_BOSS_D + 2 * grow))
                tip = Solid.make_cone(J_BOSS_D / 2 + grow, 1.0, 5.0 + grow,
                                      Plane(origin=Vector(c + JB_BOSS - 0.01, y, z), z_dir=Vector(1, 0, 0)))
                sh.append(tip)
            for (y, z) in pins:
                sh.append(cyl((c - grow, y, z), (1, 0, 0), 4.0 + 2 * grow, J_PIN_D + 2 * grow))
                sh.append(Solid.make_cone(J_PIN_D / 2 + grow, 1.0, 4.0 + grow,
                                          Plane(origin=Vector(c + 3.99, y, z), z_dir=Vector(1, 0, 0))))
            xa_, xb_ = c - grow, c + JB_BOSS + 6 + grow
        # 링(띠)은 이미 겉면 안쪽 — 보스만 겉면(T/2)으로 자름 (같은 로프트 면끼리 common 은 OCC 가 실패)
        nr = 1
        bos = common(fuse(None, *sh[nr:]), fz.body(T * 0.5, xa_ - 1, xb_ + 1, False))
        J = fuse(fuse(None, *sh[:nr]), bos)
        tc = joint_top_cut(c, grow)
        J = cut(J, tc) if tc is not None else J
        if min(abs(c - xc0), abs(c - xc1)) < 1e-6:     # 센터바디 앞·뒤 이음: 링 윗부분 (날개 스텁 앞전·뒷전 곁) 비움 → U 자 링
            J = cut(J, box(c - 20, c + 20, -200, 200, J_ZTOP, 300))   # (스텁 곡면과 겹치면 OCC fuse 가 실패)
        if side == "B" and grow == 0.0:          # 출력 핀 (앞으로 PIN_L, 끝 0.6 챔퍼)
            for (y, z) in pins:
                pn = fuse(cyl((c - PIN_L + 0.6, y, z), (1, 0, 0), PIN_L - 0.6 + 0.3, PIN_D),
                          Solid.make_cone(PIN_D / 2 - 0.6, PIN_D / 2, 0.6, Plane(origin=Vector(c - PIN_L, y, z), z_dir=Vector(1, 0, 0))))
                J = fuse(J, pn)
        return J

    def joint_holes(S, c, side, hwl, ins):
        scr, pins = joint_pts(c)
        if side == "A":
            for (y, z) in scr:
                S = cut(S, cl.clearance_hole((c - JA_BOSS, y, z), (1, 0, 0), length=JA_BOSS, counterbore=True, log=hwl,
                                             label="M3×8 분할면 이음 (머리 앞면 카운터보어)"))
            for (y, z) in pins:
                S = cut(S, cyl((c + 0.5, y, z), (-1, 0, 0), SOCK_L + 0.5, SOCK_D))
                hwl.add("bore", (c, y, z), (-1, 0, 0), label="이음 핀 소켓 Ø4.3×4.5", d=SOCK_D, length=SOCK_L)
        else:
            for (y, z) in scr:
                S = cut(S, cl.insert_hole((c, y, z), (1, 0, 0), log=hwl, label="M3 인서트 분할면 이음"))
                S = cut(S, cyl((c + cl.INSERT_DEPTH - 0.1, y, z), (1, 0, 0), 4.0, cl.SCREW_D))
                ins.append(((c, y, z), (1, 0, 0)))
        return S

    keepout = None
    for c in cutsF:
        for sd in ("A", "B"):
            k = joint_body(c, sd, 0.4)
            keepout = k if keepout is None else fuse(keepout, k)
    log("이음 금지영역")

    # ------------------------------------------------------------ 바닥 나사 패드 (외피 안쪽 두께 4.4 → 아래에서 머리 카운터보어 Ø6×3.2)
    PAD_T, PAD_D = 4.4, 12.0

    def floor_pad(x, y):
        zp = max(fz.bot_z(x + dx, y + dy) for dx in (-3.5, 0, 3.5) for dy in (-3.5, 0, 3.5)) + PAD_T
        zs = fz.bot_z(x, y)
        pad = common(cyl((x, y, zs - 3), (0, 0, 1), zp - zs + 3, PAD_D), fz.body(T * 0.5, x - 8, x + 8, False))
        return pad, zs, zp

    bat_tray = battery_tray(g)                     # rev3: geom 에서 (옛 고정값 115/265, 513/603 폐기)
    tray_scr_x = list(bat_tray["screws_x"])
    fc_col = fc_columns(g)                         # FC 판 기둥 4 (합친 중앙 조각 바닥)
    hatch_rev3 = hatch_span(g)                     # rev3 해치 x 구간 · 나사 (자석 대신) — 동체 담당이 mags/MG 대신 쓸 것
    hatch_scr = hatch_screws(g)
    fw_pat = firewall_pattern(g)
    floor_scr = [(x, 0.0) for x in tray_scr_x] + fc_col
    FP = {p: floor_pad(*p) for p in floor_scr}
    log("바닥 패드")

    # ------------------------------------------------------------ 해치 관련 공통
    xs_h = round((hx1 + hx2) / 2)                 # 해치 분할
    xm_a = xs_h - 14.0                             # 앞 해치(a) 뒤쪽 자석 (해치 2장이 따로 열림 → 접착·다월 없음)
    xm_f = hx1 + 14.0                              # 앞 해치(a) 앞쪽 자석 (예전 걸쇠 혀 대신 — 돌출 없는 턱 위에 얹힘)
    mags = ([(xm_f, s) for s in (1, -1)] + [(float(K.hatch.xm), s) for s in (1, -1)] + [(float(K.hatch.xr), s) for s in (1, -1)]
            + [(xm_a, s) for s in (1, -1)])
    MAG_D, MAG_H = 6.2, 3.2                        # Ø6×3 N52 + 0.2 / 깊이
    PAD_IN = 4.0                                   # 해치 패드 깊이 (외피 안쪽에서)

    def mag_geom(xm, s):
        h = fz.hw(xm)
        ym = s * (h - 5.0)
        p_h, n = fz.arc_normal(xm, ym, T + PAD_IN)          # 해치 패드 아랫면 점
        p_f, _ = fz.arc_normal(xm, ym, T + PAD_IN + 0.1)    # 동체 패드 윗면 점
        ylo, yhi = (h - 11.0, h - 0.6) if s > 0 else (-(h - 0.6), -(h - 11.0))      # 해치 윤곽(−0.3)과 면이 겹치지 않게
        hatch_pad = common(fz.band(T * 0.5, T + PAD_IN, xm - 6, xm + 6), box(xm - 6, xm + 6, ylo, yhi, 0, 200))
        hatch_pocket = cyl(p_h - n * 0.35, n, MAG_H + 0.35, MAG_D)      # 입구 쪽으로 0.35 넘겨 자름 (곡면과 거의 겹치는 마개 → 메시 균열)
        cy0, cy1 = (h + 0.3, h + 4.0) if s > 0 else (-(h + 4.0), -(h + 0.3))
        fy0, fy1 = (h - 11.0, h + 4.0) if s > 0 else (-(h + 4.0), -(h - 11.0))
        col = common(fz.band(T * 0.5, T + PAD_IN + 4.0, xm - 7, xm + 7), box(xm - 7, xm + 7, cy0, cy1, 0, 200))
        shelf = common(fz.band(T + PAD_IN + 0.1, T + PAD_IN + 4.0, xm - 7, xm + 7), box(xm - 7, xm + 7, fy0, fy1, 0, 200))
        fus_pad = fuse(col, shelf)
        fus_pocket = cyl(p_f + n * 0.35, -n, MAG_H + 0.35, MAG_D)
        cy0c, cy1c = (h - 11.5, h + 0.05) if s > 0 else (-(h + 0.05), -(h - 11.5))
        clear = common(fz.band(T * 0.5, T + PAD_IN + 0.1, xm - 6.5, xm + 6.5), box(xm - 6.5, xm + 6.5, cy0c, cy1c, 0, 200))
        return hatch_pad, hatch_pocket, fus_pad, fus_pocket, clear, (p_h, p_f, n)

    MG = {(xm, s): mag_geom(xm, s) for xm, s in mags}
    log("자석 패드")

    # ------------------------------------------------------------ 외피 분할 조각
    sock_x0 = float(fw.x0) - float(fw.lip)              # 방화벽 턱 앞 (789)
    fw_scr_x = sock_x0 + 4.0                            # 반경 볼트 x (턱 6 의 가운데보다 약간 뒤 → 보스 벽 ≥ 1.6)
    # 반경 볼트 z: parts.js 값(40.97 / 17.03)은 방화벽 모서리 R 에 너무 가까워 인서트 벽 1.6 이 안 나옴 → 모서리 쪽에서 1.5 안으로
    _fwzc, _fwhh, _fwrc = float(fw.zc), float(fw.hh), float(fw.rc)
    _zlim = _fwhh - _fwrc + 3.6                         # 중심에서 ± 이 값 이내
    fw_scr = [(float(yy), _fwzc + max(-_zlim, min(_zlim, float(zz) - _fwzc))) for (yy, zz) in fw.scr]
    # 항목 I: 반경 볼트 머리를 외피 카운터보어에 묻음 — 외피 소켓 안쪽에 패드 (방화벽 옆면 −2.3 까지), 방화벽 옆에 뒤로 열린 홈
    FW_PAD_IN, FW_GAP, FW_PAD_H = 2.3, 0.15, 5.0
    fw_sites = []                                       # (s, z, y_겉면, y_패드안면, y_인서트입구)
    for (yy, zz) in fw_scr:
        s_ = 1 if yy > 0 else -1
        ysurf = fz._pod_y(fz.sec(fw_scr_x), zz)
        fw_sites.append((s_, zz, ysurf, float(fw.w) - FW_PAD_IN, float(fw.w) - FW_PAD_IN - FW_GAP))
    edges = [0.0] + cutsF + [L]
    shell_meta_common = {
        "construction_choice": "shell — 실제 얇은 외피 tF %.2f (2줄 벽 0.44×2), 채움 없음. 내부 립·자석 패드·소켓·날개 뿌리 필렛 일체" % T,
        "print": "코가 위 (뒤 분할면을 베드에), 서포트 없음. 립/패드 아래 오버행 ≤ 4 mm",
    }
    rods = [(float(r[0]), float(r[1])) for r in fw.rods]
    lon_d = 4.0
    frame_x = [float(a.x) - float(gear.hp.L) / 2 - 1.25 for a in gear.get("arch", [])]   # rev3.4 붐 다리: 동체 기어 없음 → []
    return Ctx({k: v for k, v in locals().items()})


# ====================================================================== 겹침 정리
def _priority(n):
    """겹칠 때 남는 쪽 (작을수록 우선). 해치 > 외피 > 방화벽 > 칼라 > 격벽·프레임 > 새들판 > 기어 > 나머지"""
    for k, key in enumerate(("fus_hatch", "fus_shell", "fus_firewall", "fus_gear_mount", "fus_fc", "fus_gear")):
        if n.startswith(key):
            return k
    return 9


def trim_overlaps(parts: dict, log=print, tol=0.5):
    """파트끼리 겹치는 부분을 우선순위가 낮은 파트에서 빼냄.
    조립 검사(build_all.py)에서 찾은 문제: 외피 로프트(코 구간 포함 긴 스플라인 로프트)와 칼라 · 선반 · 프레임이
    각자 다른 단면 간격으로 로프트돼 0.2–0.9 mm 겹침, 프레임 474 바깥이 외피 바깥면까지 나옴, 해치 립이 외피 두께의
    절반(T/2)에서 시작해 해치 외피와 0.44 겹침, 방화벽 턱이 꼬리 끝 소켓 멈춤턱과 겹침.
    판정: 메시 교차(manifold3d) 부피 > tol 이고 평균 두께 ≥ 0.05 (맞닿은 면의 메시 오차 제외). 메시 실패면 OCC 교차."""
    from build123d import Solid as _So
    names = list(parts)
    mesh = {}

    def M(n):
        if n not in mesh:
            try:
                mesh[n] = cl.to_manifold(parts[n].shape, 0.01)
            except Exception:
                mesh[n] = None
        return mesh[n]

    def bb_hit(a, b):
        A, B = a.bounding_box(), b.bounding_box()
        return all(tuple(A.min)[i] < tuple(B.max)[i] - 0.01 and tuple(B.min)[i] < tuple(A.max)[i] - 0.01 for i in range(3))

    done = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            if not bb_hit(parts[a].shape, parts[b].shape):
                continue
            ma, mb = M(a), M(b)
            if ma is not None and mb is not None:
                v, th = cl.mesh_overlap(ma, mb)
                if v <= tol or th < 0.05:
                    continue
            else:
                c_ = common(parts[a].shape, parts[b].shape)
                v, th = (c_.volume if c_ is not None else 0.0), None
                if v <= tol:
                    continue
            win, lose = (a, b) if _priority(a) <= _priority(b) else (b, a)
            # 잘라낸 결과의 STL 이 열리면 (OCC 가 얇은 조각을 남김) 퍼지 cut → 역할 바꾸기 순으로 시도
            for w_, l_, how in ((win, lose, "cut"), (win, lose, "fuzzy"), (lose, win, "cut")):
                sh = parts[l_].shape
                r_ = largest(cut(sh, parts[w_].shape)) if how == "cut" else _fuzzy_cut(sh, parts[w_].shape, 1e-3)
                if r_ is not None and r_.is_valid and len(r_.solids()) == 1 and _closed_mesh(r_)[0] == 0:
                    win, lose = w_, l_
                    break
            else:
                log(f"겹침 정리 건너뜀 (잘라내면 메시가 열림): {a} × {b} {v:.1f} mm³")
                continue
            P = parts[lose]
            v0 = P.shape.volume
            P.shape = r_
            mesh.pop(lose, None)
            P.meta.setdefault("trimmed_by", []).append(f"{win} ({v:.1f} mm³)")
            done.append((lose, win, round(v, 1), round(v0 - P.shape.volume, 1)))
            log(f"겹침 정리: {lose} − {win}  (겹침 {v:.1f} mm³, 줄어든 부피 {v0 - P.shape.volume:.1f})")
    return done


# ====================================================================== 검사 · 내보내기
def _closed_mesh(shape, tol=0.05):
    """STL 메시 모서리가 모두 두 삼각형에 공유되는지 → (열린 모서리 수, 전체).
    rev3.2: 절대 처짐 tol mm + ForceFaceDeflection, 복사본에서 (cadlib.mesh_tris — build123d 상대 처짐 대신, 리뷰 rev3_2 D1)."""
    import numpy as np
    v = cl.mesh_tris(shape.wrapped, tol, 0.2)
    if len(v) == 0:
        return 0, 0
    _, inv = np.unique(np.round(v.reshape(-1, 3) * 1e4).astype(np.int64), axis=0, return_inverse=True)
    tri = inv.reshape(-1, 3)
    tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
    e = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1)
    _, cnt = np.unique(e, axis=0, return_counts=True)
    return int((cnt != 2).sum()), int(len(cnt))


def _tris(shape, tol=0.5):
    """STL 경유 삼각형 목록 [[(x,y,z)*3], ...] (build123d tessellate 가 일부 면에서 실패하므로)"""
    import struct, tempfile, os
    from build123d import export_stl
    fd, fn = tempfile.mkstemp(suffix=".stl"); os.close(fd)
    try:
        export_stl(shape, fn, tolerance=tol, angular_tolerance=0.5, ascii_format=False)
        data = open(fn, "rb").read()
    finally:
        os.remove(fn)
    n = struct.unpack_from("<I", data, 80)[0]
    out = []
    for i in range(n):
        v = struct.unpack_from("<12f", data, 84 + 50 * i)
        out.append([(v[3], v[4], v[5]), (v[6], v[7], v[8]), (v[9], v[10], v[11])])
    return out


def best_rz(shape, loc, bed=cl.BED, margin=cl.MARGIN):
    lim = bed - 2 * margin
    s0 = cl.orient(shape, loc)
    best = None
    for rz in range(0, 90, 5):
        bb = (Rot(0, 0, rz) * s0).bounding_box()
        d = [bb.size.X, bb.size.Y, bb.size.Z]
        slack = min(lim - v for v in d)
        if best is None or slack > best[0]:
            best = (slack, rz, d)
        if slack >= 0 and rz == 0:
            break
    return best


def check(parts):
    rep = {}
    for n, p in parts.items():
        s = p.shape
        sols = s.solids()
        r = {"solids": len(sols), "valid": bool(s.is_valid), "volume": round(s.volume, 1)}
        slack, rz, d = best_rz(s, p.orient)
        r.update(fits=slack >= 0, rz=rz, dims=[round(v, 1) for v in d], slack=round(slack, 1))
        bad, ne = _closed_mesh(s)
        r["open_edges"] = bad
        r["inserts_wall_ok"] = all(cl.insert_wall_ok(s, pos, dr) for pos, dr in p.inserts) if p.inserts else None
        miss = []
        for it in p.hw.items:              # 기록된 구멍 축 위 점이 재료 밖인지 (구멍이 실제로 뚫렸는지)
            if it["kind"] in ("insert", "screw", "bore"):
                d = Vector(*it["dir"])
                q = Vector(*it["pos"]) + d * (1.2 if it["kind"] == "screw" else 3.0)
                if s.is_inside(q):
                    miss.append(it["pos"])
        r["holes_ok"] = not miss
        r["holes_missing"] = miss
        r["ok"] = r["solids"] == 1 and r["valid"] and r["fits"] and bad == 0 and r["inserts_wall_ok"] is not False and not miss
        rep[n] = r
    return rep


def export_all(parts, refs, rep, owned=None):
    import json
    m = json.loads(cl.MANIFEST.read_text(encoding="utf-8")) if cl.MANIFEST.exists() else {"parts": {}}
    mine = (lambda k: k.startswith("fus_")) if owned is None else (lambda k: k in owned)
    for k in [k for k in m.get("parts", {}) if mine(k)] + [k for k in m.get("refs", {}) if mine(k)]:
        cl.remove_from_manifest(k)
    out = {}
    for n, p in parts.items():
        r = rep[n]
        meta = dict(p.meta)
        meta["check"] = {k: r[k] for k in ("solids", "valid", "open_edges", "inserts_wall_ok", "holes_ok", "dims", "slack")}
        out[n] = cl.export_part(p.shape, n, p.material, orientation=p.orient, rz=r["rz"], construction=p.construction,
                                fill=p.fill, hw=p.hw, meta=meta)
    for n, (s, what) in refs.items():
        cl.export_ref(s, n, what)
    return out


# ====================================================================== 그림
def render(parts, refs, fz, out_dir=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    out_dir = Path(out_dir or (cl.OUT_DIR / "img"))
    out_dir.mkdir(parents=True, exist_ok=True)
    col = {"LW": "#d9c9a3", "PLA": "#3b82f6", "PETG": "#3b82f6", "PACF": "#374151", "REF": "#ef4444"}
    mesh = {}
    for n, p in parts.items():
        mesh[n] = (p.material, _tris(p.shape, 0.6))
    for n, (s, _) in refs.items():
        mesh[n] = ("REF", _tris(s, 0.6))

    def draw(ax, names, elev, azim, alpha_shell=0.35, explode=None):
        for n in names:
            mat, tris = mesh[n]
            if explode:
                dx, dy, dz = explode.get(n, (0, 0, 0))
                tris = [[(a + dx, b + dy, c + dz) for a, b, c in tri] for tri in tris]
            pc = Poly3DCollection(tris, facecolors=col[mat], edgecolors=col[mat], linewidths=0,
                                  alpha=alpha_shell if (mat == "LW" or n.startswith(("fus_shell", "fus_hatch"))) else 0.95, shade=True,
                                  lightsource=matplotlib.colors.LightSource(azdeg=225, altdeg=45))
            ax.add_collection3d(pc)
        ax.set_xlim(-10, 830); ax.set_ylim(-420, 420); ax.set_zlim(-420, 420)  # noqa: E702
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=elev, azim=azim)
        ax.set_axis_off()

    allp = list(mesh)
    # 1) 조립 (외피 반투명)
    fig = plt.figure(figsize=(16, 9), dpi=110)
    ax = fig.add_subplot(1, 2, 1, projection="3d"); draw(ax, allp, 22, -58); ax.set_title("조립 (외피 반투명)", fontsize=12)
    inside = [n for n in allp if not n.startswith("fus_shell") and not n.startswith("fus_hatch")]
    ax = fig.add_subplot(1, 2, 2, projection="3d"); draw(ax, inside, 28, -58); ax.set_title("내부 파트만", fontsize=12)
    for a in fig.axes:
        a.set_xlim(-10, 830); a.set_ylim(-140, 140); a.set_zlim(-140, 140); a.set_box_aspect((840, 280, 280))
    fig.tight_layout(); fig.savefig(out_dir / "fuselage_assembly.png"); plt.close(fig)

    # 2) 분해 (조각 분리)
    ex = {}
    for n in allp:
        if n.startswith("fus_shell_"):
            k = {"centre": 3, "tail": 4}.get(n.split("_")[-1], None)
            k = int(n[-1]) if k is None else k
            ex[n] = (40 * k, 0, 0)
        elif n.startswith("fus_hatch"):
            ex[n] = (40 if n.endswith("a") else 80, 0, 90)
    fig = plt.figure(figsize=(16, 7), dpi=110)
    ax = fig.add_subplot(1, 1, 1, projection="3d")
    draw(ax, [n for n in allp if n.startswith("fus_shell") or n.startswith("fus_hatch")], 18, -62, alpha_shell=0.9, explode=ex)
    ax.set_xlim(-10, 960); ax.set_ylim(-140, 140); ax.set_zlim(-140, 200); ax.set_box_aspect((970, 280, 340))
    ax.set_title("외피 5조각 (센터바디 = 날개 뿌리 스텁 일체) + 해치 2조각 (분해)", fontsize=12)
    fig.tight_layout(); fig.savefig(out_dir / "fuselage_exploded.png"); plt.close(fig)

    # 3) 측면 / 평면 투영 (윤곽 선)
    fig, axs = plt.subplots(2, 1, figsize=(16, 9), dpi=110)
    for ax, (i, j, lab) in zip(axs, [(0, 2, "측면 x–z"), (0, 1, "평면 x–y")]):
        for n in allp:
            mat, tris = mesh[n]
            for tri in tris[::1]:
                ax.fill([p[i] for p in tri], [p[j] for p in tri], color=col[mat], alpha=0.04 if mat == "LW" else 0.25, lw=0)
        ax.set_aspect("equal"); ax.set_title(lab); ax.grid(alpha=0.3)
        for c in fz.cutsF:
            ax.axvline(c, color="r", ls="--", lw=0.8)
    fig.tight_layout(); fig.savefig(out_dir / "fuselage_views.png"); plt.close(fig)

    # 4) 출력 방향 썸네일 (베드 240 상자)
    names = list(parts)
    nc = 6
    nr = math.ceil(len(names) / nc)
    fig = plt.figure(figsize=(3.2 * nc, 3.3 * nr), dpi=90)
    for k, n in enumerate(names):
        p = parts[n]
        _, rz, _ = best_rz(p.shape, p.orient)
        s = Rot(0, 0, rz) * cl.orient(p.shape, p.orient)
        bb = s.bounding_box()
        s = Pos(-(bb.min.X + bb.max.X) / 2, -(bb.min.Y + bb.max.Y) / 2, -bb.min.Z) * s
        tris = _tris(s, 0.8)
        ax = fig.add_subplot(nr, nc, k + 1, projection="3d")
        ax.add_collection3d(Poly3DCollection(tris, facecolors=col[p.material], edgecolors=col[p.material], linewidths=0, shade=True,
                                             lightsource=matplotlib.colors.LightSource(azdeg=225, altdeg=45)))
        h = 120
        for zz in (0, 240):
            ax.plot([-h, h, h, -h, -h], [-h, -h, h, h, -h], [zz] * 5, color="k", lw=0.4)
        ax.set_xlim(-h, h); ax.set_ylim(-h, h); ax.set_zlim(0, 240); ax.set_box_aspect((1, 1, 1))
        ax.view_init(20, -60); ax.set_axis_off()
        bbs = s.bounding_box().size
        ax.set_title(f"{n}\n{bbs.X:.0f}×{bbs.Y:.0f}×{bbs.Z:.0f}", fontsize=8)
    fig.tight_layout(); fig.savefig(out_dir / "fuselage_print.png"); plt.close(fig)
    return sorted(str(p) for p in out_dir.glob("fuselage_*.png"))


def _xslice(shape_or_mesh, x):
    """x = 상수 단면 → [(y, z) 다각형 목록] (manifold3d slice)"""
    import numpy as np
    M = shape_or_mesh if not hasattr(shape_or_mesh, "wrapped") else cl.to_manifold(shape_or_mesh, 0.02)
    if M is None:
        return []
    R = M.rotate([0.0, -90.0, 0.0])                  # x → z
    polys = R.slice(float(x)).to_polygons()
    out = []
    for P_ in polys:
        A = np.asarray(P_)
        out.append((A[:, 1], -A[:, 0]))              # 회전 뒤 (x', y') = (−z?, y) → 아래에서 축 확인
    return out


def render_split(parts, fz, out_dir=None):
    """out/img/fus-split_*.png — 센터바디 (항목 F), 해치 단면 (항목 I), 분해"""
    import numpy as np
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    out_dir = Path(out_dir or (cl.OUT_DIR / "img"))
    out_dir.mkdir(parents=True, exist_ok=True)
    col = {"LW": "#d9c9a3", "PLA": "#3b82f6", "REF": "#ef4444"}
    files = []

    def draw(ax, items, el, az, lim):
        for sh, c in items:
            t = np.asarray(_tris(sh, 0.25))
            ax.add_collection3d(Poly3DCollection(t, facecolors=c, edgecolors=c, linewidths=0, shade=True,
                                                 lightsource=matplotlib.colors.LightSource(azdeg=225, altdeg=45)))
        lo, hi = np.array(lim[0], float), np.array(lim[1], float)
        ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(lo[2], hi[2])  # noqa: E702
        ax.set_box_aspect(tuple(hi - lo)); ax.view_init(el, az); ax.set_proj_type("ortho"); ax.set_axis_off()  # noqa: E702

    # 1) 센터바디
    if "fus_shell_centre" in parts:
        C = parts["fus_shell_centre"].shape
        bb = C.bounding_box()
        lim = ((bb.min.X - 2, bb.min.Y - 2, bb.min.Z - 2), (bb.max.X + 2, bb.max.Y + 2, bb.max.Z + 2))
        nb = [(parts[n].shape, col["LW"]) for n in parts if n.startswith("fus_shell") and n != "fus_shell_centre"]
        fig = plt.figure(figsize=(18, 10), dpi=100)
        for k, (el, az, tt) in enumerate([(22, -55, "센터바디 (등각, 앞-오른쪽-위)"), (-28, -125, "아래-앞 (오목 필렛)"),
                                          (0, 180, "앞에서 (포드 + 날개 스텁)"), (-25, -35, "아래-뒤 (뒷전 · 혀 · 배선)")]):
            ax = fig.add_subplot(2, 2, k + 1, projection="3d")
            draw(ax, [(C, "#9fb4cf")], el, az, lim)
            ax.set_title(tt, fontsize=11)
        fig.suptitle("fus_shell_centre — 동체 가운데 + 날개 뿌리 스텁 한 몸 (항목 F, Mugin 식 블렌드)", fontsize=13)
        fig.tight_layout(); fn = out_dir / "fus-split_centre.png"; fig.savefig(fn); plt.close(fig); files.append(fn)  # noqa: E702
        # 조립 (앞·뒤 동체 조각과 함께)
        fig = plt.figure(figsize=(18, 8), dpi=100)
        L = float(fz.F.L)
        for k, (el, az, tt) in enumerate([(18, -60, "동체 조립 (등각)"), (-20, -130, "아래-앞")]):
            ax = fig.add_subplot(1, 2, k + 1, projection="3d")
            items = [(C, "#9fb4cf")] + nb + [(parts[n].shape, "#c9a86a") for n in parts if n.startswith("fus_hatch")]
            draw(ax, items, el, az, ((-5, -125, -75), (L + 5, 125, 105)))
            ax.set_title(tt, fontsize=11)
        fig.tight_layout(); fn = out_dir / "fus-split_assembly.png"; fig.savefig(fn); plt.close(fig); files.append(fn)  # noqa: E702

    # 2) 해치 단면 (플러시 확인)
    hx = [n for n in parts if n.startswith("fus_hatch")]
    if hx:
        xs_ = [float(fz.K.hatch.x1) + 14.0, 230.0, round((float(fz.K.hatch.x1) + float(fz.K.hatch.x2)) / 2), float(fz.K.hatch.xr)]
        fig, axs = plt.subplots(1, len(xs_), figsize=(5 * len(xs_), 5.2), dpi=110)
        M = {n: cl.to_manifold(parts[n].shape, 0.02) for n in parts if n.startswith(("fus_shell", "fus_hatch"))}
        for ax, x in zip(axs, xs_):
            for n, m in M.items():
                if m is None:
                    continue
                c = "#c9a86a" if n.startswith("fus_hatch") else "#6b7280"
                for (yy, zz) in _xslice(m, x):
                    ax.fill(yy, zz, color=c, alpha=0.9, lw=0)
            w, zt, zb, r = fz.sec(x)
            ax.set_xlim(-w - 3, w + 3); ax.set_ylim(zt - 22, zt + 3); ax.set_aspect("equal"); ax.grid(alpha=0.3)  # noqa: E702
            ax.set_title(f"x = {x:g}", fontsize=10)
        fig.suptitle("해치 단면 (금색 = 해치, 회색 = 외피·턱): 해치 겉면 = 동체 겉면, 턱·자석 패드는 안쪽", fontsize=12)
        fig.tight_layout(); fn = out_dir / "fus-split_hatch_section.png"; fig.savefig(fn); plt.close(fig); files.append(fn)  # noqa: E702
    return [str(f) for f in files]


def save_cache(d, parts, refs):
    """빌드 결과 BREP 캐시 (검사·그림만 다시 할 때 --reuse)"""
    import json
    from build123d import export_brep
    d.mkdir(parents=True, exist_ok=True)
    idx = {"parts": {}, "refs": {}}
    for n, p in parts.items():
        export_brep(p.shape, str(d / f"{n}.brep"))
        idx["parts"][n] = {"material": p.material, "construction": p.construction, "orient": [list(tuple(p.orient)[0]), list(tuple(p.orient)[1])],
                           "hw": p.hw.items, "meta": p.meta, "inserts": [[list(map(float, a)), list(map(float, b))] for a, b in p.inserts], "fill": p.fill}
    for n, (s, what) in refs.items():
        export_brep(s, str(d / f"{n}.brep")); idx["refs"][n] = what
    (d / "index.json").write_text(json.dumps(idx, ensure_ascii=False, default=str), encoding="utf-8")


def load_cache(d, g):
    import json
    from build123d import import_brep
    idx = json.loads((d / "index.json").read_text(encoding="utf-8"))
    parts = {}
    for n, e in idx["parts"].items():
        hw = cl.HwLog(); hw.items = e["hw"]
        o = Location(tuple(e["orient"][0]), tuple(e["orient"][1]))
        parts[n] = Part(n, _s(import_brep(str(d / f"{n}.brep"))), e["material"], e["construction"], o, hw, e["meta"],
                        [tuple(map(tuple, x)) for x in e["inserts"]], e["fill"])
    refs = {n: (import_brep(str(d / f"{n}.brep")), w) for n, w in idx["refs"].items()}
    return parts, refs, Fus(g)



# ====================================================================== OML 검사 (항목 I)
OML_ALLOW = {"fus_gear_wedge": "랜딩기어 쐐기 (기어 다리와 외피 사이, 기어의 일부)"}


def oml_check(parts, fz, tol=0.3):
    """조립 위치의 각 파트를 이론 외형과 비교: 메시 꼭짓점이 외형 밖으로 tol(0.3 mm) 넘게 나간 것을 보고.
    이론 외형 = 포드 단면 (Fus.pts, 바깥) ∪ 날개 뿌리 필렛 (Fus.strake_pts, 바깥) ∪ 날개 단면 (|y| ≤ 스텁 끝 + 혀 길이 + 1,
    혀는 중앙날개 조각 속). x 는 1 mm 칸, 꼭짓점 앞뒤 두 단면 중 가까운 쪽 거리.
    → {이름: {"n_vertices", "n_out", "max_mm", "at", "allowed"}}"""
    import numpy as np
    import shapely
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    import iface_wing_node as _L
    L = float(fz.F.L)
    wing = Polygon(fz.g.wing_section_xz(0.0)).buffer(0)
    y_wing = IF.STUB_FACE_Y + _L.LT + 1.0
    xs0, xs1 = fz.wx0 + 1.0, fz.wx1 - fz.STRAKE_TE
    polys = {}

    def sec_poly(xi):
        if xi not in polys:
            x = min(max(float(xi), 0.06), L)
            P_ = Polygon([(p.Y, p.Z) for p in fz.pts(x, 0.0, n=240)]).buffer(0)
            if xs0 <= x <= xs1:
                st = [(p.Y, p.Z) for p in fz.strake_pts(x, 0.0)]
                P_ = unary_union([P_, Polygon(st).buffer(0), Polygon([(-y, z) for y, z in st]).buffer(0)])
            polys[xi] = P_
        return polys[xi]

    out = {}
    for n, p in parts.items():
        tri = np.asarray(_tris(p.shape, 0.05), dtype=float).reshape(-1, 3)
        V = np.unique(np.round(tri, 3), axis=0)
        d = np.full(len(V), np.inf)
        xb = np.floor(V[:, 0]).astype(int)
        for xi in np.unique(xb):
            m = xb == xi
            pts = shapely.points(V[m][:, 1], V[m][:, 2])
            dd = np.minimum(shapely.distance(sec_poly(int(xi)), pts), shapely.distance(sec_poly(int(xi) + 1), pts))
            dd = np.where(V[m][:, 0] < 0, np.maximum(dd, -V[m][:, 0]), dd)
            dd = np.where(V[m][:, 0] > L, np.maximum(dd, V[m][:, 0] - L), dd)
            d[m] = dd
        wm = np.abs(V[:, 1]) <= y_wing
        if wm.any():
            dw = shapely.distance(wing, shapely.points(V[wm][:, 0], V[wm][:, 2]))
            d[wm] = np.minimum(d[wm], dw)
        bad = d > tol
        k = int(np.argmax(d))
        allowed = next((v for key, v in OML_ALLOW.items() if n.startswith(key)), None)
        out[n] = {"n_vertices": int(len(V)), "n_out": int(bad.sum()), "max_mm": round(float(d[k]), 3),
                  "at": [round(float(v), 1) for v in V[k]], "allowed": allowed}
    return out


# ====================================================================== 실행 (모듈 하나 또는 전체)
def cli_kw():
    kw = {}
    for a in sys.argv[1:]:
        if "=" not in a:
            continue
        k, v = a.split("=")
        kw[k] = v if v == "auto" else float(v)
    try:
        import matplotlib
        matplotlib.rcParams["font.family"] = ["Malgun Gothic", "DejaVu Sans"]
        matplotlib.rcParams["axes.unicode_minus"] = False
    except Exception:
        pass
    return kw


def report(parts, refs, fz, owned=None, img=True):
    """검사 → 내보내기 → 그림. owned: 이 실행이 매니페스트에서 바꿀 이름 목록 (None = fus_ 전체)"""
    rep = check(parts)
    if CUT_WARN:
        print("불리언 경고:")
        for w_ in CUT_WARN:
            print("  " + w_)
    bad = [n for n, r in rep.items() if not r["ok"]]
    for n, r in rep.items():
        print(f"  {'OK ' if r['ok'] else 'BAD'} {n:24s} solids={r['solids']} valid={r['valid']} open={r['open_edges']} "
              f"ins={r['inserts_wall_ok']} holes={r['holes_ok']} print={r['dims']} rz={r['rz']} slack={r['slack']}")
    # 항목 I: OML 검사 (이론 외형 밖 0.3 mm 넘는 것)
    try:
        import json
        om = oml_check(parts, fz)
        for n, r in om.items():
            parts[n].meta["oml_check"] = r
            flag = "OK " if r["n_out"] == 0 else ("허용" if r["allowed"] else "OUT")
            print(f"  OML {flag} {n:24s} 밖 {r['n_out']}/{r['n_vertices']} 꼭짓점, 최대 {r['max_mm']} mm @ {r['at']}"
                  + (f" ({r['allowed']})" if r["allowed"] and r["n_out"] else ""))
        fn = cl.OUT_DIR / "fus_oml_check.json"
        fn.write_text(json.dumps({"tol_mm": 0.3, "parts": om}, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        print("  OML 검사 실패:", e)
    ents = export_all(parts, refs, rep, owned)
    tot = sum(e["est_mass_g"] for e in ents.values())
    print(f"내보냄 {len(ents)} 파트, 추정 질량 합 {tot:.0f} g")
    if img:
        imgs = render(parts, refs, fz)
        try:
            imgs += render_split(parts, fz)
        except Exception as e:  # noqa: BLE001
            print("  fus-split 그림 실패:", e)
        print("그림:", *imgs, sep="\n  ")
    return bad


def run_single(build_fn, title):
    """parts_fus_*.py 를 따로 실행: 이 모듈 파트만 만들고 검사·내보내기 (매니페스트에서 자기 파트만 바꿈)"""
    kw = cli_kw()
    g = geom.load(**kw)
    print(f"{title}: b={g.b}, L={g.fus.L}")
    parts, refs = build_fn(g)
    bad = report(parts, refs, Fus(g), owned=list(parts) + list(refs), img=False)
    sys.exit(1 if bad else 0)

