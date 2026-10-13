# 진행 방식·작업 방식 종합 감사 (2026-10-04)

8개 주제(사이징, 공력, VTOL, 구조, 출력, CAD 방법, 진행 방식, AI 에이전트)를 웹 자료와 비교해 감사한 결과를 한데 모았어요. 주제별 자세한 근거는 같은 폴더의 `sizing.md`, `aero.md`, `vtol.md`, `structure.md`, `printing.md`, `cad.md`, `process.md`, `ai-agents.md`에 있어요.

## 1. 한눈에 보는 성적표

| 주제 | 등급 | 한 줄 평가 | 높음 항목 |
|---|---|---|---|
| 사이징 | C | 방법은 문헌과 같음. 하지만 외피를 아직 LW-PLA 밀도(0.60)로 계산해서 3.3 kg 목표 자체가 틀림 | 1 |
| 공력·안정성 | B | 익형·꼬리 크기·CG는 적절. AVL이 옛 형상(시위 245, 상반각 2°) 기준 | 1 |
| VTOL | C | 배치·기울임 방향은 맞음. 4.12 kg이면 리프트 T/W 1.6으로 부족, 4.7 파라미터 이름 변경 위험 | 2 |
| 구조 | C | 스파 굽힘 경로는 좋음. 비틀림 전달 경로가 잘못됨, 외측 스파 여유 4 %, 붐 공진 | 5 |
| 출력 | B | 단일벽 + 모델링 리브 방식은 검증된 방식. 인서트 보스가 속이 빈 채 출력됨, 출력물 질량이 벤치마크의 2.7배 | 2 |
| CAD 방법 | B | build123d 유지가 맞음. 동체 컷만 하나씩 처리, 부피 계산 오차, 슬라이서 검증 없음 | 2 |
| 진행 방식 | D | 요구사항 동결 없음(CAD 재시작 약 8회), 실물 시험 없이 최종 기체로 직행 | 7 |
| AI 에이전트 | D | 같은 폴더 동시 작성, 오래된 산출물, 커밋 3개뿐 | 5 |

등급 기준: A = 그대로 진행, B = 방법은 맞고 일부 보완, C = 비행 전에 고쳐야 할 결함 있음, D = 작업 구조를 바꿔야 함.

요약하면, **공학 도구 선택은 대체로 맞았고, 문제는 입력값의 신선도와 작업 순서**예요. 같은 원인(무게 기준 3.3 kg이 LW-PLA 전제였던 것, 요구사항이 도중에 바뀐 것, 산출물이 서로 다른 시점 기준인 것)이 여러 주제에서 반복해서 나와요.

## 2. 직전 답변 재검증

직전 답변(CAD 속도와 출력 방식)도 이번에 다시 확인했어요.

| 직전 주장 | 확인 결과 |
|---|---|
| 구멍을 하나씩 빼서 느림 | **일부만 맞음**. 날개·노드·에일러론 코드는 이미 한 번에 뺌. 동체 `fus_common.cut()`만 하나씩 빼고 매번 부피·유효성 검사를 함 (6.30 s → 한 번에 빼면 0.47 s) |
| Manifold가 훨씬 빠름 | **일부만 맞음**. 불리언 자체는 약 10배 빠르지만 STL 변환 0.44 s 때문에 합계는 한 번에 빼는 OCC 컷과 비슷함 (0.48 s 대 0.47 s). 겹침 검사용으로만 유지 |
| 나사 구멍이 있으면 베이스 모드 불가 | **맞음**. 베이스 모드는 LW-PLA와 접착을 전제로 하므로 "일반 PLA + 나사" 방침과 충돌. 지금의 단일벽 + 리브 일반 모드는 3DLabPrint와 같은 검증된 방식 |
| 4 kg, 200시간 | **검증 안 된 값**. 부피 × 밀도 × 채움률 공식 값이라 슬라이서 결과와 다를 수 있음 |

## 3. 영향 순 개선 10가지

| 순위 | 할 일 | 근거 주제 | 우선순위 | 주요 출처 |
|---|---|---|---|---|
| 1 | **무게 기준을 다시 세우기**: `computeDesign`의 외피 밀도를 PLA 1.24로 고치고 무게를 다시 닫기. 설계 무게 약 4.4 kg(여유 10 %)으로 스파·모터·배터리 재확인. 출력물 목표 1.4~1.6 kg (노드블록·꼬리를 얇은 벽 셸로) | 사이징 4, 출력 3, 진행 P11 | 높음 | [Eclipson Pathfinder](https://www.eclipson-airplanes.com/pathfinder), [Scholz 사이징](https://www.fzt.haw-hamburg.de/pers/Scholz/HOOU/AircraftDesign_5_PreliminarySizing.pdf) |
| 2 | **리프트 추력 확보**: 4.12 kg에서 T/W 1.60, 호버 스로틀 0.62. 무게 3.5 kg 이하, 또는 모터당 최대추력 20 N 이상 모터, 또는 14" 프롭 중 택일 | VTOL | 높음 | [ArduPilot T/W 토론](https://discuss.ardupilot.org/t/recommended-thrust-to-weight-ratio-for-a-hybrid-vtol-uav/80510) |
| 3 | **요구사항 기준선 동결 + git 체크포인트**: `REQUIREMENTS.md`(합격 수치·무게 예산), `DECISIONS.md`, 새 요구는 `CHANGE_REQUESTS.md`에 쌓고 리비전 경계에서만 반영. 지금 상태 커밋, 단계마다 커밋·태그 | 진행 P2·P6, AI 3 | 높음 | [NASA SE 핸드북](https://www.nasa.gov/wp-content/uploads/2018/09/nasa_systems_engineering_handbook_0.pdf), [Anthropic 장시간 에이전트](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) |
| 4 | **에이전트 작성 구조 정리**: 파일 소유표(공용 파일은 통합 담당 1명), 모듈별 작업 폴더, 산출물에 입력 해시 도장, 오래된 산출물·문서(README의 LW-PLA 등) 자동 불합격 | AI 1·2, 진행 P9 | 높음 | [Cognition 멀티 에이전트](https://cognition.com/blog/multi-agents-working), [MAST](https://arxiv.org/pdf/2503.13657) |
| 5 | **실물로 먼저 답하기**: 인서트 보스, 날개 이음, 노드블록 시편 출력 → 무게·하중 실측. 슬라이서 CLI로 무게·시간 재산출. 호버 리그로 T0~T2 먼저 | 진행 P4, 출력 4, CAD 10, AI 4 | 높음 | [ArduPilot 쿼드플레인 제작](https://ardupilot.org/plane/docs/quadplane-building.html), [3번 다시 만든 2.5 m 출력 VTOL](https://discuss.ardupilot.org/t/3d-printed-vtol-plane/120094) |
| 6 | **구조 하중 경로 수정**: 중앙 스파 회전 고정(핀·에폭시), 뒤봉 Ø8/6 튜브, 붐 관통 볼트로 회전 방지, 외측 스파 Ø12/10 롤랩 + 소켓 삽입 50 mm 이상 | 구조 3·4·5 | 높음 | [ArduPilot 제작 팁](https://ardupilot.org/plane/docs/quadplane-tips.html), [Easy Composites 튜브](https://www.easycomposites.co.uk/learning/carbon-fibre-tubes-explained) |
| 7 | **ArduPilot 파라미터 표 갱신**: 펌웨어 버전 명시, 4.7의 `Q_A_ACC_*_MAX`(약 460, 46000 아님), 페일세이프 QRTL, `Q_M_THST_HOVER` 0.35 시작, 웨더베이닝, AM32 ESC + 양방향 DShot 노치 | VTOL | 높음 | [ArduPilot 어시스트 비행](https://ardupilot.org/plane/docs/assisted_fixed_wing_flight.html), [쿼드플레인 팁](https://ardupilot.org/plane/docs/quadplane-tips.html) |
| 8 | **AVL을 현재 형상으로 재실행**: 시위 235, 상반각 0°, 결과에 형상 해시 기록. 나선 모드 확인 후 필요하면 외측 상반각 1~2°, 워시아웃 0~1.5°로 축소 | 공력 4·5·3 | 높음 | [Selig 저Re 날개](https://m-selig.ae.illinois.edu/pubs/AnandaSukumarSelig-2015-AeroSciTech-LowReWings.pdf), [쿼드플레인 풍동 arXiv](https://arxiv.org/abs/2301.12316) |
| 9 | **인서트 보스 출력 설정**: 슬라이서 "Solid infill threshold area" 50~70 mm² 또는 보스마다 모디파이어(3 perimeter, 100 %). 가로·세로 구멍 시편으로 지름 따로 정하기, 압입 225~240 °C | 출력 2·12·13 | 높음 | [3DLabPrint PrusaSlicer](https://3dlabprint.com/faq/prusaslicer/), [CNC Kitchen 인서트](https://www.cnckitchen.com/blog/tipps-amp-tricks-fr-gewindeeinstze-im-3d-druck-3awey) |
| 10 | **붐 공진과 CAD 속도**: 붐 33 Hz 실측, 묶은 상태 FFT, 프롭 밸런싱, 필요하면 Ø25/23. CAD는 `fus_common`을 `a.cut(*tools)`로(약 13배), 중간 단계 SkipClean, 해시 캐시·병렬 빌드, 정밀 부피 계산 | 구조 2, CAD 2~5 | 높음/중간 | [IOP 드론 공진](https://iopscience.iop.org/article/10.1088/1757-899X/1009/1/012059/pdf), [OCCT 다중 컷 성능](https://occt3d.com/dev/content/performance-improvement-when-using-multiple-cut-boolean-operation-same-solid/index.html) |

## 4. 주제별 판정표

### 사이징 (C)
| 항목 | 판정 | 우선 | 권장 |
|---|---|---|---|
| 상용기 중앙값 비율을 1.8 m로 축소 | 개선 필요 | 중간 | 1.5~2.5 m 소형기 비교표, 회귀식에 외삽 경고 |
| 실속속도 기준 날개 크기 | 개선 필요 | 중간 | 순항 동력 기준 추가, 실속은 상한 제약. 시위 235 유지 |
| 날개 하중 78~95 g/dm² | 적절 | 낮음 | 상한 약 110 g/dm² 명시 |
| 무게 추정 (LW-PLA 밀도 입력) | 입력 잘못됨 | 높음 | PLA 1.24로 재계산, 4.4 kg 설계 무게 |
| 축척 효과 | 대체로 적절 | 중간 | 고정 + 면적 + 부피 항 무게식 |
| 다른 설계자 방식과 비교 | 개선 필요 | 중간 | 제약 선도, 무게 여유 10~15 % |

출처: [SEFSD WCL](https://www.sefsd.org/general-interest/wing-cube-loading-wcl/), [DLR 쿼드플레인](https://elib.dlr.de/206234/1/DLR-IB-2024-106_Geschw%C3%A4rzt.pdf), [NASA NTRS](https://ntrs.nasa.gov/api/citations/20140001088/downloads/20140001088.pdf), [uav-early-design](https://github.com/sarahyoo011725/uav-early-design)

### 공력·안정성 (B)
| 항목 | 판정 | 우선 | 권장 |
|---|---|---|---|
| 익형 SD7062 | 적절 | 낮음 | 유지 |
| 직사각형 무테이퍼 | 적절 | 낮음 | 유지 |
| 워시아웃 4° | 개선 필요 | 중간 | 0~1.5° |
| 상반각 0° | 개선 필요 | 중간 | 재해석 후 결정, FBWA 위주 시험 |
| AVL 입력이 옛 형상 | 개선 필요 | 높음 | 재실행 + 형상 해시 |
| 꼬리 용적 Vh 0.6 / Vv 0.05 | 적절 | 낮음 | 유지 |
| 꼬리 NACA 0009 불감대 | 개선 필요 | 중간 | 0009 이하 유지, 트립 검토 |
| CG 30 % MAC | 적절 | 중간 | 붐 모터 위치 조정 여유 |
| AVL+XFOIL 검증 | 적절 | 중간 | Ncrit 5·트립 극곡선 추가, 비행 로그로 보정 |
| CFD | 지금 불필요 | 낮음 | 필요 시 VSPAERO 먼저 |

출처: [UIUC/Selig](https://m-selig.ae.illinois.edu/pubs/AnandaSukumarSelig-2015-AeroSciTech-LowReWings.pdf), [arXiv 2301.12316](https://arxiv.org/abs/2301.12316)

### VTOL (C)
| 항목 | 판정 | 우선 | 권장 |
|---|---|---|---|
| 리프트 T/W (3.3 kg 기준 2.0) | 현 무게에서 부족 | 높음 | 무게 감량 또는 모터·프롭 상향 |
| 4.7 파라미터 이름·단위 변경 | 잘못될 위험 | 높음 | 버전 명시, 약 460 |
| CG 대칭 배치, X 프레임 | 적절 | 낮음 | 유지 |
| 3° 바깥 기울임 | 적절 | 중간 | 드릴 지그로 각도 고정 |
| 프롭 간격, 천이 속도 | 적절 | 낮음 | 무게 확정 후 재계산 |
| 푸셔 지면 간격 35 mm | 개선 필요 | 중간 | 50 mm 이상 |
| 페일세이프, 웨더베인, 호버 스로틀 시작값 | 개선 필요 | 중간 | 문서 권장값 반영 |
| 배터리 6S 3500 | 개선 필요 | 중간 | 6S2P 리튬이온 2차 옵션 |
| ESC | 개선 필요 | 중간 | AM32 + 양방향 DShot |
| T0~T8 시험 계획 | 적절 (일부 수정) | 중간 | 1 m 자유 호버, 게인 50 % 감소 등 |

출처: [ArduPilot 쿼드플레인 팁](https://ardupilot.org/plane/docs/quadplane-tips.html), [어시스트 비행](https://ardupilot.org/plane/docs/assisted_fixed_wing_flight.html), [T/W 토론](https://discuss.ardupilot.org/t/recommended-thrust-to-weight-ratio-for-a-hybrid-vtol-uav/80510)

### 구조 (C)
| 항목 | 판정 | 우선 | 권장 |
|---|---|---|---|
| 붐 Ø20×1 강도 | 적절 | 낮음 | 유지 |
| 붐 진동수 약 33 Hz | 개선 필요 | 높음 | 실측·FFT·노치, 필요 시 Ø25/23 |
| 붐 PLA 마찰 클램프 | 개선 필요 | 높음 | 관통 볼트·에폭시 |
| 노드블록-센터바디 비틀림 경로 | **잘못됨** | 높음 | 중앙 스파 회전 고정, 뒤봉 Ø8/6 |
| 외측 스파 Ø10×1 여유 4 % | 개선 필요 | 높음 | Ø12/10 롤랩, 삽입 50 mm |
| PLA 열·크리프 | 개선 필요 | 높음 | 밝은 색, 노드·클램프는 PETG/ASA 검토 |
| UV·피로 | 개선 필요 | 중간 | 점검 주기 |
| 일반 PLA 외피 대 LW-PLA | 개선 필요 | 중간 | 2호기에서 외피만 LW-PLA 검토 |
| 전부 나사 결합 | 개선 필요 | 중간 | 분해 이음만 나사, 나머지 접착 검토 |
| 인서트 Ø4.2·보스 | 적절 | 낮음 | 보스 지름 7.4 대 8 통일 |
| 날개 뿌리 일체 센터바디 | 적절 | 낮음 | 유지 |
| 조립 안내서의 접착 설명 | 개선 필요 | 중간 | CAD 확정 후 갱신 |

출처: [KITPLANES](https://www.kitplanes.com/design-process-cantilever-wings/), [3DLabPrint 재료](https://3dlabprint.com/faq/materials-for-3d-printing-planes/), [Fabbaloo LW-PLA](https://www.fabbaloo.com/news/3d-print-materials-count-a-field-test-of-lightweight-pla), [insertguide](https://insertguide.com/guides/why-heat-set-inserts-fail-in-3d-printed-parts/)

### 출력 (B)
| 항목 | 판정 | 우선 | 권장 |
|---|---|---|---|
| 단일벽 0.44 mm + 리브, 일반 모드 | 적절 | 낮음 | 유지 |
| 슬라이서 설정과 보스 | 개선 필요 | 높음 | 솔리드 채움 임계 면적 또는 모디파이어 |
| 출력물 질량 2.73 kg | 개선 필요 | 높음 | 1.4~1.6 kg 목표 |
| 출력 시간 197 h | 적절 (검증 필요) | 중간 | 대표 3개 슬라이스 |
| 240 mm 이하, 방향, 서포트 없음 | 적절 | 낮음 | 유지 |
| 전부 나사 | 개선 필요 | 중간 | 사용자 결정 사항 |
| 구멍 Ø4.2·깊이 6.7·보스 Ø8 | 적절 | 낮음 | 유지 |
| 모따기 1 mm, 압입 온도 | 개선 필요(경미) | 낮음 | 0.5 mm, 225~240 °C |
| 세워 뽑는 날개의 가로 구멍 | 개선 필요 | 중간 | 방향별 시편 |
| 나사 3종 규칙 | 개선 필요 | 중간 | CAD 확정 후 재점검 |

출처: [3DLabPrint PrusaSlicer](https://3dlabprint.com/faq/prusaslicer/), [Eclipson Model A](https://www.eclipson-airplanes.com/modela), [CNC Kitchen](https://www.cnckitchen.com/blog/are-our-heat-set-insert-datasheets-wrong), [Prusa 포럼 베이스 모드](https://forum.prusa3d.com/forum/original-prusa-i3-mk3s-mk3-how-do-i-print-this-printing-help/trying-to-slice-rc-plane-files-in-prusaslicer/)

### CAD 방법 (B)
| 항목 | 판정 | 우선 | 권장 |
|---|---|---|---|
| build123d 코드 CAD | 적절 | – | 유지 |
| 동체 컷 묶기 | 개선 필요 | 높음 | `a.cut(*tools)` |
| 매 불리언 후 정리 | 개선 필요 | 중간 | SkipClean, 마지막에 clean |
| 매번 검사·부피 정확도 | 개선 필요 | 중간 | 부품당 1회, 정밀 모드 |
| 캐시·병렬 | 개선 필요 | 중간 | 입력 해시 BREP 캐시, 모듈 병렬 |
| Manifold 혼용 | 겹침 검사용으로 적절 | 낮음 | 구멍 뚫기에는 이득 작음 |
| 슬라이서·출력 가능성 검사 | 빠짐 | 높음 | PrusaSlicer/Orca CLI, 벽 두께·오버행·틈새 검사 |
| 전체 STEP 340 MB | 개선 필요 | 낮음 | 옵션일 때만 생성 |

출처: [OCCT 불리언 위키](https://github.com/Open-Cascade-SAS/OCCT/wiki/boolean_operations), [OCCT 부피 오차](https://dev.opencascade.org/content/suspect-volume-properties), [Manifold](https://github.com/elalish/manifold), [OrcaSlicer CLI](https://github.com/OrcaSlicer/OrcaSlicer/discussions/8593)

### 진행 방식 (D)
| 항목 | 판정 | 우선 | 권장 |
|---|---|---|---|
| P2 요구사항 동결 없음 | **잘못됨** | 높음 | 기준선 v1 + 변경 요청 대기열 |
| P1 한 방향 순서 | 개선 필요 | 높음 | 실물·CAD 두 갈래 동시 진행 |
| P3 CAD 전 설계 확인 없음 | 개선 필요 | 높음 | 축소판 설계 검토 |
| P4 시제품·소형 시험기 없음 | 개선 필요 | 높음 | 핵심 부품 시편 |
| P6 git 관리 | 개선 필요 | 높음 | 태그, 생성물 분리 |
| P9 동시 수정 | 개선 필요 | 높음 | 모듈별 작업 폴더 |
| P11 무게 예산 확인 단계 없음 | 개선 필요 | 높음 | 출력 동결 조건에 질량 ≤ 예산 × 1.05 |
| P5·P7·P8·P10·P12 | 적절~개선 필요 | 중간 | 결정 기록, 전 결합부 iface, 첫 비행 범위 축소 |

출처: [NASA SE 핸드북](https://www.nasa.gov/wp-content/uploads/2018/09/nasa_systems_engineering_handbook_0.pdf), [싼 시험기 사례](https://discuss.ardupilot.org/t/custom-quadplane-test-platform/105925), [변경 비용](https://cenit.com/en_EN/newsroom/article/cost-risks-in-engineering-change-management.html), [Steve Blank MVP](https://steveblank.com/2013/07/22/an-mvp-is-not-a-cheaper-product-its-about-smart-learning/)

### AI 에이전트 (D)
| 항목 | 판정 | 우선 | 권장 |
|---|---|---|---|
| 같은 트리에 동시 작성 | 개선 필요 | 높음 | 쓰기는 한 줄기, 소유표 |
| 오래된 산출물·문서 | **잘못됨** | 높음 | 입력 해시, 문서 자동 생성 |
| 버전 관리·체크포인트 | **잘못됨** | 높음 | 기능마다 커밋 |
| 무게·시간 추정 미검증 | 개선 필요 | 높음 | 슬라이서 CLI, 저울 |
| 비행 안전 사람 승인 | 개선 필요 | 높음 | 사람 서명 + 물리 시험 |
| 자동 검사·독립 검토·iface | 적절 (보강) | 중간 | 검사 도구는 작성 에이전트가 못 고치게 |
| 데이터셋·웹 출처 품질 | 개선 필요 | 중간 | 중복 제거, 출처 등급 |
| 사용자 전제 검토 | 개선 필요 | 중간 | 제약별 무게·시간 비용 제시 |

출처: [Anthropic 멀티 에이전트](https://www.anthropic.com/engineering/multi-agent-research-system), [Cognition](https://cognition.com/blog/dont-build-multi-agents), [METR](https://metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/), [Claude Code 모범 사례](https://code.claude.com/docs/en/best-practices)

## 5. 출처 신뢰도 메모
- AeroFold V2 페이지는 403이라 검색 요약만 사용.
- AI 에이전트 주제의 인용 환각률, TPS-CalcBench 수치 등 3건은 원문이 아니라 검색 요약 기준.
- lobehub 같은 3순위 출처는 보조로만 사용하고, OCCT 포럼·공식 문서로 교차 확인함.
