"""parts_fuselage.py — 동체(포드) 출력 파트 (build123d 0.11, Fusion/MCP 없음)

    python parts_fuselage.py            # 만들고 검사하고 out/stl, out/step, out/manifest.json 에 내보냄
    python parts_fuselage.py b=2000     # 다른 날개폭 (geom.load 입력)
    from parts_fuselage import build; parts = build()      # {이름: Part(dict)}

소스: airframe_design.html computeDesign (fus.st 단면표, 코 연장, 해치, 새들, 기어, 방화벽)
      modules/parts.js partsDerive (K.sad, K.hatch, K.fw, K.gear, K.bat, K.fc)
좌표: x 코 끝 0 → 뒤 +, y 오른쪽 +, z 위 +, mm.

단면: JS 와 같은 둥근 사각형 (반폭 w, 윗면 zt, 아랫면 zb, 모서리 R rc). 각 단면을 64 점 주기 스플라인으로
      만들어 매끈한 로프트. 코(x < st1.x)는 JS 의 rcf = 1 을 따라 완전 둥근 단면 (JS rcAt 는 rc 를 0 까지
      선형 보간 — 코 끝이 각지는 것은 rcf 의도와 달라 바꿈).

파트 구성 (자세한 것은 각 파트 meta):
  외피 (LW-PLA, 실제 얇은 외피 tF)      fus_shell_s0..s3   — 분할 x = print.cuts.F, 코 위로 세워 출력.
                                        분할면마다 외피 일체 플랜지 링 + M3×8 3개 (인서트) + 출력 핀 2개 — 칼라·접착 없음
  해치 (LW-PLA, 외피)                   fus_hatch_a/b      — 따로 열리는 2장, 자석 6쌍, b 앞 턱에 a 가 얹힘
  기어 마운트 (PLA)                     fus_gear_mount_<x> — 링 프레임 + 하드포인트 한 몸, 기어 볼트가 외피째 조임
  뒤 아치 쐐기 (PLA)                    fus_gear_wedge_<x>
  배터리 트레이 (PLA)                   fus_bat_tray       — 레일 일체 U 채널, 바닥 나사 M3×8 2
  새들·FC 유닛 (PLA)                    fus_saddle_fc      — 새들판 + 날개 볼트 인서트 4 + FC 선반 + 기둥, 바닥 나사 2
  방화벽 (PLA, 열차단판 필수)           fus_firewall       — 반경 M3 인서트 4, 모터 M3 4, 롱저론 소켓 2
  참조 (STEP 만)                        ref: 롱저론 Ø4 ×2
외형 (Mugin GV400 식): 타원 달걀형 코, 코→날개 앞전까지 오르는 등 페어링, 날개 아랫면에 0.5 틈으로 맞춘 새들,
  좌우 오목 날개 뿌리 필렛, 뒷전 뒤 꼬리콘으로 매끈하게. 탑재 카메라(FPV·짐벌) 없음.
"""
from __future__ import annotations

import math
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

CAD_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(CAD_DIR))

import geom  # noqa: E402
import cadlib as cl  # noqa: E402
from build123d import (Compound, Edge, Face, Location, Plane, Pos, RectangleRounded, Rot, Solid,  # noqa: E402
                       Vector, Vertex, Wire)

NOSE_UP = Rot(0, 90, 0)      # 모델 x → 아래 (코가 위, 뒤 분할면이 베드)
NOSE_DOWN = Rot(0, -90, 0)   # 모델 x → 위
FLIP = Rot(180, 0, 0)        # 위아래 뒤집기
UPRIGHT = Rot(0, 0, 0)
NOSE_X0 = 0.05               # 코 끝 평면 마개 위치 (x 0 의 꼭지점 대신, 지름 ≈ 3)


# ====================================================================== 기본 도구
def _s(shape):
    """불리언 결과 → Solid (하나) 또는 Compound (여러 개)"""
    if shape is None:
        return None
    sols = shape.solids() if hasattr(shape, "solids") else [shape]
    if len(sols) == 1:
        return sols[0]
    return Compound(list(sols))


CUT_WARN = []


def cut(a, *bs):
    """a − b … ; 결과 부피가 늘면 (OCC 불리언 실패) 경고 기록"""
    for b in bs:
        if b is not None:
            v0 = a.volume
            r = _s(a.cut(b))
            if r.volume > v0 * (1 + 1e-6) + 1e-3:
                rf = _fuzzy_cut(a, b)
                if rf is not None and rf.is_valid and rf.volume <= v0 * (1 + 1e-6):
                    r = rf
                else:
                    CUT_WARN.append(f"cut 전후 부피 계산 불일치 (OCC 적분; 구멍은 check 의 점 검사로 확인) {v0:.1f} → {r.volume:.1f} @ {b.bounding_box().center()}")
            if a.is_valid and not r.is_valid:              # 결과가 무효면 퍼지 → 아주 작게 옮긴 도구 순으로 다시
                for alt in (lambda: _fuzzy_cut(a, b, 1e-3), lambda: _s(a.cut(Pos(0.013, 0.007, 0.011) * b)),
                            lambda: _s(a.cut(Pos(-0.011, 0.0, -0.009) * b))):
                    r2 = alt()
                    if r2 is not None and r2.is_valid:
                        r = r2
                        break
                else:
                    CUT_WARN.append(f"cut 결과 무효 @ {b.bounding_box().center()}")
            a = r
    return a


def _fuzzy_cut(a, b, tol=1e-3):
    """OCC 퍼지 불리언 (거의 겹치는 면에서 일반 cut 이 실패할 때)"""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.TopTools import TopTools_ListOfShape
    try:
        op = BRepAlgoAPI_Cut()
        la, lb = TopTools_ListOfShape(), TopTools_ListOfShape()
        la.Append(a.wrapped); lb.Append(b.wrapped)
        op.SetArguments(la); op.SetTools(lb); op.SetFuzzyValue(tol); op.Build()
        if not op.IsDone():
            return None
        return _s(Compound(op.Shape()))
    except Exception:
        return None


def fuse(a, *bs):
    for b in bs:
        if b is not None:
            if a is None:
                a = b
                continue
            r = _s(a.fuse(b))
            if a.is_valid and b.is_valid and not r.is_valid:      # 무효면 아주 작게 옮겨 다시
                for d in ((0.013, 0.007, 0.011), (-0.011, 0.0, -0.009)):
                    r2 = _s(a.fuse(Pos(*d) * b))
                    if r2.is_valid:
                        r = r2
                        break
            a = r
    if a is None:
        return None
    c = _s(a.clean())
    return c if (c.is_valid or not a.is_valid) else a


def common(a, b):
    return _s(a.intersect(b))


def box(x0, x1, y0, y1, z0, z1) -> Solid:
    return Solid.make_box(x1 - x0, y1 - y0, z1 - z0, Plane((x0, y0, z0)))


def cyl(p0, direction, length, d) -> Solid:
    """p0 에서 direction 으로 length, 지름 d"""
    return Solid.make_cylinder(d / 2, length, Plane(origin=Vector(p0), z_dir=Vector(direction).normalized()))


def join_lofts(a, b, xj):
    """같은 단면 와이어를 공유하는 두 로프트를 이음면(x = xj 평면 마개)을 빼고 꿰매 하나의 솔리드로 (불리언 fuse 대신)"""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Sewing, BRepBuilderAPI_MakeSolid
    from OCP.TopoDS import TopoDS
    from OCP.TopAbs import TopAbs_SHELL
    from OCP.TopExp import TopExp_Explorer

    def keep(f):
        bb = f.bounding_box()
        return not (abs(bb.min.X - xj) < 1e-4 and abs(bb.max.X - xj) < 1e-4)
    sw = BRepBuilderAPI_Sewing(1e-4)
    for f in [f for f in a.faces() if keep(f)] + [f for f in b.faces() if keep(f)]:
        sw.Add(f.wrapped)
    sw.Perform()
    ex = TopExp_Explorer(sw.SewedShape(), TopAbs_SHELL)
    mk = BRepBuilderAPI_MakeSolid()
    while ex.More():
        mk.Add(TopoDS.Shell_s(ex.Current()))
        ex.Next()
    s = Solid(mk.Solid())
    if s.volume < 0:
        s = Solid(s.wrapped.Reversed())
    if not s.is_valid or abs(s.volume - (a.volume + b.volume)) > 1e-3 * (a.volume + b.volume):
        s = fuse(a, b)                                     # 꿰매기 실패 시 불리언
    return s


def mirror_y(shape):
    return shape.mirror(Plane.XZ)


def largest(shape):
    sols = shape.solids()
    return max(sols, key=lambda s: s.volume) if sols else shape


@dataclass
class Part:
    name: str
    shape: object
    material: str
    construction: str
    orient: object = UPRIGHT
    hw: cl.HwLog = field(default_factory=cl.HwLog)
    meta: dict = field(default_factory=dict)
    inserts: list = field(default_factory=list)     # [(pos, dir)] → 벽 검사
    fill: float | None = None


# ====================================================================== 동체 기하
class Fus:
    """동체 단면·로프트 도구 (geom.Geom 기반)"""

    # ---- Mugin 식 외형 상수 ----
    XN = 100.0          # 타원 코 길이 (옆·바닥·폭) — 코 끝에서 접선 연속
    XT = 330.0          # 등 페어링(윗면) 타원이 최고 높이에 닿는 x (해치 자석 x 295 와 떨어지게)
    WING_CLR = 0.5      # 날개 아랫면과 동체 새들 사이 틈
    DELTA0 = 10.0       # 날개 아래 로프트 윗면을 날개 아랫면보다 이만큼 올려 그린 뒤 날개 모양으로 잘라냄
    RF_MAX, RF_END = 26.0, 9.0   # 날개 뿌리 필렛(오목) 반경: 가운데 / 앞·뒤 끝

    def __init__(self, g):
        self.g = g
        self.F = g.fus
        self.K = g.K
        self.T = float(g.K.tF)                 # 외피 두께 (LW 2줄 = 0.88)
        self.x_n = self.F.st[1].x
        self._cache = {}
        # 날개 y=0 단면 (중앙날개는 비틀림·상반각 없음 → x 만의 함수)
        pts = g.wing_section_xz(0.0)
        i0 = min(range(len(pts)), key=lambda i: pts[i][0])
        lo = pts[i0:]                                       # LE → TE 아랫면 (x 증가)
        self.wx0, self.wz0 = pts[i0]                        # 앞전 최전방점
        self.wx1 = max(p[0] for p in pts)                   # 뒷전
        self._lo = lo
        self.xLEf = self.wx0 - self.WING_CLR                # 페어링 앞면 (날개 앞전 앞 0.5)
        self.xTEf = self.wx1 + self.WING_CLR
        self.zH = self.lower(self.xLEf, self.WING_CLR)            # 등 페어링 높이 = 날개 앞전 높이 (계단 없이 앞전으로 흘러듦)
        f100 = g.fus_at(self.XN)
        self._n_end = (f100.w, f100.zb, f100.rc)

    # ---- 날개 아랫면 ----
    def lower(self, x, off=0.0):
        """날개(y=0) 아랫면을 법선 방향으로 off 만큼 띄운 곡선의 z (x 가 날개 범위 밖이면 None)"""
        P = self._lo_off(off)
        if x < P[0][0] or x > P[-1][0]:
            return None
        return geom._interp([p[0] for p in P], [p[1] for p in P], x)

    def _lo_off(self, off):
        key = ("lo", round(off, 3))
        if key in self._cache:
            return self._cache[key]
        lo = self._lo
        out = []
        n = len(lo)
        for i in range(n):
            a, b = lo[max(0, i - 1)], lo[min(n - 1, i + 1)]
            tx, tz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(tx, tz) or 1.0
            nx, nz = tz / L, -tx / L                         # 아랫면의 바깥(아래·앞) 법선
            if i == 0:
                nx, nz = -1.0, 0.0
            out.append((lo[i][0] + nx * off, lo[i][1] + nz * off))
        # x 단조 보장
        mono = [out[0]]
        for p in out[1:]:
            if p[0] > mono[-1][0] + 1e-6:
                mono.append(p)
        mono[-1] = (lo[-1][0] + off, mono[-1][1])
        self._cache[key] = mono
        return mono

    def cut_z(self, x, inset=0.0):
        """날개 자리 잘라냄 평면 z (inset 만큼 안쪽 면). 날개 범위 밖이면 None"""
        return self.lower(x, self.WING_CLR + inset)

    @staticmethod
    def _ss(t):
        t = min(1.0, max(0.0, t))
        return t * t * (3 - 2 * t)

    # ---- 외형 (Mugin 식) ----
    RT_W = 8.0          # 날개 아래 동체 윗모서리 반경 (새들을 넓게, 필렛이 나머지를 메움)
    RT_IN = 25.0        # 앞전 뒤 이 길이 동안 윗모서리 반경을 rc → RT_W 로

    def region(self, x, inset=0.0):
        return "front" if x <= self.xLEf + 1e-9 else "rear"

    def prof(self, x, region=None):
        """바깥 단면 (w, zt, zb, rc, rt).  rc = 아래 모서리 반경, rt = 위 모서리 반경.
        코: 타원 (접선 연속). 윗면: 코 끝 → XT 타원으로 올라 날개 앞전까지 수평(zH) = 등 페어링 (region 'front').
        날개 구간 (region 'rear', 앞전 뒤): 윗면 = 날개 아랫면 − 0.5 (새들), 위 모서리 반경 RT_W.
        뒷전 뒤 40 mm: 원래 꼬리콘 높이·반경으로 매끈하게."""
        g = self.g
        x = min(max(x, 0.0), float(self.F.L))
        region = region or self.region(x)
        f = g.fus_at(x)
        w, zt, zb, rc = f.w, f.zt, f.zb, f.rc
        z0 = float(self.F.st[0].zt)                          # 코 끝 높이 (-5)
        if x < self.XN:                                      # 코 (옆·바닥·폭): 타원 사분원, 끝에서 기울기 0
            e = math.sqrt(max(0.0, 1 - (1 - x / self.XN) ** 2))
            wN, zbN, rcN = self._n_end
            w = wN * e
            zb = z0 + (zbN - z0) * e
        rt = None
        if region == "front":
            if x < self.XT:
                zt = z0 + (self.zH - z0) * math.sqrt(max(0.0, 1 - (1 - x / self.XT) ** 2))
            else:
                zt = self.zH
        else:
            if x <= self.wx1:
                zt = self.lower(max(x, self.xLEf), self.WING_CLR)
                rt = rc + (self.RT_W - rc) * self._ss((x - self.xLEf) / self.RT_IN)
            elif x <= self.wx1 + 40:
                zte = self.lower(self.wx1, self.WING_CLR)
                s_ = self._ss((x - self.wx1) / 40.0)
                zt = zte * (1 - s_) + f.zt * s_
        hh = (zt - zb) / 2
        if x < self.XN:
            full = min(w, hh)
            rc = full + (min(self._n_end[2], full) - full) * self._ss(x / self.XN) if full > 0 else 0.0
        rc = min(rc, w, hh)
        if rt is None:
            rt = rc
            if region == "rear" and x > self.wx1:              # 뒷전 뒤 LT 동안 RT_W → rc
                rt = self.RT_W + (rc - self.RT_W) * self._ss((x - self.wx1) / self.RT_OUT)
        rt = min(rt, w, hh)
        return w, zt, zb, rc, rt

    # ---- 단면 ----
    def sec2(self, x, inset=0.0, region=None):
        """(w, zt, zb, r_bottom, r_top) — inset 만큼 안쪽"""
        w, zt, zb, rc, rt = self.prof(x, region)
        w, zt, zb = w - inset, zt - inset, zb + inset
        hh = (zt - zb) / 2
        return w, zt, zb, max(0.8, min(rc - inset, w, hh)), max(0.8, min(rt - inset, w, hh))

    def sec(self, x, inset=0.0, region=None):
        """(w, zt, zb, r) — r 는 위 모서리 반경 (윗면 관련 계산용; 아래는 bot_z 가 sec2 사용)"""
        w, zt, zb, rb, rt = self.sec2(x, inset, region)
        return w, zt, zb, rt

    def pts(self, x, inset=0.0, n=96, region=None):
        w, zt, zb, rb, rt = self.sec2(x, inset, region)
        q = math.pi / 2
        lzt = (zt - rt)          # 옆벽 위끝 z
        lzb = (zb + rb)          # 옆벽 아래끝 z
        segs = [
            (max(0.0, lzt - (lzt + lzb) / 2), lambda t: (w, (lzt + lzb) / 2 + t * (lzt - (lzt + lzb) / 2))),
            (q * rt, lambda t: (w - rt + rt * math.cos(t * q), lzt + rt * math.sin(t * q))),
            (2 * (w - rt), lambda t: (w - rt - 2 * (w - rt) * t, zt)),
            (q * rt, lambda t: (-(w - rt) - rt * math.sin(t * q), lzt + rt * math.cos(t * q))),
            (max(0.0, lzt - lzb), lambda t: (-w, lzt - (lzt - lzb) * t)),
            (q * rb, lambda t: (-(w - rb) - rb * math.cos(t * q), lzb - rb * math.sin(t * q))),
            (2 * (w - rb), lambda t: (-(w - rb) + 2 * (w - rb) * t, zb)),
            (q * rb, lambda t: ((w - rb) + rb * math.sin(t * q), lzb - rb * math.cos(t * q))),
            (max(0.0, (lzt + lzb) / 2 - lzb), lambda t: (w, lzb + t * ((lzt + lzb) / 2 - lzb))),
        ]
        P = sum(s_[0] for s_ in segs)
        out = []
        for i in range(n):
            s_ = P * i / n
            y = z = None
            for L, fn in segs:
                if L > 1e-9 and s_ <= L + 1e-12:
                    y, z = fn(s_ / L)
                    break
                s_ -= L
            if y is None:
                y, z = w, (lzt + lzb) / 2
            out.append(Vector(x, y, z))
        return out

    def wire(self, x, inset=0.0, region=None):
        return Wire([Edge.make_spline(self.pts(x, inset, region=region), periodic=True)])

    def top_z(self, x, y, inset=0.0):
        w, zt, zb, r = self.sec(x, inset)
        a = abs(y)
        if a <= w - r:
            z = zt
        else:
            d = min(a - (w - r), r)
            z = zt - r + math.sqrt(max(0.0, r * r - d * d))
        c = self.cut_z(x, inset)
        return min(z, c) if c is not None else z

    def bot_z(self, x, y, inset=0.0):
        w, zt, zb, r, _rt = self.sec2(x, inset)
        a = abs(y)
        if a <= w - r:
            return zb
        d = min(a - (w - r), r)
        return zb + r - math.sqrt(max(0.0, r * r - d * d))

    def arc_normal(self, x, y, inset):
        """윗면 모서리 원호 위 점(y 기준)과 바깥 법선 (y,z). 원호 중심은 inset 과 무관 (동심)."""
        w, zt, zb, r = self.sec(x, inset)
        yc, zc = w - r, zt - r
        s = 1 if y >= 0 else -1
        a = abs(y)
        if a <= yc:
            return Vector(x, y, zt), Vector(0, 0, 1)
        sn = min(1.0, (a - yc) / r)
        cs = math.sqrt(1 - sn * sn)
        return Vector(x, s * (yc + r * sn), zc + r * cs), Vector(0, s * sn, cs)

    # ---- 로프트 ----
    def _grid(self):
        """전역 로프트 단면 위치 (모든 바디가 같은 단면을 써야 안·밖 로프트 차집합이 안정적 — 다르면 OCC 불리언이 틀림)"""
        if "grid" in self._cache:
            return self._cache["grid"]
        L = float(self.F.L)
        xs = {float(s.x) for s in self.F.st}
        xs.update(float(v) for v in self.g.cuts("F"))
        xs.update((0.5, 1, 2, 3.5, 5, 7, 9.5, 12, 15, 20, 26, 33, 41, 50, 60, 72, 86))
        k = 0
        while k * 12.0 < L:
            xs.add(k * 12.0)
            k += 1
        dense = [(self.xLEf - 24, self.xLEf + 30, 3.0), (self.wx1 - 50, self.wx1 + 45, 5.0), (self.xLEf + 30, self.wx1 - 50, 8.0)]
        for d0, d1, st in dense:
            k = 0
            while d0 + k * st <= d1:
                xs.add(round(d0 + k * st, 3))
                k += 1
        xs.update((self.xLEf, self.wx1, self.xTEf))
        xs = sorted(x for x in xs if 0 < x < L)
        out = [xs[0]]
        for x in xs[1:]:
            if x - out[-1] >= 1.5:
                out.append(x)
        self._cache["grid"] = out
        return out

    def _xs(self, xa, xb, step=12.0):
        return [xa] + [x for x in self._grid() if xa + 0.75 < x < xb - 0.75] + [xb]

    def body(self, inset, xa, xb, fillet=True):
        """동체 겉면을 inset 만큼 안쪽으로 줄인 솔리드, x xa..xb (xa <= 0 이면 코 끝 꼭지점). fillet=False: 날개 뿌리 필렛 없이"""
        key = (round(inset, 3), round(xa, 3), round(xb, 3), fillet)
        if key in self._cache:
            return self._cache[key]
        if xa <= 0:
            # 코 끝: 꼭지점 로프트는 메시 균열 → x = NOSE_X0 (+inset) 의 아주 작은 평면 마개 (Ø ≈ 3, 타원 코라 눈에 안 띔)
            xt = NOSE_X0 + max(0.0, inset)
            xs = [xt] + [x for x in self._xs(0.0, xb) if x > xt + 0.4]
        else:
            xs = self._xs(xa, xb)
        # 등 페어링(앞) / 날개 새들(뒤) 은 x = xLEf 에서 나눠 따로 로프트 (같은 단면을 공유, 윗면 기울기만 꺾임 —
        # 한 로프트로 하면 꺾인 곳에서 스플라인이 출렁임)
        xsp = self.xLEf
        if xs[0] < xsp - 0.3 and xs[-1] > xsp + 0.3:
            fr = [x for x in xs if x < xsp - 0.75] + [xsp]
            rr = [xsp] + [x for x in xs if x > xsp + 0.75]
            wj = self.wire(xsp, inset, "front")                # 이음 단면 와이어 하나를 두 로프트가 같이 씀
            a = Solid.make_loft([self.wire(x, inset, "front") for x in fr[:-1]] + [wj], ruled=False)
            b = Solid.make_loft([wj] + [self.wire(x, inset, "rear") for x in rr[1:]], ruled=False)
            s = join_lofts(a, b, xsp)
        else:
            reg = "front" if xs[-1] <= xsp + 0.3 else "rear"
            s = Solid.make_loft([self.wire(x, inset, reg) for x in xs], ruled=False)
        # 날개 뿌리 필렛 (좌우)
        xs0, xs1 = self.wx0 + 1.0 + inset, self.wx1 + self.LT - inset
        if fillet and xa < xs1 and xb > xs0 and inset <= self.T + 0.15:     # 더 깊은 안쪽 바디(내부 파트용)는 필렛 없이 (필렛 속은 빈 공간)
            s0 = s
            for d in (0.0, 0.02, 0.05, 0.1, -0.03):             # OCC 가 특정 간격에서 틀린 솔리드를 내면 필렛을 아주 조금 바꿔 다시
                s = s0
                for sr in self.strake(inset + d, max(xa, xs0), min(xb, xs1)):
                    s = fuse(s, sr, mirror_y(sr))
                if s.is_valid and len(s.solids()) == 1 and _closed_mesh(s)[0] == 0:
                    break
            else:
                CUT_WARN.append(f"필렛 합치기 실패 (메시 열림/무효) inset {inset} x {xa:.0f}–{xb:.0f}")
        s = largest(s) if len(s.solids()) > 1 else s
        self._cache[key] = s
        return s

    # ---- 날개 뿌리 필렛 ----
    def rf(self, x):
        return self.RF_END + (self.RF_MAX - self.RF_END) * self._ss((x - self.wx0) / 45.0) * self._ss((self.wx1 - x) / 70.0)

    @staticmethod
    def _pod_y(sec_, z):
        w, zt, zb, r = sec_
        if z > zt - r:
            dz = min(z - (zt - r), r)
            return (w - r) + math.sqrt(max(0.0, r * r - dz * dz))
        if z < zb + r:
            dz = min((zb + r) - z, r)
            return (w - r) + math.sqrt(max(0.0, r * r - dz * dz))
        return w

    LF, LT = 0.0, 0.0            # 필렛은 날개 앞전~뒷전 구간만 (앞·뒤로 늘리면 불리언 실패)
    RT_OUT = 55.0                # 뒷전 뒤 이 길이 동안 동체 윗모서리 반경 RT_W → 원래 rc

    def s_rf(self, x):
        """필렛 반경: 앞전 앞 LF 에서 0 → 앞전 RF_END → 가운데 RF_MAX → 뒷전 RF_END → 뒷전 뒤 LT 에서 0"""
        if x < self.wx0 + 1.0:
            return self.RF_END
        if x > self.wx1:
            return max(0.8, self.RF_END * (1 - self._ss((x - self.wx1) / self.LT)))
        return self.rf(x)

    def s_level(self, x, inset):
        """필렛 윗면 높이: 날개 구간 = 날개 아랫면 −0.5, 앞: 앞전 높이 유지, 뒤: 동체 모서리 속으로 내려감"""
        if x < self.wx0 + 1.0:
            return self.cut_z(self.wx0 + 1.0, 0.0) - inset
        if x > self.wx1:
            r = self.sec(x, 0.0)[3]
            return self.cut_z(self.wx1, 0.0) - (0.75 * r + 0.5) * self._ss((x - self.wx1) / self.LT) - inset
        return self.cut_z(x, inset)

    def strake_pts(self, x, inset):
        """오른쪽 필렛 단면 (점 20개). 동체 옆면에서 날개 아랫면(또는 앞·뒤 연장부 윗면)까지 오목 원호."""
        so = self.sec(x, 0.0)
        si = self.sec(x, inset)
        zc0 = self.s_level(x, 0.0)
        zc = self.s_level(x, inset)
        Rf = self.s_rf(x)
        Cz = zc0 - Rf
        yw0 = self._pod_y(so, Cz)
        Cy = yw0 + Rf - 0.6                      # 원호 시작을 동체 벽 0.6 안쪽에 (접선 접촉은 불리언 실패)
        R = Rf + inset
        lip = min(1.2, 0.12 * Rf + 0.1)
        se = min(0.97, max(0.2, (zc - lip - Cz) / R))
        fe = math.asin(se)
        pts = []
        ztop = zc - 0.5                          # 동체 윗면(새들)보다 0.5 낮게 — 같은 높이면 불리언이 접면에서 실패
        zbot = Cz - 3.0
        for k in range(8):                       # 동체 안쪽 경계 (외피 안쪽 1.5): 위 → 아래
            z = ztop + (zbot - ztop) * k / 7
            y = self._pod_y(si, min(z, si[1] - 0.01)) - 1.5
            if z > si[1]:
                y = si[0] - si[3] - 1.5
            pts.append((y, z))
        for k in range(11):                      # 오목 원호 (벽 → 날개)
            f = fe * k / 10
            pts.append((Cy - R * math.cos(f), Cz + R * math.sin(f)))
        pts.append((pts[-1][0], ztop))
        return [Vector(x, y, z) for y, z in pts]

    def strake_wire(self, x, inset):
        """필렛 단면 와이어: 안쪽 경계 스플라인 + 선 + 오목 원호 스플라인 + 립 선 + 윗선 (모서리 5개 → 로프트 면 5개)"""
        P = self.strake_pts(x, inset)
        inn, arc, top = P[:8], P[8:19], P[19]
        es = [Edge.make_spline(inn), Edge.make_line(inn[-1], arc[0]), Edge.make_spline(arc),
              Edge.make_line(arc[-1], top), Edge.make_line(top, inn[0])]
        return Wire(es)

    def strake(self, inset, x0, x1):
        """필렛 솔리드 목록 (앞 연장 / 날개 구간 / 뒤 연장 을 따로 로프트 — 한 번에 하면 동체와 합칠 때 불리언 실패)"""
        brk = [x0] + [v for v in (self.wx0 + 1.0, self.wx1) if x0 + 2 < v < x1 - 2] + [x1]
        out = []
        for a, b in zip(brk[:-1], brk[1:]):
            n = max(2, int(math.ceil((b - a) / 12.0)) + 1)
            xs = [a + (b - a) * i / (n - 1) for i in range(n)]
            try:
                out.append(Solid.make_loft([self.strake_wire(x, inset) for x in xs], ruled=False))
            except Exception as e:  # noqa: BLE001
                CUT_WARN.append(f"필렛 로프트 실패 inset {inset} x {a:.0f}–{b:.0f}: {e}")
        return out

    def wing_tool(self, inset):
        """날개(y=0 단면)를 위로 쓸어 올린 영역 — 아랫면에서 (0.5 + inset) 아래부터 위 전부"""
        key = ("tool", round(inset, 3))
        if key in self._cache:
            return self._cache[key]
        P = self._lo_off(self.WING_CLR + inset)
        top = 400.0
        cv = [Vector(px, -160, pz) for px, pz in P]
        a, b = Vector(P[0][0], -160, top), Vector(P[-1][0], -160, top)
        f = Face(Wire([Edge.make_line(a, cv[0]), Edge.make_spline(cv), Edge.make_line(cv[-1], b), Edge.make_line(b, a)]))
        t = Solid.extrude(f, Vector(0, 320, 0))
        self._cache[key] = t
        return t

    def band(self, a, b, xa, xb, fillet=True):
        """겉면에서 a ~ b 깊이 사이의 띠 (x xa..xb)"""
        return cut(self.body(a, xa, xb, fillet), self.body(b, xa - 1, xb + 1, fillet))

    # ---- 해치 윤곽 ----
    def hw(self, x):
        return max(4.0, self.g.fus_at(x).w - 6.0)

    def outline_prism(self, d, xa, xb, z0=0.0, z1=150.0, step=4.0):
        n = max(8, int(math.ceil((xb - xa) / step)))
        xs = [xa + (xb - xa) * i / n for i in range(n + 1)]
        up = [Vector(x, self.hw(x) + d, z0) for x in xs]
        lo = [Vector(x, -(self.hw(x) + d), z0) for x in reversed(xs)]
        f = Face(Wire.make_polygon(up + lo, close=True))
        return Solid.extrude(f, Vector(0, 0, z1 - z0))


def rrect_prism(x0, x1, w, zt, zb, r):
    """정확한 둥근 사각형(YZ) 프리즘 x0..x1"""
    f = RectangleRounded(2 * w, zt - zb, r).faces()[0]
    pl = Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    f = pl.location * Pos(0, (zt + zb) / 2, 0) * f
    return Solid.extrude(f, Vector(x1 - x0, 0, 0))


# ====================================================================== 빌드
def build(g=None, verbose=True):
    g = g or geom.load()
    t_start = time.time()
    fz = Fus(g)
    F, K, W, P = g.fus, g.K, g.wing, g.payload
    T = fz.T
    L = float(F.L)
    cutsF = [float(c) for c in g.cuts("F")]
    hx1, hx2 = float(K.hatch.x1), float(K.hatch.x2)
    sad = K.sad
    zSad = float(F.zSad)
    zPl = float(sad.zPl)                       # 보강판 윗면 (= zSad − tF)
    fw = K.fw
    gear = K.gear
    parts: dict[str, Part] = {}

    def log(msg):
        if verbose:
            print(f"  [{time.time() - t_start:6.1f}s] {msg}", flush=True)

    # ------------------------------------------------------------ 공통: 위쪽 비움(해치·새들판 자리)
    def top_clear(x, grow=0.0):
        """x 위치 내부 링 부품이 해치 칼선/립 또는 새들 보강판과 겹치지 않게 지울 영역"""
        sh = []
        if hx1 - 12 <= x <= hx2 + 12:
            h = fz.hw(min(max(x, hx1), hx2)) + 4.5 - grow
            zs = fz.top_z(x, h, T) - 3.0
            sh.append(box(x - 30, x + 30, -h, h, zs + grow, 200))
        if sad.x0 - 2 <= x <= sad.x1 + 2:
            sh.append(box(x - 30, x + 30, -200, 200, zPl - float(sad.tPlate) - 0.3 + grow, 200))
        return fuse(None, *sh) if sh else None

    # ------------------------------------------------------------ 분할면 이음: 외피 일체 플랜지 + M3 나사 (접착 없음)
    # 앞 조각(A, x ≤ c): 링 x c−4..c + 나사 보스 Ø12 x c−6..c (Ø3.5 + 앞면 카운터보어 Ø6×3.2) + 핀 소켓 Ø4.3×4.5
    # 뒤 조각(B, x ≥ c): 링 x c..c+3 (깊이 4.5) + 인서트 보스 Ø12 x c..c+8 (Ø4.2×6.7, 맞댐면에서 압입) + 출력 핀 Ø4×4
    # 나사 3개 = 좌우 옆 가운데 + 바닥 가운데, 핀 2개 = 아래 모서리 45°. 위(해치·새들)는 비움 → U 자 링.
    J_RING, J_BOSS_D, J_PIN_D, J_IN = 6.0, 12.0, 10.0, T + 5.0
    JA_T, JB_T, JA_BOSS, JB_BOSS = 4.0, 3.0, 6.0, 8.0
    PIN_D, PIN_L, SOCK_D, SOCK_L = 4.0, 4.0, 4.3, 4.5

    def joint_pts(c):
        w, zt, zb, rb, rt = fz.sec2(c, J_IN)
        zmid = ((zt - rt) + (zb + rb)) / 2
        scr = [(w, zmid), (-w, zmid), (0.0, zb)]
        q = math.sqrt(0.5)
        pins = [(s * ((w - rb) + rb * q), (zb + rb) - rb * q) for s in (1, -1)]
        return scr, pins

    def joint_top_cut(c, grow=0.0):
        if sad.x0 - 2 <= c <= sad.x1 + 2:       # 새들·FC 유닛이 이 분할면을 지나 끼워짐 → 너트블록 아래까지 비움
            zc_ = zPl - float(sad.tPlate) - float(sad.blk.h) - 1.5 + grow
            return box(c - 30, c + 30, -200, 200, zc_, 200)
        return top_clear(c, grow)

    def joint_body(c, side, grow=0.0):
        """이음 덩어리 (구멍 전). side 'A' (앞 조각 뒤끝) / 'B' (뒤 조각 앞끝)"""
        scr, pins = joint_pts(c)
        if side == "A":
            x0r, x1r = c - JA_T - grow, c + grow
            sh = [fz.band(T * 0.5, T + J_RING + grow, x0r, x1r, False)]
            for (y, z) in scr:
                sh.append(cyl((c - JA_BOSS - grow, y, z), (1, 0, 0), JA_BOSS + 2 * grow, J_BOSS_D + 2 * grow))
            for (y, z) in pins:
                sh.append(cyl((c - JA_BOSS - grow, y, z), (1, 0, 0), JA_BOSS + 2 * grow, J_PIN_D + 2 * grow))
            xa_, xb_ = c - JA_BOSS - 1 - grow, c + grow
        else:
            sh = [fz.band(T * 0.5, T + 4.5 + grow, c - grow, c + JB_T + grow, False)]     # 깊이 4.5 (출력 시 오버행 ≤ 4)
            for (y, z) in scr:
                sh.append(cyl((c - grow, y, z), (1, 0, 0), JB_BOSS + 2 * grow, J_BOSS_D + 2 * grow))
                tip = Solid.make_cone(J_BOSS_D / 2 + grow, 1.0, 5.0 + grow,
                                      Plane(origin=Vector(c + JB_BOSS - 0.01, y, z), z_dir=Vector(1, 0, 0)))
                sh.append(tip)
            for (y, z) in pins:
                sh.append(cyl((c - grow, y, z), (1, 0, 0), 4.0 + 2 * grow, J_PIN_D + 2 * grow))
                sh.append(Solid.make_cone(J_PIN_D / 2 + grow, 1.0, 4.0 + grow,
                                          Plane(origin=Vector(c + 3.99, y, z), z_dir=Vector(1, 0, 0))))
            xa_, xb_ = c - grow, c + JB_BOSS + 6 + grow
        # 링(띠)은 이미 겉면 안쪽 — 보스만 겉면(T/2)으로 자름 (같은 로프트 면끼리 common 은 OCC 가 실패)
        nr = 1
        bos = common(fuse(None, *sh[nr:]), fz.body(T * 0.5, xa_ - 1, xb_ + 1, False))
        J = fuse(fuse(None, *sh[:nr]), bos)
        tc = joint_top_cut(c, grow)
        J = cut(J, tc) if tc is not None else J
        if side == "B" and grow == 0.0:          # 출력 핀 (앞으로 PIN_L, 끝 0.6 챔퍼)
            for (y, z) in pins:
                pn = fuse(cyl((c - PIN_L + 0.6, y, z), (1, 0, 0), PIN_L - 0.6 + 0.3, PIN_D),
                          Solid.make_cone(PIN_D / 2 - 0.6, PIN_D / 2, 0.6, Plane(origin=Vector(c - PIN_L, y, z), z_dir=Vector(1, 0, 0))))
                J = fuse(J, pn)
        return J

    def joint_holes(S, c, side, hwl, ins):
        scr, pins = joint_pts(c)
        if side == "A":
            for (y, z) in scr:
                S = cut(S, cl.clearance_hole((c - JA_BOSS, y, z), (1, 0, 0), length=JA_BOSS, counterbore=True, log=hwl,
                                             label="M3×8 분할면 이음 (머리 앞면 카운터보어)"))
            for (y, z) in pins:
                S = cut(S, cyl((c + 0.5, y, z), (-1, 0, 0), SOCK_L + 0.5, SOCK_D))
                hwl.add("bore", (c, y, z), (-1, 0, 0), label="이음 핀 소켓 Ø4.3×4.5", d=SOCK_D, length=SOCK_L)
        else:
            for (y, z) in scr:
                S = cut(S, cl.insert_hole((c, y, z), (1, 0, 0), log=hwl, label="M3 인서트 분할면 이음"))
                S = cut(S, cyl((c + cl.INSERT_DEPTH - 0.1, y, z), (1, 0, 0), 4.0, cl.SCREW_D))
                ins.append(((c, y, z), (1, 0, 0)))
        return S

    keepout = None
    for c in cutsF:
        for sd in ("A", "B"):
            k = joint_body(c, sd, 0.4)
            keepout = k if keepout is None else fuse(keepout, k)
    log("이음 금지영역")

    # ------------------------------------------------------------ 바닥 나사 패드 (외피 안쪽 두께 4.4 → 아래에서 머리 카운터보어 Ø6×3.2)
    PAD_T, PAD_D = 4.4, 12.0

    def floor_pad(x, y):
        zp = max(fz.bot_z(x + dx, y + dy) for dx in (-3.5, 0, 3.5) for dy in (-3.5, 0, 3.5)) + PAD_T
        zs = fz.bot_z(x, y)
        pad = common(cyl((x, y, zs - 3), (0, 0, 1), zp - zs + 3, PAD_D), fz.body(T * 0.5, x - 8, x + 8, False))
        return pad, zs, zp

    tray_scr_x = [115.0, 265.0]
    sfc_col = [(603.0, 20.0), (603.0, -20.0)]
    floor_scr = [(x, 0.0) for x in tray_scr_x] + sfc_col
    FP = {p: floor_pad(*p) for p in floor_scr}
    log("바닥 패드")

    # ------------------------------------------------------------ 해치 관련 공통
    xs_h = round((hx1 + hx2) / 2)                 # 해치 분할
    xm_a = xs_h - 14.0                             # 앞 해치(a) 뒤쪽 자석 (해치 2장이 따로 열림 → 접착·다월 없음)
    mags = [(float(K.hatch.xm), s) for s in (1, -1)] + [(float(K.hatch.xr), s) for s in (1, -1)] + [(xm_a, s) for s in (1, -1)]
    MAG_D, MAG_H = 6.2, 3.2                        # Ø6×3 N52 + 0.2 / 깊이
    PAD_IN = 4.0                                   # 해치 패드 깊이 (외피 안쪽에서)

    def mag_geom(xm, s):
        h = fz.hw(xm)
        ym = s * (h - 5.0)
        p_h, n = fz.arc_normal(xm, ym, T + PAD_IN)          # 해치 패드 아랫면 점
        p_f, _ = fz.arc_normal(xm, ym, T + PAD_IN + 0.1)    # 동체 패드 윗면 점
        ylo, yhi = (h - 11.0, h - 0.6) if s > 0 else (-(h - 0.6), -(h - 11.0))      # 해치 윤곽(−0.3)과 면이 겹치지 않게
        hatch_pad = common(fz.band(T * 0.5, T + PAD_IN, xm - 6, xm + 6), box(xm - 6, xm + 6, ylo, yhi, 0, 200))
        hatch_pocket = cyl(p_h - n * 0.35, n, MAG_H + 0.35, MAG_D)      # 입구 쪽으로 0.35 넘겨 자름 (곡면과 거의 겹치는 마개 → 메시 균열)
        cy0, cy1 = (h + 0.3, h + 4.0) if s > 0 else (-(h + 4.0), -(h + 0.3))
        fy0, fy1 = (h - 11.0, h + 4.0) if s > 0 else (-(h + 4.0), -(h - 11.0))
        col = common(fz.band(T * 0.5, T + PAD_IN + 4.0, xm - 7, xm + 7), box(xm - 7, xm + 7, cy0, cy1, 0, 200))
        shelf = common(fz.band(T + PAD_IN + 0.1, T + PAD_IN + 4.0, xm - 7, xm + 7), box(xm - 7, xm + 7, fy0, fy1, 0, 200))
        fus_pad = fuse(col, shelf)
        fus_pocket = cyl(p_f + n * 0.35, -n, MAG_H + 0.35, MAG_D)
        cy0c, cy1c = (h - 11.5, h + 0.05) if s > 0 else (-(h + 0.05), -(h - 11.5))
        clear = common(fz.band(T * 0.5, T + PAD_IN + 0.1, xm - 6.5, xm + 6.5), box(xm - 6.5, xm + 6.5, cy0c, cy1c, 0, 200))
        return hatch_pad, hatch_pocket, fus_pad, fus_pocket, clear, (p_h, p_f, n)

    MG = {(xm, s): mag_geom(xm, s) for xm, s in mags}
    log("자석 패드")

    # ------------------------------------------------------------ 외피 분할 조각
    sock_x0 = float(fw.x0) - float(fw.lip)              # 방화벽 턱 앞 (789)
    fw_scr_x = sock_x0 + 4.0                            # 반경 볼트 x (턱 6 의 가운데보다 약간 뒤 → 보스 벽 ≥ 1.6)
    # 반경 볼트 z: parts.js 값(40.97 / 17.03)은 방화벽 모서리 R 에 너무 가까워 인서트 벽 1.6 이 안 나옴 → 모서리 쪽에서 1.5 안으로
    _fwzc, _fwhh, _fwrc = float(fw.zc), float(fw.hh), float(fw.rc)
    _zlim = _fwhh - _fwrc + 3.6                         # 중심에서 ± 이 값 이내
    fw_scr = [(float(yy), _fwzc + max(-_zlim, min(_zlim, float(zz) - _fwzc))) for (yy, zz) in fw.scr]
    edges = [0.0] + cutsF + [L]
    shell_meta_common = {
        "construction_choice": "shell — 실제 얇은 외피 tF %.2f (LW-PLA 2줄 벽 0.44×2), 채움 없음. 내부 립·자석 패드·소켓·날개 뿌리 필렛 일체" % T,
        "print": "코가 위 (뒤 분할면을 베드에), 서포트 없음. 립/패드 아래 오버행 ≤ 4 mm",
    }
    for k in range(len(edges) - 1):
        xa, xb = edges[k], edges[k + 1]
        name = f"fus_shell_s{k}"
        hwl = cl.HwLog()
        outer = fz.body(0.0, xa, xb)
        inner = fz.body(T, xa - 1 if xa > 0 else 0.0, xb + 1)
        S = cut(outer, inner)
        notes = []
        # 날개 새들: 동체 윗면 = 날개 아랫면 − 0.5 (Fus.body 가 날개 모양으로 잘라냄) → 받침 채움 필요 없음
        if xa < fz.xTEf and xb > fz.xLEf:
            notes.append(f"Mugin 식 날개-동체 블렌드: 등 페어링이 코에서 날개 앞전 높이(z {fz.zH:.1f})까지 오르고, x {fz.xLEf:.1f}–{fz.xTEf:.1f} 은 "
                         f"날개 아랫면 −{fz.WING_CLR} 로 잘린 새들 + 좌우 오목 필렛 R {fz.RF_END:g}–{fz.RF_MAX:g} (날개는 위로 들어 떼어냄)")
        # 해치 립 (옆 + 뒤, 앞은 해치 혀가 들어감)
        if xa < hx2 + 4 and xb > hx1:
            lx0, lx1 = max(xa, hx1), min(xb, hx2 + 4)
            zl = min(fz.top_z(x, fz.hw(x) + 4, T) for x in [lx0 + (lx1 - lx0) * i / 8 for i in range(9)]) - 3
            reg = cut(fz.outline_prism(4.0, hx1, hx2 + 4, zl), fz.outline_prism(-4.0, hx1 - 1, hx2 - 4, zl - 1))
            reg = common(reg, box(lx0, lx1, -200, 200, zl, 200))
            lip = common(fz.band(T * 0.5, T + 1.6, lx0 - 0.5, lx1 + 0.5), reg)
            S = fuse(S, lip)
            # 자석 패드 (동체 쪽)
            for (xm, s), mg in MG.items():
                if xa + 8 <= xm <= xb - 8:
                    S = cut(fuse(S, mg[2]), mg[3])
            # 해치 개구부 (칼선 0.6 = 양쪽 0.3)
            opening = cut(fz.outline_prism(0.3, hx1 - 0.3, hx2 + 0.3, 0), fz.body(T + 0.1, xa - 1 if xa > 0 else 0, xb + 1))
            S = cut(S, opening)
            for (xm, s), mg in MG.items():
                if xa + 8 <= xm <= xb - 8:
                    S = cut(S, mg[4])
                    hwl.add("magnet", mg[5][1], -mg[5][2], label="Ø6×3 N52 자석 포켓 Ø6.2×3.2 (동체)")
            notes.append(f"해치 개구부 x {hx1:g}–{hx2:g} (동체 반폭 −6, 칼선 0.6), 립 8×1.6 (4 mm 걸침) 옆·뒤")
        if xa <= 0:
            notes.append("코: 타원(달걀형) 닫힌 외피 — 카메라 구멍·턱 창 없음, 옆·위에서 접선 연속")
        # 분할면 이음 플랜지 (앞끝 = B, 뒤끝 = A)
        ins_s = []
        for c, sd in ((xa, "B"), (xb, "A")):
            if any(abs(c - q) < 1e-6 for q in cutsF):
                S = fuse(S, joint_body(c, sd))
                S = joint_holes(S, c, sd, hwl, ins_s)
                notes.append(f"x {c:g} 이음 ({'뒤 조각 앞끝: 인서트 3 + 핀 2' if sd == 'B' else '앞 조각 뒤끝: M3×8 통과 3 (카운터보어) + 핀 소켓 2'})")
        # 바닥 나사 패드 (트레이 · 새들FC 유닛 고정, 머리는 아래 카운터보어에 묻힘)
        for (px, py), (pad, zs, zp) in FP.items():
            if xa + 8 < px < xb - 8:
                S = fuse(S, pad)
                S = cut(S, cl.clearance_hole((px, py, zs), (0, 0, 1), length=zp - zs + 0.5, counterbore=True, log=hwl,
                                             label="M3×8 바닥 나사 (머리 Ø6×3.2 묻힘)"))
                notes.append(f"바닥 나사 패드 ({px:g}, {py:g}) 두께 {PAD_T}")
        # 날개 볼트 통과 (새들 외피)
        for b in sad.bolts:
            for s in (1, -1):
                if xa < b.x < xb:
                    S = cut(S, cl.clearance_hole((b.x, s * b.y, fz.top_z(b.x, b.y) + 0.5), (0, 0, -1), length=6, counterbore=False, log=hwl,
                                                 label="M3 날개 볼트 통과 (머리는 날개 쪽 카운터보어)"))
        # 배선 슬롯
        sl = sad.slot
        if xa < sl.x1 and xb > sl.x0:
            S = cut(S, box(max(xa, sl.x0), min(xb, sl.x1), -sl.w / 2, sl.w / 2, 40, 80))
            notes.append(f"배선 슬롯 x {sl.x0}–{sl.x1} × {sl.w}")
        # 기어 볼트 통과
        for a_ in gear.arch:
            for yb_ in gear.boltY:
                if xa < a_.x < xb:
                    S = cut(S, cl.clearance_hole((a_.x, yb_, fz.bot_z(a_.x, yb_) - 1), (0, 0, 1), length=6, counterbore=False,
                                                 log=hwl, label="M3 기어 볼트 통과"))
        # 꼬리 끝: 방화벽 소켓 (외피 안쪽을 방화벽 윤곽 +0.1 까지 채움 + 앞 멈춤턱 1.5)
        if xb >= L - 1e-6:
            fwp = (float(fw.w), float(fw.zt), float(fw.zb), float(fw.rc))
            sock = fz.body(T * 0.5, sock_x0 - 5, L)
            sock = cut(sock, rrect_prism(sock_x0, L + 1, fwp[0] + 0.1, fwp[1] + 0.1, fwp[2] - 0.1, fwp[3] + 0.1))
            sock = cut(sock, rrect_prism(sock_x0 - 6, sock_x0 + 0.1, fwp[0] - 1.4, fwp[1] - 1.4, fwp[2] + 1.4, fwp[3] - 1.4))
            S = fuse(S, sock)
            for (yy, zz) in fw_scr:
                s = 1 if yy > 0 else -1
                S = cut(S, cl.clearance_hole((fw_scr_x, s * (fz.sec(fw_scr_x)[0] + 0.5), zz), (0, -s, 0),
                                             length=fz.sec(fw_scr_x)[0] - fwp[0] + 1.0, counterbore=False, log=hwl,
                                             label="M3 방화벽 반경 볼트 통과 (버튼 머리, 외피 위)"))
            notes.append(f"방화벽 소켓 x {sock_x0:g}–{L:g}: 외피 안쪽을 방화벽 윤곽+0.1 로 채움 (꼬리콘 벽 ≥ 2.4 권장 대응), 앞 멈춤턱 1.5")
        S = largest(S) if len(S.solids()) > 1 else S
        parts[name] = Part(name, S, "LW", "shell", NOSE_UP, hwl, inserts=ins_s,
                           meta={**shell_meta_common, "x_range": [xa, xb], "notes": notes})
        log(f"{name} 완료")

    # ------------------------------------------------------------ 해치
    hwl_a, hwl_b = cl.HwLog(), cl.HwLog()
    H = cut(fz.body(0.0, hx1 - 12, hx2 + 2), fz.body(T, hx1 - 13, hx2 + 3))
    H = common(H, fz.outline_prism(-0.3, hx1 + 0.3, hx2 - 0.3, 0))
    H = cut(H, cyl((hx2, 0, 0), (0, 0, 1), 150, float(K.hatch.notch)))
    # 앞 걸쇠 혀 2
    tY, tW, tL = float(K.hatch.tongY), float(K.hatch.tongW), float(K.hatch.tongL)
    for s in (1, -1):
        y0, y1 = s * tY - tW / 2, s * tY + tW / 2
        tg = common(fz.band(T + 0.1, T + 1.7, hx1 - tL - 1, hx1 + 9), box(hx1 - tL, hx1 + 8, y0, y1, 0, 200))
        tga = common(fz.band(T * 0.5, T + 1.7, hx1, hx1 + 9), box(hx1 + 0.3, hx1 + 8, y0, y1, 0, 200))
        H = fuse(H, tg, tga)
    # 자석 패드 (해치 쪽)
    for (xm, s), mg in MG.items():
        H = cut(fuse(H, mg[0]), mg[1])
    # 가로 보강 리브 (xm)
    xm0 = float(K.hatch.xm)
    H = fuse(H, common(fz.band(T * 0.5, T + 4, xm0 - 3, xm0 + 3), box(xm0 - 2, xm0 + 2, -(fz.hw(xm0) - 11), fz.hw(xm0) - 11, 0, 200)))
    # 분할: 해치 2장이 따로 열림 (칼선 0.3). 뒤 해치(b) 앞끝에 턱(레지) — 앞 해치(a) 뒤끝이 그 위에 얹힘. 접착·다월 없음
    hs = fz.hw(xs_h)
    KERF = 0.15
    HA = largest(common(H, box(hx1 - 30, xs_h - KERF, -200, 200, -200, 200)))
    HB = largest(common(H, box(xs_h + KERF, hx2 + 30, -200, 200, -200, 200)))
    ledge = fuse(common(fz.band(T + 0.1, T + 3.5, xs_h - 8, xs_h + 1), box(xs_h - 7, xs_h + 0.5, -(hs - 12), hs - 12, 0, 200)),
                 common(fz.band(T * 0.5, T + 3.5, xs_h - 1, xs_h + 6), box(xs_h + 0.3, xs_h + 5, -(hs - 12), hs - 12, 0, 200)))
    HB = fuse(HB, ledge)
    for (xm, s), mg in MG.items():
        (hwl_a if xm < xs_h else hwl_b).add("magnet", mg[5][0], mg[5][2], label="Ø6×3 N52 자석 포켓 Ø6.2×3.2 (해치)")
    hmeta = {"construction_choice": shell_meta_common["construction_choice"],
             "print": "뒤끝 면을 베드에 세워서 (외피가 수직 벽) — 서포트 없음",
             "joint": f"해치 2장 따로: b(x {xs_h}–{hx2:g}) 를 먼저 자석 4개로 닫고, a(x {hx1:g}–{xs_h}) 는 앞 혀 2개를 외피 아래로 넣고 "
                      f"뒤끝을 b 의 턱(7 mm) 위에 얹어 자석 2개로 닫음",
             "notes": [f"해치 x {hx1:g}–{hx2:g}, 동체 반폭 −6 윤곽, 칼선 0.6 (양쪽 0.3), 두 해치 사이 0.3",
                       f"앞 걸쇠 혀 {tW:g}×{tL:g} ×2 (y ±{tY:.1f}) — 동체 외피 아래로 들어감",
                       f"자석 Ø6×3 6쌍 (x {xm_a:g}, {float(K.hatch.xm):g}, {float(K.hatch.xr):g}), 립 위(해치 가장자리 −5)",
                       f"손가락 홈 Ø{K.hatch.notch} (뒤), 가로 리브 4×4 (x {xm0:g})"]}
    parts["fus_hatch_a"] = Part("fus_hatch_a", HA, "LW", "shell", NOSE_UP, hwl_a, meta=dict(hmeta, x_range=[hx1, xs_h]))
    parts["fus_hatch_b"] = Part("fus_hatch_b", largest(HB), "LW", "shell", NOSE_UP, hwl_b, meta=dict(hmeta, x_range=[xs_h, hx2]))
    log("해치 완료")

    # ------------------------------------------------------------ 기어 마운트 (링 프레임 + 하드포인트 한 몸) + 뒤 쐐기
    # 기어 볼트(M3, 아래에서) 가 기어 다리 → (쐐기) → 외피 → 마운트 인서트를 한 번에 조임 → 접착 없음
    def frame(x0, depth, thick=2.5):
        fr = fz.band(T + 0.05, T + depth, x0 - thick / 2, x0 + thick / 2)
        tc = top_clear(x0)
        return cut(fr, tc) if tc is not None else fr

    gx = [float(a.x) for a in gear.arch]
    hpL, hpW, hpT = float(gear.hp.L), float(gear.hp.W), float(gear.hp.t)
    rods = [(float(r[0]), float(r[1])) for r in fw.rods]
    lon_d = 4.0
    frame_x = []
    gear_len = {}
    for i, a_ in enumerate(gear.arch):
        xg = float(a_.x)
        hwl = cl.HwLog()
        x0 = xg - hpL / 2 - 1.25
        frame_x.append(x0)
        FR = frame(x0, 6.0)
        extra = ""
        if i == len(gx) - 1:       # 뒤: 롱저론 가로대 + 소켓
            zr = rods[0][1]
            inner = fz.body(T + 0.05, x0 - 1.25, x0 + 1.25)
            FR = fuse(FR, common(inner, box(x0 - 1.25, x0 + 1.25, -200, 200, zr - 7, zr + 7)))
            for (yy, zz) in rods:
                FR = fuse(FR, common(cyl((x0 - 1.25, yy, zz), (1, 0, 0), 11.25, 8.6), fz.body(T + 0.05, x0 - 2, x0 + 11)))
            extra = f" + 롱저론 가로대 z {zr - 7:.0f}–{zr + 7:.0f}, Ø4 롱저론 구멍 Ø4.2 보스 Ø8.6×10 (y ±{abs(rods[0][0]):.1f})"
        # 하드포인트 겉면/프레임 이음 방식: OCC 메시가 열리는 경우가 있어 몇 가지 (겉면 inset, 프레임 겹침) 를 차례로 시도
        for hp_in, ov in ((T + 0.1, 0.0), (T + 0.05, 0.01), (T + 0.1, 1.0), (T + 0.15, 0.0), (T + 0.2, 0.5)):
            hwl = cl.HwLog()
            inner = fz.body(hp_in, xg - hpL / 2 - 2, xg + hpL / 2 + 2)
            sl_ = math.degrees(math.atan((fz.bot_z(xg + 5, 0, T + 0.05) - fz.bot_z(xg - 5, 0, T + 0.05)) / 10))
            z0f = fz.bot_z(xg, 0, T + 0.05)
            slab = Pos(xg, 0, z0f) * Rot(0, -sl_, 0) * box(-40, 40, -hpW / 2, hpW / 2, -100, hpT)
            HP = common(common(inner, slab), box(xg - hpL / 2 - ov, xg + hpL / 2, -hpW / 2, hpW / 2, -200, 0))
            HP = fuse(FR, HP)
            ins = []
            zbolt = []
            for yb_ in gear.boltY:
                zf = [fz.bot_z(xg + dx, yb_, T + 0.05) for dx in (-4.5, 0, 4.5)]
                ze = max(zf) + hpT / math.cos(math.radians(sl_)) + 0.5
                HP = fuse(HP, common(cyl((xg, yb_, min(zf) - 1), (0, 0, 1), ze - min(zf) + 1, 9.0), inner))
                HP = cut(HP, cyl((xg, yb_, ze), (0, 0, 1), 20, 9.2))
                HP = cut(HP, cl.insert_hole((xg, yb_, ze), (0, 0, -1), log=hwl, label="M3 인서트 기어 볼트"))
                HP = cut(HP, cyl((xg, yb_, ze - cl.INSERT_DEPTH + 0.1), (0, 0, -1), 30, cl.SCREW_D))
                ins.append(((xg, yb_, ze), (0, 0, -1)))
                zbolt.append(ze)
            if i == len(gx) - 1:
                for (yy, zz) in rods:
                    HP = cut(HP, cl.bore((x0 - 1.25, yy, zz), (1, 0, 0), 11.25, lon_d, log=hwl, label="Ø4 롱저론 통과"))
            HP = cut(HP, keepout)
            HP = largest(HP)
            if HP.is_valid and _closed_mesh(HP)[0] == 0:
                break
            log(f"기어 마운트 {xg:g}: 메시 열림 → 다른 방식으로 다시 (inset {hp_in:.2f}, 겹침 {ov})")
        nm = f"fus_gear_mount_{xg:.0f}"
        # 볼트 길이: 기어 다리 tG + 쐐기 + 외피 바깥 → 인서트 위끝 − 1 (나사산 물림)
        zbot = min(fz.bot_z(xg, yb_) for yb_ in gear.boltY)
        zw = None
        if float(a_.wedge) > 0:
            wt = float(gear.wTop) / 2
            zw = min(fz.bot_z(xg + dx, yy) for dx in (-hpL / 2, 0, hpL / 2) for yy in (0, wt)) - 1.5
        zlow = (zw if zw is not None else zbot) - float(gear.tG)
        need = max(zbolt) - 1.0 - zlow
        gear_len[nm] = need
        parts[nm] = Part(nm, largest(HP), "PLA", "solid", NOSE_DOWN, hwl, inserts=ins, meta={
            "construction_choice": "solid PLA (하중 부품, 벽 5줄 · 채움 100 %)",
            "what": f"기어 마운트 x {xg:g}: 앞 링 프레임 x {x0:g} (깊이 6 × 2.5){extra} + 바닥 하드포인트 {hpL:g}×{hpW:g}×{hpT:g} (바닥 곡면 따라), 인서트 보스 Ø9",
            "bolts": f"아치 볼트 M3 ×{len(gear.boltY)} (y {', '.join(f'{v:g}' for v in gear.boltY)}), 아래에서 외피 Ø3.5 → 인서트 (나사 물림 길이 기준 {need:.1f} mm)",
            "fix": "기어 볼트가 외피를 사이에 두고 마운트를 조임 — 접착 없음",
            "merge": "예전 fus_frame_* + fus_gear_hp_* 2개 → 1개", "print": "프레임 앞면을 베드에 (x 위로)"}, fill=1.0)
        if zw is not None:
            hwl2 = cl.HwLog()
            WG = cut(box(xg - hpL / 2, xg + hpL / 2, -wt, wt, zw, 0), fz.body(0.0, xg - hpL / 2 - 2, xg + hpL / 2 + 2))
            for yb_ in gear.boltY:
                WG = cut(WG, cl.clearance_hole((xg, yb_, zw), (0, 0, 1), length=40, counterbore=False, log=hwl2, label="M3 기어 볼트 통과"))
            nm2 = f"fus_gear_wedge_{xg:.0f}"
            parts[nm2] = Part(nm2, largest(WG), "PLA", "solid", UPRIGHT, hwl2, meta={
                "construction_choice": "solid PLA",
                "what": f"뒤 아치 쐐기 x {xg:g}: 윗면 동체 바닥 곡면, 아랫면 z {zw:.1f} 수평 (바닥 기울기 {a_.slope:.1f}° 보정, 최대 {fz.bot_z(xg + hpL / 2, 0) - zw:.1f} mm)",
                "fix": "기어 볼트로 기어 다리와 외피 사이에 끼워 조임", "print": "수평 아랫면을 베드에"}, fill=1.0)
    log("기어 마운트 완료")

    # ------------------------------------------------------------ 배터리 트레이 (레일 일체 U 채널, 한 조각, 바닥 나사 2)
    bat = K.bat
    z1 = float(bat.z1)
    tb = float(bat.t)
    TRAY_L = 232.0                             # 한 조각 (베드 240 안)
    tx0 = float(bat.x1)                        # 배터리 앞끝 (코 안쪽, 카메라 칸 없어짐)
    tx1 = min(tx0 + TRAY_L, frame_x[0] - 1.25 - 2.5)

    def tray(xa, xb):
        inner = fz.body(T + 1.0, xa - 1, xb + 1)
        pl = common(inner, box(xa, xb, -200, 200, z1, z1 + tb))
        fl = common(fz.band(T + 0.05, T + 1.65, xa - 1, xb + 1), box(xa, xb, -200, 200, z1 - 8, z1 + tb))
        return fuse(pl, fl)
    TA = tray(tx0, tx1)
    hwl = cl.HwLog()
    ins = []
    for bx in tray_scr_x:                      # 바닥 나사 보스 (아래에서 인서트)
        zp = FP[(bx, 0.0)][2] + 0.2
        TA = fuse(TA, cyl((bx, 0, zp), (0, 0, 1), z1 + 0.5 - zp, 9.0))
    xs_slot = []
    xc = float(g.parts.xBat)
    for f_ in (-0.3, 0.3):
        xs_slot.append(round(min(max(xc + f_ * float(bat.len), tx0 + 14), tx1 - 14), 1))
    xs_slot.append(round(tx1 - 18, 1))
    ys = float(bat.bw) / 2 + 4
    slots = [box(x - 11, x + 11, s * ys - 1.5, s * ys + 1.5, z1 - 30, z1 + 10) for x in xs_slot for s in (1, -1)]
    holes = []
    x = tx0 + 18
    while x < tx1 - 12:
        if all(abs(x - q) > 22 for q in xs_slot) and all(abs(x - q) > 16 for q in tray_scr_x):
            holes.append(cyl((x, 0, z1 - 5), (0, 0, 1), 15, 18.0))
        x += 30
    TA = cut(TA, *slots, *holes, keepout)
    for bx in tray_scr_x:
        zp = FP[(bx, 0.0)][2] + 0.2
        TA = cut(TA, cl.insert_hole((bx, 0, zp), (0, 0, 1), log=hwl, label="M3 인서트 트레이 바닥 나사"))
        ins.append(((bx, 0, zp), (0, 0, 1)))
    tmeta = {"construction_choice": "solid PLA (벽 4줄, 채움 100 %)", "print": "트레이 윗면을 베드에 (뒤집어서), 레일 플랜지·보스가 위로",
             "what": f"배터리 트레이 {tb} + 옆 레일 플랜지 8, 윗면 z {z1 + tb:g} — 한 조각, 아래 인서트 보스 Ø9 ×2 (x {tray_scr_x})",
             "range": f"x {tx0:g}–{tx1:g} (CG 맞춤 배터리 중심 x {xc:.0f}, 배터리 길이 {float(bat.len):.0f}; 벨크로 위치로 CG 조정)",
             "fix": "동체 바닥 아래에서 M3×8 2개 (머리는 바닥 패드 카운터보어에 묻힘) — 접착 없음, 해치로 넣고 뺌",
             "slots": f"벨크로 슬롯 22×3 at x {xs_slot}, y ±{ys:g}"}
    parts["fus_bat_tray"] = Part("fus_bat_tray", largest(TA), "PLA", "solid", FLIP, hwl, inserts=ins, meta=dict(tmeta), fill=1.0)
    log("배터리 트레이 완료")

    # ------------------------------------------------------------ 새들 · FC 유닛 (새들 보강판 + 너트블록 + FC 선반 + 기둥, 한 몸)
    hwl = cl.HwLog()
    ins = []
    x0s, x1s = float(sad.x0), float(sad.x1)
    inner = fz.body(T + 0.05, x0s - 1, x1s + 1)
    SP = common(inner, box(x0s, x1s, -200, 200, zPl - float(sad.tPlate), 200))
    a_, hb = float(sad.blk.a), float(sad.blk.h)
    for b in sad.bolts:
        for s in (1, -1):
            y = s * b.y
            ze = min(fz.top_z(b.x, abs(y) + d, T + 0.05) for d in (-3.6, 0, 3.6)) - 0.05
            zbk = min(zPl - float(sad.tPlate) - hb, ze - cl.INSERT_DEPTH - 3.0)
            SP = fuse(SP, common(inner, box(b.x - a_ / 2, b.x + a_ / 2, y - a_ / 2, y + a_ / 2, zbk, 200)))
    # FC 선반 (옆 플랜지 없음 — 분할면 x 578 링·보스 안쪽을 지나 끼워지게 반폭 ≤ 47)
    fc = K.fc
    fx0, fx1, fz1, ft = float(fc.x1), float(fc.x2), float(fc.z1), float(fc.t)
    FHW = 47.0
    fx1e = max(fx1, sfc_col[0][0] + 6.0)
    SH = box(fx0, fx1e, -FHW, FHW, fz1, fz1 + ft)
    xm = float(fc.xm)
    zt_ = fz1 + ft
    for dx in (-15.25, 15.25):
        for dy in (-15.25, 15.25):
            SH = fuse(SH, cyl((xm + dx, dy, zt_ - 7.7), (0, 0, 1), 7.7, 8.0))
    # 앞 걸이 벽 (너트블록 → 선반), 뒤 기둥 Ø10 (바닥 패드 → 새들판)
    b0 = sad.bolts[0]
    for s in (1, -1):
        SH = fuse(SH, box(b0.x - 6, b0.x + 6, s * b0.y - 6 if s > 0 else -b0.y - 6, s * b0.y + 6 if s > 0 else -b0.y + 6, fz1, zPl - float(sad.tPlate) - hb + 0.5))
    U = fuse(SP, SH)
    for (cx, cy) in sfc_col:
        zp = FP[(cx, cy)][2] + 0.2
        U = fuse(U, cyl((cx, cy, zp), (0, 0, 1), zPl - zp - 0.5, 10.0))
    # 구멍
    for b in sad.bolts:
        for s in (1, -1):
            y = s * b.y
            ze = min(fz.top_z(b.x, abs(y) + d, T + 0.05) for d in (-3.6, 0, 3.6)) - 0.05
            U = cut(U, cyl((b.x, y, ze), (0, 0, 1), 10, 7.4))
            U = cut(U, cl.insert_hole((b.x, y, ze), (0, 0, -1), log=hwl, label="M3 인서트 날개 볼트"))
            U = cut(U, cyl((b.x, y, ze - cl.INSERT_DEPTH + 0.1), (0, 0, -1), 20, cl.SCREW_D))
            ins.append(((b.x, y, ze), (0, 0, -1)))
    for dx in (-15.25, 15.25):
        for dy in (-15.25, 15.25):
            U = cut(U, cl.insert_hole((xm + dx, dy, zt_), (0, 0, -1), log=hwl, label="M3 인서트 FC 30.5"))
            ins.append(((xm + dx, dy, zt_), (0, 0, -1)))
    for dx in (-10, 10):
        for dy in (-10, 10):
            U = cut(U, cyl((xm + dx, dy, fz1 - 1), (0, 0, 1), ft + 2, 2.2))
            hwl.add("hole", (xm + dx, dy, zt_), (0, 0, -1), label="M2 FC 20×20 Ø2.2 (자가 탭)", d=2.2)
    U = cut(U, box(fx0 + 5, fx0 + 19, 24, 30, 0, 40), box(fx1 - 19, fx1 - 5, -30, -24, 0, 40))   # 배선 구멍
    sl = sad.slot
    U = cut(U, box(sl.x0, sl.x1, -sl.w / 2, sl.w / 2, 40, 100))
    for (cx, cy) in sfc_col:
        zp = FP[(cx, cy)][2] + 0.2
        U = cut(U, cl.insert_hole((cx, cy, zp), (0, 0, 1), log=hwl, label="M3 인서트 바닥 나사 (기둥)"))
        ins.append(((cx, cy, zp), (0, 0, 1)))
    U = cut(U, keepout)
    parts["fus_saddle_fc"] = Part("fus_saddle_fc", largest(U), "PLA", "solid", FLIP, hwl, inserts=ins, meta={
        "construction_choice": "solid PLA (하중 부품, 벽 5줄 · 채움 100 %)",
        "what": f"새들 보강판 x {x0s:g}–{x1s:g} (두께 {sad.tPlate}) + 너트블록 {a_:g}×{a_:g}×{hb:g} ×4 + FC 선반 x {fx0:g}–{fx1e:g} 반폭 {FHW:g} (윗면 z {zt_:g}) "
                f"+ 앞 걸이 벽 2 + 뒤 기둥 Ø10 ×2 ({sfc_col[0][0]:g}, ±{abs(sfc_col[0][1]):g})",
        "bolts": f"날개 볼트 4 (x {', '.join(str(b.x) for b in sad.bolts)}, y ±{sad.bolts[0].y}) M3 인서트; FC 30.5 M3 인서트 4 + 20×20 M2 Ø2.2 4; 바닥 나사 M3×8 2 (기둥 아래 인서트)",
        "fix": "바닥 아래에서 M3×8 2개 + 날개 볼트 4개 — 접착 없음",
        "assembly": "외피 s2·s3 를 잇기 전에 s3 앞 열린 끝으로 넣고 s2 를 씌움 (x 578 링 위쪽은 너트블록 아래까지 비워 둠)",
        "merge": "예전 fus_saddle_plate + fus_fc_shelf 2개 → 1개",
        "deviation": "parts.js 는 M4 나일론 + M4 인서트 — 출력 규칙(M3 만)에 맞춰 M3 (극한 인장 %.0f N/개 ≪ M3 나일론 ~300 N)" % g.struct.FboltWing,
        "print": "판 윗면을 베드에 (뒤집어서), 블록·선반·기둥이 위로 (선반 아래는 걸이 벽·기둥에서 다리 놓기 — 짧은 브리지)"}, fill=1.0)
    log("새들·FC 유닛 완료")

    # ------------------------------------------------------------ 방화벽 (PLA + 열차단)
    hwl = cl.HwLog()
    fwp = (float(fw.w), float(fw.zt), float(fw.zb), float(fw.rc))
    lipT = float(fw.lipT)
    FWs = rrect_prism(float(fw.x0), L, *fwp)
    lip = cut(rrect_prism(sock_x0, float(fw.x0) + 0.01, *fwp),
              rrect_prism(sock_x0 - 1, float(fw.x0) + 0.5, fwp[0] - lipT, fwp[1] - lipT, fwp[2] + lipT, fwp[3] - lipT))
    FWs = fuse(FWs, lip)
    ins = []
    for (yy, zz) in fw_scr:
        s = 1 if yy > 0 else -1
        boss = common(cyl((fw_scr_x, s * fwp[0], zz), (0, -s, 0), cl.INSERT_DEPTH + 1.0, 8.0), rrect_prism(sock_x0, L, *fwp))
        FWs = fuse(FWs, boss)
    for (yy, zz) in fw_scr:
        s = 1 if yy > 0 else -1
        FWs = cut(FWs, cl.insert_hole((fw_scr_x, s * fwp[0], zz), (0, -s, 0), log=hwl, label="M3 인서트 방화벽 반경 볼트"))
        ins.append(((fw_scr_x, s * fwp[0], zz), (0, -s, 0)))
    zc = float(fw.zc)
    for (py, pz) in fw.pat.pts:
        FWs = cut(FWs, cl.clearance_hole((float(fw.x0), py, zc + pz), (1, 0, 0), length=float(fw.t), log=hwl, label="M3 푸셔 모터 볼트"))
    FWs = cut(FWs, cyl((float(fw.x0) - 1, 0, zc), (1, 0, 0), 10, float(fw.dCtr)))
    if fw.wireOK:
        FWs = cut(FWs, box(float(fw.x0) - 1, L + 1, -9, 9, float(fw.wireZ) - 4, float(fw.wireZ) + 4))
    sock_len = 15.0
    for (yy, zz) in rods:
        FWs = fuse(FWs, common(cyl((float(fw.x0) - sock_len, yy, zz), (1, 0, 0), sock_len + 0.5, 8.6),
                               rrect_prism(sock_x0 - sock_len, L, fwp[0] - 0.05, fwp[1], fwp[2], fwp[3])))
        FWs = cut(FWs, cl.bore((float(fw.x0) - sock_len, yy, zz), (1, 0, 0), sock_len, lon_d, log=hwl, label="Ø4 롱저론 소켓 깊이 15"))
    parts["fus_firewall"] = Part("fus_firewall", largest(FWs), "PLA", "solid", NOSE_UP, hwl, inserts=ins, meta={
        "construction_choice": "solid PLA 100 % 채움 (하중 부품, 예전 PA-CF)",
        "heat": "PLA 는 약 55–60 °C 에서 물러짐 → 푸셔 모터를 방화벽에 바로 붙이지 말고 1 mm 알루미늄(또는 G10) 열차단판 + 나일론 스페이서 5 mm 로 띄우고, 모터 뒤 공기 흐름이 막히지 않게 할 것. 비행 직후 모터 온도 확인",
        "what": f"방화벽 판 {fw.t} (x {fw.x0}–{fw.x1}), 턱 {fw.lip}×{fw.lipT}, S11 단면 −{T + 0.2:.2f}; 모터 패턴 {fw.pat.t}, 중앙 Ø{fw.dCtr}, 배선 장공 18×8 (z {fw.wireZ})",
        "bolts": f"반경 M3 인서트 4 (x {fw_scr_x:g}, y ±{fwp[0]:.2f}, z {', '.join(f'{p[1]:.1f}' for p in fw_scr[:2])} — parts.js z 를 모서리 R 에서 안쪽으로 옮김 (인서트 벽 1.6)), 보스 Ø8; 모터 M3 Ø3.5 + 앞면 카운터보어 Ø6×3.2",
        "longerons": f"Ø4 카본봉 소켓 Ø4.2 깊이 15 (y ±{abs(rods[0][0]):.2f}, z {rods[0][1]:g}) → 뒤 기어 프레임 x {frame_x[-1]:g} 까지",
        "deviation": "parts.js 인서트 Ø4.0×5.7, 모터 구멍 Ø3.4 → 규칙 Ø4.2×6.7, Ø3.5. 반경 볼트 머리는 외피(0.88+소켓 1.5) 위 버튼 머리 — 카운터보어 깊이 3.2 불가",
        "print": "뒷면(x %g)을 베드에, 턱이 위로" % L}, fill=1.0)
    log("방화벽 완료")

    # ------------------------------------------------------------ 겹침 정리
    trim_overlaps(parts, log)

    # ------------------------------------------------------------ 참조 (구입품)
    refs = {
        "fus_ref_longerons": (fuse(*[cl.ref_tube((frame_x[-1] - 1.25, yy, zz), (float(fw.x0), yy, zz), lon_d) for (yy, zz) in rods]),
                              f"Ø4 카본봉 롱저론 ×2, 길이 {float(fw.x0) - frame_x[-1] + 1.25:.0f}"),
    }
    log(f"빌드 끝 ({len(parts)} 파트)")
    return parts, refs, fz


# ====================================================================== 겹침 정리
def _priority(n):
    """겹칠 때 남는 쪽 (작을수록 우선). 해치 > 외피 > 방화벽 > 칼라 > 격벽·프레임 > 새들판 > 기어 > 나머지"""
    for k, key in enumerate(("fus_hatch", "fus_shell", "fus_firewall", "fus_gear_mount", "fus_saddle", "fus_gear")):
        if n.startswith(key):
            return k
    return 9


def trim_overlaps(parts: dict, log=print, tol=0.5):
    """파트끼리 겹치는 부분을 우선순위가 낮은 파트에서 빼냄.
    조립 검사(build_all.py)에서 찾은 문제: 외피 로프트(코 구간 포함 긴 스플라인 로프트)와 칼라 · 선반 · 프레임이
    각자 다른 단면 간격으로 로프트돼 0.2–0.9 mm 겹침, 프레임 474 바깥이 외피 바깥면까지 나옴, 해치 립이 외피 두께의
    절반(T/2)에서 시작해 해치 외피와 0.44 겹침, 방화벽 턱이 꼬리 끝 소켓 멈춤턱과 겹침.
    판정: 메시 교차(manifold3d) 부피 > tol 이고 평균 두께 ≥ 0.05 (맞닿은 면의 메시 오차 제외). 메시 실패면 OCC 교차."""
    from build123d import Solid as _So
    names = list(parts)
    mesh = {}

    def M(n):
        if n not in mesh:
            try:
                mesh[n] = cl.to_manifold(parts[n].shape, 0.01)
            except Exception:
                mesh[n] = None
        return mesh[n]

    def bb_hit(a, b):
        A, B = a.bounding_box(), b.bounding_box()
        return all(tuple(A.min)[i] < tuple(B.max)[i] - 0.01 and tuple(B.min)[i] < tuple(A.max)[i] - 0.01 for i in range(3))

    done = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            if not bb_hit(parts[a].shape, parts[b].shape):
                continue
            ma, mb = M(a), M(b)
            if ma is not None and mb is not None:
                v, th = cl.mesh_overlap(ma, mb)
                if v <= tol or th < 0.05:
                    continue
            else:
                c_ = common(parts[a].shape, parts[b].shape)
                v, th = (c_.volume if c_ is not None else 0.0), None
                if v <= tol:
                    continue
            win, lose = (a, b) if _priority(a) <= _priority(b) else (b, a)
            # 잘라낸 결과의 STL 이 열리면 (OCC 가 얇은 조각을 남김) 퍼지 cut → 역할 바꾸기 순으로 시도
            for w_, l_, how in ((win, lose, "cut"), (win, lose, "fuzzy"), (lose, win, "cut")):
                sh = parts[l_].shape
                r_ = largest(cut(sh, parts[w_].shape)) if how == "cut" else _fuzzy_cut(sh, parts[w_].shape, 1e-3)
                if r_ is not None and r_.is_valid and len(r_.solids()) == 1 and _closed_mesh(r_)[0] == 0:
                    win, lose = w_, l_
                    break
            else:
                log(f"겹침 정리 건너뜀 (잘라내면 메시가 열림): {a} × {b} {v:.1f} mm³")
                continue
            P = parts[lose]
            v0 = P.shape.volume
            P.shape = r_
            mesh.pop(lose, None)
            P.meta.setdefault("trimmed_by", []).append(f"{win} ({v:.1f} mm³)")
            done.append((lose, win, round(v, 1), round(v0 - P.shape.volume, 1)))
            log(f"겹침 정리: {lose} − {win}  (겹침 {v:.1f} mm³, 줄어든 부피 {v0 - P.shape.volume:.1f})")
    return done


# ====================================================================== 검사 · 내보내기
def _closed_mesh(shape, tol=0.05):
    """STL 메시(OCC BRepMesh) 모서리가 모두 두 삼각형에 공유되는지 → (열린 모서리 수, 전체)"""
    import struct, tempfile, os
    from build123d import export_stl
    fd, fn = tempfile.mkstemp(suffix=".stl"); os.close(fd)
    try:
        export_stl(shape, fn, tolerance=tol, angular_tolerance=0.2, ascii_format=False)
        data = open(fn, "rb").read()
    finally:
        os.remove(fn)
    n = struct.unpack_from("<I", data, 80)[0]
    key, edges = {}, {}
    for i in range(n):
        v = struct.unpack_from("<12f", data, 84 + 50 * i)
        ids = [key.setdefault((round(v[3 + 3 * k], 4), round(v[4 + 3 * k], 4), round(v[5 + 3 * k], 4)), len(key)) for k in range(3)]
        for a, b in ((ids[0], ids[1]), (ids[1], ids[2]), (ids[2], ids[0])):
            if a != b:
                e = (min(a, b), max(a, b)); edges[e] = edges.get(e, 0) + 1
    bad = sum(1 for c in edges.values() if c != 2)
    return bad, len(edges)


def _tris(shape, tol=0.5):
    """STL 경유 삼각형 목록 [[(x,y,z)*3], ...] (build123d tessellate 가 일부 면에서 실패하므로)"""
    import struct, tempfile, os
    from build123d import export_stl
    fd, fn = tempfile.mkstemp(suffix=".stl"); os.close(fd)
    try:
        export_stl(shape, fn, tolerance=tol, angular_tolerance=0.5, ascii_format=False)
        data = open(fn, "rb").read()
    finally:
        os.remove(fn)
    n = struct.unpack_from("<I", data, 80)[0]
    out = []
    for i in range(n):
        v = struct.unpack_from("<12f", data, 84 + 50 * i)
        out.append([(v[3], v[4], v[5]), (v[6], v[7], v[8]), (v[9], v[10], v[11])])
    return out


def best_rz(shape, loc, bed=cl.BED, margin=cl.MARGIN):
    lim = bed - 2 * margin
    s0 = cl.orient(shape, loc)
    best = None
    for rz in range(0, 90, 5):
        bb = (Rot(0, 0, rz) * s0).bounding_box()
        d = [bb.size.X, bb.size.Y, bb.size.Z]
        slack = min(lim - v for v in d)
        if best is None or slack > best[0]:
            best = (slack, rz, d)
        if slack >= 0 and rz == 0:
            break
    return best


def check(parts):
    rep = {}
    for n, p in parts.items():
        s = p.shape
        sols = s.solids()
        r = {"solids": len(sols), "valid": bool(s.is_valid), "volume": round(s.volume, 1)}
        slack, rz, d = best_rz(s, p.orient)
        r.update(fits=slack >= 0, rz=rz, dims=[round(v, 1) for v in d], slack=round(slack, 1))
        bad, ne = _closed_mesh(s)
        r["open_edges"] = bad
        r["inserts_wall_ok"] = all(cl.insert_wall_ok(s, pos, dr) for pos, dr in p.inserts) if p.inserts else None
        miss = []
        for it in p.hw.items:              # 기록된 구멍 축 위 점이 재료 밖인지 (구멍이 실제로 뚫렸는지)
            if it["kind"] in ("insert", "screw", "bore"):
                d = Vector(*it["dir"])
                q = Vector(*it["pos"]) + d * (1.2 if it["kind"] == "screw" else 3.0)
                if s.is_inside(q):
                    miss.append(it["pos"])
        r["holes_ok"] = not miss
        r["holes_missing"] = miss
        r["ok"] = r["solids"] == 1 and r["valid"] and r["fits"] and bad == 0 and r["inserts_wall_ok"] is not False and not miss
        rep[n] = r
    return rep


def export_all(parts, refs, rep):
    import json
    m = json.loads(cl.MANIFEST.read_text(encoding="utf-8")) if cl.MANIFEST.exists() else {"parts": {}}
    for k in [k for k in m.get("parts", {}) if k.startswith("fus_")] + [k for k in m.get("refs", {}) if k.startswith("fus_")]:
        cl.remove_from_manifest(k)
    out = {}
    for n, p in parts.items():
        r = rep[n]
        meta = dict(p.meta)
        meta["check"] = {k: r[k] for k in ("solids", "valid", "open_edges", "inserts_wall_ok", "holes_ok", "dims", "slack")}
        out[n] = cl.export_part(p.shape, n, p.material, orientation=p.orient, rz=r["rz"], construction=p.construction,
                                fill=p.fill, hw=p.hw, meta=meta)
    for n, (s, what) in refs.items():
        cl.export_ref(s, n, what)
    return out


# ====================================================================== 그림
def render(parts, refs, fz, out_dir=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    out_dir = Path(out_dir or (cl.OUT_DIR / "img"))
    out_dir.mkdir(parents=True, exist_ok=True)
    col = {"LW": "#d9c9a3", "PLA": "#3b82f6", "PETG": "#3b82f6", "PACF": "#374151", "REF": "#ef4444"}
    mesh = {}
    for n, p in parts.items():
        mesh[n] = (p.material, _tris(p.shape, 0.6))
    for n, (s, _) in refs.items():
        mesh[n] = ("REF", _tris(s, 0.6))

    def draw(ax, names, elev, azim, alpha_shell=0.35, explode=None):
        for n in names:
            mat, tris = mesh[n]
            if explode:
                dx, dy, dz = explode.get(n, (0, 0, 0))
                tris = [[(a + dx, b + dy, c + dz) for a, b, c in tri] for tri in tris]
            pc = Poly3DCollection(tris, facecolors=col[mat], edgecolors=col[mat], linewidths=0,
                                  alpha=alpha_shell if mat == "LW" else 0.95, shade=True,
                                  lightsource=matplotlib.colors.LightSource(azdeg=225, altdeg=45))
            ax.add_collection3d(pc)
        ax.set_xlim(-10, 830); ax.set_ylim(-420, 420); ax.set_zlim(-420, 420)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=elev, azim=azim)
        ax.set_axis_off()

    allp = list(mesh)
    # 1) 조립 (외피 반투명)
    fig = plt.figure(figsize=(16, 9), dpi=110)
    ax = fig.add_subplot(1, 2, 1, projection="3d"); draw(ax, allp, 22, -58); ax.set_title("조립 (외피 반투명)", fontsize=12)
    inside = [n for n in allp if not n.startswith("fus_shell") and not n.startswith("fus_hatch")]
    ax = fig.add_subplot(1, 2, 2, projection="3d"); draw(ax, inside, 28, -58); ax.set_title("내부 파트만", fontsize=12)
    for a in fig.axes:
        a.set_xlim(-10, 830); a.set_ylim(-140, 140); a.set_zlim(-140, 140); a.set_box_aspect((840, 280, 280))
    fig.tight_layout(); fig.savefig(out_dir / "fuselage_assembly.png"); plt.close(fig)

    # 2) 분해 (조각 분리)
    ex = {}
    for n in allp:
        if n.startswith("fus_shell_s"):
            k = int(n[-1]); ex[n] = (40 * k, 0, 0)
        elif n.startswith("fus_hatch"):
            ex[n] = (40 if n.endswith("a") else 80, 0, 90)
    fig = plt.figure(figsize=(16, 7), dpi=110)
    ax = fig.add_subplot(1, 1, 1, projection="3d")
    draw(ax, [n for n in allp if n.startswith("fus_shell") or n.startswith("fus_hatch")], 18, -62, alpha_shell=0.9, explode=ex)
    ax.set_xlim(-10, 960); ax.set_ylim(-140, 140); ax.set_zlim(-140, 200); ax.set_box_aspect((970, 280, 340))
    ax.set_title("외피 4조각 + 해치 2조각 (분해)", fontsize=12)
    fig.tight_layout(); fig.savefig(out_dir / "fuselage_exploded.png"); plt.close(fig)

    # 3) 측면 / 평면 투영 (윤곽 선)
    fig, axs = plt.subplots(2, 1, figsize=(16, 9), dpi=110)
    for ax, (i, j, lab) in zip(axs, [(0, 2, "측면 x–z"), (0, 1, "평면 x–y")]):
        for n in allp:
            mat, tris = mesh[n]
            for tri in tris[::1]:
                ax.fill([p[i] for p in tri], [p[j] for p in tri], color=col[mat], alpha=0.04 if mat == "LW" else 0.25, lw=0)
        ax.set_aspect("equal"); ax.set_title(lab); ax.grid(alpha=0.3)
        for c in fz.g.cuts("F"):
            ax.axvline(c, color="r", ls="--", lw=0.8)
    fig.tight_layout(); fig.savefig(out_dir / "fuselage_views.png"); plt.close(fig)

    # 4) 출력 방향 썸네일 (베드 240 상자)
    names = list(parts)
    nc = 6
    nr = math.ceil(len(names) / nc)
    fig = plt.figure(figsize=(3.2 * nc, 3.3 * nr), dpi=90)
    for k, n in enumerate(names):
        p = parts[n]
        _, rz, _ = best_rz(p.shape, p.orient)
        s = Rot(0, 0, rz) * cl.orient(p.shape, p.orient)
        bb = s.bounding_box()
        s = Pos(-(bb.min.X + bb.max.X) / 2, -(bb.min.Y + bb.max.Y) / 2, -bb.min.Z) * s
        tris = _tris(s, 0.8)
        ax = fig.add_subplot(nr, nc, k + 1, projection="3d")
        ax.add_collection3d(Poly3DCollection(tris, facecolors=col[p.material], edgecolors=col[p.material], linewidths=0, shade=True,
                                             lightsource=matplotlib.colors.LightSource(azdeg=225, altdeg=45)))
        h = 120
        for zz in (0, 240):
            ax.plot([-h, h, h, -h, -h], [-h, -h, h, h, -h], [zz] * 5, color="k", lw=0.4)
        ax.set_xlim(-h, h); ax.set_ylim(-h, h); ax.set_zlim(0, 240); ax.set_box_aspect((1, 1, 1))
        ax.view_init(20, -60); ax.set_axis_off()
        bbs = s.bounding_box().size
        ax.set_title(f"{n}\n{bbs.X:.0f}×{bbs.Y:.0f}×{bbs.Z:.0f}", fontsize=8)
    fig.tight_layout(); fig.savefig(out_dir / "fuselage_print.png"); plt.close(fig)
    return sorted(str(p) for p in out_dir.glob("fuselage_*.png"))


def save_cache(d, parts, refs):
    """빌드 결과 BREP 캐시 (검사·그림만 다시 할 때 --reuse)"""
    import json
    from build123d import export_brep
    d.mkdir(parents=True, exist_ok=True)
    idx = {"parts": {}, "refs": {}}
    for n, p in parts.items():
        export_brep(p.shape, str(d / f"{n}.brep"))
        idx["parts"][n] = {"material": p.material, "construction": p.construction, "orient": [list(tuple(p.orient)[0]), list(tuple(p.orient)[1])],
                           "hw": p.hw.items, "meta": p.meta, "inserts": [[list(map(float, a)), list(map(float, b))] for a, b in p.inserts], "fill": p.fill}
    for n, (s, what) in refs.items():
        export_brep(s, str(d / f"{n}.brep")); idx["refs"][n] = what
    (d / "index.json").write_text(json.dumps(idx, ensure_ascii=False, default=str), encoding="utf-8")


def load_cache(d, g):
    import json
    from build123d import import_brep
    idx = json.loads((d / "index.json").read_text(encoding="utf-8"))
    parts = {}
    for n, e in idx["parts"].items():
        hw = cl.HwLog(); hw.items = e["hw"]
        o = Location(tuple(e["orient"][0]), tuple(e["orient"][1]))
        parts[n] = Part(n, _s(import_brep(str(d / f"{n}.brep"))), e["material"], e["construction"], o, hw, e["meta"],
                        [tuple(map(tuple, x)) for x in e["inserts"]], e["fill"])
    refs = {n: (import_brep(str(d / f"{n}.brep")), w) for n, w in idx["refs"].items()}
    return parts, refs, Fus(g)


# ====================================================================== main
if __name__ == "__main__":
    kw = {}
    for a in sys.argv[1:]:
        if "=" not in a:
            continue
        k, v = a.split("=")
        kw[k] = v if v == "auto" else float(v)
    try:
        import matplotlib
        matplotlib.rcParams["font.family"] = ["Malgun Gothic", "DejaVu Sans"]
        matplotlib.rcParams["axes.unicode_minus"] = False
    except Exception:
        pass
    g = geom.load(**kw)
    print(f"동체 빌드: b={g.b}, L={g.fus.L}, 분할 {g.cuts('F')}")
    cache = cl.OUT_DIR / "cache" / "fus"
    if "--reuse" in sys.argv and (cache / "index.json").exists():
        parts, refs, fz = load_cache(cache, g)
        if trim_overlaps(parts, lambda m: print("  " + m, flush=True)):     # 예전 캐시면 겹침 정리 후 다시 저장
            save_cache(cache, parts, refs)
    else:
        parts, refs, fz = build(g)
        save_cache(cache, parts, refs)
    rep = check(parts)
    if CUT_WARN:
        print("불리언 경고:")
        for w_ in CUT_WARN:
            print("  " + w_)
    bad = [n for n, r in rep.items() if not r["ok"]]
    for n, r in rep.items():
        print(f"  {'OK ' if r['ok'] else 'BAD'} {n:24s} solids={r['solids']} valid={r['valid']} open={r['open_edges']} "
              f"ins={r['inserts_wall_ok']} holes={r['holes_ok']} print={r['dims']} rz={r['rz']} slack={r['slack']}")
    ents = export_all(parts, refs, rep)
    tot = sum(e["est_mass_g"] for e in ents.values())
    print(f"내보냄 {len(ents)} 파트, 추정 질량 합 {tot:.0f} g")
    imgs = render(parts, refs, fz)
    print("그림:", *imgs, sep="\n  ")
    sys.exit(1 if bad else 0)
