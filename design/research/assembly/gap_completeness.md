# 빠진 관점 보충 조사 (completeness critic)

작성 2026-10-07 · 조사 전용(설계 파일 수정 없음) · 대상: 2050 mm 트윈붐 쿼드플레인 약 8.5 kg, MN501-S 360KV + 18in 4개, 카본 붐 Ø25/22, 일반 PLA, M3×8/12/20 + 인서트, 접착 없음.
기존 검증 목록(약 100항목)에 없던 관점만 모았다. 수치는 출처에 있는 것만 적었고, 우리 기체로 옮긴 값은 "추정".
참고: 이번 조사 도중 웹 검색 한도(턴당 200회, 모든 에이전트 공용)에 걸려 모터 정렬 측정 절차 등 일부는 더 찾지 못했다.

## 빠져 있던 관점 요약
1. **열** — 모터가 뜨거워지는데 PLA 클램프가 모터 바로 옆에 있다(기존 목록은 햇빛·차 안 열만 다룸).
2. **분해 지점의 전기 연결** — 날개/붐/꼬리 분해 지점의 커넥터 위치, 정렬, 전류 용량.
3. **배선 보호** — 카본은 전기가 통하고 관 끝·나사가 피복을 뚫는다.
4. **이종 재료 접촉** — 구입한 알루미늄 모터 마운트가 카본 관을 직접 잡는다(갈바닉 부식).
5. **현장 점검** — 나사 풀림 표시(토크 마킹), 팔 흔들어 보기, 정기 점검 주기.
6. **일부러 먼저 부러지는 곳(기계적 퓨즈)** — 사고 때 어디가 먼저 부러지게 할지.
7. **분할 클램프 출력 세부** — 틈 폭, 출력 방향, 인서트 축 방향을 두고 엇갈리는 주장.
8. **PLA·카본 열팽창 차이** — 영향은 작다(아래 계산), 기록용.

## 항목
| # | 분류 | 항목 | 내용 | 우리에게 적용 | 출처 |
|---|---|---|---|---|---|
| G1 | 모터 마운트 | T-MOTOR MN501-S KV360 온도 데이터 | 제조사 시험표: P18×6.1, 스로틀 100 %일 때 추력 약 4644 g, 923 W, **모터 86.2 °C**(주변 9.2 °C). P17×5.8 최대에서 57.5 °C | PLA 유리전이 약 60 °C. 구입한 알루미늄 마운트가 열을 PLA 노드/클램프로 전달. 호버 스로틀(8.5 kg/4 = 모터당 약 2.1 kg, 약 50 % 스로틀 추정)에서는 더 낮지만 여름 + 긴 호버 + 정지 직후 열이 스며드는 것을 고려해야 함. PLA는 모터 바닥면에 직접 닿지 않게, 금속 마운트와 PLA 사이에 공기 틈·좁은 접촉 띠를 두는 것(추정) | https://www.ligpower.com/cn/product/mn501-s-kv360-motor-navigator-type.html |
| G2 | 모터 마운트 | 커뮤니티: 모터 열로 PLA 마운트 변형 | "모터는 PLA를 무르게 할 만큼 뜨거워진다", PLA 약 60 °C 유리전이, 출력 어댑터가 모터 열로 변형된 사례 | G1과 함께: PLA 부품은 모터 몸체에서 멀리. 모터-붐 이음은 구입 금속 마운트가 맡고, PLA는 모터에서 떨어진 붐 구간만 잡는 현재 방식이 맞음 | https://forum.makerforums.info/t/what-is-the-max-temperature-of-the-brushless-motor-and-at-what-temperature-does/68049 , https://foil.zone/t/3d-printing-material-for-motor-mount/15489 |
| G3 | 모터 마운트 / 진동 | Mugin 4720 모터 마운트 개선 | 붐의 더 넓은 구간에 하중을 나눔, 진동 전달 42 % 감소(사내 시험), **ESC를 프롭 바로 아래에 두어 78→62 °C**, 모터 교체 45→15분, ESC 교체 30→10분 | ESC를 붐 속이나 노드 근처에 둔다면 열이 PLA로 가지 않게 프롭 바람이 닿는 곳에. 정비 시간 = 나사 수·접근성으로 설계 지표로 삼을 만함 | https://www.muginuav.com/mugin-4720-motor-mount-upgrade/ |
| G4 | 날개-동체 이음 / 배선 | 날개 뿌리 자동 연결 커넥터 특허 US4591114 | 날개와 동체에 커넥터를 **고정 장착**, 날개를 끼우면 저절로 연결. 핀-소켓에 "약간의 틈"과 탄성 접점으로 **위치 오차를 흡수**, 끝이 뾰족한 위치결정 핀 | 날개 중앙부/뿌리 갈빗대에 커넥터 자리를 출력해 두고, 기계 정렬(스파·핀)이 커넥터보다 먼저 맞물리게(Skyyfish 거리 H와 같은 원리). 커넥터는 약간 움직일 수 있게(뜬 장착, 추정) | https://patents.google.com/patent/US4591114 |
| G5 | 날개-동체 이음 / 배선 | 글라이더 날개 뿌리 커넥터 실무(MPX, Emcotec EWC9, D-sub) | MPX 6핀: 신호·소전류 6 A(짧게 10 A). EWC9는 뿌리 갈빗대에 나사로 고정. 서보 6개 날개도 플러그 하나로 | 에일러론·피토·등 신호는 MPX급 하나로 묶고 뿌리 갈빗대에 M3로 고정하는 자리를 만듦. **리프트 모터 전원에는 부족**(G7) | https://www.flitetest.com/articles/MPX_connectors_as_servo_harness_ , https://www.galaxus.fr/en/s5/product/emcotec-ewc9-area-plug-rc-cables-plugs-23314618 , https://www.modelaviation.com/node/1926 |
| G6 | 날개-동체 이음 / 배선 | JX9 VTOL 커넥터 | 전원 핀 2 + 신호 핀 7, 마찰 잠금, 날개 이음·퀵릴리스용(전류값 미기재) | 붐이 날개에 붙어 날개째 분리된다면 날개-동체 이음에 전원+신호 한 덩어리 커넥터 후보. 전류 등급 확인 필요 [확인 필요] | https://www.readymaderc.com/products/details/87079-jx9-multi-wire-vtol-pro-connector-with-power-and-signal-pin-connectors |
| G7 | 배선 | 쿼드플레인 전원 커넥터 용량 | 리프트 모터를 켤 때 순간 약 90 A가 흘러 14AWG·XT60에서 문제가 나 XT90으로 바꿈 | G1 표에서 모터 하나 최대 923 W. 분해 지점 커넥터(붐/날개)는 순간 전류 기준으로 고르고, 커넥터 하우징을 PLA 홈에 **고정**(빼고 꽂을 때 선이 당겨지지 않게) | https://discuss.ardupilot.org/t/a-tale-of-two-quadplanes/18856 |
| G8 | 배선 | 카본이 전기를 통해 생긴 단락 사례 | 비행 컨트롤러 받침 나사가 팔에서 나온 모터선 피복을 뚫었고, 카본 판이 회로를 이어 발열 → 나일론 스페이서가 녹음. 수축 테이프 + 보호 스페이서로 해결 | 붐 속 전선이 노드 클램프 나사(M3×20)나 붐 출구 구멍 가장자리에 닿지 않게: 나사 끝이 붐 홈 속으로 나오지 않는지 확인, 출구 구멍에 PLA 그로밋/부싱(추정) | https://discuss.ardupilot.org/t/pixhawk-overheat/140926 |
| G9 | 배선 | 진동으로 인한 피복 마모 | 케이블 타이를 너무 조이면 피복을 자르고, 헐거우면 떨면서 갈림. 보호 메쉬·찍찍이로 감쌈 | 붐 끝·출구에서 선을 PLA 클립으로 잡을 때 모서리를 둥글게, 선 묶음에 보호 슬리브 | https://library.modelaviation.com/article/rc-helicopters-201404 |
| G10 | 붐 클램프 | 카본-알루미늄 갈바닉 부식 | 물기가 있으면 카본(귀금속 쪽)과 알루미늄이 전지처럼 되어 알루미늄이 부식. 카본 잘린 끝·구멍에서 섬유가 드러나면 더 심함. 대책: 물리적 분리, 실리콘 유전 그리스 얇게 | 구입한 알루미늄 모터 마운트가 카본 붐을 직접 잡으므로, 습한 곳에서 쓴 뒤 점검 대상. 잘린 붐 끝을 그대로 알루미늄 안에 두지 않기(추정). PLA 부품은 해당 없음 | https://engx.theiet.org/f/discussions/31390/does-anyone-have-details-about-the-galvanic-interaction-between-aluminum-and-carbon-fiber-in-a-wet-environment/149109 , https://www.ulanzi.com/en-gb/blogs/knowledges/galvanic-corrosion-camera-rigging-wet-shoots-prevention |
| G11 | 진동/회전 방지 / 점검 | 토크 마킹(풀림 표시선) | 유성펜으로 나사 머리와 주변 플라스틱에 선을 이어 그어 두고, 선이 어긋나면 풀린 것 | 붐 클램프 M3 4개, 모터 마운트, 날개 고정 나사에 그어 두고 비행 전 점검표에 넣음. 비용 0, PLA 크리프로 풀리는 것을 일찍 발견 | https://phantompilots.com/threads/phantom-4-falling-from-sky-prop-screws-loose.78522/page-2 |
| G12 | 붐 클램프 / 점검 | 농업 드론 팔 점검 절차(DJI Agras T50) | 팔을 위아래로 흔들어 유격 확인, 유격이 있으면 분리 점검, 균열·응력 흔적 육안 확인, 월간 육안·연간 전체 점검, 700 비행시간 후 팔 교체 | 우리 비행 전 점검: 붐마다 손으로 비틀어 보기(회전·미끄럼), 클램프 테두리 하얗게 변함(응력 백화)·균열 확인. PLA 클램프는 수명 부품으로 보고 교체 주기를 정함(추정) | https://knowledgebase.agrispraydrones.com/inspecting-the-arm-of-the-aggress-t50-drone |
| G13 | 기타(사고 설계) | 나일론 날개 볼트 = 기계적 퓨즈 | RC 기체 날개를 나일론 볼트로 고정해 사고 때 볼트가 먼저 끊어져 날개 뿌리·동체를 보호. 반대 의견: 강철 볼트는 진동에 풀리기 쉽다/잘 안 풀린다로 엇갈림, 나일론 볼트가 끊기지 않고 날개를 뚫고 빠진 경험도 있음 | 우리는 M3 강철만 쓰므로 볼트를 퓨즈로 쓸 수 없음. 대신 "어느 PLA 조각이 먼저 부러지게 할지"(값싸고 다시 뽑기 쉬운 클램프 캡 등)를 일부러 정하고, 비싼 노드·날개 중앙부보다 약하게(추정) | https://www.gator-rc.com/products/gator-rc-m4-metric-full-threaded-nylon-wing-bolts-white-4-pack , https://forum.largemodelassociation.com/viewtopic.php?p=49364 |
| G14 | 붐 클램프 | 출력 분할 칼라 설계 팁 | 평평하게(끝면을 바닥에) 출력하면 조임 힘이 층을 가로질러 귀가 안 부러짐, 세우면 조일 때 갈라짐. **틈 2–5 mm**. 미끄럼 맞춤은 지름 +0.1~0.2, 꽉 잡기는 실측 지름 그대로. 벽 4줄 이상, 채움 40–60 % | 현재 노드 클램프(CAP_GAP 0.3 + 홈 +0.2)는 틈이 아주 작다. 캡이 먼저 닿으면 붐을 못 누르므로 틈을 더 크게 하는 안을 시험 조각으로 비교(통합 담당 판단, 추정). 출처는 소비자용 모델 설명이라 근거 약함 | https://www.printables.com/model/1434328-shaft-collar-clamping-collar-kit (403, 검색 요약으로만 확인), https://makerworld.com/ko/models/2608769-universal-parametric-split-ring-generator |
| G15 | 체결/인서트 | 인서트 축 방향에 대한 엇갈린 주장 | 포럼 답변: 인서트 축이 Z(세로)면 압입 팽창과 비틀림이 층을 벌린다 → 축을 층과 나란하게(눕혀서) 출력 권장. CNC Kitchen 시험은 세로 인서트로 좋은 결과 | 근거가 서로 다름 → 정하지 말고 우리 노드 블록 방향 그대로 뽑힘·토크 시험 조각으로 확인. 포럼 의견이라 "추정" 등급 | https://xometry.pro/en/topic/improving-heat-set-insert-retention-in-fdm-printed-abs-brackets/ |
| G16 | 붐 클램프 | PLA는 계속 조이는 클램프에 비권장 | 일반 클램프 모델 설명: PLA는 계속 걸린 힘에 크리프해 잡는 힘이 줄거나 깨짐, PETG/ASA/나일론 권장 | 우리 요구사항은 PLA 고정이므로 재료는 못 바꿈 → 크리프를 전제로: 마찰만 믿지 말고 기하 형상으로 회전·미끄럼을 막음(기존 목록의 비원형 소켓·핀 등), G11 토크 마킹, 정기 다시 조임 | https://www.printables.com/model/15350-quick-clamp-pipe-clamp-16mm-rohrschelle-quick-sche (검색 요약) |
| G17 | 붐 클램프 | PLA와 카본의 열팽창 차이 | 카본 관 열팽창은 거의 0(제조사가 0 ± 2×10⁻⁶/K로 표기하는 경우가 많음). PLA는 자료마다 41~101×10⁻⁶/K로 다름 | 계산(추정): Ø25 홈, α 70×10⁻⁶/K, 온도 차 20 K → 지름 약 0.035 mm 변화. 출력 공차(±0.1~0.2)보다 작으므로 영향 작음. 추운 곳에서 헐거워지는 것은 열팽창보다 크리프가 주원인일 가능성이 큼 | https://cfmetrologie.edpsciences.org/fr/articles/metrology/pdf/2019/01/metrology_cim2019_26003.pdf , https://electronilab.co/wp-content/uploads/2024/06/PLA_Data_Sheet_Sunlu_Electronilab.pdf |
| G18 | 날개 패널 이음 / 꼬리 | 출력 끝 갈빗대에 조이너·받음각 핀·서보 커넥터를 한 번에 정렬 | PROGLIDE V꼬리: 출력 끝 갈빗대가 조이너(Ø4 카본 2개, 엇갈림 배치), 받음각 핀, 자동 연결 서보 플러그를 한꺼번에 맞춤. 붐 속 인서트는 막대로 밀어 미리 뚫은 구멍에 맞춤(그 뒤 접착) | 우리 날개 조각 끝 갈빗대에도 스파 구멍 + 받음각 핀 + 커넥터 자리를 같은 부품에 넣으면 정렬 오차가 한 부품의 출력 정밀도로만 결정됨. 붐 속 플러그는 접착 대신 나사로(우리 규칙) | https://www.barcs.co.uk/forums/topic/10273-proglide-v-tail-rapid-prototype/ |
| G19 | 착륙장치 | 소형 UAV 낙하 시험 자료 | 소형 민간 UAV 낙하 시험·손상 특성 논문(본문 미확인, 수치 없음). 검색 요약: 규정상 착륙 하중 배수 약 1.5 g, 극한 = 제한 하중 × 1.5 | 착륙장치·붐 클램프 설계 하중을 정해 둘 필요(현재 목록에 착륙 하중 없음). 수치는 미확인이라 **추정**, 정하려면 별도 조사 필요 | https://jvs.sjtu.edu.cn/EN/Y2021/V40/I22/175 |

## 설계에 바로 쓸 질문(통합 담당/CAD 담당에게)
1. 구입 모터 마운트와 PLA 노드/클램프 사이 거리와 접촉 면적은? 모터 86 °C(최대 스로틀) 가정에서 PLA 접촉부 온도를 측정하자(호버 시험 후 적외선 온도계).
2. 날개-동체, 붐-노드 분해 지점마다 커넥터 종류·전류·고정 자리(PLA 홈 + M3)가 정해져 있나?
3. 붐 클램프 나사 끝과 붐 속 전선의 거리, 붐 출구 구멍의 보호(부싱) 계획은?
4. 사고 때 먼저 부러질 부품을 정했나(값싼 캡 쪽이 먼저)?
5. 비행 전 점검표에 토크 마킹·붐 비틀기 시험·백화 확인을 넣을까?
6. 착륙 하중 배수(예: 1.5 g 제한 / 2.25 g 극한, 추정)를 정해 착륙장치와 노드 계산에 넣을까?
