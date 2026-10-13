# 방식 감사 v2 — 도구 수준 개선 구현 기록 (2026-10-04)

대상: 감사 v2에서 확인한 항목 중 도구로 고칠 수 있는 것(`safe_tool_fix: true`).
고친 파일은 `tools/verify.py`, `tools/hooks/*.py`, 그리고 `tools/` 아래 새 스크립트·데이터뿐이다. 설계 파일(`design/cad/`, `airframe_design.html`, `modules/`, `build_guide.html`, `analysis/`)은 다른 워크플로가 작업 중이라 읽기만 했다. 커밋은 하지 않았다.

한 줄 요약: 예전 verify.py는 무게 초과, CAD 재료·조각 오류, 낡은 AVL을 모두 통과시켰다. 이제는 이것들을 FAIL이나 STALE로 잡는다. Stop 훅은 기준선(이미 알려진 FAIL)에 없는 **새 FAIL**만 막는다. guard 훅의 cp949 우회도 막았다.

---

## 1. 바뀐 것 한눈에

| 감사 ID | 문제 | 한 일 (파일) | 결과 |
|---|---|---|---|
| sizing N6, process P10/P11/N3 | 무게가 닫히지 않아도 PASS | `verify.py` [2] **무게 닫힘 게이트**: b=1800에서 입력 mVtol이 1.10 × 무게예산 추정보다 작으면 FAIL. 스모크 출력에 T/W, 호버 스로틀, 닫힘 무게(`autoMass`)와 그 무게에서의 T/W 추가 | **FAIL**: 입력 4.4 < 5.66 kg. 닫힘 무게 6.7 kg, 그때 T/W 1.94 (WARN) |
| sizing N6 | CAD 출력물과 계산기 출력물이 다름 | [3] `printed_if_all_PLA` 대 computeDesign `mPrinted`, 허용 ±15 % | **FAIL** +35~38 %. 계산기 값이 1711→1679 g으로 움직이는 중 |
| sizing N6, structure N1, process N3 | CAD 무게 기준이 3.3 kg | [3] `mass_cg.design_mVtol_g`가 4400이 아니면 STALE. `geom_*.json inputs.mVtol`이 계산기 기본값과 다르면 FAIL | geom_1800·geom_2000 **FAIL**, mass_cg 기준 **STALE** |
| cad N4, agents N7 | STALE 결과를 PASS로 셈, 일부만 실행한 결과 | 새 상태 **STALE**(PASS로 세지 않음, `--strict`이면 FAIL). 결과에 argv가 없으면 "부분 실행 여부 모름" 표시. 도구마다 나사 수가 다르면 WARN. 길이 `unknown`이나 허용 외 길이는 FAIL | screw_audit 88 / driver_path 94 / mass_cg 94 → WARN. unknown 6 → **FAIL** |
| printing N7 | manifest의 비PLA 재료 | [3] manifest `material≠PLA`이면 FAIL (`_`로 시작하는 이름은 제외) | **FAIL**: fus_shell 6개가 LW |
| printing P5/N2 | 날개를 돌려 배치(rz 32.5~40°) | [3] STL을 −rz만큼 되돌려 rz=0일 때 크기를 계산. 돌려야만 들어가면 FAIL, 돌리지 않아도 들어가면 WARN. 높이 > 238이면 WARN. `bbox_print`가 240을 넘으면 `fits_bed` 플래그와 관계없이 FAIL | wing_OR1/OR3/OL1/OL3 **WARN**("rz=0으로도 235×33 들어감"). ail_R2/L2 높이 238.6 WARN |
| cad N2 | fus_shell_centre가 12×12×5 조각 | [3] 조각 의심 판정: 부피 < 1000 mm³, 최대 치수 < 15 mm, 또는 x 크기가 meta.x_range의 절반보다 작음. 골든 스냅숏 비교 틀(`snapshot_golden.py`) | **FAIL**: fus_shell_centre |
| cad N1, process P2/N2 | 서로 다른 설계값 시점의 파트가 섞임 | [3] 파트 time < geom 생성 시각, 모듈 소스 mtime > 파트 time이면 STALE. geom이 airframe_design.html보다 오래되면 STALE. `rev_freeze.py`(리비전 입력 해시 고정 → 바뀌면 FAIL) | 20/51개 + 17개 **STALE** |
| cad N10 | 고아·시험 파일 | [3] manifest에도 modifiers에도 없는 STL, `_selftest` 항목 → WARN | `_selftest_block` WARN. 고아 STL 0개(mod100은 meta.modifiers에 있음) |
| printing N8 | print_list.html이 낡음 | [3] manifest보다 오래되면 STALE. 허용 외 M3×N 문구는 [5]에서 검사 | **STALE** (15:54 대 20:50) |
| aero P5, aero N6 | AVL 형상과 문서 신선도를 자동으로 점검하지 않음 | 새 [4] aero 단계: `hash.shape`를 cad/geom과 **지금 computeDesign** 양쪽과 비교, m 대 m_budget 10 %, 나선 배가 시간 ≥ 4 s, 실속 ≤ 10×1.1 m/s, README·aero_summary·aero_report·export의 mtime | 처음 실행 때는 해시 일치(PASS). **21:03에 airframe_design.html이 바뀐 직후 b1500/1800/2200 세 개가 STALE로 바뀜** (실제로 잡아냄). 무게 +17 % WARN, 실속 11.9 m/s WARN, 문서 6개 STALE |
| vtol V-10 | 파라미터 이름·모듈 상수 일치를 점검하지 않음 | `check_params.py`: ArduPlane **4.7.1** 이름 5722개를 `tools/data/`에 저장하고 대조. `check_consistency.py`: 리프트 모터 KV·셀·추력, 무게 기준 5곳을 대조 | 파라미터: 모르는 이름 0개(옛 이름 안내 12개는 제외). **KV 220/220/160 불일치 WARN**. 무게 기준 3.3 kg 3곳 WARN. CR의 MN501-S 교체 대기는 INFO |
| structure S12/N9, cad N8, agents A2 | 낡은 문구(CA/에폭시, M4 나일론, LW-PLA, 시위 245, M3×10/16/25/35) | `check_stale_text.py`. 부정 문맥("없이·금지·옛" 등)은 제외 | 82곳 WARN(접착 26, LW-PLA 19, 3.3 kg 10, M4 나일론 8, 허용 외 나사 14, 245 3, …). 고치는 일은 각 소유자 몫 |
| process N1 | 기준 문서가 git에 없음 | [6] `git ls-files`로 REQUIREMENTS/DECISIONS/CHANGE_REQUESTS/REV2_REQUIREMENTS 등이 추적되는지 확인. REQUIREMENTS가 HEAD와 다르면 WARN | 처음 실행: **FAIL**. 그 사이 다른 세션이 커밋(857260f, e712ac1)해서 지금은 PASS |
| process N4/N5/N9, agents N9 | 미커밋 변경, PROGRESS가 낡음 | [6] 영역(소유 경로)별 미커밋 개수와 가장 오래된 변경. PROGRESS.md가 마지막 커밋보다 오래됐거나 "훅 승인 대기" 같은 낡은 문구가 있으면 WARN. locks와 작업 중 표는 INFO | 미커밋 758개 WARN(공력 499, CAD 220…). PROGRESS 훅 문구 WARN |
| process N6 | CR 형식 | [6] `ID … 상태` 표가 없으면 WARN | WARN |
| process N10 | 리비전 태그 없음 | [6] INFO | 0개 |
| agents N3 | 하네스가 자기 파일을 보호하지 않음 | [6] verify.py, hooks, design/cad/tools, settings.json, limits.json이 HEAD와 다르면 WARN (차단 대신 표시. 이유는 4장) | 이번 변경이 WARN으로 보임(의도한 동작) |
| cad-1, cad N11, printing N4 | 도구 버전 고정 없음 | `tools/toolchain.json`, `tools/requirements-cad.txt`. [6]에서 설치 버전과 비교 | build123d 0.11.1, OCP 7.9.3.1.1, node 24 → PASS |
| agents N1 | guard가 cp949 stdin이면 열림 | `guard_edit.py` 재작성: stdin을 **바이트로 읽어 UTF-8로 해석**. 해석에 실패하면 막음(fail-closed). `file_path`가 없는 Edit도 막음. 경로는 normcase와 슬래시 방향을 맞춰 비교. 상대 경로는 cwd 기준. 메시지는 UTF-8 | 옛 guard: `PYTHONIOENCODING=cp949`에서 REQUIREMENTS 편집이 **exit 0(통과)**. 새 guard: **exit 2**. 아래 3장 |
| agents N1, A6 | 훅·verify 변형 시험 없음 | `tools/hooks/test_hooks.py`(guard 20건, stop, session, 실행 시간). `tools/test_verify.py`(241 mm·LW·조각·대각 전용·회전·M3×10·나사 수 불일치를 넣어 FAIL/WARN이 나는지 확인). test_hooks는 verify [6]에서 매번 실행 | 둘 다 PASS. guard 최대 0.07~0.57 s (< 5 s) |
| process N8, cad N9 | Stop 훅이 `--no-cad`만 실행 | `stop_check.py`: `verify.py --new-only` 전체 실행(CAD는 JSON만 읽어 빠름). **기준선에 없거나 수치(metric)가 나빠진 FAIL만** 한 번 막음. 100 s 넘으면 막지 않음 | 기준선과 같으면 exit 0. 작업 중 CAD/계산기 값이 바뀌어 비율이 35→38 %가 되자 exit 2로 막음(확인함) |
| agents A6 | 한계값이 하드코딩·중복 | `tools/limits.json` 한 곳에 출처와 함께 모음(240, 238, 8/12/20, 1400~1600 g, 1.10, ±15 %, 공력 기준) | verify가 이 파일을 읽음 |
| agents A1, process P9 | 잠금·작업 중 표를 쓰지 않음 | `tools/lock.py claim/release/list`(design/locks/*.lock, 겹침 검사, PROGRESS용 표 출력). guard가 이 잠금을 읽음(임시 루트에서 시험함) | 지금 잠금 0개 → verify INFO |
| agents N5, process N4 | 중단 대비 체크포인트 없음 | `tools/checkpoint.py status`(영역별 미커밋, 잠금, 낡은 결과, 재개 요령)와 `save "msg" 경로…`(경로를 지정한 WIP 커밋, `-A`/`.` 거부, `--dry-run`). SessionStart 훅이 미커밋 개수·PROGRESS 신선도·잠금을 알려 주고 checkpoint를 안내 | status 동작 확인. save는 실행하지 않음(커밋 금지) |
| printing P14 | 오버행 검사 없음 | `tools/overhang_check.py`(STL 법선 기준 45°, 베드 면 제외, 추정). verify [3]에서 상위 4개를 INFO로 표시 | 27개 파트 > 500 mm². 구멍 천장 등이 들어간 근사값 |
| cad-10 | 슬라이서 검사 없음 | `tools/slice_check.py`: 슬라이서 찾기, 2.9.x 고정 확인, CLI 슬라이스(무게·시간), manifest와 비교 | 이 PC에는 슬라이서가 없어 SKIP(exit 3). **설치는 사용자에게 요청** |

부가 변경
- verify.py는 `sys.dont_write_bytecode`를 켜서 tools/와 analysis/scripts에 `__pycache__`를 만들지 않는다. 쓰는 것은 임시 폴더와, 사용자가 `--json-out`으로 지정한 경로뿐이다.
- 새 플래그: `--strict`(STALE을 FAIL로 셈), `--new-only`, `--baseline`, `--json-out`. 숨은 플래그 `--cad-out`은 변형 시험용이다. 기존 `--no-cad`, `--only`는 그대로 쓸 수 있다(`--only` 선택지에 aero, consist, process 추가).
- `tools/verify_baseline.json`(알려진 FAIL·STALE 19개)과 `tools/verify_baseline.py save/show`.

## 2. verify 출력: 전 / 후

### 전 (`python tools/verify.py --no-cad`, 20:5x)
```
[2] computeDesign 스모크 테스트
  [WARN ] b=1800 — 시위 235 mm, AR 7.66, xCG 571, 추정 5.148 kg, 빨간 점검 3/66 → …
PASS 9  FAIL 0  WARN 3  SKIP 0
RESULT: PASS
```
### 전 (`python tools/verify.py`, 전체, 1.7 s)
```
  [FAIL ] screw_audit — 나사 88개, 위반 6, 경고 42 (STALE: manifest 보다 오래됨)
  [FAIL ] driver_path_check — 나사 94개, 막힘 21, 기록오류 0, 머리돌출 8
  [FAIL ] mass_cg — 총 5234.2 g, 출력물 2097 g (목표 1400~1600); CG 범위 안 = False …; PLA 아닌 재료 {'LW': 200.6}
  [PASS ] manifest fits_bed (240 mm) — 52개 파트
PASS 10  FAIL 3  WARN 3  SKIP 0
RESULT: FAIL
```
(fus_shell_centre 조각, LW 재료 6개, 날개 회전 배치, geom 3.3 kg, AVL·문서 신선도, 낡은 문구, cp949 guard 우회는 하나도 보이지 않았다.)

### 후 (`python tools/verify.py --no-cad`, 3.4 s)
```
PASS 18  FAIL 1  WARN 15  STALE 4  SKIP 0
RESULT: FAIL  (새 FAIL 0, 기준선에 있는 FAIL 1)
  FAIL design/무게 닫힘 b=1800 (여유 10 %)  [기준선]
```
`--no-cad`가 PASS에서 FAIL로 바뀐 것은 의도한 결과다. 무게 미닫힘은 요구사항 위반이기 때문이다. Stop 훅은 `--new-only`를 쓰므로 이 FAIL이 있어도 막지 않는다.

### 후 (`python tools/verify.py`, 전체, 3.4~5.5 s)
```
[2] computeDesign 스모크 테스트 (b = 1500 / 1800 / 2200)
  [WARN ] b=1500 — 시위 235 mm, AR 6.38, xCG 471, 입력 4.4 kg / 추정 4.441 kg, T/W 1.30, 호버 스로틀 77 %, 닫힘 무게 5.3 kg (T/W 1.08, 호버 93 %), 출력물 1371 g, 빨간 점검 6/66 → 날개 큐브하중 WCL, 푸셔 프롭 크기, 입력 VTOL 무게 / 무게예산 추정, 리프트 추력/무게 (T-MOTOR MN501-S KV360)
  [WARN ] b=1800 — 시위 235 mm, AR 7.66, xCG 576, 입력 4.4 kg / 추정 4.95 kg, T/W 2.68, 호버 스로틀 37 %, 닫힘 무게 6.3 kg (T/W 1.87, 호버 53 %), 출력물 1698 g, 빨간 점검 2/67 → 푸셔 프롭 크기, 입력 VTOL 무게 / 무게예산 추정
  [WARN ] b=2200 — 시위 235 mm, AR 9.36, xCG 791, 입력 4.4 kg / 추정 5.991 kg, T/W 3.61, 호버 스로틀 28 %, 닫힘 무게 8.05 kg (T/W 1.97, 호버 51 %), 출력물 2300 g, 빨간 점검 2/66 → 입력 VTOL 무게 / 무게예산 추정, 구조 무게 추정 / VTOL 무게
  [FAIL ] 무게 닫힘 b=1800 (여유 10 %) — 입력 4.4 kg vs 필요 1.10 × 추정 4.950 = 5.45 kg → 닫힘 무게 6.3 kg, 그때 T/W 1.87 (< 2.0) | 초과 24 % — 무게 목표·셀 수는 사용자 결정(CHANGE_REQUESTS)
  [WARN ] 닫힘 무게에서 T/W b=1800 — T/W 1.87 < 2.0 (REQUIREMENTS 리프트 추력/무게 ≥ 2.0)

[3] CAD 점검 결과 읽기 (design/cad/out, 도구는 다시 돌리지 않음)
  [INFO ] manifest.json — 수정 2026-10-04 20:50
  [FAIL ] screw_audit — 나사 88개, 위반 6, 경고 42, 실행 인자 기록 없음(부분 실행 여부 모름) (STALE: manifest 10-04 20:50 보다 오래됨 10-04 20:38)
  [FAIL ] 나사 길이 기록 (8/12/20 만) — 길이 미기록(unknown) 6개 — HwLog.add(..., screw_len=8|12|20) 필요 (STALE: manifest 10-04 20:50 보다 오래됨 10-04 20:38)
  [FAIL ] driver_path_check — 나사 94개, 막힘 21, 기록오류 0, 머리돌출 8, 실행 인자 기록 없음(부분 실행 여부 모름) (STALE: manifest 10-04 20:50 보다 오래됨 10-04 20:44)
  [FAIL ] mass_cg — 총 5234.2 g, 출력물 2097 g (목표 1400~1600); CG 범위 안 = False, 여유 {'to_fwd': -12.1, 'to_aft': 45.0}; PLA 아닌 재료 {'LW': 200.6} (요구사항: 전부 일반 PLA), 실행 인자 기록 없음(부분 실행 여부 모름) (STALE: manifest 10-04 20:50 보다 오래됨 10-04 20:44)
  [STALE] mass_cg 무게 기준 — mass_cg 가 design_mVtol 3300 g 기준 — computeDesign/REQUIREMENTS 4400 g 과 다름 (geom 입력이 옛 값, 차이 1934.2 g 은 옛 기준 대비)
  [FAIL ] CAD 출력물(PLA 환산) 대 computeDesign (±15 %) — CAD 2311 g vs 계산기 1698 g → +36 % (STALE: manifest 10-04 20:50 보다 오래됨 10-04 20:44)
  [WARN ] 도구 사이 나사 수 일치 — screw_audit 88, driver_path_check 94, mass_cg(기록) 94 — 한 도구가 부분 실행(--only)이거나 다른 시점의 manifest 를 읽었을 수 있음
  [FAIL ] geom_1800.json 입력 무게 — inputs.mVtol 3.3 kg ≠ computeDesign/REQUIREMENTS 4.4 kg — CAD 스파·노드 치수가 옛 무게 기준 (geom.py DEFAULT_INPUTS, 통합 담당)
  [STALE] geom_1800.json 신선도 — 생성 10-04 20:09 < airframe_design.html 수정 10-04 21:03 — computeDesign 이 바뀐 뒤 다시 만들지 않음
  [FAIL ] geom_2000.json 입력 무게 — inputs.mVtol 3.3 kg ≠ computeDesign/REQUIREMENTS 4.4 kg — CAD 스파·노드 치수가 옛 무게 기준 (geom.py DEFAULT_INPUTS, 통합 담당)
  [STALE] geom_2000.json 신선도 — 생성 10-04 07:51 < airframe_design.html 수정 10-04 21:03 — computeDesign 이 바뀐 뒤 다시 만들지 않음
  [INFO ] 리비전 입력 고정 (rev_freeze) — 고정 기록 없음 — 리비전 시작 때 python tools/rev_freeze.py save
  [PASS ] manifest fits_bed (240 mm) — 52개 파트
  [FAIL ] manifest 재료 = 일반 PLA — 6개: fus_shell_s3(LW), fus_shell_s0(LW), fus_shell_s1(LW), fus_shell_s2(LW), fus_shell_centre(LW), fus_shell_tail(LW)
  [WARN ] 베드 배치 회전 rz≠0 — wing_OR1 rz 32.5° (rz=0 으로도 235×33 들어감); wing_OR3 rz 40° (rz=0 으로도 235×34 들어감); wing_OL1 rz 35° (rz=0 으로도 235×33 들어감); wing_OL3 rz 40° (rz=0 으로도 235×34 들어감) — parts_wing best_rz 가 rz=0 에서 들어가면 0 을 쓰도록(날개 담당)
  [WARN ] 출력 높이 여유 (≤ 238 mm) — ail_R2 238.6, ail_L2 238.6
  [FAIL ] 조각 의심 (부피·크기·x_range) — fus_shell_centre (부피 418 mm³, 최대 치수 12.0 mm, x 크기 12.0 < meta.x_range 479~716 의 절반)
  [INFO ] 골든 스냅숏 (부피·크기) — 기준 없음 — 리비전 끝에 python tools/snapshot_golden.py save
  [STALE] manifest 설계값 시점 섞임 — geom_1800.json(10-04 20:09) 보다 오래된 파트 20/51개; 모듈 소스가 더 새로운 파트 17개 (tail_stab_L, tail_stab_C, tail_stab_R, tail_elev_L) — 해시(geom_sha·src_sha) 도입 전까지 시각으로 판정
  [WARN ] 고아·시험 파일 (out/stl) — 시험 항목 _selftest_block — 정리는 rev2 종료 때
  [INFO ] 오버행 45° 면적 (추정) — wing_OR2 5964 mm², wing_OL2 5964 mm², node_block_R 4451 mm², node_block_L 4451 mm² … (500 mm² 넘는 파트 27개, 내부 구멍 천장 포함 근사 — 슬라이서 미리보기로 확인)
  [STALE] print_list.html 신선도 — 수정 10-04 15:54 vs manifest 10-04 20:50

[4] 공력 결과 (design/analysis/avl, 읽기만)
  [STALE] b1500 형상 해시 — AVL b4cde43dec70 ≠ computeDesign 961c186f5722 — 형상이 바뀐 뒤 AVL 을 다시 돌리지 않음
  [PASS ] b1500 해석 무게 대 무게예산 — AVL m 4.4 kg vs 예산 추정 4.679 kg (+6 %)
  [PASS ] b1500 나선 모드 — 발산, 배가 시간 최소 4.2 s (plane_slow) 기준 ≥ 4 s
  [WARN ] b1500 실속 (VTOL 무게) — AVL 13.0 m/s vs 요구 약 10 m/s (허용 11.0)
  [STALE] b1800 형상 해시 — AVL f5b8ced1b3f4 ≠ computeDesign ec1a65162828 — 형상이 바뀐 뒤 AVL 을 다시 돌리지 않음
  [WARN ] b1800 해석 무게 대 무게예산 — AVL m 4.4 kg vs 예산 추정 5.144 kg (+17 %) — 닫힘 무게로 다시 해석 필요
  [PASS ] b1800 나선 모드 — 발산, 배가 시간 최소 4.3 s (plane_slow) 기준 ≥ 4 s
  [WARN ] b1800 실속 (VTOL 무게) — AVL 11.9 m/s vs 요구 약 10 m/s (허용 11.0)
  [STALE] b2200 형상 해시 — AVL dbf53676051d ≠ computeDesign c946c15da71b — 형상이 바뀐 뒤 AVL 을 다시 돌리지 않음
  [WARN ] b2200 해석 무게 대 무게예산 — AVL m 4.4 kg vs 예산 추정 5.961 kg (+35 %) — 닫힘 무게로 다시 해석 필요
  [PASS ] b2200 나선 모드 — 발산, 배가 시간 최소 4.4 s (plane_slow) 기준 ≥ 4 s
  [PASS ] b2200 실속 (VTOL 무게) — AVL 10.8 m/s vs 요구 약 10 m/s (허용 11.0)
  [STALE] 공력 문서·export 신선도 — results.json(10-04 20:37) 보다 오래됨: README.md 10-04 06:27, aero_summary.md 10-04 06:24, aero_report.html 10-04 06:24, export/b1200/quadplane_b1200_vsp_log.txt 10-04 06:06, export/b1800/quadplane_b1800_vsp_log.txt  …

[5] 파일 사이 일치·낡은 문구·파라미터 이름
  [WARN ] 리프트 모터 상수 (html·flight·wiring) — kv: modules/flight.js=220, modules/wiring.js=160
  [INFO ] 대기 중 변경 요청: 리프트 모터 — CHANGE_REQUESTS 가 'T-MOTOR MN501-S 360KV × 4' 로 바꾸자고 함 — 코드는 아직 MakeFlyEasy M5015 (MFE 5015S) (다음 리비전에서 반영)
  [WARN ] 무게 기준 (REQUIREMENTS·계산기·geom·AVL·mass_cg) — 기준 4.4 kg 과 다름: cad/geom_1800.json inputs.mVtol 3.3, cad/geom_2000.json inputs.mVtol 3.3, cad/out/mass_cg design_mVtol_g 3.3
  [WARN ] 낡은 문구 (LW-PLA·접착·M4·245·허용 외 나사) — 82곳 — 접착 26; LW-PLA 19; 3.3 kg 10; M4 나일론 8; M3×10 (허용 8/12/20 외) 5; M3×25 (허용 8/12/20 외) 4; M3×16 (허용 8/12/20 외) 3; 시위 245 3; M3×35 (허용 8/12/20 외) 2; 외피(0.8–1.2) 1; 상반각 2° 1 | 파일: build_guide.ht …
  [PASS ] ArduPilot 파라미터 이름 (4.7.1) — 모두 목록에 있음 (설명 문맥 12개 제외)

[6] 진행·하네스 (git, PROGRESS, CR, 도구 버전, 훅)
  [PASS ] 기준 문서 git 추적 — 8개 추적
  [WARN ] 커밋 안 된 변경 — 743개 (공력 499, CAD 205, 하네스 21, 설명서 모듈 10, 조사 5, 루트 1, 계산기 1, 설명서 1), 가장 오래된 미커밋 변경 10-04 16:15 — 워크플로 단계마다 자기 경로만 커밋 (tools/checkpoint.py status)
  [WARN ] 하네스 파일 변경 (HEAD 대비) — 검토·커밋 전 변경: tools/hooks/guard_edit.py, tools/hooks/session_start.py, tools/hooks/stop_check.py, tools/hooks/test_hooks.py, tools/limits.json, tools/verify.py — 점검 도구를 고쳐 통과시키는 일을 막기 위해 표시
  [WARN ] PROGRESS.md 신선도 — '훅 승인 대기' 문구가 있으나 훅은 이미 설치됨
  [INFO ] 작업 중 표시 (locks · PROGRESS 표) — design/locks/*.lock 0개, PROGRESS '지금 작업 중' 표 2줄 — 잠금 없이 작업 중 (tools/lock.py claim 권장)
  [INFO ] 리비전 태그 — 0개 — 리비전 끝에 태그(cad-rev2 등)
  [WARN ] CHANGE_REQUESTS 형식 — ID·상태·영향·반영 리비전 칸이 있는 표가 없음 (통합 담당)
  [INFO ] REQUIREMENTS [확인 필요] — 0개
  [PASS ] 도구 버전 고정 (tools/toolchain.json) — build123d·OCP·node 가 고정 버전과 같음
  [PASS ] 훅 자체 시험 (guard·stop·session) — hooks test: PASS (0 실패, guard 최대 0.07 s)

============================================================
PASS 19  FAIL 10  WARN 19  STALE 9  SKIP 0  (3.4 s)
STALE 9개 = 입력보다 오래된 결과. 근거로 쓰지 말고 담당이 다시 돌릴 것 (--strict 면 FAIL)
RESULT: FAIL  (새 FAIL 0, 기준선에 있는 FAIL 10)
  FAIL design/무게 닫힘 b=1800 (여유 10 %)  [기준선]
  FAIL cad/screw_audit  [기준선]
  FAIL cad/나사 길이 기록 (8/12/20 만)  [기준선]
  FAIL cad/driver_path_check  [기준선]
  FAIL cad/mass_cg  [기준선]
  FAIL cad/CAD 출력물(PLA 환산) 대 computeDesign (±15 %)  [기준선]
  FAIL cad/geom_1800.json 입력 무게  [기준선]
  FAIL cad/geom_2000.json 입력 무게  [기준선]
  FAIL cad/manifest 재료 = 일반 PLA  [기준선]
  FAIL cad/조각 의심 (부피·크기·x_range)  [기준선]
```
`python tools/verify.py --new-only` → exit 0. `tools/test_verify.py` → PASS. `tools/hooks/test_hooks.py` → PASS.

## 3. 훅 시험 (파이프 시험, 한글 경로)

`python tools/hooks/test_hooks.py` (Python으로 JSON 페이로드를 **UTF-8 바이트**로 넣음)
```
  [PASS] guard: REQUIREMENTS 절대 경로(역슬래시, 한글) → exit 2 (기대 2, 0.07 s)
  [PASS] guard: REQUIREMENTS 슬래시 → exit 2 (기대 2, 0.06 s)
  [PASS] guard: REQUIREMENTS 소문자 경로 → exit 2 (기대 2, 0.06 s)
  [PASS] guard: REQUIREMENTS 상대 경로 + cwd → exit 2 (기대 2, 0.06 s)
  [PASS] guard: REQUIREMENTS Write → exit 2 (기대 2, 0.06 s)
  [PASS] guard: REQUIREMENTS stdin cp949 환경 → exit 2 (기대 2, 0.06 s)
  [PASS] guard: REQUIREMENTS PYTHONIOENCODING 없음 → exit 2 (기대 2, 0.06 s)
  [PASS] guard: vtol_docs 안 파일 → exit 2 (기대 2, 0.06 s)
  [PASS] guard: .claude/settings.json → exit 2 (기대 2, 0.06 s)
  [PASS] guard: .claude/settings.local.json → exit 2 (기대 2, 0.06 s)
  [PASS] guard: NotebookEdit 보호 경로 → exit 2 (기대 2, 0.06 s)
  [PASS] guard: 깨진 JSON → 막음(fail-closed) → exit 2 (기대 2, 0.06 s)
  [PASS] guard: file_path 없는 Edit → 막음 → exit 2 (기대 2, 0.06 s)
  [PASS] guard: PROGRESS.md 허용 → exit 0 (기대 0, 0.06 s)
  [PASS] guard: PROGRESS.md stdin cp949 환경 허용 → exit 0 (기대 0, 0.06 s)
  [PASS] guard: design/DECISIONS.md 허용 → exit 0 (기대 0, 0.06 s)
  [PASS] guard: REQUIREMENTS 와 이름만 비슷한 파일 허용 → exit 0 (기대 0, 0.06 s)
  [PASS] guard: 프로젝트 밖(스크래치) 허용 → exit 0 (기대 0, 0.06 s)
  [PASS] guard: 잠긴 경로, 다른 역할 → 막음 → exit 2 (기대 2)
  [PASS] guard: 잠긴 경로, 같은 역할 → 허용 → exit 0 (기대 0)
  [PASS] guard 최대 실행 시간 0.07 s (< 5 s)
  [PASS] stop_check: stop_hook_active=true → exit 0 (0.06 s)
  [PASS] stop_check: 실제 실행 → exit 0 (3.6 s, 0=통과 2=새 FAIL 로 막음)
  [PASS] session_start: exit 0, 3415자, 0.16 s
hooks test: PASS (0 실패, guard 최대 0.07 s)
```
옛 guard와 비교(같은 페이로드, `C:\Users\a3162\Desktop\비행기\design\REQUIREMENTS.md`):

| stdin 인코딩 | 옛 guard | 새 guard |
|---|---|---|
| PYTHONIOENCODING=cp949 | **exit 0 (통과됨)**: UnicodeDecodeError를 `except: exit 0`이 삼킴 | exit 2 |
| PYTHONIOENCODING=utf-8 | exit 2 (메시지는 cp949로 깨짐) | exit 2 (UTF-8 메시지) |

종료 코드 2만 도구 호출을 막는다는 근거: https://code.claude.com/docs/en/hooks

## 4. 하지 않은 것과 이유

| 항목 | 이유 / 대신 한 것 |
|---|---|
| 낡은 문구 수정 (S12, N9, cad N8: airframe_design.html, build_guide.html, build_all.py ASSEMBLY_ORDER, print_list.html, cadlib.py) | 다른 워크플로가 작업 중인 파일이고 소유자도 다르다. 검출(`check_stale_text.py`, 82곳)만 넣었다. 소유자가 고친다 |
| AVL 문서·export 재생성 (aero P5) | 공력 담당의 산출물이다. STALE로 검출만 한다 |
| `export_part`에 geom_sha·src_sha 기록, HwLog로 조립 문구 생성 (cad N1/N8) | cadlib·build_all은 통합 담당 공용 파일이다. 해시가 들어오기 전까지는 시각 비교로 STALE을 판정한다 |
| `parts_wing.best_rz`가 rz=0을 먼저 쓰게 하기 | 날개 담당 파일. verify WARN 문구에 요청을 넣었다 |
| geom DEFAULT_INPUTS를 닫힘 무게로 바꾸기, 추정 무게 기준 스파 응력 점검 (structure N1) | 무게 목표(4.4 대 6.7 kg)와 셀 수(12S, 그리고 CR의 MN501-S 360KV)는 **사용자 결정**이다. 지금은 geom 입력 불일치 FAIL과 닫힘 무게 게이트만 넣었다. 응력식은 computeDesign 안에 있고 외부로 나오지 않아 verify에서 따로 다시 계산하지 않았다(숫자 중복 금지 원칙) |
| 무게 FAIL을 `--strict-mass` 뒤로 숨기기 | 감사는 "FAIL 또는 --strict-mass"였다. 요구사항 위반이므로 기본을 FAIL로 했다. 그 대신 기준선과 `--new-only`로 Stop 훅이 같은 FAIL로 매번 막지 않게 했다 |
| guard에 하네스 자기 보호 차단(AGENT_ROLE이 integrator일 때만 허용) (agents N3) | 지금 AGENT_ROLE을 설정하는 곳이 없다. 차단하면 사용자의 메인 세션도 verify와 훅을 고칠 수 없게 된다. 그래서 HEAD 대비 변경을 WARN으로 보이게만 했다. 차단은 AGENT_ROLE 설정 방식을 정한 뒤(사용자 승인) 다시 검토한다 |
| `.claude/settings.json` 변경 | 필요 없었다. 훅 명령은 그대로이고 스크립트 동작만 바꿨다. Stop 훅 timeout 120 s 안에서 verify는 3~6 s 걸린다 |
| PROGRESS.md 갱신, CHANGE_REQUESTS 표 형식, CR-007(무게)/CR-008(셀 수) 등록 | 이 작업에서 쓸 수 있는 범위(tools/, audit/v2) 밖이다. verify [6]이 WARN으로 계속 알린다 |
| `rev_freeze.py save`, `snapshot_golden.py save` 실행 | 리비전 경계에서만 하는 일이다(CLAUDE.md 5장). 지금은 rev2 도중이고, 지금 manifest에는 조각 난 fus_shell_centre가 있어 골든으로 쓸 수 없다. 도구만 만들었다 |
| `wf_stats.py`(워크플로 토큰·중단 통계, agents N10) | 워크플로 실행 기록의 위치와 형식이 문서화되어 있지 않아 추측해서 만들게 된다. 워크플로 스크립트에 모델을 지정하는 일도 이 작업의 쓰기 범위 밖이다 |
| 워크플로별 브랜치·worktree (process P9, agents A1) | git 운영 방식을 바꾸는 일이라 사용자 승인이 필요하다. lock.py와 checkpoint.py로 먼저 대비했다 |
| 슬라이서 설치·실제 슬라이스 | 이 PC에 PrusaSlicer/Orca가 없다. 사용자에게 **PrusaSlicer 2.9.x** 설치를 요청해야 한다(3.0 알파의 모디파이어 무시 문제: https://github.com/prusa3d/PrusaSlicer/issues/15694). 모디파이어를 겹친 3MF 슬라이스는 TODO |
| build123d 0.13 / OCCT 8 업그레이드 (cad N11) | 이득은 **추정**이다(https://github.com/Open-Cascade-SAS/OCCT/releases/tag/V8_0_0, https://pypi.org/project/build123d/). rev3 시작 때 벤치마크한 뒤 결정한다. 지금은 버전만 고정했다 |
| metric 비교 허용 오차 | 기준선 비교는 수치가 조금이라도 나빠지면 새 FAIL로 본다. 작업 중 계산기 출력물이 1711→1679 g으로 바뀌자 비율이 35→38 %가 되어 Stop 훅이 막는 것을 확인했다. 시끄러울 수 있지만 정직한 쪽을 택했다. 기준선은 **지금 도는 워크플로 3개가 끝난 뒤 통합 담당이 `python tools/verify_baseline.py save`로 다시 만들어야** 한다 |

## 5. 사용법 요약 (에이전트·사용자)
```bash
python tools/verify.py                 # 전체 (3~6 s)
python tools/verify.py --new-only      # 기준선 대비 새 FAIL만 종료 코드에 반영 (Stop 훅)
python tools/verify.py --strict        # STALE도 FAIL
python tools/check_stale_text.py       # 낡은 문구를 파일:줄로
python tools/check_consistency.py      # 모터 상수·무게 기준 비교
python tools/check_params.py           # ArduPlane 4.7.1 이름 대조 (--fetch로 목록 갱신)
python tools/overhang_check.py         # 오버행 면적 (추정)
python tools/slice_check.py --which    # 슬라이서 확인
python tools/lock.py claim <역할> <경로…> | release <역할> | list
python tools/checkpoint.py status | save "msg" <경로…>
python tools/rev_freeze.py save rev3   # 리비전 시작 때만
python tools/snapshot_golden.py save   # 리비전 끝, 리뷰 뒤에만
python tools/verify_baseline.py save   # 리비전 경계, 또는 사용자가 FAIL을 알고 넘어가기로 했을 때
python tools/hooks/test_hooks.py ; python tools/test_verify.py
```

## 6. 새로 만들었거나 고친 파일
- 고침: `tools/verify.py`, `tools/hooks/guard_edit.py`, `tools/hooks/stop_check.py`, `tools/hooks/session_start.py`
- 새로 만듦: `tools/hooks/test_hooks.py`, `tools/test_verify.py`, `tools/check_params.py`, `tools/check_consistency.py`, `tools/check_stale_text.py`, `tools/overhang_check.py`, `tools/slice_check.py`, `tools/lock.py`, `tools/checkpoint.py`, `tools/rev_freeze.py`, `tools/snapshot_golden.py`, `tools/verify_baseline.py`, `tools/verify_baseline.json`, `tools/limits.json`, `tools/toolchain.json`, `tools/requirements-cad.txt`, `tools/data/ardupilot_plane_4.7.1_params.txt` (출처: https://autotest.ardupilot.org/Parameters/versioned/Plane/stable-4.7.1/apm.pdef.xml)
- 커밋 제안(통합 담당, 경로 지정): `git add tools/ design/research/audit/v2/improvements.md`. 다른 워크플로가 끝난 뒤 `python tools/verify_baseline.py save`를 실행하고 함께 커밋한다.
