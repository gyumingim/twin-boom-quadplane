# PROGRESS — 작업 흐름별 현재 상태

세션을 시작하는 에이전트는 이 파일부터 읽는다. 끝낼 때 자기 작업 흐름 칸만 갱신한다(한 일 · 남은 일 · 깨진 것).
기준: `design/REQUIREMENTS.md` **rev3.8 (2026-10-11)**. rev3.8 계획서: `design/cad/REV3_8_PLAN.md`. CAD 작업 지시: `design/cad/REV3_REQUIREMENTS.md`. 점검: `python tools/verify.py`.

마지막 갱신: 2026-10-11 자정 무렵 (rev3.8 리뷰 반영 — SITL S7 다시 · M5 무게 줄 · 문서 정리 · 전체 다시 빌드, 통합 담당, verify RESULT: PASS · STALE 4 = AVL). **태그 `cad-rev3.8` 안 함** — 아래 '리비전 마감 막는 것'. 이전: 2026-10-11 밤 (rev3.8 4·5단계)

## 지금 작업 중 (다른 에이전트는 이 경로를 쓰지 말 것)
| 경로 | 누가 | 시작 | 메모 |
|---|---|---|---|

## 사용자 할 일 (2026-10-11, rev3.8)
- [ ] **(리비전 마감에 필요) 배터리 손 여유 고르기 — CR-H3**: 장비 칸 때문에 배터리 옆 손가락 여유가 10 mm (기준 25, 측정). **(a) 배터리 끈 손잡이** (벨크로 끈 2줄 + 당김 고리, 통합 담당 추천) / **(b) 폰 홀스터를 배터리 앞으로 옮김** 중 하나. (a) 면 점검 기준을 '끈으로 위로 들기 간섭 0' 으로 바꾸는 것도 승인 필요 (다음 리비전 시작 때 반영).
- [ ] **(리비전 마감에 필요) SITL 21 V 천이가 rev3.7a 보다 조금 나빠짐을 받아들일지** (계획서 4절 8): 21 V 천이 16.5 → 16.8 s, 남는 가속 0.50 → 0.43 m/s², 상승 1.21 → 1.18 m/s (SITL 추정, `design/sim/SITL_REPORT.md` 7장). 만충은 같음 (10.6 s). 원인 = 폰 반영 닫힘 9.2 → 9.25 kg. 천이 기준·푸셔 (CR-L1) 결정과 함께.
- [ ] **걸쇠 제품 고르기** (리뷰 M2) [확인 필요]: 두 후보 — 어느 것이든 CAD 보스 자리 (걸쇠 구멍 피치 8.5 · 걸이판 10.5 · 잠금 거리 31.1) 를 실물에 맞춰 다시 잡음.
  | | 가장 흔한 것: 알리·쿠팡 '미니 스프링 토글 304' | 도면 있는 것: Savigny 40018 IB (RS 687-231, 지금 CAD 기준) |
  |---|---|---|
  | 값 | 4~10개 약 $1 (목록가) / 쿠팡 2,700원~ | 2조 £12.57 (RS UK), 국내 재고·원화 [확인 필요] |
  | 구멍 | 보통 Ø3.0 → **Ø3.2 드릴 필요** | Ø3.2 (M3 용, 도면) |
  | 힘 · 치수 | 표기 없음 — 실물을 재서 알려 주기 | 147 N, 30 × 19.5 × 6.5 (도면) |
  근거 `design/research/hatch_latch/LATCH_OPTIONS.md`. 시편 `coupon_latch_fuselage/hatch` 로 맞춰 보기.
- [ ] **보유 배터리 폭 재기** (리뷰 M4, B10 [확인 필요]): 받침은 폭 91 까지 들어감 (리뷰 독립 측정 3위치 간섭 0). 95 (computeDesign 프리셋) 는 안 들어감 (177~1136 mm³ 간섭).
- [ ] **해치 B 여는 법 확인** (리뷰 M1): 앞을 약 8° 들고 → 앞으로 **약 5 mm (4~6)** 밀고 → 위로. 7 mm 넘게 밀면 걸림 (측정). 출력 뒤 실물로 확인.
- [ ] **STM32 보드 전류 센서 정격** (CR-E2 [확인 필요]): H743-WING V3 판매처 표기 대 천이 최대 전류 103 A (SITL 추정).
- [ ] **접착 틈·겹침 시편** (Q5·Q6 [확인 필요] — 지금 값 0.15 / 12 는 임시): `design/cad/coupons/` 의 `coupon_bond_*` 11개 출력 (PLA 약 186 g) → 마른 끼움 (틈 0.10 / 0.15 / 0.20) → 에폭시 30분형으로 붙여 24 h → 폭 10 mm 띠로 잘라 물 1 L 씩 매달아 끊기 (대조 C0 와 비교). 방법 `design/cad/coupons/README.md`, 근거 `design/research/bonding/BOND_DESIGN.md` 4절. 결과 (틈별 끼움 ○/빡빡, 끊긴 kg, 끊긴 곳) 를 이 줄에 적으면 통합 담당이 `fus_common.BOND_GAP`·`BOND_L` 을 바꿈. **결과를 기다리느라 구현을 멈추지 않음.**
- [ ] **해치 앞 혀 시편** (`coupon_hatch_nose_fixed/hatch`): 혀를 지붕 덧판 밑에 넣고 내려 보기 — 틈 0.5 가 들리거나 걸리는지 (Q15).
- [ ] **걸쇠 실물 확인** (`coupon_latch_fuselage/hatch` + 실물 걸쇠): Savigny 40018 IB 국내 구매처·원화 가격, 행정, 레버가 열리는 공간, 구멍 Ø3.2 확인. 대체품 (알리 미니 걸쇠) 이면 구멍을 Ø3.2 로 넓히고 치수를 재서 알려 주기.
- [ ] **폰 발열** (CR-E1 [확인 필요] 9): 여름 지상에서 LTE 30 분 켠 뒤 S24 온도. 폰 케이스 쓸지 (권장: 안 씀), 카메라 쓸지 (기본: 창 없음).
- [ ] **STM32 보드 확정** (권장 Matek H743-WING V3) · 펌웨어 (ArduPilot 을 보드에 올리고 폰은 동반 컴퓨터 / 자체 펌웨어) — REQUIREMENTS 22행 [확인 필요].
- [ ] **꼬리 승강타 서보 2개 지상 점검** (Q11): 두 쪽이 같은 방향·같은 각인지 보고 S10 반전 여부를 정함.
- [ ] **걸쇠 실물 치수** [확인 필요]: 판 두께 (약 1 mm 로 둠), 레버가 열리는 공간 — 지금 CAD 는 상자로 추정 (hatch_motion 7).

## 알려진 FAIL / 경고
- (rev3.8 리뷰 반영 2026-10-11 자정 무렵, 통합 담당) `verify.py`: **RESULT: PASS** — PASS 45 · FAIL 0 · WARN 12 · STALE 4 · SKIP 1 (측정). STALE 4 = AVL 형상 해시 b1500/1800/2050/2200 (공력 담당 3e — 아직 안 돌림).
  computeDesign 무게 줄 이름만 바꿈 (M5) → geom 4개 다시 만듦 (차이 = 그 줄 이름 하나, 형상·무게 같음) → `build_all.py` 전체 다시 (3904 s, 모두 종료 0): 간섭 0 · 베드 85/85 · 구멍 218 문제 0 · 출력물 2607.3 g (그대로).
  점검 다시: screw_audit --strict 위반 0 (나사 120, 경고 6 예전과 같음) · driver_path --strict 막힘 0 · mass_cg 총 8432.7 g, CG x 486.0 (앞 3.5 · 뒤 25.8) · bond_check 통과 (최소 두께 1.174) · hatch_motion 통과 (장비 포함 배터리 옆 여유 10.0 경고 그대로 — CR-H3) · avionics_access 통과, **닫힌 동체 경고 1 → 0**.
  `rev_freeze save rev3.8` 다시 (computeDesign 61b6f7224c60 · geom_2050 inputs 010492459696 — inputs 그대로). `verify_baseline.py save` **안 함** (리뷰: 마감 전 금지). 마감 막는 것 아래 0-rev3.8 '리비전 마감 막는 것'.
- (rev3.8 4·5단계 2026-10-11 밤, 통합 담당) `build_all.py` 전체 (모듈 5개 모두 종료 코드 0, 꼬리 2223 s · 동체 806 s): 간섭 0 · 참조 간섭 0 · 베드 85/85 · 구멍 실측 218 문제 0.
  점검: screw_audit --strict 위반 0 (나사 120, 경고 6 = 꼬리 포드 나사 끝 3.6 mm · 붐 코 카운터보어 없음, 예전부터) · driver_path --strict 막힘 0 (머리 돌출 10 = 걸쇠 예외 8 + 붐 코 2) ·
  bond_check 통과 (x 207 / 414 / 651, 틈 0.111~0.162, 두께 ≥ 1.08, 접착 면적 합 계산값) · hatch_motion 통과 · avionics_access 통과 (닫힌 동체 경고 1 = GPS·대기속도계·전원모듈 x 486 [확인 필요]).
  mass_cg: 총 8432.7 g (닫힘 9.25 kg), 출력물 **2607.3 g** ≤ 관문 2660, CG x 486.0 (앞 여유 3.5 · 뒤 25.8), z 37.7 (rev3.7a 38.4). verify **RESULT: PASS** (PASS 44 · FAIL 0 · WARN 13 · STALE 4 = AVL 형상 해시, 공력 담당 3e).
  통합 담당 최소 수정 (보고): `design/cad/tools/hatch_motion.py` 2번 — B 뒤 혀 (동체 담당 a8dfa69) 때문에 B 를 곧게 들 수 없어, 설계된 여는 길 (앞 들기 0~10° → 8° 에서 앞으로 6 mm → 위로) 로 같은 한계 0.1 mm³ 판정. 곧게 들기 값은 정보로 남김.
  빌드 마지막 줄 print 가 콘솔 cp949 에서 깨짐 (UnicodeEncodeError, 결과 파일은 모두 씀) — 실행할 때 `PYTHONIOENCODING=utf-8` 을 쓸 것.
- (rev3.8 1·2단계 2026-10-11, 통합 담당) `verify.py --no-cad`: **RESULT: PASS** (PASS 28 · FAIL 0 · WARN 12 · STALE 4). STALE 4 = AVL 형상 해시 (꼬리 GV293식으로 바뀜 — 공력 담당 3e 다시 해석). 새 WARN: REQUIREMENTS 변경 (리비전 시작, 사용자 승인), limits.json (닫힘 9.2 → 9.25, 한계 아님), 무게 기준 (AVL·mass_cg 9.2). CAD 단계 ([3]) 는 이 단계에서 안 돌림 — rev_freeze FAIL · 동체 관문 430 OVER (rev3.7a 동체 504.6) · manifest STALE 이 예상됨 (3b 빌드 뒤 해소).
- (rev3.7a CR-J1 2026-10-10, 메인 세션) U 커플러 링 반영: 동체 다시 빌드 (간섭 0, 구멍 실측 문제 0, 베드 80/80), 출력물 **2658.7 g** ≤ 관문 2660 (여유 1.3 g — 다음 변경에서 넘기 쉬움, CR-L2 다리 −437 g 로 해소 예정). 링 = light (블록 modifier 100 %), 배터리 리브·가이드는 링 밖에서 멈춤, 옛 이음판 STL/STEP 지움. verify **RESULT: PASS** (PASS 47 · FAIL 0 · WARN 10 · STALE 1) → baseline 저장. 남은 것: 리뷰 보고(H1 채널 8 겹침, H2 서보 배정, H3/H4 45° 다리 강도·천이 — 사용자 결정, M5–M9 문서), 설명서(assembly.js 3-x 링 조립 순서) 갱신.
- (rev3.6c 2026-10-09, 통합 담당) computeDesign `legDrag` 덮개 다리를 부분별 CD (LEG.partCD, aero_summary 0ffb9e0 수정 요청 1) → f 0.0054 → **0.0088 m²** (맨 다리 0.0216 그대로). 무게 그대로 (닫힘 9.15 kg, 출력물 2637 g). 9.2 kg: T/W 1.73, 천이 가속 0.84 / 21 V 0.73 m/s² (빨강 그대로), 순항 추력 여유 ×1.52, 비행거리 47.9 km. geom_2050 다시 만듦, `rev_freeze save rev3.6c` (computeDesign 1e1cf8d2da76 · geom_2050 inputs ab58486ef01e), verify **RESULT: PASS** (PASS 46 · FAIL 0 · WARN 11 · STALE 1 manifest 시각) → baseline 저장. 남은 것: CR-L1 (엘보 꼬리 연장·클램프 앞 둥글게·천이 기준) 사용자 결정, build_guide 사본 · AVL 은 각 담당이 다시.
- (rev3.6 2026-10-09 낮, 통합 담당) `verify.py`: **RESULT: FAIL (새 FAIL 1)** — PASS 43 · FAIL 1 · WARN 13 · STALE 1. 새 FAIL `cad/mass_cg`: 출력물 **2650.5 g > 관문 2550**
  (다리 덮개 4 × 17.4 + 엘보·발 다듬기 → 소품 331.1 → 444.3 g, 모듈 관문 340 OVER). 한계값 그대로, 새 FAIL 이라 `verify_baseline.py save` 안 함 — 사용자 결정 (CHANGE_REQUESTS '천이 기준 · 푸셔 선택' 끝 줄).
  `rev_freeze save rev3.6` 함 (computeDesign 9ace5e823ce4 · geom_2050 inputs ab58486ef01e). STALE 1 = manifest 시각 (geom_1800 다시 만듦, 날개·꼬리·노드 파트는 형상 같아 다시 빌드 안 함). AVL 4개는 9.05 kg 기준 (WARN, 공력 담당).
- (메인 세션 2026-10-09) `rev_freeze` 새 FAIL: 라운드 4(다리 유선형 덮개·다리 항력 식·무게 닫힘)가 computeDesign 수정 중 — 끝에 `rev_freeze save rev3.6`.
- (rev3.5b 2026-10-09 오전, 통합 담당) `verify.py`: **RESULT: PASS** — PASS 43 · FAIL 0 · WARN 14 · STALE 1. rev3.5 의 FAIL 2 (출력물 관문 · 무게 닫힘) 해소 — DECISIONS 2026-10-09 위임 결정 (배터리 끝 T/W ≥ 1.55, 관문 2.55 kg) + 닫힘 9.05 kg.
  STALE 1 = manifest 시각 (geom_1800/2050 을 다시 만들었고 형상은 그대로라 파트 다시 빌드 안 함 — 다음 빌드 때 해소). `verify_baseline.py save` 함. `rev_freeze save rev3.5b` (computeDesign 8ac7d777f792 · geom_2050 inputs eba451bc01c7).
  새로 빨간 점검 (계산기 화면, verify 판정 아님): 실속 15.51 m/s > 15.5 (9.0 kg 때 15.47) — REQUIREMENTS '약 15.5' 경계, AVL b2050 15.6 m/s 는 허용 17.1 안.
- (rev3.5 FEA 반영 2026-10-09 오전, ROUND-2 CAD 통합 담당) `verify.py`: **RESULT: FAIL (새 FAIL 2)** — PASS 42 · FAIL 2 · WARN 14 · STALE 0.
  `cad/mass_cg` 출력물 **2537.4 g > 관문 2500** (엘보 보스 R16·100 % +65 g, 노드 캡 다리 7 mm +2.4 g, 핀 스파 소켓 +2 g),
  `design/무게 닫힘` 입력 9.0 < 1.10 × 8.199 = 9.02 kg (0.02 kg). 9.05 로 닫으면 배터리 끝 T/W 1.592 < 1.6. 한계값 그대로, 새 FAIL 이라 `verify_baseline.py save` 안 함. `rev_freeze save rev3.5` 함 (computeDesign 224486417843 · geom_2050 inputs 40aafab9b74e).
- (메인 세션 2026-10-09) 새 FAIL 2개(`무게 닫힘 b=2050`, `rev_freeze`): 라운드 2 CAD(FEA 반영: 엘보 보강·다리 Ø18·핀 스파 Ø10)가 computeDesign·무게를 바꾸는 중. 그 작업 끝에 다시 닫고 `rev_freeze save rev3.5`.
- (rev3.4b TRACK A 2026-10-09 새벽) `verify.py`: **RESULT: PASS** — PASS 45 · FAIL 0 · WARN 13 · STALE 0. 무게 닫힘 FAIL 해소 (닫힘 8.9 kg, T/W 1.78 / 1.62). `verify_baseline.py save`, `rev_freeze save rev3.4b` (computeDesign 735e03457713). 새 WARN: ArduPilot 이름 오탐 `SERVO_CLASS` (airframe_design.html 주석). 계산기 필수 조건 새 미달: **천이 가속 0.70 / 0.58 m/s² < 1** (다리 항력 반영, 아래 0-w).
- (메인 세션 2026-10-09 새벽) `cad/리비전 입력 고정` 새 FAIL: 트랙 A(무게 감량·닫힘)가 computeDesign 수정 중 — 트랙 A 끝에 `rev_freeze.py save rev3.4b`.
- (메인 세션 2026-10-08 밤) `design/무게 닫힘 b=2050` 새 FAIL: 붐 다리 반영(5e46006) 후 추정 8.25 × 1.10 = 9.08 kg > 입력 8.9 kg. 다시 닫으면 9.05 kg 에서 T/W 1.75 / 1.59 (배터리 끝 기준 1.6 미달) — 사용자 결정 대기((가) 기준 1.55 완화 / (나) 출력물 감량 / (다) 배터리 축소). 한계값 그대로.
- (rev3.4 붐 다리 2026-10-08 밤, 통합 담당) `verify.py`: **RESULT: FAIL (새 FAIL 1)** — PASS 38 · FAIL 1 · WARN 11 · STALE 4. 새 FAIL `design/무게 닫힘 b=2050`: 계산기 추정 8.252 kg × 1.10 = 9.08 > 입력 8.9 (닫힘 9.05 kg, T/W 1.75 / 배터리 끝 약 1.59 추정) — 카본 다리 4 (+64 g) · 엘보·발 (+108 g 출력물) 때문. 사용자 결정 (mVtol 9.05 로 다시 닫을지). 한계값 그대로, 새 FAIL 이라 `verify_baseline.py save` 안 함. `rev_freeze save rev3.4` 함 (REQUIREMENTS 0e9196861082 · computeDesign 6acdb1bf588f · geom_2050 inputs 21762345c41b) → 리비전 입력 고정 FAIL 해소.
- (메인 세션 2026-10-08 밤) `cad/리비전 입력 고정` 새 FAIL: 사용자 지시로 REQUIREMENTS 착륙장치를 붐 다리로 변경(96b5617). 붐 다리 통합 작업이 computeDesign 도 바꾸므로 그 작업 끝에 `rev_freeze.py save` 로 다시 고정.
- (rev3.3b 날개 다시 빌드 2026-10-08 저녁) `verify.py`: **RESULT: PASS** — PASS 39 · FAIL 0 · WARN 11 · STALE 4 (AVL 3 + manifest 시각 섞임). `cad/mass_cg` 통과 (출력물 2398.2 g ≤ 2500). `verify_baseline.py save` 함. 아래 줄들은 이전 기록. (2026-10-06 CAD rev3.1 마무리 뒤, `verify.py` 전체: PASS 38 · FAIL 1 · WARN 12 · STALE 3)
- (메인 세션 2026-10-08 14:4x) `cad/mass_cg` 새 FAIL: rev3.3 조립 단계 진행 중 재계산 — 꼬리(3 % 자이로이드 후에도 240 g 관문 초과, 사용자 승인 대안 관문 약 320 g)·동체 512 g(관문 500) 모듈 초과. 조립 단계 결과로 판정, 한계값 그대로.
- (rev3.3b 통합 2026-10-08) `verify.py`: **RESULT: FAIL (새 FAIL 0, 기준선 FAIL 1 = cad/mass_cg)** — PASS 37 · FAIL 1 · WARN 12 · STALE 5. mass_cg 는 아직 5 % 날개 빌드(2601 g) 결과라 그대로 FAIL, `mass_cg 무게 기준` STALE (9.1 → 8.9), manifest 시각 STALE (geom_2050 다시 만듦), AVL 3. 새 WARN `하네스 파일 변경 tools/limits.json` = requirement_mVtol_kg 9.1 → 8.9 (닫힘 값, 한계값 아님). `rev_freeze` rev3.3b (computeDesign 95f8508677da · geom_2050 inputs 1cc5bad9419d).
- (rev3.3 통합 빌드 2026-10-08) `verify.py`: **RESULT: FAIL** — PASS 38 · FAIL 1 · WARN 12 · STALE 3. 새 FAIL `cad/mass_cg`: 출력물 2600.8 g > 관문 2500 (꼬리 353.6 > 320, 동체 512 > 500). 한계값 그대로, 새 FAIL 이라 `verify_baseline.py save` 안 함 — 사용자 결정 뒤 저장. STALE 3 = AVL (공력 담당).
- (rev3.3 통합 2026-10-08) `verify.py`: PASS 39 · FAIL 0 · WARN 11 · STALE 6 — `mass_cg` (관문을 b 2050 으로 축척해 비교하도록 verify 고침, 2493 g < 2500) · `CAD 대 computeDesign` (−2 %) 통과. `rev_freeze` 다시 고정 (rev3.3, REQUIREMENTS be6339c5388b · computeDesign 6ea0b1b54832 · geom_2050 inputs 166163f6e04c).
  STALE: `mass_cg 무게 기준` (8.55 → 9.1, CAD 점검 도구 담당 재실행), manifest 시각 (geom 다시 만듦 — 파트 다시 빌드 전까지), AVL 3.
- (메인 세션 2026-10-08) `cad/리비전 입력 고정` 새 FAIL: 사용자 승인 rev3.3 묶음으로 REQUIREMENTS 갱신(14b604c). rev3.3 통합 담당이 `rev_freeze.py save rev3.3` 로 다시 고정.
- (통합 2026-10-07 밤) 꼬리 스플라인 공식 빌드 뒤 `verify.py`: PASS 37 · FAIL 2 · WARN 11 · STALE 4 — FAIL 은 아래 줄과 같은 2개(`cad/mass_cg` 출력물 2493 g, `CAD 출력물 대 computeDesign` +16 %). STALE = AVL 3 + manifest 시각(geom_1800 보다 오래된 파트 10개). 한계값 · 기준선 그대로.
- (메인 세션 2026-10-07) 새 FAIL 2개 `cad/mass_cg`·`CAD 출력물 대 computeDesign`: 노드 클램프(ae54cd3) 후 출력물 2481 g (기준선 2477) — 출력물 관문 1.8 kg 이 날개 자이로이드 결정 전 값이고 계산기 출력물 추정(2157 g)도 자이로이드 날개 실측보다 작음. 사용자 결정 대기(관문 약 2.5 kg). 꼬리 통합 진행 중이라 기준선은 그 뒤에. 한계값 그대로.
- (메인 세션 2026-10-06) `cad/mass_cg` 새 FAIL(rev3.1 결과): 출력물 2474 g > 관문(날개 자이로이드 결정 전 값 1.8 kg) · CG 4.8 mm 앞. 사용자 결정 대기 — (1) 출력물 관문을 날개 자이로이드에 맞게 약 2.5 kg 로 올릴지, (4) 배터리 약 5 mm 뒤로 옮겨 CG 맞출지. 한계값은 그대로.
- FAIL `cad/mass_cg` (**새로** — 기준선 metric 은 rev3 출력물 1988 g, 지금 2474 g): 출력물 모델 2490 / 슬라이스 2459 g > 관문 1800 (R5 사용자 결정), CG x 486.0 이 mass_cg 창 490.8~511.8 보다 4.8 앞(호버 기준 486 대 SM 창 — computeDesign 쪽 문제, rev3 부터).
  새 FAIL 이 있어 `verify_baseline.py save` 는 하지 않았다 — 리비전 경계에서 사용자/통합 담당이 R5 · CG 기준을 정한 뒤 저장.
- STALE 3: AVL 형상 해시 (b1500/1800/2200) — 공력 담당이 b 2050 · 8.55 kg 으로 다시 해석.
- WARN: 낡은 문구 57곳(build_guide·assembly.js·airframe_design·cadlib·build_all, README 의 `vase` 는 실제 방식 이름이라 오탐), 무게 기준(AVL 4.4 kg), CHANGE_REQUESTS 표 형식, 나사 경고 14 (기어 볼트 8개의 동체 쪽 인서트 미이동).

## 작업 흐름

### 0-rev3.8. GV293 꼬리 · 넓은 해치 + 걸쇠 · 동체 접착 · 폰 + STM32 (2026-10-11, 통합 담당 1·2단계 — 사용자 승인 rev3.8 시작, DECISIONS 2026-10-11)
- 한 일 (1단계 기준 문서): REQUIREMENTS rev3.8 (8 꼬리 GV293식, 10 동체 접착, 13 넓은 해치·걸쇠 돌출 예외, 22 폰 + STM32 [확인 필요 ArduPilot], 32 접착 예외), DECISIONS 10줄,
  CHANGE_REQUESTS (CR-T1·H1·E1 새 줄, CR-B1·H2 반영 중, CR-L2·L3 닫힘, CR-F2 보류, CR-L1 열림), SHAPE (체결, R-C4, R-C6, R-T1~T8), CLAUDE.md 1절,
  `tools/check_stale_text.py` 동체 접착 예외 정규식 (요구 변경, 한계 완화 아님). 개념 사본 `design/cad/concepts/gv293_tail`·`wide_hatch`·`rev38_bond_vol` (큰 STEP·메시 뺌).
- 한 일 (2단계 공용 파일): computeDesign 6절 새 꼬리 식 (X0 · 고정점 반복 · ceil1/ceil0.5 · Vh_ref = max(0.60, rev3.7 식 Vh) · Vv·cos² ≥ 0.045, 옛 식은 참고 계산으로 남김), 9절 (elevFrac·rudFrac 0.30, Rbend r5(0.22·c_h), 굽힘 T1·T2·C),
  `fus.hatch` 원천 (x 7 ~ xLE − 25, seamZ 20, cut, open, latch), `fus.comp` phone·mcu·rx·esc (해치 밑), 무게 줄 (승강타 서보 2, 폰 195, STM32 + 수신기 35, 걸쇠 13, 접착제 8 = `print.mBond`),
  CADCAL rev3.8 추정 보정 (꼬리 362.5/342, 동체 404.8/468, 나사 −23.2 g — **4단계 빌드 실측으로 다시**), 닫힘 mVtol 9.2 → **9.25** / mPlane 7.7 (폰 +195 g; T/W 1.72 / 배터리 끝 1.56).
  geom_1500/1800/2050/2200.json 다시 만듦. iface_tail (경로 함수 fin_le_x/te_x/y/spar_x, servo_sites elevator_R/L + 'elevator' 별칭, elev_rods, wire_path, fin_piece_box z 회전),
  iface_ctrl (horn_ele_R/L + 옛 horn_ele 별칭, 기운 핀 방향타 혼), iface_split (tail_joint_y 270, stab_cuts [−270, −100, 100, 270], elev_cuts, part_list_rev38 — 이름 바꾸기는 4단계),
  fus_common (BOND* 상수 BOND=False, LATCH 제품 치수, hatch_span/hatch_screws legacy=True 기본, hatch_seam_z, hatch_panels, latch_sites, avionics_bay, bond_iface_check, rev38_summary),
  cadlib (동체 (410, 430), 꼬리 대안 370, 목표 ≤ 관문 assert, rev38_nonprint), geom.py (fin_le_at/te_at/x_at/y_at). 시편 STL `design/cad/coupons/` 15개 + README.
- 결과 (b 2050, 추정): X0 1265, c_h 138, h_f 201.5, x_s 1314.2, Bfc 617.6, Vh 0.6587 (기준 0.6548), Vv·cos² 0.0458, swTE 12° (b 2200 은 6.5°), 붐 1474.3.
  꼬리 AR 6.1 → 4.5 로 중립점 약 8 mm 앞 → 비행 CG 목표 494 → **486**, 배터리 x 271.6 (배터리 칸 119~424). 출력물 계산기 2557 g (추정), 이륙 추정 8.40 kg.
- 4·5단계 한 일 (통합 담당, 2026-10-11 밤): `fus_common.BOND = True`, `iface_split.part_list` = rev3.8 이름 (옛 목록 `_part_list_rev37`, fus_fc_plate·홀스터·보드 받침 이름 뺌), iface 별칭 지움 (`servo_sites['elevator']`, `horn_ele`), `iface_tail.wire_path` = 실제 모델 경로 (시위 0.385 / 핀 아래 0.57, +1.5), computeDesign `tail.ySvE` 154 (원천을 iface 상수에서 옮김), 해치 공용 값 설명 (A 뒤 혀 cut − 12 ~ cut, B 195.1~390 + 뒤 혀 5.75, 뒤 턱 |y| < 15.5 끊김), cadlib 꼬리 관문 370 → **413** (실측 412.3 g), `build_all` 조립 문구, `tools/verify.py` 가 bond_check·hatch_motion·avionics_access 를 읽음, `design/sim/params/sitl_overrides.parm` RC9_OPTION 31, `rev_freeze save rev3.8`, 계획서 fc_access → avionics_access. 모듈 무게 (CAD, 추정): 날개 1169 · 동체 395 · 꼬리 412 · 노드 185 · 소품 446.
- 남은 일: 6단계 리뷰 (리뷰 담당), 3e 공력 AVL 꼬리 (STALE 4), 7단계 baseline·태그 `cad-rev3.8`, 꼬리 줄이기 후보 (등지느러미 아래끝 약 −8 g/쪽, 추정 — rev3.9), 혼 두께 식 하나로 (iface_ctrl `_naca_t` 열린 TE vs 꼬리 닫힌 TE + 0.8, 주머니 깊이 0.25 차이), 방향타 푸시로드 어긋남 12.4 mm (혼 높이 포드 + 24 vs 서보 + 36 — 꼬리·소품 담당), 피토 CAN 선 길 (해치 밑 보드까지), AHRS_ORIENTATION [확인 필요], design/cad/README rev3.8 요약.
- 결정 (위임): 폰 앞 멈춤 판 오버행 약 57° 는 **그 판만 서포트로 출력** (폰 x1 을 242 로 옮기면 폰 뒤끝 389 가 뒤 턱 385~393 밑으로 들어가 꺼내기 어려움). 해치 A·B 브림 8 mm, 서포트 = 개구부 뒤 가장자리 (코 2 x 385~390)·A 앞 혀 아랫면. 배터리는 옆 여유 10 mm 라 끈 손잡이로 들어 올림 [확인 필요].
  (3c 점검 도구) bond_check · hatch_motion · fc_access · mass_cg 접착제 줄. (3d 설명서) 해치·접착·서보 2·폰 + STM32 문구, comp.fc → comp.mcu. (3e 공력) AVL 꼬리 · 중립점 확인. (3f 소품) horn_ele_R/L.
- 6단계 리뷰 (리뷰 담당 66ea9a4, `design/cad/reviews/rev3_8_review.md`): 조건부 통과 — 높음 2 · 중간 5 · 낮음 8.
- 리뷰 반영 (통합 담당, 2026-10-11 자정 무렵):
  - **H1 SITL (반영)**: `design/sim` S7 을 rev3.8 (9.25 kg) 과 같은 방법의 rev3.7a (9.2 kg) 로 다시 돌림 → `SITL_REPORT.md` 7장. 모든 경우 천이 성공 · VTOL 도움 0 · 착지 0.5 m/s. 만충 같음 (10.6 s), **21 V 조금 나빠짐** (16.5 → 16.8 s, 가속 0.50 → 0.43, 상승 1.21 → 1.18 m/s, 추정) → 사용자 판단. `make_params.py` 가 `sitl_overrides.parm` 의 RC9_OPTION 31 · rev3.8 주석을 지우던 것 고침 (생성기에 넣음). `analyze_s7.py` 에 r38/r37a 이름. `run_all.sh` 6단계.
  - **H1 AVL (안 함 — 공력 담당 소유 `design/analysis`)**: AVL 4개를 새 꼬리 · 9.25 kg 로, Cn_β · Cl_δr · SM 15~25 % 보고. 그전에는 태그 안 함. 참고: SITL 모델 (computeDesign 추정) Cma −1.23 → −1.04, Cnβ 0.091 → 0.102.
  - **H2 (사용자 결정)**: CHANGE_REQUESTS CR-H3, 위 '사용자 할 일'. 점검 기준은 바꾸지 않음.
  - **M1 (보고)**: `hatch_motion.py` 2번 변경은 도구 담당 확인 필요, 설명서 담당은 해치 단계에 '앞 8° 들고 → 약 5 mm (4~6) 앞으로 → 위로', 동체 담당은 B 앞 멈춤 검토 → CR-H4.
  - **M2 (사용자 선택)**: 걸쇠 두 후보 표를 '사용자 할 일' 에 넣음.
  - **M3 (반영)**: DECISIONS 2026-10-11 Q10 줄 근거 날짜 정정 (2026-10-08 선례 + 2026-10-09 위임 356). 꼬리 +56.5 g 조각별 분해 (mass_cg 측정: 핀 +34.2 · 수평판 +14.9 · 서보 덮개 +4.6 · 승강타 +3.2 …) 와 rev3.9 감량 후보 → CR-W1.
  - **M4 (보고)**: 도구 담당 — `hatch_motion`·`avionics_access` 배터리 폭을 받침과 같은 `max(BAT_REAL, bat_LWH)` (91) 로. 사용자 — 배터리 폭 실측.
  - **M5 (반영)**: computeDesign 무게 줄 '배선 중계·CAN 분기 커넥터·GPS 마스트 케이블 (닫힌 동체 = 배선 통과만, …)' 로 이름만 바꿈 (60 g · x 486 그대로, 보수적 추정). GPS 몸체 = 날개 위 마스트 x 544 (밖), 대기속도 = 날개 피토 줄, 전류 센서 = 보드 내장, 전원 분배 = 배터리 옆 해치 밑 → CR-E2. avionics_access 닫힌 동체 경고 0.
  - **낮음**: L4 — `airframe_design.html` 꼬리 문구 '35%' → elevFrac 식, `design/cad/README.md` 동체·꼬리·소품 파트 이름 rev3.8 로. L5 — out/ 옛 파트 `fus_hatch`·`fus_coupler_x207`·`fus_fc_plate` STL/STEP 8개 지움, STEP 크기는 CR-X1. L7 → CR-S1. 나머지 (L1 ESC 꺼내는 순서, L2 점검 정의, L3 후류 여유, L4 `parts.js` 자석 경로·`wiring.js` ELEV_SERVO_Y 154, L6 사용자 보고) 는 각 담당 (설명서·도구·공력).
- **리비전 마감 막는 것 (태그 `cad-rev3.8`·baseline 저장 전에)**: (1) AVL 4개 다시 (공력 담당, STALE 4 → 0) (2) CR-H3 배터리 손 여유 사용자 결정 (3) SITL 21 V 조금 나빠짐 사용자 판단. 셋 끝나면 통합 담당이 verify → `verify_baseline.py save` → `snapshot_golden.py save` → 태그.
- 깨진 것 / 주의: 포드 앞 나사 x 1233.2 (계획서는 1238.4 — 개념의 pod_x0 1203.4 는 식과 다름, 식 = 등지느러미 시작 − 30 을 따름). 설명서·SITL 의 ArduPilot 문구는 CR-E1 로 [확인 필요].

### 0-z. rev3.6 다리 덮개 + 엘보·발 다듬기 · CAD 다리 항력 · 무게 다시 닫힘 (2026-10-09 낮, 통합 담당 — DECISIONS 2026-10-09 메인 세션 위임 결정, 근거 SITL_REPORT 6절 S7 · pusher2/PUSHER_TRANSITION 2-2 B · aero_report 9절)
- 한 일 (계산기): `legDrag` = 공력 담당 CAD 모양 식 (엘보 보스 R16 + 원뿔 + 안장 클램프 몸 + 캡 아치 − 붐 원, 발 원판 + 원뿔 + 보스 Ø27, L노출 = Lcant − 28) → 맨 다리 f **0.0216** m² (공력 7절과 같음, 옛 0.0190).
  입력 `legFair` 기본 **1** = 덮개 (A = 두께 20 × L노출, CD 0.10) + 엘보·발 CD × 0.4 (추정) → f **0.0054** m². `CL3D_AVL` 0.970 (실속 손계산을 AVL 에 맞춤). LEG 에 CAD 단면 값 (iface_legs.checks 가 같은지 봄), `legs.drag/fair/cadDims` 를 geom 으로 내보냄.
  덮개·다듬기 무게 = printPlan 'gear' 에 `CADCAL.legFairG` 113.2 g (CAD 실측, 옛 '덮개 4 × 16 g' 별도 줄 없앰). 닫힘 mVtol **9.2** / mPlane **7.55** (computeDesign 기본 · 입력칸 · geom.DEFAULT_INPUTS · limits.json).
- 한 일 (CAD): `iface_legs` 덮개 치수 `fairing()` (NACA 4자리 두께, t/c 0.333, 관 축 0.30c, 구멍 Ø18.4, 벽 at 관 0.8, 길이 155) · 키/홈 · 꼬리 · 모따기 상수, 점검 6줄 추가 (22/22 통과).
  `parts_small` 덮개 `gear_fair_{front,rear}_{R,L}` (vase 벽 0.45, 세워 출력, 나사 없음 — 엘보 꼬리 키(아래로, 45° 앞모서리) · 발 꼬리 키(위로)가 양 끝 홈에 → 회전 방지 = 엘보 방향),
  엘보 아래 반쪽 = 소켓 보스 뒤 꼬리 (TE = 덮개 TE x + 42, 보스 R16 · 필렛 · 원뿔 · modifier 100 % 그대로) + 클램프 몸 앞뒤 세로 모서리 45° 4 mm, 위 반쪽 같은 모따기, 발 = 보스 뒤 꼬리 + 키.
  빌드 `build_all --only small,fuselage` (배터리 칸 x 115 → 116 때문에 동체 다시): 간섭 0 · 베드 82/82 · 구멍 207 문제 0. screw_audit --strict 위반 0 (경고 6) · driver_path --strict ok 137 막힘 0 · mass_cg 총 8316 g (계산기 8323), CG 통과 (앞 3.2 · 뒤 17.8). lite STEP 72.6 MB.
- 결과 (계산기, 모두 추정): 닫힘 9.2 kg (추정 8.32 × 1.10), T/W **1.73 / 1.57** (≥ 1.7 / 1.55), 호버 스로틀 0.58, 천이 가속 **0.95 / 0.83 m/s²** (20.6 m/s, < 1 경계 미달), 순항 추력 여유 **×1.68**,
  비행거리 **53.9 km** (순항 40.5 분, 맨 다리면 약 33 km), L/D max 8.3, 실속 **15.88 m/s** (×0.970 뒤, > 약 15.5). 출력물 계산기 2637 · CAD 2650.5 g.
- 남은 일 / 사용자 결정: 출력물 관문 2.55 kg 초과 100 g (관문 올림 / 엘보 꼬리를 얇은 판으로 약 −23 g / 다른 감량), 천이 기준 T1 (≤ 12 s @ 21 V) vs 약 18 s · 푸셔 AT4120 KV560 (CHANGE_REQUESTS), 실속 15.88.
  엘보 무게 +8.7 g/개 중 약 5 g 은 mass 모델 (gyroid_mass 의 modifier 상한 = 부피 − 셸) 이 꼬리 부피만큼 modifier 몫을 더 세는 것 — 보수적 상한, 슬라이스로 확인할 것.
  설명서 담당: 덮개 조립 순서 (덮개 → 관 → 엘보 키 → 발 키 → 발 홈 나사), 덮개 출력 (벽 1 · 위아래 0 · 채움 0), 엘보 꼬리. 공력 담당: AVL 9.2 kg · 덮개 f 0.0054. SITL 담당: 9.2 kg 덮개 모델 재확인 (선택).
- 깨진 것: verify 새 FAIL 1 (출력물 관문). 덮개 CD 0.10 · 다듬기 ×0.4 · 덮개 착지 내구성은 시험 없음 (추정).

### 0-y. rev3.5b 위임 관문 · 무게 다시 닫힘 (2026-10-09 오전, 통합 담당 — DECISIONS 2026-10-09 위임 결정, limits.json 은 ac41555)
- 한 일: computeDesign `REQ3.TWsag` 1.6 → **1.55**, `printGateG` 2500 → **2550** (주석 · 판정 문구에 DECISIONS 2026-10-09). cadlib `PRINTED_GATE_G` 2550, 모듈 관문 nodes 185 → **186** (실측 185.2), 꼬리 대안 관문 355 → **356** (실측 355.8) — 사용자 승인 방식 (실측 + 약 0).
  닫힘 mVtol 9.0 → **9.05** / mPlane 7.45 (computeDesign 기본 · 입력칸 · geom.DEFAULT_INPUTS · limits.json requirement_mVtol_kg). geom_2050.json 다시 만듦 — 형상 변화 없음 (배터리 x 268 그대로, 응력·하중 숫자만 +0.5 %) → CAD 다시 빌드 안 함.
  screw_audit --strict 위반 0 (경고 6) · driver_path --strict ok 137 막힘 0 · mass_cg 총 8199.2 g, 출력물 2537.4 g ≤ 2550, CG 통과 (앞 3.2 · 뒤 17.8). 모듈 모두 관문 안 (날개 1168.8/1170 · 동체 496.5/515 · 꼬리 355.8/356 · 노드 185.2/186 · 소품 331.1/340).
- 결과 (계산기, 추정): 닫힘 9.05 kg (추정 8.20 × 1.10), T/W **1.75 / 1.59** (≥ 1.7 / 1.55), 호버 스로틀 0.57, 천이 가속 **0.61 / 0.49 m/s²** (< 1, 필수 조건 미달 그대로), 비행거리 **36.7 km** (순항 28.2 분), 실속 15.51 m/s.
- 남은 일: 천이 가속 < 1 (rev3.4b 부터, 푸셔 천이 조사 306b882), 실속 15.51 경계 (공력 담당 AVL 9.05 kg 다시 해석 — 지금 AVL 은 8.9 kg), 모듈 관문 합 2567 > 2550 (전체 관문은 실측 합으로 판정, 정보), 다음 빌드 때 manifest STALE 해소.
  설명서 담당·공력 담당 남은 일은 0-x 그대로.

### 0-x. rev3.5 FEA 반영 (2026-10-09 오전, ROUND-2 CAD 통합 담당 — CHANGE_REQUESTS 'FEA 반영 묶음', 근거 design/fea/FEA_REPORT.md 74b6cb5)
- 한 일 (계산기): LEG.tube Ø18/16 · LEG.bossR 16, 핀 스파 최소 Ø10/8 (FIN_SPAR_MIN_D), 바깥 스파 LenO = yEnd − (LenC/2 − insO) = 639 (겹침 이음, 옛 558 은 모델링 오류),
  단단한 착지 줄 = FEA 값 (붐 177 · 설계 99 · 다리 Ø18 212 MPa, 옛 에너지법 330/435 는 참고만), vElbow 모델 bossR, '구조의 6 %' → hwFrac 문구, SERVO_CLASS 주석 문구,
  CADCAL small 331.1/513 · nodes 185.8/241, 닫힘 mVtol **9.0** / mPlane 7.45 (geom.DEFAULT_INPUTS 같이).
- 한 일 (CAD): `iface_legs` BOSS_R 16 · CONE_FILLET 4 (회전체 단면) · PRINT_ORIENT 'X' (엘보 아래 반쪽 = 클램프 앞끝 면 베드, 소켓 축이 층 평면 안, 평평한 티어드롭 소켓 지붕 · 45° 용골 · 귀/패드 베드까지) ·
  보스·필렛·원뿔 modifier 100 % · 강철 M3×12 나사 핀 2개/엘보 (x = 다리 x − 14, 붐 아래 ±45°, 인서트는 홈 쪽에서, 끝 = 붐 안쪽 + 0.2) · 발 보스 13.5 (Ø18.2 소켓 벽 4.4).
  `iface_boom` 구멍 8개 (legF/legR _o·_i ±45°, hole_dir), 지그 J-legF → 45° 안내 쌍 J-leg45 (표시선 + 눈금 창, parts_small 덧살), 시편 토크 0.2 N·m · 모멘트 시편 문구.
  `iface_wing_node.cap_bottom` 홈 밑 다리 7.0 (카운터보어 5.3, M3×20 물림 그대로), CAP_TORQUE_NM 0.2, MAIN_CLAMP_LONG (56 mm · 나사 6, 기본 꺼짐 · 빌드 안 해 봄). 노드 캡 모따기 6.5 + x 끝 4.
  날개 참조 바깥 스파 y 287~926. `tools/screw_audit` · `mass_cg` reverse 인서트, mass_cg 가 CAD 나사 기록이 있으면 계산기 '나사·열압입 인서트' 줄을 뺌 (중복 약 180 g 해소 → 총 8199 g = 계산기 8199). 소품 관문 (330, 340).
  동체: 배터리 x 1 mm 이동으로 해치 턱 불리언이 틀려 코 조각이 꽉 참 (3.5 kg) → `parts_fus_hatch` 작업 구간 끝을 로프트 단면에서 ≥ 1 mm 떨어뜨림, `parts_fus_shell.b_op` 에 부피 검사 (cut 결과 > 입력 · common 결과 > 입력이면 재시도/대체).
  빌드: build_all 전체 + --only fuselage,nodes + --only fuselage → 간섭 0 · 베드 78/78 · 구멍 207 문제 0. screw_audit --strict 위반 0 (경고 6) · driver_path --strict 막힘 0 (ok 137) · mass_cg 총 8199 g, CG 통과 (앞 3.2 · 뒤 17.8). lite STEP 70.3 MB.
- 결과 (계산기, 추정): 닫힘 9.0 kg, T/W **1.76 / 1.601**, 천이 가속 0.62 / 0.50 m/s² (< 1, rev3.4b 부터), 비행거리 **36.9 km** (순항 28.4 분), 출력물 계산기 2523 · CAD 2537.4 g.
  모듈 (CAD): 날개 1168.8 · 동체 496.5 · 꼬리 355.8 (대안 관문 355 를 0.8 넘음, 핀 스파 Ø10 소켓) · 노드 185.2 (관문 185 를 0.2 넘음) · 소품 331.1.
- 남은 일 (사용자 결정): (1) 출력물 관문 2.5 kg 초과 37 g — 관문 약 2.55 kg / BOSS_R 15 (FEA 대안, 약 −19 g) / 다른 모듈 감량. (2) 무게 닫힘 9.0 (여유 9.8 %) vs 9.05 (T/W 끝 1.592). (3) 노드·꼬리 모듈 관문 1 g 미만 초과.
  설명서 담당: 3-8b/3-8c (강철 핀 · 인서트 홈 쪽 · J-leg45 · 토크 0.2 · 다리 Ø18 · 엘보 눕혀 출력), build_guide 의 SERVO_CLASS 문구. 공력 담당: AVL 9.0 kg · 다리 Ø18 항력. FEA 담당: 노드 캡 PLA 핀도 강철 핀으로 할지 (FEA 6절 C '공통').
  DECISIONS 에 넣을 줄 (사용자): `2026-10-09 | rev3.5 FEA 반영: 엘보 보스 R16·눕혀 출력·강철 M3×12 핀 2, 노드 캡 다리 7 mm·토크 0.2 N·m, 핀 스파 Ø10, 다리 Ø18, 바깥 스파 639 | FEA 74b6cb5 여유 < 1 항목`
- 깨진 것: verify 새 FAIL 2 (위). 56 mm 노드 클램프 안은 날개 창과 함께 빌드해 본 적 없음.

### 0-w. rev3.4b 감량 · 무게 닫힘 · 다리 항력 (2026-10-09 새벽, TRACK A 통합 담당 — 사용자 위임 "알아서 개선")
- 한 일 (계산기 computeDesign): (1) 서보 무게를 조종면별로 — 옛 모델은 보조익 토크(4.67 kg·cm)로 서보 5개 모두 40 g급 (CAD 칸 30×12.5×30 / 23.5×10×24 에 안 들어감).
  지금 보조익 25 g급 (KST X10 Mini 23 g · 30×10×30 · 5.5 kg·cm @6V, https://www.buddyrc.com/products/kst-x10-mini-digital-servo-8-4v-0-09s-7-5kg-cm-104oz-in), 꼬리 13 g급 (KST X08 Plus 9 g 3.85 kg·cm @6V, https://servodatabase.com/servo/kst/x08-plus) → 225 → 114 g.
  `servoG` 는 modules/parts.js 서보 표 열쇠라 옛 값 유지 (설명서 담당이 servoAilG·servoTailG 로 바꿀 것). (2) 나사·인서트 = 구조 × `CADCAL.hwFrac` 5.5 % (CAD 178.8 g ÷ 3266.4 g) — 옛 6 %.
  (3) 리프트 ESC AIR 40A 26 g (https://uk.robotshop.com/products/t-motor-40a-air-multirotor-esc, 옛 추정 28). (4) `HARD.Vs` 15 → `REQ3.Vs` 15.5 (DECISIONS 2026-10-08 반영 누락 — 스윕 stall 판정).
  (5) 붐 다리 항력 (공력 담당 302f791 요청): `fParts.gear` = 4·(1.0·D·L노출 + 0.9·A엘보 + 0.8·A발) = 0.0174 m² (옛 0.0034), 다리 높이 계산을 항력 극선 앞으로 옮김, 입력 `legFair` (기본 0) = 관 유선형 덮개 평가용.
  (6) 이름 '붐 다리 엘보 … (PLA 출력물)' — mass_cg 가 CAD gear_* 와 겹쳐 세던 것 (rev3.4 8607 g 에 +180 g) 해소. CADCAL small 289.1 → 262.7.
- 한 일 (CAD): `iface_legs` · `parts_small` 엘보 위 반쪽 = 붐 위 아치 (벽 3.9, 100 %) + 나사 날개판 8 (M3×20 → **M3×12**, 물림 6.2, 머리 밑 4.8 · r 5 100 %) — 착지 하중은 아래 반쪽 → 붐 바닥으로 바로 가고 cap 은 조임·되튐만 받음. 19.8 → **13.2 g × 4**.
  전체 `build_all.py` (3543 s) + 서보 무게로 CG 가 앞으로 와 배터리 x 241 → **268** (동체 해치·트레이 다시 만듦, 배터리 칸 안) → `--only wing,nodes,tail` (2300 s, 항력 수정 뒤 geom 시각 맞춤). 간섭 0 · 베드 78/78 · 구멍 199 문제 0.
  screw_audit --strict 133 위반 0 (경고 6) · driver_path --strict ok 133 막힘 0 · mass_cg 출력물 **2464.2 g** (전 2493.1), CG x 494.0 통과 (앞 3.2 · 뒤 17.8). lite STEP 69.0 MB.
- 결과 (계산기, 모두 추정): 추정 8.09 kg → 닫힘 **8.9 kg** (여유 1 g — 다음 변화에 8.95 로 넘어가도 T/W 끝 1.61), T/W **1.78 / 1.62**, 출력물 2452 g.
  다리 항력 반영: L/D 8.95 → 6.18, 비행거리 61.4 → **39.3 km** (순항 30.5 분), 천이 가속 **0.70 / 0.58 m/s² (< 1, 필수 조건 FAIL)**, 순항 추력 ×1.31.
  관 덮개 (legFair 1, 4 × 16 g 추정): f 0.0083 · 닫힘 9.0 kg · T/W 1.76 / **1.601** · 41.9 분 · **50.8 km** · 천이 0.95 / 0.83 (여전히 < 1) — CAD 에 안 넣음 (메인 세션 결정).
  발·엘보 줄이기 효과는 작음 (발 몫 0.0030, 엘보 0.0043 m²), 다리 길이는 푸셔 여유 40 (단단한 착지 뒤) 가 정함.
- 모듈 무게 (모델, 전 → 후): 날개 1160.8 → 1160.8 (관문 값 1169) · 동체 498.8 → 496.3 · 꼬리 353.6 → 353.6 · 노드 182.8 → 182.8 · 소품 289.1 → 262.7 (관문 200 OVER, rev3.4 부터).
  꼬리 · 동체 · 노드는 손대지 않음: 꼬리는 rev3.3 리뷰 결론 (240 은 강도 손해 없이는 불가, 남은 안 = 채움 0 % / 외피 0.40 — 강도·출력 위험), 노드는 착지 짝힘 재계산 전 (0-v 남은 일 4).
- 남은 일 / 깨진 것: mass_cg 가 computeDesign '나사·열압입 인서트' 179 g 을 CAD 나사 173 g 과 겹쳐 셈 (mass_cg 8263.6 g 중 179 g 중복, 실제 약 8085 g) — `design/cad/tools/mass_cg.py` skip 목록 고침은 이번에 권한 거부 → CAD 점검 도구 담당/사용자.
  계산기 항목 이름 '구조의 6 %' 문구는 낡음 (값은 5.5 %) · 주석의 `SERVO_CLASS` 가 ArduPilot 이름 오탐 WARN — 다음 계산기 수정 때 (지금 고치면 geom 시각이 바뀌어 다시 빌드).
  CADCAL fus 는 494.0 그대로 (지금 CAD 496.3 − 피토 4.8 = 491.5, −2.5 g 보수). build_guide.html 안 computeDesign 사본·modules/parts.js 서보 표는 설명서 담당.
  DECISIONS 에 넣을 줄 (사용자): `2026-10-09 | 엘보 위 반쪽 = 아치 + 날개판 M3×12, 서보 무게 조종면별 (보조익 25 g · 꼬리 13 g급), 다리 항력 0.0174 m² | 무게 닫힘 8.9 kg (T/W 1.62), 천이 가속 0.70 미달은 결정 대기`

### 0-v. rev3.4 붐 다리 착륙장치 (2026-10-08 밤, 통합 + 소품 + 동체 담당 한 작업 — REQUIREMENTS 착륙장치 줄, DECISIONS 2026-10-08)
- 한 일: computeDesign `I.gear` 기본 'legs', `LEG` (클램프 40 · 틈 2 · 소켓 40 · 발 6/20 · 다리 Ø16/14 · 여유 40 · 1.5 m/s) — 다리 x = 모터 x ± (마운트 윗판 반 34 + 2 + 20) = **27 / 945** (모터 사이 쪽).
  붐 착지 응력 (4g×1.5 = 131 N/다리, 노드 클램프 외팔보) 을 boomOK 에 넣음 → 앞 134.5 · 뒤 117.1 MPa ≤ 150 (붐 Ø25/23 그대로). 땅 z = 푸셔 끝 − 40 − 단단한 착지 처짐 → **−185**, 다리 관 **218 × 4**.
  출력물 계획 · 카본 · 무게 항목 · 검증 줄 (지지 사각형 · 단단한 착지 푸셔 여유 · 동체 여유 · 다리 굽힘) · CADCAL (fus 494.0/468, small 289.1/439). `modules/parts.js` 다리 K.gear, `flight.js` 다리 x.
  `iface_legs.py` (새), `iface_boom` 붐 구멍 6 (legF 앞끝 104 · legR 뒤끝 409.8) + 지그 부싱 J-legF (legR 은 표시선 + J-node), `parts_small` 엘보 8 반쪽 + 발 4 (block 벽 3 + 5 %, 소켓·안장·인서트·핀 modifier 100 %, 서포트 없음) · 카본 다리 참조 4 · 지그 글자 LEGF,
  `parts_fus_internal` 착륙장치 보스 8 · 반 격벽 2 지움 (`fus_common.frame_x` 빈 목록). 빌드 small · fuselage · nodes → 조립 간섭 0 · 베드 78/78 · 구멍 200 문제 0.
  screw_audit --strict 133 위반 0 (경고 14 → 6) · driver_path_check --strict ok 133 막힘 0 · mass_cg 전체 **8607 g** (전 8414, +193), 출력물 **2493.1 g** ≤ 2500 (소품 289), CG x 494.0 통과.
  설명서 3-8b (붐 구멍 6) · 3-8c (붐 다리 조립 · 조임 · 주의) 새로, `build_guide.html` 다시 만듦. 보기용 STEP `design/cad/out/quadplane_assembly_lite.step` (68.9 MB). 그림 `design/cad/out/img/gear_legs_iso.png`, `gear_legs_side.png`.
- 여유: 푸셔 끝 ↔ 땅 65.1 (단단한 착지 붐 처짐 22.2 뒤 약 42.9, 추정), 동체 바닥 ↔ 땅 114, 다리 간격 918 × 730.
- 남은 일 (사용자 결정): (1) 무게 닫힘 9.05 kg 로 다시 닫을지 (verify FAIL). (2) 단단한 착지 상한 추정 — 다리 4개 330 · 한쪽 끝 2개 435 MPa (카본 350 넘음, 다리·발 눌림 무시) → 착지 속도 제한 Q_LAND_FINAL_SPD ≤ 0.5 · 낙하 시험. (3) 엘보 비틀림 = 핀 Ø3.2 1개 + 마찰 (개념 3절). (4) 노드 클램프 짝힘 (단단한 착지 약 1330 N, 추정) — 노드 담당 재계산. (5) 롤랩 Ø16/14 강도 [확인 필요].
  DECISIONS 에 넣을 줄 (사용자가 적거나 지시): `2026-10-08 | 붐 다리 x 27 / 945 (모터 마운트 윗판 안쪽, 클램프 40), 땅 z −185, 다리 Ø16/14 × 218, 엘보 = 두 반쪽 안장 + 핀 | 붐 응력 ≤ 150 · 푸셔 여유 ≥ 40 (단단한 착지 뒤)`
- 깨진 것: verify 새 FAIL 1 (무게 닫힘). `design/cad/concepts/boom_legs/render_legs.py` · `img/` 가 이 작업 중 없어짐 (이 작업이 지운 것 아님 — 개념 폴더는 커밋 안 됨).

### 0-u. rev3.3b 날개 3 % 다시 빌드 · 점검 · 닫힘 (2026-10-08 저녁, 통합 담당 + 빌드 + CAD 점검 도구) — 끝, 태그 cad-rev3.3
- 한 일: `build_all.py --only wing` (625 s, 모두 통과) → screw_audit --strict (125, 위반 0, 경고 14) · driver_path_check --strict (ok 125, 막힘 0) · mass_cg → verify PASS → `verify_baseline.py save`.
  날개 오른쪽 10파트 3 % 슬라이스 → `out/slice_wing3.json`. `build_all.py` print_list: 날개 3 % 문구, 슬라이스 STALE 표시, 낡은 피토판 표 뺌. README 3 % 문구 · 무게. lite STEP 다시 (92.2 MB).
- 결과 (모델 추정): 날개 1168.8 (관문 1170) · 슬라이스 1124.3, 출력물 **2398.2 g** ≤ 2500, 전체 8414 g, CG x 494.0 통과.
  닫힘 8.9 kg T/W 1.78 / 1.62, CAD 출력물로 다시 닫으면 8.95 kg 1.77 / 1.61 (기준 1.7 / 1.6 통과). 자세히: `design/cad/reviews/rev3_3_integration_build.md` 5절.
- 남은 일: 공력 — AVL 8.9 kg (STALE 3). 리뷰 — 3 % 외피 강도 (O1 시험 출력 T0~T3). 사용자 — 실속 15.43 > 15, 모듈 관문 밖 동체 512 > 500 · 꼬리 353.6 > 320, 날개 관문을 모델(여유 1.2 g)로 볼지 슬라이스로 볼지.
  다른 모듈 슬라이스 값 10-05 (print_list 에 STALE 표시). 설명서 `wiring.js` · `build_guide.html` 의 "5 %" 문구는 각 담당.
- 깨진 것: 없음.

### 0-t. rev3.3b 날개 자이로이드 3 % (2026-10-08, 통합 담당 — DECISIONS 2026-10-08) — 공용 파일 끝, 날개 모듈 다시 빌드 대기
- 한 일: computeDesign `wingInfill` 기본 5 → 3 (입력칸 기본도 3), `CADCAL` 을 rev3.3 통합 빌드 (mass_cg 2026-10-08T13:25, 2600.8 g) 로 다시 맞춤 —
  날개 계수는 채움 % 표 `kWing` (5 % 1335.0/1276, 3 % 1117.5/1037, 사이 보간), 동체 507.2/513 · 꼬리 353.6/310 (조종면 modifier 포함) · 노드 182.8/241 · 소품 181.0/398.
  `cadlib.SLICER_PROFILES["wing"].infill` 0.05 → 0.03 (parts_wing 이 이 값을 읽음), 날개 관문 `MASS_BUDGET_G["wing"]` (1300, 1375) → **(1155, 1170)**,
  합 검사 `== 2500` → `≤ 2500` (줄인 205 g 은 다른 모듈에 안 나눔, 전체 관문 2500 은 budget_report 가 그대로 판정). 닫힘 **8.9 / 7.3 kg** (geom.DEFAULT_INPUTS · limits.json · HTML 기본값), geom_2050.json 다시 만듦, `rev_freeze save rev3.3b`.
- 날개 3 % 기대 무게 1153.9 g (−217.5) = 같은 manifest 날개 20 파트 gyroid_mass 분해를 f_eff 0.0433 로 다시 계산한 값 (빌드 아님, 추정). 관문 여유 약 16 g (1.4 %).
- 결과 (계산기, 모두 추정): 출력물 **2385 g** (CAD 기대 2383, < 관문 2500 · 목표 2300 초과) · 닫힘 8.9 kg (추정 8.09 × 1.10; verify autoMass 8.85) ·
  T/W **1.78 / 1.62** (기준 1.7 / 1.6 통과, 전 1.75 / 1.58) · 실속 **15.39 m/s** (> 15, 여전히 FAIL, 전 15.56) · 비행거리 **61.4 km · 비행 50.5 분** (순항 47.6) · 배터리 x 241 · 천이 가속 1.12 / 1.00 m/s².
  CAD 기대 전체 8634 − 218 ≈ 8417 g 기준이면 T/W 약 1.88 / 1.71 (추정).
- 남은 일: 날개 담당 — `parts_wing.py` 문구 "자이로이드 5 %" (8 · 73 · 116 · 129 · 885 · 1068 줄) 를 3 % 로, 너클·혀 modifier 가 3 % 에서 외피 지지 충분한지 확인 → 날개 다시 빌드 · 슬라이스 무게 확인.
  리뷰 담당 — 3 % 외피 지지·국부 강도 (CHANGE_REQUESTS "날개 채움 3 %"). CAD 점검 도구 — mass_cg 다시 (design_mVtol 8.9). 공력 — AVL 8.9 kg.
  여전히 남은 관문 밖: 꼬리 353.6 > 320 · 동체 512 > 500 (모듈 관문), 실속 15.39 > 15.
- 깨진 것: 없음 (verify 새 FAIL 0). out/ 날개 파트는 아직 5 % 빌드.

### 0-s. rev3.3 통합 빌드 (2026-10-08, 통합 담당 + 빌드 + CAD 점검 도구) — 묶음 반영 끝, 무게 관문 사용자 결정 대기
- 한 일: 공용 파일 — 꼬리 대안 관문 켬 (`cadlib.MASS_GATE_FALLBACK_ACTIVE = ("tail",)`), 무게 장부 하나로 (`cadlib.entry_mass_g` = est + `meta.modifier_extra_g`; budget_report · print_list · mass_cg 같은 값, 꼬리 리뷰 D4),
  `export_part` light modifier 이중 계산 상한, `iface_pitot.COVER_SCREW_IN` 6.2 · `BAY_MOUTH_CHAMFER` 0.4 (날개 리뷰 D1·D2), `tools/step_lite.py` 숫자 지우던 치환 버그 고침 + 꼬리 핀 단순화.
  `build_all.py` 전체 (2720 s) → screw_audit --strict (125, 위반 0, 경고 14) · driver_path_check --strict (ok 125, 막힘 0) · mass_cg → verify. 자세히: `design/cad/reviews/rev3_3_integration_build.md`.
- 결과 (모델 추정): 날개 1371.4 / 1375 GATE · 동체 512.0 / 500 OVER · 꼬리 353.6 / 320 OVER · 노드 182.8 / 185 GATE · 소품 181.0 / 200 OK → **출력물 2600.8 g > 2500**.
  전체 8634 g, CG x 494.0 (배터리 x 240.7, 앞 여유 3.2 · 뒤 17.7), 간섭 0 · 베드 위반 0 · 구멍 163 문제 0. T/W (추정) 닫힘 9.1 kg 1.75 / 1.58, CAD 8.63 kg 약 1.84 / 1.67.
- DECISIONS 에 넣을 줄 (사용자가 적거나 지시): `2026-10-08 | 꼬리 무게 관문 대안 320 g 적용 (cadlib.MASS_GATE_FALLBACK_ACTIVE) — 꼬리면 자이로이드 3 % 시도 뒤 353.6 g | 사용자 "전부 추천대로" (rev3.3 묶음), 240 못 맞춤`
- 태그 `cad-rev3.3` 안 붙임 (출력물 > 2.5 kg, 닫힘 기준 T/W 배터리 끝 1.58 < 1.6). 기준선 저장 안 함.
- 사용자 결정: (1) 출력물 2601 > 2500 — 꼬리 (대안 320 대비 +34) · 동체 (+12) 줄이기 또는 관문 조정, (2) 꼬리 관문 약 355 여부, (3) 노드 D4 첫 층 옆벽 1.4 · D2 보스 r 4.5 기록.
- 남은 일: 리뷰 담당 (날개 재검토 · 꼬리 봉 웹 G-code · 이 빌드 판정), 공력 AVL 9.1 kg, 통합 (조립 구멍 실측 클램프 인서트 4개 중 3개만 — 노드 D7, manifest 외형 크기 — 동체 D6, 착륙장치 볼트 짝 인서트 8).
- 보기용 STEP: 전체 `design/cad/out/quadplane_assembly.step` (545 MB), 가벼운 `design/cad/out/quadplane_assembly_lite.step` (92.2 MB, B-스플라인 제어점 줄임 0.3 mm, 101 솔리드, 다시 읽기 정상 — 둘 다 git 제외). 옛 lite (10-06) 는 자릿수 자르기 버그로 깨진 파일이었음.
- 깨진 것: verify FAIL 1 (위 무게). `out/step/tail_fin_R/L.step` 각 200 MB 가 git 추적 중 (100 MB 규칙 위반, rev3.2 부터) → 이번 커밋에서 뺌, `.gitignore` · 추적 해제는 사용자 결정.

### 0-r. rev3.3 통합 (2026-10-08, 통합 담당) — 공용 파일 끝, 모듈 반영 대기
- 한 일: (1) computeDesign 출력물 = 부피 모델 × 모듈별 CAD 보정 계수 `CADCAL` (출처 out/mass_cg.json 2026-10-07T22:41 · slice_rev3_1.json, 계수 뜻은 airframe_design.html 주석) + 피토 (출력물 41 g · 구입품 71 g, 입력 `pitot` 기본 1).
  옛 원인: 날개 밖 "예산 880 g" (측정값 아님) 이 부피 모델을 ×0.62 로 줄였고 실측은 ×0.82 → +16 %. 지금 계산기 2534 g (피토 포함) / 2493 g (피토 없음) 대 CAD 2493 g.
  `REQ3` 목표 2300 · 관문 2500, `printG` 기본 0 (= 보정 모델). 배터리 x 목표를 30 % MAC → `xCGfly` (REQUIREMENTS) 로 — 보정 뒤 30 % MAC 기준이면 배터리 칸이 33 mm 앞으로 가던 것, 지금 x 257 (CAD mass_cg 257.4 와 같음), 칸 105–410 (전 111–416).
  (2) `cadlib.MASS_BUDGET_G` 날개 1300/1375 · 동체 450/500 · 꼬리 200/240 · 노드 160/185 · 소품 190/200 (합 2300/2500, assert), `printed_gate()`, 꼬리 대안 관문 320 (`MASS_GATE_FALLBACK_ACTIVE` 비어 있음), `budget_report` 가 `_selftest` 파트 빼고 전체 관문 = 2500.
  (3) `iface_wing_node.CAP_SCREW_DY` 18 · `CAP_INSERT_CHAMFER` 1.0 (주·뒤 캡 나사 8개 y ±18, 분할면 홈 벽 2.0), `iface_boom` 시편 나사 y · 반폭 22.5, `iface_pitot.PITOT_DEFAULT_ON` + `enabled()`.
  (4) 닫힘 다시: **9.1 / 7.5 kg** (추정 8.25 × 1.10) — geom_2050.json · geom.DEFAULT_INPUTS · limits.json `requirement_mVtol_kg`. 형상 변화는 배터리 칸뿐 (스파·붐 튜브 같음).
- 결과 (닫힘 9.1 kg, 모두 추정): T/W **1.75 / 1.58** (기준 1.7 / 1.6 — 배터리 끝 FAIL), 실속 **15.56** (> 15 FAIL, 전 15.08), 비행거리 **59.5 km · 48.4 분**, 출력물 2534 > 관문 2500 (피토 포함).
  꼬리가 240 이면 출력물 2470 · 닫힘 9.0 · T/W 1.76 / 1.60 (통과선). 피토 없으면 2493 · 8.95 · 1.77 / 1.61.
- 모듈 담당에게 (보고서로 넘김, 파일은 안 고침):
  - 날개 `parts_wing.PITOT_ON` → `iface_pitot.enabled("WING_PITOT")`, 동체 `parts_fus_shell.PITOT_ENTRY` → `iface_pitot.enabled("FUS_PITOT")` (기본 켬, 환경변수 0 이면 끔). 날개 관문 1375.
  - 노드 `parts_nodes.CAP_INSERT_CHAMFER` 0.5 → `IF.CAP_INSERT_CHAMFER` (1.0). 나사 y 는 `node_clamps()` 에서 자동 18, `low_half_w` 22.5. 관문 185.
  - 꼬리: 꼬리면 자이로이드 3 % 시도 → 결과 보고 (240 못 맞추면 통합 담당이 대안 320 켬, 그때 전체 2500 을 지키려면 다른 모듈 −80 g).
  - 착륙장치·동체: 하중이 mVtol 따라 +6 % (착지 503 → 536 N, `iface_gear`), 배터리 칸 x 105–410.
  - CAD 점검 도구: `mass_cg.py` 다시 실행 (design_mVtol 9.1, 피토판 구입품 포함 여부). 공력: AVL 을 9.1 kg 로.
- 남은 일: 위 모듈 반영 → `build_all.py` (피토판이 out/ 기본) → mass_cg · screw_audit · driver_path → verify, `verify_baseline.py save` 는 그 뒤.
  T/W 배터리 끝 1.58 · 실속 15.56 · 출력물 2534 > 2500 은 사용자 판단 필요 (꼬리 240 달성이 셋 다 푸는 가장 가까운 길, 추정).
- 깨진 것: 없음 (out/ 파트는 아직 rev3.2 — manifest STALE).

### 0-n. 노드 클램프 개선 N1~N3 + 붐 드릴 지그 (사용자 승인 2026-10-07) — 모듈 · 설명서 반영 끝, 결정 2건 대기
- 통합 (2026-10-07 저녁): 노드 `9ee7719`, 소품 `b7eabc8` 뒤 `build_all.py --only nodes,small` (897 s, 꼬리 parts_tail 단독 실행이 끝난 뒤). 간섭 0, 베드 70/70, screw_audit 121 위반 0, driver_path 121 막힘 0, mass_cg 다시 실행.
  노드 모듈 183.0 g > 관문 180 (`build_fail: ['nodes']`, 관문 그대로 — 옛 179.8 g 은 계산 오류, 실제 약 183). 출력물 합 2481 g → verify 새 FAIL `CAD 출력물 대 computeDesign ±15 %` (+15 %, 꼬리 290 g 포함) + `mass_cg` (관문). 구멍 실측 12개 = 클램프 인서트 모따기 0.5 ≠ REQUIREMENTS 1.0 (CHANGE_REQUESTS 충돌 줄).
- 설명서 (`modules/assembly.js` 3-8b, `flight.js` 비행 전 점검): 시편 시험(틈 0.3/0.8/1.2, 캡 바닥 닿지 않고 돌지 않는 가장 작은 틈, 파손 토크 × 0.5 상한) · 드릴 지그 순서 · Ø3.5 HSS · 버 제거 · 3D 프린트용 인서트 · 첫 층 퍼짐 0.15 · 캡 브리지 · 배선은 붐 위쪽 · 0.25~0.35 Nm(추정) · 표시선 · 재조임(첫 비행 다음 날, 5~10회마다) · PLA 쪽 고정제 금지 · M4 예외 · 모터 정렬 1° ≈ 8 mm. 구매·공구표(토크 드라이버, Ø3.5 날, 필러 게이지, 페인트 마커), 고무 테이프 삭제. `build_guide.html` 다시 만듦. `cad/README.md` 노드·도구 줄.
- 사용자 결정 대기: (1) 노드 무게 관문 180 유지 + 줄이기(`MOD_BOSS_R` 4.5 → 178.8 g, 강도 손해) 또는 관문 조정, (2) 인서트 모따기 0.5 예외 대 N4. 꼬리 워크플로 끝난 뒤 out/ 전체 STALE 재실행.
- 한 일 (통합 담당): `iface_wing_node.py` — `CLAMP_SPLIT_GAP` 1.0 (시편 0.3/0.8/1.2, 조인 뒤 남는 틈 추정 0.8), 붐 홈 `boom_groove_d(g)` = 실측 지름 입력
  (`BOOM_OD_MEASURED` 또는 환경변수 `CAD_BOOM_OD_MEAS`; 실측 전 25.0 + 0.2, 실측 후 + 0.1 — 재는 법은 주석), 회전 방지 핀 `anti_rot_pin(g)`
  (주 캡 홈 바닥 x 473.75, Ø3.2 × 붐 벽 + 1 = 2.0, 끝 0.5 모따기, 둘레 100 %), 뒤 캡 나사 2 → 4 (x = xRear ± 7, y ±17; 주 4 그대로 — 여유 뒤 1.39 → 2.77, 주 3.21).
  새 `iface_boom.py` — 붐 구멍 4개 (앞끝 마개 6.0 · 노드 537.75 · 꼬리 포드 뒤끝에서 139.39 / 25.0, 모두 아래 벽 Ø3.5, 붐 길이 1431.8),
  드릴 지그 사양 (끝 멈춤판 기준 부싱 J-nose 6 · J-tail2 25 · J-tail1 139.39 · J-node 82.19, 153 × 50 × 43.5, 출력 안내 구멍 Ø3.7, 황동 라이너 선택), 붐 받침 2,
  드릴 순서 (`drill_procedure`), 틈 시편 3종 + 핀 시편 1 (`coupon_set`), 점검 `checks(g)` 12/12.
- 확인: `parts_nodes.build()` 를 메모리에서 돌려 뒤 클램프·캡 나사 4개, 간섭 0 (파일 안 씀). verify PASS 38 · FAIL 1 (기준선 mass_cg) — 이전과 같음.
- 남은 일:
  - 노드 담당 (`parts_nodes.py`): `CAP_GAP` → `IF.CLAMP_SPLIT_GAP`, 붐 홈 `cl.BORE_CLR` → `IF.boom_groove_d(g)`, 주 캡에 `IF.anti_rot_pin(g)` 핀 + modifier,
    `NOSE_SCREW_X` → `iface_boom.BOOM_NOSE_HOLE_FROM_END`, 붐 참조 솔리드에 구멍 4개(선택), 시편 `iface_boom.coupon_set` → `design/cad/out_tools/`. 빌드는 `build_all.py --only nodes`.
  - 소품 담당 (`parts_small.py`): `iface_boom.drill_jig(g)` → `tool_drill_jig_foot` · `tool_drill_jig_block` · `tool_boom_stand` (`out_tools/`, 기체 무게·출력 목록 밖).
  - 설명서 담당: 드릴 순서 · 시편 시험 · 조임 0.25~0.35 Nm · 풀림 표시선 · 재조임 · PLA 쪽 나사고정제 금지 (CHANGE_REQUESTS 노드 클램프 개선 4번째 줄).
  - 시편 결과 뒤: `CLAMP_SPLIT_GAP`, `BOOM_OD_MEASURED` 값을 다음 리비전에서 확정. N4 (인서트 ↔ 홈 벽 2.3) · N5 (출력 방향) 는 손대지 않음.
- 깨진 것: 없음. out/ 는 아직 옛 클램프 (뒤 나사 2, 틈 0.3) — 노드 다시 빌드 전까지 `parts_nodes.loads` 는 새 iface 값(4개)으로 계산됨에 주의.

### 0. 양쪽 날개 피토 2개 (CR-P1, rev3.3 대기) — 피토판 통합 · 설명서 (2026-10-07, 통합 + 설명서 담당)
- 한 일 (통합): 날개(8c21f51)·동체(4659cc0) 리뷰 수정 반영. `iface_pitot` 에 날개 7.4 요청값 (관 끝 446 · 멈춤 턱 Ø8.4 · 칸 안쪽 벽 698 · 지붕 = 윗면 − 2 · radial 바브 · 튜브 수평 R 10) + 점검 3개 → 25/25. `FUS_PITOT` 기본 1 → **0** (날개 `WING_PITOT` 와 같게, out/ = 승인판). 피토판 결과 `design/cad/out_pitot/` (STEP/STL, manifest, `pitot_variant.json`, `pitot_iface.json`, `conduit_align.py` → 10 조각 교차 0 mm³). 꺼진 동체를 scratch 에 빌드해 out/ 와 무게 같음 확인 (out/ 다시 안 씀 — 꼬리 워크플로 중).
- 점검 (out/ 기본판): screw_audit 117 위반 0 · driver_path ok 117 · mass_cg 출력물 2476 g, CG x 494.0 통과 (관문 FAIL 그대로) · verify PASS 38 · FAIL 1 (기준선 mass_cg) · STALE 4 (AVL 3 + manifest 시각: 꼬리 소스·FUS_PITOT 한 줄 수정 — 동체는 무게 같음 확인).
- 한 일 (설명서): `wiring.js` 4-12 절 (평면 그림 · 위치 · 통로 · 설치 순서 · I2C 예비안 · 구입 목록), 계통도·측면·4-6 을 코 피토 → 날개 피토 2개 DroneCAN (CAN1 L / CAN2 R) 로. `flight.js` ⑥ 에 CAN_P1/P2_DRIVER · CAN_D1_PROTOCOL · ARSPD_ENABLE · ARSPD(2)_TYPE 8 · USE · PRIMARY · TUBE_ORDR · AUTOCAL · RATIO · SKIP_CAL · WIND_GATE (check_params 0 unknown), 5-2 시험 순서. `build_guide.js` 가 `out_pitot/pitot_iface.json` 을 PITOT_IFACE 로 넣음. `print_list.html` · `cad/README.md` 피토판 절.
- 무게: 출력물 +41.2 g (날개 +36.4 → 1371.0 g, 날개 관문 1345 초과; 동체 +4.8) + 구입품 +70.8 g (추정).
- 남은 일: 사용자 확인 CR-P1 (a)~(f) — 특히 날개 관문, 연장관 돌출. 구매 후 바브 방향·커넥터 위치 실측. 꼬리 워크플로 끝난 뒤 `build_all --skip-build`. flight.js 의 SERVO 배정이 wiring.js 와 다름 (SERVO2 · 4 · 9 · 10, 원래부터) — 설명서 정리 때.
- 깨진 것: 없음 (피토판은 기본 꺼짐). OL2 STEP 무효 면 (rev3.1 부터) 그대로.

### 0-a. (이전) 인터페이스 제안 (2026-10-07, 통합 담당)
- 한 일: `design/cad/iface_pitot.py` 새로 (센서 Matek ASPD-DLVR × 2 · 피토 y ±745 / 끝 x 265 / 축 z 80 · 소켓 Ø10.2 · OR2 센서 칸 x 434–461 y 711–752 · 아랫면 덮개 `pitot_cover_R/L` M3×8 2개 + 인서트 · 배수 Ø1.5 · 전용 배선 통로 Ø10 (x 440, z 84) OR2 → OR1 → N → C → 끝 리브 y ±104.2 · PLA 나팔 입구 · CAN1=L / CAN2=R · I2C 예비 버스 3/2 · 구입품 질량 72 g 추정). `checks(g)` 22개 통과. `CHANGE_REQUESTS.md` CR-P1 표 추가.
- 남은 일: 사용자 확인 (센서 · 연장관 돌출 · 위치 · 통로), 구매 후 피토·센서 실측 → 다음 리비전에서 날개 담당 (OR2 칸·덮개·통로), 동체 담당 (끝 리브 구멍), `iface_split.part_list` 덮개 2개, `mass_cg` 질량, 설명서 `flight.js` ARSPD2_*·CAN_*.
- 깨진 것: 없음 (parts_* 미반영, 빌드 안 함). 조사 문서의 조각 경계 585/805 는 옛 값 — 실제 637.3/831.2.

### 1. 설계 계산 (`design/airframe_design.html`, computeDesign)
- **rev3.1 (2026-10-05, 통합 담당)**:
  - 날개 출력 방식 입력 `wingBuild` (기본 `gyroid`), `wingWalls` 1, `wingInfill` 5 를 더했다. 날개 무게는 슬라이서로 보정한 gyroid 모델(`GYRO`, `afClip`)로 1276 g 이다.
  - 날개 밖 예산은 `printG × (1 − 620/1500)` = 880 g 이다. 출력물 합 2157 g.
  - T/W 기준 `REQ3` 는 1.7 / 1.6 이다(REQUIREMENTS rev3.1). 민감도 입력 `reserve`, `tLand` 를 더했다.
  - 기본 무게 = 닫힘 **8.55 / 6.95 kg** (geom·limits 도 같은 값). 스파·붐 튜브는 8.1 kg 때와 같다.
  - 결과(추정): T/W 1.86 / 1.69 로 통과한다. 실속 15.08 로 FAIL 이다(+0.08). 출력물 관문 1800 도 FAIL 이다. 비행거리 64.7 km · 54 분.
  - 선택지 표: `design/cad/REV3_1_REQUIREMENTS.md` 4장, `design/cad/out/rev3_1_closure.json`.
- 상태 (2026-10-05, rev3 통합 담당): 기본값 = **b 2050, 시위 235, MN501-S 18″, AT3520 KV550 + APC 12×10E, 배터리 프리셋 Tattu G-Tech 6S 22000 30C (실제 2460 g)**,
  T/W 기준 1.8 공칭 / 1.7 배터리 끝 (`REQ3`, `HARD`), 출력물 예산 입력 `printG` 1500 g @ b 2050 (관문 1800), 실속 ≤ 15, 닫힘 여유 10 %.
  기본 mVtol **8.1 kg / mPlane 6.5** = 출력물 관문 1.8 kg 에서 푼 닫힘 무게 (목표 1.5 kg 이면 7.75 kg).
  그 밖: 꼬리 Mugin식(핀 끝 = c_h, 뿌리 c_fr 식, NACA 0012 고정, 승강타 0.30c_h, 방향타 0.40c_h, 굽힘 R·포드), 보조익 시작 = 노드블록 바깥 + 3,
  착륙장치 PLA 출력물(카본판 → printPlan 'gear'), 바깥 스파 한 단계 상향(`sparStepUp` 1 → Ø18×16), 합친 중앙 조각 시위 점검(≤ 240).
- b 2050 / 8.1 kg: T/W 1.96 / 1.78, 실속 14.7 m/s, 비행거리 약 69 km · 59 분(추정), 호버 스로틀 51 %, 스파 바깥 235 · 중앙 281 MPa.
- `tools/calc_sweep.js`: 기본 b 2050 / 235, `--mah 0` = 배터리 프리셋(자동은 `--set battery=auto`).
- 깨진 것: 문서 문자열에 옛 내용(M4 나일론 날개 볼트, 접착 조립 순서)이 남음 — check_stale_text 8곳, 다음 계산기 정리 때.

### 2b. CAD rev3.2 꼬리 스플라인 (`parts_tail.py`) — 공식 빌드 끝 (2026-10-07 밤), 리뷰 재판정 · 무게 결정 대기
- 사용자 피드백: Fusion 에서 수평판에 스팬 방향 평면 띠 수백 개 (`Wire.make_polygon` 단면). 꼬리 담당 `e16605e` (스플라인 단면 + 리뷰 D1~D4 수정, 보고서 `design/cad/reviews/rev3_2_tail_build.md`).
- 통합: `cadlib.export_part` 부피 = `mesh_props` (메시 Richardson, 실패 때만 `acc_volume`; `volume_method` · `volume_acc_mm3` manifest 기록 — 꼬리 D3).
- 빌드 `build_all.py --only tail`: 꼬리 모듈 1370 s, 전체 1914 s. 간섭 0 · 베드 70/70 (가장 빠듯 tail_stab_2 1.4) · 구멍 147 중 문제 12 (노드 인서트 모따기 0.5, 0-n 과 같음).
  screw_audit 위반 0 (경고 14) · driver_path ok 121 막힘 0 · mass_cg 다시 실행 (전체 8459 g, 출력물 2493 g, CG x 494.0 범위 안).
- 꼬리 무게: 모델 302.2 g + modifier 15.3 = **관문 317.5 g > 240 (OVER, `build_fail: ['tail']`)**. 슬라이스 추정 약 340 g (다시 슬라이스 안 함).
- 면 종류 (새 STEP 다시 읽음): tail_stab_1/2/3 빗면 평면 0 (전 463/633), 겉면 = 압출 B-spline. 승강타 빗면 6 = 45° 경사 · 힌지 (설계). 핀 빗면 71 = 속면 (공동 · 티어드롭 · 리브). 17 파트 모두 valid.
- 전체 보기용 STEP: `design/cad/out/quadplane_assembly.step` (552 MB, .gitignore — 커밋 안 함).
- 남은 일: 사용자 결정 — 꼬리 무게 관문(240) · 꼬리면 자이로이드 3 % 허용. 리뷰 담당 D1~D4 재판정 (+ 0.42 mm 보다 얇은 228 mm², 핀 뿌리 필렛 근처). 날개 · 노드 남은 다각형 면은 CHANGE_REQUESTS CR-F1 (rev3.3).

### 2a. CAD rev3.2 동체 NURBS (`design/cad/parts_fus*.py`) — 통합 빌드 끝 (2026-10-06), 리뷰 재판정 대기
- **동체 담당 (커밋 01cdb82)**: 동체 10 파트를 B-spline 로프트 솔리드로 (`--mesh` 예비 경로 유지). 리뷰 D1 · D3 · D5 · D6 고침. 보고서 `design/cad/reviews/rev3_2_fus_nurbs_build.md` 7장.
- **통합 담당 (2026-10-06)**: 동체 담당 요청 반영.
  - `cadlib`: `mesh_abs` (절대 처짐 + ForceFaceDeflection), `export_stl` = 절대 처짐 (export_part 가 씀, D1), `mesh_tris`, `mesh_props` (메시 2개 Richardson 부피 · CG), `common_volume` (D2). `to_manifold` 겹침 거르기만 build123d 상대 처짐 그대로.
  - `fus_common._closed_mesh` 절대 처짐, `build_all.common_volume` · `tools/driver_path_check.common_volume` → `cadlib.common_volume`, `tools/mass_cg` STEP 부피 · CG → `cadlib.mesh_props` (캐시 `vol_method` 로 전부 다시 계산).
  - 빌드 `build_all.py --only fuselage` (꼬리 담당의 커밋 안 된 `parts_tail.py` 를 빌드하지 않으려고 부분 빌드): 동체 모듈 311 s, 전체 1049 s. 간섭 0 · 베드 70/70 · 구멍 142 문제 0.
  - 점검: screw_audit 117 위반 0 (경고 14 그대로), driver_path ok 117, mass_cg 출력물 2477 g · CG x 486.0 (FAIL 그대로). verify PASS 37 · FAIL 1 (`cad/mass_cg`, 기존과 같음).
  - 동체 무게 489.8 → **492.5 g** (+2.7, 중앙 +1.8 · 해치 +0.3 등 — NURBS 부피 차).
  - STEP: 겉면 B-spline (예: 중앙 면 357 중 B-spline 14 · 평면 251, 솔리드 1개씩). 동체만 `out/fuselage_nurbs.step` 130 MB, 전체 `out/quadplane_assembly.step` 215 MB (둘 다 .gitignore).
  - 남은 일: 리뷰 담당 재판정 (N1 중앙 STL 경계 오차 0.164 mm, N2 해치 작은 면), 사용자 Fusion 1 mm 필렛 확인, D4 · D9 형상 결정 (사용자), D7 STEP 크기 (조각 18~40 MB), 날개 · 꼬리 다음 전체 빌드 때 절대 처짐 STL 로 바뀜 (확인 필요), lite STEP 다시 만들기.

### 2. CAD rev3.1 (`design/cad/`) — 모듈 · 통합 빌드 · 마무리 끝 (2026-10-06), 태그 보류 · 사용자 결정 대기
- **마무리 (2026-10-06, 통합 담당)**: 사용자 확인 "날개도 자이로이드 쓸거임" → 날개 벽 1 · 5 % 그대로 확정(CHANGE_REQUESTS rev3.1 항목 [반영됨]).
  - `build_all.py` 출력 목록에 **파트별 슬라이서 설정** 표(벽 · 윗/아랫면 · 채움 · modifier STL · 모델 g · 슬라이스 g, 70 파트, 슬라이스 합 2459 g) 추가, `print_list.html` 을 기존 빌드 결과로 다시 씀(재빌드 없음).
  - `design/cad/README.md` rev3.1 로 갱신(출력 방식 · 파트 · 슬라이서 표 · lite STEP).
  - 태그 `cad-rev3.1` 안 붙임: 닫힘 무게 8.95 kg 에서 T/W 1.77 / 1.61 이 작업 지시의 1.8 / 1.7 미달(현재 REQUIREMENTS 1.7 / 1.6 으로는 통과, 배터리 끝 여유 0.01), verify FAIL 1, 출력물 관문 FAIL. 사용자가 1.7 / 1.6 기준으로 태그를 원하면 `git tag cad-rev3.1 <커밋>`.
  - `parts_tail.py` 의 커밋 안 된 꼬리 담당 변경은 그대로 둠(커밋 안 함).
- **통합 · 빌드 결과 (2026-10-06, 통합 담당)** — 자세히: `design/cad/reviews/rev3_1_integration_build.md`
  - iface 수정: 클램프 혀 없앰(날개 D1), 중앙 뒤 튜브 y ±400 까지 = 뒤 클램프 관통(D2, `iface_wing_node.rear_centre_end_y`), 너클 간격 ≤ 65(D6), 조종면별 혼 위치 `iface_ctrl.X_FROM_HINGE`(꼬리 D2/D4 → 봉 구멍 벽 1.49/1.75), 고리 이름, build_all 기본 무게 = geom.
  - **모듈 파일 최소 수정 (통합 담당, 소유자에게 알림)**: `parts_wing.py` wing_N 중앙 뒤 튜브 구멍·슬리브 위치와 참조, `parts_nodes.py` 뒤 튜브 참조·`rear_tube_path` 가 `rear_centre_end_y` 를 씀.
  - 빌드: 간섭 0 · 베드 70/70 · 구멍 문제 1(gear_arch_rear_C 카운터보어 기록) · screw_audit 117개 위반 0 · driver_path ok 117 · 꼬리만 무게 OVER.
  - 출력물 (모델 / 슬라이스 modifier 포함, `out/slice_rev3_1.json`): 날개 1335 / 1305 · 노드 178 / 171 · 꼬리 305 / 341 · 동체 490 / 475 · 소품 181 / 167 → **2490 / 2459 g** (관문 1800 FAIL).
  - AUW 8433 g (CAD), CG x 486.0 = 30 % MAC (배터리 x 234.4) — computeDesign 안정 창 490.8~511.8 보다 4.8 앞.
  - 닫힘 (computeDesign, printG 로 출력물 2459 g): **8.95 kg, T/W 1.77 / 1.61** (기준 1.7/1.6 통과, 1.8/1.7 이면 미달), 실속 15.43, 60.9 km. AUW 8.42 kg 에서는 1.89 / 1.71. `out/rev3_1_closure_final.json`. computeDesign 기본값 8.55 는 그대로(동결).
  - STEP: `out/quadplane_assembly.step` 263 MB, 보기용 `out/quadplane_assembly_lite.step` 116 MB (`cad/tools/step_lite.py`), 새 `tools/slice_mod.py` (modifier 넣은 Bambu 슬라이스).
  - verify: PASS 36 · FAIL 1 (`cad/mass_cg`, 출력물 metric 1988 → 2474 로 "새로") · STALE 3 (AVL).
  - 남은 일: R5 출력물 관문, 꼬리 무게(341 g), R3 승강타 혼 돌출 6.0, CG 기준(호버 486 대 SM 창), 동체 기어 인서트 → iface_gear·방화벽 gyroid, 노드 참조 뒤 튜브 z, 중앙 뒤 튜브 길이를 computeDesign 으로, 리뷰 담당 재확인, `parts_tail.py` 의 커밋 안 된 꼬리 담당 변경.
- 요구: **`design/cad/REV3_1_REQUIREMENTS.md`** (2026-10-05). 사용자 결정: 날개·블록류 gyroid 5 %, 노출 혼, 보조익 카본 힌지봉 Ø3 [확인 필요], 노드 클램프 150~180 g, T/W 1.7/1.6.
- 통합 담당이 한 것:
  - `cadlib`: `gyroid` 방식, `SLICER_CAL`, `SLICER_PROFILES`, `acc_volume` (eps 적분), `export_part(profile=, modifiers=)` → `__mod100.stl`, 날개 예산 1280/1345
  - `iface_ctrl`: 노출 혼 `horn_sites`, 힌지봉 `AILERON_HINGE`, `aileron_knuckles`
  - `iface_wing_node.node_clamps`, 새 `iface_gear.py` (M3×20 × 4 / 아치), `iface_split.part_list` rev3.1
  - `build_all` 슬라이서 표, `tools/slice_calibrate.py`, `tools/slice_check.py` (Bambu)
- 슬라이서 보정 (Bambu Studio 2.5.0.66 CLI, 30 슬라이스):
  - 날개 194 mm 조각: 벽 1 · 5 % 108.9 g (모델 111.9), 벽 2 · 5 % 150.6 g
  - 클램프 블록: 벽 3 · 5 % 35.2 g
  - 모델 오차: 날개 ±3 %, 블록 ±5 %
- 무게 예상 (추정): 날개 1276, 동체 약 504, 꼬리 약 295, 노드 약 174, 소품 약 150 → **약 2400 g** (관문 1800 넘음). 닫힘을 이 값으로 하면 8.85 kg 이 되고 T/W 1.79 / 1.63.
- 다음: 날개 · 노드 · 꼬리 · 소품 · 동체 모듈 작업 (REV3_1 5장) → 빌드 → 리뷰 → 대표 파트 slice_check (C12).
- 사용자 결정 필요: R1 힌지봉 지름, R2 스파 겹침 이음, R3 승강타 혼 돌출 6.0, R4 링크 부품, R5 출력물 관문 1800 대 자이로이드 날개.

### 2a. CAD rev3 (`design/cad/`, `design/shape/`) — 조립·점검 끝, 태그 보류 (아래는 rev3 기록)
- 요구: `design/cad/REV3_REQUIREMENTS.md`. 통합 단계(geom_2050 · iface_* · cadlib · build_all) → 모듈 5개 → 리뷰 수정 → 전체 빌드 (2026-10-05).
- 반영(이 세션): 꼬리·소품 리뷰 수정본(`parts_tail.py` 봉 웹·리브·토크 키·봉 마개, `parts_small.py` 반겹침 60 + 핀), `iface_tail.servo_sites`(봉 뒤 식), `iface_ctrl` 혼 설명,
  `tools/mass_cg.py` 대체 geom_2050, `build_all.py`(앞 그림, 그림 면별 삼각분할 대체, 출력 목록 rev3: 슬라이서 표·모터/배터리 표·rev3 조립 순서, 나사 기본 8), README·print_list rev3, 낡은 rev2 산출물(STEP/STL/그림/점검 JSON) 정리.
- 빌드: 모듈 5개 종료 0 (꼬리만 무게 관문 초과로 1), 날개 34 s · 노드 248 s · 꼬리 348 s · 동체 85 s · 소품 40 s. 조립 828 s.
- 점검: 간섭 0 (bbox 64 쌍, 참조 0) · 베드 60/60 (가장 빠듯 tail_stab_2 1.4) · 구멍 146 문제 0 · screw_audit --strict 통과 (107개: ×8 91 · ×12 4 · ×20 12, 위반 0, 경고 11) ·
  driver_path_check --strict 통과 (ok 104, 빠듯 2 = 보조익 혼 머리 자리, 막힘 0).
- 무게(추정, PLA): 출력물 2033 g (날개 635 · 동체 493 · 꼬리 300 · 노드 363 · 소품 195) > 관문 1800 → **태그 `cad-rev3` 안 붙임**. 전체 7946 g (설계 8100).
- 조립 STEP (Fusion 보기용): `design/cad/out/quadplane_assembly.step` (306 MB, git 제외). 그림 `out/img/assembly_{iso,top,side,front}.png`, 목록 `design/cad/print_list.html`.
- 사용자 결정 필요: (1) 무게 — 노드·꼬리·동체 예산 재배분 / 외피 0.40 / 조각 수 줄이기, (2) 혼 재설계(iface_ctrl, 승강타 두께 부족 — 꼬리 H5·소품 D2~D4), (3) 기어 볼트 자리 `gear_bolts(g)`(소품 M3×20 vs 동체 문서 M3×12),
  (4) 착륙장치 하중 기준(아치 1개 착지), (5) 소켓 벽 3 대 1.6, (6) 큰 STEP(fus_centre 69 MB 등, 합 약 280 MB)을 계속 git 에 둘지.
- 통합 담당 다음 일: mass_cg CG 창을 computeDesign xCG 와 맞추기, `iface_split.part_list` 를 manifest 이름(fus_nose_1/2, fus_centre, tail_rod_cap 등)으로 갱신, cadlib 부피 eps 적분·modifier 무게 필드.
- [확인 필요] 막는 것: B1 관통 인서트, B5 MN501-S PCD, B9 AT3520 마운트 패턴(방화벽 구멍 없음), B10 배터리 치수, B11 서보 모델.

### 3. 조립 설명서 (`design/build_guide.html`, `design/modules/`)
- 상태 (2026-10-04): MN501-S 로 갱신 후 `node design/modules/build_guide.js` 로 재생성. 문법 점검 PASS, b=1500/1800/2200 렌더에 NaN·undefined 없음.
  flight.js: Q_M_THST_HOVER 시작 0.25 / 예상 학습값 0.37(4.4 kg, 5 kg 이면 약 0.42), Q_A_ACC_R/P_MAX 370 · Y 54 deg/s² (16"), INS_GYRO_FILTER 28, 노치 53 Hz(호버 3964 rpm),
  BATT 6S: ARM 22.8 / LOW 21.0 / CRT 20.1 V, Q_M_BAT_VOLT 25.2/19.8. wiring.js: 6S 팩 1개, ESC 40 A, 만충 27 A, BATT_FS_LOW_ACT 6 으로 5단계와 통일.
  `*_test.html` 4개의 설계 코드 사본도 갱신.
- 남은 일: CAD rev3 결과로 부품·조립 단계 다시 맞추기, MN501-S 바닥 PCD·AIR 40A DShot 지원·극 수(28 추정) 확인 후 반영.

### 4. 공력 해석 (`design/analysis/`)
- 상태 (2026-10-04): XFOIL 재실행(SD7062 60k~400k, NACA 0009/0010; 멈추는 점은 90 s 에서 끊음), AVL 재실행 b1500·b1800·b2200(4.4 kg)·b1800_m5.5(5.5 kg),
  `aero_report.html`·`aero_summary.md`·README 갱신, 내보내기(export) 재생성. b1800: SM 23.7 % (손 18.7 %), 실속 11.9 m/s (5.5 kg 13.2), 순항 L/D 9.3.
- 깨진 것: verify "b1800 형상 해시" STALE — AVL 은 지금 computeDesign 과 같지만 `cad/geom_1800.json`(CAD 소유)이 옛 형상이라 다름. 실속 WARN(요구 10 m/s, 시위 235 고정).
  `.vsp3` 는 OpenVSP 가 없어 옛 형상 그대로. `avl/b1800_dih*`·`wo*`·`m5.15` 는 M5015 형상 변형(낡음, 감사 문서가 참조해서 둠).
- 다음: 무게·날개폭·시위 닫힘 탐색(CR 정정 4) 결과로 다시 해석.

### 5. 조사·감사 (`design/research/`)
- 완료: `audit/method_audit.md`(8개 주제 감사), `harness/anthropic.md`·`github.md`·`engineering.md`(하네스 조사), `harness/harness_plan.md`.

### 6. 하네스 (저장소 루트, `tools/`)
- 완료: `CLAUDE.md`, `AGENTS.md`, `PROGRESS.md`, `design/OWNERSHIP.md`, `tools/verify.py`.
- 훅은 설치됨(verify 훅 자체 시험 PASS). 서브에이전트 정의 · 워크트리는 `harness_plan.md` 4장.
- 다음(CAD 작업 끝난 뒤): `design/` 기준선 커밋 → 산출물 입력 해시(manifest) → `acceptance.json` → 훅.

## 지표 (하네스 효과 확인용)
| 리비전 | CAD 재시작 횟수 | 커밋 수 | verify FAIL 수 | 메모 |
|---|---|---|---|---|
| rev2 (하네스 이전) | 약 8 | 3 (총) | 3 (CAD, STALE) | 감사 시점 미커밋 변경 약 190개 |
| rev3 (조립 끝) | 0 | 통합 1 + 모듈 4 + 마무리 1 | 3 (새 1: 혼 자리표시, WARN 15, STALE 3) | 시작 2026-10-05, rev_freeze rev3: REQUIREMENTS 84fedf99c61f · computeDesign 991bdfad2960 · geom_2050 inputs fbaa8d678d02 · REV3_REQUIREMENTS 564846807a6b |
| rev3.1 (마무리) | 0 | 통합 2 + 모듈 4 + 리뷰 1 + 마무리 1 | 1 (새 1: mass_cg, WARN 12, STALE 3) | 시작 2026-10-05, rev_freeze rev3.1: REQUIREMENTS b58343820575 · computeDesign 2b1e7874452e · geom_2050 inputs b439ddf31c26 · REV3_1_REQUIREMENTS 3041f58fe5b4 |
