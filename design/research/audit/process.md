# 감사: 프로젝트 진행 방식 (process)

작성 2026-10-04. 대상: 설계 → 해석 → CAD → 출력 → 시험 순서, 요구사항 관리, 설계 검토, 시험기체, 반복 방식, 형상 관리(git), 멀티 에이전트 작업 방식.

## 확인한 사실 (프로젝트 파일)

- git 저장소는 있으나 커밋은 3개뿐이고 모두 같은 날(2026-10-04)이다. 태그는 없다. 지금 커밋하지 않은 파일이 190개다. 생성물(`out/step/*.step`, `out/img/*.png`, `manifest.json`)도 git에 들어 있어서 다시 만들 때마다 변경 파일로 잡힌다.
- 버전을 파일 이름으로 나눈다: `airframe_design_v0.html`, `airframe_design_preQA.html`, `build_guide_preQA.html`.
- `design/cad/README.md`는 아직 "외피 = LW-PLA", "날개는 볼트로 분리"라고 적혀 있다. `REV2_REQUIREMENTS.md`(E: 전부 일반 PLA, F: 날개 뿌리 일체형)와 서로 다르다. 문서가 실제 결정을 따라가지 못하고 있다.
- `REV2_REQUIREMENTS.md`는 A–I 항목이 A, B, C, G, I, H, F, E, D 순서로 적혀 있다. 작업 도중에 요구사항이 덧붙은 흔적이다. 사용자 설명으로는 요구사항이 바뀌어서 CAD 전체 실행을 약 8번 다시 시작했다.
- 좋은 점도 있다. 자동 검사 도구가 있다: `tools/screw_audit.py`(나사 길이와 드라이버 경로), `driver_path_check.py`, `mass_cg.py`, OML 검사, `assembly_report.json`. 검토 기록은 `cad/reviews/*.md`에 있다. 인터페이스 파일 `iface_wing_fus.py`와 `iface_wing_node.py`가 있다. `computeDesign` 하나에서 모든 치수를 가져온다. T0–T8 단계별 시험 계획에는 GO/NO-GO 기준이 있다.
- 실물은 아직 없다. 출력하거나 시험한 부품이 없고, 첫 실물이 곧 전체 크기 기체다(날개폭 1.8 m, CAD 추정 약 4 kg, 목표 3.3 kg).

---

## 항목별 평가

### P1. 전체 순서: 설계 → 해석 → CAD → 출력 → 시험
- **우리가 한 것**: 이 순서를 한 방향으로만 진행한다. 출력과 시험 결과가 설계로 돌아오는 시점은 전체 CAD가 끝난 뒤다.
- **자료**:
  - NASA SE 핸드북은 단계를 나누되 작은 프로젝트에서는 순서와 검토를 줄이거나 맞춰서 쓰라고 한다("tailoring … is necessary and expected").
  - SpaceX식 방법은 설계 → 시뮬레이션 → 제작 → 시험을 짧게 여러 번 돈다. AIAA 논문은 이를 전통적인 폭포수 방식과 섞어 쓰는 방식으로 분석한다.
  - AIAA DBF 대학팀들은 규정이 나오고 몇 주 안에 첫 시제기를 만들고, 그 뒤에 해석하고 최적화한다.
- **판정**: 개선 필요.
- **권고**: 순서는 그대로 두고, 위험이 큰 부분(붐–노드 결합, 날개 이음, 호버 추력)은 CAD 완성을 기다리지 않는다. 먼저 출력해서 시험하는 짧은 고리를 따로 돈다(P4, P5).
- **우선순위**: 높음.

### P2. 요구사항 먼저 정하고 동결하기
- **우리가 한 것**:
  - 요구사항 A–I는 CAD가 이미 돌고 있는 중에 하나씩 추가됐다(LW-PLA → 일반 PLA, 날개 볼트 → 일체형 뿌리, 상반각 2° → 0°, 나사 방향 등).
  - 그때마다 전체를 다시 실행했다. 약 8번이다.
  - 요구사항 문서에 번호는 있지만 합격 기준 수치와 버전, 동결 표시가 없다.
- **자료**:
  - "Rule of ten": 단계가 하나 넘어갈 때마다 바꾸는 비용이 약 10배로 커진다. 요구사항 단계에서 고치면 거의 공짜이고, 끝까지 가서 고치면 최대 100배가 든다. ([CENIT](https://cenit.com/en_EN/newsroom/article/cost-risks-in-engineering-change-management.html), [sekkei-tech](https://sekkei-tech.com/2026/08/09/finalizing-design-specifications-en/))
  - 범위가 커지는 문제(scope creep)는 "동결 뒤에 일정과 비용 조정 없이 요구사항을 조금씩 더하는 것"으로 정의되고, 프로젝트 지연의 주요 원인이다. ([Quality Magazine](https://www.qualitymag.com/articles/98511-the-hidden-threat-to-project-success-managing-scope-creep-in-engineering))
  - NASA는 요구사항 기준선을 정하고 변경을 관리하라고 한다(SRR에서 기준선). ([NASA SE Handbook](https://www.nasa.gov/wp-content/uploads/2018/09/nasa_systems_engineering_handbook_0.pdf), [NPR 7123.1C](https://nodis3.gsfc.nasa.gov/displayAll.cfm?Internal_ID=N_PR_7123_001C_&page_name=all))
- **판정**: 잘못됨. 다시 시작한 횟수가 가장 큰 시간 손실이다.
- **권고**:
  1. `REQUIREMENTS.md` 하나를 만든다. 항목마다 ID, 합격 기준 수치(예: 파트 ≤ 240 mm, 나사 길이 3종, 이륙중량 ≤ 3.3 kg ±10 %), 출처를 적고 맨 위에 "기준선 v1, 동결일"을 적는다.
  2. CAD 실행 중에 생긴 새 요구는 `CHANGE_REQUESTS.md`에 쌓아만 둔다. 실행이 끝나면 한꺼번에 검토해서 v2에 반영한다. 돌고 있는 실행은 절대 바꾸지 않는다.
  3. 변경을 받아들이기 전에 영향받는 모듈과 예상 재계산 시간을 한 줄로 적는다.
- **우선순위**: 높음.

### P3. 설계 검토 게이트 (SRR / PDR / CDR)
- **우리가 한 것**: CAD가 끝난 뒤의 검토(`reviews/*.md`, `round1_results.md`)와 갭 분석은 있다. CAD를 시작하기 전에 형상, 재료, 결합 방식, 무게 예산을 확인하는 검토는 없었다. 그래서 LW-PLA나 볼트 날개 같은 기본 결정이 CAD 도중에 뒤집혔다.
- **자료**:
  - NASA: SRR에서 요구사항 기준선, PDR에서 예비 설계, CDR에서 상세 설계 기준선을 정한다. 작은 프로젝트는 계획서를 "몇 문단이나 몇 쪽"으로 줄여도 된다. ([NASA SE Handbook Rev2](https://soma.larc.nasa.gov/SIMPLEx/pdf_files/NASA-SP-2016-6105-Rev2.pdf), [SEH 3.0 생명주기](https://www.nasa.gov/reference/3-0-nasa-program-project-life-cycle/))
  - AIAA DBF 팀들도 가을에 예비 설계 검토를 하고 봄에 보고서를 낸다. ([AIAA DBF 제안서 예시](https://aiaa.org/wp-content/uploads/2024/12/dbf-2023-competition-top-3-proposals.pdf), [Aerospace America](https://aerospaceamerica.aiaa.org/institute/from-classroom-to-flight-line-30-years-of-design-build-fly/))
- **판정**: 개선 필요.
- **권고**: 한 쪽짜리 게이트 3개를 둔다.
  - **G-A (CAD 시작 전, PDR 해당)**: 형상, 재료, 결합 방식, 파트 크기, 무게 예산, 인터페이스 목록을 사용자가 확인하고 서명한다.
  - **G-B (전체 출력 전, CDR 해당)**: 자동 검사 전부 통과, 무게 ≤ 예산, 핵심 부품 시험 출력과 하중 시험 통과.
  - **G-C (첫 비행 전)**: 기존 T0–T2 기준을 쓴다.
  - 게이트를 통과한 결정은 다음 게이트 전까지 다시 열지 않는다.
- **우선순위**: 높음.

### P4. 작은 시험기체나 부분 시제품을 먼저 만들기
- **우리가 한 것**: 첫 실물이 곧 최종 크기 기체다. 3D 프린트 기체도, ArduPilot 쿼드플레인 튜닝도 경험 없이 4 kg 기체로 바로 간다.
- **자료**:
  - ArduPilot 문서는 처음부터 새로 설계하기보다 이미 있는 고정익 기체를 쿼드플레인으로 바꾸는 방법을 먼저 소개한다. 모터 정렬이 몇 도만 틀어져도 요 제어가 사라질 수 있다고 경고한다. ([ArduPilot Building a QuadPlane](https://ardupilot.org/plane/docs/quadplane-building.html))
  - Axel Brinkeby는 "개념을 시험하고 최대한 배우기 위한 싼 재료의 빠른 시제기"를 먼저 만들었다. 그 결과 모터 기울임, quick-tune 스크립트, 역천이 문제를 배웠다. ([ArduPilot Discourse – Custom quadplane test platform](https://discuss.ardupilot.org/t/custom-quadplane-test-platform/105925))
  - 날개폭 2.5 m의 3D 프린트 VTOL은 첫 비행에서 추락했고, 최소 3번 다시 만들었다(5.7 kg → 5 kg). 추력 대 무게 여유 부족과 ESC 문제가 원인이었다. ([ArduPilot Discourse – 3d printed VTOL plane](https://discuss.ardupilot.org/t/3d-printed-vtol-plane/120094))
  - 3D 프린트 RC기 설계 안내: "전체를 다 만든 뒤에 시험 출력하면 1~2주를 버릴 수 있다. 도중에 작은 시험 조각을 출력하라." ([Instructables](https://www.instructables.com/How-to-Design-and-Print-3d-Printed-RC-Aircrafts/))
  - VTOL 개발에서 축소 시범기를 먼저 날리는 것은 흔한 방법이다(예: 20 % 축소기). ([MATEC 소형 VTOL 논문](https://www.matec-conferences.org/articles/matecconf/pdf/2018/11/matecconf_eureca2018_02023.pdf))
- **판정**: 개선 필요.
- **권고**: CAD 작업과 동시에 다음 두 가지를 한다.
  1. **호버 리그**: 우리 노드블록, 붐, 구입 모터 마운트, 13" 프롭, ESC, FC로 간단한 십자 프레임(또는 폼보드 날개)을 만든다. 추력대 시험(G2), 3° 기울임 요 권한, ArduPilot Q_ 파라미터를 먼저 익힌다. 같은 전장품을 최종 기체에 그대로 옮긴다.
  2. **핵심 단면 시험 출력**: 날개 이음 1개, 노드블록 1개, 동체–날개 뿌리 블렌드 일부, 인서트 보스 시편을 출력한다. 조립성, 나사 경로, 무게, 하중(G1)을 확인한 뒤 전체 CAD를 동결한다.
  - 원하면 기존 폼 기체를 쿼드플레인으로 바꿔 T4–T6(천이, 튜닝)을 먼저 연습할 수도 있다.
- **우선순위**: 높음.

### P5. 반복(build → fly → fix)과 단계별 시험
- **우리가 한 것**: T0(벤치) → T1(지상) → T2(테더 호버) → T3(호버 튜닝) → T4(활공) → T5(천이) → T6(고정익 튜닝) → T7(자동) → T8(체공). 단계마다 GO/NO-GO 기준이 있다. 다만 CAD 쪽 반복 단위는 "기체 전체 재실행"이다.
- **자료**:
  - SpaceX의 build–fly–fix 방식: 빨리 날리고, 부분 실패를 받아들이고, 모르는 것을 줄여 간다. ([AIAA 2024-2054](https://arc.aiaa.org/doi/abs/10.2514/6.2024-2054), [FutureBlind](https://futureblind.com/p/take-the-iterative-path))
  - 실제 쿼드플레인 추락은 천이 단계와 ESC, 진동에서 자주 난다. ([ArduPilot – 천이 중 추락](https://discuss.ardupilot.org/t/quadplane-crash-during-transition-log-file-analysis/49009), [CanberraUAV OctaQuadPlane](https://diydrones.com/profiles/blogs/building-flying-and-not-crashing-a-large-octaquadplane))
- **판정**:
  - 시험 계획 자체는 **적절**하다.
  - CAD 반복 단위가 너무 크다. 이 부분은 **개선 필요**다.
- **권고**:
  - CAD는 모듈 단위로 반복한다(`--only wing` 등 이미 있는 기능을 기본으로 쓴다). 인터페이스가 바뀌지 않으면 다른 모듈은 캐시를 쓴다.
  - 시험에서 문제가 나오면 수정은 해당 부품 1–2개만 다시 출력하는 크기로 제한한다.
  - 각 T 단계 결과(로그, 측정값)를 같은 git 커밋에 남긴다.
- **우선순위**: 중간.

### P6. 형상 관리 (git, 버전, 생성물)
- **우리가 한 것**:
  - 커밋 3개, 태그 없음, 커밋하지 않은 파일 190개.
  - `_v0` / `_preQA` 복사본으로 버전을 관리한다.
  - STEP, PNG 같은 생성물을 git에 넣는다.
  - README가 REV2와 맞지 않는다.
  - 다른 워크플로가 지금 같은 `design/cad` 폴더를 직접 고치고 있다.
- **자료**:
  - 하드웨어 저장소에서는 원본(코드, 설계 문서)만 계속 추적한다. 출력물(STEP/STL/BOM)은 제작 시점에 태그(`git tag -a v1.0.0`)를 달고 릴리스에 첨부해서 "실물 ↔ 설계 상태"를 영구히 연결한다. 큰 바이너리는 Git LFS를 쓴다. ([Flux – Git for Hardware](https://www.flux.ai/p/blog/git-for-hardware), [AllSpice](https://www.allspice.io/post/revision-control-concepts-git-for-hardware), [cadshift](https://cadshift.com/blog/cad-file-version-control-best-practices/))
  - Claude Code 문서: 체크포인트는 git을 대신할 수 없다. 병렬 세션은 worktree로 분리해서 편집 충돌을 막는다. ([Claude Code Best practices](https://code.claude.com/docs/en/best-practices))
- **판정**: 개선 필요.
- **권고**:
  1. 지금 상태를 `rev2-wip` 브랜치에 커밋한다. 리비전마다 커밋하고, 출력을 시작하는 상태에는 태그(`cad-rev2.0`)를 단다. 출력한 부품 라벨에 태그 이름을 적는다.
  2. `out/step`, `out/img`, `out/stl`은 `.gitignore`에 넣는다. 대신 태그 릴리스에 압축 파일로 첨부하거나 LFS로 관리한다. `manifest.json`, 검사 JSON 같은 작은 텍스트 결과는 남겨서 diff로 비교한다.
  3. `_v0`/`_preQA` 복사본은 지우고 git 기록으로 대신한다.
  4. README는 커밋할 때마다 REQUIREMENTS와 맞는지 확인한다(자동 검사 한 줄이면 된다).
  5. 병렬 에이전트는 각자 git worktree나 브랜치에서 일하고, 끝나면 병합한다.
- **우선순위**: 높음.

### P7. 결정 기록 (Decision log)
- **우리가 한 것**: 결정들(일반 PLA, 상반각 0°, 바깥쪽 3° 기울임, 직선 날개, 나사 3종 등)이 대화, 요구사항 파일, HTML 문서에 흩어져 있다.
- **자료**: ADR은 결정 하나를 짧게 적은 기록이다(날짜, 맥락, 검토한 선택지, 결정, 결과). 이미 정한 결정을 다시 논의하는 일을 줄여 준다. 결정이 바뀌면 원본을 고치지 않고 새 기록으로 대체하고 서로 연결한다. ([Google Cloud ADR](https://docs.cloud.google.com/architecture/architecture-decision-records), [Microsoft Azure WAF](https://learn.microsoft.com/en-us/azure/well-architected/architect-role/architecture-decision-record))
- **판정**: 개선 필요.
- **권고**: `design/DECISIONS.md`에 D-001…을 만든다. 각 결정에 근거 링크와 "이것이 바뀌면 영향받는 모듈"을 적는다. 에이전트에게 작업을 줄 때 이 파일을 함께 준다. 그러면 에이전트가 이미 정한 사항을 다시 묻거나 뒤집지 않는다.
- **우선순위**: 중간.

### P8. 인터페이스를 먼저 고정하기 (ICD)
- **우리가 한 것**: `iface_wing_fus.py`, `iface_wing_node.py`로 날개 ↔ 동체, 날개 ↔ 노드 결합 지점과 상수를 따로 정했다. 좋은 방향이다. 꼬리 ↔ 붐, 해치, 기어, 방화벽 인터페이스는 각 모듈 안에 흩어져 있다.
- **자료**:
  - 인터페이스는 프로젝트 초기에 정하고 관리해야 통합 문제와 다시 하는 일이 줄어든다. ICD는 각 팀이 "움직이는 목표가 아닌 고정된 계약"을 보고 병렬로 일하게 해 준다. ([Interface Control 패턴](https://commons-os.github.io/patterns/interface-control/), [NASA 인터페이스 관리](https://ntrs.nasa.gov/api/citations/20160010336/downloads/20160010336.pdf), [Wikipedia ICD](https://en.wikipedia.org/wiki/Interface_control_document))
  - 병렬 코딩 에이전트도 같다. 공유 인터페이스 파일을 실행 중에 아무도 바꾸지 않게 하면 에이전트들이 안정된 계약을 기준으로 일할 수 있다. ([Northflank](https://northflank.com/blog/how-to-run-multiple-coding-agents-in-parallel), [blink.new](https://blink.new/blog/multi-agent-coding-workflow))
- **판정**:
  - 날개 쪽 인터페이스는 **적절**하다.
  - 나머지 인터페이스는 **개선 필요**다.
- **권고**: `iface_*.py`를 모든 결합부에 만든다(tail_boom, fus_hatch, fus_gear, firewall_motor). 결합부마다 위치, 나사 축과 길이, 공차를 적는다. 인터페이스 파일은 게이트(G-A) 때만 바꾸고, 바꾸면 영향받는 두 모듈만 다시 만든다.
- **우선순위**: 중간.

### P9. 멀티 에이전트 AI 작업 방식
- **우리가 한 것**: 여러 에이전트가 같은 `design/cad` 폴더를 동시에 고친다. 작업 지시는 긴 요구사항 프롬프트(REV2 A–I)로 내린다. 자동 검사 도구로 결과를 확인한다(좋음). 검토 에이전트의 결과는 `reviews/`에 남긴다.
- **자료**:
  - Claude Code 문서:
    - "실행할 수 있는 검사(테스트, 빌드, 스크린샷)를 주는 것이 효과가 가장 크다."
    - 탐색 → 계획 → 구현 → 커밋 순서로 일한다.
    - 큰 작업은 먼저 사양서(SPEC)를 쓰고 새 세션에서 실행한다. 사양서에는 범위 밖인 것과 끝에서 할 검증 단계를 적는다.
    - 같은 문제를 두 번 넘게 고쳐도 안 되면 컨텍스트를 비우고 더 좋은 프롬프트로 다시 시작한다.
    - 병렬 세션은 worktree로 나눈다.
    - 검토자는 새 컨텍스트에서 계획 대비 빠진 것만 찾게 한다. 그렇지 않으면 사소한 지적까지 다 고치느라 과설계가 된다.
    - ([Claude Code Best practices](https://code.claude.com/docs/en/best-practices))
  - 병렬 에이전트 운영 글들: 여러 기능이 손대는 파일은 한 에이전트에게만 맡기고, 누가 어느 폴더를 맡는지 문서로 정한다. ([Northflank](https://northflank.com/blog/how-to-run-multiple-coding-agents-in-parallel), [agentsroom](https://agentsroom.dev/blog/run-coding-agents-in-parallel))
- **판정**:
  - 자동 검사 도구로 결과를 확인하는 것은 **적절**하다.
  - 요구사항이 바뀐 채 실행을 다시 시작하는 것과 같은 폴더 동시 편집은 **개선 필요**다.
- **권고**:
  1. 실행 하나에는 동결된 사양서 하나만 준다(REQUIREMENTS vN + DECISIONS + iface 파일).
  2. 모듈마다 담당 에이전트를 하나로 정한다(파일 소유표). 공유 파일(`cadlib.py`, `fus_common.py`, `iface_*.py`)은 통합 담당 하나만 고친다.
  3. 에이전트마다 worktree나 브랜치를 쓰고, 검사를 통과한 것만 병합한다.
  4. "완료"의 정의를 검사 명령으로 정한다(예: `screw_audit --strict`, OML ≤ 0.3 mm, 파트 ≤ 240, 질량 ≤ 예산). 검사가 실패하면 다시 고친다.
  5. 검토 에이전트는 요구사항 위반만 보고하게 한다(과설계 방지).
- **우선순위**: 높음.

### P10. 자동 검사와 회귀 테스트, 빠른 반복 시간
- **우리가 한 것**: 나사 검사, 드라이버 경로, OML, 간섭, 베드 크기, 질량/CG 도구가 있다. 전체 빌드는 약 20분 이상 걸린다(불리언 연산이 느림).
- **자료**:
  - build123d는 부피, 무게중심, 경계상자 같은 형상 값을 바로 계산할 수 있다. 이를 회귀 테스트로 쓰면 코드를 바꿀 때 생긴 퇴행을 잡을 수 있다. ([build123d 문서](https://build123d.readthedocs.io/), [build123d GitHub](https://github.com/gumyr/build123d))
  - 검사가 통과/실패 신호를 주면 에이전트가 스스로 반복을 닫는다. ([Claude Code Best practices](https://code.claude.com/docs/en/best-practices))
- **판정**: 적절. 더 다듬을 수 있다.
- **권고**:
  - 파트마다 부피, 질량, 경계상자 기준값을 `out/baseline.json`에 두고 차이가 일정 % 넘으면 알린다.
  - 인터페이스 해시가 같으면 그 모듈은 캐시를 쓴다.
  - 빠른 확인용 "저해상도/구멍 없는 모드"와 최종 모드를 나눈다. 이렇게 하면 다시 시작하는 비용 자체가 작아진다.
- **우선순위**: 중간.

### P11. 무게 예산 관리
- **우리가 한 것**: 목표는 약 3.3 kg인데 CAD 추정은 약 4 kg(+21 %)이다. 무게를 이유로 작업을 멈추는 게이트는 없다.
- **자료**:
  - ArduPilot: 고정익 기체가 추가된 리프트 모터와 동력계의 무게를 견뎌야 하고, 리프트 모터는 총중량 외에 추가 하중까지 감당해야 한다. ([ArduPilot](https://ardupilot.org/plane/docs/quadplane-building.html))
  - 2.5 m 프린트 VTOL은 5.7 kg으로 추력/무게가 약 1.2밖에 안 됐다. 포럼은 이를 "하한"이라고 지적했고, 무게를 줄이는 재설계를 여러 번 했다. ([ArduPilot Discourse](https://discuss.ardupilot.org/t/3d-printed-vtol-plane/120094))
- **판정**: 개선 필요.
- **권고**:
  - 무게 예산을 구조, 동력, 전장, 배터리로 나눠 `REQUIREMENTS.md`에 넣는다.
  - G-B 게이트에서 "CAD 질량 + 구입품 ≤ 목표 × 1.05"를 확인한다. 넘으면 출력하지 않는다.
  - 시편을 출력해서 실측한 g/cm³와 벽 두께로 추정값을 보정한다.
- **우선순위**: 높음.

### P12. 범위와 문서 양 (첫 비행 전)
- **우리가 한 것**: 첫 실물이 나오기 전에 문서가 매우 많다. 빌드 가이드 HTML이 약 560 KB이고, 6단계 문서, 배선, 비행, 페이로드, 내보내기, 갭 분석이 있다. 이 문서들도 요구사항이 바뀔 때마다 함께 고쳐야 한다.
- **자료**: MVP의 핵심은 "가장 위험한 가정을 가장 싸게 검증해서 배우는 것"이다. 기능을 다 갖춘 첫 제품이 아니다. Steve Blank의 농업 드론 사례는 드론 없이 같은 질문에 답할 수 있음을 보여 준다. ([Steve Blank](https://steveblank.com/2013/07/22/an-mvp-is-not-a-cheaper-product-its-about-smart-learning/), [HBR](https://hbr.org/2014/02/what-drones-and-crop-dusters-can-teach-about-minimum-viable-product))
- **판정**: 개선 필요.
- **권고**:
  - 첫 비행(T3 호버)까지 필요한 문서와 부품만 "v1 범위"로 묶는다.
  - 페이로드, 장거리, 자동 임무 문서는 T3를 통과할 때까지 손대지 않는다.
  - 문서는 `computeDesign`과 `manifest.json`에서 자동으로 만들어지는 부분만 유지한다. 그래야 요구사항이 바뀌어도 손으로 고칠 곳이 없다.
- **우선순위**: 중간.

---

## 요약 표

| # | 항목 | 판정 | 우선 |
|---|---|---|---|
| P1 | 단방향 순서, 늦은 실물 피드백 | 개선 필요 | 높음 |
| P2 | 요구사항 동결 없음 (CAD 재시작 약 8회) | **잘못됨** | 높음 |
| P3 | CAD 시작 전 설계 검토 게이트 없음 | 개선 필요 | 높음 |
| P4 | 시험기와 부분 시제품 없음 (첫 실물이 최종 기체) | 개선 필요 | 높음 |
| P5 | 시험 계획 T0–T8 / CAD 반복 단위 | 적절 / 개선 필요 | 중간 |
| P6 | git 형상 관리 (커밋 3개, 미커밋 190개, 태그 없음, 생성물 추적, 낡은 README) | 개선 필요 | 높음 |
| P7 | 결정 기록 없음 | 개선 필요 | 중간 |
| P8 | 인터페이스 고정 (날개만 있음) | 적절(부분) / 개선 필요 | 중간 |
| P9 | 멀티 에이전트 동시 편집, 사양 변경 | 개선 필요 (검증 도구는 적절) | 높음 |
| P10 | 자동 검사와 회귀 | 적절 | 중간 |
| P11 | 무게 예산 게이트 없음 (+21 %) | 개선 필요 | 높음 |
| P12 | 첫 비행 전 범위와 문서 과다 | 개선 필요 | 중간 |

## 더 빨리 수렴하는 작업 구조 (제안)

1. **기준선 v1 동결 (반나절)**
   - `REQUIREMENTS.md`(ID, 수치 합격선, 무게 예산), `DECISIONS.md`, `iface_*.py` 목록을 만든다.
   - 사용자가 확인하면 G-A 통과로 본다.
   - 이후 새 요구는 `CHANGE_REQUESTS.md`에만 쌓는다.
2. **두 갈래를 동시에 진행 (1~2주)**
   - **A. 실물**: 핵심 단면 시험 출력(인서트 보스, 날개 이음, 노드블록), 하중과 무게 실측, 호버 리그 T0–T2.
   - **B. CAD**: 모듈마다 담당 에이전트 1개와 worktree를 둔다. 검사가 통과하면 병합하고 리비전마다 git 태그를 단다.
3. **리비전 경계 (주 1회 정도)**
   - A의 실측 결과와 쌓인 변경 요청을 한꺼번에 검토한다. 받아들인 것만 v(n+1)로 바꾼다.
   - 영향받는 모듈만 다시 만든다.
4. **G-B (출력 동결)**: 모든 검사 통과, 질량 ≤ 예산 × 1.05, 시편 시험 통과. 그다음 태그를 달고 전체를 출력한다.
5. **T0–T8**: 기존 계획대로 한다. 결과와 로그는 같은 태그 기준으로 커밋하고, 수정은 부품 단위 리비전으로 한다.

이 구조의 핵심은 세 가지다.
- 요구사항은 실행 경계에서만 바뀐다.
- 위험이 큰 질문은 실물로 먼저 답한다.
- 에이전트는 동결된 사양 하나와 자기 파일만 가지고 검사가 통과할 때까지 일한다.

## 출처
- NASA Systems Engineering Handbook: https://www.nasa.gov/wp-content/uploads/2018/09/nasa_systems_engineering_handbook_0.pdf · Rev2: https://soma.larc.nasa.gov/SIMPLEx/pdf_files/NASA-SP-2016-6105-Rev2.pdf · NPR 7123.1C: https://nodis3.gsfc.nasa.gov/displayAll.cfm?Internal_ID=N_PR_7123_001C_&page_name=all · 생명주기: https://www.nasa.gov/reference/3-0-nasa-program-project-life-cycle/
- 변경 비용 / scope creep: https://cenit.com/en_EN/newsroom/article/cost-risks-in-engineering-change-management.html · https://sekkei-tech.com/2026/08/09/finalizing-design-specifications-en/ · https://www.qualitymag.com/articles/98511-the-hidden-threat-to-project-success-managing-scope-creep-in-engineering
- ArduPilot: https://ardupilot.org/plane/docs/quadplane-building.html · https://discuss.ardupilot.org/t/custom-quadplane-test-platform/105925 · https://discuss.ardupilot.org/t/3d-printed-vtol-plane/120094 · https://discuss.ardupilot.org/t/quadplane-crash-during-transition-log-file-analysis/49009 · https://diydrones.com/profiles/blogs/building-flying-and-not-crashing-a-large-octaquadplane
- 시제품 / 시험 출력: https://www.instructables.com/How-to-Design-and-Print-3d-Printed-RC-Aircrafts/ · https://www.matec-conferences.org/articles/matecconf/pdf/2018/11/matecconf_eureca2018_02023.pdf
- 반복 개발: https://arc.aiaa.org/doi/abs/10.2514/6.2024-2054 · https://futureblind.com/p/take-the-iterative-path · AIAA DBF: https://aiaa.org/wp-content/uploads/2024/12/dbf-2023-competition-top-3-proposals.pdf · https://aerospaceamerica.aiaa.org/institute/from-classroom-to-flight-line-30-years-of-design-build-fly/
- 형상 관리: https://www.flux.ai/p/blog/git-for-hardware · https://www.allspice.io/post/revision-control-concepts-git-for-hardware · https://cadshift.com/blog/cad-file-version-control-best-practices/
- 결정 기록: https://docs.cloud.google.com/architecture/architecture-decision-records · https://learn.microsoft.com/en-us/azure/well-architected/architect-role/architecture-decision-record
- 인터페이스: https://commons-os.github.io/patterns/interface-control/ · https://ntrs.nasa.gov/api/citations/20160010336/downloads/20160010336.pdf · https://en.wikipedia.org/wiki/Interface_control_document
- AI 에이전트: https://code.claude.com/docs/en/best-practices · https://northflank.com/blog/how-to-run-multiple-coding-agents-in-parallel · https://agentsroom.dev/blog/run-coding-agents-in-parallel · https://blink.new/blog/multi-agent-coding-workflow
- build123d: https://build123d.readthedocs.io/ · https://github.com/gumyr/build123d
- MVP: https://steveblank.com/2013/07/22/an-mvp-is-not-a-cheaper-product-its-about-smart-learning/ · https://hbr.org/2014/02/what-drones-and-crop-dusters-can-teach-about-minimum-viable-product
