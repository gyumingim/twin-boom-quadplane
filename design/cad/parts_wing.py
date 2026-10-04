"""parts_wing.py — 주익 출력 파트 (build123d 0.11, Fusion/MCP 안 씀)  — 개정 2 (100 % PLA, 나사 체결, 단순화)

    python parts_wing.py          → 모든 파트 만들기 + 검사 + STL/STEP/매니페스트 + 그림(out/img/wing_*.png)
    from parts_wing import build; parts = build()      # {이름: Solid}  (기체 좌표)

구성 (오른쪽을 만들고 왼쪽은 XZ 평면 대칭 — 왼쪽 = 오른쪽 거울상, C1 = C3 거울상)
  wing_C1..C3      중앙날개 y −342..342 (분할 ±114, 각 228). 노드블록(y 258–342, x 521–639)을 C1·C3 홈이 감쌈
                   (앞·뒤 혼이 y 342 까지 — 혼은 상반각 2° 구간). 아랫면은 순수 SD7062 (쐐기 패드 없음:
                   동체 등 페어링이 날개 아랫면 −0.5 로 감쌈). 날개 고정볼트 기둥 4 (x 508/645, y ±39, M3×20)
  wing_OR1..3      외측 패널 y 342.5..900 (분할 528, 714). 뿌리면 = 평평한 리브, M3×10 2개로 노드블록 바깥면(y 342)
   / OL1..3        인서트에 고정 (아랫면 포켓에서). 보조익 자리, 서보 베이(프레임 일체), 힌지봉 베어링
  ail_R1..2/L1..2  보조익 y 360.5..836.5 (분할 597), 카본 Ø3 힌지봉에 꿰어 돎(둥근 앞 R6.5 + 날개 쪽 홈),
                   두 조각은 Ø3 연결 핀 1개로 같이 돌고, 혼은 일체형 (Ø1.6 링크 구멍)
  servo_cover_R/L  PLA 서보 덮개 (M3×10 4개, 패널 인서트)
외피 구조: 'shell' — 실제 외피 0.44 + 끝 리브 1.2 + 스파·뒤봉 웨브 1.2 + 스파/뒤봉 슬리브 + 볼트 보스·포켓 벽을
  모델링 (내부 빈 칸 끝은 45° 지붕 → 서포트 없이 세워 출력). LW-PLA, 벽 6줄·채움 0 %.
조각 이음: 분할면마다 M3×10 2개 (바깥 조각 아랫면 포켓 → 리브 4 mm 관통 → 안쪽 조각 보스의 인서트), 정렬은 스파·뒤봉.
접착 없음: 스파·뒤봉은 끼워져 노드블록과 날개 끝(막힌 구멍) 사이에 갇힘.

좌표: x 코 끝 +뒤, y 오른쪽 +, z 위 +, mm.
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

from build123d import Face, Plane, Rot, Solid, Vector, Wire

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cadlib as cl  # noqa: E402
import geom  # noqa: E402

D2R = math.pi / 180

# ------------------------------------------------------------------ 이 모듈의 설계 값 (다른 모듈이 참조)
# geom.print.cuts 'C' ±100 / 'O' 500,700 / 'A' 519,678 대신 (단순화: 중앙날개가 노드블록을 감싸고, 보조익 2조각)
Y_ROOT = 342.5                    # 외측 패널 뿌리 (노드블록 바깥면 y 342 + 틈 0.5)
CUTS_C = [-114.0, 114.0]          # 중앙날개 분할 (각 228)
CUTS_O = [528.0, 714.0]           # 외측 패널 분할 (185.5 / 186 / 186)
CUT_A = 597.0                     # 보조익 분할 (236.5 / 239.5)
JOINT_X = (505.0, 595.0)          # 조각 이음 M3 자리 x (z = 그 단면 캠버 중간)
ROOT_X = (560.0, 600.0)           # 외측 패널 → 노드블록 M3 자리 x (노드블록 바깥면 y 342, 인서트 −y 방향)
SAD_SEAT = 10.0                   # 날개 고정볼트 머리 자리 = 날개 아랫면 위 10 mm (→ M3×20)
HINGE_ROD = 3.0                   # 보조익 힌지봉 Ø3 카본 (구멍 Ø3.2)

T_SKIN = 0.44     # 외피 (LW-PLA 1줄, g.print.tW)
T_END = 1.2       # 조각 끝 리브
T_WEB = 1.2       # 스파·뒤봉 웨브
SLEEVE = 1.2      # 스파·뒤봉 슬리브 벽
WALL = 1.6        # 포켓·홈·서보 베이 벽
NOTCH_CLR = 0.5
RIB_J = 4.0       # 볼트 머리 아래 리브 (포켓 앞)
POCKET = (11.0, 18.0)   # 포켓 폭(x) · 길이(y)
BOSS_J = 9.4      # 인서트 보스 지름
AIL_GAP = 0.5
HINGE_GAP = 0.5
PIN_D, PIN_L = 3.0, 30.0
HORN_L, HORN_T = 12.0, 3.0
SAD_COL = 11.0    # 날개 고정볼트 기둥 지름

SV = dict(FU=27.0, FV=25.25, CU=18.25, CV=16.5, TC=2.0, ROOF=1.2, POCKET_CLR=0.2,
          INS_U=22.25, INS_V=20.5, RING=2.4, CORNER=4.75, BOSS_D=8.0, SPOT_D=8.4, RIB_U0=11.7, RIB_V=(5.0, 9.0))

DEVIATIONS = [
    "M3 규칙값: 인서트 Ø4.2×6.7 + 1×45° 챔퍼, 통과 Ø3.5, 카운터보어 Ø6.0×3.2. 구입 카본 구멍 = 공칭 + 0.2",
    "분할: geom print.cuts (C ±100, O 500/700, A 519/678) 대신 C ±114 / O 528, 714 / A 597 — 중앙날개가 노드블록을 감싸고"
    " (y 342 까지) 외측 패널 뿌리를 평평한 리브로, 보조익 3 → 2 조각 (모두 240 이하)",
    "날개 고정볼트: 부싱(PETG 접착) 없앰 → 날개 속 기둥 Ø11 + 깊은 머리 자리 Ø6.0, 머리 자리 = 아랫면 위 10 mm, M3×20 4개."
    " 동체 새들 인서트 자리 (508, ±39), (645, ±39) 그대로",
    "쐐기 패드 없앰: 동체 등 페어링·새들이 날개 아랫면(SD7062) −0.5 를 따라감",
    "외측 패널 고정: 노드블록 위 수직 M3×30(스파 관통) 대신 패널 뿌리 리브 → 노드블록 바깥면 인서트 M3×10 2개 "
    "(x 560 / 600, z = y 342 캠버 중간, −y 방향). 노드블록 쪽에 인서트 2개 필요 (parts_nodes 소유)",
    "서보 프레임(PETG 접착) 없앰 → 외측 패널 OR2 에 프레임 일체. 덮개 PLA, M3×10 (인서트 구멍 아래 Ø3.5 연장)",
    "보조익: 테이프 힌지·토크봉 Ø2 → Ø3 카본 힌지봉 (뿌리면에서 넣고 바깥 끝은 막힌 구멍, 안쪽 끝은 중앙날개 C3 뒤 혼이 막음 = 나사 고정된 파트가 끝 마개)."
    " 혼 접착 → 일체형 혼. 두 조각 Ø3×30 연결 핀",
    "서보 탭은 서보 부속 M2 태핑 나사 (서보 구입품) — 기체 체결은 M3 만",
]


# ------------------------------------------------------------------ 작은 도구
def one(shape, what=""):
    sols = shape.solids() if hasattr(shape, "solids") else [shape]
    if len(sols) != 1:
        raise RuntimeError(f"{what}: 솔리드 {len(sols)}개 {[round(s.volume, 1) for s in sols]}")
    return sols[0]


def box(x0, x1, y0, y1, z0, z1) -> Solid:
    return Solid.make_box(x1 - x0, y1 - y0, z1 - z0, Plane((min(x0, x1), min(y0, y1), min(z0, z1))))


def lbox(u0, u1, v0, v1, w0, w1) -> Solid:
    return box(u0, u1, v0, v1, w0, w1)


def cyl_line(p0, p1, d) -> Solid:
    p0, p1 = Vector(p0), Vector(p1)
    return Solid.make_cylinder(d / 2, (p1 - p0).length, Plane(origin=p0, z_dir=(p1 - p0).normalized()))


def fuse_all(lst):
    out = None
    for s in lst:
        out = s if out is None else out.fuse(s)
    return out


def mid_fn(g):
    def mid(y, x):
        u, l = g.wing_surf(y)
        return (u(x) + l(x)) / 2
    return mid


def mirror_hw(hw: cl.HwLog) -> cl.HwLog:
    m = cl.HwLog()
    for it in hw.items:
        d = dict(it)
        d["pos"] = [it["pos"][0], -it["pos"][1], it["pos"][2]]
        d["dir"] = [it["dir"][0], -it["dir"][1], it["dir"][2]]
        m.items.append(d)
    return m


def frustum_y(x0, x1, y_face, z0, z1, sgn, shrink=None) -> Solid:
    """y = y_face 의 사각형(x0..x1, z0..z1)에서 sgn 쪽으로 45° 로 좁아지는 쐐기 (x 방향만 좁힘) — 출력 오버행 받침"""
    D = shrink if shrink is not None else max(0.5, (x1 - x0) / 2 - 0.5)
    w0 = Wire.make_polygon([Vector(x0, y_face, z0), Vector(x1, y_face, z0), Vector(x1, y_face, z1), Vector(x0, y_face, z1)], close=True)
    yy = y_face + sgn * D
    w1 = Wire.make_polygon([Vector(x0 + D, yy, z0), Vector(x1 - D, yy, z0), Vector(x1 - D, yy, z1), Vector(x0 + D, yy, z1)], close=True)
    return Solid.make_loft([w0, w1], ruled=True)


def keep_box(x0, x1, y0, y1, z0, z1):
    """양 y 끝에 45° 쐐기를 단 상자 (어느 쪽으로 세워 출력해도 오버행 없음)"""
    b = box(x0, x1, y0, y1, z0, z1)
    return fuse_all([b, frustum_y(x0, x1, min(y0, y1), z0, z1, -1), frustum_y(x0, x1, max(y0, y1), z0, z1, +1)])


def boss_y(x, z, y_face, sgn, d=BOSS_J, L=11.0) -> Solid:
    """y_face 에서 sgn 쪽으로 길이 L 원통 보스 + 끝에 45° 원뿔"""
    c = Solid.make_cylinder(d / 2, L, Plane(origin=(x, y_face, z), z_dir=(0, sgn, 0)))
    k = Solid.make_cone(d / 2, 0.2, d / 2, Plane(origin=(x, y_face + sgn * L, z), z_dir=(0, sgn, 0)))
    return c.fuse(k)


def col_z(x, y, z0, z1, d=SAD_COL) -> Solid:
    """수직 기둥 (z) + y 양쪽 45° 마름모 (세워 출력 시 오버행 받침)"""
    r = d / 2
    q = r / math.sqrt(2)
    c = Solid.make_cylinder(r, z1 - z0, Plane((x, y, z0)))
    f = Face(Wire.make_polygon([Vector(x - q, y + q, z0), Vector(x, y + r * math.sqrt(2), z0), Vector(x + q, y + q, z0),
                                Vector(x + q, y - q, z0), Vector(x, y - r * math.sqrt(2), z0), Vector(x - q, y - q, z0)], close=True))
    dia = Solid.extrude(f, (0, 0, z1 - z0))
    return c.fuse(dia)


# ------------------------------------------------------------------ 속 빈 날개 조각
def inner_wire(g, y, d):
    """y 단면을 d 만큼 안으로 줄인 닫힌 Wire (shapely buffer, 뒷전 뾰족)"""
    from shapely.geometry import Polygon
    pts = g.wing_section_xz(y)
    P = Polygon(pts).buffer(0)
    Q = P.buffer(-d, join_style=2, mitre_limit=10).simplify(0.02)
    if Q.geom_type != "Polygon":
        Q = max(Q.geoms, key=lambda q: q.area)
    c = list(Q.exterior.coords)[:-1]
    i = max(range(len(c)), key=lambda k: c[k][0])
    c = c[i:] + c[:i]
    if c[1][1] < c[-1][1]:            # TE 다음이 윗면이 되게
        c = [c[0]] + c[1:][::-1]
    pts3 = [Vector(x, y, z) for x, z in c] + [Vector(c[0][0], y, c[0][1])]
    return cl.section_wire(pts3)


def cavity(g, ya, yb, extra=()):
    """조각 속 빈 칸: 외피 T_SKIN, 끝 리브 T_END. 끝 리브는 위아래 외피 사이 다리(≤33 mm)로 출력됨
    (45° 지붕은 둘레를 꽉 채워 조각당 ~40 g 늘어서 뺌)"""
    a, b = ya + T_END, yb - T_END
    ys = [a] + [s for s in sorted(extra) if a + 1 < s < b - 1] + [b]
    return Solid.make_loft([inner_wire(g, y, T_SKIN) for y in ys], ruled=True)


def outer_seg(g, ya, yb, extra=()):
    st = [s for s in extra if ya < s < yb]
    return cl.wing_segment(g, ya, yb, stations=st)


# ------------------------------------------------------------------ 서보 베이 (국소 좌표: u≈x, v≈y, w 아랫면 법선 위)
def servo_plane(g, side=1):
    sv = g.K.servo.ail
    xc, ym = sv.xc, g.wing.ail.ym
    _, lo = g.wing_surf(ym)
    xa, xb = xc - SV["FU"], xc + SV["FU"]
    pa, pb = Vector(xa, ym, lo(xa)), Vector(xb, ym, lo(xb))
    o = pa + (pb - pa) * ((xc - xa) / (xb - xa))
    u = (pb - pa).normalized()
    _, l1 = g.wing_surf(ym + 20)
    _, l0 = g.wing_surf(ym - 20)
    v = Vector(0, 40, l1(xc) - l0(xc)).normalized()
    w = u.cross(v).normalized()
    if side < 0:
        o, u, w = Vector(o.X, -o.Y, o.Z), Vector(u.X, -u.Y, u.Z), Vector(w.X, -w.Y, w.Z)
    return Plane(origin=o, x_dir=u, z_dir=w)


def footprint(off, w0, w1):
    CU, CV, RW, CH = SV["CU"], SV["CV"], SV["RING"], SV["CORNER"]
    f = lbox(-CU - RW - off, CU + RW + off, -CV - RW - off, CV + RW + off, w0, w1)
    for su in (1, -1):
        for svv in (1, -1):
            cu_, cv_ = su * SV["INS_U"], svv * SV["INS_V"]
            f = f.fuse(lbox(cu_ - CH - off, cu_ + CH + off, cv_ - CH - off, cv_ + CH + off, w0, w1))
    return one(f, "footprint").clean()


INS_W = 4.4        # 덮개 보스 높이 = 인서트 입구 w
SCREW_COVER = 10.0


def servo_local(g):
    """(keep, cut, ribs, cover, hw_panel, hw_cover, info) — 국소 좌표"""
    sv = g.K.servo.ail
    sp = sv.sp
    CU, CV, TC = SV["CU"], SV["CV"], SV["TC"]
    wc1 = TC + sv.depth
    wtop = wc1 + SV["ROOF"]
    keep = footprint(WALL, -6, wtop)                             # 옛 PETG 프레임 모양 벽 (패널 일체)
    cut = [lbox(-CU, CU, -CV, CV, -6, wc1),                      # 서보 칸 (지붕 wc1..wtop 남김)
           footprint(SV["POCKET_CLR"], -6, TC)]                    # 덮개 자리 (아랫면과 같은 높이)
    hw_p, hw_c = [], []
    for su in (1, -1):
        for svv in (1, -1):
            p = (su * SV["INS_U"], svv * SV["INS_V"])
            cut.append(Solid.make_cylinder(SV["SPOT_D"] / 2, INS_W - TC + 0.5, Plane((p[0], p[1], TC - 0.5))))
            cut.append(cl.insert_hole((p[0], p[1], INS_W), (0, 0, 1)))
            ext = SCREW_COVER - (INS_W - cl.CBORE_DEPTH) + 0.8
            cut.append(Solid.make_cylinder(cl.SCREW_D / 2, ext, Plane((p[0], p[1], INS_W))))
            hw_p.append(("insert", (p[0], p[1], INS_W), (0, 0, 1), dict(label="M3 insert (servo cover)", d=cl.INSERT_D,
                                                                          depth=cl.INSERT_DEPTH, chamfer=cl.INSERT_CHAMFER)))
    # 서보 탭 리브 + M2 파일럿 (서보 부속 나사)
    r0, r1 = SV["RIB_V"]
    ribs = []
    wserv = TC + (sv.depth - sp.W) / 2 + sp.W / 2
    for s in (1, -1):
        rb = lbox(min(s * SV["RIB_U0"], s * CU), max(s * SV["RIB_U0"], s * CU) + (0.3 if s > 0 else -0.3), r0, r1, TC, wc1 + 0.3)
        u = s * sp.pitch / 2
        rb = rb.cut(Solid.make_cylinder(0.8, r1 - r0 + 1, Plane(origin=(u, r1 + 0.5, wserv), z_dir=(0, -1, 0))))
        ribs.append(rb)
    # 덮개 (PLA)
    cover = footprint(0, 0, TC)
    for su in (1, -1):
        for svv in (1, -1):
            cover = cover.fuse(Solid.make_cylinder(SV["BOSS_D"] / 2, INS_W, Plane((su * SV["INS_U"], svv * SV["INS_V"], 0))))
    cover = one(cover, "cover").clean()
    for su in (1, -1):
        for svv in (1, -1):
            p = (su * SV["INS_U"], svv * SV["INS_V"])
            cover = cover.cut(cl.clearance_hole((p[0], p[1], 0), (0, 0, 1), length=INS_W))
            hw_c.append(("screw", (p[0], p[1], 0), (0, 0, 1), dict(label="M3x10 SHCS (servo cover)", d=cl.SCREW_D, length=INS_W,
                                                                    counterbore=[cl.CBORE_D, cl.CBORE_DEPTH])))
    us = sv.xShaft - sv.xc
    cover = one(cover.cut(lbox(us - sv.slotL / 2, us + sv.slotL / 2, CV - sv.slotW, CV, -1, TC + 1)), "cover slot")
    info = {"servo": sp.n, "cavity_uvw": [2 * CU, 2 * CV, sv.depth], "cover_t": TC, "arm_slot": [sv.slotL, sv.slotW],
            "arm_v": round(CV - sv.slotW / 2, 2), "w_servo_axis": round(wserv, 2)}
    return keep, cut, ribs, cover, hw_p, hw_c, info


def place(pl: Plane, s):
    return pl.location * s


def place_hw(pl: Plane, items, hw=None) -> cl.HwLog:
    hw = hw or cl.HwLog()
    for kind, pos, d, spec in items:
        P = pl.from_local_coords(Vector(*pos))
        D = pl.from_local_coords(Vector(*d)) - pl.origin
        hw.add(kind, P, D, **spec)
    return hw


# ------------------------------------------------------------------ 조각 이음
def joint_tools(g, c, xs, z_at, b_sgn=+1, with_insert=True):
    """분할면 y=c. 바깥 조각 B (c 의 b_sgn 쪽): 포켓 + 리브 RIB_J 관통 Ø3.5. 안쪽 조각 A: 인서트 보스.
    반환 dict(keepA, keepB, cutA, cutB, hwA, hwB)"""
    out = dict(keepA=[], keepB=[], cutA=[], cutB=[], hwA=cl.HwLog(), hwB=cl.HwLog())
    pw, pl_ = POCKET
    for x in xs:
        z = z_at(x)
        seat = c + b_sgn * RIB_J
        far = seat + b_sgn * pl_
        y0, y1 = sorted((c, far + b_sgn * WALL))
        out["keepB"].append(keep_box(x - pw / 2 - WALL, x + pw / 2 + WALL, y0, y1, z - 40, z + pw / 2 + WALL))
        out["cutB"].append(box(x - pw / 2, x + pw / 2, min(seat, far), max(seat, far), z - 40, z + pw / 2))
        out["cutB"].append(cl.clearance_hole((x, seat, z), (0, -b_sgn, 0), length=RIB_J + 0.5, counterbore=False))
        out["hwB"].add("screw", (x, seat, z), (0, -b_sgn, 0), label="M3x10 SHCS (segment joint, head in lower-surface pocket)",
                       d=cl.SCREW_D, length=RIB_J)
        if with_insert:
            out["keepA"].append(boss_y(x, z, c, -b_sgn))
            out["cutA"].append(cl.insert_hole((x, c, z), (0, -b_sgn, 0)))
            out["cutA"].append(Solid.make_cylinder(cl.SCREW_D / 2, 10 - RIB_J + 1.0, Plane(origin=(x, c, z), z_dir=(0, -b_sgn, 0))))
            out["hwA"].add("insert", (x, c, z), (0, -b_sgn, 0), label="M3 insert (segment joint)", d=cl.INSERT_D,
                           depth=cl.INSERT_DEPTH, chamfer=cl.INSERT_CHAMFER)
    return out


# ------------------------------------------------------------------ 중앙날개 (C2, C3)
def centre_parts(g):
    W, S, n = g.wing, g.spar, g.K.node
    mid = mid_fn(g)
    yb = W.yb
    YE = n.yOut                         # 342
    zT = W.zTube0
    zR = mid(yb, W.xRear)
    common_keep = [
        box(W.xTube - T_WEB / 2, W.xTube + T_WEB / 2, -YE - 1, YE + 1, 0, 200),                # 스파 웨브
        box(W.xRear - T_WEB / 2, W.xRear + T_WEB / 2, -YE - 1, YE + 1, 0, 200),                # 뒤봉 웨브
        cyl_line((W.xTube, -YE - 1, zT), (W.xTube, YE + 1, zT), S.centre.D + cl.BORE_CLR + 2 * SLEEVE),
        cyl_line((W.xRear, -YE - 1, zR), (W.xRear, YE + 1, zR), S.rearRod + cl.BORE_CLR + 2 * SLEEVE),
    ]
    common_cut = [
        cl.bore((W.xTube, -YE - 1, zT), (0, 1, 0), 2 * YE + 2, S.centre.D),
        cl.bore((W.xRear, -YE - 1, zR), (0, 1, 0), 2 * YE + 2, S.rearRod),
        cyl_line((n.xW, -YE - 1, n.zW), (n.xW, YE + 1, n.zW), n.dPass),                         # 배선 Ø10 (리브 관통)
    ]
    # 노드블록 홈 (양쪽) + 벽
    for s in (1, -1):
        y0, y1 = sorted((s * (n.yIn - NOTCH_CLR), s * (YE + 5)))
        common_cut.append(box(n.xB0 - NOTCH_CLR, n.xB1 + NOTCH_CLR, y0, y1, 20, 140))
        ya, yb_ = sorted((s * (n.yIn - NOTCH_CLR - WALL), s * (YE + 5)))
        common_keep.append(box(n.xB0 - NOTCH_CLR - WALL, n.xB1 + NOTCH_CLR + WALL, ya, yb_, 20, 140))   # 홈 벽 (위아래 외피 사이 다리)
    # 조각 이음 ±114: C2 = A (인서트 양 끝), C3 = B (+), C1 = B (−, 거울)
    c = CUTS_C[1]
    J = joint_tools(g, c, JOINT_X, lambda x: mid(c, x), +1)
    Jm = joint_tools(g, -c, JOINT_X, lambda x: mid(-c, x), -1)
    # 날개 고정볼트 기둥 (C2)
    sad = g.K.sad
    sad_keep, sad_cut, hw_sad, sad_info = [], [], cl.HwLog(), []
    for b in sad.bolts:
        for s in (1, -1):
            bx, by = b.x, s * b.y
            up, lo = g.wing_surf(by)
            zl, zu = lo(bx), up(bx)
            seat = zl + SAD_SEAT
            sad_keep.append(col_z(bx, by, zl - 5, zu + 5))
            sad_cut.append(cl.clearance_hole((bx, by, zu + 0.01), (0, 0, -1), length=zu - zl + 1, counterbore=True,
                                             cb_depth=zu - seat))
            hw_sad.add("screw", (bx, by, seat), (0, 0, -1), label="M3x20 SHCS wing saddle bolt (head seat 10 above wing lower surface)",
                       d=cl.SCREW_D, length=SAD_SEAT, counterbore=[cl.CBORE_D, round(zu - seat, 2)])
            sad_info.append({"x": bx, "y": by, "z_lower": round(zl, 2), "z_upper": round(zu, 2), "z_seat": round(seat, 2)})
    sl = sad.slot
    sad_cut.append(box(sl.x0, sl.x1, -sl.w / 2, sl.w / 2, W.zSad - 5, n.zW))

    t0 = time.time()
    # C2
    ya, yb2 = CUTS_C
    out = outer_seg(g, ya, yb2)
    cav = cavity(g, ya, yb2)
    keep = fuse_all(common_keep + J["keepA"] + Jm["keepA"] + sad_keep)
    C2 = one(out.cut(cav.cut(keep)), "C2 shell")
    C2 = one(C2.cut(fuse_all(common_cut + J["cutA"] + Jm["cutA"] + sad_cut)), "C2 cuts")
    hw2 = cl.HwLog(J["hwA"].items + Jm["hwA"].items + hw_sad.items)
    hw2.add("bore", (W.xTube, ya, zT), (0, 1, 0), label=f"centre spar Ø{S.centre.D} (Ø{S.centre.D + 0.2:.1f}, slip fit, no glue)", d=S.centre.D + 0.2)
    hw2.add("bore", (W.xRear, ya, zR), (0, 1, 0), label=f"rear rod Ø{S.rearRod} (Ø{S.rearRod + 0.2:.1f})", d=S.rearRod + 0.2)
    # C3
    ya, yb3 = CUTS_C[1], YE
    st = [yb, (yb + YE) / 2]
    out = outer_seg(g, ya, yb3, st)
    cav = cavity(g, ya, yb3, st)
    keep = fuse_all(common_keep + J["keepB"])
    C3 = one(out.cut(cav.cut(keep)), "C3 shell")
    C3 = one(C3.cut(fuse_all(common_cut + J["cutB"])), "C3 cuts")
    hw3 = cl.HwLog(list(J["hwB"].items))
    hw3.add("bore", (W.xTube, ya, zT), (0, 1, 0), label=f"centre spar Ø{S.centre.D} (Ø{S.centre.D + 0.2:.1f})", d=S.centre.D + 0.2)
    info = {"time": round(time.time() - t0, 1), "saddle": sad_info, "joint_y": c,
            "joint_sites": [[x, round(mid(c, x), 2)] for x in JOINT_X]}
    return C2, hw2, C3, hw3, info


# ------------------------------------------------------------------ 외측 패널 (오른쪽)
def hinge_axis(g):
    W, ail = g.wing, g.wing.ail
    mid = mid_fn(g)
    xh = W.xLE + ail.hinge * g.chord(ail.ym)
    yA, yB = Y_ROOT - 1, 852.0
    pA, pB = Vector(xh, yA, mid(yA, xh)), Vector(xh, yB, mid(yB, xh))
    h = min((lambda u, l: (u(xh) - l(xh)) / 2)(*g.wing_surf(y)) for y in (ail.y1, ail.ym, ail.y2))
    return xh, pA, pB, h


def axis_pt(pA, pB, y):
    t = (y - pA.Y) / (pB.Y - pA.Y)
    return pA + (pB - pA) * t


def outer_parts(g):
    W, S, n, J = g.wing, g.spar, g.K.node, g.K.join
    yt = W.b / 2
    mid = mid_fn(g)
    ail = W.ail
    xh, pA, pB, h = hinge_axis(g)
    t = math.tan(W.dih * D2R)
    dS = Vector(0, 1, t).normalized()
    y0 = Y_ROOT
    # 스파 Ø10 (2°, 노드블록 소켓에서 y 810 까지, 막힌 끝)
    pS0 = Vector(W.xTube, y0 - 1, g.z_tube(y0 - 1))
    LS = (S.yEnd + 0.5 - pS0.Y) / dS.Y
    # 뒤봉 (parts_nodes 외측 뒤봉 소켓과 같은 축)
    yE = J.yRodEnd
    ymR = (n.yOut + yE) / 2
    zr = lambda y: mid(ymR, W.xRear) + t * (y - ymR)
    pR0, pR1 = Vector(W.xRear, y0 - 1, zr(y0 - 1)), Vector(W.xRear, yE + 0.5, zr(yE + 0.5))
    keep = [
        box(W.xTube - T_WEB / 2, W.xTube + T_WEB / 2, y0 - 1, yt + 1, 0, 250),
        box(W.xRear - T_WEB / 2, W.xRear + T_WEB / 2, y0 - 1, yt + 1, 0, 250),
        cl.bore(pS0, dS, LS + 1.2, S.outer.D + 2 * SLEEVE, clearance=cl.BORE_CLR),
        cl.bore(pR0, pR1 - pR0, (pR1 - pR0).length + 1.2, S.rearRod + 2 * SLEEVE, clearance=cl.BORE_CLR),
    ]
    cut = [
        cl.bore(pS0, dS, LS, S.outer.D),
        cl.bore(pR0, pR1 - pR0, (pR1 - pR0).length, S.rearRod),
    ]
    # 보조익 자리: x ≥ xh 상자 ∪ 힌지축 원통 R h+gap (날개 쪽 오목 홈)
    ya1, ya2 = ail.y1 - AIL_GAP, ail.y2 + AIL_GAP
    a1, a2 = axis_pt(pA, pB, ya1), axis_pt(pA, pB, ya2)
    aut = box(xh, W.xLE + W.cr + 30, ya1, ya2, 0, 250).fuse(cyl_line(a1, a2, 2 * (h + HINGE_GAP)))
    cut.append(aut)
    keep.append(box(xh - h - HINGE_GAP - WALL, W.xLE + W.cr + 30, ya1 - WALL, ya2 + WALL, 0, 250))
    # 힌지봉 Ø3 (뿌리면 → y 852 막힌 끝) + 베어링 슬리브
    keep.append(cyl_line(pA, axis_pt(pA, pB, ya1 + 1), 9.0))
    keep.append(cyl_line(axis_pt(pA, pB, ya2 - 1), pB + (pB - pA).normalized() * 3, 9.0))
    cut.append(cl.bore(pA, pB - pA, (pB - pA).length, HINGE_ROD))
    # 서보 베이 (OR2, 프레임 일체)
    pl = servo_plane(g, 1)
    skeep, scut, sribs, cover_l, hwp_l, hwc_l, sinfo = servo_local(g)
    keep.append(place(pl, skeep))
    cut += [place(pl, s) for s in scut]
    # 배선 Ø10: 뿌리 리브 (노드블록 통로 x,z 와 같은 자리) → 서보 베이
    pw0 = Vector(n.xW, y0 - 1, n.zW + t * (y0 - n.yOut))
    pw1 = pl.from_local_coords(Vector(n.xW - g.K.servo.ail.xc, -5.0, 9.0))
    cut.append(cyl_line(pw0, pw1, n.dPass))
    # 뿌리 → 노드블록 M3×10 2개 (포켓은 OR1)
    R = joint_tools(g, y0, ROOT_X, lambda x: mid(n.yOut, x), +1, with_insert=False)
    # 조각 이음 528, 714
    J1 = joint_tools(g, CUTS_O[0], JOINT_X, lambda x: mid(CUTS_O[0], x), +1)
    J2 = joint_tools(g, CUTS_O[1], JOINT_X, lambda x: mid(CUTS_O[1], x), +1)

    edges = [y0] + CUTS_O + [yt]
    names = ["wing_OR1", "wing_OR2", "wing_OR3"]
    extra_keep = {0: R["keepB"] + J1["keepA"], 1: J1["keepB"] + J2["keepA"], 2: J2["keepB"]}
    extra_cut = {0: R["cutB"] + J1["cutA"], 1: J1["cutB"] + J2["cutA"], 2: J2["cutB"]}
    extra_hw = {0: R["hwB"].items + J1["hwA"].items, 1: J1["hwB"].items + J2["hwA"].items, 2: J2["hwB"].items}
    segs = {}
    for k in range(3):
        ya, yb = edges[k], edges[k + 1]
        st = [s for s in (ya1, ya2, ail.ym, S.yEnd) if ya + 1 < s < yb - 1]
        out = outer_seg(g, ya, yb, st)
        cav = cavity(g, ya, yb, st)
        kp = fuse_all(keep + extra_keep[k])
        P = one(out.cut(cav.cut(kp)), f"{names[k]} shell")
        P = P.cut(fuse_all(cut + extra_cut[k]))
        if k == 1:
            P = P.fuse(fuse_all([place(pl, r) for r in sribs]))
        P = one(P, f"{names[k]} cuts")
        hw = cl.HwLog(list(extra_hw[k]))
        if k == 1:
            place_hw(pl, hwp_l, hw)
            hw.add("hole", pl.origin, pl.z_dir, label="servo bay (frame integral), M2 servo-tab pilots Ø1.6 x2 (servo hardware)")
        if ya < S.yEnd:
            hw.add("bore", pS0 + dS * ((ya - pS0.Y) / dS.Y), dS, label=f"outer spar Ø{S.outer.D} (Ø{S.outer.D + 0.2:.1f}, slip fit, blind end y {S.yEnd})",
                   d=S.outer.D + 0.2)
            hw.add("bore", (W.xRear, ya, zr(ya)), pR1 - pR0, label=f"rear rod Ø{S.rearRod} (Ø{S.rearRod + 0.2:.1f})", d=S.rearRod + 0.2)
        if k in (0, 2):
            hw.add("bore", axis_pt(pA, pB, ya + 1), pB - pA, label=f"aileron hinge rod Ø{HINGE_ROD} bearing (Ø{HINGE_ROD + 0.2:.1f})",
                   d=HINGE_ROD + 0.2)
        segs[names[k]] = (P, hw, (ya, yb))
    cover = one(place(pl, cover_l), "cover placed")
    hwc = place_hw(pl, hwc_l)
    info = {"servo": sinfo, "plane": {"origin": [round(v, 2) for v in pl.origin], "u": [round(v, 4) for v in pl.x_dir],
                                      "w": [round(v, 4) for v in pl.z_dir]},
            "hinge": {"x": round(xh, 2), "pA": [round(v, 2) for v in pA], "pB": [round(v, 2) for v in pB], "nose_r": round(h, 2)},
            "root_bolts": [[x, n.yOut, round(mid(n.yOut, x), 2)] for x in ROOT_X],
            "joint_sites": {str(c): [[x, round(mid(c, x), 2)] for x in JOINT_X] for c in CUTS_O},
            "rear_axis": {"zA": round(zr(W.yb), 3), "slope": round(t, 6)}}
    return segs, cover, hwc, pl, info


def ailerons(g):
    """보조익 2조각 (오른쪽): 외형 ∩ (x ≥ xh ∪ 힌지축 원통 R h). Ø3 힌지봉 구멍, Ø3 연결 핀, 일체형 혼"""
    W, ail = g.wing, g.wing.ail
    mid = mid_fn(g)
    xh, pA, pB, h = hinge_axis(g)
    yA, yB = ail.y1 + AIL_GAP, ail.y2 - AIL_GAP
    body = outer_seg(g, yA - 1, yB + 1, [ail.ym, CUT_A])
    a1, a2 = axis_pt(pA, pB, yA), axis_pt(pA, pB, yB)
    reg = box(xh, W.xLE + W.cr + 30, yA, yB, 0, 250).fuse(cyl_line(a1, a2, 2 * h))
    A = one(body.intersect(reg), "aileron")
    cuts = [cl.bore(axis_pt(pA, pB, yA - 1), pB - pA, yB - yA + 2, HINGE_ROD)]
    xp = xh + 12.0
    zp = mid(CUT_A, xp)
    cuts.append(cl.bore((xp, CUT_A - PIN_L / 2 - 0.5, zp), (0, 1, 0), PIN_L + 1, PIN_D))
    # 일체형 혼 (서보 팔과 같은 y, 아랫면, 45° 받침 쪽 = −y)
    sv = g.K.servo.ail
    y_arm = ail.ym + (SV["CV"] - sv.slotW / 2)
    _, lo = g.wing_surf(y_arm)
    hx0, hx1 = xh + 1.0, xh + 13.0
    zs = max(lo(hx0), lo(hx1)) + 1.5
    L = HORN_L
    f = Face(Wire.make_polygon([Vector(hx0, y_arm - HORN_T / 2 - L, zs), Vector(hx0, y_arm + HORN_T / 2, zs),
                                Vector(hx0, y_arm + HORN_T / 2, zs - L - 1.5), Vector(hx0, y_arm - HORN_T / 2, zs - L - 1.5)], close=True))
    horn = Solid.extrude(f, (hx1 - hx0, 0, 0))
    A = one(A.fuse(horn), "aileron + horn")
    zhole = zs - L + 2.0
    cuts.append(Solid.make_cylinder(0.8, HORN_T + 2, Plane(origin=(xh + 3.0, y_arm - HORN_T / 2 - 1, zhole), z_dir=(0, 1, 0))))
    A = one(A.cut(fuse_all(cuts)), "aileron cuts")
    out = {}
    for nm, (lo_, hi_) in (("ail_R1", (yA - 1, CUT_A)), ("ail_R2", (CUT_A, yB + 1))):
        s = one(A.intersect(box(400, 900, lo_, hi_, 0, 250)), nm)
        hw = cl.HwLog()
        hw.add("bore", axis_pt(pA, pB, max(lo_, yA)), pB - pA, label=f"hinge rod Ø{HINGE_ROD} (Ø{HINGE_ROD + 0.2:.1f}, free rotation)", d=HINGE_ROD + 0.2)
        hw.add("dowel", (xp, CUT_A, zp), (0, 1, 0), label=f"coupling pin Ø{PIN_D}x{PIN_L} carbon (both halves turn together)", d=PIN_D + 0.2,
               depth=PIN_L / 2 + 0.5)
        if nm == "ail_R2":
            hw.add("hole", (xh + 3.0, y_arm, zhole), (0, 1, 0), label="integral horn, pushrod hole Ø1.6", d=1.6)
        out[nm] = (s, hw, (lo_, hi_))
    info = {"hinge_x": round(xh, 2), "nose_r": round(h, 2), "horn": {"x": round(xh + 3.0, 2), "y": round(y_arm, 2), "z": round(zhole, 2),
            "below_hinge": round(axis_pt(pA, pB, y_arm).Z - zhole, 2)}, "pin": [round(xp, 2), CUT_A, round(zp, 2)]}
    return out, info


# ------------------------------------------------------------------ 출력 방향 (세워서, 오버행 없는 쪽이 위)
UP_Y = Rot(90, 0, 0)        # 모델 +y 가 위
DOWN_Y = Rot(-90, 0, 0)     # 모델 −y 가 위
# 오른쪽: C2·C3·OR1·OR2 = 안쪽 끝이 베드 (+y 위), OR3 = 날개 끝이 베드 (보조익 자리 위 날개 끝 칸 오버행 없음)
PRINT_UP = {"wing_C2": +1, "wing_C3": +1, "wing_OR1": +1, "wing_OR2": +1, "wing_OR3": -1, "ail_R1": +1, "ail_R2": +1}


def best_rz(part, loc, step=2.5):
    lim = cl.BED - 2 * cl.MARGIN
    best = None
    rz = 0.0
    while rz < 180 - 1e-9:
        bb = (Rot(0, 0, rz) * (loc * part)).bounding_box()
        d = [bb.size.X, bb.size.Y, bb.size.Z]
        slack = min(lim - v for v in d)
        if best is None or slack > best[0] + 1e-6:
            best = (slack, rz, d)
        rz += step
    return best[1], best[0]


# ------------------------------------------------------------------ 전체
def build_full(g=None, log=print):
    g = g or geom.load()
    W, S = g.wing, g.spar
    t0 = time.time()
    parts, refs = {}, {}

    def add(name, solid, mat, cons, hw, meta, orientation, rz=None):
        parts[name] = dict(part=solid, material=mat, construction=cons, hw=hw, meta=meta, orientation=orientation, rz=rz)

    shell_meta = {"construction_choice": f"shell: 외피 {T_SKIN} + 끝 리브 {T_END} + 웨브 {T_WEB} + 슬리브 {SLEEVE} + 보스/포켓 벽 {WALL} 를 모델링."
                                           " LW-PLA, 벽 6줄(굵은 곳은 꽉 참)·채움 0 %, 끝 리브는 외피 사이 다리(≤33 mm) — 서포트 없음",
                  "print": "날개폭(y)을 위로 세워 출력 (분할면이 베드)"}

    log("중앙날개 …")
    C2, hw2, C3, hw3, cinfo = centre_parts(g)
    log(f"  {time.time() - t0:.1f}s")
    add("wing_C2", C2, "LW", "shell", hw2, dict(shell_meta, span=list(CUTS_C), notes="양 끝 인서트 2+2, 날개 고정볼트 기둥 4 (M3×20, 머리 자리 깊이), 배선 슬롯"), UP_Y)
    add("wing_C3", C3, "LW", "shell", hw3, dict(shell_meta, span=[CUTS_C[1], g.K.node.yOut],
                                                 notes="노드블록 홈(앞·뒤 혼 y 342 까지), 안쪽 끝 포켓 2 (M3×10 → C2)"), UP_Y)
    add("wing_C1", one(C3.mirror(Plane.XZ)), "LW", "shell", mirror_hw(hw3),
        dict(shell_meta, span=[-g.K.node.yOut, CUTS_C[0]], notes="C3 의 거울상"), DOWN_Y)

    log("외측 패널 …")
    segs, cover, hwc, pl, pinfo = outer_parts(g)
    log(f"  {time.time() - t0:.1f}s")
    log("보조익 …")
    ails, ainfo = ailerons(g)
    log(f"  {time.time() - t0:.1f}s")
    for side, sfx in ((1, "R"), (-1, "L")):
        for nm, (s, hw, (lo, hi)) in list(segs.items()) + list(ails.items()):
            name = nm.replace("_OR", "_O" + sfx).replace("ail_R", "ail_" + sfx)
            up = PRINT_UP[nm] * side
            meta = dict(shell_meta if nm.startswith("wing") else {"construction_choice": "vase: 솔리드 외형 + 구멍, LW-PLA 벽 1줄(0.44)·채움 0 % — 힌지봉·핀 구멍 벽이 슬리브, 혼은 벽만으로 꽉 참"},
                        span=[round(side * lo, 2), round(side * hi, 2)])
            if nm == "wing_OR1":
                meta["notes"] = "뿌리 리브 → 노드블록 M3×10 2 (아랫면 포켓), 힌지봉 입구 (C3 뒤 혼이 막음)"
            elif nm == "wing_OR2":
                meta["notes"] = "서보 베이 일체 (덮개 인서트 4)"
            elif nm == "wing_OR3":
                meta["notes"] = "날개 끝이 베드 (보조익 자리 위 오버행 없음). 스파·뒤봉 막힌 끝, 힌지봉 막힌 끝 y 852"
            elif nm.startswith("ail"):
                meta.update(ainfo, notes="Ø3 힌지봉에 꿰어 끼움 (접착 없음). 두 조각은 Ø3×30 핀으로 같이 돎")
            mat = "LW"
            cons = "shell" if nm.startswith("wing") else "vase"
            add(name, s if side > 0 else one(s.mirror(Plane.XZ)), mat, cons, hw if side > 0 else mirror_hw(hw), meta,
                UP_Y if up > 0 else DOWN_Y)
        plS = servo_plane(g, side)
        cv = cover if side > 0 else one(cover.mirror(Plane.XZ))
        add(f"servo_cover_{sfx}", cv, "PLA", "solid", hwc if side > 0 else mirror_hw(hwc),
            dict(notes="M3×10 4개 (카운터보어 Ø6×3.2), 서보 팔 슬롯. 서보를 베이에 눌러 잡음", print="바깥면을 베드에"),
            plS.location.inverse(), 0)

    # 참조 (구입품)
    n, J = g.K.node, g.K.join
    t = math.tan(W.dih * D2R)
    mid = mid_fn(g)
    xh, pA, pB, h = hinge_axis(g)
    oStart = n.yOut - S.insO
    ymR = (n.yOut + J.yRodEnd) / 2
    zrR = lambda y: mid(ymR, W.xRear) + t * (y - ymR)
    zC = mid(W.yb, W.xRear)
    rC = n.yIn + n.insR
    refs["wing_ref_centre_spar"] = (cl.ref_tube((W.xTube, -S.LenC / 2, W.zTube0), (W.xTube, S.LenC / 2, W.zTube0), S.centre.D, S.centre.d),
                                    f"중앙 주스파 Ø{S.centre.D}×{S.centre.d} L{S.LenC}")
    refs["wing_ref_rear_rod_C"] = (cl.ref_tube((W.xRear, -rC, zC), (W.xRear, rC, zC), S.rearRod), f"중앙 뒤봉 Ø{S.rearRod} L{2 * rC:.0f}")
    for side, sfx in ((1, "R"), (-1, "L")):
        m = (lambda p: Vector(p.X, side * p.Y, p.Z))
        refs[f"wing_ref_outer_spar_{sfx}"] = (cl.ref_tube((W.xTube, side * oStart, g.z_tube(oStart)), (W.xTube, side * S.yEnd, g.z_tube(S.yEnd)),
                                                          S.outer.D, S.outer.d), f"외측 주스파 Ø{S.outer.D}×{S.outer.d} L{S.LenO}")
        y0r = n.yOut - n.insR
        refs[f"wing_ref_rear_rod_{sfx}"] = (cl.ref_tube((W.xRear, side * y0r, zrR(y0r)), (W.xRear, side * J.yRodEnd, zrR(J.yRodEnd)), S.rearRod),
                                            f"외측 뒤봉 Ø{S.rearRod} L{J.LrO}")
        p0, p1 = axis_pt(pA, pB, Y_ROOT + 0.5), axis_pt(pA, pB, pB.Y - 0.5)
        refs[f"wing_ref_hinge_rod_{sfx}"] = (cl.ref_tube(m(p0), m(p1), HINGE_ROD), f"보조익 힌지봉 Ø{HINGE_ROD} 카본 L{p1.Y - p0.Y:.0f}")
        pin = ainfo["pin"]
        refs[f"wing_ref_ail_pin_{sfx}"] = (cl.ref_tube((pin[0], side * (pin[1] - PIN_L / 2), pin[2]), (pin[0], side * (pin[1] + PIN_L / 2), pin[2]), PIN_D),
                                           f"보조익 연결 핀 Ø{PIN_D}×{PIN_L} 카본")
    info = {"centre": cinfo, "panel": pinfo, "aileron": ainfo, "time_s": round(time.time() - t0, 1)}
    return parts, refs, info


def build(g=None) -> dict:
    parts, _, _ = build_full(g, log=lambda *a: None)
    return {k: v["part"] for k, v in parts.items()}


# ------------------------------------------------------------------ 그림
def render(parts: dict, refs: dict, out_dir: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    import numpy as np
    out_dir.mkdir(parents=True, exist_ok=True)
    col = {"LW": "#f2d58a", "PLA": "#4f9bd9", "ref": "#444444"}
    mesh = {}
    for k, v in parts.items():
        vs, ts = v["part"].tessellate(0.4, 0.4)
        mesh[k] = (np.array([[p.X, p.Y, p.Z] for p in vs]), np.array(ts), col.get(v["material"], "#cccccc"))
    for k, (s, _) in refs.items():
        vs, ts = s.tessellate(0.4, 0.4)
        mesh[k] = (np.array([[p.X, p.Y, p.Z] for p in vs]), np.array(ts), col["ref"])
    light = np.array([0.3, -0.5, 0.8]) / np.linalg.norm([0.3, -0.5, 0.8])
    plt.rcParams["font.family"] = ["Malgun Gothic", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    keys = list(mesh)

    def expl(k):
        e = np.zeros(3)
        if k.startswith("wing_C"):
            e[1] = {"wing_C1": -25, "wing_C2": 0, "wing_C3": 25}[k]
        elif k.startswith("wing_O"):
            s = 1 if k[6] == "R" else -1
            e[1] = s * (50 + 25 * int(k[-1]))
        elif k.startswith("ail_"):
            s = 1 if k[4] == "R" else -1
            e[1] = s * (75 + 25 * int(k[-1]))
            e[0] = 30
        elif k.startswith("servo_"):
            e[1] = 100 if k.endswith("R") else -100
        elif k.startswith("wing_ref"):
            if k.endswith("_R"):
                e[1] = 50
            elif k.endswith("_L"):
                e[1] = -50
        return e

    def draw3d(ax, kk, elev, azim, title, off=None):
        allp = []
        for k in kk:
            V, T, c = mesh[k]
            if len(T) == 0:
                continue
            tri = V[T] + (off(k) if off else 0)
            nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            nl = np.linalg.norm(nrm, axis=1)
            nl[nl == 0] = 1
            sh = 0.45 + 0.55 * np.abs((nrm / nl[:, None]) @ light)
            base = np.array(matplotlib.colors.to_rgb(c))
            from mpl_toolkits.mplot3d.art3d import Poly3DCollection
            ax.add_collection3d(Poly3DCollection(tri, facecolors=np.clip(base[None, :] * sh[:, None], 0, 1), edgecolors="none"))
            allp.append(tri.reshape(-1, 3))
        P = np.vstack(allp)
        lo, hi = P.min(0), P.max(0)
        ctr, r = (lo + hi) / 2, (hi - lo).max() / 2
        ax.set_xlim(ctr[0] - r, ctr[0] + r)
        ax.set_ylim(ctr[1] - r, ctr[1] + r)
        ax.set_zlim(ctr[2] - r, ctr[2] + r)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=elev, azim=azim)
        ax.set_title(title, fontsize=10)

    # 평면도 + 정면도
    fig, axs = plt.subplots(2, 1, figsize=(18, 10), gridspec_kw={"height_ratios": [2.2, 1]})
    order = sorted(keys, key=lambda k: (k.startswith("wing_ref"), k))
    for ax, (i, j, ttl) in zip(axs, [(1, 0, "평면도 (위에서, 조각 띄움) — 노랑 LW-PLA · 파랑 PLA · 검정 카본 참조"),
                                     (1, 2, "정면도 (z 3배) — 상반각 2°")]):
        for k in order:
            V, T, c = mesh[k]
            if len(T) == 0:
                continue
            e = expl(k) * np.array([1.0, 1.0, 0.0])
            Q = (V + e)[T][:, :, [i, j]]
            if j == 2:
                Q = Q * np.array([1.0, 3.0])
            ax.add_collection(PolyCollection(Q, facecolors=c, edgecolors="none", alpha=0.85 if not k.startswith("wing_ref") else 1.0))
            if j == 0 and not k.startswith("wing_ref"):
                ctr = (V + e).mean(0)
                ax.text(ctr[1], ctr[0] + (60 if k.startswith("ail") else (-150 if k.startswith("servo") else 0)),
                        k.replace("wing_", ""), fontsize=7, ha="center", va="center")
        ax.autoscale()
        ax.set_aspect("equal")
        ax.grid(alpha=0.3)
        ax.set_title(ttl, fontsize=10)
        ax.set_xlabel("y (mm)")
        ax.set_ylabel("x (mm)" if j == 0 else "z ×3")
    axs[0].invert_yaxis()
    fig.tight_layout()
    fig.savefig(out_dir / "wing_overview.png", dpi=100)
    plt.close(fig)

    # 3D 상세 (아래에서)
    fig = plt.figure(figsize=(18, 8))
    ax = fig.add_subplot(121, projection="3d")
    kk = [k for k in keys if k in ("wing_C3", "wing_OR1", "wing_OR2", "ail_R1", "ail_R2", "servo_cover_R",
                                   "wing_ref_outer_spar_R", "wing_ref_hinge_rod_R")]
    draw3d(ax, kk, -40, -60, "오른쪽 C3·OR1·OR2 아래에서 (조각 이음 포켓, 서보 베이, 힌지)",
           lambda k: np.array([0, 0, -30.0]) if k.startswith("servo") else (np.array([25.0, 0, 0]) if k.startswith("ail") else
                                                                           np.array([0, {"wing_C3": -30, "wing_OR1": 0, "wing_OR2": 30}.get(k, 0), 0.0])))
    ax = fig.add_subplot(122, projection="3d")
    kk = [k for k in keys if k in ("wing_C2", "wing_C3", "wing_ref_centre_spar")]
    draw3d(ax, kk, 35, -55, "중앙날개 C2·C3 (위에서: 날개 고정볼트 머리 자리, 노드블록 홈)",
           lambda k: np.array([0, 40.0 if k == "wing_C3" else 0, 0]))
    fig.tight_layout()
    fig.savefig(out_dir / "wing_detail.png", dpi=100)
    plt.close(fig)

    # 실제 단면 (y 평면) — 속 빈 구조 확인
    fig, axs = plt.subplots(2, 3, figsize=(20, 9))
    cases = [(39.0, ["wing_C2"], "y=39 C2 (날개 고정볼트 기둥·머리 자리)"),
             (120.0, ["wing_C3"], "y=120 C3 (조각 이음 포켓 2)"),
             (300.0, ["wing_C3"], "y=300 C3 (노드블록 홈, 앞·뒤 혼)"),
             (350.0, ["wing_OR1"], "y=350 OR1 (뿌리 포켓 2, 힌지 베어링)"),
             (598.5, ["wing_OR2", "ail_R1", "ail_R2", "servo_cover_R"], "y=598.5 OR2 (서보 베이 + 덮개, 보조익)"),
             (613.0, ["wing_OR2", "ail_R2"], "y=613 (보조익 혼)")]
    for ax, (y, ks, ttl) in zip(axs.flat, cases):
        for k in ks:
            s = parts[k]["part"]
            sec = s.intersect(Solid.make_box(2000, 0.01, 2000, Plane((-500, y, -1000))))
            if sec is None:
                continue
            for f in sec.faces():
                if abs(f.normal_at().Y) < 0.9:
                    continue
                pts = []
                for wv in [f.outer_wire()] + list(f.inner_wires()):
                    q = [wv.position_at(i / 300) for i in range(301)]
                    pts.append(np.array([[p.X, p.Z] for p in q]))
                from matplotlib.patches import PathPatch
                from matplotlib.path import Path as MPath
                verts, codes = [], []
                for a in pts:
                    verts += a.tolist()
                    codes += [MPath.MOVETO] + [MPath.LINETO] * (len(a) - 2) + [MPath.CLOSEPOLY]
                c = "#d9a400" if parts[k]["material"] == "LW" else col["PLA"]
                ax.add_patch(PathPatch(MPath(verts, codes), facecolor=c, edgecolor="#5a4300", lw=0.4))
        ax.autoscale()
        ax.set_aspect("equal")
        ax.set_title(ttl, fontsize=10)
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_dir / "wing_sections.png", dpi=100)
    plt.close(fig)


# ------------------------------------------------------------------ main
OLD_NAMES = ["ail_R3", "ail_L3", "servo_frame_R", "servo_frame_L", "wing_bolt_hp_FR", "wing_bolt_hp_FL", "wing_bolt_hp_RR", "wing_bolt_hp_RL",
             "wing_ref_torque_rod_R", "wing_ref_torque_rod_L"]


def cleanup_old():
    for nm in OLD_NAMES:
        cl.remove_from_manifest(nm)
        for p in (cl.STL_DIR / f"{nm}.stl", cl.STEP_DIR / f"{nm}.step", cl.REF_DIR / f"{nm}.step"):
            if p.exists():
                p.unlink()


def main():
    g = geom.load()
    parts, refs, info = build_full(g)
    print(f"만들기 {info['time_s']} s, 파트 {len(parts)}, 참조 {len(refs)}")
    cleanup_old()
    ok_all = True
    rows = []
    for name, v in parts.items():
        s = v["part"]
        valid = bool(s.is_valid and len(s.solids()) == 1 and s.volume > 0)
        o, rz = v["orientation"], v["rz"]
        if rz is None:
            rz, slack = best_rz(s, o)
        e = cl.export_part(s, name, v["material"], orientation=o, rz=rz, construction=v["construction"],
                           wall=T_SKIN, hw=v["hw"], meta=dict(v["meta"], deviations=DEVIATIONS))
        ins_ok = True
        for it in v["hw"].items:
            if it["kind"] == "insert":
                ins_ok &= cl.insert_wall_ok(s, it["pos"], it["dir"])
        fit240 = all(d <= 240 + 1e-6 for d in e["bbox_print"])
        ok = bool(valid and e["fits_bed"] and fit240 and ins_ok)
        ok_all &= ok
        rows.append((name, v["material"], v["construction"], e["bbox_print"], e["est_mass_g"], e["hardware"], ok, ins_ok))
        print(f"  {'OK ' if ok else 'BAD'} {name:16s} {v['material']:4s} {v['construction']:5s} print {e['bbox_print']} rz={e['rz']} "
              f"{e['est_mass_g']} g valid={valid} {e['hardware']}{'' if ins_ok else ' [인서트 벽 부족]'}")
    for name, (s, what) in refs.items():
        cl.export_ref(s, name, what)
    render(parts, refs, cl.OUT_DIR / "img")
    tot = {}
    for r in rows:
        tot[r[1]] = tot.get(r[1], 0) + r[4]
    print("질량 추정 (g):", {k: round(v, 1) for k, v in tot.items()}, "합", round(sum(tot.values()), 1))
    (cl.OUT_DIR / "wing_report.json").write_text(json.dumps({"rows": rows, "info": info, "deviations": DEVIATIONS,
                                                             "interfaces": interfaces(g, info)},
                                                            ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(interfaces(g, info), ensure_ascii=False, default=str))
    print("결과:", "모두 통과" if ok_all else "실패 있음")
    return ok_all


def interfaces(g, info):
    return {
        "saddle_bolts": {"pos": info["centre"]["saddle"], "screw": "M3x20", "head_seat_above_wing_lower": SAD_SEAT,
                         "fuselage_needs": "M3 인서트 (508, ±39), (645, ±39), 볼트 축 수직; 날개 아랫면 SD7062 그대로 (패드 없음)"},
        "node_block_outer_face": {"y": g.K.node.yOut, "inserts": info["panel"]["root_bolts"], "dir": [0, -1, 0], "screw": "M3x10",
                                  "panel_root_y": Y_ROOT},
        "centre_wraps_node_block": {"notch_x": [g.K.node.xB0 - NOTCH_CLR, g.K.node.xB1 + NOTCH_CLR], "notch_y": [g.K.node.yIn - NOTCH_CLR, g.K.node.yOut]},
        "cuts": {"C": CUTS_C, "O": CUTS_O, "A": CUT_A},
        "hinge": info["panel"]["hinge"],
    }


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
