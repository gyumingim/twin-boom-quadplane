# 재감사 v2: 진행 방식 (요구사항 동결 · 변경 요청 · 리비전 · 재시작 · 커밋 · PROGRESS · 결정 기록)

작성 2026-10-04 20:30 무렵. 이전 감사: `design/research/audit/process.md`(P1~P12), 종합 `method_audit.md` 4장 "진행 방식 (D)".
점검 시점에 워크플로 3개가 `design/cad/`, `design/airframe_design.html`, `design/modules/`, `design/build_guide.html`, `design/analysis/`, `design/research/rev3_prep/`를 고치고 있었다. 아래 수치는 그 시점의 스냅샷이다. 이 감사에서는 파일을 읽기만 했다.

## 0. 등급

| | 등급 | 이유 |
|---|---|---|
| 이전 (v1) | **D** | 요구사항 동결 없음(재시작 약 8회), 커밋 3개, 미커밋 190개, 실물 시험 없음 |
| 지금 (v2) | **D+** | 동결·변경 요청·결정 기록·PROGRESS·소유표·훅이라는 **틀은 생겼다**. 하지만 ① 기준 문서 3개(`REQUIREMENTS`·`DECISIONS`·`CHANGE_REQUESTS`)가 git에 한 번도 들어가지 않았고, ② 리비전 도중에 설계 입력이 또 크게 바뀌었으며(붐 Ø20→Ø25, 기수 연장 140→330 mm), ③ 미커밋 변경이 190 → **696개**로 늘었다. 틀은 있지만 지켜지지 않아 C로 올리지 않았다. |

C로 올리는 조건: 기준 문서와 현재 작업 트리를 커밋(태그 `cad-rev2-wip`)하고, 무게 4.4 kg 불일치를 변경 요청으로 올려 사용자 결정을 받고, PROGRESS를 실제 상태와 맞추는 것.

## 1. 확인한 사실 (명령과 결과)

| 확인 | 명령 | 결과 |
|---|---|---|
| 커밋·태그 | `git log --oneline`, `git tag`, `git worktree list` | 커밋 6개(전부 2026-10-04). 이번 감사 뒤 추가된 3개(7054ed1, f014dab, 47bd610)는 모두 하네스 파일. **태그 0개**. 워크트리는 main 1개뿐 |
| 미커밋 | `git status --short` | **696개** = `??` 79 + `D` 379 + `M` 238. 그중 `design/analysis/avl` 490, `design/cad/out` 171 |
| 기준 문서 추적 | `git status --short -- design/REQUIREMENTS.md …` | `?? design/REQUIREMENTS.md`, `?? design/DECISIONS.md`, `?? design/CHANGE_REQUESTS.md`, `?? design/cad/REV2_REQUIREMENTS.md`. 코드 원본 `fus_common.py`, `iface_wing_fus.py`, `iface_wing_node.py`, `parts_fus_*.py`, `design/cad/tools/`, `reviews/`도 `??` |
| 빠른 점검 | `python tools/verify.py --no-cad` | `PASS 9 FAIL 0 WARN 3`, **RESULT: PASS**. b=1800 추정 **5.148 kg**, 빨간 점검 3/66(푸셔 프롭, 입력 VTOL 무게/무게예산, 구조 무게) |
| CAD 점검 결과 | `python tools/verify.py --only cad` | **RESULT: FAIL**. screw_audit 위반 **27**(PROGRESS에는 18), mass_cg 총 4122.8 g·출력물 1718 g·CG 뒤 −12.2 mm·LW 949 g. 셋 다 STALE |
| 리비전 중 설계 입력 변화 | `git show HEAD:design/cad/geom_1800.json`과 현재 파일 비교 | 값 5877곳 다름. 예: `boom.OD` 20→**25**, `I.noseExt` 140→**330**, `aero.xCG` 551→**741**, `checks` 55→66개. `geom_1800.json` 수정 20:09:36, `airframe_design.html` 20:09:15. CAD rev2 워크플로가 도는 중 |
| 무게 값 개수 | `geom_1800.json`의 `G.I`, `geom.py:31`, REQUIREMENTS:28, verify, mass_cg | CAD 입력 `mVtol` **3.3**, 요구사항 **4.4**, 계산기 추정 **5.148**, CAD 질량 도구 **4.12**, 여유 10 %로 닫으면 **6.7**(`fixes_calculator.md:49`) |
| 잠금 장치 | `ls design/locks` | 폴더 없음. `guard_edit.py:21-28`의 잠금 기능이 쓰이지 않음 |

## 2. 이전 항목 재판정 (P1~P12)

| # | 이전 지적 | 지금 | 증거 |
|---|---|---|---|
| P1 | 설계→해석→CAD→출력→시험을 한 방향으로만 진행 | **open** | 출력한 시편·호버 리그 기록 없음. `design/research/rev3_prep/`는 빈 폴더(20:31 생성). `CHANGE_REQUESTS.md:10` "시편 STL 세트"는 rev3 대기 |
| P2 | 요구사항 동결 없음 (재시작 약 8회) | **partial** (실제 운영은 일부 퇴보) | 좋아진 점: `REQUIREMENTS.md:1` "고정 — rev 2026-10-04", `DECISIONS.md:18` 동결 결정, `guard_edit.py:15`가 Edit/Write를 막음. 남은 문제: ① 파일이 git 미추적(`??`)이라 기준선이 기록되지 않음. ② 항목 ID가 없음. ③ `CHANGE_REQUESTS.md:5-6`이 "rev3에서" 하기로 한 구조 변경(외측 스파 Ø12/10, 붐 보강)이 rev2 도중에 이미 `computeDesign`에 들어가 `geom_1800.json`이 바뀜(붐 Ø25, 기수 330). 동결은 요구사항 문서에만 걸렸고, 같은 효과를 내는 설계 입력에는 걸리지 않았다. ④ REQUIREMENTS:28 "4.4 kg"은 계산기가 5.15 kg으로 반박하는데 변경 요청이 없음 |
| P3 | CAD 전 설계 검토 게이트 없음 | **open** | G-A/G-B 기록 없음. `design/acceptance.json` 없음(`harness_plan.md:19` "미적용") |
| P4 | 시제품·소형 시험기 없음 | **open** | 실측 g/cm³, 추력대 결과, 출력 시편 기록 없음 |
| P5 | CAD 반복 단위가 기체 전체 | **open** (CAD 담당 영역, 이번엔 확인만) | 모듈 캐시·입력 해시 없음. `manifest.json`의 `_about` 외 키는 `parts`, `refs`뿐 — 입력 해시 없음 |
| P6 | git 관리 (커밋 3, 미커밋 190, 태그 없음, 생성물 추적, 낡은 README) | **regressed** | 커밋은 3→6이지만 설계 변경 커밋 0. 미커밋 190→**696**. 태그 0. 생성물 추적 계속(`git ls-files`: stl 48, step 79, img 27). `airframe_design_v0.html`, `_preQA.html`, `build_guide_preQA.html` 그대로. `design/cad/README.md:8` 여전히 "외피 = LW-PLA" |
| P7 | 결정 기록 없음 | **partial** | `DECISIONS.md` 14행(날짜·결정·이유). 하지만 미추적, ID 없음, 상태(유효/대체됨) 없음, 영향 모듈 없음. 빠진 결정: 훅 설치(커밋 47bd610), VTOL 무게 3.3→4.4 kg(`fixes_calculator.md:6`), 리프트 12S(`fixes_calculator.md:9`), 붐 Ø25/23, 외측 스파 Ø12/10 앞당김 |
| P8 | 인터페이스 파일이 날개 쪽만 있음 | **open** (CAD 영역) | `iface_*.py` 여전히 2개, 둘 다 미추적 |
| P9 | 같은 폴더 동시 편집 | **partial** | `OWNERSHIP.md`, `CLAUDE.md:4장`, `guard_edit.py` 생김. 하지만 PROGRESS "작업 중" 표(`PROGRESS.md:11`)에는 CAD rev2 1줄뿐이고 지금 도는 3개 워크플로와 `rev3_prep/`가 없음. `design/locks/` 없음, `AGENT_ROLE`을 정하는 곳 없음. 워크트리 0개(`OWNERSHIP.md:5` 규칙 미이행). 훅 matcher가 `Edit|Write|MultiEdit|NotebookEdit`라 Bash 쓰기는 막지 못함 |
| P10 | 자동 검사·회귀 | **partial (개선)** | `tools/verify.py` 생김, 종료 코드 0/1, STALE 표시. 하지만 무게 예산 초과는 WARN뿐이고, Stop 훅(`stop_check.py:12`)이 `--no-cad`로 돌아서 CAD가 FAIL이어도 세션은 PASS로 끝남 |
| P11 | 무게 예산 게이트 없음 (+21 %) | **open (수치는 악화)** | 계산기 5.148 kg = 요구 4.4 kg의 **+17 %**, 여유 10 %로 닫으면 6.7 kg, 이때 T/W 1.94 < 요구 2.0(`REQUIREMENTS.md:29`). 출력 중단 게이트도, 변경 요청도 없음 |
| P12 | 첫 비행 전 문서 범위 과다 | **open** | 조립 설명서·모듈을 다시 고치는 워크플로가 지금도 도는 중. "v1 범위" 정의 없음 |

## 3. 새 지적 (2025~2026 모범 사례 대비)

### N1. 기준 문서가 git 밖에 있다 — 높음
- **사실**: `REQUIREMENTS.md`, `DECISIONS.md`, `CHANGE_REQUESTS.md`, `REV2_REQUIREMENTS.md`가 `??`. 하네스 커밋 7054ed1은 `CLAUDE.md`·`PROGRESS.md`·`OWNERSHIP.md`·`verify.py`만 넣었다. 그래서 "rev 2026-10-04 동결"이 무엇이었는지, 그 뒤 몇 번 바뀌었는지 증명할 수 없다.
- **모범 사례**: NASA는 요구사항 변동률을 "기준선 이후 바뀐 요구사항 수 ÷ 기준선 요구사항 수"로 재고, PDR 뒤에는 변경 수가 평탄해져야 한다고 본다. 기준선이 저장소에 있어야 이 값을 셀 수 있다. ([NASA SWE-200](https://swehb.nasa.gov/spaces/SWEHBVD/pages/102695533/SWE-200+-+Software+Requirements+Volatility+Metrics), [Jama 요구사항 변동성](https://www.jamasoftware.com/requirements-management-guide/requirements-traceability/requirements-volatility/))
- **권고**: 통합 담당이 다음 커밋에서 기준 문서 4개를 경로로 지정해 커밋하고 태그 `req-2026-10-04`를 단다. `verify.py`에 "기준 문서가 `git ls-files`에 있고 작업 트리와 같다"는 검사를 넣는다.

### N2. 리비전 도중 설계 입력이 바뀌었다 — 동결 범위가 너무 좁다 — 높음
- **사실**: CAD rev2가 도는 동안 `computeDesign` 기본값이 바뀌고(`fixes_calculator.md:4-19`), `geom_1800.json`이 20:09에 다시 만들어졌다(붐 Ø20→25, 기수 연장 140→330, xCG 551→741). `CHANGE_REQUESTS.md:5`는 이 변경을 "CAD rev3"로 미뤄 두었다. 요구사항 문서는 훅으로 막았지만, 같은 효과를 내는 **설계 입력 경로(computeDesign → geom json)**는 막지 않았다. 이전 감사가 지목한 재시작 원인(도는 중에 입력이 바뀜)이 그대로 남아 있다.
- **모범 사례**: 변경은 ECR(요청) → ECO(승인) → 적용 순서로 가고, 적용 시점(effectivity)을 정해 "한 생산분 안에 리비전을 섞지 않는다". ([Arena ECR](https://www.arenasolutions.com/resources/glossary/engineering-change-request/), [Equorum ECO 가이드](https://www.equorum.com/blog/engineering-change-management-guide/))
- **권고**: 리비전마다 "입력 고정점"을 둔다. 리비전 시작 때 `geom_*.json`의 해시를 `PROGRESS.md`(또는 `design/cad/REV*_REQUIREMENTS.md` 머리)에 적고, `verify.py`가 현재 해시와 다르면 FAIL을 낸다. `computeDesign` 수정은 리비전 경계에서만 하거나, 리비전 중에는 다른 파일명(`geom_1800_next.json`)으로 내보낸다. 이 효과는 아직 측정되지 않았다(추정).

### N3. 무게 기준이 다섯 개다 — 높음
- **사실**: CAD 입력 `mVtol` 3.3(`geom_1800.json` G.I, `geom.py:31`), 요구사항 4.4, 계산기 추정 5.148, CAD 질량 도구 4.12(STALE), 여유 포함 닫힘 6.7 kg. 리프트 셀 수도 요구사항에는 없고(`REQUIREMENTS.md:17` "전압은 제조사 사양으로 확인해 반영"), 계산기는 12S, 이전 CAD·문서는 6S 전제(`fixes_wiring.md:22`).
- **문제**: `CLAUDE.md:33`은 정해지지 않은 값을 `[확인 필요]`로 표시하라고 하지만 REQUIREMENTS에는 표시가 0개다. 결정이 필요한 값이 "확정된 요구"처럼 보인다.
- **권고**: `CHANGE_REQUESTS.md`에 즉시 두 건을 올린다. CR-007 "설계 무게 4.4 kg 닫히지 않음(5.15 / 6.7 kg) — 무게 상향·순항 시간 축소·출력물 감량 중 선택", CR-008 "리프트 12S 확정(M5015 KV 라벨 확인)". 사용자 결정 전까지 REQUIREMENTS:28·17 옆에 `[확인 필요]`를 붙이는 것은 사용자만 한다. `verify.py`에 "REQUIREMENTS 무게 vs computeDesign 추정 vs geom 입력" 일치 검사를 넣는다.

### N4. 중단된 워크플로를 되살릴 체크포인트가 없다 — 높음
- **사실**: 워크플로 2개가 사용 한도로 중간에 죽었다가 재개됐다. 그 사이 작업은 모두 미커밋(696개)이다. 서브에이전트 편집은 Claude Code 체크포인트로 되돌릴 수 없고 Bash로 바꾼 파일도 추적되지 않는다.
- **모범 사례**: Claude Code 문서는 "체크포인트는 버전 관리를 대신하지 않는다", "서브에이전트 편집은 rewind로 복원되지 않으니 git으로 되돌려라"라고 한다. ([Claude Code Checkpointing](https://code.claude.com/docs/en/checkpointing)) Anthropic 장시간 에이전트 글은 기능 하나마다 커밋하고, 새 세션은 진행 파일과 git 로그를 읽은 뒤 기본 테스트를 먼저 돌린다. ([Anthropic, Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents))
- **권고**: 워크플로마다 자기 브랜치(또는 워크트리)를 쓰고, 단계 하나가 끝날 때마다 자기 소유 경로만 WIP 커밋한다. 재개할 때는 `PROGRESS.md` + 그 브랜치의 `git log`만 보고 이어 간다. 이렇게 하면 재개 비용이 줄어든다(추정).

### N5. PROGRESS.md가 실제와 다르다 — 중간
- **사실** (`PROGRESS.md`, 마지막 수정 20:07):
  - 11행 "작업 중" 표: CAD rev2 1줄. 지금 도는 3개 워크플로, `design/research/rev3_prep/` 없음.
  - 17행 "남은 일: 외피 밀도 LW-PLA 0.60 → PLA 1.24" — `fixes_calculator.md:11`에서 이미 반영.
  - 22행 "screw_audit 위반 18 / driver_path 막힘 3" — 지금 결과 파일은 위반 27 / 막힘 0.
  - 38행 "사용자 승인 대기: 훅" — 훅은 커밋 47bd610으로 이미 설치됨.
  - 44행 지표 "커밋 수 3" — 지금 6.
  - 무게 5.15 kg, 12S, 4.4 kg 불일치가 어디에도 없음.
- **모범 사례**: 진행 파일은 다음 세션이 "무엇이 끝났고 무엇이 깨졌는지"를 바로 아는 용도이고, 세션 시작 때 읽는다. ([Anthropic, Effective harnesses](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)) SessionStart 훅이 이 파일을 그대로 맥락에 넣으므로(`session_start.py:7`), 낡은 내용은 다음 에이전트를 잘못 이끈다.
- **권고**: `verify.py`에 PROGRESS 신선도 검사(마지막 커밋보다 오래됐거나, 적힌 위반 수가 결과 JSON과 다르면 WARN)를 넣는다. 워크플로는 시작·끝에 "작업 중" 표를 갱신하는 것을 필수 단계로 둔다.

### N6. CHANGE_REQUESTS 형식이 변경 관리에 모자라다 — 중간
- **사실**: 6개 항목이 번호 목록뿐이다. ID, 날짜, 요청자, 상태(대기/승인/반영/기각), 영향 모듈, 예상 재작업 시간이 없다. 6번 "모델명 확인 후"는 이미 REQUIREMENTS:17에 M5015로 확정돼 낡았다. 1번·5번 일부는 이미 계산기에 반영됐는데 상태가 그대로다.
- **모범 사례**: ECR에는 변경 내용, 이유, 근거(시험 결과 등), 영향 범위를 적고, 요청→승인 주기 시간을 잰다. ([Arena ECR 프로세스](https://www.arenasolutions.com/blog/engineering-change-requests-process/), [Equorum](https://www.equorum.com/blog/engineering-change-management-guide/))
- **권고**: 표로 바꾼다: `ID | 날짜 | 요청자 | 내용 | 영향(파일·모듈) | 재작업 추정 | 상태 | 반영 리비전`. `verify.py`가 상태 칸이 없는 줄을 WARN으로 표시한다.

### N7. 결정 기록에 상태·대체 관계가 없다 — 중간
- **사실**: `DECISIONS.md:9` "시위 245 → 235", `:10` "상반각 2° → 0°"처럼 뒤집힌 결정이 같은 표에 섞여 있고, 어느 결정이 어느 결정을 대체했는지 링크가 없다. 4.4 kg·12S·훅 설치 같은 최근 결정은 빠졌다.
- **모범 사례**: MADR 4.0은 상태(proposed/accepted/deprecated/superseded by ADR-x)와 결과(consequences)를 적고, 바뀐 결정은 고치지 않고 새 기록으로 대체한다. 짧은 "minimal" 양식도 있다. ([MADR](https://adr.github.io/madr/), [Google Cloud ADR](https://docs.cloud.google.com/architecture/architecture-decision-records))
- **권고**: 열을 `ID | 날짜 | 결정 | 이유 | 상태 | 대체 | 영향 모듈`로 늘린다(한 줄 유지). `DECISIONS.md`는 사용자 소유(`OWNERSHIP.md:10`)이므로 형식 변경도 사용자 확인 후.

### N8. 완료 판정이 너무 쉽게 PASS가 된다 — 중간
- **사실**: `stop_check.py:12`는 `verify.py --no-cad`만 돈다. 그 결과는 PASS(무게 +17 %는 WARN). 같은 시점 `--only cad`는 FAIL. 그래서 CAD를 안 건드린 세션도, CAD를 망친 세션도 Stop 훅을 통과한다. `harness_plan.md:19`의 `acceptance.json`(합격 항목 목록)도 아직 없다.
- **모범 사례**: Anthropic은 에이전트가 일부 진행만 보고 "끝났다"고 선언하는 실패를 관찰했고, 이를 막으려고 `passes` 칸만 바꿀 수 있는 기능 목록을 썼다. ([Anthropic, Effective harnesses](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)) GitHub Spec Kit도 specify → plan → tasks의 각 단계를 관문으로 두고, 바꿀 수 없는 원칙은 `constitution.md`에 둔다. ([github/spec-kit](https://github.com/github/spec-kit), [spec-driven.md](https://github.com/github/spec-kit/blob/main/spec-driven.md))
- **권고**: `verify.py`에 `--budget` 검사(REQUIREMENTS 무게·출력물 범위·T/W 대비 FAIL)를 넣고, Stop 훅은 "이번 세션이 바꾼 경로"에 맞는 검사 묶음을 고른다(CAD 경로를 바꿨으면 CAD 결과 포함). `acceptance.json`은 사용자와 항목을 정한 뒤 만든다.

### N9. 편집 차단 훅의 빈틈 — 중간
- **사실**: `.claude/settings.json`의 PreToolUse matcher는 `Edit|Write|MultiEdit|NotebookEdit`다. Bash의 `sed -i`, `>`, `cp`로는 `REQUIREMENTS.md`를 고칠 수 있다. 잠금 폴더 `design/locks/`가 없어 잠금 규칙도 동작하지 않는다.
- **근거**: matcher는 도구 이름만 거른다. Bash로 쓰는 파일까지 막으려면 Bash에 따로 훅을 걸어야 한다. exit 2는 bypassPermissions 모드에서도 막는다. ([Claude Code Hooks reference](https://code.claude.com/docs/en/hooks), [Hooks guide](https://code.claude.com/docs/en/hooks-guide))
- **권고**: `tools/hooks/guard_bash.py`(명령 문자열에 보호 경로가 쓰기 대상으로 나오면 exit 2)를 만들어 두고, matcher 추가는 사용자 승인 뒤 설정에 넣는다. 워크플로 시작 때 `design/locks/<역할>.lock`을 만들고 끝날 때 지우는 단계를 넣는다.

### N10. 리비전 시작·끝 기록이 없다 — 중간
- **사실**: "rev2"가 언제 시작했고 무엇으로 끝나는지 기록이 없다(태그 없음, `REV2_REQUIREMENTS.md`는 미추적 영어 프롬프트이고 A–I 순서가 뒤섞임). `PROGRESS.md:24`의 "기준선 커밋·태그 cad-rev2"는 아직 미이행.
- **모범 사례**: 하드웨어 저장소는 제작 직전에 태그를 달고 제작 정보를 함께 남긴다. 큰 CAD 바이너리는 Git LFS. ([Libre Space Foundation 하드웨어 개발 지침](https://docs.libre.space/en/stable/how-tos_guides/hw-development-guidelines.html), [Flux – Git for Hardware](https://www.flux.ai/p/blog/git-for-hardware))
- **권고**: `PROGRESS.md`에 리비전 표(`rev | 시작 커밋 | 입력 해시 | 반영 CR | 종료 태그 | verify 결과`)를 둔다. 리비전 종료 = 태그 + 그 시점 verify 전체 결과 저장.

## 4. 우선순위 (고칠 순서)

| 순위 | 할 일 | 관련 | 누가 |
|---|---|---|---|
| 1 | 기준 문서 4개 + 미추적 CAD 원본(`fus_common.py`, `iface_*.py`, `parts_fus_*.py`, `cad/tools/`)을 경로 지정 커밋, 태그 | N1, P6, N4 | 통합 담당 (워크플로 끝난 직후) |
| 2 | 무게 4.4 kg 불일치·12S를 CR로 올리고 사용자 결정 | N3, P11, P2 | 통합 담당이 기록 → 사용자 결정 |
| 3 | PROGRESS를 실제 상태로 갱신, "작업 중" 표에 3개 워크플로 | N5, P9 | 통합 담당 |
| 4 | 리비전 입력 해시 고정 + verify 일치 검사 | N2, N10 | 통합 담당(`tools/`) |
| 5 | verify에 무게 예산·기준 문서 추적·PROGRESS 신선도·CR 형식 검사, Stop 훅 검사 범위 조정 | N8, N6, N1, N5 | 통합 담당(`tools/`) |
| 6 | 워크플로별 브랜치/워크트리 + 단계별 WIP 커밋 | N4, P9 | 사용자 승인 후 |
| 7 | Bash 쓰기 차단 훅, 잠금 파일 운영 | N9 | 스크립트는 `tools/`, 설정은 사용자 승인 |
| 8 | 시편·호버 리그 갈래 시작 | P1, P4 | 사용자 |

## 5. 출처
- Anthropic, Effective harnesses for long-running agents: https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
- Claude Code Checkpointing: https://code.claude.com/docs/en/checkpointing
- Claude Code Hooks reference / guide: https://code.claude.com/docs/en/hooks · https://code.claude.com/docs/en/hooks-guide
- NASA SWE-200 요구사항 변동률: https://swehb.nasa.gov/spaces/SWEHBVD/pages/102695533/SWE-200+-+Software+Requirements+Volatility+Metrics
- Jama 요구사항 변동성: https://www.jamasoftware.com/requirements-management-guide/requirements-traceability/requirements-volatility/
- ECR/ECO: https://www.arenasolutions.com/resources/glossary/engineering-change-request/ · https://www.arenasolutions.com/blog/engineering-change-requests-process/ · https://www.equorum.com/blog/engineering-change-management-guide/
- MADR: https://adr.github.io/madr/ · Google Cloud ADR: https://docs.cloud.google.com/architecture/architecture-decision-records
- GitHub Spec Kit: https://github.com/github/spec-kit · https://github.com/github/spec-kit/blob/main/spec-driven.md
- 하드웨어 형상 관리: https://docs.libre.space/en/stable/how-tos_guides/hw-development-guidelines.html · https://www.flux.ai/p/blog/git-for-hardware
- 이전 감사 출처는 `design/research/audit/process.md` 끝 참조.
