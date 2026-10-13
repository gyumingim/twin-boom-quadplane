# 12S (6S 20000 mAh ×2) 배터리 — 조사 사실 모음

작성 2026-10-05 · 조사 담당. 사용자: "나 20000MAH 배터리 2개 실을수있는데 12S짜리" (보유품).
해석: 6S 20000 mAh 두 개를 직렬로 묶어 12S (MFE Fighter VTOL 운용 방식과 같음 — `design/research/rev3_prep/notion_fighter_findings.md`). 팩 브랜드·종류(LiPo / 반고체)·실측 무게는 **[확인 필요]**.
계산기·CAD·REQUIREMENTS 는 고치지 않았다. "추정" 표시는 제원표에서 계산한 값.

## 1. 6S 20~22 Ah 팩 제원 (제조사·판매처 공개값)

| 팩 | 무게 g | 크기 mm | 연속 / 순간 | 에너지 (공칭) | 출처 |
|---|---|---|---|---|---|
| Tattu Plus 6S 22000 25C LiPo | 2650 ±20 | 213×96×69 | 25C (550 A) / 50C | 488 Wh | https://genstattu.com/tattu-plus-25c-22000mah-6s1p-xt90-smart-lipo-battery.html |
| Tattu 6S 22000 25C (판매처 표기) | 2559 (판매처별 2429~2696) | 213×95×68 | 25C | 488 Wh | https://www.foxtechfpv.com/tattu-22-2v-6s-22000mah-25c-lipo-battery.html |
| ZYE 6S 20000 25C LiPo | 2450 | — | 25C | 444 Wh | https://www.zyepower.com/web/index.php?topclassid=16&classid=76&id=16&lanstr=en&wap=1 |
| Gaoneng GNB 6S 22000 25C | 2654 ±35 | — | 25C | 488 Wh | https://www.gaoneng.shop/products/gaoneng-gnb-6s1p-22.2v-22000mah-25c-rc-lipo-battery-xt90 |
| Herewin 6S 20000/22000 25C (HV 22.8 V) | 2580 | 205×96×66 | 25C | 약 456~500 Wh | https://www.alibaba.com/product-detail/Herewin-6S-22-8V-20000mAh-25C_1601710748053.html |
| **Tattu 반고체 6S 20000 5C** | **1820 ±20** | 192×76×58 | 5C (100 A) | 444 Wh, 234 Wh/kg | https://genstattu.com/tattu-semi-solid-state-20000mah-6s-5c-22-2v-lipo-battery-pack-with-xt90s-plug/ |
| Tattu 반고체 6S 22000 10C (300 Wh/kg) | 1807 ±100 | 193×76×58.5 | 연속 3C (66 A) / 10C <3 s | 488 Wh | https://genstattu.com/tattu-semi-solid-state-300wh-kg-22000mah-10c-22-2v-6s1p-g-tech-lipo-battery-pack-with-xt90s-f/ |
| Molicel P42A 6S 21000 Li-ion | 약 2300 | — | 11C 표기 | 약 453 Wh | https://robocraftstore.com/product/molicel-lithium-ion-battery-pack-6s-11c-21000mah/ |

- 참고 기체: MFE Fighter VTOL 은 6S 16000~22000 두 개 직렬 12S 를 권장 (https://www.unmannedtechshop.co.uk/products/mfe-fighter-vtol-pnp-2430mm , https://diydrones.com/profiles/blogs/fighter-vtol-4-1-fixed-wing).
- 결론: 일반 LiPo 6S 20000 ≈ **2.45 kg/개 → 2개 4.9 kg**. 반고체라면 ≈ 1.82 kg/개 → 3.64 kg. 지금 계획값(6S 8000, 1.16 kg, 178 Wh)과 비교하면 에너지 약 5배(888 Wh), 무게 3.1~4.2배.

## 2. 지금 기체(SIZE_DECISION: b 2050, S 48.2 dm², AUW 7.10 kg)에 실었을 때 (추정)

AUW = 7.10 − 1.16 + 팩 2개 (+배선 약 0.1).

| 팩 2개 | AUW | 날개하중 | 실속속도 배율 (7.10 kg 대비) | 모터당 호버 추력 |
|---|---|---|---|---|
| LiPo 20000 ×2 (4.90 kg) | 약 10.9 kg | 약 226 g/dm² | ×1.24 | 약 2.73 kg |
| LiPo 22000 ×2 (5.30 kg) | 약 11.3 kg | 약 234 g/dm² | ×1.26 | 약 2.83 kg |
| 반고체 20000 ×2 (3.64 kg) | 약 9.7 kg | 약 201 g/dm² | ×1.17 | 약 2.42 kg |

날개하중은 Mugin GV293(237 g/dm²)에 근접 — SIZE_DECISION 57줄의 "실속 ≤ 15 m/s" 조건을 다시 확인해야 한다(추정).

## 3. MN501-S 360KV 를 12S 로 돌릴 수 있나 — 아니오

T-MOTOR 공식 (https://store.tmotor.com/product/mn501-s-kv360-motor-navigator-type.html):
- KV360 정격 **6S**, 순간전류 40 A (180 s), 최대출력 1000 W, 175 g, 프롭 17~18″, 권장 ESC AIR 40A.
- 공식 시험 P18×6.1 @ 24 V: 40 % 917 g / 3.93 A, 60 % 2003 g / 11.26 A, **100 % 4644 g / 38.43 A / 923 W / 6393 rpm**.
- 같은 페이지에서 6~12S 는 **KV240 만** 표기. KV360 에는 12S 언급 없음.
- AIR 40A ESC 는 2~6S 정격 (https://store.tmotor.com/product/air-40a-6s-esc.html) → 12S(최대 50.4 V)에서 ESC 자체가 정격 밖.
- 12S 로 걸면(추정): 무부하 회전수 360×50.4 ≈ 18,100 rpm. 18″ 프롭이 6S 대비 회전수 약 2배를 시도 → 프롭 소요 동력 ∝ n³ ≈ 8배(약 7 kW), 전류 150 A 이상 → 40 A 한계의 4배 이상, 소손. 스로틀 상한으로 묶는 것도 정격 밖이라 권하지 않음.
- 푸셔 AT3520 KV550(6S)도 같은 이유로 12S 불가(추정). 12S 로 가면 보유 중인 **MFE M5020 KV200(12S급)** 이 푸셔 후보로 돌아온다.

### 대안: 두 팩을 병렬(6S 40000)으로
- 모터·ESC·푸셔 그대로 사용 가능. 단 AUW 약 10.9 kg 에서 MN501-S 360KV 18″ 최대 4.64 kg ×4 = 18.6 kg → **T/W 약 1.70 (< 2.0 요구, 부하 전압 기준이면 더 낮음)**. 호버 2.73 kg/모터 ≈ 약 16~17 A, 모터당 약 390 W(공식표 보간, 추정).

## 4. 12S 리프트 모터 후보 (AUW 약 11 kg, T/W ≥ 2 → 모터당 최대 ≥ 5.5 kg)

| 모터 | 12S 공식 최대 추력 | 무게 | 프롭 | 전류 / 출력 한계 | 호버 2.73 kg 근처 (공식표) | T/W @10.9 kg | 출처 |
|---|---|---|---|---|---|---|---|
| **T-MOTOR V505 KV260** (12S 전용 VTOL) | P17×5.8: **8741 g** @ 52.9 A; P16×5.4: 7500 g @ 42.2 A | 215 g (선 포함 255 g) | P16×5.4 / P17×5.8 | 52 A / 2500 W (180 s), ESC FLAME 60A 12S | P17: 46 % 2806 g, 9.76 A, 6.01 g/W (약 470 W) | 3.2 (P17) | https://store.tmotor.com/product/v505-vtol-motor.html |
| **T-MOTOR MN6007II KV160** | P21×6.3: 5838 g @ 20.7 A; P22×6.6: 6419 g @ 23.8 A | 159 g | P21×6.3 / P22×6.6 | 23.7 A / 1120 W, ESC FLAME 60A 12S | P21: 60 % 2762 g, 6.60 A, 8.78 g/W (약 315 W) | 2.14 (P21) / 2.36 (P22) | https://store.tmotor.com/product/mn6007-kv160-motor-antigravity-type.html |
| T-MOTOR MN505-S KV260 | 6.6 kg (판매처 표기) | 255 g | [확인 필요] | 52 A / 2500 W, 6~12S | 공식 시험표 못 찾음 | 약 2.4 | https://shop.tmotor.com/products/mn505-s-motor-navigator-type , https://rcdrone.top/products/t-motor-new-professional-navig |
| T-MOTOR MN501-S KV240 | 12S 시험은 P15×5: 4660 g @ 23.1 A (48.5 V) | 170 g | 14~15″ (12S), 20~22″ (6S) | 25 A / 1200 W | — | **1.71 (부족)** | https://store.tmotor.com/product/mn501-s-kv240-motor-navigator-type.html |
| T-MOTOR MN5008 KV170 | P17×5.8: 3449 g @ 11.5 A | 128 g | 15~17″ | 15 A / 720 W | — | **1.27 (부족)** | https://store.tmotor.com/product/mn5008-kv170-motor-antigravity-type.html |

정리 (추정):
- 지금 18″ 프롭 자리(붐 간격 약 730 mm)를 그대로 쓰려면 **V505 KV260 + 17″** 가 맞는다. 여유 크고(T/W 약 3), 모터당 +80 g(×4 = +0.32 kg).
- 효율은 **MN6007II KV160 + 21~22″** 가 더 좋다(호버 g/W 약 8.8 vs 6.0 → 호버 전력 약 2/3). 대신 프롭이 21~22″(533~559 mm)라 붐 간격·앞뒤 모터 간격을 키워야 하고 T/W 가 2.1~2.4 로 빠듯.
- 12S 호버 전류(추정): V505 약 39 A, MN6007II 약 26 A 합계 → 25C LiPo 는 물론 반고체 5C(100 A)도 호버엔 충분. 단 반고체 22000 10C 제품은 **연속 3C(66 A)** 라 V505 최대 출력(4×53 A ≈ 212 A)을 못 받침.

## 5. 결정 필요 (CHANGE_REQUESTS 대상, 사용자 확인 전 반영 금지)
1. 보유 팩의 브랜드·종류(LiPo / 반고체 / Li-ion)·실측 무게·C 등급 [확인 필요].
2. 12S 직렬(리프트·푸셔 모터·ESC 교체) vs 6S 병렬(모터 유지, T/W 1.7 로 R1 미달).
3. AUW 약 11 kg 이면 지금 b 2050 / S 48.2 dm² 는 날개하중 약 226 g/dm² → 크기 재계산(range_final.js 스윕) 필요.
