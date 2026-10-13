# MakeFlyEasy M5015 리프트 모터 · MFE 12S 40A ESC 사양 조사 (2026-10-04)

용도: REQUIREMENTS "리프트 모터 = 사용자 보유 MakeFlyEasy M5015 ×4"의 무게·치수·체결·전압·프롭 값을 확인하고, Ø25 또는 Ø20 붐용 구매 마운트를 고를 때 필요한 볼트 원 지름을 정한다.
표기 규칙: 출처 URL이 붙은 값은 제조사나 판매처에 적힌 값이다. **추정**이라고 쓴 값은 사진 측정이나 계산으로 낸 값이다. 실측 전에는 CAD 기준값으로 쓰지 않는다.
사용자 확인 사항(CHANGE_REQUESTS, 2026-10-04): 보유 리프트 모터는 **M5015 KV160**이다.

---

## 0. 결론 요약
| 항목 | 값 | 확실도 |
|---|---|---|
| 모델 계열 | MFE **M5015 (S 없음) KV160**(= 일부 문서의 "KV170"), **M5015 S KV220** 두 종류 | 제조사 문서 |
| 외형 | Ø56 × 32.5 mm (KV220 공식 값). KV160도 같은 외형으로 보임 | KV220은 공식 값, KV160은 **추정** |
| 무게 | 221 g (KV220 공식). KV160 공식 값은 못 찾음. 약 220 g로 봄 | KV160은 **추정** |
| 전압 | 12S LiPo (정격 44.4 V) | 제조사 |
| 권장 프롭 | MFE 1862 탄소 프롭(18×6.2", 허브 구멍 간격 12 mm, 중심 구멍 4 mm, 39 g) | 제조사 |
| 최대 추력·전류·출력 (KV220, 12S, 1862) | 7600 g / 36 A / 1740 W | 제조사 |
| **모터 바닥 마운트 볼트 원** | **약 Ø30 mm, M3 4개(정사각 배치, 한 변 약 21 mm)** | **추정**(제품 사진 2장 측정, ±1.5 mm). 구매 전 실측 필요 |
| 프롭 쪽(윗면) 구멍 | 8개 구멍 + 중앙 핀. 프롭 허브 12 mm 간격과 맞는 Ø12 패턴으로 보임 | **추정** |
| ESC | MFE 12S 40A(ESC 1240): 40 A 연속 / 60 A 10 s, 12S, 53 g, 63×43×13.6 mm, BEC 없음 | 제조사 |
| Ø25 붐 구매 마운트 | 볼트 원 25~45 mm 또는 19~32 mm를 받는 제품이면 Ø30을 수용 | 판매처 |
| Ø20 붐 구매 마운트 | RJX 20 mm형은 19~30 mm. Ø30이 범위 **끝**에 걸림 → 실측 Ø30.5 이상이면 맞지 않음 | 판매처 + **추정** |

**권고**: 사용자가 모터를 가지고 있으므로 **캘리퍼로 바닥 대각 구멍 중심 간 거리(= 볼트 원 지름)와 나사 규격(M3/M4)을 직접 재고 나서** 마운트를 산다. 사진 측정값(약 Ø30)이 맞으면 Ø25 붐용 마운트(25~45 mm 범위)가 여유가 가장 크다.

---

## 1. 모델과 KV 종류
| 표기 | 내용 | 출처 |
|---|---|---|
| M5015 **S** KV220 | 모터 윗면 각인 "M5015 S / KV220 MADE IN CHINA". MFE Fighter VTOL의 리프트 모터. SKU MFE5015KV22, 판매가 US$106.30 | https://www.uavmodel.com/products/makeflyeasy-aerial-survey-high-efficiency-motor-struggler-vtol-rotor-motor-5015s-kv220 |
| M5015 KV160 | 모터 윗면 각인 "M5015 / KV160 MADE IN CHINA"(제품 사진). 판매가 US$110 | https://insightfpv.com/products/5015-kv160-brushless-motor |
| M5015 KV170 | AliExpress 판매명 "5015 kv170 Brushless Motor UAV Customize Waterproof and Dustproof" | https://www.aliexpress.com/i/10000248221605.html |
| KV160 ↔ KV170 표기 차이 | 같은 ESC를 두고 영문 제품 페이지는 "MFE 5015 KV160", 중·영문 기술 문서는 "MFE 5015 KV170"이라고 적음. 같은 모터를 다르게 부르는 것으로 보임(**추정**) | https://en.makeflyeasy.com/index.php/mfe-12s-40a-esc/ , https://doc.makeflyeasy.com/Power/ESC1240.md |
| Fighter 키트 구성 | "4x MFE 5015 S - KV220 Lift Motors", "4x MFE custom 12S 40A ESC to fit in lift motor mounts", "2x Pairs of 1862 Propellers" | https://www.3dxr.co.uk/fixed-wing-c27/fixed-wing-kits-c105/make-fly-easy-mfe-fighter-2430mm-wingspan-vtol-p4609 |
| 다른 판매처 구성 | "4x Custom MFE 160kv Lift Motors & 12S ESCs", "2x Pairs of 20-inch Carbon Fibre VTOL Propellers" | https://www.unmannedtechshop.co.uk/products/mfe-fighter-vtol-pnp-2430mm |

정리: S가 붙은 KV220이 현행 Fighter의 리프트 모터다. KV160(170)은 S가 없는 판이며 MFE 12S 40A ESC의 기준 모터다. 사용자가 가진 모터는 KV160이다.

## 2. 공식 사양 (MFE 2026 제품 카탈로그 · Fighter VTOL PNP 설명서)
출처 A: MFE 2026 제품 카탈로그 15~18쪽. http://fw.makeflyeasy.com/MFE%20Product%20Brochure/MFE%202026%20%E4%BA%A7%E5%93%81%E6%89%8B%E5%86%8C%20.pdf
출처 B: Fighter VTOL PNP 설명서 13쪽 "动力部件". http://fw.makeflyeasy.com/Fighter/ (파일명 "奋斗者垂起PNP用户手册(User manual for fighterVTOL PNP) .pdf")

| 항목 | M5015S KV220 | 출처 |
|---|---|---|
| KV | 220 | A |
| 사용 전압 | Li-Po 12S (정격 44.4 V) | A, B |
| 모터 무게 | 221 g | A, B |
| 크기 | 56 × 32.5 mm (지름 × 높이) | B |
| 최대 출력 | 1740 W (B: "약 1.74 kW") | A, B |
| 운용 출력 | 약 0.37 kW | B |
| 최대 추력 | 7600 g | A |
| 최대 전류 | 36 A | A |
| 짝 ESC | MFE 1240 (12S 40A) | A |
| 짝 프롭 | 1862 탄소 프롭 | A |
| 적용 기체 | Fighter VTOL 리프트(MTOW < 13.5 kg) | A |

**KV160(170)의 공식 무게·추력표는 찾지 못했다.** 카탈로그에는 KV220만 실려 있다. 외형 사진(아래 3절)으로 보면 KV160도 같은 Ø56 몸체다. 무게는 약 220 g으로 본다(**추정**).

참고(같은 표의 다른 MFE 모터, 비교용): M4112 KV460 6S 177 g, 최대 4100 g, 1550 프롭. 6518 KV200 12S 423 g, 최대 14700 g, 2278 프롭. 5120S KV190 12S 324 g, 최대 7400 g, APC 1912E. 출처 A.

### 2.1 MFE 1862 프롭 (짝 프롭)
| 항목 | 값 | 출처 |
|---|---|---|
| 지름 | 18 in (457 mm) | A, B |
| 허브 구멍 간격 | 12 mm | A |
| 중심 구멍 지름 | 4 mm | A |
| 무게 | 39 g | A, B |
| 재질 | 탄소 복합, 동적 밸런싱 완료 | A |

→ 모터 윗면 프롭 체결 패턴은 **Ø12 mm, 중앙 Ø4 위치 핀**으로 본다(**추정**). 같은 제조사 프롭과 맞물리는 구조이기 때문이다. 우리 기체는 프롭 15"로 제한되므로 15" 프롭을 살 때 허브 구멍 간격 12 mm와 중심 4 mm를 맞춘다. 맞는 프롭이 없으면 어댑터가 필요하다.

## 3. 사진 측정 (공식 도면이 없어서)
공식 치수 도면, 마운트 볼트 패턴, 축 지름은 어느 판매처에도 텍스트로 나오지 않는다(uavmodel, insightfpv, 3dxr, uasfactory, AliExpress 모두 사진만 있음). 그래서 판매처 정면 사진에서 비율로 쟀다.

| 측정 | 방법 | 결과 (**추정**) |
|---|---|---|
| 바닥 마운트 구멍 | 바닥 사진 2장(uavmodel KV220 사진 4번, insightfpv KV160 사진 5번). 모터 외경(공식 56 mm)을 기준으로 대각 구멍 중심 간 거리를 잼. 사진 1: 168 px / 311 px × 56 = 30.2 mm, 사진 2: 485 px / 888 px × 56 = 30.6 mm | **볼트 원 약 Ø30 mm (±1.5)**, 구멍 4개, 정사각 배치(한 변 약 21.4 mm). 구멍 크기로 보아 **M3**. 바닥에는 이 밖에 원호 모양 환기 슬롯 4개가 있음 |
| 바닥 Ø25 가능성 | Ø25라면 사진 2에서 대각 거리가 약 397 px여야 하는데 485 px로 쟀다 | **Ø25는 아님**(MAD 5015의 Ø25 M3와 다름) |
| 길이/지름 | 옆면 사진(uavmodel 3번): 몸체 길이 190 px / 지름 311 px = 0.61 → 56 × 0.61 ≈ 34 mm | 공식 32.5 mm와 비슷함(사진 오차) |
| 바닥 축 돌출 | 옆면 사진에서 바닥 쪽 돌출 약 21 px → 약 4 mm | **추정**. 마운트 중앙에 지름 ≥ 10 mm 구멍(베어링·축 끝 여유)이 있어야 함 |
| 모터선 | 사진에서 피복 인쇄 "16AWG"가 보임, 3가닥 | **추정**(사진). ESC 모터선도 16AWG(아래 4절) |

사진 URL:
- KV220 바닥: https://cdn.shopify.com/s/files/1/0504/9014/6970/files/4_fca4cba9-7987-42f7-8d59-7894d38ac41f.jpg
- KV220 옆면: https://cdn.shopify.com/s/files/1/0504/9014/6970/files/1_2cf6e497-8550-4ebf-82f5-28b08e4bce86.jpg (윗면), 같은 상품의 3번 사진(옆면)
- KV160 바닥: https://cdn.shopify.com/s/files/1/0482/8528/6567/products/main-05_8e8e9505-fb96-44be-b5bb-a1d617cffcba.jpg

비교: 같은 5015 크기인 MAD 5015 IPE V3.0은 공식 값이 "D:56 × 36.3 mm, 축 Ø6, 모터 마운트 D:25 M3×4, 프롭 마운트 D:12 / D:15 M3×4, 220~230 g"이다(https://mad-motor.com/products/mad-components-5015-ipe-v3). MFE M5015는 외경은 같지만 **바닥 패턴이 MAD보다 큰 것으로 보인다**. MAD 기준 마운트를 그대로 사면 안 된다.

## 4. MFE 12S 40A ESC (MFE ESC 1240)
| 항목 | 값 | 출처 |
|---|---|---|
| 셀 수 | 12S LiPo | https://en.makeflyeasy.com/index.php/mfe-12s-40a-esc/ |
| 전류 | 40 A 연속 / 60 A 순간(10 s) (방열이 좋을 때) | 같은 곳, ESC 설명서 V2.0 |
| BEC | 없음 | ESC 설명서 V2.0: http://fw.makeflyeasy.com/Brushless_ESC/ |
| 무게 | 53 g | 공식 페이지, 카탈로그 A |
| 모듈 크기 | 63 × 43 × 13.6 mm | ESC 설명서 V2.0 |
| 전원선 | 16AWG 55 cm | 공식 페이지 |
| 모터선 | 16AWG 10 cm | 공식 페이지 |
| 신호선 | 30코어 흑백 꼬임선 55 cm | 공식 페이지 |
| 커넥터 | 3.5 mm 바나나 암, 압착 단자 0T2.5-4 | 공식 페이지 |
| 스로틀 | 출고 시 JR 기준 1100~1900 µs, 중립 1500 µs. 처음 쓸 때 스로틀 범위 보정 필요 | https://doc.makeflyeasy.com/Power/ESC1240.md |
| 짝 모터 | "MFE 5015 KV160(문서에 따라 KV170) 모터의 내부 저항과 인덕턴스에 맞춰 최적화. 다른 모터는 기동 걸림·대전류 구속·소손 위험" | 공식 페이지, https://rcdrone.top/products/mfe-12s-40a-esc |
| 짝 프롭 | 1862 탄소 프롭 | 카탈로그 A |
| 장착 | 붐 안으로 선을 넣고 ESC를 Fighter 알루미늄 모터 마운트 안의 ESC 칸에 넣은 뒤 방열 실리콘 패드를 대고 덮개 나사를 조임 | https://doc.makeflyeasy.com/Power/ESC1240.md |
| 가격 | US$68~79 | https://www.uavmodel.com/products/makeflyeasy-12s-40a-high-voltage-esc-fighter-vtol-factory-customized-aerial-survey-vtol-multi-rotor , https://rcdrone.top/products/mfe-12s-40a-esc |
| 펌웨어·DShot | 공개 정보 없음. 설명서에는 PWM 스로틀 보정 절차만 있음 | — |

참고: Fighter의 날개 리프트 모터 마운트는 "알루미늄 합금 CNC, 최대 Ø60 mm 모터, ESC 칸 63×43×13 mm"이고, 붐은 "25 mm 카본 사각관"이다(https://rcdrone.top/products/makeflyeasy-fighter-2430mm-mfe-fighter-vtol). ESC 크기(63×43×13.6)가 이 칸에 맞춰져 있다. MFE 순정 모터 마운트는 **사각 25 mm** 붐용이므로 우리 원형 붐에는 그대로 쓸 수 없다(**추정**, 단품 판매 여부 미확인).

## 5. 우리 기체 조건에서의 의미 (계산 = 추정)
- KV160 × 12S: 무부하 회전수는 160 × 44.4 V ≈ 7100 rpm(만충 50.4 V일 때 약 8060 rpm)이다. 부하가 걸리면 KV·V의 0.80~0.85배로 본다(같은 폴더 `prop_thrust_rpm_data.md`의 T-Motor 실측 비율) → **약 5700~6400 rpm**(**추정**).
- 15" 프롭(REQUIREMENTS의 프롭 제한), C_T ≈ 0.07(같은 파일의 MN501-S P15×5 실측에서 역산), ρ = 1.225 kg/m³로 계산하면 **모터당 최대 약 1.7~2.1 kgf, 4개 합계 약 6.8~8.4 kgf**다(**추정**). 18" 1862 프롭이라면 같은 rpm에서 약 2.4~3.0 kgf가 된다(**추정**).
- 즉 KV160 모터는 18~20" 프롭에 맞춰진 저KV 모터다. 15" 프롭을 달면 회전수가 모자라 모터 성능을 다 쓰지 못한다. 최대추력 3.25 kgf/모터라는 기존 기본값은 15"에서는 낙관적일 수 있다. 확인 방법은 추력대 실측이다. 이 판단은 rev3에서 `computeDesign` 담당(integrator)이 검토해야 한다.
- 전류: KV220 + 1862의 최대가 36 A다. KV160 + 15"는 그보다 훨씬 작을 것이다. 40 A ESC는 여유가 있다(**추정**).
- ESC 크기 63×43×13.6 mm는 원형 Ø20 붐 안에 들어가지 않는다. 마운트 밑이나 붐 겉에 따로 고정해야 한다. 붐 안에 넣는 구조를 쓰려면 Ø25 붐도 내부 지름이 부족하다(**추정**, 판단 근거: 폭 43 mm > 붐 지름).

## 6. 구매형 리프트 모터 마운트 고르기 (Ø25 / Ø20 원형 붐)
필요 조건: **M3 ×4, 볼트 원 약 Ø30(실측 확인)**, 모터 외경 56 mm, 바닥 중앙 축 끝 여유 구멍 ≥ Ø10 mm(**추정**), ESC는 따로 둠.

| 제품 | 붐 | 지원 볼트 원 | 무게 | 가격 | M5015(Ø30 추정)와 맞는지 | 출처 |
|---|---|---|---|---|---|---|
| RJX 알루미늄 모터 시트 25 mm | Ø25 | 25~45 mm, 모터 외경 < 71 mm | 73.65 g | US$41.99 | **맞음**(범위 가운데) | https://www.rjxhobby.com/index.php?route=product%2Fproduct&product_id=1467 |
| RJX 알루미늄 모터 시트 20 mm | Ø20 | 19~30 mm, 모터 외경 < 71 mm | 55.07 g | US$41.99 | **경계**. Ø30.0 이하일 때만 맞음 | 같은 곳 |
| uavrc CNC 모터 마운트 D25 | Ø25 | M3 19~32 mm, M4 25 mm, 모터 28~65 mm | 27.9 g (+ 모터판 8.8 g) | €24.80 | **맞음** | https://uavrc.com/CNC-Parts-Drones-Motor-Mount-Dual-U8-U10-Round-Tube-25mm-Multicopters-Multirotors |
| RJX 25/30/35 mm 모터 시트 | Ø25 | 25~40 mm, 모터 외경 < 80 mm | 70.75 g | US$54.99 | **맞음** | https://www.rjxhobby.com/rjx-1pcs-25-30-35mm-motor-mount-seat-for-uav-hexacopter-multicopter-agricultural-drone |
| RJX 알루미늄+카본 클램프 20/22/25 | Ø20/22/25 | 볼트 원 표기 없음(M3×8 4개 동봉) | 33.8 g(20) / 37.7 g(25) | US$14.99 | 확인 필요 | https://www.rjxhobby.com/rjx-1pcs-20mm-22mm-25mm-carbon-tube-metal-aluminium-alloy-motor-mount-seat-for-diy-quadcopter-frame-kit-parts-accessories |
| 카본판 + 튜브 클램프 세트 (12~30 mm) | Ø20/Ø25 | 표기가 판매처마다 다름(예: 클램프 구멍 간격 31 mm) | 약 17~35 g/세트 | Amazon | 판의 구멍을 확인해야 함 | https://www.amazon.com/Carbon-Fiber-Clamp-Motor-Multi-axis/dp/B0DP2QPY7K |

**정리**
1. **Ø25 붐이면** 볼트 원 25~45 mm(RJX) 또는 19~32 mm(uavrc) 범위의 제품이 M5015의 Ø30(추정)을 여유 있게 받는다. 가장 안전한 선택이다.
2. **Ø20 붐이면** 흔한 20 mm 마운트(19~30 mm)가 Ø30 경계에 걸린다. 실측이 Ø30 이하면 쓸 수 있다. 넘으면 Ø25 마운트에 축소 슬리브를 끼우거나 구멍을 새로 뚫은 카본판을 써야 한다(**추정**).
3. 구매 사양서에는 "M3 ×4, 볼트 원 Ø30(실측값으로 교체), 모터 Ø56, 붐 Ø25(또는 Ø20) 원형"이라고 적는다.

## 7. 못 찾은 것 · 다음 할 일
- KV160(170) 공식 무게, 추력표, 축 지름, 바닥 패턴 도면: 판매처 설명이 이미지뿐이고 MFE 문서·Gitee 공개 도면(https://gitee.com/makeflyeasy/MFE_ArduPlane/tree/main/Fighter)에도 리프트 모터 마운트 도면은 없다. 문의처는 makeflyeasy@qq.com, sales@uavmodel.com.
- bilibili Fighter 조립 영상 "电机电调安装"(https://www.bilibili.com/video/BV11pZcYFEe6)에서 모터 마운트 볼트를 볼 수 있다. 영상이라 이번 조사에서 수치를 읽지는 못했다.
- ArduPilot 포럼의 Fighter 빌드 글은 리프트에 MIAT 5015 170KV를 썼다(https://discuss.ardupilot.org/t/duanes-fighter-vtol-4-1-build-questions-and-notes/72711). MIAT가 MFE의 OEM이라는 근거는 없다. 사양을 서로 대신 쓰지 않는다.
- **사용자 실측 요청(우선순위 높음)**: (1) 바닥 대각 구멍 중심 간 거리, (2) 나사 규격과 나사 깊이, (3) 바닥 축 돌출 길이와 지름, (4) 모터 1개 무게, (5) 윗면 프롭 구멍 간격. 측정이 끝나면 이 문서의 **추정** 값을 바꾼다.
