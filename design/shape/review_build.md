# SHAPE.md 제작·구조 리뷰 (2026-10-04)

검토 대상: `design/shape/SHAPE.md`(2026-10-04 21:47). 리뷰 담당이라 SHAPE.md는 고치지 않았다.
기준: CONFIRMED 사항(날개 조각만 세워서 대각 배치, 나머지 부품은 240×240×240·대각 금지, 사용자 지시 "다른 부품은 240해야할듯"), `REQUIREMENTS.md` "출력·체결", `CHANGE_REQUESTS.md` 사용자 정정 2~4.
읽은 코드(읽기 전용): `design/cad/geom.py`, `design/cad/geom_1800.json`(입력이 낡음: m5015, Vs 10.1), `design/cad/fus_common.py`, `design/cad/cadlib.py`, `design/cad/build_all.py`, `design/shape/draw_shape.py`.

## 0. 결론

형상 규칙의 큰 틀(비율 규칙, 3D 후류 규칙, 조건부 팔 길이)은 쓸 만하다. 하지만 아래 **치명 4건**은 지금 상태로는 출력하거나 조립할 수 없다. 크기 스윕 전에 고쳐야 한다.

| # | 등급 | 한 줄 요약 | 위치 |
|---|---|---|---|
| C1 | 치명 | "중앙 몸체 = 날개 뿌리 + 동체 한 조각, 폭 방향으로만 3조각"은 240 비대각 한계에 들어가지 않는다 | SHAPE.md:24, 61, 142 |
| C2 | 치명 | 해치 길이가 323 mm(b 1800)~471 mm(b 2800)라서 240을 넘는다 | SHAPE.md:64 |
| C3 | 치명 | 붐 OD 규칙이 구매 모터 마운트 클램프 크기와 강도 계산을 무시한다(Ø35 등). 붐 길이 1.36~1.87 m는 1 m 기본 재고로 살 수 없다 | SHAPE.md:84, 133 |
| C4 | 치명 | 붐 관통 볼트(CR rev3 1번)는 M3×20으로는 OD 약 15 mm까지만 된다. 붐 고정 규칙이 없다 | SHAPE.md:85, CHANGE_REQUESTS.md "CAD rev3" 1 |
| M1~M9 | 중요 | 동체 높이 한계(b ≈ 2800), 핀 조각 수, 대각 여유 상수 불일치, 돌출물(GPS 마스트·혼), 자석 해치, 방화벽 열, 스파 길이, 붐 위 2 mm 틈, 분할선 금지 구역 | 2장 |
| m1~m5 | 경미 | 좌표 원점, 워시아웃 누락, 고정 mm 상수, 순환 의존, 추력선 높이 | 3장 |

---

## 1. 치명 (스윕 전에 고칠 것)

### C1. 중앙 몸체를 "한 조각"으로 정의할 수 없다 → 3가지 부품으로 나눈다
- SHAPE.md:24는 중앙 몸체를 "붐 사이 날개 + 동체 윗부분을 이은 몸체"로 정의한다. SHAPE.md:142와 `draw_shape.py:165`는 조각 수를 `ceil(2·yb/235)`(폭 방향 분할만)로 센다.
- 그러면 가운데 조각(y −107~+107, b 1800)에 동체 + 날개 뿌리 + 새들이 같이 들어간다. 이 조각의 x 길이는 새들 시작(LE − 0.6c = −144)부터 TE(240)까지 **최소 1.6c = 384 mm**다. 240 비대각 한계를 넘는다.
  - 날개 조각처럼 대각으로 놓아도 (384 + t)/√2 > 250이다. 아래에 동체가 붙어 있어 세워서 출력할 수도 없다.
  - 그래서 "날개 조각" 예외로도 살릴 수 없다.
- 고칠 내용(규칙으로 적기):
  1. **중앙익 C** = 붐 사이 날개(−yb ~ +yb)를 **날개 조각**으로 둔다. 세워서 대각 배치, 조각 높이 ≤ 235, `ceil(2yb/235)`조각. 동체 윗면(z = H/2)에 얹는다(고익).
  2. **동체 포드 F** = x 방향으로만 자른다(조각 ≤ 235, 비대각). 새들 페어링과 뿌리 오목 필렛(R-C3)은 **동체 조각 쪽에 붙인다**. 필렛을 날개 조각에 붙이면 대각 발자국의 두께 t가 커지고, 세워 출력할 때 뿌리 끝이 오버행이 된다.
  3. 둘을 잇는 나사는 **동체 안에서 위로 날개 아랫면 인서트에** 꽂는다(M3×12, 일직선). 현재 computeDesign의 날개 고정 볼트 x = LE + 0.12c, LE + 0.70c, y = ±0.3W(gather_rules.md 2장 "날개 고정 볼트")를 그대로 쓴다.
- 이 변경은 DECISIONS.md "날개 뿌리 + 동체 일체(중앙 몸체)"와 충돌한다. "일체"를 "한 출력물"이 아니라 "**매끈하게 이어 보이고 나사로 단단히 묶인 조립체**"로 바꿔야 한다. SHAPE.md가 정할 일이 아니므로, **사용자 확인 후 CHANGE_REQUESTS.md에 올릴 것**을 권한다.
  - 참고: 현재 CAD도 실제로는 이렇게 나눠져 있다. 동체 `centre_stub`(parts_fus_shell.py:213)과 중앙익 `centre_part`(parts_wing.py:293)가 따로다.
- 조각 수 표(SHAPE.md:142)는 "동체 n_F / 중앙익 n_C / 바깥 날개 n_O×2 / 해치 n_H / 수평판 n_S / 핀 n_V×2"로 바꾼다.

### C2. 해치가 240보다 길다
- R-C4: x_N + 0.2·L_f ~ LE − 0.15c 범위다.
  - b 1800, c 240: −359 ~ −36 → **323 mm**
  - b 2800: −507 ~ −36 → **471 mm**
- 해치는 날개 조각이 아니므로 240 비대각 한계에 걸린다. 곡면이라 길이 방향으로 세워도 높이가 323이다.
- 고칠 규칙:
  - **해치 하나 = 동체 조각 하나의 지붕**으로 둔다. x 범위는 [cut_k + 20, cut_{k+1} − 20]이다(조각 이음 겹침·인서트 패드 자리 20 mm). 길이는 ≤ 195다.
  - 배터리 베이가 이보다 길면 해치를 2장으로 한다. 현재 CAD도 해치 a/b 2장이다(fus_common.py:827).
  - 해치 가장자리가 동체 분할선과 겹치지 않게 한다. 분할선 위 해치는 이음 랩(lap)이 들어갈 자리가 없어 약하다.

### C3. 붐 튜브: 클램프 호환 크기, 강도, 재고 길이
- **OD 집합**: R-B3의 {20, 22, 25, 28, 30, 35, 40}은 구매품 리프트 모터 마운트(튜브 클램프) 크기와 맞지 않는다.
  - 시판 알루미늄 튜브 클램프는 주로 12/16/20/22/25/30 mm다([RJXHOBBY](https://www.rjxhobby.com/rjx-1set-12-16-20-22-25-30mm-3k-carbon-fiber-tube-clamp-motor-mount-fixture-clip-holder-bracket-for-rc-model-aircraft-quadcopter), [insightfpv](https://insightfpv.com/products/10sets-12mm-16mm-20mm-22mm-25mm-cnc-aluminium-tube-clamp-motor-mount-fixture-clip-holder-for-multi-axis-fixed-wing-aircraft)).
  - T-MOTOR MN501-S용 501-X 계열도 25/30 mm 클램프다([T-MOTOR 501-X](https://store.tmotor.com/product/501-x-standard-integrated-propulsion.html)).
  - 따라서 b 2800의 **Ø35는 마운트를 살 수 없다**(SHAPE.md:133).
  - 고칠 규칙: `OD ∈ {20, 22, 25, 30}`(가능하면 25/30). 30을 넘어야 하면 b를 줄이거나 붐을 두 겹으로 한다(→ [확인 필요]).
- **강도 하한**: 0.012·b는 지금 computeDesign보다 약하다. 낡은 캐시지만 b 1800에서 computeDesign은 Ø25×23을 골랐다(geom_1800.json `boom.OD 25`, `fn 27.2 Hz`, `nHov 56`).
  - SHAPE는 Ø22를 고른다. 팔은 더 길고(d 490 vs 470) 프롭은 더 크다(17″ vs 15″). 그래서 붐 굽힘·1P 진동 여유가 줄어든다.
  - 고칠 규칙: `OD = 집합에서 max(0.012b, computeDesign 강도·진동 최소 OD) 이상인 가장 작은 값`. 0.012b는 하한일 뿐 결정값이 아니라고 적는다.
- **재고 길이**: 붐 길이는 1358~1868 mm로 전부 1 m를 넘는다(SHAPE.md:133). 롤랩 튜브 표준 재고는 1 m와 2 m다. 25 mm는 1 m·2 m 둘 다 있다([Easy Composites 25 mm](https://www.easycomposites.eu/25mm-roll-wrapped-carbon-fibre-tube-metric), [Nitro Composites](https://nitrocomposites.co.uk/products/25mm-22mm-roll-wrapped-carbon-fibre-tube)). 일반 쇼핑몰 재고는 1 m가 대부분이다([carbonfibertubes.net](https://carbonfibertubes.net/products/od-25mm-x-id-20mm-21mm-22mm-23mm-x-1000mm-100-roll-wrapped-carbon-fiber-tube-3k-tubing-25-20-25-21-25-22-25-23-3k-plain-twill-glossy-matte)).
  - 고칠 규칙: `L_boom ≤ 1950`(2 m 재고 − 절단 여유)을 점검 항목으로 넣는다. 붐 중간 이음(슬리브)은 1P 진동·비틀림 때문에 쓰지 않는다.
  - 20/22/30 mm 2 m 재고는 [확인 필요]다.

### C4. 붐 고정과 회전 방지 규칙이 없다
- CHANGE_REQUESTS.md "CAD rev3" 1번은 "붐은 관통 볼트로 고정"이다. M3×20 나사로 OD D 튜브를 관통해 반대편 인서트(깊이 6.7, 최소 물림 약 4)에 물리려면 D + 가까운 벽 + 4 ≤ 20이어야 한다. 그러면 **D ≲ 15**다. Ø20~30 붐은 나사 3종 규칙으로 관통할 수 없다.
- 고칠 규칙(SHAPE에 R-B6으로 추가 제안):
  - 노드블록(붐 리브)은 붐을 위아래 반쪽 클램프로 잡는다. 클램프 나사는 붐 축에 수직, **붐 옆을 지나는 방향**(붐 겉면을 뚫지 않음)이다. 아래에서 위로 M3×20, 한쪽에 2개 이상이다.
  - 회전 방지는 붐 한쪽 벽에만 Ø3.2 구멍을 내고 M3×12를 노드블록 인서트에 꽂는 핀으로 한다.
  - 클램프 벽은 인서트 보스 Ø8 이상, 깊이 6.7 + 1이 들어가게 **붐 위아래 PLA 두께 ≥ 6 mm**로 둔다.
- 이 규칙은 R-B4(붐 윗면이 날개 아랫면 2 mm 아래)와 부딪친다 → M8 참고.

---

## 2. 중요

### M1. 동체 조각 높이: b ≈ 2800이 240 한계 끝이다
- 동체 조각은 기수를 위로 세워 출력한다(x = Z). 그래서 단면 W × (아랫면 ~ 새들 윗면)이 240 안에 들어가야 한다.
- 새들 윗면 = z_W + 0.142c + 0.03c = H/2 + 0.172c다(R-W2, R-C2).
- 단면 높이 = H + 0.172c다. b 2800, c 240: 195 + 41 = **236**. 여유 4 mm다. 착륙장치 하드포인트나 이음 랩이 조금만 튀어나와도 넘는다.
- 고칠 규칙: 점검식 `H + 0.172c + 5 ≤ 240`과 `W + 2·랩 ≤ 240`을 넣는다. 그러면 c 250일 때 H ≤ 192, 즉 **b ≤ 약 2780**(0.069b 규칙 기준)이다. 스윕 범위 상한으로 적는다.

### M2. 핀 조각 수와 핀 높이
- b 2400에서 h_f = 240(SHAPE.md:136)이다. 핀 뿌리 칼라(붐-핀 조인트 블록과 겹침)와 수평판 소켓 깊이를 더하면 240을 넘는다.
- `draw_shape.py:167`은 핀 조각을 세지만 SHAPE.md 표에는 없다.
- 고칠 규칙: `n_V = ceil((h_f + 겹침)/235)`를 표에 넣는다. 아니면 h_f ≤ 220에서 핀을 1조각으로 유지하는 쪽을 택하고, Vv 부족분은 시위로 메운다.
- 핀은 날개 조각 예외가 아니다(CONFIRMED). 그래서 세워 출력할 때 바닥 발자국 c_fr × t도 비대각으로 240 안에 들어가야 한다. 지금 값(178 이하)은 문제없다.

### M3. 대각 배치 상수가 문서 안에서 다르다
- SHAPE.md:32는 "(c + t)/√2 ≤ 250 − 여유"이고, SHAPE.md:158은 "≤ 244"다. geom의 프린터는 Bambu X1C 256(geom_1800.json `print.P.X 256`, `segMax 250`)이다.
- 고칠 규칙: 한 상수로 둔다.
  - `BED = 250`(사용자 기준), `MARGIN = 6`, 날개 조각 `(c + t_max + 2·브림)/√2 ≤ BED − MARGIN`.
  - 그 밖의 부품은 `각 변 ≤ 240`.
- SD7062 두께는 14 %다. c 250이면 t 35 → 201.5로 여유가 크다. 하지만 날개 조각에 붙는 서보 포켓 덮개·노드블록 소켓 돌기가 있으면 t가 아니라 그 돌기 끝까지로 계산해야 한다.

### M4. "돌출부 없음"과 부딪치는 부품을 규칙에 넣지 않았다
- 현재 산출물에는 GPS 마스트가 있다(gather_rules.md 2장 "GPS 마스트 h = clamp(0.035b, 40, 90)", geom `parts.misc` "서보 커버·혼·GPS 마스트"). 허용 예외(착륙장치·붐·모터·프롭·피토관)에 없다.
- 고칠 규칙:
  - GPS·수신기 안테나는 해치나 동체 윗면 PLA 외피 안쪽에 둔다(PLA는 전파가 통함).
  - 보조익·승강타·방향타 혼과 링키지는 날개·꼬리 두께 안에 넣거나, 사용자에게 "조종면 혼"을 예외 목록에 넣을지 묻는다([확인 필요]).

### M5. 해치 고정이 "나사만" 규칙과 맞지 않는다
- 현재 CAD 해치는 자석 Ø6×3 6쌍이다(build_all.py:586, fus_common.py:827~853). REQUIREMENTS "접착 없이 전부 M3 나사 + 열압입 인서트"는 체결 수단을 나사로 한정한다.
- SHAPE R-C4는 "같은 높이 분할선만"이라 하고 고정 방법을 정하지 않았다.
- 고칠 규칙:
  - 해치는 앞 턱(혀) + 뒤쪽 M3×8 나사 2개로 고정한다. 머리 자리 Ø6.0 × 3.2 카운터보어는 겉면 아래로 들어가게 둔다.
  - 해치 외피를 그 자리만 두께 ≥ 4.5로 키운다. 패드는 안쪽으로 낸다.
  - 자석을 계속 쓰려면 DECISIONS.md에 예외로 기록해야 한다(사용자 확인).

### M6. PLA 방화벽과 푸셔 모터 열
- M5020 KV200은 12S 순항·천이 출력으로 쓴다. 캔 온도가 60 °C 넘게 올라가는 일은 흔하다(추정). 일반 PLA는 유리전이 약 55~60 °C에서 연해진다([Simplify3D PLA](https://www.simplify3d.com/resources/materials-guide/pla/)).
- "알루미늄 마운트 + PLA 방화벽"(SHAPE.md:30)은 마운트 볼트 자리 PLA가 크리프로 풀릴 위험이 있다.
- 고칠 규칙:
  - 알루미늄 마운트와 PLA 사이에 공기 틈 ≥ 5 mm(스페이서)를 둔다. 방화벽 볼트는 M3×20 + 인서트, 4개 이상이다.
  - 꼬리 끝 단면에 냉각 공기 출구를 낸다(같은 높이 구멍이라 돌출 아님).
  - 또는 카본판 방화벽을 예외로 넣는다. 카본판은 착륙장치에서 이미 쓰고 있다.
- 일반 주의로 적는다: 차 안·직사광선 보관 시 PLA 기체 변형(밝은 색 권장).

### M7. 스파·꼬리봉 재고 길이
- 중앙 스파 길이 ≈ 2yb + 2·삽입(50)이다. b 2800이면 930 + 100 = **1030 > 1 m 재고**다.
- 수평판 스파(Ø10) ≈ 2yb + 핀 삽입이다. b 2800이면 1 m에 붙어 있다.
- 고칠 규칙: `2yb + 2·ins_C ≤ 980` 점검을 넣는다. 넘으면 중앙 스파를 노드블록 안에서 끊고, 붐 안쪽~바깥 날개 스파를 노드블록 소켓으로 잇는다(현재 구조와 같은 방식).

### M8. 붐 위 2 mm 틈(R-B4)과 노드블록
- z_B = z_W − r_B − 2이면 붐과 날개 아랫면 사이 PLA가 2 mm다. 노드블록 클램프 윗벽(≥ 6, C4)이 들어갈 자리가 없다.
- 고칠 규칙(둘 중 하나):
  1. 붐을 날개 아랫면에 반쯤 묻는다. 노드블록이 날개 조각의 리브를 대신한다(현재 CAD 노드블록 방식, `lBlk 118`, `wBlk 104`).
  2. z_B = z_W − r_B − 8로 내리고, 노드블록 아래 부분을 "붐 파일론"(예외 항목 붐에 포함)으로 둔다.
- 2번을 고르면 z_prop과 dz가 6 mm 바뀐다. R-B1 ②항과 최소 b가 다시 계산된다(dz 10 mm당 b 약 50 mm, SHAPE.md:165).
- 노드블록은 날개 조각이 아니므로 240 비대각이다. 길이는 앞 스파 소켓~뒤 봉 소켓(0.25c~0.60c)에 붐 클램프 폭을 더한 것이고, c 250에서 약 0.5c + 30 = 155로 문제없다.

### M9. 분할선 금지 구역(keepout)이 규칙에 없다
- 착륙장치 위치 R-G4(x_CG ± 0.15L_f), 날개 고정 볼트, 해치 가장자리, 방화벽이 동체 x 분할선과 겹치면 하드포인트가 반으로 잘린다.
- 고칠 규칙: 동체 분할 x는 "하드포인트 ± 20 mm"를 피해서 고른다. 균등 분할이 아니라 금지 구역을 피하는 ceil 분할로 한다.
  - 현재 CAD `fus_common.py:697`의 keepout 개념을 SHAPE 규칙으로 올린다.

---

## 3. 경미

- **m1 좌표 원점**: SHAPE는 x = 날개 뿌리 LE 기준이다(SHAPE.md:12). geom.py·computeDesign은 x = 기수 끝 0이다(geom.py:9). 변환 `x_geom = x_shape − x_N`을 SHAPE에 명시하고 한 곳에서만 하게 한다. z도 다르다. geom 동체 중심 zc는 기수 −5 → 꼬리 29로 변한다(geom_1800.json `fus.st`). SHAPE의 "z = 동체 중심선 0"은 그중 어느 단면인지 정해야 한다.
- **m2 설치각·워시아웃 누락**: computeDesign은 붐 안쪽 2.5°, 팁 −1.5°다(gather_rules.md 1장, geom.py `inc()`). SHAPE에는 설치각 규칙이 없다. 날개 조각 대각 발자국과 노드블록 소켓 각도가 이것에 따라 바뀌므로 R-W 항목으로 적는다(워시아웃 유지 여부 [확인 필요]).
- **m3 CAD 고정 mm 상수**: fus_common.py:182~187은 `XN = 100`(코 타원 길이), `XT = 330`(등 페어링 최고점 x), `RF_MAX/RF_END = 26/9`다. 5장 8번은 필렛만 언급한다. XN·XT도 R-F2(Ln = 1.2W) 비율로 바꿔야 b·c 스윕에서 모양이 맞는다. 통합 담당 제안 목록에 추가한다.
- **m4 순환 의존**: R-B1 ③(r_B)과 R-B3(OD는 강도에서 붐 길이·팔 d에 의존), R-T1 x_s와 R-T3 c_h(l_h 경유)가 서로 기대고 있다. computeDesign에 넣을 때 고정점 반복(최대 5회, 수렴 1 mm)을 명시한다. draw_shape.py:128~136은 이미 반복한다.
- **m5 추력선**: R-P3 z_thr = 0.20H(25)와 computeDesign `zThr = st[11].zc ≈ 0.23H`(geom_1800.json `push.z 29`)가 다르다. 꼬리 끝 원 중심(R-F5)과 같은 값 하나로 묶는다.

---

## 4. 각 규칙을 geom.py로 나타낼 수 있나

geom.py는 규칙을 계산하지 않는다. computeDesign 결과 JSON(`dump_cad.js`)을 읽는 래퍼일 뿐이다(geom.py:1~13, 83~112). 그래서 "표현 가능"은 **computeDesign이 그 값을 내보내면 geom이 그대로 읽는가**로 판정했다.

| 규칙 | geom에서 받는 곳 | 판정 | 필요한 변경 |
|---|---|---|---|
| 입력 c, D_L, D_P | `DEFAULT_INPUTS` = b, mPlane, mVtol, Vs, taper (geom.py:31) | **불가 → 입력 추가** | `chord`, `liftProp`, `pushProp`를 입력 키로 받는다. `_json_path` 해시(geom.py:58~65)는 그대로 쓸 수 있다. |
| R-F1~F8 동체 | `fus.W/H/L`, `fus.st[]`(x, w, zt, zb, zc, rcf), `fus_at()` | 가능 | 단면표 `ST0` 축척을 L0·ext 대신 x_N·x_T 기준으로 바꾼다. XN·XT 상수는 m3 참고 |
| R-C1 중앙익 폭 | `wing.bc`, `wing.yb` | 가능 | `bc = 2·yb(R-B1)` |
| R-C2 새들 | `fus.zSad`, `xSad0` | 부분 | 새들 폭 0.8W, +0.03c 값이 없다 → `fus.saddle = {w, dz, x0}` 추가 |
| R-C3 필렛 | 없음(fus_common.py:187 상수) | 불가 | JSON에 `fus.fillet = {mid, end}` 추가 |
| R-C4 해치 | `fus.hatch.x1/x2` | 가능 | C2 규칙(조각 지붕)으로 계산 |
| R-W1~W4 | `wing.cr/ct/xLE/zTube0/ail`, `chord()`, `inc()` | 가능 | — |
| R-W5 날개 조각 | `print.cuts.C/O` | 가능 | `segMax = 235`(날개 높이), 대각 점검식(M3) |
| R-B1, R-L1~L3 | `boom.y/z`, `lift.inch/xf/xr/zProp/d` | 가능 | boomRatio 대신 R-B1, `RmaxGeo`·`dMinRear` 교체(SHAPE 5장 1~3) |
| R-B3 붐 OD | `boom.OD/ID/L` | 가능 | OD 집합 {20, 22, 25, 30}, `L ≤ 1950` 점검(C3) |
| R-B6 붐 클램프(신규) | `struct.nBoltClamp`, `boom.nodes` | 부분 | 클램프 벽 두께·핀 나사 위치 키 추가 |
| R-P1~P4 | `push.inch/R/x/z`, `clr.*` | 가능 | `push.x = x_T + 40` |
| R-T1~T7 | `tail.xs/ch/bs/hf/cfr/cft`, `fin_le()` | 가능 | Vh 0.70, AR_h ≤ 6, `n_V`(M2) |
| R-G1~G4 | `K.gear`(parts.js), `struct.armG` | 가능 | x를 L0 대신 L_f 기준으로 |
| 출력 한계 | `print.P`, `segMax`, `fitsBed`(html:268) | 부분 | 날개 조각 = 대각, 나머지 = 0°/90°만. 부품별 `kind: wing/other` 표시 필요 |
| keepout(M9) | 없음 (fus_common.py:697 안에만 있음) | 불가 | `fus.keepout[]`을 JSON에 추가 |

또 `geom_1800.json`은 낡은 입력(m5015, mVtol 3.3, Vs 10.1)이다. SHAPE를 반영한 뒤 새로 덤프하기 전에는 CAD 치수 근거로 쓰지 않는다(gather_rules.md 0장 5번).

---

## 5. 통합 담당에게 보낼 추가 제안 (SHAPE 5장에 덧붙일 것)

10. 중앙 몸체를 중앙익(날개 조각) + 동체 포드(x 분할) + 해치로 다시 정의한다(C1). DECISIONS.md "일체" 문구는 사용자 확인 후 고친다.
11. 해치 = 동체 조각 하나의 지붕, 길이 ≤ 195, 나사 고정(C2, M5)
12. 붐 OD 집합 {20, 22, 25, 30}, OD = max(0.012b, 강도·진동 최소), L_boom ≤ 1950(C3)
13. 붐 클램프 규칙 R-B6과 z_B 여유 8 mm 중 하나 선택(C4, M8)
14. 점검식 추가: `H + 0.172c + 5 ≤ 240`, `2yb + 2·ins_C ≤ 980`, `n_V = ceil((h_f + 겹침)/235)`, 대각식 `(c + t_max + 2·브림)/√2 ≤ 244`
15. 동체 분할 keepout, XN·XT 비율화, 추력선 z 단일화, 입력 키 `chord`/`liftProp`/`pushProp`

## 출처
- 프로젝트 파일: `design/shape/SHAPE.md`, `design/REQUIREMENTS.md`, `design/DECISIONS.md`, `design/CHANGE_REQUESTS.md`, `design/cad/geom.py`, `design/cad/geom_1800.json`, `design/cad/fus_common.py:182-187, 697, 827-853`, `design/cad/build_all.py:586`, `design/cad/parts_fus_shell.py:213`, `design/cad/parts_wing.py:293`, `design/shape/draw_shape.py:128-167`, `design/shape/gather_rules.md` 0~2장
- 튜브 클램프 크기: https://www.rjxhobby.com/rjx-1set-12-16-20-22-25-30mm-3k-carbon-fiber-tube-clamp-motor-mount-fixture-clip-holder-bracket-for-rc-model-aircraft-quadcopter , https://insightfpv.com/products/10sets-12mm-16mm-20mm-22mm-25mm-cnc-aluminium-tube-clamp-motor-mount-fixture-clip-holder-for-multi-axis-fixed-wing-aircraft , https://store.tmotor.com/product/501-x-standard-integrated-propulsion.html
- 카본 튜브 재고 길이: https://www.easycomposites.eu/25mm-roll-wrapped-carbon-fibre-tube-metric , https://nitrocomposites.co.uk/products/25mm-22mm-roll-wrapped-carbon-fibre-tube , https://carbonfibertubes.net/products/od-25mm-x-id-20mm-21mm-22mm-23mm-x-1000mm-100-roll-wrapped-carbon-fiber-tube-3k-tubing-25-20-25-21-25-22-25-23-3k-plain-twill-glossy-matte
- PLA 내열: https://www.simplify3d.com/resources/materials-guide/pla/
- 측정하지 않은 값(모터 캔 온도, 2 m 재고의 20/22/30 mm 여부)은 "추정" 또는 [확인 필요]로 표시했다.
