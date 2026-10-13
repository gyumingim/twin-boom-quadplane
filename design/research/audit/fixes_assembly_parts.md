# 감사 5·9번 반영 기록 — modules/assembly.js, modules/parts.js (2026-10-04)

담당 파일: `modules/assembly.js`, `modules/parts.js` 두 개만 고침. `cad/`, `airframe_design.html` 같은 다른 파일은 건드리지 않음.

## 바꾼 것

### assembly.js (3단계 출력·조립 전체를 다시 씀)
- **3-0 시편 먼저**: T1 인서트 구멍(Ø4.0~4.3, 세로·가로), T2 보스 단면, T3 카본 끼움 링, T4 날개 이음, T5 노드블록(무게, 클램프, 모터 1개 최대추력 × 1.5 매달기), T6 꼬리 조인트. 시편마다 잴 것, 합격 기준, 결과를 반영할 곳을 적음. 출력 동결 조건 G-B: 시편 전부 합격, 슬라이서 기준 무게 ≤ 1600 × 1.05 g, screw_audit 위반 0.
- **3-1 슬라이서 설정**: A 셸(3DLabPrint 식: 벽 1, 채움 0, Even/Odd, 230 °C), B 블록(벽 3~4, 채움 25~40 %, 솔리드 채움 임계 면적 50~70 mm²), C 보스 모디파이어(Ø12, 벽 3 이상, 채움 100 %, 모든 보스).
- **3-2 슬라이서로 무게·시간 다시 내기**: PrusaSlicer CLI(`--export-gcode --load --output`), G-code 주석 `; filament used [g]`, `; estimated printing time (normal mode)`(PrusaSlicer 2.8.1 소스로 확인). 빈 칸을 채우는 비교표, 시편으로 보정 계수 구하기.
- **3-3 인서트 넣기**: 225~240 °C, 90 % 까지 인두로 넣고 나머지는 평평한 금속판으로 눌러 표면과 맞추기, 축과 일직선으로. 구멍 Ø4.2 + 챔퍼 1, 깊이 6.7, 보스 ≥ 8 (요구사항 값 그대로).
- **3-4 나사**: M3 ×8/×12/×20 만 쓰고 겉면에서 일직선으로 꽂음, 머리 자리 Ø6.0 × 3.2, 과하게 조이지 않음, PLA에는 나사고정제 쓰지 않음. 연결부별 개수는 추정값이고 기준은 `cad/out/screw_audit.json`.
- 접착(에폭시·CA·핫글루·미세풍선), 크래들 지그, 상반각 쐐기, LW-PLA·PETG·ASA·PA-CF 설정, 24 h 경화 대기, Fusion 모델링 안내를 지움. 카본은 끼워 넣기만 하고, 빠지지 않게 하는 일은 덮는 부품의 나사가 함. 출력물은 무게를 PLA 1.24 로 계산하고, 시간은 셸 11 g/h·블록 20 g/h 로 다시 셈 (공식 추정이라고 표시).
- 단계별 조립 12단계를 다시 씀: 시편 → 동결 → 출력·인서트 → 카본 → 중앙 몸체 → 노드·붐 → 외측 날개 → 꼬리 → 서보 → 모터 → 기어 → 무게·CG. `assemblyStepHours` 의 경화 표시는 모두 0 (guide.js 에서 nCure = 0 확인).
- 리프트 모터 3° 바깥 기울임: 구매한 마운트를 붐 둘레로 3° 돌려서 맞춤.
- 1단계: build123d CAD 를 검토하는 순서로 바꾸고, CAD 부품 이름과 manifest·screw_audit 체크 항목을 넣음.

### parts.js
- 재료를 모두 PLA(1.24) 로 바꿈. 나사 길이는 `m3Len/m3Floor` 로 {8, 12, 20} 에 맞춤. 인서트 문구는 Ø4.2 + 챔퍼 1, 깊이 6.7, 보스 Ø8. 머리 자리 Ø6.0 × 3.2, 나사 관통 Ø3.5.
- 부품 3(새들 + M4 날개 볼트)을 "없어짐 → 중앙 몸체" 로 바꿈. 부품 5(출력 모터 마운트)는 구매 마운트 카드(MakeFlyEasy M5015 ×4, 13 kg 은 사용자 값)로 바꿈. 지금 쓰지 않는 그리기 함수는 지움.
- 접착·TPU·나일록·관통 볼트·PLA 직접 탭·GPS 마스트(겉면 돌출)를 없앰. 해치는 따로 출력하고 안쪽 턱에 끼워 겉면과 같은 높이가 되게 함, 자석은 압입. 맨 위에 "CAD 가 기준" 안내를 넣음.

## 새로 확인한 것 (근거)
- **PrusaSlicer 의 "Solid infill threshold area" 는 채움 밀도가 0 보다 클 때만 작동함.** 근거: `LayerRegion.cpp` v2.8.1 L888–895 `if (! spiral_vase && ... fill_density.value > 0)`, https://github.com/prusa3d/PrusaSlicer/blob/version_2.8.1/src/libslic3r/LayerRegion.cpp. 그래서 감사 9번의 첫 번째 방법(임계 면적 50~70 mm²)은 채움 0 % 인 셸 부품에서는 **효과가 없음**. 셸 부품은 모디파이어가 꼭 있어야 하고, 임계 면적은 블록 부품(채움 > 0)에만 쓸 수 있음.
- OrcaSlicer 의 "Minimum sparse infill threshold" 는 효과가 없다는 보고가 있음: https://github.com/OrcaSlicer/OrcaSlicer/issues/6750
- CNC Kitchen 팁: PLA 는 약 225 °C(출력 온도 + 10~20 °C), 90 % 까지 넣은 뒤 평평한 면으로 마무리, 막힌 구멍은 인서트 길이 + 1 mm, 세로·가로 구멍은 맞는 지름이 다를 수 있음. https://www.cnckitchen.com/blog/tipps-amp-tricks-fr-gewindeeinstze-im-3d-druck-3awey
- 3DLabPrint PrusaSlicer 설정: 벽 1, 상하 0, 채움 0 %, Even/Odd, 230 °C, 베드 56 °C. https://3dlabprint.com/faq/prusaslicer/
- MakeFlyEasy M5015 제조사 사양(무게·KV·나사 패턴)은 웹 검색으로 찾지 못함. 그래서 parts.js 에는 "제조사 사양서로 확인" 이라고만 적음.

## 다른 담당에게 넘길 것
- **airframe_design.html (computeDesign)**: 부품 이름에 "해치는 조립 후 칼선 따라 잘라냄", "GPS 마스트", "100 % 채움" 같은 옛 문구가 남아 있음. PLA `gph` 25 는 얇은 벽 출력에는 너무 낙관적임(실측 10~12 g/h). assembly.js 는 이 값 대신 직접 계산함.
- **guide.js L301**: "30분 에폭시·CA" 문구가 남아 있음 (접착을 쓰지 않는 방침과 맞지 않음).
- **CAD**: hardware log 의 보스 좌표로 Ø12 모디파이어 원기둥을 3MF 에 함께 내보내기. screw_audit 에 길이가 비어 있는 나사 18개 정리. 가로(수평) 인서트 구멍 지름은 시편 T1 결과에 따라 따로 정하기.
- **build_guide.html**: 모듈을 인라인으로 복사한 파일이라 다시 생성해야 이번 변경이 반영됨.

## 테스트
- Node 에서 지금 `airframe_design.html` 의 computeDesign 을 불러와 render_assembly · render_parts 를 그려 봄. 입력 (1800, 3.3, arch), (2200, 4.4, legs), (2500, 5, legs), (1500, 2.5, arch), (1200, 2, arch) 모두에서 NaN/undefined 없음. headless Chrome 스크린샷으로 표와 그림을 눈으로 확인함. guide.js 의 guideTime: s3 = 21~38 h, nCure = 0, printH = 144 h.
