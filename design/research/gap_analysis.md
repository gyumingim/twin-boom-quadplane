# 다른 제작 프로젝트 대비 부족한 점 (갭 분석)

작성 2026-10-04. 근거 자료: 같은 폴더의 survey_forums.md, survey_printed.md, survey_academic.md, survey_video.md (약 60개 출처).

비교한 우리 문서: `airframe_design.html`, `modules/parts.js`(2단계 부품도), `modules/assembly.js`(3단계), `modules/wiring.js`(4단계), `modules/flight.js`(5·6단계), `analysis/`(AVL·XFOIL). `build_guide.html`은 아직 없음.

제외한 주제 (사용자가 빼기로 함): 법규·등록, SITL 시뮬레이터 연습, 비용·구매 목록, 고장 모드 표, 운반·정비.

## 이미 잘 되어 있는 것 (다시 할 필요 없음)

다른 프로젝트들이 강조한 항목 중 상당수는 이미 들어 있다.

- 전류·선 굵기·커넥터 정격, ESC 입력 콘덴서, 항전 퓨즈 (4-2, 4-8)
- 나침반·GPS 배치 규칙, COMPASS_MOT 30 % 기준 (4-9)
- 아밍 스위치, 모터 비상정지 스위치, 아밍 플러그 (4-10)
- 정렬 지그: 설치각·비틀림·상반각·붐 평행·대각선, 모터 3° 쐐기 (3-4)
- 공차 시험 블록, 시험 출력 1조각, 부품별 재료·슬라이서 설정 (3-1, 9장)
- 비행 전 점검표 (5-5), T0~T8 단계별 시험과 GO/NO-GO 기준, 테더 호버 (5-6)
- 저울 2개 CG 측정, 수직 CG와 추력선 비교, 로그로 보정 (6-2 ~ 6-4)
- 하모닉 노치·FFT 로그, VIBE < 30 기준, Q_ASSIST, 배터리 failsafe, 지오펜스 (5-2)
- 피토관 위치 (코 앞 50 mm), 붐 1차 굽힘 진동수 vs 호버 1P 계산

**모터 기울임 방향 확인**: 조사 자료끼리 "안쪽"(H 배치)과 "바깥쪽"(Mugin)이 엇갈린다. 우리 문서는 ArduPilot 기본 Quad-X 회전 방향(오른쪽 앞 M1 CCW)일 때 **바깥쪽 3°**이다. 계산해 보면 이 회전 방향에서는 바깥쪽이 맞다. 회전 방향을 반대로 쓰는 H 배치일 때만 안쪽이다. 문서는 그대로 두고, 반대로 달기 쉬운 함정이라는 경고만 넣으면 된다 (G3).

## 부족한 점 (우선순위 순)

작업량: S = 반나절 이하 문서 작업, M = 1~2일 또는 지그·시험 필요, L = 그 이상.
상태: 없음 = 문서에 없음, 약함 = 일부만 있음.

| # | 우선 | 항목 | 상태 | 작업량 | 넣을 곳 |
|---|---|---|---|---|---|
| G1 | 필수 | 지상 하중·강성 시험 (붐, 날개, 꼬리, 스키드) | 없음 | M | 3단계 끝 / 6단계 |
| G2 | 필수 | 추력대 측정과 호버 스로틀·온도 합격선 | 약함 | M | 5단계 T0 다음 |
| G3 | 필수 | 모터 정렬 실측 절차와 로그 판정 | 약함 | S | 3-4, 5-6 |
| G4 | 필수 | CG 운용 규칙 (AVL 한계, 첫 비행은 앞쪽, 외부 표시, 조합별 표) | 약함 | S | 0장, 6-2 |
| G5 | 필수 | 플러터·구조 공진 점검과 최대속도 제한 | 없음 | M | 6단계, 5-6 T6 |
| G6 | 필수 | 푸셔 추력선 조절 여유와 천이 피치 점검 | 약함 | S | 2단계 방화벽, 5-6 T5 |
| G7 | 권장 | 대기속도 센서 고장 대비 | 약함 | S | 5-2, 5-5 |
| G8 | 권장 | ESC 펌웨어와 RPM 기반 노치 | 약함 | S | 8장 부품, 5-2 |
| G9 | 권장 | 슬라이서 보강 볼륨 (하중부만 벽·채움 증가) | 없음 | M | 9장, 3-1 |
| G10 | 권장 | 파라미터 파일·펌웨어 버전 관리 | 없음 | S | 5-2 |
| G11 | 권장 | 안전 부팅·모드 설정 (INITIAL_MODE, Q_OPTIONS, Q_TRIM_PITCH) | 없음 | S | 5-2 |
| G12 | 권장 | 튜닝 순서와 첫 로그 판독표 | 약함 | M | 5-6, 6-4 |
| G13 | 권장 | 수치별 검증 상태 표시와 개정 이력 | 없음 | S | 전체 문서 |
| G14 | 권장 | 운용 한계 한 장 | 약함 | S | 5단계 |
| G15 | 권장 | 프롭 밸런싱·방향 표시·고정 | 약함 | S | 3단계, 5-5 |
| G16 | 권장 | 재료 내구 규칙과 필라멘트 건조 | 약함 | S | 9장, 3-1 |
| G17 | 권장 | 되돌릴 수 없는 조립 단계 경고, 커넥터 핀맵·라벨 | 약함 | S | 3-7, 4-7 |
| G18 | 선택 | 정지 프롭·붐 항력을 넣은 순항 전력, 보수적 체공 시간 | 없음 | S~M | 8장, analysis |
| G19 | 선택 | 주요 결합부 2차 고정 (클립·핀) | 약함 | S | 2단계 |
| G20 | 선택 | 첫 비행 전 다른 사람의 점검 | 없음 | S | 5-6 |
| G21 | 선택 | 비슷한 기체와 수치 비교표 | 없음 | S | 0장 |

## 항목별 설명

### G1. 지상 하중·강성 시험 (필수, M)
- **현재**: 붐 응력, 모터 기울어짐 ≤ 0.75°, 꼬리 처짐을 손계산으로만 확인한다. 실물로 하중을 거는 시험은 없다.
- **다른 프로젝트**: openSAR는 강성 부족으로 첫 기체가 전진 비행 중 추락했고 8번 고쳤다. 한 전기 쿼드플레인은 풍속 11~12 m/s에서 날개나 붐이 공중에서 손상된 것으로 보인다. Mini Talon 개조는 판형 카본 붐이 휘어 튜브로 바꿨다. Stork는 스키드를 3000 g으로 시험했다고 적었다. Elka1Q는 비행 중 동체가 비틀려 보강했다.
- **할 일**: 붐 끝에 설계 최대추력 × 1.5 추를 매달고 모터판 각도 변화가 0.75° 이하인지, 하중을 뺀 뒤 원래대로 돌아오는지 본다. 24시간 걸어 두고 처짐이 늘어나는지(크리프) 본다. 날개 끝 두 점을 받치고 동체에 설계 하중계수만큼 모래주머니를 올린다. 꼬리 붐을 손으로 비틀어 각도를 잰다. 스키드는 정해 둔 높이에서 떨어뜨린다. 결과를 표에 기록한다.
- 근거: https://discuss.ardupilot.org/t/opensar-nets-free-3d-printed-suas/80763 · https://discuss.ardupilot.org/t/request-for-crash-analysis-of-an-all-electric-quad-plane-vtol-plane/116493 · https://discuss.ardupilot.org/t/mini-talon-quadplane-conversion-cont/38840 · https://flightory.com/wp-content/uploads/2026/04/STORK-USER-MANUAL-VTOL.pdf · https://www.mdpi.com/2076-3417/12/14/7059 · https://sce.nau.edu/capstone/projects/ME/2025/F24toSp25_Aero25/SAE%20AERO%20Design%20Report.pdf

### G2. 추력대 측정과 호버 스로틀·온도 합격선 (필수, M)
- **현재**: 호버 스로틀은 계산값이다. 실제 값은 첫 호버 후 로그(6-4)로만 확인한다. T1은 지상 고정 상태에서 스로틀 50 %로 소리와 진동만 본다.
- **다른 프로젝트**: 우리와 거의 같은 무게(3.5 kg)인 UVic 쿼드플레인은 추력무게비 2로 설계했지만 실제로는 스로틀 50 % 넘게 호버했다. 모터가 과열되어 모터와 붐을 다시 설계했다. 풍동 시험에서는 전진 비행 중 리프트 추력이 줄었다. 한 소형 개조기는 푸셔 추력이 모자라 천이 속도에 못 갔다. 긴 모터선과 출력 주기 불일치 때문에 ESC 디싱크가 생긴 사례도 있다.
- **할 일**: 리프트 1조와 푸셔 1조를 실제 ESC와 실제 선 길이로 저울 지그에 단다. 스로틀 25/50/75/100 %에서 추력·전류·전압을 잰다. 30초 연속 최대, 급가속 10회(디싱크 확인)도 한다. 합격선: 설계 호버 추력이 스로틀 0.55 이하에서 나올 것, 60초 호버 뒤 모터를 손으로 잡을 수 있을 것, 푸셔 정추력이 설계값(0.5 × 무게) 이상일 것.
- 근거: https://www.uvic.ca/research/centres/iesvic/assets/docs/dissertations/thesis-klein-miloslavich-2020.pdf · https://arxiv.org/abs/2301.12316 · https://discuss.ardupilot.org/t/hee-wing-ranger-t1-vtol-conversion/82150 · https://discuss.ardupilot.org/t/long-motor-wire-caused-desync/117985

### G3. 모터 정렬 실측 절차와 로그 판정 (필수, S)
- **현재**: 3° 쐐기와 수평계로 맞추는 방법만 있다. 조립 후 실측, 허용 오차, 로그로 확인하는 법이 없다.
- **다른 프로젝트**: ArduPilot 팁 문서와 포럼은 기체를 수평으로 고정하고 프롭 끝과 테이블 사이 높이를 재서 θ = asin(높이 차 / 프롭 지름)로 확인한다. 몇 도만 틀어져도 요 조종이 사라진다. Mugin 가이드는 기울임 방향을 반대로 달기 쉽다고 경고한다. 한 시험기는 모터를 기울이고 나서야 요 조종이 됐다.
- **할 일**: 붐 고정 후 프롭 끝을 좌우·앞뒤로 돌려 높이를 잰다. 좌우 기울기 3° ± 0.5°, 앞뒤 0 ± 1°를 목표로 한다. 4개 모터의 방향 그림에 "회전 방향을 바꾸면 기울임도 반대"를 크게 적는다. 첫 호버 뒤 로그에서 대각선 쌍(RCOU)의 평균 출력 차와 RATE.YOut 치우침을 본다. 호버 수평은 Q_TRIM_PITCH로 맞춘다.
- 근거: https://ardupilot.org/plane/docs/quadplane-tips.html · https://discuss.ardupilot.org/t/quadplane-tips-and-hints/52208 · https://www.muginuav.com/wp-content/uploads/2019/08/Mugin-VTOL-UAV-Electric-Setup-Build-Guide-V1.pdf · https://discuss.ardupilot.org/t/custom-quadplane-test-platform/105925

### G4. CG 운용 규칙 (필수, S)
- **현재**: CG 허용 범위가 손계산 값이다. 저울 측정 절차는 있다. AVL 결과를 한계에 반영하는 단계, 첫 비행 위치 규칙, 기체 바깥 표시, 짐벌·배터리 조합별 표가 없다.
- **다른 프로젝트**: MiniHawk는 정격 28 mm, 허용 26~30, 33 넘으면 불안정이라는 숫자 3개를 준다. 천이 중 뒤집힘의 원인이 CG였던 사례, CG가 너무 앞이었던 추락 사례가 있다. Cobra는 날개 아래에 CG를 표시한다.
- **할 일**: AVL 중립점으로 앞·뒤 한계와 불안정 한계를 mm로 확정한다. 첫 비행은 범위의 앞쪽(약 5 mm 앞)에서 한다. 날개 아랫면에 고정익 CG 범위와 리프트 모터 4개 중심을 모두 표시한다. 배터리 종류 × 짐벌 유무 표에 배터리 위치와 기수 추를 적는다. 로그 판정도 넣는다: 앞 모터 출력이 계속 높으면 CG가 앞이다.
- 근거: https://github.com/StephenCarlson/MiniHawk-VTOL · https://discuss.ardupilot.org/t/quadplane-flips-during-transition/65883?page=2 · https://discuss.ardupilot.org/t/quadplane-crash/83235 · https://www.skyraccoon.com/assets/pdf/Titan-Cobra-VTOL_4104.pdf

### G5. 플러터·구조 공진 점검과 최대속도 제한 (필수, M)
- **현재**: 붐 1차 굽힘 진동수만 계산한다. 꼬리 비틀림, 수평판, 조종면 플러터, 링키지 유격은 다루지 않는다. AIRSPEED_MAX는 순항 × 1.45로 정한다.
- **다른 프로젝트**: 3D 프린트 PLA 판은 10.5~12.5 m/s에서 플러터가 났고 출력 설정에 따라 강성이 크게 달랐다. 논문은 플러터 속도보다 20 % 이상 낮게 날 것을 권한다. 고유진동수 3.94 Hz인 프린트 날개는 15~20 m/s(우리 순항 범위)에서 진동했다. Eclipson E-VTOL은 FFT 로그에서 19 Hz 구조 공진을 찾아 보강했다.
- **할 일**: 붐 끝·꼬리·조종면을 두드려 스마트폰 진동 앱으로 고유진동수를 잰다. 호버 회전수(1P, 2P)와 겹치는지 본다. 조종면 유격을 0으로 만든다. T6에서 속도를 2 m/s씩 올리고, 떨림 없이 확인한 최고 속도의 0.8배를 AIRSPEED_MAX로 한다. 첫 호버 FFT에서 10~30 Hz 피크를 확인한다.
- 근거: https://pmc.ncbi.nlm.nih.gov/articles/PMC11901434/ · https://www.iieta.org/journals/jesa/paper/10.18280/jesa.580415 · https://commons.erau.edu/edt/440/ · https://discuss.ardupilot.org/t/eclipson-e-vtol-3d-printable-dual-motor-tailsitter/80324?page=3

### G6. 푸셔 추력선 조절 여유와 천이 피치 점검 (필수, S)
- **현재**: 추력선과 추정 CG 높이 차를 계산해 경고한다. 푸셔 모터판은 다운·사이드 스러스트 0° 고정이라 조절할 수 없다.
- **다른 프로젝트**: 역V 꼬리 푸셔가 천이 중 12° 기수를 들었다가 급히 숙인 사례가 있다. 원인은 추력선으로 추정했다. Tsung Xu의 기체도 푸셔가 낮아 천이 때 기수를 들었다.
- **할 일**: 방화벽과 모터판 사이에 ±2° 쐐기 와셔를 끼울 자리를 둔다. 볼트 구멍을 약간 길게 낸다. T5 합격 항목에 천이 중 피치각, 승강타 출력, PIDP.I 누적을 넣는다. 기수가 들리면 다운스러스트를 1°씩 준다.
- 근거: https://discuss.ardupilot.org/t/foreword-transition-pitch-up-in-inverted-v-tail-pushers-demonstration/145023 · https://www.tsungxu.com/p/first-vtol-design-build-and-flight

### G7. 대기속도 센서 고장 대비 (권장, S)
- **현재**: 피토관 위치, ARSPD_USE, 영점 확인, ARSPD_AUTOCAL은 있다. 센서 고장 감지와 대체 동작은 없다.
- **다른 프로젝트**: Rutgers 팀은 대기속도 센서 고장으로 추락한 뒤 GPS 속도 대체와 센서 3개를 넣었다. 대기속도 오차로 Q_ASSIST가 반복해서 켜지고 꺼진 사례가 있다. Foxtech는 1분 예열 후 영점을 잡는다.
- **할 일**: ARSPD_OPTIONS의 고장 감지 비트와 ARSPD_WIND_MAX를 쓴다 (비트 번호는 사용할 펌웨어 문서에서 확인). 점검표에 "피토관에 입으로 불어 값이 오르는지"를 넣는다. Q_ASSIST_SPEED도 다시 본다. 포럼은 Q_ASSIST_SPEED = ARSPD_FBW_MIN(실속 × 1.25 이상)을 권하는데, 우리는 실속 × 1.05 ~ FBW_MIN − 1이다. 시험 전에 둘 중 하나로 정한다.
- 근거: https://aiaa.rutgers.edu/documents/autonomous/auvsi_suas-2018-journals-rutgers_university.pdf · https://discuss.ardupilot.org/t/tiltrotor-crash-because-of-q-assist-and-100-transitions-in-a-second/110419 · https://discuss.ardupilot.org/t/quadplane-conversion-of-volantex-ranger-ex-part-2/18841 · https://f.foxtech.com/manual/greatshark-manual-240113.pdf

### G8. ESC 펌웨어와 RPM 기반 노치 (권장, S)
- **현재**: DShot300, AM32/BLHeli 언급, INS_HNTCH_MODE = 1(스로틀 기준)이다.
- **다른 프로젝트**: Painless360은 Bluejay ESC의 RPM 텔레메트리로 노치 필터를 돌리고 나서 튜닝이 안정됐다. ESC 디싱크로 모터 하나가 멈춘 사례가 여럿 있다.
- **할 일**: 리프트 ESC를 양방향 DShot이 되는 Bluejay/AM32로 정한다. SERVO_BLH_BDMASK로 RPM을 받고 INS_HNTCH_MODE = 3(ESC 텔레메트리)로 한다. 디싱크 설정(Demag, 타이밍)도 메모해 두고 G2 급가속 시험으로 확인한다.
- 근거: https://blog.unmanned.tech/hee-wing-ranger-tuning-guide-6-month-journey-to-perfection-for-ardupilot-vtol/ · https://discuss.ardupilot.org/t/arduplane-3-6-quadplane-pixhawk-px4-experiencing-erratic-motor-using-blheli-simonk-esc-with-solution/10283

### G9. 슬라이서 보강 볼륨 (권장, M)
- **현재**: 부품 전체에 하나의 설정(벽·채움)을 쓴다. 한 부품 안에서 하중부만 강하게 하는 방법이 없다.
- **다른 프로젝트**: Stork와 eXplora는 모터 마운트, 붐-날개 결합부, 날개-동체 결합부, 스키드 자리, 서보 자리에만 벽 2~3개와 채움을 더 주는 수정자 볼륨을 함께 배포한다.
- **할 일**: Fusion에서 이 부위를 별도 바디(STEP)로 내보내고, 슬라이서에서 수정자로 겹쳐 설정한다. 부품도(2단계)에 부위와 설정값을 표로 넣는다.
- 근거: https://flightory.com/wp-content/uploads/2026/04/STORK-USER-MANUAL-VTOL.pdf · https://github.com/robustini/eXploraVTOL

### G10. 파라미터 파일·펌웨어 버전 관리 (권장, S)
- **현재**: .param 파일 생성은 있다. 버전 고정, 백업, 업데이트 후 비교 절차는 없다.
- **다른 프로젝트**: 펌웨어 업데이트로 Q_FRAME_CLASS가 바뀌어 기체가 곧장 솟구친 사례, 새 펌웨어에 옛 PID 이름을 쓴 추락 사례가 있다.
- **할 일**: 쓸 ArduPlane 버전을 적어 두고, 파일 이름을 `날짜_버전_내용.param`으로 저장한다. 업데이트 때는 백업 → 업데이트 → Mission Planner로 비교 순서를 지킨다.
- 근거: https://discuss.ardupilot.org/t/quadplane-conversion-of-volantex-ranger-ex-part-2/18841 · https://blog.unmanned.tech/hee-wing-ranger-tuning-guide-6-month-journey-to-perfection-for-ardupilot-vtol/

### G11. 안전 부팅·모드 설정 (권장, S)
- **현재**: 모드 스위치와 아밍 스위치는 있다. INITIAL_MODE, Q_OPTIONS, Q_TRIM_PITCH는 없다.
- **다른 프로젝트**: Foxtech, HEEWING, CoreWing은 켰을 때 VTOL 모드로 시작하게 하고, 트림은 조종기가 아닌 SERVOx_TRIM으로 맞춘다.
- **할 일**: INITIAL_MODE = QSTABILIZE, 필요한 Q_OPTIONS 비트(수평 천이 등, 버전 문서로 확인), Q_TRIM_PITCH를 5-2 표에 추가한다. "조종기 트림 쓰지 않기"를 적는다.
- 근거: https://f.foxtech.com/manual/greatshark-manual-240113.pdf · https://www.heewing.com/pages/t1-ranger-vtol-pnp-manual · https://docs.corewing.com/en/plane/ardupilot/apvtolguide/4and1-tune.html

### G12. 튜닝 순서와 첫 로그 판독표 (권장, M)
- **현재**: QAUTOTUNE, AUTOTUNE, 증상별 조치 몇 줄이 있다. 전체 튜닝 순서와 로그 판독표는 없다.
- **다른 프로젝트**: Painless360은 튜닝에 6개월이 걸렸다. 고정익과 VTOL을 따로 튜닝하고, QuickTune Lua로 호버를 크게 개선한 사례가 있다. CoreWing은 19단계 순서를 준다.
- **할 일**: 순서는 VTOL 필터 → VTOL 튜닝 → 고정익 튜닝 → 천이로 한다. 흔들리면 게인을 50 %씩 줄인다. 로그 판독표에 VIBE, RCOU 균형, BAT 전압 강하와 내부저항, ARSP 대 GPS 속도, MAG 대 전류, PIDP.I를 넣는다. 몇 주가 걸린다고 적는다.
- 근거: https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html · https://docs.corewing.com/en/plane/ardupilot/apvtolguide/4and1-tune.html · https://discuss.ardupilot.org/t/custom-quadplane-test-platform/105925

### G13. 수치별 검증 상태 표시와 개정 이력 (권장, S)
- **현재**: "손계산 추정이니 실측하라"는 문장 한 줄뿐이다.
- **다른 프로젝트**: Peregrine과 MiniHawk는 알려진 문제와 개정 이력을 둔다. 대회 보고서는 요구사항마다 시험 방법, 합격 기준, 결과, 날짜를 적는다.
- **할 일**: 핵심 수치 옆에 배지를 단다 (손계산 / AVL / 실측). 문서 머리에 "아직 비행 검증 안 됨"을 붙인다. 개정 이력 표와 요구사항 → 시험 → 결과 표를 만든다 (G1, G2, G5 결과가 여기 들어감).
- 근거: https://github.com/Bennyco86/peregrine-vtol · https://github.com/StephenCarlson/MiniHawk-VTOL · https://uavclub.nd.edu/assets/425085/uavnd_tp_submission.pdf

### G14. 운용 한계 한 장 (권장, S)
- **현재**: 풍속 < 0.5 × 실속이 점검표에만 있고, AIRSPEED_MAX와 배터리 전압은 파라미터 표에 흩어져 있다.
- **다른 프로젝트**: Queen Mary 팀은 검사를 통과하고도 강풍 때문에 이륙하지 못했다. 강풍 속 RTL 중 구조가 손상된 사례도 있다.
- **할 일**: 호버 최대 풍속, 천이 최대 풍속, 최대 속도(G5), 최소 전압, 최대 호버 시간, 기체 온도 한계(LW-PLA 55 °C, 여름 차 안 금지)를 한 표로 모은다.
- 근거: https://www.sems.qmul.ac.uk/news/7539/queen-mary-returns-to-imeche-uas-challenge-after-eight-year-absence/ · https://discuss.ardupilot.org/t/request-for-crash-analysis-of-an-all-electric-quad-plane-vtol-plane/116493

### G15. 프롭 밸런싱·방향 표시·고정 (권장, S)
- **현재**: 진동이 클 때 "프롭 밸런스"라는 말만 있다.
- **다른 프로젝트**: 프롭 손상 때문에 모터 하나가 추력을 잃은 추락 사례가 있다. Foxtech는 프롭과 허브 볼트를 점검표에 넣는다.
- **할 일**: 장착 전 밸런서로 맞추는 절차, 접는 허브 볼트 나사고정제, 붐마다 CW/CCW 스티커, 금이 간 프롭은 버린다는 기준을 넣는다.
- 근거: https://discuss.ardupilot.org/t/quadplane-crash/83235 · https://f.foxtech.com/manual/greatshark-manual-240113.pdf

### G16. 재료 내구 규칙과 필라멘트 건조 (권장, S)
- **현재**: 재료표와 LW-PLA 열 경고(검정 금지)는 있다. 건조는 PA-CF만 있고 LW-PLA와 PETG 건조, 필라멘트 지름 측정은 없다.
- **다른 프로젝트**: Titan Viper는 LW-PLA 부품이 전장 설치 중에 깨지고 휘어 일반 PLA로 바꿨다. Planeprint와 Flightory는 건조와 시험 출력을 먼저 하라고 한다.
- **할 일**: 자주 만지는 부품(해치, 배터리 트레이, 짐벌 마운트, 스키드)이 모두 PETG인지 재료표를 다시 본다. LW-PLA와 PETG 건조 조건(제조사 권장 온도, 대략 45~55 °C)과 필라멘트 지름 측정을 3-1에 넣는다.
- 근거: https://wboayue.com/posts/my-first-3d-printed-drone/ · https://flightory.com/lw-pla-print-settings/ · https://www.planeprint.com/print

### G17. 되돌릴 수 없는 조립 단계 경고, 커넥터 핀맵·라벨 (권장, S)
- **현재**: 3-7 단계별 체크리스트와 4-7 날개 뿌리 커넥터는 있다. "접착 전에 반드시 먼저" 경고와 핀맵·선 라벨은 약하다.
- **다른 프로젝트**: Cobra 매뉴얼은 힌지 봉을 넣기 전에 날개 끝을 붙이는 실수를 경고한다. Mugin은 분리 커넥터 핀맵과 선 라벨로 역극성을 막는다.
- **할 일**: 접착 단계마다 "이 단계 전에 끝낼 것"(배선 관통, 인서트, 힌지 봉)을 빨간 상자로 넣는다. 날개 뿌리 커넥터 핀맵 표를 넣고, 선 라벨 이름을 정한다.
- 근거: https://www.skyraccoon.com/assets/pdf/Titan-Cobra-VTOL_4104.pdf · https://www.muginuav.com/wp-content/uploads/2019/08/Mugin-VTOL-UAV-Electric-Setup-Build-Guide-V1.pdf

### G18. 정지 프롭·붐 항력을 넣은 순항 전력 (선택, S~M)
- **현재**: 순항 전력 추정에 멈춘 리프트 프롭 4개와 붐 항력이 따로 들어가 있지 않다.
- **근거**: 붐 배치 CFD 비교(트윈붐이 가장 좋음, 우리 배치를 뒷받침함), 풍동에서 정지 프롭 항력 측정.
- **할 일**: 항력 계산에 정지 프롭 항력을 더한다. 체공 시간은 보수적으로 적는다.
- 근거: https://www.mdpi.com/2504-446X/6/12/392 · https://arxiv.org/abs/2301.12316

### G19. 주요 결합부 2차 고정 (선택, S)
- 날개 볼트, 꼬리 결합부, 배터리 해치에 클립이나 핀으로 두 번째 고정을 넣는다. 근거: IMechE UAS 규칙 https://www.imeche.org/docs/default-source/1-oscar/challenges/uas-challenge/uas-2026/251127-uas-2026-rules-v3.pdf

### G20. 첫 비행 전 다른 사람의 점검 (선택, S)
- 만든 사람이 아닌 사람이 점검표(5-5)와 G1·G2 결과를 보고 확인한다. 근거: IMechE 비행 준비 점검(위 링크).

### G21. 비슷한 기체와 수치 비교표 (선택, S)
- Stork, Cobra(2 m, 4+1), MiniHawk, Ranger 2000 VTOL과 날개폭·무게·날개 하중·리프트 프롭·배터리를 나란히 놓고, 우리 값이 크게 벗어나는 곳을 찾는다. 근거: https://elib.dlr.de/206234/1/DLR-IB-2024-106_Geschw%C3%A4rzt.pdf
