# ANDROID_REALTIME.md 독립 검토

검토: 2026-10-13. 검토 담당은 대상 파일을 고치지 않았다. 이 파일만 새로 만들었다.
대상: `design/research/avionics/ANDROID_REALTIME.md`
방법: 문서의 주장마다 출처를 직접 열어 봤다(WebFetch·curl·PDF 텍스트 추출).
- 열지 못한 곳: ResearchGate와 androidauthority는 403이었다. 그래서 같은 논문의 AGH 저널 페이지와 9to5google로 대신 확인했다.
- `ftp.saiconference.com`은 DNS 오류가 났다. 같은 PDF를 `thesai.org`에서 받아 확인했다.

## 판정 요약

**결론("그런 모드는 없다", "폰은 바깥 루프, STM32H7은 자세 루프와 페일세이프", CR-E1 유지)은 맞다.** 출처와 맞고 과장도 없다.
다만 고칠 곳이 있다.
- 세부 근거 중 **틀린 것 2건**, **출처가 주장을 뒷받침하지 않는 것 2건**, **빠진 선택지 1건**이 있다.
- 그 밖에 문구를 다듬을 곳이 몇 군데 있다.

→ **조건부 통과 (아래 "고칠 목록" 반영 후 통과)**

---

## 1. 확인된 주장 (그대로 둬도 됨)

| 문서 위치 | 주장 | 확인 결과 | 출처 |
|---|---|---|---|
| §2 표 4번 | SensorDirectChannel 명목 800 Hz, 실제는 명목값의 55–220% | **맞음.** RATE_NORMAL 50 / FAST 200 / VERY_FAST 800 Hz, 각각 "55% to 220% of nominal". | https://developer.android.com/reference/android/hardware/SensorDirectChannel |
| §2 표 4번 | HIGH_SAMPLING_RATE_SENSORS 권한이 있으면 200 Hz 상한이 풀림 | **맞음.** SensorManager 문서: 리스너는 200 Hz 초과, Direct channel은 RATE_NORMAL 초과에 권한이 필요하다. | https://developer.android.com/reference/android/hardware/SensorManager |
| §2 표 4번 | 마이크 토글과 200 Hz 제한 (AOSP af91a91c5c) | **사실은 맞음, 문구가 헷갈림**(→ 고칠 목록 C3) | https://android.googlesource.com/platform/frameworks/native/+/af91a91c5c |
| §2 표 6번 | Sustained Performance: CTS 30분, 프레임레이트 변화 5% 미만. 전용 코어는 선택 기능 | **맞음.** 문서에는 "OEMs can implement"라고만 있고 CDD 의무라는 말은 없다. 전용 코어에는 CTS 시험이 없고 systrace로 확인하라고 한다. | https://source.android.com/docs/core/power/performance |
| §2 표 6번 | getExclusiveCores | **맞음.** API 24부터 있다. 포그라운드 프로세스에만 코어를 돌려주고, "On some devices"라고 적혀 있다. | https://developer.android.com/reference/android/os/Process |
| §2 표 9번 | Lock Task는 DPC 허용 목록 방식, 알림·홈·최근 앱을 막음. 성능 이야기는 없음 | **맞음.** 문서 어디에도 성능·스케줄링 언급이 없다. | https://developer.android.com/work/dpc/dedicated-devices/lock-task-mode |
| §2 표 9번 | Device Owner는 계정 없는 초기화 상태에서 adb로 지정 | **맞음.** "Factory reset … Ensure the device does not contain any user accounts", `adb shell dpm set-device-owner …` | https://source.android.com/docs/devices/admin/testing-setup |
| §2 표 9번 | Knox ProKiosk = 전용 기기 모드, 성능 언급 없음 | **맞음.** 가격은 그 페이지에 없다(Knox Configure 라이선스 페이지가 따로 있음). | https://docs.samsungknox.com/admin/knox-configure/how-to-guides/profiles/configure-prokiosk-mode/ |
| 실측표 | Polito 2021, Pixel 4: 지연 5.73 ms, 주기 4.93 ms, 표본이 빠지면 10–15 ms, 모터 명령 약 100 Hz로 비행 | **맞음.** 결론 장에 "the drone flies and it is stable"이 있다. 지연 원인으로 "sensors latency and the garbage collection"을 든다. 3.x절에 "C++ … no latency improvement"가 있다. | https://webthesis.biblio.polito.it/19092/1/tesi.pdf |
| §4 STM32 쪽 | Polito 워치독 32 ms | **수치는 맞음.** 다만 동작 설명을 붙여야 한다(→ C7). | 같은 PDF 5장 |
| 실측표 | Kołek 2013: 50 ms 타이머, 평균 49.999 ms, 표준편차 1.51 ms, 250 ms 초과는 통화·인터넷 연결 중 | **맞음.** 측정 100만 회 이상이고 Java, 실시간 확장 없음. | https://journals.agh.edu.pl/automat/article/view/1641 |
| 실측표 | AndroCopter, Nexus 4: 목표 5 ms, 일부 루프가 20 ms를 넘김 | **맞음.** 원문: "supposed to have a period of 5 ms", "some loops can last more than 20 ms" | https://diydrones.com/profiles/blogs/androcopter-use-you-smartphone-as-an-autopilot |
| 실측표 | IJACSA 2015: FASTEST 5.06 ms ± 4 ms, GAME 20.6 ms ± 7.8 ms | **맞음.** 원문에 "Sampling periods of 50 mS are not uncommon"도 있다. | https://thesai.org/Downloads/Volume6No3/Paper_2-Android_Application_to_Assess_Smartphone_Accelerometers.pdf (문서에 적힌 saiconference 주소는 DNS 실패) |
| 실측표 | 안드로이드 문서: UI 스레드 지터 1–2 ms, 커널 6.6 ms ~ 30 ms 이상 정지 | **수치는 맞음, 출처 URL이 빠짐**(→ C5) | https://source.android.com/docs/core/debug/jank_jitter |
| §4-1 | DroidDrone: "앱이 앞에 없거나 화면이 꺼지면 failsafe" | **맞음.** README 원문: "If it is not in the foreground or screen will be turned off then it causes a failsafe." | https://github.com/IvanSchulz/DroidDrone |
| §3 | One UI 8부터 부트로더 잠금 해제 제거 보도, 삼성 공식 확인 없음, 미국판은 원래 막힘 | **맞음.** 9to5google는 "unclear if … devices already on the market"이라고 덧붙인다. Privacy Guides 포럼은 One UI 8로 올리면 되돌릴 수 없다고 한다. | https://9to5google.com/2025/07/26/samsung-galaxy-one-ui-8-bootloader-unlock/ , https://discuss.privacyguides.net/t/samsung-bootloader-no-longer-unlockable-on-one-ui-8/29541 |
| §2 표 1번 | B4X 6.4초 사례 | **수치는 맞음, 맥락이 과장됨**(→ C6) | https://www.b4x.com/android/forum/threads/timee-period-inconsistent.110922 |

## 2. 고칠 목록

### 틀림 (반드시 수정)

**C1. §2 표 7번 "클럭 고정은 루트 필요" → 틀림. 빠진 선택지가 있다.**
- 안드로이드 ADPF 문서에 루트 없이 adb만으로 CPU·GPU 클럭을 고정하는 **Fixed Performance Mode**가 있다.
  - 명령: `adb shell cmd power set-fixed-performance-mode-enabled true`
  - 출처: https://developer.android.com/games/optimize/adpf/fixed-performance-mode
- 문서가 밝힌 한계:
  - 고정되는 지점은 기기마다 다르다. 최대 성능이 아니다.
  - 계속 유지되지 않고 과열될 수 있다.
  - 코어 선택은 그대로 바뀐다.
  - 벤치마크용 기능이다.
- 삼성 기기가 이 명령을 따르는지는 [확인 필요]이다.

고칠 문안:
> 7번 루트 칸: "아니오 (클럭 고정은 adb `cmd power set-fixed-performance-mode-enabled true`로 루트 없이 가능. 벤치마크용이고, 고정 지점은 기기마다 다르며 과열될 수 있다. S24 지원은 확인 필요)"

§4 "S24에서 먼저 잴 것"의 지원 여부 목록에도 "Fixed Performance Mode"를 넣는다.

**C2. 실측표 "arXiv 2021: 지터는 2–5%로 작지만" → 틀림.**
- 논문(Shepherd 외, arXiv 2110.06363 v4) 원문:
  - 지자기 센서: 0.5% 미만
  - 가속도계·중력·선가속도: Poco F1 12% 미만, Pixel 4A 2% 미만, Moto G5 2.5% 미만
  - 자이로·회전 벡터의 지터가 가장 크다.
  - 최악의 경우 중력·선가속도 센서가 요청보다 40% 빠르게 샘플링했다.
- 측정 근거는 "센서 칩 타임스탬프"가 아니다. 연속된 SensorEvent의 타임스탬프 차이다.

고칠 문안:
> "arXiv 2021 (Poco F1, Pixel 4A, Moto G5) | SensorEvent 타임스탬프 간격 | 지터는 기기·센서마다 0.5% 미만에서 12% 이상(Poco F1)까지 다르다. 요청 주기보다 최대 40% 빠르게 샘플링되기도 한다."

### 출처가 주장을 뒷받침하지 않음

**C3. §2 표 8번 AAudio: "오디오 서버가 콜백 스레드를 SCHED_FIFO 우선순위 1–3으로 올려 줌 … 약 2 ms 주기가 가능" — 인용한 [AOSP audio design] 페이지에는 이 내용이 없다.**
- 그 페이지에 있는 것은 두 가지뿐이다.
  - **fast mixer(서버 쪽)**가 SCHED_FIFO로 돈다.
  - 권장 주기가 2–3 ms다.
- 앱 콜백 스레드가 FIFO를 받는다는 말은 없다. FAST 플래그는 "hint"이고 보장되지 않는다고 적혀 있다.
- 다른 출처로 본 사실:
  - contrib 페이지: 오디오 스레드는 우선순위 **2 또는 3**이다(1은 다른 용도로 권장).
  - AOSP `AAudioService::registerAudioThread`: 클라이언트 스레드에 `kRealTimeAudioPriorityClient`를 요청한다.
  - 출처: https://source.android.com/docs/core/audio/latency/contrib , https://android.googlesource.com/platform/frameworks/av/+/refs/heads/main/services/oboeservice/AAudioService.cpp
- 그러므로 "앱 콜백 스레드가 FIFO가 될 수 있다"는 그럴듯하다. 하지만 구체 값(1–3)과 "약 2 ms"는 앱 스레드에 대해 확인되지 않았다.

고칠 문안:
> "AAudio 저지연 스트림의 콜백 스레드는 오디오 서비스가 실시간 우선순위(SCHED_FIFO, 앱용 우선순위 약 2)로 올려 줄 수 있다. 다만 보장되지 않고(FAST는 힌트), 실제 주기는 기기의 버스트 크기에 달렸다(서버 믹서 권장 2–3 ms). 비행 타이머로 쓰는 것은 **추정**이다. [contrib], [AAudioService.cpp]"

**C4. §2 표 7번 [HN] "스케줄러가 affinity를 무시한다는 보고" — 근거가 약하다.**
- 출처는 2014년 HN 댓글 하나다("Apparently doesn't work on Android", 모바일 게임 개발자들에게서 들은 말).
- 문안을 "2014년 HN 댓글 하나의 전언(일화)"로 낮춘다.
- 함께 적을 것: 공식 문서는 getExclusiveCores와 `sched_setaffinity()`를 같이 쓰라고 안내한다(Process 문서).

### 출처 누락·맥락 보강

**C5. 실측표 "안드로이드 문서" 줄에 출처 URL이 없다.** §5에 https://source.android.com/docs/core/debug/jank_jitter 를 추가한다. 내용도 정확히 쓴다.
- 6.6 ms는 **SCHED_FIFO 스레드조차** 두 지피(CONFIG_HZ=300) 동안 실행되지 못한 사례다.
- 30 ms 이상은 Wi-Fi NET_RX softirq 하나가 30 ms 넘게 돈 사례다.

§3 표 1번("루트 + SCHED_FIFO … 지터 2 ms 이하 목표")에 한 줄 덧붙인다.
> "다만 같은 문서에서 SCHED_FIFO 스레드도 6.6 ms 밀렸고, Wi-Fi 드라이버 softirq가 30 ms 넘게 CPU를 잡은 사례가 있다. 루트+FIFO도 드라이버 쪽 정지는 못 막는다."

**C6. §2 표 1번 "이 설정이 없을 때 … 타이머 주기가 6.4초까지 늘어난 사례" → 과장.**
- B4X 글의 실제 내용:
  - **2초 타이머**가 가끔 약 6.4초가 됐다.
  - 원인은 밝혀지지 않았다(작성자는 다른 프로세스를 의심).
  - Doze·화면 꺼짐 조건은 글에 없다.
  - 제안된 대책은 서비스 + partial wake lock이다. 글쓴이는 "worked pretty well"이라고 했다.

고칠 문안:
> "포럼(B4X)에서 2초 타이머가 가끔 6.4초로 늘어난 사례가 있고, 서비스 + partial wake lock으로 크게 나아졌다고 보고됨(원인 미확정)."

**C7. §4 "참고로 Polito는 32 ms" → 동작 설명을 붙인다.**
- Polito의 Arduino는 32 ms 동안 폰 데이터가 없으면 "actuate the motors without any feedback loop"로 바뀐다. 즉 **피드백 없이** 모터를 돌린다.
- 자세 유지형 페일세이프가 아니므로 우리 설계의 참고값으로만 써야 한다.

문안 끝에 붙인다.
> "(Polito의 32 ms 후 동작은 피드백 없는 모터 구동이라 우리 워치독 동작의 본보기는 아님)"

### 작은 정정·보강 (권장)

- **C8. 실측표 Polito "영상과 MAVLink를 같이 켜면 6.10 ms"**
  - 정확히는 MAVLink + **HD(1280×720) 영상**일 때 6.10 ms다. 320×240 영상과 같이 켜면 5.94 ms다.
  - 같은 맥락으로, Polito가 시험한 것은 **자세 제어기**뿐이다. 고도·위치 제어기는 "have not been tested"다. "비행 성공"을 "자세 안정 비행 성공(고도·위치 제어는 미시험)"으로 쓴다.
- **C9. §2 표 4번 마이크 토글 문구** "마이크 개인정보 토글이 꺼져 있으면 200 Hz"는 반대로 읽힐 수 있다.
  - AOSP 커밋 원문: "If the microphone toggle is on: all apps are throttled at 200Hz". 여기서 토글은 마이크 **차단** 토글이다.
  - 고칠 문안: "설정에서 마이크 접근을 차단하면(개인정보 보호 토글 켬) 권한이 있어도 모든 앱이 200 Hz로 제한된다."
  - 권한이 없으면 Direct channel은 RATE_NORMAL(50 Hz)까지라는 점도 적는다.
- **C10. §2 표 7번 setThreadPriority(-19 / URGENT_AUDIO)**
  - Process 문서에는 "Applications should not normally change to this priority"라고 적혀 있다.
  - 권한이 없으면 SecurityException을 던질 수 있다고도 적혀 있다.
  - "가능"을 "호출은 가능, 기기에서 실제로 적용되는지 확인 필요"로 바꾼다.
- **C11. §5 출처의 ADPF 주소** https://developer.android.com/games/optimize/adpf/performance-hint-api 는 **404**다. 아래 주소로 바꾼다.
  - https://developer.android.com/reference/android/os/PerformanceHintManager
  - NDK: https://developer.android.com/ndk/reference/group/a-performance-hint
  - Thermal: https://developer.android.com/games/optimize/adpf/thermal
- **C12. §5 출처의 IJACSA 주소**(ftp.saiconference.com)는 DNS 오류로 열리지 않는다. https://thesai.org/Downloads/Volume6No3/Paper_2-Android_Application_to_Assess_Smartphone_Accelerometers.pdf 를 함께 적는다.
- **C13. 기기 전제(머리말)**
  - 출시 전 보도에 따르면 한국판 S24(SM-S921N)는 Exynos 2400이다. S24 **Ultra**는 한국 포함 전 지역이 Snapdragon 8 Gen 3다.
  - 출처: https://www.sammobile.com/news/galaxy-s24-korea-might-use-exynos-2400-chip/ (출시 전 보도라 [확인 필요]는 유지)
  - 덧붙일 문구: "Ultra라면 Snapdragon"
- **C14. §4-5 Lock Task "비행 중 … 전화 … 막는다"**
  - Lock Task 문서에는 수신 전화를 어떻게 처리하는지 나오지 않는다. 알림·홈·최근 앱·다른 앱 실행 차단만 확인된다.
  - 전화 차단은 비행기 모드(6번)로 확실히 하고, Lock Task에서 수신 전화 동작은 [확인 필요]로 적는다.
- **C15. §3 "Exynos용 Samsung Neural SDK 외부 지원 종료"**는 이번 검토에서 원문을 확인하지 못했다(미검증으로 남김). 이 항목은 결론("불가")에 영향이 없다.

## 3. 결론에 미치는 영향

- C1(adb 클럭 고정)은 루트 없이 쓸 수 있는 선택지를 하나 더한다. 그러나 이것도 선점 지터나 드라이버 정지는 막지 못한다. 결론("FC 모드는 없다", "STM32가 자세·페일세이프")은 그대로다.
- C2, C5를 고치면 지터 근거가 더 정확해진다. 결론 쪽 근거는 오히려 강해진다. SCHED_FIFO로도 수 ms~수십 ms가 밀린다.
- 권장 설정 1–10과 STM32 워치독 제안(100–200 ms, 추정)은 바꿀 필요가 없다. 다만 C7의 문구는 넣는다.

## 마지막 답

**고칠 목록 (조건부 통과)**
- 필수: C1(클럭 고정은 adb로 루트 없이 가능, 빠진 선택지), C2(arXiv 지터 수치), C3(AAudio 주장의 출처 불일치와 수치 정정), C6(B4X 맥락), C7(Polito 32 ms가 피드백 없는 동작이라는 점)
- 권장: C4, C5, C8–C15
- 결론과 권장 구조(CR-E1)는 **유지**한다.
