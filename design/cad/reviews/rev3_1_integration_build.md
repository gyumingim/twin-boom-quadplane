# rev3.1 통합 · 빌드 · 점검 보고 (통합 담당, 2026-10-05 ~ 10-06)

기준: `REV3_1_REQUIREMENTS.md`, 모듈 보고 (날개 72858ac · 노드 e8f1aed · 소품 eb6b127), 리뷰 `rev3_1_{wing,tail}_review.md`.
무게·강도·성능 숫자는 모두 **추정**이다(슬라이서 g 는 필라멘트 사용량 계산값이고, 실제로 출력해서 단 무게가 아니다).

## 1. 인터페이스 수정 (통합 담당 파일)

| 결함 | 수정 | 파일 |
|---|---|---|
| 날개 D1: 클램프 혀·나사가 스파와 8.0 / 5.91 겹침 | 노드가 이미 혀를 뺐으므로(SKIN_TABS False) iface `skin_tabs` · `skin_screws` 를 **빈 목록**으로 함. wing_N 주머니·카운터보어·M3×8 2개도 없어짐 (날개 나사 15 → 13) | `iface_wing_node.py` |
| 날개 D2 / 노드 D2: 뒤 클램프(y 344–386)를 지나는 튜브 없음 | `rear_centre_end_y(g)` = 클램프 바깥 끝 + 14 = **y 400**. 중앙 뒤 튜브 654 → 800 mm (카본 약 +7 g). 바깥 뒤 튜브(403~)는 그대로, 사이 3 mm 는 wing_N 100 % 슬리브가 이음. `rear_tube_path` ok (42/42 mm) | `iface_wing_node.py` + 최소 수정 `parts_wing.py`(wing_N 튜브 구멍·슬리브, 참조) · `parts_nodes.py`(참조, 점검) |
| 날개 D6: 너클 간격 65.4 / 66.3 > 65 | 분할선 위·양 끝 너클을 고정하고 그 사이를 다시 고르게 나눔 → 451.0 / 513.1 / 575.2 / 637.3 / 701.9 / 766.6 / 831.2 / 889.6 / 948.0 (최대 64.7, 개수 9 그대로) | `iface_ctrl.py` |
| 꼬리 D2/D4: 혼 주머니가 힌지봉 구멍을 뚫음 (승강타 벽 0.03, 방향타 0.86) | 조종면별 `X_FROM_HINGE` (보조익 4 · 승강타 6 · 방향타 5.5). 다시 빌드한 꼬리 `horn_checks`: 벽 **1.49 / 1.75** (≥ 0.9), ±30° 휩쓸림 겹침 0 | `iface_ctrl.py` |
| 노드: 부싱 → 고리 2개 | `part_list` 를 `node_spar_ring_in/out_R/L` 로, `SPAR_RINGS` 기록, `profile` block5 → block | `iface_split.py`, `iface_wing_node.py` |
| 날개 D10 낡은 라벨 | "-> node block" → "-> wing_N" | `iface_wing_node.py` |
| build_all 무게 기준 8.1 kg (geom 은 8.55) | `DEFAULT` 를 `geom.DEFAULT_INPUTS` 에서 읽음. 조립 순서 문구를 rev3.1(클램프·고리·노출 혼·기어 4볼트)로 | `build_all.py` |
| 조립 간섭 8건 (날개 × 노드 뒤 튜브 참조) | 노드 참조의 바깥 뒤 튜브 z 가 81.27 (날개 실제 84.0) → `REF_DUPLICATES` 에 뒤 튜브 참조 3개 추가 (날개 참조가 기준) → 간섭 0 | `build_all.py` |

손대지 않은 것: 꼬리 `parts_tail.py` 의 커밋 안 된 변경(꼬리 담당 `horn_checks` 추가)은 그대로 두고 빌드에만 썼다. 커밋하지 않았다.

## 2. 빌드 · 점검

- `build_all.py` 전체 (날개 31 s · 노드 10 s · 꼬리 410 s · 동체 82 s · 소품 68 s) → iface_ctrl 수정 뒤 `--only tail` → REF 수정 뒤 `--skip-build` (709 s).
- 조립: 파트 70 · 간섭 0 (bbox 81 쌍, 참조 0) · 베드 70/70 (가장 빠듯 tail_stab_2 1.4) · 구멍 179 중 문제 1 (`gear_arch_rear_C` M3×20 카운터보어 기록값 — 소품 담당).
- 모듈 종료 코드: 꼬리만 1 (무게 OVER 305 g / 관문 240). 나머지 0.
- `screw_audit --strict`: 117개 (×8 93 · ×12 4 · ×20 20), 위반 0, 경고 14 → 통과.
  경고: 착륙장치 볼트 8개 "축선 위 짝 인서트 없음" (동체 바닥 인서트가 `iface_gear.gear_bolts` 로 아직 안 옮겨짐 — **동체 담당**), 꼬리 포드 M3×12 4개 3.6 mm 깊음, 붐 앞 마개 2개 카운터보어 없음.
- `driver_path_check --strict`: ok 117, 빠듯 0, 막힘 0 → 통과.
- `mass_cg`: 전체 8433 g, CG x 486.0 (배터리 x 234.4) — 창 490.8~511.8 밖 (−4.8) → FAIL (아래 4장).
- `tools/verify.py`: PASS 36 · FAIL 1 · WARN 14 · STALE 3 → `RESULT: FAIL`. FAIL = `cad/mass_cg` (기준선에 있으나 metric 출력물 1988 → 2474 g 로 나빠져 "새로"로 셈). STALE 3 = AVL 형상 해시 (공력 담당).

## 3. 출력물 무게 — 모델 대 슬라이스 (`out/slice_rev3_1.json`)

Bambu Studio 2.5.0.66 CLI, X1C 0.4 · 0.20 Standard · Generic PLA, 서포트·브림 없음. **modifier 를 넣고 슬라이스** (새 `tools/slice_mod.py`: 일반 3MF 안 modifier_part 채움 100 %. Bambu 메타데이터를 넣은 3MF 는 CLI 가 죽음). 왼쪽 = 오른쪽 값.

| 모듈 | 모델 g | 슬라이스 g | 차이 | 예산 목표 / 관문 |
|---|---|---|---|---|
| 날개 (C · N · O1–3 · 보조익 · 서보 덮개, ×2) | 1335.4 | **1304.7** | −2.3 % | 1280 / 1345 |
| 노드 (클램프 · 캡 · 고리 · 마개, ×2) | 178.4 | **171.4** | −3.9 % | 150 / 180 |
| 꼬리 (vase modifier 15.3 포함) | 305.2 | **340.8** | +11.7 % | 200 / 240 |
| 동체 | 489.8 | **474.9** | −3.0 % | 320 / 384 |
| 소품 (착륙장치 · 혼 5) | 181.0 | **167.1** | −7.7 % | 210 / 252 |
| **합** | **2489.8** | **2458.9** | −1.2 % | 관문 1800 (REQUIREMENTS) |

대표 파트 (C12, modifier 없는 g 대 모델): wing_OR1 114.5 · wing_NR 100.8 · ail_R2 21.7 · node_clamp_main_R 28.1 (전체 `out/slice_rev3_1.json`).
꼬리 셸 (핀 66.5 · 수평판 44.8/41.4) 은 모델보다 +14~40 % — 꼬리 리뷰 D6 와 같음. 셸·vase 보정은 아직 없음.

## 4. 기체 무게 · CG · 성능 (`out/mass_cg.json`, `out/rev3_1_closure_final.json`)

- AUW (CAD 합): **8433 g** (모델) / **약 8417 g** (출력물을 슬라이스 값으로) — 출력물 2474(mass_cg) · 카본 710 · 전장 2635 · 나사·인서트 154 · 배터리 2460.
- CG: 배터리 중심 x 234.4 (베이 218.5~308.5 안) → **x 486.0 = 30 % MAC** (xLE 415 + 0.30 × 235). computeDesign 안정 창 490.8~511.8 (SM 8~22 %) 보다 4.8 앞 = SM 24.3 %.
  호버 기준(리프트 모터 가운데 x 486)과 공력 창이 서로 맞지 않는 것은 computeDesign 문제 (rev3 부터, 'CG 허용범위' 빨강) — 둘 중 무엇을 기준으로 할지 결정 필요.
- computeDesign (기본값은 그대로 8.55 kg, 출력물만 printG 로 맞춤):

| 경우 | 닫힘 mVtol (여유 10 %) | T/W 공칭 / 끝 (닫힘) | 실속 | 비행거리 | AUW 에서 T/W |
|---|---|---|---|---|---|
| 출력물 슬라이스 2459 g | **8.95 kg** (추정 8.09) | **1.77 / 1.61** | 15.43 m/s | 60.9 km · 50 분 | 8.42 kg: **1.89 / 1.71** |
| 출력물 모델 2490 g | 8.95 kg (추정 8.13) | 1.77 / 1.61 | 15.43 | 60.9 km · 50 분 | 8.43 kg: 1.88 / 1.71 |

  - REQUIREMENTS rev3.1 기준 1.7 / 1.6: 닫힘 무게에서도 통과 (끝 1.61, 여유 0.01). 옛 기준 1.8 / 1.7 이면 닫힘에서 둘 다 미달, AUW 에서는 통과.
  - 실속 15.43 > 15 (닫힘 8.95 kg). AUW 8.42 kg 에서는 14.96.
  - computeDesign 추정 8.09 kg 이 CAD 합 8.42 kg 보다 0.33 kg 가벼움 (전장·카본 항목 차이) — 닫힘은 computeDesign 추정 기준이라 실제 닫힘은 더 무거울 수 있음.

## 5. 산출물

- 조립 STEP: `design/cad/out/quadplane_assembly.step` (263 MB, git 제외)
- 보기용 가벼운 STEP: `design/cad/out/quadplane_assembly_lite.step` (**116 MB**, git 제외) — 새 `design/cad/tools/step_lite.py`. 동체 6파트를 manifold 단순화(1 mm) 삼각 껍질로, 실수 소수 4자리. 꼬리 핀(B-스플라인 26 MB × 2)은 그대로라 100 MB 아래로는 못 내림. 치수용 아님.
- 그림: `design/cad/out/img/assembly_{iso,top,side,front}.png`, 목록 `design/cad/print_list.html`.

## 6. 남은 문제

1. **출력물 2459 g > 관문 1800** (R5, 사용자 결정): 날개 1305 혼자 관문의 72 %.
2. **꼬리 341 g (슬라이스) > 관문 240** — 꼬리 리뷰 D1, 사용자 예산 결정 + 꼬리 담당.
3. **승강타 혼 돌출 6.0** (R3) — 봉 구멍 벽을 지키려고 혼을 뒤로 옮겨서 생김. 사용자 판정.
4. **CG 창 불일치** (4장) — computeDesign 기준 정리 (통합 담당, 다음 리비전).
5. 동체: 기어 인서트를 `iface_gear.gear_bolts` 로 옮기기, 방화벽·FC 판 gyroid 전환 안 됨 (manifest construction "light") — 동체 담당.
6. 소품: `gear_arch_rear_C` 볼트 카운터보어 기록값 — 소품 담당.
7. 노드 참조 바깥 뒤 튜브 z (81.27 대 84.0) — 노드 담당 (지금은 REF_DUPLICATES 로 날개 참조 사용).
8. 중앙 뒤 튜브 800 mm 는 iface 값 — 다음 리비전에서 computeDesign `J.LrC` 로 올리기.
9. verify 기준선 `cad/mass_cg` metric 1988 은 rev3 값 — rev3.1 경계에서 메인 세션이 기준선 갱신 판단.
10. 날개 D5 (관문까지 날개 2.2 g → 슬라이스로는 40 g 여유), D3 너클 modifier 6~8 mm 확장은 이제 여유 있음 — 날개 담당.
11. [확인 필요] R1 힌지봉 Ø3, R2 스파 겹침 이음, R4 링크 부품, B1 · B5 · B9 · B10 · B11 그대로.
12. 리뷰: 이 통합 결과(iface 변경 4건)는 리뷰 담당의 재확인이 필요.
