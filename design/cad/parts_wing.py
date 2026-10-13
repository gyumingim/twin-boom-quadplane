"""parts_wing.py — 주익 출력 파트 (build123d 0.11) — rev3.1 (b 2050, 시위 235, 일반 PLA, 곧은 나사, 혼만 노출)

    python parts_wing.py          → 모든 파트 + 검사(크기 · 인서트 벽 · OML · 간섭 · 보조익 ±25° · 드라이버 길) + STL/STEP/매니페스트 + 그림
    from parts_wing import build; parts = build()      # {이름: Solid}  (기체 좌표)

rev3.1 (사용자 결정 2026-10-05 "날개도 자이로이드", REV3_1_REQUIREMENTS 5-1):
  모든 날개·보조익 조각 = **꽉 찬 외형** (리브·속 빈 칸·경량 구멍 없음) → export_part(construction="gyroid", profile="wing", modifiers=[…]).
  출력은 벽 1줄 0.45 + 위 5 / 아래 3 층 + 자이로이드 **3 %** (rev3.3 날개 3 %, DECISIONS 2026-10-08; 전 5 %).
  modifier 채움 100 % (out/stl/<파트>__mod100.stl): 혀 · 나사 기둥 · 너클 + 뿌리 · 봉 둘레 · 혼 자리 · 인서트 자리 · 튜브 끝 슬리브(N) ·
  서보 칸 둘레 0.9 · 피토 소켓 링 + 격벽 · 피토 칸 둘레 · 주 스파 웨브 (C·N, O1 뿌리 100 mm) · C 위쪽 혀 주머니 바닥 판. 나머지 보강 후보는 스위치 (아래 치수 절).
  구멍은 스파 Ø25.2/Ø18.2 · 뒤 튜브 Ø10.2 · 배선 Ø13 · 힌지봉 Ø3.2 · 서보 칸·덮개 자리 · 나사(카운터보어·인서트) · 혼 주머니 · 클램프 창만.

분할은 전부 iface 함수에서 (숫자 복사 없음):
  wing_CR / CL     중앙날개 iface_split.wing_y(g)["centre"] (104.5..286.5). 안쪽 = 스텁 혀를 덮는 패드, 바깥 = 노드 구간 N 의 혀를 덮는 패드 (iface_wing_node.c3_*)
  wing_NR / NL     (rev3.1 새) 노드 구간 날개 wing_y(g)["node"] (287..443). 양쪽 끝에 혀 2개씩 (안쪽 → C, 바깥 → O1; rev3 노드블록 혀 자리 tongue_x(g)).
                   클램프 창 2개 (iface_wing_node.node_clamps main/rear 외곽 + 0.3, 위아래 관통) + 클램프 혀 주머니 + 아랫면 M3×8 카운터보어.
  wing_OR1..3      바깥 날개 wing_y(g)["outer"] (443.5 / 637.3 / 831.2 / 1025). 조각 이음 = 안쪽 조각 혀 2 (인서트) → 바깥 조각 패드 (M3×8 2, 아랫면).
   / OL1..3        보조익 칸(cove) 안에 고정면 너클 iface_ctrl.aileron_knuckles(g) (폭 6, 아래쪽 45° 받침) — 카본 힌지봉 Ø3 [확인 필요] 이 꿰고 감.
  ail_R1..3/L1..3  보조익 aileron_y(g). 꽉 찬 외형 + 앞전 속 봉 구멍 Ø3.2 (전 길이) + 너클 자리 노치 (폭 6 + 2 × 0.5, 위쪽 45°).
                   조각끼리 Ø3×30 카본 핀 2개. 혼 = 노출 혼 (iface_ctrl.horn_sites, 소품 담당이 만듦): 아랫면 주머니 + 윗면에서 M3×8.
  servo_cover_R/L  서보 덮개 (M3×8 2개, 덮개 쪽 카운터보어 플러시, 날개 쪽 인서트), 블록 프로필.
  pitot_cover_R/L  (CR-P1 제안, iface_pitot) 피토 센서 칸 덮개 — OR2/OL2 아랫면, M3×8 2개 + 인서트, 연장관 안장, 배수 Ø1.5.
                   OR2 에 소켓 Ø10.2 · 센서 칸 · 받침 · 튜브 길, C·N·O1·O2 에 배선 통로 Ø10 (x 440, z 84) + 이음 챔퍼.
                   rev3.3 기본 설치 (iface_pitot.enabled). 끄기: WING_PITOT=0 CAD_OUT=<다른 폴더> python parts_wing.py
좌표: x 코 끝 +뒤, y 오른쪽 +, z 위 +, mm. 오른쪽을 만들고 왼쪽 = XZ 거울.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import time
from pathlib import Path

from build123d import Axis, Face, Plane, Rot, Solid, Vector, Wire

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cadlib as cl  # noqa: E402
import geom  # noqa: E402
import iface_ctrl as IC  # noqa: E402
import iface_split as IS  # noqa: E402
import iface_wing_fus as F  # noqa: E402
import iface_wing_node as L  # noqa: E402
import iface_pitot as PT  # noqa: E402

MAT = "PLA"
# ------------------------------------------------------------------ 양쪽 날개 피토 (CR-P1, iface_pitot)
#   rev3.3 (DECISIONS 2026-10-08 "전부 추천대로"): 피토 기본 설치. 스위치는 iface_pitot.enabled("WING_PITOT") — 동체 FUS_PITOT 과 같은 기본값
#   (PITOT_DEFAULT_ON). 끄기: WING_PITOT=0 CAD_OUT=<다른 폴더> python parts_wing.py. 꺼짐이면 피토 칸·소켓·덮개·통로가 없고 옛 pitot_cover_R/L 출력은 지운다.
PITOT_ON = PT.enabled("WING_PITOT")
PT_SPLIT = 0.1            # 받침(날개) 반원 아랫면 = 축 + 0.1, 안장(덮개) 반원 윗면 = 축 − 0.1 → 두 반원 사이 틈 0.2 (서로 닿지 않고 관만 뭄)
PT_BITE = 0.2             # 받침·안장 반원 지름 = 연장관 외경 − 0.2 (iface CRADLE "0.2 조임")
PT_COV_CLR = 0.2          # 덮개 자리 둘레 틈 (서보 덮개와 같음)
PT_SADDLE_X0 = 2.0        # 안장 앞끝 = 칸 앞벽 + 2 (iface cover saddle x 436–452)
PT_CH_EXT = 0.5           # 통로 챔퍼 원뿔을 이음 면 밖으로 내미는 길이 (불리언 겹침용)
# 리뷰 수정 (reviews/pitot_wing_review.md D1–D7) — iface_pitot 값과 다른 날개 쪽 선택. 통합 담당에게 iface 반영을 요청한 값 (보고서 '수정' 절)
PT_TUBE_END_X = 446.0     # D1: 연장관 뒤끝 x (iface SOCKET_X_END 452 → 446). 튜브가 옆(−y)으로 R 10 을 돌 자리: 448 + 10 + 1.75 = 459.75 < 칸 뒤벽 461
PT_STOP_L = 2.0           # D6: 관 멈춤 턱 길이 (x 446–448), 받침(위)·안장(아래) 반원 Ø8.4 — 관(외경 10)은 걸리고 튜브 2가닥(관 속 ID 8)은 지남
PT_STOP_D = PT.PITOT["ext_id"] + 0.4
PT_TUBE_R = PT.TUBE["bend_r_min"]   # D1: 튜브 굽힘 반지름 = iface 한계 그대로 (10, 느슨하게 하지 않음)
PT_TUBE_OD = PT.TUBE["od"]
PT_TUBE_PITCH = PT_TUBE_OD          # 2가닥을 위아래로 겹쳐 (z 축 ± 1.75) 같은 평면 반지름으로 돔
PT_TUBE_GAP = 0.5                   # 튜브 길 통로 둘레 틈
PT_BAY_Y0 = 698.0         # D2: 칸 안쪽 벽 y (iface 711 → 698). 센서 판 안쪽 가장자리(712.5) ↔ 벽 사이 14.5 = 꽂힌 커넥터 + 선 S굽힘 R 5 → 통로 입구
PT_ROOF_WALL = 2.0        # D1·D2: 칸 지붕 = 윗면 − 2 (iface 평평 z 92 → x 따라 올라가는 지붕, 최소 z 92). x ≥ 441 에서 z ≥ 94.8
PT_RING_NOSE_X = 425.0    # D3: 소켓 링 modifier 3 mm 는 코(x < 425)만, 그 뒤는 2 mm (리뷰 의견)
PT_RING_AFT = 2.0
PT_CRADLE_MOD = 2.0       # D3: 받침 modifier = 관 홈 둘레 2 mm 띠만 (받침 전체 100 % → 띠), 칸 둘레 0.9 는 껍질만
PT_NOSE_WALL_MIN = 1.2    # D5: 코에서 소켓 ↔ 겉면 벽이 이보다 얇은 곳은 평평하게 잘라 냄 (칼날 제거)
PT_TEARDROP = 0.5         # D7: 소켓 Ø10.2 을 물방울 모양으로 (세워 출력 때 위 = +y 쪽 45° 지붕, 끝은 원 + 0.5 에서 평평)
PT_PLUG = {"len": 6.0, "w": 8.0, "h": 4.5, "bend_r": 5.0,       # D2: JST-GH 4P 꽂힌 플러그 + 선 (추정, [확인 필요: 구매 후 실측])
           "note": "센서 판의 CAN 커넥터 쪽 가장자리를 칸 안쪽(−y, 통로 쪽)으로 향하게 놓음. 플러그 6 + 선 S굽힘 R 5 → 통로 입구 (x 440, z 84)"}
# rev3.3 날개 3 % (DECISIONS 2026-10-08 "날개 자이로이드 5 % → 3 % (벽 1줄 유지)"): 공용 프로필 cadlib.SLICER_PROFILES['wing'] 이 3 % (통합 담당 3af6ffa).
#   무게 = cadlib.gyroid_mass, f_eff(0.03) = 0.0433 (슬라이스 보정표). build_full 이 3 % · 벽 1 인지 확인
PROFILE = "wing"
# ------------------------------------------------------------------ 치수 (이 모듈 소유)
T_SKIN = 0.45             # 슬라이서 벽 1줄 (공칭) — 모델에는 없음, manifest 기록용
T_COVE = 0.6              # (호환) 보조익 칸 둘레 — 꽉 찬 날개에서는 쓰지 않음
T_BAY = 0.9               # 서보 칸 둘레 modifier 두께
HA = IC.AILERON_HINGE     # 카본 힌지봉 · 너클 (rod_d 3 [확인 필요], bore 3.2, 너클 폭 6, 노치 틈 0.5, boss_r 3, modifier_r 3.5)
KNUCKLE_W = HA["knuckle_w"]
KNUCKLE_R = HA["boss_r"]                 # 너클 봉 둘레 반경 (= 봉 구멍 1.6 + 벽 1.4)
NOTCH_CLR = HA["notch_clr"]
KNUCKLE_GUSSET_X = 1.0                   # 너클 아래쪽(−y, 출력 때 아래) 45° 받침 시작 = 힌지축 앞 1 mm (그 뒤 곧은 부분 오버행 ≤ 4)
MOD_R = HA["modifier_r"]                 # 봉 둘레 · 너클 modifier 반경 3.5
PIN_D, PIN_L = 3.0, 30.0                 # 보조익 연결 핀 Ø3×30 카본
PIN_DXS = (9.0, 20.0)                    # 이음마다 핀 2개: 힌지축 뒤 9 · 20 mm
PIN_CLR_PRESS = 0.0                      # 안쪽 조각 바깥 끝 = 꽉 끼움 Ø3.0
PIN_CLR_SLIP = cl.BORE_CLR               # 바깥 조각 안쪽 끝 = 미끄럼 Ø3.2
PIN_MOD_R = 3.0                          # 핀 둘레 modifier (구멍 1.5 + 벽 1.5)
T_COVER = 1.2      # 서보 덮개 판
COVER_BOSS_D = 9.6
COVER_EDGE = 6.0
COVER_LIP = 3.0
COVER_BOSS_H = cl.CBORE_DEPTH + 2.0
COVER_POCKET_WALL = 1.2  # rev3.3: 덮개 보스 자리 ↔ 서보 칸 바깥 벽 최소 벽 (0 = 접함 → OL2 무효 면, servo_dims 주석)
# rev3.3 리뷰 D1: 피토 덮개 나사도 같은 규칙 — 칸 y 끝 → 나사 = 보스 자리 반경 5.0 + 벽 1.2 = 6.2 (iface_pitot.COVER_SCREW_IN 5.0 이면
#   보스 자리 원이 칸 벽 y 698 / 752 에 접해 OR2/OL2 STL 비다양체 모서리 2개). 통합 담당에게 iface 값 6.2 반영 요청 — 반영되면 max 가 그 값을 씀.
PT_COVER_SCREW_IN = max(PT.COVER_SCREW_IN, COVER_BOSS_D / 2 + 0.2 + COVER_POCKET_WALL)
# rev3.3 리뷰 D2: 칸 안쪽 벽 입구의 통로 챔퍼 — 챔퍼 원이 칸 앞벽 x 434 에서 0.2 였고 밖으로 내민 원뿔이 앞벽에 0.4 홈을 팜.
#   입구 챔퍼 = min(0.8, 통로 x − 칸 앞벽 − r − PT_MOUTH_GAP) = 0.4 (앞벽 간격 0.6), 칸 쪽 내밈은 원뿔 대신 같은 반지름 원기둥 (앞벽을 파지 않음)
PT_MOUTH_GAP = 0.6
SCREW_LEN = 8
CH_CHANNEL = 1.5   # 푸시로드 홈 +y 벽 겉면 쪽 45° 모따기 (C10)
TE_EXTRA = 30.0
CLAMP_POCKET_CLR = 0.3                   # 클램프 혀 주머니 둘레 틈 (= iface CLAMP_WIN_CLR)
JOINT_MOD_R = 5.0                        # 이음 패드 modifier = 나사 축 둘레 r 5 (카운터보어 Ø6 + 벽 2)
TUBE_END_MOD_R = 6.5                     # rev3.1 리뷰 D2: wing_N 뒤 튜브 끝 슬리브 modifier 반경 (구멍 5.1 + 벽 1.4 ≈ 3줄), 튜브 끝 길이 전체
TUBE_END_WEB = 3.0                       # 리뷰 D2: 튜브 끝 → 위·아래 외피 세로 웨브 modifier 폭 (비틀림 짝힘 = 위아래 힘 → 외피로 바로)
KNUCKLE_ROOT_FWD = 4.0                   # rev3.1 리뷰 D3 (최소안, 무게 관문 때문): 너클 뿌리 modifier = 칸 앞벽에서 앞으로 4 mm, 위·아래 외피까지 (너클 폭 6)
AIL_ROD_MOD_L = 10.0                     # 보조익 봉 둘레 modifier: 너클 노치 양옆 · 조각 끝 10 mm 씩만 (전 길이는 +5.6 cm³/조각)
# ---- rev3.3 날개 3 % 보강. 자이로이드 주기 (Bambu/Orca FillGyroid, DensityAdjust 2.44, 채움 선폭 0.45 가정 [확인 필요]):
#   5 % 23.2 → 3 % 38.6 mm, 한 층 선 사이 중앙값 약 11.6 → 19.3 mm, 외피 면의 받쳐지지 않는 칸 지름 중앙값 약 12 → 20 mm (나쁜 칸 21 → 35)
#   (강도 리뷰 wing3_review_strength D1. 출력 리뷰 G-code 넓이/선길이 평균은 11~13 mm — 슬라이스 미리보기 T0 로 확정할 것). 날개 관문 1170 g (통합 담당 3af6ffa = 순수 3 % 기대 1153.9 + 16) 안에 맞춰
#   **켠 것** = 집중 하중 자리 중 3 % 에서 1줄 벽만 남는 곳: 주 스파 웨브 C·N (구멍 ↔ 외피 틈 3.75 — 꼬리 리뷰 D2 와 같은 꼴), 서보 칸 둘레 0.9 (서보 반력),
#   피토 소켓 격벽 2 (연장관 150 mm 지렛대). 나머지는 스위치만 두고 끔 — 항목별 무게는 reviews/wing3_build.md 표 (scratch modcost, 합집합 부피).
SPAR_WEB_W = 1.0                         # 주 스파 웨브: x = 스파 축, 폭 1.0 (2줄), 구멍 위·아래 → 외피, 조각 날개폭 전체
SPAR_WEB_OUTER = False                   # True 면 바깥 날개 O1–O3 전체에도 (+16.7 g). 구멍 Ø18.2 ↔ 외피 틈 7.2 를 3 % 선(간격 약 19 mm)은 한 층에 1줄 이하로 건넘
SPAR_WEB_O1_L = 100.0                    # 강도 리뷰 D6: O1 뿌리(Mjoin 자리, 굽힘·외피 압축 최대)부터 100 mm 만 주 스파 웨브 (폭 SPAR_WEB_W, +3.5 g 양쪽). 전체 193.8 이면 +6.7 g → 관문 1170 넘음
POCKET_FLOOR_T = 1.5                     # (+1.0 g 양쪽) 출력 리뷰 D4: 위쪽 끝(세워 출력 때 위)의 혀 주머니 바닥 아래 100 % 판 두께 — 바닥이 3 % 위 다리로 부풀어 혀 끝(틈 0.3)이 닿는 것 방지
REAR_WEB_W = 0.0                         # 뒤 튜브 웨브 (끔, 켜면 1.0 → +19.8 g)
SOCK_T = 0.0                             # 스파·뒤 튜브 구멍 끝 링 두께 (끔, 1.2 × SOCK_L 10 → +29.7 g). 끝면은 이미 위 5 / 아래 3 꽉 찬 층
SOCK_L = 10.0
AIL_WEB_W = 0.0                          # 보조익 봉 웨브 (끔, 1.0 → +8.6 g). 봉 하중은 너클 둘레 r 3.5 띠 (AIL_ROD_MOD_L) 로 감
KNUCKLE_ROOT_SIDE = 0.0                  # 너클 뿌리 modifier 양옆 넓힘 (끔, 2.0 → +5.1 g)
JOINT_SHELL_T = 0.0                      # B 쪽 혀 자리 옆·위 둘레 (끔, 1.2 → +18.7 g)
TONGUE_ANCHOR_MOD = False                # A 쪽 혀 닻(혀 아래 → 아랫면 외피) 까지 (끔 = rev3.1 혀 몸통만, 켜면 +32.1 g)
JOINT_PAD_MOD = False                    # B 쪽 패드 전체 (끔 = 나사 기둥 r 5 만, 켜면 +26.8 g)
SERVO_BAY_MOD = True                     # 서보 칸 둘레 T_BAY 0.9 껍질 (+8.6 g)
SERVO_SEAT_MOD = False                   # 서보 덮개 자리 띠 (끔, +6.2 g)
PT_SEAT_MOD = False                      # 피토 덮개 자리 띠 (끔, +5.2 g)
COVER_SEAT_RING = 3.0                    # 덮개 자리 둘레 띠 폭 (서보 · 피토), 깊이 = 덮개 판 + 0.9
PT_BULKHEAD_X = (422.0, 428.0)           # 피토 소켓 격벽 (x = 일정 판 = 세워 출력 때 세로 벽, 폭 1.0, y 소켓 ± 12, 외피까지) (+1.2 g)
PT_BULKHEAD_W = 1.0
PT_BULKHEAD_HY = 12.0

D2R = math.pi / 180
UP_Y = Rot(90, 0, 0)        # 모델 +y 가 위 (오른쪽 파트)
DOWN_Y = Rot(-90, 0, 0)     # 모델 −y 가 위 (왼쪽 거울 파트)

DEVIATIONS = [
    "rev3.1: 날개·보조익 조각 = 꽉 찬 외형 + 벽 1줄 · 자이로이드 (사용자 결정). 리브·경량 구멍·튜브 웨브·칼라 코드는 지움. 강도 국부 보강 = modifier 100 %",
    "rev3.3 날개 3 % (DECISIONS 2026-10-08): 자이로이드 5 → 3 %, 벽 1줄 0.45 그대로, 겉 형상 그대로. 기존 modifier 100 % 구역 모두 유지 + 추가: "
    "주 스파 웨브 1.0 (C·N, 조각 전체) · 서보 칸 둘레 0.9 · 피토 소켓 격벽 2 (x 422 · 428). 날개 관문 1170 때문에 나머지 후보(혀 닻 · 패드 · 링 · 바깥 스파 웨브 · "
    "보조익 봉 웨브 · 덮개 자리 띠)는 스위치만 두고 끔. modifier 부피 = 합집합 (겹침 두 번 세지 않음). 10~15 % 띠는 쓰지 않음 (export_part 가 100 % modifier 만 받음)",
    "분할·이음 위치는 iface 함수(iface_split.wing_y/aileron_y, iface_wing_node.tongue_x/node_face_y/node_in_y/node_clamps, iface_wing_fus, iface_ctrl) 그대로. 숫자 복사 없음",
    "보조익 힌지: 카본 봉 Ø3 [확인 필요 R1] 이 고정면 너클 9개/쪽(aileron_knuckles, 폭 6) 과 보조익 앞전 Ø3.2 구멍을 꿰는 방식. 분할선 위 너클(637.3, 831.2)은 두 날개 조각에 반씩 붙음(3 + 3)."
    " 너클 아래쪽(출력 때 아래) 45° 받침, 보조익 노치는 앞쪽(x < 힌지축) 전체 + 봉 둘레 r 3.5, 위쪽 45° 모따기 (세워 출력 오버행 ≤ 4)",
    "보조익 조각끼리 Ø3×30 카본 핀 2개(힌지축 뒤 9 · 20). 봉이 모든 조각을 꿰므로 핀은 비틀림만 전달 (조각 사이 틈 = 너클 6 + 2 × 0.5 = 7)",
    "보조익 앞: 힌지축 둥근 코(r = 힌지 위치 반두께) + 날개 쪽 둥근 홈(r + 1.2) — rev3 그대로",
    "노출 혼 (iface_ctrl.horn_sites horn_ail): 아랫면 주머니 22.3 × 8.3, 천장 = 주머니 뒤끝 겉면 z + 3.0 (평평; 리뷰 D4 → 돌출 뒤 5.0 · 앞 약 4.3, iface 자리보다 약 0.35 높음 = 조립 그림의 혼이 0.35 떠 보임)."
    " 나사 M3×8 윗면에서: 카운터보어 Ø6 를 두께에 맞게 깊게(머리 밑 바닥 1.6 → 혼 인서트 물림 6.4), 머리는 윗면 아래로 숨음 (돌출 0)",
    "서보 [확인 필요 B11]: SERVO_CLASS aileron 외곽 상자로 칸만 (꽉 찬 날개에서 칸을 파냄). 서보선 = 서보 칸 → 배선 Ø13 (OR2 뿌리 → OR1 → N → C 연속 구멍)",
    "노드 구간 wing_N: 클램프 창 2개(외곽 + 0.3, 위아래 관통). 클램프 혀 주머니 + 아랫면 M3×8 은 iface node_clamps skin_tabs/skin_screws 그대로 — 그런데 그 혀가 스파 구멍과 겹침 (보고서 참고)",
    "힌지봉 Ø3: OR1 뿌리면에서 넣어 OR3 막힌 끝(y2 + 8)까지. 뿌리 입구는 wing_N 이 덮음 (N 을 붙이기 전에 봉을 넣음)",
    "필렛: iface_fillet 끝 |y| 103 < 스텁 끝면 104.2 → 날개 조각에는 필렛 없음",
    "리뷰 D2 (임시 보강): wing_N 뒤 튜브 끝 2곳(중앙 y ..yIn+insR, 바깥 yOut−insR..)에 modifier 슬리브 r 6.5 + 위아래 외피까지 세로 웨브 폭 3 (100 %). 근본 해결(튜브 길이·연결 튜브)은 통합·노드 담당",
    "리뷰 D3: 너클 뿌리 modifier = 칸 앞벽 앞 4 mm (리뷰 최소안, 무게 관문) · 너클 폭 6 · 위아래 외피까지 (너클이 5 % 자이로이드가 아니라 외피 벽에 붙음)",
]
if PITOT_ON:
    DEVIATIONS += [
        "피토 2개 (CR-P1, rev3.3 기본 설치 — iface_pitot.enabled(\"WING_PITOT\")): iface_pitot 값 + 리뷰 수정. OR2/OL2 에 소켓 Ø10.2 (앞전 → x 434) · "
        "센서 칸 x 434–461 y 698–752 (iface 711 → 698, D2 커넥터·선 자리) · 지붕 = 윗면 − 2 (iface 평평 92 → 최소 92, D1) · 덮개 자리 1.2 + 보스 자리 + 인서트 2 · "
        "배선 통로 Ø10 (x 440, z 84) 를 C·N·O1·O2 에 직선, 모든 이음 면과 칸 입구에 0.8×45° 챔퍼",
        "리뷰 D1: 연장관 뒤끝 x 446 (iface 452). 튜브 2가닥은 위아래로 겹쳐 수평면에서 R 10 으로 −y 로 돌아 센서 바브(판과 나란한 radial, 추정)로 감 — "
        "받침 속에 고리 부채꼴 통로 (R 10 ± 2.25, z 80 ± 4) 를 모델링. 모든 점이 z 80 높이 (낮은 점 없음)",
        "리뷰 D6: 관 멈춤 턱 x 446–448 Ø8.4 (받침 위 반원 + 안장 아래 반원). 받침은 칸 뒤벽 461 까지 (세워 출력 때 앞·뒤 벽에 걸친 다리), 관 홈은 434–446 만",
        "피토 받침·안장 반원 Ø9.8 (연장관 10 − 0.2), 두 반원 면은 축 ± 0.1 (틈 0.2) → 덮개 나사로 관을 0.2 조여 뭄",
        "리뷰 D5: 코에서 소켓 위·아래 벽 < 1.2 인 앞쪽을 소켓 폭으로 평평하게 잘라 냄. 리뷰 D7: 소켓 물방울 (+y 45° 지붕, 원 + 0.5 에서 평평)",
        "modifier 100 % (리뷰 D3 줄임): 소켓 둘레 3 mm (x < 425) / 2 mm (x 425 → 칸 + 2), 칸 둘레 0.9 껍질, 받침 관 홈 · 멈춤 턱 둘레 2 mm 띠, 덮개 인서트 둘레 r 5.1",
    ]


# ------------------------------------------------------------------ 작은 도구
def one(shape, what=""):
    sols = shape.solids() if hasattr(shape, "solids") else [shape]
    sols = [s for s in sols if s.volume > 1e-3]
    if len(sols) != 1:
        raise RuntimeError(f"{what}: 솔리드 {len(sols)}개 {[round(s.volume, 1) for s in sols]}")
    return sols[0]


def _sols(r):
    if r is None:
        return []
    return list(r.solids()) if hasattr(r, "solids") else [x for y in r for x in y.solids()]


def _vol(r):
    return sum(x.volume for x in _sols(r))


def isect(a, b, what="intersect"):
    sols = [x for x in _sols(a.intersect(b)) if x.volume > 1e-6]
    if len(sols) != 1:
        raise RuntimeError(f"{what}: 솔리드 {len(sols)}개")
    return sols[0]


def box(x0, x1, y0, y1, z0, z1) -> Solid:
    return Solid.make_box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), Plane((min(x0, x1), min(y0, y1), min(z0, z1))))


def cyl_y(x, z, r, y0, y1) -> Solid:
    return Solid.make_cylinder(r, y1 - y0, Plane(origin=(x, y0, z), z_dir=(0, 1, 0)))


def cyl_line(p0, p1, r) -> Solid:
    p0, p1 = Vector(p0), Vector(p1)
    return Solid.make_cylinder(r, (p1 - p0).length, Plane(origin=p0, z_dir=(p1 - p0).normalized()))


def prism_xy(pts, z0=0.0, z1=250.0) -> Solid:
    """xy 다각형 → z0..z1 기둥"""
    f = Face(Wire.make_polygon([Vector(x, y, z0) for x, y in pts], close=True))
    return Solid.extrude(f, (0, 0, z1 - z0))


def prism_xz(pts, y0, y1) -> Solid:
    """xz 다각형 → y0..y1 기둥"""
    f = Face(Wire.make_polygon([Vector(x, y0, z) for x, z in pts], close=True))
    return Solid.extrude(f, (0, y1 - y0, 0))


def prism_local(pl: Plane, vw, u0, u1) -> Solid:
    """국소 (v, w) 다각형 → u0..u1 기둥 (pl: x = u, y = v, z = w)"""
    f = Face(Wire.make_polygon([pl.from_local_coords(Vector(u0, v, w)) for v, w in vw], close=True))
    return Solid.extrude(f, pl.x_dir * (u1 - u0))


def mid_fn(g):
    def mid(y, x):
        u, lo = g.wing_surf(y)
        return (u(x) + lo(x)) / 2
    return mid


def is_left(name: str) -> bool:
    return name.endswith(("CL", "NL", "_L")) or "_OL" in name or name.startswith("ail_L")


def mirror_hw(hw: cl.HwLog) -> cl.HwLog:
    m = cl.HwLog()
    for it in hw.items:
        d = dict(it)
        d["pos"] = [it["pos"][0], -it["pos"][1], it["pos"][2]]
        d["dir"] = [it["dir"][0], -it["dir"][1], it["dir"][2]]
        if d.get("id"):
            d["id"] = d["id"].replace("@R", "@L").replace("_R-", "_L-").replace("C3@", "C1@").replace("-C3-", "-C1-")
        m.items.append(d)
    return m


# ------------------------------------------------------------------ 레이아웃 (모두 geom / iface 에서)
def layout(g) -> dict:
    W, S, n, J = g.wing, g.spar, g.K.node, g.K.join
    mid = mid_fn(g)
    wy, ay = IS.wing_y(g), IS.aileron_y(g)
    a = IC.aileron(g)
    xh = a["hinge_x"]
    y1, y2 = ay[0], ay[-1]
    h = min((lambda u, lo: (u(xh) - lo(xh)) / 2)(*g.wing_surf(y)) for y in (y1, a["servo_y"], y2))
    pA, pB = Vector(xh, y1, mid(y1, xh)), Vector(xh, y2, mid(y2, xh))
    dev = abs((pA + (pB - pA) * ((a["servo_y"] - y1) / (y2 - y1))).Z - mid(a["servo_y"], xh))
    assert dev < 0.3, f"힌지축 직선 오차 {dev:.2f}"
    o = wy["outer"]
    ail_cuts = ay[1:-1]
    assert all(any(abs(k - c) < 1e-6 for c in wy["outer_cuts"]) for k in ail_cuts), "보조익 분할선 ≠ 바깥 날개 분할선"
    knuckles = IC.aileron_knuckles(g)
    ymR = (n.yOut + J.yRodEnd) / 2
    sp = F.spar(g)
    return {
        "centre": tuple(wy["centre"]), "outer": [(o[i], o[i + 1]) for i in range(len(o) - 1)], "outer_cuts": wy["outer_cuts"],
        "node": tuple(wy["node"]), "tip": float(W.b) / 2, "y1": y1, "y2": y2, "knuckles": knuckles, "ail_cuts": ail_cuts,
        "xh": xh, "h": h, "pA": pA, "pB": pB, "gap": IC.HINGE_GAP, "te": float(W.xLE) + float(W.cr),
        "spar_c": (sp["spar"][0], sp["spar"][1], float(S.centre.D)), "rod_c": (sp["rod"][0], sp["rod"][1], float(S.rearRod)),
        "spar_o": (float(W.xTube), float(g.z_tube(n.yOut)), float(S.outer.D)), "yEnd": float(S.yEnd),
        "rod_o": (float(W.xRear), mid(ymR, float(W.xRear)), float(S.rearRod)), "yRodEnd": float(J.yRodEnd),
        "wire": (float(n.xW), float(n.zW), float(n.dPass)),
        "servo": a, "horn_y": a["horn_y"],
    }


def axis_pt(lay, y):
    pA, pB = lay["pA"], lay["pB"]
    return pA + (pB - pA) * ((y - pA.Y) / (pB.Y - pA.Y))


def hinge_cyl(lay, r, ya, yb):
    return cyl_line(axis_pt(lay, ya), axis_pt(lay, yb), r)



# ------------------------------------------------------------------ 서보 칸 · 덮개 · 푸시로드 홈 (국소 좌표, rev3 그대로)
def servo_frame(g, lay, side=1) -> Plane:
    """국소 좌표: 원점 = 서보 중심 아래 날개 아랫면, u ≈ +x (아랫면 접선), v ≈ +y, w = 안쪽 법선(위)"""
    a = lay["servo"]
    xc, ym = a["servo_x"], a["servo_y"]
    _, lo = g.wing_surf(ym)
    xa, xb = xc - 25, xc + 25
    pa, pb = Vector(xa, ym, lo(xa)), Vector(xb, ym, lo(xb))
    o = Vector(xc, ym, lo(xc))
    u = (pb - pa).normalized()
    _, l1 = g.wing_surf(ym + 20)
    _, l0 = g.wing_surf(ym - 20)
    v = Vector(0, 40, l1(xc) - l0(xc)).normalized()
    w = u.cross(v).normalized()
    if side < 0:
        o, u, w = Vector(o.X, -o.Y, o.Z), Vector(u.X, -u.Y, u.Z), Vector(w.X, -w.Y, w.Z)
    return Plane(origin=o, x_dir=u, z_dir=w)


def servo_dims(lay):
    sc = IC.SERVO_CLASS["aileron"]
    clr = IC.SERVO_CLEAR
    v_arm = lay["horn_y"] - lay["servo"]["servo_y"]           # 서보 팔 v (= 푸시로드 홈 가운데)
    hu = sc["ear"] / 2 + clr                                   # 칸 반폭 u (귀 포함)
    w_roof = T_COVER + sc["W"] + 2 * clr                       # 칸 지붕 w
    v1 = v_arm + 3.5                                           # 바깥(+v) 벽 = 팔 자리 뒤
    v0r = v_arm - 2.0 - sc["H"] - 2 * clr                      # 서보 몸통 안쪽 끝 (지붕 높이)
    v0 = v0r - w_roof                                          # 45° 경사 → 아랫면에서
    u_shaft = sc["L"] / 2 - 6.0                                # 축 = 몸통 뒤끝 6 mm 앞
    # rev3.3: 바깥(+v) 덮개 나사는 칸 벽(v1)에서 보스 자리 반경 5.0 + 벽 COVER_POCKET_WALL 만큼 떨어뜨림. 전에는 v1 + 5.0 이라 보스 자리 원(r 5.0)이
    #   칸 벽 v1 에 정확히 접해 덮개 자리 바닥 면의 안쪽 고리가 바깥 고리에 한 점으로 닿았음 → wing_OL2 STEP 다시 읽기 BRepCheck 무효 (rev3.1~3.2).
    #   안쪽(−v) 나사는 45° 경사 벽이라 바닥(w 1.2)에서 이미 1.2 떨어짐 → 같은 1.2 로 맞춤.
    vs = (v0 - 5.0, v1 + COVER_BOSS_D / 2 + 0.2 + COVER_POCKET_WALL)   # 덮개 나사 v
    cv = (vs[0] - COVER_EDGE, vs[1] + COVER_EDGE)              # 덮개 v 범위
    cu = hu + COVER_LIP
    return dict(sc=sc, v_arm=v_arm, hu=hu, w_roof=w_roof, v1=v1, v0r=v0r, v0=v0, u_shaft=u_shaft, vs=vs, cv=cv, cu=cu)


def servo_local(lay):
    """국소 좌표 도구: (keeps, cuts, cover, hw_panel_items, hw_cover_items, info)"""
    from shapely.geometry import Polygon
    d = servo_dims(lay)
    hu, w_roof, v1, v0r, v0, cu = d["hu"], d["w_roof"], d["v1"], d["v0r"], d["v0"], d["cu"]
    cv0, cv1 = d["cv"]
    pocket = [(v0 - 3.0, -3.0), (v1, -3.0), (v1, w_roof), (v0r, w_roof)]
    wall = Polygon(pocket).buffer(T_BAY, join_style=2)
    wall_pts = [(a, b) for a, b in list(wall.exterior.coords)[:-1]]
    keeps = [("vw", wall_pts, -hu - T_BAY, hu + T_BAY)]
    cuts = [("vw", pocket, -hu, hu)]
    # 덮개 자리 (아랫면에서 T_COVER, 둘레 0.2) + 받침 띠 (덮개 둘레 안쪽 3 mm 링, 두께 T_COVER + 0.9)
    c = 0.2
    cuts.append(("vw", [(cv0 - c, -3.0), (cv1 + c, -3.0), (cv1 + c, T_COVER), (cv0 - c, T_COVER)], -cu - c, cu + c))
    ring_o = [(cv0 - 3.0, -3.0), (cv1 + 3.0, -3.0), (cv1 + 3.0, T_COVER + 0.9), (cv0 - 3.0, T_COVER + 0.9)]
    keeps.append(("vw", ring_o, -cu - 3.0, cu + 3.0))
    # 덮개 나사: 날개 쪽 보스 (아래쪽 45° 받침) + 덮개 보스 자리 + 인서트
    hw_p, hw_c = [], []
    hb = COVER_BOSS_H + cl.INSERT_DEPTH + 1.3
    for k, vsk in enumerate(d["vs"]):
        bw = COVER_BOSS_D / 2 + 0.2 + 1.6          # 날개 쪽 보스 반폭 (덮개 보스 자리 둘레 벽 1.6)
        keeps.append(("vw", [(vsk - bw - hb - 3.0, -3.0), (vsk + bw, -3.0), (vsk + bw, hb), (vsk - bw, hb)], -bw, bw))
        cuts.append(("cyl", (0.0, vsk, -3.0), (0, 0, 1), COVER_BOSS_D / 2 + 0.2, COVER_BOSS_H + 3.0))
        cuts.append(("ins", (0.0, vsk, COVER_BOSS_H), (0, 0, 1)))
        hw_p.append(("insert", (0.0, vsk, COVER_BOSS_H), (0, 0, 1), dict(id=f"servo-cover@R-{k + 1}", label="M3 insert (servo cover)",
                                                                            d=cl.INSERT_D, depth=cl.INSERT_DEPTH, chamfer=cl.INSERT_CHAMFER)))
        hw_c.append(("screw", (0.0, vsk, 0.0), (0, 0, 1), dict(id=f"servo-cover@R-{k + 1}", label=f"M3x{SCREW_LEN} SHCS servo cover (lower surface, head flush)",
                                                               d=cl.SCREW_D, length=COVER_BOSS_H, screw_len=SCREW_LEN, head_surface="lower",
                                                               counterbore=[cl.CBORE_D, cl.CBORE_DEPTH])))
    # 서보선 구멍 Ø8 (안쪽 경사 벽 → 뿌리 쪽)
    cuts.append(("cyl", (-10.0, v0r + 4.0, 8.0), (0, -1, 0), 4.0, 40.0))
    info = {"servo_box_uvw": [d["sc"]["L"], d["sc"]["H"], d["sc"]["W"]], "pocket_u": [-hu, hu], "pocket_v_skin": [round(v0, 2), round(v1, 2)],
            "pocket_v_roof": [round(v0r, 2), round(v1, 2)], "w_roof": round(w_roof, 2), "u_shaft": d["u_shaft"], "v_arm": d["v_arm"],
            "cover_uv": [[-cu, cu], [round(cv0, 2), round(cv1, 2)]], "cover_screws_v": [round(v, 2) for v in d["vs"]]}
    return keeps, cuts, hw_p, hw_c, info, d


def _local_solid(pl, spec):
    kind = spec[0]
    if kind == "vw":
        return prism_local(pl, spec[1], spec[2], spec[3])
    if kind == "cyl":
        _, p, dr, r, ln = spec
        P = pl.from_local_coords(Vector(*p))
        D = pl.from_local_coords(Vector(*dr)) - pl.origin
        return Solid.make_cylinder(r, ln, Plane(origin=P, z_dir=D))
    if kind == "ins":
        _, p, dr = spec
        P = pl.from_local_coords(Vector(*p))
        D = pl.from_local_coords(Vector(*dr)) - pl.origin
        return cl.insert_hole(P, D)
    raise ValueError(kind)


def place_hw(pl: Plane, items, hw=None) -> cl.HwLog:
    hw = hw if hw is not None else cl.HwLog()
    for kind, pos, d, spec in items:
        P = pl.from_local_coords(Vector(*pos))
        D = pl.from_local_coords(Vector(*d)) - pl.origin
        hw.add(kind, P, D, **spec)
    return hw


def surf_strip(g, y0, y1, x0, x1, w0, w1, upper=False, depth_fn=None, n=10):
    """아랫면(또는 윗면)을 따라가는 띠 (y0..y1, x0..x1, 겉면에서 w0..w1 안쪽). depth_fn(x, t) 로 w1 을 줄일 수 있음"""
    yc = (y0 + y1) / 2
    up, lo = g.wing_surf(yc)
    xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    top, bot = [], []
    for x in xs:
        t = up(x) - lo(x)
        ww1 = depth_fn(x, t) if depth_fn else w1
        if upper:
            top.append((x, up(x) - w0))
            bot.append((x, up(x) - ww1))
        else:
            bot.append((x, lo(x) + w0))
            top.append((x, lo(x) + ww1))
    pts = bot + top[::-1]
    return prism_xz(pts, y0, y1)


def chamfer_strip(g, y_wall, x0, x1, ch, n=8):
    """+y 벽(y_wall) 겉면 쪽 45° 모따기: 단면 (y, z) 삼각 (y_wall, lo+ch) · (y_wall, lo−1.5) · (y_wall+ch+1.5, lo−1.5) 를 x 방향으로"""
    _, lo = g.wing_surf(y_wall)
    secs = []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        z = lo(x)
        secs.append(Wire.make_polygon([Vector(x, y_wall - 0.01, z - 1.5), Vector(x, y_wall + ch + 1.5, z - 1.5), Vector(x, y_wall - 0.01, z + ch)], close=True))
    return Solid.make_loft(secs, ruled=True)



# ------------------------------------------------------------------ modifier 도구
CLIP_STATS: dict = {}       # 파트 이름 → {"sum": 겹친 채 더한 부피, "union": 합집합 부피} mm³ (보고용)


def clip_mods(P, mods, what=""):
    """modifier 솔리드를 파트 P 와 교차 → (교차 솔리드 목록, 부피 mm³). 불리언 실패한 것은 원래 솔리드 부피를 씀(과대).
       rev3.3: 부피 = 교차 솔리드들의 **합집합** 부피 (겹치는 modifier — 나사 기둥 ⊂ 패드, 링 ∩ 웨브, 너클 ∩ 뿌리 — 를 두 번 세지 않음).
       합치기 실패면 단순 합 (과대, 보수적)."""
    out, v = [], 0.0
    for m in mods:
        if m is None:
            continue
        try:
            s = [x for x in _sols(P.intersect(m)) if x.volume > 1e-3]
            if s:
                out += s
                v += sum(cl.acc_volume(x) for x in s)
        except Exception:  # noqa: BLE001
            out.append(m)
            v += cl.acc_volume(m)
    vu = v
    if len(out) > 1:
        try:
            u = out[0].fuse(*out[1:])
            vu = sum(cl.acc_volume(x) for x in _sols(u))
            if not 0 < vu <= v + 1.0:
                vu = v
        except Exception:  # noqa: BLE001
            vu = v
    CLIP_STATS[what] = {"sum_mm3": round(v, 1), "union_mm3": round(vu, 1)}
    return out, round(vu, 1)


def tube_cut(x, z, D, y_tube0, y_tube1, ya, yb, label):
    """조각 [ya, yb] 안의 튜브 구멍 (꽉 찬 날개라 칼라·웨브 없음): (cuts, hw). 조각 안에서 끝나면 막힌 끝"""
    R = (D + cl.BORE_CLR) / 2
    t0, t1 = max(ya, y_tube0), min(yb, y_tube1)
    if t1 <= t0:
        return [], []
    cuts = [cyl_y(x, z, R, t0 - 1, t1 if t1 < yb else t1 + 1)]
    hw = [("bore", (x, t0, z), (0, 1, 0), dict(label=f"{label} Ø{D:g} (Ø{D + cl.BORE_CLR:.1f})" + (f", blind end y {t1:g}" if t1 < yb else ""),
                                              d=round(D + cl.BORE_CLR, 2)))]
    return cuts, hw


def tube_mods(x, z, D, y_tube0, y_tube1, ya, yb, web_w=0.0):
    """rev3.3 3 %: 튜브 구멍 modifier — 조각 안 구간 양 끝 링 (두께 SOCK_T, 길이 SOCK_L; 막힌 끝은 끝 너머 SOCK_T 까지 덮음)
       + web_w > 0 이면 웨브 (x = 축, 폭 web_w, 구멍 위·아래 z ± 40 → clip_mods 가 외피까지 자름, 조각 안 구간 전체)"""
    R = (D + cl.BORE_CLR) / 2
    t0, t1 = max(ya, y_tube0), min(yb, y_tube1)
    if t1 <= t0:
        return []
    ln = min(SOCK_L, (t1 - t0) / 2)
    e1 = 1.0 if t1 >= yb else SOCK_T            # 막힌 끝: 끝면 너머 SOCK_T (튜브 끝이 닿는 바닥)
    out = [cyl_y(x, z, R + SOCK_T, t0 - 1.0, t0 + ln), cyl_y(x, z, R + SOCK_T, t1 - ln, t1 + e1)] if SOCK_T > 0 and SOCK_L > 0 else []
    if web_w > 0:
        out.append(box(x - web_w / 2, x + web_w / 2, t0 - 1.0, t1 + e1, z - 40.0, z + 40.0))
    return out


# ------------------------------------------------------------------ 겹침 이음 (날개 조각끼리 · N 양 끝)
def lap_A(g, c, s=+1, tag=""):
    """A 쪽 (혀): (혀 솔리드, 인서트 구멍, hw, modifier). tag 가 '-' 로 끝나면 id = tag + 번호 (rev3 노드 id 와 같게)"""
    oml = cl.wing_segment(g, c - s * 45.0, c + s * 25.0)
    tg = [isect(L.tongue(g, x, c, s, anchor=True), oml, "tongue") for x in L.TONGUE_X]
    cuts = [L.insert_cut(g, x, c, s) for x in L.TONGUE_X]
    hw = cl.HwLog()
    for i, x in enumerate(L.TONGUE_X):
        L.insert_rec(g, x, c, s, hw, f"{tag}{i + 1}" if tag.endswith("-") else f"{tag}@R-{i + 1}")
    # rev3.3 3 %: modifier = 혀 + 닻 전체 (외피까지). TONGUE_ANCHOR_MOD False 면 옛 혀 몸통만
    return tg, cuts, hw.items, (list(tg) if TONGUE_ANCHOR_MOD else [tongue_mod(g, x, c, s) for x in L.TONGUE_X])


def tongue_mod(g, x, c, s):
    """A 쪽 modifier (rev3.1~3.3 5 %) = 혀 몸통 (뿌리면 안 LA 까지, 높이 P..P+TT) — 겉면 쪽 닻 쐐기는 gyroid 그대로"""
    pl = L.lap_frame(g, x, c, s)
    vr, ve = -L.VI, L.LT - L.VI
    return L._prism(pl, s, L.TW, [(ve, L.P), (ve, L.P + L.TT), (vr - L.LA, L.P + L.TT), (vr - L.LA, L.P)])


def joint_mod(g, x, c, s, gap=0.0):
    """B 쪽 modifier = 나사 축 둘레 기둥 r JOINT_MOD_R (겉면 → 패드 윗면 P = 머리 자리 + 머리 밑 바닥 2.0)"""
    pl = L.lap_frame(g, x, c, s)
    return Solid.make_cylinder(JOINT_MOD_R, L.P + 1.0, Plane(origin=pl.origin - pl.z_dir * 1.0, z_dir=pl.z_dir))


def lap_B(g, c, s=+1, tag="", gap=0.0, rec=None):
    """B 쪽 (패드): (패드, 혀 자리·나사 구멍, hw, modifier). 꽉 찬 날개라 패드는 이미 속에 있음 → modifier 로만 씀"""
    pads = [L.pad(g, x, c, s, gap=gap) for x in L.TONGUE_X]
    cuts, hw = [], cl.HwLog()
    for i, x in enumerate(L.TONGUE_X):
        cuts += [L.envelope(g, x, c, s, gap=gap), L.screw_cut(g, x, c, s)]
        if rec is None:
            L.screw_rec(g, x, c, s, hw, f"{tag}@R-{i + 1}", f"wing segment joint y {c:g}")
    if rec is not None:
        rec(g, hw)
    mods = [m for x in L.TONGUE_X for m in joint_zone_mods(g, x, c, s, gap)]
    return pads, cuts, hw.items, mods


def joint_zone_mods(g, x, c, s, gap=0.0):
    """B 쪽 이음 modifier (rev3.3 3 %): 나사 기둥 r 5 + 패드 (L.pad, 외피 → 혀 아랫면) + 혀 자리 (envelope) 옆·위 둘레 JOINT_SHELL_T.
       혀 자리 벽이 1줄 + 3 % 가 아니라 꽉 찬 상자 → 혀의 위·옆 힘이 외피로 감 (조각 끝 리브 구실). clip_mods 가 B 외형으로 자름"""
    pl = L.lap_frame(g, x, c, s)
    t = JOINT_SHELL_T
    out = [joint_mod(g, x, c, s, gap)] + ([L.pad(g, x, c, s, gap=gap)] if JOINT_PAD_MOD else [])
    if t <= 0:
        return out
    vb = -L.VI + gap - 1.0
    ve = L.LT - L.VI + L.CLR
    shell = L._prism(pl, s, L.TW + 2 * L.CLR + 2 * t, [(vb, L.P - 0.5), (ve + t, L.P - 0.5), (ve + t, L.P + L.TT + L.CLR + t), (vb, L.P + L.TT + L.CLR + t)])
    return out + [shell]


def pocket_floor_mod(g, x, c, s, gap=0.0):
    """출력 리뷰 D4: B 쪽 혀 주머니(envelope) 깊은 끝 바닥 아래 POCKET_FLOOR_T 판 (주머니 폭·높이 + 0.5 둘레). 세워 출력 때 위쪽 끝 주머니의
       바닥이 3 % 채움 위 다리가 아니라 100 % 위에 놓임 → 바닥이 평평 → 혀 끝 틈 0.3 유지. clip_mods 가 B 외형으로 자름"""
    if POCKET_FLOOR_T <= 0:
        return None
    pl = L.lap_frame(g, x, c, s)
    ve = L.LT - L.VI + L.CLR
    return L._prism(pl, s, L.TW + 2 * L.CLR + 1.0, [(ve - 0.05, L.P - 0.5), (ve + POCKET_FLOOR_T, L.P - 0.5),
                                                     (ve + POCKET_FLOOR_T, L.P + L.TT + L.CLR + 0.5), (ve - 0.05, L.P + L.TT + L.CLR + 0.5)])


# ------------------------------------------------------------------ 보조익 칸 (날개 쪽) · 너클
def bay_cuts(lay, ya, yb):
    """조각 [ya, yb] 의 보조익 칸 = x ≥ xh 상자 ∪ 힌지축 원통 r h+gap. 바깥 끝 y2 는 45° (세워 출력 시 천장 오버행 없음)."""
    xh, h, gp, y1, y2, te = lay["xh"], lay["h"], lay["gap"], lay["y1"], lay["y2"], lay["te"]
    X2 = te + TE_EXTRA
    c0, c1 = max(ya - 1, y1), min(yb + 1, y2)
    if c1 <= c0:
        return []
    cuts = [hinge_cyl(lay, h + gp, c0, c1)]
    if ya <= y2 <= yb:
        cuts.append(prism_xy([(xh, c0), (X2, c0), (X2, y2 + X2 - xh), (xh, y2)]))
    else:
        cuts.append(box(xh, X2, c0, c1, 0, 250))
    return cuts


def knuckle(lay, yk):
    """고정면 너클 (y yk ± 3): 칸 앞벽 → 힌지축 띠 (z ± KNUCKLE_R) ∪ 봉 둘레 원통 r KNUCKLE_R. 아래쪽(−y) 45° 받침 (축 앞 1 mm 부터)."""
    xh, h, gp = lay["xh"], lay["h"], lay["gap"]
    p = axis_pt(lay, yk)
    xa = xh - h - gp - 1.0
    w2 = KNUCKLE_W / 2
    xg = xh - KNUCKLE_GUSSET_X
    gus = prism_xy([(xa, yk + w2), (xh + KNUCKLE_R + 1, yk + w2), (xh + KNUCKLE_R + 1, yk - w2), (xg, yk - w2), (xa, yk - w2 - (xg - xa))])
    band = box(xa, xh, yk - w2 - (xg - xa) - 1, yk + w2 + 1, p.Z - KNUCKLE_R, p.Z + KNUCKLE_R)
    cyl = hinge_cyl(lay, KNUCKLE_R, yk - w2 - (xg - xa) - 1, yk + w2 + 1)
    return one(band.fuse(cyl).intersect(gus), "knuckle")


def knuckle_root_mod(lay, yk):
    """너클 뿌리 modifier (리뷰 D3): 칸 앞벽(xa + 1) 앞 KNUCKLE_ROOT_FWD ~ 너클 앞끝 뒤 1.5, 너클 폭, z = 힌지축 ± (h + 1) → clip_mods 가 외형으로 자름 = 위·아래 외피까지"""
    xh, h, gp = lay["xh"], lay["h"], lay["gap"]
    p = axis_pt(lay, yk)
    xa = xh - h - gp - 1.0
    w2 = KNUCKLE_W / 2
    w2 += KNUCKLE_ROOT_SIDE                       # rev3.3 3 %: 너클 폭 양옆 + 2
    return box(xa + 1.0 - KNUCKLE_ROOT_FWD, xa + 1.5, yk - w2, yk + w2, p.Z - h - 1.0, p.Z + h + 1.0)


def knuckle_notch(lay, yk):
    """보조익 노치 (너클 자리, ±25° 돌아도 닿지 않음): 힌지축 앞 전체(x < xh, 아래로 받침 길이만큼 넓게, 위쪽 45°) ∪ 봉 둘레 r 3.5"""
    xh, h, gp = lay["xh"], lay["h"], lay["gap"]
    xa = xh - h - gp - 1.0
    w2 = KNUCKLE_W / 2 + NOTCH_CLR
    xg = xh - KNUCKLE_GUSSET_X
    ylow = yk - KNUCKLE_W / 2 - (xg - xa) - NOTCH_CLR
    xn = xh - h - 3.0
    fwd = prism_xy([(xn, ylow), (xh + 0.01, ylow), (xh + 0.01, yk + w2), (xn, yk + w2 + (xh - xn))])
    yl2 = yk - KNUCKLE_W / 2 - (KNUCKLE_R + MOD_R - KNUCKLE_GUSSET_X) - NOTCH_CLR      # 받침이 r 3.5 안으로 들어오는 만큼 아래로
    cyl = hinge_cyl(lay, MOD_R, yl2, yk + w2)
    top = prism_xy([(xh - 1, yk + w2), (xh + MOD_R + 1, yk + w2), (xh + 1, yk + w2 + MOD_R + 1), (xh - 1, yk + w2 + MOD_R + 1)])
    capr = hinge_cyl(lay, MOD_R, yk + w2 - 0.01, yk + w2 + MOD_R + 1).intersect(top)    # 봉 둘레 노치 천장 45° 쪽 (뒤쪽 r 3.5 오버행 줄임)
    out = fwd.fuse(cyl)
    try:
        out = out.fuse(capr)
    except Exception:  # noqa: BLE001
        pass
    return out


# ------------------------------------------------------------------ 서보 칸 (꽉 찬 날개: 칸·덮개 자리·보스 자리만 파냄)
def servo_tools(lay):
    """국소 좌표 도구 → (cuts, mods, hw_p, hw_c, info, d). 칸 둘레 T_BAY 와 인서트 둘레는 modifier"""
    keeps, cuts, hw_p, hw_c, info, d = servo_local(lay)
    hb = COVER_BOSS_H + cl.INSERT_DEPTH + 1.3
    mods = [("cyl", (0.0, v, -1.0), (0, 0, 1), cl.INSERT_BOSS_D / 2 + 1.0, hb + 1.0) for v in d["vs"]]   # 덮개 인서트 둘레 기둥 r 5.1
    # rev3.3 3 %: 칸 둘레 T_BAY 껍질 (keeps[0] = 칸 + 0.9 → clip 하면 껍질만) + 덮개 자리 띠 (keeps[1] = 덮개 + 3, 깊이 T_COVER + 0.9)
    #   — 서보 몸통·귀가 누르는 칸 벽과 덮개 가장자리가 3 % 위에 1줄로만 서지 않게
    if SERVO_BAY_MOD:
        mods.append(keeps[0])
    if SERVO_SEAT_MOD:
        mods.append(keeps[1])
    return cuts, mods, hw_p, hw_c, info, d


def channel_cuts(g, lay, x0, x1):
    """날개 아랫면 푸시로드 홈 (iface_ctrl.PUSHROD_CHANNEL, 가운데 y = horn_y) + 겉면 쪽 45° 모따기"""
    yc = lay["horn_y"]
    W, D = IC.PUSHROD_CHANNEL["W"], IC.PUSHROD_CHANNEL["D"]
    return [surf_strip(g, yc - W / 2, yc + W / 2, x0, x1 + 1.0, -1.5, D), chamfer_strip(g, yc + W / 2, x0, x1 + 1.0, CH_CHANNEL)]


# ------------------------------------------------------------------ 피토 (CR-P1): 소켓 · 센서 칸 · 덮개 · 배선 통로 — 모든 값은 iface_pitot
def pitot_piece(g) -> str:
    return PT.piece_at(g, PT.STATION_Y, "R")


def _x_prism_on_lower(lo, x0, x1, w_bot, z_top, y0, y1, n=12):
    """아랫면(lo) + w_bot 에서 평평한 z_top 까지, x0..x1 × y0..y1"""
    xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    return prism_xz([(x, lo(x) + w_bot) for x in xs] + [(x1, z_top), (x0, z_top)], y0, y1)


def prism_yz(pts, x0, x1) -> Solid:
    """yz 다각형 → x0..x1 기둥"""
    f = Face(Wire.make_polygon([Vector(x0, y, z) for y, z in pts], close=True))
    return Solid.extrude(f, (x1 - x0, 0, 0))


def pitot_roof_fn(g):
    """칸 지붕 z(x) = 칸 y 범위의 윗면 최저 − PT_ROOF_WALL, 최소 iface BAY_ROOF_Z (리뷰 D1·D2)"""
    ups = [g.wing_surf(y)[0] for y in (PT_BAY_Y0, PT.STATION_Y, PT.BAY_Y[1])]
    return lambda x: max(PT.BAY_ROOF_Z, min(u(x) for u in ups) - PT_ROOF_WALL)


def pitot_cover_spec(g, side="R") -> dict:
    """iface_pitot.cover() 와 같은 규칙, 칸 안쪽 벽만 PT_BAY_Y0 (리뷰 D2), 나사 안쪽 거리 PT_COVER_SCREW_IN (rev3.3 리뷰 D1)"""
    s = 1 if side == "R" else -1
    sy = (PT_BAY_Y0 - PT_COVER_SCREW_IN, PT.BAY_Y[1] + PT_COVER_SCREW_IN)       # 리뷰 D1: 5.0 → 6.2 (보스 자리 ↔ 칸 벽 1.2)
    cy = (sy[0] - PT.COVER_EDGE, sy[1] + PT.COVER_EDGE)
    cx = (PT.BAY_X[0] - PT.COVER_LIP, PT.BAY_X[1] + PT.COVER_LIP)
    screws = []
    for k, yv in enumerate(sy):
        _, lo = g.wing_surf(yv)
        screws.append({"id": f"pitot_{side}-cov-{k + 1}", "pos": (PT.COVER_SCREW_X, s * yv, round(lo(PT.COVER_SCREW_X), 2))})
    return {"x": cx, "y": tuple(sorted((s * cy[0], s * cy[1]))), "screws": screws,
            "drain": {"d": PT.DRAIN["d"], "pos": (PT.DRAIN["pos_xy"][0], s * PT.DRAIN["pos_xy"][1])}}


def pitot_tube_path(g) -> dict:
    """실리콘 튜브 길 (리뷰 D1): 관 뒤끝 x 446 → 멈춤 턱 Ø8.4 (x 446–448) → 수평면 R 10 90° 굽힘 (중심 (448, 735)) → −y 로 센서 바브.
       2가닥은 위아래로 겹쳐 (z 80 ± 1.75) 같은 반지름으로 돔 → 모든 점 z 그대로 (낮은 점 없음, 오르막 규칙 = 수평)."""
    xa = PT_TUBE_END_X + PT_STOP_L
    cy = PT.STATION_Y - PT_TUBE_R
    return {"x_start": PT_TUBE_END_X, "arc_x0": xa, "centre": (xa, cy), "R": PT_TUBE_R, "end": (xa + PT_TUBE_R, cy),
            "z": PT.AXIS_Z, "strands_z": (PT.AXIS_Z - PT_TUBE_PITCH / 2, PT.AXIS_Z + PT_TUBE_PITCH / 2),
            "outer_x": xa + PT_TUBE_R + PT_TUBE_OD / 2, "len_in_bay": round(PT_STOP_L + math.pi / 2 * PT_TUBE_R, 1),
            "barb_assumed": "센서 바브 = 판과 나란한 방향(radial, +y) z ≈ 80, x ≈ 458 [추정 — DLVR 'radial barbed' 패키지, 구매 후 실측]"}


def tube_sector(tp, r_in, r_out, z0, z1, n=24) -> Solid:
    """튜브 길 굽힘 구간의 고리 부채꼴 (90° → 0°) 기둥"""
    cx, cy = tp["centre"]
    a = [math.pi / 2 * (1 - i / n) for i in range(n + 1)]
    pts = [(cx + r_out * math.cos(t), cy + r_out * math.sin(t)) for t in a] + [(cx + r_in * math.cos(t), cy + r_in * math.sin(t)) for t in reversed(a)]
    return prism_xy(pts, z0, z1)


def pitot_tools(g) -> dict:
    """오른쪽 피토 칸 조각(OR2)의 cuts / mods / hw 와 덮개 pitot_cover_R (기체 좌표). 왼쪽 = 거울.
       iface_pitot 값에 리뷰 수정 (D1 관 끝 446 · 튜브 길, D2 칸 안쪽 벽 698 · 기울어진 지붕, D3 modifier 줄임, D5 코 칼날, D6 멈춤 턱, D7 물방울)."""
    so = PT.socket(g, "R")
    cv = pitot_cover_spec(g, "R")
    yS, zA = PT.STATION_Y, PT.AXIS_Z
    bx0, bx1 = PT.BAY_X
    by0, by1 = PT_BAY_Y0, PT.BAY_Y[1]
    roof = pitot_roof_fn(g)
    cy0 = PT.CRADLE["y"][0]
    up, lo = g.wing_surf(yS)
    r_full = so["d"] / 2                                   # 10.2 / 2 (연장관 + 0.2)
    r_bite = (PT.PITOT["ext_od"] - PT_BITE) / 2            # 9.8 / 2 (받침·안장 조임)
    r_stop = PT_STOP_D / 2
    xe, xa = PT_TUBE_END_X, PT_TUBE_END_X + PT_STOP_L
    tp = pitot_tube_path(g)
    cuts, mods, hw = [], [], cl.HwLog()
    # 1. 소켓: 앞전 코 → 칸 앞벽 꽉 찬 원통 Ø10.2 + 물방울 지붕 (D7, +y = 세워 출력 때 위)
    x_s0 = so["x"][0]
    cuts.append(cyl_line((x_s0, yS, zA), (bx0 + 0.5, yS, zA), r_full))
    c45 = r_full * math.cos(math.pi / 4)
    yT = yS + r_full + PT_TEARDROP
    bT = r_full * math.sqrt(2) - (r_full + PT_TEARDROP)
    cuts.append(prism_yz([(yS, zA - c45), (yS + c45, zA - c45), (yT, zA - bT), (yT, zA + bT), (yS + c45, zA + c45), (yS, zA + c45)], x_s0, bx0 + 0.5))
    # D5: 코 칼날 — 소켓 위·아래 벽이 PT_NOSE_WALL_MIN 보다 얇은 x 앞쪽은 소켓 폭으로 평평하게 잘라 냄 (열린 곳은 연장관이 채움)
    ys_ = [g.wing_surf(y) for y in (yS - r_full, yS, yS + r_full)]
    xs_ = [x_s0 + 0.05 * i for i in range(int((bx0 - x_s0) / 0.05))]
    x_top = next(x for x in xs_ if min(u(x) for u, _ in ys_) - (zA + r_full) >= PT_NOSE_WALL_MIN)
    x_bot = next(x for x in xs_ if (zA - r_full) - max(l(x) for _, l in ys_) >= PT_NOSE_WALL_MIN)
    cuts.append(box(x_s0 - 2, x_top, yS - r_full, yS + r_full, zA, zA + 30))
    cuts.append(box(x_s0 - 2, x_bot, yS - r_full, yS + r_full, zA - 30, zA))
    hw.add("bore", (x_s0, yS, zA), (1, 0, 0), id="pitot_R-socket", label=f"pitot extension tube socket Ø{PT.PITOT['ext_od']:g} carbon (Ø{so['d']:.1f}, teardrop +y) "
           f"LE → bay x {bx0:g}, cradle Ø{2 * r_bite:.1f} x {bx0:g}–{xe:g}, stop Ø{PT_STOP_D:.1f} x {xe:g}–{xa:g} [CR-P1 확인 필요]", d=round(so["d"], 2), length=round(bx0 - x_s0, 1))
    # 2. 센서 칸 (아랫면으로 열림, 지붕 = 윗면 − 2) − 받침(y ≥ 739, z ≥ 축 + 0.1, 칸 x 전체 = 앞·뒤 벽에 걸친 다리)
    n = 14
    xs = [bx0 + (bx1 - bx0) * i / n for i in range(n + 1)]
    pocket = prism_xz([(x, lo(x) - 3.0) for x in xs] + [(x, roof(x)) for x in reversed(xs)], by0, by1)
    pocket = one(pocket.cut(box(bx0 - 1, bx1 + 1, cy0, by1 + 1, zA + PT_SPLIT, zA + 40)), "pitot pocket - cradle")
    cuts.append(pocket)
    cuts.append(cyl_line((bx0 - 0.5, yS, zA), (xe, yS, zA), r_bite))           # 받침 관 홈 (관을 뭄)
    cuts.append(cyl_line((xe - 0.01, yS, zA), (xa + 0.5, yS, zA), r_stop))     # D6 멈춤 턱 (관 뒤끝이 닿음)
    # D1 튜브 길: 굽힘 고리 부채꼴 (반지름 R ± (1.75 + 0.5), z 축 ± (3.5 + 0.5)) — 받침 속을 지나는 모델 통로
    hz = PT_TUBE_PITCH / 2 + PT_TUBE_OD / 2 + PT_TUBE_GAP
    hr = PT_TUBE_OD / 2 + PT_TUBE_GAP
    cuts.append(tube_sector(tp, PT_TUBE_R - hr, PT_TUBE_R + hr, zA - hz, zA + hz))
    hw.add("hole", ((bx0 + bx1) / 2, (by0 + by1) / 2, PT.BAY_ROOF_Z), (0, 0, -1), id="pitot_R-bay",
           label=f"airspeed sensor bay x {bx0:g}–{bx1:g} y {by0:g}–{by1:g} roof = upper − {PT_ROOF_WALL:g} (≥ z {PT.BAY_ROOF_Z:g}) "
                 f"({PT.SENSOR['model'].split(' (')[0]}, CR-P1), tube path R{PT_TUBE_R:g} x {xa:g}–{tp['outer_x']:g}")
    # 3. 덮개 자리 (아랫면에서 T_COVER, 둘레 0.2) + 덮개 보스 자리 + 인서트 (위로)
    (cx0, cx1), (yc0, yc1) = cv["x"], cv["y"]
    c = PT_COV_CLR
    cuts.append(surf_strip(g, yc0 - c, yc1 + c, cx0 - c, cx1 + c, -3.0, PT.COVER_T))
    for k, sc in enumerate(cv["screws"]):
        xs1, ys1, zs1 = sc["pos"]
        cuts.append(Solid.make_cylinder(COVER_BOSS_D / 2 + 0.2, COVER_BOSS_H + 3.0, Plane(origin=(xs1, ys1, zs1 - 3.0), z_dir=(0, 0, 1))))
        p_ins = Vector(xs1, ys1, zs1 + COVER_BOSS_H)
        cuts.append(cl.insert_hole(p_ins, (0, 0, 1)))
        hw.add("insert", p_ins, (0, 0, 1), id=sc["id"], label="M3 insert (pitot cover)", d=cl.INSERT_D, depth=cl.INSERT_DEPTH, chamfer=cl.INSERT_CHAMFER)
        mods.append(Solid.make_cylinder(cl.INSERT_BOSS_D / 2 + 1.0, COVER_BOSS_H + cl.INSERT_DEPTH + 2.3, Plane(origin=(xs1, ys1, zs1 - 1.0), z_dir=(0, 0, 1))))
    # 4. modifier 100 % (D3 줄임): 소켓 링 3 mm (코 x < 425) / 2 mm (그 뒤 → 칸 + 2), 칸 둘레 0.9 껍질, 받침 관 홈 · 멈춤 턱 둘레 2 mm 띠
    mods.append(cyl_line((x_s0, yS, zA), (PT_RING_NOSE_X, yS, zA), r_full + so["ring_mod100"]))
    mods.append(cyl_line((PT_RING_NOSE_X, yS, zA), (bx0 + 2.0, yS, zA), r_full + PT_RING_AFT))
    wm = PT.bay(g, "R")["wall_mod100"]
    xm_ = [bx0 - wm + (bx1 - bx0 + 2 * wm) * i / n for i in range(n + 1)]
    outer = prism_xz([(x, lo(x) - 3.0) for x in xm_] + [(x, roof(min(max(x, bx0), bx1)) + wm) for x in reversed(xm_)], by0 - wm, by1 + wm)
    inner = prism_xz([(x, lo(x) - 4.0) for x in xs] + [(x, roof(x)) for x in reversed(xs)], by0, by1)
    mods.append(one(outer.cut(inner), "pitot bay wall mod"))
    mods.append(cyl_line((bx0 - wm, yS, zA), (xa + 1.0, yS, zA), r_bite + PT_CRADLE_MOD))
    # rev3.3 3 %: 소켓 격벽 (x = 일정 판 = 세워 출력 때 세로 벽) — 연장관 150 mm 지렛대 힘을 소켓 링에서 위·아래 외피로 바로 넘김
    for xb in PT_BULKHEAD_X if PT_BULKHEAD_W > 0 else ():
        if max(x_top, x_bot) + 0.5 < xb - PT_BULKHEAD_W / 2 and xb + PT_BULKHEAD_W / 2 < bx0:
            mods.append(box(xb - PT_BULKHEAD_W / 2, xb + PT_BULKHEAD_W / 2, yS - PT_BULKHEAD_HY, yS + PT_BULKHEAD_HY, zA - 30.0, zA + 30.0))
    # rev3.3 3 %: 덮개 자리 둘레 띠 (덮개 + COVER_SEAT_RING, 아랫면에서 덮개 판 + 0.9) — 덮개 가장자리가 1줄 + 3 % 위에 앉지 않게
    if PT_SEAT_MOD:
        mods.append(surf_strip(g, yc0 - COVER_SEAT_RING, yc1 + COVER_SEAT_RING, cx0 - COVER_SEAT_RING, cx1 + COVER_SEAT_RING, -3.0, PT.COVER_T + 0.9))
    # 5. 덮개 pitot_cover_R: 판 (바깥면 = OML) + 보스 2 + 안장 (연장관 아랫반원 Ø9.8 + 멈춤 턱 Ø8.4) − 나사 구멍 · 배수
    plate = isect(surf_strip(g, yc0, yc1, cx0, cx1, -3.0, PT.COVER_T), cl.wing_segment(g, yc0 - 5, yc1 + 5), "pitot cover plate")
    adds = [Solid.make_cylinder(COVER_BOSS_D / 2, COVER_BOSS_H - 0.5, Plane(origin=(sc["pos"][0], sc["pos"][1], sc["pos"][2] + 0.5), z_dir=(0, 0, 1)))
            for sc in cv["screws"]]
    sx0, sx1 = bx0 + PT_SADDLE_X0, xa
    saddle = _x_prism_on_lower(lo, sx0, sx1, PT.COVER_T - 0.6, zA - PT_SPLIT, cy0 + c, by1 - c, n=8)
    saddle = one(saddle.cut(cyl_line((sx0 - 1, yS, zA), (xe, yS, zA), r_bite)), "pitot saddle")
    saddle = one(saddle.cut(cyl_line((xe - 0.01, yS, zA), (sx1 + 1, yS, zA), r_stop)), "pitot saddle stop")
    adds.append(saddle)
    cover = one(plate.fuse(*adds), "pitot cover adds")
    ccut = [cl.clearance_hole(Vector(*sc["pos"]), (0, 0, 1), length=COVER_BOSS_H) for sc in cv["screws"]]
    dx, dy = cv["drain"]["pos"]
    ccut.append(Solid.make_cylinder(cv["drain"]["d"] / 2, 10.0, Plane(origin=(dx, dy, lo(dx) - 3.0), z_dir=(0, 0, 1))))
    cover = one(cover.cut(*ccut), "pitot cover cuts")
    hwc = cl.HwLog()
    for sc in cv["screws"]:
        hwc.add("screw", sc["pos"], (0, 0, 1), id=sc["id"], label=f"M3x{SCREW_LEN} SHCS pitot cover (lower surface, head flush)",
                d=cl.SCREW_D, length=COVER_BOSS_H, screw_len=SCREW_LEN, head_surface="lower", counterbore=[cl.CBORE_D, cl.CBORE_DEPTH])
    hwc.add("hole", (dx, dy, lo(dx)), (0, 0, 1), id="pitot_R-drain", label=f"drain Ø{cv['drain']['d']:g}", d=cv["drain"]["d"])
    info = {"piece": pitot_piece(g), "socket_x": [x_s0, bx0], "teardrop_tip_y": round(yT, 2), "nose_cut_x": {"top": round(x_top, 2), "bottom": round(x_bot, 2)},
            "cradle": {"x": [bx0, bx1], "y": [cy0, by1], "z_from": zA + PT_SPLIT, "bite_d": 2 * r_bite, "bite_x": [bx0, xe]},
            "stop": {"x": [xe, xa], "d": PT_STOP_D}, "tube_path": tp,
            "bay": {"x": [bx0, bx1], "y": [by0, by1], "roof_z": {f"{x:g}": round(roof(x), 2) for x in (bx0, 441.0, 448.0, 455.0, bx1)}},
            "cover": {"x": [cx0, cx1], "y": [yc0, yc1], "t": PT.COVER_T},
            "saddle": {"x": [sx0, sx1], "y": [cy0 + c, by1 - c], "z_top": zA - PT_SPLIT, "bite_d": 2 * r_bite},
            "cover_screws": [sc["pos"] for sc in cv["screws"]], "drain": [dx, dy],
            "plug_zone": {"y": [by0, PT.SENSOR_ZONE_Y[0]], "plug": PT_PLUG}}
    return {"cuts": cuts, "mods": mods, "hw": hw, "cover": cover, "hw_cover": hwc, "info": info}


def pitot_mouth_chamfer(cd) -> float:
    """리뷰 D2: 칸 안쪽 벽 입구 챔퍼 = min(통로 챔퍼 0.8, 통로 x − 칸 앞벽 x − r − PT_MOUTH_GAP) → 0.4"""
    return min(cd["chamfer"], (cd["x"] - PT.BAY_X[0]) - cd["d"] / 2 - PT_MOUTH_GAP)


def conduit_tools(g, ya, yb):
    """조각 [ya, yb] 안의 피토 배선 통로 Ø10 (x 440, z 84, 날개폭 직선) + 이음 면 · 칸 입구 0.8 × 45° 챔퍼 → (cuts, hw)"""
    cd = PT.conduit(g, "R")
    x, z, r, ch = cd["x"], cd["z"], cd["d"] / 2, cd["chamfer"]
    y_lo, y_hi = min(cd["y"]), PT_BAY_Y0                   # 동체 끝 리브 104.2 … 칸 안쪽 벽 698 (리뷰 D2)
    t0, t1 = max(ya, y_lo), min(yb, y_hi)
    if t1 <= t0:
        return [], []
    cuts = [cyl_y(x, z, r, t0 - 1.0, t1 + 1.0)]
    ends = []                                              # (면 y, 조각 속 방향 s)
    if ya >= y_lo - 0.5:
        ends.append((ya, +1))
    if yb <= y_hi + 0.5:
        ends.append((yb, -1))
    elif ya < y_hi < yb:
        ends.append((y_hi, -1))                            # 칸 안쪽 벽 입구 (칸 = +y 쪽 공기)
    for f, s in ends:
        e = PT_CH_EXT
        if abs(f - y_hi) < 1e-6 and ya < y_hi < yb:        # 리뷰 D2: 칸 안쪽 벽 입구 — 챔퍼 줄이고 칸 쪽은 원기둥 (앞벽 x 434 를 파지 않음)
            cm = pitot_mouth_chamfer(cd)
            cuts.append(Solid.make_cone(r + cm, r, cm, Plane(origin=(x, f, z), z_dir=(0, s, 0))))
            cuts.append(cyl_y(x, z, r + cm, f - 0.01, f + e))
            continue
        cuts.append(Solid.make_cone(r + ch + e, r, ch + e, Plane(origin=(x, f - s * e, z), z_dir=(0, s, 0))))
    hw = [("hole", (x, t0, z), (0, 1, 0), dict(id="pitot_R-conduit", label=f"pitot sensor cable conduit Ø{cd['d']:g} (x {x:g}, z {z:g}) y {t0:g}–{t1:g}, "
                                                                          f"chamfer {ch:g}x45 at {[round(f, 1) for f, _ in ends]}", d=cd["d"]))]
    return cuts, hw


# ------------------------------------------------------------------ 날개 조각 (꽉 찬)
def solid_piece(g, name, ya, yb, adds, cuts, post=(), post_cuts=()):
    """P = (날개 외형 [ya, yb] ∪ 혀) − 구멍 ∪ 너클 − 힌지봉 구멍"""
    P = cl.wing_segment(g, ya, yb)
    if adds:
        P = one(P.fuse(*adds), f"{name} adds")
    if cuts:
        P = one(P.cut(*cuts), f"{name} cuts")
    if post:
        P = one(P.fuse(*post), f"{name} post")
    if post_cuts:
        P = one(P.cut(*post_cuts), f"{name} post cuts")
    return P


def centre_part(g, lay):
    ya, yb = lay["centre"]
    t0 = time.time()
    cuts, hwb = [], []
    tmods = []
    for (x, z, D), lab, ww in ((lay["spar_c"], "centre spar", SPAR_WEB_W), (lay["rod_c"], "rear tube", REAR_WEB_W)):
        c, h_ = tube_cut(x, z, D, ya - 10, yb + 10, ya, yb, lab)
        cuts += c
        hwb += h_
        tmods += tube_mods(x, z, D, ya - 10, yb + 10, ya, yb, ww)
    xw, zw, dw = lay["wire"]
    cuts.append(cyl_y(xw, zw, dw / 2, ya - 1, yb + 1))
    oml = cl.wing_segment(g, ya, yb)
    cuts += F.wing_cuts(g, 1) + L.c3_cuts(g)
    pc, phw = conduit_tools(g, ya, yb) if PITOT_ON else ([], [])
    cuts += pc
    hwb += phw
    mods = [m for x in L.TONGUE_X for m in joint_zone_mods(g, x, F._root(1), 1, F.GAP)] +         [m for x in L.TONGUE_X for m in joint_zone_mods(g, x, L.NODE_IN_Y, -1, L.NODE_IN_GAP)] + tmods +         [pocket_floor_mod(g, x, L.NODE_IN_Y, -1, L.NODE_IN_GAP) for x in L.TONGUE_X]   # 바깥 끝 = 세워 출력 때 위 (C 만 위쪽 끝에 주머니)
    mods = [m for m in mods if m is not None]
    P = solid_piece(g, "wing_CR", ya, yb, [], cuts)
    hw = cl.HwLog()
    F.wing_screw_hw(g, 1, hw)
    L.c3_screw_hw(g, hw)
    for kind, p, d, spec in hwb:
        hw.add(kind, p, d, **spec)
    hw.add("hole", (xw, ya, zw), (0, 1, 0), label=f"wire pass Ø{dw:g} (through)", d=dw)
    _ = oml
    return P, hw, mods, {"time_s": round(time.time() - t0, 1), "span": [ya, yb]}


def tube_end_mod(x, z, y0, y1):
    """리뷰 D2: 튜브 끝 받침 modifier = 슬리브 r TUBE_END_MOD_R + 세로 웨브 (폭 TUBE_END_WEB, z ± 30 → clip_mods 가 외피까지 자름)"""
    return [cyl_y(x, z, TUBE_END_MOD_R, y0, y1), box(x - TUBE_END_WEB / 2, x + TUBE_END_WEB / 2, y0, y1, z - 30.0, z + 30.0)]


def node_part(g, lay):
    """wing_NR (y node_in_y .. node_face_y): 혀 2 + 2, 클램프 창 2개, 클램프 혀 주머니 + M3×8 2개, 스파·뒤 튜브·배선 구멍"""
    ya, yb = lay["node"]
    t0 = time.time()
    S, n = g.spar, g.K.node
    nc = L.node_clamps(g)
    cuts, hwb, mods = [], [], []
    xs, zs, Dc = lay["spar_c"]
    yC = float(S.LenC) / 2
    c, h_ = tube_cut(xs, zs, Dc, ya - 10, yC, ya, yb, "centre spar end")
    cuts += c
    hwb += h_
    mods += tube_mods(xs, zs, Dc, ya - 10, yC, ya, yb, SPAR_WEB_W)
    xo, zo, Do = lay["spar_o"]
    c, h_ = tube_cut(xo, zo, Do, yC, yb + 10, ya, yb, "outer spar (Ø25.2 클램프 소켓은 노드 담당)")
    cuts += c
    hwb += h_
    mods += tube_mods(xo, zo, Do, yC, yb + 10, ya, yb, SPAR_WEB_W)
    xr, zr, Dr = lay["rod_c"]
    yRc = L.rear_centre_end_y(g)           # rev3.1 통합 (리뷰 D2): 중앙 뒤 튜브가 뒤 클램프를 지나 y 400 까지 (iface)
    c, h_ = tube_cut(xr, zr, Dr, ya - 10, yRc, ya, yb, "centre rear tube end (through rear clamp)")
    cuts += c
    hwb += h_
    mods += tube_mods(xr, zr, Dr, ya - 10, yRc, ya, yb, REAR_WEB_W)
    if c:                                  # 튜브 끝 받침 = 100 % 슬리브 (중앙 튜브 끝 ↔ 바깥 튜브 뿌리 사이 짝힘), 클램프 창 바깥쪽만
        mods += tube_end_mod(xr, zr, float(nc["rear"]["y"][1]) + L.CLAMP_WIN_CLR + 0.5, yRc + 2.0)
    xr2, zr2, _ = lay["rod_o"]
    c, h_ = tube_cut(xr2, zr2, Dr, float(n.yOut - n.insR), yb + 10, ya, yb, "outer rear tube end")
    cuts += c
    hwb += h_
    mods += tube_mods(xr2, zr2, Dr, float(n.yOut - n.insR), yb + 10, ya, yb, REAR_WEB_W)
    if c:
        mods += tube_end_mod(xr2, zr2, float(n.yOut - n.insR) - 2.0, yb + 0.5)
    xw, zw, dw = lay["wire"]
    cuts.append(cyl_y(xw, zw, dw / 2, ya - 1, yb + 1))
    pc, phw = conduit_tools(g, ya, yb) if PITOT_ON else ([], [])
    cuts += pc
    hwb += phw
    # 혀: 안쪽 → C (node_in_y, −y), 바깥 → O1 (node_face_y, +y)
    adds = []
    hw_items = []
    for c_, s_, tag in ((L.node_in_y(g), -1, "node_R-C3-"), (L.node_face_y(g), +1, "node_R-OR1-")):
        tg, ic, hi, md = lap_A(g, c_, s_, tag)
        adds += tg
        cuts += ic
        hw_items += hi
        mods += md
    # 클램프 창 (외곽 + 0.3, 위아래 관통) · 혀 주머니 · 아랫면 M3×8
    win = []
    clr = L.CLAMP_WIN_CLR
    for kind in ("main", "rear"):
        k = nc[kind]
        (x0, x1), (y0, y1) = k["x"], k["y"]
        win.append({"id": k["id"], "x": [round(x0 - clr, 2), round(x1 + clr, 2)], "y": [round(y0 - clr, 2), round(y1 + clr, 2)]})
        cuts.append(box(x0 - clr, x1 + clr, y0 - clr, y1 + clr, 0, 250))
    hw = cl.HwLog(list(hw_items))
    for i, (tb, sc) in enumerate(zip(nc["main"]["skin_tabs"], nc["main"]["skin_screws"])):
        (cx, cy, cz), (sx, sy, sz) = tb["centre"], tb["size"]
        c2 = CLAMP_POCKET_CLR
        cuts.append(box(cx - sx / 2 - c2, cx + sx / 2 + c2, cy - sy / 2 - c2, cy + sy / 2 + c2, cz - sz / 2 - c2, cz + sz / 2 + c2))
        pos = Vector(*sc["pos"])
        cuts.append(cl.clearance_hole(pos, (0, 0, 1), length=L.P, counterbore=True))
        mods.append(Solid.make_cylinder(6.0, L.P + 0.5, Plane(origin=pos - Vector(0, 0, 1.0), z_dir=(0, 0, 1))))
        hw.add("screw", pos, (0, 0, 1), id=f"{nc['main']['id']}-skin-{i + 1}", label="M3x8 SHCS wing_N lower surface -> node clamp tab insert (parts_nodes)",
               d=cl.SCREW_D, length=L.P, screw_len=SCREW_LEN, head_surface="lower", counterbore=[cl.CBORE_D, cl.CBORE_DEPTH])
    P = solid_piece(g, "wing_NR", ya, yb, adds, cuts)
    for kind, p, d, spec in hwb:
        hw.add(kind, p, d, **spec)
    hw.add("hole", (xw, ya, zw), (0, 1, 0), label=f"wire pass Ø{dw:g} (through)", d=dw)
    # 클램프 혀 ↔ 스파 구멍 겹침 (iface 문제 확인용)
    tab_clash = []
    for tb in nc["main"]["skin_tabs"]:
        (cx, cy, cz), (sx, sy, sz) = tb["centre"], tb["size"]
        D_here = Dc if cy < yC else Do
        r = (D_here + cl.BORE_CLR) / 2
        tab_clash.append({"tab_y": cy, "tab_z": [round(cz - sz / 2, 2), round(cz + sz / 2, 2)], "spar_z": [round(zs - r, 2), round(zs + r, 2)],
                          "overlap_z_mm": round(max(0.0, min(cz + sz / 2, zs + r) - max(cz - sz / 2, zs - r)), 2)})
    return P, hw, mods, {"time_s": round(time.time() - t0, 1), "span": [ya, yb], "windows": win, "clamp_tab_vs_spar": tab_clash}


def outer_parts(g, lay):
    segs = lay["outer"]
    cuts_o = lay["outer_cuts"]
    pl = servo_frame(g, lay, 1)
    sc, smods, hw_sp, hw_sc, sinfo, sd = servo_tools(lay)
    xw, zw, dw = lay["wire"]
    xh = lay["xh"]
    hinge_bore = cl.bore(axis_pt(lay, segs[0][0] - 1.0), lay["pB"] - lay["pA"], lay["y2"] + 8.0 - segs[0][0] + 1.0, HA["rod_d"])
    joints = {0: {"B": lap_B(g, L.NODE_FACE_Y, +1, gap=L.NODE_GAP, rec=L.panel_screw_hw)}}
    for k, c in enumerate(cuts_o):
        tag = f"wing{c:g}"
        joints.setdefault(k, {})["A"] = lap_A(g, c, +1, tag)
        joints.setdefault(k + 1, {})["B"] = lap_B(g, c, +1, tag)
    xs_srv = pl.from_local_coords(Vector(sd["u_shaft"] - 4.0, sd["v_arm"], 0)).X
    pt = pitot_tools(g) if PITOT_ON else None
    pt_piece = pitot_piece(g)
    out = {}
    names = [f"wing_OR{k + 1}" for k in range(len(segs))]
    for k, (ya, yb) in enumerate(segs):
        t0 = time.time()
        cuts, hwb, adds, post, mods = [], [], [], [], []
        for (x, z, D), y_end, lab, ww in ((lay["spar_o"], lay["yEnd"], "outer spar", SPAR_WEB_W if SPAR_WEB_OUTER else 0.0), (lay["rod_o"], lay["yRodEnd"], "rear tube", REAR_WEB_W)):
            cc, hh = tube_cut(x, z, D, segs[0][0] - 10, y_end, ya, yb, lab)
            cuts += cc
            hwb += hh
            mods += tube_mods(x, z, D, segs[0][0] - 10, y_end, ya, yb, ww)
        if k == 0 and SPAR_WEB_O1_L > 0 and not SPAR_WEB_OUTER:     # 강도 리뷰 D6: O1 뿌리 쪽만 주 스파 웨브
            xs_, zs_, _ = lay["spar_o"]
            mods.append(box(xs_ - SPAR_WEB_W / 2, xs_ + SPAR_WEB_W / 2, ya - 1.0, min(yb, ya + SPAR_WEB_O1_L), zs_ - 40.0, zs_ + 40.0))
        cuts += bay_cuts(lay, ya, yb)
        # 너클 (조각 y 범위로 자름 — 분할선 위 너클은 두 조각에 반씩)
        knk = [yk for yk in lay["knuckles"] if ya - KNUCKLE_W / 2 - 15 < yk < yb + KNUCKLE_W / 2]
        clipbox = box(xh - 60, xh + 30, ya, yb, 0, 250)
        for yk in knk:
            kn = [x for x in _sols(knuckle(lay, yk).intersect(clipbox)) if x.volume > 1.0]
            post += kn
            mods += kn                 # 너클 = 채움 100 % (6 × 6 띠라 벽 1줄 + 5 % 면 속이 빔)
            mods += [x for x in _sols(knuckle_root_mod(lay, yk).intersect(clipbox)) if x.volume > 1.0]   # 리뷰 D3: 너클 뿌리 → 위·아래 외피까지 100 %
        if ya <= lay["y2"] <= yb:      # 힌지봉 막힌 끝 둘레
            mods.append(hinge_cyl(lay, MOD_R, lay["y2"] - 1, lay["y2"] + 10.0))
        if k == 0:                     # 봉 입구 둘레 (O1 뿌리 → 칸 시작)
            mods.append(hinge_cyl(lay, MOD_R, ya - 0.5, lay["y1"] + 1))
        has_servo = ya < lay["servo"]["servo_y"] < yb
        if k == 0:
            cuts.append(cyl_y(xw, zw, dw / 2, ya - 1, yb + 1))
        elif has_servo:
            cuts.append(cyl_y(xw, zw, dw / 2, ya - 1, lay["servo"]["servo_y"] - 45.0))   # 서보선 Ø8 (칸 → 뿌리 쪽 40) 과 이어짐, 덮개 인서트(y 667) 피함
        if PITOT_ON:
            pc, phw = conduit_tools(g, ya, yb)
            cuts += pc
            hwb += phw
            if names[k] == pt_piece:
                cuts += pt["cuts"]
                mods += pt["mods"]
        if has_servo:
            cuts += [_local_solid(pl, s) for s in sc]
            mods += [_local_solid(pl, s) for s in smods]
            cuts += channel_cuts(g, lay, xs_srv, xh + 0.5)
        jt = joints.get(k, {})
        hw_items = []
        if "B" in jt:
            _pads, cb, hb, mb = jt["B"]
            cuts += cb
            hw_items += hb
            mods += mb
        if "A" in jt:
            tg, ca, ha, ma = jt["A"]
            adds += tg
            cuts += ca
            hw_items += ha
            mods += ma
        P = solid_piece(g, names[k], ya, yb, adds, cuts, post=post, post_cuts=[hinge_bore])
        hw = cl.HwLog(list(hw_items))
        for kind, p, d, spec in hwb:
            hw.add(kind, p, d, **spec)
        hw.add("bore", axis_pt(lay, ya), lay["pB"] - lay["pA"], label=f"aileron hinge rod Ø{HA['rod_d']:g} [확인 필요] (Ø{HA['bore_d']:.1f})"
               + (" entry (root face, covered by wing_N)" if k == 0 else "") + (f" knuckles {[round(y, 1) for y in knk]}" if knk else "")
               + (f", blind end y {lay['y2'] + 8.0:g}" if ya <= lay["y2"] <= yb else ""), d=HA["bore_d"])
        if PITOT_ON and names[k] == pt_piece:
            hw.items += pt["hw"].items
        if has_servo:
            place_hw(pl, hw_sp, hw)
            hw.add("hole", pl.origin, pl.z_dir, label=f"servo bay [확인 필요 B11] {IC.SERVO_CLASS['aileron']['cls']} + pushrod channel "
                   f"{IC.PUSHROD_CHANNEL['W']:g}x{IC.PUSHROD_CHANNEL['D']:g}")
        out[names[k]] = (P, hw, (ya, yb), round(time.time() - t0, 1), mods, knk)
    # 덮개 (국소 → 기체): 판 + 보스, 바깥면 = OML
    cv0, cv1 = sd["cv"]
    cu = sd["cu"]
    plate = prism_local(pl, [(cv0, -3.0), (cv1, -3.0), (cv1, T_COVER), (cv0, T_COVER)], -cu, cu)
    ys = [pl.from_local_coords(Vector(0, v, 0)).Y for v in (cv0 - 5, cv1 + 5)]
    oml_c = cl.wing_segment(g, min(ys), max(ys))
    cover = isect(plate, oml_c, "cover plate")
    bosses = [_local_solid(pl, ("cyl", (0.0, v, 0.5), (0, 0, 1), COVER_BOSS_D / 2, COVER_BOSS_H - 0.5)) for v in sd["vs"]]
    cover = one(cover.fuse(*bosses), "cover bosses")
    ccut = [cl.clearance_hole(pl.from_local_coords(Vector(0, v, 0)), pl.z_dir, length=COVER_BOSS_H) for v in sd["vs"]]
    W = IC.PUSHROD_CHANNEL["W"]
    ccut.append(prism_local(pl, [(sd["v_arm"] - W / 2, -3.0), (sd["v_arm"] + W / 2, -3.0), (sd["v_arm"] + W / 2, T_COVER + 1), (sd["v_arm"] - W / 2, T_COVER + 1)],
                            sd["u_shaft"] - 4.0, cu + 1.0))
    cover = one(cover.cut(*ccut), "cover cuts")
    hwc = place_hw(pl, hw_sc)
    info = {"servo": sinfo, "plane": {"origin": [round(v, 2) for v in pl.origin], "u": [round(v, 4) for v in pl.x_dir], "w": [round(v, 4) for v in pl.z_dir]}}
    if pt:
        info["pitot"] = pt["info"]
    return out, cover, hwc, pl, info, pt


# ------------------------------------------------------------------ 보조익 (꽉 찬)
def ail_spans(lay):
    """보조익 조각 y 범위: 양 끝 y1 / y2 는 끝 틈 2.0, 분할선은 너클(폭 6) + 노치 틈 0.5 양쪽"""
    eg = IC.END_GAP
    half = KNUCKLE_W / 2 + NOTCH_CLR
    edges = [lay["y1"], *lay["ail_cuts"], lay["y2"]]
    return [(round(edges[i] + (eg if i == 0 else half), 2), round(edges[i + 1] - (eg if i == len(edges) - 2 else half), 2)) for i in range(len(edges) - 1)]


def aileron_parts(g, lay):
    """보조익 조각 (오른쪽): 날개 외형 ∩ (x ≥ xh ∪ 힌지축 원통 r h) − 봉 Ø3.2 − 너클 노치 − 핀 구멍 − 혼 주머니·나사 − 푸시로드 홈"""
    xh, h, te = lay["xh"], lay["h"], lay["te"]
    X2 = te + TE_EXTRA
    mid = mid_fn(g)
    sp = ail_spans(lay)
    y2 = lay["y2"]
    k45 = IC.END_GAP * math.sqrt(2)
    hs = {r["id"]: r for r in IC.horn_sites(g)}["horn_ail_R"]
    H = IC.HORN
    out = {}
    gap_seg = KNUCKLE_W + 2 * NOTCH_CLR
    for i, (a0, a1) in enumerate(sp):
        t0 = time.time()
        nm = f"ail_R{i + 1}"
        last = i == len(sp) - 1
        reg = box(xh, X2, a0, a1 + (X2 if last else 0), 0, 250).fuse(hinge_cyl(lay, h, a0, a1))
        body_hi = a1 + (X2 - xh if last else 0)
        body = cl.wing_segment(g, a0, min(body_hi, lay["tip"] - 1.0))
        A = isect(body, reg, nm)
        if last:
            ye = y2 - k45
            A = isect(A, prism_xy([(xh - h - 5, a0 - 1), (X2, a0 - 1), (X2, ye + X2 - xh), (xh, ye), (xh - h - 5, ye)]), nm + " slant")
        cuts = [cl.bore(axis_pt(lay, a0 - 1), lay["pB"] - lay["pA"], a1 - a0 + 2, HA["rod_d"])]
        knk = [yk for yk in lay["knuckles"] if a0 - KNUCKLE_W < yk < a1 + KNUCKLE_W]
        zones = [(a0 - 1, a0 + AIL_ROD_MOD_L), (a1 - AIL_ROD_MOD_L, a1 + 1)]
        for yk in knk:
            w2 = KNUCKLE_W / 2 + NOTCH_CLR
            zones += [(yk - w2 - AIL_ROD_MOD_L, yk - w2 + 0.5), (yk + w2 - 0.5, yk + w2 + AIL_ROD_MOD_L)]
        mods = [hinge_cyl(lay, MOD_R, max(a0 - 1, z0), min(a1 + 1, z1)) for z0, z1 in zones if min(a1 + 1, z1) - max(a0 - 1, z0) > 1.0]
        if AIL_WEB_W > 0:                # rev3.3 3 %: 봉 구멍 위·아래 → 외피 웨브 (x = 힌지축, 조각 전체; 힌지축 기울기 1° 미만이라 z ± 20 상자로 충분)
            mods.append(box(xh - AIL_WEB_W / 2, xh + AIL_WEB_W / 2, a0 - 1, a1 + (X2 - xh if last else 1.0), 40.0, 130.0))
        cuts += [knuckle_notch(lay, yk) for yk in knk]
        hw = cl.HwLog()
        hw.add("bore", axis_pt(lay, a0), lay["pB"] - lay["pA"], label=f"hinge rod Ø{HA['rod_d']:g} [확인 필요] (Ø{HA['bore_d']:.1f}, free rotation), notches at {[round(y, 1) for y in knk]}",
               d=HA["bore_d"])
        depth = (PIN_L - gap_seg) / 2 + 0.5
        for ye, sgn in ((a0, +1), (a1, -1)):
            if (sgn > 0 and i == 0) or (sgn < 0 and last):
                continue
            clr, fit = (PIN_CLR_PRESS, "press fit") if sgn < 0 else (PIN_CLR_SLIP, "slip fit")
            for xd in PIN_DXS:
                xp = xh + xd
                zp = mid(ye, xp)
                y_in = ye + sgn * depth
                cuts.append(cyl_y(xp, zp, (PIN_D + clr) / 2, min(ye - sgn, y_in), max(ye - sgn, y_in)))
                mods.append(cyl_y(xp, zp, PIN_MOD_R, min(ye, y_in + sgn * 1.5) - 1, max(ye, y_in + sgn * 1.5) + 1))
                hw.add("dowel", (xp, ye, zp), (0, sgn, 0), label=f"coupling pin Ø{PIN_D:g}x{PIN_L:g} carbon, hinge+{xd:g} ({fit} Ø{PIN_D + clr:.1f})",
                       d=round(PIN_D + clr, 2), depth=depth)
        horn = None
        yh = hs["centre"][1]
        if a0 < yh < a1:                 # 노출 혼 주머니 (아랫면) + 혼 나사 (윗면에서) + 푸시로드 홈 (보조익 코 → 주머니)
            cx, _, cz = hs["centre"]
            pk = hs["pocket"]
            Lp, Wp = H["L"] + 2 * H["clr"], H["W"] + 2 * H["clr"]
            up, lo = g.wing_surf(yh)
            rx0, rx1 = cx - Lp / 2, cx + Lp / 2
            # 리뷰 D4: 천장 = 주머니 양 끝 중 더 높은 겉면(뒤끝) + pocket → 돌출 ≤ 5.0 모든 곳 (앞 약 4.3). 평평 유지 = 혼 바닥 평면과 맞음, 나사 수직
            z_ceil = max(lo(rx0), lo(rx1)) + pk
            cuts.append(box(rx0, rx1, yh - Wp / 2, yh + Wp / 2, cz - 6.0, z_ceil))
            Wc, Dc = IC.PUSHROD_CHANNEL["W"], IC.PUSHROD_CHANNEL["D"]
            cuts.append(surf_strip(g, yh - Wc / 2, yh + Wc / 2, xh - h - 1.5, rx0 + 1, -1.5, Dc))
            cuts.append(chamfer_strip(g, yh + Wc / 2, xh - h - 1.5, rx0 + 1, CH_CHANNEL))
            xs = hs["screw_x_global"]
            z_bear = z_ceil + H["floor"]                      # 머리 밑 = 주머니 천장 + 바닥 1.6
            z_top = up(xs)
            cb = z_top - z_bear                                # 카운터보어 깊이 (윗면 → 머리 밑)
            p_top = Vector(xs, yh, z_top)
            # 카운터보어 + 겉면 쪽 여유 3 (기울어진 윗면에서 머리 둘레가 깨끗이 나오게)를 한 도구로 (rev3.3 리뷰 D4: 같은 축 · 같은 반지름 원기둥 2개를
            #   따로 빼면 이음선이 겹쳐 ail_R2/L2 STL 비다양체 모서리 4개 — x = 나사 x + 3 의 세로선)
            #   + 도구를 축 둘레로 30° 돌려 원기둥 이음선(+x)이 기울어진 윗면과 만나는 곳의 0.0001 mm 모서리를 없앰
            cuts.append(cl.clearance_hole(Vector(xs, yh, z_top + 3.0), (0, 0, -1), length=cb + 3.0 + H["floor"] + 0.5, counterbore=True,
                                          cb_depth=cb + 3.0).rotate(Axis((xs, yh, 0), (0, 0, 1)), 30))
            mods.append(box(rx0 - 1.6, rx1 + 1.6, yh - Wp / 2 - 1.6, yh + Wp / 2 + 1.6, cz - 6.0, z_ceil + 2.0))    # 주머니 둘레 · 천장 2
            mods.append(Solid.make_cylinder(cl.CBORE_D / 2 + 1.6, z_top - z_ceil + 2.0, Plane(origin=(xs, yh, z_ceil - 0.5), z_dir=(0, 0, 1))))  # 나사 기둥
            hw.add("screw", p_top, (0, 0, -1), id="horn-ail@R", label=f"M3x{SCREW_LEN} SHCS exposed horn (upper surface, head recessed) -> insert in PLA horn (parts_small horn_ail)",
                   d=cl.SCREW_D, length=round(cb + H["floor"], 2), screw_len=SCREW_LEN, head_surface="upper", counterbore=[cl.CBORE_D, round(cb, 2)])
            horn = {"site": "horn_ail_R", "pocket_x": [round(rx0, 2), round(rx1, 2)], "pocket_y": [round(yh - Wp / 2, 2), round(yh + Wp / 2, 2)],
                    "pocket_ceiling_z": round(z_ceil, 2), "pocket_depth_fore_aft": [round(z_ceil - lo(rx0), 2), round(z_ceil - lo(rx1), 2)],
                    "protrude_fore_aft": [round((H["pocket"] + H["protrude"]) - (z_ceil - lo(rx0)), 2), round((H["pocket"] + H["protrude"]) - (z_ceil - lo(rx1)), 2)],
                    "ceiling_above_iface_site": round(z_ceil - (cz + pk), 2),
                    "screw_x": xs, "counterbore_depth": round(cb, 2), "floor_under_head": H["floor"], "engagement_in_horn": round(SCREW_LEN - H["floor"], 2),
                    "thick_at_screw": round(up(xs) - lo(xs), 2), "protrude_nominal": hs["protrude"],
                    "thick_ok": hs["thick_ok"], "thin_at_aft_end": round(up(rx1) - lo(rx1), 2)}
        P = one(A.cut(*cuts), nm + " cuts")
        out[nm] = (P, hw, (a0, a1), round(time.time() - t0, 1), horn, mods)
    return out


# ------------------------------------------------------------------ 전체
def build_full(g=None, log=print):
    g = g or geom.load()
    lay = layout(g)
    t0 = time.time()
    parts, refs = {}, {}

    def mirror_mods(ms):
        return [one(m.mirror(Plane.XZ), "mod mirror") if len(_sols(m)) == 1 else m.mirror(Plane.XZ) for m in ms]

    def add(name, solid, hw, meta, orientation, mods=(), profile=PROFILE, rz=None):
        parts[name] = dict(part=solid, material=MAT, construction="gyroid", profile=profile, hw=hw, meta=meta, orientation=orientation, rz=rz,
                           mods=list(mods))

    pr = cl.SLICER_PROFILES[PROFILE]
    assert abs(pr["infill"] - 0.03) < 1e-9 and pr["walls"] == 1, f"날개 프로필이 3 % · 벽 1 이 아님: {pr}"
    gy_meta = {"construction_choice": f"gyroid (rev3.1): 꽉 찬 외형, 벽 {pr['walls']}줄 {T_SKIN} + 위 {pr['top']} / 아래 {pr['bottom']} 층 + 자이로이드 {pr['infill'] * 100:.0f} %."
                                      " 혀·나사 기둥·너클+뿌리·봉 둘레·혼 자리·서보/피토 칸 둘레·피토 소켓 링+격벽·주 스파 웨브(C·N, O1 뿌리 100 mm)·C 바깥 끝 혀 주머니 바닥 판·인서트 자리 = modifier 채움 100 % (<파트>__mod100.stl)",
               "print": "날개폭(y)을 위로 세워 출력 (분할면이 베드), 브림 8 mm, 벽 1 · 자이로이드 3 %, modifier STL 을 같은 원점으로 불러와 채움 100 %."
                        " 솔기 = 뒷전 (seam_position back 또는 솔기 칠하기로 뒷전 · 보조익 칸 모서리에) — 기본 aligned 면 OR2 솔기가 날개 면 한가운데로 감 (출력 리뷰 D1, 벽 1줄이라 자국이 남음)"}
    log("중앙날개 …")
    C, hwc_, cmods, cinfo = centre_part(g, lay)
    add("wing_CR", C, hwc_, dict(gy_meta, span=list(lay["centre"]), notes="안쪽 끝 = 스텁 혀 2개를 덮는 패드 (M3×8 2). 바깥 끝 = wing_N 안쪽 혀 2개 (M3×8 2)"), UP_Y, cmods)
    add("wing_CL", one(C.mirror(Plane.XZ)), mirror_hw(hwc_), dict(gy_meta, span=[-lay["centre"][1], -lay["centre"][0]], notes="CR 거울"), DOWN_Y, mirror_mods(cmods))
    log(f"  {time.time() - t0:.1f}s\n노드 구간 날개 …")
    N, hwn, nmods, ninfo = node_part(g, lay)
    add("wing_NR", N, hwn, dict(gy_meta, span=list(lay["node"]), windows=ninfo["windows"], clamp_tab_vs_spar=ninfo["clamp_tab_vs_spar"],
                                notes="rev3.1 새 조각: 혀 2 → C, 혀 2 → O1 (인서트), 클램프 창 2개, 클램프 혀 M3×8 2"), UP_Y, nmods)
    add("wing_NL", one(N.mirror(Plane.XZ)), mirror_hw(hwn), dict(gy_meta, span=[-lay["node"][1], -lay["node"][0]], notes="NR 거울"), DOWN_Y, mirror_mods(nmods))
    log(f"  {time.time() - t0:.1f}s\n바깥 날개 …")
    segs, cover, hwcv, pl, pinfo, pt = outer_parts(g, lay)
    log(f"  {time.time() - t0:.1f}s\n보조익 …")
    ails = aileron_parts(g, lay)
    log(f"  {time.time() - t0:.1f}s")
    for side, sfx in ((1, "R"), (-1, "L")):
        for nm, (s, hw, (lo, hi), tb, mods, knk) in segs.items():
            name = nm.replace("_OR", "_O" + sfx)
            meta = dict(gy_meta, span=[round(side * lo, 2), round(side * hi, 2)], t_build_s=tb, knuckles_y=[round(side * y, 1) for y in knk])
            add(name, s if side > 0 else one(s.mirror(Plane.XZ)), hw if side > 0 else mirror_hw(hw), meta, UP_Y if side > 0 else DOWN_Y,
                mods if side > 0 else mirror_mods(mods))
        for nm, (s, hw, (lo, hi), tb, horn, mods) in ails.items():
            name = nm.replace("ail_R", "ail_" + sfx)
            meta = dict(gy_meta, span=[round(side * lo, 2), round(side * hi, 2)], t_build_s=tb, horn=horn)
            add(name, s if side > 0 else one(s.mirror(Plane.XZ)), hw if side > 0 else mirror_hw(hw), meta, UP_Y if side > 0 else DOWN_Y,
                mods if side > 0 else mirror_mods(mods))
        plS = servo_frame(g, lay, side)
        cv = cover if side > 0 else one(cover.mirror(Plane.XZ))
        add(f"servo_cover_{sfx}", cv, hwcv if side > 0 else mirror_hw(hwcv),
            dict(notes=f"M3×{SCREW_LEN} 2개 (카운터보어 Ø6×3.2, 머리 플러시), 푸시로드 슬롯. 바깥면 = 날개 아랫면 (OML)",
                 print="바깥면을 베드에, 블록 프로필 (벽 3 · 자이로이드 5 %) — 판 1.2 라 사실상 꽉 참"),
            plS.location.inverse(), profile="block", rz=0)
        if pt:
            pcv = pt["cover"] if side > 0 else one(pt["cover"].mirror(Plane.XZ))
            add(f"pitot_cover_{sfx}", pcv, pt["hw_cover"] if side > 0 else mirror_hw(pt["hw_cover"]),
                dict(notes=f"피토 센서 칸 덮개 (CR-P1, iface_pitot): M3×{SCREW_LEN} 2개 (카운터보어 Ø6×3.2, 머리 플러시) → 날개 쪽 인서트, "
                           f"안장 = 연장관 아랫반원 Ø{pt['info']['saddle']['bite_d']:.1f} (날개 받침과 함께 관을 0.2 조여 뭄), 배수 Ø{PT.DRAIN['d']:g}. "
                           f"센서 {PT.SENSOR['model'].split(' (')[0]} 를 안쪽 면 센서 구역에 폼 테이프. 바깥면 = 날개 아랫면 (OML)",
                     print="바깥면을 베드에 (Z 그대로), 블록 프로필 (벽 3 · 자이로이드 5 %) — 판 1.2 · 보스 · 안장이라 사실상 꽉 참"),
                "Z", profile="block", rz=0)
    # 참조 (구입 카본)
    S, n = g.spar, g.K.node
    xT, zT, Dc = lay["spar_c"]
    refs["wing_ref_centre_spar"] = (cl.ref_tube((xT, -S.LenC / 2, zT), (xT, S.LenC / 2, zT), S.centre.D, S.centre.d), f"중앙 주스파 Ø{S.centre.D}×{S.centre.d} L{S.LenC}")
    xr, zr, _ = lay["rod_c"]
    rC = L.rear_centre_end_y(g)    # rev3.1 통합 (리뷰 D2): 뒤 클램프 관통
    refs["wing_ref_rear_rod_C"] = (cl.ref_tube((xr, -rC, zr), (xr, rC, zr), S.rearT.D, S.rearT.d), f"중앙 뒤 튜브 Ø{S.rearT.D}×{S.rearT.d} L{2 * rC:.0f}")
    for side, sfx in ((1, "R"), (-1, "L")):
        # rev3.5 (FEA 74b6cb5 5절 확인): 바깥 스파 = 중앙 스파 속 겹침 (노드 고리 y 287~362, nodes_ref_outer_spar 와 같은 길이 = computeDesign LenO).
        # 옛 참조는 rev3 끝맞댐 길이 (y 368~926, 558 mm) 라 고리 구간에 관이 없었음 — 모델링 오류.
        oStart = float(S.LenC) / 2 - L.SPAR_OVERLAP
        xo, zo, _ = lay["spar_o"]
        refs[f"wing_ref_outer_spar_{sfx}"] = (cl.ref_tube((xo, side * oStart, zo), (xo, side * S.yEnd, zo), S.outer.D, S.outer.d),
                                              f"바깥 주스파 Ø{S.outer.D}×{S.outer.d} L{S.yEnd - oStart:.0f} (중앙 스파 속 겹침 {L.SPAR_OVERLAP:g}, y {oStart:g}~{S.yEnd:g})")
        xo2, zo2, _ = lay["rod_o"]
        y0r = n.yOut - n.insR
        refs[f"wing_ref_rear_rod_{sfx}"] = (cl.ref_tube((xo2, side * y0r, zo2), (xo2, side * lay["yRodEnd"], zo2), S.rearT.D, S.rearT.d),
                                            f"바깥 뒤 튜브 Ø{S.rearT.D}×{S.rearT.d} L{lay['yRodEnd'] - y0r:.0f}")
        p0, p1 = axis_pt(lay, lay["outer"][0][0] + 0.5), axis_pt(lay, lay["y2"] + 7.5)
        m = (lambda p: Vector(p.X, side * p.Y, p.Z))
        refs[f"wing_ref_hinge_rod_{sfx}"] = (cl.ref_tube(m(p0), m(p1), HA["rod_d"]), f"보조익 힌지봉 Ø{HA['rod_d']:g} 카본 [확인 필요] L{p1.Y - p0.Y:.0f}")
        for j, xd in enumerate(PIN_DXS):
            xp = lay["xh"] + xd
            for yk in lay["ail_cuts"]:
                zp = mid_fn(g)(yk, xp)
                refs[f"wing_ref_ail_pin_{sfx}{yk:.0f}" + ("" if j == 0 else f"_{j + 1}")] = (
                    cl.ref_tube((xp, side * (yk - PIN_L / 2), zp), (xp, side * (yk + PIN_L / 2), zp), PIN_D),
                    f"보조익 연결 핀 Ø{PIN_D:g}×{PIN_L:g} 카본 (힌지 뒤 {xd:g})")
    info = {"layout": {k: (v if not isinstance(v, Vector) else [round(c, 2) for c in v]) for k, v in lay.items() if k not in ("servo",)},
            "centre": cinfo, "node": ninfo, "panel": pinfo, "aileron": {k: v[4] for k, v in ails.items() if v[4]}, "ail_spans": ail_spans(lay),
            "time_s": round(time.time() - t0, 1)}
    return parts, refs, info


def build(g=None) -> dict:
    parts, _, _ = build_full(g, log=lambda *a: None)
    return {k: v["part"] for k, v in parts.items()}


# ------------------------------------------------------------------ 검사
def oml_check(g, parts: dict, tol: float = 0.3) -> dict:
    """겉면 돌출: 파트 메시 꼭짓점이 그 y 의 이론 단면 밖으로 나온 최대 거리 (오른쪽만, 왼쪽 = 거울)."""
    from shapely.geometry import Point, Polygon
    cache = {}

    def sec(y):
        k = round(y * 2) / 2
        if k not in cache:
            cache[k] = Polygon(g.wing_section_xz(k)).buffer(0)
        return cache[k]

    out = {}
    for name, v in parts.items():
        if is_left(name):
            continue
        vs, _ = v["part"].tessellate(0.05, 0.2)
        dmax, worst, n_out = 0.0, None, 0
        for p in vs:
            P = sec(p.Y)
            pt = Point(p.X, p.Z)
            if not P.contains(pt):
                d = P.exterior.distance(pt)
                if d > 0.05:
                    n_out += 1
                if d > dmax:
                    dmax, worst = d, [round(p.X, 2), round(p.Y, 2), round(p.Z, 2)]
        out[name] = {"max_mm": round(dmax, 3), "worst_at": worst, "n_vertices_out": n_out, "n_vertices": len(vs), "ok": dmax <= tol}
    return out


def overlap(a, b) -> float | None:
    """겹친 부피 mm³ — 메시 교차 (cadlib.mesh_overlap). 맞닿은 면(평균 두께 < 0.05)은 0. 실패면 None"""
    A, B = a.bounding_box(), b.bounding_box()
    if (A.max.X < B.min.X - 0.5 or B.max.X < A.min.X - 0.5 or A.max.Y < B.min.Y - 0.5 or B.max.Y < A.min.Y - 0.5
            or A.max.Z < B.min.Z - 0.5 or B.max.Z < A.min.Z - 0.5):
        return 0.0
    v, t = cl.mesh_overlap(a, b)
    if v is None:
        return None
    return 0.0 if t < 0.05 else round(v, 3)


def interference(g, parts: dict, lay, refs: dict | None = None) -> dict:
    P = {k: v["part"] for k, v in parts.items()}
    pairs = [("wing_CR", "wing_NR"), ("wing_NR", "wing_OR1"), ("wing_OR1", "wing_OR2"), ("wing_OR2", "wing_OR3"),
             ("wing_OR1", "ail_R1"), ("wing_OR2", "ail_R1"), ("wing_OR2", "ail_R2"), ("wing_OR3", "ail_R2"), ("wing_OR3", "ail_R3"),
             ("ail_R1", "ail_R2"), ("ail_R2", "ail_R3"), ("wing_OR2", "servo_cover_R")]
    if "pitot_cover_R" in P:
        pairs += [(pitot_piece(g), "pitot_cover_R"), ("servo_cover_R", "pitot_cover_R")]
    res = {}
    for a, b in pairs:
        res[f"{a}×{b}"] = overlap(P[a], P[b])
    oml = cl.wing_segment(g, F.YS - 40, F.YS + 20)
    st = [isect(t, oml, "stub tongue") for t in F.stub_tongues(g, 1)]
    vv = [overlap(P["wing_CR"], t) for t in st]
    res["wing_CR×stub_tongues(iface)"] = None if None in vv else round(sum(vv), 3)
    # 노드 클램프 외곽 (iface 상자, z = 캡 바닥 ~ 날개 윗면) ↔ wing_NR (창 틈 0.3 → 0 이어야 함)
    nc = L.node_clamps(g)
    for kind in ("main", "rear"):
        k = nc[kind]
        bx = box(k["x"][0], k["x"][1], k["y"][0], k["y"][1], k["z"][0], 200)
        res[f"wing_NR×{k['id']}(iface box)"] = overlap(P["wing_NR"], bx)
    # 카본 참조 ↔ 오른쪽 파트
    if refs:
        for rn, (rs, _) in refs.items():
            if re.search(r"_L(\d|_|$)", rn):
                continue
            tot, bad = 0.0, False
            for pn in ("wing_CR", "wing_NR", "wing_OR1", "wing_OR2", "wing_OR3", "ail_R1", "ail_R2", "ail_R3"):
                v = overlap(P[pn], rs)
                if v is None:
                    bad = True
                else:
                    tot += v
            res[f"ref:{rn}"] = None if bad else round(tot, 3)
    from build123d import Axis
    ax0, ax1 = lay["pA"], lay["pB"]
    axis = Axis(tuple(ax0), tuple((ax1 - ax0).normalized()))
    for ang in (-25, 25):
        for an, wn in (("ail_R1", "wing_OR1"), ("ail_R1", "wing_OR2"), ("ail_R2", "wing_OR2"), ("ail_R2", "wing_OR3"), ("ail_R3", "wing_OR3")):
            res[f"{an}@{ang:+d}°×{wn}"] = overlap(P[an].rotate(axis, ang), P[wn])
    res["_selftest_OR1×OR2(-5mm)"] = overlap(P["wing_OR1"], P["wing_OR2"].translate((0, -5, 0)))
    return res


def driver_paths(parts: dict, reach: float = 80.0) -> list:
    """나사마다: 머리 쪽으로 reach mm 축선이 날개 파트에 막히지 않는지 (오른쪽)"""
    solids = {k: v["part"] for k, v in parts.items() if not is_left(k)}
    bbs = {k: s.bounding_box() for k, s in solids.items()}
    rows = []
    for name, v in parts.items():
        if name not in solids:
            continue
        for it in v["hw"].items:
            if it["kind"] != "screw":
                continue
            p, d = Vector(*it["pos"]), Vector(*it["dir"])
            hit = None
            tt = -2.9
            while tt < reach and hit is None:
                q = p - d * tt
                for k, s in solids.items():
                    bb = bbs[k]
                    if bb.min.X - 1 < q.X < bb.max.X + 1 and bb.min.Y - 1 < q.Y < bb.max.Y + 1 and bb.min.Z - 1 < q.Z < bb.max.Z + 1:
                        if s.is_inside(q):
                            hit = (k, round(tt, 1))
                            break
                tt += 1.0
            rows.append({"id": it.get("id"), "part": name, "len": it.get("screw_len"), "clear": hit is None, "blocked_by": hit})
    return rows


def pitot_checks(g, parts: dict) -> dict:
    """피토 (CR-P1) 기하 점검 (오른쪽 = 왼쪽 거울):
       통로 연속 = 시험 원통 r 4.9 를 끝 리브 → 칸까지 쓸어 C·N·O1·O2 와 겹침 0 (+ 자체 시험 r 5.3 는 겹쳐야 함),
       이음마다 챔퍼 (면에서 0.2 안, r 5.4 점이 빈 곳), 소켓 연속 (r 5.0 원통 x 앞전 −10 → 칸, 겹침 0),
       받침·안장 조임 (r 4.95 점이 재료 안), 칸 속 빈 곳, 덮개 ↔ 받침 틈."""
    cd = PT.conduit(g, "R")
    x, z, r = cd["x"], cd["z"], cd["d"] / 2
    y0, y1 = min(cd["y"]), PT_BAY_Y0
    P = {k: parts[k]["part"] for k in ("wing_CR", "wing_NR", "wing_OR1", "wing_OR2", "pitot_cover_R") if k in parts}
    piece = pitot_piece(g)
    out, fails = {}, []

    def ok(name, cond, val):
        out[name] = {"ok": bool(cond), "val": val}
        if not cond:
            fails.append(name)

    test = cyl_y(x, z, r - 0.1, y0 - 2.0, y1 + 1.0)
    big = cyl_y(x, z, r + 0.3, y0 + 2.0, y1 - 2.0)
    per = {}
    for k in ("wing_CR", "wing_NR", "wing_OR1", "wing_OR2"):
        v = overlap(P[k], test)
        per[k] = v
    ok("conduit_sweep_r4.9_overlap_0", all(v is not None and v < 0.01 for v in per.values()), per)
    vb = [overlap(P[k], big) for k in ("wing_CR", "wing_NR", "wing_OR1", "wing_OR2")]
    ok("conduit_selftest_r5.3_hits_all", all(v and v > 1.0 for v in vb), [round(v or 0, 1) for v in vb])
    wy = IS.wing_y(g)
    o = wy["outer"]
    faces = [(wy["centre"][0], "wing_CR", +1), (wy["centre"][1], "wing_CR", -1), (wy["node"][0], "wing_NR", +1), (wy["node"][1], "wing_NR", -1),
             (o[0], "wing_OR1", +1), (o[1], "wing_OR1", -1), (o[1], "wing_OR2", +1), (y1, "wing_OR2", -1)]
    assert piece == "wing_OR2" and o[1] < y1 < o[2], "피토 칸이 OR2 가 아니면 이 점검 표를 고칠 것"
    chk = {}
    cm = pitot_mouth_chamfer(cd)
    for f, k, s in faces:
        dd, rr = (0.1, r + cm - 0.2) if f == y1 else (0.2, r + cd["chamfer"] - 0.4)      # 리뷰 D2: 칸 입구는 챔퍼 0.4
        pts = [Vector(x + rr * math.cos(a), f + s * dd, z + rr * math.sin(a)) for a in (0, math.pi / 2, math.pi, 1.5 * math.pi)]
        inner = [Vector(x + (r + 0.6) * math.cos(a), f + s * 1.5, z + (r + 0.6) * math.sin(a)) for a in (0, math.pi / 2, math.pi, 1.5 * math.pi)]
        chk[f"{k}@{f:g}"] = (not any(P[k].is_inside(p) for p in pts)) and all(P[k].is_inside(p) for p in inner)
    ok("conduit_chamfer_every_face", all(chk.values()), chk)
    # 리뷰 D2: 칸 입구 챔퍼 ↔ 칸 앞벽 x 434 간격 ≥ PT_MOUTH_GAP, 앞벽에 홈 없음 (전에는 x 433.6 까지 0.4 홈)
    gap_m = (x - r - cm) - PT.BAY_X[0]
    ok("conduit_mouth_chamfer_gap_to_front_wall>=0.6", gap_m >= PT_MOUTH_GAP - 1e-6, round(gap_m, 2))
    gouge = [Vector(PT.BAY_X[0] - 0.15, y1 + dy, z + dz) for dy in (0.1, 0.4) for dz in (-1.5, 0.0, 1.5)]
    ok("bay_front_wall_not_gouged", all(P[piece].is_inside(p_) for p_ in gouge), [round(PT.BAY_X[0] - 0.15, 2), [y1 + 0.1, y1 + 0.4]])
    st = PT.station(g, "R")
    so = PT.socket(g, "R")
    sock = cyl_line((st["le_x"] - 10, PT.STATION_Y, PT.AXIS_Z), (PT.BAY_X[0] + 0.3, PT.STATION_Y, PT.AXIS_Z), PT.PITOT["ext_od"] / 2)
    vs = overlap(P[piece], sock)
    ok("socket_clear_r5.0_LE_to_bay", vs is not None and vs < 0.01, vs)
    rb = (PT.PITOT["ext_od"] - PT_BITE) / 2 + 0.05
    xm = (PT.BAY_X[0] + PT_TUBE_END_X) / 2
    ok("cradle_bites_tube_top", P[piece].is_inside(Vector(xm, PT.STATION_Y, PT.AXIS_Z + rb)) and not P[piece].is_inside(Vector(xm, PT.STATION_Y, PT.AXIS_Z + rb - 0.15)), rb)
    ok("saddle_bites_tube_bottom", P["pitot_cover_R"].is_inside(Vector(xm, PT.STATION_Y, PT.AXIS_Z - rb))
       and not P["pitot_cover_R"].is_inside(Vector(xm, PT.STATION_Y, PT.AXIS_Z - rb + 0.15)), rb)
    sz = PT.SENSOR_ZONE_Y
    _, lo = g.wing_surf(PT.STATION_Y)
    hsens = PT.SENSOR["board_LWH"][2]
    probe = [Vector(xx, yy, zz) for xx in (PT.BAY_X[0] + 2, PT.BAY_X[1] - 2) for yy in (sz[0] + 1, sz[1] - 1)
             for zz in (lo(xx) + PT.COVER_T + 0.5, lo(xx) + PT.COVER_T + hsens + 4.0)]
    ok("sensor_space_empty", not any(P[piece].is_inside(p) or P["pitot_cover_R"].is_inside(p) for p in probe), len(probe))
    vc = overlap(P[piece], P["pitot_cover_R"])
    ok("cover_vs_piece_overlap_0", vc is not None and vc < 1.0, vc)
    bbc = P["pitot_cover_R"].bounding_box()
    ok("cover_inside_piece_span", bbc.min.Y > o[1] + 10 and bbc.max.Y < o[2] - 10, [round(bbc.min.Y, 1), round(bbc.max.Y, 1)])
    # rev3.3 리뷰 D1: 덮개 보스 자리 원(r 5.0) ↔ 칸 벽 y 698 / 752 벽 ≥ COVER_POCKET_WALL (0 = 접함 → STL 비다양체), 인서트 보스 ↔ 소켓 ≥ 2
    rs = COVER_BOSS_D / 2 + 0.2
    cvs = pitot_cover_spec(g, "R")["screws"]
    ws = [round(PT_BAY_Y0 - cvs[0]["pos"][1] - rs, 2), round(cvs[1]["pos"][1] - PT.BAY_Y[1] - rs, 2)]       # 안쪽 벽 698 · 바깥 벽 752
    ok("cover_boss_seat_to_bay_wall>=1.2", min(ws) >= COVER_POCKET_WALL - 1e-6, {"screw_in": PT_COVER_SCREW_IN, "wall": ws})
    rbi = cl.INSERT_BOSS_D / 2
    d_sock = math.hypot(max(0.0, PT.COVER_SCREW_X - PT_TUBE_END_X), (PT.BAY_Y[1] + PT_COVER_SCREW_IN) - PT.STATION_Y) - rbi - so["d"] / 2
    ok("cover_boss_to_socket>=2", d_sock >= 2.0, round(d_sock, 2))
    # 리뷰 D1: 실리콘 튜브 길 — 2가닥 외곽(반지름 R ± 1.75, z 축 ± 3.5)과 관 끝 → 턱 구간(r 3.5)이 OR2 · 덮개와 겹침 0, 굽힘 R ≥ 한계, 칸 뒤벽 안, 수평
    tp = pitot_tube_path(g)
    hr, hz = PT_TUBE_OD / 2, PT_TUBE_PITCH / 2 + PT_TUBE_OD / 2
    env = tube_sector(tp, PT_TUBE_R - hr, PT_TUBE_R + hr, PT.AXIS_Z - hz, PT.AXIS_Z + hz)
    st_ = cyl_line((PT_TUBE_END_X - 1.0, PT.STATION_Y, PT.AXIS_Z), (tp["arc_x0"] + 0.2, PT.STATION_Y, PT.AXIS_Z), PT_TUBE_PITCH)
    vt = {k: [overlap(P[k], env), overlap(P[k], st_)] for k in (piece, "pitot_cover_R")}
    ok("tube_path_clear(OR2,cover)", all(v is not None and v < 0.01 for vv in vt.values() for v in vv), vt)
    big_ = tube_sector(tp, PT_TUBE_R - hr - 1.0, PT_TUBE_R + hr + 1.0, PT.AXIS_Z - hz - 1.0, PT.AXIS_Z + hz + 1.0)
    vb_ = overlap(P[piece], big_)
    ok("tube_path_selftest_hits_cradle", bool(vb_ and vb_ > 1.0), vb_)
    ok("tube_bend_r>=min", tp["R"] >= PT.TUBE["bend_r_min"], [tp["R"], PT.TUBE["bend_r_min"]])
    ok("tube_outer_x_inside_bay(<=x1-1)", tp["outer_x"] <= PT.BAY_X[1] - 1.0, [tp["outer_x"], PT.BAY_X[1]])
    ok("tube_level_no_low_point", min(tp["strands_z"]) - hr >= PT.AXIS_Z - PT.PITOT["ext_id"] / 2 - 1e-6, [tp["strands_z"], PT.AXIS_Z - PT.PITOT["ext_id"] / 2])
    tl = (PT_TUBE_END_X - (st["tip_x"] + PT.PITOT["head_exposed"])) + tp["len_in_bay"] + 10.0
    ok("silicone_tube_len<=max", tl <= PT.TUBE["len_max"], round(tl, 1))
    roof = pitot_roof_fn(g)
    vb_need = PT.AXIS_Z + 2.7 + PT_TUBE_R + PT_TUBE_OD / 2       # 리뷰 표: 위로 선 바브(끝 z 82.7) 위에서 R 10 으로 눕힘
    ok("roof_for_vertical_barb_fallback(x>=441)", all(roof(x) >= vb_need for x in (441.0, 448.0, 455.0, PT.BAY_X[1])), [round(roof(441.0), 2), round(vb_need, 2)])
    # 리뷰 D6: 멈춤 턱 — 관 외경 r 5 는 막히고 (재료), 튜브 길 r 3.5 는 열림
    ok("stop_blocks_tube_r5", P[piece].is_inside(Vector(PT_TUBE_END_X + 1.0, PT.STATION_Y, PT.AXIS_Z + PT.PITOT["ext_od"] / 2 - 0.3))
       and P["pitot_cover_R"].is_inside(Vector(PT_TUBE_END_X + 1.0, PT.STATION_Y, PT.AXIS_Z - PT.PITOT["ext_od"] / 2 + 0.3)), PT_STOP_D)
    # 리뷰 D2: 커넥터 · 선 자리 — 칸 안쪽 벽 698 ↔ 센서 구역 712 (x 칸 폭, z 덮개 안쪽 면 + 0.3 → 통로 입구 윗끝) 비어 있음 + 통로 입구가 그 자리에 열림
    bx0, bx1 = PT.BAY_X
    floor = max(lo(x) for x in (bx0, bx1)) + PT.COVER_T + 0.3
    zt = PT.CONDUIT["z"] + PT.CONDUIT["d"] / 2
    zone = box(bx0 + 0.5, bx1 - 0.5, PT_BAY_Y0 + 0.3, sz[0], floor, zt)
    vz = [overlap(P[piece], zone), overlap(P["pitot_cover_R"], zone)]
    ok("plug_cable_zone_empty", all(v is not None and v < 0.01 for v in vz), {"box_y": [PT_BAY_Y0 + 0.3, sz[0]], "z": [round(floor, 2), zt], "overlap": vz})
    need = PT_PLUG["len"] + 2 * PT_PLUG["bend_r"] - 2.5        # 플러그 + S굽힘 (두 번째 굽힘 2.5 는 통로 입구 챔퍼 속)
    ok("plug_cable_zone_len>=plug+S-bend", sz[0] - PT_BAY_Y0 >= need, [sz[0] - PT_BAY_Y0, need])
    vzs = overlap(P[piece], zone.translate((0, -3.0, 0)))
    ok("plug_zone_selftest_hits_wall", bool(vzs and vzs > 1.0), vzs)
    mouth = [Vector(PT.CONDUIT["x"], PT_BAY_Y0 - 1.0, PT.CONDUIT["z"]), Vector(PT.CONDUIT["x"], PT_BAY_Y0 + 1.0, PT.CONDUIT["z"] - 3.0)]
    ok("conduit_mouth_opens_into_plug_zone", not any(P[piece].is_inside(p_) for p_ in mouth), [[round(v, 1) for v in p_] for p_ in mouth])
    # 리뷰 D5: 코 소켓 위 · 아래 벽 — 남은 부분 최소 두께 ≥ 1.2 (x 0.25 간격, 소켓 폭 안 y 5곳)
    yy = (PT.STATION_Y - so["d"] / 2 + 0.3, PT.STATION_Y - so["d"] / 4, PT.STATION_Y, PT.STATION_Y + so["d"] / 4, PT.STATION_Y + so["d"] / 2 - 0.3)
    nose = None
    wmin = 99.0
    for k_ in range(int((PT.BAY_X[0] - st["le_x"]) / 0.25)):
        xq = st["le_x"] + 0.25 * k_
        for yv in yy:
            for sgn in (+1, -1):
                zq = PT.AXIS_Z + sgn * (math.sqrt((so["d"] / 2) ** 2 - (yv - PT.STATION_Y) ** 2) + 0.05)     # 그 y 에서 소켓 원 위·아래 끝 바로 밖
                if P[piece].is_inside(Vector(xq, yv, zq)):
                    u_, l_ = g.wing_surf(yv)
                    w_ = (u_(xq) - zq) if sgn > 0 else (zq - l_(xq))
                    if w_ < wmin:
                        wmin, nose = w_, [round(xq, 2), round(yv, 1), sgn]
    ok("nose_socket_wall>=1.2", wmin >= PT_NOSE_WALL_MIN - 0.05, [round(wmin, 2), nose])
    _ = so
    return {"ok": not fails, "fails": fails, "items": out}


# ------------------------------------------------------------------ 그림
def render(parts: dict, refs: dict, out_dir: Path, lay):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path as MPath
    import numpy as np
    out_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams["font.family"] = ["Malgun Gothic", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    mesh = {}
    for k, v in parts.items():
        vs, ts = v["part"].tessellate(0.5, 0.5)
        c = "#e0a040" if k.startswith("ail") else ("#7a7a7a" if k.startswith(("servo", "pitot")) else "#4f9bd9")
        mesh[k] = (np.array([[p.X, p.Y, p.Z] for p in vs]), np.array(ts), c)
    for k, (s, _) in refs.items():
        vs, ts = s.tessellate(0.5, 0.5)
        mesh[k] = (np.array([[p.X, p.Y, p.Z] for p in vs]), np.array(ts), "#222222")

    def expl(k):
        e = np.zeros(3)
        s = -1 if is_left(k) else 1
        if k.startswith("wing_C"):
            e[1] = s * 20
        elif k.startswith("wing_N"):
            e[1] = s * 40
        elif k.startswith("wing_O"):
            e[1] = s * (60 + 20 * int(k[-1]))
        elif k.startswith("ail_"):
            e[1] = s * (40 + 20 * int(k[-1]))
            e[0] = 40
        elif k.startswith(("servo_", "pitot_")):
            e[0] = -260
            e[1] = s * 60
        return e

    fig, axs = plt.subplots(2, 1, figsize=(20, 9), gridspec_kw={"height_ratios": [2.2, 1]})
    order = sorted(mesh, key=lambda k: (k.startswith("wing_ref"), k))
    for ax, (i, j, ttl) in zip(axs, [(1, 0, "rev3.1 주익 평면도 (조각 띄움, 꽉 찬 gyroid): 파랑 날개 · 주황 보조익 · 회색 서보 덮개 · 검정 카본. wing_N 의 두 구멍 = 노드 클램프 창"),
                                     (1, 2, "정면도 (z 3배) — 상반각 0")]):
        for k in order:
            V, T, c = mesh[k]
            if len(T) == 0:
                continue
            e = expl(k) * np.array([1.0, 1.0, 0.0]) if not k.startswith("wing_ref") else np.zeros(3)
            Q = (V + e)[T][:, :, [i, j]]
            if j == 2:
                Q = Q * np.array([1.0, 3.0])
            ax.add_collection(PolyCollection(Q, facecolors=c, edgecolors="none", alpha=0.85))
            if j == 0 and not k.startswith("wing_ref"):
                ctr = (V + e).mean(0)
                ax.text(ctr[1], ctr[0] + (40 if k.startswith("ail") else 0), k.replace("wing_", ""), fontsize=6, ha="center", va="center")
        ax.autoscale()
        ax.set_aspect("equal")
        ax.grid(alpha=0.3)
        ax.set_title(ttl, fontsize=10)
    axs[0].invert_yaxis()
    fig.tight_layout()
    fig.savefig(out_dir / "wing_overview.png", dpi=100)
    plt.close(fig)

    def section(ax, s, plane, val, c, ij):
        cutter = (Solid.make_box(2000, 0.01, 2000, Plane((-500, val, -1000))) if plane == "y"
                  else Solid.make_box(3000, 3000, 0.01, Plane((-1000, -1500, val))) if plane == "z"
                  else Solid.make_box(0.01, 3000, 2000, Plane((val, -1500, -1000))))
        try:
            sec = s.intersect(cutter)
        except Exception:  # noqa: BLE001
            return
        for f in [f for so in _sols(sec) for f in so.faces()]:
            nrm = f.normal_at()
            if abs(nrm.Y if plane == "y" else (nrm.Z if plane == "z" else nrm.X)) < 0.9:
                continue
            verts, codes = [], []
            for wv in [f.outer_wire()] + list(f.inner_wires()):
                q = [wv.position_at(t / 300) for t in range(301)]
                a = [[(p.X, p.Y, p.Z)[ij[0]], (p.X, p.Y, p.Z)[ij[1]]] for p in q]
                verts += a
                codes += [MPath.MOVETO] + [MPath.LINETO] * (len(a) - 2) + [MPath.CLOSEPOLY]
            ax.add_patch(PathPatch(MPath(verts, codes), facecolor=c, edgecolor="#1d3f5e", lw=0.4))

    yo = lay["outer"]
    cases = [("y", lay["centre"][0] + 0.3, ["wing_CR"], "C 안쪽 끝 (스텁 혀 자리 · 패드)", (0, 2)),
             ("y", 365.0, ["wing_NR"], "N 가운데 y 365 (클램프 창 2개)", (0, 2)),
             ("y", 703.6, ["wing_OR2", "ail_R2"], "OR2 너클 y 703.6 (너클 · 노치)", (0, 2)),
             ("y", lay["servo"]["servo_y"], ["wing_OR2", "ail_R2", "servo_cover_R"], "서보 칸 + 덮개 + 보조익", (0, 2)),
             ("y", lay["horn_y"], ["wing_OR2", "ail_R2", "servo_cover_R"], "푸시로드 홈 → 노출 혼 주머니 (y = horn_y)", (0, 2)),
             ("x", L.TONGUE_X[0], ["wing_OR1", "wing_OR2"], f"x={L.TONGUE_X[0]:.1f} 옆 단면 (분할 이음 혀 · 패드)", (1, 2))]
    fig, axs = plt.subplots(2, 3, figsize=(20, 9))
    pal = ["#4f9bd9", "#e0a040", "#7a7a7a"]
    for ax, (pln, val, ks, ttl, ij) in zip(axs.flat, cases):
        for i, k in enumerate(ks):
            section(ax, parts[k]["part"], pln, val, pal[i % 3], ij)
        if pln == "x":
            ax.set_xlim(yo[1][0] - 40, yo[1][0] + 40)
            ax.set_ylim(60, 110)
        else:
            ax.autoscale()
        ax.set_aspect("equal")
        ax.set_title(ttl, fontsize=10)
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_dir / "wing_sections.png", dpi=100)
    plt.close(fig)
    if "pitot_cover_R" not in parts:
        return
    # 피토 (CR-P1): y 745 단면 (소켓 · 칸 · 받침 · 덮개 안장), x 443 단면 (칸 · 받침 · 덮개), x 440 옆 단면 (배선 통로가 모든 조각을 지남)
    pitot_pieces = ["wing_CR", "wing_NR", "wing_OR1", "wing_OR2"]
    pcases = [("y", PT.STATION_Y, ["wing_OR2", "pitot_cover_R"], f"피토 y {PT.STATION_Y:g}: 소켓 Ø10.2 → 칸 · 받침(위) · 안장(아래, 덮개)", (0, 2), None, None),
              ("x", 443.0, ["wing_OR2", "pitot_cover_R"], "x 443: 센서 칸 · 받침 · 덮개 · 통로 입구", (1, 2), (690, 770), (60, 100)),
              ("x", PT.CONDUIT["x"], pitot_pieces, f"x {PT.CONDUIT['x']:g} 옆 단면: 배선 통로 Ø{PT.CONDUIT['d']:g} (C → N → O1 → O2 → 칸)", (1, 2), (90, 770), (60, 100)),
              ("z", PT.AXIS_Z + PT_TUBE_PITCH / 2, ["wing_OR2", "pitot_cover_R"], f"z {PT.AXIS_Z + PT_TUBE_PITCH / 2:g} 평면: 튜브 길 R {PT_TUBE_R:g} (빨강 = 튜브 중심선) · 멈춤 턱 · 커넥터 자리 (점선)",
               (0, 1), (405, 470), (690, 765))]
    fig, axs = plt.subplots(4, 1, figsize=(20, 17), gridspec_kw={"height_ratios": [1.3, 1, 1, 1.4]})
    for ax, (pln, val, ks, ttl, ij, xl, yl) in zip(axs, pcases):
        for i, k in enumerate(ks):
            section(ax, parts[k]["part"], pln, val, pal[2] if k.startswith("pitot") else ("#4f9bd9", "#7fb8e6")[i % 2], ij)
        if xl:
            ax.set_xlim(*xl)
            ax.set_ylim(*yl)
        else:
            ax.autoscale()
        if pln == "z":
            tp = pitot_tube_path(None)
            cx_, cy_ = tp["centre"]
            aa = [math.pi / 2 * (1 - i / 30) for i in range(31)]
            ax.plot([tp["x_start"] - 30, tp["arc_x0"]] + [cx_ + tp["R"] * math.cos(a_) for a_ in aa] + [tp["end"][0]],
                    [PT.STATION_Y, PT.STATION_Y] + [cy_ + tp["R"] * math.sin(a_) for a_ in aa] + [PT.SENSOR_ZONE_Y[1] - 4], color="red", lw=1.2)
            ax.add_patch(plt.Rectangle((PT.BAY_X[0] + 2, PT.SENSOR_ZONE_Y[0] + 0.5), 23, 23, fill=False, ec="green", lw=1, label="센서 판 23 (추정 자리)"))
            ax.add_patch(plt.Rectangle((PT.BAY_X[0] + 0.5, PT_BAY_Y0 + 0.3), PT.BAY_X[1] - PT.BAY_X[0] - 1, PT.SENSOR_ZONE_Y[0] - PT_BAY_Y0 - 0.3,
                                       fill=False, ec="orange", ls="--", lw=1, label="커넥터 · 선 자리"))
            ax.legend(loc="upper right", fontsize=8)
        ax.set_aspect("equal")
        ax.set_title(ttl, fontsize=10)
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_dir / "wing_pitot.png", dpi=100)
    plt.close(fig)



# ------------------------------------------------------------------ main
OLD_NAMES = ["wing_C1", "wing_C2", "wing_C3", "servo_frame_R", "servo_frame_L", "wing_bolt_hp_FR", "wing_bolt_hp_FL",
             "wing_bolt_hp_RR", "wing_bolt_hp_RL", "wing_ref_torque_rod_R", "wing_ref_torque_rod_L", "wing_ref_ail_pin_R", "wing_ref_ail_pin_L"]


def cleanup_old(new_names):
    names = OLD_NAMES + ([] if PITOT_ON else ["pitot_cover_R", "pitot_cover_L"])     # 리뷰 D8: 피토 꺼짐이면 옛 피토 덮개 출력도 지움
    if not PITOT_ON and (cl.OUT_DIR / "img" / "wing_pitot.png").exists():
        (cl.OUT_DIR / "img" / "wing_pitot.png").unlink()
    for nm in names:
        if nm in new_names:
            continue
        cl.remove_from_manifest(nm)
        for p in (cl.STL_DIR / f"{nm}.stl", cl.STEP_DIR / f"{nm}.step", cl.REF_DIR / f"{nm}.step", cl.STL_DIR / f"{nm}__mod100.stl"):
            if p.exists():
                p.unlink()


def stl_nonmanifold_edges(path) -> int | None:
    """rev3.3 리뷰 D3: STL 에서 삼각형 2개가 아닌 수가 공유하는 모서리 수 (0 이어야 슬라이서가 수리 없이 받음).
       면-면 접선(보스 자리 원이 칸 벽에 접함 등)은 BRepCheck 는 통과해도 여기서 잡힘. 꼭짓점은 STL float32 그대로 비교."""
    import numpy as np
    p = Path(path)
    if not p.exists():
        return None
    b = p.read_bytes()
    if b[:5].lower() == b"solid" and b"facet" in b[:400]:          # ASCII
        v = np.array([ln.split()[1:4] for ln in b.decode("ascii", "ignore").splitlines() if ln.strip().startswith("vertex")], dtype=np.float32)
        tri = v.reshape(-1, 3, 3)
    else:
        n = int(np.frombuffer(b, dtype="<u4", count=1, offset=80)[0])
        rec = np.frombuffer(b, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
        tri = rec["v"]
    _, idx = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
    t = idx.reshape(-1, 3)
    e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1)
    _, cnt = np.unique(e, axis=0, return_counts=True)
    return int((cnt != 2).sum())


def _step_roundtrip_ok(name: str) -> bool:
    """out/step/<name>.step 을 다시 읽어 솔리드 1개 · BRepCheck 유효인지 (슬라이서·Fusion 이 받는 파일 기준)"""
    from build123d import import_step
    p = cl.STEP_DIR / f"{name}.step"
    if not p.exists():
        return False
    r = import_step(str(p))
    return bool(r.is_valid and len(r.solids()) == 1)


def main(checks: bool = True, images: bool = True):
    g = geom.load()
    t_all = time.time()
    parts, refs, info = build_full(g)
    print(f"만들기 {info['time_s']} s, 파트 {len(parts)}, 참조 {len(refs)}")
    cleanup_old(set(parts) | set(refs))
    lay = layout(g)
    ok_all = True
    rows = []
    for name, v in parts.items():
        s = v["part"]
        valid = bool(s.is_valid and len(s.solids()) == 1 and s.volume > 0)
        mods, mv = clip_mods(s, v["mods"], name) if v["mods"] else ([], 0.0)
        kw = dict(construction="gyroid", profile=v["profile"], hw=v["hw"], wall=T_SKIN, modifiers=mods or None,
                  modifier_mm3=mv if mods else None, meta=dict(v["meta"], deviations=DEVIATIONS, module="wing"))
        e = cl.export_part(s, name, v["material"], orientation=v["orientation"], rz=v["rz"], **kw)
        step_ok = _step_roundtrip_ok(name)      # rev3.3: STEP 다시 읽기 유효성 (OL2 무효 면이 메모리 검사로는 안 잡혔음)
        valid = valid and step_ok
        ins_ok = all(cl.insert_wall_ok(s, it["pos"], it["dir"]) for it in v["hw"].items if it["kind"] == "insert")
        lens_ok = all(it.get("screw_len") in cl.SCREW_LENGTHS for it in v["hw"].items if it["kind"] == "screw")
        fit240 = all(d <= cl.PRINT_MAX + 1e-6 for d in e["bbox_print"])
        if not fit240:
            fb = cl.fits_bed(s)
            if fb["ok"]:
                e = cl.export_part(s, name, v["material"], orientation=fb["orientation"], rz=fb["rz"], **kw)
                fit240 = all(d <= cl.PRINT_MAX + 1e-6 for d in e["bbox_print"])
        nm_edges = stl_nonmanifold_edges(cl.STL_DIR / f"{name}.stl")      # rev3.3 리뷰 D3 (modifier STL 은 겹쳐도 되므로 제외)
        ok = bool(valid and e["fits_bed"] and fit240 and ins_ok and lens_ok and e["material"] == "PLA" and nm_edges == 0)
        ok_all &= ok
        mb = e.get("mass_breakdown") or {}
        rows.append({"name": name, "material": e["material"], "construction": "gyroid", "profile": v["profile"], "bbox_print": e["bbox_print"],
                     "volume_cm3": round(e["volume_mm3"] / 1000, 1), "modifier_cm3": round(e["modifier_mm3"] / 1000, 2), "mass_g": e["est_mass_g"],
                     "modifier_overlap_mm3": CLIP_STATS.get(name), "mass_breakdown": mb, "valid": valid, "step_reread_ok": step_ok, "stl_nonmanifold_edges": nm_edges, "ins_ok": ins_ok, "screws_ok": lens_ok, "fit240": fit240, "ok": ok,
                     "hardware": e["hardware"], "t_build_s": v["meta"].get("t_build_s")})
        print(f"  {'OK ' if ok else 'BAD'} {name:16s} print {e['bbox_print']} V {e['volume_mm3'] / 1000:6.1f} cm³ mod {e['modifier_mm3'] / 1000:5.2f} cm³ "
              f"{e['est_mass_g']:6.1f} g (셸 {mb.get('shell_g')} · 채움 {mb.get('infill_g')} · mod {mb.get('modifier_g')})"
              f"{'' if valid else ' [무효]'}{'' if nm_edges == 0 else f' [STL 비다양체 모서리 {nm_edges}]'}{'' if ins_ok else ' [인서트 벽 부족]'}{'' if lens_ok else ' [나사 길이]'}")
    for name, (s, what) in refs.items():
        cl.export_ref(s, name, what)
    tot = round(sum(r["mass_g"] for r in rows), 1)
    tgt, gate = cl.mass_budget(float(g.wing.b))["wing"]
    print(f"날개 출력물 합 {tot} g (목표 {tgt}, 관문 {gate}) → {'OK' if tot <= tgt else ('관문 안' if tot <= gate else 'OVER')}")
    mass_ok = tot <= gate                       # 리뷰 D3: 무게 관문을 ok 에 넣음 (한계값은 cadlib.mass_budget 그대로)
    ok_all &= mass_ok
    res = {"rev": "3.3", "pitot_on": PITOT_ON, "rows": rows, "mass_total_g": tot, "budget": [tgt, gate], "mass_gate_ok": mass_ok,
           "info": info, "deviations": DEVIATIONS}
    if checks:
        t1 = time.time()
        print("OML 검사 …")
        res["oml"] = oml_check(g, parts)
        for k, r in res["oml"].items():
            print(f"  {'OK ' if r['ok'] else 'OUT'} {k:16s} 최대 {r['max_mm']} mm (꼭짓점 {r['n_vertices_out']}/{r['n_vertices']} > 0.05) {r['worst_at'] or ''}")
        print("간섭 검사 …")
        res["interference"] = interference(g, parts, lay, refs)
        for k, v in res["interference"].items():
            if k.startswith("_selftest"):
                print(f"  {'OK ' if v and v > 100 else 'BAD'} {k:44s} {v} mm³ (겹침을 잡아야 정상)")
            else:
                print(f"  {'OK ' if v is not None and v < 1.0 else ('??? ' if v is None else 'BAD')} {k:44s} {v} mm³")
        print("드라이버 길 (80 mm) …")
        res["driver_paths"] = driver_paths(parts)
        bad = [r for r in res["driver_paths"] if not r["clear"]]
        print(f"  나사 {len(res['driver_paths'])}개, 막힘 {len(bad)}: {bad[:4]}")
        pit_bad = []
        if "pitot_cover_R" in parts:
            print("피토 (CR-P1) …")
            res["pitot"] = pitot_checks(g, parts)
            for k, r in res["pitot"]["items"].items():
                print(f"  {'OK ' if r['ok'] else 'BAD'} {k:36s} {r['val']}")
            pit_bad = res["pitot"]["fails"]
        oml_bad = [k for k, r in res["oml"].items() if r["ok"] is False]
        itf_bad = [k for k, v in res["interference"].items() if (not k.startswith("_") and (v is None or v >= 1.0))
                   or (k.startswith("_selftest") and not (v and v > 100))]
        res["interference_bad"] = itf_bad
        ok_all &= not oml_bad and not itf_bad and not bad and not pit_bad
        res["check_time_s"] = round(time.time() - t1, 1)
    if images:
        try:
            render(parts, refs, cl.OUT_DIR / "img", lay)
        except Exception as e:  # noqa: BLE001
            print(f"[경고] 그림 실패: {e}")
    res["screws"] = [{"id": it.get("id"), "part": n_, "pos": it["pos"], "dir": it["dir"], "screw_len": it.get("screw_len"),
                      "head_surface": it.get("head_surface")} for n_, v in parts.items() for it in v["hw"].items if it["kind"] == "screw"]
    res["t_total_s"] = round(time.time() - t_all, 1)
    res["ok"] = bool(ok_all)
    (cl.OUT_DIR / "wing_report.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(f"전체 {res['t_total_s']} s. 결과:", "모두 통과" if ok_all else "실패 있음")
    return ok_all


if __name__ == "__main__":
    sys.exit(0 if main(checks="--no-check" not in sys.argv, images="--no-img" not in sys.argv) else 1)
