# 재감사 v2: CAD 방식 (build123d 구조 · 불리언 성능 · 캐시/해시 · 낡은 산출물 · 점검 도구 · 기하 단일 원천)

작성 2026-10-04 (저녁). 이전 감사: `design/research/audit/cad.md`, `method_audit.md` 4장 "CAD 방법 (B)".
대상은 `design/cad/`이며 **읽기만 했어요**. 지금 CAD rev2 워크플로가 이 폴더를 쓰고 있어서, 아래 숫자는 **2026-10-04 20:32 기준 스냅숏**이에요(manifest 수정 시각). 다른 워크플로가 끝나면 일부 값은 바뀔 수 있어요.

## 0. 결론

| | 등급 | 이유 |
|---|---|---|
| 이전 (v1) | **B** | 도구는 맞음. 동체 컷 묶기, 정밀 부피, 캐시, 슬라이서 검증만 보완 |
| 지금 (v2) | **C** | 속도 개선 5건 중 **적용된 것 0건**. 그 사이 산출물 무결성 문제가 새로 드러남: manifest 파트 54개 중 46개가 지금 geom보다 오래됐고, 노드블록 면 위치가 하드코딩 상수와 10 mm 어긋나며, 센터바디가 12×12×5.4 mm 조각(418 mm³)으로 내보내졌는데 어떤 점검도 잡지 못함 |

등급 기준(이전과 같음): A 그대로 진행 / B 방법 맞고 일부 보완 / C 비행·출력 전에 고쳐야 할 결함 / D 작업 구조를 바꿔야 함.

한 줄 요약: **build123d 선택은 여전히 맞아요. 문제는 속도가 아니라 "지금 out/ 안의 파일들이 같은 설계값에서 나온 것인지"를 아무것도 보장하지 않는다는 점이에요.**

## 1. 실행한 명령과 결과

| 명령 | 결과 |
|---|---|
| `python tools/verify.py` | `PASS 11 FAIL 2 WARN 3` → `RESULT: FAIL`. FAIL = screw_audit(위반 27, STALE), mass_cg(출력물 1718 g, CG 뒤 12.2 mm 벗어남, LW 949 g, STALE). driver_path_check는 **PASS(STALE)**, fits_bed PASS(54개) |
| computeDesign 스모크 | b=1800 추정 무게 **5.148 kg**, b=1500 4.683, b=2200 5.965 (빨간 점검 3/66) |
| `python -c "import build123d; print(build123d.__version__)"` | 설치 0.11.1, OCP `cadquery-ocp-novtk 7.9.3.1.1`. `pip index versions build123d` → 최신 0.13.0 |
| `grep SkipClean` (design/cad 전체) | 0건 |
| manifest 시각 비교 (scratch 스크립트) | geom_1800.json 20:09:36, manifest 파트 중 **46/54개가 그보다 오래됨** (tail 17, fus 14, wing 8, ail 4, servo 2, selftest 1) |
| `import_step('out/step/fus_shell_centre.step')` | 솔리드 1개, bbox **12 × 12 × 5.41 mm**, 부피 **418 mm³**, valid=True |
| `geom.load().K.node` | yOut **352**, yIn **248** (b=1800). iface 상수는 342 / 258 |
| PATH에서 `prusa-slicer`, `orca-slicer`, `PrusaSlicer-console` | 셋 다 없음 |

## 2. 이전 지적 사항 재확인 (cad.md 12항목)

상태 표기: **해결** / **일부** / **미해결** / **악화**. "유지"는 이전에도 적절 판정이라 할 일이 없었다는 뜻이에요.

| # | 이전 지적 | 지금 상태 | 근거 (파일:행, 숫자) |
|---|---|---|---|
| 1 | build123d 코드 CAD 선택 | **유지 (적절)**, 단 환경 고정 안 됨 | 설치 0.11.1 / OCP 7.9.3, 최신 0.13.0은 OCP 8.0.1 기반 ([build123d releases](https://github.com/gumyr/build123d/releases), [PyPI](https://pypi.org/project/build123d/)). requirements·lock 파일 없음 → 새 항목 N11 |
| 2 | 동체 컷을 하나씩 뺌 (높음) | **미해결** | `fus_common.py:51-73` 그대로: 도구마다 `a.volume`, `r.volume`, `is_valid`. `parts_wing.py:119` `fuse_all` 그대로. `CHANGE_REQUESTS.md` rev3 3번으로 미뤄짐 |
| 3 | 매 불리언마다 clean (중간) | **미해결** | `SkipClean` 사용 0건. `fus_common.py:111` `fuse()` 끝 `clean()` 그대로 |
| 4 | 부피 정확도·매번 검사 (중간) | **미해결** | `tools/mass_cg.py:137` `BRepGProp.VolumeProperties_s(s.wrapped, gv)` 기본 정밀도 그대로. `fus_common.py:62` "부피 계산 불일치" 경고도 그대로 |
| 5 | 캐시·병렬 (중간) | **악화** | 병렬: `build_all.py:84` `subprocess.run` 차례 실행 그대로. 캐시: `out/cache/fus/*.brep`가 **15:02**(LW 외피 4조각 시절, `index.json` material "LW")인데 키·검증이 없음. `fus_common.load_cache()`(1237행)는 geom·소스와 비교하지 않고 그대로 불러옴 → `--reuse-fus`를 쓰면 rev2 이전 동체가 조용히 들어감 |
| 6 | Manifold 혼용 (낮음) | **미해결 (영향 작음)** | `cadlib.py:497-510` `to_manifold`가 여전히 임시 STL 파일을 거침 |
| 7 | 퍼지·살짝 옮기기 우회 (낮음) | **유지** | `fus_common.py:63-70`, `76-89` 그대로. 실무 우회책과 같음 |
| 8 | 다른 도구로 바꿀지 | **유지** | 바꿀 이유 없음. OCCT 8.0 도입으로 커널 속도는 같은 도구 안에서 오를 여지 있음(N11) |
| 9 | 내부 리브 CAD vs 슬라이서 채우기 (중간) | **미해결** | 비교 시편 없음. `out/stl`에 시편 세트 없음 (`CHANGE_REQUESTS.md` rev3 4번으로 미뤄짐) |
| 10 | 슬라이서·출력 가능성 검증 (높음) | **일부** | 생긴 것: `tools/verify.py`가 screw_audit / driver_path / mass_cg / fits_bed 결과를 읽음, STALE 표시. 안 생긴 것: 슬라이서 CLI(설치도 안 됨), 벽 두께·오버행 검사, 움직이는 면 여유. 게다가 verify가 STALE을 PASS로 셈 (N4) |
| 11 | README가 실제와 어긋남 (낮음) | **미해결** | `design/cad/README.md:8` "외피 = LW-PLA", `:45` "LW-PLA 베이지". `build_all.py:371` 주석 "외피 LW-PLA". 조립 순서 문구도 낡음 (N8) |
| 12 | 조립 STEP 340 MB 매번 생성 (낮음) | **미해결** | `build_all.py:846` `write_assembly(...)` 조건 없이 실행. `out/quadplane_assembly.step` 339 770 805 B (15:45) |

요약: 12개 중 해결 0, 일부 1, 악화 1, 미해결 7, 유지 3.

## 3. 새로 찾은 문제

### N1. manifest가 여러 시점의 설계값이 섞인 상태 — 높음
- **사실:** `out/manifest.json`의 파트 시각은 07:55 ~ 20:32. 지금 `geom_1800.json`(20:09)보다 오래된 파트가 **54개 중 46개**.
- **실제 어긋남 예:** `node_block_R`(20:30 생성) bbox y **234.5 ~ 365.5** (= yIn 248 − 혀 13.5, yOut 352 + 혀 13.5). `wing_C3`(18:38)는 y 104.5 ~ **342.0**, `wing_OR1`(18:38) 뿌리 y **342.5**. 즉 지금 out/ 안에서 노드블록과 날개 파트는 서로 다른 노드 위치를 전제로 만들어졌어요. 이 상태로 조립 간섭 검사나 무게 계산을 하면 결과가 "어느 설계도 아닌" 값이에요.
- **원인:** manifest 항목에 입력 해시(geom 해시, 소스 해시)가 없어서 섞여도 알 수 없어요. 모듈 하나만 다시 돌려도 나머지 항목은 옛것 그대로 남아요.
- **업계 방식:** Bazel·Buck은 명령, 환경, 모든 입력 파일 내용 해시로 action digest를 만들어 캐시 키로 쓴다 ([Nesbitt 2026, content addressing](https://nesbitt.io/2026/07/07/content-addressing-in-package-managers.html)). 산출물마다 "어떤 입력에서 나왔는지"를 적는 provenance manifest가 표준이에요 ([arXiv 2605.03309](https://arxiv.org/pdf/2605.03309), [arXiv 2609.08695](https://arxiv.org/pdf/2609.08695)).
- **권장:** (a) `cadlib.export_part`가 `meta.geom_sha`(geom JSON 내용 해시), `meta.src_sha`(그 모듈 .py + cadlib + iface 해시)를 적게 하기 (통합 담당). (b) `verify.py`에 "manifest 파트의 geom_sha가 모두 같고 지금 geom과 같은가"를 FAIL 점검으로 추가. 해시가 들어가기 전까지는 "파트 time < geom_*.json mtime"을 STALE로 세기 (**지금 tools/만 고쳐서 가능**).

### N2. 센터바디 `fus_shell_centre`가 12 × 12 × 5.4 mm 조각으로 내보내짐, 아무 점검도 못 잡음 — 높음
- **사실:** manifest `fus_shell_centre` (18:45) volume_mm3 **417.9**, est_mass_g **0.3**, material **LW**, bbox 12 × 12 × 5.41. STEP을 직접 읽어도 같음. 메타 문구는 "포드와 날개 뿌리 스텁 한 몸, x 479~716"이라고 적혀 있어 실제 형상과 맞지 않아요. `out/cache/fus_centre_tmp/fus_shell_centre.brep`는 1 337 B, 원기둥 면 하나뿐(배선 Ø11 구멍 도구로 보임).
- **해석:** 불리언 실패 후 `largest()`(`fus_common.py:161`) 같은 "가장 큰 솔리드 고르기"가 조각을 집었거나, 작업 중인 워크플로의 중간 결과일 수 있어요(작업 중 폴더라 단정하지 않음). 어느 쪽이든 문제는 **verify가 이걸 PASS로 넘긴다는 것**: fits_bed는 작으니 통과, mass_cg는 15:02 시점 결과라 반영 안 됨.
- **업계 방식:** 코드 CAD 에이전트 도구들은 실행할 때마다 부피, bbox, 무게중심, 면·모서리 수, 유효성을 뽑아 기대값·이전 스냅숏과 비교한다 ([CADSmith, arXiv 2603.26512](https://arxiv.org/pdf/2603.26512), [build123d-mcp llms.md: shape_compare / diff_snapshot](https://github.com/pzfreo/build123d-mcp/blob/main/llms.md)).
- **권장:** `verify.py`에 파트별 **골든 스냅숏 비교** 추가: `tools/cad_golden.json`(파트 이름 → 기대 bbox 크기 ±2 mm, 부피 ±10 %)과 manifest를 비교해 벗어나면 FAIL. 골든은 리비전 시작 때만 갱신(CLAUDE.md 5장 규칙과 같음). 메타의 `x_range`와 실제 bbox가 크게 다르면 FAIL하는 간단한 자기 일관성 검사도 바로 가능 (**tools/만으로 가능**).

### N3. 인터페이스 상수가 geom을 복사한 값이라 이미 10 mm 어긋남 — 높음
- **사실:** `iface_wing_node.py:45` `NODE_FACE_Y = 342.0  # (g.K.node.yOut)`, `:49` `NODE_IN_Y = 258.0  # (g.K.node.yIn)`, `:42` `TONGUE_X = (562.0, 604.0)`, `iface_wing_fus.py:38` `STUB_FACE_Y = 104.2`. 지금 `geom.load()` → yOut **352**, yIn **248**. `parts_wing.py:40` `Y_ROOT = L.PANEL_ROOT_Y  # 342.5`. `parts_nodes.py:84-85`는 불일치를 **경고(warn)로만** 남김.
- **영향:** 외측 패널 뿌리(342.5)가 노드블록(352까지) 안으로 9.5 mm 들어가고, C3의 노드 홈은 옛 위치 기준. 날개폭을 바꾸면(`--b 2000`: yOut 377.5) 더 크게 어긋나요. CLAUDE.md 8장 "숫자를 파일마다 따로 적지 않는다"와 정면으로 충돌해요.
- **권장 (통합 담당에게 넘길 변경):** iface 상수를 함수로 바꾸기 (`node_face_y(g) = g.K.node.yOut`, `panel_root_y(g) = node_face_y(g) + NODE_GAP`). `parts_nodes.py:84`의 경고를 `assert`로 올리기. 진짜 고정값(혀 두께, 틈 0.3 같은 공차)과 "geom에서 와야 하는 위치값"을 이름으로 구분하기(예: 위치값은 대문자 상수 금지). 탐지는 지금 tools/에서 가능: `verify.py`가 `iface_*` 모듈을 불러 `geom.load()` 값과 비교.

### N4. verify가 STALE 결과를 PASS로 세고, 부분 실행을 전체로 착각 — 높음
- **사실 1:** `tools/verify.py:206-231` — `stale()`은 문구만 붙이고 상태는 `ok` 값 그대로. 그래서 이번 실행에서 driver_path_check가 **PASS (STALE)** 로 나왔어요.
- **사실 2:** `out/driver_path_check.json`은 `n_screws` **8** (노드 캡 8개뿐). 같은 시점 screw_audit은 **88**개. driver_path_check는 `--only` 접두어 필터(`tools/driver_path_check.py:490, 512-514`)를 지원하는데 결과 JSON에 필터를 기록하지 않아요. 결국 "드라이버 경로 막힘 0"은 나사 9 %만 본 결과예요.
- **사실 3:** screw_audit의 길이 집계 `{'M3x8': 70, 'M3x12': 8, 'unknown': 10}` — 10개는 `screw_len` 기록이 없어 길이 규칙(8/12/20)을 확인 못 함. `sources`는 manifest와 `out/hw/gear_foot.json` 하나뿐.
- **권장 (tools/만으로 가능):** (a) STALE이면 최소 WARN, `--strict-stale`이면 FAIL. (b) driver_path의 `n_screws`가 screw_audit `n_screws`보다 작으면 "부분 실행" FAIL. (c) 도구가 결과 JSON에 `argv`, `filter`, `manifest_sha`를 적게 하기(CAD 점검 도구 담당). (d) `unknown` 길이 나사가 있으면 FAIL.

### N5. 캐시와 geom 갱신이 내용 해시가 아니라 시각에 기댐, 실패해도 조용히 옛 값 사용 — 중간
- `geom.py:68-79` `_stale()`: 소스 mtime 비교만. `geom.py:97-101`: node 실행이 실패해도 JSON이 있으면 **조용히 옛 JSON** 사용(로그 없음). `geom_1800.json`의 `meta`에는 생성 시각과 소스 이름만 있고 소스 해시가 없어요.
- `tools/mass_cg.py:120-126` 형상 캐시 키 = 파일 크기 + mtime. 같은 크기로 다시 쓰고 mtime이 복원되면(복사·git checkout) 틀린 값 재사용 가능.
- `fus_common.load_cache` (N1, 2장 5번과 같은 원인).
- **권장:** 키를 `sha256(geom JSON 내용 + 모듈 소스 + 라이브러리 버전)`으로. node 실패 시 경고를 manifest에 남기기. ([Nesbitt 2026](https://nesbitt.io/2026/07/07/content-addressing-in-package-managers.html))

### N6. 모듈이 실패해도 빌드가 계속되어 옛 파트가 남음 — 중간
- `build_all.py:84-91`: `r.returncode != 0`이면 stderr만 찍고 다음 단계(조립·검사·print_list)로 진행. 실패한 모듈의 manifest 항목은 옛것 그대로 → N1의 섞임이 생기는 직접 경로예요. 로그 폴더 `out/logs`도 지금은 없음(빌드를 build_all 밖에서 모듈별로 돌렸다는 뜻).
- **권장:** 모듈 실패 시 그 모듈의 manifest 항목에 `"stale": true`를 붙이고 마지막 RESULT를 FAIL로. 모듈은 build_all을 통해서만 돌리기(로그·시각 기록 보장).

### N7. mass_cg의 목표값이 낡은 설계 무게(3.3 kg) 기준 — 중간
- `out/mass_cg.json` `design_mVtol_g` **3300**, 반면 computeDesign 스모크 b=1800 추정 **5 148 g**. `geom.py:33` `DEFAULT_INPUTS = {..., "mVtol": 3.3, ...}`로 CAD 치수 자체가 3.3 kg 입력에서 나와요. `printed_if_all_PLA_same_geometry_g` **2 730 g** (목표 1 400~1 600의 약 1.8배).
- 무게가 바뀌면 시위·꼬리·리프트 배치가 바뀌는 설계라, 3.3 kg 입력으로 만든 CAD를 5.15 kg 기체에 쓰는 셈이에요. 이건 rev3 경계에서 사용자 결정이 필요한 항목이에요(CLAUDE.md 3장).
- **권장:** mass_cg가 목표를 geom이 아니라 computeDesign의 현재 무게 추정에서 읽고, 둘이 10 % 넘게 다르면 FAIL. `DEFAULT_INPUTS`의 mVtol은 `CHANGE_REQUESTS.md`에 올려 rev3 시작 때 정하기.

### N8. 조립 순서 문구가 코드에 하드코딩되어 요구사항과 어긋남 — 중간
- `build_all.py` `ASSEMBLY_ORDER`(약 580행~)에 "M3×10", "M3×25", "M3×35", "M3×16", "LW-PLA 는 180 °C" 문구. 요구는 M3×8/12/20만. `print_list.html`(15:54)에도 같은 문구 3곳. 이 텍스트는 HwLog 기록에서 만들지 않고 손으로 적은 것이라 CAD가 바뀌어도 따라가지 않아요.
- **권장:** 조립 문구의 나사 이름·개수를 HwLog/manifest에서 생성. 그 전까지 verify에 "허용 길이 외 M3×N 문자열이 산출물 HTML에 있으면 FAIL" 검사 추가 (**tools/만으로 가능**).

### N9. Stop 훅이 CAD 상태를 전혀 보지 않음 — 중간
- `tools/hooks/stop_check.py:12`는 `verify.py --no-cad`만 실행. 그래서 N1~N4가 있어도 CAD 워크플로가 "끝"을 선언할 수 있어요.
- **권장:** CAD 결과가 매번 FAIL인 지금 상태로 훅을 막게 하면 끝없이 막혀요. 대신 "CAD 파일을 이번 세션에 고쳤으면 `verify.py --only cad`에서 STALE·섞임(N1)·부분 실행(N4)만 FAIL로 본다" 같은 좁은 모드를 추가하기. 훅 JSON(`.claude/settings.json`) 변경은 사용자 승인 필요, 스크립트 쪽은 tools/에서 가능.

### N10. 산출물 폴더 정리 안 됨 — 낮음
- manifest에 자기 시험 항목 `_selftest_block`이 남아 있음 (`cadlib.py:703`은 `_selftest_tube`만 지움). `out/stl`에 manifest에 없는 `*__mod100.stl` 13개(tail 파트). `out/step/ref` 한 개도 manifest 밖.
- 고아 파일은 사람이나 에이전트가 출력 목록으로 착각할 수 있어요.
- **권장:** verify에 "manifest 밖 STL/STEP 수"와 `_`로 시작하는 항목을 WARN으로 표시. 정리는 빌드 담당이 rev2 끝날 때.

### N11. CAD 환경 버전이 고정되지 않음, OCCT 8 이득은 아직 미측정 — 낮음
- 설치: build123d 0.11.1 + OCP 7.9.3. 최신: build123d 0.13.0 = OCP 8.0.1 기반 ([build123d releases](https://github.com/gumyr/build123d/releases)). OCCT 8.0 릴리스 노트는 불리언 fuse 무한 루프·로프트 크래시 수정, PaveFiller 메모리 감소, STEP 읽기·쓰기 개선을 적고 있고 ([OCCT V8_0_0](https://github.com/Open-Cascade-SAS/OCCT/releases/tag/V8_0_0)), OCCT 측 글은 불리언 작업량 약 17~20 % 개선을 말해요 ([OCCT3D 블로그](https://occt3d.com/performance-stability-long-term-vision-occt-8-0-0-arriving-q1-2026/), [FOSDEM 2026](https://archive.fosdem.org/2026/schedule/event/QQRAAF-occt3d-8-kernel-evolution/)). **우리 형상에서의 이득은 측정 안 됨 = 추정.**
- 버전이 고정되지 않으면 다른 에이전트·다른 PC에서 결과 형상이 달라질 수 있어요(같은 코드, 다른 커널).
- **권장:** 리비전 중에는 올리지 말고, `design/cad/requirements.lock`(통합 담당) 또는 `tools/env_check.py`(버전 기록·비교)를 두기. 업그레이드는 rev3 시작 때 이전 감사의 벤치마크(동체 껍질 + Ø4.2 × 24)로 전후 비교 후 결정. manifest에 `build123d`, `OCP` 버전을 적기(N1과 같이).

### N12. 슬라이서 검증 경로가 아직 설치조차 안 됨 — 높음 (2장 10번의 구체화)
- PATH에 PrusaSlicer·OrcaSlicer CLI 없음. 출력 시간·무게는 여전히 `build_all.py:574` `est_time_h` 경험식.
- PrusaSlicer는 `--export-gcode`로 썰면 G-code 주석에 `estimated printing time`, `filament used [g]`가 들어가서 grep으로 읽을 수 있어요 ([Ubuntu manpage](https://manpages.ubuntu.com/manpages/noble/man1/prusa-slicer.1.html), [Prusa 포럼](https://forum.prusa3d.com/forum/prusaslicer/how-to-get-slicing-info-from-the-command-line/?language=en), [Prusa 플레이스홀더 목록](https://help.prusa3d.com/article/list-of-placeholders_205643)).
- 출력물 무게가 이미 목표의 약 1.1~1.8배(1 718 g 실제 재료 혼합 / 2 730 g 전부 PLA 환산)인 상황이라, 경험식 대신 슬라이서 값으로 판단하는 게 rev3 경량화의 출발점이에요.
- **권장:** `tools/slice_check.py`(새 스크립트, 읽기 전용: STL → 임시 폴더 G-code → 시간·무게 JSON)를 만들고, 슬라이서 설치는 사용자에게 요청. 우선 대표 5개(센터바디, C2, OR2, 노드블록, tail_fin)만.

## 4. 2025-2026 모범 사례와 비교 요약

| 관행 | 출처 | 우리 상태 |
|---|---|---|
| 산출물마다 입력 내용 해시(provenance) 기록, 해시로 캐시 키 | [Nesbitt 2026](https://nesbitt.io/2026/07/07/content-addressing-in-package-managers.html), [arXiv 2605.03309](https://arxiv.org/pdf/2605.03309) | 없음 (시각·이름만) |
| 코드 CAD 실행마다 부피·bbox·CoM·위상 수를 뽑아 스냅숏과 비교 | [CADSmith](https://arxiv.org/pdf/2603.26512), [build123d-mcp](https://github.com/pzfreo/build123d-mcp/blob/main/llms.md) | 없음 (N2 조각을 놓침) |
| 불리언 도구를 모아 한 번에, 정리는 마지막에 | [OCCT Boolean wiki](https://github.com/Open-Cascade-SAS/OCCT/wiki/boolean_operations), [build123d Operations](https://build123d.readthedocs.io/en/latest/operations.html) | 날개만, 동체 미적용 |
| 커널 버전 고정, 업그레이드는 벤치마크 후 | [OCCT V8_0_0](https://github.com/Open-Cascade-SAS/OCCT/releases/tag/V8_0_0) | 고정 없음 |
| 슬라이서 CLI로 실제 시간·무게 | [PrusaSlicer manpage](https://manpages.ubuntu.com/manpages/noble/man1/prusa-slicer.1.html) | 없음, 미설치 |
| 정밀 부피 적분(Eps 지정) | [OCCT 포럼](https://dev.opencascade.org/content/suspect-volume-properties) | 기본 정밀도 그대로 |

## 5. 우선순위 (지금 tools/에서 할 수 있는 것 먼저)

| 순서 | 할 일 | 누가 | tools/만으로 가능 |
|---|---|---|---|
| 1 | verify: STALE을 WARN 이상으로, 부분 실행(8 < 88) FAIL, unknown 길이 FAIL | 통합(tools 소유) | 예 |
| 2 | verify: 파트 time < geom mtime 개수 표시, iface 상수 vs geom 비교, 골든 bbox·부피 비교 | 통합(tools) | 예 |
| 3 | verify: 산출물 HTML의 허용 외 나사 길이·"LW-PLA" 문자열 검사, 고아 STL·`_selftest` 표시 | 통합(tools) | 예 |
| 4 | iface 위치 상수를 geom 함수로, `parts_nodes.py:84` 경고 → assert | 통합 (rev3 경계) | 아니오 |
| 5 | export_part에 geom_sha·src_sha·라이브러리 버전 기록, build_all 모듈 실패 시 FAIL | 통합 (rev3 경계) | 아니오 |
| 6 | 동체 컷 묶기 + SkipClean + 정밀 부피 (이전 2~4번) | 통합 (rev3 3번) | 아니오 |
| 7 | 해시 키 캐시 + 모듈 병렬 (이전 5번) | 통합 | 아니오 |
| 8 | 슬라이서 설치(사용자) + `tools/slice_check.py` | 사용자 + 통합 | 스크립트는 예 |
| 9 | 환경 고정, OCCT 8 업그레이드는 rev3 시작 때 벤치마크 후 | 통합 | 일부 |

주의: 이 감사는 작업 중인 폴더의 스냅숏이에요. N2(센터바디 조각)는 CAD rev2 워크플로의 중간 상태일 수 있으니, 그 워크플로가 끝난 뒤 manifest를 다시 확인해야 해요. 다만 "이 상태를 어떤 점검도 잡지 못했다"는 점은 중간 상태든 아니든 사실이에요.
