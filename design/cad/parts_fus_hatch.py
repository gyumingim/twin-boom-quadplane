"""parts_fus_hatch.py — rev3 해치 (면과 같은 높이, 나사 4, 자석 없음) + 푸셔 방화벽 (PLA, AT3520 시판 마운트)

    python parts_fuselage.py          # 동체 모듈 전체를 만든다 (이 파일은 parts_fuselage 가 부름)

해치 (REQUIREMENTS rev3 "해치는 면과 같은 높이·나사 고정", REV3 4-2 3번):
  * 구간 fus_common.hatch_span(g) (b 2050 → x 156.4–386.4, 230 mm, 코 분할선 207 을 넘음).
    개구부 = 평면 윤곽 |y| < 동체 반폭 − 6 의 윗부분. 해치 = 같은 OML 외피를 윤곽 −0.15 로 잘라 낸 판 → 겉면이 동체와 같은 높이 (칼선 0.3).
  * 받침: 동체 쪽 개구부 둘레 턱 (외피 안쪽 1.6, 윤곽 −4..+5) — 코 1·코 2 두 조각에 걸쳐 있음 (분할선 위 해치 = 턱이 받침).
  * 나사 4 = fus_common.hatch_screws(g): M3×8, 해치 겉면 법선으로 곧게. 해치 쪽 패드 Ø11 (두께 5.2, 카운터보어 Ø6×3.2 → 플러시),
    동체 쪽 패드 (해치 패드 아래 0.3 틈, 두께 8, 옆벽에 붙음) 에 인서트 Ø4.2×6.7 막힌 구멍. 자석 없음 (HATCH_MAGNETS = False).
  * 보강: 가로 리브 (깊이 3.5, 두께 1.2) + 출력 아래쪽(+x) 계단 1.5 (깊이 2) → 수평 선반 ≤ 2 (리뷰 D9). 카운터보어 위쪽 티어드롭.
방화벽 (REQUIREMENTS "푸셔는 시판 마운트 + PLA 방화벽", REV3 4-2 6번):
  * 꼬리 끝 x 760–765 판 (두께 5) + 반경 나사 4 자리 러그 (x 752–765). 반경 나사 = firewall_pattern(g) 의 (y, z),
    M3×8 꼬리 외피 옆면 바깥(겉면 법선)에서 곧게 → 외피 패드 (카운터보어) → 방화벽 러그 인서트.
  * 모터 마운트 패턴 = [확인 필요 B9] (T-Motor 상품 페이지·2D 도면 PDF 에 수치가 텍스트로 없음) → 가운데 Ø56 꽉 찬 패드만, 구멍 없음.
    가운데 배선 구멍 Ø14. 마운트 ↔ 방화벽 공기 틈 ≥ 5 (스페이서 구입품).
  * 꼬리 외피 안쪽 멈춤턱 (x 757.9–759.9, 폭 1.6) — 방화벽을 뒤에서 밀어 넣어 턱에 닿음. 외피 패드는 x ≤ L 로 자름 (리뷰 D10).
  * 출력 방식 light (LIGHT_RULES block: 벽 1.2 + 채움 15 %) + Ø56 패드·러그 100 % modifier (리뷰 D2). 출력 방향 = 뒷면을 베드에 (NOSE_UP).
rev3.2 (2026-10-06): 커널 공통 식 (parts_fus_shell.k_*, 기본 NURBS). 해치 = (겉 ∩ 윤곽) − (속 − 리브·계단·패드),
  턱·멈춤턱 윗면 = 외피 가운데 (inset T/2) — 조각 속 면과 같은 곡면 위에 면이 겹치지 않게 (OCC 불리언 안정). 방화벽 판 둘레 = 주기 스플라인.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402

import cadlib as cl  # noqa: E402
import fus_common as fc  # noqa: E402
import parts_fus_shell as SH  # noqa: E402
from build123d import Face, Plane, Solid, Vector, Wire  # noqa: E402

HATCH_KERF = 0.15        # 윤곽 양쪽 (칼선 0.3)
LIP_IN, LIP_OUT = 4.0, 5.0
LIP_T = 1.6
HP_D = 11.0              # 해치 나사 패드 지름
HP_T = 5.2               # 해치 나사 패드 두께 (카운터보어 3.2 + 2.0)
FP_GAP = 0.3             # 해치 패드 ↔ 동체 패드
FP_T = 8.0               # 동체 패드 두께 (인서트 6.7 + 1.3)
RIB_T, RIB_D = 1.2, 3.5  # 해치 가로 리브 (깊이 3.5)
RIB_STEP = (1.5, 2.0)     # 리브 출력 아래쪽(+x) 계단: 겉면에서 깊이 2.0 까지 1.5 더 두껍게 → 수평 선반 ≤ 2 (리뷰 D9)
N_RIB = 4
FW_LUG = (752.0, 6.0)    # 방화벽 러그 앞 x, 반높이
FW_SCR_X = 758.0         # 방화벽 반경 나사 x
FW_SKIN_PAD = 5.2        # 꼬리 외피 패드 두께


def _plane(O, n, xdir=(1, 0, 0)):
    """원점 O, z = n, x ≈ 전역 x"""
    n = Vector(*n).normalized()
    xd = Vector(*xdir)
    xd = (xd - n * xd.dot(n)).normalized()
    return Plane(origin=O, x_dir=xd, z_dir=n)


def _lbox(pl, x0, x1, y0, y1, z0, z1):
    return pl.location * Solid.make_box(x1 - x0, y1 - y0, z1 - z0, Plane((x0, y0, z0)))


def _lcyl(pl, d, z0, z1):
    return pl.location * Solid.make_cylinder(d / 2, z1 - z0, Plane((0, 0, z0)))


def hatch_z0(oml, hx1, hx2):
    """개구부 프리즘 바닥 z: 윤곽선이 겉면과 만나는 높이의 최저 − 6 (옆벽·옆면 이음은 건드리지 않음)"""
    zs = [oml.surf_top(x, oml.hw(x)) for x in [hx1 + (hx2 - hx1) * i / 12 for i in range(13)]]
    return min(zs) - 6.0


def build_hatch(g, oml, shells, log=print):
    """해치 Part 와 동체 조각 수정 (개구부 · 턱 · 동체 패드 · 인서트).
    rev3.2: 커널 공통 식 (SH.k_*) — 해치 = (겉 ∩ 윤곽) − (속 − (리브 ∪ 계단 ∪ 패드)) − 구멍 (겉면과 겹친 면 없음)"""
    T = oml.T
    M = SH.k_of
    hx1, hx2 = fc.hatch_span(g)
    xa_, xb_ = hx1 - 8, hx2 + 8
    # rev3.5 (통합 담당 2026-10-09): 작업 구간 끝이 로프트 단면 x 와 0.3 mm 안이면 (배터리 x 1 mm 이동 뒤 xa 144.8 ↔ 단면 144.52)
    # 얇은 조각 면 때문에 턱 불리언이 틀림 (턱 부피 22 → 18 cm³, 코 조각 속이 안 빔) → 단면에서 1 mm 이상 떨어지게 바깥으로 옮김
    st_ = list(oml.grid())
    for _ in range(8):
        if all(abs(xa_ - q) >= 1.0 for q in st_):
            break
        xa_ -= 0.5
    for _ in range(8):
        if all(abs(xb_ - q) >= 1.0 for q in st_):
            break
        xb_ += 0.5
    O, I, I2, I4, I2s = (SH.k_body(oml, t, xa_, xb_) for t in (0.0, T, T + LIP_T, RIB_D, RIB_STEP[1]))
    Ih = SH.k_body(oml, T / 2, xa_, xb_)         # 턱 윗면 = 외피 가운데 (속 면과 같은 곡면에 면이 겹치지 않게)
    z0 = hatch_z0(oml, hx1, hx2)
    Pf = oml.outline_prism(HATCH_KERF, hx1 - HATCH_KERF, hx2 + HATCH_KERF, z0)
    Ph = oml.outline_prism(-HATCH_KERF, hx1 + HATCH_KERF, hx2 - HATCH_KERF, z0)
    slab = SH.k_box(xa_, xb_, -200, 200, z0 - 2, 250)
    Oz = SH.k_int(O, slab)
    mPh, mPf = M(Ph), M(Pf)
    # ---- 해치 판
    xs_r = [hx1 + (hx2 - hx1) * (k + 1) / (N_RIB + 1) for k in range(N_RIB)]
    ribs = [SH.box(x - RIB_T / 2, x + RIB_T / 2, -200, 200, z0, 250) for x in xs_r]
    ribs.append(SH.box(hx1 + 6, hx2 - 6, -RIB_T / 2, RIB_T / 2, z0, 250))       # 가운데 세로 리브
    steps = [SH.box(x + RIB_T / 2 - 0.05, x + RIB_T / 2 + RIB_STEP[0], -200, 200, z0, 250) for x in xs_r]   # 출력 아래쪽 = +x
    rib_zone = oml.outline_prism(-(LIP_IN + 0.8), hx1 + LIP_IN + 0.8, hx2 - LIP_IN - 0.8, z0)
    mz = M(rib_zone)
    R = [SH.k_sub(SH.k_int(SH.k_add(None, *ribs), mz), I4), SH.k_sub(SH.k_int(SH.k_add(None, *steps), mz), I2s)]
    hw_h = cl.HwLog()
    pads_h, holes_h, env_h, pads_f = [], [], [], {}
    for hs in fc.hatch_screws(g):
        x, s = hs["x"], hs["side"]
        y = s * (oml.hw(x) - hs["side_in"])
        Os, n = oml.frame_top(x, y)
        pl = _plane(Os, n)
        pads_h.append(_lcyl(pl, HP_D, -HP_T, 1.0))
        env_h.append(_lcyl(pl, HP_D + 1.0, -HP_T - FP_GAP, 1.5))
        holes_h.append(cl.clearance_hole(Os, -n, length=HP_T, counterbore=True, log=hw_h, id=hs["id"], screw_len=hs["screw_len"],
                                         head_surface=hs["head_surface"],
                                         label=f"M3×{hs['screw_len']} 해치 (겉면 법선으로 곧게, 머리 Ø6×3.2 플러시) → 동체 패드 인서트"))
        # 동체 쪽 패드: 해치 패드 아래 (깊이 5.5..13.5) + 개구부 밖 외피 아래까지 (옆벽에 붙음)
        sy = Vector(0, s, 0)
        ly = 1 if pl.y_dir.dot(sy) > 0 else -1
        a_ = _lbox(pl, -6.0, 6.0, *sorted((-6.0 * ly, 30.0 * ly)), -(HP_T + FP_GAP + FP_T), -(HP_T + FP_GAP))
        b_ = SH.k_sub(M(_lbox(pl, -6.0, 6.0, *sorted((0.0, 30.0 * ly)), -(HP_T + FP_GAP + FP_T), 1.0)), mPf)
        pad = SH.k_add(M(a_), b_)            # 겉면 자르기는 finish (몸 − (속 − 더할 것)) 가 함
        ip = Os - n * (HP_T + FP_GAP)
        hwi = cl.HwLog()
        hole = cl.insert_hole(ip, -n, log=hwi, label="M3 인서트 해치 나사 (동체 패드, 막힌 구멍)")
        hwi.items[-1]["id"] = hs["id"] + "-ins"
        pads_f.setdefault(x, []).append((pad, hole, hwi.items[-1], (tuple(ip), tuple(-n))))
    R.append(SH.k_int(SH.k_add(None, *[M(p) for p in pads_h]), mPh))
    H = SH.k_sub(SH.k_int(Oz, mPh), SH.k_sub(I, *R))
    H = SH.k_sub(H, *[M(q) for q in holes_h + SH.teardrop_tools(hw_h.items, (-1, 0, 0))])
    hatch = fc.Part("fus_hatch", H, "PLA", "shell", fc.NOSE_UP, hw_h,
                    meta={"x_range": [hx1, hx2], "print": "동체 조각과 같이 세워서 (x = 출력 Z, 뒤끝을 베드에) — 외피는 세로 벽, 가로 리브 깊이 4 = 오버행 ≤ 4",
                          "notes": [f"해치 한 장 x {hx1}–{hx2} ({hx2 - hx1:.0f} mm), 동체와 같은 OML (칼선 {2 * HATCH_KERF:g})",
                                    f"나사 M3×8 4개 (해치 패드 Ø{HP_D:g}×{HP_T:g} 카운터보어 플러시), 자석 없음",
                                    f"가로 리브 {N_RIB} + 세로 1 (깊이 {RIB_D:g}, 두께 {RIB_T:g}), 가로 리브 출력 아래쪽 계단 +{RIB_STEP[0]:g} (깊이 {RIB_STEP[1]:g}) — 수평 선반 ≤ 2",
                                    "카운터보어 위쪽 티어드롭 (출력 시 수평)"]})
    # ---- 동체 쪽: 개구부, 턱, 패드, 인서트
    ring = fc.cut(oml.outline_prism(LIP_OUT, hx1 - LIP_OUT, hx2 + LIP_OUT, z0),
                  oml.outline_prism(-LIP_IN, hx1 + LIP_IN, hx2 - LIP_IN, z0 - 1))
    # 턱 = 외피 가운데(T/2) ~ T + LIP_T, 개구부 안은 속 면(T) 아래만 (해치 외피 자리 비움)
    lip = SH.k_sub(SH.k_int(Ih, slab, M(ring)), I2, SH.k_sub(mPf, I), *[M(q) for q in env_h])
    for name, d in shells.items():
        a, b = d["x"]
        if b < hx1 - 6 or a > hx2 + 6:
            continue
        d.setdefault("pre", []).append(mPf)                    # 개구부 (parts_fuselage.finish: 몸 − ((속 ∪ 개구부) − 더할 것))
        add, tools = [SH.k_int(lip, SH.k_box(a, b, -200, 200, -200, 250))], []
        for x, lst in pads_f.items():
            if a + 8 <= x <= b - 8:
                for pad, hole, rec, insd in lst:
                    add.append(pad)
                    tools.append(hole)
                    d["hw"].items.append(rec)
                    d["ins"].append(insd)
        d.setdefault("add", []).extend(add)
        d.setdefault("tools", []).extend(tools)
        d["notes"].append(f"해치 개구부 x {hx1}–{hx2} (윤곽 반폭 −6, 칼선 0.3) + 둘레 턱 {LIP_T:g} (윤곽 −{LIP_IN:g}..+{LIP_OUT:g}), "
                          "해치 나사 동체 패드 (인서트 막힌 구멍, 옆벽에 붙음)")
        log(f"{name}: 해치 개구부·턱·패드")
    return hatch, {"x": [hx1, hx2], "z0": round(z0, 1)}


# ====================================================================== rev3.8 넓은 해치 A·B + 둘레 턱 + 구입 걸쇠 (CR-H1 · CR-H2, 동체 담당 2026-10-11)
# fus_common.BOND 가 True 일 때만 parts_fuselage.build 가 부른다 (접착 띠 윗끝 18.25 · 받는 외피 매끈에 기댐 — 계획서 3b 순서 C → B).
# 치수 원천: computeDesign fus.hatch (x1 7, x2 390, 이음선 z 20, 경계 = 코 분할선) → fus_common (hatch_span/panels/seam_z, HATCH_LEDGE,
#   HATCH_NOSE_TONGUE, HATCH_AB_TONGUE, LATCH, latch_sites). 모양은 개념 concepts/wide_hatch/build_concept.py v2 의 P 를 따르고 아래만 바꿈:
#   * 해치 나사 4 → 구입 토글 걸쇠 2 (Savigny 40018 IB, B 앞쪽 좌우). 본체 = 코 2 옆 겉면 (이음선 아래), 걸이판 = 해치 B 옆 겉면.
#     인서트 보스 Ø9 (깊이 7.7 = fus_common LATCH boss_depth_min) + 덧벽 1.6 (보스·턱·띠와 한 덩어리 — 0.45 외피에 한쪽만 붙은 패드 금지, HN 1절).
#   * A·B 물림 (DECISIONS 2026-10-11 조사 의견 (b)): A 뒤 혀가 B 앞 가장자리 밑 (12 mm). 출력 때문에 혀 자리를 경계 앞으로 둠 —
#     B 겉 외피가 x cut − 12 부터 시작해 A 의 내려앉은 뒤끝 (혀, inset T+0.3 … T+1.5, x cut − 12 … cut) 을 덮음.
#     (경계 뒤 cut … cut + 12 에 두면 A 를 뒤끝 베드로 출력할 수 없음 — 혀가 베드 아래로 12 mm 나감.) 보이는 A·B 이음선 = x cut − 12.
#   * B 뒤끝: 걸쇠가 B 앞에만 있으므로 B 뒤를 잡는 혀를 A 앞 혀와 같은 방식으로 둠 — B 뒤 혀가 닫힌 지붕 (x > x2) 밑 덧판 아래로 5.6 mm.
#     → B 는 앞끝을 베드에 (위 = +x) 출력 (뒤 혀가 위). 리브 기울기도 그 방향.
#   * 여닫기: 열기 = 걸쇠 2 풀기 → B 앞을 들어 (축 = 지붕 덧판 앞 모서리) ≤ 10° → 앞으로 약 6 mm 밀어 뒤 혀 빼기 → A 뒤를 들어 ≤ 8° →
#     뒤로 약 6 mm 밀어 앞 혀 빼기. 닫기는 거꾸로 (A 먼저).
H38_RIB_X = {"A": (70.0, 110.0, 150.0, 185.0), "B": (215.0, 255.0, 295.0, 340.0)}   # 가로 리브 바깥층 가운데 x (B 첫 리브 = A 혀 끝 뒤 7.9 — B 열기 4° 에서 앞으로 약 4.5)
H38_BAND = (1.2, 7.0)           # 해치 아래 가장자리 띠 (두께, 이음선 위 높이)
H38_RIB = (1.2, 3.5, 0.5)       # 리브 두께, 깊이, 45° 기울임 계단
H38_RIDGE = (2.0, 7.0, 1.2, 0.2)  # B 누름 띠: A 혀 위 x (B 앞 + 2, + 7), 폭, 높이 (A 혀 위 틈 0.3 → 0.1)
H38_NOSE_ZLO = 6.0              # A 앞 혀 아래 z (개념 tongue_zlo)
H38_REAR = {"tongue_dx": (-11.4, 5.75), "neck_dx1": -0.85, "roof_dx": (0.15, 6.75), "y_half": 12.0, "roof_y_half": 15.0,
            "z_min_above_seam": 20.0}   # B 뒤 혀 (A 앞 혀를 거울로: 지붕 덧판 길이 6.6, 물림 5.6, 목 = 덧판 앞 − 1)
H38_STRINGER = ((30.0, 55.0), 2.0)   # B 세로 보강 |y|, 깊이 — 넓은 개구부 굽힘 강성 보탬 (HN 5절) + 같은 단면 구간 (x 243~) 안쪽 큰 B-spline 면을 나눠
#                                   BRepMesh 가 긴 빗변 삼각형 (곡면 오차 0.15 > 문턱 0.05) 을 남기지 않게 (2026-10-11 시험: 없으면 0.150, 있으면 0.025)
_DEBUG = {}
# B 열기 궤적 (축 = 뒤 지붕 덧판, 높이 z 약 94): 앞을 들면 B 앞 옆 아래 (z 20~30) 가 앞으로 (z − 94)·θ 만큼 움직여 A 옆 외피·A 뒤 혀를 침
# (2026-10-11 시험: 2° 에서 0.9 + 5.6 mm³). → B 앞 옆 아래 모서리를 2.5 mm 덜어 냄 (A 뒤 혀가 보이는 틈 2.8 × 약 11, 혀는 0.75 아래) ·
#   B 띠는 A 혀 끝에서 6 mm 뒤에서 시작 (4° 에서 앞으로 약 5 mm)
H38_OPEN = {"side_cut": (2.5, 31.0), "band_dx": 6.0}
H38_LIP_CLR = 0.3               # 세움턱 ↔ 해치 띠
H38_LATCH = {"boss_d": 9.0, "ins_depth": 7.0, "plate_t": 1.0, "dbl_t": 1.6, "dbl_dx": 11.0, "body_z0_dz": -8.0, "keeper_z1_dz": 8.0}
#   ins_depth 7.0: M3×8 머리가 걸쇠 판 (두께 약 1, [확인 필요]) 위 → 끝이 겉면에서 7.0 → 인서트 구멍 7.0 (보스 7.7, 바닥 0.7)


def _latch_insert_tool(pos, direction, depth):
    """M3 인서트 구멍 (cadlib.insert_hole 과 같은 Ø4.2 · 입구 1×45° 챔퍼) — 챔퍼 원뿔을 겉면 밖으로 0.5 더 늘리고 바깥 Ø6.2 원통은 뺌.
    cadlib 도구 (원뿔 + Ø6.2 원통) 는 해치 B·코 2 옆 B-spline 겉면에서 OCC cut 이 4 개 중 3 개를 조용히 실패 (2026-10-11 시험: 뺀 부피 −1.4 / 103 / 0.9 / 4.0 mm³)"""
    t = cl._cyl(cl.INSERT_D / 2, -depth, 1.0).fuse(cl._cone(cl.INSERT_D / 2, cl.INSERT_D / 2 + cl.INSERT_CHAMFER + 0.5, -cl.INSERT_CHAMFER, 0.5))
    return cl._plane(pos, direction).location * t


def _safe_x(oml, x, dirn):
    st = list(oml.grid())
    for _ in range(12):
        if all(abs(x - q) >= 1.0 for q in st):
            return x
        x += 0.5 * dirn
    return x


def build_hatch38(g, oml, shells, log=print):
    """→ ([fus_hatch_A, fus_hatch_B], info). 동체 조각 (코 1·코 2) 에는 개구부 (pre) + 둘레 턱·세움턱·지붕 덧판 2·걸쇠 보스·덧벽 (add) 를 모음"""
    T = oml.T
    M = SH.k_of
    add, sub, inter, box = SH.k_add, SH.k_sub, SH.k_int, SH.k_box
    K = HATCH_KERF
    zs = fc.hatch_seam_z(g)
    (_, x1, XS), (_, _, x2) = fc.hatch_panels(g)
    AB = fc.HATCH_AB_TONGUE
    XJ = XS - AB["L"]                                  # 보이는 A·B 이음선 (B 겉 외피 앞끝)
    NT, LG = fc.HATCH_NOSE_TONGUE, fc.HATCH_LEDGE
    hz0 = zs + K
    XA, XB = _safe_x(oml, 1.0, -1), _safe_x(oml, x2 + H38_REAR["roof_dx"][1] + 4.0, +1)
    cache = {}

    def B_(inset, xa=None, xb=None):
        """inset 몸. xa·xb 를 주면 그 x 구간 (단면에서 1 mm 떨어지게 넓힘) 만 — 작은 특징이 x 1–401 전체 곡면을 들지 않게
        (2026-10-13 hatch_diag F2: 리브 층·혀·덧판·턱이 전체 곡면을 참조해 해치 STEP 0.7·1.5 GB)"""
        a = XA if xa is None else _safe_x(oml, max(XA, xa), -1)
        b = XB if xb is None else _safe_x(oml, min(XB, xb), +1)
        k = (round(inset, 3), round(a, 3), round(b, 3))
        if k not in cache:
            cache[k] = SH.k_body(oml, inset, a, b)
        return cache[k]

    def W(a, b, m=3.0):
        """국소 x 구간 (a − m, b + m)"""
        return a - m, b + m
    O, I_T = B_(0.0), B_(T)
    Hraw = inter(O, box(XA, x2 - K, -200, 200, hz0, 300))
    band_t, band_h = H38_BAND
    rib_t, rib_d, rstep = H38_RIB
    I_rib, I_band = B_(rib_d), B_(T + band_t)
    nst = int(round(rib_d / rstep))
    lip_zh = zs + LG["upright_wh"][1] + 0.3                                               # 세움턱 자리 (띠 깊이 안쪽) 윗끝

    def ribs(xs, up):
        """45° 기울인 가로 리브 (깊이 층 j 마다 출력 위쪽 (up = ±1 → 모델 ±x) 으로 j·0.5) — 세움턱 높이까지는 띠 깊이로 홈.
        리브마다 그 x 구간 (± 2) 의 층 껍질만 만들어 교집합 (2026-10-13: 해치 전체 길이 층 껍질을 쓰면 작은 계단 면마다 전체 곡면 → STEP 부풀음)"""
        # 층 경계 = [T/2, 2·step, 3·step, …, 깊이] — 첫 층을 외피 속 (T/2) 부터 2·step 까지로 (경계를 0.5 에 두면 외피 0.45 밖으로 0.05 조각 면이
        # 생겨 OCC 메시가 열림 — 2026-10-11 B 앞 리브 x 209.6 비다양체 27). 층 j 의 x 이동 = j·step (45°)
        edges = [T / 2] + [k * rstep for k in range(2, nst + 1)]
        out = []
        for x in xs:
            z0, z1 = x - rib_t / 2 + min(0.0, up * rib_d) - 1.0, x + rib_t / 2 + max(0.0, up * rib_d) + 1.0
            lo, hi = W(z0, z1, 2.0)
            lay = [inter(sub(B_(edges[j], lo, hi), B_(edges[j + 1], lo, hi)),
                         box(x - rib_t / 2 + up * j * rstep, x + rib_t / 2 + up * j * rstep, -200, 200, hz0, 300))
                   for j in range(len(edges) - 1)]
            lz = inter(box(z0, z1, -200, 200, hz0, lip_zh), B_(T + band_t, lo, hi))
            out.append(sub(add(None, *lay), lz))
        return out
    t0 = time.time()
    # ---- 걸쇠 (구입품) 자리: 보스 · 덧벽 · 인서트 · 나사 기록
    LT = H38_LATCH
    hw_A, hw_B = cl.HwLog(), cl.HwLog()
    ins_B, R_B, holes_B, keep_out = [], [], [], []
    fus_add, fus_tools, fus_hw, fus_ins = [], [], [], []
    latch_info = []
    for site in fc.latch_sites(g):
        s = site["side"]
        xl = site["x"]
        bz0 = site["z_body_row"] + LT["body_z0_dz"]
        kz1 = site["z_keeper_row"] + LT["keeper_z1_dz"]
        wl = W(xl - LT["dbl_dx"], xl + LT["dbl_dx"])
        dbl = sub(B_(T / 2, *wl), B_(T + LT["dbl_t"], *wl))                               # 덧벽 껍질 (그 x 구간만)
        fus_add.append(inter(dbl, box(xl - LT["dbl_dx"], xl + LT["dbl_dx"], s * 30.0, s * 200.0, bz0, zs - K)))
        R_B.append(inter(dbl, box(xl - LT["dbl_dx"], xl + LT["dbl_dx"], s * 30.0, s * 200.0, hz0, kz1)))
        keep_out.append(box(xl - LT["dbl_dx"] - 1.5, xl + LT["dbl_dx"] + 1.5, s * 30.0, s * 200.0, -200, 300))
        rec = {"id": site["id"], "x": xl, "side": s, "screws": []}
        for sc in site["screws"]:
            hx, _, hz = sc["pos"]
            Os, _t, n = oml.frame_side(hx, hz, s)
            pl = _plane(Os, n)
            boss = _lcyl(pl, LT["boss_d"], -fc.LATCH["boss_depth_min"], 1.0)
            hole = _latch_insert_tool(Os, -n, LT["ins_depth"])
            head = Os + n * LT["plate_t"]
            kind = sc["head_surface"]
            lab = (f"M3×{sc['screw_len']} 걸쇠 {'본체' if kind == 'latch_body' else '걸이판'} ({site['id']}, {fc.LATCH['product']}) — "
                   f"머리는 걸쇠 판 위 (돌출 예외 CR-H2), 옆 겉면 법선으로 곧게 → 인서트")
            if kind == "latch_body":
                fus_add.append(boss)
                # 코 2 쪽은 챔퍼 없는 Ø4.2 원통만 (조각 finish 에서 다른 도구 20 여 개와 한 번에 빼면 챔퍼 원뿔이 든 도구가 또 조용히 실패 —
                # 2026-10-11 시험 x 237.35 L). 인서트 입구 다듬기는 열압입 때 (걸쇠 판이 덮음)
                fus_tools.append(cl._plane(Os, -n).location * cl._cyl(cl.INSERT_D / 2, -LT["ins_depth"], 1.0))
                fus_hw.append(("screw", head, -n, dict(id=sc["id"], screw_len=sc["screw_len"], head_surface=kind, label=lab, d=cl.SCREW_D,
                                                        length=fc.LATCH["boss_depth_min"], counterbore=None)))
                fus_hw.append(("insert", Os, -n, dict(id=sc["id"] + "-ins", label=f"M3 인서트 걸쇠 본체 보스 ({site['id']})", d=cl.INSERT_D,
                                                        depth=LT["ins_depth"], chamfer=0.0, no_teardrop=True)))
                fus_ins.append((tuple(Os), tuple(-n)))
            else:
                R_B.append(boss)
                holes_B.append(hole)
                hw_B.add("screw", head, -n, id=sc["id"], screw_len=sc["screw_len"], head_surface=kind, label=lab, d=cl.SCREW_D,
                         length=fc.LATCH["boss_depth_min"], counterbore=None)
                hw_B.add("insert", Os, -n, id=sc["id"] + "-ins", label=f"M3 인서트 걸쇠 걸이판 보스 ({site['id']})", d=cl.INSERT_D,
                         depth=LT["ins_depth"], chamfer=cl.INSERT_CHAMFER)
                ins_B.append((tuple(Os), tuple(-n)))
            rec["screws"].append({"id": sc["id"], "pos_head": [round(v, 2) for v in head], "dir": [round(v, 3) for v in -n], "on": kind})
        latch_info.append(rec)
    log(f"해치 rev3.8: 걸쇠 자리 ({time.time() - t0:.0f} s)")
    # ---- 해치 판 공통 (속 − 덧붙임)
    R = ribs(H38_RIB_X["A"], -1) + ribs(H38_RIB_X["B"], +1)
    for a, b in ((40.0, XJ - 8.0), (XS + 2.0, x2 - 8.0)):
        R.append(sub(box(a, b, -rib_t / 2, rib_t / 2, hz0, 300), I_rib))                 # 가운데 세로 리브
    I_str = B_(H38_STRINGER[1])
    for ys in H38_STRINGER[0]:                                                            # B 세로 보강 (어깨 위)
        for sg in (1, -1):
            R.append(sub(box(XS + 2.0, x2 - 8.0, sg * ys - rib_t / 2, sg * ys + rib_t / 2, hz0, 300), I_str))
    R.append(sub(box(XA, XJ - K, -200, 200, hz0, zs + band_h), I_band))                  # A 아래 가장자리 띠
    R.append(sub(box(XS + H38_OPEN["band_dx"], x2 - 5.5, -200, 200, hz0, zs + band_h), I_band))   # B 띠 (A 혀 끝 뒤 ~ 뒤 턱 앞)
    rw, rh = H38_RIDGE[2], H38_RIDGE[3]
    for dx in H38_RIDGE[:2]:                                                              # B 누름 띠 (A 혀 위)
        wr = W(XJ + dx, XJ + dx + rw)
        R.append(inter(sub(B_(T / 2, *wr), B_(T + rh, *wr)), box(XJ + dx, XJ + dx + rw, -200, 200, hz0, 300)))
    H = sub(Hraw, sub(I_T, *R, *R_B))
    log(f"해치 rev3.8: 판 ({time.time() - t0:.0f} s)")
    # ---- A: 앞 혀 (기수 지붕 밑) + 뒤 혀 (B 밑)
    A = inter(H, box(XA, XJ - K, -200, 200, hz0, 300))
    ti0 = NT["inset"][0]
    ti1 = NT["inset"][1]
    ty = NT["y_half"]
    wt = W(min(NT["x"][0], NT["neck_x_min"]), NT["x"][1] + 1.0)                        # 앞 혀·목 x 구간
    tongue = inter(sub(B_(ti0, *wt), B_(ti1, *wt)), box(NT["x"][0], NT["x"][1], -ty, ty, H38_NOSE_ZLO, 300))
    neck = inter(sub(B_(T / 2, *wt), B_(ti0, *wt)), box(NT["neck_x_min"], NT["x"][1], -ty, ty, H38_NOSE_ZLO, 300))
    tongue = sub(add(tongue, neck), inter(sub(B_(0.0, XA, wt[1]), B_(T + 0.3, XA, wt[1])), box(XA, NT["x"][1] + 1.0, -200, 200, -200, zs + K)))
    wj = W(XJ - 4.0, XS)                                                                  # A 뒤 혀 x 구간
    tab = inter(sub(B_(T + AB["clr"], *wj), B_(T + AB["clr"] + AB["t"], *wj)), box(XJ - 4.0, XS, -200, 200, hz0, 300))
    con = inter(sub(B_(T / 2, *wj), B_(T + AB["clr"] + AB["t"], *wj)), box(XJ - 4.0, XJ - K, -200, 200, hz0, 300))
    A = add(A, tongue, tab, con)
    # ---- B: 뒤 혀 (닫힌 지붕 밑)
    # B 구역 = 앞 옆 아래 모서리 (열기 궤적) 를 뺀 L 모양 상자 하나로 교집합 (B 를 만든 뒤 상자를 빼면 OCC 가 조용히 실패 — 2026-10-11)
    sc_dx, sc_z = H38_OPEN["side_cut"]
    Bp = inter(H, add(box(XJ + K + sc_dx, x2 - K, -200, 200, hz0, 300), box(XJ + K, x2 - K, -200, 200, sc_z, 300)))
    RR = H38_REAR
    rz = zs + RR["z_min_above_seam"]
    ry = RR["y_half"]
    wq = W(x2 + RR["tongue_dx"][0], x2 + RR["tongue_dx"][1])                            # B 뒤 혀·목 x 구간
    rt = inter(sub(B_(ti0, *wq), B_(ti1, *wq)), box(x2 + RR["tongue_dx"][0], x2 + RR["tongue_dx"][1], -ry, ry, rz, 300))
    rn = inter(sub(B_(T / 2, *wq), B_(ti0, *wq)), box(x2 + RR["tongue_dx"][0], x2 + RR["neck_dx1"], -ry, ry, rz, 300))
    Bp = add(Bp, rt, rn)
    _DEBUG["B_pre"], _DEBUG["holes_B"], _DEBUG["hw_B"] = Bp, holes_B, hw_B
    # 걸이판 인서트 구멍 Ø4.2 (B 출력 = 앞끝 베드, 구멍 축 ±y 수평). 티어드롭은 넣지 않음: 겉면 근처 티어드롭 도구가 B-spline 겉면과 얇은 조각 면을
    # 만들어 STL 곡면 오차 1.08 mm (문턱 0.05) — 2026-10-11 시험. Ø4.2 수평 구멍 윗부분은 다리 4.2 mm 로 출력 (인서트를 열로 눌러 넣으며 다듬음)
    Bp = sub(Bp, *holes_B)
    log(f"해치 rev3.8: A·B ({time.time() - t0:.0f} s)")
    # ---- 동체 쪽 (코 1·코 2): 둘레 턱, 세움턱, 기수 지붕 덧판, 뒤 지붕 덧판, 뒤 턱, 걸쇠 덧벽·보스
    # 조각 (코 1 · 코 2) 마다 그 x 구간의 inset 몸으로 따로 만듦 (2026-10-13 hatch_diag F2: 전체를 만든 뒤 조각 상자로 자르면
    # 코 1 (x 0–207) 면이 해치 전체 길이 곡면을 참조 → STEP 부풀음). 형상은 같음 (같은 곡면을 매듭 추출로 자른 것)
    uw, uh = LG["upright_wh"]
    l0 = T + band_t + H38_LIP_CLR
    rd0, rd1 = LG["rear_ledge_dx"]
    cuts_all = SH.IF.fus_cuts(g)

    def rail_piece(pa, pb):
        """조각 x 구간 [pa, pb] 에 붙는 동체 쪽 턱·덧판 (구간 밖은 만들지 않음)"""
        def hit(a, b):
            return a < pb + 0.01 and b > pa - 0.01
        parts_ = []
        sa, sb = max(XA, pa - 0.01), min(x2 + K, pb + 0.01)
        if sa < sb:
            ws = W(sa, sb, 2.0)
            shelf = inter(sub(B_(T / 2, *ws), B_(LG["w"], *ws)), box(sa, sb, -200, 200, zs - K - LG["t"], zs - K))
            if hit(XA, LG["skip_x_lt"]):
                shelf = sub(shelf, box(XA, LG["skip_x_lt"], -LG["skip_y_half"], LG["skip_y_half"], -200, 300))
            for c in [q for q in cuts_all if XA < q < x2 and sa - 15 < q < sb + 15]:
                if SH.joint_dir(cuts_all, SH.IF.centre_x(g)[0], c) == 0 and SH.bond_on():
                    shelf = sub(shelf, SH.band_tab_notch(oml, g, c))                         # 접착 띠 멈춤 혀 홈
            parts_.append(shelf)
        for a, b in LG["uprights_x"]:                                                     # 세움턱 토막
            if hit(a, b):
                wu = W(a, b)
                lp = inter(sub(B_(l0, *wu), B_(l0 + uw, *wu)), box(a, b, -200, 200, zs - K - 0.5, zs + uh))
                parts_.append(sub(lp, *keep_out))
        if hit(*NT["roof_plate_x"]):                                                       # 기수 지붕 덧판
            wn = W(*NT["roof_plate_x"])
            parts_.append(inter(sub(B_(T / 2, *wn), B_(T + NT["roof_plate_t"], *wn)),
                                box(NT["roof_plate_x"][0], NT["roof_plate_x"][1], -NT["roof_plate_y_half"], NT["roof_plate_y_half"], H38_NOSE_ZLO, zs - K)))
        if hit(x2 + RR["roof_dx"][0], x2 + RR["roof_dx"][1]):                              # 뒤 지붕 덧판
            wr_ = W(x2 + RR["roof_dx"][0], x2 + RR["roof_dx"][1])
            parts_.append(inter(sub(B_(T / 2, *wr_), B_(T + NT["roof_plate_t"], *wr_)),
                                box(x2 + RR["roof_dx"][0], x2 + RR["roof_dx"][1], -RR["roof_y_half"], RR["roof_y_half"], rz, 300)))
        if hit(x2 + rd0, x2 + rd1):                                                        # 뒤 턱
            wf = W(x2 + rd0, x2 + rd1)
            I_fl = B_(T + 0.3 + LG["t"], *wf)
            rfl = add(inter(sub(B_(T + AB["clr"], *wf), I_fl), box(x2 + rd0, x2 + K, -200, 200, zs - K - 0.5, 300)),
                      inter(sub(B_(T / 2, *wf), I_fl), box(x2 + K, x2 + rd1, -200, 200, zs - K - 0.5, 300)))
            parts_.append(sub(rfl, box(x2 + rd0 - 1, x2 + rd1 + 1, -RR["roof_y_half"] - 0.5, RR["roof_y_half"] + 0.5, rz - 1.0, 300)))   # 뒤 혀·덧판 자리
        parts_ += fus_add                                                                  # 걸쇠 덧벽·보스 (이미 국소)
        return inter(add(None, *parts_), box(pa - 0.01, pb + 0.01, -300, 300, -300, 400))
    log(f"해치 rev3.8: 동체 쪽 턱·덧판 준비 ({time.time() - t0:.0f} s)")
    opening = box(-5.0, x2 + K, -300, 300, zs - K, 400)
    for name, d in shells.items():
        a, b = d["x"]
        if a > x2 + 10:
            continue
        d.setdefault("pre", []).append(M(opening))
        d.setdefault("add", []).append(rail_piece(a, b))
        for kind, pos, dr, spec in fus_hw:
            if a + 1 < pos.X < b - 1:
                d["hw"].add(kind, pos, dr, **spec)
        for (pp, dd), tool in zip(fus_ins, fus_tools):
            if a + 1 < pp[0] < b - 1:
                d["ins"].append((pp, dd))
                d.setdefault("tools", []).append(tool)
        d["notes"].append(f"rev3.8 넓은 해치 개구부 x {x1:g}–{x2:g} (옆 이음선 z {zs:g}, 칼선 {2 * K:g}), 둘레 턱 {LG['w']:g}×{LG['t']:g}, "
                          f"세움턱 {uw:g}×{uh:g} 토막, 기수·뒤 지붕 덧판, 뒤 턱, 걸쇠 본체 보스 Ø{LT['boss_d']:g} + 덧벽 {LT['dbl_t']:g} (인서트)")
        log(f"{name}: 해치 개구부·턱·걸쇠 보스")
    print_A = "뒤끝 (x {:.1f}, 뒤 혀 끝면) 을 베드에 (위 = −x), 브림 8 mm. 서포트 명시: 앞 혀 아랫면 x 약 11 (z 6~15), 목 뒷면 x {:g}".format(XS, NT["x"][1])
    print_B = (f"앞끝 (x {XJ:.1f}) 을 베드에 (위 = +x, 뒤 혀가 위), 브림 8 mm. 리브 45° 기울임 (+x). 걸이판 인서트 구멍 Ø4.2 수평 (티어드롭 없음 — 짧은 다리)")
    meta_c = {"seam_z": zs, "kerf": 2 * K, "src": "fus_common rev3.8 (CR-H1·H2), concepts/wide_hatch v2"}
    hA = fc.Part("fus_hatch_A", A, "PLA", "shell", fc.NOSE_UP, hw_A,
                 meta={**meta_c, "x_range": [NT["x"][0], XS], "print": print_A,
                       "notes": [f"해치 A x {x1:g}–{XJ:.1f} (겉), 앞 혀 (기수 지붕 덧판 밑, x {NT['x'][0]:g}–{NT['x'][1]:g}, y ±{ty:g}, inset {ti0:g}–{ti1:g}, 틈 {NT['clr']:g})",
                                 f"뒤 혀 x {XJ:.1f}–{XS:.1f} (B 앞 가장자리 밑 {AB['L']:g}, 두께 {AB['t']:g}, 외피 안쪽 + {AB['clr']:g}) — B 걸쇠가 누름",
                                 f"가로 리브 {len(H38_RIB_X['A'])} (45° 기울임, 깊이 {rib_d:g}) + 세로 1, 띠 {band_t:g}×{band_h:g}. 나사 없음"]})
    hB = fc.Part("fus_hatch_B", Bp, "PLA", "shell", fc.NOSE_DOWN, hw_B, inserts=ins_B,
                 meta={**meta_c, "x_range": [XJ, x2 + RR["tongue_dx"][1]], "print": print_B,
                       "notes": [f"해치 B x {XJ:.1f}–{x2:g} (겉), A 뒤 혀 위 누름 띠 2 (x {XJ + H38_RIDGE[0]:.1f}, {XJ + H38_RIDGE[1]:.1f}, 높이 {rh:g})",
                                 f"뒤 혀 x {x2 + RR['tongue_dx'][0]:.1f}–{x2 + RR['tongue_dx'][1]:.1f} (닫힌 지붕 덧판 밑, y ±{ry:g}, z ≥ {rz:g})",
                                 f"걸쇠 걸이판 보스 2×2 (Ø{LT['boss_d']:g}, 인서트 깊이 {LT['ins_depth']:g}) + 덧벽 {LT['dbl_t']:g} — {fc.LATCH['product']} [확인 필요: 실물 치수]",
                                 f"가로 리브 {len(H38_RIB_X['B'])} (45° 기울임 +x) + 세로 1, 띠 {band_t:g}×{band_h:g}"]})
    info = {"rev": "3.8", "x": [x1, x2], "seam_z": zs, "AB_seam_x": XJ, "panels": {"A": [x1, XS], "B": [XJ, x2]},
            "latch": latch_info, "t_s": round(time.time() - t0, 1)}
    return [hA, hB], info


def build_firewall(g, oml, shells, log=print):
    T = oml.T
    fw = fc.firewall_pattern(g)
    L = oml.L
    x0, x1 = fw["x0"], fw["x1"]
    M = SH.k_of
    xa_ = FW_LUG[0] - 15.0
    I, I2, Ih = (SH.k_body(oml, t, xa_, L + 2.0) for t in (T, T + LIP_T, T / 2))
    # 판 = 끝 단면(가장 작음)을 T + 0.15 안쪽으로 → x0..x1 프리즘 (NURBS: 둘레 = 주기 스플라인 면 하나)
    poly = oml.section(L, T + 0.15)
    if SH.is_nurbs():
        from build123d import Edge
        ring_ = poly.exterior
        pts = [Vector(x0, *ring_.interpolate(t).coords[0]) for t in np.linspace(0, ring_.length, 121)[:-1]]
        F = Solid.extrude(Face(Wire([Edge.make_spline(pts, periodic=True)])), Vector(x1 - x0, 0, 0))
    else:
        pts = [Vector(x0, float(y), float(z)) for y, z in list(poly.exterior.coords)[:-1]]
        F = Solid.extrude(Face(Wire.make_polygon(pts, close=True)), Vector(x1 - x0, 0, 0))
    hw_f = cl.HwLog()
    hw_t = cl.HwLog()
    lugs, lug_env, skin_pads, pad_env, holes_t, ins_tools, ins_f = [], [], [], [], [], [], []
    for i, (yy, zz) in enumerate(fw["radial_screws_yz"]):
        s = 1 if yy > 0 else -1
        Os, t, n = oml.frame_side(FW_SCR_X, zz, s)
        pl = _plane(Os, n)
        skin_pads.append(SH.k_int(M(_lbox(pl, -6.0, L + 1 - FW_SCR_X, -6.0, 6.0, -FW_SKIN_PAD, 1.0)), SH.k_slab(FW_SCR_X - 10, L)))
        pad_env.append(_lbox(pl, -6.3, L + 2 - FW_SCR_X, -6.3, 6.3, -FW_SKIN_PAD - 0.3, 1.0))
        lugs.append(SH.k_int(M(_lbox(pl, FW_LUG[0] - FW_SCR_X, x1 - FW_SCR_X, -FW_LUG[1], FW_LUG[1], -(FW_SKIN_PAD + 0.3 + 8.5),
                                     -(FW_SKIN_PAD + 0.3))), I))
        lug_env.append(_lbox(pl, FW_LUG[0] - 0.3 - FW_SCR_X, x1 + 1 - FW_SCR_X, -FW_LUG[1] - 0.3, FW_LUG[1] + 0.3,
                             -(FW_SKIN_PAD + 9.2), -(FW_SKIN_PAD + 0.2)))
        jid = f"fus-firewall-{'R' if s > 0 else 'L'}{1 + i % 2}"
        holes_t.append(cl.clearance_hole(Os, -n, length=FW_SKIN_PAD, counterbore=True, log=hw_t, id=jid, screw_len=fw["radial_screw_len"],
                                         head_surface="side", label="M3×8 방화벽 반경 나사 (꼬리 옆면 바깥에서 곧게, 머리 묻힘)"))
        ip = Os - n * (FW_SKIN_PAD + 0.3)
        ins_tools.append(cl.insert_hole(ip, -n, log=hw_f, label="M3 인서트 방화벽 러그 (막힌 구멍)"))
        hw_f.items[-1]["id"] = jid + "-ins"
        ins_f.append((tuple(ip), tuple(-n)))
    F = SH.k_add(M(F), *lugs)
    F = SH.k_sub(F, *[M(q) for q in pad_env + [fc.cyl((x0 - 20, 0, fw["zc"]), (1, 0, 0), 40, fw["centre_bore"])] + ins_tools
                      + SH.teardrop_tools(hw_f.items, (-1, 0, 0))])
    pad_v = 3.14159 * ((fw["pad_D"] / 2) ** 2 - (fw["centre_bore"] / 2) ** 2) * fw["t"]
    lug_v = sum(SH.k_volume(q) for q in lugs)
    rule = cl.LIGHT_RULES["block"]
    fwp = fc.Part("fus_firewall", F, "PLA", "light", fc.NOSE_UP, hw_f, inserts=ins_f,
                  meta={"x_range": [FW_LUG[0], x1], "print": "뒷면(x 765)을 베드에, 러그가 위로 — 서포트 없음",
                        "light": {"wall": rule["wall"], "infill": rule["infill"], "rule": "LIGHT_RULES block"},
                        "modifier_100": {"pad_mm3": round(pad_v, 1), "lugs_mm3": round(lug_v, 1),
                                         "note": "Ø56 패드·러그(인서트 둘레) 채움 100 % — export 의 light 무게에 안 들어감, 보고서 무게에 더함"},
                        "air_gap": f"마운트 ↔ 방화벽 공기 틈 ≥ {fw['air_gap']:g} mm (REV3 4-2 6번, fus_common.FW_AIR_GAP) — 스페이서 구입품, 판 뒷면 x {x1} 기준",
                        "motor": fw["motor"], "motor_pattern": "[확인 필요 B9] — 구멍 없음, 가운데 Ø56 꽉 찬 패드",
                        "pad_D": fw["pad_D"], "air_gap_min": fw["air_gap"],
                        "notes": [f"방화벽 판 x {x0}–{x1} (두께 {fw['t']:g}) + 반경 나사 러그 4 (x {FW_LUG[0]:g}–{x1}), 인서트 4 막힌 구멍",
                                  f"가운데 Ø{fw['pad_D']:g} 패드·러그 채움 100 % (슬라이서 modifier), 나머지 light: 벽 {rule['wall']:g} + 채움 {rule['infill'] * 100:g} % (LIGHT_RULES block)",
                                  f"AT3520 (Ø43×65) 시판 마운트 볼트 패턴 [확인 필요 B9] → 구멍 없음. 가운데 배선 Ø{fw['centre_bore']:g}",
                                  f"마운트 ↔ 방화벽 공기 틈 ≥ {fw['air_gap']:g} (나일론 스페이서 + 알루미늄 열차단판, 구입품)"]},
                  fill=rule["infill"])
    # rev3.3 리뷰 D1: modifier 100 % 솔리드 (기체 좌표) → parts_fuselage.export_parts 가 cadlib.export_part(modifiers=) 로 넘김
    #   → out/stl/fus_firewall__mod100.stl + manifest 무게에 포함 (REQUIREMENTS 31 "보스는 꽉 채움 100 %")
    fwp.modifiers = [fc.cyl((x0, 0.0, fw["zc"]), (1, 0, 0), x1 - x0, fw["pad_D"]), *lugs]   # 메시 커널이면 러그는 manifold → export 에서 거름
    fwp.meta["modifier_100"]["note"] = "Ø56 패드·러그(인서트 둘레) 채움 100 % — out/stl/fus_firewall__mod100.stl, manifest 무게에 포함 (rev3.3 리뷰 D1)"
    # 꼬리 조각: 외피 패드 + 멈춤턱 (러그 자리 비움) + 나사 구멍
    d = shells["fus_tail"]
    stop = SH.k_sub(SH.k_int(Ih, SH.k_box(x0 - 2.1, x0 - 0.1, -200, 200, -200, 250)), I2, *[M(q) for q in lug_env])
    d.setdefault("add", []).extend([*skin_pads, stop])
    d.setdefault("tools", []).extend(holes_t)
    d["hw"].items += hw_t.items
    d["notes"].append(f"방화벽 소켓: 멈춤턱 x {x0 - 2.1:.1f}–{x0 - 0.1:.1f} (폭 {LIP_T:g}), 반경 나사 패드 4 (두께 {FW_SKIN_PAD:g}, 카운터보어 — 돌출 없음), "
                      "방화벽은 뒤에서 밀어 넣음 (패드 자리 홈)")
    log("방화벽 + 꼬리 소켓")
    return fwp
