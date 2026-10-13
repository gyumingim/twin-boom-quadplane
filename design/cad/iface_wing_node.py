"""iface_wing_node.py — 날개 겹침 이음(lap / tongue joint) 공용 형상 + 외측 패널 ↔ 노드블록 이음 상수

소유: parts_wing.py (날개 쪽). parts_nodes.py (노드블록 쪽) 와 iface_wing_fus.py (동체 중앙몸통 쪽) 가 import 해서 씀.
값을 바꾸면 세 모듈을 모두 다시 만들 것.

이음 원리 (개정: 나사는 모두 바깥 아랫면에서 곧게, 돌출 없음)
  * A 파트 = 혀(tongue)를 가진 쪽. 혀는 A 의 끝면(뿌리면)에서 상대 파트 B 의 속으로 LT 만큼 들어감.
    혀는 아랫면 외피 안쪽, 바깥면에서 P(=5.2) 떨어진 높이에 놓이고 두께 TT(=8.0) — 바깥으로 나오는 것 없음.
    혀 속에 M3 인서트 (Ø4.2 막힌 구멍 깊이 6.7 + 1×45° 챔퍼, 혀 아랫면에서 위로 압입).
  * B 파트 = 덮는 쪽. 아랫면 외피를 그 자리만 안쪽으로 두껍게 한 패드(두께 P, 끝은 45° 경사 → 서포트 없음).
    패드에 카운터보어 Ø6.0 × 3.2 + 통과 Ø3.5 + 맞닿는 면 0.4 mm 릴리프. 나사 머리는 바깥면 아래 3.2 (플러시).
  * 나사 축 = 그 자리 아랫면의 안쪽 법선 (거의 +z). 드라이버는 아래에서 곧게 (80 mm 이상 빈 공간).
  * 나사 = M3×8: 머리 자리 3.2 → 끝 11.2, 인서트 입구 5.2 → 물림 6.0 (인서트 6.7 안).
  * 정렬 = 카본 스파·뒤봉(연속) + 혀/패드 겹침. 이음마다 혀 2개: 주 스파 슬리브 뒤끝 ↔ 배선 통로 ↔ 뒤봉 슬리브 앞끝
    사이 두 빈칸의 가운데 (tongue_x(g), rev3 b 2050 → 약 x 501 / 536).

rev3 (2026-10-05, 통합 담당): 위치 상수를 geom 에서 계산한다 (감사 v2 CAD N3 "iface 상수가 geom 을 복사해 10 mm 어긋남", cad_rev3_spec P1).
  모듈 수준 이름 TONGUE_X / NODE_FACE_Y / NODE_IN_Y / PANEL_ROOT_Y 는 import 때 geom.load() 기본 입력(geom_2050)으로 한 번 계산한 값이다.
  다른 입력(CAD_INPUTS 환경변수)으로 빌드하면 그 입력으로 계산된다. 함수 tongue_x(g), node_face_y(g), node_in_y(g) 를 쓰면 확실하다.

국소 좌표 (lap_frame): 원점 = 인서트 축이 바깥 아랫면과 만나는 점, u ≈ +x (아랫면 접선), w = 안쪽 법선(위),
  v = 전역 y 를 혀가 나가는 방향 s(+1/−1) 로 곱한 값 (v = 0 이 인서트 축, 뿌리면 v = −VI, 혀 끝 v = LT − VI).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

from build123d import Face, Plane, Solid, Vector, Wire

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cadlib as cl  # noqa: E402

# ------------------------------------------------------------------ 공통 겹침 이음 치수 (모든 날개 이음 같은 값)
P = 5.2            # 바깥면 → 혀 아랫면 = 패드 두께 (카운터보어 3.2 + 머리 밑 바닥 2.0)
TT = 8.0           # 혀 두께 (인서트 막힌 구멍 6.7 + 지붕 1.3)
TW = 13.0          # 혀 폭 (u): 인서트 구멍 벽 4.4
LT = 13.5          # 혀가 뿌리면에서 나온 길이 (v)
VI = 7.5           # 인서트 축 = 뿌리면에서 v 7.5 (구멍 가장자리 ↔ 혀 끝 3.9, ↔ 뿌리면 5.4)
LA = 8.0           # 혀 닻: A 파트 속으로 들어간 길이 (그 아래는 외피까지 꽉 참, 끝 45°)
CLR = 0.3          # B 쪽 혀 구멍 둘레 틈 (옆·위)
PW = 17.0          # 패드 폭 (u)
PAD_PAST = 1.3     # 패드가 혀 끝보다 더 간 길이 (그 뒤 45° 경사)
RELIEF = 0.4       # B 패드 맞닿는 면, 통과 구멍 입구 릴리프 (인서트 넣을 때 밀려난 플라스틱 자리)
SCREW_LEN = 8      # M3×8
SLEEVE_WALL = 3.0  # 스파·뒤봉 슬리브 벽 (computeDesign K.node.tube)
TONGUE_MIN_GAP = 1.0   # 혀 ↔ 슬리브·배선 통로 최소 틈
NODE_GAP = 0.5     # 외측 패널 뿌리면 ↔ 노드블록 바깥면
NODE_IN_GAP = 0.5  # 중앙날개 C 홈 벽 ↔ 노드블록 안쪽 면 (parts_wing NOTCH_CLR)


def tongue_x(g) -> tuple[float, float]:
    """혀 2개의 x: [주 스파 슬리브 뒤끝 .. 배선 통로 앞] 과 [배선 통로 뒤 .. 뒤봉 슬리브 앞] 의 가운데.
    주 스파는 중앙 스파(굵은 쪽) 구멍 지름 K.node.bC 로 잡는다 (센터바디·노드 안쪽·바깥 모두 같은 x 를 씀)."""
    K = g.K.node
    a = float(K.xT) + float(K.bC) / 2 + SLEEVE_WALL
    b = float(K.xR) - float(K.bR) / 2 - SLEEVE_WALL
    mid, rp = (a + b) / 2, float(K.get("dPass", 10.0)) / 2
    x1, x2 = (a + mid - rp) / 2, (mid + rp + b) / 2
    room = min(mid - rp - a, b - mid - rp)
    assert room >= TW + 2 * TONGUE_MIN_GAP, f"혀 자리 부족: 빈칸 {room:.1f} < {TW + 2 * TONGUE_MIN_GAP}"
    return (round(x1, 2), round(x2, 2))


def node_face_y(g) -> float:
    """노드블록 바깥면 (외측 패널 혀 뿌리면) = geom K.node.yOut"""
    return float(g.K.node.yOut)


def node_in_y(g) -> float:
    """노드블록 안쪽 면 (중앙날개 쪽 혀 뿌리면) = geom K.node.yIn"""
    return float(g.K.node.yIn)


def _module_defaults():
    try:
        import geom
        g0 = geom.load()
        return tongue_x(g0), node_face_y(g0), node_in_y(g0)
    except Exception as e:  # noqa: BLE001  geom 이 없을 때(문서 생성 등)만
        print(f"[iface_wing_node] geom 기본값 계산 실패: {e}", file=sys.stderr)
        return (None, None), None, None


TONGUE_X, NODE_FACE_Y, NODE_IN_Y = _module_defaults()
PANEL_ROOT_Y = NODE_FACE_Y + NODE_GAP if NODE_FACE_Y is not None else None


def lap_frame(g, x: float, y_root: float, s: int) -> Plane:
    """혀 한 개의 국소 좌표 Plane. y_root = 혀 뿌리면(A 끝면) y, s = 혀가 나가는 y 방향 (+1/−1)."""
    yI = y_root + s * VI
    _, lo = g.wing_surf(yI)
    a = (lo(x + 4.0) - lo(x - 4.0)) / 8.0
    u = Vector(1, 0, a).normalized()
    w = Vector(-a, 0, 1).normalized()
    return Plane(origin=Vector(x, yI, lo(x)), x_dir=u, z_dir=w)     # 국소 y = 전역 +y


def _prism(pl: Plane, s: int, width: float, vw, u0: float | None = None) -> Solid:
    """국소 (v, w) 다각형 → u 방향 width 만큼 돌출 (u0 = 시작 u, 기본 −width/2)"""
    u0 = -width / 2 if u0 is None else u0
    pts = [pl.from_local_coords(Vector(u0, s * v, w)) for v, w in vw]
    f = Face(Wire.make_polygon(pts, close=True))
    return Solid.extrude(f, pl.x_dir * width)


def tongue(g, x, y_root, s, anchor: bool = True) -> Solid:
    """A 쪽 혀 (인서트 구멍 전). anchor=True: A 속 닻(외피까지 채움, 끝 45°) 포함 → 호출 쪽에서 외형(OML)과 교차할 것.
    anchor=False (노드블록처럼 솔리드 파트): 뿌리면 안 1 mm 까지만."""
    pl = lap_frame(g, x, y_root, s)
    vr, ve = -VI, LT - VI
    if anchor:
        vw = [(ve, P), (ve, P + TT), (vr - LA, P + TT), (vr - LA - (P + TT + 3.0), -3.0), (vr, -3.0), (vr, P)]
    else:
        vw = [(ve, P), (ve, P + TT), (vr - 1.0, P + TT), (vr - 1.0, P)]
    return _prism(pl, s, TW, vw)


def insert_cut(g, x, y_root, s) -> Solid:
    pl = lap_frame(g, x, y_root, s)
    return cl.insert_hole(pl.from_local_coords(Vector(0, 0, P)), pl.z_dir)


def insert_rec(g, x, y_root, s, hw: cl.HwLog, jid: str):
    pl = lap_frame(g, x, y_root, s)
    hw.add("insert", pl.from_local_coords(Vector(0, 0, P)), pl.z_dir, id=f"{jid}-ins", label="M3 insert (lap-joint tongue)",
           d=cl.INSERT_D, depth=cl.INSERT_DEPTH, chamfer=cl.INSERT_CHAMFER)


def pad(g, x, y_root, s, gap: float = 0.0) -> Solid:
    """B 쪽 아랫면 패드 (외피 바깥 −3 까지 그려 둠 → 호출 쪽에서 B 외형과 교차). gap = A 뿌리면 ↔ B 끝면 틈."""
    pl = lap_frame(g, x, y_root, s)
    vb = -VI + gap
    vp = LT - VI + CLR + PAD_PAST
    vw = [(vb, -3.0), (vb, P), (vp, P), (vp + P + 3.0, -3.0)]
    return _prism(pl, s, PW, vw)


def envelope(g, x, y_root, s, gap: float = 0.0) -> Solid:
    """B 에서 빼낼 혀 자리 (혀 + 옆·위 틈 CLR, B 끝면 리브를 뚫음)"""
    pl = lap_frame(g, x, y_root, s)
    vb = -VI + gap - 1.0
    ve = LT - VI + CLR
    vw = [(vb, P), (ve, P), (ve, P + TT + CLR), (vb, P + TT + CLR)]
    return _prism(pl, s, TW + 2 * CLR, vw)


def screw_cut(g, x, y_root, s) -> Solid:
    """B 패드: 카운터보어 Ø6×3.2 (바깥 아랫면) + 통과 Ø3.5 + 맞닿는 면 0.4 릴리프"""
    pl = lap_frame(g, x, y_root, s)
    c = cl.clearance_hole(pl.origin, pl.z_dir, length=P, counterbore=True)
    r = cl.SCREW_D / 2
    k = Solid.make_cone(r, r + RELIEF + 0.3, RELIEF + 0.3, Plane(origin=pl.from_local_coords(Vector(0, 0, P - RELIEF)), z_dir=pl.z_dir))
    return c.fuse(k)


def screw_rec(g, x, y_root, s, hw: cl.HwLog, jid: str, what: str = ""):
    pl = lap_frame(g, x, y_root, s)
    hw.add("screw", pl.origin, pl.z_dir, id=jid, label=f"M3x{SCREW_LEN} SHCS lap joint{(' ' + what) if what else ''} (lower surface, head flush)",
           d=cl.SCREW_D, length=P, screw_len=SCREW_LEN, head_surface="lower", counterbore=[cl.CBORE_D, cl.CBORE_DEPTH])


def screw_axis(g, x, y_root, s):
    pl = lap_frame(g, x, y_root, s)
    return pl.origin, pl.z_dir


# ------------------------------------------------------------------ 노드블록 쪽 (parts_nodes.py 가 씀) — 오른쪽 기준
# 노드블록이 할 일: blk = blk.fuse(node_tongues(g)); blk = blk.cut(node_insert_cuts(g)); node_hw(g, hw)
#   혀 2개는 바깥면 node_face_y(g) 에서 +y 로 LT 만큼, x = tongue_x(g) ± TW/2, z = 아랫면 위 P..P+TT. 왼쪽 = XZ 거울 (id 의 @R → @L).
#   외측 스파 소켓 · 뒤봉 소켓 · 배선 통로와 겹치지 않음 (tongue_x 의 assert).
def node_tongues(g) -> Solid:
    """오른쪽 노드블록 바깥면(y 342)에서 +y 로 나오는 혀 2개 (뿌리 1 mm 가 블록 속). 블록에 fuse 할 것."""
    a, b = (tongue(g, x, NODE_FACE_Y, +1, anchor=False) for x in TONGUE_X)
    return a.fuse(b)


def node_insert_cuts(g) -> Solid:
    a, b = (insert_cut(g, x, NODE_FACE_Y, +1) for x in TONGUE_X)
    return a.fuse(b)


def node_hw(g, hw: cl.HwLog):
    for i, x in enumerate(TONGUE_X):
        insert_rec(g, x, NODE_FACE_Y, +1, hw, f"node_R-OR1-{i + 1}")


# 외측 패널 쪽 (parts_wing.py)
def panel_pads(g) -> list:
    return [pad(g, x, NODE_FACE_Y, +1, gap=NODE_GAP) for x in TONGUE_X]


def panel_screw_hw(g, hw: cl.HwLog):
    for i, x in enumerate(TONGUE_X):
        screw_rec(g, x, NODE_FACE_Y, +1, hw, f"node_R-OR1-{i + 1}", "outer panel OR1 -> wing_N (node-zone piece)")


def panel_cuts(g) -> list:
    out = []
    for x in TONGUE_X:
        out += [envelope(g, x, NODE_FACE_Y, +1, gap=NODE_GAP), screw_cut(g, x, NODE_FACE_Y, +1)]
    return out


# 중앙날개 C3 쪽 (parts_wing.py) — 노드블록 안쪽 혀를 덮는 패드
def c3_pads(g) -> list:
    return [pad(g, x, NODE_IN_Y, -1, gap=NODE_IN_GAP) for x in TONGUE_X]


def c3_cuts(g) -> list:
    out = []
    for x in TONGUE_X:
        out += [envelope(g, x, NODE_IN_Y, -1, gap=NODE_IN_GAP), screw_cut(g, x, NODE_IN_Y, -1)]
    return out


def c3_screw_hw(g, hw: cl.HwLog):
    for i, x in enumerate(TONGUE_X):
        screw_rec(g, x, NODE_IN_Y, -1, hw, f"node_R-C3-{i + 1}", "centre wing C3 -> wing_N (node-zone piece)")


def node_inner_tongues(g) -> Solid:
    a, b = (tongue(g, x, NODE_IN_Y, -1, anchor=False) for x in TONGUE_X)
    return a.fuse(b)


def summary(g) -> dict:
    """사람·도구용 요약 (오른쪽, 왼쪽은 y 부호 반대)"""
    assert (TONGUE_X, NODE_FACE_Y, NODE_IN_Y) == (tongue_x(g), node_face_y(g), node_in_y(g)),         "모듈 기본값과 이 g 가 다름 — 다른 입력이면 함수(tongue_x(g) 등)를 쓸 것"
    rows = []
    for i, x in enumerate(TONGUE_X):
        o, d = screw_axis(g, x, NODE_FACE_Y, +1)
        ins = o + d * P
        rows.append({"id": f"node_R-OR1-{i + 1}", "screw_pos": [round(v, 3) for v in o], "axis": [round(v, 4) for v in d],
                     "insert_pos": [round(v, 3) for v in ins], "screw": f"M3x{SCREW_LEN}"})
    for i, x in enumerate(TONGUE_X):
        o, d = screw_axis(g, x, NODE_IN_Y, -1)
        rows.append({"id": f"node_R-C3-{i + 1}", "screw_pos": [round(v, 3) for v in o], "axis": [round(v, 4) for v in d],
                     "insert_pos": [round(v, 3) for v in o + d * P], "screw": f"M3x{SCREW_LEN}"})
    return {"node_face_y": NODE_FACE_Y, "node_inner_y": NODE_IN_Y, "c3_gap": NODE_IN_GAP, "panel_root_y": PANEL_ROOT_Y, "tongue_x": TONGUE_X,
            "tongue": {"P": P, "TT": TT, "TW": TW, "LT": LT, "VI": VI}, "pad": {"PW": PW, "past": PAD_PAST}, "sites": rows}


# ================================================================== rev3.1 노드 재설계 (사용자 결정 2026-10-05, 통합 담당)
# 시위 전체 노드블록(rev3, 2 × 135~161 g) → 붐 ↔ 스파 교차부의 **작은 클램프 2개/쪽** + 노드 구간 날개 조각 wing_N{R,L} (날개 담당, gyroid).
#   * 주 클램프 (main): 붐 × 주 스파 (x = W.xTube). 중앙 스파 끝 소켓 + 바깥 스파 겹침 부싱 + 붐 위 반쪽 안장. 아래 반쪽 = 캡 (M3×20 4개, 아래에서 위로).
#   * 뒤 클램프 (rear): 붐 × 뒤 튜브 (x = W.xRear). 뒤 튜브 Ø10.2 관통 + 붐 위 반쪽 안장, 아래 캡 (M3×20 4개 — N3 2026-10-07, 이전 2개).
#   * 클램프 윗면 = 날개 OML (창): wing_N 조각에 클램프 외곽 + 0.3 틈의 창을 낸다. 클램프 ↔ wing_N 고정 = M3×8 아랫면에서 곧게 (클램프 인서트).
#   * 출력: 블록 프로필 (cadlib.SLICER_PROFILES['block'] 벽 3 + 자이로이드 5 %, 노드 담당 e8f1aed 와 같음), 소켓·안장 둘레 3 mm·인서트 보스 = modifier 100 %.
#   * 무게 목표: 노드 모듈 합 150~180 g (클램프 4 + 캡 4 + 붐 앞 마개 2 + 스파 부싱 2). 보정 슬라이스: 60 × 52 × 46 클램프 블록 벽 3 · 5 % = 35.2 g, 벽 5 = 46.3 g.
# 스파 이음 [확인 필요 — 통합 담당 제안, 사용자 확인 전]: rev3 은 중앙 Ø25 와 바깥 Ø18 이 노드 안에서 끝과 끝(web 362/368)이라 Mjoin 50.7 N·m 를 PLA 가
#   넘겨야 했다(노드 리뷰: 블록 무게의 절반). rev3.1 은 **바깥 스파를 중앙 스파 속으로 겹쳐 끼움** (Ø18 → Ø23 ID, PLA 부싱 두께 2.4, 겹침 SPAR_OVERLAP)
#   → 굽힘은 카본 ↔ 카본 (부싱 지압 약 2 MPa, 추정), 클램프는 위치·붐 연결만. 바깥 스파 길이 +81 (안쪽 끝 y 362 − 75 = 287). 결정 전에도 클램프 외곽은 같다.
SPAR_OVERLAP = 75.0          # 바깥 스파가 중앙 스파 속으로 들어가는 길이 (= rev3 소켓 insO)
BUSHING_T = 2.4              # PLA 부싱 벽 (Ø23 ID − 0.1 / Ø18 + 0.2), 채움 100 %
CLAMP_SCREW = 20             # 붐 캡 M3×20 (아래에서 위로, 캡 카운터보어 → 클램프 인서트)
CLAMP_SKIN_SCREW = 8         # 클램프 ↔ wing_N M3×8 (아랫면)
CLAMP_WIN_CLR = 0.3          # wing_N 창 ↔ 클램프 틈
CLAMP_WALL = 3.0             # 소켓·안장 둘레 최소 벽 (modifier 100 % 두께)
NODE_MASS_TARGET = (160, 185)   # rev3.3 (DECISIONS 2026-10-08): 노드 관문 185 (= cadlib.MASS_BUDGET_G["nodes"]). rev3.1 (150, 180)


REAR_THROUGH = 14.0          # 중앙 뒤 튜브가 뒤 클램프 바깥 끝을 지나 더 가는 길이 (날개 리뷰 D2 / 노드 rear_tube_path)
SPAR_RINGS = {"len": 15.0, "n": 2, "note": "노드 담당 e8f1aed: 75 mm 부싱 → 양 끝 15 mm 고리 2개 (node_spar_ring_in/out), 지압 약 3.3 MPa (추정)"}


# ================================================================== 노드 클램프 개선 N1~N3 (사용자 승인 2026-10-07, 통합 담당)
# 근거: design/research/assembly/ASSEMBLY_RESEARCH.md 2장 N1~N5, REQUIREMENTS 붐 회전 방지 줄, DECISIONS 2026-10-07, CHANGE_REQUESTS "노드 클램프 개선".
# 붐 드릴 구멍 목록 · 드릴 지그 · 틈 시편은 iface_boom.py (이 파일의 값을 읽음).
#
# N1 분할면 틈 (캡 윗면 ↔ 분할면, 그려진 상태). 두 홈은 붐 축에 중심 → 조이면 캡이 (홈 지름 − 실제 붐 지름) 만큼 올라가 붐에 닿고,
#    남는 틈 = CLAMP_SPLIT_GAP − (홈 지름 − 실제 붐 지름). 남는 틈 > 0 이어야 캡이 붐을 누른다 (지금 0.3 → 남는 틈 0.1 로 크리프 뒤 바로 닿음).
#    기본 1.0. 시편 0.3 / 0.8 / 1.2 (iface_boom.COUPON) 를 뽑아 비교한 뒤 이 값을 바꾼다 (리비전 경계).
#    parts_nodes.CAP_GAP 은 이 값을 읽도록 바꿀 것 (노드 담당).
CLAMP_SPLIT_GAP = 1.0
CLAMP_GAP_COUPONS = (0.3, 0.8, 1.2)
#
# N1 붐 홈 지름 = 실측 붐 지름 입력.
#    실측 전: 공칭 OD (geom boom.OD 25) + 0.2 = 25.2 (지금과 같음).
#    실측 방법: 산 붐(2개) 각각 앞·가운데·뒤 3곳 × 90° 두 방향 = 6번을 캘리퍼(0.01)로 재고, 노드 클램프 자리(앞끝에서 약 540) 근처 값 중
#    **가장 큰 값**을 BOOM_OD_MEASURED 에 적는다 (또는 환경변수 CAD_BOOM_OD_MEAS=25.07). 그러면 홈 = 실측 + 0.1 (BOOM_GROOVE_CLR_MEAS).
#    출력 구멍은 0.1~0.25 작게 나오는 프린터가 많다(CNC Kitchen) → 시편(iface_boom.COUPON)으로 그 프린터의 차이를 먼저 확인하고,
#    시편이 너무 빡빡하면 BOOM_GROOVE_CLR_MEAS 를 0.2 로. 붐 두 개 지름이 0.05 이상 다르면 오른쪽·왼쪽 따로 적지 말고 큰 값 하나로 (캡 틈이 흡수).
BOOM_OD_MEASURED = None      # mm, 실측 후 적기 (None = 공칭 사용)
BOOM_GROOVE_CLR_NOM = 0.2    # 실측 전 홈 여유 (지름)
BOOM_GROOVE_CLR_MEAS = 0.1   # 실측 후 홈 여유 (지름, 조사 +0~0.1)


def boom_od_measured():
    """실측 붐 지름 (환경변수 CAD_BOOM_OD_MEAS 가 먼저, 다음 BOOM_OD_MEASURED). 없으면 None."""
    import os
    v = os.environ.get("CAD_BOOM_OD_MEAS")
    if v:
        return float(v)
    return None if BOOM_OD_MEASURED is None else float(BOOM_OD_MEASURED)


def boom_groove_d(g) -> float:
    """노드 클램프·캡 붐 홈 지름 (두 반쪽 모두 붐 축 중심 원). 실측 전 = 공칭 + 0.2, 실측 후 = 실측 + 0.1."""
    m = boom_od_measured()
    if m is None:
        return round(float(g.boom.OD) + BOOM_GROOVE_CLR_NOM, 3)
    assert abs(m - float(g.boom.OD)) <= 0.5, f"실측 붐 지름 {m} 이 공칭 {g.boom.OD} 과 0.5 넘게 다름 — geom 붐 사양부터 확인"
    return round(m + BOOM_GROOVE_CLR_MEAS, 3)


def clamp_residual_gap(g, gap: float | None = None, boom_od: float | None = None) -> float:
    """조인 뒤 남는 분할면 틈 (추정, 출력 오차 무시) = gap − (홈 지름 − 붐 지름)."""
    gap = CLAMP_SPLIT_GAP if gap is None else gap
    od = boom_od if boom_od is not None else (boom_od_measured() or float(g.boom.OD))
    return round(gap - (boom_groove_d(g) - od), 3)
#
# N2 회전 방지 핀 (REQUIREMENTS 2026-10-07): 주 클램프 길이 가운데 (x = W.xTube), 붐 아래 벽 한 겹에 Ø3.5 구멍 (드릴 지그 iface_boom).
#    주 캡 홈 바닥 (y = 붐 y, 맨 아래) 에서 PLA 핀이 +z 로 올라와 구멍에 꽂힘 — 캡과 한 몸 출력, 핀 둘레 modifier 100 %.
#    핀 길이 = 홈 바닥에서 붐 벽 + 1 (= 2.0 → 붐 속으로 약 1 mm, 끝 0.5×45° 모따기). 뒤 클램프에는 핀 없음 (한 붐에 노드 구멍 1개).
#    붐 속 배선이 있으면 핀 끝 1 mm 에 걸리지 않게 배선을 먼저 넣고 캡을 닫는다 (설명서).
ANTI_ROT_HOLE_D = 3.5        # 붐 드릴 구멍 (M3 통과 구멍과 같은 지름 — 앞끝 마개·꼬리 포드 구멍과 같은 드릴)
ANTI_ROT_PIN_D = 3.2         # 출력 핀 지름 (구멍과 지름 틈 0.3)
ANTI_ROT_PIN_EXTRA = 1.0     # 핀 길이 = 붐 벽 + 이 값
ANTI_ROT_PIN_CHAMFER = 0.5   # 핀 끝 모따기 45°
ANTI_ROT_PIN_ROOT = 0.5      # 핀이 캡 홈 바닥 속으로 묻히는 깊이 (fuse 용)
ANTI_ROT_MOD_R = 3.0         # 핀 둘레 modifier 100 % 반지름 (핀 축에서)


def anti_rot_pin(g) -> dict:
    """주 캡 회전 방지 핀 (오른쪽, 왼쪽은 y 부호 반대). 위치는 그린 상태 (캡 윗면 = 분할면 − CLAMP_SPLIT_GAP) 기준."""
    B = g.boom
    x = float(g.wing.xTube)
    y, zB, t = float(B.y), float(B.z), float(B.t)
    z_floor = zB - boom_groove_d(g) / 2                  # 캡 홈 바닥 (붐 축 아래, 홈 원의 맨 아래)
    L = t + ANTI_ROT_PIN_EXTRA
    return {"id": "node_cap_main_R-pin", "part": "node_cap_main_R", "pos": (x, y, round(z_floor, 3)), "dir": (0, 0, 1),
            "d": ANTI_ROT_PIN_D, "len_above_floor": round(L, 3), "root": ANTI_ROT_PIN_ROOT, "tip_chamfer": ANTI_ROT_PIN_CHAMFER,
            "z_tip": round(z_floor + L, 3), "boom_inner_z": round(zB - float(B.ID) / 2, 3),
            "boom_hole": {"d": ANTI_ROT_HOLE_D, "x": x, "wall": "bottom", "drill": "iface_boom drill jig"},
            "mod100_r": ANTI_ROT_MOD_R, "material": "PLA (캡과 한 몸, 세운 핀 → 층이 핀 축에 수직: 전단은 층 안 방향)",
            "shear_est_N": round(math.pi * ANTI_ROT_PIN_D ** 2 / 4 * 25.0, 0),
            "note": "핀 전단 = 넓이 × 25 MPa (추정, 층 안 PLA). 마찰이 먼저 받고 핀은 미끄러진 뒤의 위치 잠금"}
#
# N3 캡 나사 개수: 주 4 (x ±(hx − 7), y ±17 그대로 — parts_nodes.loads 1개당 104 N, 여유 3.2), 뒤 2 → **4 (x = xRear ± 7, y ±17)**
#    → 1개당 240 → 120 N (여유 1.39 → 2.77, 추정). 무게 +약 2 g. 뒤 캡 카운터보어 Ø6 ↔ 캡 끝(x ±14) 4 mm, 뒤 튜브 구멍 아래 (z 76.2) 와 인서트 끝(61.2) 15 mm.
REAR_CAP_SCREW_DX = 7.0
MAIN_CAP_SCREW_N = 4
REAR_CAP_SCREW_N = 4
# rev3.3 N4 (DECISIONS 2026-10-08 "전부 추천대로", CHANGE_REQUESTS 노드 클램프 "새 충돌" 선택지 (나)):
#   캡 나사 y = 붐 축 ± 18 (rev3.1 ± 17 = rB + 4.5) — 인서트 ↔ 붐 홈 벽을 넓혀 인서트 입구 모따기를 REQUIREMENTS 값 1.0 으로 되돌림.
#   분할면 홈 벽 = 18 − 2.1 (인서트 반지름) − 홈 반지름 12.6 − 모따기 1.0 − 홈 입구 모따기 0.3 ≈ 2.0 (rev3.1 0.5 모따기 때 1.5, 추정).
#   캡·노출부 y 반폭 = 18 + 2.1 + 벽 2.4 = 22.5 = 창 반폭 상한 (parts_nodes.low_half_w 주석이 이 값을 미리 셈). 무게 약 +1 g (추정).
#   노드 담당: parts_nodes.CAP_INSERT_CHAMFER 0.5 → IF.CAP_INSERT_CHAMFER (1.0). 나사 y 는 node_clamps()["…"]["cap_screws"] 에서 자동으로 바뀜.
CAP_SCREW_DY = 18.0
CAP_INSERT_CHAMFER = float(cl.INSERT_CHAMFER)   # 1.0 (REQUIREMENTS "인서트 구멍 Ø4.2 + 입구 챔퍼 1 mm") — 노드 리뷰 D1 의 0.5 예외 취소


# rev3.5 (FEA design/fea/FEA_REPORT.md 74b6cb5 3.2절 · 6절 B, CHANGE_REQUESTS 'FEA 반영 묶음' B):
#   B1 캡 홈 바닥 밑 다리 4.9 → CAP_WEB_MIN 7 이상 (예압만으로 층 안 20 / 26 MPa → 약 10 / 13, 크리프 한계 19 안).
#      캡 아랫면을 내리고 (약 2.1) 나사 머리 자리 높이는 그대로 → 카운터보어가 그만큼 깊어짐 (Ø6 × 3.2 + 2.1). M3×20 물림 그대로.
#   B2 조임 토크 CAP_TORQUE_NM 0.2 N·m (예압 약 330 N, K 0.2 — ASSEMBLY_RESEARCH 0.25~0.35 의 아래쪽). 설명서 3-8b 값 (설명서 담당).
#   B3 주 클램프 56 mm · 캡 나사 6 개 안 (끝 나사 힘 약 −35 %) — 모멘트 시편 결과 전까지 꺼 둠 (MAIN_CLAMP_LONG False, 환경변수 CAD_NODE_MAIN_LONG=1 로 켬).
CAP_WEB_MIN = 7.0
CAP_TORQUE_NM = 0.2
MAIN_CLAMP_LONG = False
MAIN_CLAMP_LONG_HX = 28.0        # 56 mm
MAIN_CLAMP_LONG_DX = (-21.0, 0.0, 21.0)   # 캡 나사 x (주 스파 구멍 Ø25.2 아래 인서트 위끝 ↔ 구멍 바닥 약 10 mm)


def main_clamp_long() -> bool:
    import os
    v = os.environ.get("CAD_NODE_MAIN_LONG")
    return MAIN_CLAMP_LONG if v is None else v.strip() not in ("", "0", "false", "False")


def cap_bottom(g) -> tuple[float, float]:
    """(캡 아랫면 z, 카운터보어 깊이). 머리 자리 = 옛 캡 바닥 (붐 아래 − 벽 3 − 2) + 3.2 그대로."""
    zB, rB = float(g.boom.z), float(g.boom.OD) / 2
    z_old = zB - rB - CLAMP_WALL - 2.0
    z_new = min(z_old, zB - boom_groove_d(g) / 2 - CAP_WEB_MIN)
    return round(z_new, 3), round(cl.CBORE_DEPTH + (z_old - z_new), 3)


def rear_centre_end_y(g) -> float:
    """rev3.1 통합 (날개 리뷰 D2): 중앙 뒤 튜브 끝 y (오른쪽). rev3 은 J.LrC/2 = yIn + insR (327) 에서 끝나 뒤 클램프 (y 344–386) 를
    아무 튜브도 지나지 않았다. → 중앙 뒤 튜브를 클램프 바깥 끝 + REAR_THROUGH (400) 까지 늘린다 (길이 654 → 800, 카본 약 +7 g, 추정).
    바깥 뒤 튜브(z 가 2.7 높음, 뿌리 y yOut − insR = 403)는 그대로. 두 튜브 끝 사이 3 mm 는 wing_N 의 100 % 슬리브가 잇는다.
    geom(computeDesign J.LrC) 은 rev3.1 동결이라 고치지 않고 이 함수가 기준 — 다음 리비전에서 computeDesign 으로 올린다."""
    y1 = float(node_clamps_rear_y(g)[1]) + REAR_THROUGH
    o_start = float(g.K.node.yOut) - float(g.K.node.insR)
    assert y1 <= o_start - 1.0, f"중앙 뒤 튜브 끝 {y1} 이 바깥 뒤 튜브 시작 {o_start} 과 겹침"
    return round(y1, 2)


def node_clamps_rear_y(g) -> tuple[float, float]:
    yb = float(g.boom.y)
    return (yb - 21.0, yb + 21.0)


def node_clamps(g) -> dict:
    """오른쪽 노드 클램프 2개의 외곽 상자·구멍·나사 (왼쪽 = y 부호 반대). 숫자는 모두 geom 에서."""
    W, B, S, n = g.wing, g.boom, g.spar, g.K.node
    yb, zB, rB = float(B.y), float(B.z), float(B.OD) / 2
    xT, xR = float(W.xTube), float(W.xRear)
    up, lo = g.wing_surf(yb)
    z_cap0, cb_depth = cap_bottom(g)               # rev3.5: 캡 바닥 (홈 밑 다리 ≥ CAP_WEB_MIN), 카운터보어 깊이 (머리 자리 높이 유지)
    zsplit = zB                                    # 안장 ↔ 캡 분할면 = 붐 축 높이
    bC, bO, bR = float(n.bC), float(n.bO), float(n.bR)
    hx_main = max(22.0, float(S.centre.D) / 2 + CLAMP_WALL + 6.4)        # 소켓 Ø25.2 + 벽 3 + 캡 나사 보스 반경 (나사 x ± 15, 붐 옆 y ± 17)
    long_ = main_clamp_long()
    main_dx = (-hx_main + 7.0, hx_main - 7.0)
    if long_:                                       # rev3.5 B3 (기본 꺼짐)
        hx_main, main_dx = MAIN_CLAMP_LONG_HX, MAIN_CLAMP_LONG_DX
    main = {"id": "node_clamp_main_R", "x": (xT - hx_main, xT + hx_main), "y": (yb - 26.0, yb + 26.0),
            "z": (z_cap0, None), "z_top": "wing OML (upper surface) in the window", "z_split": zsplit,
            "bores": [{"what": "centre spar end socket", "axis": "y", "x": xT, "z": float(g.z_tube(yb)), "d": bC, "y": (yb - 26.0, float(S.LenC) / 2)},
                      {"what": "outer spar + PLA bushing (overlap)", "axis": "y", "x": xT, "z": float(g.z_tube(yb)), "d": bC,
                       "y": (float(S.LenC) / 2, yb + 26.0), "bushing": {"od": float(S.centre.D) - 2.0 - 0.1, "id": float(S.outer.D) + 0.2, "len": SPAR_OVERLAP}},
                      {"what": "boom", "axis": "x", "y": yb, "z": zB, "d": boom_groove_d(g)},
                      {"what": "wire pass", "axis": "y", "x": float(n.xW), "z": float(n.zW), "d": float(n.dPass)}],
            "cap_screws": [{"pos": (xT + dx, yb + dy, z_cap0), "dir": (0, 0, 1), "screw_len": CLAMP_SCREW, "head_surface": "lower"}
                           for dx in main_dx for dy in (-CAP_SCREW_DY, CAP_SCREW_DY)],   # rev3.3 N4: ± 18 (rev3.1 ± (rB + 4.5) = 17)
            "cap_cbore_depth": cb_depth, "cap_web_min": CAP_WEB_MIN, "torque_Nm": CAP_TORQUE_NM, "long_variant": long_,
            # rev3.1 통합 (날개 리뷰 D1): 옛 혀(x = 스파 축)는 스파 구멍과 8.0 / 5.91 겹쳤다. 노드 담당이 혀를 빼고(SKIN_TABS False, −6 g)
            # wing_N 은 스파·뒤 튜브·겹침 혀로 고정되므로 **혀·나사 없음**으로 확정. 빈 목록 = wing_N 주머니·카운터보어도 내지 않음.
            "skin_tabs": [],
            "skin_screws": [],
            "split_gap": CLAMP_SPLIT_GAP,
            "anti_rot_pin": anti_rot_pin(g),
            "wing_lo_hi_at_x": (round(lo(xT), 2), round(up(xT), 2))}
    rear = {"id": "node_clamp_rear_R", "x": (xR - 14.0, xR + 14.0), "y": node_clamps_rear_y(g), "z": (z_cap0, None),
            "z_top": "wing OML (upper surface) in the window", "z_split": zsplit,
            "bores": [{"what": "centre rear tube (through, ends y rear_centre_end_y)", "axis": "y", "x": xR, "z": float(n.zR), "d": bR},
                      {"what": "boom", "axis": "x", "y": yb, "z": zB, "d": boom_groove_d(g)}],
            "split_gap": CLAMP_SPLIT_GAP,
            "cap_cbore_depth": cb_depth, "cap_web_min": CAP_WEB_MIN, "torque_Nm": CAP_TORQUE_NM,
            # N3 (2026-10-07): 2 → 4개, x = xRear ± REAR_CAP_SCREW_DX
            "cap_screws": [{"pos": (xR + dx, yb + dy, z_cap0), "dir": (0, 0, 1), "screw_len": CLAMP_SCREW, "head_surface": "lower"}
                           for dx in (-REAR_CAP_SCREW_DX, REAR_CAP_SCREW_DX) for dy in (-CAP_SCREW_DY, CAP_SCREW_DY)],   # rev3.3 N4
            "wing_lo_hi_at_x": (round(lo(xR), 2), round(up(xR), 2))}
    assert len(main["cap_screws"]) == (6 if long_ else MAIN_CAP_SCREW_N) and len(rear["cap_screws"]) == REAR_CAP_SCREW_N
    assert CAP_SCREW_DY - cl.INSERT_D / 2 - boom_groove_d(g) / 2 - CAP_INSERT_CHAMFER - 0.3 >= 2.0 - 1e-6, "N4: 분할면 홈 벽 < 2.0 (홈 입구 모따기 0.3 = parts_nodes.GROOVE_MOUTH_CH 포함)"
    assert CAP_SCREW_DY + cl.INSERT_D / 2 + CAP_INSERT_CHAMFER <= main["y"][1] - yb, "주 클램프 y 범위 밖 인서트"
    return {"main": main, "rear": rear, "boom_groove_d": boom_groove_d(g), "boom_od_measured": boom_od_measured(),
            "split_gap": CLAMP_SPLIT_GAP, "residual_gap_est": clamp_residual_gap(g), "gap_coupons": CLAMP_GAP_COUPONS,
            "cap_screw_dy": CAP_SCREW_DY, "cap_insert_chamfer": CAP_INSERT_CHAMFER,
            "node_zone_y": (node_in_y(g), node_face_y(g)), "spar_overlap": SPAR_OVERLAP,
            "bushing_t": BUSHING_T, "mass_target_g": NODE_MASS_TARGET, "profile": "block",
            "rear_centre_end_y": rear_centre_end_y(g), "spar_rings": SPAR_RINGS,
            "wing_N_piece": {"y": (node_in_y(g), node_face_y(g)), "module": "wing", "windows": ["node_clamp_main_R", "node_clamp_rear_R"],
                             "win_clr": CLAMP_WIN_CLR, "joints": "C ↔ N: 겹침 혀 (node_in_y), N ↔ O1: 겹침 혀 (node_face_y) — rev3 노드 혀 자리 그대로 tongue_x(g)"},
            "status": "스파 겹침 이음 [확인 필요]: 사용자 확인 전에는 클램프 외곽·창·나사만 확정, 소켓 안쪽(부싱 vs 끝맞댐)은 두 경우 모두 들어가게 Ø25.2"}


if __name__ == "__main__":
    import json
    import geom
    g_ = geom.load()
    print(json.dumps({"lap": summary(g_), "rev3_1_node_clamps": node_clamps(g_)}, indent=1, ensure_ascii=False, default=float))
