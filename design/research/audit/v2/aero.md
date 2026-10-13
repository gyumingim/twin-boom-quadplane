# 재감사 v2: 공력 방법 (AVL/XFOIL 설정 · 현재 형상 반영 · 안정 여유 · CLmax · 다운워시)

- 감사일: 2026-10-04 20:30 무렵 (이전 감사: `design/research/audit/aero.md`, `method_audit.md` "공력·안정성 (B)")
- 성격: **읽기 전용 감사**. `design/analysis/`는 다른 워크플로가 지금 쓰고 있어요. 아래 숫자는 **20:23~20:26에 만들어진 스냅샷**이에요. `b1800_dih2`, `b1800_dih1_wo1.5`, `b1800_dih2_wo1.5`는 감사 시점에 `results.json`이 아직 없었어요(실행 중이거나 미실행).
- 실행한 명령(모두 읽기 전용):
  - `python tools/verify.py --no-cad` → `PASS 9 FAIL 0 WARN 3`, `RESULT: PASS`. b=1800 경고: "추정 5.148 kg", "입력 VTOL 무게 / 무게예산 추정" 빨간 점검.
  - `design/analysis/avl/*/results.json` 요약 스크립트(아래 표의 숫자 출처).
  - `geom_hash.shape_hash()`를 `design/cad/geom_1800.json`과 `avl/b1800/geom.json`에 각각 적용 → 둘 다 `f5b8ced1b3f4`.
  - DATCOM 다운워시 식 손계산(아래 N2).

## 등급
| | 등급 | 한 줄 |
|---|---|---|
| 이전 | **B** | 익형·꼬리·CG는 적절, AVL이 옛 형상(시위 245, 상반각 2°) |
| 지금 | **B** | 형상 불일치는 해결되었고 해시도 붙었어요(큰 진전). 그런데 해석이 **4.4 kg**으로 돌아가요. 무게 모델은 **5.15 kg**이에요. 현재 형상에서 실속 속도는 요구 "약 10 m/s"를 넘고(AVL 11.9 m/s, 실제 무게 기준 12.9 m/s), 나선 모드도 더 나빠졌어요(저속 2배 시간 4.3 s). 꼬리 익형은 0009 → 0010으로 감사 권고와 반대로 바뀌었어요. Ncrit/트립 극곡선도 그대로예요 |

---

## 1. 이전 지적 사항 재점검

| # | 이전 지적 | 상태 | 근거 (현재 파일) |
|---|---|---|---|
| 5 | AVL 입력이 옛 형상(245 mm, 2°) | **부분 해결** | 해석 입력은 고쳐졌어요. 남은 일은 자동 점검과 문서 갱신이에요(아래 상세) |
| 4 | 상반각 0° → 나선 모드 재확인 | **부분 해결** | 다시 해석했지만 결과가 더 나빠졌어요. 상반각 변형안 결과는 아직 없어요 |
| 3 | 워시아웃 4° → 0~1.5° | **미해결 (권고 수정 필요)** | 아직 2.5° → −1.5°예요. 그리고 워시아웃을 줄이면 나선 모드가 더 나빠진다는 결과가 새로 나왔어요 |
| 7 | 꼬리 NACA 0009 불감대: 0009 이하 유지 + 트립 | **후퇴** | 수평꼬리가 **NACA 0010**, 시위 130 mm가 됐어요. 0010 극곡선은 없고, 트립도 없어요 |
| 9 | Ncrit 9 단일 → Ncrit 5·트립 극곡선 추가 | **미해결** | `xfoil/` 폴더는 05:54 이후 바뀌지 않았어요. `run_xfoil.py`는 `ncrit=9`만 써요 |
| 8 | SM 17~22 %, 붐 모터 위치 조정 여유 | **미해결** | SM은 AVL 22.6 %, 손계산 17.7 %예요. CAD `*.py`에 모터 위치 슬롯이나 조정 구멍이 없어요 |
| 1·2·6 | SD7062, λ=1, Vh 0.59 / Vv 0.049 | 유지 (문제 없음) | `geom.json`: Vh 0.591, Vv 0.0494 |
| 10 | CFD 지금 불필요 | 유지 | 판단은 그대로예요. 다만 붐과 프롭 항력은 VSPAERO로 보는 게 좋아졌어요(N4) |
| 11 | 실속 후류가 꼬리로 | 유지 | 첫 실속 위치가 2y/b 0.33에서 **0.21**(y≈186 mm)로 더 안쪽으로 왔어요 |

### 1-5. AVL 입력 불일치 — 부분 해결
- 해결된 것
  - `design/analysis/avl/b1800/plane.avl`: Cref 0.235, 날개 SECTION z가 0.0716 → 0.0675예요. 이 z 차이는 비틀림 회전 때문이고, 상반각은 0이에요.
  - `results.json`의 `hash`는 `{"shape":"f5b8ced1b3f4","case":"de87a1019fbd","design_src":"4da8d096a628","run":"2026-10-04T20:23:48"}`예요. 이 shape 해시가 CAD 캐시 `design/cad/geom_1800.json`(20:09)에서 다시 계산한 값과 **같아요**.
  - 옛 결과는 `avl/archive_2026-10-04_c245_dih2_m3.3/`로 옮겨 두었어요.
  - 새 스크립트가 생겼어요: `scripts/geom_hash.py`, `scripts/make_variants.py`.
- 남은 것
  1. **자동 비교가 없어요.** `tools/verify.py`와 `tools/hooks/*.py`에서 `avl`, `shape_hash`, `aero`를 검색하면 0건이에요. CAD 쪽 `.py`도 0건이에요. 그래서 형상이 다시 바뀌어도 아무도 경고하지 않아요.
  2. **문서가 낡았어요.**
     - `design/analysis/README.md`(06:27)와 `aero_summary.md`(06:24)는 아직 "시위 245 mm, VTOL 3.3 kg, CG 584, SM 22.1 %, 실속 10.17 m/s, 나선 11 s"라고 적혀 있어요. `aero_report.html`도 06:24 판이에요.
     - `export/b1800/`(06:06)도 옛 형상이에요.
     - 지금 작업 중인 워크플로가 고칠 수 있으니, 끝난 뒤에 다시 확인해야 해요.

### 1-4. 상반각 0° — 부분 해결: 다시 해석했고 결과가 나빠졌어요
현재 형상(b1800, 상반각 0°, 워시아웃 4°)을 AVL 3.52로 계산한 결과예요. `avl/b1800/eig_*.eig`와 `results.json`에서 가져왔어요.

| 경우 | V (m/s) | 나선 고유값 | 2배 시간 | Clβ (1/rad) | 더치롤 ζ |
|---|---|---|---|---|---|
| VTOL 순항 | 19.6 | +0.087 | **8.0 s** | −0.0082 | 0.17 |
| VTOL 저속(1.3 Vs) | 15.5 | +0.149 | **4.7 s** | −0.0039 | 0.19 |
| 비행기 저속 | 13.8 | +0.163 | **4.3 s** | −0.0057 | 0.21 |
| (이전, 상반각 2°) VTOL 순항 / 저속 | 16.7 / — | +0.063 / — | 11 s / 6 s | −0.0331 | 0.18 |

- MIL-F-8785C 나선 기준(2배 시간)은 Level 1이 12 s(범주 A·C), Level 2가 8 s, Level 3가 4 s예요. ([MIL-F-8785C](http://www2.coe.pku.edu.cn/tpic/2011971042474.pdf), [Stengel 강의](https://stengel.mycpanel.princeton.edu/MAE331Lecture21.pdf))
- 지금 저속 값은 **Level 3 경계(4 s)에 붙어 있어요**. 순항도 Level 2 경계(8 s)예요.
- Clβ는 4~8배 작아졌어요. 이전 감사가 예상한 "0°로 바꾸면 더 나빠질 수 있다"가 숫자로 확인됐어요.
- AVL은 고익과 동체가 만드는 Clβ를 잘 잡지 못해요. 그래서 실제 기체는 이보다 나을 가능성이 있어요(추정). ([AVL doc](https://web.mit.edu/drela/Public/web/avl/avl_doc.txt))
- `make_variants.py`가 상반각 1°·2° 변형안을 만들었지만 결과(`results.json`)는 아직 없어요.
- **판정**: 해석은 했어요. 결정은 아직 못 했어요. `DECISIONS.md`에 공력 관련 결정 줄도 없어요.

### 1-3. 워시아웃 4° — 미해결, 그리고 권고를 고쳐야 해요
같은 스냅샷의 변형안 결과예요(`avl/b1800_wo1.5`, `avl/b1800_wo0`).

| 워시아웃 | AVL CLmax(풍동형) | Vs @4.4 kg | VTOL 순항 e | VTOL 순항 L/D | 저속 나선 2배 시간 (VTOL / 비행기) |
|---|---|---|---|---|---|
| 4° (현재) | 1.179 | 11.89 | 0.955 | 9.26 | 4.7 / 4.3 s |
| 1.5° | 1.212 | 11.72 | 0.913 | 9.24 | 4.2 / 3.8 s |
| 0° | 1.231 | 11.63 | 0.869 | 9.18 | **3.9 / 3.6 s** |

- 워시아웃을 줄이면 CLmax는 +4 %, 실속 속도는 −0.26 m/s 좋아져요.
- 대신 나선 모드는 **Level 3(4 s) 밑으로** 떨어져요. 순항 L/D는 거의 같아요.
- 이전 감사는 "스팬 하중이 나빠져 유도항력이 는다"고 했어요. 그런데 AVL 순항 e는 4°일 때 0.955로 오히려 가장 높았어요. 그 근거는 맞지 않았어요.
- **수정 권고**: 워시아웃은 따로 바꾸지 않아요. 상반각 변형안 결과와 **함께** 정해요. 예를 들어 "외측 상반각 1~2° + 워시아웃 1.5°"가 나선 ≥ 8 s(순항)와 ≥ 4 s(저속)를 함께 넘는지 확인해요.

### 1-7. 꼬리 익형 — 후퇴
- `avl/b1800/geom.json`의 tail은 `ch 130, tcS 0.1, afS "NACA 0010", tS 13, stabRod 10`이에요.
  - Ø10 스파를 넣으려고 두께 13 mm(10 %)가 된 것으로 보여요.
  - 이전 감사는 "0009 이하 유지, 스파 여유는 다른 방법으로"라고 권고했는데, 그 반대 방향이에요.
  - `DECISIONS.md`에 이 변경 기록이 없어요.
- `scripts/avl_model.py:66`은 꼬리 CDCL을 `cdcl('N0009_160000')`에서 가져와요. 0010이 아니라 0009 극곡선이고, Ncrit 9예요.
- `run_xfoil.py`는 0009만 계산하고 0010은 계산하지 않아요.
- 꼬리 Re는 시위 130 mm 기준으로 순항 19.6 m/s에서 약 17만, 실속 근처에서 약 10만이에요. 불감대가 나타나는 구간 그대로예요.
- 권고
  1. 0010을 유지하려면 Ncrit 5·7·9와 25 % 트립 조건으로 극곡선을 다시 계산해 CDCL에 넣어요.
  2. 아니면 꼬리 스파를 Ø8로 바꿔 0009로 돌아갈 수 있는지 보도록 rev3 변경 요청에 올려요.

### 1-9. Ncrit/트립 — 미해결
- `xfoil/*.pol` 수정 시각은 05:54~05:55이고, `run_xfoil.py`는 `def run(..., ncrit=9)`만 써요.
- Ncrit와 난류 세기의 관계는 대략 Tu 0.09 %일 때 N≈10, 0.4 %일 때 N≈6, 1.2 %일 때 N≈3이에요. 야외 비행은 3~6이 현실적이에요. ([XFOIL 사용 설명서](https://archive.aoe.vt.edu/mason/Mason_f/XFOILman.pdf), [Selig 저Re 강의](https://m-selig.ae.illinois.edu/pubs/Selig-2003-VKI-LRN-Airfoil-Design-Lecture-Series.pdf), [저Re 난류 영향 논문](https://www.researchgate.net/publication/353346936_Effect_of_turbulence_intensity_on_low_Reynolds_number_airfoil_aerodynamics))
- 좋아진 점도 있어요. 추가 항력 `CDO_EXTRA = {'vtol': 0.025, 'plane': 0.012}`를 구성별로 나눴어요(`run_avl.py:11`).

### 1-8. SM / 모터 위치 조정 — 미해결
| 출처 | NP (% MAC) | SM (CG 30.2 %) |
|---|---|---|
| 손계산 (computeDesign) | 47.7 | 17.7 % |
| AVL 전체 | 52.8 | 22.6 % |
| AVL 날개+꼬리 (동체 없음) | 56.5 | — |
| AVL 날개만 / 날개+동체 | 24.8 / 21.3 | 동체 효과 −3.5 % MAC |

- 여전히 권장 범위(5~15 %)보다 커요. 첫 비행에는 문제없어요.
- 하지만 CAD에는 붐의 리프트 모터 위치 조정 여유가 없어요. `design/cad/*.py`에서 "slot", "슬롯", "adjust"를 검색해도 모터 관련 결과가 없어요.

---

## 2. 새 지적 사항

### N1. 해석 무게 4.4 kg ≠ 무게 모델 5.15 kg → 실속 요구를 지키지 못해요 (높음)
- **해석 무게가 목표값에 고정돼 있어요.**
  - `results.json`의 `mass.vtol`은 `m 4.4, m_budget 5.144, scale 0.855`예요.
  - 즉 무게 항목을 0.855배로 **줄여서** 4.4 kg에 맞췄어요. 관성모멘트(Ixx, Iyy, Izz)도 같이 줄었어요.
  - `verify.py`도 b=1800 추정 무게를 5.148 kg으로 보고해요.
- **실속 속도** (밀도 1.225, S 0.423 m²)

  | 무게 | 손계산 CLmax 1.25 | AVL 임계단면 CLmax 1.179 |
  |---|---|---|
  | 4.4 kg | 11.54 m/s | 11.89 m/s |
  | 5.15 kg | 12.49 m/s | **12.86 m/s** |

  - `REQUIREMENTS.md`는 "실속 약 10 m/s"예요.
  - 그런데 computeDesign은 시위가 고정된 경우 기준을 "상한 ≤ 12 m/s"로 바꿔서 초록으로 표시해요(`airframe_design.html:835`). **요구와 점검 기준이 서로 달라요.**
  - 시위 235 mm가 출력 크기 제약으로 고정돼 있어서, 형상만으로는 10 m/s를 맞출 수 없어요. 그러니 요구 쪽을 다시 정해야 하고, 그건 `CHANGE_REQUESTS.md`에서 사용자가 결정할 일이에요.
- **ArduPilot 속도 설정도 영향을 받아요.**
  - computeDesign은 `Q_ASSIST_SPEED = 1.1·Vs`, `AIRSPEED_MIN = 1.3·Vs`를 손계산 Vs 11.54 기준으로 내보내요(`airframe_design.html:1580-1581`). 결과는 12.7 m/s와 15 m/s예요.
  - 실제 무게 기준 AVL Vs는 12.86 m/s예요. 그러면 **Q_ASSIST_SPEED가 실속 속도보다 낮아져요.**
  - ArduPilot 권장: AIRSPEED_MIN은 실속의 1.25배 이상이고 최대 뱅크에서도 실속하지 않는 속도예요. Q_ASSIST_SPEED는 AIRSPEED_MIN보다 약 3 m/s 낮되 실속보다는 높게 둬요. ([ArduPilot Airspeed Parameters](https://ardupilot.org/plane/docs/airspeed-parameters-setup.html), [Assisted Fixed-Wing Flight](https://ardupilot.org/plane/docs/assisted_fixed_wing_flight.html))
  - 5.15 kg이면 AIRSPEED_MIN이 16.1 m/s 이상이어야 해요. 순항 19.6 m/s(1.52 Vs)와의 간격이 좁아요.
  - 순항 CL도 0.434에서 0.507로 올라가요.
- **권고**
  1. 공력 해석은 목표 무게(4.4)와 **현재 추정 무게(5.15)를 둘 다** 돌려요. 결과에는 `m_used`와 `m_budget`을 나란히 적어요.
  2. 실속 요구(10 m/s)와 computeDesign 점검 기준(12 m/s)의 차이를 `CHANGE_REQUESTS.md`에 올려 사용자가 정하게 해요.
  3. ArduPilot 속도 표는 "AVL Vs × 실제 무게" 기준으로 만들어요.

### N2. 다운워시: 손계산은 꼬리 높이를 빼고, AVL은 후류를 평평하게 둬요 (중간)
- 손계산은 `deps = 2·aw/(π·AR)` = 0.372예요(`airframe_design.html:478`). Glauert 식이고 꼬리 높이 보정이 없어요. 여기에 `etaT = 0.90`도 곱해요.
- USAF DATCOM 경험식은 dε/dα = 4.44·[K_A·K_λ·K_H·√cosΛ]^1.19이고, 꼬리 높이 보정이 들어가요.
  - K_A = 1/AR − 1/(1+AR^1.7)
  - K_H = (1 − h_H/b)/(2·l_H/b)^(1/3)
  - 출처: [Chinese J. Aeronautics 2023 – downwash modelling](https://www.sciencedirect.com/science/article/pii/S1000936123000961), [ERAU IJAAA 다운워시 예측](https://commons.erau.edu/cgi/viewcontent.cgi?article=1336&context=ijaaa)
  - AR 7.66, λ 1, h_H 155.5 mm, l_H 753.75 mm, b 1800을 넣으면 K_A 0.100, K_H 0.969 → **dε/dα ≈ 0.28**이에요.
- AVL에서 꼬리 기울기 비율(배치 상태/단독)은 0.70이에요(`results.json` downwash.ratio). η=1로 보면 dε/dα ≈ 0.30이에요. 즉 **DATCOM과 AVL은 맞고, 손계산만 약 0.09 보수적**이에요.
  - 손계산의 꼬리 효율 항은 0.9·(1−0.372)=0.565이고 AVL은 0.70이에요.
  - SM 차이 5 % MAC의 대부분이 여기서 나와요.
- AVL의 후류 조각은 x축과 평행해요. 받음각이나 플랩 각이 커지면 실제 후류와 꼬리 사이 높이가 달라지지만 AVL은 이를 반영하지 않아요. 푸셔 후류와 리프트 로터 후류(천이 구간)도 모델에 없어요. ([AVL User Primer](https://web.mit.edu/drela/Public/web/avl/AVL_User_Primer.pdf), [HAW Hamburg AVL 논문](https://www.fzt.haw-hamburg.de/pers/Scholz/arbeiten/TextBudziak.pdf))
- **권고**
  1. 손계산은 "보수적 하한"으로 그대로 둬요. 대신 DATCOM 값(0.28)을 참고 열로 함께 보여 줘요(computeDesign 담당에게 요청).
  2. CG 앞뒤 한계는 손계산 NP 기준을 유지해요.
  3. 천이 구간의 피치 모멘트는 비행 로그로 확인해요.

### N3. AVL에 붐·리프트 모터 포드·멈춘 프롭이 없어요 (중간)
- `avl_model.py`가 만드는 BODY는 `Fuselage` 하나뿐이에요(`avl_model.py:86-88`). 붐 2개와 모터 포드 4개는 없어요.
- CG 앞쪽 포드와 프롭은 불안정 방향이에요. 그래서 실제 NP는 AVL 값보다 앞일 가능성이 커요(추정).
- 해석 쪽(`avl/`)은 ∩ 꼬리를 따로 떨어진 면으로 두고, 내보내기 쪽(`exporters.js:141-177`)은 `COMPONENT`로 묶어요. 같은 형상인데 NP가 다르게 나오는 원인이 그대로 남아 있어요(이전 README 4-1항).
- 멈춘 리프트 프롭의 방향에 따라 항력이 최대 30 %, L/D가 최대 36 % 달라져요. 자연스럽게 저항이 작은 방향으로 멈출 확률은 낮아요. ([AST 2023 – stationary lift propellers](https://www.sciencedirect.com/science/article/pii/S1270963823004492), [eVTOL lift+cruise 프롭 항력](https://www.sciencedirect.com/science/article/abs/pii/S1270963820311111), [Aeronautical Journal 2025](https://eprints.gla.ac.uk/349858/2/349858.pdf))
- **권고**
  1. AVL에 붐을 BODY 2개로 추가하는 변형을 하나 돌려 NP 민감도를 봐요.
  2. 다음 단계는 OpenVSP/VSPAERO예요. 붐, 포드, 액추에이터 디스크를 넣어 안정 미계수를 계산하고 프롭 각도별 항력을 봐요. VSPAERO는 안정 미계수와 액추에이터 디스크를 지원해요. ([VSPAERO 고급 튜토리얼](https://openvsp.org/wiki/lib/exe/fetch.php?media=workshop20:vspaero_gui_tutorial_-_advanced.pdf), [HAW Hamburg VSPAERO 액추에이터 디스크](https://www.fzt.haw-hamburg.de/pers/Scholz/arbeiten/TextBayonFernandez.pdf))
  3. `export/`의 VSP3 파일은 06:06 옛 형상이니 다시 만들어야 해요.
  4. CD0 추가분 0.025는 프롭 방향 ±30 % 범위로 감도 표를 함께 내요.

### N4. "풍동형" CLmax 표가 독립 검증이 아니에요 (중간)
- `run_avl.py`의 `clmax_real(Re)`는 docstring대로 "design table CLmax3D(Re)/0.9"예요. computeDesign의 3D 표를 0.9로 나눠 2D 값을 만들어요.
  - 그래서 AVL 실속(1.179)은 손계산(1.25)과 **같은 가정에서 나온 값**이에요. 서로 다른 방법으로 확인했다고 보기 어려워요.
  - XFOIL 경로(`clmax_xfoil`)는 1.354로, 알려진 대로 약 0.2 높게 나와요.
- 임계단면법은 단순하고, 후퇴각이 있는 날개에서는 낙관적이에요. 비선형 양력선법은 2D 비선형 양력곡선으로 3D CLmax와 실속 진행을 더 잘 잡아요. 저Re 소형 UAV에 쓰인 사례도 있어요. ([NASA 반경험 저속 공력 예측](https://ntrs.nasa.gov/api/citations/20150006019/downloads/20150006019.pdf), [Karali 외 2021 비선형 양력선 UAV](https://journals.sagepub.com/doi/full/10.1177/17568293211016817))
- 2025년 기준으로는 NeuralFoil(AeroSandbox)이 XFOIL을 학습한 대체 도구예요. 수렴이 보장되고 신뢰도 값을 함께 줘서, Ncrit와 Re를 넓게 훑을 때 편해요. 다만 Re 10만 아래에서는 불안정하다는 보고가 있어요. ([NeuralFoil GitHub](https://github.com/peterdsharpe/NeuralFoil), [NeuralFoil arXiv 2025](https://arxiv.org/pdf/2503.16323))
- **권고**
  1. 2D CLmax는 UIUC 풍동 SD7062 데이터를 직접 표로 넣어요(트립 유무 포함). 설계 표에서 거꾸로 만들지 않아요.
  2. 실속 판정은 "임계단면(풍동값)"과 "XFOIL Ncrit 5" 두 값을 범위로 보고해요.
  3. 실속 속도의 최종 판정은 비행시험이에요.

### N5. 나선과 워시아웃·상반각을 한 번에 정해야 해요 (중간)
- 1-3과 1-4에서 봤듯이 두 파라미터가 서로 반대로 작용해요.
- "변형안 표 하나(상반각 0/1/2° × 워시아웃 0/1.5/4°)에서 저속 나선 ≥ 4 s, 순항 ≥ 8 s, CLmax 최대"를 기준으로 하나를 골라 `DECISIONS.md`에 적어요.
- 이건 rev3 범위(`CHANGE_REQUESTS.md`)에 올릴 공력 항목이에요. 지금 대기열에는 공력 항목이 하나도 없어요.
- ArduPilot은 FBWA/AUTO에서 약한 나선 불안정을 잡아 줘요. 그래도 MANUAL 비상 비행을 생각하면 Level 3(4 s) 이상은 지켜야 해요.

### N6. 검증 진입점에 공력 점검이 없어요 (낮음, 도구로 바로 고칠 수 있음)
- `tools/verify.py`는 HTML/JS 문법, computeDesign 스모크, CAD 결과만 봐요. 공력 결과는 STALE인지조차 판정하지 않아요.
- 제안: `verify.py`에 `[4] aero` 단계를 추가해요. 읽기 전용이에요.
  - `design/analysis/avl/b1800/results.json`의 `hash.shape` ≠ `shape_hash(design/cad/geom_1800.json의 G)` → FAIL
  - `mass.vtol.m`과 `m_budget`의 차이가 10 %를 넘음 → WARN
  - 저속 나선 2배 시간 < 4 s → WARN
  - `stall.vtol.real.Vs` > 요구 실속 + 0.5 m/s → WARN
  - `aero_summary.md` 수정 시각 < `results.json` 수정 시각 → STALE
- `design/analysis/scripts/geom_hash.py`를 import하면 해시 로직을 따로 복사할 필요가 없어요.

### N7. 비행 후 모델 보정 계획 (낮음)
- ArduPilot Plane/QuadPlane에는 SYSID 모드가 있어요. FBWA, AUTO, CRUISE 위에서 주파수 스윕(chirp)을 넣고 로그를 남겨요. 이 로그로 피치·롤 응답 모델(디지털 트윈)을 만들 수 있어요. ([ArduPilot System ID](https://ardupilot.org/plane/docs/common-systemid-mode.html), [System ID 운용](https://ardupilot.org/plane/docs/common-systemid-mode-operation.html))
- 첫 비행 로그에서 확인할 것은 세 가지예요.
  - 순항 전류로 CD0를 역산해요.
  - 승강타 트림과 CG로 NP를 역산해요.
  - 롤 스텝 뒤의 뱅크 발산 시간으로 나선 2배 시간을 재요.
- AVL 모델 보정 절차로 시험 계획에 넣어요.

---

## 3. 지금 할 일 (우선순위)
| 순위 | 할 일 | 담당 | 근거 |
|---|---|---|---|
| 1 | AVL을 5.15 kg으로도 실행. 실속 10 m/s 요구와 computeDesign "≤12" 기준 차이를 `CHANGE_REQUESTS.md`에 올림 | 해석 담당 / 사용자 | N1 |
| 2 | 상반각 × 워시아웃 변형안 표를 완성하고 하나를 골라 `DECISIONS.md`에 기록 | 해석 담당 → 사용자 | 1-3, 1-4, N5 |
| 3 | 꼬리 0010: Ncrit 5·7·9·트립 극곡선을 만들어 CDCL을 0010으로 교체. 또는 Ø8 스파 + 0009 검토를 rev3에 올림 | 해석 담당 / 통합 담당 | 1-7, 1-9 |
| 4 | `verify.py`에 공력 해시·무게·나선 점검 추가 | 하네스 담당 | N6 |
| 5 | README / aero_summary / aero_report / export 재생성 | 해석 담당(작업 종료 후) | 1-5 |
| 6 | 붐 BODY 변형 AVL, 다음 단계 VSPAERO(프롭 방향 항력) | 해석 담당 | N3 |
| 7 | 2D CLmax를 UIUC 풍동 데이터 표로 교체, 실속을 범위로 보고 | 해석 담당 | N4 |

## 4. 한계
- `design/analysis/`는 다른 워크플로가 지금 바꾸고 있어서, 이 문서의 숫자는 20:23~20:26 스냅샷이에요. 상반각 변형안 결과는 아직 볼 수 없었어요.
- 이번에는 XFOIL과 AVL을 직접 다시 돌리지 않았어요. 다운워시 DATCOM 값은 손계산이라 추정이에요.
