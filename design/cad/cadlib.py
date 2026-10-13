"""cadlib.py — 모든 파트 모듈이 쓰는 build123d 공통 도구 (build123d 0.11)

규칙 (REQUIREMENTS rev3: 출력물 240×240×240 = 베드 250 − 여유 5×2, 대각 배치 허용, 전부 일반 PLA):
  M3 열압입 인서트 : 구멍 Ø4.2, 입구 1 mm×45° 챔퍼, 깊이 6.7(막힌 구멍), 둘레 벽 ≥ 2.0 → 보스 Ø8.2 (≥ 8), 보스 채움 100 %
  M3 볼트          : 통과 구멍 Ø3.5, 머리 카운터보어 Ø6.0 × 3.2
  구입품 카본 튜브/봉/붐 : 참조 솔리드 (STL 안 냄), 출력물의 구멍은 지름 +0.2
좌표: x 코 끝 0 → 뒤 +, y 오른쪽 +, z 위 +, mm.

구멍 함수는 모두 '빼낼 도구 솔리드(cutter)'를 돌려준다:  part = part - insert_hole(p, d)
  pos       = 구멍 입구 (표면 위 점)
  direction = 파고 들어가는 방향 (재료 안쪽)
"""
from __future__ import annotations

import datetime
import json
import math
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from build123d import (Axis, Box, Edge, Compound, Cone, Cylinder, Face, Keep, Line, Location, Part, Plane, Polyline,
                       Pos, Rot, Solid, Spline, Vector, Wire, export_step, extrude, loft, Polygon,
                       Circle, Sketch, make_face)
from build123d import export_stl as _b3d_export_stl   # '상대' 처짐 — 겹침 거르기(to_manifold)에만

CAD_DIR = Path(__file__).resolve().parent
# 다른 날개폭 빌드는 build_all.py 가 CAD_OUT 환경변수로 출력 폴더를 따로 줌
OUT_DIR = Path(os.environ["CAD_OUT"]).resolve() if os.environ.get("CAD_OUT") else CAD_DIR / "out"
STL_DIR = OUT_DIR / "stl"
STEP_DIR = OUT_DIR / "step"
REF_DIR = STEP_DIR / "ref"
MANIFEST = OUT_DIR / "manifest.json"
FOIL_DIR = CAD_DIR / "foils"

# ------------------------------------------------------------------ 규칙 상수
BED = 250.0
MARGIN = 5.0
INSERT_D = 4.2          # M3 열압입 인서트 구멍
INSERT_CHAMFER = 1.0    # 입구 1 mm × 45°
INSERT_DEPTH = 6.7
INSERT_WALL = 2.0       # 구멍 둘레 최소 벽 (rev3: 1.6 → 2.0, 보스 외경 ≥ 8 REQUIREMENTS, cad_rev3_spec 항목 2)
INSERT_BOSS_D = INSERT_D + 2 * INSERT_WALL   # 8.2 — 보스 최소 지름
SCREW_D = 3.5           # M3 통과 구멍
CBORE_D = 6.0           # 머리 카운터보어
CBORE_DEPTH = 3.2
BORE_CLR = 0.2          # 구입 카본 튜브/봉 → 구멍 = 공칭 + 0.2
OVERSHOOT = 0.5         # 도구가 표면 밖으로 나가는 길이 (깨끗한 불리언)

# ------------------------------------------------------------------ rev3 규칙 (통합 담당, 2026-10-05 — REQUIREMENTS rev3)
PRINT_MAX = BED - 2 * MARGIN    # 240 — 출력물 최대 240 × 240 × 240, 대각 배치 허용 (fits_bed 가 rz 회전으로 찾음)
BOSS_MIN_D = 8.0                # 인서트 보스 외경 ≥ 8 (REQUIREMENTS), 보스는 꽉 채움 100 % (modifier)
BOSS_INFILL = 1.0               # 보스·혀·패드·나사 자리: 채움 100 % (슬라이서 modifier 볼륨, export_modifier)
MOD_D = 10.0                    # modifier 원통 지름 (보스 8.2 + 2 × 0.9)
SCREW_LENGTHS = (8, 12, 20)     # 나사 길이 세 가지만, 겉면에서 일직선 (HwLog.add('screw', ..., screw_len=, head_surface=))

# 출력물 무게 예산 (g, b 2050). 합 1500 = 목표, 관문 1800 (REQUIREMENTS rev3). 다른 날개폭은 (b/2050)² 로 축척.
# 근거: computeDesign printPlan 부피 모델(2026-10-05, b 2050, 착륙장치 PLA 포함 2439 g)을 1500 g 으로 줄인 비율 배분
#   (날개 601 · 동체 315 · 꼬리 191 · 노드 148 · 착륙장치 218 · 소품 26) 에서, 날개 +19(조종면 셸로 줄이기 쉬움),
#   동체 +5, 꼬리 +9(굽힘·포드), 노드 +2, 소품(착륙장치+혼+덮개) −34(아치를 속 빈 단면으로) 로 맞춤. 모두 추정.
# rev3.1 (2026-10-05, 사용자 결정 "날개도 자이로이드"): 날개 = 꽉 찬 외형 + 벽 1 + 자이로이드 5 % → 슬라이서 보정 모델 1276 g
#   (computeDesign printPlan wingGyro = CAD 조각별 gyroid_mass 1220 g + modifier 약 53 g, 노드 구간 wing_N 포함). 날개 밖 모듈 목표는 rev3 그대로(880).
#   합 목표 2160 = computeDesign 출력물 2157 g (닫힘 8.55 kg 의 근거). REQUIREMENTS 관문 1800 은 넘음 → 사용자 결정 대기 (REV3_1_REQUIREMENTS.md 2장).
# rev3.3 (2026-10-08, 통합 담당 — REQUIREMENTS 출력물 관문 2.5 kg · 목표 2.3 kg, DECISIONS 2026-10-08 "전부 추천대로"):
#   모듈 관문 합 = 2500 (전체 관문), 목표 합 = 2300. CAD 실측 (out/manifest est_mass_g, 2026-10-07 밤 꼬리 공식 빌드 뒤, 피토판 = out_pitot):
#   날개 1334.6 (+피토 36.4 = 1371.0) · 동체 492.5 (+피토 4.8 = 497.3) · 꼬리 302.2 (관문 무게 317.5 = + 조종면 modifier) · 노드 183.0 · 소품 181.0.
#   wing 1375 = 피토 날개 1371 + 여유 (DECISIONS: 날개 관문 +26 g ≈ 1375). nodes 185 (DECISIONS). tail 240 (꼬리면 자이로이드 3 % 시도 목표).
#   fuselage 500 = 2500 − 1375 − 185 − 240 − 200 (피토판 동체 497.3 이 들어감; rev3 의 384 는 rev3 경량 목표에서 나눈 추정이라 실측 492.5 와 맞지 않았음).
#   small 200 = 실측 181 + 여유 (rev3.1 252 에서 줄임 — 전체 2500 안에 맞추려고).
#   목표: 날개 1300 · 동체 450 · 꼬리 200 · 노드 160 · 소품 190 = 2300 (모두 추정 배분).
# rev3.3b (2026-10-08, 통합 담당 — DECISIONS 2026-10-08 "날개 자이로이드 5 → 3 %, 벽 1줄 유지"):
#   날개 기대 무게 1153.9 g = rev3.3 통합 빌드 manifest (2026-10-08T13:25) 날개 20 파트의 gyroid_mass 분해 (shell_g · infill_g · modifier_g) 를
#   f_eff 3 % (0.0433) 로 다시 계산 (채움 × 0.0433/0.0681, modifier × (1−0.0433)/(1−0.0681); 서보·피토 덮개는 채움 0 이라 그대로). 5 % 빌드 1371.4 → −217.5 g (추정, 빌드 아님).
#   날개 관문 1170 = 1153.9 + 약 16 g (1.4 %, rev3.3 의 1371 → 1375 처럼 모델 오차·피토 몫 정도의 작은 여유), 목표 1155 (≈ 기대값).
#   모듈 관문 합은 이제 2295 (< 전체 관문 2500) — 날개에서 줄인 205 g 은 다른 모듈에 나눠 주지 않는다 (관문을 느슨하게 하지 않음).
#   그래서 합 검사는 "== 2500" → "≤ 2500" (전체 관문은 budget_report 가 PRINTED_GATE_G 로 따로 판정, 그대로).
#   기대 출력물 (모델 추정): 2600.8 − 217.5 = 2383.3 g < 2500 (꼬리 353.6 > 대안 320 · 동체 512 > 500 은 그대로 OVER).
MASS_BUDGET_G = {   # 모듈: (목표, 관문)
    "wing": (1155, 1170),     # rev3.3b: 자이로이드 3 % 기대 1153.9 + 여유 (위 주석). rev3.3 (1300, 1375) @ 5 %.
    # rev3.3 (1300, 1375): 중앙날개 C L/R, 노드 구간 N L/R, 바깥 날개 6, 보조익 6, 서보 덮개 2, 피토 덮개 2 (gyroid 벽 1 · 5 %). rev3.1 (1280, 1345)
    "fuselage": (410, 430),   # rev3.8 (통합 담당 2026-10-11, Q10 위임 — 계획서 D-1 제안을 출발점, 4단계 빌드 실측으로 다시 확정): 접착 이음으로
    #   나사 혀·패드·U 링 빠짐 → 약 404~410 g 추정 (rev3.7a 504.6). 전자장비 받침 (폰 홀스터·보드 받침, 약 +15~25 g 추정) 은 이 추정에 없음 → 빌드 뒤 확인.
    #   이전 (450, 515) = 2026-10-08 사용자: 실제 512 g 에 맞춤 (전 500)
    # rev3.3: 합친 중앙 조각 + 코 2 + 꼬리 1 + 이음쇠 3 + 해치 + 방화벽 + FC 판 (피토 끝 리브 구멍 포함). rev3.1 (320, 384)
    "tail": (200, 240),       # 핀+굽힘+포드 2, 수평판 3, 승강타 3, 방향타 2, 붐 플러그 2, 꼬리 서보 덮개 — 관문 무게 = 모델 + 조종면 modifier (parts_tail)
    "nodes": (160, 186),      # rev3.5b (2026-10-09 통합 담당): 실측 185.2 g 에 맞춤 (FEA 노드 캡 다리 7 mm, 사용자 승인 방식 = 실측 + 약 0). 이전 185. rev3.3: 노드 클램프 4 + 캡 4 + 붐 앞 마개 2 + 스파 고리 4 (구매 모터 마운트 제외). rev3.1 (150, 180)
    "small": (330, 450),   # rev3.6 붐 다리 엘보·발 + 유선형 덮개 (실제 444 g; 목표는 합 2300 맞춤으로 330 유지) —      # rev3.5 (2026-10-09 통합 담당, 붐 다리 시대 실측): 엘보 아래 반쪽 4 × 52.3 (보스 R16 · 100 %, FEA 74b6cb5) + 위 반쪽 4 × 13.2
                              #   + 발 4 × 15.4 + 혼 5 7.5 = 331.1 g. 옛 (190, 200) 은 rev3.3 동체 아래 PLA 아치 시절 값 (rev3.4 붐 다리부터 OVER 로 남아 있었음). rev3.1 (210, 252)
}
PRINTED_TARGET_G = 2300   # 전체 출력물 목표 @ b 2050 (REQUIREMENTS 2026-10-08)
PRINTED_GATE_G = 2660     # rev3.6 다리 덮개 (위임 결정 2026-10-09). 이전: 전체 출력물 필수 관문 @ b 2050 (DECISIONS 2026-10-09 위임 결정 — FEA 보강 엘보 +65 g, 이전 2500 REQUIREMENTS 2026-10-08)
assert sum(v[1] for v in MASS_BUDGET_G.values()) <= PRINTED_GATE_G and sum(v[0] for v in MASS_BUDGET_G.values()) <= PRINTED_TARGET_G   # rev3.3b: == → ≤ (날개 3 %, 위 주석)
assert all(t_ <= g_ for t_, g_ in MASS_BUDGET_G.values()), "모듈 목표 > 관문"   # rev3.8 (계획서 M2): 모듈마다 목표 ≤ 관문
# 대안 관문 (DECISIONS 2026-10-08): 꼬리면(수평판·승강타·핀·방향타) 자이로이드 3 % 를 시도한 뒤에도 240 을 못 맞추면 꼬리 관문 약 320.
#   켜는 법: 꼬리 담당 시도 보고(design/cad/reviews/ 또는 PROGRESS)가 나온 뒤 통합 담당이 MASS_GATE_FALLBACK_ACTIVE 에 "tail" 을 넣음 (지금은 꺼짐).
#   켜면 모듈 관문 합이 2580 이 되므로 전체 관문 2500 을 지키려면 다른 모듈에서 80 g 을 덜어야 함 — budget_report 가 전체 관문을 따로 봄.
MASS_GATE_FALLBACK_G = {"tail": 413}   # rev3.8 4단계 확정 (통합 담당 2026-10-11, Q10 위임): 꼬리 모듈 빌드 실측 관문 무게 412.3 g (출력물 394.1 + 조종면 modifier 18.2,
#   CAD 모델, 슬라이스 전 — 꼬리 담당 eb1cae8) → 413 (사용자 승인 방식 '실측 + 약 0', 2026-10-09 노드 186·꼬리 356 과 같음).
#   근거: 계획 추정 362.5 보다 +50 g 인 이유 = 수평판 시위 120 → 138 · 서보 자리 2 + modifier · 기운 핀 외피 0.42 지키려는 뿌리 두께 늘림·등지느러미 아래끝 채움 (약 +8 g/쪽).
#   전체 출력물은 동체 접착 이음 (−109 g) 덕분에 관문 2660 안 (빌드 실측은 mass_cg). 줄일 후보 (등지느러미 필렛 아래끝 각 두기, 약 −8 g/쪽 추정) 는 rev3.9 꼬리 담당 몫.
#   이전 370 = 2단계 추정 (개념 362.5 + 여유). 모듈 관문 합 (대안 켬) 1170 + 430 + 413 + 186 + 450 = 2649 ≤ 2660, 목표 합 1155 + 410 + 200 + 160 + 330 = 2255 ≤ 2300.
#   이전 356 = rev3.5b (2026-10-09 통합 담당): 실측 355.8 g (핀 스파 Ø10 소켓) 에 맞춤, 사용자 승인 방식. 2026-10-08 사용자: 353.6 → 355 (전 320)
MASS_GATE_FALLBACK_ACTIVE: tuple = ("tail",)   # rev3.3 통합 (2026-10-08): 꼬리 자이로이드 3 % 시도 뒤 353.6 g > 240 (reviews/rev3_3_tail_build.md) → 사용자 승인 대안 관문 켬
MASS_REF_B = 2050.0
assert all(MASS_BUDGET_G[m][0] <= v for m, v in MASS_GATE_FALLBACK_G.items())
# rev3.8 출력물이 아닌 새 무게 항목 (CR-B1 접착제 · CR-H2 구입 걸쇠 · CR-E1 폰·STM32). 숫자의 원천은 computeDesign (BOND38 · LATCH38 · AVI38) 하나 —
# 여기서는 geom 에서 읽는 이름만 둔다 (CR-B1: 점검 도구 mass_cg 가 '접착제' 줄은 computeDesign items 에서 빼고 print.mBond 로 더함, 계획서 C-5).
REV38_NONPRINT_KEYS = {"bond_g": ("print", "mBond"), "latch_item": "해치 토글 걸쇠", "phone_item": "폰 ", "mcu_item": "STM32 보드"}


def rev38_nonprint(g) -> dict:
    """rev3.8 출력물 밖 무게 (g): 동체 이음 접착제 (CR-B1, geom print.mBond), 걸쇠·폰·STM32 (geom parts.items 이름으로 찾음). 없으면 0"""
    items = list(g.parts.get("items", []) or [])

    def find(prefix):
        it = next((q for q in items if str(q["n"]).startswith(prefix)), None)
        return (float(it["g"]), float(it["x"])) if it else (0.0, None)
    out = {"bond_g": float(g.print.get("mBond", 0.0) or 0.0)}
    for k, pre in (("latch", REV38_NONPRINT_KEYS["latch_item"]), ("phone", REV38_NONPRINT_KEYS["phone_item"]), ("mcu", REV38_NONPRINT_KEYS["mcu_item"])):
        out[k + "_g"], out[k + "_x"] = find(pre)
    return out
MODULE_OF_PREFIX = (("wing_", "wing"), ("ail_", "wing"), ("servo_cover_", "wing"), ("pitot_cover_", "wing"), ("fus_", "fuselage"),
                    ("tail_", "tail"), ("node_", "nodes"), ("gear_", "small"), ("horn_", "small"), ("small_", "small"))

# 가벼운 출력 방식 (rev3). export_part(construction=...) 에 넘기는 이름과 쓰는 곳
# block/gear 의 wall·infill 은 rev3 모듈(light_mass 호출) 호환용 = 벽 줄 수 × SLICER_CAL t_wall, 채움 = f_eff(5 %). 새 코드는 profile 을 쓸 것.
LIGHT_RULES = {   # rev3.1 (2026-10-05 사용자 결정): 날개·블록류 = 꽉 찬 외형 + gyroid, 꼬리면·동체 외피 = rev3 셸 그대로
    "wing_panel": {"construction": "gyroid", "profile": "wing", "note": "날개 조각(중앙 C·노드 구간 N·바깥 O): 꽉 찬 외형 + 스파·튜브·배선 구멍만. 리브·속 빈 칸 모델링 금지. 혀·패드·인서트 보스 = modifier 100 %"},
    "aileron": {"construction": "gyroid", "profile": "wing", "note": "보조익: 꽉 찬 외형 + 카본 힌지봉 Ø3 구멍. 너클·혼 자리 = modifier 100 %"},
    "control_surface": {"construction": "vase", "wall": 0.45, "note": "승강타·방향타 (꼬리면은 rev3 셸 유지): 외피 단일벽 0.45 + 힌지 띠·혼 보스만 modifier 100 %"},
    "tail_surface": {"construction": "shell", "wall": 0.45, "note": "수평판·핀: 외피 1줄 + 리브 0.45 + 스파 슬리브 벽 2줄 (rev3 유지)"},
    "fuselage_shell": {"construction": "shell", "wall": 0.62, "note": "동체 외피 (rev3 유지), 이음 링·패드만 두껍게"},
    "block": {"construction": "gyroid", "profile": "block", "wall": 1.05, "infill": 0.0681, "note": "노드 클램프·포드·붐 플러그·방화벽·FC 판·혼: 꽉 찬 외형 + 벽 3~5줄 + 자이로이드 5 %, 인서트·클램프 자리 modifier 100 %"},
    "gear": {"construction": "gyroid", "profile": "gear", "wall": 1.40, "infill": 0.0681, "note": "PLA 착륙장치: 꽉 찬 외형 + 벽 4줄 + 자이로이드 5 %, 볼트 자리 modifier 100 %"},
}


# ------------------------------------------------------------------ rev3.1 자이로이드 출력 방식 (사용자 결정 2026-10-05, 통합 담당)
# 날개·블록류(노드 클램프·꼬리 이음·방화벽·착륙장치·혼)는 **꽉 찬 외형**으로 모델링(리브·속 빈 칸 없음)하고 슬라이서에서
# 벽 n 줄 + 위/아래 꽉 찬 층 + 자이로이드 채움 f 로 출력한다. 인서트 보스·클램프·혀·너클은 modifier 볼륨(채움 100 %)으로.
# 무게 = gyroid_mass(): 계수는 Bambu Studio 2.5.0.66 슬라이스로 보정 (tools/slice_calibrate.py → out/slice_calibration.json,
#   2026-10-05: 대표 4파트 × 벽 1/2/3/5 × 채움 0/3/4/5/10/15 % = 30 슬라이스, 날개 ±3 % (벽 2·채움 0 만 −8.5 %), 블록 ±5 %, 얇은 착륙장치 아치 ±14 %).
SLICER_CAL = {
    "source": "tools/slice_calibrate.py, Bambu Studio 2.5.0.66, X1C 0.4 nozzle, 0.20mm Standard, Generic PLA 1.24, 2026-10-05",
    "t_wall": 0.349,        # 벽 1줄의 유효 두께 mm (공칭 0.45 의 0.775배 — 선폭 0.42/0.45 · 층 0.2 의 실제 단면, 슬라이서 g 에 맞춤)
    "t_layer": 0.192,       # 꽉 찬 위/아래 층 1장의 유효 두께 mm (층 높이 0.2)
    "f_eff": {0.0: 0.0, 0.03: 0.0433, 0.04: 0.0503, 0.05: 0.0681, 0.10: 0.1117, 0.15: 0.1616, 1.0: 1.0},  # 공칭 채움 → 실제 부피 비 (자이로이드)
    "err": {"wing": "±3 %", "block": "±5 %", "thin_gear": "−9 ~ +14 % (얇은 단면에서 벽이 겹침 — 모델이 벽 5줄을 크게 봄)"},
}
# 파트 종류별 슬라이서 프로필 (export_part(profile=...) 로 넘기고 manifest 'slicer_profile' 에 기록)
SLICER_PROFILES = {
    "wing":    {"walls": 1, "top": 5, "bottom": 3, "infill": 0.03, "pattern": "gyroid",
                "note": "날개·보조익 (세워 출력). 기본 벽 1줄 0.45 + 자이로이드 3 % (DECISIONS 2026-10-08, rev3.3 까지 5 %). 벽 2줄은 +38 % 무게 (보정 슬라이스 109 → 151 g / 194 mm 조각)"},
    "block":   {"walls": 3, "top": 5, "bottom": 3, "infill": 0.05, "pattern": "gyroid",
                "note": "노드 클램프·꼬리 이음(포드·플러그)·방화벽·FC 판·혼. 벽 3~5줄, 인서트·클램프 자리는 modifier 100 %"},
    "block5":  {"walls": 5, "top": 5, "bottom": 3, "infill": 0.05, "pattern": "gyroid",
                "note": "하중 큰 블록 (노드 클램프 붐 반쪽, 착륙장치 아치 다리)"},
    "gear":    {"walls": 4, "top": 5, "bottom": 3, "infill": 0.05, "pattern": "gyroid",
                "note": "PLA 착륙장치 (사용자 결정: 블록류 5 % 자이로이드). 단면이 얇아 벽이 거의 전부"},
}


def _f_eff(f: float) -> float:
    """공칭 채움 f → 보정된 실제 부피 비 (표 사이 직선 보간)"""
    tab = sorted(SLICER_CAL["f_eff"].items())
    f = max(0.0, min(1.0, float(f)))
    for (a, va), (b, vb) in zip(tab, tab[1:]):
        if a <= f <= b:
            return va + (vb - va) * (f - a) / (b - a)
    return f


def acc_volume(shape, eps: float = 1e-4) -> float:
    """정확한 부피 mm³ (BRepGProp eps 적분). build123d 기본 .volume (eps 없음) 은 매끈한 로프트에서 9~18 % 틀림
    (동체 담당 2026-10-05: OML 14.48 → 13.28 dm³ = 메시 부피, reviews/rev3_fus_build.md 8.2-1). 실패하면 기본 .volume."""
    try:
        from OCP.BRepGProp import BRepGProp
        from OCP.GProp import GProp_GProps
        p = GProp_GProps()
        BRepGProp.VolumeProperties_s(shape.wrapped, p, eps, False)
        v = float(p.Mass())
        if v > 0:
            return v
    except Exception:  # noqa: BLE001
        pass
    return float(shape.volume)


# ------------------------------------------------------------------ 절대 처짐 메시 · 메시 부피 (rev3.2, 리뷰 rev3_2 D1/D2)
# build123d export_stl 은 '상대' 처짐 → 큰 B-spline 면에서 STL 오차 ~1 mm (리뷰 rev3_2_fus_nurbs D1).
# BRepGProp 부피 적분은 NURBS 에서 틀림 (D2) → 절대 처짐 메시 두 개의 Richardson 외삽 (parts_fuselage.mesh_props 와 같은 방법).
MESH_TOL, MESH_ANG = 0.01, 0.2      # 절대 처짐 mm, 각도 rad (+ ForceFaceDeflection)


def mesh_abs(wrapped, tol: float = MESH_TOL, ang: float = MESH_ANG, clean: bool = True):
    """절대 처짐 BRepMesh (ForceFaceDeflection). wrapped = TopoDS_Shape (제자리 삼각형). clean=False 면 기존 삼각형 유지."""
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRepTools import BRepTools
    from OCP.IMeshTools import IMeshTools_Parameters
    if clean:
        BRepTools.Clean_s(wrapped)
    P = IMeshTools_Parameters()
    P.Deflection, P.Angle, P.Relative, P.InParallel = tol, ang, False, True
    P.ForceFaceDeflection = True
    BRepMesh_IncrementalMesh(wrapped, P)


def _write_stl(wrapped, file_path, ascii_format: bool = False) -> bool:
    from OCP.StlAPI import StlAPI_Writer
    w = StlAPI_Writer()
    w.ASCIIMode = bool(ascii_format)
    return bool(w.Write(wrapped, str(file_path)))


def export_stl(to_export, file_path, tolerance: float = MESH_TOL, angular_tolerance: float = MESH_ANG,
               ascii_format: bool = False) -> bool:
    """STL 내보내기 — 절대 처짐 (mm) + ForceFaceDeflection (build123d export_stl 의 상대 처짐 대신, 리뷰 rev3_2 D1).
    export_part 가 이 이름으로 부름 (parts_fuselage 는 프로세스 안에서 자기 점검 버전으로 바꿔 끼움)."""
    mesh_abs(to_export.wrapped, tolerance, angular_tolerance)
    return _write_stl(to_export.wrapped, file_path, ascii_format)


def mesh_tris(wrapped, tol: float = MESH_TOL, ang: float = MESH_ANG):
    """형상 복사본을 절대 처짐으로 메시 → 삼각형 배열 (n, 3, 3). 원본 삼각형은 건드리지 않음."""
    import os as _os
    import struct
    import tempfile
    import numpy as np
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
    cp = BRepBuilderAPI_Copy(wrapped, True, False).Shape()
    mesh_abs(cp, tol, ang)
    fd, fn = tempfile.mkstemp(suffix=".stl"); _os.close(fd)
    try:
        _write_stl(cp, fn)
        data = open(fn, "rb").read()
    finally:
        _os.remove(fn)
    n = struct.unpack_from("<I", data, 80)[0]
    return np.frombuffer(data, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", 9), ("a", "<u2")]), count=n,
                         offset=84)["v"].reshape(-1, 3, 3).astype(np.float64)


def _tri_vol_cg(v):
    import numpy as np
    if len(v) == 0:
        return 0.0, (0.0, 0.0, 0.0)
    o = v.reshape(-1, 3).mean(axis=0)
    w = v - o
    dv = np.einsum("ij,ij->i", w[:, 0], np.cross(w[:, 1], w[:, 2])) / 6.0
    vol = float(dv.sum())
    if abs(vol) < 1e-12:
        return 0.0, tuple(float(x) for x in o)
    c = (w.sum(axis=1) / 4.0 * dv[:, None]).sum(axis=0) / vol + o
    return abs(vol), tuple(float(x) for x in c)


def mesh_props(shape, tol: float = MESH_TOL, ang: float = MESH_ANG):
    """(부피 mm³, 부피 중심 (x, y, z)) — 절대 처짐 메시 (tol, 2·tol) 부호 부피의 Richardson 외삽 V ≈ 2·V(d) − V(2d).
    NURBS 에서도 맞음 (동체 담당 측정: 직접 고운 메시와 차 ≤ 0.015 %). shape = build123d 형상 또는 TopoDS_Shape.
    평면 삼각형 BRep (메시 커널) 에서는 V(d) = V(2d) = 정확값."""
    w = getattr(shape, "wrapped", shape)
    v1, c1 = _tri_vol_cg(mesh_tris(w, tol, ang))
    v2, c2 = _tri_vol_cg(mesh_tris(w, 2 * tol, min(1.5 * ang, 0.5)))
    v = 2 * v1 - v2
    if v <= 0 or v2 <= 0:
        return v1, c1
    c = tuple((2 * v1 * a - v2 * b) / v for a, b in zip(c1, c2))
    return v, c


def common_volume(a, b, fuzzy: float = 1e-4) -> float:
    """두 형상 (build123d 또는 TopoDS) 의 겹친 부피 mm³ — OCC Common + mesh_props (BRepGProp 적분 대신, 리뷰 D2). 실패 = nan."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
    op = BRepAlgoAPI_Common(getattr(a, "wrapped", a), getattr(b, "wrapped", b))
    op.SetFuzzyValue(fuzzy)
    op.Build()
    if not op.IsDone():
        return float("nan")
    try:
        return abs(mesh_props(op.Shape())[0])
    except Exception:  # noqa: BLE001
        from OCP.BRepGProp import BRepGProp
        from OCP.GProp import GProp_GProps
        pr = GProp_GProps()
        BRepGProp.VolumeProperties_s(op.Shape(), pr, 1e-4, False)
        return abs(pr.Mass())


def print_areas(printed, tol: float = 0.05, ang: float = 0.2) -> dict:
    """출력 방향(베드 = XY, 위 = +Z) 형상의 겉넓이 나눔 mm²: side = Σ넓이·√(1−n_z²) (벽이 덮는 몫), up/dn = Σ넓이·max(±n_z,0) (꽉 찬 위/아래 층 몫)"""
    import numpy as np
    vs, tris = printed.tessellate(tol, ang)
    V = np.array([[v.X, v.Y, v.Z] for v in vs], float)
    T = np.array(tris, int)
    if len(T) == 0:
        a = float(printed.area)
        return {"A": a, "side": a, "up": 0.0, "dn": 0.0}
    t = V[T]
    c = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n2 = np.linalg.norm(c, axis=1)
    ar = n2 / 2
    nz = c[:, 2] / np.maximum(n2, 1e-12)
    return {"A": float(ar.sum()), "side": float((ar * np.sqrt(np.clip(1 - nz ** 2, 0, 1))).sum()),
            "up": float((ar * np.clip(nz, 0, None)).sum()), "dn": float((ar * np.clip(-nz, 0, None)).sum())}


def gyroid_mass(vol: float, areas: dict, walls: int = 1, infill: float = 0.05, top: int = 5, bottom: int = 3,
                rho: float = 1.24, modifier_mm3: float = 0.0) -> dict:
    """벽 + 위/아래 층 + 자이로이드 채움 + modifier 100 % 의 추정 질량 g (슬라이서 보정 SLICER_CAL).
       셸 = A_side · walls · t_wall + (A_up · top + A_dn · bottom) · t_layer  (≤ 부피)
       채움 = f_eff(infill) · (부피 − 셸)
       modifier = modifier 부피 · (1 − f_eff) (그 자리를 채움으로 이미 센 몫을 빼고 100 % 로)"""
    tw, tl = SLICER_CAL["t_wall"], SLICER_CAL["t_layer"]
    shell = min(vol, areas["side"] * walls * tw + (areas["up"] * top + areas["dn"] * bottom) * tl)
    fe = _f_eff(infill)
    fill = fe * max(0.0, vol - shell)
    mod = max(0.0, min(modifier_mm3, vol - shell)) * (1.0 - fe)
    k = rho / 1000
    return {"g": round((shell + fill + mod) * k, 2), "shell_g": round(shell * k, 2), "infill_g": round(fill * k, 2),
            "modifier_g": round(mod * k, 2), "f_eff": round(fe, 4), "walls": walls, "top": top, "bottom": bottom}


def light_mass(part, wall: float = 1.2, infill: float = 0.15, rho: float = 1.24) -> float:
    """벽 + 채움 출력 추정 질량 g: 겉넓이 × 벽 × ρ + (부피 − 겉넓이 × 벽) × 채움 × ρ (보스 100 % 는 modifier 로 따로 더함)"""
    v, a = acc_volume(part), float(part.area)
    shell = min(v, a * wall)
    return (shell + max(0.0, v - shell) * infill) * rho / 1000


def module_of(name: str) -> str | None:
    for pre, mod in MODULE_OF_PREFIX:
        if name.startswith(pre):
            return mod
    return None


def mass_budget(b: float = MASS_REF_B) -> dict:
    """모듈별 (목표, 관문) g — 날개폭 b 로 축척. MASS_GATE_FALLBACK_ACTIVE 에 든 모듈은 대안 관문 (DECISIONS 2026-10-08)"""
    k = (float(b) / MASS_REF_B) ** 2
    return {m: (round(t * k), round((MASS_GATE_FALLBACK_G[m] if m in MASS_GATE_FALLBACK_ACTIVE else g_) * k))
            for m, (t, g_) in MASS_BUDGET_G.items()}


def printed_gate(b: float = MASS_REF_B) -> tuple:
    """전체 출력물 (목표, 관문) g @ b — REQUIREMENTS 2026-10-08 2300 / 2500 @ b 2050, (b/2050)² 축척"""
    k = (float(b) / MASS_REF_B) ** 2
    return round(PRINTED_TARGET_G * k), round(PRINTED_GATE_G * k)


def entry_mass_g(e: dict) -> float:
    """manifest 파트 한 줄의 출력 무게 g = est_mass_g + meta.modifier_extra_g (rev3.3 꼬리 리뷰 D4: 단일벽 조종면의 modifier 몫은
    parts_tail 이 meta 에만 적음 → budget_report · mass_cg · print_list 가 모두 이 함수로 같은 장부를 봄)"""
    return float(e.get("est_mass_g") or 0) + float((e.get("meta") or {}).get("modifier_extra_g") or 0)


def budget_report(manifest: dict | None = None, b: float = MASS_REF_B) -> dict:
    """manifest 의 est_mass_g 를 모듈별로 합쳐 예산과 비교 (빌드 뒤 build_all·점검 도구가 부름)"""
    m = manifest if manifest is not None else _load_manifest()
    bud = mass_budget(b)
    got: dict = {k: 0.0 for k in bud}
    other = 0.0
    for n, e in (m.get("parts") or {}).items():
        if n.startswith("_"):      # 시험 파트 (_selftest_block 등) 는 기체 무게가 아님 (rev3.3, mass_cg 와 같게)
            continue
        mod = module_of(n)
        if mod in got:
            got[mod] += entry_mass_g(e)
        else:
            other += entry_mass_g(e)
    fb_k = (float(b) / MASS_REF_B) ** 2
    rows = {k: {"g": round(got[k], 1), "target": bud[k][0], "gate": bud[k][1],
                "status": "OK" if got[k] <= bud[k][0] else ("GATE" if got[k] <= bud[k][1] else "OVER")} for k in bud}
    for k, gfb in MASS_GATE_FALLBACK_G.items():   # 대안 관문은 정보로만 (켜지기 전에는 판정에 안 씀)
        if k in rows:
            rows[k]["fallback_gate"] = round(gfb * fb_k)
            rows[k]["fallback_active"] = k in MASS_GATE_FALLBACK_ACTIVE
    tot = sum(got.values()) + other
    tgt_all, gate_all = printed_gate(b)   # rev3.3: 전체 관문은 REQUIREMENTS 값 (모듈 관문 합이 대안 관문으로 커져도 2500 그대로)
    return {"modules": rows, "other_g": round(other, 1), "total_g": round(tot, 1),
            "target_g": tgt_all, "gate_g": gate_all, "module_gate_sum_g": sum(v[1] for v in bud.values())}

MATERIALS = {  # 출력물 밀도 g/cm³ (airframe_design.html MAT 과 같음)
    "LW": {"n": "LW-PLA (발포)", "rho": 0.60},
    "PLA": {"n": "PLA", "rho": 1.24},
    "PETG": {"n": "PETG", "rho": 1.27},
    "ASA": {"n": "ASA", "rho": 1.07},
    "PCF": {"n": "PETG-CF", "rho": 1.30},
    "PACF": {"n": "PA-CF (PAHT-CF)", "rho": 1.20},
    "TPU": {"n": "TPU 95A", "rho": 1.21},
    "CF": {"n": "카본 (구입품)", "rho": 1.55},
}
_ALIAS = {"LW-PLA": "LW", "PETG-CF": "PCF", "PA-CF": "PACF", "PAHT-CF": "PACF", "TPU 95A": "TPU", "CARBON": "CF"}

# 제작 방식 (매니페스트 construction) — 파트별로 반드시 하나 지정
CONSTRUCTIONS = {
    "solid": "솔리드 구조 출력 (PETG/PA-CF 등, 벽·채움으로 출력) — 질량 = 부피 × ρ × fill",
    "shell": "실제 얇은 외피(단일벽 0.42~0.62) + 리브 + 스파 튜브를 모델링 — 질량 = 부피 × ρ",
    "vase": "솔리드 외형 + 스파 구멍; 단일 벽(vase/1줄 벽) 출력 — 질량 = 겉넓이 × 벽 × ρ (+ 내부 리브 별도)",
    "light": "솔리드 외형을 벽(wall) + 채움(fill, 기본 0.15) 으로 출력 (rev3 블록·포드·착륙장치) — 질량 = light_mass(), 보스 100 % 는 modifier",
    "gyroid": "rev3.1: 꽉 찬 외형 + 벽 n줄 + 위/아래 층 + 자이로이드 채움 (SLICER_PROFILES) — 질량 = gyroid_mass() (슬라이서 보정 SLICER_CAL) + modifier 100 %",
}


def mat_key(m: str) -> str:
    k = _ALIAS.get(m.upper() if m.upper() in _ALIAS else m, m)
    k = _ALIAS.get(k, k)
    if k not in MATERIALS:
        raise KeyError(f"모르는 재료 {m!r} (가능: {list(MATERIALS)} / {list(_ALIAS)})")
    return k


# ------------------------------------------------------------------ 하드웨어 기록
@dataclass
class HwLog:
    """파트에 쓴 인서트·볼트·구멍 기록 → 매니페스트"""
    items: list = field(default_factory=list)

    def add(self, kind: str, pos, direction, **spec):
        self.items.append({"kind": kind, "pos": [round(float(v), 3) for v in Vector(pos)],
                           "dir": [round(float(v), 4) for v in Vector(direction).normalized()], **spec})

    def counts(self) -> dict:
        c: dict = {}
        for it in self.items:
            key = it["kind"] + (f" {it['label']}" if it.get("label") else "")
            c[key] = c.get(key, 0) + 1
        return c


def _plane(pos, direction, up=None) -> Plane:
    """local Z = -direction (구멍은 local -Z 로 파고 듦), 입구 = origin"""
    z = -Vector(direction).normalized()
    if up is not None:
        u = Vector(up)
        u = u - z * u.dot(z)
        if u.length > 1e-9:
            y = u.normalized()
            return Plane(origin=Vector(pos), x_dir=y.cross(z), z_dir=z)
    return Plane(origin=Vector(pos), z_dir=z)


def _cyl(r, z0, z1) -> Solid:
    """local Z 축 원통 z0..z1"""
    return Solid.make_cylinder(r, z1 - z0, Plane((0, 0, z0)))


def _cone(r0, r1, z0, z1) -> Solid:
    return Solid.make_cone(r0, r1, z1 - z0, Plane((0, 0, z0)))


# ------------------------------------------------------------------ 구멍 도구
def insert_hole(pos, direction=(0, 0, -1), depth: float = INSERT_DEPTH, log: HwLog | None = None,
                label: str = "M3 insert") -> Solid:
    """M3 열압입 인서트 구멍: Ø4.2 × 깊이 6.7, 입구 1 mm×45° 챔퍼 (입구 Ø6.2)."""
    r = INSERT_D / 2
    t = _cyl(r, -depth, OVERSHOOT)
    t = t.fuse(_cone(r, r + INSERT_CHAMFER, -INSERT_CHAMFER, 0))
    t = t.fuse(_cyl(r + INSERT_CHAMFER, 0, OVERSHOOT))
    if log is not None:
        log.add("insert", pos, direction, label=label, d=INSERT_D, depth=depth, chamfer=INSERT_CHAMFER)
    return _plane(pos, direction).location * t


def insert_boss(pos, direction=(0, 0, -1), height: float = INSERT_DEPTH + 1.0, d: float = INSERT_BOSS_D + 0.6) -> Solid:
    """인서트 구멍을 받칠 원통 보스 (입구에서 direction 쪽으로 height). 기본 Ø8.0 (벽 1.9)."""
    return _plane(pos, direction).location * _cyl(d / 2, -height, 0)


def clearance_hole(pos, direction=(0, 0, -1), length: float = 10.0, counterbore: bool = True,
                   cb_depth: float = CBORE_DEPTH, cb_d: float = CBORE_D, log: HwLog | None = None,
                   label: str = "M3 screw", **spec) -> Solid:
    """M3 통과 구멍 Ø3.5 (길이 length, 입구부터) + 입구 카운터보어 Ø6.0 × 3.2 (머리).
    나사 기록 규약(tools/screw_audit.py): spec 에 id=, screw_len=8|12|20, head_surface="lower"|"side"|... 를 넘기면
    hardware 로그에 그대로 기록됨. pos = 머리 쪽 입구(겉면), direction = 머리 → 부품 안쪽."""
    t = _cyl(SCREW_D / 2, -length - OVERSHOOT, OVERSHOOT)
    if counterbore:
        t = t.fuse(_cyl(cb_d / 2, -cb_depth, OVERSHOOT))
    if log is not None:
        log.add("screw", pos, direction, label=label, d=SCREW_D, length=length,
                counterbore=[cb_d, cb_depth] if counterbore else None, **spec)
    return _plane(pos, direction).location * t


def counterbore(pos, direction=(0, 0, -1), d: float = CBORE_D, depth: float = CBORE_DEPTH) -> Solid:
    """카운터보어만 (Ø6.0 × 3.2)"""
    return _plane(pos, direction).location * _cyl(d / 2, -depth, OVERSHOOT)


def bore(pos, direction, length: float, d_nominal: float, clearance: float = BORE_CLR, teardrop_up=None,
         log: HwLog | None = None, label: str = "") -> Solid:
    """구입품 튜브/봉 구멍: 지름 = 공칭 + 0.2. teardrop_up=(0,0,1) 이면 수평 구멍 위쪽 45° 티어드롭.
    pos = 입구, direction 방향으로 length 만큼 (양 끝 OVERSHOOT)."""
    d = d_nominal + clearance
    r = d / 2
    if teardrop_up is None:
        t = _cyl(r, -length - OVERSHOOT, OVERSHOOT)
        pl = _plane(pos, direction)
    else:
        pl = _plane(pos, direction, up=teardrop_up)       # local Y = 위
        k = r * math.sqrt(2)
        q = r / math.sqrt(2)
        roof = Face(Wire.make_polygon([(-q, q, 0), (0, k, 0), (q, q, 0), (0, 0, 0)], close=True))
        roof = Solid.extrude(roof, (0, 0, -(length + 2 * OVERSHOOT))).moved(Location((0, 0, OVERSHOOT)))
        t = _cyl(r, -length - OVERSHOOT, OVERSHOOT).fuse(roof).clean()
        t = t.solids()[0] if hasattr(t, "solids") and len(t.solids()) == 1 else t
    if log is not None:
        log.add("bore", pos, direction, label=label or f"Ø{d_nominal} rod/tube", d=round(d, 3), length=length,
                teardrop=teardrop_up is not None)
    return pl.location * t


def insert_wall_ok(part, pos, direction=(0, 0, -1), depth: float = INSERT_DEPTH, wall: float = INSERT_WALL,
                   n: int = 12) -> bool:
    """인서트 구멍 둘레 벽 ≥ wall 인지: 반지름 2.1+wall 원 위 점들이 재료 안인지 검사."""
    pl = _plane(pos, direction)
    R = INSERT_D / 2 + wall - 0.05
    solid = part if isinstance(part, Solid) else part.solids()[0] if len(part.solids()) == 1 else part
    for zz in (-INSERT_CHAMFER - 0.3, -depth / 2, -depth + 0.3):
        for i in range(n):
            a = 2 * math.pi * i / n
            p = pl.from_local_coords(Vector(R * math.cos(a), R * math.sin(a), zz))
            if not solid.is_inside(p):
                return False
    return True


# ------------------------------------------------------------------ 참조 솔리드 (구입품)
def ref_tube(p0, p1, od: float, id_: float | None = None) -> Solid:
    """카본 튜브(id_ 있음)/봉(id_ None) 참조 솔리드 p0→p1. STL 로 내보내지 않음 (export_ref)."""
    p0, p1 = Vector(p0), Vector(p1)
    L = (p1 - p0).length
    pl = Plane(origin=p0, z_dir=(p1 - p0).normalized())
    s = Solid.make_cylinder(od / 2, L)
    if id_:
        s = s.cut(Solid.make_cylinder(id_ / 2, L))
    return pl.location * s


# ------------------------------------------------------------------ 에어포일
def read_dat(path) -> list[tuple[float, float]]:
    pts = []
    for line in Path(path).read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.split()
        if len(s) >= 2:
            try:
                pts.append((float(s[0]), float(s[1])))
            except ValueError:
                pass
    return pts


def load_foil(name_or_path) -> list[tuple[float, float]]:
    """'sd7062', 'naca0009', 'NACA 0010' 또는 .dat 경로. NACA 00xx 는 없으면 생성."""
    p = Path(name_or_path)
    if p.suffix.lower() == ".dat" and p.exists():
        return read_dat(p)
    key = str(name_or_path).lower().replace(" ", "")
    p = FOIL_DIR / f"{key}.dat"
    if not p.exists() and key.startswith("naca00"):
        sys.path.insert(0, str(CAD_DIR))
        from geom import write_naca4sym
        write_naca4sym(int(key[-2:]) / 100, p)
    return read_dat(p)


def _foil_camber(pts, xc):
    i0 = min(range(len(pts)), key=lambda i: pts[i][0])
    up = list(reversed(pts[: i0 + 1]))
    lo = pts[i0:]

    def ip(a, x):
        for i in range(1, len(a)):
            if x <= a[i][0]:
                t = (x - a[i - 1][0]) / ((a[i][0] - a[i - 1][0]) or 1e-9)
                return a[i - 1][1] + t * (a[i][1] - a[i - 1][1])
        return a[-1][1]
    return (ip(up, xc) + ip(lo, xc)) / 2


def airfoil_points(foil, chord: float, twist_deg: float = 0.0, pos=(0, 0, 0), pivot: float = 0.25,
                   pivot_on_camber: bool = True, te_thick: float = 0.0, plane: str = "XZ",
                   flip: bool = False) -> list[Vector]:
    """정규화 에어포일 → 전역 3D 점.
    pivot (x/c) 점(캠버선 위, 또는 시위선 위)이 pos 에 오도록 놓고, twist_deg(+ = 기수 들림) 만큼 회전.
    plane='XZ': 단면이 y=pos.y 평면 (주익·수평꼬리), 'XY': z=pos.z 평면 (수직꼬리, 두께 방향 = y).
    te_thick > 0 이면 뒷전을 그 두께로 열어 줌 (윗면 +, 아랫면 −, x/c 비례). flip: 두께축 반전.
    airframe_design.html sec(y) 와 같은 결과: airfoil_points('sd7062', c, inc, (xTube,y,zTube), fs, True)"""
    pts = load_foil(foil) if isinstance(foil, (str, Path)) else list(foil)
    i0 = min(range(len(pts)), key=lambda i: pts[i][0])
    zc = _foil_camber(pts, pivot) if pivot_on_camber else 0.0
    a = math.radians(twist_deg)
    ca, sa = math.cos(a), math.sin(a)
    P = Vector(pos)
    out = []
    for i, (px, pz) in enumerate(pts):
        if te_thick > 0:
            pz += (0.5 if i <= i0 else -0.5) * te_thick / chord * px
        X, Z = (px - pivot) * chord, (pz - zc) * chord
        u, v = X * ca + Z * sa, -X * sa + Z * ca
        if flip:
            v = -v
        out.append(P + (Vector(u, 0, v) if plane == "XZ" else Vector(u, v, 0)))
    return out


def section_wire(pts) -> Wire:
    """단면 점 목록 (Selig 순서, 전역 3D) → 닫힌 Wire = 윗면 스플라인(TE→LE) + 아랫면 스플라인(LE→TE)
    (+ 뒷전이 열려 있으면 TE 직선). 모든 단면이 같은 모서리 구성이라 ruled 로프트가 안정적."""
    pts = [Vector(p) for p in pts]
    # LE = TE 에서 가장 먼 점 (회전·평면 무관)
    te = (pts[0] + pts[-1]) * 0.5
    i0 = max(range(len(pts)), key=lambda i: (pts[i] - te).length)
    up, lo = pts[: i0 + 1], pts[i0:]
    closed = (pts[0] - pts[-1]).length < 0.05          # 0.05 mm 미만 틈은 닫힌 TE 로 봄
    if closed:
        lo = lo[:-1] + [pts[0]]
    edges = [Edge.make_spline(up), Edge.make_spline(lo)]
    if not closed:
        edges.append(Edge.make_line(pts[-1], pts[0]))
    return Wire(edges)


def airfoil_section(foil, chord: float, twist_deg: float = 0.0, pos=(0, 0, 0), pivot: float = 0.25,
                    pivot_on_camber: bool = True, te_thick: float = 0.0, plane: str = "XZ", flip: bool = False) -> Face:
    """에어포일 단면 Face (airfoil_points 참고)."""
    return Face(section_wire(airfoil_points(foil, chord, twist_deg, pos, pivot, pivot_on_camber, te_thick, plane, flip)))


def loft_sections(sections, ruled: bool = True) -> Solid:
    """Face/Wire 단면들 → 솔리드 (ruled=True: 단면 사이 직선, 테이퍼·선형 비틀림 날개에 정확)"""
    ws = [s.outer_wire() if isinstance(s, Face) else s for s in sections]
    return Solid.make_loft(ws, ruled=ruled)


def wing_station(g, y: float, te_thick: float = 0.0) -> Face:
    """geom.Geom 주익 단면 (JS sec(y) 와 동일): SD7062, 스파 튜브 중심 축 비틀림, 상반각 z."""
    W = g.wing
    c = g.chord(y)
    return airfoil_section("sd7062", c, g.inc(y), (W.xTube, y, g.z_tube(y)), (W.xTube - W.xLE) / c, True, te_thick)


def wing_segment(g, y0: float, y1: float, te_thick: float = 0.0, stations=None) -> Solid:
    """주익 y0→y1 로프트. 꺾임(yb)이 사이에 있으면 자동으로 단면 추가."""
    ys = sorted({y0, y1, *(stations or [])})
    for k in (g.wing.yb, -g.wing.yb):
        if min(y0, y1) < k < max(y0, y1):
            ys.append(k)
    ys = sorted(set(ys))
    return loft_sections([wing_station(g, y, te_thick) for y in ys], ruled=True)


# ------------------------------------------------------------------ 베드 맞춤
_ORIENT = {
    "Z": Rot(0, 0, 0),          # 모델 그대로 (z 위)
    "X": Rot(0, -90, 0),        # 모델 x 축이 위로
    "Y": Rot(90, 0, 0),         # 모델 y 축이 위로
}


def _dims(shape):
    bb = shape.bounding_box()
    return [bb.size.X, bb.size.Y, bb.size.Z]


def orient(shape, orientation="Z", rz: float = 0.0):
    """출력 방향: 'Z'|'X'|'Y' (위로 갈 모델 축) 또는 Location/Rot, + 베드 평면 회전 rz(도)"""
    if isinstance(orientation, str):
        loc = _ORIENT[orientation.upper()]
    else:
        loc = orientation
    return Rot(0, 0, rz) * (loc * shape)


def fits_bed(part, bed=BED, margin: float = MARGIN, rz_step: float = 5.0) -> dict:
    """3 방향(Z/X/Y 위) × 베드 평면 회전(rz) 로 250 큐브(여유 5) 안에 들어가는지.
    반환 {'ok', 'orientation', 'rz', 'dims', 'limit', 'tried': {o: dims}}"""
    B = [bed] * 3 if isinstance(bed, (int, float)) else list(bed)
    lim = [b - 2 * margin for b in B]
    tried, best = {}, None
    for o in _ORIENT:
        s0 = orient(part, o)
        rz = 0.0
        while rz < 90 - 1e-9:
            d = _dims(Rot(0, 0, rz) * s0) if rz else _dims(s0)
            if rz == 0:
                tried[o] = [round(v, 2) for v in d]
            slack = min(l - v for l, v in zip(lim, d))
            if best is None or slack > best[0]:
                best = (slack, o, rz, d)
            if slack >= 0 and rz == 0:
                break
            if d[2] > lim[2]:
                break                          # 높이 초과는 rz 로 못 고침
            rz += rz_step
        if best[0] >= 0 and best[2] == 0:
            break
    slack, o, rz, d = best
    return {"ok": slack >= 0, "orientation": o, "rz": rz, "dims": [round(v, 2) for v in d],
            "limit": lim, "slack": round(slack, 2), "tried": tried}


# ------------------------------------------------------------------ 분할
def _axis_vec(axis):
    return {"X": Vector(1, 0, 0), "Y": Vector(0, 1, 0), "Z": Vector(0, 0, 1)}[axis.upper()]


def _rod_sites(part, axis: str, c: float, r_hole: float, half_len: float, n: int, grid: int = 14):
    """분할면 c 에서 정렬봉 자리 자동 탐색: 봉 구멍 + 벽 1.6 이 양쪽 half_len 까지 재료 안인 점."""
    A = axis.upper()
    ia = "XYZ".index(A)
    ib, ic = [i for i in range(3) if i != ia]
    bb = part.bounding_box()
    lo, hi = tuple(bb.min), tuple(bb.max)
    R = r_hole + INSERT_WALL
    solid = part.solids()[0] if len(part.solids()) == 1 else part
    good = []
    for i in range(grid + 1):
        for j in range(grid + 1):
            u = lo[ib] + (hi[ib] - lo[ib]) * (i + 0.5) / (grid + 1)
            v = lo[ic] + (hi[ic] - lo[ic]) * (j + 0.5) / (grid + 1)
            ok = True
            for t in (-half_len, -0.3, 0.3, half_len):
                p = [0.0, 0.0, 0.0]
                p[ia], p[ib], p[ic] = c + t, u, v
                if not solid.is_inside(Vector(*p)):
                    ok = False
                    break
                for k in range(8):
                    a = 2 * math.pi * k / 8
                    q = list(p)
                    q[ib] += R * math.cos(a)
                    q[ic] += R * math.sin(a)
                    if not solid.is_inside(Vector(*q)):
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                good.append((u, v))
    if not good:
        return []
    # 가장 멀리 떨어진 n 개 (첫 점 = 무게중심에서 가장 먼 점)
    cu = sum(p[0] for p in good) / len(good)
    cv = sum(p[1] for p in good) / len(good)
    pick = [max(good, key=lambda p: (p[0] - cu) ** 2 + (p[1] - cv) ** 2)]
    while len(pick) < min(n, len(good)):
        pick.append(max(good, key=lambda p: min((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 for q in pick)))
    return pick


def split_to_bed(part, bed=BED, margin: float = MARGIN, axis: str | None = None, cuts=None, avoid=(),
                 rod_d: float = 3.0, rod_len: float = 20.0, n_rods: int = 2, rods=None, min_seg: float = 20.0):
    """긴 파트를 축 방향으로 잘라 각 조각이 베드(여유 포함)에 들어가게 + 정렬봉 구멍.
      axis  : 'X'|'Y'|'Z' (None = 가장 긴 축)
      cuts  : 자를 좌표 목록 (None = 같은 간격 자동)
      avoid : [(a,b),...] 하드포인트 구간 — 자동 분할면을 이 구간 밖(+5 mm)으로 밀어냄
      rods  : {cut: [(u,v),...]} 또는 [(u,v),...] 직접 지정 (u,v = 축이 아닌 두 좌표, XYZ 순서)
              None 이면 재료가 충분한 자리를 자동 탐색 (속이 빈 외피는 못 찾을 수 있음 → info.warn)
      정렬봉: Ø rod_d 카본/강 핀, 구멍 Ø rod_d+0.2, 각 쪽 깊이 rod_len/2+1.
    반환 (segments: list[Solid], info: dict)"""
    bb = part.bounding_box()
    lim = (bed if isinstance(bed, (int, float)) else min(bed)) - 2 * margin
    if axis is None:
        axis = "XYZ"[max(range(3), key=lambda i: [bb.size.X, bb.size.Y, bb.size.Z][i])]
    A = axis.upper()
    ia = "XYZ".index(A)
    a0, a1 = tuple(bb.min)[ia], tuple(bb.max)[ia]
    warn = []
    if cuts is None:
        n = max(1, math.ceil((a1 - a0) / lim - 1e-9))
        cuts = [a0 + (a1 - a0) * k / n for k in range(1, n)]
        moved = []
        for c in cuts:
            for (lo, hi) in avoid:
                if lo - 5 < c < hi + 5:
                    c = lo - 5 if (c - (lo - 5)) < ((hi + 5) - c) else hi + 5
            moved.append(c)
        cuts = moved
    cuts = sorted(cuts)
    edges = [a0] + cuts + [a1]
    for k in range(len(edges) - 1):
        L = edges[k + 1] - edges[k]
        if L > lim + 1e-6:
            warn.append(f"조각 {k}: {A} 길이 {L:.1f} > {lim} (분할면 이동/추가 필요)")
        if L < min_seg:
            warn.append(f"조각 {k}: 너무 짧음 {L:.1f}")
    # 정렬봉 구멍
    rodinfo = []
    tool = None
    half = rod_len / 2 + 1.0
    rh = (rod_d + BORE_CLR) / 2
    av = _axis_vec(A)
    for c in cuts:
        if isinstance(rods, dict):
            sites = rods.get(c, [])
        elif rods is not None:
            sites = rods
        else:
            sites = _rod_sites(part, A, c, rh, half, n_rods)
        if not sites and n_rods:
            warn.append(f"{A}={c:.1f}: 정렬봉 자리 없음 → 보스/턱(tongue) 추가 필요")
        ib, ic = [i for i in range(3) if i != ia]
        for (u, v) in sites:
            p = [0.0, 0.0, 0.0]
            p[ia], p[ib], p[ic] = c - half, u, v
            cyl = Plane(origin=Vector(*p), z_dir=av).location * Solid.make_cylinder(rh, 2 * half)
            tool = cyl if tool is None else tool.fuse(cyl)
            rodinfo.append({"cut": round(c, 2), "pos": [round(x, 2) for x in p[:]], "d_hole": rod_d + BORE_CLR,
                            "rod": f"Ø{rod_d} × {rod_len}", "depth_each": half})
    work = part.cut(tool) if tool is not None else part
    segs = []
    big = 1e4
    for k in range(len(edges) - 1):
        lo, hi = edges[k], edges[k + 1]
        size = [2 * big] * 3
        size[ia] = hi - lo
        ctr = [0.0, 0.0, 0.0]
        ctr[ia] = (lo + hi) / 2
        slab = Pos(*ctr) * Box(*size)
        s = work.intersect(slab)
        sol = s.solids()
        segs.append(sol[0] if len(sol) == 1 else Compound(sol) if sol else s)
    fit = [fits_bed(s, bed, margin) for s in segs]
    for k, f in enumerate(fit):
        if not f["ok"]:
            warn.append(f"조각 {k}: 베드 초과 dims={f['dims']}")
    return segs, {"axis": A, "cuts": [round(c, 2) for c in cuts], "rods": rodinfo, "fits": fit, "warn": warn}


# ------------------------------------------------------------------ 겹침 (메시, manifold3d)
def to_manifold(shape, tol: float = 0.01):
    """OCC 형상 → manifold3d.Manifold (STL 경유, 꼭짓점 병합). 닫힌 메시가 아니면 None.
    OCC 불리언보다 수십 배 빨라서 겹침 거르기에 씀 (pip install manifold3d)."""
    import os as _os
    import struct
    import tempfile
    import numpy as np
    import manifold3d as m3
    fd, fn = tempfile.mkstemp(suffix=".stl"); _os.close(fd)
    try:
        _b3d_export_stl(shape, fn, tolerance=tol, angular_tolerance=0.1, ascii_format=False)   # 겹침 거르기용: 상대 처짐 (빠름)
        data = open(fn, "rb").read()
    finally:
        _os.remove(fn)
    n = struct.unpack_from("<I", data, 80)[0]
    arr = np.frombuffer(data, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", 9), ("a", "<u2")]), count=n, offset=84)
    v = arr["v"].reshape(-1, 3).astype(np.float64)
    uq, inv = np.unique(np.round(v * 1e4).astype(np.int64), axis=0, return_inverse=True)
    tri = inv.reshape(-1, 3).astype(np.uint32)
    tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
    M = m3.Manifold(m3.Mesh(vert_properties=(uq / 1e4).astype(np.float32), tri_verts=tri))
    if M.status() != m3.Error.NoError or M.is_empty():
        return None
    return M


def mesh_overlap(a, b, tol: float = 0.01):
    """두 형상의 교차 (부피 mm³, 평균 두께 mm = 2V/겉넓이). 두께가 0.05 미만이면 맞닿은 면의 메시 오차로 봄.
    메시 실패면 (None, None)."""
    ma = a if not hasattr(a, "wrapped") else to_manifold(a, tol)
    mb = b if not hasattr(b, "wrapped") else to_manifold(b, tol)
    if ma is None or mb is None:
        return None, None
    I = ma ^ mb
    v = I.volume()
    ar = I.surface_area()
    return v, (2 * v / ar if ar > 0 else 0.0)


# ------------------------------------------------------------------ 내보내기
def _load_manifest() -> dict:
    if MANIFEST.exists():
        try:
            return json.loads(MANIFEST.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"_about": "출력 파트 목록 (cadlib.export_part). STL = 출력 방향, 베드 원점; STEP = 기체 좌표(조립 확인용).",
            "parts": {}}


def _save_manifest(m: dict):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")


def _bbox(shape):
    bb = shape.bounding_box()
    return {"min": [round(v, 2) for v in bb.min], "max": [round(v, 2) for v in bb.max],
            "size": [round(bb.size.X, 2), round(bb.size.Y, 2), round(bb.size.Z, 2)]}


def export_part(part, name: str, material: str, orientation="auto", rz: float | None = None,
                construction: str = "solid", fill: float | None = None, wall: float = 0.5,
                hw: HwLog | None = None, meta: dict | None = None, bed=BED, margin: float = MARGIN,
                stl_tol: float = 0.01, stl_ang: float = 0.1, profile: dict | str | None = None,
                modifiers: list | None = None, modifier_mm3: float | None = None) -> dict:
    """STL(출력 방향, 베드 위 원점 정렬, mm) → out/stl/<name>.stl
       STEP(기체 좌표 그대로) → out/step/<name>.step
       매니페스트 out/manifest.json 의 parts[name] 갱신.
    orientation: 'auto' (fits_bed 결과) | 'Z'|'X'|'Y' | Location;  rz: 베드 평면 회전(도)
    construction: 'solid'|'shell'|'vase'|'light'|'gyroid' (CONSTRUCTIONS 참고), fill: solid 질량 계수 (기본 0.8),
    wall: vase 벽 두께 (mm).
    rev3.1:
      profile   : 슬라이서 프로필 dict 또는 SLICER_PROFILES 이름 ('wing'|'block'|'block5'|'gear'). gyroid 는 기본 'block'.
                  manifest 'slicer_profile' 에 기록 (모든 방식 — 없으면 방식별 기본 기록).
      modifiers : 채움 100 % 볼륨 솔리드 목록 (기체 좌표). 파트와 같은 출력 변환으로 out/stl/<name>__mod100.stl 내보냄,
                  부피(파트와 겹친 몫)를 무게에 100 % 로 더함. modifier_mm3 를 주면 그 값을 씀 (모델이 이미 꽉 찬 경우 등).
    부피는 mesh_props (절대 처짐 메시 Richardson, rev3.2) — acc_volume (eps 적분) 은 비교값으로 volume_acc_mm3 에 기록."""
    if construction not in CONSTRUCTIONS:
        raise ValueError(f"construction 은 {list(CONSTRUCTIONS)} 중 하나")
    mk = mat_key(material)
    rho = MATERIALS[mk]["rho"]
    STL_DIR.mkdir(parents=True, exist_ok=True)
    STEP_DIR.mkdir(parents=True, exist_ok=True)
    fb = fits_bed(part, bed, margin)
    if orientation == "auto":
        o, r = fb["orientation"], fb["rz"] if rz is None else rz
    else:
        o, r = orientation, (rz or 0.0)
    printed = orient(part, o, r)
    bb = printed.bounding_box()
    shift = Pos(-(bb.min.X + bb.max.X) / 2, -(bb.min.Y + bb.max.Y) / 2, -bb.min.Z)
    printed = shift * printed
    dims = _dims(printed)
    lim = [(bed if isinstance(bed, (int, float)) else bed[i]) - 2 * margin for i in range(3)]
    fits = all(d <= l + 1e-6 for d, l in zip(dims, lim))
    stl = STL_DIR / f"{name}.stl"
    stp = STEP_DIR / f"{name}.step"
    export_stl(printed, str(stl), tolerance=stl_tol, angular_tolerance=stl_ang)
    export_step(part, str(stp))
    # rev3.2 (꼬리 리뷰 D3): 부피 = 절대 처짐 메시 Richardson (mesh_props). BRepGProp 적분 (acc_volume) 은 압출 B-spline 면에서
    # 크게 틀림 (stab_1/3 8.44 대 메시 23.73 cm3). 메시 실패 때만 acc_volume. 두 값 모두 manifest 에 기록.
    vol_acc = acc_volume(part)
    try:
        vol = abs(float(mesh_props(part)[0]))
        vol_method = "mesh_props"
        if not vol > 0:
            raise ValueError("mesh volume <= 0")
    except Exception as e:  # noqa: BLE001
        print(f"[경고] {name}: mesh_props 실패 {e} → acc_volume", file=sys.stderr)
        vol, vol_method = vol_acc, "acc_volume"
    area = float(part.area)
    # modifier (채움 100 %) — 파트와 겹친 부피만, 출력 방향 STL 로
    mod_stl, mod_v = None, float(modifier_mm3 or 0.0)
    if modifiers:
        try:
            mods = [mm for mm in modifiers if mm is not None]
            mc = mods[0] if len(mods) == 1 else Compound(children=mods)
            if modifier_mm3 is None:
                try:
                    mod_v = abs(float(mesh_props(part & mc)[0]))
                except Exception:  # noqa: BLE001
                    mod_v = sum(acc_volume(mm) for mm in mods)
            mp = shift * orient(mc, o, r)
            mod_stl = STL_DIR / f"{name}__mod100.stl"
            export_stl(mp, str(mod_stl), tolerance=stl_tol, angular_tolerance=stl_ang)
        except Exception as e:  # noqa: BLE001
            print(f"[경고] {name}: modifier 내보내기 실패 {e}", file=sys.stderr)
    prof = SLICER_PROFILES.get(profile) if isinstance(profile, str) else profile
    breakdown = None
    if construction == "gyroid":
        prof = dict(prof or SLICER_PROFILES["block"])
        f = float(prof["infill"])
        breakdown = gyroid_mass(vol, print_areas(printed), int(prof["walls"]), f, int(prof.get("top", 5)),
                                int(prof.get("bottom", 3)), rho, mod_v)
        mass = breakdown["g"]
    elif construction == "solid":
        f = 0.8 if fill is None else fill
        mass = vol * rho * f / 1000
    elif construction == "shell":
        f = 1.0 if fill is None else fill
        mass = vol * rho * f / 1000
    elif construction == "light":
        f = 0.15 if fill is None else fill
        mass = light_mass(part, wall, f, rho)
    else:
        f = None
        mass = area * wall * rho / 1000
    if construction == "light" and mod_v > 0:
        # light: modifier 자리는 채움 몫을 빼고 100 % 로 더함. shell·vase·solid 는 모델 부피가 이미 그 자리를 셈 → 더하지 않음
        # rev3.3 동체 리뷰 (공용 export_part 이중 계산): modifier 중 벽(겉넓이 × wall) 과 겹친 몫은 이미 100 % → 채움 자리 부피 이하로 자름
        #   (gyroid_mass 의 min(modifier, vol − shell) 과 같은 규칙, 보수적 상한. 동체는 modifier_mm3 로 자른 값을 따로 넘김)
        if modifier_mm3 is None:
            mod_v = max(0.0, min(mod_v, vol - min(vol, area * wall)))
        mass += mod_v * (1.0 - (f or 0.0)) * rho / 1000
    if prof is None:
        prof = {"solid": {"walls": 3, "infill": f, "pattern": "gyroid", "note": "질량 계수 fill"},
                "shell": {"walls": 2, "infill": 0.0, "pattern": "-", "note": "모델이 실제 셸 — 채움 0 %, 얇은 벽 감지"},
                "vase": {"walls": 1, "infill": 0.0, "top": 0, "bottom": 0, "pattern": "-", "note": "단일벽"},
                "light": {"walls": round(wall / SLICER_CAL["t_wall"]), "infill": f, "pattern": "gyroid", "note": "rev3 light"}}.get(construction)
    entry = {
        "name": name, "material": mk, "material_name": MATERIALS[mk]["n"], "rho": rho,
        "construction": construction, "construction_note": CONSTRUCTIONS[construction],
        "fill": f, "wall": wall if construction in ("vase", "light") else None, "module": module_of(name),
        "slicer_profile": prof, "mass_breakdown": breakdown, "modifier_mm3": round(mod_v, 1),
        "modifier_stl": str(mod_stl.relative_to(OUT_DIR)).replace("\\", "/") if mod_stl else None,
        "orientation": o if isinstance(o, str) else str(o), "rz": r,
        "bbox_datum": _bbox(part), "bbox_print": [round(d, 2) for d in dims], "bed_limit": lim, "fits_bed": fits,
        "volume_mm3": round(vol, 1), "volume_method": vol_method, "volume_acc_mm3": round(vol_acc, 1), "area_mm2": round(area, 1), "est_mass_g": round(mass, 1),
        "hardware": hw.counts() if hw else {}, "hardware_detail": hw.items if hw else [],
        "stl": str(stl.relative_to(OUT_DIR)).replace("\\", "/"), "step": str(stp.relative_to(OUT_DIR)).replace("\\", "/"),
        "time": datetime.datetime.now().isoformat(timespec="seconds"), "meta": meta or {},
    }
    m = _load_manifest()
    m["parts"][name] = entry
    _save_manifest(m)
    if not fits:
        print(f"[경고] {name}: 출력 크기 {[round(d,1) for d in dims]} > {lim}", file=sys.stderr)
    return entry


def export_ref(shape, name: str, what: str = "", meta: dict | None = None) -> dict:
    """구입품(카본 튜브·봉·붐 등) 참조 솔리드 → out/step/ref/<name>.step 만 (STL 없음)"""
    REF_DIR.mkdir(parents=True, exist_ok=True)
    p = REF_DIR / f"{name}.step"
    export_step(shape, str(p))
    m = _load_manifest()
    m.setdefault("refs", {})[name] = {"name": name, "what": what, "ref": True, "bbox_datum": _bbox(shape),
                                      "step": str(p.relative_to(OUT_DIR)).replace("\\", "/"), "meta": meta or {}}
    _save_manifest(m)
    return m["refs"][name]


def remove_from_manifest(name: str):
    m = _load_manifest()
    m["parts"].pop(name, None)
    m.get("refs", {}).pop(name, None)
    _save_manifest(m)


# ------------------------------------------------------------------ 자체 시험
def _selftest():
    ok = True

    def chk(cond, msg):
        nonlocal ok
        print(("  OK   " if cond else "  FAIL ") + msg)
        ok &= bool(cond)

    print("cadlib 자체 시험")
    hw = HwLog()
    blk = Box(60, 40, 20)                          # 중심 원점, z -10..10
    blk = blk - insert_hole((-15, 0, 10), (0, 0, -1), log=hw)
    blk = blk - clearance_hole((15, 0, 10), (0, 0, -1), length=20, log=hw)
    blk = blk - insert_hole((30, 10, 0), (-1, 0, 0), log=hw)            # 옆면 인서트
    blk = blk - bore((-30, -12, 0), (1, 0, 0), 60, 4.0, teardrop_up=(0, 0, 1), log=hw, label="Ø4 carbon rod")
    blk = blk.solids()[0]
    V0 = 60 * 40 * 20
    r = INSERT_D / 2
    v_ins = math.pi * r * r * INSERT_DEPTH + math.pi / 3 * INSERT_CHAMFER * (r * r + r * (r + 1) + (r + 1) ** 2) - math.pi * r * r * INSERT_CHAMFER
    v_clr = math.pi * (SCREW_D / 2) ** 2 * (20 - CBORE_DEPTH) + math.pi * (CBORE_D / 2) ** 2 * CBORE_DEPTH
    rb = 4.2 / 2
    v_td = 60 * (math.pi * rb * rb + rb * rb - math.pi * rb * rb / 4)    # 원 + 45° 지붕 (사각 모서리 - 사분원)
    exp = V0 - 2 * v_ins - v_clr - v_td
    chk(abs(blk.volume - exp) < 1.0, f"부피 {blk.volume:.1f} ≈ 기대 {exp:.1f}")
    chk(not blk.is_inside((-15, 0, 10 - 3.0)) and not blk.is_inside((-15 + 2.05, 0, 10 - 3.0)) and blk.is_inside((-15 + 2.2, 0, 10 - 3.0)),
        "인서트 구멍 지름 4.2")
    chk(not blk.is_inside((-15 + 2.8, 0, 10 - 0.1)) and blk.is_inside((-15 + 3.15, 0, 10 - 0.1))
        and not blk.is_inside((-15 + 2.12, 0, 10 - 0.9)) and blk.is_inside((-15 + 2.3, 0, 10 - 0.9)), "입구 챔퍼 1×45° (입구 Ø6.2)")
    chk(blk.is_inside((-15, 0, 10 - INSERT_DEPTH - 0.1)) and not blk.is_inside((-15, 0, 10 - INSERT_DEPTH + 0.1)), "인서트 깊이 6.7")
    chk(not blk.is_inside((15 + 2.9, 0, 10 - 3.0)) and blk.is_inside((15 + 3.1, 0, 10 - 3.0)) and blk.is_inside((15 + 3.1, 0, 10 - 3.4))
        and not blk.is_inside((15 + 1.7, 0, 0)) and blk.is_inside((15 + 1.8, 0, 0)), "카운터보어 Ø6.0×3.2 + 통과 Ø3.5")
    chk(insert_wall_ok(blk, (-15, 0, 10), (0, 0, -1)), "인서트 둘레 벽 ≥ 1.6")
    chk(not insert_wall_ok(blk, (-15, 0, 10 + 0), (0, 0, -1), wall=20), "벽 검사 음성 시험")
    chk(not blk.is_inside((0, -12, 2.1 * 1.38)) and blk.is_inside((0, -12, 2.1 * 1.45)), "티어드롭 지붕 (Ø4.2 봉 구멍)")
    e = export_part(blk, "_selftest_block", "PETG", construction="solid", hw=hw,
                    meta={"note": "cadlib 자체 시험 블록 — 인서트 2, M3 볼트 1, Ø4 봉 구멍"})
    chk(Path(OUT_DIR / e["stl"]).exists() and Path(OUT_DIR / e["step"]).exists(), f"STL/STEP 저장 {e['stl']}")
    chk(e["hardware"].get("insert M3 insert") == 2 and e["hardware"].get("screw M3 screw") == 1, f"하드웨어 기록 {e['hardware']}")

    # rev3.1 gyroid 무게 모델 ↔ 슬라이서 (tools/slice_calibrate.py 의 node_clamp: 벽 3 · 5 % = 35.21 g, 벽 5 · 5 % = 46.30 g)
    clamp = Box(60, 52, 46).cut(bore((-31, 0, -6), (1, 0, 0), 62, 25.0), bore((-12, -27, 12), (0, 1, 0), 54, 18.0)).solids()[0]
    ar = print_areas(clamp)
    for walls, sl in ((3, 35.21), (5, 46.30)):
        gm = gyroid_mass(acc_volume(clamp), ar, walls, 0.05)["g"]
        chk(abs(gm - sl) / sl < 0.06, f"gyroid 클램프 벽 {walls} · 5 %: 모델 {gm:.1f} g vs 슬라이서 {sl} g (±6 %)")
    e2 = export_part(clamp, "_selftest_gyroid", "PLA", orientation="Z", construction="gyroid", profile="block",
                     modifiers=[Pos(0, 0, 23 - 4) * Cylinder(MOD_D / 2, 8)], meta={"note": "cadlib 자체 시험 gyroid"})
    chk(e2["slicer_profile"]["infill"] == 0.05 and e2["modifier_mm3"] > 0 and e2["modifier_stl"]
        and Path(OUT_DIR / e2["modifier_stl"]).exists(), f"gyroid export: {e2['est_mass_g']} g, modifier {e2['modifier_mm3']} mm³ → {e2['modifier_stl']}")
    remove_from_manifest("_selftest_gyroid")
    for pth in (OUT_DIR / e2["stl"], OUT_DIR / e2["step"], OUT_DIR / e2["modifier_stl"]):
        try:
            Path(pth).unlink()
        except Exception:  # noqa: BLE001
            pass

    # 에어포일 / 로프트
    sys.path.insert(0, str(CAD_DIR))
    import geom
    g = geom.load()
    js = next(s for s in g.samples["wingSecs"] if abs(s["y"] - g.wing.yb) < 1e-6)
    W = g.wing
    pts = airfoil_points("sd7062", g.chord(W.yb), g.inc(W.yb), (W.xTube, W.yb, g.z_tube(W.yb)), (W.xTube - W.xLE) / g.chord(W.yb))
    err = max(math.hypot(p.X - q[0], p.Z - q[1]) for p, q in zip(pts, js["pts"]))
    chk(err < 0.05, f"airfoil_points == JS sec(yb) (최대 오차 {err:.4f} mm)")
    seg = wing_segment(g, 500, 700)
    chk(seg.is_valid and seg.volume > 0, f"주익 로프트 y500–700 부피 {seg.volume/1e3:.1f} cm³")
    fin = airfoil_section("naca0009", 150, 0, (0, 0, 0), 0.0, False, te_thick=0.6, plane="XY")
    chk(fin.area > 0, f"NACA 0009 c150 TE 0.6 단면 넓이 {fin.area:.0f} mm²")

    # 분할 + 정렬봉
    bar = Pos(300, 0, 0) * Box(600, 30, 20)
    segs, info = split_to_bed(bar, avoid=[(190, 215)])
    chk(len(segs) == 3 and not info["warn"], f"600 막대 → {len(segs)} 조각, 분할 {info['cuts']}, 봉 {len(info['rods'])}개")
    chk(all(fits_bed(s)["ok"] for s in segs), "모든 조각 베드 안")
    chk(abs(sum(s.volume for s in segs) - (bar.volume - len(info['rods']) * math.pi * (3.2 / 2) ** 2 * 22)) < 2, "조각 부피 합 = 원래 − 봉 구멍")
    d = fits_bed(Box(300, 20, 20))
    chk(d["ok"] and d["rz"] > 0, f"300 막대 대각선 배치 rz={d['rz']}° dims={d['dims']}")
    t = ref_tube((0, 0, 0), (0, 100, 0), 10, 8)
    export_ref(t, "_selftest_tube", "Ø10×8 카본 튜브 100")
    chk(abs(t.volume - math.pi / 4 * (100 - 64) * 100) < 1, "참조 튜브 부피")
    remove_from_manifest("_selftest_tube")
    try:   # 시험 참조 STEP 이 out/step/ref 에 남아 조립·lite STEP 에 섞이던 문제 (2026-10-08 사용자 발견: 기수 옆 Ø10 막대)
        (OUT_DIR / "step" / "ref" / "_selftest_tube.step").unlink()
    except Exception:
        pass
    print("결과:", "통과" if ok else "실패")
    return ok


if __name__ == "__main__":
    sys.exit(0 if _selftest() else 1)
