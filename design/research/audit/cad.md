# 감사: CAD 방식 (build123d 코드 CAD)

작성 2026-10-04. 대상: `design/cad/` (cadlib.py, fus_common.py, parts_*.py, build_all.py, tools/). 코드는 읽기만 했고, 측정은 scratchpad에서 따로 돌렸어요.

## 요약

| # | 항목 | 판정 | 우선순위 |
|---|---|---|---|
| 1 | 도구 선택 (build123d / OpenCascade 코드 CAD) | 적절 | - |
| 2 | 구멍 · 리브 빼기 방식 (불리언 묶기) | 개선 필요 | 높음 |
| 3 | 매 불리언마다 자동 정리 (`clean`) | 개선 필요 | 중간 |
| 4 | 불리언마다 부피 · 유효성 검사, OCC 부피 정확도 | 개선 필요 | 중간 |
| 5 | 캐시와 병렬 실행 | 개선 필요 | 중간 |
| 6 | B-rep + Manifold(메시) 혼합 | 적절 (겹침 검사) / 구멍 가공에는 아직 득이 적음 | 낮음 |
| 7 | 겹치는 면 · 이음매 실패 대책 (퍼지, 살짝 옮기기) | 적절 (다듬을 여지 있음) | 낮음 |
| 8 | 다른 도구 (Fusion, OpenVSP, Onshape, FreeCAD, SDF) | 지금 방식 유지가 맞음 | 낮음 |
| 9 | 내부 구조를 CAD 리브로 만들지, 슬라이서에 맡길지 | 검토 필요 | 중간 |
| 10 | 검증 (겹침, 구멍, 드라이버 경로, 출력 가능성) | 겹침 검사는 적절, 출력 가능성 검사와 슬라이서 검증이 빠짐 | 높음 |
| 11 | AI 에이전트 작업 흐름과 문서 | 적절 (문서가 실제와 어긋남) | 낮음 |
| 12 | 내보내기 (조립 STEP 340 MB) | 개선 필요 | 낮음 |

**앞 답변 정정:** 앞 답변에서 "구멍을 하나씩 빼고 있어요"라고 했는데, 이건 일부만 맞아요. 날개 · 노드 · 보조익(`parts_wing.py` 319·322·415·421·471행)은 이미 도구를 모은 뒤 한 번에 빼요. 하나씩 빼는 곳은 동체 공용 함수 `fus_common.cut()`이에요. 또 "Manifold로 옮기면 훨씬 빠르다"는 말은 불리언 계산만 보면 맞아요. 하지만 STEP을 메시로 바꾸는 시간이 더 커서, 전체 시간은 생각보다 덜 줄어요 (6번 참고).

---

## 측정 (scratchpad 벤치마크, build123d 0.11.1, manifold3d 3.5.4, 16코어)

시험 형상: 날개 단면 로프트(B-spline, 시위 235, 길이 240) 껍질 + Ø4.2 원기둥 24개.

| 방식 | 시간 | 비고 |
|---|---|---|
| 하나씩 빼기 (매번 clean) | 1.62 s | |
| 하나씩 빼기 + `SkipClean` | 1.19 s | |
| 하나씩 + 매번 `volume` · `is_valid` (= `fus_common.cut` 방식) | **6.30 s** | 가장 느림 |
| 도구 합치기(`fuse_all`) 후 한 번 빼기 (= 날개 방식) | 0.53 s | |
| `shell.cut(*tools)` 한 번 (도구 목록 그대로) | 0.47 s | |
| `shell.cut(*tools)` + `SkipClean` | 0.38 s | |
| Manifold: STL 변환 0.44 s + 불리언 0.04 s | 0.48 s | 불리언만 보면 10배 빠르지만 변환 시간이 큼 |

**부피 정확도** (같은 형상의 부피를 세 가지 방법으로 계산):

| 형상 | OCC 기본 `volume` | OCC 정밀 (Eps 1e-6) | 메시 (Manifold) |
|---|---|---|---|
| 매끈한 로프트 (시험용) | 840 405 | 1 054 025 | 1 036 409 (**기본값이 약 20 % 작음**) |
| 실제 `fus_shell_s2` | 106 532 | 104 225 | 103 935 (+2.2 %) |
| 실제 `fus_shell_s3` | 77 156 | 79 061 | 79 028 (−2.4 %) |
| 실제 날개 구간 (ruled 로프트) | 971 698 | 975 344 | 964 268 (차이 < 1 %) |

---

## 1. 도구 선택: build123d / OpenCascade 코드 CAD

- **우리가 한 것:** Fusion 없이 build123d로 기체 전체를 코드로 만들어요. `computeDesign` 결과(geom JSON)를 읽어서 다시 만들고, 여러 AI 에이전트가 모듈을 나눠 맡아요.
- **출처:**
  - CadQuery와 build123d는 FreeCAD와 상용 CAD가 쓰는 B-rep 커널(OpenCascade) 위에서 돌아요. 그래서 정확한 곡면과 진짜 필렛을 만들 수 있어요. 메시 기반인 OpenSCAD보다 날개 같은 자유곡면에 맞아요. ([grandpacad 비교](https://grandpacad.com/en/blog/openscad-vs-cadquery-vs-build123d), [HN 토론](https://news.ycombinator.com/item?id=41548945))
  - 같은 비교에서 LLM이 build123d를 쓸 때 코드 오류가 OpenSCAD보다 3~4배 많았어요. 그래서 실행하고 검사하는 반복 루프가 필요해요. ([grandpacad](https://grandpacad.com/en/blog/openscad-vs-cadquery-vs-build123d))
  - AI 에이전트용 CAD 도구들도 build123d를 쓰고, "코드 → 실행 → 치수 측정 · 간섭 검사 → 그림 → 수정" 루프를 기본 구조로 써요. ([cad-khana](https://github.com/cyberchitta/cad-khana), [maker-agent](https://github.com/Anthonyhangprinter/maker-agent), [agentcad](https://agentcad.dev/), [mcp-build123d](https://github.com/Casys-AI/mcp-build123d))
- **판정: 적절.** 설계값을 바꾸면 기체 전체를 다시 만들 수 있고(`--b 2000`), 에이전트가 다루기에도 GUI CAD보다 코드 CAD가 맞아요.
- **권장:** 유지. 아래 2~5번으로 속도 문제만 고치면 돼요.

## 2. 구멍 · 리브 빼기 방식 (불리언 묶기) — 우선순위 높음

- **우리가 한 것:**
  - 날개 · 노드는 `fuse_all(tools)`로 도구를 하나씩 합친 다음 한 번에 빼요. 거의 맞는 방식이에요.
  - 동체 공용 함수 `fus_common.cut(a, *bs)`는 도구를 **하나씩** 빼요. 그리고 뺄 때마다 `a.volume`, `r.volume`, `is_valid`를 계산해요.
- **출처:**
  - OCCT 포럼: 원기둥 96개를 하나씩 빼면 120초, 한 덩어리로 모아 한 번에 빼면 14초였어요. ([OCCT 포럼](https://occt3d.com/dev/content/performance-improvement-when-using-multiple-cut-boolean-operation-same-solid/index.html))
  - OCCT 불리언은 인자와 도구를 여러 개 받아요. 도구끼리 겹쳐도 General Fuse 기반이라 처리돼요. 병렬 실행(`SetRunParallel`)과 OBB(`SetUseOBB`) 옵션도 있어요. ([OCCT Wiki: Boolean operations](https://github.com/Open-Cascade-SAS/OCCT/wiki/boolean_operations), [BRepAlgoAPI_Cut](https://dev.opencascade.org/doc/refman/html/class_b_rep_algo_a_p_i___cut.html))
  - CadQuery 쪽 조언도 같아요. "불리언은 느리니 반복문 안에서 하지 말 것", 구멍은 `pushPoints`로 한 번에 만들 것. ([CadQuery 그룹](https://groups.google.com/g/cadquery/c/fXLs8XdIXXk), [CadQuery 예제](https://cadquery.readthedocs.io/en/latest/examples.html))
  - build123d 팁: 합치기는 모아서 한 번만, 평면 판의 구멍은 3D 불리언 대신 구멍 난 면(`make_face` + 구멍 와이어)을 한 번 돌출하는 게 빨라요. ([build123d 스킬 팁](https://lobehub.com/skills/helmecke-dotfiles-build123d))
  - 원인: B-spline 곡면이 들어간 불리언은 교차 계산(엣지·면 극값 찾기)이 시간의 대부분(약 89 %)을 차지해요. 원기둥끼리의 교차도 느린 경우가 알려져 있어요. ([OCCT 성능 토론](https://dev.opencascade.org/content/performance-boolean-operations), [원기둥 불리언 느림](https://dev.opencascade.org/content/performance-issues-cylinders-new-boolean-operations-690))
  - build123d `Shape.cut(*to_cut)`는 도구 목록을 `SetTools` 한 번에 넘기고, 이미 `SetRunParallel(True)`를 켜요 (설치된 0.11.1 `topology/shape_core.py` 2474~2545행에서 확인).
- **측정:** `fus_common.cut` 방식은 6.3초, `shell.cut(*tools)`는 0.47초였어요. **약 13배 차이**예요. `fuse_all` 후 빼기(0.53초)와 목록 한 번 빼기(0.47초)는 비슷해요.
- **판정: 개선 필요.** 날개는 괜찮고, 동체 경로가 느려요.
- **권장:**
  1. `fus_common.cut(a, *bs)`를 `r = a.cut(*[b for b in bs if b is not None])` 한 번으로 바꾸기. 실패할 때만(결과가 무효이거나 부피가 늘 때) 지금의 퍼지 → 하나씩 → 살짝 옮기기 순서로 넘어가기.
  2. `fuse_all`도 `Solid.fuse(*rest)` 한 번이나 그냥 `cut(*tools)`로 바꾸기. 도구를 미리 합칠 필요가 없어요.
  3. 판 모양 부품(방화벽, FC 판, 해치)은 구멍 와이어가 들어간 면을 한 번 돌출하기.

## 3. 매 불리언마다 자동 정리 (`clean`) — 우선순위 중간

- **우리가 한 것:** build123d 기본값으로, 불리언을 할 때마다 `ShapeUpgrade_UnifySameDomain`(같은 면 합치기)이 돌아요. 게다가 `fus_common.fuse()`는 끝에 `clean()`을 한 번 더 불러요.
- **출처:** build123d 연산은 기본으로 `clean=True`이고, 이건 "불필요한 내부 구조를 지우는" 단계예요. 문서는 정리를 마지막에 한 번만 하라고 권해요. ([build123d Operations](https://build123d.readthedocs.io/en/latest/operations.html), [build123d 팁](https://lobehub.com/skills/helmecke-dotfiles-build123d))
- **측정:** 하나씩 빼기는 1.62초에서 `SkipClean`으로 1.19초가 됐고, 한 번 빼기는 0.47초에서 0.38초가 됐어요 (약 20~25 % 단축).
- **판정: 개선 필요.**
- **권장:** 중간 단계 불리언은 `with SkipClean():` 안에서 하고, 부품이 끝났을 때 `clean()`을 한 번만 부르기.

## 4. 불리언마다 부피 · 유효성 검사, OCC 부피 정확도 — 우선순위 중간

- **우리가 한 것:**
  - `fus_common.cut/fuse`는 도구 하나를 뺄 때마다 `volume`(OCC 적분)과 `is_valid`(BRepCheck)를 계산해서 실패를 찾아요.
  - `tools/mass_cg.py` 137행은 `BRepGProp.VolumeProperties_s(shape, props)`를 기본 정밀도로 불러서 질량과 무게중심을 내요.
- **출처:**
  - OCCT `VolumeProperties`의 기본 계산은 B-spline 면에서 오차가 커요. 오차 한계(Eps)를 주는 버전이나 `VolumePropertiesGK`를 쓰라고 권해요. ([OCCT 포럼: Suspect Volume Properties](https://dev.opencascade.org/content/suspect-volume-properties), [Incorrect volume calculation](https://occt3d.com/dev/content/incorrect-volume-calculation-and-classification/index.html), [BRepGProp 문서](https://dev.opencascade.org/doc/occt-7.3.0/refman/html/class_b_rep_g_prop.html))
- **측정:** 매끈한 로프트에서는 기본값이 정밀값보다 **약 20 %** 작았어요. 실제 동체 껍질은 ±2.4 % 정도 틀렸어요. 같은 시험에서 `SkipClean` 결과의 부피는 87 893, clean 결과는 90 632로 나왔지만, 메시로 재면 둘 다 약 95 840이었어요. 그러니 지금 로그에 찍히는 "cut 전후 부피 계산 불일치" 경고는 **적분 오차 때문에 생긴 가짜일 수 있어요**.
- **판정: 개선 필요.** 날개와 동체는 오차가 작아서 무게 예산에는 큰 영향이 없어요(±2 %). 하지만 실패 검사의 기준이 흔들려요.
- **권장:**
  1. 검사는 도구마다 하지 말고 결과에 대해 한 번만 하기 (`is_valid` 한 번, 메시가 닫혀 있는지 한 번).
  2. 부피를 비교할 때는 `VolumeProperties_s(s.wrapped, g, 1e-6, False)` 같은 정밀 버전이나 Manifold 메시 부피(`to_manifold(...).volume()`)를 쓰기.
  3. `mass_cg.py`도 같은 정밀 버전으로 바꾸기. 고칠 곳은 한 줄이에요.

## 5. 캐시와 병렬 실행 — 우선순위 중간

- **우리가 한 것:**
  - geom JSON 캐시가 있어요.
  - 동체 BREP 캐시는 `--reuse-fus`를 **직접 켜야** 쓰여요.
  - `build_all.py`는 모듈 5개를 차례로 실행해요 (`subprocess.run`을 하나씩). 동체만 약 20분 걸려요.
- **출처:**
  - build123d 문서와 팁은 "계산이 큰 형상은 캐시하라"고 권해요. ([build123d 팁](https://lobehub.com/skills/helmecke-dotfiles-build123d))
  - build123d 형상은 BinTools 기반으로 pickle이 돼요. 그래서 multiprocessing이나 캐시에 쓸 수 있어요. 단, 이력(history)이 붙은 형상은 예외예요. ([build123d #1478](https://github.com/gumyr/build123d/issues/1478))
  - OCCT 불리언 내부 병렬화는 불리언 하나 안에서만 효과가 있어요. 그래서 서로 무관한 부품은 프로세스로 나눠 돌리는 게 일반적이에요. ([OCCT Parallelizing BOPs](https://dev.opencascade.org/index.php?q=node%2F718), [CadQuery 동시 실행](https://groups.google.com/g/cadquery/c/zaJ-hUKwKmY))
- **판정: 개선 필요.**
- **권장:**
  1. **입력 해시 캐시:** 각 부품 함수에 (geom 값 + 관련 소스 파일 해시 + 상수)로 키를 만들고, `out/cache/<module>/<part>-<hash>.brep`가 있으면 불러오기. 그러면 `--reuse-fus`를 손으로 켤 필요가 없어지고, 안 바뀐 부품은 자동으로 건너뛰어요.
  2. **모듈 병렬 실행:** wing, nodes, tail, small은 서로 독립이에요. `subprocess.Popen` 4~5개를 동시에 띄우면 16코어에서 전체 시간이 대략 가장 느린 모듈(동체) 시간으로 줄어요. 동체 안에서도 껍질 s0~s3은 서로 독립이라 병렬로 돌릴 수 있어요.

## 6. B-rep + Manifold(메시) 혼합 — 우선순위 낮음

- **우리가 한 것:** `cadlib.to_manifold()`로 STEP을 STL로 바꾸고 Manifold로 넘겨서, 부품끼리 겹침을 검사해요 (bbox로 먼저 거르고 47쌍만 계산). 구멍 가공은 OCC로 해요.
- **출처:**
  - Manifold는 결과가 항상 닫힌 메시로 나오는 걸 보장하고 병렬로 계산해요. OpenSCAD는 2025년 8월에 Manifold를 기본 엔진으로 바꿨고, CGAL보다 수십~수백 배 빨라졌어요. Blender와 BRL-CAD도 써요. ([Manifold GitHub](https://github.com/elalish/manifold), [OpenSCAD 메일링](https://lists.openscad.org/empathy/thread/TMJEJCZINIJNYJX2YF7IDNBAPQY66KIF), [Manifold 성능](https://elalish.blogspot.com/2022/03/manifold-performance.html))
  - CadQuery 관리자도 요소가 아주 많은 불리언에는 "다른(CSG/메시) 커널이 필요하다"고 했어요. ([CadQuery #1686](https://github.com/CadQuery/cadquery/discussions/1686))
  - 불리언 라이브러리 비교 ([MeshLib 비교](https://meshlib.io/blog/comparing-3d-boolean-libraries/), [MeshLib: Manifold 대안](https://meshlib.io/blog/manifold-alternative-for-3d-boolean-operations/))
- **측정:** 불리언은 0.04초로 OCC(0.38~0.47초)보다 약 10배 빨라요. 하지만 STEP을 STL로 바꾸는 데 0.44초가 걸려서 **전체 시간은 OCC 한 번 빼기와 비슷해요.**
- **판정:** 겹침 검사에 쓰는 건 **적절**해요. 구멍 가공까지 옮기는 건 2~5번을 고친 뒤에는 **얻는 게 적어요**. 게다가 STEP에서 구멍이 빠지고, Ø4.2 인서트 구멍 정밀도를 메시 허용오차에 맡기게 돼요.
- **권장:**
  1. 지금처럼 검사용으로만 쓰기.
  2. 2~5번 이후에도 동체 분할이나 구멍이 병목이면, 그때 "STL 전용 형상(분할선, 인서트 구멍)만 Manifold로" 하는 방식을 시험하기.
  3. `to_manifold`는 임시 STL 파일을 쓰는 대신 `shape.tessellate(tol)`에서 배열을 바로 받아 넘기면 변환 시간이 줄어요.

## 7. 겹치는 면 · 이음매 실패 대책 — 우선순위 낮음

- **우리가 한 것:** 결과가 무효이거나 부피가 늘면 퍼지 cut(1e-3)을 시도하고, 그래도 안 되면 도구를 0.013 mm 옮겨서 다시 빼요.
- **출처:**
  - OCCT는 겹치는 면에 퍼지 값(`SetFuzzyValue`)을 권해요. 면이 완전히 또는 부분적으로 겹칠 때는 Glue 옵션을 쓰면 최대 90 % 빨라져요(진짜 교차가 없을 때만). ([OCCT Boolean 문서](https://dev.opencascade.org/doc/occt-7.4.0/overview/html/occt_user_guides__boolean_operations.html), [Gluing 포럼](https://dev.opencascade.org/content/gluing-options-boolean-component))
  - 두 형상의 이음매(seam)가 같은 자리에 있으면 cut이 실패하는 사례가 알려져 있어요. ([OCCT 포럼](https://dev.opencascade.org/content/brepalgoapicut-fails-when-seams-two-objects-are-exactly-same-place))
- **판정: 적절.** 실무에서 쓰는 우회책과 같아요.
- **권장:**
  1. 도구가 겉면과 정확히 같은 면에서 끝나지 않게 하기 (이미 `OVERSHOOT`로 하고 있어요).
  2. 원기둥 이음매 각도를 B-spline 이음매와 다르게 돌려 두기.
  3. 퍼지를 첫 시도부터 한 번에 묶은 cut에 같이 주는 것도 검토하기.

## 8. 다른 도구 (Fusion, OpenVSP, Onshape FeatureScript, FreeCAD, SDF) — 우선순위 낮음

| 도구 | 출처 요지 | 우리에게 맞는지 |
|---|---|---|
| Fusion 360 | 취미 RC 설계자 다수(Tom Stanton, rccad2vr, Flite Test)가 써요. 통짜 솔리드를 만든 뒤 리브 · 외피 · 스파로 자르는 방식이에요 ([Flite Test](https://www.flitetest.com/articles/how-to-design-an-aircraft-using-fusion-360), [rccad2vr](https://www.rccad2vr.com/rc-airplane-design-build-episodes/design-rc-airplane-wings-in-fusion-360-part2), [Hackaday](https://hackaday.com/2022/08/26/a-guide-to-3d-printing-model-aircraft-wings/)) | 손으로 다듬기엔 좋아요. 하지만 AI 에이전트가 자동으로 다시 만들 수 없어요. **최종 STEP 확인용으로만 쓰기** |
| OpenVSP → STEP | 공력 형상을 OpenVSP에서 만들고 STEP으로 CAD에 넘겨 내부 구조를 붙이는 흐름이 일반적이에요. Python API가 있어요 ([AeroEd](https://www.aeroed.ai/projects/parametric-uav-design/), [OpenVSP 파일](https://openvsp.org/wiki/doku.php?id=files), [OpenVSP 그룹](https://groups.google.com/g/openvsp/c/vYSXrEaHqFM)) | 우리는 이미 geom JSON 하나로 AVL과 CAD를 맞추고 있어요. 바꿀 이유가 적어요. 다만 VSPAERO나 항력 계산이 필요해지면 OpenVSP 모델을 **같은 geom JSON에서** 만들기 |
| Onshape FeatureScript | 에어포일 커스텀 기능이 여러 개 있어요 ([Onshape 블로그](https://www.onshape.com/en/blog/streamlining-airfoil-design-custom-features), [FeatureScript 목록](https://github.com/dcowden/featurescript)) | 클라우드라서 로컬 에이전트 루프에 맞지 않아요 |
| FreeCAD | 같은 OpenCascade 커널이에요 ([비교 기사](https://threadmoat.com/insights/free-cad-software)) | 속도 이득이 없어요 |
| SDF · implicit (nTop, Python sdf) | 격자(lattice) · TPMS 내부 구조에 강해요. 정확한 B-rep 구멍이나 STEP은 약해요 ([nTop](https://www.ntop.com/resources/product-updates/codereps-a-better-way-to-communicate/), [arXiv 2509.15562](https://arxiv.org/pdf/2509.15562)) | 인서트 구멍과 나사 이음이 많은 우리 설계에는 맞지 않아요 |

- **판정:** 지금 방식을 유지하는 게 맞아요.
- **권장:** 바꾸지 않기.

## 9. 내부 구조를 CAD 리브로 만들지, 슬라이서에 맡길지 — 우선순위 중간

- **우리가 한 것:** 외피를 0.42~0.5 mm 한 겹 PLA로 하고, 내부 리브를 CAD로 만들어요 (`out.cut(cav.cut(fuse_all(keep)))`). 리브 하나하나가 큰 B-spline 불리언 비용이에요.
- **출처:**
  - Tom Stanton은 Fusion에서 대각 격자 리브를 만들고, 리브를 사분면으로 나눠 **베이스 모드 한 줄 출력**이 되게 했어요. ([Hackaday](https://hackaday.com/2022/08/26/a-guide-to-3d-printing-model-aircraft-wings/))
  - PlanePrint와 글라이더 제작자들은 리브를 CAD로 만들지 않고 **슬라이서의 gyroid 채우기**(0.4 mm 노즐에서 약 4~15 %)를 내부 구조로 써요. ([PlanePrint](https://www.planeprint.com/print), [ALTius 슬라이서 글](https://medium.com/@tiberiu.atudorei/part-vi-slicers-for-gliders-or-the-good-the-bad-and-the-ugly-c9fe86409b87), [Prusa 포럼](https://forum.prusa3d.com/forum/prusaslicer/gyroid-infill-without-perimeters/))
- **판정: 검토 필요.** 슬라이서 채우기로 가면 CAD 불리언이 크게 줄고, 무게도 슬라이서에서 바로 조절할 수 있어요. 대신 인서트 보스 주변은 따로 보강(모디파이어 메시나 CAD 보스)해야 해요.
- **권장:** 날개 구간 하나를 두 가지로 출력해서 비교하기. (a) 지금 CAD 리브, (b) 외피 + 스파 튜브 + 인서트 보스만 CAD로 만들고 나머지는 gyroid 5~8 %. 무게, 비틀림 강성, 출력 시간을 비교해요. 이건 구조 · 출력 감사와 함께 정해야 해요.

## 10. 검증 — 우선순위 높음

- **우리가 한 것** (적절한 부분):
  - Manifold 겹침 검사 (bbox로 먼저 거름)
  - 구멍 지름을 점으로 찍어 보는 검사 (79개 모두 통과)
  - 베드 크기 검사
  - `screw_audit.py`, `driver_path_check.py` (80 mm 드라이버 경로)
  - OML 돌출 검사, 조립 그림
  - 출력 무게와 시간은 `부피 × 밀도 × 채움률` 같은 **경험식**으로 내요 (`build_all.py` 574행 `est_time_h`).
- **출처:**
  - 에이전트 CAD 도구들은 "결정론적 검사 관문(간섭 · 여유 · 주장 검사) + 그림"을 표준으로 써요. ([cad-khana](https://github.com/cyberchitta/cad-khana), [maker-agent](https://github.com/Anthonyhangprinter/maker-agent))
  - 슬라이서는 명령줄로 자동 실행할 수 있어요. 결과 G-code에 실제 출력 시간과 필라멘트 무게가 나와요. ([PrusaSlicer CLI](https://github.com/prusa3d/prusaslicer), [OrcaSlicer CLI](https://github.com/OrcaSlicer/OrcaSlicer/discussions/8593))
  - Arachne 벽 생성기는 최소 크기(기본 압출폭의 25 %)보다 작은 부분을 빼먹을 수 있어요. 노즐 지름 근처의 얇은 벽에서는 아주 짧은 이동이 많이 생겨요. ([Prusa 도움말](https://help.prusa3d.com/article/layers-and-perimeters_1748), [PrusaSlicer #11807](https://github.com/prusa3d/PrusaSlicer/issues/11807), [Tom's 3D](https://toms3d.org/2022/07/28/arachne-in-prusaslicer-0-4mm-nozzles-just-became-obsolete/))
  - 벽 두께는 면마다 안쪽으로 광선을 쏴서 재고, 오버행은 면 각도를 넓이로 가중해서 따져요 (trimesh). ([DEV 글](https://dev.to/zeal3d/stop-emailing-broken-stls-to-your-manufacturer-automate-the-pre-flight-check-4iel), [trimesh #1899](https://github.com/mikedh/trimesh/issues/1899), [PySLM 오버행](https://lukeparry.uk/finding-overhangs-3dprinting-pyslm/))
- **판정:** 겹침 · 나사 검사는 **적절**해요. **출력 가능성 검사와 슬라이서 검증이 빠져서 개선 필요**해요. 지금 "약 4 kg / 약 200시간"은 경험식이라 실제와 많이 다를 수 있어요.
- **권장:**
  1. **슬라이서 CLI 단계 추가 (높음):** `build_all.py` 끝에서 PrusaSlicer나 OrcaSlicer CLI로 모든 STL을 실제 프로파일(PLA, 0.4 노즐, 벽 · 채움 설정)로 썰고, G-code에서 시간과 무게를 읽어 `print_list.html`에 넣기. 0.42~0.5 mm 한 겹 벽이 실제로 한 줄로 나오는지도 이 단계에서 확인돼요.
  2. **출력 가능성 검사 (중간):** trimesh로 최소 벽 두께(< 0.8 mm인 곳 중 의도하지 않은 곳), 지지대 없는 오버행(> 45°), 섬처럼 떠 있는 부분을 검사하기.
  3. **움직이는 면의 여유 (중간):** 지금은 겹침(부피)만 봐요. 보조익 · 승강타는 최소 거리(`BRepExtrema_DistShapeShape`나 메시 거리)와 타면을 끝까지 꺾었을 때의 여유도 검사하기. 지금 가장 좁은 곳이 `ail_R2`의 0.2 mm예요.

## 11. AI 에이전트 작업 흐름과 문서 — 우선순위 낮음

- **우리가 한 것:** 모듈마다 에이전트가 나눠 맡고, 경계는 `iface_wing_fus.py`, `iface_wing_node.py` 같은 인터페이스 파일로 맞춰요. 검사는 `build_all.py`가 모아서 해요.
- **출처:** 에이전트 CAD는 "주장(assertion)을 선언하고 → 검사 결과 JSON → 수정" 흐름이 안정적이에요. ([cad-khana](https://github.com/cyberchitta/cad-khana), [arXiv 2605.17448](https://arxiv.org/pdf/2605.17448))
- **판정: 적절.** 다만 `README.md`가 아직 "외피 = LW-PLA"라고 적혀 있어요. REV2 E항(전부 일반 PLA)과 어긋나요. 에이전트가 여럿이면 이렇게 문서가 실제와 쉽게 어긋나요.
- **권장:** README를 REV2에 맞게 고치기. `build_all.py`가 README의 핵심 규칙(재료, 나사 길이)을 manifest와 비교하는 검사를 하나 넣기.

## 12. 내보내기 — 우선순위 낮음

- **우리가 한 것:** 매번 조립 STEP(약 340 MB, 색 포함)을 내보내요. STL은 허용오차 `stl_tol`로 내보내요.
- **출처:** 내보내기 허용오차가 작을수록 느려져요. 무거운 조립품은 복사본 대신 참조(`copy.copy`)로 만들면 시간과 크기가 줄어요. ([build123d 팁](https://lobehub.com/skills/helmecke-dotfiles-build123d), [build123d Assemblies](https://build123d.readthedocs.io/en/latest/assemblies.html))
- **판정: 개선 필요.**
- **권장:** 조립 STEP은 `--step-assembly`를 줄 때만 만들기. 평소 확인은 부품별 STEP과 glTF/STL 그림으로 하기.

---

## 바로 적용할 순서 (결과물은 같고 시간만 줄어요)

1. `fus_common.cut/fuse`: 한 번에 묶은 불리언으로 바꾸고, 도구마다 하던 부피 · 유효성 검사를 빼기. 실패할 때만 지금의 대체 경로를 쓰기. 측정상 이 경로가 약 13배 빨라져요.
2. 중간 단계는 `SkipClean`으로, 부품이 끝날 때 `clean()` 한 번.
3. 입력 해시 BREP 캐시를 자동으로 쓰고, 모듈 4~5개를 병렬로 실행하기.
4. 부피 계산은 Eps를 준 정밀 버전으로 (`mass_cg.py`와 cut 검사).
5. 슬라이서 CLI로 실제 무게 · 시간 · 한 겹 벽을 검증하기.
