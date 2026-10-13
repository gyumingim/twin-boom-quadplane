# 하네스 조사: Anthropic / Claude Code 공식 자료 (2026-10-04)

"하네스"는 AI 에이전트가 일하는 **작업 환경 전체**를 말해요. 지시 파일(CLAUDE.md), 진행 기록 파일, 합격 기준 목록, 검사 스크립트, 훅(자동 실행 규칙), 서브에이전트 정의, git 체크포인트가 여기에 들어가요.
이 문서는 Anthropic 공식 글과 GitHub 예제를 읽고, **이 쿼드플레인 프로젝트에 어떻게 적용할지**를 정리한 거예요.

- 범위: 조사와 제안만 해요. `design/cad`, `design/modules`, `airframe_design.html`, `build_guide.html`, `design/analysis`는 다른 작업이 수정 중이라 건드리지 않았어요.
- 이미 있는 것: `design/REQUIREMENTS.md`(고정 요구사항), `DECISIONS.md`(결정 기록), `CHANGE_REQUESTS.md`(변경 대기열), `cad/tools/*.py`(나사·드라이버 길·질량 검사), `cad/reviews/*.md`(검토 결과).
- 없는 것: `CLAUDE.md`, `.claude/`(훅·서브에이전트·스킬), 진행 파일, 합격 기준 JSON, 한 번에 돌리는 검사 스크립트. git 커밋은 3개뿐이에요.

---

## 1. 출처 목록

| # | 출처 | 종류 | 핵심 |
|---|---|---|---|
| S1 | [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) | Anthropic 엔지니어링 글 | 초기화 에이전트 + 작업 에이전트, `feature_list.json`, `claude-progress.txt`, `init.sh`, git |
| S2 | [anthropics/claude-quickstarts · autonomous-coding](https://github.com/anthropics/claude-quickstarts/tree/main/autonomous-coding) | GitHub 예제 코드 | S1을 실제로 구현한 코드. `prompts/initializer_prompt.md`, `coding_prompt.md`, `app_spec.txt`, `security.py` |
| S3 | [Harness design for long-running application development](https://www.anthropic.com/engineering/harness-design-long-running-apps) | Anthropic 엔지니어링 글 | 계획·생성·평가 3 에이전트, 스프린트 계약, 자기 평가 편향, 파일로 대화 |
| S4 | [Best practices for Claude Code](https://code.claude.com/docs/en/best-practices) | 공식 문서 | 검증 수단 주기, 탐색→계획→구현→커밋, CLAUDE.md 작성법, 작성자/검토자, 실패 패턴 |
| S5 | [How Claude remembers your project (memory)](https://code.claude.com/docs/en/memory) | 공식 문서 | CLAUDE.md 위치, 200줄 이하, `.claude/rules/`의 경로별 규칙 |
| S6 | [Automate actions with hooks](https://code.claude.com/docs/en/hooks-guide) | 공식 문서 | PreToolUse 차단(exit 2), PostToolUse 자동 실행, SessionStart 컨텍스트 주입, Stop 게이트 |
| S7 | [Subagents](https://code.claude.com/docs/en/sub-agents) | 공식 문서 | `.claude/agents/*.md` 형식, 도구 제한, `isolation: worktree` |
| S8 | [Run parallel sessions with worktrees](https://code.claude.com/docs/en/worktrees) | 공식 문서 | `claude --worktree`, 서브에이전트 worktree 격리, 메인 체크아웃 쓰기 차단 |
| S9 | [Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) | Anthropic 엔지니어링 글 | 압축, 구조화된 노트(NOTES.md), 서브에이전트는 1,000–2,000 토큰 요약만 반환 |
| S10 | [Building agents with the Claude Agent SDK](https://claude.com/blog/building-agents-with-the-claude-agent-sdk) | Anthropic 블로그 | "맥락 수집 → 행동 → 검증 → 반복", 규칙 기반 피드백이 최선 |
| S11 | [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) | Anthropic 엔지니어링 글 | 단순하게 시작, 평가-개선 루프, 실수하기 어려운 도구(poka-yoke) |
| S12 | [anthropics/claude-code · examples/hooks](https://github.com/anthropics/claude-code/tree/main/examples/hooks) | GitHub 예제 | `bash_command_validator_example.py`(명령 검사 훅) |
| S13 | [anthropics/claude-cookbooks · patterns/agents](https://github.com/anthropics/claude-cookbooks) | GitHub 예제 | 오케스트레이터-워커, 평가자-개선자 패턴 노트북 |

---

## 2. 실천 방법별 정리

각 항목은 **출처에서 하는 말 → 쓰는 파일·구조 → 효과 근거 → 이 프로젝트 적용** 순서예요.

### P1. 진행 파일 + git 로그로 세션 사이를 잇기 (S1, S2, S9)

**출처에서 하는 말**
- 긴 작업은 "교대 근무하는 엔지니어가 앞 사람이 한 일을 기억하지 못하는 것"과 같아요. (S1)
- 그래서 매 세션이 같은 순서로 시작해요. (S1)
  1. `pwd`로 작업 폴더 확인
  2. git 로그와 진행 파일 읽기
  3. 기능 목록에서 아직 안 끝난 것 중 우선순위가 가장 높은 **하나**를 고르기
  4. `init.sh`로 환경 띄우기
  5. 기본 동작 검사를 먼저 돌려서, 망가진 상태가 아닌지 확인한 뒤에 작업 시작
- 세션을 끝낼 때는 커밋하고 진행 파일을 갱신해요. "main에 합쳐도 될 만큼 깨끗한 상태"로 남겨요. (S1)
- 구조화된 노트(NOTES.md, 할 일 목록)는 맥락 창 밖의 기억 역할을 해요. (S9)

**쓰는 파일**: `claude-progress.txt`, git 커밋 메시지 (S1, S2)

**효과 근거**: S1의 실패 모드 표에서 "환경이 버그투성이에 기록 없음" 문제의 해결책이 바로 이 두 가지예요. 새 세션이 맥락을 다시 파악하는 데 쓰는 토큰도 줄어요.

**이 프로젝트 적용**
- `design/PROGRESS.md`를 하나 만들어요. 항목마다 이렇게 적어요.
  - 날짜·시각, 작업한 에이전트(역할), 바꾼 파일, 돌린 검사와 결과(통과/실패 수), 다음 할 일
- 감사(`audit/ai-agents.md` 3번)에서 지적한 "커밋 3개, 미커밋 변경 약 190개"를 고쳐요.
  - 검사를 통과할 때마다 커밋해요.
  - 리비전 단위로 태그를 붙여요 (예: `cad-rev2-wing-pass`).
- 지금 다른 작업이 `design/cad`를 수정 중이에요. 그래서 **그 작업이 끝난 뒤** 한 번에 기준 커밋을 만드는 게 첫 단계예요.

### P2. 합격 기준 목록 (기능 목록 JSON, `passes` 필드) (S1, S2)

**출처에서 하는 말**
- 초기화 에이전트가 요구사항을 **200개 이상의 작은 검사 항목**으로 나눠 JSON에 적어요. 처음에는 전부 `"passes": false`예요. (S1)
- 작업 에이전트는 `passes` 값만 바꿀 수 있어요. **항목을 고치거나 지우는 것은 금지**예요. (S1)
- 항목 형식 (S1 원문):

```json
{
  "category": "functional",
  "description": "New chat button creates a fresh conversation",
  "steps": ["Navigate to main interface", "Click the 'New Chat' button", "Verify a new conversation is created"],
  "passes": false
}
```

**효과 근거**: S1의 실패 모드 두 가지를 막아요.
- "일찍 다 됐다고 선언함" → 남은 `false` 항목이 보이니까 막혀요.
- "검사 없이 완료로 표시함" → 검사를 통과해야만 `true`로 바꿔요.

**이 프로젝트 적용**
- `design/acceptance.json`을 만들어요. `REQUIREMENTS.md`의 각 줄을 **기계로 검사할 수 있는 항목**으로 바꿔요. 예:

```json
[
  {"id": "PRT-01", "category": "출력", "description": "모든 출력물이 240×240×240 mm 안에 들어감 (대각 배치 없이)",
   "check": "python design/cad/tools/bbox_check.py", "passes": false, "evidence": ""},
  {"id": "FAS-02", "category": "체결", "description": "나사 길이는 M3×8, ×12, ×20만 사용",
   "check": "python design/cad/tools/screw_audit.py", "passes": false, "evidence": ""},
  {"id": "MAT-01", "category": "재료", "description": "문서·코드에 'LW-PLA', 'PETG', 'ASA', 'M3×16' 문자열 없음",
   "check": "grep 검사", "passes": false, "evidence": ""},
  {"id": "MAS-01", "category": "무게", "description": "이륙 무게 추정이 목표 이하",
   "check": "python design/cad/tools/mass_cg.py", "passes": false, "evidence": ""}
]
```

- 규칙
  - 요구사항을 바꾸고 싶으면 `CHANGE_REQUESTS.md`에 적고, 리비전을 시작할 때 사람이 `acceptance.json` 항목을 고쳐요. 에이전트는 `passes`와 `evidence`만 바꿔요.
  - `evidence`에는 검사 명령과 출력 요약을 남겨요 (S4: "성공했다고 말하지 말고 증거를 보여 주게 하라").
- 이렇게 하면 감사에서 지적한 "요구사항이 도중에 바뀌어 CAD를 약 8번 다시 시작함"이 줄어요. 이미 만든 `REQUIREMENTS.md` → `CHANGE_REQUESTS.md` 흐름에 **검사 가능한 형태**가 더해지는 거예요.

### P3. 한 번에 돌리는 환경·검사 스크립트 (`init.sh` 역할) (S1, S4, S10)

**출처에서 하는 말**
- `init.sh`로 환경을 매번 같은 방식으로 띄워요. 세션마다 "어떻게 실행하지?"를 추측하지 않게 해요. (S1)
- "Claude는 작업이 끝나 보이면 멈춰요. 돌릴 수 있는 검사가 없으면 '끝나 보임'이 유일한 신호가 돼요." 검사가 있으면 Claude가 스스로 고치고 다시 돌려요. (S4)
- "가장 좋은 피드백은 출력에 대한 분명한 규칙을 주고, 어떤 규칙이 왜 실패했는지 알려 주는 것." (S10)
- 시각 작업에는 스크린샷·렌더 확인이 도움이 돼요. (S10, S4)

**효과 근거**: S4는 이것을 "지켜봐야 하는 세션과 맡겨 두고 떠날 수 있는 세션의 차이"라고 해요. S1에서도 브라우저 자동 검사를 붙이자 코드만 읽어서는 못 찾던 버그를 찾았어요.

**이 프로젝트 적용**
- `design/check_all.py` 하나를 만들어서 아래를 순서대로 돌리고, 항목별 통과/실패와 종료 코드를 내게 해요.
  1. 산출물 신선도: STL/JSON의 `meta.inputs` 해시가 현재 소스와 같은지 (감사 2번 권장)
  2. 출력 크기 240 mm, 나사 3종(`screw_audit.py`), 드라이버 직선 진입(`driver_path_check.py`)
  3. 질량·CG(`mass_cg.py`)와 목표 비교
  4. 금지 문자열 grep (LW-PLA, PETG, ASA, M3×16, horn_ail 등)
  5. HTML 문서 숫자와 `geom_*.json` 값 일치 검사 (같은 숫자를 두 군데 손으로 적지 않기)
  6. 3면도 PNG 렌더(`assembly_views.py`) → 에이전트가 그림으로 눈 확인 (S10의 시각 피드백)
- 결과는 `acceptance.json`의 `passes`/`evidence`에 그대로 써요.
- Windows 환경이니 `init.sh` 대신 `python` 스크립트(또는 `.ps1`)로 만들어요.

### P4. CLAUDE.md: 짧고, 검사 명령과 규칙만 (S4, S5)

**출처에서 하는 말**
- CLAUDE.md는 매 세션 시작 때 읽혀요. 들어갈 것: Claude가 추측 못 하는 명령, 테스트 방법, 저장소 규칙, 프로젝트 고유 결정, 흔한 함정. 뺄 것: 코드를 읽으면 알 수 있는 것, 자주 바뀌는 정보, 긴 설명. (S4)
- "줄마다 '이걸 지우면 Claude가 실수할까?'를 물어보고, 아니면 지워라. 길어진 CLAUDE.md는 실제 지시를 무시하게 만든다." (S4)
- **200줄 이하**를 목표로 해요. 일부 폴더에만 해당하는 규칙은 `.claude/rules/`에 `paths:`를 달아 두면, 그 파일을 다룰 때만 읽혀요. (S5)
- 하위 폴더의 CLAUDE.md는 Claude가 그 폴더 파일을 읽을 때 불러와져요. (S5)
- CLAUDE.md는 "조언"이에요. 꼭 막아야 하는 것은 훅으로 해요. (S4, S5)

**이 프로젝트 적용** (예시 뼈대)

```markdown
# 쿼드플레인 설계 프로젝트
- 요구사항 기준: design/REQUIREMENTS.md (에이전트가 직접 수정 금지, 변경은 CHANGE_REQUESTS.md에)
- 결정 기록: design/DECISIONS.md / 진행 기록: design/PROGRESS.md / 합격 기준: design/acceptance.json
## 세션 시작 순서
1. PROGRESS.md 끝부분과 `git log --oneline -10` 읽기
2. `python design/check_all.py` 실행해 현재 상태 확인
3. acceptance.json에서 false인 항목 하나를 골라 작업
## 끝낼 때
- check_all.py 통과 결과를 evidence에 적고, PROGRESS.md에 한 줄 추가, 커밋
## 규칙
- 재료는 일반 PLA만. 나사는 M3×8/12/20만.
- 숫자는 geom_*.json / manifest.json에서 생성. 문서에 손으로 숫자 적지 않기.
- 한 파일은 한 에이전트만 수정 (소유 표: design/OWNERS.md)
- 사용자에게 보이는 글은 한국어.
```

- `design/cad/CLAUDE.md`(build123d 규칙: 구멍은 한 번에 빼기, 결과에 입력 해시 기록), `design/analysis/CLAUDE.md`(AVL/XFOIL 실행법)처럼 폴더별로 나눠요. 단, 이 폴더들은 지금 다른 작업 중이라 그 작업이 끝난 뒤에 넣어요.

### P5. 훅: 반드시 지켜야 하는 규칙은 자동으로 강제 (S4, S6, S12)

**출처에서 하는 말**
- "훅은 결정론적이고 매번 실행이 보장된다. CLAUDE.md 지시는 조언일 뿐이다." (S4)
- 쓸 수 있는 시점: `SessionStart`, `PreToolUse`(도구 실행 전, 차단 가능), `PostToolUse`(실행 후), `Stop`(응답을 끝낼 때), `SubagentStop`, `PreCompact` 등. (S6)
- `PreToolUse`에서 스크립트가 **종료 코드 2**를 내면 그 동작이 막혀요. 공식 예시가 "보호 파일 수정 차단"(`.claude/hooks/protect-files.sh`)이에요. (S6)
- `SessionStart`에 `compact` 매처를 걸면, 맥락 압축 뒤에 중요한 내용을 다시 넣어 줄 수 있어요. (S6)
- `Stop` 훅으로 검사 스크립트를 돌려서, 통과할 때까지 턴이 끝나지 않게 할 수 있어요. (S4)
- 설정 위치: `.claude/settings.json`의 `hooks` 블록. (S6)

**이 프로젝트 적용** (`.claude/settings.json` 제안)

| 훅 | 매처 | 하는 일 | 막는 문제 |
|---|---|---|---|
| PreToolUse | `Edit\|Write` | `REQUIREMENTS.md`, `acceptance.json`의 항목 정의, 다른 에이전트 소유 파일 수정 시 exit 2 | 요구사항 임의 변경, 동시 수정 충돌 |
| PostToolUse | `Edit\|Write` (`*.py` in cad) | 바뀐 모듈만 빠른 검사(문법·금지 문자열) | 오래된 문구 재유입 |
| SessionStart | `startup\|compact` | `PROGRESS.md` 마지막 20줄과 `acceptance.json` 실패 항목 수를 맥락에 넣기 | 새 세션이 상태를 모르고 시작 |
| Stop | (전체) | `check_all.py --quick` 실패 시 차단 (연속 차단 횟수 제한 있음) | 검사 없이 "완료" 선언 |

- Windows라서 공식 예시의 `bash + jq` 대신 `python` 스크립트로 써요 (표준 입력의 JSON을 `json.load(sys.stdin)`으로 읽기).
- 훅은 `update-config` 스킬이나 `/hooks` 명령으로 설정해요.

### P6. 서브에이전트: 역할을 좁히고, 도구를 제한하고, 요약만 돌려받기 (S4, S7, S9)

**출처에서 하는 말**
- 서브에이전트는 자기 맥락 창에서 일하고 요약만 돌려줘요. 탐색에 수만 토큰을 써도 돌려주는 것은 보통 **1,000–2,000 토큰**이에요. (S9)
- 형식: `.claude/agents/<이름>.md`, 앞부분에 `name`, `description`, `tools`, `model`, 선택으로 `isolation: worktree`, `permissionMode`, `maxTurns`. (S7)
- 한 가지 일만 맡기고, 읽기 전용 일에는 `tools: Read, Grep, Glob`처럼 도구를 제한해요. (S7)

**이 프로젝트 적용** (제안 파일)

| 파일 | 역할 | 도구 | 비고 |
|---|---|---|---|
| `.claude/agents/cad-integrator.md` | `build_all.py`, `cadlib.py`, `iface_*.py`, `out/manifest.json`을 고치는 **유일한** 에이전트 | 전체 | 감사 1번 권장 "통합 담당 하나" |
| `.claude/agents/cad-module.md` | 자기 `parts_*.py`와 `out/<module>/`만 수정 | Read, Edit, Write, Bash | `isolation: worktree` |
| `.claude/agents/reviewer.md` | 변경을 `acceptance.json`·`REQUIREMENTS.md` 기준으로 검토, 결함만 보고 | Read, Grep, Glob, Bash(검사 실행) | 쓰기 금지 |
| `.claude/agents/researcher.md` | 웹 조사, 출처 URL 필수 | WebSearch, WebFetch, Read, Write(research/만) | 사양 환각 방지 (감사 10·11번) |

### P7. 생성과 평가를 나누기 (작성자/검토자, 평가자) (S3, S4, S11)

**출처에서 하는 말**
- "자기 작업을 평가하라고 하면, 에이전트는 사람이 보기에 분명히 평범한 품질이어도 자신 있게 칭찬하는 경향이 있다." 생성자와 평가자를 나누는 편이 "훨씬 다루기 쉬웠다". (S3)
- 각 단계 전에 생성자와 평가자가 "완료의 정의"를 계약으로 정해요 (스프린트 계약). (S3)
- 에이전트끼리는 **파일로** 대화해요. 한 에이전트가 파일을 쓰고, 다른 에이전트가 읽고 답해요. (S3)
- 새 맥락의 검토자는 방금 쓴 코드에 치우치지 않아요. 단, "결함을 찾으라고 하면 멀쩡해도 뭔가 찾아낸다". 그래서 정확성이나 요구사항에 영향이 있는 것만 보고하게 해요. (S4)
- 평가-개선 루프는 평가 기준이 분명할 때 잘 맞아요. (S11)

**효과 근거 (비용)**: S3의 레트로 게임 메이커 예시에서 단독 실행은 20분·9달러, 전체 하네스는 6시간·200달러였어요 (20배 이상 비쌈). 대신 결과 품질이 크게 좋아졌어요. 즉 **평가 단계는 중요 지점에만** 써야 해요.

**이 프로젝트 적용**
- 이미 `cad/reviews/*.md`로 검토 단계가 있어요. 여기에 두 가지를 더해요.
  1. 검토 전에 `check_all.py`의 신선도 검사를 통과해야 해요. 감사에서 날개 검토가 15:04에 만든 옛 동체 STL을 보고 잘못된 경고를 낸 일을 막아요.
  2. 작업 시작 전에 "이번 작업의 완료 조건"(어떤 `acceptance.json` 항목을 `true`로 만들지)을 `PROGRESS.md`에 먼저 적어요 (스프린트 계약의 가벼운 형태).
- 비행 안전 항목(스파 강도, 붐 고정, CG)은 에이전트 검토 뒤에 **사람이 승인**해요 (감사 5번).

### P8. 동시 작업은 worktree로 격리하고, 수를 제한하기 (S4, S7, S8)

**출처에서 하는 말**
- worktree는 같은 저장소의 별도 작업 폴더예요. 한 세션의 수정이 다른 세션 파일에 닿지 않아요. (S8)
- `claude --worktree <이름>` → `.claude/worktrees/<이름>/`에 생성. 서브에이전트에 `isolation: worktree`를 주면 메인 체크아웃 파일 수정과 명령이 **막혀요**. (S8)
- `.claude/worktrees/`는 `.gitignore`에 넣어요. (S8)
- worktree는 **git 저장소가 있어야** 하고, 기본은 원격 기본 브랜치에서 갈라져요. 진행 중인 작업에서 가르려면 `worktree.baseRef: "head"`. (S8)

**이 프로젝트 적용**
- 감사 1번 문제(여러 에이전트가 같은 `cad/` 폴더를 동시에 수정)를 직접 해결해요.
- 단, worktree는 커밋된 파일만 가져가요. 그래서 **P1의 기준 커밋이 먼저** 있어야 해요. 미커밋 변경 약 190개가 있는 지금은 worktree를 써도 옛 상태에서 시작해요.
- 큰 STEP 파일과 `out/cache/`는 gitignore 상태라 worktree에 없어요. 필요하면 `.worktreeinclude`에 적거나 worktree 안에서 다시 생성해요.
- 동시에 쓰는 에이전트는 3–4개 이하로 해요 (감사 1번).

### P9. 탐색 → 계획 → 구현 → 커밋, 그리고 맥락 관리 (S4, S9)

**출처에서 하는 말**
- 큰 변경은 계획 모드에서 먼저 조사하고 계획을 세운 뒤 구현해요. 한 문장으로 설명되는 작은 수정은 바로 해요. (S4)
- 큰 기능은 Claude가 먼저 사용자에게 질문(인터뷰)하고 `SPEC.md`를 쓰게 한 뒤, **새 세션**에서 구현해요. 좋은 명세는 관련 파일, 범위 밖 항목, 끝의 검증 단계를 담아요. (S4)
- 같은 문제로 두 번 넘게 고쳐 달라고 했으면 `/clear` 하고 더 나은 첫 지시로 다시 시작해요. (S4)

**이 프로젝트 적용**
- CAD 리비전마다: 인터뷰 → `CHANGE_REQUESTS.md` 확정 → `REQUIREMENTS.md`·`acceptance.json` 갱신 → 새 세션에서 구현. 이것이 "재시작 약 8회"를 막는 핵심 순서예요.
- 리비전 도중에 새 요구가 생기면 바로 반영하지 않고 `CHANGE_REQUESTS.md`에만 적어요 (이미 결정됨, `DECISIONS.md` 2026-10-04).

### P10. 하네스는 단순하게 시작하고, 필요 없는 부분은 걷어내기 (S3, S11)

**출처에서 하는 말**
- "복잡도는 결과가 분명히 좋아질 때만 더하라." (S11)
- "하네스의 각 요소는 모델이 혼자 못 하는 일에 대한 가정을 담고 있다. 그 가정은 틀릴 수 있고, 모델이 좋아지면 금방 낡는다." 그래서 하나씩 빼 보며 정말 필요한 것만 남겨요. (S3)
- 실제로 새 모델이 나오자 S3 팀은 스프린트 단위 나누기를 없앴어요. 평가자는 계속 남겼어요. (S3)

**이 프로젝트 적용**: 아래 순서대로 하나씩 도입하고, 효과가 없는 것은 걷어내요.

---

## 3. 이 프로젝트 도입 순서 (제안)

`design/cad` 등을 수정 중인 작업이 끝난 뒤에 진행해요.

| 단계 | 할 일 | 만드는 파일 | 막는 감사 지적 |
|---|---|---|---|
| 1 | 현재 상태 기준 커밋 + 태그 | (git) | 커밋 3개, 되돌릴 지점 없음 |
| 2 | 루트 `CLAUDE.md` (200줄 이하) | `CLAUDE.md` | 세션마다 규칙 다시 설명 |
| 3 | 진행 파일 + 합격 기준 | `design/PROGRESS.md`, `design/acceptance.json` | 일찍 완료 선언, 요구사항 흔들림 |
| 4 | 한 번에 돌리는 검사 | `design/check_all.py` (+ 입력 해시 기록) | 오래된 산출물, 검사 없는 완료 |
| 5 | 파일 소유 표 + 서브에이전트 정의 | `design/OWNERS.md`, `.claude/agents/*.md` | 같은 파일 동시 수정 |
| 6 | 훅 | `.claude/settings.json`, `.claude/hooks/*.py` | 규칙이 지시로만 있어서 무시됨 |
| 7 | worktree로 모듈 병렬 작업 | `.gitignore`에 `.claude/worktrees/` | 같은 폴더 동시 작성 |

예상 효과는 출처의 정성적 근거에 기반한 거예요. 이 프로젝트에서 실제로 측정한 값은 아니에요. 도입 뒤에는 이런 값을 `PROGRESS.md`에서 세어 보면 좋아요: 리비전당 재시작 횟수, 검토에서 "오래된 산출물" 오탐 수, 커밋 수.

## 4. 주의할 점

- **비용**: 평가자·멀티 에이전트는 토큰을 많이 써요 (S3: 20배 이상). 비행 안전 항목과 리비전 끝에만 써요.
- **훅 무한 루프**: Stop 훅이 계속 실패하면 턴이 막혀요. 연속 차단 상한이 있지만, 빠른 검사(`--quick`)만 걸어요. (S4, S6)
- **CLAUDE.md 비대화**: 감사 결과를 다 넣지 말아요. 반복해서 틀린 것만 넣어요. (S4)
- **검토자의 과잉 지적**: 결함을 찾으라고 하면 뭔가 찾아요. 정확성·요구사항 영향만 보고하게 해요. (S4)
- **worktree 전제**: git 저장소와 기준 커밋이 있어야 의미가 있어요. (S8)
