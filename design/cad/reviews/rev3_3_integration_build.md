# rev3.3 통합 빌드 (2026-10-08, 통합 담당 + 빌드 + CAD 점검 도구)

입력: 날개 `0d7c1b0`, 노드 `304ec92`, 동체 `c9a1cb5`, 꼬리 `c8b204e` (각 모듈 리뷰 수정 뒤), geom_2050 (b 2050 · 9.1 / 7.5 kg).
빌드 로그: 세션 scratchpad `full33/build.log` (2720 s). 이 문서의 무게는 모두 모델 추정이다 (실측 아님).

## 1. 빌드 전에 고친 공용 파일 (통합 담당 몫)
| 항목 | 파일 | 내용 |
|---|---|---|
| 꼬리 대안 관문 켬 | `cadlib.MASS_GATE_FALLBACK_ACTIVE = ("tail",)` | 꼬리 자이로이드 3 % 시도 뒤 353.6 g > 240 (reviews/rev3_3_tail_build.md) → DECISIONS 2026-10-08 의 대안 320. 전체 관문 2500 은 그대로 |
| 무게 장부 하나로 (꼬리 리뷰 D4) | `cadlib.entry_mass_g`, `budget_report`, `build_all._pm` (print_list), `tools/mass_cg.part_mass` | 단일벽 조종면 modifier 몫 `meta.modifier_extra_g` (15.3 g) 를 모두 더함 → budget_report 꼬리 353.6 = tail_check 관문 값 |
| export_part 이중 계산 (동체 리뷰 남은 일 2) | `cadlib.export_part` (light) | modifier 부피를 채움 자리 부피 (부피 − 겉넓이 × 벽) 이하로 자름 — `modifier_mm3` 를 직접 넘기는 동체는 값 그대로 |
| 피토 덮개 나사 (날개 리뷰 D1·D2) | `iface_pitot.COVER_SCREW_IN` 5.0 → 6.2, `BAY_MOUTH_CHAMFER` 0.4 | 날개가 이미 6.2 로 빌드. iface 점검 모두 통과 |
| 보기용 STEP | `tools/step_lite.py` | (1) 자릿수 자르기 치환 문자열이 제어문자(0x01)로 깨져 숫자를 지우던 버그 — 옛 lite (2026-10-06, 116 MB) 는 깨진 파일로 봄. 자르기도 곡선 매개변수를 망가뜨려 기본 끔. (2) B-스플라인 제어점 줄이기 (편차 0.3 mm, STEP 다시 읽어 유효 · 겉넓이 ±1 %) 를 먼저 — 면은 BREP 그대로. (3) 삼각형 이음은 2 만 개 넘으면 매우 느려 상한, 삼각형 STEP 이 원본보다 크면 원본 |

## 2. 결과
- 모듈 종료 코드: 날개 0 · 노드 0 · 동체 0 · 소품 0 · **꼬리 1** (형상 점검 통과, 무게 353.6 g > 대안 관문 320 → OVER).
- 조립: 간섭 0, 베드 위반 0, 구멍 163개 문제 0, 가장 빠듯한 파트 tail_stab_2 (여유 1.4 mm).
- 출력물 (b 2050): 날개 1371.4 (관문 1375, GATE) · 동체 512.0 (500, OVER) · 꼬리 353.6 (대안 320, OVER) · 노드 182.8 (185, GATE) · 소품 181.0 (200, OK) → **합 2600.8 g > 관문 2500 (+100.8 g)**.
- 전체 무게 (mass_cg): 8634 g (설계 닫힘 9100), 배터리 x 240.7 에서 CG x 494.0 (창 490.8~523.7, 앞 여유 3.2 · 뒤 17.7).
- 리프트 T/W (추정, computeDesign 추력): 닫힘 9.1 kg 기준 1.75 / 1.58 (배터리 끝 < 1.6), CAD 합 8.63 kg 기준 약 1.84 / 1.67.
- 점검: screw_audit --strict 나사 125, 위반 0, 경고 14 (기어 볼트 동체 쪽 짝 인서트 8 등, 전과 같음) · driver_path_check --strict ok 125, 막힘 0 · mass_cg 다시 실행.
- verify.py: **RESULT: FAIL** — PASS 38 · FAIL 1 (`cad/mass_cg` 새로: 출력물 2601 > 2500) · WARN 12 · STALE 3 (AVL). 기준선은 저장하지 않음 (새 FAIL).
- 태그 `cad-rev3.3`: 붙이지 않음 — 출력물 ≤ 2.5 kg 과 T/W 배터리 끝 ≥ 1.6 (닫힘 무게 기준) 을 못 맞춤.

## 2-1. 보기용 STEP
- 전체: `design/cad/out/quadplane_assembly.step` 545 MB (꼬리 핀 STEP 이 200 MB/개).
- 가벼운: `design/cad/out/quadplane_assembly_lite.step` **92.2 MB**, 101 솔리드, 다시 읽기 정상 (bbox x −80~1410, y ±1025, z −151~269). 줄인 파트: tail_fin_R/L (200 → 약 5 MB, 겉넓이 +0.2 %), fus_nose_1, fus_tail (−0.55 %), fus_hatch, gear_arch_rear_C. 원본 유지: fus_nose_2, fus_centre (줄이면 무효). 보고 `out/assembly_lite_report.json`.
- 그림: `out/img/assembly_{iso,side,top,front}.png` (빌드가 새로 그림).
- git: `out/step/tail_fin_R/L.step` (각 200 MB, rev3.2 부터 추적 중) 은 100 MB 규칙 위반이라 이번 커밋에서 뺐다 — `.gitignore` 에 넣고 추적 해제할지 사용자 결정.

## 3. 사용자 결정 필요
1. 출력물 2601 g > 2500: 꼬리 (+34 대 대안 320, +114 대 240) · 동체 (+12) 가 넘음. 선택지 (추정): 꼬리 핀 셸 경량화, 동체 방화벽 러그 100 % 영역 축소 (−3 g), 관문 조정.
2. 꼬리 관문: 대안 320 을 켰으나 353.6 g. 관문을 약 355 로 올릴지, 꼬리를 더 줄일지.
3. 노드 D4 (첫 층 옆벽 1.4 mm WARN), D2 (보스 r 4.5 결정 기록) — 노드 리뷰 그대로.

## 4. 남은 일 (담당)
- 리뷰 담당: 날개 재검토, 꼬리 봉 웹 modifier G-code 확인, 이 통합 빌드 판정.
- 공력 담당: AVL 3개 STALE (9.1 kg).
- 통합: 조립 구멍 실측이 클램프 인서트 4개 중 3개만 보는 문제 (노드 D7), manifest 외형 크기 과대 (동체 D6), 착륙장치 볼트 짝 인서트.

## 5. rev3.3b 날개 3 % 다시 빌드 (2026-10-08 저녁, 통합 담당 + 빌드 + CAD 점검 도구)
입력: 날개 `92ff49e` (자이로이드 3 %, O1 스파 웨브 100 mm, C 주머니 바닥판), 공용 `3af6ffa` (geom_2050 8.9 / 7.3 kg, 날개 관문 1155/1170).
- `build_all.py --only wing` 625 s, 종료 0: 날개 모듈 "모두 통과", 간섭 0, 베드 72/72 (가장 빠듯 tail_stab_2 1.4 mm), 구멍 163 문제 0.
- 출력물 (모델 추정): 날개 **1168.8** (관문 1170, 여유 1.2) · 동체 512.0 · 꼬리 353.6 · 노드 182.8 · 소품 181.0 = **2398.2 g ≤ 관문 2500** (목표 2300 은 +98).
- 날개 슬라이스 (Bambu Studio 2.5, modifier 포함, 오른쪽 10파트 × 2, `out/slice_wing3.json`): **1124.3 g** (모델보다 −44.5 g). 실제 출력해서 잰 값 아님.
- mass_cg: 전체 **8414 g** (설계 닫힘 8900), 배터리 x 240.7 에서 CG x 494.0 (허용 490.8 ~ 511.8) 통과.
- screw_audit --strict: 나사 125, 위반 0, 경고 14 (전과 같음). driver_path_check --strict: ok 125, 막힘 0.
- 닫힘 (계산기, 추정): 고정 8.9 kg → T/W **1.78 / 1.62**. CAD 출력물 2398 g 을 넣고 닫으면 (`printG=2398, mVtol=auto`) **8.95 kg → 1.77 / 1.61** (기준 1.7 / 1.6 통과), 실속 15.43, 60.9 km · 49.8 분. CAD 합 8.41 kg 이면 약 1.88 / 1.71.
- verify.py: **RESULT: PASS** (PASS 39 · FAIL 0 · WARN 11 · STALE 4 = AVL 3 + manifest 시각 섞임) → `verify_baseline.py save`.
- 보기용 STEP: `out/quadplane_assembly_lite.step` 92.2 MB, 101 항목 (git 제외).
- print_list: 날개 3 % 슬라이스 표 (`_slice_lookup` 이 `slice_wing3.json` 을 덮어씀), STL 보다 오래된 슬라이스 칸에 `(STALE)` 표시 (날개 출력 리뷰 D2), 피토 절의 낡은 out_pitot 파트 표 뺌 (D3).
- 태그 `cad-rev3.3`: 출력물 ≤ 2.5 kg · 닫힘 T/W ≥ 1.7 / 1.6 · 나사/드라이버 통과 → 붙임.
- 남은 것: 실속 15.43 > 15 (REQUIREMENTS), 모듈 관문 밖 동체 512 > 500 · 꼬리 353.6 > 320 (전체 관문은 통과), 날개 관문 여유 1.2 g (모델 기준 — 관문을 슬라이스로 볼지 결정 필요), AVL 8.9 kg 재해석, 3 % 외피 강도는 O1 시험 출력(T0~T3) 뒤 판정, 다른 모듈 슬라이스 값 STALE (10-05).
