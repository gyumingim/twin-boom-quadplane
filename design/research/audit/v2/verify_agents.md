# 적대적 검증: `agents.md` (AI 에이전트 운영·하네스 감사)

- 검증 대상: `design/research/audit/v2/agents.md` (고치지 않음)
- 검증 시각: 2026-10-04 20:4x (다른 워크플로가 도는 중이라 숫자가 움직이는 스냅숏임)
- 방법: 읽기 전용. 훅에 JSON을 직접 넣어 시험(임시 폴더), `git status/log`, `python tools/verify.py`, 워크플로 실행 기록
  `~/.claude/projects/c--Users-a3162-Desktop----/27548596-…/workflows/*.json`과 `scripts/*.js`, 서브에이전트 `*.jsonl` 토큰 집계,
  공식 문서 확인([Hooks](https://code.claude.com/docs/en/hooks), [Permissions](https://code.claude.com/docs/en/permissions), [Workflows](https://code.claude.com/docs/en/workflows)).
- 판정: **CONFIRMED** = 직접 재현·확인, **PLAUSIBLE** = 대체로 맞지만 근거나 숫자를 고쳐야 함, **REJECTED** = 근거가 약함/틀림.

## 요약
| id | 판정 | 한 줄 |
|---|---|---|
| N1 | CONFIRMED | Git Bash 조건(cp949 stdin)에서 한글 경로 UTF-8 페이로드 → guard가 exit 0. 직접 재현함 |
| N5 | PLAUSIBLE (근거 수정) | "Workflow aborted" 15건이 모두 세션 한도 때문이라는 근거는 없음. 대부분은 짧은 재시작. 문서 내용은 맞음 |
| A3 | CONFIRMED (구성 보충) | 737개 미커밋, 태그 없음. 단 693개는 다시 만들 수 있는 산출물, 원본은 44개(CAD 핵심 .py 포함) |
| A1 | CONFIRMED | 작업 중 표 1줄, `design/locks` 없음, isolation/worktree 0/13 |
| N2 | CONFIRMED | matcher가 파일 도구만. 문서 인용 정확 |
| N3 | CONFIRMED | BLOCK 목록에 tools/ 없음 |
| N7 | CONFIRMED | driver_path STALE인데 PASS, 나사 8 vs 88 |
| A2 | CONFIRMED | 시각 비교만, manifest 키 3개, README:8 LW-PLA |
| N9 | CONFIRMED | PROGRESS.md "훅 승인 대기" 낡음, session_start가 주입 |
| N10 | PLAUSIBLE (숫자 수정) | 모델 지정 2/13은 맞음. 토큰 총량이 약 2배로 부풀려짐 |
| N11 | CONFIRMED (맥락 보충) | push 지시는 있음. 다만 CLAUDE.md 생기기 전 스크립트 |
| A6 | CONFIRMED | 1400~1600 하드코딩, 계산기는 0.97~1.11 kg |
| N6 | CONFIRMED | Stop만 있고 SubagentStop 없음. 문서: SubagentStop 차단 가능 |
| A5 | CONFIRMED | acceptance.json 없음 |
| A7 | CONFIRMED (fixed는 "대부분") | `.claude/agents/` 폴더 자체가 없음 |
| A9 | CONFIRMED | rev3-prep 스크립트에 verify 문자열 0건 |
| N12 | CONFIRMED | `JSON.stringify(results)`로 자유 글을 다음 단계에 붙임 |

반려(REJECTED)한 항목은 없습니다. 고친 것은 N5의 원인 해석, N10의 토큰 숫자, A3의 변경 구성입니다.

---

## 항목별

### N1 — CONFIRMED (높음 유지)
- `tools/hooks/guard_edit.py:4-7` `json.load(sys.stdin)` 실패 시 `sys.exit(0)`, `:11-14` 경로 해석 실패 시 `sys.exit(0)` 확인.
- 직접 재현(Git Bash, `PYTHONIOENCODING` 없음, `sys.stdin.encoding = cp949`):
  - `ensure_ascii=False` UTF-8 페이로드(`C:\Users\a3162\Desktop\비행기\design\REQUIREMENTS.md`) → **exit 0** (막지 못함)
  - 같은 페이로드 + `PYTHONIOENCODING=utf-8` → exit 2
  - `\uXXXX`로 이스케이프한 ASCII 페이로드 → 두 환경 모두 exit 2
- 사용자 환경 변수(User/Machine)에 `PYTHONIOENCODING`, `PYTHONUTF8` 둘 다 **없음**. PowerShell 도구 셸에만 `utf-8:surrogateescape`가 있는데, 이것은 도구가 넣은 값으로 보임. 훅은 Claude Code 프로세스 환경을 물려받으므로 cp949 쪽일 가능성이 높음(추정).
- 문서: 기본 훅 셸은 `"bash"`, Git Bash가 없을 때만 PowerShell. exit 2만 차단, "Any other exit code doesn't block on its own" ([Hooks](https://code.claude.com/docs/en/hooks)).
- 남은 불확실성: Claude Code가 훅 stdin에 비ASCII를 날것 UTF-8로 보내는지는 직접 보지 못함(Node `JSON.stringify` 기본 동작상 그럴 가능성 높음, 추정). 실제 보호 파일을 편집해 시험하는 것은 금지라서 하지 않음.
- 교정: 감사 문서의 "Invalid \escape" 오류 이름은 다시 보지 못했지만, 결과(exit 0)는 같음. 수정안(UTF-8 바이트로 읽기 + 해석 실패 시 Edit/Write면 exit 2 + test_hooks.py)은 타당.

### N5 — PLAUSIBLE (근거 수정, 심각도 높음 유지)
- 실행 기록: 지금 **28회 중 15회 `killed`** (`error: "Workflow aborted"`), 중단 실행 시간 합 약 **505분**(감사 시점 27/14/475분에서 m5015·rev3-prep·audit-fixes가 더해짐).
- **반박 지점**: "Workflow aborted"는 중단 사유를 담지 않음. 15건 중 9건은 0.1~2.1분짜리로, 스크립트를 고쳐 바로 다시 띄운 것으로 보임(codecad-revision-1 01:35~01:38 3회, codecad-revision-2-max 07:04~07:09 5회). 이것은 세션 한도가 아니라 **사용자/오케스트레이터의 재시작**임(추정). 세션 한도 사건으로 보이는 것은 **11:42:23에 같은 시각으로 끝난 3건**(m5015-max-weight, rev3-prep-parallel, audit-fixes-noncad)이고, 150분 이상 돌다 끊긴 3건(codecad-print-ready 167분, codecad-revision-1 157분, codecad-revision-2-max 139분)은 원인을 알 수 없음.
  → "14/27이 세션 한도로 중단"처럼 읽히는 표현은 고쳐야 함. 정확히는 "중단 15/28, 그중 세션 한도로 확인되는 것은 동시 종료 3건, 나머지는 원인 불명 또는 재시작".
- `codecad-revision-2-max…js:78`에만 commit agent가 있음: 확인. 다른 CAD 스크립트(revision-1, revision-2, print-ready)도 마지막 agent에서만 커밋.
- 문서 인용 확인([Workflows](https://code.claude.com/docs/en/workflows)): "a failure in the middle of a fan-out reruns work that already finished", 사용량 한도 대기 "Requires Claude Code v2.1.271 or later", `autoContinueAtUsageLimit`, 백그라운드 세션에서는 멈추지 않고 실패, "hasn't already waited twice", "In a session you start fresh, Claude has no earlier run to relaunch", `Date.now()` throw — 모두 정확.
- 교정: agents.md 참고문헌의 "usage limit auto-continue, v2.1.234+"(interactive-mode)는 세션 자체 대기 기능이고, 워크플로 대기는 v2.1.271 — 두 버전을 섞어 쓰지 말 것. 이 셸에서 `claude --version`은 실행되지 않아 사용자 버전은 확인 못함.

### A3 — CONFIRMED (regressed 유지, 구성 보충)
- 커밋 6개, 최근 3개(7054ed1, f014dab, 47bd610)는 하네스 파일만. 태그 없음. 마지막 CAD 커밋 111a9a2 15:55 — 모두 확인.
- 지금 `git status --porcelain` **737개**(M 250, D 390, ?? 97). 감사 시점 700에서 늘어남.
- 보충: 이 중 약 **693개는 `design/analysis/avl/`(D 367 등)와 `design/cad/out/`** 산출물. 원본 변경은 **44개**이지만 `cadlib.py`, `parts_*.py` 5개, `geom_1800.json` 수정과 `fus_common.py`, `iface_wing_fus.py`, `REV2_REQUIREMENTS.md` 미추적이 포함되어 위험은 실제로 큼. "700개"라는 숫자만 보면 과장되어 보이므로 원본/산출물을 나눠 적을 것.
- 원격 `origin`이 있고 `main...origin/main`이 일치(push 안 된 커밋 없음).

### A1 — CONFIRMED (partial 유지)
- `PROGRESS.md:11` 작업 중 표에 "CAD rev2 워크플로" 한 줄뿐. `design/locks` 없음. 13개 스크립트 모두 `isolation`/`worktree` 0건.
- guard에 잠금 로직(AGENT_ROLE, `design/locks/*.lock`)은 이미 들어 있으나 잠금 파일이 없어 아무것도 막지 않음 — 감사의 "강제되지 않음"과 일치.

### N2 — CONFIRMED (중간 유지, 사용자 승인 필요)
- `.claude/settings.json` PreToolUse matcher `Edit|Write|MultiEdit|NotebookEdit` 확인.
- 문서 원문 확인: "Read and Edit deny rules apply to Claude's built-in file tools, to file commands Claude Code recognizes in Bash, such as `cat`, `head`, `tail`, `sed`, and `tee`, and to the targets of Bash redirections … They don't apply to … a Python or Node script that opens files itself. For OS-level enforcement … enable the sandbox." ([Permissions](https://code.claude.com/docs/en/permissions))
- 보충: PowerShell 도구의 `Set-Content` 등도 이 matcher에 걸리지 않음. PreToolUse는 Bash 도구에도 적용되므로 `matcher: "Bash|PowerShell"`로 명령 문자열을 검사하는 보조 훅도 가능([Hooks](https://code.claude.com/docs/en/hooks)).

### N3 — CONFIRMED
- `guard_edit.py` BLOCK = `design/REQUIREMENTS.md, vtol_docs/, mugin_docs/, dummy/, .claude/settings` — `tools/`는 없음.
- 주의: 지금 도는 method-audit-v2의 Improve 단계는 `tools/verify.py`, `tools/hooks/*.py` 편집을 명시적으로 맡긴다. 그래서 "무조건 차단"이 아니라 역할 허용(AGENT_ROLE) 또는 HEAD 해시 비교 WARN 방식이 맞음 — 감사 수정안과 일치.

### N7 — CONFIRMED
- `verify.py:18` "WARN/STALE 은 0". 직접 실행 결과: `[PASS ] driver_path_check — 나사 8개 … (STALE)`, `screw_audit — 나사 88개`.
- 지금 시각: manifest 20:40, driver_path 20:31, screw_audit 20:38, mass_cg 16:16 (감사 때 manifest 20:32에서 바뀜). driver_path는 `ok: true`, `n_screws: 8`.
- 지금 전체 결과는 다른 FAIL(screw_audit, mass_cg) 때문에 FAIL이라 실제 판정을 바꾸지는 않았지만, 다른 항목이 고쳐지면 STALE PASS가 결과를 PASS로 만들 수 있음.

### A2 — CONFIRMED
- `verify.py:208-209` mtime 비교만. manifest 최상위 키 `['_about','parts','refs']`. `design/cad/README.md:8` "외피 = LW-PLA" 그대로.

### N9 — CONFIRMED
- `PROGRESS.md` 6장 "사용자 승인 대기: Claude Code 훅(.claude/settings.json)…" — 47bd610(20:12)에서 이미 설치. 지표 표 rev2 한 줄. `session_start.py:7`이 PROGRESS.md 앞 6000자를 맥락에 넣음.

### N10 — PLAUSIBLE (숫자 수정)
- 모델 지정: `model:`이 있는 스크립트 2개(aero-analysis-recon-payload, codecad-revision-1) — 확인.
- **토큰 숫자 반박**: 서브에이전트 기록 265개를 메시지 id로 중복 제거해 합하면 약 **8.3억 토큰**(캐시 읽기 7.9억, 캐시 쓰기 0.36억, 출력 약 40만). deep-dive(wf_505df87e) 약 **3.2억**. 감사 값(15.6억, 6.4억)은 정확히 약 2배 — 스트리밍으로 같은 메시지 id가 여러 줄 기록된 것을 중복 집계한 것으로 보임. "중단 실행이 캐시 쓰기의 35 %"도 같은 방식이면 다시 계산해야 하므로 근거 없음으로 봄(추정 표기도 유지).
- 문서 확인: Large workflow 경고 "more than 25 agents, or its projected token total passes 1.5 million", `workflowSizeGuideline` small<5/medium<10/large<50, 워크플로 에이전트 캐시 5분·`subagentPromptCacheTtl` 1h ([Workflows](https://code.claude.com/docs/en/workflows)). "simple subagent tasks, specify model: haiku" 인용은 이번에 [Manage costs](https://code.claude.com/docs/en/costs)에서 다시 확인하지 않음.
- 결론(조사 단계에 작은 모델 지정, 소규모 시험 실행)은 유지.

### N11 — CONFIRMED (맥락 보충)
- `git add design/cad … git push` 지시: codecad-revision-2-max:78, codecad-revision-2:33, codecad-revision-1:22, codecad-print-ready:28, staged-build-guide:45, fusion:44.
- 보충: 이 스크립트들은 모두 CLAUDE.md 커밋(7054ed1, 20:07) **이전**에 만든 것이라 당시에는 규칙 위반이 아니었음. 지금 문제는 "같은 스크립트를 다시 띄우면 규칙을 어긴다"는 것. CLAUDE.md 이후 스크립트(rev3-prep, method-audit-v2)는 "Do not git add/commit", "No git commits"로 지킴.

### A6 — CONFIRMED
- `verify.py:245-247` 1400~1600 하드코딩. 실행 출력에서 계산기 경고는 "출력물 무게 (목표 0.97~1.11 kg)" — 서로 다른 한계 확인. 변형 시험 없음.

### N6 — CONFIRMED
- settings.json에 SessionStart/PreToolUse/Stop만. 문서: `SubagentStop` "When a subagent finishes", Can block = Yes ([Hooks](https://code.claude.com/docs/en/hooks)).

### A5 — CONFIRMED
- `OWNERSHIP.md:10` 사용자 역할 "비행 안전 항목 승인". 저장소에 `acceptance*.json` 없음.

### A7 — CONFIRMED (fixed는 "대부분 고침"으로 읽을 것)
- CLAUDE.md 4장 문구, method-audit-v2 Verify 단계("Default to rejecting") 확인. `.claude/agents/` 폴더 없음 → 도구를 제한한 리뷰어는 아직 없음. 상태 "fixed"보다는 본문 표의 "고침(대부분)"이 정확.

### A9 — CONFIRMED
- `rev3-prep-parallel…js`에 `verify` 문자열 0건. COMMON에 파일 규칙(`:9`)은 있음.

### N12 — CONFIRMED
- `rev3-prep-parallel…js:25` `Study results: ${JSON.stringify(results)}`, method-audit-v2는 `schema: FIND`/`VERD` 사용. 문서: schema 검증 실패 시 최대 5회 재시도 ([Workflows](https://code.claude.com/docs/en/workflows)).

## 교정 목록 (agents.md를 고칠 사람에게)
1. N5: "14/27 중단 = 세션 한도"로 읽히지 않게. 지금 15/28, 505분. 세션 한도로 확인되는 것은 11:42:23 동시 종료 3건, 짧은 중단 9건은 재시작.
2. N10: 토큰 총량 15.6억 → 약 8.3억(메시지 id 중복 제거), deep-dive 6.4억 → 약 3.2억. 35 % 수치는 다시 계산 전까지 빼기.
3. A3: 737개 중 산출물 약 693, 원본 44(CAD 핵심 .py 포함)로 나눠 적기.
4. N11: 해당 스크립트가 CLAUDE.md 이전 것임을 적기.
5. 참고문헌의 v2.1.234(세션 대기)와 v2.1.271(워크플로 대기) 구분.
6. A7 status는 fixed보다 partial(대부분)에 가까움.
