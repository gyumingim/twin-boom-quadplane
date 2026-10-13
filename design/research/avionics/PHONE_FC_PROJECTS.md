# 폰으로 비행 제어를 해 본 실제 사례 조사 (PHONE_FC_PROJECTS)

- 작성: 2026-10-13, 조사 담당(서브에이전트). 이 파일만 새로 만듦.
- 질문: "스마트폰에 어떤 모드를 켜면 FC처럼 그것만 동작하게 할 수 있나?" 중 **실제 프로젝트·연구 사례** 부분.
- 맥락: Galaxy S24(+ STM32H7가 자세 제어) — 결정 CR-E1.
- **레딧 접근 불가 알림**: `reddit.com`은 이 환경에서 직접 가져오기가 막혔고(`unable to fetch`), `site:reddit.com` 검색도 결과 0건이었다. 대신 ArduPilot·PX4·ModalAI 포럼, GitHub, 논문·학위논문, 공식 문서로 대신했다.
- 표기: **[확인]** = 출처 원문에서 직접 확인, **[추정]** = 원문에 없어서 미루어 짐작한 것, **[미확인]** = 찾지 못함.

---

## 1. 요약 (먼저 결론)

1. **폰 Android에 "FC 모드" 같은 건 없다.** 실제로 폰만으로 비행한 사례는 모두 *일반 앱*으로 자세 제어를 하고, 운영체제가 실시간이 아닌 것을 감수하거나 우회했다. 일반 앱은 SCHED_FIFO(실시간 스케줄링)를 받을 수 없다 [확인, 2.3절].
2. **폰에서 자세 제어까지 해서 날린 사례는 있다** (Penn GRASP Galaxy S5, Politecnico di Torino Pixel 4, Bremen DJI F450, AndroCopter Nexus 4, Captain Buzz 글라이더). 단 모두 **작은 기체(0.35–1 kg급) + 실험실/시험 비행** 수준이고, 9 kg급이나 VTOL 전환 비행 사례는 찾지 못했다 [미확인].
3. 측정된 숫자 (Pixel 4, 일반 앱): 자세 센서 주기 **약 4.93 ms(≈203 Hz)**, 센서→앱 지연 **약 5.7–6.1 ms, 가끔 급등(spike)**, 표본 손실 시 주기가 **5 → 10 / 15 ms**로 튐. 영상 스트리밍을 켜면 나빠짐. 원인 = 센서 지연 + 가비지 컬렉션(GC) [확인, 3.2절].
4. **상용/산업 쪽은 전부 "실시간 부분은 따로 떼어낸다"**: Qualcomm Snapdragon Flight·ModalAI VOXL 2는 같은 Snapdragon 칩이라도 PX4/ArduPilot의 실시간 부분을 **Hexagon DSP(QuRT RTOS)** 에서 돌리고 Linux에서는 나머지를 돌린다. 이것은 *보드 제조사가 DSP 펌웨어를 넣을 권한이 있어서* 가능한 구조다. DJI는 FC가 기체 안에 있고 폰 앱은 5–25 Hz 명령만 보낸다.
5. **S24의 DSP/NPU를 앱이 실시간 제어용으로 쓰는 길은 사실상 없다.** Hexagon DSP·센서 허브(CHRE)는 OEM/신뢰 파트너 전용, Exynos NPU용 Samsung Neural SDK는 외부 개발자 지원 중단 [확인/추정, 5절].
6. 그래서 이 프로젝트의 **"폰 = 두뇌(항법·임무·영상), STM32H7 = 자세 제어·모터·페일세이프"** 분업은 사례들이 가리키는 방향과 같다. Pixel 4 사례도 결국 Arduino에 "폰 신호가 32 ms 끊기면 비상 동작" 감시를 넣었다.

---

## 2. 사례 표

| # | 사례 (연도) | 폰 / 칩 | 자세 제어 위치 | 폰 ↔ 모터 연결 | 결과 · 수치 · 실패 | 출처 |
|---|---|---|---|---|---|---|
| 1 | **Penn GRASP "Smartphones Power Flying Robots"** (IROS 2015, CES 2015 시연) | Samsung Galaxy S5, Snapdragon | **폰** (센싱·융합·제어·계획 모두 폰) | 모터 컨트롤러 + 배터리만 별도 | 750 g / 54 cm 쿼드, 실내 GPS 없이 자율 비행 + 3D 지도. 제어 주기·지연 수치는 공개 요약에 없음 [미확인]. Qualcomm Research 비전 SW 사용 (일반 소비자가 쓸 수 있는 조건인지 불분명) | [GRASP](https://www.grasp.upenn.edu/projects/smartphones-power-flying-robots), [TerraSwarm 초록](https://ptolemy.berkeley.edu/projects/terraswarm/pubs/754.html), [IEEE Spectrum](https://spectrum.ieee.org/a-smartphone-is-the-brain-for-this-autonomous-quadcopter), [RAM 2015 "Flying Smartphones"](https://ptolemy.berkeley.edu/projects/terraswarm/pubs/337.html) |
| 2 | **Politecnico di Torino 석사논문** (Masuelli 2021, Giorgi 2019 후속) | Google Pixel 4 | **폰** (Java 앱, 회전벡터 센서 ~200 Hz) | USB → Arduino Mega → ESC PWM. Arduino는 ~900 Hz 루프, 명령 ~100 Hz 전달. **폰 데이터가 32 ms 끊기면 Arduino가 피드백 없이 비상 동작** | **수동 모드 비행·안정 성공.** 롤 오차 대개 2–3°(최대 6°), 피치 ≤5°, 요 >10°. 센서 주기 4.93 ms, 지연 5.73 ms(제어만) → 6.10 ms(MAVLink + HD 영상). 표본 손실 시 주기 10–15 ms. NDK(C++)로 바꿔도 지연 개선 없음. 고도·위치 제어는 **비행 시험 안 함**. 결론: "실시간 성능은 OS 핵심부를 고쳐야 가능" | [논문 PDF](https://webthesis.biblio.polito.it/19092/1/tesi.pdf), [목록](https://webthesis.biblio.polito.it/19092/), [Giorgi 2019](https://webthesis.biblio.polito.it/id/eprint/10946) |
| 3 | **Univ. Bremen, Alsharif 박사논문** (2018) + 학회논문 | Android 폰 2대 (기체용 1, 조종용 1) | **폰** (루팅 안 한 폰, 외부 IMU 없음) | [미확인] | DJI F450에서 PID·LQI 자세 제어. 초록: "기본 Android 구현은 실시간이 아니라 두 폰의 측정에 **상당한 지연 → 비동기 데이터**" → PID를 비균일 표본·지연에 맞게 고쳐야 했음. ms 수치는 본문 PDF에만 [미확인] | [Bremen 저장소](https://media.suub.uni-bremen.de/handle/elib/1421?locale=en), [SDL 초록](https://sindex.sdl.edu.sa/esploro/outputs/conferenceProceeding/Advanced-PID-Attitude-Control-of-a/9912304808331), [IAC 2017 (같은 방법을 Android 나노위성에)](https://iafastro.directory/iac/archive/browse/IAC-17/C1/2/39563/) |
| 4 | **AndroCopter** (Romain Baud, 오픈소스) | Nexus 4만 시험 | **폰** (폰 센서로 자세 추정, 폰이 제어) [추정: README가 "폰 = 비행 컴퓨터"라고만 씀] | Arduino ADK 2011 (USB 호스트), PPM ESC | 게임패드 수동 비행·항공사진 가능. 웨이포인트·옵티컬플로·FPV는 "계획". 실험 단계 | [GitHub fork](https://github.com/prakashgowinji/andro-copter), [dronezine](https://www.dronezine.it/?p=2393) |
| 5 | **IOIO-Quadcopter** (학생 프로젝트) | Android 폰 2대 (API 21+) | **폰** (PID, 자이로·가속도) | IOIO-OTG 보드 | 모터 갱신 **60 Hz**. 비행 결과 기재 없음 [미확인] | [README](https://github.com/juanjoneri/IOIO-Quadcopter/blob/master/README.md) |
| 6 | **Flyver SDK** | "좋은 Android 폰" | 폰 (= "brain") | IOIO-OTG, F330/F450 키트 | 설치 안내만, 성능 자료 없음 | [Flyver wiki](https://github.com/flyver/Flyver-SDK/wiki/2.1---How-To:-Setup-with-ARF-Kit) |
| 7 | **Captain Buzz** (Cambridge, MobiSys 2015 워크숍) | Android 폰 | **폰** (고정익 델타 글라이더 자율 조종) | **오디오 단자로 서보 PWM 직접 출력** | 글라이더 자율 비행 시연. 주기·지연 수치는 초록에 없음 [미확인] | [Cambridge talks](https://www.talks.cam.ac.uk/talk/index/58966/), [DOI 10.1145/2750675.2750682](https://unpaywall.org/10.1145%2F2750675.2750682) |
| 8 | **Embry-Riddle "Fixed-wing Autopilot on an Android Smartphone"** (SoutheastCon 2013) | Galaxy Nexus | 폰 (Paparazzi 개념 기반 설계안) | IOIO | **설계안(blueprint)** 수준, 비행 결과 [미확인] | [ERAU](https://portfolio.erau.edu/en/publications/a-blueprint-for-a-fixed-wing-autopilot-on-an-android-smartphone/), [bepress](https://works.bepress.com/patrick_currier/3) |
| 9 | **Marquette 석사논문 "Real Time Control Framework Using Android"** (Pittenger) | Android 폰 | 폰 (비행 계획·촬영) | [미확인] | 초록: 실시간 제어에는 ">10 Hz 주기 프로세스가 시간 안에 센서를 읽고 반응"해야 하며, 여러 앱이 도는 소비자 폰에서는 어렵다 → 구현 방법 제시. 수치는 본문(PDF 403로 못 읽음) | [Marquette](https://epublications.marquette.edu/theses_open/178/) |
| 10 | **Flone** (Aeracoop, 2013 예술 프로젝트 → 3.0) | Android 폰 | **별도 보드** (1.0 MultiWii/Arduino, 3.0 Naze32). 홍보문은 "폰이 FC"라 하나 제작 설명서는 별도 FC | Bluetooth (폰 = 조종기 "Flone Remote") | 폰은 조종·탑재물 역할 | [Instructables 1.0](https://www.instructables.com/Flone/), [Flone 3.0](https://instructables.com/Flone-30), [flone-android](https://github.com/fewlaps/flone-android) |
| 11 | **PhoneDrone** (Kickstarter, xCraft) | 폰을 기체에 끼움 | 기사에 명시 없음 [미확인] | — | 출시·성과 기록 없음. 댓글: "안정화는 전용 칩에, 폰은 카메라·GPS만" | [Flite Test](https://flitetest.com/articles/phonedrone-allows-your-smart-phone-to-fly) |
| 12 | **AndroPilot / DroidPlanner** (2012–13) | Android 태블릿·폰 | **ArduPilot FC (APM/Pixhawk)** | USB 텔레메트리 모뎀 | 폰 = 지상국(GCS)일 뿐. 5만+ 설치, 2017 이후 갱신 없음 | [Users Guide](https://github.com/geeksville/arduleader/wiki/Andropilot-Users-Guide), [ArduPilot 역사](https://ardupilot.org/plane/docs/common-history-of-ardupilot.html) |
| 13 | **Qualcomm Snapdragon Flight** (APQ8074 / SD801, 단종) | 폰용 칩 계열 보드 (폰 아님) | **Hexagon DSP + QuRT RTOS** 에서 PX4 실행, Linux 쪽과 `qshell`로 연결. MPU-9250 SPI, UART ESC | DSP 쪽 UART ESC | PX4 공식 지원했다가 단종. PX4 포럼: SPI/I2C/UART 드라이버는 DSP 쪽만 가능, 단 **추정기·자세 제어는 DSP로 옮기기 어려워 Linux 쪽에 둔 경우도 있었다**(공식 문서는 "비행 스택이 DSP에서 돈다") → 버전마다 다름 | [PX4 v1.12 문서](https://docs.px4.io/v1.12/en/flight_controller/snapdragon_flight), [PX4 포럼](https://discuss.px4.io/t/snapdragon-flight-dsp-vs-cpu-modules/8714), [ATLFlight PX4](https://github.com/ATLFlight/ATLFlightDocs/blob/master/PX4.md) |
| 14 | **Qualcomm Flight Pro** (APQ8096 / SD820) | 보드 | Hexagon 680 DSP 센서코어 → ESC 보드 | DSP 인터페이스 | VOXL의 전신 | [CNX Software](https://www.cnx-software.com/2018/12/21/intrinsyc-qualcomm-flight-pro-development-kit-drones-robotics/) |
| 15 | **ModalAI VOXL 2** (QRB5165, 현행) | 보드 (Ubuntu 18.04) | **센서 DSP(SLPI) 위 QuRT** 에서 PX4 대부분 실행, Linux엔 나머지. ArduPilot도 같은 DSP 자리에서 실행(메인라인) | J18 ESC UART (SLPI 소유) | 상용. ArduPilot은 소형~중형 쿼드 4종 + 소형 고정익 1종 비행 시험. DSP의 SPI 하나는 온보드 IMU에 고정 | [PX4 VOXL 2](https://docs.px4.io/main/en/flight_controller/modalai_voxl_2.html), [ModalAI 외부장치](https://docs.modalai.com/voxl2-external-devices/), [VOXL ArduPilot](https://docs.modalai.com/voxl-ardupilot/), [PX4 dev guide](https://docs.modalai.com/voxl-px4-developer-guide-0_9) |
| 16 | **DJI (MSDK 앱 구조)** | 폰/스마트 조종기 | **기체 안 FC** | 무선 링크 | 앱은 Virtual Stick 명령을 **5–25 Hz**로 보내야 함(너무 뜸하면 링크 끊김으로 보고 제자리 호버). Mavic 3E/MSDK 5.10에서는 DJI 지원팀이 "약 10 Hz, 변경 불가" 답변 | [DJI MSDK 소개](https://developer.dji.com/mobile-sdk/documentation/introduction/mobile_sdk_introduction.html), [Virtual Stick 문서](https://developer.dji.com/iframe/mobile-sdk-doc/ios/Categories/DJIFlightController(VirtualStickControlMode).html), [DJI 포럼](https://sdk-forum.dji.net/hc/en-us/community/posts/41143098044185-Android-MSDK-V5-10-0-Virtual-Stick-Mode-Control-Frame-Rate-Of-DJI-Mavic-3E) |
| 17 | (참고) **STRaND-1 / NASA PhoneSat** | Nexus One | 1단계는 위성 자체 자세 제어 컴퓨터, 폰 인계는 "모든 시스템 정상 확인 후" 계획 | — | 궤도상 폰 자세 제어 결과는 찾지 못함 [미확인] | [SSTL](https://sstl.co.uk/media-hub/latest-news/2013/phonesat-strand-1-successfully-launched-into-orbit), [NASA NTRS](https://ntrs.nasa.gov/citations/20100039575) |

---

## 3. 숫자로 본 "폰 앱의 실시간성"

### 3.1 Android 규정·API가 보장하는 것 (상한이 아니라 "권장")
| 항목 | 값 | 출처 |
|---|---|---|
| 연속 센서 지터 (CDD) | 연속 이벤트 타임스탬프 간격 표준편차 **< 3% "SHOULD"** (필수 아님) | [CDD 7.3 sensors](https://os.unplugged.com/werunplugged/unplugged-vendor/blame/branch/main/compatibility/cdd/7_hardware-compatibility/7_3_sensors.md), [CDD 변경](https://android.googlesource.com/platform/compatibility/cdd/+/8e8a1dc%5E%21/) |
| 센서 첫 표본 | 활성화 후 400 ms + 2×주기 이내 (MUST) | 같은 곳 |
| 일반 앱 센서 상한 (Android 12+) | **200 Hz**, 넘으려면 `HIGH_SAMPLING_RATE_SENSORS` 권한 (설치 시 자동 허가) | [Qt 호환 문서](https://doc.qt.io/qt-6/compatmap.html), [Expo 문서](https://docs.expo.dev/versions/v57.0.0/sdk/sensors.md) |
| Sensor Direct Channel | 공유 메모리로 직접 받음. `RATE_VERY_FAST` 명목 **800 Hz**, 실제 명목의 **55–220%(440–1760 Hz)** 허용 | [SensorDirectChannel](https://developer.android.com/reference/android/hardware/SensorDirectChannel) |
| 실시간 스케줄링 | 일반 앱(untrusted_app)은 **SCHED_FIFO 불가** (CAP_SYS_NICE 또는 특권 SELinux 도메인 필요). 오디오(AAudio) 콜백 스레드만 시스템이 FIFO를 줄 수 있고 그것도 보장 아님 | [Monado 소스 주석](https://monado.pages.freedesktop.org/monado/u__android_8h_source.html), [AOSP 오디오 지연 설계](https://source.android.com/devices/audio/latency_design.html) |

### 3.2 실측 (Pixel 4, 일반 Java 앱, Polito 2021)
| 켠 기능 | 평균 센서 주기 [ms] | 평균 센서 지연 [ms] |
|---|---|---|
| 자세 제어만 | 4.93 | 5.73 |
| + MAVLink 지상국 | 4.94 | 5.79 |
| + 영상 320×240 | 4.99 | 5.94 |
| + MAVLink + 영상 320×240 | 5.01 | 5.95 |
| + MAVLink + HD 720p 영상 | 5.15 | 6.10 |

- 위 표는 PDF 표의 열 정렬이 깨져 있어 행 순서를 본문 설명("영상이 큰 영향, HD에서 급증")에 맞춰 다시 맞춘 것이다 [추정 — 원 그림 확인 권장].
- 평균이 작아 보여도 **표본이 빠지면 주기가 10–15 ms로 튀고, 지연에도 spike가 있다**. 평균보다 **최악값**이 자세 루프 안정성을 결정한다.
- NDK(C++) 센서 API도 Java와 같은 경로라 지연 개선 없음.
- GC가 앱을 "말 그대로 멈춘다" — 메모리 많이 쓰는 기능(영상)을 켤 때 큼.
- 출처: [Polito 논문 PDF](https://webthesis.biblio.polito.it/19092/1/tesi.pdf) 3.2절, 8.3절, 9장.

### 3.3 포럼 의견 (측정값 아님)
- ArduPilot 포럼: "일반 OS 위 앱은 실시간 처리를 보장 못 함, OS를 크게 고쳐야", "센서 한 벌뿐 → 이중화 없음", "싼 전용 FC가 있는데 왜?" — [discuss.ardupilot.org](https://discuss.ardupilot.org/t/use-a-smartphone-as-flight-controller/10454)
- Chief Delphi: "Android에서 100 Hz 넘는 저지터 실행은 어렵다" (의견) — [chiefdelphi](https://www.chiefdelphi.com/forums/showthread.php?p=1592721)
- GameDev.net: "폰이 비행 계산을 하면 지연이 너무 큼, 실시간 FC + 폰은 텔레메트리" — [gamedev.net](https://www.gamedev.net/forums/topic/670443-drones/5244184/?page=1)
- RobotShop 포럼: 폰 USB와 ESC 사이에 보드가 반드시 필요 — [RobotShop](https://community.robotshop.com/forum/t/android-phones-as-flight-computers/24242)

---

## 4. "FC처럼 그것만 동작하게 하는 모드"가 있나 — 사례에서 본 답

| 방법 | 무엇을 해 주나 | 실시간성에 주는 효과 | 근거 |
|---|---|---|---|
| Lock Task / 전용 기기(키오스크, COSU) 모드 | 앱 하나만 화면에 고정, 홈·최근 앱 숨김 | **없음**. 사용자 조작 차단용. 스케줄링·지연 보장 문서 없음 | [Android 전용 기기](https://developer.android.com/work/cosu), [AOSP cosu](https://android.googlesource.com/platform/frameworks/base/+/dc24f93/docs/html/work/cosu.jd) |
| 고샘플링 권한 + Sensor Direct Channel | 200 Hz 상한 해제, 400–800 Hz급 공유 메모리 전달 | 주기는 빨라지나 **보장은 아님**(55–220% 허용). Polito는 시도했으나 당시 구현 못 함 | 3.1절 |
| 루팅·커스텀 커널(PREEMPT_RT 등) | SCHED_FIFO, CPU 고정 | 가능성 있으나 **S24는 Knox/부트로더 잠금**으로 현실성 낮음 [추정]. 사례 중 이것으로 비행한 것 찾지 못함 | Polito 9장 "OS 핵심부를 고쳐야" |
| 센서 허브(CHRE nanoapp) | AP 깨우지 않고 저전력 코어에서 네이티브 코드 실행 | 실시간에 가장 가까운 자리지만 **"임의의 서드파티 앱에는 열려 있지 않음, 시스템 신뢰 앱만"** | [AOSP CHRE](https://source.android.com/docs/core/interaction/contexthub) |
| Hexagon DSP (Snapdragon판만) | Snapdragon Flight/VOXL이 PX4를 돌리는 자리 | 보드 제조사는 가능. 소비자 폰에서는 **DSP 프로그래밍이 OEM·소수 업체에 라이선스, 일반 앱은 불가**, Pixel은 SELinux로 DSP RPC 차단. SM8150 이후 cDSP "unsigned PD"는 계산 오프로드용(보안 HW 접근 불가)이고 센서·UART가 붙은 SLPI가 아님 | [보안 분석](https://sia.hackernoon.com/uncovering-the-vulnerabilities-of-qualcomm-dsp), [커널 FastRPC 패치](https://lkml.iu.edu/hypermail/linux/kernel/2112.1/01770.html), [unsigned PD 글](https://aijishu.com/a/1060000000265181) |

결론: **"FC 모드"는 없다.** 폰 회사·칩 회사가 보드로 만들 때(VOXL)만 DSP에 실시간 부분을 넣을 수 있고, 앱 개발자는 위 1–2번까지가 한계.

---

## 5. S24의 DSP/NPU를 앱이 실시간 용도로 쓸 수 있나

- **기종 갈래**: S24/S24+는 미국·캐나다·중국·대만·홍콩 등은 Snapdragon 8 Gen 3 for Galaxy, 그 밖(한국 포함으로 보임 [추정])은 **Exynos 2400**. S24 Ultra는 전 지역 Snapdragon. — [Android Authority](https://androidauthority.com/samsung-galaxy-s24-snapdragon-vs-exynos-countries-3402659), [9to5Google](https://9to5google.com/2024/01/17/samsung-galaxy-s24-exynos/), [Notebookcheck](https://www.notebookcheck.net/Exynos-2400-to-power-most-Galaxy-S24-and-Galaxy-S24-variants-globally-Galaxy-S24-Ultra-to-use-Snapdragon-8-Gen-3-exclusively.757797.0.html). **사용자 폰의 정확한 모델(SM-S921N 등) 확인 필요 [확인 필요].**
- **Exynos 2400 NPU/DSP**: Samsung Neural SDK는 외부 개발자 제공 중단, NNAPI는 Android 15부터 사실상 폐기 → 남은 길은 LiteRT(GPU 델리게이트) 정도. 이건 **신경망 추론 가속**이지 주기 보장 제어 루프 실행 장치가 아니다. — [Android Authority](https://www.androidauthority.com/p-3632115), [Samsung 개발자 포럼](https://forum.developer.samsung.com/t/any-plans-for-a-third-party-npu-sdk-or-nnapi-support/23940), [wikidocs(블로그)](https://wikidocs.net/336091)
- **Snapdragon판 Hexagon**: 4절대로 일반 앱에서 센서 DSP(SLPI) 코드 실행은 불가. cDSP에 계산 오프로드(FastRPC)는 가능할 수 있으나 호출 자체가 AP 스케줄링을 거치므로 지터 문제는 그대로 [추정].
- 결론: **NPU/DSP는 영상 인식(착륙장 인식 등) 가속용으로는 쓸 여지가 있고, 자세 제어 루프 용도로는 쓸 수 없다.** 자세 루프는 STM32H7에.

---

## 6. 교훈 (이 프로젝트에 대한 시사점)

1. **폰-only FC 사례는 "날았다"까지는 있다** — 단 0.35–1 kg 소형 쿼드, 짧은 수동 비행, 고도·위치 제어 미검증, 고장 대응 없음. 9 kg VTOL·전환 비행에 옮길 근거는 아니다.
2. **폰 센서 경로 지연 ≈ 6 ms + spike, 주기 5 ms가 가끔 10–15 ms** (Pixel 4 실측). 고속 내부 루프(각속도 400 Hz–1 kHz 급)에는 부족하고, **외부 루프(자세 목표·항법 10–50 Hz)** 에는 충분한 수준 [추정]. → CR-E1 분업(폰 = 항법/임무, STM32H7 = 각속도·자세 루프)이 맞다.
3. **영상·통신을 켜면 제어 타이밍이 나빠진다** (Polito: HD 영상 시 지연 +0.37 ms 평균, 표본 손실 증가). 폰이 영상 처리도 하면 폰에서 나가는 명령 주기가 흔들린다는 전제로 MCU를 설계한다.
4. **MCU 쪽 감시(watchdog)는 필수.** Polito는 32 ms 무신호 시 Arduino가 비상 동작. DJI도 Virtual Stick이 끊기면 호버. → STM32H7에 "폰 명령 타임아웃 → 자체 자세 유지/호버/착륙" 모드 필요 (값은 [확인 필요]).
5. **상용 제품(VOXL, Snapdragon Flight)조차 실시간 부분을 DSP+RTOS로 분리**했다. 폰에서 같은 분리를 하는 게 막혀 있으므로 STM32H7가 그 DSP 역할을 맡는 셈이다.
6. **"키오스크/전용 기기 모드"는 다른 앱 실행을 막을 뿐 실시간 보장은 없다.** 쓰려면 화면 고정·알림 끄기·업데이트 끄기 같은 *방해 줄이기* 용도로만 기대한다.
7. 레딧 원문은 이 환경에서 읽지 못했다. 필요하면 사용자가 브라우저로 r/diydrones, r/Multicopter에서 "phone flight controller"를 찾아 확인할 것.

## 7. 못 찾은 것 / 남은 일
- Penn(Galaxy S5) 논문 본문의 제어 주기·루팅 여부·자세 루프 위치 세부 [미확인].
- Bremen 논문 본문의 지연 ms 값 [미확인].
- 9 kg급 또는 VTOL/고정익 전환에서 폰을 자세 제어에 쓴 사례 [찾지 못함].
- S24 실기에서 `HIGH_SAMPLING_RATE_SENSORS` + Direct Channel 지터 직접 측정 — 하면 이 표의 Pixel 4 값을 S24 값으로 바꿀 수 있음.
