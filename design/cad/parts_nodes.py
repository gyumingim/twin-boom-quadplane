"""parts_nodes.py — rev3.1 노드 모듈: 붐 ↔ 스파 교차부의 작은 클램프 (build123d 0.11)

    python parts_nodes.py            → 파트 만들기 + 검사 + STL/STEP/매니페스트(CAD_OUT 또는 out/) + 그림
    from parts_nodes import build; parts = build()      # {이름: Solid}

좌표: x 코 끝 +뒤, y 오른쪽 +, z 위 +, mm. 오른쪽(+y)을 만들고 왼쪽은 XZ 평면 대칭.
외곽·구멍·나사 자리는 모두 iface_wing_node.node_clamps(g) / geom.load() 에서 (숫자 복사 없음).

rev3.1 구성 (REV3_1_REQUIREMENTS 5-2, 사용자 결정 2026-10-05: 블록류 = 꽉 찬 외형 + 벽 3~5 + 자이로이드 5 %)
  node_clamp_main_R/L   붐 × 주 스파 교차. 분할면(붐 축 높이) 위 = 꽉 찬 외형, 윗면 = 날개 OML (wing_N 창 안에서 날개 겉면).
                        y 방향 계단 구멍: 중앙 스파 끝 Ø25.2 (y ≤ LenC/2 + 0.5) → 바깥 스파 Ø18.3 (계단 = 중앙 스파 끝 받침).
                        x 방향 붐 반쪽 홈 Ø25.2 (분할면 쪽 입구 0.3×45° 모따기, D2). 분할면에 캡 나사용 인서트 4개 (위로).
                        wing_N 고정 혀는 SKIN_TABS = False 라 없음.
  node_cap_main_R/L     붐 아래 반쪽 캡. M3×20 4개, 아래 겉면 카운터보어에서 위로 곧게.
  node_clamp_rear_R/L   붐 × 뒤 튜브 교차. 뒤 튜브 Ø10.2 관통 + 붐 반쪽 홈, 인서트 4개 (N3 2026-10-07, 이전 2개).
  node_cap_rear_R/L     뒤 캡, M3×20 4개 (x = xRear ± 7).

노드 클램프 개선 (사용자 승인 2026-10-07, iface 62169e9) — 이 파일 반영:
  N1 분할면 틈 CAP_GAP = IF.CLAMP_SPLIT_GAP (1.0, 이전 0.3), 붐 홈 지름 = IF.boom_groove_d(g) (실측 전 25.2, 실측 후 실측 + 0.1).
  N2 주 캡 홈 바닥에 회전 방지 핀 Ø3.2 (IF.anti_rot_pin) — 붐 아래 벽 Ø3.5 구멍 (iface_boom.boom_holes)에 꽂힘. 핀 둘레 r 3 modifier 100 %.
     캡은 바닥을 베드에 (핀이 위로 서서 서포트 없음), 그래서 캡 홈은 티어드롭 용골 없이 둥근 홈.
  N3 뒤 캡 나사 4개 (iface cap_screws 를 그대로 따름).
  N4 인서트 ↔ 붐 홈 벽: 캡 y 반폭을 나사 y 에서 계산 (low_half_w), 나사 y 를 ±18 로 벌리면 (iface 변경, 통합 담당 요청) 2.3 → 3.3 mm.
  N5 출력 방향은 그대로 (클램프 분할면 베드). 시편: tool_clamp_coupon_* → out_tools/ (기체 무게·출력 목록 밖).
리뷰 clamp_nodes_review.md 반영 (2026-10-07, 노드 담당 몫):
  D1(가) [rev3.1, rev3.3 에서 취소] 캡 인서트 16자리 (+ 시편 위 반쪽) 입구 모따기 1.0 → 0.5 예외. 지금은 CAP_INSERT_CHAMFER = 1.0 (REQ).
  D2 클램프·시편 위 반쪽 붐 홈 두 가장자리에 분할면(베드) 쪽 GROOVE_MOUTH_CH 0.3×45° 모따기 (첫 층 퍼짐 0.1~0.2 + 슬라이서 보정 0.15).
     → (rev3.1 당시) 인서트 ↔ 홈 벽 분할면 1.5. rev3.3 (모따기 1.0, 나사 ±18): 분할면 첫 층 2.0, 깊은 곳 3.3. 2.0 미만은 WARN.
  rev3.3 (DECISIONS 2026-10-08, iface d106fda): 캡 나사 y ±18 (IF.CAP_SCREW_DY) + 인서트 입구 모따기 1.0 (IF.CAP_INSERT_CHAMFER, D1 0.5 취소)
     → 분할면 첫 층 홈 벽 2.0, 옆벽 첫 층 1.4 (WARN, 리뷰 D4). 클램프 윗면 = 날개 OML B-spline 면 2개 (붐 y 에서 나뉨, under_upper).
  rev3.3 리뷰 (rev3_3_nodes_review.md): D1 마개 보스 modifier Ø7 → Ø8.2 (NOSE_BOSS_MOD_R), D3 윗면 점검 강화, D4 옆벽 첫 층 값, D5 주석.
  D6 캡 출력 메모: 카운터보어 어깨 = 베드 쪽 고리 브리지. D9 클램프 출력 메모의 혀 서포트 문구 삭제.
  node_spar_ring_in_R/L, node_spar_ring_out_R/L
                        바깥 스파 겹침 이음 고리 2개 OD 22.9 / ID 18.2 × 15 (겹침 75 의 양 끝, 중앙 스파 속 y 287–302 · 347–362)
                        [확인 필요 R2], 채움 100 %. rev3.1 fix: 75 mm 통관 부싱 → 양 끝 고리 (겹침 모멘트는 양 끝 지압 짝힘으로만 전달).
  node_boom_nose_R/L    붐 앞끝 PLA 마개 (rev3 그대로, 출력만 gyroid block).
  (리프트 모터 마운트 = 구입품 참조 형상만 bought_lift_mount_M1..4, MN501-S 바닥 PCD [확인 필요 B5])

출력: 클램프·캡·마개 = profile "block" (벽 3 + 자이로이드 5 %). 캡도 벽 3 (무게, iface profile "block5" 와 다름 → 통합 담당 결정 D5).
      modifier 100 %: 붐 홈 둘레 3 mm (전 길이), 인서트·캡 나사 보스 r 4.5 (마개 r 4.1), 스파·뒤 튜브 소켓은 입구 양 끝 10 mm 만 (D4, 통합 담당 승인 대기).
      wing_N 고정 혀는 기본 없음 (SKIN_TABS = False, iface 혀 자리가 스파 구멍 속).
막힌 값: B1 붐 회전 고정 = N2 주 캡 핀으로 해결 (스파 쪽 핀은 여전히 없음), R2 스파 겹침 이음 = 부싱은 만들되 사용자 확인 전.
"""
from __future__ import annotations

import copy
import math
import os
import sys
import time
from pathlib import Path

from build123d import Box, Edge, Face, Location, Plane, Pos, Rot, Solid, Vector, Wire

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cadlib as cl  # noqa: E402
import geom  # noqa: E402
import iface_wing_node as IF  # noqa: E402

import iface_boom as IB  # noqa: E402  (붐 드릴 구멍 · 시편 사양, 통합 담당)

try:
    import iface_tail as IT  # noqa: E402
except Exception:  # noqa: BLE001
    IT = None

SQ2 = math.sqrt(2.0)

# ------------------------------------------------------------------ 노드 모듈 고유 상수 (위치·지름은 geom / iface)
LOW_WALL_OUT = 2.4     # 캡 나사 인서트 구멍 ↔ 노출부·캡 옆면 벽 (≥ INSERT_WALL 2.0 점검)
LOW_HALF_W_MAX = 22.5  # 노출부·캡 y 반폭 상한 (창 반폭 22.5 이하 → wing_N 과 겹치지 않음, rev3.1 리뷰)
SPAR_RING_L = 15.0     # 스파 겹침 이음 고리 길이 (양 끝 2개, 지압 ≈ Mjoin / (겹침 − 고리) / (Ø18 × 고리), 추정)
CAP_GAP = IF.CLAMP_SPLIT_GAP   # N1: 캡 윗면 ↔ 분할면 (그린 상태). 조인 뒤 남는 틈 = IF.clamp_residual_gap(g) (추정)
TD_FLAT = 1.0          # 수평 구멍 티어드롭 지붕을 r + TD_FLAT 에서 평평하게 자름 (윗면·이웃 구멍을 뚫지 않게, 다리 ≤ 9 mm)
SPAR_STEP_CLR = 0.5    # 중앙 스파 끝 ↔ 계단 면
MOD_RING = IF.CLAMP_WALL   # 붐 홈(클램프 자리) 둘레 modifier 100 % 두께 (3.0)
SOCK_MOUTH = 10.0      # 스파 소켓은 입구(양 끝) 10 mm 만 modifier 100 % (가운데는 벽 3줄 — 지압 0.3 MPa, 추정. 노드 무게 목표 150~180)
MOD_BOSS_R = 4.5       # 클램프 인서트·캡 나사 보스 modifier 반지름 (Ø9 ≥ 8, REQ 31). rev3.3: 5.0 → 4.5 (= 인서트 r 2.1 + LOW_WALL_OUT 2.4, 나사 y ±18 로 캡이 넓어져 +4.6 g → 관문 185 안으로)
NOSE_BOSS_MOD_R = cl.INSERT_BOSS_D / 2   # rev3.3 리뷰 D1: 붐 앞끝 마개 인서트 보스 modifier r 4.1 (Ø8.2 ≥ 8, REQ 31). 옛 MOD_BOSS_R − 1.0 은 r 4.5 로 줄며 Ø7 이 됐음
BOSS_MOD_MIN_D = 8.0   # REQUIREMENTS 31줄 "보스 외경 ≥ 8 mm, 100 %" — 모든 인서트 보스 modifier 지름 하한 (점검)
TAB_SPAR_CLR = 1.0     # wing_N 고정 혀 ↔ 스파 구멍 최소 틈
SKIN_TABS = False      # iface skin_tabs (wing_N ↔ 주 클램프 M3×8). False = 혀 없음 (wing_N 은 스파·뒤 튜브·겹침 혀로 이미 고정, −약 6 g)
NOSE_SPIGOT, NOSE_L = 13.5, 16.0
NOSE_SCREW_X = IB.BOOM_NOSE_HOLE_FROM_END   # 앞끝 마개 나사 = 붐 앞끝 면 + 6 (드릴 지그 J-nose 와 같은 값)
SCREW_ALLOWED = cl.SCREW_LENGTHS
DRIVER_PATH, DRIVER_R = 80.0, 3.0
CLAMP_PROFILE, CAP_PROFILE = "block", "block"
CAP_INSERT_CHAMFER = IF.CAP_INSERT_CHAMFER   # rev3.3 N4: 1.0 (REQUIREMENTS 입구 챔퍼 1 mm). 나사 y ±18 (IF.CAP_SCREW_DY) → 분할면 홈 벽 2.0. rev3.1 D1(가) 0.5 예외 취소
GROOVE_MOUTH_CH = 0.3      # D2: 위 반쪽 붐 홈 입구(분할면 = 베드 면) 45° 모따기 (첫 층 퍼짐 0.1~0.2 대책, 추정). 0.5 는 D1 벽을 1.3 으로 되돌려 0.3


# ------------------------------------------------------------------ 작은 도구
def biggest(shape, what="", tol=1.0):
    sols = shape.solids() if hasattr(shape, "solids") else [shape]
    big = [s for s in sols if s.volume >= tol]
    if len(big) != 1:
        raise RuntimeError(f"{what}: 솔리드 {len(big)}개 {[round(s.volume, 1) for s in sols]}")
    return big[0]


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def xcyl(r, x0, x1, y, z):
    return Solid.make_cylinder(r, x1 - x0, Plane(origin=(x0, y, z), z_dir=(1, 0, 0)))


def ycyl(r, y0, y1, x, z):
    return Solid.make_cylinder(r, y1 - y0, Plane(origin=(x, y0, z), z_dir=(0, 1, 0)))


def mirror_y(s):
    return s.mirror(Plane.XZ)


def mirror_hw(hw: cl.HwLog) -> cl.HwLog:
    m = cl.HwLog()
    for it in hw.items:
        it2 = copy.deepcopy(it)
        it2["pos"][1] = -it2["pos"][1]
        it2["dir"][1] = -it2["dir"][1]
        if "axis" in it2:
            it2["axis"][1] = -it2["axis"][1]
        for k in ("id", "head_part", "insert_part"):
            if it2.get(k):
                it2[k] = it2[k].replace("_R", "_L").replace("@R", "@L")
        m.items.append(it2)
    return m


def log_screw(hw: cl.HwLog, sid, pos, axis, L, surface, cb_depth, label, **kw):
    """나사 기록 규약: pos = 머리 쪽 겉면(카운터보어 입구), dir = 머리 → 부품, screw_len 8|12|20"""
    assert L in SCREW_ALLOWED, (sid, L)
    hw.add("screw", pos, axis, id=sid, axis=[round(float(v), 4) for v in Vector(axis).normalized()], screw_len=L,
           head_surface=surface, counterbore=[cl.CBORE_D, round(cb_depth, 3)] if cb_depth else None,
           label=f"M3x{L} SHCS {label}", d=cl.SCREW_D, **kw)


def td_bore(axis, c, r, a0, a1, up=True, flat=TD_FLAT):
    """수평 구멍 (axis 'x' | 'y', c = 나머지 두 좌표 (가로, z), a0..a1 = 축 범위) + 티어드롭 지붕(up) 또는 용골(아래),
    꼭대기는 r + flat 에서 평평 (다리 2(r√2 − r − flat))."""
    k, q, dd = r * SQ2, r / SQ2, r + flat
    s = 1 if up else -1
    pts = [(-q, s * q), (-(k - dd), s * dd), (k - dd, s * dd), (q, s * q), (0, 0)]
    if axis == "y":
        x, z = c
        cyl = ycyl(r, a0, a1, x, z)
        f = Face(Wire.make_polygon([Vector(x + u, a0, z + v) for u, v in pts], close=True))
        roof = Solid.extrude(f, (0, a1 - a0, 0))
    else:
        y, z = c
        cyl = xcyl(r, a0, a1, y, z)
        f = Face(Wire.make_polygon([Vector(a0, y + u, z + v) for u, v in pts], close=True))
        roof = Solid.extrude(f, (a1 - a0, 0, 0))
    return cyl.fuse(roof)


def cap_insert_hole(pos, direction=(0, 0, 1), chamfer=CAP_INSERT_CHAMFER, depth=cl.INSERT_DEPTH) -> Solid:
    """cl.insert_hole 과 같은 Ø4.2 × 6.7 구멍, 입구 모따기 chamfer (rev3.3 기본 IF.CAP_INSERT_CHAMFER 1.0)."""
    r = cl.INSERT_D / 2
    t = cl._cyl(r, -depth, cl.OVERSHOOT)
    t = t.fuse(cl._cone(r, r + chamfer, -chamfer, 0))
    t = t.fuse(cl._cyl(r + chamfer, 0, cl.OVERSHOOT))
    return cl._plane(pos, direction).location * t


def groove_mouth_chamfer(y_c, z_s, r, x0, x1, ch=GROOVE_MOUTH_CH) -> list:
    """D2: x 방향 홈 (중심 y_c, 분할면 z_s, 반지름 r) 두 가장자리의 분할면 쪽 ch×45° 모따기 프리즘 2개 (위 반쪽에서 뺄 것)."""
    out = []
    for sg in (-1, 1):
        ye = y_c + sg * r
        f = Face(Wire.make_polygon([Vector(x0, ye - sg * 0.3, z_s - 0.3), Vector(x0, ye + sg * (ch + 0.3), z_s - 0.3),
                                    Vector(x0, ye - sg * 0.3, z_s + ch + 0.3)], close=True))
        out.append(Solid.extrude(f, (x1 - x0, 0, 0)))
    return out


def groove_r(g) -> float:
    """N1: 붐 홈 반지름 (클램프·캡 같은 원, 붐 축 중심) = IF.boom_groove_d(g) / 2"""
    return IF.boom_groove_d(g) / 2


def low_half_w(g, C=None) -> float:
    """N4: 노출부·캡 y 반폭 = 캡 나사 |y − 붐 y| 최대 + 인서트 Ø/2 + LOW_WALL_OUT. 나사 y 는 iface (rev3.3: ±18 → 22.5
    = 상한 LOW_HALF_W_MAX = 창 반폭. 옛 ±17 → 21.5)."""
    NC = IF.node_clamps(g)
    yb = float(g.boom.y)
    cs = [c for k in ("main", "rear") for c in NC[k]["cap_screws"]] if C is None else C["cap_screws"]
    w = round(max(abs(c["pos"][1] - yb) for c in cs) + cl.INSERT_D / 2 + LOW_WALL_OUT, 3)
    assert w <= LOW_HALF_W_MAX + 1e-6, f"캡 y 반폭 {w} > 창 반폭 {LOW_HALF_W_MAX} — 나사 y 를 줄일 것"
    return w


def groove_wall(g) -> dict:
    """N4: 캡 나사 인서트 구멍 가장자리 ↔ 붐 홈 mm. 주·뒤 같은 y.
    insert_to_groove_mm = 모따기 아래 (깊이 ≥ 모따기, 인서트 몸통 자리). split_face_wall_mm = 분할면(첫 층) 값 =
    인서트 입구 모따기(CAP_INSERT_CHAMFER)와 홈 입구 모따기(GROOVE_MOUTH_CH)를 모두 뺀 값 (D1 리뷰: 옛 점검은 모따기를 빼고 잼)."""
    yb = float(g.boom.y)
    NC = IF.node_clamps(g)
    dy = min(abs(c["pos"][1] - yb) for k in ("main", "rear") for c in NC[k]["cap_screws"])
    deep = dy - cl.INSERT_D / 2 - groove_r(g)
    return {"screw_dy": round(dy, 2), "insert_to_groove_mm": round(deep, 2),
            "split_face_wall_mm": round(deep - CAP_INSERT_CHAMFER - GROOVE_MOUTH_CH, 2),
            "full_wall_from_split_mm": max(CAP_INSERT_CHAMFER, GROOVE_MOUTH_CH),
            "split_face_wall_old_mm": round(deep - cl.INSERT_CHAMFER, 2),
            "outer_wall_mm": round(low_half_w(g) - dy - cl.INSERT_D / 2, 2),
            # 리뷰 D4: 옆벽도 홈 쪽처럼 분할면(첫 층) 기준 = 인서트 입구 모따기 뺀 값 (옆면은 모따기 없음)
            "outer_wall_split_face_mm": round(low_half_w(g) - dy - cl.INSERT_D / 2 - CAP_INSERT_CHAMFER, 2),
            "outer_wall_full_from_split_mm": CAP_INSERT_CHAMFER, "low_half_w": low_half_w(g)}


# ------------------------------------------------------------------ 날개 윗면 아래 영역 (클램프 윗면 = OML)
def under_upper(g, y0, y1, x0, x1, nx=41):
    """y0..y1 에서 날개 윗면(OML) 아래 전체 (x0..x1, z 아래로 −100 까지) 로프트. 단면 y0 · (붐 y) · y1.
    rev3.3: 윗면 = 각 단면 OML 점 nx 개를 지나는 B-spline (옛 61점 꺾은선 → 윗면이 평면 조각 60개였음). 단면끼리는 ruled 로프트
    → 클램프 윗면 = B-spline 면 (단면 사이마다 하나, 붐 y 에서 나뉘어 2개; 매끈, 날개 겉면과 같은 점 위)."""
    ys = [y0] + ([float(g.boom.y)] if y0 < g.boom.y < y1 else []) + [y1]
    wires = []
    for y in ys:
        up, _ = g.wing_surf(y)
        xs = [x0 + (x1 - x0) * i / (nx - 1) for i in range(nx)]
        top = Edge.make_spline([Vector(x, y, up(x)) for x in xs])
        a, b = Vector(x1, y, up(x1)), Vector(x0, y, up(x0))
        c, d = Vector(x1, y, -100.0), Vector(x0, y, -100.0)
        wires.append(Wire([top, Edge.make_line(a, c), Edge.make_line(c, d), Edge.make_line(d, b)]))
    return Solid.make_loft(wires, ruled=True)


def lo_range(g, x0, x1, y):
    _, lo = g.wing_surf(y)
    v = [lo(x0 + (x1 - x0) * i / 20) for i in range(21)]
    return min(v), max(v)


# ------------------------------------------------------------------ 클램프
def tab_x(g, C):
    """wing_N 고정 혀 x: iface skin_tabs 는 x = 스파 축(473.75) 이라 스파 구멍(Ø25.2/Ø18.3)과 겹침 →
    스파 구멍 뒤 (x = xT + r_C + 틈 + 혀 반폭) 로 옮김. [통합 담당 요청: iface skin_tabs/skin_screws x 갱신]"""
    xT = float(g.wing.xTube)
    rC = float(g.K.node.bC) / 2
    w = C["skin_tabs"][0]["size"][0]
    return round(xT + rC + TAB_SPAR_CLR + w / 2, 2)


def clamp(g, which):
    """오른쪽 클램프 (윗 반쪽) → (Solid, HwLog, modifiers, info)"""
    NC = IF.node_clamps(g)
    C = NC[which]
    n, B, S = g.K.node, g.boom, g.spar
    x0, x1 = C["x"]
    y0, y1 = C["y"]
    zs = float(C["z_split"])
    yb, zB = float(B.y), float(B.z)
    rB = groove_r(g)                                   # N1
    LHW = low_half_w(g)                                # N4
    lmin, lmax = lo_range(g, x0, x1, yb)
    zlow = min(lmin, *(lo_range(g, x0, x1, y)[0] for y in (y0, y1))) - 0.3   # 노출부 윗면 (날개 아랫면 아래)
    hw = cl.HwLog()
    pid = C["id"]
    # 외형: 창 기둥 (y0..y1, 위 = OML, 아래로 zlow − 0.5 까지) ∪ 노출부 (y ± LHW, zs..zlow)
    # 2026-10-07: 노출부 윗면 zlow + 0.5 → zlow (창보다 넓은 노출부가 날개 아랫면 위로 0.2 나오던 것 정리)
    env = box(x0, x1, y0, y1, zlow - 0.5, 140).fuse(box(x0, x1, yb - LHW, yb + LHW, zs, zlow))
    uu = under_upper(g, min(y0, yb - LHW) - 1, max(y1, yb + LHW) + 1, x0 - 1, x1 + 1)
    s = biggest(env.intersect(uu), f"{pid} env")
    mods = [xcyl(rB + MOD_RING, x0 - 1, x1 + 1, yb, zB)]
    wz = [lambda w: xcyl(rB + w, x0 - 1, x1 + 1, yb, zB)]
    cuts = [td_bore("x", (yb, zB), rB, x0 - 1, x1 + 1, up=True)] + groove_mouth_chamfer(yb, zs, rB, x0 - 1, x1 + 1)   # D2
    info = {"groove_mouth_chamfer": GROOVE_MOUTH_CH, "insert_chamfer": CAP_INSERT_CHAMFER, "zlow": round(zlow, 2), "lo_range_at_boom_y": [round(lmin, 2), round(lmax, 2)],
            "boom_groove_d": round(2 * rB, 3), "boom_od_measured": IF.boom_od_measured(), "split_gap": CAP_GAP,
            "residual_gap_est": IF.clamp_residual_gap(g), "low_half_w": LHW, "cap_screws": len(C["cap_screws"])}
    if which == "main":
        xT = float(g.wing.xTube)
        zT = float(g.z_tube(yb))
        rC, rO = float(n.bC) / 2, float(n.bO) / 2
        ystep = float(S.LenC) / 2 + SPAR_STEP_CLR
        cuts += [td_bore("y", (xT, zT), rC, y0 - 1, ystep, up=True),
                 td_bore("y", (xT, zT), rO, ystep - 0.01, y1 + 1, up=True)]
        mods += [ycyl(rC + MOD_RING, y0 - 1, y0 + SOCK_MOUTH, xT, zT), ycyl(rO + MOD_RING, y1 - SOCK_MOUTH, y1 + 1, xT, zT)]
        wz += [lambda w: ycyl(rC + w, y0 - 1, ystep, xT, zT), lambda w: ycyl(rO + w, ystep - 0.01, y1 + 1, xT, zT)]
        info.update({"spar_step_y": round(ystep, 2), "spar_bore": [round(2 * rC, 2), round(2 * rO, 2)], "spar_z": round(zT, 2),
                     "wall_above_spar_td": round(min(g.wing_surf(y)[0](xT) for y in (y0, y1)) - (zT + rC + TD_FLAT), 2),
                     "web_boom_spar": round((zT - rC) - (zB + rB + TD_FLAT), 2)})
    if which == "main" and SKIN_TABS:
        # wing_N 고정 혀 2개 (±y 면, 인서트 위로) — x 는 tab_x (스파 구멍 피함)
        xt = tab_x(g, C)
        tw, tl, tt = C["skin_tabs"][0]["size"]
        tabs = []
        for k, sg in enumerate((-1, 1)):
            yf = y0 if sg < 0 else y1
            _, lo = g.wing_surf(yf + sg * tl / 2)
            zb = lo(xt) + IF.P
            ya, yz = sorted((yf - sg * 1.0, yf + sg * tl))
            tab = box(xt - tw / 2, xt + tw / 2, ya, yz, zb, zb + tt)
            tabs.append(tab)
            pin = Vector(xt, yf + sg * tl / 2, zb)
            cuts.append(cl.insert_hole(pin, (0, 0, 1)))
            hw.add("insert", pin, (0, 0, 1), id=f"{pid}-skin-{'io'[k]}", label="M3 insert (clamp tab <- wing_N lower surface M3x8)",
                   d=cl.INSERT_D, depth=cl.INSERT_DEPTH, chamfer=cl.INSERT_CHAMFER, mate_part="wing_NR",
                   mate_screw=f"M3x{IF.CLAMP_SKIN_SCREW} from wing_N lower surface (z {lo(xt):.2f}), head 3.2 + floor 2.0 + engage 6.0")
        s = s.fuse(*tabs)
        mods += tabs
        info["skin_tab_x"] = xt
        info["skin_tab_x_iface"] = C["skin_tabs"][0]["centre"][0]
    if which == "rear":
        xR, zR = float(g.wing.xRear), float(n.zR)
        rR = float(n.bR) / 2
        cuts.append(td_bore("y", (xR, zR), rR, y0 - 1, y1 + 1, up=True))
        mods += [ycyl(rR + MOD_RING, y0 - 1, y0 + SOCK_MOUTH, xR, zR), ycyl(rR + MOD_RING, y1 - SOCK_MOUTH, y1 + 1, xR, zR)]
        wz.append(lambda w: ycyl(rR + w, y0 - 1, y1 + 1, xR, zR))
        info.update({"rear_bore": round(2 * rR, 2), "rear_z": round(zR, 2),
                     "web_boom_rear": round((zR - rR) - (zB + rB + TD_FLAT), 2)})
    # 캡 나사 인서트 (분할면에서 위로)
    for k, cs in enumerate(C["cap_screws"]):
        x, y, _ = cs["pos"]
        p = Vector(x, y, zs)
        cuts.append(cap_insert_hole(p, (0, 0, 1)))                                      # rev3.3: 모따기 1.0 (IF)
        mods.append(Solid.make_cylinder(MOD_BOSS_R, cl.INSERT_DEPTH + 1.5, Plane(origin=(x, y, zs))))
        # 벽 띠 = 실제 구멍 모양 + w (몸통 r 2.1 + 입구 모따기 원뿔). 옛 띠는 전 깊이를 모따기 반지름(3.1)으로 잡아 벽 몫을 많이 뺐음
        wz.append(lambda w, x=x, y=y: Solid.make_cylinder(cl.INSERT_D / 2 + w, cl.INSERT_DEPTH + 1.5, Plane(origin=(x, y, zs - 0.1))).fuse(
            Solid.make_cone(cl.INSERT_D / 2 + CAP_INSERT_CHAMFER + w, cl.INSERT_D / 2 + w, CAP_INSERT_CHAMFER + 0.1, Plane(origin=(x, y, zs - 0.1)))))
        hw.add("insert", p, (0, 0, 1), id=f"{pid}-cap-{k + 1}", label="M3 insert (clamp split face, cap M3x20 from below)",
               d=cl.INSERT_D, depth=cl.INSERT_DEPTH, chamfer=CAP_INSERT_CHAMFER)
    s = biggest(s.cut(*cuts), f"{pid} holes")
    info["_wz"] = wz
    return s, hw, mods, info


CAP_END_CH = 4.0          # rev3.5: 캡 아랫면 x 끝 모서리 모따기 상한


def cap(g, which):
    """오른쪽 캡 (붐 아래 반쪽) → (Solid, HwLog, modifiers, wall-band fns, info)
    N2: 주 캡은 홈 바닥에서 회전 방지 핀 (IF.anti_rot_pin) 이 위로 섬. 캡은 바닥(z0)을 베드에 출력 → 핀·홈 모두 서포트 없음,
    그래서 홈은 둥근 원 (옛 용골 티어드롭은 분할면을 베드에 둘 때만 필요했음)."""
    C = IF.node_clamps(g)[which]
    B = g.boom
    x0, x1 = C["x"]
    zs = float(C["z_split"])
    z0 = float(C["z"][0])
    yb, zB = float(B.y), float(B.z)
    rB = groove_r(g)
    LHW = low_half_w(g)
    ztop = zs - CAP_GAP
    pid = C["id"].replace("clamp", "cap")
    hw = cl.HwLog()
    s = box(x0, x1, yb - LHW, yb + LHW, z0, ztop)
    # 아래 바깥 모서리 45° 모따기 (붐 둘레 벽 유지). 크기 = 카운터보어 머리 자리(바닥 + CBORE_DEPTH)가 모따기에 먹히지 않는 최대
    ys_max = max(abs(cs["pos"][1] - yb) for cs in C["cap_screws"])
    cbd = float(C.get("cap_cbore_depth", cl.CBORE_DEPTH))     # rev3.5 B1: 캡 바닥을 내려 홈 밑 다리 ≥ 7, 머리 자리 높이는 그대로 → 카운터보어 깊어짐
    ch = round(min(6.5, LHW - ys_max - cl.CBORE_D / 2 + cbd - 0.3), 2)   # rev3.5: 깊은 카운터보어 → 모따기 6.0 → 6.5 (머리 자리 모서리와 0.3 이상, 노드 관문 185 안으로)
    for sg in (-1, 1):
        yc = yb + sg * LHW
        f = Face(Wire.make_polygon([Vector(x0 - 1, yc + sg * 0.01, z0 - 0.01), Vector(x0 - 1, yc - sg * ch, z0 - 0.01),
                                    Vector(x0 - 1, yc + sg * 0.01, z0 + ch)], close=True))
        s = s.cut(Solid.extrude(f, (x1 - x0 + 2, 0, 0)))
    # rev3.5: 아랫면 x 끝 모서리 45° 모따기 (홈 밑 다리 7 mm 로 늘어난 무게를 덜어 노드 관문 185 안으로). 크기 = 머리 자리가 안 먹히는 만큼 − 0.3, 최대 CAP_END_CH
    xs_in = min(min(abs(cs["pos"][0] - x0), abs(x1 - cs["pos"][0])) for cs in C["cap_screws"])
    chx = round(min(CAP_END_CH, xs_in - cl.CBORE_D / 2 + cbd - 0.3), 2)
    for xe, sg in ((x0, 1), (x1, -1)):
        f = Face(Wire.make_polygon([Vector(xe - sg * 0.01, yb - LHW - 1, z0 - 0.01), Vector(xe + sg * chx, yb - LHW - 1, z0 - 0.01),
                                    Vector(xe - sg * 0.01, yb - LHW - 1, z0 + chx)], close=True))
        s = s.cut(Solid.extrude(f, (0, 2 * LHW + 2, 0)))
    cuts = [xcyl(rB, x0 - 1, x1 + 1, yb, zB)]
    mods = [xcyl(rB + MOD_RING, x0 - 1, x1 + 1, yb, zB)]
    wz = [lambda w: xcyl(rB + w, x0 - 1, x1 + 1, yb, zB)]
    info = {"end_chamfer": chx, "ztop": round(ztop, 3), "split_gap": CAP_GAP, "groove_d": round(2 * rB, 3), "low_half_w": LHW, "chamfer": ch,
            "web_under_groove": round((zB - rB) - z0, 2), "cbore_depth": cbd, "torque_Nm": C.get("torque_Nm")}
    for k, cs in enumerate(C["cap_screws"]):
        x, y, _ = cs["pos"]
        assert cs["screw_len"] in SCREW_ALLOWED
        L_ = ztop - z0
        p = (x, y, z0)
        cuts.append(cl.clearance_hole(p, (0, 0, 1), length=L_, cb_depth=cbd))
        mods.append(Solid.make_cylinder(MOD_BOSS_R, L_, Plane(origin=p)))
        wz.append(lambda w, p=p, L_=L_: Solid.make_cylinder(cl.CBORE_D / 2 + w, L_, Plane(origin=p)))
        engage = z0 + cbd + cs["screw_len"] - zs
        log_screw(hw, f"{pid}-{k + 1}", p, (0, 0, 1), cs["screw_len"], "lower", cbd,
                  f"boom clamp cap -> {C['id']} split-face insert (from below, vertical)", length=round(L_, 2),
                  engage=round(engage, 2), head_part=pid, insert_part=C["id"])
    s = biggest(s.cut(*cuts), f"{pid}")
    if which == "main":
        s, pmods, pinf = anti_rot_pin_solid(g, s)
        mods += pmods
        info["anti_rot_pin"] = pinf
    return s, hw, mods, wz, info


def anti_rot_pin_solid(g, cap_solid):
    """N2: 주 캡 홈 바닥의 회전 방지 핀 (IF.anti_rot_pin). 뿌리 ROOT 만큼 캡 속에 묻고 끝 0.5×45° 모따기.
    → (캡 ∪ 핀, [modifier 원통 r 3], 정보)"""
    P = IF.anti_rot_pin(g)
    x, y, zf = (float(v) for v in P["pos"])
    assert tuple(P["dir"]) == (0, 0, 1)
    r, ch = P["d"] / 2, P["tip_chamfer"]
    z0, zt = zf - P["root"], float(P["z_tip"])
    body = Solid.make_cylinder(r, (zt - ch) - z0, Plane(origin=(x, y, z0)))
    tip = Solid.make_cone(r, r - ch, ch, Plane(origin=(x, y, zt - ch)))
    pin = body.fuse(tip)
    s = biggest(cap_solid.fuse(pin), "cap + pin")
    mod = Solid.make_cylinder(P["mod100_r"], zt - (zf - 3.0), Plane(origin=(x, y, zf - 3.0)))
    B = g.boom
    inf = {k: P[k] for k in ("pos", "d", "len_above_floor", "z_tip", "boom_inner_z", "shear_est_N")}
    inf.update({"into_boom_mm": round(zt - (float(B.z) - float(B.ID) / 2), 3), "hole_d": P["boom_hole"]["d"],
                "radial_clr": round((P["boom_hole"]["d"] - P["d"]) / 2, 3), "mod100_r": P["mod100_r"],
                "shear_note": "세운 핀의 뿌리 전단면 = 층 경계 (층간 전단). 25 MPa 는 층 안 값이라 실제는 더 낮을 수 있음 (추정 120~200 N)"})
    return s, [mod], inf


def spar_rings(g):
    """바깥 스파 겹침 이음 고리 2개 (중앙 스파 속, 겹침 y LenC/2 − SPAR_OVERLAP .. LenC/2 의 양 끝) [확인 필요 R2]
    겹침 이음의 굽힘은 양 끝 지압 짝힘으로만 전달 → 가운데 부싱은 하중을 거의 받지 않음 (리뷰 D1 A안).
    조립: 안쪽 고리(in)는 바깥 스파에 표시 위치까지 끼워 순간접착 후 함께 밀어 넣음, 바깥 고리(out)는 중앙 스파 입구에 압입."""
    S = g.spar
    od = float(S.centre.d) - 0.1
    idd = float(S.outer.D) + cl.BORE_CLR
    y1 = float(S.LenC) / 2
    y0 = y1 - IF.SPAR_OVERLAP
    xT, zT = float(g.wing.xTube), float(g.z_tube(g.boom.y))
    out = {}
    for nm, (a, b) in (("in", (y0, y0 + SPAR_RING_L)), ("out", (y1 - SPAR_RING_L, y1))):
        s = ycyl(od / 2, a, b, xT, zT).cut(ycyl(idd / 2, a - 1, b + 1, xT, zT))
        out[nm] = biggest(s, f"ring {nm}")
    Mj = float(getattr(S, "Mjoin", 0.0))
    arm = IF.SPAR_OVERLAP - SPAR_RING_L
    F = Mj / arm if arm > 0 else 0.0
    inf = {"od": od, "id": idd, "y_overlap": (y0, y1), "ring_L": SPAR_RING_L, "ring_centre_gap_mm": arm,
           "Mjoin_Nm": round(Mj / 1000, 2), "ring_force_N": round(F, 1),
           "ring_bearing_MPa": round(F / (float(S.outer.D) * SPAR_RING_L), 2),
           "note": "지압 = Mjoin / 고리 중심 간격 / (Ø바깥 스파 × 고리 길이), Mjoin 은 geom 극한값 (추정)"}
    return out, inf


# ------------------------------------------------------------------ 붐 앞끝 마개 (rev3 그대로)
def _scale_x(s, k):
    from OCP.gp import gp_GTrsf, gp_Mat, gp_XYZ
    from OCP.BRepBuilderAPI import BRepBuilderAPI_GTransform
    gt = gp_GTrsf()
    gt.SetVectorialPart(gp_Mat(k, 0, 0, 0, 1, 0, 0, 0, 1))
    gt.SetTranslationPart(gp_XYZ(0, 0, 0))
    op = BRepBuilderAPI_GTransform(s.wrapped, gt, True)
    return Solid(op.Shape())


def boom_nose(g, side=1):
    B = g.boom
    x0, yc, zc = B.x0, side * g.wing.yb, B.z
    ro, ri = B.OD / 2, (B.ID - 0.2) / 2
    hw = cl.HwLog()
    spig = xcyl(ri, x0 - 0.5, x0 + NOSE_SPIGOT, yc, zc)
    ell = biggest(Solid.make_sphere(ro).intersect(box(-ro - 1, 0, -ro - 1, ro + 1, -ro - 1, ro + 1)), "half sphere")
    ell = Pos(x0, yc, zc) * _scale_x(ell, NOSE_L / ro)
    s = biggest(spig.fuse(ell), "nose")
    xs = x0 + NOSE_SCREW_X
    p_in = Vector(xs, yc, zc - ri)
    p_head = Vector(xs, yc, zc - ro)
    cuts = [cl.insert_hole(p_in, (0, 0, 1), log=hw, label="M3 insert (boom nose plug, radial from below)"),
            Solid.make_cylinder(1.5, cl.INSERT_DEPTH + 1.5, Plane(origin=(xs, yc, zc - ri)))]
    s = biggest(s.cut(*cuts), "nose holes")
    log_screw(hw, "node_boom_nose_R", p_head, (0, 0, 1), 8, "lower", 0.0,
              f"boom nose plug: through Ø3.5 drill in carbon boom bottom (x {xs:g}) into plug insert",
              length=round(ro - ri, 2), engage=round(8 - (ro - ri), 2))
    mods = [Solid.make_cylinder(NOSE_BOSS_MOD_R, cl.INSERT_DEPTH + 1.0, Plane(origin=(xs, yc, zc - ri - 0.5)))]   # 리뷰 D1: Ø8.2
    return s, hw, mods


# ------------------------------------------------------------------ 참조 솔리드 (구입품·카본)
BOUGHT_MOUNT_G = 30.0   # 추정 [확인 필요 B5]


def bought_mount(g, xc, side):
    B, m = g.boom, g.K.mot
    yc, bz = side * g.wing.yb, B.z
    tilt = -m.tilt * side
    blk = box(xc - m.cL / 2, xc + m.cL / 2, yc - m.Ro, yc + m.Ro, bz - m.Ro, m.zTop - m.tP + 0.5)
    plate = Location((xc, yc, m.zTop)) * Rot(tilt, 0, 0) * Pos(0, 0, -m.tP / 2) * Box(m.mpl, m.mpl, m.tP)
    s = biggest(blk.fuse(plate), "bought mount")
    return biggest(s.cut(xcyl((B.OD + 0.1) / 2, xc - 60, xc + 60, yc, bz)), "bought mount bore")


def boom_x1(g):
    if IT is not None and hasattr(IT, "dims"):
        try:
            return float(IT.dims(g)["tube_end_x"])
        except Exception:  # noqa: BLE001
            pass
    return float(g.boom.x1)


def boom_ref(g, sd=1):
    """카본 붐 참조 (자른 길이 x0 .. 꼬리 tube_end_x) + 아래 벽 드릴 구멍 4개 (iface_boom.boom_holes, Ø3.5).
    구멍이 있어야 N2 핀이 참조 붐과 간섭으로 잡히지 않음."""
    B = g.boom
    t = cl.ref_tube((B.x0, sd * B.y, B.z), (boom_x1(g), sd * B.y, B.z), B.OD, B.ID)
    holes = []
    for h in IB.boom_holes(g):                     # rev3.5: 다리 핀 구멍은 ±45° (IB.hole_dir)
        if not (B.x0 <= h["x"] <= boom_x1(g)):
            continue
        u = Vector(*IB.hole_dir(h, sd))
        o = Vector(h["x"], sd * float(B.y), float(B.z)) + u * (float(B.OD) / 2 + 0.5)
        holes.append(Solid.make_cylinder(h["d"] / 2, float(B.t) + 1.0, Plane(origin=o, z_dir=-u)))
    return biggest(t.cut(*holes), f"boom ref {sd}") if holes else t


def refs(g):
    """카본·구입품 참조. 바깥 스파 = 겹침 이음 제안(R2): 안쪽 끝 y LenC/2 − SPAR_OVERLAP (287)."""
    W, B, S, n, J = g.wing, g.boom, g.spar, g.K.node, g.K.join
    out = {}
    yOin = float(S.LenC) / 2 - IF.SPAR_OVERLAP
    for sd, nm in ((1, "R"), (-1, "L")):
        out[f"nodes_ref_boom_{nm}"] = boom_ref(g, sd)
        out[f"nodes_ref_outer_spar_{nm}"] = cl.ref_tube((W.xTube, sd * yOin, g.z_tube(yOin)), (W.xTube, sd * S.yEnd, g.z_tube(S.yEnd)),
                                                        S.outer.D, S.outer.d)
        y0r = float(n.yOut) - float(n.insR)
        out[f"nodes_ref_rear_out_{nm}"] = cl.ref_tube((n.xR, sd * y0r, n.zR), (n.xR, sd * J.yRodEnd, n.zR), S.rearRod, S.rearT.d)
    out["nodes_ref_centre_spar"] = cl.ref_tube((W.xTube, -S.LenC / 2, W.zTube0), (W.xTube, S.LenC / 2, W.zTube0), S.centre.D, S.centre.d)
    yRc = IF.rear_centre_end_y(g)   # rev3.1 통합 (D2): 중앙 뒤 튜브가 뒤 클램프 관통
    out["nodes_ref_rear_in"] = cl.ref_tube((n.xR, -yRc, n.zR), (n.xR, yRc, n.zR), S.rearRod, S.rearT.d)
    for p in g.K.mot.pos:
        out[f"bought_lift_mount_{p.n}"] = bought_mount(g, p.x, 1 if p.y > 0 else -1)
    return out


# ------------------------------------------------------------------ build
_INFO: dict = {}
PROFILE_OF = {"clamp": CLAMP_PROFILE, "cap": CAP_PROFILE, "spar": CLAMP_PROFILE, "boom": CLAMP_PROFILE}


def build(g=None):
    """{이름: Solid} — 출력 파트만. HwLog·modifier·정보는 parts_nodes._INFO"""
    g = g or geom.load()
    t0 = time.time()
    parts, hws, mods, info, wzs = {}, {}, {}, {}, {}

    def put(name, s, hw, md, wz=None):
        parts[name], hws[name], mods[name], wzs[name] = s, hw, md, wz or []
        nmL = name.replace("_R", "_L")
        parts[nmL], hws[nmL], mods[nmL] = biggest(mirror_y(s), nmL), mirror_hw(hw), [mirror_y(m) for m in md]
        wzs[nmL] = [(lambda w, f=f: mirror_y(f(w))) for f in (wz or [])]

    for which in ("main", "rear"):
        s, hw, md, inf = clamp(g, which)
        put(f"node_clamp_{which}_R", s, hw, md, inf.pop("_wz"))
        info[which] = inf
        c, hwc, mdc, wzc, cinf = cap(g, which)
        put(f"node_cap_{which}_R", c, hwc, mdc, wzc)
        info[f"cap_{which}"] = cinf
    rings, binf = spar_rings(g)
    for nm, r in rings.items():
        put(f"node_spar_ring_{nm}_R", r, cl.HwLog(), [r])
    info["spar_rings"] = binf
    nose, hwn, mdn = boom_nose(g, 1)
    put("node_boom_nose_R", nose, hwn, mdn)
    info["t_build_s"] = round(time.time() - t0, 1)
    _INFO.update({"node": info, "hw": hws, "mods": mods, "wz": wzs})
    return parts


# ------------------------------------------------------------------ 점검
def _bb_apart(a, b):
    ba, bb = a.bounding_box(), b.bounding_box()
    return (ba.max.X < bb.min.X or bb.max.X < ba.min.X or ba.max.Y < bb.min.Y or bb.max.Y < ba.min.Y
            or ba.max.Z < bb.min.Z or bb.max.Z < ba.min.Z)


def _ivol(a, b):
    if _bb_apart(a, b):
        return 0.0
    v = a.intersect(b)
    return sum(x.volume for x in v.solids()) if v is not None else 0.0


def driver_paths(parts, rf, hws):
    obst = dict(parts)
    obst.update({k: v for k, v in rf.items() if "boom" in k or k.startswith("bought_")})
    res = []
    for pn, hw in hws.items():
        for it in hw.items:
            if it["kind"] != "screw":
                continue
            ax, p = Vector(it["dir"]), Vector(it["pos"])
            cyl = Solid.make_cylinder(DRIVER_R, DRIVER_PATH, Plane(origin=p - ax * 0.05, z_dir=-ax))
            hits = [(on, round(v, 1)) for on, s in obst.items() if (v := _ivol(cyl, s)) > 0.5]
            res.append({"id": it.get("id"), "part": pn, "hits": hits})
    return res


def check_interference(parts, rf):
    names = list(parts)
    items = list(parts.items()) + [(k, v) for k, v in rf.items() if k.startswith("nodes_ref") or k.startswith("bought_")]
    out = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i], items[j]
            if a[0] not in names and b[0] not in names:
                continue
            v = _ivol(a[1], b[1])
            if v > 0.5:
                out.append((a[0], b[0], round(v, 1)))
    return out


def mod_mm3(part, mods, wz_fns, walls):
    """modifier 100 % 의 순 부피: (파트 ∩ modifier) − (그 안에서 구멍 벽 n 줄 띠, 슬라이서 벽으로 이미 셈).
    벽 띠 = 구멍 지름 + n × t_wall 원통 (wz_fns). 혀처럼 바깥 겉면 띠는 빼지 않음 (보수적)."""
    def U(lst):
        return lst[0] if len(lst) == 1 else lst[0].fuse(*lst[1:])
    M = U(mods)
    inter = cl.acc_volume(part & M)
    ov = 0.0
    if wz_fns:
        w = walls * cl.SLICER_CAL["t_wall"]
        try:
            ov = cl.acc_volume(part & M & U([f(w) for f in wz_fns]))
        except Exception:  # noqa: BLE001
            ov = 0.0
    return max(0.0, inter - ov), inter, ov


def loads(g):
    """손계산 (모두 추정): 붐 → 두 클램프 반력 → 캡 나사. 기준 = geom 붐 설계 모멘트 (극한, 안전율 1.5 포함).
    MbF = 앞 모터 경우, 주 클램프(xTube) 기준 모멘트 (레버 aF = xTube − x_M1).
    MbR = 뒤 경우 (뒤 모터 추력 · 관성 · 꼬리 하중 중 큰 것), 뒤 클램프(xRear) 기준 모멘트 (레버 aR = x_M4 − xRear).
    두 클램프 = 간격 s 의 두 받침. 하중 방향은 양쪽 모두 가정 (기동 n 부호) → 나사는 각 클램프의 최대 반력을 인장으로 받는다고 봄 (보수적)."""
    B = g.boom
    xT, xR = float(g.wing.xTube), float(g.wing.xRear)
    s = xR - xT
    MbF, MbR = float(B.MbF), float(B.MbR)
    aF, aR = float(B.aF), float(B.aR)
    PF, PR = MbF / aF, MbR / aR                                   # 등가 끝 하중 (aR 에 둠 = 뒤 클램프 반력 쪽으로 보수적)
    front = {"M_Nm": round(MbF / 1000, 2), "P_eq_N": round(PF, 1), "R_main_N": round(MbF / s + PF, 1), "R_rear_N": round(MbF / s, 1),
             "tension_side": f"뒤 캡 나사 {len(IF.node_clamps(g)['rear']['cap_screws'])}개 (붐 뒤쪽이 아래로 → 뒤 캡이 받침), 주 클램프 몸 지압"}
    rear = {"M_Nm": round(MbR / 1000, 2), "P_eq_N": round(PR, 1), "R_main_N": round(MbR / s, 1), "R_rear_N": round(MbR / s + PR, 1),
            "tension_side": f"주 캡 나사 {len(IF.node_clamps(g)['main']['cap_screws'])}개 (붐 앞쪽이 아래로 → 주 캡이 받침), 뒤 클램프 몸 지압"}
    Rm = max(front["R_main_N"], rear["R_main_N"])
    Rr = max(front["R_rear_N"], rear["R_rear_N"])
    ins_pull = 500.0                                              # M3 열압입 인서트 PLA 뽑힘 N (추정, 문헌 400~900)
    n_main = len(IF.node_clamps(g)["main"]["cap_screws"])
    n_rear = len(IF.node_clamps(g)["rear"]["cap_screws"])  # noqa: E501
    per_main, per_rear = Rm / n_main, Rr / n_rear
    lim = ins_pull / 1.5
    rB = groove_r(g)
    NC = IF.node_clamps(g)
    Lm, Lr = (NC[k]["x"][1] - NC[k]["x"][0] for k in ("main", "rear"))
    return {"basis": "geom boom.MbF / boom.MbR (극한, SF 1.5 포함) — 추가 안전율 곱하지 않음; 판정 = 나사 1개 극한 하중 ≤ 인서트 뽑힘 / 1.5",
            "clamp_span_mm": round(s, 2), "front_motor_case": front, "rear_case": rear,
            "R_main_max_N": round(Rm, 1), "R_rear_max_N": round(Rr, 1),
            "main_cap_screws": n_main, "rear_cap_screws": n_rear,
            "main_screw_N_each": round(per_main, 1), "rear_screw_N_each": round(per_rear, 1),
            "insert_pullout_N_assumed": ins_pull, "limit_N_each": round(lim, 1),
            "main_ok": per_main <= lim, "rear_ok": per_rear <= lim,
            "rear_margin": round(lim / per_rear, 2), "main_margin": round(lim / per_main, 2),
            "boom_groove_bearing_MPa": {"main": round(Rm / (2 * rB * Lm), 2), "rear": round(Rr / (2 * rB * Lr), 2)},
            "precondition": "뒤 클램프 반력은 뒤 튜브(또는 이음봉)가 클램프를 지나야만 날개로 감 — rear_tube_path 참고 (D2)"}


def rear_tube_path(g):
    """D2 점검: 뒤 클램프 y 범위 안에 뒤 튜브(중앙 / 바깥) 참조가 있는가 (geom 값)."""
    n, J = g.K.node, g.K.join
    y0, y1 = IF.node_clamps(g)["rear"]["y"]
    c_end = IF.rear_centre_end_y(g)   # rev3.1 통합 (D2): geom J.LrC/2 (327) 대신 iface 값 (400)
    o_start = float(n.yOut) - float(n.insR)
    cov = max(0.0, min(c_end, y1) - y0) + max(0.0, y1 - max(o_start, y0))
    return {"rear_clamp_y": [round(y0, 2), round(y1, 2)], "centre_rear_tube_end_y": round(c_end, 2),
            "outer_rear_tube_start_y": round(o_start, 2), "covered_mm": round(cov, 2), "clamp_len_mm": round(y1 - y0, 2),
            "ok": cov >= 0.8 * (y1 - y0),
            "fix_owner": "통합 담당 (geom J.LrC / node.yOut·insR, iface rear bores)",
            "fix_options": ["(가) 중앙·바깥 뒤 튜브를 클램프 가운데(y = 붐 y)에서 끝맞댐 + Ø8 카본 이음봉 ≥ 40 mm",
                            "(나) 바깥 뒤 튜브를 클램프 안쪽 끝 너머까지 늘려 관통"]}


def clamp_checks(g, parts, hws) -> list[tuple[str, bool, str]]:
    """N1~N4 형상 점검 (파트 솔리드에서 직접 잼)."""
    out = []
    NC = IF.node_clamps(g)
    B = g.boom
    yb, zB, rG = float(B.y), float(B.z), groove_r(g)
    for which in ("main", "rear"):
        C = NC[which]
        n_if = len(C["cap_screws"])
        for sd in ("R", "L"):
            n_hw = sum(1 for it in hws[f"node_cap_{which}_{sd}"].items if it["kind"] == "screw")
            n_in = sum(1 for it in hws[f"node_clamp_{which}_{sd}"].items if it["kind"] == "insert" and "-cap-" in str(it.get("id")))
            out.append((f"{which} {sd} cap screws = inserts = iface", n_hw == n_in == n_if, f"나사 {n_hw}, 인서트 {n_in}, iface {n_if}"))
        cp, cm = parts[f"node_cap_{which}_R"], parts[f"node_clamp_{which}_R"]
        zt = cp.bounding_box().max.Z
        want = float(C["z_split"]) - CAP_GAP
        out.append((f"{which} cap top = split − gap (N1)", abs(zt - want) < 0.01, f"캡 윗면 {zt:.3f} (기대 {want:.3f}, 틈 {CAP_GAP})"))
        xm = C["x"][0] + 3.0
        ok = (not cp.is_inside(Vector(xm, yb, zB - rG + 0.05)) and cp.is_inside(Vector(xm, yb, zB - rG - 0.1))
              and not cm.is_inside(Vector(xm, yb + rG - 0.05, zB + 0.5)) and cm.is_inside(Vector(xm, yb + rG + 0.1, zB + 0.5)))
        out.append((f"{which} groove Ø = boom_groove_d (N1)", ok, f"홈 Ø{2 * rG:.3f} (실측 {IF.boom_od_measured()})"))
        zs = float(C["z_split"])
        hc = GROOVE_MOUTH_CH
        ok = all(not cm.is_inside(Vector(xm, yb + sg * (rG + hc / 2), zs + 0.05)) and cm.is_inside(Vector(xm, yb + sg * (rG + hc / 2), zs + hc + 0.1))
                 for sg in (-1, 1))
        out.append((f"{which} groove mouth chamfer {GROOVE_MOUTH_CH} (D2)", ok, "분할면 쪽 홈 두 가장자리"))
        # rev3.3 (리뷰 D3 강화): 날개 겉면에 나오는 클램프 윗면 = B-spline 면 (평면 조각 아님).
        # 표본 = 창 안 4 × 4 격자, x 는 보간점(41점 = 1/40 간격) 사이, y 는 단면(y0 · 붐 y · y1) 사이 → OML 거리가 실제 편차.
        # 면 구분은 IsSame (옛 id(TShape()) 는 파이썬 래퍼마다 달라 항상 1). 윗면 면 수 = 날개 겉면 근처 +z 면 전부 (기대 2: 붐 y 에서 나뉨).
        wy0, wy1 = C["y"]
        top_faces, kinds, dists = [], set(), []
        for fy in (0.11, 0.37, 0.63, 0.89):
            yq = wy0 + (wy1 - wy0) * fy
            upq = g.wing_surf(yq)[0]
            for fx in (0.1125, 0.3875, 0.6125, 0.8875):
                xq = C["x"][0] + (C["x"][1] - C["x"][0]) * fx
                pq = Vector(xq, yq, upq(xq))
                fq = min(cm.faces(), key=lambda f: f.distance_to(pq))
                kinds.add(str(fq.geom_type).split(".")[-1])
                dists.append(fq.distance_to(pq))
                if not any(fq.wrapped.IsSame(t.wrapped) for t in top_faces):
                    top_faces.append(fq)
        up_all = []
        for f in cm.faces():
            try:
                c_ = f.position_at(0.5, 0.5)                 # 면 위의 점 (center() 는 곡면 아래로 빠질 수 있음)
                nz = f.normal_at(c_).Z
            except Exception:  # noqa: BLE001
                continue
            if nz > 0.5 and wy0 - 0.01 <= c_.Y <= wy1 + 0.01 and abs(c_.Z - g.wing_surf(c_.Y)[0](c_.X)) < 0.2:
                up_all.append(str(f.geom_type).split(".")[-1])
        ok = kinds == {"BSPLINE"} and max(dists) < 0.05 and len(up_all) == len(top_faces) and set(up_all) == {"BSPLINE"}
        out.append((f"{which} top = OML B-spline face (rev3.3, D3)", ok,
                    f"창 안 16점 면 종류 {sorted(kinds)}, OML 거리 최대 {max(dists):.3f} mm, 표본이 닿은 면 {len(top_faces)}, "
                    f"겉면 +z 면 전부 {len(up_all)} {sorted(set(up_all))}"))
        xi, yi, _ = C["cap_screws"][0]["pos"]
        r_in =cl.INSERT_D / 2 + (CAP_INSERT_CHAMFER + cl.INSERT_CHAMFER) / 2
        ok = cm.is_inside(Vector(xi + r_in, yi, zs + 0.1)) and not cm.is_inside(Vector(xi + cl.INSERT_D / 2 + CAP_INSERT_CHAMFER - 0.2, yi, zs + 0.1))
        out.append((f"{which} cap insert chamfer {CAP_INSERT_CHAMFER} (D1)", ok, f"분할면 위 0.1 에서 r {r_in:.2f} 재료 안"))
        for it in hws[f"node_cap_{which}_R"].items:
            if it["kind"] == "screw":
                e = float(it.get("engage", 0))
                if not (4.5 <= e <= cl.INSERT_DEPTH):
                    out.append((f"{which} cap screw engage", False, f"{it['id']} 물림 {e}"))
                    break
        else:
            out.append((f"{which} cap screw engage 4.5..{cl.INSERT_DEPTH}", True, "M3×20 → 분할면 인서트"))
    P = IF.anti_rot_pin(g)
    x, y, zf = P["pos"]
    cp = parts["node_cap_main_R"]
    ok = cp.is_inside(Vector(x, y, zf + 1.0)) and cp.is_inside(Vector(x, y, P["z_tip"] - 0.05)) and not cp.is_inside(Vector(x, y, P["z_tip"] + 0.1))
    out.append(("main cap anti-rotation pin (N2)", ok, f"핀 Ø{P['d']} 바닥 z {zf} → 끝 z {P['z_tip']} (붐 안쪽 {P['boom_inner_z']})"))
    cpL = parts["node_cap_main_L"]
    out.append(("main cap L pin (mirror)", cpL.is_inside(Vector(x, -y, zf + 1.0)), "왼쪽 캡 핀"))
    out.append(("rear caps no pin", not parts["node_cap_rear_R"].is_inside(Vector(float(g.wing.xRear), yb, zB - rG + 1.0)), "뒤 캡 핀 없음 (한 붐에 노드 구멍 1개)"))
    hole = [h for h in IB.boom_holes(g) if h["id"].endswith("-node")][0]
    out.append(("pin x = boom node hole x", abs(hole["x"] - x) < 1e-6, f"{x} vs {hole['x']}"))
    out.append(("pin tip into boom ≥ 0.5", P["z_tip"] - P["boom_inner_z"] >= 0.5, f"{P['z_tip'] - P['boom_inner_z']:.2f} mm"))
    out.append(("residual split gap > 0.2 (N1)", IF.clamp_residual_gap(g) > 0.2, f"남는 틈 추정 {IF.clamp_residual_gap(g)}"))
    out.append(("NOSE_SCREW_X == iface_boom", abs(NOSE_SCREW_X - IB.BOOM_NOSE_HOLE_FROM_END) < 1e-9, f"{NOSE_SCREW_X}"))
    gw = groove_wall(g)
    out.append(("insert ↔ groove wall ≥ 2.0 (N4)", gw["insert_to_groove_mm"] >= cl.INSERT_WALL, f"{gw['insert_to_groove_mm']} mm (나사 y ±{gw['screw_dy']})"))
    out.append(("insert ↔ side wall ≥ 2.0 (N4)", gw["outer_wall_mm"] >= cl.INSERT_WALL,
                f"모따기 아래 {gw['outer_wall_mm']} mm, 분할면 첫 층 {gw['outer_wall_split_face_mm']} mm (반폭 {gw['low_half_w']})"))
    # 리뷰 D1: 모든 인서트 보스 modifier 지름 ≥ 8 (REQUIREMENTS 31줄)
    bd = {"clamp/cap MOD_BOSS_R": 2 * MOD_BOSS_R, "boom nose NOSE_BOSS_MOD_R": 2 * NOSE_BOSS_MOD_R}
    out.append((f"insert boss modifier Ø ≥ {BOSS_MOD_MIN_D:g} (REQ 31, D1)", all(v >= BOSS_MOD_MIN_D - 1e-9 for v in bd.values()),
                ", ".join(f"{k} Ø{v:.1f}" for k, v in bd.items())))
    return out


# ------------------------------------------------------------------ N1 틈 시편 (out_tools/, 기체 출력 목록·무게 밖)
TOOLS_DIR = cl.OUT_DIR.parent / "out_tools" if cl.OUT_DIR.name == "out" else cl.OUT_DIR / "out_tools"


def coupon_parts(g) -> dict:
    """iface_boom.coupon_set(g) 대로 시편 단면 (국소 좌표: 붐 축 = x 축, y = 0, z = 0 = 분할면, x 0..L).
    위 반쪽 1종 (모든 시편 같음, 4개 출력) + 캡 4종 (틈 0.3 / 0.8 / 1.2 + 핀 1.0). → {name: (Solid, HwLog, mods, info)}"""
    CS = IB.coupon_set(g)
    cm = CS["common"]
    L, hw_ = float(cm["length_x"]), float(cm["half_w"])
    hw_ = max(hw_, low_half_w(g))              # 실제 캡과 같은 반폭 (N4 반영 시 22.5)
    rG = cm["groove_d"] / 2
    ztop_u = float(cm["upper_top_rel_axis"])
    z0 = float(cm["cap_bottom_rel_axis"])
    xs = L / 2
    out = {}
    # 위 반쪽 (분할면 z 0 을 베드에, 홈 = 위로 티어드롭 — 실제 클램프와 같음)
    up = box(0, L, -hw_, hw_, 0, ztop_u)
    cuts = [td_bore("x", (0.0, 0.0), rG, -1, L + 1, up=True)] + groove_mouth_chamfer(0.0, 0.0, rG, -1, L + 1)   # D2
    hw = cl.HwLog()
    mods = [xcyl(rG + MOD_RING, -1, L + 1, 0, 0)]
    for k, sc in enumerate(cm["screws"]):
        p = Vector(xs, sc["y_rel"], 0.0)
        cuts.append(cap_insert_hole(p, (0, 0, 1)))                                      # 실제 클램프와 같은 모따기 (CAP_INSERT_CHAMFER 1.0)
        mods.append(Solid.make_cylinder(MOD_BOSS_R, cl.INSERT_DEPTH + 1.5, Plane(origin=(xs, sc["y_rel"], 0.0))))
        hw.add("insert", p, (0, 0, 1), id=f"coupon-upper-{k + 1}", label="M3 insert (coupon upper split face)",
               d=cl.INSERT_D, depth=cl.INSERT_DEPTH, chamfer=CAP_INSERT_CHAMFER)
    out["tool_clamp_coupon_upper"] = (biggest(up.cut(*cuts), "coupon upper"), hw, mods,
                                      {"qty": len(CS["coupons"]), "orientation": "분할면을 베드에 (실제 클램프와 같음)",
                                       "groove_mouth_chamfer": GROOVE_MOUTH_CH, "insert_chamfer": CAP_INSERT_CHAMFER,
                                       "check_after_print": "D2: 붐 토막이 홈 꼭대기까지 들어가는지 (입구 첫 층 퍼짐), 들어간 뒤 분할면 위로 나온 높이 잼"})
    # 캡 (바닥을 베드에 — 실제 캡과 같음)
    cbd = float(cm.get("cap_cbore_depth", cl.CBORE_DEPTH))     # rev3.5 B1 (실제 캡과 같은 깊은 카운터보어)
    ch = round(min(6.0, hw_ - max(abs(s["y_rel"]) for s in cm["screws"]) - cl.CBORE_D / 2 + cbd), 2)
    P = IF.anti_rot_pin(g)
    for c in CS["coupons"]:
        gap = float(c["split_gap"])
        s = box(0, L, -hw_, hw_, z0, -gap)
        for sg in (-1, 1):
            yc = sg * hw_
            f = Face(Wire.make_polygon([Vector(-1, yc + sg * 0.01, z0 - 0.01), Vector(-1, yc - sg * ch, z0 - 0.01),
                                        Vector(-1, yc + sg * 0.01, z0 + ch)], close=True))
            s = s.cut(Solid.extrude(f, (L + 2, 0, 0)))
        cuts = [xcyl(rG, -1, L + 1, 0, 0)]
        mods = [xcyl(rG + MOD_RING, -1, L + 1, 0, 0)]
        hw = cl.HwLog()
        for k, sc in enumerate(cm["screws"]):
            p = (xs, sc["y_rel"], z0)
            Lh = -gap - z0
            cuts.append(cl.clearance_hole(p, (0, 0, 1), length=Lh, cb_depth=cbd))
            mods.append(Solid.make_cylinder(MOD_BOSS_R, Lh, Plane(origin=p)))
            log_screw(hw, f"{c['id']}-{k + 1}", p, (0, 0, 1), sc["len"], "lower", cbd, "clamp coupon cap -> upper insert",
                      length=round(Lh, 2), engage=round(z0 + cbd + sc["len"], 2))
        s = biggest(s.cut(*cuts), c["id"])
        inf = {"split_gap": gap, "residual_gap_est": c["residual_gap_est"], "pin": c["pin"]}
        if c["pin"]:
            r, pc = P["d"] / 2, P["tip_chamfer"]
            zf = -rG
            zt = zf + P["len_above_floor"]
            pin = Solid.make_cylinder(r, (zt - pc) - (zf - P["root"]), Plane(origin=(xs, 0, zf - P["root"]))).fuse(
                Solid.make_cone(r, r - pc, pc, Plane(origin=(xs, 0, zt - pc))))
            s = biggest(s.fuse(pin), "coupon pin")
            mods.append(Solid.make_cylinder(P["mod100_r"], zt - (zf - 3.0), Plane(origin=(xs, 0, zf - 3.0))))
            inf.update({"pin_d": P["d"], "pin_tip_rel_axis": round(zt, 3)})
        out[f"{c['id']}_cap"] = (s, hw, mods, inf)
    return out


def build_coupons(g, export: bool = False) -> dict:
    """시편 만들기 (+ export=True 면 out_tools/stl·step + out_tools/nodes_coupons.json). out/manifest 에 넣지 않음."""
    import json
    CP = coupon_parts(g)
    res, ok = {}, True
    prof = cl.SLICER_PROFILES["block"]
    for nm, (s, hw, mods, inf) in CP.items():
        valid = s.is_valid and len(s.solids()) == 1 and s.volume > 0
        bb = s.bounding_box()
        printed = Pos(-(bb.min.X + bb.max.X) / 2, -(bb.min.Y + bb.max.Y) / 2, -bb.min.Z) * s
        dims = [round(v, 2) for v in (bb.size.X, bb.size.Y, bb.size.Z)]
        vol = cl.acc_volume(s)
        Mu = mods[0].fuse(*mods[1:]) if len(mods) > 1 else mods[0]
        mv = cl.acc_volume(s & Mu)
        m = cl.gyroid_mass(vol, cl.print_areas(printed), int(prof["walls"]), float(prof["infill"]), int(prof.get("top", 5)),
                           int(prof.get("bottom", 3)), 1.24, mv)
        fits = all(d <= 240 - 2 * cl.MARGIN for d in dims)
        ok &= valid and fits
        res[nm] = {"valid": valid, "bbox_print": dims, "fits": fits, "vol_cm3": round(vol / 1000, 2), "mass_g": m["g"],
                   "modifier_cm3": round(mv / 1000, 2), "hw": hw.counts(), "hardware_detail": hw.items, **inf}
        if export:
            (TOOLS_DIR / "stl").mkdir(parents=True, exist_ok=True)
            (TOOLS_DIR / "step").mkdir(parents=True, exist_ok=True)
            cl.export_stl(printed, str(TOOLS_DIR / "stl" / f"{nm}.stl"))
            Mp = Pos(-(bb.min.X + bb.max.X) / 2, -(bb.min.Y + bb.max.Y) / 2, -bb.min.Z) * Mu
            cl.export_stl(Mp, str(TOOLS_DIR / "stl" / f"{nm}__mod100.stl"))
            from build123d import export_step
            export_step(s, str(TOOLS_DIR / "step" / f"{nm}.step"))
            res[nm]["stl"] = f"out_tools/stl/{nm}.stl"
    out = {"ok": ok, "parts": res, "spec": IB.coupon_set(g), "profile": "block (벽 3 + 자이로이드 5 %) + 홈 둘레 3 · 보스 r 5 · 핀 r 3 = 100 %",
           "note": "기체 출력 목록·무게 밖 (도구). 위 반쪽은 시편마다 1개 = 4개 출력",
           "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "source": "parts_nodes.build_coupons (iface_boom.coupon_set)"}
    if export:
        (TOOLS_DIR / "nodes_coupons.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    return out


# ------------------------------------------------------------------ 그림
def render(path, views, title=""):
    import matplotlib
    matplotlib.use("Agg")
    matplotlib.rcParams["font.family"] = "Malgun Gothic"
    matplotlib.rcParams["axes.unicode_minus"] = False
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    import numpy as np
    nv = len(views)
    fig = plt.figure(figsize=(6.5 * nv, 6.5))
    light = np.array([0.4, -0.5, 0.75])
    light /= np.linalg.norm(light)
    for i, (sel, elev, azim, vt) in enumerate(views):
        ax = fig.add_subplot(1, nv, i + 1, projection="3d")
        allv = []
        for name, (shape, color) in sel.items():
            vs, tris = shape.tessellate(0.3, 0.4)
            V = np.array([[v.X, v.Y, v.Z] for v in vs])
            P = V[np.array(tris)]
            nr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
            nr /= (np.linalg.norm(nr, axis=1)[:, None] + 1e-12)
            sh = 0.35 + 0.65 * np.abs(nr @ light)
            fc = np.clip(np.array(matplotlib.colors.to_rgb(color))[None, :] * sh[:, None], 0, 1)
            ax.add_collection3d(Poly3DCollection(P, facecolors=fc, edgecolors="none", alpha=0.3 if name.startswith("ref") else 1.0))
            allv.append(V)
        A = np.vstack(allv)
        c = (A.max(0) + A.min(0)) / 2
        r = (A.max(0) - A.min(0)).max() / 2 * 0.85
        ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=elev, azim=azim)
        ax.set_xlabel("x"); ax.set_ylabel("y"); ax.set_zlabel("z")
        ax.set_title(vt, fontsize=10)
    fig.suptitle(title)
    fig.tight_layout()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=100)
    plt.close(fig)


# ------------------------------------------------------------------ main
OLD_PARTS = ("node_block_R", "node_block_L", "node_cap_front_R", "node_cap_front_L", "node_spar_bushing_R", "node_spar_bushing_L")


def main():
    import json
    from OCP.BRep import BRep_Tool
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    t0 = time.time()
    g = geom.load()
    parts = build(g)
    hws, mods = _INFO["hw"], _INFO["mods"]
    rf = refs(g)
    t_build = time.time() - t0
    print(f"build {t_build:.1f}s, {len(parts)} parts")
    # rev3 노드블록·앞 캡 산출물 정리 (이 모듈 소유)
    for nm in OLD_PARTS:
        cl.remove_from_manifest(nm)
        for p in (cl.OUT_DIR / "stl" / f"{nm}.stl", cl.OUT_DIR / "stl" / f"{nm}__mod100.stl", cl.OUT_DIR / "step" / f"{nm}.step"):
            if p.exists():
                p.unlink()

    rows, bad = [], []
    for name, s in parts.items():
        valid = s.is_valid and len(s.solids()) == 1 and s.volume > 0
        closed = all(BRep_Tool.IsClosed_s(sh.wrapped) for sh in s.shells())
        kind = name.split("_")[1]
        prof = PROFILE_OF[kind]
        walls = cl.SLICER_PROFILES[prof]["walls"]
        if kind == "clamp":
            o, note = "Z", ("분할면(붐 축 높이, 평면)을 베드에, 날개 OML 위. 수평 구멍은 위로 티어드롭(꼭대기 r+1 평평, 짧은 다리). 서포트 없음. "
                            f"붐 홈 입구 {GROOVE_MOUTH_CH}×45° 모따기 + 슬라이서 첫 층 퍼짐 보정(elephant foot compensation) 0.15 권장. "
                            f"캡 인서트 입구 모따기 {CAP_INSERT_CHAMFER}")
        elif kind == "cap":
            o, note = "Z", ("바닥(카운터보어 면)을 베드에, 붐 홈이 위로 열림 → 서포트 없음. "
                            + ("홈 바닥 회전 방지 핀 Ø3.2 이 위로 섬 (N2). " if "main" in name else "")
                            + "분할면 = 윗면 (평평, 다림질 권장). "
                            + f"카운터보어 Ø{cl.CBORE_D:g} 어깨(z {cl.CBORE_DEPTH:g})는 베드 쪽 고리 브리지 (폭 {(cl.CBORE_D - cl.SCREW_D) / 2:g}, 서포트 없음) — "
                            + "슬라이서 브리지 설정(냉각 최대·속도 낮춤), 출력 뒤 머리 자리 처짐 확인, 처지면 Ø6 드릴을 손으로 돌려 정리 (D6)")
        elif kind == "spar":
            o, note = "Y", f"고리 축을 세워 출력 (높이 {SPAR_RING_L:g}). 채움 100 % (전체 modifier)"
        else:
            o, note = Rot(0, 90, 0), "꽂이 끝면을 베드에, 코 끝 위. 서포트 없음"
        md = mods[name]
        mm3, inter, ov = (None, None, None) if kind == "spar" else mod_mm3(s, md, _INFO["wz"][name], walls)
        meta = {"source": "parts_nodes.py rev3.1 (REV3_1_REQUIREMENTS 5-2, iface_wing_node.node_clamps)", "print_note": note,
                "color": "PLA", "insert_install": "인두 200–220 °C (PLA), 똑바로 눌러 넣고 평판으로 면과 같게",
                "modifier_note": "소켓·홈 둘레 3 mm + 인서트 보스 + 혀 = 채움 100 % (__mod100.stl). modifier_mm3 = 겹친 부피 − 그 안 구멍 벽(벽 n줄)이 이미 센 몫"}
        if kind == "clamp":
            meta["node_info"] = {k: v for k, v in _INFO["node"][name.split("_")[2]].items()}
        if kind == "cap":
            meta["cap_info"] = _INFO["node"][f"cap_{name.split('_')[2]}"]
        if kind == "spar":
            meta["status"] = "[확인 필요 R2] 스파 겹침 이음 제안 (양 끝 고리 2개) — 사용자 확인 전"
            meta["ring_info"] = _INFO["node"]["spar_rings"]
        e = cl.export_part(s, name, "PLA", orientation=o, construction="gyroid", profile=prof, hw=hws[name], meta=meta,
                           modifiers=md, modifier_mm3=mm3)
        ok = valid and closed and e["fits_bed"]
        if not ok:
            bad.append(name)
        rows.append({"name": name, "bbox_print": e["bbox_print"], "mass_g": e["est_mass_g"], "vol_cm3": round(e["volume_mm3"] / 1000, 1),
                     "modifier_cm3": round((e["modifier_mm3"] or 0) / 1000, 2), "mod_overlap_cm3": None if ov is None else round(ov / 1000, 2), "breakdown": e["mass_breakdown"], "profile": prof,
                     "valid": valid, "closed": closed, "fits": e["fits_bed"], "hw": e["hardware"]})
    for nm, s in rf.items():
        if nm.startswith("bought_"):
            cl.export_ref(s, nm, f"구입품: Ø{g.boom.OD} 붐 클램프형 리프트 모터 마운트 (MN501-S, 바닥 PCD [확인 필요 B5]) — 참조 외형",
                          meta={"kind": "bought", "mass_g": BOUGHT_MOUNT_G, "module": "nodes", "color": "bought"})
        else:
            cl.export_ref(s, nm, "카본 참조 (바깥 스파 = 겹침 이음 제안 R2)", meta={"color": "carbon"})

    for r in rows:
        print(f"{r['name']:22s} {r['bbox_print']} {r['mass_g']:6.1f} g vol {r['vol_cm3']} cm3 mod {r['modifier_cm3']} cm3 "
              f"{r['profile']} valid={r['valid']} closed={r['closed']} fits={r['fits']}")
    tot = sum(r["mass_g"] for r in rows)
    tgt, gate = cl.mass_budget(g.wing.b)["nodes"]
    lo_, hi_ = IF.NODE_MASS_TARGET
    print(f"노드 모듈 합 {tot:.1f} g (예산 목표 {tgt} / 관문 {gate}, 사용자 목표 {lo_}~{hi_}) → "
          f"{'OK' if tot <= tgt else ('GATE' if tot <= gate else 'OVER')}")
    if tot > gate:
        bad.append("mass")
    # 인서트 벽
    iw = {}
    for name in ("node_clamp_main_R", "node_clamp_rear_R", "node_boom_nose_R"):
        for it in hws[name].items:
            if it["kind"] == "insert":
                iw[it.get("id") or str(it["pos"])] = cl.insert_wall_ok(parts[name], it["pos"], it["dir"], wall=2.0)
    print("인서트 벽 ≥ 2:", all(iw.values()), iw)
    if not all(iw.values()):
        bad.append("insert wall")
    lens = {}
    for hw in hws.values():
        for it in hw.items:
            if it["kind"] == "screw":
                lens[it["screw_len"]] = lens.get(it["screw_len"], 0) + 1
    print("나사 길이별:", lens)
    if any(k not in SCREW_ALLOWED for k in lens):
        bad.append("screw len")
    dp = driver_paths(parts, rf, hws)
    dbad = [d for d in dp if d["hits"]]
    print(f"드라이버 통로 {DRIVER_PATH:.0f} mm: {len(dp) - len(dbad)}/{len(dp)} 열림", dbad or "")
    if dbad:
        bad.append("driver path")
    itf = check_interference(parts, rf)
    print("간섭:", itf or "없음")
    if itf:
        bad.append("interference")
    ld = loads(g)
    print("하중 손계산:", ld)
    if not (ld["main_ok"] and ld["rear_ok"]):
        bad.append("cap screw load")
    rtp = rear_tube_path(g)
    print("뒤 튜브 ↔ 뒤 클램프 (D2):", rtp)
    if not rtp["ok"]:
        bad.append("rear tube path (D2, 통합 담당)")
    ck = clamp_checks(g, parts, hws)
    for nm_, ok_, dt_ in ck:
        print(f"  [{'OK' if ok_ else 'FAIL'}] {nm_}: {dt_}")
    bad += [f"check: {nm_}" for nm_, ok_, _ in ck if not ok_]
    gw = groove_wall(g)
    print("N4 인서트 ↔ 붐 홈 벽:", gw)
    warn = []
    if gw["split_face_wall_mm"] < cl.INSERT_WALL:
        warn.append(f"D1/N4: 분할면 첫 층 인서트 ↔ 홈 벽 {gw['split_face_wall_mm']} < {cl.INSERT_WALL} "
                    f"(z {gw['full_wall_from_split_mm']} 부터 {gw['insert_to_groove_mm']}). 2.0 이상은 iface 나사 y ±18 (N4, 통합 담당)")
    if gw["outer_wall_split_face_mm"] < cl.INSERT_WALL:
        warn.append(f"D4: 분할면 첫 층 인서트 ↔ 옆면(겉면) 벽 {gw['outer_wall_split_face_mm']} < {cl.INSERT_WALL} "
                    f"(z {gw['outer_wall_full_from_split_mm']} 부터 {gw['outer_wall_mm']}). 반폭 {gw['low_half_w']} = 창 반폭 상한이라 노드 쪽에서 못 넓힘 "
                    f"(선택지: 나사 y 를 안쪽으로 → 홈 쪽 벽 감소, 또는 창 반폭 확대 = wing_N/iface, 통합 담당)")
    for w_ in warn:
        print("WARN", w_)
    try:
        cpn = build_coupons(g, export=True)
        print("시편 (out_tools):", {k: (v["mass_g"], v["bbox_print"]) for k, v in cpn["parts"].items()})
        if not cpn["ok"]:
            bad.append("coupons")
    except Exception as ex:  # noqa: BLE001
        cpn = {"error": repr(ex)}
        bad.append("coupons")
        print("시편 실패:", ex)
    print("정보:", _INFO["node"])
    summary = {"rev": "3.3 (chamfer 1.0 · screw y ±18 · spline top) + N1-N3 + rev3.3 review D1/D3/D4/D5 (2026-10-08)", "rows": rows, "total_g": round(tot, 1), "budget": [tgt, gate], "user_target": [lo_, hi_],
               "clamp_checks": [{"name": a, "ok": b, "detail": c} for a, b, c in ck], "groove_wall": gw, "warn": warn,
               "coupons": {k: v for k, v in cpn.items() if k != "solids"},
               "insert_walls": iw, "screws": lens, "driver": dp, "interference": itf, "loads": ld, "rear_tube_path": rtp, "info": _INFO["node"],
               "t_build_s": round(t_build, 1), "t_total_s": round(time.time() - t0, 1), "fail": bad,
               "time": time.strftime("%Y-%m-%dT%H:%M:%S")}
    (cl.OUT_DIR / "nodes_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    if os.environ.get("NODES_PNG", "1") == "1":
        img = cl.OUT_DIR / "img"
        P = parts
        C1, C2, C3, CR = "#3b6fb6", "#d08a2c", "#6a9a3a", "#555555"
        sel = {"m": (P["node_clamp_main_R"], C1), "mc": (P["node_cap_main_R"], C2), "r": (P["node_clamp_rear_R"], C1),
               "rc": (P["node_cap_rear_R"], C2), "bu": (P["node_spar_ring_in_R"], C3), "bu2": (P["node_spar_ring_out_R"], C3)}
        selr = dict(sel)
        for k_, nm_ in (("ref_boom", "nodes_ref_boom_R"), ("ref_spar", "nodes_ref_centre_spar"), ("ref_outer", "nodes_ref_outer_spar_R"),
                        ("ref_rear", "nodes_ref_rear_in")):
            sl = rf[nm_].intersect(box(430, 600, 280, 430, 0, 120))
            sl = sl.solids() if hasattr(sl, "solids") else [sl]
            if sl:
                selr[k_] = (sl[0] if len(sl) == 1 else sl[0].fuse(*sl[1:]), CR)
        render(img / "nodes_clamps.png", [(sel, 20, -60, "오른쪽 클램프 + 캡 + 스파 고리 (앞-위)"), (selr, -30, 40, "아래-뒤 + 카본 참조")],
               "rev3.1 노드 클램프 (R)")
    print("FAIL:" if bad else "ALL OK", bad, f"total {time.time() - t0:.1f}s")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
