# STATUS — 다른 PC에서 이어 하기 (2026-10-13 17:10 기준)

이 파일은 다른 PC에서 새 Claude Code 세션이 이어서 작업할 수 있게 쓴 인수인계 문서다.
먼저 `CLAUDE.md` → `PROGRESS.md` → 이 파일 순서로 읽는다. 권위 순서와 규칙은 CLAUDE.md를 따른다.

---

## 0. 새 PC에서 처음 할 것
1. `git clone https://github.com/gyumingim/twin-boom-quadplane.git` (또는 `git pull`). 해치 수정 중간 작업은 `wip/hatch-brep` 브랜치에 있다(아래 3-1). main에는 들어가 있지 않다.
   - **GitHub 상태 (2026-10-13)**: 이전 PC의 로컬 커밋 159개(rev3.3~rev3.8)는 기록 안에 100 MB 넘는 STEP이 있어 그대로 올릴 수 없었다. 그래서 커밋 하나(`b829cb1`, "Snapshot of local main")로 묶어 올렸다. 커밋 하나하나의 기록은 이전 PC의 로컬 main에만 있다.
   - **git에 없는 것**: 모든 `.step` 파일, 20 MB 넘는 파일(`fus_centre.stl`, `tail_fin_L/R.stl` 등). 필요하면 `cd design/cad && python build_all.py`로 다시 만든다. 그래서 새 PC에서 `verify.py`(CAD 포함)를 돌리면 STEP 관련 항목이 FAIL/STALE로 나올 수 있다. 빌드 전에는 `--no-cad`로 판단한다.
   - 앞으로는 새 PC에서 받은 이 기록 위에 커밋한다. 이전 PC의 main은 GitHub main과 갈라져 있으니 그쪽에서 push하지 않는다.
2. `python tools/verify.py --no-cad`로 기준 상태를 확인한다. CAD 결과까지 보려면 `out/`이 필요한데, 큰 STEP 파일은 git에 없다(.gitignore). 필요하면 `cd design/cad && python build_all.py`로 다시 만든다(약 20분 이상). 콘솔 인코딩 오류를 피하려면 `PYTHONIOENCODING=utf-8`을 설정한다.
3. 폰 작업을 이어 하려면 4장 "폰 실험 환경 다시 만들기"를 따른다. 이전 PC의 adb·SDK·임시 폴더는 따라오지 않는다.
4. Fusion MCP는 이전 PC에서도 끊긴 상태였다(ECONNREFUSED). Fusion은 사용자가 요청할 때 화면에 띄우는 용도로만 쓴다.

---

## 1. 한 것 (최근 순서)
| 날짜 | 무엇 | 결과·파일 |
|---|---|---|
| 10-13 | S24 삼성 앱 21개 끄기 (사용자 승인 "A + B 꺼라") | `design/research/avionics/DEBLOAT_LOG.md` (목록, 되돌리는 명령) |
| 10-13 | 지연 최적화 실험 r01~r13과 독립 검토 | `LATENCY_OPTIMIZE.md`, `_review.md`, `LATENCY_KNOBS.md`, `latency_runs/` (커밋 5d2e780) |
| 10-12 | S24 IMU 실측: IMU 500 Hz, 회전벡터 125 Hz, 기압 12.5 Hz. Java·NDK·Direct 경로 비교, 실시간 3D 뷰어 | `S24_IMU_MEASURED.md`, `s24_imu_test/` (89cc943, 2b73d97) |
| 10-12 | 안드로이드에 FC 전용 모드가 있는지 조사 → 없음. 폰 FC 프로젝트 조사 | `ANDROID_REALTIME*.md`, `ANDROID_RT_*.md`, `PHONE_FC_PROJECTS.md`, `PHONE_STM32.md` |
| 10-11 | rev3.8 구현, 리뷰 반영, AVL 재해석 | verify PASS, STALE 0 (8379cba, d1bb0f4). 태그 `cad-rev3.8`은 아직 붙이지 않음(아래 5장) |

**지연 실험의 결론 (센서 전달 지연, 가속도·자이로 500 Hz)**
- 가장 좋은 조합은 NDK + AAudio MMAP 콜백(루트 없이 SCHED_FIFO로 돎) + 1.5 ms 스핀 + cpu9 고정 + nice −10 + Fixed Performance였다. 무선을 끈 5분 측정(r12)에서 p50 0.45 / p99 1.53 / p99.9 1.91 / 최대 7.2 ms.
- 40 ms급 꼬리는 앱 바깥(센서 허브·HAL 상류)에서 생긴다(튐의 98 %). 앱 쪽 방법으로는 막을 수 없다.
- 그래서 **자세 제어 루프는 STM32에 둔다(CR-E1 유지)**. 폰은 바깥 루프(항법·임무)만 맡는다.
- "무선을 끄면 꼬리가 준다"는 검토 결과 근거가 약하다. 비교 순서와 온도가 섞였다. 그래서 아래 2장의 A/B 측정을 다시 하고 있다.
- 효과가 없었던 것: ADPF, Sustained Performance(S24는 지원하지 않음), 코어 고정만 단독으로 쓰기.

---

## 2. 하고 있던 것 (이전 PC에서 실행 중이던 것)

> **2026-10-13 17:50 갱신**: 사용자 결정으로 **A/B 측정을 3회(d01 끔, d02·d03 켬)에서 멈췄다**. 앱 끄기는 효과를 확인하지 못했지만 그대로 적용한다. 30분 발열 측정(비행기 모드로 바꾼 버전)도 함께 취소했다 → 다시 해야 함.
> 폰은 정리해 두었다: 21개 꺼짐, Fixed Performance 끔, 측정 앱 종료, 무선 원래값(비행기 모드 0, wifi 1, bt 1, location 3, 검색 1/1, 데이터 1).
> 새 결정: **CR-E3 = 폰이 자세 제어까지 맡고, 비행 중에는 폰 무선을 전부 끔**(GPS·수신기·텔레메트리는 STM32). 정리 페이지: `design/research/avionics/PHONE_FC_SETUP.html`.
| 작업 | 상태 (17:10) | 이어 하는 법 |
|---|---|---|
| **앱 끄기 A/B 측정** (21개 끔 대 켬을 번갈아 3분씩 8회: OFF,ON,ON,OFF,OFF,ON,ON,OFF. 무선 켬, 조건을 바꾼 뒤 90 s 대기, SKIN ≤ 35.5 °C에서 시작) | 1회 끝남: `latency_runs/d01_off.txt`, p50 0.41 / p99 1.53 / p99.9 3.98 / **최대 42.0 ms** (앱을 꺼도 무선이 켜져 있으면 40 ms 튐이 남음). 폰이 식기를 기다리느라 느림 | 이전 PC에서 끝나면 결과는 `DEBLOAT_AB.md`와 `DEBLOAT_AB_review.md`로 나온다. 새 PC에서 다시 하려면 `handoff/workflows/s24_debloat_ab.js`의 프롬프트를 쓰되 경로를 바꾼다. 실행 스크립트 원본은 `handoff/debloat_ab/ab.sh`, `analyze.py` |
| **30분 발열 측정** (A/B가 끝나면 자동 시작. Fixed Performance 끔, 무선 켬, AAudio 스핀, 화면 끔 시도, 30 s마다 온도 기록) | A/B 완료를 기다리는 중 | 결과 파일은 `THERMAL_SOAK.md`, `latency_runs/s0*_soak.txt`, `soak_thermal.csv`, `THERMAL_SOAK_review.md`. 다시 하려면 `handoff/workflows/s24_thermal_soak.js` |

> 이전 PC가 꺼지거나 다른 PC로 옮기면 위 두 작업은 멈춘다. 새 PC에서 결과 파일이 없으면 처음부터 다시 돌린다.
> 회차 시각은 **시작 전에** 기록한다. 끝난 시각만 찍는 실수는 검토에서 지적됐다.

**폰 상태 (중요)**
- 21개 앱은 `disabled-user` 상태다(사용자가 원한 상태이므로 유지). 되돌리는 명령은 DEBLOAT_LOG.md에 있다.
- 실험 중에 Fixed Performance를 켰을 수 있다. 끝나면 반드시 `adb shell cmd power set-fixed-performance-mode-enabled false`. 현재 값을 읽는 명령은 없다.
- 무선·위치 설정의 원래값은 `latency_runs/_original_settings.txt`에 있다(비행기 모드 0, wifi 1, bt 1, location 3 …).
- 측정 앱 `com.quadplane.imurate`가 설치되어 있다. 화이트리스트도 적용했다:
  - `dumpsys deviceidle whitelist +pkg`
  - `am set-standby-bucket active`
  - `appops RUN_ANY_IN_BACKGROUND allow`

---

## 3. 할 것
### 3-1. 멈춘 작업
- **해치 BREP 수정** (`wip/hatch-brep` 브랜치, 검증 안 된 중간 작업)
  - 문제: rev3.8 해치 A/B와 코 STEP이 0.7~1.5 GB로 부풀었고, Fusion에서 삼각형 메시처럼 보인다.
  - 원인 가설: 작은 면이 둘레 곡면 전체를 들고 다닌다.
  - 지금까지 한 수정:
    - `parts_fus_shell.py` `_trim_faces_inplace`: 면을 UV 범위로 잘라 냄
    - `parts_fus_hatch.py`, `parts_fuselage.py`
    - `tools/step_lite.py`
    - `tools/verify.py`: 파트 STEP 60 MB 초과 시 WARN하는 새 점검
    - `out/assembly_lite_report.json`
  - 이어 할 일: 동체 다시 빌드 → 점검(screw_audit / driver_path / mass_cg / bond_check / hatch_motion) → `verify.py` → STEP 크기 확인. 원래 프롬프트는 `handoff/workflows/fix_hatch_brep.js`(경로가 이전 PC 기준이니 바꿔서 쓴다).
- **ESP32 대 STM32 결정 조사**: 도중에 멈췄다. 부분 결과는 `MCU_STM32.md`, `MCU_ESP32.md`. 기울기는 STM32 H7(권장 보드 Matek H743-WING V3). 원래 프롬프트는 `handoff/workflows/mcu_choice.js`.

### 3-2. 폰 쪽 다음 할 일
1. A/B 결과로 앱 끄기에 효과가 있는지 판단한다. 회차 간 흔들림(p50 0.35~0.72 ms)보다 차이가 커야 효과가 있다고 본다.
2. 발열 결과로 비행 30~50분을 버티는지 판단한다. 여름에 닫힌 동체 조건은 추정이므로 환기구 설계와 엮는다.
3. 사용자에게 제안했던 나머지 "폰을 FC처럼" 항목:
   - Device Owner / 키오스크 모드
   - 냉각
   - 실시간 스레드 안에서 계산하기
   - 타임스탬프 + 예측 보정
4. 무선 원인 가리기: Wi-Fi·BT·셀룰러를 하나씩 끄면서 번갈아 측정한다. Perfetto로 튐이 생기는 순간을 직접 본다.
5. 폰↔STM32 통신: USB-C OTG CDC로 MAVLink 또는 자체 패킷. 케이블이 빠질 위험에 대한 대책(고정, STM32 단독 페일세이프)이 필요하다.

### 3-3. rev3.8 태그를 막는 것 (사용자 결정 필요)
- 꼬리 핀을 15° 기울인 탓에 롤 안정이 거의 0이다. 상반각 1~2°를 줄지, 기울기를 줄일지, 그대로 받아들일지.
- CR-H3 배터리 손 여유(지금 10 mm, 기준 25 mm): (a) 벨크로 끈 손잡이(추천) 또는 (b) 폰 홀스터 위치 옮기기.
- 걸쇠 제품: 알리 미니 토글 또는 Savigny 40018 IB.
- SITL 21 V 천이가 조금 나빠진 것(16.5 → 16.8 s)을 받아들일지.
- 그 밖의 사용자 할 일(접착 시편, 배터리 폭 재기, 폰 발열 등)은 PROGRESS.md "사용자 할 일"에 있다.

---

## 4. 폰 실험 환경 다시 만들기 (새 PC)
- **adb**: Google platform-tools를 받아 압축을 푼다. 폰에서 USB 디버깅 허용 창을 다시 눌러야 한다. PC를 재부팅해도 `unauthorized`가 뜨면 다시 허용한다.
- **APK 빌드** (WSL, Gradle 없이): `design/research/avionics/s24_imu_test/build.sh`
  - 필요한 것: Android platform-35, build-tools 35(linux), NDK r27c(linux) zip. build.sh 3행의 `ZIPS=` 경로(이전 PC 임시 폴더)를 새 PC 위치로 바꾼다.
  - 서명 키는 `s24_imu_test/imurate.keystore`(일회용 디버그 키, 비밀번호 android). **반드시 이 키로 서명한다.** 다른 키로 서명하면 폰의 기존 앱과 서명이 맞지 않는다. 그때는 `adb uninstall com.quadplane.imurate` 후 설치하고 화이트리스트 3줄을 다시 적용한다.
  - 설치: `adb install -r build/imurate.apk`
- **실행 스크립트** `run1.sh`와 `handoff/debloat_ab/ab.sh`에는 이전 PC 경로(`/c/Users/a3162/AppData/Local/Temp/claude/...`)가 박혀 있다. `ADB=`와 `OUT=`를 바꾼다.
- **인텐트 옵션** (MainActivity.java): `--ez native true --el dur MS --es name N --ei nice -10 --ei affinity <mask> --ez busy true --ez adpf true --ez aaudio true --ei aaspin <us> --ez canary true --ez dual true --ez sustained true`. r12의 정확한 인자는 `latency_runs/r12_*.txt` 첫 줄에 있다.
- **Fixed Performance**: `adb shell cmd power set-fixed-performance-mode-enabled true|false`(adb에서만 됨, 비행 중에는 못 씀).
- **실시간 뷰어**: `python s24_imu_test/live_bridge.py` → http://localhost:8793/. `ADB` 경로는 스크립트 위치 기준이므로 맞춘다. `three.min.js`는 같은 폴더에 있다.
- 폰 설정을 바꾸면 먼저 `settings get`으로 원래값을 기록하고, 끝나면 되돌리고, 그 사실을 기록한다(사용자 요구).

---

## 5. 알아야 할 점
- 사용자는 한국어 반말로 짧게 말한다. "ㄱㄱ"는 진행하라는 뜻이고, "어디까지됨"은 진행 상황을 묻는 것이다. 답은 한국어로 한다.
- 폰 설정이나 앱을 바꾸기 전에는 **목록을 먼저 보여 주고 허락을 받는다**.
- CLAUDE.md 규칙:
  - 공용 파일은 통합 담당만 고친다.
  - `git add`는 경로를 지정한다(-A 금지).
  - 커밋 메시지는 영어로 쓰고 끝에 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`를 붙인다.
  - push는 사용자가 요청할 때만, force push 금지.
  - 점검 기준을 느슨하게 바꾸지 않는다.
  - `vtol_docs/`, `mugin_docs/`, `dummy/`, `.claude/settings*.json`은 건드리지 않는다.
- 이전 PC는 Kernel-Power 41(BugcheckCode 0)로 자주 꺼졌다. PSU, RTX 5080 16핀 커넥터, 온도, EXPO/PBO 설정을 의심하고 있다. 그 때문에 워크플로가 여러 번 죽었다. 긴 작업은 중간 결과를 파일로 남긴다.
- 측정값과 추정을 구분해서 쓴다. 같은 설정이어도 회차마다 p50이 0.35~0.72 ms로 흔들리므로 0.1~0.3 ms 차이는 의미가 없다.
- 폰 발열: Fixed Performance + 화면 켬 + 스핀 상태에서 SKIN이 3분에 약 +0.8 °C(35.5 → 36.3) 올랐다. 성능 제한 단계는 SKIN 36/38/40/42/45 °C다.
