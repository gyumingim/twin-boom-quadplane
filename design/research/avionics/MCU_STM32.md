# 폰 + 실시간 MCU — STM32 계열 평가 (ESP32와 비교용)

작성 2026-10-13 · 역할: 조사 담당 (STM32 쪽) · 기준 기체: 2.05 m 트윈붐 VTOL 쿼드플레인, 9.25 kg, 6S
필요 실시간 출력 11 = 리프트 4 (T-MOTOR MN501-S ESC, DShot/PWM 400 Hz) + 푸셔 1 + 조종면 서보 6 (보조익 2, 승강타 2, 방향타 2).
표시: **(공식)** = 제조사·공식 문서 값, **(추정)** = 측정 안 된 판단, **[확인 필요]** = 사용자 답 또는 실물 확인 필요.
이전 조사: `design/research/avionics/PHONE_STM32.md` (역할 나눔: 폰 = 항법·임무·LTE, MCU = 자세 안정·혼합·출력·실패 대응).

---

## 0. 결론

| 항목 | 결론 |
|---|---|
| ESP32 vs STM32 | **STM32 (H743급)**. 이유: 산 그대로 비행 가능한 보드(IMU 2개·기압계·서보 BEC·전류 센서·출력 13~14)가 여러 회사에서 나오고, ArduPilot·PX4·INAV가 **공식 지원**하는 MCU다. ESP32용 ArduPilot은 공식 문서에 "experimental", "OEM 보드 없음"이라고 적혀 있다 |
| 계열 | **STM32H743** (480 MHz, 플래시 2 MB). F405는 플래시 1 MB라 ArduPilot 기능이 잘리고 Lua 스크립트를 못 쓴다 → 비권장 |
| 보드 1순위 | **TBS Lucid H7 Wing** — H743, IMU 2개, 출력 13 (1~10 양방향 DShot), 입력 3~12S, 서보 BEC 8 A, 54×36×13 mm, 약 $89 |
| 보드 2순위 | **Holybro Kakute H743-Wing** — H743, IMU 1개, 출력 14 (1~8 양방향 DShot), 서보 BEC 6 A, 45×30×13.5 mm, 28 g, $72.99, PX4 제조사 지원도 있음 |
| 이전 권장 Matek H743-WING V3 | 영국·미국 판매점에 **"Discontinued (2026)"** 표시 → 재고가 있으면 써도 되지만 새로 기준으로 삼지 않는다 |
| 펌웨어 | **1단계 = ArduPilot Plane (QuadPlane) 그대로 + 폰은 MAVLink 동반 컴퓨터**. 자작 FreeRTOS 펌웨어는 2단계 선택(같은 보드 재사용 가능) |
| 폰 연결 | 1순위 **UART + USB-시리얼 변환기(FTDI/CP210x)** 또는 보드 USB 직결(SERIAL0 = MAVLink2). 둘 다 `usb-serial-for-android`로 읽음. 무선(BLE/Wi-Fi)은 비권장 |
| 개발용 보드 | 벤치 실험만: NUCLEO-H723ZG (약 £27). NUCLEO-H743ZI2는 단종·품절 다수 |

---

## 1. 실시간성 · 지터

| 사실 | 출처 |
|---|---|
| Cortex-M7 인터럽트 지연 약 10~12 사이클(최선 조건, NXP AN12078 인용). 400 MHz에서 약 30 ns | https://eevblog.com/forum/microcontrollers/how-are-interrupts-handlers-implemented/25 , https://cn.nxp.com/docs/en/application-note/AN12078.pdf |
| 단, 코드·스택이 플래시·일반 SRAM에 있으면 지연이 커지고 흔들린다 (STM32H7에서 38 → 67 ns 무작위 증가 보고, ITCM으로 옮기면 해결) | https://zff.dev/niconiconi/stm32h7-exti-latency , https://community.st.com/stm32-mcus-products-25/interrupt-curiosity-stm32g491-154481 |
| ArduPilot QuadPlane 기본 루프 `SCHED_LOOP_RATE` = **300 Hz**. 1 kg 미만 아주 작은 기체만 400 Hz가 도움이 되고, 무거운 기체는 관성 때문에 높여도 이득이 없다 (공식) | https://ardupilot.org/plane/docs/quadplane-parameters.html |
| ESP32: Wi-Fi 드라이버 태스크 우선순위 23, 기본으로 Core 0 고정. 블루투스 컨트롤러는 "가장 높은 우선순위 중 하나"여야 함. 실시간 인터럽트는 Wi-Fi/BT가 없는 코어에 두라고 권장 (공식) | https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-guides/performance/speed.html |

판단
- 9.25 kg 기체에서 자세 루프는 300~400 Hz면 충분하다 (ArduPilot 공식 근거). 1 kHz 이상은 이 기체에 필요 없다 → 두 MCU 모두 연산 속도는 충분하다 (추정).
- 차이는 **지터의 원인**에 있다. STM32 비행 보드에는 무선 스택이 없어 루프를 흔드는 큰 태스크가 없다. ESP32는 Wi-Fi/BLE를 켜면 높은 우선순위 태스크가 한 코어를 차지하므로, 비행 루프를 다른 코어에 고정하는 설계가 필요하다 (Espressif 권고에서 추정). 폰과의 연결을 유선으로 하면 ESP32의 무선 장점이 쓰이지 않는다 (추정).

## 2. 출력 (PWM / DShot 11채널 이상)

| 보드 | 출력 | 타이머 묶음 (묶음 안은 같은 주기·프로토콜) | 양방향 DShot | 출처 |
|---|---|---|---|---|
| TBS Lucid H7 Wing | 13 (13 = LED 포함) | 1-2, 3-4, 5-6, 7-10, 11-12, 13 | 1~10 | https://ardupilot.org/plane/docs/common-tbs-lucid-h7-wing.html |
| Holybro Kakute H743-Wing | 14 (DShot은 1~10) | 1-4, 5-6, 7-8, 9-10, 11-13, 14 | 1~8 | https://ardupilot.org/plane/docs/common-kakuteh7wing.html |
| Matek H743-WING V3 | 13 | 1-2, 3-6, 7-10, 11-12, 13 | 1~8 (bdshot 전용 펌웨어, 이때 9~12는 DShot 불가) | https://ardupilot.org/plane/docs/common-matekh743-wing.html |
| SpeedyBee F405 WING | 12 (12 = LED 기본) | 1-2, 3-4, 5-7, 8-10, 11-12 | 문서에 언급 없음 | https://ardupilot.org/copter/docs/common-speedybeef405wing.html |
| Pixhawk 6C | 16 (FMU 8 + IO 8) | — | 페이지에 언급 없음 [확인 필요] | https://docs.px4.io/main/en/flight_controller/pixhawk6c.html |

- 양방향 DShot은 BLHeli32/AM32 ESC에서만 된다. 같은 타이머 묶음 출력은 설정이 같아야 한다. 양방향 DShot은 DMA 채널을 공유하지 않는다 (공식). https://ardupilot.org/copter/docs/common-dshot-escs.html
- **배정 예 (Lucid H7 Wing)**: 리프트 4 = 1-2·3-4 (DShot, 양방향 → RPM 노치 필터), 푸셔 = 5 (6 여유), 서보 6 = 7-10 + 11-12 (50 Hz PWM). 11개 + 여유 1 (+ LED 1).
- **배정 예 (Kakute H743-Wing)**: 리프트 4 = 1-4, 푸셔 = 5 (6 여유), 서보 6 = 7-8, 9-10, 11-12. 13·14 여유.
- [확인 필요] MN501-S와 함께 살 리프트 ESC가 BLHeli32/AM32(양방향 DShot 가능)인지, 아니면 PWM 400 Hz 전용인지. PWM 전용이면 RPM 텔레메트리는 없다.

## 3. 센서 · 보드 생태계 (사서 바로 쓰기)

| 보드 | MCU | IMU | 기압 | 전원 입력 | BEC | 크기·무게 | 출처 |
|---|---|---|---|---|---|---|---|
| **TBS Lucid H7 Wing** | H743VIH6 | **ICM42688 ×2** | DPS310 | 8~50.4 V (3~12S) | 서보 8 A(피크 10 A, 5/6/8.4 V), 5 V 3 A, 9/12 V 5 A | 54×36×13 mm, 무게 미기재 [확인 필요] | https://ardupilot.org/plane/docs/common-tbs-lucid-h7-wing.html |
| **Holybro Kakute H743-Wing** | H743 | ICM42688 또는 LSM6DSV (1개) | BMP280 | 3~8S (판매 페이지) | 서보 6 A(피크 8 A, 6/7.2 V), 5 V 2 A, 9/12 V 2 A | 45×30×13.5 mm, 28 g | https://ardupilot.org/plane/docs/common-kakuteh7wing.html , https://holybro.com/products/kakute-h743-wing |
| Matek H743-WING V3 | H743VIT6 | MPU6000 + ICM20602 | DPS310 | 9~36 V | 서보 8 A, 5 V 2 A, 9/12 V 2 A | 54×36×13 mm, 30 g (이전 조사) | https://ardupilot.org/plane/docs/common-matekh743-wing.html |
| Pixhawk 6C | H743 + IO F103 | ICM-42688-P + BMI055 (온도 제어) | MS5611 | 별도 전원 모듈 | 없음 (외부 BEC 필요) | 84.8×44×12.4 mm, 59.3 g | https://docs.px4.io/main/en/flight_controller/pixhawk6c.html |
| SpeedyBee F405 WING | F405 168 MHz | ICM-42688P | SPL06 | 2~6S | 서보 4.5 A | 52×32×19 mm, 35 g | https://ardupilot.org/copter/docs/common-speedybeef405wing.html |
| NUCLEO-H743ZI2 / H723ZG | H743 / H723 | 없음 | 없음 | USB | 없음 | 큼 | https://anglia-live.com/product/1845944001/NUCLEO-H723ZG/STMICROELECTRONICS |

- 윙용 H7 보드는 IMU·기압계·전류 센서·서보 BEC·수신기/GPS UART가 한 판에 있다 → 6S 직결, 서보 6개 전원 해결.
- Pixhawk 6C는 센서 품질이 좋지만 서보 BEC가 없어 별도 BEC·전원 모듈이 필요하고 무겁다(59 g + 모듈).
- 개발 보드(Nucleo)는 IMU·기압·BEC·커넥터를 직접 붙여야 하므로 비행용으로는 비권장 (이전 조사와 같음).
- ESP32 쪽: ArduPilot 공식 문서 "No OEM has produced an ArduPilot compatible autopilot based on the ESP32", "sensors be attached to an ESP32 board or making a custom PCB" (공식). https://ardupilot.org/dev/docs/esp32-autopilot.html

## 4. 펌웨어 생태계

| 펌웨어 | STM32 지원 | VTOL 쿼드플레인 | 성숙도 | 출처 |
|---|---|---|---|---|
| **ArduPilot Plane** | 공식 포팅 대상: F405, F427, F745, F765, F777, **H743**, H757 (ChibiOS RTOS). 플래시 최소 1 MB | `Q_ENABLE=1`로 QuadPlane. 전환·Q 모드·**Q_ASSIST**(저속에서 리프트 모터가 자세·양력 보조), 실패 대응 | 가장 성숙 (추정: 상용 VTOL·커뮤니티 사용량) | https://ardupilot.org/dev/docs/porting.html , https://ardupilot.org/plane/docs/quadplane-overview.html , https://ardupilot.org/plane/docs/assisted_fixed_wing_flight.html |
| **PX4** | Pixhawk 표준(FMUv6C/6X, H743) 중심. Kakute H743-Wing은 "manufacturer supported", v1.16부터 사전 빌드 | Standard VTOL(쿼드플레인)·틸트로터·테일시터. Quad-chute(고정익 실패 → 멀티콥터로 복귀) | 성숙, 단 Matek 보드 공식 지원은 확인 못 함 | https://docs.px4.io/main/en/frames_vtol/ , https://docs.px4.io/main/en/flight_controller/kakuteh7-wing.html , https://docs.px4.io/main/en/config/failsafe/index.html , https://discuss.px4.io/t/list-of-px4-supported-fc-hardware/24901 |
| INAV | F4/F7/H7 | 믹서 프로필 2개 전환으로 VTOL. 공식 문서 "flyable state, but it hasn't undergone extensive testing yet", 자동 전환은 "least tested" | 실험 단계 | https://github.com/iNavFlight/inav/blob/master/docs/VTOL.md |
| Betaflight | F4/F7/H7 | 2025.12에 고정익 기능 추가, VTOL 언급 없음 | VTOL 부적합 (추정) | https://betaflight.com/docs/wiki/release/Betaflight-2025-12-Release-Notes |
| 자작 FreeRTOS/ChibiOS | 모든 STM32 | 직접 작성 (자세 추정·혼합·전환·실패 대응 전부) | 0부터 시작, 시험 부담 큼 (추정) | — |

- F405 보드: "Due to flash memory limitations, this board does not include all ArduPilot features" (공식). Lua 스크립트는 플래시 2 MB 이상 필요, "not available in F4 based autopilots" (공식). → **H7 계열을 써야 폰 감시용 Lua 스크립트 등 확장이 가능**.
  https://ardupilot.org/plane/docs/common-limited-firmware.html , https://ardupilot.org/dev/docs/common-lua-scripts.html
- ESP32: ArduPilot ESP32 포트는 "experimental", 대상은 클래식 ESP32, S3는 진행 중, 런타임은 FreeRTOS(ChibiOS 아님) (공식·포럼). https://ardupilot.org/dev/docs/esp32-autopilot.html , https://forum.chibios.org/viewtopic.php?p=34242

## 5. 폰 연결 (동반 컴퓨터 표준 방법)

| 방법 | 사실 | 출처 |
|---|---|---|
| MAVLink 동반 컴퓨터 | ArduPilot: 동반 컴퓨터는 MAVLink로 통신하고 자동조종기의 모든 MAVLink 데이터(GPS 포함)를 받는다. 도구: DroneKit, MAVSDK, pymavlink | https://ardupilot.org/dev/docs/companion-computers.html |
| PX4 | 직렬 또는 이더넷 (이더넷 권장), MAVLink 또는 uXRCE-DDS(ROS 2). MAVSDK가 배우기 쉬움 | https://docs.px4.io/main/en/companion_computer/ |
| 보드 USB | 윙 H7 보드의 USB = SERIAL0, MAVLink2 (공식, Lucid 예) | https://ardupilot.org/plane/docs/common-tbs-lucid-h7-wing.html |
| Android USB 라이브러리 | `usb-serial-for-android`: 루트 없이 USB 호스트로 CDC·FTDI·CP210x 읽기/쓰기 | https://github.com/mik3y/usb-serial-for-android |
| **MAVSDK-Java (Android)** | `mavsdk_server`를 Android 라이브러리(aar)로 배포, 배경 스레드에서 실행, x86 에뮬레이터 불가(ARM만). MAVSDK = Dronecode(PX4 쪽) 프로젝트, Android 지원, "Used in production" | https://github.com/mavlink/MAVSDK-Java , https://mavsdk.mavlink.io/main/en/index.html |
| DroneKit-Android | 공식 폐기 공지는 없으나 유지 중단(포럼, Tower는 2016년경부터 방치) → 새 개발에 비권장 | https://discuss.ardupilot.org/t/tower-droidplanner-revived-builds-and-runs-on-modern-android-again/145338 , https://discuss.ardupilot.org/t/is-tower-development-dead/28592 |
| QGroundControl Android | 있음. 단 OTG로 FC 직결 시 "No Ports Available" 등 포트 인식 실패 사례 다수, 텔레메트리 무선기는 잘 됨 → "hit or miss" | https://discuss.ardupilot.org/t/qgc-now-reads-and-writes-mission-files-on-android-12-direct-usb-connection-still-doesnt-recognize-serial-port/85544 , https://discuss.px4.io/t/android-fpv-receiver-option/22508 |
| Plane에서 동반 컴퓨터 제어 | Plane GUIDED는 Copter보다 기능이 적다. 위치 이동 = `MISSION_ITEM_INT`(current=2) 또는 `SET_POSITION_TARGET_GLOBAL_INT`로 고도. 일반적으로 AUTO + 임무 수정 | https://ardupilot.org/dev/docs/plane-commands-in-guided-mode.html , https://mavlink.io/en/services/offboard_control.html |

판단
- **권장 구성**: 폰 앱 = 자체 앱(Kotlin) + `usb-serial-for-android` + MAVLink 라이브러리(또는 MAVSDK-Java). 폰 ↔ 보드 = 보드 UART(TELEM 포트) + **FTDI/CP2102 USB-시리얼 변환기**. 보드 USB 직결도 되지만, 보드 USB 단자는 펌웨어 굽기·설정에도 쓰이고 VBUS 역류 문제(이전 조사 [확인 필요])가 있어 UART 쪽이 깔끔하다 (추정).
- MAVSDK는 PX4 중심이라 ArduPilot과 일부 기능이 다를 수 있다 (추정) → ArduPilot을 쓰면 원시 MAVLink(메시지 직접 송수신)가 가장 확실하다 (추정).
- BLE/Wi-Fi: STM32 비행 보드에는 무선이 없다(ESP32의 장점). 하지만 폰과 MCU를 같은 동체 안에서 30 cm 선으로 이으면 무선이 필요 없다 (추정).
- **폰이 멈췄을 때 MCU 단독 비행**: ArduPilot은 원래 단독 자동조종기라 폰이 없어도 RC 수동·안정화·QLOITER·QLAND·RTL이 그대로 동작한다. 폰은 "추가 기능"일 뿐이다 → 실패 대응을 새로 만들 필요가 없다.

## 6. 안전 · 실패 대응

| 사실 | 출처 |
|---|---|
| ArduPilot은 STM32 **독립 워치독(IWDG)**을 쓴다. 멈추면 CPU 재시작, 비행 중 재시작 시 일부 보정을 건너뛰고 홈·자세 추정을 복구(3.9.8 시험: 3초 안 회복). 4.5.1부터 crash dump가 있으면 시동 금지 | https://ardupilot.org/plane/docs/common-watchdog.html , https://discuss.ardupilot.org/t/plane-3-9-8-release/41379 |
| ELRS/CRSF 수신기는 보드 UART에 직결 (`SERIALx_PROTOCOL=23`, `RSSI_TYPE=3`), F4/F7은 DMA UART 권장. ELRS는 ArduPilot 4.1 이상 | https://ardupilot.org/copter/docs/common-tbs-rc.html , https://www.expresslrs.org/quick-start/ardupilot-setup |
| Plane 실패 대응: 짧은/긴 실패(`FS_SHORT_ACTN`, `FS_LONG_ACTN`, 기본 RTL), GCS 하트비트 실패(`FS_GCS_ENABL`) | https://ardupilot.org/plane/docs/apms-failsafe-function.html |
| PX4 VTOL: 고정익 비행 실패 시 quad-chute → 멀티콥터로 전환 후 실패 대응 | https://docs.px4.io/main/en/config/failsafe/index.html |
| Pixhawk IO 보조 프로세서(F103): PX4에서는 수동 오버라이드용. ArduPilot은 IO 실패 대응을 쓰지 않고 FMU에서 처리 (개발자 포럼, 옛 글) | https://docs.px4.io/v1.11/en/flight_controller/pixhawk-2.html , https://discuss.ardupilot.org/t/help-understanding-the-code-failsafe-processor-programming/1469 |

- 폰 끊김 감지: 폰 앱 하트비트를 **GCS 하트비트로 인식시키면 `FS_GCS_ENABL`로 감시**할 수 있다 (추정). GCS sysid(기본 255) 설정이 맞아야 한다는 포럼 사례 있음. [확인 필요: 폰 하트비트가 GCS 실패 대응에 잡히는지, SITL로 시험] https://discuss.ardupilot.org/t/gcs-failsafe-triggered-mode-rtl-after-takeoff/112534
- 대안: H7 보드에서 Lua 스크립트로 폰 메시지 수신 시각을 감시하고 모드 변경 (추정, H7이라 가능).
- **RC는 반드시 MCU에 직결**한다. 폰 경유 RC는 금지 (폰이 죽으면 조종도 죽음).

## 7. 개발 편의

| 항목 | 사실 | 출처 |
|---|---|---|
| SITL | ArduPilot 코드를 PC에서 그대로 실행 (Linux·Windows), 하드웨어 불필요. `sim_vehicle.py -v ArduPlane -f quadplane --console --map` | https://ardupilot.org/dev/docs/sitl-simulator-software-in-the-loop.html , https://ardupilot.org/dev/docs/using-sitl-for-ardupilot-testing.html , https://ardupilot.org/plane/docs/quadplane-simulation.html |
| 보드 정의 | ArduPilot `hwdef.dat` 하나로 핀 배치 정의 → 자작 보드·Nucleo도 포팅 가능 | https://ardupilot.org/dev/docs/porting.html |
| 디버거 | STM32는 SWD (ST-LINK). Nucleo에는 ST-LINK 내장 | https://os.mbed.com/platforms/ST-Nucleo-H743ZI2/ |
| 폰 앱 시험 | SITL은 MAVLink를 TCP/UDP로 내보내므로 폰 앱을 실제 보드 없이 SITL에 붙여 시험 가능 (추정, SITL 문서의 MAVProxy 출력 기능 근거) | https://ardupilot.org/dev/docs/plane-sitlmavproxy-tutorial.html |
| 자료량 | ArduPilot·PX4·INAV 보드 문서, 포럼이 STM32 기준으로 쌓여 있음 (위 출처들) | — |

- 이 프로젝트는 이미 SITL S7 재실행을 한 기록이 있다(커밋 `aa80c98`) → ArduPilot SITL 흐름이 있으므로 STM32 + ArduPilot이 기존 작업과 맞는다.

## 8. 무게 · 크기 · 가격 · 구하기 (한국)

| 보드 | 가격 (해외 판매점) | 재고·상태 | 출처 |
|---|---|---|---|
| TBS Lucid H7 Wing | $89 (NextFPV), $129 (rcdrone, 품절) | NextFPV 재고 표시 | https://www.nextfpv.com/products/tbs-lucid-h7-wing-fc , https://rcdrone.top/products/tbs-lucid-h7-wing-fc-flight-controller |
| Holybro Kakute H743-Wing | $72.99 (Holybro 공식) | 핀헤더판 단종 표시 있음 | https://holybro.com/products/kakute-h743-wing , https://www.fruugo.us/holybro-kakute-h743-wing-flight-controller-support-inav-ardupilot-for-fixed-wing-vtol-rc-airplane/p-334028025 |
| Matek H743-WING V3 | $124.99 (RDQ), €102.69 (Rotorama) | **"Discontinued (2026) – limited stock"** (FlyingTech), RMRC 단종 표시 | https://www.racedayquads.com/products/matek-h743-wing-v3-flight-controller , https://www.rotorama.com/product/matek-h743-wing-v3 , https://www.flyingtech.co.uk/product/matek-h743-wing-v3-ardupilot-flight-controller/ , https://www.readymaderc.com/products/details/matek-h743-wing-flight-controller |
| Pixhawk 6C | $211.99 (Holybro) | — | https://holybro.com/products/pixhawk-6c |
| SpeedyBee F405 WING APP | 약 $48~58 | 일부 품절 | https://www.racedayquads.com/products/speedybee-f405-wing-app-fixed-wing-flight-controller |
| NUCLEO-H723ZG | 약 £26.81 | H743ZI2는 단종·품절 다수 | https://anglia-live.com/product/1845944001/NUCLEO-H723ZG/STMICROELECTRONICS , https://ro.farnell.com/stmicroelectronics/nucleo-h743zi2/dev-board-32bit-arm-cortex-m7/dp/3106010 |

- 한국 판매처·원화 가격은 검색으로 확인하지 못했다 → **해외 직구** 전제. 개인 목록통관 면세 기준 약 $150 (미국발 특송 $200) — 위 보드 한 장은 면세 범위 안 (블로그·은행 안내, 관세청 원문 확인 필요). https://www.tossbank.com/articles/customs
- 무게: 윙 H7 보드 28~35 g, 이 기체(9.25 kg)에서 무시할 수준. 전력: 보드 자체 소비는 수 W 이하 (추정).

## 9. 미래 확장

- **듀얼 IMU**: Lucid H7 Wing(ICM42688 ×2), Matek V3(2개), Pixhawk 6C(2개, 온도 제어). Kakute H743-Wing은 1개.
- **계산량**: H743 480 MHz·RAM 1 MB(Pixhawk 6C 기준 2 MB 플래시·1 MB SRAM 공식)로 ArduPilot + Lua 스크립트 여유. 영상 처리 같은 무거운 계산은 **폰(Exynos/Snapdragon)** 몫 — MCU 계열과 무관 (추정).
- **카메라**: 폰 카메라 또는 별도 카메라 → 폰 처리. STM32 보드는 OSD·카메라 전원(9/12 V BEC) 정도 (공식 BEC 사양).
- **CAN**: Matek V3는 CAN 1개(판매 페이지), DroneCAN GPS·대기속도계 확장 가능. Lucid·Kakute의 CAN 여부 [확인 필요].
- 같은 H743 보드에 나중에 자작 FreeRTOS 펌웨어를 올릴 수 있다(ArduPilot hwdef가 핀 배치를 공개) → 1단계 ArduPilot → 2단계 자작으로 가도 하드웨어를 바꿀 필요 없음 (추정).

---

## 10. 기준별 요약 표 (STM32 vs ESP32)

| 기준 | STM32 (H743 윙 보드) | ESP32 (참고, 상세는 ESP 담당 문서) | 우세 |
|---|---|---|---|
| (1) 실시간성·지터 | M7 인터럽트 약 12 사이클, 무선 스택 없음. QuadPlane 300 Hz 기본으로 충분 | 연산 충분, 단 Wi-Fi(우선순위 23, Core 0)/BT가 켜지면 코어 분리 설계 필요 | STM32 |
| (2) 출력 11+ | 13~14 출력, 하드웨어 타이머 묶음, 양방향 DShot 8~10채널, 문서화됨 | 직접 설계 (자작 ESP32 보드에서 RC 출력 6개 한계 보고, 포럼: https://discuss.ardupilot.org/t/building-a-mini-drone-use-esp32/106500/123 ) | STM32 |
| (3) 보드 생태계 | IMU 2·기압·서보 BEC 8 A·전류센서 포함 보드를 $73~130에 구입 | ArduPilot용 OEM 보드 없음, 센서 직접 부착 | STM32 |
| (4) 펌웨어 | ArduPilot·PX4 공식, QuadPlane 성숙, INAV VTOL 실험적 | ArduPilot ESP32 "experimental" | STM32 |
| (5) 폰 연결 | UART/USB 유선 MAVLink, 폰 끊겨도 단독 비행 | Wi-Fi/BLE 내장(무선은 지연·끊김 위험), 유선도 가능 | 비슷 (유선이면 STM32) |
| (6) 안전 | IWDG 독립 워치독, RC 직결, 검증된 Plane/Q 실패 대응 | 직접 구현 | STM32 |
| (7) 개발 편의 | SITL, hwdef, SWD, 자료 많음 | ESP-IDF 쉬움, 비행용 자료 적음 | STM32 |
| (8) 무게·가격·구하기 | 28~35 g, $73~130, 해외 직구 (Matek V3 단종 중) | 보드 싸고 흔함, 센서·BEC·PCB 추가 비용 | 가격만 ESP32 |
| (9) 확장 | 듀얼 IMU, Lua, CAN, 같은 보드에 자작 펌웨어 | 무선 내장 | STM32 |

## 11. 추천 보드

1. **TBS Lucid H7 Wing** (1순위) — STM32H743, IMU 2개, 출력 13 (양방향 DShot 1~10 → 리프트 4개 RPM 텔레메트리 가능), 3~12S 입력, 서보 BEC 8 A, 54×36×13 mm, 약 $89. ArduPilot 공식 문서 있음. [확인 필요: 무게, PX4 지원, CAN]
2. **Holybro Kakute H743-Wing** (2순위·예비) — 출력 14, 양방향 DShot 1~8, 28 g, $72.99, ArduPilot + PX4(제조사 지원) 둘 다. 약점: IMU 1개, 서보 BEC 6 A.
3. Matek H743-WING V3 — 이전 권장. 재고가 있으면 동급이지만 2026 단종 표시 → 예비 부품을 구하기 어려울 수 있음.
4. 비권장: F405 보드(플래시 1 MB, Lua 불가), Pixhawk 6C(서보 BEC 없음·무겁고 비쌈 — 단 센서 품질 최상), Nucleo(센서·전원 없음, 벤치 개발용만).

펌웨어 권장: **ArduPilot Plane QuadPlane을 그대로 올리고, 폰은 MAVLink 동반 컴퓨터**(UART + USB-시리얼 변환기, 자체 Android 앱). 자세 안정·혼합·출력·실패 대응은 ArduPilot이 이미 하므로, 폰 앱은 임무·LTE·항법 보조에 집중한다. 자작 RTOS 펌웨어는 SITL 비교가 끝난 뒤 선택.

## 12. [확인 필요]
1. 리프트 ESC 종류 (BLHeli32/AM32 → 양방향 DShot, 아니면 PWM 400 Hz).
2. Lucid H7 Wing 무게·CAN·PX4 지원, 한국 직구 배송 가능 여부.
3. 폰 MAVLink 하트비트가 ArduPilot `FS_GCS_ENABL`에 잡히는지 → SITL에서 시험.
4. Matek H743-WING V3 재고(이미 샀는지) — 샀으면 그대로 써도 됨.
5. 펌웨어 방향: ArduPilot 그대로(권장) vs 자작 FreeRTOS — 사용자 결정 (DECISIONS.md 기록 대상, 통합 담당).
