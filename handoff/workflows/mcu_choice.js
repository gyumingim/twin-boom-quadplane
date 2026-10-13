export const meta = {
  name: 'mcu-choice-esp32-vs-stm32',
  description: 'Research and decide ESP32 vs STM32 as the real-time controller paired with a smartphone for the VTOL quadplane',
  phases: [{ title: 'Research' }, { title: 'Decide' }, { title: 'Challenge' }, { title: 'Final' }],
}
const R = 'C:\\Users\\a3162\\Desktop\\비행기'
const OUT = R + '\\design\\research\\avionics'
const COMMON = `프로젝트 ${R} (CLAUDE.md: 조사 담당은 출처 URL 필수, design/research/<주제>/ 에 새 파일만 쓴다, 다른 파일 수정 금지 — 지금 다른 작업이 design/cad 를 고치는 중이니 읽기만). 기체: 2.05 m 트윈붐 VTOL 쿼드플레인, 9.25 kg, 6S, 리프트 모터 4 (T-MOTOR MN501-S, ESC — DShot/PWM 400 Hz), 푸셔 1, 조종면 서보 6 (보조익 2, 승강타 2, 방향타 2) → 실시간 출력 11개. 사용자 결정: 기성 FC 대신 **스마트폰 (Galaxy S24) + 실시간 마이크로컨트롤러 (RTOS)** 조합. 지금 질문: 그 마이크로컨트롤러를 **ESP32 계열** 로 할지 **STM32 계열** 로 할지. 이전 조사: ${OUT}\\PHONE_STM32.md (Matek H743-WING V3 권장, 폰은 항법·임무·LTE, 자세 안정·혼합·출력·실패 대응은 MCU). 한국어. 모든 주장에 출처 URL, 측정 안 된 값은 추정 표시.`
const CRIT = `평가 기준: (1) 실시간성·지터 (자세 루프 400 Hz~1 kHz, 인터럽트 지연, FreeRTOS 위 Wi-Fi/BLE 스택이 주는 지터) (2) 출력: PWM/DShot 11채널 이상, 하드웨어 타이머·DMA, 양방향 DShot·RPM 텔레메트리 (3) 센서·보드 생태계: IMU·기압계·전원·BEC·커넥터가 붙은 비행용 보드가 사서 바로 쓸 수 있는지 (4) 펌웨어 생태계: ArduPilot / PX4 / INAV / Betaflight / 자작 FreeRTOS — VTOL 쿼드플레인 지원, 공식 지원 여부, 성숙도 (5) 폰 연결: USB OTG (CDC/MAVLink), UART, BLE/Wi-Fi 지연·끊김, 폰이 멈췄을 때 MCU 단독 비행 (6) 안전·실패 대응: 독립 워치독, RC 직접 입력 (ELRS/CRSF), 페일세이프 (7) 개발 편의: 툴체인, 디버거 (SWD/JTAG), 시뮬레이션 (SITL/HIL), 자료량 (8) 무게·크기·전력·가격·구하기 (한국) (9) 미래 확장 (카메라, 계산량, 듀얼 IMU).`

phase('Research')
const [stm, esp, arch] = await parallel([
  () => agent(`${COMMON}\n\n담당: STM32 쪽. 후보 — STM32H743/H723 (비행용 보드: Matek H743-WING V3, Holybro Kakute H7, Pixhawk 6C/6X(FMUv6, STM32H7), CUAV 등; 개발 보드: Nucleo-H743, WeAct), STM32F405/F722 (값싼 보드). ${CRIT} 각 기준에 사실과 출처. 특히 ArduPilot·PX4 의 QuadPlane 지원과 '폰을 동반 컴퓨터로' 붙이는 표준 방법 (MAVLink over USB/UART, MAVSDK/DroneKit Android, QGroundControl Android). 결과 ${OUT}\\MCU_STM32.md. 마지막 답: 기준별 요약 표 + 추천 보드.`, { label: 'research:stm32', phase: 'Research' }),
  () => agent(`${COMMON}\n\n담당: ESP32 쪽. 후보 — ESP32-S3, ESP32 (원조), ESP32-C3/C6, ESP32-P4 (고성능, 무선 없음), ESP32-H2. ${CRIT} 각 기준에 사실과 출처. 특히: ESP32 로 날리는 비행 제어 펌웨어 (ESP-Drone (Espressif), ArduPilot ESP32 포트 상태, INAV/Betaflight ESP32 지원 여부, ESP-FC, dRehmFlight 등), RMT·MCPWM·LEDC 로 DShot/PWM 11채널 가능성, 듀얼 코어에서 Wi-Fi 지터 분리, 비행용 완제품 보드 (IMU·전원 붙은 것) 존재 여부, 실사용 사례·실패 사례 (레딧·깃허브·포럼). 결과 ${OUT}\\MCU_ESP32.md. 마지막 답: 기준별 요약 표 + 쓸 만한 구성.`, { label: 'research:esp32', phase: 'Research' }),
  () => agent(`${COMMON}\n\n담당: 구조 사례. '스마트폰 + 마이크로컨트롤러' 로 드론·고정익·VTOL 을 날린 실제 사례 (연구 논문, 깃허브, 레딧, 대학 프로젝트, 상용 — 예: Android 기반 오토파일럿, 폰을 동반 컴퓨터로 쓰는 ArduPilot/PX4, FlytOS, DJI 폰 앱 구조) 를 찾아: 어떤 MCU 를 썼는지, 역할 나누기 (폰 vs MCU), 연결 방식, 지연, 실패 경험, 교훈. 하이브리드 (STM32 비행 + ESP32 무선 다리) 구성 사례도. 결과 ${OUT}\\PHONE_MCU_CASES.md. 마지막 답: 사례 표 + 교훈 5줄.`, { label: 'research:cases', phase: 'Research' }),
])

phase('Decide')
const dec = await agent(`${COMMON}\n\n담당: 결정안 작성. 조사:\n[STM32]\n${stm}\n[ESP32]\n${esp}\n[사례]\n${arch}\n\n${CRIT}\n할 일: 선택지 3~4개 (A: STM32H7 비행 보드 + 기성 펌웨어 (ArduPilot) + 폰 동반 컴퓨터, B: STM32H7 보드 + 자작 FreeRTOS 펌웨어, C: ESP32-S3 + 자작/ESP-Drone, D: 하이브리드 STM32 비행 + ESP32 무선·텔레메트리 다리 — 필요하면 수정) 를 기준별 점수 (1~5, 근거) 로 비교하고 추천 1개와 이유, 그 추천에서 폰이 하는 일 / MCU 가 하는 일 / 연결 / 실패 대응 / 구매 목록 (부품·가격·구매처 한국) / 개발 순서 (지상 시험 → HIL/SITL → 호버 → 천이) 를 쓴다. 이 기체 CAD 에 미치는 영향 (보드 크기·무게·장비 칸 — 지금 칸은 Matek H743-WING 54×36×13, 30 g 기준). 결과 ${OUT}\\MCU_DECISION.md.\n마지막 답: 추천 + 비교표 요약.`, { label: 'decide', phase: 'Decide' })

phase('Challenge')
const ch = await agent(`${COMMON}\n\n담당: 반박 검토 (파일 고치지 말고 ${OUT}\\MCU_DECISION_review.md 만 쓴다). ${OUT}\\MCU_DECISION.md 의 추천을 뒤집으려는 자세로: 사실 오류 (출처 직접 확인), 빠진 선택지, ESP32 쪽을 불공정하게 낮게/높게 본 곳, 9.25 kg VTOL 안전 관점의 위험, 사용자 의도 ('FC 말고 스마트폰' — 기성 FC 펌웨어를 쓰는 안이 사용자 의도와 맞는지/어떻게 설명해야 하는지), 비용·난이도 현실성. 마지막 답: 지적 목록 + 추천이 바뀌어야 하는지 판정.`, { label: 'challenge', phase: 'Challenge' })

phase('Final')
const fin = await agent(`${COMMON}\n\n담당: 결정안 최종본. 반박 검토 (${OUT}\\MCU_DECISION_review.md) 의 근거 확인된 지적을 ${OUT}\\MCU_DECISION.md 에 반영 (반영 안 한 것은 부록에 이유). 맨 앞에 사용자용 1쪽 요약: 결론 (ESP32 vs STM32 한 줄), 왜, 추천 구성 (보드·펌웨어·폰 역할), 대안이 맞는 경우, 정해야 할 것. 검토:\n${ch}\n마지막 답: 1쪽 요약 그대로.`, { label: 'final', phase: 'Final' })
return { stm, esp, arch, dec, ch, fin }
