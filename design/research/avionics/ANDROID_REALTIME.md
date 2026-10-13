# 안드로이드를 "FC처럼" 쓸 수 있는가 — 결론 문서

작성: 2026-10-13. 근거: 같은 폴더의 조사 3건
- `ANDROID_RT_API.md` (공식 API·문서)
- `ANDROID_RT_COMMUNITY.md` (포럼·커뮤니티 실측)
- `PHONE_FC_PROJECTS.md` (폰으로 비행 제어를 한 사례)

**레딧 관련:** reddit.com은 가져오기 도구에서 막혀 있었고 `site:reddit.com` 검색 결과도 0건이었다.
그래서 같은 주제를 다룬 ArduPilot·PX4·ModalAI 포럼, DIYDrones, RobotShop, B4X, GameDev.net, Hacker News, GitHub, AOSP와 안드로이드 문서, 삼성 Knox 문서, 논문으로 대신했다.

기기 전제: Galaxy S24. 출시 전 보도로는 한국판 S24(SM-S921N)가 Exynos 2400이다(출시 전 보도라 **추정**). **S24 Ultra라면 한국판을 포함해 전 지역이 Snapdragon 8 Gen 3**다. 정확한 모델명과 One UI 버전은 **[확인 필요]**. [sammobile]

작성 후 독립 검토(`ANDROID_REALTIME_review.md`, 조건부 통과)의 지적 C1–C15를 반영했다(2026-10-13).

---

## 1. 한 줄 결론

**없다.** 일반 모드에서 폰을 "그 앱만, 정확한 주기로" 돌게 하는 기능은 없다.
- 키오스크 계열 모드(Lock Task, Knox 키오스크, 앱 고정)는 **화면에 그 앱만 남게** 할 뿐, 실행 시간을 보장하지 않는다.
- 성능 계열 API(Sustained Performance, ADPF, 전용 코어)는 OS에 주는 **힌트**일 뿐이다.
- 일반 앱은 실시간 스케줄링(SCHED_FIFO)을 스스로 얻을 수 없다(AAudio 저지연 콜백 스레드를 오디오 서비스가 올려 주는 경우만 예외일 수 있고, 보장은 없다). adb로 클럭을 고정하는 Fixed Performance Mode는 있지만 벤치마크용이다.

알려진 실측값은 이 정도다(모두 예전 기기). 센서에서 앱까지 지연 약 6 ms이고, 주기가 가끔 10–15 ms로 튀며, 드물게 수십~수백 ms까지 멈춘다.
→ 폰은 **바깥 루프(10–50 Hz)** 만 맡기고, 자세 루프와 페일세이프는 **STM32H7**에 둔다. 지금 구조(CR-E1)가 맞다.

---

## 2. 루트 없이 할 수 있는 설정 (효과가 큰 순서)

"효과"는 우리 용도에서 따진 것이다. 루프가 **멈추지 않게** 하는 것이 먼저이고, ms 단위 **지터를 줄이는** 것은 그다음이다.
지터 수치는 모두 다른 기기나 다른 조건에서 잰 값이다. S24에서는 **추정**이다.

| 순위 | 설정 | 무엇을 해 주나 | 루트 | S24 | 예상 효과·지터 (근거) |
|---|---|---|---|---|---|
| 1 | 포그라운드 서비스 + PARTIAL_WAKE_LOCK + 배터리 최적화 제외 + 화면 켜 둠 | 절전·Doze·앱 대기 상태에서 루프가 멈추거나 늦춰지지 않게 함 | 아니오 | 가능 | 초 단위 정지를 막는다(필수). 포럼(B4X)에서 2초 타이머가 가끔 6.4초로 늘어난 사례가 있고, 서비스 + partial wake lock으로 크게 나아졌다고 보고됐다(원인 미확정, Doze·화면 꺼짐 조건은 글에 없음). ms 지터는 줄지 않는다. [B4X], [proandroiddev] |
| 2 | 삼성 배터리 설정: "제한 없음", 절전 예외, 자동 최적화 끄기 | 삼성의 백그라운드 앱 정지 기능을 피함 | 아니오 | 가능 | 1번과 같은 효과. 삼성 기능은 따로 꺼야 한다(추정, 실측 필요) |
| 3 | 루프를 NDK(C++) 전용 스레드로 실행, Java 쪽 할당 최소화 | GC(가비지 컬렉션) 정지를 피함 | 아니오 | 가능 | Polito 사례는 GC가 지연 원인 중 하나였다. 다만 C++로 바꿔도 센서 지연은 나아지지 않았다. [polito] |
| 4 | HIGH_SAMPLING_RATE_SENSORS 권한 + SensorDirectChannel | 200 Hz 상한을 풀고 센서 값을 공유 메모리로 직접 받음(명목 800 Hz) | 아니오 | API는 있음. S24 최대 Hz는 확인 필요 | 실제 속도는 명목값의 55–220%까지 허용된다. 보장이 아니다. 권한이 없으면 Direct channel은 RATE_NORMAL(50 Hz)까지다. 설정에서 마이크 접근을 차단하면(개인정보 보호 토글 켬) 권한이 있어도 모든 앱이 200 Hz로 제한된다. 우리 구조에서는 자세용 IMU가 STM32 쪽에 있으므로 중요도가 낮다. [SensorDirectChannel], [AOSP af91a91c5c] |
| 5 | ADPF PerformanceHintManager (목표 작업 시간 알림) | 클럭과 코어를 미리 올려 실행 시간이 갑자기 늘지 않게 함 | 아니오 | API는 있음, 효과는 확인 필요 | 클럭이 늦게 오르는 데서 오는 지연은 준다. 다른 스레드에 밀리는(선점) 지터는 그대로다. 공개 수치는 없다. [ADPF], [PerformanceHintManager] |
| 6 | Sustained Performance Mode / 전용 코어(getExclusiveCores) | 발열 때문에 성능이 떨어지지 않게 함 / 맨 앞 앱만 쓰는 코어 예약 | 아니오 | 확인 필요(제조사가 고르는 기능, CTS 의무 아님) | CTS 시험 기준은 30분 동안 프레임 변화 5% 미만이다. ms 지터를 위한 기능은 아니다. [AOSP performance] |
| 7 | 스레드 우선순위 올리기: setThreadPriority(-19 / URGENT_AUDIO), CPU affinity로 큰 코어 고정 | 일반 스케줄러 안에서 가중치를 올림 | 아니오 | 호출은 가능, 기기에서 실제로 적용되는지 확인 필요 | 실시간 보장이 아니다. 문서는 URGENT_AUDIO를 "앱이 보통 쓰지 말 것"이라 하고, 권한이 없으면 SecurityException이 날 수 있다. affinity는 공식 문서가 getExclusiveCores와 `sched_setaffinity()`를 같이 쓰라고 안내한다. "안드로이드에서 affinity가 안 먹는다"는 말은 2014년 HN 댓글 하나의 전언(일화)뿐이다. [Process], [HN] |
| 7a | Fixed Performance Mode: `adb shell cmd power set-fixed-performance-mode-enabled true` | CPU·GPU 클럭을 고정 | 아니오(adb만 필요) | 확인 필요(삼성 기기가 따르는지 [확인 필요]) | 클럭 변동에서 오는 실행 시간 차이를 줄인다. 벤치마크용 기능이고, 고정 지점은 기기마다 다르며 최대 성능이 아니다. 계속 유지되지 않고 과열될 수 있다. 코어 선택은 그대로 바뀌므로 선점 지터는 남는다. [Fixed performance] |
| 8 | AAudio 저지연 콜백(MMAP)을 타이머로 쓰기 | 오디오 서비스가 콜백 스레드를 실시간 우선순위(SCHED_FIFO, 앱용 우선순위 약 2)로 올려 줄 수 있음 | 아니오 | 가능하지만 실제로 FIFO가 되는지 확인 필요 | 루트 없이 FIFO에 가장 가까운 길이다. 다만 보장되지 않고(FAST 플래그는 힌트), 실제 주기는 기기의 버스트 크기에 달렸다(서버 믹서 권장 주기 2–3 ms, 앱 스레드 주기는 미확인). 비행 타이머로 쓰는 것은 **추정**이고 비정상적인 사용이다. [contrib], [AAudioService.cpp], [AOSP audio design] |
| 9 | Lock Task Mode / Device Owner / Knox 키오스크(ProKiosk, Knox Manage) | 허용한 앱만 실행하고 알림·홈·최근 앱을 막음 | 아니오(Device Owner는 계정 없는 초기화 상태에서 adb로 지정. Knox Manage는 유료) | 가능 | **지터에는 효과가 없다.** 문서에 성능 이야기가 전혀 없다. 비행 중 다른 앱으로 넘어가거나 알림이 끼어드는 **사고를 막는 용도**다. [Lock task], [Knox] |
| 10 | 비행기 모드 + 필요한 무선만 켜기, 불필요한 앱 삭제·비활성화 | 통화·동기화·백그라운드 작업이 끼어드는 것을 줄임 | 아니오 | 가능 | Kołek 측정에서 250 ms가 넘는 간격이 통화·인터넷 연결과 겹쳤다. 줄어드는 정도는 추정이다. [Kołek] |
| — | Game Mode / 삼성 Game Booster | 게임 최적화 | 아니오 | 부분적 | 앱이 강제로 켤 수 없다. 수치도 없다. 기대하지 않는다. [GameManager] |

**알려진 실측값 모음** (S24 값이 아니다)

| 출처 | 조건 | 결과 |
|---|---|---|
| Polito 2021, Pixel 4, 루트 없음 | 센서 → 앱 | 지연 5.73 ms. MAVLink + 320×240 영상을 같이 켜면 5.94 ms, MAVLink + HD(1280×720) 영상이면 6.10 ms. 주기는 4.93 ms인데 표본이 빠지면 10–15 ms로 튐. 모터 명령 약 100 Hz로 자세 안정 비행 성공(고도·위치 제어는 미시험) |
| Kołek 2013 [Kołek] | Java Timer 50 ms, 하루 동안 일상 사용 | 평균 49.999 ms, 표준편차 1.51 ms, 250 ms가 넘는 간격 발생 |
| AndroCopter 2013, Nexus 4 | 자세 루프를 폰에서 실행 | 목표 5 ms인데 일부 루프가 20 ms를 넘김 |
| IJACSA 2015 [IJACSA] | 가속도계 FASTEST / GAME | 5.06 ms ± 4 ms / 20.6 ms ± 7.8 ms |
| arXiv 2021 (Poco F1, Pixel 4A, Moto G5) [arXiv] | 연속된 SensorEvent 타임스탬프 간격 | 지터는 기기·센서마다 0.5% 미만(지자기)에서 12% 이상(Poco F1 가속도계 계열)까지 다르다. 자이로·회전 벡터가 가장 크다. 요청 주기보다 최대 40% 빠르게 샘플링되기도 한다 |
| 안드로이드 문서 [jank_jitter] | UI 스레드 / 커널 | UI 스레드가 견디는 지터를 1–2 ms로 봄. **SCHED_FIFO 스레드조차** 두 지피(CONFIG_HZ=300) 동안 실행되지 못해 6.6 ms 밀린 사례, Wi-Fi NET_RX softirq 하나가 30 ms 넘게 돈 사례를 듦 |

---

## 3. 강한 방법 (루트·커스텀 커널·리눅스 폰)과 위험

| 방법 | 얻는 것 | S24에서 | 위험 |
|---|---|---|---|
| 루트 + SCHED_FIFO + 클럭·코어 고정 | 실시간 스케줄링. 오디오 수준이면 지터 2 ms 이하가 목표. 다만 같은 안드로이드 문서에서 SCHED_FIFO 스레드도 6.6 ms 밀렸고, Wi-Fi 드라이버 softirq가 30 ms 넘게 CPU를 잡은 사례가 있다. 루트+FIFO도 드라이버 쪽 정지는 못 막는다 [jank_jitter] | 부트로더 잠금 해제가 필요하다. One UI 8부터 삼성이 잠금 해제를 전 세계에서 없앴다는 보도가 있다(삼성 공식 확인 없음). 미국판 Snapdragon은 원래 막혀 있다 → **사실상 불가로 본다** | Knox e-fuse가 끊어져 삼성 페이·보안 폴더 등을 영구히 못 쓴다. 보증이 사라진다. OTA 업데이트를 못 받는다. 커널 버그로 오히려 불안정해질 수 있다 |
| 커스텀 커널 (PREEMPT_RT) | 최악 지연을 줄임 | 위와 같은 이유로 막힘. 폰에 PREEMPT_RT를 올린 XDA 사례는 찾지 못함 | 드라이버 호환, 센서·모뎀 동작이 보장되지 않음 |
| 리눅스 폰 OS (postmarketOS 등) | 일반 리눅스와 RT 커널을 쓸 수 있음 | S24 지원 여부는 확인 못 함(위키 접근이 막힘). 최신 플래그십은 대체로 센서·GPU·모뎀 지원이 부족함(추정) | 카메라·센서·셀룰러를 못 쓸 수 있다. 폰을 쓰는 이유가 사라진다 |
| 센서 허브(CHRE) / Hexagon DSP / NPU에 코드 올리기 | 실시간에 가장 가까운 자리 | 제조사와 신뢰받는 시스템 앱만 쓸 수 있다. Exynos용 Samsung Neural SDK는 외부 지원이 끝났다는 조사 내용(검토에서 원문 미확인, 미검증)이 있고 NNAPI는 폐기되었다 → **불가**(SDK 항목이 틀려도 결론은 같다) | — |
| 참고: 상용 보드 (ModalAI VOXL 2, 단종된 Snapdragon Flight) | 같은 SoC 계열에서 PX4·ArduPilot을 DSP 위 QuRT RTOS로 실행 | 폰이 아니라 전용 보드다 | 상용 제품도 실시간 부분은 따로 떼어 낸다. 우리는 그 역할을 STM32H7이 맡는다 |

결론: S24에서 강한 방법은 **현실적인 길이 아니다**. 위험(벽돌·보안 기능 상실)은 크고, 얻는 것(바깥 루프 지터 개선)은 우리 구조에서 꼭 필요하지 않다.

---

## 4. 우리 구조에서 권장하는 폰 앱 설정

구조: S24 = 바깥 루프(항법, 자세·속도 목표, 10–50 Hz). STM32H7 = 안쪽 각속도·자세 루프(400 Hz 이상)와 페일세이프 (CR-E1).

**폰 쪽 (모두 루트 없이 가능)**
1. 루프는 **포그라운드 서비스**에서 돌린다. PARTIAL_WAKE_LOCK을 잡고, 배터리 최적화 제외를 켜고, 삼성 배터리 설정을 "제한 없음"으로 한다. 화면은 켜 둔다. DroidDrone 설명서에 "앱이 앞에 없거나 화면이 꺼지면 failsafe"라는 경험이 있다.
2. 루프 주기는 **20–50 Hz**로 잡는다. 100 Hz 이상을 목표로 하지 않는다. 몇 ms의 지터는 주기의 10% 안쪽이 된다.
3. 루프는 **NDK 전용 스레드**에서 돌리고 Java 쪽 할당을 줄인다. setThreadPriority를 허용되는 만큼 올리고(URGENT_AUDIO는 SecurityException 가능), ADPF 성능 힌트를 켠다. 시험 때는 Fixed Performance Mode(adb)도 비교해 본다(과열 주의). 단 이것은 "조금이라도 나아지면 좋은" 수준이다.
4. 명령마다 **순번과 폰 시각(타임스탬프)** 을 붙여 보낸다. STM32가 늦거나 빠진 명령을 알아챌 수 있게 하기 위해서다.
5. **Lock Task(Device Owner) 키오스크**를 켠다. 비행 중 알림·홈·최근 앱·다른 앱으로 넘어가는 것을 막는다. 수신 전화를 Lock Task가 어떻게 처리하는지는 문서에 없다 **[확인 필요]**. 지터 대책이 아니라 사고 방지 대책이다.
6. 비행 때는 **비행기 모드 + 필요한 무선만** 켠다. 전화 차단은 이것으로 확실히 한다. 자동 업데이트·동기화를 끄고 쓰지 않는 앱을 정리한다.
7. 영상 녹화·인식은 제어 루프와 다른 스레드에서 돌리고, 같이 켰을 때 주기 분포를 따로 잰다. Polito 사례에서 영상을 같이 켜면 지연이 늘었다.
8. ADPF Thermal API로 발열 경고를 받으면 착륙이나 RTL을 판단하는 데 쓴다.

**STM32 쪽 (폰을 믿지 않는 설계)**
- 폰 명령 **워치독**을 둔다. 일정 시간 명령이 없으면 STM32 혼자 자세를 유지하고, 호버 → 착륙 또는 RTL로 간다. 타임아웃 값은 **[확인 필요]** 다. 참고로 Polito는 32 ms, DJI Virtual Stick은 명령이 끊기면 제자리 호버한다. 50 Hz 바깥 루프라면 약 100–200 ms로 잡는 것을 출발점으로 제안한다(추정). (Polito의 32 ms 후 동작은 피드백 없는 모터 구동이라 우리 워치독 동작의 본보기는 아님)
- 자세용 IMU와 기압계는 STM32 쪽 센서를 쓴다. 폰 지자기 센서는 모터 간섭에 차폐되어 있지 않다.
- 폰 명령은 한계값으로 자르고 변화율을 제한해서 받는다.

**S24에서 먼저 잴 것** (작은 시험 앱 하나, 약 10분)
- 50 Hz와 100 Hz 루프의 주기 분포(평균, 99.9%, 최댓값)를 잰다. 조건은 (a) 아무것도 안 함, (b) 영상과 무선을 켬, (c) 화면 끔 또는 키오스크.
- USB나 UART로 STM32와 주고받는 왕복 지연(공개 수치를 찾지 못함).
- 이 기기에서 지원되는지: Sustained Performance, getExclusiveCores, Fixed Performance Mode(adb), AAudio MMAP의 FIFO 여부, 자이로 최대 Hz.
- 측정 전까지 이 문서의 S24 지터는 모두 **추정**이다.

---

## 5. 출처

공식 문서
- [Lock task] https://developer.android.com/work/dpc/dedicated-devices/lock-task-mode
- https://source.android.com/docs/devices/admin/testing-setup
- [Knox] https://docs.samsungknox.com/admin/knox-manage/new-console/configure-kiosks/build-a-single-app-kiosk/
- https://docs.samsungknox.com/admin/knox-configure/how-to-guides/profiles/configure-prokiosk-mode/
- [AOSP performance] https://source.android.com/docs/core/power/performance
- [ADPF] https://developer.android.com/games/optimize/adpf
- [PerformanceHintManager] https://developer.android.com/reference/android/os/PerformanceHintManager , NDK: https://developer.android.com/ndk/reference/group/a-performance-hint (옛 주소 …/adpf/performance-hint-api 는 404)
- [Fixed performance] https://developer.android.com/games/optimize/adpf/fixed-performance-mode
- https://developer.android.com/games/optimize/adpf/thermal
- [jank_jitter] https://source.android.com/docs/core/debug/jank_jitter
- [GameManager] https://developer.android.com/reference/android/app/GameManager
- [Process] https://developer.android.com/reference/android/os/Process
- [contrib] https://source.android.com/docs/core/audio/latency/contrib
- [AAudioService.cpp] https://android.googlesource.com/platform/frameworks/av/+/refs/heads/main/services/oboeservice/AAudioService.cpp
- [AOSP audio design] https://source.android.com/docs/core/audio/latency/design
- https://gitlab.e.foundation/e/os/android_frameworks_base/-/commit/07b0465095bd9ab3412caefa4fcacbdc3825c64b
- [AOSP af91a91c5c] https://android.googlesource.com/platform/frameworks/native/+/af91a91c5c
- [SensorDirectChannel] https://developer.android.com/reference/android/hardware/SensorDirectChannel
- https://doc.qt.io/qt-6.12/compatmap.html
- https://monado.pages.freedesktop.org/monado/u__android_8h_source.html

포럼·커뮤니티 (레딧 대신)
- https://discuss.ardupilot.org/t/use-a-smartphone-as-flight-controller/10454
- https://discuss.ardupilot.org/t/companion-computer-out-of-an-android-phone/89633
- https://diydrones.com/profiles/blogs/androcopter-use-you-smartphone-as-an-autopilot
- https://community.robotshop.com/forum/t/android-phones-as-flight-computers/24242
- [B4X] https://www.b4x.com/android/forum/threads/timee-period-inconsistent.110922
- [HN] https://news.ycombinator.com/item?id=7988807
- https://doc.servo.org/src/servo_base/threadboost.rs.html
- [proandroiddev] https://proandroiddev.com/android-battery-optimization-for-avoiding-doze-mode-and-app-standby-83cd379ee75b
- https://hackmag.com/mobile/android-realtime
- https://www.notebookcheck.net/Exynos-2400-trades-blows-with-Snapdragon-8-Gen-3-for-Galaxy-in-gaming-performance.794841.0.html
- https://9to5google.com/2025/07/26/samsung-galaxy-one-ui-8-bootloader-unlock/
- https://www.androidauthority.com/samsung-bootloader-unlocking-disabled-one-ui-8-3581366 (검토 때 403)
- https://discuss.privacyguides.net/t/samsung-bootloader-no-longer-unlockable-on-one-ui-8/29541
- [sammobile] https://www.sammobile.com/news/galaxy-s24-korea-might-use-exynos-2400-chip/
- https://tuxphones.com/postmarketos-2021-linux-300-phones-glacier-powervr/

프로젝트·논문
- [polito] https://webthesis.biblio.polito.it/19092/1/tesi.pdf (https://webthesis.biblio.polito.it/19092/)
- https://github.com/IvanSchulz/DroidDrone
- https://cloud.ardupilot.org/andruav-index.html
- https://www.grasp.upenn.edu/projects/smartphones-power-flying-robots
- https://spectrum.ieee.org/a-smartphone-is-the-brain-for-this-autonomous-quadcopter
- https://epublications.marquette.edu/theses_open/178/
- [Kołek] https://www.researchgate.net/publication/269834543_Application_of_Android_OS_as_real-time_control_platform_Zastosowanie_systemu_Android_jako_platformy_czasu_rzeczywistego (검토 때 403, 같은 논문: https://journals.agh.edu.pl/automat/article/view/1641 )
- [IJACSA] https://thesai.org/Downloads/Volume6No3/Paper_2-Android_Application_to_Assess_Smartphone_Accelerometers.pdf (옛 주소 ftp.saiconference.com 은 DNS 오류)
- [arXiv] https://arxiv.org/pdf/2110.06363
- https://www.sigmobile.org/mobisys/2014/epubMainConference/sys180-yanAFG.epub
- https://www.embedded.com/?p=4429113

사례 표 전체(Bremen, IOIO, Captain Buzz, VOXL, DJI Virtual Stick 등)와 그 출처는 `PHONE_FC_PROJECTS.md`에 있다.
