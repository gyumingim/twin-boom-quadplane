# 더 좋은 방법이 있나 — S24 폰 자세 제어 지연 추가 조사 종합 (2026-10-14)

- 종합 담당. 입력: `more_rt/` 조사 6건(`shell-priv`, `sensor-path`, `usb-path`, `os-interference`, `prior-art`, `phone-check`), 독립 검증 `more_rt/_verify.md`, `S24_READONLY_PROBE.md`.
- 기존 결과(`LATENCY_OPTIMIZE.md`, `LATENCY_KNOBS.md`, `ANDROID_*.md`, `PHONE_FC_*.md`, `S24_IMU_MEASURED.md`)에 이미 있는 것은 다시 제안하지 않았다.
- 검증에서 **기각**된 후보는 순위표에서 뺐다(4절에만 적음). **약화**된 후보는 표에 "약화"로 표시했다.
- 이번 조사에는 **새 측정이 하나도 없다.** 표의 "측정"은 기존 기록에서 온 값이고, 나머지 효과는 모두 **추정**이다.
- 문제 기호: (a) 40 ms 상류 멈춤, (b) adb 전용 설정을 PC 없이 쓰기, (c) 발열, (d) 폰↔STM32 USB 지연, (e) 운영체제 간섭.

---

## 1. 한 줄 결론

**아니다. 찾을 수 있는 것을 다 찾지는 못했다.** 웹·소스 조사는 넓게 했지만, 결정을 바꿀 사실 대부분은 폰에서 재야 알 수 있다. 그런데 폰 읽기 전용 점검조차 adb `unauthorized` 때문에 한 번도 돌지 않았다.

이번 조사로 확실해진 것과 아직 모르는 것은 다음과 같다.

- **새로 확실해진 것 (b)**: Fixed Performance(FPM)는 adb 세션에 묶이지 않는다. AOSP 소스를 보면 이 명령은 Power HAL에 모드를 한 번 넘기고 끝난다. 프레임워크가 스스로 바꾸는 모드는 `DISPLAY_INACTIVE`와 `DEVICE_IDLE` 둘뿐이다. 그러니 **"비행 직전 PC로 켜고 USB 뽑기"가 될 가능성이 높다.**
- **약해진 것 (a)**: 40 ms 원인 가설 두 개(timer slack 40 ms, SAR 센서)는 약해졌다. 무선을 켠 r01~r08 8분 동안 멈춤이 0건이었고, 무선 토글 전(15:4x)에도 35·44 ms가 나왔기 때문이다. 지금 말할 수 있는 것은 하나뿐이다. **멈춤은 특정 시간대에 몰려 나오고, 원인 변수는 아직 하나도 확정되지 않았다.**
- **남은 미지수**
  1. 화면이 꺼지면 삼성 Power HAL이 FPM을 푸는가 (비공개 HAL, 미확인)
  2. 40 ms 멈춤이 어느 단계에서 생기는가: AP 커널 softirq인지, 센서 허브 펌웨어인지, 삼성 HAL인지
  3. 실시간(FIFO) 스레드가 기본 uclamp 때문에 클럭을 최대로 끌어올리는가. 그렇다면 발열의 주원인이다.
  4. AAudio 스트림이 끊길 때 제어 루프가 얼마나 멈추는가
  5. 비행 조건 그대로(충전 없음, OTG 호스트, 화면·FPM 상태)일 때의 지연과 온도
  6. 폰 IMU 타임스탬프 자체의 지연. 지금 잰 0.45 ms는 "전달 지연"일 뿐이다.
  7. Shizuku와 adb tcpip가 USB 역할 전환(PC 장치 → OTG 호스트) 뒤에도 살아 있는가
- **구조 답**: (a)와 (d)를 함께 줄이는 가장 직접적인 답은 여전히 A1이다. 각속도 루프는 STM32가, 각도 루프는 폰이 맡는다. 다만 **새 방법이 아니라 CR-E3 이전의 결론과 같다.** CR-E3를 바꾸는 일이므로 `CHANGE_REQUESTS.md`를 거쳐 사용자가 정해야 한다.

---

## 2. 순위표

열 설명
- "될 가능성": 출처로 확인했는지, 추정인지
- "예상 효과": 측정값인지, 추정인지 표시함
- 루트·부트로더 해제가 필요한 것은 하나도 없다. 그런 것은 4절에 따로 모았다.

| # | 방법 | 문제 | 루트 | 될 가능성 | 예상 효과 | 비용·위험 | 다음 실험 |
|---|---|---|---|---|---|---|---|
| 0 | **폰 승인 → 읽기 전용 점검**(+ `sched_util_clamp_min_rt_default`, 스핀 중 cpu9 `scaling_cur_freq`) | 전부(진단) | 아니오 | 확인(읽기 명령만) | 판정 9개 이상이 한 번에 풀림(추정) | 없음. 폰에서 "USB 디버깅 허용"만 누르면 됨 | 실험 1 |
| 1 | **A1: 각속도 루프는 STM32, 각도 루프는 폰** | a, d | 아니오 | 높음(ArduPilot·PX4가 쓰는 구조. 이 기체에서 맞는지는 추정) | 42 ms 멈춤과 USB 왕복이 안쪽 루프에서 빠짐. 바깥 루프 지연으로만 남음(추정, SITL로 확인 필요) | **CR-E3를 일부 되돌림 → 사용자 결정.** STM32 펌웨어 일이 늘어남 | 실험 5 (SITL에서 바깥 루프에 42 ms 지연 주입) |
| 2 | **PC로 FPM 켜고 USB 뽑기** | b, (c) | 아니오 | 높음. AOSP 소스로 확인. 화면 끔 때 삼성 HAL이 푸는지는 미확인 | 측정(15 s 쌍, NDK+nice −10): p50/p99/최대 0.47/2.03/7.5 → 0.39/1.43/3.9 ms. **스핀·AAudio 조합에서는 미측정.** 40 ms 멈춤과는 무관(측정: FPM 끈 Java 회차에도 35·44 ms) | 재부팅하면 풀림. FPM은 "지속 가능한 동작점"이라 FIFO 클러스터 클럭을 오히려 낮출 수도 있음(추정) | 실험 2 |
| 3 | **화면 켬 + 검은 화면으로 비행**(화면 끔 대신) | a, e | 아니오 | 확인(성능 힌트 문서: "devices often ignore an app's processor affinity"). 지금까지 측정은 모두 화면 켬이었음 | 측정한 성능 조건이 비행 중에도 그대로 유지됨(추정). 화면을 끄면 어떻게 되는지는 미측정 | 화면 전력과 열이 조금 늘어남 | 실험 2 (화면 켬/끔 ABAB) |
| 4 | **AAudio 끊김 대비**: 감시 스레드가 콜백 정지를 감지하면 일반 스레드 스핀으로 넘기고, 다른 스레드에서 스트림을 다시 연 뒤 burst를 재확인 | e(안전) | 아니오 | 확인(공식 문서: EXCLUSIVE 스트림은 "더 끊기기 쉽고", 끊기면 data callback이 신호 없이 멈춤) | 끊김 때 루프 공백을 수 ms로 묶음(추정) | 코드가 복잡해짐. STM32 감시견 문턱을 이 전환 시간에 맞춰야 함 | 실험 3 |
| 5 | 삼성 자동 재시작 끄기 + 방해 금지(DND) + 진동·햅틱 끄기 | e | 아니오 | 확인(삼성 공식 조건, 표준 API) | 사고 방지. 지연 효과 없음. 진동이 IMU에 잡음을 넣는 것은 추정 | 없음. 착륙 뒤 DND 복구 | 실험 1 뒤 설정 확인 + 알람 1회 시험 |
| 6 | FGS `connectedDevice` + USB 재연결 대비 + **Advanced Protection·Auto Blocker의 USB 차단 확인** | d, e | 아니오 | API는 확인. 다시 꽂았을 때 권한 대화상자 없이 붙는지는 미확인 | 케이블이 순간 빠져도 재연결(추정) | 화면이 잠기면 대화상자를 누를 수 없음 | STM32(또는 아무 USB 장치)를 뽑았다 꽂기 10회 |
| 7 | 멈춤 위치 진단: VDIS DirectChannel 동시 수신 + 측정 직후 `logcat -d -b all` 대조 + 폰 내장 "시스템 추적" 앱(Perfetto) + `/proc/interrupts` | a(진단) | 아니오 | VDIS DirectChannel 지원은 측정으로 확인. 추적 앱에서 irq/softirq 범주를 고를 수 있는지는 미확인 | 원인 범위가 좁아짐. VDIS도 같이 멈추면 "SensorService가 원인이 아니다"까지만 알 수 있음 | 낮음 | 실험 4 |
| 8 | STM32 IMU를 USB(인터럽트 끝점 또는 bulk)로 받아 폰 센서와 같은 시계로 비교 | a(진단) | 아니오 | 공식 USB host API와 libusb fd 방식은 확인. 보드가 필요함 | **진단으로만 유지.** 원인이 AP 쪽(H1: CPU·softirq)인지 허브·HAL 쪽(H2~H4)인지 가를 수 있음. **해결책으로는 약화**: 안쪽 루프에 USB 왕복이 들어가고, USB도 함께 멈출 수 있음 | 보드 USB가 FS(12 Mb/s)뿐(Matek hwdef). 해결책으로 쓰면 CR-E3 변경 → 사용자 결정 | 보드나 아무 FS 개발 보드가 생기면, 30분 이상 |
| 9 | "진짜" 지연 재기: 움직임 → 타임스탬프 → 앱 | 측정 보정 | 아니오 | 방법은 확인. S7 논문에서 타임스탬프가 기준 IMU보다 평균 5.8 ms 늦었고, 콜백까지 합치면 12.2 ms | 제어 설계에 쓸 실제 지연값이 생김. S24 값은 미측정 | 기준 IMU(STM32 보드)가 있어야 정확함. 마이크 충격음으로 재는 법은 거침 | 보드가 생기면 함께 재기 |
| 10 | 발열 묶음: 충전 없이 재기, 스핀 코어를 X4(cpu9) 대신 A720으로, 스핀 중 클럭 기록 | c | 아니오 | affinity는 측정으로 확인. 효과는 추정 | 열 감소(추정). FIFO 기본 uclamp가 클럭을 최대로 올리고 있다면 코어 옮기기가 루트 없이 할 수 있는 거의 유일한 대책임 | 작은 코어에서는 p99가 나빠질 수 있음(추정) | 실험 2에 온도·클럭 기록을 넣고, 그 뒤 cpu7/8 회차 |
| 11 | 열 headroom 리스너(API 36) → STM32에 미리 경고 | c | 아니오 | API는 확인. 기기에서 플래그(`allow_thermal_thresholds_callback`)가 켜져 있는지는 미확인 | 스로틀 전에 착륙을 유도(추정) | 낮음 | 측정 앱에 등록하고 콜백이 오는지 확인 |
| 12 | `pm grant WRITE_SECURE_SETTINGS`·`DUMP`·`READ_LOGS`(PC로 한 번) | b, e | 아니오 | 확인(보호 수준에 `development` 포함). `READ_LOGS`는 60초 승인 만료가 있음 | 비행 전 설정과 착륙 후 복구를 앱이 자동으로 함 | 설정이 꼬일 수 있으므로 원래값 저장·복구 코드 필수 | 설정 하나 바꿨다 되돌리기 |
| 13 | Shizuku를 **USB로** 시작 → 뽑고 계속 쓰기 | b, e, (a 진단) | 아니오 | 근거는 S22U 사용자 보고 1건. OTG 전환 때 adbd가 재시작되는지 미확인(재시작되면 서버가 죽음) | 비행 중 shell 권한 명령을 쓸 수 있음(추정). **비행 필수 기능을 여기에 기대지 않음** | 재부팅마다 다시 시작해야 함 | 실험 2에서 FPM이 꼭 필요하다고 나올 때만: PC로 시작 → 뽑기 → OTG 꽂기 → 비행기 모드 → 30분 생존 |
| 14 | `adb tcpip` + 루프백 자기 연결 (약간 약화) | b | 아니오 | 근거는 S21·One UI 6.1 보고 1건. One UI 8에서는 미확인 | #13 보완(추정) | 지상에서 Wi-Fi를 켜면 5555 포트가 노출됨. 전환 순서에 주의 | #13과 함께 |
| 15 | Device Owner로 업데이트 동결(최대 90일, 이후 60일 간격) | e | 아니오(단 초기화 필요) | 확인(공식 문서). 보안 업데이트 예외는 "연기" 정책에 대한 말이고 동결 얘기가 아님 | 비행 시즌 중 OS 변화 차단. 지연 효과 없음 | 공장 초기화 필요 → 전용 폰으로 정할 때만. 보안 패치가 늦어짐 | 전용 폰으로 정한 뒤 |
| 16 | CPU headroom(API 36)·`getExclusiveCores()` 한 줄 확인 | e(진단) | 아니오 | API는 확인. 삼성 구현은 미확인. exclusive cores는 빈 배열일 가능성이 큼(추정) | 비행 중 OS 간섭을 감지(추정) | 없음 | 측정 앱에서 1초마다 로그 |
| 17 | FPM을 끈 상태에서 ADPF 다시 재기(기존 r05는 FPM 켬 상태였음) | b, c | 아니오 | 확인 | 미측정. FPM을 대신할 수 있을지 판정 | 낮음 | 실험 2의 FPM 끔 블록에 덧붙임 |
| 18 | USB 세부: 패킷 ≤ 63 B와 ZLP 규칙, FIFO 루프 안에서 libusb 비차단 입출력, 장치 쪽 LPM 끄기, fd 열어 두기, 인터럽트 끝점 대 bulk 비교 | d | 아니오 | API는 확인. 효과 크기는 근거 없음 | 미측정(추정) | 낮음 | 보드 도착 후 RTT 분포 측정(평균·p99·최대) |
| 19 | timer slack·SAR 가설 확인(`ps -T` 정책 열, 센서 목록) — **약화** | a(진단) | 아니오 | 확인 비용 0 | 기대 낮음. 측정과 어긋남 | 없음 | 실험 1에 포함 |
| 20 | WFE / `ALooper_pollOnce`로 스핀 대체 — **효과 약화** | c | 아니오 | EL1 트랩 없음 확인. EL2(하이퍼바이저)는 미확인 | 전력 이득이 작을 수 있음(추정). FIFO uclamp 때문에 클럭은 그대로 | p99가 나빠질 수 있음 | 실험 1의 uclamp 값을 본 뒤에만 |
| 21 | Galaxy Performance SDK(`TYPE_CPU_AWAKE`) — **약화** | b, c | 아니오 | 2020년판 1.0.0 그대로. 지원 안 되는 기기에서는 **아무 신호 없이 효과 없음** | 미측정. 반환값으로는 판정할 수 없음 | 낮음(시도는 쌈) | 하려면 클럭·지연으로 효과 확인 |
| 22 | Thermal Guardian(+2 °C) — **약화** | c | 아니오 | One UI 8 국내판에서 받을 수 있는지 미확인 | 작음(추정) | 낮음 | 보류 |
| 23 | Doze 강제 진입 — **약화** | e | 아니오 | 화면 켬에서 유지되는지 미확인 | 비행기 모드라 이득이 거의 없음(추정) | 낮음 | 보류 |
| 24 | 삼성 OTA 앱 끄기(`pm disable-user`) — **약화** | e | 아니오 | 출처는 구형 기기 보고뿐 | #15와 겹침 | 사용자 승인 필요(21개 목록 밖) | 보류 |
| 25 | Game Booster 우선 모드 — **약화** | e | 아니오 | GOS가 오히려 성능을 제한할 위험 | #5(DND)로 대신할 수 있음 | GOS 위험 | 보류 |
| 26 | `SensorManager.flush()` 반복 — **약화** | a | 아니오 | — | 허브 부하를 늘릴 위험 | 위험 | 보류 |

**보드 관련 메모 (방법은 아님)**
- Matek H743-WING V3는 판매처 한 곳에 "Discontinued (2026)"로 나온다. 근거가 그 한 곳뿐이다.
- 보드 문서끼리도 어긋난다. `MCU_STM32.md`는 TBS Lucid를 1순위로, `PHONE_STM32.md`·`DECISIONS.md`는 Matek을 권장한다. 보드를 다시 고를 때 USB(FS)·IMU·커넥터를 함께 본다.
- "보드 USB 직결이 기본"이라는 결론은 맞다(이미 `PHONE_STM32.md`에 있음). 다만 PX4의 "변환기 경로 20 ms" 근거는 약하다. 같은 글에서 변환기 없이 직결한 사용자도 11~16 ms였다.

---

## 3. 바로 해 볼 실험 (순서대로)

### 실험 1 — 읽기 전용 점검 (폰 승인 1번, 약 5분)
- **할 일**
  1. 폰 화면에서 "USB 디버깅 허용"을 누른다(가능하면 "이 컴퓨터에서 항상 허용").
  2. `S24_READONLY_PROBE.md`의 19개 명령을 돌린다.
  3. 다음 세 가지를 더한다.
     - `cat /proc/sys/kernel/sched_util_clamp_min_rt_default`
     - 스핀 회차 중 `cat /sys/devices/system/cpu/cpu9/cpufreq/scaling_cur_freq`
     - Advanced Protection·Auto Blocker 상태(설정 화면 확인 가능)
- **주의**: 스크립트는 `s24_imu_test/s24_readonly_probe.sh` 로 옮겼다 (2026-10-14, 메인 세션). adb 경로는 이전 PC 기준이니 바꿔서 쓴다.
- **성공 기준**
  - 19개 출력이 모두 파일로 남는다.
  - 다음 질문마다 "값" 또는 "권한 없음"이 기록된다: `/proc/interrupts`를 읽을 수 있는가, 센서·chub·wlan·usb IRQ가 어느 CPU에 있는가, uclamp RT 기본값, cpuset, `evtstrm`, 센서 목록(SAR·그립 센서 유무).
  - uclamp 값이 1024이면 "FIFO 스핀이 클럭을 최대로 올린다"가 사실로 바뀐다. 그러면 표의 #10을 #20보다 먼저 한다.

### 실험 2 — 비행 조건 그대로, 조건별 누적 30~60분, ABAB
- **조건**
  - 충전 없음: USB를 뽑는다. 측정 앱은 결과를 파일로 저장한다.
  - 무선은 모두 끈다.
  - 두 변수를 번갈아 둔다.
    - FPM: PC로 켠 뒤 뽑음 / 끔
    - 화면: 켬(검은 화면) / 끔
  - 한 블록은 10분이고, 순서는 ABAB로 섞는다.
  - FPM 끔 블록에서 ADPF 회차(#17)도 하나 잰다.
- **기록할 것**: p50/p99/p99.9/최대, 시간당 20 ms 넘는 멈춤 건수, AP·SKIN·BAT 온도(`thermalservice`), cpu9 클럭.
- **성공 기준**
  - 조건마다 누적 30분 이상(가능하면 60분)을 잰다. 멈춤 건수를 **"시간당 건수 + 95 % 신뢰구간"**으로 적는다.
    - 참고: 60분 동안 0건이면 포아송 95 % 상한은 약 3건/시간이다. 그래서 "없앴다"고 말하려면 60분 이상이 필요하다.
  - FPM을 켜고 뽑은 블록의 p99가 기존 FPM 켬 수준(약 1.5 ms 이하)을 유지하면, #2가 "측정됨"으로 바뀐다.
  - 화면 끔 블록에서 p99나 최대가 나빠지면 화면 켬 비행(#3)으로 정한다. 그대로면 화면 끔 비행도 허용한다.
  - 30분 동안 온도가 일정하게 수렴하고 열 상태(Thermal Status)가 0을 유지하면 (c)는 "현재 부하로는 문제 없음"으로 본다.

### 실험 3 — AAudio 끊김 시험 (안전)
- **할 일**: 제어 루프가 AAudio EXCLUSIVE 콜백에서 도는 중에 다음을 각 10회 한다.
  - USB OTG 장치 꽂기·뽑기
  - 알람 울리기
  - 다른 앱에서 소리 재생
- 콜백 공백 시간, error callback이 왔는지, 다시 연 뒤의 burst 크기를 기록한다.
- 그다음 #4의 폴백(감시 스레드 → 일반 스레드 스핀)을 넣고 다시 잰다.
- **성공 기준**
  - 30회 모두 끊김이 감지된다. 신호 없이 멈춘 채로 남는 경우가 0이어야 한다.
  - 폴백 전환 공백이 STM32 감시견 문턱보다 짧다. 문턱 값은 아직 정하지 않았으므로 **[확인 필요]**다. 일단 기존 최대 멈춤인 42 ms 이하를 목표로 둔다.

### 실험 4 — 멈춤 위치 진단 (무선 켬, 멈춤이 날 때까지)
- **할 일**
  - 측정 앱에 VDIS 자이로 DirectChannel 수신을 함께 넣는다.
  - 폰 "시스템 추적" 앱으로 Perfetto를 기록한다(sched, irq 범주를 고를 수 있으면 켬).
  - 측정이 끝나면 `logcat -d -b all -v monotonic`을 한 번에 덤프한다.
  - 멈춤이 시간대에 몰려 나오므로, 무선 켬 상태로 멈춤이 나올 때까지 30~60분 블록을 반복한다.
- **성공 기준**: 40 ms 멈춤을 1건 이상 잡고, 그 건에 대해 세 가지를 판정한다.
  1. VDIS도 같이 멈췄는가
  2. ±100 ms 안에 wlan·ril·CHUB·sensors HAL 로그가 있는가
  3. (추적 앱에서 가능하면) 그 시각 CHUB IRQ 스레드가 깨어났는가
- 이 셋으로 H1(AP softirq), H2(허브 펌웨어), H3(HAL), H4(SensorService) 가운데 적어도 둘을 지운다.

### 실험 5 — 구조 결정용 SITL (사용자 결정 전 자료)
- **할 일**: SITL에서 두 구조를 비교한다. 두 구조 모두 각도 루프(또는 자세 추정 입력)에 **42 ms 멈춤을 시간당 N회** 주입한다. N은 실험 2·4에서 나온 값을 쓴다.
  - A1: 각속도 루프 STM32, 각도 루프 폰
  - 현재 CR-E3: 각속도·각도 루프 모두 폰
- **성공 기준**: 멈춤이 있을 때 자세 오차와 모터 출력 포화를 두 구조끼리 비교한 표가 나온다.
- 이 결과를 `CHANGE_REQUESTS.md`에 올려 사용자가 A1, CR-E3 유지, 보드 IMU USB 수신 가운데 하나를 정하게 한다.
- `CHANGE_REQUESTS.md` 작성은 그 파일 담당이 한다.

---

## 4. 안 되는 것과 이유

| 방법 | 이유 | 분류 |
|---|---|---|
| 무선 디버깅으로 시작한 Shizuku를 비행 중에 쓰기 | Wi-Fi를 벗어나면 멈춘다(S22U·Pixel 6a 보고). 관리자는 "제조사 제한이라 우회 불가"라고 답했다. adb 네트워크 모드를 켜고 끄면 adbd가 재시작돼 adb로 띄운 프로세스가 모두 죽는다 | **기각**(지상 복구용으로만) |
| STM32가 USB 호스트, 폰이 액세서리(AOA) | STM32에 USB 호스트, AOA, ADB RSA를 모두 구현해야 한다. 폰이 충전돼 발열(c)도 나빠진다. 근거 출처(Tab5-ADB)는 403으로 열지 못했다 | **기각**(지금은) |
| Knox SDK / Knox Platform for Enterprise | 2025-03-27부터 라이선스 키를 승인된 기업 고객에게만 준다 | **사실상 불가** |
| CHRE 나노앱(센서 허브 안에서 직접 제어) | 제조사 서명 키가 필요하다 | **불가**(서명) |
| IRQ affinity 바꾸기, uclamp 올리기, `/dev/cpu_dma_latency`, governor 고정, 다른 프로세스의 cgroup·timer slack 바꾸기, USB `autosuspend_delay_ms`, xHCI IMOD | 커널·sysfs 쓰기 권한이 필요하다 | **[루트 필요]** — S24 국내판은 부트로더 해제가 사실상 불가 |
| 자기 스레드의 uclamp 내리기(발열 대책) | 비특권 프로세스에서는 막힐 가능성이 크다(추정) | 사실상 불가(추정) → 대신 #10(작은 코어로 옮기기) |
| `cmd thermalservice override-status`로 열 제한 무시 | 보호 장치를 끄는 일이라 하지 않는다 | 하지 않음(안전) |
| 동적 센서(HID/USB)로 외부 IMU를 센서 프레임워크에 넣기 | HAL 설정이 필요하므로 제조사 몫이다 | 불가 |
| 공개 SDK의 Android 15/16 "isolated cores" API | 공개 SDK·NDK에서 찾지 못했다 | 불가(미발견) |
| Sustained Performance, DirectChannel(가속도·자이로 고속) | 기존 측정에서 미지원이거나 효과가 없었다(`LATENCY_OPTIMIZE.md`) | 이미 확인 |

---

## 5. 출처 목록

### AOSP·커널 소스
- PowerManagerShellCommand.java: https://github.com/aosp-mirror/platform_frameworks_base/blob/main/services/core/java/com/android/server/power/PowerManagerShellCommand.java
- PowerManagerService.java: https://github.com/aosp-mirror/platform_frameworks_base/blob/main/services/core/java/com/android/server/power/PowerManagerService.java
- Shell 매니페스트: https://github.com/aosp-mirror/platform_frameworks_base/blob/main/packages/Shell/AndroidManifest.xml
- 코어 매니페스트(권한 보호 수준): https://github.com/aosp-mirror/platform_frameworks_base/blob/main/core/res/AndroidManifest.xml
- setGlobalSetting 허용 목록 커밋: https://android.googlesource.com/platform/frameworks/base/+/656fa7f%5E%21/
- task_profiles.json (TimerSlackHigh): https://android.googlesource.com/platform/system/core/+/refs/heads/main/libprocessgroup/profiles/task_profiles.json
- RT 스레드 timer slack(LKML): https://lkml.iu.edu/hypermail/linux/kernel/2408.1/05700.html
- S24(s5e9945) 커널 미러: https://github.com/AhmetTheDev0725/android_kernel_samsung_s5e9945
- SensorService 소스: https://android.googlesource.com/platform/frameworks/native/+/refs/heads/main/services/sensorservice/SensorDevice.cpp
- 동적 센서 README: https://android.googlesource.com/platform/hardware/libhardware/+/refs/heads/main/modules/sensors/dynamic_sensor/README.md
- libusb Android README: https://android.googlesource.com/platform/external/libusb/+/refs/heads/android14-release/android/README
- 커널 sysctl(`sched_util_clamp_min_rt_default`): https://docs.kernel.org/admin-guide/sysctl/kernel.html
- RT 스로틀: https://docs.kernel.org/scheduler/sched-rt-group.html
- system_health.cpp(CPU headroom): https://android.googlesource.com/platform/frameworks/base/+/android16-qpr1-release/native/android/system_health.cpp

### Android 공식 문서
- Fixed Performance Mode: https://developer.android.com/games/optimize/adpf/fixed-performance-mode
- 성능 힌트(affinity 무시 문구): https://source.android.com/docs/core/perf/performance-hint-api
- AAudio(끊김·EXCLUSIVE): https://developer.android.com/ndk/guides/audio/aaudio/aaudio
- USB 호스트: https://developer.android.com/develop/connectivity/usb/host
- FGS 타입: https://developer.android.com/develop/background-work/services/fgs/service-types
- 시스템 업데이트 정책·동결: https://developer.android.com/work/dpc/system-updates
- DND: https://developer.android.com/reference/android/app/NotificationManager#setInterruptionFilter(int)
- 열 headroom 리스너: https://developer.android.com/reference/android/os/PowerManager.OnThermalHeadroomChangedListener
- CPU headroom: https://developer.android.com/reference/android/os/CpuHeadroomParams
- 전용 코어: https://source.android.com/docs/core/power/performance , https://developer.android.com/reference/android/os/Process
- 기기 내 시스템 추적: https://developer.android.com/studio/profile/systrace/on-device
- logcat: https://developer.android.com/tools/logcat
- GameManager: https://developer.android.com/reference/android/app/GameManager

### 삼성
- 자동 재시작 조건: https://www.samsung.com/au/support/mobile-devices/what-to-do-if-your-samsung-phone-keeps-restarting/
- 자동 최적화: https://www.samsung.com/uk/support/mobile-devices/how-to-automatically-optimise-your-galaxy-device
- Auto Blocker: https://docs.samsungknox.com/admin/fundamentals/whitepaper/samsung-knox-mobile-security/system-security/samsung-auto-blocker/
- Knox 라이선스(KBA-1227): https://docs.samsungknox.com/dev/knox-sdk/kbas/kba-1227-license-keys-page-unavailable-from-the-knox-developer-portal
- Galaxy Performance SDK: https://developer.samsung.com/galaxy-performance/overview.html , https://developer.samsung.com/galaxy-performance/api-reference/com/samsung/sdk/sperf/CustomParams.html
- Perf Z가 One UI 7에서 사라짐(사용자 보고): https://eu.community.samsung.com/t5/mobile-apps-services/perf-z-is-gone-after-one-ui-7-on-s24u/td-p/12234384
- Thermal Guardian: https://www.sammobile.com/news/new-galaxy-labs-update-lets-you-tweak-phone-cpu-cooling/
- GOS 제한: https://www.androidauthority.com/samsung-gos-throttling-apps-3125885/

### Shizuku·커뮤니티·논문
- Shizuku 안내: https://shizuku.rikka.app/guide/setup/
- Shizuku #225(USB 시작 유지, 무선 시작 중단): https://github.com/RikkaApps/Shizuku/discussions/225
- Shizuku #311(adbd 재시작): https://github.com/RikkaApps/Shizuku/issues/311
- Shizuku #864(tcpip 뒤 오프라인 동작): https://github.com/RikkaApps/Shizuku/issues/864
- Shizuku 릴리스(Android 16 QPR1): https://github.com/RikkaApps/Shizuku/releases
- Android 16 Advanced Protection USB 보호: https://www.androidauthority.com/android-16-usb-data-advanced-protection-3548018
- DroidDrone(화면 꺼짐 = 페일세이프): https://github.com/IvanSchulz/DroidDrone
- 센서 타임스탬프 지연(S7, 5.8 ms / 12.2 ms): https://arxiv.org/html/1611.08520
- Teensy↔Android USB RTT: https://forum.pjrc.com/threads/low-usb-connection-latency-on-teensy-3-5.46702/
- PX4 uXRCE-DDS RTT(변환기 대 직결): https://discuss.px4.io/t/uxrce-dds-client-filled-up-to-93-1/35177
- Matek H743 hwdef(USB FS): https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_HAL_ChibiOS/hwdef/MatekH743/hwdef.dat
- Exynos 2400 코어 구성: https://www.androidauthority.com/samsung-exynos-2400-explained-3354040/

### 이번에 열지 못한 출처 (이것들에만 기댄 주장은 "미확인")
- FTDI 지식베이스(403), Hackster Tab5-ADB(403).
- 시간 관계로 열지 않음: Bremen·Univalle 논문, arXiv 2110.06363, Galaxy Labs One UI 8 지원 기록, OTA 앱 끄기 관련 삼성 커뮤니티 글, LKML 1806 USB 글, Perfetto SELinux 커밋, PX4 EKF2 문서, Doze 문서, `cmd thermalservice` 소스.
- 세부 판정 근거: `more_rt/_verify.md` 1~8절.
