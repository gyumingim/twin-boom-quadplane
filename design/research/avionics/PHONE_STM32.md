# 폰 + STM32 비행 제어 — 동체 전자장비 칸 설계 입력 (CR-E1)

작성 2026-10-11 · 역할: 조사 담당 · 기준 기체: rev3.7a, b 2050, `design/cad/geom_2050.json`
표시: **(공식)** = 제조사/사양 데이터베이스 값, **(추정)** = 계산·경험값으로 측정 안 됨, **[확인 필요]** = 사용자 답 또는 CAD 확인 필요.
이 문서는 조사 결과다. computeDesign·CAD 반영은 통합 담당/동체 담당이 한다.

---

## 0. 결론 요약

| 항목 | 권장 |
|---|---|
| 역할 나눔 | **STM32 = 안정화·혼합·출력·실패 대응(내부 루프)**, **폰 = 항법·임무·LTE 통신(외부 루프)**. 폰이 멈춰도 STM32 혼자 자세 유지·수동 조종·수직 착륙이 되게 한다 |
| STM32 보드 | **Matek H743-WING V3** (STM32H743, 13 PWM, IMU 2개, 기압계, 전원 분배·서보 BEC 8 A, 54×36×13 mm, 30 g) |
| 폰 | Samsung Galaxy S24, 147×70.6×7.6 mm, 167~168 g (공식). 케이스 없이 장착 권장 |
| 연결 | 폰 USB-C ↔ 보드 USB-C 직결 (폰 = OTG 호스트, STM32 = USB CDC 장치). 대안: UART + USB-시리얼 변환기 |
| 폰 위치 | **해치 B 밑, 배터리 왼쪽 옆벽 세움 홀스터**, x 232~379, 상단 z ≤ 17 (해치 이음선 z 20 아래) — 배터리 교환과 독립 |
| STM32 위치 | 해치 B 밑, 배터리 오른쪽 옆벽, x 약 240~300 (폰과 좌우 균형) |
| 푸셔 ESC | 해치 밑 오른쪽 옆벽 x 약 310~385로 옮기고 **모터 3상선을 늘림** (배터리선은 짧게) |
| CG 영향 | 폰 묶음(약 195 g) 을 x 305에 두면 CG 약 **−4.8 mm (앞)** (추정). rev3.8 계획의 +2.9 mm(뒤)와 합치면 약 −1.9 mm, 배터리를 약 +7 mm 뒤로 밀면 맞음 (cgRange ±45 안) |

---

## 1. 폰 (Samsung Galaxy S24)

### 1-1. 크기·무게·하드웨어 (공식, GSMArena)
| 항목 | 값 |
|---|---|
| 크기 | 147 × 70.6 × 7.6 mm (공식) — 카메라 돌출 약 +1~2 mm (추정) |
| 무게 | 167~168 g (공식, 지역판 차이) |
| 칩 | Exynos 2400 (국제판) / Snapdragon 8 Gen 3 (미국·중국). 한국판은 Exynos 2400 (추정) [확인 필요: 모델명 SM-S921N 여부] |
| 배터리 | 4000 mAh (공식), 약 15.4 Wh |
| USB | USB Type-C 3.2, OTG 지원 (공식) |
| GNSS | GPS, GLONASS, BDS, GALILEO, QZSS (공식) |
| 센서 | 가속도·자이로·지자기·기압계·근접 (공식) |

출처: https://www.gsmarena.com/samsung_galaxy_s24-12773.php , https://www.cuit.columbia.edu/sites/default/files/content/CUIT%20Website%20Pages/Phone%20Specs/Samsung%20Galaxy%20S24%20Specifications.pdf

### 1-2. 고정·진동 격리
- 폰의 IMU는 비행 제어 내부 루프에 쓰지 않는다(3절). 그래서 진동 격리는 **폰 보호와 커넥터 보호** 목적 정도면 된다.
- 홀스터는 PLA(출력)로 만들고, 폰과 홀스터 사이에 **구입 발포/젤 패드 2 mm**(예: Holybro FC 폼 패드, RTOM Moongel, Kyosho Zeal)를 붙인다. 재료 규칙(PLA만)은 출력물에 대한 것이고, 패드·벨크로는 구입품이다 (기존 배터리 벨크로와 같은 취급).
  출처: https://oscarliang.com/soft-mounting-fc-motors/ , https://ardupilot.org/plane/docs/common-vibration-damping.html , https://www.getfpv.com/rtom-anti-vibration-moongel.html
- **마찰만으로 잡지 않는다.** 착지 충격 10 g 가정 시 195 g × 10 g ≈ 19 N (추정) → 벨크로 스트랩 1개(홀스터를 감싸는) + 홀스터 끝 턱으로 위쪽(해치 쪽)으로만 빠지게.
- USB-C 커넥터가 가장 약한 고리다: **ㄱ자(직각) USB-C 케이블**을 쓰고 케이블을 홀스터에 묶어 당김이 커넥터에 가지 않게 한다. 빠지면 STM32 실패 대응(3-3)이 동작한다.
- 케이스: **없이** 장착 권장 (두께 +2~4 mm, 무게 +20~40 g, 추정). [확인 필요: 사용자 케이스 사용 여부]

### 1-3. 발열·배터리
- 화면 끔 + 앱 + LTE + GNSS 상태 소비 약 2~4 W (추정). 4000 mAh(15.4 Wh)로 약 4~7 시간 (추정) → 비행 시간(1시간 이하)보다 충분히 길다. **비행 중 충전은 하지 않는다** (OTG 호스트 중 충전은 PD 패스스루 허브가 필요해 복잡, 고장점 증가).
- 닫힌 PLA 동체 안이라 공기 흐름이 거의 없다. 폰 표면 40~45 ℃ 수준(추정)은 PLA 연화(약 55~60 ℃) 아래지만, 여름 햇볕 + 장시간 LTE 에서 폰이 열 제한(스로틀)·앱 강제 종료를 할 수 있다 (추정) → 이것이 폰을 내부 루프에 두지 않는 또 하나의 이유. 대책: 화면 끔, 홀스터 뒷면에 공기 틈 2 mm, 지상 대기 중 해치 열어 둠.
- 배터리(6S 22000) 와 대전류 배선이 폰 지자기 센서를 흔든다 → 방위는 GPS 마스트 나침반(M10Q-5883)을 쓴다.

### 1-4. GPS·LTE 안테나 방향
- PLA 외피는 전파를 거의 막지 않지만, 배터리(금속 셀 덩어리)·카본 붐·배선 다발은 막는다 (추정).
- **주 GNSS = 날개 위 마스트 GPS(Matek M10Q-5883, 지금 계획대로 x 544)**, STM32 UART에 연결. 폰 GNSS는 보조(교차 확인)로만 쓴다. → 폰 화면이 꼭 하늘을 볼 필요가 없다. 그래서 옆벽 세움 홀스터(4절 B안)가 가능하다.
- LTE: 폰 안테나는 테두리(프레임)에 있어 방향 민감도가 작다 (추정). 홀스터는 폰 **윗변(상단 테두리)을 위(해치 쪽)** 으로 두어 배터리 반대쪽이 열리게 한다.

### 1-5. 카메라 창
- 필요 없다(기본). S24 후면 카메라는 옆벽 홀스터에서 옆을 보게 되어 쓸모가 적고, 창은 REQUIREMENTS의 매끈한 겉면 요구와 충돌한다.
- 영상 항법·촬영이 필요하면 장착을 다시 정해야 한다 (바닥을 보는 창 + 폰 눕힘). [확인 필요: 카메라 사용 계획]

---

## 2. STM32 보드 후보 (필요 PWM 11 = 조종면 6 + 푸셔 1 + 리프트 4)

| 보드 | MCU | PWM | IMU·기압 | 크기·무게 | 전원 | 평가 |
|---|---|---|---|---|---|---|
| **Matek H743-WING V3** | STM32H743VIT6 480 MHz | **13** | MPU6000 + ICM-42605(또는 20602), DPS310 | 54×36×13 mm, 30 g (USB 연장 포함) | 입력 9~36 V(6S OK), 5 V 2 A, 9/12 V 2 A, **서보 5/6/7.2 V 8 A**, 전류 센서 | **권장** |
| Matek H743-SLIM V3 | STM32H743 | 13 | 2 IMU, 기압 | 36×36×5 mm, 7 g | BEC 없음 → 외부 BEC·전원 모듈 필요 | 가벼운 대안 |
| Holybro Kakute H743-Wing | STM32H743 | 많음(윙용) | IMU, 기압 | 윙 보드급 | 서보 BEC 내장 | 동급 대안 |
| SpeedyBee F405 WING | STM32F405 | 12 (11+LED) | IMU, 기압 | 52×32×19 mm, 35 g | 서보 BEC 내장 | F4라 H 계열 아님, 여유 적음 |
| Holybro Kakute H7 v2 | STM32H743 | 9 | IMU, 기압 | 35×35 mm, 8 g | 작음 | **PWM 부족(9 < 11)** |
| NUCLEO-H743ZI2 / WeAct MiniH743 | STM32H743 | 타이머 많음 | **IMU·기압 없음** | Nucleo-144 큼(약 133×70 mm, 추정) | 서보 전원 없음 | 개발용으로는 좋지만 비행용엔 센서·전원·커넥터를 따로 붙여야 함 → 비권장 |

출처: https://ardupilot.org/plane/docs/common-matekh743-wing.html , https://www.getfpv.com/planes/electronics/mateksys-h743-wing-v3-flight-controller.html , https://www.getfpv.com/mateksys-h743-slim-v3-flight-controller.html , https://ardupilot.org/plane/docs/common-kakuteh7wing.html , https://docs.holybro.com/autopilot/kakute-h743-wing/overview , https://ardupilot.org/copter/docs/common-speedybeef405wing.html , https://docs.px4.io/main/en/flight_controller/kakuteh7v2.html , https://os.mbed.com/platforms/ST-Nucleo-H743ZI2/ , https://docs.zephyrproject.org/latest/boards/weact/mini_stm32h743/doc/index.html

**왜 Matek H743-WING V3인가**
1. 사용자가 생각한 H7(H743)이 그대로 들어 있고, 480 MHz·1 MB RAM이라 자체 펌웨어(자세 추정 + VTOL 혼합 + 전환)를 돌리기에 넉넉하다.
2. PWM 13개로 11개 + 여유 2개. 출력 묶음(같은 묶음 안에서는 같은 주기·프로토콜): 1/2, 3/4/5/6, 7/8/9/10, 11/12, 13.
   권장 배정 → **리프트 4 = 3~6 (400 Hz 또는 DShot)**, **조종면 6 = 7~10 + 11/12 (50 Hz)**, **푸셔 = 1 (2는 여유)**, 13 = LED/여유.
3. IMU 2개 + 기압계가 보드에 있어 내부 루프 센서를 따로 붙일 필요가 없다.
4. 서보 BEC 8 A 내장 → 조종면 6개 전원을 별도 BEC 없이 해결. 입력 9~36 V라 현재 6S 배터리 직결 가능.
5. 자체 펌웨어를 쓰더라도 ArduPilot `hwdef.dat`·INAV 타겟이 핀 배치를 공개하고 있어 참고하기 쉽고, 자체 펌웨어가 준비되기 전 **시험 비행은 ArduPilot을 올려 폰을 MAVLink 보조 컴퓨터로 쓰는 단계**도 가능하다(선택).
- 더 나은 대안? STM32H7 위의 새 시리즈(H7R/H7S, H5)는 비행 보드 생태계가 아직 작다 (추정). 이 용도에서는 H743 보드가 가장 무난하다.
- [확인 필요] 보드 USB 단자로 폰 VBUS 5 V가 들어올 때 보드 5 V 레일과의 역류 보호 여부 (Matek 회로도 확인, 없으면 케이블에서 VBUS 끊은 데이터 전용 케이블 사용).

---

## 3. 연결 구성

### 3-1. 폰 ↔ STM32
| 방식 | 장점 | 단점 | 권장 |
|---|---|---|---|
| **USB-C 직결 (폰 OTG 호스트, STM32 USB CDC)** | 케이블 하나, 빠름, 추가 칩 없음 | 커넥터 빠짐·재열거 시 끊김 | **기본** |
| UART + USB-시리얼 변환기(CP2102/FT232, 폰 쪽 OTG) | STM32 쪽 UART가 단순, 변환기만 교체 | 부품 하나 더 | 대안 |
| 블루투스/와이파이 | 선 없음 | 끊김·지연 예측 어려움 | 비권장 |

Android 앱에서는 `usb-serial-for-android` 라이브러리(루트 불필요, USB 호스트 모드)로 CDC·FTDI·CP210x를 읽고 쓴다.
출처: https://github.com/mik3y/usb-serial-for-android , https://discuss.ardupilot.org/t/what-options-do-we-have-to-connect-the-phone-to-the-board/478

### 3-2. 수신기·텔레메트리·GPS
- **RC 수신기(ELRS 등, CRSF)는 STM32 UART에 연결**한다. 폰이 죽어도 조종기로 수동/안정화 비행이 된다.
- 장거리 텔레메트리 = **폰 LTE** (폰 → 서버/지상국). 단거리 백업 = ELRS 텔레메트리(STM32 → 조종기).
- GPS 마스트(M10Q-5883: GNSS + 나침반) → STM32 UART + I2C. STM32가 폰에 위치를 넘겨 준다.
- 대기속도계(ASPD-4525 등, 지금 계획) → STM32 I2C.

### 3-3. IMU는 STM32 쪽에 둔다 (권장)
- Android는 실시간 OS가 아니다. 센서·USB 전달 간격이 흔들리고 앱이 백그라운드로 밀리거나 열 제한을 받을 수 있다 (추정, 연구 사례들도 저수준 제어를 마이크로컨트롤러에 둠 — 4절). VTOL 호버는 수백 Hz 자세 루프가 필요하므로 **자세 추정·안정화·모터 혼합은 STM32 보드 IMU로** 한다.
- 폰은 10~50 Hz 정도로 목표(자세·속도·경로점)를 보낸다 (추정).
- **실패 대응(STM32 펌웨어 요구)**: 폰 하트비트 0.5 s(추정) 이상 끊김 → 자세 유지 + RC 우선 → RC도 끊기면 (호버 중) 제자리 수직 착륙 / (순항 중) 선회 대기 후 착륙. 값은 펌웨어 단계에서 정함 [확인 필요].

---

## 4. 실제 사례 (안드로이드 기반 오토파일럿)
| 사례 | 구성 | 출처 |
|---|---|---|
| ERAU "A Blueprint for a Fixed-wing Autopilot on an Android Smartphone" (Currier, 2013) | 안드로이드 폰 + IOIO 보드로 서보 출력, 고정익 | https://portfolio.erau.edu/en/publications/a-blueprint-for-a-fixed-wing-autopilot-on-an-android-smartphone/ , https://works.bepress.com/patrick_currier/3 |
| Captain Buzz (Cambridge, 2015) | 폰만으로 델타윙 글라이더 자율 비행, 오디오 단자로 PWM | https://unpaywall.org/10.1145%2F2750675.2750682 , https://talks.cam.ac.uk/talk/index/58966 |
| Politecnico di Torino 학위논문 (2019, 후속) | 폰 센서로 오토파일럿 앱, 후속은 Arduino가 모터 신호 담당 | https://webthesis.biblio.polito.it/10946/1/tesi.pdf , https://webthesis.biblio.polito.it/19092/1/tesi.pdf |
| Bonny & Abdelsalam (2019) "Autonomous Navigation of UAVs based on Android Smartphone" | 폰 항법 + 쿼드콥터 | https://ftp.saiconference.com/Downloads/Volume10No11/Paper_79-Autonomous_Navigation_of_Unmanned_Aerial_Vehicles.pdf |
| TUC(크레타 공대) 학위논문 | 폰이 GPS·IMU를 대신, Odroid에서 PenguPilot 오토파일럿 | https://dias.library.tuc.gr/view/65371 |
| Marquette "Real Time Control Framework Using Android" | Android 실시간 제어 틀 | https://epublications.marquette.edu/theses_open/178/ |
| 폰 ↔ 마이크로컨트롤러 USB(OTG)/UART 연결 토론 | 폰 USB → UART 변환 | https://community.robotshop.com/forum/t/android-phones-as-flight-computers/24242 |

공통점: **고정익·멀티콥터 모두 저수준 출력(서보·모터)은 별도 마이크로컨트롤러**가 맡고, 폰은 센서·항법·통신을 맡는 구성이 많다. VTOL(쿼드플레인) 호버를 폰 루프로 한 사례는 찾지 못했다 → 3-3의 역할 나눔 근거.

---

## 5. 동체 칸 요구 (rev3.8 넓은 해치 기준)

### 5-1. 공간 사실 (geom_2050.json, rev3.8 계획)
- 동체 단면 x 243~486: 반폭 75, 위 z 69, 아래 z −71, 모서리 반경 42 (geom `fus.st[5..7]`).
- 해치(rev3.8): x 7~390, 열리는 구간 x 30~385, 옆 이음선 z 20. 해치 밑 장비 상단 z ≤ 17 (계획서 `comp.rx z2 ≤ seamZ − 3`).
- 배터리 6S 22000: 215 × 95 × 65 mm, 2460 g, 베이 x 116~421, z −64~1 (위 끝 = −64 + 65), 공칭 x 160.9~375.9, ±45 밀어 맞춤.
- 배터리 옆 여유: 반폭 75 − 벽 약 1 − 47.5 ≈ **약 26 mm (z −29~+17 곧은 벽 구간)**, z −48 에서 약 21 mm (모서리 원호, 추정).

### 5-2. 배치안
**B안 (권장) — 옆벽 세움 홀스터**
| 장비 | x | y (+ = 왼쪽 가정) | z | 비고 |
|---|---|---|---|---|
| 폰 홀스터(폰 + 패드 + PLA 벽) | 232~379 (폰 147 + 여유) | +55~+67 (12 mm) | −50~+17 (폰 높이 70.6 + 여유) | 폰 윗변이 위. 해치 열고 위로 뽑음. 배터리 교환과 무관 |
| STM32 보드(H743-WING V3, 세워 붙임) | 약 240~300 | −55~−69 | 약 −25~+15 | 보드 방향은 펌웨어에서 회전 보정. 폼 패드 장착 |
| 수신기(ELRS) | 약 300~330 | −55~−69 | 약 −5~+15 | 안테나는 동체 밖/위로 |
| 푸셔 ESC (60 A급, 약 60 g) | 약 310~385 | −50~−69 | 약 −45~−5 | 배터리선 짧게, 모터 3상선 약 400 mm 연장 (5-4) |
- 장점: 배터리를 들어 올려 뺄 때 폰·STM32를 건드리지 않는다. z 높이 여유가 넉넉하다.
- 약점: 배터리와 폰 사이 y 틈이 약 7 mm(배터리 반폭 47.5 → 55)로 좁다 — 배터리 리브·밴드·밀어 맞춤 안내와 겹치는지 CAD 확인 [확인 필요]. 좌우 무게 차 → 5-3.

**A안 (대안) — 배터리 위 평판 트레이**
- 폰을 화면 위로 눕혀 x 232~379, z 3~17 (14 mm: 바닥 2 + 패드 2 + 폰 7.6 + 카메라 돌출 약 1.5 + 여유 ≈ 13.6, 빠듯함, 추정).
- 장점: 좌우 대칭, 폰 GNSS 하늘 시야 좋음. 단점: 배터리 교환 때마다 트레이를 먼저 들어내야 하고, `hatch_motion` 배터리 들어 올림 점검과 겹친다.

### 5-3. CG 영향 (추정)
기준: 현재 CG x 494 (계획서), 전체 약 8324 g (`out/mass_cg.json` 2026-10-10, rev3.7a), 배터리 2460 g.
| 변화 | 무게 | x 이동 | ΔCGx |
|---|---|---|---|
| 폰 + 홀스터 + 패드 + 케이블 (추가) | 약 195 g (폰 168 + 27, 추정) | 새로 x 305 | 195 × (305 − 494) / 8519 ≈ **−4.3 mm** |
| STM32 보드 (FC 자리 x 486 → x 약 270) | 30 g | −216 | ≈ **−0.8 mm** |
| 푸셔 ESC (x 650 → x 약 350) | 60 g (computeDesign 추정값) | −300 | ≈ **−2.1 mm** |
| 합 (ESC 옮기면) | | | **약 −7.2 mm** (ESC 안 옮기면 약 −5.1 mm) |
- rev3.8 계획의 +2.9 mm(뒤)와 합치면 약 −4.3 mm (ESC 옮김) → 배터리를 약 4.3 × 8519 / 2460 ≈ **+15 mm 뒤로** 밀면 맞음. cgRange ±45 안 (추정).
- 이전 FC 묶음 95 g(`airframe_design.html:1247`, FC·GPS·수신기·대기속도계·전원모듈)은 GPS(마스트)·대기속도계가 그대로라 그 줄을 "STM32 보드·수신기·GPS·대기속도계" 로 바꾸고, **폰 묶음 195 g을 새 줄**로 넣는 것이 맞다 (통합 담당 요청 사항).
- 좌우 CG (B안): 폰 195 g × y +61 − (STM32 30 + RX 5 + ESC 60) × y −60 ≈ 11.9 − 5.7 = 6.2 kg·mm → / 8519 ≈ **+0.7 mm** (추정). 작아서 무시해도 되나, 필요하면 배터리를 오른쪽으로 0.7 mm 치우치게 받침을 만든다.
- 이륙 무게 증가 약 +195 g (폰), 출력물 관문(2660 g)과는 무관(구입품)이지만 VTOL 총무게·호버 여유에 들어간다 → computeDesign 무게 예산 갱신 필요.

### 5-4. 푸셔 ESC 자리 (근거)
- 지금 x 612~689는 접착 뒤 닫힌 동체 속이라 교체 불가. 해치 밑으로 옮기면 정비 가능 + CG 앞으로.
- 선을 늘릴 때는 **배터리선이 아니라 모터 3상선**을 늘리는 것이 RC 커뮤니티 공통 권장(배터리선이 길면 ESC 커패시터가 전압 스파이크를 못 받아 과열·고장, 모터선은 꼬아 주면 길어도 무해).
  출처: https://foil.zone/t/distance-between-esc-and-motor/360 , https://forum.largemodelassociation.com/viewtopic.php?p=15925 , https://endless-sphere.com/sphere/threads/adding-caps-to-castle-creations-escs.35420/
- 3상선 연장 약 400 mm (x 385 → 방화벽 근처) — 꼬아서 동체 바닥 통로로. 순항 전류가 작아 ESC 발열은 작지만 (추정) 홀스터 쪽 공기 틈 확보.
- 대안: 방화벽 쪽 정비 창 — 겉면에 새 개구부가 생겨 강성·매끈한 겉면 요구와 충돌하므로 2순위.

### 5-5. 배선 통로
- 해치 밑(x ≤ 385) → 뒤쪽으로 지나가는 선: 푸셔 3상 3가닥, GPS 마스트(x 544) 선, 날개 서보 선(새들 x 415 부근), 꼬리 서보 선(붐 경유), 리프트 ESC 신호 4가닥(붐 경유), 피토 선.
- 동체 바닥 한쪽 옆을 따라 **배선 통로(폭 15 × 높이 10 mm, 추정)** 를 두고, **접착 전에 여분 당김줄 2가닥 + 여분 서보 연장선 1가닥**을 넣어 둔다 (접착 뒤 선 추가 길).
- 폰 USB-C 케이블은 30 cm 이하 직각형, 홀스터 → STM32 보드(반대편 벽)로 배터리 앞이나 뒤 끝을 돌아감 (배터리 밀어 맞춤과 간섭 안 되게 여유 고리).

### 5-6. 정비 손 닿음
- 해치 A·B를 열면 폰(위로 뽑기), STM32 USB·SD(위쪽 향하게), 수신기 결속 버튼, ESC 커넥터가 모두 x 30~385 안에 있어 접착 뒤에도 손이 닿는다.
- 보드의 USB·SD·BOOT 버튼은 **위(해치 쪽)** 를 보게 붙인다 (펌웨어 굽기 DFU 접근).

---

## 6. [확인 필요] 목록
1. 사용자 폰 케이스 사용 여부 (권장: 없이). 한국판 모델명(SM-S921N, Exynos 2400 추정).
2. 카메라 사용 계획 (영상 항법·촬영) — 있으면 장착 방식 다시 정함. 기본 = 창 없음.
3. STM32 보드 최종 선택 (권장 Matek H743-WING V3). 사용자가 개발 보드(Nucleo 등)를 원하면 IMU·기압·BEC·커넥터를 별도로 붙여야 함.
4. 폰 ↔ 보드 연결 방식 (기본 USB-C 직결) 과 보드 VBUS 역류 보호 여부.
5. 실패 대응 시간·동작 (폰 끊김 0.5 s 추정, RC 끊김 시 착륙/대기) — 펌웨어 단계.
6. B안 옆벽 홀스터 y 틈(배터리 ↔ 폰 약 7 mm)이 배터리 리브·밴드·밀어 맞춤 안내와 겹치는지 — 동체 담당 CAD 확인. 안 되면 A안.
7. 푸셔 ESC를 해치 밑으로 옮기는 것 (모터 3상선 약 400 mm 연장) — 통합 담당이 `comp.esc` 를 바꿀지 결정.
8. 폰 묶음 무게 195 g(추정) — 실제 폰·홀스터를 잰 값으로 바꿀 것.
9. 비행 중 폰 발열(여름) — 첫 지상 시험에서 30분 LTE 동작 후 폰 온도 측정 (사용자 할 일 후보).
