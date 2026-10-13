# 반박 검증 — Code-CAD 방식 감사 (`v2/cad.md`)

- 검증 시각: 2026-10-04 20:40 무렵. 다른 워크플로가 `design/cad/out`을 계속 고치고 있어서 숫자는 그 시각에 찍은 값이다.
- 방법: 찾은 내용마다 근거 파일을 직접 열고 JSON을 다시 셌다. 웹 출처는 `cad.md`에 적힌 URL을 그대로 둔다(새로 단 출처는 아래에 적음).
- 판정: **확인**(근거가 맞음) · **부분**(결론은 맞지만 근거 숫자나 상태, 심각도를 고쳐야 함) · **기각**(근거가 틀렸거나 약함).
- 감사 파일은 고치지 않았다.

## 요약

| id | 감사 상태 | 판정 | 고칠 점 |
|---|---|---|---|
| cad-1 | partial | 확인 | 없음 (`pip index`: build123d 0.13.0, cadquery-ocp-novtk 8.0.1.0.0이 최신이고, 설치된 것은 0.11.1 / 7.9.3.1.1. requirements·lock 파일은 없음) |
| cad-2 | open | 부분 | 상태 open은 맞음. 심각도 high를 **medium**으로. 빌드 속도 문제일 뿐 형상 오류가 아니고, "약 13배"는 측정값이 아닌 **추정** |
| cad-3 | open | 확인 | SkipClean 0건, `fus_common.fuse` 끝에서 clean 실행(`fus_common.py:111`) |
| cad-4 | open | 부분 | 코드 근거는 맞음(`mass_cg.py:137`에 Eps 없음). 무게 오차의 크기는 측정하지 않았으므로 영향은 **추정** |
| cad-5 | regressed | **부분, 상태를 open으로** | 아래 설명 참고 |
| cad-6 | open | 확인 | `cadlib.py:497-510` 임시 STL을 거침 |
| cad-7 | fixed(유지) | 확인 | — |
| cad-8 | fixed(유지) | 확인 | — |
| cad-9 | open | 확인 | CHANGE_REQUESTS CAD rev3 4번으로 미뤄져 있음 |
| cad-10 | partial | **부분, 근거 정정** | 슬라이서가 "없다"는 근거가 틀림. N12 참고 |
| cad-11 | open | 부분, 범위 넓힘 | README·주석만의 문제가 아님. `manifest.json`에도 `fus_shell_centre` material `LW`, 밀도 0.6이 남아 있고, `build_all.py:440`, `:582`, `:618`에도 LW-PLA 문구가 있음 |
| cad-12 | open | 확인 | `build_all.py:846` 조건 없이 실행. 다만 지금 STEP(15:45)은 manifest(20:37)보다 오래됨. 모듈만 따로 돌리면 조립 STEP이 갱신되지 않는다는 점도 함께 적어야 함 |
| N1 | new | 확인, 숫자 정정 | 지금은 **55개 중 43개**가 geom_1800.json(20:09:36)보다 오래됨(감사 때는 54개 중 46개, 계속 바뀌는 중). 좌표 근거는 맞음 |
| N2 | new | 확인 | |
| N3 | new | 확인 | |
| N4 | new | 부분, 숫자 정정 | unknown 길이는 **6개**(감사에는 10개). 나머지 근거는 맞음 |
| N5 | new | 확인 | |
| N6 | new | **부분, 근거 정정** | 코드는 `out/logs/<모듈>.log`를 쓰도록 되어 있음(`build_all.py:73`, `:86`). 폴더가 없는 이유는 최근에 build_all 전체 실행이 없었기 때문. "로그가 없다"가 아니라 "모듈만 따로 돌리면 로그도, rc 기록도 없다"로 고칠 것 |
| N7 | new | 부분, 고칠 곳 정정 | mass_cg는 이미 geom의 `inputs.mVtol`을 읽음(`mass_cg.py:491`). 고쳐야 할 곳은 mass_cg가 아니라 `geom.py:33 DEFAULT_INPUTS mVtol 3.3`(통합 담당 소관). 또 `mass_cg.json`(16:16)은 manifest보다 오래되었으므로(STALE) 근거로 쓰면 안 됨 |
| N8 | new | 확인 | `build_all.py:587-593`에 M3×10/25/35/16, `print_list.html`에 3곳 |
| N9 | new | 확인 | `tools/hooks/stop_check.py:12` `--no-cad` |
| N10 | new | 확인 | `_selftest_block`(PETG, 07:55)이 manifest에 남아 있음, `*__mod100.stl` 13개, `out/step/ref` 있음 |
| N11 | new | 확인 | 이득은 측정하지 않은 **추정**이라고 바르게 적혀 있음 |
| N12 | new | **기각(주장이 틀림)** | Bambu Studio 02.05.00.66이 `C:\Program Files\Bambu Studio\bambu-studio.exe`에 설치되어 있고 CLI 도움말이 나옴. PATH에만 없음. geom 입력도 `printer: x1c` |

## 항목별 설명

### cad-5 — "regressed"는 과장, open이 맞음
- 확인한 것: `out/cache/fus/*.brep`은 15:02에 만든 것, `index.json`에 `"material": "LW"` 6개. `load_cache`(`fus_common.py:1237-1248`)는 geom이나 소스가 바뀌었는지 비교하지 않음. `build_all.py:84` subprocess를 차례로 실행하고 병렬 실행은 없음.
- 반박: 캐시는 `--reuse-fus` / `--reuse`를 줄 때만 씀(`build_all.py:800`, `parts_fuselage.py:69`). 기본 빌드에는 들어가지 않는다. 이전 감사(`method_audit.md:135`)에서도 "개선 필요"였고, 지금 나빠진 것이 아니라 같은 상태다. 그러니 **open, medium**이 맞다. 위험은 옛 캐시가 있어서 옵션을 한 번 실수로 주면 옛 형상이 조용히 들어간다는 점이며, 이것은 맞는 지적이다.

### cad-10 / N12 — 슬라이서는 이미 있음
- `which prusa-slicer orca-slicer`는 없음이 맞다. 하지만 `C:\Program Files\Bambu Studio\bambu-studio.exe --help` 실행 결과 `BambuStudio-02.05.00.66: Usage: bambu-studio [ OPTIONS ] [ file.3mf/file.stl ... ]`가 나온다.
- 그러니 "사용자가 설치해야 실제 무게·시간을 검증할 수 있다"는 틀렸다. `tools/slice_check.py`는 bambu-studio CLI(`--slice`, `--export-3mf` 등)를 먼저 쓰도록 계획하고, 설치 요청은 빼야 한다. CLI 옵션 출처: https://github.com/bambulab/BambuStudio/wiki/Command-Line-Usage (옵션 이름은 설치된 버전의 `--help`로 다시 확인해야 함).
- "출력물 무게를 실측하지 못했다"는 결론(1718 g / PLA 환산 2730 g 대 목표 1.4~1.6 kg)은 그대로 맞다. 심각도 high도 유지한다. 다만 도구가 없어서가 아니라 아직 쓰지 않아서다.

### N1 — 확인
- `node_block_R` y 234.5~365.5 = geom 새 값 yIn 248 − 13.5 ~ yOut 352 + 13.5. `wing_OR1`(18:38) 뿌리 y 342.5, `wing_C3`(18:38) y 최대 342.0은 옛 노드면 342에 맞춘 값이다. 그래서 같은 manifest 안에서 노드블록과 날개가 약 10 mm 어긋난다. 근거가 강하다.

### N2 — 확인
- manifest의 `fus_shell_centre`: bbox 12.0×12.0×5.41, `volume_mm3` 417.9, `est_mass_g` 0.3, `fits_bed: true`. verify의 점검은 `fits_bed is False`만 보므로(`tools/verify.py:258`) 잡지 못한다.

### N3 — 확인
- `iface_wing_node.py:45 NODE_FACE_Y = 342.0`, `:49 NODE_IN_Y = 258.0` 대 geom_1800 `K.node.yOut 352`, `yIn 248`. `parts_nodes.py:84-85`는 `warn.append`만 한다.

### N4 — 부분
- `driver_path_check.json`: `n_screws 8`, argv 또는 필터 기록 키 없음. `screw_audit.json`: `n_screws 88`, `counts_by_length`가 `{'M3x8': 70, 'M3x12': 8, 'M3x20': 4, 'unknown': 6}`이므로 unknown은 **6**. `verify.py:206-231`에서 stale()이 문구만 붙이는 것도 맞다.

### N5 — 확인
- `geom.py:68-79` mtime 비교, `geom.py:~107-110`에서 `dump()` RuntimeError를 JSON이 있으면 아무 표시 없이 삼킴. `mass_cg.py:120-126` 캐시 키 = 크기와 mtime.

### N7 — 부분
- `geom_1800.json`의 inputs가 `mVtol 3.3`이고 `mass_cg.json design_mVtol_g 3300`인 것은 맞다. 하지만 "mass_cg 목표를 computeDesign에서 읽기"는 이미 되어 있다(geom → mass_cg). 바꿔야 할 곳은 `geom.py DEFAULT_INPUTS`와 rev3 결정이다. 5.148 kg 스모크 값은 이 검증에서 다시 돌리지 않았다.

## 참고로 찾은 것 (감사에 없던 것, 판정 대상 아님)
- `geom_1800.json` inputs에 `printer: x1c, bedX/Y/Z 256`이 있다. REQUIREMENTS의 240 한계와 다르다. manifest는 `bed_limit 240`을 쓰므로 지금 당장 문제는 없지만, 두 값이 따로 있는 단일 원천 위반이다. 통합 담당이 확인할 것.

## 수정 반영 후 심각도 순서(제안)
high: N1, N2, N3, N4, cad-10(슬라이서 연결) · medium: cad-2, cad-3, cad-4, cad-5, N5, N6, N7, N8, N9, cad-9 · low: cad-1, cad-6, cad-11, cad-12, N10, N11 · 기각: N12(주장 자체가 틀림. "실측 미실시"는 cad-10에 합침)
