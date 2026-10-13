# 검증: 체결구 · 인서트 (fasteners/inserts)

검증일 2026-10-07. 15개 후보의 URL을 직접 열어 주장과 숫자를 대조했다. 겹치는 항목은 합쳤다.
판정은 세 가지다. 통과(맞음), 수정 통과(출처는 맞지만 숫자나 귀속을 고침), 기각.
연구 전용 작업이다. 설계 파일은 고치지 않았다.

## 요약표

| # | 후보 | 판정 | 핵심 사유 |
|---|---|---|---|
| 1 | CNC Kitchen 인서트 뽑힘·토크아웃 (PLA) | 통과(3번·8번과 합침) | 181/157/39/142 kg, 3~4 Nm 볼트 머리 파단, ASA 헛돎 모두 원문에 있음 |
| 2 | 록타이트 금지 (RCExplorer) | 수정 통과 | 원문 페이지는 PHP 오류로 열리지 않음. 같은 글의 검색 요약으로 확인. "Loctite 425" 언급은 확인 안 됨 |
| 3 | CNC Kitchen 인서트 시험 (상세) | 1번에 합침 | 100 % 채움, 0.15 mm 층, 인두 210 °C, Ruthex 구멍 4.0 → CAD 4.1 확인 |
| 4 | 압입 요령 (+10~20 °C, 90 %) | 통과(7번·9번과 합침) | 원문 그대로 있음 |
| 5 | 인서트를 부품 속으로 당기게, 벽 = 인서트 지름 2배 | 수정 통과 | FacFox에 LulzBot 언급 없음, 채움 25 % 권장 없음. 우리 설계 적용 문장을 고침 |
| 6 | CAD Ø4.2 최적, 출력 구멍 0.25 mm 작게 | 통과(14번과 합침) | 3.6~4.6 mm, 약 50개, 약 1400 N, 4.2에서 약 90 % 확인. 재료는 Polymaker PolySonic PLA |
| 7 | 막힌 구멍 +1 mm, 인두 +10~20 °C | 4번에 합침 | 확인. 단 이 값들은 '데이터시트' 글이 아니라 '팁' 글에 있음 |
| 8 | 인서트 시험 (Ø4.0 권장 버전) | 1번에 합침, 권장은 기각 | "출력하면 0.1 mm 작게"는 맞음. 하지만 Ø4.0 구멍을 쓰라는 권장은 더 새로운 시험(Ø4.2 최적)과 맞지 않아 버림 |
| 9 | 인서트 주변 형상 규칙 (DigiKey) | 수정 통과 | 깊이 +1 mm 이상, 벽 1.6 mm 이상 확인. "M3 보스 바깥지름 6.5 mm"는 원문에 없음(예시는 7.9 mm). 인두는 260 °C로 적혀 있음 |
| 10 | 머리 지압으로 정하는 토크 T = K·F·d | 수정 통과 | 공식은 Bossard에 있음. K 0.2는 Bossard 페이지에 없음(관용값, 추정). PLA 압축강도 38~56 MPa는 E3S 논문이 403으로 열리지 않아 확인 못 함 |
| 11 | 예압 손실 (embedding) | 수정 통과 | 접촉면당 1~7 µm는 맞음. "5~10 %"와 "플라스틱 80~100 %"는 원문에 없음. 원문 예시는 M12 약 12 %, M4 약 38 % |
| 12 | 압축 제한 부싱 원리 | 수정 통과 | SPIROL 원 URL은 403. 같은 백서를 실은 FastFix 페이지와 SPIROL 제품 페이지로 확인 |
| 13 | Flightory Stork modifier | 수정 통과 | modifier 위치와 "벽 2~3, 채움 5~10 %"는 맞음. 하지만 모터·붐 마운트는 PC 재질의 별도 부품(80~100 % grid)이고, 기체는 LW-PLA 단일 벽, 시험 이륙중량 3000 g. "실기 검증됨"은 과장 |
| 14 | CAD Ø4.2 최적 (중복) | 6번에 합침 | 인두 225 °C·깊이 +1 mm는 다른 글에 있음. 이 시험 자체는 인두 240 °C |
| 15 | 인서트 · 직접 나사 · 헬리코일 · 너트 비교 (PETG) | 통과 | 118/119/120/86/166 kg, 인서트 3 Nm, 직접 나사 1 Nm, 너트 2 Nm 확인 |

## 항목별 메모

### A. CNC Kitchen 인서트 뽑힘·토크아웃 (1·3·8번)
- 출처: https://www.cnckitchen.com/blog/threaded-inserts-for-3d-prints-cheap-vs-expensive
- 원문에서 확인한 것: Prusament PLA, 100 % 채움, 0.15 mm 층, 인두 210 °C. 구멍은 Ruthex 4.0, eBay 4.1, 사출용 4.5, 직접 나사 2.7.
  "a 4.0 mm hole has to be 4.1 mm in CAD"(출력 오차 0.1 mm). 평균 뽑힘은 Ruthex 181 kg, eBay 157 kg, 사출용 39 kg, 직접 나사 142 kg.
  "all three inserts held 3 to 4 Nm and then the bolt head sheared off". 직접 나사는 약 1 Nm. 무른 ASA에서는 얕은 널링의 eBay 인서트가 돌기 시작함.
- 고친 것: "PLA 클램프의 약점은 인서트보다 몸체 크리프"는 원문에 없는 해석이다. 추정으로 표시한다. Ø4.0 구멍 권장(8번)은 아래 B의 새 시험과 맞지 않아 버린다.

### B. 인서트 구멍 CAD Ø4.2 (6·14번)
- 출처: https://cnckitchen.com/blog/are-our-heat-set-insert-datasheets-wrong
- 원문에서 확인한 것: M3 인서트, 구멍 3.6~4.6 mm, 지름마다 3개씩 약 50개. Polymaker PolySonic PLA, CORE One L 프린터, 인두 240 °C.
  작은 구멍에서 약 1400 N(약 150 kg). "4.2 mm in CAD is the sweet spot ... no burr ... about 90% of the maximum".
  "every hole measured about 0.25 mm smaller than designed".
- 주의: 출력 구멍이 작게 나오는 정도는 프린터와 재료에 따라 다르다(A는 0.1, B는 0.25). 우리 프린터에서는 시험 조각으로 확인해야 한다.
  같은 수축이 붐 홈에도 생긴다는 말은 추정이다.

### C. 압입 요령과 구멍 형상 (4·7·9번)
- 출처: https://cnckitchen.com/blog/tipps-amp-tricks-fr-gewindeeinstze-im-3d-druck-3awey
  - 인두는 출력 온도 +10~20 °C(PLA 약 225 °C). 약 90 %까지 녹여 넣고 드라이버나 핀셋으로 마무리. 몇 초 눌러 둔다(바로 떼면 밀려 나옴).
  - 막힌 구멍은 인서트 길이보다 약 1 mm 깊게. 곧은 구멍(테이퍼 없음). "normally, no chamfer is required". 시험 조각으로 크기를 찾는다.
- 출처: https://www.digikey.com/es/maker/tutorials/2025/intro-to-freecad-part-4-how-to-use-heat-set-inserts
  - 깊이는 인서트보다 최소 1 mm 길게. 구멍 둘레 벽 최소 1.6 mm. 예시 보스는 3.9 + 2×2 = 7.9 mm. 인두는 약 260 °C로 적혀 있다(CNC Kitchen 권장과 다름).
- 기각한 숫자: "M3 보스 바깥지름 6.5 mm 이상"은 두 출처 어디에도 없다.
- 우리 설계와 비교: `iface_wing_node.py`의 인서트 구멍은 Ø4.2, 깊이 6.7에 1×45° 챔퍼가 있다. 원문 권장은 챔퍼 없음이다. 영향은 추정이다.
  깊이 여유는 인서트 길이 [확인 필요]에 달려 있다.

### D. 하중 방향과 벽 두께 (5번)
- 출처: https://facfox.com/docs/?p=167429
- 확인한 것: "the screw pulls the insert into the plastic (mating on the opposite side)"가 더 강하다. 벽 두께는 인서트 지름의 2배 이상이고 외곽선은 4~6개다.
- 없는 것: LulzBot 언급, 채움 25 % 권장.
- 우리 설계에 적용(고친 문장): 하중 방향을 정하는 것은 붐 하중이 아니라 인서트를 어느 면에서 박았는가다. 우리 혀 인서트와 붐 캡 인서트는 맞닿는 아랫면에서 박고, 나사도 아래에서 올라온다(`iface_wing_node.py` 9·256행).
  그래서 나사 장력은 인서트를 구멍 밖으로 당긴다. FacFox 기준으로는 약한 쪽이다. 다만 CNC Kitchen의 뽑힘 시험(A·B)도 같은 방향이고, 그 결과가 1400 N 이상이므로 M3 하중에는 여유가 있다(추정).
  "2배" 규칙이 벽 두께인지 보스 지름인지 원문이 모호하다. 지금 혀의 구멍 벽 4.4 mm는 1.6 mm 하한을 넘는다.

### E. 록타이트 금지 (2번)
- 출처: https://rcexplorer.se/?p=7885 (2026-10-07 열면 PHP 오류. 같은 글 https://rcexplorer.se/blog/2014/12/7885/ 의 검색 요약으로 확인)
- 확인한 것: ABS 같은 열가소성 수지는 Loctite와 반응해 매우 취약해진다. 원조 Loctite가 가장 심하다. 모터 나사를 조이자 상판 전체가 산산조각 났다. 대안으로 나사에 CA를 아주 조금 바르라고 한다. 다른 상표 고정제는 될 때도 있고 안 될 때도 있다.
- 확인 못 한 것: Loctite 425 권장, "3주 뒤 부스러진 플라스틱 다리" 포럼 사례.
- PLA에도 같은 일이 생기는지는 이 출처가 말하지 않는다. 추정이다. 무접착 규칙 때문에 CA도 쓰지 않는다.

### F. 토크와 지압 (10번)
- 공식 T = K·F·d: https://www.bossard.com/ie-en/knowledge-hub/resources/online-calculators-and-converters/torque-and-preload-calculator-with-nut-factor (K 값은 이 페이지에 없음)
- 계산을 다시 해 봤다: M3 소켓 머리 Ø5.5와 관통 Ø3.5로 지압 면적은 약 14.1 mm²다. K = 0.2(추정)로 0.6 Nm이면 F = 1000 N, 지압 약 71 MPa다. 0.3 Nm이면 500 N, 약 35 MPa다. 산수는 맞다.
- PLA 압축강도 38~56 MPa는 확인하지 못했다. E3S 논문(https://www.e3s-conferences.org/10.1051/e3sconf/202455201027)은 403이 떴고, 검색 요약에는 "표준 강도에 가깝다"는 말만 있고 숫자가 없다. 그래서 권장 토크 0.25~0.35 Nm 전체를 추정으로 둔다.

### G. 예압 손실 (11번)
- 출처: https://www.boltscience.com/pages/embedding.htm
- 확인한 것: 접촉면마다 1~7 µm가 눌려 들어간다. 예시는 M12에서 약 12 %(5 kN), M4에서 약 38 %(1.7 kN)다. 작은 볼트일수록 잃는 비율이 크다.
- 없는 것: "5~10 %", "플라스틱·가스켓 80~100 %". 플라스틱 크리프 이야기는 이 페이지에 없다. 그 부분은 H의 SPIROL 근거로 옮긴다.
- 재조임 주기(24시간 뒤, 5~10 비행마다)는 추정이다.

### H. 압축 제한 부싱 (12번)
- 원 URL https://www.spirol.com/resources/white-papers/how-to-ensure-bolted-joint-integrity/ 은 403이었다. 같은 글을 실은 곳으로 확인했다: https://fastfixtechnology.com/technical/how-to-ensure-bolted-joint-integrity-when-using-a-compression-limiter-in-a-plastic-assembly
  - "maintain a threaded fastener's clamp load by eliminating plastic creep"
  - "The bearing surface beneath the bolt's head must extend over the compression limiter to contact the plastic component."
- SPIROL 제품 페이지(https://www.spirol.com/product/compression-limiters/): 부싱이 없으면 플라스틱이 크리프해 체결이 풀리고 결국 실패한다.

### I. Flightory Stork modifier (13번)
- 출처: https://flightory.com/wp-content/uploads/2026/04/STORK-USER-MANUAL-VTOL.pdf (PDF를 내려받아 텍스트로 확인, 18~31쪽)
- 확인한 것: STEP modifier 볼륨이 모터마운트, 서보부, 주 스키드 주변 동체, 리프트 모터 암의 날개 장착부에 있다. "increasing the number of walls to 2-3 and the infill density to 5-10%". 동체는 gyroid 3~6 %다.
- 고친 것: MOTOR MOUNT와 BOOM MOUNT는 PC로 뽑는 별도 부품이고 "80%-100% GRID INFILL"이다. 기체는 LW-PLA·LW-ASA 단일 벽이다. 스키드 시험 이륙중량은 3000 g이다.
  우리 기체는 8.5 kg에 일반 PLA라서 "같은 방식이 실기에서 검증됐다"고 옮기면 과장이다. "제조사가 권장하는 같은 개념"까지만 말할 수 있다.

### J. 인서트 · 직접 나사 · 헬리코일 · 너트 (15번)
- 출처: https://www.cnckitchen.com/blog/helicoils-threaded-insets-and-embedded-nuts-in-3d-prints-strength-amp-strength-assessment
- 확인한 것: PETG, M3. 뽑힘은 직접 나사 118, 인서트 119, 헬리코일 120, 옆 주머니 너트 86, 바닥 주머니 너트 166 kg.
  토크는 인서트 3 Nm(인서트가 돎), 직접 나사·헬리코일 1 Nm, 너트 2 Nm(PETG가 눌려 깨짐).
  "Heat-set inserts stay the king for connections you open over and over."
- 우리 규칙은 M3 + 인서트뿐이므로 너트는 어차피 쓰지 않는다. 결과는 인서트를 계속 쓸 근거로만 쓴다.
