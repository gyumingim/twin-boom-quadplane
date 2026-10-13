# 검증: vibration/anti-rotation 항목 (2026-10-07)

검증 방법: 각 URL을 직접 열어(WebFetch) 주장과 숫자가 원문에 있는지 확인. 원문에 없는 내용은 고치거나 '추정'으로 표시.
설계 파일은 고치지 않음(조사 전용).

| # | 항목 | 판정 | 메모 |
|---|---|---|---|
| 1 | Perth UAV Mini Talon 출력 마운트 피로 파손 | 채택(수정) | 원문 post 146 JeffBloggs 인용 확인. 해법은 "원형 튜브 대신 카본 평봉 3×15 mm, 모터를 평봉에 직접, 앞기울기는 와셔". ronsand(post 156)는 ABS 40-50 % 삼각 채움 + 가열 밀폐 챔버로 출력했지만 결국 "better safe than sorry"로 카본 평봉을 주문 — "ABS로 성공"은 과장이라 수정 |
| 12 | Mini Talon (중복) | 1번에 병합 | 같은 URL·같은 내용 |
| 2 | Autel 특허 US11034448 | 채택 | 양수인 Autel Robotics 확인. "inner wall of the socket matches ... outer wall of the shaft sleeve, so that the socket cannot rotate", 곡선 가이드 홈 + 가이드 블록 + 탄성 부재 확인. 우리 적용(D컷/육각 PLA 마개)은 추정 |
| 3 | RJXHOBBY T 클램프 25→16 | 채택(수정) | 알루, 29.5 g, M3×12 2 + M3×25 1, "open screw holes on the corresponding pipe" 확인. M3×25는 우리 규칙(8/12/20) 밖이라는 점 추가 |
| 4 | DJI Agras T30 암 부품 | 채택(약화) | 부품 목록(Arm Tube Clamp, Motor Fixing Base Front/Rear, Motor Locating Pin ×2, M4 Stainless Locknut) 확인. 단 "핀으로 모터 방향을 정한다"는 기능 설명은 원문에 없음 → 추정으로 표시 |
| 5 | Tarot TL8X007 | 채택 | 65×34×8 mm, 19 g, M2.5 14 mm 간격, 10-12 mm 튜브, 알루+실리콘, 용도 "loading rails, gimbals and battery mounts" 확인. "모터-튜브는 강체가 일반적"은 일반화(추정) |
| 6 | ArduPilot QuadPlane Tips | 채택 | 3개 인용문 모두 원문 확인 |
| 7 | Finish Line Fiber Grip | 채택(주의) | 접착제 아닌 anti-slip 젤, 카본-카본용. 성능 수치 없음(있는 숫자는 생분해 60 %/28일뿐). PLA-카본 접촉 효과는 미검증(추정), 규칙 해당 여부 [확인 필요] |
| 8 | 클램프 볼트 풀림 → 구멍+핀 | 채택(수정) | ZDRONA post 7 "bolts from the clamp loosened in flight and the propeller turned slightly", mtfunder post 3 "break tests ... neutral stress or compressive stress areas with no measurable difference", 튜브 끝 큰 클램프 구역 구멍 영향 작음 확인. 단 "구멍을 뚫어 실제로 고정했다"는 결과 보고는 없음 — ZDRONA는 '뚫으려는 계획'을 말함. 수정함 |
| 16 | 카본 튜브 구멍 핀 (중복) | 8번에 병합, 일부 기각 | 12 kg 드론(ZDRONA post 11) 확인. "D컷은 섬유를 끊는다", "주/뒤 클램프가 다른 튜브를 관통해 이미 잠김"은 원문에 없음(우리 설계에 대한 추정) → 근거로 쓰지 않음 |
| 9 | VTOL 팔 진동(X6215S) | 채택(수정) | 12S 50 V, Alpha 80A HV, X6215S 210KV, ~50 % 스로틀, "very flimsy" 마운트, ESC 가까이 캐패시터, 전원 커넥터 직후 캐패시터 뱅크, 꼬임/차폐 신호선, 붐마다 CAN-PWM 노드, 완성 기체로 시험 확인. ESC를 중앙 쪽에 두는 안도 있음(추가) |
| 10 | Frame Vibrations Theory | 채택 | 압력 스파이크(위 +, 아래 −), 밸런스·베어링 윤활·나사고정제·팔 고정, 팽창 폼 충전, 장기 대책 3가지 확인. "볼트 고정"은 원문상 '나사고정제 사용'임(15번과 충돌 → PLA 쪽엔 불가) |
| 11 | 프롭 없이도 팔 떨림 | 채택 | Q_STABILIZE, 프롭 없이도 소음, "Are the motors not in balance?", "something must be loose" 확인 |
| 13 | PLA 피로 Ezeh & Susmel 2018 | 채택(수정) | 2·10⁶ 사이클 내구한도 = UTS의 10 %, 역기울기 5.5, 방향 영향 작음 확인. 이 값은 실험 없이 쓰는 '설계용 기준(생존확률 95 %)'임을 추가. 67 Hz·8시간·3 MPa는 추정 |
| 14 | Bolt Science 진동 풀림 | 채택 | "side sliding ... relative to the joint" 인용, "will not loosen, even if ... severe vibration" 인용, 나일론 너트 잔류 예압 및 축하중 초과 시 이탈 확인 |
| 15 | 나사고정제 PLA 금지 (rcexplorer) | 출처 교체 후 채택 | rcexplorer.se 페이지는 PHP 오류로 열리지 않아 확인 불가. Loctite 425 주장은 확인 못 해 삭제. Loctite 243 TDS(TestEquity 사본) 원문: "not normally recommended for use on plastics (particularly thermoplastic materials where stress cracking of the plastic could result)" 로 대체 |
| 17 | Loctite 243 플라스틱 호환성 (RS) | 15번에 병합 | RS 페이지 403. TDS로 확인. "스티렌·아크릴·PC" 구체 목록은 TDS에 없음 → 삭제 |
| 18 | 볼트 예압 손실 (Siegen) | 채택(크게 수정) | 출처는 Marco Jenne 2023, CFRP 볼트 이음 예압 이완 박사논문. "녹는점 40 %", "안착 손실 10-30 %"는 원문에 없음 → 삭제. 원문 확인 내용: 고온에서 이완 크게 증가, "most of the preload loss happens in the first hours", 대책 접시스프링 와셔·슬리브·온간 조립 |

## 결론
- 채택 14건(병합 3건 포함 총 18건 중 중복 3건 병합), 완전 기각 0건, 숫자·주장 수정 다수.
- 기각된 세부 주장: Loctite 425, '스티렌·아크릴·PC' 목록, Siegen의 40 %/10-30 %, 포럼 스레드의 'D컷 금지'·'형상으로 이미 잠김', 'ABS로 성공'.

## 출처
- https://discuss.ardupilot.org/t/mini-talon-quadplane-conversion/19763?page=8
- https://patents.google.com/patent/US11034448
- https://rcdrone.top/products/rjxhobby-tee-tripod-connector-clamp-25mm-to-16mm-landing-gear-tube-clip-for-quadcopter-multicopter-diy-model-airplane
- https://www.maverickdrone.com/products/agras-t30-m1-arm-parts-package
- https://www.flyingtech.co.uk/product/tarot-shock-absorbing-tube-clamp-10-12mm-2pcs-tl8x007/
- https://ardupilot.org/plane/docs/quadplane-tips.html
- https://www.finishlineusa.com/products/bicycle-greases/fiber-grip-
- https://discuss.ardupilot.org/t/cnc-cutting-carbon-tube/92306
- https://discuss.ardupilot.org/t/how-to-reduce-oscillation-of-vtols-arms/99452
- https://discuss.ardupilot.org/t/frame-vibrations-theory/57170
- https://discuss.ardupilot.org/t/how-to-reduce-a-heavy-oscillation-of-quad-plane-vtols-arms/99476
- https://eprints.whiterose.ac.uk/133457
- https://boltscience.com/pages/vibloose.htm , https://www.boltscience.com/pages/PrevailingTorqueNuts.htm
- https://assets.testequity.com/te1/Documents/pdf/loctite/Loctite_1329505_243_Technical-Datasheet_0125.pdf
- https://dspace.ub.uni-siegen.de/handle/ubsi/2503
