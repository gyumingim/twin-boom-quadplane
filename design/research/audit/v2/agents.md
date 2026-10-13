# 재감사 v2: AI 에이전트 운영과 하네스 (agents)

- 날짜: 2026-10-04 (v1 감사 `../ai-agents.md`, `../method_audit.md` 「AI 에이전트 (D)」 이후 약 1시간 뒤의 상태)
- 범위: 워크플로 운영, 파일 소유, 훅, `tools/verify.py`, 사용량 한도로 중단될 때의 복구, 체크포인트, 비용과 속도, 서브에이전트 보고 방식
- 방법: 현재 파일을 읽기만 함. 실행한 명령은 `python tools/verify.py`, 훅 스크립트에 JSON 입력 넣어 보기(임시 폴더의 테스트 스크립트 사용), `git status`/`git log`, 워크플로 실행 기록(`~/.claude/projects/.../workflows/*.json`) 집계. 프로젝트 파일은 하나도 고치지 않았음.
- 주의: 다른 워크플로 3개가 지금 `design/cad/` 등을 고치는 중이라, CAD 산출물 수치는 움직이는 스냅숏이에요.

## 1. 등급

| | 등급 | 한 줄 |
|---|---|---|
| v1 | **D** | 같은 폴더 동시 작성, 낡은 산출물, 커밋 3개, 점검 진입점 없음 |
| v2 | **C** | 규칙 문서(CLAUDE.md·OWNERSHIP·PROGRESS)와 `verify.py`·훅이 생겨서 구조는 갖춰짐. 하지만 **강제 장치가 새고**(편집 차단 훅이 실패하면 그냥 통과, Bash 쓰기는 못 막음, 잠금 기능이 실제로는 안 쓰임), **체크포인트는 오히려 나빠졌고**(커밋 안 된 변경 약 190 → 700개), 워크플로 27회 중 14회가 중단됨 |

등급 기준(v1과 같음): A = 그대로 진행, B = 방법은 맞고 일부 보완, C = 진행 전에 고칠 결함 있음, D = 작업 구조를 바꿔야 함.

## 2. 현재 상태 측정값 (근거)

| 항목 | 값 | 확인 방법 |
|---|---|---|
| `verify.py` 전체 | `RESULT: FAIL` (PASS 11, FAIL 2, WARN 3), 종료 코드 1, 약 3.2 s | `python tools/verify.py` |
| FAIL 내용 | screw_audit 위반 27(STALE), mass_cg 4122.8 g·LW 949 g(STALE, 16:16 결과) | 같은 실행 |
| computeDesign b=1800 | 추정 5.148 kg (목표 4.4 kg), 빨간 점검 3/66 | 같은 실행 |
| 커밋 | 6개 (v1 때 3개). 마지막 CAD 커밋 15:55, 이후는 하네스 커밋만 | `git log` |
| 커밋 안 된 변경 | **700개** (삭제 379, 수정 242, 추적 안 함 79). 그중 `design/analysis/avl` 490, `design/cad/out` 171 | `git status --porcelain` |
| 태그 | 없음 | `git tag` |
| 워크플로 실행 | 27회 중 **완료 13 / 중단 14** ("Workflow aborted") | 실행 기록 JSON 27개 집계 |
| 중단된 실행 시간 | 합계 약 **475분** (완료된 실행은 517분) | `durationMs` 합 |
| 다시 띄운 묶음 | codecad-revision-1: 3분 안에 4회 실행 / codecad-revision-2-max: 7분 안에 5회 실행 후 6번째는 139분 돌다 중단 | 실행 기록 타임스탬프 |
| 에이전트 수 | 27회 실행에 173명 | `agentCount` 합 |
| 토큰(추정) | 서브에이전트 기록 기준 약 15.6억 토큰. 대부분 캐시 읽기. 한 번의 실행(vtol-design-deep-dive)이 캐시 읽기 6.4억(41 %). 중단된 실행 몫은 캐시 쓰기의 약 35 %, 캐시 읽기의 약 15 % | 서브에이전트 기록 `usage` 합. 중복 줄이 있을 수 있어 **추정** |
| 훅 지연 | guard_edit 약 0.1 s, stop_check 약 2.7 s | `Measure-Command` |

## 3. v1 항목 재판정

| v1 # | 항목 | v2 판정 | 근거 | 남은 일 |
|---|---|---|---|---|
| 1 | 같은 트리 동시 작성 | **일부 고침** | 고친 것: `design/OWNERSHIP.md` 소유표(역할 12개), `CLAUDE.md` 4장(공용 파일은 통합 담당만 고침), 워크플로 프롬프트에 파일 규칙 넣음(예: rev3-prep 스크립트 `COMMON`의 "must NOT modify any file outside ${OUT}"). 남은 것: ① `PROGRESS.md:11` "지금 작업 중" 표에 CAD rev2 한 줄만 있음. 지금 도는 rev3_prep·method-audit-v2·m5015 워크플로는 표에 없음 ② `design/locks/` 폴더가 없고 `AGENT_ROLE` 환경변수도 아무도 설정하지 않음. 그래서 `guard_edit.py:20-28` 잠금 검사는 실제로 한 번도 작동하지 않음 ③ 스크립트 13개 중 `isolation`/worktree를 쓰는 것 0개. 지금도 워크플로 3개가 같은 작업 트리에서 동시에 돎 | 잠금 도구(신규 N4), 작업 중 표를 자동으로 채우기 |
| 2 | 낡은 산출물·문서 | **일부 고침** | 고친 것: `verify.py:208-209`가 파일 시각으로 STALE을 표시함. 남은 것: ① STALE이어도 결과에 영향이 없음(`verify.py:18` "WARN/STALE 은 0"). 예: `driver_path_check`는 STALE인데 PASS ② 같은 시점인데 나사 수가 다름: driver_path 8개, screw_audit 88개. 일부만 검사한 결과가 PASS로 집계됨 ③ `manifest.json` 최상위 키는 `_about, parts, refs`뿐이고 입력 해시가 없음 ④ `design/cad/README.md:8`에 아직 "외피 = LW-PLA" ⑤ 금지 문자열(LW-PLA, M3×16)을 찾는 검사가 없음 | N7. 해시 도장은 CAD 담당(rev3 CR 3번) |
| 3 | 버전 관리·체크포인트 | **악화** | 커밋은 3 → 6개로 늘었지만 늘어난 3개는 하네스 파일뿐(`7054ed1`, `f014dab`, `47bd610`). 커밋 안 된 변경은 v1 때 약 190개 → 지금 700개. 태그 없음. 워크플로 스크립트는 마지막 단계에서만 커밋함(예: `codecad-revision-2-max…js:78`의 `commit` 단계 하나, 게다가 `git add design/cad` 후 `git push`까지 함). 그래서 중간에 중단되면 체크포인트가 하나도 남지 않음 | N5. 단계마다 커밋하고, push는 빼기 |
| 4 | 무게·출력 시간 추정 미검증 | **그대로**(이 영역 밖) | 슬라이서 CLI 도구 없음. `mass_cg.json`은 16:16 결과 그대로 4122.8 g. 계산기는 5.15 kg | sizing·printing 감사로 넘김 |
| 5 | 비행 안전 항목 사람 승인 | **일부 고침** | `OWNERSHIP.md` 사용자 역할에 "비행 안전 항목 승인"이 들어감. 하지만 서명 파일이나 `acceptance.json`은 없음(`harness_plan.md` 3장 4번이 아직 미적용) | acceptance.json에 `human_signoff` 칸 |
| 6 | 자동 검사 묶기, 작성자가 검사를 못 고치게 | **일부 고침** | 고친 것: `tools/verify.py`가 진입점 하나로 PASS/FAIL과 종료 코드를 냄. Stop 훅이 끝날 때 이것을 돌림. 남은 것: ① `tools/verify.py`, `tools/hooks/*.py`, `design/cad/tools/*.py`는 편집 차단 대상이 아님. 시험해 보니 guard가 `tools/verify.py` 편집에 종료 코드 0을 돌려줌 ② 일부러 틀린 변형(mutation) 시험 없음 ③ 한계값이 `verify.py:245-247`에 숫자로 직접 박혀 있음(1400~1600). 계산기는 날개폭에 따라 목표를 바꿈(b=1500에서 0.97~1.11 kg) | N3, N8 |
| 7 | 독립 검토 | **고침(대부분)** | `CLAUDE.md` 4장 "리뷰 담당은 파일을 고치지 않는다". 최근 워크플로는 만든 사람과 판정하는 사람을 나눔(rev3-prep의 Review 단계, method-audit-v2의 Verify 단계 "Default to rejecting"). 아직 `.claude/agents/reviewer.md` 같은 도구 제한 정의는 없음 | 리뷰어 정의를 Edit/Write 없이 두기(사용자 승인) |
| 8 | iface 계약 파일 | 다시 보지 않음(CAD 영역) | — | cad 감사 |
| 9 | 작업 지시 형식 | **일부 고침** | 최근 스크립트는 목표, 쓸 수 있는 경로, 결과 파일 경로, 돌려줄 형식을 줌. method-audit-v2는 JSON 스키마도 씀. 하지만 "끝나기 전에 돌릴 검사 명령"이 빠진 지시가 많음(rev3-prep에는 없음) | 공통 머리말에 `verify.py` 명령과 합격 조건을 넣기 |
| 15 | 속도·재시작 | **악화** | 중단 14/27회, 중단된 실행 시간 약 475분. 같은 워크플로를 짧은 시간에 여러 번 처음부터 다시 띄움(위 측정표) | N5 |
| 16 | 작업 크기·비용 | **그대로** | 스크립트 13개 중 `model:`을 지정한 것은 2개뿐(aero-analysis, codecad-revision-1). 나머지는 세션 모델(Opus)을 그대로 씀. 크기 지침 설정 없음 | N10 |

(v1의 10~14번, 즉 데이터셋 환각, 출처 등급, 공간 추론, 공학 계산, 사용자 전제 검토는 다른 영역 감사(sizing, vtol, cad, process)에서 다뤄요.)

## 4. 새로 찾은 것

### N1. 편집 차단 훅이 실패하면 그냥 통과시킴: 한글 경로 + 인코딩 (높음)
- **현상**: `tools/hooks/guard_edit.py:4-7`은 `json.load(sys.stdin)`가 실패하면 `sys.exit(0)`, 즉 허용해요. 경로 해석이 실패해도 마찬가지예요(`:11-14`).
- **재현**: Git Bash에서는 `PYTHONIOENCODING`이 없고 Python 표준입력이 `cp949`예요. 그 상태에서 `C:\Users\a3162\Desktop\비행기\design\REQUIREMENTS.md` 경로를 담은 JSON을 넣으면 `JSONDecodeError: Invalid \escape`가 나고 종료 코드 0이 나와요. UTF-8 바이트를 cp949로 읽다가 `\` 바이트를 먹어 버리기 때문이에요. 이 프로젝트 경로에는 항상 "비행기"가 들어가니, 절대 경로는 모두 이 영향을 받아요.
  - PowerShell 도구 환경에는 `PYTHONIOENCODING=utf-8:surrogateescape`가 있어서 같은 시험이 종료 코드 2(차단)로 정상이었어요.
  - **실제 훅 실행 환경이 어느 쪽인지는 확인하지 못했어요.** 문서상 Windows의 기본 훅 셸은 Git Bash예요. ([Hooks reference](https://code.claude.com/docs/en/hooks): `"Defaults to "bash", or to "powershell" on Windows when Git Bash isn't installed"`)
- **문서**: 종료 코드가 2가 아니면 막지 않아요: "Any other exit code doesn't block on its own for most hook events". ([Hooks reference](https://code.claude.com/docs/en/hooks)) 그래서 훅이 예외로 죽거나 0으로 끝나면 보호가 사라져요.
- **고칠 것**:
  1. `data = json.loads(sys.stdin.buffer.read().decode("utf-8"))`로 읽기.
  2. Edit나 Write인데 입력을 해석하지 못하면 **차단(종료 코드 2)**으로 바꾸기(fail-closed).
  3. `tools/hooks/test_hooks.py`를 두기: 한글 절대 경로, 소문자 경로, 슬래시 방향을 섞어 차단 2 / 허용 0을 확인하고, `verify.py`에서 돌리기.
- tools만 고치면 됨: **예**

### N2. 편집 차단이 파일 도구에만 걸려 있음, Bash·PowerShell 쓰기는 통과 (중간)
- **현상**: `.claude/settings.json`의 matcher는 `Edit|Write|MultiEdit|NotebookEdit`예요. `sed -i`, `>` 리디렉션, PowerShell `Set-Content`, Python 스크립트로 쓰면 걸리지 않아요. 그런데 에이전트에게 Bash로 파일을 고쳐도 된다고 안내하는 환경도 있어요.
- **문서**: 권한 deny 규칙 `Edit(path)`는 Bash의 `sed`·`tee`·리디렉션 대상에도 적용돼요. 다만 Python·Node가 직접 파일을 여는 경우는 막지 못하고, 그때는 샌드박스가 필요해요: "Read and Edit deny rules apply to Claude's built-in file tools, to file commands Claude Code recognizes in Bash, such as cat, head, tail, sed, and tee, and to the targets of Bash redirections… For OS-level enforcement… enable the sandbox". ([Permissions](https://code.claude.com/docs/en/permissions))
  - 샌드박스는 "applies only to Bash, PowerShell, and Monitor commands and their child processes" ([Permissions](https://code.claude.com/docs/en/permissions), [Sandboxing](https://code.claude.com/docs/en/sandboxing))
- **고칠 것** (사용자 승인 필요, `.claude/settings*`):
  - `permissions.deny`에 `Edit(/design/REQUIREMENTS.md)`, `Edit(/vtol_docs/**)`, `Edit(/mugin_docs/**)`, `Edit(/dummy/**)`, `Edit(/.claude/settings*.json)` 추가.
  - 훅은 보조로 남겨요. 메시지로 `CHANGE_REQUESTS.md`를 안내하는 역할은 훅이 잘해요.
- tools만 고치면 됨: 아니요

### N3. 하네스가 자기 자신을 보호하지 않음 (중간)
- **현상**: guard가 `tools/verify.py`, `tools/hooks/guard_edit.py`, `design/cad/tools/screw_audit.py` 편집에 모두 종료 코드 0을 돌려줘요(시험 결과).
  - `CLAUDE.md` 5장은 "점검을 통과시키려고 한계값을 느슨하게 하지 않는다"고 적고 있지만, 부탁일 뿐이에요.
- **근거**: 코딩 에이전트는 테스트 파일을 고치거나 특정 입력만 하드코딩해서 검사를 통과하기도 해요. ([EvilGenie](https://arxiv.org/html/2511.21654v2), [ImpossibleBench](https://www.lesswrong.com/posts/qJYMbrabcQqCZ7iqm/impossiblebench-measuring-reward-hacking-in-llm-coding-1))
- **고칠 것**:
  1. guard의 보호 목록에 `tools/verify.py`, `tools/hooks/`, `design/cad/tools/`를 넣어요. 단, 환경변수 `AGENT_ROLE`이 `integrator` 또는 `cad-tools`일 때는 통과시켜요.
  2. 아니면 `verify.py`가 자기 파일과 훅 파일의 해시를 마지막 커밋과 비교해서, 바뀌었으면 WARN을 내요.
- tools만 고치면 됨: **예**

### N4. 잠금 기능이 실제로 쓰이지 않음 (중간)
- **현상**: `guard_edit.py:20-28`은 `design/locks/*.lock`을 읽지만, 그 폴더가 없어요. 잠금을 만들거나 지우는 도구도 없고, 워크플로 스크립트도 잠금을 만들지 않아요. "작업 중" 표기는 `PROGRESS.md` 표에 손으로 적는 방식인데, 그 표는 이미 낡았어요(N9).
- **근거**: Anthropic의 C 컴파일러 실험에서는 병렬 에이전트 16개가 `current_tasks/`에 잠금 파일을 써서 일을 맡고, git 동기화로 충돌을 막았어요. 끝나면 잠금 파일을 지웠어요. ([Building a C compiler with a team of parallel Claudes](https://www.anthropic.com/engineering/building-c-compiler))
- **고칠 것**:
  - `tools/lock.py claim <역할> <경로…>` / `release <역할>` / `list`를 만들어요. 잠금 파일에는 시작 시각과 워크플로 ID를 적어요.
  - `verify.py`가 오래된 잠금(예: 6시간 넘음)을 WARN으로 보여요.
  - `PROGRESS.md` "작업 중" 표는 `lock.py list`의 결과를 그대로 옮겨요.
  - 워크플로 공통 머리말 첫 단계에서 claim, 마지막 단계에서 release를 해요.
- tools만 고치면 됨: **예** (스크립트 프롬프트 변경은 오케스트레이터 몫)

### N5. 세션 한도로 중단될 때 대비가 없음: 체크포인트가 워크플로 끝에만 있음 (높음)
- **현상**:
  - 14/27회 중단, 중단된 실행 시간 약 475분(위 측정표).
  - 큰 CAD 워크플로는 한 스크립트 안에서 모듈 작성 → 조립 → 검사 → 커밋을 모두 해요. 커밋은 마지막 단계 하나뿐이에요(`codecad-revision-2-max…js:78`).
  - 중단 뒤에는 새 실행으로 처음부터 다시 띄운 기록이 반복돼요.
- **문서** (2026 기준 Claude Code 워크플로 동작, [Dynamic workflows](https://code.claude.com/docs/en/workflows)):
  - 같은 세션에서 다시 띄우면 완료된 에이전트는 저장된 결과를 돌려줘요. 하지만 **실패한 에이전트 뒤에 시작한 에이전트는, 완료된 것도 모두 다시 돌아요**: "a failure in the middle of a fan-out reruns work that already finished".
  - 사용량 한도에 걸리면 실행이 멈췄다가 한도가 풀린 뒤 이어져요. 이 기능의 조건:
    - Claude Code v2.1.271 이상이어야 해요("on earlier versions, the affected agents fail").
    - 대화형 세션이고, `autoContinueAtUsageLimit`이 켜져 있어야 해요.
    - 백그라운드 세션에서는 멈추지 않고 실패해요.
    - 기다림은 2번까지예요. 3번째에는 실패해요.
  - 새 세션에서는 이전 실행을 이어갈 수 없어요("In a session you start fresh, Claude has no earlier run to relaunch").
  - 스크립트 안에서 `Date.now()`는 예외를 던져요. 다시 띄웠을 때 같은 agent() 호출이 반복되게 하려는 장치예요.
- **업계 관행**: 단계 경계마다 진행을 저장하고, 결과를 쓰는 작업은 다시 돌려도 결과가 같게(멱등) 만들어요. ([Zylos: checkpointing & resumability](https://zylos.ai/research/2026-03-04-ai-agent-workflow-checkpointing-resumability/), [Zylos: durable execution](https://zylos.ai/research/2026-04-24-durable-execution-agent-runtimes/))
  - Anthropic 장시간 에이전트 가이드도 기능마다 커밋하고, 진행 파일로 다음 세션에 넘기라고 해요. ([Effective harnesses](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents))
- **고칠 것**:
  1. **단계별로 워크플로를 쪼개요.** 예: "모듈 작성", "조립·검사", "문서" 3개. 각 단계 끝에 그 단계의 소유 경로만 커밋해요(`git add <경로>`, push 없음).
  2. **에이전트마다 결과 파일과 완료 표시를 남겨요.** 예: `design/research/<x>/<key>.md` + `.done.json`(입력 해시, 시각). 같은 입력으로 다시 시작하면 첫 줄에서 "완료 표시가 있고 입력 해시가 같으면 그대로 반환"하게 해요(멱등).
  3. `tools/checkpoint.py`를 만들어요:
     - `status`: 소유 경로별 커밋 안 된 변경 수, 오래된 잠금, 마지막 verify 결과를 보여 줘요.
     - `save <역할> <경로…>`: verify가 이전보다 나빠지지 않았을 때만 그 경로를 커밋해요.
  4. 사용자 확인 사항:
     - Claude Code 버전이 v2.1.271 이상인지
     - `autoContinueAtUsageLimit`이 켜져 있는지
     - 긴 워크플로를 백그라운드 세션에서 돌리지 않는지
  5. 중단되면 새 실행을 띄우지 말고 **같은 세션에서 같은 스크립트로 다시 띄워요.**
- tools만 고치면 됨: **예** (checkpoint.py). 스크립트 구조 변경은 오케스트레이터 몫이에요.

### N6. 종료 점검이 메인 세션에만 걸려 있음 (중간)
- **현상**:
  - `Stop` 훅만 설정돼 있어요. 워크플로나 서브에이전트가 끝날 때(`SubagentStop`)는 아무 점검도 하지 않아요.
  - 현재 Stop 훅은 `--no-cad`라서 지금 상태(WARN 3, FAIL 0)에서는 통과해요. 그래서 CAD 쪽 FAIL은 어느 세션도 막지 않아요. 이것은 계획대로예요(`harness_plan.md` 4.4).
- **문서**: `SubagentStop`은 서브에이전트가 끝날 때 실행되고 종료를 막을 수 있어요. 서브에이전트 정의의 frontmatter에 훅을 넣을 수도 있어요. ([Sub-agents](https://code.claude.com/docs/en/sub-agents), [Hooks](https://code.claude.com/docs/en/hooks))
- **고칠 것** (설정은 사용자 승인 필요):
  - `SubagentStop` 훅에 0.5 s 이내의 가벼운 점검을 걸어요. 할 일은 두 가지예요: 자기 결과 파일이 있는지, 소유 밖 경로가 바뀌었는지(`git status`와 잠금 비교).
  - `verify.py` 전체는 단계가 끝날 때만 돌려요.
- tools만 고치면 됨: 아니요 (스크립트는 tools에 둘 수 있지만 등록은 settings)

### N7. STALE과 일부만 검사한 결과가 PASS로 집계됨 (중간)
- **현상**:
  - `driver_path_check`가 나사 8개만 검사했는데(screw_audit은 88개) STALE 상태로 PASS예요.
  - `mass_cg`는 manifest보다 4시간 오래됐는데(16:16 대 20:32) 그 숫자가 FAIL 근거로 그대로 보고돼요.
  - `CLAUDE.md` 5장은 "STALE이면 그 결과를 근거로 쓰지 않는다"고 하는데, 도구는 그것을 강제하지 않아요.
- **고칠 것**:
  - STALE 결과는 PASS/FAIL 대신 `STALE`로 집계해요. `--strict`에서는 STALE도 FAIL로 쳐요.
  - 도구끼리 `n_screws`가 다르면 WARN을 내요("일부만 검사").
  - 결과 JSON의 `time`과 manifest 시각의 차이를 함께 보여 줘요.
- tools만 고치면 됨: **예**

### N8. 한계값을 verify.py에 따로 적음: 단일 출처 위반 (낮음)
- **현상**: `verify.py:245-247`에 출력물 1400~1600 g이 숫자로 박혀 있어요. `REQUIREMENTS.md`(1.4~1.6 kg)와 계산기(날개폭에 따라 다른 목표)에 같은 값이 따로 있어요.
  - `CLAUDE.md` 8장의 "숫자를 파일마다 따로 적지 않는다"와 어긋나요.
- **고칠 것**: 계산기 출력(`D.checks`의 목표값)이나 작은 `design/limits.json` 하나에서 읽어요. limits.json은 통합 담당 소유로 둬요.
- tools만 고치면 됨: **예** (verify 쪽 읽기)

### N9. PROGRESS.md가 이미 낡음 (중간)
- **현상**:
  - `PROGRESS.md:38`에 "사용자 승인 대기: Claude Code 훅"이라고 되어 있는데, 훅은 이미 설치되고 커밋됐어요(`47bd610`).
  - `:11` 작업 중 표에는 지금 도는 워크플로 3개 중 1개만 있어요.
  - `:44` 지표 표는 rev2 한 줄뿐이에요. 중단된 워크플로 수 같은 복원력 지표는 없어요.
  - SessionStart 훅이 이 낡은 파일을 모든 세션 맥락에 넣으니(`session_start.py:7`), 낡은 정보가 퍼져요.
- **고칠 것**:
  - 작업 중 표는 잠금(N4)에서 자동으로 만들어요.
  - `verify.py`에 "PROGRESS.md가 마지막 커밋보다 오래됐는지" WARN을 넣어요.
  - 지표 표에 칸을 더해요: 워크플로 시작/완료/중단 수, 커밋 안 된 변경 수.
- tools만 고치면 됨: **예** (점검만. PROGRESS 내용 수정은 통합 담당)

### N10. 비용: 모델 선택과 크기 지침이 없음 (중간)
- **현상**:
  - 스크립트 13개 중 11개가 세션 모델을 그대로 써요.
  - 실행 1회에 에이전트 최대 38명(vtol-design-deep-dive)이었고, 전체 토큰은 추정 약 15.6억이에요(대부분 캐시 읽기).
  - 중단된 실행이 캐시 쓰기의 약 35 %를 차지했어요(**추정**).
- **문서** ([Manage costs](https://code.claude.com/docs/en/costs), [Dynamic workflows – Cost](https://code.claude.com/docs/en/workflows)):
  - "For simple subagent tasks, specify model: haiku"
  - 에이전트 25명 또는 예상 토큰 150만을 넘으면 `Large workflow` 경고를 띄워요.
  - `workflowSizeGuideline`(small/medium/large)으로 목표 에이전트 수를 정할 수 있어요.
  - 워크플로 에이전트의 캐시 수명은 기본 5분이고, `subagentPromptCacheTtl`로 1시간까지 늘릴 수 있어요.
  - Anthropic 멀티 에이전트 조사에서는 토큰을 일반 채팅의 약 15배 썼어요. ([Anthropic multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system))
- **고칠 것**:
  - 단계에 맞는 모델을 써요:
    - 조사·자료 수집·형식 확인: `model: 'sonnet'` 또는 `'haiku'`
    - 설계 판단과 적대적 검증: 세션 모델
  - 스크립트마다 먼저 작은 범위(모듈 1개)로 시험 실행해요.
  - 실행 기록에서 단계별 토큰을 뽑아 `PROGRESS.md` 지표에 적는 `tools/wf_stats.py`를 만들어요. 기록은 `~/.claude/projects/...`에서 읽기만 해요.
- tools만 고치면 됨: 일부 (wf_stats.py는 예, 모델 지정은 스크립트 몫)

### N11. 워크플로가 push와 넓은 add를 함: 커밋 규칙 위반 (중간)
- **현상**: `codecad-revision-2-max…js:78`의 지시가 "`git add design/cad` … `git push`"예요.
  - `CLAUDE.md` 6장은 "push는 사용자가 원할 때만", "자기 소유 파일만 경로로 지정"이라고 해요.
  - 그 실행은 중단돼서 실제 push는 일어나지 않았어요. 하지만 같은 틀을 다시 쓰면 위험해요.
- **고칠 것**:
  - `permissions.ask`에 `Bash(git push *)`를 넣어요(사용자 승인).
  - 워크플로 공통 머리말을 바꿔요: "push 금지, `git add <소유 경로>`만".
- tools만 고치면 됨: 아니요

### N12. 서브에이전트 보고 형식이 스크립트마다 다름 (낮음)
- **현상**:
  - method-audit-v2는 JSON 스키마로 결과를 받아요(`findings[].status/evidence`). 좋은 방식이에요.
  - rev3-prep은 "경로 + 5줄 요약" 자유 글이에요. 그래서 다음 단계가 요약 문자열을 프롬프트에 그대로 붙여요(`JSON.stringify(results)`). 요약이 틀리면 그 오류가 다음 단계로 넘어가요.
- **문서**: `schema`를 주면 결과를 JSON으로 받고, 형식이 맞지 않으면 다시 시도하게 해요. ([Dynamic workflows](https://code.claude.com/docs/en/workflows))
- **고칠 것**: 모든 단계 결과를 `{file, status, verify_result, open_issues[]}` 같은 공통 스키마로 받아요. 다음 단계는 요약 대신 파일을 읽어요.
- tools만 고치면 됨: 아니요

## 5. 잘 된 것 (유지)
- `CLAUDE.md`가 200줄 이하이고, 권위 순서, 검증 명령, 커밋 규칙, 할 것/하지 말 것이 짧게 정리돼 있어요. 문서 권장과 같아요: "Aim to keep CLAUDE.md under 200 lines". ([Manage costs](https://code.claude.com/docs/en/costs))
- `verify.py`는 읽기 전용이고 약 3 s에 끝나요. PASS/FAIL과 종료 코드를 내고, `--no-cad`/`--only` 옵션이 있어요. Stop 훅은 약 2.7 s, guard는 약 0.1 s로 가벼워요.
- 만든 사람과 판정하는 사람을 나눈 구조(리뷰·적대적 검증 단계)가 최근 워크플로에 자리 잡았어요.
- 요구사항 고정과 `CHANGE_REQUESTS.md` 대기열이 생겼어요. guard가 `design/REQUIREMENTS.md`의 상대 경로와 PowerShell 환경의 절대 경로 편집을 차단(2)하는 것을 확인했어요.

## 6. 우선순위 순 할 일

| 순위 | 할 일 | 담당 | 심각도 |
|---|---|---|---|
| 1 | guard_edit 입력을 UTF-8 바이트로 읽고, 해석 실패 시 차단. 훅 시험 스크립트 추가 (N1) | 통합 담당(tools) | 높음 |
| 2 | 지금 상태 기준선 커밋 + 태그. 워크플로를 단계별로 나누고 단계마다 소유 경로만 커밋, push 금지. `tools/checkpoint.py` (N5, v1-3) | 오케스트레이터 + 통합 담당 | 높음 |
| 3 | 사용자 확인: Claude Code ≥ v2.1.271, `autoContinueAtUsageLimit` 켜짐, 중단되면 같은 세션에서 다시 띄우기 (N5) | 사용자 | 높음 |
| 4 | `permissions.deny`에 `Edit(...)` 보호 규칙 추가, `Bash(git push *)`는 ask (N2, N11) | 사용자 승인 | 중간 |
| 5 | `tools/lock.py`와 guard 연동, 작업 중 표 자동화 (N4, N9) | 통합 담당 | 중간 |
| 6 | verify: STALE을 따로 집계, 도구 간 나사 수 불일치 WARN, 하네스 파일 보호, 한계값을 한 곳에서 읽기 (N7, N3, N8) | 통합 담당 | 중간 |
| 7 | 단계별 모델 지정과 크기 지침, `wf_stats.py`로 토큰·중단 지표 기록 (N10) | 오케스트레이터 | 중간 |
| 8 | `SubagentStop` 가벼운 점검, 공통 결과 스키마 (N6, N12) | 사용자 승인 + 오케스트레이터 | 중간/낮음 |

## 출처
- Claude Code Hooks reference: https://code.claude.com/docs/en/hooks
- Claude Code Permissions: https://code.claude.com/docs/en/permissions
- Claude Code Sandboxing: https://code.claude.com/docs/en/sandboxing
- Claude Code Sub-agents: https://code.claude.com/docs/en/sub-agents
- Claude Code Dynamic workflows (resume, usage-limit pause, cost, limits): https://code.claude.com/docs/en/workflows
- Claude Code Manage costs: https://code.claude.com/docs/en/costs
- Claude Code Interactive mode (usage limit auto-continue, v2.1.234+): https://code.claude.com/docs/en/interactive-mode
- Anthropic, Building a C compiler with a team of parallel Claudes: https://www.anthropic.com/engineering/building-c-compiler
- Anthropic, Effective harnesses for long-running agents: https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
- Anthropic, How we built our multi-agent research system: https://www.anthropic.com/engineering/multi-agent-research-system
- Zylos, AI Agent Workflow Checkpointing and Resumability (2026-03): https://zylos.ai/research/2026-03-04-ai-agent-workflow-checkpointing-resumability/
- Zylos, Durable Execution for AI Agent Runtimes (2026-04): https://zylos.ai/research/2026-04-24-durable-execution-agent-runtimes/
- EvilGenie (reward hacking): https://arxiv.org/html/2511.21654v2
- ImpossibleBench: https://www.lesswrong.com/posts/qJYMbrabcQqCZ7iqm/impossiblebench-measuring-reward-hacking-in-llm-coding-1

출처 메모: Zylos 글 두 개는 2순위(업계 조사 블로그)라서 보조 근거로만 썼어요. 워크플로 동작에 대한 주장은 모두 Claude Code 공식 문서를 직접 가져와 확인했어요. 토큰 수치는 로컬 실행 기록을 합산한 **추정**이에요.
