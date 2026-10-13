# analysis 폴더 안내 (공력 검증 · 해석 파일 · 정찰 탑재물)

기준 설계: `../airframe_design.html` 의 `computeDesign()` (2026-10-11 판, rev3.8): **b 2050, 직사각형 시위 235, 상반각 0°, GV293식 ∩ 꼬리 (핀 안쪽 15° 기울기, LE/TE 후퇴 14°/12°, 수평판 138 × Bfc 617.6, 승강타 2분할·방향타 시위 0.30, NACA 0012), 붐 다리 착륙장치 (Ø18 관) + 유선형 덮개**,
리프트 MN501-S ×4 · 18", VTOL **9.25 kg (rev3.8 계산기 기본)** + 앞뒤 8.9 / 9.4 kg, 비행 CG = `xCGfly` (486 mm).
설계가 바뀌면 아래 "6. 다시 돌리기" 명령으로 숫자를 새로 뽑으세요. 결과 파일(`avl/b*/results.json`)에는 형상 해시가 들어 있고
`python tools/verify.py` 가 지금 computeDesign 과 같은지 확인합니다.

## 1. 먼저 볼 것
| 파일 | 내용 |
|---|---|
| `aero_report.html` | **공력 검증 보고서** (AVL + XFOIL). 안정성·실속·트림·고유모드·조종면·날개폭 비교 |
| `aero_summary.md` | 위 보고서의 한 쪽 요약 + `computeDesign` 공식 수정 제안 |
| `payload_report.html` | 정찰 탑재물 사양 (참고 — 요구사항상 지금은 **탑재물 없음**, DECISIONS 2026-10-04) |
| `exporters_test.html` | 해석 파일 만들기 페이지. 날개폭 넣고 버튼 → AVL / XFLR5 / OpenVSP 파일 다운로드 (오프라인 동작) |

## 2. 폴더·파일 목록
### 공력 해석 (AVL 3.52 + XFOIL 6.99)
- `tools/` — `avl352.exe`, `xfoil699/xfoil.exe`, MIT 설명서
- `xfoil/` — SD7062 (Re 60k~400k), NACA 0009 (60k~250k), NACA 0010 (100k~250k), **NACA 0012 (100k~250k, 2026-10-08 추가 — rev3 꼬리)** 극곡선(`*.pol`), `polars.json`
  - 2026-10-04 재실행. NACA 고받음각 일부 구간은 XFOIL 이 수렴하지 않아 90 s 에서 끊고 그때까지의 점만 씀(`run_xfoil.py`). 꼬리 대칭익의 음의 CL 쪽 항력 최소점이 치우쳐 보이는 것은 이 때문(꼬리 항력 영향 작음).
- `avl/` — 현재 형상 해석 (2026-10-12, **rev3.8 GV293 꼬리**, 9.25 kg. 이전 꼬리 결과 요약 = `avl/ref_rev3.6.json`, git 0ffb9e0)
  | 폴더 | 입력 | 메모 |
  |---|---|---|
  | `b2050` | b 2050, VTOL 9.25 kg | **주 해석**. CG = xCGfly 486, `leg_range.json` = 붐 다리 항력 비행거리 what-if (8.9 / 9.25 / 9.4 kg) |
  | `b2050_m8.9`, `b2050_m9.4` | b 2050, 8.9 / 9.4 kg | 같은 형상, 무게만 다름 (m9.4 는 보조익 시작 y 가 달라 형상 해시가 다름 — verify 비교 대상 아님) |
  | `b1500`, `b1800`, `b2200` | 9.25 kg (computeDesign 기본) | 날개폭 비교 + verify 형상 해시용 (보조익 시작 y 가 무게에 따라 바뀌어 기본 무게로 돌려야 해시가 맞음) |
  | `b1800_m5.5` | 옛 MN501-S 16" 형상 | **낡음** (2026-10-04, 시위 235·옛 꼬리) |
  - 각 폴더: `plane.avl`, `plane.mass`, `geom.json`(computeDesign 스냅샷), `st_*.txt`, `eig_*.eig`, `np_*.txt`, `fs_*/sw_*`, `results.json`
  - `archive_2026-10-04_c245_dih2_m3.3/` — 옛 형상(시위 245, 상반각 2°, 3.3 kg) 결과. **근거로 쓰지 말 것.**
  - `b1800_dih*`, `b1800_wo*`, `b1800_m5.15` — 이전 워크플로의 변형 해석. 리프트 M5015·15" 형상(붐 간격 d 470) 기준이라 **낡음**. 감사 문서가 참조하고 있어 그대로 둠.
- `scripts/` — `load_design.js`·`dump_geom.js` → `run_avl.py` (+`run_xfoil.py`) → `leg_range.js` → `make_report.py`

### 해석 파일 내보내기
- `exporters.js` — `computeDesign` 결과 → AVL(`.avl`, `.mass`, 명령파일), XFLR5(plane XML), OpenVSP(`.vspscript`), 익형 `.dat`
- `design_core.js` / `build_core.js` — 설계 계산 코드 복사본(오프라인용). 설계가 바뀌면 `node build_core.js`
- `export_verify.js` — 검증 스크립트. 결과: `export/b1200`, `export/b1800`, `export/b2500`, `export/verify_result.json` (2026-10-04 재생성)
  - **`.vsp3`·`_vsp_log.txt` 는 옛 형상 그대로**: OpenVSP(`VSPSCRIPT` 환경변수)가 이 PC 에 없어 다시 만들지 못함. `.vspscript` 는 새 형상이므로 OpenVSP 에서 다시 실행할 것.

### 정찰 탑재물 (참고, 지금은 쓰지 않음)
- `payload.js`, `payload_spec.json`, `payload_report.html`

## 3. 결론 요약 (b = 2050, AVL 2026-10-12, rev3.8 GV293 꼬리, 9.25 kg) — 자세한 수치·이전 꼬리 비교는 `aero_summary.md`
- **세로 안정.** xCGfly 486 (30.2 % MAC) 에서 AVL 정안정 여유 **27.9 %** (꼬리효율 0.9 보정 24.4 %, 손계산 20.5 %), 중립점 AVL 552 mm. Cm_α −1.52 /rad. 목표 15~25 % 의 위쪽 끝(안정 쪽).
- 실속 8.9 / 9.25 / 9.4 kg = **15.70 / 16.00 / 16.12 m/s** (요구 ≤ 약 15.5, verify 허용 17.1 안). 첫 실속은 붐 안쪽 (2y/b 0.20).
- 순항 22.3 m/s 승강타 −1.3° (꼬리 0° OK), 실속 트림 최악 −8.8° → ±20° 중 11.2° 여유. 승강타 효율 −6 %, 방향타 효율 +1 % (이전 꼬리 대비).
- **가로·방향**: Cn_β 0.087 /rad (이전 0.080), 방향타→옆놀이 Cl_δr 0.00004 /° (Cn_δr 의 3 %, 무시할 만함). **Cl_β ≈ 0 (−0.0006, 이전 −0.0096)** — 핀 안쪽 기울기가 상반각 효과를 지움. 나선 2배 시간 최소 약 4.0 s (기준 4 s 경계, b1800 WARN). 더치롤 ζ 0.15.
- 다리 항력: computeDesign 이 부분별 CD 를 반영 (f 0.0088 m² = CAD 중간 추정), 계산기 비행거리 9.25 kg 47.1 km.

## 4. 교차 점검 메모
1. 내보내기(`export/`) AVL 은 동체를 끄고 ∩ 꼬리를 한 COMPONENT 로 묶어 중립점이 `avl/` 보다 뒤에 나옴(보수적인 쪽은 `avl/`).
2. AVL 질량 파일은 computeDesign 무게예산 항목을 위치별로 나눈 뒤 입력 무게로 비례 확대, 배터리로 CG 를 xCGfly 에 맞춘 것. b1500·b1800 은 9.25 kg 이 그 폭의 무게예산보다 커서 verify 에 WARN (비교용이라 그대로).
3. 탑재물 없음(요구사항). `payload_*` 는 참고 자료.
4. 내보내기 AVL/VSP 는 rev3.8 기운 핀(뿌리 y 붐, 끝 y Bfc/2, VSP X 회전 90+15°)을 넣음. XFLR5 XML 은 핀을 수직으로 넣으므로 기울기는 손으로. 내보내기 모델은 동체를 끄고 꼬리를 한 COMPONENT 로 묶어 Cl_β 가 양수로 나옴(`avl/` 과 다름 — 판정은 `avl/`).

## 5. 해석 파일 쓰는 법 (짧게)
- **AVL**: `export/b1800/` 에서 `tools\avl352.exe` 실행 → `quadplane_b1800_avl_cmd.txt` 순서대로 입력 (LOAD → MASS → OPER → X → ST).
- **XFLR5**: `sd7062.dat`, `naca0010.dat`(또는 0009) 익형을 먼저 불러온 뒤 Plane → Import XML 로 `*_xflr5.xml` 열기.
- **OpenVSP 3.5x**: 한글 경로에서는 저장이 실패하므로 `.vspscript` 를 `C:\vsp` 같은 영문 폴더에 복사 후 File → Run Script.

## 6. 다시 돌리기
```
cd design/analysis/scripts
python run_xfoil.py N0012                             # 꼬리 익형만 (전부는 인자 없이, 약 3분)
node dump_geom.js 2050 9.25 9.25 ../avl/b2050/geom.json      # mPlane = mVtol 로 넣어야 'plane' 경우를 안 만듦
node dump_geom.js 2050 8.9 8.9 ../avl/b2050_m8.9/geom.json
node dump_geom.js 2050 9.4 9.4 ../avl/b2050_m9.4/geom.json
node dump_geom.js 1500 9.25 9.25 ../avl/b1500/geom.json   # 1800, 2200 도 같은 무게 (계산기 기본 → verify 해시 일치)
PYTHONUTF8=1 python run_avl.py ../avl/b2050 ../avl/b2050_m8.9 ../avl/b2050_m9.4 ../avl/b1500 ../avl/b1800 ../avl/b2200   # 약 3분
MASSES=8.9,9.25,9.4 node leg_range.js 2050 ../avl/b2050/leg_range.json old_gear=0.00342 bare_mid=0.02160 fair_low=0.00636 fair_mid=0.00882 fair_high=0.01230   # f 값 = results.json legs (f_mid, f_fair_*)
PYTHONUTF8=1 python make_report.py
cd ..
node build_core.js
node export_verify.js 1200 1800 2050 2500 > export/verify_result.json
```

## 7. CFD 질문에 대한 답
- 이 크기 RC 기체의 공력 점검 표준은 AVL(안정·트림·조종) + XFOIL(익형·실속)이고, 여기서 끝냈음.
- 다음 단계는 OpenVSP/VSPAERO (붐·동체 포함 빠른 해석). 완전 CFD(OpenFOAM, SU2)는 항력 세부를 볼 때만 의미 있음. 실속 속도는 결국 비행시험으로 확인.
