export const meta = {
  name: 's24-thermal-soak',
  description: 'After the debloat A/B finishes: 30-min flight-like thermal soak on S24 (temperature + latency over time), then independent review',
  phases: [{ title: 'Soak' }, { title: 'Review' }],
}
const ADB = 'C:\\Users\\a3162\\AppData\\Local\\Temp\\claude\\c--Users-a3162-Desktop----\\27548596-eef5-4a58-bd39-e92ba44d822c\\scratchpad\\android\\platform-tools\\adb.exe'
const AV = 'C:\\Users\\a3162\\Desktop\\비행기\\design\\research\\avionics'
const ABLOG = 'C:\\Users\\a3162\\AppData\\Local\\Temp\\claude\\c--Users-a3162-Desktop----\\27548596-eef5-4a58-bd39-e92ba44d822c\\scratchpad\\debloat_ab\\ab.log'
const CTX = `상황: Galaxy S24 (SM-S921N, Exynos 2400, 루트 없음) USB 연결, 디버깅 허용. adb = ${ADB} (Git Bash).
측정 앱 com.quadplane.imurate 설치됨. 소스·실행 스크립트 ${AV}\\s24_imu_test\\ (run1.sh, src/, jni/imunative.c). 이전 결과: ${AV}\\LATENCY_OPTIMIZE.md (+_review), 원본 ${AV}\\latency_runs\\. 21개 삼성 앱은 꺼진 상태로 유지해야 함 (${AV}\\DEBLOAT_LOG.md). 원래 폰 설정: ${AV}\\latency_runs\\_original_settings.txt.
목적: 비행기 동체 안 폰이 비행시간(30~50분) 동안 과열·성능제한 없이 버티는지, 그때 센서 지연이 어떻게 변하는지 — 비행과 비슷한 조건에서 측정.`

phase('Soak')
const soak = await agent(`${CTX}

0. 먼저 기다려라: 다른 워크플로가 같은 폰으로 A/B 측정 중이다. ${ABLOG} 에 8회(또는 줄였다면 마지막 회차) 완료와 끝 표시가 찍히고, 그 다음 ${AV}\\DEBLOAT_AB_review.md 파일이 생길 때까지 폰을 건드리지 마라 (읽기 전용 adb 도 피하라). 확인 간격 60 s, 최대 3 시간. 그 뒤 폰 SKIN 온도가 34.5 °C 아래로 내려갈 때까지 기다린다(최대 40분, 못 내려가면 시작 온도를 기록하고 진행).
1. 조건 (비행과 비슷하게):
 - Fixed Performance **끔** (비행 때 못 쓰므로). 만약 켜져 있을 수 있으니 set-fixed-performance-mode-enabled false 실행하고 rc 기록.
 - 무선(Wi-Fi/BT/모바일/위치) 켜진 그대로. 비행기 모드 건드리지 마라.
 - 앱 설정: r12 의 조합에서 Fixed Performance 만 뺀 것 (AAudio FIFO 콜백 + 1.5 ms 스핀 + cpu9 + nice -10, dual/canary 진단 포함) — 비행 앱이 실제로 쓸 방식.
 - 화면: 끄기를 시도한다 (앱 시작 후 input keyevent 26 또는 KEYCODE_SLEEP). 화면 끈 뒤에도 센서 이벤트가 500 Hz 로 계속 오는지 첫 1분 결과로 확인. 안 되면 화면 켬 + 최소 밝기로 하고 원래 밝기(settings get system screen_brightness / screen_brightness_mode)를 기록했다가 끝에 되돌린다. 어느 쪽이었는지 결과에 적는다.
 - 폰은 책상 위, 케이스·선풍기 상태는 사용자가 정한 그대로 (바꾸지 말고, 알 수 없으면 '모름'으로 적음).
2. 총 30분 연속 부하. 앱 버퍼가 30분을 못 담으면 5분 회차 6개를 쉬는 시간 없이(다음 회차 즉시 시작, 틈 최소화) 이어 붙여라. 파일 ${AV}\\latency_runs\\s01_soak.txt ... (회차별, 시작 시각을 시작 전에 기록).
3. 동시에 30 s 마다 dumpsys thermalservice 의 SKIN, AP, BAT 등 모든 온도 + mStatus(성능제한 단계), 배터리 온도(dumpsys battery temperature), 가능하면 CPU 최대 주파수(/sys/devices/system/cpu/cpu9/cpufreq/scaling_cur_freq, scaling_max_freq — 읽힐 때만) 를 ${AV}\\latency_runs\\soak_thermal.csv 에 기록. adb 호출 자체가 지연에 영향을 주므로 30 s 간격보다 자주 하지 마라.
4. 분석: 시간에 따른 온도 곡선, 상승률(°C/분), 포화 경향(마지막 10분 기울기), 성능제한 단계 진입 시각, 회차별 p50/p99/p99.9/최대/튐 사건 수(10 ms 안 묶음은 한 사건)가 시간·온도에 따라 변하는지. 그 추세로 45 °C(SKIN) 까지 시간 외삽 — 외삽은 '추정' 으로 표시. 여름(외기 30~35 °C, 닫힌 동체, 햇빛) 조건은 측정이 아니므로 추정이라고 명시하고, 필요한 환기 대책을 근거와 함께 제안.
5. 끝: Fixed Performance 끔, 화면 밝기/모드 원복, 측정 앱 강제 종료, 21개 앱 꺼짐 상태 유지 확인(pm list packages -d), 비행기모드·wifi·bt·location 원래값 확인.
결과를 ${AV}\\THERMAL_SOAK.md 에 한국어로 (조건, 표, 온도 곡선 요약, 결론: '이 조건에서 몇 분 버티나', 한계). 경로와 짧은 요약을 돌려줘라. 다른 파일은 건드리지 마라.`, { label: 'measure:thermal-soak', phase: 'Soak' })

phase('Review')
const rev = await agent(`${CTX}

독립 검토자. 파일을 고치지 말고 ${AV}\\THERMAL_SOAK_review.md 에만 판정을 쓴다.
측정 담당 보고: ${soak}
확인: (1) THERMAL_SOAK.md 숫자를 latency_runs\\s*_soak.txt, soak_thermal.csv 원본과 대조. (2) 조건이 정말 비행 비슷했는지(Fixed Performance 끔 기록, 화면 상태, 회차 사이 틈). (3) 외삽·여름 추정이 측정처럼 쓰이지 않았는지, 결론이 근거보다 세지 않은지. (4) adb 로 읽기만 해서 최종 상태 확인 (21개 꺼짐, 비행기모드 0, wifi/bt/location 원래값, 밝기). 판정(통과/조건부/불통과)과 고칠 목록을 돌려줘라.`, { label: 'review:thermal-soak', phase: 'Review' })

return { soak, rev }