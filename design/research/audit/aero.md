# 감사: 공력·안정성 선택 (aero)

검토 대상: `airframe_design.html`(computeDesign), `analysis/aero_summary.md`, `analysis/avl/*/summary_all.txt`, `analysis/avl/b1800/geom.json`, `analysis/xfoil/*.pol`, `cad/REV2_REQUIREMENTS.md`.
추가 확인: XFOIL 6.99로 민감도 해석을 직접 다시 돌림(결과는 아래 표, 스크래치 폴더에서만 실행).

## 먼저 볼 것 3가지

1. **AVL 검증이 현재 설계와 맞지 않아요 (높음).** `analysis/avl/b1800/geom.json`의 입력값은 **시위 245 mm, 상반각 2°**예요. 지금 설계는 **시위 235 mm(geom.py), 상반각 0°**예요. 그래서 NP·SM·나선 모드 수치가 모두 옛 형상 기준이에요. 상반각 2°로 계산했는데도 나선 모드가 이미 불안정했어요(순항에서 2배 시간 11 s, 저속 6 s). 0°로 바꾸면 더 나빠질 수 있어요.
2. **꼬리 NACA 0009이 Re 10만 근처에서 0° 주변 "불감대"를 보여요 (중간~높음).** 우리 XFOIL 극곡선(Ncrit 9)에서 α 1°일 때 cl은 0.035예요. 정상이라면 약 0.11이어야 해요. 그러다 α 2°에서 0.27로 갑자기 뛰어요. 순항 트림 지점(꼬리 받음각 약 0°)이 바로 이 구간이에요. AVL은 꼬리를 선형으로 가정해서 이 현상을 못 잡아요.
3. **직사각형 날개에 워시아웃 4°(중앙 2.5° → 끝 −1.5°)는 많아요 (중간).** 직사각형 날개는 원래 뿌리부터 실속해서 워시아웃이 거의 필요 없어요. AVL에서도 첫 실속 위치가 2y/b≈0.33(중앙부)이었어요.

---

## 항목별 평가

### 1. 익형 SD7062
- **우리가 한 것**: 날개 전체를 SD7062(두께 14 %, 캠버 3.5 %)로 했어요. 3D 실속 계산에는 풍동 기준 cl_max ≈ 1.41(Re 200k)을 썼고, XFOIL cl_max(≈1.59)는 참고용으로만 뒀어요.
- **자료 내용**:
  - SD7062는 UIUC 풍동에서 Re 60k~300k 범위로 시험된 저Re 익형이에요. "항공기용으로 설계된" 익형으로 분류돼 있고, 같은 시설에서 측정한 일관된 데이터가 있어요. ([UIUC Summary of Low-Speed Airfoil Data V3](https://m-selig.ae.illinois.edu/uiuc_lsat/Low-Speed-Airfoil-Data-V3.pdf), [Giguère & Selig 1997](https://m-selig.ae.illinois.edu/pubs/GiguereSelig-1997-WindEngineering-LRN-Airfoils.pdf))
  - Re 200k 미만에서는 양력 히스테리시스가 커요. 실속 후 받음각을 낮춰도 양력이 바로 회복되지 않는다는 뜻이에요. ([Giguère & Selig](https://m-selig.ae.illinois.edu/pubs/GiguereSelig-1997-WindEngineering-LRN-Airfoils.pdf))
  - 14 % 두께는 카본 스파를 넣을 높이를 확보하기에 유리해요.
- **판정**: 적절
- **권고**:
  - 그대로 유지해요.
  - 실속 속도 근처의 Re는 약 16만(10 m/s × 0.235 m)이에요. 이 구간에서 히스테리시스가 있으니 T 단계 시험에서 실속 진입은 피하고, ArduPilot `ARSPD_FBW_MIN`을 실속 속도의 1.3배 이상으로 잡아요.
  - 3D 계산에는 XFOIL 값 대신 UIUC 풍동 극곡선(Vol.1 Fig 5.171~5.174, 트립 포함 데이터도 있음)을 계속 써요.
- **우선순위**: 낮음

### 2. 직사각형 무테이퍼 날개 (λ = 1)
- **우리가 한 것**: 시위가 일정한 직사각형 날개예요. 출력 부품과 리브가 모두 같아져서 제작이 단순해요. AVL 비교 결과, 테이퍼 0.65 날개는 CLmax 1.255 대 1.158, 실속 속도 9.73 대 10.17 m/s로 약간 나았고 순항 L/D는 9.1로 같았어요.
- **자료 내용**:
  - 끝이 각진 직사각형 날개도 효율이 타원익에 매우 가까워서 유도항력 차이가 크지 않아요.
  - 직사각형 날개는 뿌리부터 실속해서 실속 경고가 있고, 보조익 효과가 유지되며, 대체로 안정적이에요.
  - 출처: [aircraftsystemstech – Effect of Wing Planform](https://www.aircraftsystemstech.com/2017/07/effect-of-wing-planform.html), [ASU Elliptical wings](https://labs.engineering.asu.edu/aircraft-design/wp-content/uploads/sites/115/2023/03/DulinTakahashi-EllipticalWings-UPLOAD.pdf)
- **판정**: 적절. 출력 제작성과 실속 특성을 생각하면 합리적인 선택이고, 성능 손실도 AVL 기준 실속 속도 약 0.4 m/s뿐이에요.
- **권고**: 유지해요.
- **우선순위**: 낮음

### 3. 워시아웃 4° (설치각 2.5° → −1.5°)
- **우리가 한 것**: `inc0=2.5, incTip=-1.5`로 외측 패널에 선형 비틀림을 줬어요.
- **자료 내용**:
  - 워시아웃은 보통 1~2°예요.
  - 시위가 일정한 날개(J-3 Cub 같은)는 워시아웃 효과를 가장 적게 봐요. 직사각형 날개와 약한 테이퍼 날개는 뿌리부터 실속하므로 워시아웃이 필요 없어요.
  - 출처: [Wikipedia – Washout](https://en.wikipedia.org/wiki/Washout_(aeronautics)), [Model Aviation – Understanding Washout](https://www.modelaviation.com/article/understanding-washout)
- **판정**: 개선 필요
- **이유**:
  - 4°는 직사각형 날개에 과해요. 순항(CL 0.43)에서 날개 끝이 거의 0 또는 음의 양력을 내서 스팬 하중이 나빠지고 유도항력이 늘어요.
  - 외측 패널마다 비틀림이 생겨서 출력 지그와 정렬도 복잡해져요.
- **권고**:
  - 0~1.5°로 줄이고 AVL로 스트립 실속 위치를 다시 확인해요. 중앙부가 먼저 실속하면 통과예요.
  - 붐 안쪽 중앙부의 실속 후류가 ∩꼬리로 들어가는지는 저속 비행 로그로 확인해요.
- **우선순위**: 중간. CAD 외측 패널이 확정되기 전에 결정해야 해요.

### 4. 고익 상반각 0°
- **우리가 한 것**: Mugin 방식을 따라 상반각을 0°로 바꿨어요(REV2 D항).
- **자료 내용**:
  - 고익 배치는 그 자체로 상반각 효과가 있어요. 추정치는 출처마다 다른데, 기하 상반각으로 환산해 +1~3°(대부분 약 +2°)에서 3~8°까지 봐요. 그래서 기하 상반각은 조금만 더하면 돼요. ([Peterborough MFC – Equivalent Dihedral](https://peterboroughmfc.org/technical-articles2012/08Dihedral.htm), [angleofattack – dihedral](https://www.angleofattack.com/what-is-dihedral-on-an-aircraft/))
  - MIL-F-8785C 나선 안정성 기준은 "뱅크 2배 시간"이에요. Level 1은 12~20 s 이상, Level 2는 8 s, Level 3는 4 s예요. ([MIL-F-8785C](http://www2.coe.pku.edu.cn/tpic/2011971042474.pdf))
  - AVL의 동체는 slender-body 모델이에요. Drela는 "물체 모델링 경험이 제한적이니 주의하라"고 적었어요. 그래서 고익-동체 간섭에서 나오는 Clβ는 잘 안 잡혀요. ([AVL doc](https://web.mit.edu/drela/Public/web/avl/avl_doc.txt))
- **우리 데이터**: 상반각 2°로 계산한 AVL에서도 나선 고유값이 +0.063(순항, 2배 시간 11 s)과 +0.12(저속, 6 s)였어요. 둘 다 Level 1에 못 미치고, 저속은 Level 2에도 못 미쳐요. 더치롤 ζ 0.18은 충분해요.
- **판정**: 개선 필요(검증). 오토파일럿 비행에서는 문제가 없지만, 수치로 확인하지 않은 상태예요.
  - ArduPilot의 FBWA/AUTO 롤 루프가 약한 나선 불안정을 잡아 줘요.
  - MANUAL 모드나 FC 고장으로 수동 비행할 때는 조종 부담이 커져요.
  - 실제 고익 효과 때문에 Clβ는 AVL 값보다 더 음수일 가능성이 높아요. 즉 실제로는 AVL보다 나을 수 있어요.
- **권고**:
  1. 상반각 0°, 시위 235로 AVL을 다시 돌려요. 동체 위 날개 높이(z)를 정확히 넣어야 해요.
  2. 저속 나선 2배 시간이 4 s 아래로 떨어지면 외측 패널에 1~2° 상반각을 다시 넣어요. 노드 소켓 각도만 바꾸면 돼요.
  3. 시험 계획 T 단계에서 MANUAL 모드는 쓰지 않거나 최소로만 써요. 시험은 FBWA 위주로 해요.
- **우선순위**: 중간. 재해석 자체는 높음이에요(5번 항목 참고).

### 5. AVL 입력과 현재 설계의 불일치
- **우리가 한 것**: AVL과 XFOIL 결과는 computeDesign 스냅샷(b=1800, 시위 245, dih 2)으로 만든 거예요. 그 뒤 설계가 시위 235, dih 0으로 바뀌었어요.
- **판정**: 개선 필요. 검증 결과가 현재 형상을 대표하지 않아요.
- **권고**:
  - `geom.py` 캐시에서 AVL 입력을 자동으로 만들어요(dump_geom.js → run_avl.py).
  - 형상 파라미터(cr, dih, inc, 꼬리 치수)의 해시를 결과 JSON에 기록해요. CAD 빌드 때 해시가 다르면 경고를 띄워요. 멀티 에이전트 작업에서 같은 일이 반복되지 않게 막는 장치예요.
- **우선순위**: 높음

### 6. ∩꼬리 크기 (Vh 0.60, Vv 0.05)
- **우리가 한 것**: 수평꼬리 600×140 mm, Sh 8.4 dm², lh 764 mm, Vh 0.594예요. 수직꼬리는 Sv 5.4 dm², Vv 0.051이에요. AVL 결과는 Cnβ 0.073/rad, Cmα −1.12/rad, 순항 승강타 트림 약 0°였어요.
- **자료 내용**:
  - 일반적인 범위는 Vh 0.5~1.0, Vv 0.03~0.08이에요. 홈빌트 평균은 Vh 0.48, Vv 0.038이고, 글라이더는 0.50과 0.019예요. ([HAW Hamburg – Scholz 꼬리 용적](https://www.fzt.haw-hamburg.de/pers/Scholz/Aero/AERO_PUB_INCAS_TailVolume_Vol13No3_2021.pdf), [Tail sizing notes](https://webpage-a360a5.gitlab.io/pdf/10-TailSizing.pdf))
  - VTOL-plane 트윈붐 연구도 같은 값(Vh 0.6, Vv 0.04)을 썼어요. ([Nugroho 외, Drones/MDPI](https://www.mdpi.com/2504-446X/6/12/392))
- **판정**: 적절. 둘 다 범위 안이고, 트윈붐 VTOL 사례와도 일치해요.
  - Vv 0.05는 GA보다 약간 큰 편이에요. 천이 구간의 측풍과 리프트 모터 블록의 방향 불안정 효과를 생각하면 좋은 여유예요.
- **권고**:
  - 유지해요.
  - 꼬리 AR이 4.3이라 실효 양력 기울기가 날개보다 낮아요. AVL은 이걸 이미 반영했어요.
- **우선순위**: 낮음

### 7. 꼬리 익형 NACA 0009 (저Re 불감대)
- **우리가 한 것**: 꼬리는 NACA 0009이고, 스파가 안 들어가면 0010 → 0012로 두껍게 바꾸게 돼 있어요. 꼬리 시위 140 mm면 실속 속도에서 Re ≈ 9.3만, 순항 16.7 m/s에서 Re ≈ 16만이에요.
- **자료 내용**:
  - NACA 0009은 저Re에서 "dead zone"이 큰 대표적인 예로 꼽혀요. 약 ±3° 범위에서 cl이 0 근처로 붙어 있다가 갑자기 뛰어요. 원인은 층류 박리 기포예요. ([Numerical Validation of NACA 0009, Ultra-low Re](https://www.researchgate.net/publication/353244238_Numerical_Validation_of_NACA_0009_Airfoil_in_Ultra-Low_Reynolds_Number_Flows), [Springer – NACA airfoils at low Re](https://link.springer.com/article/10.1007/s12650-023-00910-w))
- **직접 확인 (XFOIL, Re 100k, NACA 0009)**:

  | 조건 | α 0.5° | α 1.0° | α 1.5° | α 2.0° | α 3.0° |
  |---|---|---|---|---|---|
  | Ncrit 9 (프로젝트 기본) | 0.014 | 0.035 | 0.130 | 0.270 | 0.403 |
  | Ncrit 5 (야외 난류) | 0.091 | 0.173 | 0.240 | 0.291 | 0.384 |
  | 25 % 시위 트립 | 0.055 | 0.111 | 0.166 | 0.221 | 0.331 |

  Ncrit 9에서는 0~1° 구간 기울기가 이론값의 약 1/3이에요. 트립을 넣으면 선형이 되지만 cd는 0.012에서 0.016으로 늘어요.
- **판정**: 개선 필요
- **이유**: 트림 근처(꼬리 받음각 약 0°)에서 승강타와 꼬리 효과가 비선형이 돼요. 그러면 ArduPilot 피치 루프가 작은 진동(헌팅)을 일으키거나 적분기가 크게 쌓일 수 있어요.
  - 실제로는 FDM 출력 표면의 층 자국과 대기 난류가 자연 트립 역할을 해서 많이 완화될 수 있어요.
- **권고**:
  1. 꼬리 두께는 0009 이하로 유지해요. 0012로 두껍게 바꾸면 저Re에서 불감대가 더 나빠지는 경향이 있으니, 스파 여유는 다른 방법으로 확보해요.
  2. 수평꼬리 앞쪽 20~25 % 시위에 0.3~0.5 mm 지그재그 트립 띠를 넣어요. CAD에서 출력 요철로 만들어도 돼요.
  3. XFOIL 꼬리 극곡선을 Ncrit 5와 트립 조건으로 다시 만들어 AVL CDp에 반영해요.
- **우선순위**: 중간

### 8. 정안정 여유 목표 / CG 30 % MAC
- **우리가 한 것**: 첫 비행 CG는 30 % MAC(x=584)예요. SM은 손계산 17.2 %, AVL 22.1 %예요. 로그를 본 뒤 33~35 %까지 옮길 계획이고, 리프트 모터는 CG 기준 대칭으로 배치해요.
- **자료 내용**:
  - DIY UAV의 권장 SM은 5~15 %예요. 20 %를 넘으면 반응이 둔해지고 업 트림 때문에 항력이 늘어요. 첫 비행은 넉넉한 SM이 안전해요. ([UAVMODEL – DIY UAV stability](https://blog.uavmodel.com/diy-uav-airframe-design-wing-loading-aspect-ratio-and-stability-calculations/), [rcplanedesigner – first-flight CG](https://rcplanedesigner.com/airplane-balance/finding-the-first-flight-cg/))
  - QuadPlane에서는 리프트 모터 출력 평균으로 CG를 확인하고, 작은 불균형은 `Q_TRIM_PITCH`로 보정해요. ([ArduPilot QuadPlane tips](https://github.com/ArduPilot/ardupilot_wiki/blob/master/plane/source/docs/quadplane-tips.rst), [ArduPilot discuss – CG](https://discuss.ardupilot.org/t/how-to-find-center-of-gravity/64812))
- **판정**: 첫 비행에는 적절해요. 장기적으로는 개선 여지가 있어요.
  - AVL 기준 22 %는 권장 범위보다 크지만, 순항 승강타 트림이 약 0°라서 트림 항력 손실은 작아요.
  - AVL은 붐, 리프트 모터 포드, 멈춘 프롭(CG 앞쪽 부분은 불안정 방향)을 모델링하지 않았어요. 실제 SM은 AVL과 손계산 사이(17~22 %)로 보는 게 맞아요.
- **권고**:
  1. 30 % MAC로 첫 비행해요.
  2. CG를 뒤로 옮기면 리프트 모터 대칭이 깨져요. 그래서 붐의 모터 위치 조정 범위(예: ±15 mm 슬롯이나 2단 구멍)를 지금 설계에 넣어 두어야 33~35 %로 옮길 수 있어요.
  3. CG 위치를 정할 때는 손계산 NP(보수적 값)를 기준으로 삼아요.
- **우선순위**: 중간. 모터 위치 조정 여유는 CAD 확정 전에 정해야 해요.

### 9. AVL + XFOIL을 검증 수단으로 쓰는 것
- **우리가 한 것**: AVL 3.52(안정 미계수, NP, 고유모드, 조종면)와 XFOIL 6.99(Ncrit 9, Re 60k~300k)를 썼어요. 실속은 임계단면법으로 풀었어요. 유해항력은 CD0 +0.025(붐, 멈춘 프롭, 랜딩기어)로 따로 더했어요.
- **자료 내용**:
  - AVL은 얇은 양력면이 작은 받음각과 옆미끄럼각에 있을 때 가장 잘 맞아요. 두께와 점성은 무시하고, 실속과 박리는 다루지 못해요. 항력은 유도항력만 나와요. ([AVL User Primer](https://web.mit.edu/drela/Public/web/avl/AVL_User_Primer.pdf), [HAW Hamburg – AVL](https://www.fzt.haw-hamburg.de/pers/Scholz/arbeiten/TextBudziak.pdf))
  - 대신 양력, 안정 미계수, 경향 비교에는 쓸 만해서 예비설계 표준 도구로 쓰여요. ([ICAS 2022 potential flow 비교](https://www.icas.org/icas_archive/ICAS2022/data/papers/ICAS2022_0367_paper.pdf))
  - XFOIL은 cl_max를 약 0.2 높게, 실속각은 이르게 예측하는 경향이 있어요. 층류 박리 기포의 위치와 크기도 자주 틀려요. ([XFOIL vs CFD, high-lift low Re](https://www.researchgate.net/publication/297615937_XFOIL_vs_CFD_performance_predictions_for_high_lift_low_Reynolds_number_airfoils))
  - Ncrit 9는 풍동 수준의 난류(약 0.07 %)에 해당해요. 야외 비행 조건에는 5~7이 더 현실적이에요. ([CFD-Online Ncrit](https://www.cfd-online.com/Forums/main/248923-ncrit-glider-xfoil-how-use-gpt4-answer.html), [XFLR5 forum](https://sourceforge.net/p/xflr5/discussion/679396/thread/ba128ef5/))
  - 리프트 모터 4개와 프롭의 항력은 문헌에서 ΔCD0 ≈ 0.02로 잡아요. 프롭이 기류에 수직으로 서면 항력이 최대 30 % 늘고 L/D가 최대 36 % 변해요. ([QuadPlane drag estimation](https://www.researchgate.net/publication/332401319_Estimation_of_Drag_for_a_QuadPlane_Hybrid_Unmanned_Aerial_Vehicle), [Stationary lift propellers – AST](https://www.sciencedirect.com/science/article/pii/S1270963823004492))
- **직접 확인 (SD7062, Re 150k)**: XFOIL cl_max는 Ncrit 9에서 1.60, Ncrit 5에서 1.49예요. 풍동 기준값은 약 1.41이에요. 프로젝트가 풍동값을 쓴 건 옳은 판단이에요.
- **판정**: 적절. 도구 선택과 "XFOIL cl_max는 참고만" 하는 처리는 교과서적이에요. 다만 다음 세 가지는 개선이 필요해요.
  - Ncrit 9 단일 조건만 썼어요.
  - 입력 형상이 현재 설계와 달라요(5번 항목).
  - ΔCD0 0.025는 문헌(0.02)과 비슷하지만, 프롭 정지 방향에 따라 ±30 % 달라질 수 있어요.
- **권고**:
  1. 극곡선을 Ncrit 9, 5, 트립 3세트로 만들고, L/D와 항속은 Ncrit 5 또는 트립 기준으로 보수적으로 잡아요. 출력 표면 거칠기도 고려한 값이에요.
  2. L/D 8 가정은 유지해요.
  3. 첫 비행 뒤에는 ArduPilot 로그(순항 전류, 대기속도, 피치)로 CD0와 NP를 역산해서 모델을 보정해요.
- **우선순위**: 중간

### 10. CFD는 언제 필요한가
- **자료 내용**:
  - VLM은 예비설계의 양력과 안정성 경향에 충분해요.
  - CFD는 큰 받음각, 점성과 박리, 정확한 항력이 필요할 때 써요. 한 비교 연구에서 VLM의 CD0 오차는 63 %, 개선 해석기는 17 %였어요. ([JAFM 2024](https://www.jafmonline.net/article_2498_399ba3a124920d44bb412dcea05a2471.pdf), [Comparative CFD solvers, miniature UAV](https://doi.org/10.3390/engproc2026133140))
  - 트윈붐 푸셔에서는 "프롭–붐–꼬리" 와류 간섭이 보고됐어요. 역V/∩ 꼬리는 이 간섭이 약해지지만 꼬리 아랫면에 흡착 효과가 남아요. ([Twin-boom propeller interaction, EAC-FM 2026](https://www.tandfonline.com/doi/full/10.1080/19942060.2026.2678120), [Twin-boom cargo UAV simulation](https://www.researchgate.net/publication/382014107_Aerodynamic_Simulation_of_a_Cargo_UAV_with_Twin-Boom_and_Rear-Mounted_Propeller))
- **판정**: 적절. 지금 CFD를 하지 않은 것은 맞는 판단이에요. 3.3 kg 취미 기체에서는 첫 비행 로그가 CFD보다 싸고 정확해요.
- **CFD를 쓸 만한 경우** (이 순서로):
  1. 중앙 몸체와 날개 뿌리 블렌드(Mugin식 필렛)의 박리와 항력이 의심될 때. 예를 들어 순항 전류가 예측보다 20 % 넘게 클 때예요.
  2. 호버링 때 13″ 프롭 후류가 날개를 누르는 하향력(download)과 천이 구간의 피치 모멘트를 확인할 때.
  3. 푸셔 후류와 ∩꼬리 간섭 때문에 피치 트림이 스로틀에 따라 크게 바뀌는 게 로그에 보일 때.
- **권고**:
  - 지금은 하지 않아요.
  - 필요해지면 먼저 OpenVSP VSPAERO(패널법 + 액추에이터 디스크)로 프롭 후류 효과를 봐요. 그다음 단계로만 RANS(예: γ-Reθ 천이모델)를 써요.
- **우선순위**: 낮음

### 11. (참고) 실속 후류와 꼬리
- AVL에서 첫 실속 위치는 붐 안쪽 중앙부(2y/b≈0.33)예요. 보조익 효과가 유지된다는 점은 좋아요.
- 다만 박리 후류가 붐 사이의 수평꼬리 쪽으로 흘러가요. 실속 직전에 꼬리 버핏이나 승강타 효과 저하가 생길 수 있어요.
- ∩꼬리가 높아서(hf 180 mm) 대부분 피하겠지만, 저속 시험(T 단계)에서 실속 접근은 고도를 충분히 확보한 뒤에만 해요.
- **우선순위**: 낮음

---

## 요약 표

| # | 항목 | 판정 | 우선순위 |
|---|---|---|---|
| 1 | SD7062 | 적절 | 낮음 |
| 2 | 직사각형 무테이퍼 | 적절 | 낮음 |
| 3 | 워시아웃 4° | 개선 필요 (0~1.5°로) | 중간 |
| 4 | 상반각 0° (고익) | 개선 필요 (재해석으로 확인, 필요 시 외측 1~2°) | 중간 |
| 5 | AVL 입력 불일치 (245/2° 대 235/0°) | 개선 필요 | **높음** |
| 6 | Vh 0.60 / Vv 0.05 | 적절 | 낮음 |
| 7 | 꼬리 NACA 0009 저Re 불감대 | 개선 필요 (트립, 두께 유지) | 중간 |
| 8 | SM / CG 30 % MAC | 첫 비행 적절, 모터 위치 조정 여유 필요 | 중간 |
| 9 | AVL+XFOIL 검증 | 적절 (Ncrit 5/트립 추가) | 중간 |
| 10 | CFD | 지금은 불필요 (적절) | 낮음 |
| 11 | 실속 후류와 꼬리 | 참고 | 낮음 |
