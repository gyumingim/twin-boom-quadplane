# 파일 소유표 (병렬 에이전트용)

규칙: **한 파일에는 한 번에 한 역할만 쓴다.** 소유자가 아닌 역할은 읽기만 하고, 바꿀 것이 있으면 보고서로 소유자(대개 통합 담당)에게 넘긴다.
공용 파일은 통합 담당만 고친다. 모듈 담당끼리 맞출 값은 `design/cad/iface_*.py`에 두고, 그 파일도 통합 담당이 고친다.
작업 중인 경로는 루트 `PROGRESS.md`의 "지금 작업 중" 표에 적는다. 같은 역할을 둘 이상 동시에 돌리면 각자 다른 git worktree에서 일한다.

## 역할
| 역할 | 하는 일 | 쓰는 파일 (소유) | 읽기만 |
|---|---|---|---|
| **사용자** | 요구 확정, 리비전 시작·종료 승인, 비행 안전 항목 승인 | `design/REQUIREMENTS.md`, `design/DECISIONS.md` (에이전트는 사용자 지시가 있을 때만 대신 적음) | — |
| **오케스트레이터 / 통합 담당 (integrator)** | 작업 나누기, 공용 파일·인터페이스 수정, 빌드 통합, 커밋 | `design/airframe_design.html`(computeDesign), `design/cad/cadlib.py`, `geom.py`, `geom_*.json`, `fus_common.py`, `iface_*.py`, `build_all.py`, `REV*_REQUIREMENTS.md`, `design/cad/README.md`, `design/cad/coupons/`(rev3.8 시편 STL), `design/cad/concepts/gv293_tail·wide_hatch·rev38_bond_vol`(개념 사본, 2026-10-11), `design/CHANGE_REQUESTS.md`(정리), 루트 `PROGRESS.md`, `CLAUDE.md`, `AGENTS.md`, `design/OWNERSHIP.md`, `tools/` | 전부 |
| **날개 담당** | 중앙·외측 날개, 보조익, 서보 덮개 | `design/cad/parts_wing.py` | geom, cadlib, iface |
| **동체 담당** | 동체 외피·중앙 몸체, 해치, 내부 | `design/cad/parts_fus_shell.py`, `parts_fus_hatch.py`, `parts_fus_internal.py`, `parts_fuselage.py` | `fus_common.py`, iface |
| **노드 담당** | 노드 블록(날개↔붐), 붐 캡, 구입 모터 마운트 참조 | `design/cad/parts_nodes.py` | iface |
| **꼬리 담당** | 수평·수직 꼬리, 조종면, 꼬리 이음 | `design/cad/parts_tail.py` | iface |
| **소품 담당** | 랜딩기어 발, 혼 등 | `design/cad/parts_small.py` | iface |
| **CAD 점검 도구 담당** | 나사·드라이버 경로·무게/CG·조립 그림 도구 | `design/cad/tools/*.py`, `design/cad/out/*.json`(점검 결과), `out/img/tool-*.png` | manifest |
| **빌드 실행** (통합 담당이 겸함) | `build_all.py` 실행 | `design/cad/out/` 전체(stl, step, manifest, img, print_list.html) | — |
| **조립 설명서 담당** | 설명서와 모듈 | `design/build_guide.html`, `design/modules/*` | cad/out, computeDesign |
| **공력 해석 담당** | AVL/XFOIL, 내보내기 | `design/analysis/*` | computeDesign, geom_*.json |
| **조사 담당 (researcher)** | 웹 조사, 출처 URL 필수 | `design/research/<주제>/*.md` (새 파일) | 전부 |
| **리뷰 담당 (reviewer)** | 결과 판정만, 만든 사람과 다른 에이전트 | `design/cad/reviews/*.md` (보고서만) | 전부 — 설계 파일 수정 금지 |

## 아무도 고치지 않는 것
`vtol_docs/`, `mugin_docs/`, `images/`, `dummy/` (참고 자료), `.claude/settings*.json` (사용자가 직접 또는 승인 후).

## 충돌이 났을 때
1. 먼저 쓰기 시작한 쪽이 끝날 때까지 다른 쪽은 기다리거나 보고서로 넘긴다.
2. 두 모듈이 같은 값(이음 위치, 나사 위치, 상수)을 필요로 하면 통합 담당이 `iface_*.py`에 한 번 정하고 양쪽이 읽는다.
3. 자기 소유가 아닌 파일이 바뀌어 있으면 되돌리지 말고 보고한다.
