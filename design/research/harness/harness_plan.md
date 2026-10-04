# 하네스 적용 계획 (2026-10-04)

근거 조사: 같은 폴더의 `anthropic.md`(Anthropic 공식 자료 13개), `github.md`(GitHub 프로젝트·논문), `engineering.md`(빌드·테스트 도구).
문제 진단: `../audit/method_audit.md` — 요구사항이 자주 바뀜(CAD 재시작 약 8회), 여러 에이전트가 같은 폴더 동시 작성, 낡은 산출물, 커밋 3개, 점검 진입점 없음.

> 아래 효과는 출처가 보고한 것이지 이 프로젝트에서 잰 값이 아니다. 통제 실험으로 효과가 확인된 것은 SWE-agent의 "편집마다 자동 점검"(해결률 10.3 % → 18.0 %)뿐이다.
> AGENTS.md는 사람이 짧게 쓴 경우 +2.4 %p, LLM이 생성한 경우 오히려 성능 하락·비용 20 % 이상 증가라는 연구가 있다(arXiv 2602.11988).
> METR 실험에서는 개발자가 AI로 19 % 느려졌는데 20 % 빨라졌다고 느꼈다. 그래서 효과는 `PROGRESS.md`의 지표 표로 직접 잰다.

## 1. 권장 하네스 (한눈에)
| # | 장치 | 고치는 문제 | 출처 | 상태 |
|---|---|---|---|---|
| 1 | 짧은 `CLAUDE.md` + `AGENTS.md` (권위 순서, 소유, 검증, 커밋, 할 것/하지 말 것) | 매 세션 같은 실수 반복 | Claude Code 문서(best-practices, memory), agents.md | **적용함** |
| 2 | `PROGRESS.md` + 세션 시작/끝 루틴 + 항목마다 커밋 | 맥락 손실, 커밋 부족 | Anthropic 장시간 에이전트 하네스 | **적용함** (커밋은 CAD 작업 끝난 뒤 기준선부터) |
| 3 | 파일 소유표 `design/OWNERSHIP.md`, 공용 파일은 통합 담당 1명 | 같은 폴더 동시 작성 | Claude Code 서브에이전트, Cognition, Anthropic C 컴파일러 실험 | **적용함** (규칙만, 강제는 훅 승인 후) |
| 4 | 점검 진입점 `tools/verify.py` (PASS/FAIL, 종료 코드) | "다 된 것 같다"로 종료 | Claude Code best-practices, SWE-agent | **적용함** (읽기 전용 빠른 점검) |
| 5 | 요구사항 동결 + 변경 대기열 + `[확인 필요]` 표시 | 요구 변경 → CAD 재시작 | GitHub spec-kit, NASA SE | 규칙 적용(CLAUDE.md 3장), 강제는 훅 승인 후 |
| 6 | 산출물에 입력 해시 기록, 낡은 결과 STALE 판정 | 낡은 산출물 | DVC, Taskfile | 일부(verify가 시각 비교로 STALE 표시). 해시 기록은 CAD rev3 항목 3 |
| 7 | `design/acceptance.json` (합격 항목 목록, 에이전트는 `passes`만 바꿈) | 완료 기준 흔들림 | Anthropic `feature_list.json` | 미적용 — 사용자와 항목 확정 필요 |
| 8 | 형상 golden 테스트 (bbox·부피·솔리드 수), 불변 조건 테스트 | 회귀 | pytest-regressions, CargoGrid | 미적용 — CAD 담당 작업(rev3) |
| 9 | Claude Code 훅 (편집 차단, 세션 시작 시 진행 파일 주입, 종료 전 점검) | 규칙이 "부탁"에 그침 | Claude Code hooks 문서, anthropics/claude-code examples/hooks | **사용자 승인 필요** (4장) |
| 10 | 서브에이전트 정의 (통합·모듈·리뷰·조사, 도구 제한) + 워크트리 격리 | 동시 작성, 자기 평가 | Claude Code sub-agents, worktrees, Anthropic 하네스 설계 글 | **사용자 승인 필요** (5장) |
| 11 | 만든 사람 ≠ 판정하는 사람 (리뷰 담당 별도) | 자기 작업 과대평가 | Anthropic 하네스 설계(장시간 앱) | 규칙 적용(OWNERSHIP 리뷰 담당) |
| 12 | 단순하게 시작, 효과 없는 장치는 제거 | 하네스 비용 | Anthropic Building effective agents | 지표 표로 판단 |

## 2. 이번에 적용한 것
| 파일 | 내용 |
|---|---|
| `CLAUDE.md` (루트) | 프로젝트 요약, 파일 위치, 권위 순서, 요구사항·결정·변경 요청 규칙, 병렬 소유 규칙, 검증 방법, 커밋 규칙, 세션 루틴, 이 프로젝트에서 배운 할 것/하지 말 것 (약 100줄) |
| `AGENTS.md` (루트) | 다른 AI 도구용, `CLAUDE.md`를 가리키는 짧은 요약 |
| `PROGRESS.md` (루트) | 작업 흐름 6개의 상태·다음 일, "지금 작업 중" 표, 효과 지표 표 |
| `design/OWNERSHIP.md` | 역할 12개와 각자 쓰는 파일, 아무도 고치지 않는 것, 충돌 처리 |
| `tools/verify.py` | ① HTML 인라인 스크립트·JS 문법(`node --check`) ② `computeDesign` b=1500/1800/2200 스모크 ③ CAD 점검 결과 JSON 읽기(나사·드라이버 경로·무게/CG·베드), manifest보다 오래되면 STALE. 아무 파일도 쓰지 않음 |

첫 실행 결과(2026-10-04): HTML/JS 9개 PASS, computeDesign 3개 WARN(빨간 점검 항목 있음), CAD 결과 3개 FAIL(모두 STALE — rev2 작업 중이라 재실행 전), 베드 PASS → `RESULT: FAIL`.
CAD 쪽 FAIL은 하네스 오류가 아니라 실제 미해결 항목이다(나사 위반 18, 드라이버 막힘 3, 출력물 1718 g, CG 범위 이탈, LW 재료 잔존).

손대지 않은 것: `design/cad`, `design/modules`, `design/analysis`, `design/airframe_design.html`, `design/build_guide.html` (다른 워크플로 작업 중), `.claude/` 설정.

## 3. 다음 순서 (CAD rev2 워크플로가 끝난 뒤)
1. `design/` 전체 기준선 커밋 + 태그 `cad-rev2` (워크트리는 커밋된 파일만 복사하므로 반드시 먼저).
2. 사용자 승인 후 훅 설치(4장) — 먼저 `SessionStart`와 `PreToolUse`(요구사항 보호)만.
3. `design/cad/out/manifest.json`에 입력 해시(geom_*.json, parts_*.py, REQUIREMENTS rev) 기록 → `verify.py`가 시각 대신 해시로 STALE 판정.
4. `design/acceptance.json`: `REQUIREMENTS.md`를 측정 가능한 항목으로 쪼갬(240 mm, 나사 3종, PLA만, 출력물 1.4~1.6 kg, T/W ≥ 2.0, CG 30 % MAC …). 처음엔 전부 `"passes": false`. 에이전트는 `passes`만 바꾸고, 항목 수정·삭제는 사용자만.
5. CAD golden 테스트(`design/cad/tests/`) — CAD 담당.
6. 서브에이전트 정의와 워크트리(5장).
7. `Stop` 훅(종료 전 빠른 점검)은 verify가 안정적으로 PASS 되는 상태에서 마지막에 켠다(처음부터 켜면 계속 막힘).

## 4. 사용자 승인이 필요한 것 — Claude Code 훅 (제안만, 설정 파일은 고치지 않았음)
설치하려면 `/update-config`로 요청하거나 아래를 `.claude/settings.json`(프로젝트 공유) 또는 `.claude/settings.local.json`(나만)에 넣는다.
훅 스크립트 3개(`tools/hooks/*.py`)도 함께 만들어야 한다 — 승인하면 에이전트가 만든다. 아래가 그 내용이다.

### 4.1 settings.json 제안
```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|resume|compact",
        "hooks": [
          { "type": "command", "command": "python \"$CLAUDE_PROJECT_DIR/tools/hooks/session_start.py\"" }
        ]
      }
    ],
    "PreToolUse": [
      {
        "matcher": "Edit|Write|MultiEdit|NotebookEdit",
        "hooks": [
          { "type": "command", "command": "python \"$CLAUDE_PROJECT_DIR/tools/hooks/guard_edit.py\"" }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          { "type": "command", "command": "python \"$CLAUDE_PROJECT_DIR/tools/hooks/stop_check.py\"", "timeout": 120 }
        ]
      }
    ]
  }
}
```

### 4.2 `tools/hooks/session_start.py` — 세션 시작·압축 후 진행 상태를 맥락에 넣기
```python
import pathlib, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")
root = pathlib.Path(__file__).resolve().parents[2]
print("== PROGRESS.md ==")
print((root / "PROGRESS.md").read_text(encoding="utf-8")[:6000])
log = subprocess.run(["git", "-C", str(root), "log", "--oneline", "-5"], capture_output=True, text=True)
print("== 최근 커밋 ==\n" + log.stdout)
```
(SessionStart 훅의 표준 출력은 Claude 맥락에 추가된다.)

### 4.3 `tools/hooks/guard_edit.py` — 요구사항·참고자료·잠긴 폴더 편집 차단
```python
import json, os, pathlib, sys
data = json.load(sys.stdin)
p = (data.get("tool_input") or {}).get("file_path") or (data.get("tool_input") or {}).get("notebook_path") or ""
root = pathlib.Path(os.environ.get("CLAUDE_PROJECT_DIR", ".")).resolve()
try:
    rel = pathlib.Path(p).resolve().relative_to(root).as_posix()
except Exception:
    sys.exit(0)
BLOCK = ["design/REQUIREMENTS.md", "vtol_docs/", "mugin_docs/", "dummy/", ".claude/settings"]
for b in BLOCK:
    if rel == b or rel.startswith(b):
        print(f"{rel} 는 보호된 파일이다. 요구 변경은 design/CHANGE_REQUESTS.md 에 적어라.", file=sys.stderr)
        sys.exit(2)          # 종료 코드 2 = 편집 차단, stderr 가 Claude 에게 전달됨
locks = root / "design" / "locks"   # 예: design/locks/cad.lock 안에 "design/cad/" 한 줄
me = os.environ.get("AGENT_ROLE", "")
for lk in locks.glob("*.lock") if locks.exists() else []:
    lines = lk.read_text(encoding="utf-8").split("\n")
    owner, paths = lines[0].strip(), [l.strip() for l in lines[1:] if l.strip()]
    if owner != me and any(rel.startswith(x) for x in paths):
        print(f"{rel} 는 '{owner}' 가 작업 중이다({lk.name}). 읽기만 하라.", file=sys.stderr)
        sys.exit(2)
sys.exit(0)
```
잠금 파일 형식: 첫 줄 = 역할 이름, 다음 줄부터 잠글 경로. 워크플로를 시작할 때 만들고 끝나면 지운다.
(서브에이전트마다 환경변수를 다르게 줄 수 없으면 잠금 검사는 빼고 요구사항·참고자료 보호만 쓴다.)

### 4.4 `tools/hooks/stop_check.py` — 끝내기 전에 빠른 점검
```python
import json, pathlib, subprocess, sys
data = json.load(sys.stdin)
if data.get("stop_hook_active"):      # 이미 한 번 막았으면 무한 반복 방지
    sys.exit(0)
root = pathlib.Path(__file__).resolve().parents[2]
r = subprocess.run([sys.executable, str(root / "tools" / "verify.py"), "--no-cad"],
                   capture_output=True, text=True, encoding="utf-8")
if r.returncode != 0:
    tail = "\n".join(r.stdout.splitlines()[-8:])
    print("verify.py 가 FAIL 이다. 고치거나, 고칠 수 없으면 이유를 PROGRESS.md 에 적고 보고하라.\n" + tail, file=sys.stderr)
    sys.exit(2)                       # 종료 차단
sys.exit(0)
```
`--no-cad`로 한 이유: CAD 결과는 rev2 동안 계속 FAIL이라 모든 세션이 막힌다. CAD가 PASS 상태가 되면 `--no-cad`를 뺀다.

### 4.5 (선택) 편집 직후 자동 점검 — SWE-agent 방식
```json
"PostToolUse": [
  { "matcher": "Edit|Write|MultiEdit",
    "hooks": [ { "type": "command", "command": "python \"$CLAUDE_PROJECT_DIR/tools/verify.py\" --only html design" } ] }
]
```
약 10초 걸린다. 너무 느리면 `.html`/`.js` 편집일 때만 돌도록 스크립트로 감싼다.

## 5. 사용자 승인이 필요한 것 — 서브에이전트 · 워크트리
`.claude/agents/*.md`로 역할을 고정하면 도구 권한을 제한할 수 있다(제안 초안):

| 파일 | 역할 | tools / 설정 |
|---|---|---|
| `integrator.md` | 공용 파일·iface·빌드·커밋 | 모든 도구 |
| `cad-module.md` | 자기 `parts_*.py` 하나만 | Read, Grep, Glob, Edit, Write, Bash · `isolation: worktree` |
| `reviewer.md` | 판정 보고서만 | Read, Grep, Glob, Bash (Edit/Write 없음, 보고서는 결과로 반환) |
| `researcher.md` | 웹 조사, 출처 URL 필수 | Read, Grep, Glob, WebSearch, WebFetch, Write(`design/research/`만 — 훅으로 강제) |

워크트리: `claude --worktree <이름>` 또는 서브에이전트 `isolation: worktree`. 커밋된 파일만 복사되므로 3장 1번(기준선 커밋)이 먼저다.
CAD 형상 변경은 한 번에 하나씩(또는 워크트리별)으로, 조사·리뷰만 병렬로 돌린다.

## 6. 효과 확인
`PROGRESS.md`의 지표 표에 리비전마다 적는다: CAD 재시작 횟수, 커밋 수, verify FAIL 수.
두 리비전 동안 줄지 않는 장치는 뺀다("하네스의 모든 부품은 모델이 혼자 못 한다는 가정을 담고 있다" — Anthropic).

## 출처
- https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
- https://github.com/anthropics/claude-quickstarts/tree/main/autonomous-coding
- https://www.anthropic.com/engineering/harness-design-long-running-apps
- https://www.anthropic.com/engineering/building-effective-agents
- https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- https://code.claude.com/docs/en/best-practices
- https://code.claude.com/docs/en/memory
- https://code.claude.com/docs/en/hooks-guide
- https://code.claude.com/docs/en/sub-agents
- https://code.claude.com/docs/en/worktrees
- https://github.com/anthropics/claude-code/tree/main/examples/hooks
- https://github.com/agentsmd/agents.md
- https://github.com/github/spec-kit
- https://proceedings.neurips.cc/paper_files/paper/2024/file/5a7c947568c1b1328ccc5230172e1e7c-Paper-Conference.pdf (SWE-agent)
- https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/
