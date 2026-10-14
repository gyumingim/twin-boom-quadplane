# 더 나은 방법이 있나 — 폰 점검 각도 (2026-10-14)

작성: 조사 담당. 폰 설정은 바꾸지 않았다.
**폰 읽기 전용 점검은 하지 못했다.** adb 상태가 `unauthorized`였기 때문이다(`../S24_READONLY_PROBE.md`). 그래서 아래 "S24에서 될 가능성"은 대부분 **추정**이다. 각 후보의 첫 실험에 필요한 읽기 명령은 그 문서의 스크립트에 넣어 두었다.
이미 한 것(LATENCY_OPTIMIZE/KNOBS, ANDROID_REALTIME/RT_API/RT_COMMUNITY, PHONE_FC_PROJECTS, PHONE_FC_SETUP)과 겹치는 것은 뺐다. 빠진 것: 바쁜 대기, AAudio FIFO, 코어 고정, nice, ADPF, Sustained, DirectChannel, 게임 모드, 무선 끄기, Perfetto, Lock Task·Device Owner 키오스크, getThermalHeadroom, 배터리 최적화 예외.

## 0. 이미 내린 결론을 흔드는 증거 (먼저 읽을 것)

### 0-1. "Fixed Performance는 adb로만 켜지므로 비행 중에는 못 쓴다"는 결론은 틀렸을 가능성이 크다 → (b)
- AOSP 코드를 보면 이 명령은 Power HAL에 모드를 한 번 넣을 뿐이다. 경로는 `PowerManagerShellCommand.runSetFixedPerformanceModeEnabled()` → `setPowerModeChecked(MODE_FIXED_PERFORMANCE, …)` → `setPowerModeInternal()` → `nativeSetPowerMode()`다.
- 이 경로에는 adb 세션, 셸 프로세스, 바인더 죽음에 묶인 해제 코드가 없다. 따라서 **PC에서 켜고 USB를 뽑아도, 재부팅이나 다른 명령이 오기 전까지는 켜진 채로 남는다**(AOSP 기준).
  - https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/power/PowerManagerShellCommand.java
  - https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/power/PowerManagerService.java (`setPowerModeChecked`, `setPowerModeInternal`)
- 단, 삼성 Power HAL이 화면 끔·발열·충전 상태 변화 때 이 모드를 스스로 풀 수 있다. 이것은 **확인 안 됨**이다. 공식 문서도 "이 모드에서도 과열될 수 있다"고만 쓴다: https://developer.android.com/games/optimize/adpf/fixed-performance-mode
- 실험: PC에서 켬 → USB 뽑음 → 측정 앱 5분(결과는 파일로 저장) → 다시 꽂아 결과를 읽는다. 같은 조건에서 꺼 둔 회차와 p50/p99를 비교한다(켬 0.45/1.5 ms 쪽에 가까우면 유지된 것).

### 0-2. "비행 중 화면 끔"(PHONE_FC_SETUP)은 코어 고정·top-app 전제와 부딪힐 수 있다 → (a)(c)
- 커널 cpuset 규칙: 스레드의 cpuset이 바뀌면 그 전에 걸어 둔 affinity가 사라진다. https://docs.kernel.org/admin-guide/cgroup-v1/cpusets.html
- LATENCY_KNOBS 1장도 앱이 top-app이어야 한다고 썼다. r03에서 회차 중간에 고정이 풀린 것도 관찰됐다.
- 화면을 끄면 액티비티가 멈추고, 앱 프로세스는 top-app에서 foreground나 background로 내려갈 것이다(추정). 그러면 cpu9 고정과 FIFO 콜백 스레드 배치가 바뀔 수 있다.
- **지금까지 측정은 모두 화면 켬 상태였다.** 비행 설정으로 확정하기 전에 "화면 끔 5분" 회차가 필요하다.
- 화면 끔이 나쁘면 대안이 있다. 화면을 켠 채 검은 정지 화면, 최저 밝기, 60 Hz로 두는 것이다(OLED라 발열·전력 부담이 작다, 추정).

## 1. 후보 표

표기: 가능성 = S24·Android 16에서 될 가능성(확인 / 추정 / 불가). 루트 = 루트·부트로더 해제 필요 여부(S24 국내판은 사실상 불가로 본다).

| ID | 이름 | 고치는 것 | 원리 | 루트 | 가능성 | 예상 효과 | 비용·위험 | 실험 한 줄 | 출처 |
|---|---|---|---|---|---|---|---|---|---|
| **A1** | **STM32 각속도 루프 + 폰 각도 루프 (계단식 분담)** | a, d | 표준 계단식 제어에서 안쪽 각속도(rate) 루프는 1 kHz 이상으로 빨리, 바깥 각도 루프는 그보다 느리게 돈다. STM32가 자기 자이로로 각속도 감쇠를 하고, 폰은 자세 추정과 각도 → 각속도 목표 계산을 맡는다. 폰 데이터가 42 ms 멈춰도 STM32는 마지막 목표 각속도로 계속 감쇠한다 | 아니오 | 확인(펌웨어 구조 문제일 뿐) | 40 ms 멈춤이 "자세 루프 정지"에서 "바깥 루프 지연 42 ms"로 바뀐다. 9 kg 기체의 각도 루프 대역(수 Hz)에서는 견딜 만할 것으로 추정한다 | CR-E3 범위를 일부 되돌리는 결정이라 **사용자 확인 필요**. STM32 펌웨어 작업량이 는다 | SITL에서 각도 루프 입력에 r13 지연 기록을 그대로 넣고, rate 루프는 지연 없이 돌려 호버 자세 오차를 비교 | https://docs.px4.io/main/en/flight_stack/controller_diagrams.html , https://ardupilot.org/copter/docs/tuning-process-instructions.html |
| **A2** | **STM32 보드 IMU를 USB로 폰에 보내 폰 센서 경로를 우회** | a | 40 ms 멈춤은 센서 허브 → HAL → SensorService 쪽에서 생긴다(측정). STM32 IMU(ICM-42605 등)를 1~2 kHz로 읽어 타임스탬프와 함께 USB로 보내면 그 경로를 거치지 않는다. 폰 IMU는 보조·교차 검증용으로 둔다 | 아니오 | 추정(USB 경로에도 멈춤이 있는지는 미측정) | 센서 허브 원인이라면 42 ms 멈춤이 사라진다(추정). 새 위험은 USB·xHCI 인터럽트 경로의 지연이다 | 폰-STM32 사이에 데이터가 늘어난다(1 kHz × 수십 바이트 = 수십 kB/s, FS 12 Mbps에 여유 있음). USB가 빠지면 IMU도 함께 잃는다 → A1과 같이 쓰는 편이 안전하다 | 보드 도착 뒤: STM32가 1 kHz로 시각 카운터를 보내고 폰은 수신 시각을 기록. 무선 켬/끔 각 10분, 폰 IMU 지연과 같은 시간축에서 비교 | 측정 근거 `../LATENCY_OPTIMIZE.md` 2.1절, 라이브러리 https://android.googlesource.com/platform/external/libusb/+/refs/heads/android14-release/android/README |
| **A3** | **40 ms 원인 가설: 무선이 켜지면 SAR용 그립 센서가 센서 허브에서 같이 돈다** | a | 삼성 폰은 몸 접촉을 감지하면 안테나 출력을 낮추고(SAR backoff), 그 판단에 그립 센서를 쓴다. 무선을 켜면 이 센서가 허브에서 활성화되고, 허브 처리 주기(예: 약 40 ms)에 가속도·자이로 전달이 막힐 수 있다(**가설**) | 아니오(확인만) | 추정 | 맞다면 "무선 켬 = 40 ms" 상관을 설명한다. 대책은 비행기 모드(이미 결정됨)가 그대로 유지된다. 무선을 일부 켜야 할 때 무엇을 꺼야 하는지 알 수 있다 | 읽기만이라 위험 없음 | `dumpsys sensorservice`를 무선 켬/끔 상태에서 각각 떠서 활성 센서·연결 목록 비교(그립/SAR/proximity 계열이 무선 켬에서만 활성인지) | https://patents.justia.com/patent/20220261045 , https://patents.google.com/patent/US11418230 |
| A4 | 멈춤 순간의 logcat(모든 버퍼) 대조 | a | 측정 앱이 파일에 남긴 멈춤 시각(BOOTTIME)과 `logcat -b all -v monotonic`의 wlan·ril·CHUB·sensors HAL 로그를 맞춰 본다. Perfetto보다 싸고, 사용자 빌드에서도 읽을 수 있다 | 아니오 | 확인(logcat은 루트 없이 됨) | 원인 후보를 좁힌다(직접 효과 없음) | 로그를 실시간으로 읽으면 부하가 늘므로, 측정이 끝난 뒤 버퍼를 한 번에 덤프한다. 버퍼 크기 늘리기(`logcat -G`)는 설정 변경이라 따로 허락이 필요하다 | 무선 켬 5분 측정 직후 `adb logcat -d -b all -v monotonic > log.txt`, 튐 시각 ±100 ms 줄을 뽑는다 | https://developer.android.com/tools/logcat |
| **B1** | **Fixed Performance를 비행 전에 켜고 PC를 뗀다** | b | 0-1 참조. 모드가 adb 세션에 묶여 있지 않다 | 아니오 | 추정(AOSP 코드로는 유지, 삼성 HAL 동작은 미확인) | 측정된 Fixed Performance 효과를 비행 때도 쓸 수 있다 | 재부팅하면 꺼진다. 과열 위험(공식 문서). 이륙 전 점검 목록에 한 줄 추가 | 0-1의 실험 | 0-1의 출처 |
| **B2** | **Shizuku(셸 권한 상주 서버)로 앱이 직접 `cmd power …`, `settings put …`, `am kill-all` 실행** | b, e | Shizuku는 adb(셸 uid)로 서버를 한 번 띄워 두고, 앱이 그 서버를 통해 셸 권한 명령을 부른다. 셸 uid는 `DEVICE_POWER`·`WRITE_SECURE_SETTINGS` 권한을 가진다. 그래서 이륙 직전 앱 버튼 하나로 Fixed Performance 켜기, 상시 검색 끄기, 백그라운드 정리를 할 수 있다 | 아니오 | 추정. 무선 디버깅으로 시작하려면 그 순간 Wi-Fi 연결이 필요하다. PC USB로 시작하면 PC가 필요하다. 시작 뒤 Wi-Fi를 끄거나 USB를 뽑아도 서버가 사는지는 공식 문서에 없다 | B1을 PC 없이 반복할 수 있다(재부팅 뒤에는 다시 시작해야 함) | 공식 안내가 "USB 디버깅·개발자 옵션을 끄지 말라"고 한다. 셸 권한을 앱에 여는 것이라, 비행 전용 폰이 아니면 보안 부담이 있다 | Shizuku를 PC USB로 시작 → 케이블 분리 → 비행기 모드 → 30분 뒤 앱에서 `cmd power help`가 실행되는지 확인 | https://shizuku.rikka.app/guide/setup/ , https://github.com/RikkaApps/Shizuku , 셸 권한 https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/packages/Shell/AndroidManifest.xml |
| B3 | `pm grant <앱> android.permission.WRITE_SECURE_SETTINGS`(한 번만, PC로) | b, e | 이 권한을 한 번 주면 재부팅 뒤에도 유지된다(추정). 그 뒤 앱이 Global/Secure 설정(상시 검색, 애니메이션, 화면 꺼짐 시간 등)을 직접 바꾸고 원래대로 되돌린다 | 아니오 | 추정(셸이 이 권한을 가지므로 grant는 가능할 것. 비행기 모드는 설정값만 바꿔서는 무선이 실제로 꺼지지 않을 수 있음) | 비행 직전 설정과 착륙 후 복구를 앱이 자동으로 한다 | 잘못 쓰면 설정이 꼬인다 → 원래값 저장·복구 코드를 반드시 넣는다 | grant 뒤 앱에서 `Settings.Global.putInt(wifi_scan_always_enabled, 0)` 후 `settings get`으로 반영 확인(되돌리기 포함) | https://developer.android.com/reference/android/Manifest.permission#WRITE_SECURE_SETTINGS , 셸 매니페스트(위) |
| **C1** | **바쁜 대기 대신 WFE로 기다리기 (ARM 이벤트 스트림)** | c | arm64 리눅스는 사용자 영역 WFE를 막지 않는다(`SCTLR_EL1.nTWE` 설정). 아키텍처 타이머 이벤트 스트림이 100 µs마다 WFE를 깨운다. 루프 안에 `getEvents` → 없으면 `wfe`를 넣으면, 응답은 100 µs 이내를 유지하고 코어는 클럭 게이팅 상태에서 기다린다 | 아니오 | 추정(`/proc/cpuinfo`에 `evtstrm`이 있어야 함. 삼성 하이퍼바이저가 WFE를 가로채는지는 모름) | 스핀과 거의 같은 지연에 전력·발열이 줄 것으로 추정한다(수치 없음) | 코드 몇 줄. 이벤트 스트림이 없으면 WFE가 다음 인터럽트까지 잘 수 있다 → 시간 제한이 있는 대체 경로를 둔다 | AAudio 콜백 안 스핀을 `wfe` 루프로 바꿔 5분: 지연 p99와 `thermalservice` AP·SKIN 온도 상승을 스핀 회차와 비교 | https://github.com/torvalds/linux/blob/master/include/clocksource/arm_arch_timer.h (`ARCH_TIMER_EVT_STREAM_PERIOD_US 100`), https://github.com/torvalds/linux/blob/master/arch/arm64/include/asm/sysreg.h (`SCTLR_EL1_nTWE`) |
| C2 | 스핀 코어를 X4(cpu9) 대신 A720으로 | c | 같은 스핀이라도 X4의 전력이 A720보다 크다(추정). 데이터 처리는 µs 수준이라 낮은 클럭으로도 충분하다 | 아니오 | 확인(affinity는 동작 측정됨) | 발열 감소, 지연 변화는 작을 것(추정) | 없음 | 스핀 회차를 cpu7/cpu8 고정으로 5분씩, 온도와 p99 비교(코어 번호는 probe 09로 먼저 확인) | 코어 구성 https://www.androidauthority.com/samsung-exynos-2400-explained-3354040/ |
| C3 | 폰이 충전되지 않게 (호스트 모드, 데이터 전용 연결) | c | 비행 중 폰은 USB 호스트로 STM32에 VBUS를 주는 쪽이 된다. 지금까지 측정은 PC에 연결해 **충전 중**이었다. 충전 열(배터리·충전 IC)이 빠지면 같은 부하에서도 온도가 낮을 것이다(추정). 반대로 보드가 폰에 5 V를 밀어 넣으면 충전과 역류가 생긴다 | 아니오 | 추정 | 발열 감소(추정). 측정 조건이 비행과 같아진다 | PHONE_STM32.md의 VBUS 역류 보호 [확인 필요] 항목과 같은 문제 | USB를 뽑은 상태로 5분 측정해 온도·지연을 기록(측정 앱은 파일로 저장) | `../PHONE_STM32.md` 84행, https://developer.android.com/develop/connectivity/usb/host |
| **D1** | **USB: CDC 대신 벤더 bulk/interrupt + 비동기 요청 + 네이티브(libusb fd 감싸기)** | d | Android `UsbManager.openDevice()`의 fd를 `libusb_wrap_sys_device`로 넘기면 루트 없이 NDK에서 usbfs를 직접 쓴다. IN 요청을 미리 여러 개 걸어 두면(비동기, 또는 `UsbRequest.queue`) 폴링 간격만큼만 기다린다. STM32H7 내장 PHY는 Full Speed라 프레임 1 ms다. interrupt 엔드포인트 bInterval = 1이면 상한 1 ms, bulk는 같은 프레임 안에서 여러 번 보낼 수 있다 | 아니오 | 추정(호스트 기능은 사양에 있음, probe 11에서 `usb.host` 확인) | 편도 약 1 ms, 왕복 약 2 ms로 추정(공개된 Android 실측 수치는 못 찾음) | 수신 스레드도 FIFO가 아니다 → AAudio 콜백 스레드 안에서 USB 결과도 함께 처리하면 된다(추정). 케이블 빠짐·재열거 처리 필요 | 보드 도착 뒤 핑퐁 10분(무선 끔/켬): 폰 `CLOCK_BOOTTIME` 왕복 분포와 최대값 기록. 42 ms 멈춤이 USB에도 나오는지 함께 확인 | https://android.googlesource.com/platform/external/libusb/+/refs/heads/android14-release/android/README , https://developer.android.com/reference/android/hardware/usb/UsbRequest , https://devzone.nordicsemi.com/f/nordic-q-a/69793/usb-cdc-acm-understanding-bulk-writes , https://forum.chibios.org/viewtopic.php?p=41829 |
| E1 | Device Owner의 시스템 업데이트 동결(최대 90일) | e | `SystemUpdatePolicy` 동결 기간에는 OS 업데이트 알림·설치·수동 확인이 모두 막힌다. 동결 사이에는 60일 간격이 의무다 | 아니오 | 추정. Device Owner 지정이 필요하고, 계정이 없어야 해서 초기화가 필요하다(RT_API 1.1) | 비행 시즌 중 업데이트로 동작이 바뀌는 것을 막는다. 지연 효과는 없다 | 보안 패치가 늦어진다. Mainline(Play 시스템) 업데이트에는 적용되는지 문서가 명확하지 않다 | 비행 전용 폰으로 쓰기로 정한 뒤에만: Test DPC로 동결 기간을 설정하고 `dumpsys device_policy`로 확인 | https://developer.android.com/work/dpc/system-updates |
| E2 | 삼성 "자동 최적화·자동 재시작" 끄기 | e | One UI에는 "필요할 때 다시 시작"과 "예약 재시작"이 있다. 재부팅되면 B1·B2 설정이 모두 풀린다 | 아니오 | 확인(설정 메뉴 존재. S24 One UI 8 메뉴 이름은 폰에서 확인) | 비행 전 준비 상태가 밤사이 풀리는 것을 막는다 | 없음(사용자가 설정 화면에서 끔) | 설정 > 디바이스 케어 > 자동 최적화에서 두 항목이 꺼져 있는지 확인 | https://www.samsung.com/ca/support/mobile-devices/restart-your-samsung-galaxy/ , https://www.samsung.com/uk/support/mobile-devices/how-to-automatically-optimise-your-galaxy-device |
| E3 | 방해 금지 모드(알림 소리·진동·팝업 차단)를 앱이 켜기 | e | `NotificationManager.setInterruptionFilter(INTERRUPTION_FILTER_NONE)`. 사용자가 앱에 "방해 금지 접근"을 한 번 허용해야 한다 | 아니오 | 확인(표준 API) | 진동 모터·팝업이 IMU와 UI를 흔드는 것을 막는다. 지연 효과는 측정 안 됨 | 착륙 뒤 원래 상태로 되돌려야 한다 | 비행 시작 버튼에서 켜고 종료 시 복구, `dumpsys notification`으로 확인 | https://developer.android.com/reference/android/app/NotificationManager#setInterruptionFilter(int) |
| X1 | CHRE 나노앱(센서 허브 안에서 직접 제어) | a | 허브 안에서 IMU를 바로 읽는다 | 서명 필요(제조사 키) | 불가 | — | — | 하지 않음 | `../PHONE_FC_PROJECTS.md`의 CHRE 항목 |
| X2 | IRQ affinity, uclamp 상향, `cpu_dma_latency`, governor 고정 | a, c | 커널 설정 | **루트 필요** | 불가 | — | — | 하지 않음 | `../LATENCY_KNOBS.md` 0장 |

## 2. 순서 제안
1. 폰 승인 → `S24_READONLY_PROBE.md`의 스크립트(읽기만). A3, C1(`evtstrm`), 0-2(cpuset), D1(`usb.host`)의 전제를 한 번에 확인한다.
2. **0-1 / B1**(Fixed Performance가 PC를 떼도 유지되는가)과 **0-2**(화면 끔 5분). 비행 설정 자체가 바뀔 수 있는 두 실험이다.
3. C1·C2·C3(발열) — 같은 날 5분 회차 세 번.
4. A3·A4(무선 켬/끔 sensorservice·logcat 대조) — 원인 쪽.
5. 보드가 오면 D1 + A2(USB 핑퐁과 STM32 IMU 스트림). A1은 사용자 결정 사항으로 CHANGE_REQUESTS에 올린다.

## 3. 못 찾은 것
- Android 폰 USB 호스트 → MCU 왕복 지연의 공개 실측값(검색으로 못 찾음, D1의 수치는 추정).
- 삼성 Power HAL이 Fixed Performance를 스스로 푸는 조건(소스 비공개).
- 삼성 센서 허브(Exynos CHUB) 펌웨어의 배치·타이머 동작(공개 자료 없음). A3는 특허를 근거로 한 가설이다.
- Shizuku 서버가 무선 디버깅을 끈 뒤에도 사는지(공식 문서에 없음).
