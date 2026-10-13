# 실현성 검토 — `design/sizing/range_sweep.md` (회의적 리뷰, 2026-10-05)

검토 대상: `design/sizing/range_sweep.md` (6S 하나, 리프트 MN501-S 360KV ×4, 푸셔 AT3520 KV550 + APC 12×10E, 목표 = 비행거리).
읽은 것: CLAUDE.md, DECISIONS.md, CHANGE_REQUESTS.md(2026-10-05 결정까지), `design/shape/SHAPE.md`, `design/sizing/SIZING.md`, `check_feasibility.md`(지난 리뷰), `research/rev3_prep/m5020_pusher.md`(D안), `mn501s_max_weight.md`, `mass_closure.md`, `vtol_docs/vtol_dataset.json`(읽기만).
리뷰 담당이므로 계산기·CAD·sweep 파일은 고치지 않았다. **이 문서의 숫자는 모두 추정이다.** 따로 적은 시판품 무게만 판매처 표기다.

---

## 0. 결론

1. **"비행거리를 목표로" 하는 방향은 맞다.** 실속·천이는 거리 최적점을 막지 않는다. 이 점은 sweep 결론과 같다. 거리를 막는 것은 리프트 T/W(특히 21 V)다.
2. **헤드라인 39 km는 설계값으로 쓰면 안 된다.** 이 값은 "출력물 약 1.5 kg"이라는 **아직 증명되지 않은 경량 목표**가 이루어질 때만 나온다. `mass_closure.md`는 지금 CAD를 전부 일반 PLA로 바꾸면 출력물이 **약 2.5~2.7 kg**이라고 본다. 그 추세(KCAL 1.72)에서는 sweep 자체가 **어떤 기준으로도 통과점 0개**다.
   - 정직한 범위: 출력물 2.1 kg이면 **약 21 km (S 현행)**, 1.5 kg이면 **약 39 km**, 2.5 kg 이상이면 **비행 불가(T/W 미달)**.
3. **경험칙(추정)**: b 2050에서 AUW 상한은 약 7.2 kg이다(21 V T/W 2.0). 그래서 **출력물 1 kg을 줄이면 배터리를 약 1 kg 더 실을 수 있다. 그러면 비행거리가 약 +20 km 늘어난다.** 이 기체에서 비행거리를 정하는 변수는 날개폭·시위·기준 완화가 아니라 **출력물 무게**다.
4. **비행 효율 숫자(L/D 8.9, 순항 289 W @ 7.1 kg)는 같은 급 상용기와 ±20 % 안에서 맞는다**(2장). 계산 모델이 지나치게 낙관적이지는 않다.
5. **고칠 것 4가지**: ① 배터리 무게를 150 Wh/kg 하나로 두지 말고 실제 팩 표에서 가져온다. ② 방전율 정격을 25 C 대신 실제 대용량 팩 값(15 C)으로 둔다. ③ 격자를 16000 mAh까지 넓힌다. ④ 18″ 프롭이 b 2050에 들어간다는 여유가 8 mm뿐이다(5장).
6. **권고**(7장): **b 2050~2100, 시위 235~240, 리프트 18″, 푸셔 AT3520 + 12×10E, 6S LiPo 12000 mAh 15 C (예: Tattu 12000, 1670 g).** 기준은 **S 현행(T/W 2.0 @ 21 V)을 유지**한다. 그리고 **"출력물 ≤ 1.8 kg"을 CAD 시작 전 무게 관문**으로 둔다. R1 완화는 출력물 무게를 잰 뒤에, 모자랄 때만 쓴다.

---

## 1. sweep 숫자 손검산 (light · S ① 점)

| 항목 | sweep | 손계산 | 판정 |
|---|---|---|---|
| 날개 넓이 S | — | 2.05 × 0.235 = 0.482 m² | — |
| 날개 하중 | — | 7.1 kg / 48.2 dm² = **147 g/dm²** | 같은 급 가운데(2장) |
| 실속 13.74 m/s → 필요 CLmax | — | 2·69.7 N /(1.225·13.74²·0.482) = **1.25** | SD7062 3D 날개로 가능하지만 낙관 쪽이다. CLmax 1.10이면 Vs 14.6 m/s(통과). calc·R1 점(7.85 kg)은 CLmax 1.10이면 **Vs 15.4 m/s로 실속 기준 탈락**(추정) |
| 순항 항력 | L/D 8.9 | 69.7 / 8.9 = 7.8 N | — |
| 순항 전력 | 289 W | 7.8 N × 19.2 m/s = 150 W, 전체 효율 0.52 → 289 W | 일치 |
| 순항 에너지 | 33.9 분 | 266 × 0.8 = 213 Wh − 호버 2.5 분 × 1083 W = 45 Wh − 천이 약 5 Wh → 163 Wh / 289 W = 34 분 | 일치 |
| 비행거리 | 39 km | 34 분 × 60 × 19.2 m/s = 39 km | 일치 |
| 리프트 최대 추력 | T/W 2.24 @22.2 V | MN501-S 18″ 22.2 V 모터당 4.01 kg × 4 = 16.0 kgf / 7.1 = 2.26 (`mn501s_max_weight.md` 0-1, 공식 표 보간) | 일치 |
| 순항 속도 | 19.2 m/s = 1.4·Vs | 최대 V/P 속도가 탐색 하한(1.4·Vs)에 걸려 있다 | 안전 쪽. 다만 "best-range speed"가 아니라 **"속도 하한"**이다. 1.3·Vs까지 내리면 거리가 조금 늘 수 있다(추정) |

계산은 내부적으로 맞다. 문제는 계산식이 아니라 **입력 가정**(출력물 무게, 배터리 무게, 정격 C)이다.

---

## 2. 같은 급 쿼드플레인과 비교 (웹, 제조사 표기)

제조사 비행거리·시간은 보통 **예비량 없이, 가볍게 실은 상태의 최댓값**이다. 그래서 우리 값보다 좋게 나오는 것이 정상이다.
비교 지표로 **Wh/(km·kg)**(비행 1 km에 무게 1 kg당 드는 배터리 에너지)를 썼다. 작을수록 효율이 좋다.

| 기체 | 날개폭 m | 날개 넓이 dm² | MTOW kg | 날개 하중 g/dm² | 배터리 | 표기 거리 / 시간 | Wh/(km·kg) | 출처 |
|---|---|---|---|---|---|---|---|---|
| Foxtech Nimbus VTOL V2 (EPO) | 1.8 | — | 4.8 (자체 2.85) | — | 6S 10000~12000 LiPo ×1 | 약 60 분 (10 Ah) | — | [manualslib 사양](https://www.manualslib.com/manual/1666744/Foxtech-Nimbus-Vtol-V2.html?page=3), [Foxtech PG20 (6S 16000 Li-ion 80 분)](https://www.foxtechfpv.com/pg20-dual-battery-swapping-board.html) |
| Foxtech Loong 170 | 1.7 | 50 | 4.5 | 90 | 365 Wh | 125 km / 100 분 | 0.65 | [Foxtech](https://store.foxtech.com/loong-170-vtol-industrial-drone-solutions/) |
| MFE Fighter VTOL (EPO) | 2.43 | 72.5 | 11.5 | 159 | 6S 16000 ×2 (약 710 Wh) | 137 km (탑재 600 g) | 약 0.55 (AUW 약 9.5 kg 가정, 추정) | [rcdrone.top](https://rcdrone.top/products/makeflyeasy-fighter-2430mm-mfe-fighter-vtol), [ArduPilot 설정 안내](https://ardupilot.org/plane/docs/common-makeflyeasy-fighter-vtol.html) |
| Foxtech Baby Shark 260 | 2.5 | 58 | 13 | 224 | 1200 Wh | 190 km / 150 분 | 0.49 | [Foxtech](https://store.foxtech.com/baby-shark-260-vtol-industrial-drone-solutions/) |
| YANGDA FW-250 | 2.5 | 58 | 12 | 207 | 850 Wh | 165 km / 120 분 | 0.43 | [YANGDA](https://yangdaonline.com/yangda-fw-250-fixed-wing-vtol-airframe.html) |
| **우리 light·S ①** (예비 20 % + VTOL 2.5 분) | 2.05 | 48.2 | 7.1 | 147 | 266 Wh | 39 km / 36.7 분 | **0.96** | range_sweep.md |
| **우리 같은 점, 예비 없이 100 % 사용** (비교용) | | | | | | 약 53 km | **0.71** | 손계산 |
| **우리 순항 구간만** | | | | | | 4.3 Wh/km | **0.61** | 손계산 |

읽는 법:
- 우리 순항 효율(0.61~0.71)은 상용기 주장값(0.43~0.65)보다 **10~40 % 나쁘다**. 거친 PLA 출력 표면, 노출된 붐·모터 4개·멈춘 18″ 프롭 4개를 생각하면 **그럴듯한 쪽**이다. 모델이 낙관적이라는 증거는 없다.
- Nimbus V2와 비교: 같은 6S 10~12 Ah로 Nimbus는 4.8 kg에 약 60 분이다. 우리는 7.1 kg에 약 37 분이다. 차이는 거의 **빈 무게**에서 나온다. Nimbus 자체 무게 2.85 kg(EPO)에 비해 우리 무배터리 무게는 약 5.3 kg(닫힘 여유 포함)이다.
  - 전력을 무게^1.5로 맞춰 보면, 순항 289 W는 Nimbus 비례값(약 330 W, 추정)보다 약 12 % 낙관적이다. **비행거리는 ±25 % 범위로 말하는 것이 맞다.**
- 날개 하중 147~163 g/dm²는 Loong(90)과 Baby Shark(224) 사이다. Fighter(159)와 거의 같다. 실속 13.7~14.5 m/s도 같은 급(14~18 m/s)과 맞다. **날개 하중은 문제가 아니다.**
- 모든 거리는 **무풍 기준**이다. 순항 19 m/s에서 맞바람 8 m/s면 왕복 기준 거리가 약 20 % 준다(추정). 사용자에게 보고할 때 같이 적어야 한다.

---

## 3. 배터리 — 실제 팩, 무게, 방전율

### 3-1. 시판 6S LiPo 실제 무게 (판매처 표기)

| 팩 | 에너지 | 실제 무게 | Wh/kg | sweep 가정(150 Wh/kg) 무게 | 출처 |
|---|---|---|---|---|---|
| Tattu (Plus) 12000 mAh 6S 15C | 266 Wh | **1670 g** | 160 | 1776 g (+106 g 과대) | [genstattu](https://genstattu.com/tattu-12000mah-6s1p-15c-lipo-battery-pack-with-as150-xt150-plug.html), [getfpv](https://www.getfpv.com/tattu-plus-12000mah-22-2v-15c-6s-lipo-smart-battery-pack.html) |
| Tattu 16000 mAh 6S 15C | 355 Wh | **1932 g** (Plus AS150 2063 g) | 184 (172) | 2368 g (+436 g 과대) | [getfpv](https://www.getfpv.com/tattu-16000mah-6s-15c-lipo-battery.html), [genstattu Plus](https://genstattu.com/tattu-plus-16000mah-6s-15c-22-2V-lipo-battery-pack-with-as150-xt150-plug.html) |

- **150 Wh/kg 하나로 두면 큰 팩을 지나치게 무겁게 본다.** 16000 mAh는 실제로 436 g 가볍다. 그래서 "12000 격자 끝에 걸린다"는 sweep 결론은 일부 계산의 결과물이다.
- 손어림(추정): light 시나리오에서 Tattu 16000 (1932 g)을 쓰면 AUW 약 7.27 kg(닫힘 ×1.1 포함)이다.
  - 21 V T/W ≈ 2.03 × 7.1 / 7.27 = **1.98 → S 탈락**, R1 통과.
  - 비행거리는 약 **50 km**(추정)다. calc 시나리오는 22.2 V T/W가 1.98이라 R1에서도 탈락한다.
  - 즉 **16000 mAh는 경량 출력물 + R1일 때만 의미가 있다.**
- **닫힘 여유 10 %를 배터리에도 곱하고 있다**(예산 6.45 × 1.10). 사서 쓰는 팩 무게는 저울로 정확히 알 수 있으므로 12000 팩에서 약 170 g의 "여유"는 사실상 불확실성이 아니다.
  - 리뷰 담당은 기준을 바꾸지 않는다. 다만 "여유 10 %의 적용 대상"을 **사용자/통합 담당이 명확히 정할 항목**으로 올린다. 바꾸면 기준 완화에 해당하므로 CHANGE_REQUESTS를 거쳐야 한다.

### 3-2. 방전율

| 상황 | 전류 (추정) | 12000 mAh에서 | 판정 |
|---|---|---|---|
| 리프트 최대 4 × 약 34 A + 푸셔 + 전장 | 약 146 A | 12.2 C | 15 C 팩 안. 여유 ×1.23 |
| 호버 1083 W / 21 V | 약 52 A | 4.3 C | 여유 큼 |
| 천이 (호버 + 푸셔 38 A) | 약 90 A | 7.5 C | 여유 큼 |
| 8000 mAh 후보 (calc·S ①, 18.3 C) | 약 146 A | 18.3 C | **15 C 팩이면 탈락**. 25 C 팩 필요 `[확인 필요: 6S 8000 25 C 시판품 무게]` |
| 7000 mAh 후보 (light·S ③, 17.7 C) | — | 17.7 C | 위와 같다 |

- **sweep은 방전율 한계를 25 C로 두었다.** 하지만 대용량 6S(12000·16000)의 주류는 **15 C**다(위 출처). 25 C 계열은 같은 용량에서 더 무겁다. 계산기 판정을 팩별 실제 C 정격으로 바꾸어야 한다.
- 만충(25.2 V)일 때 MN501-S 18″ 100 % 전류는 약 40 A로 180 s 피크 한계(40 A)와 같다(`mn501s_max_weight.md` 0-1, T-MOTOR 공식). 최대 스로틀을 오래 쓰지 않으므로 운용상 문제는 없다. 다만 ESC는 40 A 이상급으로 고른다.

### 3-3. Li-ion(21700) 팩은?

- 에너지 밀도는 약 200~240 Wh/kg(추정)로 더 좋다. 하지만 셀 전압이 3.6 V 공칭이다. 미션 끝 부하 상태에서는 약 3.3 V/셀 = **약 20 V**(추정)까지 떨어진다.
- 그러면 21 V 기준 T/W 2.0 조건이 성립하지 않는다. 20 V에서 추력이 약 (20/21)² ≈ 0.91배다(추정). 6S3P 피크 전류(셀당 약 45 A급 × 3)도 146 A 근처라 여유가 없다.
- **T/W ≥ 2.0 @ 21 V를 필수 조건으로 두는 한 Li-ion은 권하지 않는다.** Foxtech가 Nimbus에 6S 16000 Li-ion을 쓰는 것은 그 기체의 T/W 여유가 커서다(가벼운 EPO 2.85 kg).

---

## 4. 출력물 무게 — 진짜 결정 변수

| 출력물 무게 (b 2000 기준) | 근거 | S 현행 최대 거리 | R1 최대 거리 |
|---|---|---|---|
| 약 1.5 kg (light) | rev3 목표, **미검증** | 39 km | 39 km |
| 약 2.04~2.08 kg (calc, KCAL 1.11) | LW-PLA가 섞였던 CAD에 맞춘 계수(`mass_closure.md` 119줄) — 너무 낮다고 이미 지적됨 | 21 km | 33.5 km |
| 약 2.5~2.7 kg (전부 PLA 추세, KCAL 1.72) | 지금 CAD를 전부 일반 PLA로 한 추정(`mass_closure.md` 14줄) | **통과 없음** | **통과 없음** |

- b 2050의 AUW 상한은 약 7.2 kg(21 V T/W 2.0)이다. 따라서 **비행거리 ≈ 21 km + (2.1 − 출력물 kg) × 약 20 km** 정도로 움직인다(손어림, ±25 %).
- **출력물 1.8 kg 아래가 실용 선이다.** 그러면 S 현행으로 약 25~30 km를 기대할 수 있다(추정). 2.2 kg을 넘으면 S 현행 통과점이 사라진다.
- 출력 시간: 62조각, 1.5~2.1 kg, 15~25 g/h → **약 60~140 시간**(추정). 조각 최대 220~234 mm로 240 안이다. ③ 후보의 234 mm는 브림·플랜지를 더하면 여유가 6 mm뿐이다. 통합 담당이 어느 조각인지 확인해야 한다.

---

## 5. 프롭 크기 대 SHAPE.md 규칙

| 항목 | sweep | SHAPE.md | 검토 |
|---|---|---|---|
| 리프트 18″ 시작 날개폭 | b 2050 (2yb 730, ρ 0.356) | 표 예시: b 2000 → 17″, b 2400 → 18″. R-B1 조건 ρ ≤ 0.36 | 규칙 안이다. 하지만 **ρ 여유가 0.004 (2yb 기준 약 8 mm)뿐이다.** dz(추력선↔리프트 프롭면 100 mm)는 CAD 단면이 정해지면 다시 잰다(SHAPE 192줄). dz가 조금만 줄어도 18″가 b 2050에서 빠지고 17″로 떨어진다. 그러면 21 V T/W가 약 17 % 준다(17″ 3.34 vs 18″ 4.01 kg, `mn501s_max_weight.md`). → **최적점이 계단 끝에 붙어 있다** |
| 리프트 프롭 권장 | 17~18″ | MN501-S 공식 권장 17~18″ | 맞다 ([T-MOTOR](https://store.tmotor.com/product/mn501-s-kv360-motor-navigator-type.html)) |
| 푸셔 | APC 12×10E | R-P1 D_P = 12″ (상한 약 12″) | 맞다. 다만 **SHAPE.md 32줄·R-P2 스탠드오프 40 mm는 아직 M5020/12S 기준**이다. AT3520 KV550 롱샤프트(218 g) 길이로 다시 맞추어야 한다 `[확인 필요]` ([T-MOTOR AT3520](https://store.tmotor.com/product/at3520-long-shaft-fixed-wing-motor.html)) |
| 푸셔 전류 | 정지 38 A · 821 W | AT3520 50 A / 180 s, 1100 W | 여유 있다 |
| 날개폭 범위 | 1700~2500 | 약 1700~2500 | 맞다 |

**권고**: b 2050 단독이 아니라 **b 2050과 b 2100 두 점**을 형상 담당이 R-B1로 다시 계산한다(실제 dz 사용). sweep이 말한 b 2100의 "구조 규격 한 단계 상승"은 튜브 규격 계단 때문이다. 중앙 스파·붐 외경을 b 2050과 같게 두고 응력 여유만 따로 확인하면 무게 증가를 줄일 수 있다(추정, 통합 담당 확인).

---

## 6. 운반 크기 · 출력성

| 항목 | b 2050 / c 235 (추정) | 판정 |
|---|---|---|
| 바깥 날개 (소켓 스파로 분리) | 2 × 약 660 mm | 문제없음 |
| 중앙 묶음 (붐 + 중앙익 + 동체 + 꼬리) | 약 1.50 × 0.75 × 0.45 m (붐 약 1.48 m, 붐 간격 730 + 붐, 핀 약 180 + 착륙장치) | SUV·해치백 뒷좌석을 접으면 들어간다. 세단 트렁크는 어렵다 |
| 프롭 | 18″ ×4 (457 mm), 12″ ×1 — 떼어서 운반 | 문제없음 |
| PLA 열 | 유리전이 약 60 °C | 여름 차 안에 두지 말 것 (지난 리뷰 `check_feasibility.md` 1장 출처) |

**출력성 판정: 통과.** 무게만 문제다.

---

## 7. 권고 (리뷰 담당 제안 — 결정은 사용자)

1. **설계점**: b 2050(또는 형상 재확인 뒤 2100) / 시위 235~240 / MN501-S 18″ ×4 / AT3520 KV550 + APC 12×10E / **6S LiPo 12000 mAh 15 C (Tattu 12000, 1670 g)**.
2. **기준**: **S 현행 유지**(T/W 2.0 @ 22.2 V·21 V). R1(21 V ≥ 1.67)은 출력물을 저울로 잰 뒤에도 거리가 모자랄 때만 CHANGE_REQUESTS로 올린다.
   - 이유: 거리 이득이 출력물 무게 1 kg당 약 20 km로, R1이 주는 이득(같은 출력물에서 약 +12 km)보다 크고 안전 여유를 깎지 않는다.
3. **무게 관문**: rev3 CAD에서 **출력물 합계 ≤ 1.8 kg(일반 PLA 1.24 g/cm³)**을 목표가 아니라 **관문**으로 둔다. 조각 몇 개를 먼저 출력하고 저울로 잰다. 그 값으로 `KCAL`을 다시 맞추기 전까지 비행거리는 **"21~39 km (출력물 2.1~1.5 kg, ±25 %)"**로만 말한다.
4. **계산기 수정 요청 (통합 담당)**:
   - ① 배터리 무게를 실제 팩 표에서 가져온다(12000: 1670 g, 16000: 1932 g …).
   - ② 방전율 한계를 팩별 정격(대용량 15 C)으로 둔다.
   - ③ 배터리 격자를 16000 mAh까지 넓힌다.
   - ④ "닫힘 10 %"의 적용 대상(배터리 포함 여부)을 사용자에게 묻는다.
   - ⑤ 거리 표에 무풍 기준임을 적고, 맞바람 5·8 m/s 값을 함께 낸다.
   - ⑥ CLmax 1.10 민감도에서 실속을 다시 확인한다.
5. **형상 담당**: SHAPE.md 푸셔 줄(M5020/12S, R-P2 스탠드오프)을 AT3520으로 갱신한다(rev3 시작 때). b 2050·2100에서 18″ R-B1 여유를 실제 dz로 다시 계산한다.

---

## 출처

- Foxtech Nimbus VTOL V2 사양: https://www.manualslib.com/manual/1666744/Foxtech-Nimbus-Vtol-V2.html?page=3 , https://www.foxtechfpv.com/pg20-dual-battery-swapping-board.html
- Foxtech Loong 170: https://store.foxtech.com/loong-170-vtol-industrial-drone-solutions/
- MFE Fighter VTOL: https://rcdrone.top/products/makeflyeasy-fighter-2430mm-mfe-fighter-vtol , https://www.unmannedtechshop.co.uk/products/mfe-fighter-vtol-pnp-2430mm , https://ardupilot.org/plane/docs/common-makeflyeasy-fighter-vtol.html
- Foxtech Baby Shark 260: https://store.foxtech.com/baby-shark-260-vtol-industrial-drone-solutions/
- YANGDA FW-250: https://yangdaonline.com/yangda-fw-250-fixed-wing-vtol-airframe.html
- Tattu 12000 mAh 6S 15C (1670 g): https://genstattu.com/tattu-12000mah-6s1p-15c-lipo-battery-pack-with-as150-xt150-plug.html , https://www.getfpv.com/tattu-plus-12000mah-22-2v-15c-6s-lipo-smart-battery-pack.html
- Tattu 16000 mAh 6S 15C (1932 g / Plus 2063 g): https://www.getfpv.com/tattu-16000mah-6s-15c-lipo-battery.html , https://genstattu.com/tattu-plus-16000mah-6s-15c-22-2V-lipo-battery-pack-with-as150-xt150-plug.html
- T-MOTOR MN501-S KV360: https://store.tmotor.com/product/mn501-s-kv360-motor-navigator-type.html
- T-MOTOR AT3520 KV550: https://store.tmotor.com/product/at3520-long-shaft-fixed-wing-motor.html
- ArduPilot 호버 스로틀 범위: https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html
