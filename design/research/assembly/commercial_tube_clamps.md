# 상용 멀티콥터·농업 드론 붐/튜브 클램프 조사 (조사 담당, 2026-10-07)

- 범위: 상용 제품의 암 잠금·튜브 클램프·모터-튜브 마운트·진동 절연·회전 방지. **조사만** 했다. 설계 파일은 고치지 않았다.
- 우리 기준: 2050 mm 트윈붐 쿼드플레인, 약 8.5 kg, MN501-S 360KV + 18in, 카본 붐 Ø25, PLA 출력 + M3 인서트(8/12/20) 만, 접착 없음.
  현재 노드 = `parts_nodes.py` 반쪽 홈 Ø25.2 + 아래 캡, M3×20 4개 (rev3.1 리뷰 FAIL: 무게 198.6 g, 뒤 클램프 하중 경로).
- 숫자 표기: 출처 페이지에 적힌 값은 그대로, 출처가 확인되지 않거나 우리 쪽 환산은 **추정**.

## 1. 클램프 형식별 상용 예

| # | 제품 | 형식 | 튜브 | 체결 | 무게 | 출처 |
|---|---|---|---|---|---|---|
| 1 | Tarot TL25A3 25mm 클램프 모터마운트 | 2조각 분할 칼라(위 모터판 4 mm + 아래 반쪽) | Ø25 | M4×8 ×4 | 58 g (6061-T6) | https://www.flyingtech.co.uk/product/tarot-25mm-aluminium-motor-mount-tl25a3/ |
| 2 | Tarot 25mm 알루 모터마운트 (+카본 어댑터판) | 분할 칼라 + 카본 판(모터 구멍 16/19/25/27 삼각) | Ø25 | M3×10 ×4 (+M2.5, M2) | 본체 92.5×48×27, 36 g / 판 52×45×2, 5.2 g | 검색 요약, 원문 403: https://www.getfpv.com/tarot-25mm-aluminum-motor-mount.html |
| 3 | RJX 25mm clip clamp | 분할 칼라(나사 고정) | Ø25 | M3×8 ×6 + M3×18 ×2 | 20.3 g (알루) | https://rcdrone.top/products/src-rjx3660-rjxhobby-1pcs-25mm-clip-pipe-tube-clamp |
| 4 | RJX 16/20/25 pipe clip | 판 고정용 안장+캡 | Ø16/20/25 | 4-M3 | 25 mm형 40×39×31 | https://rcdrone.top/products/src-rjx3958-16mm-rjxhobby-1pcs-16-20-25mm-pipe-clip-tubing-clamp-fastener-carbon-tube-fixed-joint-for-rc-plant-agriculture-uav-drone |
| 5 | RJX T 연결 25→16 | T 클램프 + **튜브 관통 나사** | Ø25/16 | M3×12 ×2 + M3×25 ×1 (튜브에 구멍 뚫음) | 29.5 g | https://rcdrone.top/products/rjxhobby-tee-tripod-connector-clamp-25mm-to-16mm-landing-gear-tube-clip-for-quadcopter-multicopter-diy-model-airplane |
| 6 | RJX 40/45 split ring | 분할 링 | Ø40/45 | M4×12 ×4 + M4×30/35(40) 각 2 + M3×8 ×2 | 60.5/71.4 g | https://rcdrone.top/products/src-rjx3673-40mm-rjx-1pcs-aluminum-alloy-40-45mm-tube-clamp-fixture-clip-pipe-bracket-for-uav-drone-spare-parts |
| 7 | RJX 30mm CNC 접이 조각 | 접이 힌지 + 양쪽 칼라 | Ø30 | 미기재 | 110~183 g, 90°/105°/150° | https://rcdrone.top/products/rjx-30mm-aluminum-cnc-folding-piece-arm-pipe-clamp-folding-pipe-holder-parts-for-plant-agriculture-uav-drone-machine-arm |
| 8 | RCDrone CNC 모터마운트 | 일체형 모터판 + 칼라, "double screw locking" | Ø20/22/25/28/30 | 미기재 | 미기재, 모터 구멍 19~32 | https://rcdrone.top/products/rcdrone-cnc-aluminum-motor-mount-20mm-22mm-25mm-28mm-30mm-for-agricultural-drone-carbon-fiber-tube-multirotor-uav-frame |
| 9 | Hobbywing X6 일체 동력 | 모터+ESC 케이스가 튜브를 물음, Ø30/28 어댑터 | Ø30/28 (X6-SE Ø25) | 미기재 | 720 g (동력 전체) | https://rcdrone.top/products/4pcs-original-hobbywing-x6-power-system-motor |
| 10 | Hobbywing X9 Plus | 같은 방식 | Ø40 | 미기재 | 1760 g | https://openelab.io/products/hobbywing-x9-plus-thrust-system |
| 11 | Freefly 25mm accessory mount | 카본 판 + 클램프 3개 | Ø25 | M3×35 ×3 + 프레스 너트 | 미기재 | https://portal.freeflysystems.com/products/accessory-mount |

관찰 (추정 포함):
- 알루미늄 Ø25 칼라는 대개 **나사 4개(M3~M4)**, 칼라 길이(튜브 축 방향)는 약 25~48 mm(#2 의 27, #4 의 31~39 에서 **추정**). 알루미늄 20~58 g.
- 우리 PLA 클램프는 알루미늄 대비 강성 약 1/20 (E 3.5 GPa vs 69 GPa, **추정**) 이므로 같은 두께로는 못 따라간다 → 길이를 늘리고 나사 간격을 넓히는 쪽이 무게 대비 낫다.

## 2. 회전 방지 (anti-rotation) 방식

| 방식 | 상용 예 | 출처 |
|---|---|---|
| 튜브 관통 나사/핀 | RJX T 연결(#5): 튜브에 구멍을 뚫고 M3×25 관통 | 위 #5 URL |
| 위치결정 핀 | DJI Agras T30 암 부품: "Motor Locating Pin ×2", 모터 고정 베이스 앞/뒤, 암 튜브 클램프 | https://www.maverickdrone.com/products/agras-t30-m1-arm-parts-package |
| 각형 튜브 | Volantex Ranger-Ex VTOL(PX4): 각형 카본 붐, 모터판 2장 사이에 M3×25 ×4 샌드위치 | https://docs.px4.io/main/en/frames_vtol/vtol_quadplane_volantex_ranger_ex_pixhawk.html |
| 각형 튜브 + 관통볼트 | Skywalker X8 VTOL: 15×15 각형 카본 붐 + 12.8 각형 알루 이음, 모터 M4×45 + 나일론 너트 | https://discuss.ardupilot.org/t/skywalker-x8-vtol-design/31064 |
| 마찰 증대 | 카본 조립 페이스트(Finish Line Fiber Grip): "과조임 없이 미끄럼 방지" | https://www.finishlineusa.com/products/bicycle-greases/fiber-grip- |

## 3. 정렬·틀어짐 (쿼드플레인 고유)
- ArduPilot QuadPlane Tips: H 혼합이면 "모든 모터를 기체 쪽으로 2-3° 안쪽으로, 심(shim) 또는 마운트 설계로" 기울여 요 권한을 늘림. 정렬 오차 몇 도가 요 권한을 없앨 수 있음. https://ardupilot.org/plane/docs/quadplane-tips.html
- Nimbus VTOL 스레드: 와셔로 모터를 기울여 요 오프셋을 상쇄. https://discuss.ardupilot.org/t/nimbus-tricopter-vtol/31042/1201
- → 붐이 클램프 속에서 1~2° 만 돌아도 모터 기울기가 바뀜. 둥근 붐 + 마찰 클램프만으로는 기울기를 보장 못 함 → 관통 핀 또는 평탄면(키) 필요.

## 4. 유지보수·풀림
- ASD(DJI Agras 정비): 암 장착 핀·캠 잠금이 시간이 지나면 풀려 유격 발생, "오래 두면 sleeve busting → 비행 중 암 파손". 위아래로 흔들어 유격 확인. https://knowledgebase.agrispraydrones.com/t40-t20p-tightening-arm-mounting-pins
- DJI M350 RTK: 암 잠금에 자석 센서, 잠금 안 되면 이륙 금지. https://enterprise-insights.dji.com/blog/matrice-350-top-8-features
- → 우리: 비행 전 점검표에 "붐 흔들기·클램프 틈 확인" 추가 제안 (PLA 크리프로 체결력 감소, 아래 6).

## 5. 진동 절연
- Tarot TL8X007: 65×34×8, M2.5 간격 14 mm, 실리콘 그로밋, 19 g, Ø10-12 튜브 — 탑재물(배터리·짐벌) 절연용. https://www.flyingtech.co.uk/product/tarot-shock-absorbing-tube-clamp-10-12mm-2pcs-tl8x007/
- 상용 모터-튜브 마운트(#1~#3, #8~#10) 는 고무 절연 없이 **강체 결합**. 절연은 FC 쪽에서 함 (위 제품 페이지에서 모터 마운트 고무 언급 없음).

## 6. PLA·카본 클램프 주의 (커뮤니티·공학 참고)
- CNC Kitchen (Prusament PLA): M3 인서트 뽑힘 Ruthex 181 kg, eBay 157 kg, 싸구려 39 kg; 직결 142 kg. 토크아웃 3~4 Nm 에서 나사 머리가 먼저 끊김, 직결은 약 1 Nm. https://www.cnckitchen.com/blog/threaded-inserts-for-3d-prints-cheap-vs-expensive
- foil.zone: PLA 모터마운트 균열, "클램프처럼 계속 하중을 받으면 크리프·균열", 채움 ≥80 %, 하중 경로는 금속 띠·긴 나사로, 출력물은 껍데기로. https://foil.zone/t/3d-printing-material-for-motor-mount/15489
- 카본 튜브 클램프: 과조임 시 내부 손상 → 내부 확장 플러그/슬리브로 클램프 구간 보강, 바깥에 슬릿 낸 얇은 슬리브로 하중 분산 (검색 요약, 원문 403: https://rpls.com/?p=1492573).
- 자전거 카본 바: 스템 클램프 최대 폭 65 mm, 최대 6 Nm, 레버 5 Nm, 면판 틈 확인. https://can.oneupcomponents.com/pages/carbon-handlebar-stem-install

## 7. 우리 노드에 주는 제안 (모두 추정, 결정은 통합 담당/사용자)
1. 붐 회전 고정: 붐 아랫면에 Ø3.2 구멍 1개 + 캡 쪽 M3×20 관통(RJX T 방식) 또는 PLA 핀. B1 "회전 고정 핀 자리만" 결정에 근거로 쓸 수 있음.
2. 칼라 길이 > 나사 굵기: PLA 는 M3 4개 유지, 축 방향 길이를 늘려 접촉 압력을 낮춤. 채움은 modifier 100 % 를 홈 둘레에만(현행) — 무게 FAIL 은 길이보다 modifier 부피 쪽이 원인.
3. 분할면 틈 0.4~0.8 mm 를 남겨 PLA 크리프 후에도 다시 조일 여유 (상용 알루 칼라는 틈이 보이는 구조; 수치 **추정**).
4. 모터 기울기(H 안쪽 2-3°)는 구입 모터마운트 아래 PLA 쐐기 대신, 회전 고정 핀 위치로 정함.
5. 비행 전 점검: 붐 흔들기 + 클램프 틈 확인.
