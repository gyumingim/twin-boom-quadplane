# S24 앱 끄기 기록 (2026-10-13)

사용자 승인("A + B 꺼라")으로 아래 21개를 `adb shell pm disable-user --user 0 <앱>` 으로 껐다. 삭제가 아니다.
되돌리기: `adb shell pm enable <앱>` (아래 목록 그대로 반복).

| 묶음 | 앱 | 하는 일 |
|---|---|---|
| A | com.samsung.android.bixby.agent | 빅스비 음성비서 |
| A | com.samsung.android.bixby.wakeup | 빅스비 호출어 |
| A | com.samsung.android.bixby.ondevice.dede / enus / jajp / kokr | 빅스비 기기 내 음성 인식 (4개) |
| A | com.samsung.android.bixbyvision.framework | 빅스비 비전 |
| A | com.samsung.android.visionintelligence | 카메라 사물 인식 |
| A | com.samsung.android.smartsuggestions | 앱·행동 추천 |
| A | com.samsung.android.rubin.app | 맞춤 서비스 (사용 패턴 분석) |
| A | com.samsung.android.service.peoplestripe | 엣지 패널 사람 목록 |
| A | com.samsung.android.aremojieditor | AR 이모지 편집 |
| A | com.samsung.android.kidsinstaller | 키즈 모드 설치 |
| A | com.samsung.android.app.watchmanagerstub | 갤럭시 워치 연결 준비 |
| B | com.samsung.android.app.routines | 모드 및 루틴 |
| B | com.samsung.android.app.sharelive | Quick Share |
| B | com.samsung.android.mdx | Windows와 연결 |
| B | com.samsung.android.mdx.kit | Windows와 연결 |
| B | com.microsoft.appmanager | Windows와 연결 (MS 쪽) |
| B | com.samsung.android.forest | 디지털 웰빙 |
| B | com.samsung.android.scloud | 삼성 클라우드 |

결과: 21개 모두 `new state: disabled-user`.
건드리지 않은 것: honeyboard(키보드), fmm, knox.attestation, dsms, mobileservice(삼성 계정), lool, game.gos/gametools, bbcagent, da.daagent, 사용자 설치 앱.
