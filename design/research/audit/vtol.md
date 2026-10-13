# VTOL 구성 감사 (쿼드플레인 리프트·천이·전원·시험)

작성 2026-10-04. 대상: `modules/flight.js`(5·6단계 파라미터·시험표), `cad/geom_1800.json`(G.lift/push/clr/parts), `cad/out/mass_cg.json`, `vtol_docs/vtol_dataset.json`(78대), `research/gap_analysis.md`.
기준 수치: VTOL 3.3 kg 설계 / **CAD 추정 4.12 kg** (`mass_cg.json` total_g 4122.8), 리프트 13" ×4 (x 101 / 1001, y ±300, CG x 551), 푸셔 10×7, 6S 3500 mAh LiPo 505 g, 리프트 모터 1개 최대추력 16.19 N, ESC 30 A.

## 요약

| # | 항목 | 판정 | 우선순위 |
|---|---|---|---|
| 1 | 리프트 모터 CG 대칭 배치·X 프레임 | 적절 | 낮음 |
| 2 | 프롭 간격 (리프트) | 적절 | 낮음 |
| 2b | 푸셔 프롭 지면 간격 35 mm | 개선 필요 | 중간 |
| 3 | 3° 바깥 기울임 (요 조종력) | 적절 (방향 맞음), 맞추는 방법은 개선 필요 | 중간 |
| 4 | 13" 리프트 / 10" 푸셔 크기 | 3.3 kg에선 적절, **4.1 kg에선 추력 여유 부족** | **높음** |
| 5 | Q_ASSIST_SPEED / AIRSPEED_MIN | 적절 (무게 바뀌면 다시 계산) | 중간 |
| 5b | 페일세이프 동작 (BATT_FS_LOW_ACT, Q_TRANS_FAIL_ACT, Q_OPTIONS) | 개선 필요 | 중간 |
| 6 | 배터리 크기·체공 시간 | 개선 필요 | 중간 |
| 7 | ESC·프로토콜 | 개선 필요 | 중간 |
| 7b | 4.7 펌웨어 파라미터 이름·단위 (Q_A_ACC_*_MAX) | 잘못됨 (4.7 이상에서) | **높음** |
| 7c | Q_M_THST_HOVER 시작값 0.50 | 개선 필요 | 중간 |
| 8 | 웨더베이닝 (Q_WVANE) 없음 | 개선 필요 | 중간 |
| 9 | 단계별 시험 T0–T8 | 대체로 적절, 일부 개선 | 중간 |

---

## 1. 리프트 모터 배치 (CG 기준 앞뒤 대칭, X 프레임)

- **우리 방식**: 앞 모터 x 101, 뒤 모터 x 1001, CG x 551이라 앞뒤 팔 길이가 450 mm로 같아요. 붐 간격은 600 mm예요. 붐이 기체 앞뒤 방향이라 `Q_FRAME_TYPE = 1`(X)로 정했어요.
- **자료**:
  - 산업용 데이터셋 27대의 앞뒤 비대칭 (뒤 팔 − 앞 팔)/(합) 중앙값은 0.000이고, 범위는 −0.06 ~ +0.08이에요. 대부분 CG를 사이에 두고 대칭으로 배치해요 (`vtol_dataset.json` 계산값).
  - ArduPilot 문서: 리프트 팔이 시위 방향(앞뒤)으로 뻗은 기체는 X 믹싱을 쓰면 요 입력 때 생기는 비틀림이 원하는 요를 도와요 ([QuadPlane Setup Tips](https://ardupilot.org/plane/docs/quadplane-tips.html)).
- **판정**: 적절
- **권장**:
  - 그대로 둬요.
  - 배치가 600 × 900 mm 직사각형이라 피치 팔이 롤 팔보다 1.5배 길어요. 그래서 롤과 피치 게인이 다르게 수렴해요. QAUTOTUNE이 축별로 맞추니 따로 손볼 필요는 없어요.
- **우선순위**: 낮음

## 2. 프롭 간격 (리프트)

- **우리 방식** (`G.clr`, 프롭 지름 D = 330 mm):

  | 위치 | 간격 | D 대비 | 데이터셋 중앙값 |
  |---|---|---|---|
  | 좌우 디스크 사이 | 270 mm | 0.82 D | 0.83 D (사분위 0.67–0.97) |
  | 앞뒤 디스크 사이 | 570 mm | 1.73 D | 1.02 D (최대 1.65) |
  | 디스크–동체 | 70 mm | — | — |
  | 앞 디스크–날개 앞전 | 214 mm | — | — |
  | 뒤 디스크–날개 뒷전 | 121 mm | 0.37 D | — |
  | 뒤 디스크–수직꼬리 | 49 mm | — | — |
  | 뒤 디스크–푸셔 디스크 | 46 mm (높이 차 71 mm) | — | — |

  좌우 간격은 데이터셋 중앙값과 거의 같아요. 앞뒤 간격은 데이터셋 최대값보다 커요.
- **자료**:
  - ArduPilot은 리프트 디스크 전체의 위아래를 완전히 비워 두라고 해요 ([Building a QuadPlane](https://ardupilot.org/plane/docs/quadplane-building.html)).
  - 소형 UAV 연구에서 날개가 0.5R ~ 1.0R 거리에 있을 때 호버 성능 차이는 8~9.5 %로 작았어요 ([arXiv 2608.25150](https://arxiv.org/html/2608.25150)).
  - 디스크가 날개와 겹치면 추력의 약 9 %가 날개를 아래로 누르는 하중이 돼요 ([NTRS 19950028593](https://ntrs.nasa.gov/citations/19950028593)).
- **판정**: 적절. 디스크와 날개가 전혀 겹치지 않아요. 앞뒤 간격이 길어서 붐 무게와 붐 진동 쪽으로는 손해예요. 이건 sizing 주제에서 다뤄요.
- **권장**:
  - 수직꼬리와의 간격 49 mm(0.15 D)는 허용 범위예요.
  - 다만 첫 호버 FFT에서 꼬리 쪽 구조 공진이 보이는지 확인해요.
- **우선순위**: 낮음

## 2b. 푸셔 프롭 지면 간격

- **우리 방식**: `G.clr.pushGround = 35 mm`. 기체가 수평일 때 10" 프롭 끝이 지면에서 35 mm 떨어져요.
  - 기어 뒤쪽 접지점은 x 645이고 프롭은 x 790이에요.
  - 그래서 기수가 약 14° 들리거나 풀 높이가 35 mm를 넘으면 프롭이 땅에 닿아요.
- **자료**:
  - 푸셔 기체는 기수가 지나치게 들릴 때 프롭이 땅에 닿을 위험이 커요 ([airplaneacademy](https://airplaneacademy.com/pusher-vs-puller-propeller-aircraft-compared/)).
  - 바람 부는 날 VTOL로 착륙하면 기체가 기울거나 미끄러지기 쉬워요. QLOITER에서 `Q_VFWD_GAIN`을 켜면 푸셔가 돌기도 해요.
- **판정**: 개선 필요
- **권장** (아래 중 하나):
  1. 접는 10×6 프롭을 쓰고 푸셔 축을 약 20 mm 올려요.
  2. 기어 높이를 +20~30 mm 늘려요.
  3. 2날 프롭이 멈출 때 수평으로 서게 해요.

  목표 간격은 50 mm 이상이에요.
- **우선순위**: 중간

## 3. 리프트 모터 3° 바깥 기울임 (요 조종력)

- **우리 방식**:
  - 4개 모터판을 붐 축(x) 기준으로 바깥쪽(오른쪽 붐은 +y, 왼쪽 붐은 −y)으로 3° 기울여요.
  - 회전 방향은 ArduPilot X 기본값이에요: M1 앞오른쪽 CCW, M2 뒤왼쪽 CCW, M3 앞왼쪽 CW, M4 뒤오른쪽 CW.
  - 각도는 구입한 클램프 마운트를 둥근 붐 위에서 돌려 맞추고, 3° 쐐기와 수평계로 확인해요.
- **자료**:
  - ArduPilot 문서: "회전 토크의 자연 방향으로 1~2° 일부러 기울이면 요 조종력이 커진다. **H 프레임은 안쪽, X·+ 프레임은 바깥쪽**" ([Building a QuadPlane](https://ardupilot.org/plane/docs/quadplane-building.html)).
  - 같은 내용: "X 프레임(Q_FRAME_TYPE = 1)은 바깥쪽, H 프레임(= 3)은 안쪽" ([VTOL Tuning Process, Step 8](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html)).
  - Leonard Hall(ArduCopter 제어기 담당)은 원주 방향 기울임을 3~5° 권하고, 효율 손실은 무시할 만하다고 했어요 ([Discourse](https://discuss.ardupilot.org/t/circumferential-motor-tilt-for-increased-yaw-authority/83570)).
  - 정렬 오차 몇 도만으로도 한쪽 요가 사라질 수 있다고 경고해요 ([Building a QuadPlane](https://ardupilot.org/plane/docs/quadplane-building.html)).
- **검산** (직접 계산):
  - M1(앞오른쪽, CCW)이 +y로 밀면 CG 앞에서 오른쪽 힘이 생겨 기수가 오른쪽으로 돌아요. CCW 모터의 반토크도 기수를 오른쪽으로 돌려요. 두 힘의 방향이 같아요.
  - M2(뒤왼쪽, CCW)는 CG 뒤에서 −y로 밀어요. 이것도 기수를 오른쪽으로 돌려서 방향이 같아요.
  - 팔 각도는 atan(300/450) = 33.7°예요. 그래서 y 방향 3°는 원주 방향으로 약 2.5°에 해당해요.
  - 호버 때 모터 1개의 기울임 요 모멘트는 8.09 N × sin3° × 0.45 m ≈ 0.19 N·m예요. 프롭 반토크 추정치(77 W ÷ 447 rad/s ≈ 0.17 N·m)와 비슷해서, 요 조종력이 대략 2배가 돼요.
  - 수직 추력 손실은 0.14 %예요.
- **판정**: 방향과 크기 모두 **적절**해요. 다만 둥근 붐 위에서 클램프를 돌려 각도를 맞추는 방식은 ±1° 오차가 나기 쉬워서 **개선 필요**해요.
- **권장**:
  1. 회전방지 관통볼트(M3 × 40) 구멍을 3° 지그로 뚫어서 각도를 고정해요. 예: 붐 위에 얹는 출력 드릴 가이드.
  2. 조립 후 프롭 끝과 테이블 사이 거리로 각도를 확인해요. 계산식은 asin(차이/D)이고 허용 범위는 3 ± 0.5°예요. ArduPilot tips의 방법이에요.
  3. "프롭 회전 방향을 바꾸면 기울임 방향도 반대"라는 경고를 빌드 가이드 그림에 크게 넣어요. Q_FRAME_TYPE을 H(3)로 바꿀 때도 마찬가지예요.
  4. 첫 호버 뒤 RCOU 대각선 쌍 평균 차이와 RATE.YOut 치우침으로 확인해요.
- **우선순위**: 중간

## 4. 리프트 13" / 푸셔 10" 크기와 추력 여유

- **우리 방식**:
  - 리프트 디스크 하중은 94.5 N/m²예요 (3.3 kg 기준).
  - 리프트 추력/무게(T/W)는 2.0, 호버 스로틀은 0.50이에요. 6S, Kv 약 320, 호버 전력은 약 387 W로 추정해요 (8.5 g/W).
  - 푸셔는 10×7, 최대추력 16.2 N(= 0.5 W), Kv 약 517이에요.
  - 시험표 GO 조건은 "추력 여유 1.7 이상, 호버 스로틀 0.59 이하"예요.
- **자료**:
  - 데이터셋 42대의 디스크 하중 중앙값은 235 N/m²예요. 가장 비슷한 Foxtech Loong 170(4.5 kg, 13.5")은 120 N/m²예요. 우리는 이보다 낮아서 호버 효율이 좋은 쪽이에요.
  - 푸셔/리프트 지름비 중앙값은 0.82(사분위 0.79–0.91)이고 우리는 0.77이에요.
  - Loong 170은 푸셔 13.7"로 리프트와 거의 같은 크기예요.
  - T/W 권장값: 쿼드플레인 리프트는 2~2.2 : 1 ([ArduPilot Discourse](https://discuss.ardupilot.org/t/recommended-thrust-to-weight-ratio-for-a-hybrid-vtol-uav/80510)). 최소 1.6, 권장 2.0, 산업용은 2.2~2.5 ([T-Motor VTOL 추진계 가이드](https://shop.tmotor.com/blog/vtol-propulsion-system-selection-guide)).
- **문제**: CAD 추정 무게 4.12 kg을 넣어 다시 계산하면 이렇게 돼요.
  - T/W = 64.7 N ÷ 40.4 N = **1.60**, 호버 스로틀은 약 0.62예요. 우리 시험표의 GO 조건(1.7)도, 업계 권장값(2.0)도 못 넘어요.
  - 호버 전력은 질량^1.5에 비례해서 약 540 W(약 24 A)로 늘어요. 실속속도도 약 11.2 m/s로 올라가요.
- **판정**: 3.3 kg에서는 적절해요. **현재 무게 추정(4.1 kg)에서는 추력 부족이라 개선 필요**해요.
- **권장** (아래 중 하나):
  1. 무게를 3.5 kg 이하로 줄여요. 출력 방식 쪽에서 해결해요.
  2. 리프트 모터를 한 단계 키워요. 예: 4014급, 13~14"에서 모터 1개 최대추력 20 N 이상. 이러면 4.1 kg에서도 T/W 2.0이 돼요.
  3. 프롭을 14"로 키워요. 단, 좌우 간격이 0.82 D에서 0.69 D로 줄어 데이터셋 사분위 하한 근처가 돼요.

  모터와 프롭은 제조사 추력표로 확인해요. 설계 페이지의 `mVtol` 입력을 실제 무게로 바꿔서 Q_M_THST_HOVER, 배터리 경고, 속도값을 함께 갱신해요.
- **우선순위**: **높음**

## 5. 천이 속도 설정 (Q_ASSIST_SPEED, AIRSPEED_MIN(= 옛 ARSPD_FBW_MIN))

- **우리 방식**:
  - Vs는 10.0 m/s(3.3 kg)예요. `AIRSPEED_MIN` = ceil(1.3 Vs) = 14, `Q_ASSIST_SPEED` = 12(MIN − 2), CRUISE 17, MAX 23이에요.
  - Q_TRANSITION_MS 5000, Q_ASSIST_ALT 15 m, Q_ASSIST_ANGLE 30°예요.
- **자료**:
  - "AIRSPEED_MIN은 실속보다 최소 25 % 위" ([Airspeed Parameters Setup](https://ardupilot.org/plane/docs/airspeed-parameters-setup.html)).
  - "Q_ASSIST_SPEED는 AIRSPEED_MIN보다 약 3 m/s 낮게, 그래도 실속보다는 위로. 정상 비행 범위에서 불필요한 개입을 피하기 위해" ([QuadPlane Safe Operation](https://ardupilot.org/plane/docs/quadplane-reliability.html)).
  - 첫 비행은 assist 없이 기체 자체를 시험해 보라는 권고도 있어요 ([Assisted Fixed-Wing Flight](https://ardupilot.org/plane/docs/assisted_fixed_wing_flight.html)).
  - 천이는 AIRSPEED_MIN에 도달한 뒤 Q_TRANSITION_MS 동안 리프트를 줄여요. 대기속도가 부족하면 즉시 실속해요 ([Transitions](https://ardupilot.org/plane/docs/quadplane-transitions.html)).
- **판정**: 적절. MIN은 1.4 Vs로 권장값 1.25 이상이에요. ASSIST는 MIN − 2, Vs + 2라서 문서 범위 안이에요. 문서 기준 그대로는 11이에요.
- **권장**:
  - 무게가 4.1 kg이면 Vs가 약 11.2라서 MIN 15, ASSIST 13이 돼요. 실측 무게와 실속(T6)으로 다시 계산해요. 6-4 계산기가 이미 이 계산을 해요.
  - T4/T5에서는 ASSIST를 켠 채로 두는 게 안전해요. 대신 T6 실속 시험 때만 높은 고도에서 `Q_ASSIST_SPEED = -1`로 꺼야 실제 실속을 잴 수 있어요. 이 내용을 시험표에 적어요.
- **우선순위**: 중간

## 5b. 페일세이프 동작

- **우리 방식**:
  - `BATT_FS_LOW_ACT = 1`(RTL), `BATT_FS_CRT_ACT = 4`(QLAND), `Q_TRANS_FAIL_ACT = 0`(QLAND), `Q_RTL_MODE = 1`이에요.
  - `Q_OPTIONS`는 설정하지 않아요.
- **자료**:
  - ArduPilot 권장: "BATT_FS_LOW_ACT = 6(고정익 복귀 → Q_RTL_ALT까지 선회 하강 → QLAND)", "Q_TRANS_FAIL_ACT는 QRTL", "Q_OPTIONS bit 5 = 1이면 VTOL 모드 중 RC 실패를 QLAND 대신 QRTL로" ([QuadPlane Safe Operation](https://ardupilot.org/plane/docs/quadplane-reliability.html)).
  - 호버 중 배터리 페일세이프 RTL이 고정익 천이를 일으킨 사례가 보고됐어요 ([GitHub #17617](https://github.com/ArduPilot/ardupilot/issues/17617)).
- **판정**: 개선 필요
- **권장**:
  - `BATT_FS_LOW_ACT = 6`, `Q_TRANS_FAIL_ACT = 1`(QRTL)로 바꿔요.
  - `Q_OPTIONS` bit 5를 켜요.
  - 값 번호는 사용하는 펌웨어 파라미터 문서로 확인해요.
- **우선순위**: 중간

## 6. 배터리 크기와 호버·체공 시간

- **우리 방식**: 6S 3500 mAh LiPo(505 g, 77.7 Wh)예요.
  - 무게 비율은 15 %, 23.5 Wh/kg이에요.
  - 호버 전류는 약 17.4 A(290 mAh/분), 순항은 약 6.5 A(108 mAh/분)예요.
  - BATT_LOW_MAH는 1400(40 %)이에요. 그래서 LOW 경고 전까지 쓸 수 있는 시간은 호버 2분 + 순항 약 14분이에요. 호버만 하면 약 7분이에요.
  - 4.1 kg이면 호버 전류가 약 24 A로 늘어서 순항 시간이 10분 정도로 줄어요.
- **자료**:
  - 데이터셋에서 15 kg 이하 전기 기체를 보면 Loong 170(4.5 kg)은 365 Wh로 81 Wh/kg, 100분이에요. KEVA 7.1은 71 Wh/kg, 80분이에요.
  - ArduPilot: "용량/무게 비가 높고 C가 낮은 배터리를 권장. 천이 초기 전압 강하가 문제가 될 수 있다" ([QuadPlane Setup Tips](https://ardupilot.org/plane/docs/quadplane-tips.html)).
  - Molicel P45B 21700 셀: 4500 mAh, 45 A 연속, 70 g, 242 Wh/kg ([cellsaviors](https://cellsaviors.com/cell-database/molicel-p45b)).
  - Li-ion은 전류 피크에 약하지만 오래 머무는 비행에 유리해요 ([Oscar Liang](https://oscarliang.com/how-to-choose-battery-for-quadcopter-multicopter/)).
- **판정**: 개선 필요. 시험기로는 충분하지만, 같은 급 기체보다 에너지가 1/3 수준이에요.
- **권장**:
  - 무게 문제(4번)를 해결한 뒤 6S2P P45B(9 Ah, 약 200 Wh, 약 0.9 kg, 최대 90 A)를 2차 배터리 옵션으로 넣어요.
    - 우리 최대전류 64 A는 셀당 32 A로 정격 이내예요.
    - 다만 무게가 약 +0.4 kg 늘어서 T/W가 더 떨어져요. 그래서 리프트 추진계를 키우는 것과 같이 결정해야 해요.
  - Li-ion을 쓰면 `BATT_LOW_VOLT`과 `Q_M_BAT_VOLT_MIN`을 셀당 3.0~3.2 V 기준으로 따로 계산해요.
  - 첫 시험(T2~T5)은 지금 LiPo가 맞아요. 전압 강하가 작기 때문이에요.
- **우선순위**: 중간

## 7. ESC·프로토콜

- **우리 방식**:
  - 파라미터 표는 `Q_M_PWM_TYPE = 5`(DShot300, "BLHeli_32·AM32"), `INS_HNTCH_MODE = 1`(스로틀 기준)이에요.
  - 부품표는 "20~30A BLHeli_S/AM32 단품"이에요.
  - 리프트 모터 1개 최대전류는 14.6 A로 추정해서, ESC 30 A면 여유 2배예요.
- **자료**:
  - BLHeli_32는 2024년에 개발과 라이선스가 끝났어요. 후속은 AM32예요 ([Oscar Liang](https://oscarliang.com/end-of-blheli_32/), [ArduPilot Discourse](https://discuss.ardupilot.org/t/blheli32-is-no-more-servers-are-down-flashing-is-disabled/118854)).
  - 양방향 DShot은 AM32·Bluejay·BLHeli_32만 지원해요. BLHeli_S 원본은 지원하지 않아요.
  - `INS_HNTCH_MODE = 3`과 `SERVO_BLH_BDMASK`를 쓰면 모터마다 RPM 노치를 걸 수 있어요 ([ESC Telemetry Based Notch](https://ardupilot.org/plane/docs/common-esc-telem-based-notch.html)).
  - 큰 프롭과 낮은 Kv 조합에서는 기본 설정의 BLHeli ESC가 동기를 잃는(desync) 사례가 있어요. demag를 높게 해서 해결했어요 ([ArduPilot Discourse](https://discuss.ardupilot.org/t/does-anyone-build-big-quads-these-days-need-help-with-blheli-32-settings/39148)).
  - 고정익 비행 중 리프트 프롭이 바람에 헛돌면 항력과 기류 교란이 생겨요. ESC 브레이크로 막는 방법이 논의돼요 ([ArduPilot Discourse](https://discuss.ardupilot.org/t/vtol-quadplane-align-brake-props-in-plane-mode/78897)).
- **판정**: 개선 필요. BLHeli_32를 쓸 수 없고, BLHeli_S는 RPM 노치를 못 써요.
- **권장**:
  - 리프트 ESC를 "6S 대응 AM32 30~40 A, 양방향 DShot"으로 고정해요.
  - FC 설정: `SERVO_BLH_BDMASK`(SERVO5~8), `SERVO_BLH_POLES`(모터 극 수), `INS_HNTCH_MODE = 3`, `INS_HNTCH_REF = 1`.
  - AM32 설정: demag 높게, 타이밍 낮게~중간, "brake on stop" 켜기.
  - Pixhawk 계열은 SERVO5~8이 IOMCU 출력이에요. 그래서 BDShot 지원 버전을 확인하거나, 모터를 FMU(AUX) 출력으로 옮겨요.
  - 푸셔는 Throttle(70)이라 Q_M_PWM_TYPE의 적용을 받지 않아요. DShot으로 쓰려면 `SERVO_BLH_MASK`/`SERVO_DSHOT_ESC`를 따로 설정해요.
- **우선순위**: 중간

## 7b. 파라미터 이름·단위 (펌웨어 4.7)

- **우리 방식**: `Q_A_ACCEL_R_MAX`/`P_MAX` = 46000, `Q_A_ACCEL_Y_MAX`처럼 centidegree/s² 값을 써요.
- **자료**:
  - 4.6 → 4.7에서 이름이 `Q_A_ACC_*_MAX`로 바뀌었어요 ([Parameter Name Changes](https://ardupilot.org/plane/docs/common-param-name-changes.html)).
  - 값은 deg/s²로 바뀌면서 100배 작아졌어요. 예: 10" 기준 110000 → 1100 ([Discourse 4.7 초기 튜닝](https://discuss.ardupilot.org/t/initial-tune-parameters-with-v4-7-x/142782)).
  - 현재 튜닝 문서도 "Q_A_ACC_P_MAX: 10" 1100, 20" 500"으로 적어요 ([VTOL Tuning Process](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html)).
- **판정**: 4.7 이상 펌웨어에서는 잘못됨. 이름이 없어서 불러오기에 실패하거나, 사용자가 46000을 그대로 입력할 위험이 있어요.
- **권장**:
  - 파라미터 표에 사용할 펌웨어 버전을 적어요.
  - 4.7 이상이면 `Q_A_ACC_R_MAX = 460`, `Q_A_ACC_P_MAX = 460`, `Q_A_ACC_Y_MAX` ≈ 230으로 바꿔요.
  - 다른 이름 바뀐 항목도 버전 문서와 대조하는 단계를 5-2에 넣어요.
- **우선순위**: **높음** (값 하나 잘못 넣으면 첫 호버가 위험해요)

## 7c. Q_M_THST_HOVER 시작값

- **우리 방식**: 계산값 0.50(T/W 2.0 기준)으로 시작하고 `Q_M_HOVER_LEARN = 2`를 써요.
- **자료**: "Q_M_THST_HOVER: 0.25 또는 예상 호버 추력보다 낮게 (낮은 쪽이 안전)" ([VTOL Tuning Process](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html)).
- **판정**: 개선 필요
- **권장**:
  - 시작값을 0.35로 낮춰요. 학습으로 올라가요.
  - `INS_HNTCH_REF`는 학습 후 실제 값으로 바꿔요.
  - 다른 시작값(INS_GYRO_FILTER 34 Hz, THST_EXPO 0.68)은 문서 표(10" 40 Hz / 0.65, 20" 20 Hz / 0.75) 사이 보간값이라 적절해요.
- **우선순위**: 중간

## 8. 웨더베이닝

- **우리 방식**: `Q_WVANE_*`를 설정하지 않아요. 요는 모터 반토크와 3° 기울임에만 의존해요.
- **자료**: 날개 면적이 커서 바람의 영향을 크게 받아요. 기수를 바람 쪽으로 돌리면 모터 부하가 줄어요. 시작값은 `Q_WVANE_ENABLE = 1`, `Q_WVANE_GAIN = 1`이에요. QLOITER/QLAND/QRTL에서만 동작해요 ([Weathervaning](https://ardupilot.org/plane/docs/quadplane-weathervaning.html)).
- **판정**: 개선 필요
- **권장**: T3 이후(QLOITER가 안정된 뒤)에 `Q_WVANE_ENABLE = 1`, `GAIN = 1`을 추가해요. Q_TRIM_PITCH도 함께 넣어요 (gap_analysis G11).
- **우선순위**: 중간

## 9. 단계별 시험 계획 T0–T8

- **우리 방식**:
  - T0 벤치 → T1 CG·진동 → T2 테더 호버 0.5 m → T3 자유 호버·FFT·QAUTOTUNE → T4 활공 점검 → T5 첫 천이(30 m) → T6 고정익 튜닝·실속 → T7 자동·안전장치 → T8 체공.
  - 단계마다 GO/NG 기준이 있어요.
- **자료**:
  - ArduPilot 순서: 첫 비행(QSTABILIZE) → 초기 튜닝(진동 제거) → QHOVER 시험 → 요 치우침 확인(모터 정렬) → 노치(FFT) → 수동 튜닝 → QAUTOTUNE/QUICKTUNE ([VTOL Tuning Process](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html)).
  - "QHOVER로 이륙하지 말고 QSTABILIZE로 5 m까지 올라간 뒤 바꿔서 시험" ([VTOL Tuning Process](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html)).
  - 첫 이륙은 약 1 m에서 5° 정도 작은 입력을 주고, 진동이 보이면 즉시 착륙한 뒤 PID를 50 % 낮춰요 ([Copter Initial Tuning Flight](https://ardupilot.org/copter/docs/initial-tuning-flight.html)). 공식 문서에는 테더 시험 언급이 없어요.
  - 천이는 QLOITER/QHOVER 이륙 → FBWA, 스로틀 50 % 이상 → QHOVER 복귀 순서예요 ([Flying a QuadPlane](https://ardupilot.org/plane/docs/quadplane-flying.html)).
- **판정**: 대체로 적절. 순서와 로그 기준(VIBE, FFT, 학습 호버값)은 문서와 맞아요.
- **개선점**:
  1. T2 테더 0.5 m(1.5 D)는 지면 효과 영향권이고, 줄이 걸려 뒤집힐 위험이 있어요. 테더는 선택 사항으로 바꿔요. 쓸 경우 중앙 1줄에 1 m 이상 여유를 두고, 기본은 "QSTABILIZE로 1 m 자유 호버"로 해요.
  2. 진동 대응을 "30 % 낮춤"에서 문서 값인 50 %로 바꿔요.
  3. T3에 "요 치우침 점검"(문서 Step 8: RCOU 대각선 쌍 차이, 기울임 각도 재측정)을 독립 항목으로 넣어요.
  4. T1의 무게 게이트(≤ 1.05 × 3.3 kg)는 현재 추정 4.12 kg이면 NG예요. 그래서 4번의 결정을 시험 전에 내려야 한다고 적어요.
  5. T6 실속 시험 전에 `Q_ASSIST_SPEED = -1`로 바꾸고, 끝난 뒤 되돌리는 절차를 넣어요.
  6. T7에 VTOL 모드 중 RC 실패 → QRTL(Q_OPTIONS bit 5) 확인을 넣어요.
- **우선순위**: 중간

---

## 출처 모음

- ArduPilot: [quadplane-tips](https://ardupilot.org/plane/docs/quadplane-tips.html), [quadplane-building](https://ardupilot.org/plane/docs/quadplane-building.html), [vtol-tuning-process](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html), [assisted_fixed_wing_flight](https://ardupilot.org/plane/docs/assisted_fixed_wing_flight.html), [quadplane-transitions](https://ardupilot.org/plane/docs/quadplane-transitions.html), [quadplane-reliability](https://ardupilot.org/plane/docs/quadplane-reliability.html), [airspeed-parameters-setup](https://ardupilot.org/plane/docs/airspeed-parameters-setup.html), [quadplane-weathervaning](https://ardupilot.org/plane/docs/quadplane-weathervaning.html), [quadplane-flying](https://ardupilot.org/plane/docs/quadplane-flying.html), [esc-telem-based-notch](https://ardupilot.org/plane/docs/common-esc-telem-based-notch.html), [param-name-changes](https://ardupilot.org/plane/docs/common-param-name-changes.html), [copter initial-tuning-flight](https://ardupilot.org/copter/docs/initial-tuning-flight.html)
- Discourse·이슈: [circumferential tilt](https://discuss.ardupilot.org/t/circumferential-motor-tilt-for-increased-yaw-authority/83570), [T/W for hybrid VTOL](https://discuss.ardupilot.org/t/recommended-thrust-to-weight-ratio-for-a-hybrid-vtol-uav/80510), [BLHeli32 is no more](https://discuss.ardupilot.org/t/blheli32-is-no-more-servers-are-down-flashing-is-disabled/118854), [big quad BLHeli settings](https://discuss.ardupilot.org/t/does-anyone-build-big-quads-these-days-need-help-with-blheli-32-settings/39148), [align/brake props](https://discuss.ardupilot.org/t/vtol-quadplane-align-brake-props-in-plane-mode/78897), [4.7 initial tune params](https://discuss.ardupilot.org/t/initial-tune-parameters-with-v4-7-x/142782), [GitHub #17617](https://github.com/ArduPilot/ardupilot/issues/17617)
- 기타: [Oscar Liang – End of BLHeli_32](https://oscarliang.com/end-of-blheli_32/), [T-Motor VTOL 추진계 가이드](https://shop.tmotor.com/blog/vtol-propulsion-system-selection-guide), [Molicel P45B](https://cellsaviors.com/cell-database/molicel-p45b), [arXiv 2608.25150 rotor-wing](https://arxiv.org/html/2608.25150), [NTRS rotor-wing hover](https://ntrs.nasa.gov/citations/19950028593), [airplaneacademy pusher](https://airplaneacademy.com/pusher-vs-puller-propeller-aircraft-compared/)
- 내부 데이터: `vtol_docs/vtol_dataset.json` 통계 (디스크 하중 중앙값 235 N/m², 좌우 간격 0.83 D, 앞뒤 간격 1.02 D, 푸셔/리프트 0.82, CG 대칭 0.000, Loong 170 81 Wh/kg)
