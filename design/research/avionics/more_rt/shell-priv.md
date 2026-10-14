# 루트 없이 shell(adb) 권한을 비행 중(PC 없이) 쓰는 방법 조사 (2026-10-14)

대상: Galaxy S24 SM-S921N (국내판, Exynos 2400), Android 16 / One UI 8, 루트 없음, 부트로더 잠금.
먼저 읽은 것: `LATENCY_OPTIMIZE.md`(+review), `LATENCY_KNOBS.md`, `ANDROID_REALTIME.md`, `ANDROID_RT_API.md`, `ANDROID_RT_COMMUNITY.md`, `PHONE_FC_PROJECTS.md`, `PHONE_FC_SETUP.html`, `DEBLOAT_LOG.md`.
이미 다룬 것(Lock Task를 지터 대책이 아닌 사고 방지로 본 것, Knox ProKiosk·Knox Manage 유료, Perfetto를 PC에서 쓰는 법, getThermalHeadroom 감시, 배터리 최적화 예외, 앱 21개 끄기)은 다시 쓰지 않았다. 새 증거가 있는 부분만 적었다.
표기: **확인** = 출처에 그대로 있음. **추정** = 출처를 보고 내가 해석한 것이고 S24에서 측정하지 않음. **[루트]** = 루트나 부트로더 해제가 필요함(S24 국내판에서는 사실상 불가).
AOSP 소스는 GitHub 미러 `aosp-mirror/platform_frameworks_base` main 기준이다. 삼성 펌웨어는 이 소스를 바꿨을 수 있다.

---

## 0. 결론 먼저

1. **이전 결론 하나를 고친다: "Fixed Performance는 adb로만 켜지므로 비행 때 못 쓴다"는 맞지 않을 가능성이 크다.**
   - AOSP 소스를 보면 `cmd power set-fixed-performance-mode-enabled true`는 Power HAL에 모드를 한 번 넘기는 호출일 뿐이다(`setPowerModeInternal` → `nativeSetPowerMode`). 프레임워크는 이 상태를 저장하지 않고, USB 연결 여부를 보지도 않는다(확인, §2 C1 출처).
   - 그러면 **비행 직전 PC에서 켜고 USB를 뽑아도 재부팅 전까지는 켜진 채로 남을 것**이다(추정). 삼성 Power HAL이 화면 꺼짐이나 발열 때 스스로 풀 수 있으므로 측정으로 확인해야 한다.
   - 그리고 **FPM의 효과 자체를 아직 측정하지 않았다.** r01~r13은 모두 FPM을 켠 상태였고 끈 대조군이 없다(`LATENCY_OPTIMIZE.md` 표 §2). 그래서 (b)를 풀기 전에 "FPM 끔 vs 켬"부터 비교해야 한다. 차이가 없으면 (b)의 FPM 부분은 풀 필요가 없다.
2. **비행 중에 앱이 shell 권한을 계속 쓰는 가장 현실적인 방법은 "비행 전 PC(USB)로 Shizuku를 시작하고 뽑기"다.**
   - 무선 디버깅으로 시작한 Shizuku는 Wi-Fi가 꺼지면 같이 죽는다는 보고가 삼성 S22 Ultra와 Pixel 6a에서 있다.
   - 같은 S22 Ultra 사용자는 컴퓨터로 시작한 Shizuku는 연결을 끊어도 계속 돈다고 했다(확인, 사용자 보고).
   - 어느 쪽이든 재부팅하면 사라진다(Shizuku 공식 설명서, 확인).
   - 그래서 비행 제어에 꼭 필요한 기능을 여기에 기대면 안 된다. "있으면 좋은" 조절(FPM 끄고 켜기, 다른 앱 정지, 진단 기록)에만 쓴다.
3. **Device Owner는 (e) 운영체제 간섭을 막는 데 가장 강하다.** 업데이트 동결 최대 90일, 앱 정지·숨김, 상태바·잠금화면 끄기, Lock Task가 된다.
   - 다만 FPM이나 클럭은 못 바꾼다(API가 없음, 확인).
   - 지정하려면 계정을 지우거나 초기화해야 한다.
4. **Knox SDK는 개인에게 사실상 막혀 있다.** 2025-03부터 라이선스 키 페이지가 "승인된 기업 고객"에게만 열린다(확인). CPU·클럭 API도 찾지 못했다. 비추천.
5. **Good Lock 계열에서 쓸 만한 것은 Good Guardians(옛 Galaxy Labs)의 Thermal Guardian 하나다.** 스로틀 시작 온도를 ±2 °C만 옮긴다(확인). 효과는 작을 것이다(추정).
6. (a) 40 ms 상류 멈춤과 (d) USB 지연을 직접 고치는 방법은 이 조사 범위에서 **찾지 못했다**. 다만 C2·C4로 shell 권한을 유지하면 **USB를 뽑은 상태에서 Perfetto·logcat을 기록**할 수 있다(C11). 그러면 지금까지 못 한 "USB 연결이 변수인가" 실험이 된다.

---

## 1. 후보 상세

### C1. 비행 전 PC에서 adb 설정을 켜 두고 USB 뽑기 (FPM 포함)
- **고치는 것**: (b)
- **원리**:
  - FPM 셸 명령은 `mService.setPowerModeChecked(MODE_FIXED_PERFORMANCE, …)`를 부른다. 이 함수는 `DEVICE_POWER` 권한을 검사한 뒤 `setPowerModeInternal` → `mNativeWrapper.nativeSetPowerMode(mode, enabled)`로 HAL에 넘기고, 상태를 따로 기억하지 않는다(확인, 소스).
  - 프레임워크가 FPM을 자동으로 끄는 코드도 찾지 못했다. 자동으로 바꾸는 모드는 DISPLAY_INACTIVE와 DEVICE_IDLE뿐이었다(소스 grep 결과, 확인).
  - `settings put`, `pm disable-user`, `appops`, `deviceidle whitelist`는 원래 저장되는 설정이라 USB를 뽑아도 유지된다. 이것은 이미 하고 있는 것이다.
- **루트**: 필요 없음
- **S24/A16 가능성**: 추정
  - 삼성 Power HAL이 FPM을 받아들인 것은 확인했다(rc=0).
  - USB를 뽑은 뒤에도, 화면이 꺼진 뒤에도, 발열이 생긴 뒤에도 유지되는지는 모른다. 재부팅하면 꺼진다(추정: 저장 코드가 없음).
  - FPM 상태를 읽는 명령은 이 기기에 없다(`get-fixed-performance-mode-enabled` = Unknown command, `LATENCY_OPTIMIZE_review.md`).
- **예상 효과**: FPM 자체의 효과가 미측정이다. 이 방법은 "실험실과 같은 상태로 날기"를 가능하게 할 뿐이다.
- **비용·위험**:
  - FPM은 "열적으로 지속 가능한 상태가 아니며 과열될 수 있다"(Android 문서).
  - 비행 중에는 끌 수단이 없다. 끄려면 C2가 필요하다.
- **실험**:
  - r12 설정으로 FPM 끔/켬을 5 분씩 각 2회 돌린다.
  - 그다음 FPM을 켜고 USB를 뽑은 채 측정하고, 다시 꽂아 결과를 회수한다.
  - 상태는 앱 안에서 고정 길이 연산의 실행 시간 분포로 간접 확인한다. 클럭이 고정되면 분산이 줄어야 한다.
  - `/sys/devices/system/cpu/cpu*/cpufreq/scaling_cur_freq`를 앱에서 읽을 수 있으면 그것도 쓴다. 읽기 허용 여부는 [확인 필요]다.
- **출처**:
  - https://github.com/aosp-mirror/platform_frameworks_base/blob/main/services/core/java/com/android/server/power/PowerManagerShellCommand.java
  - https://github.com/aosp-mirror/platform_frameworks_base/blob/main/services/core/java/com/android/server/power/PowerManagerService.java (`setPowerModeChecked` 5797행 부근, `setPowerModeInternal` 4499행 부근)
  - https://developer.android.com/games/optimize/adpf/fixed-performance-mode

### C2. Shizuku를 PC(USB)로 시작한 뒤 USB를 뽑아 비행 중 계속 쓰기
- **고치는 것**: (b) 주력, (e), (a)는 진단 쪽(C11)
- **원리**:
  - Shizuku는 adb로 띄운 shell uid(2000) 서버 프로세스다. 앱은 Binder로 이 서버에 명령을 맡긴다.
  - shell은 `DEVICE_POWER`(FPM), `WRITE_SECURE_SETTINGS`, `FORCE_STOP_PACKAGES`, `SUSPEND_APPS`, `CHANGE_APP_IDLE_STATE`, `NETWORK_SETTINGS`, `DUMP`, `MANAGE_DEVICE_POLICY_APP_EXEMPTIONS` 등을 갖고 있다(확인, Shell 매니페스트).
  - 따라서 비행 중에 앱이 다음을 할 수 있다(추정).
    - FPM 끄기·켜기: 예를 들어 발열 여유(headroom)가 줄면 FPM을 끈다.
    - `am force-stop`, `pm suspend`로 다른 앱 정지
    - `cmd connectivity airplane-mode`, `cmd wifi`, `settings put`
    - `cmd notification`, `logcat` 같은 명령
  - `DEVICE_POWER`는 `signature|role` 권한이라 앱에 `pm grant`로 줄 수 없다(확인). 그래서 FPM에는 shell 프로세스가 반드시 있어야 한다.
- **루트**: 필요 없음
- **S24/A16 가능성**: 추정(가능성 높음)
  - Shizuku v13.6.0은 "Support Android16 QPR1"이다(확인).
  - 컴퓨터로 시작한 Shizuku는 연결을 끊어도 계속 돈다는 S22 Ultra 사용자 보고가 있다(확인, 사용자 보고).
  - 재부팅하면 다시 시작해야 한다(공식, 확인).
  - USB를 PC에서 STM32(OTG 호스트 모드)로 바꿔 꽂을 때 adbd가 재시작되면 서버가 죽을 수 있다. 관리자 답변에 "adb over network를 켜고 끌 때 adbd가 재시작되고 adb로 띄운 프로세스가 모두 죽는다"는 내용이 있다. 이 경우가 OTG 전환에도 해당하는지는 [확인 필요]다.
- **예상 효과**: 지연 개선 효과는 없다. 쓸 수 있는 선택지가 늘어날 뿐이다.
- **비용·위험**:
  - 무료다.
  - shell 권한 서버가 상주하므로, 같은 폰에 다른 앱이 있으면 그 앱도 권한을 요청할 수 있다(사용자 승인 필요).
  - 무선 디버깅은 반드시 꺼 둔다. 켜진 채 비행기 모드가 되면 adbd가 재시작되어 서버가 죽을 수 있다(추정, C3).
  - Shizuku 대신 우리 앱 안의 `app_process` 헬퍼를 직접 띄워도 원리는 같다. Shizuku는 이미 검증된 구현이라 그대로 쓰는 쪽이 싸다.
- **실험**:
  - PC로 Shizuku 시작 → USB 뽑기 → STM32(또는 OTG 허브) 꽂기 → 비행기 모드 켜기.
  - 10 분 동안 앱이 1 초마다 Shizuku로 `id`를 실행해 살아 있는지 기록한다.
  - 같은 방법으로 FPM 끄기·켜기 명령의 반환값을 기록한다.
- **출처**:
  - https://shizuku.rikka.app/guide/setup/
  - https://github.com/RikkaApps/Shizuku/releases
  - https://github.com/RikkaApps/Shizuku/discussions/225 (S22 Ultra: 무선으로 시작하면 Wi-Fi를 벗어날 때 멈추고, 컴퓨터로 시작하면 "continues to run even when I disconnect")
  - https://github.com/RikkaApps/Shizuku/issues/311 (관리자: adbd가 재시작되면 adb로 띄운 프로세스가 모두 죽음)
  - https://github.com/aosp-mirror/platform_frameworks_base/blob/main/packages/Shell/AndroidManifest.xml
  - https://github.com/aosp-mirror/platform_frameworks_base/blob/main/core/res/AndroidManifest.xml (`DEVICE_POWER` = `signature|role`)

### C3. Shizuku를 무선 디버깅으로 시작 (PC 없이), v13.6 "신뢰하는 WLAN에서 자동 시작"
- **고치는 것**: (b). 재부팅한 뒤 PC 없이 다시 살리는 용도다.
- **원리**:
  - Android 11+의 무선 디버깅에 폰 자신이 페어링하는 방식이다.
  - v13.6.0에서 "Android 13+에서 신뢰하는 WLAN에 연결되면 루트 없이 자동 시작"이 추가됐다(확인).
- **루트**: 필요 없음
- **S24/A16 가능성**:
  - 시작: 가능(확인, Android 11+).
  - **비행기 모드(Wi-Fi 꺼짐)에서 유지: 불가로 본다.**
    - S22 Ultra(삼성)와 Pixel 6a에서 "Wi-Fi를 벗어나면 Shizuku가 멈춤"이 보고됐다(#225).
    - #544에서는 "Wi-Fi를 끄면 Shizuku가 꺼진다"고 했다.
    - 관리자는 "제조사 제한이고 Shizuku가 우회할 수 없다"고 답했다.
  - Android 16에서 무선 디버깅이 재부팅 뒤에 유지되는지: 재부팅하면 시작 단계를 다시 해야 한다(공식, 확인). 무선 디버깅은 Wi-Fi 연결이 있어야 한다(페어링에 로컬 네트워크가 필요, 공식).
- **예상 효과**: 지상에서 Wi-Fi가 있을 때 재부팅 후 복구하는 용도로만 쓴다.
- **비용·위험**:
  - 비행 직전 비행기 모드를 켜는 순간 죽을 수 있다.
  - 쓰려면 C4처럼 `adb tcpip`으로 바꾼 뒤 서버를 띄워야 한다.
- **실험**:
  - 무선 디버깅으로 Shizuku 시작 → 비행기 모드 → 30 s 뒤 생존 확인.
  - 이 실험 하나로 S24에서 되는지 안 되는지 확정된다.
- **출처**:
  - https://github.com/RikkaApps/Shizuku/releases
  - https://github.com/RikkaApps/Shizuku/discussions/225
  - https://github.com/RikkaApps/Shizuku/issues/544
  - https://shizuku.rikka.app/guide/setup/

### C4. `adb tcpip 5555` + 루프백 자기 연결 (LADB / libadb-android / Termux 방식)
- **고치는 것**: (b). 비행 중에 Wi-Fi가 없어도 앱이 스스로 shell을 다시 얻는다. 단 재부팅 전까지만이다.
- **원리**:
  - adbd를 TCP 모드로 바꾸면 Wi-Fi 없이 `localhost:5555`로 접속할 수 있다.
  - 앱 안에 adb 클라이언트를 넣으면(LADB, libadb-android) Shizuku 서버가 죽어도 앱이 다시 띄울 수 있다.
  - S21(One UI 6.1, Android 14)에서 "그 뒤로 Wi-Fi를 켜 둘 필요가 없어 보인다"는 보고가 있다(확인, 사용자 보고).
- **루트**: 필요 없음. 재부팅하면 TCP 모드가 풀린다.
- **S24/A16 가능성**: 추정
  - One UI 6.1에서 된 사례가 있다. One UI 8에서는 [확인 필요]다.
  - 순서가 중요하다. `adb tcpip`은 adbd를 재시작해서 먼저 띄운 Shizuku를 죽인다(#311). 그러므로 **tcpip을 먼저 하고 Shizuku를 나중에** 띄운다.
- **예상 효과**: C2의 서버가 죽어도 다시 살릴 수 있다. 신뢰성이 올라간다.
- **비용·위험**:
  - 포트 5555가 모든 인터페이스에서 열린다. RSA 키 인증이 있지만, 지상에서 Wi-Fi를 켤 때 노출된다.
  - 앱의 adb 키를 한 번 승인해야 한다("항상 허용").
  - 삼성 Auto Blocker가 켜지면 USB 명령이 막힐 수 있다. One UI 8.5에서는 끈 지 30분 뒤 다시 켜질 수 있다는 APK 분석 보도가 있다(추정, 미출시 기능).
- **실험**:
  - PC에서 `adb tcpip 5555` → USB 뽑기 → 비행기 모드 → 앱(또는 Termux)이 `adb connect localhost:5555` 후 `cmd power set-fixed-performance-mode-enabled false`.
  - 반환값을 기록한다.
- **출처**:
  - https://github.com/RikkaApps/Shizuku/issues/864
  - https://github.com/RikkaApps/Shizuku/issues/311
  - https://github.com/tytydraco/LADB
  - https://github.com/MuntashirAkon/libadb-android
  - https://www.androidauthority.com/one-ui-8-5-auto-blocker-auto-turn-on-apk-teardown-3599873
  - https://www.samsung.com/ca/support/mobile-devices/protect-your-galaxy-device-with-the-new-auto-blocker-feature/

### C5. 앱에 개발용 권한을 직접 부여 (`pm grant`, 재부팅해도 유지)
- **고치는 것**: (b) 일부, (e) 일부, (a) 진단
- **원리**:
  - `protectionLevel`에 `development`가 있는 권한은 adb로 한 번 `pm grant`하면 앱이 영구히 갖는다.
  - 해당 권한(확인, 코어 매니페스트): `WRITE_SECURE_SETTINGS`, `DUMP`, `READ_LOGS`, `PACKAGE_USAGE_STATS`, `SET_PROCESS_LIMIT`, `CHANGE_CONFIGURATION`, `SET_ANIMATION_SCALE`, `BATTERY_STATS` 등.
  - shell 서버 없이도, 재부팅한 뒤에도, 앱이 Global/Secure 설정을 바꿀 수 있다.
- **안 되는 것**:
  - FPM(`DEVICE_POWER`)
  - 다른 앱 강제 정지(`FORCE_STOP_PACKAGES` = `signature|privileged`)
  - `SUSPEND_APPS`(`signature|role|verifier`)
- **루트**: 필요 없음
- **S24/A16 가능성**: 부여 자체는 가능하다(추정, 일반 Android 동작). 설정을 바꿨을 때 실제 효과는 설정마다 다르다.
  - 예를 들어 `airplane_mode_on` 값만 써서는 무선이 꺼지지 않는다(추정). 비행기 모드는 지상에서 켜고 이륙한다.
- **주의**: `READ_LOGS`를 줘도 Android 13+에서는 앱이 로그를 읽을 때마다 **사용자 승인 대화상자**가 뜬다. 승인은 60 s 동안만 유효하다(확인, `LogcatManagerService`). 비행 중 로그 수집은 C2의 shell 서버로 해야 한다.
- **예상 효과**: 지연 효과는 없다. 재부팅 뒤에도 남는 설정 수단이 생긴다.
- **비용·위험**: 낮다. 되돌리기는 `pm revoke`.
- **실험**: `pm grant <pkg> android.permission.WRITE_SECURE_SETTINGS` → 재부팅 → 앱이 `Settings.Global.putInt(stay_on_while_plugged_in…)` 성공하는지 확인.
- **출처**:
  - https://github.com/aosp-mirror/platform_frameworks_base/blob/main/core/res/AndroidManifest.xml
  - https://github.com/aosp-mirror/platform_frameworks_base/blob/main/services/core/java/com/android/server/logcat/LogcatManagerService.java
  - https://f-droid.org/packages/com.tortel.syslog/ (READ_LOGS를 pm grant로 주는 앱 사례)

### C6. Device Owner (`dpm set-device-owner`)로 얻는 권한
- **고치는 것**: (e) 주력. (b)는 아님.
- **원리**: 정책 앱이 기기 전체를 관리한다. 비행 중에 앱이 스스로 호출할 수 있는 것(확인, DevicePolicyManager 소스·문서):
  - `setSystemUpdatePolicy`: 업데이트 연기, 또는 동결 기간(합계 최대 90일, 동결 사이 최소 60일). 동결 중에는 OTA 클라이언트가 설치하지 않는다.
  - `setPackagesSuspended`, `setApplicationHidden`: 다른 앱 정지·숨김. `pm disable-user`보다 되돌리기 쉽다.
  - `setUserControlDisabledPackages`: 사용자가 우리 앱을 강제 정지하지 못하게 한다.
  - `setStatusBarDisabled`, `setKeyguardDisabled`, Lock Task: 알림창·잠금화면·홈을 막는다(이미 다룸).
  - `setGlobalSetting`: 지금은 `ADB_ENABLED`, `STAY_ON_WHILE_PLUGGED_IN`, `USB_MASS_STORAGE_ENABLED`, `WIFI_DEVICE_OWNER_CONFIGS_LOCKDOWN`만 된다(확인). 성능 관련 설정은 없다.
  - **FPM·클럭·스케줄링 API는 없다**(확인: 해당 메서드가 없음).
- **곁가지**:
  - `setApplicationExemptions(EXEMPT_FROM_POWER_RESTRICTIONS 등)`는 Device Owner가 아니라 `MANAGE_DEVICE_POLICY_APP_EXEMPTIONS` 권한이 필요한 SystemApi다. shell이 이 권한을 갖고 있으므로 C2로 부를 수 있다(추정).
  - 다만 이미 deviceidle 화이트리스트·대기 버킷·appops를 해 두었으므로 더 얻을 것은 적다(추정).
  - Dhizuku 앱은 Device Owner 권한을 다른 앱에 나눠 주는 "DO판 Shizuku"다. 우리 앱이 직접 DO가 되면 필요 없다.
- **루트**: 필요 없음. 단 **기기에 계정(구글·삼성)이 없어야** 한다. 사실상 계정 삭제 또는 공장 초기화가 필요하다.
- **S24/A16 가능성**: 가능(확인: 일반 AOSP 절차, 삼성 Knox Manage도 같은 동결 정책을 지원). 삼성 OTA 클라이언트가 AOSP 동결 정책을 따르는지는 Knox Manage 문서로 간접 확인했다(Android 9+).
- **예상 효과**: 지연 효과는 없다. 비행 중 업데이트·알림·다른 앱 개입 사고를 막는다.
- **비용·위험**:
  - 초기화가 필요하다.
  - DO를 해제하려면 앱을 `android:testOnly="true"`로 만들어 두어야 adb로 쉽게 지울 수 있다. 그렇지 않으면 다시 공장 초기화를 해야 한다(추정).
  - 삼성 계정 기능(Find My Mobile 등)을 쓸 수 없게 된다.
- **실험**: 초기화한 테스트 상태에서 Test DPC나 최소 DPC를 설치 → `dpm set-device-owner` → `setSystemUpdatePolicy(postpone)`·`setPackagesSuspended` 호출 → r12 재측정. 지연이 그대로인지(나빠지지 않는지) 확인한다.
- **출처**:
  - https://github.com/aosp-mirror/platform_frameworks_base/blob/main/core/java/android/app/admin/DevicePolicyManager.java (`setGlobalSetting` 13351행 부근 허용 목록, `setSystemUpdatePolicy` 13887행 부근, `setApplicationExemptions` 16861행 부근)
  - https://source.android.com/docs/devices/admin/testing-setup
  - https://developer.android.com/work/dpc/system-updates
  - https://docs.samsungknox.com/admin/knox-manage/original-console/configure/profile/manage-profiles/set-system-update-freeze-period/
  - https://github.com/iamr0s/Dhizuku

### C7. Samsung Knox SDK / Knox Platform for Enterprise
- **고치는 것**: (e) 일부. CPU·성능 API는 찾지 못했다.
- **원리**:
  - Knox SDK의 `RestrictionPolicy.allowPowerSavingMode(false)`로 절전 모드 진입을 막는다(확인).
  - Knox SDK 3.7.1 ISV API에 배터리 최적화 예외 추가, 절전 켜기·끄기가 있다(확인).
  - 클럭·발열·스로틀 API는 찾지 못했다.
- **조건**:
  - Android 15+에서는 앱이 **Device Owner 또는 Profile Owner여야** 전체 기능을 쓸 수 있다(확인).
  - 라이선스 키 페이지는 2025-03-27부터 **"승인된 기업 고객"에게만** 열린다. 그 외에는 사업 용도를 적은 지원 티켓으로 요청해야 한다(확인).
- **루트**: 필요 없음
- **S24/A16 가능성**: 개인 개발자가 키를 받는 것은 **사실상 불가로 본다**(추정, 티켓 승인 여부는 모름).
- **예상 효과**: C6(DO)로 얻는 것과 거의 같다. 절전 모드 금지는 우리가 절전 모드를 안 켜면 되는 문제다.
- **비용·위험**: 시간 비용이 크다(파트너 가입, 티켓).
- **실험**: 하지 않는다. C6로 충분하다.
- **출처**:
  - https://docs.samsungknox.com/dev/knox-sdk/kbas/kba-1227-license-keys-page-unavailable-from-the-knox-developer-portal
  - https://docs.samsungknox.com/dev/knox-sdk/introduction/about-licenses/
  - https://docs.samsungknox.com/dev/knox-sdk/features/mdm-providers/device-management/power-saving-mode/
  - https://docs.samsungknox.com/dev/knox-sdk/release-notes/knox-sdk-371/

### C8. Good Guardians(옛 Galaxy Labs)의 Thermal Guardian
- **고치는 것**: (c)
- **원리**:
  - CPU 스로틀이 시작되는 온도를 슬라이더로 최대 2도 올리거나 1~2도 내린다(확인).
  - 24시간 CPU 온도 그래프도 보여 준다.
  - 앱 설정이므로 비행 중 PC가 필요 없다.
- **루트**: 필요 없음
- **S24/A16 가능성**: 추정
  - One UI 7 지원은 2024-12에 추가됐고, 묶음 앱이 One UI 8.0·8.5를 지원한다는 기록이 있다.
  - 한국 스토어에서 받을 수 있는지와 One UI 8에서 Thermal Guardian이 동작하는지는 [확인 필요]다.
- **예상 효과**: 작다(추정). 2도만큼 스로틀이 늦어진다. 대신 폰이 더 뜨거워진다.
  - 해결책은 케이스 통풍이고, 이것은 보조 수단이다.
- **비용·위험**: 무료. 과열 위험이 약간 늘어난다.
- **실험**: +2 °C로 놓고 FPM 켬 상태에서 20 분 연속 측정한다. `dumpsys thermalservice` 상태가 바뀐 시각과 p99 변화를 기본값과 비교한다.
- **출처**:
  - https://www.sammobile.com/news/new-galaxy-labs-update-lets-you-tweak-phone-cpu-cooling/
  - https://androidauthority.com/samsung-galaxy-labs-thermal-guardian-1203641
  - https://www.apkmirror.com/apk/samsung-electronics-co-ltd/galaxy-labs

### C9. Game Booster "우선 모드(Priority mode)"
- **고치는 것**: (e)
- **원리**:
  - 게임으로 등록된 앱이 실행되는 동안 전화와 알림(알람 제외)을 막는다.
  - 다른 앱을 닫는다(확인, 삼성 지원 문서).
  - Android 방해 금지(DND) 기능을 쓰므로 일부 알림은 뜰 수 있다.
- **루트**: 필요 없음
- **S24/A16 가능성**: 추정. 앱을 게임으로 등록하는 절차가 One UI 8에서 어떤지는 [확인 필요]다.
- **예상 효과**: 지연 효과는 없다(추정). DO 없이 알림·전화를 막는 쉬운 방법이다.
- **비용·위험**:
  - 앱이 "게임"으로 분류되면 삼성 GOS가 성능을 제한할 수 있다. 2022년에 앱 식별자 기준으로 스로틀해 Geekbench가 S10~S22를 목록에서 뺐다(확인).
  - 즉 지연이 오히려 나빠질 수 있다.
  - 처음 켤 때 앱이 재시작될 수 있다(확인).
- **실험**: 게임 등록 + 우선 모드 켬 상태로 r12를 다시 측정한다. p50·p99가 나빠지면 버린다.
- **출처**:
  - https://www.samsung.com/ca/support/apps-services/how-to-use-priority-mode-in-the-game-booster-app/
  - https://www.xda-developers.com/geekbench-samsung-benchmark-manipulation/
  - https://m.gsmarena.com/samsung_ceo_issues_formal_apology_to_users_over_gos_scandal-news-53586.php

### C10. Doze 강제 진입 (`dumpsys deviceidle force-idle`) + 우리 앱만 예외
- **고치는 것**: (e). (a)도 추정.
- **원리**: Doze는 예외가 아닌 앱 전부에 대해 다음을 멈춘다(확인).
  - 네트워크
  - wake lock
  - 일반 알람
  - Wi-Fi 스캔
  - 동기화
  - JobScheduler/WorkManager
  - 우리 앱은 이미 deviceidle 화이트리스트에 있다.
  - shell 명령이므로 비행 전 PC로 넣거나 C2로 넣는다.
- **루트**: 필요 없음
- **S24/A16 가능성**: 추정
  - 문서의 시험 절차에는 화면 끄기 단계가 없다. 그러나 화면이 켜진 상태나 화면 활동이 있으면 Doze가 풀릴 수 있다. 우리 앱은 화면을 켜 두므로 [확인 필요]다.
  - 화이트리스트 앱도 Doze 중에는 Job·알람 제한을 받는다.
- **예상 효과**: 백그라운드 작업이 깨어나는 일이 줄어든다(추정). 40 ms 상류 멈춤이 무선 활동과 관련 있다는 가설과 겹치는 부분(Wi-Fi 스캔)은 이미 무선을 꺼서 다룬 것이다.
- **비용·위험**:
  - 텔레메트리를 폰이 맡게 되면 그것도 영향을 받을 수 있다.
  - `dumpsys deviceidle unforce`, `dumpsys battery reset`으로 되돌린다.
- **실험**: r12 설정 + `force-idle`로 5 분 측정한다. 앞뒤로 `dumpsys deviceidle`의 mState가 IDLE로 유지되는지 확인한다.
- **출처**: https://developer.android.com/training/monitoring-device-state/doze-standby

### C11. shell 서버(C2/C4)로 USB를 뽑은 상태에서 Perfetto·logcat 기록 (진단)
- **고치는 것**: (a) 원인 찾기, (d)를 볼 준비
- **원리**:
  - 지금까지 측정은 모두 USB를 꽂은(충전 중) 상태였다(`LATENCY_OPTIMIZE.md` §5 "USB는 뽑지 못했다").
  - shell 권한 서버가 살아 있으면 앱이 `perfetto`(sched/irq/ftrace)와 `logcat -b all`을 shell로 실행해 파일로 남길 수 있다. 앱의 READ_LOGS만으로는 매번 대화상자가 뜬다(C5).
  - 그러면 다음을 PC 없이 구분할 수 있다.
    - 충전·USB 인터럽트가 원인인지
    - 무선 켬에서 42 ms 멈춤과 같은 시각에 어떤 커널 작업·IRQ가 돌았는지
- **루트**: 필요 없음. Perfetto는 shell에서 루트 없이 된다(이미 조사함). 새로운 점은 "PC 없이, USB 뽑고"다.
- **S24/A16 가능성**: 추정(C2가 되면 가능)
- **예상 효과**: 직접 효과는 없다. (a)의 원인 범위를 줄인다.
- **비용·위험**: 추적 자체가 부하를 더한다. 버퍼를 작게 잡는다.
- **실험**: 무선 켬, USB 뽑음, r13 설정 5 분 + 같은 구간 Perfetto(sched_switch, irq, softirq, cpu_idle) 기록 → 42 ms 멈춤 시각의 CPU별 작업을 확인한다.
- **출처**:
  - https://perfetto.dev/docs/quickstart/android-tracing
  - https://github.com/aosp-mirror/platform_frameworks_base/blob/main/services/core/java/com/android/server/logcat/LogcatManagerService.java

### C12. 삼성 OTA 클라이언트 끄기 (`pm disable-user com.wssyncmldm`, `com.sec.android.soagent`)
- **고치는 것**: (e) 업데이트
- **원리**: 삼성 소프트웨어 업데이트 앱을 끈다. DO 없이 adb만으로 된다.
- **루트**: 필요 없음
- **S24/A16 가능성**: 추정. 사용자 보고뿐이고, 효과는 구형 기기와 A32에서 보고됐다.
- **예상 효과**: 업데이트 알림·자동 다운로드가 멈춘다(추정). 비행 중에는 어차피 무선이 꺼져 있어 다운로드되지 않는다. 대상은 지상에서 몰래 받아 둔 업데이트가 설치를 재촉하는 경우다.
- **비용·위험**:
  - 보안 패치를 받지 못한다.
  - 되돌리기는 `pm enable --user 0 <pkg>`.
  - `DEBLOAT_LOG.md`의 21개에는 없으므로 새 항목이다. 사용자 승인이 필요하다.
- **실험**: 끄고 1주일 동안 업데이트 알림이 없는지 확인한다. C6 동결과 둘 중 하나만 써도 된다.
- **출처**:
  - https://r2.community.samsung.com/t5/Di%C4%9Fer/SAMSUNG-OTA-G%C3%9CNCELLEMELER%C4%B0N%C4%B0-KAPATMAK-%EF%B8%8F/td-p/15625431
  - https://groups.google.com/g/comp.mobile.android/c/udGDxJVcvxo/m/V3Vs_sjXBQAJ

### 하지 말 것: `cmd thermalservice override-status`
- shell 명령 설명은 "기기의 열 상태를 STATUS로 정하고 잠근다"이다(확인).
- 프레임워크가 앱에 알리는 상태만 바꿀 뿐, 커널·HAL의 실제 스로틀은 그대로일 것이다(추정).
- 그러면 `getThermalHeadroom`이나 상태 감시가 거짓 값을 받아 과열을 놓친다. 쓰지 않는다.
- 출처: https://github.com/aosp-mirror/platform_frameworks_base/blob/main/services/core/java/com/android/server/power/ThermalManagerService.java

---

## 2. 한눈에 보기

| # | 방법 | 고침 | 루트 | S24/A16 | 효과 | 우선순위 |
|---|---|---|---|---|---|---|
| C1 | PC로 FPM 켜고 USB 뽑기 | b | 아니오 | 추정(가능성 높음) | FPM 자체가 미측정 | **1** (FPM 끔/켬 비교부터) |
| C2 | Shizuku를 USB로 시작 → 뽑고 유지 | b, e, (a 진단) | 아니오 | 추정(S22U 사용자 보고) | 선택지 늘어남 | **2** |
| C11 | 뽑은 상태에서 Perfetto·logcat | a 진단 | 아니오 | C2에 달림 | 원인 범위 축소 | **3** |
| C4 | adb tcpip + 루프백 자기 연결 | b | 아니오 | 추정(S21 One UI 6.1 사례) | C2 신뢰성 올림 | 4 |
| C6 | Device Owner | e | 아니오(초기화 필요) | 가능 | 사고 방지 | 5 (전용 폰이 되면) |
| C5 | pm grant 개발 권한 | b·e 일부 | 아니오 | 가능 | 재부팅 후에도 남는 설정 | 6 |
| C10 | Doze 강제 | e (a 추정) | 아니오 | 추정, 화면 켬에서 [확인 필요] | 추정 | 7 |
| C12 | OTA 앱 끄기 | e | 아니오 | 추정 | 업데이트 차단 | 8 (C6 대신) |
| C8 | Thermal Guardian +2 °C | c | 아니오 | [확인 필요] | 작음(추정) | 9 |
| C9 | Game Booster 우선 모드 | e | 아니오 | 추정 | GOS 위험 | 낮음 |
| C3 | 무선 디버깅으로 시작한 Shizuku | b | 아니오 | **비행기 모드에서 불가로 봄** | — | 지상 복구용만 |
| C7 | Knox SDK | e | 아니오 | 사실상 불가(라이선스) | C6과 같음 | 안 함 |

**(d) USB 지연과 (a) 40 ms 멈춤을 직접 줄이는 shell 권한 방법은 찾지 못했다.** shell(uid 2000)은 다음을 할 수 없을 것이다(추정, 사용자 빌드의 SELinux·파일 소유 기준이며 S24에서 확인하지 않음).
- 다른 프로세스나 IRQ의 우선순위·코어를 바꾸는 것
- cpuset·cpufreq sysfs에 쓰는 것

그래서 커널·센서 허브 경로 문제는 루트 없이 손댈 수 없다는 기존 결론은 그대로다. [루트] 방법(커스텀 커널, IRQ affinity)은 S24 국내판에서 사실상 불가다.
