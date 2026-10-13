# 재감사 v2: 출력 · 체결 방식 (printing & fastening)

작성 2026-10-04 (v2). 이전 감사: `design/research/audit/printing.md`(16개 항목), `method_audit.md` "출력 (B)".
범위: 240 mm 출력물, 열압입 인서트(225~240 °C), 꽉 찬 보스, 슬라이서 설정, 시편, 나사 3종, 겉면에서 일직선 규칙.

**스냅샷 주의.** `design/cad/`, `design/modules/`, `design/build_guide.html`, `design/airframe_design.html`은 다른 워크플로가 지금 고치고 있어요.
아래 근거는 2026-10-04 20:30 무렵 읽은 값이에요. 이 감사에서는 아무 파일도 고치지 않았어요(읽기 전용 명령만 실행).
알려진 최근 상황: 훅 설치(`.claude/settings.json`, `tools/hooks/`), 사용 한도 때문에 워크플로 2개가 중간에 멈췄다가 재개됨, 무게 모델 추정 5.15 kg(목표 4.4 kg), M5015는 12S 필요.

## 0. 점검 명령과 결과

```
python tools/verify.py   →  PASS 11 · FAIL 2 · WARN 3 · RESULT: FAIL
  [FAIL] screw_audit — 나사 88개, 위반 27, 경고 38 (STALE: manifest 보다 오래됨)
  [PASS] driver_path_check — 나사 8개, 막힘 0 (STALE)
  [FAIL] mass_cg — 출력물 1718 g (목표 1400~1600), PLA 아닌 재료 LW 949 g (STALE)
  [PASS] manifest fits_bed (240 mm) — 54개 파트
  [WARN] computeDesign b=1800 — 추정 5.148 kg, 빨간 점검 3/66
```
`manifest.json` 직접 집계(파이썬, 읽기만):
- 재료: PLA 45 · **LW 8**(fus_shell_s0~s3, centre, tail, hatch_a/b; 작성 시각 15:04~18:45) · PETG 1(`_selftest_block`)
- 출력물 합계 2284 g(자체시험 블록 제외). LW 부품을 PLA 밀도로 바꾸면 **약 2530 g (추정)**
- 그룹별: 동체 783 · 주익 764 · 노드 391 · 꼬리 364 · 보조익 186 · 기어 38 g
- 바닥면에서 돌려 놓인 부품(rz ≠ 0): `wing_OR1`(32.5°), `wing_OL1`, `wing_OR3`(40°), `wing_OL3`
- 슬라이서 모디파이어 STL(`*__mod100.stl`)이 있는 부품: **꼬리 13개뿐**
- screw_audit: M3×8 70 · M3×12 8 · **M3×20 0** · 길이 모름 10

## 1. 요약

| 구분 | 이전 등급 | 지금 등급 |
|---|---|---|
| 출력·체결 방식 | **B** | **B−** |

**지금 등급 이유.** 문서 쪽은 크게 나아졌어요. 조립 설명서 3단계에 시편 T1~T6, 출력 동결 조건(G-B), 프로파일 A/B/C, 인두 225~240 °C, 슬라이서 재산출 표가 들어갔어요.
특히 "PrusaSlicer는 채움 0 %일 때 Solid infill threshold area를 적용하지 않는다"는 점을 소스 코드로 확인해 고쳐 적은 것은 이전 감사보다 정확해요.
하지만 CAD 산출물은 그만큼 따라오지 못했어요.
- 보스 모디파이어는 꼬리에만 있어요.
- 시편 STL이 없어요.
- 가로 인서트 구멍은 여전히 같은 지름이에요.
- 출력물 무게는 목표의 약 1.6배(추정)이고, 노드블록은 오히려 무거워졌어요(144 → 187 g/개).
- screw_audit 위반은 18 → 27개예요(STALE 결과).
- 슬라이서 설정이 5군데 넘게 서로 다르게 적혀 있어요.

판정 기준대로라면 "계획은 A−, 실행 상태는 C"라서 합쳐 B−로 봤어요.

### 이전 항목 상태표

| # | 이전 항목 | 이전 판정 | 지금 상태 |
|---|---|---|---|
| 1 | 단일 벽 + 모델링 리브 | 적절 | **유지(fixed 상태 유지)**, 단 설정 충돌은 새 항목 N1 |
| 2 | 슬라이서 설정 vs 보스 (속 빈 보스) | 높음 | **partial** |
| 3 | 출력물 무게 2.73 kg | 높음 | **partial / 노드는 regressed** |
| 4 | 출력 시간 197 h | 중간 | **partial** |
| 5 | 분할 ≤ 240 | 적절 | **partial**(대각 배치 4개, N2) |
| 6 | 혀 + 바깥 곧은 나사 | 중간 | **partial** |
| 7 | 전부 나사 vs 접착 | 중간 | **open(사용자 결정)**, 문서 정리는 fixed |
| 8 | 인서트 구멍 Ø4.2 | 적절 | **fixed**(T1 시편 계획) |
| 9 | 깊이 6.7 막힌 구멍 | 적절 | **fixed**(일부 경고 남음) |
| 10 | 챔퍼 1 mm | 경미 | **open**(문서로 영향만 설명) |
| 11 | 보스 Ø8 / 벽 1.6 | 적절 | **fixed**(일부 Ø9~12) |
| 12 | 인두 200~220 °C | 경미 | **fixed**(설명서) / REV2 문서는 그대로 |
| 13 | 세워 뽑는 날개의 가로 인서트 구멍 | 중간 | **partial**(시편만, CAD 미반영) |
| 14 | 방향 / 서포트, 오버행 검사 | 적절 | **open**(오버행 자동 검사 없음) |
| 15 | PLA 열·크리프 | 중간 | **partial** |
| 16 | 나사 3종 규칙 준수 | 중간 | **regressed**(위반 18 → 27, STALE) |

## 2. 이전 항목 재점검 (근거)

### 1. 단일 벽 + 모델링 리브 — 유지
- `design/cad/parts_wing.py:52-56`: `T_SKIN = 0.44`, 끝 리브 1.2, 웨브 0.9, 슬리브 1.2. 상단 설명(:21)은 "LW-PLA 발포 없음"이에요.
- `design/modules/assembly.js:258` 프로파일 A는 3DLabPrint식(벽 1, 상하 0, 채움 0 %, Even/Odd, 230 °C)이에요.
- 방식 자체는 그대로 적절해요. 다만 같은 부품에 다른 설정이 적혀 있어요 → N1.

### 2. 슬라이서 설정과 인서트 보스 — partial
- 고친 것(문서):
  - `assembly.js:257-262`에 프로파일 B(블록, 임계 면적 50~70 mm²)와 C(모든 보스에 Ø12 원기둥 모디파이어, 벽 3+, 채움 100 %)가 생겼어요.
  - "셸 프로파일(채움 0 %)에서는 임계 면적이 듣지 않는다"는 경고가 들어갔어요. 근거는 PrusaSlicer `LayerRegion.cpp`의 `fill_density.value > 0` 조건이에요([소스](https://github.com/prusa3d/PrusaSlicer/blob/version_2.8.1/src/libslic3r/LayerRegion.cpp#L888-L895)). 이전 감사 권장 1(임계 면적만으로 해결)은 셸 부품에는 **틀린 권장**이었고, 지금 문서가 그걸 바로잡았어요.
  - T2(보스 단면 자르기)가 시편 표에 있어요(`assembly.js:241`).
- 남은 것(CAD):
  - 모디파이어 STL은 `parts_tail.py:943-974`(`modifier_shape`, `export_modifier`)에만 있어요. `out/stl/*__mod100.stl` 13개는 전부 꼬리 부품이에요.
  - 주익(혀·패드 인서트 14곳 이상), 동체 이음 보스(`fus_common.py:729-765`, 보스 Ø12), 노드블록, 방화벽에는 모디파이어가 없어요. 설명서는 이 부분을 "CAD 담당에게 요청할 항목"(`assembly.js:264`)으로 넘겨 두었어요.
  - 모디파이어를 STL로 따로 내보내면 슬라이서에 불러올 때 위치가 어긋나는 문제가 알려져 있어요. "PrusaSlicer에서 모디파이어 STL을 디스크에서 불러오면 X·Y 오프셋을 두고 들어온다"([Prusa 포럼](https://forum.prusa3d.com/forum/prusaslicer/is-there-a-way-to-save-modifiers-or-copy-them-to-another-stl/), [이슈 #1802](https://github.com/prusa3d/PrusaSlicer/issues/1802)) → N3.
- 판정: **partial**(높음 유지).

### 3. 출력물 무게 — partial(노드는 regressed)
- 이전 2730 g(PLA 환산) → 지금 manifest PLA 환산 **약 2530 g (추정)**, computeDesign b=1800 출력물 **1711 g**(`fixes_calculator.md` 결과표). 두 값 모두 목표 1400~1600 g을 넘어요.
- `node_block_R`은 187.1 g(fill 0.5, `parts_nodes.py:547`)으로 이전 144 g보다 무거워졌어요. 설정은 "벽 5줄 + 자이로이드 45 %"(`parts_nodes.py:123`)예요. 이전 권장(셸 + 리브 + 인서트 패드로 60~80 g 줄이기)과 반대 방향이에요. 다만 rev3의 구조 보강(비틀림 경로, 관통 볼트)이 들어간 영향일 수 있어요.
- 꼬리는 모디파이어 포함 2줄 벽 + 10 % 채움으로 바뀌었어요(`parts_tail.py:70`). 이전 권장이 반영된 것으로 보여요.
- 무게가 PROGRESS 감사 1순위와 CHANGE_REQUESTS 5번(경량화)에 들어간 것은 맞아요. 다만 출력 동결 조건 "≤ 1600 × 1.05 = 1680 g"(`assembly.js:247`)을 지금 CAD로는 통과하지 못해요.
- 판정: **partial**. 노드블록 무게는 **regressed**.

### 4. 출력 시간 — partial
- `assembly.js:56` `shellGph: 11, blockGph: 20` 공식이에요. 3-2절에 PrusaSlicer CLI 재산출 절차와 빈 표가 생겼어요(`assembly.js:284-290`).
- 실제 슬라이스 결과는 아직 없어요. `print_list.html`(15:54)은 아직 LW-PLA·vase 기준으로 "LW 949 g · PLA 786 g"을 보여 줘요(`print_list.html:24,36`) → 낡은 산출물이에요.
- 판정: **partial**.

### 5. 분할 ≤ 240 — partial
- 54개 부품 모두 `bbox_print` ≤ 240이에요(최대 `ail_R2` 238.59). 다만 높이 238.6 mm는 240까지 여유가 1.4 mm뿐이에요.
- **새 문제**: `parts_wing.py:494-505`의 `best_rz()`는 여유가 가장 큰 각도를 고르기 때문에, 돌리지 않아도 들어가는 부품까지 베드 위에서 돌려요.
  - 예: `wing_OR1`은 기체 좌표 크기가 234.83 × 199 × 33.04라서 세웠을 때 바닥이 234.8 × 33으로 그냥 들어가요. 그런데 rz 32.5°로 내보냈어요.
  - REQUIREMENTS "대각 배치 금지"를 문서상 어기고, verify.py는 이를 잡지 못해요(`tools/verify.py:255-259`는 `fits_bed`만 봄). `cadlib.fits_bed`(`cadlib.py:340-366`)도 rz 회전을 허용해요.
- 판정: **partial** → N2.

### 6. 혀 + 바깥 곧은 나사 — partial
- 날개·노드 이음은 `iface_wing_node.py:11,40,113-117`(카운터보어 Ø6×3.2, 통과 Ø3.5, 맞닿는 면 0.4 릴리프)로 정리됐어요.
- 하지만 screw_audit 위반 27개 중 17개가 드라이버 경로 막힘이에요. 동체 이음 x160/320/479/716과 방화벽이 12~51 mm, 방화벽은 0 mm에서 막혀요.
- driver_path_check는 최근 실행(20:31)에서 **나사 8개(노드 캡)만** 검사했어요. 나머지 80개는 이번 실행의 근거가 아니에요.
- 판정: **partial**.

### 7. 전부 나사 vs 접착 — open(사용자 결정)
- 요구사항이 "접착 없이 전부 M3"로 고정됐어요(REQUIREMENTS). 설명서는 `guide.js:53-60 legacy()`로 옛 접착 문구를 바꾸고 "접착 없음 → 경화 대기 없음"(`assembly.js` 요약 카드)으로 정리했어요.
- 그런데 일정 모델에는 아직 "경화 nCure회"가 남아 있어요(`guide.js:79,94,116` `T.nCure`, 간트 "조립 + 경화"). 접착이 없으면 경화 대기도 없어야 해요 → 작은 불일치예요.
- 2호기용 "접착으로 바꿔도 되는 조인트" 목록은 아직 없어요(사용자 결정 사항이라 open 유지).

### 8. 인서트 구멍 Ø4.2 — fixed
- `cadlib.py:39` `INSERT_D = 4.2`. T1 시편(`assembly.js:240`)이 Ø4.0/4.1/4.2/4.3 × 세로·가로로 정의돼 있어요. 결과가 요구값과 다르면 CHANGE_REQUESTS에 적는다는 경로도 있어요.

### 9. 막힌 구멍 깊이 6.7 — fixed(경고 남음)
- `cadlib.py:41` `INSERT_DEPTH = 6.7`. 날개 서보 덮개는 "나사 끝이 인서트를 0.3 지나고 막힌 바닥까지 0.7"이라고 명시돼 있어요(`parts_wing.py:61`).
- screw_audit 경고: 방화벽 나사 4개 "나사 끝이 인서트 바닥보다 2.1~2.3 mm 더 들어감". 방화벽은 Ø3.5로 앞쪽이 뚫려 있어(`parts_fus_hatch.py:153`) 실제 문제는 아니에요. 다만 도구가 이 경우를 구분하지 못해 경고가 남아요.

### 10. 챔퍼 1 mm — open
- `cadlib.py:40` `INSERT_CHAMFER = 1.0`이고 REQUIREMENTS에도 고정돼 있어요. `assembly.js:300`은 "위쪽 약 1 mm 덜 물림(5.7 중 약 17 %)"이라고 영향만 적어 두었어요.
- 요구사항 값이라 바꾸려면 CHANGE_REQUESTS 항목이 필요한데 없어요. T1 시편에 "챔퍼 0.5" 변형을 넣어 실측으로 결정하는 게 맞아요.

### 11. 보스 Ø8 / 벽 1.6 — fixed
- `cadlib.py:43,130`: 보스 지름 7.4 + 0.6 = 8.0. 노드는 벽 ≥ 2(`parts_nodes.py:109,361`), 동체 이음 보스 Ø12(`fus_common.py:732`), 기어 Ø9(`parts_fus_internal.py:94`)예요.
- `insert_wall_ok`를 모듈별로 호출해요(`parts_wing.py:945`, `parts_tail.py:661,712-715`, `parts_small.py:183`, `fus_common.py:1014`).
- 남은 점: `method_audit.md`의 "보스 7.4 대 8 통일"은 상수 이름(`INSERT_BOSS_D = 7.4`)이 아직 실제 보스(8.0)와 달라 헷갈려요(경미).

### 12. 인두 온도 — fixed(설명서) / 원문서 남음
- `assembly.js:53` `ironT: [225, 240]`, 3-3절 제목 "PLA, 225~240 °C", 90 % 압입 후 평판으로 마무리(`assembly.js:299`)예요.
- `design/cad/REV2_REQUIREMENTS.md` H항은 아직 "~200–220 °C"예요(통합 담당 소유, rev3 때 정리 필요).
- 2025년 자료도 같은 범위예요. PLA 225~260 °C([InsertGuide 설치 온도](https://insertguide.com/guides/heat-set-insert-installation-temperature-3d-printed-parts/)), 출력 온도 + 10~20 °C, 약 225 °C([CNC Kitchen](https://www.cnckitchen.com/blog/tipps-amp-tricks-fr-gewindeeinstze-im-3d-druck-3awey)), 넣은 뒤 2~3분 식히기([Voron 인서트 가이드](https://voronldo.com/guides/voron-heatset-insert-guide/)).

### 13. 세워 뽑는 날개의 가로 인서트 구멍 — partial
- 시편 T1에 가로 구멍이 들어갔고, "인서트 구멍 티어드롭 금지, 가로 지름은 T1 결과"(`assembly.js:266`)라고 적혀 있어요.
- CAD에는 방향별 지름이 없어요. `cadlib.insert_hole`(`cadlib.py:118-126`)은 `print_axis` 인자 없이 항상 Ø4.2예요(`grep print_axis` 결과 없음).

### 14. 방향 / 서포트 — open
- 각 부품 메타에 출력 방향과 "서포트 없음"이 적혀 있어요. 하지만 45° 오버행 자동 검사는 여전히 없어요(`cadlib.py`, `tools/`에 overhang 검사 없음).

### 15. PLA 열·크리프 — partial
- 고친 것:
  - 밝은 색 PLA(`assembly.js:267`).
  - 방화벽에 "나일론 스페이서 5 + 알루미늄 열차단판 1"(`parts_fus_hatch.py:12`).
  - "과조임 금지, 나사고정제 금지"(`assembly.js:318,444`).
- 남은 것:
  - **조임 토크 값이 없어요**(`grep Nm/토크` → 서보 토크만 나옴).
  - 노화 때문에 인서트 강도가 떨어지는 것을 반영한 여유가 없어요 → N5.

### 16. 나사 3종 규칙 — regressed(STALE)
- `screw_audit.json`: 위반 27(이전 18). 길이 정보가 없는 나사 10개가 위반이에요(`fus_shell_s3` 4, `fus_gear_wedge_645` 2, `fus_firewall` 4). 카운터보어 없음 경고 6개도 있어요.
- `fus_firewall`은 코드상 M3×20(`parts_fus_hatch.py:11-12`)인데 기록에 길이가 빠져 있어서, 집계상 M3×20이 0개예요.
- 결과 파일이 manifest보다 오래돼(STALE) 확정 판정은 아니에요. 그래도 "숫자가 나빠졌다"는 신호예요.

## 3. 새 항목 (2025~2026 자료 + 현재 파일)

| # | 항목 | 심각도 | 바로 도구로 고칠 수 있나 |
|---|---|---|---|
| N1 | 슬라이서 설정이 5군데 이상에서 서로 다름 | **높음** | 일부(검사 스크립트) |
| N2 | 베드 위 돌림(rz) 4개, verify가 대각 배치를 못 잡음 | 중간 | **예** |
| N3 | 모디파이어 STL 따로 내보내기는 정렬 실수 위험 → 모디파이어 포함 3MF로 | 높음 | **예**(tools/에 새 스크립트) |
| N4 | 슬라이서 버전 고정 필요 (PrusaSlicer 3.0 알파가 외부 3MF 모디파이어를 조용히 무시) | 중간 | 일부 |
| N5 | PLA 인서트 노화 후 당김 강도 57~87 % 감소 → 시편 기준에 노화 여유 없음 | 중간 | 아니오(문서·시편) |
| N6 | 조임 토크 기준 없음 | 중간 | 아니오 |
| N7 | manifest에 LW 8개·PETG 1개가 남았는데 verify의 재료 점검은 STALE mass_cg에만 기대고 있음 | 중간 | **예** |
| N8 | `print_list.html`·`construction_note`가 낡은 내용 (LW·vase, "외피 0.8–1.2") | 낮음 | 일부(STALE 표시) |
| N9 | 셸 부품의 "꽉 찬 혀·패드"는 프로파일 A(채움 0)로는 속이 빔 — 보스뿐 아니라 패드 전체에 모디파이어 필요 | **높음** | 아니오(CAD) |

### N1. 슬라이서 설정 충돌 (높음)
같은 일반 PLA 셸 부품에 적힌 설정:

| 위치 | 설정 |
|---|---|
| `assembly.js:258` 프로파일 A | 벽 **1**, 채움 **0 %**, Even/Odd, **230 °C**, 레이어 0.25 |
| `assembly.js:259` 프로파일 B (블록) | 벽 3~4, 채움 25~40 %, **215~220 °C** |
| `airframe_design.html:207` `MAT.PLA.set` → 설명서 "재료" 표 | 단일벽, **210 °C**, 채움 0 % |
| `airframe_design.html:1618` (설명서에 그대로 나옴, `guide.js legacy()`는 Fusion 절만 자름) | "내부 웹은 CAD **0.1 mm 슬롯**", "slice gap closing radius 0.01", "맞댐면 높이 범위 수정자로 3층" — **CAD가 리브를 직접 모델링하는 지금 방식과 다른 옛 방식** |
| `parts_wing.py:528-531` 날개 셸 메타 | 벽 **4줄** (Arachne) + 자이로이드 **25 %** |
| `parts_wing.py:552` 보조익 | 벽 2줄 + 채움 8 % |
| `parts_tail.py:70` 꼬리 조인트 | 벽 2줄 + 채움 10 % + modifier 100 % |
| `parts_nodes.py:123` 노드블록 | 벽 **5줄** + 채움 **45 %** (설명서 프로파일 B는 3~4 / 25~40 %) |

- 날개를 프로파일 A로 뽑으면 혀·패드·홈 벽이 속 빈 채로 나와요(N9). 날개 메타대로 뽑으면 이음부는 꽉 차지만 무게 계수(fill 1.0)와 시간 추정이 달라져요.
- 출력 온도도 210 / 215~220 / 230 °C 세 가지예요. 이 값은 인서트 온도(출력 + 10~20 °C) 기준에도 영향을 줘요.
- 권장:
  1. 프로파일 원본을 **한 곳**에 둬요. 예: `design/print/profiles/*.ini`(PrusaSlicer 내보내기)와 부품 → 프로파일 표 JSON.
  2. CAD 메타와 설명서는 그 파일을 읽기만 해요. computeDesign → geom → CAD로 흐르는 "숫자는 한 곳에서" 원칙(CLAUDE.md 8장)을 슬라이서 설정에도 적용하는 거예요.
  3. 낡은 `airframe_design.html` 1618 근처 표는 통합 담당에게 삭제를 요청해요.

### N2. 대각 배치 금지 검사 빠짐 (중간)
- REQUIREMENTS "출력물 최대 240 × 240 × 240 mm(대각 배치 금지)"인데, `cadlib.fits_bed`와 `parts_wing.best_rz`가 회전을 허용해요. manifest의 `wing_OR1/OL1/OR3/OL3`은 rz = 32.5~40°예요.
- 실제로는 돌리지 않아도 들어가요(OR1 바닥 234.8 × 33). 그래도 지금 verify는 "rz ≠ 0이어야만 들어가는 부품"이 생겨도 PASS를 줘요.
- 권장(도구만으로 가능):
  - `tools/verify.py`의 manifest 점검에 "rz ≠ 0이면 WARN, rz = 0 상태의 크기 > 240이면 FAIL"을 추가해요. 부품 메타에 rz 0일 때의 크기가 없으면 `tried` 값을 manifest에 남기라고 통합 담당에게 요청해요.
  - 높이 여유 1.4 mm(보조익 238.59)도 WARN 기준(예: > 238)으로 표시해요.

### N3. 모디파이어는 STL 따로가 아니라 3MF 안에 (높음)
- 지금 꼬리는 `<파트>__mod100.stl`을 따로 내보내요. PrusaSlicer는 디스크에서 불러온 모디파이어를 오프셋해서 넣는다는 보고가 있어 사람이 위치를 다시 맞춰야 해요([Prusa 포럼](https://forum.prusa3d.com/forum/prusaslicer/is-there-a-way-to-save-modifiers-or-copy-them-to-another-stl/)).
- PrusaSlicer 2.6에서는 원기둥 모디파이어로 벽 수를 늘리면 채움 안에 엉뚱한 벽이 생기는 문제도 있었어요([이슈 #10489](https://github.com/prusa3d/PrusaSlicer/issues/10489), 닫힘). → 모디파이어에는 "벽 수"보다 **채움 100 %(솔리드)**를 주는 쪽이 안전해요. 지금 `parts_tail.py`의 방식(채움 100 %)이 맞아요.
- 업계 권장도 같아요. "구멍 안감(hole liner) 형상을 부품과 함께 CAD에서 그려 모디파이어로 불러온다"([Bambu 포럼 — 구멍 벽 두께](https://forum.bambulab.com/t/set-hole-wall-thickness/251697), [Bambu 포럼 — 국부 벽 두께](https://forum.bambulab.com/t/change-wall-thickness-locally-in-bambulab-studio/17393)).
- PrusaSlicer 3MF는 `Metadata/Slic3r_PE_model.config`에 볼륨 종류(modifier)와 볼륨별 설정을 담아요([PrusaSlicer 3MF 저장](https://help.prusa3d.com/article/saving-projects-as-3mf_1773), [이슈 #15694](https://github.com/prusa3d/PrusaSlicer/issues/15694)).
- 권장: `tools/make_print_3mf.py`(새 스크립트)를 만들어요.
  - 입력: `out/stl/<파트>.stl`과 인서트 좌표(`hardware_detail`, 이미 manifest에 있음).
  - 처리: 보스·패드마다 Ø12 원기둥(또는 `__mod100.stl`)을 **같은 좌표계**에 modifier 볼륨으로 넣고, 볼륨 설정 `fill_density=100%`를 붙여 3MF로 묶어요.
  - CAD 담당이 꼬리 외 모듈에 모디파이어를 추가할 때까지는 인서트 좌표만으로 원기둥을 자동 생성할 수 있어요. 도구라서 공용 파일을 건드리지 않아요.

### N4. 슬라이서 버전 고정 (중간)
- 2026-09 보고에 따르면, PrusaSlicer 3.0.0-alpha11은 `Application` 메타가 "PrusaSlicer-2.x"가 아닌 외부 3MF에서 `Slic3r_PE_model.config`의 볼륨 종류를 **아무 메시지 없이 무시**해요(음수 볼륨을 솔리드로 슬라이스, 종료 코드 0). 2.9.6은 정상이에요([이슈 #15694](https://github.com/prusa3d/PrusaSlicer/issues/15694)).
- OrcaSlicer 2.3.x는 3MF 가져오기 보안 수정과 기능별 유량 조절을 추가했어요([OrcaSlicer v2.3.2](https://github.com/OrcaSlicer/OrcaSlicer/releases/tag/v2.3.2)).
- 권장:
  - 기준 슬라이서와 버전을 고정해요(예: PrusaSlicer 2.9.x).
  - N3의 3MF는 `Application`을 2.x 형식으로 적어요.
  - 슬라이스 뒤 G-code 미리보기나 `; filament used`로 보스 층이 꽉 찼는지 자동으로 비교해요. 예: 모디파이어를 켠 것과 끈 것의 무게 차이가 0이면 FAIL.

### N5. 인서트 노화 여유 (중간)
- 2025년 드론 암 PLA + 황동 열압입 인서트 연구:
  - 당김 강도가 1년 자연 노화 뒤 433 → 113 N(**−74 %**)이었어요.
  - 인공 노화(5~40 °C 열사이클, 습도 25~80 %, UV) 뒤 −71~87 %였어요.
  - 최적 조건 시편도 624 → 179~269 N이었어요([PMC12156079, 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC12156079/)).
- 지금 T5 합격 기준은 "클램프 인서트 극한 하중 × 1.5"(`assembly.js:238,244`)로, 새 출력물 기준이에요. 노화 계수를 쓰면 같은 인서트가 1년 뒤 기준 아래로 떨어질 수 있어요(**추정**: 0.26~0.43배).
- 권장:
  - 붐 클램프·노드처럼 비행 안전에 걸린 인서트는 T5 기준을 "극한 × 1.5 ÷ 노화 계수(예: 0.4)"로 올리거나, 인서트 수를 늘려요.
  - 비행 로그 점검 주기에 "인서트 헛돎·들뜸 확인"을 넣어요.
  - 이 연구는 우리 형상과 조건이 달라서 계수는 **추정**이에요. 우리 시편을 차 트렁크 열사이클에 1~2주 둔 뒤 다시 시험하면 가장 확실해요.

### N6. 조임 토크 기준 (중간)
- 설명서는 "과조임 금지"만 적고 숫자가 없어요.
- 2025 자료도 PLA 인서트에는 "보편적인 토크 값은 없고, 실제 형상 시편으로 헛돎·갈라짐이 나는 값을 찾아 그 아래로 정하라"고 해요([InsertGuide 토크](https://insertguide.com/heat-set-insert-torque-range-reference-for-3d-printed-parts/)).
- PLA는 머리 아래 압축 크리프로 7일에 약 3 % 체결력이 줄었다는 보고가 있어요([InsertGuide FAQ](https://insertguide.com/engineering-faq/)). 와셔·넓은 받침면을 권장해요.
- 권장:
  - T1·T4에 "작은 토크 드라이버로 헛돎 토크 측정 → 사용 토크 = 측정값의 약 30~40 %(추정)"를 추가해요.
  - 카운터보어 Ø6.0 안에서 머리가 얇은 PLA 0.44 외피를 직접 누르지 않는지(패드 ≥ 2.0, 날개 메타 "머리 밑 바닥 2.0" 확인됨) 유지해요.

### N7. 재료 점검이 STALE 결과에만 기댐 (중간)
- `manifest.json`(지금 것)에 LW 8개·PETG 1개가 있어요. 그런데 verify는 이걸 `mass_cg.json`(STALE)으로만 알려 줘요. 도구가 다시 돌기 전에는 "현재 manifest의 재료 위반"이 FAIL로 드러나지 않아요.
- 권장: `tools/verify.py`의 manifest 점검에 "`_`로 시작하지 않는 부품의 material ≠ PLA → FAIL"을 추가해요(읽기 전용, 도구만 수정).

### N8. 낡은 출력 산출물 (낮음)
- `design/cad/print_list.html`(15:54)은 LW-PLA·vase·"LW 949 g"을 보여요.
- `cadlib.py:65` `CONSTRUCTIONS["shell"]`은 "외피(0.8–1.2)"라고 적혀 있어 manifest `construction_note`에 그대로 들어가요. 실제 `T_SKIN`은 0.44예요.
- 권장: verify에 "`print_list.html`이 manifest보다 오래되면 STALE WARN"을 추가해요. 문구 수정은 통합 담당에게 요청해요.

### N9. 셸 부품의 꽉 찬 혀·패드 (높음)
- 날개 C·OR 조각은 혀·패드·홈 벽·서보 프레임을 "꽉 참"으로 모델링하고, 무게도 fill 1.0으로 계산해요(manifest `wing_*` fill 1.0).
- 하지만 설명서 프로파일 A(벽 1, 채움 0)로 뽑으면 이 덩어리들은 바깥 1줄만 나오고 속이 비어요. 모디파이어 C는 "보스마다 Ø12"라서 혀 전체(나사 2개 사이)와 패드는 덮지 못해요.
- 권장:
  - 셸 부품의 꽉 찬 영역 전체를 모디파이어 볼륨으로 내보내요. 날개 모듈의 혀·패드 솔리드를 그대로 쓰면 돼요(꼬리 `modifier_shape`가 이미 "혀/소켓/혼 띠"를 포함 — `parts_tail.py:974`).
  - 또는 셸 부품에도 날개 메타처럼 벽 4줄 + 채움 25 %를 쓰고 무게 계수를 고쳐요.
  - 어느 쪽이든 N1처럼 한 곳에서 정해요. T2 시편은 보스뿐 아니라 혀 단면도 잘라 봐야 해요.

## 4. 2025~2026 현행 관행과 비교 (짧게)

| 관행 | 출처 | 우리 상태 |
|---|---|---|
| PLA 인서트 225~260 °C, 90 % 압입 뒤 평판으로 마무리, 2~3분 식힘 | [InsertGuide](https://insertguide.com/guides/heat-set-insert-installation-temperature-3d-printed-parts/), [CNC Kitchen](https://www.cnckitchen.com/blog/tipps-amp-tricks-fr-gewindeeinstze-im-3d-druck-3awey), [Voron 가이드](https://voronldo.com/guides/voron-heatset-insert-guide/) | 맞음(식힘 시간은 없음 — 추가 권장) |
| 열을 주는 인서트가 미리 낸 나사산보다 강함 | [Springer 2025 챕터](https://link.springer.com/chapter/10.1007/978-981-96-1647-3_15) | 맞음 |
| 보스 둘레 국부 강화는 모디파이어, 모디파이어는 CAD에서 함께 그림 | [Bambu 포럼](https://forum.bambulab.com/t/set-hole-wall-thickness/251697), [PrusaSlicer #10489](https://github.com/prusa3d/PrusaSlicer/issues/10489) | 꼬리만 |
| 실물 시편으로 구멍 지름·토크 결정 | [InsertGuide 토크](https://insertguide.com/heat-set-insert-torque-range-reference-for-3d-printed-parts/), [CNC Kitchen 데이터시트 시험](https://www.cnckitchen.com/blog/are-our-heat-set-insert-datasheets-wrong) | 계획만(T1~T6), 시편 STL 없음 (CHANGE_REQUESTS 4 미착수) |
| 노화·열사이클 뒤 강도 감소 반영 | [PMC12156079](https://pmc.ncbi.nlm.nih.gov/articles/PMC12156079/) | 없음 |
| 슬라이서 버전 고정, 프로젝트(3MF)에 설정 포함 | [PrusaSlicer 3MF](https://help.prusa3d.com/article/saving-projects-as-3mf_1773), [#15694](https://github.com/prusa3d/PrusaSlicer/issues/15694) | 3-2절에 "버전·프로파일 보관" 문구만 |
| 일반 PLA 단일 벽 + 모델링 내부 구조, 230 °C | [3DLabPrint PrusaSlicer](https://3dlabprint.com/faq/prusaslicer/) | 맞음(N1의 충돌만 정리) |

## 5. 우선 할 일

1. **(CAD·통합)** 셸 부품의 보스·혀·패드 모디파이어 볼륨을 꼬리 방식으로 모든 모듈에 추가해요(N9, 이전 2). 슬라이서 프로파일 원본을 하나로 정해요(N1).
2. **(도구, 지금 가능)**
   - `tools/verify.py`에 manifest 재료 ≠ PLA FAIL(N7), rz ≠ 0 WARN과 높이 > 238 WARN(N2), print_list STALE WARN(N8)을 추가해요.
   - `tools/make_print_3mf.py`로 인서트 좌표 → 모디파이어 3MF를 만들어요(N3, PrusaSlicer 2.9.x 형식, N4).
3. **(CAD 점검 담당)** screw_audit·driver_path·mass_cg를 다시 돌려 STALE을 없애요. 길이 없는 나사 10개(동체 s3·쐐기·방화벽)에 `screw_len`을 기록해요(16).
4. **(시편)** CHANGE_REQUESTS 4번 시편 STL 세트를 만들어요. T1에 챔퍼 0.5 변형(10)과 헛돎 토크 측정(N6)을 추가해요. T5에는 노화 여유(N5)를 넣어요.
5. **(무게)** 노드블록 187 g → 셸 + 리브 + 패드로 줄여요. 슬라이서 재산출로 1680 g 동결 조건을 확인해요(3, 4).

## 6. 이번 감사에서 실행한 명령 (모두 읽기 전용)
- `python tools/verify.py` → RESULT: FAIL (위 0장)
- manifest·screw_audit·driver_path_check JSON 집계(python, 파일 쓰지 않음)
- `grep`: cadlib/parts_*/fus_common/assembly.js/guide.js/airframe_design.html/print_list.html
