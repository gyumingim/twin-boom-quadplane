"""parts_tail.py — rev3.8 GV293식 ∩ 꼬리 출력 파트 (build123d 0.11)

rev3.8 (꼬리 담당 2026-10-11, CR-T1 — DECISIONS 2026-10-11, 계획서 design/cad/REV3_8_PLAN.md A-5·A-6, 개념 design/cad/concepts/gv293_tail v2):
  * 모양 = 개념 tailgen 의 **경로 기반 단면 로프트**. 경로 (y-z, 오른쪽) = 핀 중심선 (붐 (yb, z_B) 에서 안쪽으로 cant 15° 기욺)
    → 굽힘 원호 (중심 C, 반경 Rbend, 접점 T1·T2, 75°) → 수평판 z_m. 단면은 경로에 수직 (x 방향은 그대로).
    x_LE(z) = X0 + tan(swLE)·(z − z_r), x_TE(z) = X0 + c_fr + tan(swTE)·(z − z_r)  (z = 경로 높이) — iface_tail.fin_le_x / fin_te_x 와 같은 식.
    곧은 핀 로프트 + 굽힘 로프트 (11 단면) + 토막 압출 + 포드 로프트를 따로 만들고 합침 (한 번에 로프트하면 B-스플라인이 튐, 개념 v2).
  * 핀 뿌리 = 가로 필렛 대신 두께 늘림 FLARE 4 (개념), 등지느러미 필렛 r 50 (iface dims). 포드 뒤꿈치는 기운 핀 뿌리 밑으로 옮겨 감 (heel shift).
  * 속 = rev3.2~3.7 규칙 그대로: 외피 0.45 (공동 = 같은 단면을 안으로 줄인 로프트), 핀 스파 웹·소켓 보스 (기운 선 따라), 핀 리브 (핀 축에 수직),
    굽힘·토막 x 리브 (간격 8), 포드 링 리브 3 + 윗부분 x 리브, 방향타 힌지면 벽, 수평판 = 자이로이드 3 % + modifier 100 %.
  * 승강타 가운데 2분할 (서보 2 · 봉 2, 키 없음, 가운데 틈 1.0), |y| 215 에서 안·바깥 조각 (토크 키, rev3.7 코드 그대로).
    봉 구멍은 |y| 2.0 에서 막힘 (안 조각 가운데 끝 벽 1.5) → 두 반쪽이 묶이지 않음 (개념 검토 A3).
  * 방향타 = 시위 일정 rudC (힌지 = TE 와 평행), 힌지봉 Ø2 는 기운 힌지선 + 3.6 → 굽힘 윗면으로 나감 → 마개 tail_rod_cap2.
  * 핀 스파 Ø10 = 기운 30 % 시위 선, 굽힘 윗면 출구 → 마개 tail_rod_cap. 마개는 겉면 법선 방향 M3×8 1개 + 인서트 (두 출구가 약 60 mm 떨어져 2종).
  * 서보선 통로 Ø6 (Q13): 승강타 서보 칸 → 수평판 R 속 → 토막 → 굽힘 → 핀 (스파 뒤) → 방향타 서보 뒤 → 포드 → 붐 끝. wire_path_pts 참고.
    (iface_tail.wire_path 의 점은 수평판 봉·이음 혀와 겹쳐 쓰지 않음 — 보고서 '통합 담당 요청')

    python parts_tail.py              # 만들고 검사하고 $CAD_OUT (기본 design/cad/out — 모듈 담당은 scratch 로 돌릴 것) 로 내보냄
    from parts_tail import build; P = build(geom.load())

파트 21 (iface_split.tail_piece_names_rev38, 오른쪽 R 을 만들고 XZ 거울로 L):
  tail_fin_R/L            핀 + 굽힘 + 포드 + 판 토막 (굽힘 끝 → y_joint 270). 셸. 출력 Z 세움 + 베드 평면 회전 (rz).
  tail_stab_C/R/L         수평판 −100..100 / 100..270. 자이로이드 3 % + modifier. 이음 = 반겹침 혀 + M3×8 아랫면 (혀는 안쪽 조각).
  tail_elev_in_R/L        승강타 0.5..214.85 (혼, 서보 반쪽 1), tail_elev_out_R/L 215.15..283.8 (안쪽 끝 키 날). 단일벽.
  tail_rudder_R/L         방향타 (안쪽 면 노출 혼 주머니). 단일벽.
  tail_boom_plug_R/L      붐 속 플러그 (인서트 보스 2). tail_servo_cover_ER/EL (승강타), _R/_L (방향타). tail_rod_cap_R/L (스파), tail_rod_cap2_R/L (방향타 봉).
나사: M3×8 (수평판 이음 8, 서보 덮개 8, 마개 4, 혼 4 — 혼 나사는 조종면 HwLog), M3×12 (포드 ↔ 붐 4). 모두 겉면에서 곧게, 머리 Ø6×3.2 카운터보어.
좌표: x 코 끝 0 → 뒤 +, y 오른쪽 +, z 위 +, mm. 치수 = iface_tail.dims(g) (geom_2050.json). 숫자 복사 없음.
옛 rev3.7a 코드: git e1908bc 의 parts_tail.py (z 단면 로프트 + 굽힘 sweep).
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np
from build123d import Axis, Compound, Edge, Face, Plane, Pos, Rot, Solid, Vector, Vertex, Wire

CAD_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(CAD_DIR))
import cadlib as C  # noqa: E402
import geom  # noqa: E402
import iface_ctrl as CT  # noqa: E402
import iface_split as SP  # noqa: E402
import iface_tail as IT  # noqa: E402

# ------------------------------------------------------------------ 꼬리 담당 상수 (모양·치수는 iface/geom)
SKIN = 0.45            # 외피 1줄 (cadlib.LIGHT_RULES tail_surface)
POD_SKIN = 0.45        # 포드 겉 1줄 + 링 리브
RIB_T = 1.2            # 포드 링 리브 (붐 잡음) — 3개, 붐 구멍 위는 티어드롭
SLEEVE = 0.9           # 힌지봉·소켓 슬리브 벽 2줄
WEB = 0.9              # 봉 웹 2줄
RIB = 0.45             # 리브 1줄
RIB_PITCH = 8.0        # 닫힌 공동 천장 받침 리브 간격 → 천장 오버행 ≤ 4 mm (C10)
STAB_RIBS = {"C": (-80.0, -20.0, 20.0, 80.0), "R": (170.0, 220.0, 262.0)}   # 수평판 봉 둘레 띠 |y| (서보·혀·홈 피함)
FIN_RIBS_Z = (94.0, 150.0, 195.0)    # 핀 리브 (경로 높이 z, 핀 축에 수직 — 서보 칸 아래·위, 너클 사이)
RUD_KNUCKLE_Z = (125.0, 170.0, 212.0)  # 방향타 너클 (경로 높이 z)
CAP_T = 2.0            # 봉 마개 두께 (겉면 법선 방향), 나사 자리만 LOBE_D
CAP_MARGIN = 3.0       # 마개 = 봉 구멍 + 3 (출구 타원 둘레)
CAP_LOBE_R = 4.5       # 마개 나사 자리 반경
SPAR_CAP_SCREW_DX = -10.0   # 스파 마개 나사 = 출구에서 x −10 (앞쪽이 두꺼움, 서보선 통로 피함)
RUD_CAP_SCREW_DX = -16.0    # 방향타 봉 마개 나사 = 출구에서 x −16 (봉 출구 쪽 두께 9.4 < 나사·인서트 11.25 → 두꺼운 앞으로)
JGAP = 0.3             # 승강타 조각 사이 틈 (같이 움직이는 조각, |y| 215)
ECGAP = 1.0            # rev3.8: 승강타 가운데 R/L 틈 (따로 움직임, 0.5 씩)
KEY_T, KEY_W, KEY_CLR, KEY_DEPTH = 1.8, 9.0, 0.15, 6.5   # 승강타 안·바깥 조각 토크 키 (rev3.7 그대로)
KEY_L = KEY_DEPTH - 0.5 + JGAP
BAND = 3.0             # 힌지 띠: 봉 구멍 둘레 반경 3 mm modifier 100 %
END_WALL = 0.6         # 분할면 끝 벽
TE_T = IT.TQ_TE        # 출력 TE 두께 0.8
BEND_TE_KEEP = 15.0    # 굽힘·핀 공동 뒤끝 = TE − 15
HEEL_TE_W = 0.5        # 뒤꿈치 끝 반폭
N_SEC = 120            # 포드 단면 점 수 (공동)
N_PTS = 46             # 익형 단면 점 수 (개념 tailgen — 굽힘 끝 단면과 토막 단면이 같은 점이어야 깨끗이 합쳐짐)
LT = 11.0              # 수평판 이음 혀 길이 (y)
FW = 12.0              # 혀 폭 (x)
SEAT = 1.2             # 카운터보어 바닥 → 혀 윗면. M3×8 물림 = 8 − 1.2 − 0.15 = 6.65
CLR = 0.15             # 혀 ↔ 홈 틈
HGAP, EGAP = CT.HINGE_GAP, CT.END_GAP
NOSE_H = 2.0           # 조종면 앞 경사 시작 반높이 (45° 경사)
ROD_OFF = 3.0          # 힌지봉 축 = 조종면 앞면 + 3.0
KN_W = 6.0             # 너클 폭
KN_CLR = 1.0           # 너클 ↔ 조종면 홈 틈
BOSS_R = C.INSERT_BOSS_D / 2 + 0.1
PLUG_FLAT = 0.8
PLUG_BOSS_L = 10.0
SPINE_T, SPINE_H = 1.2, 8.0
SV_CLR = CT.SERVO_CLEAR
SV_CLR_T = 0.15
COV_MIN = 1.2
LOBE_D = C.CBORE_DEPTH + SEAT   # 덮개·마개 나사 자리 두께 4.4
# rev3.8 개념 v2 (TN 7-5): 핀 로프트 시작 = 포드 속 z_r + 1 (b 2050: 68), 뒤꿈치 끝 바닥도 z_r + 1 (개념 z_hc 68), 뿌리 두께 늘림 4
FIN_Z0_ABOVE_ROOT = 1.0
HEEL_Z_ABOVE_ROOT = 1.0
FLARE, FLARE_FADE = 4.0, 14.0
SLOPE_MARGIN = 0.26    # 뿌리 두께 늘림 구간 공동 줄임 배수 여유 (메시·로프트 처짐, rev3.3 POD_CAV_MARGIN 과 같은 뜻)
# 서보선 통로 (Q13): 수평판 시위 비율 · 시위면 위 높이 / 핀 아래쪽 시위 비율 (방향타 서보 뒤)
WIRE_D = IT.WIRE_D
WIRE_U_STAB = 0.385    # 수평판·토막·굽힘·핀 위쪽: 봉 구멍 (0.30) 뒤 · 이음 혀 2 (0.47) 앞
WIRE_U_FIN = 0.57      # 핀 아래쪽: 방향타 서보 칸 뒤 · 힌지면 벽 앞
WIRE_W = 1.5           # 시위면 (경로) 법선 쪽 + 1.5 (수평판에서 위, 푸시로드 홈과 틈)
WIRE_Z_SWITCH = (200.0, 160.0)   # 핀에서 U_STAB → U_FIN 으로 옮겨 가는 경로 높이 구간

STAB_GYROID = True
SURF_PROFILE = {"walls": 1, "top": 5, "bottom": 3, "infill": 0.03, "pattern": "gyroid",
                "note": "꼬리 수평판 (rev3.3): 꽉 찬 외형 + 벽 1줄 0.45 + 자이로이드 3 %, 세워 출력 (끝면 = 위/아래 꽉 찬 층). 이음·인서트·서보 자리·너클·봉 띠 = modifier 100 %"}
ROD_COLLAR_T, ROD_COLLAR_L = 2.0, 3.0
STAB_ROD_WEB_W = 1.0

BIG = 400.0
DEBUG = bool(os.environ.get("TAIL_DEBUG"))


# ------------------------------------------------------------------ 기본 도형
def box(x0, x1, y0, y1, z0, z1) -> Solid:
    return Solid.make_box(x1 - x0, y1 - y0, z1 - z0, Plane((x0, y0, z0)))


def cyl(p0, p1, d) -> Solid:
    p0, p1 = Vector(*p0), Vector(*p1)
    v = p1 - p0
    return Solid.make_cylinder(d / 2, v.length, Plane(origin=p0, z_dir=v.normalized()))


def one(s):
    """불리언 결과 → 가장 큰 Solid"""
    if isinstance(s, Solid):
        return s
    sols = s.solids()
    if not sols:
        raise RuntimeError("빈 솔리드")
    return max(sols, key=lambda q: q.volume)


def cut(a, tools):
    tools = [t for t in tools if t is not None]
    if not tools:
        return a
    return one(a.cut(*tools))


def cut_fuzzy(a, tools, fuzzy=1e-3):
    """OCC Cut + 퍼지 값 (mm) — 거의 나란한 공동 면 (rev3.2)"""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.TopTools import TopTools_ListOfShape
    from OCP.TopAbs import TopAbs_COMPOUND
    from OCP.TopoDS import TopoDS
    la, lt = TopTools_ListOfShape(), TopTools_ListOfShape()
    la.Append(a.wrapped)
    for t in tools:
        if t is not None:
            lt.Append(t.wrapped)
    op = BRepAlgoAPI_Cut()
    op.SetArguments(la)
    op.SetTools(lt)
    op.SetFuzzyValue(fuzzy)
    op.SetRunParallel(True)
    op.Build()
    if not op.IsDone():
        raise RuntimeError("cut_fuzzy 실패")
    r = op.Shape()
    r = Compound(TopoDS.Compound_s(r)) if r.ShapeType() == TopAbs_COMPOUND else Solid(TopoDS.Solid_s(r))
    return one(r)


def cut_keep_all(a, tools):
    """공동(cavity) 용: 잘린 뒤 여러 조각이면 모두 남김 (Compound)"""
    tools = [t for t in tools if t is not None]
    r = a.cut(*tools) if tools else a
    sols = r.solids()
    return sols[0] if len(sols) == 1 else Compound(children=list(sols))


def fuse(a, tools):
    tools = [t for t in tools if t is not None]
    if not tools:
        return a
    return one(a.fuse(*tools).clean())


def naca_unit(u):
    u = np.clip(u, 0, 1)
    return 5 * (0.2969 * np.sqrt(u) - 0.1260 * u - 0.3516 * u ** 2 + 0.2843 * u ** 3 - 0.1036 * u ** 4)


def smooth01(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def poly_of(pts):
    from shapely.geometry import Polygon
    P = Polygon(pts)
    if not P.is_valid:
        P = P.buffer(0)
    if P.geom_type != "Polygon":
        P = max(P.geoms, key=lambda q: q.area)
    return P


def spline_wire(pts3):
    par = list(np.linspace(0, 1, len(pts3) + 1))
    return Wire([Edge.make_spline([Vector(*p) for p in pts3], periodic=True, parameters=par)])


def poly_face(pts3):
    """다각형 면 — 자르는 도구·실제 평면 모양만"""
    return Face(Wire.make_polygon([Vector(*p) for p in pts3], close=True))


CORNER_DEG = 30.0


def smooth_wire(P, to3d, corner_deg=CORNER_DEG):
    """shapely 다각형 → 매끈한 wire (모서리 = 직선/스플라인 구간 경계). to3d(u, v) → (x, y, z). (rev3.2)"""
    from shapely.geometry.polygon import orient
    E = np.asarray(orient(P, 1.0).exterior.coords)[:-1]
    keep = np.r_[True, np.linalg.norm(np.diff(E, axis=0), axis=1) > 1e-4]
    E = E[keep]
    n = len(E)
    d0 = E - np.roll(E, 1, axis=0)
    d1 = np.roll(E, -1, axis=0) - E
    ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", d0, d1) /
                                       (np.linalg.norm(d0, axis=1) * np.linalg.norm(d1, axis=1) + 1e-12), -1, 1)))
    cs = np.flatnonzero(ang > corner_deg)
    V = [Vector(*to3d(float(u), float(v))) for u, v in E]
    if len(cs) == 0:
        return spline_wire([tuple(v) for v in V])
    edges = []
    for a, b in zip(cs, np.r_[cs[1:], cs[0] + n]):
        run = [V[i % n] for i in range(a, b + 1)]
        if len(run) == 2:
            edges.append(Edge.make_line(run[0], run[1]))
        elif len(run) == 3 and abs((run[1] - run[0]).normalized().dot((run[2] - run[1]).normalized()) - 1) < 1e-6:
            edges.append(Edge.make_line(run[0], run[2]))
        else:
            edges.append(Edge.make_spline(run))
    return Wire(edges)


def smooth_face(P, to3d, corner_deg=CORNER_DEG) -> Face:
    return Face(smooth_wire(P, to3d, corner_deg))


def biggest(P):
    return P if P.geom_type == "Polygon" else max(P.geoms, key=lambda q: q.area)


def mirror_y(s):
    return s.mirror(Plane.XZ)


_MIRROR_NAMES = (("tail_stab_R", "tail_stab_L"), ("cover_ER", "cover_EL"), ("lapR", "lapL"), ("_R", "_L"), ("-R", "-L"))


def mirror_name(s):
    """오른쪽 이름 → 왼쪽 이름 (부품·나사 id·label 모두)"""
    if not isinstance(s, str):
        return s
    for a, b in _MIRROR_NAMES:
        s = s.replace(a, b)
    return s


def mirror_hw(hw: C.HwLog) -> C.HwLog:
    m = C.HwLog()
    for it in hw.items:
        d = dict(it)
        d["pos"] = [it["pos"][0], -it["pos"][1], it["pos"][2]]
        d["dir"] = [it["dir"][0], -it["dir"][1], it["dir"][2]]
        for k in ("id", "label"):
            if d.get(k):
                d[k] = mirror_name(d[k])
        m.items.append(d)
    return m


def polyline_tube(pts, d) -> Solid:
    """점열 → 지름 d 관. 마디는 원통을 서로 d/2 씩 더 늘려 겹침 (구를 쓰면 원통과 접하는 면이 생겨 뒤 불리언이 불안정)"""
    parts = []
    n = len(pts)
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        a, b = np.array(a, float), np.array(b, float)
        L = float(np.linalg.norm(b - a))
        if L < 1e-6:
            continue
        v = (b - a) / L
        a2 = a - v * (d / 2 if i > 0 else 0.0)
        b2 = b + v * (d / 2 if i + 2 < n else 0.0)
        parts.append(cyl(tuple(a2), tuple(b2), d))
    return fuse(parts[0], parts[1:])


# ------------------------------------------------------------------ 꼬리 기하 (개념 tailgen.TP 식, 값 = iface_tail.dims)
class TG:
    """경로 기반 꼬리 기하 (오른쪽). s = 경로 길이 (핀 로프트 시작 0 → 굽힘 끝 s2 → 수평판), w = 경로 법선 (핀: 바깥쪽 +, 수평판: 위 +)"""

    def __init__(self, g):
        assert IT.is_gv293(g), "rev3.8 parts_tail 은 GV293식 geom (computeDesign tail.cant) 이 필요"
        d = IT.dims(g)
        self.g, self.d = g, d
        self.yb, self.zB, self.rB = float(g.wing.yb), float(g.boom.z), float(g.boom.OD) / 2
        self.boomID = float(g.boom.ID)
        self.a = math.radians(d["cant"])
        self.ca, self.sa = math.cos(self.a), math.sin(self.a)
        self.kL = math.tan(math.radians(d["swLE"]))
        self.kT = math.tan(math.radians(d["swTE"]))
        self.X0, self.ch = d["X0"], d["ch"]
        self.t, self.zm, self.z_r = d["t"], d["z_chord"], d["z_root"]
        # 뿌리 시위·수평판 LE 는 식으로 (geom 은 0.1 반올림 → 굽힘 끝 단면과 토막 단면이 0.01~0.05 mm 어긋나 합칠 때 조각 면이 생김)
        self.cfr = self.ch + (self.zm - self.z_r) * (self.kL - self.kT)
        self.xs = self.X0 + self.kL * (self.zm - self.z_r)
        assert abs(self.cfr - d["cfr"]) < 0.1 and abs(self.xs - d["xs"]) < 0.1, "핀 뿌리 시위·수평판 LE ≠ geom"
        self.tc = IT.TQ_T
        self.Rb = d["Rbend"]
        # 굽힘 (식으로 다시 계산 — geom 은 0.1 로 반올림, 개념 tailgen.derive 와 같음)
        self.yI = self.yb - (self.zm - self.zB) * math.tan(self.a)
        self.th = math.pi / 2 - self.a
        Lt = self.Rb * math.tan(self.th / 2)
        self.T1 = (self.yI + Lt * self.sa, self.zm - Lt * self.ca)
        self.T2 = (self.yI - Lt, self.zm)
        self.Cb = (self.yI - Lt, self.zm - self.Rb)
        for k, v in (("T1", self.T1), ("T2", self.T2), ("C", self.Cb)):
            assert math.dist(v, d[k]) < 0.15, f"굽힘 {k} {v} ≠ geom {d[k]}"
        self.te = self.X0 + self.cfr                        # 뿌리 TE (z_r) = X0 + c_fr (geom xFinTE 와 ≤ 0.1)
        self.Dp = d["pod_D"]
        self.rp = self.Dp / 2
        self.z_pt = d["pod_top"]
        self.heel = d["heel_R"]
        self.x_h0 = self.te - self.heel
        self.z_hc = self.z_r + HEEL_Z_ABOVE_ROOT
        self.x_tube = d["tube_end_x"]
        self.x_p0 = d["pod_x0"]
        self.r_le, self.xc = d["dorsal_r"], d["dorsal_x"]
        self.zc = self.z_pt + self.r_le
        self.z_tan = self.zc - self.r_le * self.kL / math.hypot(1, self.kL)
        self.z_f0 = self.z_r + FIN_Z0_ABOVE_ROOT
        self.P0 = (self.fin_y(self.z_f0), self.z_f0)
        self.s1 = (self.T1[1] - self.z_f0) / self.ca
        self.s2 = self.s1 + self.Rb * self.th
        self.y_joint = d["stab_joint_y"]
        self.cuts = d["stab_cuts"]
        self.xe = d["elev_hinge_x"]
        self.elevC, self.rudC = d["elev_chord"], d["rud_chord"]
        self.y_elev = d["elev_half_span"]
        self.z_r0, self.z_r1 = d["rud_z"]
        self.rod_s = d["stab_rod"]
        self.rod_f = d["fin_rod"]
        self.x_er = self.xe + HGAP / 2 + ROD_OFF
        self.d_er = CT.HINGE_ROD_D["elevator"]
        self.d_rr = CT.HINGE_ROD_D["rudder"]
        self.disk_edge = d["rear_disk_edge"]
        self.y_ec = ECGAP / 2
        assert abs(self.x_le(self.zm) - self.xs) < 0.2 and abs(self.x_te(self.zm) - (self.xs + self.ch)) < 0.3, "경로 LE/TE ≠ 수평판"
        assert abs(self.rod_s["x"] - (self.xs + 0.30 * self.ch)) < 0.2

    # --- 기운 핀 선
    def fin_y(self, z):
        return self.yb - (z - self.zB) * math.tan(self.a)

    def x_le(self, zp):
        return self.X0 + self.kL * (zp - self.z_r)

    def x_te(self, zp):
        return self.X0 + self.cfr + self.kT * (zp - self.z_r)

    def x_hr(self, zp):
        """방향타 힌지선 x (시위 rudC 일정, TE 와 평행)"""
        return self.x_te(zp) - self.rudC

    def x_rr(self, zp):
        return self.x_hr(zp) + HGAP / 2 + ROD_OFF

    def x_sp(self, zp):
        return self.x_le(zp) + 0.30 * (self.x_te(zp) - self.x_le(zp))

    def axis_pt(self, fx, z):
        """핀 중심면 (w = 0) 위 기운 직선 위의 점 (x = fx(z), y = fin_y(z), z) — 굽힘 위로도 곧게 이어짐"""
        return (float(fx(z)), self.fin_y(z), float(z))

    # --- 경로
    def path(self, s):
        a = self.a
        if s <= self.s1:
            p = (self.P0[0] - s * math.sin(a), self.P0[1] + s * math.cos(a))
            t = (-math.sin(a), math.cos(a))
        elif s <= self.s2:
            psi = a + (s - self.s1) / self.Rb
            p = (self.Cb[0] + self.Rb * math.cos(psi), self.Cb[1] + self.Rb * math.sin(psi))
            t = (-math.sin(psi), math.cos(psi))
        else:
            p = (self.T2[0] - (s - self.s2), self.zm)
            t = (-1.0, 0.0)
        n = (t[1], -t[0])
        return p, t, n

    def zp(self, s):
        return self.path(s)[0][1]

    def s_of_z(self, z):
        return (z - self.z_f0) / self.ca

    def s_of_y(self, y):
        return self.s2 + (self.T2[0] - y)

    def fpt(self, x, s, w):
        (py, pz), _, (ny, nz) = self.path(s)
        return (float(x), py + w * ny, pz + w * nz)

    def frame_sw(self, y, z):
        """곧은 핀 구간: (y, z) → (s, w)"""
        dy, dz = y - self.P0[0], z - self.P0[1]
        return dy * (-self.sa) + dz * self.ca, dy * self.ca + dz * self.sa

    def le_eff(self, zp):
        xl = self.x_le(zp)
        if zp > self.z_tan:
            return xl
        r = self.r_le
        if zp < self.z_pt:
            return min(xl, self.xc)
        dz = zp - self.zc
        return min(xl, self.xc + math.sqrt(max(r * r - dz * dz, 0)))

    def flare_at(self, zp):
        F = FLARE
        if zp < self.z_pt:
            return F * float(smooth01((zp - self.z_f0) / max(self.z_pt - self.z_f0, 1e-6)))
        return F * (1 - float(smooth01((zp - self.z_pt) / FLARE_FADE)))

    def sec_half(self, s, x):
        """단면 반두께 at (s, x) (곧은 핀은 두께 늘림 포함)"""
        zp = self.zp(s)
        xl, xt = self.x_le(zp), self.x_te(zp)
        cf = xt - xl
        T = self.tc * cf
        le = self.le_eff(zp)
        xm = xl + 0.3 * cf
        x = np.asarray(x, float)
        u = np.where(x >= xm, np.clip((x - xl) / cf, 0, 1), 0.3 * np.clip((x - le) / max(xm - le, 1e-6), 0, 1))
        h = T * naca_unit(u) + 0.5 * TE_T * np.clip((x - xl) / cf, 0, 1)
        if s <= self.s1:
            uu = np.clip((x - le) / (xt - le), 0, 1)
            h = h + self.flare_at(zp) * (1 - (2 * uu - 1) ** 4) * (h > 0)
        return np.where((x >= le) & (x <= xt), h, 0.0)

    def sec2d(self, s, n=N_PTS):
        """단면 (x, w) 닫힌 점: 윗면(+w) TE → LE → 아랫면 TE (개념 tailgen.sec2d)"""
        zp = self.zp(s)
        xl, xt = self.x_le(zp), self.x_te(zp)
        le = self.le_eff(zp)
        v = (1 - np.cos(np.linspace(0, np.pi, n))) / 2
        x = le + v * (xt - le)
        h = self.sec_half(s, x)
        h[0] = 0.0
        up = np.c_[x[::-1], h[::-1]]
        lo = np.c_[x[1:], -h[1:]]
        return np.r_[up, lo]

    def sec_wire(self, s, n=N_PTS):
        P = [Vector(*self.fpt(x, s, w)) for x, w in self.sec2d(s, n)]
        return Wire([Edge.make_spline(P), Edge.make_line(P[-1], P[0])])

    def sec_poly(self, s, n=161):
        return poly_of(self.sec2d(s, n))

    def sec_off(self, s, d, xclip=None):
        from shapely.geometry import box as sbox
        xc = self.x_te(self.zp(s)) - 4.0 if xclip is None else xclip
        P = biggest(self.sec_poly(s).intersection(sbox(-1e4, -1e4, xc, 1e4)))
        return biggest(P.buffer(-d, join_style=2)) if d > 0 else P

    def sec_off_wire(self, s, d, xclip=None):
        return smooth_wire(self.sec_off(s, d, xclip), lambda u, v: self.fpt(u, s, v))

    def stations(self):
        """곧은 핀 구간 s 목록: 뿌리 2 mm 간격에서 1.2 배씩 늘려 최대 12 mm"""
        out, s, step = [0.0], 0.0, 2.0
        while True:
            s += step
            step = min(step * 1.2, 12.0)
            if s >= self.s1 - 0.6 * step:
                break
            out.append(s)
        return out + [self.s1]

    def bend_stations(self, n=10):
        return [self.s1 + (self.s2 - self.s1) * k / n for k in range(n + 1)]

    # --- 수평판 단면 (x, z) — 굽힘 끝 단면 (sec2d at s2) 과 같은 점
    def stab_half(self, x):
        u = np.clip((np.asarray(x, float) - self.xs) / self.ch, 0, 1)
        return self.t * naca_unit(u) + 0.5 * TE_T * u

    def zlo(self, x):
        return self.zm - float(self.stab_half(x))

    def zup(self, x):
        return self.zm + float(self.stab_half(x))

    def stab_pts2(self, n=N_PTS):
        u = (1 - np.cos(np.linspace(0, np.pi, n))) / 2
        h = self.t * naca_unit(u) + 0.5 * TE_T * u
        x = self.xs + u * self.ch
        return np.r_[np.c_[x[::-1], self.zm + h[::-1]], np.c_[x[1:], self.zm - h[1:]]]

    def stab_poly(self):
        return poly_of(self.stab_pts2(161))

    def stab_wire(self, y):
        pts = [Vector(px, y, pz) for px, pz in self.stab_pts2()]
        return Wire([Edge.make_spline(pts), Edge.make_line(pts[-1], pts[0])])

    def stab_ext(self, y0, y1):
        return Solid.extrude(Face(self.stab_wire(y0)), (0, y1 - y0, 0))

    def ext2d(self, P, y0, y1):
        return Solid.extrude(smooth_face(biggest(P), lambda u, v: (u, y0, v)), (0, y1 - y0, 0))

    def stab_sec_off(self, d, xclip=None):
        from shapely.geometry import box as sbox
        P = self.stab_poly()
        if xclip is not None:
            P = P.intersection(sbox(-1e4, -1e4, xclip, 1e4))
        return biggest(P.buffer(-d, join_style=2)) if d > 0 else biggest(P)

    # --- 솔리드 (겉)
    def fin_straight(self):
        return Solid.make_loft([self.sec_wire(s) for s in self.stations()], ruled=False)

    def bend_loft(self):
        return Solid.make_loft([self.sec_wire(s) for s in self.bend_stations()], ruled=False)

    def off_loft(self, ss, d, xclip_fn=None, slope=False):
        """단면을 안으로 d 줄인 로프트. slope=True 면 단면마다 d·k (k = √(1 + (∂h/∂s)²) 최대, 뿌리 두께 늘림 구간에서 겉면이 s 로 기울어
        단면 안 d 가 실제 외피보다 두꺼워 보이는 것 보정 — 2026-10-11 skin_thick_check 0.07 at 핀 뿌리 z 72~82, rev3.2 포드 D2 와 같은 방식)"""
        return Solid.make_loft([self.sec_off_wire(s, d * (self.slope_k(s) if slope else 1.0), None if xclip_fn is None else xclip_fn(s))
                                for s in ss], ruled=False)

    def slope_k(self, s, h=0.5):
        if s > self.s1:
            return 1.0
        zp = self.zp(s)
        le, xt = self.le_eff(zp), self.x_te(zp)
        xs_ = np.linspace(max(le, self.x_le(zp)) + 3.0, xt - BEND_TE_KEEP, 60)   # 등지느러미 앞은 dorsal_trim 이 맡음
        a, b = max(s - h, 0.0), min(s + h, self.s1)
        dh = (np.asarray(self.sec_half(b, xs_)) - np.asarray(self.sec_half(a, xs_))) / (b - a)
        raw = float(min(math.sqrt(1.0 + float(np.max(dh * dh))), POD_SLOPE_CAP))
        # 단면마다 k 가 들쭉날쭉하면 공동 로프트 면이 꼬여 메시가 안 됨 (2026-10-11) → 뿌리 구간은 최대값 + 여유로 평평하게, 위로 10 mm 에 걸쳐 1 로
        if not hasattr(self, "_k_root"):
            ks = [s_ for s_ in self.stations() if self.zp(s_) <= self.z_pt + FLARE_FADE]
            self._k_root = 1.0
            for s_ in ks:
                z_ = self.zp(s_)
                xx = np.linspace(max(self.le_eff(z_), self.x_le(z_)) + 3.0, self.x_te(z_) - BEND_TE_KEEP, 60)
                a_, b_ = max(s_ - h, 0.0), min(s_ + h, self.s1)
                d_ = (np.asarray(self.sec_half(b_, xx)) - np.asarray(self.sec_half(a_, xx))) / (b_ - a_)
                self._k_root = max(self._k_root, math.sqrt(1.0 + float(np.max(d_ * d_))))
            self._k_root = min(self._k_root, POD_SLOPE_CAP) + SLOPE_MARGIN
        ramp = float(np.clip((self.z_pt + FLARE_FADE + 10.0 - zp) / 10.0, 0.0, 1.0))
        if ramp <= 0.0:
            # 뿌리 구간 밖은 1 (테이퍼·후퇴 기울기 raw ≈ 1.008 을 쓰면 s1 단면이 굽힘 공동 첫 단면과 0.004 mm 어긋나 조각 면이 생겨 메시 실패 — 2026-10-11)
            return 1.0
        return max(raw, 1.0 + (self._k_root - 1.0) * ramp)

    # --- 포드 (개념 tailgen.pod_dims + rev3.8 뒤꿈치가 기운 핀 뿌리 밑으로)
    def pod_dims(self, x):
        r0 = self.rB + 0.6
        w = r0 + (self.rp - r0) * float(smooth01((x - self.x_p0) / 20.0))
        zt = self.zB + w + (self.z_pt - self.zB - self.rp) * float(smooth01((x - self.x_p0 - 4.0) / 26.0))
        zb = self.zB - w
        zmid, yc = self.zB, 0.0
        if x > self.x_h0:
            t = min((x - self.x_h0) / (self.te - self.x_h0), 1.0)
            q = math.sqrt(max(1 - t * t, 0.0))
            zb = self.z_hc - (self.z_hc - zb) * q
            w = HEEL_TE_W + (w - HEEL_TE_W) * (1 - t * t) ** 0.75
            zmid = self.zB + ((zb + zt) / 2 - self.zB) * float(smooth01(t))
            yc = (self.fin_y((zb + zt) / 2) - self.yb) * float(smooth01(t))
        return w, zb, zt, zmid, yc

    def pod_pts(self, x, n=48):
        """포드 단면 (y − yb − yc, z) 점 (위 가운데에서 시작)"""
        w, zb, zt, zm, _ = self.pod_dims(x)
        th = np.linspace(0, 2 * np.pi, n, endpoint=False)
        c = np.cos(th)
        z = np.where(c >= 0, zm + (zt - zm) * c, zm + (zm - zb) * c)
        return np.c_[w * np.sin(th), z]

    def pod_wire(self, x, n=48):
        yc = self.pod_dims(x)[4]
        return spline_wire([(float(x), self.yb + yc + float(a), float(b)) for a, b in self.pod_pts(x, n)])

    def pod_xs(self):
        xe = self.te - 0.4
        n_mid = max(3, int(round((self.x_h0 - self.x_p0) / 10.0)))
        return list(np.linspace(self.x_p0, self.x_h0, n_mid + 1)) + \
            list(self.x_h0 + (xe - self.x_h0) * np.array([0.2, 0.4, 0.58, 0.74, 0.87, 0.95, 1.0]))

    def pod_solid(self):
        return Solid.make_loft([self.pod_wire(x) for x in self.pod_xs()], ruled=False)

    def pod_poly(self, x):
        """포드 단면 (y − yb − yc, z) shapely (가운데 대칭)"""
        return poly_of(self.pod_pts(x, 160))

    # --- 곧은 핀 구간 도구 (x, s, w)
    def frame_poly(self, s_lo, s_hi, polys):
        ws = []
        for s, pts in zip((s_lo, s_hi), polys):
            ws.append(Wire.make_polygon([Vector(*self.fpt(x, s, w)) for x, w in pts], close=True))
        return Solid.make_loft(ws, ruled=True)

    def frame_box(self, s_lo, s_hi, x0, x1, w0, w1):
        pts = [(x0, w0), (x1, w0), (x1, w1), (x0, w1)]
        return self.frame_poly(s_lo, s_hi, [pts, pts])

    def rudder_tool(self, nose: bool):
        """방향타 영역 (nose=True: 45° V 앞 조종면 / False: 고정면에서 뺄 영역 = 힌지 − 틈/2 부터, 끝 틈 EGAP 포함)"""
        s0, s1 = self.s_of_z(self.z_r0), self.s_of_z(self.z_r1)
        if not nose:
            s0, s1 = s0 - EGAP, s1 + EGAP
        H = 25.0
        polys = []
        for s in (s0, s1):
            zp = self.zp(s)
            xh, xt = self.x_hr(zp), self.x_te(zp)
            if nose:
                a = xh + HGAP / 2
                polys.append([(a, -NOSE_H), (a, NOSE_H), (a + H, NOSE_H + H), (xt + 10, NOSE_H + H), (xt + 10, -NOSE_H - H), (a + H, -NOSE_H - H)])
            else:
                a = xh - HGAP / 2
                polys.append([(a, -H), (a, H), (xt + 10, H), (xt + 10, -H)])
        return self.frame_poly(s0, s1, polys)


def sym_pts(P, n):
    """좌우 대칭 단면 (y, z) → 아래 가운데에서 시작하는 반시계 n 점"""
    from shapely.geometry import LineString, box as sbox
    from shapely.geometry.polygon import orient
    E = np.asarray(P.exterior.coords)
    zmin, zmax = E[:, 1].min(), E[:, 1].max()
    R = P.intersection(sbox(0, zmin - 50, 1e4, zmax + 50))
    if R.geom_type != "Polygon":
        R = max(R.geoms, key=lambda q: q.area)
    Er = np.asarray(orient(R, 1.0).exterior.coords)[:-1]
    on = np.abs(Er[:, 0]) < 1e-6
    zs = Er[on, 1]
    zb, zt = zs.min(), zs.max()
    i0 = int(np.argmin(np.where(on, np.abs(Er[:, 1] - zb), 1e9)))
    Er = np.roll(Er, -i0, axis=0)
    i1 = int(np.argmin(np.where(np.abs(Er[:, 0]) < 1e-6, np.abs(Er[:, 1] - zt), 1e9)))
    half = LineString(Er[: i1 + 1])
    m = n // 2
    ts = np.linspace(0, half.length, m + 1)
    Q = np.array([half.interpolate(t).coords[0] for t in ts])
    Q[0, 0] = Q[-1, 0] = 0.0
    return np.r_[Q, Q[1:-1][::-1] * [-1, 1]]


def offset_pts(Q, d):
    """닫힌 점열 (반시계) 을 각 점 법선으로 안쪽 d 만큼"""
    Q = np.asarray(Q, float)
    t = np.roll(Q, -1, axis=0) - np.roll(Q, 1, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
    a = 0.5 * np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1])
    n_in = np.c_[-t[:, 1], t[:, 0]] * (1.0 if a > 0 else -1.0)
    d = np.asarray(d, float)
    return Q + (d[:, None] if d.ndim else d) * n_in


POD_SLOPE_CAP = 3.0
POD_CAV_MARGIN = 0.07
POD_CAV_TE = 9.0
POD_CAV_HEEL = 0.06


def pod_cav_pts(tg, x, d, h=0.5):
    """포드 공동 단면 점 = 겉 단면 점을 안쪽 d·√(1+s²) (s = 겉면 x 기울기, rev3.2 리뷰 D2)"""
    x0 = max(float(x) - h, tg.x_p0)
    x1 = float(x) + h
    Q = np.asarray(sym_pts(tg.pod_poly(float(x)), N_SEC), float)
    Qa = np.asarray(sym_pts(tg.pod_poly(x0), N_SEC), float)
    Qb = np.asarray(sym_pts(tg.pod_poly(x1), N_SEC), float)
    # 뒤꿈치에서는 단면 가운데 y 가 x 로 바뀜 → 이웃 단면도 같은 기준 (기체 y) 으로
    ya, yq, yb_ = tg.pod_dims(x0)[4], tg.pod_dims(float(x))[4], tg.pod_dims(x1)[4]
    Qa = Qa + [ya - yq, 0.0]
    Qb = Qb + [yb_ - yq, 0.0]
    t = np.roll(Q, -1, axis=0) - np.roll(Q, 1, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
    a = 0.5 * np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1])
    n_in = np.c_[-t[:, 1], t[:, 0]] * (1.0 if a > 0 else -1.0)
    sl = np.abs(np.sum((Qb - Qa) * n_in, axis=1)) / (x1 - x0)
    k = np.minimum(np.sqrt(1.0 + sl * sl), POD_SLOPE_CAP)
    return offset_pts(Q, d * k), float(k.max())


def pod_cavity(tg):
    """포드 공동 (겉 1줄 POD_SKIN) → (솔리드, 단면 선 수, 기울기 배수 최대)"""
    pcw, pod_k = [], []
    for x in tg.pod_xs():
        if x > tg.te - 6.0:
            continue
        Q = tg.pod_poly(float(x)).buffer(-POD_SKIN, join_style=1)
        if Q.is_empty or Q.area < 25:
            continue
        # rev3.8: 뒤꿈치가 기운 핀 밑으로 옮겨 가며 단면이 x 로 비틀림 → 뒤꿈치에도 여유 POD_CAV_HEEL (2026-10-11: 여유 0 이면 x 1398 z 47 에서 0.391)
        mg = max(POD_CAV_HEEL, POD_CAV_MARGIN * float(np.clip((tg.x_h0 - 10.0 - x) / 20.0, 0.0, 1.0)))
        Qc, kmax = pod_cav_pts(tg, x, POD_SKIN + mg)
        yc = tg.pod_dims(float(x))[4]
        pod_k.append(round(kmax, 2))
        pcw.append(spline_wire([(float(x), tg.yb + yc + py, pz) for py, pz in Qc]))
    cav = one(Solid.make_loft(pcw, ruled=False) & box(tg.x_p0 + 3.0, tg.te - POD_CAV_TE, tg.yb - 40, tg.yb + 40, tg.zB - 40, tg.z_pt + 40))
    return cav, len(pcw), max(pod_k)


# ------------------------------------------------------------------ 공통 조각
def lower_band(tg: TG, x0, x1, depth, y0, y1, top_keep=0.8):
    """수평판/승강타 아랫면에서 depth 만큼 띠 → y0..y1 압출 (홈·푸시로드 통로)"""
    xs = np.linspace(x0, x1, 48)
    lo = min(tg.zlo(x) for x in xs) - 3.0
    hi = [min(tg.zlo(x) + depth, tg.zup(x) - top_keep) for x in xs]
    V = [Vector(x, y0, z) for x, z in zip(xs, hi)]
    w = Wire([Edge.make_spline(V), Edge.make_line(V[-1], Vector(x1, y0, lo)), Edge.make_line(Vector(x1, y0, lo), Vector(x0, y0, lo)),
              Edge.make_line(Vector(x0, y0, lo), V[0])])
    return Solid.extrude(Face(w), (0, y1 - y0, 0))


def inboard_band(tg: TG, x0, x1, depth, s0, s1, keep=0.8):
    """기운 핀 안쪽 면 (−w) 에서 depth 만큼 홈 → s0..s1 (오른쪽 핀 기준, 푸시로드 통로)"""
    xs = np.linspace(x0, x1, 24)
    polys = []
    hh = [min(float(tg.sec_half(s, x)) for s in (s0, s1, 0.5 * (s0 + s1))) for x in xs]
    wo = -max(float(tg.sec_half(s, x)) for x in xs for s in (s0, s1)) - 3.0
    pts = [(float(x), -h + min(depth, 2 * h - keep)) for x, h in zip(xs, hh)] + [(float(x1), wo), (float(x0), wo)]
    for _ in (s0, s1):
        polys.append(pts)
    return tg.frame_poly(s0, s1, polys)


def grow(b: Solid, m):
    bb = b.bounding_box()
    return box(bb.min.X - m, bb.max.X + m, bb.min.Y - m, bb.max.Y + m, bb.min.Z - m, bb.max.Z + m)


def screw_tool(hw, sid, pos, d, L, through, surface):
    """M3 통과 구멍 + 카운터보어 (pos = 머리 쪽 겉면, d = 머리 → 안)"""
    return C.clearance_hole(pos, d, length=through, counterbore=True, log=hw, label=f"M3x{L}", id=sid,
                            screw_len=L, head_surface=surface)


def insert_tool(hw, pos, d, label):
    return C.insert_hole(pos, d, log=hw, label=label)


def d_bore_y(x, z, y0, y1, d, flat=None):
    """y 방향 봉 구멍 (D컷: flat = 축에서 평면까지, 위쪽)"""
    t = cyl((x, y0, z), (x, y1, z), d + C.BORE_CLR)
    if flat is not None:
        t = one(t.cut(box(x - 5, x + 5, min(y0, y1) - 1, max(y0, y1) + 1, z + flat + 0.1, z + 5)))
    return t


# ------------------------------------------------------------------ 수평판 이음 (반겹침 혀) — rev3.7 코드 그대로
def lap_joint(tg: TG, yc, s, A_hw, B_hw, A_name, B_name):
    """이음 y = s·yc. A = 안쪽 조각 (혀 + 나사 머리), B = 바깥 조각 (홈 + 인서트). 반환 dict(도구들)"""
    out = {"A_add": [], "A_cut": [], "A_keep": [], "B_cut": [], "B_keep": [], "sites": []}
    lap = IT.stab_lap_sites(tg.g)
    xts = lap[0]["tongue_x"]
    y_in, y_out = (yc, yc + LT) if s > 0 else (-yc - LT, -yc)
    for i, xt in enumerate(xts):
        zl = min(tg.zlo(xt - FW / 2), tg.zlo(xt + FW / 2))
        zs = tg.zlo(xt) + C.CBORE_DEPTH + SEAT
        fin_ = one(tg.stab_ext(y_in - 0.01, y_out) & box(xt - FW / 2, xt + FW / 2, y_in - 1, y_out, zl - 3, zs))
        out["A_add"].append(fin_)
        out["B_cut"].append(box(xt - FW / 2 - CLR, xt + FW / 2 + CLR, (y_in - 1) if s > 0 else y_in - CLR,
                                (y_out + CLR) if s > 0 else y_out + 1, zl - 3, zs + CLR))
        yA0, yA1 = (yc - 3, yc) if s > 0 else (-yc, -yc + 3)
        out["A_keep"].append(box(xt - FW / 2 - 1.0, xt + FW / 2 + 1.0, yA0, yA1, tg.zm - 20, tg.zm + 20))
        out["B_keep"].append(grow(out["B_cut"][-1], 1.0))
        ysc = s * (yc + LT / 2)
        out["B_keep"].append(cyl((xt, ysc, zs - 1), (xt, ysc, tg.zm + 20), 2 * BOSS_R + 1.0))
        sid = f"{A_name}-lap{'R' if s > 0 else 'L'}{int(round(yc))}-{i + 1}"
        out["A_cut"].append(screw_tool(A_hw, sid, (xt, ysc, tg.zlo(xt)), (0, 0, 1), 8, zs - tg.zlo(xt) + 0.5, "lower"))
        pin = (xt, ysc, zs + CLR)
        out["B_cut"].append(insert_tool(B_hw, pin, (0, 0, 1), f"lap insert ← {sid}"))
        out["sites"].append({"id": sid, "x": xt, "y": ysc, "z_head": round(tg.zlo(xt), 2), "insert_in": B_name,
                             "insert_floor": round(tg.zup(xt) - (zs + CLR + C.INSERT_DEPTH), 2),
                             "reach": round(8 - SEAT - CLR, 2), "pos_insert": pin})
    return out


def knuckles_y(tg: TG, ys):
    """승강타 힌지 너클 (고정면 쪽 탭, y 슬랩) — 둥근 끝"""
    tabs, notches = [], []
    full = tg.stab_ext(-BIG / 2 - 200, BIG / 2 + 200)
    for yk in ys:
        tab = box(tg.xe - HGAP / 2 - 1.0, tg.x_er, yk - KN_W / 2, yk + KN_W / 2, tg.zm - 15, tg.zm + 15)
        tab = tab.fuse(cyl((tg.x_er, yk - KN_W / 2, tg.zm), (tg.x_er, yk + KN_W / 2, tg.zm), 2 * (tg.d_er / 2 + 0.1 + 1.0)))
        tabs.append(one(tab & full))
        notches.append(box(tg.xe - HGAP / 2, tg.x_er + tg.d_er / 2 + 0.1 + 1.0 + KN_CLR,
                           yk - KN_W / 2 - KN_CLR, yk + KN_W / 2 + KN_CLR, tg.zm - 15, tg.zm + 15))
    return tabs, notches


# ------------------------------------------------------------------ 수평판 조각
def stab_piece(tg: TG, y0, y1, joints_cut, joints_add, keeps, extra_cut=(), knuckle_tabs=(), rib_ys=()):
    """수평판 조각 → (모양, modifier 100 % 도구들). 꽉 찬 외형 (자이로이드 3 %) + 지킬 곳 modifier (rev3.3)"""
    outer = one(tg.stab_ext(y0, y1) & box(tg.xs - 5, tg.xe - HGAP / 2, y0 - 1, y1 + 1, tg.zm - 30, tg.zm + 30))
    rod = tg.rod_s
    rbo = (rod["D"] + C.BORE_CLR) / 2
    mods = list(keeps) + list(joints_add) + list(knuckle_tabs)
    mods += [cyl((rod["x"], yr - ROD_COLLAR_L / 2, rod["z"]), (rod["x"], yr + ROD_COLLAR_L / 2, rod["z"]), 2 * (rbo + ROD_COLLAR_T))
             for yr in rib_ys]
    mods.append(box(rod["x"] - STAB_ROD_WEB_W / 2, rod["x"] + STAB_ROD_WEB_W / 2, y0 - 1, y1 + 1, tg.zm - 20, tg.zm + 20))
    part = fuse(outer, list(joints_add) + list(knuckle_tabs))
    tools = list(joints_cut) + list(extra_cut)
    tools.append(cyl((rod["x"], y0 - 20, rod["z"]), (rod["x"], y1 + 20, rod["z"]), 2 * rbo))
    tools.append(cyl((tg.x_er, y0 - 20, tg.zm), (tg.x_er, y1 + 20, tg.zm), tg.d_er + C.BORE_CLR))   # 너클 둥근 구멍
    return cut(part, tools), mods


def key_x(tg: TG):
    x0 = tg.x_er + (tg.d_er + C.BORE_CLR) / 2 + 0.9
    return x0, x0 + KEY_W


def elev_piece(tg: TG, y0, y1, notches, extra_cut=(), slot_ends=(), blade_end=None, band_ys=(), bore_y=None):
    """승강타 조각 (rev3.7 코드). bore_y = (y_lo, y_hi) D컷 봉 구멍 범위 (rev3.8: 가운데 끝 |y| 2.0 에서 막힘)"""
    x0 = tg.xe + HGAP / 2
    wedge = [(x0, tg.zm - NOSE_H), (x0 + 40, tg.zm - NOSE_H - 40), (x0 + 60, tg.zm - NOSE_H - 40),
             (x0 + 60, tg.zm + NOSE_H + 40), (x0 + 40, tg.zm + NOSE_H + 40), (x0, tg.zm + NOSE_H)]
    wp = Solid.extrude(poly_face([(px, y0 - 1, pz) for px, pz in wedge]), (0, y1 - y0 + 2, 0))
    e = one(tg.stab_ext(y0, y1) & wp)
    kx0, kx1 = key_x(tg)
    hb = KN_W / 2 + KN_CLR + 5.0
    mods = [cyl((tg.x_er, yk - hb, tg.zm), (tg.x_er, yk + hb, tg.zm), tg.d_er + C.BORE_CLR + 2 * BAND) for yk in band_ys]
    if blade_end is not None:
        yf, s = blade_end
        ya, yb_ = sorted((yf - s * 0.5, yf + s * KEY_L))
        e = fuse(e, [box(kx0, kx1, ya, yb_, tg.zm - KEY_T / 2, tg.zm + KEY_T / 2)])
        ya2, yb2 = sorted((yf - s * 6.0, yf + s * KEY_L))
        mods.append(box(kx0 - 1.0, kx1 + 1.0, ya2, yb2, tg.zm - 4.0, tg.zm + 4.0))
    tools = list(notches) + list(extra_cut)
    for yf, s in slot_ends:
        ya, yb_ = sorted((yf - s * 1.0, yf + s * KEY_DEPTH))
        tools.append(box(x0 - 2.0, kx1 + KEY_CLR, ya, yb_, tg.zm - KEY_T / 2 - KEY_CLR, tg.zm + KEY_T / 2 + KEY_CLR))
        ya2, yb2 = sorted((yf - s * 1.0, yf + s * (KEY_DEPTH + 3.0)))
        mods.append(box(x0 - 2.0, kx1 + 3.0, ya2, yb2, tg.zm - 5.0, tg.zm + 5.0))
    by0, by1 = bore_y if bore_y is not None else (y0 - 1, y1 + 1)
    tools.append(d_bore_y(tg.x_er, tg.zm, by0, by1, tg.d_er, flat=1.0))      # D컷 (봉 Ø3 → 평면 2.5)
    return cut(e, tools), mods


# ------------------------------------------------------------------ 승강타 서보 (수평판 R, y = servo_sites elevator_R)
def elev_servo(tg: TG, hw_stab, hw_cov):
    S = CT.SERVO_CLASS["elevator"]
    sv = IT.servo_sites(tg.g)["elevator_R"]
    rod = tg.rod_s
    x0 = rod["x"] + (rod["D"] + C.BORE_CLR) / 2 + 1.5
    x1 = x0 + S["L"] + 2 * SV_CLR
    hy = sv["horn_y"]
    y1 = hy - 3.0
    y0 = y1 - (S["H"] + 2 * SV_CLR)
    xs_ = np.linspace(x0, x1, 9)
    z_top = min(tg.zup(x) for x in xs_) - SKIN - 0.15
    z_bot = z_top - (S["W"] + 2 * SV_CLR_T)
    cov_min = z_bot - max(tg.zlo(x) for x in xs_)
    pocket = box(x0, x1, y0, y1, tg.zm - 20, z_top)
    arm = box(x0, x0 + 13.4, y1 - 0.5, hy + CT.PUSHROD_CHANNEL["W"] / 2, tg.zm - 20, z_top)
    chan = lower_band(tg, x0 + 5.0, tg.xe - HGAP / 2 + 1.0, CT.PUSHROD_CHANNEL["D"],
                      hy - CT.PUSHROD_CHANNEL["W"] / 2, hy + CT.PUSHROD_CHANNEL["W"] / 2)
    ylb = y0 - 5.2
    lobes, keeps, cov_cut, stab_cut, sites = [], [], [], [], []
    for i, lx in enumerate((x0 + 5.5, x1 - 5.5)):
        zl = tg.zlo(lx)
        lob = box(lx - 4.5, lx + 4.5, ylb - 4.5, y0 + 0.01, tg.zm - 20, zl + LOBE_D)
        lobes.append(lob)
        sid = f"tail_servo_cover_ER-{i + 1}"
        cov_cut.append(screw_tool(hw_cov, sid, (lx, ylb, zl), (0, 0, 1), 8, LOBE_D + 0.5, "lower"))
        pin = (lx, ylb, zl + LOBE_D + CLR)
        stab_cut.append(insert_tool(hw_stab, pin, (0, 0, 1), f"servo cover insert ← {sid}"))
        keeps.append(cyl((lx, ylb, tg.zm - 20), (lx, ylb, tg.zm + 20), 2 * BOSS_R + 1.0))
        sites.append({"id": sid, "x": round(lx, 1), "y": round(ylb, 1),
                      "insert_floor": round(tg.zup(lx) - (zl + LOBE_D + CLR + C.INSERT_DEPTH), 2)})
    for b in [pocket, arm] + lobes:
        keeps.append(grow(b, 1.0))
    keeps.append(grow(chan, 1.0))
    stab_cut += [grow(box(x0, x1, y0, y1, tg.zm - 20, z_bot), CLR) & box(x0 - 1, x1 + 1, y0 - 1, y1 + 1, tg.zm - 20, z_bot + CLR)]
    for l_ in lobes:
        bb = l_.bounding_box()
        stab_cut.append(grow(l_, CLR) & box(bb.min.X - 1, bb.max.X + 1, bb.min.Y - 1, bb.max.Y + 1, tg.zm - 20, bb.max.Z + CLR))
    stab_cut += [pocket, arm, chan]
    full = tg.stab_ext(y0 - 20, y1 + 20)
    cover = one(full & box(x0, x1, y0, y1, tg.zm - 20, z_bot).fuse(*lobes))
    cover = cut(cover, cov_cut)
    info = {"servo": S["cls"], "confirmed": S["confirmed"], "x": [round(x0, 1), round(x1, 1)], "y": [round(y0, 1), round(y1, 1)],
            "z_servo": [round(z_bot, 2), round(z_top, 2)], "cover_min_t": round(cov_min, 2), "screws": sites,
            "iface_x": round(sv["x"], 2), "moved_x_mm": round((x0 + x1) / 2 - sv["x"], 1)}
    return stab_cut, keeps, cover, info, (x0, x1, y0, y1)


# ------------------------------------------------------------------ 서보선 통로 (Q13)
def wire_points(tg: TG, sv_box):
    """서보선 통로 Ø6 중심 점열 → {'stab': [...] (수평판 R), 'fin': [...] (핀 조각)}. 이음면 y_joint 에서 두 점열이 같은 점을 지남."""
    x0, x1, y0, y1 = sv_box
    zw = tg.zm + WIRE_W
    xw = tg.xs + WIRE_U_STAB * tg.ch
    xa = x1 - 6.0                                    # 서보 칸 안 (팔 홈 x0..x0+13.4 뒤)
    stab = [(xa, y0 + 0.6 * (y1 - y0), zw), (xa, y1 + 9.0, zw), (xw, y1 + 27.0, zw), (xw, tg.y_joint + 1.0, zw)]

    def at(s, u):
        zp = tg.zp(s)
        xl, xt = tg.x_le(zp), tg.x_te(zp)
        return tg.fpt(xl + u * (xt - xl), s, WIRE_W)
    fin = [(xw, tg.y_joint - 1.0, zw)]
    fin += [at(s, WIRE_U_STAB) for s in [tg.s2] + tg.bend_stations(6)[::-1][1:]]       # 토막 끝 → 굽힘 (T2 → T1)
    za, zb = WIRE_Z_SWITCH
    fin += [at(tg.s_of_z(za), WIRE_U_STAB), at(tg.s_of_z(zb), WIRE_U_FIN), at(tg.s_of_z(tg.z_pt + 10.0), WIRE_U_FIN)]
    zl = tg.z_r + 3.0
    fin += [(tg.x_tube + 6.0, tg.fin_y(zl), zl), (tg.x_tube + 6.0, tg.yb, tg.zB + 6.0), (tg.x_tube + 6.0, tg.yb, tg.zB),
            (tg.x_tube - 4.0, tg.yb, tg.zB)]
    return {"stab": stab, "fin": fin}


# ------------------------------------------------------------------ 봉 마개 (굽힘 윗면 출구, 겉면 법선 방향 나사 1)
def _exit_t(solid, p, u, t0=0.0, t1=60.0, n=240):
    """p + t·u 가 solid 밖으로 나가는 마지막 t (t0 은 안)"""
    ts = np.linspace(t0, t1, n + 1)
    ins = [solid.is_inside(Vector(*(np.add(p, np.multiply(u, t))))) for t in ts]
    last = max(i for i, v in enumerate(ins) if v)
    lo, hi = ts[last], ts[min(last + 1, n)]
    for _ in range(30):
        m = 0.5 * (lo + hi)
        if solid.is_inside(Vector(*(np.add(p, np.multiply(u, m))))):
            lo = m
        else:
            hi = m
    return 0.5 * (lo + hi)


def rod_exit(tg: TG, oml, fx):
    """기운 봉 선 (x = fx(z), 핀 중심면) 이 굽힘 윗면을 나오는 점 · 축 방향 · 겉면 법선 (굽힘 원호 반경 방향)"""
    pa, pb = np.array(tg.axis_pt(fx, tg.T1[1] - 20.0)), np.array(tg.axis_pt(fx, tg.T1[1] + 60.0))
    u = (pb - pa) / np.linalg.norm(pb - pa)
    t = _exit_t(oml, tuple(pa), tuple(u), 0.0, 120.0)
    e = pa + u * t
    psi = math.atan2(e[2] - tg.Cb[1], e[1] - tg.Cb[0])
    n = np.array([0.0, math.cos(psi), math.sin(psi)]) if psi > tg.a else np.array([0.0, tg.ca, tg.sa])
    return e, u, n, psi


def make_cap(tg: TG, oml, name, fx, rod_d, screw_dx, hw_cap, hw_fin):
    """마개: 봉 구멍 + CAP_MARGIN 발자국 (축 방향 원통) ∪ 나사 자리 (법선 방향 원통 사슬) 의 겉 CAP_T 층, 나사 자리만 LOBE_D.
    층 = OML ∩ 발자국 − (OML 을 −n·t 만큼 옮긴 것) (겉면에서 n 방향으로 t 안). 반환 dict(cap, fin_cut, fin_keep, screw, info)"""
    e, u, n, psi = rod_exit(tg, oml, fx)
    rb = (rod_d + C.BORE_CLR) / 2
    # 나사 자리: 출구에서 x 로 screw_dx 옮긴 뒤 겉면에 투영 (n 방향)
    q = e + np.array([screw_dx, 0.0, 0.0])
    t_in = _exit_t(oml, tuple(q - n * 15.0), tuple(n), 0.0, 40.0)
    ps = q - n * 15.0 + n * t_in

    # 발자국 = 봉 축 원통 (출구 타원) ∪ 법선 원판 하나 (출구 ~ 나사 가운데, 반경 = 반거리 + 나사 자리).
    # (원통 사슬은 거의 접하는 면이 많아 불리언이 멈춤 — 2026-10-11 시험, 인서트 modifier 교집합이 15 분 넘게 안 끝남)
    cm = 0.5 * (e + ps)
    r_disk = 0.5 * float(np.linalg.norm(ps - e)) + CAP_LOBE_R + 1.5      # 나사 자리 원통이 원판 둘레에 접하지 않게 + 1.5

    def foot(gr):
        rr = rb + CAP_MARGIN + gr
        f = cyl(tuple(e - u * 14.0), tuple(e + u * 10.0), 2 * rr)
        return fuse(f, [cyl(tuple(cm - n * 14.0), tuple(cm + n * 10.0), 2 * (r_disk + gr))])

    def lobe(gr):
        return cyl(tuple(ps - n * 16.0), tuple(ps + n * 10.0), 2 * (CAP_LOBE_R + gr))

    def layer(region, t):
        inner = Pos(*[float(v) for v in -n * t]) * oml
        return one((oml & region) - inner)

    cap = fuse(layer(foot(0.0), CAP_T), [layer(lobe(0.0), LOBE_D)])
    fin_cut = [layer(foot(CLR), CAP_T + CLR), layer(lobe(CLR), LOBE_D + CLR)]
    fin_keep = [layer(foot(CLR + 1.0), CAP_T + CLR + 1.0), layer(lobe(CLR + 2.0), LOBE_D + CLR + 1.0),
                one(oml & cyl(tuple(ps - n * (LOBE_D + CLR + C.INSERT_DEPTH + 2.5)), tuple(ps + n * 2.0), 2 * BOSS_R + 1.0))]
    sid = f"{name}-1"
    pin = tuple(ps - n * (LOBE_D + CLR))
    # 인서트 바닥 살: 겉면에서 −n 으로 들어가 반대쪽 겉면까지 두께
    thick = _exit_t(oml, tuple(ps - n * 0.3), tuple(-n), 0.0, 40.0) + 0.3
    screw = {"id": sid, "pos": tuple(ps), "dir": tuple(-n), "screw_len": 8, "head_surface": "bend_top", "pin": pin,
             "thick_along_n": round(thick, 2), "insert_floor": round(thick - (LOBE_D + CLR + C.INSERT_DEPTH), 2)}
    cap = cut(cap, [screw_tool(hw_cap, sid, screw["pos"], screw["dir"], 8, LOBE_D + 0.5, "bend_top")])
    fin_cut.append(insert_tool(hw_fin, pin, screw["dir"], f"rod cap insert ← {sid}"))
    # 봉 위끝: 봉 끝 원판이 마개 아래 (CAP_T + CLR + 0.3) 에 머무는 가장 높은 축 위치
    lim = Pos(*[float(v) for v in -n * (CAP_T + CLR + 0.3)]) * oml
    e1 = None
    for k in range(200):
        c = e - u * (0.2 * k)
        ok = True
        for a in np.linspace(0, 2 * np.pi, 12, endpoint=False):
            v1 = np.cross(u, [1.0, 0.0, 0.0])
            v1 /= np.linalg.norm(v1)
            v2 = np.cross(u, v1)
            pnt = c + rb * (math.cos(a) * v1 + math.sin(a) * v2)
            if not lim.is_inside(Vector(*pnt)):
                ok = False
                break
        if ok:
            e1 = c
            break
    info = {"exit": [round(v, 2) for v in e], "axis": [round(v, 4) for v in u], "normal": [round(v, 4) for v in n], "psi_deg": round(math.degrees(psi), 1),
            "axis_vs_normal_deg": round(math.degrees(math.acos(abs(float(np.dot(u, n))))), 1),
            "screw": {k: (v if not isinstance(v, tuple) else [round(c_, 2) for c_ in v]) for k, v in screw.items()},
            "rod_top": [round(v, 2) for v in e1] if e1 is not None else None, "t": CAP_T, "lobe_t": LOBE_D}
    return {"cap": cap, "fin_cut": fin_cut, "fin_keep": fin_keep, "screw": screw, "exit": e, "u": u, "n": n, "psi": psi,
            "rod_top": e1, "info": info}


DORSAL_BASE = (2.0, 7.0, 10.0)   # 등지느러미 아래끝 꽉 찬 띠: 포드 윗면 아래 · 위 높이, 곧은 LE 선 뒤 x 여유
DORSAL_TRIM = 1.8     # 등지느러미 필렛 원 둘레 공동을 r + 1.8 밖으로 (0.8·1.2 는 앞전 0.408·0.416 < 0.42)


def dorsal_trim(tg: TG) -> Solid:
    """핀 공동에서 뺄 영역: 등지느러미 필렛 원 (x, z_p) = (xc, zc) 반경 r + DORSAL_TRIM ∪ 그 앞 (x < xc + DORSAL_TRIM, z_p < zc).
    등지느러미 아래끝은 LE 가 z 로 빨리 움직여 (필렛 원 아래끝은 수평) 단면 안에서만 줄인 공동이 실제 외피 0 이 됨
    (2026-10-11 skin_thick_check 0.0 at x 1235, z 77) — rev3.2 POD_LE_TRIM 과 같은 문제. 영역은 (x, s) 평면 다각형을 핀 법선 n 으로 ±30 밀어 만듦."""
    from shapely.geometry import Point, box as sbox
    P = Point(tg.xc, tg.zc).buffer(tg.r_le + DORSAL_TRIM, quad_segs=48).union(sbox(tg.x_p0 - 30, tg.z_f0 - 5, tg.xc + DORSAL_TRIM, tg.zc))
    # 등지느러미 아래끝 띠 (포드 윗면 − DORSAL_BASE[0] ~ + DORSAL_BASE[1], 곧은 LE 선 + DORSAL_BASE[2] 앞) 는 꽉 참 (원만 깎으면 x 1243~1270, z 74~80 에서 0.16)
    z0_, z1_ = tg.z_pt - DORSAL_BASE[0], tg.z_pt + DORSAL_BASE[1]
    P = P.union(sbox(tg.x_p0 - 30, z0_, tg.x_le(z1_) + DORSAL_BASE[2], z1_))
    P = biggest(P).simplify(0.02)
    pts = [tg.fpt(x, tg.s_of_z(zp), -30.0) for x, zp in list(P.exterior.coords)[:-1]]
    return Solid.extrude(poly_face(pts), (0.0, 60.0 * tg.ca, 60.0 * tg.sa))


def stab_rod_end(tg: TG):
    """수평판 봉 소켓 끝 y: 굽힘 겉면 안 (벽 ≥ SLEEVE) 에 머무는 가장 바깥 y, iface dims stab_rod_end_y 이하"""
    rs = tg.rod_s
    r = (rs["D"] + C.BORE_CLR) / 2
    h = float(tg.stab_half(rs["x"]))
    lim = tg.Rb + h - SLEEVE
    dz = rs["z"] + r - tg.Cb[1]
    return min(tg.Cb[0] + math.sqrt(max(lim ** 2 - dz ** 2, 0.0)), tg.d["stab_rod_end_y"], tg.y_joint + rs["socket"])


# ------------------------------------------------------------------ 방향타 (기운 핀)
def rud_cyl(tg: TG, fx, z0, z1, d):
    return cyl(tg.axis_pt(fx, z0), tg.axis_pt(fx, z1), d)


def knuckles_rud(tg: TG, fin_st, zs):
    tabs, notches = [], []
    rr = tg.d_rr / 2 + 0.1 + 1.0
    for zk in zs:
        sk = tg.s_of_z(zk)
        sa, sb = sk - KN_W / 2, sk + KN_W / 2
        polys = [[(tg.x_hr(tg.zp(s)) - HGAP / 2 - 1.0, -15), (tg.x_rr(tg.zp(s)), -15), (tg.x_rr(tg.zp(s)), 15),
                  (tg.x_hr(tg.zp(s)) - HGAP / 2 - 1.0, 15)] for s in (sa, sb)]
        tab = tg.frame_poly(sa, sb, polys).fuse(cyl(tg.fpt(tg.x_rr(tg.zp(sa)), sa, 0), tg.fpt(tg.x_rr(tg.zp(sb)), sb, 0), 2 * rr))
        tabs.append(one(tab & fin_st))
        na, nb = sa - KN_CLR, sb + KN_CLR
        polys = [[(tg.x_hr(tg.zp(s)) - HGAP / 2, -15), (tg.x_rr(tg.zp(s)) + rr + KN_CLR, -15), (tg.x_rr(tg.zp(s)) + rr + KN_CLR, 15),
                  (tg.x_hr(tg.zp(s)) - HGAP / 2, 15)] for s in (na, nb)]
        notches.append(tg.frame_poly(na, nb, polys))
    return tabs, notches


def rudder_servo(tg: TG, hw, hw_cov, fin_st):
    """방향타 서보: 기운 핀 안쪽 면 (−w) 에서 열림, 핀 스파 뒤. 덮개 M3×8 2 (+n 방향으로 곧게). 반환 (핀 자를 것, 지킬 것, 덮개, info)"""
    S = CT.SERVO_CLASS["rudder"]
    sv = IT.servo_sites(tg.g)["rudder"]
    hz = sv["horn_z"]
    s_h = tg.s_of_z(hz)
    s0 = s_h + 3.0
    s1 = s0 + S["H"] + 2 * SV_CLR
    rfb = (tg.rod_f["D"] + C.BORE_CLR) / 2
    x0 = max(tg.x_sp(tg.zp(s)) for s in (s0, s1)) + rfb + 1.5
    x1 = x0 + S["L"] + 2 * SV_CLR
    grid = [(x, s) for x in np.linspace(x0, x1, 7) for s in np.linspace(s0, s1, 5)]
    hmin = min(float(tg.sec_half(s, x)) for x, s in grid)
    w_out = hmin - SKIN - 0.15
    w_in = w_out - (S["W"] + 2 * SV_CLR_T)
    cov_min = min(w_in + float(tg.sec_half(s, x)) for x, s in grid)
    PW, PD = CT.PUSHROD_CHANNEL["W"], CT.PUSHROD_CHANNEL["D"]
    pocket = tg.frame_box(s0, s1, x0, x1, -30, w_out)
    arm = tg.frame_box(s_h - PW / 2, s0 + 0.5, x0, x0 + 13.4, -30, w_out)
    chan = inboard_band(tg, x0 + 5.0, tg.x_hr(hz) - HGAP / 2 + 1.0, PD, s_h - PW / 2, s_h + PW / 2)
    slb = s1 + 5.2
    lobes, keeps, cov_cut, fin_cut, sites = [], [], [], [], []
    n = (0.0, tg.ca, tg.sa)
    for i, lx in enumerate((x0 + 5.5, x1 - 5.5)):
        h = float(tg.sec_half(slb, lx))
        lob = tg.frame_box(s1 - 0.01, slb + 4.5, lx - 4.5, lx + 4.5, -30, -h + LOBE_D)
        lobes.append(lob)
        sid = f"tail_servo_cover_R-{i + 1}"
        head = tg.fpt(lx, slb, -h)
        cov_cut.append(screw_tool(hw_cov, sid, head, n, 8, LOBE_D + 0.5, "side_inboard"))
        pin = tg.fpt(lx, slb, -h + LOBE_D + CLR)
        fin_cut.append(insert_tool(hw, pin, n, f"servo cover insert ← {sid}"))
        keeps.append(cyl(tg.fpt(lx, slb, -30), tg.fpt(lx, slb, 30), 2 * BOSS_R + 1.0))
        keeps.append(tg.frame_box(s1 - 1.0, slb + 5.5, lx - 5.5, lx + 5.5, -30, -h + LOBE_D + 1.0))
        fin_cut.append(tg.frame_box(s1 - 0.01, slb + 4.5 + CLR, lx - 4.5 - CLR, lx + 4.5 + CLR, -30, -h + LOBE_D + CLR))
        sites.append({"id": sid, "x": round(lx, 1), "z_path": round(tg.zp(slb), 1),
                      "insert_floor": round(2 * h - (LOBE_D + CLR + C.INSERT_DEPTH), 2)})
    body = tg.frame_box(s0, s1, x0, x1, -30, w_in)
    keeps += [tg.frame_box(s0 - 1, s1 + 1, x0 - 1, x1 + 1, -30, w_out + 1.0),
              tg.frame_box(s_h - PW / 2 - 1, s0 + 1.5, x0 - 1, x0 + 14.4, -30, w_out + 1.0), grow(chan, 1.0)]
    fin_cut += [tg.frame_box(s0 - CLR, s1 + CLR, x0 - CLR, x1 + CLR, -30, w_in + CLR), pocket, arm, chan]
    cover = one(fin_st & body.fuse(*lobes))
    cover = cut(cover, cov_cut)
    info = {"servo": S["cls"], "confirmed": S["confirmed"], "x": [round(x0, 1), round(x1, 1)], "s": [round(s0, 1), round(s1, 1)],
            "z_path": [round(tg.zp(s0), 1), round(tg.zp(s1), 1)], "w_servo": [round(w_in, 2), round(w_out, 2)], "cover_min_t": round(cov_min, 2),
            "screws": sites, "iface_x": round(sv["x"], 2), "moved_x_mm": round((x0 + x1) / 2 - sv["x"], 1)}
    return fin_cut, keeps, cover, info


def horn_seat_elev(tg: TG, site: dict, hw, part_name: str):
    """승강타 노출 혼 자리 (아랫면 주머니 + 윗면 M3×8 카운터보어), rev3.7 horn_seat 승강타 가지"""
    H = CT.HORN
    c = Vector(*site["centre"])
    pk = float(site["pocket"])
    xs = float(site["screw_x_global"])
    hl, hw_ = H["L"] / 2 + H["clr"], H["W"] / 2 + H["clr"]
    zf = c.Z + pk
    pocket = box(c.X - hl, c.X + hl, c.Y - hw_, c.Y + hw_, c.Z - 12.0, zf)
    mod = box(c.X - hl - 1, c.X + hl + 1, c.Y - hw_ - 1, c.Y + hw_ + 1, c.Z - 12.0, c.Z + 20.0)
    head = (xs, c.Y, tg.zup(xs))
    thick = tg.zup(xs) - tg.zlo(xs)
    through = head[2] - zf + 0.5
    floor = head[2] - zf - C.CBORE_DEPTH
    sid = f"{part_name}-{site['id']}"
    sc = screw_tool(hw, sid, head, tuple(site["screw_dir"]), H["screw"], through, f"{part_name} {site.get('screw_head')} 겉면")
    info = {"id": site["id"], "centre": [round(v, 2) for v in site["centre"]], "pocket": pk, "protrude": site["protrude"],
            "protrude_over_5": bool(site["protrude_over_5"]), "thick_at_screw": round(thick, 2), "screw_head": [round(v, 2) for v in head],
            "floor_under_cbore": round(floor, 2), "thread_engage_in_horn": round(H["screw"] - floor, 2),
            "pocket_x": [round(c.X - hl, 2), round(c.X + hl, 2)]}
    return [pocket, sc], mod, info


def horn_seat_rud(tg: TG, site: dict, hw, part_name: str):
    """방향타 노출 혼 자리 (기운 핀 안쪽 면 주머니 + 바깥 면 M3×8 카운터보어, 나사 = −n)"""
    H = CT.HORN
    c = site["centre"]
    pk = float(site["pocket"])
    xs = float(site["screw_x_global"])
    hl, hw_ = H["L"] / 2 + H["clr"], H["W"] / 2 + H["clr"]
    s_c, w_c = tg.frame_sw(c[1], c[2])
    w_floor = w_c + pk
    pocket = tg.frame_box(s_c - hw_, s_c + hw_, c[0] - hl, c[0] + hl, w_c - 12.0, w_floor)
    mod = tg.frame_box(s_c - hw_ - 1, s_c + hw_ + 1, c[0] - hl - 1, c[0] + hl + 1, -20.0, 20.0)
    hh = float(tg.sec_half(s_c, xs))
    head = tg.fpt(xs, s_c, hh)
    through = hh - w_floor + 0.5
    floor = hh - w_floor - C.CBORE_DEPTH
    sid = f"{part_name}-{site['id']}"
    sc = screw_tool(hw, sid, head, tuple(site["screw_dir"]), H["screw"], through, f"{part_name} {site.get('screw_head')} 겉면")
    info = {"id": site["id"], "centre": [round(v, 2) for v in c], "s_w": [round(s_c, 2), round(w_c, 2)], "pocket": pk,
            "protrude": site["protrude"], "protrude_over_5": bool(site["protrude_over_5"]), "thick_at_screw": round(2 * hh, 2),
            "screw_head": [round(v, 2) for v in head], "floor_under_cbore": round(floor, 2),
            "thread_engage_in_horn": round(H["screw"] - floor, 2), "pocket_x": [round(c[0] - hl, 2), round(c[0] + hl, 2)]}
    return [pocket, sc], mod, info


def rudder_piece(tg: TG, fin_st, notches, hw):
    r = one(fin_st & tg.rudder_tool(nose=True))
    site = next(q for q in CT.horn_sites(tg.g) if q["id"] == "horn_rud_R")
    htools, hmod, hinfo = horn_seat_rud(tg, site, hw, "tail_rudder_R")
    tools = list(notches) + htools + [rud_cyl(tg, tg.x_rr, tg.z_r0 + 3.0, tg.z_r1 + 8.0, tg.d_rr + C.BORE_CLR)]
    s_c, w_c = tg.frame_sw(site["centre"][1], site["centre"][2])
    rb = (tg.d_rr + C.BORE_CLR) / 2
    rod_gap = round(abs(w_c) - float(site["pocket"]) - rb, 2)
    x0 = tg.x_hr(tg.z_r0) + HGAP / 2
    return cut(r, tools), {"horn": {**hinfo, "pocket_floor_to_rod_bore_w": rod_gap}, "horn_mod": hmod,
                           "chord": round(tg.rudC - HGAP / 2, 1), "hinge_x_root": round(x0, 1),
                           "hinge_rod": f"Ø{tg.d_rr:g} 카본 (굽힘 윗면 출구로 넣고 tail_rod_cap2 가 막음)"}


# ------------------------------------------------------------------ 핀 조각
def fin_piece(tg: TG, hw, hw_cov, hw_cap, hw_cap2, lapB, wire_fin):
    t0 = time.time()
    g = tg.g
    # ---- 겉 (개념 tailgen.fin_loft + pod_solid)
    fin_st = tg.fin_straight()
    bend = tg.bend_loft()
    stub = tg.stab_ext(tg.y_joint, tg.T2[0])
    pod = tg.pod_solid()
    oml = fuse(fin_st, [bend, stub, pod])
    if not oml.is_valid:
        raise RuntimeError("핀 조각 겉 (OML) 무효")
    t_oml = time.time() - t0
    print(f"    fin: 겉 {t_oml:.1f}s  {oml.volume / 1000:.1f} cm3", flush=True)
    # ---- 마개 (굽힘 윗면 출구)
    capS = make_cap(tg, oml, "tail_rod_cap_R", tg.x_sp, tg.rod_f["D"], SPAR_CAP_SCREW_DX, hw_cap, hw)
    capR = make_cap(tg, oml, "tail_rod_cap2_R", tg.x_rr, tg.d_rr, RUD_CAP_SCREW_DX, hw_cap2, hw)
    print(f"    fin: 마개 {time.time() - t0:.1f}s", flush=True)
    # ---- 공동 (셸 SKIN)
    z_bt = tg.zB + tg.rB + C.BORE_CLR / 2                         # 붐 구멍 윗면
    z_c0 = z_bt + 1.4                                             # 핀 공동 아래끝 (그 아래는 포드 공동)
    xcl = lambda s: tg.x_te(tg.zp(s)) - BEND_TE_KEEP + 1.0  # noqa: E731
    cav_st = one(tg.off_loft(tg.stations(), SKIN, xcl, slope=True) & box(tg.x_p0 - 50, tg.xs + tg.ch + 50, tg.yb - 120, tg.yb + 60, z_c0, tg.zm + 80))
    cav_st = one(cav_st - dorsal_trim(tg))
    cav_bd = tg.off_loft(tg.bend_stations(), SKIN, xcl)
    cav_fin = one(cav_st.fuse(cav_bd))
    # 토막 공동은 굽힘 공동 0.5 앞에서 끝 (얇은 칸막이). 옛 +1.0 겹침은 앞전에서 0.04 mm² 조각 면을 남겨 거친 메시가 실패 (2026-10-11)
    cav_stub = tg.ext2d(tg.stab_sec_off(SKIN, tg.xe - HGAP / 2), tg.y_joint + END_WALL, tg.T2[0] - 0.5)
    cav_pod, n_pod_sec, pod_k = pod_cavity(tg)
    print(f"    fin: 공동 {time.time() - t0:.1f}s", flush=True)
    # ---- 지킬 곳 (꽉 참)
    keeps = []
    rs, rf = tg.rod_s, tg.rod_f
    rfb = (rf["D"] + C.BORE_CLR) / 2
    z_sp0 = z_bt + 3.0                                            # 핀 스파 아래끝 (기운 끝 원판 가장 낮은 점이 붐 구멍 위 ≥ 1.6)
    s_sp0 = tg.s_of_z(z_sp0 - 2.0)
    # 핀 스파 웹 (기운 30 % 선, 안팎 외피를 잇고 스파를 ±w 에서 물음)
    keeps.append(tg.frame_poly(s_sp0, tg.s1, [[(tg.x_sp(tg.zp(s)) - WEB / 2, -30), (tg.x_sp(tg.zp(s)) + WEB / 2, -30),
                                               (tg.x_sp(tg.zp(s)) + WEB / 2, 30), (tg.x_sp(tg.zp(s)) - WEB / 2, 30)] for s in (s_sp0, tg.s1)]))
    # 수평판 봉 웹 (토막) + 소켓 보스
    s_end = stab_rod_end(tg)
    keeps.append(box(rs["x"] - WEB / 2, rs["x"] + WEB / 2, tg.y_joint - 1, tg.T2[0] + 1, rs["z"] - 20, rs["z"] + 20))
    keeps.append(cyl((rs["x"], tg.y_joint - 1, rs["z"]), (rs["x"], s_end + 1.0, rs["z"]), rs["D"] + C.BORE_CLR + 4.0))
    # 핀 스파 소켓 보스 (아래끝 sockF)
    keeps.append(rud_cyl(tg, tg.x_sp, z_sp0 - 1.0, z_sp0 + rf["socket"] * tg.ca, rf["D"] + C.BORE_CLR + 4.0))
    # 방향타 봉 슬리브 (방향타 위 ~ 출구) + 승강타 봉 소켓 슬리브 (굽힘)
    zr_top = float(capR["exit"][2])
    keeps.append(rud_cyl(tg, tg.x_rr, tg.z_r1, zr_top + 2.0, tg.d_rr + C.BORE_CLR + 2 * SLEEVE))
    y_es = tg.T2[0] + 6.0
    keeps.append(cyl((tg.x_er, tg.T2[0] - 1.0, tg.zm), (tg.x_er, y_es + 1.5, tg.zm), tg.d_er + C.BORE_CLR + 2 * SLEEVE))
    keeps += capS["fin_keep"] + capR["fin_keep"]
    # 승강타 끝면 벽 (굽힘 시작 T2 에서 승강타 칸이 끝남 → 굽힘 공동이 승강타 끝 틈으로 열리지 않게)
    keeps.append(box(tg.xe - HGAP / 2 - END_WALL, tg.xs + tg.ch + 10, tg.y_joint - 1, tg.T2[0] + END_WALL, tg.zm - 30, tg.zm + 30))
    # 방향타 힌지면 벽 (+ 방향타 칸 위·아래 벽) → 핀 뿌리 비틀림 셀 닫힘
    sr0, sr1 = tg.s_of_z(tg.z_r0) - EGAP - END_WALL, tg.s_of_z(tg.z_r1) + EGAP + END_WALL
    keeps.append(tg.frame_poly(sr0, sr1, [[(tg.x_hr(tg.zp(s)) - HGAP / 2 - END_WALL, -40), (tg.x_te(tg.zp(s)) + 10, -40),
                                           (tg.x_te(tg.zp(s)) + 10, 40), (tg.x_hr(tg.zp(s)) - HGAP / 2 - END_WALL, 40)] for s in (sr0, sr1)]))
    # 핀 리브 (핀 축에 수직)
    for zr in FIN_RIBS_Z:
        sr = tg.s_of_z(zr)
        keeps.append(tg.frame_box(sr - RIB / 2, sr + RIB / 2, tg.x_p0, tg.te + 60, -30, 30))
    # 굽힘·토막 x 리브 (간격 8, 굽힘 중심 위 45° 선 바깥 + 토막) — 서보선 통로 x 띠는 비움
    wx = [p[0] for p in wire_fin[:9]]
    wlo, whi = min(wx) - WIRE_D / 2 - 1.0, max(wx) + WIRE_D / 2 + 1.0
    Cy, Cz = tg.Cb
    # 마개 나사 자리 (인서트 보스 · 마개 홈) 둘레 ± 8 도 비움 (리브 면이 보스·홈 면과 0.4 mm 로 겹쳐 불리언이 멈춤 — 2026-10-11 시험)
    cap_x = [float(c_["screw"]["pos"][0]) for c_ in (capS, capR)]
    xr_b = [float(x) for x in np.arange(tg.xs + 4.0, tg.xs + tg.ch - BEND_TE_KEEP, RIB_PITCH)
            if not (wlo - RIB < x < whi + RIB) and all(abs(x - cx) > 8.0 for cx in cap_x)]
    for xr in xr_b:
        poly = [(xr - RIB / 2, tg.y_joint - 1, Cz), (xr - RIB / 2, Cy, Cz), (xr - RIB / 2, Cy + 80, Cz + 80), (xr - RIB / 2, tg.y_joint - 1, Cz + 80)]
        keeps.append(Solid.extrude(poly_face(poly), (RIB, 0, 0)))
    # 포드 위 공동 천장 받침 x 리브 (간격 8)
    z_pr0 = z_bt + 1.0
    x45 = tg.xc + tg.r_le * math.sin(math.radians(45))
    z45 = tg.zc - tg.r_le * math.cos(math.radians(45))
    xr_p = list(np.arange(tg.x_p0 + 3.0 + RIB / 2, tg.te - 8.0, RIB_PITCH))
    for xr in xr_p:
        ztop_r = z45 + 1.0 if xr < x45 + 4.0 else tg.z_pt + 1.0
        keeps.append(box(xr - RIB / 2, xr + RIB / 2, tg.yb - 30, tg.yb + 30, z_pr0, ztop_r))
    # 포드 링 리브 3 (붐 잡음)
    ribs = [tg.x_p0 + 3.0 + RIB_T / 2, 0.5 * (tg.x_p0 + tg.x_tube), tg.x_tube + RIB_T / 2]
    for xr in ribs:
        keeps.append(box(xr - RIB_T / 2, xr + RIB_T / 2, tg.yb - 30, tg.yb + 30, tg.zB - 30, z_c0 + 2))
    psc = IT.pod_screws(g)
    for p in psc:
        keeps.append(cyl((p["pos"][0], tg.yb, p["pos"][2] - 2), (p["pos"][0], tg.yb, tg.zB), 2 * BOSS_R + 2.0))
    keeps += lapB["B_keep"]
    # 방향타 서보 (안쪽 면)
    rcut, rkeep, cover, sinfo = rudder_servo(tg, hw, hw_cov, fin_st)
    keeps += rkeep
    keeps.append(rud_cyl(tg, tg.x_sp, sinfo["z_path"][0] - 2.0, sinfo["z_path"][1] + 2.0, 2 * (rfb + 1.6)))   # 스파 ↔ 서보 주머니 벽
    print(f"    fin: 지킬 곳 {len(keeps)} 개 {time.time() - t0:.1f}s", flush=True)
    cav_raw = {"fin+bend": cav_fin, "stub": cav_stub, "pod": cav_pod}
    cav = [cut_keep_all(c_, keeps) for c_ in (cav_fin, cav_stub, cav_pod)]
    print(f"    fin: 공동 - 지킬 곳 {time.time() - t0:.1f}s", flush=True)
    part = oml
    for i_, c_ in enumerate(cav):
        v_before = C.mesh_props(part)[0]
        v_cav = C.common_volume(part, c_)
        part = cut_fuzzy(part, [c_])
        if not part.is_valid:
            fx = part.fix()
            print("      셸 고침:", fx.is_valid, flush=True)
            if not fx.is_valid:
                raise RuntimeError(f"fin 셸 자르기 실패 (공동 {('fin+bend', 'stub', 'pod')[i_]}): 솔리드 무효, fix 실패")
            part = one(fx)
        v_rm = v_before - C.mesh_props(part)[0]
        print(f"      공동 {i_}: 공동 {v_cav / 1000:.2f} cm3, 빠짐 {v_rm / 1000:.2f} cm3", flush=True)
        if v_rm < 0.9 * v_cav:
            raise RuntimeError(f"fin 셸 자르기 불완전 (공동 {i_}): 빠진 {v_rm / 1000:.2f} < 0.9 × 공동 {v_cav / 1000:.2f} cm3")
    print(f"    fin: 셸 {time.time() - t0:.1f}s  {part.volume / 1000:.1f} cm3", flush=True)
    t_shell = time.time() - t0 - t_oml
    # ---- 방향타 자리, 승강타 칸, 너클, 구멍
    elev_box = box(tg.xe - HGAP / 2, tg.xs + tg.ch + 10, tg.y_joint - 1, tg.y_elev + EGAP, tg.zm - 30, tg.zm + 30)
    part = cut(part, [tg.rudder_tool(nose=False), elev_box])
    tabs, notches = knuckles_rud(tg, fin_st, RUD_KNUCKLE_Z)
    part = fuse(part, tabs)
    print(f"    fin: 방향타 자리·너클 {time.time() - t0:.1f}s", flush=True)
    r_bore = (float(g.boom.OD) + C.BORE_CLR) / 2
    tools = list(rcut) + list(lapB["B_cut"]) + capS["fin_cut"] + capR["fin_cut"]
    tools.append(cyl((tg.x_p0 - 5, tg.yb, tg.zB), (tg.x_tube, tg.yb, tg.zB), 2 * r_bore))       # 붐 구멍 (막힌 끝)
    from shapely.geometry import Polygon as _Pg
    for xr in ribs:                                                                               # 링 리브 붐 구멍 위 티어드롭
        q = r_bore * math.sqrt(0.5)
        xt = xr - RIB_T / 2 - 0.1
        tdp = _Pg([(-q, tg.zB + q), (0.0, tg.zB + r_bore * math.sqrt(2)), (q, tg.zB + q), (0.0, tg.zB)])
        for xx in (xr - RIB_T / 2 - 0.1, xr + RIB_T / 2 + 0.1):
            tdp = tdp.intersection(tg.pod_poly(xx).buffer(-(POD_SKIN + 0.15), join_style=1))
        tdp = biggest(tdp.union(_Pg([(-q, tg.zB + q), (q, tg.zB + q), (0.0, tg.zB)])))
        tdp = tdp.simplify(0.02)
        td = [(xt, tg.yb + py, pz) for py, pz in list(tdp.exterior.coords)[:-1]]
        tools.append(Solid.extrude(poly_face(td), (RIB_T + 0.2, 0, 0)))
    # 핀 스파 (붐 위 소켓 바닥 ~ 굽힘 윗면 출구, 마개가 위끝을 막음)
    tools.append(cyl(tg.axis_pt(tg.x_sp, z_sp0), tuple(capS["exit"] + capS["u"] * 5.0), rf["D"] + C.BORE_CLR))
    tools.append(cyl((rs["x"], tg.y_joint - 1, rs["z"]), (rs["x"], s_end, rs["z"]), rs["D"] + C.BORE_CLR))
    tools.append(cyl(tg.axis_pt(tg.x_rr, tg.z_r0 - EGAP - 1.0), tuple(capR["exit"] + capR["u"] * 5.0), tg.d_rr + C.BORE_CLR))
    tools.append(cyl((tg.x_er, tg.y_elev, tg.zm), (tg.x_er, y_es, tg.zm), tg.d_er + C.BORE_CLR))      # 승강타 봉 바깥 끝 소켓
    for p in psc:
        tools.append(screw_tool(hw, p["id"], p["pos"], p["dir"], p["screw_len"], 6.0, p["head_surface"]))
    # 서보선 통로 (방향타 서보 칸 → 통로 짧은 가지 포함)
    s_mid = 0.5 * (sinfo["s"][0] + sinfo["s"][1])
    w_mid = 0.5 * (sinfo["w_servo"][0] + sinfo["w_servo"][1])
    zp_mid = tg.zp(s_mid)
    zA, zBw = WIRE_Z_SWITCH
    u_mid = WIRE_U_FIN if zp_mid <= zBw else WIRE_U_STAB + (WIRE_U_FIN - WIRE_U_STAB) * (zA - zp_mid) / (zA - zBw)
    w_pt = tg.fpt(tg.x_le(zp_mid) + u_mid * (tg.x_te(zp_mid) - tg.x_le(zp_mid)), s_mid, WIRE_W)
    branch = [tg.fpt(sinfo["x"][1] - 4.0, s_mid, w_mid), w_pt]
    tools.append(polyline_tube(wire_fin, WIRE_D))
    tools.append(polyline_tube(branch, WIRE_D))
    part = cut(part, tools)
    t_all = time.time() - t0
    info = {"pod_ribs_x": [round(x, 1) for x in ribs], "t_oml_s": round(t_oml, 1), "t_shell_s": round(t_shell, 1), "t_total_s": round(t_all, 1),
            "stab_rod_socket": [tg.y_joint, round(s_end, 1)], "stab_rod_socket_len": round(s_end - tg.y_joint, 1),
            "elev_rod_socket_y": [round(tg.y_elev, 1), round(y_es, 1)],
            "rudder_servo": sinfo, "knuckle_z": RUD_KNUCKLE_Z, "pod_sections": len(tg.pod_xs()), "pod_cavity_sections": n_pod_sec,
            "pod_cavity_slope_k_max": pod_k, "bend_ribs_x": [round(x, 1) for x in xr_b], "pod_top_ribs_n": len(xr_p), "fin_ribs_z": FIN_RIBS_Z,
            "spar": {"z0": round(z_sp0, 2), "top": capS["info"]["rod_top"]}, "rod_cap": capS["info"], "rod_cap2": capR["info"],
            "wire_branch": [[round(c_, 1) for c_ in p] for p in branch],
            "_open": [("방향타 서보 자리·팔·푸시로드 홈", bb6(t, 0.5)) for t in rcut]}
    return {"part": part, "oml": oml, "fin_st": fin_st, "notches": notches, "cover": cover, "info": info,
            "capS": capS, "capR": capR, "cav_raw": cav_raw, "z_sp0": z_sp0, "s_end": s_end}


def plug_piece(tg: TG, hw):
    g = tg.g
    rp = (tg.boomID - IT.PLUG_CLR) / 2
    psc = IT.pod_screws(g)
    xs_ = [p["pos"][0] for p in psc]
    parts = [cyl((x - PLUG_BOSS_L / 2, tg.yb, tg.zB), (x + PLUG_BOSS_L / 2, tg.yb, tg.zB), 2 * rp) for x in xs_]
    spine = box(xs_[0], xs_[1], tg.yb - SPINE_T / 2, tg.yb + SPINE_T / 2, tg.zB - SPINE_H / 2, tg.zB + SPINE_H / 2)
    p = fuse(parts[0], parts[1:] + [spine])
    zf = tg.zB - rp + PLUG_FLAT
    tools = [box(xs_[0] - 20, xs_[1] + 20, tg.yb - 20, tg.yb + 20, tg.zB - 30, zf)]
    floors = []
    for q in psc:
        x = q["pos"][0]
        tools.append(insert_tool(hw, (x, tg.yb, zf), (0, 0, 1), f"pod insert ← {q['id']}"))
        z_tip = q["pos"][2] + (tg.zB - tg.rB - q["pos"][2]) + q["screw_len"]
        tools.append(cyl((x, tg.yb, zf + 1), (x, tg.yb, z_tip + 1.5), C.SCREW_D))
        floors.append(round(tg.zB + rp - (z_tip + 1.5), 2))
    return cut(p, tools), {"D": round(2 * rp, 2), "x": [round(xs_[0] - PLUG_BOSS_L / 2, 1), round(xs_[1] + PLUG_BOSS_L / 2, 1)],
                           "flat_z": round(zf, 2), "tip_relief_top_floor": floors}


def bb6(s, m=0.0):
    b = s.bounding_box()
    return (b.min.X - m, b.max.X + m, b.min.Y - m, b.max.Y + m, b.min.Z - m, b.max.Z + m)


def best_rz(shape, lo=-60, hi=60):
    """z 축 회전 (도, 위에서 볼 때 반시계 +) 으로 xy 상자가 가장 작은 각 (대각 배치 허용, REQUIREMENTS 31행)"""
    vs, _ = shape.tessellate(0.2, 0.3)      # 0.5 는 핀 조각 한 면이 메시 실패 (2026-10-11)
    V = np.array([[v.X, v.Y] for v in vs])
    best = None
    for k in range(lo, hi + 1):
        a = math.radians(k)
        xr = V[:, 0] * math.cos(a) - V[:, 1] * math.sin(a)
        yr = V[:, 0] * math.sin(a) + V[:, 1] * math.cos(a)
        m = max(xr.max() - xr.min(), yr.max() - yr.min())
        if best is None or m < best[0] - 1e-9:
            best = (m, k)
    return best[1]


# ------------------------------------------------------------------ 조립
def build(g=None) -> dict:
    g = g or geom.load()
    tg = TG(g)
    t0 = time.time()
    P: dict = {}
    yj = tg.y_joint
    c1 = tg.cuts[2]                                           # 100
    yk = SP.ELEV_KEY_Y                                        # 215
    hw = {k: C.HwLog() for k in ("fin", "covR", "sC", "sR", "covER", "eR", "eoR", "rud", "plug", "cap", "cap2")}
    # 이음: y = +c1 (C → R), y = −c1 (C → L, L 쪽 인서트는 R 의 거울 기록), y = +yj (R → 핀)
    J1 = lap_joint(tg, c1, +1, hw["sC"], hw["sR"], "tail_stab_C", "tail_stab_R")
    J1m = lap_joint(tg, c1, -1, hw["sC"], C.HwLog(), "tail_stab_C", "tail_stab_L")
    J2 = lap_joint(tg, yj, +1, hw["sR"], hw["fin"], "tail_stab_R", "tail_fin_R")
    kC = tuple(SP.ELEV_KNUCKLE_Y["C"])
    kR = tuple(SP.ELEV_KNUCKLE_Y["RL"])
    tabs_c, notch_c = knuckles_y(tg, list(kC) + [-y for y in kC])
    tabs_r, notch_r = knuckles_y(tg, kR)
    s_cut, s_keep, covE, sinfoE, sv_box = elev_servo(tg, hw["sR"], hw["covER"])
    wire = wire_points(tg, sv_box)
    wire_stab = polyline_tube(wire["stab"], WIRE_D)
    sC, mod_sC = stab_piece(tg, -c1, c1, J1["A_cut"] + J1m["A_cut"], J1["A_add"] + J1m["A_add"], J1["A_keep"] + J1m["A_keep"],
                            knuckle_tabs=tabs_c, rib_ys=STAB_RIBS["C"])
    print(f"  stab_C {time.time() - t0:.1f}s", flush=True)
    sR, mod_sR = stab_piece(tg, c1, yj, J1["B_cut"] + J2["A_cut"], J2["A_add"], J1["B_keep"] + J2["A_keep"] + s_keep,
                            extra_cut=s_cut + [wire_stab], knuckle_tabs=tabs_r, rib_ys=STAB_RIBS["R"])
    print(f"  stab_R {time.time() - t0:.1f}s", flush=True)
    F = fin_piece(tg, hw["fin"], hw["covR"], hw["cap"], hw["cap2"], J2, wire["fin"])
    finfo = F["info"]
    print(f"  fin {time.time() - t0:.1f}s  {finfo['t_oml_s']} / {finfo['t_shell_s']} / {finfo['t_total_s']}", flush=True)
    # 승강타 R: 안 (가운데 0.5 .. 215 − JGAP/2, 혼·키 홈, 봉 구멍 |y| 2.0 부터) · 바깥 (215 + JGAP/2 .. y_elev, 키 날)
    sv = IT.servo_sites(g)["elevator_R"]
    hy = sv["horn_y"]
    site_e = next(q for q in CT.horn_sites(g) if q["id"] == "horn_ele_R")
    etools, emod, ehinfo = horn_seat_elev(tg, site_e, hw["eR"], "tail_elev_in_R")
    rb = (tg.d_er + C.BORE_CLR) / 2
    zfl = site_e["centre"][2] + site_e["pocket"]
    ehinfo["pocket_front_minus_rod_bore_aft_x"] = round(ehinfo["pocket_x"][0] - (tg.x_er + rb), 2)
    ehinfo["pocket_floor_to_rod_bore_z"] = round((tg.zm - rb) - zfl, 2)
    kin = [y for y in kC + kR if y < yk]
    kout = [y for y in kR if y > yk]
    _, notch_in = knuckles_y(tg, kin)
    _, notch_out = knuckles_y(tg, kout)
    eI, mod_eI = elev_piece(tg, tg.y_ec, yk - JGAP / 2, notch_in, extra_cut=etools, slot_ends=[(yk - JGAP / 2, -1)],
                            band_ys=kin + [hy], bore_y=(IT.ELEV_BORE_STOP, yk + 1.0))
    mod_eI = list(mod_eI) + [emod]
    eO, mod_eO = elev_piece(tg, yk + JGAP / 2, tg.y_elev, notch_out, blade_end=(yk + JGAP / 2, -1), band_ys=kout)
    kx0, kx1 = key_x(tg)
    einfo = {"horn": ehinfo, "horn_y": hy, "hinge_rod_x": round(tg.x_er, 2), "centre_gap": ECGAP, "bore_stop_y": IT.ELEV_BORE_STOP,
             "pieces_y": [[tg.y_ec, yk - JGAP / 2], [yk + JGAP / 2, tg.y_elev]], "piece_gap": JGAP, "knuckles_in": kin, "knuckles_out": kout,
             "torque_key": {"x": [round(kx0, 1), round(kx1, 1)], "t": KEY_T, "L": KEY_L, "slot_depth": KEY_DEPTH,
                            "thickness_at_key_end": round(tg.zup(kx1) - tg.zlo(kx1), 2),
                            "how": "바깥 조각 안쪽 끝의 날이 안 조각 끝면 홈(앞으로 열림)에 들어감 — 바깥 조각 먼저 너클에 끼우고 안 조각을 −x 로 밀어 넣음"},
             "rod": "반쪽마다 Ø3 D컷 1개 (y 2.5 → T2y + 3), 가운데 끝 막힘 — 두 반쪽은 묶이지 않음 (서보 2)", "hinge_band_mm": BAND}
    print(f"  elev {time.time() - t0:.1f}s", flush=True)
    rud, rinfo = rudder_piece(tg, F["fin_st"], F["notches"], hw["rud"])
    hb = KN_W / 2 + KN_CLR + 5.0
    mod_rud = [rud_cyl(tg, tg.x_rr, zk - hb * tg.ca, zk + hb * tg.ca, tg.d_rr + C.BORE_CLR + 2 * BAND)
               for zk in list(RUD_KNUCKLE_Z) + [IT.servo_sites(g)["rudder"]["horn_z"]]] + [rinfo.pop("horn_mod")]
    plug, pinfo = plug_piece(tg, hw["plug"])
    capS, capR = F["capS"], F["capR"]
    print(f"  rudder/plug {time.time() - t0:.1f}s", flush=True)

    def put(name, shape, h, cons, orient, what, extra=None, mirror_of=None, mods=None, pr=None, profile=None, rz=None, old=None):
        P[name] = dict(shape=shape, hw=h, cons=cons, orientation=orient, rz=rz, mods=mods or [], profile=profile,
                       meta={"what": what, **(extra or {}), **({"mirror_of": mirror_of} if mirror_of else {}),
                             **({"print": pr} if pr else {}), **({"rev37_name": old} if old else {})})

    my = lambda ss: [mirror_y(q) for q in ss]  # noqa: E731
    ORI = {"-Y": Rot(-90, 0, 0), "-Z": Rot(180, 0, 0)}
    cant = math.degrees(tg.a)
    rc = C.LIGHT_RULES
    shell_note = rc["tail_surface"]["note"] + " — 모델이 실제 외피·웹·리브 (질량 = 부피 × ρ). 슬라이서: 벽 2줄, 채움 0 %, 보스는 modifier 100 %."
    vase_note = rc["control_surface"]["note"] + " — 슬라이서: 벽 1줄 0.45, 채움 0 %, 윗/아랫면 0, 혼 보스·힌지 띠·키 modifier 100 %. 스파이럴(vase) 모드는 끈다."
    light_note = rc["block"]["note"]
    fin = F["part"]
    rzR = best_rz(fin)
    sup_fin = ("브림 8. tree 서포트: 굽힘 안쪽 아랫면 (z 235~269, |y| 270~319, 빌드판에서), 토막 바깥 아랫면, 방향타 칸 천장, 너클 탭 아래, 서보 주머니 천장, "
               "포드 붐 구멍 앞 3 mm 윗부분. 닫힌 공동 천장은 리브 간격 8 (오버행 ≤ 4) — 속 서포트 없음")
    put("tail_fin_R", fin, hw["fin"], "shell", "Z", "핀 + 굽힘 + 포드 + 판 토막 (오른쪽, 핀 15° 안쪽 기욺)",
        {"construction": shell_note + " 포드 겉 0.45 + 링 리브 3 (1.2, 티어드롭) + 윗부분 x 리브 0.45 간격 8.",
         **{k: v for k, v in finfo.items() if k not in ("rudder_servo", "_open")}},
        pr={"orient": "Z", "rz_deg": rzR, "brim_mm": 8, "supports": sup_fin}, rz=rzR, old="tail_fin_R")
    put("tail_fin_L", mirror_y(fin), mirror_hw(hw["fin"]), "shell", "Z", "핀 + 굽힘 + 포드 + 판 토막 (왼쪽)",
        {"construction": shell_note}, "tail_fin_R", pr={"orient": "Z", "rz_deg": -rzR, "brim_mm": 8, "supports": sup_fin}, rz=-rzR, old="tail_fin_L")
    st_note = SURF_PROFILE["note"] + f" 봉 둘레 띠 두께 {ROD_COLLAR_T} × 길이 {ROD_COLLAR_L}."
    put("tail_stab_C", sC, hw["sC"], "gyroid", "Y", "수평판 가운데 (혀 양쪽)", {"construction": st_note, "lap": J1["sites"] + J1m["sites"],
        "rod_collar_y": STAB_RIBS["C"]}, mods=mod_sC, profile=SURF_PROFILE, old="tail_stab_2",
        pr={"orient": "Y", "brim_mm": 8, "supports": "양끝 모두 혀라 혀(−y) 쪽이 바닥: 끝면(−y 100) 아래 11 mm 서포트, 너클 탭 아래"})
    put("tail_stab_R", sR, hw["sR"], "gyroid", "Y", "수평판 오른쪽 (홈 ← C, 혀 → 핀 토막, 승강타 서보 R + 서보선 통로)",
        {"construction": st_note, "lap": J2["sites"], "rod_collar_y": STAB_RIBS["R"], "servo": sinfoE,
         "wire": [[round(c_, 1) for c_ in p] for p in wire["stab"]]}, mods=mod_sR, profile=SURF_PROFILE, old="tail_stab_3",
        pr={"orient": "Y", "brim_mm": 8, "supports": "홈 쪽 끝면(y 100)이 바닥, 서보 주머니 천장, 너클 탭 아래"})
    put("tail_stab_L", mirror_y(sR), mirror_hw(hw["sR"]), "gyroid", ORI["-Y"], "수평판 왼쪽", {"construction": st_note}, "tail_stab_R",
        mods=my(mod_sR), profile=SURF_PROFILE, old="tail_stab_1",
        pr={"orient": "-Y", "brim_mm": 8, "supports": "홈 쪽 끝면(y −100)이 바닥, 서보 주머니 천장, 너클 탭 아래"})
    put("tail_elev_in_R", eI, hw["eR"], "vase", "Y", "승강타 안 오른쪽 (노출 혼 주머니 + 윗면 M3×8, 바깥 끝 키 홈, 가운데 끝 봉 막힘)",
        {"construction": vase_note, **einfo}, mods=mod_eI,
        pr={"orient": "Y", "brim_mm": 8, "supports": "없음 (가운데 끝면이 바닥)"})
    put("tail_elev_in_L", mirror_y(eI), mirror_hw(hw["eR"]), "vase", ORI["-Y"], "승강타 안 왼쪽", {"construction": vase_note}, "tail_elev_in_R",
        mods=my(mod_eI), pr={"orient": "-Y", "brim_mm": 8, "supports": "없음 (가운데 끝면이 바닥)"})
    put("tail_elev_out_R", eO, C.HwLog(), "vase", ORI["-Y"], "승강타 바깥 오른쪽 (안쪽 끝 키 날)", {"construction": vase_note}, mods=mod_eO,
        pr={"orient": "-Y", "brim_mm": 8, "supports": "없음 (키 날이 위)"})
    put("tail_elev_out_L", mirror_y(eO), C.HwLog(), "vase", "Y", "승강타 바깥 왼쪽 (안쪽 끝 키 날)", {"construction": vase_note}, "tail_elev_out_R",
        mods=my(mod_eO), pr={"orient": "Y", "brim_mm": 8, "supports": "없음 (키 날이 위)"})
    put("tail_rudder_R", rud, hw["rud"], "vase", Rot(-cant, 0, 0), "방향타 오른쪽 (기운 핀, 안쪽 면 노출 혼 주머니 + 바깥 면 M3×8)",
        {"construction": vase_note, **rinfo}, mods=mod_rud, old="tail_rudder_R",
        pr={"orient": f"x 축 {-cant:g}° (스팬 세움)", "brim_mm": 8, "supports": "너클 홈 천장, 혼 주머니 천장 (브리지)"})
    put("tail_rudder_L", mirror_y(rud), mirror_hw(hw["rud"]), "vase", Rot(cant, 0, 0), "방향타 왼쪽", {"construction": vase_note}, "tail_rudder_R",
        mods=my(mod_rud), old="tail_rudder_L", pr={"orient": f"x 축 {cant:g}° (스팬 세움)", "brim_mm": 8, "supports": "너클 홈 천장, 혼 주머니 천장"})
    put("tail_boom_plug_R", plug, hw["plug"], "gyroid", "Z", "붐 속 플러그 (인서트 보스 2 + 등뼈)", {"construction": light_note, **pinfo},
        old="tail_boom_plug_R", pr={"orient": "Z", "brim_mm": 0, "supports": "없음 (평면 바닥)"})
    put("tail_boom_plug_L", mirror_y(plug), mirror_hw(hw["plug"]), "gyroid", "Z", "붐 속 플러그 왼쪽", {"construction": light_note}, "tail_boom_plug_R",
        old="tail_boom_plug_L", pr={"orient": "Z", "brim_mm": 0, "supports": "없음 (평면 바닥)"})
    put("tail_servo_cover_ER", covE, hw["covER"], "gyroid", ORI["-Z"], "승강타 서보 덮개 오른쪽 (아랫면과 같은 면)", {"construction": light_note, **sinfoE},
        old="tail_servo_cover_E", pr={"orient": "-Z", "brim_mm": 0, "supports": "없음 (평평한 안쪽 면이 바닥)"})
    put("tail_servo_cover_EL", mirror_y(covE), mirror_hw(hw["covER"]), "gyroid", ORI["-Z"], "승강타 서보 덮개 왼쪽", {"construction": light_note},
        "tail_servo_cover_ER", pr={"orient": "-Z", "brim_mm": 0, "supports": "없음 (평평한 안쪽 면이 바닥)"})
    put("tail_servo_cover_R", F["cover"], hw["covR"], "gyroid", Rot(-90 - cant, 0, 0), "방향타 서보 덮개 오른쪽 (기운 핀 안쪽 면과 같은 면)",
        {"construction": light_note, **finfo["rudder_servo"]}, old="tail_servo_cover_R",
        pr={"orient": f"x 축 {-90 - cant:g}° (평평한 안쪽 면이 바닥)", "brim_mm": 0, "supports": "없음"})
    put("tail_servo_cover_L", mirror_y(F["cover"]), mirror_hw(hw["covR"]), "gyroid", Rot(90 + cant, 0, 0), "방향타 서보 덮개 왼쪽",
        {"construction": light_note}, "tail_servo_cover_R", old="tail_servo_cover_L",
        pr={"orient": f"x 축 {90 + cant:g}°", "brim_mm": 0, "supports": "없음"})
    for nm, cp, h_ in (("tail_rod_cap_R", capS, hw["cap"]), ("tail_rod_cap2_R", capR, hw["cap2"])):
        ph = math.degrees(cp["psi"])
        what = "핀 스파 위끝 마개 (굽힘 윗면과 같은 면)" if nm == "tail_rod_cap_R" else "방향타 힌지봉 위끝 마개 (굽힘 윗면과 같은 면)"
        put(nm, cp["cap"], h_, "gyroid", Rot(-90 - ph, 0, 0), what, {"construction": light_note, **cp["info"]},
            old=("tail_rod_cap_R" if nm == "tail_rod_cap_R" else None),
            pr={"orient": f"겉면 아래 (x 축 {-90 - ph:.1f}°)", "brim_mm": 0, "supports": "≤ 2 mm (휜 겉면 양끝)"})
        nl = nm.replace("_R", "_L")
        put(nl, mirror_y(cp["cap"]), mirror_hw(h_), "gyroid", Rot(90 + ph, 0, 0), what.replace("마개", "마개 왼쪽"), {"construction": light_note}, nm,
            old=("tail_rod_cap_L" if nm == "tail_rod_cap_R" else None), pr={"orient": f"겉면 아래 (x 축 {90 + ph:.1f}°)", "brim_mm": 0, "supports": "≤ 2 mm"})
    # 참조 (카본·붐)
    rs, rf = tg.rod_s, tg.rod_f
    s_end = F["s_end"]
    ye = tg.T2[0] + IT.ELEV_ROD_OUT
    sd_ = g.tail.get("stabSp") or {}
    refs = {"tail_ref_stab_rod": (C.ref_tube((rs["x"], -s_end + 0.5, rs["z"]), (rs["x"], s_end - 0.5, rs["z"]), rs["D"], float(sd_.get("d") or 0) or None),
                                  f"카본 Ø{rs['D']:g} × {2 * s_end - 1:.0f} (수평판 봉, 양쪽 핀 소켓)")}
    for sd, s in (("R", 1), ("L", -1)):
        refs[f"tail_ref_elev_rod_{sd}"] = (one(C.ref_tube((tg.x_er, s * (IT.ELEV_ROD_IN), tg.zm), (tg.x_er, s * ye, tg.zm), tg.d_er)
                                               - box(tg.x_er - 3, tg.x_er + 3, -BIG, BIG, tg.zm + 1.0, tg.zm + 3)),
                                           f"카본 봉 Ø{tg.d_er:g} D컷 × {ye - IT.ELEV_ROD_IN:.1f} — 승강타 {sd} 힌지 (가운데 끝 벽 ~ 핀 소켓, 반쪽마다 1)")
        sp0 = np.array(tg.axis_pt(tg.x_sp, F["z_sp0"] + 0.1))
        sp1 = np.array(capS["rod_top"]) if capS["rod_top"] is not None else np.array(capS["exit"]) - capS["u"] * 3.0
        rr0 = np.array(tg.axis_pt(tg.x_rr, tg.z_r0 + 3.5))
        rr1 = np.array(capR["rod_top"]) if capR["rod_top"] is not None else np.array(capR["exit"]) - capR["u"] * 3.0
        m = np.array([1, s, 1])
        refs[f"tail_ref_fin_spar_{sd}"] = (C.ref_tube(tuple(sp0 * m), tuple(sp1 * m), rf["D"], float(g.tail.finSp.d) or None),
                                           f"카본 튜브 Ø{rf['D']:g} × {np.linalg.norm(sp1 - sp0):.0f} (핀 스파, 기운 30 % 선, 소켓 바닥 ~ 마개)")
        refs[f"tail_ref_rud_rod_{sd}"] = (C.ref_tube(tuple(rr0 * m), tuple(rr1 * m), tg.d_rr),
                                          f"카본 봉 Ø{tg.d_rr:g} × {np.linalg.norm(rr1 - rr0):.0f} (방향타 힌지, 마개 2 가 막음)")
        refs[f"tail_ref_boom_end_{sd}"] = (C.ref_tube((tg.x_p0 - 20, s * tg.yb, tg.zB), (tg.x_tube - 0.2, s * tg.yb, tg.zB),
                                                      float(g.boom.OD), tg.boomID), f"붐 끝 x {tg.x_p0 - 20:.0f}..{tg.x_tube:.1f}")
    P["_refs"] = refs
    # 설계된 겉면 열림 (skin_check) — 오른쪽 기준 (x0, x1, y0, y1, z0, z1)
    rbE = tg.x_er + tg.d_er / 2 + 0.1 + 1.0 + KN_CLR + 0.5
    rbR = max(tg.x_rr(z) for z in (tg.z_r0, tg.z_r1)) + tg.d_rr / 2 + 0.1 + 1.0 + KN_CLR + 0.5
    xh_min = min(tg.x_hr(z) for z in (tg.z_r0, tg.z_r1)) - HGAP / 2 - 0.3
    yR0, yR1 = tg.fin_y(tg.z_r1) - 20, tg.fin_y(tg.z_r0) + 20
    r_bore = (float(g.boom.OD) + C.BORE_CLR) / 2
    op = [("승강타 힌지 틈·V 홈·너클 홈", (tg.xe - HGAP / 2 - 0.3, rbE, -BIG, tg.y_elev + EGAP + 0.3, -BIG, BIG)),
          ("방향타 힌지 틈·V 홈·너클 홈", (xh_min, rbR, yR0, yR1, tg.z_r0 - EGAP - 3.5, tg.z_r1 + EGAP + 3.5)),
          ("승강타 끝 틈 (핀 쪽)", (tg.xe - HGAP / 2 - 0.3, BIG, tg.y_elev - 0.3, tg.y_elev + EGAP + 0.3, -BIG, BIG)),
          ("방향타 아래 끝 틈", (xh_min, BIG, yR0, yR1, tg.z_r0 - EGAP - 3.5, tg.z_r0 + 3.5)),
          ("방향타 위 끝 틈", (xh_min, BIG, yR0, yR1, tg.z_r1 - 3.5, tg.z_r1 + EGAP + 3.5)),
          ("승강타 조각 사이 틈", (tg.xe, BIG, yk - JGAP / 2 - 0.3, yk + JGAP / 2 + 0.3, -BIG, BIG)),
          ("승강타 가운데 틈", (tg.xe, BIG, -tg.y_ec - 0.3, tg.y_ec + 0.3, -BIG, BIG)),
          ("붐 구멍 (포드 앞)", (-BIG, tg.x_p0 + 3.5, tg.yb - r_bore - 0.5, tg.yb + r_bore + 0.5, tg.zB - r_bore - 0.5, tg.zB + r_bore + 0.5)),
          ("봉 마개 둘레", bb6(capS["cap"], 0.6)), ("방향타 봉 마개 둘레", bb6(capR["cap"], 0.6)),
          ("승강타 서보 덮개 둘레", bb6(covE, 0.6)), ("방향타 서보 덮개 둘레", bb6(F["cover"], 0.6))]
    op += [("승강타 서보 자리·팔·푸시로드 홈", bb6(t, 0.5)) for t in s_cut]
    op += finfo.pop("_open")
    op += [("수평판 이음 홈", bb6(t, 0.5)) for t in J1["B_cut"] + J2["B_cut"] if t is not None]
    hl_, hw2_ = CT.HORN["L"] / 2 + CT.HORN["clr"] + 0.5, CT.HORN["W"] / 2 + CT.HORN["clr"] + 0.5
    for site in CT.horn_sites(g):
        if site["id"] == "horn_ele_R":
            c_, pk_ = site["centre"], float(site["pocket"])
            op.append((f"혼 주머니 {site['id']}", (c_[0] - hl_, c_[0] + hl_, c_[1] - hw2_, c_[1] + hw2_, c_[2] - 2.0, c_[2] + pk_ + 0.5)))
        elif site["id"] == "horn_rud_R":
            c_ = site["centre"]
            r_ = max(hl_, hw2_) + 3.5
            op.append((f"혼 주머니 {site['id']}", (c_[0] - hl_, c_[0] + hl_, c_[1] - r_, c_[1] + r_, c_[2] - r_, c_[2] + r_)))
    rcb = C.CBORE_D / 2 + 0.5
    for k_, h_ in hw.items():
        for it in h_.items:
            if it["kind"] == "screw":
                q = it["pos"]
                op.append((f"나사 카운터보어 {it.get('id')}", (q[0] - rcb, q[0] + rcb, q[1] - rcb, q[1] + rcb, q[2] - rcb, q[2] + rcb)))
    P["_info"] = {"tg": tg, "openings": op, "t_build_s": round(time.time() - t0, 1), "elev": einfo, "rudder": rinfo, "plug": pinfo,
                  "fin": finfo, "servo_E": sinfoE, "lap": J1["sites"] + J1m["sites"] + J2["sites"], "wire": wire,
                  "cav_raw": F["cav_raw"], "fin_oml": F["oml"]}
    return P


# ------------------------------------------------------------------ 검사
def oml_solid(tg: TG, d=0.0):
    """꼬리 오른쪽 이론 외형 (핀 + 굽힘 + 포드 + 수평판 y ≥ 0) 을 안으로 d 줄인 솔리드 (skin_check 용)"""
    if d == 0:
        fin, bend, pod = tg.fin_straight(), tg.bend_loft(), tg.pod_solid()
        st = tg.stab_ext(0.0, tg.T2[0])
    else:
        fin = tg.off_loft(tg.stations(), d)
        bend = tg.off_loft(tg.bend_stations(), d)
        ws = []
        for x in tg.pod_xs():
            if x > tg.te - 3.0:
                continue
            yc = tg.pod_dims(float(x))[4]
            ws.append(spline_wire([(float(x), tg.yb + yc + py, pz) for py, pz in offset_pts(sym_pts(tg.pod_poly(float(x)), N_SEC), d)]))
        pod = Solid.make_loft(ws, ruled=False)
        st = tg.ext2d(tg.stab_sec_off(d), 0.0, tg.T2[0])
    return one(fin.fuse(pod, bend, st).clean())


SKIN_PROBE = (0.1, 0.3)


def _right_names(P):
    return [k for k in P if not k.startswith("_") and "mirror_of" not in P[k]["meta"] and "plug" not in k]


def skin_check(P: dict) -> dict:
    """이론 겉면 안쪽 0.1~0.3 mm 층에서 오른쪽 꼬리 파트들이 채우지 않는 곳 = 겉면 열림 (설계된 열림 밖이면 '뚫림')"""
    tg = P["_info"]["tg"]
    t0 = time.time()
    # rev3.8: 단면 안에서 줄인 외형 (oml_solid d > 0) 은 등지느러미 아래끝에서 실제 겉 외형 밖으로 나감 (2026-10-11: 층 점 83 개 중 8 개가 겉 밖
    # → 거짓 '뚫림' 1.3 mm³) → 층을 겉 외형 (d = 0) 안으로 자름. 검사 기준은 그대로 (층 안에서 파트가 채우지 않는 곳 = 열림).
    lay = (oml_solid(tg, SKIN_PROBE[0]) - oml_solid(tg, SKIN_PROBE[1])) & oml_solid(tg, 0.0)
    miss = lay
    for k in _right_names(P):
        if _bb_hit(miss, P[k]["shape"]):
            miss = miss - P[k]["shape"]
    sols = [s for s in (miss.solids() if miss is not None else []) if s.volume > 0.02]
    op = P["_info"]["openings"]
    holes, known, known_v = [], {}, {}
    for s in sols:
        c = s.center()
        lab = next((n for n, b in op if b[0] <= c.X <= b[1] and b[2] <= c.Y <= b[3] and b[4] <= c.Z <= b[5]), None)
        if lab is None:
            holes.append({"vol_mm3": round(s.volume, 3), "bbox": [round(v, 1) for v in bb6(s)]})
        else:
            kk = lab.split(" tail_")[0]
            known[kk] = known.get(kk, 0) + 1
            known_v[kk] = round(known_v.get(kk, 0.0) + s.volume, 3)
    return {"probe_mm": list(SKIN_PROBE), "layer_vol_mm3": round(lay.volume, 1), "n_open": len(sols), "designed": known,
            "designed_vol_mm3": known_v, "unexpected": holes, "ok": not holes, "not_checked": "왼쪽 파트 (거울), 붐 플러그 (붐 속)",
            "t_s": round(time.time() - t0, 1)}


SKIN_MIN = 0.42


def skin_thick_check(P: dict, tol=0.005, n_exact=2000) -> dict:
    """핀·포드·토막 공동 (지킬 곳 빼기 전) 겉면 ↔ 오른쪽 이론 겉면 최소 거리 ≥ SKIN_MIN (rev3.3 리뷰 D5 방식)"""
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from scipy.spatial import cKDTree
    t0 = time.time()
    oml = P["_info"]["fin_oml"]
    shell = oml.shells()[0].wrapped
    vo, _ = oml.tessellate(tol, 0.05)
    kd = cKDTree(np.array([[v.X, v.Y, v.Z] for v in vo]))
    of = [(f, f.bounding_box()) for f in oml.faces()]
    out = {}
    for nm, cav in P["_info"]["cav_raw"].items():
        vs, _ = cav.tessellate(tol, 0.05)
        V = np.array([[v.X, v.Y, v.Z] for v in vs])
        d, _ = kd.query(V)
        best = (1e9, None)
        n_lt = 0
        for i in np.argsort(d)[:n_exact]:
            e = BRepExtrema_DistShapeShape(Vertex(*V[i]).wrapped, shell)
            e.Perform()
            if e.IsDone():
                n_lt += e.Value() < SKIN_MIN
                if e.Value() < best[0]:
                    best = (e.Value(), [round(float(q), 1) for q in V[i]])
        v_best = best[0]
        for cf in cav.faces():
            cb = cf.bounding_box()
            for f, b in of:
                gap = max(cb.min.X - b.max.X, b.min.X - cb.max.X, cb.min.Y - b.max.Y, b.min.Y - cb.max.Y, cb.min.Z - b.max.Z, b.min.Z - cb.max.Z)
                if gap > best[0] or gap > 2.0:
                    continue
                e = BRepExtrema_DistShapeShape(cf.wrapped, f.wrapped)
                e.Perform()
                if e.IsDone() and e.Value() < best[0]:
                    q = e.PointOnShape1(1)
                    best = (e.Value(), [round(q.X(), 1), round(q.Y(), 1), round(q.Z(), 1)])
        out[nm] = {"min_mm": round(best[0], 4), "at": best[1], "min_pts_mm": round(v_best, 4), "n_pts": int(len(V)), "n_pts_lt_limit": int(n_lt)}
    ok = all(v["min_mm"] >= SKIN_MIN for v in out.values())
    return {"limit_mm": SKIN_MIN, "cavities": out, "ok": ok, "t_s": round(time.time() - t0, 1),
            "how": f"min(공동 메시 꼭짓점 (tol {tol}, KD 로 가까운 {n_exact} 점) ↔ 핀 조각 겉 셸, 공동 면 ↔ 겉 면) BRepExtrema"}


def face_types(shape) -> dict:
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_SurfaceType
    names = {getattr(GeomAbs_SurfaceType, k): k.replace("GeomAbs_", "") for k in dir(GeomAbs_SurfaceType) if k.startswith("GeomAbs_")}
    out = {}
    for f in shape.faces():
        t = names.get(BRepAdaptor_Surface(f.wrapped).GetType(), "?")
        out[t] = out.get(t, 0) + 1
    return out


def check(name, shape) -> dict:
    from OCP.BRep import BRep_Tool
    sol = shape.solids() if hasattr(shape, "solids") else [shape]
    closed = all(BRep_Tool.IsClosed_s(sh.wrapped) for so in sol for sh in so.shells())
    return {"name": name, "valid": bool(shape.is_valid), "n_solids": len(sol), "closed": closed,
            "vol_cm3": round(shape.volume / 1000, 2)}


def _bb_hit(a, b, m=0.0):
    A, B = a.bounding_box(), b.bounding_box()
    return all(A.min.to_tuple()[i] - m <= B.max.to_tuple()[i] and B.min.to_tuple()[i] - m <= A.max.to_tuple()[i] for i in range(3))


def interference(P: dict, lim=0.5) -> list:
    items = [(k, v["shape"]) for k, v in P.items() if not k.startswith("_")]
    items += [(k, s) for k, (s, _) in P["_refs"].items()]
    bad = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            (na, a), (nb, b) = items[i], items[j]
            if na.startswith("tail_ref") and nb.startswith("tail_ref"):
                continue
            if not _bb_hit(a, b):
                continue
            try:
                q = a & b
                v = sum(z.volume for z in q.solids()) if q is not None else 0.0
            except Exception as ex:  # noqa: BLE001
                v = -1.0
                print("   간섭 계산 실패", na, nb, ex)
            if v > lim or v < 0:
                bad.append((na, nb, round(v, 2)))
    return bad


def oml_check(P: dict, env) -> dict:
    res = {}
    for k in _right_names(P):
        try:
            q = P[k]["shape"] - env
            vol = sum(s.volume for s in q.solids()) if q is not None else 0.0
        except Exception as ex:  # noqa: BLE001
            vol = -1.0
            print("   OML 계산 실패", k, ex)
        res[k] = round(vol, 2)
    return res


def inserts_ok(P: dict) -> list:
    out = []
    for k in _right_names(P):
        v = P[k]
        for it in v["hw"].items:
            if it["kind"] != "insert":
                continue
            ok = C.insert_wall_ok(v["shape"], it["pos"], it["dir"], wall=2.0)
            out.append((k, it.get("label"), ok))
    return out


ROD_WALL_MIN = 0.9
HORN_SWEEP_DEG = (-30.0, -25.0, -15.0, 0.0, 15.0, 25.0, 30.0)
SURF_SWEEP_DEG = (-30.0, -15.0, 15.0, 30.0)


def _rect_circle_gap(u0, u1, v0, v1, cu, cv, r) -> float:
    du = max(u0 - cu, 0.0, cu - u1)
    dv = max(v0 - cv, 0.0, cv - v1)
    if du == 0.0 and dv == 0.0:
        return -r - min(cu - u0, u1 - cu, cv - v0, v1 - cv)
    return math.hypot(du, dv) - r


def _sweep(fixed, mover, axis, angles):
    out = []
    for a in angles:
        hr = mover.rotate(axis, a)
        # 먼저 최소 거리 (BRepExtrema). 떨어져 있으면 겹침 0. 불리언 교집합은 닿을 때만 —
        # 떨어진 조종면을 통째로 '안' 으로 분류하는 일이 있음 (2026-10-11 방향타 −30°: 교집합 = 방향타 전체 35.6 cm³, 거리로 보면 떨어짐)
        try:
            d = fixed.distance_to(hr)
        except Exception:  # noqa: BLE001
            d = -1.0
        if d > 1e-3:
            v = 0.0
        else:
            try:
                q = fixed & hr
                v = sum(z.volume for z in q.solids()) if q is not None else 0.0
            except Exception:  # noqa: BLE001
                v = -1.0
            d = 0.0 if d >= 0 else d
        out.append({"deg": a, "overlap_mm3": round(v, 2), "gap_mm": round(d, 2)})
    return out


def horn_checks(P: dict) -> dict:
    """(1) 혼 주머니 ↔ 힌지봉 구멍 벽 (≥ 0.9), (2) 혼 몸통을 힌지봉 축 둘레로 ±30° 돌려 고정면과 겹침 (승강타 R → tail_stab_R, 방향타 R → tail_fin_R)"""
    tg = P["_info"]["tg"]
    H = CT.HORN
    hh = H["pocket"] + H["protrude"]
    hl = H["L"] / 2 + H["clr"]
    sites = {q["id"]: q for q in CT.horn_sites(tg.g)}
    out = {"rod_wall_min": ROD_WALL_MIN, "sweep_deg": list(HORN_SWEEP_DEG)}
    # 승강타 R (x–z 단면)
    s = sites["horn_ele_R"]
    c, pk = s["centre"], float(s["pocket"])
    rb = (tg.d_er + C.BORE_CLR) / 2
    wall = _rect_circle_gap(c[0] - hl, c[0] + hl, c[2] - 12.0, c[2] + pk, tg.x_er, tg.zm, rb)
    zb = c[2] + pk
    horn = box(c[0] - H["L"] / 2, c[0] + H["L"] / 2, c[1] - H["W"] / 2, c[1] + H["W"] / 2, zb - hh, zb)
    sw = _sweep(P["tail_stab_R"]["shape"], horn, Axis((tg.x_er, 0, tg.zm), (0, 1, 0)), HORN_SWEEP_DEG)
    out["horn_ele_R"] = {"pocket_to_rod_bore_wall": round(wall, 2), "wall_ok": wall >= ROD_WALL_MIN - 1e-9, "protrude": s["protrude"],
                         "pocket": pk, "sweep_vs": "tail_stab_R", "sweep": sw, "sweep_ok": all(0 <= w["overlap_mm3"] <= 0.5 for w in sw)}
    # 방향타 R (기운 핀 (x, s, w) 단면)
    s = sites["horn_rud_R"]
    c, pk = s["centre"], float(s["pocket"])
    s_c, w_c = tg.frame_sw(c[1], c[2])
    rb = (tg.d_rr + C.BORE_CLR) / 2
    zc_ = tg.zp(s_c)
    wall = _rect_circle_gap(c[0] - hl, c[0] + hl, w_c - 12.0, w_c + pk, tg.x_rr(zc_), 0.0, rb)
    hw_ = H["W"] / 2
    horn = tg.frame_box(s_c - hw_, s_c + hw_, c[0] - H["L"] / 2, c[0] + H["L"] / 2, w_c + pk - hh, w_c + pk)
    pa, pb = tg.axis_pt(tg.x_rr, 100.0), tg.axis_pt(tg.x_rr, 200.0)
    ax = Axis(pa, tuple(np.subtract(pb, pa)))
    sw = _sweep(P["tail_fin_R"]["shape"], horn, ax, HORN_SWEEP_DEG)
    out["horn_rud_R"] = {"pocket_to_rod_bore_wall": round(wall, 2), "wall_ok": wall >= ROD_WALL_MIN - 1e-9, "protrude": s["protrude"],
                         "pocket": pk, "sweep_vs": "tail_fin_R", "sweep": sw, "sweep_ok": all(0 <= w["overlap_mm3"] <= 0.5 for w in sw)}
    out["ok"] = all(out[k]["wall_ok"] and out[k]["sweep_ok"] for k in ("horn_ele_R", "horn_rud_R"))
    return out


def surface_sweep_check(P: dict) -> dict:
    """계획서 A-5 horn_checks: 조종면 회전 범위 (45° V 앞) — 조종면을 힌지봉 축 둘레로 ±15·30° 돌려 고정 조각과 겹침 ≤ 0.5 mm³"""
    tg = P["_info"]["tg"]
    axE = Axis((tg.x_er, 0, tg.zm), (0, 1, 0))
    pa, pb = tg.axis_pt(tg.x_rr, 100.0), tg.axis_pt(tg.x_rr, 200.0)
    axR = Axis(pa, tuple(np.subtract(pb, pa)))
    jobs = [("tail_elev_in_R", ("tail_stab_C", "tail_stab_R"), axE), ("tail_elev_out_R", ("tail_stab_R", "tail_fin_R"), axE),
            ("tail_rudder_R", ("tail_fin_R",), axR)]
    out = {"deg": list(SURF_SWEEP_DEG)}
    ok = True
    for mv, fixed, ax in jobs:
        for fx in fixed:
            sw = _sweep(P[fx]["shape"], P[mv]["shape"], ax, SURF_SWEEP_DEG)
            good = all(0 <= w["overlap_mm3"] <= 0.5 for w in sw)
            out[f"{mv} vs {fx}"] = {"sweep": sw, "ok": good}
            ok &= good
    out["ok"] = ok
    return out


def modifier_shape(v):
    tools = []
    for it in v["hw"].items:
        p, a = Vector(*it["pos"]), Vector(*it["dir"])
        if it["kind"] == "screw":
            L = (it.get("counterbore") or [0, 0])[1] + (it.get("length") or 0) + 0.5
        elif it["kind"] == "insert":
            L = C.INSERT_DEPTH + 1.5
        else:
            continue
        tools.append(cyl(p - a * 0.5, p + a * L, C.MOD_D))
    tools += list(v.get("mods") or [])
    if not tools:
        return None
    m = tools[0].fuse(*tools[1:]) if len(tools) > 1 else tools[0]
    try:
        r = v["shape"] & m
    except Exception:  # noqa: BLE001
        return None
    return r if r is not None and r.volume > 1.0 else None


def vol_props(tg: TG):
    """꼬리 체적계수 (geom) + CAD 수평판 시위·폭 다시 계산"""
    g = tg.g
    S, c = float(g.wing.b) * float(g.wing.cr), float(g.wing.cr)
    lh = tg.xs + 0.25 * tg.ch - (float(g.wing.xLE) + 0.25 * c)
    Bfc = 2 * tg.yI
    T = g.tail
    return {"Vh_cad": round(Bfc * tg.ch * lh / (S * c), 4), "Vh_geom": round(float(T.Vh), 4), "VhRef": round(float(T.VhRef), 4),
            "Vh_ok": float(T.Vh) >= float(T.VhRef) - 1e-9, "VvCos2_geom": round(float(T.VvCos2), 4), "VvT": float(T.VvT),
            "Vv_ok": float(T.VvCos2) >= float(T.VvT) - 1e-9, "lh": round(lh, 1), "Bfc_cad": round(Bfc, 1), "ch": tg.ch}


def clearance_check(P: dict) -> dict:
    """뒤 리프트 원판 3D 최소 틈 (≥ 39.0, rev3.7), 푸셔 끝 ↔ 수평판 아랫면 (≥ 69.6), 핀 아래 향 면 (z 150 위 45° 넘음 ≤ 81 cm²) — 개념 check.py 식"""
    tg = P["_info"]["tg"]
    g = tg.g
    L, PU = g.lift, g.push
    pts = []
    for k in ("tail_fin_R", "tail_stab_R", "tail_stab_C"):
        vs, _ = P[k]["shape"].tessellate(0.2, 0.2)
        pts.append(np.array([[v.X, v.Y, v.Z] for v in vs]))
    V = np.concatenate(pts)
    best = (1e9, None)
    for sgn in (1, -1):
        dx, dy = V[:, 0] - float(L.xr), V[:, 1] - sgn * tg.yb
        r = np.hypot(dx, dy)
        dz = V[:, 2] - float(L.zProp)
        dd = np.where(r <= float(L.R), np.abs(dz), np.hypot(r - float(L.R), dz))
        i = int(np.argmin(dd))
        if dd[i] < best[0]:
            best = (float(dd[i]), V[i].round(1).tolist())
    tip = float(PU.z) + float(PU.R)
    hor = V[(V[:, 2] > 200) & (np.abs(V[:, 1]) < tg.T2[0])]
    z_under = float(hor[:, 2].min())
    wake = tip + 20 + (tg.xs - float(PU.x)) * math.tan(math.radians(6))
    vt, tt = P["_info"]["fin_oml"].tessellate(0.1, 0.2)
    Vt = np.array([[v.X, v.Y, v.Z] for v in vt])
    Tt = Vt[np.array(tt)]
    n = np.cross(Tt[:, 1] - Tt[:, 0], Tt[:, 2] - Tt[:, 0])
    if float(np.einsum("ij,ij->i", Tt[:, 0], n).sum()) < 0:
        n = -n
    a = np.linalg.norm(n, axis=1) / 2
    nz = n[:, 2] / np.maximum(2 * a, 1e-12)
    up = Tt.mean(1)[:, 2] > 150.0
    o45 = float(a[up & (nz < -math.cos(math.radians(45)))].sum()) / 100
    return {"rear_disk_3D_min_gap": round(best[0], 1), "at": best[1], "disk_ok": best[0] >= 39.0 - 0.05,
            "stab_under_above_pusher_tip": round(z_under - tip, 1), "pusher_ok": z_under - tip >= 69.6,
            "pusher_wake_margin_at_stab_LE": round(z_under - wake, 1), "wake_ok": z_under >= wake,
            "fin_overhang_over45_above_z150_cm2": round(o45, 1), "overhang_ok": o45 <= 81.0,
            "note": "rev3.7 기준: 원판 틈 39.0, 푸셔 끝 위 69.6, 아래 향 면 81 cm² (개념 v2 check.py 와 같은 식, 겉 OML 메시)"}


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    fast = bool(os.environ.get("TAIL_FAST"))
    t0 = time.time()
    g = geom.load()
    P = build(g)
    tg = P["_info"]["tg"]
    print(f"build {time.time() - t0:.1f}s", flush=True)
    env = None
    try:
        env = one(P["_info"]["fin_oml"].fuse(tg.stab_ext(-tg.T2[0], tg.y_joint + 0.01)).clean())
    except Exception as ex:  # noqa: BLE001
        print("OML 외형 실패", ex)
    ok = True
    rows = []
    for k, v in P.items():
        if k.startswith("_"):
            continue
        r = check(k, v["shape"])
        r["faces"] = face_types(v["shape"])
        good = r["valid"] and r["n_solids"] == 1 and r["closed"]
        ok &= good
        rows.append(r)
        print(("OK  " if good else "FAIL"), r, flush=True)
    names = [k for k in P if not k.startswith("_")]
    want = SP.tail_piece_names_rev38()
    names_ok = sorted(names) == sorted(want)
    print(f"조각 {len(names)} 개 = iface_split.tail_piece_names_rev38: {names_ok}", flush=True)
    ok &= names_ok
    t1 = time.time()
    inter = interference(P)
    print(f"간섭: {inter or '없음'} ({time.time() - t1:.0f}s)", flush=True)
    ok &= not inter
    oml = oml_check(P, env) if env is not None else {}
    print("OML 밖 부피 mm³:", oml, flush=True)
    ok &= all(0 <= v <= 1.0 for v in oml.values())
    ins = inserts_ok(P)
    print("인서트 벽 ≥ 2.0:", ins, flush=True)
    ok &= all(o for _, _, o in ins)
    lap = P["_info"]["lap"]
    lap_ok = all(s["reach"] >= 6.5 and s["insert_floor"] >= 3.5 for s in lap)
    print(f"수평판 이음 M3×8 {len(lap)} 개: 물림 {sorted({s['reach'] for s in lap})}, 인서트 위 외피 {sorted({s['insert_floor'] for s in lap})} → {lap_ok}")
    ok &= lap_ok
    capf = [P["_info"]["fin"]["rod_cap"]["screw"]["insert_floor"], P["_info"]["fin"]["rod_cap2"]["screw"]["insert_floor"]]
    print(f"마개 인서트 바닥 살 (≥ 1.2): {capf}")
    ok &= all(v >= 1.2 for v in capf)
    t1 = time.time()
    hc = horn_checks(P)
    print("혼 자리: " + "; ".join(f"{k} 벽 {hc[k]['pocket_to_rod_bore_wall']} 휩쓸림 " + ("OK" if hc[k]["sweep_ok"] else "겹침")
                                  for k in ("horn_ele_R", "horn_rud_R")) + f" ({time.time() - t1:.0f}s)", flush=True)
    ok &= hc["ok"]
    t1 = time.time()
    ss = surface_sweep_check(P)
    print(f"조종면 회전 ±15·30°: {ss['ok']} " + "; ".join(f"{k} {'OK' if v['ok'] else [w for w in v['sweep'] if w['overlap_mm3'] > 0.5]}"
                                                      for k, v in ss.items() if isinstance(v, dict)) + f" ({time.time() - t1:.0f}s)", flush=True)
    ok &= ss["ok"]
    cl = clearance_check(P)
    print("틈·출력성:", cl, flush=True)
    ok &= cl["disk_ok"] and cl["pusher_ok"] and cl["overhang_ok"]
    if fast:
        sk = {"ok": None, "skipped": "TAIL_FAST"}
        st = {"ok": None, "skipped": "TAIL_FAST"}
    else:
        try:
            sk = skin_check(P)
        except Exception as ex:  # noqa: BLE001
            sk = {"ok": False, "error": str(ex)}
        print(f"겉면 열림 (skin_check): 설계된 {sk.get('designed')}  뚫림 {sk.get('unexpected')}  ({sk.get('t_s')}s)", flush=True)
        ok &= bool(sk["ok"])
        try:
            st = skin_thick_check(P)
        except Exception as ex:  # noqa: BLE001
            st = {"ok": False, "error": str(ex)}
        print(f"외피 두께 (공동 ↔ 겉면 ≥ {SKIN_MIN}): {st.get('cavities')}  ({st.get('t_s')}s)", flush=True)
        ok &= bool(st["ok"])
    oldm = C._load_manifest()
    removed = []
    for sec in ("parts", "refs"):
        for nm in list(oldm.get(sec, {})):
            if nm.startswith("tail_") and nm not in P and nm not in P["_refs"]:
                C.remove_from_manifest(nm)
                for f in (C.STL_DIR / f"{nm}.stl", C.STL_DIR / f"{nm}__mod100.stl", C.STEP_DIR / f"{nm}.step", C.REF_DIR / f"{nm}.step"):
                    if f.exists():
                        f.unlink()
                removed.append(nm)
    tot, tot_mod, tot_mesh = 0.0, 0.0, 0.0
    parts = {}
    n_screw = {}
    for k, v in P.items():
        if k.startswith("_"):
            continue
        cons = v["cons"]
        wall = SKIN if cons == "vase" else 0.5
        meta = dict(v["meta"], module="parts_tail.py", qty=1, oml_out_mm3=oml.get(k), t_build_s=P["_info"]["t_build_s"])
        mod = modifier_shape(v)
        mod_g = 0.0
        if mod is not None and cons == "vase":
            mod_g = round(C.acc_volume(mod) / 1000 * 1.24 * 0.85, 1)
            meta["modifier_extra_g"] = mod_g
        e = C.export_part(v["shape"], k, "PLA", orientation=v["orientation"], rz=v.get("rz"), construction=cons, wall=wall,
                          profile=v.get("profile") or ("block" if cons == "gyroid" else None), modifiers=[mod] if mod is not None else None,
                          hw=v["hw"], meta=meta)
        if cons == "gyroid":
            mod_g = 0.0
        m_mesh = e["est_mass_g"]
        if cons == "shell":
            vm = C.mesh_props(v["shape"])[0]
            m_mesh = round(vm * C.MATERIALS["PLA"]["rho"] / 1000, 1)
        tot += e["est_mass_g"]
        tot_mesh += m_mesh
        tot_mod += mod_g
        for it in v["hw"].items:
            if it["kind"] == "screw":
                kk = f"M3x{it.get('screw_len')}"
                n_screw[kk] = n_screw.get(kk, 0) + 1
        parts[k] = {"bbox_print": e["bbox_print"], "fits": e["fits_bed"], "mass_g": e["est_mass_g"], "mod_g": mod_g,
                    "mass_mesh_g": m_mesh, "cons": cons, "orientation": e["orientation"], "rz": e["rz"], "hw": e["hardware"]}
        ok &= e["fits_bed"]
        print(f"  {k:22s} {cons:6s} print {e['bbox_print']} rz {e['rz']} fits {e['fits_bed']}  {e['est_mass_g']} g (메시 {m_mesh} g) (+mod {mod_g})",
              flush=True)
    for k, (s, what) in P["_refs"].items():
        C.export_ref(s, k, what, meta={"module": "parts_tail.py"})
    bud = C.mass_budget(float(g.wing.b))["tail"]
    vp = vol_props(tg)
    m_gate = max(tot, tot_mesh) + tot_mod
    status = "OK" if m_gate <= bud[0] else ("GATE" if m_gate <= bud[1] else "OVER")
    print(f"꼬리 출력물 {tot:.1f} g (export_part) / {tot_mesh:.1f} g (셸 메시) (+ modifier {tot_mod:.1f} g) → 관문 {m_gate:.1f} g / 예산 {bud} → {status}")
    print("체적계수:", vp, " 나사:", n_screw)
    ok &= status != "OVER" and vp["Vh_ok"] and vp["Vv_ok"]
    res = {"ok": bool(ok), "rev": "3.8", "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "b": float(g.wing.b), "t_total_s": round(time.time() - t0, 1),
           "parts": parts, "n_parts": len(parts), "names_ok": names_ok, "screws": n_screw, "checks": rows, "interference": inter, "oml_out_mm3": oml,
           "inserts": ins, "lap": lap, "horn_checks": hc, "surface_sweep": ss, "clearance": cl, "skin_check": sk, "skin_thick_check": st,
           "mass_g": round(tot, 1), "mass_mesh_g": round(tot_mesh, 1), "mass_gate_g": round(m_gate, 1), "modifier_g": round(tot_mod, 1),
           "budget": bud, "status": status, "vol": vp, "removed": removed,
           "info": {k: v for k, v in P["_info"].items() if k not in ("tg", "oml_env", "cav_raw", "fin_oml", "openings")}}
    (C.OUT_DIR / "tail_check.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print("결과:", "통과" if ok else "실패", f"({time.time() - t0:.1f}s)")
    return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
