# 쌍붐 쿼드플레인 — build123d 코드 CAD

`../airframe_design.html` 의 `computeDesign` 값(직선 날개 시위 235, 날개폭 1800, taper 1.0, Vs 10.1)으로
기체 전체를 build123d 로 만들어요. Fusion · MCP 는 쓰지 않아요.

## 설계 규칙

- 출력물 100 % PLA: 외피 = LW-PLA, 나머지 = 일반 PLA. 푸셔 방화벽은 열차단판(1 mm 알루미늄 또는 G10 + 나일론 스페이서 5 mm)을 함께 씀
- 모든 파트가 240 × 240 × 240 mm 안 (축 정렬, 대각 배치 없음)
- 접착 없음: 모든 이음은 M3 나사 + 열압입 인서트, 정렬은 핀 · 스파 · 뒤봉
  - 인서트 구멍 Ø4.2 × 6.7, 입구 1 mm 챔퍼 / 통과 구멍 Ø3.5 / 머리 카운터보어 Ø6.0 × 3.2
- 리프트 모터 마운트는 구입품 (Ø20 튜브 클램프, 바깥 3° 기울임), CAD 에는 참조 형상만
- 기수는 둥글고 탑재 카메라 없음, 동체는 Mugin 식으로 날개 뿌리를 감싸는 블렌드 (날개는 볼트로 분리)

## 파일

| 파일 | 내용 |
|---|---|
| `geom.py`, `geom_1800.json` | 설계값 읽기 (computeDesign 결과 캐시) |
| `cadlib.py` | 공용 형상 · 인서트 · 볼트 구멍 · 검사 함수 |
| `parts_wing.py` | 중앙날개 C1–C3, 외측 OR/OL1–3, 보조익, 서보 덮개 |
| `parts_fuselage.py` | 동체 외피 4조각, 해치 2장, 기어 마운트, 새들 · FC, 트레이, 방화벽 |
| `parts_nodes.py` | 노드블록 (날개 ↔ 붐), 붐 클램프 캡, 구입 모터 마운트 참조 |
| `parts_tail.py` | 수평 · 수직 꼬리, 승강타 · 방향타, 꼬리 조인트 |
| `parts_small.py` | 랜딩기어 발, 보조익 혼 |
| `build_all.py` | 모든 모듈 실행 → 조립 STEP · 검사 · 그림 · `print_list.html` |
| `print_list.html` | 출력 목록 (재료 · 수량 · 방향 · 시간 · 무게), 구입품, 볼트, 조립 순서, 무게 예산 |
| `out/stl/` | 출력용 STL (이미 출력 방향으로 놓여 있음) |
| `out/step/` | 파트별 STEP (기체 좌표) |
| `out/manifest.json` | 파트 · 하드웨어 목록 |
| `out/assembly_report.json` | 간섭 · 베드 · 구멍 검사 결과 |
| `out/img/` | 조립 그림 (`assembly_iso/top/side.png`)과 모듈별 그림 |

## 실행

```bash
pip install build123d manifold3d matplotlib numpy
python build_all.py                 # 전체 (동체 외피 때문에 약 20 분)
python build_all.py --reuse-fus     # 동체 BREP 캐시 사용
python build_all.py --skip-build    # 이미 만든 파트로 조립 · 검사 · 목록만
python build_all.py --only wing,nodes
python parts_wing.py                # 모듈 하나만
```

`out/quadplane_assembly.step` (약 340 MB, 색: LW-PLA 베이지 · PLA 파랑 · 카본 검정 · 구입품 주황)은
GitHub 용량 제한 때문에 저장소에 넣지 않아요. `--skip-build` 로 몇 분 안에 다시 만들 수 있어요.
`out/cache/` 도 저장소에서 빠져 있어요.

## 다른 설계값으로

```bash
python build_all.py --b 2000 --mv auto
```

결과는 `out_b2000_.../` 에 따로 저장돼요.
