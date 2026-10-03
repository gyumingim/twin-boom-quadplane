# 3D 프린트·오픈소스 고정익/VTOL 프로젝트 조사 (2026-10-04)

대상: 우리 기체 (트윈붐 4+1 쿼드플레인, 1.8 m, 약 3.3 kg, LW-PLA/PETG + 카본 튜브, SD7062 직사각 고익, 역U 꼬리, ArduPilot, 정찰 페이로드)
목적: 다른 프로젝트의 빌드 문서에 무엇이 들어 있는지 보고, 우리 빌드 패키지에 빠진 것을 찾는다.

---

## 1. 프로젝트별 정리

### 1) Flightory Stork + Stork VTOL Pack (가장 유사한 기준)
- 링크: https://flightory.com/product/stork-vtol-pack/ , 매뉴얼 PDF https://flightory.com/wp-content/uploads/2026/04/STORK-USER-MANUAL-VTOL.pdf , 기본형 매뉴얼 https://flightory.com/wp-content/uploads/2026/04/STORK-USER-MANUAL.pdf
- 구성: 4+1 쿼드플레인, 1620 mm, 날개면적 31 dm², S3021, MAC 195 mm, AR 8.3, AUW 1400~3100 g, 순항 50~70 km/h, 날개하중 45~100 g/dm², CG = 날개 뿌리 앞전에서 47 mm (약 24% MAC). 붐 10x10 mm 각형 카본 500 mm, 리프트 F90 1300KV + 7인치, 푸셔 2812 910KV + 9~10인치, 4S~6S.
- 문서 구성: 기체 제원 표 → VTOL 변환 개요(교체 부품을 빨간색 표시) → 권장 전자장비(VTOL 추가분은 파란색) → 액세서리 BOM(튜브 길이·직경, M3 인서트 35개, 나사 길이별 개수, 접착제 종류) → 파워트레인 선택(4S/6S 비교, 실측 순항 스로틀 50% 미만) → 프린트 설정 → 모디파이어 → 부품표(부품별 재료) → 부품별 출력 방향/인필 그림 → 조립 → 배선도(채널 할당 포함, 큰 PDF 별도) → ArduPilot 파라미터 문서(.param, Discord 배포).
- 배울 점:
  - **모디파이어 STEP 제공**: 모터 마운트, 서보 부위, 스키드 부위, 붐 결합부에 별도 솔리드를 주고 슬라이서에서 그 영역만 벽 2~3개, 인필 5~10%로 올린다. LW 단일벽 구조의 국부 보강 표준 방법.
  - **부품별 재료/인필 지정**: 모터·붐 마운트는 PC 80~100% grid, 배터리 패드 PC/PETG 20~100%, 핀팁은 PC/PETG/TPU.
  - **붐 정렬 지그(BOOM MOUNT GUIDE)**: 튜브를 지그에 끼워 끝에서 150 mm 기준으로 마운트 위치와 케이블 구멍 위치를 표시. 구멍은 한쪽 벽만 절단(튜브 약화 경고). 붐 마운트는 느린 경화 에폭시로 카본에 접착.
  - 각형 튜브는 내부가 원형인 것을 권장, 벽 1 mm 이하 얇은 각형 튜브 금지.
  - 모터 배선: 모터→3.5 mm 불릿→날개 내 연장선→날개 뿌리 커넥터→ESC. 날개 분리·정비가 가능한 모듈식 배선.
  - 튜브 끼움 공차가 헐거우면 덕트테이프로 보정.
  - 서보는 장착 전에 서보 테스터로 중립을 잡고 혼을 맞춘다.
  - 스키드는 PC로 3000 g까지 시험했다고 명시(검증 하중을 숫자로 표기).
  - 파라미터 파일은 "그대로 쓰지 말 것, 출력 매핑과 캘리브레이션 필수" 경고와 함께 각 파라미터 설명 제공.

### 2) Flightory 프린트 설정 페이지
- 링크: https://flightory.com/lw-pla-print-settings/
- 내용: 필라멘트 브랜드별 노즐온도/유량 표(예: Bambu PLA Aero 260 °C/0.55, ColorFabb LW-PLA 267 °C/0.6, eSUN 250 °C/0.52, LW-ASA 255 °C/0.53), 벽 1, 상하 3층, 동체 gyroid 3~6%, 날개 2D(lateral) lattice 3~6%, 건조 LW-PLA 55 °C 8 h / ASA Aero 80 °C 8 h, 리트랙션(다이렉트 0.2 mm, 보우덴 2~5 mm).
- 배울 점: **필라멘트별 표 + 건조 조건**을 문서에 넣는다. 필라멘트/프린터를 바꿀 때마다 시험 출력 권장.

### 3) Eclipson (Model X UAV, E-VTOL-1, Step by Step)
- 링크: https://www.eclipson-airplanes.com/modelx-uav , https://www.eclipson-airplanes.com/e-vtol-1 , https://www.eclipson-airplanes.com/stepbystep , 포럼 https://discuss.ardupilot.org/t/eclipson-e-vtol-3d-printable-dual-motor-tailsitter/80324
- 구성: Model X 2000 mm, 38 dm², 출력 무게 860 g, 이륙 1400~1800 g, 실속 28 km/h. E-VTOL-1은 2모터 테일시터.
- 문서: STL + **G-code 직접 제공** + 배치도/출력 파라미터 그림 + "출력 전 반드시 읽기" 문서 + 조립 가이드 + 필요 필라멘트량(LW-PLA 350 g / PLA 500 g / TPU 10 g). E-VTOL Step by Step은 납땜→펌웨어→무선 채널→Q 파라미터→가속도계 6면→무선 캘리브레이션→서보 출력→비행모드→컴퍼스(야외)→프롭 없이 반응 확인→비행 순서.
- 배울 점:
  - "배터리가 300 g 미만이면 기수에 납 추가" 같은 **배터리 무게별 CG 보정 안내**.
  - FC는 조립 마지막 단계까지 기체 밖에 두고 캘리브레이션(접근성).
  - 프롭 없이 모든 출력 반응 확인을 별도 단계로 둔다.
  - 포럼 교훈: 조종면 포화(서보 암 연장, 빠른 디지털 서보), 하강 속도 제한 Q_WP_SPEED_DN/Q_PILOT_SPEED_DN 계열 보수적 설정, 요 I 증가, **줄로 묶은 시험 스탠드(test gimbal)** 에서 호버 시험 후 자유비행, CG는 안전한 범위 내에서 단계적으로 뒤로.
  - 충격부와 모터 마운트에 TPU 95A로 진동 감쇠.

### 4) Planeprint
- 링크: https://www.planeprint.com/print , https://www.planeprint.com/
- 문서: 모델별 매뉴얼(구매 전 무료 공개), 프로파일 P3(Cura 4.12.1 Surface mode)/P5(LW-PLA gyroid 6%, 벽 1, 리트랙션 0.1 mm, 유량 40~50%, 240 °C).
- 배울 점:
  - **시험 출력 부품 "Wingtest v1.7"**: 적은 필라멘트로 설정을 먼저 검증.
  - **필라멘트 직경을 여러 곳 실측해 슬라이서에 입력**.
  - 어셈블리 종류별로 별도 프로파일 저장.
  - "항상 최신 매뉴얼을 받을 것" → 문서 버전 관리.

### 5) 3DLabPrint (LW 시리즈 매뉴얼)
- 링크: https://www.manualslib.com/manual/2100328/3dlabprint-Lw-Planes-Series.html
- 문서: 프린터 체적, 노즐, 압출 배율 0.5, 리트랙션 끔, 부품 번호(L1~L3, F1~F4) 기반 접착 순서, 정렬용 락 구조, CA+활성제.
- 배울 점:
  - **CG 표기를 mm로 + 첫 비행은 표기보다 5 mm 앞으로(기수 무겁게)**.
  - 첫 비행용 송신기 익스포 80% 권장.
  - 꼬리 날개 직각 확인을 명시적 단계로.

### 6) MiniHawk-VTOL (GitHub, 대학 연구용)
- 링크: https://github.com/StephenCarlson/MiniHawk-VTOL
- 구성: 3모터 틸트 트라이콥터, 800 mm, 15.6 dm², AUW 1000~1200 g(PLA 프레임 약 460 g), 순항 19 m/s.
- 문서: BOM(전자/하드웨어 분리), 부품별 레이어/벽/인필 표, 슬라이서 3MF, **CG 28 mm (허용 26~30 mm), 33 mm 이후 정안정 상실**, 3단계 조립(구조→링키지/서보→전자), **6단계 비행시험(호버 PID → … → 자동 미션)**, 전체 .param 파일, 모터 회전 방향 표, 릴리스 버전(v1.0 결함 → v2.x 해결) 이력.
- 배울 점:
  - CG를 **공칭값 + 허용범위 + 한계값** 세 개로 문서화.
  - 비행시험을 단계별 진입 조건과 함께 문서화.
  - "알려진 문제" 섹션(역천이 시 기수 숙임, 핫멜트 서보 장착의 한계, 리빙 힌지 보강).
  - 프롭 회전 방향을 자기 조임 방향으로 선택.
  - 하드웨어 CC BY-NC-SA, 설정 GPL 등 라이선스 분리.

### 7) Peregrine VTOL (GitHub)
- 링크: https://github.com/Bennyco86/peregrine-vtol
- 구성: 4모터 테일시터, 460 mm, 6S, ASA/PA-CF.
- 문서 구조: `cad/step`, `docs/WIRING.md`, `software/SETUP.md`, `software/ardupilot/*.param`, `BOM.md`(구매 링크), `images`(CFD), 라이선스.
- 배울 점:
  - **CAD 안에 배선까지 색상별로 모델링**(모터 주황, 배터리 빨강, UART 노랑 등) → 배선 공간 간섭을 미리 확인.
  - "모든 케이블, 커넥터, 패드, 경로"를 표로.
  - 프로젝트 상태를 정직하게 표기(파라미터 미비행 검증, 실측 무게 미정 등) → 우리도 "검증됨/미검증" 상태 표기 필요.
  - 베이오넷 트위스트락으로 250 mm 베드 대응.

### 8) eXplora VTOL (GitHub)
- 링크: https://github.com/robustini/eXploraVTOL
- 구성: 테일시터, PLA/ABS/TPU, Onshape CAD 공개.
- 배울 점: **보강 위치가 들어간 3MF 슬라이서 프로젝트**를 배포(Cura 사용자는 수동 보강 필요하다고 명시). 시뮬레이션 모델(SITL용) 포함. 패스너 미포함 BOM은 "잠정"이라고 표기.

### 9) openSAR.net sUAS (ArduPilot 포럼)
- 링크: https://discuss.ardupilot.org/t/opensar-nets-free-3d-printed-suas/80763
- 구성: 수색구조용 3D 프린트 테일시터, 열화상 카메라, LW-PLA 0.6 mm 노즐/0.3 mm 레이어/gyroid 9%.
- 교훈(가장 실전적):
  - 초기 기체가 강성 부족으로 전진비행 중 추락 → **4 mm 로드를 6 mm로**, 날개-동체 결합 방식 변경, 배터리 위치를 구조 관점에서 재설계 (Rev1 → Rev8).
  - 호버는 성공했지만 전진비행에서 CG 문제 발견 → 로그 분석으로 재밸런스.
  - 시험 단계: 줄 묶은(tethered) 안정성 시험 → 자유 호버(stabilize) → 천이.
  - 프린터 쪽: 250 °C에서 PTFE 라이너 가스 → 올메탈 핫엔드, 벨트·장력 문제, 베드 메시.

### 10) AeroFold V1/V2 (MakerWorld/Thingiverse)
- 링크: https://makerworld.com/en/models/1810710-aerofold-v2-folding-vtol-1-6m-plane , https://www.thingiverse.com/thing:6984316 , https://t413.com/build/155110000
- 구성: 1.6 m 접이식 날개 쿼드플레인(5인치 쿼드 모터 4개, V테일+에일러론), 건조중량 약 800 g, NACA4414→4412, SpeedyBee F405 Wing, DJI O3.
- 배울 점: **슬라이서 세팅이 끝난 프로젝트 파일(3MF)** 로 배포, 소형 베드(A1 mini) 대응, 프린트-인-플레이스 튜브 클램프로 카본 스파 고정, 운반을 위한 접이 구조.

### 11) Titan Viper 빌드 블로그 (경험담)
- 링크: https://wboayue.com/posts/my-first-3d-printed-drone/
- 교훈: 베드 접착 실패, 긴 부품 휨, LW-PLA 스트링·취약성, **전자장비 설치 중 부품 파손**, 큰 부품 22시간 출력. 결국 일부를 일반 PLA로 변경. → 취급 하중이 큰 부위(해치, 배터리 베이, 장착부)는 LW로 하지 말 것.

### 12) 트윈붐 3D 프린트 쿼드플레인 (ArduPilot 포럼, 학생 프로젝트)
- 링크: https://discuss.ardupilot.org/t/fully-3d-printed-vtol-quadplane-suggestions-for-pusher-motor-selection/130356
- 구성: 2000 mm, 52 dm², 6.5~7 kg, 6S 22 Ah.
- 교훈: 푸셔 프롭 피치속도를 실속속도의 약 2배로 맞추는 기준, 장시간 순항용 저KV+큰 프롭 권장. 설계 단계에서 멈춘 사례로, 무게 증가가 3D 프린트 대형 기체의 주 위험.

### 13) 참고: ArduPilot QuadPlane 문서
- https://ardupilot.org/plane/docs/quadplane-flying.html
- 시험 순서: QHOVER/QLOITER 이륙 → FBWA 전환 → QHOVER 복귀. Q_TRIM_PITCH, AIRSPEED_MIN, Q_ASSIST_SPEED, Q_RTL_MODE, 페일세이프 시 QLAND 동작 이해.

### 14) 참고: 설계 해석 기록 (XFLR5/블로그)
- https://3d-print-plane.github.io/ , https://github.com/mpsdskd/3D-Print-Plane
- 계산(공력·안정성·무게)과 CAD를 같은 저장소에 두고 버전 관리. 정안정 여유 5~10% 권장 논의(https://sourceforge.net/p/xflr5/discussion/679396/thread/1d1bff10/).

---

## 2. 공통 패턴 (잘 만든 문서가 공통으로 가진 것)
1. 제원 표: 날개폭, 면적, MAC, AR, AUW 범위, 날개하중, 순항속도, **CG mm 값**.
2. 부품표: 파일명 ↔ 재료 ↔ 수량 ↔ 출력 방향 ↔ 인필/벽.
3. 액세서리 BOM: 튜브 직경x길이, 인서트 개수, 나사 길이별 개수, 접착제 종류.
4. 프린트 설정: 필라멘트별 온도/유량, 건조 조건, 시험 출력 부품, 모디파이어.
5. 조립: 그림 단위 단계 + 접착제 종류 아이콘 + 정렬 지그.
6. 배선도: 채널 할당 포함, 큰 PDF 별도.
7. FC 설정: .param 파일 + "그대로 쓰지 말 것" 경고 + 파라미터 설명.
8. 첫 비행 전 체크: 조종면 방향, 프롭 회전, CG.
9. 비행시험 단계: 묶어서 호버 → 자유 호버 → 천이 → 자동.
10. 알려진 문제, 버전 이력, 검증 상태.

---

## 3. 우리 빌드 패키지에 있어야 할 항목 (중요도 순)

현재 airframe_design.html 확인 결과: 모디파이어, 지그, 커넥터/배선 상세, 시험 체크리스트, 로그, 정비, 건조, 시험 출력 관련 내용이 거의 없음.

| 순위 | 항목 | 왜 필요한가 / 놓치기 쉬운 점 | 근거 |
|---|---|---|---|
| 1 | **CG 3값 문서화 (공칭/허용범위/한계) + 첫 비행은 앞쪽 끝** | AVL 결과를 "날개 앞전에서 xx mm, 허용 ±mm, 이 이후 불안정"으로 바꿔 동체에 표시. 첫 비행은 5 mm 앞. 배터리/짐벌 조합별 보정 표(납 위치 포함). 실측 CG 측정 방법(양쪽 날개 아래 두 점 지지 또는 저울 3점) | MiniHawk, 3DLabPrint, Eclipson Model X |
| 2 | **단계별 비행시험 계획 + 진입 조건** | 묶은 호버 → 자유 QSTABILIZE/QHOVER → QLOITER → 저속 천이 → 고정익 → 역천이 → 자동. 각 단계의 통과 기준(진동, 호버 스로틀, 로그 확인 항목) 명시 | MiniHawk, openSAR, Eclipson 포럼, ArduPilot 문서 |
| 3 | **국부 보강 모디파이어 정의** | LW 단일벽에서 모터 마운트, 붐-날개 결합부, 날개-동체 결합부, 스키드, 서보 자리에 벽 2~3/인필 5~10% 볼륨. Fusion에서 모디파이어 바디를 별도 STEP으로 내보내기 | Flightory Stork, eXplora |
| 4 | **붐·날개 결합부 강성 검증 (지상 하중/비틀림 시험)** | 3D 프린트 VTOL의 대표 추락 원인은 결합부 강성 부족. 붐 끝 하중 시험(호버 추력 x 안전계수), 날개 끝 지지 휨 시험, 붐 비틀림 확인. 시험 하중을 숫자로 기록 | openSAR(Rev1 추락), Stork 스키드 3000 g 표기 |
| 5 | **정렬 지그 세트** | 붐 마운트 간격/모터 수직도 지그, 날개 입사각 지그, 꼬리 직각 지그, 튜브 구멍 위치 지그. 4개 리프트 모터의 기울기 차이는 요 제어 포화로 직결 | Stork BOOM MOUNT GUIDE, 3DLabPrint |
| 6 | **부품별 재료/출력 방향/인필 표 (파일명 기준)** | 취급 하중이 큰 부위(해치, 배터리 트레이, 짐벌 마운트, 랜딩부)는 PETG/PC. LW-PLA로 하면 조립 중 파손 | Stork 부품표, Titan Viper |
| 7 | **필라멘트별 설정 표 + 건조 + 시험 출력 부품** | 실측 필라멘트 직경, 건조 55 °C 8 h, 작은 날개 시험편으로 무게/면질 확인 후 본 출력. 부품별 목표 무게 기록(출력 후 저울 확인) | Planeprint Wingtest, Flightory 설정 |
| 8 | **모듈식 배선 + 커넥터 계획** | 날개 분리 지점 커넥터(모터 3상 x 4, 서보, LED), 커넥터 정격, 전선 굵기, 케이블 길이. CAD 안에서 배선 경로·관통 구멍 확보. 붐 구멍은 한쪽 벽만 | Stork, Peregrine |
| 9 | **배선도 + 출력 채널 매핑 표** | SERVOx_FUNCTION, 모터 번호/회전 방향(ArduPilot 쿼드 순서), 자기 조임 방향, 전원 계통(BEC, 짐벌/VTX 전원 분리) | Stork, MiniHawk, Peregrine |
| 10 | **시작용 .param + 파라미터 설명서** | Q_FRAME_CLASS/TYPE, Q_M_THST_HOVER 초기값, Q_ASSIST_SPEED, AIRSPEED_MIN, Q_TRIM_PITCH, 하강 속도 제한, 페일세이프(Q_RTL_MODE 등), SERVO_RATE. "검증 전 그대로 쓰지 말 것" 표기 | Stork, MiniHawk, Eclipson 포럼 |
| 11 | **프롭 없이 하는 지상 점검 체크리스트** | 조종면 방향, 모터 순서·방향(Motor Test), 페일세이프 동작, 컴퍼스/가속도계 캘리브레이션, FC 방향. FC는 마지막까지 접근 가능하게 | Eclipson Step by Step, Stork |
| 12 | **진동 대책** | 리프트 모터 마운트 TPU 댐핑 또는 FC 방진, 프롭 밸런싱, 첫 호버 후 VIBE 로그 확인 기준 | Eclipson 포럼 |
| 13 | **추력/전류 실측 (스러스트 스탠드)** | 리프트 1개, 푸셔 1개를 실측해 호버 스로틀과 순항 전류 확인(Stork는 순항 스로틀 50% 미만을 실측으로 제시). 3.3 kg에서 호버 여유 확인 | Stork 파워트레인 |
| 14 | **액세서리 BOM (튜브 치수, 인서트, 나사 길이별 개수, 접착제)** | 카본 튜브 내외경·길이·각형 여부, M3 인서트 수, 접착제 구분(CA/에폭시/핫멜트) 및 적용 부위. 카본-PLA 결합은 느린 경화 에폭시 | Stork 액세서리 표 |
| 15 | **알려진 문제/검증 상태/버전 이력** | 각 수치가 "계산/AVL/실측" 중 무엇인지 표시, 개정 이력, 이전 버전 결함 기록 | Peregrine, MiniHawk |
| 16 | **조종면 타각·서보 사양** | 타각 목표(±도)와 측정법, 서보 토크·속도 최소 사양, 링키지 유격. 테일시터 사례에서 조종면 포화 발생 | Eclipson 포럼 |
| 17 | **필라멘트 소요량·출력 시간·프린터 요구사항** | 재료별 g, 총 출력 시간, 최소 베드, 올메탈 핫엔드 필요 여부(LW-PLA 240~260 °C) | Eclipson, openSAR |
| 18 | **운반·현장 조립 절차** | 날개/붐 분리 순서, 현장 체결 토크, 운반 케이스 치수 | AeroFold, Stork 모듈식 배선 |
| 19 | **정비·점검 주기** | 비행 n회마다 붐 결합부 균열, 인서트 풀림, 접착부, 프롭 손상, 커넥터 확인. 경착륙 후 점검 항목 | openSAR 반복 개정 경험 |
| 20 | **슬라이서 프로젝트 파일(3MF) 배포** | 방향·모디파이어·설정이 들어간 3MF를 같이 보관하면 재출력 실수 감소 | AeroFold, eXplora, MiniHawk |

### 특히 놓치기 쉬운 것 (요약)
- 모디파이어로 하는 국부 보강 (LW 단일벽에서 결합부가 약함)
- 붐 정렬 지그와 리프트 모터 수직도
- 지상 하중 시험 수치 기록
- 날개 분리 지점 커넥터 계획과 붐 케이블 구멍(한쪽 벽만)
- 줄로 묶은 첫 호버 시험
- 첫 비행 CG는 허용 범위의 앞쪽 끝
- 각 수치의 검증 상태 표기
- 필라멘트 건조와 시험 출력
