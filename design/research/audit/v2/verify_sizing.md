# 반박 검증: `v2/sizing.md` (사이징·무게 방법)

작성 2026-10-04. 검증 담당(감사 작성자와 다른 사람). 감사 파일과 설계 파일은 고치지 않았다.
방법: 감사가 인용한 줄을 `design/airframe_design.html`(1723줄, 지금 스냅샷)에서 직접 확인하고, `computeDesign`·`autoMass`를 node로 따로 불러 숫자를 다시 계산했다(스크래치 사본, KCAL만 바꾼 경우 포함). `python tools/verify.py`는 전체와 `--no-cad` 두 번 돌렸다.
다른 워크플로가 같은 파일을 고치는 중이라 줄 번호와 숫자는 이 시점 기준이다.

## 0. 결론

- 숫자는 거의 모두 다시 나왔다. 4.4 kg 입력에서 추정 5.148 kg, T/W 2.95, 호버 스로틀 0.34, Vs 11.54, 날개하중 104, 12S 2600 mAh 755 g, 호버만 10.7분, autoMass 닫힘 6.7 kg(여유 0 %이면 5.6 kg), 6.7 kg에서 T/W 1.94, 6S에서 T/W 1.26, 성장 계수 0.378이 모두 같다. KCAL 0.973을 넣으면 4.919 kg, 닫힘 6.3 kg, 5.2 kg이 나오고, KCAL 1.77을 넣으면 6.305 kg, 닫힘 8.95 kg, T/W 1.45, Vs 16.5가 나와 감사 값과 같다.
- 기각한 지적은 없다. 다만 아래 네 가지는 고쳐야 한다.
  1. **N6:** "verify.py가 PASS"라는 말은 `--no-cad`(Stop 훅이 쓰는 방식)에서만 맞다. 전체 `verify.py`는 **RESULT: FAIL**이다. `mass_cg` 점검이 LW 949 g과 출력물 1718 g(목표 1400~1600 g 밖)을 잡아내고, `screw_audit`도 FAIL이다.
  2. **N2:** 실속 10 m/s를 지키는 최대 무게는 모델 기준 **약 3.3 kg**이다. 모델 CLmax가 1.25이기 때문이다(4.4 × (10/11.54)² = 3.30). 감사가 쓴 3.1~3.2 kg은 모델보다 낮은 CLmax 1.16~1.2를 넣은 값이다. 또 비교 기체 Loong 170도 실속이 14 m/s다(`vtol_docs/vtol_dataset.json`). 그래서 "실속 약 10 m/s"와의 충돌은 약한 근거다. 충돌의 핵심 근거는 무게 쪽(여유 0 %로도 5.2 kg)이다.
  3. **V1:** `fixed` 대신 **`partial`**이 맞다. 12S는 REQUIREMENTS에도 DECISIONS에도 없다(grep 0건). 그런데 6S에서는 T/W가 1.26이다. 또 여유 10 % 닫힘 무게에서는 T/W가 1.94로 2.0 기준 아래다.
  4. **N1:** 대안 숫자(2730 g → 6.30 kg)도 STALE인 옛 CAD 결과에서 나왔다. 그 결과는 `design_mVtol_g` 3300 기준이고 manifest보다 오래됐다. 따라서 6.30 kg과 8.95 kg은 **시나리오(추정)**로만 써야 한다. 확정 하한처럼 쓰면 안 된다. 지적 자체(631~633행 주석이 LW가 섞인 값을 "일반 PLA 기준"이라 적음)는 확인됐다.
- 등급 C에는 동의한다.

## 1. 항목별 판정

| id | 감사 상태 | 판정 | 확인한 근거 / 고칠 점 |
|---|---|---|---|
| S1 | partial | **확인** | 1677행 `MTOW ≈ 5.0 kg × (b/1800)^2.51 (상용기는 날개하중이 훨씬 큼)`. 외삽 경고는 없다. 1696행 힌트에는 "1.5~2.5 m 데이터 1기뿐" 경고가 있다. 비교표는 grep으로 찾지 못했다. |
| S2 | partial | **확인** | 271행 `chord:235`, 485행 `Vcr = 1.7·Vs`, 737행 `LD:8`, 835행 실속 ≤ 12 검사. `aero_summary.md` 3행은 시위 245, 3.3 kg 기준이다. node 결과 Vcr은 4.4 kg에서 19.6, 6.7 kg에서 24.2로 감사와 같다. |
| S3 | fixed | **확인** | 837행 `≤ 110 g/dm²`. node 결과 104 / 122 / 158 g/dm². |
| S4a | fixed | **확인** | 205행 주석 "LW 는 비교용으로만". 다만 사본 `design_core.js`에는 LW가 그대로 있다(N7). |
| S4b | partial | **확인** | node 결과 mVest 5.148 kg, 배터리 755.3 g. 둘을 빼면 4.393 kg이다. |
| S4c | open | **확인** | 시편 실측 기록이 없다. |
| S4d | open | **확인** | `aero_summary.md` 3행 "시위 245 mm, VTOL 3.3 kg". |
| S5 | fixed | **확인** | 635행 `skinT` 하한 0.42, 725행 `(b/1800)**2` 축척. |
| S6a | open | **확인** | `airframe_design.html`에서 "제약 선도"와 "constraint"를 grep하면 0건이다. REQUIREMENTS 28~30행에는 무게·T/W·실속만 있고 내구 시간이나 페이로드는 없다. |
| S6b | partial | **확인** | 816행 `margin||1.10`. 항목별 여유는 없다. |
| V1 | fixed | **고침 → partial** | T/W 2.95 / 2.52 / 1.26(6S) / 1.94(6.7 kg)는 다시 나왔다. 하지만 12S 전제가 기준 문서에 없고, 기본값 `cells:0`이 자동으로 12셀을 고른다. REQUIREMENTS 17행에도 "전압은 제조사 사양으로 확인"이라고만 적혀 있다. 12S를 문서화하고 추력을 실측하기 전에는 fixed로 볼 수 없다. |
| N1 | new, high | **확인 (숫자는 시나리오로 낮춰 씀)** | `mass_cg.json` (16:16, manifest 20:37보다 오래됨): LW 949.0 + PLA 768.8 = 1717.8 g, `printed_if_all_PLA_same_geometry_g` 2730.1, `design_mVtol_g` 3300. 632행 주석은 "일반 PLA 기준 출력물 약 1.7 kg"이라고 적는다. `fixes_calculator.md` 13행도 "CAD 추세 약 1.7 kg에 맞춤"이다. 이 CAD는 rev2 이전의 3.3 kg 형상이므로 2730 g도 기준값이 될 수 없다. 6.30 kg과 8.95 kg은 "같은 옛 형상을 전부 PLA로 뽑을 때"의 추정이다. |
| N2 | new, high | **확인 (근거 일부 고침)** | 무게 쪽: 출력물을 1.5 kg 수준으로 줄여도(KCAL 0.973) 추정 4.92 kg, 닫힘 6.3 kg, 여유 0 %로도 5.2 kg이다. 요구 4.4 kg(여유 포함)에 닿지 못하므로 확인. 실속 쪽: 최대 무게는 3.3 kg으로 고친다. "약 10 m/s"는 허용 폭이 정해지지 않은 요구이고, VTOL은 활주 실속이 덜 중요하다(Loong 170 실속 14 m/s). 그러므로 "해가 없다"의 근거는 무게 하나로 충분하다. 선택지 A~D의 결과 값은 모델 추정이다. |
| N3 | new, high | **확인** | 737행 `hoverS:120, cruiseMin:20, LD:8, packWhkg:150`. 756~758행 배터리 식. Ebat 115.4 Wh, hoverMin 10.7분. Loong 170의 365 Wh와 100분은 데이터셋 값과 같다. 심각도 high는 다소 높다고 본다. 배터리는 무게 차이 0.75 kg 중 일부일 뿐이고, 배터리를 0 g으로 해도 4.39 kg이다. 그래도 요구사항의 빈칸이라는 점은 맞다. |
| N4 | new, medium | **확인** | 성장 계수 0.378이 다시 나왔다(4.4 → 4.9 kg 입력). 1/(1−0.378) = 1.61이다. 여유가 겹친다는 지적(KCAL, 6 %, 4 %, 20 % 잔량, 10 %)은 코드 주석과 맞다. AIAA S-120A의 항목별 MGA 수치는 감사도 원문(유료)을 확인하지 못했다. 그러므로 항목별 % 제안은 추정이다. |
| N5 | new, medium | **확인** | KCAL 하나만 바꿔도 T/W가 2.95(4.4 kg 입력)에서 1.45(닫힘)로 바뀐다. 범위 표시가 필요하다는 주장은 근거가 충분하다. 다만 이 두 T/W는 입력 무게가 다르므로 같은 조건의 비교가 아니다. "출력물만 바꿔도 2.0 판정이 뒤집힌다"는 닫힘 무게 기준 비교로 적어야 정확하다. 비교할 값은 2.06(KCAL 0.973)과 1.94(1.11)와 1.45(1.77)다. |
| N6 | new, medium | **일부 반박** | `--no-cad`는 RESULT: PASS(WARN 3)로 감사 말과 같고, Stop 훅(`tools/hooks/stop_check.py`)도 `--no-cad` FAIL에만 반응한다. 하지만 전체 `verify.py`는 **RESULT: FAIL**이다. mass_cg에서 LW 949 g, 출력물 1718 g, CG 뒤쪽 −12.2 mm가 걸리고, screw_audit도 FAIL이다. "mass_cg가 printed_if_all_PLA와 design_mVtol_g를 보지 않는다"(verify.py 236~252행)는 맞다. 고칠 문장: "Stop 훅과 `--no-cad` 경로가 무게 미닫힘을 통과시킨다." 제안한 점검 추가는 한계값을 느슨하게 하는 일이 아니므로 유효하다. `safe_tool_fix: true`는 맞지만 `tools/verify.py`는 통합 담당이 고쳐야 한다. |
| N7 | new, low | **확인** | `design_core.js` 1행은 "자동 생성 … (2026-10-03T21:08:05.803Z)"이다. 59~60행에 `LW rho:0.60`이 있고, 454·455행 부품은 `mat:'LW'`다. 파일 mtime(10-04 06:08)과 헤더 시각이 다르지만, 헤더 기준으로 낡은 사본이라는 점은 맞다. PROGRESS.md 17행의 "LW-PLA 0.60 → PLA 1.24" 남은 일은 이미 끝났다. |

## 2. 감사 문서에 반영할 고침 (요약)

1. N6: "verify.py는 PASS" → "`verify.py --no-cad`와 Stop 훅은 PASS. 전체 verify는 CAD mass_cg·screw_audit로 FAIL(STALE 결과 기준)."
2. N2: "최대 무게 약 3.1~3.2 kg" → "모델(CLmax 1.25) 기준 약 3.3 kg". "해가 없다"의 근거는 무게 닫힘을 앞에 둔다(여유 0 %로도 5.2 kg).
3. V1: 상태 fixed → partial. 12S를 DECISIONS에 기록하고 추력 스탠드로 실측해야 닫힌다.
4. N1: 6.30 kg과 8.95 kg은 STALE 옛 CAD(3.3 kg 형상)를 근거로 한 시나리오(추정)라고 명시한다.
5. N5: T/W 비교는 같은 조건(닫힘 무게)으로 적는다. 비교할 값은 2.06 / 1.94 / 1.45다.
6. N3: 심각도는 high 대신 medium도 가능하다(배터리 0 g이어도 4.39 kg). 판단은 통합 담당에게 맡긴다.

## 3. 출처

이 검증은 웹 주장을 새로 더하지 않았다. 숫자는 모두 이 저장소 파일을 읽어 확인하고 node로 다시 계산한 모델 값이다(실측 아님).
- `design/airframe_design.html` 205, 271, 485, 631~635, 725, 737, 754~758, 815~826, 835~837, 1677, 1696행
- `design/cad/out/mass_cg.json` (2026-10-04 16:16, STALE), `design/cad/out/manifest.json` (20:37)
- `tools/verify.py` 118~140, 236~252행, `tools/hooks/stop_check.py`
- `design/analysis/aero_summary.md` 3행, `design/analysis/design_core.js` 1·59·454행
- `vtol_docs/vtol_dataset.json` Loong 170 항목(1243행부터)
- `design/REQUIREMENTS.md` 17, 28~30행, `design/research/audit/fixes_calculator.md` 13행
