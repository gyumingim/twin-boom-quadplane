# 노션(PNUAV 23회 대회 페이지) 분석 — 전방 모터 단서

출처: https://app.notion.com/p/2025-289110946483802d9957ff7653d2620f (Notion 공개 API로 본문·첨부 확인, 2026-10-04)

## 확인된 사실
- 기체: **MFE Fighter VTOL 4+1** (전폭 약 3 m라고 적혀 있음 — 제조사 공식 2430 mm, 최대이륙중량 13.1 kg)
  → 앞서 나온 "13 kg"은 이 기체 무게에서 나온 숫자.
- 비행제어: Pixhawk 6X, ArduPilot 4.8.0 Beta
- 배터리: **12S** (6S 두 개 직렬, `flight_battery.m`), `BATT_CAPACITY 22000` mAh, `BATT_LOW_VOLT 40`
- 전진 모터 출력: `SERVO3_FUNCTION 70` (Throttle) — 전진 모터 1개
- 리프트: `Q_FRAME_CLASS 1, Q_FRAME_TYPE 1` (쿼드 X), 출력 9~12 (`SERVO9..12_FUNCTION 33..36`)
- 호버 스로틀 학습값 `Q_M_THST_HOVER 0.586` (약 13 kg, 12S, Fighter 순정 리프트 모터 기준)
- `Q_ASSIST_SPEED 12`, `ARSPD_FBW_MIN 10`, `ARSPD_FBW_MAX 25`, `TRIM_THROTTLE 45`, `Q_TRANSITION_MS 4000`
- ESC는 일반 PWM (`Q_M_PWM_TYPE 0`, DShot 미사용), `SERVO_BLH_POLES 14`

## 확인 못 한 것
- **전방(전진) 모터의 모델명은 노션 어디에도 없음.** "모터" 토글 사진은 그리퍼용 서보(ST3025), 기체 외부·내부 사진에도 모터 라벨이 보이지 않음.
- 따라서 전진 모터 = **Fighter VTOL 순정 전진 모터**로 추정 → 모델은 MFE 키트 사양 조사(`pusher_candidates.md`)로 확정.

## 우리 설계에 주는 의미
- 그 모터는 **12S 시스템**에서 쓰던 것. 우리 리프트(T-MOTOR MN501-S 360KV)는 **6S**.
  - 12S용 모터를 6S로 돌리면 회전수가 약 절반 → 같은 프롭이면 추력 약 1/4. 우리 푸셔 프롭은 8~9"로 제한돼 큰 프롭으로 보상하기도 어려움.
  - 선택지: (a) 전진 모터만 12S로 따로(배터리 2개 운용, 복잡), (b) 6S용 전진 모터를 새로 구입, (c) 리프트까지 12S 체계로 통일(리프트 모터 교체 필요). 결정 필요.
- Fighter 파라미터(가속 한계, 호버, 전환 시간)는 13 kg·3 m급 값이라 우리 5 kg급 기체에 그대로 쓰지 않는다. 참고값으로만.
