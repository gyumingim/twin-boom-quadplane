"""cadlib.py — 모든 파트 모듈이 쓰는 build123d 공통 도구 (build123d 0.11)

규칙 (출력 프린터 250×250×250, 여유 5 mm):
  M3 열압입 인서트 : 구멍 Ø4.2, 입구 1 mm×45° 챔퍼, 깊이 6.7, 둘레 벽 ≥ 1.6
  M3 볼트          : 통과 구멍 Ø3.5, 머리 카운터보어 Ø6.0 × 3.2
  구입품 카본 튜브/봉/붐 : 참조 솔리드 (STL 안 냄), 출력물의 구멍은 지름 +0.2
좌표: x 코 끝 0 → 뒤 +, y 오른쪽 +, z 위 +, mm.

구멍 함수는 모두 '빼낼 도구 솔리드(cutter)'를 돌려준다:  part = part - insert_hole(p, d)
  pos       = 구멍 입구 (표면 위 점)
  direction = 파고 들어가는 방향 (재료 안쪽)
"""
from __future__ import annotations

import datetime
import json
import math
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from build123d import (Axis, Box, Edge, Compound, Cone, Cylinder, Face, Keep, Line, Location, Part, Plane, Polyline,
                       Pos, Rot, Solid, Spline, Vector, Wire, export_step, export_stl, extrude, loft, Polygon,
                       Circle, Sketch, make_face)

CAD_DIR = Path(__file__).resolve().parent
# 다른 날개폭 빌드는 build_all.py 가 CAD_OUT 환경변수로 출력 폴더를 따로 줌
OUT_DIR = Path(os.environ["CAD_OUT"]).resolve() if os.environ.get("CAD_OUT") else CAD_DIR / "out"
STL_DIR = OUT_DIR / "stl"
STEP_DIR = OUT_DIR / "step"
REF_DIR = STEP_DIR / "ref"
MANIFEST = OUT_DIR / "manifest.json"
FOIL_DIR = CAD_DIR / "foils"

# ------------------------------------------------------------------ 규칙 상수
BED = 250.0
MARGIN = 5.0
INSERT_D = 4.2          # M3 열압입 인서트 구멍
INSERT_CHAMFER = 1.0    # 입구 1 mm × 45°
INSERT_DEPTH = 6.7
INSERT_WALL = 1.6       # 구멍 둘레 최소 벽
INSERT_BOSS_D = INSERT_D + 2 * INSERT_WALL   # 7.4 — 보스 최소 지름
SCREW_D = 3.5           # M3 통과 구멍
CBORE_D = 6.0           # 머리 카운터보어
CBORE_DEPTH = 3.2
BORE_CLR = 0.2          # 구입 카본 튜브/봉 → 구멍 = 공칭 + 0.2
OVERSHOOT = 0.5         # 도구가 표면 밖으로 나가는 길이 (깨끗한 불리언)

MATERIALS = {  # 출력물 밀도 g/cm³ (airframe_design.html MAT 과 같음)
    "LW": {"n": "LW-PLA (발포)", "rho": 0.60},
    "PLA": {"n": "PLA", "rho": 1.24},
    "PETG": {"n": "PETG", "rho": 1.27},
    "ASA": {"n": "ASA", "rho": 1.07},
    "PCF": {"n": "PETG-CF", "rho": 1.30},
    "PACF": {"n": "PA-CF (PAHT-CF)", "rho": 1.20},
    "TPU": {"n": "TPU 95A", "rho": 1.21},
    "CF": {"n": "카본 (구입품)", "rho": 1.55},
}
_ALIAS = {"LW-PLA": "LW", "PETG-CF": "PCF", "PA-CF": "PACF", "PAHT-CF": "PACF", "TPU 95A": "TPU", "CARBON": "CF"}

# 제작 방식 (매니페스트 construction) — 파트별로 반드시 하나 지정
CONSTRUCTIONS = {
    "solid": "솔리드 구조 출력 (PETG/PA-CF 등, 벽·채움으로 출력) — 질량 = 부피 × ρ × fill",
    "shell": "실제 얇은 외피(0.8–1.2) + 리브 + 스파 튜브를 모델링 — 질량 = 부피 × ρ",
    "vase": "솔리드 외형 + 스파 구멍; 단일 벽(vase/1줄 벽) 출력 — 질량 = 겉넓이 × 벽 × ρ (+ 내부 리브 별도)",
}


def mat_key(m: str) -> str:
    k = _ALIAS.get(m.upper() if m.upper() in _ALIAS else m, m)
    k = _ALIAS.get(k, k)
    if k not in MATERIALS:
        raise KeyError(f"모르는 재료 {m!r} (가능: {list(MATERIALS)} / {list(_ALIAS)})")
    return k


# ------------------------------------------------------------------ 하드웨어 기록
@dataclass
class HwLog:
    """파트에 쓴 인서트·볼트·구멍 기록 → 매니페스트"""
    items: list = field(default_factory=list)

    def add(self, kind: str, pos, direction, **spec):
        self.items.append({"kind": kind, "pos": [round(float(v), 3) for v in Vector(pos)],
                           "dir": [round(float(v), 4) for v in Vector(direction).normalized()], **spec})

    def counts(self) -> dict:
        c: dict = {}
        for it in self.items:
            key = it["kind"] + (f" {it['label']}" if it.get("label") else "")
            c[key] = c.get(key, 0) + 1
        return c


def _plane(pos, direction, up=None) -> Plane:
    """local Z = -direction (구멍은 local -Z 로 파고 듦), 입구 = origin"""
    z = -Vector(direction).normalized()
    if up is not None:
        u = Vector(up)
        u = u - z * u.dot(z)
        if u.length > 1e-9:
            y = u.normalized()
            return Plane(origin=Vector(pos), x_dir=y.cross(z), z_dir=z)
    return Plane(origin=Vector(pos), z_dir=z)


def _cyl(r, z0, z1) -> Solid:
    """local Z 축 원통 z0..z1"""
    return Solid.make_cylinder(r, z1 - z0, Plane((0, 0, z0)))


def _cone(r0, r1, z0, z1) -> Solid:
    return Solid.make_cone(r0, r1, z1 - z0, Plane((0, 0, z0)))


# ------------------------------------------------------------------ 구멍 도구
def insert_hole(pos, direction=(0, 0, -1), depth: float = INSERT_DEPTH, log: HwLog | None = None,
                label: str = "M3 insert") -> Solid:
    """M3 열압입 인서트 구멍: Ø4.2 × 깊이 6.7, 입구 1 mm×45° 챔퍼 (입구 Ø6.2)."""
    r = INSERT_D / 2
    t = _cyl(r, -depth, OVERSHOOT)
    t = t.fuse(_cone(r, r + INSERT_CHAMFER, -INSERT_CHAMFER, 0))
    t = t.fuse(_cyl(r + INSERT_CHAMFER, 0, OVERSHOOT))
    if log is not None:
        log.add("insert", pos, direction, label=label, d=INSERT_D, depth=depth, chamfer=INSERT_CHAMFER)
    return _plane(pos, direction).location * t


def insert_boss(pos, direction=(0, 0, -1), height: float = INSERT_DEPTH + 1.0, d: float = INSERT_BOSS_D + 0.6) -> Solid:
    """인서트 구멍을 받칠 원통 보스 (입구에서 direction 쪽으로 height). 기본 Ø8.0 (벽 1.9)."""
    return _plane(pos, direction).location * _cyl(d / 2, -height, 0)


def clearance_hole(pos, direction=(0, 0, -1), length: float = 10.0, counterbore: bool = True,
                   cb_depth: float = CBORE_DEPTH, cb_d: float = CBORE_D, log: HwLog | None = None,
                   label: str = "M3 screw") -> Solid:
    """M3 통과 구멍 Ø3.5 (길이 length, 입구부터) + 입구 카운터보어 Ø6.0 × 3.2 (머리)."""
    t = _cyl(SCREW_D / 2, -length - OVERSHOOT, OVERSHOOT)
    if counterbore:
        t = t.fuse(_cyl(cb_d / 2, -cb_depth, OVERSHOOT))
    if log is not None:
        log.add("screw", pos, direction, label=label, d=SCREW_D, length=length,
                counterbore=[cb_d, cb_depth] if counterbore else None)
    return _plane(pos, direction).location * t


def counterbore(pos, direction=(0, 0, -1), d: float = CBORE_D, depth: float = CBORE_DEPTH) -> Solid:
    """카운터보어만 (Ø6.0 × 3.2)"""
    return _plane(pos, direction).location * _cyl(d / 2, -depth, OVERSHOOT)


def bore(pos, direction, length: float, d_nominal: float, clearance: float = BORE_CLR, teardrop_up=None,
         log: HwLog | None = None, label: str = "") -> Solid:
    """구입품 튜브/봉 구멍: 지름 = 공칭 + 0.2. teardrop_up=(0,0,1) 이면 수평 구멍 위쪽 45° 티어드롭.
    pos = 입구, direction 방향으로 length 만큼 (양 끝 OVERSHOOT)."""
    d = d_nominal + clearance
    r = d / 2
    if teardrop_up is None:
        t = _cyl(r, -length - OVERSHOOT, OVERSHOOT)
        pl = _plane(pos, direction)
    else:
        pl = _plane(pos, direction, up=teardrop_up)       # local Y = 위
        k = r * math.sqrt(2)
        q = r / math.sqrt(2)
        roof = Face(Wire.make_polygon([(-q, q, 0), (0, k, 0), (q, q, 0), (0, 0, 0)], close=True))
        roof = Solid.extrude(roof, (0, 0, -(length + 2 * OVERSHOOT))).moved(Location((0, 0, OVERSHOOT)))
        t = _cyl(r, -length - OVERSHOOT, OVERSHOOT).fuse(roof).clean()
        t = t.solids()[0] if hasattr(t, "solids") and len(t.solids()) == 1 else t
    if log is not None:
        log.add("bore", pos, direction, label=label or f"Ø{d_nominal} rod/tube", d=round(d, 3), length=length,
                teardrop=teardrop_up is not None)
    return pl.location * t


def insert_wall_ok(part, pos, direction=(0, 0, -1), depth: float = INSERT_DEPTH, wall: float = INSERT_WALL,
                   n: int = 12) -> bool:
    """인서트 구멍 둘레 벽 ≥ wall 인지: 반지름 2.1+wall 원 위 점들이 재료 안인지 검사."""
    pl = _plane(pos, direction)
    R = INSERT_D / 2 + wall - 0.05
    solid = part if isinstance(part, Solid) else part.solids()[0] if len(part.solids()) == 1 else part
    for zz in (-INSERT_CHAMFER - 0.3, -depth / 2, -depth + 0.3):
        for i in range(n):
            a = 2 * math.pi * i / n
            p = pl.from_local_coords(Vector(R * math.cos(a), R * math.sin(a), zz))
            if not solid.is_inside(p):
                return False
    return True


# ------------------------------------------------------------------ 참조 솔리드 (구입품)
def ref_tube(p0, p1, od: float, id_: float | None = None) -> Solid:
    """카본 튜브(id_ 있음)/봉(id_ None) 참조 솔리드 p0→p1. STL 로 내보내지 않음 (export_ref)."""
    p0, p1 = Vector(p0), Vector(p1)
    L = (p1 - p0).length
    pl = Plane(origin=p0, z_dir=(p1 - p0).normalized())
    s = Solid.make_cylinder(od / 2, L)
    if id_:
        s = s.cut(Solid.make_cylinder(id_ / 2, L))
    return pl.location * s


# ------------------------------------------------------------------ 에어포일
def read_dat(path) -> list[tuple[float, float]]:
    pts = []
    for line in Path(path).read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.split()
        if len(s) >= 2:
            try:
                pts.append((float(s[0]), float(s[1])))
            except ValueError:
                pass
    return pts


def load_foil(name_or_path) -> list[tuple[float, float]]:
    """'sd7062', 'naca0009', 'NACA 0010' 또는 .dat 경로. NACA 00xx 는 없으면 생성."""
    p = Path(name_or_path)
    if p.suffix.lower() == ".dat" and p.exists():
        return read_dat(p)
    key = str(name_or_path).lower().replace(" ", "")
    p = FOIL_DIR / f"{key}.dat"
    if not p.exists() and key.startswith("naca00"):
        sys.path.insert(0, str(CAD_DIR))
        from geom import write_naca4sym
        write_naca4sym(int(key[-2:]) / 100, p)
    return read_dat(p)


def _foil_camber(pts, xc):
    i0 = min(range(len(pts)), key=lambda i: pts[i][0])
    up = list(reversed(pts[: i0 + 1]))
    lo = pts[i0:]

    def ip(a, x):
        for i in range(1, len(a)):
            if x <= a[i][0]:
                t = (x - a[i - 1][0]) / ((a[i][0] - a[i - 1][0]) or 1e-9)
                return a[i - 1][1] + t * (a[i][1] - a[i - 1][1])
        return a[-1][1]
    return (ip(up, xc) + ip(lo, xc)) / 2


def airfoil_points(foil, chord: float, twist_deg: float = 0.0, pos=(0, 0, 0), pivot: float = 0.25,
                   pivot_on_camber: bool = True, te_thick: float = 0.0, plane: str = "XZ",
                   flip: bool = False) -> list[Vector]:
    """정규화 에어포일 → 전역 3D 점.
    pivot (x/c) 점(캠버선 위, 또는 시위선 위)이 pos 에 오도록 놓고, twist_deg(+ = 기수 들림) 만큼 회전.
    plane='XZ': 단면이 y=pos.y 평면 (주익·수평꼬리), 'XY': z=pos.z 평면 (수직꼬리, 두께 방향 = y).
    te_thick > 0 이면 뒷전을 그 두께로 열어 줌 (윗면 +, 아랫면 −, x/c 비례). flip: 두께축 반전.
    airframe_design.html sec(y) 와 같은 결과: airfoil_points('sd7062', c, inc, (xTube,y,zTube), fs, True)"""
    pts = load_foil(foil) if isinstance(foil, (str, Path)) else list(foil)
    i0 = min(range(len(pts)), key=lambda i: pts[i][0])
    zc = _foil_camber(pts, pivot) if pivot_on_camber else 0.0
    a = math.radians(twist_deg)
    ca, sa = math.cos(a), math.sin(a)
    P = Vector(pos)
    out = []
    for i, (px, pz) in enumerate(pts):
        if te_thick > 0:
            pz += (0.5 if i <= i0 else -0.5) * te_thick / chord * px
        X, Z = (px - pivot) * chord, (pz - zc) * chord
        u, v = X * ca + Z * sa, -X * sa + Z * ca
        if flip:
            v = -v
        out.append(P + (Vector(u, 0, v) if plane == "XZ" else Vector(u, v, 0)))
    return out


def section_wire(pts) -> Wire:
    """단면 점 목록 (Selig 순서, 전역 3D) → 닫힌 Wire = 윗면 스플라인(TE→LE) + 아랫면 스플라인(LE→TE)
    (+ 뒷전이 열려 있으면 TE 직선). 모든 단면이 같은 모서리 구성이라 ruled 로프트가 안정적."""
    pts = [Vector(p) for p in pts]
    # LE = TE 에서 가장 먼 점 (회전·평면 무관)
    te = (pts[0] + pts[-1]) * 0.5
    i0 = max(range(len(pts)), key=lambda i: (pts[i] - te).length)
    up, lo = pts[: i0 + 1], pts[i0:]
    closed = (pts[0] - pts[-1]).length < 0.05          # 0.05 mm 미만 틈은 닫힌 TE 로 봄
    if closed:
        lo = lo[:-1] + [pts[0]]
    edges = [Edge.make_spline(up), Edge.make_spline(lo)]
    if not closed:
        edges.append(Edge.make_line(pts[-1], pts[0]))
    return Wire(edges)


def airfoil_section(foil, chord: float, twist_deg: float = 0.0, pos=(0, 0, 0), pivot: float = 0.25,
                    pivot_on_camber: bool = True, te_thick: float = 0.0, plane: str = "XZ", flip: bool = False) -> Face:
    """에어포일 단면 Face (airfoil_points 참고)."""
    return Face(section_wire(airfoil_points(foil, chord, twist_deg, pos, pivot, pivot_on_camber, te_thick, plane, flip)))


def loft_sections(sections, ruled: bool = True) -> Solid:
    """Face/Wire 단면들 → 솔리드 (ruled=True: 단면 사이 직선, 테이퍼·선형 비틀림 날개에 정확)"""
    ws = [s.outer_wire() if isinstance(s, Face) else s for s in sections]
    return Solid.make_loft(ws, ruled=ruled)


def wing_station(g, y: float, te_thick: float = 0.0) -> Face:
    """geom.Geom 주익 단면 (JS sec(y) 와 동일): SD7062, 스파 튜브 중심 축 비틀림, 상반각 z."""
    W = g.wing
    c = g.chord(y)
    return airfoil_section("sd7062", c, g.inc(y), (W.xTube, y, g.z_tube(y)), (W.xTube - W.xLE) / c, True, te_thick)


def wing_segment(g, y0: float, y1: float, te_thick: float = 0.0, stations=None) -> Solid:
    """주익 y0→y1 로프트. 꺾임(yb)이 사이에 있으면 자동으로 단면 추가."""
    ys = sorted({y0, y1, *(stations or [])})
    for k in (g.wing.yb, -g.wing.yb):
        if min(y0, y1) < k < max(y0, y1):
            ys.append(k)
    ys = sorted(set(ys))
    return loft_sections([wing_station(g, y, te_thick) for y in ys], ruled=True)


# ------------------------------------------------------------------ 베드 맞춤
_ORIENT = {
    "Z": Rot(0, 0, 0),          # 모델 그대로 (z 위)
    "X": Rot(0, -90, 0),        # 모델 x 축이 위로
    "Y": Rot(90, 0, 0),         # 모델 y 축이 위로
}


def _dims(shape):
    bb = shape.bounding_box()
    return [bb.size.X, bb.size.Y, bb.size.Z]


def orient(shape, orientation="Z", rz: float = 0.0):
    """출력 방향: 'Z'|'X'|'Y' (위로 갈 모델 축) 또는 Location/Rot, + 베드 평면 회전 rz(도)"""
    if isinstance(orientation, str):
        loc = _ORIENT[orientation.upper()]
    else:
        loc = orientation
    return Rot(0, 0, rz) * (loc * shape)


def fits_bed(part, bed=BED, margin: float = MARGIN, rz_step: float = 5.0) -> dict:
    """3 방향(Z/X/Y 위) × 베드 평면 회전(rz) 로 250 큐브(여유 5) 안에 들어가는지.
    반환 {'ok', 'orientation', 'rz', 'dims', 'limit', 'tried': {o: dims}}"""
    B = [bed] * 3 if isinstance(bed, (int, float)) else list(bed)
    lim = [b - 2 * margin for b in B]
    tried, best = {}, None
    for o in _ORIENT:
        s0 = orient(part, o)
        rz = 0.0
        while rz < 90 - 1e-9:
            d = _dims(Rot(0, 0, rz) * s0) if rz else _dims(s0)
            if rz == 0:
                tried[o] = [round(v, 2) for v in d]
            slack = min(l - v for l, v in zip(lim, d))
            if best is None or slack > best[0]:
                best = (slack, o, rz, d)
            if slack >= 0 and rz == 0:
                break
            if d[2] > lim[2]:
                break                          # 높이 초과는 rz 로 못 고침
            rz += rz_step
        if best[0] >= 0 and best[2] == 0:
            break
    slack, o, rz, d = best
    return {"ok": slack >= 0, "orientation": o, "rz": rz, "dims": [round(v, 2) for v in d],
            "limit": lim, "slack": round(slack, 2), "tried": tried}


# ------------------------------------------------------------------ 분할
def _axis_vec(axis):
    return {"X": Vector(1, 0, 0), "Y": Vector(0, 1, 0), "Z": Vector(0, 0, 1)}[axis.upper()]


def _rod_sites(part, axis: str, c: float, r_hole: float, half_len: float, n: int, grid: int = 14):
    """분할면 c 에서 정렬봉 자리 자동 탐색: 봉 구멍 + 벽 1.6 이 양쪽 half_len 까지 재료 안인 점."""
    A = axis.upper()
    ia = "XYZ".index(A)
    ib, ic = [i for i in range(3) if i != ia]
    bb = part.bounding_box()
    lo, hi = tuple(bb.min), tuple(bb.max)
    R = r_hole + INSERT_WALL
    solid = part.solids()[0] if len(part.solids()) == 1 else part
    good = []
    for i in range(grid + 1):
        for j in range(grid + 1):
            u = lo[ib] + (hi[ib] - lo[ib]) * (i + 0.5) / (grid + 1)
            v = lo[ic] + (hi[ic] - lo[ic]) * (j + 0.5) / (grid + 1)
            ok = True
            for t in (-half_len, -0.3, 0.3, half_len):
                p = [0.0, 0.0, 0.0]
                p[ia], p[ib], p[ic] = c + t, u, v
                if not solid.is_inside(Vector(*p)):
                    ok = False
                    break
                for k in range(8):
                    a = 2 * math.pi * k / 8
                    q = list(p)
                    q[ib] += R * math.cos(a)
                    q[ic] += R * math.sin(a)
                    if not solid.is_inside(Vector(*q)):
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                good.append((u, v))
    if not good:
        return []
    # 가장 멀리 떨어진 n 개 (첫 점 = 무게중심에서 가장 먼 점)
    cu = sum(p[0] for p in good) / len(good)
    cv = sum(p[1] for p in good) / len(good)
    pick = [max(good, key=lambda p: (p[0] - cu) ** 2 + (p[1] - cv) ** 2)]
    while len(pick) < min(n, len(good)):
        pick.append(max(good, key=lambda p: min((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 for q in pick)))
    return pick


def split_to_bed(part, bed=BED, margin: float = MARGIN, axis: str | None = None, cuts=None, avoid=(),
                 rod_d: float = 3.0, rod_len: float = 20.0, n_rods: int = 2, rods=None, min_seg: float = 20.0):
    """긴 파트를 축 방향으로 잘라 각 조각이 베드(여유 포함)에 들어가게 + 정렬봉 구멍.
      axis  : 'X'|'Y'|'Z' (None = 가장 긴 축)
      cuts  : 자를 좌표 목록 (None = 같은 간격 자동)
      avoid : [(a,b),...] 하드포인트 구간 — 자동 분할면을 이 구간 밖(+5 mm)으로 밀어냄
      rods  : {cut: [(u,v),...]} 또는 [(u,v),...] 직접 지정 (u,v = 축이 아닌 두 좌표, XYZ 순서)
              None 이면 재료가 충분한 자리를 자동 탐색 (속이 빈 외피는 못 찾을 수 있음 → info.warn)
      정렬봉: Ø rod_d 카본/강 핀, 구멍 Ø rod_d+0.2, 각 쪽 깊이 rod_len/2+1.
    반환 (segments: list[Solid], info: dict)"""
    bb = part.bounding_box()
    lim = (bed if isinstance(bed, (int, float)) else min(bed)) - 2 * margin
    if axis is None:
        axis = "XYZ"[max(range(3), key=lambda i: [bb.size.X, bb.size.Y, bb.size.Z][i])]
    A = axis.upper()
    ia = "XYZ".index(A)
    a0, a1 = tuple(bb.min)[ia], tuple(bb.max)[ia]
    warn = []
    if cuts is None:
        n = max(1, math.ceil((a1 - a0) / lim - 1e-9))
        cuts = [a0 + (a1 - a0) * k / n for k in range(1, n)]
        moved = []
        for c in cuts:
            for (lo, hi) in avoid:
                if lo - 5 < c < hi + 5:
                    c = lo - 5 if (c - (lo - 5)) < ((hi + 5) - c) else hi + 5
            moved.append(c)
        cuts = moved
    cuts = sorted(cuts)
    edges = [a0] + cuts + [a1]
    for k in range(len(edges) - 1):
        L = edges[k + 1] - edges[k]
        if L > lim + 1e-6:
            warn.append(f"조각 {k}: {A} 길이 {L:.1f} > {lim} (분할면 이동/추가 필요)")
        if L < min_seg:
            warn.append(f"조각 {k}: 너무 짧음 {L:.1f}")
    # 정렬봉 구멍
    rodinfo = []
    tool = None
    half = rod_len / 2 + 1.0
    rh = (rod_d + BORE_CLR) / 2
    av = _axis_vec(A)
    for c in cuts:
        if isinstance(rods, dict):
            sites = rods.get(c, [])
        elif rods is not None:
            sites = rods
        else:
            sites = _rod_sites(part, A, c, rh, half, n_rods)
        if not sites and n_rods:
            warn.append(f"{A}={c:.1f}: 정렬봉 자리 없음 → 보스/턱(tongue) 추가 필요")
        ib, ic = [i for i in range(3) if i != ia]
        for (u, v) in sites:
            p = [0.0, 0.0, 0.0]
            p[ia], p[ib], p[ic] = c - half, u, v
            cyl = Plane(origin=Vector(*p), z_dir=av).location * Solid.make_cylinder(rh, 2 * half)
            tool = cyl if tool is None else tool.fuse(cyl)
            rodinfo.append({"cut": round(c, 2), "pos": [round(x, 2) for x in p[:]], "d_hole": rod_d + BORE_CLR,
                            "rod": f"Ø{rod_d} × {rod_len}", "depth_each": half})
    work = part.cut(tool) if tool is not None else part
    segs = []
    big = 1e4
    for k in range(len(edges) - 1):
        lo, hi = edges[k], edges[k + 1]
        size = [2 * big] * 3
        size[ia] = hi - lo
        ctr = [0.0, 0.0, 0.0]
        ctr[ia] = (lo + hi) / 2
        slab = Pos(*ctr) * Box(*size)
        s = work.intersect(slab)
        sol = s.solids()
        segs.append(sol[0] if len(sol) == 1 else Compound(sol) if sol else s)
    fit = [fits_bed(s, bed, margin) for s in segs]
    for k, f in enumerate(fit):
        if not f["ok"]:
            warn.append(f"조각 {k}: 베드 초과 dims={f['dims']}")
    return segs, {"axis": A, "cuts": [round(c, 2) for c in cuts], "rods": rodinfo, "fits": fit, "warn": warn}


# ------------------------------------------------------------------ 겹침 (메시, manifold3d)
def to_manifold(shape, tol: float = 0.01):
    """OCC 형상 → manifold3d.Manifold (STL 경유, 꼭짓점 병합). 닫힌 메시가 아니면 None.
    OCC 불리언보다 수십 배 빨라서 겹침 거르기에 씀 (pip install manifold3d)."""
    import os as _os
    import struct
    import tempfile
    import numpy as np
    import manifold3d as m3
    fd, fn = tempfile.mkstemp(suffix=".stl"); _os.close(fd)
    try:
        export_stl(shape, fn, tolerance=tol, angular_tolerance=0.1, ascii_format=False)
        data = open(fn, "rb").read()
    finally:
        _os.remove(fn)
    n = struct.unpack_from("<I", data, 80)[0]
    arr = np.frombuffer(data, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", 9), ("a", "<u2")]), count=n, offset=84)
    v = arr["v"].reshape(-1, 3).astype(np.float64)
    uq, inv = np.unique(np.round(v * 1e4).astype(np.int64), axis=0, return_inverse=True)
    tri = inv.reshape(-1, 3).astype(np.uint32)
    tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
    M = m3.Manifold(m3.Mesh(vert_properties=(uq / 1e4).astype(np.float32), tri_verts=tri))
    if M.status() != m3.Error.NoError or M.is_empty():
        return None
    return M


def mesh_overlap(a, b, tol: float = 0.01):
    """두 형상의 교차 (부피 mm³, 평균 두께 mm = 2V/겉넓이). 두께가 0.05 미만이면 맞닿은 면의 메시 오차로 봄.
    메시 실패면 (None, None)."""
    ma = a if not hasattr(a, "wrapped") else to_manifold(a, tol)
    mb = b if not hasattr(b, "wrapped") else to_manifold(b, tol)
    if ma is None or mb is None:
        return None, None
    I = ma ^ mb
    v = I.volume()
    ar = I.surface_area()
    return v, (2 * v / ar if ar > 0 else 0.0)


# ------------------------------------------------------------------ 내보내기
def _load_manifest() -> dict:
    if MANIFEST.exists():
        try:
            return json.loads(MANIFEST.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"_about": "출력 파트 목록 (cadlib.export_part). STL = 출력 방향, 베드 원점; STEP = 기체 좌표(조립 확인용).",
            "parts": {}}


def _save_manifest(m: dict):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")


def _bbox(shape):
    bb = shape.bounding_box()
    return {"min": [round(v, 2) for v in bb.min], "max": [round(v, 2) for v in bb.max],
            "size": [round(bb.size.X, 2), round(bb.size.Y, 2), round(bb.size.Z, 2)]}


def export_part(part, name: str, material: str, orientation="auto", rz: float | None = None,
                construction: str = "solid", fill: float | None = None, wall: float = 0.5,
                hw: HwLog | None = None, meta: dict | None = None, bed=BED, margin: float = MARGIN,
                stl_tol: float = 0.01, stl_ang: float = 0.1) -> dict:
    """STL(출력 방향, 베드 위 원점 정렬, mm) → out/stl/<name>.stl
       STEP(기체 좌표 그대로) → out/step/<name>.step
       매니페스트 out/manifest.json 의 parts[name] 갱신.
    orientation: 'auto' (fits_bed 결과) | 'Z'|'X'|'Y' | Location;  rz: 베드 평면 회전(도)
    construction: 'solid'|'shell'|'vase' (CONSTRUCTIONS 참고), fill: solid 질량 계수 (기본 0.8),
    wall: vase 벽 두께 (mm)."""
    if construction not in CONSTRUCTIONS:
        raise ValueError(f"construction 은 {list(CONSTRUCTIONS)} 중 하나")
    mk = mat_key(material)
    rho = MATERIALS[mk]["rho"]
    STL_DIR.mkdir(parents=True, exist_ok=True)
    STEP_DIR.mkdir(parents=True, exist_ok=True)
    fb = fits_bed(part, bed, margin)
    if orientation == "auto":
        o, r = fb["orientation"], fb["rz"] if rz is None else rz
    else:
        o, r = orientation, (rz or 0.0)
    printed = orient(part, o, r)
    bb = printed.bounding_box()
    printed = Pos(-(bb.min.X + bb.max.X) / 2, -(bb.min.Y + bb.max.Y) / 2, -bb.min.Z) * printed
    dims = _dims(printed)
    lim = [(bed if isinstance(bed, (int, float)) else bed[i]) - 2 * margin for i in range(3)]
    fits = all(d <= l + 1e-6 for d, l in zip(dims, lim))
    stl = STL_DIR / f"{name}.stl"
    stp = STEP_DIR / f"{name}.step"
    export_stl(printed, str(stl), tolerance=stl_tol, angular_tolerance=stl_ang)
    export_step(part, str(stp))
    vol = float(part.volume)
    area = float(part.area)
    if construction == "solid":
        f = 0.8 if fill is None else fill
        mass = vol * rho * f / 1000
    elif construction == "shell":
        f = 1.0 if fill is None else fill
        mass = vol * rho * f / 1000
    else:
        f = None
        mass = area * wall * rho / 1000
    entry = {
        "name": name, "material": mk, "material_name": MATERIALS[mk]["n"], "rho": rho,
        "construction": construction, "construction_note": CONSTRUCTIONS[construction],
        "fill": f, "wall": wall if construction == "vase" else None,
        "orientation": o if isinstance(o, str) else str(o), "rz": r,
        "bbox_datum": _bbox(part), "bbox_print": [round(d, 2) for d in dims], "bed_limit": lim, "fits_bed": fits,
        "volume_mm3": round(vol, 1), "area_mm2": round(area, 1), "est_mass_g": round(mass, 1),
        "hardware": hw.counts() if hw else {}, "hardware_detail": hw.items if hw else [],
        "stl": str(stl.relative_to(OUT_DIR)).replace("\\", "/"), "step": str(stp.relative_to(OUT_DIR)).replace("\\", "/"),
        "time": datetime.datetime.now().isoformat(timespec="seconds"), "meta": meta or {},
    }
    m = _load_manifest()
    m["parts"][name] = entry
    _save_manifest(m)
    if not fits:
        print(f"[경고] {name}: 출력 크기 {[round(d,1) for d in dims]} > {lim}", file=sys.stderr)
    return entry


def export_ref(shape, name: str, what: str = "", meta: dict | None = None) -> dict:
    """구입품(카본 튜브·봉·붐 등) 참조 솔리드 → out/step/ref/<name>.step 만 (STL 없음)"""
    REF_DIR.mkdir(parents=True, exist_ok=True)
    p = REF_DIR / f"{name}.step"
    export_step(shape, str(p))
    m = _load_manifest()
    m.setdefault("refs", {})[name] = {"name": name, "what": what, "ref": True, "bbox_datum": _bbox(shape),
                                      "step": str(p.relative_to(OUT_DIR)).replace("\\", "/"), "meta": meta or {}}
    _save_manifest(m)
    return m["refs"][name]


def remove_from_manifest(name: str):
    m = _load_manifest()
    m["parts"].pop(name, None)
    m.get("refs", {}).pop(name, None)
    _save_manifest(m)


# ------------------------------------------------------------------ 자체 시험
def _selftest():
    ok = True

    def chk(cond, msg):
        nonlocal ok
        print(("  OK   " if cond else "  FAIL ") + msg)
        ok &= bool(cond)

    print("cadlib 자체 시험")
    hw = HwLog()
    blk = Box(60, 40, 20)                          # 중심 원점, z -10..10
    blk = blk - insert_hole((-15, 0, 10), (0, 0, -1), log=hw)
    blk = blk - clearance_hole((15, 0, 10), (0, 0, -1), length=20, log=hw)
    blk = blk - insert_hole((30, 10, 0), (-1, 0, 0), log=hw)            # 옆면 인서트
    blk = blk - bore((-30, -12, 0), (1, 0, 0), 60, 4.0, teardrop_up=(0, 0, 1), log=hw, label="Ø4 carbon rod")
    blk = blk.solids()[0]
    V0 = 60 * 40 * 20
    r = INSERT_D / 2
    v_ins = math.pi * r * r * INSERT_DEPTH + math.pi / 3 * INSERT_CHAMFER * (r * r + r * (r + 1) + (r + 1) ** 2) - math.pi * r * r * INSERT_CHAMFER
    v_clr = math.pi * (SCREW_D / 2) ** 2 * (20 - CBORE_DEPTH) + math.pi * (CBORE_D / 2) ** 2 * CBORE_DEPTH
    rb = 4.2 / 2
    v_td = 60 * (math.pi * rb * rb + rb * rb - math.pi * rb * rb / 4)    # 원 + 45° 지붕 (사각 모서리 - 사분원)
    exp = V0 - 2 * v_ins - v_clr - v_td
    chk(abs(blk.volume - exp) < 1.0, f"부피 {blk.volume:.1f} ≈ 기대 {exp:.1f}")
    chk(not blk.is_inside((-15, 0, 10 - 3.0)) and not blk.is_inside((-15 + 2.05, 0, 10 - 3.0)) and blk.is_inside((-15 + 2.2, 0, 10 - 3.0)),
        "인서트 구멍 지름 4.2")
    chk(not blk.is_inside((-15 + 2.8, 0, 10 - 0.1)) and blk.is_inside((-15 + 3.15, 0, 10 - 0.1))
        and not blk.is_inside((-15 + 2.12, 0, 10 - 0.9)) and blk.is_inside((-15 + 2.3, 0, 10 - 0.9)), "입구 챔퍼 1×45° (입구 Ø6.2)")
    chk(blk.is_inside((-15, 0, 10 - INSERT_DEPTH - 0.1)) and not blk.is_inside((-15, 0, 10 - INSERT_DEPTH + 0.1)), "인서트 깊이 6.7")
    chk(not blk.is_inside((15 + 2.9, 0, 10 - 3.0)) and blk.is_inside((15 + 3.1, 0, 10 - 3.0)) and blk.is_inside((15 + 3.1, 0, 10 - 3.4))
        and not blk.is_inside((15 + 1.7, 0, 0)) and blk.is_inside((15 + 1.8, 0, 0)), "카운터보어 Ø6.0×3.2 + 통과 Ø3.5")
    chk(insert_wall_ok(blk, (-15, 0, 10), (0, 0, -1)), "인서트 둘레 벽 ≥ 1.6")
    chk(not insert_wall_ok(blk, (-15, 0, 10 + 0), (0, 0, -1), wall=20), "벽 검사 음성 시험")
    chk(not blk.is_inside((0, -12, 2.1 * 1.38)) and blk.is_inside((0, -12, 2.1 * 1.45)), "티어드롭 지붕 (Ø4.2 봉 구멍)")
    e = export_part(blk, "_selftest_block", "PETG", construction="solid", hw=hw,
                    meta={"note": "cadlib 자체 시험 블록 — 인서트 2, M3 볼트 1, Ø4 봉 구멍"})
    chk(Path(OUT_DIR / e["stl"]).exists() and Path(OUT_DIR / e["step"]).exists(), f"STL/STEP 저장 {e['stl']}")
    chk(e["hardware"].get("insert M3 insert") == 2 and e["hardware"].get("screw M3 screw") == 1, f"하드웨어 기록 {e['hardware']}")

    # 에어포일 / 로프트
    sys.path.insert(0, str(CAD_DIR))
    import geom
    g = geom.load()
    js = next(s for s in g.samples["wingSecs"] if abs(s["y"] - g.wing.yb) < 1e-6)
    W = g.wing
    pts = airfoil_points("sd7062", g.chord(W.yb), g.inc(W.yb), (W.xTube, W.yb, g.z_tube(W.yb)), (W.xTube - W.xLE) / g.chord(W.yb))
    err = max(math.hypot(p.X - q[0], p.Z - q[1]) for p, q in zip(pts, js["pts"]))
    chk(err < 0.05, f"airfoil_points == JS sec(yb) (최대 오차 {err:.4f} mm)")
    seg = wing_segment(g, 500, 700)
    chk(seg.is_valid and seg.volume > 0, f"주익 로프트 y500–700 부피 {seg.volume/1e3:.1f} cm³")
    fin = airfoil_section("naca0009", 150, 0, (0, 0, 0), 0.0, False, te_thick=0.6, plane="XY")
    chk(fin.area > 0, f"NACA 0009 c150 TE 0.6 단면 넓이 {fin.area:.0f} mm²")

    # 분할 + 정렬봉
    bar = Pos(300, 0, 0) * Box(600, 30, 20)
    segs, info = split_to_bed(bar, avoid=[(190, 215)])
    chk(len(segs) == 3 and not info["warn"], f"600 막대 → {len(segs)} 조각, 분할 {info['cuts']}, 봉 {len(info['rods'])}개")
    chk(all(fits_bed(s)["ok"] for s in segs), "모든 조각 베드 안")
    chk(abs(sum(s.volume for s in segs) - (bar.volume - len(info['rods']) * math.pi * (3.2 / 2) ** 2 * 22)) < 2, "조각 부피 합 = 원래 − 봉 구멍")
    d = fits_bed(Box(300, 20, 20))
    chk(d["ok"] and d["rz"] > 0, f"300 막대 대각선 배치 rz={d['rz']}° dims={d['dims']}")
    t = ref_tube((0, 0, 0), (0, 100, 0), 10, 8)
    export_ref(t, "_selftest_tube", "Ø10×8 카본 튜브 100")
    chk(abs(t.volume - math.pi / 4 * (100 - 64) * 100) < 1, "참조 튜브 부피")
    remove_from_manifest("_selftest_tube")
    print("결과:", "통과" if ok else "실패")
    return ok


if __name__ == "__main__":
    sys.exit(0 if _selftest() else 1)
