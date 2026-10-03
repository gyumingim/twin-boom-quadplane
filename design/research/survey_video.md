# 영상·블로그·상용 매뉴얼 조사 — DIY/상용 VTOL 쿼드플레인 제작 실전 교훈

조사일: 2026-10-04
대상: 우리 기체 (트윈붐 4+1 쿼드플레인, 3D 프린트 LW-PLA/PETG + 카본 튜브, ∩ 꼬리, SD7062 직사각 고익, 스팬 약 1.8 m, 약 3.3 kg, 정찰용 기수 짐벌, ArduPilot)
비교 기준: 현재 문서 `airframe_design.html` 와 `modules/assembly.js`, `wiring.js`, `flight.js` (키워드 검색으로 이미 다루는 항목 확인)

> 주의: 유튜브 영상 본문은 직접 재생할 수 없어서 영상 설명, 관련 블로그 요약, 포럼 글, PDF 매뉴얼 원문으로 내용을 확인했다. 영상만 링크한 항목은 "영상"이라고 표시했다.

---

## 1. 조사한 프로젝트·자료 (16건)

### 1) Painless360 — HEEWING Ranger T-1 VTOL 제작·튜닝 시리즈 (유튜브)
- 링크: 키트 설치 https://www.youtube.com/watch?v=BHM4EPixUmU · FC 설치와 첫 호버 https://www.youtube.com/watch?v=Isz_Dplw7dE · ArduPlane 안전 업데이트 https://www.youtube.com/watch?v=150TXEDqJW4 · 6개월 튜닝 요약 https://blog.unmanned.tech/hee-wing-ranger-tuning-guide-6-month-journey-to-perfection-for-ardupilot-vtol/
- 기체: 스팬 약 730 mm 폼 트윈붐 V-테일, 2+1 틸트로터 (우리보다 작지만 트윈붐 FPV 기체라는 점이 같음)
- 다루는 범위: 키트 장착 → FC 장착 → 첫 호버 → 펌웨어 업데이트 → 튜닝 → 파라미터 파일 배포
- 교훈
  - 2주로 잡은 튜닝이 6개월 걸렸다. ArduPilot 개발자와 같이 작업해서야 끝났다. **튜닝 기간과 비행 횟수를 계획에 미리 넣어야 한다.**
  - 고정익 피드포워드 값이 멀티콥터 튜닝을 방해해서 천이가 나빴다. **고정익 튜닝과 VTOL 튜닝은 따로 하고 섞지 않는다.**
  - ESC를 Bluejay로 바꿔 ESC 텔레메트리(RPM)를 받고, 그 값으로 노치 필터를 거니 진동 문제가 풀렸다. **RPM 텔레메트리가 되는 ESC 펌웨어를 고르는 일이 튜닝 성공의 전제였다.**
  - 기체 이름과 FC 종류별로 파라미터 파일을 나눠 배포했다. **검증한 .param 파일을 버전별로 보관하는 방식이 좋다.**

### 2) HEEWING T1 Ranger VTOL PNP 매뉴얼 (상용)
- 링크: https://www.heewing.com/pages/t1-ranger-vtol-pnp-manual · 설정과 첫 비행 영상 https://www.youtube.com/watch?v=T0mMNGeCxng · 단계별 제작 영상 https://www.youtube.com/watch?v=W1wq0lMYP7Q
- 다루는 범위: FC 배선도, 수신기 종류별 파라미터, 비행 모드 3개 (QLOITER / FBWA / QRTL), 셀 수 고정 (4S만 사용)
- 교훈
  - 비행 모드는 3개만 쓴다. 초보 운용에서는 스위치 하나에 QLOITER, FBWA, QRTL만 둔다.
  - 모터 회전수가 서로 다르면 ESC 캘리브레이션을 한다.
  - USB로는 수신기에 전원이 가지 않는다. 그래서 RC 캘리브레이션은 프롭을 떼고 배터리를 연결한 상태에서 한다.
  - "공장 파라미터는 참고용"이라고 적어 둔다. 책임 범위를 명시한다.

### 3) Foxtech Great Shark 330 VTOL 사용자 매뉴얼 (상용, 3.3 m)
- 링크: https://f.foxtech.com/manual/greatshark-manual-240113.pdf · https://www.foxtechfpv.com/foxtech-great-shark-330-vtol.html
- 기체: 스팬 3.3 m, 케블라 동체, 이륙 중량 최대 20 kg, 순항 22~26 m/s, 4+1
- 다루는 범위: 10단계 조립 순서, 가속도계·컴퍼스·RC·대기속도계·전압 캘리브레이션, **비행 전 체크리스트 24항목**, 첫 비행 절차, 자동 임무, 부록 (ESC 캘리브레이션, 서보 방향 점검, 각도 편차 보정, 기본 파라미터, Pixhawk 배선)
- 교훈
  - 매번 비행 전 점검 24항목. 나사 풀림, 프롭 방향과 체결, 조종면 방향, 대기속도 표시, 전압, 컴퍼스 방향, GPS 위성 15개 이상, 지상국 경고 없음, SD카드, 녹화, RTL 고도, 실패 대응 설정, 안테나 방향 등이 들어 있다.
  - 대기속도 센서는 전원을 켜고 1분 이상 예열한다. 그다음 피토관을 가볍게 덮고 영점을 잡는다. 입으로 불어서 AS 값이 오르는지 확인한다.
  - 컴퍼스는 **새 장소에서 비행할 때마다 다시 캘리브레이션**한다. 가속도계는 운송 뒤에 다시 잡는다.
  - 배터리 전압은 손 전압계 값과 맞춰 분압비를 보정한다.
  - 첫 비행 순서: QHover로 3 m까지 올려 조종을 확인한다 → 50 m 이상으로 올린다 → Cruise로 바꾼다 → 19 m/s에 도달하면 리프트 모터가 멈추고 고정익으로 넘어간다 → 착륙할 때는 50 m에서 QHover로 바꾼다.
  - 비행 중 한쪽으로 기울어도 **조종기 트림을 쓰지 않는다**. SERVOx_TRIM 파라미터로 고친다.
  - VTOL_LAND 바로 앞 경유점은 약 100 m 앞에 둔다. 멀면 남은 거리를 멀티콥터로 날아간다. 멀티콥터 모드는 전력을 약 5배 쓴다.

### 4) Mugin VTOL 전장 제작 가이드 (상용 키트, 2.9~4 m)
- 링크: https://www.muginuav.com/wp-content/uploads/2019/08/Mugin-VTOL-UAV-Electric-Setup-Build-Guide-V1.pdf · 매뉴얼 목록 https://www.muginuav.com/user-manuals/
- 다루는 범위: 부품 목록 그림표, 서보 설치, 날개 분리용 D-Sub 커넥터 배선, 모터 마운트 각도, ESC 고정, 배전판 위치, 배선 다발 정리
- 교훈
  - 서보 혼을 달기 전에 **서보 테스터로 중립을 맞춘다**.
  - 납땜 전에 수축튜브를 먼저 끼운다. 납땜 면은 광택이 나고 단단해야 한다.
  - 분리형 커넥터(D-Sub)는 **핀 배치표를 만들어 역극성을 막는다**.
  - 모터 마운트에 작은 기울임이 있다. "모터가 기체 바깥쪽으로 기울어야 하고 안쪽이면 안 된다." 방향을 반대로 달기 쉽다.
  - 모터를 붐에 달기 전에 먼저 돌려 본다. ESC는 양면테이프로 붙이고 바깥에 스펀지를 대서 진동을 줄인다.
  - 선마다 라벨을 붙인다. 슬리브로 5개 다발로 묶는다 (주전원 / 좌 ESC 전원 / 우 ESC 전원 / 좌 신호 / 우 신호).

### 5) Titan Dynamics Cobra VTOL — 3D 프린트 2 m 쿼드플레인 (우리와 가장 비슷함)
- 링크: 매뉴얼 PDF https://www.skyraccoon.com/assets/pdf/Titan-Cobra-VTOL_4104.pdf · 영상 https://www.youtube.com/watch?v=gpJQg1OHot4 · MakerWorld https://makerworld.com/en/models/940456-titan-cobra-vtol-fixed-wing-drone
- 기체: 스팬 2021 mm, 날개 면적 3684 cm², 최대 이륙 중량 6 kg, 4+1, A-테일, LW-PLA + 카본 (붐 18x16 mm 1000 mm 2개, 주 스파 10/8 mm), 3510 700kv 12x6 리프트, 4108 13x8 푸셔, 2.1 Wh/km
- 다루는 범위: 사양과 공력 데이터, 카본 재료 목록(치수 포함), 프린트 설정, 부품 방향, **구멍 공차 보정**, 베드 접착과 휨 방지, 분해도, CA 접착 요령, 최종 세팅, ArduPilot 팁
- 교훈
  - LW-PLA 인필은 3단계 (3/5/8% cubic subdivision, 단일 벽). 3%로 6.4 G까지 견딤을 시험했다. **착륙 충격을 받는 동체만 인필을 4~8%로 올린다.**
  - 모터 나셀 캡과 기체 덮개는 PC나 PETG로, 벽 2겹에 인필 25%로 출력한다 (모터 열과 체결력 때문).
  - 첫 부품으로 **카본 구멍 시험 출력**을 한다. Hole horizontal expansion은 0.25 mm부터 시작해 손으로 꽉 끼게 맞춘다.
  - 키 큰 부품은 TabAntiWarping 플러그인이나 풀로 휨을 막는다.
  - 스파는 접착하지 않는다. 출력물이 붙잡아서 분해·운반이 가능하다. 날개 접착 때는 카본으로 정렬만 하고 카본까지 붙이지 않게 조심한다.
  - **순서 함정**: 날개 끝을 먼저 붙이면 힌지 카본과 에일러론을 넣을 수 없다.
  - 조종면 타각 ±35° 이상. **무게중심 표시를 날개 아래에 새긴다.** 동체 바닥에는 덕트테이프 같은 마모 방지재를 붙인다.
  - 리프트 모터를 붐 위에서 2~3° 돌려 요 권한을 늘린다. 리프트용 4in1 ESC를 쓰면 배선이 단순해진다.
  - 하이브리드 배터리: 리프트용 4S LiPo 2000 mAh와 순항용 Li-ion 4S6P를 따로 쓴다.

### 6) Titan Viper 3D 프린트 VTOL 제작기 (개인 블로그)
- 링크: https://wboayue.com/posts/my-first-3d-printed-drone/
- 기체: Titan Dynamics Viper, 틸트 트라이콥터, LW-PLA
- 교훈
  - LW-PLA는 50 mm/s로 느리게 뽑아야 한다. 부품 하나에 4~22시간, 전체 약 1주.
  - **조립 중에 전장을 넣다가 LW-PLA 부품이 깨졌다.** 긴 부품은 휘어서 맞춤 문제가 생겼다. 키 큰 부품은 접착이 떨어졌다.
  - 결국 일반 PLA로 바꿨다. 내구성과 출력 속도가 무게 이득보다 컸다. **취급이 많은 부품(덮개, 해치, 착륙 접촉부)은 재료를 다시 고른다.**

### 7) Tsung Xu — 첫 VTOL 설계·제작·비행기 (블로그)
- 링크: https://www.tsungxu.com/p/first-vtol-design-build-and-flight
- 기체: 폼 + PETG 프린트 이음부, 4+1 소형 (740 g → 370 g)
- 교훈
  - 추력 대 무게비가 모자라 천이가 안 됐다.
  - **컴퍼스 간섭으로 호버가 불안정**했다.
  - **푸셔를 동체 아래쪽에 너무 낮게 달아 기수를 드는 모멘트**가 생겼다. 천이 중 추력을 많이 잡아먹었다. 우리 포드 푸셔의 추력선과 무게중심 높이 차이를 확인해야 한다.
  - 전압 강하로 호버 중 고도를 잃었다.
  - 모터 기울기를 조정하고 파라미터를 고치는 작은 반복으로 문제를 풀었다. 처음부터 다시 설계하지 않았다.

### 8) Andrew Newton — Bixler / Nano Talon 쿼드플레인 (유튜브)
- 링크: 개념 검증 https://www.youtube.com/watch?v=HO2iMncKy2w · 두 번째 첫 비행 https://www.youtube.com/watch?v=NH8Inq9QzT4 · Nano Talon https://www.youtube.com/watch?v=Q-iq0Q74yKY · "I built a VTOL plane using ArduPilot" https://www.youtube.com/watch?v=PpGRzKJacyU
- 기체: 기성 폼기(Bixler, Nano Talon)에 리프트 붐을 단 4+1
- 다루는 범위 (영상): 값싼 기체로 먼저 개념을 검증하고, 그다음 본기를 만든다. 첫 비행 2회차에 다시 도전한다.
- 교훈: **값싼 시험기나 시뮬레이터로 먼저 절차를 익힌다.** 본기 첫 비행은 정해진 순서대로 한다. 최근 Altus/Manta VTOL 영상에서는 프롭 회전 방향 혼동을 자주 다룬다.

### 9) ArduPilot 포럼 "Quadplane tips and hints" + 공식 Setup Tips
- 링크: https://discuss.ardupilot.org/t/quadplane-tips-and-hints/52208 · https://ardupilot.org/plane/docs/quadplane-tips.html · https://ardupilot.org/plane/docs/quadplane-building.html
- 교훈
  - **모터 정렬 점검**: 기체를 수평으로 놓고 프롭 끝과 테이블 사이 거리를 앞뒤·좌우 위치에서 잰다. 몇 도만 어긋나도 요 조종이 사라질 수 있다. 로그에서 대각 모터 쌍의 출력 차이가 크면 정렬 문제다.
  - H 배치에서는 모터를 기체 안쪽으로 2~3° 기울여 요 권한을 늘린다.
  - Q_TRIM_PITCH로 VTOL 수평을 따로 맞춘다. 또는 모터를 기계적으로 3~6° 앞으로 숙인다. 그러면 바람 속 호버에서 날개가 양력을 보탠다.
  - 리프트 모터 출력은 400 Hz로 한다. 같은 타이머를 쓰는 서보는 디지털 서보여야 한다.
  - 배터리 전압 강하 대책: BATT_WATT_MAX, Q_M_BAT_CURR_MAX, Q_M_BAT_VOLT_MIN. 내부저항 추이를 기록해 배터리 노화를 본다.
  - 착륙 접근: FBWA로 3~5 m까지 내려온 다음 QLOITER로 바꾼다 (포럼 사용자 경험).
  - 날개가 휘거나 비틀리면 모터 추력 방향이 바뀐다. **붐과 날개, 마운트의 비틀림을 최소로** 한다. 프롭 원판 위아래를 완전히 비워야 한다.

### 10) ArduPilot 포럼 — "Quadplane Crash" (호버 중 모터 1개 추력 상실)
- 링크: https://discuss.ardupilot.org/t/quadplane-crash/83235
- 교훈
  - 30~40초 안정 호버 후 1번 모터 추력이 사라져 추락했다. 진동이 함께 늘었다. 프롭 파손이나 접이식 프롭 날개 이탈로 추정했다.
  - **매 비행 전 프롭 상태와 접이식 허브 볼트(나사고정제)를 점검한다.**
  - 로그에서 앞 모터가 뒤 모터보다 계속 세게 돌았다. **무게중심이 리프트 모터 중심보다 앞에 있다는 신호**다. 실측 후 리프트 모터 위치나 배터리를 옮긴다.

### 11) ArduPilot 포럼 — "QuadPlane flips during transition"
- 링크: https://discuss.ardupilot.org/t/quadplane-flips-during-transition/65883?page=2
- 교훈
  - 원인은 **틀린 무게중심**이었다. 제조사가 다른 날개용 무게중심 값을 줬다.
  - 천이 중에는 ArduPlane이 기체를 완전히 안정시키지 않는다. 푸셔가 전개되면 거의 바로 조종면으로 권한이 넘어간다. 그래서 **고정익 기준 무게중심이 틀리면 천이 순간 뒤집힌다**.
  - 시험 순서: QSTABILIZE → QHOVER → QLOITER → (높은 고도에서) FBWA. 수동 회복을 준비한다.
  - 연결하지 않은 대기속도 센서 설정은 끈다.

### 12) ArduPilot 포럼 — ESC 리프레시 불일치, 디싱크, 긴 모터선
- 링크: https://discuss.ardupilot.org/t/arduplane-3-6-quadplane-pixhawk-px4-experiencing-erratic-motor-using-blheli-simonk-esc-with-solution/10283 · https://discuss.ardupilot.org/t/long-motor-wire-caused-desync/117985 · https://discuss.ardupilot.org/t/esc-desync-issue/77490
- 교훈
  - FC 출력 주기와 ESC 입력 주기가 맞지 않으면 모터가 끊기고 프롭 없이도 뜨거워진다. 저속에서 동기를 잃는다. → 출력 주기를 ESC에 맞추거나 DShot을 쓴다.
  - 디싱크 대응: Demag 보정을 높이고 모터 타이밍을 조정한다. 최신 ESC 펌웨어를 쓴다. 증상은 **고스로틀이나 급격한 스로틀 변화**에서 나온다.
  - **추력대 시험에서 최대 스로틀과 급가속까지 확인**해야 숨은 ESC 문제를 찾을 수 있다. 무부하 시험만으로는 드러나지 않았다.
  - ESC를 붐 끝에 두고 모터선을 짧게 하면 배터리선이 길어진다. 반대로 하면 모터선이 길어진다. 어느 쪽을 택하든 긴 쪽 대책(배터리선 쪽 저ESR 콘덴서, 꼬아서 배선)이 필요하다.

### 13) ArduPilot 포럼 — 맞춤 쿼드플레인 시험기 (QuickTune 사용)
- 링크: https://discuss.ardupilot.org/t/custom-quadplane-test-platform/105925
- 교훈
  - 처음에는 요 조종이 거의 안 됐다 ("기수를 돌릴 수 없었다"). **모터를 기울이자 해결**됐다.
  - **QuickTune Lua 스크립트**로 호버 PID가 크게 좋아졌다.
  - FBWA → QLOITER 전환 때 급감속하며 예측하기 어려운 선회를 했다. 천이 직전에는 게인을 조금 낮춘다. 지면 효과 구간에서도 진동이 있었다.

### 14) Eclipson E-VTOL — 3D 프린트 LW-PLA 테일시터 (ArduPilot 포럼)
- 링크: https://discuss.ardupilot.org/t/eclipson-e-vtol-3d-printable-dual-motor-tailsitter/80324?page=3
- 교훈
  - LW-PLA 날개가 강성이 모자라 낮은 P, D에서도 공진했다.
  - **FFT 로그**에서 223 Hz와 111 Hz(프롭)가 보였다. 그리고 19 Hz 피크(조종면이나 구조 진동으로 추정)를 찾았다. 눈으로는 보이지 않는 구조 공진을 FFT로 찾았다.
  - 화지(일본 종이)와 묽힌 수성 폴리우레탄으로 보강했다. 그래도 모자라 일반 PLA로 다시 출력했다.
  - 무게중심을 5~10 mm 뒤로 옮기니 게인을 더 올릴 수 있었다.

### 15) CoreWing — ArduPilot 4+1 VTOL 파라미터 튜닝 가이드 (상용 문서)
- 링크: https://docs.corewing.com/en/plane/ardupilot/apvtolguide/4and1-tune.html
- 다루는 범위: 19단계 설정 순서 (가속도계 → Q_ENABLE → 프레임 → 조종기 → 배선 → 서보 출력 → 천이 파라미터 → 멀티콥터 파라미터 → RTL → ESC 캘리브레이션 → 모터 방향 → 컴퍼스 → 수평 → VTOL 시험 → 고정익 시험 → 천이 시험)
- 시작값 예: Q_ASSIST_ANGLE 60°, Q_ASSIST_SPEED 7 m/s, Q_TRANSITION_MS 2000, Q_TRAN_PIT_MAX 3°, Q_ANGLE_MAX 3500, Q_M_SPIN_MIN 0.15, Q_RTL_MODE 2, Q_RTL_ALT 20 m, INITIAL_MODE = QSTABILIZE
- 교훈: 컴퍼스는 실외에서, 위성 8개 이상, 금속에서 떨어져서 잡는다. **첫 부팅 모드를 QSTABILIZE로 둔다.** 스위치 실수로 고정익 모드에서 시동이 걸리지 않게 한다.

### 16) ArduPilot 공식 — QuadPlane VTOL 튜닝 절차
- 링크: https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html
- 다루는 범위: 배터리·추력곡선 → 모터 → 초기 필터·가속 제한 → 조종자 준비 → 첫 호버 → QHOVER와 호버 학습 → 요 편향 확인 → FFT·노치 → 수동 D/P → QuickTune 또는 QAUTOTUNE → 입력 성형
- 13인치 안팎 프롭 기준 시작값: INS_GYRO_FILTER 약 40 Hz, Q_A_ACC_R/P_MAX 약 1100, Q_A_ACC_Y_MAX 약 67.5, Q_M_THST_EXPO 약 0.65, Q_A_THR_MIX_MAN 0.1
- 교훈: 첫 비행에서 진동이 보이면 **PID를 50%씩 줄이며** 진동 없는 호버를 먼저 만든다. RATE.YOut이 0.1보다 크면 요 편향 → 모터 정렬이 틀렸다.

### (참고) 컴퍼스 간섭 자료
- https://ardupilot.org/copter/docs/common-magnetic-interference.html · https://discuss.ardupilot.org/t/compass-interference-issues/119019
- GPS+컴퍼스를 마스트에 올려 배전판과 대전류선에서 떼면 간섭이 90~100% 사라진다. COMPASS_MOT는 전류센서가 있어야 의미가 있다. 간섭 30% 미만은 양호, 31~60%는 회색 구간이다.

---

## 2. 자료에 반복해서 나온 실패 유형

| 실패 | 나온 곳 | 주 원인 | 예방 |
|---|---|---|---|
| 천이 중 뒤집힘 | 11, 7 | 고정익 기준 무게중심 오류, 푸셔 추력선 | 실측 무게중심을 설계 범위에 맞춤, 추력선 높이 확인 |
| 요 조종 불가 / 요 편향 | 9, 13, 16 | 모터 정렬, 기울임 없음 | 정렬 지그, 2~3° 기울임, 로그 RATE.YOut |
| 호버 진동 / 공진 | 1, 14, 16 | 구조 강성, 필터 미설정 | RPM 노치, FFT, 보강 |
| 모터 하나 추력 상실 | 10, 12 | 프롭 파손, ESC 디싱크, 출력 주기 불일치 | 프롭·허브 점검, 추력대 최대 스로틀 시험, DShot |
| 호버 불안정 / 방향 틀림 | 7, 참고 | 컴퍼스 간섭 | 마스트, COMPASS_MOT, 현장 재캘리브레이션 |
| 호버 중 고도 손실 | 7, 9 | 배터리 전압 강하 | 전압 보상 파라미터, C-rate, 내부저항 기록 |
| 조립 중 파손, 휨 | 6, 14 | LW-PLA 취약성 | 취급 부위 재료 변경, 동체 인필 상향 |
| 조립 순서 실수 | 5 | 날개 끝을 먼저 접착 | 조립 순서에 "되돌릴 수 없는 단계" 표시 |

---

## 3. 우리 제작 패키지에 들어가야 할 항목 (중요도 순)

표시: **[추가]** 현재 문서와 모듈에 없거나 약하다 / [보강] 일부만 있다 / [확인] 있지만 자료가 강조하니 다시 볼 만하다
(현재 문서 키워드 확인: assembly/wiring/flight 모듈에는 테더, Q_ASSIST, Q_TRAN, ARSPD, INS_HNTCH, FFT, AUTOTUNE, 지그, 커넥터가 이미 있다. Q_TRIM_PITCH, Q_OPTIONS, QuickTune Lua, RC 출력 주기, 프롭 밸런싱, 파라미터 백업, 수리, 운반, 정비 기록은 없다.)

1. **[보강] 실측 무게중심 절차와 기체에 새긴 무게중심 표시** — 고정익 기준 무게중심 범위(AVL 결과)와 리프트 모터 4개 중심을 둘 다 날개 아래에 표시한다. "앞 모터 출력이 계속 높으면 무게중심이 앞" 같은 로그 판정법을 함께 둔다. 출처: 11, 10, 5
2. **[추가] 모터 정렬 지그와 측정 절차** — 프롭 끝과 테이블 사이 거리 측정, 붐 비틀림 확인, 2~3° 기울임 방향표(안쪽/바깥쪽 함정 포함), 로그 RATE.YOut과 대각 모터 쌍 출력 차이로 검증한다. 출처: 9, 4, 13, 16
3. **[추가] 매 비행 전 체크리스트 (출력용 1장)와 현장 절차** — Foxtech 24항목을 우리 기체에 맞게 줄인다. 프롭·허브 볼트, 붐 고정, 조종면 방향, 대기속도 불어 보기, 컴퍼스 방향, 위성 수, 실패 대응, 녹화, 짐벌을 넣는다. 새 장소에서는 컴퍼스를 다시 잡는다. 대기속도 센서는 1분 예열한 뒤 영점을 잡는다. 출처: 3, 15, 10
4. **[보강] 구조 공진·진동 진단 절차** — FFT 로그(INS_LOG_BAT_MASK), RPM 기반 노치, 구조 피크(10~30 Hz 대역의 붐·꼬리 진동)를 찾는 법을 넣는다. LW-PLA 부위가 공진하면 보강하는 방법도 넣는다. 트윈붐 꼬리는 비틀림 공진을 손으로 두드려 보는 시험(탭 테스트)으로 미리 본다. 출처: 14, 1, 16
5. **[추가] ESC 펌웨어·프로토콜 선정 기준** — Bluejay나 AM32처럼 양방향 DShot과 RPM 텔레메트리가 되는 ESC를 고른다. PWM을 쓰면 출력 주기를 ESC에 맞춘다. 디싱크 대비 설정(Demag, 타이밍)도 둔다. 출처: 1, 12
6. **[추가] 추력대 시험 절차** — 모터와 프롭 한 쌍씩 최대 스로틀, 급가속, 30초 연속을 시험한다. 전류, 온도, 진동을 기록한다. 실제 배선 길이로 시험해 디싱크를 찾는다. 출처: 12, 7
7. **[보강] 푸셔 추력선·무게중심 높이 점검** — 포드 푸셔 축과 무게중심 사이 높이 차이로 생기는 피치 모멘트를 계산하고 실측한다. 천이 때 기수가 드는지 이 값으로 확인한다. 출처: 7
8. **[추가] 컴퍼스 간섭 관리** — GPS 마스트 높이와 대전류선에서 떨어진 거리를 정한다. COMPASS_MOT 측정 기준(30% 미만 목표)을 둔다. 짐벌과 영상 송신기 전원선 배치도 포함한다. 출처: 7, 참고, 15
9. **[추가] 첫 부팅·모드 안전 설정** — INITIAL_MODE = QSTABILIZE, 3모드 스위치(QLOITER/FBWA/QRTL), Q_OPTIONS 확인, 조종기 트림 대신 SERVOx_TRIM 사용, Q_TRIM_PITCH. 출처: 2, 3, 15, 9
10. **[보강] 튜닝 로드맵과 비행 횟수 계획** — 고정익 튜닝과 VTOL 튜닝을 분리한다. QuickTune Lua 사용 절차를 넣는다. 진동이 보이면 PID를 50%씩 줄인다. "여러 주가 걸린다"는 예상 일정을 적는다. 출처: 1, 13, 16
11. **[추가] 검증된 파라미터 파일 버전 관리** — 비행 단계별 .param 스냅샷(날짜, 펌웨어 버전, 변경 이유)을 남긴다. 펌웨어를 업데이트할 때는 백업 → 업데이트 → 비교 순서로 한다. 출처: 1(Painless360 안전 업데이트 영상), 3
12. **[보강] 배터리 전략과 전압 강하 대책** — BATT_WATT_MAX, Q_M_BAT_CURR_MAX, Q_M_BAT_VOLT_MIN을 설정한다. 셀 내부저항 기록표를 둔다. 리프트용과 순항용 이중 배터리 방안도 검토한다. 출처: 9, 5, 7
13. **[추가] 프롭 관리** — 정밀 밸런싱, 접이식 허브 나사고정제, 프롭 회전 방향 표시(붐마다 CW/CCW 스티커), 프롭 교체 기준. 출처: 10, 8
14. **[보강] 되돌릴 수 없는 조립 단계 표시** — 접착 전에 힌지, 카본, 서보선을 먼저 넣어야 하는 단계에 경고를 단다. 카본은 정렬용으로만 쓰고 접착하지 않는 곳을 표시한다. 출처: 5
15. **[보강] 출력 품질 사전 시험** — 카본 구멍 공차 시편(0.25 mm부터), 휨 방지 탭, LW-PLA 50 mm/s, 동체와 착륙 접촉부 인필 상향, 모터 마운트·덮개는 PETG/PC 2벽 25%. 출처: 5, 6
16. **[추가] 분리형 배선 핀맵과 라벨** — 날개·붐 분리 커넥터의 핀 배치표, 역극성 방지 키, 선 라벨 규칙, 배선 다발 구분. 출처: 4
17. **[추가] 열·자외선 주의와 운반·보관** — LW-PLA는 차 안이나 직사광선에서 변형된다. 운반 케이스, 분해 단위, 붐·스파 보호 방법을 둔다. 출처: 3D 프린트 자료(검색 결과), 5
18. **[추가] 동체 바닥 마모 보호와 현장 수리 키트** — 덕트테이프나 PETG 스키드를 붙인다. 현장 수리 키트에는 CA, 예비 프롭, 예비 붐 클램프, M3 볼트, 수축튜브를 넣는다. 출처: 5
19. **[추가] 비행·정비 기록부** — 비행마다 날짜, 배터리, 무게, 무게중심, 바람, 이상 증상, 로그 파일명을 적는다. 점검 주기(볼트 토크, 붐 클램프, 서보 유격)도 둔다. 출처: 3, 9
20. **[확인] 시험기·시뮬레이터 선행** — SITL QuadPlane이나 값싼 폼기로 모드 전환 손동작을 미리 익힌다. 출처: 8

---

## 4. 바로 반영하면 좋은 숫자·설정 (참고 시작값)

- 리프트 모터 기울임: 요 권한용 2~3° (Cobra, ArduPilot), VTOL 수평 보정 Q_TRIM_PITCH, 또는 앞으로 3~6° 숙임
- 조종면 타각: ±35° 이상 (Cobra)
- 천이: Q_ASSIST_SPEED 7 m/s 안팎 (실속속도에 맞춰 조정), Q_ASSIST_ANGLE 60°, Q_TRANSITION_MS 2000, Q_TRAN_PIT_MAX 3° (CoreWing)
- 첫 천이 고도: 30~50 m 이상 (Foxtech 50 m, CoreWing 20 m+)
- VTOL_LAND 앞 경유점 거리: 약 100 m (Foxtech)
- 12~13인치 프롭: INS_GYRO_FILTER 약 40 Hz, Q_A_ACC_R/P_MAX 약 1100, Q_M_THST_EXPO 약 0.65 (ArduPilot)
- LW-PLA 인필: 3% cubic subdivision 단일 벽 (6.4 G 검증), 동체만 4~8% (Cobra)
- 컴퍼스 간섭: COMPASS_MOT 30% 미만 목표
