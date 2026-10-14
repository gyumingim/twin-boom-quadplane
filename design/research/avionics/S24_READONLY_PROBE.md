# S24 읽기 전용 점검 (2026-10-14 10:19~10:21)

- 기기: SM-S921N (e1sksx), 보드 `s5e9945`(Exynos 2400), Android 16 (SDK 36), One UI 8.0, 보안 패치 2026-04-05, 루트 없음.
- 연결: `R3CX80568LE device product:e1sksx model:SM_S921N device:e1s transport_id:2` (adb 승인됨).
- 사용한 명령: `getprop`, `dumpsys sensorservice/thermalservice/usb/contexthub/deviceidle`, `cmd power help`, `cmd game help`,
  `cmd device_config list`, `cat /proc/interrupts`, `cat /proc/uptime`, `/dev/cpuset/*/cpus`, `/sys/devices/system/cpu/cpu*/cpufreq/*`,
  `pm list features`, `pm list packages`, `settings get global adb_wifi_enabled`. 설정 변경·앱 실행은 하지 않았다.
- 원문 전체는 scratchpad `probe/` 폴더(세션 임시)에 있다. 아래는 발췌다.
- **주의(부작용 발견)**: `dumpsys sensorservice`를 실행한 그 순간(10:19:56)에 삼성 `MotionRecognitionSensorChecker$SensorStuck*`가
  가속도·자이로를 2 ms(500 Hz), 기압계를 80 ms로 새로 등록했다. 즉 이 dumpsys는 "읽기 전용"이지만 센서 허브에 부하를 건다.
  측정 회차 도중에는 `dumpsys sensorservice`를 돌리면 안 된다(아래 4절).

---

## 1. getprop

```
[aaudio.hw_burst_min_usec]: [2000]
[aaudio.mmap_exclusive_policy]: [2]
[aaudio.mmap_policy]: [2]
[ro.build.version.release]: [16]
[ro.build.version.sdk]: [36]
[ro.build.version.oneui]: [80000]
[ro.build.version.incremental]: [S921NKSSECZCH]
[ro.build.version.security_patch]: [2026-04-05]
[ro.build.version.base_os]: [samsung/e1sksx/e1s:16/BP2A.250605.031.A3/S921NKSU9CYI5:user/release-keys]
[ro.hardware]: [s5e9945]
[ro.hardware.egl]: [samsung]
[ro.hardware.vulkan]: [samsung]
[ro.hardware.keystore]: [mdfpp]
[ro.product.board]: [s5e9945]
[ro.product.model]: [SM-S921N]
[ro.product.name]: [e1sksx]
[ro.product.device]: [e1s]
[ro.product.first_api_level]: [34]
[ro.product.cpu.abi]: [arm64-v8a]
[ro.product.cpu.pagesize.max]: [16384]
```
- `ro.vendor.*sensor*`, `persist.*sensor*`: **해당 키 없음**. 센서·허브 관련으로 보이는 키는 `[sys.sensordebug_enable]: [true]` 하나뿐.
- `chub`/`contexthub` 이름의 속성 없음.
- AAudio: MMAP 정책 2(AUTO), EXCLUSIVE 정책 2, 최소 burst 2000 µs → 이전 측정(burst 96 frame = 2 ms, MMAP EXCLUSIVE)과 일치.

## 2. dumpsys sensorservice

### 2.1 센서 목록 (비행 제어와 관련 있는 것)
```
0x00000001) LSM6DSVTR Accelerometer   | STM | type: android.sensor.accelerometer(1) | flags: 0x00000000
	continuous | minRate=6.25Hz | maxRate=500.00Hz | FIFO (max,reserved) = (3000, 3000) events | non-wakeUp |
0x00000004) LSM6DSVTR Gyroscope       | STM | type: android.sensor.gyroscope(4) | flags: 0x00000000
	continuous | minRate=6.25Hz | maxRate=500.00Hz | no batching | non-wakeUp |
0x00000010) LSM6DSVTR Gyroscope Uncalibrated | STM | type: android.sensor.gyroscope_uncalibrated(16)
	continuous | minRate=6.25Hz | maxRate=500.00Hz | no batching | non-wakeUp |
0x0000002b) LSM6DSVTR Accelerometer Uncalibrated | STM | type: android.sensor.accelerometer_uncalibrated(35)
	continuous | minRate=6.25Hz | maxRate=500.00Hz | FIFO (max,reserved) = (3000, 3000) events | non-wakeUp |
0x00000002) AK09918C Magnetometer | Asahi Kasei | continuous | minRate=3.12Hz | maxRate=125.00Hz | no batching | non-wakeUp |
0x0000000e) AK09918C Magnetometer Uncalibrated | continuous | maxRate=125.00Hz | FIFO (600, 600) events | non-wakeUp |
0x00000006) LPS22DFTR Barometer | STM | continuous | minRate=0.78Hz | maxRate=12.50Hz | FIFO (max,reserved) = (300, 300) events | non-wakeUp |
0x0000000b) Samsung Rotation Vector      | continuous | maxRate=100.00Hz | no batching | non-wakeUp |
0x0000000f) Samsung Game Rotation Vector | continuous | maxRate=100.00Hz | no batching | non-wakeUp |
0x00000026) VDIS Gyroscope        | com.samsung.sensor.vdis_gyro(65607) | perm: com.samsung.permission.SSENSOR | flags: 0x00000786
	special-trigger | minRate=125.00Hz | maxRate=125.00Hz | no batching | non-wakeUp |
	highest rate level = 7, support shared mem: ashmem,
0x00000032) SuperSteady Gyroscope | com.samsung.sensor.super_steady_gyro(65646) | perm: com.samsung.permission.SSENSOR | flags: 0x00000786
	special-trigger | 125.00Hz | no batching | non-wakeUp |
	highest rate level = 7, support shared mem: ashmem,
0x73677276) Gravity Sensor / 0x736c696e) Linear Acceleration / 0x79707232) Orientation | Samsung Electronics | maxRate=100.00Hz (소프트웨어 융합)
```
- 전체 h/w 센서 38개. IMU = **STM LSM6DSVTR**, 지자기 = AK09918C, 기압 = LPS22DFTR.
- 가속도·자이로 최대 **500 Hz**. 둘 다 **non-wakeUp**. wake-up 버전 가속도·자이로는 목록에 없다.
- FIFO: 가속도 3000 이벤트(500 Hz 기준 6 s), 자이로는 "no batching"(그러나 같은 칩이라 허브 안에서는 묶일 수 있음, 추정).
- **LIMITED_AXES 센서(가속도/자이로 limited axes, type 38~41)**: 목록에 **없음**.
- **Direct channel(공유 메모리 직접 채널)**: 일반 가속도·자이로에는 없음. 삼성 전용 VDIS/SuperSteady 자이로(125 Hz, `com.samsung.permission.SSENSOR` 필요)만 `support shared mem: ashmem`, rate level 7. 일반 앱은 권한이 없어 못 쓴다(추정 — 서명 권한으로 보임).
- **Dynamic sensor**: 목록에 dynamic 센서 항목 없음. `device_config`에 `sensors/...dynamic_sensor_hal_reconnect_handling=true` 플래그만 있다(3절).
- `pm list features`: `android.hardware.sensor.hifi_sensors` 있음, `com.sec.feature.sensorhub=29`.

### 2.2 현재 상태 (10:19:56.927 캡처)
```
Total 38 h/w sensors, 38 running 1 disabled clients:
LSM6DSVTR Accelerometer (handle=0x00000001) active-count = 1; sampling_period(ms) = {2.0}, selected = 2.00 ms; batching_period(ms) = {0.0}
LSM6DSVTR Gyroscope     (handle=0x00000004) active-count = 3; sampling_period(ms) = {2.0, 2.0, 160.0(disabled)}, selected = 2.00 ms
LPS22DFTR Barometer     active-count = 1; selected = 80.00 ms
Significant Motion      active-count = 3; selected = 1.00 ms
Device Orientataion     active-count = 2; selected = 20.00 ms
Scontext                active-count = 1; selected = 20.00 ms
Light Seamless Sensor   active-count = 1; selected = 10.00 ms
Drop Classifier         active-count = 1; selected = 1.00 ms
... (Step Counter 200, Auto Brightness 200, Flip Cover 240, Pocket Mode 200, Pocket Position 200, Rotation Vector 250)
Socket Buffer size = 984 events
WakeLock Status: not held
Mode : NORMAL
Sensor Privacy: disabled
17 open event connections
0 open direct connections
Sensor Hub Reset :  None
```
- 가속도·자이로를 2 ms로 쥐고 있는 것은 `MotionRecognitionSensorChecker$SensorStuckAurorAcc/Gyro`(uid 1000, system_server pid 1617)이다.
  `Previous Registrations`에서 등록 시각이 정확히 dumpsys 시각과 같다:
```
10:19:56 + 0x00000006 pid= 1617 uid= 1000 samplingPeriod=   80000us ... (LPS22DFTR Barometer, ...MotionRecognitionSensorChecker$SensorStuckAurorBaro)
10:19:56 + 0x00000004 pid= 1617 uid= 1000 samplingPeriod=    2000us ... (LSM6DSVTR Gyroscope, ...SensorStuckAurorGyro)
10:19:56 + 0x00000004 pid= 1617 uid= 1000 samplingPeriod=    2000us ... (LSM6DSVTR Gyroscope, ...SensorStuckAurorAcc)
10:19:56 + 0x00000001 pid= 1617 uid= 1000 samplingPeriod=    2000us ... (LSM6DSVTR Accelerometer, ...SensorStuckAurorAcc)
```
- 상시 붙어 있는 시스템 클라이언트: Scontext(SensorHubManager, 20 ms), Light Seamless(10 ms), Drop Classifier(1 ms, wakeUp),
  Significant Motion ×3(DeviceIdleController, Google Play 서비스 `hmio`/`dpam` uid 10264), Device Orientation ×2, Pocket 2종, Flip Cover.
- 광고 SDK `com.applovin.impl.w4`(uid 10396)가 자이로 160 ms + 중력 250 ms를 등록한 채 IDLE(has sensor access: false) 상태로 남아 있다.
- `com.quadplane.imurate`(uid 10430)의 등록 기록은 현재 남아 있는 `Previous Registrations` 범위 안에 **없다**(앱은 설치돼 있음, 지금 실행 중 아님).
- `TSP Mode List`, `!@#REG_DUMP!@#`(센서 칩 레지스터 덤프, TYPE 1/4/2/6/8/5)가 출력됨 — 삼성 전용 덤프.

### 2.3 최근 이벤트 간격 (덤프에 남은 마지막 50개로 계산)
| 센서 | 시각 | 이벤트 50개 간격 평균 / 최소 / 최대 |
|---|---|---|
| LSM6DSVTR Gyroscope | 10:19:56 (SensorStuck 검사 중) | 2.001 / 2.000 / 2.002 ms |
| LSM6DSVTR Accelerometer | 10:19:56 | 2.001 / 2.000 / 2.002 ms |
| Accelerometer Uncalibrated | 09:49:43 | 7.995 / 7.991 / 8.000 ms |
| Gyroscope Uncalibrated | 09:49:43 | 7.995 / 7.991 / 8.001 ms |
- 50개(0.1 s)뿐이라 40 ms 멈춤은 여기서 볼 수 없다. 하드웨어 타임스탬프는 2.000 ms 간격으로 매우 고르다(이전 측정과 일치: 표본은 빠지지 않음).
- 끝부분 활성화 이력(UTC): `accelerometer_sensor + 01:19:56`, `gyro_sensor + 01:19:56`, `pressure_sensor + 01:19:56` — 역시 dumpsys 시각.

## 3. 그 밖의 서비스

### 3.1 dumpsys thermalservice
```
Thermal Status: 0
HAL connection: ThermalHAL AIDL 3  connected: yes
Current temperatures from HAL:
	AP 27.7 / BAT 26.0 / CP 27.3 / PA 27.3 / SKIN 27.9 / SUBBAT 0.0 / USB 25.6
Current cooling devices from HAL:            (비어 있음)
TemperatureThreshold{mType=2, mName=BAT,  mHotThrottlingThresholds=[NaN, NaN, NaN, NaN, NaN, 55.0, 85.0]}
TemperatureThreshold{mType=3, mName=SKIN, mHotThrottlingThresholds=[36.0, 38.0, 40.0, 42.0, 45.0, 60.0, 90.0]}
Temperature headroom thresholds: [NaN, 0.8666667, 0.93333334, 1.0, 1.1, 1.6, 2.6]
Cached temperatures: AP 58.4 / CP 45.1 / PA 44.4 / BAT 30.3 / USB 28.0 / SKIN 35.9   (이전 부하 때 값)
```
- 스로틀 기준은 **SKIN 36 °C(LIGHT)부터** 2 °C 간격. 이전 측정 때 SKIN 35.9 °C였으므로 장시간 바쁜 대기 시 곧 LIGHT 단계(추정).

### 3.2 cmd power help (지원 명령)
`help`, `set-adaptive-power-saver-enabled`, `set-mode`(0/1 저전력), `set-fixed-performance-mode-enabled`, `suppress-ambient-display`,
`list-ambient-display-suppression-tokens`, `set-prox [list|acquire|release]`, `set-face-down-detector`, `sleep`, `wakeup <delay>`.
(그 뒤에 일반 INTENT 도움말이 붙어 나옴.) → 셸에서 쓸 수 있는 성능 관련 명령은 **Fixed Performance 하나**뿐.

### 3.3 cmd game help
`list-configs`, `list-modes`, `mode [standard|performance|battery|custom]`, `set --downscale/--fps`, `reset`. CPU·센서 관련 직접 손잡이는 없다(게임 모드는 앱이 게임으로 분류될 때만 의미, 추정).

### 3.4 cmd device_config list (4611줄 중 관련 키 발췌)
```
sensors/com.android.frameworks.sensorservice.flags.dynamic_sensor_hal_reconnect_handling=true
sensors/com.android.hardware.libsensor.flags.sensor_event_queue_report_sensor_usage_in_tracing=true
sensors/com.android.hardware.libsensor.flags.sensormanager_ping_binder=true
game/android.os.adpf_use_fmq_channel=true
game/android.os.adpf_use_load_hints=true
game/android.os.adpf_prefer_power_efficiency=true
game/android.os.allow_thermal_headroom_thresholds=true
game/android.os.cpu_gpu_headrooms=true
game/com.android.server.power.hint.adpf_session_tag=true
game/com.android.server.power.hint.reset_on_fork_enabled=true
power/com.android.server.power.feature.flags.improve_wakelock_latency=true
connectivity_thermal_power_manager/apply_action_time_seconds=10
connectivity_thermal_power_manager/wifi_disconnected_time_seconds=180
display_manager/...sensor_based_brightness_throttling=true
display_manager/...use_fusion_prox_sensor=true
```
- `chub`/`contexthub` 키: **없음**. ADPF(PerformanceHint) 관련 플래그는 켜져 있다 → 앱에서 `PerformanceHintManager` 세션 사용 가능(추정, 효과 미측정).

### 3.5 dumpsys contexthub
```
Can't find service: contexthub
```
→ **CHRE/ContextHub 서비스 없음**(삼성 자체 센서 허브 사용). 앱에서 허브 안 코드(nanoapp)를 쓰는 길은 없다.

### 3.6 dumpsys deviceidle
```
user,com.quadplane.imurate,10430        (whitelist에 있음)
mLightEnabled=true  mDeepEnabled=true  mForceIdle=false  mScreenOn=true  mCharging=true
mState=ACTIVE mLightState=ACTIVE
```

### 3.7 settings get global adb_wifi_enabled
```
0
```
(무선 디버깅 꺼짐.)

## 4. /proc/interrupts (읽기 **가능**), /proc/irq/*/smp_affinity_list (**권한 거부**)

```
cat: /proc/irq/140/smp_affinity_list: Permission denied
cat: /proc/irq/140/effective_affinity_list: Permission denied
```
uptime 439790 s(약 5.1일) 기준 누적 횟수. CPU0~CPU9 순.
```
 15: 20993198 0 0 0 0 0 0 0 0 0   GICv3 376 Level 12b90000.acpm_ipc
 16: 66232276 0 0 0 0 0 0 0 0 0   GICv3  74 Level 12ab0000.esca_ipc
140:  6337231 0 0 0 0 0 0 0 0 0   GICv3  75 Level 129f0000.contexthub
207: 0 0 0 5410062 0 0 0 0 0 0   GICv3  76 Level cp_mbox_irq_0
208: 0 0 5163813 0 0 0 0 0 0 0   GICv3  77 Level cp_mbox_irq_1
212:   251902 0 0 0 0 0 0 0 0 0   GICv3  82 Level 12a50000.gnss_mailbox
437: 0 1746656 0 0 0 0 0 0 0 0   GICv3 435 Level dwc3
469:   884796 0 ... 0              PCI-MSI 524298 Edge pci0_wlan_ce_7
464:   676396 0 ... 0              PCI-MSI 524293 Edge pci0_wlan_ce_2
465:   290112 0 ... 0              PCI-MSI 524294 Edge pci0_wlan_ce_3
475:   228081 0 ... 0              PCI-MSI 524304 Edge pci0_wlan_grp_dp_2   (wlan_grp_dp_0~14 전부 CPU0)
491: 3832 10 19 12 241 122 65 0 0 0  gpa3 4 Edge wlan_pci_wake_irq
304: 4707806 4513284 4444543 4392665 1390256 1281238 1220852 840575 386959 156461  GICv3 611 Level 11070000.hsi2c
306:  384039 403451 398637 397501 252789 237849 227071 117670 95824 49793           GICv3 644 Level 11880000.hsi2c
504: 4207 3625 2900 2607 70 35 35 22 6 25   max77775 Edge usbc-apcmd-irq
IPI0: 106306413 127486476 126362766 123650482 47932993 48283970 47198584 14488772 14001461 2791788  Rescheduling interrupts
IPI1:  19791459 15974722 11424518 10518207 9717451 6456615 5812036 4179196 3342705 7605346  Function call interrupts
IPI5:   4607654 5118122 4290336 4964582 2689287 2482030 2342971 1056796 815690 907764  IRQ work interrupts
```
- 센서 허브 IRQ 이름 = **`129f0000.contexthub`**, **CPU0에만** 걸림. 같은 CPU0에 `esca_ipc`(평균 약 150/s), `acpm_ipc`(약 48/s),
  **Wi-Fi PCIe 인터럽트 전부(`pci0_wlan_ce_*`, `pci0_wlan_grp_dp_*`)**, `gnss_mailbox`가 몰려 있다.
- 모뎀 메일박스는 CPU2(`cp_mbox_irq_1`)·CPU3(`cp_mbox_irq_0`), USB 컨트롤러 `dwc3`는 CPU1.
- contexthub IRQ 평균 약 14/s(5일 평균) — 500 Hz 측정 때도 IRQ 하나에 여러 표본이 묶여 오는 구조로 보인다(추정).
- 별도의 IMU용 I2C/SPI IRQ는 AP 쪽에 없다(IMU는 허브 쪽에 붙음, 추정). `hsi2c` IRQ는 모든 CPU에 퍼져 있음.

## 5. CPU 구성

### 5.1 /dev/cpuset/*/cpus
```
top-app 0-9 | foreground 0-8 | foreground_window 0-9 | foreground-boost 0-9 | sf 0-8 | camera-daemon 0-9 | dexopt 0-9
midground 0-9 | restricted 0-9 | background 0-3 | system-background 0-3 | moderate 0-3 | abnormal 0-3
```
- **foreground는 0-8(cpu9 제외)**, top-app만 0-9. 즉 화면 맨 앞 앱이 아니면 cpu9 고정이 무효가 된다(화면 끔·백그라운드 전환 시 주의).

### 5.2 cpufreq
```
cpu0-3: max=1959000 min=400000 gov=energy_aware rel=0 1 2 3     (작은 코어)
cpu4-6: max=2592000 min=672000 gov=energy_aware rel=4 5 6       (중간 코어)
cpu7-8: max=2900000 min=672000 gov=energy_aware rel=7 8         (중간 고성능)
cpu9  : max=3207000 min=672000 gov=energy_aware rel=9           (큰 코어 1개)
cpufreq 항목: adaptive_high_freq, adaptive_low_freq, cpuinfo_max_freq, scaling_governor, scaling_available_frequencies, stats ...
```
- 읽기는 가능. 쓰기(governor·min freq 변경)는 루트 필요(시도하지 않음).

### 5.3 추가 점검 (10:2x, 화면 켬·충전 중·측정 앱 꺼짐 상태)
```
sched_util_clamp_min_rt_default: cat: /proc/sys/kernel/sched_util_clamp_min_rt_default: Permission denied
sched_util_clamp_min: cat: /proc/sys/kernel/sched_util_clamp_min: Permission denied
sched_util_clamp_max: cat: /proc/sys/kernel/sched_util_clamp_max: Permission denied
cpu8 cur=672000 max=2304000 min=672000 gov=energy_aware
cpu9 cur=672000 max=2304000 min=672000 gov=energy_aware
```
- `sched_util_clamp_*` 3개: **권한 거부**. RT 스레드의 기본 uclamp(=RT가 깨어날 때 최고 클럭으로 올리는지)는 루트 없이 알 수 없다.
- **cpu8·cpu9의 `scaling_max_freq`가 지금 2304000(2.30 GHz)으로 제한돼 있다**. 하드웨어 최대(cpuinfo_max)는 cpu8 2.90 GHz, cpu9 3.207 GHz.
  누가 걸었는지(열·삼성 전력 정책·유휴 상태)는 이 값만으로는 모른다. 측정 중(Fixed Performance 켬)에도 같은지는 미확인.
  현재 클럭은 둘 다 최저 672 MHz(유휴).

### 5.4 삼성 자동 재시작 관련 settings
- `settings list global/system/secure`에서 `restart|reboot`가 들어간 키를 찾음(읽기만):
```
secure: restart_nap_after_start=0
secure: scpm_restart=0,0,0
```
- 디바이스 케어의 "자동 재시작(Auto restart)" 시간표에 해당하는 키는 이 세 네임스페이스에서 **찾지 못했다**
  (삼성 앱 내부 저장소에 있을 가능성, 추정). 위 두 키의 의미는 확인하지 못했다.

## 6. USB

### 6.1 dumpsys usb (발췌)
```
USB Host Restrictor State:
  IsHostConnected :false
  IsDeviceConnected :true
  SettingBlockUsbLock :1
  LckScr BLOCK ON/OFF :false
current_functions=MTP
connected=true  configured=true  host_connected=false  sink_power=true  usb_charging=true
port0 supported_modes=dual
status: current_mode=ufp  power_role=sink  data_role=device
role_combinations=[ {power_role=source, data_role=host}, {power_role=sink, data_role=device} ]
contaminant_presence_status=not-supported
usb_data_status=enabled
can_change_mode=true  can_change_power_role=false  can_change_data_role=false
```
- 지원 역할 조합은 **(전원 공급 + 호스트)**, **(충전 + 기기)** 두 가지뿐. 폰이 STM32의 USB 호스트가 되면 폰이 전원을 **내보내는** 쪽이다.
  "호스트이면서 충전" 조합은 목록에 없다(PD 장치로 바꿀 수 있는지는 미확인, 추정상 불가).
- 삼성 `USB Host Restrictor`(`SettingBlockUsbLock :1`)가 있음. 화면 잠금 상태에서 새 USB 장치 연결을 막는 기능으로 보인다(추정). 비행 전 잠금 해제 상태에서 연결 확인 필요.

### 6.2 pm list features (발췌)
```
feature:android.hardware.usb.host
feature:android.hardware.usb.accessory
feature:android.hardware.sensor.accelerometer / barometer / compass / gyroscope / light / proximity / stepcounter / stepdetector
feature:android.hardware.sensor.hifi_sensors
feature:com.sec.feature.sensorhub=29
feature:com.sec.feature.saccessorymanager
```
- `android.hardware.context_hub`: **없음**(3.5와 일치).

## 7. 권한 거부·실패 목록
| 항목 | 결과 |
|---|---|
| `/proc/irq/*/smp_affinity_list`, `effective_affinity_list` | Permission denied |
| `/proc/sys/kernel/sched_util_clamp_min_rt_default`, `sched_util_clamp_min`, `sched_util_clamp_max` | Permission denied |
| 삼성 자동 재시작 settings 키 | 해당 키 못 찾음 (`restart_nap_after_start`, `scpm_restart`만 있음) |
| `dumpsys contexthub` | `Can't find service: contexthub` (서비스 없음) |
| 나머지(getprop, sensorservice, thermalservice, cmd power/game help, device_config list, /proc/interrupts, cpuset, cpufreq, usb, features, deviceidle, settings get) | 정상 읽힘 |

---

## 8. 40 ms 멈춤과 관련 있어 보이는 단서 (전부 **추정**, 측정으로 확인되지 않음)

1. **센서 허브 IRQ와 Wi-Fi IRQ가 둘 다 CPU0에만 걸림.** `129f0000.contexthub`와 `pci0_wlan_ce_*`·`pci0_wlan_grp_dp_*` 전부가 CPU0이다.
   Wi-Fi 수신 처리(하드 IRQ + NAPI softirq)가 CPU0을 수십 ms 잡으면 허브 IRQ 처리와 센서 HAL 깨우기가 늦어질 수 있다.
   "무선을 끈 회차에서 40 ms 튐이 없었다"(LATENCY_OPTIMIZE.md r08/r09)와 방향이 맞는다. 루트 없이 IRQ 친화도는 못 바꾼다(읽기도 거부).
2. **같은 CPU0에 `esca_ipc`(약 150/s)·`acpm_ipc`(약 48/s)도 있음.** 전원 관리 펌웨어와의 IPC다. DVFS·idle 전환 처리 중 허브 IRQ가 밀릴 가능성.
3. **멈춘 뒤 표본 21개가 한꺼번에 오는 모양**은, 허브가 2 ms마다 표본을 만들되 AP로 보내는 IRQ가 늦게 처리돼 쌓인 표본을 한 번에 넘긴 것과 맞다.
   contexthub IRQ 평균 빈도가 낮은 것(약 14/s)도 허브가 묶어서 보내는 구조임을 시사한다. 즉 막힌 곳은 IMU 칩이 아니라 허브→AP 전달(IRQ/HAL/SensorService) 쪽.
4. **삼성 시스템 클라이언트가 허브를 계속 같이 씀.** Drop Classifier(1 ms, wakeUp), Significant Motion ×3, Scontext(20 ms), Light Seamless(10 ms) 등.
   특히 `dumpsys sensorservice`가 `SensorStuck` 검사를 일으켜 가속도·자이로 500 Hz 재등록(배치 설정 재협상)을 한다는 것이 확인됐다.
   측정 앱이 돌 때 다른 등록·해제가 일어나면 허브가 FIFO를 flush/재설정하면서 수십 ms 멈출 수 있다. 이전 측정 중 백그라운드에서 dumpsys나 다른 앱(예: applovin 광고 SDK의 자이로 160 ms 등록)이 센서를 건드렸는지 확인할 가치가 있다.
5. **wake-up 가속도·자이로가 없음**, 둘 다 non-wakeUp. 화면이 켜진 상태라면 영향 없지만, 화면이 꺼지거나 light idle에 들어가면 허브가 FIFO(가속도 3000 이벤트)에 쌓아 두었다가 늦게 보낼 수 있다. 비행 중에는 화면 켬 + 맨 앞 앱 유지가 안전하다.
6. **cpuset foreground = 0-8**. 앱이 top-app이 아니게 되는 순간 cpu9 고정이 풀린다. 40 ms 멈춤의 직접 원인은 아니지만(멈춤은 앱 바깥 경로), 측정 조건 통제에 필요.
7. **cpu8·9 최대 클럭이 2.30 GHz로 묶여 있음**(5.3). 앱 쪽 처리 속도에는 영향이 있지만, 40 ms 멈춤은 앱 바깥 경로라 직접 원인으로 보기는 어렵다.
8. **열**: SKIN 첫 스로틀 단계가 36 °C이고 이전 부하 때 SKIN 35.9 °C까지 올랐다. 장시간 바쁜 대기 시 열 단계가 바뀌며 DVFS 전환이 늘 수 있다(40 ms와의 관련은 약함).

### 루트 없이 쓸 수 있는 것으로 확인된 것
- `cmd power set-fixed-performance-mode-enabled` (셸) — 이미 사용 중.
- AAudio MMAP EXCLUSIVE(정책 2, burst 2 ms) — 이미 사용 중.
- ADPF PerformanceHint(플래그 켜짐) — 앱에서 시도 가능, 효과 미측정.
- deviceidle 화이트리스트에 `com.quadplane.imurate` 등록돼 있음.
- USB 호스트 모드(`android.hardware.usb.host`, 역할 조합 source+host) — STM32 연결 가능, 단 폰이 전원 공급 쪽.
- `/proc/interrupts` 읽기 가능 → 측정 회차 전후로 CPU0의 `contexthub`·`wlan` 카운트 차이를 기록하면(읽기 전용) 튐과 Wi-Fi IRQ 폭주가 같이 오는지 비교할 수 있다.

### 다음에 확인할 것 (제안)
- 측정 회차 전후에 `/proc/interrupts`를 찍어 CPU0의 `pci0_wlan_*` 증가량과 40 ms 튐 횟수를 비교(무선 켬/끔 대조, 회차 수 늘리기).
- 측정 중에는 `dumpsys sensorservice`를 실행하지 않는다(SensorStuck 재등록 유발 확인됨).
- Perfetto로 튐 시각의 CPU0 irq/softirq와 SensorService 스레드를 직접 본다(LATENCY_OPTIMIZE.md 다음 할 일과 같음).
