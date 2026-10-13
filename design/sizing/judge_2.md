# 판정 2 — 크기 확정 (관점: 성능·여유)

작성 2026-10-05 · 판정 담당 2. 파일은 이 문서만 썼다. 계산기, CAD, RANGE 결과는 고치지 않았다.
근거는 `design/sizing/range_final.csv`(RANGE.md 의 1632 점 격자)의 행과 참고 기체 자료(`vtol_docs/vtol_dataset.json` 와 아래 URL)다.
**모든 성능 숫자는 계산 추정이다.** 측정값은 없다. 참고 기체 비율(익면하중, 원판 하중 등)은 공개 제원으로 내가 직접 계산했다.

## 0. 판정

| 항목 | 값 |
|---|---|
| 날개폭 b | **2050 mm** |
| 시위 c | **235 mm** (직사각, 면적 48.2 dm², AR 8.72) |
| 배터리 | **6S 7000 mAh 25C 하나** (Tattu, 870 g, 155 Wh) |
| 리프트 / 푸셔 | MN501-S 360KV ×4 + 18″ / AT3520 KV550 + APC 12×10E |
| 닫힘 무게 (출력물 1.93 kg 관문 시나리오) | 6.80 kg (출력물 2.19 kg 계산기 시나리오: 7.10 kg) |
| T/W 22.2 V / 21 V / 부하 19 V 추정 | 2.34 / 2.12 / 1.87 (계산기 시나리오: 2.24 / 2.03 / 1.79) |
| 호버 스로틀 | 0.43 (계산기 시나리오 0.45) |
| 비행거리 / 전체 시간 | **19.0 km / 19.6 분** (계산기 시나리오 17.5 km / 17.9 분) |

조건: 바깥 스파는 계산기가 고른 최소 튜브보다 **한 단계 위로 고정**한다(아래 3장). 18″ 간격(ρ 0.356 ≤ 0.36)은 형상 담당이 실제 dz 로 다시 잰다.

## 1. 날개폭 후보 비교 (RANGE 격자, 기준 S: 22.2 V·21 V T/W ≥ 2.0)

출력물 시나리오별로 통과하는 가장 좋은 점이다. "–" 는 통과점이 없다는 뜻이다.

| b / 리프트 프롭 | 1.5 kg (light) | 1.93 kg (gate) | 2.19 kg (calc) | 비고 |
|---|---|---|---|---|
| 1950 / 17″ | 24.0 km (7000) | – | – | 17″ 원판 하중 때문에 무게가 조금만 늘어도 T/W 탈락 |
| 2000 / 17″ | 23.6 km (7000) | – (7000: 21 V 2.04, 부하 1.85 탈락) | – (21 V 1.95) | |
| **2050 / 18″** | 31.7 km (10000) | 21.9 km (8000) · **19.0 km (7000)** | **17.5 km (7000)** | **세 시나리오 모두 통과하는 유일한 폭** |
| 2100 / 18″ | 21.6 km (8000) | – (7000: 7.30 kg, 21 V 1.97) | – (7.70 kg, 21 V 1.87) | 구조 규격이 올라가 약 +0.4~0.5 kg |
| 2150 / 18″ | 18.4 km (7000) | – | – | |

- 현실적인 출력물 무게는 2.0~2.1 kg 다(`design/research/rev3_prep/mass_closure.md`, 전부 PLA 환산 후 경량화, 추정). 그러면 gate~calc 사이다. **이 범위에서 통과하는 폭은 2050 하나뿐이다.**
- 2000 과 2100 은 크기를 "안전하게" 바꾸는 대안이 되지 못한다. 2000 은 17″ 로 내려가 T/W 가 깨진다. 2100 은 붐·스파가 무거워져 T/W 가 깨진다.

## 2. 참고 기체 분포 안에서의 위치 (gate · 7000 · 6.80 kg 기준)

참고군은 MTOW 4.5~8.5 kg 쿼드플레인이다. 출처는 4장에 있다.

| 지표 | 본 설계 | 참고군 값 | 위치 |
|---|---|---|---|
| 익면하중 g/dm² | **141** | Loong 170 90 · Striver Mini 120 · 포럼 2 m 125 · Hero 132 · Cobra 163 · FM-T2 173 | 가운데 |
| AR | **8.7** | Loong 170 5.8 · Striver Mini 7.5 · 포럼 2 m 7.7 · Hero 9.0 · Cobra 10.8 · FM-T2 13.7 | 가운데 (Mugin 8.9~13.1 의 아래쪽) |
| MTOW/폭 kg/m | **3.32** | Cobra 2.97 · KEVA 3.14 · Hero 3.21 · FM-T2 3.27 · Striver Mini 3.38 · 포럼 2 m 3.5 · Loong 2160 3.70 | 가운데 |
| 붐 간격/폭 ρ | **0.356** | Mugin GV400 0.30 · EV350 0.29 · GV293 0.32 · KEVA 0.31 · FM-T2 0.31 · BS260 0.33 · Hero 0.35 · Loong 170 0.35 · Striver Mini 0.35 | **위쪽 끝** (MFE 와 같은 값) |
| 리프트 프롭 지름/폭 | **0.223** (18″) | Cobra 0.15 · FM-T2 0.17 · VT5 0.17 · BS260 0.16 · Hero 0.18 · DA-VTOL-E 0.19 · Loong 170 0.20 | **분포 밖 (가장 큼)** |
| 원판 하중 kg/m² | **10.4** | Loong 170 9.8 · FM-T2 14.5 · Hero 15.4 · Cobra 20.5 · BS260 25 | 낮은 쪽 (호버 효율·T/W 에 유리) |
| 배터리 무게 비율 | **13 %** (870 g) | Striver Mini·KEVA 약 38~39 % (6S 22000, 약 2.6~2.8 kg, 추정) | **분포 밖 (가장 작음)** |
| 체공 시간 | **19.6 분** | 동급 80~136 분 (KEVA 80, Loong 170 100, Hero 136, Cobra 120) | **분포 밖 (가장 짧음)** |

해석
- 날개 크기(익면하중, AR, MTOW/폭)는 동급 상용기와 출력 기체의 가운데에 있다. **b 2050 / c 235 는 "참고 기체 기준"으로 정상적인 크기다.**
- 벗어나는 것은 크기가 아니라 두 가지다. ① 18″ 프롭이 폭에 비해 크다(그래서 붐 간격 여유 8 mm 가 생긴다). ② 출력물이 무거워 배터리 몫이 13 % 뿐이다(그래서 체공이 짧다). 날개폭을 바꿔서는 둘 다 풀리지 않는다.
- Mugin 은 가장 작은 GV293 도 MTOW 23 kg, 풀 카본이다. 그래서 형상 비율(ρ 0.29~0.32, ∩ 꼬리, 푸셔)만 참고했다. 크기를 축소해 쓰지 않았다.

## 3. 여유 점검 (관점: 성능·여유)

| 여유 | gate · 7000 | calc · 7000 | gate · 8000 (비교) | 기준 |
|---|---|---|---|---|
| 21 V T/W | 2.12 (+6 %) | 2.03 (+1.5 %) | 2.03 (+1.5 %) | ≥ 2.0 |
| 부하 19 V T/W (추정) | 1.87 | 1.79 | 1.79 | (참고) |
| 호버 스로틀 | 0.43 | 0.45 | 0.45 | ArduPilot 정상 0.3~0.6 |
| 방전율 | 20.9 / 25 C | 20.9 / 25 C | 18.3 / 25 C | ≤ 정격 |
| 실속 | 13.45 m/s | 13.74 | 13.74 | ≤ 15 |
| 천이 가속 | 1.94 m/s² | 1.79 | 1.80 | ≥ 1 |
| 바깥 / 중앙 스파 | **1.02** / 1.13 | 1.31 / 1.08 | 1.31 / 1.08 | ≥ 1 |
| 붐 / 진동 | 2.05 / 1.82 | 2.03 / 1.86 | 2.03 / 1.86 | ≥ 1 |
| 붐 간격 ρ | 0.356 (한계까지 약 8 mm) | 같음 | 같음 | ≤ 0.36 |

1. **팩을 7000 으로 고른 이유.** 8000 은 gate 에서 21 V T/W 가 2.03 이다. 출력물이 1.93 kg 보다 조금만 무거워도 탈락한다(calc 8000 은 1.96 으로 탈락). 7000 은 gate 에서 +6 % 여유가 있고 calc(2.19 kg)에서도 통과한다. 팩이 870 g 으로 가볍고 Wh/kg 이 179 로 8000(153)보다 높다. 거리 손실은 21.9 → 19.0 km(−13 %)다. 출력물을 저울로 재기 전에 고르는 팩으로는 가장 안전하다.
2. **바깥 스파.** gate · 7000 에서 1.02 다. 같은 폭의 calc 점에서는 계산기가 한 단계 위 튜브를 골라 1.31 이다. 탄소 무게 차이는 약 +11 g 이다(993 → 1004 g). 출력 기체 사례에서 스파 구멍 둘레 리브 균열이 알려진 파손 형태이므로, **처음부터 한 단계 위 튜브로 고정**한다. 이 변경은 공용 파일(computeDesign) 소관이므로 통합 담당에게 요청한다.
3. **18″ 간격 8 mm.** `design/shape/gather_clearance.md` 58줄에 따르면 리프트 모터를 10 mm 높이면 붐 반간격 요구가 약 9 mm 준다(추정). 즉 실제 dz 를 다시 쟀을 때 모자라면 모터 받침 높이로 메울 수 있다. 날개폭을 바꿀 이유는 아니다. ρ 0.356 은 MFE Striver Mini(0.354)와 Hero(0.346)와 같은 수준이라 형상으로도 이상치가 아니다.
4. **시위 235 vs 240.** 같은 팩에서 거리 차이는 0.3 km 이하, 실속 차이는 약 0.1 m/s 다. 240 은 합친 중앙 조각이 출력 한계 240 에 딱 맞아 여유가 0 이다. 235 는 5 mm 여유가 있고 출력물이 약 25 g 가볍다. 그래서 235 다.

## 4. 내 판단을 바꿀 조건

| 조건 | 바뀌는 것 |
|---|---|
| 출력물을 재서 ≤ 1.9 kg | 팩 8000 (21.9 km). ≤ 1.6 kg 이면 10000 (31.7 km). 이때 바깥 스파 한 단계 위 고정은 유지 |
| 출력물 > 2.25 kg | 기준 S 에서 통과점 없음 → 경량화, 아니면 R1 기준 완화를 CHANGE_REQUESTS 로 |
| 실제 dz 로 ρ > 0.36 이고 모터 받침 +10 mm 도 불가 | 2050 에서 ρ 상한을 약 0.37 로 올릴지 사용자에게 묻는다. 2100 은 gate 에서 T/W 탈락이므로 대안이 아니다 |
| MN501-S + 18″ 정지 추력 측정이 표보다 3 % 넘게 낮음 | 7000 도 calc 에서 탈락 → 출력물 관문을 1.8 kg 아래로 강제 |
| 사용자가 R1(21 V ≥ 1.67)을 고름 | 같은 기체에 12000 15C (gate 34.8 km). 크기는 그대로 |
| 항력 × 1.3 (출력 표면·이음매) | 거리만 약 −20 % (19.0 → 약 15 km, 추정). 크기 판단은 그대로 |

## 5. 출처

- 계산: `design/sizing/RANGE.md`, `design/sizing/range_final.csv` (행: light/gate/calc × b 1950~2150 × 시위 235·240 × 6000~10000)
- 형상 간격: `design/shape/SHAPE.md` R-B1, `design/shape/gather_clearance.md` 14·33·58줄
- 출력물 무게: `design/research/rev3_prep/mass_closure.md`
- 팩: Tattu 6S 7000 25C https://genstattu.com/tattu-7000mah-6s1p-25c-22-2v-lipo-battery-pack-with-xt60-plug.html · 8000 https://www.getfpv.com/tattu-8000mah-6s-25c-lipo-battery.html
- 호버 스로틀 범위: https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html
- 참고 기체 (`vtol_docs/vtol_dataset.json` 및)
  - MFE Striver Mini https://ardupilot.org/plane/docs/common-makeflyeasy-striver-mini-vtol.html
  - MFE Hero https://rcdrone.top/products/makeflyeasy-hero-vtol-fix-wing-aircraft
  - Foxtech Loong 2160 https://docs.px4.io/main/en/frames_vtol/vtol_quadplane_foxtech_loong_2160
  - Foxtech Loong 170 https://store.foxtech.com/loong-170-vtol-industrial-drone-solutions/
  - KEVA VTOL 7.1 http://dyds.kr/bbs/board.php?bo_table=product01&wr_id=11
  - Feimeng FM-T2 https://www.youuav.com/sell/detail/201907/30/7466.html
  - Titan Cobra https://www.skyraccoon.com/assets/pdf/Titan-Cobra-VTOL_4104.pdf
  - Foxtech Baby Shark 260 https://store.foxtech.com/baby-shark-260-vtol-industrial-drone-solutions/
  - ArduPilot 포럼 2 m 출력 VTOL https://discuss.ardupilot.org/t/fully-3d-printed-vtol-quadplane-suggestions-for-pusher-motor-selection/130356
  - Mugin GV293 https://www.muginuav.com/product/mugin-2-pro-2930mm-h-tail-full-carbon-fiber-vtol-uav-platform/ · GV400 https://www.muginuav.com/product/mugin-4-pro-4000mm-h-tail-full-carbon-fiber-vtol-uav-platform/ · EV350 https://www.muginuav.com/product/mugin-ev350e-airframe-kit/
- 계산한 비율(익면하중, 원판 하중 = MTOW / (4·π·R²), 프롭/폭, 배터리 비율)은 위 제원으로 낸 추정이다.
