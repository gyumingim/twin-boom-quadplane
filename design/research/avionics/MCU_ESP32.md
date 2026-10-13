# 폰 + 실시간 MCU — ESP32 계열 평가 (STM32와 비교용)

작성 2026-10-13 · 역할: 조사 담당 (ESP32 쪽) · 기준 기체: 2.05 m 트윈붐 VTOL 쿼드플레인, 9.25 kg, 6S
출력 요구: 리프트 4 (MN501-S, ESC DShot 또는 PWM 400 Hz) + 푸셔 1 + 서보 6 = **11개**
이전 조사: `design/research/avionics/PHONE_STM32.md` (Matek H743-WING V3 권장), `design/DECISIONS.md` 2026-10-11 (CR-E1)
표시: **(공식)** = 제조사 문서, **(포럼)** = 사용자 보고(측정 조건 불명), **(추정)** = 계산·판단으로 측정 안 됨.
이 문서는 조사 결과다. 결정·반영은 사용자 확인 후 통합 담당이 한다.

---

## 0. 결론 먼저

- **ESP32 계열을 이 기체(9.25 kg, 리프트 모터 4 + 서보 6 + 푸셔)의 주 비행 제어 MCU로 쓰는 것은 권하지 않는다.** STM32 H7 (Matek H743-WING V3) 유지가 맞다.
  1. ESP32로 VTOL 쿼드플레인을 날리는 **검증된 펌웨어가 없다**. ArduPilot ESP32 포트는 공식 "실험" 단계이고 출력 4~6채널, DShot 미구현, SD 로그 안 됨 (1-4절). INAV·Betaflight·PX4 정식 지원 없음. ESP-FC는 Quad X 전용, madflight는 쿼드·비행기 예제뿐.
  2. IMU·기압계·6S 전원·서보 BEC가 붙은 **사서 바로 쓰는 ESP32 비행 보드가 없다** (있는 것은 1S 소형 완구 드론 보드). 결국 PCB를 직접 설계해야 한다.
  3. 칩 자체는 400 Hz~1 kHz 자세 루프와 11채널 출력을 **할 수는 있다** (S3: RMT 4 TX + 4 RX, MCPWM 2그룹, LEDC 8채널, 추정). 하지만 Wi-Fi 동작 중 인터럽트 지연 50~100 µs 보고가 있고 코어 고정으로도 없어지지 않았다는 사례가 있다 (포럼).
- ESP32가 **쓸모 있는 자리**는 보조 역할이다: (a) ELRS 수신기 (이미 ESP32 기반 제품이 많음), (b) 지상 점검용 Wi-Fi/BLE MAVLink 다리 (DroneBridge, ArduPilot 공식 문서), (c) 나중의 카메라·영상 보조 (P4, 다만 폰이 더 낫다).
- 쓸 만한 구성: **폰 (S24) ─USB-C─ Matek H743-WING V3 (STM32H743) ─ ELRS 수신기 (ESP32/ESP8285 기반 구입품)**, 선택으로 **ESP32-C3/S3 + DroneBridge** 를 남는 UART에 달아 지상 무선 디버그. 자세한 내용 6절.

---

## 1. ESP32 계열로 날리는 비행 제어 펌웨어 현황

### 1-1. ESP-Drone (Espressif 공식)
- ESP32 / ESP32-S2 / ESP32-S3 대상, 모바일 앱·게임패드로 Wi-Fi 조종. Crazyflie 코드를 옮긴 것 (GPL-3.0). 모드: 자세 안정, 고도 유지, 위치 유지(광류 센서). (공식)
- **"2022년 12월부터 제한 지원"** — S2·S3는 Limited Support. (공식)
- 대상은 손바닥 크기 소형 쿼드. 쿼드플레인 혼합·전환 없음.
- 출처: https://docs.espressif.com/projects/espressif-esp-drone/en/latest/index.html , https://docs.espressif.com/projects/espressif-esp-drone/en/latest/gettingstarted.html

### 1-2. ESP-FC (rtlopez)
- 칩: ESP32·ESP32-S3 권장, S2·C3 실험 (C3은 "FPU 없음, 성능 제한"), RP2040/RP2350 실험. (공식 README)
- 출력: PWM, OneShot, MultiShot, **DShot150/300/600 양방향** (RPM 필터는 실험). 루프: "SPI 자이로로 ESP32에서 최대 4 kHz". 수신기: PPM, SBUS, IBUS, CRSF/ELRS, ESP-NOW. Betaflight Configurator 10.10 호환. (공식 README)
- **기체 형식: Quad X 만.** 고도 유지·GPS 항법은 "계획". → 서보 6개·푸셔·전환이 필요한 이 기체에는 그대로 못 씀.
- 출처: https://github.com/rtlopez/esp-fc , https://github.com/rtlopez/esp-fc/releases , https://www.elektormagazine.com/labs/fly-your-esp32-drone-on-betaflight-with-radio-controller-esp-fc-guide

### 1-3. madflight (qqqlab, dRehmFlight 계열의 Arduino형 비행 제어 라이브러리)
- 칩: ESP32-S3, ESP32, RP2350/RP2040, STM32. 예제: 쿼드콥터, 비행기. PWM 400 Hz·양방향 DShot 예제, ELRS 수신. `nav`(웨이포인트)·MAVLink 모듈 있음. (공식)
- "main 브랜치는 개발 코드로 비행 시험 안 됨, 태그 릴리스 권장", "AS IS" 면책. VTOL은 저장소 태그에만 있고 쿼드플레인 예제 없음. (공식)
- 출처: https://github.com/qqqlab/madflight , https://madflight.com/
- 참고: dRehmFlight (원조)는 **Teensy 4.0/4.1 전용**이고 ESP32 언급 없음. VTOL 예제(쿼드 복엽기, 틸트 트라이콥터 등)는 있음. 출처: https://github.com/nickrehm/dRehmFlight

### 1-4. ArduPilot ESP32 포트 (AP_HAL_ESP32)
- 공식 문서: **"이 코드와 개발은 실험적"**, **원조 ESP32만 대상, S3는 작업 중**, **ESP32 기반 ArduPilot 호환 OEM 비행 보드는 아직 없음**. (공식) 출처: https://ardupilot.org/dev/docs/esp32-autopilot.html
- README: 보드 정의 `esp32buzz`, `esp32diy` (ESP-IDF v5.3). **RCOUT "현재 4채널 동작"**, 핀 제약으로 6채널만 배정, **DShot은 "향후 개발"**, Wi-Fi MAVLink는 "느리지만 동작", **SD 카드는 마운트되나 ArduPilot 로그는 안 됨**. (공식) 출처: https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_HAL_ESP32/README.md
- 포럼: 개발자 의견 "FreeRTOS 스케줄러가 ChibiOS보다 훨씬 나쁘고 스케줄러를 약 150 Hz 위로 올리기 어렵다"(포럼, 검색 요약에서 인용, 원문 확인 권장). 2023년 소형 쿼드 실외 비행 영상 1건, 로그에 `[timing] overshoot` 반복, 모터 테스트 안 됨 보고. (포럼) 출처: https://discuss.ardupilot.org/t/building-a-mini-drone-use-esp32/106500?page=4 , https://discuss.ardupilot.org/t/esp32-s3-cant-connect-to-mission-planner/141344?page=10
- M5Stack StampFly (ESP32-S3)에 ArduCopter 올리기 스레드: 2024 개발자 회의 발표 링크만 있고 비행 성공 보고 없음. (포럼) 출처: https://discuss.ardupilot.org/t/esp32s3-drone-m5stack-stamp-fly/122136
- → ArduPilot Plane **쿼드플레인**을 ESP32에서 돌린 공개 사례는 찾지 못함.

### 1-5. INAV / Betaflight / PX4
- INAV: F4·AT32·F7·H7 비행 보드에서 동작 (공식 README). ESP32 타겟 없음. 출처: https://github.com/iNavFlight/inav/blob/master/docs/Boards.md
- Betaflight: 공식 ESP32 타겟·PR 찾지 못함. ESP32에서 Betaflight Configurator를 쓰는 것은 ESP-FC(별개 펌웨어)다. 출처: https://www.elektormagazine.com/news/fly-your-esp32-drone-on-betaflight-with-radio-controller-esp-fc-guide
- PX4: NuttX 위 ESP32 포팅 작업이 진행 중이라는 이슈만 있음 (NuttX 버전 갱신 중 링크 실패). 정식 릴리스 지원 아님. 출처: https://github.com/apache/nuttx/issues/17809 , https://docs.px4.io/v1.15/en/hardware/porting_guide.html

---

## 2. 후보 칩 비교 (비행 제어 관점)

| 칩 | CPU | 무선 | RMT (DShot용) | MCPWM | LEDC (PWM) | UART | USB | 비고 |
|---|---|---|---|---|---|---|---|---|
| ESP32 (원조) | Xtensa LX6 2코어 240 MHz | Wi-Fi 4, BLE 4.2 | 8 (TX/RX 겸용) | 2 유닛 | 16 | 3 | **없음** (보드의 USB-UART 칩 경유) | ArduPilot 포트가 대상으로 하는 유일한 칩 |
| ESP32-S3 | Xtensa LX7 2코어 240 MHz, 벡터 명령 | Wi-Fi 4, BLE 5 | **4 TX + 4 RX** | 2 | 8 (타이머 4) | 3 | **USB OTG 풀스피드(12 Mb/s) + USB Serial/JTAG** | ESP32 중 비행 제어 후보 1순위 |
| ESP32-C3 | RISC-V 1코어 160 MHz, **FPU 없음** | Wi-Fi 4, BLE 5 | 2 TX + 2 RX | 없음 | 6 | 2 | Serial/JTAG만 | 출력·연산 부족 |
| ESP32-C6 | RISC-V 1코어 160 MHz | Wi-Fi 6, BLE 5.3, 802.15.4 | 2 TX + 2 RX | 있음 (ESP-IDF 지원) | 6 | 3 | Serial/JTAG만 | 출력 부족 |
| ESP32-H2 | RISC-V 1코어 | **Wi-Fi 없음**, BLE 5, 802.15.4 | 있음 | — | 있음 | — | — | GPIO 19개, 비행 제어용 아님 |
| ESP32-P4 | RISC-V 2코어 최대 400 MHz (v3 이전 실리콘 360 MHz) | **무선 없음** (C5/C6 별도 칩과 짝) | 있음 (1 유닛, 채널 수 미확인) | 2 | 최대 8 | 5 + LP 1 | **USB 2.0 OTG 하이스피드** + Serial/JTAG | MIPI-CSI 카메라, JPEG, 이더넷 |

출처:
- 원조·S2·C3·C6 표: https://www.olimex.com/Products/IoT/_resources/Comparison-table-ESP32.pdf (Espressif 문서 기반 제3자 표)
- S3: https://www.espressif.com/en/products/socs/esp32-s3 , https://techoverflow.net/2024/01/20/how-many-rmt-channels-does-the-esp32-s3-have (TRM 인용: TX 4 + RX 4), https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/rmt.html , https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/ledc.html (8채널), https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/uart.html (UART 3), https://docs.espressif.com/projects/esp-usb/en/latest/esp32s3/usb_device.html (USB 풀스피드), https://www.espressif.com/sites/default/files/documentation/esp32-s3_datasheet_cn.pdf (MCPWM 2)
- C6 MCPWM: https://docs.espressif.com/projects/esp-idf/en/stable/esp32c6/api-reference/peripherals/mcpwm.html
- C3 FPU 없음: https://github.com/rtlopez/esp-fc
- H2: https://www.espressif.com/en/products/socs/esp32-h2
- P4: https://docs.zephyrproject.org/latest/boards/espressif/common/soc-esp32p4-features.html , https://docs.zephyrproject.org/latest/boards/waveshare/esp32p4_eth/doc/index.html

비교 기준: STM32H743 (Matek H743-WING V3) = Cortex-M7 480 MHz, PWM 13, IMU 2, 기압계, BEC 내장 — `PHONE_STM32.md` 참조.

---

## 3. 기준별 평가

### (1) 실시간성·지터
- ESP-IDF: Wi-Fi 드라이버 작업은 **기본 코어 0 고정**, 시간 중요 인터럽트는 코어 1에서 할당 권장, IRAM에 둔 함수는 항상 최고 속도. **내장 플래시에 쓰는 동안 작업 실행이 완전히 멈추고, IRAM-safe 핸들러만 돈다** (파라미터 저장·로그 쓰기 때 주의). (공식) 출처: https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-guides/performance/speed.html
- Wi-Fi 송신 중 GPIO 인터럽트 응답이 **50~100 µs 밀림**, Wi-Fi 코어 0·신호 처리 코어 1로 나누고 ISR을 IRAM에 넣어도 그대로였다는 보고. 레벨 3 인터럽트에 분당 몇 번 40~50 µs 지터 보고. ISR→작업 전환 비용 약 10~15 µs. (포럼) 출처: https://esp32.com/viewtopic.php?p=46393 , https://esp32.com/viewtopic.php?p=46437 , https://forum.pycom.io/post/5668
- 판단 (추정): 1 kHz 루프 주기 1000 µs 대비 50~100 µs는 5~10 % 흔들림. 루프 자체는 돌아가지만, **Wi-Fi/BLE를 끄면** 지터 원인 대부분이 사라진다. 폰 연결을 USB(유선)로 하면 무선을 끌 수 있다.
- ArduPilot 수준의 큰 펌웨어에서는 FreeRTOS 스케줄러가 약 150 Hz 이상 어렵다는 개발자 의견 (포럼, 1-4절). 작은 자작 루프(ESP-FC 4 kHz)와는 다른 이야기다.
- STM32H7 + ChibiOS(ArduPilot) / 자작 펌웨어는 무선 스택이 칩 안에 없어 이 문제가 처음부터 없다.

### (2) 출력 11채널 (DShot·PWM)
- S3 (추정, 공개 펌웨어로 11채널 동시 시연 사례 없음):
  - 리프트 4: **RMT TX 4채널로 DShot**, 양방향 DShot(RPM 텔레메트리)은 같은 핀에 RX 채널을 붙여 **RX 4채널을 모두 씀**. RMT 드라이버에 TX 채널 동기 전송(Sync Manager) 있음 (공식). → 리프트 4개로 RMT가 꽉 찬다.
  - 푸셔 1 + 서보 6 = 7: **LEDC 8채널** (타이머 4개, 서보 50~333 Hz·ESC 400 Hz 다른 주파수 가능) 또는 **MCPWM 2그룹**. → 7채널 가능, 남는 것 1.
  - 푸셔를 DShot으로 하려면 RMT TX가 모자람 (5번째). PWM으로 해야 함.
- 원조 ESP32: RMT 8 (TX/RX 겸용) → 양방향 DShot 4개면 8채널 다 씀 (추정). LEDC 16, MCPWM 2유닛으로 서보는 넉넉.
- C3/C6/H2: RMT 2+2 → DShot 2개뿐. 탈락.
- 근거: https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/rmt.html (Sync Manager), ESP32 양방향 DShot을 RMT로 구현하려는 포럼 스레드 (답 없음, 정해진 방법 없음): https://esp32.com/viewtopic.php?p=92001 , https://esp32.com/viewtopic.php?p=62052 , DShotRMT 라이브러리 (MIT, 0.9.5): https://www.arduinolibraries.info/libraries/d-shot-rmt
- MN501-S ESC가 PWM 400 Hz로만 운용해도 되면 RMT 부담은 사라지고 LEDC/MCPWM으로 11채널 모두 가능 (추정).
- **부팅 글리치 주의**: ESP32 스트래핑 핀(원조: GPIO0·2·12·15)과 일부 핀은 부팅 몇 ms 동안 상태가 흔들려 릴레이·ESC가 잠깐 반응할 수 있다. 실제로 "배터리를 꽂자마자 모터가 돈다" 사례. 서보·ESC 신호는 스트래핑 핀 회피 + 풀다운 저항 필요. 출처: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/gpio.html , https://esp32.com/viewtopic.php?p=19269 , https://forum.arduino.cc/t/problems-with-esp32-wifi-based-drone/1252314

### (3) 센서·보드 생태계
- 사서 바로 쓰는 ESP32 비행 보드 = **소형 1S 완구급**뿐:
  - M5Stack StampFly: ESP32-S3, BMI270 + BMM150 + BMP280, 300 mAh 배터리, 27.7 g, 브러시드(코어리스) 모터 4. (공식) https://docs.m5stack.com/en/app/Stamp%20Fly
  - Seeed ESP-FLY, LiteWing 등 ESP-FC/ESP-Drone용 소형 쿼드. https://github.com/Seeed-Projects/Co-Create_ESP-FLY , https://circuitdigest.com/tutorial/how-to-connect-the-litewing-esp32-drone-betaflight
- **6S 입력, 서보 BEC, ICM42688급 SPI IMU, 기압계, 커넥터가 붙은 ESP32 비행 보드는 찾지 못함.** 같은 조건 검색 결과는 전부 STM32 (F722·H743) 보드였다. 출처: https://www.getfpv.com/dys-f722-flight-controller-icm42688p-30x30.html , https://fpvfaster.com.au/products/matek-h743-wing-v2-flight-controller-30-5x30-5mm
- ArduPilot 문서도 "ESP32 기반 호환 OEM 보드 없음". → ESP32로 가면 **PCB 설계 (IMU·기압계·전원·BEC·보호 회로)** 가 추가 작업이다.

### (4) 펌웨어 생태계 (VTOL 쿼드플레인)
| 펌웨어 | ESP32 지원 | 쿼드플레인 | 성숙도 |
|---|---|---|---|
| ArduPilot | 실험 (원조 ESP32, S3 작업 중) | ESP32에서 사례 없음 | 낮음 — 출력 4~6, DShot·로그 없음 |
| PX4 | 포팅 작업 중 (비공식) | 없음 | 매우 낮음 |
| INAV / Betaflight | 없음 | — | — |
| ESP-FC | ESP32·S3 | 없음 (Quad X만) | 중간 (소형 쿼드) |
| ESP-Drone | ESP32·S2·S3 (제한 지원) | 없음 | 유지보수 축소 |
| madflight | ESP32·S3 등 | 예제 없음 (쿼드·비행기) | 중간, 저자 경고 있음 |
| 자작 FreeRTOS | 가능 | 직접 작성 | 사용자 몫 |

STM32H743 (Matek H743-WING V3)은 ArduPilot Plane 공식 지원 보드라 **ArduPilot 쿼드플레인을 시험용으로 바로 올릴 수 있고**, 자작 펌웨어로 갈 때도 같은 보드를 쓴다 (`PHONE_STM32.md` 82행). ESP32는 이 "중간 단계"가 없다.

### (5) 폰 연결
- **S3 / P4만 USB OTG 장치(CDC)를 칩이 직접** 한다. S3 = 풀스피드 12 Mb/s, TinyUSB CDC, 장치/호스트 동시 불가. (공식) https://docs.espressif.com/projects/esp-usb/en/latest/esp32s3/usb_device.html , https://docs.espressif.com/projects/esp-idf/en/v5.5/esp32s3/api-guides/usb-otg-console.html
  - MAVLink 수십~수백 kB/s면 12 Mb/s로 충분 (추정).
- 원조 ESP32·C3·C6는 USB 장치 기능이 없거나 Serial/JTAG(디버그용 고정 기능)뿐 → 폰과는 보드의 USB-UART 칩 경유 (Android `usb-serial-for-android` 라이브러리로 CP210x/CH34x 읽기 가능). https://github.com/mik3y/usb-serial-for-android
- **BLE/Wi-Fi로 폰과 잇기는 비행 제어 경로로는 부적합**: DroneBridge 사용자 보고 "약 4초마다 끊김", 내장 안테나 거리 짧음 (포럼). 그리고 무선을 켜면 (1)의 지터가 생긴다. https://discuss.ardupilot.org/t/dronebridge-unstable/143599
- 폰이 멈췄을 때 MCU 단독 비행: 칩 문제가 아니라 펌웨어 설계 문제 (어느 쪽이든 MCU가 자세 안정·RC 수동·착륙을 혼자 해야 함). STM32/ESP32 같음.

### (6) 안전·실패 대응
- ESP-IDF 워치독: 인터럽트 워치독(IWDT)·작업 워치독(TWDT)은 **같은 주 시스템 워치독(MWDT) 하드웨어 그룹** 위, RTC 워치독은 별도지만 기본은 부팅 구간에만 쓰고 main 전에 꺼짐. JTAG 디버깅 중엔 OpenOCD가 IWDT·TWDT를 끈다. (공식) https://docs.espressif.com/projects/esp-idf/en/v6.0.1/esp32s3/api-reference/system/wdts.html
  - → RTC 워치독을 직접 켜서 쓰면 독립 워치독 역할 가능 (추정). STM32의 IWDG(독립 LSI 클럭)와 같은 수준으로 쓰려면 직접 설정해야 함.
- RC 직접 입력: CRSF/ELRS UART는 ESP-FC·madflight에 구현돼 있음. 다만 S3는 UART가 3개 (USB를 폰에 쓰면 UART0 콘솔 + ELRS + GPS로 꽉 참, 추정). H743 보드는 UART가 훨씬 많다.
- 부팅 중 핀 글리치 (2)항 → 9 kg 기체 리프트 모터에서는 **안전 문제**. 하드웨어 대책(풀다운, 버퍼 출력 활성화 지연) 필수 (추정).
- 플래시 쓰기 중 작업 정지 (1)항 → 비행 중 파라미터 저장·플래시 로그 금지 설계 필요 (추정).

### (7) 개발 편의
- 툴체인: ESP-IDF (CMake, VS Code 확장), Arduino, PlatformIO. 무료·자료 많음.
- 디버거: S3·C3는 **USB Serial/JTAG 내장** — 케이블 하나로 OpenOCD 디버깅 (`board/esp32s3-builtin.cfg`). 하드웨어 브레이크포인트 2개 (추정, 문서 표현에서). https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-guides/jtag-debugging/tips-and-quirks.html
  - 단, 폰을 USB OTG에 연결하면 같은 USB 핀을 쓰므로 비행 상태에서 내장 JTAG 디버깅은 불가 (추정; S3 USB 핀은 OTG와 Serial/JTAG 공유).
- 시뮬레이션: ArduPilot SITL(STM32 쪽 ArduPilot 시험에 쓰임)은 ESP32 자작 펌웨어엔 그대로 못 씀. 자작이면 HIL/SIL을 직접 구성. STM32 + ArduPilot이면 SITL 결과(이 저장소 rev3.8 SITL S7)와 같은 코드로 비행 가능 — 이점 큼.
- 자료량: ESP32 일반 자료는 매우 많지만 **비행 제어 자료는 소형 쿼드에 몰려 있음**.

### (8) 무게·크기·전력·가격·구하기
- 개발 보드: ESP32-S3-DevKitC-1 N8R8 약 US$12 (중국 판매자, 배송 별도) ~ AU$49.70 (Adafruit 정품). https://www.ebay.de/itm/195279989708 , https://core-electronics.com.au/esp32-s3-devkitc-1-n8r8-esp32-s3-wroom-1-8mb-flash-8mb-psram.html
- 한국: 디바이스마트·엘레파츠 등에서 DevKit류 판매로 알려져 있으나 **이번 검색에서 국내 가격 페이지 확인 못 함** [확인 필요].
- 무게: StampFly 완성품 27.7 g (배터리·모터 포함) — 모듈 자체는 수 g (추정). Matek H743-WING V3 30 g (`PHONE_STM32.md`).
- 하지만 ESP32는 **IMU·기압계·전원·BEC·커넥터 보드를 따로 만들어야** 하므로 실제 무게·가격 이득은 작다 (추정). 6S→5 V 서보 BEC 8 A급을 따로 사면 그 무게·값이 더해진다.
- 전력: 무선 끄면 수십~100 mA대, Wi-Fi 송신 시 수백 mA (추정, 데이터시트 미확인). 9 kg 기체 전력에서 무시할 수준.

### (9) 미래 확장
- 카메라: S3는 DVP 카메라, P4는 MIPI-CSI·JPEG·PPA. 하지만 **폰 카메라·NPU가 훨씬 강함** → 카메라는 폰이 맡는 게 자연스럽다 (추정).
- 연산량: S3 240 MHz 2코어 (벡터 명령) vs H743 480 MHz M7 — 자세 추정(EKF)·혼합에 H743가 여유 큼 (추정).
- 듀얼 IMU: SPI 버스 하나에 칩 선택(CS) 2개로 IMU 2개를 다는 방식은 가능 (추정; S3 사용자 SPI 수는 이번에 확인 안 함) → 다만 보드 직접 설계. Matek H743-WING V3는 IMU 2개가 이미 붙어 있음.
- 무선이 칩 안에 있다는 점은 확장 장점이자 지터 원인 → 무선은 별도 ESP32(브리지)로 떼는 편이 깔끔 (6절).

---

## 4. 요약 표 (ESP32-S3 기준, STM32H743 보드와 비교)

| 기준 | ESP32-S3 (가장 나은 ESP32) | STM32H743 (Matek H743-WING V3) | 유리 |
|---|---|---|---|
| (1) 실시간·지터 | 무선 끄면 자작 루프 1 kHz 가능 (ESP-FC 4 kHz). Wi-Fi 켜면 인터럽트 50~100 µs 밀림 (포럼). 플래시 쓰기 중 정지 | 무선 없음, ChibiOS/자작 모두 결정적 | STM32 |
| (2) 출력 11 | RMT 4 TX+4 RX → 양방향 DShot 4 + LEDC 7 = 11 (추정, 시연 없음). 푸셔 DShot 불가 | PWM/DShot 13 (공식) | STM32 |
| (3) 비행 보드 | 6S·BEC·IMU 보드 없음 → PCB 자작 | 완제품 (IMU 2, 기압계, BEC 8 A) | STM32 |
| (4) 펌웨어 | ArduPilot 실험(원조만), INAV/BF/PX4 없음, ESP-FC Quad X만 | ArduPilot Plane 쿼드플레인 공식 + 자작 가능 | STM32 |
| (5) 폰 연결 | USB OTG FS CDC 칩 내장 (공식) | USB CDC (공식) | 같음 |
| (6) 안전 | IWDT/TWDT 같은 HW 그룹, RTC WDT 직접 켜야 함, 부팅 핀 글리치 | IWDG 독립, 완제품 보드 | STM32 |
| (7) 개발 | ESP-IDF·Arduino 쉬움, 내장 USB-JTAG. SITL 없음 | STM32CubeIDE/ChibiOS, SWD 프로브 필요, ArduPilot SITL 있음 | 비슷 (자작이면 ESP32 약간 쉬움) |
| (8) 무게·값 | 칩·DevKit 싸고 가벼움, 보드 자작 비용 별도 | 30 g, 완제품 값 | 총비용 비슷 (추정) |
| (9) 확장 | 무선·카메라(DVP) 내장, 연산 작음 | 연산 큼, 무선 없음 (폰·외부 모듈) | 용도별 |

원조 ESP32: S3보다 USB 장치 없음·코어 구형 → 열세. C3/C6/H2: RMT 2+2, 단일 코어 (C3 FPU 없음) → 탈락. P4: 연산·USB HS·카메라는 좋으나 비행 제어 펌웨어·보드 전무, 무선 없음 → 비행 제어용으로 이점 없음.

---

## 5. 실사용·실패 사례 모음
- ArduPilot ESP32 소형 쿼드: 실외 비행 영상 1건(2023-12), 스케줄 오버슈트 로그, 모터 테스트 안 됨 보고 (포럼) — https://discuss.ardupilot.org/t/building-a-mini-drone-use-esp32/106500?page=4
- ArduPilot 2021 ESP32 포팅 제안: "UART·SPI·PWM이 모자라 소프트웨어 시리얼·PCA9685로 메꾸자" (포럼) — https://discuss.ardupilot.org/t/port-ardupilot-to-esp32/74885
- ESP32 Wi-Fi 드론: 전원 넣자마자 모터 회전 (결국 배선 문제) — https://forum.arduino.cc/t/problems-with-esp32-wifi-based-drone/1252314
- DroneBridge (ESP32 텔레메트리) 링크 4초마다 끊김, 외부 안테나 권장 논쟁 — https://discuss.ardupilot.org/t/dronebridge-unstable/143599
- ESP-FC 릴리스 노트: S2·S3 준비 안 됨 시기 있었음, 양방향 DShot RPM 필터 실험 — https://github.com/rtlopez/esp-fc/releases
- 레딧 실사례는 이번 검색에서 찾지 못함 [확인 필요].

---

## 6. 쓸 만한 구성 (권장 순)

**A안 (권장) — STM32 주 제어 + ESP32는 주변만**
```
Galaxy S24 ──USB-C(OTG, MAVLink/CDC)── Matek H743-WING V3 (STM32H743)
                                          ├─ 리프트 ESC 4 (DShot/PWM 400 Hz), 푸셔 ESC 1, 서보 6
                                          ├─ ELRS 수신기 (CRSF, 구입품 — 많은 ELRS 수신기가 ESP32/ESP8285 기반)
                                          ├─ GPS/나침반 (폰 끊김 시 귀환용)
                                          └─ (선택) ESP32-C3 또는 S3 + DroneBridge → 지상 노트북/폰 Wi-Fi MAVLink (정비·점검용)
```
- ELRS PWM 수신기 중 ESP32 기반은 하드웨어 PWM이라 ESP8285보다 서보 출력이 안정적 (ELRS 릴리스 노트). https://intofpv.com/t-expresslrs-4-1-0-final-release-now-available
- DroneBridge: ESP32를 Wi-Fi/BLE 텔레메트리 무선기로, Wi-Fi 150 m+, ESP-NOW 약 1 km, MAVLink, AES-GCM 암호화 (ArduPilot 공식 문서). https://ardupilot.org/plane/docs/common-esp32-telemetry.html
- 이 구성은 DECISIONS 2026-10-11 (CR-E1)과 그대로 맞고, CAD 변경 없음 (ESP32 텔레메트리 모듈은 수 g, 선택).

**B안 (ESP32를 꼭 쓰고 싶다면) — 시험대 / 학습용**
- ESP32-S3 + 자작 FreeRTOS 펌웨어 (madflight 또는 ESP-FC 코드 참고), Wi-Fi·BLE 끔, 폰은 USB OTG CDC.
- 출력: RMT 4 = 리프트 DShot, LEDC 7 = 푸셔 PWM + 서보 6.
- 센서·전원: SPI IMU (ICM-42688-P 등) + 기압계 + 6S→5 V BEC 별도 → 자작 PCB.
- **먼저 작은 기체(소형 쿼드)나 지상 시험대에서** 루프 지터를 오실로스코프로 재고 나서 판단. 9.25 kg 기체 첫 비행에는 권하지 않음 (추정, 근거: 1·3절).

**C안 (비권장)** — ESP32 원조/C3/C6/H2 단독: 출력·USB·연산 부족.

---

## 7. 확인 필요
1. MN501-S용 ESC가 DShot 양방향을 지원하는지, PWM 400 Hz로만 써도 되는지 (RMT 필요 여부가 갈림).
2. 국내 ESP32-S3 DevKit 가격·재고 (디바이스마트 등) — 이번 검색에서 못 찾음.
3. ArduPilot ESP32 포럼의 "스케줄러 150 Hz" 발언 원문 (검색 요약 인용).
4. ESP32-S3 MCPWM 출력 수 (TRM 표 직접 확인), ESP32-P4 RMT 채널 수.
