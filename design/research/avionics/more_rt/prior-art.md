# 다른 사람들이 실제로 한 것: 폰 자세 제어의 선행 사례와 옮겨 올 수 있는 방법 (prior-art)

- 작성: 2026-10-14, 조사 담당(서브에이전트). 이 파일만 새로 만들었다. 폰은 건드리지 않았다.
- 먼저 읽은 것: `LATENCY_OPTIMIZE.md`(+`_review`), `LATENCY_KNOBS.md`, `ANDROID_REALTIME.md`, `ANDROID_RT_API.md`, `ANDROID_RT_COMMUNITY.md`, `PHONE_FC_PROJECTS.md`, `PHONE_FC_SETUP.html`, `S24_IMU_MEASURED.md`.
  이미 한 것(NDK, AAudio FIFO 스핀, cpu9, nice, FPM, 무선 끔, ADPF·Sustained·DirectChannel 가속도/자이로, Lock Task·키오스크, 포그라운드 서비스, 앱 21개 끄기, 루트·PREEMPT_RT·CHRE·DSP 불가)은 다시 제안하지 않았다.
- 표기: **확인** = 출처 원문이나 AOSP 소스에서 직접 확인. **추정** = 측정·원문이 없어 미루어 본 것. **불가** = 막힌 길. **[루트]** = 루트·부트로더 해제가 필요(S24 국내판은 사실상 불가로 본다).
- 레딧: 이번에도 검색에 레딧 스레드가 하나도 나오지 않았다(`site:reddit.com` 결과 0). 레딧 의견은 이 문서에 없다.

---

## 0. 요약: 상위 후보 (먼저 해 볼 순서)

| 순위 | 후보 | 고치는 것 | 루트 | S24 가능성 | 한 줄 실험 |
|---|---|---|---|---|---|
| 1 | **FPM을 끈 상태에서 최선 조합(r12)을 다시 재기** + "USB를 뽑아도 FPM이 남는가" 확인 | b | 아니오 | 확인(소스상 가능) | r12 설정에서 FPM 끔 5분 대 켬 5분, 그리고 FPM을 켠 뒤 USB를 뽑고 5분 |
| 2 | **Shizuku**(shell 권한 서비스)로 비행 중 PC 없이 `cmd power`, `settings`, `cmd connectivity` 실행 | b, e | 아니오 | 추정(널리 쓰임, S24 실기 미확인) | USB adb로 Shizuku 시작, 뽑은 뒤 앱에서 FPM 켜고 rc 확인 |
| 3 | **Galaxy Performance SDK(SPerf)**: CPU 최소 클럭, C-state 끄기(`TYPE_CPU_AWAKE`), 프로세스 코어·우선순위 | b, c | 아니오 | 추정(2020년 SDK, S24 지원 미확인) | `SPerf.initialize()` 반환값, 그다음 r12 설정을 FPM 대신 SPerf로 |
| 4 | **VDIS 자이로 DirectChannel을 함께 받아 40 ms 멈춤의 위치 가리기(+예비 자이로)** | a | 아니오 | 확인(지원함, 우리 측정) / 멈춤 여부 미확인 | 주 자이로(소켓)와 VDIS 자이로(공유 메모리)를 동시에 5분, 멈춘 시각 비교 |
| 5 | **진짜 지연 = 센서 타임스탬프 자체의 늦음 + 우리가 잰 전달 지연**. 같은 판에 STM32 IMU를 붙여 두드리기 시험 | 측정 보정 | 아니오 | 확인(방법) | STM32 IMU와 폰을 한 판에 묶고 툭 쳐서 두 신호의 시간차 교차상관 |
| 6 | **멈춤을 견디는 추정·제어**: PX4 EKF2식 지연 지평선 + 출력 예측기, Bremen식 비균등 표본 PID | a | 아니오 | 확인(사례 있음) | SITL에 42 ms 멈춤을 넣고 기존 필터 대 지연 지평선 필터 비교 |
| 7 | **STM32 IMU를 USB로 폰에 보내 폰 센서 경로를 우회**(또는 멈춤 때만 대체) | a, d | 아니오 | 추정(USB 경로 지터 미측정) | STM32가 1 kHz로 IMU 보냄, 폰 FIFO 스레드에서 usbfs로 받아 도착 지연 분포 측정 |
| 8 | **dumpsys sensorservice "Previous Registrations" + 폰 안의 "시스템 추적" 앱**으로 멈춤 순간의 원인 잡기(PC 없이도 됨) | a | 아니오 | 확인(기능 존재) | 5분 측정 직후 dumpsys 저장, 멈춘 시각 ±1 s에 다른 앱의 센서 등록·해제가 있었는지 대조 |
| 9 | **Device Owner의 SystemUpdatePolicy 동결(최대 90일)** + 개발자 옵션 "자동 시스템 업데이트" 끔 + 방해 금지 | e | 아니오 | 추정(삼성은 보안 업데이트 예외 가능) | 공장 초기화한 예비 폰 상태에서 `dpm set-device-owner` 후 정책 적용, 업데이트 알림 여부 관찰 |
| 10 | (구조 변경) **STM32를 USB 호스트로, 폰을 액세서리(AOA)로**: STM32가 폰에 전원 공급 + adb 명령(FPM 등)도 직접 | b, c, d | 아니오 | 추정(구현 비용 큼) | 보류. 2·3번이 안 될 때만 |

결론 먼저:
- **(a) 40 ms 멈춤은 앱 쪽 설정으로 없앤 사례를 찾지 못했다.** 선행 사례들(Bremen, Polito, AndroCopter)은 모두 "막지 못하고 견디게" 만들었다(6번). 새로 할 수 있는 것은 원인 위치를 더 좁히는 것(4·8번)과 우회(7번)다.
- **(b)는 생각보다 쉬울 수 있다.** AOSP 소스로 보면 FPM은 adb 세션에 묶인 설정이 아니라 Power HAL에 한 번 보내는 모드 명령이다(1번). 게다가 FPM이 스핀 조합에서 효과가 있는지 자체가 아직 측정되지 않았다.
- **이미 한 것의 결론을 뒤집거나 고쳐야 하는 증거가 3개 있다**(5절).

---

## 1. 새로 찾은 실제 사례 (기존 `PHONE_FC_PROJECTS.md`에 없던 것)

| 사례 | 폰 / 구조 | 지연·지터 대책 | 수치 | 결과 | 출처 |
|---|---|---|---|---|---|
| **Bremen ICUAS 2017 "Advanced PID attitude control of a quadcopter using asynchronous android flight data"** (Alsharif, Arslantas, Hölzel) | 루트 없는 폰이 제어기 + IMU, DJI F450, 외부 IMU 없음 | **비균등 표본(non-uniformly distributed data)을 고려한 PID** + 적분 와인드업 방지 + 미분 킥 방지. 박사논문에서 LQI도 추가 | 초록에 ms 값 없음(본문 접근 실패) | "데이터 비동기성과 모델 불확실성에도 두 제어기 모두 안정화" | [논문 서지](https://sindex.sdl.edu.sa/esploro/outputs/conferenceProceeding/Advanced-PID-Attitude-Control-of-a/9912304808331), [Bremen 박사논문](https://media.suub.uni-bremen.de/handle/elib/1421) |
| **Univalle / KU Leuven "Fast MPC on a Smartphone-based Flight Controller"** (~2019) | LG Nexus 5X(SD808), Android 8.0. "폰은 **Android Open Accessory** 프로토콜을 지원해야 한다" | CasADi로 C 코드 생성 → JNI. Java 최적화기(JOptimizer) 대신 네이티브 | MPC 1회 풀이 평균: Java 40.36 ms, CasADi 선형 **3.82 ms**, 비선형 **6.95 ms**. 표본 주기 10 ms | **시뮬레이션만**(실비행 아님) | [KU Leuven PDF](https://lirias.kuleuven.be/server/api/core/bitstreams/ead9655f-bb8f-4d53-bbfa-b868b6143198/content) |
| 같은 그룹 ICUAS 2017 "Altitude and attitude cascade controller for a smartphone-based quadcopter", 2017 "Optimal and robust controllers…" | 폰이 자세·고도 캐스케이드, 칼만 필터 | 폰 센서의 단점 때문에 칼만 필터로 상태 추정 | 공개 요약에 수치 없음 | 비행 결과는 원문 미확인 | [IEEE 8276392](https://ieeexplore.ieee.org/document/8276392), 위 PDF 참고문헌 [5][6] |
| **arXiv 2501.10752 (2025) "Quadcopter Position Hold … Smartphone-based Flight Computer"** | 저가 Android 폰 + Arduino MCU가 FC | 폰 카메라 광류(Shi-Tomasi + Lucas-Kanade)로 위치 유지. 자세 루프 위치·주기는 본문에 명시 없음 | 카메라 **20–30 Hz**, 저가 폰 GNSS **1 Hz** | 위치 유지 "수용 가능" | [arXiv 2501.10752](https://arxiv.org/pdf/2501.10752) |
| **Tab5-ADB (ESP32-P4)** | 마이크로컨트롤러가 USB 호스트로 **ADB 프로토콜**을 직접 구현해 폰에 셸 명령 실행(PC 없음) | — | — | 동작하는 펌웨어 공개 | [Hackster](https://www.hackster.io/hiroki_kawakami/m5stack-tab5-android-console-cc265b) |
| **arXiv 1611.08520 (2016) 모바일 지연 해부** | Samsung S7, Nexus 6P, S4. 폰과 MPU-6050 기준 자이로를 한 판에 묶어 움직임 | — | S7: **센서 이벤트 타임스탬프 자체가 기준 자이로보다 평균 5.8 ms 늦음**, 콜백은 타임스탬프 뒤 평균 6.4 ms. S4는 훨씬 큼 | 측정 연구 | [arXiv 1611.08520](https://arxiv.org/pdf/1611.08520) |

못 찾은 것: 2022년 이후 최신 플래그십에서 폰이 자세 루프를 돌리며 **최악 지연을 ms 단위로 공개한** 비행 사례. PX4·ArduPilot을 Android 폰에 NDK로 올린 사례도 못 찾았다(PX4 문서는 FC + 동반 컴퓨터 구조만 다룸, [PX4 아키텍처](https://docs.px4.io/v1.16/en/concept/px4_systems_architecture)). 폰 IMU로 균형 로봇을 돌린 공개 사례도 찾지 못했다(찾은 것은 모두 폰 = 리모컨).

---

## 2. 후보 방법 상세

### 2.1 FPM은 adb 세션에 묶이지 않는다: 끈 상태에서 다시 재기, 뽑은 뒤에도 남는지 보기 (b)
- **원리 (확인, AOSP 소스)**: `cmd power set-fixed-performance-mode-enabled`는 `IPowerManager.setPowerModeChecked(MODE_FIXED_PERFORMANCE, …)`를 부르고, 이것은 `DEVICE_POWER` 권한만 검사한 뒤 `nativeSetPowerMode()`로 Power HAL에 모드를 한 번 보낸다. adb 연결 상태를 보는 코드는 없다. 실패하면 "Power HAL AIDL is not implemented"를 출력하는데 우리 기기는 rc=0이었다.
  - [PowerManagerShellCommand.java](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/power/PowerManagerShellCommand.java), [PowerManagerService.java](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/power/PowerManagerService.java) (`setPowerModeChecked`)
  - 공식 문서: 클럭 상·하한을 고정할 뿐 코어 선택 같은 동적 동작은 그대로이며, 열 상태는 지켜 주지 않는다. [Fixed Performance Mode](https://developer.android.com/games/optimize/adpf/fixed-performance-mode)
- **추정**: USB를 뽑아도 재부팅 전까지는 유지될 것이다. 다만 삼성 Power HAL이 화면 꺼짐·열 이벤트에서 모드를 풀 수 있다(미확인).
- **더 중요한 점 (확인, 우리 기록)**: FPM 효과를 잰 것은 ALooper 방식 15 s뿐이다(`S24_IMU_MEASURED.md`: NDK+nice 0.47/2.03/7.5 → +FPM 0.39/1.43/3.9). **스핀·AAudio FIFO 조합(r04~r13)은 전부 FPM을 켠 채로만 쟀다.** 스핀이 코어를 계속 깨워 두므로 FPM이 하는 일의 상당 부분을 이미 하고 있을 수 있다(추정). 그렇다면 (b) 문제는 없어진다.
- 루트: 아니오. S24: 확인(rc=0).
- 효과: 추정. 비용: 측정 2회. 위험: 없음.
- **실험**: ① r12 설정에서 FPM 끔/켬을 번갈아 5분씩 2쌍. ② FPM을 켠 뒤 USB를 뽑고 5분(앱이 끝에 결과를 파일로 저장) → 다시 꽂아 ①의 켬과 비교.

### 2.2 Shizuku: 한 번 켜 두면 재부팅 전까지 앱이 shell 권한 명령을 쓸 수 있다 (b, e)
- **원리 (확인)**: Shizuku는 adb(USB, 또는 Android 11+ 무선 디버깅)로 shell 권한 서버 프로세스를 한 번 띄운다. 그 뒤에는 PC 없이 앱이 이 서버를 통해 shell 권한으로 시스템 API·명령을 쓴다. 공식 안내: 무선 디버깅 방식은 컴퓨터가 필요 없고, **재부팅할 때마다 다시 시작해야 한다**. "USB 디버깅"이나 개발자 옵션을 끄면 안 되고, Android 11+는 "adb 권한 승인 시간 제한 사용 안 함"을 켜라고 한다.
  - [Shizuku 사용자 안내](https://shizuku.rikka.app/guide/setup/), [Total Commander의 Shizuku 안내](https://www.ghisler.com/shizuku.htm)
- 비행에 쓰는 법(추정): 비행 전 PC나 무선 디버깅으로 Shizuku 시작 → 무선 끔 → 비행 앱이 Shizuku로 `cmd power set-fixed-performance-mode-enabled true`, `cmd connectivity airplane-mode enable`, `settings put …`, `am kill-all`, `cmd appops …`를 실행. shell UID는 `DEVICE_POWER`를 가진다(adb에서 FPM이 rc=0이었으므로 확인).
- 무선 디버깅은 Wi-Fi 연결이 있어야 짝짓기·시작이 된다("페어링 서비스 검색에 로컬 네트워크 접근 필요"). 비행장에서는 USB adb 시작이 낫다(추정).
- 루트: 아니오. S24: 추정(One UI에 대한 특이 사항은 문서에 없음).
- 효과: FPM 등 adb 전용 설정을 비행 중에도 켤 수 있다. 앱이 비행 직전에 상태를 다시 확인하고 다시 걸 수도 있다.
- 비용·위험: shell 권한 서버가 늘 떠 있어 보안 위험(비행 전용 폰이면 감수 가능). 서버가 죽으면 다시 켤 수 없다 → 비행 전 점검 항목에 넣는다.
- **실험**: USB adb로 Shizuku 시작 → USB 뽑음 → 비행 앱에서 FPM 켜기 rc 확인 → 2.1의 측정.

### 2.3 Galaxy Performance SDK (SPerf): 삼성이 앱에 연 클럭·C-state·코어 제어 (b, c)
- **원리 (확인, 삼성 문서)**: `com.samsung.sdk.sperf`. `SPerf.initialize(context)` → `PerformanceManager.getInstance().start(CustomParams)`. 권한은 INTERNET만(시스템 데몬과 소켓 통신). `CustomParams.add(type, level, timeoutMs)`의 종류:
  - `TYPE_CPU_MIN`(0–4), `TYPE_CPU_MAX`, `TYPE_GPU_MIN/MAX`, `TYPE_BUS_MIN/MAX`(메모리 버스), `TYPE_CPU_CORE_NUM_MIN`
  - **`TYPE_CPU_AWAKE`: "C-state를 꺼서 CPU를 깨어 있게 함"**. 루트 없이 `/dev/cpu_dma_latency`와 같은 효과를 내는 유일한 길로 보인다(추정).
  - **`TYPE_TASK_AFFINITY`**(성능 코어/절전 코어), **`TYPE_TASK_PRIORITY`**(0 = 최고, 프로세스 단위 `doBoostForPid()`)
  - `SPerfListener`: 열 상태 알림
  - [개요](https://developer.samsung.com/galaxy-performance/overview.html), [CustomParams](https://developer.samsung.com/galaxy-performance/api-reference/com/samsung/sdk/sperf/CustomParams.html), [프로그래밍 안내](https://developer.samsung.com/galaxy-performance/programming-guide.html), [API 목록](https://developer.samsung.com/galaxy-performance/api-reference)
- 한계 (확인): SDK 1.0.0은 2020-05-15판 그대로이고, "2020년 3월 이후 Android 10+ 대부분의 갤럭시"에서 지원된다고만 적혀 있다. 삼성 포럼에 "Exynos 2100에서 최대 클럭 제한이 큰 코어 하나에만 먹혔다"는 보고가 있었다(검색 요약으로 확인, 글은 지금 404). 원문: [삼성 포럼 글](https://forum.developer.samsung.com/t/samsung-performance-sdk-only-has-effect-on-the-most-powerful-cores/12621)
- S24·One UI 8 지원: **미확인**. 데몬이 없어졌을 수 있다(추정).
- 효과: 되면 FPM을 대신하고 비행 중에 앱 혼자 켤 수 있다. `CPU_AWAKE`는 스핀 없이 idle 탈출 지연을 줄일 수 있다(→ 발열 절충, 추정). 측정 없음.
- 비용: jar 하나, 반나절. 위험: 낮음(타임아웃이 지나면 자동 해제).
- **실험**: `initialize()` 반환값과 `start()` 반환값(0/−1)을 확인한다. 되면 r12 설정에서 FPM 대신 `CPU_MIN=4 + CPU_AWAKE`로 5분, 그리고 스핀 끔 + `CPU_AWAKE`로 5분(발열 비교).

### 2.4 VDIS 자이로 DirectChannel을 같이 받아 멈춤 위치 가리기, 예비 자이로로 쓰기 (a)
- 근거 (확인, 우리 측정 `S24_IMU_MEASURED.md`): S24에서 DirectChannel은 가속도·자이로는 안 되지만 **삼성 VDIS·SuperSteady 자이로(125 Hz)는 지원한다.**
- 원리: DirectChannel은 HAL이 공유 메모리에 직접 쓰는 경로다. SensorService의 소켓(BitTube) 전달을 거치지 않는다([SensorDirectChannel](https://developer.android.com/reference/android/hardware/SensorDirectChannel)).
  - 주 자이로가 42 ms 멈출 때 VDIS도 같이 멈춘다 → 원인은 허브·HAL 쪽이다.
  - VDIS는 계속 들어온다 → 원인은 SensorService·소켓 쪽이다. 이 경우 그 시간 동안 VDIS를 예비 자이로로 쓸 수 있다(125 Hz, 추정).
- 루트: 아니오. S24: 지원은 확인, 멈춤 행동은 미확인.
- 비용: 측정 앱에 채널 하나 추가(하루). 위험: 없음.
- **실험**: 무선을 켠 상태에서 r13 설정 + VDIS DirectChannel(공유 메모리를 FIFO 스레드에서 폴링)으로 5분 × 3회. 멈춘 시각마다 VDIS의 마지막 표본 시각을 비교한다.

### 2.5 "전달 지연"만 쟀다: 타임스탬프 자체의 늦음을 따로 재기 (측정 보정, 결론 보정)
- 근거 (확인): S7에서 **센서 이벤트 타임스탬프 자체가 실제 움직임(기준 MPU-6050)보다 평균 5.8 ms 늦었다**([arXiv 1611.08520](https://arxiv.org/pdf/1611.08520) 2장·표 2). 센서 칩 안의 저역 필터와 허브 처리 때문으로 보인다(추정).
- 우리 지표는 `수신 시각 − event.timestamp`다. 그래서 이 늦음은 들어 있지 않다. 실제 "움직임 → 앱" 지연은 0.45 ms가 아니라 그보다 수 ms 클 수 있다(추정). LSM6DSV의 필터 설정은 삼성이 정하므로 앱이 바꿀 수 없다.
- 이것은 자세 루프 위상 여유에 직접 들어간다. SITL에 넣는 지연값도 이것을 더해야 한다.
- 루트: 아니오. 비용: STM32 보드가 온 뒤 하루.
- **실험**: 폰과 STM32 IMU를 한 판에 단단히 묶는다. 판을 툭 치거나 손으로 빠르게 돌린다. STM32 쪽 시각을 USB로 폰 시계에 맞춘 뒤(2.7의 시각 동기화) 두 자이로 신호를 교차상관해 시간차를 구한다.

### 2.6 멈춤을 견디게 만들기: 지연 지평선 추정기, 비균등 표본 제어 (a)
- 선행 사례 (확인): Bremen 그룹은 루트 없는 폰 IMU로 F450을 안정화했다. 방법은 "비균등 표본을 고려한 PID + 와인드업·미분 킥 처리"다(1절 표).
- 옮길 수 있는 표준 구조 (확인): PX4 EKF2는 측정을 **지연된 "융합 시간 지평선"**에서 융합하고, 버퍼에 쌓은 IMU로 **상보 필터가 현재 시각까지 상태를 앞으로 밀어 준다**(출력 예측기). 지평선 길이는 `EKF2_DELAY_MAX`로 정한다. [PX4 EKF2 문서](https://docs.px4.io/v1.16/en/advanced_config/tuning_the_ecl_ekf)
- VR 쪽도 같은 생각을 쓴다. Cardboard 헤드 트래커는 "원하는 시각의 예측 자세"를 돌려주는 API다(칼만 필터 + 자이로 예측). [Cardboard Head Tracker](https://developers.google.cn/cardboard/reference/c/group/head-tracker), [Smus: 센서 융합과 예측](https://smus.com/sensor-fusion-prediction-webvr)
- 우리에게(추정): 42 ms 동안은 새 IMU가 없다. 그러니 "지연 보상"만으로는 부족하고, **마지막 각속도 + 모터 명령 기반 모델로 외삽**해야 한다. 멈춤이 끝나면 21개 묶음을 타임스탬프 순으로 다시 적분해 따라잡는다. 멈춤 동안 제어 이득을 낮추는 것(gain scheduling)도 함께 시험한다.
- 루트: 아니오. S24: 해당 없음(알고리즘). 효과: SITL 전에는 추정.
- **실험**: SITL(호버·천이)에 r13의 실제 도착 시각열을 그대로 재생해 넣는다. ① 수신 시각 기준 필터 ② 타임스탬프 기준 + 외삽 필터를 비교한다(기울기 최대 오차, 발산 여부).

### 2.7 STM32 IMU를 USB로 받아 폰 센서 경로를 우회하기 (a, d)
- 근거: 상용·연구 쪽은 모두 실시간 센서를 AP의 일반 경로 밖에 둔다(VOXL·Snapdragon Flight = DSP에 IMU 직결, `PHONE_FC_PROJECTS.md`). 폰에서는 DSP를 못 쓰므로, 대신 STM32의 IMU를 USB로 받는 것이 가장 가까운 대안이다(추정).
- 구현 (확인, 문서): 앱이 `UsbDeviceConnection`에서 fd를 받아 네이티브 libusb에 넘길 수 있다(`LIBUSB_OPTION_NO_DEVICE_DISCOVERY` + `libusb_wrap_sys_device`). 이 수신을 AAudio FIFO 콜백 스레드에서 돌릴 수 있다(추정). [AOSP libusb android/README](https://android.googlesource.com/platform/external/libusb/+/refs/heads/android14-release/android/README)
- 모르는 것: Android USB 호스트의 bulk·interrupt 왕복 지연과 최악값에 대한 **공개 측정을 찾지 못했다.** 데스크톱에서는 bulk 왕복 약 250 µs(Windows 10) 보고가 있지만, bulk는 보장이 없다는 지적도 함께 있다. [ODrive 포럼](https://discourse.odriverobotics.com/t/decreasing-latency/1463/29). USB 경로도 같은 softirq·IRQ 영향을 받을 수 있어, 40 ms가 여기서도 나올 수 있다(추정).
- 주의: 이것은 CR-E3("폰이 자세 추정·안정화")의 **센서 출처**를 바꾼다. 폰 IMU를 버리는 것이 아니라 "STM32 IMU를 주로, 폰 IMU를 보조로" 또는 "폰 IMU가 N ms 이상 멈추면 STM32 IMU로"처럼 둘 다 쓸 수 있다. 결정은 사용자 몫이다.
- 비용: STM32 펌웨어(USB 벤더 클래스 interrupt IN 1 kHz) + 폰 수신 코드. 위험: 중간.
- **실험**: STM32가 1 kHz로 (시퀀스 번호, MCU 시각, 자이로)를 보낸다. 폰이 수신 시각을 기록하고, 폰 → STM32 핑으로 시계 차를 추정한다. r13과 같은 조건(무선 켬)에서 5분 동안 폰 IMU 경로와 나란히 재서 **같은 순간에 둘 다 멈추는지** 본다.

### 2.8 멈춤 순간의 원인 잡기: 다른 앱의 센서 등록 기록, 폰 안의 추적 앱 (a)
- 근거 (확인, AOSP 소스): `dumpsys sensorservice`는 **"Previous Registrations"**를 출력한다. 패키지 이름, 센서, 주기, 켬/끔, 시각(초 단위)을 가진 원형 버퍼다. [SensorService.cpp](https://android.googlesource.com/platform/frameworks/native/+/refs/heads/main/services/sensorservice/SensorService.cpp), [SensorRegistrationInfo.h](https://android.googlesource.com/platform/frameworks/native/+/refs/heads/main/services/sensorservice/SensorRegistrationInfo.h)
  - 가설(추정): 무선이 다시 켜질 때 위치·Wi-Fi·활동 인식 서비스가 센서를 켜거나 끈다. 그러면 HAL·허브가 FIFO를 다시 설정하면서 전달이 수십 ms 멈출 수 있다. r13·d01~d03의 40 ms가 무선을 다시 켠 뒤에만 났다는 기록과 맞는다.
- 근거 (확인): Android 9+에는 **"시스템 추적(System Tracing)" 앱**이 있다. 개발자 옵션에서 빠른 설정 타일로 켜고 끄며, PC 없이 폰 안에서 Perfetto 형식 추적을 기록한다. [기기에서 시스템 추적 기록](https://developer.android.com/studio/profile/systrace/on-device)
  - 실제 비행·무선 조건(USB 뽑음)에서 추적할 수 있다. 기존 계획(adb Perfetto)은 USB가 꽂힌 상태여야 했다.
- 루트: 아니오. S24: 기능 존재 확인, 삼성 사용자 빌드에서 irq 이벤트가 열려 있는지는 미확인.
- **실험**: ① r13 설정 5분 직후 `dumpsys sensorservice` 저장. 멈춘 시각(boottime → 벽시계로 변환) ±1 s 안의 등록·해제를 대조한다. ② 같은 측정을 시스템 추적 앱 타일로 기록(USB 뽑음)한다. 멈춘 시각에 SensorService(FIFO 10) 스레드와 HAL 프로세스가 무엇을 했는지 본다.

### 2.9 운영체제 간섭 막기: 업데이트 동결, 자동 업데이트 끔, 방해 금지, 앱 정지 (e)
- **SystemUpdatePolicy 동결 (확인)**: Device Owner만 설정할 수 있다. 30일 연기 정책, 그리고 Android 9+에서 **동결 기간 최대 90일, 동결 사이 최소 60일 간격**이 있다. 제조사·통신사는 중요한 보안 업데이트를 연기 정책에서 뺄 수 있다. Google Play 시스템 업데이트는 내려받지만 재부팅 때 설치된다. [시스템 업데이트 관리](https://developer.android.com/work/dpc/system-updates)
  - Device Owner는 계정이 없는 상태(사실상 초기화 직후)에서 `adb shell dpm set-device-owner`로 설정한다. Lock Task와 같은 조건이다(기존 문서 `ANDROID_RT_API.md` 1.1).
- **자동 시스템 업데이트 끔 (확인)**: AOSP 전역 설정 `ota_disable_automatic_update`. 개발자 옵션 "자동 시스템 업데이트"가 이 값을 쓴다. 삼성 OTA가 따르는지는 미확인. [Settings.java](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/provider/Settings.java)
- 방해 금지: 앱이 알림 정책 접근 권한을 받아 `NotificationManager.setInterruptionFilter`로 켤 수 있다(표준 API). 비행 중 알림 소리·진동·헤드업 표시를 막는다.
- 루트: 아니오. S24: 추정. 효과: 지터가 아니라 "비행 중 갑자기 재부팅·설치·팝업"을 막는 것이다.
- **실험**: 예비 기기(또는 초기화할 때)에서 Device Owner + 동결 정책 적용 → 한 달 동안 업데이트 알림·재부팅이 생기는지 기록.

### 2.10 (구조 변경) STM32가 USB 호스트, 폰은 액세서리(AOA) (b, c, d)
- 근거 (확인): AOA에서는 액세서리가 USB 호스트이고, **폰에 5 V 500 mA 이상을 공급해야 한다**. AOAv1은 액세서리 통신과 adb 디버깅을 지원한다. [AOA 프로토콜](https://source.android.com/devices/accessories/protocol), [AOA 1.0](https://source.android.com/devices/accessories/aoa). Univalle 스마트폰 쿼드도 AOA를 썼다(1절 표).
- 덤 (확인 사례): 마이크로컨트롤러가 ADB 호스트 프로토콜을 구현해 폰에 셸 명령을 보낸 공개 펌웨어가 있다(ESP32-P4, [Tab5-ADB](https://www.hackster.io/hiroki_kawakami/m5stack-tab5-android-console-cc265b)). STM32가 부팅 때마다 FPM 등을 직접 걸 수 있다(추정, STM32용 구현은 없음, ADB RSA 인증 필요).
- 장점(추정): 폰이 OTG 전원을 내보내지 않는다. 오히려 기체 배터리에서 전원을 받아 폰 배터리 소모가 준다. 단점: 충전은 열을 더 낸다(c와 상충). 삼성 "USB 전원 공급 일시 중지"(바이패스)는 PD PPS 25 W+ 충전기가 필요하고 게임 중에만 동작하며, 지원 모델 목록에 S24가 없다. [삼성 지원](https://www.samsung.com/ae/support/mobile-devices/what-is-pause-usb-power-delivery-feature-and-how-to-use-it/)
- 비용: 큼(STM32 USB 호스트 + AOA + ADB 구현). **2.2·2.3이 안 될 때만** 검토한다.

---

## 3. 발열 (c): 새로 찾은 것
- Exynos 2400 S24의 지속 성능 리뷰 (확인, 수치는 리뷰마다 다름): Android Authority는 "지속 성능이 약하다", Beebom은 "CPU 스로틀링 시험에서 어느 정도 스로틀"이라고 했다. 3DMark Solar Bay Stress에서는 최고 대비 64.6 % 유지(Wccftech가 전한 다른 리뷰어 결과).
  - [Android Authority](https://androidauthority.com/exynos-2400-vs-snapdragon-8-gen-2-3408272), [Beebom](https://beebom.com/exynos-2400-vs-snapdragon-8-gen-3-benchmarks/amp/), [Wccftech](https://wccftech.com/snapdragon-8-gen-3-worse-performance-stability-than-exynos-2400/amp/)
  - 우리 부하(코어 1개 스핀)는 GPU 벤치와 다르다. 이 숫자를 그대로 옮기지 않는다.
- FPM 문서는 "FPM은 열적으로 지속 가능한 상태로 만들지 않는다"고 명시한다(2.1 출처). 그래서 2.1의 "FPM이 필요 없다"가 확인되면 발열에도 이득이다(추정).
- SPerf의 `CPU_AWAKE`(스핀 없이 C-state만 막기)와 `SPerfListener`(열 알림)는 발열 절충 후보다(2.3, 추정).
- 비행 중에는 공기 흐름이 있으므로 폰 뒷면을 기체 외부 공기에 노출하는 장착(케이스 없음)이 가장 싸다(추정, 측정 없음). 실험: 책상 위 선풍기 바람 있음/없음으로 r12 30분, `dumpsys thermalservice` 1분 간격 기록.

## 4. 실시간 오디오·VR 업계 기법 중 옮길 수 있는 것 / 없는 것
| 기법 | 업계에서 | 우리에게 | 근거 |
|---|---|---|---|
| AAudio MMAP 콜백 = 루트 없는 FIFO 스레드 | 오디오 앱 표준 | **이미 함**(r06~r13) | 기존 문서 |
| OpenXR `XR_KHR_android_thread_settings`: 앱이 스레드 종류를 알리면 런타임이 스케줄링 우선순위를 올림 | Monado·Quest 계열 런타임 | **불가**. S24에는 OpenXR 런타임이 없다. Monado도 일반 앱 프로세스에서는 FIFO를 못 얻는다고 소스에 적었다 | [Monado MR 1951](https://gitlab.freedesktop.org/monado/monado/-/merge_requests/1951), [Monado u_android.h](https://monado.pages.freedesktop.org/monado/u__android_8h_source.html), [Godot 문서](https://docs.godotengine.org/en/stable/classes/class_openxrandroidthreadsettingsextension.html) |
| 예측 자세 / 늦게 묶기(late latching) | Cardboard·VR 타임워프 | **옮길 수 있음** → 2.6 | [Cardboard](https://developers.google.cn/cardboard/reference/c/group/head-tracker) |
| 기준 장치와 함께 묶어 실제 지연 재기 | VR 지연 연구(WALT) | **옮길 수 있음** → 2.5 | [arXiv 1611.08520](https://arxiv.org/pdf/1611.08520) |
| AAudio Android 16 새 API | `AAudio_setMMapPolicy`, `AAudioStream_isMMapUsed` 등(API 36) | MMAP 사용 여부를 직접 확인하는 데만 쓸모. 성능 힌트 API는 AAudio에 없다 | [AAudio.h](https://android.googlesource.com/platform/frameworks/av/+/refs/heads/main/media/libaaudio/include/aaudio/AAudio.h) |
| Oboe의 ADPF 연동 | Oboe 커밋 "Add audio performance to AdpfWrapper"(#2330) | ADPF는 이미 효과 없음(r05) | [Oboe 미러](https://gitcode.com/cpf-applicationTPC/ohos_oboe) |

## 5. 이미 한 것의 결론을 고쳐야 하는 증거
1. **"FPM은 adb로만 켜져 비행 중 못 쓴다"** (`LATENCY_OPTIMIZE.md` 4절, `PHONE_FC_SETUP.html`) → **고쳐야 함.** FPM은 Power HAL에 한 번 보내는 모드라 adb를 뽑아도 남을 가능성이 크다(AOSP 소스로 확인, S24 동작은 미확인). Shizuku를 쓰면 비행 중에 앱이 직접 켤 수도 있다(2.1, 2.2). 그리고 스핀 조합에서 FPM이 필요한지부터 측정되지 않았다.
2. **"p50 0.45 ms"는 전달 지연일 뿐 움직임 → 앱 지연이 아니다.** S7에서는 타임스탬프 자체가 5.8 ms 늦었다(2.5). 문서와 SITL 입력에 "타임스탬프 오프셋 미측정"을 적어야 한다.
3. **"DirectChannel 효과 없음/미지원"은 가속도·자이로에 대해서만 맞다.** VDIS 자이로 DirectChannel은 지원되므로 진단·예비 자이로로 쓸 여지가 남아 있다(2.4).

## 6. 루트·부트로더 해제가 필요한 것 (S24 국내판은 사실상 불가)
- [루트] SCHED_FIFO 직접, uclamp 올리기, IRQ affinity, `/dev/cpu_dma_latency`, PREEMPT_RT: 기존 문서 그대로 불가.
- [루트] Shizuku를 재부팅 후 자동 시작: 루트 없이는 안 된다. 공식 안내는 루트가 있어도 "부팅 시 시작 불가"를 알려진 문제로 적었다([Shizuku 안내](https://shizuku.rikka.app/guide/setup/)). 우리는 재부팅마다 USB adb로 다시 시작한다.

## 7. 한계
- Bremen 박사논문·Penn GRASP 원문 수치는 이번에도 못 읽었다(접속 거부·로그인).
- SPerf의 S24 동작, Shizuku의 One UI 8 동작, FPM이 USB 분리 뒤 유지되는지는 모두 실기 확인 전이다.
- 2.8의 "다른 앱의 센서 재설정이 멈춤을 만든다"는 가설이다. 근거는 "40 ms가 무선을 다시 켠 뒤에만 났다"는 시간상 일치뿐이다.
