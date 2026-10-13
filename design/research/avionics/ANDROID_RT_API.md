# 안드로이드 공식 기능으로 폰을 "FC 전용 기기 · 실시간에 가깝게" 만들기 — 조사 노트

- 작성: 2026-10-13 (조사 담당, 연구 노트 · 기준 문서 아님)
- 질문: "스마트폰에 어떤 모드를 켜면 FC처럼 그것만 동작하게 할 수 있나?"
- 맥락: Galaxy S24 (한국판 Exynos 2400, 일부 해외판 Snapdragon 8 Gen 3) = 두뇌, STM32H7 = 자세 제어 (CR-E1).
- **레딧 접근 불가**: `reddit.com` 직접 읽기가 막혔고 검색에서도 레딧 글이 나오지 않았다. 대신 AOSP/Android 공식 문서,
  삼성 Knox 문서, 대학 논문·학위논문, 포럼(GameDev.net, B4X, Hacker News)을 썼다.
- "추정"이라고 쓴 것은 측정·문서로 확인되지 않은 판단이다.

---

## 0. 한 줄 결론

**폰을 RTOS처럼 만드는 "모드"는 없다.** 공식 기능은 두 종류로 나뉜다.
1. **"그것만 돌게"** (다른 앱·알림·홈 버튼 차단) = Lock Task Mode / 키오스크 / Knox 단일 앱 키오스크. **루트 없이 가능**, 하지만
   **타이밍(지연·지터)은 직접 줄이지 않는다** (문서에 성능 언급 없음).
2. **"덜 흔들리게"** (지터·스로틀 완화) = Sustained Performance Mode, 전용 코어(getExclusiveCores), ADPF 성능 힌트,
   포그라운드 서비스 + WakeLock, 스레드 우선순위, 센서 고속 채널. **모두 "힌트" 수준**이고 기기 제조사가 지원해야 하며,
   앱이 직접 `SCHED_FIFO`(실시간 스케줄링)를 얻는 공식 길은 없다(오디오 경로를 통한 간접 승격만 있음).

실측 근거: 비루트 폰으로 실제 비행한 사례(Pixel 4, 2021)의 센서 지연은 평균 약 **5.7–6.1 ms + 스파이크**, 폰→모터 명령은
**약 100 Hz**였다. 안드로이드 문서 스스로 UI 스레드가 "1–2 ms 지터"를 견딘다고 쓰고, 커널 단에서 수 ms ~ 수십 ms 정체 사례를 든다.
→ **내부 자세 루프(400 Hz–1 kHz)는 STM32H7에 두고, 폰은 10–50 Hz 외부 루프(항법·임무)만** 맡기는 지금 구조(CR-E1)가 맞다.
폰이 멈춰도 STM32가 혼자 안정·페일세이프 하도록 설계해야 한다.

---

## 1. 기능별 정리

### 1.1 Lock Task Mode (키오스크) · Device Owner · Android Enterprise "전용 기기"
- 무엇: DPC(기기 정책 앱)가 허용 목록에 넣은 앱만 실행. 상태 표시줄 비움, 알림 숨김, 홈·최근 버튼 숨김, 다른 앱이 액티비티를 못 띄움,
  잠금 화면 꺼짐. 전원 메뉴만 기본 허용(끄면 사용자가 전원도 못 끔).
  출처: https://developer.android.com/work/dpc/dedicated-devices/lock-task-mode
- 조건: 앱이 **Device Owner(완전 관리 기기)** 여야 한다(Android 5.0+). 개발 중에는
  `adb shell dpm set-device-owner <패키지>/.<DeviceAdminReceiver>` 로 지정 가능하지만, **구글 계정·보조 사용자가 없어야** 한다
  (사실상 초기화 후 계정 없이 설정). AOSP 시험 가이드도 공장 초기화부터 시작한다.
  출처: https://source.android.com/docs/devices/admin/testing-setup , https://bayton.org/android/android-enterprise-faq/can-i-set-device-owner-without-factory-reset/
- 효과(타이밍): **문서에 성능 언급 없음.** 다른 앱이 앞에 못 오니 "실수로 다른 앱 전환 · 알림 팝업" 같은 사고는 막지만,
  시스템 서비스·커널 스레드·GC 지터는 그대로다(추정: 백그라운드 앱이 줄어 간접적으로 조금 나아질 수 있음, 측정 없음).
- 루트: 불필요. S24: 가능(표준 안드로이드 기능). 다만 **개인 폰을 초기화해야** 하는 부담이 있다 → 비행 전용 폰이면 문제없음.
- 비교 사례: Skydio X10D 조종기는 안드로이드 위에 잠긴 키오스크 모드로 출하된다(드론 업계에서 이 방식이 쓰임).
  출처: https://support.skydio.com/hc/en-us/articles/50870563719963

### 1.2 Samsung Knox (Knox Manage 단일 앱 키오스크)
- 무엇: 관리 콘솔에서 "Single-app mode" 키오스크 정책을 만들어 한 앱만 전체 화면으로 고정. 삼성 기기에서 기능이 더 많다.
  출처: https://docs.samsungknox.com/admin/knox-manage/new-console/configure-kiosks/build-a-single-app-kiosk/ ,
  https://www.samsungknox.com/en/blog/making-tablets-fully-class-ready-with-knox-manage-kiosk-mode
- 효과(타이밍): 1.1과 같음(잠금·관리 기능이지 실시간 기능 아님). Knox Manage 라이선스 필요(유료 MDM).
- 개인 프로젝트에는 1.1(Device Owner 직접 지정 또는 오픈소스 Test DPC)로 충분하다(추정).

### 1.3 Sustained Performance Mode (`Window.setSustainedPerformanceMode`, `PowerManager.isSustainedPerformanceModeSupported`)
- 무엇(Android 7.0+): 순간 최고 성능 대신 **오래 유지 가능한 일정 성능**을 주는 모드. 제조사가 power HAL에
  `POWER_HINT_SUSTAINED_PERFORMANCE`를 구현하고 `isSustainedPerformanceModeSupported()`가 true를 돌려야 한다(선택 기능).
- 효과: 문서 예 — 일반 모드 60 FPS → 30분 뒤 30 FPS 로 스로틀, 지속 모드는 30분 내내 45 FPS. CTS 시험은 30분간 프레임률 변화 **<5%**.
  즉 **열 스로틀로 인한 느린 성능 저하**를 막는 기능이지 ms 단위 지터용이 아니다.
  출처: https://source.android.com/docs/core/power/performance
- S24 지원 여부: **문서·포럼에서 확인 못 함 [확인 필요]**. 폰에서 `isSustainedPerformanceModeSupported()` 호출로 직접 확인해야 한다.
  참고로 Exynos S24는 지속 성능(스로틀)이 약하다는 리뷰가 있다.
  출처: https://androidauthority.com/exynos-2400-vs-snapdragon-8-gen-2-3408272 ,
  https://www.notebookcheck.net/Exynos-2400-trades-blows-with-Snapdragon-8-Gen-3-for-Galaxy-in-gaming-performance.794841.0.html

### 1.4 전용 코어 (`Process.getExclusiveCores()`)
- 무엇(Android 7.0+): 제조사가 cpuset을 만들어 **최상위 포그라운드 앱만 쓰는 코어 1개**를 예약할 수 있다. 목적에 "오디오·VR 같은
  엄격한 타이밍 앱"을 명시. 이 API가 그 코어 번호를 돌려준다(보통 Sustained 모드와 함께).
  출처: https://source.android.com/docs/core/power/performance
- CTS 의무 없음 → 많은 기기가 빈 배열을 돌려줄 수 있다(추정). S24: **[확인 필요]** (폰에서 호출해 확인).
- 받으면 그 코어에 `sched_setaffinity`로 제어 스레드를 고정하는 것이 공식 문서가 그리는 사용법이다.

### 1.5 CPU 고정 · affinity (`sched_setaffinity`)
- 앱이 **자기 스레드**의 affinity는 루트 없이 설정할 수 있다(Servo·DuckStation 등 사례). 그러나 cpuset 범위 밖은 못 쓰고,
  "전력 절약 때문에 스케줄러가 affinity를 무시하는 경우" 보고가 있으며, 고정해도 **다른 스레드가 그 코어에 오는 것은 못 막는다**.
  CPU **클럭 고정**(governor 변경)은 루트 필요.
  출처: https://doc.servo.org/src/servo_base/threadboost.rs.html , https://repo.retrodeck.net/Xargon/Duckstation/commit/35dc530b9a7c4813a36dd53803d966d33d709169 ,
  https://forum.khadas.com/t/cannot-set-thread-affinity-to-little-cpu-core/20102 , https://news.ycombinator.com/item?id=7988807
- 효과: 작은 코어로 밀려나는 것은 줄일 수 있음(추정, 수치 없음).

### 1.6 ADPF — PerformanceHintManager (성능 힌트), Thermal API, Game Mode
- PerformanceHintManager(Android 12/API 31+, NDK는 API 33+): 스레드 ID 목록과 **목표 작업 시간**(예: 10 ms)을 주고 매 주기
  실제 시간을 보고하면, 시스템이 클럭·코어 배치를 미리 올려 준다. 스레드 ID는 `Process.myTid()`(리눅스 TID) 사용.
  출처: https://developer.android.com/games/optimize/adpf/performance-hint-api , https://source.android.com/docs/core/perf/performance-hint-api
- Thermal API: `PowerManager.getThermalHeadroom()` 로 스로틀 임박 예측 → 폰이 뜨거워지면 외부 루프 부하를 줄이거나 착륙 판단에 쓸 수 있음.
  출처: https://developer.android.com/games/optimize/adpf
- 효과: **"클럭 상승 지연"으로 생기는 늦음**을 줄인다. 스케줄링 지터(선점) 자체는 못 없앤다. 공개 수치 없음.
- 삼성: GDC 2025에서 삼성이 ADPF 적용을 발표(갤럭시가 ADPF를 지원한다는 근거, 기종별 목록은 못 찾음).
  출처: https://gdcvault.com/play/1035414/Adaptive-Game-Performance-with-Samsung
- S24: Android 14 이상이므로 API는 존재. 실제 효과는 HAL 구현에 달림 → `createHintSession()`이 null인지 확인 **[확인 필요]**.

### 1.7 Game Mode (`GameManager`) · 삼성 Game Booster
- GameManager(API 31+): 사용자가 고른 게임 모드(PERFORMANCE/BATTERY 등)를 **조회만** 함. 앱이 `android:appCategory="game"`이어야
  하고 아니면 UNSUPPORTED. 앱이 성능 모드를 강제로 켜는 API 아님.
  출처: https://developer.android.com/reference/android/app/GameManager
- 삼성 Game Booster: 게임으로 등록된 앱에 적용, 실험 옵션 "Alternate game performance management"는 발열을 감수하고 성능을
  더 쓰는 쪽. **개발자 API 없음**, 지터 효과 수치 없음.
  출처: https://www.notebookcheck.net/Exynos-2400-trades-blows-with-Snapdragon-8-Gen-3-for-Galaxy-in-gaming-performance.794841.0.html
- 삼성 설정 "성능 프로필(표준/라이트)": 라이트는 전력 절약 쪽 → 비행 앱에선 "표준" 유지.
  출처: https://ushl.samsung.com/uk/support/mobile-devices/how-to-use-galaxy-s24-light-mode

### 1.8 포그라운드 서비스 · WakeLock · 배터리 최적화 제외
- 포그라운드 서비스는 앱 대기(App Standby)를 막고, 배터리 최적화 제외(`REQUEST_IGNORE_BATTERY_OPTIMIZATIONS`, 사용자가 대화상자에서
  허용)는 Doze 중에도 WakeLock이 유효하게 한다. 제외해도 Doze에서 "부분 면제"일 뿐이다. Play 스토어 배포 시 정책 제한(직접 설치면 무관).
  출처: https://proandroiddev.com/android-battery-optimization-for-avoiding-doze-mode-and-app-standby-83cd379ee75b
- 효과: **화면 꺼짐·절전으로 루프가 수 초 멈추는 사고**를 막는 필수 조건. ms 지터 개선은 아님.
  (안드로이드 9에서 타이머가 보통 수 ms 오차인데 가끔 **6.4초**까지 늘었다는 포럼 보고 — 절전·백그라운드 제한 의심)
  출처: https://www.b4x.com/android/forum/threads/timee-period-inconsistent.110922
- 루트 불필요, S24 가능. 삼성은 자체 "앱 절전(잠자는 앱)" 목록이 따로 있으므로 거기서도 빼야 함(추정, 삼성 문서 미확인).

### 1.9 스레드 우선순위 — `THREAD_PRIORITY_URGENT_AUDIO`(-19) vs `SCHED_FIFO`
- `Process.setThreadPriority()`는 nice 값(CFS 일반 스케줄러 안의 가중치)만 바꾼다. -19(URGENT_AUDIO)는 "앱이 보통 쓰면 안 됨"이라고
  적혀 있고, Chromium 코드 주석은 "nice 조정 권한이 있어야 성공"이라고 한다. **nice는 실시간 보장이 아니다**(다른 스레드와 시간 나눠 씀).
  출처: https://developer.android.com/reference/android/os/Process , https://chromium.googlesource.com/chromium/src/+/539fc83/base/threading/platform_thread_android.cc
- `SCHED_FIFO`: 리눅스에서 `CAP_SYS_NICE` 필요 → **일반 앱은 직접 못 얻음(루트 필요)**. Unity 이슈 트래커도 "안드로이드 앱은 고우선
  스레드를 만들 수 없다"고 정리.
  출처: https://issuetracker.unity.com/issues/316/when-dsp-buffer-size-is-set-to-best-latency-the-audio-plays-significantly-slower-and-is-crackling-on-oneplus-7-pro
- 유일한 공식 우회: 오디오 서버가 **저지연(fast) AudioTrack / AAudio 콜백 스레드**를 `SchedulingPolicyService.requestPriority()`로
  SCHED_FIFO 우선순위 1–2(버전에 따라 3)로 올려 준다. 오디오 스레드는 SCHED_FIFO 2–3에서 돈다고 AOSP 문서가 명시.
  출처: https://source.android.com/docs/core/audio/latency/contrib ,
  https://gitlab.e.foundation/e/os/android_frameworks_base/-/commit/07b0465095bd9ab3412caefa4fcacbdc3825c64b ,
  https://gitlab.e.foundation/e/os/android_frameworks_av/-/commit/2ebf6629605a0d44cb83f3dfbd0130132a686cda
  → 앱의 AAudio 콜백(예: 48 kHz × 96 프레임 = 2 ms 주기)을 "실시간 타이머"로 쓰는 꼼수가 가능하다(**추정** — 콜백 스레드가
  실제로 FIFO인지 S24에서 `/proc/<pid>/task/<tid>/sched` 또는 `ps -T -o policy`로 확인 필요). 그래도 FIFO 1–3은
  커널·드라이버의 더 높은 FIFO 스레드에 밀린다.

### 1.10 AAudio 저지연(MMAP) 경로
- AAudio(Android 8.0+), MMAP 경로(8.1+)가 앱 콜백이 하드웨어 버퍼에 직접 쓰는 가장 짧은 경로. Oboe 권장:
  `PerformanceMode::LowLatency` + `SharingMode::Exclusive`. 오디오 문서: 스케줄링 지연이 **2 ms를 넘으면 오디오에 문제**가 생긴다 → 이
  경로는 대략 2 ms 이하 주기를 노리고 설계됐다.
  출처: https://source.android.com/docs/core/audio/latency/design , https://developer.android.com/games/sdk/oboe/low-latency-audio
- 비행제어에 쓰는 법: 1.9의 "타이머 꼼수"뿐. 실제 비행에 쓴 사례는 찾지 못함.

### 1.11 센서 고속 샘플링 — `HIGH_SAMPLING_RATE_SENSORS`
- Android 12(API 31)+: 가속도·자이로·지자기는 **기본 200 Hz 상한**. 매니페스트에 `android.permission.HIGH_SAMPLING_RATE_SENSORS`
  (일반 권한, 설치 시 자동 허용)를 넣으면 풀린다. **단, 사용자가 마이크 개인정보 토글을 끄면 권한이 있어도 모든 앱이 200 Hz로 제한**.
  출처: https://android.googlesource.com/platform/frameworks/native/+/af91a91c5c , https://docs.expo.dev/versions/v53.0.0/sdk/sensors
- 실제 최대치는 기기 `Sensor.getMinDelay()`가 결정. S24 자이로 최대 Hz는 **못 찾음 [확인 필요]**.
- CDD 목표: 연속 센서 타임스탬프 지터 표준편차 **<3%** (예: 200 Hz면 약 0.15 ms). 타임스탬프는 `elapsedRealtimeNanos` 기준이며,
  **배칭은 전달을 늦출 뿐 타임스탬프는 그대로** → 제어는 도착 시각이 아니라 타임스탬프 기준으로 해야 한다.
  출처: https://android.googlesource.com/platform/compatibility/cdd/+/8e8a1dc%5E%21/ , https://source.android.com/docs/core/interaction/sensors/batching

### 1.12 센서 직접 채널 (`SensorDirectChannel`)
- 무엇(API 26+): 센서 HAL이 공유 메모리(ashmem/HardwareBuffer)에 직접 써서 이벤트 큐·콜백을 건너뜀. `RATE_VERY_FAST` = 공칭
  **800 Hz**(허용 440–1760 Hz). 기기가 `isDirectChannelTypeSupported()`·`getHighestDirectReportRateLevel()`로 지원해야 함.
  출처: https://developer.android.com/reference/android/hardware/SensorDirectChannel
- 효과: 콜백 경로의 수 ms 지연을 줄일 것으로 기대(학위논문도 "800 Hz, 지금의 4배"를 개선안으로 제시했지만 구현 못 함) — 지연 수치는
  문서·논문 모두 없음(추정). S24 지원 여부 **[확인 필요]**.

---

## 2. 실제로 폰으로 비행 제어를 한 사례 (지연·지터 수치)

| 사례 | 폰 / 구조 | 수치 | 결과 | 출처 |
|---|---|---|---|---|
| Politecnico di Torino 석사논문 (Masuelli, 2021) | **Google Pixel 4 비루트** 앱이 자동조종, Arduino Mega가 ESC 구동(USB) | 회전벡터 센서 주기 4.93 ms(≈200 Hz), 센서 지연 **평균 5.73 ms**(GCS+HD영상 시 6.10 ms), 0 지연 요청해도 약 6 ms + 스파이크. 폰→모터 명령 약 **100 Hz**, 아두이노 루프 약 900 Hz | **비행·안정 성공**. 지연 원인 = 센서 지연 + GC. "진짜 실시간은 OS 핵심부 수정 필요" | https://webthesis.biblio.polito.it/19092/1/tesi.pdf |
| Univ. Bremen 박사논문 (Alsharif, 2018) + 학회 논문 | 비루트 안드로이드 폰 = 제어기 + IMU, DJI F450 | "안드로이드는 실시간이 아니어서 명령·측정에 큰 지연" → 비동기 대응 PID / LQI 설계 | 안정화 성공 | https://media.suub.uni-bremen.de/handle/elib/1421 , https://sindex.sdl.edu.sa/esploro/outputs/conferenceProceeding/Advanced-PID-Attitude-Control-of-a/9912304808331 |
| Penn GRASP + Qualcomm (Loianno, IROS 2015) | Samsung Galaxy S5 에서 센싱·융합·제어·계획 전부 | 루프 Hz 공개 요약엔 없음 | 자율비행 시연 | https://www.grasp.upenn.edu/projects/smartphones-power-flying-robots |
| Columbia (2011) | Motorola Droid | 방향 센서 갱신 **약 100 ms, 일정치 않음** → 10 Hz 루프 | 안정 비행 **실패** | https://www.cs.columbia.edu/~pblaer/papers/cucs-037-11.pdf |
| Cornell ECE4760 (2018) | 폰 센서 → PIC32 UART | 폰 센서 값 최대 **50 Hz** 로만 읽힘, D항 지연으로 진동 | "이상적이지 않음" | https://people.ece.cornell.edu/land/courses/ece4760/FinalProjects/f2018/la375_ahd59_kch95_ut33/la375_ahd59_kch95_ut33/la375_ahd59_kch95_ut33/index.html |
| AndroCopter (Romain Baud) | 폰 센서로 안정화, Arduino ADK가 모터 | 수치 없음 | 비행 영상 | https://www.dronezine.it/?p=2393 |
| DroidDrone (GitHub) | 폰 = FC(INAV/ArduPilot/Betaflight)에 USB로 붙는 **통신 중계기** (FC는 따로) | — | 우리 구조와 가까움 | https://github.com/IvanSchulz/DroidDrone |

포럼 의견: GameDev.net 답변 — "폰에서 비행 루프를 돌리면 지연이 너무 크다. 실시간 FC를 두고 폰은 상위 작업" (https://www.gamedev.net/forums/topic/670443-drones/5244184/?page=1).

### 2.1 안드로이드 공식 문서가 밝힌 지터 크기 (AOSP "jitter-related jank")
- UI 스레드는 **1–2 ms** 지터를 견딜 수 있다는 수준으로 설계됨. CONFIG_HZ=300 기기에서 2 jiffy = **6.6 ms** 대기로 프레임 드롭 사례.
- NET_RX softirq 한 번이 **30 ms 이상**, workqueue **최대 7 ms** 지연, I/O 페이지 캐시 미스 **10 ms 이상**, 선점 금지 구간 **수십 ms** 사례.
  출처: https://source.android.com/docs/core/tests/debug/jank_jitter
- 일반 리눅스(비 RT 커널) 부하 시 최악 지연 수 ms, PREEMPT_RT면 수십 µs (안드로이드 폰 커널은 RT 아님).
  출처: https://www.aut.uni-obuda.hu/es/Linux%20in%20Embedded%20Systems/Tutorials/jitter-measurement

→ 정리: 비루트 S24에서 기대할 수 있는 것은 **평균 수 ms, 드물게 수십 ms(최악은 그 이상) 지터**(추정, 위 근거 종합).
400 Hz(2.5 ms) 자세 루프에는 부적합, 10–50 Hz 외부 루프에는 충분.

---

## 3. 이 프로젝트에 대한 권고 (추정 포함)
1. 폰 앱 구성(모두 루트 불필요): 전용 폰 초기화 → Device Owner 지정 → **Lock Task Mode** 로 비행 앱만 실행 →
   **포그라운드 서비스 + PARTIAL_WAKE_LOCK + 배터리 최적화 제외 + 화면 켜짐 유지** → 제어 스레드는 NDK(C++, GC 없음)로,
   **PerformanceHintManager** 세션 등록, `isSustainedPerformanceModeSupported()`가 true면 켜고, `getExclusiveCores()`가 있으면 고정.
   센서는 `HIGH_SAMPLING_RATE_SENSORS` + 가능하면 `SensorDirectChannel`, 계산은 **타임스탬프 기준**.
2. **열**: `getThermalHeadroom()` 감시, 케이스 안 통풍. Exynos S24의 지속 성능 약점 리뷰 있음.
3. **STM32H7 쪽 필수**: 폰 메시지 타임아웃(예: 100–200 ms 무응답) → 자체 수평 유지·호버·착륙 페일세이프. 폰이 보내는 것은
   자세 목표/속도 목표(외부 루프)만.
4. S24 실기에서 먼저 확인할 것(작은 시험 앱 1개): `isSustainedPerformanceModeSupported`, `getExclusiveCores`, 자이로 `getMinDelay`,
   `isDirectChannelTypeSupported`/`getHighestDirectReportRateLevel`, `createHintSession` 결과, 그리고 **10분간 100 Hz 루프의
   주기 히스토그램(평균·p99·최대)** 을 Lock Task 켬/끔, 화면 켬/끔, 영상 송출 켬/끔 조합으로 측정. 이 측정 전 수치는 모두 추정.
5. 루트(커스텀 커널·SCHED_FIFO·클럭 고정)는 S24에서 Knox e-fuse가 끊기고(삼성 보증·Knox 기능 상실), 미국판 Snapdragon은 부트로더
   잠금 — 권하지 않음(일반 지식, 이번 조사에서 출처 미첨부).

---

## 4. 기능 표 (요약)

| 기능 | 무엇 | 지터·지연 효과 (근거) | 루트 필요 | S24 가능 | 출처 |
|---|---|---|---|---|---|
| Lock Task Mode / 키오스크 | 허용 앱만 실행, 알림·홈·최근 차단 | **직접 효과 없음**(문서에 성능 언급 없음). 다른 앱 전환 사고 방지 | 아니오 (Device Owner 필요 = 계정 없는 초기화 상태) | 가능 | developer.android.com/work/dpc/dedicated-devices/lock-task-mode |
| Android Enterprise 전용 기기 / Device Owner | 기기 전체를 정책 앱이 관리 | 직접 효과 없음 | 아니오 (adb `dpm set-device-owner`) | 가능 | source.android.com/docs/devices/admin/testing-setup |
| Samsung Knox Manage 단일 앱 키오스크 | 콘솔에서 단일 앱 고정 | 직접 효과 없음 | 아니오 (유료 라이선스) | 가능 | docs.samsungknox.com/.../build-a-single-app-kiosk/ |
| Sustained Performance Mode | 열 스로틀 없는 일정 성능 | 30분 프레임 변화 <5%(CTS). ms 지터용 아님 | 아니오 | **확인 필요**(제조사 선택 기능) | source.android.com/docs/core/power/performance |
| 전용 코어 getExclusiveCores | 포그라운드 앱 전용 코어 1개 | 다른 앱 스레드 간섭 제거(오디오·VR 목적), 수치 없음 | 아니오 | **확인 필요**(CTS 의무 아님) | source.android.com/docs/core/power/performance |
| CPU affinity (sched_setaffinity) | 자기 스레드를 큰 코어로 | 작은 코어 배치 회피, 스케줄러가 무시한다는 보고 | 아니오 (클럭 고정은 예) | 가능(효과 불확실) | doc.servo.org threadboost.rs, news.ycombinator.com/item?id=7988807 |
| ADPF PerformanceHintManager | 목표 주기 보고 → 클럭·코어 선제 조정 | 클럭 상승 지연 감소, 선점 지터는 그대로. 공개 수치 없음 | 아니오 | API 있음, HAL 효과 **확인 필요** | developer.android.com/games/optimize/adpf/performance-hint-api |
| ADPF Thermal API | 스로틀 임박 예측 | 지터 아님, 열 관리 판단용 | 아니오 | 가능(값 NaN 여부 확인) | developer.android.com/games/optimize/adpf |
| Game Mode (GameManager) / Game Booster | 사용자 게임 모드 조회 / 삼성 게임 최적화 | 앱이 강제 못 함, 수치 없음 | 아니오 | 부분(게임 카테고리여야) | developer.android.com/reference/android/app/GameManager |
| 포그라운드 서비스 + WakeLock + 배터리 최적화 제외 | 절전·Doze·대기에서 루프 보호 | 초 단위 정지 방지(필수), ms 지터 개선 아님 | 아니오 | 가능 | proandroiddev.com (Doze 글), b4x 포럼 6.4 s 사례 |
| setThreadPriority(URGENT_AUDIO, -19) | nice 값 상향 | CFS 안의 가중치일 뿐, 실시간 보장 없음 | 아니오(권한 따라 실패 가능) | 가능(확인 필요) | developer.android.com/reference/android/os/Process |
| SCHED_FIFO 직접 | 실시간 스케줄링 | 지터 크게 감소(오디오 기준 2 ms 이하 목표) | **예** (CAP_SYS_NICE) | 비루트로는 불가 | source.android.com/docs/core/audio/latency/contrib |
| AAudio 저지연/MMAP 콜백 | 오디오 서버가 콜백 스레드를 FIFO 1–3으로 승격 | 2 ms 급 주기 가능(오디오 설계 목표). 비행 타이머로 쓰는 건 **추정** | 아니오 | 가능(FIFO 승격 실기 확인 필요) | source.android.com/docs/core/audio/latency/design |
| HIGH_SAMPLING_RATE_SENSORS | 200 Hz 상한 해제 | 샘플링↑; 마이크 토글 OFF면 다시 200 Hz | 아니오(일반 권한) | 가능, 최대 Hz **확인 필요** | android.googlesource.com/platform/frameworks/native/+/af91a91c5c |
| SensorDirectChannel | 공유 메모리로 센서 직접 전달, 최대 ~800 Hz | 콜백 지연 감소 기대, 수치 없음(Pixel 4 일반 경로 ≈5.7 ms) | 아니오 | **확인 필요** | developer.android.com/reference/android/hardware/SensorDirectChannel |
