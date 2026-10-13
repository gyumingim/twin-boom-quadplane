# 양쪽 날개 피토관(대기속도계 2개) — 위치 · ArduPilot 4.7 설정 · 튜브/배선 조사

작성 2026-10-07 · 조사 담당 · 입력: `design/cad/geom_2050.json` (b 2050, chord 235, liftProp 18in), `out/wing_report.json`, `geom.wing_surf()`
상태: **제안(스펙 초안)**. CAD 반영은 통합 담당 확인 후. 측정하지 않은 값은 "추정"으로 표시.
좌표: x 코 끝 기준 뒤로 +, y 오른쪽 +, z 위 + (mm). 왼쪽 날개는 y 부호만 바꾼다.

---

## 0. 결론 요약 (숫자)

| 항목 | 값 | 근거 |
|---|---|---|
| 센서 (DeviceMart) | **Matek ASPD-DLVR** (DroneCAN + I2C 둘 다 지원, 4 g, 22~23×22~23×12.5 mm) × 2, 193,600원/개 | §4 |
| 피토 머리 날개폭 위치 | **y = ±745** (외측 조각 OR2, 585–805 안) | §1.3 |
| 앞전보다 앞으로 | 피토 끝 **x = 265** (앞전 415보다 150 = 0.64c 앞), 정압 구멍 **x ≤ 297** (≥ 118 = 0.5c 앞) | §1.4 |
| 높이 | 피토 축 z ≈ 76 (y 745에서 앞전 높이 = 시위선 앞끝) | geom |
| 축 방향 | 동체 기준선(x축)과 평행, 허용 ±2° | §1.5 |
| 앞 리프트 프롭 원판 가장자리까지 | 날개폭 방향 151 mm (0.33D), 3차원 최단 252 mm (1.10R) | §1.3 |
| 날개 끝까지 | 280 mm (1.19c) | §1.3 |
| 센서 칸 | x 432–458, y 733–757, 판 눕혀 z 중심 84 (그 자리 두께 23~30 mm) | §5 |
| 실리콘 튜브 | 각 ≤ 80 mm, 피토 → 센서 오르막(꺾임·U자 없음) | §3 |
| 배선 | CAN(JST-GH 4P) 약 1.0 m/쪽, 왼쪽 → **CAN1**, 오른쪽 → **CAN2** (Pixhawk 6X), 기존 Ø13 배선 통로 공유 | §2.4, §5 |
| 주요 파라미터 | `ARSPD_TYPE=8`, `ARSPD2_TYPE=8`, `ARSPD_USE=1`, `ARSPD2_USE=1`, `ARSPD_PRIMARY=0`, `ARSPD_OPTIONS=11`, `CAN_P1_DRIVER=1`, `CAN_P2_DRIVER=1`, `CAN_D1_PROTOCOL=1` | §2 |

---

## 1. 피토 위치 (쿼드플레인 · 트윈붐)

### 1.1 조사 결과 (출처)
- ArduPilot "Pitot Tube Considerations": 동압·정압 구멍이 **프롭 난류, 날개 경계층, 앞전 압력장**의 영향을 받지 않게 둔다. 받음각 변화에 가려지지 않아야 한다. 이상적인 곳은 "코나 **날개 앞전보다 충분히 앞**으로 뻗은" 위치.
  https://ardupilot.org/plane/docs/common-pitot-considerations.html
- ArduPilot "Using an Airspeed Sensor": 앞 프롭 비행기는 "한쪽 날개에, 동체에서 최소 1 ft(305 mm) 밖, 프롭 흐름 밖에" 둔다. 피토 옆구멍(정압)은 앞 물체에서 1 cm 이상 앞.
  https://ardupilot.org/plane/docs/airspeed.html
- ArduPilot 포럼 (Pitot tube: position, 2024): 날개 앞전, 프롭 영향 밖, **반폭의 2/3~3/4** 위치 권장.
  https://discuss.ardupilot.org/t/pitot-tube-position/112337
- ArduPilot 포럼 VTBird VTOL 사례: 정압 구멍이 프롭보다 약 1 inch 앞이어도 프롭 유도 흐름 영향 → 천이 때 대기속도가 지상속도보다 3.4 m/s 낮게, 호버 때 크게 흔들림. 결론 "정압 구멍을 프롭 끝에서 더 앞으로". (센서 Matek ASPD-DLVR)
  https://discuss.ardupilot.org/t/vtol-airspeed-issue/87185
- Freeman 2100 VTOL 제작자: 틸트 프롭 흐름이 닿지 않게 피토를 연장해 앞으로 뺌.
  https://discuss.ardupilot.org/t/vtol-freeman2100-vertical-take-off-and-landing-fixed-wing-pixhawk/44957?page=20
- 정압 오차 vs 앞전 앞 거리 (NACA TN 2311 정리): 오차는 앞전에서 멀어질수록 줄고(0.5c, 0.75c, 1c, 1.5c, 2c 시험), **양력계수(받음각)가 클수록 커진다**. x = 1c면 DIY 기준 전압 대비 오차 5 % 미만, 2c면 매우 좋음.
  https://basicairdata.eu/knowledge-center/design/wing-tip-pitot-probe-placement/
- DeltaQuad Evo(푸셔 VTOL): 피토를 코에 둠, 비 맞은 뒤 24 h 건조, 코 아래로 두고 선풍기, 투명 튜브에 물 고였는지 육안 점검.
  https://docs.deltaquad.com/tac/maintenance/pitot-tube
- Mugin: 로컬 자료(`vtol_docs/Mugin_GV400/*.jpg`, `mugin_docs/*.pdf`, `vtol_docs/Mugin_EV350/ArduPilot_Mugin_EV350.param`)에서 피토 위치·ARSPD 파라미터를 **찾지 못함**(렌더에 피토가 안 보이고, EV350 파라미터에 ARSPD 줄 없음). MFE 공식 위치도 웹에서 확인 못 함. → Mugin/MFE 사례는 근거로 쓰지 않는다.

### 1.2 우리 기체 흐름 장애물 (geom_2050.json)
| 대상 | 위치 |
|---|---|
| 앞 리프트 프롭 18in | 중심 (x −29, y ±365, z 117), R 228.6 → 원판 y 136.4–593.6, x −257.6–199.6 |
| 뒤 리프트 프롭 | 중심 (x 1001, y ±365) → x 772.4–1229.6 (날개 뒷전 650보다 뒤) |
| 푸셔 12in | x 838, y 0, R 152.4 → y ±152 (날개 뒤) |
| 날개 | 앞전 x 415, 뒷전 650, c 235 직사각형, 반폭 1025, 상반각 0, t/c ≈ 13.8 % (최대 두께 32.5 @ x 490) |
| 조각 경계 (y) | 중앙 104.5–286.5 · 노드 287–443 · OR1 443–585 · OR2 585–805 · OR3 805–1025 |
| 보조익 | y 448–951 (힌지 75 %c), 서보 칸 덮개 y ≈ 661–734, x ≈ 497–544 |
| 외측 스파 | Ø18 @ x 473.75 (구멍 x ≈ 464.6–482.9), y 926에서 끝 |
| 기존 배선 통로 | Ø13 @ x 514.9, z 84.3, 동체 끝 리브 → 노드 → OR1 → OR2 서보칸(y 654.5까지) |

### 1.3 날개폭 위치 고르기
후보 비교 (피토 끝을 앞전 150 앞에 둘 때, 계산 스크립트는 이 문서 작성 중 실행):

| y | 원판 가장자리까지 (날개폭) | 원판까지 3D 최단 | 날개 끝까지 | 조각 | 비고 |
|---|---|---|---|---|---|
| 620 | 26 (0.06D) | — | 405 | OR2 | 너무 가까움, 탈락 |
| 700 | 106 (0.23D) | 217 (0.95R) | 325 | OR2 | 서보칸 바로 앞 → 센서칸·배선 겹침 |
| **745** | **151 (0.33D)** | **252 (1.10R)** | **280 (1.19c)** | OR2 | 서보 덮개 바깥(734)보다 11 밖, 조각 이음(805)까지 60 |
| 760 | 166 (0.36D) | 264 (1.15R) | 265 (1.13c) | OR2 | 이음 805까지 45 — 겹이음 패드와 가까움 |
| 870 | 276 | — | 155 (0.66c) | OR3 | 끝와류 영향 커짐, 스파 끝(926) 근처 |

→ **y = ±745 채택 제안.** 반폭의 73 % (포럼 권장 2/3~3/4 안), 앞 프롭 원판 밖, 끝에서 1c 넘게 안쪽, 한 조각(OR2) 안에서 피토·튜브·센서가 끝나서 튜브가 조각 이음을 건너지 않는다.
- 호버 때 리프트 프롭 후류는 원판 아래(−z)로 내려가고 수축한다. 피토 끝(x 265)은 앞 원판 뒤끝(x 199.6)보다 65 뒤, 원판 면(z 117)보다 41 아래, 날개폭으로 151 밖이다. 후류 바로 안은 아니지만 원판 근처 유도흐름(바깥 공기 빨려듦)은 남는다 → 호버·저속 값은 믿지 말고 천이 로그로 확인 (추정).
- 뒤 프롭·푸셔는 날개 뒤라 앞전 앞 피토에 영향 없음.

### 1.4 앞전보다 얼마나 앞으로
- 목표: 정압 구멍 ≥ 0.5c (118 mm) 앞, 피토 끝 ≈ 0.64c (150 mm) 앞 → 피토 끝 x = 265, 정압 구멍 x ≤ 297.
- 1c(235) 이상이 정확도는 더 좋지만(NACA TN 2311 정리), 3D 프린트 기체에서 235 mm 막대는 지상 취급 때 부러지기 쉽다. 0.5c에서 남는 고정 오차는 `ARSPD_RATIO` 보정 비행으로 상당 부분 흡수된다. 다만 받음각(양력계수)에 따라 변하는 오차는 남는다 (추정).
- 시판 피토 길이: Holybro PT60 = 노출 60 mm, 전체 92 mm, 15.8 g, 알루미늄, 플랜지 고정 (https://www.unmannedtechshop.co.uk/products/pt60-aluminium-pitot-tube-for-airspeed-sensors-fuselage-mount). Matek 동봉 피토 치수는 공개 자료에 없음 **[확인 필요: 구매 후 실측]**.
  → 동봉 피토만으로는 60 mm(0.26c)밖에 못 나간다. **카본 관(외경은 피토 뒤쪽 외경에 맞춤) 약 100 mm 연장**에 피토 머리를 꽂고 실리콘 튜브를 관 안으로 통과시키는 방식 제안. REQUIREMENTS의 "피토관 돌출 허용"에 연장관 포함으로 볼지 사용자 확인 **[확인 필요]**.

### 1.5 각도
- `computeDesign` 순항 받음각 alphaF = 2.73° (동체 기준선 기준, Vcr 21.1 m/s). 앞전 앞에는 날개 업워시가 더해져 국소 흐름은 자유류보다 위에서 올라온다.
- 제안: 피토 축 = **동체 기준선 x축과 평행(0°)**, 제작 허용 ±2°. 자유류(−2.7°)와 업워시 사이 절충 (추정).
- 근거: Prandtl형 피토-정압관은 받음각 오차가 작음 (4°: 1.1 %, 12°: 2.3 %, 20°: 3.4 %). https://app.jove.com/v/10452
  실속 근처 받음각 +8~10° 추가도 오차 3 % 안쪽으로 기대 (추정).
- 날개폭 비틀림: inc0 2.5° → incTip −1.5°. 피토 축은 국소 시위에 맞추지 말고 동체 x축에 맞춘다(양쪽 대칭 유지).

### 1.6 양쪽 피토의 정상적인 차이
- 선회 중 요 각속도 r이면 두 피토 차이 ΔV = r · 1.49 m (두 피토 사이 1490 mm). 20 °/s 선회 → 약 0.5 m/s. 보조익을 쓰면 국소 양력계수가 좌우 반대로 바뀌어 정압 오차도 반대 부호 (추정).
- 이 차이는 고장 아님. 판정은 §2.3의 GPS/EKF 기준 검사로 한다.

---

## 2. ArduPilot 4.7 두 대기속도계

### 2.1 확인한 버전
ArduPlane-stable 태그 = **V4.7.1** (`ArduPlane/version.h`). 아래 파라미터 설명은 그 태그의 소스에서 읽었다.
- https://github.com/ArduPilot/ardupilot/blob/ArduPlane-stable/libraries/AP_Airspeed/AP_Airspeed.cpp
- https://github.com/ArduPilot/ardupilot/blob/ArduPlane-stable/libraries/AP_Airspeed/AP_Airspeed_Params.cpp
- https://github.com/ArduPilot/ardupilot/blob/ArduPlane-stable/libraries/AP_Airspeed/AP_Airspeed_Health.cpp

### 2.2 소스에서 확인한 것
- 센서별(인스턴스) 파라미터: `TYPE, USE, OFFSET, RATIO, PIN, AUTOCAL, TUBE_ORDR, SKIP_CAL, PSI_RANGE, BUS, DEVID` → `ARSPD_*`(1번), `ARSPD2_*`(2번).
- 전체 공통: `ARSPD_PRIMARY, ARSPD_OPTIONS, ARSPD_WIND_MAX, ARSPD_WIND_WARN, ARSPD_WIND_GATE, ARSPD_OFF_PCNT`. Plane에는 `ARSPD_ENABLE`가 없다(`ENABLE_PARAMETER`가 Plane에서 꺼짐).
- `TYPE` 값: 0 None, 1 I2C-MS4525D0, 2 Analog, 3 I2C-MS5525, 4/5 MS5525(0x76/0x77), 6 SDP3X, 7 DLVR-5in, **8 DroneCAN**, **9 I2C-DLVR-10in**, 10 DLVR-20in, … 15 ASP5033, 17~19 AUAV.
- `BUS` 기본 1, 설명: "보드 표기 I2C 번호와 다를 수 있음, 안 잡히면 다른 버스로 바꾸고 재부팅".
- `ARSPD_OPTIONS` 비트: 0 SpeedMismatchDisable, 1 AllowSpeedMismatchRecovery, 2 DisableVoltageCorrection, 3 UseEkf3Consistency(AHRS_EKF_TYPE=3 필요), 4 ReportOffset. **기본값 = 0+1+3 = 11.**
- `ARSPD_WIND_GATE` 기본 5.0 (EKF 혁신 표준편차 배수), 꺼진 센서는 0.7배로 더 엄격히 재판정.
- **두 센서끼리 서로 비교하는 검사는 없다.** 각 센서를 GPS 속도(`WIND_MAX`)와 EKF3 일관성(`WIND_GATE`)으로 따로 판정해, 건강확률 < 0.1이면 그 센서 `USE`를 0으로, > 0.95로 회복하면 되돌린다. GPS 3D fix가 없으면 꺼진 센서를 예비로 다시 켠다.
- 주 센서 선택(`select_primary`): 사용자 지정 주 센서가 건강하고 USE면 그것(무장 중에는 불필요한 전환 안 함) → 현재 주 센서가 건강하면 유지 → 아니면 다른 건강한 센서. 전환 시 GCS 메시지 "Airspeed primary changed". **제어에는 주 센서 하나만 쓴다**(평균 내지 않음).
- EKF3 `EK3_AFFINITY` 비트 3 = EnableAirspeedAffinity (코어마다 다른 대기속도계 사용). https://github.com/ArduPilot/ardupilot/blob/ArduPlane-stable/libraries/AP_NavEKF3/AP_NavEKF3.cpp

### 2.3 DroneCAN 두 개 주의
- 포럼: CAN 대기속도계는 **발견 순서대로** 1·2번이 되고, `ARSPDx_DEVID`는 CAN에서 채워지지 않는다. 순서는 재부팅해도 대체로 같다. https://discuss.ardupilot.org/t/two-can-airspeed-sensors-ordering/145062
  → 설치 후 **한쪽 피토만 입으로 불어** 어느 쪽이 ARSP[0]/ARSP[1]인지 확인하고 빌드 노트에 적는다. 왼쪽/오른쪽을 CAN1/CAN2로 나누면 구분이 쉽다 (추정).
- Matek DroneCAN DLVR 설정: `CAN_P1_DRIVER=1`, `ARSPD_TYPE=8`. I2C로 쓰면 `ARSPD_TYPE=9`. https://ardupilot.org/copter/docs/common-matek-uavcan-dlvr.html · http://www.mateksys.com/?portfolio=aspd-dlvr

### 2.4 Pixhawk 6X 연결
- ArduPilot hwdef `Pixhawk6X`: `I2C_ORDER I2C4 I2C1 I2C2 I2C3` → **bus0 = I2C4(내부), bus1 = I2C1(GPS1 포트), bus2 = I2C2(GPS2 포트), bus3 = I2C3(전용 I2C 포트 · UART4&I2C 포트)**.
  https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_HAL_ChibiOS/hwdef/Pixhawk6X/hwdef.dat
- Holybro 베이스보드 v2: GPS1 = SCL1/SDA1, GPS2 = SCL2/SDA2, I2C 포트 = SCL3/SDA3, 모두 3.3 V 신호. https://docs.holybro.com/autopilot/pixhawk-baseboards/pixhawk-baseboard-v2-ports.md
- 같은 종류 I2C 센서 2개는 주소(0x28)가 같아 **같은 버스에 못 단다**. 다른 버스로 나눠야 한다. https://discuss.ardupilot.org/t/connecting-two-sdp31-pressure-sensors-for-dual-airspeed-not-working/37629
- **제안(CAN)**: 왼쪽 → CAN1, 오른쪽 → CAN2. 버스가 나뉘어 한쪽 배선 고장이 다른 쪽을 끌어내리지 않는다.
- I2C로 갈 때(저가안): 왼쪽 `ARSPD_BUS=3`(I2C 포트), 오른쪽 `ARSPD2_BUS=2`(GPS2 포트 I2C). GPS1은 GPS가 쓴다.

### 2.5 보정
- 지상 오프셋: 피토를 덮고 전원, 또는 "Preflight Calibration". `ARSPD_OFF_PCNT`로 덮지 않고 보정한 경우 경고. https://ardupilot.org/plane/docs/calibrating-an-airspeed-sensor.html
- 비율: `ARSPD_AUTOCAL=1`로 5분 선회/루프 → 2분마다 5 % 넘게 바뀌면 저장 → 착륙 후 0. 정상 범위 1.5~3.0. 수동식: NEW = OLD × ((평균 대기속도 + 부족분)/평균 대기속도)². 두 센서 각각(`ARSPD2_AUTOCAL`, `ARSPD2_RATIO`) 따로.
- 첫 천이 로그에서 ARSP/ASP2와 GPS 속도 비교 (VTBird 사례처럼 차이가 일정하면 위치 문제).

### 2.6 파라미터 목록 (제안)
| 파라미터 | 값 | 이유 |
|---|---|---|
| CAN_P1_DRIVER | 1 | CAN1 사용 |
| CAN_P2_DRIVER | 1 | CAN2도 같은 드라이버 1 사용 |
| CAN_D1_PROTOCOL | 1 | DroneCAN |
| ARSPD_TYPE | 8 | 왼쪽 DroneCAN (I2C면 9) |
| ARSPD2_TYPE | 8 | 오른쪽 DroneCAN (I2C면 9) |
| ARSPD_BUS / ARSPD2_BUS | (CAN이면 안 씀) / I2C면 3 / 2 | §2.4 |
| ARSPD_USE | 1 | 제어에 사용 |
| ARSPD2_USE | 1 | 주 센서 고장 시 넘겨받도록 1 (0이면 기록만, 전환 대상 아님) |
| ARSPD_PRIMARY | 0 | 1번(왼쪽) 주 센서 |
| ARSPD_OPTIONS | 11 | 기본값 유지: 불일치 시 끄기 + 회복 시 켜기 + EKF3 일관성 |
| ARSPD_WIND_MAX | `flight.js`의 windMax (현재 max(8, Vs)) | 이미 계산식 있음 |
| ARSPD_WIND_WARN | `flight.js`의 windWarn (0.7 × MAX) | 〃 |
| ARSPD_WIND_GATE | 5 | 기본 |
| ARSPD_OFF_PCNT | 5 | 덮지 않은 보정 경고 (추정값, 0~10) |
| ARSPD_TUBE_ORDR / ARSPD2_TUBE_ORDR | 2 | 자동 판별 (기본) |
| ARSPD_SKIP_CAL / ARSPD2_SKIP_CAL | 0 | 매 부팅 오프셋 보정 |
| ARSPD_AUTOCAL / ARSPD2_AUTOCAL | 0 (보정 비행 때만 1) | 문서: 켜 둔 채로 두지 말 것 |
| ARSPD_RATIO / ARSPD2_RATIO | 2.0 시작 → 보정 비행 결과 | 기본 2 |
| AHRS_EKF_TYPE | 3 | 비트 3 조건 |
| EK3_AFFINITY | 8 (선택) | 코어별 다른 대기속도계, 다중 코어(EK3_IMU_MASK)일 때만 의미 |
| AIRSPEED_MIN / CRUISE / MAX / STALL, Q_ASSIST_SPEED | `flight.js` 값 그대로 | 천이 완료는 AIRSPEED_MIN 도달 기준 (https://ardupilot.org/plane/docs/quadplane-transitions.html) |

---

## 3. 튜브 길이 · 꺾임 · 물

- 길이: 긴 튜브는 압력이 자리잡는 데 지연이 생기고, 배터리·ESC·모터 옆을 지나면 공기가 데워져 값이 틀어진다. "센서를 피토 가까이 두되, I2C 선이 50 cm를 넘게 되면 절충" (Georacer). I2C 버스 길이 한계 약 1 m @100 kHz (UAVSkies). https://discuss.ardupilot.org/t/air-speed-sensor-tube-length/56685
  → **센서를 날개 안 피토 바로 뒤에 두고(튜브 ≤ 80 mm), 긴 구간은 CAN 선으로.** I2C 센서를 날개에 두면 FC까지 약 1.0 m라 한계선 → CAN 권장 이유.
- 꺾임: 튜브가 눌리거나 꺾이면 안 됨(같은 스레드 Albcem). 굽힘 반지름은 튜브 외경의 3배 이상, 최소 10 mm로 모델링 (추정, 일반 실리콘 튜브 관행).
- 튜브 순서: 끝 구멍(전압) ↔ 센서 전압 포트. 바꿔 끼우면 안 됨(DeltaQuad). 4.7은 `TUBE_ORDR=2`로 자동 판별하지만 라벨은 붙인다.
- 물: 작은 동압 구멍은 비·구름·짙은 안개에서 막힐 수 있다(ArduPilot). 비 맞은 뒤 24 h 건조, 코(피토) 아래로, 선풍기, 투명 튜브 물 고임 점검(DeltaQuad).
  → 설계 규칙: (1) 튜브는 **피토(z ≈ 76)에서 센서(z ≈ 84)로 오르막**, 중간에 낮은 점(U자) 없음 — 들어온 물은 피토 끝으로 다시 흘러나감. (2) 센서 칸 바닥 가장 낮은 곳에 Ø1.5 배수 구멍(아랫면). (3) 투명 튜브를 써서 점검 해치에서 보이게. (4) 튜브는 모터·ESC 근처를 지나지 않음 — 날개 안에서 끝나므로 만족.

---

## 4. DeviceMart 판매 센서 (2026-10-07 조회, 카테고리 "드론용 센서" https://www.devicemart.co.kr/goods/catalog?code=001500150012)

| 제품 | 통신 | 가격(원) | URL |
|---|---|---|---|
| **마텍 ASPD-DLVR (Purple board / CAN)** | DroneCAN + I2C(0x28) | 193,600 | https://www.devicemart.co.kr/goods/view?no=16082095 |
| 마텍 ASPD-4525 | I2C | 92,400 | https://www.devicemart.co.kr/goods/view?no=16080868 |
| Holybro DroneCAN DLVR L10D (PT60) | DroneCAN | 297,000 | https://www.devicemart.co.kr/goods/view?no=16006731 |
| Holybro DroneCAN DLVR L10D (PT40) | DroneCAN | 262,900 | https://www.devicemart.co.kr/goods/view?no=16006730 |
| Holybro MS4525DO (PT40) | I2C | 111,100 | https://www.devicemart.co.kr/goods/view?no=16006736 |
| Holybro MS4525DO (PT60) | I2C | 144,100 | https://www.devicemart.co.kr/goods/view?no=16006737 |
| Holybro MS5525DSO (PT40) | I2C | 128,700 | https://www.devicemart.co.kr/goods/view?no=16006733 |
| Holybro AS1318C (PT40) | I2C | 95,700 | https://www.devicemart.co.kr/goods/view?no=16006739 |
| PT60 피토 단품 / PT40 피토 단품 | — | 27,500 | https://www.devicemart.co.kr/goods/view?no=16114525 · https://www.devicemart.co.kr/goods/view?no=16114501 |
(그 밖에 CUAV SKYE 2, PCS·Mayatech 피토 키트도 있음.)

선택 이유 (ASPD-DLVR):
- CAN이라 약 1 m 날개 배선에 문제 없음, I2C로도 쓸 수 있어 예비안 유지.
- 4 g, 22~23 × 22~23 × 12.5 mm → 앞전~스파 사이(두께 23~30 mm)에 눕혀 들어감. Holybro DLVR 모듈은 29 × 35.5 × 16.5 mm라 시위 방향 공간(앞전 ~ 스파 앞 464)에 빠듯함.
- 범위 2500 Pa(±10 inH2O), 최대 227 km/h → 설계 최고속도 범위 안. 동봉: 피토, 실리콘 튜브 40 cm, JST-GH 20 cm × 2.
- 주의: 동봉 CAN 선 20 cm → **JST-GH 4P 1.0 m 선 2개 따로 필요** [구매 목록 추가].
- 저가안: ASPD-4525 × 2 (I2C, bus 3 + bus 2). 날개 배선 약 1 m가 I2C 한계 근처라 권장 안 함.

무게 (추정): 센서 4 + 피토 약 16 + 연장 카본관 약 4 + 튜브 2 + CAN 선 1 m 약 10 ≈ **36 g/쪽, 72 g 합계**. 위치 x 265~460 (무게중심 xCGfly 494보다 앞) → `mass_cg.py` 반영 필요.

---

## 5. 날개 안 모델링 제안 (통합 담당에게 넘길 내용, 이 문서는 CAD를 고치지 않음)

날개는 겉벽 + 5 % 자이로이드라 **모든 통로는 벽으로 둘러싼 모델링 통로**여야 한다.

1. 피토 소켓 (OR2, y 745): 앞전에서 뒤로 x 415→432 원통 구멍(지름 = 연장관 외경 + 0.2 [확인 필요]), 둘레 3 mm 채움 100 % 모디파이어. 고정: 아랫면에서 일직선 M3×8 1개(인서트) — `HwLog.add("screw", …, screw_len=8)`로 기록.
2. 센서 칸: x 432–458, y 733–757, z 76.5–91.5 (내부 26 × 24 × 15), 벽 1.2. 아랫면 같은 높이 해치(M3×8 2개) — REQUIREMENTS "해치 면과 같은 높이·나사 고정". 칸 바닥 Ø1.5 배수 구멍.
3. 튜브 통로: 소켓 → 칸, 2 × Ø6 (또는 6 × 12 장공) 길이 ≈ 20, 오르막.
4. CAN 선 통로 (권장 B안): 칸 → 스파 **아래로** 시위 방향 건넘 x 458→497, y ≈ 728 (칸에서 서보칸 쪽으로 비스듬히) → 서보칸 → 기존 Ø13 통로(이미 OR1·노드·중앙·동체 끝 리브까지 정렬됨).
   - 스파 아래 틈: 스파 구멍 바닥 z ≈ 76.4, 아랫면 z ≈ 69.2 → 7 mm. 벽 포함 통로 높이 5.5 × 폭 10 장공이면 JST-GH 4P 하우징(폭 약 8, 두께 약 4.5 — 추정)이 통과 **[통합 담당 실측·간섭 확인 필요]**.
   - 서보칸 안 Ø13 통로 끝(y 654.5)까지 서보선과 함께. Ø13에 서보 3선 + CAN 4선 들어감 (추정).
   - A안(대안): 스파 앞 x ≈ 446, z 84에 Ø6 날개폭 통로를 y 733 → 443까지 새로 뚫기. 이음 585·443 정렬, 노드블록(x 451–579) 바로 앞이라 노드·중앙 날개 구멍 새로 필요 → 공용 파일 변경 커서 B안 우선.
5. 왼쪽 날개는 y 부호만 바꿔 같게(L/R 대칭 생성 그대로).
6. 출력: 피토·연장관은 별도 부품(구입/카본), OR2 조각 크기 변화 없음.

---

## 6. 다른 파일과 어긋나는 점 (담당에게 보고)
- `design/modules/flight.js` 278행: 피토를 "코 앞 50"에 하나로 그림, 193행 `ARSPD_TYPE` 한 줄만 있음 → 양쪽 날개 2개 + `ARSPD2_*`, `CAN_*` 줄 추가 필요 (가이드 담당).
- 날개 CAD(`parts_wing.py`), 배선 경로, `mass_cg.py` 질량 항목 — 통합/CAD 담당.
- REQUIREMENTS 3장 "피토관 돌출 허용"이 연장 카본관(≈100 mm)까지 포함하는지 **[확인 필요]** → 아니면 피토 노출 60 mm(0.26c)만으로 가고 정압 오차를 보정 비행으로 처리.
