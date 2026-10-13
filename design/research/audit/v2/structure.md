# 구조 방식 재감사 v2 (structure)

범위: 스파·붐·노드 하중 경로, 비틀림, 붐 진동, 인서트 보스, 피로, PLA 크리프·열.
기준: `design/REQUIREMENTS.md` rev 2026-10-04, 이전 감사 `design/research/audit/structure.md` + `method_audit.md`(구조 C).
작성: 2026-10-04 (재감사). 다른 워크플로 3개가 `design/cad/`, `airframe_design.html`, `modules/`, `build_guide.html`, `analysis/`를 고치는 중이라 아래 근거는 **이 시각의 스냅샷**입니다. 이 문서는 파일을 하나도 고치지 않았습니다.

## 등급

| | 등급 | 이유 |
|---|---|---|
| 이전 (v1) | **C** | 비틀림 경로 잘못됨, 외측 스파 여유 4 %, 붐 공진, 마찰 클램프 |
| 지금 (v2) | **C** | 계산기(`computeDesign`)는 크게 좋아짐(회전 고정·비틀림각·관통 볼트·공진 통과 점검 추가, 외측 Ø12/10, 뒤 튜브 Ø8/6). 하지만 **CAD는 아직 그대로**이고(회전 고정·관통 볼트 없음), **CAD 스파 치수가 3.3 kg 기준**이라 지금 무게(설계 4.4 kg, 추정 5.15 kg)에서는 중앙 스파가 허용응력에 닿거나 넘음. 또 권장한 관통 볼트·핀이 "M3×8/12/20 + 막힌 인서트" 규칙으로는 만들 수 없음. 비행 전 고쳐야 할 결함이 남아 있어 C 유지 |

등급 기준(method_audit와 같음): A 그대로 진행 / B 방법 맞고 일부 보완 / C 비행 전에 고쳐야 할 결함 / D 작업 구조를 바꿔야 함.

## 확인에 쓴 명령 (읽기 전용)

```
python tools/verify.py --no-cad      → PASS 9 FAIL 0 WARN 3, RESULT: PASS
                                       b=1800 빨간 점검 3/66: 푸셔 프롭 크기, 입력 VTOL 무게/무게예산(4.4 vs 5.148 kg), 구조 무게/VTOL 무게
node (스크래치 스크립트)               → airframe_design.html 의 computeDesign 을 b=1500/1800/2200, mVtol=3.3/4.4/5.15/5.67 로 실행
python (geom_1800.json, out/*.json 읽기)
```
`computeDesign` 기본 입력은 `mVtol 4.4`(`airframe_design.html:271`), CAD 캐시 `design/cad/geom_1800.json`은 `inputs.mVtol 3.3`(`geom.py:31` `DEFAULT_INPUTS`).

### b = 1800 핵심 값 (computeDesign, 지금)

| 항목 | mVtol 3.3 (CAD 캐시) | 4.4 (설계 입력) | 5.15 (무게 추정) | 5.67 (추정 ×1.1) |
|---|---|---|---|---|
| 외측 스파 선택 / 응력 | 12/10 · 221 MPa | 12/10 · 295 | 12/10 · **345** | 14/12 · 269 |
| 중앙 스파 선택 / 응력 | 16/14 · 263 | 18/16 · 271 | 18/16 · 317 | 18/16 · 349 |
| **CAD 실제 중앙 16/14 응력** | 263 | **350** | **410 (초과)** | **451** |
| **CAD 실제 외측 12/10 응력** | 221 | 295 | **345 (여유 1.4 %)** | **380 (초과)** |
| 붐 / fn / 호버 1P | 25/23 · 27.2 Hz / 56 Hz | 25/23 · 27.2 / 64.7 | 27.2 / 70.0 | 27.2 / 73.4 |

허용응력은 계산기 값 350 MPa(롤랩 튜브, 극한 6 g).

---

## 1부. 이전 지적 사항 재확인

| # | 이전 항목 (v1 판정) | 지금 상태 | 근거 |
|---|---|---|---|
| S1 | 붐 Ø20×1 강도 (적절) | **fixed** | 붐이 Ø25/23으로 커져 58 MPa (≤150), 기울어짐 0.50° (b1800, 4.4 kg). 모든 카본 튜브 "롤랩(±45° 포함)" 명시: `airframe_design.html:1482` |
| S2 | 붐 진동 fn 약 33 Hz (개선 필요) | **partial** | 아래 상세 |
| S3 | 붐 PLA 마찰 클램프 (개선 필요) | **partial** (계산만) | 아래 상세 |
| S4 | 노드-센터바디 비틀림 경로 (잘못됨) | **partial** (계산만, CAD 미반영) | 아래 상세 |
| S5 | 외측 스파 Ø10×1 여유 4 % (개선 필요) | **regressed (실질)** | 아래 상세 |
| S6 | PLA 열·크리프 (개선 필요) | **partial** | 아래 상세 |
| S7 | UV·취성·피로 (개선 필요) | **partial** | 아래 상세 |
| S8 | 일반 PLA 외피 vs LW-PLA (개선 필요) | **fixed (결정으로 종결)** | REQUIREMENTS "전부 일반 PLA", 계산기 밀도 1.24로 통일(`fixes_calculator.md`). 무게 영향은 새 항목 N1로 넘김 |
| S9 | 전부 나사 (개선 필요) | **partial** | 사용자가 접착 없음을 확정(REQUIREMENTS). 대신 권한 보완책(정렬 핀·토크 점검) 중 시편 T4 "손으로 비틀어 유격 없음"만 생김(`modules/assembly.js:243`). 비틀림 경로 이음(노드↔C3 혀 M3×8 2개)에 정렬 핀 없음(`parts_nodes.py:18`) |
| S10 | 인서트 Ø4.2·보스 7.4 vs 8 (적절) | **partial** | `cadlib.py:42-43` 여전히 `INSERT_WALL = 1.6`, `INSERT_BOSS_D = 7.4`. 다만 `insert_boss()` 기본 지름은 8.0(`cadlib.py:130`), 노드만 벽 2.0 검사(`parts_nodes.py:361`). `insert_wall_ok()` 기본값은 1.6(`cadlib.py:178`). 시편 T1(지름 4.0~4.3, 세로·가로), T2(보스 단면) 계획 생김(`modules/assembly.js:240-241`) |
| S11 | 날개 뿌리 일체 센터바디 (적절) | **fixed** | 유지. 중앙 스파가 센터바디를 끊김 없이 지남(`parts_wing.py:326`, `iface_wing_fus.py:111-116`) |
| S12 | 문서 불일치 (접착 서술) | **partial** | 새 부품 표는 "접착 없음"(`build_guide.html:2179, 2202, 2248`). 하지만 옛 절이 그대로: `build_guide.html:1267`(CA/에폭시 칼라), `1686-1690`(스파 슬리브 5분 에폭시, 붐 리브 에폭시, 꼬리 접착), `airframe_design.html:1281`·`1633`("외측 패널에 접착"), `1282`(뒤 스파 "카본봉"), `895·1180·1491`("날개 고정 볼트 M4 나일론" — 날개 뿌리 일체·M3 전용 요구와 맞지 않음) |

### S2. 붐 진동 — partial
- 좋아진 점
  - 계산기가 1P·2P 분리와 스풀업 통과 지점을 점검합니다(`airframe_design.html:612-617`, 검사표 `886-887`). PLA 노드 유연성 보정 `KNODE = 0.85`도 넣었습니다.
  - 비행 문서에 두드림 시험, 묶은 상태 FFT, ESC RPM 하모닉 노치(`INS_HNTCH_MODE 3`, `OPTS 2`), `Q_M_SPIN_MIN` 규칙이 들어갔습니다(`modules/flight.js:157, 176-183, 732-735, 777-794`).
- 남은 점
  - fn은 27 Hz로 v1(33 Hz)보다 **낮아졌습니다.** 붐은 Ø25로 굵어졌지만 끝질량이 M5015 282 g으로 무거워졌고, 앞 외팔이 458 mm로 길어졌고, 0.85 보정이 붙었기 때문입니다.
  - 공진 통과는 "스로틀 약 26 %"로 표시됩니다. 그런데 이 값은 `uCross = fn/nMax`라서 **회전수 비율**이지 스로틀이 아닙니다(`airframe_design.html:616`, 표시 `887`, `1487`). 하강·착륙 직전 저출력 구간에서 공진을 지날 가능성은 그대로입니다.
  - `KNODE 0.85`는 측정값이 아니라 **추정**입니다.
- 할 일: 탭 시험으로 fn을 실측해 `KNODE`를 고칩니다. 표시 문구는 "회전수 26 %"로 바꿉니다. 비틀림 모드는 새 항목 N3을 봅니다.

### S3. 붐 마찰 클램프 — partial (계산만)
- 계산기에는 관통 볼트 계산이 들어갔습니다(`airframe_design.html:605-611`). b1800에서 극한 토크 3.10 N·m, 클램프마다 M3 1개, 카본 지압 41 MPa, PLA 지압 11.8 MPa입니다(허용 15).
- **CAD에는 아직 없습니다.** 캡은 M3×8 2개로 조이는 마찰 클램프 그대로입니다(`parts_nodes.py:13, 20, 216-226`). CHANGE_REQUESTS rev3 1번에 대기 중입니다.
- 지금 규칙으로는 만들 수 없는 문제도 있습니다(새 항목 N4). 그리고 PLA 지압 11.8 MPa(허용의 79 %)는 상온 기준입니다. 50 °C에서는 허용값이 크게 내려갑니다(새 항목 N6).

### S4. 비틀림 경로 — partial
- 계산기
  - 중앙 스파 회전 고정 핀, 노드 비틀림각, 뒤 튜브 Ø8/6 짝힘이 추가됐습니다(`airframe_design.html:588-604`). b1800 4.4 kg에서 θ 0.33°(≤ 0.5°), τ 17 MPa, 핀 1개/소켓입니다.
- CAD
  - 중앙 스파는 여전히 `"slip fit, trapped between the two node blocks"`입니다(`parts_nodes.py:324`). 회전 고정 핀이 없습니다.
  - 뒤봉은 Ø8로 커졌지만 참조 형상이 속이 찬 봉입니다(`parts_wing.py:586, 592`, `ref_tube`에 내경 없음). 양 끝 고정도 없습니다.
- 새 문제
  - 비틀림 하중을 정의하는 식이 둘이고, 값이 3배 차이 납니다(N2).
  - 계산된 비틀림 강성의 44 %는 0.42 mm PLA 외피 몫입니다. 이 외피 경로는 M3×8 혀 이음을 거칩니다(N2).

### S5. 외측 스파 — regressed (실질)
- 계산기는 고쳐졌습니다. 최소 Ø12/10 롤랩, 소켓 삽입 ≥ 50 mm(≥4D), 소켓 끝 플러그가 들어갔습니다(`airframe_design.html:412-419`). CAD도 `K.node.dO 12`, `insO 50`입니다.
- 하지만 무게가 3.3 kg에서 5.15 kg(추정)으로 늘면서 **12/10의 여유가 다시 1.4 %로 줄었습니다**(345/350 MPa). 계산기는 설계 입력 4.4 kg 기준으로만 판정해서 초록입니다. 이 문제는 N1과 같은 원인입니다.

### S6. PLA 열·크리프 — partial
- 들어간 것
  - 밝은 색 PLA 사용, 직사광선·차 안 보관 금지(`build_guide.html:779, 1674, 2788, 3097`, `modules/assembly.js:267`).
  - 나사를 세게 조이지 말라는 크리프 경고(`modules/assembly.js:318`).
  - 리프트 모터 마운트를 구매품 알루미늄으로 둠.
- 빠진 것
  - 노드블록·클램프 캡의 내열 대책이 없습니다. PETG/ASA 예외는 REQUIREMENTS가 금지하므로 v1 권장 3은 쓸 수 없습니다. **일반 PLA 그대로 할 수 있는 어닐링**은 검토되지 않았습니다.
  - 더운 날 뒤 붐 기준선과 모터 기울기를 다시 확인하는 절차가 없습니다.
  - 지압 허용값(15 MPa)을 온도로 낮추는 계수가 없습니다(N6).

### S7. UV·피로 — partial
- 들어간 것: 인서트 보스 모디파이어 100 %, 벽 3~4줄(`modules/parts.js:436, 632`).
- 빠진 것
  - 비행 전 점검표에는 "붐 클램프·노드블록 볼트 확인"만 있습니다(`modules/flight.js:719`). 보스·혀 균열 점검, 붐·스파 기준선(위트니스 마크), 정기 토크 재확인, UV 차단 도장이 없습니다.

---

## 2부. 새 지적 사항 (2025~2026 자료 기준)

### N1. 구조 치수의 무게 기준이 셋으로 갈라짐 — 높음 (regressed)
- **사실**
  - CAD는 `mVtol 3.3`으로 만든 `geom_1800.json`을 씁니다(`geom.py:31`, `geom_1800.json` meta 2026-10-04T11:09Z).
  - 계산기 기본값은 4.4 kg이고, 무게예산 추정은 5.148 kg입니다(verify 출력).
  - `out/mass_cg.json`도 `design_mVtol_g 3300` 기준이고, 시각이 16:16이라 STALE입니다.
- **결과**
  - CAD 중앙 스파 Ø16/14는 4.4 kg에서 350 MPa(여유 0 %), 5.15 kg에서 410 MPa로 허용을 넘습니다.
  - 외측 Ø12/10은 5.15 kg에서 345 MPa입니다.
  - 붐 1P도 56 → 70 Hz로 바뀌어 노치 설정값이 달라집니다.
- **권장**
  1. 구조 치수(스파·붐·핀·볼트)는 `max(입력 mVtol, 1.10 × 무게예산 추정)` = 닫힘 무게로 계산합니다. 지금 값으로는 약 5.7 kg이고, 그러면 외측 Ø14/12, 중앙 Ø18/16이 됩니다(계산기 실행 결과).
  2. 통합 담당이 `geom.py` `DEFAULT_INPUTS`를 4.4 또는 닫힘 무게로 바꾸고, rev3 시작 때 geom을 다시 만듭니다.
  3. `tools/verify.py`에 두 가지 점검을 추가합니다. (a) `geom_*.json`의 `inputs`와 계산기 기본 입력이 다르면 WARN. (b) "CAD 스파 지름으로 추정 무게에서 응력"이 350을 넘으면 FAIL. 둘 다 읽기 전용 점검이라 지금 바로 넣을 수 있습니다.

### N2. 노드 비틀림 하중 정의가 두 개 (3.1배 차이) — 높음
- **사실**: 계산기 안에 비틀림 하중 식이 둘 있습니다.
  - 붐 리브 반력·날개 볼트에 쓰는 `MtWing = 1.5·Tmax·max(aF, xr−xTube)` = 23.1 N·m(극한, 앞 모터 하나가 최대일 때)(`airframe_design.html:577`).
  - 회전 고정·비틀림각에 쓰는 `MtN = 0.5·(Tmax−Thov)·d` = 4.96 N·m(제한)(`airframe_design.html:597`). 앞의 0.5("절반을 포드가 받음")는 가정이고 근거가 없습니다.
- **결과**
  - MtWing의 제한하중(15.4 N·m)을 쓰면 θ ≈ 1.03°로 기준 0.5°의 2배입니다. τ는 54 MPa라 강도는 괜찮습니다.
  - kθ의 44 %는 외피 Bredt 항(50 % 감쇄 적용 후)이고, 8 %만 짝힘입니다. CAD처럼 스파 핀이 없으면 kθ가 약 52 %로 떨어져 θ도 그만큼 커집니다.
- **권장**
  1. 자유물체도를 하나 그려 하중 경우를 확정합니다. 경우는 두 가지입니다. (a) 정상 호버 피치 조종: 앞뒤 ±30 % 차등. (b) 포화 또는 모터 고장: 한쪽 최대, 반대쪽 최소. 강성(≤0.5°)은 (a)로, 강도는 (b)로 봅니다. 두 식을 이 하나로 바꿉니다.
  2. 외피 몫은 이음 유격 때문에 실제로는 더 작을 수 있습니다(**추정**). 그래서 강성 판정에는 외피를 0 %로 두는 보수 경우도 같이 보입니다.
  3. G1 시험 항목을 만듭니다. 노드에 피치 모멘트를 걸고 모터판 각도를 잽니다. 이 시험은 아직 문서에 없습니다(v1 권장 4-3이 미반영).
- 근거: ArduPilot은 쿼드플레인 프레임 비틀림이 요 치우침과 추력 방향 오차를 만든다고 씁니다([QuadPlane Tips](https://ardupilot.org/plane/docs/quadplane-tips.html)).

### N3. 붐-날개 "피치 비틀림" 모드가 점검되지 않음 (약 7~10 Hz, 추정) — 중간~높음
- **계산**(이 감사에서 한 손계산, **추정**)
  - 붐 1개 조립체(모터 2, 붐, 꼬리 반쪽)의 스파축 관성모멘트는 약 0.20 kg·m²입니다.
  - 계산기 kθ 857 N·m/rad를 쓰면 f = (1/2π)√(k/I) ≈ **10.3 Hz**입니다. 스파 핀이 없는 지금 CAD에서는 약 **7.4 Hz**입니다.
  - 붐 굽힘 모드(27 Hz)보다 훨씬 낮습니다. 자세 제어 대역과 가깝고, 하모닉 노치(1P 기준)로는 걸러지지 않는 영역입니다.
- **자료**
  - 붐이 받치는 꼬리 마운트와 날개-동체 결합의 강성이 진동과 포포이징에 크게 영향을 주고, 유격은 상황을 더 나쁘게 합니다([ArduPilot Discourse: 쿼드플레인 포포이징](https://discuss.ardupilot.org/t/vtol-quad-plane-transition-porpoising/42514), [ArduPilot Discourse: VTOL 팔 진동](https://discuss.ardupilot.org/t/how-to-reduce-oscillation-of-vtols-arms/99452)).
  - 프레임 보강이 가장 좋은 기계적 해결이고, 팔 끝 질량은 진동수를 낮춘다는 2026년 가이드가 있습니다([UAVMODEL 2026](https://blog.uavmodel.com/fpv-drone-frame-resonance-analysis-blackbox-frequency-plot-arm-stiffness-and-vibration-mode-elimination-2026-guide/)).
- **권장**
  1. 계산기에 "노드 피치 비틀림 모드 f = √(kθ/I_붐)/2π" 점검을 추가합니다. 기준 예시는 ≥ 15 Hz이고, 이 값은 **추정**이라 실측으로 정합니다.
  2. 5-8 두드림 시험에 "모터를 위아래 반대로 눌렀다 놓기(피치 방향)"를 추가합니다.
  3. 낮으면 스파 회전 고정과 뒤 튜브 양 끝 고정을 넣습니다. 둘 다 S4에 있는 항목입니다. ∩ 꼬리는 두 붐을 묶으므로 대칭·비대칭 모드를 따로 봅니다.

### N4. 권장한 관통 볼트·스파 핀이 체결 규칙과 충돌 — 높음 (설계 결정 필요)
- **사실**: REQUIREMENTS의 체결 규칙은 "M3×8/12/20만, 막힌 인서트(깊이 6.7), 겉면에서 일직선"입니다. 그런데 Ø25 붐을 관통하려면 클램프 벽 2×4 + 25 + 인서트 물림 약 6을 더해 **약 35 mm 이상**이 필요합니다. Ø18 중앙 스파를 블록 아랫면에서 관통해 위쪽 인서트에 물리는 것도 약 30 mm입니다(`K.node.zBot 62.1`, 스파 중심 z 78.5). 둘 다 M3×20으로는 안 됩니다. 계산기 `nThru`·`nPinC`는 나사 길이를 점검하지 않습니다.
- **권장**: 통합 담당이 rev3 전에 셋 중 하나를 고르고, 필요하면 CHANGE_REQUESTS에 올려 사용자 확인을 받습니다.
  1. **한쪽 벽만 지나는 반경 핀**: 클램프 귀 인서트에 M3×12를 끼우고, 끝이 붐 옆벽(굽힘 중립축)의 Ø3.2 구멍에 걸리게 합니다. 한쪽 벽 지압 = 3.10 N·m ÷ 12.5 mm ≈ 248 N → 248/(3·1) ≈ 83 MPa ≤ 150입니다. 나사가 끝까지 들어가려면 인서트 구멍이 관통형이어야 해서 REQUIREMENTS와 맞는지 확인이 필요합니다.
  2. **M3×30~35 + 인서트**를 4번째 길이로 추가합니다. 요구사항 변경이라 사용자 결정 사항입니다.
  3. **형상 잠금**: 붐·스파 끝에 평면(D컷)을 갈아 내고, 소켓을 D형으로 만듭니다. 나사가 필요 없고 카본 구멍도 없지만, D컷 가공 공차 시편이 필요합니다.

### N5. 카본 튜브에 뚫는 구멍의 위치 — 중간
- **자료**
  - 복합재의 구멍 주변은 응력 집중과 층간 박리가 생기고, 구멍이 클수록 강도가 크게 떨어집니다([ScienceDirect 2025 open-hole](https://www.sciencedirect.com/science/article/abs/pii/S1350630725003255), [PMC 반복하중 드릴 구멍](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10095834/)).
  - 볼트 구멍 지압 강도는 w/D ≥ 6, e/D ≥ 3일 때 최대이고, 구멍 유격 3 %로 지압 강도가 19 % 떨어진 결과가 있습니다([PMC 단일 볼트 지압](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10975377/), [ResearchGate 구멍 유격](https://www.researchgate.net/publication/248502276_Bearing_strength_of_carbon_fibreepoxy_laminates_Effects_of_bolt-hole_clearance)).
- **판정**: 계산기는 외측 스파 볼트를 "소켓 안쪽 끝 25 %"에 두라고 합니다(`airframe_design.html:1467`). 붐은 위치 지시가 없습니다. 그런데 붐 클램프(노드)는 앞 외팔 굽힘이 **최대인 곳**입니다. 배선용 Ø8 구멍(`parts_nodes.py:347`, 붐 윗면)도 같은 근처에 있습니다.
- **권장**
  1. 붐 구멍은 굽힘 중립축(옆면, y 방향)에만 뚫고, 윗면·아랫면에는 뚫지 않습니다. **배선 Ø8 윗면 구멍은 옆면으로 옮기거나 클램프 밖 저모멘트 위치로 옮깁니다.** Ø8은 Ø25 튜브에서 d/D = 0.32로 큽니다.
  2. 구멍이 난 단면은 허용응력에 0.5 감소계수를 둡니다(**추정**, 시편으로 확인). 붐은 58 MPa라 0.5를 적용해도 여유가 있습니다.
  3. 구멍은 날카로운 드릴 + 받침판으로 뚫고 에지를 CA로 봉합니다. CA는 구멍 봉합용이며 결합용 접착이 아닙니다. 이것이 "접착 없음" 원칙에 맞는지 사용자 확인이 필요합니다.

### N6. 조여 둔 PLA의 크리프를 수치로 다루지 않음 — 중간~높음 (여름 전)
- **자료**
  - 출력한 PLA는 25/40/60 °C, 10/20 MPa 단기 크리프 시험에서 온도와 응력에 따라 크리프율이 커졌습니다. 시험한 재료 가운데 PLA의 크리프 저항이 가장 나빴습니다([SV-JME 단기 크리프](https://www.sv-jme.eu/?ns_articles_pdf=%2Fns_articles%2Ffiles%2Fojs30%2F191%2F63073da9a438a.pdf&id=6869), [MDPI 응력완화 PLA](https://doi.org/10.3390/ma15103509)).
  - 인서트를 써도 주변 수지가 압축 크리프로 예압을 잃습니다. 대책은 넓은 와셔·지지면, 큰 보스, 압축 제한 슬리브(metal compression limiter)입니다([insertguide 스택업](https://insertguide.com/heat-set-insert-assembly-stack-up-reference-for-3d-printed-parts/), [insertguide 하중 부품](https://insertguide.com/faq/should-i-use-heat-set-inserts-in-load-bearing-3d-printed-parts/)).
  - 햇볕 아래 주차한 차 안은 70 °C, 트렁크는 50~70 °C입니다([RACV 2024](https://www.racv.com.au/about-racv/newsroom/vehicle-interiors-70-degrees-hot-weather.html), [ResearchGate 주차 차량 온도](https://www.researchgate.net/publication/47742128_Temperature_variations_in_a_parked_vehicle)).
  - **어닐링은 재료를 바꾸지 않고 PLA 그대로 크리프를 줄입니다.** 90 °C 2 h에서 크리프 저항이 개선됐고([ScienceDirect 2025](https://www.sciencedirect.com/science/article/abs/pii/S0997753825002475)), 60 °C 어닐링으로 크리프 변형이 75 % 줄었다는 2026년 결과도 있습니다([SAGE 2026](https://journals.sagepub.com/doi/10.1177/07316844261439269)). 대신 수축과 휨이 생깁니다.
- **판정**
  - 클램프 캡 PLA 지압 11.8 MPa는 허용 15 MPa의 79 %입니다. 상온 단기 기준이고 온도 감소가 없습니다.
  - 붐 클램프는 마찰로 각도를 잡는 부품이라, 크리프로 예압이 풀리면 모터 3° 기울임이 바로 틀어집니다.
- **권장**
  1. 계산기 지압 허용에 온도 계수를 둡니다. 예: 50 °C에서 ×0.5. 이 값은 **추정**이라 시편으로 정합니다.
  2. 시편 T5에 "열 크리프" 단계를 추가합니다. 캡을 규정대로 조인 노드블록을 50 °C 오븐(또는 여름 트렁크)에 24 h 두고, 전후로 붐 미끄럼 토크와 모터판 각도를 잽니다.
  3. 노드블록·캡만 어닐링 시편을 만듭니다. 일반 PLA라 요구사항 안입니다. 수축률을 재서 CAD 구멍에 반영할지 결정합니다.
  4. 나사 머리 아래에 M3 와셔 또는 압축 제한 슬리브를 넣는 것을 검토합니다. 구매품이라 요구사항 확인이 필요합니다.
  5. 운용 규칙: 더운 날 보관한 뒤 비행 전 점검에 "붐 기준선·모터 기울기"를 넣습니다.

### N7. 구멍 주위 피로가 설계값에 반영되지 않음 — 중간
- **자료**: 2025년 FDM PLA 노치 피로 연구에서 가운데 구멍 시편은 매끈한 시편보다 피로 수명이 약 60 % 짧았습니다(edge notch 약 50 %, Kf 1.12~1.16). 시험 응력 진폭은 10~14 MPa로 낮았고, 공정 중 생긴 빈 틈이 피로 손상의 시작점이었습니다([PMC 2025 노치 PLA 피로](https://pmc.ncbi.nlm.nih.gov/articles/PMC12787623/)). 래스터 45°가 피로 한계에 유리하고 90°가 가장 나쁘다는 보고가 있습니다([Polymers 2025 / 리뷰](https://doi.org/10.3390/su172410902), [ScienceDirect FDM 피로 리뷰](https://www.sciencedirect.com/science/article/pii/S0142112320305399)).
- **판정**: 노드블록은 붐 1P(약 65 Hz) 진동을 계속 받습니다. 1회 비행 10분이면 약 4×10⁴ 사이클입니다. 지압 허용 15 MPa는 피로 진폭 10~14 MPa와 같은 수준이라 반복 하중에서는 여유가 없습니다(**추정**).
- **권장**
  1. 반복 하중이 걸리는 PLA 부분(클램프 귀, 혀, 핀 보스)은 진폭 기준 ≤ 5 MPa(**추정**, 정적 15의 약 1/3)로 따로 점검합니다.
  2. 출력 방향은 하중이 층선을 따라가게 정합니다. 노드블록은 이미 "날개폭 방향을 베드 평면에"로 되어 있습니다.
  3. 착륙 사고 뒤와 10비행마다 보스·혀 균열을 점검하는 항목을 비행 전 점검표에 넣습니다.

### N8. 롤랩 튜브 비틀림 허용 근거 — 낮음 (확인)
- 롤랩 튜브의 ±45° 층 면내 전단강도는 80~150 MPa, 비틀림 전단강도는 150~300 MPa로 소개됩니다([Income Pultrusion 롤랩 가이드](https://incomepultrusion.com/roll-wrapping-carbon-fiber-tubes-an-in-depth-guide/)). 이 출처는 업체 글이라 신뢰도가 낮습니다.
- 계산기 τ ≤ 100 MPa는 이 범위 안에 있습니다. N2의 큰 하중 경우에도 54 MPa라 적절합니다.
- 다만 구매할 튜브에 ±45° 층이 정말 있는지 판매처 사양으로 확인해 부품표에 적어야 합니다.

### N9. 표시·문서 정리 — 낮음
- "스로틀 약 26 %"는 사실 회전수 비율입니다(S2).
- 뒤 스파가 "카본봉"으로 표시됩니다(`airframe_design.html:1282`). CAD 참조도 속이 찬 봉입니다(`parts_wing.py:586, 592`). 둘 다 Ø8/6 튜브로 맞춥니다.
- "날개 고정 볼트 ×4 M4 나일론" 점검과 그림(`airframe_design.html:895, 1180, 1491`)이 남아 있습니다. 날개 뿌리 일체·M3 전용이므로 지우거나, 스텁 이음 M3 점검으로 바꿉니다.
- 옛 접착 절은 S12를 봅니다.
- 도구로 할 수 있는 일: `tools/`에 "낡은 문구 검사" 스크립트를 추가합니다. 검사할 문구는 `M4 나일론`, `에폭시`, `CA/`, `카본봉`, `LW-PLA`이고, 소유 파일별로 WARN을 냅니다.

---

## 3부. 우선순위

1. **N1**: 구조 치수를 닫힘 무게(약 5.7 kg)로 다시 계산하고, geom 입력을 통일합니다. 그 전에는 CAD 중앙 스파 Ø16/14를 사지 않습니다. 같이 `verify.py`에 geom 입력 불일치 점검을 추가합니다.
2. **N4 + S3 + S4**: 회전 고정 방식(한쪽 벽 반경 핀, M3 긴 나사 추가, D컷 중 하나)을 사용자와 정한 뒤 rev3 CAD에 넣습니다.
3. **N2 + N3**: 비틀림 하중 경우를 하나로 정하고, 피치 비틀림 모드를 점검하고, G1 비틀림 시험과 피치 방향 두드림 시험을 추가합니다.
4. **N6 + N7**: 온도·피로 감소계수를 넣고, T5 열 크리프 시편과 어닐링 시편을 만들고, 점검표에 기준선·균열 항목을 넣습니다.
5. **N5**: 붐 배선 구멍을 중립축이나 저모멘트 위치로 옮기고, 구멍 단면 감소계수를 둡니다.
6. **S10, S12, N9**: 보스 상수 8.0으로 통일, 옛 문서 문구 정리.

## 출처 모음
- ArduPilot: [QuadPlane Tips](https://ardupilot.org/plane/docs/quadplane-tips.html), [Throttle Based Notch](https://ardupilot.org/plane/docs/common-throttle-based-notch.html), [In-Flight FFT](https://ardupilot.org/plane/docs/common-imu-fft.html), [Discourse 포포이징](https://discuss.ardupilot.org/t/vtol-quad-plane-transition-porpoising/42514), [Discourse VTOL 팔 진동](https://discuss.ardupilot.org/t/how-to-reduce-oscillation-of-vtols-arms/99452)
- 진동: [UAVMODEL 2026 프레임 공진](https://blog.uavmodel.com/fpv-drone-frame-resonance-analysis-blackbox-frequency-plot-arm-stiffness-and-vibration-mode-elimination-2026-guide/)
- 복합재 구멍: [ScienceDirect 2025 open-hole](https://www.sciencedirect.com/science/article/abs/pii/S1350630725003255), [PMC 드릴 구멍 반복하중](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10095834/), [PMC 볼트 지압](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10975377/), [구멍 유격](https://www.researchgate.net/publication/248502276_Bearing_strength_of_carbon_fibreepoxy_laminates_Effects_of_bolt-hole_clearance), [롤랩 가이드](https://incomepultrusion.com/roll-wrapping-carbon-fiber-tubes-an-in-depth-guide/)
- PLA 크리프·열: [SV-JME 단기 크리프](https://www.sv-jme.eu/?ns_articles_pdf=%2Fns_articles%2Ffiles%2Fojs30%2F191%2F63073da9a438a.pdf&id=6869), [MDPI 응력완화](https://doi.org/10.3390/ma15103509), [ScienceDirect 2025 어닐링 크리프](https://www.sciencedirect.com/science/article/abs/pii/S0997753825002475), [SAGE 2026 어닐링 크리프](https://journals.sagepub.com/doi/10.1177/07316844261439269), [RACV 차내 70 °C](https://www.racv.com.au/about-racv/newsroom/vehicle-interiors-70-degrees-hot-weather.html), [주차 차량 온도](https://www.researchgate.net/publication/47742128_Temperature_variations_in_a_parked_vehicle)
- 인서트: [insertguide 스택업](https://insertguide.com/heat-set-insert-assembly-stack-up-reference-for-3d-printed-parts/), [insertguide 하중 부품](https://insertguide.com/faq/should-i-use-heat-set-inserts-in-load-bearing-3d-printed-parts/), [insertguide 최소 벽](https://insertguide.com/heat-set-insert-minimum-wall-thickness-reference-for-3d-printed-parts/), [CNC Kitchen 팁](https://www.cnckitchen.com/blog/tipps-amp-tricks-fr-gewindeeinstze-im-3d-druck-3awey)
- PLA 피로: [PMC 2025 노치 PLA 피로](https://pmc.ncbi.nlm.nih.gov/articles/PMC12787623/), [2025 래스터 최적화](https://doi.org/10.3390/su172410902), [FDM 피로 리뷰](https://www.sciencedirect.com/science/article/pii/S0142112320305399)
