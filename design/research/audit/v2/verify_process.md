# 반박 검증 — `v2/process.md` (과정: 요구 동결·변경 요청·리비전·재시작·커밋·PROGRESS·결정 기록)

- 검증 시각: 2026-10-04 20:40경. 검증자는 파일을 고치지 않았다(이 파일만 씀).
- 방법: 감사의 근거를 파일·git·`tools/verify.py`로 직접 다시 확인했다. 웹 근거는 원문을 다시 읽었다.
- **주의(움직이는 스냅숏)**: 다른 워크플로 3개가 돌고 있어 감사 이후 몇몇 수치가 바뀌었다. `DECISIONS.md`·`CHANGE_REQUESTS.md`는 20:37:42에, `rev3_prep/`는 20:37:02에, `manifest.json`은 20:37에 바뀌었다(감사 파일은 20:37:53에 저장). 아래에서 "지금 값"은 검증 시점 값이다.

## 판정 요약

| ID | 감사 상태 | 판정 | 한 줄 이유 |
|---|---|---|---|
| P1 | open | **유지(근거 수정)** | 시편·호버 기록은 여전히 없음. 그러나 `rev3_prep/`는 이제 비어 있지 않음, 줄 번호 10→9 |
| P2 | partial | **유지(근거 하나 틀림)** | geom 변경과 미추적은 맞음. "CHANGE_REQUESTS.md:5가 rev3로 미뤄 둠"은 틀림 — 이 변경은 CR 어디에도 없음(더 나쁨) |
| P3 | open | 유지 | `acceptance.json` 없음, `harness_plan.md:19` "미적용" 확인 |
| P4 | open | 유지(약함) | 실측 무게·추력 기록 파일 없음. 부재 증명이라 PLAUSIBLE |
| P5 | open | **기각(범위 과장)** | `build_all.py --only wing,tail`, `--reuse-fus`가 있어 "반복 단위가 기체 전체"는 아님. 남는 문제는 입력 해시 기반 자동 무효화 부재뿐 |
| P6 | regressed | 유지(수치 갱신) | 미추적 86 / 삭제 379 / 수정 248 = 713개(감사 696). 태그 0, 커밋 6, 생성물 추적 stl 48·step 79·img 27 확인 |
| P7 | partial | **유지(근거 수정)** | 지금 16개 결정행(20줄). 4.4 kg·12S·붐 Ø25·훅 결정 누락은 맞음 |
| P8 | open | 유지 | `iface_wing_fus.py`, `iface_wing_node.py` 두 개뿐, 둘 다 `??` |
| P9 | partial | 유지 | 작업 중 표 1줄, `design/locks/` 없음, 워크트리 main 1개 |
| P10 | partial | 유지(수치 갱신) | `--no-cad` RESULT: PASS(5.148 kg은 WARN) 재현. `--only cad` FAIL 재현. 다만 지금 screw 위반은 **6**(감사 27) |
| P11 | open | 유지 | 5.148 kg = 4.4의 +17 % 재현, `fixes_calculator.md:49` 6.7 kg·T/W 1.94 확인. 표 제목의 "+21 %"는 본문 +17 %와 어긋남 |
| N1 | new | 유지 | 기준 문서 3개 + `REV2_REQUIREMENTS.md` 모두 `??`. `7054ed1`에는 CLAUDE/AGENTS/PROGRESS/OWNERSHIP/harness_plan/verify만 |
| N2 | new | 유지(수치 갱신) | 잎 값 비교 5942곳 다름(감사 5877, 움직임). boom.OD 20→25, noseExt 140→330 확인 |
| N3 | new | 유지 | 다섯 무게(3.3/4.4/5.148/4122.8 g/6.7) 모두 확인. REQUIREMENTS `[확인 필요]` 0개. 단 CR 16행에 KV `[확인 필요]`가 새로 생김 |
| N4 | new | 유지 | 체크포인트 문서 원문 확인(아래) |
| N5 | new | **유지(수치 정정)** | 22행 "위반 18·막힘 3"은 지금 위반 6·막힘 0과 다름 → "실제 27"은 지금 틀림. 38행·44행·17행 지적은 맞음 |
| N6 | new | 유지 | `CHANGE_REQUESTS.md:11` "모델명 확인 후" vs `REQUIREMENTS.md:17` M5015 확정. ID·상태 열 없음 |
| N7 | new | 유지(P7과 중복) | `DECISIONS.md:9-10` 뒤집힌 결정에 대체 표시 없음. P7과 합쳐도 됨 |
| N8 | new | 유지 | `stop_check.py:12`가 `--no-cad`만 실행 확인 |
| N9 | new | 유지(근거 보완) | matcher는 도구 이름만 거름 — 맞음. 단 hooks 문서에 인자 필터 `if` 필드가 있음. PowerShell 도구도 막히지 않음 |
| N10 | new | 유지 | 태그 0, `REV2_REQUIREMENTS.md` 미추적, 순서 A,B,C,G,I,H,F,E,D 확인 |

기각 1건(P5). 근거를 고쳐야 하는 것 7건(P1, P2, P7, P10, N2, N5, N9). 나머지는 확인됨.

## 항목별 세부

### P1 — 유지, 근거 수정
- 확인: 시편 STL·호버 리그·추력대 기록 파일 없음. `CHANGE_REQUESTS.md`의 시편 STL 세트는 **9행**(감사는 10행)이고 rev3 대기.
- 반박: "`design/research/rev3_prep/`는 빈 폴더"는 지금 틀림 — `boom_vibration_calc.py`(20:37:02)가 있다. 또 `CHANGE_REQUESTS.md:15`가 가리키는 `rev3_prep/m5015_max_weight.md`는 **없다**(참조가 깨짐 — 감사에 추가할 만함).
- 결론: 주장(실물 피드백 늦음)은 그대로, 근거 문장만 고친다.

### P2 — 유지, 근거 하나 틀림
- 확인: `REQUIREMENTS.md`는 `??`(미추적). `guard_edit.py:15` BLOCK 목록 확인. `airframe_design.html` 20:09:15, `geom_1800.json` 20:09:36 수정. HEAD 대비 `G.boom.OD` 20→25, `noseExt` 140→330.
- 반박: "CHANGE_REQUESTS.md:5는 이 변경을 rev3로 미뤄 두었음" — **틀림**. 5행은 rev3 제목줄일 뿐이고, CR 전체에 붐 Ø25·noseExt 언급이 없다(붐 언급은 6행 "관통 볼트", 9행 "붐 연결 블록"뿐). Ø25/23은 `fixes_calculator.md` 표에만 나온다. 즉 이 변경은 **CR·DECISIONS 어디에도 기록되지 않은 채** 리비전 중에 입력에 들어갔다. 결론은 같거나 더 강하지만 근거 문장은 고쳐야 한다.

### P5 — 기각(범위 과장)
- `manifest.json` 키가 `_about, parts, refs`뿐이라 입력 해시가 없는 것은 맞다.
- 그러나 `build_all.py:6`, `:798` `--only wing,nodes,tail,fuselage,small`(모듈 단위 재빌드), `:800` `--reuse-fus`(동체 BREP 캐시), `out/cache/`가 있다. "CAD 반복 단위가 기체 전체"는 사실과 다르다.
- 고쳐 쓸 주장: "모듈 단위 재빌드는 있으나, 무엇을 다시 만들지 사람이 고른다. 입력 해시로 낡은 모듈을 자동으로 고르는 장치가 없다." 심각도 medium→low.

### P6 — 유지, 수치 갱신
- 지금 `git status`: `??` 86, ` D` 379, ` M` 248 = 713(감사 696 → 계속 늘어남). `git tag` 0개, 커밋 6개(설계 변경은 `111a9a2`, `2392939`가 이전 리비전에 있으나 rev2 이후 설계 커밋은 0 — "커밋 6개 중 설계 변경 커밋 0"은 **rev2 이후로 한정해야 맞음**; `111a9a2`는 CAD 모델 커밋이다).
- 추적 생성물: `.stl` 48, `.step` 79, `design/cad/out/img` 27 확인. `_preQA`·`_v0` 복사본 3개(`airframe_design_preQA.html`, `airframe_design_v0.html`, `build_guide_preQA.html`) 추적 중. `design/cad/README.md:8` LW-PLA 문구 확인.

### P7 / N7 — 유지, 근거 수정
- "14행"은 지금 틀림: 20줄, 결정 16행(20:37:42에 2행 추가된 것으로 보임 — "순항 20분 유지", "탑재물 없음"). `??` 상태는 맞음.
- 누락 확인: 4.4 kg 미닫힘 처리, 12S, 붐 Ø25, 훅 설치(`47bd610`) 결정이 없다. `DECISIONS.md:9-10`(테이퍼→직사각, 시위 245→235)·`:11`(상반각) 뒤집힘에 대체 표시 없음.
- 그리고 CR "사용자 정정"(13~16행)에 따르면 `DECISIONS.md:17` "리프트 추력 = 합계 13 kg"과 `REQUIREMENTS.md:17`·`:29`(T/W ≈ 3.0)는 **이미 사용자가 뒤집은 내용**이다. 감사가 놓친 점: 기준 문서에 정정된 사실이 남아 있고 대체 표시도 없다. N7의 근거로 가장 강하다.
- N7은 P7과 같은 문제이므로 하나로 합칠 것을 권함.

### P10 / N8 — 유지, 수치 갱신
- `python tools/verify.py --no-cad` → `PASS 9 FAIL 0 WARN 3`, `RESULT: PASS`(b=1800 추정 5.148 kg은 WARN). 재현됨.
- `python tools/verify.py --only cad` → `RESULT: FAIL`, `screw_audit 나사 88, 위반 6, 경고 42`, `mass_cg 4122.8 g, 출력물 1718 g, CG 범위 밖, LW 949 g`(STALE). driver_path는 지금 **막힘 0, PASS**(20:31 재실행).
- 감사의 "screw 위반 27"은 지금 6이다. 결론(Stop 훅이 CAD FAIL을 못 봄)은 그대로.
- `stop_check.py:12`가 `--no-cad`만 넘김 확인.

### P11 — 유지
- 재현: b=1800 5.148 kg = 4.4 kg 대비 +17.0 %. `fixes_calculator.md:49` "닫힘 6.7 kg, T/W 1.94" 확인, `REQUIREMENTS.md:29` "T/W ≥ 2.0" 확인.
- 정정: `process.md` 표 제목 "무게 예산 게이트 없음 (+21 %)"은 본문 +17 %와 어긋남. 하나로 맞출 것.
- 덧붙임: CR 사용자 정정에 따라 리프트 합계 추력이 13 kg이 아니라 "13 kg 기체를 띄운 모터"이므로 T/W 1.94도 확정값이 아니다(프롭 15" 제한). 무게와 추력 둘 다 `[확인 필요]`.

### N1 — 유지
- `git status`: `?? design/REQUIREMENTS.md`, `?? design/DECISIONS.md`, `?? design/CHANGE_REQUESTS.md`, `?? design/cad/REV2_REQUIREMENTS.md`.
- `git show --stat 7054ed1`: AGENTS.md, CLAUDE.md, PROGRESS.md, OWNERSHIP.md, harness_plan.md, verify.py. 감사 문구에 AGENTS·harness_plan이 빠졌을 뿐 결론 같음.

### N2 — 유지
- JSON 잎 값 재귀 비교로 5942곳 다름(감사 5877 — 다른 워크플로가 계속 바꾸는 중). `git diff --stat`은 한 줄 JSON이라 "1줄 변경"으로 보이므로 잎 비교가 맞는 방법이다.
- P2와 같은 사실을 다시 쓴 것이므로 합칠 것을 권함.

### N3 — 유지
- `geom.py:31` `mVtol 3.3`, `REQUIREMENTS.md:28` 4.4 kg, verify 5.148 kg, `mass_cg.json` `total_g 4122.8`(`design_mVtol_g 3300`), `fixes_calculator.md:49` 6.7 kg. 다섯 값 확인.
- `REQUIREMENTS.md`의 `[확인 필요]` 0개 확인. `fixes_wiring.md:22` "computeParts는 아직 6S로 계산 … 12S로 바꾸고" 확인.
- 보완: CR 16행에 이제 KV `[확인 필요]`가 들어가 있음(REQUIREMENTS에는 여전히 없음).

### N4 — 유지
- 원문 확인([Claude Code Checkpointing](https://code.claude.com/docs/en/checkpointing)): "Checkpointing does not track files modified by Bash commands", 서브에이전트 편집은 "rewinding doesn't restore the edits. Use git to revert them", "Checkpoints are designed for quick, session-level recovery … continue using version control". 감사 인용 정확.
- "워크플로 2개가 사용 한도로 죽음"은 작업 지시의 맥락 정보이고 파일로는 확인할 수 없다(검증 불가, 감사에 출처를 "작업 맥락"으로 적을 것).

### N5 — 유지, 수치 정정
- 확인: `PROGRESS.md` 수정 20:07:29. `:22` "위반 18 / 막힘 3", `:38` 훅 "사용자 승인 대기"(실제 `47bd610`로 설치됨), `:44` 커밋 "3 (총)"(실제 6), `:17` 밀도 수정 남은 일(실제 `airframe_design.html` 205·1575행에 PLA 1.24 반영). 5.15 kg·12S 언급 없음.
- 정정: "실제 27·막힘 0"에서 위반 수는 지금 6이다. 이 항목은 "PROGRESS가 실제와 다르다"는 결론이 맞고, 바로 그 사례로 감사 자신의 수치도 몇 분 만에 낡았다 — 숫자를 손으로 옮겨 적지 말고 verify가 JSON에서 읽어 비교해야 한다는 권고를 강화한다.

### N6 — 유지
- `CHANGE_REQUESTS.md:11` "모델명 확인 후" vs `REQUIREMENTS.md:17` "MakeFlyEasy M5015 × 4" 확인. 표 형식·ID·상태 없음 확인.
- "1·5번 일부 반영"은 이번 검증에서 직접 확인하지 못함(CAD 진행 중) — 근거가 약하므로 문장에서 빼거나 "추정"으로 표시.
- 추가 근거: 15행이 가리키는 `rev3_prep/m5015_max_weight.md` 파일이 없다.

### N9 — 유지, 근거 보완
- `.claude/settings.json` PreToolUse matcher = `Edit|Write|MultiEdit|NotebookEdit` 확인. `design/locks/` 없음, `AGENT_ROLE` 설정처 없음.
- hooks 문서([Hooks reference](https://code.claude.com/docs/en/hooks)): PreToolUse matcher는 "tool name"을 거른다 — 맞음. 다만 같은 문서에 핸들러별 `if` 필드("permission rule syntax … tool name and arguments together", 예 `Bash(rm *)`)가 있어 인자 기반으로 좁힐 수 있다. 감사의 "matcher는 도구 이름만"은 맞지만 해결책으로 `matcher: "Bash|PowerShell"` + `if`를 쓸 수 있음을 적을 것.
- 보완: 이 환경에는 **PowerShell 도구**도 있어 Bash만 막아도 우회된다.

### N10 — 유지
- `git tag` 0개. `REV2_REQUIREMENTS.md` `??`. 항목 순서 실제로 A, B, C, G, I, H, F, E, D. `PROGRESS.md:24` 태그 `cad-rev2` 미이행.

### P3 / P4 / P8 / P9 — 유지
- P3: `design/acceptance.json` 없음, `harness_plan.md:19` "미적용 — 사용자와 항목 확정 필요".
- P4: 실측 무게·추력 기록 파일 없음. 단 부재 증명이라 판정은 PLAUSIBLE. `fixes_wiring.md:23`도 "추력대에서 재기 전에는 13 kg을 확정값으로 쓰지 말 것"이라 함.
- P8: `design/cad/iface_*.py` 2개, 둘 다 `??`.
- P9: `PROGRESS.md:11` 작업 중 1줄(CAD rev2), `design/locks/` 없음, `git worktree list` → main 1개.

## 감사에 반영할 정정 목록
1. P5 기각 또는 "모듈 재빌드는 있으나 입력 해시 자동 무효화 없음, low"로 낮춤.
2. P2: "CHANGE_REQUESTS.md:5가 rev3로 미뤄 둠" 삭제 → "붐 Ø25·noseExt 330 변경이 CR·DECISIONS 어디에도 없음".
3. P1: `rev3_prep/` 빈 폴더 → 파일 1개(`boom_vibration_calc.py`); 시편 STL은 CR 9행.
4. P7: "14행" → 결정 16행. 정정된 13 kg 결정(`DECISIONS.md:17`, `REQUIREMENTS.md:17·29`)이 대체 표시 없이 남은 점 추가.
5. P10·N5: screw 위반 27 → 지금 6, driver_path 막힘 0(PASS). 수치는 시각과 함께 적을 것.
6. P11: 제목 +21 % → +17 %.
7. P6: "커밋 6개 중 설계 변경 0" → "rev2 이후 설계 커밋 0"(111a9a2·2392939는 설계 커밋). 미커밋 수는 713(20:40).
8. N9: hooks 문서의 `if` 필드와 PowerShell 도구 우회 추가.
9. N4: "워크플로 2개 중단"의 출처를 작업 맥락으로 명시.
10. N6: "1·5번 일부 반영"은 미확인 → 빼거나 추정 표시. 깨진 참조 `m5015_max_weight.md` 추가.
11. 중복 정리: N2→P2, N7→P7 합치기 권장.
