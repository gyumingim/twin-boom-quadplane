# 보유 배터리(6S 20000 mAh ×2, 12S) — 비슷한 시판 제품으로 무게 추정

작성 2026-10-05 · 조사 담당. 사용자: "비슷한 제품 찾으면 무게 알 수 있을 듯". 사용자 진술: 팩 1개 약 1.0~1.5 kg.
앞선 조사 `battery_12s_facts.md`(LiPo·반고체 팩, MN501-S 12S 불가, 12S 리프트 모터 후보)를 보완한다.
계산기·CAD·REQUIREMENTS 는 고치지 않았다. "추정" = 제원표로 계산한 값. 측정값 없음.

## 0. 결론

- 6S 20 Ah 에너지 = 20 × 22.2 V = **444 Wh** (Li-ion 21.6 V 표기면 432 Wh).
- 팩 무게 → 필요한 팩 에너지밀도:
  - **1.0 kg = 444 Wh/kg** — 시판 팩 없음. 셀 단위 최고치(Amprius SA102 셀 약 450 Wh/kg) 수준이라 팩으로는 물리적으로 비현실적 → 기각.
  - **1.25 kg = 355 Wh/kg** — 같은 용량 시판 팩 못 찾음(가장 가까운 것: Amprius SA08 팩 335 Wh/kg, Tattu 350 Wh/kg 33 Ah).
  - **1.5 kg = 296 Wh/kg** — Amprius SA10 6S5P 20 Ah 팩 1.50 kg 와 정확히 일치.
  - 1.8 kg = 247 Wh/kg — 일반 21700 Li-ion 6S4P·반고체 6S 20~22 Ah 와 일치.
- 시판 6S 20~22 Ah 무게 분포: **Amprius 실리콘 Li-ion 1.50 kg** < **21700 Li-ion 6S4P 1.73~1.80 kg** < **반고체 1.81~1.96 kg**(일부 2.25 kg) < **LiPo 2.45~2.65 kg**.
- 따라서 "1.0~1.5 kg" 는 **Li-ion(21700 6S4P) 또는 반고체**를 뜻하고 LiPo 는 아니다. 1.5 kg 이하가 맞다면 Amprius SA10급 고급 Li-ion 뿐.
  가장 흔한 실제 무게는 **약 1.75~1.95 kg/개(추정)**. 저울 실측 전에는 기준 1.5 kg, 민감도 1.25 / 1.8 kg 로 계산한다. [확인 필요: 실측·라벨]
- 연속 방전: 21700 Li-ion 은 셀 종류에 따라 **3C(60 A)~12C(240 A)**, 반고체는 대부분 **5C 연속(100~110 A)**, 일부 고밀도 제품 **3C(66 A)**, Amprius SA10 팩은 연속 약 318 W(약 15 A)/순간 80 A. LiPo 는 25C.

## 1. 시판 6S 20~22 Ah 팩 비교 (제조사·판매처 공개값)

| # | 브랜드 / 모델 | 종류 | 용량 | 무게 g | 크기 mm | 연속 / 순간 | Wh | Wh/kg | 출처 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Upgrade Energy GREEN V2 6S5P (Amprius SA10) | 실리콘 음극 Li-ion | 20 Ah | **1500** | 145×94×56 | 318 W 연속 / 80 A 순간 | 432 | 288 | https://www.upgradeenergytech.com/products/green-v2-6s5p-20ah-amprius-sa10 |
| 2 | mPower 6S 20000 | 원통 Li-ion | 20 Ah | 1730 ±50 | 176×66×75 | **3C (60 A)** / 60 A | 432 | 250 (추정) | https://mpowerlithium.com/products/mpower-6s-20000mah-lithium-ion-battery-for-surveillance-drones |
| 3 | MaxAmps Li-ion 20000 6S4P | 21700 Li-ion | 20 Ah | 1750 | 127×85×75 | 100 A | 432 | 246 | https://maxamps.com/products/li-ion-20000-6s4p-21-6v-battery-pack |
| 4 | Lumenier NAV 20000 6S 21700 | 21700 Li-ion | 20 Ah | 1765 | — | [확인 필요] | 432 | 245 (추정) | https://www.getfpv.com/lumenier-nav-20000mah-6s-21700-lithium-ion-battery-xt90.html (검색 요약, 페이지 403) |
| 5 | WREKD 6S4P Molicel P50B | 21700 Li-ion | 20 Ah | 1800 | 139×93×72 | 240 A (표기) | 432 | 240 | https://wrekd.com/products/6s4p-21-6v-molicel-p50b-20000mah-li-ion-battery-pack |
| 6 | WREKD 6S4P Samsung 50S | 21700 Li-ion | 20 Ah | 1800 | 139×93×72 | 180 A (표기) | 432 | 240 | https://wrekd.com/products/6s4p-21-6v-samsung-50s-20000mah-li-ion-battery-pack |
| 7 | Tattu 반고체 6S 20000 5C | 반고체 | 20 Ah | 1820 ±20 | 192×76×58 | 5C (100 A) | 444 | 234 | https://genstattu.com/tattu-semi-solid-state-20000mah-6s-5c-22-2v-lipo-battery-pack-with-xt90s-plug/ |
| 8 | Grepow 반고체 TAA200006S5X9S | 반고체 | 20 Ah | 1910 ±150 | 192×76×58 | 5C (100 A) | 444 | 275 (표기) | https://www.grepow.com/semi-solid-state-battery/20000mah-6s1p-lipo-battery-pack.html |
| 9 | Tattu 반고체 6S 22000 10C (300 Wh/kg) | 반고체 | 22 Ah | 1807 ±100 | 193×76×58.5 | 3C (66 A) / 10C <3 s | 488 | 270 | https://genstattu.com/tattu-semi-solid-state-300wh-kg-22000mah-10c-22-2v-6s1p-g-tech-lipo-battery-pack-with-xt90s-f/ |
| 10 | LiperiAir 반고체 6S 22000 10C | 반고체 | 22 Ah | 1910 | 188×76×65 | 5C / 10C | 488 | 256 | https://rcbattery.com/liperiair-semi-solid-state-22000mah-6s-10c-22-2v-lipo-battery-pack-with-xt90-plug.html |
| 11 | T-Drones ARES 반고체 6S 22000 | 반고체 | 22 Ah | 1940 | 194×76×65 | 5C (110 A) / 8C (220 A) | 488 | 250 | https://www.3dxr.co.uk/electronics-c78/batteries-c144/t-drones-ares-semi-solid-li-ion-6s-22000mah-p3960 |
| 12 | Foxtech Diamond 6S 22000 | 반고체 | 22 Ah | 1963 | — | 5C / 10C | 488 | 252 | https://www.foxtechfpv.com/foxtech-diamond-6s-22000mah-semi-solid-state-li-ion-battery.html (검색 요약, 페이지 403) |
| 13 | Grepow/Tattu G-Tech 반고체 TARB1122K0605X | 반고체 | 22 Ah | 2250 ±20 | 191×76.5×64 | 3C (66 A) / 5C | 488 | 275 표기 (무게로는 217) | https://www.grepow.com/semi-solid-state-battery/tattu-g-tech-6s-22000mah-22-2v-5c-lipo-drone-nmc-battery.html (검색 요약) |
| 14 | ZYE 6S 20000 25C | LiPo | 20 Ah | 2450 | — | 25C | 444 | 181 | https://www.zyepower.com/web/index.php?topclassid=16&classid=76&id=16&lanstr=en&wap=1 |
| 15 | Gens ace / Tattu 6S 22000 25C | LiPo | 22 Ah | 2544 | — | 25C (550 A) | 488 | 192 | https://www.dronesdirect.co.uk/p/ta-25c-22000-6s1p/gens-ace-tattu-22000mah-6s-22.2v-25c (검색 요약) |
| 16 | NEO ENERGY 6S 22000 (국내 김프로RC) | LiPo | 22 Ah | 2551 | — | 100C (표기) | 488 | 191 | https://kimprorc.co.kr/category/6s-222v-6%EC%85%80/180/ (299,000원) |
| 17 | Tattu Plus 6S 22000 25C 스마트 | LiPo | 22 Ah | 2650 ±20 | 213×96×69 | 25C / 50C | 488 | 184 | https://genstattu.com/tattu-plus-25c-22000mah-6s1p-xt90-smart-lipo-battery.html |

참고(용량 다름):
- Upgrade Energy GOLD V1 6S4P 44.4 Ah (Amprius SA08) 2.7 kg, 335 Wh/kg, 순간 224 A — https://www.upgradeenergytech.com/products/gold-6s4p-44400mah-amprius-sa08
- Tattu 350 Wh/kg 6S 33000 10C 2280 g, 내부저항 ≤ 7 mΩ, 연속 33 A(표기) / 순간 330 A(≤ 15 s) — https://www.tattuworld.com/products/tattu-350wh-kg-33000mah-6s1p-22-2v-10c-semi-solid-state-uav-lipo-battery.html
- Amprius SA102 셀 4.4 Ah, 34 g — https://www.aboutenergy.io/voltt-battery-library/amprius-sa102 . 6S4P 로 묶으면 17.6 Ah, 셀만 816 g(추정, 케이스·BMS·배선 제외). 이 셀의 20 Ah 시판 팩은 못 찾음.

MFE 키트:
- Fighter VTOL 판매처: "2x 6S 16000~22000 mAh LiPo, 직렬 12S" 권장, MTOW 11.5 kg, 리프트 MFE 160KV ×4 + 20″, 전진 MFE 200KV 12S — https://www.unmannedtechshop.co.uk/products/mfe-fighter-vtol-pnp-2430mm
- "6S 22000 ×2 로 2시간 이상, 150 km (탑재 600 g)" — https://rcdrone.top/products/makeflyeasy-fighter-2430mm-mfe-fighter-vtol
- **MFE 자체 브랜드 팩 제원은 찾지 못함** [확인 필요]. Fighter 와 함께 쓰던 팩이 LiPo 였다면 약 2.5 kg/개 → 실측 필요.

내부저항: 위 20~22 Ah 제품들은 공개값 없음(Tattu 350 시리즈만 ≤ 7 mΩ). [확인 필요]

## 2. 우리 기체에 실으면 (추정)
AUW = SIZE_DECISION 7.10 kg − 8000 팩 1.16 kg + 팩 2개 + 배선 0.1 kg. S = 48.2 dm².

| 팩 1개 | 팩 2개 | AUW | 날개하중 | 실속 배율 (7.10 kg 대비) | 모터당 호버 |
|---|---|---|---|---|---|
| 1.25 kg | 2.50 kg | 8.54 kg | 177 g/dm² | ×1.10 | 2.14 kg |
| **1.50 kg (기준)** | 3.00 kg | **9.04 kg** | 188 g/dm² | ×1.13 | 2.26 kg |
| 1.80 kg | 3.60 kg | 9.64 kg | 200 g/dm² | ×1.17 | 2.41 kg |
| (LiPo 2.5 kg 일 때) | 5.00 kg | 11.04 kg | 229 g/dm² | ×1.25 | 2.76 kg |

12S 로 바꾸면 리프트 모터 교체분(V505 기준 +0.32 kg)이 더해진다(battery_12s_facts.md 4장).

## 3. 호버 전류 vs 팩 C 등급 (추정, 공식 추력표 선형 보간)

A. **6S 병렬 (6S 40 Ah, MN501-S 360KV + 18″ 유지)**
- 공식표 P18×6.1 @ 24 V: 60 % 2003 g / 11.26 A, 100 % 4644 g / 38.43 A — https://store.tmotor.com/product/mn501-s-kv360-motor-navigator-type.html
- AUW 9.04 kg → 호버 2.26 kg/모터 ≈ 13.5 A × 4 ≈ **54 A** (팩당 27 A, 1.35C). 최대 4 × 38.4 ≈ **154 A** (팩당 77 A, 3.85C).
- T/W = 4 × 4.644 / 9.04 = 2.05 (24 V 시험값). Li-ion 은 부하 전압 강하가 커서(셀당 약 3.4~3.6 V → 6S 약 20~21 V) 최대 추력 약 (21/24)² ≈ 0.77배 → **T/W 약 1.6~1.8 (추정, R1 2.0 미달 가능)**.
- 팩 한계: 3C 팩(60 A/팩, 예 mPower) 병렬 120 A < 154 A → 최대 스로틀 불가. 5C 반고체(100 A/팩) 병렬 200 A → 충분. P50B·50S 21700 6S4P 도 충분.

B. **12S 직렬 (20 Ah, 리프트 V505 KV260 + 17″ 로 교체)**
- 공식표 P17×5.8 12S: 46 % 2806 g / 9.76 A, 100 % 8741 g / 52.9 A — https://store.tmotor.com/product/v505-vtol-motor.html
- AUW 약 9.4 kg → 호버 2.35 kg/모터 ≈ 약 8 A × 4 ≈ **32 A (1.6C)** → 3C Li-ion 으로도 호버는 가능.
- 최대 4 × 52.9 ≈ **212 A (10.6C)** → 3C(60 A)·5C(100 A) 팩 모두 최대 스로틀 못 받침. T/W 2.0 에 해당하는 추력(모터당 약 4.7 kg)은 보간으로 약 20 A/모터 → 약 80 A (4C) → **5C 이상 팩 필요, 3C 팩 불가**.
- 사용자 팩 C 등급 [확인 필요]. 3C 팩이면 6S 병렬·12S 직렬 모두 최대 추력이 제한된다.

## 4. MN501-S 360KV 12S 가능 여부 (T-MOTOR 공식)
- 공식 페이지 KV360: 정격 **6S**, 순간 40 A (180 s), 최대 1000 W, 프롭 17~18″, 권장 ESC AIR 40A (2~6S). 같은 페이지에서 6~12S 표기는 KV240 만 — https://store.tmotor.com/product/mn501-s-kv360-motor-navigator-type.html , https://store.tmotor.com/product/air-40a-6s-esc.html
- 12S 무부하 회전수 360 × 50.4 ≈ 18,100 rpm. 18″ 프롭 동력 ∝ rpm³ → 약 8배 → 정격 전류 4배 이상 → **불가** (공식 정격 밖, 수치는 추정).

## 5. 12S 리프트 모터 후보 (AUW 약 9~11 kg, T/W ≥ 2 → 모터당 ≥ 4.5~5.5 kg)

| 모터 | 12S 공식 최대 | 무게 | 프롭 | 한계 | 출처 |
|---|---|---|---|---|---|
| T-MOTOR V505 KV260 | P17×5.8 8741 g @ 52.9 A | 215 g (선 포함 255 g) | 16~17″ | 2500 W (180 s) | https://store.tmotor.com/product/v505-vtol-motor.html |
| T-MOTOR MN6007II KV160 | P21×6.3 5838 g / P22×6.6 6419 g @ 23.8 A | 159 g | 21~22″ | 1120 W | https://store.tmotor.com/product/mn6007-kv160-motor-antigravity-type.html |
| T-MOTOR MN505-S KV260 | 약 6.6~7 kg (판매처 표기, 공식표 미확인) | 255 g | [확인 필요] | 2500 W, 6~12S | https://rcdrone.top/products/t-motor-new-professional-navig |
| T-MOTOR MN501-S KV240 | P15×5 4660 g @ 23.1 A (48.5 V) | 170 g | 14~15″ (12S) | 1200 W | https://store.tmotor.com/product/mn501-s-kv240-motor-navigator-type.html |

- AUW 9.04 kg 이면 MN501-S KV240 (4.66 kg) 은 경계 (T/W 2.06, 부하 전압이면 미달 추정). V505 는 여유 큼, MN6007II 는 효율 최고지만 21~22″ 라 붐 간격 확대 필요.

## 6. 확인 필요
1. 팩 라벨(브랜드·모델·종류·C 등급)과 저울 실측 무게. 1.75 kg 이상이면 일반 21700/반고체, 2.4 kg 이상이면 LiPo.
2. 6S 병렬 (모터 유지, T/W 약 1.6~2.0) vs 12S 직렬 (리프트 교체) — CHANGE_REQUESTS 결정 사항, 사용자 확인 전 반영 금지.
