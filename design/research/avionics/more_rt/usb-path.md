# 폰 ↔ STM32 USB 경로 지연: 더 할 수 있는 것

작성 2026-10-14. 대상: Galaxy S24 SM-S921N (Exynos 2400, Android 16, 루트 없음) ↔ STM32H7 비행 보드(후보 Matek H743-WING V3).
먼저 읽은 것: LATENCY_OPTIMIZE(.md, _review), LATENCY_KNOBS, ANDROID_REALTIME, ANDROID_RT_API, ANDROID_RT_COMMUNITY, PHONE_FC_PROJECTS, PHONE_FC_SETUP.html, MCU_STM32, PHONE_STM32.
이미 한 것(센서 500 Hz, AAudio MMAP으로 SCHED_FIFO, cpu9 고정, 무선 끔 등)은 다시 제안하지 않는다.
**USB 왕복 지연은 아직 한 번도 재지 않았다.** 아래 효과 수치는 남의 측정값이거나 추정이다.

표기: 남은 문제 (a) 40 ms 상류 멈춤, (b) adb 전용 설정을 PC 없이 쓰기, (c) 발열, (d) 폰↔STM32 USB 지연, (e) OS 간섭·끊김.
가능성: 확인 = 문서·소스로 확인 / 추정 = 근거는 있으나 S24에서 안 해 봄 / 불가.

---

## 0. 먼저 알아야 할 사실 (출처 확인됨)

| 사실 | 근거 |
|---|---|
| Matek H743 계열 보드의 USB는 **OTG1 = PA11/PA12 = OTG_FS 핀** → **Full-Speed(12 Mb/s, 1 ms 프레임)** 만. ULPI PHY 없음. | ArduPilot hwdef: `PA11 OTG_FS_DM OTG1`, `PA12 OTG_FS_DP OTG1` — https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_HAL_ChibiOS/hwdef/MatekH743/hwdef.dat |
| STM32H743에서 High-Speed(480 Mb/s)는 외부 ULPI PHY가 있어야 함. 내장 PHY는 FS만. | ST 커뮤니티 답변 https://community.st.com/stm32-mcus-boards-and-hardware-tools-26/stm32h743-target-running-in-otg-hs1-mode-without-usb-phy-run-usb-serial-full-speed-thru-usb-otg-hs-xxxx-pins-83463 , ST AN4879 https://www.st.com/resource/en/application_note/an4879-introduction-to-usb-hardware-and-pcb-guidelines-using-stm32-mcus-stmicroelectronics.pdf |
| 내장 HS PHY가 있는 STM32: **STM32H7R/S** (H7R7 등). | https://st.com/content/st_com/en/campaigns/microcontrollers-with-high-speed-usb-phy-z11.html , https://www.radiolocman.com/datasheet/data.html?di=665751 |
| **Matek H743-WING V3 단종 표시(2026, 재고 소진 중)** — 보드 선택 다시 봐야 함. | https://www.flyingtech.co.uk/product/matek-h743-wing-v3-ardupilot-flight-controller/ |
| Android에는 순정 커널 tty(`/dev/ttyACM`)가 없음. 앱은 USB Host API(`UsbDeviceConnection`)로 bulk 끝점을 직접 읽음. `usb-serial-for-android`의 CDC 드라이버도 결국 bulkTransfer/UsbRequest. | https://discuss.ardupilot.org/t/companion-computer-out-of-an-android-phone/89633 , https://github.com/mik3y/usb-serial-for-android , https://developer.android.com/develop/connectivity/usb/host |
| 비동기 전송: `UsbRequest.queue()` + `requestWait()`. 한 끝점에 여러 요청을 동시에 걸어 둘 수 있음(libusbhost 다중 대기 요청). `requestWait(0)`은 바로 직전에 끝난 요청도 못 돌려줄 수 있음. | https://developer.android.com/reference/android/hardware/usb/UsbRequest , https://gerrit.omnirom.org/plugins/gitiles/android_system_core/+/e533c5f1005e8913f577d2aeac5a26f88f55a249%5E%21 , https://gerrit.omnirom.org/plugins/gitiles/android_system_core/+/3695285d5d743190ed88f982b0c531066e68b686%5E%21 |
| NDK에서 libusb를 루트 없이 쓰려면: Java에서 `openDevice()` → `getFileDescriptor()` → 네이티브 `libusb_wrap_sys_device()` (장치 목록 검색은 끔). README는 "앞으로도 된다는 보장 없음"이라고 경고. | https://android.googlesource.com/platform/external/libusb/+/refs/heads/android14-release/android/README |
| USB 권한: intent-filter(`USB_DEVICE_ATTACHED` + device_filter)로 앱이 열리면 자동 권한, 단 **"장치가 분리될 때까지"**. 분리 후 재연결되면 다시 묻는다. | https://developer.android.com/develop/connectivity/usb/host |
| usbfs 장치 파일을 열면 기본으로 **런타임 절전(autosuspend) 금지**. 바꾸려면 `USBDEVFS_ALLOW_SUSPEND` ioctl. (리눅스 5.2 커밋) | https://ayakael.net/forge/linux-uconsole/commit/7794f486ed0b , 커널 문서 https://kernel.org/doc/html/v6.6/driver-api/usb/power-management.html |
| USB 2.0 LPM(L1 링크 절전)은 장치가 BOS 서술자에 BESL을 밝히거나 하드와이어 포트일 때만 커널이 기본으로 켬. | https://git.evolution-x.org/anierin/msm-5.15/commit/890dae886721 |

### 공개된 측정 사례 (우리 기기 아님)

| 사례 | 수치 | 출처 |
|---|---|---|
| Android 폰 ↔ Teensy 3.5 (FS, CDC, `bulkTransfer`, 1바이트 왕복) | **최소 170~300 µs** (1 ms 프레임보다 짧음: 한가한 버스에서는 bulk가 한 프레임 안에 여러 번 폴링됨 — Paul Stoffregen 설명). 평균·최대는 안 적힘 | https://forum.pjrc.com/threads/low-usb-connection-latency-on-teensy-3-5.46702/ |
| 리눅스 cdc_acm tty (RPi3, Odroid-C2) ↔ FS CDC 장치, 1만 회 echo | 대부분 ms 이하이나 **최악 160~827 ms 튐**이 드물게 | https://archlinuxarm.org/forum/viewtopic.php?p=54834 |
| PX4 uXRCE-DDS: 노트북 + **USB-시리얼 변환기** vs RPi4 하드웨어 UART | 변환기 **RTT 최대 20 ms**, 하드웨어 UART 약 1.5 ms | https://discuss.px4.io/t/uxrce-dds-client-filled-up-to-93-1/35177 |
| PX4 개발자: "비행 중 USB 사용은 일반적으로 권장하지 않음" (이유 설명 없음) | — | https://discuss.px4.io/t/xrce-dds-ros-2-over-usb-between-cube-orange-and-jetson-orin-nx-raspberry-pi-4/47029 |
| FTDI 변환기 지연 타이머 기본 **16 ms** (1~255 ms 설정 가능) | 작은 패킷은 최대 16 ms 묶임 | https://www.ftdichip.com/Support/Knowledgebase/settingacustomdefaultlaten.htm , https://granitedevices.com/wiki/FTDI_Linux_USB_latency |

ArduPilot companion over USB, Android USB 오디오/MIDI 경로의 **왕복 지연 수치는 찾지 못했다**. Google WALT(Teensy 기반 지연 측정 도구, USB 시계 맞춤 알고리즘 포함)가 측정 방법 참고용으로 쓸 만하다: https://github.com/google/walt

---

## 1. 이전 결론을 뒤집거나 고쳐야 하는 것

1. **MCU_STM32.md의 "1순위 = UART + FTDI/CP210x 변환기"는 지연 면에서 불리하다.** FTDI는 기본 16 ms 지연 타이머가 있고(위 표), PX4 사례에서 변환기 경로 RTT가 20 ms까지 나왔다. **보드 USB(CDC) 직결을 기본**으로 하고, 변환기를 쓴다면 FTDI 지연 타이머를 1~2 ms로 설정해야 한다(PHONE_STM32.md의 "USB-C 직결 기본"과 일치).
2. **LATENCY_OPTIMIZE의 "40 ms 꼬리는 앱에서 막을 수 없다"는 폰 센서를 쓰는 한에서만 맞다.** 센서 허브를 아예 거치지 않는 길(아래 U1, 보드 IMU를 USB로 받기)이 있다. CR-E3(폰이 자세 추정·안정화)와도 어긋나지 않는다. 효과는 측정 전이라 추정이다.
3. **지금까지 모든 측정은 폰이 USB 장치(PC에 연결, 충전 중)였다.** 비행 때는 폰이 **USB 호스트**이고 VBUS를 공급하거나 받지 않는다. 커널 USB 경로·충전 IC·발열 조건이 다르므로 (a)(c) 결과를 호스트 모드에서 다시 재야 한다(LATENCY_OPTIMIZE_review 3.6의 지적을 USB 방향까지 넓힌 것).
4. **보드 후보 Matek H743-WING V3가 2026 단종 표시.** 대체 보드(H7A3 Wing, TBS Lucid H7 Wing, Kakute H743-Wing)도 USB는 FS로 보인다(추정 — ULPI 칩 언급 없음, 각 hwdef 확인 필요).

---

## 2. 후보 방법

### U1. 보드 IMU 값을 USB로 폰에 보내 자세 추정에 쓰기 (센서 허브 우회) — **상위 1**
- 고치는 것: (a), 일부 (d)
- 원리: 40 ms 멈춤은 센서 허브 → HAL → SensorService 쪽에서 생겼다(측정). 보드의 ICM-42688P(SPI, 1~8 kHz)를 STM32가 읽어 **STM32 시각표 + 일련번호**를 붙여 USB bulk로 폰에 보내면, 폰 센서 경로를 거치지 않는다. 폰 센서는 예비·비교용으로 남긴다.
- 루트: 불필요
- 가능성: 추정 (USB 수신 경로가 같은 40 ms 멈춤을 겪는지는 모름. usbfs 경로는 센서 허브와 다른 코드이나, 같은 원인이 CPU·인터럽트 쪽이면 같이 멈출 수 있음)
- 예상 효과: 40 ms 멈춤이 센서 허브 고유라면 사라짐(추정). 지연 = IMU 읽기 + USB 1회(공개 사례 0.2~1 ms대, 추정)
- 비용·위험: STM32 펌웨어에 IMU 드라이버·패킷 송신 추가(어차피 STM32 실패 대응에 IMU 필요). 폰 쪽 단일 실패점이 USB 케이블로 옮겨 감 → U9·U10 필수
- 실험: STM32(또는 아무 FS CDC 보드)에서 1 kHz로 `seq+timestamp` 64바이트 패킷 송신 → 폰 앱이 도착 간격과 폰 센서 간격을 **같은 시계로 동시에** 기록, 무선 켬/끔 각 30분. 40 ms 멈춤이 폰 센서에만 나오는지 본다.
- 출처: https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_HAL_ChibiOS/hwdef/MatekH743/hwdef.dat (IMU·USB 배치), https://forum.pjrc.com/threads/low-usb-connection-latency-on-teensy-3-5.46702/

### U2. USB 입출력을 이미 SCHED_FIFO인 제어 스레드 안에서 비차단으로 처리 — **상위 2**
- 고치는 것: (d), (e)
- 원리: SCHED_FIFO는 AAudio 콜백 스레드에만 있다. USB를 별도 Java 스레드(`SerialInputOutputManager` 등, 보통 우선순위)로 읽으면 그 스레드가 밀릴 때 지연이 생긴다(추정). NDK에서 `getFileDescriptor()` → `libusb_wrap_sys_device()` 후, 수신(IN) URB를 **여러 개 미리 걸어 두고**(항상 대기 중), 제어 루프가 매 주기 `libusb_handle_events_timeout(…, 0)`(또는 `USBDEVFS_REAPURBNDELAY`)로 비차단 수거, 출력 패킷도 같은 루프에서 제출한다.
- 루트: 불필요 (libusb README의 비루트 방법)
- 가능성: 추정 (libusb README가 Android 지원을 명시하지만 "앞으로 보장 없음")
- 예상 효과: 스레드 깨우기·전환 1회 이상 제거. 크기 미측정(추정 수십 µs~수 ms 꼬리 감소)
- 비용·위험: NDK 코드 늘어남. 비차단 수거를 잊으면 IN 요청 고갈 → 장치 쪽 NAK 누적
- 실험: 같은 echo 시험을 (1) `usb-serial-for-android` 기본, (2) Java `UsbRequest` 다중 대기, (3) FIFO 루프 안 libusb 비차단 세 가지로 각 10만 회, p50/p99/최대 비교.
- 출처: https://android.googlesource.com/platform/external/libusb/+/refs/heads/android14-release/android/README , https://developer.android.com/reference/android/hardware/usb/UsbRequest , https://gerrit.omnirom.org/plugins/gitiles/android_system_core/+/3695285d5d743190ed88f982b0c531066e68b686%5E%21

### U3. CDC ACM 그대로 쓰되 패킷 규칙을 지킨다 (벤더 bulk로 바꾸지 않음)
- 고치는 것: (d)
- 원리: Android에서는 CDC도 커널 드라이버 없이 bulk 끝점을 직접 읽으므로 **CDC와 벤더 bulk의 전송 지연은 같다**(추정, 둘 다 같은 bulk 전송). CDC는 PC에서도 바로 열려 디버깅이 쉽다. 지연을 줄이는 것은 클래스가 아니라 패킷 규칙이다: 한 메시지 ≤ 64바이트(FS 최대 패킷 1개, 짧은 패킷이라 전송이 즉시 끝남), 64의 배수가 되면 ZLP 필요, STM32는 IN 끝점을 데이터 생기자마자 장전, 여러 메시지 묶음 금지.
- 루트: 불필요 / 가능성: 확인(API 수준), 효과는 추정
- 예상 효과: 64바이트 경계·ZLP 대기로 생기는 프레임 단위 지연 회피(추정)
- 비용·위험: 없음. 64바이트 안에 IMU+모터 명령+CRC가 들어가게 설계
- 실험: 패킷 63/64/65바이트 각각 RTT 비교 (64에서 ZLP 없으면 멈춤이 보일 것).
- 출처: https://github.com/jrahlf/stm32_usb_cdc_improved_if (ZLP·지연 맞교환 언급), https://community.st.com/stm32-mcus-products-25/usb-cdc-data-loss-122055 (장치는 호스트가 폴링할 때만 보냄)

### U4. 인터럽트 전송 끝점 (bInterval = 1)
- 고치는 것: (d)의 꼬리
- 원리: FS 인터럽트 끝점은 매 1 ms 프레임마다 폴링이 **보장**되고, bulk는 남는 대역에서 라운드로빈이라 한가하면 더 빠르고(170~300 µs 사례) 붐비면 늦다. 버스에 우리 장치 하나뿐이면 bulk가 유리(추정). bulk 꼬리가 나쁘게 나오면 인터럽트로 바꿔 상한을 1 ms 단위로 묶는다.
- 루트: 불필요 (Android `UsbRequest`는 인터럽트 끝점 지원)
- 가능성: 추정
- 예상 효과: 평균은 bulk보다 나쁠 수 있음(최대 1 ms 대기), 꼬리 상한은 좋아질 수 있음(추정)
- 비용·위험: STM32에 커스텀 서술자(벤더 클래스 또는 HID). HID로 하면 Android 커널 HID 드라이버가 먼저 잡음 → `claimInterface(force=true)` 필요
- 실험: U2 시험에 인터럽트 끝점 버전을 추가해 p99/최대 비교. bulk가 충분하면 하지 않는다.
- 출처: https://forum.pjrc.com/threads/low-usb-connection-latency-on-teensy-3-5.46702/ , https://developer.android.com/reference/android/hardware/usb/UsbDeviceConnection

### U5. High-Speed(480 Mb/s, 125 µs 마이크로프레임)
- 고치는 것: (d) (작게)
- 원리: HS는 폴링 단위가 1/8. 하지만 우리 패킷은 64바이트 이하이고, FS bulk도 한가하면 한 프레임에 여러 번 폴링된다.
- 루트: 불필요. **하드웨어 변경 필요**: H743 보드에 ULPI PHY(예: USB3320) 추가, 또는 내장 HS PHY인 STM32H7R/S 보드
- 가능성: 시판 비행 보드로는 사실상 불가(추정 — H7 윙 보드들이 모두 OTG_FS 핀 사용으로 보임)
- 예상 효과: 최대 1 ms → 0.125 ms 단위, 실제 이득은 bulk 기준 1 ms 미만(추정). 40 ms 문제와 비교하면 작다
- 비용·위험: 자작 보드, 펌웨어 포팅. 비추천
- 실험: 하지 않음. U2 결과 p99가 2 ms를 넘을 때만 다시 검토.
- 출처: 0절 표의 hwdef·ST 자료, https://st.com/content/st_com/en/campaigns/microcontrollers-with-high-speed-usb-phy-z11.html

### U6. USB 절전 끄기: 장치 쪽 LPM 광고 끄기 + fd 계속 열어 두기
- 고치는 것: (d)의 드문 큰 지연, (e)
- 원리: (1) usbfs 장치 파일이 열려 있으면 커널이 런타임 절전을 금지(기본). 앱이 비행 내내 fd를 닫지 않으면 된다. (2) USB 2.0 LPM(L1)은 장치가 BOS로 BESL을 밝힐 때만 켜지므로, STM32 펌웨어에서 **LPM 끄기**(`bcdUSB = 0x0200`, ST HAL `USBD_LPM_ENABLED 0`) — 링크가 L1에 들어갔다 깨는 시간을 없앤다. 폰 쪽 `autosuspend_delay_ms`는 루트 없이 못 바꾸지만 (1)로 필요 없다.
- 루트: 불필요
- 가능성: (1) 확인(커널 소스), S24 커널이 5.2 이후라 적용(추정 — S24는 Android 14 출시, GKI 6.1 계열로 추정). (2) 장치 쪽이라 확인
- 예상 효과: 절전 진입·복귀 지연(수 ms급, 추정) 제거
- 비용·위험: 폰 배터리 아주 조금 더 씀
- 실험: STM32가 2 s 동안 아무것도 안 보낸 뒤 1패킷 보내는 시험으로 첫 패킷 지연 측정(절전 있으면 커짐). `lsusb -v`(PC)로 BOS 서술자에 LPM 없음 확인.
- 출처: https://ayakael.net/forge/linux-uconsole/commit/7794f486ed0b , https://kernel.org/doc/html/v6.6/driver-api/usb/power-management.html , https://git.evolution-x.org/anierin/msm-5.15/commit/890dae886721

### U7. USB 디버깅 켜짐·adb의 영향 정리
- 고치는 것: (b), (e)
- 원리: STM32를 꽂으면 폰은 **호스트**가 되어 USB adb(장치 기능)는 그 포트에서 동작하지 않는다. 무선 adb는 Wi-Fi가 필요해 비행 중엔 끔. 따라서 "USB 디버깅 켜짐" 설정 자체가 USB 지연에 주는 영향은 없다고 본다(추정). 영향이 있는 것은 **측정 조건**: 지금까지 측정은 폰=장치·충전 중이었다.
- 루트: 불필요 / 가능성: 추정
- 예상 효과: 없음(설정은 켜 둬도 됨). 대신 adb로 넣은 설정(Fixed Performance 등)이 **PC를 뽑고 STM32를 꽂은 뒤에도 유지되는지**는 따로 확인해야 함 — (b)의 핵심 확인 항목
- 비용·위험: 비행 중 adb 로그를 못 받음 → 앱이 파일로 기록
- 실험: adb로 설정 → PC 분리 → STM32 꽂고 30분 측정(앱이 파일에 기록, 설정 상태도 주기적으로 읽어 기록) → PC 재연결 후 파일 수거.
- 출처: https://developer.android.com/develop/connectivity/usb/host , https://source.android.com/docs/core/interaction/accessories/aoa2 (폰이 장치일 때만 adb·accessory 동작)

### U8. VBUS·전원 정리 (발열·역류)
- 고치는 것: (c), (e)
- 원리: 폰이 호스트면 VBUS 5 V를 **폰 배터리에서** 내보낸다. 보드는 이미 기체 배터리로 켜져 있으므로 폰 전력이 보드로 새면 폰 배터리 소모·발열(추정). ArduPilot 문서상 Matek 보드는 USB만으로 일부 핀(4.5 V GPS 핀)에 전원이 간다 → USB VBUS가 보드 일부를 먹인다(확인). 대책 후보: (1) STM32 펌웨어에서 VBUS 감지 끄기 + 케이블에서 VBUS 선만 끊기(CC 선은 남겨야 폰이 호스트로 동작, 추정), (2) PD 통과형 USB-C 허브로 기체 BEC에서 폰을 충전하며 OTG(충전은 발열을 늘림, S24 지원 여부 미확인).
- 루트: 불필요 / 가능성: (1) 추정, (2) 추정(미확인)
- 예상 효과: (1) 폰 VBUS 공급 전력(보드 USB 부하만큼, 미측정) 절약 → 발열 소폭 감소(추정)
- 비용·위험: (1) VBUS가 없으면 보드가 연결을 못 알아챌 수 있음 → VBUS 감지 끄기 필수. (2) 허브는 커넥터 하나 더 = 빠짐 위험 증가
- 실험: USB 전류계를 폰–보드 사이에 끼워 비행 상태(보드 배터리 전원)에서 폰이 내보내는 전류 측정. 0에 가까우면 이 항목은 버림.
- 출처: https://ardupilot.org/plane/docs/common-matekh743-wing.html , PHONE_STM32.md의 [확인 필요] 항목

### U9. 끊김·재열거 대비 (권한 대화상자 함정) — **상위 3**
- 고치는 것: (e)
- 원리: Android 문서상 intent-filter 자동 권한은 "장치가 분리될 때까지". 진동으로 순간 끊겼다 다시 붙으면 **권한 대화상자가 다시 뜰 수 있고, 비행 중에는 누를 사람이 없다**. 또 STM32가 리셋(브라운아웃)돼도 재열거된다. 대책: `USB_DEVICE_ATTACHED` intent-filter + device_filter(VID/PID 고정) + 대화상자에서 "기본으로 사용" 선택을 지상에서 미리 해 둠 → 재연결 시 자동 권한(추정), 앱은 `USB_DEVICE_DETACHED`/`ATTACHED`를 받아 fd를 다시 열고 IN 요청을 다시 건다. STM32는 링크 끊김 N ms 이상이면 자체 실패 대응(이미 계획).
- 루트: 불필요 / 가능성: 추정 (재연결 시 대화상자 없이 되는지 S24에서 확인해야 함)
- 예상 효과: 순간 끊김 → 수백 ms 안에 복구(추정, 재열거 시간 미측정)
- 비용·위험: 재열거 동안 폰 제어 불가 → STM32 실패 대응이 받아야 함
- 실험: 비행 모드 앱 실행 중 케이블을 0.2 s 뽑았다 꽂기 20회, 화면 손대지 않고 복구되는지·복구 시간 기록. STM32 리셋 버튼으로도 같은 시험.
- 출처: https://developer.android.com/develop/connectivity/usb/host

### U10. 케이블 고정
- 고치는 것: (e)
- 원리: USB-IF에 **USB Type-C Locking Connector Specification**(M2 나사, 1나사/2나사형)이 있다. 그러나 **폰의 USB-C 단자에는 나사 구멍이 없어** 폰 쪽은 나사 고정 불가. 보드 쪽만 나사형 패널 커넥터를 쓸 수 있다. 폰 쪽은 (1) 직각 플러그의 몸통(오버몰드)을 홀스터 3D 프린트 부품이 눌러 잡게 하고, (2) 케이블을 홀스터에 묶어 당김이 단자에 안 가게 한다(PHONE_STM32.md 방식 강화). 보드 쪽은 Matek의 USB 연장 보드 대신 보드의 USB 핀에 **잠금형 커넥터(JST-GH 등) 직결**도 후보([확인 필요]: Matek V3 연장 보드 연결 커넥터 종류).
- 루트: 불필요 / 가능성: 보드 쪽 확인, 폰 쪽 잡기는 추정
- 예상 효과: 빠짐 위험 감소(추정, 측정 불가)
- 비용·위험: 나사형 케이블은 상용품 길이·각도 선택 폭 좁음
- 실험: 홀스터 시제품에 꽂은 상태로 손으로 흔들기·떨어뜨리기, 연결 유지를 앱 로그로 확인.
- 출처: https://usb.org/taxonomy/term/40?page=1 , https://displaydaily.com/usb-type-c-locking-connector-standard-approved-by-usb-if/ , https://newnex.com/usb-c-panel-mount-cable.php

### U11. UART + USB-시리얼 변환기 (FTDI/CP210x/CH34x)
- 고치는 것: (d) — 오히려 악화 위험
- 원리·근거: FTDI 지연 타이머 기본 16 ms, PX4 변환기 경로 RTT 20 ms 사례. 칩마다 읽기 동작도 다름(CP210x는 데이터 올 때까지 대기, FTDI는 즉시 반환).
- 판단: 대안으로만. 쓰게 되면 FTDI 지연 타이머 1 ms 설정 필수, CP210x/CH34x는 별도 측정.
- 출처: https://www.ftdichip.com/Support/Knowledgebase/settingacustomdefaultlaten.htm , https://discuss.px4.io/t/uxrce-dds-client-filled-up-to-93-1/35177 , https://platform-test.sunet.se/mifr/subsurface/commit/b15b9c6cd0e8d83ec12a868c10cf184217f51309

### U12. Android Open Accessory (폰 = 장치, STM32 = 호스트) — 비추천
- 원리: 역할을 바꾸면 STM32가 폴링 시점을 정하고 기체 전원으로 폰을 충전할 수 있다. AOA v1/v2는 공식 문서에 아직 있음.
- 문제: STM32에 USB 호스트 스택 + VBUS 공급 + USB-C CC Rp 회로 필요(시판 윙 보드 USB-C 연장 보드는 장치용으로 보임, 추정). 충전 → 발열(c) 악화. 지연 이득은 근거 없음.
- 루트: 불필요 / 가능성: 추정 / 판단: 하지 않음.
- 출처: https://source.android.com/docs/core/interaction/accessories/aoa2

### U13. xHCI 인터럽트 모아 보내기(IMOD)
- 리눅스 xHCI 기본 모아 보내기 간격 40 µs. 루트 없이 못 바꾸고, 1 ms 프레임에 비해 작다 → 무시(추정).
- 출처: https://lkml.iu.edu/hypermail/linux/kernel/2410.1/05762.html , https://patchwork.kernel.org/comment/21220957

---

## 3. 측정 방법 (모든 U 실험 공통)

- 패킷: `seq(4) + t_stm32_us(8) + t_phone_echo(8) + payload + CRC` ≤ 63바이트.
- 왕복 지연 = 폰 `CLOCK_MONOTONIC` 송신→수신. 편도는 STM32 시각과 최소 RTT 필터로 시계를 맞춰 추정(WALT의 USB 시계 맞춤 방식 참고: https://github.com/google/walt).
- 보조: STM32 GPIO를 수신 순간 토글 + 오실로스코프/로직 분석기로 STM32 쪽 처리 시간 분리.
- 조건: 폰 = 호스트, PC 없음, 비행기 모드, Fixed Performance 유지 여부 기록, 화면 켬, 30분 이상. 결과는 앱이 파일로 저장(adb 스트리밍 금지 — LATENCY_KNOBS 규칙과 같음).
- 보드 구입 전에도 할 수 있다: 아무 STM32 FS 보드(예: Nucleo-H743ZI의 USB, 또는 Black Pill)로 U1~U4·U6·U9 시험 가능(추정 — 같은 OTG_FS 계열).

## 4. 상위 후보 요약

1. **U1 보드 IMU를 USB로 받아 센서 허브 우회** — (a) 40 ms 멈춤을 피할 수 있는 유일한 비루트 길(추정). 1 kHz 송신 + 동시 기록 실험으로 바로 판정 가능.
2. **U2 FIFO 제어 루프 안에서 libusb(fd 감싸기) 비차단 입출력 + IN 요청 여러 개 미리 걸기** — (d) 꼬리 축소(추정).
3. **U9 재연결 자동 복구(intent-filter 기본 앱 + DETACHED/ATTACHED 처리)** — (e) 순간 끊김 시 권한 대화상자로 영구 단절되는 함정 차단.
4. U3·U6 (64바이트 이하 단일 패킷, ZLP, STM32 LPM 끄기, fd 계속 열기) — 비용 거의 0, 바로 적용.
5. 이전 결론 수정: UART+FTDI 1순위 → **보드 CDC 직결 기본**(U11), 모든 지연·발열 측정을 **폰=호스트 조건에서 다시**, Matek V3 단종에 따른 보드 재선정.

FS→HS(U5), AOA(U12), IMOD(U13)는 이득이 작거나 하드웨어 변경이 커서 하지 않는다.
루트·부트로더 해제가 필요한 후보는 이 각도에서 없다(폰 쪽 `autosuspend_delay_ms`·xHCI IMOD 직접 변경만 루트 필요, 둘 다 불필요하다고 판단).
