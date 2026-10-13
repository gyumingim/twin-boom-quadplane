export const meta = {
  name: 'fix-hatch-brep',
  description: 'Diagnose and fix bloated/triangulated fuselage hatch and nose BREP (0.7–1.5 GB STEP), rebuild fuselage, rerun checks, regenerate lite STEP and reopen in a new Fusion tab',
  phases: [{ title: 'Diagnose' }, { title: 'Fix' }, { title: 'Verify' }, { title: 'Show' }],
}
const R = 'C:\\Users\\a3162\\Desktop\\비행기'
const SP = 'C:\\Users\\a3162\\AppData\\Local\\Temp\\claude\\c--Users-a3162-Desktop----\\27548596-eef5-4a58-bd39-e92ba44d822c\\scratchpad'
const COMMON = `프로젝트 ${R} (CLAUDE.md 필독: 파일 소유 — 동체 파일 parts_fus_*.py 는 동체 담당, fus_common·cadlib·build_all 은 통합 담당; 이 작업은 사용자 요청이라 한 담당이 순서대로 하되 커밋은 파일별 의미 있게, 자기 파일만 git add, 영어 커밋 + 'Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>', push 금지, verify.py 로 판정, 점검 느슨하게 금지).
사용자 문제 (Fusion 스크린샷 ${SP}\\..\\images\\12.png = C:\\Users\\a3162\\AppData\\Local\\Temp\\claude\\c--Users-a3162-Desktop----\\27548596-eef5-4a58-bd39-e92ba44d822c\\images\\12.png, 직접 열어 볼 것): rev3.8 넓은 해치 (fus_hatch_A/B) 와 코 앞부분이 Fusion 에서 매끈한 곡면이 아니라 거친 삼각형 메시로 보이고 일부 투명·찢어짐. 원인 정황: design/cad/out/step 크기 — fus_hatch_A 694 MB, fus_hatch_B 1475 MB, fus_nose_2 115 MB, fus_nose_1 66 MB (rev3.7a 해치는 수 MB 수준). step_lite.py 는 해치를 'B-스플라인 줄이기 무효' 로 판정해 삼각형 단순화(편차 1 mm) 해서 내보냈고, 그게 Fusion 에 그대로 보인 것. 즉 근본 원인은 rev3.8 해치·코 CAD 형상 생성이 부풀어 오른 B-스플라인(또는 삼각형 면 수만 개) 을 만든 것.
원칙: 해치·외피는 동체 OML 곡면 하나를 잘라 만든 깨끗한 NURBS 여야 한다 (parts_fus_shell 의 Oml/NURBS 로프트 방식, rev3.2 이후 동체가 그렇게 만들어짐). 결과는 모두 유효 솔리드, STEP 수 MB 수준.`

phase('Diagnose')
const diag = await agent(`${COMMON}\n\n할 일 (읽기만): parts_fus_hatch.py (rev3.8 a8dfa69 이후), fus_common 해치 함수, parts_fus_shell 의 해치 관련 처리를 읽고, out/step/fus_hatch_A.step · B 와 fus_nose_1/2 의 면 종류·개수 (Plane/BSpline/삼각형 면 수, B-spline 극점 수 최대), 유효성, 어떤 연산 (offset, boolean with mesh, thicken, sewn faces, 메시 커널 fallback 등) 이 면을 부풀렸는지 찾는다. rev3.7a (git e1908bc 의 같은 파일·out/step) 와 비교. 원인과 고칠 방법 (함수·줄 단위) 을 ${SP}\\hatch_diag.md 에. 마지막 답: 원인 요약 + 고칠 방법.`, { label: 'diagnose', phase: 'Diagnose' })

phase('Fix')
const fix = await agent(`${COMMON}\n\n진단:\n${diag}\n\n할 일: 원인을 고쳐 해치 A·B 와 코 조각을 깨끗한 NURBS 솔리드로 만든다 (형상·치수·나사·걸쇠 자리·둘레 턱·열기 궤적 요구는 그대로). 그 다음 cd design/cad && PYTHONIOENCODING=utf-8 python build_all.py --only fuselage (백그라운드로 돌리고 끝까지 기다림), 점검 재실행 (screw_audit --no-png --strict, driver_path_check --no-png --strict, mass_cg --no-png, bond_check, hatch_motion, avionics_access), python tools/verify.py. out/step 의 fus_*.step 크기를 표로 (목표: 해치 각 수 MB, 코 rev3.7a 수준). FAIL 이 생기면 고친다. 고친 파일과 out/ 결과 커밋.\n마지막 답: 원인·고친 것, STEP 크기 전후 표, 면 수, verify RESULT 줄, 커밋.`, { label: 'fix', phase: 'Fix' })

phase('Verify')
const ver = await agent(`${COMMON}\n\n독립 검토 (파일 고치지 말고 design/cad/reviews/rev3_8_hatch_brep_check.md 만): 새 out/step/fus_hatch_A/B·fus_nose_1/2 를 build123d/OCP 로 읽어 면 종류 (삼각형 평면 조각이 수백 개 이상이면 실패), 유효성, 부피·겉넓이가 이전 (부풀었던) 형상과 같은지 (±1 %), 해치·동체 사이 틈·간섭, step_lite.py 를 돌렸을 때 해치가 삼각형 단순화 없이 BREP 로 남는지 (--out 은 ${SP}\\lite_check.step 로), verify 결과. 고친 사람 보고:\n${fix}\n마지막 답: 통과/실패 + 수치.`, { label: 'verify', phase: 'Verify' })

phase('Show')
const show = await agent(`${COMMON}\n\n할 일: (1) cd design/cad && python tools/step_lite.py 로 out/quadplane_assembly_lite.step 다시 만들기 (해치가 BREP 로 남는지 로그 확인) (2) C:\\fusion_tmp\\rev38_lite_v2.step 으로 복사 (3) Fusion MCP (http://127.0.0.1:27182/mcp, 헬퍼 ${SP}\\fmcp.py 와 ${SP}\\fusion_import.py 참고 — featureType 'script' 의 object.script 에 파이썬; 스크립트 끝에 def run(context): pass 를 넣어 'run' 오류 방지) 로 **새 문서 탭** 'rev3.8 quadplane (lite v2)' 을 만들고 STEP 을 가져와 화면 맞춤. Fusion 모델링 작업은 하지 말고 띄우기만. (4) fusion_mcp_read 로 해치 부품 바디의 면 종류를 확인할 수 있으면 확인. 검토 결과:\n${ver}\n마지막 답: 탭 이름, 가져온 부품 수, 해치가 매끈한 BREP 인지.`, { label: 'show-fusion', phase: 'Show' })
return { diag, fix, ver, show }
