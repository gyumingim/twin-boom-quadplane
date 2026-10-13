# 재감사 v2: 사이징·무게 방법 (computeDesign, 무게 모델, 여유, T/W, 5.15 대 4.4 kg 차이)

작성 2026-10-04 20:30 무렵. 이전 감사: `design/research/audit/sizing.md`, `method_audit.md` 4절 "사이징 (C)", 개선 순위 1·2번.
대상 스냅샷: `design/airframe_design.html` (1723줄, md5 `c30228a5…`, 20:32 복사). 다른 워크플로가 이 파일을 고치는 중이므로 **줄 번호는 이 스냅샷 기준**이다. 이 감사에서는 어떤 설계 파일도 고치지 않았다.

## 0. 결론 먼저

| | 이전 | 지금 |
|---|---|---|
| 등급 | **C** | **C** (방법은 나아졌지만 설계점이 닫히지 않음) |

- 좋아진 점: 재료를 PLA 1.24로 바꿨고, 여유 10 %를 autoMass에 넣었고, 날개 하중 상한 110 g/dm²와 실속 상한 검사를 추가했다. 그 덕분에 **모델이 이제 4.4 kg이 닫히지 않는다는 사실을 스스로 보여준다** (추정 5.15 kg). 이전에는 LW-PLA 밀도 때문에 이 차이가 가려져 있었다.
- 새로 찾은 가장 큰 문제 세 가지:
  1. **출력물 보정계수 KCAL 1.11의 기준값이 틀렸다.** 기준으로 삼은 "CAD 추세 약 1.7 kg (일반 PLA)"은 실제로는 **LW-PLA 949 g + PLA 769 g**를 더한 값이다. 같은 형상을 전부 PLA로 뽑으면 CAD 값은 **2730 g**이다 (`design/cad/out/mass_cg.json`, STALE). 그래서 5.15 kg도 낮게 잡은 값일 수 있다. 출력물이 2.73 kg이면 4.4 kg 입력에서 추정 6.30 kg, 여유 10 % 닫힘 무게 8.95 kg, T/W 1.45가 된다.
  2. **요구사항끼리 맞지 않는다.** "시위 235·날개폭 1800·실속 약 10 m/s"를 동시에 만족하는 최대 무게는 약 3.1~3.2 kg이다. 4.4 kg이면 실속은 11.5 m/s다. 또 "설계 무게 4.4 kg(여유 포함)"은 출력물 1.5 kg 목표를 달성해도 닫히지 않는다 (추정 4.92 kg, 닫힘 6.3 kg).
  3. **임무 요구가 없다.** 배터리는 코드 안의 기본값(호버 120 s + 순항 20분, `computeParts` 737행)으로 정해지는데, 이 값은 REQUIREMENTS에 없다. 그래서 무게 차이를 줄일 가장 큰 손잡이(배터리)를 누가 정하는지가 불분명하다.
- `verify.py`는 이 상태를 **PASS**로 보고한다 (무게 불일치는 WARN). 무게 닫힘을 막는 관문이 없다.

---

## 1. 이전 지적 사항 재점검

판정: fixed(해결) / partial(일부) / open(그대로) / regressed(나빠짐).

| # | 이전 지적 (sizing.md) | 지금 판정 | 근거 |
|---|---|---|---|
| S1 | 상용기 중앙값 비율을 1.8 m로 축소, 외삽 경고·소형기 비교표 필요 | **partial** | 입력 칸 힌트에 "1.5~2.5 m 데이터 1기뿐이라 축척은 참고만"이 생겼다 (1696행). 하지만 본문 주석 1677행은 여전히 "MTOW ≈ 5.0 kg × (b/1800)^2.51"을 경고 없이 보여준다. 1.5~2.5 m 소형기 비교표(Loong 170, KEVA 7.1, MFE Fighter)는 없다. 동체 길이는 `L0 = max(0.35·b, …)`(328행)로 여전히 비율이 출발점이다. |
| S2 | 실속 기준 날개 크기 → 순항 동력 기준 추가, 실속은 상한 제약 | **partial** | 시위 235 고정(271행 `chord:235`)과 "실속 ≤ 12 m/s 상한" 검사(835행)는 반영됐다. 하지만 순항 L/D ≥ 최대값의 90 % 같은 순항 효율 기준은 없다. 순항 속도는 `Vcr = 1.7·Vs`(485행)라서 무게가 늘면 자동으로 빨라진다 (4.4 kg 19.6 m/s → 6.7 kg 24.2 m/s). 순항 전력은 L/D 8 고정값(737행)으로 계산하고, AVL 값(9.1)은 옛 형상(시위 245, 3.3 kg, `design/analysis/aero_summary.md` 3행) 기준 그대로다. |
| S3 | 날개 하중 상한 약 110 g/dm² 명시 | **fixed** (검사 추가) — 단, 지금 결과로는 **위반 직전** | 837행 `≤ 110 g/dm²` 검사. 4.4 kg 104 g/dm²(통과), 추정 5.15 kg를 입력하면 122 g/dm²(주의), 닫힘 6.7 kg은 158 g/dm²(빨강). |
| S4a | 사이징 도구가 LW-PLA 0.60을 씀 → PLA 1.24로 | **fixed** | `MAT` 205행 주석 "LW 는 비교용으로만", `printPlan` 부품 9개 모두 `mat:'PLA'` (678~686행). |
| S4b | 설계 무게를 약 4.4 kg으로 다시 정하고 구조·동력·배터리 재확인 | **partial** | 기본 입력 `mVtol:4.4`(271행), 스파·붐·모터 재계산 완료. 하지만 **추정 5.148 kg > 입력 4.4 kg** (verify 출력 "b=1800 … 추정 5.148 kg, 빨간 점검 3/66"). 배터리·스파 하중·실속은 모두 입력값 4.4 kg으로 계산되므로 실제(5.15 kg)보다 낮게 나온다. |
| S4c | 대표 출력물 3개를 실측해 부피×밀도 모델 보정 | **open**, 그리고 **보정 기준이 잘못됨(새 지적 N1)** | 실측값 없음. 대신 `KCAL=1.11`(633행)을 "CAD 추세 약 1.7 kg (일반 PLA 기준)"(631~632행 주석)에 맞췄는데, 이 1.7 kg은 LW 섞인 값이다. |
| S4d | AVL을 시위 235·새 무게로 다시 실행 | **open** (다른 워크플로 진행 중) | `aero_summary.md`는 아직 시위 245, 3.3 kg. |
| S5 | 축척식을 "고정 + 면적 + 부피" 꼴로 | **fixed** (대부분) | 외피 최소 두께 `skinT()`(635행, 0.42 mm 하한), 출력물 목표를 면적 비례로 축척(725행 `(b/1800)**2`), 모터·FC 같은 고정 무게는 부품 합산에 그대로 들어간다. 남은 것은 1677행의 옛 회귀식 문구뿐. |
| S6a | 임무 요구에서 출발하는 제약 선도(W/S–P/W) | **open** | "제약 선도"·constraint 문자열 없음 (grep 결과 0건). REQUIREMENTS에도 내구 시간·순항 속도·페이로드가 없다. |
| S6b | 무게 성장 여유 10~15 % 관리 | **partial** | autoMass 기본 여유 1.10(816행), 검사표 899행. 하지만 여유가 **전체에 한 번에 곱하는 방식**이고, 항목별 성숙도(추정·계산·실측)에 따른 여유는 없다 (새 지적 N4). 단계별 실측 무게 기록 칸도 없다. |
| S6c | 추력 스탠드 실측을 4.4 kg 기준으로 | **open** | 리프트 모터 무게 225 g은 다른 회사(MAD 5015) 값, 최대추력 3.25 kgf는 사용자 값 (`LIFT_MOTORS` 224~225행). 실측 없음. |
| V1 | (method_audit 순위 2) 리프트 T/W 4.12 kg에서 1.60 → 부족 | **fixed**(조건부) | 사용자 모터 M5015 ×4(13 kgf)로 4.4 kg T/W 2.95, 5.15 kg 2.52, 호버 스로틀 0.34~0.40. 단, **12S 전제**다. 6S면 T/W 1.26, 최악 CG 여유 1.16 (node 실행 결과). 또 여유 10 % 닫힘(6.7 kg)에서는 1.94로 기준 2.0 아래, 출력물이 2.73 kg이면 1.45. |

### 1.1 숫자 근거 (명령 출력)

`python tools/verify.py --no-cad` (2026-10-04 20:32):
```
[WARN ] b=1500 — … 추정 4.683 kg, 빨간 점검 4/66 → … 입력 VTOL 무게 / 무게예산 추정, 출력물 무게 (목표 0.97~1.11 kg)
[WARN ] b=1800 — … 추정 5.148 kg, 빨간 점검 3/66 → 푸셔 프롭 크기, 입력 VTOL 무게 / 무게예산 추정, 구조 무게 추정 / VTOL 무게
[WARN ] b=2200 — … 추정 5.965 kg, 빨간 점검 2/66 → …
PASS 9  FAIL 0  WARN 3  SKIP 0
RESULT: PASS
```

스냅샷의 `computeDesign`을 node로 불러 직접 돌린 값 (b = 1800):

| 경우 | 출력물 g | 추정 kg | T/W | 호버 스로틀 | 실속 m/s | 날개하중 g/dm² | 배터리 |
|---|---|---|---|---|---|---|---|
| 입력 4.4 kg (기본) | 1711 | **5.15** | 2.95 | 0.34 | 11.5 | 104 | 12S 2600 mAh, 755 g |
| 입력 5.15 kg | 1697 | 5.42 | 2.52 | 0.40 | 12.5 | 122 | 12S 3300, 956 g |
| autoMass 여유 1.00 | – | 닫힘 **5.6** | – | – | – | – | – |
| autoMass 여유 1.10 | 1679 | 닫힘 **6.7** (추정 6.08) | 1.94 | 0.52 | 14.3 | 158 | 12S 4800, 1420 g |
| 6S 선택 | 1679 | 5.17 | **1.26** | 0.79 | 11.5 | 104 | – |

4.4 kg에서 5.15 kg 구성 (g): 공통 기체 2857 (출력물 1711, 카본 611 중 공통 510, 나사·인서트 139, 서보·FC·배선 등) / VTOL 전용 1536 (M5015 ×4 900 *가정*, ESC 212, 프롭 108, 마운트 120 *가정*, 붐 앞 연장 101, 전원선 95) / 배터리 755.
**배터리를 뺀 무게만 4.39 kg**이다. 즉 배터리가 0 g이어도 4.4 kg을 거의 다 쓴다.

---

## 2. 새 지적 사항

### N1. (높음) KCAL 1.11이 LW-PLA 섞인 CAD 값에 맞춰져 있다

- 근거: `design/cad/out/mass_cg.json` (2026-10-04 16:16, manifest보다 오래됨 = STALE)
  - `printed_by_material_g = {"LW": 949.0, "PLA": 768.8}` → 합 1717.8 g
  - `printed_if_all_PLA_same_geometry_g = 2730.1`
  - `design_mVtol_g = 3300` (CAD 도구는 아직 옛 3.3 kg 기준)
- `airframe_design.html` 631~633행 주석은 이 1.7 kg을 "일반 PLA 기준"이라고 적고 KCAL을 맞췄다. 같은 형상을 PLA로만 뽑으면 2.73 kg이다.
- 영향 (KCAL만 바꿔 node로 다시 계산): 출력물 2.80 kg → 4.4 kg 입력에서 추정 **6.30 kg**, 여유 10 % 닫힘 **8.95 kg**, 그때 T/W **1.45**, 실속 16.5 m/s.
- CAD rev2가 벽을 얇게 바꾸는 중이라 새 CAD 값은 더 낮을 수 있다. 하지만 지금 근거로 쓸 수 있는 CAD 값은 2.73 kg 하나뿐이고, 그마저 STALE다. **"5.15 kg"은 하한에 가까운 낙관값으로 보는 것이 맞다** (추정).
- 권장:
  1. KCAL 주석을 고치고, 보정 기준을 "CAD `printed_if_all_PLA` 값 + 측정 날짜"로 기록한다. CAD rev2 질량 결과가 나오면 다시 맞춘다 (통합 담당 일).
  2. 최종 기준은 **슬라이서 무게**로 한다. PrusaSlicer는 G-code에 `; filament used [g]` 주석을 넣고 CLI `--export-gcode`로 뽑을 수 있다 ([Prusa 포럼](https://forum.prusa3d.com/forum/prusaslicer/export-detailed-printing-info-by-cli/), [Prusa 플레이스홀더 목록](https://help.prusa3d.com/article/list-of-placeholders_205643)). 단일벽 PLA는 유량·솔기 설정에 따라 실제 무게가 달라지므로 시편 3개를 저울로 다는 것이 마지막 기준이다.
  3. `verify.py`에 "computeDesign 출력물 g 대 CAD `printed_if_all_PLA` g 차이 ≤ 15 %" 점검을 추가한다 (도구만 고치면 됨, N6).

### N2. (높음) 요구사항끼리 서로 맞지 않는다

- REQUIREMENTS "목표 성능": 설계 무게 약 4.4 kg(여유 포함), 실속 약 10 m/s, 시위 235, 날개폭 1800, 출력물 1.4~1.6 kg.
- 계산 1 (실속): S = 0.235 × 1.8 = 0.423 m², CLmax 약 1.16~1.2 (Re 보정). Vs = 10 m/s를 만족하는 최대 무게 = ½·1.225·0.423·1.2·10²/9.81 ≈ **3.2 kg** (CLmax 1.16이면 3.1 kg). 4.4 kg이면 Vs = **11.5 m/s** (node 결과 11.54). 즉 "실속 약 10 m/s"는 rev2가 시작될 때부터 4.4 kg과 같이 성립할 수 없었다.
- 계산 2 (무게): 출력물을 목표 1.5 kg(KCAL 0.973 가정)으로 줄여도 4.4 kg 입력에서 추정 **4.92 kg**, 여유 10 % 닫힘 **6.3 kg**, 여유 0 % 닫힘 5.2 kg.
- 따라서 지금 요구사항 묶음은 **해가 없다.** 고치는 쪽은 사용자가 정해야 하므로, 다음 리비전 시작 때 `CHANGE_REQUESTS.md`에 올릴 선택지를 정리한다 (값은 모두 이 모델 기준 *추정*):

| 선택지 | 바꾸는 요구 | 결과 (추정) |
|---|---|---|
| A. 무게를 현실값으로 | 설계 무게 4.4 → 약 5.6~6.3 kg, 실속 목표 "≤ 12~13.5 m/s (VTOL 전용이라 허용)" | T/W 2.06~2.3, 날개하중 130~150 g/dm² (상한 110 다시 정함) |
| B. 임무를 줄여 배터리 감량 | 순항 20분 → 10분 (지금 요구사항에 없음) | 이전 fixes_calculator 계산으로 닫힘 5.8 kg, T/W 2.24 |
| C. 날개를 넓혀 실속 유지 | 날개폭 ↑ (시위 235 고정) | b 2200은 추정 5.97 kg으로 더 무거워짐 — 효과 작음 |
| D. VTOL 전용 무게 감량 | M5015(MAD 기준 8~16 kg급 기체용) 대신 가벼운 리프트 모터 | 요구사항(사용자 보유 모터)을 바꿔야 함. 이득은 실측 모터 무게에 달림 |

- 같은 크기대 실제 기체와 비교 (`vtol_docs/vtol_dataset.json`): Foxtech Loong 170 (1.7 m, EPP) 빈 무게 2.3 kg, MTOW 4.5 kg, 배터리 365 Wh, 100분 ([Foxtech 스토어](https://store.foxtech.com/loong-170-vtol-industrial-drone-solutions/), [rcdrone.top](https://rcdrone.top/products/foxtech-loong-170-vtol)). 우리 기체는 배터리를 뺀 무게가 4.39 kg으로 **약 1.9배**이고, 배터리는 115 Wh(호버만 10.7분)다. 같은 MFE 5015 리프트 모터 4개를 쓰는 MFE Fighter는 날개폭 2.43 m, 날개 72.5 dm², MTOW 11.5 kg, 12S 22000 mAh, 리프트 프롭 18"다 ([3DXR](https://www.3dxr.co.uk/fixed-wing-c27/fixed-wing-kits-c105/make-fly-easy-mfe-fighter-2430mm-wingspan-vtol-p4609)). MAD도 같은 5015 급을 "8~16 kg eVTOL용"으로 소개한다 ([MAD 5015 IPE V3](https://mad-motor.com/products/mad-components-5015-ipe-v3)). 즉 리프트 계통이 이 크기 기체에 비해 크다 (호버 스로틀 0.34가 그 증상). ArduPilot 문서는 호버 스로틀 약 50 %가 이상적이고 70 % 이상은 위험하다고 한다 ([ArduPilot 튜닝 절차](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html)). 0.34는 안전하지만 무게 손해를 보고 있다는 뜻이다.

### N3. (높음) 임무 요구가 코드 기본값에 숨어 있다

- 배터리 = (호버 `hoverS:120` s + 순항 `cruiseMin:20` 분) / 0.80, LiPo 150 Wh/kg, 순항 L/D 8, 추진 효율 0.48 (737·754~761행). 이 다섯 값이 배터리 755 g을 정하고, 순항 속도는 1.7·Vs라서 무게를 따라 올라간다.
- REQUIREMENTS에는 내구 시간·순항 속도·페이로드가 없다. 문헌의 사이징은 임무 구간(호버, 천이, 순항, 예비)에서 배터리 에너지와 MTOW를 함께 닫는다 ([uav-early-design](https://github.com/sarahyoo011725/uav-early-design), [MDPI Aerospace 2022, 다중 모드 eVTOL UAV 사이징](https://www.mdpi.com/2226-4310/9/2/71), [최소 천이 시간 제약을 넣은 고정익 VTOL 사이징, Aerospace Sci. Tech. 2024](https://www.sciencedirect.com/science/article/abs/pii/S1270963824009672) — 초록만 확인).
- 권장: 다음 리비전 시작 때 사용자에게 임무 세 줄(호버 시간, 순항 시간 또는 거리, 예비 %, 페이로드 g)을 물어 REQUIREMENTS에 넣는다. 그 전까지 이 다섯 값은 `[확인 필요]`로 화면에 표시한다. 예비는 "20 % 잔량"보다 "QRTL 1회 + 호버 30 s" 같은 구간으로 적는 편이 비행 안전과 바로 이어진다 (추정).

### N4. (중간) 여유를 한꺼번에 곱하고, 여유가 다시 배터리·구조를 키운다

- autoMass는 `입력 ≥ 1.10 × 추정`이 될 때까지 입력을 키운다 (817행). 입력이 커지면 배터리·스파·순항 전력도 커지므로 여유 자체가 무게를 낳는다. 성장 계수(입력 0.5 kg 증가 시 추정 증가)는 **0.378**로, 눈덩이 계수 1/(1−0.378) ≈ **1.6**, 여유 1.10을 곱하면 약 **1.7**이다. 공통 부품 100 g을 줄이면 닫힘 무게는 약 160~170 g 준다는 뜻이다 (모델 기준 추정). Scholz는 이것을 질량 성장 계수(snowball)로 설명한다 ([HAW Hamburg, Mass Growth Factor](https://www.fzt.haw-hamburg.de/pers/Scholz/Aero/EWADE2020-Scholz_MassGrowth.pdf)).
- 여유가 여러 겹이다: KCAL 1.11(출력물), 나사·인서트 6 %, 배선 4 %, 배터리 잔량 20 %, 전체 여유 10 %. 질량 관리 실무에서는 "모두가 10 %씩 따로 얹는 것"을 대표적인 낭비로 꼽는다 ([질량 관리·여유 발표, JPL 비교](https://www.chiefdelphi.com/uploads/short-url/95ssvLsbXBaPbeIbu9CqAkAPCeY.pdf)).
- 우주 분야 표준(ANSI/AIAA S-120A-2015)은 **항목별 설계 성숙도에 따라 질량 성장 여유(MGA)를 따로 주고**, 가장 낮은 항목 단위에서 적용하며, 실측하면 여유를 줄인다 ([ANSI 미리보기](https://webstore.ansi.org/preview-pages/AIAA/preview_ANSI+AIAA+S-120A-2015.pdf), [AIAA](https://arc.aiaa.org/doi/book/10.2514/4.103858)). 표의 정확한 % 값은 유료라서 확인하지 못했다. NASA 자료는 배선·브래킷 같은 "연결" 항목의 성장이 가장 크다고 한다 ([NASA NTRS 20130014267](https://ntrs.nasa.gov/api/citations/20130014267/downloads/20130014267.pdf), 검색 요약 기준).
- 권장: 무게 예산 항목마다 상태 칸(실측 / 판매처 값 / 계산 / 추정)을 두고, 여유를 항목별로 준다. 예: 실측 2 %, 판매처 값 5 %, CAD 계산 10 %, 경험식 20 % (이 % 값은 이 프로젝트용 제안 = 추정). 전체 여유는 이 합으로 대신한다. 지금 "가정"인 항목: M5015 225 g(다른 회사 값), 마운트 30 g ×4, FC 묶음 95 g, 배선 4 %.

### N5. (중간) 결과가 하나의 숫자로만 나온다

- 화면은 "추정 ±20 %"라고 적지만 (628행 주석) 결과는 5.15 kg 한 값이다. 항목별 불확실도를 주면 범위(예: P10~P90)를 바로 계산할 수 있다. 위 N1처럼 출력물 하나만 흔들려도 결론(T/W ≥ 2.0 만족 여부)이 뒤집힌다.
- 권장: 항목별 ±%로 간단한 몬테카를로(1000회) 또는 최소/최대 두 경우를 함께 표시하고, "T/W ≥ 2.0을 만족할 확률" 같은 한 줄을 검사표에 넣는다 (추정 이득: 결정 근거가 분명해짐).
- 참고 도구: RCAIDE(일리노이 LEADS, 2025-04 v1.2.1)는 부품별 무게 분해와 임무 해석을 하는 오픈소스 파이썬 도구다 ([GitHub](https://github.com/leadsgroup/RCAIDE_LEADS), [PyPI](https://pypi.org/project/RCAIDE-LEADS/)). 이 프로젝트 크기에는 지금의 computeDesign이 충분하고, 교차 확인용으로만 권한다.

### N6. (중간) 검증 관문이 무게 불일치를 통과시킨다

- `verify.py`는 computeDesign의 빨간 점검을 WARN으로만 보고하고 (스모크 테스트 141~189행), 결과는 `RESULT: PASS`다. Stop 훅(`tools/hooks/stop_check.py`)은 FAIL일 때만 막는다. 그래서 "입력 4.4 < 추정 5.15"인 상태로도 모든 세션이 정상 종료된다.
- CAD 쪽 mass_cg 점검(236~252행)은 출력물 1400~1600 g만 보고, `printed_if_all_PLA_same_geometry_g`와 `design_mVtol_g`(아직 3300)를 보지 않는다.
- 권장 (도구만 고치면 되는 것):
  1. `verify.py --only design`에 무게 닫힘 점검 추가: b = 1800에서 `mVtol ≥ 1.10 × mVest`이 아니면 FAIL(또는 `--strict-mass`일 때 FAIL). 지금은 FAIL이 나는 것이 맞다. 한계값을 느슨하게 하는 것이 아니라 없는 점검을 더하는 것이다.
  2. CAD 점검에 `design_mVtol_g`가 REQUIREMENTS 값(4400)과 다르면 STALE 표시, `printed_if_all_PLA` 대 computeDesign 출력물 차이 표시.
  3. 스모크 테스트 출력에 `TWact`, `thrHover`, 닫힘 무게(autoMass)를 추가해 PROGRESS에 숫자로 남긴다.

### N7. (낮음) 남은 낡은 문구·사본

- 1677행 "MTOW ≈ 5.0 kg × (b/1800)^2.51" — 외삽 경고 없음 (S1).
- `design/analysis/design_core.js`는 2026-10-03 21:08에 만든 computeDesign 사본이고 LW 문자열이 10곳 있다 (`grep -c LW` = 10). 해석 담당이 이 사본을 쓰면 옛 무게 모델로 계산한다. 공력 워크플로가 다시 생성하는지 확인할 것 (읽기만 함).
- `PROGRESS.md` 1번 작업 흐름의 "남은 일: LW-PLA 0.60 → PLA 1.24로 고치기"는 이미 끝났다. 갱신 필요 (통합 담당).

---

## 3. 2025~2026 모범 사례와 비교 요약

| 모범 사례 | 출처 | 우리 상태 |
|---|---|---|
| 임무 구간에서 배터리·MTOW를 함께 닫기, W/S–P/W 제약 선도 | [uav-early-design](https://github.com/sarahyoo011725/uav-early-design), [MDPI Aerospace 9(2):71](https://www.mdpi.com/2226-4310/9/2/71) | 닫기 방식(이분법)은 같음. 임무 요구·제약 선도 없음 |
| 천이 시간·천이 구간을 사이징 제약에 포함 | [Aerospace Sci. Tech. 2024](https://www.sciencedirect.com/science/article/abs/pii/S1270963824009672) (초록만) | 천이 속도 1.3 Vs 표시만 있고, 푸셔 프롭 8"(요구 11.5")라 천이 가속 근거 약함 |
| 항목별 성숙도 기반 질량 성장 여유, 실측 시 감소 | [ANSI/AIAA S-120A](https://webstore.ansi.org/preview-pages/AIAA/preview_ANSI+AIAA+S-120A-2015.pdf) | 전체 10 % 한 번 + 겹치는 보정계수 |
| 눈덩이(질량 성장) 계수로 감량 우선순위 정하기 | [Scholz](https://www.fzt.haw-hamburg.de/pers/Scholz/Aero/EWADE2020-Scholz_MassGrowth.pdf) | 계수 약 1.6~1.7, 아직 쓰지 않음 |
| 슬라이서 무게·시편 저울값으로 출력물 보정 | [Prusa 포럼](https://forum.prusa3d.com/forum/prusaslicer/export-detailed-printing-info-by-cli/) | CAD 값(그것도 LW 섞인 값)으로 보정 |
| 호버 스로틀 약 0.5, 0.7 이상 위험 | [ArduPilot 튜닝 절차](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html) | 0.34(4.4 kg) ~ 0.52(6.7 kg): 안전 범위, 4.4 kg에선 과대 |

---

## 4. 할 일 (우선순위, 담당)

| 순위 | 할 일 | 담당 | 도구만으로 가능 |
|---|---|---|---|
| 1 | KCAL 기준값을 CAD `printed_if_all_PLA`(지금 2730 g, rev2 후 재측정)로 다시 맞추고 주석 수정 | 통합 담당 | 아니오 |
| 2 | 요구사항 충돌(4.4 kg·실속 10·출력물 1.5 kg) 선택지 A~D를 `CHANGE_REQUESTS.md` 후보로 사용자에게 제시 | 통합 담당 → 사용자 | 아니오 |
| 3 | 임무 요구(호버·순항·예비·페이로드) 확정, 그 전엔 `[확인 필요]` 표시 | 사용자 | 아니오 |
| 4 | `verify.py`에 무게 닫힘 FAIL·CAD/설계 출력물 교차 점검·T/W 출력 추가 | 통합 담당(`tools/`) | **예** |
| 5 | 항목별 상태(실측/판매처/계산/추정)와 항목별 여유, 범위 표시 | 통합 담당 | 아니오 |
| 6 | M5015 1개·ESC 1개·마운트 1개 저울 측정, 15" 12S 추력 스탠드 1회 | 사용자 | 아니오 |
| 7 | 1677행 회귀식 경고, 1.5~2.5 m 비교표(Loong 170·KEVA 7.1·Fighter), `design_core.js` 재생성 확인 | 통합·해석 담당 | 아니오 |

## 5. 출처 신뢰도 메모
- ScienceDirect 2024 논문, Foxtech·Mavdrones 페이지는 403이라 검색 요약·로컬 데이터셋(`vtol_docs/vtol_dataset.json`) 값을 썼다.
- ANSI/AIAA S-120A의 MGA % 표는 유료라 값을 인용하지 않았다. N4의 항목별 % 제안은 추정이다.
- MFE 5015 모터 자체 무게·추력표는 MFE가 공개하지 않는다. 225 g은 MAD 5015 값이다 (이전 `fixes_calculator.md`와 같음).
- 이 문서의 모든 kg·T/W 값은 computeDesign 모델 계산값이며 실측이 아니다.
