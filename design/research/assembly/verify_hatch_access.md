# 검증: hatch/access 항목 (회의적 검증)

검증일: 2026-10-07. 방법: 각 URL을 직접 열어(WebFetch) 주장과 숫자가 페이지에 있는지 확인. 설계 파일은 고치지 않음(조사 전용).

| # | 항목 | 판정 | 요약 |
|---|---|---|---|
| 1 | VT260 / CW-25E / Fighter / Baby Shark 공구 없는 체결 | **부분 승인(수정)** | 해당 URL에는 VT260 문구만 있음. CW-25E·Fighter·Baby Shark 문구와 "DeltaQuad·Mugin 암은 공장 고정/나사" 주장은 이 URL에 없음 → 삭제 |
| 2 | 해치: 앞 혀 + 안쪽 테두리 + 뒤 고정 | **승인** | 문구 확인됨. "M3×8 4개 → 2개" 는 우리 추정 |
| 3 | 자석 해치는 옆 안내 필요 | **승인(약간 수정)** | 옆 안내·앞 다월/혀-홈·뒤 자석 2개 확인. 우리 요구상 자석 불가 |

## 1. CUAV VT260 (부분 승인)
- URL: https://www.worldronemarket.com/product/cuav-raefly-vt260-vtol-uav/
- 페이지 문구(확인): "Quick release structure. The wing, aileron, and vertical tail buckle can be quickly disassembled and assembled without tools, which improves operation efficiency and is convenient for storage and transportation."
- 확인 안 됨(이 URL에 없음): JOUAV CW-25E "10 parts", MFE Fighter "without tools", Foxtech Baby Shark "quick-detach", DeltaQuad/Mugin VTOL 암 고정 방식. 별도 출처가 붙기 전에는 근거로 쓰지 않는다.
- 분류 메모: 내용은 해치가 아니라 날개·꼬리 이음 관행에 가깝다. 결론 "공구 없는 분해는 날개·꼬리에 집중, 노드 클램프는 조이고 두는 부품"은 VT260 한 사례에 기댄 **추정**.

## 2. 해치 혀 + 테두리 (승인)
- URL: https://flyrc.com/?p=1318 ("Making Hatches")
- 확인 문구: "A light-ply tab on the inner surface of one hatch end slips under the bottom inside fuse wall"; 반대쪽은 "a small, self-tapping screw" 또는 nylon swivel 키퍼, 또는 1/8 in 희토류 자석; "a raised square frame on the inner hatch surface that mates with the hatch inside perimeter"; 개구부 안쪽 좌우 가장자리 림(strip) 접착; 자석형은 해치가 얹히는 tab 3개.
- 우리 적용: PLA 해치 앞쪽 혀(동체 벽 아래로 밀어 넣기) + 해치 안쪽 돌출 테두리(위치) + 뒤쪽 M3×8 나사 2개 + 동체 안쪽 받침 턱. 나사 4→2개 절감은 **추정**(진동·풍압 시험 없음). 접착 대신 인쇄 일체형 림.

## 3. 자석 해치 옆 안내 (승인)
- URL: https://stunthanger.com/smf/building-techniques/your-ideas-on-a-hatch-and-it's-latch-please ("Your ideas on a Hatch, and it's latch, please.")
- 확인 문구(Bob Branch): "have lateral guidance on our cowl so the magnets are only retaining downwards, not laterally at all"; 딤플-돌기 정렬; 앞 다월/혀-홈 + 뒤 자석 2개; 자석 점하중 보강. 그 밖에 스프링 래치, 벨크로, 1/4회전 래치 언급.
- 주의: 이 스레드는 컨트롤라인 스턴트기 카울 이야기(작은 기체). 원칙(위치는 형상으로, 고정은 체결로)만 가져온다. 우리 요구상 자석 불가, M3 나사로 대체.
