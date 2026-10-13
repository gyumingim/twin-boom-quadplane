# 트윈붐 쿼드플레인 — build123d 코드 CAD (rev3.3)

`../airframe_design.html` 의 `computeDesign` 값으로 기체 전체를 build123d 로 만든다. Fusion · MCP 는 쓰지 않는다.
기준: **b 2050 · 시위 235 · MN501-S 18″ · AT3520 + 12×10E · Tattu G-Tech 6S 22000 · 설계 무게 8.9 kg** (`geom_2050.json`, rev3.3b 고정 2026-10-08 — 출력물을 CAD 실측으로 보정 + 피토 기본 설치). out/ 는 rev3.3 통합 빌드 + 날개 3 % 다시 빌드 (2026-10-08, `reviews/rev3_3_integration_build.md` 5절).
> **rev3.4 (2026-10-08 붐 다리 — REQUIREMENTS 착륙장치 줄, DECISIONS 2026-10-08)** — 동체 아래 PLA 아치를 없애고 카본 다리 Ø16/14 × 4 를 붐의 PLA 안장 엘보 (앞 x 27 · 뒤 x 945, 모터 마운트 바로 안쪽) 에 꽂음. 붐 구멍 6개 (+ legF · legR), 드릴 지그 부싱 J-legF. 땅 z −185 (푸셔 여유 65 / 단단한 착지 약 43, 추정). 치수 `iface_legs.py`, 설명서 3-8c.
> **rev3.3 (2026-10-08 통합 빌드)** — 피토 2개 기본 설치, 노드 모따기 1.0 · 나사 ±18, 꼬리 수평판 자이로이드 3 %, 동체 방화벽 · FC 판 modifier STL.
> **rev3.3b (2026-10-08 날개 3 % 다시 빌드)** — 날개 자이로이드 5 → 3 % (DECISIONS 2026-10-08), 설계 무게 8.9 / 7.3 kg (`geom_2050.json`).
> 출력물 (모델 추정): 날개 1168.8 (관문 1170, 슬라이스 1124.3) · 동체 512.0 · 꼬리 353.6 · 노드 182.8 · 소품 181.0 = **2398.2 g ≤ 관문 2500** (목표 2300 초과). 전체 8414 g, CG x 494.0 (배터리 x 240.7). 나사 125 위반 0 · 드라이버 막힘 0 · 간섭 0. 모듈 관문 밖: 동체 512 > 500 · 꼬리 353.6 > 320.
> 무게 장부는 `cadlib.entry_mass_g` (est_mass_g + 단일벽 modifier 몫) 하나 — budget_report · print_list · mass_cg 가 같은 값.

작업 지시와 합격 기준: **`REV3_1_REQUIREMENTS.md`** (rev3.1, 이 파일보다 우선) → 바꾸지 않은 것은 **`REV3_REQUIREMENTS.md`**. 기체 요구사항: `../REQUIREMENTS.md`.

> **rev3.1 (2026-10-06, 통합 빌드 끝 · 커밋 9c558f0 이후)** — 자세히: `reviews/rev3_1_integration_build.md`
> - **날개와 블록류는 자이로이드다** (사용자 결정, DECISIONS 2026-10-05): 꽉 찬 외형 + 벽 + 자이로이드 (날개 3 % — DECISIONS 2026-10-08, 블록류 5 %) (`construction="gyroid"`, `cadlib.SLICER_PROFILES`).
>   - 날개 · 보조익: 벽 1줄 0.45 + 3 % (벽 2줄은 +38 % 무게). 블록(노드 클램프·캡·고리, 붐 마개·플러그, 혼, 서보 덮개): 벽 3줄. 착륙장치: 벽 4줄.
>   - 인서트 · 클램프 · 혀 · 너클 · 혼 자리는 modifier 채움 100 % (`out/stl/<파트>__mod100.stl`, `export_part(modifiers=[…])`).
>   - 꼬리면(수평판·핀)과 동체 외피는 rev3 셸 그대로, 승강타·방향타는 vase. 방화벽 · FC 판은 아직 rev3 `light` (동체 담당 남은 일).
> - 혼은 노출(돌출 ≤ 5, 승강타는 6.0 — 사용자 판정 R3), 보조익은 카본 힌지봉 Ø3 [확인 필요 R1] + 너클 9개/쪽, 노드는 클램프(`iface_wing_node.node_clamps`), 착륙장치는 M3×20 × 4 / 아치 (`iface_gear.py`).
> - 출력물 무게 (추정): 모델 2490 g · Bambu 슬라이스 2459 g (modifier 포함, `out/slice_rev3_1.json`) → **관문 1800 넘음** (사용자 결정 R5). 실제 출력해서 잰 값이 아니다.
> - 무게는 Bambu Studio 슬라이스로 보정했다(`tools/slice_calibrate.py`, `out/slice_calibration.json`, 날개 ±3 % · 블록 ±5 %). modifier 를 넣은 슬라이스: `../../tools/slice_mod.py`.

## 설계 규칙 (요약 — 자세한 것은 REV3_1 · REV3_REQUIREMENTS.md)

- 출력물 **전부 일반 PLA** (착륙장치 포함). LW-PLA·PETG·ASA 없음. 카본은 스파·붐·봉만, 리프트 모터 마운트는 구입품
- 모든 파트 240 × 240 × 240 mm 안, **대각 배치 허용** (`cadlib.fits_bed` 가 베드 평면 회전으로 찾음)
- 접착 없음: M3 나사 + 열압입 인서트 (구멍 Ø4.2 × 6.7 막힌 구멍, 입구 1 mm 챔퍼, 보스 Ø8.2 꽉 채움 100 %)
  - 나사는 M3×8 / ×12 / ×20 만, 겉면에서 일직선. 기록은 `cadlib.HwLog.add("screw", pos, dir, screw_len=, head_surface=)`
- 중앙부: **합친 중앙 조각**(동체 중앙 구간 + 날개 뿌리 한 출력물), 뿌리 필렛 0.13c (`iface_fillet.py`)
- 꼬리: Mugin식 ∩ (굽힘 R, 붐 포드, NACA 0012) (`iface_tail.py`)
- 조종면 혼은 노출, 자리는 조종면별 `iface_ctrl.horn_sites` · `X_FROM_HINGE` (보조익 4 · 승강타 6 · 방향타 5.5), 해치는 나사 고정 (`fus_common.hatch_screws`)
- 출력물 무게 예산 (`cadlib.MASS_BUDGET_G`, 목표 / 관문 g, rev3.3): 날개 1300/1375 · 동체 450/500 · 꼬리 200/240 · 노드 160/185 · 소품 190/200, 합 목표 2300 · 관문 2500 (REQUIREMENTS 2026-10-08, `cadlib.printed_gate`).
  꼬리 대안 관문 320 (`MASS_GATE_FALLBACK_G`) **켜짐** (2026-10-08, 자이로이드 3 % 시도 뒤 353.6 g) — 전체 관문 2500 은 그대로.

## 파일

| 파일 | 내용 | 소유 |
|---|---|---|
| `geom.py`, `geom_2050.json` | 설계값 읽기 (computeDesign 결과 캐시, `python geom.py` 로 다시 만듦) | 통합 |
| `cadlib.py` | 공용 형상 · 인서트 · 볼트 구멍 · 검사 · 무게 예산 · 출력 방식(`gyroid_mass`, `SLICER_PROFILES`, `SLICER_CAL`) · modifier 내보내기 | 통합 |
| `iface_split.py` | 출력 조각 분할선 · 조각 목록 (동체 x, 날개 y, 보조익, 수평판) | 통합 |
| `iface_wing_fus.py`, `iface_wing_node.py` | 날개 겹침 이음(혀·패드·M3×8), 노드 클램프 `node_clamps`, 중앙 뒤 튜브 끝 `rear_centre_end_y` (±400), 스파 겹침 `SPAR_OVERLAP` | 통합 |
| `iface_fillet.py` | 날개 뿌리 필렛 · LE/TE 페어링 | 통합 |
| `iface_tail.py` | 꼬리 포드 · 굽힘 · 수평판 이음 · 조종면 · 꼬리 나사 | 통합 |
| `iface_ctrl.py` | 힌지 틈 · 노출 혼(`horn_sites`, `X_FROM_HINGE`) · 보조익 힌지봉 `AILERON_HINGE` · 너클 `aileron_knuckles` (간격 ≤ 65) · 서보 크기 등급 | 통합 |
| `iface_legs.py` | **rev3.4 붐 다리** — 다리 x (← computeDesign `F.gear.legs`), 안장 엘보 단면 · 나사 · 핀, 땅 여유, 붐 핀 구멍 `boom_leg_holes` (→ `iface_boom`). 옛 `iface_gear.py` (동체 아치 볼트) 는 읽는 곳 없음 | 통합 |
| `fus_common.py` | 동체 공용 형상 + 블록(배터리 받침 · 해치 · 방화벽 · FC 기둥) | 통합 |
| `parts_wing.py` | 중앙날개 C L/R, 노드 구간 N L/R, 바깥 날개 O1–3, 보조익, 서보 덮개 | 날개 |
| `parts_fus_shell.py`, `parts_fus_hatch.py`, `parts_fus_internal.py`, `parts_fuselage.py` | 동체 (합친 중앙 조각 포함) | 동체 |
| `parts_nodes.py` | 노드 클램프(주 · 뒤) + 캡, 스파 고리(안 · 밖), 붐 앞 마개, 구입 모터 마운트 참조 | 노드 |
| `parts_tail.py` | 핀 + 굽힘 + 포드, 수평판, 승강타 · 방향타, 붐 플러그, 봉 마개, 꼬리 서보 덮개 | 꼬리 |
| `parts_small.py` | 붐 다리 엘보 · 발 (rev3.4), 노출 혼, 붐 드릴 지그 (`--tools`) | 소품 |
| `build_all.py` | 모든 모듈 실행 → 조립 STEP · 검사 · 무게 예산 · 그림 · `print_list.html` (파트별 슬라이서 설정 포함) | 통합 |
| `tools/*.py` | 나사 · 드라이버 경로 · 무게/CG 점검, `step_lite.py`(보기용 가벼운 STEP) | 점검 도구 |
| `out/` | STL(출력 방향) + `__mod100.stl`(modifier), STEP(기체 좌표), manifest, 점검 결과, 슬라이스 결과, 그림 | 빌드 |

## rev3.1 출력 파트와 출력 방향

전체 목록(수량 · 출력 크기 · 무게 · 시간 · 베드 판정 · 파트별 메모 · **파트별 슬라이서 설정**)은 빌드가 만드는 **`print_list.html`** 이 기준이다. 아래는 요약.

| 모듈 | 파트 | 방식 | 출력 방향 |
|---|---|---|---|
| 동체 | `fus_nose_1`, `fus_nose_2`, `fus_centre`(동체 + 날개 뿌리 합친 조각), `fus_tail`, `fus_bond_band_x207`(코 1·2 접착 띠, rev3.8), `fus_hatch_A`·`fus_hatch_B`(넓은 해치, 걸쇠 2), `fus_firewall` — 조각 이음은 접착 (rev3.8 CR-B1) | shell (외피 0.45) / light (방화벽) | 외피는 x 축을 세워, 합친 조각은 시위를 Z 로, 방화벽은 뒷면을 베드에 |
| 주익 | `wing_CR/CL`, `wing_NR/NL`(노드 구간), `wing_OR1–3/OL1–3`, `ail_R1–3/L1–3`, `servo_cover_R/L` | gyroid 벽 1 · 3 % (서보 덮개 벽 3) | 날개폭을 세워 분할면을 베드에 (시위 235 ≤ 250 허용), 브림 8 |
| 노드 | `node_clamp_main/rear_R/L`, `node_cap_main/rear_R/L`, `node_spar_ring_in/out_R/L`, `node_boom_nose_R/L` | gyroid 벽 3 · 5 % | `print_list.html` 방향 칸 |
| 꼬리 | `tail_fin_R/L`(기운 핀 15° + 굽힘 + 포드, GV293식 rev3.8), `tail_stab_C/R/L`, `tail_elev_in_R/L`·`tail_elev_out_R/L`(승강타 2분할), `tail_rudder_R/L`, `tail_boom_plug_R/L`, `tail_rod_cap_R/L`·`tail_rod_cap2_R/L`, `tail_servo_cover_R/L/ER/EL` (21조각) | shell / vase / gyroid(작은 블록) | 핀은 Z 그대로, 굽힘·포드 아랫면만 tree 서포트 + 브림 8 |
| 소품 | `gear_elbow_{front,rear}_{low,cap}_{R,L}`, `gear_foot_{front,rear}_{R,L}`, `gear_fair_{front,rear}_{R,L}`, `horn_ail_R/L`, `horn_ele_R/L`, `horn_rud_R/L` | gyroid (착륙장치 벽 4, 혼 벽 3) | 엘보 아래 반쪽은 그린 그대로 (소켓 보스 바닥), 위 반쪽은 윗면을 베드에, 발은 원판 바닥, 혼은 바닥면 |

- STL(`out/stl/`)은 이미 출력 방향으로 놓여 있다. 돌리지 말고 그대로 놓는다(대각 배치 파트는 `print_list.html` 의 rz 각도).
- `<파트>__mod100.stl` 은 같은 원점으로 불러와 modifier(수정자)로 지정하고 채움 100 % 로 바꾼다.
- 구입품 참조(`out/step/ref/`): 카본 스파·붐·봉(보조익 힌지봉 Ø3 포함), 리프트 모터 마운트 4개.

## 슬라이서 설정 (rev3.1, 일반 PLA · 노즐 0.4 · 층 0.2)

파트마다 값은 `print_list.html` 의 "파트별 슬라이서 설정" 표(manifest `slicer_profile`, modifier STL, 모델 g · 슬라이스 g)가 기준이다. 방식별 요약:

| 방식 (`construction`) | 파트 | 벽 | 윗/아랫면 | 채움 | modifier · 서포트 |
|---|---|---|---|---|---|
| `gyroid` 날개 (`SLICER_PROFILES['wing']`) | `wing_C/N/O*`, `ail_*` | 1줄 0.45 (2줄은 +38 % 무게) | 5 / 3 | 자이로이드 3 % (rev3.3b) | `__mod100.stl` 채움 100 % (혀·패드·인서트·너클·봉 둘레·혼 자리·튜브 끝). 세워 출력, 브림 8, 서포트 없음 |
| `gyroid` 블록 (`'block'`) | 노드 클램프·캡·고리, 붐 앞 마개, 꼬리 붐 플러그·봉 마개·서보 덮개, 날개 서보 덮개, 혼 | 3줄 | 5 / 3 | 자이로이드 5 % | 인서트 보스 · 소켓 · 클램프 · 볼트 자리 `__mod100.stl` 100 % |
| `gyroid` 착륙장치 (`'gear'`) | `gear_elbow_*`, `gear_foot_*` | 4줄 | 5 / 3 | 자이로이드 5 % | 소켓 둘레 3 · 안장 둘레 3 · 인서트 r 5 · 핀 r 3 `__mod100.stl` 100 % |
| `shell` (rev3 유지) | 수평판 · 핀 · 동체 외피 · 해치 · 이음판 | 2줄 (모델 외피가 0.45 한 줄이라 그대로 1줄) | 모델대로 | 0 % (속은 모델에서 이미 비어 있음) | 보스 modifier 100 %. 꼬리 굽힘·포드 아랫면만 tree + 브림 8 |
| `vase` (rev3 유지) | 승강타 · 방향타 | 1줄 0.45 | 0 / 0 | 0 % | 힌지 띠 · 혼 자리 · 토크 키 modifier 100 % |
| `light` | 방화벽 · FC 판 | 3줄 1.05 | 모델대로 | 자이로이드 6.8 % (`LIGHT_RULES` block) | Ø56 패드 · 러그 · 기둥 끝 `__mod100.stl` 100 % (rev3.3) |

- 공통: 노즐 205–215 °C, 베드 60 °C, 냉각 100 %, 이음면은 솔기(seam) 뒤쪽.
- 슬라이스 확인: Bambu Studio 2.5.0.66 CLI, X1C 0.4, 0.20 Standard, Generic PLA (`../../tools/slice_mod.py`, 결과 `out/slice_rev3_1.json`). 꼬리 셸 파트는 슬라이스가 모델보다 14~40 % 무겁다(꼬리 리뷰 D6, 보정 안 함).
- 무게는 모두 추정이다. 슬라이스 g 는 슬라이서가 계산한 필라멘트 양이고, 실제로 출력해서 잰 값이 아니다.

## 나사 · 인서트

- 나사는 **M3×8 / M3×12 / M3×20 세 가지만**, 모두 겉면에서 일직선, 머리는 Ø6×3.2 카운터보어에 묻힘(돌출 0).
  - M3×8: 동체 분할 이음, 해치 4, 방화벽 반경 4, FC 판 기둥, 날개 조각 이음 · 날개 ↔ 노드 · 날개 ↔ 중앙 조각, 서보 덮개, 수평판 이음, 봉 마개, 붐 앞끝 마개, 혼
  - M3×12: 꼬리 포드 ↔ 붐 (붐 벽 Ø3.5 → 붐 플러그 인서트), 붐 다리 소켓 홈 조임 (엘보 4 + 발 4)
  - M3×20: 노드 클램프 캡, 붐 다리 엘보 (위 반쪽 → 아래 반쪽, 4 × 4)
  - 예외: 구입 리프트 모터 마운트에 딸려 온 M4 부속 나사는 M3 규칙 밖 (REQUIREMENTS 2026-10-07).
- 열압입 인서트 M3: 구멍 Ø4.2 × 6.7 막힌 구멍, 입구 1×45° 챔퍼, 보스 Ø8.2 이상 꽉 참. 인두 225–240 °C (설명서 3-3, CNC Kitchen).
- rev3.3 점검 (2026-10-08): 나사 125개 (M3×8 97 · ×12 4 · ×20 24), screw_audit --strict 위반 0 (경고 14 = 기어 볼트 8개의 동체 쪽 짝 인서트 등), driver_path_check --strict 막힘 0.
- 노드 클램프 (2026-10-07 N1~N3): 주 캡 M3×20 4개, 뒤 캡 M3×20 **4개** (x ±7), 분할면 틈 `CLAMP_SPLIT_GAP` 1.0, 붐 홈 = 실측 붐 지름 + 0.2 (`CAD_BOOM_OD_MEAS`), 붐 회전 방지 = 붐 아래 벽 Ø3.5 구멍 + 주 캡 PLA 핀 Ø3.2. 붐 구멍 4개 목록 `iface_boom.boom_holes`. 조임 0.25~0.35 Nm(추정, 시편으로 확정)·표시선·재조임·PLA 쪽 나사고정제 금지는 `../build_guide.html` 3-8b.
- 출력 도구 (기체 아님, 무게·출력 목록에 안 들어감) → `out_tools/`: 붐 드릴 지그 `tool_drill_jig_*`·붐 받침 `tool_boom_stand` (`python parts_small.py --tools`, `tools_report.json`), 틈 시편 0.3/0.8/1.2 + 핀 시편 `tool_clamp_coupon_*` (노드 담당, `nodes_coupons.json`).
- 인서트는 3D 프린트용 열압입 제품만 (사출 성형용은 뽑힘 힘이 훨씬 약함 — CNC Kitchen).
- 개수와 자리별 목록: `print_list.html` "볼트 · 인서트" 표(매니페스트 `hardware_detail` 에서 셈). 점검: `tools/screw_audit.py`, `tools/driver_path_check.py`.

## 모터 · 배터리 (구입품)

| 품목 | 사양 | 기체 쪽 자리 | 상태 |
|---|---|---|---|
| 리프트 ×4 | T-MOTOR MN501-S 360KV, 6S, 18″ | 구입 붐 클램프 모터 마운트 | 바닥 PCD [확인 필요 B5] |
| 푸셔 | T-MOTOR AT3520 KV550, 6S, APC 12×10E | 시판 마운트 + PLA 방화벽, 공기 틈 ≥ 5 + 열차단판 | 마운트 패턴 [확인 필요 B9] → 방화벽에 구멍 아직 없음 |
| 배터리 | Tattu G-Tech 6S 22000 mAh 30C, 약 2460 g, 제조사 206 × 91 × 61 | 코 조각 외피 일체 받침(215 × 91 로 잡음) + 벨크로 끈 2, 앞뒤로 밀어 CG 맞춤 | 치수 [확인 필요 B10] |
| 서보 | 보조익 25 g급 ≥ 5 kg·cm, 꼬리 9–13 g ≥ 1.5 kg·cm | `iface_ctrl.SERVO_CLASS` 자리 | 모델 [확인 필요 B11] |

## 대기속도계 2개 — 양쪽 날개 피토 (CR-P1, rev3.3 기본 설치 — `iface_pitot.PITOT_DEFAULT_ON`, `iface_pitot.enabled()`)

**기본 빌드(`out/`)에 들어 있다** (끄려면 `WING_PITOT=0` · `FUS_PITOT=0`). 값은 `iface_pitot.py` (덮개 나사 칸 끝에서 6.2), `out_pitot/` 는 옛 스위치판 결과.

- 형상: OR2/OL2 에 피토 소켓 Ø10.2 (앞전 → 칸), 아랫면 센서 칸 + 덮개 `pitot_cover_R/L` (M3×8 2개 + 인서트, 블록 프로파일), 날개폭 방향 배선 통로 Ø10 (x 440, z 84) 이 OR2 → OR1 → N → C → 동체 끝 리브 (y ±104.2, PLA 나팔 입구) 까지 이음마다 같은 자리. 동체 안: 리브 V 홈 → 옆벽 U 클립 → FC 판 탭 클립.
- 만들기: 기본 빌드 (`python build_all.py`). 피토 없는 판: `WING_PITOT=0 FUS_PITOT=0 CAD_OUT=<폴더> ...`. 요약 다시 쓰기: `python out_pitot/make_variant_summary.py <날개 manifest> <동체 manifest>`, 이음 정렬: `python out_pitot/conduit_align.py`.
- 센서 Matek ASPD-DLVR × 2 (DeviceMart 193,600원/개, https://www.devicemart.co.kr/goods/view?no=16082095), DroneCAN 왼쪽 CAN1 · 오른쪽 CAN2. 파라미터·배선·구입 목록: `design/build_guide.html` 4-12 · 5단계 ⑥.
- 무게 (모델 g): 날개 1168.8 (관문 1170, rev3.3b 3 %), 동체 +4.8, 구입품 +70.8 (추정).

## 실행

```bash
pip install -r ../../tools/requirements-cad.txt
python geom.py                       # geom_2050.json 확인 (computeDesign 이 바뀌면 자동으로 다시 만듦)
python iface_split.py                # 조각 목록 · 분할선
python build_all.py                  # 전체 (모듈마다 10 분 이내 목표, REV3_REQUIREMENTS 6장)
python build_all.py --skip-build     # 이미 만든 파트로 조립 · 검사 · 목록만
python build_all.py --only wing,nodes
```

`out/quadplane_assembly.step`(rev3.3 545 MB — 꼬리 핀 STEP 이 200 MB/개)은 용량 때문에 저장소에 넣지 않는다(.gitignore). `--skip-build` 로 다시 만든다.
보기용 가벼운 STEP `out/quadplane_assembly_lite.step`(rev3.3 92 MB · 101 솔리드, `python tools/step_lite.py`, 보고 `out/assembly_lite_report.json`)은 1.5 MB 넘는 파트의 B-스플라인 제어점을 줄인 것(편차 0.3 mm, 면은 BREP 그대로 — 꼬리 핀 200 → 약 5 MB, 동체 코 2 · 중앙 조각은 줄이면 무효라 원본)이라 Fusion 보기용이다. 치수 확인·가공에 쓰지 않는다(역시 git 제외).

## 다른 설계값으로

```bash
python build_all.py --b 2200 --mv auto
```

결과는 `out_b2200_.../` 에 따로 저장된다(나머지 입력은 `geom.DEFAULT_INPUTS`).
