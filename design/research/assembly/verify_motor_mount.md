# 검증 결과 — 분류 "motor mount" (모터 마운트)

- 검증일: 2026-10-07 · 검증 담당: 회의적 검증자(조사 전용, 설계 파일 수정 없음)
- 방법: 각 URL을 직접 열어 문구·숫자 확인. PDF는 내려받아 `pdftotext`로 글자를 뽑고, Mugin 설명서는 13~19쪽 사진도 직접 봄.
- 판정: **통과** = 원문과 일치 / **수정 통과** = 핵심은 맞지만 글귀나 숫자를 고침 / **기각** = 근거 없음·출처 틀림·관련 없음
- 중복 항목은 하나로 합침(Tarot TL25A3 2건, Volantex Ranger-Ex 2건).

## 요약표

| # | 항목 | 판정 | 핵심 사유 |
|---|---|---|---|
| 1 | Mugin 4450 U자 안장 + 붐 속 ESC | 수정 통과 | 본문과 사진으로 확인(13~19쪽). 나사고정제 문구는 12장(착륙장치)에 있는 일반 주의라서 "모터 나사 전용"이라고 쓰면 안 됨. 수평계 사진 화면은 -5° |
| 2 | Mugin GV293 붐 2분할 + 5° | 통과 | 두 문장 모두 원문 그대로 있음 |
| 3 | ArduPilot 포럼 QuadPlane Tips | 통과 | 인용 5개 모두 확인 |
| 4 | Arrow Air Spearhead | 수정 통과 | 원문은 "outward"(바깥쪽, 토크 방향) 1~2° 기울임이고 "인접한 같은 방향 모터"라는 표현은 없음 → 글귀 수정 |
| 5+6 | Tarot TL25A3 (flyingtech) | 수정 통과(합침) | 6061-T6, Ø25, M4×8 4개, 4 mm 모터판, 배선 슬롯, X자 M4 장공, 58 g 확인. "PLA ≈ 1/20"은 강성(탄성계수) 비. 강도는 약 1/5이라 설명을 고침(추정) |
| 7 | Tarot 25 mm (getfpv) | 수정 통과(약함) | 원문은 403으로 직접 열지 못함. 검색 결과 요약 2건에서 숫자 확인. M3×10 4개가 칼라를 조이는 용도라는 말은 근거 없음 → 삭제 |
| 8 | RCDrone CNC 일체형 | 통과 | Ø20/22/25/28/30, 19~32 mm, 이중 나사 고정 확인 |
| 9 | Hobbywing X6 | 수정 통과 | Ø30/Ø28(어댑터 필요), 720 g 확인. **"X6-SE는 Ø25"는 이 페이지에 없음 → 삭제**. "얇은 링"이라는 형상 묘사도 근거 없음 |
| 10 | Hobbywing X9 Plus | 통과 | Ø40, 149.6×104×130.5, 1760 g, CW/CCW 부품 구분 확인 |
| 11+19 | Volantex Ranger-Ex (PX4) | 수정 통과(합침) | 800 mm 각관을 570+230으로 자름, 모터판 + 다른 판 1장 + M3×25 4개, 300×150×1.5 카본판, UHU POR/CA, 타이랩 ESC 확인 |
| 12 | Skywalker X8 VTOL | 수정 통과 | 부품 목록(15×15×500 각관, 12.8 알루 각관 반 잘라 접착 이음, M4×45 + M4 락너트, 마운트 구멍 새로 뚫기)은 확인. **"관통볼트로 튜브를 지나간다"는 원문에 없음**. 볼트 길이로 미루어 본 추정임 |
| 13 | Nimbus VTOL 와셔 | 수정 통과 | 원문(GregCovey, #1201): 와셔의 주목적은 뒷다리 위치를 지키며 모터 위치를 옮기는 것이고, 부수적으로 "vectored yaw"의 작은 오프셋을 상쇄함. 틸트 트라이콥터라서 우리 쿼드와 구조가 다름 |
| 14 | 모터 열 → PLA 연화 (UAVMODEL) | **기각** | 글은 VTX(70~80 °C)와 안테나 마운트 이야기임. "모터 권선 80 °C 초과", "착륙 전 연화", endless-sphere 사례는 이 URL에 없음(오인용). PLA Tg 55~60 °C, PETG Tg 80~85 °C라는 값만 확인됨 |
| 15 | ArduPilot 공식 QuadPlane Tips | 통과 | 1~2°, 탁자까지 거리 측정, X 믹싱, 안쪽 2~3° 기울임(심/마운트), 3~5° 앞기울임 확인 |
| 16 | Flightory Stallion VTOL V2 | 수정 통과 | 재료표, 300 °C/PC·CF 권장, 테일 마운트 인서트+나사, 앞 마운트 M3 약 15 mm + 너트 + 와셔, 붐 CA, 스파 관통 확인. 다만 이 기체는 2807급 소형 모터 틸트 트라이콥터임을 밝혀 둠 |
| 17 | UWARG 리어 모터마운트 | 통과 | 3 mm 알루판 3°, CF 필라멘트 출력, 수평 미끄럼, 해결안 3개 확인 |
| 18 | Flightory Stork VTOL | 수정 통과 | 인서트, M3×8, 덕트테이프 심, PC, 80~100 % grid 확인. 출처 분류는 "commercial product"(판매 STL 기체) 유지 |

## 항목별 근거와 고친 점

### 1. Mugin 4450 VTOL 설치 설명서 — 수정 통과
- 본문(pdftotext): 13쪽 "4. Boom installation — A. Drilling is required for the wiring & installation of motors and ESCs. B. The motor base is inclined for installation … G. Test it first after wiring … then apply the glue and seal."
- 19쪽 "5. Motor mount location … 78cm from front motor to the leading edge of center wing / 77cm from rear motor to the trailing edge of center wing", "(pay attention to the direction of the hole positions while drilling)".
- 사진(14~19쪽): 흰 역U자 안장 위에 모터가 있고, 붐 위 안장에 드릴질을 함. 붐 윗면을 길게 잘라낸 구멍 안에 ESC 2개가 있고, 수평계 앱을 띄운 휴대폰을 모터 위에 올렸는데 화면에 "-5°"가 보임.
- 고친 점: "나사에는 나사고정제"는 12장 착륙장치의 일반 주의("apply the screw glue when use the screws")이므로 "설명서 전반의 나사고정제 지시"로 고침. 사진 속 -5°는 화면에서 읽은 값이라 추정으로 표시함.
- 출처: https://muginuav.com/wp-content/uploads/2021/03/Mugin-4450-VTOL-brief-installation-manual-03262021.pdf

### 2. Mugin GV293 — 통과
- "Each boom is divided into two sections to simplify transport and packing." / "the VTOL motor mounting bases are integrated into the structure with a 5-degree offset angle."
- https://www.muginuav.com/product/mugin-2-pro/

### 3. ArduPilot 포럼 QuadPlane tips and hints — 통과
- "H frame mounting fore-aft (ie on the wings in line with wing chord) is the least drag" / "if the mount method allows ANY twist to occur, serious performance impacts can occur" / "Usually this requires 3-6 degrees of forward tilt" / prop to table 측정 / "Yaw problems appear as large separation between diagonal motor pairs"
- https://discuss.ardupilot.org/t/quadplane-tips-and-hints/52208

### 4. Arrow Air Spearhead — 수정 통과
- "A few degrees of misalignment can eliminate yaw authority in one or both directions." 모터 쌍을 "1–2° outward"(X 프레임이면 토크 방향) 기울이면 요 권한이 늘어남. 25 kg MTOW 기체는 3~5° 앞기울임. "vibration and loads of hover flight at full MTOW", 프롭 원판 위아래를 완전히 비워 둘 것. 프롭 끝 높이 차를 프롭 지름으로 나눈 값의 arcsin으로 각도를 구함.
- 고친 점: "인접한 같은 방향 회전 모터"는 원문에 없는 해석이라 삭제함.
- https://arrowair.com/spearhead/reference-guide/ardupilot-quadplane

### 5+6. Tarot TL25A3 — 수정 통과
- "6061T6 aluminium alloy", "Φ25mm", "4x M4x8mm", "4mm-thick motor base plate", "58g", 배선 슬롯, "universal X-cross pattern with M4 slots", 2쪽 클램프.
- 고친 점: "PLA ≈ 알루미늄의 1/20"은 탄성계수 비(PLA 약 3.5 GPa, 6061 약 69 GPa)일 때만 맞음. 인장강도 비는 약 1/5(약 50 MPa 대 약 275 MPa)임. 두 값 모두 일반 물성치로 본 추정임.
- https://www.flyingtech.co.uk/product/tarot-25mm-aluminium-motor-mount-tl25a3/

### 7. Tarot 25 mm 알루 모터마운트 (getfpv) — 수정 통과(약한 근거)
- WebFetch 결과는 403. 웹 검색 요약 2건에서 다음을 확인함: 카본 모터 어댑터판 52×45×2.0 mm 5.2 g, 금속 마운트 92.5×48×27 mm 36.0 g, 16/19/25/27 mm 삼각 구멍, 부속 "M3 x 10mm Cup Head … screw x 4". 그 밖에 카본 ESC 판(62×29.3×1.3)과 M2.5·M2 나사도 들어 있음.
- 고친 점: M3×10의 용도(칼라 조임인지, 판 고정인지)는 확인하지 못했으므로 "칼라를 조임"을 삭제함. 원문을 직접 확인하지 못했다고 명시함.
- https://www.getfpv.com/tarot-25mm-aluminum-motor-mount.html

### 8. RCDrone CNC 일체형 — 통과
- "carbon fiber tube clamp" + "motor mounting platform" 일체, "upgraded dual-screw fixing structure", 20/22/25/28/30 mm, 19~32 mm, CNC 알루미늄. 무게는 적혀 있지 않음.
- https://rcdrone.top/products/rcdrone-cnc-aluminum-motor-mount-20mm-22mm-25mm-28mm-30mm-for-agricultural-drone-carbon-fiber-tube-multirotor-uav-frame

### 9. Hobbywing X6 — 수정 통과
- "O.D of Carbon Fiber Tube φ30mm/φ28mm (*Tube Adapter will be Needed)", "Product Weight (ESC/Motor/Prop) 720g".
- 고친 점: X6-SE Ø25는 이 페이지에 없어서 삭제함. 어댑터 형상(얇은 링)도 근거가 없어 "튜브 어댑터"로만 씀.
- https://rcdrone.top/products/4pcs-original-hobbywing-x6-power-system-motor

### 10. Hobbywing X9 Plus — 통과
- "Arm tube outer diameter 40mm", "149.6 x 104 x 130.5mm", "Weight with cable and propeller 1760g", "CW and CCW parts are direction-specific".
- https://openelab.io/products/hobbywing-x9-plus-thrust-system

### 11+19. Volantex Ranger-Ex QuadPlane (PX4 문서) — 수정 통과
- "both 800mm square carbon tubes to a length of 570mm and 230mm", "With another motor mount plate and 4 M3x25mm screws clamp the motor on the end of the square carbon tube", "300x150x1.5mm carbon sheet", UHU POR(폼) / CA(카본끼리), ESC는 "tie wraps"로 붐에 묶음, 230 mm 관은 날개 폼 홈 1.5 cm 깊이.
- 분류: PX4 문서의 상용 기체 개조 기록이므로 "open-source design"으로 둠.
- https://docs.px4.io/main/en/frames_vtol/vtol_quadplane_volantex_ranger_ex_pixhawk.html

### 12. Skywalker X8 VTOL (evanp18) — 수정 통과
- 부품 목록에서 확인한 것: "Carbon Fibre Square Tube 15 X 15 X 500mm", "Aluminum Square Tube … 12.8x12.8x230mm", "Cut the Aluminum tubes into halves and use each piece to glue the carbon fiber tubes together", "Screw Socket Head Hex M4x45mm", "Hex locknuts M4", "drill new holes into the mount".
- 고친 점: 볼트가 붐을 관통한다는 문장은 원문에 없음. 45 mm 길이와 15 mm 각관을 근거로 관통 체결로 보이는 것은 **추정**임. 이음은 접착이므로 우리 규칙(무접착)과 맞지 않음.
- https://discuss.ardupilot.org/t/skywalker-x8-vtol-design/31064

### 13. Nimbus tricopter VTOL #1201 — 수정 통과
- GregCovey: 와셔가 "cancel a slight offset seen in the vectored yaw control". 주목적은 뒤 착륙다리 위치를 지키며 모터 위치를 옮기는 것.
- 고친 점: "와셔로 모터를 기울여 요 오프셋 상쇄"를 "와셔로 모터 위치를 옮기고, 부수적으로 틸트 요의 작은 오프셋을 상쇄"로 고침. 틸트 트라이콥터라서 고정 쿼드에 그대로 옮기기 어렵다는 점을 밝힘.
- https://discuss.ardupilot.org/t/nimbus-tricopter-vtol/31042/1201

### 14. 모터 열이 PLA 마운트를 연화 — 기각
- 글 내용: "VTX modules routinely reach 70–80°C". 800 mW VTX 옆의 PLA 안테나 마운트가 10분 안에 연화됨. PLA Tg 약 55~60 °C, PETG 약 80~85 °C. PETG가 "the minimum acceptable material"인 것은 야외용이나 발열 전자장치 근처 부품.
- 모터 권선 온도, 모터 열의 마운트 전도, 착륙 전 연화, endless-sphere 사례는 **이 URL에 없음**. 여러 출처를 섞어 놓고 출처를 하나만 단 상태임.
- 모터 발열이 PLA에 위험하다는 판단 자체는 그럴듯함(추정). 근거로 쓰려면 모터 쪽 출처를 새로 찾아야 함. Tg 값은 다른 항목에서 인용할 수 있음.
- https://blog.uavmodel.com/petg-vs-pla-for-drone-accessories-when-to-use-each-material/

### 15. ArduPilot 공식 QuadPlane Setup Tips — 통과
- "especially so for QuadPlanes", "A degree or two miss-alignment … can be significant in non-vectored yaw configurations", prop to table 측정, "X mixing scheme should be used such that any induced twist complements the desired yaw", "tilt all the motors inward toward the plane by 2-3 degrees, either by shimming or intentional design of the motor mounts", "usually requires 3-5 degrees of forward tilt".
- https://ardupilot.org/plane/docs/quadplane-tips.html

### 16. Flightory Stallion VTOL V2 — 수정 통과
- 재료표: BOOM L/R, MOTOR MOUNT FRONT/TAIL = PETG, WING 1~3 = LW-PLA, "up to 300°C … polycarbonate or others with carbon fiber additives". 테일 마운트: "Press the M3 threaded insert from one side and insert the M3 screw from the other side … tighten the mount on the tail boom to make it stiff and immobile". 앞 마운트: "M3 screw from the inside of the BOOM … nut from the outside … washer … about 15mm long". "firmly glue the Boom in place using CA glue … main spar will also pass through the Boom".
- 고친 점: 이 기체는 Emax 2807급 모터를 쓰는 틸트 트라이콥터(Q_FRAME_CLASS 7)임. 우리 MN501-S 18인치와 하중 규모가 크게 다르다는 점을 덧붙임.
- https://flightory.com/wp-content/uploads/2025/02/STALLION-MANUAL-VTOL-V2.pdf

### 17. UWARG 리어 모터마운트 클램프 — 통과
- "a 3mm aluminum sheet … at a 3 degree angle", CF 필라멘트 출력, "the motor mounts could slide horizontally down the ICARUS frame given enough pressure". 해결안: 아래쪽 M3 마찰 클램프, 위쪽 클램프, 3° 쐐기.
- https://uwarg-docs.atlassian.net/wiki/spaces/MEC/pages/2213904402/Rear+Motor+Mount+Clamp+Design+Report

### 18. Flightory Stork VTOL — 수정 통과
- "pressing the M3 threaded inserts", "secure the two motor mount components using M3×8 screws", "wrap the tube at the joint area with strong duct tape … more secure, snug fit", MOTOR MOUNT 1/2 VTOL = PC, "80%-100% GRID INFILL". 붐은 10×10 각관 500 mm. 붐 마운트는 에폭시 접착.
- 고친 점: Stork의 붐은 각관(10×10)이라 둥근 관과 회전 고정 조건이 다르다는 점을 덧붙임.
- https://flightory.com/wp-content/uploads/2026/04/STORK-USER-MANUAL-VTOL.pdf
