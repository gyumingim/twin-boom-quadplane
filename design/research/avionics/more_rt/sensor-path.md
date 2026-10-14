# 센서 경로 자체로 본 "더 좋은 방법" (조사, 2026-10-14)

각도: S24(Exynos 2400) 센서 허브(CHUB)부터 앱까지의 경로. 40 ms 상류 멈춤(a)이 중심이고, 우회 경로(USB로 외부 IMU 받기)는 (d)와도 겹친다.
폰은 건드리지 않았다(adb 명령 실행 없음). 근거는 공개 커널 소스, AOSP 소스·문서, 기존 측정 파일이다.
표기: **확인** = 소스·문서·우리 측정으로 확인. **추정** = 해석이나 미측정 효과. **[루트]** = 루트·부트로더 해제 필요(S24 국내판은 사실상 불가로 봄).

이미 한 것(NDK 500 Hz, AAudio FIFO 스핀, cpu9, nice, FPM, 무선 끔, ADPF·Sustained 효과 없음, 가속도·자이로 DirectChannel 미지원, 앱 21개 끄기)은 다시 제안하지 않는다.
같은 날 다른 조사 파일과 겹치는 것은 이름만 적고 그쪽을 가리킨다: `prior-art.md`(VDIS DirectChannel 진단 2.4, Previous Registrations 대조), `phone-check.md`(A3 SAR 가설, A4 logcat 대조), `os-interference.md`(1.1 timer slack 40 ms 가설), `usb-path.md`(U1 보드 IMU를 USB로, U2 FIFO 루프에서 libusb, U3·U4 CDC 대 인터럽트 끝점).

---

## 0. 요약: 상위 후보

| 순위 | 후보 | 고치는 것 | 루트 | 될 가능성 | 한 줄 실험 |
|---|---|---|---|---|---|
| 1 | **S1. 폰 센서 대신 STM32 IMU를 USB 인터럽트 끝점으로 1 kHz 받기**(폰 IMU는 예비). `usb-path.md` U1을 커널 소스 근거로 보강: bulk(CDC)가 아니라 **인터럽트 끝점**으로 | a, d | 아니오 | 추정(API는 확인) | 아무 FS 보드에서 1 kHz 인터럽트 IN 스트림을 보내고, 폰 센서와 같은 시계로 무선 켬 30분 동시 기록 |
| 2 | **S2. `/proc/interrupts`로 CHUB 메일박스·xHCI·Wi-Fi·모뎀 인터럽트가 어느 CPU에 몰리는지 확인** | a, d | 아니오(읽기) | 추정(읽기 권한 미확인) | 무선 켬 5분 전후로 두 번 읽어 CPU별 증가량 비교 |
| 3 | **S3. Perfetto에 CHUB 인터럽트 스레드를 직접 넣어 멈춤 위치 가리기**(H1~H4 구분) | a | 아니오 | 추정(user 빌드 ftrace 허용 범위 미확인) | `irq/*`, `sched_switch`, `sched_waking`, `android.log`로 5분, 멈춘 시각 앞뒤 50 ms 보기 |
| 4 | **S4. 같은 IMU를 쓰는 다른 클라이언트를 설정으로 끄기**(SAR 모션, 위치, 동작·제스처). 설정은 재부팅해도 남으므로 PC가 없어도 유지된다 | a, b, e | 아니오 | 추정 | 무선 켬 상태에서 `dumpsys sensorservice` 활성 목록을 보고, 해당 기능을 끈 뒤 5분 × 3회 |
| 5 | S5. 센서 종류 A/B: UNCALIBRATED 쌍, 자이로만, wake-up 변형 | a | 아니오 | 추정 | 무선 켬, 5분씩 번갈아 3쌍 |

결론부터: **40 ms 멈춤을 루트 없이 "고치는" 방법은 이번에도 찾지 못했다.** 멈춤이 생기는 자리는 삼성 센서 허브 펌웨어, AP 커널 인터럽트·softirq, 삼성 센서 HAL 가운데 하나다. 셋 다 앱에서 손댈 수 없다(추정).
루트 없이 할 수 있는 확실한 길은 둘이다.
- **피하기**: 비행기 모드. 이미 결정했다.
- **돌아가기**: STM32 IMU를 USB로 받는다(S1). 이 길이 실제로 낫다는 증거는 아직 없다. USB 경로가 같은 시각에 멈추는지 재 봐야 한다(S1 실험).

---

## 1. 이미 한 것의 결론과 맞서는 증거

1. **"약 40 ms짜리 타이머가 있다(추정)"(`PHONE_FC_SETUP.html`)의 위치가 좁혀진다.** AP 쪽 공개 커널 드라이버에는 40 ms 상수가 없다(2.2절).
   - 그 드라이버는 `drivers/staging/nanohub`(CHUB 통신)와 `drivers/sensorhub`(삼성 shub)다. 데이터 경로의 대기는 인터럽트로 깨고, 시간 제한 대기는 명령·응답과 복구 경로에만 있다.
   - 따라서 "타이머"가 있다면 자리는 셋 중 하나다(추정): ① CHUB 펌웨어(비공개), ② 삼성 센서 HAL(비공개), ③ 시스템 쪽(timer slack 40 ms 가설, `os-interference.md` 1.1).
   - 이 결론은 기존 결론("상류 원인, 앱에서 못 막음")을 바꾸지 않는다. 진단의 표적만 좁힌다.
2. **`phone-check.md` A3(무선을 켜면 SAR용 센서가 허브에서 돈다)에 커널 근거가 있다.**
   - S24 커널 shub 센서 목록에 `SENSOR_TYPE_SAR_BACKOFF_MOTION`(54)이 있다. 커널에서 설정값을 허브로 보내는 코드(`sar_backoff_motion.c`)도 있다.
   - 즉 SAR 판단 일부가 **허브 안에서 도는 모션 센서**다. A3는 그립 센서를 가정했는데, 커널 근거로 보면 모션 센서 쪽이 더 가깝다.
   - 이 센서가 무선을 켤 때만 활성화되는지는 확인하지 못했다(추정). S4 실험으로 확인한다.
3. **`usb-path.md` U3("CDC와 벤더 bulk의 전송 지연은 같다, 인터럽트 끝점은 bulk 꼬리가 나쁠 때만")에 보탤 커널 근거가 있다.** S24 커널(6.1)의 xHCI는 URB 완료 콜백을 softirq에서 돌린다(`HCD_BH`).
   - 인터럽트·등시성(isochronous) 끝점은 `HI_SOFTIRQ`(0번, 가장 먼저 처리)로 간다.
   - bulk·control은 `TASKLET_SOFTIRQ`(6번)로 간다. 이것은 **`NET_RX_SOFTIRQ`(3번) 뒤에** 처리된다.
   - 무선이 켜진 상태에서 네트워크 수신이 몰리면 bulk 완료가 더 밀릴 수 있다(추정). 그러니 무선 켬 조건이 남아 있다면 처음부터 인터럽트 끝점이 낫다(추정).
   - 비행기 모드라면 차이가 작을 것이다(추정).

---

## 2. 공개 소스로 본 S24 센서 경로

### 2.1 경로 (확인: 소스 / 추정: 비공개 부분)
```
LSM6DSV (SPI/I3C) ─► CHUB(Exynos 안의 별도 저전력 코어, 삼성 펌웨어, 비공개)
   │  메일박스 인터럽트 + 공유 메모리 링(cipc)
   ▼
AP 커널: contexthub_irq_handler  ← threaded IRQ (CONFIG_SHUB일 때) = SCHED_FIFO 50 커널 스레드
   → cipc 읽기 → raw notifier → shub handle_packet() → parse_dataframe()
   → 묶음(batch_event_count개)마다 shub_report_sensordata(): kzalloc(GFP_KERNEL) + mutex + iio_push_to_buffers()
   ▼
IIO kfifo (/dev/iio:deviceN)  ─► 삼성 센서 HAL(비공개, 프로세스·스레드 우선순위 미확인)
   ▼ FMQ + EventFlag
SensorService (system_server, 메인 스레드 SCHED_FIFO 10) ─► BitTube 소켓 ─► 우리 앱(AAudio FIFO 스핀)
```
- threaded IRQ로 등록하는 코드: `devm_request_threaded_irq(dev, chub->irq.irq_mailbox, NULL, contexthub_irq_handler, IRQF_ONESHOT, ...)`. `irq_set_irq_wake`도 켠다.
  출처: [nanohub/chub.c](https://github.com/AhmetTheDev0725/android_kernel_samsung_s5e9945/blob/main/drivers/staging/nanohub/chub.c)
- threaded IRQ 스레드의 우선순위는 `sched_set_fifo(current)`이고, 이 값은 FIFO 50이다.
  출처: 같은 커널의 [kernel/irq/manage.c](https://github.com/AhmetTheDev0725/android_kernel_samsung_s5e9945/blob/main/kernel/irq/manage.c), [kernel/sched/core.c](https://github.com/AhmetTheDev0725/android_kernel_samsung_s5e9945/blob/main/kernel/sched/core.c)
- shub가 CHUB 수신을 notifier로 받는다.
  출처: [sensorhub/vendor/shub_lsi.c](https://github.com/AhmetTheDev0725/android_kernel_samsung_s5e9945/blob/main/drivers/sensorhub/vendor/shub_lsi.c)
- 이벤트마다 메모리를 할당하고 IIO로 넣는다. wake-up 센서이면 300 ms wakelock도 잡는다.
  출처: [sensorhub/comm/shub_iio.c](https://github.com/AhmetTheDev0725/android_kernel_samsung_s5e9945/blob/main/drivers/sensorhub/comm/shub_iio.c)
- CHUB가 한 프레임에 여러 이벤트를 묶어 보낸다(`batch_event_count`). 타임스탬프는 CHUB가 붙여 보내고, AP 현재 시각보다 크면 잘라 낸다.
  출처: [sensormanager/shub_sensor_manager.c](https://github.com/AhmetTheDev0725/android_kernel_samsung_s5e9945/blob/main/drivers/sensorhub/sensormanager/shub_sensor_manager.c)
- HAL에서 허브로 가는 배치 설정은 ioctl로 들어가고, 주기·지연을 **ms 단위로 잘라** 보낸다(`div_s64(batch.delay, NSEC_PER_MSEC)`). 2 ms 주기는 정확히 표현된다.
  출처: [comm/misc/shub_batch.c](https://github.com/AhmetTheDev0725/android_kernel_samsung_s5e9945/blob/main/drivers/sensorhub/comm/misc/shub_batch.c)
- 소스 주의: 위 링크는 삼성 공개 소스(opensource.samsung.com)를 개인이 GitHub에 올린 미러다(커밋 46da7d8, 2025-09, Linux 6.1.93). **사용자 폰(One UI 8)의 정확한 커널 빌드와 같다는 보장은 없다.** 구조는 같을 것으로 추정한다.

### 2.2 커널에서 찾은 시간 상수 (40 ms 근처 없음)
| 위치 | 값 | 용도 |
|---|---|---|
| `nanohub/comms.c` | `READ_ACK_TIMEOUT_MS 10`, `READ_MSG_TIMEOUT_MS 70` | 옛 nanohub 직렬 통신 경로(명령 응답). 데이터 스트림 아님(추정) |
| `nanohub/chub.h` | `WAIT_CHUB_MS 100`, `WAIT_TIMEOUT_MS 1000` | 부팅·리셋·명령 대기 |
| `nanohub/chub_bootup.c` | `SENSORTASK_KICK_MS 5000`, `CHUB_RESET_WAIT_TIME_MS 300` | 허브 생존 감시·리셋 |
| `nanohub/main.c` | `WAKEUP_TIMEOUT_MS 1000`, `SUSPEND_TIMEOUT_MS 100`, wakelock 250 ms | 절전 진입·해제 |
| `sensorhub/comm/shub_iio.c` | wake-up 이벤트마다 wakelock 300 ms | wake-up 센서만 |

출처: [drivers/staging/nanohub/](https://github.com/AhmetTheDev0725/android_kernel_samsung_s5e9945/tree/main/drivers/staging/nanohub), [drivers/sensorhub/](https://github.com/AhmetTheDev0725/android_kernel_samsung_s5e9945/tree/main/drivers/sensorhub)

AOSP SensorDevice(SensorService 쪽)에도 데이터 경로의 시간 제한 대기는 없다. 시간 제한은 동적 센서 연결 대기(`MAX_DYN_SENSOR_WAIT`) 하나뿐이다. 출처: [SensorDevice.cpp](https://android.googlesource.com/platform/frameworks/native/+/refs/heads/main/services/sensorservice/SensorDevice.cpp)

### 2.3 r13 원시 기록과 맞춰 본 가설 (모두 추정)
측정 사실: 42 ms 동안 소켓에 아무것도 오지 않았다. 그 뒤 축마다 21개(= 42 ms ÷ 2 ms)가 한꺼번에 왔다. 표본 손실은 없고, cpu7·cpu9 수신자는 똑같이 늦었고, cpu8 감시 스레드는 정상이었다(`LATENCY_OPTIMIZE.md` 2.1).
즉 21개를 어딘가가 **들고 있다가** 한 번에 내보냈다. 들고 있을 수 있는 곳은 아래 넷이다.

| 가설 | 들고 있는 곳 | 무선과의 관계 | 이것이면 보일 것 |
|---|---|---|---|
| H1 | AP 커널: CHUB 메일박스 인터럽트를 받는 CPU(작은 코어로 추정)에서 Wi-Fi·모뎀 수신 softirq가 길게 돌아 FIFO 50 IRQ 스레드도 못 돔. AOSP 문서에 "Wi-Fi NET_RX softirq 30 ms+" 사례가 있다 | 직접 | Perfetto에서 그 CPU에 긴 `softirq_entry(NET_RX)`. 같은 CPU의 USB 완료도 같이 늦음 |
| H2 | CHUB 펌웨어: 허브가 다른 일(SAR 모션, 위치 문맥, 재설정)로 바빠 전송을 미룸 | 간접(무선을 켜면 허브 클라이언트가 늘어남) | AP 쪽은 멀쩡하고, IRQ 스레드가 그 42 ms 동안 아예 깨지 않음. 그 직전·직후에 다른 클라이언트의 등록·해제(Previous Registrations) |
| H3 | 삼성 HAL 스레드: IIO를 읽는 스레드가 밀리거나 시간 제한 대기(timer slack 40 ms, `os-interference.md` 1.1) | 약함 | IRQ 스레드는 제때 돌았는데 HAL 스레드가 42 ms 뒤에 깸 |
| H4 | SensorService | 약함(FIFO 10) | HAL은 제때 FMQ에 썼는데 SensorService 스레드가 늦음. VDIS DirectChannel은 멈추지 않음(`prior-art.md` 2.4) |

참고: 크기가 매번 41.8~44 ms로 거의 같다는 점은 H1(softirq 길이는 들쭉날쭉할 것)보다 **H2·H3(고정된 주기나 시간 제한)** 쪽에 가깝다(추정).

---

## 3. 후보 방법

### S1. STM32 IMU를 USB 인터럽트 끝점으로 받아 폰이 자세 추정에 쓰기 (센서 허브 우회)
- 고치는 것: (a), (d). `usb-path.md` U1과 같은 방향이다. 이 문서는 **끝점 종류와 스레드 배치**의 근거를 더한다.
- 원리:
  - 폰 센서 경로(CHUB → 커널 → HAL → SensorService)를 통째로 건너뛴다. 이 경로 중 H2~H4는 USB와 공유하지 않는다.
  - USB 수신은 xHCI 인터럽트 → softirq → usbfs → 앱이다. 인터럽트·등시성 끝점의 완료는 `HI_SOFTIRQ`(0번)에서, bulk는 `TASKLET_SOFTIRQ`(6번, NET_RX 뒤)에서 처리된다.
    출처: S24 커널 [usb/core/hcd.c](https://github.com/AhmetTheDev0725/android_kernel_samsung_s5e9945/blob/main/drivers/usb/core/hcd.c)(`usb_pipeisoc || usb_pipeint → high_prio_bh → tasklet_hi_schedule`), [usb/host/xhci.c](https://github.com/AhmetTheDev0725/android_kernel_samsung_s5e9945/blob/main/drivers/usb/host/xhci.c)(`HCD_BH`), [include/linux/interrupt.h](https://github.com/AhmetTheDev0725/android_kernel_samsung_s5e9945/blob/main/include/linux/interrupt.h)(softirq 순서)
  - 그러므로 USB 경로가 같이 멈춘다면 원인은 H1(CPU·softirq)이다. 따로 멈추지 않는다면 H2~H4다. 이 실험 하나로 가설도 갈린다.
- 구현 요점:
  - STM32H7은 USB OTG FS(12 Mb/s, 1 ms 프레임)로 둔다. HS는 외부 ULPI PHY가 필요하다.
    출처: [ST AN4879](https://www.st.com/resource/ja/application_note/an4879-introduction-to-usb-hardware-and-pcb-guidelines-using-stm32-mcus-stmicroelectronics.pdf). Matek H743 보드가 FS만 낸다는 것은 추정이다.
  - 인터럽트 IN 끝점(64 B, bInterval 1)에 `seq`, STM32 µs 시각, 자이로·가속도 1~2개 표본을 싣는다. 2 kHz면 한 패킷에 2표본을 넣는다.
  - 폰: Java `UsbManager`로 열고 `getFileDescriptor()`를 얻는다. NDK에서 `ioctl(USBDEVFS_SUBMITURB)`로 URB를 여러 개 미리 걸어 두고, AAudio FIFO 콜백 안에서 `USBDEVFS_REAPURBNDELAY`(비차단)로 수거한다. libusb의 `libusb_wrap_sys_device`도 같은 방식이다.
    출처: [libusb Android README](https://android.googlesource.com/platform/external/libusb/+/refs/heads/android14-release/android/README), [usbdevice_fs.h](https://github.com/AhmetTheDev0725/android_kernel_samsung_s5e9945/blob/main/include/uapi/linux/usbdevice_fs.h), [Android USB host](https://developer.android.com/develop/connectivity/usb/host)
  - **주의 1 (추정)**: softirq가 2 ms·10회를 넘기면 ksoftirqd(일반 CFS 스레드)로 넘어간다. 출처: S24 커널 [kernel/softirq.c](https://github.com/AhmetTheDev0725/android_kernel_samsung_s5e9945/blob/main/kernel/softirq.c)(`MAX_SOFTIRQ_TIME msecs_to_jiffies(2)`, `MAX_SOFTIRQ_RESTART 10`).
    - 그런데 우리 FIFO 스핀 스레드가 xHCI 인터럽트를 받는 CPU와 같은 CPU에 있으면, ksoftirqd가 그 CPU에서 굶어 USB 완료가 늦어진다(2018 LKML 보고와 같은 꼴).
    - 출처: [LKML "don't offload isochronous urb completions to ksoftirq"](https://lkml.iu.edu/hypermail/linux/kernel/1806.1/03652.html)
    - S2로 xHCI 인터럽트 CPU를 확인하고 스핀 코어를 그 CPU와 다르게 둔다.
  - **주의 2 (추정)**: FIFO 스레드가 쉬지 않고 100 % 돌면 RT 스로틀(기본 1 s 중 0.95 s)에 걸려 매 초 약 50 ms씩 멈출 수 있다. 지금 AAudio 콜백은 2 ms 중 1.5 ms만 스핀하므로(75 %) 걸리지 않는다. USB 수거를 넣어도 이 비율을 넘기지 않는다.
    출처: [커널 문서 sched-rt-group](https://docs.kernel.org/scheduler/sched-rt-group.html)
- 루트: 불필요.
- S24/Android 16에서 될 가능성: API는 확인(usbfs fd를 앱이 받는 것은 공식 USB host API). 지연과 멈춤 여부는 미측정.
- 예상 효과(추정): 지연 = IMU 읽기 + 최대 1 ms 프레임 대기 + softirq·수거. p50 1 ms 안팎, 꼬리는 무선 끔 상태에서 수 ms를 기대한다. 40 ms 멈춤이 H2~H4라면 사라진다. H1이라면 같이 남는다.
- 비용·위험:
  - STM32 펌웨어에 커스텀 서술자가 필요하다(벤더 클래스. HID로 하면 커널 HID가 먼저 잡으므로 `claimInterface(force=true)`).
  - 폰 쪽 단일 실패점이 USB 케이블로 옮겨 간다(`usb-path.md` U9·U10).
  - 폰 IMU는 예비로 남기고, 둘을 타임스탬프 기준으로 섞는다.
  - CR-E3(폰이 자세 추정·안정화)와 충돌하지 않는다. 계산은 폰이 하고 IMU만 보드 것을 쓴다.
- 실험(한 줄): STM32·nRF52840 같은 아무 FS 개발 보드에서 1 kHz 인터럽트 IN 패킷(`seq`+µs 시각)을 보낸다. 폰 앱이 같은 FIFO 루프에서 폰 센서와 USB를 함께 받아 **CLOCK_BOOTTIME 하나로** 기록한다. 무선 켬 30분과 끔 30분을 번갈아 한다. 40 ms가 폰 센서에만 나오는지, 둘 다 나오는지 본다. bulk(CDC) 판도 같은 조건에서 비교한다.

### S2. CPU별 인터럽트 배치 확인 (`/proc/interrupts`, `/proc/irq/*/smp_affinity_list`)
- 고치는 것: (a)(H1 판정), (d)(스핀 코어 배치).
- 원리: H1이 맞다면 CHUB 메일박스 인터럽트와 Wi-Fi·모뎀(CP)·xHCI 인터럽트가 같은 작은 코어에 몰려 있을 것이다.
  - 인터럽트 배치를 바꾸려면 [루트]가 필요하다.
  - 다만 우리 스핀 스레드와 감시 스레드를 그 CPU에 두거나 피하는 것은 앱에서 할 수 있다(`sched_setaffinity`).
  - 기존 감시 스레드는 cpu8만 봤다(`LATENCY_OPTIMIZE_review.md` 2.3). 감시 스레드를 그 CPU로 옮기면 H1이 직접 보인다.
- 루트: 읽기는 아니오(추정, user 빌드 shell의 `/proc/interrupts` 읽기 권한은 미확인). 바꾸기는 [루트].
- 가능성: 추정.
- 예상 효과: 직접 효과는 없다. H1과 H2~H4를 가른다. S1의 스핀 코어를 정할 근거가 된다.
- 비용·위험: 읽기만 하므로 없다.
- 실험(한 줄): 무선 켬 5분 측정 직전과 직후에 `adb shell cat /proc/interrupts`를 저장한다. `contexthub`/`mailbox`/`chub`, `xhci`/`dwc3`, `wlan`/`pcie`/`cpif` 줄의 CPU별 증가량을 비교한다. 감시 스레드는 증가량이 가장 큰 작은 코어로 옮겨 다시 잰다.

### S3. Perfetto로 CHUB 인터럽트 스레드·softirq를 직접 보기
- 고치는 것: (a)(진단).
- 기존 제안(`LATENCY_KNOBS.md` 9(e))과 다른 점은 **볼 표적을 커널 소스로 특정했다**는 것이다.
  - CHUB 메일박스의 threaded IRQ 스레드(`irq/<번호>-<장치 이름>`, FIFO 50, S2로 번호 확인)
  - 같은 CPU의 `softirq_entry/exit`(vec 3 = NET_RX)
  - 삼성 센서 HAL 프로세스(이름은 `ps -A | grep -i sensor`로 확인)
  - SensorService 스레드
- 설정:
  - `linux.ftrace`: `irq/irq_handler_entry`, `irq/irq_handler_exit`, `irq/softirq_entry`, `irq/softirq_exit`, `irq/softirq_raise`, `sched/sched_switch`, `sched/sched_waking`, `timer/hrtimer_expire_entry`(H3용)
  - `android.log`(logcat을 같은 시계로 넣음)
  - 앱 `ATrace_setCounter`로 지연값
  - 출처: [Perfetto android.log](https://perfetto.dev/docs/data-sources/android-log), [Perfetto CPU scheduling](https://perfetto.dev/docs/data-sources/cpu-scheduling)
- user 빌드 제한: traced_probes가 user 빌드에서도 tracefs 이벤트를 켤 수 있게 SELinux가 열려 있고, `_debug` 표시 이벤트만 막힌다.
  - 출처: [AOSP sepolicy 커밋(미러)](https://gitlab.cs.fau.de/Matombo/AndroidSystemSEPolicy/-/commit/b4b31f9d72ab5e16a9717e7c240ec3127037ccbb)
  - irq 이벤트가 실제로 켜지는지는 미확인(추정).
- 판정:
  - 멈춤 42 ms 동안 IRQ 스레드가 한 번도 안 깸 → H2(허브 펌웨어)
  - IRQ는 들어왔는데(handler_entry) 스레드가 Runnable로 대기, 같은 CPU에 긴 softirq → H1
  - IRQ 스레드는 제때 돌았는데 HAL 스레드가 늦게 깸 → H3
  - HAL은 제때 돌았는데 SensorService가 늦음 → H4
- 루트: 불필요. 가능성: 추정. 비용·위험: 트레이스 자체가 부하를 더하므로 지연 수치는 트레이스 없는 회차와 따로 본다.
- 실험(한 줄): r13 설정(무선 켬)으로 5분 트레이스 3회(버퍼 256 MB 이상). 앱 CSV에서 >30 ms 멈춤 시각을 찾아 ±50 ms 구간을 위 판정표로 분류한다.

### S4. 같은 IMU를 쓰는 다른 클라이언트를 설정으로 끄기
- 고치는 것: (a)(H2인 경우), (b)·(e)(설정이 재부팅 뒤에도 남아 PC 없이 유지된다).
- 원리:
  - 안드로이드는 같은 물리 센서를 여러 앱에 소프트웨어로 나눠 준다. 다른 앱의 등록·주기 변경이 내 스트림에 영향을 준다(가장 빠른 주기가 모두에게 감).
    출처: [arXiv 2110.06363 Sensor Multiplexing](https://arxiv.org/abs/2110.06363)
  - S24 허브에는 우리 가속도·자이로 말고도 같은 IMU를 쓰는 허브 내부 기능이 많다. SAR backoff 모션, 위치 문맥(`SS_SLOCATION`, `SS_CHANGE_LOCATION_TRIGGER`, `SS_MOVEMENT_FOR_POSITIONING`), 동작 인식, 자동 회전, 낙하 분류(`DROP_CLASSIFIER`), 주머니 모드 등이다.
    출처: [shub_sensor_type.h](https://github.com/AhmetTheDev0725/android_kernel_samsung_s5e9945/blob/main/drivers/sensorhub/sensormanager/shub_sensor_type.h), [shub_sensor_manager.c](https://github.com/AhmetTheDev0725/android_kernel_samsung_s5e9945/blob/main/drivers/sensorhub/sensormanager/shub_sensor_manager.c)
  - 이들이 켜지고 꺼질 때 허브가 재설정되거나 허브 처리 시간이 늘어 우리 전송이 밀린다는 가설이다(H2, 추정).
  - 등록·해제 기록은 `dumpsys sensorservice`의 Previous Registrations(최근 500건, 초 단위 시각)로 볼 수 있다.
    출처: [SensorService.h](https://android.googlesource.com/platform/frameworks/native/+/refs/heads/main/services/sensorservice/SensorService.h)(`SENSOR_REGISTRATIONS_BUF_SIZE 500`), [SensorRegistrationInfo.h](https://android.googlesource.com/platform/frameworks/native/+/refs/heads/main/services/sensorservice/SensorRegistrationInfo.h)
  - 대조 방법 자체는 `prior-art.md` 8번과 같다. 이 문서는 **끄는 수단**을 더한다.
- 끄는 수단(루트 없음):
  - 설정 화면: 자동 회전, 모션 및 제스처(들어서 깨우기, 스마트 스테이, 손으로 밀어 캡처 등), 위치 정확도 향상(Wi-Fi·BT 검색). 무선을 일부 켜야 한다면 이것이 실제 대책 후보다.
  - `pm disable-user`(이미 쓴 방법): 앞의 확인에서 범인으로 나온 패키지만 사용자 승인 뒤에 끈다.
  - SAR backoff는 모뎀이 쓰므로 비행기 모드 외에는 끌 방법이 없을 것이다(추정).
- 가능성: 추정. 예상 효과: H2가 맞고 범인이 설정으로 꺼지는 기능이라면 무선 켬에서도 40 ms가 줄 것이다(추정).
- 비용·위험: 설정 변경이므로 원래값을 기록하고 되돌린다. 위험은 낮다.
- 실험(한 줄): 무선 켬으로 `dumpsys sensorservice`를 두 번(5분 간격) 떠서 활성 연결·등록 이력에서 가속도·자이로·SAR·위치 계열 클라이언트를 뽑는다. 그 기능을 끈 것과 켠 것을 5분씩 번갈아 3쌍 잰다.

### S5. 센서 종류 A/B: UNCALIBRATED 쌍, 자이로만, wake-up 변형
- 고치는 것: (a).
- 원리:
  - S24 허브는 `GYROSCOPE_UNCALIBRATED`, `ACCELEROMETER_UNCALIBRATED`를 따로 가진다(위 센서 목록). 보정된 자이로는 허브의 바이어스 추정을 거친다. 보정 루틴이 주기적으로 돌며 전송을 막는다면 UNCAL은 덜 막힐 수 있다(추정, 근거 약함).
  - wake-up 변형은 이벤트마다 300 ms wakelock을 추가로 잡는다(`shub_iio.c`). 화면이 켜진 상태에서는 이득이 없을 것이다(추정).
  - `TYPE_GYROSCOPE_LIMITED_AXES`(API 33)는 주로 자동차용이다. 폰에 있을 가능성은 낮다(추정).
    출처: [Sensor 레퍼런스](https://developer.android.com/reference/android/hardware/Sensor#TYPE_GYROSCOPE_LIMITED_AXES)
  - "자이로만 등록"은 `LATENCY_KNOBS.md` 8장에 이미 있다.
- 루트: 아니오. 가능성: 추정. 예상 효과: 없을 가능성이 크다(추정). 다만 비용이 거의 없다.
- 비용·위험: UNCAL 값은 바이어스를 직접 빼야 한다. 우리 필터가 어차피 바이어스를 추정하므로 문제없다.
- 실험(한 줄): 측정 앱에 센서 목록 덤프(`ASensorManager_getSensorList`: 이름·종류·`isWakeUpSensor`·minDelay·fifoMax)를 넣는다. 무선 켬에서 {보정 쌍, UNCAL 쌍}을 5분씩 번갈아 3쌍 잰다.

### S6. 주기적으로 `SensorManager.flush()` 부르기 — 하위
- 고치는 것: (a)(H2 중 "허브가 묶어 들고 있는" 경우만).
- 원리: flush는 HAL·허브에 쌓인 FIFO를 지금 내보내라는 비동기 요청이다.
  출처: [Sensors AIDL HAL](https://source.android.com/docs/core/interaction/sensors/sensors-aidl-hal), [batching](https://source.android.com/docs/core/interaction/sensors/batching)
  - 허브가 바빠서 늦는 것이라면 flush 명령도 같이 늦는다.
  - 오히려 허브에 명령을 더 보내 부하를 늘릴 수 있다(추정).
- 루트: 아니오(NDK에는 flush가 없어 Java 리스너가 별도로 필요). 가능성: 추정. 예상 효과: 낮다(추정). 위험: 허브 부하 증가.
- 실험(한 줄): S3로 H2가 나온 뒤에만, 100 ms마다 flush를 부르며 5분 × 3회.

### 빼거나 보류한 것
| 후보 | 판정 | 이유 · 출처 |
|---|---|---|
| Android 동적 센서(USB/BT HID를 안드로이드 센서로) | **불가(추정)** | 기기 제조사가 동적 센서 sub-HAL을 HAL 설정·SELinux와 함께 넣어야 한다("enabled in the device product makefile and in the sensor sub-HAL configuration file"). 앱이 켤 수 없다. 넣더라도 SensorService 경로는 그대로 지난다(H4는 못 피함). `SensorManager.isDynamicSensorDiscoverySupported()`로 지원 여부만 한 줄 확인 가능. [dynamic_sensor README](https://android.googlesource.com/platform/hardware/libhardware/+/refs/heads/main/modules/sensors/dynamic_sensor/README.md), [SensorManager](https://developer.android.com/reference/android/hardware/SensorManager) |
| STM32를 USB HID 조이스틱으로 만들어 입력 이벤트로 받기 | 비추천 | system_server InputReader/Dispatcher를 지나고, 프레임 단위 묶음과 333 Hz 넘는 표본 합치기가 있다. `requestUnbufferedDispatch`(API 30)로 묶음은 풀 수 있으나 경로가 길다(추정). S1(usbfs 직접)이 짧다. [View.requestUnbufferedDispatch](https://learn.microsoft.com/dotnet/api/android.views.view.requestunbuffereddispatch) |
| STM32를 USB 오디오 장치로 만들어 IMU를 PCM에 실어 AAudio 입력 콜백(FIFO)으로 받기 | 보류 | 콜백이 이미 FIFO인 점은 매력적이다. 그러나 오디오 HAL 버퍼링(수 ms 이상), 리샘플링·게인으로 데이터가 변형될 수 있다. USB에서 MMAP이 되는지도 미확인이다(추정). S1보다 나을 근거가 없다. [AAudio](https://developer.android.com/ndk/guides/audio/aaudio/aaudio), [AOSP USB audio](https://source.android.com/docs/core/audio/usb) |
| CHRE nanoapp(허브 안에서 직접 실행) | 불가 | 서드파티에 열려 있지 않다(`PHONE_FC_PROJECTS.md` 4절에 이미 있음) |
| IRQ 배치 변경, IRQ 스레드·HAL 우선순위 변경, 허브 펌웨어 수정 | [루트] | `/proc/irq/*/smp_affinity` 쓰기, 다른 프로세스 `sched_setattr`, 펌웨어 교체 |
| `maxBatchReportLatency`를 0보다 크게 | 역효과 | 묶음을 일부러 만든다. 지금은 0이다(`LATENCY_KNOBS.md` 0장 3). |

---

## 4. 권장 순서 (센서 경로만)
1. **S2**(1분, 읽기): 인터럽트 CPU 배치. 같은 김에 센서 목록 덤프(S5의 앞부분)와 `isDynamicSensorDiscoverySupported()` 한 줄도 확인한다.
2. **S4 앞부분**(읽기): 무선 켬 `dumpsys sensorservice`로 활성 클라이언트와 등록 이력을 본다. `prior-art.md` 8번의 멈춤 시각 대조와 한 번에 한다.
3. **S3**: 무선 켬 5분 × 3회 Perfetto로 H1~H4를 판정한다. `prior-art.md` 2.4의 VDIS DirectChannel 동시 수신을 같이 돌리면 H4가 바로 갈린다.
4. 결과에 따라 갈린다.
   - H1이면 → S1에서 스핀 코어를 그 CPU와 떼어 놓는다. USB도 같이 멈출 수 있으니 비행기 모드 유지가 답이다.
   - H2이면 → S4 끄기 실험.
   - H3·H4이면 → 루트 없이는 못 고친다. S1(우회)이 답이다.
5. **S1**: 보드가 있으면 바로 한다. 하나로 (a) 우회와 (d) 측정을 같이 한다. 보드가 없으면 아무 FS 개발 보드로 먼저 한다.
6. S5, S6는 남는 시간에 한다.

비행 판단에 주는 영향(추정): 자세 제어를 폰에서 하는(CR-E3) 이상, **폰 IMU 단독 의존은 피하는 것이 맞다.** 비행기 모드에서도 30분 측정으로 40 ms가 0건이라는 확인이 아직 없다. S1처럼 보드 IMU를 USB로 같이 받아 두 IMU를 타임스탬프로 섞으면, 어느 한쪽이 멈춰도 다른 쪽으로 이어 간다.

## 5. 못 찾은 것
- 40 ms 근처 멈춤을 다룬 공개 버그·포럼 글(XDA, AOSP Issue Tracker, 삼성 커뮤니티). 삼성 커뮤니티에는 S24 게임 중 "자이로 불안정·저절로 움직임" 글이 있다. 다만 증상이 드리프트·흔들림이고, 상당수는 Snapdragon 모델(Ultra)이라 이번 멈춤과 연결할 근거가 없다.
  - [S24 Ultra 자이로 글](https://eu.community.samsung.com/t5/galaxy-s24-series/gyro-issue-on-galaxy-s24-ultra-during-gaming-unstable-and/td-p/10703775)
  - [S24 자이로 오류 글](https://r2.community.samsung.com/t5/Galaxy-S/Gyroscope-error/m-p/17473257)
- CHUB 펌웨어 동작(전송 주기, 묶음 규칙, 다른 문맥 알고리즘과의 스케줄링), 삼성 센서 HAL의 스레드 구조·우선순위·시간 제한. 둘 다 비공개다.
- Android(특히 S24)의 USB 인터럽트·bulk 수신 지연 실측 공개 수치. 리눅스 PC 사례(0.25~0.3 ms)만 있다.
  - [ODrive 포럼](https://discourse.odriverobotics.com/t/decreasing-latency/1463/29)
- user 빌드 shell이 `/proc/interrupts`를 읽을 수 있는지, Perfetto `irq/*` 이벤트가 S24 user 빌드에서 켜지는지(둘 다 S2·S3 첫 단계에서 확인).

## 6. 출처 목록
- S24(s5e9945) 커널 공개 소스 미러, 커밋 46da7d8: https://github.com/AhmetTheDev0725/android_kernel_samsung_s5e9945
  - drivers/staging/nanohub/chub.c, chub.h, chub_bootup.c, comms.c, main.c
  - drivers/sensorhub/vendor/shub_lsi.c, comm/shub_iio.c, comm/shub_comm.c, comm/misc/shub_batch.c, sensormanager/shub_sensor_manager.c, sensormanager/shub_sensor_type.h, sensor/sar_backoff_motion.c
  - drivers/usb/core/hcd.c, drivers/usb/host/xhci.c, include/linux/interrupt.h, kernel/softirq.c, kernel/irq/manage.c, include/uapi/linux/usbdevice_fs.h
- AOSP:
  - https://android.googlesource.com/platform/frameworks/native/+/refs/heads/main/services/sensorservice/SensorDevice.cpp
  - https://android.googlesource.com/platform/frameworks/native/+/refs/heads/main/services/sensorservice/SensorService.h
  - https://android.googlesource.com/platform/frameworks/native/+/refs/heads/main/services/sensorservice/SensorRegistrationInfo.h
  - https://source.android.com/docs/core/interaction/sensors/sensors-aidl-hal
  - https://source.android.com/docs/core/interaction/sensors/batching
  - https://android.googlesource.com/platform/hardware/libhardware/+/refs/heads/main/modules/sensors/dynamic_sensor/README.md
- Android API:
  - https://developer.android.com/reference/android/hardware/SensorManager
  - https://developer.android.com/reference/android/hardware/Sensor
  - https://developer.android.com/develop/connectivity/usb/host
  - https://developer.android.com/reference/android/hardware/usb/UsbDeviceConnection
- libusb Android: https://android.googlesource.com/platform/external/libusb/+/refs/heads/android14-release/android/README
- 커널:
  - https://docs.kernel.org/scheduler/sched-rt-group.html
  - https://lkml.iu.edu/hypermail/linux/kernel/1806.1/03652.html
- Perfetto:
  - https://perfetto.dev/docs/data-sources/android-log
  - https://perfetto.dev/docs/data-sources/cpu-scheduling
  - https://gitlab.cs.fau.de/Matombo/AndroidSystemSEPolicy/-/commit/b4b31f9d72ab5e16a9717e7c240ec3127037ccbb
- 센서 다중화: https://arxiv.org/abs/2110.06363
- ST USB: https://www.st.com/resource/ja/application_note/an4879-introduction-to-usb-hardware-and-pcb-guidelines-using-stm32-mcus-stmicroelectronics.pdf
- 입력 경로: https://learn.microsoft.com/dotnet/api/android.views.view.requestunbuffereddispatch
- 오디오:
  - https://developer.android.com/ndk/guides/audio/aaudio/aaudio
  - https://source.android.com/docs/core/audio/usb
- 커뮤니티:
  - https://eu.community.samsung.com/t5/galaxy-s24-series/gyro-issue-on-galaxy-s24-ultra-during-gaming-unstable-and/td-p/10703775
  - https://r2.community.samsung.com/t5/Galaxy-S/Gyroscope-error/m-p/17473257
  - https://discourse.odriverobotics.com/t/decreasing-latency/1463/29
