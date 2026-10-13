# rev3.8 시편 (사용자 할 일)

만든 날 2026-10-11, 통합 담당. 계획서 `design/cad/REV3_8_PLAN.md` 1.5단계.
STL은 `python coupons/make_coupons.py`(design/cad 에서 실행)로 다시 만든다. 치수는 `fus_common`(BOND_*, LATCH, HATCH_*)과 geom에서 읽는다.
시험 결과가 나오기 전에도 구현은 멈추지 않는다. 지금 값은 **임시**다.

| 시편 | 파일 | 확인할 것 | 결과로 바꿀 값 |
|---|---|---|---|
| A 접착 이음 링 5쌍 + 대조 | `coupon_bond_A10-12_R/S`, `A15-12`, `A20-12`, `A15-6`, `A15-9`, `coupon_bond_C0_control` | 1) 마른 끼움: 손힘으로 끝까지 들어가는가, 흔들림. 2) 에폭시로 붙여 24 h 경화, 폭 10 mm 띠로 잘라 물 1 L씩 매달아 끊기 | `fus_common.BOND_GAP` (지금 0.15, 임시), `BOND_L` (12) — [확인 필요 Q5·Q6] |
| H 해치 A 앞 혀 | `coupon_hatch_nose_fixed`, `coupon_hatch_nose_hatch` | 해치 쪽을 8° 이하로 기울여 혀를 지붕 덧판 밑에 넣고 내리기. 들림·흔들림·걸림을 보고, 뒤로 6 mm 빼서 빠지는지 확인 | `fus_common.HATCH_NOSE_TONGUE` 틈 0.5 |
| L 걸쇠 자리 | `coupon_latch_fuselage`, `coupon_latch_hatch` | 실물 토글 걸쇠(Savigny 40018 IB 또는 대체품)를 M3×8 + 인서트로 달고 잠그기. 두 판이 당겨 붙는지(행정), 구멍 위치, 레버가 열리는 공간 | `fus_common.LATCH` (구멍 피치 8.5 / 10.5, 잠금 거리 31.1, 행정) |

출력과 시험 방법 (A, `design/research/bonding/BOND_DESIGN.md` 4절)
- 동체와 같은 PLA로, 같은 슬라이서 설정으로, 단면이 바닥에 오게 세워서 출력한다(외피 벽 1줄 0.45).
- 접착 전 표면 처리: 슬리브 바깥은 P120~P180, 외피 안쪽은 P220~P320으로 간다. 그다음 IPA로 닦고 5분 말린다. 접착제는 2액 에폭시 30분형을 쓴다.
- 합격 기준: 끊어진 무게의 평균이 대조 띠(약 14 kg, 추정)의 0.8배 이상이고, 계면에서 떨어진 띠가 20 % 이하.
- 결과는 `PROGRESS.md`의 '사용자 할 일' 줄에 적는다(틈별로 ○/빡빡/안 들어감, 끊어진 무게 kg, 끊어진 곳).

출력물 무게(PLA 1.24, 추정)와 단면 근사에 대한 설명은 `coupons.json`에 있다. 링 단면은 computeDesign의 둥근 사각형(x 650.7)이고, 실제 동체 OML과 1 mm 안쪽 차이가 있을 수 있다(추정).
