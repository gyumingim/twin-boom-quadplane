"""tailgen.py — GV293식 ∩ 꼬리 개념 생성기 (build123d 0.11, 읽기 전용 개념 — 저장소 파일 안 고침)

좌표: 기체 좌표 x 코 끝 0 → 뒤 +, y 오른쪽 +, z 위 +, mm. 오른쪽(R)을 만들고 XZ 거울로 L.
모양 = 한 경로(y-z 평면: 기울어진 핀 직선 → 굽힘 원호 → 수평판 직선)를 따라 NACA 단면을 로프트.
  x_LE(s) = X0 + tan(LE 후퇴) * (z_path(s) - z_r),  x_TE(s) = X0 + c_root + tan(TE 후퇴) * (z_path(s) - z_r)
  → 굽힘에서 z_path 가 수평판 시위면 zm 에 닿으면 x_LE = xs, x_TE = xs + ch (수평판과 매끈하게 이어짐).
같은 함수에 지금 값(기울기 0, TE 수직, ch 120 …)을 넣으면 '지금 꼬리 근사 외형'이 나온다 (무게 비율 계산용).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from build123d import Axis, Compound, Edge, Face, Plane, Solid, Vector, Wire

TE_T = 0.8          # 출력 TE 두께 (지금 IT.TQ_TE)
HGAP = 1.2          # 힌지 틈 (iface_ctrl.HINGE_GAP)
EGAP = 1.0          # 조종면 끝 틈 (개념)
BORE_CLR = 0.2


def naca_unit(u):
    u = np.clip(u, 0, 1)
    return 5 * (0.2969 * np.sqrt(u) - 0.1260 * u - 0.3516 * u ** 2 + 0.2843 * u ** 3 - 0.1036 * u ** 4)


def smooth01(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


@dataclass
class TP:
    """꼬리 파라미터 (mm, deg)"""
    name: str = "concept"
    yb: float = 365.0          # 붐 y
    zB: float = 54.5           # 붐 중심 z
    rB: float = 12.5           # 붐 반지름
    cant: float = 15.0         # 핀 안쪽 기울기 (위가 안쪽)
    swLE: float = 14.0         # 핀 LE 후퇴 (옆에서 본 각)
    swTE: float = 12.0         # 핀 TE 후퇴
    X0: float = 1265.0         # 핀 LE x at z_r (붐 윗면)
    ch: float = 138.0          # 수평판 시위 = 핀 윗 시위 (Vh ≥ 지금 0.6548 이 되는 가장 작은 값 근처)
    tc: float = 0.12           # NACA 0012
    z_stab_top: float = 272.56 # 수평판 윗면 z (아랫면 256.0 = 푸셔 후류 6°+20 선 255.0 위, 푸셔 끝 위 71.1)
    Rb: float = 30.0           # 굽힘 반경 (시위면 중심선)
    y_j: float = 270.0         # 핀 조각 토막 끝 = 수평판 바깥 조각 이음 y (v2: 215 → 270, 토막 돌출 70 → 16 mm, 검토 A2)
    y_c: float = 100.0         # 수평판 가운데 조각 ↔ 바깥 조각 이음 |y| (v2: 수평판 3조각 C / R / L)
    y_es: float = 215.0        # 승강타 안·바깥 조각 나눔 |y| (수평판 이음과 따로)
    pod_D: float = 31.0
    pod_x0: float = 1203.4
    heelR: float = 37.2
    z_hc: float = 68.0         # 뒤꿈치 끝 바닥 z
    dorsal_r: float = 50.0
    flare: float = 4.0         # 핀 뿌리 가로 필렛 대신 두께 늘림 (최대 반두께 증가)
    z_fin0: float = 70.0       # 핀 로프트 시작 z (포드 속)
    elev_frac: float = 0.22
    rud_frac: float = 0.20
    rud_z0: float = 85.2
    rud_top_margin: float = 7.5
    rod_frac: float = 0.30     # 수평판 봉 / 핀 스파 x = LE + 0.30 c
    stab_rod_D: float = 10.0
    fin_rod_D: float = 10.0
    stab_rod_end: float = 292.0
    elev_end_margin: float = 2.0   # 승강타 끝 = T2(굽힘 시작) − 이 값
    tube_end_x: float = 1367.8
    pod_screw_x: tuple = (1228.4, 1342.8)
    tongue_u: tuple = (0.16, 0.47)
    FW: float = 12.0
    LT: float = 11.0
    elev_servo_y: float = 154.0
    rud_servo_z: float = 112.0
    te_vertical: bool = False  # 지금 꼬리 근사용

    # 파생값
    def __post_init__(self):
        self.derive()

    def derive(self):
        a = math.radians(self.cant)
        self.a = a
        self.kL = math.tan(math.radians(self.swLE))
        self.kT = 0.0 if self.te_vertical else math.tan(math.radians(self.swTE))
        self.t = self.tc * self.ch
        self.zm = self.z_stab_top - self.t / 2
        self.z_r = self.zB + self.rB
        self.xs = self.X0 + self.kL * (self.zm - self.z_r)
        self.c_root = self.ch + (self.zm - self.z_r) * (self.kL - self.kT)
        self.yI = self.yb - (self.zm - self.zB) * math.tan(a)
        th = math.pi / 2 - a
        self.theta = th
        self.Lt = self.Rb * math.tan(th / 2)
        self.T1 = (self.yI + self.Lt * math.sin(a), self.zm - self.Lt * math.cos(a))
        self.T2 = (self.yI - self.Lt, self.zm)
        self.C = (self.yI - self.Lt, self.zm - self.Rb)
        self.P0 = (self.yb - (self.z_fin0 - self.zB) * math.tan(a), self.z_fin0)
        self.s1 = (self.T1[1] - self.z_fin0) / math.cos(a)
        self.s2 = self.s1 + self.Rb * th
        self.s_end = self.s2 + (self.T2[0] - self.y_j)
        self.rp = self.pod_D / 2
        self.z_pt = self.zB - self.rp + 1.2 * self.pod_D
        self.te_root = self.X0 + self.c_root          # 핀 뿌리 TE (z_r)
        r = self.dorsal_r
        self.zc = self.z_pt + r
        self.xc = self.X0 + self.kL * (self.zc - self.z_r) - r * math.hypot(1, self.kL)
        self.z_tan = self.zc - r * self.kL / math.hypot(1, self.kL)
        self.x_h0 = self.te_root - self.heelR
        self.elev_x = self.xs + (1 - self.elev_frac) * self.ch   # 승강타 힌지선
        self.y_elev_end = self.T2[0] - self.elev_end_margin
        self.x_rod = self.xs + self.rod_frac * self.ch
        self.rud_z1 = self.T1[1] - self.rud_top_margin
        self.Bfc = 2 * self.yI                        # 핀 중심 사이 (수평판 시위면)

    # ---------------- 경로
    def path(self, s):
        a = self.a
        if s <= self.s1:
            p = (self.P0[0] - s * math.sin(a), self.P0[1] + s * math.cos(a))
            t = (-math.sin(a), math.cos(a))
        elif s <= self.s2:
            psi = a + (s - self.s1) / self.Rb
            p = (self.C[0] + self.Rb * math.cos(psi), self.C[1] + self.Rb * math.sin(psi))
            t = (-math.sin(psi), math.cos(psi))
        else:
            p = (self.T2[0] - (s - self.s2), self.zm)
            t = (-1.0, 0.0)
        n = (t[1], -t[0])
        return p, t, n

    def s_of_z(self, z):
        """핀 곧은 부분에서 z_path = z 인 s"""
        return (z - self.z_fin0) / math.cos(self.a)

    def s_of_y(self, y):
        """수평판 부분에서 y 인 s"""
        return self.s2 + (self.T2[0] - y)

    def x_le(self, zp):
        return self.X0 + self.kL * (zp - self.z_r)

    def x_te(self, zp):
        return self.X0 + self.c_root + self.kT * (zp - self.z_r)

    def le_eff(self, zp):
        xl = self.x_le(zp)
        if zp > self.z_tan:
            return xl
        r = self.dorsal_r
        if zp < self.z_pt:
            return min(xl, self.xc)
        dz = zp - self.zc
        xd = self.xc + math.sqrt(max(r * r - dz * dz, 0))
        return min(xl, xd)

    def flare_at(self, zp):
        F = self.flare
        if zp < self.z_pt:
            return F * float(smooth01((zp - self.z_fin0) / max(self.z_pt - self.z_fin0, 1e-6)))
        return F * (1 - float(smooth01((zp - self.z_pt) / 14.0)))

    def sec2d(self, s, n=46):
        """단면 (x, w) 닫힌 점: 윗면(+w) TE → LE → 아랫면 TE. w = 경로 법선 방향"""
        (py, pz), _, _ = self.path(s)
        zp = pz
        xl, xt = self.x_le(zp), self.x_te(zp)
        cf = xt - xl
        T = self.tc * cf
        le = self.le_eff(zp)
        xm = xl + 0.3 * cf
        fl = self.flare_at(zp) if s <= self.s1 else 0.0
        v = (1 - np.cos(np.linspace(0, np.pi, n))) / 2
        x = le + v * (xt - le)
        u = np.where(x >= xm, np.clip((x - xl) / cf, 0, 1),
                     0.3 * np.clip((x - le) / max(xm - le, 1e-6), 0, 1))
        h = T * naca_unit(u) + 0.5 * TE_T * np.clip((x - xl) / cf, 0, 1)
        uu = np.clip((x - le) / (xt - le), 0, 1)
        h = h + fl * (1 - (2 * uu - 1) ** 4) * (h > 0)
        h[0] = 0.0
        up = np.c_[x[::-1], h[::-1]]
        lo = np.c_[x[1:], -h[1:]]
        return np.r_[up, lo]

    def to3d(self, s, pts2):
        (py, pz), _, (ny, nz) = self.path(s)
        return [(float(x), py + w * ny, pz + w * nz) for x, w in pts2]

    def sec_wire(self, s, n=46):
        P = self.to3d(s, self.sec2d(s, n))
        V = [Vector(*p) for p in P]
        return Wire([Edge.make_spline(V), Edge.make_line(V[-1], V[0])])

    def stations(self):
        """곧은 핀 구간 s 목록: 뿌리 2 mm 간격에서 1.2 배씩 늘려 최대 12 mm (간격이 갑자기 바뀌면 로프트가 튐)"""
        out, s, step = [0.0], 0.0, 2.0
        while True:
            s += step
            step = min(step * 1.2, 12.0)
            if s >= self.s1 - 0.6 * step:
                break
            out.append(s)
        return out + [self.s1]

    # ---------------- 솔리드
    def fin_loft(self, s_end=None):
        """곧은 핀 로프트 + 굽힘 로프트(촘촘) + 토막 압출 → 합침 (한 번에 로프트하면 B-스플라인이 굽힘 뒤에서 튐)"""
        ss = self.stations()
        A = Solid.make_loft([self.sec_wire(s) for s in ss], ruled=False)
        sa = [self.s1 + (self.s2 - self.s1) * k / 10 for k in range(11)]
        B = Solid.make_loft([self.sec_wire(s) for s in sa], ruled=False)
        out = fuse(A, B)
        y1 = self.y_j if s_end is None else self.T2[0] - (s_end - self.s2)
        if y1 < self.T2[0] - 0.1:
            out = fuse(out, self.stab_extrude(y1, self.T2[0]))
        return out

    def pod_dims(self, x):
        r0 = self.rB + 0.6
        w = r0 + (self.rp - r0) * float(smooth01((x - self.pod_x0) / 20.0))
        zt = self.zB + w + (self.z_pt - self.zB - self.rp) * float(smooth01((x - self.pod_x0 - 4.0) / 26.0))
        zb = self.zB - w
        zmid = self.zB
        if x > self.x_h0:
            t = min((x - self.x_h0) / (self.te_root - self.x_h0), 1.0)
            q = math.sqrt(max(1 - t * t, 0.0))
            zb = self.z_hc - (self.z_hc - zb) * q
            w = 0.5 + (w - 0.5) * (1 - t * t) ** 0.75
            zmid = self.zB + ((zb + zt) / 2 - self.zB) * float(smooth01(t))
        return w, zb, zt, zmid

    def pod_wire(self, x, n=48):
        w, zb, zt, zm = self.pod_dims(x)
        th = np.linspace(0, 2 * np.pi, n, endpoint=False)
        c = np.cos(th)
        z = np.where(c >= 0, zm + (zt - zm) * c, zm + (zm - zb) * c)
        y = self.yb + w * np.sin(th)
        V = [Vector(x, float(a), float(b)) for a, b in zip(y, z)]
        return Wire([Edge.make_spline(V, periodic=True, parameters=list(np.linspace(0, 1, n + 1)))])

    def pod_solid(self):
        xe = self.te_root - 0.4
        n_mid = max(3, int(round((self.x_h0 - self.pod_x0) / 10.0)))
        xs = list(np.linspace(self.pod_x0, self.x_h0, n_mid + 1)) + \
            list(self.x_h0 + (xe - self.x_h0) * np.array([0.2, 0.4, 0.58, 0.74, 0.87, 0.95, 1.0]))
        return Solid.make_loft([self.pod_wire(x) for x in xs], ruled=False)

    def stab_sec_wire(self, y, xclip=None):
        s = self.s_of_y(min(y, self.T2[0]))
        u = (1 - np.cos(np.linspace(0, np.pi, 46))) / 2
        h = self.t * naca_unit(u) + 0.5 * TE_T * u
        x = self.xs + u * self.ch
        P = np.r_[np.c_[x[::-1], h[::-1]], np.c_[x[1:], -h[1:]]]
        V = [Vector(float(a), y, self.zm + float(b)) for a, b in P]
        return Wire([Edge.make_spline(V), Edge.make_line(V[-1], V[0])])

    def stab_extrude(self, y0, y1):
        return Solid.extrude(Face(self.stab_sec_wire(y0)), (0, y1 - y0, 0))

    def stab_half(self, x):
        u = np.clip((np.asarray(x, float) - self.xs) / self.ch, 0, 1)
        return self.t * naca_unit(u) + 0.5 * TE_T * u

    # ---------------- 도구
    def frame_box(self, s_lo, s_hi, x0, x1, w0, w1):
        """곧은 핀 구간(s_lo..s_hi)에서 (x, s, w) 상자 → 기체 좌표 솔리드 (평행 단면 2개 ruled 로프트)"""
        ws = []
        for s in (s_lo, s_hi):
            (py, pz), _, (ny, nz) = self.path(s)
            pts = [(x0, w0), (x1, w0), (x1, w1), (x0, w1)]
            ws.append(Wire.make_polygon([Vector(x, py + w * ny, pz + w * nz) for x, w in pts], close=True))
        return Solid.make_loft(ws, ruled=True)

    def frame_poly(self, s_lo, s_hi, polys):
        """곧은 핀 구간: s 마다 다른 (x, w) 다각형 (같은 점 수) → ruled 로프트"""
        ws = []
        for s, pts in zip((s_lo, s_hi), polys):
            (py, pz), _, (ny, nz) = self.path(s)
            ws.append(Wire.make_polygon([Vector(x, py + w * ny, pz + w * nz) for x, w in pts], close=True))
        return Solid.make_loft(ws, ruled=True)

    def rud_hinge_x(self, s):
        (py, pz), _, _ = self.path(s)
        xl, xt = self.x_le(pz), self.x_te(pz)
        return xl + (1 - self.rud_frac) * (xt - xl), xt

    def rudder_tool(self, nose: bool, grow=0.0):
        """방향타 영역 (nose=True: 45° V 앞, 조종면 쪽 / False: 고정면에서 뺄 영역 = 힌지 − 틈/2 부터)"""
        s0, s1 = self.s_of_z(self.rud_z0), self.s_of_z(self.rud_z1)
        if not nose:
            s0, s1 = s0 - EGAP, s1 + EGAP
        polys = []
        for s in (s0, s1):
            xh, xt = self.rud_hinge_x(s)
            H = 25.0
            if nose:
                a = xh + HGAP / 2
                polys.append([(a, 0.0), (a + H, H), (xt + 10, H), (xt + 10, -H), (a + H, -H)])
            else:
                a = xh - HGAP / 2
                polys.append([(a, -H), (a, H), (xt + 10, H), (xt + 10, -H), (a, -H)][:4])
        return self.frame_poly(s0, s1, polys)

    def elev_tool(self, y0, y1, nose: bool):
        H = 25.0
        if nose:
            a = self.elev_x + HGAP / 2
            pts = [(a, 0.0), (a + H, H), (self.xs + self.ch + 10, H), (self.xs + self.ch + 10, -H), (a + H, -H)]
        else:
            a = self.elev_x - HGAP / 2
            pts = [(a, -H), (a, H), (self.xs + self.ch + 10, H), (self.xs + self.ch + 10, -H)]
        f = Face(Wire.make_polygon([Vector(x, y0, self.zm + w) for x, w in pts], close=True))
        return Solid.extrude(f, (0, y1 - y0, 0))


def cyl(p0, p1, d) -> Solid:
    p0, p1 = Vector(*p0), Vector(*p1)
    v = p1 - p0
    return Solid.make_cylinder(d / 2, v.length, Plane(origin=p0, z_dir=v.normalized()))


def box(x0, x1, y0, y1, z0, z1) -> Solid:
    return Solid.make_box(x1 - x0, y1 - y0, z1 - z0, Plane((x0, y0, z0)))


def one(s):
    if isinstance(s, Solid):
        return s
    sols = s.solids()
    if not sols:
        raise RuntimeError("빈 솔리드")
    return max(sols, key=lambda q: q.volume)


def cut(a, *tools):
    tools = [t for t in tools if t is not None]
    return one(a.cut(*tools)) if tools else a


def fuse(a, *tools):
    return one(a.fuse(*tools).clean())


def inter(a, b):
    return one(a.intersect(b))
