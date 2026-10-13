# CAD rev3 구현 스펙 (초안) — CHANGE_REQUESTS 1~6 + method_audit 반영

작성 2026-10-04 · 조사/스펙 담당 초안 (CAD 파일은 읽기만 했고 고치지 않았음) · 사용자 확인 전에는 구현하지 않는다.
기준: `design/REQUIREMENTS.md`(rev 2026-10-04) > `DECISIONS.md` > `computeDesign`(geom_1800.json, 2026-10-04 20:09 생성) > CAD 산출물.
근거 파일: `design/CHANGE_REQUESTS.md`, `design/research/audit/method_audit.md`·`structure.md`·`printing.md`·`fixes_calculator.md`,
`design/cad/{cadlib,geom,fus_common,iface_wing_node,iface_wing_fus,parts_nodes,parts_fus_shell,parts_wing,parts_tail}.py`, `design/cad/out/*.json`.

> 숫자 표기: geom_1800.json(b = 1800)에서 읽은 값은 그대로, 내가 손으로 계산한 값·경험값은 **추정**으로 표시했다.
> `out/*.json` 점검 결과는 모두 rev2 작업 도중 값(manifest 20:30보다 오래되었거나 일부 모듈만 다시 빌드됨) = **STALE**. 수치 비교용으로만 썼다.

---

## 0. rev3를 시작하기 전 조건 (rev2 마감 점검)

rev3는 rev2 기준선 커밋·태그(`cad-rev2`) 뒤에 시작한다(CLAUDE.md 3·6). 읽으면서 찾은 **rev2 단계에서 먼저 고쳐야 할 결함**:

| # | 발견 | 근거 | 영향 |
|---|---|---|---|
| P1 | `iface_wing_node.TONGUE_X = (562, 604)` 고정값이 현재 형상과 안 맞음. geom_1800은 앞전 x 670, 스파 x 728.75, 뒤 스파 x 811. `parts_nodes.tongue_x(g)`는 752 / 794를 씀 | `iface_wing_node.py` 34행, `iface_wing_fus.py` 41행, `parts_wing.py` 179~192행 | 날개·센터바디 혀가 날개 앞전 앞(x 562)에 생김 → 노드블록과 짝이 안 맞음. **iface에 `tongue_x(g)` 함수로 바꾸는 일은 통합 담당** |
| P2 | `geom.py DEFAULT_INPUTS`가 `mVtol 3.3, mPlane 2.3, Vs 10.1`. computeDesign 기본값은 `mVtol 4.4, mPlane 3.6, chord 235 고정` | `geom.py` 31행, `airframe_design.html` 271행, geom_1800.json `inputs` | mass_cg가 설계 무게를 3300 g으로 비교함, 검사표 빨강 "입력 3.3 / 추정 4.84 kg" |
| P3 | 꼬리 CAD가 옛 형상: manifest의 `tail_fin_R` x 1216~1327, `tail_stab_R` x 1235~1370. geom_1800은 `xFinLE 1430 ~ xFinTE 1580`, `xs 1450` | `out/manifest.json`, geom_1800 `G.tail` | 뒤 리프트 프롭(x 1211, z 110, R 190.5) 원판이 핀(z 62~240)을 지나감 → **프롭이 핀에 닿음**. 꼬리 재빌드 필요 |
| P4 | `fus_shell_centre` 추정 질량 0.3 g, STL 88 KB | manifest | 센터바디 솔리드가 깨졌거나 부피 계산 실패 (OCC 부피 오차, audit CAD 4) |
| P5 | `driver_path_check.json`이 나사 8개만 검사함(노드 캡만). screw_audit는 88개를 봄 | `out/driver_path_check.json` `n_screws 8` | 드라이버 경로 합격이 사실상 확인되지 않음 |
| P6 | manifest에 옛 파트가 남아 있음: `_selftest_block`(PETG), `fus_saddle_fc`, `fus_bat_tray`, `fus_gear_mount_455/645`, `fus_gear_wedge_645`, `fus_shell_s3`(15:05), LW 재료 동체 외피 | manifest 시각 | mass_cg 출력물 합계·재료 경고가 틀림 (항목 3에서 정리) |
| P7 | `cadlib.INSERT_WALL = 1.6` → 보스 Ø7.4. REQUIREMENTS는 보스 외경 ≥ 8 mm | `cadlib.py` 42~43행 | 요구사항 위반 (항목 2에서 고침) |

rev2 마감 합격선(제안): screw_audit 위반 0, driver_path 검사 나사 수 = screw_audit 나사 수, 막힘 0, 위 P1~P4 해결, `verify.py` PASS(STALE 없음).

---

## 1. 항목별 스펙

### 항목 1 — 구조 하중 경로

**목표**: 날개 비틀림과 붐 회전을 PLA 외피·마찰이 아니라 카본과 핀으로 받는다. computeDesign 검사표 g3의 4개 행(외측 소켓, 중앙 스파 회전 고정, 노드 비틀림각, 붐 회전 방지)과 CAD가 같은 값을 쓴다.

geom_1800에 이미 들어 있는 값(통합 담당이 CAD로 흘려보낼 것):

| 값 | geom 키 | 현재 값 |
|---|---|---|
| 외측 스파 | `G.spar.outer` / `K.node.dO, bO` | Ø12/10 롤랩, 구멍 Ø12.3 |
| 외측 소켓 삽입 | `G.spar.insO` / `K.node.insO` | 50 mm (지압 3.9 MPa ≤ 15) |
| 중앙 스파 | `G.spar.centre` | Ø16/14, 소켓 `insC` 48 |
| 뒤 스파 | `G.spar.rearT`, `rearRod` / `K.node.dR, bR` | **튜브 Ø8/6**(봉 Ø4에서 바뀜), 구멍 Ø8.2 |
| 중앙 스파 회전 고정 | `G.struct.nPinC, FpinE, LbPin` | 소켓마다 반경 M3 핀 2개, 핀 1개 262 N, PLA 보스 길이 ≥ 6 |
| 노드 비틀림각 | `G.struct.thetaN` | 0.45° (≤ 0.5°) |
| 붐 회전 고정 | `G.struct.nThru, Fbb, sigBrCF, sigBrPLA` | 클램프마다 1개, 124 N, 카본 지압 41 MPa, PLA 11.8 MPa |
| 노드 클램프 | `K.node.clampX, cL, Ro, eT` | x 728.75 / 811, 길이 28, Ro 16.6 |

#### 1-A. 중앙 스파 회전 고정 (노드블록)
- **문제**: computeDesign은 "반경 M3 핀"이라고만 하고, REQUIREMENTS는 나사 길이 8/12/20만, 인서트는 막힌 구멍, 나사는 겉면에서 곧게라고 정한다. 스파를 지나는 **관통 볼트는 M3×20으로 닿지 않는다**(노드 아랫면 z 62.2 → 윗면 94.7, 두께 32.5 mm. 머리 자리 3.2 + 스파 Ø16 + 인서트 6.7이면 25 mm 이상 필요, **추정**).
- **제안 형상 "나사 끝 핀"**: 겉면 카운터보어 Ø6×3.2 → 바로 밑에 인서트 구멍 Ø4.2(인서트 5.7) → 나사 M3×12 끝이 스파 벽(1 mm)에 뚫은 Ø3.3 구멍에 들어가 핀 역할. 핀은 카본 벽 지압으로 하중을 받음(computeDesign `Fpin1/(150·3·tC)`와 같은 가정).
  - 필요한 PLA 두께 = 3.2 + 5.7 + 0.3 = **9.2 mm**(겉면 → 스파 구멍).
  - 중앙 스파(구멍 Ø16.2, z 78.5): 아랫면에서 들어가고, 스파 축에서 앞쪽으로 4 mm 옮긴 x = 724.75에서 두께 약 9.4 mm(**추정**, prof 값으로 계산). 축 바로 아래(x 728.75)는 8.3 mm라 부족.
  - y 위치: 붐 안장 띠(y 300 ± 23.6 = 276.4~323.6) 바깥, 소켓 안쪽 → **y 256, 270** (오른쪽, 왼쪽은 거울). 소켓 범위 y 248~296.
  - 나사 축 = 그 자리 아랫면 안쪽 법선(거의 +z), 머리 아랫면, `head_surface="lower"`, `screw_len=12`.
  - 인서트 구멍은 스파 구멍까지 뚫림 → **REQUIREMENTS "막힌 구멍 6.7" 예외가 필요 [확인 필요: 사용자 결정]**. 안 되면 대안은 4번째 나사 길이(관통 볼트 + 너트 없는 인서트, M3×30급) — 역시 요구사항 변경.
- **센터바디는 핀을 넣지 않는 안을 권함**: 센터바디 스텁(y ±65~104)은 굽힘 모멘트가 뿌리 값(극한 43.7 N·m, σ 263 MPa)에 가까워서, 스파 벽에 Ø3.3 구멍을 내면 응력집중(Kt 약 2.5~3, **추정**)으로 허용 350 MPa를 넘는다. 비틀림은 주스파 Ø16 + 뒤 튜브 Ø8/6이 센터바디 슬리브를 끊김 없이 지나가는 **두 튜브 짝힘**(간격 `sRib` 82 mm)으로 넘긴다. → computeDesign의 "노드 소켓·센터바디마다 핀" 문구와 `thetaN` 계산을 "핀은 노드만, 센터바디는 짝힘"으로 다시 확인할 것 (**통합 담당 / [확인 필요]**).
- 노드 소켓 핀 자리의 굽힘: 노드 쪽 중앙 스파 모멘트 약 Mjoin 19.4 N·m → σ 117 MPa × Kt 2.5 ≈ 290 MPa < 350(**추정**, 여유 작음). computeDesign에 "핀 구멍 순단면·Kt" 검사 줄을 추가 요청.

#### 1-B. 외측 스파 Ø12/10 + 소켓 50 mm (노드블록 · 외측 패널 OR1/OL1)
- 노드 바깥 소켓: 구멍 Ø12.3, 깊이 `insO` 50(y 302~352), 웨브 y 296~302 (geom `web0/web1`). 소켓 바닥 쪽에 **"소켓 끝 플러그"** 표시(구입 카본/알루미늄 봉 조각, 참조 형상만, 무게 기록).
- 외측 스파 회전 고정 핀 2개: 안장 띠(y ≤ 323.6)와 겹치는 아랫면은 못 씀 → **윗면에서** 들어감. 윗면 z 94.7 ↔ 스파 구멍 위 끝 84.65 → 두께 약 10 mm ≥ 9.2 (**추정**). 위치 y 306, 316(소켓 안쪽 끝 25 % 구간, computeDesign 1281행 "접합면 근처 구멍 금지"와 맞음), x 724.75. `head_surface="upper"`, M3×12. REQUIREMENTS는 윗면 나사를 금지하지 않음(REV2 A는 "아랫면·옆면 선호").
- 외측 패널 OR1/OL1: 스파 구멍 Ø12.3(지금 코드는 `S.outer.D` 사용 → geom 재생성으로 자동 반영). 두께 여유 `fitEnd` 28.8 mm.
- 뒤 튜브 Ø8/6: 노드 안·바깥 소켓 Ø8.2, 깊이 `insR` 40; 센터바디 슬리브 `Dr + BORE_CLR + 2·SLEEVE`; C1/C3·OR/OL 패널 통과 구멍 Ø8.2. 뒤 튜브는 짝힘(상하 전단)만 받으므로 **회전 핀 불필요**, 축 방향은 노드블록 사이에 갇힘.
- 혀(P1)와의 간섭: 혀 x 794 ± 6.5 (787.5~800.5) ↔ 뒤 튜브 구멍 806.9~815.1 → 간격 6.4 mm OK. 배선 통로 x 769.9 Ø11 ↔ 혀 752/794 OK.

#### 1-C. 붐 회전 방지
- computeDesign은 "관통 M3 + 크러시 슬리브"를 가정하지만, 붐 Ø25 + 캡 + 안장을 지나는 볼트는 약 38 mm 이상 → **M3×20 규칙과 충돌** (**[확인 필요: 사용자 결정]**).
- **제안 "귀 옆면 핀"**: 클램프 귀(ear, y = 300 ± 23.6, 분할면 z 47.5 위)의 **바깥 옆면에서 수평 −y 방향**으로 M3×12. 카운터보어 → 인서트 → 나사 끝이 붐 벽 Ø3.3 구멍에 들어감.
  - 위치: x = clampX + 9 (737.75, 820), z = 붐 축 + 6 (53.5). 붐 겉면까지 PLA 두께 = 23.6 − √(12.65² − 6²) ≈ 12.5 mm ≥ 9.2 (**추정**).
  - 귀 인서트(x = clampX, Ø4.2 + 챔퍼 → 반지름 3.1)와 카운터보어(반지름 3) 사이 벽 = 9 − 6.1 = 2.9 mm, 클램프 끝까지 14 − 9 − 3 = 2 mm → **빠듯함**. 통합 담당에게 `cL` 28 → 34 요청(끝 여유 5 mm).
  - 드라이버 경로: +y 바깥쪽, z 53.5 ± 3 < 날개 아랫면 62 → 80 mm 빈 공간(**추정**, driver_path_check로 확인).
  - 붐 구멍 Kt: 붐 σ 56 MPa × Kt 3 ≈ 168 MPa(**추정**). computeDesign 붐 허용 150과 비교하면 넘음 → 붐 굽힘 중립축 근처(z = 축 ± 6이면 거의 중립축)라 실제 집중은 작음. 그래도 **computeDesign에 핀 구멍 검사 추가 요청**.
- 모터 마운트 위치 기준선(페인트 마커)은 조립 설명서 담당 몫.

#### 1-D. 파일·소유
| 변경 | 파일 | 소유 |
|---|---|---|
| 핀 자리 공용 함수 `spar_pin_sites(g)`, `boom_pin_sites(g)`, `pin_cut()`, `pin_hw()` (카운터보어 + 관통 인서트 + 카본 Ø3.3 드릴 표시) | 새 `design/cad/iface_pins.py` | 통합 담당 |
| `tongue_x(g)`, `node_face_y(g)` 함수화 (P1) | `iface_wing_node.py`, `iface_wing_fus.py` | 통합 담당 |
| `cL` 34, 핀 구멍 Kt 검사, "센터바디 핀 없음 + 짝힘" 반영 | `airframe_design.html` computeDesign → `geom_*.json` | 통합 담당 |
| 노드 핀 4개(중앙 2 아랫면, 외측 2 윗면) + 붐 핀 2개, 뒤 튜브 Ø8.2, 외측 Ø12.3/50 | `parts_nodes.py` | 노드 담당 |
| 뒤 튜브 슬리브 Ø8.2, 센터바디 핀 없음 확인 | `parts_fus_shell.py` | 동체 담당 |
| C1/C3/OR/OL 뒤 튜브 구멍 Ø8.2, 외측 스파 Ø12.3, 혀 x 함수 사용 | `parts_wing.py` | 날개 담당 |
| 카본 드릴 위치표(붐·스파) 내보내기 | `build_all.py`(manifest) | 통합 담당 |
| 핀 나사 인식("짝 인서트 같은 파트, 끝이 카본") | `tools/screw_audit.py` | 점검 도구 담당 |

#### 1-E. 합격 기준
- computeDesign 검사표 g3 4줄 모두 초록, `thetaN ≤ 0.5°` (센터바디 핀 없는 계산으로).
- 노드블록 hw 기록: `screw` 6개/블록(M3×12, 핀), `insert` 6개, 각 인서트 `insert_wall_ok(wall=2.0)` 참.
- screw_audit: 핀 나사가 위반 0(길이 12, 머리 면 기록, 짝 인서트를 같은 파트에서 찾음).
- driver_path_check: 핀 나사 6×2 = 12개 모두 `ok`, 머리 돌출 0.
- 조립 간섭(build_all assembly_report): 핀 나사 축 ↔ 혀·배선 통로·붐 마운트 간섭 0.
- 시편(항목 4)으로 핀이 지압 262 N(중앙)·124 N(붐)에서 헐거워지지 않는지 확인 — **실측 전에는 "추정 합격"**.

---

### 항목 2 — 인서트 보스가 속 빈 채로 출력되지 않게

**원인**: 외피는 1줄 벽 + 채움 0 %로 뽑는데, 그 설정이면 Ø8 보스가 바깥 1줄 + 구멍 둘레 1줄만 나오고 사이가 빔 (printing.md 2번, [3DLabPrint PrusaSlicer 설정](https://3dlabprint.com/faq/prusaslicer/), [InsertGuide 당김 강도](https://insertguide.com/guides/pull-out-strength-heat-set-inserts-3d-printed-parts/)).

**변경**
1. `cadlib.INSERT_WALL` 1.6 → **2.0** (보스 Ø8.2, REQUIREMENTS ≥ 8 충족). `insert_boss()` 기본 지름도 따라감. `insert_wall_ok()` 기본 `wall` = 2.0.
2. **modifier STL 공용화**: 지금 `parts_tail.py`만 `<파트>__mod100.stl`(인서트·나사 축마다 Ø10 원통 ∩ 파트)을 내보냄(943~977행). 이것을 `cadlib.export_modifier(name, shape, hw, orientation, extra=[])`로 옮기고, `cadlib.export_part()`가 hw에 insert/screw가 있으면 자동으로 함께 내보내게 함. manifest `meta.modifiers = [{stl, infill: 100, perimeters: 3, vol_cm3}]`, `modifier_extra_g`를 무게에 더함.
   - 원통 지름 = 보스 8.2 + 2 × 0.9 = **Ø10**, 길이 = 인서트 깊이 + 1.5 / 나사는 카운터보어 + 통과 길이 + 0.5.
   - 슬라이서 쪽: PrusaSlicer·Bambu Studio·OrcaSlicer 모두 "modifier"(부품 일부에만 다른 설정)를 지원 ([Prusa 도움말 Modifiers](https://help.prusa3d.com/article/modifiers_1767), [Prusa modifier mesh 튜토리얼](https://blog.prusa3d.com/model-with-prusaslicer-modifier-meshes-tutorial_30438/)). 3MF로 묶는 자동화는 슬라이서마다 설정 파일 형식이 달라서 2단계로 미룸.
   - 보조 수단: 슬라이서의 **solid infill threshold area** 50~70 mm² (보스 고리 단면 약 36 mm²가 자동으로 꽉 참) ([Prusa 채움 도움말](https://help.prusa3d.com/article/infill_42), 버전별 버그 [PrusaSlicer #11056](https://github.com/prusa3d/PrusaSlicer/issues/11056)). 프린터 입력이 `x1c`(Bambu)라 슬라이서는 **[확인 필요: 사용자 — Bambu Studio / OrcaSlicer / PrusaSlicer 중 무엇]**. CAD 작업을 막지는 않음.
3. **구멍 방향별 지름 자리 마련**: `cadlib.INSERT_D_V`(축이 출력 Z와 평행), `INSERT_D_H`(수평) 두 상수, 지금은 둘 다 4.2. `insert_hole(..., print_dir=)`가 출력 방향을 받으면 고름. 값은 항목 4 시편 결과로 정함 ([CNC Kitchen 인서트 구멍 시험](https://www.cnckitchen.com/blog/are-our-heat-set-insert-datasheets-wrong): CAD 4.2 → 실제 약 4.0, 4.3 넘으면 강도 급감).
4. 1-A·1-C의 "관통 인서트"(스파·붐까지 뚫린 구멍)는 `insert_hole(..., blind=False)`로 따로 표시 → screw_audit가 예외로 인식.

**파일·소유**: `cadlib.py`(통합 담당) → 그다음 모든 `parts_*.py`는 자동 반영(각 모듈 담당이 `parts_tail.py`의 자체 modifier 코드를 지움 — 꼬리 담당).
**점검·합격**
- 모든 파트: hw의 insert마다 `insert_wall_ok(wall=2.0)` 참 (지금 노드만 검사 → `build_all`의 공통 점검으로 올림, 통합 담당).
- insert/screw가 있는 파트는 100 % `__mod100.stl`이 있고 manifest에 연결됨 (build_all 점검).
- 시편(항목 4-a) 단면을 잘라 보스가 꽉 찼는지 눈으로 확인 — 사람 확인 항목.

---

### 항목 3 — 동체 구멍 한 번에 빼기, 입력 해시, 오래된 산출물 정리

#### 3-A. `fus_common.cut` 묶기
- 지금: 도구마다 `a.cut(b)` + `a.volume` 두 번 + `is_valid` (51~73행). 감사 측정 6.30 s → 묶으면 0.47 s ([OCCT 다중 컷 성능](https://occt3d.com/dev/content/performance-improvement-when-using-multiple-cut-boolean-operation-same-solid/index.html)).
- 변경: `r = a.cut(*tools)` 한 번 → `r.is_valid`와 부피 감소를 한 번 검사 → 실패하면 지금의 하나씩 빼기 + 퍼지 재시도로 되돌아감(fallback). 중간 단계에서 `clean()` 생략 옵션(SkipClean), 파트 마지막에 `clean()` 한 번.
- 파일·소유: `fus_common.py` — **통합 담당만**. `parts_fus_*.py` 호출부는 바뀌지 않음.
- 합격: 동체 모든 파트의 부피 차이 < 0.1 %, `is_valid` 동일, `CUT_WARN` 개수 같거나 적음, 동체 빌드 시간 기록(이전/이후).

#### 3-B. 산출물 입력 해시
- `build_all.py`가 manifest 맨 위에 `_build = {time, geom_json, geom_md5, inputs, src_md5: {cadlib.py, geom.py, iface_*.py, fus_common.py, parts_*.py}}`를 씀.
- `cadlib.export_part()`가 파트마다 `src_hash = md5(모듈 파일 + cadlib + 쓰는 iface + geom_md5)` 기록.
- 점검 도구 3종(`screw_audit`, `driver_path_check`, `mass_cg`)은 읽은 manifest의 `_build.geom_md5`와 자기 결과 시각을 결과 JSON에 적음 → `tools/verify.py`가 다르면 STALE.
- 파일·소유: `build_all.py`, `cadlib.py`, `tools/verify.py`(통합 담당) / `design/cad/tools/*.py`(점검 도구 담당).
- 합격: geom 입력 하나(예: `cL`)를 바꾸고 `verify.py`를 돌리면 CAD 결과가 STALE로 나옴; 다시 빌드하면 PASS.

#### 3-C. 오래된 산출물 정리
- `build_all.py`(전체 빌드 때만): 이번 빌드에서 만들지 않은 manifest 항목·`out/stl/*.stl`·`out/step/*.step`을 `out/_old/<날짜>/`로 옮김(삭제 대신 이동). 대상 예: P6 목록.
- 문서 쪽 낡은 내용(README의 LW-PLA 문구)은 통합 담당이 `design/cad/README.md`에서 고침.
- 합격: manifest에 `material != "PLA"` 출력물 0개(카본·구입품 제외), `mass_cg.warnings`에 "LW" 0개, `mass_cg.stale_candidates` 빈 목록.

---

### 항목 4 — 시편 STL 세트

원칙: **실제 파트 형상을 상자로 잘라서** 만든다(따로 그리지 않음 → 본 파트와 치수가 같음). 새 모듈 `design/cad/parts_coupons.py`가 각 모듈의 `build()` 결과를 받아 `intersect(box)`. manifest에 `kind: "coupon"`으로 넣고 mass_cg 합계에서 뺌. 출력 위치 `out/stl/coupon_*.stl`.

| 시편 | 만드는 법 | 크기(추정) | 확인할 것 |
|---|---|---|---|
| a. 인서트 보스 | 따로 만든 판(유일한 예외): 세로 구멍 Ø4.0/4.1/4.2/4.3/4.4 + 같은 지름의 가로 구멍(눕혀 출력), 보스 Ø8.2, modifier 있음/없음 두 벌 | 80×30×15 | 압입 후 인발 느낌, 단면이 꽉 찼는지, 방향별 지름 → `INSERT_D_V/H` 결정 |
| b. 날개 이음부 | 센터바디 스텁 끝(y 104.2) ± 25 mm, 전체 시위의 혀 구간(x 740~810) ∩ 센터바디 / C3 두 조각 | 2 × 약 70×50×35 | M3×8 체결, 겹침 유격, 비틀림 손 시험 |
| c. 붐 연결 블록 | 노드블록 `x clampX ± 20` × 전체 y 폭 ∩ 노드블록 + 캡 1개, 중앙 스파 핀 1개·붐 핀 1개 포함 | 약 40×104×65 | Ø25 붐·Ø16 스파 끼움, 핀 나사 끝이 Ø3.3 구멍에 맞는지, 클램프 조임 |
| d. 꼬리 이음부 | `tail_joint_R` 앞 40 mm ∩ + `tail_boom_plug_R` + 핀 뿌리 30 mm | 약 60×40×70 | 붐 끝 플러그 끼움, 핀 각도 |
| e. (선택) 외측 소켓 | 노드 바깥면 y 342~352 + OR1 뿌리 y 342.5~380 | 약 120×50×35 | Ø12 소켓 50 mm, 혀 이음 |

- 파일·소유: `parts_coupons.py`(새 파일). 다른 모듈의 `build()`를 읽기만 하므로 **통합 담당 또는 새 "시편 담당"** 한 명. `build_all.py`에 단계 추가(통합 담당).
- 합격: 시편 5종 STL이 manifest에 있고, 각 시편이 원래 파트와 같은 hw 기록(나사·인서트 위치)을 가짐, 240 mm 이내, 유효한 닫힌 솔리드. 출력·측정 결과는 `design/research/rev3_prep/` 또는 시험 기록 파일에 사람이 적음.

---

### 항목 5 — 출력물 무게 1.4~1.6 kg

**현재(STALE, 추정)**: rev2 도중 manifest 합계 2265 g(일부 LW) → 전부 PLA로 환산하면 약 2.2~2.5 kg. computeDesign 추정 1711 g(b 1800, ×1.11 보정 포함). 목표 1400~1600 g.

**제안 예산표 (합 약 1520 g, 추정)**
| 묶음 | rev2 값(PLA 환산, 추정) | rev3 예산 | 수단 | 소유 |
|---|---|---|---|---|
| 날개 패널 8개 + 보조익 4개 + 덮개 | 약 950 g | **700 g** | 외피 0.42 단일벽 유지, 리브 간격 `sRib` 82 유지·리브에 경량 구멍(지름 ≤ 리브 높이 60 %), 패드·혀 둘레만 modifier. 보조익 46 → 25 g(단일벽 + 힌지 띠만 modifier) | 날개 담당 |
| 노드블록 2 + 캡 4 | 391 g | **180 g** | "solid 채움" → 1.2 mm 벽 셸 + 3 mm 판 리브(geom `tSk 1.2, tPl 3`) + 소켓 튜브 벽 3 + 인서트 패드. 블록당 187 → 80 g (printing.md 5번 권장 60~80 g 절감과 같은 방향) | 노드 담당 |
| 꼬리 | 364 g | **230 g** | 수평·수직 꼬리 "solid" → 0.42 단일벽 + 리브(날개와 같은 방식), 조인트·플러그는 2줄 벽 + 10 % 유지 | 꼬리 담당 |
| 동체(센터바디·외피·해치·방화벽·바닥) | 약 480 g(옛 파트 빼고) | **380 g** | 옛 파트 삭제(항목 3-C), 외피 평균 0.42 × 1.4 유지, 센터바디 필렛 속 이중벽 제거 | 동체 담당 |
| 착륙장치·소품 | 26 g | **30 g** | 유지 | 소품 담당 |

- 무게 계산은 부피 × 1.24 × 채움률 공식이라 슬라이서와 ±15 % 다를 수 있음(mass_cg `assumptions`). **대표 3개 파트(날개 OR2, 노드블록, 꼬리 수평판)를 슬라이서로 한 번 잘라 보정 계수를 정함** — 감사 5순위. 슬라이서 CLI 자동화는 2단계.
- 무게를 줄이다 강도가 떨어지면 안 되는 곳: 혀·패드·인서트 보스(항목 2 modifier), 스파 소켓 벽(≥ 3 mm), 핀 자리 PLA 두께 9.2 mm.

**점검·합격**
- `mass_cg.py`: 출력물 합계 **1400~1600 g**, 재료 PLA만, `printed_by_material_g`에 LW 0. → mass_cg에 "출력물 목표 범위" 판정과 묶음별 예산 비교를 추가해 달라고 점검 도구 담당에게 요청(지금은 판정이 없음).
- CG: `target.x_range` 540.3~573.2 안, 배터리가 베이 안(`battery.fits_target` 참). rev2 값은 뒤로 12 mm 벗어남 → 꼬리 −134 g이 CG를 앞으로 약 25 mm 옮김(**추정**: 134 g × (1295 − 551) / 4400 g ≈ 23 mm).
- 전체 무게: `design_mVtol_g` 4400과 비교(P2 해결 후). computeDesign 추정 5.15 kg이라 4.4 kg은 아직 안 닫힘(fixes_calculator "남은 문제 1") — CAD만으로 해결되는 문제가 아님을 보고서에 명시.
- 출력물 질량 동결 조건: 질량 ≤ 예산 × 1.05 (method_audit 진행 P11).

---

### 항목 6 — 리프트 모터 MakeFlyEasy M5015 ×4 (합계 13 kg)

**확정된 것**: 모델명 M5015, 최대추력 모터당 3.25 kgf (REQUIREMENTS).
**확정 안 된 것** (fixes_calculator 근거 + 이번 조사):

| 값 | 지금 CAD/geom 값 | 근거·상태 |
|---|---|---|
| KV · 셀 수 | 220 · 12S | MFE Fighter VTOL 리프트 구성에서 가져온 가정 ([3DXR MFE Fighter](https://www.3dxr.co.uk/fixed-wing-c27/fixed-wing-kits-c105/make-fly-easy-mfe-fighter-2430mm-wingspan-vtol-p4609), [MFE 12S 40A ESC](https://www.makeflyeasy.com/index.php/mfe-12s-40a%E7%94%B5%E8%B0%83/)) — **[확인 필요: 모터 라벨]** |
| 무게 · 외형 | 225 g, Ø56 × 36 | 같은 5015급 MAD 값 ([MAD 5015 IPE V3](https://mad-motor.com/products/mad-components-5015-ipe-v3)) — **[확인 필요: 저울]** |
| 모터 바닥 나사 패턴 | `K.mot.pat` = "Ø30 원 위 4개 십자 (M3) · 40xx급" | 5015급 일반값은 **Ø25 원 위 M3 ×4** (MAD 5015 사양, 추정) → geom 값이 5015와 다를 가능성 큼 — **[확인 필요: 캘리퍼]** |
| 리프트 프롭 | 15" (geom `lift.inch`) | MFE 구성은 18" (1862). 아래 간격 계산상 18"는 못 씀 — **[확인 필요: 사용자 보유 프롭]** |
| 구입 모터 마운트 | 참조 외형 42×42×3 판 + Ø25 붐 클램프, 18 g (`BOUGHT_MOUNT`) | 붐 Ø25 클램프 + 5015 패턴 제품이 실제 있는지, 치수·무게 — **[확인 필요: 구매품 선택]** |

**프롭 간격 재확인 (geom_1800, 추정 계산)**
| 간격 | 15" (R 190.5) | 18" (R 228.6) |
|---|---|---|
| 좌우 프롭 끝 사이 (붐 600) | 219 mm | 143 mm |
| 앞 프롭 ↔ 동체 옆면(반폭 65) | 44.5 mm | **6.4 mm** |
| 앞 프롭 ↔ 날개 앞전(x 670) | 208.5 mm | 170 mm |
| 뒤 프롭 ↔ 날개 뒷전(x 905) | 115.5 mm | 77 mm |
| 뒤 프롭 ↔ 수직핀 앞전(geom x 1430) | 28.5 mm | **겹침(−9.6 mm)** |
| 뒤 프롭 ↔ 푸셔 원판(8") | 약 114 mm | 약 76 mm |

→ 15" 유지가 맞음. 18"를 쓰려면 붐 간격·꼬리 위치를 바꾸는 요구사항 변경이 필요. 15"에서도 뒤 프롭 ↔ 핀 28.5 mm는 작음(**추정**, 프롭 휨 고려하면 ≥ 0.1 R = 19 mm 정도는 있어야 함 — 경험값, 출처 없음). **P3 꼬리 재빌드 후 assembly_report로 실제 간격을 확인**.

**CAD 변경 (값 확정 뒤에만)**
- `computeDesign` `K.mot.pat`, `lift.motor.mass/D/H` (통합 담당) → geom 재생성.
- `parts_nodes.py BOUGHT_MOUNT` 참조 외형·무게(노드 담당). 출력물에는 영향 없음(마운트 구입품).
- `build_all` 조립 점검에 "프롭 원판 ↔ 출력물·핀·푸셔 간격 ≥ 기준" 추가(통합 담당), 기준값은 사용자 확인.
- 합격: assembly_report 프롭 원판 간섭 0, mass_cg에 모터 실측 무게 반영, 리프트 T/W ≥ 2.0(computeDesign).

---

## 2. 병렬 실행 계획 (OWNERSHIP.md 기준)

```
단계 0 (직렬, 통합 담당 1명)            단계 1 (병렬, 모듈 담당 5명)             단계 2 (직렬/병렬)
───────────────────────────            ───────────────────────────────           ─────────────────────
REV3_REQUIREMENTS.md 작성               날개    parts_wing.py         1B 5         통합: build_all 전체 빌드
computeDesign: cL, Kt 검사,              노드    parts_nodes.py        1A 1B 1C 5 6  점검 도구 담당: 3종 재실행
  센터바디 짝힘, mVtol 4.4               동체    parts_fus_*.py        1B 3C 5       시편 담당: parts_coupons.py (4)
geom.py DEFAULT_INPUTS (P2)             꼬리    parts_tail.py         P3 2 5        리뷰 담당: reviews/rev3_*.md
geom_*.json 재생성                       소품    parts_small.py        5             사용자: 시편 출력·실측
cadlib: INSERT_WALL 2.0,                 점검 도구 tools/*.py          1E 3B 5
  export_modifier, src_hash,               (나사 핀 인식, 목표 판정, 해시)
  INSERT_D_V/H, blind=False
fus_common.cut 묶기 (3A)
iface_wing_node/fus: tongue_x(g) (P1)
iface_pins.py 새로 (1D)
build_all: _build 해시, 정리(3C)
```

- 단계 1의 6개 역할은 **쓰는 파일이 겹치지 않으므로 동시에** 돌릴 수 있음. 같은 역할을 둘 이상 돌리면 git worktree를 따로 씀(OWNERSHIP).
- 단계 1 담당은 공용 파일(cadlib·iface·geom·fus_common·build_all)을 고치지 않는다. 필요하면 보고서로 통합 담당에게.
- 항목 6은 [확인 필요] 값이 풀릴 때까지 **단계 1에서 제외**(노드 담당은 `BOUGHT_MOUNT`를 건드리지 않음). 모터 값이 오면 통합 담당이 geom만 다시 만들고 노드 담당이 참조 외형만 갱신.
- 항목 4(시편)는 단계 1 결과(build 함수)가 필요하므로 단계 2. 단 시편 a(인서트 판)는 cadlib만 필요 → 단계 0 직후 바로 출력 가능 → **실물 시험을 CAD와 동시에 진행**(감사 5순위).

## 3. 점검 도구 공통 합격선 (rev3 종료 조건)

| 도구 | 명령 | 합격 |
|---|---|---|
| verify | `python tools/verify.py` | `RESULT: PASS`, STALE 없음 |
| screw_audit | `cd design/cad && python tools/screw_audit.py --no-png --strict` | 위반 0, 길이 {8, 12, 20}만, `screw_len`·`head_surface` 누락 0, 짝 없는 인서트 0(핀·해치 자석 예외는 목록으로) |
| driver_path_check | `python tools/driver_path_check.py --no-png --strict` | `n_screws` = screw_audit 나사 수, `n_blocked` 0, `n_head_protrudes` 0, 직선 80 mm |
| mass_cg | `python tools/mass_cg.py --no-png` | 출력물 1400~1600 g, PLA만, CG x 540.3~573.2, 배터리 베이 안 |
| build_all 조립 | `python build_all.py --skip-build` | 간섭 0, 모든 파트 ≤ 240×240×240(대각 금지), 유효한 닫힌 솔리드, OML 바깥 돌출 ≤ 0.3 mm, 프롭 간격(항목 6) |
| 리뷰 | `design/cad/reviews/rev3_*.md` | 만든 사람과 다른 리뷰 담당이 판정 |

한계값을 느슨하게 해서 통과시키지 않는다(CLAUDE.md 5). 기준값(`mass_cg_baseline.json`)은 rev3 시작 때 한 번만 저장.

## 4. CAD 작업을 막는 [확인 필요] 목록

| # | 값/결정 | 막는 작업 | 누가 |
|---|---|---|---|
| B1 | **관통 인서트(막힌 구멍 예외)** 허용 여부 — 스파·붐 "나사 끝 핀" | 1-A, 1-B, 1-C 전부 | 사용자 (REQUIREMENTS 변경 → CHANGE_REQUESTS에 먼저 적기) |
| B2 | B1이 안 되면 **4번째 나사 길이(M3×30~40) 관통 볼트** 허용 여부 | 1-A, 1-C | 사용자 |
| B3 | 센터바디는 스파 핀 없이 두 튜브 짝힘으로 비틀림을 넘기는 안 | 1-A 센터바디 쪽, computeDesign `thetaN` | 통합 담당 계산 + 리뷰 담당 확인 |
| B4 | 노드 클램프 길이 `cL` 28 → 34 | 1-C 붐 핀 배치 | 통합 담당 (computeDesign) |
| B5 | M5015 KV·셀 수·무게·**바닥 나사 패턴(Ø25 추정 대 geom Ø30)** | 항목 6 전체 | 사용자 (라벨·저울·캘리퍼) |
| B6 | 리프트 프롭 크기 (15" 권장, 18" 불가) | 항목 6, 프롭 간격 점검 기준 | 사용자 |
| B7 | 구입 모터 마운트 제품(Ø25 붐 클램프 + 5015 패턴) 치수·무게 | 항목 6 참조 외형 | 사용자 / 조사 담당 |
| B8 | rev2 결함 P1(혀 x), P3(꼬리 옛 형상), P4(센터바디 0.3 g) 해결 | rev3 전체 시작 | rev2 워크플로 |

막지 않는 [확인 필요] (CAD는 기본값으로 진행하고 나중에 값만 바꿈): 슬라이서 종류(항목 2), 인서트 구멍 방향별 지름(시편 a 결과, 기본 4.2), 출력물 무게 보정 계수(슬라이스 3개 결과), 4.4 kg 무게 닫힘(계산 문제, CAD 밖).

## 5. 출처
- 구조·비틀림·붐: [ArduPilot QuadPlane Building](https://ardupilot.org/plane/docs/quadplane-building.html), [ArduPilot QuadPlane Tips](https://ardupilot.org/plane/docs/quadplane-tips.html), [Easy Composites 카본 튜브](https://www.easycomposites.co.uk/learning/carbon-fibre-tubes-explained), [KITPLANES 외팔보 날개](https://www.kitplanes.com/design-process-cantilever-wings/)
- 인서트·출력: [CNC Kitchen 인서트 구멍](https://www.cnckitchen.com/blog/are-our-heat-set-insert-datasheets-wrong), [InsertGuide 당김 강도](https://insertguide.com/guides/pull-out-strength-heat-set-inserts-3d-printed-parts/), [InsertGuide 보스 설계](https://insertguide.com/guides/guides-how-to-design-bosses-for-heat-set-inserts/), [3DLabPrint PrusaSlicer](https://3dlabprint.com/faq/prusaslicer/), [Prusa Modifiers](https://help.prusa3d.com/article/modifiers_1767), [Prusa modifier 튜토리얼](https://blog.prusa3d.com/model-with-prusaslicer-modifier-meshes-tutorial_30438/), [Prusa 채움 도움말](https://help.prusa3d.com/article/infill_42), [PrusaSlicer #11056](https://github.com/prusa3d/PrusaSlicer/issues/11056)
- CAD 속도: [OCCT 다중 컷 성능](https://occt3d.com/dev/content/performance-improvement-when-using-multiple-cut-boolean-operation-same-solid/index.html)
- 모터: [MAD 5015 IPE V3 (5015급 무게·Ø25 M3 패턴)](https://mad-motor.com/products/mad-components-5015-ipe-v3), [MFE 12S 40A ESC](https://www.makeflyeasy.com/index.php/mfe-12s-40a%E7%94%B5%E8%B0%83/), [3DXR MFE Fighter VTOL](https://www.3dxr.co.uk/fixed-wing-c27/fixed-wing-kits-c105/make-fly-easy-mfe-fighter-2430mm-wingspan-vtol-p4609)
- 내부 근거: `design/research/audit/method_audit.md`, `structure.md`, `printing.md`, `cad.md`, `fixes_calculator.md`
