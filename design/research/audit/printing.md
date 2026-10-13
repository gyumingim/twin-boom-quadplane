# 감사: 3D 출력 방식 (printing)

작성일 2026-10-04. 대상: `design/cad` (REV2_REQUIREMENTS.md, cadlib.py, parts_wing.py, parts_tail.py, out/manifest.json, out/mass_cg.json, out/screw_audit.json, print_list.html).
CAD 작업이 진행 중이라 수치는 이 시점 스냅샷이에요 (manifest 에 아직 LW 부품이 남아 있음).

## 요약

| # | 항목 | 판정 | 우선순위 |
|---|---|---|---|
| 1 | 출력 방식: 단일 벽(0.44) + 내부 리브, 일반 모드 | 적절 | 낮음 |
| 2 | 슬라이서 설정 vs 인서트 보스 (1줄 벽 설정이면 보스가 속 빈 채로 출력됨) | 개선 필요 | **높음** |
| 3 | 출력물 무게 (전부 PLA 시 약 2.7 kg) vs 상용 벤치마크 | 개선 필요 | **높음** |
| 4 | 출력 시간 추정 (197 h) | 적절 (검증 필요) | 중간 |
| 5 | 분할 크기 ≤ 240 mm | 적절 | 낮음 |
| 6 | 조인트: 내부 혀 + 바깥에서 곧게 박는 나사 | 적절 (무게 대가 있음) | 중간 |
| 7 | 전부 나사 조립 (접착 없음) | 개선 필요 | 중간 |
| 8 | 인서트 구멍 Ø4.2 | 적절 | 낮음 |
| 9 | 구멍 깊이 6.7 (막힌 구멍) | 적절 | 낮음 |
| 10 | 입구 챔퍼 1 mm×45° | 개선 필요 (경미) | 낮음 |
| 11 | 보스 벽 ≥1.6 / 보스 Ø8 | 적절 | 낮음 |
| 12 | 설치 온도 200–220 °C | 개선 필요 (경미) | 낮음 |
| 13 | 세워 출력하는 날개의 인서트 구멍이 출력 기준 '수평 구멍'이 됨 | 개선 필요 | 중간 |
| 14 | 부품 방향 / 서포트 | 적절 | 낮음 |
| 15 | PLA 열·크리프 (나사 풀림) | 개선 필요 | 중간 |
| 16 | 나사 길이 3종 규칙 실제 준수 상태 | 개선 필요 (현황) | 중간 |

---

## 1. 출력 방식: 베이스(vase) 모드 vs 벽 + 리브

- **우리 방식**: 일반 PLA, 외피 0.44 mm 단일 벽(`parts_wing.py T_SKIN=0.44`), 끝 리브 1.2, 스파 웨브 0.9, 내부 리브와 스파 튜브를 CAD 에 실제 형상으로 모델링(`construction: shell`). 날개는 뿌리를 바닥에 두고 세워 출력.
- **자료**:
  - 3DLabPrint 는 베이스 모드가 아니라 **일반 모드에서 1줄 벽(perimeter 1), 위·아래 솔리드 0층, 압출 폭 0.42, 230 °C, Even/Odd 슬라이싱**으로 내부 구조를 "설계된 그대로" 출력해요. ([3DLabPrint PrusaSlicer 설정](https://3dlabprint.com/faq/prusaslicer/))
  - Eclipson 은 LW-PLA 베이스 모드 설계(Pathfinder, Model A). ([Pathfinder](https://www.eclipson-airplanes.com/pathfinder), [Model A](https://www.eclipson-airplanes.com/modela))
  - 베이스 모드 안에 리브를 넣는 '틈(slit) 트릭'은 리브를 4분할해 외곽선과 이어 붙이는 방식이고 직선 날개에 주로 맞아요. ([Hackaday 날개 출력 가이드](https://hackaday.com/2022/08/26/a-guide-to-3d-printing-model-aircraft-wings/))
  - 나사 구멍이 있으면 베이스 모드가 제대로 안 되고, 이 때문에 PrusaSlicer 에 Even/Odd 모드가 들어갔어요. ([Prusa 포럼](https://forum.prusa3d.com/forum/original-prusa-i3-mk3s-mk3-how-do-i-print-this-printing-help/trying-to-slice-rc-plane-files-in-prusaslicer/), [Bambu 포럼](https://forum.bambulab.com/t/surface-mode-vase-mode-spiralize-outer-contour-rc-planes/2108))
- **판정: 적절**. 일반 PLA + 1줄 벽 + 모델링한 리브는 3DLabPrint 와 같은 검증된 방식이고, 인서트 보스와도 함께 쓸 수 있어요. 베이스 모드는 LW-PLA 와 접착 조립이 전제라서 지금 방침(PLA 전용, 나사 조립)과 맞지 않아요.
- **권장**: 그대로 유지. Bambu Studio 를 쓴다면 얇은 벽 누락 문제가 알려져 있어 PrusaSlicer(Even/Odd, slice gap closing radius 0 근처)를 기준 슬라이서로 정하세요.

## 2. 슬라이서 설정과 인서트 보스 (중요)

- **우리 방식**: 외피는 1줄 벽으로 뽑아야 하는데, 같은 부품 안에 Ø8 보스(구멍 Ø4.2, 벽 약 1.9)가 녹아 붙어 있음. 출력 설정을 정의한 문서가 없음.
- **자료**: 3DLabPrint 설정은 perimeter 1, 채움 0 ([3DLabPrint](https://3dlabprint.com/faq/prusaslicer/)). 이 설정이면 보스는 바깥 1줄 + 구멍 둘레 1줄만 나오고 그 사이가 비어요. 인서트 당김 강도는 보스 둘레의 솔리드 벽 수에 좌우돼요. ([InsertGuide 당김 강도](https://insertguide.com/guides/pull-out-strength-heat-set-inserts-3d-printed-parts/)) 얇은 벽에 인서트를 넣으면 보스가 갈라져요. ([InsertGuide 보스 설계](https://insertguide.com/guides/guides-how-to-design-bosses-for-heat-set-inserts/))
- **판정: 개선 필요 (높음)**. 지금 상태로 3DLabPrint 식 설정으로 슬라이스하면 모든 나사 연결부가 약해져요.
- **권장**:
  1. PrusaSlicer 의 **Solid infill threshold area** 를 약 50–70 mm² 로 두면 보스 고리 단면(π(4²−2.1²) ≈ 36 mm²) 같은 작은 영역이 자동으로 100 % 채워져요. ([Prusa 채움 도움말](https://help.prusa3d.com/article/infill_42), 버전별 버그 주의: [이슈 #11056](https://github.com/prusa3d/PrusaSlicer/issues/11056))
  2. 더 확실하게는 CAD 에서 보스 위치마다 '수정자(modifier) 원기둥'(예: Ø10)을 함께 내보내 3MF 로 묶고, 그 영역만 perimeter 3 + 채움 100 % 를 주세요. build123d 에서 보스 좌표는 이미 hardware log 에 있으니 자동화 가능해요.
  3. print_list.html 에 부품별 슬라이서 설정(벽 수, 채움, 수정자)을 명시하세요.
  4. 첫 출력 전에 보스 1개를 잘라 단면을 확인하세요(T0 단계에 포함).

## 3. 출력물 무게 벤치마크

- **우리 상태**: `mass_cg.json` 출력물 1718 g (LW 949 + PLA 769), **전부 PLA 로 바꾸면 같은 형상에서 약 2730 g**. 전체 4123 g, 목표 3300 g 대비 +823 g. 노드 블록 2개가 각 144 g(solid, fill 0.5), 꼬리 부품은 'solid' 채움 계수로 계산.
- **자료 (출력물 무게, PLA 기준)**:
  - Eclipson Pathfinder 1800 mm 폭: 출력물 **1000 g (PLA)** / 600 g (LW-PLA), 이륙 1600 g. ([Eclipson Pathfinder](https://www.eclipson-airplanes.com/pathfinder))
  - Planeprint V-TURN 1400 mm: PLA 800 g, 비행 1000 g. ([Planeprint V-TURN](https://www.planeprint.com/v-turn))
  - Planeprint Eagle 2000 mm: PLA 400 + LW 500 g. ([Planeprint Eagle](https://www.planeprint.com/eagle))
  - Eclipson E-VTOL: PLA 550 g. ([ArduPilot 포럼](https://discuss.ardupilot.org/t/eclipson-e-vtol-3d-printable-dual-motor-tailsitter/80324))
- **판정: 개선 필요 (높음)**. 같은 1.8 m 폭인 Pathfinder 보다 출력물이 약 2.7배예요. 쿼드플레인이라 노드 블록·붐 연결·더 큰 동체가 추가되는 점을 감안해도 1.4–1.6 kg 정도가 현실적인 목표예요.
- **권장**: (a) 노드 블록을 solid 50 % 채움에서 '1줄 벽 + 리브 + 인서트 패드' 형상으로 바꾸기(블록당 약 60–80 g 절감 예상), (b) 꼬리 부품도 날개처럼 shell 형상으로 모델링, (c) 부품별 무게 예산표를 만들어 Pathfinder 비율(날개 약 50 %)과 비교, (d) 무게 추정 계수를 실제 시험 출력 1–2개(날개 조각 1개, 보스 많은 부품 1개)로 교정.

## 4. 출력 시간

- **우리 방식**: 197 h, '압출 부피 ÷ 실효 압출량(PLA 8 mm³/s)'.
- **자료**: 3DLabPrint Piper Cub 1068 mm, LW 224 g, 54 h 47 m ([3DLabPrint Cub 가이드](https://3dlabprint.com/wp-content/uploads/2022/05/Piper-J-3-Cub-userguide.pdf)). Eclipson Model Y 1000 mm, PLA 400 g, 약 36 h ([air-rc Model Y](https://www.air-rc.com/aircraft/Eclipson-Airplanes_Model-Y_modelY)). E-VTOL PLA 550 g 를 슬라이스하면 약 47 h ([ArduPilot 포럼](https://discuss.ardupilot.org/t/eclipson-e-vtol-3d-printable-dual-motor-tailsitter/80324)). 즉 얇은 벽 PLA 는 대략 **10–12 g/h**.
- **판정: 적절 (검증 필요)**. 2.7 kg ÷ 11 g/h ≈ 245 h 로 197 h 와 같은 규모예요. 얇은 벽 출력은 압출량보다 가속도·이동에 막히므로 부피 기준 모델은 짧게 나올 수 있어요.
- **권장**: 대표 부품 3개(날개 조각, 동체 조각, 노드 블록)를 실제 슬라이서로 뽑아 g/h 계수를 교정하고 print_list.html 에 반영. 무게를 3번 권장대로 줄이면 시간도 같이 줄어요.

## 5. 분할 크기 (≤ 240 mm)

- **우리 방식**: 모든 부품 240³ 이내, 날개 조각 237.5/238.5 mm (여유 약 1.4 mm), 축 정렬 배치.
- **자료**: Pathfinder(1.8 m)는 최소 200×200×210 ([Eclipson](https://www.eclipson-airplanes.com/pathfinder)), Model A 150×150×190 ([Eclipson](https://www.eclipson-airplanes.com/modela)), Stallion VTOL 220×220 ([Flightory](https://flightory.com/product/stallion-vtol/)).
- **판정: 적절**. 업계 범위와 같아요.
- **권장**: 높이 238 mm 짜리 얇은 벽 부품은 위로 갈수록 흔들림·링잉이 생기기 쉬우니 브림/마우스 이어를 쓰고, 프린터 실제 Z 한계(예: Bambu 256)와 여유를 문서에 적어 두세요.

## 6. 조인트 설계 (내부 혀 + 바깥에서 곧게 박는 나사)

- **우리 방식**: 한쪽 부품에 인서트가 들어간 혀(tongue), 다른 쪽이 덮고, 바깥 표면에 수직으로 나사(머리는 Ø6×3.2 카운터보어), 정렬은 겹침 + 카본 스파.
- **자료**: 상용 설계는 조각을 키(key)로 맞춘 뒤 CA 로 붙이고 카본 스파를 관통시켜요 ([3DLabPrint 재료/접착](https://3dlabprint.com/faq/materials-for-3d-printing-planes/), [Eclipson Pathfinder](https://www.eclipson-airplanes.com/pathfinder)). AeroFold V2 VTOL 은 날개 조각이 서로 끼워지는 소켓 방식 ([MakerWorld AeroFold V2](https://makerworld.com/en/models/1810710-aerofold-v2-folding-vtol-1-6m-plane)).
- **판정: 적절 (무게 대가 있음)**. 정렬은 스파가, 전단은 겹침이 받으니 구조 논리는 맞아요. 다만 0.44 mm 외피에 Ø6×3.2 카운터보어를 내려면 국부 두께 ≥ 5 mm 패드가 필요해서 조인트마다 무게가 붙어요.
- **권장**: 굽힘은 카본 스파가 받도록 하고 나사는 '빠지지 않게 잡는 역할'만 하도록 개수를 최소화(조인트당 2개). 카운터보어 패드는 내부 리브와 이어 붙여 고립된 덩어리가 되지 않게 하세요.

## 7. 전부 나사 조립 vs 접착

- **우리 방식**: 모든 연결을 M3 인서트 + 나사로. 현재 기록 85–94개 나사, 79개 인서트, 나사·인서트·자석 합계 128 g.
- **자료**: Eclipson, 3DLabPrint 모두 영구 연결은 CA(+경화촉진제)로 접착하고 나사는 분리가 필요한 곳에만 써요 ([Eclipson Model A](https://www.eclipson-airplanes.com/modela), [3DLabPrint](https://3dlabprint.com/faq/materials-for-3d-printing-planes/)). 영구 연결은 CA, 분리가 필요한 연결은 나사라는 게 일반적인 정리예요 ([Kingroon 가이드](https://kingroon.com/blogs/3d-printing-guides/how-to-3d-print-rc-plane)). 인서트 자체는 강해요: M3 당김 약 1400 N, 돌림 3 Nm ([CNC Kitchen](https://www.cnckitchen.com/blog/are-our-heat-set-insert-datasheets-wrong), [CNC Kitchen 비교](https://www.cnckitchen.com/blog/helicoils-threaded-insets-and-embedded-nuts-in-3d-prints-strength-amp-strength-assessment)).
- **판정: 개선 필요 (중간)**. 시제기에서 부품 교체가 쉬운 장점은 커요. 하지만 운반·정비 때 풀 일이 없는 연결(날개 패널 안 조각끼리, 동체 조각끼리)까지 나사로 하면 패드·혀·하드웨어 무게(조인트당 대략 5–15 g)가 쌓여요.
- **권장**: 두 갈래로 나누기. **분리 연결(나사 유지)**: 외측 패널↔노드 블록, 꼬리, 해치, 착륙장치, 서보 덮개, 붐. **영구 연결(선택적으로 CA)**: 같은 패널 안의 날개 조각, 동체 조각. 지금 설계는 그대로 두되 '접착으로 바꿔도 되는 조인트' 목록을 만들어 두면, 시제기 비행 후 2차 기체에서 무게를 줄일 수 있어요. 이건 사용자 방침과 충돌하므로 결정은 사용자에게.

## 8. 인서트 구멍 Ø4.2

- **자료**: CNC Kitchen 시험에서 출력 그대로의 구멍은 **CAD Ø4.2 가 최적**(이론 최대 강도의 약 90 %), 4.2 보다 크면 강도가 급격히 떨어짐. 데이터시트 값 4.0 은 출력 수축(약 0.25 mm)을 고려하지 않은 값. ([CNC Kitchen](https://www.cnckitchen.com/blog/are-our-heat-set-insert-datasheets-wrong), [Ruthex 기준 4.24 모델링 → 실측 4.0](https://www.printables.com/model/707184-ruthex-practice-and-measurement-tools))
- **판정: 적절**. **권장**: 프린터마다 다르니 4.0/4.1/4.2/4.3 시험 조각을 출력 방향 2가지(세로·가로)로 뽑아 확인(CNC Kitchen 도 시험 조각을 권장, [팁 글](https://www.cnckitchen.com/blog/tipps-amp-tricks-fr-gewindeeinstze-im-3d-druck-3awey)).

## 9. 구멍 깊이 6.7 (M3×5.7 + 1.0, 막힌 구멍)

- **자료**: 막힌 구멍은 인서트보다 약 1 mm 깊게 ([CNC Kitchen 팁](https://www.cnckitchen.com/blog/tipps-amp-tricks-fr-gewindeeinstze-im-3d-druck-3awey)), M3 구멍 깊이 6.7 ([Accu/Ruthex 정리](https://www.accu.co.uk/p/488-threaded-insert-hole-size-charts-for-3d-printing-pla-petg-resin)), 다른 자료는 +0.5–2 mm ([InsertGuide](https://insertguide.com/guides/heat-set-insert-hole-size/)).
- **판정: 적절**. **권장**: 구멍 바닥 아래 최소 1.2 mm 재료를 남기고(꼬리 핀 혀에서 이미 1.2 확보한 방식 유지), 나사 끝이 바닥에 닿지 않도록 나사 길이 − 체결판 두께 ≤ 5.7 확인.

## 10. 입구 챔퍼 1 mm × 45°

- **자료**: CNC Kitchen 은 "보통 챔퍼는 필요 없다"고 해요 ([CNC Kitchen 팁](https://www.cnckitchen.com/blog/tipps-amp-tricks-fr-gewindeeinstze-im-3d-druck-3awey)). Markforged 는 입구가 넓은 단차 구멍을 정렬·녹은 플라스틱 받이로 권장 ([Markforged](https://markforged.com/resources/blog/heat-set-inserts)).
- **판정: 개선 필요 (경미)**. 1 mm 챔퍼(입구 Ø6.2)면 인서트를 표면에 맞춰 넣었을 때 위쪽 약 1 mm(5.7 중 약 17 %)가 덜 물려요. 정렬에는 도움이 돼요.
- **권장**: 0.5 mm×45° 로 줄이거나, 1 mm 를 유지하려면 인서트를 표면보다 0.5 mm 아래로 넣고 깊이를 7.2 로. 어느 쪽이든 큰 문제는 아니에요.

## 11. 보스 벽 ≥ 1.6, 보스 Ø8

- **자료**: 구멍 둘레 최소 1.6 mm, 하중을 받으면 더 두껍게 ([InsertGuide/정리](https://insertguide.com/heat-set-insert-minimum-wall-thickness-reference-for-3d-printed-parts/), [Meshra](https://meshra.ai/blog/heat-set-inserts-3d-printing)). 얇은 벽이면 보스가 갈라지고, 높은 보스·가장자리 보스는 리브로 받치기 ([InsertGuide 보스](https://insertguide.com/guides/guides-how-to-design-bosses-for-heat-set-inserts/)).
- **판정: 적절** (보스 Ø8 → 벽 약 1.9). **권장**: 하중 큰 곳(노드 블록 ↔ 외측 패널, 착륙장치)은 Ø9–10 + 리브 2개. 2번 항목(슬라이서가 실제로 꽉 채우는지)이 해결돼야 이 수치가 의미 있어요.

## 12. 설치 온도 200–220 °C

- **자료**: 출력 온도보다 10–20 °C 높게, PLA 는 약 225 °C ([CNC Kitchen 팁](https://www.cnckitchen.com/blog/tipps-amp-tricks-fr-gewindeeinstze-im-3d-druck-3awey)); CNC Kitchen 강도 시험은 240 °C 로 설치 ([CNC Kitchen](https://www.cnckitchen.com/blog/are-our-heat-set-insert-datasheets-wrong)). 90 % 정도만 인두로 넣고 나머지는 평판으로 눌러 버(burr) 줄이기.
- **판정: 개선 필요 (경미)**. 200 °C 는 PLA 출력 온도(3DLabPrint 230 °C)보다 낮아 시간이 오래 걸리고 주변을 넓게 데워요.
- **권장**: 문서 문구를 "225–240 °C, 90 % 까지 인두로 누르고 나머지는 평평한 금속판으로 눌러 표면과 맞춤, 인두는 축과 일직선"으로 수정.

## 13. 출력 방향과 인서트 축 (날개)

- **우리 방식**: REV2 H 항은 "인서트 축은 출력 Z 와 평행하게"를 권장. 그런데 날개 조각은 뿌리를 바닥에 두고 세워 출력하고, 나사는 외피에 수직(위·아래 면)으로 박히므로 **날개의 인서트 구멍은 출력 기준으로 전부 수평 구멍**이에요.
- **자료**: 수평·수직 구멍은 출력 결과가 다르고(수평 구멍은 위쪽이 처짐), 최적 지름도 달라요 ([CNC Kitchen 팁](https://www.cnckitchen.com/blog/tipps-amp-tricks-fr-gewindeeinstze-im-3d-druck-3awey)). 당김 하중이 층간 접착 방향으로 걸리면 일찍 파손 ([InsertGuide](https://insertguide.com/guides/pull-out-strength-heat-set-inserts-3d-printed-parts/)).
- **판정: 개선 필요 (중간)**. 하중 방향 자체는 괜찮지만(나사 당김이 층 평면 안에 있음) 구멍 형상이 처질 수 있어요.
- **권장**: 수평 인서트 구멍에도 Ø4.2 봉 구멍처럼 티어드롭 지붕을 쓰지 말고(인서트 고정력이 줄어듦), 대신 수평 방향 시험 조각으로 지름을 따로 정하세요(예: 수평 4.3). cadlib 에 `insert_hole(..., print_axis=...)` 로 방향별 지름을 적용하는 것을 권장.

## 14. 부품 방향 / 서포트

- **우리 방식**: 날개·꼬리는 세워서, 동체 조각은 기체 축을 세워서 출력, 봉 구멍은 티어드롭 지붕, 서포트 없는 설계.
- **자료**: 1줄 벽 비행기 부품은 서포트 없이 내부 구조로 벽을 받쳐요 ([3DLabPrint](https://3dlabprint.com/faq/prusaslicer/)). 층간 접착이 중요하므로 230 °C·냉각 없음 ([3DLabPrint 재료](https://3dlabprint.com/faq/materials-for-3d-printing-planes/)).
- **판정: 적절**. 굽힘은 카본 스파가 받으므로 세워 출력(층이 스팬 방향으로 쌓임)이 표준이에요.
- **권장**: 자동 검사(`fits_bed`)에 '45° 넘는 아래쪽 면(overhang)' 검사를 추가해 서포트가 필요한 면이 없는지 확인. 통합 중앙 몸체(날개 뿌리 + 동체)처럼 큰 덩어리는 필렛 아랫면 overhang 이 생기기 쉬우니 특히 확인.

## 15. PLA 열·크리프 (나사 풀림)

- **자료**: PLA 는 50 °C 넘으면 무르기 시작, 차 안이나 직사광선 금지 ([3DLabPrint](https://3dlabprint.com/faq/materials-for-3d-printing-planes/)). 유리전이 55–65 °C, 나사로 조인 PLA 는 데워지면 크리프로 풀릴 수 있고 모터 플랜지에서 실제로 문제된 사례 ([JLC3DP](https://jlc3dp.com/blog/pla-temperature-resistance), [MM Science 2021](https://www.mmscience.eu/journal/issues/march-2021/articles/experimental-analysis-of-temperature-resistance-of-3d-printed-pla-components/download)).
- **판정: 개선 필요 (중간)**. 한국 여름 직사광선 + 어두운 색 PLA 면 표면이 쉽게 60 °C 를 넘어요. 모터 마운트는 구입품이라 다행이지만, 푸셔 방화벽(PLA)에 알루미늄 마운트를 볼트로 붙이는 부분은 위험해요.
- **권장**: (a) 밝은 색 PLA, (b) 푸셔 방화벽은 모터 열이 직접 닿지 않게 알루미늄 마운트와 사이를 띄우고 와셔로 면압 분산, (c) T 단계 점검표에 '비행 전 나사 조임 확인(과조임 금지)' 추가, (d) 나사 나사산에 미디엄 나사고정제는 소량만(PLA 에 닿지 않게).

## 16. 나사 길이 3종 규칙 (현황)

- **현황**: `screw_audit.json` 는 M3×8 57개, M3×12 8개, 길이 정보 없음 18개(위반 18), `mass_cg.json` 하드웨어 집계에는 10/16/25/35 mm 도 남아 있어요. CAD 수정이 진행 중이라 이전 데이터가 섞인 것으로 보여요.
- **판정: 개선 필요 (중간)**. 출력과 직접 관계는 적지만, 보스 높이가 나사 길이에 맞춰 정해지므로 길이 미정이면 보스 깊이 검증이 안 돼요.
- **권장**: 이번 수정이 끝나면 screw_audit 위반 0, mass_cg 하드웨어 집계가 {8, 12, 20} 만 나오는지 확인.

---

## 우선 할 일 (순서)

1. **슬라이서 설정 정의 + 보스 수정자 내보내기** (2번) — 이게 없으면 나사 연결부가 모두 약해요.
2. **출력물 무게 1.4–1.6 kg 목표로 줄이기** (3번) — 노드 블록·꼬리를 shell 형상으로.
3. **시험 출력**: 인서트 구멍 조각(세로·가로, 4.0–4.3), 날개 조각 1개, 노드 블록 1개 → 지름·무게·시간 계수 교정 (4, 8, 13번).
4. 문서 수정: 설치 온도 225–240 °C, 챔퍼 0.5 mm 또는 인서트 0.5 mm 내림, 밝은 색 PLA·열 주의 (10, 12, 15번).
5. 2차 기체용으로 '접착으로 바꿔도 되는 조인트' 목록 작성 (7번, 사용자 결정 필요).
