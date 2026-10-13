# CAD rev3 요구사항 — 모듈별 작업과 합격 기준

작성 2026-10-05 · 통합 담당. 이 파일은 rev3 동안 고정이다(`tools/rev_freeze.py save rev3` 로 해시 고정). 바꾸려면 `design/CHANGE_REQUESTS.md` 에 적고 다음 리비전에서.
권위 순서: `design/REQUIREMENTS.md` (rev3) > `design/DECISIONS.md` > computeDesign(`geom_2050.json`) > 이 파일 > 모듈 코드.
REV2_REQUIREMENTS.md 의 A(일직선 나사)·B(나사 3종)·C(240·유효 솔리드·간섭 0)·D(상반각 0)·E(PLA 단일)·F(날개 뿌리 일체)·H(인서트 보스)·I(돌출 없음)는 **그대로 유효**하다.
G 의 "해치 자석"만 폐기(→ 나사). 아래가 rev3 에서 더하거나 바꾸는 것이다.

---

## 0. 설계값 (모든 모듈이 같은 값을 쓴다)

| 항목 | 값 | 어디서 |
|---|---|---|
| 날개폭 · 시위 · 면적 | 2050 · 235 · 48.2 dm² (AR 8.72), 상반각 0, SD7062 | `geom.load()` → `geom_2050.json` |
| 설계 무게 (구조·스파·붐 치수 기준) | **8.1 kg** = 무게 닫힘 여유 10 %, 출력물 관문 1.8 kg 기준 (목표 1.5 kg 이면 7.75 kg) | computeDesign 기본 `mVtol` |
| 리프트 · 푸셔 · 배터리 | MN501-S 18″ ×4 · AT3520 KV550 + APC 12×10E · Tattu G-Tech 6S 22000 30C (2460 g) | REQUIREMENTS rev3 |
| T/W 공칭 / 21 V · 실속 · 비행거리 | 1.96 / 1.78 · 14.7 m/s · 약 69 km, 59 분 (8.1 kg, 모두 추정) | computeDesign |
| 스파 | 중앙 Ø25×23, 바깥 **Ø18×16** (계산 Ø16 → 한 단계 위, REQUIREMENTS), 뒤 튜브 Ø10×8, 소켓 75 | `g.spar` |
| 붐 | Ø25×23, y ±365, z 54.5, x −64 ~ **꼬리 포드 안 튜브 끝 (`iface_tail.dims(g)["tube_end_x"]` ≈ 1368)** | `g.boom`, `iface_tail` |
| 꼬리 | Mugin식: x_s 1290, c_h 120, 핀 뿌리 145 → 끝 120, h_f 200, 굽힘 R 30, 포드 Ø31, NACA 0012, 승강타 36, 방향타 48 | `g.tail`, `iface_tail` |

숫자를 파일에 복사하지 않는다. 항상 `geom.load()` 와 `iface_*.py` 함수로 읽는다 (감사 v2 CAD N3).

## 1. 공통 합격 기준 (모든 모듈)

| # | 기준 | 확인 방법 |
|---|---|---|
| C1 | 모든 파트 ≤ 240 × 240 × 240, 대각 배치 허용. 유효한 닫힌 솔리드, 파트끼리·카본 참조와 간섭 0 | `export_part` 의 `fits_bed`, `build_all.py --skip-build` (assembly_report) |
| C2 | 나사는 **M3×8 / ×12 / ×20** 만. 모두 겉면에서 일직선(옆 꺾임·주머니·해치 안 긴 드라이버 금지), 드라이버 직선 경로 ≥ 80 mm | `tools/screw_audit.py --strict`, `tools/driver_path_check.py --strict` |
| C3 | 모든 나사·인서트를 `HwLog.add("screw", pos, dir, id=, screw_len=8/12/20, head_surface=...)`, `HwLog.add("insert", ...)` 로 기록 (pos = 머리 쪽 겉면, dir = 머리 → 부품 안) | screw_audit 이 기록 누락을 FAIL |
| C4 | 인서트 구멍 Ø4.2 × 6.7 **막힌 구멍** + 입구 1 mm 챔퍼, 보스 외경 ≥ 8 (`cadlib.INSERT_BOSS_D` 8.2), **보스·혀·패드 채움 100 %** (modifier 볼륨 또는 꽉 찬 모델), 파트 가장자리에서 ≥ 3 mm | `cadlib.insert_wall_ok(wall=2.0)`, 시편 |
| C5 | 겉면 돌출 없음 (착륙장치·붐·모터·프롭·피토관 제외). 나사 머리는 카운터보어 Ø6 × 3.2 로 플러시 이하. 혼·푸시로드는 홈 안, 돌출 ≤ 2.5 (`iface_ctrl.HORN_PROTRUDE_MAX`) | OML 점검 (fus_common.oml_check 방식, 0.3 mm) |
| C6 | 재료는 전부 `"PLA"` (manifest), 카본·구입품은 `export_ref` 참조만 | build_all `enforce_pla`, verify manifest 재료 |
| C7 | 모듈 출력물 무게 ≤ **목표** (`cadlib.MASS_BUDGET_G`), 넘으면 이유를 보고서에. **관문** 초과는 FAIL | build_all `[예산]` 줄, `tools/mass_cg.py` |
| C8 | 파트 이름·분할은 `iface_split.part_list(g)` 와 같게 (다르게 하려면 통합 담당에게 요청) | 리뷰 |
| C9 | 빌드 시간: 모듈 하나 **10 분 이내**, 전체 30 분 이내. 무거운 불리언 금지 → 구멍 도구는 모아서 한 번에 빼기(`a.cut(*tools)` 또는 Compound), 로프트 단면 수 최소, 필렛은 단면 닫기(2D)로 | build_all 의 모듈별 시간 |
| C10 | 출력 방향·서포트: 오버행 ≤ 45° 또는 ≤ 4 mm, 구멍 위쪽 티어드롭, 세워 출력 조각은 넘어짐 비(높이/두께) ≤ 12 또는 브림 8 | 리뷰, `tools/overhang_check.py` |

## 2. 출력물 무게 예산 (b 2050, g) — `cadlib.MASS_BUDGET_G`

| 모듈 | 목표 | 관문 | 포함 파트 | 근거 (computeDesign 부피 모델을 1500 g 로 줄인 배분, 추정) |
|---|---|---|---|---|
| 날개 | **620** | 744 | 중앙날개 C L/R, 바깥 날개 6, 보조익 6, 서보 덮개 2 | 모델 601 + 조종면 셸로 여유 |
| 동체 | **320** | 384 | 합친 중앙 조각, 코 2, 꼬리 1, 해치, 배터리 트레이·내부, 방화벽 | 모델 315 (외피 224 + 내부 77 + 방화벽 14) |
| 꼬리 | **200** | 240 | 핀+굽힘+포드 2, 수평판 3, 승강타 3, 방향타 2, 붐 플러그 2, 서보 덮개 | 모델 191 + 굽힘·포드 |
| 노드 | **150** | 180 | 노드블록 2 + 캡 4 | 모델 148 (rev2 실제 391 g → 셸 + 리브 + 패드로) |
| 소품 | **210** | 252 | PLA 착륙장치 아치 2 + 발, 혼, GPS 받침 | 착륙장치 모델 218(카본판과 같은 강성 PLA, ×2.43 두께) → 속 빈 단면으로 줄임 |
| **합** | **1500** | **1800** | | REQUIREMENTS: 목표 1.5 kg, 필수 관문 1.8 kg |

- 무게는 `export_part(construction=...)` 의 추정(`est_mass_g`)으로 판정한다. 경량 방식은 `cadlib.LIGHT_RULES`:
  조종면 = `vase`(외피 1줄 0.45 + 힌지 띠·혼 보스만 100 %), 꼬리·날개 = `shell`(외피 1줄 + 리브 + 슬리브), 노드·포드·방화벽 = `light`(벽 1.2 + 채움 15 %), 착륙장치 = `light`(벽 1.6 + 채움 25 %).
- 슬라이서 보정(대표 3파트, 감사 cad-10)이 나오면 계수만 바꾼다. 그 전 숫자는 **추정**.

## 3. 출력 조각 목록 (`python iface_split.py`)

| 모듈 | 조각 (b 2050) | 분할선 |
|---|---|---|
| 동체 | 코 2 (x 0–207, 207–414), **합친 중앙 조각** (x 414.2–650.7, 날개 뿌리 |y| ≤ 104.2 + 혀), 꼬리 1 (650.7–765), 해치 1, 배터리 트레이, 방화벽 | `iface_wing_fus.fus_cuts(g)` |
| 날개 | 중앙날개 C L/R (y 104.5–286.5), 바깥 3 × 2 (y 443.5 / 637.3 / 831.2 / 1025), 보조익 3 × 2 (446 / 637.3 / 831.2 / 953), 서보 덮개 2 | `iface_split.wing_y`, `aileron_y` |
| 노드 | 노드블록 L/R (y 287–443), 캡 4 | `g.K.node` |
| 꼬리 | 핀+굽힘+포드 L/R (x 1193–1410, 높이 230), 수평판 3 (y ±325, ±108.3), 승강타 3, 방향타 2, 붐 플러그 2 | `iface_split.stab_cuts`, `iface_tail` |
| 소품 | 착륙장치 아치 2 (+ 발), 혼 (보조익 2, 승강타 1, 방향타 2), GPS 받침 | — |

## 4. 모듈별 작업

### 4-1. 날개 (`parts_wing.py`, 날개 담당)
1. 분할을 `iface_split.wing_y(g)` / `aileron_y(g)` 로 바꾼다. 옛 고정값(Y_ROOT 342.5, C1/C2/C3 3조각)은 지운다. 중앙날개는 좌우 1조각(C L/R).
2. 이음 혀 x 는 `iface_wing_node.tongue_x(g)` (b 2050 → 약 500.7 / 536.5), 노드 면은 `node_face_y(g)`, `node_in_y(g)`. 모듈 상수 대신 함수를 쓴다.
3. 바깥 스파 구멍 = `g.spar.outer.D + 0.2` (Ø18.2), 소켓 `insO` 75. 뒤 튜브 Ø10.2.
4. 보조익: 힌지 75 % c, 틈 `iface_ctrl.HINGE_GAP` 1.2, 끝 틈 2.0, 앞 45° 경사, **`vase` 방식**. 혼 = 아랫면 홈 `HORN_RECESS` (26 × 9 × 6) + 인서트 1 (M3×8). 푸시로드 홈 5 × 4.5 (날개 아랫면, 서보 자리 → 혼 홈).
5. 서보 자리: `iface_ctrl.aileron(g)` 위치, 크기 `SERVO_CLASS["aileron"]` (모델 [확인 필요] → 외곽 상자만, 덮개 M3×8 2개 플러시).
6. 합격: C1~C10, 무게 ≤ 620 g, 날개 조각 시위 방향 세워 출력.

### 4-2. 동체 (`parts_fus_shell.py`, `parts_fus_hatch.py`, `parts_fus_internal.py`, `parts_fuselage.py`, 동체 담당)
1. 분할: `iface_wing_fus.fus_cuts(g)` (코 2 + 합친 중앙 조각 + 꼬리). 합친 조각은 시위 방향 = 출력 Z.
2. 뿌리 필렛·LE/TE 페어링: `iface_fillet` (반경 0.13c → 0.05c, LE 0.22c 숙임 0.10c, TE 0.12c, 렌즈 끝 |y| 103 < 끝면 104.2). 목업 `RootFillet` 방식(단면 닫기 로프트)으로, **한 로프트를 x 로만 잘라 분할선에서 면이 끊기지 않게.** LE 페어링 = 코 2번 조각, TE 페어링 = 꼬리 조각.
3. 해치: `fus_common.hatch_span(g)` (b 2050 → x 156.4–386.4, 230 mm, 코 분할선 207 을 넘음 — 해치 밑 이음 링이 받침), **나사 4개 `hatch_screws(g)`** M3×8, 면과 같은 높이(틈 0.3), **자석 없음** (`HATCH_MAGNETS = False`; make_ctx 의 mags/MG 는 rev2 호환용 — 쓰지 말 것).
4. 배터리: `fus_common.battery_tray(g)` (x 119–424, 바닥 z −64, 배터리 215 × 88 × 65 [확인 필요], 중심 x 271 ± 45 밀어 맞춤, 트레이 나사 x 134 / 392 M3×8 아래에서). 분할선 207 의 바닥 이음 보스가 트레이 바닥(z −64 − 1.6)보다 아래에 있어야 한다 — 안 되면 그 이음의 바닥 나사를 옆으로 옮긴다.
5. FC 판 기둥 `fc_columns(g)` (x 447 / 525, y ±20, 합친 조각 바닥). 내부는 REV2 G 그대로 단순하게(격벽 ≤ 2, 트레이·레일 최소).
6. 방화벽: `firewall_pattern(g)` — 반경 M3×8 4개(외피 → 방화벽 인서트), 가운데 Ø14 구멍, **모터 마운트 패턴 [확인 필요] → Ø56 꽉 찬 패드만**, 마운트 ↔ 방화벽 공기 틈 ≥ 5 (스페이서는 구입품).
7. 동체 분할면 이음(fus_common joint_body)은 머리가 **분할면 안쪽 카운터보어**에 있어 C2(겉면에서 일직선) 위반 가능 — rev3 에서 겹침 혀 + 겉면 나사(옆면 또는 아랫면)로 바꾸거나, 드라이버 경로 ≥ 80 mm 가 동체 안에서 확보됨을 driver_path_check 로 보일 것 (감사 v2, cad_rev3_spec 3-A).
8. 합격: C1~C10, 무게 ≤ 320 g, 합친 조각 1개(조각 의심 FAIL 없음: 부피·크기 정상 — 감사 v2 CAD N2), OML 돌출 ≤ 0.3.

### 4-3. 노드 (`parts_nodes.py`, 노드 담당)
1. 노드 면 y = `iface_wing_node.node_face_y(g)` 443 / `node_in_y(g)` 287, 혀 x = `tongue_x(g)`, 블록 x 451–579 (`g.K.node`).
2. 소켓: 중앙 Ø25.2 (75), 바깥 Ø18.2 (75), 뒤 튜브 Ø10.2 (40). 붐 클램프 Ø25 위아래 반쪽, 클램프 나사 M3×20 수직.
3. **경량: `light` 방식** (벽 1.2 + 채움 15 %, 소켓 벽 3, 보스·패드 100 %). rev2 블록 187 g → 75 g 이하/개.
4. 스파·붐 회전 고정 핀은 [확인 필요 B1: 관통 인서트 예외] — 결정 전에는 **자리만 비워 두고**(PLA 두께 9.2 확보) 구멍은 내지 않는다.
5. 리프트 모터 마운트 = 구입품 참조(`bought_lift_mount_M1..4`), x = `g.lift.xf`(−29) / `xr`(1001), MN501-S 바닥 PCD [확인 필요].
6. 합격: C1~C10, 무게 ≤ 150 g (블록 2 + 캡 4).

### 4-4. 꼬리 (`parts_tail.py`, 꼬리 담당)
1. 모양은 목업 `TailQ`(design/shape/mockup/mockup.py) 그대로, 치수는 `iface_tail.dims(g)` (목업 b 2000 값이 아니라 geom 값).
2. 조각: 핀 + 굽힘 + 포드 L/R (`fin_piece_box` ≤ 240), 수평판 3 (`stab_cuts`), 승강타 3, 방향타 2, 붐 플러그 2.
3. 이음: 수평판 ↔ 굽힘, 수평판 조각끼리 = 겹침 혀 x 1308 / 1356 + M3×8 아랫면 (`stab_lap_sites`). 포드 ↔ 붐 = M3×12 2개 아랫면 (`pod_screws`) → 붐 벽 Ø3.5 드릴 → 플러그 인서트(막힌 구멍).
4. 수평판 봉 Ø10 (x 1326) 굽힘 소켓 30, 핀 스파 Ø8 (x 1326) 포드 소켓 25.
5. 조종면: 승강타 힌지 x 1374 (0.70 c_h), 방향타 힌지 x 1362 (0.40 c_h), z 85–224, 틈 1.2 / 2.0, 혼 홈 `iface_ctrl`, 서보 `servo_sites(g)` (승강타 1 = 수평판 가운데, 방향타 = 핀 뿌리), 서보 9~13 g 슬림 [확인 필요].
6. 경량: 수평판·핀 = `shell`, 조종면 = `vase`, 포드·플러그 = `light`. 자체 modifier 코드(`__mod100.stl`)는 cadlib 공용 방식으로 옮기기 전까지 유지.
7. 합격: C1~C10, 무게 ≤ 200 g, 핀 뿌리 LE ↔ 뒤 디스크 ≥ 0.15R (35.4 ≥ 34.3), 굽힘 면 연속(직각 T 없음).

### 4-5. 소품 (`parts_small.py`, 소품 담당)
1. **PLA 착륙장치 아치 2개** (track 370, 높이 80, x 370 / 600 — `g.fus.gear`), 속 빈 I·상자 단면, `light` (벽 1.6 + 채움 25 %), 동체 바닥 보스에 M3×12 (아래에서 위로). 착지 4g × 1.5 하중(`g.struct.FfootU`) 손계산을 보고서에.
2. 혼: `iface_ctrl.HORN_RECESS` 에 맞는 PLA 혼, 링크 구멍 3개 (6 / 9 / 12), M3×8.
3. 합격: C1~C10, 무게 ≤ 210 g.

### 4-6. 통합 담당 (이 리비전에서 한 것 · 남은 것)
- 한 것: computeDesign rev3 기본값, SHAPE.md v3 + draw_shape v3, geom_2050.json, `iface_split/fillet/tail/ctrl.py`, `iface_wing_node/fus` geom 계산화, `fus_common` rev3 블록, cadlib rev3 규칙(무게 예산·경량 방식·보스 8.2), build_all 기본값·예산 줄, 이 파일.
- 남은 것: `fus_common.cut` 묶기(감사 cad-2), export_part 의 geom_sha·src_sha 기록(감사 v2 CAD N1), cadlib 공용 modifier 내보내기(감사 P2), slice_check Bambu CLI.

## 5. 점검 도구 (CAD 점검 도구 담당에게 요청)
- `tools/mass_cg.py`: geom_1800.json 고정 경로 → `geom.load()` 로 (geom_1800/2000 은 rev3 에서 지웠다), `cadlib.budget_report()` 로 모듈별 예산 판정 추가.
- `tools/screw_audit.py`: 포드 나사(붐 벽 관통 + 플러그 인서트) 를 정상으로 인식.
- verify: 스모크에 b 2050 을 넣었다(통합 담당, tools/verify.py).

## 6. 빌드 시간 규칙 (C9 자세히)
- 구멍·홈 도구는 목록에 모았다가 한 번에 뺀다. 결과가 이상할 때만 하나씩 다시(fus_common.cut 방식은 대체 경로로만).
- 로프트: 단면 수는 모양이 유지되는 최소(목업: 동체 79, 포드 64, 꼬리 160 점/단면). 같은 단면을 여러 번 만들지 말고 캐시.
- 필렛은 BRep fillet 대신 2D 단면 닫기(shapely buffer) + 로프트. BRep fillet 은 단순 모서리에만.
- 모듈마다 `t_build_s` 를 manifest meta 에 기록. 10 분을 넘으면 보고서에 원인.

## 7. 감사 v2 높음 항목 중 rev3 CAD 에 걸리는 것 (`design/research/audit/method_audit.md`, `design/research/rev3_prep/cad_rev3_spec.md`)

| ID | 내용 | rev3 처리 |
|---|---|---|
| CAD N3 | iface 상수가 geom 을 복사해 어긋남 | **고침**: iface_wing_node/fus 가 geom 에서 계산, 새 iface 도 모두 함수 |
| 구조 N1 | 무게 기준이 3.3/4.4/5.15 로 갈라짐 | **고침**: computeDesign·geom·limits 모두 8.1 kg |
| 구조 S5 | 바깥 스파 여유가 무게에 따라 사라짐 | **고침**: 바깥 스파 한 단계 위 Ø18 (235 MPa / 허용 350) |
| 출력 P2 / N9 | 인서트 보스·혀·패드가 속 빈 채 출력 | C4: 보스 Ø8.2, 채움 100 % (modifier) — 공용 내보내기는 통합 담당 남은 일 |
| 출력 P3 | 출력물 무게 초과, 노드블록 무거움 | 2장 예산, `LIGHT_RULES`, 노드 ≤ 150 g |
| CAD N1 | manifest 에 다른 시점 파트 섞임 | 전체 빌드 후 옛 파트 정리(`out/_old/`), 리뷰 때 STALE 0 |
| CAD N2 | 합친 조각이 조각으로 나와도 못 잡음 | 동체 합격 8번, verify 조각 의심 FAIL |
| 구조 S3 / S4 | 붐·스파 회전 고정 | [확인 필요 B1] — 노드 4-3 의 4번 (자리만) |
| cad-10 | 슬라이서로 무게 검사 안 함 | 예산 판정은 추정, 대표 3파트 슬라이스는 통합 담당 남은 일 |
| 진행 P2 | 리비전 중 설계 입력이 바뀜 | `tools/rev_freeze.py save rev3` — geom 입력·computeDesign·이 파일 해시 고정 |
| VTOL V-1 | 모터 상수 파일마다 다름 | computeDesign LIFT_MOTORS/PUSH_MOTORS 하나 (CAD 는 geom 만 읽음) |

## 8. 막는 [확인 필요] (값이 오기 전에는 그 부분 CAD 를 만들지 않는다)
| # | 값 | 막는 것 |
|---|---|---|
| B1 | 스파·붐 핀용 관통 인서트 예외 | 노드 핀 구멍 (자리만) |
| B5 | MN501-S 바닥 PCD, 구입 마운트 치수 | 리프트 마운트 참조 외형 |
| B9 | AT3520 마운트 볼트 패턴 | 방화벽 구멍 (패드만) |
| B10 | 배터리 실측 치수 | 해치 길이·트레이 (지금 215 추정으로 진행, 값만 바뀜) |
| B11 | 서보 모델 | 서보 자리 (등급 상자로 진행, 값만 바뀜) |
