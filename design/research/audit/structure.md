# 구조 감사 (structure)

대상: 카본 붐·스파 크기, 붐 강성·진동, 일반 PLA 사용(열·크리프·취성·UV), 일반 PLA 얇은 외피와 LW-PLA 베이스 모드 비교, 나사 결합과 접착 결합, 날개 뿌리 일체화.
확인한 프로젝트 값: `cad/geom_1800.json`(computeDesign 결과), `cad/parts_wing.py`, `cad/parts_nodes.py`, `cad/iface_wing_fus.py`, `cad/cadlib.py`, `cad/REV2_REQUIREMENTS.md`, `build_guide.html`, `research/gap_analysis.md`, `vtol_docs/vtol_dataset.json`.
작성일: 2026-10-04. CAD는 다른 작업이 수정하는 중이라 `out/manifest.json`은 개정 2 이전 값일 수 있습니다.

## 요약표

| # | 항목 | 판정 | 우선순위 |
|---|---|---|---|
| 1 | 붐 튜브 Ø20×1 강도 | 적절 | 낮음 |
| 2 | 붐 굽힘 강성과 진동수 (fn 약 33 Hz) | 개선 필요 | 높음 |
| 3 | 붐을 PLA 마찰 클램프로만 고정 | 개선 필요 | 높음 |
| 4 | 노드블록과 센터바디 사이 비틀림 경로 (스파 회전 미고정) | 잘못됨 | 높음 |
| 5 | 외측 스파 Ø10×1 (여유 4 %), 튜브 종류 미지정 | 개선 필요 | 높음 |
| 6 | 일반 PLA: 열·크리프 | 개선 필요 | 높음 (여름) |
| 7 | 일반 PLA: UV·취성·피로 | 개선 필요 | 중간 |
| 8 | 일반 PLA 0.44 mm 외피와 LW-PLA 비교 | 개선 필요 | 중간 |
| 9 | 모든 결합을 나사로 | 개선 필요 | 중간 |
| 10 | 인서트 구멍 Ø4.2와 보스 | 적절 (불일치 1건) | 낮음 |
| 11 | 날개 뿌리 일체 센터바디 | 적절 | 낮음 |
| 12 | 문서 불일치 (조립 안내에 접착 설명이 남아 있음) | 개선 필요 | 중간 |

---

## 1. 붐 튜브 Ø20×1 강도

- **우리가 한 것**: 붐은 Ø20/18 카본 튜브이고 길이는 1304 mm입니다. 계산 굽힘 모멘트는 21.0 N·m, 응력은 78 MPa입니다(허용 350 MPa). 최대 추력에서 모터가 기울어지는 양은 0.47°입니다(기준 ≤ 0.75°). 조립 안내서는 롤랩 튜브를 권장합니다.
- **자료 내용**:
  - 3 kg급 VTOL에는 Ø10~16 mm 튜브가 흔히 쓰입니다([Zbotic](https://zbotic.in/how-to-build-a-vtol-drone-fixed-wing-meets-multirotor/), 신뢰도 낮은 출처).
  - 우리 데이터셋의 산업용 기체는 붐 지름이 날개폭의 약 0.8~2.4 %입니다. YANGDA FW-250은 2500 mm에 Ø38(12 kg), VolJet VT5는 2700 mm에 Ø40, InnoVTOL-3s는 3050 mm에 Ø25입니다. 우리는 1800 mm에 Ø20으로 1.1 %라서 범위 안에 있습니다.
- **판정**: 적절. 강도 여유가 큽니다. 강도보다는 강성과 진동이 문제입니다(2번 참고).
- **권장**: 그대로 둡니다. 붐은 롤랩(±45° 층 포함) 튜브로 산다고 부품표에 확실히 적어 두세요.
- **우선순위**: 낮음

## 2. 붐 굽힘 강성과 진동수

- **우리가 한 것**: 앞쪽 외팔(437 mm)과 모터 질량으로 계산한 1차 굽힘 진동수는 32.9 Hz입니다. 호버 회전수 1P는 74.5 Hz(약 4470 rpm)로 추정했습니다. 판정식 `nHov/fn ≥ 1.4`로 통과시켰습니다. 즉 붐이 회전수보다 낮은 진동수를 갖도록 한 설계입니다. 이 계산은 노드블록이 완전히 단단하다고 가정합니다.
- **자료 내용**:
  - 회전수가 구조 고유진동수를 지나가면 진동이 커집니다. 실제로 1900 rpm(31.7 Hz)에서 고유진동수 31.66 Hz와 겹쳐 공진한 드론 사례가 있습니다([IOP 논문](https://iopscience.iop.org/article/10.1088/1757-899X/1009/1/012059/pdf), [UAVMODEL](https://blog.uavmodel.com/fpv-drone-frame-resonance-analysis-blackbox-frequency-plot-arm-stiffness-and-vibration-mode-elimination-2026-guide/)).
  - 날개에 매단 긴 카본 막대 끝에 앞 모터를 단 쿼드플레인은 풀스로틀에서 심하게 떨렸습니다. 동체를 가로지르는 스파로 바꾸자 해결됐습니다([Zbotic 사례 요약](https://zbotic.in/how-to-build-a-vtol-drone-fixed-wing-meets-multirotor/)).
  - ArduPilot은 날개, 프레임, 마운트의 비틀림과 휨을 최소로 하라고 합니다([ArduPilot Building a QuadPlane](https://ardupilot.org/plane/docs/quadplane-building.html), [Tuning](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html)).
  - Eclipson E-VTOL은 FFT 로그에서 19 Hz 구조 공진을 찾아 보강했습니다(`gap_analysis.md` G-플러터 항목).
- **판정**: 개선 필요.
  - 33 Hz는 시동 후 저스로틀 구간(대략 2000~2500 rpm, 33~42 Hz)과 겹칩니다. 착륙 직전과 스풀업 때 공진을 지나갑니다.
  - PLA 노드블록과 클램프가 실제로는 조금 휘기 때문에 실제 fn은 계산값보다 더 낮을 것입니다.
- **권장**:
  1. 붐을 Ø25/23으로 키우면 fn이 약 47 Hz가 되고 붐당 약 +32 g입니다. Ø25/22(벽 1.5 mm)로 키우면 약 55 Hz입니다. 다만 1P(75 Hz)보다 높게 만들 수는 없으니, 저스로틀 영역에서 멀리 떼는 것이 목적입니다.
  2. 크기를 바꾸든 안 바꾸든 T1~T2 단계에서 다음을 반드시 하세요.
     - 붐 끝을 두드려 스마트폰 진동 앱으로 fn을 실측합니다.
     - 묶어 둔 상태에서 스로틀을 천천히 올리며 ArduPilot FFT·배치 샘플러 로그를 남깁니다.
     - 공진 구간이 있으면 Q_M_SPIN_MIN을 그 위로 올리고, 하모닉 노치(INS_HNTCH_*, RPM 또는 스로틀 기반)를 켭니다.
  3. 프롭 밸런싱은 필수입니다. 1P 가진이 이 모드를 직접 흔듭니다.
- **우선순위**: 높음

## 3. 붐 고정 방식 (PLA 마찰 클램프)

- **우리가 한 것**: 붐은 노드블록에 붙은 PLA 안장과 아래 캡 2개로 잡습니다. 캡마다 M3×8 2개로 조이고, 마찰로만 고정합니다. 모터 3° 바깥 기울임은 구입한 알루미늄 클램프 마운트를 붐 둘레로 돌려 맞추는 구조입니다.
- **자료 내용**:
  - PLA는 유리전이온도(55~65 °C)보다 훨씬 낮은 온도에서도 오래 하중을 받으면 크리프가 생깁니다([arXiv 2302.11240](https://arxiv.org/abs/2302.11240v2), [How-To Geek](https://www.howtogeek.com/pla-creep-what-every-3d-printer-owner-needs-to-know/)).
  - 나사 체결부는 크리프, 진동, 열 때문에 예압을 잃습니다([insertguide](https://insertguide.com/guides/why-heat-set-inserts-fail-in-3d-printed-parts/)).
  - 프린트 부품이 카본을 조일 때는 홈에 O링을 넣어 직접 닿지 않게 하는 방법이 쓰입니다([Instructables 3D Printed & CF Quad](https://www.instructables.com/3D-Printed-Carbon-Fiber-QuadCopter/)).
  - 인발(pultruded) 튜브는 잘 쪼개지고 눌려 찌그러집니다([Easy Composites](https://www.easycomposites.co.uk/learning/carbon-fibre-tubes-explained)).
  - ArduPilot은 모터 각도가 몇 도만 틀어져도 요 제어가 크게 나빠진다고 합니다([ArduPilot Building](https://ardupilot.org/plane/docs/quadplane-building.html)).
- **판정**: 개선 필요. 크리프로 조임이 풀리면 붐이 자기 축으로 돌 수 있고, 그러면 3° 기울임과 좌우 대칭이 틀어집니다. 비행 중이나 더운 날 보관한 뒤에 조용히 생기는 고장입니다.
- **권장**:
  1. 붐마다 회전과 미끄럼을 막는 고정을 하나 넣으세요. 노드블록과 붐을 관통하는 M3 볼트(붐 안에 크러시 슬리브)를 쓰거나, 붐과 안장 사이를 에폭시로 붙입니다. 붐은 분해할 일이 거의 없으므로 접착해도 정비성 손해가 작습니다.
  2. 모터 마운트 클램프 위치와 붐 회전 위치에 페인트 마커로 기준선을 긋고, 비행 전 점검표에 넣으세요.
  3. 노드블록과 캡은 PETG, ASA, PA-CF 같은 내열 재료로 바꾸는 것을 검토하세요(6번 참고).
- **우선순위**: 높음

## 4. 노드블록과 센터바디 사이 비틀림 경로

- **우리가 한 것**: 중앙 스파 Ø16/14는 두 노드블록 소켓 사이에 축 방향으로만 갇혀 있고 회전은 막혀 있지 않습니다(`parts_nodes.py`: "slip fit, trapped"). 노드블록은 안쪽 혀 2개와 M3×8로 날개 C3/C1 외피에 고정됩니다. C3/C1은 다시 혀와 M3×8로 센터바디 스텁(y ±104)에 고정됩니다. 뒤봉은 Ø4 하나입니다.
- **자료 내용**:
  - ArduPilot은 쿼드플레인이 멀티콥터보다 덜 단단해서 비틀림을 따져야 한다고 합니다. 날개가 비틀려 프레임이 비틀리면 요 치우침과 전력 낭비가 생기고, 대각선 모터 쌍이 무게를 받을 때 추력 방향이 틀어진다고 합니다([QuadPlane Tips](https://ardupilot.org/plane/docs/quadplane-tips.html), [Building](https://ardupilot.org/plane/docs/quadplane-building.html)).
  - 꼬리나 날개 결합부에 유격이 있으면 포포이징이 크게 나빠진다는 보고가 있습니다([ArduPilot Discourse](https://discuss.ardupilot.org/t/vtol-quad-plane-transition-porpoising/42514)).
  - 인발 튜브는 비틀림 강도가 매우 약합니다([NitPro](https://www.nitprocomposites.com/blog/is-pultruded-or-roll-wrapped-carbon-fiber-better-for-your-application)).
- **판정**: 잘못됨. 호버 피치 제어에서 앞뒤 모터 추력 차이가 생기면 노드에 피치 모멘트가 걸립니다. 한쪽 모터가 최대 16 N일 때 약 3~7 N·m입니다. 이 모멘트가 회전이 막히지 않은 둥근 스파를 거치지 못하고, 얇은 PLA 외피(0.44 mm)와 M3×8 겹침 이음 두 군데를 지나 센터바디로 갑니다.
  - 외피 상자만으로 계산한 비틀림 강성은 약 120 N·m²/rad입니다. 노드에서 스텁까지 0.2 m 구간에서 3.6 N·m를 받으면 약 0.3°가 비틀립니다. 이음의 유격과 크리프는 이 계산에 들어 있지 않습니다.
  - 나사 하나에는 대략 100~200 N이 걸립니다. 설계에서 가정한 인서트 인발 150 N과 비슷한 수준입니다.
- **권장**:
  1. 중앙 스파를 노드블록과 센터바디에서 회전하지 않게 고정하세요. 방법은 반경 방향 M3 핀 볼트, D컷 튜브, 에폭시 중 하나입니다. 그래야 카본 튜브가 비틀림 주 경로가 됩니다. 중앙 스파는 반드시 롤랩(±45° 층)이어야 합니다.
  2. 뒤봉 Ø4 단봉을 Ø8/6 튜브로 키우고 양 끝을 고정하세요. 스파와의 간격 82 mm를 이용해 두 튜브가 비틀림을 짝힘으로 받게 합니다(추가 약 +10 g).
  3. `gap_analysis.md` G1 시험에 항목을 추가하세요. 노드에 피치 모멘트를 걸고 모터판 앞뒤 각도 변화가 0.5° 이하인지 확인합니다.
- **우선순위**: 높음

## 5. 날개 스파 크기와 튜브 종류

- **우리가 한 것**: 6 g 극한하중(제한 4 g × 1.5), 튜브가 굽힘을 100 % 받는다는 가정으로 크기를 정했습니다.
  - 외측 스파 Ø10/8: 접합부 모멘트 19.4 N·m에서 335 MPa입니다. 허용 350 MPa라서 여유가 4 %입니다.
  - 중앙 스파 Ø16/14: 263 MPa입니다.
  - 외측 스파는 노드 소켓에 30 mm 삽입되고, 지압은 약 13 MPa입니다(허용 15 MPa).
  - 튜브 종류(인발 또는 롤랩)는 붐에만 적혀 있습니다.
- **자료 내용**:
  - 3점 굽힘 시험에서 롤랩 튜브는 약 200 kg에서, 인발 튜브는 약 140 kg에서 파손됐습니다. 인발 튜브는 후프 섬유가 없어서 눌려 찌그러지고 쪼개지기 쉽습니다([Easy Composites](https://www.easycomposites.co.uk/learning/carbon-fibre-tubes-explained), [CFRP T-Star](https://www.cfrp-tstar.com/carbon-fiber-tube-manufacturing-guide/)).
  - 조이너는 하중을 스파로 가장 직접 넘겨야 합니다([KITPLANES](https://www.kitplanes.com/design-process-cantilever-wings/), [RCU 포럼](https://www.rcuniverse.com/forum/aerodynamics-76/11587543-wing-tube-location.html)).
- **판정**: 개선 필요.
  - 외측 스파는 여유가 거의 없습니다. 게다가 소켓 끝은 응력이 몰리는 곳이라 실제 파손은 이론값보다 낮은 하중에서 일어납니다. 인발 튜브를 쓰면 위험이 더 커집니다.
  - 30 mm(3D) 삽입은 짧은 편입니다.
- **권장**:
  1. 외측 스파를 Ø12/10으로 바꾸세요. 응력이 약 221 MPa로 내려가고 무게는 한쪽 +5 g뿐입니다. 날개 두께 여유는 28.8 mm라서 충분합니다.
  2. 소켓 삽입을 50 mm(약 5D) 이상으로 늘리세요. 소켓 끝 안쪽에 카본이나 알루미늄 플러그를 넣어 찌그러짐을 막으세요.
  3. 부품표에 "스파·붐 = 롤랩, 뒤봉·힌지봉 = 인발 가능"이라고 적으세요.
- **우선순위**: 높음

## 6. 일반 PLA: 열과 크리프

- **우리가 한 것**: 프린트 부품 전부를 일반 PLA 한 가지로 정했습니다. 예외는 카본과 구입품뿐입니다.
- **자료 내용**:
  - PLA는 Tg가 55~65 °C이고 HDT는 45~60 °C입니다. 실제 사용 한계는 녹는점이 아니라 연화와 크리프가 정합니다([JLC3DP](https://jlc3dp.com/blog/pla-temperature-resistance), [Rapid-Protos](https://www.rapid-protos.com/pla-melting-point/)).
  - 짙은 색은 햇볕에서 휠 만큼 뜨거워지고, 여름 차 트렁크에서는 금방 변형됩니다([RCTech](https://www.rctech.net/forum/3d-printing-forum/1103897-pla-bodies-parts-sun.html), [Maker Myths](https://makermyths.com/why-pla-prints-look-great-but-fail-in-hot-cars/)).
  - 3DLabPrint는 PLA가 약 50 °C에서 물러지니 햇볕과 차 안을 피하라고 합니다. 대신 PLA는 단단해서 높은 G에 강하다고 평가합니다. PETG는 더 잘 휘고 접착이 어려워 모터 마운트 정도에만 권합니다([3DLabPrint](https://3dlabprint.com/faq/materials-for-3d-printing-planes/)).
  - Flightory Stork는 외피에 LW-PLA나 LW-ASA를 쓰고, 힘 받는 부품에는 PC나 PETG를 섞습니다([Flightory Stork](https://flightory.com/product/stork/)).
  - 어닐링(90 °C, 2 h)을 하면 47 °C에서 크리프 저항이 1.85배가 됩니다. 대신 1~2 % 수축하고 휠 수 있습니다([ScienceDirect 2025](https://www.sciencedirect.com/science/article/abs/pii/S0997753825002475), [Prusa](https://blog.prusa3d.com/how-to-improve-your-3d-prints-with-annealing_31088/)).
- **판정**: 개선 필요. 외피에 PLA를 쓰는 것은 업계 관행에 맞습니다. 하지만 클램프, 노드블록, 인서트 보스처럼 계속 예압을 받는 부품은 한국 여름(차 안 60 °C 이상, 햇볕 아래 짙은 색 표면 50 °C 이상)에 크리프로 풀릴 위험이 있습니다.
- **권장**:
  1. 흰색이나 밝은 색 PLA를 쓰세요.
  2. 운용 규칙을 정하세요. 차 안에 두지 않고, 현장에서는 그늘이나 반사 덮개를 씁니다. 더운 날 뒤에는 모터 기울기와 붐 기준선을 다시 확인합니다.
  3. "단일 재료" 원칙에 예외를 하나 두는 것을 권합니다. 노드블록, 붐 클램프 캡, 방화벽, 착륙장치 마운트만 PETG, ASA, PA-CF로 뽑습니다. 이 부품들은 나사 결합이라 PETG의 접착성 문제가 없습니다.
  4. 예외를 두지 않는다면 작고 꽉 찬 부품만 어닐링하세요. 수축을 미리 보정해야 합니다. 얇은 외피는 휘므로 어닐링하지 않습니다.
- **우선순위**: 높음 (여름 운용 전까지)

## 7. 일반 PLA: UV, 취성, 피로

- **자료 내용**:
  - PLA는 UV와 습도에 열화됩니다. 짧은 노출만으로도 인장강도와 연신율이 떨어지고 깨지기 쉬워집니다([ResearchGate: UV on PLA](https://www.researchgate.net/publication/321471203_Influence_of_ultraviolet_on_polylactide_degradation), [PMC 풍화 연구](https://pmc.ncbi.nlm.nih.gov/articles/PMC13056960/)).
  - 프린트한 PLA는 노치나 구멍에서 거의 변형 없이 취성 파괴됩니다. 핀 하중을 받는 구멍 시편에서는 층 사이 파괴가 피로 수명을 크게 줄입니다([PMC 핀 하중 피로](https://pmc.ncbi.nlm.nih.gov/articles/PMC11595828/), [ResearchGate 피로](https://www.researchgate.net/publication/326892785_On_the_fatigue_strength_of_3D-printed_polylactide_PLA)).
  - 프린트 VTOL 제작자들은 프린트 재료가 폼보다 충격에 약하다고 지적했습니다([HN: 3D printed VTOL](https://news.ycombinator.com/item?id=44241278)).
- **판정**: 개선 필요. 인서트 구멍과 나사 구멍이 많은 설계는 진동 피로에서 약점이 됩니다(2번의 붐 진동과 함께 봐야 합니다).
- **권장**:
  1. 하중 받는 부품은 하중 방향이 층선을 따라가게 출력 방향을 정하세요. 특히 노드블록과 혀를 확인합니다.
  2. 구멍 주변에 벽 3~4줄과 수정자 볼륨을 주세요(Stork와 eXplora 방식, `gap_analysis.md` 106행).
  3. UV 차단 투명 코팅이나 밝은 색 도장을 하고, 실내에 보관하세요.
  4. 착륙 사고 뒤에는 인서트 보스와 혀에 균열이 있는지 점검하세요.
- **우선순위**: 중간

## 8. 일반 PLA 0.44 mm 외피와 LW-PLA 베이스 모드

- **우리가 한 것**: 날개 외피는 일반 PLA 단일 벽 0.44 mm에 내부 리브와 웨브를 넣었습니다. 나사 자리 때문에 베이스 모드는 쓰지 않습니다. 현재 CAD 무게 추정은 약 4 kg이고 목표는 3.3 kg입니다.
- **자료 내용**:
  - LW-PLA는 0.45~0.54 g/cm³로, 일반 PLA(1.24)의 약 절반 무게입니다([Bambu 포럼 비교](https://forum.bambulab.com/t/printing-with-lightweight-pla-lw-pla-part-1-filament-comparison/9297), [Fabbaloo 현장 시험](https://www.fabbaloo.com/news/3d-print-materials-count-a-field-test-of-lightweight-pla)).
  - 같은 날개를 PLA로 뽑으면 600 g, LW-PLA로 뽑으면 372 g이었습니다(Fabbaloo).
  - Eclipson E-VTOL-1의 프린트 무게는 PLA 550 g, LW-PLA 300 g이고, 이륙 무게는 각각 1100 g과 800 g입니다([Eclipson E-VTOL-1](https://www.eclipson-airplanes.com/e-vtol-1)).
  - LW-PLA는 덜 단단하고, 습기에 민감하며, 충격에 약합니다([3DLabPrint](https://3dlabprint.com/faq/materials-for-3d-printing-planes/), [HN](https://news.ycombinator.com/item?id=44241278), [Aeromodellers 포럼](https://www.aeromodellers.co.uk/forum/rc-techstuff/34167-printing-with-light-weight-pla?start=15)).
  - 산업형 프린트 VTOL(Stork 등)은 외피를 LW 재료로 뽑습니다([Flightory](https://flightory.com/product/stork/)).
- **판정**: 개선 필요.
  - 날개 외피 면적은 약 0.86 m²입니다. 일반 PLA 0.44 mm면 약 470 g, LW-PLA 같은 두께면 약 200 g입니다. 날개에서만 약 250~270 g, 동체와 꼬리까지 합치면 약 350~400 g 차이가 납니다. 현재 초과분 약 0.7 kg의 절반쯤입니다.
  - 반면 일반 PLA는 더 단단하고(플러터와 찌그러짐에 유리), 인서트를 박기 좋고, 고장 원인이 하나 적어서 시험 단계(T0~T8)에는 장점이 있습니다.
- **권장**: 1호기는 일반 PLA로 시험합니다. 무게가 3.3 kg 목표를 넘으면 2호기부터 다음을 적용하세요.
  1. 날개와 꼬리의 외피만 LW-PLA로 바꿉니다.
  2. 인서트 패드, 혀, 리브는 일반 PLA 별도 부품으로 만들거나 멀티 재료로 출력합니다.
  - 지금 바로 할 일은 CAD 무게 결산에서 외피 무게를 따로 표시해 판단 근거로 삼는 것입니다.
- **우선순위**: 중간

## 9. 모든 결합을 나사로 (접착 없음)

- **우리가 한 것**: 모든 결합이 M3 인서트와 3가지 길이의 나사이고, 곧게 들어가는 겹침 이음입니다. 날개는 240 mm 이하 조각 여러 개로 나뉩니다. 현재 manifest(개정 전)에는 나사 약 78개, 인서트 약 115개가 기록되어 있습니다.
- **자료 내용**:
  - 상용 프린트 비행기(Eclipson, 3DLabPrint, Flightory)는 조각을 CA로 붙입니다. 나사는 떼어야 하는 곳에만 씁니다([3DLabPrint](https://3dlabprint.com/faq/materials-for-3d-printing-planes/), [Flightory Stork](https://flightory.com/product/stork/), [Model Aviation](https://www.modelaviation.com/3d-printing-rcaircraft)).
  - Eclipson E-VTOL-1은 CA에 더해 M2 나사 46개와 M3 나사 8개를 씁니다([Eclipson](https://www.eclipson-airplanes.com/e-vtol-1)).
  - 프린트 VTOL 제작자는 다음에는 도브테일이나 클립 결합을 쓰겠다고 했습니다([HN](https://news.ycombinator.com/item?id=44241278)).
  - PLA 인서트 결합은 크리프, 진동, 반복 분해로 예압을 잃습니다([insertguide](https://insertguide.com/heat-set-insert-falling-out/), [insertguide FAQ](https://insertguide.com/faq/should-i-use-heat-set-inserts-in-load-bearing-3d-printed-parts/)).
  - 결합부에 유격이 있으면 포포이징이 나빠집니다([ArduPilot Discourse](https://discuss.ardupilot.org/t/vtol-quad-plane-transition-porpoising/42514)).
- **판정**: 개선 필요.
  - 장점: 부서진 조각만 바꿀 수 있어 시험 단계에 좋습니다.
  - 단점 1: 무게입니다. 인서트 약 0.35 g, M3×8 약 0.8 g에 패드와 보스를 더하면 100~150 g입니다.
  - 단점 2: 이음마다 강성이 끊기고 유격이 생깁니다. 특히 날개 비틀림 경로에서 문제가 됩니다(4번).
  - 단점 3: 크리프로 풀립니다.
- **권장**: 혼합 방식을 쓰세요.
  1. 정비 때 떼는 이음만 나사로 둡니다. 외측 패널과 노드, 중앙날개와 센터바디, 꼬리, 해치가 여기에 해당합니다.
  2. 한 패널 안의 조각 이음(OL1~OL3, OR1~OR3)은 CA나 에폭시로 붙여 패널 하나로 만듭니다.
  3. 카본과 PLA 사이(붐, 스파 고정)는 에폭시로 붙입니다.
  4. 나사 결합으로 남는 곳은 비행 전 점검표에 넣고, 기준선 표시를 하고, 10비행마다 토크를 다시 확인합니다.
  - "전부 나사" 원칙을 유지한다면, 최소한 날개 비틀림 경로의 이음에는 정렬 핀을 넣어 유격을 없애세요.
- **우선순위**: 중간

## 10. 인서트 구멍 Ø4.2와 보스

- **우리가 한 것**: 구멍 Ø4.2에 1 mm 모따기, 깊이 6.7 mm 막힌 구멍입니다. 설계상 인서트 하나의 인발력은 150 N으로 잡았습니다. REV2_REQUIREMENTS H는 보스 지름을 8 mm 이상으로 정했지만, `cadlib.py`는 `INSERT_WALL = 1.6`이라 `INSERT_BOSS_D = 7.4`입니다.
- **자료 내용**:
  - CNC Kitchen 시험에서 CAD Ø4.2는 출력하면 약 4.0이 되고, 최대 강도(약 1400 N)의 약 90 %가 나옵니다. Ø4.3을 넘으면 강도가 급격히 떨어집니다([CNC Kitchen](https://www.cnckitchen.com/blog/are-our-heat-set-insert-datasheets-wrong), [CNC Kitchen 비교](https://www.cnckitchen.com/blog/threaded-inserts-for-3d-prints-cheap-vs-expensive)).
  - 장기적으로는 크리프와 보스 지지가 강도를 좌우합니다([insertguide](https://insertguide.com/guides/pull-out-strength-heat-set-inserts-3d-printed-parts/)).
- **판정**: 적절. Ø4.2와 막힌 구멍은 자료와 일치합니다. 150 N 설계값도 크리프를 생각하면 적절히 보수적입니다. 단, 보스 지름 7.4(코드)와 8(요구사항)이 서로 다릅니다.
- **권장**:
  1. `INSERT_WALL`을 2.0(보스 8.2)으로 맞추거나, 요구사항을 7.4로 고치세요.
  2. 프린터별로 Ø4.0~4.4 시험편을 한 번 뽑아 Ø4.2가 맞는지 확인하세요.
- **우선순위**: 낮음

## 11. 날개 뿌리 일체 센터바디

- **우리가 한 것**: 동체 가운데 조각과 날개 뿌리 스텁(y ±104)을 한 부품으로 만들었습니다. 중앙 스파 Ø16(612 mm)과 뒤봉이 센터바디를 끊김 없이 지나 양쪽 노드블록까지 이어집니다. 새들 볼트는 없앴습니다.
- **자료 내용**:
  - 외팔보 날개에서 가장 중요한 일은 동체를 가로질러 굽힘 모멘트를 전부 넘기는 것입니다. 중앙 통과 구간이 가장 큰 모멘트를 받습니다([KITPLANES](https://www.kitplanes.com/design-process-cantilever-wings/), [AeroToolbox](https://aerotoolbox.com/wing-structural-design/)).
  - 날개를 지지대에 매단 막대로 바꾸었을 때 진동이 생겼고, 동체를 가로지르는 스파로 바꾸어 해결한 쿼드플레인 사례가 있습니다([Zbotic](https://zbotic.in/how-to-build-a-vtol-drone-fixed-wing-meets-multirotor/)).
  - ArduPilot은 날개-동체 결합부의 강성이 포포이징에 영향을 준다고 합니다([Discourse](https://discuss.ardupilot.org/t/vtol-quad-plane-transition-porpoising/42514)).
- **판정**: 적절.
  - 굽힘은 연속 스파가 받고, 스텁 이음(y ±104)은 전단과 비틀림만 받습니다. 붙임각이 출력 형상으로 정해지므로 정렬 오차도 줄어듭니다.
  - 주의할 점이 두 가지 있습니다. 비틀림은 아직 이음을 통해서 넘어갑니다(4번에서 해결). 또 센터바디는 큰 부품이라 사고 때 다시 뽑는 시간이 깁니다.
- **권장**:
  1. 센터바디 안의 스파 슬리브에 회전 고정을 넣으세요(4번).
  2. 센터바디 출력 설정(벽 3줄 이상, 필렛부 수정자)을 문서로 고정하세요.
  3. 운반할 때 센터바디, 중앙날개, 붐이 한 덩어리(약 0.6 m × 1.3 m)가 되는지 확인하세요.
- **우선순위**: 낮음

## 12. 문서 불일치

- **확인 내용**: `build_guide.html`에는 아직 다음 서술이 남아 있습니다.
  - "조각마다 10 mm 겹침 칼라를 두고 CA/에폭시 접착"
  - "중앙날개: 조각을 스파에 끼우고 CA, 슬리브는 5분 에폭시"
  - "붐 리브를 중앙 스파 양 끝에 에폭시"
  - 무게 계산 항목 "접착제·볼트·인서트 8 %"
  - 이 내용은 REV2(전부 나사, 일반 PLA)와 맞지 않습니다. `manifest.json`에도 개정 전 부품(fus_bat_tray, fus_saddle_fc)이 남아 있습니다.
- **판정**: 개선 필요. 제작자가 문서대로 조립하면 설계 의도와 다르게 만들게 됩니다.
- **권장**: CAD 개정이 끝난 뒤 조립 안내서의 결합 방법, 재료, 무게 결산을 다시 만드세요. 9번의 혼합 방식을 채택하면 그 내용을 반영합니다.
- **우선순위**: 중간

---

## 지금 할 일 (우선순위순)

1. 중앙 스파와 뒤봉의 회전 고정을 넣고, 뒤봉을 Ø8/6 튜브로 바꿉니다(4번).
2. 붐 고정에 회전 방지 볼트나 에폭시를 넣고 기준선을 표시합니다(3번).
3. 외측 스파를 Ø12/10 롤랩으로 바꾸고 소켓 삽입을 50 mm 이상으로 늘립니다(5번).
4. 붐 fn을 실측하고 묶은 상태에서 스로틀 스윕 FFT를 봅니다. 필요하면 Ø25 붐, SPIN_MIN, 노치를 적용합니다(2번).
5. 열 대책을 세웁니다. 밝은 색을 쓰고, 운용 규칙을 정하고, 클램프와 노드는 PETG나 ASA 예외를 검토합니다(6번).
6. 그 다음: 혼합 결합(9번), LW-PLA 외피 2호기 계획(8번), 문서 정리(12번), 보스 지름 통일(10번).
