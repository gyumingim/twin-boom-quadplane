# 에이전트 하네스: GitHub·공개 자료 조사 (2026-10-04)

- 목적: AI 에이전트가 이 프로젝트(쿼드플레인 설계 문서, AVL/XFOIL, build123d CAD)에서 덜 헤매고, 덜 다시 시작하고, 서로 덮어쓰지 않게 해 주는 "하네스"(에이전트 주변의 파일·규칙·검사 장치) 사례를 정리해요.
- 배경: `audit/method_audit.md`에서 지적된 문제는 다섯 가지예요. 요구사항이 바뀌어 CAD를 약 8번 다시 시작함, 같은 폴더를 동시에 수정함, 오래된 산출물이 남음, 커밋이 3개뿐임, 자동 시험(테스트 하네스)이 없음.
- 이미 있는 것: `design/REQUIREMENTS.md`(고정), `design/DECISIONS.md`, `design/CHANGE_REQUESTS.md`, `design/cad/tools/*.py` 검사기, `iface_*.py` 계약 파일.
- 없는 것: 루트의 `AGENTS.md`/`CLAUDE.md`, `.claude/` 설정.

## 1. 한눈에 보기

| # | 사례 (출처) | 핵심 파일·구조 | 효과 근거 | 이 프로젝트 적용 우선순위 |
|---|---|---|---|---|
| 1 | Anthropic 장시간 에이전트 하네스 | `feature_list.json`(모든 항목을 `passes:false`로 시작), `claude-progress.txt`, `init.sh`, 세션마다 git 커밋 | 정량 수치 없음. 너무 이른 "완료" 선언, 반쯤 끝난 작업, 상태 파악에 드는 시간 낭비를 없앴다고 보고 | 높음 |
| 2 | AGENTS.md 표준 (+ CLAUDE.md) | 루트에 두는 짧은 지시 파일: 빌드·시험 명령, 규칙, 금지 사항 | 실행 시간 중앙값 −28.6 %, 출력 토큰 −16.6 % (PR 124개). 단, LLM이 자동 생성한 파일은 성공률이 떨어지고 비용이 20 % 넘게 늘었음. 사람이 쓴 파일은 +2.4 %p | 높음 |
| 3 | OpenAI "하네스 엔지니어링" (Codex) | 약 100줄짜리 `AGENTS.md`를 "지도"로 쓰고, 세부 내용은 `docs/`(design-docs, exec-plans, product-specs, references)에 둠. 맞춤 린터·구조 시험, 정리용 백그라운드 에이전트 | 5개월 동안 3→7명이 약 100만 줄, PR 약 1,500개(1인당 하루 3.5개)를 만들었고 손으로 쓴 코드는 0줄. 처음엔 느렸고 하네스를 고친 뒤 빨라짐 | 높음 |
| 4 | GitHub spec-kit (스펙 주도 개발) | `constitution.md`, `specs/NNN-기능/spec.md·plan.md·tasks.md·research.md·contracts/`, `[NEEDS CLARIFICATION]` 표시, `[P]` 병렬 표시 | 공식 문서의 자체 주장뿐(스펙→작업 목록 15분, 기존 방식 12시간). 독립 측정 없음 | 중간 |
| 5 | Task Master (claude-task-master) | PRD → `tasks.json`(id, 의존성, 상태, 복잡도, 시험 전략), `task-master next` | 독립 측정 없음. 의존 순서에 맞춰 다음 작업 하나만 고르게 해 줌 | 중간 (방식만 가볍게 빌림) |
| 6 | SWE-agent (NeurIPS 2024) | 에이전트용 인터페이스(ACI): 편집 직후 린터 실행, 오류를 만드는 편집 거부, 100줄 보기 창 | 전용 편집기를 빼면 18.0 %→10.3 %, 린트 없는 편집기는 15.0 %. 셸만 쓸 때보다 상대 +64 % | 높음 (검사 자동 실행) |
| 7 | Claude Code 훅·worktree | `.claude/settings.json` 훅(PostToolUse, Stop), `claude --worktree`, 서브에이전트 `isolation: worktree` | 훅은 지시문과 달리 "매번" 실행됨(결정적). 병렬 작업끼리 파일이 충돌하지 않게 막음 | 높음 |
| 8 | Anthropic 멀티 에이전트 연구 시스템 | 오케스트레이터 + 워커 구조. 워커는 결과를 파일로 저장하고 경로만 돌려줌 | 연구 과제에서 단일 에이전트보다 +90.2 %. 단, 맥락을 공유해야 하거나 서로 의존이 많은 일(대부분의 코딩)에는 맞지 않고, 토큰을 약 15배 씀 | 높음 (경계 설정) |
| 9 | OpenHands 저장소 설정 | `.openhands/setup.sh`(세션마다 실행), `.openhands/microagents/repo.md` 또는 `skills/` | 측정 없음. 세션마다 환경을 다시 파악하는 수고를 줄이려는 목적 | 낮음 (개념만 참고) |
| 10 | aider 규칙 파일 | `CONVENTIONS.md`를 읽기 전용(`--read`)으로 불러옴, `.aider.conf.yml` | 측정 없음. 읽기 전용 + 캐시로 규칙 파일이 바뀌는 것을 막음 | 낮음 (개념만 참고) |
| 참고 | METR 무작위 대조 실험 (2025) | — | 숙련 개발자 16명·과제 246개: AI를 쓰면 19 % 느렸는데, 본인들은 20 % 빨라졌다고 생각함. "빨라졌다"는 느낌을 측정 없이 믿으면 안 된다는 근거 | — |

## 2. 사례별 정리

### 2.1 Anthropic: 장시간 에이전트용 하네스
- 출처: [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents), 예제 저장소 [anthropics/cwc-long-running-agents](https://github.com/anthropics/cwc-long-running-agents)
- 구조
  - 첫 세션(초기화 에이전트)이 네 가지를 만들어요. `feature_list.json`(모든 기능을 자세히 적고 전부 실패 상태로 시작), `claude-progress.txt`(진행 기록), `init.sh`(실행과 기본 시험), 그리고 첫 git 커밋이에요.
  - 이후 세션(코딩 에이전트)은 시작할 때 항상 같은 순서를 따라요. 작업 폴더 확인 → `git log`와 진행 기록 읽기 → 기능 목록에서 하나 고르기 → `init.sh`로 기본 시험 → 그 기능 하나만 작업 → 커밋 → 진행 기록 갱신.
  - 규칙: "시험을 지우거나 고치는 것은 허용되지 않음". 기능 목록을 Markdown이 아니라 JSON으로 둔 것은, 모델이 JSON 파일은 함부로 덮어쓰는 일이 적었기 때문이에요.
  - 단위 시험만 돌릴 때보다, 사람처럼 처음부터 끝까지(브라우저 자동화로) 확인하게 했을 때 결과가 훨씬 좋았어요.
- 효과: 수치는 없어요. 실패 유형 4가지(너무 이른 완료 선언, 반쯤 끝난 기능, 시험 없이 완료 표시, 환경 파악에 드는 낭비)가 줄었다고 보고했어요.
- 이 프로젝트 적용
  - `design/cad/`에 `checks.json`(가칭)을 둬요. 항목마다 `{id, 설명, 검사 명령, passes}`를 적어요. 예: "출력물이 전부 240 mm 이내", "인서트 보스가 솔리드", "나사는 3종만 사용", "질량 1.4~1.6 kg", "AVL 형상 = 현재 파라미터".
  - `PROGRESS.md`(또는 `.txt`)에 세션마다 "한 일 / 남은 일 / 깨진 것"을 3줄로 남겨요.
  - `run_checks.ps1`(또는 `make_all.py --check`) 하나로 모든 검사기를 돌려요. `init.sh`와 같은 역할이에요.
  - "검사 항목을 지우거나 기준을 느슨하게 바꾸려면 사용자 승인이 필요"하다는 규칙을 적어 둬요.
  - 한 세션 = 한 항목 = 한 커밋. 커밋이 3개뿐인 문제와 재시작 문제를 함께 줄여 줘요.

### 2.2 AGENTS.md 표준과 실제 효과 연구
- 출처: [agentsmd/agents.md](https://github.com/agentsmd/agents.md), [Socket 소개 글](https://socket.dev/blog/agents-md-gains-traction-as-an-open-format-for-ai-coding-agents)
- 내용: 저장소 루트에 두는 "에이전트용 README"예요. 설치·빌드·시험 명령, 코드 규칙, 금지 사항을 적어요. Linux Foundation이 관리하고, 6만 개가 넘는 저장소가 쓰며, Codex·Cursor·Copilot·Gemini CLI·aider 등 20여 개 도구가 읽어요. Claude Code는 `CLAUDE.md`를 읽기 때문에, `CLAUDE.md`에 `@AGENTS.md` 한 줄을 넣어 연결하거나 같은 내용을 유지해야 해요.
- 효과 근거 (서로 반대 결과라 둘 다 적어 둠)
  - [Lulla 외, arXiv 2601.20404](https://arxiv.org/abs/2601.20404): 저장소 10개, PR 124개에서 AGENTS.md가 있을 때와 없을 때를 비교했어요. 실행 시간 중앙값 98.6 s→70.3 s(−28.6 %), 출력 토큰 중앙값 −16.6 %, 품질은 비슷했어요.
  - [Evaluating AGENTS.md, arXiv 2602.11988](https://arxiv.org/abs/2602.11988): LLM이 자동 생성한 맥락 파일은 성공률이 조금 떨어졌고(SWE-bench Lite −0.5 %p, AgentBench −2 %p), 추론 비용은 20 % 넘게 늘었어요. 사람(개발자)이 쓴 파일은 평균 +2.4 %p였어요.
- 결론: **짧게, 사람이 직접 고른 내용만** 넣어요. `/init`으로 자동 생성한 긴 파일을 그대로 두면 오히려 손해일 수 있어요.
- 이 프로젝트 적용: 루트에 60~100줄짜리 `AGENTS.md`를 두고 `CLAUDE.md`에서 참조해요. 넣을 내용은 다섯 가지예요.
  1. 진실의 원천 순서: REQUIREMENTS.md > DECISIONS.md > 파라미터 파일 > 산출물
  2. 폴더 소유권 표
  3. 검사 명령 한 줄
  4. 금지 사항: 요구사항 직접 수정, 다른 에이전트 폴더 수정, 검사 기준 완화
  5. 끝낼 때 할 일: 검사 실행, PROGRESS 갱신, 커밋

### 2.3 OpenAI: 하네스 엔지니어링 (Codex)
- 출처: [Harness engineering: leveraging Codex in an agent-first world](https://openai.com/index/harness-engineering/). 원문은 접속이 막혀서 요약본 [madplay](https://madplay.github.io/en/post/harness-engineering)으로 확인했어요.
- 구조
  - `AGENTS.md`는 백과사전이 아니라 **지도**예요(약 100줄). 더 자세한 문서를 가리키기만 해요.
  - 자세한 내용은 `docs/design-docs/`, `docs/exec-plans/`(진행 중·완료된 실행 계획), `docs/product-specs/`, `docs/references/`, `ARCHITECTURE.md`, `QUALITY_SCORE.md` 등에 둬요.
  - 규칙을 문장으로만 두지 않고 **맞춤 린터와 구조 시험으로 강제**해요. 린터 오류 메시지에 "이렇게 고쳐라"를 넣어서 에이전트가 스스로 고치게 해요.
  - 백그라운드 에이전트가 주기적으로 오래된 문서와 코드 찌꺼기를 찾아 정리 PR을 열어요("가비지 컬렉션").
- 효과: 2025-08~2026-01에 엔지니어 3→7명이 약 100만 줄, PR 약 1,500개(1인당 하루 약 3.5개)를 만들었고 손으로 쓴 코드는 0줄이었어요. 처음엔 느렸고 하네스를 고친 뒤 빨라졌다고 해요. 자체 보고이고 대조군은 없어요.
- 이 프로젝트 적용
  - 검사기(`design/cad/tools/*.py`)가 실패할 때 "무엇이 틀렸고 어떤 파라미터를 바꾸면 되는지"를 알려 주게 해요.
  - 산출물마다 입력 해시와 생성 시각을 기록해요. "오래된 산출물" 검사기는 해시가 안 맞으면 실패로 처리해요(CHANGE_REQUESTS 3번과 같은 방향).
  - 큰 작업은 `docs/exec-plans/`처럼 `design/plans/NNN-제목.md`에 계획을 먼저 쓰고, 사용자가 확인한 뒤 실행해요.

### 2.4 GitHub spec-kit (스펙 주도 개발)
- 출처: [github/spec-kit](https://github.com/github/spec-kit), [spec-driven.md](https://github.com/github/spec-kit/blob/main/spec-driven.md)
- 구조: `/speckit.constitution` → `/speckit.specify` → `/speckit.clarify` → `/speckit.plan` → `/speckit.tasks` → `/speckit.analyze` → `/speckit.implement` 순서로 진행해요.
  - `memory/constitution.md`: 바꿀 수 없는 원칙("NON-NEGOTIABLE", 예: 실패하는 시험을 먼저 작성)
  - `specs/NNN-기능/`: `spec.md`(무엇을, 왜), `plan.md`(어떻게), `tasks.md`(작업 목록, 병렬로 할 수 있는 작업은 `[P]`), `research.md`, `data-model.md`, `contracts/`, `quickstart.md`
  - 모호한 곳은 `[NEEDS CLARIFICATION]`으로 표시하고, 사람이 답할 때까지 다음 단계로 넘어가지 않아요. 계획 단계에서 "헌법 관문"(단순성 등)을 확인해요.
- 효과: 공식 문서의 자체 주장뿐이에요(문서화 12시간 → 15분). 독립 측정은 찾지 못했어요([DevOps.com](https://devops.com/githubs-spec-kit-puts-the-spec-back-in-software-development/), [Tessl 검토](https://tessl.io/blog/a-look-at-spec-kit-githubs-spec-driven-software-development-toolkit)).
- 이 프로젝트 적용: 도구를 설치할 필요는 없어요. 이미 `REQUIREMENTS.md`(constitution + spec 역할)와 `CHANGE_REQUESTS.md`가 있으니 두 가지만 빌려 오면 돼요.
  - 리비전마다 `spec → plan → tasks` 3단계를 문서로 남기고, plan 단계에서 사용자 승인을 받아요.
  - 요구사항에서 정해지지 않은 값(예: 모터 KV, 프롭)은 `[확인 필요]`로 표시해요. 이 표시가 남아 있으면 CAD 작업을 시작하지 않아요. 요구사항 변경으로 다시 시작하는 일을 앞단에서 막는 장치예요.

### 2.5 Task Master
- 출처: [eyaltoledano/claude-task-master](https://github.com/eyaltoledano/claude-task-master), [README-task-master.md](https://github.com/eyaltoledano/claude-task-master/blob/main/README-task-master.md)
- 구조: PRD 문서를 `parse-prd`로 `tasks.json`(id, 제목, 상세, 의존성, 상태, 우선순위, 시험 전략, 하위 작업)으로 바꿔요. `next`는 의존성이 풀린 작업 하나를 골라 주고, `analyze-complexity`는 큰 작업을 쪼개 줘요.
- 효과: 측정 자료는 없어요.
- 이 프로젝트 적용: 도구 대신 위의 `checks.json`/작업 목록에 `depends_on` 필드만 추가해요(예: "붐 마운트"는 "모터 사양 확정"에 의존). 의존 작업이 안 끝났으면 시작하지 않아요.

### 2.6 SWE-agent: 에이전트용 인터페이스(ACI)
- 출처: [SWE-agent 논문, NeurIPS 2024](https://proceedings.neurips.cc/paper_files/paper/2024/file/5a7c947568c1b1328ccc5230172e1e7c-Paper-Conference.pdf), [SWE-agent/SWE-agent](https://github.com/SWE-agent/SWE-agent)
- 내용: 편집할 때마다 린터를 돌려서 문법 오류를 만드는 편집은 거부하고 바로 알려 줘요. 결과는 짧게 요약해서 보여 줘요.
- 효과(가장 확실한 측정치): SWE-bench Lite에서 전용 편집기를 빼면 18.0 %→10.3 %, 린트 없이 편집기만 쓰면 15.0 %였어요. 셸만 쓸 때보다 상대 +64 %예요.
- 이 프로젝트 적용: 검사는 "에이전트가 기억해서 돌리는 것"이 아니라 "편집하면 자동으로 돌고 결과가 짧게 돌아오는 것"이어야 해요. 검사 출력은 통과/실패 표와 실패 항목 몇 줄이면 충분해요.

### 2.7 Claude Code: 훅과 worktree
- 출처: [Claude Code best practices](https://www.anthropic.com/engineering/claude-code-best-practices), 훅 문서 [docs.claude.com/en/docs/claude-code/hooks](https://docs.claude.com/en/docs/claude-code/hooks), worktree 정리 [claudedirectory 가이드](https://www.claudedirectory.org/blog/claude-code-worktrees-guide)
- 내용
  - 훅: `.claude/settings.json`에서 PostToolUse(파일을 쓴 뒤), Stop(턴이 끝날 때) 같은 시점에 셸 명령을 연결해요. CLAUDE.md 지시는 가끔 빠지지만, 훅은 매번 실행돼요.
  - worktree: `claude --worktree 이름` 또는 서브에이전트 `isolation: worktree`로 에이전트마다 별도 체크아웃과 브랜치를 줘요. 권장 순서는 계획 → 공통 계약 정의 → 소유권별로 나누기 → worktree별 시험 → 합친 뒤 최종 검증 한 번이에요.
- 이 프로젝트 적용
  - PostToolUse 훅: `design/cad/**/*.py`를 수정하면 빠른 검사(문법, 나사 규칙, 240 mm 한계)만 돌려요.
  - Stop 훅: 커밋 안 된 변경이나 실패한 검사가 남아 있으면 알려 줘요.
  - 병렬 CAD 작업은 파트별 worktree(날개/동체/꼬리)로 나눠요. 공통 파라미터와 `iface_*.py`는 오케스트레이터만 수정하고, 합칠 때 전체 간섭·질량 검사를 한 번 돌려요.
  - 훅 설정은 사용자가 `update-config`로 직접 승인해서 넣어요(에이전트가 몰래 바꾸지 않음).

### 2.8 Anthropic: 멀티 에이전트 연구 시스템
- 출처: [How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)
- 내용: 리드 에이전트가 하위 에이전트에게 ① 목표 ② 출력 형식 ③ 쓸 도구와 자료 ④ 작업 경계를 분명히 알려 줘요. 하위 에이전트는 결과를 파일에 저장하고 경로만 돌려줘요. 지시가 모호하면 같은 작업을 중복하거나 빈틈이 생겨요.
- 효과: 연구 평가에서 단일 에이전트보다 +90.2 %였고, 성능 차이의 80 %는 토큰 사용량으로 설명됐어요. 단, 맥락을 공유해야 하거나 서로 의존이 큰 일(대부분의 코딩)에는 맞지 않고, 토큰을 약 15배 써요.
- 이 프로젝트 적용: **조사·검토는 병렬로, CAD 형상 수정은 차례대로(또는 worktree로 격리)** 해요. 지금처럼 조사 에이전트가 `research/` 아래 각자 다른 파일에 쓰는 방식은 맞아요. 위임 지시에는 "수정 가능 폴더 / 수정 금지 폴더 / 출력 파일 경로"를 항상 넣어요.

### 2.9 OpenHands, aider (참고)
- [OpenHands 저장소 설정](https://docs.openhands.dev/openhands/usage/customization/repository): `.openhands/setup.sh`가 세션을 시작할 때마다 실행돼요. `.openhands/microagents/repo.md`(또는 `skills/`)에는 저장소 개요, 빌드·시험 방법, 주의점을 적어요. "세션 시작 루틴을 스크립트로 만든다"는 점에서 2.1과 같아요.
- [aider 규칙 파일](https://aider.chat/docs/usage/conventions.html): `CONVENTIONS.md`를 `--read`로 읽기 전용으로 불러와요. 규칙 파일은 에이전트가 고치지 않는 파일로 다룬다는 뜻이에요. 이 프로젝트의 `REQUIREMENTS.md`도 같은 식으로 다루고, 수정은 CHANGE_REQUESTS를 거쳐요.

### 2.10 주의: 체감과 실제는 달라요
- [METR 무작위 대조 실험](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/): 숙련 개발자 16명, 과제 246개. AI를 쓸 수 있을 때 19 % 느렸지만, 본인들은 20 % 빨라졌다고 추정했어요. METR도 이 결과가 지금 도구에 그대로 들어맞지는 않는다고 밝혔어요.
- 적용: 하네스를 도입한 효과도 기록으로 확인해요. PROGRESS 기록에 "재시작 횟수, 검사 실패 수, 리비전당 세션 수"를 남겨 도입 전후를 비교해요.

## 3. 이 프로젝트에 넣을 최소 하네스 (제안)

지금 다른 워크플로가 `design/cad` 등을 수정하고 있어요. 아래는 그 작업이 끝난 뒤, 사용자가 확인하고 나서 적용할 제안이에요.

```
비행기/
├── AGENTS.md              # 약 80줄 지도: 진실의 원천 순서, 폴더 소유권, 검사 명령, 금지 사항, 끝낼 때 할 일
├── CLAUDE.md              # "@AGENTS.md" 한 줄 (+ Claude 전용 메모)
├── .claude/settings.json  # 훅: cad/*.py 수정 후 빠른 검사, Stop 때 미커밋·실패 알림 (사용자 승인)
└── design/
    ├── REQUIREMENTS.md    # 기존. 에이전트는 읽기만 함, [확인 필요]가 남아 있으면 CAD 착수 금지
    ├── DECISIONS.md       # 기존
    ├── CHANGE_REQUESTS.md # 기존. 리비전 경계에서만 반영
    ├── PROGRESS.md        # 새로: 세션마다 한 일/남은 일/깨진 것 + 지표(재시작·실패 수)
    ├── plans/NNN-*.md     # 새로: 리비전별 spec → plan → tasks, plan 단계에서 사용자 승인
    └── cad/
        ├── checks.json    # 새로: 검사 항목 {id, 설명, 명령, passes, depends_on}, 기준 완화 금지
        └── run_checks     # 새로: tools/*.py 검사 전부 + 산출물 입력 해시 확인, 결과는 짧은 표
```

세션 규칙 (AGENTS.md에 넣을 내용)
1. 시작: `git status`와 `git log -5` 확인 → `PROGRESS.md` 읽기 → `checks.json`에서 실패 항목 하나 고르기 → `run_checks`로 현재 상태 확인
2. 작업: 한 항목만 해요. 내 소유 폴더만 수정해요(병렬이면 worktree).
3. 끝: `run_checks` 통과 → `passes` 갱신 → 커밋 1개 → `PROGRESS.md`에 3줄
4. 금지: REQUIREMENTS 직접 수정, 검사 항목 삭제나 기준 완화, 다른 에이전트 소유 폴더 수정, 해시가 맞지 않는 산출물을 근거로 쓰기
5. 비행 안전 항목(구조 여유, CG, 추력/무게)은 사람이 승인하기 전에는 `passes:true`로 바꿀 수 없어요.

우선순위
1. (높음) `AGENTS.md`·`CLAUDE.md`를 직접 작성(자동 생성 금지)하고 세션마다 커밋. 비용이 거의 없음. 근거 2.1·2.2
2. (높음) `run_checks` 하나로 검사를 묶고 산출물 해시 기록. 근거 2.1·2.3·2.6
3. (높음) 병렬 CAD는 worktree로 나누거나 차례대로, 조사만 병렬. 근거 2.7·2.8
4. (중간) 리비전별 `plans/` + `[확인 필요]` 관문으로 요구사항 재시작 줄이기. 근거 2.4
5. (중간) 훅으로 검사 자동 실행. 근거 2.6·2.7
6. (낮음) 효과 지표 기록. 근거 2.10

## 4. 근거의 한계
- 정량 근거가 있는 것: SWE-agent(동료 심사 논문, 대조 실험), AGENTS.md 연구 두 편(arXiv, 결과가 서로 반대), Anthropic 멀티 에이전트(+90.2 %, 자체 평가), OpenAI(자체 보고, 대조군 없음)
- 정량 근거가 없는 것: Anthropic 장시간 하네스, spec-kit, Task Master, OpenHands, aider. 실무 권장 사항 수준이에요.
- 모두 소프트웨어 개발 기준이에요. CAD·공력 설계에 그대로 옮겨서 측정한 자료는 찾지 못했어요. 그래서 "자동 검사 + 짧은 지도 파일 + 작업 단위 커밋"처럼 분야와 상관없이 통하는 부분만 골랐어요.
