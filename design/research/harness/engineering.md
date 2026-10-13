# 하네스 조사: 공학·CAD·과학 계산용 에이전트 (2026-10-04)

조사 주제: 재현 가능한 파이프라인, 입력 해시와 산출물 신선도, 형상 골든(회귀) 테스트, CI 검사, 한 폴더에 한 작성자, 변경 요청 대기열, 긴 멀티 에이전트 작업이 처음부터 다시 시작되지 않게 하는 방법.

감사(`design/research/audit/method_audit.md`)에서 나온 문제와 연결하면 이래요.

| 감사에서 나온 문제 | 이 문서의 대응 항목 |
|---|---|
| 요구사항이 계속 바뀜(CAD 재시작 약 8회) | 6. 요구사항 동결 + 변경 요청 대기열 |
| 같은 폴더를 여러 에이전트가 동시에 수정 | 5. 한 폴더에 한 작성자 |
| 오래된 산출물 | 1. 단일 진입점 파이프라인, 2. 입력 해시 |
| 커밋이 적음 | 4. 진행 파일 + 단위별 커밋 |
| 테스트 하네스 없음 | 3. 형상 골든 테스트, 7. 자동 검사 게이트 |

> 주의: 근거는 대부분 소프트웨어와 데이터·ML 쪽 자료예요. CAD에 바로 해당하는 공개 사례는 build123d 프로젝트 하나(CargoGrid)뿐이라, CAD에 적용하는 부분은 이 자료들을 바탕으로 한 추론이에요.

---

## 1. 단일 진입점 파이프라인 (Make / Taskfile / DVC / Snakemake)

**방법**: "입력 → 명령 → 출력"을 단계별로 파일에 선언하고, 입력이 바뀐 단계와 그 뒤 단계만 다시 실행해요.

**실제로 쓰는 파일**
- DVC: `dvc.yaml`에 단계별 `cmd`, `deps`, `params`, `outs`를 적고, `dvc.lock`에는 마지막 실행 때 입력·출력의 해시(대부분 md5)와 파라미터 값을 기록해요. `dvc repro`는 현재 해시를 `dvc.lock`과 비교해서 바뀐 단계와 그 뒤 단계만 "outdated"로 표시하고 다시 실행해요. — https://doc.dvc.org/start/data-pipelines/data-pipelines
- Taskfile(`Taskfile.yml`): `sources:`와 `generates:`를 적으면 기본값인 checksum 방식으로 내용을 비교하고, 지문은 `.task/` 폴더에 저장해요. timestamp 방식은 "내용이 같아도 파일을 건드리기만 하면 다시 실행될 수 있다"고 문서에 적혀 있어요. `status:` 명령으로 직접 판단할 수도 있어요. — https://taskfile.dev/docs/guide/up-to-date
- Snakemake: `--rerun-triggers`는 code, input, mtime, params, software-env 가운데 고를 수 있고, 기본값은 모두 사용이에요. 결과가 워크플로 코드·설정과 항상 일치하도록 보장하려는 설정이에요. `--list-changes input|code|params`로 무엇이 바뀌었는지 나열할 수 있어요. — https://snakemake.readthedocs.io/en/stable/executing/cli.html
- Make는 타임스탬프만 보기 때문에 불필요한 재빌드가 생길 수 있어요. 해시 기반 시스템은 내용이 같으면 건너뛰어요. — https://appliedgo.net/spotlight/just-make-a-task/ , https://medium.com/@buckaroo.pm/build-systems-should-use-hashes-over-timestamps-54d09f6f2c4

**효과**: 바뀐 단계만 다시 실행하니 계산이 줄고, lock 파일만 보면 "이 결과가 어떤 입력으로 만들어졌는지" 알 수 있어요(DVC 문서).

**이 프로젝트에 적용**
- 이미 `cad/build_all.py`가 진입점이고 `--only`, `--reuse-fus`, `--skip-build` 옵션이 있어요. 새 도구를 들이기보다 **`build_all.py`를 유일한 진입점으로 정하고** 단계표를 하나 두는 쪽이 가벼워요.
  - 단계 예: `airframe_design.html`의 `computeDesign` → `dump_cad.js` → `geom_*.json` → 파트 모듈 → `out/stl, step` → `assembly_report.json`, `mass_cg.json` → `print_list.html`
  - AVL/XFOIL(`design/analysis`)도 같은 표에 넣어서 `geom_*.json`을 입력으로 선언해요. 감사에서 지적한 "AVL이 옛 형상(시위 245, 상반각 2°) 기준" 문제가 바로 이 연결이 없어서 생긴 거예요.
- 도구를 쓰고 싶다면 Windows에서는 Taskfile(실행 파일 하나)이 가장 간단해요. DVC는 기능은 가장 잘 맞지만 git이 필요하고 설치할 것이 많아요.

## 2. 입력 해시를 결과물에 기록하고 신선도 검사하기

**방법**: 결과 파일마다 "어떤 입력 해시로 만들었는지"를 함께 기록하고(DVC의 `dvc.lock`과 같은 역할), 다음 단계를 시작하기 전에 해시를 비교해요.

**이 프로젝트에 적용** (이미 `CHANGE_REQUESTS.md` rev3 3번 "결과물에 입력 해시 기록"에 있음)
- `cad/out/manifest.json`에 다음을 기록해요.
  - `geom_*.json`, `cadlib.py`, `fus_common.py`, 각 `parts_*.py`의 sha256
  - `REQUIREMENTS.md`의 rev 표기(`rev 2026-10-04`)
  - 파트별 출력 파일 해시와 빌드 시각
- `tools/check_fresh.py` 하나로 "manifest 해시 ≠ 현재 해시"인 산출물을 나열하고, 오래된 산출물이 있으면 0이 아닌 종료 코드로 끝나게 해요.
- `build_guide.html`, `print_list.html`, AVL 결과의 머리말에도 같은 `geom` 해시를 적어 두면, 문서끼리 서로 다른 시점 기준인지 바로 보여요.
- `airframe_design_preQA.html`, `_v0.html` 같은 옛 사본은 git 이력에 남기고 작업 폴더에서는 빼요(감사의 "오래된 산출물" 항목).

## 3. 형상 골든 테스트(회귀 테스트)

**방법**: 파트마다 부피, 바운딩 박스, 유효성(is_valid), 솔리드 개수 같은 숫자를 YAML/CSV로 저장해 두고(골든 파일), 다시 빌드할 때 허용 오차 안에서 비교해요.

**근거**
- pytest-regressions: `data_regression`(YAML), `num_regression`(CSV, 수치 허용 오차), `file_regression`, `image_regression` 등을 제공해요. 처음 실행하면 기대값 파일을 만들고, 그다음부터는 그 파일과 비교해요. 결과를 미리 알기 어려운 수치 시뮬레이션에 특히 유용하다고 문서에 적혀 있어요. — https://pytest-regressions.readthedocs.io/
- build123d 실제 사례(CargoGrid): STEP 쓰기·읽기 왕복 전후로 **바운딩 박스, 부피, 면적, 유효성, 솔리드 개수가 바뀌지 않는지** 검사해요. 테스트 이름 예는 `test_print_orientation.py::test_source_exports_and_project_orientation_contracts_are_unchanged`이고, CI에서 `pytest --durations=0`으로 테스트 시간도 재요. — https://github.com/yxbh/CargoGrid/pull/5 , https://github.com/yxbh/CargoGrid/pull/4
- 기준 정답(oracle)과 비교: Anthropic의 C 컴파일러 실험에서는 큰 작업에서 에이전트가 막혔을 때 GCC를 "정답이 확실한 비교 기준"으로 써서 일을 나눠 병렬로 진행할 수 있었어요. — https://www.anthropic.com/engineering/building-c-compiler

**이 프로젝트에 적용** (`cad/tests/`를 새로 만들기. 단, 지금 다른 워크플로가 `cad/`를 수정 중이므로 그 작업이 끝난 뒤에)
- `test_parts_golden.py`: 파트별 `{volume_mm3, bbox, is_valid, n_solids, mass_g}` → `data_regression`. 허용 오차는 부피 ±0.5 %, 치수 ±0.05 mm 정도로 시작.
- `test_invariants.py` (골든 파일이 아니라 항상 지켜야 할 규칙):
  - 모든 출력 파트가 베드(240 mm)에 들어감
  - 간섭 0 (`assembly_report.json`)
  - 나사 구멍 지름이 나사 3종 표와 일치
  - `geom_*.json`의 시위 235 mm, 상반각 0° 같은 값이 `REQUIREMENTS.md`와 일치
  - 질량 합계가 목표(출력물 1.4~1.6 kg) 범위 안
- 정답 비교: `airframe_design.html`의 `computeDesign` 값(`dump_cad.js`로 추출)을 기준으로 CAD 형상의 시위·날개폭·꼬리 면적이 같은지 비교해요. 같은 방식으로 AVL 입력 형상과 `geom_*.json`도 비교해요.
- 골든 파일 갱신(`--force-regen`)은 **변경 요청이 반영된 리비전 시작 시점에만** 해요. 에이전트가 테스트를 통과시키려고 골든 파일을 마음대로 고치지 못하게 이 규칙을 CLAUDE.md에 적어요(4번 항목의 "테스트를 지우거나 고치지 말 것" 규칙과 같은 취지).
- 빠른 모드: 동체 빌드가 약 5분 걸리므로 `--fast`(BREP 캐시 + 바뀐 모듈만)를 기본으로 하고, 전체 빌드는 리비전 끝에만 해요. C 컴파일러 하네스도 기본값으로 1 %나 10 % 표본만 돌리는 `--fast` 옵션을 뒀어요.

## 4. 긴 작업이 다시 시작되지 않게 하는 하네스 (진행 파일 + 기능 목록 + 커밋)

**근거: Anthropic, "Effective harnesses for long-running agents"** — https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
- 초기화 에이전트가 `init.sh`(실행 방법), `claude-progress.txt`(세션 간 작업 기록), 첫 git 커밋, `feature_list.json`(요구사항을 검증 가능한 항목 수백 개로 나눈 것)을 만들어요.
- `feature_list.json` 항목 형식: `{"category", "description", "steps": [...], "passes": false}`. 에이전트는 `passes` 필드만 바꿀 수 있고, 테스트를 지우거나 고치는 것은 허용되지 않는다고 못박아요.
- 세션 시작 순서: `pwd` → git log와 진행 파일 읽기 → 가장 우선순위 높은 미완료 항목 하나 고르기 → `init.sh` 실행 → 새 작업 전에 기본 검사부터.
- 관찰된 실패와 해결: 너무 일찍 "다 했다"고 선언함 → 통과/실패가 적힌 기능 목록, 기록 없이 망가진 진행 → 커밋과 진행 파일, 검증 없이 완료 표시 → 실제 사용처럼 확인하는 테스트 강제.

**근거: Anthropic, C 컴파일러(병렬 Claude 16개, 2주, 세션 약 2,000개)** — https://www.anthropic.com/engineering/building-c-compiler
- "검증기가 거의 완벽해야 한다. 그렇지 않으면 Claude는 엉뚱한 문제를 푼다."
- 테스트 하네스는 출력이 몇 줄 정도여야 하고, 자세한 내용은 파일에 로그로 남겨요(컨텍스트 오염 방지).
- README와 진행 파일을 자주 갱신하게 해서 새 컨테이너에서 시작한 에이전트도 상황을 바로 파악하게 했어요.
- 통과율 99 %에 도달한 뒤 CI를 붙여서 새 커밋이 기존 기능을 깨뜨리지 못하게 했어요.

**이 프로젝트에 적용**
- `design/acceptance.json`: `REQUIREMENTS.md`의 각 줄을 검사 가능한 항목으로 바꿔요. 예: `{"id":"R-WING-CHORD","desc":"시위 235 mm","check":"pytest cad/tests/test_invariants.py::test_chord","passes":false}`. 에이전트는 `passes`만 바꾸고, 항목 추가·수정은 변경 요청을 거쳐요.
- `design/PROGRESS.md`: 세션마다 "한 일 / 남은 일 / 깨진 것 / 다음 세션이 먼저 읽을 파일"을 몇 줄씩 추가해요.
- 커밋 규칙: 항목 하나가 끝날 때마다 커밋해요(감사 시점 커밋 3개). 그러면 재시작 대신 `git revert`나 `git checkout`으로 되돌릴 수 있어요.
- 세션 시작 절차를 `CLAUDE.md`에 적어요: `git log -10` → `PROGRESS.md` → `acceptance.json`의 미완료 항목 → `check_fresh.py` → 작업.

## 5. 한 폴더에 한 작성자 (작업 소유, 잠금, worktree)

**근거**
- Claude Code 서브에이전트 문서: frontmatter에 `isolation: worktree`를 주면 임시 git worktree(저장소의 격리된 사본)에서 실행되고, 바뀐 것이 없으면 자동으로 정리돼요. `tools` / `disallowedTools`로 쓰기 도구를 뺄 수 있어요(예: `disallowedTools: Write, Edit`). — https://code.claude.com/docs/en/sub-agents
- Claude Code 모범 사례: 병렬 세션은 worktree로 격리하라고 해요. 작성자와 검토자를 다른 세션으로 나누는 패턴도 권해요. — https://code.claude.com/docs/en/best-practices
- 같은 디렉터리에서 에이전트 둘을 돌리는 것이 가장 흔한 실수예요. 계획 → 공통 규약 정의 → 소유 범위로 작업 나누기 → 작업자마다 worktree → 작업자별 테스트 → 마지막에 합쳐서 한 번 검증하는 순서를 권하고, 브랜치는 한 번에 하나씩 병합해요. — https://dev.to/jcamarate/claude-code-worktrees-parallel-agents-without-the-conflicts-3fnl , https://www.aakashx.com/blog/parallel-claude-code-agents/
- 잠금 파일: C 컴파일러 실험에서는 에이전트가 `current_tasks/parse_if_statement.txt` 같은 파일을 써서 작업을 "잠그고", 둘이 같은 작업을 잡으면 git 동기화 때문에 두 번째 에이전트가 다른 작업을 골라요. 끝나면 pull → merge → push → 잠금 해제 순서예요. — https://www.anthropic.com/engineering/building-c-compiler
- 결정적 차단: Claude Code PreToolUse 훅은 Edit/Write 직전에 실행되고, `tool_input.file_path`를 받아서 종료 코드 2로 막을 수 있어요. CLAUDE.md는 권고이고 훅은 반드시 실행된다고 문서에 나와요. — https://code.claude.com/docs/en/hooks-guide

**이 프로젝트에 적용**
- `design/OWNERS.md`(또는 `design/locks/`): 폴더별 현재 작성자를 적어요. 예: `cad/` = CAD rev2 워크플로, `analysis/` = 공력 에이전트, `research/` = 조사 에이전트(읽기 전용 + 자기 폴더만 쓰기).
- 워크플로를 시작할 때 `design/locks/cad.lock`(작업명, 시작 시각, 담당)을 만들고 끝나면 지워요. 다른 워크플로는 잠금이 있으면 그 폴더를 읽기만 해요.
- `.claude/settings.json` PreToolUse 훅(Edit|Write): `file_path`가 잠긴 폴더이고 현재 작업이 그 잠금의 주인이 아니면 종료 코드 2로 막아요. 지금처럼 "이 폴더는 건드리지 마" 같은 프롬프트 지시를 실제 차단으로 바꾸는 거예요.
- 조사·검토 서브에이전트는 `disallowedTools: Edit`를 주거나 자기 출력 폴더만 쓰게 해요. 여러 에이전트가 CAD를 고쳐야 하면 `isolation: worktree`로 나누고 사람(또는 메인 세션)이 한 번에 하나씩 병합해요. 이 방식은 git이 필요하므로 `design/`을 git 저장소로 확실히 관리하는 것이 먼저예요.

## 6. 요구사항 동결 + 변경 요청 대기열 + 결정 기록

**근거**
- GitHub Spec Kit: `constitution.md`(바꾸지 않는 원칙) → `spec.md`(요구사항) → `plan.md`(설계) → `tasks.md`(작업 단위) → 구현의 5단계예요. 단계마다 Markdown 산출물이 다음 단계 입력이 돼요. — https://github.com/github/spec-kit/blob/main/spec-driven.md
- Claude Code 모범 사례: 큰 작업은 먼저 Claude가 사용자를 인터뷰해 `SPEC.md`를 쓰고, **새 세션**에서 그 스펙을 구현해요. 좋은 스펙은 관련 파일, 범위 밖 항목, 마지막 검증 단계를 적어요. 같은 문제를 두 번 넘게 고쳐도 안 되면 `/clear`하고 더 나은 프롬프트로 다시 시작하라고 해요. — https://code.claude.com/docs/en/best-practices
- ADR/MADR: 결정 하나에 기록 하나, 맥락·선택지·결과·날짜를 적어요. "ADR Guard" GitHub Action은 감시 경로가 바뀌었는데 ADR이 추가되지 않으면 PR을 실패시켜요. — https://github.com/adr/madr , https://github.com/joelparkerhenderson/architecture-decision-record

**이 프로젝트에 적용** (`REQUIREMENTS.md`, `CHANGE_REQUESTS.md`, `DECISIONS.md`는 이미 있어요. 이것을 지키게 만드는 장치가 빠져 있어요)
- `REQUIREMENTS.md`의 rev를 `geom_*.json`과 `manifest.json`에 기록하고, 값이 다르면 빌드를 멈춰요(2번).
- 리비전 진행 중에는 PreToolUse 훅으로 `REQUIREMENTS.md` 수정을 막고, 새 요청은 `CHANGE_REQUESTS.md`에만 추가하게 해요.
- `CHANGE_REQUESTS.md` 항목마다 `상태(대기/반영됨/보류) · 반영 리비전 · 관련 결정 번호` 열을 둬요.
- `DECISIONS.md` 표에 "되돌릴 때 드는 비용(CAD 재시작 여부)" 열을 추가해요. 날개폭이 "입력값"인 것처럼 매개변수로 바꿀 수 있는 결정과, 형상 구조를 바꾸는 결정(테이퍼 → 직사각, 날개·동체 일체)을 구분하면 재시작이 필요한 변경을 리비전 경계로 모을 수 있어요.

## 7. 자동 검사 게이트 (Stop 훅, pre-commit, CI)

**근거**
- Claude Code 모범 사례: "Claude에게 직접 돌릴 수 있는 검사를 주라. 지켜봐야 하는 세션과 맡겨 둘 수 있는 세션의 차이다." 검사를 거는 방법은 프롬프트에 넣기 → `/goal` 조건 → **Stop 훅**(검사를 통과할 때까지 턴이 끝나지 않게 막음) → 검증 서브에이전트(새 컨텍스트에서 반박 시도) 순서로 강해져요. 성공했다고 말만 하지 말고 명령과 출력을 증거로 보이게 하라고 해요. — https://code.claude.com/docs/en/best-practices
- C 컴파일러: CI로 새 커밋이 기존 코드를 깨지 못하게 했어요(위 출처).

**이 프로젝트에 적용**
- Stop 훅에는 빠른 검사만 걸어요: `python tools/check_fresh.py && pytest cad/tests -m "not slow" -q`. 출력은 몇 줄로 줄이고 자세한 내용은 `cad/out/test_log.txt`에 써요.
- 전체 빌드와 골든 테스트는 리비전을 닫을 때 한 번 돌려요. 필요하면 GitHub Actions의 ubuntu에서 `pip install build123d pytest pytest-regressions`로 돌릴 수 있지만, 개인 프로젝트라면 로컬 pre-commit으로도 충분해요.
- 검토는 다른 세션이나 서브에이전트가 `acceptance.json`과 diff만 보고 해요(작성자와 검토자 분리). 검토자는 정확성과 요구사항에 영향을 주는 문제만 보고하게 해서 과잉 설계를 막아요(모범 사례 문서의 주의 사항).

## 8. 컨텍스트 관리

- 컨텍스트가 차면 성능이 떨어지므로, 관련 없는 작업 사이에는 `/clear`, 조사는 서브에이전트로 보내요. 압축할 때 "수정한 파일 목록과 테스트 명령은 반드시 남겨라"를 CLAUDE.md에 적을 수 있어요. CLAUDE.md는 짧게 유지하고, 무시되는 규칙은 훅으로 바꾸라고 해요. — https://code.claude.com/docs/en/best-practices
- 적용: 루트 `CLAUDE.md`에는 세션 시작 절차, 빌드·테스트 명령, 폴더 소유 규칙, "골든 파일·acceptance 항목을 고치지 말 것"만 둬요. 공학 배경 지식은 `design/research/` 문서나 스킬로 따로 둬요.

---

## 도입 순서 제안 (작은 것부터, 지금 진행 중인 CAD 워크플로가 끝난 뒤)

| 순서 | 할 일 | 막는 문제 | 수고 |
|---|---|---|---|
| 1 | `design/`을 git으로 관리, 작업 단위마다 커밋 | 되돌리기 대신 재시작 | 작음 |
| 2 | `OWNERS.md` + `locks/` + PreToolUse 훅 | 동시 수정 | 작음 |
| 3 | `manifest.json` 입력 해시 + `check_fresh.py` | 오래된 산출물, AVL·문서 불일치 | 중간 |
| 4 | `cad/tests/` 규칙 테스트 + 골든 테스트(pytest-regressions) | 회귀, "다 됐다" 조기 선언 | 중간 |
| 5 | `acceptance.json` + `PROGRESS.md` + CLAUDE.md 세션 시작 절차 | 긴 작업 재시작, 맥락 잃음 | 중간 |
| 6 | `REQUIREMENTS.md` 수정 차단 훅 + 변경 요청 상태 열 | 요구사항 변동 | 작음 |
| 7 | Stop 훅에 빠른 검사, 검토 세션 분리 | 검증 없는 완료 | 작음 |

## 출처
- Anthropic, Effective harnesses for long-running agents: https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
- Anthropic, Building a C compiler with a team of parallel Claudes: https://www.anthropic.com/engineering/building-c-compiler
- Claude Code best practices: https://code.claude.com/docs/en/best-practices
- Claude Code subagents: https://code.claude.com/docs/en/sub-agents
- Claude Code hooks guide: https://code.claude.com/docs/en/hooks-guide
- DVC pipelines: https://doc.dvc.org/start/data-pipelines/data-pipelines
- Taskfile up-to-date checks: https://taskfile.dev/docs/guide/up-to-date
- Snakemake CLI (`--rerun-triggers`): https://snakemake.readthedocs.io/en/stable/executing/cli.html
- Make vs Taskfile vs Just: https://appliedgo.net/spotlight/just-make-a-task/
- Build systems should use hashes over timestamps: https://medium.com/@buckaroo.pm/build-systems-should-use-hashes-over-timestamps-54d09f6f2c4
- pytest-regressions: https://pytest-regressions.readthedocs.io/
- CargoGrid(build123d) 형상 회귀 테스트 PR: https://github.com/yxbh/CargoGrid/pull/5 , https://github.com/yxbh/CargoGrid/pull/4
- GitHub Spec Kit: https://github.com/github/spec-kit/blob/main/spec-driven.md
- MADR: https://github.com/adr/madr , ADR 모음: https://github.com/joelparkerhenderson/architecture-decision-record
- worktree 병렬 에이전트: https://dev.to/jcamarate/claude-code-worktrees-parallel-agents-without-the-conflicts-3fnl , https://www.aakashx.com/blog/parallel-claude-code-agents/
