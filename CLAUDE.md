# CLAUDE.md — 트윈붐 쿼드플레인 설계 프로젝트

AI 에이전트(Claude Code, 서브에이전트, 워크플로)가 이 저장소에서 일할 때 먼저 읽는 파일이다.
짧게 유지한다(200줄 이하). 자세한 내용은 아래 링크된 파일에 있다. 사용자에게 보이는 글은 한국어로 쓴다.

## 1. 프로젝트 한 줄 요약
3D 프린트(일반 PLA) 트윈붐 · 후방 푸셔 · 리프트 모터 4개 · ∩ 꼬리(GV293식) VTOL 쿼드플레인. 비행 제어 = 폰(Galaxy S24) + STM32 H7 보드 (2026-10-11 사용자 결정 CR-E1, 기성 ArduPilot FC 안 씀).
설계 계산은 HTML 안의 `computeDesign()` 하나, CAD는 build123d 코드 CAD, 공력 검증은 AVL/XFOIL.

## 2. 어디에 무엇이 있나
| 경로 | 내용 | 기준 여부 |
|---|---|---|
| `design/REQUIREMENTS.md` | 고정 요구사항 (형상·재료·출력·체결·목표 성능) | **최상위 기준** |
| `design/DECISIONS.md` | 결정 기록 (날짜·결정·이유) | 기준 |
| `design/CHANGE_REQUESTS.md` | 새 요구 대기열 (리비전 경계에서만 반영) | 대기열 |
| `design/airframe_design.html` | 파라메트릭 설계도, `computeDesign(inputs)` = 모든 치수·공식 | 설계값 원천 |
| `design/build_guide.html`, `design/modules/*.js` | 조립 설명서와 그 모듈(parts/assembly/wiring/flight/guide) | 산출물 |
| `design/cad/` | build123d CAD (`geom.py`, `cadlib.py`, `parts_*.py`, `iface_*.py`, `build_all.py`, `tools/*.py`, `out/`) | 산출물 |
| `design/analysis/` | AVL/XFOIL 해석, 해석 파일 내보내기 | 산출물 |
| `design/research/` | 조사 노트, `audit/method_audit.md`(방식 감사), `harness/`(하네스 조사·계획) | 참고 |
| `PROGRESS.md` | 작업 흐름별 현재 상태와 다음 할 일 | 세션 시작 시 필독 |
| `design/OWNERSHIP.md` | 어떤 역할(에이전트)이 어떤 파일을 쓰는가 | 병렬 작업 시 필독 |
| `tools/verify.py` | 빠른 점검 한 번에 (읽기 전용) | 검증 진입점 |
| `vtol_docs/`, `mugin_docs/`, `images/`, `dummy/` | 참고 자료 (수정 금지) | 참고 |

권위 순서: **REQUIREMENTS > DECISIONS > computeDesign 파라미터 > CAD/문서/해석 산출물**.
산출물이 위 기준과 다르면 산출물이 틀린 것이다(예: `design/cad/README.md`의 LW-PLA 문구는 낡은 내용).

## 3. 요구사항 · 결정 · 변경 요청 규칙
- `REQUIREMENTS.md`는 리비전 도중 고치지 않는다. 사용자가 새 요구를 말하면 `CHANGE_REQUESTS.md`에 적고,
  진행 중인 리비전은 원래 요구대로 끝낸다. 반영은 다음 리비전 시작 때 한꺼번에(사용자 확인 후).
- 중요한 선택(형상·재료·체결·도구)은 `DECISIONS.md`에 한 줄 추가(날짜 | 결정 | 이유).
- 값이 정해지지 않은 요구(예: 모터 KV, 프롭 크기)는 `[확인 필요]`로 표시하고, 그 값에 기대는 CAD 작업은 시작하지 않는다.
- 큰 작업은 "질문 → 스펙(plan) → 사용자 확인 → 새 세션에서 구현" 순서. 구현 중 요구가 흔들리면 멈추고 묻는다.

## 4. 병렬 에이전트 · 파일 소유 규칙
- 한 파일(폴더)에는 한 번에 한 역할만 쓴다. 소유표는 `design/OWNERSHIP.md`.
- 공용 파일(`design/cad/cadlib.py`, `geom.py`, `geom_*.json`, `build_all.py`, `iface_*.py`, `fus_common.py`,
  `design/airframe_design.html`의 `computeDesign`)은 **통합 담당(integrator) 한 명만** 고친다.
  모듈 담당이 바꿔야 하면 바라는 변경을 보고서로 돌려준다.
- 다른 워크플로가 작업 중인 폴더는 읽기만 한다. 작업 중 표시는 `PROGRESS.md`의 "작업 중" 칸에 적는다.
- 서브에이전트는 결과를 파일로 저장하고 경로와 짧은 요약만 돌려준다.
- 조사 담당은 출처 URL을 반드시 단다. 리뷰 담당은 파일을 고치지 않는다(만든 사람 ≠ 판정하는 사람).

## 5. 검증 방법
```bash
python tools/verify.py            # 전부 (HTML/JS 문법, computeDesign b=1500/1800/2200, CAD 점검 결과 읽기)
python tools/verify.py --no-cad   # CAD 결과 빼고
python tools/verify.py --only html design
```
- `RESULT: PASS/FAIL`과 종료 코드(0/1)로 판단한다. "다 된 것 같다"로 끝내지 말고 이 결과를 보고한다.
- CAD 점검 도구 재실행(결과 파일을 씀)은 CAD 담당만:
  `cd design/cad && python tools/screw_audit.py --no-png --strict`, `tools/driver_path_check.py --no-png --strict`, `tools/mass_cg.py --no-png`
- 전체 CAD 빌드: `cd design/cad && python build_all.py` (약 20분), 조립·검사만 `--skip-build`.
- `STALE` 표시 = 결과 파일이 `manifest.json`보다 오래됨 → 재실행 전에는 그 결과를 근거로 쓰지 않는다.
- 점검을 통과시키려고 한계값을 느슨하게 하거나 점검을 지우지 않는다. 기준값(baseline·golden)은 리비전 시작 때만 갱신.

## 6. 커밋 규칙
- 작업 단위(항목 하나)가 끝나고 `verify.py`가 이전보다 나빠지지 않았으면 커밋한다. 세션당 최소 1커밋.
- `git add`는 자기 소유 파일만 경로로 지정한다(`git add -A` 금지 — 다른 에이전트의 작업 중 파일이 섞인다).
- 커밋 메시지: 영어 한 줄 요약 + 필요하면 본문. 리비전이 끝나면 태그(`cad-rev2` 등).
- 100 MB 넘는 파일(예: `design/cad/out/quadplane_assembly.step`)은 올리지 않는다(.gitignore).
- push는 사용자가 원할 때만. force push 금지.

## 7. 세션 시작 / 끝 루틴
시작: `PROGRESS.md` 읽기 → `git log --oneline -10`, `git status` → `python tools/verify.py` → 미완료 항목 하나 고르기.
끝: `verify.py` 다시 실행 → `PROGRESS.md`의 해당 작업 흐름 갱신(한 일 · 남은 일 · 깨진 것) → 커밋.

## 8. 이 프로젝트에서 배운 것 (할 것 / 하지 말 것)
할 것
- 치수는 `computeDesign` → `geom.py`(geom_*.json 캐시) → CAD 순서로만 흐르게 한다. 숫자를 파일마다 따로 적지 않는다.
- 산출물(JSON·그림)에 만든 시각과 입력을 기록하고, 오래된 결과는 STALE로 본다.
- 나사는 `cadlib.HwLog.add("screw", pos, dir, screw_len=8|12|20, head_surface=...)`로 기록해야 점검 도구가 본다.
- 출력물은 240×240×240 이내(대각 배치 허용, 날개 조각은 세워서 시위 250까지). 나사 M3×8/12/20만, 겉면에서 일직선으로.
- 재료는 일반 PLA만(카본·구입 모터마운트 예외). 무게는 PLA 밀도 기준으로 계산.
- 체결은 M3 나사 + 인서트. 예외: 동체 조각 사이 이음만 접착(CR-B1), 해치는 구입 토글 걸쇠(CR-H2, M3 나사로 부착).
- 웹 근거가 필요한 판단은 출처를 달고, 측정되지 않은 이득은 "추정"이라고 쓴다.

하지 말 것
- 리비전 중간에 요구사항을 바꿔 CAD를 처음부터 다시 시작하기(지금까지 약 8회 재시작).
- 여러 에이전트가 같은 폴더·같은 공용 파일을 동시에 고치기.
- 낡은 산출물(옛 시위 245 mm, 상반각 2°, LW-PLA 기준 AVL/README)을 근거로 쓰기.
- 자기 작업을 자기가 판정하고 "완료"라고 하기 — 리뷰 담당 또는 `verify.py` 결과로 판정.
- 커밋 없이 수백 개 파일을 바꾼 채로 두기.
- `vtol_docs/`, `mugin_docs/`, `dummy/` 수정, `.claude/settings*.json` 임의 수정(훅은 사용자 승인 후).

## 9. 하네스 계획
권장 하네스 전체와 사용자 승인이 필요한 항목(훅 JSON 등): `design/research/harness/harness_plan.md`.
