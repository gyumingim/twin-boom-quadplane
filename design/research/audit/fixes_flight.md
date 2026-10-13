# 감사 5·7·10번 반영 기록 — `modules/flight.js` (5·6단계)

작성 2026-10-04. 이 작업에서 고친 파일은 `modules/flight.js` 하나뿐이에요. `cad/`, `airframe_design.html`, `flight_test.html`은 건드리지 않았어요.

## 펌웨어 기준
- **ArduPlane 4.7.1 (4.7.x)**. 페이지 맨 위, 파라미터 표 머리글, .param 파일 첫 줄에 적었어요.
- 파라미터 이름 119개를 [4.7.1 공식 파라미터 목록](https://ardupilot.org/plane/docs/parameters-Plane-stable-V4.7.1.html)과 하나씩 대조했어요. 목록에 없는 이름은 0개예요.

## 7번: 파라미터 표
| 항목 | 이전 | 지금 | 근거 |
|---|---|---|---|
| 롤·피치 가속 | `Q_A_ACCEL_R/P_MAX` 46000 (centideg/s²) | `Q_A_ACC_R/P_MAX`. 13"는 460, 15"는 400 (deg/s², 문서 시작값의 50 %) | [이름 변경표](https://ardupilot.org/plane/docs/common-param-name-changes.html), [튜닝 문서](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html), [4.7 토론 "100X reduced"](https://discuss.ardupilot.org/t/initial-tune-parameters-with-v4-7-x/142782) |
| 요 가속 | `Q_A_ACCEL_Y_MAX` | `Q_A_ACC_Y_MAX`. 문서 표 보간값(15"는 56.5) | 튜닝 문서 (10" 67.5, 20" 45) |
| 최대 기울기·속도 | `Q_ANGLE_MAX` 2500, `Q_WP_SPEED` 500, `Q_LAND_SPEED` 50 | `Q_A_ANGLE_MAX` 25, `Q_WP_SPD` 5, `Q_LAND_FINAL_SPD` 0.5 | 4.7.1 목록에는 옛 이름이 없음 |
| 호버 스로틀 시작값 | 0.50 | `Q_M_THST_HOVER` 0.25. 예상 학습값은 따로 표시 | 문서: "0.25 or below expected" |
| 페일세이프 | BATT_FS_LOW_ACT 1, Q_TRANS_FAIL_ACT 0 | BATT_FS_LOW_ACT 6 (Loiter to QLand), Q_TRANS_FAIL_ACT 1 (QRTL), Q_OPTIONS 32 (bit 5: VTOL 중 RC 실패 시 QRTL) | [QuadPlane Safe Operation](https://ardupilot.org/plane/docs/quadplane-reliability.html) |
| 웨더베이닝 | 없음 | `Q_WVANE_ENABLE` 0, T3 이후 1. GAIN 1, HGT_MIN 3 m | [Weathervaning](https://ardupilot.org/plane/docs/quadplane-weathervaning.html) |
| 대기속도계 점검 | 없음 | `ARSPD_OPTIONS` 11 (bit 0+1+3), `ARSPD_WIND_MAX` = max(8, Vs), `WARN` = 0.7배 | [Airspeed](https://ardupilot.org/plane/docs/airspeed.html), 4.7.1 목록 |
| 천이 속도 | ASSIST = MIN − 2 | AIRSPEED_MIN = ceil(1.3·Vs) (조건 ≥ 1.25·Vs). Q_ASSIST_SPEED = MIN − 3, 단 1.05·Vs 이상. T6 실속 시험 때만 −1 | [Airspeed Parameters Setup](https://ardupilot.org/plane/docs/airspeed-parameters-setup.html), Safe Operation |
| ESC·노치 | DShot300 "BLHeli_32", 노치 MODE 1 | AM32 양방향 DShot: SERVO_DSHOT_ESC 1, SERVO_BLH_BDMASK 240, POLES 28 (확인 필요). INS_HNTCH_MODE 3, REF 1, FREQ = 0.8 × 호버 1P, BW = FREQ/2, OPTS 2. PWM ESC를 쓸 때의 대안도 적음 | [ESC Telemetry Notch](https://ardupilot.org/plane/docs/common-esc-telem-based-notch.html), [DShot ESCs](https://ardupilot.org/plane/docs/common-dshot-escs.html), [AM32](https://am32.ca/), [BLHeli_32 종료](https://oscarliang.com/end-of-blheli_32/) |
| 파라미터 파일 버전 관리 | `quadplane_b1800.param` | `qp_b{b}_fw4.7.1_{해시}.param`. 헤더에 펌웨어·설계·내용 해시(FNV-1a)를 넣음. git 보관·비교·태그 절차는 5-2c에 있음 | 감사 3·4번 |

## M5015 호버 스로틀 (5-0)
- 설계 페이지 `G.lift`의 M5015 프리셋(KV220, 12S, 기준 15", 3.25 kgf)을 그대로 써요. 프리셋이 없으면 같은 식으로 직접 계산해요.
- b = 1800/2200, 4.4 kg, 15" 기준
  - 최대추력 31.9 N/모터, 추력/무게 2.95
  - 예상 Q_M_THST_HOVER 0.34, 호버 RCOU 약 56~63 %(1500은 64~73 %)
  - 호버 1P 61.6 Hz
- b = 1500에서는 기하 한계 때문에 13"를 써요.
  - 23.9 N/모터, 추력/무게 2.22, 예상 0.45
- **위험**: KV220을 6S로 돌리면 약 1.4 kgf/모터로 떨어져요. 이때 추력/무게는 약 1.26이라 호버할 수 없어요. 페이지에 빨간 경고로 넣었어요.
- 사양 출처
  - KV220, 12S, 1862 프롭: Fighter VTOL 구성 ([3DXR](https://www.3dxr.co.uk/fixed-wing-c27/fixed-wing-kits-c105/make-fly-easy-mfe-fighter-2430mm-wingspan-vtol-p4609))
  - MFE 12S 40A ESC: 40/60 A, 53 g, 신호 방식은 공개 안 됨 ([MFE](https://www.makeflyeasy.com/index.php/mfe-12s-40a%E7%94%B5%E8%B0%83/))
  - 무게: MFE가 공개하지 않아 동급 MAD 5015 값을 썼어요 ([MAD](https://mad-motor.com/products/mad-components-5015-ipe-v3))
  - 3.25 kgf: 사용자 값

## 5·10번: 실물 시험
- **5-7 리그·추력대**
  - 장비표와 추력대 그림이 있어요. 프롭을 거꾸로 달고 기둥 높이를 1 D 이상으로 해요.
  - T0 계산기: 실측 추력으로 추력/무게, 예상 THST_HOVER, RCOU를 계산해요.
  - 테더는 붐 끝 4줄 대신 CG 아래 1줄, 높이 최대 1 m로 바꿨어요.
- **T0~T3 재작성**
  - T0: 벤치 시험 + RPM 확인 + 추력대 시험. GO 조건은 추력 ≥ 설계의 0.9배예요.
  - T1: 묶어 둔 상태로 CG, 모터 정렬, 탭 시험, 스로틀 램프 FFT를 해요.
  - T2: 줄 1개 테더 호버. 진동이 나면 게인을 50 % 낮춰요. YOut ≤ 0.1을 봐요.
  - T3: QSTABILIZE로 5 m까지 올린 뒤 QHOVER로 바꿔요. 노치 효과는 −20 dB를 기준으로 봐요. 웨더베인을 켜요.
- **T6·T7 변경**
  - T6에 ASSIST −1 절차를 넣었어요.
  - T7에 VTOL 중 RC 실패 시 QRTL, 배터리 Loiter to QLand, 천이 실패 시 QRTL 확인을 넣었어요.
- **5-8 붐 공진**
  - 탭 시험 방법: LOG_DISARMED와 IMU 배치 로그 FFT를 쓰거나, 휴대폰 소리 앱을 붐에 붙이지 않고 대서 재요.
  - 합격 기준
    - 반복 산포 ≤ 5 %
    - 실측/설계 0.8~1.2
    - 1P/fn ≥ 1.4 또는 ≤ 0.8
    - SPIN_MIN 1P/fn ≥ 1.15
    - VIBE < 30
    - 노치 −20 dB
  - 계산기가 있어요.
- **5-9 모터 정렬**
  - 프롭 끝 높이로 기울기를 재요: asin(Δh/D). 목표는 바깥 3 ± 0.5°, 앞뒤 0 ± 0.5°, 4개 차이 ≤ 0.5°예요.
  - 로그 계산기: RCOU 반시계·시계, 앞·뒤, 좌·우 차이 ≤ 5 %, YOut ≤ 0.1을 확인해요.

## 시험
- node로 `airframe_design.html`의 현재 스크립트와 `flight.js`를 불러 b = 1500/1800/2200을 렌더링했어요. 모두 오류가 없고 NaN·undefined도 0이에요. 태그 짝도 맞아요.
- 계산기 7종은 예시 입력으로 동작을 확인했어요.
- 예전 `flight_test.html` 스크립트 사본으로도 렌더링이 돼요. 다만 그 사본은 오래돼서 13", 4.4 kg 이전 값이에요. 다시 생성해야 해요.

## 남은 확인 (사람)
1. 보유 M5015 라벨의 KV와 사용할 배터리 셀 수를 확인해요. KV220이면 12S가 필요해요.
2. 리프트 ESC를 정해요.
   - MFE 12S 40A가 PWM 전용이면 5-4의 대안 설정(MODE 1)을 써요.
   - 12S AM32 ESC를 쓰면 BDShot 지원을 확인해요.
3. `SERVO_BLH_POLES`: 자석을 세어 확인해요. 지금 28은 가정값이에요.
4. FC 보드가 MAIN(IOMCU) 출력에서 BDShot을 지원하는지 확인해요.
5. `flight_test.html`을 다시 생성해요. 담당은 통합 담당이에요.
