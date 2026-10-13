# 출력·체결 감사(printing.md) 반증 검증

- 검증 대상: `design/research/audit/v2/printing.md`의 결과 JSON(P2~P16, N1~N9)
- 검증 시각: 2026-10-04 약 20:45. 파일 시점: `design/cad/out/manifest.json` 20:40, `screw_audit.json` 20:38, `screw_audit_fus_internal.json` 20:41
- 주의: CAD 워크플로가 아직 돌고 있어서, 감사를 쓴 뒤에 결과 파일이 다시 만들어졌다. 그래서 몇몇 숫자는 감사가 틀렸다기보다 **스냅샷이 바뀐 것**이다. 아래에서 둘을 나눠 적는다.
- 방법: 파일과 줄 번호를 직접 열어 보고, `tools/verify.py --only design`을 실행하고(RESULT: PASS, WARN 3), 웹 출처 2개를 직접 열었다.

## 요약

| id | 판정 | 한 줄 |
|---|---|---|
| P2 | **확인** | mod100 STL 13개가 전부 tail_*. `modifier_shape`는 parts_tail.py에만 있음 |
| P3 | **확인(숫자 정정)** | manifest PLA 환산 합계가 지금은 약 2290 g(2530 아님). node_block 187.1 g, fill 0.5 확인. "이전 144 g"은 근거 파일을 찾지 못함 |
| P4 | 확인 | shellGph 11, print_list.html의 LW 949 g, vase 확인 |
| P5/N2 | **확인(이유 보강)** | 바닥 한계 = BED 250 − 2×MARGIN 5 = 240. OR1은 rz=0일 때 여유 5.2 mm로 들어가는데, best_rz가 여유를 최대로 하려고 32.5°를 고름 |
| P6 | **확인(개수 정정)** | 막힘 근거는 `screw_audit.json`이 아니라 `screw_audit_fus_internal.json`에 있음. 막힌 나사 14개(+해치 쪽 2개 = 16개)이고 x716은 없음. 기본 screw_audit은 지금 access_check를 하지 않음(done False) |
| P7 | **반증 → 사실상 fixed** | `T.nCure`가 `assemblyStepHours`에서 계산되는데 STEPS_H의 경화 칸이 전부 0 → nCure = 0. 남은 것은 표에 '경화 0회'라는 문구와 fallback 6뿐 |
| P8 | 확인 | cadlib.py:39 INSERT_D 4.2 |
| P9 | 확인 | cadlib.py:41 깊이 6.7, parts_fus_hatch.py:153 관통 |
| P10 | 확인 | cadlib.py:40 챔퍼 1.0, assembly.js:300 "17 %" |
| P11 | 확인(줄 번호 정정) | Ø8은 cadlib.py:**129** `insert_boss(d=INSERT_BOSS_D+0.6)`, 7.4는 :43 |
| P12 | 확인(경로 정정) | REV2_REQUIREMENTS.md는 `design/cad/REV2_REQUIREMENTS.md`(:10 H항 "~200–220 °C") |
| P13 | 확인 | cadlib.insert_hole에 print_axis 인자 없음 |
| P14 | 확인 | cadlib.py, design/cad/tools, tools 어디에도 "overhang" 없음 |
| P15 | 확인 | parts_fus_hatch.py:10-12 나일론 스페이서와 알루미늄 열차단판 |
| P16 | **판정 변경: regressed → partial** | 지금 screw_audit(20:38)은 위반 **6**, M3x8 70 / M3x12 8 / **M3x20 4**(방화벽) / unknown **6**. 방화벽 길이는 이미 기록됨. 남은 것은 fus_shell_s3 4개와 fus_gear_wedge_645 2개 |
| N1 | 확인 | 230 °C(A), 215~220 °C(B), airframe_design.html:207 210 °C·벽3·20 %, :1618 "0.1 mm 슬롯", parts_wing 벽4+25 %, parts_nodes 벽5+45 % |
| N3 | 보류(약한 근거) | 포럼 글 2개는 URL이 없어 이 검증에서 확인하지 못함. 방향(3MF로 묶기)은 assembly.js:264도 같은 권고라 타당 |
| N4 | 확인(정정) | 이슈에서 실제로 보인 것은 **negative volume**이 무시된 사례(producer 문자열이 PrusaSlicer-≤2.99.1이 아닐 때). modifier도 같은 경로라는 것은 추론 |
| N5 | **확인(숫자 정정)** | 1년 자연노화 감소율은 시료에 따라 **45~74 %**(433→113 N = 74 %). "57~87 %"는 출처와 맞지 않음 |
| N6 | 확인 | assembly.js에 인서트 조임 Nm 값 없음 |
| N7 | 확인(개수 정정) | 비PLA는 LW **6**(fus_shell_* 6개), PETG 1(`_selftest_block`, 제외 대상). verify.py에는 manifest material 점검이 없고 mass_cg(STALE)로만 봄 |
| N8 | 확인 | print_list.html:24 LW/vase, cadlib.py:65 "외피(0.8–1.2)"가 manifest construction_note로 그대로 나감(wing_OR1) |
| N9 | 확인 | parts_wing.py:528-530은 "혀·패드… 꽉 참"이고 벽4+25 %를 전제로 함. 반면 assembly.js:258 프로파일 A는 벽1·0 %. 서로 모순 |

## 항목별 근거와 정정

### P2 (확인)
`design/cad/out/stl/*__mod100.stl`은 13개로 모두 `tail_*`이다. `grep modifier_shape|mod100 design/cad/*.py`의 결과는 `parts_tail.py` 하나뿐이다. 날개·동체·노드·방화벽에는 modifier 볼륨이 없다. 심각도 high를 유지한다.

### P3 (확인, 숫자 정정)
manifest에서 '_' 접두 부품을 빼고 합하면 est_mass_g는 2078 g, PLA 1.24로 바꾸면 **약 2292 g(추정)**이다. 감사의 2530 g은 그보다 앞선 스냅샷 값으로 보인다. 어느 쪽이든 동결 조건 1680 g(assembly.js:247, 1600×1.05)을 넘는다. node_block_R은 187.1 g, fill 0.5(parts_nodes.py:547)로 확인했다. "이전 144 g"의 출처는 method_audit.md에서 찾지 못했으니 근거에서 빼거나 출처를 달 것.

### P5/N2 (확인)
cadlib.py:37-38에 `BED=250`, `MARGIN=5`가 있어 한계는 240이다. wing_OR1의 bbox_datum은 234.83×199×33.04이고, 출력 방향(X축 90°)에서 rz=0이면 234.8 / 33 / 199 → 여유 5.2 mm로 들어간다. best_rz(parts_wing.py:494-505)는 여유가 최대인 각도를 고르므로 32.5°를 골랐다(OR3 40°, OL1 35°, OL3 40°). REQUIREMENTS.md:20 "대각 배치 금지"를 어긴다. verify.py:255-259는 fits_bed만 본다. 고치는 방법은 타당하다.

### P6 (확인, 정정)
- 근거 파일: `screw_audit_fus_internal.json`(20:41, access_check done=True). 기본 `screw_audit.json`(20:38)은 access_check `{'done': False}`라서 막힘 정보가 없다.
- 막힘: x160 3개(33~51 mm), x320 3개(12~43 mm), x479 2개(21 mm), firewall 4개(0 mm) = **12개**. 여기에 fus_shell_s3#3/#4(해치에 4 mm에서 막힘) 2개가 더 있다. 감사가 적은 "x716"과 "17개"는 지금 파일에 없다.
- driver_path_check.json은 n_screws 8개(node cap)로 확인했다.

### P7 (반증)
guide.js:79 `T.nCure = SH.length ? SH.filter(q => q[2]).length : 6`이고, SH = `root.assemblyStepHours`(assembly.js:810)다. STEPS_H(assembly.js:501)의 셋째 값은 12개 모두 0이다. build_guide.html에서 assembly.js(약 2830줄)가 guide.js(약 5312줄)보다 먼저 로드되므로 nCure = 0이고 일정에 경화 대기가 들어가지 않는다. 남은 것은 표시 문구('경화 0회')와 fallback 6뿐이라 low/cosmetic이다. 상태는 fixed(문구 정리만 남음)로 바꾼다.

### P11 (줄 번호 정정)
`insert_boss(... d=INSERT_BOSS_D + 0.6)`는 cadlib.py:129, `INSERT_BOSS_D = 7.4`는 :43이다.

### P12 (경로 정정)
`design/cad/REV2_REQUIREMENTS.md:10` H항: "soldering iron ~200–220 °C for PLA". 내용은 맞다.

### P16 (regressed → partial)
현재 screw_audit.json: n_violations **6**, counts_by_length `M3x8 70, M3x12 8, M3x20 4, unknown 6`. fus_firewall은 이미 M3x20 4개로 기록됐다. 남은 위반은 fus_shell_s3#3~6(4개)과 fus_gear_wedge_645#1~2(2개)의 길이 누락뿐이다. 감사의 "27, unknown 10, M3x20 0"은 지난 스냅샷 값이다. 지금 이 파일에는 STALE이 붙지 않는다(manifest 20:40와 2분 차이라 verify 기준으로는 STALE일 수 있음. 재실행 후 다시 볼 것). 막힘 위반은 fus_internal 파일 쪽에 16개 있다(P6).

### N1 (확인)
- assembly.js:258 A: 230 °C, 벽1, 0 %
- :259 B: 벽3~4, 25~40 %, 215~220 °C
- airframe_design.html:207 PLA: 210 °C, 벽3, 20 %
- :1618 "내부 웹은 CAD 0.1 mm 슬롯으로"
- parts_wing.py:529 벽4 + 25 %
- parts_nodes.py:123 벽5 + 45 %

5곳 넘게 서로 다르다. high를 유지한다.

### N3 (보류)
"Prusa 포럼", "PrusaSlicer #10489", "Bambu 포럼"에는 URL이 없어 규칙(웹 주장에는 URL)에 맞지 않는다. 결론(3MF에 modifier를 같이 넣기)은 N4 이슈와 assembly.js:264 권고로도 뒷받침되지만, 이 항목의 근거로는 URL을 보충해야 한다.

### N4 (확인, 정정)
https://github.com/prusa3d/PrusaSlicer/issues/15694 (2026-09-02, 3.0.0-alpha11): `Slic3r_PE_model.config`의 볼륨 종류가 producer가 `PrusaSlicer-≤2.99.1`이 아니면 무시된다. 실제로 보인 것은 NegativeVolume이 솔리드로 슬라이스된 사례이고, 2.9.6은 정상이다. 그래서 "외부 툴 3MF의 modifier도 무시될 수 있음"은 추론이다. 대책(2.9.x 고정, 또는 producer 문자열 지정, 무게 비교 점검)은 타당하다.

### N5 (확인, 숫자 정정)
https://pmc.ncbi.nlm.nih.gov/articles/PMC12156079/ : 1년 자연노화(약 20 °C)에서 당김 강도 감소는 시료 IV 433→113 N(**74 %**), 시료 XII 624→345 N(**45 %**)이다. 인공노화(AP-I 열사이클)는 약 70 %다. "57~87 %"를 "45~74 %(1년 자연노화), 인공 최대 약 70 %"로 고칠 것. 노화계수 0.4는 추정이라고 명시한 것은 적절하다.

### N7 (개수 정정)
manifest 재료: PLA 45, LW 6(fus_shell_s0~s3, centre, tail), PETG 1(_selftest_block). "LW 8"이 아니라 6이다.

## 감사 파일에 반영할 정정 목록
1. P7: open → fixed(문구 '경화 0회'와 fallback 6만 정리).
2. P16: regressed → partial. 현재 위반 6, unknown 6, M3x20 4.
3. P6: 막힘 근거 파일은 screw_audit_fus_internal.json. 막힌 개수 12(+해치 2), x716 삭제.
4. P3: PLA 환산 약 2290 g(추정, 20:40 manifest). '이전 144 g' 출처 보충 또는 삭제.
5. N5: 감소율 45~74 %.
6. N7: LW 6.
7. N4: "negative volume에서 확인, modifier는 추론"으로 표현.
8. N3: 포럼 출처 URL 보충. 보충 전까지는 근거 약함.
9. P11: 줄 번호 cadlib.py:129 / :43. P12: 경로 design/cad/REV2_REQUIREMENTS.md.
