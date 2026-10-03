해석 파일 열기 안내 — quadplane_b1800  (날개폭 1800 mm, VTOL 3.3 kg)
좌표: 원점 = 동체 코 끝, x 뒤쪽 +, y 오른쪽 날개 +, z 위 +.  설계 CG x = 584 mm (30% MAC), 손계산 중립점 x = 625.7 mm
질량 파일 합계 3381 g, CG x = 584.1 / z = 44.9 mm (무게예산 추정값, ±20 %)

■ 1. AVL (와류격자법, 안정성·트림)  — 필요한 파일: quadplane_b1800.avl, quadplane_b1800.mass  (+ 선택: quadplane_b1800_fus.dat)
  ① avl.exe 와 위 파일들을 같은 폴더에 둔다. (analysis/tools/avl352.exe)
  ② 명령창(cmd)에서 그 폴더로 이동 후:  avl352.exe < quadplane_b1800_avl_cmd.txt
     → 순항속도 16.7 m/s 수평비행 트림(승강타로 Cm=0) 후 안정미계수(ST) 출력.
  ③ 직접 칠 때:  LOAD quadplane_b1800.avl → MASS quadplane_b1800.mass → MSET 0 → OPER → C1 → V 16.7 → (엔터) → D2 PM 0 → X → ST
  ④ 볼 값: "Neutral point Xnp" (중립점 mm), Cma (음수면 세로 안정), Cnb (양수면 방향 안정), Clb (음수면 가로 안정),
     트림 결과의 Alpha (동체 받음각), elevator (트림 승강타 각, +는 뒷전 아래).
  ⑤ 정안정 여유 SM = (Xnp − CG x) / MAC(245.0 mm).  AVL 은 동체 효과를 빼고 계산하므로
     손계산 동체 보정 ΔFus = 6.6 % MAC 를 AVL 결과에서 빼서 비교할 것.
  ⑥ 동체 모델(BODY)은 기본 꺼짐(주석). 켜려면 .avl 끝의 "#BODY" 블록 각 줄 앞 # 를 지운다 (작은 기체에서 발산할 수 있음).

■ 2. XFLR5 (v6.4x 이상) — 필요한 파일: quadplane_b1800_xflr5.xml, sd7062.dat, naca0010.dat, naca0009.dat
  ① File > Open 으로 sd7062.dat, naca0010.dat 를 연다. (익형 이름이 "SD7062", "NACA 0010", "NACA 0009" 이어야 연결됨)
  ② Modules > XFoil Direct Analysis → Analysis > Batch analysis: Type 1, Re 40,000 ~ 400,000 (간격 20,000), α −6° ~ 14°.
     두 익형 모두. (VLM 점성 항력은 이 폴라에서 보간 — 폴라가 없으면 해석이 멈춤)
  ③ Modules > Wing and Plane Design → Plane > Import Plane from XML file → quadplane_b1800_xflr5.xml
  ④ Analysis > Define an Analysis: Type 2 (고정 양력) 또는 Type 1, 방법 VLM2, "Use plane inertia" 체크, α −4° ~ 12°.
     Cm–α 기울기가 음수, Cm=0 인 α 가 트림 자세. 안정성은 Type 7 (Stability) 로 고유모드 확인.
  ⑤ 수직꼬리는 "Double fin" (붐 위 y=±300 mm) 으로 들어감. 질량은 점질량 + 날개 Volume_Mass 로 들어있음.

■ 3. OpenVSP (3.3x 이상, 검증 3.53.1) — 필요한 파일: quadplane_b1800.vspscript
  ※ OpenVSP 는 한글이 들어간 경로(예: 바탕화면\비행기)에 저장을 못 한다. 스크립트를 C:\vsp 같은 영문 폴더로 복사해서 실행.
  ① vsp.exe 실행 → File > Run Script... → quadplane_b1800.vspscript  (또는 명령창: vspscript.exe -script quadplane_b1800.vspscript)
  ② 주익(SD7062, 중앙+외측), 동체 포드(단면 S0~S11), 붐 2, 수평꼬리, 수직꼬리 2, 프롭 디스크 5개가 만들어지고 quadplane_b1800.vsp3 로 저장.
  ③ 공력 확인(CFD 대용): Analysis > VSPAERO → Geometry Set = All, Panel 또는 VLM, Sref 441000 mm², cref 245.0 mm, bref 1800 mm,
     Xcg 584 mm, Vinf 16.7, Re/cref 는 속도·시위로 계산 (순항 MAC 기준 약 273k). 프롭 디스크는 해석 전 Set 에서 빼는 것이 좋음.
  ④ 단위는 mm. 정밀 CFD(OpenFOAM, SU2 등)로 갈 때는 File > Export > STL 로 표면을 내보낸다.

■ 손계산과 다를 때
  · 이 파일들은 설계도 계산(computeDesign)의 형상을 그대로 옮긴 것이고, 질량은 무게예산 추정값이다. 실기 무게·CG 를 재면 .mass 를 고쳐 다시 계산.
  · 와류격자법(AVL/XFLR5 VLM)은 실속·박리를 못 본다. 실속속도·CLmax 는 XFLR5 폴라(XFOIL)나 비행시험으로 확인.
