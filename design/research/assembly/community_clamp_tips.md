# 커뮤니티 팁: 출력물로 카본 붐 잡기 · 쿼드플레인 붐 진동 · 인서트 (조사 노트)

작성 2026-10-07, 조사 담당(연구 전용, 설계 파일 수정 없음). 출처 없는 수치는 쓰지 않았고, 측정 아닌 값은 **추정**이라고 적었다.
대상: 2050 mm 트윈붐 쿼드플레인 약 8.5 kg, MN501-S 360KV + 18in 프롭 4개, 붐 Ø25 앞뒤 방향(날개 아래), PLA 노드 클램프(parts_nodes.py: 반쪽 홈 + 아래 캡 M3×20 4개, 벽 3 + 자이로이드 5 %, 홈 둘레 3 mm 100 % modifier).

## 핵심 요약 (우리 설계에 바로 쓸 것)
1. **회전 고정은 마찰만 믿지 말 것** — 클램프 볼트가 비행 중 풀려 프롭이 돌아간 사례. 클램프 영역 *밖*에 구멍+핀/나사(카본 튜브 중립·압축 쪽 구멍은 파단시험에서 차이 없었다는 경험담). → 우리 B1 "회전 고정 핀 자리만" 을 실제 구멍으로 확정할 근거.
2. **PLA 는 크리프로 조임이 풀린다** — 커뮤니티 일관 의견. 정기 재조임 점검 + 볼트 장력보다 "모양 맞춤(핀·턱)" 으로 하중 전달.
3. **Tg 50~60 °C** — 3DLabPrint 공식 경고(차 안·직사광선 금지). 모터 케이스 온도가 그보다 높을 수 있어, 모터와 PLA 사이에 구입 모터마운트(금속/카본)를 두는 현재 구성이 맞다. 붐 클램프는 모터에서 멀리.
4. **나사 고정제(록타이트) 금지** — 열가소성 수지 응력균열. 필요하면 Loctite 425 / 나일록 / 스프링와셔.
5. **인서트는 "당겨서 부품 쪽으로 눌리게"** 배치, 둘레 벽 많이(4~6 벽), 100 % 채움. CNC Kitchen 측정 PLA M3 인서트 뽑힘 157~181 kgf.
6. **붐 비틀림 → 요(yaw) 불능** — 앞뒤(시위 방향) 붐은 ArduPilot 문서상 X 믹싱, 모터 정렬 1~2° 도 중요, 보강선(guy wire)·붐 단축 사례.
7. **프린트 방향**: 클램프 둘레 응력(hoop)이 층을 따라 흐르게(링이 한 층 안에 들어가게 = 튜브 축을 Z 로) 하는 것이 정석.

## 항목별 (출처 포함)
상세 항목은 StructuredOutput 결과와 같다. 아래는 원문 URL 목록.

| # | 분류 | 내용 | 출처 |
|---|---|---|---|
| 1 | 회전 고정 | 클램프 볼트 풀림 → 프롭 회전 사례, 클램프 밖 구멍은 강도 영향 없음, 중립/압축 쪽 구멍 파단시험 차이 없음 | https://discuss.ardupilot.org/t/cnc-cutting-carbon-tube/92306 |
| 2 | 균열 | PLA 클램프 균열, 프린트 방향을 튜브 축 = Z 로, 채움 ≥ 80 % / 바깥 5 mm 100 % | https://foil.zone/t/3d-printing-material-for-motor-mount/15489 |
| 3 | 크리프 | PLA 지속 장력 → 크리프로 그립 상실, PLA 볼트 자기풀림 나쁨(연구) | https://www.mdpi.com/2076-3417/12/6/3001/html |
| 4 | 열 | 3DLabPrint: PLA(PolyAir 포함) 50 °C 이상 연화, 차·직사광선 금지 | https://3dlabprint.com/shop/polyair-1-0/ |
| 5 | 열 | 모터 케이스/권선 80 °C 초과 가능 → PLA 마운트 연화 | https://blog.uavmodel.com/petg-vs-pla-for-drone-accessories-when-to-use-each-material/ |
| 6 | 고정제 | 록타이트가 ABS 등 열가소성 수지 취화/폭발적 파손, 425 또는 CA 권장 | https://rcexplorer.se/?p=7885 (페이지 오류로 검색 요약 기반), https://phantompilots.com/threads/scared-to-try-motor-reinforcement-plates.120825/ |
| 7 | 인서트 | CNC Kitchen: Ruthex 181 kg, eBay 157 kg, 직접 나사 142 kg, 사출용 39 kg, 토크 3~4 Nm(볼트 머리 파단), 구멍 4.0 은 CAD 4.1, 210 °C | https://www.cnckitchen.com/blog/threaded-inserts-for-3d-prints-cheap-vs-expensive |
| 8 | 인서트 | 인두 = 출력온도 +10~20 °C(PLA 약 225), 90 % 녹여 넣고 마지막은 평평한 공구로 | https://cnckitchen.com/blog/tipps-amp-tricks-fr-gewindeeinstze-im-3d-druck-3awey |
| 9 | 인서트 | 나사가 인서트를 부품 속으로 당기게(뒷면 배치) 하면 훨씬 강함, 벽 = 인서트 지름 2배 이상, 4~6 벽 | https://facfox.com/docs/?p=167429 , https://lulzbot.com/learn/tips-and-tricks-heat-set-inserts |
| 10 | 출력 | 외곽선(벽) 하나 추가가 채움 증가보다 강도 효과 큼(CNC Kitchen 인용) | https://forum.v1e.com/t/printer-settings-for-pla/11494 |
| 11 | 출력 | 층선이 하중과 평행하도록, 볼트/클램프 세로 출력 시 층에서 파단 | https://www.jawstec.com/?p=75605 |
| 12 | 붐 비틀림 | 15×15 카본 붐 50 cm, 7 kg → 비틀림으로 요 튠 불가, 12 cm 단축 후 안정 | https://discuss.ardupilot.org/t/qplane-yaw-unstable-due-to-mechanical-flex-possible-shorter-booms/40939 |
| 13 | 붐 비틀림 | 앞뒤 붐 → X 믹싱, H 는 2~3° 안쪽 기울임, 정렬 1~2° 중요, 수평비행 시 모터 수직 위해 3~5° | https://ardupilot.org/plane/docs/quadplane-tips.html |
| 14 | 날개 비틀림 | 25×23 스파 VTOL 요 시 날개 4~5° 비틀림, 뿌리~붐 사이 세로 카본 띠 3~4 cm 간격 제안 | https://discuss.ardupilot.org/t/reinforcement-for-vtol-wing-twist/87632 |
| 15 | 진동 | 마운트가 "flimsy" 하면 모터가 가진, 붐 따라 커넥터 제거·ESC 근처 캐패시터, 붐당 CAN 노드 | https://discuss.ardupilot.org/t/how-to-reduce-oscillation-of-vtols-arms/99452 |
| 16 | 진동 | 팔 진동: 프롭 밸런스, 볼트 고정, 팔 단단히 고정, 중공 카본에 발포 충전으로 감쇠 | https://discuss.ardupilot.org/t/frame-vibrations-theory/57170 |
| 17 | 진동 | 프롭 없이도 팔 진동 → 모터 불평형·풀린 부품부터 확인 | https://discuss.ardupilot.org/t/how-to-reduce-a-heavy-oscillation-of-quad-plane-vtols-arms/99476 |
| 18 | 실제 제품 | Flightory Stallion VTOL: 붐·모터마운트는 PETG(가능하면 PC/CF), 날개 LW-PLA, 테일 모터마운트 = 붐에 끼우고 인서트+M3 한 개로 조임, 붐은 CA 접착 + 스파 관통 | https://flightory.com/wp-content/uploads/2025/02/STALLION-MANUAL-VTOL-V2.pdf |
| 19 | 미끄럼 | 카본 클램프면 마찰제(Fiber Grip) → 과조임 없이 미끄럼 방지 / 쪼갠 알루미늄 슬리브로 하중 분산 | https://ascentoutdoors.com/products/finish-line-fiber-grip-tube , https://rpls.com/forums/strictly-surveying/carbon-fiber-rods-reinforcement-for-bipod-clamp-zone/ |
| 20 | 미끄럼 | UWARG: 출력+알루미늄 모터마운트가 프레임 위로 미끄러짐 → M3 클램프 볼트 추가 / 3° 쐐기 | https://uwarg-docs.atlassian.net/wiki/spaces/MEC/pages/2213904402/Rear+Motor+Mount+Clamp+Design+Report |

## 한계
- rcgroups 직접 스레드는 검색에 거의 안 걸렸다(검색엔진 색인 한계). reddit 은 미러 접속 실패.
- 클램프 벽 두께 "몇 mm" 에 대한 커뮤니티 정량값은 못 찾음. foil.zone 의 "바깥 5 mm 100 %" 가 유일한 구체값(경험담).
- 엔지니어링 규칙은 같은 폴더의 engineering_clamp_rules.md(다른 담당) 참고.
