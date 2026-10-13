# SITL 비행 시뮬레이션 보고 — 트윈붐 쿼드플레인 (ArduPlane 4.7.1)

작성 2026-10-09 (Track C, `design/sim/` 전용). 결과는 모두 **SITL 모델 기준 추정**이다. 실기체 측정값이 아니다. **6장(S7)에 갱신 기체 9.05 kg · 붐 다리 항력 · 배터리 21 V 천이 재시험 추가.**
원자료: `results/results.json`, 그림: `results/plots/*.png`, 재현 스크립트: `run_all.sh`.

## 1. 무엇을 돌렸나

- **ArduPilot SITL** `Plane-4.7.1` (태그 dbe7921). WSL Ubuntu 22.04에서 `./waf configure --board sitl && ./waf plane`로 빌드했다(약 1.5분).
  사용자가 이미 가진 `~/ardupilot`(Plane 4.5.7, 다른 프로젝트용)은 건드리지 않았다. 따로 `~/ap471`에 받았다.
- **모델**은 ArduPilot 내장 `quadplane`(SIM_QuadPlane = SIM_Plane 공력 + SIM_Frame 리프트 4발)이다.
  JSON 하나(`model/twinboom_quadplane.json`)에 이 기체 값을 넣었다. 푸셔 모델은 작은 패치로 고쳤다(아래 2.3).
- **파라미터**는 `flight.js` 표를 그대로 넣었다(`params/twinboom_flightjs.parm`, 80개).
  SITL에 하드웨어가 없는 항목 56개(채널 배치, DShot, CAN, 대기속도계 종류, 노치)는 뺐다.
  SITL 전용 덮어쓰기는 `params/sitl_overrides.parm`에 따로 두었다.
- **시나리오 8개**를 돌렸다. 모두 lockstep 방식이고 `--speedup 10`이다.

| 이름 | 내용 |
|---|---|
| s1_hover | QLOITER 26 m 호버 150 s, Q_M_THST_HOVER 학습 (시작값 0.25), QLAND |
| s2_mission | AUTO: VTOL 이륙 30 m → 천이 → 60 m 사각 경로 약 3.4 km → 역천이 → VTOL 착륙 |
| s3a / s3b | 고정익 순항 중 집에서 약 820 m 지점에서 배터리 LOW 발동. BATT_FS_LOW_ACT 6(flight.js 값)과 1(RTL)을 비교 |
| s4_rcloss | QLOITER 호버 중(집에서 65 m, 26 m 높이) RC를 끊음(SIM_RC_FAIL=1) |
| s5a / s5b | FBWA 100 m에서 스로틀 0 + 기수 끝까지 들기. Q_ASSIST_SPEED 18(flight.js 값)과 0(끔)을 비교 |
| s6_margins | 배터리 끝 21 V에서 호버와 최대 상승, 바람 8 m/s(난류 2) 호버 |

## 2. 모델 (근거와 한계)

### 2.1 질량·관성 (`tools/make_model.py` → `data/inertia.json`)
- 질량은 computeDesign `mVtol` **8.9 kg**이다. SIM_QuadPlane이 JSON 질량에 1.5를 곱하므로 JSON에는 5.933을 넣었다.
- 관성은 `design/cad/out/mass_cg.json`(2026-10-08 22:40, 8.607 kg)의 점질량 127개를 합해서 구했다.
  computeDesign에서 x 486 한 점에 몰려 있던 리프트 모터·프롭·ESC·붐 전선·서보는 실제 위치로 나눴다(ESC 위치는 추정).
  그 뒤 8.9 kg에 맞게 같은 비율로 키웠다. 결과는 **Ixx 0.98 · Iyy 1.11 · Izz 2.00 kg·m²**이다.
- 리프트 모터 위치는 CG(x 494, z 41) 기준이다: 앞 +0.523 m, 뒤 −0.507 m, 좌우 ±0.365 m, 위 0.076 m.

### 2.2 리프트 (SIM_Frame)
- 모터당 최대 추력은 22.2 V에서 38.9 N이다(T-MOTOR 표, computeDesign `lift.Tmax`).
  SITL은 추력을 전압²에 비례시키므로, 만충 25.2 V에서는 50.2 N이다. 이 값에서 `hoverThrOut` 0.290을 정했다.
- 호버 전력은 모터당 342 W이다(computeDesign `PhovE`). 여기서 W/N 15.7을 얻어 `refCurrent`를 정했다.
  그래서 호버 전류 56 A는 computeDesign과 같다. 이것은 넣은 값이 그대로 나온 것이고, 따로 검증된 값이 아니다.
- `Q_M_THST_EXPO` 0.73은 flight.js 값이다.

### 2.3 공력·푸셔 (SIM_Plane)
- 기하는 S 0.482 m², b 2.05 m, c 0.235 m이다.
- 양력은 CLα 5.08/rad(날개 + 꼬리, computeDesign aw/at/deps)이고, 순항점(CL 0.64, α 2.75°)을 지나게 CL0 0.396으로 맞췄다.
  실속 시그모이드의 alpha_stall은 13.6°이다. 이 값은 모델 안에서 CL 최대가 1.25가 되도록 정했고, 그래서 **실속속도가 15.4 m/s**가 된다.
- 항력 극선은 computeDesign `dragAt`(8.9 kg, 16~30 m/s)에 맞춘 값이다: CD0 0.051, e 0.72.
- 안정·조종 미계수는 손 계산 추정이다. Cmα −1.23(SM 0.243), Cmq −18.6, Cnβ 0.091, Clp −0.65, 타 효율 0.45~0.60 등이다.
  SIM_Plane은 모멘트(N·m)를 관성으로 나누지 않고 그대로 각가속도로 쓴다. 그래서 모멘트 계수를 Ixx/Iyy/Izz로 미리 나눠 넣었다.
- **푸셔 패치** (`patches/sim_plane_pusher.patch`, SITL 소스 3개 파일, 30줄): 원래 SITL 푸셔는 추력이 2 kg·g/0.7 ≈ 28 N으로 고정되고 속도의 영향이 없다.
  패치로 T = 26.4 N·(vs²·thr² − vs·thr·V/70.9)를 넣었다. 이 식은 computeDesign의 AT3520 + APC 12×10E 곡선에 맞춘 것이다.
  전류도 고쳤다: 원래 20·thr A이던 것을 40.5·thr³ A로 바꿨다.
- **한계**
  - 프롭 후류가 날개에 주는 효과와 지면 효과는 없다.
  - 리프트 모터가 전진 비행에서 받는 항력과 비대칭 추력도 없다(SIM_QuadPlane이 frame drag를 끔).
  - 요 토크는 SITL의 단순식이다(모터 3° 기울임은 넣지 않았다).
  - 전장(FC 등) 전류가 없다.
  - 진동과 붐 공진은 모델에 없다. 그래서 노치·필터 파라미터는 시험하지 못했다.
  - 순항 스로틀·전류는 패치의 rpm ∝ 스로틀 가정에 기댄다.

## 3. 결과

### 3.1 호버와 호버 스로틀 학습 (s1, s6)
| 항목 | SITL | flight.js / computeDesign 추정 |
|---|---|---|
| Q_M_THST_HOVER 학습값 (시작 0.25, 60 s 만에 0.44, 150 s 뒤 0.454) | **0.454** | "예상 학습값 ≈ 0.56" |
| 호버 리프트 출력 PWM (만충 24.5 V) | 1654 (범위 1150~1950에서 63 %) | — |
| 호버 리프트 출력 PWM (배터리 끝 20.4 V) | 1781 (79 %), ThO 0.53 | — |
| 배터리 끝 최대 상승 (스틱 끝) | 2.7 m/s, 최대 PWM 1838 (포화 안 됨) | — |
| 바람 8 m/s + 난류 호버 | 기울기 최대 5.6°, 최대 PWM 1860 | — |
| 호버 전류 | 56 A (24.5 V) / 67 A (20.4 V) | 61.6 A (같은 W/N 입력) |
| 착지 하강률 (QLAND 최종) | **0.50 m/s**, 지면 충돌 0.49~0.51 m/s | Q_LAND_FINAL_SPD 0.5 |

- 학습값이 0.56이 아니라 0.45인 이유가 있다. ArduPilot은 추력을 **Q_M_BAT_VOLT_MAX(25.2 V) 기준 최대 추력**에 대한 비율로 학습한다(전압 보상).
  flight.js는 22.2 V 최대 추력 기준으로 계산했다. 25.2 V 기준 추력비는 0.435이고, SITL 학습값 0.454와 맞는다.
  이 차이는 모델 오차가 아니라 정의의 차이다. 그래서 실기체에서도 약 0.43~0.47이 나올 것으로 본다(추정).

### 3.2 VTOL 이륙 → 천이 → 순항 → 역천이 → 착륙 (s2)
| 항목 | SITL | computeDesign / flight.js |
|---|---|---|
| 천이 시작 → AIRSPEED_MIN 21 m/s | **10.2 s** | tAcc 11.4 s |
| 천이 시작 → 완료 (+ Q_TRANSITION_MS 5 s) | 15.2 s, 지상 거리 227 m | — |
| 천이 중 고도 | **고도 손실 0 m** (AUTO, 30 → 37 m 상승) | — |
| 천이 중 최대 전류 | **95 A** (리프트 + 푸셔 100 %) | — |
| 순항 22 m/s 스로틀 | **70 %** (피치 0.2°) | TRIM_THROTTLE 64 |
| 순항 전류 (푸셔만, 패치 모델) | 14.2 A | Icr 17.7 A (전장 포함) |
| 역천이 (airbrake → position2) | 9.2 s, 163 m, 고도 +2 m(최대 +4.5), 착륙점 넘침 3.7 m | Q_TRANS_DECEL 2 → 121 m |
| 착륙 위치 오차 | 0.04 m | — |

- 천이는 Q_TRANS_FAIL 30 s의 1/3 안에 끝났다. 순항 대기속도는 21.2~22.6 m/s로 유지됐다.
  다만 AIRSPEED_MIN 21과 순항 22 사이 여유가 1 m/s뿐이다. 선회 직후 TECS가 스로틀을 86~100 %까지 올렸다.

### 3.3 안전장치 (s3, s4)
| 시나리오 | 결과 |
|---|---|
| s3a 배터리 LOW, **BATT_FS_LOW_ACT 6** (flight.js) | LOITERALTQLAND → 16 s 뒤 QLAND. **집에서 671 m 떨어진 그 자리에 착륙**했다. 발동 뒤 사용 429 mAh |
| s3b 배터리 LOW, BATT_FS_LOW_ACT 1 (RTL) | 고정익으로 귀환 → Q_RTL_MODE 1로 집 위 QRTL → **집에서 0.2 m에 착륙**. 820 m 귀환 + 착륙에 1294 mAh, 116 s |
| s4 RC 끊김 (QLOITER, 65 m) | 1.5 s 만에 "RC Short Failsafe: switched to QRTL"(Q_OPTIONS 32) → 집에서 0.06 m에 착륙, 0.51 m/s |
| (덤) 울타리 | 첫 s5 판의 3 km 직선 경로가 FENCE_RADIUS 1500에 걸려 RTL → QRTL로 바르게 돌아왔다 |

- flight.js의 설명에는 BATT_FS_LOW_ACT 6이 "고정익으로 돌아와 ... QLAND"라고 되어 있다. 하지만 4.7.1 SITL에서는 **집으로 돌아오지 않고 그 자리에서 내려왔다**.
  LOW 예비량 6550 mAh는 820 m 귀환에 든 1294 mAh의 약 5배다. 그래서 귀환을 택해도 여유가 있다(추정).

### 3.4 실속 근처 (s5)
| 시나리오 | 결과 |
|---|---|
| s5a Q_ASSIST_SPEED 18 | 기수를 든 지 2.0 s 뒤 대기속도 17.7 m/s에서 도움이 시작됐다. **고도 손실 6.3 m**. 30 s 뒤 "Transition failed" → QRTL(Q_TRANS_FAIL_ACT 1)로 집에 착륙 |
| s5b Q_ASSIST_SPEED 0 (끔) | 실속 → 회복하지 못하고 **95 m에서 추락**(지면 충돌 6.5 m/s) |
| (덤) 처음 판에서 스틱 방향을 잘못 줌 → 35 m/s 급강하 | 고도 도움(Q_ASSIST_ALT 15)이 10.5 m에서 켜졌지만 −10 m/s 하강을 멈추지 못하고 충돌. 잘못된 조작에 대한 결과로만 본다 |

## 4. flight.js 파라미터 권고 (flight.js는 고치지 않았다 — 설명서 담당이 판단)

1. **Q_M_THST_HOVER 설명 고치기**: "예상 학습값 ≈ 0.56"을 **≈ 0.45**로 바꾼다. 근거는 25.2 V(Q_M_BAT_VOLT_MAX) 기준 추력비이고, SITL 학습값은 0.454였다.
   계산식은 `thrHover = (mg/4) / Tmax(4.2 V/셀)`로 바꾼다. 시작값 0.25는 그대로 써도 되지만, 0.35(예상의 약 0.8배)가 첫 이륙의 출렁임이 적다(추정).
   INS_HNTCH_MODE 1(스로틀 기준) 예비안의 INS_HNTCH_REF도 0.45로 맞춘다.
2. **BATT_FS_LOW_ACT 6 → 1 (RTL)** 검토. Q_RTL_MODE 1과 함께 쓰면 집 위에서 QRTL로 내려온다(s3b). 6은 그 자리 착륙이다(s3a, 671 m 밖).
   6을 그대로 둔다면 flight.js 설명의 "돌아와"를 "그 자리에서 선회 하강 후 QLAND"로 고친다.
3. **TRIM_THROTTLE 64 → 70** (SITL 순항 70 %, 푸셔 모델 추정). 첫 비행 CTUN.ThO로 다시 맞춘다.
4. **AIRSPEED_CRUISE 22 → 23** 검토. MIN 21과의 여유가 1 m/s뿐이라 선회·돌풍 때 TECS가 스로틀 100 %에 붙는다. 근본 원인은 실속 15.4 m/s(설계 쪽 문제)다.
5. **Q_ASSIST_SPEED 18 유지**. 꼭 켜 둔다(s5b는 끄면 추락). **Q_ASSIST_ALT 15 → 25**(= Q_RTL_ALT)를 권고한다. 큰 하강률에서 15 m는 늦다(s5 덤, 추정).
6. **Q_TRANS_FAIL 30 유지 또는 20**. SITL 천이는 10.2 s였다. 20이면 실패를 더 빨리 알아채고 QRTL로 간다.
7. **Q_TRANS_DECEL 2, Q_LAND_FINAL_SPD 0.5, Q_OPTIONS 32, Q_RTL_MODE 1 유지**. 각각 넘침 3.7 m, 착지 0.50 m/s, RC 끊김 1.5 s 뒤 QRTL이 확인됐다.
8. **FENCE_RADIUS 1500**은 그대로 두되, 장거리 임무(목표 65 km) 전에는 경로에 맞게 키운다. 3 km 직선이 울타리에 걸렸다.
9. 배선 참고 (wiring.js): 천이 중 최대 전류가 **약 95 A**다. 전원 모듈(BATT_MONITOR 4)과 주 배선이 순간 100 A 이상을 견뎌야 한다.
   리프트 ESC는 모터당 최대 약 18 A(21 V 호버 67 A ÷ 4)로, 40 A 등급에 여유가 크다.

SITL로 시험하지 못한 것: 진동 노치(INS_HNTCH_*), 자이로 필터, 게인 튜닝 값(Q_A_RAT_*). Q_A_RAT_* 시작값으로 SITL은 안정하게 호버했지만, 실기체 튜닝을 대신하지는 못한다.
대기속도계 2개 전환과 DShot도 시험하지 못했다.

## 5. 재현 방법

```bash
# Windows PowerShell 에서: wsl -d Ubuntu-22.04
cd "/mnt/c/Users/a3162/Desktop/비행기"
bash design/sim/run_all.sh --setup     # 처음: ~/ap471 에 Plane-4.7.1 받기 + 패치 + 빌드, 그 뒤 모델·파라미터·시나리오·분석
bash design/sim/run_all.sh             # 다음부터
```
- 의존성: WSL Ubuntu 22.04, git, python3 + pymavlink + matplotlib + numpy, node(설계값 추출). ArduPilot 의존성은 `Tools/environment_install/install-prereqs-ubuntu.sh`.
- 단계
  1. `tools/extract_design.js`: computeDesign + flight.js → `data/design_inputs.json`
  2. `tools/make_model.py`: `model/*.json`, `data/inertia.json`
  3. `tools/make_params.py`: `params/*.parm`
  4. `scenarios/s*.py`: SITL 실행, 로그는 `~/qpsim_runs`(git 제외)
  5. `tools/analyze.py`: `results/`
- 주의
  - SITL `--model quadplane:<JSON>`은 **절대 경로를 읽지 못한다**. 그래서 실행 폴더에 복사해 상대 경로로 준다.
  - JSON에 문자열 값이나 지수 표기가 있으면 파싱에 실패한다.
  - SITL에서 RC2를 높게 주면 기수가 든다.
  - `RC_OVERRIDE_TIME -1`은 스크립트 RC가 끊긴 것을 RC 실패로 보지 않게 하려는 SITL 전용 설정이다.
- 설계값(computeDesign 8.9 kg 등)이 바뀌면 1~5단계를 다시 돌린다. 지금 결과는 2026-10-08 computeDesign(mVtol 8.9)과 mass_cg(8.607 kg) 기준이다.
  무게 닫힘을 9.05 kg으로 다시 잡으면 호버 학습값은 약 0.46으로 오를 것으로 본다(추정, 질량에 비례).

---

## 6. 천이 재시험 S7 — 갱신 기체 9.05 kg, 붐 다리 항력, 배터리 처짐 (2026-10-09)

결과는 모두 **SITL 모델 기준 추정**이다. 원자료: `results/s7_results.json`. 그림: `results/plots/s7_*.png`, 비교 그림은 `s7_compare.png`.
재현: `run_all.sh` 5단계. 시나리오는 `scenarios/s7_transition.py`, 분석은 `tools/analyze_s7.py`.

### 6.1 바꾼 것
- **변형 모델 2개**: `tools/extract_design.js --in/--out/--legtrim`, `SIM_VARIANT=bare|fair`로 `make_model.py`·`make_params.py`를 돌렸다.
  | | 맨 다리 (bare) | 덮개 + 엘보·발 다듬기 (fair) |
  |---|---|---|
  | 질량 | 9.05 kg (computeDesign `mVtol` 9.05) | 9.138 kg (+88 g, 푸셔 조사 2-2 B안) |
  | 다리 f (4개) | 0.0190 m² (Ø18 관, computeDesign `fParts.gear`) | 0.0042 m² (관 CD 0.10 + 엘보·발 CD × 0.4, 추정) |
  | 항력 극선 맞춤 (16~30 m/s) | **CD0 0.0865**, e 0.716 | **CD0 0.0526**, e 0.715 |
  | 항력 @21 / 22 m/s | 14.3 / 15.1 N | 9.9 / 10.3 N |
  - CD0는 푸셔 조사의 약 0.083보다 조금 높다. rev3.5에서 다리 관이 Ø16에서 Ø18로 바뀌었기 때문이다.
  - 파라미터는 지금 flight.js 값이다(`params/twinboom_flightjs_<v>.parm`). TRIM_THROTTLE 75, AIRSPEED_CRUISE 22, MIN 21, Q_TRANS_FAIL 35, BATT_FS_LOW_ACT 1, Q_ASSIST_ALT 25가 들어 있다.
- **푸셔 패치 두 곳 고침** (`patches/sim_plane_pusher.patch`, 다시 빌드함)
  1. `thrust_vref`를 22.2에서 **21.6 V**로 바꿨다. computeDesign `pushPerf.T`는 공칭 6×3.6 V에서 푼 값이다. 옛 값으로는 추력이 약 5 % 작게 나왔다.
     지금 SITL 추력은 computeDesign M1 곡선과 −4~+1 % 안에서 맞는다(21.6 V와 21 V `Tsag` 모두 대조).
  2. 푸셔 전류 `I = Imax·thr³·(V/21.6)²`. 옛 패치는 전류를 `battery.set_current` **뒤에** 더했다. 그래서 푸셔 전류가 배터리 소모와 전압 처짐에 들어가지 않았다.
     지금은 들어간다. 이 고침 때문에 1~5장(S1~S6) 결과는 옛 패치 기준으로 남는다. 순항 전류·mAh가 조금 작게 나왔을 수 있다.
- **배터리 경우 2가지**
  - **25**: 만충 25.2 V에서 시작한다. SITL 감쇠 모델(내부 저항 0.006 Ω)을 쓰고, 비행 중 24.0~24.5 V였다.
  - **21**: 시동 뒤 호버 중에 `SIM_BATT_CAP_AH 0`, `SIM_BATT_VOLTAGE 21`을 넣는다. 그러면 **21 V로 고정**되고 처짐이 없다. T1~T3이 말하는 "21 V"와 같은 조건이다.
    이때 전압 실패 안전은 끈다(`params/s7_batt21.parm`).
- **순서**: QLOITER 30 m 호버 60 s → AUTO 수평 천이(30 m 유지) → 22 m/s 1150 m 다리 → 23 m/s 1150 m 다리 → 22 m/s로 직진하며 30 → 110 m 최대 상승(CONTINUE_AND_CHANGE_ALT) → VTOL_LAND.

### 6.2 결과 (기본 flight.js 파라미터)
| 항목 | 맨 다리 · 만충 | 맨 다리 · 21 V | 덮개 · 만충 | 덮개 · 21 V |
|---|---|---|---|---|
| 호버 ThO = Q_M_THST_HOVER 학습 | 0.458 | 0.523 | 0.462 | 0.529 |
| 호버 리프트 PWM / 전류 | 1662 / 57 A | 1765 / 67 A | 1665 / 58 A | 1768 / 68 A |
| **천이 0 → 21 m/s** | **12.7 s**, 152 m | **실패** — 20.4 m/s에서 멈춤 → 35 s에 "Transition failed" → QRTL | **11.0 s**, 121 m | **17.1 s**, 211 m |
| 천이 완료 (+5 s) / 고도 변화 | 17.7 s / −0.1 m | — / 고도 유지(QRTL 25 m) | 16.0 s / −0.04~+0.6 m | 22.1 s / −0.25 m |
| Q_TRANS_FAIL 35에 걸림? | 아니오 (여유 2.8배) | **예** | 아니오 (3.2배) | 아니오 (2.0배) |
| 21 m/s 직전 가속 (SITL dV/dt) | 0.64 m/s² | ≈ 0 | 1.20 | 0.44 |
| 천이 중 최대 전류 | 97 A | 100 A | 98 A | 101 A |
| 순항 22 m/s 스로틀 / 전류 | 82 % / 28.7 A | (못 감) | **71 %** / 18.4 A | 82 % / 21.4 A |
| 순항 23 m/s 스로틀 / 전류 | 85 % / 31.8 A | (못 감) | 73 % / 20.0 A | 85 % / 23.3 A |
| 최대 상승 (22 m/s 명령) | 1.82 m/s (ThO 98 %) | (못 감) · TRIM 85면 **0.55 m/s** (ThO 100 %) | **2.74 m/s** | **1.52 m/s** (ThO 98 %, 대기속도 21 근처로 처짐) |
| 역천이 airbrake → position2 | 8.5 s, 160 m, 고도 +2.7 m | — | 8.5 s, 130 m, +4.3 m | 8.7 s, 164 m, +4.1 m |
| QLAND 착지 하강률 | 0.49~0.51 m/s (모든 경우, Q_LAND_FINAL_SPD 0.5) | | | |

- **맨 다리 + 21 V**: TECS가 천이 중 푸셔를 100 %가 아니라 **약 90 %**로 둔다. 이때 앞 TRIM_THROTTLE 75 + 속도 오차 P항 + 적분이 더해진다.
  21 V에서 90 % 추력은 20.4 m/s 항력과 같다. 그래서 속도가 더 오르지 않는다. AIRSPEED_CRUISE 23으로 바꿔도 실패했다(`s7_bare_21_cr23`).
- 천이 시간은 SITL이 오프라인 계산(같은 모델 식, 푸셔만 100 %, `model_offline`)보다 길다.
  맨 다리·만충은 12.7 대 9.5 s, 덮개·21 V는 17.1 대 13.6 s다. 이유는 위의 TECS 스로틀 약 90~92 %와 천이 중 기수 +2°다.
  **실기체도 같은 ArduPilot 제어를 쓰므로 SITL 쪽이 더 현실적이다**(추정).

### 6.3 파라미터 시험 (21 V 고정, 각 1회)
| 경우 | TRIM_THROTTLE | AIRSPEED_CRUISE | 천이 0 → 21 | 21 m/s 직전 가속 | 순항 22 / 23 스로틀 | 최대 상승 |
|---|---|---|---|---|---|---|
| 맨 다리 | 85 | 22 | 23.7 s (343 m) | 0.15 | 96 / 93 %, 23 m/s 유지 못 함, **다시 천이 5회 · VTOL 도움 41 s** | 0.55 m/s |
| 맨 다리 | 85 | 23 | 21.6 s (301 m) | 0.15 | 99 / 99 % | 0.54 m/s |
| 덮개 | 75 | 22 (기본) | 17.1 s | 0.44 | 82 / 85 % | 1.52 m/s |
| 덮개 | 85 | 22 | 15.6 s | 0.63 | 82 / 85 % | 1.50 m/s |
| 덮개 | 75 | 23 | 16.2 s | 0.50 | 85 / 85 % | 1.50 m/s |
| 덮개 | 85 | 23 | **15.2 s** (181 m) | **0.67** | 85 / 85 % | 1.48 m/s |
| 덮개 · 만충 | 85 | 23 | **10.1 s** (108 m) | 1.47 | 73 / 73 % | 2.75 m/s |

- TRIM_THROTTLE을 85로 올려도 만충 순항 스로틀은 73 %로 그대로다(TECS 적분이 맞춘다). 천이 중 스로틀만 오른다.
- 맨 다리·21 V에서 펜스 RTL → QRTL로 110 m 근처에서 내려올 때, **리프트 모터 1개가 PWM 1950(최대)에 닿았다**("Potential VTOL Thrust Loss", 기울기 약 20°, 하강 −3 m/s).
  덮개 경우에는 이 상황 자체가 없었다(펜스에 닿지 않음). 21 V 리프트 여유는 작다. 호버 PWM 1768은 범위의 약 81 %다.
- 덮개·21 V에서 최대 상승 뒤 바로 VTOL 접근을 시작하면 대기속도가 19 m/s였다. 그래서 "VTOL pos1 low speed"로 763 m를 VTOL로 날아왔다. 착륙은 정상이었다.

### 6.4 기준 판정 (21 V는 고정 21 V)
| 기준 | 맨 다리 | 덮개 + 다듬기 |
|---|---|---|
| **T1** 21 V 0 → 21 m/s ≤ 12 s (≤ 200 m) | ✗ 실패 (못 닿음; TRIM 85면 21.6~23.7 s) | ✗ **15.2~17.1 s** (오프라인 13.6 s도 ✗). 만충에서는 10.1~11.0 s ✓ |
| **T2** 21 V · 21 m/s 남는 가속 ≥ 0.6 m/s² | ✗ 0.34 (오프라인) / ≈ 0~0.15 (SITL) | ✓ 0.81 (오프라인) · SITL dV/dt 0.44 (기본) / 0.63~0.67 (TRIM 85) — **경계** |
| **T3** 21 V 순항 상승 ≥ 1.5 m/s | ✗ 0.55 m/s (100 %, 오프라인 0.46) | ✓ **1.48~1.52 m/s** (98 %) — 경계 |
| 지금 요구: 천이 가속 ≥ 1 m/s² (1.3·Vs 20.1, 21.6 V, 오프라인 같은 모델) | ✗ 0.58 | ✓ 1.01 (경계) |
| 지금 요구: 순항 추력 ≥ 1.2 × 항력 (22 m/s) | 1.20 (21.6 V) / 1.12 (21 V) — 경계 / ✗ | ✓ 1.76 / 1.64 |

### 6.5 권고 (flight.js·computeDesign·REQUIREMENTS는 고치지 않았다 — 담당이 판단)
1. **다리 덮개 + 엘보·발 다듬기: 예 (필수로 본다).** 맨 다리는 배터리 끝 21 V에서 **천이가 끝나지 않는다**(Q_TRANS_FAIL → QRTL).
   천이를 해도 순항에 96~99 % 스로틀이 들고, 상승은 0.5 m/s, VTOL 도움이 계속 켜진다. 덮개 쪽은 +88 g으로 이 문제를 모두 없앤다.
   다만 **덮개만으로는 T1 12 s를 SITL에서 넘지 못한다**(15.2 s). T1을 그대로 쓰려면 푸셔 조사 2순위(AT4120 KV560)가 필요하다. T/W와 함께 판단한다.
   T1을 약 18 s로 고치는 방법도 있다. 이 선택은 CHANGE_REQUESTS에서 사용자가 정한다.
2. **TRIM_THROTTLE 75 → 85** (덮개 기준). 만충 순항은 73 %로 그대로이고, 21 V 천이는 17.1 → 15.6 s, 남는 가속은 0.44 → 0.63이 된다.
   SITL 순항 스로틀은 22 m/s에서 71(만충)~82 %(21 V)이고, 23 m/s에서 73~85 %다. 첫 비행 CTUN.ThO로 다시 맞춘다.
3. **AIRSPEED_CRUISE 22 → 23** (덮개 기준). MIN 21과의 여유가 2 m/s가 되고, 천이도 약 1 s 빨라진다.
   대가는 순항 전류 +9 %(18.4 → 20.0 A)이고, 거리당 에너지는 약 +4 %다(추정). 맨 다리로는 23을 유지하지 못한다.
4. **Q_TRANS_FAIL 35 → 25** (Q_TRANS_FAIL_ACT 1 QRTL 유지). 덮개·21 V 최악이 17.1 s다. 25는 그 1.5배이고 만충 11 s의 2.3배다.
   35는 맨 다리의 "20.4 m/s에서 멈춤"을 35 s 동안 끌다가 알아챈다. 실패 원인이 시간이 아니라 추력이므로, 값을 늘려서 해결되지 않는다.
   T1을 만족하는 푸셔가 들어가면 flight.js 식 2t + 5로 돌아간다.
5. 그대로 둘 것: Q_TRANS_DECEL 2, Q_LAND_FINAL_SPD 0.5(착지 0.49~0.51 m/s), Q_TRANSITION_MS 5000(천이 고도 변화 ±0.6 m).
   Q_M_THST_HOVER 학습값은 **만충 0.46 / 21 V 0.53**이다. 4.1의 0.45 예상과 맞고, 질량 증가만큼 올랐다.
6. 배선 (wiring.js): 천이 최대 전류가 **97~103 A**다(푸셔 전류에 전압² 반영 뒤). 전원 모듈·주 배선은 순간 110 A 이상을 견뎌야 한다.
   21 V 호버는 67~68 A다.

한계: 푸셔 추력은 M1(보수적) 맞춤이다. 덮개·다듬기 CD는 문헌 범위 가정이다. 리프트 로터 면내 항력, 프롭 후류, 바람·난류는 넣지 않았다.
21 V 경우는 처짐 없는 고정 전압이다. 경우마다 1회만 돌렸다(lockstep이라 거의 결정적).
Q_TRANS_FAIL 25 자체는 SITL로 따로 돌리지 않았다(25 > 17.1 s라 걸리지 않음은 시간 비교로만 판단).

## 7. rev3.8 S7 다시 돌림 — GV293 꼬리 · 폰 + STM32 · 닫힘 9.25 kg (2026-10-11, 통합 담당, 리뷰 rev3_8 H1)

결과는 모두 **SITL 모델 기준 추정**이다. 원자료 `results/s7_results.json` (`s7_r38_*`, `s7_r37a_*`), 그림 `results/plots/s7_r38_*.png`, `s7_r37a_*.png`, `s7_compare.png`.

### 7.1 무엇을 돌렸나
- **r38** = 지금 computeDesign 기본값 (mVtol **9.25 kg**, 다리 덮개 `legFair` 1 = f 0.0088 m², GV293 꼬리), 지금 flight.js (TRIM_THROTTLE 85 · AIRSPEED_CRUISE 23 · Q_TRANS_FAIL 25).
  `node tools/extract_design.js --out data/design_inputs_r38.json` → `SIM_VARIANT=r38 make_model.py / make_params.py` → `s7_transition.py r38 25|21`.
- **r37a** (비교 기준, 계획서 4절 8 "rev3.7a 보다 나빠지지 않아야") = rev3.8 1단계 직전 커밋 (`7c8f70e~1`) 의 `airframe_design.html` + `flight.js` 를 임시 폴더에 꺼내 같은 `extract_design.js` 로 뽑음 (mVtol 9.2 kg). 관성은 두 경우 모두 지금 `mass_cg.json` (rev3.8 CAD) 을 무게에 맞춰 키운 값이라 r37a 관성은 약 0.5 % 크게 잡힘 (추정, 천이 결과에 영향 작음).
- 6장 `fair` 는 `--legtrim` (다리 f 약 0.0044) 과 옛 flight.js 였다. rev3.6c 에서 computeDesign 다리 f 가 0.0088 로 바뀌었으므로 **6장 숫자와 7장 숫자는 바로 비교하지 않는다** (21 m/s 항력 9.9 → 11.4 N 의 대부분이 이 차이).
- 모델 계수 (make_model, computeDesign 에서 추정): CD0 0.0632 → 0.0637, Cma −1.23 → **−1.04** (꼬리 AR 6.1 → 4.5, 중립점 앞으로), Cnβ 0.091 → 0.102, Cmδe 0.317 → 0.287 (/rad 단위 아님, make_model 정의). 항력 @21 / 23 m/s: 11.36 / 12.47 → 11.46 / 12.58 N (+0.9 %).

### 7.2 결과 (기본 flight.js, 각 1회 · lockstep)
| 항목 | rev3.7a 만충 | **rev3.8 만충** | rev3.7a 21 V | **rev3.8 21 V** |
|---|---|---|---|---|
| 호버 ThO (학습) / 리프트 PWM / 전류 | 0.465 / 1667 / 59 A | 0.468 / 1669 / 59 A | 0.522 / 1771 / 68 A | 0.534 / 1773 / 69 A |
| **천이 0 → 21 m/s** | 10.6 s, 114 m | **10.6 s, 116 m** | 16.5 s, 203 m | **16.8 s, 206 m** |
| 21 m/s 직전 가속 (SITL dV/dt) | 1.31 | 1.31 | 0.50 | **0.43** |
| 천이 최대 전류 | 103 A | 103 A | 103 A | 103 A |
| 순항 23 m/s 스로틀 / 전류 | 77 % / 23.6 A | 77 % / 23.9 A | 90 % / 27.4 A | 90 % / 27.7 A |
| 최대 상승 (23 m/s 명령) | 2.42 m/s | 2.38 m/s | 1.21 m/s | **1.18 m/s** |
| 역천이 / 착지 하강률 | 8.7 s / 0.5 m/s | 8.8 s / 0.5 m/s | 8.8 s / 0.5 m/s | 8.8 s / 0.5 m/s |
| 천이 뒤 VTOL 도움 · 다시 천이 · Q_TRANS_FAIL | 0 · 0 · 없음 | 0 · 0 · 없음 | 0 · 0 · 없음 | 0 · 0 · 없음 |
| 오프라인 (푸셔만 100 %) 가속 / 0 → 21 시간 | 1.41 / 9.0 s | 1.40 / 9.0 s | 0.65 / 14.7 s | 0.63 / 14.9 s |

### 7.3 판정
- **비행은 모든 경우 정상** (천이 성공, Q_TRANS_FAIL 25 에 안 걸림 — 21 V 최악 16.8 s 의 1.5 배, VTOL 도움 0, 착지 0.5 m/s).
- **rev3.7a 대비: 만충은 같고, 21 V 는 조금 나빠짐** — 천이 +0.3 s (+1.8 %), 남는 가속 0.50 → 0.43, 상승 1.21 → 1.18 m/s. 원인은 닫힘 무게 9.2 → 9.25 kg (폰 묶음 +195 g 을 반영한 닫힘, DECISIONS 2026-10-11) 과 항력 +0.9 % (꼬리, 추정). 계획서 4절 8 "나빠지지 않아야" 를 **엄밀히는 못 채움** (차이는 작음). 사용자 판단으로 넘김 (PROGRESS).
- 옛 기준 T1 (21 V ≤ 12 s) · T3 (21 V 상승 ≥ 1.5 m/s) 은 rev3.7a 에서도 이미 못 채움 (16.5 s · 1.21 m/s) — CR-L1 (천이 기준 · 푸셔 AT4120) 사용자 결정 그대로.
- SITL 은 기운 핀의 Cl_δr · Cn_β 를 AVL 로 확인한 값이 아니라 computeDesign 추정 계수로 돈다. **AVL 다시 해석 (공력 담당) 은 여전히 필요** (리뷰 H1).
