# S24 센서 도착 지연 — 루트 없이 더 줄이는 방법 (조사, 2026-10-13)

작성: 조사 담당 (폰은 건드리지 않음). 측정값은 `S24_IMU_MEASURED.md` 에서 가져왔고, 이 문서의 효과 수치는 따로 적지 않는 한 모두 **추정**이다.
기준 측정 (실측, 가속도·자이로 500 Hz, 정지, 화면 켬):

| 조건 | p50 / p99 / 최대 (ms) |
|---|---|
| 자바 기본 | 0.7~1.4 / 2.8~4.8 / 35~44 |
| NDK + nice −10 + Fixed Performance, 15 s | 0.39 / 1.43 / 3.9 |
| 같은 조건, 120 s | 0.49 / 3.1 / **44** |

현재 측정 코드 (`imurate/jni/imunative.c`): `ALooper_pollOnce(-1)` 로 잠들었다가 깨면 `ASensorEventQueue_getEvents` 를 반복. 등록은 `registerSensor(q, s, minDelay, 0)` (배치 지연 0). affinity·ADPF·바쁜 대기·AAudio 는 아직 안 씀.

---

## 0. 먼저 알아 둘 사실 (출처 확인함)

1. **SensorService 의 메인 스레드는 SCHED_FIFO 10 으로 돈다.** AOSP `SensorService::enableSchedFifoMode()` — 주석 "Set main thread to SCHED_FIFO to lower sensor event latency when system is under load", `SENSOR_SERVICE_SCHED_FIFO_PRIORITY 10`. 즉 HAL → SensorService 구간은 이미 실시간 우선순위이고, **우리 앱 스레드 (CFS, nice −10) 가 가장 약한 고리일 가능성이 크다** (추정 — S24 는 삼성이 바꿨을 수 있으니 9장 방법으로 확인).
   출처: https://android.googlesource.com/platform/frameworks/native/+/refs/heads/main/services/sensorservice/SensorService.cpp
2. AOSP 문서가 든 꼬리 원인 사례: SCHED_FIFO 스레드도 6.6 ms (CONFIG_HZ=300 의 두 지피) 밀림, **Wi-Fi NET_RX softirq 하나가 30 ms 넘게 실행**, 깊은 idle 에서 깨는 데 수십 µs, 큰 코어 → 작은 코어 이동.
   출처: https://source.android.com/docs/core/debug/jank_jitter
   → 우리 120 s 최대 44 ms 와 크기가 비슷한 원인은 "softirq/IRQ" 와 "스케줄러 선점" 이다 (추정).
3. 배치: `max_report_latency = 0` 이면 "측정되는 즉시 보고" — AP 가 깨어 있으면 샘플마다 인터럽트. 여러 앱이 같은 센서를 쓰면 프레임워크가 요청을 합친다 (`selectBatchParams`: 최대값에서 시작해 merge, 배치 ≤ 주기면 0 = 스트리밍).
   출처: https://source.android.com/docs/core/interaction/sensors/batching , https://android.googlesource.com/platform/frameworks/native/+/refs/heads/main/services/sensorservice/SensorDevice.cpp
4. **uclamp (sched_setattr 의 UTIL_CLAMP_MIN) 올리기는 CAP_SYS_NICE 필요** → 루트 없이 불가. 낮추기만 됨. 실험 목록에서 뺀다.
   출처: https://lkml.iu.edu/hypermail/linux/kernel/2106.1/04306.html
5. **PM QoS (`/dev/cpu_dma_latency`) 로 깊은 idle 금지**도 그 장치 파일 쓰기 권한이 필요 (일반 앱 불가, 추정 — 안드로이드에서 root 소유). 대신 바쁜 대기 (2장) 가 같은 효과를 낸다.
   출처: https://docs.kernel.org/admin-guide/pm/cpuidle.html

---

## 1. 센서 스레드 CPU affinity (sched_setaffinity) — 우선순위 중상

- **Exynos 2400 코어**: 10 코어, 1 + 2 + 3 + 4 — Cortex-X4 3.2 GHz ×1, Cortex-A720 2.9 GHz ×2, A720 2.6 GHz ×3, Cortex-A520 ~1.95 GHz ×4.
  출처: https://www.gsmarena.com/exynos_2400_confirmed_to_have_10core_cpu_32_ghz_max_frequency-news-61242.php , https://www.androidauthority.com/samsung-exynos-2400-explained-3354040/
- **CPU 번호는 폰에서 확인** (루트 불필요, 읽기만): `adb shell 'for c in /sys/devices/system/cpu/cpu[0-9]*; do echo $c $(cat $c/cpufreq/cpuinfo_max_freq); done'`. 보통 cpu0~3 = A520, 4~8 = A720, 9 = X4 로 예상 (추정).
  같이 볼 것: `adb shell cat /dev/cpuset/top-app/cpus /dev/cpuset/foreground/cpus /dev/cpuset/background/cpus`.
- **규칙**: `sched_setaffinity` 는 그 스레드가 속한 cpuset 안으로 걸러진다. 그리고 **cpuset 이 바뀌면 (예: 앱이 top-app → foreground 로 내려가면) 이전 affinity 는 사라진다.**
  출처: https://docs.kernel.org/admin-guide/cgroup-v1/cpusets.html (1.3, 1.9절)
  → 앱은 **화면 맨 앞 액티비티 (top-app)** 로 둬야 한다. 포그라운드 서비스만 있으면 foreground cpuset 이 되어 일부 큰 코어가 빠질 수 있다 (추정, 위 명령으로 확인).
- **어느 코어에**: X4 (프라임) 는 게임·UI 의 무거운 스레드가 몰리는 곳이라 선점이 잦을 수 있다. A720 하나 (예: cpu8) 에 고정하고 비교하는 것을 권한다 (추정). 작은 코어 (A520) 는 클럭이 낮아도 우리 일은 가벼우므로 "다른 스레드가 덜 오는 코어" 라면 오히려 꼬리가 짧을 수도 있다 — 실험으로 정한다.
- **한계**: 다른 스레드가 그 코어에 오는 것은 못 막는다 (전용 코어 = `Process.getExclusiveCores()` 는 제조사 선택 기능, S24 지원 [확인 필요]). IRQ affinity 는 루트 필요.
- 구현: 센서 스레드 시작 직후 `cpu_set_t m; CPU_ZERO(&m); CPU_SET(8,&m); sched_setaffinity(0,sizeof m,&m);` 반환값 확인, 측정 중 `sched_getcpu()` 로 실제 코어 기록.

## 2. 블로킹 poll 대신 바쁜 대기 (getEvents 반복) — 우선순위 상

- 지금 경로: SensorService 가 소켓 (BitTube) 에 씀 → 커널이 우리 스레드를 깨움 → 스케줄러가 CPU 를 줌 → (코어가 깊은 idle 이면) 깨는 시간. 바쁜 대기는 **"깨우기 + 런큐 대기 + idle 탈출"** 을 없앤다. `ASensorEventQueue_getEvents` 는 이벤트가 없으면 바로 0 을 돌려준다 (비블로킹).
- 남는 것: 그 코어에서 더 높은 우선순위 (RT 스레드, IRQ, softirq) 가 끼어드는 것, CFS 공정 분배로 같은 코어의 다른 CFS 스레드에 시간을 내주는 것 (nice −10 은 가중치 9548 대 1024 라 적게 내준다).
- 비용: 코어 하나 100 % → 발열·전력 증가 (A720 한 개 수백 mW 수준, 추정). 비행 중 계속 쓰기보다 "필요한 구간만" 이 현실적.
- 변형 (전력 절충): `clock_nanosleep` 으로 다음 예상 도착 0.3 ms 전까지 자고 그 뒤 바쁜 대기. 다만 허브가 묶어서 보낼 때 위상이 흔들리므로 효과는 실험으로.
- 기대: p50 은 수십~수백 µs 줄 것 (추정, idle 탈출 수십 µs + 깨우기 경로). **꼬리 (44 ms) 가 softirq·RT 선점이면 바쁜 대기로도 안 줄어든다** — 9장 진단으로 먼저 구분.
- 구현: `while(run){ k=ASensorEventQueue_getEvents(q,ev,16); if(k>0){...} else { /* 선택: __asm__ volatile("yield") */ } }`, ALooper 는 큐 생성에만 쓰고 poll 하지 않음. 1장 affinity 와 함께 쓴다.

## 3. ADPF APerformanceHint 세션 — 우선순위 중

- NDK: `APerformanceHint_getManager()` → `APerformanceHint_createSession(mgr, tids, n, targetNs)` → 매 주기 `APerformanceHint_reportActualWorkDuration(s, ns)`. NDK 함수는 API 33 부터, `setThreads` 34, `setPreferPowerEfficiency` 35, `notifyWorkloadIncrease/Spike/Reset`·`ASessionCreationConfig` 는 최신 (API 36, Android 16 — S24 는 Android 16 이라 사용 가능, 정확한 레벨은 헤더로 확인).
  출처: https://developer.android.com/ndk/reference/group/a-performance-hint , https://source.android.com/docs/core/perf/performance-hint-api
- 하는 일: 목표 시간보다 늦을 것 같으면 전력 HAL 이 클럭·코어 배치 (보통 uclamp 상향) 를 올려 준다. **선점·IRQ 꼬리는 못 줄인다.**
- 왜 해 볼 가치가 있나: **Fixed Performance Mode 는 adb 로만 켜지는 벤치마크 기능**이라 비행 때는 못 쓴다 (PC 연결 없음, 재부팅 시 꺼짐 — 추정). ADPF 는 앱 안에서 켤 수 있는 대체재다. "ADPF 만 (FPM 끔)" 이 FPM 값에 얼마나 가까운지가 실제 의미 있는 비교.
- 확인: `createSession` 이 NULL 이면 미지원. 동작 중 `adb shell dumpsys performance_hint` 로 세션 보임 (추정, 명령 존재 여부 확인).
- 구현: 목표 2 ms (센서 주기) 로 만들고, 바쁜 대기라면 "한 묶음 처리 시간", 블로킹이라면 "깨어서 처리한 시간" 을 보고. 일부러 목표를 작게 (예 0.5 ms) 잡아 HAL 이 계속 높은 성능을 주게 하는 방법도 비교.

## 4. AAudio 저지연 콜백 스레드 (SCHED_FIFO) 안에서 센서 큐 읽기 — 우선순위 상 (꼬리를 직접 겨냥하는 유일한 루트리스 방법)

- **근거**: 일반 앱은 CAP_SYS_NICE 가 없어 SCHED_FIFO 를 못 얻는다. 대신 오디오 쪽이 대신 올려 준다. AAudio 클라이언트는 콜백 스레드 tid 를 `registerAudioThread(handle, gettid(), period)` 로 서비스에 등록하고, 서비스는 `kRealTimeAudioPriorityClient` 로 그 스레드를 실시간 우선순위로 올린다. AudioFlinger 의 fast track 도 같은 방식 (requestPriority). 오디오 스레드는 FIFO 2~3.
  출처: https://android.googlesource.com/platform/frameworks/av/+/refs/heads/main/services/oboeservice/AAudioService.cpp , https://android.googlesource.com/platform/frameworks/av/+/refs/heads/main/media/libaaudio/src/client/AudioStreamInternal.cpp , https://gerrit.omnirom.org/plugins/gitiles/android_frameworks_av/+/2ebf6629605a0d44cb83f3dfbd0130132a686cda%5E%21 , https://source.android.com/docs/core/audio/latency/contrib , https://developer.android.com/ndk/guides/audio/aaudio/aaudio
- **트릭**: 무음 출력 스트림 (LOW_LATENCY + EXCLUSIVE, 데이터 콜백) 을 열고, 콜백 안에서 `ASensorEventQueue_getEvents` 를 비블로킹으로 읽어 링버퍼에 넣는다 (락 없이). FIFO 스레드라 **모든 CFS 스레드 (다른 앱, system_server 의 일반 스레드, 우리 UI) 에게 선점되지 않는다.**
- **한계**:
  - 콜백 주기 = 버스트 (MMAP 이면 보통 1~2 ms, 레거시 fast track 이면 4~5 ms 이상일 수 있음, 추정) → 읽기 주기만큼의 **표본화 지연이 더해진다** (평균 ½ 주기). 2 ms 버스트면 p50 은 지금 (0.39 ms) 보다 나빠질 수 있다. 대신 최대값은 "버스트 + 위쪽 지연" 으로 묶일 것으로 기대 (추정).
  - FIFO 2~3 은 SensorService (FIFO 10), 커널 RT 스레드, IRQ/softirq 보다 낮다 → **softirq 꼬리는 그대로.**
  - 보장이 아니다: LOW_LATENCY/EXCLUSIVE 는 요청일 뿐이고 받은 값 확인 필요 (`AAudioStream_getPerformanceMode`, `getSharingMode`, `getFramesPerBurst`). FIFO 를 실제로 받았는지는 콜백 안에서 `sched_getscheduler(0)` (1 = SCHED_FIFO) 로 바로 확인 가능.
  - 콜백에서 오래 돌면 (예: 콜백 안에서 1.5 ms 바쁜 대기) 오디오는 끊기지만 우리는 무음이라 상관없다. 리눅스 RT 스로틀 (기본 95 %) 안이면 커널은 허용. 다만 서비스 쪽이 이상 스트림으로 보고 끊을 위험은 [확인 필요].
  - 다른 앱이 오디오를 쓰면 EXCLUSIVE 가 풀리거나 스트림이 끊김 (오류 콜백에서 재개 처리).
- **S24 MMAP 지원**: 공개 자료 못 찾음 → [확인 필요]. 확인: `adb shell getprop aaudio.mmap_policy` (2 = 자동, 3 = 항상, 1/없음 = 레거시만), `getprop aaudio.mmap_exclusive_policy`, 스트림 열고 `adb shell dumpsys media.aaudio`. MMAP 이 아니어도 레거시 fast track 이면 FIFO 는 받을 수 있다 (위 requestPriority 경로) — 결국 `sched_getscheduler` 결과가 기준.
  출처: https://source.android.com/docs/core/audio/aaudio
- 구현: `AAudioStreamBuilder_setPerformanceMode(LOW_LATENCY)`, `setSharingMode(EXCLUSIVE)`, `setDataCallback(cb)`, 48 kHz 모노 float, 콜백은 버퍼 0 채우고 `getEvents` 반복 후 `AAUDIO_CALLBACK_RESULT_CONTINUE`. 볼륨은 0 이 아니어도 무음이면 됨. 측정 통계는 콜백 밖 스레드에서.

## 5. Window.setSustainedPerformanceMode — 우선순위 하

- 목적은 **오랜 시간 일정한 성능** (발열로 떨어지지 않게 최대 클럭을 낮춰 고정). ms 꼬리용이 아니다. 제조사가 구현해야 하고 `PowerManager.isSustainedPerformanceModeSupported()` 로 확인.
  출처: https://source.android.com/docs/core/power/performance , https://docs.unity3d.com/ScriptReference/Android.AndroidDevice.SetSustainedPerformanceMode.html
- 의미: 비행 (수십 분) 동안 발열 스로틀이 나중에 꼬리를 키우는 것을 막는 데는 쓸모 있을 수 있다 (추정). 지원 여부만 확인하고, 지원하면 10 분 이상 측정에서 비교.

## 6. Game Mode (cmd game) / 삼성 Game Booster — 우선순위 하 (역효과 가능)

- `adb shell cmd game mode performance <pkg>` 는 앱이 `android:appCategory="game"` 을 선언해야 의미가 있고, 앱은 모드를 **조회만** 한다. 성능 모드가 실제로 무엇을 하는지는 제조사 몫.
  출처: https://developer.android.com/games/gamemode/gamemode-api , https://developer.android.com/reference/android/app/GameManager
- **주의**: 삼성 GOS (Game Optimizing Service) 는 게임으로 판정된 앱에 성능 제한을 걸어 2022년 논란이 됐다 (이후 Game Booster 에 성능 옵션 추가). appCategory=game 을 붙이면 오히려 제한을 받을 수 있다 (추정).
  출처: https://www.androidauthority.com/samsung-gos-throttling-apps-3125885/ , https://www.androidauthority.com/samsung-gos-faq-3130847/
- 결론: 마지막에 한 번만 시험 (게임 카테고리 빌드 A/B). 기대하지 않음.

## 7. 무선·백그라운드·화면 설정 — 우선순위 상 (softirq 꼬리 가설에 직접 해당)

AOSP 문서의 "Wi-Fi softirq 30 ms+" 사례가 우리 최대 44 ms 와 크기가 같다. 루트 없이 adb 로 가능 (모두 끝나면 되돌리기 — 바꾸기 전에 `settings get` 으로 원래값 기록).

| 설정 | 켜기/끄기 명령 (예) | 원래값 읽기 |
|---|---|---|
| 비행기 모드 | `cmd connectivity airplane-mode enable` / `disable` | `settings get global airplane_mode_on` |
| Wi-Fi | `svc wifi disable` / `enable` | `settings get global wifi_on` |
| 블루투스 | `svc bluetooth disable` / `enable` (Android 버전에 따라 `cmd bluetooth_manager disable`) | `settings get global bluetooth_on` |
| 위치 | `cmd location set-location-enabled false` / `true` | `cmd location is-location-enabled` |
| Wi-Fi/BLE 상시 검색 | `settings put global wifi_scan_always_enabled 0`, `ble_scan_always_enabled 0` | 각 `settings get` |
| 애니메이션 | `settings put global window_animation_scale 0` (+ `transition_animation_scale`, `animator_duration_scale`) | 각 `settings get` |
| AOD (삼성) | `settings put system aod_mode 0` (키 이름 [확인 필요]) | `settings get system aod_mode` |
| 백그라운드 정리 | `am kill-all` (캐시된 백그라운드 프로세스만 종료, 되돌릴 필요 없음) | — |
| 동기화 | 계정 자동 동기화 끄기 (설정 화면) | — |

- `cmd connectivity airplane-mode` 는 Android 10 이후 동작 보고 (공식 문서 없음): https://help.perfecto.io/perfecto-help/content/Perfecto/automation-testing/set_network_settings__fr_.htm
- **USB 연결 자체도 변수다**: 충전 (충전 IC 인터럽트, 발열) + adb. `dur` 를 길게 주고 실행 → USB 를 뽑고 측정 → 다시 꽂아 `logcat` 으로 결과 읽기. 측정 중 `adb logcat` 실시간 스트리밍은 하지 않는다.
- 화면: UI 를 다시 그리지 않게 (정적 화면) 하고, 120 Hz 대신 60 Hz 고정도 비교 (UI 스레드·RenderThread 경쟁 감소, 추정).

## 8. 센서 배치 (maxReportLatency) · 다른 센서 등록의 영향 — 우선순위 중 (확인용)

- 우리 등록은 이미 배치 0 (스트리밍). 다른 앱·시스템 서비스가 같은 센서를 더 느리게/배치로 등록해도 합칠 때 최소값이 이기므로 우리 쪽이 나빠지지는 않는다 (0장 3). 반대로 **허브가 FIFO 를 묶어서 보내는 것은 HAL·허브 구현** 이라 앱이 못 바꾼다 (배치 0 이어도 "AP 가 깨어 있으면 샘플마다" 가 원칙이지만 허브 펌웨어가 지키는지는 [확인 필요]).
- 확인: `adb shell dumpsys sensorservice` — 활성 연결, 센서별 요청 주기·배치, 최근 이벤트, 허브/HAL 이름. 측정 중에 떠서 우리 연결이 `period 2000us, latency 0` 인지와 다른 클라이언트를 본다.
- 등록 센서 수: 가속도+자이로만 (지자기·회전벡터는 허브 융합 계산·이벤트 수 증가). 한 센서만 (자이로) 등록했을 때 꼬리가 달라지는지도 본다.
- 깨우기 (wake-up) 버전 센서 (`ASensorManager_getDefaultSensorEx(sm, type, true)`) 가 S24 에 있으면 경로가 다를 수 있음 — 화면 켠 상태에선 차이 없을 것 (추정). 우선순위 낮음.

## 9. 꼬리 원인 진단 — 우선순위 최상 (다른 실험의 방향을 정함)

**(a) 원시 기록을 남긴다** (통계만 말고). 이벤트마다 `ts`, `rx`, `읽기 번호 (getEvents 호출 id)`, `한 번에 받은 개수 k`, `sched_getcpu()`. 120 s × 1000 이벤트 = 12 만 줄, 파일로 저장해 PC 에서 분석.

**(b) 패턴으로 구분** (같은 rx 에 여러 이벤트 = "밀린 묶음"):
- 지연 튐 구간에서 한 번의 `getEvents` 로 여러 이벤트가 오고, 그 ts 가 2 ms 간격인데 rx 는 같다 → 지연이 **톱니 모양** (첫 이벤트 44 ms, 다음 42, 40 …). 이 자체는 "어딘가에서 막혔다가 한꺼번에 풀림" 이라는 것만 말한다 — 앱 스케줄링이어도 소켓에 쌓였다가 한 번에 읽히므로 같은 모양이다.
- 그래서 **"막힌 동안 우리 스레드가 깨어 있었나"** 를 본다: 바쁜 대기 모드에서 측정하면, 우리 스레드는 계속 `getEvents` 를 부르고 있는데 0 만 돌려받다가 한꺼번에 받는다면 → **위쪽 (허브/HAL/SensorService)** 이 늦게 쓴 것. 우리 스레드 자체가 그 시간 동안 안 돌았다면 (루프 반복 시각 간격이 큼) → **우리 스레드가 선점된 것**. 바쁜 대기 루프에서 반복마다 시각을 찍어 "가장 긴 반복 간격" 을 같이 기록하면 바로 구분된다.
- rx 간격 대 ts 간격: ts 간격은 하드웨어라 2.000 ms 로 고르다 (실측). rx 간격이 0 에 가까운 이벤트들이 연달아 나오면 묶음 전달. 묶음 크기 분포 (k 히스토그램) 를 정상 구간과 튐 구간으로 나눠 본다.

**(c) 두 수신자 상관**: 같은 프로세스에 독립 큐 두 개 (스레드 두 개, 다른 코어에 affinity) 또는 자바 리스너 + NDK 큐를 동시에 돌린다. **같은 ts 의 이벤트가 두 수신자에서 동시에 늦으면 위쪽 원인**, 한쪽만 늦으면 그 스레드 스케줄링.

**(d) 카나리아 스레드 (cyclictest 흉내)**: 다른 코어에서 1 ms `clock_nanosleep` 루프를 돌며 깨어난 늦음을 기록. 센서 튐과 같은 시각에 카나리아도 튀면 **시스템 전체 정지** (IRQ 폭주, 발열 이벤트, 전체 스케줄러), 아니면 센서 경로 고유.

**(e) Perfetto (루트 불필요)**: Android 11+ 는 tracing 서비스가 기본으로 켜져 있고, 루트 없는 기기는 설정을 stdin 으로 넣고 출력은 `/data/misc/perfetto-traces/` 아래, 꺼낼 때는 `adb shell cat ... > trace` (파일이 shell 소유 0600).
  출처: https://perfetto.dev/docs/quickstart/android-tracing (미러: https://cobalt.googlesource.com/cobalt/+/HEAD/third_party/perfetto/docs/quickstart/android-tracing.md ), https://perfetto.dev/docs/data-sources/cpu-scheduling
- 넣을 것: `linux.ftrace` 의 `sched/sched_switch`, `sched/sched_waking`, `power/cpu_idle`, `power/cpu_frequency`, `irq/*`, `atrace_apps: com.quadplane.imurate`. 사용자 빌드에서 일부 ftrace 이벤트 (irq 등) 가 막혀 있을 수 있다 [확인 필요] — 그래도 sched_switch/waking 은 되는 것이 일반적 (추정).
- 볼 것: 튐 시각에 (1) 우리 스레드가 "Runnable (R/R+)" 로 오래 기다렸나 → 앱 스케줄링·선점 (그 코어에서 누가 돌았는지까지 보임), (2) SensorService 스레드 (system_server 안 "SensorService", FIFO 10) 가 늦게 깼나 / HAL 프로세스 (`android.hardware.sensors*` 또는 삼성 이름) 가 늦게 돌았나 → 위쪽, (3) 같은 CPU 에 긴 irq/softirq 슬라이스 → softirq 원인.
- 앱 표시: NDK `ATrace_beginSection` (API 23), `ATrace_setCounter("lat_us", v)` (API 29) 로 지연 값을 트레이스에 카운터로 찍으면 튐 위치를 바로 찾는다.
  출처: https://developer.android.com/ndk/reference/group/tracing
- 주의: 120 s 트레이스는 버퍼를 크게 (예 256 MB, `RING_BUFFER`) 잡고, 트레이스 자체가 부하를 더하므로 지연 수치는 트레이스 없는 측정과 따로 본다.

---

## 10. 기타 (작지만 공짜)

- 측정 배열을 시작 전에 `memset` 으로 미리 건드려 측정 중 페이지 폴트를 없앤다 (효과 µs 단위, 추정).
- NDK 스레드가 JNI 로 들어온 자바 스레드라도 native 상태 동안은 GC 의 전체 정지에 붙잡히지 않는다 (ART 동작, 추정) — 지금 구조 유지. 대신 같은 프로세스 자바 쪽 할당은 줄인다.
- 발열: 120 s 이상 측정 때 `adb shell dumpsys thermalservice` 를 전후로 기록. 꼬리가 시간이 지날수록 늘면 발열·스로틀 의심.

---

## 11. 실험 순서 (권장)

| 순서 | 실험 | 구현 한두 줄 | 왜 이 순서 |
|---|---|---|---|
| 1 | 원시 로그 + 묶음 분석 | 이벤트별 ts·rx·읽기 id·k·cpu 를 측정 끝난 뒤 `getExternalFilesDir()` (/sdcard/Android/data/com.quadplane.imurate/files/) 에 저장하고 `adb pull` (앱이 debuggable 이면 `run-as` 도 가능), PC 에서 튐 구간 톱니·k 분포 확인 | 무료. 원인 방향 결정 |
| 2 | 바쁜 대기 + 반복 간격 기록 | `pollOnce` 제거, `getEvents` 반복, 반복마다 시각 차 최대값 기록. 120 s × 3회 | 효과 + 진단 (우리 스레드가 멈췄나) 동시에 |
| 3 | affinity 비교 | 바쁜 대기 스레드를 cpu 8 (A720) / 9 (X4) / 3 (A520) 에 고정 (`sched_setaffinity`), 먼저 sysfs 로 번호 확인 | 2와 묶어서 같은 날 |
| 4 | 두 수신자 + 카나리아 | 두 번째 큐 스레드를 다른 코어에, 1 ms nanosleep 카나리아 스레드 추가 | 위쪽 대 앱 대 시스템 전체 구분 |
| 5 | 환경: 비행기 모드·Wi-Fi/BT/위치 끔·am kill-all·USB 뽑고 측정 | 7장 명령, 원래값 먼저 기록 후 끝나면 복구. `dur` 길게 주고 USB 분리 | softirq 가설 확인. 원인이 무선이면 비행 설정 확정 |
| 6 | AAudio FIFO 콜백에서 읽기 | LOW_LATENCY+EXCLUSIVE 무음 스트림, 콜백에서 `sched_getscheduler(0)` 기록, `getEvents` 비블로킹 반복. 먼저 `getprop aaudio.mmap_policy` | 2~4 에서 "우리 스레드 선점" 이 원인으로 나오면 이것이 정답 후보 |
| 7 | Perfetto 120 s | sched_switch/waking/cpu_idle/irq + ATrace 카운터, stdin 설정, `/data/misc/perfetto-traces/` | 1~4 로 원인이 안 갈리면 |
| 8 | ADPF (FPM 끔) 대 FPM | `APerformanceHint_createSession(tid, 2 ms)` + 매 묶음 보고. FPM 끈 상태와 켠 상태 비교 | 비행 때 실제로 쓸 수 있는 설정의 값 확보 |
| 9 | 장시간 (10 분) + Sustained Performance | `isSustainedPerformanceModeSupported()` 확인 후 켜고 10 분, 발열 기록 | 비행 시간 조건 |
| 10 | Game Mode / appCategory=game | 별도 빌드로 A/B, `cmd game mode performance` | 기대 낮음, GOS 역효과 확인용 |

빼는 것: uclamp 직접 설정 (CAP_SYS_NICE 필요), PM QoS cpu_dma_latency (권한 없음), IRQ affinity (루트).

결론 (추정): p50·p99 는 2·3 (바쁜 대기 + affinity) 로 조금 더 줄 여지가 있다. 최대값 44 ms 는 원인에 따라 갈린다 — 우리 스레드 선점이면 6 (AAudio FIFO) 이 유일한 루트리스 해법, softirq·위쪽이면 5 (무선 끔) 외에는 루트 없이 못 막는다. 어느 쪽이든 자세 루프는 STM32 에 두는 현재 구조 (CR-E1) 를 바꿀 근거는 아니다.
