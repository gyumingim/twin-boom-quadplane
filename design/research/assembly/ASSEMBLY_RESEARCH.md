# 조립 방식 · 붐 클램프 설계 조사 종합 (조사 담당, 2026-10-07)

- 범위: 형상이 아니라 **부품끼리 잇는 방식**, 특히 **카본 붐을 잡는 PLA 부품(노드 클램프)** 과 **리프트 모터 → 붐 장착**.
- 대상 기체: 2050 mm 트윈붐 쿼드플레인, 약 8.5 kg, T-MOTOR MN501-S 360KV × 4 + 18″ 프롭, 카본 붐 Ø25 × 벽 1.0(geom `boom.OD 25, t 1`), 일반 PLA만, M3 × 8/12/20 + 열압입 인서트만, 접착 없음, 출력물 ≤ 240 mm.
- 이 문서는 **조사 결과**다. 설계 파일은 고치지 않았다(다른 워크플로가 `parts_tail.py` 작업 중). 바꿀 것은 "제안"이며, 공용 파일(iface·geom) 변경은 통합 담당 몫이고, 요구사항에 걸리는 것은 `CHANGE_REQUESTS.md` 후보다.
- 표기: 출처에 적힌 값은 그대로 쓴다. 우리 기체로 옮긴 값, 손계산 값, 검색 요약으로만 본 값은 **추정**. 정해지지 않은 값은 **[확인 필요]**.
- 근거 파일(같은 폴더): `commercial_tube_clamps.md`, `commercial_vtol_boom_joints.md`, `community_clamp_tips.md`, `engineering_clamp_rules.md`, `open_source_printable_designs.md`, `rest_of_airframe_joints.md`, `gap_completeness.md`, `verify_*.md`(검증 기록).
- 비교한 현재 설계: `design/cad/parts_nodes.py`, `iface_wing_node.py`(`node_clamps`), `reviews/rev3_1_nodes_review.md`, `reviews/rev3_1_integration_build.md`, `iface_tail.py`, `iface_gear.py`, `iface_wing_fus.py`, `parts_fus_hatch.py`, `out/nodes_summary.json`.

## 1. 요약 — 붐 클램프 · 모터 마운트 핵심 규칙 8개

1. **모터 하중 경로에 PLA를 넣지 않는다.** 모터는 구입 금속 마운트로 붐에 바로 단다. 출력 플라스틱 모터 마운트가 튜브 앞에서 몇 번 비행 만에 진동 피로로 깨진 사례가 있다(Perth UAV Mini Talon). MN501-S는 18×6.1 최대 스로틀에서 86.2 °C(제조사)라서, PLA(유리전이 약 60 °C)는 모터에서 떨어진 붐 구간만 잡는다. 지금 방침(구입 마운트 + PLA 노드는 붐 뿌리 쪽)이 맞다.
2. **회전은 형상으로 막고, 나사는 잠그기만 한다.** 붐이 클램프 안에서 1~2°만 돌아도 요 권한이 크게 바뀐다(ArduPilot 문서 "A degree or two miss-alignment … can be significant", Arrow Air "A few degrees … can eliminate yaw authority"). 마찰만 쓰는 클램프는 실제로 풀리고 돌았다(ZDRONA: 볼트가 풀려 프롭이 돌아감, UWARG: 마운트가 미끄러짐). PLA는 크리프로 예압이 줄어든다(Prusa 포럼, MDPI 온도 사이클 시험). → **B1 회전 고정 핀을 "자리만"에서 실제 핀으로 바꾸는 것**을 권한다: 붐 아래 벽 한 겹에 Ø3.5 구멍 1개 + 캡에서 올라오는 핀(4.1절).
3. **캡이 붐을 실제로 누르게 틈을 키운다.** 지금은 홈 Ø25.2(붐 + 0.2) + 분할면 틈 `CAP_GAP` 0.3이다. 캡이 붐에 닿기까지 0.2 mm를 움직이면 남는 틈이 **0.1 mm**뿐이다(코드에서 계산, 4.1절). 출력 오차가 0.1 mm만 커도 캡이 블록에 먼저 닿고 붐은 누르지 못한다. 두 쪽 클램프의 원칙은 "양쪽 틈이 남은 채로 번갈아 조임"이다(Stafford). → **틈 0.8~1.2 mm 정도, 홈은 실측 붐 지름 그대로(+0)** 를 시험 조각으로 비교한다(추정).
4. **나사 예압은 작게 잡고, 줄어드는 것을 전제로 한다.** M3 머리 지압 면적은 약 14 mm²다. 0.3 Nm이면 체결력이 약 500 N, 머리 아래 지압이 약 35 MPa이고, 0.6 Nm이면 약 1000 N, 약 71 MPa다(K = 0.2 가정, 추정). M4급 볼트도 안착만으로 예압의 약 38 %를 잃는다(Bolt Science). → **조임 0.25~0.35 Nm(추정, 시편으로 확정)**, 토크 마킹, 첫 비행 다음 날 재조임, 그 뒤 5~10회마다 재조임(주기는 추정).
5. **클램프 길이 ≥ 1~1.5 d, 100 % 영역은 좁게.** 금속 Ø25 클램프는 폭 약 36 mm에 M3 6~8개를 쓴다(RJX). 우리 주 클램프는 44 mm(1.8 d)에 M3×20 4개, 뒤 클램프는 28 mm(1.1 d)에 2개다. 하중이 몰리는 곳에서 강도는 채움보다 벽 수와 100 % 영역이 정한다(V1E·Raspberry Pi 매거진: 같은 재료량이면 벽이 약 2.5배 효율). → 붐 홈 둘레 3 mm 100 %, 인서트 보스 r 5 100 %(지금 그대로)를 유지하고, **뒤 클램프는 나사 4개(x ±7)** 를 권한다(리뷰 D3과 같음).
6. **인서트는 "3D 프린트용 열압입" 제품, CAD Ø4.2, 깊이 = 인서트 + 1 mm, 보스는 100 %.** PLA M3 인서트 뽑힘은 약 1400 N(CNC Kitchen), 사출용 인서트는 39 kg으로 4배 넘게 약하다. 비틀림 한계는 인서트 3~4 Nm, 직접 나사 약 1 Nm. → 지금 규칙(Ø4.2 × 6.7, 보스 ≥ 8, 100 %)이 근거와 맞다. 인서트 길이는 [확인 필요].
7. **나사고정제·CA·접착은 PLA 쪽에 쓰지 않는다.** Loctite 243 TDS는 열가소성 플라스틱에 응력 균열 위험이 있다고 적었고, RCExplorer는 Loctite로 ABS 판이 깨진 사례를 남겼다. 풀림 방지는 **미끄럼이 없는 형상**(Bolt Science: 풀림의 주원인은 옆 미끄러짐)과 점검으로 한다. 금속끼리 닿는 곳(구입 모터 마운트 ↔ 모터)만 예외로 검토한다.
8. **모터 정렬은 조립 절차로 1° 이내를 보장한다.** 기체를 수평으로 받치고 프롭 끝과 탁자 사이 거리를 앞뒤·좌우로 잰다(ArduPilot). 각도 = arcsin(끝 높이 차 / 프롭 지름)(Arrow Air). 18″(457 mm) 프롭에서 1°는 끝 높이 차 약 8 mm다(계산). 붐 앞뒤 배치는 X 믹싱이 문서 권장이다. 의도적 앞기울기(상용 3~6°, Mugin GV293 5°)와 요 기울기(1~2°)는 **사용자 결정 [확인 필요]** 이고, 정한다면 클램프 마찰이 아니라 핀 위치나 쐐기로 준다.

## 2. 붐 클램프 방식 비교

<!--SVG:clamps-->

| 방식 | 제품·사례는 어떻게 하나 | 장점 | 단점 | 버티는 힘 (추정) | PLA 출력 | 우리 규칙(M3 8/12/20, 무접착)과 맞나 |
|---|---|---|---|---|---|---|
| **안장 + 캡 (두 쪽, 우리 지금 방식)** | RJXHOBBY 25 mm 안장 클립: 안장 + 캡, 4-M3, 40×39×31 mm. Tarot TL25A3: 두 쪽이 Ø25를 감쌈, M4×8 4개. DeltaQuad Evo: T단면 받침의 정렬 홈 + 긴 나사 2개. Skyyfish 특허: C 크래들 + 클램프 | 붐을 끝에서 밀어 넣지 않아도 위에서 얹고 아래에서 조임. 날개 OML 속 블록과 아래 캡으로 나누기 쉬움. 나사가 모두 아래 겉면에서 일직선 | 틈이 작으면 캡이 먼저 닿아 붐을 못 누름. 롤 고정이 마찰뿐(B1 미정). 인서트 보스 ↔ 홈 벽이 얇음(2.3 mm) | 체결력 ΣF = 나사 4 × 250~350 N(크리프 뒤) = 1000~1400 N. 롤 미끄럼 토크 μ·2ΣF·r = 5~10 Nm(μ 0.2~0.3, r 12.5). 축 방향 400~840 N. 리뷰 D7의 보수 값은 4.5 Nm | 블록은 분할면을 베드에 두면 서포트 없음. 다만 보스 → 홈으로 가는 힘이 층을 가로지름(4.1절) | 맞음. 나사 M3×20 4개(주), 2개(뒤) |
| **쪼갠 링 + 핀치 나사 (분할 칼라)** | Stafford 두 조각 칼라, RJX 40/45 링(조임 나사와 고정 나사를 따로 둠). Stallion 꼬리 모터 마운트: 한쪽 인서트 + 반대쪽 나사로 핀치. 출력 칼라 팁: 끝면을 베드에, 틈 2~5 mm | 링이 붐을 360° 감쌈. 축을 Z로 출력하면 둘레 응력이 층 안에 들어감(0° 63 MPa vs 90° 31 MPa, CNC Kitchen) | 링이 닫혀 있으면 붐을 끝에서 밀어 넣어야 함 → 날개 블록과 일체로 만들 수 없음. 핀치 나사가 붐 옆으로 튀어나옴 | 접선 핀치 나사 1~2개면 ΣF가 작아 롤 토크 약 2~4 Nm(추정) | 좋음(축을 Z로) | 나사 길이는 맞출 수 있음(접선 러그 + M3×20). 노드 블록과 합치기 어려워 **노드에는 부적합**, 붐 끝 작은 부품(마개·배선 클립)에는 가능 |
| **관통 볼트 / 관통 핀** | Skywalker X8 개조: M4×45 + 락너트(관통은 추정). RJX T 클램프: "open screw holes on the corresponding pipe", M3×25. Freefly: M3×35로 튜브를 가로질러 조임. Volantex: 판 2장 + M3×25 4개 | 회전·미끄럼이 형상으로 확실히 막힘. ZDRONA는 마찰 클램프가 풀린 뒤 구멍을 택함. 중립면 구멍은 파단 시험에서 차이를 못 쟀다(mtfunder) | 붐에 구멍. 충돌 때 구멍이 먼저 깨짐(Skywalker 경고). 얇은 벽(우리 1.0 mm)은 국부 지압에 약함(Stork: 벽 ≤ 1 mm 관 피하라) | 지름을 가로지르는 M3는 25 mm + 벽이라 **M3×20으로 불가**. 한 벽만 지나는 핀이면: PLA 핀 Ø3.3 전단 약 200 N × r 12.5 → 약 2.5 Nm, 강철 M3면 카본 벽 지압이 한계(약 600 N/벽, 추정) | 핀은 캡과 한 몸으로 출력 가능 | 지름 관통은 불가. **한 벽 + 핀/짧은 나사**는 가능(꼬리 포드가 이미 붐 벽 Ø3.5 + M3×12 + 붐 속 플러그 인서트를 씀) |
| **비원형 끼움 (키·D컷 마개)** | Autel 특허 US11034448: 소켓 안벽이 슬리브 바깥벽과 같은 모양이라 돌 수 없음. DeltaQuad 각인 일치. Hobbywing X6: Ø28 튜브는 어댑터 | 붐에 구멍 없음 | 둥근 붐에 비원형을 만들려면 붐에 끼우는 중간 부품이 필요하고, 그 부품이 붐에 고정되어야 함(접착 금지라 결국 핀이나 마찰) | 중간 부품 고정에 달림 | 가능 | 붐 끝(마개 node_boom_nose, 꼬리 플러그)에서만 쓸모. 노드 한가운데는 어려움 |
| **접착 매립 (제외)** | Stork: BOOM MOUNT 2를 붐에 슬로 에폭시. Stallion: 붐을 날개에 CA. Mugin 4450: 배선 뒤 접착·밀봉 | 가장 단단하고 가벼움 | 분해·수리 불가. 우리 요구사항 위반 | — | — | **제외**(REQUIREMENTS "접착 없이 전부 M3 나사 + 인서트") |
| 고무 절연 클램프 (참고) | Tarot TL8X007: 알루 링 + 실리콘 댐퍼, 짐벌·배터리 레일용 | 진동 절연 | 강성 손실 → 모터 정렬이 흔들림 | — | — | 붐 클램프에는 쓰지 않음. 진동 절연은 FC 판 쪽에서 |

계산 근거(전부 추정): 체결력 F = T/(K·d) = 0.3/(0.2 × 0.003) = 500 N, 크리프·안착으로 30~50 % 감소 → 250~350 N. 분할 클램프 접촉압 p = 2F/(dL)(tribonet) = 2 × 1400/(25 × 44) = 약 2.5 MPa. 붐 굽힘에서 오는 홈 지압은 반력 406~440 N(리뷰 D3) / (25 × 44) = 약 0.4 MPa. 카본 쪽 압괴는 자전거 시트포스트 4~6 Nm(M5~M6급)보다 훨씬 작은 체결력이라 위험이 낮다(ctyeh, OneUp).

## 3. 모터 → 붐 장착, 진동, 열

### 3.1 구입 마운트 vs 출력 마운트

| 항목 | 구입 금속 마운트 (권장, 지금 방침) | PLA 출력 마운트 |
|---|---|---|
| 사례 | Tarot TL25A3(Ø25 두 쪽, M4×8 4개, 판 4 mm, 58 g), Tarot 25 mm + 카본 어댑터판(금속 36 g, 판 5.2 g), RCDrone CNC 일체형 Ø20~30(모터 구멍 19~32 mm), Hobbywing X6/X9 일체 동력, Mugin 4720 개선형(하중을 붐 넓은 구간에 분산, 진동 42 % 감소) | Flightory Stallion/Stork: 모터 마운트는 PETG·PC 80~100 %(PLA 아님), 모터는 2807급으로 훨씬 작음. Perth UAV: 출력 마운트가 튜브 앞에서 피로 파손 |
| 열 | 알루미늄은 문제없음. 다만 카본과 직접 닿으면 물기에서 갈바닉 부식(IET 토론) | MN501-S 최대 86.2 °C > PLA 연화 약 50~60 °C(3DLabPrint, makerforums) |
| 진동 | 금속 두 쪽 + 나사 4개가 표준 | 2·10⁶ 사이클 내구한도가 인장강도의 약 10 %(Ezeh & Susmel). 호버 72 rev/s(geom `nHov`)면 2·10⁶ 사이클까지 약 7.7 시간(계산) |
| 결론 | **채택.** MN501-S 바닥 PCD [확인 필요 B5]가 마운트 구멍 범위에 드는지 먼저 확인 | 쓰지 않음 |

### 3.2 모터 기울기·정렬

- 앞기울기: 상용·커뮤니티 모두 3~6°(ArduPilot 포럼 "Usually this requires 3-6 degrees of forward tilt", 문서 3~5°, Mugin GV293 5° 내장, Mugin 4450 사진 약 −5°(추정), Arrow Air 25 kg 기체 3~5°). 목적은 순항 자세에서 모터 축이 수직이 되게 하는 것이다. 우리 값은 [확인 필요].
- 요 기울기: H 믹싱은 안쪽 2~3°, 시위 방향 팔은 X 믹싱으로 "비틀림이 원하는 요를 돕게" 한다(ArduPilot). Arrow Air는 1~2° 바깥 기울기로 요 권한을 늘린다. 우리 값은 [확인 필요].
- 만드는 방법: 구입 마운트와 붐 사이가 아니라 **붐 롤 각도(핀 위치)** 나 **마운트 위 쐐기**로 준다. UWARG는 3° 쐐기로 조임 압력도 회복했다. 쐐기를 PLA로 하면 모터 열·진동 경로에 들어가므로 금속·카본 판이 낫다(추정).
- 점검: 프롭 끝 높이로 각도를 잰다. 18″에서 1° ≈ 8 mm, 0.5° ≈ 4 mm 끝 높이 차(계산). 호버 로그에서 대각 모터 쌍 출력 차가 크면 요 정렬 문제다(ArduPilot 포럼).

### 3.3 진동

- 블레이드 통과 압력 스파이크는 프롭이 구조 위·아래를 지날 때 생긴다(Frame Vibrations Theory). 18″ 프롭 아래의 붐·날개 단면이 가진원이다.
- 대형 저KV 모터는 부실한 마운트에서 바로 공진한다(SunnySky X6215S 사례: "very flimsy" 마운트, 커넥터·캐패시터 조언).
- 프롭 없이도 팔이 떨면 모터 불평형이나 헐거운 체결부터 본다(ArduPilot 포럼).
- 붐 비틀림·휨 때문에 요 튠이 안 되던 7 kg 쿼드플레인은 붐을 12 cm 줄인 뒤 안정됐다. 쿼드플레인 날개는 요 조작 때 4~5°, 폼 날개는 10~15° 비틀린 보고가 있다. → 노드 클램프 2점(주 + 뒤)이 짝힘을 받아야 하고, 그 사이 날개 비틀림 경로가 끊기지 않아야 한다. 리뷰 D2(뒤 클램프 속 뒤 튜브 없음)는 통합 빌드에서 중앙 뒤 튜브를 y 400까지 늘려 고쳤다(`rev3_1_integration_build.md`).
- 고무 절연은 붐 클램프에 넣지 않는다(정렬 손실, 추정). Tarot 절연 클램프도 탑재물용이다.
- 붐 속 배선 없는 구간의 폼 충전(Frame Vibrations Theory)은 접착이 아니어서 검토할 수 있다(무게 추정 필요, 사용자 확인).

### 3.4 열

- MN501-S: P18×6.1 100 %에서 4644 g, 923 W, **86.2 °C**(주변 9.2 °C). P17×5.8 최대 57.5 °C(제조사 표).
- 호버는 모터당 약 2.1 kg이라 훨씬 낮지만, 여름·긴 호버·정지 직후 열 스밈을 고려한다(추정).
- 우리 PLA 중 모터에 가장 가까운 것은 **붐 앞끝 마개(node_boom_nose)** 다. 앞 모터 x ≈ 473.75 − 502.75 = −29, 붐 앞끝 x −64, 마개 꽂힘 13.5 mm → 마개 끝 x 약 −50(계산). 구입 마운트 클램프 폭을 36~48 mm로 보면 마개와 겹치거나 아주 가깝다(추정). → 첫 호버 시험 뒤 적외선 온도계로 마개·클램프 온도를 잰다.
- ESC는 프롭 바람이 닿는 곳에 둔다(Mugin 4720: 프롭 아래로 옮겨 78 → 62 °C).
- 클램프·캡은 밝은 색 PLA로, 차 안·직사광선 보관 금지(3DLabPrint). 클램프 부품은 어닐링하지 않는다(1~2 % 수축, Wevolver).

## 4. 우리 부품별 조립 방식 권장 (rev3.1과 비교)

<!--SVG:node-->

### 4.1 노드 클램프 (붐 × 주 스파, 붐 × 뒤 튜브)

**지금(rev3.1):** `node_clamp_main` 44(x) × 52(y) mm 블록, 분할면 = 붐 축 높이, 위는 날개 OML, 아래 캡 `node_cap_main`을 M3×20 4개로 아래 겉면에서 위로 조임(나사 x ±15, y ±17, 인서트는 분할면에서 위로). 뒤 클램프 28 mm, M3×20 2개. 붐 홈 Ø25.2, `CAP_GAP` 0.3. 출력 = 벽 3 + 자이로이드 5 %, 붐 홈 둘레 3 mm·보스 r 5 100 % modifier. 회전 고정 B1 = 자리만. 쪽당 질량 주 34.3 + 캡 15.8 + 뒤 18.8 + 뒤 캡(약 10) g(`nodes_summary.json`).

**좋은 점(근거와 맞음):** 안장 + 캡은 상용 Ø25 클립(RJX 4-M3)과 같은 형식. 주 스파가 블록을 관통하는 하중 경로는 Stallion("주 스파가 붐을 관통")과 같은 발상. 나사가 모두 아래에서 일직선. 100 % 구역이 좁음(Cygnet: 넓게 보강하면 무게가 빨리 늚).

**바꿀 것 제안:**

| # | 제안 | 근거 | 담당 · 비고 |
|---|---|---|---|
| N1 | **틈 키우기**: `CAP_GAP` 0.3 → 0.8~1.2, 붐 홈은 실측 붐 지름(+0~0.1). 코드 계산: 홈 반지름 12.6 두 쪽이 모두 붐 축에 중심 → 붐을 블록 홈에 밀어 올리면 캡이 붐에 닿기까지 0.2, 남은 틈 0.1 mm | Stafford(양쪽 틈 같게 번갈아 조임), 출력 칼라 팁(틈 2~5 mm, 꽉 잡기는 실측 지름), CNC Kitchen(출력 구멍은 0.1~0.25 작게 나옴 — 프린터마다 다름) | 통합 담당(iface `CLAMP`/노드 상수). 시험 조각 3종(틈 0.3/0.8/1.2) 출력 후 결정 |
| N2 | **B1 회전 고정 핀 실제로**: 주 클램프 길이 가운데, 붐 아래 벽 한 겹에 Ø3.5 구멍 1개. 캡 홈 바닥에서 Ø3.3 × 2.5 mm PLA 핀이 올라와 꽂힘(캡과 한 몸 출력, 핀 주위 100 %). 이 핀이 붐의 롤 각도와 x 위치를 함께 정한다. 더 세게 하려면 붐 속 PLA 플러그 + 인서트 + M3×12(꼬리 포드와 같은 방식) | ArduPilot 1~2° 경고, ZDRONA(마찰 클램프 풀림 → 구멍), RJX T 클램프(튜브에 구멍), Skyyfish 특허(잠금 핀), mtfunder(클램프로 감싼 구멍은 영향 작음) | 사용자 결정 [확인 필요]: 붐에 구멍 1개 허용 여부(붐은 이미 앞끝 마개·뒤끝 꼬리 포드 자리에 Ø3.5 구멍이 있음). 구멍은 클램프 안쪽(클램프가 감쌈)에만, 가장자리 매끈하게(Skywalker 경고). 구멍 위치 = 모터 기울기 기준이 되므로 드릴 지그를 함께 출력(Stork 지그 방식) |
| N3 | **뒤 클램프 나사 2 → 4개(x ±7)**: 붐 MbR 33.4 Nm에서 뒤 캡 나사 1개당 약 220 N(리뷰 D3), 크리프 뒤 예압과 비슷한 크기 | 리뷰 D3, Bolt Science(예압이 축하중보다 작으면 풀림이 끝까지 감) | 통합 담당. 무게 +약 2 g |
| N4 | **인서트 ↔ 붐 홈 벽 2.3 mm 확인**: 캡을 조이면 보스가 아래로 당겨지고 홈 윗면은 위로 밀려 그 사이 벽이 층을 가로지르는 전단을 받음. 1000 N / (2.3 × 44) ≈ 10 MPa(추정, 퍼짐 무시한 상한) | CNC Kitchen 각도별 강도(세움 31 MPa), Ezeh & Susmel 피로 한계 10 % | 나사 y를 ±18~19로 벌리거나(창 반폭 22.5 안), 조임 토크를 0.3 Nm 이하로. 아니면 N5 |
| N5 | **출력 방향 시험**: 지금은 분할면을 베드에. 대안 = 붐 축(x)을 Z로 세움(높이 44, 240 안). 그러면 붐 홈 둘레와 보스 → 홈 힘 경로가 층 안에 들어감(63 vs 31 MPa). 스파 구멍은 가로가 되어 티어드롭(이미 있음) | CNC Kitchen 출력 각도, Prusa 포럼(층선을 잡는 축에 수직), 출력 칼라 팁(끝면을 베드에). 인서트 축 방향은 근거가 엇갈림(Xometry 포럼 vs CNC Kitchen) | 노드 담당이 두 방향으로 시험 조각을 뽑아 뽑힘·비틀림 비교(추정 등급) |
| N6 | **조립 절차**: 양쪽 틈이 같게 대각선 순서로 2~3번에 나눠 조임 → 0.25~0.35 Nm(추정) → 토크 마킹 → 붐 비틀어 보기 → 첫 비행 다음 날 재조임 → 5~10회마다 재조임. 분할면 틈이 0이 되면 캡 교체 | Stafford, OneUp(토크 두 번 확인), ASD Agras(흔들어 유격 확인), DJI T50(월간·연간 점검), Bolt Science(안착 손실) | build_guide 담당(modules/assembly, flight 점검표) |
| N7 | **일부러 먼저 깨지는 곳 = 캡**: 캡(약 16 g)은 다시 뽑기 쉬움. 블록·스파보다 캡이 먼저 깨지게 둔다(지금 구조가 이미 그 방향) | James Pike 특허(breakaway peg), Gator RC 나일론 볼트 | 문서화만. 시험 안 함(추정) |
| N8 | **마찰 페이스트**: 카본 조립 젤(Fiber Grip)은 접착제가 아니라 미끄럼 방지 젤 | Finish Line(카본-카본용, 수치 없음), ctyeh(조립 페이스트로 마찰 약 30~50 % 증가) | 무접착 규칙에 걸리는지 **사용자 확인 필요**. PLA-카본 효과는 미확인 |

### 4.2 리프트 모터 마운트 (붐 끝)

**지금:** 구입품 참조 형상만(`bought_lift_mount_M1..4`, 30 g 추정), MN501-S 바닥 PCD [확인 필요 B5].

**권장:**
- Ø25 붐용 **금속 두 쪽 클램프 + 모터판** 구입품(Tarot TL25A3급, RCDrone 일체형). 마운트 자체 나사(M4 등)는 구입품 부속이라 우리 M3 규칙과 별개로 보는 것이 맞는지 **[확인 필요]**(REQUIREMENTS는 "모터 마운트는 구매품"만 적음).
- 모터 ↔ 마운트판(금속끼리)에만 중강도 나사고정제 검토. PLA에 흐르지 않게 한다(Loctite TDS).
- 마운트 롤 각도는 붐의 기준선(공장 각인 없음 → 조립 때 붐에 펜 선 1줄, 노드 핀 구멍과 같은 각도 지그로)에 맞춘다. 앞기울기·요 기울기는 사용자 결정 뒤 금속 쐐기판으로(3.2절).
- 알루미늄 ↔ 카본 접촉: 습한 곳 비행 뒤 점검, 붐 잘린 끝을 알루미늄 안에 두지 않기(IET, 추정).
- 모터선: 붐 속으로 넣을 때 출구는 벽 한 겹만, 클램프 끝(응력 집중)에서 떨어뜨림(Stork). 구멍 가장자리 피복 보호(PLA 그로밋 또는 수축 튜브, ArduPilot 단락 사례). 붐 끝에 모터선 커넥터를 두지 않고 직결(SunnySky 사례), ESC 쪽 캐패시터(배선 담당).

### 4.3 외측 날개 조각 이음 (wing_N ↔ 노드 블록 ↔ 바깥 날개, 바깥 날개 조각끼리)

**지금:** 겹침 이음(혀 TT 8 × TW 13 × LT 13.5, 인서트 위로, B 쪽 패드 + 카운터보어 Ø6 × 3.2), M3×8 아랫면에서 곧게, 이음마다 혀 2개. 정렬 = 연속 카본 스파 Ø18 + 뒤봉.

**평가:** DeltaQuad Evo(스파 2개 + 키), Eclipson(위치 핀 2 + 나사 4)과 같은 계열이다. "위치는 스파가, 고정은 나사가" 원칙과 맞다.

**제안:**
- **비대칭 키(오조립 방지)**: 좌우·위아래를 바꿔 끼울 수 없게 혀 한쪽 모서리에 2 mm 모따기를 넣고, 패드 자리에도 같은 모따기를 넣는다(DeltaQuad 직육면체 키). 추가 부품은 없다.
- **입구 모따기**: 스파·뒤봉 슬리브 입구에 1~2 mm 리드인(Autoflight 특허의 원뿔 안내 원리. 각도는 우리가 정함).
- **인서트 당김 방향**: 혀 인서트는 아랫면에서 박고 나사도 아래에서 들어온다. 나사 장력이 인서트를 구멍 밖으로 당기는 배치라 FacFox 기준으로 약한 쪽이다. 다만 M3×8 하중이 작고 PLA 뽑힘 시험(같은 방향)이 1400 N이라 여유가 있다(추정). 바꾸지 않는다.
- **끝 리브에 커넥터 자리**: 보조익 서보·피토 신호용 MPX 6핀급 커넥터를 뿌리 리브에 M3로 고정하는 자리를 둔다(flitetest MPX, US4591114: 스파가 커넥터보다 먼저 맞물리게, 커넥터는 약간 뜨게 장착). 리프트 모터 전원은 MPX로 부족하다(6 A).

### 4.4 합친 중앙 조각 ↔ 중앙날개 C

**지금:** 센터바디(동체 중앙 + 날개 뿌리 스텁) 끝면에서 혀 2개가 나오고 C3/C1이 덮음. 아랫면 M3×8, 스파 Ø16·뒤봉 Ø4가 센터바디를 끊김 없이 지나감. 출력은 시위 방향 = Z.

**평가:** Mugin 빌드 가이드(주 스파 + 보조 스파 2개가 중앙익 관통)와 같은 하중 경로. Mugin GV500은 반복 탈착 이음의 강철·목재 걸쇠를 알루미늄으로 바꿨다 → PLA 스냅·걸쇠를 피하고 나사 + 인서트를 쓰는 지금 방식이 맞다.

**제안:** 4.3과 같은 키·모따기. 날개를 현장에서 자주 뗀다면 스파 소켓이 PLA에 직접 닿아 마모되므로, 구입 카본 슬리브를 라이너로 쓰는 안(Gator RC 22 mm 조이너 + 0.22 mm 슬리브의 원리)을 그때 검토한다. 지금은 나사 고정 이음이라 필요 없음.

### 4.5 동체 조각 이음 (코 조각들 ↔ 센터바디 ↔ 꼬리 조각)

**지금:** 분할면 좌우 옆면 + 바닥 겹침 혀, 겉면에서 법선으로 곧게 M3×8, 분할선 ±20 mm 안에 패드·해치 끝·기어 자리 금지(`JOINT_KEEPOUT`).

**제안:** 그대로 유지. Show HN 3D 프린트 VTOL 저자가 "다음엔 도브테일·클립을 넣겠다"고 했다. 접착 대신 기계식 맞물림이 수리에 낫다는 근거다. 오조립 방지 키는 조각마다 모양이 달라 필요 없음. 혀 둘레 100 % modifier는 인서트 보스만(Stork 방식처럼 modifier 부피를 STEP/STL로 함께 배포 — 지금 `__mod100.stl` 내보내기가 같은 일을 한다).

### 4.6 꼬리 포드 ↔ 붐 (참고만 — `parts_tail.py`는 다른 워크플로가 작업 중)

**지금(iface_tail):** 포드 아랫면에서 +z로 M3×12, 붐 벽 Ø3.5를 지나 붐 속 PLA 플러그(외경 = 붐 ID − 0.2)의 인서트에 물림.

**평가:** Mugin 2600(US12129057 배경 기술): 꼬리 쪽은 붐 끝이 들어가는 홈 + 나사. 이 구조가 같다.

**제안(꼬리 담당에게 전달용):**
- 포드 속 붐 받이 홈(새들) 길이를 충분히(≥ 1 d = 25 mm, 추정) 두어 홈이 전단·굽힘을 받고 M3×12는 빠짐 방지만 맡게 한다.
- 플러그는 붐 끝에서 회전 고정 키 역할도 한다(나사 1개가 붐 벽 구멍을 지나므로 롤이 이미 잠김). 노드 N2 핀과 함께 쓰면 붐 양 끝 롤 기준이 같아지도록 드릴 지그를 하나로.
- 포드 ↔ 붐 이음 자리에 꼬리 서보 커넥터 칸(Heewing T2 "built-in connector").
- 테이프 심(MakerWorld 2530068, Stork 덕트테이프)은 비상 대책으로만.
- 하중이 접촉면을 누르게: 핀·수평판 양력·항력이 나사를 당기지 않고 포드 홈 벽을 누르도록 배치 점검(Boeing/Insitu US12071216 삽입 방향 원리).

### 4.7 착륙장치 아치 ↔ 동체

**지금(iface_gear):** 아치당 M3×20 4개(x ±12, y ±38), 아래에서 위로, 동체 반 격벽 보스 인서트. 한 발 착지 먼 볼트 인장 약 288 N(추정). 아치 3조각, 반겹침 M3×8 2개 + 출력 핀 2개.

**평가:** Stork: 스키드 나사를 얇은 외피가 아닌 보강 블록(배터리 패드)에 박는다 → 지금 반 격벽 보스 방식이 같다. 8.5 kg PLA 착륙장치 실례는 찾지 못했다.

**제안:** (1) 착륙 하중 배수 1.5 g 제한 / 2.25 g 극한(검색 요약, 미확인 → 추정)을 정해 노드·기어 계산에 같이 쓴다. (2) 아치 다리가 동체 보스보다 먼저 깨지게(퓨즈) 둔다. (3) 출력 핀이 전단을 받고 M3×8은 잠그기만 하는지 확인.

### 4.8 해치

**지금:** 면과 같은 높이, M3×8 4개(좌우 2개씩), 개구부 둘레 턱이 받침, 자석 없음.

**제안(추정):** 앞쪽 **혀**를 동체 벽 안쪽 아래로 밀어 넣고 **뒤쪽 M3×8 2개**만 쓰는 안(Goldberg Electra 해치, 자석 해치 포럼: 위치는 형상이, 고정은 체결이). 나사 4 → 2, 현장 시간 절반(추정). 진동·풍압 검증 전에는 지금 4개 유지. 해치 안쪽 돌출 테두리가 개구부 안둘레에 끼워져 면을 맞춘다.

### 4.9 배선·분해 지점 (공통)

- 분해 지점(날개 C ↔ 센터바디, 바깥 날개 ↔ 노드, 꼬리 포드 ↔ 붐)마다 **커넥터 칸을 PLA 홈 + M3로 고정**해 빼고 꽂을 때 선이 당겨지지 않게(쿼드플레인 전원 사례: 리프트 순간 약 90 A로 XT60 → XT90).
- 전원 + 신호 일체형(JX9: 전원 핀 2 + 신호 7)은 전류 등급 [확인 필요].
- 노드 클램프 M3×20 끝이 붐 홈 속으로 나오지 않는지 확인(나사가 피복을 뚫고 카본이 회로를 이은 사례). 지금 나사 끝 z 60.2와 스파 구멍 아래 72.9 사이는 12.7 mm(리뷰)라 붐 쪽으로는 나오지 않는 구조다.
- 케이블 타이는 너무 조이지도 헐겁지도 않게, 출구에 보호 슬리브(Model Aviation).

### 4.10 붐 앞끝 마개 (node_boom_nose)

**지금:** PLA 마개(쪽마다 1개), 꽂힘 13.5, 붐 아래 벽 Ø3.5 구멍(x = 붐 끝 + 6)을 지나는 M3×8 1개가 마개 인서트에 물림(`parts_nodes.boom_nose`).

**제안:** 열(3.4절) 때문에 구입 모터 마운트 클램프와 겹치지 않게 x 위치를 확인한다. 마개 나사가 이미 붐 벽 구멍을 지나므로 붐 앞끝의 롤은 형상으로 잠겨 있다. **붐에는 이미 구멍이 앞끝(마개)과 뒤끝(꼬리 포드)에 하나씩 있다.** 그러니 노드 N2 핀 구멍을 하나 더 내는 것은 지금 방식과 같은 종류의 결정이다. 세 구멍을 같은 드릴 지그로 뚫으면 붐 롤 기준선이 하나로 맞는다(추정).

## 5. 커뮤니티 실패 사례와 대응

| 실패 | 무엇이 일어났나 | 출처 | 우리 대응 |
|---|---|---|---|
| 출력 모터 마운트 피로 파손 | "the 3D parts failed in front of the tube from fatigue after a few flights" | ArduPilot Mini Talon (Perth UAV) | 모터 하중 경로에서 PLA 제외(구입 마운트) |
| 출력 클램프 균열·크리프 | PLA 클램프 균열, 에폭시 채운 PLA도 한 시즌 뒤 파손 | foil.zone | 100 % 영역, 낮은 토크, 재조임, 캡 교체 기준 |
| 마찰 클램프 풀림 → 프롭 돌아감 | "the bolts from the clamp loosened in flight and the propeller turned slightly" | ArduPilot CNC cutting carbon tube | B1 핀(N2), 토크 마킹 |
| 마운트가 프레임을 따라 미끄러짐 | 출력 + 알루 마운트가 "slide horizontally down the frame" | UWARG 보고서 | 핀으로 축 위치 고정, 쐐기로 압력 회복 |
| 붐·날개 비틀림으로 요 튠 불가 | 15×15 붐 7 kg 기체, 붐 12 cm 단축 후 안정. 폼 날개 10~15° 비틀림 | ArduPilot 포럼 2건 | 주 + 뒤 클램프 짝힘(D2 고침), 날개 비틀림 해석 항목 |
| 팔 진동(대형 저KV) | 50 % 스로틀에서 심한 팔 진동, 부실한 마운트 | ArduPilot 포럼 | 금속 마운트, 커넥터 직결, 캐패시터 |
| 붐 구멍이 충돌 때 먼저 깨짐 | "DO NOT cut holes into the booms" | Skywalker X8 VTOL | 구멍은 클램프가 감싸는 곳에만, 한 벽만, 매끈하게 |
| 나사고정제로 출력물 파손 | Loctite로 ABS 판 산산조각 | RCExplorer, Loctite 243 TDS | PLA에 고정제 금지 |
| 나사가 피복 관통 → 카본으로 단락 | FC 받침 나사가 모터선을 뚫음, 발열 | ArduPilot Pixhawk overheat | 나사 끝 거리 점검, 그로밋 |
| 모터 열로 PLA 어댑터 변형 | 출력 어댑터가 무르고 변형 | makerforums | PLA를 모터에서 떼어 둠, 온도 측정 |
| 무거운 재료로 바꿔 추력 부족 | Cygnet을 PETG로 → 1622 g | ArduPilot 포럼 | 100 % 영역은 좁게(무게 관문 180 g) |
| 접착 조각 수리 어려움 | "I would add dovetails or other clips" | Show HN | 나사 + 형상 맞물림 유지 |

## 6. 출처

아래 목록은 이 문서 본문과 근거 파일에 나온 URL이다(같은 URL은 한 번만).

### 6.1 본문에 이름으로 나온 출처

| 본문 이름 | URL |
|---|---|
| ArduPilot 문서 (QuadPlane tips) | https://ardupilot.org/plane/docs/quadplane-tips.html |
| ArduPilot 포럼 QuadPlane Tips | https://discuss.ardupilot.org/t/quadplane-tips-and-hints/52208 |
| Arrow Air Spearhead | https://arrowair.com/spearhead/reference-guide/ardupilot-quadplane |
| Perth UAV / Mini Talon 피로 파손 | https://discuss.ardupilot.org/t/mini-talon-quadplane-conversion/19763?page=8 |
| ZDRONA · mtfunder (클램프 풀림, 구멍 강도) | https://discuss.ardupilot.org/t/cnc-cutting-carbon-tube/92306 |
| UWARG 미끄럼 · 3° 쐐기 | https://uwarg-docs.atlassian.net/wiki/spaces/MEC/pages/2213904402/Rear+Motor+Mount+Clamp+Design+Report |
| 붐 12 cm 단축 사례 | https://discuss.ardupilot.org/t/qplane-yaw-unstable-due-to-mechanical-flex-possible-shorter-booms/40939 |
| 날개 4~5° 비틀림 | https://discuss.ardupilot.org/t/reinforcement-for-vtol-wing-twist/87632 |
| 폼 날개 10~15° 비틀림 | https://discuss.ardupilot.org/t/quadplane-pitches-up-using-v3-8-0-beta-5/18993?page=2 |
| SunnySky 팔 진동 | https://discuss.ardupilot.org/t/how-to-reduce-oscillation-of-vtols-arms/99452 |
| 프롭 없이 팔 떨림 | https://discuss.ardupilot.org/t/how-to-reduce-a-heavy-oscillation-of-quad-plane-vtols-arms/99476 |
| Frame Vibrations Theory | https://discuss.ardupilot.org/t/frame-vibrations-theory/57170 |
| Skywalker X8 VTOL (붐 구멍 경고) | https://discuss.ardupilot.org/t/skywalker-x8-vtol-design/31064 |
| Pixhawk 단락 사례 | https://discuss.ardupilot.org/t/pixhawk-overheat/140926 |
| XT60 → XT90 사례 | https://discuss.ardupilot.org/t/a-tale-of-two-quadplanes/18856 |
| Cygnet PETG | https://discuss.ardupilot.org/t/3d-printed-cygnet-vtol-build-motor-only-no-control-surfaces-petg-version/142979 |
| Mugin 4450 설명서 | https://muginuav.com/wp-content/uploads/2021/03/Mugin-4450-VTOL-brief-installation-manual-03262021.pdf |
| Mugin GV293 (5°) | https://www.muginuav.com/product/mugin-2-pro/ |
| Mugin GV500 | https://www.muginuav.com/product/mugin-gv500c-airframe-kit/ |
| Mugin 4720 마운트 | https://www.muginuav.com/mugin-4720-motor-mount-upgrade/ |
| Mugin 2600 꼬리 (US12129057) | https://patents.google.com/patent/US12129057B2/en |
| Tarot TL25A3 | https://www.flyingtech.co.uk/product/tarot-25mm-aluminium-motor-mount-tl25a3/ |
| Tarot 25 mm + 카본판 | https://www.getfpv.com/tarot-25mm-aluminum-motor-mount.html |
| RCDrone CNC 일체형 | https://rcdrone.top/products/rcdrone-cnc-aluminum-motor-mount-20mm-22mm-25mm-28mm-30mm-for-agricultural-drone-carbon-fiber-tube-multirotor-uav-frame |
| Hobbywing X6 | https://rcdrone.top/products/4pcs-original-hobbywing-x6-power-system-motor |
| RJX 25 mm 클램프 | https://rcdrone.top/products/src-rjx3660-rjxhobby-1pcs-25mm-clip-pipe-tube-clamp |
| RJX 안장 클립 | https://rcdrone.top/products/src-rjx3958-16mm-rjxhobby-1pcs-16-20-25mm-pipe-clip-tubing-clamp-fastener-carbon-tube-fixed-joint-for-rc-plant-agriculture-uav-drone |
| RJX 40/45 링 | https://rcdrone.top/products/src-rjx3673-40mm-rjx-1pcs-aluminum-alloy-40-45mm-tube-clamp-fixture-clip-pipe-bracket-for-uav-drone-spare-parts |
| RJX T 클램프 | https://rcdrone.top/products/rjxhobby-tee-tripod-connector-clamp-25mm-to-16mm-landing-gear-tube-clip-for-quadcopter-multicopter-diy-model-airplane |
| Freefly accessory mount | https://portal.freeflysystems.com/products/accessory-mount |
| Tarot TL8X007 절연 클램프 | https://www.flyingtech.co.uk/product/tarot-shock-absorbing-tube-clamp-10-12mm-2pcs-tl8x007/ |
| Volantex Ranger-Ex | https://docs.px4.io/main/en/frames_vtol/vtol_quadplane_volantex_ranger_ex_pixhawk.html |
| Flightory Stallion | https://flightory.com/wp-content/uploads/2025/02/STALLION-MANUAL-VTOL-V2.pdf |
| Flightory Stork | https://flightory.com/wp-content/uploads/2026/04/STORK-USER-MANUAL-VTOL.pdf |
| DeltaQuad Evo 암 | https://docs.deltaquad.com/evo/maintenance/deltaquad-evo-maintenance-kit/vtol-arm-change |
| DeltaQuad Evo 날개 | https://docs.deltaquad.com/evo/setup/assembly |
| Skyyfish 특허 | https://patents.google.com/patent/US10604253 |
| Autel 특허 | https://patents.google.com/patent/US11034448 |
| Autoflight 특허 | https://patents.google.com/patent/US12103717 |
| James Pike 특허 | https://patents.google.com/patent/US11225332 |
| Boeing/Insitu 특허 | https://patents.google.com/patent/US12071216 |
| 날개 커넥터 특허 US4591114 | https://patents.google.com/patent/US4591114 |
| Stafford 분할 칼라 | https://www.staffordmfg.com/axial-holding-power/ |
| tribonet 클램프 계산 | https://www.tribonet.org/calculators/clamp-bushing-torque-capacity-calculator/ |
| Bolt Science 진동 풀림 | https://boltscience.com/pages/vibloose.htm |
| Bolt Science 안착 | https://www.boltscience.com/pages/embedding.htm |
| Bossard 토크 계산 | https://www.bossard.com/ie-en/knowledge-hub/resources/online-calculators-and-converters/torque-and-preload-calculator-with-nut-factor |
| CNC Kitchen 인서트 비교 | https://www.cnckitchen.com/blog/threaded-inserts-for-3d-prints-cheap-vs-expensive |
| CNC Kitchen Ø4.2 | https://cnckitchen.com/blog/are-our-heat-set-insert-datasheets-wrong |
| CNC Kitchen 나사 방식 비교 | https://www.cnckitchen.com/blog/helicoils-threaded-insets-and-embedded-nuts-in-3d-prints-strength-amp-strength-assessment |
| CNC Kitchen 출력 각도 | https://cnckitchen.com/blog/stop-printing-flat-the-45-secret-for-stronger-parts |
| FacFox 인서트 방향 | https://facfox.com/docs/?p=167429 |
| Xometry 포럼 인서트 축 | https://xometry.pro/en/topic/improving-heat-set-insert-retention-in-fdm-printed-abs-brackets/ |
| Loctite 243 TDS | https://assets.testequity.com/te1/Documents/pdf/loctite/Loctite_1329505_243_Technical-Datasheet_0125.pdf |
| RCExplorer 고정제 | https://rcexplorer.se/blog/2014/12/7885/ |
| MDPI PLA 볼트 풀림 | https://www.mdpi.com/2076-3417/12/6/3001/html |
| Ezeh & Susmel PLA 피로 | https://eprints.whiterose.ac.uk/133457 |
| Prusa 포럼 pinch clamp | https://forum.prusa3d.com/forum/how-do-i-print-this-printing-help/pinch-part |
| foil.zone 균열·크리프 | https://foil.zone/t/3d-printing-material-for-motor-mount/15489 |
| V1E 벽 수 | https://forum.v1e.com/t/printer-settings-for-pla/11494 |
| Raspberry Pi 매거진 벽 vs 채움 | https://magazine.raspberrypi.com/articles/experiments-with-strong-3d-prints |
| 출력 칼라 팁 (Printables) | https://www.printables.com/model/1434328-shaft-collar-clamping-collar-kit |
| OneUp 카본 바 | https://can.oneupcomponents.com/pages/carbon-handlebar-stem-install |
| ctyeh 시트포스트 | https://ctyeh.com/articles/641?lang=en |
| Finish Line Fiber Grip | https://www.finishlineusa.com/products/bicycle-greases/fiber-grip- |
| ASD Agras 핀 점검 | https://knowledgebase.agrispraydrones.com/t40-t20p-tightening-arm-mounting-pins |
| DJI T50 팔 점검 | https://knowledgebase.agrispraydrones.com/inspecting-the-arm-of-the-aggress-t50-drone |
| MN501-S 온도표 | https://www.ligpower.com/cn/product/mn501-s-kv360-motor-navigator-type.html |
| makerforums 모터 열 | https://forum.makerforums.info/t/what-is-the-max-temperature-of-the-brushless-motor-and-at-what-temperature-does/68049 |
| 3DLabPrint PLA 50 °C | https://3dlabprint.com/shop/polyair-1-0/ |
| Wevolver 어닐링 | https://www.wevolver.com/article/annealing-pla-to-maximize-strength-and-heat-resistance |
| IET 갈바닉 | https://engx.theiet.org/f/discussions/31390/does-anyone-have-details-about-the-galvanic-interaction-between-aluminum-and-carbon-fiber-in-a-wet-environment/149109 |
| Model Aviation 피복 마모 | https://library.modelaviation.com/article/rc-helicopters-201404 |
| flitetest MPX | https://www.flitetest.com/articles/MPX_connectors_as_servo_harness_ |
| JX9 커넥터 | https://www.readymaderc.com/products/details/87079-jx9-multi-wire-vtol-pro-connector-with-power-and-signal-pin-connectors |
| Heewing T2 | https://www.nextfpv.com/products/hee-wing-t2-cruza-1-2m-wingspan-pnp |
| MakerWorld 2530068 | https://makerworld.com/models/2530068 |
| Gator RC 조이너 | https://www.gator-rc.com/products/7-8-wing-tube-set-carbon-fiber-w-sleeve-gator |
| Gator RC 나일론 볼트 | https://www.gator-rc.com/products/gator-rc-m4-metric-full-threaded-nylon-wing-bolts-white-4-pack |
| Eclipson 분리 날개 | https://makerworld.com/models/1862539 |
| Goldberg Electra 해치 | https://flyrc.com/?p=1318 |
| 자석 해치 포럼 | https://stunthanger.com/smf/building-techniques/your-ideas-on-a-hatch-and-it's-latch-please |
| Show HN 출력 VTOL | https://hn.svelte.dev/item/44241278 |
| 착륙 하중 배수(미확인) | https://jvs.sjtu.edu.cn/EN/Y2021/V40/I22/175 |

### 6.2 전체 URL 목록 (근거 파일 포함, 중복 제거)

<!--SOURCES-->
1. https://ardupilot.org/plane/docs/quadplane-tips.html — 본문, verify_motor_mount.md, verify_vibration_anti_rotation.md, commercial_tube_clamps.md, community_clamp_tips.md
2. https://discuss.ardupilot.org/t/quadplane-tips-and-hints/52208 — 본문, verify_motor_mount.md, commercial_vtol_boom_joints.md
3. https://arrowair.com/spearhead/reference-guide/ardupilot-quadplane — 본문, verify_motor_mount.md, commercial_vtol_boom_joints.md
4. https://discuss.ardupilot.org/t/mini-talon-quadplane-conversion/19763?page=8 — 본문, verify_vibration_anti_rotation.md, commercial_vtol_boom_joints.md, open_source_printable_designs.md
5. https://discuss.ardupilot.org/t/cnc-cutting-carbon-tube/92306 — 본문, verify_vibration_anti_rotation.md, community_clamp_tips.md, engineering_clamp_rules.md
6. https://uwarg-docs.atlassian.net/wiki/spaces/MEC/pages/2213904402/Rear+Motor+Mount+Clamp+Design+Report — 본문, verify_motor_mount.md, community_clamp_tips.md
7. https://discuss.ardupilot.org/t/qplane-yaw-unstable-due-to-mechanical-flex-possible-shorter-booms/40939 — 본문, community_clamp_tips.md
8. https://discuss.ardupilot.org/t/reinforcement-for-vtol-wing-twist/87632 — 본문, verify_wing_fuselage_joint.md, community_clamp_tips.md
9. https://discuss.ardupilot.org/t/quadplane-pitches-up-using-v3-8-0-beta-5/18993?page=2 — 본문, commercial_vtol_boom_joints.md
10. https://discuss.ardupilot.org/t/how-to-reduce-oscillation-of-vtols-arms/99452 — 본문, verify_vibration_anti_rotation.md, community_clamp_tips.md
11. https://discuss.ardupilot.org/t/how-to-reduce-a-heavy-oscillation-of-quad-plane-vtols-arms/99476 — 본문, verify_vibration_anti_rotation.md, community_clamp_tips.md
12. https://discuss.ardupilot.org/t/frame-vibrations-theory/57170 — 본문, verify_vibration_anti_rotation.md, community_clamp_tips.md
13. https://discuss.ardupilot.org/t/skywalker-x8-vtol-design/31064 — 본문, verify_motor_mount.md, commercial_tube_clamps.md, commercial_vtol_boom_joints.md
14. https://discuss.ardupilot.org/t/pixhawk-overheat/140926 — 본문, gap_completeness.md
15. https://discuss.ardupilot.org/t/a-tale-of-two-quadplanes/18856 — 본문, gap_completeness.md
16. https://discuss.ardupilot.org/t/3d-printed-cygnet-vtol-build-motor-only-no-control-surfaces-petg-version/142979 — 본문, verify_other.md, open_source_printable_designs.md
17. https://muginuav.com/wp-content/uploads/2021/03/Mugin-4450-VTOL-brief-installation-manual-03262021.pdf — 본문, verify_motor_mount.md, verify_other.md, rest_of_airframe_joints.md, commercial_vtol_boom_joints.md
18. https://www.muginuav.com/product/mugin-2-pro/ — 본문, verify_motor_mount.md, commercial_vtol_boom_joints.md
19. https://www.muginuav.com/product/mugin-gv500c-airframe-kit/ — 본문, verify_wing_panel_joint.md, rest_of_airframe_joints.md, commercial_vtol_boom_joints.md
20. https://www.muginuav.com/mugin-4720-motor-mount-upgrade/ — 본문, gap_completeness.md
21. https://patents.google.com/patent/US12129057B2/en — 본문, verify_tail_boom_joint.md
22. https://www.flyingtech.co.uk/product/tarot-25mm-aluminium-motor-mount-tl25a3/ — 본문, verify_motor_mount.md, commercial_tube_clamps.md, commercial_vtol_boom_joints.md
23. https://www.getfpv.com/tarot-25mm-aluminum-motor-mount.html — 본문, verify_motor_mount.md, commercial_tube_clamps.md
24. https://rcdrone.top/products/rcdrone-cnc-aluminum-motor-mount-20mm-22mm-25mm-28mm-30mm-for-agricultural-drone-carbon-fiber-tube-multirotor-uav-frame — 본문, verify_motor_mount.md, commercial_tube_clamps.md
25. https://rcdrone.top/products/4pcs-original-hobbywing-x6-power-system-motor — 본문, verify_motor_mount.md, commercial_tube_clamps.md
26. https://rcdrone.top/products/src-rjx3660-rjxhobby-1pcs-25mm-clip-pipe-tube-clamp — 본문, commercial_tube_clamps.md, commercial_vtol_boom_joints.md
27. https://rcdrone.top/products/src-rjx3958-16mm-rjxhobby-1pcs-16-20-25mm-pipe-clip-tubing-clamp-fastener-carbon-tube-fixed-joint-for-rc-plant-agriculture-uav-drone — 본문, commercial_tube_clamps.md
28. https://rcdrone.top/products/src-rjx3673-40mm-rjx-1pcs-aluminum-alloy-40-45mm-tube-clamp-fixture-clip-pipe-bracket-for-uav-drone-spare-parts — 본문, commercial_tube_clamps.md
29. https://rcdrone.top/products/rjxhobby-tee-tripod-connector-clamp-25mm-to-16mm-landing-gear-tube-clip-for-quadcopter-multicopter-diy-model-airplane — 본문, verify_vibration_anti_rotation.md, commercial_tube_clamps.md
30. https://portal.freeflysystems.com/products/accessory-mount — 본문, commercial_tube_clamps.md
31. https://www.flyingtech.co.uk/product/tarot-shock-absorbing-tube-clamp-10-12mm-2pcs-tl8x007/ — 본문, verify_vibration_anti_rotation.md, commercial_tube_clamps.md
32. https://docs.px4.io/main/en/frames_vtol/vtol_quadplane_volantex_ranger_ex_pixhawk.html — 본문, verify_motor_mount.md, commercial_tube_clamps.md
33. https://flightory.com/wp-content/uploads/2025/02/STALLION-MANUAL-VTOL-V2.pdf — 본문, verify_motor_mount.md, rest_of_airframe_joints.md, community_clamp_tips.md, open_source_printable_designs.md
34. https://flightory.com/wp-content/uploads/2026/04/STORK-USER-MANUAL-VTOL.pdf — 본문, verify_fasteners_inserts.md, verify_motor_mount.md, verify_other.md, rest_of_airframe_joints.md, open_source_printable_designs.md
35. https://docs.deltaquad.com/evo/maintenance/deltaquad-evo-maintenance-kit/vtol-arm-change — 본문, rest_of_airframe_joints.md, commercial_vtol_boom_joints.md
36. https://docs.deltaquad.com/evo/setup/assembly — 본문, verify_wing_fuselage_joint.md, verify_wing_panel_joint.md, rest_of_airframe_joints.md, commercial_vtol_boom_joints.md
37. https://patents.google.com/patent/US10604253 — 본문, commercial_vtol_boom_joints.md
38. https://patents.google.com/patent/US11034448 — 본문, verify_vibration_anti_rotation.md, commercial_vtol_boom_joints.md
39. https://patents.google.com/patent/US12103717 — 본문, verify_wing_fuselage_joint.md, rest_of_airframe_joints.md, commercial_vtol_boom_joints.md
40. https://patents.google.com/patent/US11225332 — 본문, verify_other.md, commercial_vtol_boom_joints.md
41. https://patents.google.com/patent/US12071216 — 본문, verify_other.md, commercial_vtol_boom_joints.md
42. https://patents.google.com/patent/US4591114 — 본문, gap_completeness.md
43. https://www.staffordmfg.com/axial-holding-power/ — 본문, engineering_clamp_rules.md
44. https://www.tribonet.org/calculators/clamp-bushing-torque-capacity-calculator/ — 본문, engineering_clamp_rules.md
45. https://boltscience.com/pages/vibloose.htm — 본문, verify_vibration_anti_rotation.md, engineering_clamp_rules.md
46. https://www.boltscience.com/pages/embedding.htm — 본문, verify_fasteners_inserts.md, engineering_clamp_rules.md
47. https://www.bossard.com/ie-en/knowledge-hub/resources/online-calculators-and-converters/torque-and-preload-calculator-with-nut-factor — 본문, verify_fasteners_inserts.md, engineering_clamp_rules.md
48. https://www.cnckitchen.com/blog/threaded-inserts-for-3d-prints-cheap-vs-expensive — 본문, verify_fasteners_inserts.md, commercial_tube_clamps.md, community_clamp_tips.md, engineering_clamp_rules.md
49. https://cnckitchen.com/blog/are-our-heat-set-insert-datasheets-wrong — 본문, verify_fasteners_inserts.md, open_source_printable_designs.md
50. https://www.cnckitchen.com/blog/helicoils-threaded-insets-and-embedded-nuts-in-3d-prints-strength-amp-strength-assessment — 본문, verify_fasteners_inserts.md, rest_of_airframe_joints.md
51. https://cnckitchen.com/blog/stop-printing-flat-the-45-secret-for-stronger-parts — 본문, engineering_clamp_rules.md
52. https://facfox.com/docs/?p=167429 — 본문, verify_fasteners_inserts.md, community_clamp_tips.md
53. https://xometry.pro/en/topic/improving-heat-set-insert-retention-in-fdm-printed-abs-brackets/ — 본문, gap_completeness.md
54. https://assets.testequity.com/te1/Documents/pdf/loctite/Loctite_1329505_243_Technical-Datasheet_0125.pdf — 본문, verify_vibration_anti_rotation.md
55. https://rcexplorer.se/blog/2014/12/7885/ — 본문, verify_fasteners_inserts.md
56. https://www.mdpi.com/2076-3417/12/6/3001/html — 본문, community_clamp_tips.md
57. https://eprints.whiterose.ac.uk/133457 — 본문, verify_vibration_anti_rotation.md, engineering_clamp_rules.md
58. https://forum.prusa3d.com/forum/how-do-i-print-this-printing-help/pinch-part — 본문, open_source_printable_designs.md
59. https://foil.zone/t/3d-printing-material-for-motor-mount/15489 — 본문, gap_completeness.md, commercial_tube_clamps.md, community_clamp_tips.md
60. https://forum.v1e.com/t/printer-settings-for-pla/11494 — 본문, community_clamp_tips.md
61. https://magazine.raspberrypi.com/articles/experiments-with-strong-3d-prints — 본문, verify_other.md
62. https://www.printables.com/model/1434328-shaft-collar-clamping-collar-kit — 본문, gap_completeness.md, open_source_printable_designs.md
63. https://can.oneupcomponents.com/pages/carbon-handlebar-stem-install — 본문, commercial_tube_clamps.md
64. https://ctyeh.com/articles/641?lang=en — 본문, engineering_clamp_rules.md
65. https://www.finishlineusa.com/products/bicycle-greases/fiber-grip- — 본문, verify_vibration_anti_rotation.md, commercial_tube_clamps.md
66. https://knowledgebase.agrispraydrones.com/t40-t20p-tightening-arm-mounting-pins — 본문, commercial_tube_clamps.md
67. https://knowledgebase.agrispraydrones.com/inspecting-the-arm-of-the-aggress-t50-drone — 본문, gap_completeness.md
68. https://www.ligpower.com/cn/product/mn501-s-kv360-motor-navigator-type.html — 본문, gap_completeness.md
69. https://forum.makerforums.info/t/what-is-the-max-temperature-of-the-brushless-motor-and-at-what-temperature-does/68049 — 본문, gap_completeness.md
70. https://3dlabprint.com/shop/polyair-1-0/ — 본문, verify_other.md, community_clamp_tips.md
71. https://www.wevolver.com/article/annealing-pla-to-maximize-strength-and-heat-resistance — 본문, verify_other.md
72. https://engx.theiet.org/f/discussions/31390/does-anyone-have-details-about-the-galvanic-interaction-between-aluminum-and-carbon-fiber-in-a-wet-environment/149109 — 본문, gap_completeness.md
73. https://library.modelaviation.com/article/rc-helicopters-201404 — 본문, gap_completeness.md
74. https://www.flitetest.com/articles/MPX_connectors_as_servo_harness_ — 본문, gap_completeness.md
75. https://www.readymaderc.com/products/details/87079-jx9-multi-wire-vtol-pro-connector-with-power-and-signal-pin-connectors — 본문, gap_completeness.md
76. https://www.nextfpv.com/products/hee-wing-t2-cruza-1-2m-wingspan-pnp — 본문, verify_tail_boom_joint.md
77. https://makerworld.com/models/2530068 — 본문, open_source_printable_designs.md
78. https://www.gator-rc.com/products/7-8-wing-tube-set-carbon-fiber-w-sleeve-gator — 본문, verify_wing_panel_joint.md, rest_of_airframe_joints.md
79. https://www.gator-rc.com/products/gator-rc-m4-metric-full-threaded-nylon-wing-bolts-white-4-pack — 본문, gap_completeness.md
80. https://makerworld.com/models/1862539 — 본문, verify_wing_fuselage_joint.md, rest_of_airframe_joints.md
81. https://flyrc.com/?p=1318 — 본문, verify_hatch_access.md, rest_of_airframe_joints.md
82. https://stunthanger.com/smf/building-techniques/your-ideas-on-a-hatch-and-it — 본문, verify_hatch_access.md, rest_of_airframe_joints.md
83. https://hn.svelte.dev/item/44241278 — 본문, verify_other.md, open_source_printable_designs.md
84. https://jvs.sjtu.edu.cn/EN/Y2021/V40/I22/175 — 본문, gap_completeness.md
85. https://cnckitchen.com/blog/tipps-amp-tricks-fr-gewindeeinstze-im-3d-druck-3awey — verify_fasteners_inserts.md, community_clamp_tips.md
86. https://www.digikey.com/es/maker/tutorials/2025/intro-to-freecad-part-4-how-to-use-heat-set-inserts — verify_fasteners_inserts.md, engineering_clamp_rules.md
87. https://rcexplorer.se/?p=7885 — verify_fasteners_inserts.md, community_clamp_tips.md, engineering_clamp_rules.md
88. https://www.e3s-conferences.org/10.1051/e3sconf/202455201027 — verify_fasteners_inserts.md, engineering_clamp_rules.md
89. https://www.spirol.com/resources/white-papers/how-to-ensure-bolted-joint-integrity/ — verify_fasteners_inserts.md, engineering_clamp_rules.md
90. https://fastfixtechnology.com/technical/how-to-ensure-bolted-joint-integrity-when-using-a-compression-limiter-in-a-plastic-assembly — verify_fasteners_inserts.md
91. https://www.spirol.com/product/compression-limiters/ — verify_fasteners_inserts.md
92. https://www.worldronemarket.com/product/cuav-raefly-vt260-vtol-uav/ — verify_hatch_access.md, commercial_vtol_boom_joints.md
93. https://openelab.io/products/hobbywing-x9-plus-thrust-system — verify_motor_mount.md, commercial_tube_clamps.md
94. https://discuss.ardupilot.org/t/nimbus-tricopter-vtol/31042/1201 — verify_motor_mount.md, commercial_tube_clamps.md
95. https://blog.uavmodel.com/petg-vs-pla-for-drone-accessories-when-to-use-each-material/ — verify_motor_mount.md, community_clamp_tips.md
96. https://enterprise-insights.dji.com/blog/matrice-350-top-8-features — verify_other.md, commercial_tube_clamps.md
97. https://github.com/StephenCarlson/MiniHawk-VTOL — verify_other.md, open_source_printable_designs.md
98. https://pmc.ncbi.nlm.nih.gov/articles/PMC7764475 — verify_other.md, engineering_clamp_rules.md
99. https://arxiv.org/abs/2302.11240v2 — verify_other.md, engineering_clamp_rules.md
100. https://avesis.uludag.edu.tr/yayin/07f58e46-3550-414a-bdec-bc5fb5bfe20f/stress-relaxation-of-3d-printed-pla-of-various-infill-orientations-under-tensile-and-bending-loadings — verify_other.md
101. https://patents.justia.com/patent/12129057 — verify_tail_boom_joint.md, rest_of_airframe_joints.md
102. https://www.maverickdrone.com/products/agras-t30-m1-arm-parts-package — verify_vibration_anti_rotation.md, commercial_tube_clamps.md
103. https://www.boltscience.com/pages/PrevailingTorqueNuts.htm — verify_vibration_anti_rotation.md, engineering_clamp_rules.md
104. https://dspace.ub.uni-siegen.de/handle/ubsi/2503 — verify_vibration_anti_rotation.md, rest_of_airframe_joints.md
105. https://www.gliderireland.net/forum/index.php/topic,909.0.html — verify_wing_fuselage_joint.md, rest_of_airframe_joints.md
106. https://makerworld.com/models/1810710 — verify_wing_panel_joint.md, open_source_printable_designs.md
107. https://www.galaxus.fr/en/s5/product/emcotec-ewc9-area-plug-rc-cables-plugs-23314618 — gap_completeness.md
108. https://www.modelaviation.com/node/1926 — gap_completeness.md
109. https://www.ulanzi.com/en-gb/blogs/knowledges/galvanic-corrosion-camera-rigging-wet-shoots-prevention — gap_completeness.md
110. https://phantompilots.com/threads/phantom-4-falling-from-sky-prop-screws-loose.78522/page-2 — gap_completeness.md
111. https://forum.largemodelassociation.com/viewtopic.php?p=49364 — gap_completeness.md
112. https://makerworld.com/ko/models/2608769-universal-parametric-split-ring-generator — gap_completeness.md, engineering_clamp_rules.md, open_source_printable_designs.md
113. https://www.printables.com/model/15350-quick-clamp-pipe-clamp-16mm-rohrschelle-quick-sche — gap_completeness.md
114. https://cfmetrologie.edpsciences.org/fr/articles/metrology/pdf/2019/01/metrology_cim2019_26003.pdf — gap_completeness.md
115. https://electronilab.co/wp-content/uploads/2024/06/PLA_Data_Sheet_Sunlu_Electronilab.pdf — gap_completeness.md
116. https://www.barcs.co.uk/forums/topic/10273-proglide-v-tail-rapid-prototype/ — gap_completeness.md
117. https://patents.google.com/patent/US12129057 — rest_of_airframe_joints.md
118. https://www.cnckitchen.com/blog/are-our-heat-set-insert-datasheets-wrong — rest_of_airframe_joints.md
119. https://www.cnckitchen.com/blog/tips-and-tricks-for-heat-set-inserts — rest_of_airframe_joints.md
120. https://www.getfpv.com/planes/fpv-planes/heewing-t2-cruza-1-2m-wingspan-plane-pnp.html — rest_of_airframe_joints.md
121. https://docs.px4.io/main/en/frames_vtol/vtol_quadplane_volantex_ranger_ex_pixhawk — rest_of_airframe_joints.md
122. https://befr.rs-online.com/web/p/thread-lock/2086416 — rest_of_airframe_joints.md
123. https://old.adact.me/post/typical-embedding-loss-in-bolted-joint — rest_of_airframe_joints.md
124. https://rcdrone.top/products/rjx-30mm-aluminum-cnc-folding-piece-arm-pipe-clamp-folding-pipe-holder-parts-for-plant-agriculture-uav-drone-machine-arm — commercial_tube_clamps.md
125. https://rpls.com/?p=1492573 — commercial_tube_clamps.md
126. https://docs.deltaquad.com/tac/maintenance/deltaquad-evo-maintenance-kit/vtol-arm-replacement — commercial_vtol_boom_joints.md
127. https://discuss.ardupilot.org/t/mini-talon-quadplane-conversion/19763?page=12 — commercial_vtol_boom_joints.md, open_source_printable_designs.md
128. https://docs.px4.io/v1.16/en/frames_vtol/vtol_quadplane_volantex_ranger_ex_pixhawk.html — commercial_vtol_boom_joints.md
129. https://www.jouav.com/products/cw-25e.html — commercial_vtol_boom_joints.md
130. https://ardupilot.org/plane/docs/common-makeflyeasy-fighter-vtol.html — commercial_vtol_boom_joints.md
131. https://www.suasnews.com/2019/01/foxtech-baby-shark-260-vtol/ — commercial_vtol_boom_joints.md
132. https://phantompilots.com/threads/scared-to-try-motor-reinforcement-plates.120825/ — community_clamp_tips.md
133. https://lulzbot.com/learn/tips-and-tricks-heat-set-inserts — community_clamp_tips.md
134. https://www.jawstec.com/?p=75605 — community_clamp_tips.md
135. https://ascentoutdoors.com/products/finish-line-fiber-grip-tube — community_clamp_tips.md
136. https://rpls.com/forums/strictly-surveying/carbon-fiber-rods-reinforcement-for-bipod-clamp-zone/ — community_clamp_tips.md
137. https://www.cnckitchen.com/blog/tipps-amp-tricks-fr-gewindeeinstze-im-3d-druck-3awey — engineering_clamp_rules.md, open_source_printable_designs.md
138. https://all3dp.com/2/3d-printing-shells-all-you-need-to-know/ — engineering_clamp_rules.md
139. https://siddament.com.au/blogs/filament-guide-au/annealing-pla-for-strength — engineering_clamp_rules.md
140. https://doaj.org/article/a938098e2b784212bbb5df2b0dfd21b8 — engineering_clamp_rules.md
141. https://www.tribology.rs/journals/2024/2024-1/2024-1-09.html — engineering_clamp_rules.md
142. https://atna-mam.utcluj.ro/index.php/Acta/article/view/2652 — engineering_clamp_rules.md
143. https://forum.bikeradar.com/discussion/comment/20214723 — engineering_clamp_rules.md
144. https://uu245-102.uludag.edu.tr/entities/publication/25e34185-3638-47a1-9c7d-fdaf92abf7fe — engineering_clamp_rules.md
145. https://flightory.com/?p=24671 — open_source_printable_designs.md
146. https://www.grabcad.com/skyvein-1/models — open_source_printable_designs.md
147. https://www.cgtrader.com/3d-models/aircraft/military-aircraft/quadplane-condor — open_source_printable_designs.md
148. https://britastro.org/?p=582849 — open_source_printable_designs.md
149. https://discuss.ardupilot.org/t/eclipson-e-vtol-3d-printable-dual-motor-tailsitter/80324?page=3 — open_source_printable_designs.md
