# 검증: 날개-동체 결합 (wing-fuselage joint) 항목

검증일 2026-10-07. 각 URL을 직접 열어 주장과 숫자가 실제로 있는지 확인했다. 연구 전용이며 설계 파일은 고치지 않았다.

| # | 항목 | 판정 | 근거 / 수정 |
|---|---|---|---|
| 1 | Autoflight 특허 US12103717 (원뿔 락헤드 + 스프링 볼트 + 잠금판) | **채택(수정)** | https://patents.google.com/patent/US12103717 — 양수인 Autoflight Kunshan Co Ltd 확인. "the front end of the lock head is cone-shaped", 잠금 홈, 압축 스프링 볼트, 볼트에 고정된 잠금판(락헤드 진행 방향에 수직으로 이동) 확인. "4면 지지 홈"은 원문에 그대로 없음: 볼트 안쪽 관통 구멍의 clamping groove + 잠금 홈 모양에 맞춘 arc-shaped groove로 정정. |
| 2 | ArduPilot 포럼 VTOL 날개 4~5° 비틀림 | **채택(수정)** | https://discuss.ardupilot.org/t/reinforcement-for-vtol-wing-twist/87632 — 25×23 mm 카본 튜브 스파, 투명 필름, 요 때 4~5° 비틀림, "뿌리~VTOL 팔 사이 3~4 cm 간격 세로 카본 띠" 제안 확인(기체 Striver mini 4+1, 질문 글이며 효과 미확인). **"별도 포럼 의견: 시위 방향 H 장착 항력/비틀림" 문장은 이 URL에 없음 → 삭제.** |
| 3 | 스프링 락 실린더 + 원추 락헤드 특허 | **기각(중복)** | 1번과 같은 URL·같은 특허. 1번에 통합. |
| 4 | DeltaQuad Evo 무공구 날개: 스파 2개 + 직육면체 키 | **채택** | https://docs.deltaquad.com/evo/setup/assembly — "big spar close to the leading edge and a smaller spar close to the trailing edge", 동체 막힌 구멍(blind holes), 딸깍 소리 + 날개 락이 동체와 같은 높이(flush), 큰 스파 앞 직육면체 블록이 좌우 오조립 방지 모두 확인. |
| 5 | Eclipson Gö 1 Wolf 분리 날개 키트 (Ø5 핀, M3×15 4개, 벽 2줄 30 %) | **기각(확인 불가)** | https://makerworld.com/models/1862539 — WebFetch 403, curl은 JS 빈 껍데기(5.6 kB), 검색에서도 이 모델 ID·숫자를 찾지 못함. 숫자 전부 미검증이라 근거로 쓰지 않음. 필요하면 브라우저로 직접 확인 후 재등록. |
| 6 | 받음각 핀은 경질 블록에, 짧은 핀 각자로 충분 | **채택(수정)** | https://www.gliderireland.net/forum/index.php/topic,909.0.html — 폼(EPP) 글라이더 이야기. "balsa block or a disc of plywood ... fit the pin and socket to these rather than directly to the foam", 탄소/알루미늄 튜브 소켓, 뿌리 합판 리브 제안 확인. 이유: 착륙 충격 반복으로 폼 구멍이 커짐. **"좌우를 잇지 않은 짧은 핀으로 충분" 주장은 원문에 없음**(최종안은 동체를 관통하는 다월 + 각 날개 뿌리 리브 구멍) → 삭제. 원문은 폼 대상이므로 PLA 적용은 유추(추정). |

## 요약
- 채택 4건(1, 2, 4, 6), 기각 2건(3 중복, 5 확인 불가).
- 수정 사항: 1번 "4면 지지" 표현 정정, 2번 H 장착 문장 삭제, 6번 "짧은 핀 각자" 삭제.
