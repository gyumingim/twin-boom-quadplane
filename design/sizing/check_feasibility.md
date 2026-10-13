# 실현성 검토 — `design/sizing/sweep.md` (회의적 리뷰, 2026-10-04)

검토 대상: `design/sizing/sweep.md` / `sweep.json` (2026-10-04T12:50 생성, 계산기 커밋 a5cdb1f 기준).
읽은 것: CLAUDE.md, DECISIONS.md, CHANGE_REQUESTS.md(정정 1~4 + 시위·대각), `design/research/audit/fixes_calculator.md`, `design/research/rev3_prep/m5020_pusher.md`, `design/shape/SHAPE.md`, `vtol_docs/vtol_dataset.json`(읽기만).
리뷰 담당이라 계산기·CAD·sweep 파일은 고치지 않았다. "만약" 계산은 스크래치 폴더에서 계산기를 메모리로 불러 상수만 바꿔 돌렸다(프로젝트 파일은 쓰지 않음).
**이 문서의 모든 수치는 추정이다.** 따로 적지 않으면 sweep 과 같은 계산기 가정(L/D 8, 순항 1.7·Vs, 150 Wh/kg, 푸셔 추력표 ±15 %)을 쓴다. 검사 한계값은 바꾸지 않았다.

---

## 0. 한 줄 결론

sweep 의 "실현 가능한 점 0/120"은 **계산으로는 맞다**. 하지만 원인은 셋으로 나뉜다.
- **(가) 요구값이 같은 급의 기체와 맞지 않음**: 실속 ≤ 12 m/s. 같은 급 상용 VTOL 은 실속이 14~18 m/s 이다.
- **(나) 출력물 무게가 rev3 목표보다 무거움**: 1.92 kg 이다. 목표 1.4~1.6 kg 으로 맞추면 리프트 T/W 는 경계선(21 V 에서 1.99)까지 온다.
- **(다) 출처 없는 가정**: 푸셔 천이 가속 2 m/s² 가 출처 없는 설계 가정이다.

구조(스파·붐)와 출력 크기 규칙은 문제가 아니다. 다만 2장에 적은 주의점이 있다. 승압기 방식은 "가능은 하지만 비행용 부품이 아니다".
**권고: b ≈ 2000 mm, 시위 235~240, 출력물 ≤ 1.5 kg, 푸셔 전원은 별도 12S 팩을 기본으로 한다. 실속·천이 기준은 사용자 결정이 필요하다(6장).**

---

## 1. 출력성 (조각 수 · 240/250 규칙 · 운반)

| 항목 | sweep 값 (b 2000 / c 235, 12S 팩) | 검토 |
|---|---|---|
| 조각 수 | 56개(주익 15, 동체 3~4, 수평꼬리 6, 수직꼬리 4, 내부 9, 노드 2, 핀 조인트 2, 방화벽 1, 기타 14) | 현실적이다. 무게는 1.92 kg 이다. 출력 속도를 15~25 g/h 로 잡으면 **약 80~130 시간**(추정)이다. 목표 1.45 kg 이면 약 60~100 시간이다 |
| 날개 조각 | 중앙 3 + 외측 3×2 + 보조익. 길이 222~223 mm(≤ 235) | 세워서 대각으로 놓는다. (235 + 33)/√2 ≈ 190 mm 라 250 베드에 여유가 있다. 시위 250 이어도 (250 + 35)/√2 ≈ 202 mm 로 문제없다 |
| 다른 부품 240×240×240·대각 금지 | 동체 단면 145 × 140, 조각 ≤ 204~240, 수평꼬리 222, 핀 높이 200, 노드블록 128 | 통과한다. 다만 sweep 후보 1 의 `maxPiece` 가 **240 = 한계와 같아 여유가 0** 이다(어느 조각인지 sweep 에 안 나옴). CAD 에서 플랜지·브림을 더하면 넘을 수 있다. 통합 담당이 어느 조각인지 확인해야 한다 |
| b 1600~1700 "출력 240" 탈락 | — | 작은 b 에서는 동체가 짧아져 조각이 길어지는 계산 결과다. b ≥ 1800 이면 문제없다 |
| 운반 크기 | 붐 1504 mm, 붐 간격 2·yb ≈ 665 mm, 외측 날개 2 × 약 670 mm | 외측 날개(소켓 스파)와 프롭을 떼면 중앙 묶음이 **약 1.55 × 0.7 × 0.35 m**(수직핀 200 + 동체 + 기어)이다. SUV·해치백 뒷좌석을 접으면 들어간다(추정). b 2400 이면 붐이 약 1.7 m 다 |
| PLA 열 | — | PLA 는 유리전이가 60~65 °C 이고, 여름 차 안에서 휘거나 처질 수 있다 ([3dsolved](https://3dsolved.com/is-pla-heat-resistant-abs-asa-petg-and-more/), [3dsolved Tg 표](https://3dsolved.com/3d-filament-glass-transition-temperatures/)). 날개·노드블록을 차 안에 오래 두지 말 것. 승압기 발열과도 관련된다(4장) |

**출력성 판정: 통과.** 고칠 것은 하나다. sweep 에 "가장 긴 조각 이름과 여유(mm)"를 함께 내보내야 한다(통합 담당 요청).

---

## 2. 구조 (스파·붐 굵기, 카본 튜브 구하기)

| 부재 | 계산 결과 (b 2000) | 길이 | 구하기 (출처) | 검토 |
|---|---|---|---|---|
| 중앙 스파 | Ø25×23 · 272 MPa / 허용 350 (극한 6 g) | 669 mm | 1 m 품: [Carbon Kevlar Supply 25×23×1000](https://carbonkevlarsupply.com/products/1-carbon-fiber-tube-25mm-x-23mm-x-1000mm-3k-roll-wrapped-100-carbon-fiber-tube-glossy-surface-1-tube), [Enhanced Composites 25×23 1000/1850](https://enhancedcomposites.com.au/shop/carbon-fibre-roll-wrap-tube-25mm-x-23mm-x-1000mm/) | 구할 수 있다. 다만 벽 1 mm(D/t 25)는 PLA 소켓 끝에서 눌림·국부좌굴에 약하다. **Ø25×22(벽 1.5 mm)로 바꾸면 약 +37 g**(추정)이고 소켓 지압이 줄어든다. 권장한다 |
| 외측 스파 | Ø16×14 · 317 MPa (여유 ×1.10) | 559 mm ×2 | [Easy Composites 16(14) 1 m/2 m](https://www.easycomposites.co.uk/16mm-woven-finish-carbon-fibre-tube) | 구할 수 있다. 여유 ×1.10 이 얇다. 아래 "튜브 등급" 주의를 볼 것 |
| 붐 | Ø25×22 · 51 MPa, 진동 여유 ×1.82 (fn 28 Hz, 1P 70 Hz) | 1504 mm ×2 | [Easy Composites 25(22) 1 m/2 m](https://www.easycomposites.eu/25mm-roll-wrapped-carbon-fibre-tube-metric), [Enhanced Composites 25×22 1000/1500/2000/2500](https://enhancedcomposites.com.au/product/carbon-fibre-roll-wrap-tube-25mm-x-22mm/) | 구할 수 있다(2 m 품을 자르거나 1.5 m 품). 응력·진동 모두 여유가 있다 |
| b 1800 후보 | 중앙 Ø20×18 · 336 MPa (여유 ×1.04), 붐 Ø22×20 | — | [Carbon Kevlar Supply 20×18×1000](https://carbonkevlarsupply.com/products/2-carbon-fiber-tube-20mm-x-18mm-x-1000mm-3k-roll-wrapped-100-carbon-fiber-tube-glossy-surface) | 여유 ×1.04 는 사실상 0 이다. 한 단계 굵은 튜브로 가야 한다 |

**튜브 등급 주의 (중요):** 계산기 허용 350 MPa(극한)는 **UD(일방향) 층이 들어간 롤랩 튜브**를 전제로 한 값이다(계산기 `CF.sigTube`). 아마존·월마트의 싼 "3K roll wrapped" 튜브는 겉과 속이 모두 직조층인 경우가 많다. 그러면 축방향 강성·강도가 UD 혼합 튜브보다 낮을 수 있다(추정). 사양표에 UD 층이 있는 제품(예: Easy Composites "alternating layers of unidirectional prepreg")을 사거나, 산 튜브로 3점 굽힘 시편 1개를 시험할 것.
**구조 판정: 통과.** 고칠 것은 둘이다. 중앙 스파를 Ø25×22 로 하고, 튜브 사양을 "UD + 직조 롤랩"으로 고정한다.

---

## 3. 비행 특성 — 날개 하중을 Mugin 급과 비교

`vtol_docs/vtol_dataset.json` 의 상용 VTOL(날개폭 ≤ 3.2 m, 날개 넓이·무게가 있는 것). 각 기체 `sources` 필드에 제조사 URL 이 있다. Mugin 공식 페이지: [GV293](https://www.muginuav.com/product/mugin-2-pro-2930mm-h-tail-full-carbon-fiber-vtol-uav-platform/).

| 기체 | 날개폭 m | MTOW kg | 날개 하중 g/dm² (MTOW) | 실속 m/s | 리프트 / 푸셔 프롭 ″ |
|---|---|---|---|---|---|
| Mugin GV293 | 2.93 | 23 | 237 | 18 | 24 / 23 |
| Foxtech Baby Shark 260 | 2.5 | 13 | 224 | 16 | 16 / 15 |
| YANGDA FW-250 | 2.5 | 12 | 207 | 16 | 16 / 15 |
| YANGDA FW-320 | 3.2 | 23 | 237 | 16 | 22 / 19 |
| Foxtech Great Shark 330 | 3.2 | 23 | 242 | 18 | 22 / 19 |
| InnoVTOL-3s | 3.05 | 28 | 277 | 15 | 22 / 18 |
| Foxtech Loong 170 | 1.7 | 4.5 | 90 | 14 | 13.5 / 13.7 |
| **우리 (b 2000, 지금)** | 2.0 | 8.05 | **171** | **14.8** | 18 / 12 |
| **우리 (출력물 1.45 kg + L/D 10, 추정)** | 2.0 | 7.0 | **149** | **13.8** | 18 / 12 |

- 우리 날개 하중 150~177 g/dm² 와 실속 14~15 m/s 는 **같은 급의 가운데~가벼운 쪽**이다. 비행 특성은 "Mugin 급보다 무겁다"가 아니라 오히려 가볍다.
- 같은 급에서 실속 ≤ 12 m/s 인 기체는 표에 없다. 가장 가벼운 Loong 170(90 g/dm²)도 14 m/s 다. VTOL 은 수직 착륙이라 실속 속도가 착륙을 정하지 않는다. 실속이 영향을 주는 것은 천이 속도(약 1.3·Vs)와 푸셔 천이 추력 요구다.
- 따라서 **"실속 ≈ 10~12 m/s"는 이 급의 요구로는 비현실적이다.** sweep 의 모든 민감도·묶음에서도 최저 12.68 m/s 다. 시위 ≤ 250 을 지키는 한 플랩 없이는 닿지 않는다. → 사용자 결정 항목(6장).
- 푸셔 프롭 12″ 는 같은 급(13~19″)보다 작다. 기하(3D 후류 상한 12.2″)가 묶고 있으니 천이 추력이 약점으로 남는다.

---

## 4. 승압기 방식은 현실적인가 (6S → 12S, 약 1 kW)

필요한 크기: M5020 + 12×12E 를 12S 로 돌리면 정지 최대 출력이 약 503 W 다(m5020_pusher.md 4장, 추정). 승압기 **입력**은 503/0.94 ≈ 535 W 이고, 6S 배터리 끝(21 V)에서 **약 25.5 A** 다. 14×12E 라면 745 W → 약 38 A 다.
시판 모듈은 "출력 W"가 아니라 **입력 전류 한도**로 막힌다.

| 모듈 (판매자 표기) | 입력 한도 | 21 V 입력에서 쓸 수 있는 전력 | 무게 | 가격 | 판정 | 출처 |
|---|---|---|---|---|---|---|
| 1200 W 20 A (8~60 V → 12~83 V), 방열판 | 20 A | **약 420 W** | 242 g | 2,700 PKR (약 $10) | **부족** (535 W 필요) | [electrobes](https://electrobes.com/product/1200w-20a-dc-converter-boost-step-up-power-supply-module-in-8-60v-out-12-83v-with-heat-sink-12v-to-24v-48v/) |
| 1500 W 30 A (10~60 V → 12~90 V), 팬 | 30 A(10~30 V 입력) | **약 630 W** | 460 g | ₹1,499 (약 $18) | 경계선 (정격의 85 %로 천이 내내 운전) | [kitsguru](https://kitsguru.com/products/1500w-dc-dc-12-48v-to-24-72v-boost-step-up-converter-for-car-laptop-solar-battery) |
| 1800 W 40 A (10~60 V → 12~90/97 V), 팬 | 40 A | **약 840 W** | 414~434 g | $10.75~28 | **유일하게 맞음** (sweep 이 고른 것) | [Robocraze](https://robocraze.com/products/1800w-40a-dc-to-dc-adjustable-power-supply-step-up-module), [AliExpress](https://www.aliexpress.com/item/1005007596879158.html), [eBay](https://www.ebay.com/itm/177289460124), [Amazon Pasotim](https://www.amazon.com/Pasotim-Converter-Supply-Adjustable-Charger/dp/B0BJ264JL3) |
| 1500 W 24 → 48 V 밀봉 (IP68) | 18~45 V 입력, 출력 30 A | 충분 | **1.7 kg** | $120 | 무거워서 불가 | [Daygreen](https://daygreen.com/products/24v-to-48v-30a-1500w-dc-dc-step-up-converter-voltage-regulator) |
| Vicor NBM 계열 (1 kW 피크, 23×17×7 mm) | — | — | 수 g | 고가 | 고정비 변환기(예: 48↔12 V)라 2:1 승압 제품을 찾지 못했다. 직접 기판 설계가 필요해 이 프로젝트 범위 밖 | [Mouser NBM2317](https://www.mouser.com/en/new/vicor/vicor-nbm2317-bus-converter), [Vicor NBM](https://www.vicorpower.com/dc-dc/non-isolated-fixed-ratio/nbm) |

검토 결과:
1. **무게·가격만 보면 가능하다.** 40 A 급 약 0.43 kg, $11~28 이다. sweep 의 승압기 무게 434 g 은 맞다. 다만 sweep 머리말의 "electrobes 1200 W 242 g"은 **21 V 에서 출력이 모자라는 모듈**이다. 후보로 읽히지 않게 "부족"이라고 표시해야 한다.
2. **비행용 부품이 아니다.** 태양광·LED·충전용 벤치 모듈이다. 다음 위험은 모두 원리상 예상이고 측정한 것이 아니다(추정).
   - **회생 전류**: ESC 가 감속·능동 브레이크를 걸면 전류가 거꾸로 흐른다. 비동기 승압기의 출력 다이오드는 이 전류를 받지 못해 12S 쪽 전압이 튈 수 있다. ESC 브레이크·능동 프리휠을 끄고 TVS 소자나 큰 캐패시터를 더하는 것을 검토해야 한다.
   - **발열**: 효율 94~97 % 라도 순항 250~450 W 에서 약 8~27 W, 천이에서 약 16~32 W 가 열이 된다. 팬은 60 °C 에서 켜진다. 이 온도는 **PLA 유리전이(60~65 °C)와 같다**(1장 출처). 닫힌 PLA 동체 안에 두면 마운트가 처질 수 있으므로 공기 덕트가 필요하다.
   - **진동·EMI**: 큰 전해 캐패시터와 인덕터가 스루홀로 달려 있다. 1.8 kW 스위칭 소자가 나침반·GPS 가까이 오게 된다.
   - **CC/CV 가변저항**: 진동으로 돌아가면 푸셔 출력이 조용히 제한될 수 있다.
3. **고장 모드는 오히려 덜 위험하다.** 승압기가 죽어도 6S 하나에 에너지가 다 남아 있어 QLAND/QRTL 로 내려올 수 있다. 호버만 할 때 sweep 승압기 후보는 11.1 분, 경량화 후에는 9.3 분이다.
4. **무게 차이는 경량화 후 거의 없다.** 기본 가정에서는 12S 팩이 0.25 kg 가볍다(8.05 vs 8.30 kg). 출력물 1.45 kg + L/D 10 이면 7.00 vs 7.05 kg 으로 차이가 0.05 kg 이다(5장 표, 추정).

**판정: "가능은 하지만 검증되지 않음".** 정하기 전에 벤치 시험 1회를 해야 한다. 내용: 6S 입력, 25~30 A, 20 분 연속, 덮개 안 온도 측정, ESC 브레이크 켜고 끄고 비교, 출력 전압 스파이크 확인. 모듈 값이 $11~28 이라 시험 비용은 작다.

**12S 팩 쪽 보완점:**
- 후보 1 의 12S 팩은 4400 mAh, 6S 팩은 4500 mAh 로 용량이 거의 같다. 그러니 **같은 6S 4500 mAh 팩 3개**(리프트 1 + 푸셔용 2개 직렬)로 운용할 수 있다. 충전기·예비팩을 하나로 통일할 수 있다(무게는 3 × 666 ≈ 2.0 kg 로 sweep 1946 g 과 비슷, 추정).
- 6S 팩이 방전율 **29.9 C** 로 계산기 한계 30 C 에 붙어 있다. 실제 "30 C" 팩은 이 전류에서 3.5 V/셀보다 더 처진다. 그래서 **21 V 기준 T/W 판정이 이 방식에서는 낙관적**이다. 6S 를 5000~6000 mAh 로 키우거나 높은 C 등급 팩이 필요하다.
- 호버만 할 수 있는 시간이 4.5~5.6 분이다. 12S 가 먼저 비면 남은 6S 로 VTOL 착륙만 가능하다. BATT2 저전압 페일세이프를 고정익 RTL 로 일찍 걸어야 한다([ArduPilot 페일세이프](https://ardupilot.org/plane/docs/apms-failsafe-function.html)).

---

## 5. sweep 결과 바로잡기 — "만약" 계산 (추정)

계산기를 메모리로 불러 상수 하나만 바꿨다. 출력물 보정계수 `KCAL` 1.11 → 0.85 로 하면 출력물이 약 −23 % 가 되어 1.45 kg 이 된다. 이는 CHANGE_REQUESTS rev3 5번 목표 1.4~1.6 kg 이다. L/D 는 sweep 과 같은 방식(computeParts 옵션)으로 바꿨다. 검사 한계는 그대로다.

| 경우 (b 2000, c 235) | 닫힘 kg | T/W 22.2 / 21 V | 호버 스로틀 | Vs | 날개 하중 | 출력물 g | 천이 추력 / 요구(2 m/s²) | 6S 팩 |
|---|---|---|---|---|---|---|---|---|
| sweep 기준점 (12S 팩) | 8.05 | 1.97 / 1.79 | 0.51 | 14.81 | 171 | 1920 | 16.7 / 26.0 → ×0.64 | 4500 · 29.9 C |
| 출력물 1.45 kg | 7.25 | 2.19 / **1.99** | 0.46 | 14.06 | 154 | 1454 | 17.0 / 23.4 → ×0.73 | 4500 · 29.9 C |
| 출력물 1.45 kg + L/D 10 | 7.00 | 2.27 / **2.06** | 0.44 | 13.81 | 149 | 1478 | 17.1 / 20.9 → ×0.82 | 4500 · 29.9 C |
| 위와 같음, 승압기 | 7.05 | 2.25 / **2.04** | 0.44 | 13.86 | 150 | 1523 | 17.0 / 21.0 → ×0.81 | 7600 · 18.7 C |
| 위와 같음, b 2200 | 7.55 | 2.10 / 1.91 | 0.48 | 13.68 | 146 | 1713 | 17.1 / 22.5 → ×0.76 | 4500 · 29.9 C |

읽는 법:
- **리프트 T/W 미달의 대부분은 출력물 무게 문제다.** 출력물 466 g 이 닫힘 무게로는 약 0.8 kg 이 된다(배터리·여유 10 % 가 따라 늘어나는 눈덩이 효과 ×1.7). sweep 은 이 민감도 행이 없어서 "T/W 는 부품 조합으로 안 된다"처럼 읽힌다. **sweep 에 "출력물 목표 1.4~1.6 kg" 행을 더해야 한다.**
- L/D 8 은 정지한 18″ 프롭 4개·붐·기어를 생각하면 보수적인 값이다. L/D 10 도 그럴듯하지만 근거가 없다(추정). AVL 해석으로 확인할 때까지는 8 을 판정 기준으로 둔다.
- 호버 스로틀 0.44~0.51 은 ArduPilot 권장(약 50 % 에서 호버, 70 % 이상 위험) 안이다([ArduPilot QuadPlane 튜닝](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html)).
- **푸셔 천이**: 경량화해도 ×0.82 다. 요구식 m·2 m/s² + m·g/(L/D) 의 2 m/s² 는 m5020_pusher.md 170행에서도 "출처 없는 설계 가정"이라고 했다. 1 m/s² 로 보면 7.0 kg 에서 요구가 약 7.0 + 6.9 = 13.9 N 이고 추력은 17.1 N 이라 **×1.23** 이 된다(추정). 1 m/s² 면 19 m/s 까지 약 19 s 걸리고, 그동안 리프트가 호버 전력을 쓴다(약 6 Wh, 추정). 기준을 바꾸는 것은 사용자 결정이다.
- **b 1800~1900 결과는 형상 규칙 통합 뒤 다시 봐야 한다.** `design/shape/SHAPE.md` R-L1(ρ ≤ 0.36)은 b 1800 에서 리프트 **17″** 를 고른다. 지금 계산기는 16″ 를 고른다. 형상 규칙이 computeDesign 에 들어가면 b 1800 의 T/W 가 sweep 보다 좋아질 수 있다. 그 전의 b < 2000 결과는 STALE 로 본다.
- 시위 235 → 250 은 Vs 를 0.3 m/s 낮추지만, 닫힘이 +0.15 kg, 출력물이 +112 g 이다. 실속 기준을 못 맞추는 한 이득이 작으므로 **235~240 을 권장**한다.

---

## 6. 바로잡을 점 (sweep.md · 계산기에 대해, 통합 담당/사용자에게)

| # | 내용 | 대상 | 누가 |
|---|---|---|---|
| 1 | 실속 ≤ 12 m/s 는 같은 급(14~18 m/s, 3장 표)에서 볼 수 없는 값이다. **"Vs ≤ 15 m/s" 같은 값으로 다시 정할지** 사용자가 결정해야 한다. 바꾸게 되면 다음 리비전 경계에서 CHANGE_REQUESTS → REQUIREMENTS 로 반영한다. 검사 한계를 몰래 바꾸지 않는다 | REQUIREMENTS(다음 리비전) | 사용자 |
| 2 | 푸셔 천이 요구 2 m/s² 는 출처 없는 가정이다. 1 m/s² 를 "주의", 2 m/s² 를 "목표"로 둘지 사용자가 결정한다 | 계산기 검사표 | 사용자 → 통합 담당 |
| 3 | sweep 에 "출력물 1.4~1.6 kg(rev3 목표)" 민감도 행을 추가한다. 리프트 T/W 미달은 이것만으로 거의 풀린다 | sweep.js | 사이징 담당 |
| 4 | 승압기 출처 중 1200 W/20 A(242 g)는 21 V 에서 420 W 로 부족하다는 표시를 단다. 40 A 급만 후보로 둔다 | sweep.md 머리말, fixes_calculator.md | 사이징·통합 담당 |
| 5 | 12S 팩 방식에서 6S 팩이 29.9 C 로 한계에 붙어 있다. 실제 처짐을 넣으면 21 V 기준 T/W 가 낙관적이다. 6S 최소 용량을 방전율 25 C 에서 정하는 방안을 제안한다(한계 완화가 아니라 강화) | 계산기 배터리 | 통합 담당 |
| 6 | 중앙 스파를 Ø25×23 대신 Ø25×22 로 한다(소켓 지압·국부좌굴). 튜브 사양을 "UD + 직조 롤랩"으로 고정한다 | 계산기 튜브 선택 / CAD rev3 | 통합 담당 |
| 7 | `maxPiece` 240 = 한계와 같다. 어느 조각인지 출력하고, CAD 플랜지를 더한 뒤 다시 확인한다 | designSummary | 통합 담당 |
| 8 | SHAPE.md 리프트 프롭 규칙(b 1800 → 17″)과 계산기(16″)가 다르다. 형상 규칙을 통합한 뒤 sweep 을 다시 돌린다. 그 전의 b < 2000 결과는 근거로 쓰지 않는다 | computeDesign, sweep | 통합 담당 |

---

## 7. 권고

1. **크기**: **b ≈ 2000 mm, 시위 235~240 mm.** 리프트 18″(ρ ≤ 0.36)와 푸셔 12″(3D 상한 12.2″)가 함께 들어가는 가장 작은 날개폭이다. b 1900 은 푸셔가 10″ 로 잘려서 피해야 한다. b ≥ 2200 은 무게만 늘고 T/W 가 떨어진다. 운반 묶음은 약 1.55 × 0.7 m 다.
2. **무게**: rev3 출력물 목표 **≤ 1.5 kg** 을 필수 조건으로 둔다. 그러면 닫힘이 약 7.0~7.3 kg 이고, 21 V 에서 T/W 는 약 2.0 이다(추정, 여유 거의 0). 저울로 잰 시편 무게가 나오면 `KCAL` 을 다시 맞춘다.
3. **푸셔 전원**: 첫 기체는 **별도 12S 팩을 기본으로 한다.** 6S 4500 같은 팩 3개를 쓰고, 6S 쪽은 C 여유를 위해 5000 mAh 이상을 검토한다. 이유는 시판 승압기가 비행용이 아니고, 회생 전류·발열(60 °C = PLA 유리전이)이 검증되지 않았기 때문이다. 경량화 후에는 무게 차이가 약 50 g 이라 무게는 결정 기준이 아니다. 승압기는 4장의 벤치 시험을 통과하면 다시 고려한다. 통과하면 배터리 하나·호버 예비 9 분이라는 장점이 크다.
4. **사용자 결정이 필요한 것** (CHANGE_REQUESTS 대기열에 올릴 항목, 이 리뷰는 고치지 않음):
   - 실속 기준을 12 → 약 15 m/s 로 바꿀지
   - 푸셔 천이 가속 기준을 2 → 1 m/s² 로 바꿀지
   - 둘 다 그대로 두면 이 부품 조합(MN501-S ×4, M5020 12″)과 시위 ≤ 250 으로는 **실현 가능한 점이 없다**. sweep 결론이 맞다.
5. 순서: 형상 규칙 통합(#8) → sweep 재실행(출력물 목표 행 포함, #3) → 사용자 결정(실속·천이) → 승압기 벤치 시험(선택) → CAD rev3.

---

## 출처
- 승압기: [electrobes 1200 W 20 A](https://electrobes.com/product/1200w-20a-dc-converter-boost-step-up-power-supply-module-in-8-60v-out-12-83v-with-heat-sink-12v-to-24v-48v/) · [kitsguru 1500 W 30 A 460 g](https://kitsguru.com/products/1500w-dc-dc-12-48v-to-24-72v-boost-step-up-converter-for-car-laptop-solar-battery) · [Robocraze 1800 W 40 A](https://robocraze.com/products/1800w-40a-dc-to-dc-adjustable-power-supply-step-up-module) · [AliExpress 1800 W 40 A](https://www.aliexpress.com/item/1005007596879158.html) · [eBay 1800 W 40 A](https://www.ebay.com/itm/177289460124) · [Amazon Pasotim 1800 W](https://www.amazon.com/Pasotim-Converter-Supply-Adjustable-Charger/dp/B0BJ264JL3) · [Daygreen 1500 W IP68](https://daygreen.com/products/24v-to-48v-30a-1500w-dc-dc-step-up-converter-voltage-regulator) · [Mouser Vicor NBM2317](https://www.mouser.com/en/new/vicor/vicor-nbm2317-bus-converter) · [Vicor NBM](https://www.vicorpower.com/dc-dc/non-isolated-fixed-ratio/nbm)
- 카본 튜브: [Easy Composites 25(22)](https://www.easycomposites.eu/25mm-roll-wrapped-carbon-fibre-tube-metric) · [Enhanced Composites 25×22](https://enhancedcomposites.com.au/product/carbon-fibre-roll-wrap-tube-25mm-x-22mm/) · [Enhanced Composites 25×23](https://enhancedcomposites.com.au/shop/carbon-fibre-roll-wrap-tube-25mm-x-23mm-x-1000mm/) · [Carbon Kevlar Supply 25×23](https://carbonkevlarsupply.com/products/1-carbon-fiber-tube-25mm-x-23mm-x-1000mm-3k-roll-wrapped-100-carbon-fiber-tube-glossy-surface-1-tube) · [Carbon Kevlar Supply 20×18](https://carbonkevlarsupply.com/products/2-carbon-fiber-tube-20mm-x-18mm-x-1000mm-3k-roll-wrapped-100-carbon-fiber-tube-glossy-surface) · [Easy Composites 16(14)](https://www.easycomposites.co.uk/16mm-woven-finish-carbon-fibre-tube)
- PLA 열: [3dsolved PLA 내열](https://3dsolved.com/is-pla-heat-resistant-abs-asa-petg-and-more/) · [3dsolved Tg 표](https://3dsolved.com/3d-filament-glass-transition-temperatures/)
- ArduPilot: [QuadPlane 튜닝(호버 스로틀)](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html) · [페일세이프](https://ardupilot.org/plane/docs/apms-failsafe-function.html)
- 비교 기체: `vtol_docs/vtol_dataset.json`(각 기체 `sources`), [Mugin GV293](https://www.muginuav.com/product/mugin-2-pro-2930mm-h-tail-full-carbon-fiber-vtol-uav-platform/)
- 내부: `design/sizing/sweep.md`/`.json`, `design/research/rev3_prep/m5020_pusher.md` 4장·170행, `design/research/audit/fixes_calculator.md` 3차 수정, `design/shape/SHAPE.md` R-L1
- "만약" 계산 스크립트(프로젝트 밖): 스크래치 `whatif.js`, 계산기 `KCAL` 을 메모리에서만 교체
