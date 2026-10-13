# VTOL·추진 재감사(v2) 반박 검증 — `v2/vtol.md` 대상

작성 2026-10-04 (KST 20:45 무렵). 검증 담당은 대상 감사 파일과 설계 파일을 고치지 않았어요.
방법: 파일 직접 읽기, `computeDesign`을 node로 다시 계산(b=1800, 기본 입력 mPlane 3.6), 웹 출처 다시 열기.

## 0. 먼저 알아야 할 것: 감사가 끝난 뒤 전제가 바뀜

- `design/CHANGE_REQUESTS.md`가 **20:42**에 수정됐어요. 감사 파일(`vtol.md`)은 **20:41**에 저장됐어요. 감사는 바뀌기 전 판을 읽었어요.
- 지금 판의 "사용자 정정 2 (2026-10-04)" 내용:
  - 리프트 모터는 **T-MOTOR MN501-S 360KV × 4**예요.
  - **"M5015·KV160·13 kg 비행 내용은 모두 무효"**라고 적혀 있어요.
  - 360KV는 6S급이라서 배터리 전압·프롭·호버·무게를 MN501-S 공식 추력표 기준으로 다시 계산한다고 적혀 있어요.
- 감사는 M5015·12S를 전제로 세운 항목이 많아요. 그 항목들은 **수치 근거가 무효**가 됐어요. 해당 항목은 V1-4, V1-6, V1-7, V-1, V-2, V-3, V-5예요.
- 감사가 끝나기 전 판에서도 감사가 잘못 읽은 곳이 있어요.
  - `CHANGE_REQUESTS.md` 16줄의 `[확인 필요]`는 **푸셔(M60xx)** KV에 붙은 표시예요. 같은 줄에는 "리프트 M5015 = **KV160** (사용자 확인 2026-10-04)"라고 적혀 있어요.
  - 그런데 감사는 이 줄을 "리프트 KV를 `[확인 필요]`로 적었다"고 읽었어요.
  - 정확히는 이래요: 코드의 KV220은 "확인되지 않은 값"이 아니라 **사용자가 확인해 준 값(160)과 다른 값**이었어요.

## 1. 항목별 판정

판정 기호는 네 가지예요.
- **확인**: 근거를 다시 봤고 맞아요.
- **수정 필요**: 결론은 대체로 맞지만 근거나 심각도를 고쳐야 해요.
- **전제 무효**: 바뀐 요구 때문에 수치 근거가 사라졌어요.
- **기각**: 근거가 약하거나 틀렸어요.

| id | 감사 상태 | 판정 | 근거·정정 |
|---|---|---|---|
| V1-1 | fixed | **확인** | node 결과: 4.4 kg, mPlane 3.6에서 xf 101 / xr 1041 / xCG 571이에요. 팔 길이는 470/470이에요. (mPlane 3.08로 넣으면 106/1046/576으로 5 mm 밀리지만 대칭은 그대로예요.) |
| V1-2 | partial | **확인** | `geom_1800.json` `G.clr`: diskFus 44.5, rearDiskFin 28.5, diskLR 219 mm. 다만 이 캐시는 **3.3 kg 입력**으로 만든 것이에요 (V-9). 리프트 모터가 MN501-S로 바뀌면 프롭 지름도 바뀔 수 있어서, 이 여유는 다시 계산해야 해요. |
| V1-2b | fixed | **확인** | `pushGround` 60.4 mm예요. |
| V1-3 | partial | **확인** | `parts_nodes.py:389-393` `bought_mount`는 "참조용" 외형뿐이에요. 3° 드릴 지그 부품은 없어요. `jig`라는 말이 있는 파일은 `parts_tail.py` 하나인데 꼬리 부품이에요. 마운트 볼트 패턴이 MN501-S로 바뀔 예정이라 지그 설계도 그 뒤로 미뤄야 해요. |
| V1-4 | partial | **전제 무효 + 수치 정정** | T/W 2.95 / 2.52는 node로 똑같이 나와요. 하지만 M5015 자체가 무효가 됐어요. 감사가 쓴 "KV160이면 15"에서 약 2.93 kgf"(C_T 0.11)도 낙관적이에요. `rev3_prep/m5015_spec.md:114`는 MN501-S P15 실측에서 C_T ≈ 0.07을 역산했고, 그 값으로 모터당 **1.7~2.1 kgf**(추정)라고 적었어요. 심각도 high는 유지해요. MN501-S 공식 추력표로 다시 계산해야 해요. |
| V1-5 | fixed | **확인** | `flight.js:48-49`. `vMin = ceil(1.3·Vs)`, `vAssist = cl(vMin−3, ceil(1.05·Vs), vMin−1)`. [Safe Operation](https://ardupilot.org/plane/docs/quadplane-reliability.html) "about 3 m/s less than AIRSPEED_MIN, but still above stall"와 맞아요. (줄 번호는 46,49가 아니라 48,49예요. 사소한 차이예요.) |
| V1-5b | fixed | **확인** | `flight.js:202, 215, 229`. 같은 문서가 BATT_FS_LOW_ACT 6, Q_TRANS_FAIL_ACT QRTL, Q_OPTIONS bit 5를 권장해요. TECS_LAND_ARSPD는 `design/modules`를 grep해도 0건이에요. |
| V1-6 | partial | **전제 무효** | 12S 2600 mAh / 755 g은 node로 확인했어요 (mBat 755.3). 하지만 MN501-S 360KV가 6S급이라 **12S 전제 자체가 흔들려요.** `airframe_design.html:1516`의 6S 문구는 오히려 새 모터에 맞을 수도 있어요. "부품표를 12S로 갱신하라"는 권장은 **기각**해요. 대신 "전압은 MN501-S 사양으로 정한 뒤 부품표를 한 번에 맞춘다"로 바꿔요. |
| V1-7 | partial | **수정 필요** | 사실관계는 확인했어요. `flight.js:152` Q_M_PWM_TYPE 5, 155 SERVO_BLH_POLES 28(가정), `wiring.js:23` MFE ESC가 "KV160 motor"에 맞춤이에요. 그런데 리프트 모터가 MN501-S로 바뀌어서 MFE 12S 40A ESC를 쓸 이유가 없어졌어요. 권장을 이렇게 바꿔요: "ESC는 MN501-S 전압·전류에 맞춰 새로 고르고, 그 ESC가 BDShot을 지원하는지에 따라 기본 파라미터를 고른다". 극 수 28도 MN501-S 사양으로 다시 확인해요. |
| V1-7b | fixed | **확인** | `flight.js:20` FW 4.7.1, 170줄 Q_A_ACC_R_MAX가 deg/s²예요. |
| V1-7c | fixed | **확인** | `flight.js:54` `thrStart = max(0.125, min(0.25, …))`. 4.4 kg에서 예상 thrHover 0.338이면 시작값은 0.25예요. |
| V1-8 | fixed | **확인** | `flight.js:218-220`. |
| V1-9 | partial | **확인 (설명 보완)** | 게이트는 고정값 4.62가 아니라 `I.mVtol × 1.05`예요 (734줄). 기본 입력 4.4에서 4.62가 되고, mVest는 5.13~5.15 kg이라 NG예요. 무게 입력을 바꾸면 게이트도 같이 움직여요. "무게를 정한 뒤 갱신"이라는 권장은 맞아요. |
| V-1 | new | **수정 필요 (high 유지)** | ① 파일마다 값이 다르다는 지적은 맞아요. `airframe_design.html:225`·`flight.js:25` = 220, `wiring.js:28` = 160. 하지만 실행할 때는 `wiring.js:82`가 G 값(220)으로 덮어써서, 계산 결과에는 220 하나만 쓰여요. 160은 주석·대체값에만 있어요. ② "KV가 160인지 220인지 미확정"은 **틀려요.** 감사 시점에도 사용자가 KV160을 확인해 줬어요 (CHANGE_REQUESTS). 코드의 220이 그냥 틀린 값이었어요. ③ 지금은 모터가 MN501-S 360KV라서 세 파일의 M5015 상수가 모두 무효예요. 권장 중 "상수를 computeDesign 하나로 합치고 confirmed 플래그를 둔다"는 그대로 유효해요. ④ `m5015_max_weight.md`는 지금도 없어요. 대신 `rev3_prep/m5015_spec.md`(20:42)가 생겼어요. |
| V-2 | new | **전제 무효 → 일반 원칙만 남김, medium으로 내림** | "100 % 추력 54 N, 46 A, 8,300 rpm"은 KV220 × 12S를 가정한 계산이에요. KV160이면 부하 rpm은 160 × 44.4 × 0.85 ≈ 6,040이라 APC MR 한계 7,000(105,000/15, [APC](https://www.apcprop.com/technical-information/rpm-limits/), 공식 확인) 아래예요. 그리고 지금은 M5015 자체가 무효예요. 남는 원칙은 하나예요: "설계 판정용 Tmax와 실제 100 % 추력·전류를 따로 다룬다". 이 원칙은 유효해요. 단 `Q_M_BAT_CURR_MAX`라는 이름은 감사가 확인하지 않았어요. 4.7.1 목록에서 확인하기 전에는 적지 않아요. |
| V-3 | new | **확인 (medium 유지)** | `flight.js:729`: "20·40·60·80·100 % 각 3 s, 100 %는 5 s 이하". GO 조건(100 % 전류 ≤ 정격 70 %)은 100 % 단계를 실행한 **뒤에야** 확인할 수 있어요. 순서 문제는 모터와 상관없이 성립해요. 다만 "46 A" 근거는 V-2와 함께 무효예요. |
| V-4 | new | **확인 (high 유지, 근거 일부 보완)** | node: 4.4 kg에서 rpmP 17,607 / PpE 808 W, 5.15 kg에서 19,049 / 1,024 W. 8"에서 끝 속도 ≈ 187 m/s예요. APC 150,000/D(Thin Electric) = 18,750이고 공식 페이지에서 확인했어요. `G.clr.pushDisk` 7.9 mm예요. 참고로 다른 워크플로가 `rev3_prep/pusher_layout.md`(20:39)에서 이 문제를 다루고 있어요. 중복 작업이 되지 않게 그 파일과 맞춰야 해요. 리프트 프롭 지름이 바뀌면 pushDisk 제약도 바뀌어요. |
| V-5 | new | **부분 기각** | H743-WING V3가 12S를 직접 받지 못한다는 점은 대체로 맞아요 (8S급). 다만 감사가 쓴 "8~36 V"는 이번에 확인하지 못했어요. getfpv는 403, mateksys는 404였어요. 정확한 입력 범위는 [확인 필요]예요. 더 중요한 점: 리프트가 6S급 MN501-S로 바뀌면 12S 문제가 사라질 수 있어요. "부품표가 6S 그대로"라는 지적은 **기각**해요. 남는 것은 "전압을 정한 뒤 FC 전원 경로 확인" 하나이고, 심각도는 low예요. |
| V-6 | new | **확인 (medium → high로 올리기를 권함)** | [VTOL QUICKTUNE](https://ardupilot.org/plane/docs/quicktune.html) 원문: "QAUTOTUNE is not longer recommended for use, except by experts." 그런데 `flight.js:741` T3는 QAUTOTUNE만 써요. QWIK_ 파라미터는 `design/modules`를 grep해도 0건이에요. 공식 문서가 비권장이라고 한 절차를 첫 비행 시험에 쓰는 셈이라 감사보다 더 무거워요. "4.6부터 내장"이라는 버전 근거는 이 페이지에 나오지 않아요 (확인 안 됨). |
| V-7 | new | **보류 (근거 미확인)** | 4.7.0·4.7.1 릴리스 글의 세부 내용(QLOITER 협조 선회 기본, 추력 손실 감지, Q_A_INPUT_TC)은 이번에 다시 열어 확인하지 않았어요. 심각도가 low라 그대로 두되, 반영하기 전에 원문 확인이 필요해요. |
| V-8 | new | **확인** | TECS_LAND_ARSPD: "set to just above AIRSPEED_MIN" ([Safe Operation](https://ardupilot.org/plane/docs/quadplane-reliability.html)). Q_ASSIST_SPEED −1: "disables assistance features and suppresses the pre-arm warning" ([Assisted Fixed-Wing](https://ardupilot.org/plane/docs/assisted_fixed_wing_flight.html)). 같은 페이지에 **"천이 중 도움은 −1이어도 남는다"**는 단서가 있어요. 감사의 "모든 도움을 끔"은 조금 과장이에요. T6 문구에 이 단서를 넣어요. |
| V-9 | new | **확인** | `geom_1800.json` `inputs.mVtol` 3.3 (meta 11:09Z = 20:09 KST), `G.lift.Thov` 8.09 N. `mass_cg.json` 16:16 < `manifest.json` 20:40이라 STALE이에요. node 4.4 kg, mPlane 3.6: xBat 140.97 < xBatMin 141.07이에요. 단 점검 기준은 `xBat ≥ xBatMin − 3`(`airframe_design.html:906`)이라 **초록으로 통과**해요. "여유 0"은 맞지만 "위반"은 아니에요. |
| V-10 | new | **확인** | `tools/verify.py` [2]단계는 cr·S·AR·xCG·mVest 스모크와 빨간 점검만 봐요 (118-140줄). KV 불일치와 geom 무게는 보지 않아요. `tools/`는 감사 폴더 밖이라 만들 때는 소유자 확인이 필요해요. 그리고 상수 대조 대상은 M5015가 아니라 바뀐 모터 기준으로 잡아야 해요. |

## 2. 감사가 놓친 것 (새로 확인)

1. **N-1 (high)**: 모든 계산 코드가 아직 M5015·12S 기준이에요 (`airframe_design.html:225`, 기본 `liftMotor:'m5015'`, 271줄).
   - `REQUIREMENTS.md:17`도 M5015예요. 바꾸는 것은 리비전 경계에서만 해요.
   - 사용자의 360KV 모터에 이 12S 파라미터 파일과 배선 안내를 그대로 쓰면 위험해요. 360 × 44.4 × 0.85 ≈ 13,600 rpm이 돼서 15" 프롭 한계를 크게 넘어요 (**추정**).
   - 정정 반영 전까지 `flight.js`·`wiring.js` 화면에 "리프트 모터 정정 대기 — 이 수치로 시험 금지" 경고가 있어야 해요.
2. **N-2 (medium)**: `CHANGE_REQUESTS.md`가 "13 kg 비행" 정정에서 MN501-S 교체로 **같은 날 두 번** 바뀌었어요.
   - CLAUDE.md 3절은 "요구가 흔들리면 멈추고 묻는다"고 정해요. 리프트 추력에 기대는 CAD(마운트 볼트 패턴, 프롭 간격, 붐 간격)는 MN501-S 사양을 확정하기 전에는 시작하지 않아야 해요.

## 3. 등급 의견

- 감사의 **C+**는 유지할 수 있어요.
- 다만 "높음" 3건 중 하나(V-2)의 수치 근거는 무효가 됐어요.
- 대신 N-1(바뀐 모터와 맞지 않는 12S 파라미터)과 V-6(공식 비권장 튜닝 절차)이 더 큰 위험이에요.
- 우선순위 제안:
  1. N-1
  2. V-1(상수 통합 + confirmed 플래그)
  3. V-6
  4. V-4
  5. V-3
  6. V-9

## 출처

- [APC RPM limits](https://www.apcprop.com/technical-information/rpm-limits/): MR 105,000/D, Thin Electric 150,000/D (2026-10-04 확인)
- [ArduPilot VTOL QUICKTUNE](https://ardupilot.org/plane/docs/quicktune.html)
- [QuadPlane Safe Operation](https://ardupilot.org/plane/docs/quadplane-reliability.html)
- [Assisted Fixed-Wing Flight](https://ardupilot.org/plane/docs/assisted_fixed_wing_flight.html)
- 확인 실패: getfpv H743-WING V3 페이지(403), mateksys 페이지(404)
- 내부: `design/CHANGE_REQUESTS.md`(20:42판), `design/modules/flight.js`·`wiring.js`(20:32), `design/airframe_design.html`(20:09), `design/cad/geom_1800.json`, `design/cad/out/mass_cg.json`·`manifest.json`, `design/research/rev3_prep/m5015_spec.md`·`pusher_layout.md`, `tools/verify.py`
