export const meta = {
  name: 's24-debloat-ab',
  description: 'Interleaved A/B latency measurement on S24: 21 Samsung apps disabled vs enabled, then independent review',
  phases: [{ title: 'Measure' }, { title: 'Review' }],
}
const ADB = 'C:\\Users\\a3162\\AppData\\Local\\Temp\\claude\\c--Users-a3162-Desktop----\\27548596-eef5-4a58-bd39-e92ba44d822c\\scratchpad\\android\\platform-tools\\adb.exe'
const AV = 'C:\\Users\\a3162\\Desktop\\비행기\\design\\research\\avionics'
const CTX = `상황: Galaxy S24 (SM-S921N, Exynos 2400, 루트 없음) 가 USB 로 PC 에 연결, USB 디버깅 허용됨. adb = ${ADB} (Git Bash 에서 실행).
측정 앱 com.quadplane.imurate 는 이미 설치됨. 소스·실행 스크립트: ${AV}\\s24_imu_test\\ (run1.sh, src/, jni/imunative.c). 앞선 실험 결과·방법: ${AV}\\LATENCY_OPTIMIZE.md, 검토: ${AV}\\LATENCY_OPTIMIZE_review.md, 원본: ${AV}\\latency_runs\\ (r12/r13 이 '최선 조합' = AAudio FIFO 콜백 + 1.5 ms 스핀 + cpu9 + nice -10 + Fixed Performance, dual+canary 진단).
사용자가 승인해 21개 삼성 앱을 pm disable-user --user 0 으로 껐다. 목록: ${AV}\\DEBLOAT_LOG.md.`

phase('Measure')
const meas = await agent(`${CTX}

할 일: '앱 끄기' 가 센서 전달 지연(p50/p99/p99.9/최대, 5 ms 초과 튐 수, 판정 상류/앱)에 효과가 있는지 교란 없이 재라.
설계 (검토에서 지적된 교란 피하기):
- 조건 OFF = 21개 꺼짐, ON = 21개 켜짐 (pm enable 로 켜고 pm disable-user --user 0 로 다시 끔. 목록은 DEBLOAT_LOG.md 그대로).
- 순서는 번갈아, 대칭: OFF, ON, ON, OFF, OFF, ON, ON, OFF (8회, 각 180 s). 시간이 너무 오래 걸리면 6회(OFF,ON,ON,OFF,OFF,ON)로 줄이고 그렇게 적어라.
- 무선(Wi-Fi/BT/모바일/위치)은 지금 상태(켜짐) 그대로 둔다 — 비행 조건에 가깝고, 무선 토글 교란을 없애기 위해. 비행기 모드 건드리지 마라.
- 조건을 바꾼 뒤 매번 90 s 기다리고(재연결·앱 기동 과도기 제외), 시작 전 dumpsys thermalservice 의 SKIN 온도를 기록하고 35.5 °C 넘으면 내려갈 때까지 기다려라. 각 회차 끝 온도도 기록.
- 설정은 r12 와 같은 최선 조합 (run1.sh 와 r12 파일 머리에 적힌 인텐트 옵션을 그대로), 화면 켬, 폰은 가만히. Fixed Performance 는 실험 시작 때 켜고(rc 기록) 끝나면 반드시 끈다.
- 회차마다 결과 txt 를 ${AV}\\latency_runs\\d01_off.txt ... 처럼 저장 (조건·시작/끝 시각을 시작 전에 기록 — 끝난 시각만 찍는 실수 금지, 온도 포함). 원시 csv 가 있으면 튐 구간만 발췌 저장.
- 튐 집계는 '10 ms 안에 붙은 묶음은 한 사건'으로 묶은 사건 수도 함께 내라 (검토 지적).
- 끝나면 최종 상태: 21개 앱 모두 꺼짐(disabled-user) 확인(pm list packages -d 로), Fixed Performance 끔, 측정 앱 강제 종료.
- 조건별 평균·범위 표와, 차이가 회차 간 흔들림(앞 실험 p50 0.35~0.72)보다 큰지 판단. 측정한 것과 추정을 구분.
결과를 ${AV}\\DEBLOAT_AB.md 에 한국어로 쓰고 (표, 방법, 결론, 한계), 경로와 짧은 요약을 돌려줘라. 다른 파일(REQUIREMENTS, CAD 등)은 건드리지 마라. 폰 설정은 위에 적은 것 외에 바꾸지 마라.`, { label: 'measure:debloat-ab', phase: 'Measure' })

phase('Review')
const rev = await agent(`${CTX}

독립 검토자다. 파일을 고치지 말고 판정만 하라 (검토 결과만 ${AV}\\DEBLOAT_AB_review.md 에 새로 쓴다).
측정 담당 보고: ${meas}
확인할 것: (1) ${AV}\\DEBLOAT_AB.md 의 표 숫자가 latency_runs\\d*.txt 원본과 맞는지 하나씩 대조. (2) 순서·온도·과도기 교란이 남았는지 (시작 시각 기록 방식, 온도 차이). (3) 결론이 근거보다 세게 말하지 않는지 — 차이가 회차 간 흔들림 안이면 '효과 없음/구분 불가'여야 함. (4) 폰 최종 상태를 adb 로 읽어서 확인: pm list packages -d 에 21개 모두 있는지, 비행기 모드 0, wifi_on, bluetooth_on, location_mode 가 _original_settings.txt 와 같은지 (읽기만). 
판정(통과/조건부/불통과)과 고칠 목록을 돌려줘라.`, { label: 'review:debloat-ab', phase: 'Review' })

return { meas, rev }