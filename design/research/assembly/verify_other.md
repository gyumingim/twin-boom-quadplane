# 검증: 카테고리 "other" (조립·체결 조사 항목)

검증일: 2026-10-07. 방법: 각 URL을 직접 열어(PDF는 내려받아 텍스트 추출) 주장과 숫자가 원문에 있는지 확인.
판정: 통과 = 원문 그대로 확인 / 수정 통과 = 일부 틀리거나 출처가 달라 고쳐서 통과 / 기각 = 근거 없음.

| # | 항목 | 판정 | 근거·수정 내용 |
|---|---|---|---|
| 1 | Boeing/Insitu US12071216 도브테일 탭 | 통과 | 제목 "Modular unmanned aerial vehicle connection system having insertable tabs", 양수인 Boeing(원 Insitu). 원문: "the tab to be inserted into the slot in a direction that is opposite to a direction of travel of the UAV", "within 5 degrees ... so that pressure acting on the aerodynamic body ... aids in securing", "a lock pin (e.g., a spring-loaded pin ...)". 원문은 "도브테일"보다 "tab/slot"이 중심이므로 도브테일 단면은 실시예 표현으로 봄. |
| 2 | James Pike US11225332 breakaway peg | 통과 | "two breakaway pegs ... and a mounting clamp", "C-shaped section ... resiliently deform", "registration pins", "release ramps translate a side-to-side motion into an unplugging force". 주의: 경사면은 **전기 커넥터**의 분리용. 등록 핀도 전기 커넥터 쪽. 문구 수정. |
| 3 | DJI M350 RTK 암 잠금 감지 | 통과 | "incorporating a magnet that detects whether the lock is properly secured", "prevents takeoff and displays a warning message in Pilot 2". 틈 기준 대안은 우리 추정. |
| 4 | 3DLabPrint PolyAir 50 °C 경고 | 통과 | "same as a regular PLA, softens at temperatures higher than 50°C", "Avoid ... direct sunlight or leaving the model in a car", "Darker colours warp on direct sunlight". '유리전이'라는 단어는 원문에 없음 → "연화"로만 표기. 검은 카본 붐에서 열이 옮는다는 것은 추정. |
| 5 | Stork VTOL modifier STEP | 통과 | 매뉴얼 18쪽 "MODIFIERS": STEP 실체를 "motor mounts, servo sections, the fuselage around the main landing skids, and the wing attachment points for the lift motor arms"에 제공, "increasing the number of walls to 2–3 and the infill density to 5–10%". 본체는 single wall(LW 부품). |
| 6 | MiniHawk VTOL 벽·채움표 | 통과 | README: 날개 0.4 mm/5 % Cubic, 기수 0.4/10 %, 꼬리 0.4/10 %, 나셀 0.8/20 %, 모터 틸트 마운트 0.8/30 %, 층 0.2, PLA 약 460 g, 스파(≤6.5 mm) 비접착 재사용 가능. CA·핫멜트 접착 위주 확인. "모터 마운트" → "모터 틸트 마운트"로 수정. |
| 7 | Show HN 3D 프린트 VTOL | 통과 | 원문: "I would add dovetails or other clips for printed sections if I did another printed build." 재료 foaming PLA(Bambu PLA-Aero)·PETG·CFRP 붐/스파. CA 사용은 토론에서 암시 수준 → "접착 이음"으로 완화. |
| 8 | Cygnet VTOL PETG 판 | 통과 | 원 설계(richardg3) "LW-PLA, 2 walls", 빌더 Reb1 출력부 약 1622 g, Allister Schreiber "too heavy to be practical", 원 설계자 "landing legs ... reinforced with a carbon rod and stronger material". |
| 9 | 채움보다 벽 수 (CNC Kitchen, all3dp) | 수정 통과 | all3dp URL은 403으로 확인 불가, "CNC Kitchen 시험"·"40~50 % 이상 효과 감소"는 확인 못 함 → 삭제. 대체 출처 Raspberry Pi 매거진(Ben Everard 실험, CNC Kitchen 아님): 벽 2개 추가 = 파단력 +1.67 kg에 필라멘트 0.42 m, 채움 10 % 추가 = +1.5 kg에 0.96 m. 즉 같은 재료로 벽 쪽이 약 2.5배 효율. |
| 10 | PLA HDT 56.3 °C, 어닐링 후 107.6 °C | 수정 통과(숫자 삭제) | siddament URL 404. 56.3/107.6 숫자는 어디서도 확인 못 함 → 삭제. 대체: Wevolver "Tg 약 60 °C", 어닐링 60–100 °C·15–60분, "Standard PLA typically shrinks by 1–2%", 복잡 형상은 휨. 결론(클램프 구멍 부품은 어닐링 안 함, 밝은 색, 재조임 점검)은 유지. |
| 11 | PLA 크리프·응력 완화 | 수정 통과 | PMC7764475(Waseem 2020)는 **25 °C 인장 크리프**, 낮은 층(0.1 mm)·100 % 채움·**육각(hexagonal) 패턴**이 최적 — ±45°가 아님. arXiv 2302.11240: "non-negligible creep ... even at temperatures well below the glass transition temperature"(굽힘 여부는 초록에 없음). ±45°는 Tüfekçi 외, J. Appl. Polym. Sci. 140(39) 2023: "the +/- 45 degrees infill orientation had the least amount of relaxation in both tensile and bending modes"(avesis 페이지에서 확인, uu245 링크는 내용 로드 안 됨). |
| 12 | Stork 메인 스키드 M3×10 | 통과 | 매뉴얼 27–29쪽: BATTERY PAD에 M3 인서트(보강 부품, 스키드 장착점 포함) → 스키드를 "underside of the fuselage using M3x10 screws", modifier로 보강된 동체, "PC ... tested with a takeoff weight of up to 3000 g". 단, 배터리 패드 자체는 CA로 동체에 접착됨. |
| 13 | Mugin VTOL 빌드 가이드 | 수정 통과 | 제시한 웹 PDF(4450 brief manual)에는 스파 2개·리벳·락너트·"날개→붐" 순서가 **없음**. 오히려 항목 순서가 4. Boom → 7. Center wing이고, 나사 관련은 "apply the screw glue when use the screws"뿐. "4450"은 나사고정제 품번이 아니라 기체 모델명 → 오기. 스파 2개("main spar and the secondary spar ... slide through the centerwing"), 리벳·락너트("Aluminum rivets and floating lock nuts will be used for the motor mounts"), 붐 순서("mounted to the underside once the outer wing is installed")는 로컬 `mugin_docs/Mugin_VTOL_Build_Guide_V1_2930-4000.pdf` 26–28쪽에서 확인. URL을 로컬 파일 + 웹 PDF로 바꿈. |

기각 항목: 없음(모두 수정 후 통과). 단 9·10·13은 원래 출처·숫자가 틀렸으므로 수정본만 쓴다.

## 출처
- https://patents.google.com/patent/US12071216
- https://patents.google.com/patent/US11225332
- https://enterprise-insights.dji.com/blog/matrice-350-top-8-features
- https://3dlabprint.com/shop/polyair-1-0/
- https://flightory.com/wp-content/uploads/2026/04/STORK-USER-MANUAL-VTOL.pdf
- https://github.com/StephenCarlson/MiniHawk-VTOL
- https://hn.svelte.dev/item/44241278
- https://discuss.ardupilot.org/t/3d-printed-cygnet-vtol-build-motor-only-no-control-surfaces-petg-version/142979
- https://magazine.raspberrypi.com/articles/experiments-with-strong-3d-prints
- https://www.wevolver.com/article/annealing-pla-to-maximize-strength-and-heat-resistance
- https://pmc.ncbi.nlm.nih.gov/articles/PMC7764475
- https://arxiv.org/abs/2302.11240v2
- https://avesis.uludag.edu.tr/yayin/07f58e46-3550-414a-bdec-bc5fb5bfe20f/stress-relaxation-of-3d-printed-pla-of-various-infill-orientations-under-tensile-and-bending-loadings
- https://muginuav.com/wp-content/uploads/2021/03/Mugin-4450-VTOL-brief-installation-manual-03262021.pdf
- 로컬: mugin_docs/Mugin_VTOL_Build_Guide_V1_2930-4000.pdf
