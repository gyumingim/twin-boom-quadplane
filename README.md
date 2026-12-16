# 트윈붐 푸셔 쿼드플레인 (VTOL) 설계

3D 프린트(PLA)로 만드는 **수직이착륙 고정익** 설계 자료. 붐 두 개, 뒤쪽 추진 모터, 리프트 모터 4개, ∩ 모양 꼬리.
설계 계산 · CAD 코드 · 공력 해석 · 조립 설명서가 들어 있다.

> **설계와 해석 단계다. 실물 비행 기록은 없다.** 무게·강도는 계산 추정치이므로 첫 비행 전에 실측해야 한다.

## 먼저 볼 것

| 파일 | 내용 |
|---|---|
| `design/airframe_design.html` | **날개폭·무게를 넣으면 치수가 바뀌는 설계도.** 브라우저로 열면 된다 |
| `design/build_guide.html` | 조립 설명서 |
| [PROGRESS.md](PROGRESS.md) | 작업별 현재 상태와 확인이 필요한 항목 |
| [STATUS.md](STATUS.md) | 다른 PC 에서 이어서 하는 방법 |
| [CLAUDE.md](CLAUDE.md) | 폴더 구조와 규칙 |

기준 순서: `design/REQUIREMENTS.md` > `design/DECISIONS.md` > `airframe_design.html` 의 `computeDesign()` > CAD·해석 결과.
결과물이 위 기준과 다르면 결과물이 틀린 것이다.

## 시작하기

```bash
git clone https://github.com/gyumingim/twin-boom-quadplane.git && cd twin-boom-quadplane
python -m http.server 8000            # http://localhost:8000/design/airframe_design.html
python tools/verify.py --no-cad       # 빠른 점검
```

Windows 는 `PYTHONIOENCODING=utf-8` 을 설정한다.

CAD 를 다시 만들려면 [build123d](https://github.com/gumyr/build123d) 가 필요하고 한 시간쯤 걸린다.

```bash
cd design/cad && python build_all.py
```

`.step` 파일과 20 MB 넘는 STL 은 저장소에 없다. 위 명령으로 만들기 전에는 CAD 점검이 실패로 나올 수 있다.

## 구조

```
design/
  REQUIREMENTS.md DECISIONS.md CHANGE_REQUESTS.md   요구·결정·변경 요청
  airframe_design.html   설계 계산 (computeDesign)
  cad/                   build123d CAD 코드와 결과 (geom.py, parts_*.py, build_all.py)
  analysis/ fea/ sim/    공력(AVL/XFOIL), 구조, 비행 시뮬레이션
  shape/ sizing/         형상과 크기 결정 과정
  research/              조사 노트 (전자장비, 접착, 걸쇠 등)
images/gallery.html      산업용 VTOL 비교표
vtol_docs/vtol_dataset.json   비교에 쓴 기체 자료
tools/verify.py          점검
```

## 저장소에 없는 자료

다른 회사의 설명서·카탈로그·제품 사진(`vtol_docs/` 대부분, `mugin_docs/`, `dummy/`, `images/new/`)은 저작권 때문에 뺐다.
그래서 **`images/gallery.html` 은 글과 표만 보이고 사진은 나오지 않으며**, 문서 속 일부 링크가 끊겨 있다. 필요하면 제조사에서 받는다.

## 이어서 할 일 (자세한 목록은 PROGRESS.md)

1. 배터리 옆 손 공간, 걸쇠 제품, STM32 보드 정하기
2. 접착 시편을 출력해 틈과 겹침 길이 정하기 (`design/cad/coupons/`)
3. 저전압(21 V)에서 수직 → 수평 전환 여유가 작다. 추진 모터 조건을 다시 정해야 한다
4. 비행 제어: 폰 + STM32 구조에서 센서가 가끔 40 ms 늦는 문제. 무선을 끄는 방안의 발열·지연 측정이 남았다
5. 실물 출력 → 무게·무게중심 실측 → 프로펠러 없이 지상 점검
