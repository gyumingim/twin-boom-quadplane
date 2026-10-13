# 검증: tail-boom joint (꼬리 붐 결합) 항목

작성 2026-10-07. 조사 전용(설계 파일 수정 없음). 각 URL을 직접 열어 확인. 403 차단된 페이지는 검색 결과 요약/대체 URL로 확인했고 그렇게 표시함.

| # | 항목 | 판정 | 요약 |
|---|---|---|---|
| 1 | MakerWorld 2530068 붐 홈 크게+테이프 | **수정 후 채택** | "트윈붐"이 아님: 쌍발(twin-motor) 기체에 22 mm 카본봉 **1개** 또는 20 mm PVC 관 꼬리 붐. 홈을 일부러 약간 크게 만들고 마스킹/투명 테이프로 맞춤은 확인. "M3 나사 여러 개로 붐 고정"은 확인 안 됨(BOM에 M3 나사만 있음) |
| 2 | Mugin 2600 꼬리붐 고정 (US12129057 선행기술) | **채택** | 원문: "fixed on a lower plane of a center wing section with inserts and four screws", 꼬리 쪽 "tail assembly has related grooves ... fixed with the screws". 단점: 공구 필요, 나사·인서트 분실 |
| 3 | 도킹 척 + 베이어닛 특허 (Justia 사본) | **채택(URL 교체)** | Justia 403 → 같은 특허 Google Patents 원문으로 확인. 도킹 척, L자 컷아웃(female bayonet), 붐 축에 수직인 고정핀, male-female 커넥터, "fixing rigidity similar to integral coupling" 정성 주장, 수치 없음. 출원인 ukrspecsystems LLC |
| 4 | Heewing T2 퀵릴리스 꼬리붐 | **수정 후 채택** | getfpv 페이지 403. nextfpv 상품 페이지에서 "Quick release Tail boom (built-in connector)", "fully modular design" 확인. "날개·꼬리·붐 모두 납땜 없이 커넥터 연결"은 확인 안 됨 → 삭제 |

## 상세

### 1. MakerWorld 2530068
- 확인 출처: 검색 결과 요약(makerworld.com/models/2530068, 직접 열기 403). "1x 22mm Carbon Fiber Rod OR a 20mm PVC Pipe", "designer intentionally oversized the rod channels slightly ... a bit of tape to get the perfect, snug fit".
- 기각 부분: 트윈붐, M3 다수로 붐 고정.
- 우리 적용: 테이프 심은 접착제가 아니므로 무접착 규칙과 충돌 없음. 다만 테이프 두께 의존 맞춤은 반복성 낮음(추정) → 클램프 슬릿+나사 조임이 더 낫다.

### 2. Mugin 2600 (US12129057 배경 기술)
- https://patents.google.com/patent/US12129057B2/en
- 우리 적용(추정, 특허에 없는 해석): 꼬리 쪽에서 붐 끝이 홈에 앉고 나사로 고정하는 구조 → 홈/새들이 위치·하중을 받고 M3는 빠짐 방지 역할로 두는 것이 PLA에 맞음.

### 3. 도킹 척 + 베이어닛
- 원 URL https://patents.justia.com/patent/12129057 은 403. 동일 특허라 Google Patents로 교체.
- 금속 척은 범위 밖. L자 홈+핀 위치결정 + M3 1개 잠금 혼합안은 PLA로 가능할 것(추정, 시험 없음).

### 4. Heewing T2 Cruza
- https://www.nextfpv.com/products/hee-wing-t2-cruza-1-2m-wingspan-pnp
- 우리 적용: 포드↔붐 이음부에 꼬리 서보 커넥터 칸을 두어 탈착 시 배선 보존.
