# 검증: 날개 패널 이음 (wing panel joint)

검증일 2026-10-07. 각 URL을 직접 열어 확인함(AeroFold는 403 → 검색 요약으로만 확인).

| # | 항목 | 판정 | 근거 / 정정 |
|---|---|---|---|
| 1 | DeltaQuad Evo 날개 장착 | **채택** | 페이지 원문: "a big spar close to the leading edge and a smaller spar close to the trailing edge", 동체의 blind holes에 삽입, "cuboid-shaped keying mechanism ... in front of the big spar ... prevents mounting the wings on the wrong side", 잠금 시 click 소리 + "wing lock must sit flush with the fuselage". 추가: 날개 끝이 아래로 향하게 장착하라는 문구 있음. 스파 지름 등 치수는 페이지에 없음. https://docs.deltaquad.com/evo/setup/assembly |
| 2 | AeroFold V2 | **조건부 채택(약한 근거)** | 페이지 직접 접속 403. 검색 요약으로 확인된 것: 1.6 m 접이식 VTOL, "print-in-place tube clamping system for rigid carbon spar", "socketed printed wing segment fit inside each-other for perfectly flush & strong results", A1 Mini 출력, NACA4414→4412, 5인치 FPV 모터 4개, 서보 1개 추가 접이 기구. **"TPU 힌지 삽입물"은 확인 안 됨 → 삭제.** 치수 없음. https://makerworld.com/models/1810710 |
| 3 | Mugin GV500 날개 이음 | **채택(정정)** | 원문: 중앙익↔외익 연결을 steel-and-wood latch에서 aluminum으로 바꿔 반복 조립 시 변형·유격·걸림 감소; 중앙익은 외부 걸쇠 대신 볼트로 동체에 고정; VTOL 붐 정적하중 2.5배; 모터마운트 300 kg 무변형 시험. **"내부 걸쇠"의 '내부'는 원문에 없음 → 삭제.** https://www.muginuav.com/product/mugin-gv500c-airframe-kit/ |
| 4 | Gator RC 22 mm 조이너 + 슬리브 | **채택(관련성 낮음)** | 원문: OD 22 mm, 벽 1 mm, 길이 850 mm, 70 g, 슬리브 벽 0.22 mm·길이 850 mm. 우리 이음은 나사 고정이라 현재는 참고만. 우리 스파 Ø18과 규격이 달라 그대로 쓸 수 없음. https://www.gator-rc.com/products/7-8-wing-tube-set-carbon-fiber-w-sleeve-gator |

## 결론
- 4개 모두 출처에서 핵심 주장이 확인됨. 정정 2건(AeroFold의 TPU 힌지 삭제, Mugin의 '내부' 삭제).
- 우리 설계에 바로 쓸 것: DeltaQuad식 좌우 비대칭 키(오조립 방지)와 "면일치 = 정상 장착" 육안 점검(조립 설명서 항목). Mugin 사례는 반복 탈착 이음에 무른 재료 걸쇠를 피하라는 근거(PLA 스냅 대신 인서트+M3).
