# Galaxy S24 (SM-S921N) IMU 실측 — 2026-10-13

기기: SM-S921N, Android 16, 보드 s5e9945 (Exynos 2400 — `ro.product.board` 로 확인).
방법: 측정 전용 앱 `s24_imu_test/` (registerListener samplingPeriodUs=0 = FASTEST, HIGH_SAMPLING_RATE_SENSORS 권한, HandlerThread 우선순위 URGENT_DISPLAY, 화면 켜짐, 포그라운드 액티비티, USB 연결·충전 중). 15 s 측정, 첫 1 s 버림.
- rate = 센서 이벤트 타임스탬프 기준 Hz, dt = 연속 타임스탬프 간격, deliveryLatency = 앱 수신 시각(elapsedRealtimeNanos) − 이벤트 타임스탬프.
- 빌드: WSL 에서 `bash build.sh` (Gradle 없이 platform-35 + build-tools 35, StereoDepthSeg 방식). 설치: platform-tools adb.

## 결과

| 센서 (칩) | 속도 | 간격 p50 / p99 / 최대 (ms) | 앱 도착 지연 p50 / p99 / 최대 (ms) — 기본 | 같은 값 — adb 설정 뒤 |
|---|---|---|---|---|
| 가속도계 (ST LSM6DSV) | **500 Hz** | 2.000 / 2.002 / 2.004 | 1.19 / 4.23 / 11.3 | 0.77 / 2.98 / 9.1 |
| 자이로 (ST LSM6DSV) | **500 Hz** | 2.000 / 2.002 / 2.004 | 1.12 / 4.02 / 12.8 | 0.77 / 3.01 / 9.1 |
| 게임 회전벡터 (삼성 융합) | 125 Hz | 8.00 / 8.01 / 8.01 | 0.98 / 3.60 / 11.2 | 0.64 / 2.60 / 6.0 |
| 회전벡터 (삼성 융합) | 125 Hz | 8.00 / 8.01 / 8.01 | 0.96 / 3.80 / 11.2 | 0.63 / 2.60 / 6.0 |
| 선가속도 | 125 Hz | 8.00 / 8.01 / 8.36 | 1.01 / 3.82 / 11.2 | 0.61 / 2.57 / 5.9 |
| 지자기 (AKM AK09918C) | 125 Hz | 8.00 / 8.01 / 8.01 | 1.79 / 4.44 / 9.3 | 1.37 / 3.41 / 9.1 |
| 기압계 (ST LPS22DF) | **12.5 Hz** | 80.0 / 80.1 / 80.1 | 2.50 / 4.40 / 5.1 | 0.80 / 2.71 / 2.8 |

adb 설정 (루트 없음): 배터리 최적화 예외 (`dumpsys deviceidle whitelist +pkg`), 앱 대기 버킷 예외, 백그라운드 실행 허용 (appops), 충전 중 화면 켜짐 (`stay_on_while_plugged_in 7`), Fixed Performance Mode (`cmd power set-fixed-performance-mode-enabled true` — 받아들여짐, 측정 뒤 다시 끔).

## 해석
- 센서 타임스탬프 간격은 하드웨어 FIFO 기준이라 매우 고름 (2.000 ± 0.004 ms). **흔들리는 것은 앱에 도착하는 시점** (p99 3~4 ms, 최대 9~13 ms).
- 기압계는 12.5 Hz 뿐 → 폰 고도 추정은 가속도와 합치는 필터가 필요.
- 15 s · 정지 · 화면 켬 · 포그라운드 조건이다. 백그라운드 서비스, LTE·영상 동시, 발열, 장시간 (10 분+) 에서는 더 나빠질 수 있음 (추정) — 앞으로 잴 것. 예전 기기 문헌의 수십~수백 ms 정지는 15 s 안에서는 안 나옴.
- 결론은 그대로: 폰은 바깥 루프 (10~50 Hz), 자세 루프는 STM32 (`ANDROID_REALTIME.md`).

## 2차 측정 (같은 날 15:4x) — 받는 방식 비교 (가속도·자이로, 500 Hz, 정지, 화면 켬)

| 방식 | 시간 | 도착 지연 p50 / p99 / 최대 (ms) |
|---|---|---|
| 자바 리스너 (기본) | 15 s | 0.70 / 2.84~3.16 / 35 (다른 회차 1.4 / 4.8 / 44) |
| 자바 + Fixed Performance Mode | 15 s | 0.92 / 1.93 / 6.6 |
| C++ NDK ASensorEventQueue + 스레드 nice −10 | 15 s | 0.47 / 2.03 / 7.5 |
| **C++ NDK + nice −10 + Fixed Performance** | 15 s | **0.39 / 1.43 / 3.9** |
| C++ NDK + nice −10 + Fixed Performance | **120 s** | 0.49 / 3.10 / **44.1** |

- SensorDirectChannel (공유 메모리): S24 가속도·자이로 **지원 안 함** (highest level 0). 지원하는 것은 삼성 VDIS·SuperSteady 자이로 (125 Hz) 뿐.
- nice −19 도 적용됨 (루트 없이). 하지만 −10 과 차이 없음.
- 결론: 평균·99 % 는 FC 급에 가까워짐 (0.4 / 1.4~3 ms). **최대값은 시간을 길게 잴수록 40 ms 대가 나옴** — 루트 없이 막을 수 없는 꼬리. 자세 루프는 STM32 유지.
