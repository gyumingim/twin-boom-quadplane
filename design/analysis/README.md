# analysis 폴더 안내 (공력 검증 · 해석 파일 · 정찰 탑재물)

기준 설계: `../airframe_design.html` 의 `computeDesign()` (2026-10-04 05:59 판, **직사각형 날개 λ=1, 시위 245 mm**, b=1800, VTOL 3.3 kg / 비행기 2.3 kg, CG 584 mm = 30 % MAC).
설계가 바뀌면 아래 "다시 돌리기" 명령으로 숫자를 새로 뽑으세요.

## 1. 먼저 볼 것
| 파일 | 내용 |
|---|---|
| `aero_report.html` | **공력 검증 보고서** (AVL + XFOIL). 안정성·실속·트림·고유모드·조종면·날개폭 비교, "CFD 써도 되나" 설명 |
| `aero_summary.md` | 위 보고서의 한 쪽 요약 + `computeDesign` 공식 수정 제안 |
| `payload_report.html` | **정찰 탑재물 사양** (부품, 코 배치, 배선, 안테나, ArduPilot 설정, 출처) |
| `exporters_test.html` | **해석 파일 만들기 페이지**. 날개폭 넣고 버튼 → AVL / XFLR5 / OpenVSP 파일 다운로드 (오프라인 동작) |

## 2. 폴더·파일 목록
### 공력 해석 (AVL 3.52 + XFOIL 6.99)
- `tools/` — `avl352.exe`, `xfoil699/xfoil.exe`, MIT 설명서(`avl_doc.txt`, `xfoil_doc.txt`), AVL 예제
- `xfoil/` — SD7062, NACA 0009/0010 극곡선(`*.pol`), 좌표 `sd7062.dat`
- `avl/b1800/` (주 해석), `avl/b1800_taper065/` (예전 테이퍼 0.65 비교), `avl/b1200/`, `avl/b2500/`
  - `plane.avl`, `plane.mass`, `geom.json`(computeDesign 스냅샷), `st_*.txt`(안정미계수), `eig_*.eig`(고유모드), `np_*.txt`(중립점 분해), `fs_*/sw_*`(실속용 스팬 하중), `results.json`
- `avl/summary_all.txt` — 4개 경우 숫자 한눈에
- `scripts/` — `dump_geom.js` → `run_avl.py` (+`run_xfoil.py`) → `make_report.py`

### 해석 파일 내보내기
- `exporters.js` — `computeDesign` 결과 → AVL(`.avl`, `.mass`, 명령파일), XFLR5(plane XML), OpenVSP(`.vspscript` → `.vsp3`), 익형 `.dat`, `README_열기안내.txt`
- `design_core.js` / `build_core.js` — 설계 계산 코드 복사본(오프라인용). 설계가 바뀌면 `node build_core.js` 또는 페이지의 "설계 파일 다시 읽기"
- `export_verify.js` — 검증 스크립트. 결과: `export/b1200`, `export/b1800`, `export/b2500` (각각 완성된 `.vsp3` 포함), `export/verify_result.json`

### 정찰 탑재물
- `payload.js` — `payloadFor(G, {tier, companion})`, `noseEffect(computeDesign, inputs)` (살아있는 설계 함수로 다시 계산)
- `payload_spec.json` — 부품 카탈로그, 선택 결과, 코 연장 효과, 날개폭별 결과, 배선, ArduPilot 파라미터
- `payload_report.html` — 한국어 보고서

## 3. 결론 요약 (b = 1800)
- **안정함.** AVL 정안정 여유 22 % MAC (손계산 17 %). 손계산이 중립점을 약 12 mm 앞에 둬서 **안전 쪽**.
- 실속 VTOL 3.3 kg **10.2 m/s** (손계산 9.8) → 천이 끝 속도는 1.3·Vs ≈ **13.2 m/s** 로 잡기.
- 첫 실속은 동체~붐 사이(2y/b≈0.33), 보조익 쪽 여유 있음 → 끝실속 위험 낮음.
- 꼬리 붙임각 0° 그대로 OK (순항 승강타 −0.01°). 조종면 여유 충분 (보조익 ±12° 이면 됨).
- 나선 모드 약한 불안정(2배 시간 11 s) — 비행제어기가 처리, 문제 아님.
- 공식 수정 제안: 동체항 0.526→0.34, 다운워시 ×0.91, 3D CLmax 계수 0.9→0.84(λ=1). 자세한 건 `aero_summary.md`.

## 4. 교차 점검 결과 (이 README 작성 시 확인)
1. **AVL 중립점이 두 곳에서 다르게 나오는 이유**
   `avl/b1800` 결과 638 mm(SM 22.1 %), `export/b1800` 결과 656.7 mm(SM 29.6 %). 형상은 같음. 차이는 두 가지:
   - 내보내기 파일은 동체(BODY)를 **끔** → 동체의 불안정 효과(약 −0.033 MAC ≈ 8 mm)가 빠짐.
   - 내보내기 파일은 수평꼬리와 두 수직꼬리를 같은 `COMPONENT`로 묶어 ∩ 꼬리 모서리를 이어진 것으로 계산 → 수직꼬리가 끝판 역할을 해 꼬리 효율이 올라감(약 +11 mm). `avl/b1800`은 따로 떨어진 면으로 계산(보수적). 같은 파일에서 COMPONENT만 지우면 656.3 → 644.8 mm 로 확인.
   - 둘을 맞추면 실제 중립점은 **약 645~650 mm (SM 25~27 %)**. 손계산 626 mm(17 %)과 `avl/b1800` 638 mm(22 %)는 둘 다 보수적 쪽. 결론(안정함, CG 30 % MAC 유지)은 같음.
2. **탑재물 질량**: AVL 해석(`avl/`, `export/`)의 질량 파일에는 탑재물이 **들어 있지 않음** (VTOL 3381 g, CG 584.1 / 비행기 2300 g, CG 584.0 — 무게예산과 일치).
   - 정찰 탑재물 261.5 g 을 넣어도 배터리 위치로 CG 를 30 % MAC 에 다시 맞추므로 **정안정 여유는 그대로**.
   - 대신 무게가 약 3.6 kg 이 되어, 입력을 3.3 kg 으로 둔 채 달면 실속 속도가 약 10.6 m/s 로 오름(√(3.6/3.3) 배).
   - `payload_report` 권고대로 VTOL 입력을 3.56 kg 으로 올리면 설계가 시위 265 mm 로 커져 실속은 다시 약 10.2 m/s. 이 경우 AVL 을 다시 돌려야 함.
3. `exporters_test.html` 의 "정찰 카메라 150 g" 버튼은 예전 대략값이라 **262 g (payload_report 의 표준 구성)** 으로 고쳤음. 위치는 여전히 배터리 칸으로 근사됨. 실제 짐벌은 코 x≈51 mm 에 있고, 배터리를 옮겨 CG 를 맞춤.
4. 코 연장 기준값: 탑재물 없을 때 보고서는 165 mm(5 mm 단위 재계산), 설계 페이지 자동값은 170 mm. 비교는 같은 방식으로 했으므로 "−100 mm" 결론은 유효.
5. 설계 페이지(`airframe_design.html`)에는 아직 탑재물 항목이 없음. 코 연장 65 mm 를 직접 넣으면 배터리 위치 검사가 빨간색으로 뜸. 설계 페이지에 탑재물 항목을 추가해야 함.

## 5. 해석 파일 쓰는 법 (짧게)
- **AVL**: `export/b1800/` 에서 `tools\avl352.exe` 실행 → `quadplane_b1800_avl_cmd.txt` 순서대로 입력 (LOAD → MASS → OPER → X → ST). 동체를 넣으려면 `.avl` 안 BODY 주석을 풀기 (b=1200 에서는 발산할 수 있음).
- **XFLR5**: 먼저 `sd7062.dat`, `naca0010.dat`(또는 0009) 익형을 불러온 뒤 Plane → Import XML 로 `*_xflr5.xml` 열기. 익형 이름이 같아야 연결됨.
- **OpenVSP 3.5x**: **한글 경로에서는 저장이 실패**하므로 `.vspscript` 를 `C:\vsp` 처럼 영문 폴더에 복사 후 File → Run Script. 이미 만들어진 `.vsp3` 를 바로 열어도 됨. VSPAERO 로 빠른 공력, File → Export → STL 로 CFD(OpenFOAM/SU2) 메시 준비.
- 날개폭을 바꾸려면 `exporters_test.html` 에서 b 입력 → "파일 만들기" → zip 다운로드.

## 6. 다시 돌리기
```
cd analysis/scripts
node dump_geom.js 1800 3.3 2.3 ../avl/b1800/geom.json
python run_avl.py ../avl/b1800
python make_report.py
cd ..
node build_core.js        # 설계 바뀐 뒤 내보내기 코어 갱신
node export_verify.js     # 내보내기 3개 날개폭 검증
```

## 7. CFD 질문에 대한 답
- **된다.** 이 크기 RC 기체의 공력 점검 표준은 AVL(안정·트림·조종) + XFOIL(익형·실속)이고, 여기서 끝냈음.
- 다음 단계는 OpenVSP/VSPAERO (붐·동체 포함 빠른 해석).
- 완전 CFD(OpenFOAM, SU2 — RANS)는 항력(붐·멈춘 프롭·짐벌 돌출) 세부를 볼 때만 의미 있음. 실속 속도는 결국 비행시험으로 확인.
