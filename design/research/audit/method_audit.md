# 진행 방식·작업 방식 감사 v2 (2026-10-04)

1.8 m 트윈붐 쿼드플레인 · 8개 주제 재감사 + 적대적 검증 + 도구 개선. 이전 판: `method_audit_v1.md`. 보기 좋은 판: `method_audit.html`.

## 요약

- **무게가 닫히지 않는 것이 뿌리.** 목표 4.4 kg, 최신 계산기 추정 4.95 kg, 여유 10 %로 닫으면 약 6.3 kg이고 그때 리프트 T/W 1.87 < 2.0.
- **전제가 바뀜.** 리프트 = T-MOTOR MN501-S 360KV × 4(6S급), 푸셔 = MFE M5020 KV200(12S급). M5015·12S 기준 추력 근거는 무효, 코드 기본값은 아직 옛 값.
- **점검 도구가 나아짐.** 예전 verify가 놓친 무게 초과·LW 재료·조각 셸·낡은 AVL·guard 우회를 이제 FAIL 10 / STALE 9로 드러냄. Stop 훅은 새 FAIL만 막음.
- **숫자는 20:06~21:03 스냅숏.** 다른 워크플로 3개가 계산기·CAD·해석을 고치는 중. STALE 결과는 근거로 쓰지 않음.

고침 32 · v1에서 남음 64 · 새로 찾음 58 · 남은/새 항목 중 높음 32 · 기각 6

## 1. 한눈에 보기

| 주제 | v1 | v2 | 변화 | 한 줄 평가 | 고침 | 남음 | 새로 | 높음 |
|---|---|---|---|---|---|---|---|---|
| 사이징·무게 | C | C | = | LW-PLA 밀도 오류는 고쳤지만 4.4 kg이 닫히지 않음. 요구사항(4.4 kg·실속 10 m/s·1.8 m·출력물 1.5 kg)을 한꺼번에 만족하는 해가 없음 | 4 | 7 | 6 | 3 |
| 공력·안정성 | B | B- | ↓ | AVL은 시위 235·상반각 0°로 다시 돌렸음. 하지만 무게 4.4 kg 기준이고 실속이 이미 10 m/s를 넘으며, 21:03 계산기 변경 뒤 다시 STALE | 1 | 6 | 5 | 1 |
| VTOL·ArduPilot | C | C+ | ↑ | 파라미터·페일세이프·천이 속도는 문서대로 고쳐짐. 리프트 모터가 MN501-S 360KV(6S)로 바뀌어 추력 근거가 무효, 코드 기본값은 아직 M5015·12S | 8 | 6 | 9 | 5 |
| 구조 | C | C | = | 계산기에 비틀림·붐 진동 점검이 들어감. CAD는 3.3 kg 기준이라 중앙 스파가 4.4 kg에서 허용 초과, 비틀림 하중 식 두 개가 3.1배 차이 | 2 | 10 | 9 | 5 |
| 출력·체결 | B | B- | ↓ | 인서트 온도·구멍·보스 지름은 고쳐짐. 모디파이어가 꼬리에만 있고, 슬라이서 설정이 5곳에서 서로 다르며 실제 슬라이스가 없음 | 6 | 9 | 7 | 4 |
| CAD 방법 | B | C | ↓ | 도구 선택은 그대로 맞음. 서로 다른 시점의 파트가 섞이고, 동체 중앙 셸이 12 mm 조각으로 나왔는데 어떤 점검도 못 잡았음(지금은 verify가 잡음) | 5 | 9 | 10 | 4 |
| 진행 방식 | D | D+ | ↑ | 기준 문서가 커밋되고 CAD 코드 체크포인트(1d9d18c)가 생김. 하지만 리비전 중 설계 입력이 바뀌고, 합격 기준·시편·시험기가 아직 없음 | 3 | 9 | 6 | 8 |
| AI 에이전트·하네스 | D | C | ↑ | 훅·소유표·만든 사람≠판정자 구조가 생김. 워크플로 15/28회가 중단됐고 단계별 커밋이 없음. guard의 cp949 우회는 이번에 막음 | 3 | 8 | 6 | 2 |

등급: A 그대로 진행 / B 일부 보완 / C 비행 전 결함 / D 작업 구조 변경. v2 등급은 판정 담당이 조정한 값. 도구 개선(5장)은 등급 뒤에 들어가 아직 반영하지 않음.

### 판정 담당이 기각한 지적

| 주제·ID | 원래 지적 | 기각 이유 |
|---|---|---|
| VTOL·ArduPilot V-2 | 보수적 Tmax 하나로 전류·rpm 계산(46 A, 8,300 rpm) | KV220×12S 가정이었고, 리프트 모터가 MN501-S로 바뀌어 근거가 없어짐. '설계 추력과 100 % 추력 분리' 원칙만 V-3에 합침 |
| VTOL·ArduPilot V-5 | 기본 FC가 12S를 직접 받지 못함, 부품표가 6S 그대로 | 6S급 MN501-S 기준이면 문제가 아닐 수 있음. H743-WING V3 전압 범위는 출처 페이지가 403/404라 확인 못 함. 전압 결정 뒤 다시 확인 |
| CAD 방법 N12 | 슬라이서 CLI가 설치되어 있지 않음 | Bambu Studio 02.05 CLI가 설치되어 있음(PATH에만 없음) → cad-10에 반영 |
| 출력·체결 N3 | 모디파이어를 STL로 따로 내보내면 위치가 어긋나므로 3MF에 넣어야 함 | 포럼·#10489 근거에 URL이 없어 출처 규칙 위반. 방향은 타당하므로 출처를 붙여 다시 제출 |
| 진행 방식 P5 | CAD 반복 단위가 기체 전체 | build_all.py에 이미 --only(모듈 단위)와 --reuse-fus가 있음. 남는 문제(입력 해시로 낡은 모듈 자동 선택)는 CAD cad-5·N1에 포함 |
| 공력·안정성 P7(판정) | 수평꼬리가 0010으로 바뀌어 악화 | 옛 감사 때도 0010이었음. 0009 CDCL 문제만 open·low로 남김 |

## 2. 이번에 고쳐진 것 (32건)

| 상태 | ID | 주제 | 심각도 | 내용 | 근거 | 다음 할 일 | 담당 |
|---|---|---|---|---|---|---|---|
| 고침 (이전 새로) | N4 | CAD 방법 | 높음 | verify가 STALE 결과를 PASS로 세고, 일부만 검사한 driver_path 결과를 그대로 썼던 문제 | 감사 때 verify.py:206-231 stale()은 문구만 붙임. driver_path n_screws 8 대 screw_audit 88 **도구 개선:** 새 상태 STALE(PASS로 안 셈, --strict면 FAIL), argv 없으면 '부분 실행 여부 모름', 도구 간 나사 수 차이 WARN, unknown 길이 FAIL **판정 보정:** unknown 길이는 10개가 아니라 6개 | CAD 점검 도구가 결과에 argv를 기록하게(CAD 점검 도구 담당) | CAD 점검 도구 담당 |
| 고침 (이전 새로) | N1 | 진행 방식 | 높음 | 기준 문서가 git에 한 번도 들어가지 않았던 문제 | 감사 뒤 857260f(REQUIREMENTS·DECISIONS·CHANGE_REQUESTS), e712ac1(REV2_REQUIREMENTS) 커밋 **도구 개선:** verify [6] 기준 문서 git 추적 점검 → PASS | 없음 | 통합 담당 |
| 고침 (이전 새로) | N1 | AI 에이전트·하네스 | 높음 | guard_edit.py가 한글 경로 + cp949 stdin에서 해석에 실패하면 통과(exit 0)시키던 문제 | 판정 담당이 Git Bash(cp949, PYTHONIOENCODING 없음)에서 REQUIREMENTS 편집 페이로드가 exit 0으로 끝나는 것을 재현 **도구 개선:** stdin을 바이트로 읽어 UTF-8 해석, 실패하면 막음(fail-closed), file_path 없는 Edit도 막음. test_hooks.py 24건 PASS, guard 최대 0.07 s | 하네스 변경을 검토·커밋(통합 담당) | 통합 담당 |
| 고침 (이전 새로) | N6 | 사이징·무게 | 중간 | verify.py와 Stop 훅이 무게 미닫힘과 CAD·계산기 출력물 차이를 통과시키던 문제 | 감사 때: --no-cad와 Stop 훅은 PASS, 전체 verify는 CAD 쪽 STALE FAIL. mass_cg 점검은 printed_if_all_PLA와 design_mVtol_g를 보지 않았음 **도구 개선:** verify [2] 무게 닫힘 게이트(입력 < 1.10×추정이면 FAIL), [3] CAD PLA 환산 대 계산기 ±15 %, design_mVtol_g ≠ 4400이면 STALE **판정 보정:** 'verify가 PASS'는 --no-cad와 Stop 훅에서만 맞는 말(전체 verify는 이미 FAIL) | 기준선은 워크플로 3개가 끝난 뒤 통합 담당이 다시 저장 | 통합 담당 |
| 고침 (이전 새로) | V-10 | VTOL·ArduPilot | 중간 | 파라미터 이름과 모듈 상수 일관성을 자동으로 점검하지 않던 문제 | 감사 때 verify는 문법과 스모크만 봄. KV 160/220 불일치와 geom 3.3 kg을 못 잡음 **도구 개선:** check_params.py(4.7.1), check_consistency.py(모터 KV·셀·추력, 무게 기준 5곳) → verify [5]. 지금 KV 220/160 WARN, 무게 3.3 kg 3곳 WARN | MN501-S 반영 뒤 경고가 사라지는지 확인 | 통합 담당 |
| 고침 (이전 새로) | N9 | CAD 방법 | 중간 | Stop 훅이 --no-cad만 돌려 CAD 상태를 보지 않던 문제 | 감사 때 stop_check.py:12 verify.py --no-cad **도구 개선:** stop_check.py가 verify --new-only 전체 실행, 기준선에 없거나 수치가 나빠진 FAIL만 막음. 훅 JSON은 바꾸지 않음 | 기준선 재저장(워크플로 3개 종료 뒤) | 통합 담당 |
| 고침 (이전 새로) | N8 | 진행 방식 | 중간 | Stop 훅이 --no-cad만 돌려 CAD FAIL·예산 초과에도 세션이 PASS로 끝나던 문제 | stop_check.py:12 **도구 개선:** CAD N9와 같은 변경 | 없음 | 통합 담당 |
| 고침 (이전 일부) | P10 | 진행 방식 | 중간 | verify가 무게 예산과 CAD 실패를 완료 판정에 반영하지 않던 문제 | 감사 때 --no-cad PASS(5.148 kg은 WARN) **도구 개선:** 무게 닫힘 FAIL, 기준선·--new-only로 Stop 훅은 새 FAIL만 막음 | 기준선 재저장 | 통합 담당 |
| 고침 (이전 새로) | N7 | AI 에이전트·하네스 | 중간 | STALE 결과와 일부만 검사한 결과가 PASS로 집계되던 문제 | 감사 때 verify.py:18 STALE은 종료 코드에 영향 없음 **도구 개선:** CAD N4와 같은 변경 | 없음 | 통합 담당 |
| 고침 | S3 | 사이징·무게 | 낮음 | 날개 하중 상한 110 g/dm² 점검이 들어감 | airframe_design.html 837행. 4.4 kg 104 g/dm²(통과), 5.15 kg 122(주의), 닫힘 6.7 kg 158(빨강) | 요구 무게가 바뀌면 상한도 다시 정하기 | 통합 담당 |
| 고침 | S4a | 사이징·무게 | 낮음 | 사이징의 외피 밀도가 LW-PLA 0.60에서 일반 PLA로 바뀜 | MAT 205행 주석, printPlan 부품 9개 모두 mat:'PLA'(678~686행) | 없음 | 통합 담당 |
| 고침 | S5 | 사이징·무게 | 낮음 | 축척식이 고정 + 면적 + 부피 꼴로 바뀜 | skinT 최소 0.42 mm(635행), 출력물 목표 (b/1800)² 축척(725행), 부품 합산 | 1677행 옛 회귀식 문구만 정리(S1) | 통합 담당 |
| 고침 (이전 새로) | N6 | 공력·안정성 | 낮음 | verify.py에 공력 결과 점검이 없던 문제 | 감사 때 공력 결과를 보는 점검 코드 0건(verify.py가 analysis를 언급만 함) **도구 개선:** verify [4] aero: hash.shape를 geom과 지금 computeDesign 양쪽과 비교, m 대 m_budget 10 %, 나선 ≥ 4 s, 실속 ≤ 11 m/s, 문서·export 시각 **판정 보정:** '검색 0건'이 아니라 '공력 결과 점검 코드 0건' | 없음 — 21:03 계산기 변경 직후 b1500/1800/2200 세 개가 STALE로 바뀌는 것을 실제로 잡음 | 통합 담당 |
| 고침 | V1-1 | VTOL·ArduPilot | 낮음 | 리프트 모터를 CG 기준 앞뒤 대칭으로 두고 X 프레임을 쓰는 방식 유지 | 4.4 kg에서 xf 101 / xr 1041 / xCG 571 → 팔 길이 470/470 | 유지 | 통합 담당 |
| 고침 | V1-2b | VTOL·ArduPilot | 낮음 | 푸셔 지면 간격이 50 mm 이상이 됨 | G.clr.pushGround 60 mm | 유지 | 통합 담당 |
| 고침 | V1-5 | VTOL·ArduPilot | 낮음 | 천이 속도 공식이 문서 권장과 맞음 | flight.js:46,49 AIRSPEED_MIN = ceil(1.3·Vs), ASSIST = MIN − 3 → 4.4 kg에서 16/13 | 무게·실속이 정해지면 다시 계산 | 조립 설명서 담당 |
| 고침 | V1-5b | VTOL·ArduPilot | 낮음 | 페일세이프가 문서 권장값으로 들어감 | flight.js:202 Q_TRANS_FAIL_ACT 1, 215 Q_OPTIONS 32, 229 BATT_FS_LOW_ACT 6 | TECS_LAND_ARSPD만 추가(V-8) | 조립 설명서 담당 |
| 고침 | V1-7b | VTOL·ArduPilot | 낮음 | 4.7.1 파라미터 이름·단위가 반영됨 | flight.js:20 FW 4.7.1, Q_A_ACC_R_MAX 400 **도구 개선:** check_params.py가 4.7.1 이름 5722개와 대조 → 모르는 이름 0개 | 없음 | 조립 설명서 담당 |
| 고침 | V1-7c | VTOL·ArduPilot | 낮음 | 호버 스로틀 시작값이 0.25가 됨 | flight.js:54 | MN501-S 추력표로 다시 확인 | 조립 설명서 담당 |
| 고침 | V1-8 | VTOL·ArduPilot | 낮음 | 웨더베이닝이 추가됨 | flight.js:218-220 | 유지 | 조립 설명서 담당 |
| 고침 | S11 | 구조 | 낮음 | 날개 뿌리 일체·연속 스파 유지 | parts_wing.py:326, iface_wing_fus.py:111-116 | 유지 | 날개 담당 |
| 고침 | S8 | 구조 | 낮음 | 재료를 일반 PLA 하나로 정해 종결 | REQUIREMENTS 전부 일반 PLA, 밀도 1.24 | 무게 영향은 사이징 N1 | 통합 담당 |
| 고침 | P11 | 출력·체결 | 낮음 | 보스 Ø8 이상, 벽 검사를 모듈별로 호출 | cadlib.py:129(Ø8 보스), :43 INSERT_BOSS_D 7.4 | 상수명 정리(경미). 벽 두께는 구조 S10 | 통합 담당 |
| 고침 | P12 | 출력·체결 | 낮음 | 인두 온도 225~240 °C로 설명서 수정 | assembly.js:53 ironT [225,240]. design/cad/REV2_REQUIREMENTS.md:10 H항은 200~220 그대로 | rev3 요구 문서 갱신 | 조립 설명서 담당 |
| 고침 (이전 남음) | P14 | 출력·체결 | 낮음 | 45° 오버행 자동 검사가 없던 문제 | 감사 때 cadlib·design/cad/tools·tools 어디에도 없음 **도구 개선:** tools/overhang_check.py(STL 법선 45°, 베드 면 제외, 추정) → verify [3] INFO. 500 mm² 넘는 파트 27개 | 근사값이므로 슬라이서 미리보기로 확인 | CAD 점검 도구 담당 |
| 고침 (이전 남음) | P7 | 출력·체결 | 낮음 | 일정 모델의 접착 경화 대기가 사라짐 | assembly.js:501 STEPS_H 경화 값 전부 0 → guide.js:79 nCure = 0 **판정 보정:** 감사는 open이었으나 판정 담당이 반증 → 고침 | '경화 0회' 문구와 fallback 6만 정리 | 조립 설명서 담당 |
| 고침 | P8 | 출력·체결 | 낮음 | 인서트 구멍 Ø4.2 + 세로·가로 4.0~4.3 시편 계획 | cadlib.py:39, assembly.js:240 T1 | 시편 STL 생성(CR 4번) | 통합 담당 |
| 고침 | P9 | 출력·체결 | 낮음 | 막힌 구멍 깊이 6.7, 나사 끝 여유 명시 | cadlib.py:41, parts_wing.py:61. 방화벽 경고 4개는 Ø3.5 관통이라 실제 문제 아님 | screw_audit가 관통 뒤쪽을 구분하도록 개선 가능 | 통합 담당 |
| 고침 (이전 일부) | cad-1 | CAD 방법 | 낮음 | CAD 환경 버전이 고정되어 있지 않던 문제 | 설치 build123d 0.11.1 / OCP 7.9.3.1.1, 최신 0.13.0(OCP 8.0.1) **도구 개선:** tools/toolchain.json, requirements-cad.txt, verify [6]에서 설치 버전 비교 → PASS | 업그레이드는 rev3 시작 때 벤치마크 후 | 통합 담당 |
| 고침 | cad-7 | CAD 방법 | 낮음 | 퍼지·미소 이동 우회는 적절(유지) | fus_common.py:63-89 | 없음 | 통합 담당 |
| 고침 | cad-8 | CAD 방법 | 낮음 | 다른 CAD 도구로 바꿀 이유 없음(유지) | DECISIONS 2026-10-04 코드 CAD 결정 | 없음 | 통합 담당 |
| 고침 (이전 일부) | A6 | AI 에이전트·하네스 | 낮음 | 점검 진입점에 변형 시험이 없고 한계값이 중복되던 문제 | 감사 때 verify.py:245-247에 1400~1600 하드코딩 **도구 개선:** tools/limits.json 한 곳(출처 포함), tools/test_verify.py(241 mm·LW·조각·회전·M3×10·나사 수 불일치 변형 시험) PASS | 없음 | 통합 담당 |

## 3. 아직 남은 것 (64건, 심각도 순)

| 상태 | ID | 주제 | 심각도 | 내용 | 근거 | 다음 할 일 | 담당 |
|---|---|---|---|---|---|---|---|
| 일부 | S4b | 사이징·무게 | 높음 | 설계 무게 4.4 kg이 닫히지 않음 | 감사 시점 추정 5.148 kg, 닫힘 5.6 kg(여유 0 %)/6.7 kg(여유 10 %). 최신 verify(MN501-S 반영 중인 계산기): 추정 4.95 kg, 닫힘 6.3 kg, 그때 T/W 1.87 < 2.0 → FAIL(기준선) | 선택지 A~D를 CHANGE_REQUESTS에 올려 사용자가 결정(아래 '사용자가 결정할 것' 1번) | 사용자 |
| 일부 | V1-4 | VTOL·ArduPilot | 높음 | 리프트 T/W 숫자는 맞춰졌지만 그 근거(M5015 3.25 kgf, 12S)가 사용자 정정으로 무효가 됨 | CHANGE_REQUESTS 정정 2: 리프트 = T-MOTOR MN501-S 360KV × 4(6S급). 최신 verify(계산기가 MN501-S로 바뀌는 중): b=1800 추정 4.95 kg에서 T/W 2.68, 닫힘 6.3 kg에서 1.87 < 2.0 **판정 보정:** 사이징 V1(12S 고정 문서화)도 이 항목으로 합침. 감사의 'KV160이면 15"에서 2.93 kgf'는 낙관적이었음(rev3_prep/m5015_spec.md는 1.7~2.1 kgf, 추정) | MN501-S 공식 추력표를 정한 전압·15" 프롭 기준으로 넣고, T0 추력대로 실측한 뒤 다시 계산 | 사용자, 통합 담당 |
| 일부 | S3 | 구조 | 높음 | 붐 회전 고정은 계산만 있고 CAD는 마찰 클램프 그대로 | airframe_design.html:605-611(M3×1, PLA 11.8 MPa), parts_nodes.py 캡 M3×8 2개. 조립 설명서 붐 행은 '관통 M3로 회전 고정'이라 적어 CAD와 다르고 나사 규칙상 불가능 | N4 방식 결정 뒤 rev3에서 구현, 설명서 문구 정정 | 노드 담당, 사용자 |
| 일부 | S4 | 구조 | 높음 | 비틀림 경로: 계산기에 핀·θ·뒤 튜브가 들어갔지만 CAD 중앙 스파는 여전히 slip fit | airframe_design.html:588-604 θ 0.33°, parts_nodes.py:324 'slip fit, trapped', parts_wing.py:586,592 뒤봉은 솔리드 참조 | CAD에 스파 회전 고정과 뒤 튜브 양끝 고정 | 노드 담당, 날개 담당, 통합 담당 |
| 남음 | S5 | 구조 | 높음 | 외측 스파 Ø12/10 여유가 무게에 따라 다시 사라짐(조건부 위험) | 4.4 kg 295 MPa(통과), 5.15 kg 345 MPa(허용 350, 여유 1.4 %). 수렴 무게 5.54 kg. 5.42 kg부터 계산기가 Ø14/12를 고름. 수렴 무게에서 중앙 18/16도 341 MPa(여유 2.6 %) **판정 보정:** 'regressed'가 아니라 조건부 위험. 수렴 무게는 5.7이 아니라 5.54 kg | 닫힘 무게가 정해진 뒤 그 무게로 스파 치수 확정 | 통합 담당 |
| 일부 | P2 | 출력·체결 | 높음 | 인서트 보스가 속 빈 채 출력될 위험: 문서는 고쳐졌지만 모디파이어는 꼬리에만 있음 | out/stl/*__mod100.stl 13개 전부 tail_*. 날개·동체(fus_common.py:729-765)·노드·방화벽은 modifier 없음 | 모든 CAD 모듈이 보스·혀·패드 modifier 볼륨을 내보내게(통합 담당) | 통합 담당, 날개 담당, 동체 담당, 노드 담당 |
| 일부 | P3 | 출력·체결 | 높음 | 출력물 무게가 여전히 목표 초과, 노드블록이 무거움 | manifest PLA 환산 합계 약 2290 g(추정) 대 동결 조건 1680 g. node_block_R 187.1 g(fill 0.5) **판정 보정:** '약 2530 g'은 지난 스냅숏 값, '이전 144 g'은 출처 없음 | 노드블록을 셸 + 리브 + 패드로, 슬라이서로 다시 산출 | 노드 담당, 통합 담당 |
| 일부 | cad-10 | CAD 방법 | 높음 | 슬라이서로 무게·시간·출력 가능성을 검사하지 않음 | build_all.py:574 est_time_h 경험식. Bambu Studio 02.05 CLI(bambu-studio.exe)가 C:\Program Files\Bambu Studio에 있지만 PATH에 없음. slice_check.py는 Prusa/Orca만 찾아 SKIP **도구 개선:** tools/slice_check.py 틀은 생김(지금 SKIP) **판정 보정:** '슬라이서 미설치'는 틀림. 설치 요청은 빼고 Bambu CLI를 쓰기 | slice_check.py에 Bambu CLI 경로 추가 → 대표 5개 파트 슬라이스 | 통합 담당 |
| 남음 | P1 | 진행 방식 | 높음 | 설계 → CAD → 출력 → 시험을 한 방향으로만 진행, 실물 피드백이 늦음 | 시편·호버 리그 기록 없음. rev3_prep에는 계산 스크립트만(boom_vibration_calc.py). 시편 STL은 CR rev3 4번 대기 | 시편·추력대를 CAD와 별도 갈래로 지금 진행 | 사용자 |
| 일부 | P2 | 진행 방식 | 높음 | 요구사항 동결이 문서에만 걸리고 설계 입력에는 걸리지 않음 | rev2 도중 geom_1800.json이 20:09에 바뀜(boom.OD 20 → 25, noseExt 140 → 330). 이 변경은 CHANGE_REQUESTS와 DECISIONS 어디에도 없음. 21:03에도 계산기가 다시 바뀜 **도구 개선:** tools/rev_freeze.py(입력 해시 고정 → 바뀌면 FAIL), 아직 저장 전 **판정 보정:** 'CHANGE_REQUESTS:5가 rev3로 미뤄 둠'은 틀림 — 기록 자체가 없음. process N2를 합침 | 리비전 시작 때 python tools/rev_freeze.py save, computeDesign 수정은 리비전 경계에서만 | 통합 담당, 사용자 |
| 남음 | P3 | 진행 방식 | 높음 | 설계 검토 게이트와 합격 기준 목록이 없음 | design/acceptance.json 없음 | 사용자와 G-A/G-B 항목을 정해 acceptance.json 작성 | 사용자 |
| 남음 | P4 | 진행 방식 | 높음 | 시제품·소형 시험기가 없음 | 실측 무게·추력 기록 없음 | 인서트 보스·날개 이음·노드 시편 출력과 MN501-S 추력대 시험 | 사용자 |
| 일부 | P6 | 진행 방식 | 높음 | git 형상 관리: 감사 뒤 일부 나아졌지만 미커밋이 많음 | 감사 뒤 커밋 857260f·e712ac1·1d9d18c(CAD 코드 체크포인트). 미커밋 743개(대부분 다시 만들 수 있는 산출물: 공력 499, CAD 205). 태그 0개 **판정 보정:** '설계 변경 커밋 0'은 rev2 이후로 한정해야 맞음(111a9a2·2392939는 설계 커밋) | 산출물(analysis/avl, cad/out)은 .gitignore 검토, 하네스 변경(tools/)은 경로 지정 커밋 | 통합 담당, 사용자 |
| 일부 | P9 | 진행 방식 | 높음 | 소유표와 훅은 생겼지만 잠금·작업 중 표가 실제로 안 쓰임 | PROGRESS 작업 중 표 2줄, design/locks 없음, worktree는 main 하나 **도구 개선:** tools/lock.py claim/release/list, guard가 잠금을 읽음 | 워크플로 시작·끝에 lock.py claim/release | 통합 담당 |
| 일부 | A3 | AI 에이전트·하네스 | 높음 | 버전 관리와 체크포인트가 v1보다 나빠졌었음 | 감사 때 미커밋 약 737개 중 약 693개는 다시 만들 수 있는 산출물, 원본 44개(cadlib.py, parts_*.py, fus_common.py, iface_wing_fus.py 포함). 그 뒤 1d9d18c가 CAD 코드를 커밋해 원본 위험은 줄어듦 | 기준선 태그, 단계마다 소유 경로만 커밋, 산출물 .gitignore 검토 | 통합 담당 |
| 일부 | S2 | 사이징·무게 | 중간 | 날개 크기를 순항 효율로 정하고 실속은 상한 제약으로만 써야 함 | 시위 235 고정, 실속 ≤ 12 검사(835행)는 들어감. 순항 L/D 기준은 없고 Vcr = 1.7·Vs(485행), L/D 8 고정(737행) | 순항 L/D ≥ 최대의 90 % 점검 추가, 새 AVL 결과로 L/D 갱신 | 통합 담당, 공력 해석 담당 |
| 남음 | S4c | 사이징·무게 | 중간 | 부피×밀도 모델을 출력 시편 실측으로 보정해야 함 | 실측값 없음. KCAL 1.11은 CAD 값에 맞춘 것(N1) | 시편 3개를 저울로 달고 슬라이서 무게와 비교 | 사용자, 통합 담당 |
| 남음 | S4d | 사이징·무게 | 중간 | AVL을 현재 형상과 무게로 다시 돌려야 함 | aero_summary.md는 아직 시위 245·3.3 kg. 20:38에 b1800_m5.15 실행이 생겼지만 21:03 계산기 변경 뒤 해시 STALE | 해석 워크플로가 끝난 뒤 닫힘 무게로 재실행 | 공력 해석 담당 |
| 남음 | S6a | 사이징·무게 | 중간 | 임무 요구와 W/S–P/W 제약 선도가 없음 | '제약 선도' 검색 0건. REQUIREMENTS에 내구 시간·순항 속도·탑재물 없음(순항 20분은 DECISIONS에만 있음) | 임무를 REQUIREMENTS로 올린 뒤 제약 선도 한 장 추가 | 사용자 |
| 일부 | S6b | 사이징·무게 | 중간 | 무게 성장 여유를 항목별로 관리해야 함 | autoMass margin 1.10(816행) 하나뿐. 항목별 성숙도 여유와 단계별 실측 기록 없음 | N4와 함께 처리 | 통합 담당 |
| 남음 | P3 | 공력·안정성 | 중간 | 워시아웃은 아직 4°. 줄이면 나선 모드가 나빠지므로 이전 권고(0~1.5°)를 고쳐야 함 | plane.avl 설치각 2.5 → −1.5. 저속 나선: 워시아웃 0° 3.6~3.9 s, 1.5° 3.8~4.2 s, 4° 4.3~4.7 s. 순항 e는 4°에서 0.955로 최고 | 워시아웃은 따로 바꾸지 말고 상반각과 함께 정함 | 공력 해석 담당 |
| 일부 | P4 | 공력·안정성 | 중간 | 상반각 0°로 다시 해석했더니 나선 모드가 나빠짐. 변형안 결과는 아직 없음 | 나선 2배 시간: 비행기 저속 4.3 s, VTOL 저속 4.7 s, 순항 8.0/9.2 s. Clβ −0.0331 → −0.0082. b1800_dih2 등 변형안 폴더에 results.json 없음 **판정 보정:** 상반각 0°는 REQUIREMENTS:8, DECISIONS:11에 고정된 요구라 'DECISIONS에 기록'이 아니라 CR 경로. 지금 값은 이미 감사 기준(저속 ≥ 4 s, 순항 ≥ 8 s)을 넘음. archive와는 시위·무게·상반각이 함께 달라 원인을 상반각 하나로 볼 수 없음. high → medium | 상반각 0/1/2° × 워시아웃 표를 완성한 뒤, 바꾸려면 CHANGE_REQUESTS에 올려 사용자가 결정 | 사용자, 공력 해석 담당 |
| 일부 | P5 | 공력·안정성 | 중간 | AVL 입력이 옛 형상이던 문제는 풀렸지만 문서·export는 옛 형상 | plane.avl Cref 0.235, 상반각 0, 해시 f5b8ced1b3f4가 geom_1800에서 다시 계산한 값과 같았음. README(06:27)·aero_summary(06:24)는 '시위 245, 3.3 kg', export는 06:06 판. 21:03 이후 해시 다시 STALE **도구 개선:** 자동 해시 점검은 verify [4]로 해결 | 해석 워크플로가 끝나면 README·aero_summary·aero_report·export 재생성 | 공력 해석 담당 |
| 남음 | P9 | 공력·안정성 | 중간 | XFOIL 극곡선이 아직 Ncrit 9 하나뿐 | xfoil/*.pol 05:54~05:55, run_xfoil.py는 ncrit=9만 | Ncrit 5·7·9와 트립 극곡선, L/D와 실속은 범위로 보고 | 공력 해석 담당 |
| 일부 | V1-3 | VTOL·ArduPilot | 중간 | 3° 기울임 측정 절차는 있지만 드릴 지그가 없음 | flight.js 5-9, T1 GO 3±0.5°(732줄). parts_nodes.py:390은 참조 모델뿐 | 관통볼트 구멍을 3°로 고정하는 출력 지그 추가 | 노드 담당 |
| 일부 | V1-6 | VTOL·ArduPilot | 중간 | 배터리 전압이 정해지지 않음(리프트 6S급, 푸셔 M5020은 12S급) | 계산기는 12S 2600 mAh 약 755 g 기준. airframe_design.html:1516에 6S 문구 **판정 보정:** '부품표를 12S로 갱신' 권장은 기각. 6S급 MN501-S 기준이면 6S 표기가 맞을 수 있음 | 전압을 MN501-S·M5020 사양으로 먼저 정하고(사용자 결정 2번) 부품표 갱신 | 사용자, 통합 담당 |
| 일부 | V1-7 | VTOL·ArduPilot | 중간 | ESC를 새로 골라야 함(MFE 12S 40A ESC는 M5015용) | flight.js:152 Q_M_PWM_TYPE 5(양방향 DShot). SERVO_BLH_POLES 28은 가정값 | MN501-S용 ESC를 고른 뒤 DShot·PWM 기본값과 극 수를 정하기 | 사용자, 조립 설명서 담당 |
| 일부 | V1-9 | VTOL·ArduPilot | 중간 | T1 무게 게이트가 지금 추정 무게로는 반드시 NG | flight.js:734 게이트 = I.mVtol × 1.05(지금 4.62 kg). 추정 4.95~5.15 kg **판정 보정:** 고정값 4.62가 아니라 입력 무게를 따라 움직이는 식 | 무게 결정 뒤 자동으로 맞춰짐(입력을 따라 움직이는 식) | 조립 설명서 담당, 사용자 |
| 일부 | S10 | 구조 | 중간 | 보스 상수가 요구사항보다 느슨함 | cadlib INSERT_WALL 1.6, Ø7.4 기본 검사 < REQUIREMENTS 22줄 '보스 외경 ≥ 8 mm'. 동체·소형 부품은 이 기본값을 씀. 노드만 벽 2.0 검사 **판정 보정:** low → medium | INSERT_WALL 2.0으로 통일(통합 담당) | 통합 담당 |
| 일부 | S2 | 구조 | 중간 | 붐 진동 점검·FFT·노치는 문서화됐고 fn 27 Hz | airframe_design.html:612-617, 886-887. KNODE 0.85는 추정 **판정 보정:** '스로틀 % 표기 오류'는 기각(604~606줄 주석에 근사를 밝혀 둠). 'fn이 낮아졌다'는 비교 근거 없음 | 탭 시험으로 KNODE 보정. 공진 통과 % 라벨에 'rpm ∝ 스로틀 근사'를 적기 | 통합 담당, 사용자 |
| 일부 | S6 | 구조 | 중간 | 밝은 색·차 안 금지 문구는 있으나 노드·클램프 크리프 대책, 어닐링, 더운 날 재점검이 없음 | build_guide.html, modules/assembly.js:267,318 | N6과 함께 | 조립 설명서 담당 |
| 일부 | S7 | 구조 | 중간 | 보스 모디파이어는 있으나 균열·기준선·토크 재점검·UV 대책 없음 | modules/parts.js:436,632, flight.js:719 점검표 | 점검표에 균열·기준선 표시 추가 | 조립 설명서 담당 |
| 일부 | S9 | 구조 | 중간 | 접착 없음 확정, 비틀림 경로 이음에 정렬 핀 없음 | parts_nodes.py:18 혀 M3×8 2개, assembly.js:243 T4 유격 시험만 | 혀 이음에 정렬 핀 또는 형상 키 | 날개 담당, 통합 담당 |
| 일부 | P13 | 출력·체결 | 중간 | 가로 인서트 구멍 지름 분리는 시편만 있고 CAD 미반영 | assembly.js:266. cadlib.py:118-126 insert_hole에 print_axis 없음 | insert_hole(print_axis=)로 방향별 지름 | 통합 담당 |
| 일부 | P15 | 출력·체결 | 중간 | PLA 열·크리프: 밝은 색·열차단판은 반영, 토크 기준·노화 여유 없음 | assembly.js:267,318,444, parts_fus_hatch.py:12 | N5·N6 참조 | 조립 설명서 담당 |
| 일부 | P16 | 출력·체결 | 중간 | 나사 3종 규칙: 길이 기록 없는 나사가 남음 | screw_audit.json(20:38): 위반 6, M3×8 70 / M3×12 8 / M3×20 4 / unknown 6(fus_shell_s3 4, fus_gear_wedge_645 2) **도구 개선:** verify [3]: 길이 unknown·허용 외 길이 FAIL **판정 보정:** 'regressed(27건)'는 지난 스냅숏 값 → partial | screw_len 기록 후 screw_audit 재실행 | 동체 담당, CAD 점검 도구 담당 |
| 일부 | P4 | 출력·체결 | 중간 | 출력 시간은 공식 추정(11/20 g/h)뿐이고 실제 슬라이스가 없음, print_list.html이 낡음 | assembly.js:56 shellGph 11. print_list.html:24 'LW 949 g · PLA 786 g'. Bambu Studio 02.05 CLI가 C:\Program Files\Bambu Studio에 있음(PATH에만 없음) **도구 개선:** verify [3]이 print_list.html을 STALE로 표시 | slice_check.py가 Bambu CLI를 쓰도록 하고 대표 5개 파트를 슬라이스 | 통합 담당, 사용자 |
| 일부 | P5/N2 | 출력·체결 | 중간 | 날개 조각 4개를 베드 위에서 돌려 배치(rz 32.5~40°) — 대각 배치 금지 위반 | manifest wing_OR1/OR3/OL1/OL3. parts_wing.py:494-505 best_rz가 여유 최대 각도를 고름. OR1은 rz=0에서도 234.8 mm로 들어감(바닥 한계 250 − 2×5 = 240) **도구 개선:** verify [3]: rz≠0 WARN, 돌려야만 들어가면 FAIL, 높이 > 238 WARN | best_rz가 rz=0에서 들어가면 0을 쓰게(날개 담당) | 날개 담당 |
| 일부 | P6 | 출력·체결 | 중간 | 일직선 나사 경로가 동체 이음·방화벽에서 막힘 | screw_audit_fus_internal.json: x160 3, x320 3, x479 2, firewall 4 = 12개, 해치 쪽 s3#3/#4 2개를 더하면 14개. 최신 전체 verify: driver_path 94개 중 막힘 21(STALE) **판정 보정:** 막힘 근거 파일과 개수 정정(x716·'17개'는 지금 파일에 없음) | CAD 수정 뒤 전체 나사로 driver_path 재실행 | 동체 담당, CAD 점검 도구 담당 |
| 남음 | cad-2 | CAD 방법 | 중간 | 동체 fus_common.cut이 아직 도구를 하나씩 빼고 매번 volume·is_valid를 검사함 | fus_common.py:51-73 그대로, CR rev3 3번으로 미뤄짐 **판정 보정:** 속도 문제이고 13배는 추정이므로 high → medium | a.cut(*tools) 한 번, 실패할 때만 대체 경로 | 통합 담당 |
| 남음 | cad-3 | CAD 방법 | 중간 | 중간 불리언마다 clean이 돎 | design/cad 전체 SkipClean 0건, fus_common.py:111 | with SkipClean():, 마지막에 clean 한 번 | 통합 담당 |
| 남음 | cad-4 | CAD 방법 | 중간 | OCC 기본 정밀도로 부피를 계산함 | tools/mass_cg.py:137, fus_common.py:62 부피 불일치 경고 | 정밀 버전 또는 메시 부피 | CAD 점검 도구 담당 |
| 남음 | cad-5 | CAD 방법 | 중간 | 캐시에 입력 키가 없어 --reuse-fus를 쓰면 옛 형상이 조용히 들어감, 병렬 실행 없음 | out/cache/fus/*.brep 15:02(LW), fus_common.py:1237 load_cache가 geom·소스를 비교하지 않음 **판정 보정:** 캐시는 --reuse-fus일 때만 쓰므로 'regressed'가 아니라 open | sha256(geom + 소스 + 버전) 키, 모듈 병렬 실행 | 통합 담당 |
| 남음 | cad-9 | CAD 방법 | 중간 | CAD 리브와 슬라이서 채우기를 비교한 시편이 없음 | out/stl에 시편 세트 없음, CR rev3 4번 | 날개 구간 A/B 출력 비교 | 사용자, 통합 담당 |
| 남음 | P12 | 진행 방식 | 중간 | 첫 비행 전 문서 범위가 큼 | 설명서·모듈 워크플로가 계속 진행 중, v1 범위 정의 없음 | T3 호버까지의 v1 범위 정의 | 사용자 |
| 일부 | P7 | 진행 방식 | 중간 | 결정 기록에 상태·대체 관계가 없어 뒤집힌 결정이 섞임 | DECISIONS 16행 '요구사항 고정' 결정. '리프트 추력 = 합계 13 kg'(DECISIONS:17, REQUIREMENTS:17·29)이 MN501-S 결정과 함께 대체 표시 없이 남음. 4.4 kg, 붐 Ø25, 훅 설치 결정 누락 **판정 보정:** process N7을 합침 | ID·상태·대체·영향 열 추가(사용자 확인 후), 누락 결정 기록 | 사용자, 통합 담당 |
| 남음 | P8 | 진행 방식 | 중간 | 인터페이스 파일이 날개 쪽 2개뿐 | iface_wing_fus.py, iface_wing_node.py(지금은 커밋됨) | 모든 결합부에 iface 파일 | 통합 담당 |
| 일부 | A1 | AI 에이전트·하네스 | 중간 | 동시 작성 규칙은 있지만 강제되지 않음 | 스크립트 13개 중 isolation/worktree 0개, AGENT_ROLE 설정 안 됨 **도구 개선:** tools/lock.py, guard 연동(임시 루트에서 시험) | 워크플로가 lock.py로 경로를 잡게, CAD 병렬 작성은 worktree 또는 순서대로 | 통합 담당 |
| 일부 | A2 | AI 에이전트·하네스 | 중간 | 낡은 산출물을 표시만 하고 입력 해시가 없음 | manifest 최상위 키 _about, parts, refs뿐 **도구 개선:** check_stale_text.py, verify 시각 기준 STALE | manifest에 입력 해시(통합 담당, CR rev3 3번) | 통합 담당 |
| 일부 | A5 | AI 에이전트·하네스 | 중간 | 비행 안전 항목의 사람 승인을 기록할 곳이 없음 | OWNERSHIP 사용자 역할에 '비행 안전 항목 승인'만 있음 | acceptance.json에 human_signoff 칸, 사용자만 수정 | 사용자 |
| 일부 | N3 | AI 에이전트·하네스 | 중간 | 하네스가 자기 파일(verify, 훅, CAD 점검 도구)을 보호하지 않음 | guard 시험: tools/verify.py, tools/hooks 편집 모두 exit 0 **도구 개선:** verify [6]이 하네스 파일의 HEAD 대비 변경을 WARN(차단은 안 함) | AGENT_ROLE 방식을 정한 뒤 차단 검토(사용자 승인) | 사용자, 통합 담당 |
| 일부 | N9 | AI 에이전트·하네스 | 중간 | 낡은 PROGRESS.md를 SessionStart 훅이 모든 세션에 넣음 | PROGRESS.md '훅 승인 대기' 문구가 아직 있음 **도구 개선:** verify [6] 신선도 WARN, SessionStart가 미커밋 수·신선도·잠금을 함께 알림 | PROGRESS 갱신(통합 담당) | 통합 담당 |
| 일부 | S1 | 사이징·무게 | 낮음 | 상용기 비율·회귀식에 외삽 경고와 소형기 비교표가 필요함 | 1696행 힌트에는 경고가 들어감. 1677행 'MTOW ≈ 5.0 kg × (b/1800)^2.51'은 경고 없이 표시. 1.5~2.5 m 비교표 없음 | 1677행에 경고, Loong 170·KEVA 7.1·MFE Fighter 비교표 | 통합 담당 |
| 남음 | P7 | 공력·안정성 | 낮음 | 수평꼬리 NACA 0010인데 항력은 0009 극곡선으로 계산함 | geom tail afS 'NACA 0010', tcS 0.1. avl_model.py:66이 cdcl('N0009_160000')을 씀. 0010 극곡선 없음 **판정 보정:** 'regressed' 판정은 기각. 옛 감사 때도 0010이었고, tcS는 airframe_design.html:447 스파 사이징이 자동으로 고른 값. 남은 결함은 0009 CDCL 사용뿐. medium → low | 0010 극곡선(Ncrit 5·7·9, 트립)을 만들어 CDCL 교체 | 공력 해석 담당 |
| 남음 | P8 | 공력·안정성 | 낮음 | SM 17.7~22.6 %. 리프트 모터 위치 조정 여유가 붐에 없음 | results.json AVL NPf 0.528, 손계산 0.477, CG 0.302. design/cad/*.py에 모터 조정 구멍 없음 **판정 보정:** CG는 배터리 베이 cgRange(airframe_design.html:559-560)와 벨크로로 조정 가능하므로 '조정 여유 없음'은 틀림. VTOL·CAD 항목으로 옮김, low | rev3 노드·붐 설계 때 모터 위치 ±15 mm 조정 구멍 검토(호버 추력 중심 문제) | 노드 담당, 통합 담당 |
| 일부 | V1-2 | VTOL·ArduPilot | 낮음 | 15" 리프트 프롭으로 프롭 간격 여유가 줄어듦 | 디스크–동체 45 mm, 뒤 디스크–수직꼬리 29 mm, 좌우 디스크 간격 219 mm(0.57 D) | 첫 호버 FFT에서 꼬리 공진 확인, MN501-S 프롭 크기 확정 때 다시 검토 | 통합 담당, 노드 담당 |
| 일부 | S1 | 구조 | 낮음 | 붐 강도는 충분하지만 롤랩·±45° 층이 부품표에 없음 | b1800 Ø25/23 58 MPa ≤ 150, 기울어짐 0.50°. airframe_design.html:1482·tubeTxt·parts.js에 '롤랩' 없음 **판정 보정:** 'fixed'가 아니라 partial | 부품표에 롤랩 ±45° 층 포함 명시(N8과 같이) | 통합 담당 |
| 일부 | S12 | 구조 | 낮음 | 옛 접착(CA·에폭시) 문구가 airframe_design.html에 남음 | airframe_design.html:1281,1633. build_guide.html은 legacy()가 화면에서 옛 절을 잘라 냄 **도구 개선:** check_stale_text.py가 접착 문구 26곳을 WARN **판정 보정:** 남은 범위는 airframe_design.html뿐. medium → low | 옛 절 삭제(소유자: 통합 담당, 작업 중 워크플로가 끝난 뒤) | 통합 담당 |
| 남음 | P10 | 출력·체결 | 낮음 | 챔퍼 1 mm로 위쪽 약 17 % 덜 물림, 요구값이라 바꿀 경로가 없음 | cadlib.py:40, assembly.js:300. CHANGE_REQUESTS에 항목 없음 | T1에 챔퍼 0.5 변형을 넣고 결과로 CR 기록 | 사용자 |
| 남음 | cad-11 | CAD 방법 | 낮음 | LW-PLA 흔적이 README·manifest·build_all.py에 남음 | design/cad/README.md:8,45, manifest fus_shell_centre material LW(rho 0.6), build_all.py:440/582/618 **도구 개선:** check_stale_text.py가 LW-PLA 19곳 WARN | REV2 기준으로 고치기 | 통합 담당 |
| 남음 | cad-12 | CAD 방법 | 낮음 | 340 MB 조립 STEP을 빌드마다 만들고, 모듈만 돌리면 갱신되지 않음 | build_all.py:846 조건 없이 write_assembly. 조립 STEP(15:45)이 manifest(20:37)보다 오래됨 | --step-assembly 옵션일 때만 생성, 오래되면 STALE 표시 | 통합 담당 |
| 남음 | cad-6 | CAD 방법 | 낮음 | to_manifold가 임시 STL 파일을 거침 | cadlib.py:497-510 | tessellate 배열을 바로 넘기기 | 통합 담당 |
| 일부 | A7 | AI 에이전트·하네스 | 낮음 | 만든 사람 ≠ 판정하는 사람 구조는 자리 잡음. 도구를 제한한 리뷰어 정의는 없음 | CLAUDE.md 4장, method-audit-v2의 Verify 단계. .claude/agents 폴더 없음 **판정 보정:** 'fixed'보다 partial에 가까움 | Edit/Write 없는 리뷰어 서브에이전트 정의(사용자 승인) | 사용자 |
| 일부 | A9 | AI 에이전트·하네스 | 낮음 | 작업 지시에 끝나기 전에 돌릴 검사 명령이 빠진 경우가 많음 | rev3-prep COMMON에 파일 규칙·결과 경로는 있으나 verify 명령·합격 조건은 없음 | 워크플로 공통 머리말에 python tools/verify.py --new-only와 합격 조건 | 통합 담당 |

## 4. 새로 찾은 것 (58건, 심각도 순)

| 상태 | ID | 주제 | 심각도 | 내용 | 근거 | 다음 할 일 | 담당 |
|---|---|---|---|---|---|---|---|
| 새로 | N1 | 사이징·무게 | 높음 | KCAL 1.11이 LW-PLA가 섞인 CAD 출력물 무게(1718 g)에 맞춰져 있어 출력물 무게가 낮게 나옴 | mass_cg.json(STALE): LW 949 + PLA 768.8 g, printed_if_all_PLA 2730 g. 631~633행 주석은 이를 '일반 PLA 기준'이라 적음 **판정 보정:** 2730 g과 이에 따른 6.30 kg·닫힘 8.95 kg은 STALE 옛 CAD(3.3 kg 형상) 기반 시나리오, 추정 | KCAL을 CAD PLA 환산값 또는 슬라이서·시편 값으로 다시 맞추고 기준 날짜 기록 | 통합 담당 |
| 새로 | N2 | 사이징·무게 | 높음 | 지금 요구사항(4.4 kg, 실속 약 10 m/s, 시위 235·날개폭 1.8 m, 출력물 1.4~1.6 kg)을 동시에 만족하는 해가 없음 | 모델 CLmax 1.25 기준 실속 10 m/s를 지키는 최대 무게 약 3.3 kg. 4.4 kg이면 Vs 11.54. 핵심 근거는 무게 닫힘: KCAL 0.973에서도 여유 0 %로 5.2 kg, 10 %로 6.3 kg **판정 보정:** 감사의 '3.1~3.2 kg'은 낮은 CLmax를 넣은 값. Loong 170도 실속 14 m/s라 실속 충돌은 약한 근거 | 선택지 A~D(무게 현실화, 임무 축소, 날개폭, 모터)를 다음 리비전 변경 요청으로 | 사용자 |
| 새로 | N1 | 공력·안정성 | 높음 | AVL은 4.4 kg으로 돌았지만 무게 모델은 그보다 무겁고, 4.4 kg에서도 실속이 이미 10 m/s를 넘음 | 4.4 kg: 손계산 11.54, AVL real 11.89, XFOIL 11.09 m/s. 20:38 b1800_m5.15 실행: Vs real 12.82 m/s(그 실행의 m_budget 5.421). computeDesign은 '≤ 12 m/s'로 완화해 표시(835행), 이 완화는 DECISIONS에 없음. Q_ASSIST_SPEED 1.1·Vs = 12.7 m/s | 실속 요구를 CR로 올려 사용자가 결정. ArduPilot 속도는 AVL Vs × 실제 무게로 다시 계산 | 사용자, 공력 해석 담당 |
| 새로 | N-1 | VTOL·ArduPilot | 높음 | 코드 기본값은 아직 M5015·12S. 360KV 모터를 12S로 돌리면 프롭 한계를 크게 넘음 | 360KV × 12S 무부하 약 13,600 rpm(추정). APC MR 15" 한계 약 7,000 rpm **판정 보정:** 판정 담당이 새로 찾은 항목 | MN501-S 반영 전에는 설명서·파라미터에 '시험 금지' 경고. 반영 워크플로(진행 중)가 끝나면 확인 | 통합 담당 |
| 새로 | V-1 | VTOL·ArduPilot | 높음 | 리프트 모터 상수가 파일마다 다르고 확인 표시가 없음 | airframe_design.html:225·flight.js:25 KV220, wiring.js:28 KV160. 실행 때는 wiring.js:82가 220으로 덮어씀. 지금은 모델 자체가 MN501-S로 바뀌어 셋 다 무효 **도구 개선:** check_consistency.py가 KV 불일치를 WARN으로 표시 **판정 보정:** KV220은 '미확정'이 아니라 당시 사용자 확인값(160)과 다른 값이었음 | 모터 상수를 computeDesign 하나로 모으고 confirmed 플래그, 확정 전에는 관련 CAD 보류 | 통합 담당 |
| 새로 | V-4 | VTOL·ArduPilot | 높음 | 푸셔 프롭이 8" 안팎으로 막혀 회전수 한계 근처에서 돌아야 함 | 감사 시점 4.4 kg에서 17,600 rpm, 808 W, 팁 마하 0.55(추정). APC E 8" 한계 18,750 rpm. 이제 푸셔는 MFE M5020 KV200(12S급) | 푸셔 위치를 옮겨 10~12" 확보할지, 추력 요구를 다시 정할지 결정. rev3_prep/pusher_layout.md 작업과 겹치지 않게 맞춤 | 사용자 |
| 새로 | V-6 | VTOL·ArduPilot | 높음 | 튜닝 순서에 QUICKTUNE이 없고 QAUTOTUNE만 씀 | flight.js:740 T3는 QAUTOTUNE만. 공식 QuickTune 문서: 'QAUTOTUNE is not longer recommended for use, except by experts' **판정 보정:** medium → high. '4.6부터 내장'이라는 버전 근거는 문서에서 확인 못 함 | T3를 QUICKTUNE 먼저로 바꾸기 | 조립 설명서 담당 |
| 새로 | N1 | 구조 | 높음 | 구조 치수의 무게 기준이 3.3(CAD)/4.4(계산기)/5.15(추정)로 갈라져 CAD 중앙 스파가 허용 초과 | geom.py:31·geom_1800.json mVtol 3.3. CAD 중앙 16/14: 4.4 kg 350 MPa, 5.15 kg 410 MPa, 수렴 무게 약 441 MPa **도구 개선:** verify [3]이 geom 입력 무게 불일치를 FAIL로 표시 **판정 보정:** geom.py·build_all.py는 공용 파일이라 safe_tool_fix 아님 | 닫힘 무게를 정한 뒤 geom DEFAULT_INPUTS 갱신(통합 담당) | 사용자, 통합 담당 |
| 새로 | N2 | 구조 | 높음 | 노드 비틀림 하중 식 두 개가 3.1배 차이. 큰 쪽이면 θ 1.03° | airframe_design.html:577 MtWing 23.1 N·m(극한) 대 :597 MtN 4.96 N·m(제한, 0.5 가정). 외피 몫 44 %. MtN은 무게가 늘면 오히려 줄어듦(5.15 kg 4.52 N·m) | 자유물체도로 하중 경우 확정, 외피 0 % 보수 경우, G1 비틀림 시험 | 통합 담당 |
| 새로 | N1 | 출력·체결 | 높음 | 같은 부품의 슬라이서 설정이 5곳 이상에서 서로 다름 | assembly.js:258 벽1/0 %/230 °C, :259 215~220 °C, airframe_design.html:207 210 °C, :1618 0.1 mm 슬롯, parts_wing.py:528-531 벽4 + 25 %, parts_nodes.py:123 벽5 + 45 % 대 설명서 3~4/25~40 % | 프로파일 원본 하나(예: design/print/profiles + 부품→프로파일 JSON)로 통일, 옛 표 삭제 | 통합 담당, 조립 설명서 담당 |
| 새로 | N9 | 출력·체결 | 높음 | 셸 프로파일 A(벽 1, 채움 0)로는 날개 혀·패드·홈 벽 등 꽉 찬 영역이 속 빈 채 나옴 | parts_wing.py:528-531 '혀·패드 꽉 참' 모델링, manifest wing_* fill 1.0, assembly.js:258,260 | 꽉 찬 영역 전체를 modifier 볼륨으로 내보내거나 셸도 벽4 + 25 %로 통일하고 무게 계수 수정. T2에 혀 단면 추가 | 통합 담당, 날개 담당 |
| 새로 | N1 | CAD 방법 | 높음 | manifest에 서로 다른 설계값 시점의 파트가 섞임 | 감사 때 55개 중 43개가 geom보다 오래됨. node_block_R(20:30) y 234.5~365.5 대 wing_OR1(18:38) 뿌리 y 342.5 **도구 개선:** verify [3]이 시각 기준으로 STALE 판정(최신: 20/51개 + 모듈 소스가 더 새로운 파트 17개), rev_freeze.py | export_part에 geom_sha·src_sha 기록(통합 담당) | 통합 담당 |
| 새로 | N2 | CAD 방법 | 높음 | 중앙 동체 셸 fus_shell_centre가 12×12×5.4 mm 조각으로 나왔는데 어떤 점검도 못 잡았음 | manifest volume 417.9 mm³, 0.3 g, material LW **도구 개선:** verify [3] 조각 의심 FAIL(부피·최대 치수·x_range), snapshot_golden.py 틀 | 동체 셸 빌드를 고쳐 다시 내보내기, 리비전 끝에 골든 스냅숏 저장 | 동체 담당, 통합 담당 |
| 새로 | N3 | CAD 방법 | 높음 | iface 위치 상수가 geom 값을 복사해 두어 이미 10 mm 어긋남 | iface_wing_node.py:45 NODE_FACE_Y 342, :49 NODE_IN_Y 258 대 geom K.node yOut 352, yIn 248. parts_wing.py:40 Y_ROOT 342.5 | geom 함수로 바꾸고 assert(통합 담당), verify에 iface 대 geom 비교 | 통합 담당 |
| 새로 | N3 | 진행 방식 | 높음 | 무게 기준이 여러 개이고 셀 수가 정해지지 않았는데 [확인 필요] 표시가 없음 | geom 3.3, REQUIREMENTS 4.4, 추정 4.95~5.15, 닫힘 6.3~6.7 kg. 셀 수: 리프트 MN501-S 6S급 대 푸셔 M5020 12S급. REQUIREMENTS [확인 필요] 0개 **도구 개선:** check_consistency.py가 무게 기준 5곳을 대조(WARN) | CR(무게)·CR(전압) 등록 → 사용자 결정 | 사용자 |
| 새로 | N4 | 진행 방식 | 높음 | 워크플로가 중단된 뒤 되살릴 git 체크포인트가 없음 | 미커밋 743개. Claude Code 문서: Bash 편집 등은 rewind로 복원 안 됨 **도구 개선:** tools/checkpoint.py status/save(경로 지정, -A 거부), SessionStart가 안내 **판정 보정:** '사용 한도로 2개 중단'은 파일로 확인할 수 없는 작업 맥락 | 워크플로 단계마다 소유 경로만 WIP 커밋 | 통합 담당 |
| 새로 | N5 | AI 에이전트·하네스 | 높음 | 워크플로가 한 덩어리이고 커밋이 마지막에만 있어, 중단되면 체크포인트가 남지 않음 | 실행 기록 28개 중 15개 'Workflow aborted', 중단된 실행 시간 합 약 505분. 0.1~2분짜리 9건은 다시 띄운 것. 세션 한도로 볼 수 있는 것은 11:42:23에 함께 끝난 3건뿐 **도구 개선:** tools/checkpoint.py status/save **판정 보정:** 중단 사유는 기록에 없음. v2.1.234(세션 자동 계속)와 v2.1.271(워크플로 사용량 한도 대기)은 다른 기능 | 단계별 워크플로로 나누고 단계마다 소유 경로만 커밋, 에이전트마다 결과 파일과 .done.json. Claude Code 버전과 autoContinue 설정 확인 | 통합 담당, 사용자 |
| 새로 | N3 | 사이징·무게 | 중간 | 배터리 크기를 정하는 임무 값이 요구사항이 아니라 코드 기본값에 있음 | computeParts 737행: hoverS 120, cruiseMin 20, LD 8, packWhkg 150 → 배터리 755 g, 115 Wh, 호버만 10.7분. 비교: Loong 170은 365 Wh, 100분 **판정 보정:** 심각도 high → medium(배터리 0 g이어도 4.39 kg이라 무게 문제의 주원인은 아님). 순항 20분은 DECISIONS 2026-10-04에 있음 | 호버 시간·예비 여유를 사용자 확인 후 REQUIREMENTS에, 그 전에는 [확인 필요] | 사용자 |
| 새로 | N4 | 사이징·무게 | 중간 | 여유가 여러 겹(KCAL, 6 %, 4 %, 20 %, 10 %) 쌓이고 전체에 곱해져 눈덩이처럼 커짐 | 성장 계수 dEst/dIn 0.378 → 눈덩이 계수 약 1.6, 여유 1.10을 곱하면 약 1.7. AIAA S-120A는 항목별 성숙도 여유를 씀 | 무게 예산 항목마다 상태(실측/판매처/계산/추정)와 항목별 여유를 두고 전체 10 %를 대체 | 통합 담당 |
| 새로 | N5 | 사이징·무게 | 중간 | 무게가 범위 없이 숫자 하나로 나와 T/W ≥ 2.0 판정이 쉽게 뒤집힘 | 628행 '±20 %'는 주석에만 있음. 닫힘 무게 기준 T/W: KCAL 0.973 → 2.06, 1.11 → 1.94, 1.77 → 1.45 (M5015 가정) **판정 보정:** 감사의 2.95와 1.45는 입력 무게가 달라 같은 조건 비교가 아님. 닫힘 무게 기준으로 고쳐 적음 | 항목별 ±%로 최소·최대 경우 또는 몬테카를로 범위 표시. 모터가 MN501-S로 바뀌었으니 다시 계산 | 통합 담당 |
| 새로 | N2 | 공력·안정성 | 중간 | 손계산 다운워시(Glauert 0.372)에 꼬리 높이 보정이 없음 | airframe_design.html:478, etaT 0.9. DATCOM 0.277(K_A 0.100, K_H 0.969), AVL 약 0.30. AVL은 평평한 후류·프롭 후류 없음 | 손계산은 보수적 하한으로 두고 DATCOM 값을 참고 열로. 천이 구간 피치는 비행 로그로 확인 | 공력 해석 담당, 통합 담당 |
| 새로 | N-2 | VTOL·ArduPilot | 중간 | 리프트 모터 요구가 같은 날 두 번 바뀜 | CHANGE_REQUESTS: 13 kg 합계 → M5015 KV160 → MN501-S 360KV **판정 보정:** 판정 담당이 새로 찾은 항목 | MN501-S 사양(추력표·볼트 패턴)을 확정하기 전에는 리프트 추력에 기대는 CAD(마운트·프롭 간격) 보류 | 사용자, 통합 담당 |
| 새로 | V-3 | VTOL·ArduPilot | 중간 | T0 추력대 시험에서 100 % 단계가 전류 상한 확인보다 먼저 옴 | flight.js:728 20~100 % 각 3 s **판정 보정:** V-2(46 A·8,300 rpm)는 KV220×12S 가정이라 기각, '설계 추력과 실제 100 % 추력을 나눈다'는 원칙만 여기에 합침 | 10 % 단위로 올리다가 ESC 정격 70 %에서 멈추는 램프로. 설계 추력과 실제 100 % 추력을 나눠 적기 | 조립 설명서 담당 |
| 새로 | V-9 | VTOL·ArduPilot | 중간 | CAD geom 캐시가 3.3 kg 기준이고, 4.4 kg에서 배터리 CG 여유가 거의 0 | geom_1800.json inputs.mVtol 3.3. 4.4 kg에서 xBat 140.97 < xBatMin 141.07 **도구 개선:** verify [3]가 geom 입력 무게 3.3 kg을 FAIL로 표시 **판정 보정:** 점검 기준이 xBatMin − 3이라 초록으로 통과. '여유 0'은 맞지만 위반은 아님 | geom을 다시 만들 때 함께 확인 | 통합 담당 |
| 새로 | N3 | 구조 | 중간 | 붐–날개 피치 비틀림 모드 약 10 Hz(핀 없으면 7.4 Hz)를 점검하지 않음(추정) | kθ 857 N·m/rad, I 약 0.20 kg·m² 손계산 | 계산기에 모드 점검, 피치 방향 두드림 시험 | 통합 담당 |
| 새로 | N4 | 구조 | 중간 | 관통 볼트는 M3×8/12/20 + 막힌 인서트 규칙으로 만들 수 없음(약 32 mm 필요) | 붐 Ø25 + 벽 2×4 + 물림 6. K.node.zBot 62.1, 스파 z 78.5 **판정 보정:** 불가능한 것은 관통 볼트뿐. 반경 핀은 규칙 안에서 가능(추정). high → medium | 한쪽 벽 반경 핀(노드 아랫면 PLA 7.4 mm + 인서트 + M3×12, 추정) / 긴 나사 허용 CR / D컷 중 결정 | 사용자 |
| 새로 | N5 | 구조 | 중간 | 굽힘이 가장 큰 노드 붐 윗면에 Ø8 배선 구멍 | parts_nodes.py:347 boom_drill Ø8 윗면 | 중립축(옆면)·저모멘트 위치로, 단면 감소계수 0.5(추정) | 노드 담당 |
| 새로 | N6 | 구조 | 중간 | PLA 지압 허용에 온도 계수가 없고 어닐링 검토가 없음 | CF.pPrint 15 MPa 고정, 클램프 11.8 MPa(79 %). 주차 차량 실내 70 °C(RACV) | 온도 계수, T5 열 크리프 시편, 노드·캡 어닐링 시편 | 통합 담당, 사용자 |
| 새로 | N7 | 구조 | 중간 | 구멍 주위 PLA 피로를 반영하지 않음 | PMC 2025: 가운데 구멍 시편 피로 수명 약 51 % 감소, 시험 응력 진폭 10~14 MPa(최대응력 22~30 MPa와 구분) | 반복 진폭 점검(한계 ≤ 5 MPa는 출처 없는 추정), 균열 점검 주기 | 통합 담당 |
| 새로 | N4 | 출력·체결 | 중간 | 슬라이서 버전이 고정되어 있지 않음 | PrusaSlicer 이슈 15694: 3.0 알파가 외부 3MF의 negative volume을 무시(2.9.6은 정상) **판정 보정:** 이슈에서 실제로 보인 것은 negative volume. modifier도 무시된다는 것은 추론 | 쓸 슬라이서와 버전을 정해 toolchain.json에 고정, 모디파이어 유무 무게 비교 점검 | 통합 담당, 사용자 |
| 새로 | N5 | 출력·체결 | 중간 | PLA 인서트는 노화 뒤 당김 강도가 크게 떨어지는데 T5 기준에 노화 여유가 없음 | PMC12156079(2025): 1년 자연노화 감소율 45~74 %(433 → 113 N = 74 %). assembly.js:238,244 극한 × 1.5 **판정 보정:** '57~87 %'는 틀림 | 안전 인서트 기준 ÷ 노화계수(예 0.4, 추정) 또는 인서트 수 증가, 열사이클 후 재시험 | 조립 설명서 담당 |
| 새로 | N6 | 출력·체결 | 중간 | 조임 토크 기준이 없음 | assembly.js에 N·m 값 없음(서보 토크만) | T1/T4에서 헛돎 토크를 재고 사용 토크 = 30~40 %(추정) | 조립 설명서 담당 |
| 새로 | N7 | 출력·체결 | 중간 | manifest에 비PLA 재료가 남음 | fus_shell 6개 LW, _selftest_block PETG 1 **도구 개선:** verify [3] manifest material ≠ PLA FAIL('_' 접두 제외) → 지금 FAIL **판정 보정:** 'LW 8'은 틀림, LW 6 | 동체 셸을 PLA로 다시 빌드(rev3) | 통합 담당 |
| 새로 | N-bed | CAD 방법 | 중간 | geom inputs에 printer x1c, bed 256이 있어 REQUIREMENTS의 240과 다름 | geom inputs(판정 담당 확인) **판정 보정:** 판정 담당이 새로 찾은 항목 | 단일 원천 위반인지 통합 담당이 확인, 한계값은 tools/limits.json 240과 맞추기 | 통합 담당 |
| 새로 | N5 | CAD 방법 | 중간 | geom 갱신·캐시가 mtime 기준이고, node 실행이 실패하면 조용히 옛 JSON을 씀 | geom.py:68-79, geom.py:97-101 RuntimeError를 삼킴, mass_cg.py:120-126 | 내용 해시 키, 실패 시 경고 기록 | 통합 담당 |
| 새로 | N6 | CAD 방법 | 중간 | 모듈이 실패해도 빌드가 계속되어 옛 파트가 남음 | build_all.py:84-91 returncode를 출력만 함. build_all.py:73/86이 out/logs에 로그를 쓰지만 전체 실행이 없어 폴더 없음 | 실패 모듈 항목을 stale로 표시하고 RESULT FAIL | 통합 담당 |
| 새로 | N7 | CAD 방법 | 중간 | CAD 입력과 mass_cg 목표가 3.3 kg 기준 | geom.py:33 mVtol 3.3, mass_cg.json design_mVtol_g 3300 **도구 개선:** verify [3] geom 입력 무게 FAIL, mass_cg 기준 STALE **판정 보정:** mass_cg는 이미 geom inputs를 읽으므로 고칠 곳은 geom.py | geom.py DEFAULT_INPUTS를 닫힘 무게로(무게 결정 뒤) | 통합 담당 |
| 새로 | N8 | CAD 방법 | 중간 | 조립 문구가 하드코딩되어 허용되지 않은 나사 길이를 적음 | build_all.py ASSEMBLY_ORDER에 M3×10/25/35/16과 LW-PLA, print_list.html 3곳 **도구 개선:** check_stale_text.py가 허용 외 나사 14곳 WARN | HwLog에서 문구 생성 | 통합 담당 |
| 새로 | N10 | 진행 방식 | 중간 | 리비전 시작·종료 기록(태그, 입력 해시, 반영 CR)이 없음 | git tag 0개 | PROGRESS에 리비전 표, 종료 때 태그와 verify 결과 저장 | 통합 담당 |
| 새로 | N5 | 진행 방식 | 중간 | PROGRESS.md가 실제 상태와 다름 | '훅 승인 대기' 문구(이미 설치), 4번 '시위 245 기준'(이미 재실행), 지표 표 rev2 한 줄 **도구 개선:** verify [6] PROGRESS 신선도 WARN **판정 보정:** 지금 screw 위반은 27이 아니라 6, driver_path 막힘 집계도 바뀜 | PROGRESS 갱신(통합 담당, 이번 작업 범위 밖) | 통합 담당 |
| 새로 | N6 | 진행 방식 | 중간 | CHANGE_REQUESTS에 ID·상태·영향·재작업 추정이 없고 깨진 참조가 있음 | 정정 1이 가리키는 rev3_prep/m5015_max_weight.md 없음. 정정 1~3이 서로 덮어씀 **도구 개선:** verify [6] CR 형식 WARN | 표 형식(ID\|날짜\|요청자\|내용\|영향\|추정\|상태\|반영 리비전) | 통합 담당 |
| 새로 | N9 | 진행 방식 | 중간 | 편집 차단 훅이 Bash·PowerShell 쓰기를 막지 못하고 잠금 폴더가 없음 | settings.json matcher가 Edit\|Write\|MultiEdit\|NotebookEdit뿐. 이 환경에는 PowerShell 도구도 있음 | permissions.deny 추가(사용자 승인), hooks의 if 필드 검토 | 사용자 |
| 새로 | N10 | AI 에이전트·하네스 | 중간 | 모델 지정·크기 지침이 없고 중단된 실행에도 토큰이 듦 | 스크립트 13개 중 model 지정 2개. 서브에이전트 토큰 합계 약 8.3억(메시지 id 중복 제거, 대부분 캐시 읽기), deep-dive 한 번 약 3.2억 **판정 보정:** 원래 15.6억·6.4억은 같은 메시지를 두 번 센 값. '중단 실행 35 %'는 근거 없어 뺌 | 조사·형식 확인 단계는 sonnet/haiku 지정, 작은 범위로 먼저 시험 실행 | 사용자, 통합 담당 |
| 새로 | N11 | AI 에이전트·하네스 | 중간 | 옛 워크플로 지시가 넓은 git add와 git push를 시킴 | codecad-revision-2-max…js:78 'git add design/cad … git push' **판정 보정:** push 지시 스크립트는 모두 CLAUDE.md 커밋 이전에 만든 것. 옛 스크립트를 다시 돌릴 때 문제 | permissions.ask에 Bash(git push *)(사용자 승인), 공통 머리말에 push 금지 | 사용자 |
| 새로 | N2 | AI 에이전트·하네스 | 중간 | 편집 차단 훅이 파일 도구에만 걸려 Bash·PowerShell 쓰기는 통과 | matcher Edit\|Write\|MultiEdit\|NotebookEdit뿐. 권한 문서: Edit deny는 sed·리디렉션 대상에도 적용 | permissions.deny에 REQUIREMENTS, vtol_docs, mugin_docs, dummy, .claude/settings* 추가(사용자 승인) | 사용자 |
| 새로 | N6 | AI 에이전트·하네스 | 중간 | 종료 점검이 메인 세션에만 있고 서브에이전트에는 없음 | settings.json에 Stop 훅만, SubagentStop 없음 | SubagentStop에 0.5초 이내 가벼운 점검(사용자 승인) | 사용자 |
| 새로 | N7 | 사이징·무게 | 낮음 | 낡은 문구와 사본이 남아 있음 | 1677행 회귀식, design/analysis/design_core.js(10-03 사본, 'LW' 10곳), PROGRESS.md 1번 'LW→PLA 남은 일'(이미 끝남) **도구 개선:** check_stale_text.py가 낡은 문구 82곳을 WARN으로 표시(고치는 일은 소유자) | 문구 정리, 사본 재생성 확인, PROGRESS 갱신 | 통합 담당, 공력 해석 담당 |
| 새로 | N3 | 공력·안정성 | 낮음 | AVL에 붐·리프트 모터 포드·멈춘 프롭이 없고, ∩ 꼬리 COMPONENT 처리도 export와 다름 | avl_model.py:86-88 BODY는 동체 하나. exporters.js:141-177은 COMPONENT 사용 **판정 보정:** 멈춘 프롭 항력 '+30 %' 출처(ScienceDirect S1270963823004492)는 403으로 확인 못 함. medium → low | 붐 BODY를 넣은 변형 실행, VSPAERO로 프롭 방향별 항력 | 공력 해석 담당 |
| 새로 | N4 | 공력·안정성 | 낮음 | AVL 실속의 'real' CLmax 표가 설계 표를 0.9로 나눈 값이라 독립 검증이 아님 | run_avl.py clmax_real = CLmax3D(Re)/0.9. 다만 run_avl.py:185의 XFOIL 기반 실속(Vs 11.09, CLmax 1.354)이 함께 보고됨 **판정 보정:** 진짜 빈틈은 UIUC 판독값의 출처 기록이 없다는 점. medium → low | UIUC 풍동 SD7062 데이터를 출처와 함께 표로 넣기 | 공력 해석 담당, 조사 담당 |
| 새로 | N7 | 공력·안정성 | 낮음 | 비행 로그로 공력 모델을 보정하는 계획이 없음 | ArduPilot Plane에 SYSID 모드(chirp 주입)가 있음 | 시험 계획에 CD0, NP, 나선 2배 시간을 로그에서 역산하는 단계 추가 | 조립 설명서 담당, 공력 해석 담당 |
| 새로 | V-7 | VTOL·ArduPilot | 낮음 | 4.7 릴리스 변경 사항(QLOITER 협조 선회, 추력 손실 감지, Q_A_INPUT_TC 스케일)을 시험표에 적지 않음 | 4.7.0 릴리스 글 **판정 보정:** 판정 담당이 릴리스 노트 세부를 다시 확인하지 못해 보류 | T3·T7에 안내 문구 | 조립 설명서 담당 |
| 새로 | V-8 | VTOL·ArduPilot | 낮음 | TECS_LAND_ARSPD가 없고 Q_ASSIST_SPEED −1의 영향 범위를 적지 않음 | 파라미터 표에 없음 **판정 보정:** 문서상 −1이어도 천이 중 도움은 남음. '모든 도움을 끔'은 과장 | 파라미터 추가, T6 문구 보강 | 조립 설명서 담당 |
| 새로 | N8 | 구조 | 낮음 | 롤랩 튜브 비틀림 허용 τ ≤ 100 MPa는 범위 안. 구매 튜브 ±45° 층 확인 필요 | 확인되는 것은 면내 전단 80~150 MPa(업체 자료) **판정 보정:** structure.md 187줄 '비틀림 전단강도 150~300 MPa'는 인용 페이지에 없음 | 부품표에 ±45° 층 명시 | 통합 담당 |
| 새로 | N9 | 구조 | 낮음 | 낡은 표기(M4 나일론 날개 볼트, 뒤 스파 표기 3가지) | airframe_design.html:895,1180,1282,1491. build_guide.html에도 'M4 나일론' 4곳(화면에 보임). 뒤 스파: 계산기 튜브, CAD 솔리드, 문서 '카본봉' **도구 개선:** check_stale_text.py가 M4 나일론 8곳을 WARN | 소유자가 수정 | 통합 담당, 조립 설명서 담당 |
| 새로 | N8 | 출력·체결 | 낮음 | print_list.html과 construction_note 문구가 낡음 | print_list.html 15:54 LW/vase, cadlib.py:65 '외피(0.8–1.2)' 대 T_SKIN 0.44 **도구 개선:** verify [3] print_list STALE, check_stale_text.py가 '외피(0.8–1.2)' 검출 | 다음 빌드에서 재생성, 문구는 통합 담당 | 통합 담당 |
| 새로 | N10 | CAD 방법 | 낮음 | 산출물 폴더에 시험 항목이 남음 | _selftest_block, out/step/ref **도구 개선:** verify [3] WARN | rev2 종료 때 정리 | 통합 담당 |
| 새로 | N11 | CAD 방법 | 낮음 | OCCT 8 / build123d 0.13 업그레이드 이득을 아직 측정하지 않음(추정) | OCCT V8_0_0 릴리스: fuse 수정, PaveFiller 메모리 감소 | 리비전 경계에서 벤치마크로 전후 비교 | 통합 담당 |
| 새로 | N12 | AI 에이전트·하네스 | 낮음 | 서브에이전트 보고 형식이 스크립트마다 달라 자유 글 요약의 오류가 다음 단계로 넘어감 | method-audit-v2는 schema, rev3-prep은 '경로 + 5줄 요약' 자유 글 | 공통 결과 스키마 {file, status, verify_result, open_issues[]} | 통합 담당 |

## 5. 시스템 개선 내역

자세한 기록: `v2/improvements.md`. 전: `verify.py --no-cad` RESULT: PASS. 후: 전체 verify PASS 19 / FAIL 10 / WARN 19 / STALE 9 (3.4 s), 새 FAIL 0(모두 기준선).

| 개선 | 파일 | 무엇을 보나 | 지금 결과 | 감사 항목 |
|---|---|---|---|---|
| 무게 닫힘 게이트 | `verify [2]` | 입력 mVtol < 1.10 × 추정이면 FAIL. 스모크 출력에 T/W·호버 스로틀·닫힘 무게 추가 | b=1800 FAIL(기준선): 입력 4.4 < 5.45 kg, 닫힘 6.3 kg에서 T/W 1.87 | 사이징 N6, 진행 P10·P11·N3 |
| CAD 대 계산기 출력물 | `verify [3]` | printed_if_all_PLA 대 computeDesign mPrinted ±15 %, design_mVtol_g ≠ 4400이면 STALE, geom inputs.mVtol 불일치 FAIL | +36 % FAIL, geom_1800·2000 FAIL | 사이징 N6, 구조 N1, CAD N7 |
| STALE 상태 | `verify 전체` | 입력보다 오래된 결과는 PASS로 세지 않음(--strict면 FAIL). argv 없으면 '부분 실행 여부 모름', 도구 간 나사 수 차이 WARN, unknown 길이 FAIL | STALE 9개, unknown 6 FAIL | CAD N4, 에이전트 N7 |
| manifest 점검 | `verify [3]` | 재료 ≠ PLA FAIL, 조각 의심 FAIL, rz≠0 WARN·회전해야만 들어가면 FAIL, 높이 > 238 WARN, 설계값 시점 섞임 STALE, 고아·시험 파일 WARN, 오버행 INFO | LW 6개 FAIL, fus_shell_centre FAIL, 날개 4개 WARN | 출력 P5·N7·P14, CAD N1·N2·N10 |
| 공력 점검 | `verify [4]` | 형상 해시를 geom과 지금 computeDesign 양쪽과 비교, 해석 무게 대 예산, 나선 ≥ 4 s, 실속 ≤ 11 m/s, 문서·export 시각 | 21:03 계산기 변경 직후 3개 날개폭 모두 STALE로 잡음 | 공력 P5·N6 |
| 일치·낡은 문구·파라미터 | `check_consistency.py, check_stale_text.py, check_params.py` | 모터 KV·셀·추력과 무게 기준 5곳 대조, 낡은 문구 검출(부정 문맥 제외), ArduPlane 4.7.1 이름 5722개 대조 | KV 220/160 WARN, 낡은 문구 82곳, 모르는 파라미터 0개 | VTOL V-10·V-1, 구조 S12·N9, CAD N8 |
| 진행·하네스 점검 | `verify [6]` | 기준 문서 git 추적, 영역별 미커밋, PROGRESS 신선도, CR 형식, 하네스 파일 HEAD 대비 변경, 도구 버전 고정, 훅 자체 시험 | 기준 문서 PASS, 미커밋 743 WARN, PROGRESS WARN | 진행 N1·N5·N6, 에이전트 N3·N9, CAD cad-1 |
| guard 훅 재작성 | `tools/hooks/guard_edit.py` | stdin을 바이트로 읽어 UTF-8 해석, 실패하면 막음(fail-closed), 경로 정규화, 잠금 연동 | 옛 guard: cp949에서 REQUIREMENTS 편집 exit 0 → 새 guard exit 2. test_hooks 24건 PASS | 에이전트 N1 |
| Stop 훅 | `tools/hooks/stop_check.py` | verify --new-only 전체 실행, 기준선에 없거나 수치가 나빠진 FAIL만 막음, 100 s 넘으면 막지 않음 | 기준선과 같으면 exit 0, 출력물 비율 35 → 38 %에서 exit 2 확인 | CAD N9, 진행 N8 |
| 변형 시험 | `tools/test_verify.py, tools/hooks/test_hooks.py` | 241 mm·LW·조각·회전·M3×10·나사 수 불일치를 넣어 FAIL/WARN이 나는지 확인 | 둘 다 PASS | 에이전트 A6·N1 |
| 한 곳의 한계값 | `tools/limits.json` | 240·238 mm, 나사 8/12/20, 1400~1600 g, 1.10, ±15 %, 공력 기준을 출처와 함께 | verify가 이 파일을 읽음 | 에이전트 A6 |
| 잠금·체크포인트 | `tools/lock.py, tools/checkpoint.py` | 경로 잠금 claim/release/list, 영역별 미커밋·재개 요령, 경로 지정 WIP 커밋(-A 거부) | 잠금 0개(INFO), save는 실행 안 함 | 진행 P9·N4, 에이전트 A1·N5 |
| 리비전 고정·골든 | `tools/rev_freeze.py, tools/snapshot_golden.py, tools/verify_baseline.py` | 리비전 입력 해시 고정, 부피·크기 골든 스냅숏, 알려진 FAIL 기준선 | 도구만 만듦 — 리비전 경계에서 저장 | 진행 P2·N10, CAD N2 |
| 도구 버전 고정 | `tools/toolchain.json, tools/requirements-cad.txt` | build123d 0.11.1, OCP 7.9.3.1.1, node 24 | PASS | CAD cad-1·N11 |
| 슬라이서 점검 틀 | `tools/slice_check.py` | 슬라이서 찾기, 버전 확인, CLI 슬라이스, manifest와 비교 | Prusa/Orca만 찾아 SKIP — Bambu Studio CLI 경로를 추가해야 함 | CAD cad-10, 출력 P4 |

### 하지 않은 것과 이유

| 항목 | 이유 |
|---|---|
| 낡은 문구 수정(airframe_design.html, build_guide.html, build_all.py, print_list.html, cadlib.py) | 다른 워크플로가 작업 중이고 소유자가 다름 — 검출만 넣음 |
| AVL 문서·export 재생성 | 공력 담당 산출물 — STALE 검출만 |
| export_part에 geom_sha·src_sha, HwLog로 조립 문구 생성 | cadlib·build_all은 통합 담당 공용 파일 — 해시 전까지 시각 비교 |
| geom DEFAULT_INPUTS를 닫힘 무게로 | 무게 목표와 전압은 사용자 결정 |
| guard로 하네스 자기 보호 차단 | AGENT_ROLE 설정 방식이 없어, 막으면 사용자 메인 세션도 못 고침 — WARN만 |
| PROGRESS 갱신, CR 표 형식, 무게·전압 CR 등록 | 이 작업의 쓰기 범위 밖 — verify [6]이 계속 알림 |
| rev_freeze·snapshot_golden·verify_baseline 저장 | 리비전 경계에서만. 지금 manifest에는 조각 난 셸이 있어 골든으로 못 씀 |
| 워크플로별 브랜치·worktree, 워크플로 토큰 통계 | git 운영 변경은 사용자 승인 필요, 실행 기록 형식이 문서화되어 있지 않음 |
| 하네스 변경 커밋 | 커밋 금지 범위 — tools/ 변경 21개가 미커밋(WARN) |

### 주의할 점

- 하네스 변경은 아직 미커밋(verify [6]이 WARN으로 표시).
- 기준선은 워크플로 3개가 끝난 뒤 `python tools/verify_baseline.py save`로 다시 저장(통합 담당).
- `--no-cad`가 PASS → FAIL로 바뀐 것은 의도한 결과(무게 미닫힘 = 요구사항 위반).
- 슬라이서: Bambu Studio CLI(`C:\Program Files\Bambu Studio\bambu-studio.exe`)가 이미 있음. `slice_check.py`에 경로 추가가 다음 일.
- 측정하지 않은 이득(OCCT 8 속도, 동체 컷 묶기 13배 등)은 모두 추정.

## 6. 사용자가 결정할 것

1. **무게 목표와 닫힘 방법** — 4.4 kg은 지금 모델로 닫히지 않음(최신 추정 4.95 kg, 여유 10 % 닫힘 6.3 kg, T/W 1.87). (관련: 사이징 S4b·N2·N3, 공력 N1, 구조 N1·S5)
   - A. 무게 현실화: 설계 무게를 닫힘 값(약 6.3 kg, 추정)으로 올리고 실속·스파·배터리 재계산
   - B. 임무 축소: 호버 시간·예비 여유를 줄여 배터리 감량
   - C. 날개폭 변경: 1.5 m는 T/W 1.30으로 부족, 2.2 m는 출력물 2.3 kg
   - D. 리프트 추력 상향(모터·프롭)
2. **배터리 전압** — 리프트 MN501-S 360KV는 6S급, 푸셔 M5020 KV200은 12S급. 코드 기본값은 아직 12S. (관련: VTOL V1-6·N-1, 진행 N3)
   - 6S 하나로 맞추고 푸셔 프롭·전류를 다시 계산
   - 리프트 6S + 푸셔 12S 두 계통(무게·배선 증가)
   - 결정 전에는 시험 금지 경고 유지
3. **실속 요구와 상반각·워시아웃** — 4.4 kg에서도 실속 11~12 m/s. 계산기는 ≤ 12 m/s로 완화해 표시하지만 기록이 없음. 상반각 0°는 요구사항에 고정. (관련: 공력 N1·P4·P3)
   - 실속 요구를 ≤ 12 m/s로 바꿔 CR·DECISIONS에 기록하거나 날개 면적을 늘리기
   - 상반각 0/1/2° × 워시아웃 표가 나오면 CR로 하나 선택
4. **임무 값** — 호버 120 s, L/D 8, 150 Wh/kg가 코드 기본값. 순항 20분은 DECISIONS에만 있음. (관련: 사이징 N3·S6a)
   - 호버 시간·예비 여유·순항 속도를 REQUIREMENTS에 넣기(리비전 경계에서)
5. **푸셔 프롭 지름과 위치** — 푸셔 프롭이 8~9"로 제한되어 회전수 한계 근처. (관련: VTOL V-4)
   - 푸셔 위치를 옮겨 10~12" 확보
   - 추력 요구를 다시 정함
   - rev3_prep/pusher_layout.md 결과를 보고 결정
6. **붐 회전 고정 방식** — 관통 볼트는 나사 3종 규칙으로 불가능(약 32 mm 필요). (관련: 구조 S3·N4)
   - 한쪽 벽 반경 핀 + 인서트 + M3×12(추정, 규칙 안)
   - 긴 나사 예외를 CR로 허용
   - D컷 붐
7. **슬라이서와 버전** — Bambu Studio 02.05 CLI가 이미 설치됨. PrusaSlicer는 없음. (관련: 출력 N1·N4·P4, CAD cad-10)
   - Bambu Studio를 기준 슬라이서로 정하고 버전 고정
   - PrusaSlicer 2.9.x 추가 설치(3.0 알파는 피함)
8. **하네스 설정 승인** — .claude/settings.json은 사용자 승인 없이 바꾸지 않음. (관련: 에이전트 N2·N6·N11·A7·N3, 진행 N9)
   - permissions.deny로 보호 파일 Bash·PowerShell 쓰기 차단
   - permissions.ask에 git push
   - SubagentStop 가벼운 점검
   - Edit/Write 없는 리뷰어 서브에이전트, AGENT_ROLE 방식
9. **시편·추력대를 먼저 할지** — 실측 무게·추력 기록이 하나도 없음. (관련: 진행 P1·P3·P4, 사이징 S4c)
   - CAD rev3 전에 인서트 보스·날개 이음·노드 시편 3종 출력과 MN501-S 추력대 시험
   - 합격 기준(acceptance.json)과 비행 안전 승인 칸 정하기
10. **커밋과 기준선** — 하네스 변경 21개와 산출물 700여 개가 미커밋. (관련: 진행 P6·N4, 에이전트 A3)
   - 워크플로 3개가 끝난 뒤 tools/ 경로 지정 커밋 + verify_baseline.py save
   - analysis/avl, cad/out 산출물을 .gitignore로 뺄지

## 7. 출처

주제별 전체 인용은 `v2/*.md`, 판정 보고서는 `v2/verify_*.md`.

### 사이징·무게
- [AIAA S-120A-2015 질량 특성 관리(미리보기)](https://webstore.ansi.org/preview-pages/AIAA/preview_ANSI+AIAA+S-120A-2015.pdf)
- [Scholz, 무게 성장(EWADE 2020)](https://www.fzt.haw-hamburg.de/pers/Scholz/Aero/EWADE2020-Scholz_MassGrowth.pdf)
- [Foxtech Loong 170 VTOL](https://store.foxtech.com/loong-170-vtol-industrial-drone-solutions/)
- [MFE Fighter VTOL 2430 mm](https://www.3dxr.co.uk/fixed-wing-c27/fixed-wing-kits-c105/make-fly-easy-mfe-fighter-2430mm-wingspan-vtol-p4609)
- [NASA NTRS 20130014267](https://ntrs.nasa.gov/api/citations/20130014267/downloads/20130014267.pdf)
- [MDPI Aerospace 9(2):71](https://www.mdpi.com/2226-4310/9/2/71)
- [RCAIDE-LEADS](https://github.com/leadsgroup/RCAIDE_LEADS)

### 공력
- [AVL 문서(Drela)](https://web.mit.edu/drela/Public/web/avl/avl_doc.txt)
- [AVL User Primer](https://web.mit.edu/drela/Public/web/avl/AVL_User_Primer.pdf)
- [XFOIL 매뉴얼](https://archive.aoe.vt.edu/mason/Mason_f/XFOILman.pdf)
- [Selig, 저Re 익형 설계 강의](https://m-selig.ae.illinois.edu/pubs/Selig-2003-VKI-LRN-Airfoil-Design-Lecture-Series.pdf)
- [Stengel, 비행 동역학 강의 21](https://stengel.mycpanel.princeton.edu/MAE331Lecture21.pdf)
- [OpenVSP VSPAERO 고급 튜토리얼](https://openvsp.org/wiki/lib/exe/fetch.php?media=workshop20:vspaero_gui_tutorial_-_advanced.pdf)
- [ArduPilot System ID 모드](https://ardupilot.org/plane/docs/common-systemid-mode.html)
- [멈춘 프롭 항력(ScienceDirect, 403으로 확인 못 함)](https://www.sciencedirect.com/science/article/pii/S1270963823004492)

### VTOL·ArduPilot
- [ArduPilot QuickTune(QAUTOTUNE 비권장 문구)](https://ardupilot.org/plane/docs/quicktune.html)
- [ArduPilot 어시스트 고정익 비행](https://ardupilot.org/plane/docs/assisted_fixed_wing_flight.html)
- [ArduPilot 쿼드플레인 신뢰성](https://ardupilot.org/plane/docs/quadplane-reliability.html)
- [ArduPlane 4.7.1 파라미터 목록](https://ardupilot.org/plane/docs/parameters-Plane-stable-V4.7.1.html)
- [ArduPlane 4.7.1 pdef(check_params 데이터)](https://autotest.ardupilot.org/Parameters/versioned/Plane/stable-4.7.1/apm.pdef.xml)
- [Plane 4.7.0 릴리스](https://discuss.ardupilot.org/t/plane-4-7-0-released/144663)
- [APC 프롭 회전수 한계](https://www.apcprop.com/technical-information/rpm-limits/)
- [ArduPilot DShot ESC](https://ardupilot.org/copter/docs/common-dshot-escs.html)

### 구조
- [ArduPilot 쿼드플레인 제작 팁](https://ardupilot.org/plane/docs/quadplane-tips.html)
- [ArduPilot IMU FFT](https://ardupilot.org/plane/docs/common-imu-fft.html)
- [구멍 PLA 시편 피로(PMC 2025)](https://pmc.ncbi.nlm.nih.gov/articles/PMC12787623/)
- [RACV, 차량 실내 70 °C](https://www.racv.com.au/about-racv/newsroom/vehicle-interiors-70-degrees-hot-weather.html)
- [Income Pultrusion 롤랩 튜브](https://incomepultrusion.com/roll-wrapping-carbon-fiber-tubes-an-in-depth-guide/)
- [InsertGuide 최소 벽 두께](https://insertguide.com/heat-set-insert-minimum-wall-thickness-reference-for-3d-printed-parts/)

### 출력·체결
- [PLA 인서트 노화(PMC12156079)](https://pmc.ncbi.nlm.nih.gov/articles/PMC12156079/)
- [PrusaSlicer 이슈 15694(3MF 볼륨 무시)](https://github.com/prusa3d/PrusaSlicer/issues/15694)
- [PrusaSlicer 3MF 프로젝트 저장](https://help.prusa3d.com/article/saving-projects-as-3mf_1773)
- [3DLabPrint PrusaSlicer FAQ](https://3dlabprint.com/faq/prusaslicer/)
- [CNC Kitchen 인서트 데이터시트](https://www.cnckitchen.com/blog/are-our-heat-set-insert-datasheets-wrong)
- [InsertGuide 토크 범위](https://insertguide.com/heat-set-insert-torque-range-reference-for-3d-printed-parts/)
- [InsertGuide 설치 온도](https://insertguide.com/guides/heat-set-insert-installation-temperature-3d-printed-parts/)

### CAD
- [Bambu Studio 명령줄 사용법](https://github.com/bambulab/BambuStudio/wiki/Command-Line-Usage)
- [OCCT V8.0.0 릴리스](https://github.com/Open-Cascade-SAS/OCCT/releases/tag/V8_0_0)
- [build123d(PyPI)](https://pypi.org/project/build123d/)
- [build123d 연산 문서](https://build123d.readthedocs.io/en/latest/operations.html)
- [OCCT 불리언 연산 위키](https://github.com/Open-Cascade-SAS/OCCT/wiki/boolean_operations)
- [OCC 부피 계산 정밀도 토론](https://dev.opencascade.org/content/suspect-volume-properties)

### 진행 방식
- [MADR 4.0(결정 기록)](https://adr.github.io/madr/)
- [NASA SWE-200 요구사항 변동률](https://swehb.nasa.gov/spaces/SWEHBVD/pages/102695533/SWE-200+-+Software+Requirements+Volatility+Metrics)
- [Arena, 설계 변경 요청 절차](https://www.arenasolutions.com/blog/engineering-change-requests-process/)
- [Libre Space 하드웨어 개발 지침](https://docs.libre.space/en/stable/how-tos_guides/hw-development-guidelines.html)
- [Claude Code 체크포인트](https://code.claude.com/docs/en/checkpointing)

### AI 에이전트·하네스
- [Claude Code 훅(종료 코드 2만 막음)](https://code.claude.com/docs/en/hooks)
- [Claude Code 권한](https://code.claude.com/docs/en/permissions)
- [Claude Code 샌드박스](https://code.claude.com/docs/en/sandboxing)
- [Claude Code 서브에이전트](https://code.claude.com/docs/en/sub-agents)
- [Claude Code 워크플로](https://code.claude.com/docs/en/workflows)
- [Claude Code 비용](https://code.claude.com/docs/en/costs)
- [Anthropic, 장시간 에이전트 하네스](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)
- [ImpossibleBench(보상 해킹)](https://www.lesswrong.com/posts/qJYMbrabcQqCZ7iqm/impossiblebench-measuring-reward-hacking-in-llm-coding-1)
