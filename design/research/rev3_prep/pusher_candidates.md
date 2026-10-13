# 사용자 보유 전진(푸셔) 모터 후보: MakeFlyEasy 50·60번대 (2026-10-04)

목적: 사용자가 가진 전진 모터는 "MFE 모터, 이름이 M60 또는 M50으로 시작, M5015보다 강함"으로만 알려져 있다. 이 문서는 그 모터가 어느 모델인지 좁히고, 우리 6S 리프트 계통(T-MOTOR MN501-S 360KV ×4)과 맞는지 판단한다.
표기 규칙: URL이 붙은 값은 제조사·판매처에 적힌 값이다. **추정**은 계산이나 해석으로 낸 값이다. [확인 필요]는 아직 근거를 찾지 못한 값이다.
주의: "리프트 = MN501-S 360KV 6S"와 "전진 = M50/M60, M5015보다 강함"은 이번 작업 지시에 들어 있던 정보다. 사용자가 실물로 확인한 값은 아니다 [확인 필요].

주요 출처
- MFE 2026 제품 카탈로그(제조사 PDF): http://fw.makeflyeasy.com/MFE%20Product%20Brochure/MFE%202026%20%E4%BA%A7%E5%93%81%E6%89%8B%E5%86%8C%20.pdf (이하 **[카탈로그]**)
- Fighter VTOL PNP 사용자 설명서(제조사): http://fw.makeflyeasy.com/Fighter/
- 5120S KV190 사양 이미지(판매처, 각인 "X5120S" 사진과 "Basic parameters" 표를 이번에 직접 확인함): https://www.uavmodel.com/products/makeflyeasy-aerial-survey-high-efficiency-motor-customized-struggler-vtol-cruise-motor-5120s-kv190

---

## 1. 결론
- MFE에는 **"M60xx"라는 모델이 없다.** 카탈로그에 있는 6번대 모터는 **6518 KV200**(Pioneer 리프트)과 **6525 KV180**(Pioneer 순항) 두 개뿐이다. "M50"으로 시작하면서 M5015보다 강한 모터는 **5120S KV190**(Fighter 순항, 각인 "X5120S")과 그 이전 모델 **5020 KV200**이다. [카탈로그]
- **M5015보다 강한 50·60번대 MFE 모터는 모두 12S 전용이다.** 우리 리프트 계통은 6S다. 따라서 이 모터들은 그대로 함께 쓸 수 없다(2장).
- 사용자가 Fighter VTOL(13 kg급) 키트에서 모터를 가져왔다면 **5120S KV190(또는 구형 5020 KV200)일 가능성이 가장 높다**(추정). 노션 대회 페이지의 기체도 Fighter VTOL 4+1, 12S였다(`notion_fighter_findings.md`).

## 2. 후보 표 (M5015보다 강한 MFE 50·60번대)
기준: M5015S KV220 = 221 g, 최대 1740 W, 7600 g(1862 프롭), 12S. M5015 KV160 = 210 g, 1046 W, 6000 g(2068 프롭). 출처는 [카탈로그], https://insightfpv.com/products/5015-kv160-brushless-motor

| 모델 (각인) | 쓰는 기체 · 역할 | KV / 셀 | 프롭 | 무게 | 크기 (지름×높이) | 모터 고정 볼트 | 최대 추력 / 출력 / 전류 | ESC | 6S 적합 | 출처 |
|---|---|---|---|---|---|---|---|---|---|---|
| **5120S KV190** (윗면 "X5120S / KV190") | Fighter VTOL 순항(전진) ×1 | 190 / **12S** | APC 1912E | **324 g** | 55.8×43.5 mm | **M4, Ø30 원에 4개** | 7400 g / 2150 W / 45 A | MFE 12S 60A(1260, 85 g) | **불가(12S)** | [카탈로그]; uavmodel 5120S 사양 이미지(위 URL); https://www.3dxr.co.uk/fixed-wing-c27/fixed-wing-kits-c105/make-fly-easy-mfe-fighter-2430mm-wingspan-vtol-p4609 |
| **5020 KV200** (5120S의 이전 모델) | 구형 Fighter 순항으로 추정 (Unmanned Tech PNP의 "Custom MFE 200kv Forward Motor") | 200 / 12S(추정) | APC 전진 프롭(크기 미기재) | [확인 필요] | [확인 필요] (5120S와 비슷한 크기로 추정) | [확인 필요] | [확인 필요] | 12S 60A | **불가(12S, 추정)** | https://shop.uasfactory.com/products/5020-kv200-brushless-motor-uav-customize-waterproof-and-dustproof ("5120S KV190으로 업그레이드됨"이라고 적힘); https://www.unmannedtechshop.co.uk/products/mfe-fighter-vtol-pnp-2430mm |
| **6518 KV200** | Pioneer VTOL(3.2 m, 24.9 kg) 리프트 ×4 | 200 / **12S** | 2278 카본 | **423 g** | Ø72.8×42.4 mm | M4×8 4개 (볼트 원 지름 미기재 [확인 필요]) | 14700 g / 4195 W / 87 A | MFE 12S 100A | **불가(12S)** | [카탈로그]; https://www.uavmodel.com/products/makeflyeasy-pioneer-vtol-rotary-wing-motor-6518-kv200 |
| **6525 KV180** | Pioneer VTOL 순항(전진) ×1 | 180 / **12S** | APC 2113E | **563 g** | Ø72.8×50.4 mm | M4×8 4개 (볼트 원 지름 미기재 [확인 필요]) | 11900 g / 4113 W / 85 A | MFE 12S 160A | **불가(12S)** | [카탈로그]; https://www.uavmodel.com/products/makeflyeasy-pioneer-cruise-motor-6525-kv180 |

참고: 이름이 50·60번대는 아니지만 6S용이면서 M5015에 가까운 출력을 내는 MFE 순항 모터

| 모델 | 기체 · 역할 | KV / 셀 | 프롭 | 무게 | 크기 | 볼트 | 최대 추력 / 출력 | ESC | 6S 적합 | 출처 |
|---|---|---|---|---|---|---|---|---|---|---|
| 4120 KV430 (각인 "X4120") | Striver mini VTOL 순항 | 430 / **6S** | APC 1612E | 307 g | Ø50×47.5 mm | M4 Ø30 ×4 | 5800 g / 2425 W / 79 A | MFE 6S 100A | **가능** | [카탈로그]; https://insightfpv.com/products/high-efficiency-motor-for-drones-striver-mini-cruise-motor-4120-kv430 |
| 3520 KV500 | Hero(逆行者) 순항, Fighter 손던지기형 | 500 / **6S** | APC 1510E | 207 g | [확인 필요] | [확인 필요] | 5400 g / 1750 W / 70 A | MFE 6S 100A | **가능** | [카탈로그]; https://www.uavmodel.com/products/makeflyeasy-3520-kv500-brushless-motor-uav |

## 3. 6S 계통과 맞는가
- 12S 모터를 6S에서 돌리면 전압이 절반이므로 회전수도 약 절반이 된다. 같은 프롭이면 추력은 약 1/4, 출력은 약 1/8로 줄어든다(프롭 이론 T∝n², P∝n³, 추정).
- 5120S KV190을 6S로 돌리면 부하 회전수는 약 190 × 22.2 V × 0.85 ≈ **3600 rpm**이다(추정). 우리 푸셔 프롭 상한은 약 12″다(`pusher_layout.md` 5.3). 12×10 프롭을 3600 rpm으로 돌리면 정추력은 약 4~5 N이고, 피치 속도는 약 15 m/s다(Staples 식, 추정). 그러면 15 m/s에서 추력이 거의 0이 된다. 천이와 순항에 필요한 "15 m/s에서 약 16 N"을 채우지 못하므로 **실용성이 없다.**
- 6518과 6525는 6S든 12S든 이 기체(약 5 kg, 푸셔 프롭 12″ 이하)에 비해 무게(423~563 g)와 지름(Ø72.8)이 지나치게 크다(추정).
- 선택지(결정 필요, DECISIONS 대상):
  - (a) 보유한 12S 전진 모터를 쓰려면 전진 계통만 12S 배터리와 12S ESC로 따로 꾸린다. 배터리 두 종류를 운용해야 하고 무게와 배선이 늘어난다.
  - (b) 6S용 전진 모터를 새로 산다(예: `pusher_layout.md`의 KV 계산을 6S 기준으로 다시 해서 KV를 약 2배로 고른다).
  - (c) 리프트까지 12S로 통일한다. 이 경우 MN501-S 360KV는 6S용이므로 교체해야 한다(추정).

## 4. 사용자 모터를 가려내는 빠른 방법 3가지
1. **윗면 각인을 본다.** "X5120S KV190"이면 Fighter 순항 모터다. "5020 KV200"이면 그 이전 모델이다. "6518"이나 "6525"면 Pioneer용이다. "M5015 / M5015 S"는 리프트 모터라서 후보가 아니다. 각인 사진은 위 uavmodel 5120S 페이지에 있다.
2. **지름과 높이를 캘리퍼로 잰다.**
   - 지름 약 56 mm, 높이 약 43.5 mm → 5120S
   - 지름 약 56 mm, 높이 약 32.5 mm → 5015 계열(리프트)
   - 지름 약 73 mm → 6518(높이 42.4 mm) 또는 6525(높이 50.4 mm)
3. **무게와 바닥 볼트를 확인한다.**
   - 무게: 약 210~221 g이면 5015, 약 324 g이면 5120S, 약 423 g이면 6518, 약 563 g이면 6525다.
   - 바닥 볼트: 마주 보는 두 구멍 중심 사이 거리를 잰다. 약 30 mm에 **M4** 나사가 맞으면 5120S다(M3이면 5015 KV160).
   - 함께 받은 ESC에 "12S 60A"(85 g)라고 적혀 있으면 Fighter 순항 계통이다.

## 5. Fighter VTOL 동력 구성 ("13 kg" 발언의 배경)
기체: Fighter VTOL(奋斗者VTOL), 날개폭 2430 mm, MTOW 13.5 kg(판매처에 따라 11.5 kg, 노션 기록은 13.1 kg). 출처: https://en.makeflyeasy.com/index.php/fighter-vtol/

| 역할 | 현행(카탈로그, 3DXR PNP) | 이전 구성(Unmanned Tech PNP) | 2020년 초기형(ArduPilot 포럼) |
|---|---|---|---|
| 리프트 ×4 | M5015S KV220, 12S, 1862 카본, MFE 12S 40A | 5015 KV160, 20″ 카본, 12S 40A | 5015 170KV, 20×7 |
| 전진 ×1 | **5120S KV190**, 12S, APC 1912E, MFE 12S 60A | 200KV(= 5020 KV200으로 추정), APC 전진 프롭 | 5015 210KV, APC 20×13 |

출처: [카탈로그]; https://www.3dxr.co.uk/fixed-wing-c27/fixed-wing-kits-c105/make-fly-easy-mfe-fighter-2430mm-wingspan-vtol-p4609 ; https://www.unmannedtechshop.co.uk/products/mfe-fighter-vtol-pnp-2430mm ; https://discuss.ardupilot.org/t/fighter-vtol-4-1-fixed-wing/56258?page=2

앞서 나온 "13 kg"은 이 Fighter VTOL의 이륙중량에서 나온 숫자다. 우리 기체(약 5 kg)의 목표값이 아니다. Fighter 계통은 리프트와 전진 모두 12S다.

## 6. 남은 확인 사항
- [확인 필요] 사용자 전진 모터의 각인, 무게, 볼트 간격(4장 방법으로 실측)
- [확인 필요] 리프트 모터가 MN501-S 360KV 6S라는 정보(이번 작업 지시에서 받은 값)
- [확인 필요] 5020 KV200의 무게, 크기, 볼트 패턴. 6518과 6525의 볼트 원 지름
- 실측하기 전에는 이 값들을 CAD 모터 마운트에 쓰지 않는다.
