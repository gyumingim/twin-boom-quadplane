# 상용 VTOL/쿼드플레인: 붐↔날개 결합, 리프트 모터↔붐 결합 조사

작성 2026-10-07 · 조사 전용 (설계 파일은 고치지 않음) · 대상 기체: 2050 mm 트윈붐 쿼드플레인, 약 8.5 kg, MN501-S + 18in, 카본 붐 Ø25.
우리 현재 설계: `design/cad/parts_nodes.py` (붐 × 주 스파 교차 클램프 + 아래 반쪽 캡 M3×20 4개, 뒤 클램프 + 캡 M3×20 2개),
리뷰 `design/cad/reviews/rev3_1_nodes_review.md` (D2 뒤 클램프 하중 경로 없음, D7 붐 롤 고정은 마찰만).
제조사 문서에 숫자가 없는 것은 "없음"으로 적었다. 직접 확인하지 못한 수치는 **추정**이라고 표시했다.

## 요약 (먼저 볼 것)
1. 상용 대형 기체(Mugin)는 붐을 **날개에 공장에서 붙이고**, 모터 받침은 붐을 **위에서 걸터앉는 U자 안장(saddle)** 에 붙인다. ESC는 붐 속 해치 안. 모터 받침은 **5° 앞기울기**를 몸체에 넣는다.
2. 붐을 떼는 기체(DeltaQuad Evo)는 **T자 단면 받침 + 양쪽 정렬 홈**에 붐을 곧게 밀어 넣고 **나사 2개**(중간 강도 나사고정제)로 잡는다. 붐마다 회전 방향 각인(키잉).
3. 날개 결합의 상용 표준은 **스파 2개(굵은 앞 + 가는 뒤) + 막힌 구멍 + 비대칭 키(직육면체)** + 딸깍 잠금. 우리 날개 이음에 그대로 대응된다.
4. 커뮤니티 결론: **진동 받는 모터를 3D 프린트 부품에 직접 달면 튜브 앞쪽에서 피로 파손**. 모터는 카본(또는 구입 금속 마운트)에 직접, 프린트는 받침/와셔 역할로.
5. 붐을 날개에 짧게 물리면 비틀림이 크다 → 붐을 **긴 길이로** 잡는 것이 핵심 (Skywalker X8 개조 사례, ArduPilot 가이드).

## 항목

### 1. Mugin 4450 VTOL — 모터 받침 = 붐을 걸터앉는 U자 안장 + 드릴 체결
- 무엇: 공식 조립 설명서 4·5장 사진. 흰색 복합재 **역U자 안장**(위쪽 평판에 모터 PCD 구멍)이 붐 위에 걸쳐지고, 붐을 관통 드릴해 나사로 고정. 모터 받침은 "기울여 설치(inclined)". 앞 모터는 중앙날개 앞전에서 78 cm, 뒤 모터는 뒷전에서 77 cm. 배선 확인 후 접착·밀봉. 나사는 "screw glue(나사고정제)" 필수.
- ESC: 붐 윗면을 길게 잘라낸 **해치 속에 ESC 2개**를 넣고 덮개로 닫음(사진 p16~17). 붐 끝에 스마트폰 수평계를 올려 모터 각도 확인(p18).
- 출처: https://muginuav.com/wp-content/uploads/2021/03/Mugin-4450-VTOL-brief-installation-manual-03262021.pdf (p13, p19, p35)
- 우리에게: 구입 모터마운트가 클램프식이면 그대로, 평판식이면 "PLA 안장 + 붐 관통 볼트"는 금지(우리 나사 규칙 M3×8/12/20, 붐 드릴은 강도 저하). 대신 **수평계 확인 절차**와 **기울기를 받침에 내장**하는 아이디어 채택 가능.

### 2. Mugin GV293(Mugin-2 Pro) — 붐 2분할 + 모터 받침 5° 내장
- 무엇: "Each boom is divided into two sections to simplify transport", "VTOL motor mounting bases are integrated into the structure with a 5-degree offset angle".
- 출처: https://www.muginuav.com/product/mugin-2-pro/
- 우리에게: 우리 붐 길이가 240 출력 한계와 무관(카본 구입)하므로 분할은 불필요. 5° 앞기울기 값은 ArduPilot 권장 3~6°(항목 9)와 일치 → 구입 마운트 아래 PLA 쐐기 또는 클램프 축 기울기로 반영 검토(**[확인 필요]** 우리 값).

### 3. Mugin GV500 — 모터 마운트 300 kg 정하중, 붐 앞/뒤 이음 2.5배, 금속 래치
- 무엇: 재설계된 모터 마운트가 정적 매달기 시험에서 각 300 kg 이상 무변형. 붐 앞·뒤 구간 연결부가 정하중 2.5배로 강화 → "takeoff/landing 중 진동·변형 제거". 중앙날개↔외측 날개 내부 래치를 강철+나무 → 전부 알루미늄으로(반복 조립 시 유격 문제 해결). 중앙날개는 외부 래치 대신 동체에 볼트.
- 출처: https://www.muginuav.com/product/mugin-gv500c-airframe-kit/
- 우리에게: 상용사도 **붐 이음부·모터 마운트의 진동/변형**과 **반복 조립 유격**을 가장 먼저 고쳤다는 근거. 우리 PLA 클램프는 인서트 반복 조임 유격(특히 캡 M3×20)이 같은 위험 → 캡 나사 자리 100 % modifier 유지, 붐 홈 둘레 지압면 확보가 우선.

### 4. DeltaQuad Evo — VTOL 암 = T단면 받침 + 양쪽 정렬 홈 + 나사 2개
- 무엇: "The T-section mount has an alignment groove for the VTOL arm on each side." 암을 홈에 맞춰 **곧게 밀어 넣고**(좌우·상하로 흔들지 말 것), 랜딩기어 다리 밑의 **긴 나사 2개**를 2번 육각렌치로 "적당한 힘"으로 조임, 나사 끝에 **중간 강도 나사고정제**. 암 속 각인 = 받침 각인(CW 2, CCW 2) 일치시켜야 함.
- 출처: https://docs.deltaquad.com/evo/maintenance/deltaquad-evo-maintenance-kit/vtol-arm-change , https://docs.deltaquad.com/tac/maintenance/deltaquad-evo-maintenance-kit/vtol-arm-replacement
- 우리에게: 우리 붐 롤 고정(D7, 마찰만)에 대한 직접 답: **원형 붐에 평면/홈이 맞물리는 키** 또는 **나사 축이 붐 벽을 지나는 위치 고정**. 우리는 붐 드릴을 피하려면 PLA 클램프 안쪽에 **붐에 끼우는 PLA 키 링(붐 끝 마개와 일체)** 로 대체 가능(추정). 좌우 붐 오장착 방지 각인/비대칭 형상도 채택 가치.

### 5. DeltaQuad Evo — 날개 = 스파 2개 막힌 구멍 + 비대칭 직육면체 키 + 딸깍 잠금
- 무엇: 앞쪽 굵은 스파, 뒤쪽 가는 스파를 동체 **막힌 구멍**에 밀어 넣음. 굵은 스파 앞에 **직육면체 키**가 있어 좌우 바꿔 끼우기 불가. 잠금이 "딸깍" 소리 + 동체와 **면일치(flush)** 여야 정상 장착.
- 출처: https://docs.deltaquad.com/evo/setup/assembly
- 우리에게: 우리 외측 날개↔노드 이음(스파 Ø18 + 뒤봉 Ø10, 혀 2개)과 같은 구조. **좌우 오조립 방지 키**와 **"면일치=정상" 시각 확인**을 조립 설명서 점검 항목으로 넣을 수 있음. 공구 없는 딸깍 잠금은 우리 규칙(나사 체결)과 충돌하므로 참고만.

### 6. Autoflight(오토플라이트) 특허 US12103717 — 원뿔 락헤드 + 스프링 볼트 + 잠금판
- 무엇: 날개 쪽 **원뿔 끝 락헤드**(둘레 잠금 홈), 동체 쪽 쉘 안에 스프링 복귀 볼트 + 수직으로 미끄러지는 얇은 잠금판. 원뿔면이 잠금판을 밀어 자동 체결, 4면 지지 클램핑 홈으로 힘 분산.
- 출처: https://patents.google.com/patent/US12103717
- 우리에게: 공구 없는 체결은 범위 밖. 다만 **원뿔 안내면(리드인 챔퍼)** 으로 끼울 때 자동 정렬시키는 원리는 우리 PLA 소켓 입구 45° 챔퍼로 바로 응용 가능.

### 7. Boeing/Insitu 특허 US12071216 — 도브테일 탭, 비행 방향 반대로 삽입
- 무엇: 날개·꼬리를 **도브테일 단면 탭**으로 슬롯에 삽입. 삽입 방향을 **비행 방향의 반대**로 하여 비행 중 공기력이 결합을 더 조이게 함. 스프링 로크 핀으로 이탈 방지.
- 출처: https://patents.google.com/patent/US12071216
- 우리에게: 우리 꼬리↔붐, 붐 앞 마개 등에서 **하중 방향이 접촉면을 누르게** 배치하면 나사는 위치 유지만 하게 됨(나사 인장 감소). 노드 캡 나사 4개가 리프트 추력 때 인장을 받는지 압축을 받는지 점검할 기준으로 쓸 것.

### 8. Skyyfish 특허 US10604253 — 암 피팅: C자 받침대 + 캠 클램프 + 커넥터 보호
- 무엇: 기체판 사이 **C자 크래들**이 원형 암을 받치고, 캠/압축 클램프로 조임, 선택적으로 스프링 핀이 암 구멍을 관통해 빠짐 방지. 정렬 돌기가 커넥터 핀보다 거리 H 앞에 있어 핀 보호.
- 출처: https://patents.google.com/patent/US10604253
- 우리에게: 우리 "클램프 블록(위) + 캡(아래)"이 이 C 크래들 + 클램프와 같은 계열. 회전·빠짐 방지를 마찰에만 맡기지 않고 **관통 핀 1개**를 두는 것이 상용 관행 → B1(회전 고정 핀 자리만) 결정에 근거로 사용.

### 9. ArduPilot QuadPlane Tips — H(앞뒤 날개 시위 방향) 붐이 항력 최소, 3~6° 앞기울기, 비틀림 경고
- 무엇: "H frame mounting fore-aft (on the wings in line with wing chord) is the least drag", 다만 날개 구조에 따라 과도한 굽힘 가능. 장착부가 비틀리면 "serious performance impacts". 리프트 모터 **3~6° 앞기울기** 권장. 정렬 점검: 기체를 수평으로 받치고 프롭 끝↔탁자 거리 측정, 로그 RCOUT에서 대각 모터 쌍 출력 차이로 불일치 검출.
- 출처: https://discuss.ardupilot.org/t/quadplane-tips-and-hints/52208
- 우리에게: 우리 배치(앞뒤 붐)가 맞음. 클램프 강성 = 비행성능 문제이므로, 붐 롤·피치 유격이 곧 모터 기울기 오차가 됨 → 조립 후 프롭 끝 높이 측정 절차를 조립 설명서에 넣기.

### 10. Arrow Air Spearhead 가이드 — 몇 도 어긋나면 요 권한 상실, 의도적 1~2° 기울기
- 무엇: "A few degrees of misalignment can eliminate yaw authority", 인접 같은 방향 회전 모터를 토크 방향으로 1~2° 기울여 요 권한 증가, 25 kg급은 3~5° 앞기울기, 모터 원판 위아래 완전 개방 필요, 마운트는 최대이륙중량 호버 진동·하중을 견뎌야.
- 출처: https://arrowair.com/spearhead/reference-guide/ardupilot-quadplane
- 우리에게: 붐 롤 고정이 마찰뿐이면(D7) 롤 방향 1~2° 어긋남이 곧 요 권한 변화. 반대로 클램프에 **의도된 1~2° 롤 오프셋**을 넣는 선택지도 있음(추정, 해석 필요).

### 11. Perth UAV(커뮤니티, Mini Talon 쿼드플레인) — 3D 프린트 모터 마운트가 튜브 앞쪽에서 피로 파손
- 무엇: "the 3D parts failed in front of the tube from fatigue after a few flights due to the vibrations of the prop/motor", 균형 잡힌 프롭도 붐 위를 지날 때 압력 변동이 생김. 해결: 모터를 **카본 평판(3×15 mm)에 직접**, 프린트는 앞기울기 와셔만. 다른 사용자는 ABS 40~50 % 채움, 밀폐 챔버로 성공.
- 출처: https://discuss.ardupilot.org/t/mini-talon-quadplane-conversion/19763?page=8
- 우리에게: 우리는 "구입 모터마운트" 예외가 있어 모터는 금속/카본 마운트 → 붐에 직접. **PLA는 모터 하중 경로에 넣지 않는다**는 원칙을 확정할 근거. PLA 노드 클램프는 진동이 감쇠된 붐 뿌리 쪽이라 상대적으로 안전하지만, 붐 홈 둘레 100 % modifier는 유지.

### 12. ArduPilot 커뮤니티 — 날개 비틀림 10~15°, 붐은 동체 가까이, 평판 카본 암은 너무 유연
- 무엇: 미분 추력 + 붐 지렛대로 날개가 10~15° 비틀림. 붐을 주 지지점에 가깝게. 평판 카본 암은 너무 유연해 3D 프린트 부품으로 카본 튜브를 동체에 고정. 15 mm 평판 카본 스파는 단방향 섬유라 비틀림에 약함.
- 출처: https://discuss.ardupilot.org/t/quadplane-pitches-up-using-v3-8-0-beta-5/18993?page=2 , https://discuss.ardupilot.org/t/mini-talon-quadplane-conversion/19763?page=12
- 우리에게: 우리 붐 위치(스파 교차 노드)는 맞는 방향. 비틀림은 스파↔붐 노드의 **두 점 짝힘(주 클램프 + 뒤 클램프)** 이 있어야 줄어듦 → 리뷰 D2(뒤 클램프에 뒤 튜브 없음)를 먼저 해결해야 하는 근거.

### 13. Skywalker X8 VTOL 개조 — 붐을 넓은 판에 길게 접착, 붐에 배선 구멍 뚫지 말 것
- 무엇: 카본 판(300×150×1.5) 위에 15×15 사각 카본 붐을 접착, 알루미늄 사각관(12.8×12.8) 반쪽으로 붐을 잇기. 붐을 **긴 길이로 잡아** 비틀림 강성 확보(다른 빌더는 앞 스파 추가). 경고: "DO NOT cut holes into the booms to run your wires... those will be the first places to break on impact."
- 출처: https://discuss.ardupilot.org/t/skywalker-x8-vtol-design/31064 , https://docs.px4.io/v1.16/en/frames_vtol/vtol_quadplane_volantex_ranger_ex_pixhawk.html
- 우리에게: 우리 날개 쪽 배선 출구(wire pass x≈515, 붐 윗면 구멍)와 직접 관련 → 붐 구멍은 **굽힘 모멘트 작은 곳 + 구멍 가장자리 매끈하게**, 가능하면 붐 끝으로 배선. 접착 금지 규칙이므로 "긴 접촉 길이"는 클램프 길이(현 44 mm, 주 클램프 x 451.75–495.75)로 확보해야 함.

### 14. Tarot TL25A3 — Ø25 튜브 2쪽 클램프 모터 마운트 (구입품 기준치)
- 무엇: 6061-T6 CNC, 2쪽이 Ø25 튜브를 감싸 조임, **M4×8 4개**, 모터 판 두께 4 mm, X자 M4 슬롯, 배선 통과 슬롯, 58 g.
- 출처: https://www.flyingtech.co.uk/product/tarot-25mm-aluminium-motor-mount-tl25a3/
- 우리에게: MN501-S(우리 B5 [확인 필요] 바닥 PCD)에 맞는 구입 마운트 후보군의 기준. 금속 클램프도 **4개 나사 / 감싸는 2쪽** 이 표준 → 우리 PLA 캡 4개 나사 구성과 같음. 금속 대비 PLA는 지압 강도가 낮으므로 같은 나사 수면 클램프 폭을 넓혀야 함(추정).

### 15. RJXHOBBY Ø25 튜브 클램프 — 폭 36 mm, M3 나사, 20 g
- 무엇: 알루미늄, Ø25 튜브/카본관용, 폭 36 mm, M3×8 6개 + M3×18 2개 동봉, 20.3 g.
- 출처: https://rcdrone.top/products/src-rjx3660-rjxhobby-1pcs-25mm-clip-pipe-tube-clamp
- 우리에게: Ø25 금속 클램프도 **M3** 와 폭 약 36 mm 수준. PLA 노드 클램프 폭 44 mm는 금속보다 약간 넓은 정도 → 피로 여유는 작음(추정). 같은 계열 대안: 붐↔꼬리 등 작은 결합에 이런 구입 클램프는 재료 예외 대상이 아니므로 형상만 참고.

### 16. Autel 특허 US11034448 — 비원형 소켓으로 회전 방지
- 무엇: 접이식 암의 축 슬리브가 **비원형 내벽 소켓**에 끼워져 회전 방지("prevent rotation"), 캠 홈 + 가이드 블록 + 스프링으로 펼침/접힘 위치 고정.
- 출처: https://patents.google.com/patent/US11034448
- 우리에게: 원형 카본 붐에 회전 고정을 주는 가장 간단한 방법 = 붐 끝에 **비원형(D컷/육각) PLA 마개**를 끼우고 그 마개가 클램프의 비원형 자리에 물리는 것(추정). 붐 드릴 없이 D7 해결 후보.

### 17. James Pike 특허 US11225332 — 부서지는 페그 + 등록 핀 + 탈출 경사면
- 무엇: 모터 암이 동체 소켓에 **breakaway peg** 2개와 C자 탄성 클램프로 붙고, **등록 핀(registration pin)** 으로 횡 이동 최소화. 충돌 시 옆 힘을 커넥터 분리 힘으로 바꾸는 경사면.
- 출처: https://patents.google.com/patent/US11225332
- 우리에게: "충돌 때 싼 부품이 먼저 부서지게" 하는 설계 철학 → PLA 캡(5.7 g)이 붐·스파보다 먼저 깨지도록 하는 것은 우리에게 유리(교체 쉬움). 캡은 일부러 약한 부품으로 두는 것도 선택지.

### 18. CUAV Raefly VT260 · JOUAV CW-25E · MakeFlyEasy Fighter · Foxtech Baby Shark — "공구 없는 체결"은 광고 수준
- 무엇: VT260 "wing, aileron, and vertical tail buckle ... without tools"; CW-25E "quick connection structures, disassembles to 10 parts"; Fighter "entire apparatus dismounts without tools"; Baby Shark "quick-detach design". 구조 상세는 공개 자료에 없음.
- 출처: https://www.worldronemarket.com/product/cuav-raefly-vt260-vtol-uav/ , https://www.jouav.com/products/cw-25e.html , https://ardupilot.org/plane/docs/common-makeflyeasy-fighter-vtol.html , https://www.suasnews.com/2019/01/foxtech-baby-shark-260-vtol/
- 우리에게: 상용품은 대부분 **날개·꼬리만 공구 없이**, VTOL 암은 공장 고정 또는 나사(DeltaQuad). 우리도 노드 클램프는 "한 번 조이고 안 푼다"로 두고, 반복 분해는 외측 날개 이음에만 집중하는 것이 상용 관행과 일치.

## 조사하지 못한 것 / 한계
- Mugin 5000/6000 빌드 가이드 PDF는 404. Foxtech Great Shark, Heewing T1/T2 VTOL, Quantum Trinity, ATMOS(테일시터, 붐 없음)는 붐 결합 상세 공개 자료를 찾지 못함. Heewing은 날개 틸트 모터라 해당성 낮음.
- 특허는 실제 제품 적용 여부를 확인하지 못함(추정).
