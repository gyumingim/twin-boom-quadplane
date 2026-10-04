# PROGRESS — 작업 흐름별 현재 상태

세션을 시작하는 에이전트는 이 파일부터 읽는다. 끝낼 때 자기 작업 흐름 칸만 갱신한다(한 일 · 남은 일 · 깨진 것).
기준: `design/REQUIREMENTS.md` rev 2026-10-04. 점검: `python tools/verify.py`.

마지막 갱신: 2026-10-04 (하네스 도입 세션)

## 지금 작업 중 (다른 에이전트는 이 경로를 쓰지 말 것)
| 경로 | 누가 | 시작 | 메모 |
|---|---|---|---|
| `design/cad/`, `design/modules/`, `design/analysis/`, `design/airframe_design.html`, `design/build_guide.html` | CAD rev2 워크플로 | 2026-10-04 | 끝나면 이 줄을 지우고 기준선 커밋 |

## 작업 흐름
### 1. 설계 계산 (`design/airframe_design.html`, computeDesign)
- 상태: 동작함. verify 스모크 테스트 b=1500/1800/2200 예외 없음, 시위 235 mm.
- 빨간 점검: b=1800 "푸셔 프롭 크기", b=1500 실속·WCL, b=2200 구조 무게.
- 남은 일: 외피 밀도를 LW-PLA 0.60 → PLA 1.24로 고치고 무게 다시 닫기(설계 무게 약 4.4 kg) — 감사 1순위.

### 2. CAD rev2 (`design/cad/`) — 작업 중
- 요구: `design/cad/REV2_REQUIREMENTS.md` (A~I: 일직선 나사, 나사 3종, 중앙 몸체 일체, PLA 단일, 상반각 0°, 돌출 없음).
- 마지막으로 읽은 점검 결과(모두 `manifest.json`보다 오래됨 = STALE):
  screw_audit 위반 18 / driver_path 막힘 3 / mass_cg 출력물 1718 g(목표 1400~1600), CG 뒤쪽 12 mm 벗어남, LW 재료 949 g 남음.
  베드 240 mm 초과 파트 없음(54개).
- 다음: rev2 마무리 → 점검 도구 재실행 → 기준선 커밋·태그 `cad-rev2` → `CHANGE_REQUESTS.md`의 rev3 시작.

### 3. 조립 설명서 (`design/build_guide.html`, `design/modules/`)
- 상태: 문법 점검 PASS. CAD rev2 결과로 다시 맞춰야 함.

### 4. 공력 해석 (`design/analysis/`)
- 상태: AVL 결과가 옛 형상(시위 245, 상반각 2°) 기준 — 낡음.
- 다음: CAD rev2 이후 현재 형상으로 재실행, 결과에 형상 해시 기록(감사 8순위).

### 5. 조사·감사 (`design/research/`)
- 완료: `audit/method_audit.md`(8개 주제 감사), `harness/anthropic.md`·`github.md`·`engineering.md`(하네스 조사), `harness/harness_plan.md`.

### 6. 하네스 (저장소 루트, `tools/`)
- 완료: `CLAUDE.md`, `AGENTS.md`, `PROGRESS.md`, `design/OWNERSHIP.md`, `tools/verify.py`.
- 사용자 승인 대기: Claude Code 훅(`.claude/settings.json`), 서브에이전트 정의, 워크트리 — `harness_plan.md` 4장.
- 다음(CAD 작업 끝난 뒤): `design/` 기준선 커밋 → 산출물 입력 해시(manifest) → `acceptance.json` → 훅.

## 지표 (하네스 효과 확인용)
| 리비전 | CAD 재시작 횟수 | 커밋 수 | verify FAIL 수 | 메모 |
|---|---|---|---|---|
| rev2 (하네스 이전) | 약 8 | 3 (총) | 3 (CAD, STALE) | 감사 시점 미커밋 변경 약 190개 |
