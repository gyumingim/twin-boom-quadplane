# 포럼·빌드로그 조사: 쿼드플레인(4+1) 제작 사례와 우리 패키지에 추가할 항목

조사일: 2026-10-04 / 출처 유형: ArduPilot Discourse 빌드로그·추락 분석, RCGroups, 개인 빌드 블로그
(참고: Reddit은 조사 도구에서 접근이 막혀 직접 인용하지 못함. 같은 주제는 Discourse 스레드로 대체)

우리 기체: 3D 프린팅(LW-PLA/PETG) + 카본 튜브, 트윈붐 4+1 쿼드플레인, 역U 꼬리, 직사각 고익(SD7062), 스팬 약 1.8 m, 약 3.3 kg, 정찰 페이로드, ArduPilot.

현재 airframe_design.html에서 아래 키워드는 한 번도 나오지 않는다: twist(비틀림), pitot(피토), compass(나침반), vibration(진동), SITL, tether(테더), checklist(체크리스트), thrust line(추력선), propwash(프롭 후류). 아래 순위 목록은 이 빈 부분을 중심으로 정리했다.

---

## 1. 조사한 사례 (17건)

### [1] Quadplane tips and hints (ArduPilot Discourse)
- 링크: https://discuss.ardupilot.org/t/quadplane-tips-and-hints/52208
- 성격: 여러 기체의 경험을 모은 팁 스레드(일반 4+1)
- 다루는 내용: 모터 정렬 측정법, H/X 믹싱, AHRS 수평 기준, 배터리
- 교훈:
  - 모터 기울기는 벤치에서 잰다. 기체를 수평으로 고정하고, 프롭 끝에서 테이블까지 거리를 앞뒤와 좌우로 측정한다. 기울기 = asin(끝 높이 차 / 프롭 지름)이고, 목표 오차는 1~2° 이내다.
  - 로그의 RCOU에서 대각 모터 쌍의 출력이 크게 벌어지면 요(yaw) 정렬 문제다.
  - 날개나 붐이 잘 비틀리는 기체는 H 프레임에서 요 성능 저하가 적다.
  - AHRS 수평은 순항 받음각 자세를 기준으로 잡는다. 리프트 모터가 이 기준에 수직이 아니면 호버 중 기체가 앞뒤로 흐른다. Q_TRIM_PITCH나 모터 3~6° 전방 기울임으로 보정한다.
  - 천이 중 배터리 전압 강하를 감시한다. 비행마다 BAT.Res(내부저항)를 비교해 배터리 노화를 추적한다.

### [2] Mini Talon QuadPlane Conversion (cont.) (Discourse)
- 링크: https://discuss.ardupilot.org/t/mini-talon-quadplane-conversion-cont/38840
- 구성: X-UAV Mini Talon(약 1.3 m) 4+1, T-motor F80 x4, 4S
- 다루는 내용: 부품 선정, 붐 재질, 배터리 위치, PID
- 교훈:
  - 납작한 카본 띠(15x3 mm)로 만든 붐은 휘어서 원형 튜브로 바꿨다. 우리가 카본 튜브를 쓰는 것이 맞다는 근거다.
  - 배터리 종류(LiPo/Li-ion)마다 무게가 달라서 CG를 맞추려면 배터리 방향과 위치를 바꿔야 했다. 배터리별 장착 위치 표시가 필요하다.

### [3] Another mini Talon QuadPlane Conversion (Discourse)
- 링크: https://discuss.ardupilot.org/t/another-mini-talon-quadplane-conversion/64398
- 구성: Mini Talon 4+1 재제작
- 교훈: 앞서 검증된 빌드의 파라미터와 레이아웃을 그대로 가져와 시행착오를 줄였다.

### [4] X-UAV Mini Talon VTOL Project (ItsQv 위키)
- 링크: https://www.itsqv.com/QVM/index.php/X-UAV_Mini_Talon_VTOL_Project
- 구성: 틸트 트라이, 1,770 g, 4S 5200, Matek F405-Wing
- 문서 구성이 모범적이다. 모터 마운트 개정 이력, 출력 방향과 인필 권장값이 붙은 STL, Matek 핀 배정까지 들어간 배선도, 기본값에서 바꾼 파라미터 목록, 서보 캘리브레이션 절차가 모두 있다.
- 교훈: 좌우 틸트 각이 대칭이 아니면 천이 중 롤이 생긴다. 위조 서보를 주의해야 한다.

### [5] QuadPlane Conversion of Volantex Ranger EX (Part 1/2) (Discourse)
- 링크: https://discuss.ardupilot.org/t/quadplane-conversion-of-volantex-ranger-ex/11533 , https://discuss.ardupilot.org/t/quadplane-conversion-of-volantex-ranger-ex-part-2/18841
- 구성: 스팬 약 2 m, 4.1 kg, 4S 10 Ah, X 쿼드
- 교훈:
  - 바람 부는 쪽으로 선회하다 실속을 겪은 뒤, 피토 대기속도 센서가 필수라는 결론을 냈다. 설정값은 ARSPD_FBW_MIN 12, FBW_MAX 22, Q_ASSIST_SPEED 12 m/s였다.
  - 펌웨어 업그레이드 뒤 Q_FRAME_CLASS가 바뀌어 기체가 수직으로 치솟았다. 업그레이드 뒤에는 파라미터를 비교하고 모터 테스트를 다시 해야 한다.
  - 피토는 오염에 약하다. 캘리브레이션할 때는 피토를 덮어 둔다.

### [6] Volantex Ranger 2000 / VTOL Build & How-to (Discourse)
- 링크: https://discuss.ardupilot.org/t/volantex-ranger-2000/122825 , https://discuss.ardupilot.org/t/vtol-build-how-to/125796
- 구성: 스팬 2 m, 약 3.8 kg(우리와 거의 같은 급), 2212 1400KV x4, 8x6 프롭, 4-in-1 60A, 4S5P Li-ion, 16 mm 카본 튜브
- 교훈:
  - 리프트 추력은 전체 중량의 1.5~2.0배를 목표로 한다.
  - 전류 병목이 있었다. 호버 전류를 합치면 최대 약 138 A인데, XT60(30 A 연속)과 파워모듈(60 A)로는 감당할 수 없다. 배선 굵기, 커넥터, PM 정격을 따로 계산해야 한다.
  - 시험 순서: 조립 → 배선 확인 → PM 설정 → 배터리 없이 ESC 범위 설정 → 지상에서 서보 점검 → 테더 호버 → 자유비행.
  - 날개 비틀림을 줄이려고 H 배치를 택했다.
  - 비행으로 검증하기 전에는 STL을 공개하지 않는다(버전 관리).

### [7] Fully 3D Printed Twin Boom VTOL QuadPlane (Discourse)
- 링크: https://discuss.ardupilot.org/t/fully-3d-printed-vtol-quadplane-suggestions-for-pusher-motor-selection/130356
- 구성: 완전 3D 프린팅 트윈붐 4+1, 스팬 2 m, 52 dm², MTOW 7 kg, 6S 22 Ah. 조사한 사례 중 형식이 우리와 가장 비슷하다.
- 교훈: 푸셔 조합으로 15x10~16x8 프롭에 400~600 KV 모터(AT4120 500KV 등)를 추천받았다. 피치 속도는 실속속도의 약 2배로 잡고, eCalc로 순항 효율점을 확인한다. 우리 기체 크기에 맞춘 푸셔 선정 근거표가 필요하다.

### [8] Forward transition pitch-up in inverted V-tail pushers (Discourse)
- 링크: https://discuss.ardupilot.org/t/foreword-transition-pitch-up-in-inverted-v-tail-pushers-demonstration/145023
- 구성: Kite3, 역V 꼬리 푸셔 VTOL
- 교훈:
  - 천이 중 기수가 약 12° 올라갔다가 고정익 모드로 넘어가면서 급히 내려갔다. 꼬리를 떼고 시험하자 기수 상승이 오히려 커져서 프롭 후류 가설은 기각됐다. 추력선 정렬 문제로 추정됐다.
  - 대응책: 푸셔 마운트에 다운쓰러스트를 준다. 엘리베이터 트림을 천이 기준으로 잡고 천이 시간을 줄인다. 로그에서 피치 I항 와인드업(PIDP.I, AETR.SS)을 확인한다.
  - 포드 푸셔와 역U 꼬리를 쓰는 우리 기체도 푸셔 추력선과 CG의 높이 차이를 반드시 검토해야 한다.

### [9] Quadplane crash during transition – log analysis (Discourse)
- 링크: https://discuss.ardupilot.org/t/quadplane-crash-during-transition-log-file-analysis/49009
- 구성: 델타익 X 쿼드플레인
- 교훈: 수동 FBWA 시험 없이 바로 자동 미션을 하다 추락했다. 실속속도와 선회 특성을 먼저 측정하고 대기속도 센서를 검증해야 한다. 시험 단계를 건너뛰면 안 된다.

### [10] VTOL crash after FBWA transition (MFE Fighter 2430, Discourse)
- 링크: https://discuss.ardupilot.org/t/vtol-crash-after-fbwa-transition-could-not-save-with-qhover/78591
- 구성: 10 kg 4+1, CUAV X7
- 교훈: 옛 펌웨어 PID 체계의 값(P 0.04~0.08)을 4.1에 그대로 넣는 바람에 고정익 제어가 거의 되지 않았다. 펌웨어 버전과 파라미터 세트는 함께 관리해야 한다. 비상시에는 QRTL보다 QHOVER나 QSTABILIZE로 돌아가는 편이 낫다. 지상에서 조종면 방향을 반드시 확인한다.

### [11] Quadplane Crash (QLoiter flip, Discourse)
- 링크: https://discuss.ardupilot.org/t/quadplane-crash/83235
- 교훈: 1번 모터가 최대 출력에서도 추력을 내지 못했고, 원인은 프롭 파손이나 ESC 고장으로 추정됐다. 그 전에 진동 증가라는 전조가 있었다. 앞 모터 출력이 뒤 모터보다 계속 높았는데, 이는 CG가 앞쪽에 있었다는 뜻이다. 대응: 비행 전 프롭 점검, 나사 풀림 방지제 사용, 모터 출력 균형으로 CG 확인.

### [12] Request for Crash Analysis of an all-electric quadplane (Discourse)
- 링크: https://discuss.ardupilot.org/t/request-for-crash-analysis-of-an-all-electric-quad-plane-vtol-plane/116493
- 교훈: 풍속 11~12 m/s에서 RTL 도중 날개나 붐 구조가 손상된 것으로 보인다(대기속도가 떨어지기 전에 이미 날개가 처졌다). 대기속도 오차 때문에 Q_ASSIST가 반복해서 걸렸다. 붐과 날개 결합부의 강도, 비행 전 구조 점검, 풍속 한계 설정이 필요하다.

### [13] Tiltrotor crash: Q_ASSIST, 100 transitions/sec (Discourse)
- 링크: https://discuss.ardupilot.org/t/tiltrotor-crash-because-of-q-assist-and-100-transitions-in-a-second/110419
- 교훈: 착륙 접근 중 대기속도가 FBW_MIN 근처에서 오르내리자 Q_ASSIST가 반복해서 켜지고 꺼졌다. 권장 설정은 Q_ASSIST_SPEED = ARSPD_FBW_MIN이고, 이 값을 실속속도보다 25% 이상 높게 둔다.

### [14] Motor compass calibration of quad plane (Discourse)
- 링크: https://discuss.ardupilot.org/t/motor-compass-calibration-of-quad-plane-vtol-uav/131215
- 교훈: 리프트 모터 전류가 크면 나침반이 간섭을 받는다. 전류 변화에 따라 자기장 크기가 5~10% 넘게 바뀌면 문제다. 나침반은 전력선에서 15~20 cm 이상 떨어뜨리고, MagFit(VTOL과 고정익 모드에서 각각 360° 선회한 로그)으로 보정한다.

### [15] Building a Titan Viper: first 3D-printed VTOL (개인 블로그)
- 링크: https://wboayue.com/posts/my-first-3d-printed-drone/
- 교훈: LW-PLA는 실이 날리고 약해서 전장품을 설치하는 동안에도 부서졌다. 인필 3~4%, 출력 속도 50 mm/s로 뽑았고 긴 부품은 휘었다. 하드 랜딩에서 폼보다 약해서 다시 출력해야 했고, 저자는 결국 일반 PLA로 바꿨다. 착륙 충격을 받는 부위의 재질과 예비 부품 계획이 필요하다.

### [16] VTOL Plane Project – Follow our journey (Discourse, 학생팀)
- 링크: https://discuss.ardupilot.org/t/vtol-plane-project-follow-our-journey/52345
- 교훈: 첫 시험에서 기체가 뒤집혔지만, 비슷한 기체(Nimbus)의 검증된 파라미터를 가져와 며칠 만에 안정화했다. Q모드 PID는 고정익 PID와 따로 튜닝해야 한다. 서보 고장이 진동으로 나타났다.

### [17] Hee Wing Ranger T1 VTOL conversion (Discourse)
- 링크: https://discuss.ardupilot.org/t/hee-wing-ranger-t1-vtol-conversion/82150
- 교훈: 추력이 부족해서 천이 중 속도가 목표에 못 미쳤고, 기체가 너무 작아 실용성이 없다는 결론이 났다. 푸셔 정적추력과 천이 가속 여유를 미리 계산해야 한다.

기타 참고:
- ArduPilot QuadPlane Setup Tips: https://ardupilot.org/plane/docs/quadplane-tips.html
- Building a QuadPlane: https://ardupilot.org/plane/docs/quadplane-building.html
- VTOL Tuning Process: https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html
- Arrow Air Spearhead 레퍼런스(12개 항목 비행 전 체크리스트, SITL 선행): https://arrowair.com/spearhead/reference-guide/ardupilot-quadplane
- RCGroups HoverflyDart: https://www.rcgroups.com/forums/showthread.php?2113018
- Skyhunter 1800 VTOL: https://discuss.ardupilot.org/t/skyhunter-1800-vtol-y3/33995
- H-frame motor layout: https://discuss.ardupilot.org/t/h-frame-motor-layout/61040
- Circumferential motor tilt: https://discuss.ardupilot.org/t/circumferential-motor-tilt-for-increased-yaw-authority/83570

---

## 2. 우리 빌드 패키지에 들어가야 할 항목 (중요도 순)
(★ = 놓치기 쉽거나 현재 문서에 없는 항목)

1. ★ **모터 정렬 사양과 측정 절차**
   - 붐과 모터 마운트의 수직 공차(±1°)를 정한다.
   - 요 권한을 위한 의도적 틸트를 넣는다(H 배치면 안쪽으로 1~2°).
   - 프롭 끝 높이로 기울기를 재는 벤치 측정법과, 로그 RCOU 대각 차이로 합격을 판정하는 기준을 넣는다.
   - 프린팅 마운트는 공차가 쌓이므로 지그나 키 형상으로 각도를 고정한다.
   - 근거: [1], 공식 tips, [6]
2. ★ **붐·날개 비틀림 강성 확인**
   - 모터 최대 추력을 정하중으로 걸어 붐 끝의 처짐과 비틀림을 재고, 각도 변화 한계를 정한다(예: 1° 미만).
   - 붐-날개 클램프와 프린트 부품의 크리프도 점검한다.
   - 근거: 납작 카본 붐 실패 [2], 구조 손상이 추락으로 이어진 사례 [12], [6]
3. ★ **전력 계통 전류 예산**
   - 호버 최대 전류 합계(ESC 4개 + 푸셔)를 계산한다.
   - 배선 AWG, 커넥터(XT60/XT90/AS150), PM 정격, 퓨즈와 안티스파크, 배터리 C-rate를 표로 정리한다.
   - 근거: [6]
4. ★ **시험 비행 단계 계획과 통과 기준**
   - 순서: 벤치(배터리 없이 ESC 설정과 모터 방향 확인) → 테더 호버 → QSTABILIZE/QHOVER 저고도 → QAUTOTUNE → 고정익 단독 비행(활공·FBWA)으로 실속속도와 트림 측정 → 수동 천이 → QLOITER/QRTL → 자동 미션.
   - 단계마다 합격 기준과 확인할 로그 항목을 정한다.
   - 근거: 단계를 건너뛰다 추락한 사례 여럿 [9][10][6]
5. ★ **대기속도(피토) 장착과 검증**
   - 프롭 후류와 포드의 영향을 받지 않는 위치에 단다(기수 앞이나 날개 앞전 바깥).
   - 배관, 캘리브레이션 절차, ARSPD_FBW_MIN, Q_ASSIST_SPEED(실속속도 x1.25 이상)를 정한다.
   - 근거: 피토 오류로 생긴 실속과 Q_ASSIST 반복 작동 사례 [5][12][13]
6. ★ **푸셔 추력선과 천이 피치 거동 검토**
   - 포드 푸셔의 추력선이 CG보다 몇 mm 위나 아래에 있는지 계산한다.
   - 다운쓰러스트나 업쓰러스트 각도를 조정할 수 있는 마운트와, 천이용 엘리베이터 트림을 설계한다.
   - 근거: 역V 꼬리 푸셔의 천이 피치 문제 [8]
7. ★ **나침반·GPS 배치와 자기 간섭 대책**
   - 나침반을 전력선과 ESC에서 15~20 cm 이상 떨어뜨린다. 붐 끝 ESC까지 가는 배선 경로도 함께 고려한다.
   - MagFit 절차와 COMPASS_MOT 판정 기준을 넣는다.
   - 근거: [14]
8. **파라미터 파일과 버전 관리**
   - 펌웨어 버전을 고정하고, 기본값에서 바꾼 값을 담은 .param 파일을 원본으로 관리한다.
   - 업그레이드 뒤에는 파라미터를 비교하고 모터 테스트를 다시 한다.
   - 포함할 값: Q_FRAME_CLASS/TYPE, Q_M_THST_HOVER, Q_TRIM_PITCH, Q_ASSIST_*, Q_TRANSITION_MS, 배터리 페일세이프.
   - 근거: [5][10][4]
9. ★ **진동 관리**
   - FC 방진 마운트, 프롭 밸런싱, 붐 공진 확인을 넣는다.
   - 로그 VIBE 판정 기준(30 m/s² 미만)과 하모닉 노치 필터 설정(ESC 텔레메트리나 스로틀 기반)을 정한다.
   - 붐이 긴 프린팅 기체는 공진에 약하다.
   - 근거: [11]
10. **CG 측정과 배터리 위치 표시**
    - 실측 CG 지그와 배터리 종류별 위치 표식을 만든다.
    - 호버 중 앞뒤 모터 출력 차이(로그 RCOU)로 CG 오차를 판정하는 방법을 넣는다.
    - 근거: [2][11]
11. ★ **비상 절차와 페일세이프 표**
    - 천이에 실패하면 QSTABILIZE나 QHOVER로 복귀한다(QRTL 금지).
    - RC, 배터리, GCS 페일세이프 동작과 Q_ASSIST 설정, 리프트 모터 하나가 고장 났을 때의 대응을 정한다.
    - 근거: [10][13]
12. **비행 전·후 체크리스트**
    - 프롭 균열, 나사 풀림 방지제, 붐 클램프 토크, 조종면 방향, 피토 커버 제거, 배터리 내부저항 기록.
    - 근거: [11], Arrow Air
13. **추진계 근거표(eCalc 또는 실측 추력대)**
    - 리프트 추력 대 중량 1.5~2.0, 푸셔 정적추력, 피치 속도(실속속도 x2), 천이 가속 여유.
    - 실측 추력과 전류 그래프를 첨부한다.
    - 근거: [6][7][17]
14. ★ **3D 프린팅 재료 내구성과 예비 부품 계획**
    - LW-PLA는 하중을 받지 않는 곳에만 쓰고, 랜딩기어와 마운트는 PETG로 뽑는다.
    - 하드 랜딩 때 대신 부러질 희생 부품을 정하고, 예비 출력 목록을 둔다.
    - 긴 부품의 휨 대책을 넣는다.
    - 근거: [15]
15. **배선도와 핀 배정표**
    - FC 출력 번호를 ArduPilot QuadPlane 모터 순서에 맞춰 매핑하고, 서보 기능 번호와 ESC 텔레메트리를 정리한다.
    - 페이로드(짐벌·영상) 전원은 따로 분리한다.
    - 근거: [4][6]
16. **SITL 사전 연습**: 우리 파라미터로 천이, 페일세이프, 미션을 미리 시뮬레이션한다. (근거: Arrow Air)
17. **로그 분석 가이드**: 첫 비행 뒤 VIBE, RCOU 균형, BAT 전압 강하, ARSP, 전류 대비 MAG, 천이 중 PIDP.I를 확인한다. (근거: [1][8][14])
18. **운용 한계표**: 최대 풍속(호버와 천이), 최소 배터리 전압, 최대 호버 시간. (근거: [12])
19. **개정 이력과 검증 상태 표시**: 비행 검증 전 설계라는 표시와 부품별 버전. (근거: [6][4])
