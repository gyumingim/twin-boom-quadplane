# fixes_wiring — 전장·배선 모듈(modules/wiring.js) 수정 기록 (2026-10-04)

담당 파일: `design/modules/wiring.js`만 수정함. 감사 7번(AM32 + 양방향 DShot), VTOL 7절(ESC)을 반영함.

## 반영한 것
- 리프트 모터 상수 `LIFT_MOTOR` 추가: MakeFlyEasy M5015 ×4, 12S, KV160급, 모터당 3.25 kg(사용자 값 13 kg / 4). 바꿀 때는 입력에 `liftMotor:{...}`를 넣음.
  - 12S·KV160 근거: MFE 12S 40A ESC가 "MFE 5015 KV160"에 맞춰져 있음 — https://en.makeflyeasy.com/index.php/mfe-12s-40a-esc/ (연속 40 A, 10초 60 A, 16 AWG)
  - Fighter VTOL 구성: 160kv 리프트 ×4 + 12S ESC, 20" 프롭, 6S ×2 직렬 — https://www.unmannedtechshop.co.uk/products/mfe-fighter-vtol-pnp-2430mm
  - MFE는 모터 전류·무게표를 공개하지 않음. 상한은 같은 고정자급 모터 값으로 잡음: MAD 5015 IPE V3 KV150 12S 22.2 A, 1052 W, 232 g — https://rcdrone.top/products/mad-5015-ipe-3-vtol-drone-motor
- 전류: 최대추력 때 운동량 이론(설계 프롭 지름, 부하 전압 12×3.5 V)으로 계산. 4.4 kg·15" 기준 모터당 18.4 A. ESC·분기선·3상선은 22.2 A와 비교해 큰 값으로 고름.
- ESC: 12S, 연속 정격 ≥ 1.5 × 상한 → 40 A, AM32(양방향 DShot) 권장. MFE 40A ESC는 정격은 맞지만 DShot·텔레메트리가 문서에 없음.
- 파라미터: `Q_M_PWM_TYPE=5`(DShot300), `SERVO_BLH_BDMASK=240`(IOMCU 보드면 AUX에서 3840), `SERVO_BLH_POLES=28`(확인 필요), `SERVO_DSHOT_ESC=1`, `INS_HNTCH_MODE=3`, `OPTS=2`
  - 출처: https://ardupilot.org/plane/docs/common-dshot-escs.html , https://ardupilot.org/plane/docs/common-esc-telemetry.html , https://ardupilot.org/plane/docs/common-esc-telem-based-notch.html
- 배터리: 12S = 6S 팩 2개 직렬. 용량은 임무 에너지와 30 C 피크 중 큰 쪽을 표준 용량으로 올림(4.4 kg일 때 12S 3000 mAh, 133 Wh, 약 890 g). 직렬 점퍼 행과 안전 수칙을 추가함.
- 전원 모듈: 14S급. 예: Holybro PM08 아날로그 2~14S 200 A — https://www.flyingtech.co.uk/product/holybro-pm08-analog-power-module-14s-200a/ , PM08-CAN — https://holybro.com/products/dronecan-pm08-power-module-14s-200a
  - 6S용 PM02·PM06은 12S에서 쓸 수 없음. `BATT_MONITOR`는 4(아날로그) 또는 8(CAN).
- 콘덴서 63 V, 메인 커넥터 AS150U(스파크 방지), 서보 UBEC는 12S 입력 대응으로 바꿈.
- 나침반 거리 기준 상향: 메인선·PDB 200 mm, 리프트·푸셔 전원선 150 mm, 모터·ESC 200 mm. 마스트 탐색 높이도 늘림. 지금 형상에서는 GPS 마스트를 x≈470~710, 높이 135 mm로 권장함.
  - 출처: https://ardupilot.org/copter/docs/common-magnetic-interference.html

## 다른 담당자에게 넘길 것 (내가 고치지 않음)
1. **computeParts는 아직 6S로 계산함**: `cells = L.inch<=11?4:6`. 리프트 ESC 20 A, 배터리 약 490~680 g으로 잡혀 있음. M5015에 맞추려면 12S로 바꾸고 배터리 무게를 약 +280~400 g 올려야 함. 이러면 4.4 kg 설계 무게가 바뀜.
2. **프롭 지름**: 설계 프롭은 15"(무게에 따라 13~15")이고, MFE는 이 모터에 20"을 씀. KV160 × 12S에 15" 프롭이면 3.25 kg이 안 나올 수 있음. 추력대에서 재기 전에는 13 kg을 확정값으로 쓰지 말 것. 프롭을 키우면 프롭 간격 때문에 CAD 붐 간격도 다시 봐야 함.
3. **푸셔도 12S**: 같은 rpm을 내려면 KV를 약 절반(6S 설계 KV × 0.5)으로 줄이고, ESC도 12S용이어야 함.
4. **모터 라벨 KV 확인**: 300 이상이면 6S판 5015임. 그때는 `liftMotor:{cells:6,kv:…}`로 바꾸면 이 모듈 전체가 6S로 다시 계산됨.

## 시험
- node 하네스(computeDesign → render_wiring)를 mVtol 3.3/4.4, b 1500/1800/2400, 6S 덮어쓰기 조합으로 돌림. 모든 조합에서 NaN·undefined 없음.
- 헤드리스 Chrome으로 `modules/wiring_test.html`을 렌더링해 4-0 표, 계통도, 선 굵기 표가 정상으로 나오는 것을 확인함.
