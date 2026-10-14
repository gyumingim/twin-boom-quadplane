# OS 간섭 · 발열 · 전력 — 루트 없이 더 할 수 있는 것 (조사, 2026-10-14)

- 작성: 조사 담당. 폰은 건드리지 않았다. 기준 문서 아님.
- 기기: Galaxy S24 SM-S921N (Exynos 2400, Android 16 / One UI 8, 루트 없음, 부트로더 잠금).
- 먼저 읽은 것: `LATENCY_OPTIMIZE.md`(+_review), `LATENCY_KNOBS.md`, `ANDROID_REALTIME.md`(+_review), `ANDROID_RT_API.md`, `ANDROID_RT_COMMUNITY.md`, `PHONE_FC_PROJECTS.md`, `PHONE_FC_SETUP.html`, `DEBLOAT_LOG.md`.
  이 문서에서는 그 문서들에 이미 있는 것(Lock Task 기본 설명, FGS + WakeLock + 배터리 최적화 예외, Sustained, ADPF 기본, AAudio FIFO, 무선 끄기, 앱 21개 끄기, Game Mode 기본)은 다시 쓰지 않는다. 새 내용이거나, 기존 결론을 바꾸는 증거만 적는다.
- 표기: **확인** = 문서·소스로 확인, **추정** = 측정·문서로 확인되지 않은 판단, **불가** = 루트 없이 안 됨. 루트·부트로더 해제가 필요한 것은 **[루트]** 로 표시한다(S24 국내판에서는 사실상 불가로 본다).
- 고칠 문제 기호: (a) 40 ms 상류 멈춤, (b) adb 전용 설정을 PC 없이 쓰기, (c) 발열, (d) 폰↔STM32 USB 지연, (e) OS 간섭 차단.
- USB 경로 자체는 같은 폴더의 `usb-path.md`(다른 담당)가 다룬다. 여기서는 OS 쪽에서 USB에 영향을 주는 것만 적는다.

---

## 0. 요약 — 상위 후보

| 순위 | 후보 | 고치는 것 | 루트 | 될 가능성 | 비용 |
|---|---|---|---|---|---|
| 1 | **40 ms = 안드로이드 배경 그룹의 timer slack 40 ms라는 가설 확인** (C1) | a | 아니오 | 가설(추정). 확인 명령은 읽기 전용이라 바로 가능 | 거의 0 |
| 2 | **"비행 중 화면 끔"을 "화면 켬 + 검은 화면 + 최저 밝기"로 바꾸기** (C2) | e, a, c | 아니오 | 확인(cpuset 규칙) + 추정(효과 크기) | 작음 |
| 3 | **비행 전 adb 명령을 PC 없이: Fixed Performance가 USB를 뽑은 뒤에도 유지되는지 먼저 확인 → 안 되면 Shizuku** (C3, C4) | b | 아니오 | C4 추정(유지될 가능성 높음), C3 확인(재부팅마다 다시 시작) | 작음~중간 |
| 4 | **열 감시를 API 36 리스너 + 10 s 폴링으로 → STM32에 넘기는 기준으로 사용** (C10) | c | 아니오 | 리스너는 확인(API 36, 기능 플래그 있음), S24에서 작동 여부는 [확인 필요] | 작음 |
| 5 | **스핀 대신 덜 뜨거운 대기: FIFO 콜백 안에서 `ALooper_pollOnce(1)` 또는 WFE 대기** (C11) | c | 아니오 | 추정(측정 필요) | 작음 |
| 6 | **삼성 자동 재시작·절전 자동 켜짐·DND·진동 끄기** (C7, C8) | e | 아니오 | 확인(설정 존재), 효과는 사고 예방 | 거의 0 |
| 7 | Device Owner + Lock Task(`LOCK_TASK_FEATURE_NONE`, `DISALLOW_CREATE_WINDOWS`) + 시스템 업데이트 동결 (C6) | e | 아니오 | 확인. 단 **폰 초기화(계정 없음) 필요** | 큼(초기화) |

**기존 결론을 바꾸는 증거 (1장에 자세히)**
1. 측정된 멈춤 크기(41.8~44 ms)가 AOSP `task_profiles.json`의 배경 그룹 timer slack **40 ms**와 거의 같다. "어딘가에 40 ms 타이머가 있다(추정)"는 기존 해석에 구체적 후보가 생겼다.
2. `PHONE_FC_SETUP.html`의 "비행 중 화면 끔"은 측정 조건(화면 켬, 맨 앞 앱)과 다르다. 화면을 끄면 앱이 top-app이 아니게 되어 cpuset이 바뀌고, 그때 코어 고정이 풀린다(`LATENCY_KNOBS.md` 1장의 cpuset 규칙). 지금의 측정값을 화면 끔 비행에 그대로 쓸 수 없다.
3. ADPF "효과 없음"(r05)은 **Fixed Performance를 켠 상태**에서 잰 것이다. 비행 중에 FPM을 못 쓰면 비교 대상이 달라지므로 FPM 끈 조건에서 다시 재야 한다.
4. Fixed Performance 공식 문서는 "지속 가능한 낮은 동작점이며 무한정 유지할 수는 없고, 과열될 수 있다"고 쓴다. 비행 중 FPM을 쓰는 것이 발열 면에서 공짜가 아니다.

---

## 1. 기존 결론을 바꾸거나 보강하는 증거

### 1.1 40 ms 상류 멈춤과 timer slack 40 ms (a) — 가설
- **사실(확인)**: AOSP `task_profiles.json`에 `TimerSlackHigh` = `SetTimerSlack`, `Slack: 40000000`(40 ms), `TimerSlackNormal` = 50000(50 µs)이 정의돼 있다. `TimerSlackHigh`는 `SCHED_SP_BACKGROUND`, `CPUSET_SP_BACKGROUND`, `Dex2OatBootComplete`에 들어 있다. top-app·foreground·system 그룹은 50 µs다.
  출처: https://android.googlesource.com/platform/system/core/+/refs/heads/main/libprocessgroup/profiles/task_profiles.json
- **사실(확인)**: 리눅스는 실시간(SCHED_FIFO/RR) 스레드에는 slack을 0으로 둔다. 2024년 커밋 "hrtimer: Use and report correct timerslack values for realtime tasks"가 이를 모든 타이머 경로에 일관되게 적용했고 6.1·6.6 안정판에도 들어갔다.
  출처: https://lkml.iu.edu/hypermail/linux/kernel/2408.1/05700.html , https://lkml.rescloud.iu.edu/2408.2/10589.html
- **해석(추정)**: timer slack은 "시간 제한이 있는 대기(nanosleep, poll/epoll 시간 제한, 조건 변수 timed wait)"의 깨는 시각을 최대 slack만큼 늦출 수 있다. 센서 경로(허브 드라이버 → HAL → SensorService → 앱) 중 **일반(CFS) 스레드가 배경 그룹에 있고 시간 제한 대기로 데이터를 퍼 나르는 곳**이 하나라도 있으면 "약 40 ms 동안 데이터가 안 오고, 그 뒤 한꺼번에 도착, 표본 손실 없음"이라는 r13 원시 기록과 같은 모양이 된다. 크기가 매번 41.8~44 ms(= 40 ms + 2 ms 표본 주기 정도)로 거의 일정한 것도 맞는다.
  - 반대 근거: SensorService 메인 스레드는 FIFO 10(`LATENCY_KNOBS.md` 0장)이라 slack 0이다. HAL이 드라이버를 시간 제한 없는 블로킹 read로 읽으면 slack은 상관없다. 그래서 범인이 있다면 **삼성 쪽 센서 데몬·HAL 보조 스레드**일 것이다. 무선을 다시 켠 뒤에만 나타났다는 관찰(PHONE_FC_SETUP)과의 관계는 설명하지 못한다(예: 어떤 프로세스가 재시작되며 다른 그룹에 들어갔다는 식의 설명은 추측일 뿐이다).
- **루트**: 확인은 아니오. 고치기(다른 프로세스의 그룹·slack 변경)는 **[루트]**.
- **앱에서 할 수 있는 것**: 원인이 이것이라면 앱에서는 못 막는다. 기존 결론("상류 원인은 앱에서 못 막음")은 그대로이고, 원인 후보가 하나 구체화될 뿐이다. 다만 **우리 앱 스레드 중 시간 제한 대기를 쓰는 CFS 스레드는 앱이 배경으로 밀리면 40 ms slack을 받는다**. 그래서 2번(C2, top-app 유지)이 중요해진다.
- **실험(읽기 전용, 1분)**:
  `adb shell 'ps -A -o PID,PCY,PRI,NI,NAME | grep -iE "sensor|chre|contexthub|ssp|sensorhub"'` (PCY 열: `fg`/`bg`/`ta`/`sy` 등 — toybox ps 도움말 https://landley.net/toybox/help.html#ps ),
  그 PID마다 `adb shell cat /proc/<pid>/cgroup`, 되면 `cat /proc/<pid>/timerslack_ns`(권한 거부 가능). `bg`·`background` 그룹이거나 slack이 40000000이면 가설이 강해진다.
  다음 단계: Perfetto에 `timer/hrtimer_expire_entry`, `sched/sched_waking`를 넣고, 멈춤이 끝나는 순간 어느 스레드가 **타이머로** 깨어났는지 본다(`LATENCY_KNOBS.md` 9(e) 설정에 이벤트 두 개 추가).
  `adb shell uname -r`로 커널 버전도 기록한다(위 RT slack 수정이 들어간 버전인지).

### 1.2 "비행 중 화면 끔"은 측정 조건과 다르다 (e, a)
- `LATENCY_KNOBS.md` 1장: cpuset이 바뀌면(top-app → foreground) 이전 affinity가 사라진다. 출처: https://docs.kernel.org/admin-guide/cgroup-v1/cpusets.html
- AOSP 성능 힌트 문서도 "기기는 앱의 프로세서 affinity를 자주 무시한다(devices often ignore an app's processor affinity)"고 쓴다. r03에서 43 s 뒤 코어 고정이 풀린 관찰과 같은 방향이다(확인: 문서 문구, 추정: 같은 원인).
  출처: https://source.android.com/docs/core/perf/performance-hint-api
- 화면을 끄면 액티비티가 멈추고, 앱은 포그라운드 서비스만 있는 상태가 된다. 그러면 top-app 그룹(slack 50 µs, 모든 큰 코어)에서 foreground 그룹으로 내려간다(그룹 이름은 위 task_profiles.json). 같은 문제로 DroidDrone은 "앱이 맨 앞이 아니거나 화면이 꺼지면 페일세이프"로 정해 두었다. 출처: https://github.com/IvanSchulz/DroidDrone
- 결론: **지금 측정값(r12 등)은 화면 켬 · 맨 앞 앱 조건에서만 유효하다.** 화면 끔 비행을 하려면 그 조건에서 다시 재야 한다. 아니면 C2처럼 화면을 켜 둔다.

### 1.3 ADPF "효과 없음"은 FPM 켠 상태의 결과다 (b, c)
- r05는 FPM 켬 + ADPF였다(`LATENCY_OPTIMIZE.md` 2장). FPM은 클럭 상한·하한을 고정하므로(아래 출처) ADPF가 클럭을 올릴 여지가 없었을 가능성이 크다(추정).
- NDK 문서: `reportActualWorkDuration`을 보내면 "시스템이 스레드 그룹의 스케줄링과 성능을 조정해 실제 시간을 목표에 가깝게 맞추려 한다". 실제 시간이 목표보다 훨씬 짧으면 클럭을 낮추는 쪽으로 갈 수 있다(문서는 "작업이 끝나면 클럭을 빨리 낮춰 전력 절약"이라고만 씀 — 추정).
  출처: https://developer.android.com/ndk/reference/group/a-performance-hint , https://source.android.com/docs/core/perf/performance-hint-api
- 비행 중에 FPM을 못 쓴다면, 의미 있는 비교는 "FPM 끔" 대 "FPM 끔 + ADPF"다. 이 측정은 아직 없다 → C12.

### 1.4 Fixed Performance는 발열 면에서 공짜가 아니다 (b, c)
- 공식 문서: "FPM은 최대 성능이 아니라 더 낮고 지속 가능한 동작점을 주지만, 그 동작점도 제한된 시간만 유지될 뿐 무한정 유지되지 않는다", "FPM에서도 과열될 수 있다", "코어 선택 같은 다른 동적 동작은 끄지 않는다". 재부팅 뒤 유지되는지, 자동으로 풀리는지는 문서에 없다.
  출처: https://developer.android.com/games/optimize/adpf/fixed-performance-mode
- 기존 문서는 FPM을 "비행 중 못 쓰는 좋은 설정"으로만 다뤘다. 수십 분 비행이면 FPM 자체가 열 문제를 만들 수 있다는 점을 더해야 한다.

---

## 2. 후보 방법

각 카드: 고치는 것 / 원리 / 루트 / S24·Android 16 가능성 / 예상 효과 / 비용·위험 / 실험 한 줄 / 출처.

### C1. timer slack 40 ms 가설 확인
1.1절 참조. (a) / 확인 아니오, 고치기 [루트] / 확인 명령은 가능 / 원인을 찾을 뿐 앱 쪽 해결책은 없음(추정) / 없음 / `ps -A -o PID,PCY,NAME | grep -i sensor` + `/proc/<pid>/cgroup` / task_profiles.json, LKML 링크(1.1).

### C2. 화면을 끄지 말고 "켜 둔 검은 화면"으로 비행
- **고치는 것**: (e) 앱이 맨 앞(top-app)에서 밀려나는 것, (a) 우리 스레드 쪽 지연이 다시 커지는 것, (c) 화면 전력.
- **원리**: 맨 앞 액티비티를 유지해야 top-app cpuset·slack 50 µs·코어 고정이 유지된다(1.2). `FLAG_KEEP_SCREEN_ON`, 화면 밝기 최저(`WindowManager.LayoutParams.screenBrightness = 0.0f~0.01f`), 전부 검은 화면. OLED는 검은 화소가 거의 전력을 쓰지 않는다. Android 문서: 어두운 테마는 "화면 기술에 따라 전력 사용을 크게 줄일 수 있다".
- **루트**: 아니오.
- **가능성**: 확인(표준 API). 
- **예상 효과**: 지금 측정 조건 그대로 비행할 수 있게 된다(이것이 핵심). 화면 전력 증가는 작다(추정, 미측정).
- **비용·위험**: 화면이 켜져 있어 터치 오작동 가능 → Lock Task(C6) 또는 터치 무시 오버레이. 화면 재생률 120 Hz → 60 Hz 고정도 함께(삼성 "화면 부드러움" 표준. `LATENCY_KNOBS.md` 7장에서 제안만 됨).
- **실험**: 같은 설정(r12)을 "화면 켬 · 검은 화면 · 밝기 최저"와 "화면 끔(FGS만)"으로 5 분씩 번갈아 재고, 각 회차에서 `sched_getcpu()` 분포와 `cat /proc/<pid>/cgroup`을 기록.
- **출처**: https://developer.android.com/develop/ui/views/theming/darktheme , https://docs.kernel.org/admin-guide/cgroup-v1/cpusets.html , https://github.com/IvanSchulz/DroidDrone

### C3. Shizuku(무선 디버깅으로 띄운 셸 권한 서비스)로 비행 전 adb 명령을 폰 혼자 실행
- **고치는 것**: (b). Fixed Performance, `cmd connectivity airplane-mode enable`, `settings put`, `dumpsys thermalservice` 같은 셸 전용 명령을 앱이 직접 실행.
- **원리**: Android 11+ 무선 디버깅으로 폰 자신에게 adb 연결을 만들고, shell uid로 도는 서버 프로세스를 띄운다. 앱은 그 서버를 통해 셸 권한으로 명령을 실행한다.
- **루트**: 아니오.
- **가능성**: 확인(공식 안내) — 단 **재부팅마다 다시 시작해야 한다**("Due to system limitations, the startup steps need to be performed again after each reboot"). 무선 디버깅을 켜려면 Wi-Fi 연결이 필요하다(추정, 안내서는 페어링에 "로컬 네트워크 접근"이 필요하다고만 씀). 서버가 무선 디버깅·Wi-Fi를 끈 뒤에도 살아 있는지는 공식 문서에 없다(사용자 보고만 있음) → [확인 필요].
- **예상 효과**: 비행 직전 폰 안에서 FPM 켜기·비행기 모드 켜기를 버튼 하나로. 지연 자체는 바꾸지 않는다.
- **비용·위험**: 개발자 옵션·무선 디버깅을 켜 둬야 함(보안 약화). 앱에 셸 권한 경로가 생김. 삼성 Auto Blocker가 켜져 있으면 USB 명령이 막힐 수 있다(지금 adb가 되므로 꺼져 있다고 추정).
- **실험**: Shizuku로 FPM을 켠 뒤 비행기 모드로 바꾸고 10 분 뒤 `cpu9/cpufreq/scaling_cur_freq`(읽기 가능하면)와 Shizuku 서버 생존(`pidof shizuku_server` 또는 앱의 ping)을 확인.
- **출처**: https://shizuku.rikka.app/guide/setup/ , https://discuss.grapheneos.org/d/31007-shizuku-and-findmydevice-fmd , https://docs.samsungknox.com/admin/fundamentals/whitepaper/samsung-knox-mobile-security/system-security/samsung-auto-blocker/

### C4. 가장 단순한 길: 비행 직전 PC(또는 다른 폰)에서 FPM 켜고 케이블 뽑기
- **고치는 것**: (b).
- **원리**: FPM은 PowerManagerService 안의 상태라 adb 세션이 끊겨도 유지될 가능성이 크다(추정, 문서에 언급 없음). "재부팅하면 풀림"도 문서에 없다(추정).
- **루트**: 아니오. **가능성**: 추정. 단, 이 기기에는 `get-fixed-performance-mode-enabled` 명령이 없어(검토 3.5) 상태를 직접 읽을 수 없다 → 클럭으로 간접 확인.
- **예상 효과**: 측정 조건(FPM 켬)과 비행 조건을 같게 만든다. 다만 1.4의 발열 문제가 따라온다.
- **비용·위험**: 비행 전 절차가 하나 는다. 다른 안드로이드 폰에서 USB-C OTG로 adb를 거는 것도 가능(추정).
- **실험**: FPM 켬 → USB 뽑기 → 측정 앱이 30 s마다 `/sys/devices/system/cpu/cpu*/cpufreq/scaling_cur_freq`·`scaling_max_freq`를 기록, 30 분. 값이 고정에서 풀리는 시각이 있으면 그 원인(열·화면·시간)을 본다. 이것을 FPM 끔 회차와 비교.
- **출처**: https://developer.android.com/games/optimize/adpf/fixed-performance-mode , `LATENCY_OPTIMIZE_review.md` 3.5

### C5. adb로 한 번만 권한 주기: `pm grant ... WRITE_SECURE_SETTINGS`, `DUMP`
- **고치는 것**: (b) 일부, (e), (c).
- **원리**: 개발용(development) 보호 수준 권한은 `adb shell pm grant <pkg> android.permission.WRITE_SECURE_SETTINGS`로 한 번 주면 재부팅 뒤에도 남는다(앱 개발자 보고). 그러면 앱이 비행 전 `Settings.Global/Secure` 값(애니메이션 0, 상시 검색 끄기 등)을 직접 바꿀 수 있다. **FPM은 설정 값이 아니라 셸 명령이라 이것으로는 안 된다**(추정).
- **루트**: 아니오. **가능성**: 확인(다수 앱이 이 방식 사용, 삼성 기기용 앱 포함).
- **예상 효과**: 비행 전 설정을 PC 없이 앱이 맞추고, 비행 뒤 원래대로 돌림. 비행기 모드 자체는 `airplane_mode_on` 값만 바꾸면 무선이 실제로 꺼지지 않는다(방송이 필요, 추정) → 비행기 모드는 사용자가 빠른 설정에서 직접 켜거나 C3로.
- **비용·위험**: 설정 실수로 폰 동작이 이상해질 수 있음 → 바꾸기 전 값을 앱이 저장.
- **실험**: `pm grant` 후 재부팅, `dumpsys package <pkg> | grep WRITE_SECURE_SETTINGS`로 유지 확인, 앱에서 `window_animation_scale` 바꾸고 되돌리기.
- **출처**: https://github.com/tribalfs/GalaxyMaxHzPub/wiki/How-to-grant-WRITE_SECURE_SETTINGS , https://f-droid.org/en/packages/io.github.muntashirakon.setedit

### C6. Device Owner + Lock Task를 "끝까지" 설정 (기존 문서보다 구체적으로)
- **고치는 것**: (e).
- **새 내용(기존 문서에 없던 것)**:
  - `setLockTaskFeatures(LOCK_TASK_FEATURE_NONE)`: 상태 표시줄 정보·알림·전원 메뉴까지 끔. 기본값은 전원 메뉴(GLOBAL_ACTIONS)만 켜짐. 전원 메뉴를 끄면 사용자가 전원도 못 끈다.
  - `onLockTaskModeEntering()`에서 `UserManager.DISALLOW_CREATE_WINDOWS`: 다른 앱·서비스의 토스트·대화상자·오버레이 차단(공식 문서).
  - 매니페스트 `android:lockTaskMode="if_whitelisted"`로 앱을 켜면 자동으로 Lock Task.
  - **시스템 업데이트**: `setSystemUpdatePolicy` + 동결 기간(freeze period, Android 9+, Device Owner만): 최대 90 일, 동결 사이 60 일 간격 필수. 동결 중 업데이트 알림·설치·수동 확인 모두 막힘. 삼성 Knox Manage도 같은 기능을 쓴다. Google Play 시스템 업데이트(메인라인)는 내려받기만 하고 **재부팅 때 설치**된다(자동 재부팅 없음).
  - **전화**: 공식 문서에 수신 전화 처리가 없다. MDM 업체 포럼에 "키오스크에서 알림·상태 표시줄을 막으면 수신 화면이 안 뜬다(벨만 울림)"는 사례가 있다. 비행 중에는 비행기 모드로 전화 자체가 안 오므로 문제 없음.
- **루트**: 아니오. **가능성**: 확인. 단 Device Owner는 **계정 없는 초기화 상태**에서만 adb로 지정 가능(기존 문서). 지금 폰이 개인 폰이면 초기화 부담이 크다.
- **예상 효과**: 지연 개선은 없음(기존 결론 유지). 비행 중 다른 창·알림·업데이트 사고 방지.
- **비용·위험**: 초기화. 전원 메뉴를 끄면 비상시 전원 끄기 어려움 → GLOBAL_ACTIONS는 남기는 것을 권함. Lock Task 안에서 USB 권한 대화상자가 뜨는지 [확인 필요](C9).
- **실험**: (초기화 결정 뒤) TestDPC로 Device Owner 지정 → Lock Task + DISALLOW_CREATE_WINDOWS 상태에서 USB 기기를 꽂아 권한 대화상자가 뜨는지, 알람 앱이 화면을 덮는지 확인.
- **출처**: https://developer.android.com/work/dpc/dedicated-devices/lock-task-mode , https://developer.android.com/work/dpc/system-updates , https://docs.samsungknox.com/admin/knox-manage/configure/profile/manage-profiles/set-system-update-freeze-period , https://www.hexnode.com/forums/topic/android-14-kiosk-mode-incoming-call-ui-not-showing-for-default-phone-app/

### C7. 삼성 자동 재시작 · 절전 모드 자동 켜짐 · 앱 절전 끄기
- **고치는 것**: (e).
- **원리·근거**:
  - **자동 재시작**: 삼성 "디바이스 케어 → 자동 최적화 → 자동 재시작 → 필요 시 재시작"은 화면이 꺼져 있고, 사용 중이 아니고, 배터리 30 % 이상이고, SIM 잠금이 꺼져 있을 때 폰을 재시작한다(삼성 공식). **화면 끔 비행(1.2)이면 조건에 걸릴 수 있다**(추정 — "사용 중 아님"의 판정 기준은 문서에 없음). 반드시 끈다. 예전 버전의 "예약 재시작"도 끈다.
  - **절전 모드**: 삼성 절전 모드에는 "CPU 속도 70 %로 제한"이 들어 있다(One UI 8.5에서는 '표준' 절전에 포함). "적응형 절전"은 폰이 절전을 자동으로 켜고 끈다(삼성 커뮤니티, 조건은 불명확). 비행 중 절전이 켜지면 클럭이 바뀐다 → 적응형 절전·자동 켜짐 끄고, 앱은 `PowerManager.isPowerSaveMode()`와 `ACTION_POWER_SAVE_MODE_CHANGED`를 감시해 켜지면 STM32에 경고.
  - **앱 절전**: "사용하지 않는 앱 절전", "잠자는 앱/깊은 잠", "절전 예외 앱"(dontkillmyapp 정리). 측정 앱은 이미 deviceidle 화이트리스트·대기 버킷 active·백그라운드 허용(PHONE_FC_SETUP)이므로, 남은 것은 **비행 앱 패키지에도 같은 설정**과 "절전 예외 앱"에 추가.
  - adb 키: 삼성 키 이름은 공개 문서가 없다 → [확인 필요]. 확인 방법: 설정 화면에서 하나씩 바꾸며 `adb shell settings list global > a.txt` 전후 비교(읽기 전용). AOSP 키 `low_power_trigger_level`(절전 자동 켜짐 %)도 같은 방법으로 확인.
- **루트**: 아니오. **가능성**: 확인(설정 존재). **효과**: 비행 중 재부팅·클럭 제한 사고 방지(지연 수치와 무관).
- **비용·위험**: 없음.
- **실험**: 설정 앱에서 끄기 전후 `settings list global/secure/system` diff로 키 이름을 찾아 `latency_runs/_original_settings.txt`처럼 원래값 기록.
- **출처**: https://www.samsung.com/au/support/mobile-devices/what-to-do-if-your-samsung-phone-keeps-restarting/ , https://www.samsung.com/uk/support/mobile-devices/how-to-automatically-optimise-your-galaxy-device , https://www.samsung.com/ca/support/mobile-devices/galaxy-phone-power-saving-mode , https://www.androidauthority.com/one-ui-8-5-power-saving-features-how-use-3623304/ , https://r2.community.samsung.com/t5/Galaxy-S/Adaptive-Power-Saving-Mode/m-p/12379655 , https://dontkillmyapp.com/samsung , https://developer.android.com/reference/android/os/PowerManager

### C8. 방해 금지(DND) + 진동·햅틱 끄기
- **고치는 것**: (e). 그리고 IMU 측정 간섭(추정).
- **원리**: 비행기 모드여도 알람·타이머·앱 알림은 울리고 진동할 수 있다. **진동 모터는 폰 IMU(가속도·자이로) 바로 옆의 진동원**이라 비행 중 진동하면 자세 추정에 잡음이 들어간다(추정, 미측정). `NotificationManager.setInterruptionFilter(INTERRUPTION_FILTER_NONE)`(사용자가 "방해 금지 접근" 권한을 한 번 허용), 시스템 햅틱·터치 진동 끄기, 알람 앱 알람 없음 확인.
- **루트**: 아니오. **가능성**: 확인(표준 API). **효과**: 사고 방지.
- **실험**: 측정 중 알람을 일부러 울려 가속도 스펙트럼에 진동 모터 주파수가 보이는지 1회 확인(비용 1 분).
- **출처**: https://developer.android.com/reference/android/app/NotificationManager#setInterruptionFilter(int)

### C9. 포그라운드 서비스 타입은 `connectedDevice` (specialUse 아님)
- **고치는 것**: (e), (d) 일부.
- **근거(확인)**: `connectedDevice`는 `FOREGROUND_SERVICE_CONNECTED_DEVICE` 권한 + "**`UsbManager.requestPermission()` 호출**" 등 중 하나가 전제 조건이다. 폰↔STM32 USB가 정확히 이 경우다. `specialUse`는 전제 조건이 없지만 Play 심사용 설명이 필요하고, 직접 설치 앱에는 장점이 없다. 시간 제한은 `shortService`(약 3 분), `mediaProcessing`(24 시간 중 6 시간)에만 있고 `connectedDevice`에는 문서상 없다.
- **주의**: FGS는 프로세스를 살려 둘 뿐 top-app cpuset을 주지 않는다(1.2) → C2와 함께 쓴다.
- **USB 권한 대화상자**: 앱에 `USB_DEVICE_ATTACHED` 인텐트 필터 + `device_filter`를 두고 사용자가 "기본으로 사용"을 체크하면 다시 꽂을 때 묻지 않는다(공식 USB 호스트 문서, 추정: 재부팅 뒤 유지 여부는 기기마다 다름). 비행 중 케이블이 순간 빠졌다 붙으면 **대화상자가 다시 떠 연결이 안 될 수 있다** → 시험 필요.
- **루트**: 아니오. **가능성**: 확인.
- **실험**: 비행 앱 시제품에서 FGS(connectedDevice) 시작 → STM32 케이블 뽑았다 꽂기 10회, 권한 대화상자 없이 재연결되는지와 재연결 시간 기록.
- **출처**: https://developer.android.com/develop/background-work/services/fgs/service-types , https://developer.android.com/develop/connectivity/usb/host

### C10. 열: 미리 감지해서 STM32에 넘기기
- **고치는 것**: (c).
- **새 내용(확인)**:
  - `getThermalHeadroom(forecastSeconds)`(API 30): **10 초에 한 번보다 자주 부르면 NaN**. 여러 스레드에서 부르지 말 것. 첫 값이 NaN이면 미지원. 예: `getThermalHeadroom(30)` = 0.8이면 30 초 뒤 심한 스로틀(1.0)까지 0.2 남음.
  - `addThermalStatusListener`: 상태(NONE/LIGHT/…)가 바뀔 때 콜백. 일부 기기는 실제와 상관없이 NONE만 돌려준다 → headroom으로 검증하라고 문서가 권함. 검토 기록에서 S24는 SKIN 36.5 °C에서도 Thermal Status 0이었다(`LATENCY_OPTIMIZE_review.md` 3.1) → **상태만 믿으면 안 된다**.
  - `getThermalHeadroomThresholds()`(Android 15): 상태 단계별 headroom 문턱.
  - **`PowerManager.OnThermalHeadroomChangedListener` / `addThermalHeadroomListener`(API 36, Android 16)**: 현재 headroom·예측 headroom·문턱을 콜백으로. 단 "스로틀 이벤트나 문턱 변화 때만 알리고 예측 변화는 알리지 않으므로 `getThermalHeadroom` 폴링을 완전히 대체하지 못한다". 기능 플래그(`allow_thermal_thresholds_callback`)가 걸린 API라 기기에서 켜져 있는지 [확인 필요].
  - `HardwarePropertiesManager.getDeviceTemperatures`(CPU/GPU/배터리/SKIN 온도)는 일반 앱이 못 쓰는 것으로 알려져 있다(시스템 권한 또는 VR 앱) → [확인 필요], 기대하지 않음. 대신 `BatteryManager`의 `EXTRA_TEMPERATURE`(배터리 온도)는 일반 앱이 받는다.
- **운영 제안(추정)**: 앱이 10 s마다 `getThermalHeadroom(0)`과 `(30)`을 읽어 STM32에 보낸다. 예: 예측 headroom ≥ 0.85면 "폰 자세 루프 해제 준비", ≥ 0.95면 STM32가 자세 루프를 넘겨받고 착륙·RTL. 문턱 숫자는 실측으로 정함.
- **물리 대책(추정)**: 스핀 코어(X4) 발열이 가장 크다 → C11. 폰이 STM32에 VBUS를 공급하지 않게(데이터 전용 케이블 — `PHONE_STM32.md` [확인 필요] 항목과 같음) 해서 불필요한 전력 소모를 없앤다. 케이스 없이, 동체 안 공기 흐름에 폰 뒷면을 둔다.
- **루트**: 아니오. **가능성**: headroom 확인(API), S24 실제 값 [확인 필요].
- **실험**: 측정 앱에 headroom(0/30) 10 s 기록 + `addThermalHeadroomListener` 등록 시도(예외·무응답 기록) + 배터리 온도. 30 분 r12 설정(화면 켬, USB 뽑음)으로, `dumpsys thermalservice`의 AP/SKIN 온도와 나란히 비교.
- **출처**: https://developer.android.com/games/optimize/adpf/thermal , https://developer.android.com/reference/android/os/PowerManager.OnThermalHeadroomChangedListener , https://gerrit.omnirom.org/plugins/gitiles/android_frameworks_base/+/2b05463efca39a8355bd9f432c5c86db6464bea4%5E%21 , https://developer.android.com/reference/android/os/HardwarePropertiesManager , https://developer.android.com/reference/android/os/BatteryManager

### C11. CPU를 덜 쓰는 대기 (스핀 대체)
- **고치는 것**: (c). (지연을 지금 수준으로 유지하면서 발열·전력을 줄이는 것이 목표.)
- **이미 아는 것**: AAudio 콜백만(스핀 없음) = p50 1.70 ms(r06), 콜백 + 1.5 ms 스핀 = p50 0.74 / 0.45 ms(r07/r12). 차이는 "2 ms 주기의 표본화 지연"이다.
- **후보 A — FIFO 콜백 안에서 스핀 대신 잠깐 블로킹 대기**: 콜백 안에서 `ALooper_pollOnce(1, …)`(밀리초 단위 시간 제한)로 센서 큐 fd를 기다린다. 콜백 스레드는 SCHED_FIFO라 데이터가 소켓에 들어오면 일반 스레드를 선점하고 바로 깨고, RT 스레드는 timer slack이 0이다(1.1 출처). 남는 것은 깊은 idle에서 깨는 시간(수십 µs, `LATENCY_KNOBS.md` 0장)이다. **예상(추정)**: p50은 스핀보다 수십~수백 µs 나쁘고, 코어 사용률은 크게 준다. 주의: `pollOnce` 시간 제한이 1 ms 단위라 콜백 주기(2 ms)를 넘지 않게 남은 시간을 계산해야 한다. 콜백 안 블로킹은 오디오 지침 위반이지만 무음 스트림이라 xrun만 생긴다(기존 문서의 1.5 ms 스핀과 같은 성격).
- **후보 B — WFE 대기 스핀**: arm64 리눅스는 아키텍처 타이머 "이벤트 스트림"을 약 100 µs 간격으로 켜 둔다(기본 켬, `/proc/cpuinfo`의 `evtstrm`). 스핀 루프에 `__asm__ volatile("wfe")`를 넣으면 코어가 최대 약 100 µs씩 저전력 대기 상태로 쉬었다가 다시 `getEvents`를 확인한다. **예상(추정)**: 지연은 최대 +100 µs, 전력은 바쁜 스핀보다 낮음. 사용자 공간 WFE가 트랩되지 않는지는 기기에서 확인([확인 필요]).
- **후보 C — 스핀 시간을 예측 창으로 줄이기**: 센서는 2.000 ms 간격(실측)이므로, 마지막 도착 시각 + 2 ms − 0.3 ms까지는 B나 A로 쉬고, 그 뒤 0.5 ms만 스핀. `LATENCY_KNOBS.md` 2장 변형과 같은 생각인데, 이번엔 FIFO 콜백 안에서 한다.
- **스핀 코어 선택**: X4(cpu9) 대신 A720/A520에서 스핀하면 같은 루프의 전력이 낮다(추정). 지연이 비슷하면 작은 코어가 발열 면에서 낫다.
- **루트**: 아니오. **가능성**: 추정(측정 필요).
- **실험**: r12 설정을 기준으로 A·B·C 각각 5 분, 화면 켬·무선 끔, 각 회차에서 지연 분위수 + 30 s마다 `dumpsys thermalservice` AP/SKIN + 배터리 전류(`BatteryManager.BATTERY_PROPERTY_CURRENT_NOW`). `adb shell grep -m1 evtstrm /proc/cpuinfo` 먼저.
- **출처**: https://patches.linaro.org/patch/70931/ , https://lkml.iu.edu/hypermail/linux/kernel/1307.3/01032.html , https://lkml.iu.edu/hypermail/linux/kernel/2408.1/05700.html , https://developer.android.com/ndk/reference/group/looper , https://developer.android.com/reference/android/os/BatteryManager

### C12. ADPF 다시 재기 — FPM 끈 조건에서, 스핀까지 "일"로 보고
- **고치는 것**: (b) FPM 대체, (c).
- **원리**: 1.3. FPM 없이 ADPF 세션을 두고, 콜백에서 쓴 전체 시간(스핀 포함)을 `reportActualWorkDuration`으로 보내 목표(예: 1.8 ms)에 가깝게 보이게 한다 → 클럭을 내리지 않게 유도(추정). 반대로 **센서 수신이 아닌 스레드**(로그 기록·텔레메트리 정리)는 별도 세션에 `setPreferPowerEfficiency(true)`를 걸어 "전력 효율 우선 스케줄링" 쪽으로 보낸다(문서: "these threads can be safely scheduled to prefer power efficiency over performance").
- **새로 알게 된 것(확인)**: `APerformanceHint_isFeatureSupported(APERF_HINT_SESSIONS / APERF_HINT_POWER_EFFICIENCY)`로 지원 여부를 바로 확인할 수 있다(최신 NDK). "세션 기능이 꺼져 있으면 세션 생성이 실패하거나, 만들어져도 효과가 거의 없을 수 있다". 지원하지 않는 힌트는 조용히 버려진다.
- **루트**: 아니오. **가능성**: 추정(r05에서 세션 생성은 됐음).
- **실험**: FPM 끔 상태에서 r12 설정 대 r12 + ADPF(스핀 포함 보고) 5 분씩 번갈아, `isFeatureSupported` 결과와 cpu9 `scaling_cur_freq` 기록.
- **출처**: https://developer.android.com/ndk/reference/group/a-performance-hint , https://source.android.com/docs/core/perf/performance-hint-api

### C13. `Process.getExclusiveCores()` 한 줄 확인
- **고치는 것**: (a)의 앱 쪽 선점, (e).
- **상태**: 기존 문서는 [확인 필요]로 남겼고 측정 앱 소스에 호출이 없다(검색 확인). AOSP 문서는 이 기능을 Sustained 모드와 함께 설명하는데 S24는 Sustained 미지원이었다 → 빈 배열일 가능성이 크다(추정).
- **Android 15/16의 새 "isolated cores" API**: 공개 SDK·NDK에서 찾지 못했다(Android 16 신규로 찾은 것은 C14의 CPU headroom뿐). → **불가(미발견)**.
- **실험**: 앱에서 `Process.getExclusiveCores()` 결과를 로그로 남긴다(1 줄).
- **출처**: https://source.android.com/docs/core/power/performance , https://developer.android.com/reference/android/os/Process

### C14. Android 16 `SystemHealthManager.getCpuHeadroom()` — 간섭 감지용
- **고치는 것**: (e) 진단.
- **원리(확인)**: API 36 새 메서드. `CpuHeadroomParams`로 계산 방식(평균/최소), 창 길이, 대상 TID를 주면 CPU 여유를 돌려준다. 최소 호출 간격(`getCpuHeadroomMinIntervalMillis`)이 있다.
- **쓰임(추정)**: 비행 중 다른 프로세스가 CPU를 많이 쓰기 시작하는 순간(업데이트·동기화 등 OS 간섭)을 앱이 감지해 STM32에 경고하는 감시 값. 지연을 줄이지는 않는다.
- **루트**: 아니오. **가능성**: API는 있음, 삼성 구현 여부 [확인 필요].
- **실험**: 측정 앱에서 1 s마다 호출, 실패·NaN 여부와 값 기록.
- **출처**: https://developer.android.com/reference/android/os/CpuHeadroomParams , https://developer.android.com/sdk/api_diff/36/changes/android.os.health.SystemHealthManager , https://android.googlesource.com/platform/frameworks/base/+/android16-qpr1-release/native/android/system_health.cpp

### C15. Game Mode / Game Dashboard / 삼성 GOS · Game Booster
- **새 증거 없음.** 기존 결론(앱이 모드를 강제 못 함, GOS가 오히려 제한할 수 있음, 기대 낮음) 유지. 열 문제(C10)가 심해지면 그때 "게임 카테고리 빌드 A/B"를 한 번만.
- 출처: https://developer.android.com/reference/android/app/GameManager , https://www.androidauthority.com/samsung-gos-throttling-apps-3125885/

### C16. USB 쪽 OS 간섭 (d) — `usb-path.md`와 겹치지 않는 부분만
- USB 읽기·쓰기 스레드도 AAudio 콜백처럼 FIFO가 아니면 선점된다. 루트 없이 USB 입출력을 FIFO 스레드에서 하려면 NDK에서 `UsbDeviceConnection.getFileDescriptor()`의 fd를 libusb `libusb_wrap_sys_device`로 감싸 비동기 전송을 쓰고, 완료 확인을 AAudio 콜백 안에서 비블로킹으로 한다(추정 설계). libusb는 루트 없는 안드로이드에서 이 방식을 공식 안내한다(1.0.24 이상).
- 케이블이 순간 빠지면 권한 대화상자 문제(C9).
- 출처: https://github.com/libusb/libusb/wiki/Android , https://developer.android.com/develop/connectivity/usb/host

### 빼는 것 (루트 필요 또는 불가)
| 항목 | 이유 |
|---|---|
| 센서 데몬의 cgroup·timer slack 바꾸기 | 다른 프로세스 설정 **[루트]** |
| IRQ affinity, uclamp 올리기, PM QoS `/dev/cpu_dma_latency` | **[루트]** (`LATENCY_KNOBS.md` 0장) |
| "isolated cores" 같은 새 전용 코어 API | Android 15/16 공개 API에서 찾지 못함 |
| `HardwarePropertiesManager` 온도 | 일반 앱 사용 불가로 알려짐 [확인 필요] |
| Device Owner로 비행기 모드 켜기 | `setGlobalSetting` 허용 목록에서 확인 못 함(BLUETOOTH_ON·WIFI_ON은 지원 중단 표시). 사용자가 직접 켜거나 C3. 출처: https://android.googlesource.com/platform/frameworks/base/+/656fa7f%5E%21/ |

---

## 3. 권장 실험 순서

| 순서 | 실험 | 시간 | 이유 |
|---|---|---|---|
| 1 | C1 읽기 전용 확인 (`ps -o PCY`, `/proc/<pid>/cgroup`, `uname -r`) | 5 분 | 공짜. 40 ms 원인 후보 확인 |
| 2 | C7·C8 설정 끄기(자동 재시작, 적응형 절전, DND, 진동) + 키 이름 diff 기록 | 15 분 | 사고 예방, 위험 없음 |
| 3 | C13·C14·C10 지원 여부 한 번에 로그(getExclusiveCores, getCpuHeadroom, headroom 리스너, isFeatureSupported, evtstrm) | 측정 앱 수정 1회 | 이후 실험 범위 결정 |
| 4 | C2: 화면 켬·검은 화면 대 화면 끔, r12 설정 5 분씩 번갈아 | 30 분 | 비행 조건에서 지금 수치가 유효한지 |
| 5 | C4: FPM 켜고 USB 뽑은 채 30 분, 클럭·온도·지연 기록. 같은 조건 FPM 끔과 비교 | 1 시간 | FPM이 비행에 필요한지 자체를 판단 |
| 6 | C11 A/B/C + C12 (FPM 끔 조건) | 1~2 시간 | 발열 줄이기 |
| 7 | C3 Shizuku (5에서 FPM이 꼭 필요하다고 나오면) | 30 분 | PC 없이 FPM |
| 8 | C6 Device Owner (전용 폰으로 초기화하기로 결정한 뒤) | 반나절 | 비용 큼 |

---

## 4. 출처 목록
- AOSP task_profiles.json (TimerSlackHigh 40 ms): https://android.googlesource.com/platform/system/core/+/refs/heads/main/libprocessgroup/profiles/task_profiles.json
- RT 스레드 timer slack 0: https://lkml.iu.edu/hypermail/linux/kernel/2408.1/05700.html , https://lkml.rescloud.iu.edu/2408.2/10589.html
- toybox ps(PCY 열): https://landley.net/toybox/help.html#ps
- cpuset 규칙: https://docs.kernel.org/admin-guide/cgroup-v1/cpusets.html
- 성능 힌트(AOSP, affinity 무시 문구): https://source.android.com/docs/core/perf/performance-hint-api
- NDK APerformanceHint: https://developer.android.com/ndk/reference/group/a-performance-hint
- Fixed Performance Mode: https://developer.android.com/games/optimize/adpf/fixed-performance-mode
- Thermal API: https://developer.android.com/games/optimize/adpf/thermal
- 열 headroom 리스너(API 36): https://developer.android.com/reference/android/os/PowerManager.OnThermalHeadroomChangedListener , https://gerrit.omnirom.org/plugins/gitiles/android_frameworks_base/+/2b05463efca39a8355bd9f432c5c86db6464bea4%5E%21
- CPU headroom(API 36): https://developer.android.com/reference/android/os/CpuHeadroomParams , https://developer.android.com/sdk/api_diff/36/changes/android.os.health.SystemHealthManager , https://android.googlesource.com/platform/frameworks/base/+/android16-qpr1-release/native/android/system_health.cpp
- HardwarePropertiesManager: https://developer.android.com/reference/android/os/HardwarePropertiesManager
- BatteryManager: https://developer.android.com/reference/android/os/BatteryManager
- PowerManager: https://developer.android.com/reference/android/os/PowerManager
- Lock Task: https://developer.android.com/work/dpc/dedicated-devices/lock-task-mode
- 시스템 업데이트 정책·동결: https://developer.android.com/work/dpc/system-updates , https://docs.samsungknox.com/admin/knox-manage/configure/profile/manage-profiles/set-system-update-freeze-period
- 키오스크 수신 전화(MDM 포럼): https://www.hexnode.com/forums/topic/android-14-kiosk-mode-incoming-call-ui-not-showing-for-default-phone-app/
- setGlobalSetting 허용 목록 커밋: https://android.googlesource.com/platform/frameworks/base/+/656fa7f%5E%21/
- FGS 타입: https://developer.android.com/develop/background-work/services/fgs/service-types
- USB 호스트: https://developer.android.com/develop/connectivity/usb/host , libusb Android: https://github.com/libusb/libusb/wiki/Android
- Shizuku: https://shizuku.rikka.app/guide/setup/ , https://discuss.grapheneos.org/d/31007-shizuku-and-findmydevice-fmd
- WRITE_SECURE_SETTINGS 부여: https://github.com/tribalfs/GalaxyMaxHzPub/wiki/How-to-grant-WRITE_SECURE_SETTINGS , https://f-droid.org/en/packages/io.github.muntashirakon.setedit
- 삼성 Auto Blocker: https://docs.samsungknox.com/admin/fundamentals/whitepaper/samsung-knox-mobile-security/system-security/samsung-auto-blocker/
- 삼성 자동 재시작: https://www.samsung.com/au/support/mobile-devices/what-to-do-if-your-samsung-phone-keeps-restarting/ , https://www.samsung.com/uk/support/mobile-devices/how-to-automatically-optimise-your-galaxy-device
- 삼성 절전: https://www.samsung.com/ca/support/mobile-devices/galaxy-phone-power-saving-mode , https://www.androidauthority.com/one-ui-8-5-power-saving-features-how-use-3623304/ , https://r2.community.samsung.com/t5/Galaxy-S/Adaptive-Power-Saving-Mode/m-p/12379655
- 삼성 백그라운드 제한 정리: https://dontkillmyapp.com/samsung
- DND: https://developer.android.com/reference/android/app/NotificationManager#setInterruptionFilter(int)
- 어두운 테마 전력: https://developer.android.com/develop/ui/views/theming/darktheme
- ARM 타이머 이벤트 스트림(WFE): https://patches.linaro.org/patch/70931/ , https://lkml.iu.edu/hypermail/linux/kernel/1307.3/01032.html
- ALooper: https://developer.android.com/ndk/reference/group/looper
- 전용 코어: https://source.android.com/docs/core/power/performance , https://developer.android.com/reference/android/os/Process
- DroidDrone(화면 꺼짐 = 페일세이프): https://github.com/IvanSchulz/DroidDrone
- GameManager / GOS: https://developer.android.com/reference/android/app/GameManager , https://www.androidauthority.com/samsung-gos-throttling-apps-3125885/
