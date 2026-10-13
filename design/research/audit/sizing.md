# 감사: 개념 사이징 방법 (sizing)

대상: `airframe_design.html` computeDesign() / computeParts() / autoMass(), `analysis/aero_summary.md`, `vtol_docs/vtol_dataset.json`, `cad/REV2_REQUIREMENTS.md`
작성일: 2026-10-04. 수치는 직접 다시 계산했다 (데이터셋은 날개폭·면적·MTOW가 모두 있는 50기만 사용).

## 요약 표

| # | 항목 | 판정 | 우선순위 |
|---|---|---|---|
| 1 | 3~6 m 상용기 중앙값 비율을 1.8 m로 축소 | 개선 필요 | 중간 |
| 2 | 실속속도 기준 날개 크기 결정 | 개선 필요 | 중간 |
| 3 | 날개 하중 (78~95 g/dm²) | 적절 | 낮음 |
| 4 | 무게 추정 (부품별 합산 + 닫힘 반복) | 방법은 적절, **입력이 잘못됨** (LW-PLA 밀도 그대로) | **높음** |
| 5 | 축척 효과 (제곱-세제곱 법칙, 레이놀즈수) | 대체로 적절, 최소 두께 효과를 놓침 | 중간 |
| 6 | 취미·학계 설계자들의 사이징 방식과 비교 | 개선 필요 (제약 선도 없음) | 중간 |

---

## 1. 상용 쿼드플레인 중앙값 비율을 1.8 m로 축소

**우리가 한 것**
- 상용 쿼드플레인 78종의 중앙값 비율을 그대로 썼다: 동체/날개폭 0.344, 붐 간격/날개폭 0.322, 리프트 모터 앞뒤 간격/날개폭 0.31, 수직꼬리 높이/날개폭 0.069 (`airframe_design.html` 1570행).
- 무게 회귀식 MTOW ≈ 5.0 kg × (b/1800)^2.51 를 참고값으로 표시한다.
- 날개 시위·AR·꼬리 크기는 비율을 복사하지 않고 따로 계산한다 (실속속도, Vh 0.60, AVL 검증).

**데이터를 다시 확인한 결과**
- 50기 중앙값: 날개폭 3.6 m, MTOW 31 kg, 날개 하중 261 g/dm², AR 11.2, 실속 18 m/s, 순항 24 m/s, 리프트 디스크 하중 235 N/m², 빈 무게 비율 0.39.
- **날개폭 2.5 m 미만은 1기뿐이다** (Foxtech Loong 170: 1.7 m, 4.5 kg, 90 g/dm², 실속 14 m/s, 13.5" 리프트 프롭). 그 다음이 2.5 m다. 따라서 1.8 m 값은 데이터 범위 밖으로 **외삽한 값**이다. 다시 맞춘 회귀식: m ≈ 4.8 kg × (b/1800)^2.63, 날개 하중 ≈ 149 g/dm² × (b/1800)^0.80.

**자료 내용**
- 통계 사이징(Raymer, Roskam)은 과거 기체 데이터를 기반으로 한다. 기술이나 크기가 다른 기체(작은 전기 UAV)에 적용하면 오차가 크다는 지적이 있다. ([HAW Hamburg Scholz 강의 5장](https://www.fzt.haw-hamburg.de/pers/Scholz/HOOU/AircraftDesign_5_PreliminarySizing.pdf), [AIAA 2023 무게 추정 프레임워크](https://arc.aiaa.org/doi/pdf/10.2514/6.2023-69888))
- UAV 기하 통계(Götten 등)도 20~1000 kg 정찰기 42종에서 나온 것이다. 그래서 적용 범위가 정해져 있다. ([Empirical Correlations for Geometry Build-Up of Fixed Wing UAVs](https://www.researchgate.net/publication/328253312_Empirical_Correlations_for_Geometry_Build-Up_of_Fixed_Wing_Unmanned_Air_Vehicles))
- 단순히 크기만 줄이면 날개 하중은 1/r로 줄고 속도는 √(1/r)로 줄어든다. 무게·하중·속도가 함께 변하므로 크기가 다른 기체는 비율만 비교해서는 안 된다. ([Charles River RC – Scale Speed](https://charlesriverrc.org/articles/design-and-construction/aircraft-design/general/scale-speed-for-small-aircraft/))

**판정: 개선 필요**
- 배치 비율(동체 길이, 붐 간격, 모터 앞뒤 간격)을 출발점으로 쓴 것은 괜찮다. 이 비율은 꼬리 팔, 프롭 간섭, CG 범위 같은 기하 관계에서 나오므로 축척이 바뀌어도 크게 달라지지 않는다.
- 문제는 **크기에 따라 바뀌는 값**이다. 날개 하중, AR, 디스크 하중, 무게 회귀식은 상용기와 크게 다르다. 우리 값은 78 g/dm², AR 7.7, 94.5 N/m²이고 상용기 중앙값은 261, 11.2, 235이다. 이 값들은 이미 따로 계산하고 있으므로 결과에는 문제가 없다. 다만 화면에 "중앙값 비율"이 근거처럼 보여서 오해할 수 있다.
- 동체 비율 0.344b는 고정 무게 부품(FC, GPS, 수신기, 배터리 커넥터)을 고려하지 않는다. 이 부품들은 날개폭과 상관없이 크기가 같다. 실제로 CG를 맞추려고 코 연장(noseExt auto)이 필요했던 것이 그 증상이다.

**권장**
1. 비교 기준을 **같은 크기대 기체**로 바꾼다. 1.5~2.5 m 소형기 표를 따로 만든다 (Loong 170, Freeman 2100 6.5 kg ([Makeflyeasy](https://en.makeflyeasy.com/index.php/freeman-2100/)), survey_printed.md의 1.62 m 출력 쿼드플레인 31 dm²·1.4~3.1 kg, ArduPilot 포럼의 출력 2.0 m 52 dm²·7 kg 기체 ([포럼](https://discuss.ardupilot.org/t/fully-3d-printed-vtol-quadplane-suggestions-for-pusher-motor-selection/130356)), 출력 2.5 m 5~6.7 kg 기체 ([포럼](https://discuss.ardupilot.org/t/3d-printed-vtol-plane/120094))).
2. 회귀식 표시에 "2.5 m 미만 데이터 1기, 외삽"이라는 경고를 붙인다.
3. 동체 길이는 비율 대신 **고정 부품 배치와 CG**로 정한다. 지금 코 연장 자동 계산이 이 역할을 하고 있으므로 설명만 바꾸면 된다.

---

## 2. 실속속도 기준 날개 크기 결정

**우리가 한 것**
- S = 2mg / (ρ·Vs²·CLmax), Vs 10.1 m/s, m = 3.3 kg으로 계산한다. CLmax는 SD7062 값을 레이놀즈수에 맞춰 줄인다. AR은 5.5~10 범위로 제한한다.
- 결과는 시위 235 mm, 면적 42.3 dm², AR 7.7이다.
- AVL 결과: 실속 10.17 m/s (CLmax 1.158). 최대 L/D 11.6이 **12.2 m/s**에서 나온다. 순항은 16.7 m/s, L/D 9.1이다.

**자료 내용**
- VTOL 기체는 활주 거리 제약이 없다. 그래서 날개 하중을 실속속도가 아니라 **순항 소요 동력(내구성)**과 돌풍 내성으로 고른다. 실속 제약은 전환·어시스트 속도에만 영향을 준다. ([Design and performance analyses of a fixed wing battery VTOL UAV, ScienceDirect](https://www.sciencedirect.com/science/article/pii/S2215098619316489), [Chipade 등, arXiv 1801.02938](https://arxiv.org/abs/1801.02938))
- 표준 방법은 날개 하중(W/S)–추력·동력 하중(T/W, P/W) 제약 선도를 그리는 것이다. 실속, 순항, 상승, 선회, 호버 제약을 같이 그려서 설계점을 고른다. VTOL 고정익에서는 전환 구간이 날개 하중을 결정하는 경우가 많다. ([uav-early-design (GitHub)](https://github.com/sarahyoo011725/uav-early-design), [ResearchGate – FW-VTOL electric UAV preliminary sizing](https://www.researchgate.net/publication/319655583_Comprehensive_preliminary_sizingresizing_method_for_a_fixed_wing_-_VTOL_electric_UAV), [DLR 쿼드플레인 설계 보고서](https://elib.dlr.de/206234/1/DLR-IB-2024-106_Geschw%C3%A4rzt.pdf))
- ArduPilot 권장: ARSPD_FBW_MIN(최소 비행속도)은 실속보다 약 25 % 높게 잡는다. Q_ASSIST_SPEED는 실속보다 높게, FBW_MIN 이하로 둔다. ([ArduPilot – Assisted Fixed-Wing Flight](https://ardupilot.org/plane/docs/assisted_fixed_wing_flight.html), [ArduPilot 포럼](https://discuss.ardupilot.org/t/stall-and-airspeed-parameter/72907))

**판정: 개선 필요**
- 실속 기준은 보수적이고 안전하다. 하지만 날개가 순항 속도에 비해 크다. 최대 L/D 속도(12.2 m/s)가 순항(16.7 m/s)보다 27 % 낮다. 그래서 순항 L/D가 9.1로 최대 11.6보다 약 20 % 손해다.
- 무게가 4.0 kg이 되면 실속이 약 **11.4 m/s**가 된다 (√(2·4·9.81/(1.225·0.423·1.158))). FBW_MIN은 약 14.3 m/s가 되어 순항 16.7 m/s와의 여유가 17 %로 줄어든다. 최대 L/D 속도는 약 13.4 m/s로 올라간다. 결과적으로 무게가 늘어난 덕분에 순항 효율은 오히려 좋아진다.
- 따라서 **4 kg이 됐다고 날개를 키우는 것은 잘못된 대응**이다. 날개를 키우면 순항 효율이 더 나빠지고, 출력 부품 무게와 출력 시간도 늘어난다.

**권장**
1. 날개 크기 결정 기준에 **순항 동력 곡선**을 추가한다. 순항 속도에서 L/D가 최대값의 90 % 이상이 되게 한다. 실속 기준은 상한 제약(Vs ≤ 12 m/s, FBW_MIN ≤ 0.85·V순항)으로만 쓴다.
2. 4.0 kg 기준으로 다시 계산하되 시위 235 mm는 유지한다. 순항 속도는 17~18 m/s, ARSPD_FBW_MIN은 약 14.5, Q_ASSIST_SPEED는 약 12.5로 다시 잡는다.
3. 실제 실속속도는 T 단계 시험에서 측정해 파라미터에 반영한다 (ArduPilot은 처음에는 Q_ASSIST를 끈 상태로 시험하기를 권장).

---

## 3. 날개 하중 (출력 1.8 m 쿼드플레인)

**우리 값**
- 3.3 kg일 때 78 g/dm², WCL 12.0이다. 4.0 kg일 때 95 g/dm², WCL 14.5다. (WCL = oz / ft²^1.5)

**자료 내용**
- WCL은 크기 효과를 보정한 지표로, 크기가 달라도 비슷한 비행 특성을 비교할 수 있다. 10~14는 고급 스포츠·스케일기, 14~17은 숙련자용 스케일기·EDF에 해당한다. ([SEFSD – Wing Cube Loading](https://www.sefsd.org/general-interest/wing-cube-loading-wcl/))
- 비교 기체:
  - 상용 쿼드플레인 중앙값: WCL 24
  - Loong 170: WCL 12.7, 90 g/dm²
  - 출력 쿼드플레인 1.62 m: 45~100 g/dm² (survey_printed.md)
  - 출력 2.0 m 쿼드플레인: 135 g/dm² ([ArduPilot 포럼](https://discuss.ardupilot.org/t/fully-3d-printed-vtol-quadplane-suggestions-for-pusher-motor-selection/130356))
- 일반 PLA로 출력한 Eclipson Model A는 LW-PLA 버전보다 날개 하중이 1.5배다 (45 대 30 g/dm²). ([Eclipson Model A](https://www.eclipson-airplanes.com/modela))

**판정: 적절**
- 비슷한 크기의 VTOL 기체 범위 안에 있다. 이착륙을 VTOL로 하므로 WCL 12~15는 문제가 되지 않는다. 오히려 돌풍 내성 면에서 유리하다.

**권장**
- 날개 하중 상한은 약 110 g/dm²(약 4.6 kg)로 둔다. 이 값은 실속 약 12.3 m/s, FBW_MIN 약 15.4 m/s에 해당한다. 이를 넘으면 순항 속도를 올려야 해서 푸셔 동력이 더 필요하다. (우선순위: 낮음)

---

## 4. 무게 추정

**우리가 한 것**
- computeParts()에서 부품별로 무게를 합산한다. 출력물은 부피 × 밀도, 카본은 길이 × 단면적으로 계산한다. 모터는 추력/18 g + 10, ESC, 배터리는 필요 에너지로 계산한다. 접착제·볼트·인서트는 구조의 8 %, 배선은 4 %로 잡는다.
- autoMass()는 이분법으로 닫힘 무게를 찾는다.
- 목표는 3.3 kg이고, CAD 추정은 약 4 kg이다.

**자료 내용**
- 소형 UAV 무게 추정에는 두 가지가 있다. 빈 무게 비율 회귀식(me/m0 = A·m0^C)과 부품별 합산이다. 고정 무게가 큰 소형기는 고정점 반복이 아니라 **근 찾기(이분법)로 닫아야 한다**. 우리 방법과 같다. ([uav-early-design](https://github.com/sarahyoo011725/uav-early-design))
- 하이브리드 VTOL은 구조 무게 비율을 약 40 %로 본다. ([NASA NTRS 20140001088](https://ntrs.nasa.gov/api/citations/20140001088/downloads/20140001088.pdf)) 데이터셋 빈 무게/MTOW 중앙값은 0.39다.
- 모멘트 기반이나 통계 기반의 소형 UAV 무게 추정식이 있다. 하지만 출력 PLA 구조에 맞춘 식은 없다. 그래서 출력 시편을 직접 달아 보정하는 방법이 가장 확실하다. ([Moment-Based MER, Springer 2022](https://link.springer.com/article/10.1007/s42405-022-00493-0))

**판정: 방법은 적절, 입력이 잘못됨 (높음)**
- **사이징 도구가 아직 LW-PLA 밀도 0.60 g/cm³를 쓰고 있다.** 주익, 동체 외피, 수평꼬리, 수직꼬리가 `mat:'LW'`로 되어 있다 (`airframe_design.html` 597~600행, 무게 예산 688행의 "주익 출력물 (LW-PLA)"). REV2에서 정한 "전부 일반 PLA(1.24)"가 반영되지 않았다. 내부 부품도 아직 PETG, PA-CF, ASA로 되어 있다.
- 따라서 **3.3 kg 목표 자체가 LW-PLA를 전제로 닫은 값**이다. CAD 추정 4 kg과의 차이는 대부분 이 때문으로 보인다.
- 문제는 설계 무게가 3.3 kg으로 들어간 계산 전부에 이 값이 쓰인다는 것이다: 스파·붐 강도, 모터 추력, 배터리 용량, 실속속도, 디스크 하중. 이 값들이 모두 낮게 계산돼 있다.

**권장**
1. **(높음)** 사이징 도구의 재료를 REV2에 맞춘다. PLA 1.24를 쓰고, 외피는 단일벽 0.42~0.5 mm 두께 기준으로 부피를 계산한다. 그 뒤 autoMass를 다시 돌려 닫힘 무게를 확정한다.
2. **(높음)** 설계 무게를 CAD 추정값(약 4.0 kg) + 여유 10 %, 약 **4.4 kg**으로 다시 입력한다. 스파, 붐, 모터 마운트, 리프트 추력(T/W 2.0), 배터리를 다시 확인한다.
3. **(중간)** 대표 출력물 3개를 실제로 출력해 무게를 잰다 (날개 조각 1개, 동체 조각 1개, 노드블록). 측정값으로 부피×밀도 모델을 보정한다. 단일벽 PLA는 슬라이서 설정(유량, 겹침, 솔기)에 따라 무게가 ±15 % 이상 달라질 수 있다.
4. **(낮음)** aero_summary.md는 시위 245 mm 스냅샷이고 CAD는 235 mm다. 무게를 다시 정한 뒤 AVL을 다시 실행한다.

---

## 5. 축척 효과 (제곱-세제곱 법칙, 레이놀즈수)

**우리가 한 것**
- 레이놀즈수에 따라 CLmax를 줄이는 표를 쓴다 (SD7062, 5만~30만).
- 저레이놀즈수 익형 SD7062를 골랐다. AR은 상용기 11보다 낮은 7.7이다.
- 무게 회귀 지수는 약 2.5로 잡았다.

**자료 내용**
- 크기를 줄이면 면적은 제곱, 부피·무게는 세제곱으로 줄어서 날개 하중이 작아진다. ([Charles River RC](https://charlesriverrc.org/articles/design-and-construction/aircraft-design/general/scale-speed-for-small-aircraft/), [SEFSD WCL](https://www.sefsd.org/general-interest/wing-cube-loading-wcl/))
- 하지만 UAV 무게는 W = W0 + a·x + b·x² + c·x³ 꼴이다. 크기와 무관한 고정 무게(W0: 항전장비)와 면적에 비례하는 무게(x²: 외피)가 섞여 있다. 그래서 작은 기체일수록 순수 세제곱 축소보다 무겁다. ([USPTO 10974828 – Small solar-powered UAV](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10974828))
- 레이놀즈수 30만 이하에서는 층류 박리 기포 때문에 날개와 프롭 성능이 레이놀즈수와 AR에 민감하다. ([Selig – Low Re wings](https://m-selig.ae.illinois.edu/pubs/AnandaSukumarSelig-2015-AeroSciTech-LowReWings.pdf), [Deters/Selig – small propellers](https://m-selig.ae.illinois.edu/pubs/DetersAnandaSelig-2014-AIAA-2014-2151.pdf))

**우리 값**
- 레이놀즈수: 실속(10 m/s)에서 약 1.6×10⁵, 순항(16.7 m/s)에서 약 2.6×10⁵.
- 상용기(시위 330 mm, 24 m/s)는 약 5×10⁵이다.

**판정: 대체로 적절, 한 가지를 놓침**
- 레이놀즈수 보정, 저레이놀즈수 익형, 낮은 AR(좁은 시위의 레이놀즈수 손실과 출력 날개의 강성 부족을 피함)은 올바른 선택이다.
- 놓친 것은 **출력 외피의 최소 두께 효과**다. 출력 외피는 노즐 폭(0.42 mm)보다 얇게 만들 수 없다. 인서트, 나사 보스, 접합 플랜지도 크기가 고정이다. 그래서 출력물 무게가 날개폭의 세제곱이 아니라 **대략 제곱(면적)**에 비례한다. 지수 2.5 회귀식은 작은 기체의 무게를 과소평가한다. 출력 기체에서는 축소의 이득이 생각보다 작다.

**권장**
- **(중간)** 무게 회귀식이나 축척 힌트(1589행의 3.3·(b/1800)^2.5)를 다음 식으로 바꾼다: 고정 무게(항전장비 + 하드웨어) + 면적 비례(출력 외피) + 부피 비례(배터리, 모터). b = 1.5 m나 2.2 m 같은 다른 크기를 검토할 때 이 차이가 커진다.
- 프롭은 디스크 하중 94.5 N/m²(4 kg이면 115)로 낮아서 호버 효율에 유리하다. 이 값은 그대로 유지한다.

---

## 6. 취미·학계 설계자들의 사이징 방식과 비교

**자료 내용**
- **학계**: 임무 요구(순항, 내구, 호버 시간)에서 시작한다. 제약 선도로 W/S와 T/W(P/W)를 고른다. 그 다음 무게 비율과 배터리 에너지로 MTOW를 닫는다. 전환 구간과 호버 동력이 지배 제약이 되는 경우가 많다. ([ResearchGate – QuadPlane conceptual design](https://www.researchgate.net/publication/332401073_Conceptual_Design_of_a_QuadPlane_Hybrid_Unmanned_Aerial_Vehicle), [ICAS 2022](https://icas.org/icas_archive/ICAS2022/data/papers/ICAS2022_0383_paper.pdf), [DLR](https://elib.dlr.de/206234/1/DLR-IB-2024-106_Geschw%C3%A4rzt.pdf))
- **취미 설계자**: 비슷한 기체의 WCL과 날개 하중을 참고해 날개 면적을 정한다. eCalc로 모터와 프롭을 반복해서 고른다. 리프트 T/W는 VTOL 전용이면 최소 1.2~1.5, 보통 2.0 정도를 쓴다. 그리고 추력 스탠드로 실측한다. ([ArduPilot 포럼 – T/W](https://discuss.ardupilot.org/t/recommended-thrust-to-weight-ratio-for-a-hybrid-vtol-uav/80510))
- 쿼드플레인 풍동시험에서는 리프트 로터와 붐 때문에 전진 비행 항력이 커지고 동적 추력이 줄었다. 그래서 CD0 여유를 크게 잡아야 한다. ([Michigan/VT 풍동시험, arXiv 2301.12316](https://arxiv.org/abs/2301.12316))

**우리 방식과 비교**
- 우리 방식은 이렇다: 기하는 비율 복사, 날개는 실속, 프롭은 디스크 하중, 무게는 부품 합산·닫힘, 공력은 AVL/XFOIL로 검증. 학계 방식의 요소 대부분을 갖추고 있다.
- 빠진 것은 두 가지다. **임무 요구(내구 시간, 순항 속도, 페이로드)에서 출발하는 제약 선도**가 없고, 그래서 **무게 성장 여유**를 관리하지 않는다. 지금 3.3에서 4.0 kg으로 21 % 늘어난 것이 그 결과다.
- 리프트 T/W 2.0과 CD0 +0.025 가정은 자료와 일치한다.

**판정: 개선 필요 (중간)**

**권장**
1. 내구 목표(예: 순항 30분 + 호버 2분)를 명시한다. W/S–P/W 제약 선도 한 장을 airframe_design.html에 추가한다. 그릴 제약은 실속(전환), 순항 L/D, 호버(디스크 하중), 상승이다.
2. 무게 성장 여유를 10~15 %로 두고, 단계(T0~T8)마다 실측 무게를 기록한다.
3. 리프트·푸셔 추력 스탠드 실측은 gap_analysis.md에 이미 들어 있다. 이 시험을 무게를 다시 정한 다음(4.4 kg 기준)에 한다.

---

## 우선순위 정리
- **높음**:
  - 사이징 도구의 LW-PLA 밀도를 PLA로 고치고 무게 닫힘을 다시 계산한다.
  - 설계 무게를 약 4.4 kg으로 다시 정하고 구조·동력·배터리를 다시 확인한다.
- **중간**:
  - 순항 효율을 날개 크기 결정 기준에 추가한다. 4 kg이 됐다고 날개를 키우지 않는다.
  - 1.5~2.5 m 소형기 비교표를 만들고 외삽 경고를 붙인다.
  - 무게 축척식을 고정 무게 + 면적 + 부피 꼴로 바꾼다.
  - 출력 시편 무게를 실측한다.
  - 제약 선도를 추가한다.
- **낮음**:
  - 날개 하중 상한 110 g/dm²를 명시한다.
  - aero_summary를 시위 235 mm·새 무게로 다시 계산한다.
