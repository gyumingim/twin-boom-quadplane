# 안드로이드를 "FC 전용 기기"로 쓸 수 있나 — 커뮤니티·포럼 조사

작성: 2026-10-13 (조사 담당 서브에이전트). 질문: "스마트폰에 어떤 모드를 켜면 FC처럼 그것만 동작하게 할 수 있나?"
맥락: Galaxy S24(한국판 Exynos 2400 가능성) = 두뇌, STM32H7 = 자세 제어 (CR-E1).

> **레딧 접근 불가 고지**: WebFetch가 reddit.com을 차단하고(“unable to fetch from www.reddit.com”), 검색 엔진에서도
> r/diydrones·r/Multicopter·r/ArduPilot 스레드가 나오지 않았다. 그래서 **ArduPilot 포털(discuss.ardupilot.org), DIYDrones,
> RobotShop 포럼, GitHub, 안드로이드 공식 문서, 논문**으로 대신했다. 레딧 의견은 이 문서에 들어 있지 않다.

---

## 1. 결론 먼저 (한 줄씩)

1. **"켜면 FC처럼 그것만 도는 모드"는 없다.** 있는 것은 *화면·앱 잠금* 모드(Lock Task / 키오스크, 삼성 Knox ProKiosk, 앱 고정)뿐이고, 이것은 **사용자가 다른 앱으로 못 나가게 할 뿐 리눅스 커널의 스케줄링·지연을 실시간으로 만들어 주지 않는다.**
2. 실제 측정·경험담은 모두 같은 방향: **일반 안드로이드 앱 루프는 평균은 맞지만 가끔 수십~수백 ms 늦는다.** (아래 수치표)
3. 실시간에 가깝게 하려면 루트 + 커스텀 커널(PREEMPT_RT)이 필요한데, **삼성은 One UI 8부터 부트로더 잠금 해제를 전 세계적으로 없앤 것으로 보도됨** → S24에서는 사실상 막힌 길 (확인 필요).
4. 폰으로 날린 사례(Penn GRASP + Qualcomm, AndroCopter)는 있지만, 소형(0.75 kg급) 실험기이거나 "루프가 20 ms 넘게 늘어진다"는 보고가 붙어 있다. 커뮤니티의 반복된 권고는 **"폰은 상위 두뇌(항법·영상·통신), 자세 루프는 별도 MCU"** — 지금 프로젝트의 폰+STM32H7 구조와 같다.

---

## 2. "전용 기기 모드" — 무엇이 있고 무엇을 해 주나

| 방법 | 하는 일 | 실시간성에 주는 효과 | 출처 |
|---|---|---|---|
| **Lock Task 모드 (Android 5.0+)** | DPC(기기 관리 앱)가 허용한 앱 하나로 기기를 잠금. 홈·최근 앱·알림·전원 메뉴 숨김. 완전 관리 기기(Device Owner) 등록 필요 | **없음** (UI 잠금) | https://developer.android.com/work/dpc/dedicated-devices/lock-task-mode |
| **삼성 Knox ProKiosk / Knox Manage 키오스크** | 앱 하나·몇 개로 제한, 상태바·퀵패널·홈 제어. 해제가 까다로움(프로필 해제 후에도 남는 경우, 공장 초기화 필요했던 이력) | **없음** | https://docs.samsungknox.com/dev/knox-sdk/features/system-integrators/customization/knox-customization/ , https://docs.samsungknox.com/admin/knox-configure/how-to-guides/profiles/configure-prokiosk-mode/ |
| **앱 고정(App pinning)** | 설정에서 켜는 임시 고정. 관리 등록 불필요 | **없음**, "임시·저보안용" | https://airdroid.com/mdm/android-single-app-mode |
| **Foreground service + 배터리 최적화 제외 + 화면 켜 둠** | Doze/App Standby로 앱이 멈추거나 수 분~수 시간 늦춰지는 것을 막음 | **필수지만 '최소 조건'일 뿐**. Doze는 응답을 "1~2시간 늦추거나 아예 안 오게" 할 수 있다고 정리됨 | https://hackmag.com/mobile/android-realtime |
| **HIGH_SAMPLING_RATE_SENSORS 권한** | Android 12+는 가속도·자이로·지자기 앱 수신을 **200 Hz로 제한**; 이 권한(일반 권한, 설치 시 자동 허용)으로 해제 | 센서율 상한만 풀림 | https://docs.expo.dev/versions/v54.0.0/sdk/sensors/ , https://doc.qt.io/qt-6.12/compatmap.html |
| **SensorDirectChannel (API 26+)** | 센서값을 공유 메모리로 직접 받음. RATE_VERY_FAST 명목 800 Hz, **허용 범위 440~1760 Hz(55~220%)** | 전달 경로 단축 (지연 수치는 문서에 없음) | https://developer.android.com/reference/android/hardware/SensorDirectChannel |
| **SCHED_FIFO 스레드** | 오디오 FastMixer 같은 시스템 구성요소는 SCHED_FIFO로 돔. 그러나 **일반 앱은 CAP_SYS_NICE/특권 SELinux 도메인이 없어 SCHED_FIFO를 못 얻는다**(Monado 소스 주석, AOSP로 재확인 필요) | 루트 없이는 불가 | https://source.android.com/docs/core/audio/latency/design , https://monado.pages.freedesktop.org/monado/u__android_8h_source.html |
| **루트 + PREEMPT_RT 커널** | 학계에서 Android 2.2/4.2(x86)에 RT 패치 + Dalvik 수정으로 "산업용 리눅스와 같은 자릿수의 스케줄링 편차" 보고 | 효과 있음, 그러나 **폰용 실제 빌드 사례(XDA)는 검색에서 못 찾음** | https://www.embedded.com/?p=4429113 , https://osadl.org/?id=1732 |
| **리눅스 폰 OS (postmarketOS 등)** | 메인라인 커널 지향. 2021년 기준 300+ 기기 부팅, 그중 89개 완전 메인라인 | S24 지원 여부는 위키 접근 차단으로 **확인 못 함**; 최신 플래그십은 보통 지원이 늦다(추정). 드론/실시간 사례 못 찾음 | https://tuxphones.com/postmarketos-2021-linux-300-phones-glacier-powervr/ |

**S24 특유의 걸림돌**: One UI 8 펌웨어에 `androidboot.other.locked=1`이 들어가 "OEM 잠금 해제" 토글이 사라졌다는 XDA 기여자 분석이 보도됨(미국 외 지역 포함). 삼성 공식 확인은 보도 시점에 없었음 → 루트·커스텀 커널·postmarketOS 경로는 **S24에서는 막혔다고 보고 계획**하는 것이 안전. [확인 필요: 사용자의 S24 펌웨어 버전]
- https://9to5google.com/2025/07/26/samsung-galaxy-one-ui-8-bootloader-unlock/
- https://www.androidauthority.com/samsung-bootloader-unlocking-disabled-one-ui-8-3581366

---

## 3. 사람들이 실제로 잰 수치

| 출처 (연도) | 기기·조건 | 측정 결과 |
|---|---|---|
| AndroCopter, DIYDrones (2013) | Nexus 4, 무루트 순정, 폰이 IMU+제어, Arduino ADK가 ESC 구동 | 목표 루프 주기 **5 ms**, 실제로 **일부 루프 20 ms 초과**. 저자: "가장 큰 문제는 실시간이 아님" |
| Kołek, *Automatyka* 17(2) (2013) | Java `Timer` 50 ms 주기, 하루 동안 폰 일상 사용 중 | 평균 **49.999 ms**, 표준편차 **1.51 ms**, **250 ms 넘는 간격** 발생 (통화·인터넷 연결·특정 앱 실행과 겹침). 실시간 확장 없이 표준 함수만 사용 |
| Nugent & Esmonde, IJACSA 6(3) (2015) | 가속도계 수신 간격 (앱 기준) | FASTEST: 평균 **5.06 ms, 지터 4 ms(≈80%)**, "20 ms 간격 뒤 2~3개가 몇 ms 안에 몰려 옴". GAME: 평균 20.6 ms, 지터 **7.8 ms**. 블루투스 왕복: 앱 단에서 **페이로드당 약 10 ms 오버헤드**, 지터 3~4 ms. 저자 결론: "신뢰 가능한 샘플링 한계 14 Hz" |
| arXiv 2110.06363 (2021) | Poco F1(SD845), Pixel 4A, Moto G5. **센서 타임스탬프 기준** 10,000개 | 하드웨어 타임스탬프 간격 지터는 작음: 가속도 <1~2.5%, **자이로 <2~5%**. 단 요청 주기와 실제 주기가 최대 40% 다름(기기·센서칩별) |
| Android CDD | 연속 센서 권고 | 타임스탬프 지터 **3% 미만 권고(SHOULD)** — 보장 아님 |
| RTDroid, MobiSys (2014) | Nexus S 등에서 RT 확장 안드로이드 | RT Looper/Handler 지연 22~50 µs(데스크톱 시험), "CPU 주파수 변경이 지터·데드라인 실패를 부름" |
| LKML 메일링 리스트 참고 (PREEMPT_RT, Cortex-A53 보드) | cyclictest | 평균 3 µs, 최대 72 µs (폰 아님, 참고용) |

**읽는 법**: 센서 칩의 *타임스탬프*는 정확한 편(수 %)이지만, **앱이 그 값을 받아 계산·출력하는 시점**은 OS 상황에 따라 ms~수백 ms 흔들린다. 자세 루프(수백 Hz, 수 ms 마감)에 필요한 것은 후자의 최악값이다.

출처:
- https://diydrones.com/profiles/blogs/androcopter-use-you-smartphone-as-an-autopilot
- https://www.researchgate.net/publication/269834543_Application_of_Android_OS_as_real-time_control_platform_Zastosowanie_systemu_Android_jako_platformy_czasu_rzeczywistego (검색 요약으로 확인, 본문 403)
- https://ftp.saiconference.com/Downloads/Volume6No3/Paper_2-Android_Application_to_Assess_Smartphone_Accelerometers.pdf
- https://arxiv.org/pdf/2110.06363
- https://android.googlesource.com/platform/compatibility/cdd/+/8e8a1dc%5E%21/
- https://www.sigmobile.org/mobisys/2014/epubMainConference/sys180-yanAFG.epub
- https://lkml.rescloud.iu.edu/1608.2/03626.html

---

## 4. 폰으로 비행 제어를 해 본 사례

| 사례 | 무엇을 폰이 했나 | 결과·코멘트 | 출처 |
|---|---|---|---|
| **Penn GRASP + Qualcomm (CES 2015, IROS 2015, IEEE RAM 2015)** | Galaxy S5(Snapdragon)에서 센싱·융합·제어·계획 모두, 카메라+IMU로 자세 추정. 기체에는 모터 컨트롤러와 배터리만 | **750 g, 지름 54 cm** 실내 쿼드. 제어 주기 수치는 공개 페이지에 없음(본문 접근 제한). Qualcomm 협업으로 일반 앱 이상의 최적화가 들어갔을 가능성(추정) | https://www.grasp.upenn.edu/projects/smartphones-power-flying-robots , https://spectrum.ieee.org/a-smartphone-is-the-brain-for-this-autonomous-quadcopter , https://ptolemy.berkeley.edu/projects/terraswarm/pubs/754.html |
| **AndroCopter (2013)** | Nexus 4가 IMU 루프·PID, Arduino ADK가 ESC 다리 | 수동 비행 성공, "다른 기체보다 조금 둔함". 루프 20 ms 초과 보고 | DIYDrones (위) |
| **Marquette 석사논문 (Pittenger)** | 안드로이드 폰을 UAV 비행관리·제어 컴퓨터로, 실시간 제어 프레임워크 | 요구: 10 Hz 넘는 주기 프로세스. 수치는 본문 PDF에 (미확인) | https://epublications.marquette.edu/theses_open/178/ |
| **Politecnico di Torino 석사논문 (2021)** | 폰이 제어기, Arduino가 모터 신호 | 결과 미확인 (초록만) | https://webthesis.biblio.polito.it/19092/ |
| **PhoneDrone (Kickstarter 2015)** | 폰을 두뇌로 쓰는 상용 시도 | 모금 실패($122,876 / $250,000) | https://www.kicktraq.com/projects/137596013/phonedrone-let-your-smartphone-be-your-personal-dr/ |
| **DroidDrone (GitHub)** | 폰은 **FC 옆 동반 컴퓨터**(USB OTG, 4G 원격). 실제 FC는 INAV/ArduPilot/Betaflight | README: "앱이 포그라운드가 아니거나 화면이 꺼지면 failsafe", GPS rescue 필수 | https://github.com/IvanSchulz/DroidDrone |
| **Andruav / Andruav_AP** | 폰 = 동반 컴퓨터(텔레메트리·영상 중계) | ArduPilot 공식 클라우드 문서에 소개 | https://cloud.ardupilot.org/andruav-index.html |
| **ArduPilot 포럼: 폰 동반 컴퓨터 (Matek F765 + Termux + MAVProxy)** | 폰은 MAVLink 중계 | 순정 커널에 USB 시리얼(CDC-ACM) 장치 노드가 없어 **커스텀 커널(CONFIG_USB_ACM=y) 빌드**로 해결 | https://discuss.ardupilot.org/t/companion-computer-out-of-an-android-phone/89633 |

---

## 5. 커뮤니티 의견 (추천 / 비추천)

비추천·주의 (다수)
- **Karl_S (ArduPilot 포럼, 2023)**: 표준 OS에서는 실시간 처리가 보장되지 않아 크게 고친 OS가 필요할 수 있다; 폰 센서는 항공기에 필요한 정밀도·갱신율이 부족할 수 있다(로버·보트는 괜찮을 수도); **센서가 한 세트뿐이라 이중화가 없다**; 싼 전용 FC가 있는데 왜 폰을 고치나. — https://discuss.ardupilot.org/t/use-a-smartphone-as-flight-controller/10454
- **Jesper Andersen (DIYDrones 댓글)**: 안드로이드로 IMU 루프를 돌리는 건 연산 부하가 변해서 "조금 위험"; 폰 GPS·지자기가 부정확하고 **지자기가 모터·ESC 간섭에 차폐되지 않음** → 외부 I2C 센서 권장. — DIYDrones AndroCopter 글
- **AndroCopter 저자**: APM을 안드로이드로 옮기기 어려운 주된 이유는 실시간 부재. — 같은 글
- **Flone 프로젝트(댓글)**: 안드로이드가 죽으면 MultiWii(별도 MCU)가 failsafe로 받도록 제안. — 같은 글
- **Cornell ECE 학생 프로젝트**: 폰을 실어도 별도 PID FC는 여전히 필요. — https://people.ece.cornell.edu/land/courses/ece4760/FinalProjects/f2018/bk285_tbs47/bk285_tbs47/bk285_tbs47/CellPhoneDroneSite.html

추천 (조건부)
- **RobotShop 포럼**: 폰에는 자이로·가속도·GPS·데이터 통신과 충분한 연산력이 있고, ESC는 USB에 붙은 Arduino류 어댑터로. — https://community.robotshop.com/forum/t/android-phones-as-flight-computers/24242
- Penn GRASP 사례는 "가능하다"는 증거지만 **1 kg 미만 실내 쿼드 + 칩 제조사 협업** 조건.

---

## 6. 이 프로젝트(9 kg VTOL, S24 + STM32H7)에 대한 시사점

1. **자세·모터 루프는 STM32H7에 두는 현재 구조(CR-E1)가 커뮤니티 권고와 일치.** 폰은 항법·임무·영상·통신(수십 Hz, 지연 허용) 담당.
2. **폰이 멈췄을 때 STM32가 혼자 안전 동작**(자세 유지 → 호버 착륙 / RTL)을 해야 한다. 근거: Kołek의 250 ms+ 간격, DroidDrone의 "화면 꺼지면 failsafe".
   폰→STM32 명령에 시퀀스 번호·타임스탬프를 넣고, STM32가 예: 100~300 ms 끊기면 failsafe [수치는 설계 시 결정, 확인 필요].
3. 폰 쪽 최소 설정 (루트 없이 가능한 것): 전용 앱 + Lock Task/Knox 키오스크(실수로 앱 이탈 방지) + Foreground service + 배터리 최적화 제외 + 화면 켜 둠 + 비행기 모드에서 필요한 무선만 + HIGH_SAMPLING_RATE_SENSORS. **이것은 "FC 모드"가 아니라 "앱이 죽지 않게 하는 모드"임.**
4. 폰 IMU를 자세 제어에 쓰지 말 것. 진동(모터 4+1개) 환경 + 지자기 무차폐 + 수신 지터. STM32 쪽 전용 IMU 사용.
5. USB 연결: 순정 안드로이드는 앱 안에서 USB Host API(usb-serial-for-android 류)로 접근 가능; 커널 tty 노드가 필요하면 커스텀 커널 → S24에서 불가. 측정된 안드로이드 USB 왕복 지연 수치는 **찾지 못함** → 실기 측정 필요(루프백 시험).
6. 루트·PREEMPT_RT·postmarketOS 경로는 S24에서 부트로더 잠금 해제가 막혀 있을 가능성이 높아 **계획에서 빼는 것이 안전**(One UI 7 이하 펌웨어 유지 여부는 [확인 필요]).

---

## 7. 찾지 못한 것 / 한계
- 레딧 스레드 원문 (접근 차단).
- 최신 플래그십(S24급)에서 앱 단 제어 루프 지터를 잰 공개 수치. 위 수치는 2013~2021년 기기. 최신 기기는 더 빠르지만 **최악값(꼬리)** 이 줄었다는 근거는 없음 → 직접 측정 권장 (SensorEvent 타임스탬프 vs `System.nanoTime()` 도착 시각 히스토그램, 최대값 위주).
- Penn GRASP 논문의 제어 주기, Kołek·Pittenger 논문 원문 수치 일부 (본문 접근 403/로그인).
- PREEMPT_RT를 실제 안드로이드 폰에 올린 XDA 사례.
