# more_rt 조사 결과 독립 검증 (2026-10-14)

- 검증 담당. 조사 파일은 고치지 않았고, 이 파일만 썼다. 폰은 건드리지 않았다(adb 실행 없음).
- 대상: `shell-priv.md`, `sensor-path.md`, `usb-path.md`, `os-interference.md`, `prior-art.md`, `phone-check.md`, `../S24_READONLY_PROBE.md`.
- 방법: 핵심 출처를 직접 열어 문구를 확인했다. AOSP·커널 소스는 원문 파일을 내려받아 grep으로 확인했다. 그다음 기존 측정 기록(`LATENCY_OPTIMIZE.md`, `S24_IMU_MEASURED.md`, `PHONE_FC_SETUP.html`, `latency_runs/`)과 맞지 않는 곳이 있는지 봤다.
- 판정 기준
  - **유지**: 출처가 그 말을 하고, 조건(Android 16 · S24 국내판 · 루트 없음)에서 막는 사실을 찾지 못했다.
  - **약화**: 출처가 일부만 맞거나, 측정 기록과 어긋나거나, 효과가 부풀려졌다.
  - **기각**: 조건에서 안 되거나, 측정 기록과 정면으로 어긋난다.
  - **미확인**: 출처를 열지 못했다.
- 이 문서의 "효과"는 모두 **추정**이다. 6개 조사 문서 어디에도 새 측정은 없다.

---

## 0. 결론 먼저

1. **"찾을 수 있는 건 다 찾았나"에 대한 답은 "아니다"이다.**
   - 웹·소스 조사는 꽤 넓게 했다. 그러나 결정을 바꿀 수 있는 사실은 거의 다 **폰에서 재야 알 수 있다**. 읽기 전용 점검(`S24_READONLY_PROBE.md`)조차 adb `unauthorized`로 돌리지 못했다.
   - 6절에 조사에서 빠진 각도 9개를 적었다. 그중 두 개는 비행 안전과 직결된다.
     - **AAudio 스트림이 끊기면 제어 루프도 같이 멈춘다** (6-1).
     - **40 ms 멈춤은 드물어서 5분 × 3회 실험으로는 판정할 수 없다** (6-3).
2. **가장 확실한 새 사실은 "FPM은 adb 세션에 묶이지 않는다"이다.** AOSP 소스로 직접 확인했다. 다만 다음 두 가지는 확인되지 않았다.
   - 삼성 Power HAL이 FPM을 스스로 풀지 않는지(미확인).
   - "FPM 효과를 한 번도 재지 않았다"는 주장. 이것은 **틀렸다**. 15 s 대조 한 쌍이 이미 있다(1-1).
3. **(a) 40 ms 멈춤의 원인 가설 두 개(timer slack, SAR)는 기존 측정과 어긋나는 점이 있어 약화한다.**
   - r01~r08은 무선을 켠 채 8분을 쟀는데 40 ms가 0건이었다.
   - 15:4x의 FPM 끔 Java 회차에서도 35·44 ms가 나왔다.
4. **(a)·(d)를 함께 푸는 구조적 답은 A1(각속도 루프는 STM32, 각도 루프는 폰)이다.** 새 후보가 아니다. CR-E3 이전의 기존 결론(`LATENCY_OPTIMIZE.md` 4절: "자세 루프는 STM32 유지")과 같다.
   - S1/U1/A2(보드 IMU를 USB로 받기)는 멈춤을 "피할 수도 있는" 실험이다. 피한다는 보장은 없다.
   - 어느 쪽이든 CR-E3를 바꾸는 일이므로 `CHANGE_REQUESTS.md`를 거쳐 사용자가 정해야 한다.

---

## 1. 여러 문서가 공통으로 주장한 것

### 1-1. "FPM은 adb 세션에 묶이지 않는다. USB를 뽑아도 남는다" (shell-priv C1, prior-art 2.1, phone-check 0-1·B1, os-interference C4, usb-path U7)
- **출처 확인(확인)**
  - `PowerManagerShellCommand.java`: `runSetFixedPerformanceModeEnabled()`는 `mService.setPowerModeChecked(MODE_FIXED_PERFORMANCE, …)`를 부를 뿐이다. 실패하면 "Power HAL AIDL is not implemented"를 출력한다. get 명령은 없다. `linkToDeath`나 세션 정리 코드도 없다.
  - `PowerManagerService.java`의 `setPowerModeChecked`(5797행)는 `DEVICE_POWER`를 검사한 뒤 `setPowerModeInternal`(4499행) → `nativeSetPowerMode`로 넘긴다. 프레임워크가 스스로 부르는 `setPowerModeInternal`은 `MODE_DISPLAY_INACTIVE`(3790행)와 `MODE_DEVICE_IDLE`(4137·4154행)뿐이다. FIXED_PERFORMANCE를 저장하거나 되돌리는 코드는 없다.
  - https://github.com/aosp-mirror/platform_frameworks_base/blob/main/services/core/java/com/android/server/power/PowerManagerShellCommand.java
  - https://github.com/aosp-mirror/platform_frameworks_base/blob/main/services/core/java/com/android/server/power/PowerManagerService.java
- **조건**: 프레임워크 쪽은 유지된다고 본다. 남는 위험은 하나다. 화면이 꺼지면 `MODE_DISPLAY_INACTIVE`가 HAL로 간다. 삼성 HAL이 이때 FPM을 풀 수 있는지는 비공개 HAL이라 **미확인**이다.
- **측정과의 모순**
  - shell-priv 0-1은 "FPM 효과 자체를 아직 측정하지 않았다. 끈 대조군이 없다"고 썼다. 이것은 **틀렸다**. `S24_IMU_MEASURED.md` 2차 측정에 15 s 쌍이 있다.
    - NDK + nice −10: 0.47 / 2.03 / 7.5 ms → FPM 켬: 0.39 / 1.43 / 3.9 ms
    - Java 리스너: 0.70 / 2.84 / 35 ms → FPM 켬: 0.92 / 1.93 / 6.6 ms
  - 정확히 말하면 "스핀·AAudio FIFO 조합(r04~r13)에서 FPM 끔 대조가 없다"이다. prior-art 2.1은 이렇게 맞게 썼다.
  - 같은 기록에서 **FPM을 끈 Java 회차에도 35·44 ms가 나왔다.** FPM은 40 ms 멈춤과 관계가 없다(측정).
- **효과 과장 여부**: FPM 공식 문서는 FPM을 "최대 성능이 아니라 더 낮고 지속 가능한 동작점"이라고 쓴다. 출처: https://developer.android.com/games/optimize/adpf/fixed-performance-mode
  - 그래서 FIFO 스레드가 있는 클러스터에서는 FPM이 오히려 클럭을 **낮출** 수도 있다(추정, 6-2와 연결).
- **판정: 유지.** 단 다음 두 가지를 지킨다.
  - "FPM 효과 미측정" 문구는 "스핀 조합에서 미측정"으로 고친다.
  - 1순위 실험(FPM 끔·켬 비교, 켠 뒤 USB를 뽑고 측정)에는 반드시 **화면 끔 회차**를 넣는다.

### 1-2. STM32 IMU를 USB로 받아 폰 센서 경로를 우회 (sensor-path S1, usb-path U1, prior-art 2.7, phone-check A2)
- **출처 확인**
  - libusb Android README: `LIBUSB_OPTION_NO_DEVICE_DISCOVERY`와 `libusb_wrap_sys_device(…, getFileDescriptor())` 예시가 있다(확인). "앞으로 보장 없음" 경고는 Java 권한 방식에 붙어 있다. https://android.googlesource.com/platform/external/libusb/+/refs/heads/android14-release/android/README
  - S24 커널 미러(Linux 6.1.93)의 `usb/core/hcd.c` 1763~1778행: 등시성·인터럽트 끝점은 `high_prio_bh` → `tasklet_hi_schedule`, bulk는 `low_prio_bh` → `tasklet_schedule`다(확인). `xhci.c`에 `HCD_BH`가 있다(확인). https://github.com/AhmetTheDev0725/android_kernel_samsung_s5e9945
  - Matek H743 hwdef: `PA11 OTG_FS_DM OTG1`, `PA12 OTG_FS_DP OTG1`이다. Full-Speed만 된다(확인). https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_HAL_ChibiOS/hwdef/MatekH743/hwdef.dat
  - Teensy 170~300 µs: 호스트가 **Android 폰**이고 `bulkTransfer`를 썼다(확인). 다만 "한가한 버스" 조건의 최소값이고, 평균과 최대는 없다. https://forum.pjrc.com/threads/low-usb-connection-latency-on-teensy-3-5.46702/
- **조건**: 루트는 필요 없다. 공식 USB host API를 쓴다.
- **약점**
  1. **우회한다는 근거가 없다.** USB 경로도 같은 CPU의 softirq·IRQ를 지난다. 원인이 H1(CPU·softirq)이면 같이 멈춘다. 문서들도 이것을 인정한다.
  2. **루프 구조가 나빠진다.** IMU(보드) → USB → 폰 계산 → USB → 모터(보드)가 되어 USB 왕복이 안쪽 루프 지연에 통째로 들어간다. A1은 같은 보드 IMU로 각속도 루프를 보드 안에서 닫는다. 그래서 A1이 지연(d)과 단일 실패점 양쪽에서 낫다(추정).
  3. sensor-path는 "CR-E3와 충돌하지 않는다"고 썼다. 하지만 자세 추정 센서의 출처를 바꾸는 설계 변경이다. prior-art·phone-check처럼 **사용자 결정 사항**으로 다뤄야 한다(CLAUDE.md 3절).
  4. interrupt 끝점과 bulk 중 무엇이 나은지는 아직 모른다. softirq 순서(HI 0번 대 TASKLET 6번)의 차이는 비행기 모드에서 작을 것이라고 문서 스스로 썼다. 반면 bulk는 한가할 때 한 프레임 안에서 여러 번 폴링된다는 실측 근거가 있다(Teensy). 둘 다 재 봐야 한다.
- **판정: 유지(진단 실험으로서).** 그 실험 하나로 H1인지 H2~H4인지를 가를 수 있어 값어치가 크다. 다만 "(a)를 푸는 방법"으로 내세운 부분은 **약화**한다. 해결책으로는 A1이 먼저다.

### 1-3. Shizuku를 PC(USB)로 시작한 뒤 USB를 뽑고 계속 쓰기 (shell-priv C2·C4, prior-art 2.2, phone-check B2, os-interference C3)
- **출처 확인**
  - Shell 매니페스트에 `DEVICE_POWER`, `WRITE_SECURE_SETTINGS`, `FORCE_STOP_PACKAGES`, `SUSPEND_APPS`, `MANAGE_DEVICE_POLICY_APP_EXEMPTIONS`가 모두 있다(확인). https://github.com/aosp-mirror/platform_frameworks_base/blob/main/packages/Shell/AndroidManifest.xml
  - 코어 매니페스트에서 `DEVICE_POWER`는 `signature|role`이라 `pm grant`로 줄 수 없다(확인). https://github.com/aosp-mirror/platform_frameworks_base/blob/main/core/res/AndroidManifest.xml
  - #225: S22 Ultra(Snapdragon) 사용자가 "컴퓨터로 시작하면 연결을 끊어도 계속 돈다"고 했다. 무선 디버깅으로 시작한 경우는 Wi-Fi를 벗어나면 멈췄다(Pixel 6a도 같은 보고). 관리자는 "제조사 제한이라 우회 불가"라고 답했다(확인). https://github.com/RikkaApps/Shizuku/discussions/225
  - #311: 관리자 말이다. "adb over network를 켜고 끄면 adbd가 재시작되고, adb로 띄운 프로세스가 모두 죽는다"(확인). https://github.com/RikkaApps/Shizuku/issues/311
  - #864: S21, One UI 6.1이다. `adb tcpip 5555` 뒤에는 "네트워크나 Wi-Fi가 없어도 된다"고 했다(확인). https://github.com/RikkaApps/Shizuku/issues/864
  - v13.6.0 "Support Android16 QPR1"(확인). https://github.com/RikkaApps/Shizuku/releases
  - 공식 안내: 재부팅마다 다시 시작해야 하고, USB 디버깅과 개발자 옵션을 끄지 말라고 한다. 삼성 관련 특이 사항은 없다(확인). https://shizuku.rikka.app/guide/setup/
- **조건**
  - 근거는 다른 기종(S22U, S21)과 One UI 6.x의 사용자 보고 1건씩뿐이다.
  - **아무도 확인하지 않은 상황이 있다.** USB 역할이 PC 장치에서 OTG 호스트(STM32)로 바뀔 때 adbd가 재시작되는지다. 재시작되면 서버가 죽는다(#311 논리).
  - 이 점이 C4(tcpip 루프백)의 전제와도 겹친다. 재시작되면 tcpip 모드도 풀릴 수 있다(추정).
- **판정: 유지.** 다만 비행 필수 기능을 여기에 기대지 않는다는 shell-priv의 단서가 꼭 붙어야 한다. 첫 실험은 "PC로 시작 → 뽑기 → STM32(OTG) 꽂기 → 비행기 모드 → 30분 생존"이다(shell-priv C2 실험 그대로).
- 무선 디버깅으로 시작한 Shizuku(shell-priv C3)는 비행기 모드에서 **기각**한다(#225).

### 1-4. Device Owner: 업데이트 동결·앱 정지·Lock Task (shell-priv C6, os-interference C6, prior-art 2.9, phone-check E1)
- **출처 확인**
  - 공식 문서(확인): 동결은 최대 90일이고, 동결이 끝난 뒤 60일 간격을 둬야 한다. Device Owner만 설정할 수 있다(Android 9+). Play 시스템 업데이트는 내려받기만 하고 다음 재부팅 때 설치된다. 보안 업데이트 예외는 **연기 정책에만** 언급돼 있고, 동결 기간에 대해서는 문서가 말하지 않는다. https://developer.android.com/work/dpc/system-updates
  - `setGlobalSetting` 허용 목록(`ADB_ENABLED`, `USB_MASS_STORAGE_ENABLED`, `STAY_ON_WHILE_PLUGGED_IN`, `WIFI_DEVICE_OWNER_CONFIGS_LOCKDOWN`)을 DevicePolicyManager.java 13310~13317행에서 확인했다. 비행기 모드는 목록에 없다.
- **판정: 유지.** 효과는 사고 방지뿐이고 지연과는 관계없다. 초기화가 필요하므로 사용자 결정이다. prior-art는 "삼성은 보안 업데이트를 예외로 둘 수 있다"고 썼다. 문서상 이것은 동결이 아니라 연기 정책에 대한 말이라 **약간 약화**한다.

---

## 2. 문서별 후보 판정

### 2-1. shell-priv.md
| 후보 | 판정 | 이유 |
|---|---|---|
| C1 PC로 FPM 켜고 뽑기 | **유지** | 1-1. "FPM 효과 미측정"은 틀린 문구다(15 s 쌍 있음). |
| C2 Shizuku(USB 시작) | **유지** | 1-3. OTG 전환 때 adbd가 재시작되는지는 미확인. |
| C3 무선 디버깅 Shizuku | **기각**(비행 중) | #225 보고와 관리자 답변. 지상 복구용으로만 쓴다. |
| C4 adb tcpip 루프백 | **유지(약간 약화)** | #864(S21·One UI 6.1)로 확인했다. One UI 8에서는 미확인. #311에 따르면 tcpip 전환이 adbd를 재시작하므로 순서 주의가 맞다. 포트 5555는 RSA 인증이 있지만, 지상에서 Wi-Fi를 켜면 노출된다. |
| C5 `pm grant` 개발 권한 | **유지** | 보호 수준을 확인했다. `WRITE_SECURE_SETTINGS` = `…|development|…`, `READ_LOGS`·`DUMP` = `signature|privileged|development`, `FORCE_STOP_PACKAGES` = `signature|privileged`(grant 불가). LogcatManagerService의 `STATUS_EXPIRATION_TIMEOUT_MILLIS = 60 * 1000`도 확인했다. |
| C6 Device Owner | **유지** | 1-4 |
| C7 Knox SDK | **유지(=안 함)** | KBA-1227(2025-03-27 갱신): 라이선스 키 페이지는 "승인된 기업 고객"만 쓸 수 있고, 나머지는 사업 용도를 적은 티켓을 내야 한다(확인). https://docs.samsungknox.com/dev/knox-sdk/kbas/kba-1227-license-keys-page-unavailable-from-the-knox-developer-portal |
| C8 Thermal Guardian | **약화** | "최대 2도 올림"은 확인했다. 그러나 출처 기사는 원래 2021-02 글이다(2024-11 갱신). One UI 8 국내판에서 받을 수 있는지와 동작하는지는 미확인이다. 우리 부하(코어 1개 스핀)에서 효과가 있을지도 알 수 없다. https://www.sammobile.com/news/new-galaxy-labs-update-lets-you-tweak-phone-cpu-cooling/ |
| C9 Game Booster 우선 모드 | **약화** | GOS가 성능을 제한할 위험(2022)을 문서 스스로 썼다. DND(phone-check E3, 표준 API)로 같은 목적을 이룰 수 있어 쓸 이유가 적다. 출처는 열지 않음(미확인). |
| C10 Doze 강제 | **약화** | 화면을 켠 상태에서 force-idle이 유지되는지 미확인이다. 비행기 모드에서는 네트워크 제한의 이득이 이미 없다. (a)와의 관계는 근거가 없다. |
| C11 USB 뽑고 Perfetto·logcat | **유지, 단 Shizuku 의존은 약화** | prior-art 2.8에서 찾은 "시스템 추적" 앱이 PC와 Shizuku 없이도 Perfetto 추적을 기록한다(Android 10+, 빠른 설정 타일, 확인). https://developer.android.com/studio/profile/systrace/on-device · 다만 이 앱에서 irq/softirq 범주를 고를 수 있는지는 미확인이다. 맞춤 설정이 필요하면 Shizuku가 필요하다. |
| C12 OTA 앱 끄기 | **약화** | 출처가 구형 기기·A32 사용자 보고 둘뿐이다(열지 않음, 미확인). DO 동결(C6)과 겹친다. 21개 목록 밖이라 사용자 승인이 필요하다. |
| thermalservice override 금지 | **유지** | 논리가 맞다. 출처는 열지 않았다. |
| "shell로는 IRQ·cpuset·cpufreq를 못 바꾼다" | **유지(추정)** | 기존 `LATENCY_KNOBS.md` 0장과 같다. |

### 2-2. sensor-path.md
| 후보 | 판정 | 이유 |
|---|---|---|
| 경로 구조(threaded IRQ FIFO 50, IIO, wakelock 300 ms) | **유지** | 미러에서 확인했다. `chub.c` 235행 `devm_request_threaded_irq(…irq_mailbox, NULL, contexthub_irq_handler…)`, `manage.c` 1306행 `sched_set_fifo(current)`, `shub_iio.c` 310행 `shub_wake_lock_timeout(300)`, Makefile 6.1.93. 미러가 사용자 폰의 커널 빌드와 같다는 보장은 없다는 단서도 맞다. |
| "AP 커널에 40 ms 상수가 없다" | **유지(범위 한정)** | 데이터 경로에 시간 제한 대기가 없다는 해석은 소스 범위 안에서 타당하다. 다만 "없음을 확인"한 것은 이 두 드라이버 디렉터리뿐이다. 벤더 모듈(out-of-tree), HAL, 펌웨어는 볼 수 없다. |
| SAR_BACKOFF_MOTION 근거 | **사실은 유지, 가설은 약화** | `shub_sensor_type.h` 74행 `SENSOR_TYPE_SAR_BACKOFF_MOTION = 54`(확인). 그러나 r01~r08(무선 켬, 8분)에서 40 ms가 0건이었다. "무선 켬 → SAR 센서 활성 → 멈춤"이라면 처음부터 나왔어야 한다. 무선을 다시 켠 뒤에만 났다는 기록과 맞추려면 추가 가정이 필요하다. |
| H1~H4 표, "크기가 일정하니 H2·H3 쪽" | **유지(추정)** | 추론은 타당하다. 덧붙일 점: 감시 스레드가 cpu8(큰 코어)에만 있었으므로, 작은 코어에서 H1이 일어났다면 감시 스레드가 보지 못했다. S2 제안이 이 점을 메운다. |
| S1 | **유지(진단)** / 해결책으로는 약화 | 1-2 |
| S1 주의 1(ksoftirqd 굶김) | **유지** | `softirq.c`의 `MAX_SOFTIRQ_TIME`·`RESTART` 주석을 확인했다. LKML 링크는 열지 않았다. |
| S1 주의 2(RT 스로틀 0.95 s) | **유지** | 커널 문서의 기본값(1 s 중 0.95 s)을 확인했다. https://docs.kernel.org/scheduler/sched-rt-group.html · 지금 듀티 75 %라 문제없다는 계산도 맞다. |
| S2 `/proc/interrupts` | **유지** | 읽기 전용이고 비용이 0이다. user 빌드 shell의 읽기 권한은 미확인이다(probe 07에 이미 들어 있다). |
| S3 Perfetto irq | **유지** | SELinux 커밋 미러는 열지 않았다(미확인). 판정표는 타당하다. |
| S4 다른 클라이언트 끄기 | **유지** | 설정만 바꾸므로 비용이 낮다. arXiv 2110.06363은 열지 않았다(미확인). |
| S5 센서 종류 A/B | **유지(하위)** | 효과가 낮을 것이라는 문서 판단에 동의한다. |
| S6 flush 반복 | **약화** | 허브 부하를 늘릴 위험을 문서 스스로 썼다. |
| 동적 센서·HID 조이스틱·USB 오디오 제외 | **유지** | 동적 센서는 HAL 설정이 필요하므로 제조사 몫이라는 판단이 타당하다. |

### 2-3. usb-path.md
| 후보 | 판정 | 이유 |
|---|---|---|
| 0절 사실표 | **유지** | Matek hwdef FS(확인), Teensy Android RTT(확인, 최소값만), 권한은 "until the device is disconnected"(확인). |
| PX4 변환기 RTT 20 ms → "UART+FTDI 1순위는 불리" | **근거 약화, 결론 유지** | 같은 글에서 다른 사용자(Kyuhyong)는 변환기 없이 TELEM UART에 직결했는데도 RTT가 11~16 ms였다(확인). 20 ms는 DDS 쪽 지연이 섞인 값이라 변환기 탓으로만 볼 수 없다. https://discuss.px4.io/t/uxrce-dds-client-filled-up-to-93-1/35177 · FTDI 16 ms 문서는 403으로 열지 못했다(미확인, 널리 알려진 값). "보드 USB 직결 기본"은 이미 `PHONE_STM32.md` 93행에 **기본**으로 적혀 있다. 고칠 곳은 `MCU_STM32.md` 20·97행의 낡은 문구뿐이다. |
| Matek H743-WING V3 단종 | **유지(한 판매처 근거)** | flyingtech에 "Discontinued (2026) – limited stock remaining"이 있다(확인). 근거가 판매처 한 곳뿐이다. `DECISIONS.md` 2026-10-11 줄의 보드 권장을 다시 볼 근거는 된다. |
| U1 | 1-2 | |
| U2 FIFO 루프 안 libusb 비차단 | **유지(추정)** | API는 확인했다. 효과 크기는 근거가 없다. |
| U3 패킷 규칙(≤63 B, ZLP) | **유지** | 비용 0. |
| U4 인터럽트 끝점 | **유지** | 1-2 약점 4. |
| U5 HS | **유지(제외)** | |
| U6 LPM 끄기 + fd 열어 두기 | **유지** | 커널 커밋은 열지 않았다(미확인). 장치 쪽 LPM 끄기는 비용 0. |
| U7 adb 설정 유지 확인 | **유지** | 1-1·1-3과 같은 실험. |
| U8 VBUS | **유지** | `PHONE_STM32.md` 84행 [확인 필요]와 같다. |
| U9 재연결 권한 | **유지, 위험은 오히려 과소평가** | 공식 문서에는 "기본으로 사용"에 대한 언급이 **없다**(확인). 그 부분은 추정이다. 덧붙일 점: 화면이 꺼져 있거나 잠겨 있으면 대화상자를 누를 수 없다. Android 16 Advanced Protection의 USB 보호가 켜져 있으면 잠금 중 새 USB 연결이 막힌다(보도). 이 설정이 꺼져 있는지 확인해야 한다. https://www.androidauthority.com/android-16-usb-data-advanced-protection-3548018 |
| U10~U13 | **유지** | 판단이 타당하다. 출처는 열지 않았다. |

### 2-4. os-interference.md
| 후보 | 판정 | 이유 |
|---|---|---|
| C1 timer slack 40 ms 가설 | **약화** | 출처를 확인했다. `task_profiles.json`의 `TimerSlackHigh` = 40000000 ns는 `SCHED_SP_BACKGROUND`, `CPUSET_SP_BACKGROUND`, `Dex2OatBootComplete`에만 들어 있다. LKML(2024-08)은 RT 스레드에 slack을 적용하지 않는다고 확인한다(안정판 반영 여부는 그 글에 없음). **그러나 측정과 어긋난다.** 센서 HAL·데몬 같은 네이티브 프로세스는 ActivityManager가 배경 그룹으로 옮기지 않는다. 만약 배경 그룹에 있다면 시간 제한 대기마다 늘 늘어나 멈춤이 계속 생겨야 한다. 실제로는 몇 분에 한 번이고, r01~r08 8분 동안은 0건이었다. 확인 비용이 0이니 확인은 하되 기대는 낮춘다. https://android.googlesource.com/platform/system/core/+/refs/heads/main/libprocessgroup/profiles/task_profiles.json , https://lkml.iu.edu/hypermail/linux/kernel/2408.1/05700.html |
| C2 화면 켬 + 검은 화면 | **유지(중요)** | 성능 힌트 문서 "devices often ignore an app's processor affinity"(확인). DroidDrone: "foreground가 아니거나 화면이 꺼지면 failsafe"(확인, 다만 이것은 지상 제어 앱 이야기다). 측정이 모두 화면 켬이었다는 지적은 기록과 맞다. https://source.android.com/docs/core/perf/performance-hint-api , https://github.com/IvanSchulz/DroidDrone |
| C3/C4 | 1-1, 1-3 | |
| C5 | 2-1 C5 | |
| C6 | 1-4 | Lock Task 세부는 열지 않았다. |
| C7 자동 재시작 | **유지** | 삼성 공식 조건(화면 꺼짐, 사용 중 아님, 배터리 30 % 이상, SIM 잠금 꺼짐)을 확인했다. https://www.samsung.com/au/support/mobile-devices/what-to-do-if-your-samsung-phone-keeps-restarting/ |
| C8 DND·진동 | **유지** | 표준 API. 진동이 IMU 잡음을 넣는다는 것은 추정이다. |
| C9 FGS connectedDevice | **유지(미확인)** | 출처는 열지 않았다. 권한 대화상자 문제는 U9와 같다. |
| C10 열 headroom 리스너 | **유지** | API 36, 플래그 `android.os.allow_thermal_thresholds_callback`, "getThermalHeadroom 폴링을 대체하지 못함"(검색 결과의 공식 레퍼런스 요약과 AOSP 커밋). 기기에서 플래그가 켜져 있는지는 미확인. https://developer.android.com/reference/android/os/PowerManager.OnThermalHeadroomChangedListener |
| C11 WFE·pollOnce | **유지(추정), 효과는 약화** | S24 커널 미러에서 `ARCH_TIMER_EVT_STREAM_PERIOD_US 100`과 `INIT_SCTLR_EL1_MMU_ON`의 `SCTLR_EL1_nTWE`를 확인했다. 즉 EL1은 사용자 WFE를 트랩하지 않는다. **두 가지 이유로 전력 이득이 기대보다 작을 수 있다(추정).** ① 삼성 하이퍼바이저(EL2)가 WFE를 트랩하는지는 미확인이다. ② 스레드는 계속 "실행 중"으로 집계된다. 게다가 FIFO 스레드는 기본 uclamp 때문에 클럭이 최대로 올라간다(6-2). 그래서 클럭은 그대로이고 클럭 게이팅 이득만 남는다. |
| C12 FPM 끔 + ADPF 재측정 | **유지** | r05가 FPM 켬 상태였다는 지적이 기록과 맞다. |
| C13 getExclusiveCores, C14 getCpuHeadroom | **유지** | 한 줄 확인. 출처는 열지 않았다. |
| C15 Game Mode | **유지(기대 낮음)** | |

### 2-5. prior-art.md
| 후보 | 판정 | 이유 |
|---|---|---|
| 1 FPM 끔/켬 + 뽑기 | **유지** | 1-1. FPM 효과 기록(15 s ALooper)을 정확히 인용했다. |
| 2 Shizuku | **유지** | 1-3 |
| 3 Galaxy Performance SDK | **약화(시도 비용은 낮음)** | CustomParams에 `TYPE_CPU_AWAKE` "Keep the CPU awake (disable the C-state.)"가 있다(확인). 그러나 SDK는 1.0.0, 2020-05-15판 그대로다. 지원 여부는 "Android 10+ 대부분의 갤럭시"라고만 돼 있다. FAQ는 미지원 기기에서 **조용히 아무 효과가 없다**고 한다(검색 요약). 반환값만으로는 동작을 판정할 수 없으니 클럭이나 지연으로 확인해야 한다. 같은 GOS 계열 도구(Perf Z)가 S24 One UI 7에서 사라졌다는 사용자 보고가 있다. 관련은 간접적이다. https://developer.samsung.com/galaxy-performance/overview.html , https://developer.samsung.com/galaxy-performance/api-reference/com/samsung/sdk/sperf/CustomParams.html , https://eu.community.samsung.com/t5/mobile-apps-services/perf-z-is-gone-after-one-ui-7-on-s24u/td-p/12234384 |
| 4 VDIS DirectChannel 동시 수신 | **유지** | 지원 사실은 우리 측정(`S24_IMU_MEASURED.md` 38행)과 맞다. 단서: VDIS도 허브나 HAL 안에서 만든 값이면 같이 멈추는 것이 당연하다. 그러면 "SensorService가 원인이 아니다"까지만 알 수 있다. 예비 자이로(125 Hz)로 쓰는 것은 효과가 제한적이다. |
| 5 타임스탬프 자체 지연 | **유지(중요)** | arXiv 1611.08520 HTML 본문을 확인했다. S7에서 센서 타임스탬프가 MPU-6050 기준보다 평균 5.8 ms 늦었고, 콜백은 그 뒤 평균 6.4 ms, 합계 12.2 ms(SD 4.1)였다. 기준 센서 자체의 필터 지연도 섞여 있고 기종도 S7이다. 그러니 S24 값으로 옮기면 안 된다. 하지만 "p50 0.45 ms는 움직임 → 앱 지연이 아니다"는 맞는 지적이다. https://arxiv.org/html/1611.08520 |
| 6 지연 지평선·외삽 | **유지(알고리즘)** | PX4 EKF2 문서는 열지 않았다. 42 ms 동안 모델로 외삽하는 것은 각속도 루프에서는 위험하다(추정). A1과 같이 써야 맞다. |
| 7 STM32 IMU 우회 | 1-2 | CR-E3 변경이라는 단서를 맞게 달았다. |
| 8 Previous Registrations + 시스템 추적 앱 | **유지** | 시스템 추적 앱을 확인했다(2-1 C11). "40 ms가 무선을 다시 켠 뒤에만 났다"는 기록과 맞는다. 다만 `S24_IMU_MEASURED.md` 15:4x 회차(토글 전)에도 35·44 ms가 있었다. "토글 뒤에만"이라는 전제는 **약화**한다. |
| 9 업데이트 동결 등 | **유지** | 1-4 |
| 10 AOA + STM32가 adb | **기각(지금은)** | Tab5-ADB 출처는 403으로 열지 못했다(미확인). STM32에 USB 호스트, AOA, ADB RSA를 모두 구현해야 한다. 폰을 충전하므로 열(c)도 나빠진다. 문서 스스로도 보류했다. |
| 1절 사례(Bremen, Univalle, arXiv 2501.10752) | **미확인** | 이번에 열지 않았다. 결정에 쓰이는 수치가 아니다. |

### 2-6. phone-check.md · S24_READONLY_PROBE.md
| 후보 | 판정 | 이유 |
|---|---|---|
| 0-1 | 1-1 | |
| 0-2 화면 끔 vs cpuset | **유지** | 2-4 C2 |
| A1 각속도 루프는 STM32 | **유지(최우선 구조안)** | 기존 결론(`LATENCY_OPTIMIZE.md` 4절)과 `DECISIONS.md` 2026-10-11 줄과 같은 구조다. CR-E3를 일부 되돌리므로 사용자 결정이 필요하다. 9 kg 기체에서 견딜 만하다는 것은 추정이다. SITL로 확인해야 한다. |
| A2 | 1-2 | |
| A3 SAR 그립 센서 | **약화** | 근거가 특허뿐이다. r01~r08과 어긋난다(2-2 SAR 줄). |
| A4 logcat 대조 | **유지** | 비용이 0이다. |
| B1~B3 | 1-1, 1-3, 2-1 C5 | |
| C1 WFE, C2 A720 스핀, C3 충전 없이 측정 | **유지** | C1은 2-4 C11과 같은 단서. C3(지금까지 측정은 모두 충전 중)은 기록 §5 "USB는 뽑지 못했다"와 맞다. |
| D1 | 1-2, 2-3 | |
| E1~E3 | **유지** | |
| X1·X2 | **유지(불가)** | |
| 읽기 전용 점검 문서 | **유지** | 미실행 사유와 상태를 정직하게 적었다. 다만 스크립트가 세션 scratchpad(임시 폴더)에만 있어 세션이 끝나면 사라질 수 있다. 저장소 안으로 옮겨야 한다(작성 담당 몫). |

---

## 3. 기존 측정과 어긋나는 주장 (모아 보기)
1. shell-priv 0-1 "FPM 효과 미측정, 끈 대조군 없음": 15 s 쌍이 있다(`S24_IMU_MEASURED.md`). → "스핀·AAudio 조합에서는 미측정"으로 고친다.
2. "40 ms는 무선을 켜면 생긴다"를 전제로 한 가설들(A3, SAR, Previous Registrations 일부, timer slack): r01~r08(무선 켬, 8분 0건)과 어긋난다. 반대로 "토글 뒤에만"이라는 전제는 15:4x 회차(Java 35·44 ms, NDK 120 s 44.1 ms)와 어긋난다. 지금까지 기록으로 말할 수 있는 것은 하나뿐이다. **"멈춤은 시간대에 따라 몰려 나오고, 원인 변수는 아직 하나도 확정되지 않았다."**
3. sensor-path "S1은 CR-E3와 충돌하지 않는다": 센서 출처를 바꾸는 설계 변경이다. 사용자가 정해야 한다.

---

## 4. 효과가 부풀려진 곳
- shell-priv C4("C2 신뢰성 올림"): 근거가 One UI 6.1 사용자 보고 1건이다. OTG 전환 때 무슨 일이 생기는지 모른다.
- usb-path U1 "(a)를 피할 수 있는 유일한 비루트 길": A1도 비루트이고 더 직접적이다. "유일"은 지나치다.
- os-interference C2 "효과 크기 작음(추정)", C11 "전력 크게 줆": 둘 다 측정이 없다. C11은 6-2 때문에 이득이 작을 수 있다.
- prior-art 3(SPerf) "FPM을 대신하고 비행 중 앱 혼자 켤 수 있다": 미지원 기기에서 조용히 무효이고, 2020년 이후 갱신이 없다.

---

## 5. 루트·부트로더 해제가 필요한 것 (표시 확인)
- 각 문서가 [루트]로 표시한 것(IRQ affinity, uclamp 올리기, `/dev/cpu_dma_latency`, 다른 프로세스의 cgroup·slack, `autosuspend_delay_ms`, xHCI IMOD, CHRE 나노앱 서명)은 모두 맞게 분류됐다.
- 루트가 필요한데 표시가 빠진 후보는 찾지 못했다.
- 덧붙일 것: 자기 스레드의 uclamp를 **내리는 것**도 비특권 프로세스에서는 막힐 가능성이 크다(추정, 6-2). 그래서 루트 없이 할 수 있는 대책은 "작은 코어로 옮기기"뿐이다.

---

## 6. 빠진 것 (조사 6건이 다루지 않은 각도)

1. **AAudio 스트림이 끊기면 자세 루프가 멈춘다 (e, 안전).**
   - 제어 루프가 AAudio EXCLUSIVE 콜백 안에 있다.
   - 공식 문서: 스트림은 "언제든" 끊길 수 있다. 예를 들어 오디오 장치가 빠지거나, 주 오디오 장치가 바뀌거나, 내부 오류가 날 때다. EXCLUSIVE는 "더 끊기기 쉽다". 끊기면 data callback은 아무 신호 없이 멈추고 error callback으로만 알 수 있다. 다시 열면 burst 크기가 달라질 수 있다. https://developer.android.com/ndk/guides/audio/aaudio/aaudio
   - 필요한 것(추정): 감시 스레드가 콜백 정지를 감지하면 일반 스레드 스핀 루프로 즉시 넘긴다. 다른 스레드에서 다시 열고 burst를 다시 확인한다. STM32 감시견 문턱도 이 전환 시간을 고려해 정한다.
   - 실험: 루프가 도는 중에 STM32(USB OTG)를 꽂고 뽑기, 알람 울리기, 다른 앱에서 소리 재생을 각 10회 한다. 콜백 공백 시간을 기록한다.
2. **FIFO 스레드는 기본적으로 클럭을 최대로 끌어올린다 (c, FPM 해석).**
   - 커널 문서: 기본값은 모든 RT 태스크의 uclamp.min을 1024로 둔다. 그래서 RT 태스크는 "최고 주파수"로 돈다. 내리는 손잡이는 `sched_util_clamp_min_rt_default`다. https://docs.kernel.org/admin-guide/sysctl/kernel.html
   - S24가 이 값을 바꿨는지는 미확인이다. 바꾸지 않았다면 다음과 같다(추정).
     - cpu9(X4) FIFO 스핀은 FPM과 상관없이 X4를 최대 클럭으로 둔다. 발열의 주원인이다.
     - FPM은 오히려 이 클럭을 "지속 가능한 동작점"으로 낮출 수도 있다.
     - WFE로 바꿔도 클럭은 그대로다.
   - 확인: `cat /proc/sys/kernel/sched_util_clamp_min_rt_default`(읽기 전용)를 probe 스크립트에 넣는다. 스핀 회차 중 cpu9 `scaling_cur_freq`도 기록한다.
3. **실험 크기가 모자란다 (a 판정).**
   - 40 ms 멈춤은 몇 분에 한 번꼴이고, 시간대에 몰린다(3절 2).
   - 문서들이 제안한 "5분 × 3쌍"에서 0건이 나와도 효과를 주장할 수 없다. r01~r08이 8분 동안 0건이었던 것과 같다.
   - 조건마다 누적 30~60분 이상을 잰다. 조건 순서는 블록이 아니라 ABAB로 번갈아 둔다. 결과는 "시간당 건수 + 신뢰구간"으로 적는다. 프로젝트 규칙의 "측정 안 된 효과는 추정"을 지키는 최소 조건이다.
4. **조건 변수가 섞여 있다.** 지금까지의 측정은 충전 중, USB 장치 모드, 화면 켬, FPM 켬이 늘 같이 붙어 있었다. 비행 조건은 충전 없음, OTG 호스트, (화면 끔?), (FPM?)이다. 후보들이 각자 하나씩 바꾸자고 하지만, 최종 확인은 **비행 조건 그대로 30분 이상** 한 번이 필요하다(usb-path 3절이 가장 가깝다).
5. **Android 16 Advanced Protection과 삼성 Auto Blocker의 USB 차단.** 잠금 상태에서 새 USB 연결이 막힐 수 있다(2-3 U9). Auto Blocker는 shell-priv C4가 언급만 했다. 둘 다 꺼져 있는지 비행 전 점검 목록에 넣는다.
6. **STM32 감시견 문턱과 42 ms.**
   - 측정상 42 ms 멈춤은 다시 올 수 있다. 감시견을 42 ms보다 짧게 잡으면 정상 비행 중에도 실패 대응이 잦게 걸린다.
   - 길게 잡으면 진짜 고장일 때 늦게 반응한다.
   - A1 구조라면 이 문제가 "바깥 루프 지연"으로 줄어든다. 이 절충을 SITL 항목에 명시해야 한다.
7. **폰 IMU 필터 지연의 크기.** prior-art 2.5가 문제를 짚었지만 S24 값은 없다. LSM6DSV의 ODR·LPF 설정은 삼성이 정한다. 보드가 오기 전에도 폰 하나로 거칠게 잴 수 있는 길이 있다. 폰을 떨어뜨리거나 두드리면서 마이크로 충격음과 가속도를 동시에 받아 시간차를 보는 것이다. 다만 마이크 경로에도 지연이 있어 정밀하지 않다(추정).
8. **보드 재선정과 USB.** Matek V3 단종(2-3)이 맞다면 대체 보드의 USB(FS)·IMU·커넥터(U10)를 같이 봐야 한다. 이것은 `MCU_STM32.md`(TBS Lucid 1순위)와 `PHONE_STM32.md`·`DECISIONS.md`(Matek 권장)가 서로 다른 문제와도 겹친다.
9. **읽기 전용 점검이 0건이다.** 위의 판정 상당수(`/proc/interrupts` 읽기, evtstrm, cpuset, 센서 목록, `sched_util_clamp_min_rt_default`)는 폰 승인 뒤 스크립트 한 번이면 풀린다. 다른 어떤 실험보다 먼저 해야 한다.

---

## 7. 권장 순서 (검증자 의견)
1. 폰 승인 → 읽기 전용 probe. 6-2의 sysctl 한 줄을 더한다.
2. **비행 조건 그대로 30분**을 잰다. 충전 없음, 화면 켬(검은 화면)과 화면 끔을 따로 하고, 무선은 끈다. FPM은 PC로 켠 뒤 뽑은 것과 끈 것을 ABAB로 번갈아 둔다. 1-1, C2, 0-2, C3를 한 번에 가린다.
3. AAudio 끊김 시험(6-1)을 한다.
4. A1과 S1/U1 가운데 무엇으로 갈지 사용자가 정하도록 `CHANGE_REQUESTS.md`에 올린다(작성 권한이 있는 담당이).
5. 보드나 아무 FS 개발 보드가 생기면 S1 진단(USB 스트림과 폰 센서를 같은 시계로)을 한다. 6-3의 표본 크기를 지킨다.
6. Shizuku 실험(1-3)은 2에서 FPM이 필요하다고 나왔을 때만 한다.

## 8. 이번 검증에서 열지 못한 출처
- FTDI 지식베이스(403), Hackster Tab5-ADB(403).
- 다음은 시간 관계로 열지 않았다: Bremen·Univalle 논문, Galaxy Labs의 One UI 8 지원 기록, C12의 삼성 커뮤니티 글, LKML 1806 USB 글, Perfetto SELinux 커밋, arXiv 2110.06363, PX4 EKF2 문서, FGS 타입 문서, Doze 문서, `cmd thermalservice` 소스.
- 위 출처에만 기댄 주장은 이 문서에서 "미확인"으로 남는다.
