# VTOL·추진·ArduPilot 4.7 방식 재감사 (v2)

작성 2026-10-04 (KST 20:40 무렵). 이전 감사: `design/research/audit/vtol.md`, `method_audit.md` "VTOL (C)" 절.
범위: M5015 자료 품질, 12S, 호버 스로틀, 천이, 페일세이프, 파라미터 유효성, 시험 계획 T0~T7.

**주의 (움직이는 스냅샷)**: `design/modules/flight.js`·`wiring.js`(20:32 수정), `airframe_design.html`(20:09), `design/cad/`는 다른 워크플로가 지금 고치고 있어요. 아래 줄 번호와 수치는 20:32~20:40 사이에 읽은 값이에요. 이 감사에서는 어떤 설계 파일도 고치지 않았어요.

검증 명령 (읽기 전용):
- `python tools/verify.py --no-cad` → `PASS 9 FAIL 0 WARN 3`, `RESULT: PASS`. b=1800 빨간 점검: "푸셔 프롭 크기", "입력 VTOL 무게 / 무게예산 추정", "구조 무게 추정 / VTOL 무게". 추정 무게는 5.148 kg이에요.
- `computeDesign` + `flightNumbers`를 node로 불러 b=1800에서 무게 3.3 / 4.4 / 5.15 / 5.7 kg으로 계산했어요. 스크립트는 scratchpad에 있고, 결과는 아래 표에 옮겼어요.

## 0. 한눈에

| | 이전 (v1) | 지금 (v2) |
|---|---|---|
| 등급 | **C** | **C+** |
| 한 줄 | 4.12 kg에서 T/W 1.6 부족, 4.7 이름 변경 위험 | 4.7 파라미터·페일세이프·시험표는 크게 좋아졌어요. 하지만 **추진계 입력값 자체(M5015 KV·프롭·최대추력)가 확인되지 않았고 파일끼리도 서로 달라요.** 그래서 호버 스로틀, ESC 전류, T/W가 모두 ±2배 범위에서 흔들려요. 푸셔는 기하 제약 때문에 8"로 막혀 있어요. |

등급을 B 이상으로 올리지 않은 이유:
- 숫자를 만드는 원천인 모터 KV(160인지 220인지)와 "13 kg"의 뜻이 사용자 정정으로 흔들리고 있어요 (`CHANGE_REQUESTS.md` 14~16줄).
- 그런데 코드는 이 값을 `[확인 필요]` 표시 없이 확정값처럼 써요.
- CLAUDE.md 3절은 "값이 정해지지 않은 요구는 `[확인 필요]`로 표시하고, 그 값에 기대는 작업은 시작하지 않는다"고 정해요. 이 규칙을 어기고 있어요.

## 1. 이전 지적 재점검

| # | 이전 지적 | 상태 | 근거 (지금 파일) |
|---|---|---|---|
| 1 | CG 대칭 배치·X 프레임 (적절) | **유지 (fixed)** | 4.4 kg에서 xf 101 / xr 1041 / xCG 571이라 팔 길이가 470 / 470으로 대칭이에요 (`computeDesign`, node). 다만 배터리 중심 xBat 141.0이 앞 한계 xBatMin 141.1보다 0.1 mm 앞이에요. 12S 배터리를 넣으면 CG를 맞출 여유가 0이에요 (새 V-9 참고). |
| 2 | 리프트 프롭 간격 (적절) | **partial** | 15"로 커지면서 여유가 줄었어요: 디스크–동체 70 → **45 mm**, 뒤 디스크–수직꼬리 49 → **29 mm** (점검 기준 ≥ 20), 좌우 디스크 간격 219 mm(0.57 D, 데이터셋 사분위 하한 0.67 D 아래). 근거는 `geom_1800.json` `G.clr`이고 node 계산값도 같아요. 점검은 통과하지만 꼬리 쪽 와류·소음 여유가 작아요. |
| 2b | 푸셔 지면 간격 35 mm | **fixed** | `G.clr.pushGround` = 60 mm (≥ 50) |
| 3 | 3° 바깥 기울임: 각도 맞추는 방법 | **partial** | 측정 절차와 합격 기준은 들어갔어요 (`flight.js` 5-9, T1 GO "3 ± 0.5°", 732줄). 구입품 마운트 참조 모델도 3°예요 (`cad/parts_nodes.py:390`). 하지만 드릴 지그(관통볼트 구멍을 3°로 고정하는 출력물)는 아직 없어요. 지그는 NG 조치 문구에만 나와요. |
| 4 | 리프트 T/W 1.6 부족 | **partial (성격이 바뀜)** | M5015를 3.25 kgf로 두면 T/W는 4.4 kg에서 2.95, 5.15 kg에서 2.52, 5.7 kg에서 2.28이에요 (node). 숫자는 해결됐어요. 하지만 3.25 kgf 자체가 사용자 정정으로 무효가 됐어요 (`CHANGE_REQUESTS.md:14`). KV160이면 15"에서 정추력이 약 2.93 kgf라서 5.15 kg에서 T/W 2.28, 닫힘 무게 6.7 kg에서 **1.75**예요 (추정, 아래 V-1). |
| 5 | 천이 속도 (무게 바뀌면 재계산) | **fixed** | `AIRSPEED_MIN = ceil(1.3·Vs)`, `Q_ASSIST_SPEED = MIN − 3` (단 ≥ 1.05·Vs) (`flight.js:46,49`). 4.4 kg: Vs 11.5 → 16 / 13. 5.15 kg: Vs 12.5 → 17 / 14. 문서 권장값("MIN보다 약 3 m/s 낮게, 실속보다 위")과 같아요. |
| 5b | 페일세이프 | **fixed** | `BATT_FS_LOW_ACT 6` (229줄), `Q_TRANS_FAIL_ACT 1` (202줄), `Q_OPTIONS 32` (bit 5, 215줄), `BATT_FS_CRT_ACT 4`. ArduPilot Safe Operation 권장과 한 글자도 다르지 않아요. 빠진 것은 `TECS_LAND_ARSPD` 하나예요 (V-8). |
| 6 | 배터리·체공 | **partial** | 12S로 바꾸면서 6S 3500 mAh에서 12S 2600 mAh(약 115 Wh, 755 g 추정)가 됐어요. 호버만 하면 LOW 경고까지 8.3분이에요 (node). 리튬이온 2차 옵션은 부품표 문구에만 있고, 그것도 **6S 기준 옛 문구**예요 (`airframe_design.html:1516` "6S 3000~4000 mAh … 21700 6S2P"). |
| 7 | ESC·프로토콜 (AM32 + BDShot) | **partial** | 파라미터는 반영됐어요: `Q_M_PWM_TYPE 5`, `SERVO_BLH_BDMASK 240`, `INS_HNTCH_MODE 3` (`flight.js:152-177`). PWM ESC를 쓸 때의 대안도 적혀 있어요. 하지만 실제 보유 ESC(MFE 12S 40A)는 신호 방식을 공개하지 않았고, **"MFE 5015 KV160 전용, 다른 모터는 시동 문제·손상 위험"**이라고 적혀 있어요 ([MFE ESC](https://en.makeflyeasy.com/index.php/mfe-12s-40a-esc/)). 기본 파라미터 파일(DShot)과 실제로 쓸 ESC(PWM 가능성 큼)가 맞지 않아요. `SERVO_BLH_POLES 28`도 가정값이에요. |
| 7b | 4.7 이름·단위 (Q_A_ACC_*_MAX) | **fixed** | `FW = ArduPlane 4.7.1` (`flight.js:20`). `Q_A_ACC_R/P_MAX` = 400 (15", 문서 보간 800의 50 %), `Q_A_ACC_Y_MAX` 56.5, `Q_A_ANGLE_MAX` 25, `Q_WP_SPD` 5, `Q_LAND_FINAL_SPD` 0.5. 옛 이름은 비교 열에만 있어요. `fixes_flight.md`에 따르면 119개 이름을 4.7.1 목록과 대조했어요. 단 이 대조를 **자동으로 다시 하는 도구는 없어요** (V-10). |
| 7c | Q_M_THST_HOVER 시작값 | **fixed** | 시작값 0.25 = min(0.25, 0.8 × 예상값) (`flight.js:54`). `Q_M_HOVER_LEARN 2`. 다만 "예상값" 자체가 0.20~0.44 사이로 불확실해요 (V-2). |
| 8 | 웨더베이닝 | **fixed** | `Q_WVANE_ENABLE 0` → T3 뒤 1, `GAIN 1`, `HGT_MIN 3` (218-220줄) |
| 9 | 시험 계획 | **partial** | T2 테더: 붐 끝 4줄 → CG 아래 1줄, 높이 ≤ 1 m로 바뀌었고 자유 호버 대안도 있어요. 진동이 나면 게인 50 % 감소. T3: QSTABILIZE로 5 m까지 올린 뒤 QHOVER, 요 치우침 점검 추가. T6: `Q_ASSIST_SPEED = −1` 절차 추가. T7: Q_OPTIONS bit 5 확인 추가. 이상은 모두 반영됐어요. **남은 것**: T1 무게 게이트가 "총무게 ≤ 4.4 × 1.05 = 4.62 kg"(734줄)인데 추정은 5.15 kg이라 **반드시 NG**가 나와요 (v1 9-4가 그대로 남음). T0 100 % 추력대 시험의 전류 위험(V-3), QUICKTUNE 미반영(V-6). |

요약: 이전 12개 항목 중 fixed 6, partial 6, regressed 0, open 0. 단 4번은 "숫자는 해결, 근거는 무효"라서 사실상 새 문제로 옮겨 갔어요 (V-1).

## 2. 새 지적

### V-1. M5015 자료 품질: KV·프롭·최대추력이 파일마다 다르고 `[확인 필요]` 표시가 없음 — **높음**

**파일마다 다른 값**
| 위치 | KV | 기준 프롭 | 최대추력 |
|---|---|---|---|
| `airframe_design.html:225` `LIFT_MOTORS.m5015` | 220 | 15" | 3.25 kgf |
| `flight.js:25` `M5015` | 220 | 15" | 3.25 kgf |
| `wiring.js:28` `LIFT_MOTOR` | **160** | MFE 20" | 3.25 kgf |

- 실행할 때는 `wiring.js:82`가 G의 220으로 덮어써요. 그래서 문서 설명(160)과 계산(220)이 서로 달라요.

**외부 자료도 서로 달라요**
- [Unmanned Tech Fighter](https://www.unmannedtechshop.co.uk/products/mfe-fighter-vtol-pnp-2430mm): "Custom MFE 160kv Lift Motors", 20" 프롭, 최대 이륙중량 11.5 kg
- [3DXR Fighter](https://www.3dxr.co.uk/fixed-wing-c27/fixed-wing-kits-c105/make-fly-easy-mfe-fighter-2430mm-wingspan-vtol-p4609): "MFE 5015 S - KV220", 1862 프롭
- [MFE 12S 40A ESC](https://en.makeflyeasy.com/index.php/mfe-12s-40a-esc/): "MFE 5015 KV160 전용으로 최적화"
- 제조사 추력표는 검색으로 찾지 못했어요 (2026-10 기준).

**사용자 정정**
- `CHANGE_REQUESTS.md:14`: "13 kg"은 4개 최대추력이 아니라 M5015 ×4로 실제 비행한 기체의 무게예요. 그래서 3.25 kgf/모터라는 기본값 근거가 없어졌어요.
- 같은 파일 16줄은 리프트 KV를 `[확인 필요]`로 적었어요. 그런데 코드 쪽 `flight.js`·`wiring.js`에는 `확인 필요`라는 말이 한 번도 없어요 (grep 0건).

**영향 계산** (b=1800, 15", 12S, C_T 0.11, 부하 rpm = KV·V·0.85, 코드와 같은 식. 모두 추정)

| 가정 | 모터 1개 정추력 상한 | T/W 4.4 kg | T/W 5.15 kg | T/W 6.7 kg | 예상 호버 추력비 (4.4 kg) |
|---|---|---|---|---|---|
| 지금 코드 (3.25 kgf 상한) | 31.9 N | 2.95 | 2.52 | 1.94 | 0.34 |
| KV160 (KV만으로 계산) | 28.8 N | 2.67 | 2.28 | 1.75 | 0.38 |
| KV220 (전압이 허락하는 만큼) | 54.4 N | 5.0 | 4.3 | 3.3 | **0.20** |

**권장**
1. 세 파일의 M5015 상수를 하나로 합쳐요. 통합 담당이 `computeDesign` 프리셋만 남기고, `flight.js`·`wiring.js`는 G에서 읽게 해요. KV·프롭·Tmax에는 `confirmed:false` 플래그를 두고 화면에 `[확인 필요]`를 띄워요.
2. 모터 라벨 KV를 확인하고 15" 추력대 실측(T0)을 하기 전에는 리프트 추력에 기대는 CAD 변경(붐 간격, 프롭 크기)을 시작하지 않아요. CLAUDE.md 3절 규칙이에요.
3. `research/rev3_prep/m5015_max_weight.md`는 `CHANGE_REQUESTS.md`가 근거로 가리키지만 지금 폴더에 없어요 (20:37 기준 `boom_vibration_calc.py`만 있음). 링크 대상을 확인해야 해요.

### V-2. 호버 스로틀·ESC 전류·프롭 회전수를 "보수적 Tmax" 하나로 계산함 — **높음**

- `thrHover = Thov/Tmax` (`airframe_design.html:750`, `flight.js:53`)이고 Tmax = 3.25 kgf예요.
- ArduPilot의 `Q_M_THST_HOVER`는 **실제 100 % 출력에서 나는 추력 대비 비율**이에요 ([VTOL Tuning Process](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html)). KV220/12S/15"라면 100 % 추력은 3.25 kgf가 아니라 약 5.5 kgf까지 갈 수 있어요 (추정).
- 이 경우 생기는 문제 (모두 추정):
  1. **호버 추력비 약 0.20**: T2 GO 조건 "예상 0.34 ± 20 %"(`flight.js:738`)에서 벗어나 NG로 잘못 판정될 수 있어요. 반대로 0.2는 출력 분해능과 `SPIN_MIN` 0.15에 가까운 낮은 영역이라 제어가 거칠어질 수 있어요.
  2. **100 % 전기 출력 약 1.7 kW**: 운동량 이론, FM 0.55, 모터 효율 0.8 기준이에요. 부하 전압 37.7 V에서 **약 46 A**로, MFE ESC 연속 40 A와 MAD 5015급 상한 22.2 A / 1052 W([MAD 5015](https://mad-motor.com/products/mad-components-5015-ipe-v3))를 넘어요. 돌풍 회복이나 모터 포화 때 실제로 100 %가 나와요.
  3. **15" 프롭 회전수 한계**: APC MR 프롭 상한은 105,000/D = **7,000 rpm**이에요 ([APC RPM limits](https://www.apcprop.com/technical-information/rpm-limits/)). KV220 × 12S 부하 rpm은 약 8,300이에요. 카본 프롭이면 제조사 한계로 따로 확인해요.
- **권장**:
  - `computeParts`에서 "설계 기준 추력"(T/W 판정용, 보수적)과 "100 % 실제 추력"(호버비·전류·rpm용)을 나눠요.
  - 100 % 추력은 T0 실측값이 들어오기 전까지 [min, max] 범위로 보여요.
  - 실측 전에 전류 상한을 걸 수단을 파라미터 표에 넣어요. `Q_M_BAT_CURR_MAX`(배터리 전류 제한) 또는 `Q_M_PWM_MAX` 하향이에요. 4.7.1 목록에서 정확한 이름을 확인한 뒤 넣어요.

### V-3. T0 추력대 시험: 100 % 단계가 전류 상한보다 먼저 옴 — **중간**

- 지금 절차는 `flight.js:728`이에요: "스로틀 20·40·60·80·100 % 각 3 s", GO 조건 "100 % 전류 ≤ ESC 정격의 70 %".
- KV220/15"이면 100 %에서 약 46 A(추정)라서 시험 자체가 ESC·모터를 넘는 부하가 돼요. 프롭을 거꾸로 단 15" 프롭이 12S로 돌아서 위험도 커요.
- **권장**: 10 % 단위로 올리면서 전류가 ESC 정격의 70 %(28 A)나 모터 온도 상한에 닿으면 멈춰요. 그 점의 추력을 "사용 가능 최대추력"으로 기록하고, 위 V-2의 PWM_MAX/전류 제한에 그 값을 넣어요.

### V-4. 푸셔: 기하 제약으로 8"에 막혀 회전수 한계 근처 — **높음**

- b=1800에서 푸셔 프롭 상한은 8"예요. 리프트 디스크 안쪽 끝까지 y 방향 여유가 `G.clr.pushDisk` 7.9 mm라서 더 키울 수 없어요 (`airframe_design.html:536`, verify 빨간 점검 "푸셔 프롭 크기", 요구 지름 11.5").
- node 결과 (4.4 kg, 정추력 목표 0.5 W = 21.6 N, 모두 추정):

  | 무게 | 필요 rpm | 프롭 끝 속도 | 전기 출력 | KV (12S) |
  |---|---|---|---|---|
  | 4.4 kg | **17,600** | 187 m/s (M 0.55) | 약 808 W | 467 |
  | 5.15 kg | 19,050 | 203 m/s | 약 1,024 W | — |

- APC E 프롭 상한은 150,000/8 = **18,750 rpm**이에요 ([APC](https://www.apcprop.com/technical-information/rpm-limits/)). 5.15 kg에서는 이 한계를 넘어요.
- 사용자 보유 푸셔는 "M60xx 계열, KV [확인 필요]"예요 (`CHANGE_REQUESTS.md:16`). 60xx 고정자는 보통 낮은 KV·큰 프롭용이라 8"와 맞지 않아요.
- 천이 시뮬레이션(`flight.js` `Vpitch = max(1.25·Vcr, …)`)은 피치 속도를 아래에서 받쳐 줘서, 이 조건에서도 "천이 4.5 s, OK"로 나와요. 결과가 낙관적이에요.
- 푸셔 원판이 뒤 리프트 디스크 앞끝에서 40 mm, 옆으로 7.9 mm 떨어져 있어요. 고정익 비행 때 멈춘 리프트 프롭에 후류가 닿아 진동·항력이 생길 수 있어요 (추정).
- **권장** (rev3 결정 사항):
  1. 푸셔 축을 붐 높이 위나 아래로 옮기거나 리프트 디스크 뒤로 빼서 10~12"를 확보해요.
  2. 또는 푸셔 정추력 요구를 0.5 W에서 천이 시뮬레이션 기준(예: 0.3 W)으로 낮추는 근거를 만들어요.
  3. 천이 모델에서 `Vpitch` 하한을 없애고 실제 프롭 피치·rpm으로 계산해요.

  보유 M60xx의 KV를 확인하기 전에는 푸셔 마운트 CAD를 확정하지 않아요.

### V-5. 12S와 맞지 않는 남은 문구 — **중간**

- 기본 FC 권장은 `airframe_design.html:1531` "Matek H743-WING V3"예요. 이 보드의 입력은 **8~36 V(3~8S)**라서 12S(50.4 V)를 직접 넣을 수 없어요 ([getfpv 사양](https://www.getfpv.com/mateksys-h743-wing-v3-flight-controller.html)). `wiring.js:598`은 "보드 정격 확인"이라고만 적었어요.
- 부품 등급표(`airframe_design.html:1508-1530`)는 여전히 6S 모터·6S 배터리·6S ESC예요. M5015 12S 구성과 다른 쇼핑 목록이 같이 나와요.
- **권장**: FC는 전원 모듈(PM08 14S 등)에서 5 V를 받는 보드로 바꾸거나 "보드 PDB 미사용"을 명시해요. 부품 등급표에는 "사용자 보유 M5015 선택 시 숨김" 조건을 넣어요.

### V-6. 튜닝: 4.6+ 내장 QUICKTUNE을 쓰지 않음 — **중간**

- 4.6부터 VTOL QUICKTUNE이 펌웨어에 내장됐어요 (`QWIK_ENABLE`, `QWIK_AXES`, RCx_OPTION 181). 공식 튜닝 순서 12단계에서 QUICKTUNE이 QAUTOTUNE보다 먼저 나와요 ([QUICKTUNE](https://ardupilot.org/plane/docs/quicktune.html), [VTOL Tuning Process](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html)).
- 지금 T3는 QAUTOTUNE만 써요 (`flight.js:740`). QAUTOTUNE은 큰 각속도 입력을 넣어서 3D 출력 붐·노드 구조에 부담이 커요 (추정).
- **권장**: T3를 "QUICKTUNE(rate 루프) → 필요하면 QAUTOTUNE(각도 루프·가속 한계)"로 바꿔요.

### V-7. 4.7 릴리스 변경 반영 확인 — **낮음**

[Plane 4.7.0 릴리스](https://discuss.ardupilot.org/t/plane-4-7-0-released/144663)와 [4.7.1](https://discuss.ardupilot.org/t/plane-4-7-1-released/145389) 기준:
- QLOITER가 기본으로 협조 선회를 해요 (`Q_LOIT_OPTIONS`). T3에서 QLOITER 요 입력 반응이 4.6과 달라요. 시험표에 한 줄 적어요.
- `Q_A_INPUT_TC` 기본값과 스케일이 바뀌었어요. 우리는 설정하지 않으니 기본값이 쓰여서 문제없어요. 4.6 파라미터 파일을 그대로 가져오지 말라는 경고만 넣어요.
- "Quadplane supports thrust loss detection"이 추가됐어요. T3·T7 로그 점검에 "Potential thrust loss" 메시지 확인을 넣어요.
- 4.7.1에서 `Q_P_JERK_NE/D` → `Q_P_NE/D_JERK`로 바뀌었어요. 우리 표에는 없어서 영향이 없어요.
- "RTL_AUTOLAND vs Q_RTL_MODE" 사전 점검이 추가됐어요. 우리는 RTL_AUTOLAND 기본 0에 `Q_RTL_MODE 1`이라 충돌이 없어요.

### V-8. 빠진 안전 파라미터 — **낮음**

- `TECS_LAND_ARSPD`: Safe Operation 문서가 "AIRSPEED_MIN 바로 위로 설정"을 권장해요 ([Safe Operation](https://ardupilot.org/plane/docs/quadplane-reliability.html)). 표에 없어요.
- `Q_ASSIST_SPEED = −1`은 속도 도움만이 아니라 **모든 도움(각도·고도 포함)**을 끄고 사전 경고도 막아요 ([Assisted Fixed-Wing Flight](https://ardupilot.org/plane/docs/assisted_fixed_wing_flight.html)). T6 절차(749줄)에 "Q_ASSIST_ANGLE·ALT도 함께 꺼짐, 착륙 전 복구 확인"을 적어요.

### V-9. CAD 입력 캐시가 아직 3.3 kg — **중간** (VTOL 수치와 직결)

- `design/cad/geom_1800.json` `inputs.mVtol = 3.3`, `mPlane = 2.3`, `G.lift.Thov` 8.09 N, `G.push.T` 16.19 N이에요 (meta 생성 20:09 KST).
- `REQUIREMENTS`와 `computeDesign` 기본값은 4.4 kg이에요. CAD rev2는 3.3 kg 배치(noseExt 330, xLE 670)로 만들어지고 있어요. 4.4 kg 계산은 xLE 500이에요.
- `cad/out/mass_cg.json`은 16:16 생성, `design_mVtol_g 3300`이라 manifest(20:32)보다 오래된 **STALE**이에요. 근거로 쓰지 않았어요.
- 4.4 kg에서 배터리 CG 맞춤이 앞 한계에 걸려요 (xBat 140.97 < xBatMin 141.07). 5 kg대 무게에서는 맞출 수 없을 가능성이 커요 (추정).
- **권장**: 통합 담당이 rev2를 마무리할 때 geom 캐시 입력을 REQUIREMENTS 무게로 다시 만들거나, rev2는 3.3 kg 기준이라고 PROGRESS에 명시해요.

### V-10. 파라미터·상수 일관성을 자동으로 확인하지 않음 — **중간** (tools만 고치면 됨)

- 4.7.1 이름 대조(119개)는 사람이 한 번 했어요. `verify.py`는 문법과 computeDesign 스모크만 봐요.
- 모듈 상수 불일치(KV 160 vs 220), geom 입력 무게 불일치(3.3 vs 4.4)도 자동으로 잡지 못해요.
- **권장** (새 스크립트, 읽기 전용):
  - `tools/check_params.py`: `flight.js`에서 `add(gp,'NAME'` 이름을 뽑아 저장소에 캐시한 4.7.1 파라미터 이름 목록(`tools/data/plane_4.7.1_params.txt`)과 비교해요.
  - `tools/check_consistency.py`: `LIFT_MOTORS.m5015.kv` / `M5015.kv` / `LIFT_MOTOR.kv`가 같은지, 그리고 `geom_*.json inputs.mVtol`와 REQUIREMENTS "설계 무게"가 같은지 봐요.
  - 두 스크립트를 `verify.py`의 WARN 단계로 연결해요.

## 3. 시험 계획 T0~T7 요약 판정

| 단계 | 판정 | 남은 일 |
|---|---|---|
| T0 벤치·추력대 | 개선 필요 | 전류 상한에서 멈추는 단계식 램프 (V-3), 실측 Tmax를 계산기 → `computeDesign`에 되먹임 |
| T1 묶어 둔 시험 | 개선 필요 | 무게 게이트 4.62 kg는 추정 5.15 kg과 모순, 무게 결정 뒤 게이트 갱신 |
| T2 테더 호버 | 적절 | 1줄·1 m·자유호버 대안 반영. 학습값 GO 범위는 V-2 해결 뒤 다시 정함 |
| T3 자유 호버·노치·튜닝 | 대체로 적절 | QUICKTUNE 먼저 (V-6), QLOITER 협조선회·추력손실 메시지 (V-7) |
| T4 활공 | 적절 | 손던지기 자동 생략 (Vs 11.5 m/s, 4.4 kg) |
| T5 천이 | 개선 필요 | 천이 예측이 푸셔 8" 문제를 가림 (V-4). 실제 푸셔 KV·프롭으로 재계산 |
| T6 고정익·실속 | 적절 | ASSIST −1 영향 범위 문구 (V-8) |
| T7 자동·안전 | 적절 | RC·배터리·천이 실패 시험이 문서 권장과 맞음 |

## 4. 우선순위

1. **V-1 + V-2**: M5015 KV 확인 → 상수 하나로 통합 → `[확인 필요]` 표시 → 100 % 추력과 설계 추력을 나눠요. 모든 VTOL 숫자의 원천이에요.
2. **V-4**: 푸셔 배치·크기 결정 (rev3). 보유 M60xx KV 확인이 먼저예요.
3. **V-3, V-9, T1 게이트**: 첫 전원 인가 전에 안전과 데이터 일치를 맞춰요.
4. **V-5, V-6, V-10**: 문구·튜닝 방식·도구 보강이에요.

## 출처

- ArduPilot:
  - [QuadPlane Safe Operation](https://ardupilot.org/plane/docs/quadplane-reliability.html)
  - [Assisted Fixed-Wing Flight](https://ardupilot.org/plane/docs/assisted_fixed_wing_flight.html)
  - [VTOL Tuning Process](https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html)
  - [VTOL QUICKTUNE](https://ardupilot.org/plane/docs/quicktune.html)
  - [Plane 4.7.1 파라미터](https://ardupilot.org/plane/docs/parameters-Plane-stable-V4.7.1.html)
  - [Plane-4.7.0 released](https://discuss.ardupilot.org/t/plane-4-7-0-released/144663)
  - [Plane-4.7.1 released](https://discuss.ardupilot.org/t/plane-4-7-1-released/145389)
  - [DShot ESCs](https://ardupilot.org/copter/docs/common-dshot-escs.html)
- 모터·ESC:
  - [MFE 12S 40A ESC](https://en.makeflyeasy.com/index.php/mfe-12s-40a-esc/)
  - [Unmanned Tech MFE Fighter](https://www.unmannedtechshop.co.uk/products/mfe-fighter-vtol-pnp-2430mm)
  - [3DXR MFE Fighter](https://www.3dxr.co.uk/fixed-wing-c27/fixed-wing-kits-c105/make-fly-easy-mfe-fighter-2430mm-wingspan-vtol-p4609)
  - [MAD 5015 IPE V3](https://mad-motor.com/products/mad-components-5015-ipe-v3)
  - [AM32](https://am32.ca/)
  - [Captainrc AM32 4-12S](https://captainrc.com/products/captainrc-am32-esc-120a-4-12s-stm32-for-fpv-drone-heavy-lift) (12S AM32 ESC가 시판된다는 근거)
- 프롭: [APC RPM limits](https://www.apcprop.com/technical-information/rpm-limits/)
- FC: [Matek H743-WING V3 사양 (getfpv)](https://www.getfpv.com/mateksys-h743-wing-v3-flight-controller.html)
- 내부 근거:
  - `design/modules/flight.js` (20:32본)
  - `design/modules/wiring.js` (20:32본)
  - `design/airframe_design.html` (20:09본)
  - `design/cad/geom_1800.json`
  - `design/CHANGE_REQUESTS.md`
  - `design/research/audit/fixes_flight.md`, `fixes_calculator.md`, `fixes_wiring.md`
  - `python tools/verify.py --no-cad` 출력
