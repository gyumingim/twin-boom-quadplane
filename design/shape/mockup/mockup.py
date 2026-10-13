"""보기용 목업 (출력 부품 아님) — SHAPE.md 규칙 형상을 Fusion 360 에서 보고 피드백하기 위한 조립 STEP + PNG.

실행:  python design/shape/mockup/mockup.py              # b=2000, c=235 (2026-10-05 결정)
       python design/shape/mockup/mockup.py 1800 235
출력:  design/shape/mockup/quadplane_mockup_b{b}_c{c}.step   (이름·색이 붙은 바디, 그룹별 컴포넌트)
       design/shape/mockup/img/mockup_b{b}_c{c}_{iso,top,side,front}.png
       design/shape/mockup/mockup_b{b}_c{c}.json             (만든 시각·입력·부품 bbox)

치수는 design/shape/draw_shape.py 의 design() 과 외형 곡선(fus_top/fus_bottom/fus_halfwidth)을 그대로 쓴다.
좌표: x = 날개 뿌리 LE 0, 뒤로 +. y = 오른쪽 +. z = 동체 중심선 0, 위로 +. 단위 mm.
반영한 최신 결정 (CHANGE_REQUESTS.md 2026-10-05): 시위 ≤ 235, 중앙부 = 동체 중앙 구간 + 날개 뿌리 한 조각(합친 중앙 조각),
나머지 중앙익(동체~붐)·기수·꼬리 조각은 따로. 푸셔 6S AT3520급 + 12″ (프롭면 = 방화벽+틈+마운트+캔+허브, 리뷰 D1).
착륙장치 PLA 아치. 해치 한 장(새들 앞 평평한 지붕, 분할선에서 25 mm, 리뷰 D4).
날개 뿌리 필렛·LE/TE 페어링 (사용자 피드백 1, 2026-10-05): RootFillet, 근접 그림 img/closeup_{le,te}_root.png.
∩ 꼬리 Mugin 형 (사용자 피드백 2, tail_study.md T-Q1~T-Q15): TailQ / build_tail, 근접 그림 img/closeup_tail{,_side}.png.
"""
from __future__ import annotations

import datetime
import json
import math
import pathlib
import sys
import time

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
SHAPE = HERE.parent
ROOT = SHAPE.parents[1]
sys.path.insert(0, str(SHAPE))
import draw_shape as ds  # noqa: E402  (design(), 외형 곡선, 상수 P 재사용)

from build123d import (Axis, Box, Color, Compound, Edge, Face, Location, Plane, Solid, Vector,  # noqa: E402
                       Wire, export_step)

FOILS = ROOT / "design/cad/foils"
IMG = HERE / "img"

# 목업 전용 부품 치수 (규칙 밖, 보기용) -------------------------------------------------
MN501_D, MN501_H, MOUNT_H = 56.0, 34.0, 16.0     # T-MOTOR MN501-S 캔 Ø56 × 34, 마운트 16 (R-L3 hMot 50)
AT3520_D, AT3520_L = 43.0, 50.0                  # T-MOTOR AT3520 캔 약 Ø43 × 50 [추정, 실측 필요]
PROP_T = 2.0                                     # 프롭 디스크 두께 (보기용)
GAP = 1.0                                        # 조종면 힌지 틈 (보기용)
GEAR_T, GEAR_W = 8.0, 22.0                       # PLA 아치 두께 × 폭 (보기용 [추정])
AIL_HINGE = 0.75                                 # 보조익 힌지 75 % c (R-W4)
MERGED_Y = 115.0                                 # 합친 중앙 조각 반폭 (조각 폭 230 ≤ 235)
# 푸셔 스택 (리뷰 D1): 방화벽(x_T) → 공기 틈 → 마운트 판 → 모터 캔 → 프롭 허브. 규칙 R-P2 의 40 은 M5020 기준이라
# AT3520 에서는 모터가 방화벽 안으로 들어간다 → 목업은 스택 합으로 프롭면을 정한다 (R-P2 스탠드오프 ≈ 62 제안, 실측 [확인 필요]).
FW_GAP, MOUNT_T, HUB_T = 5.0, 4.0, 3.0
CUT_KEEP = 25.0                                  # 분할선 ↔ 해치 가장자리 (R-C6 ±20 보다 5 여유, 리뷰 D4)

COL = {  # RGBA
    "fuselage": (0.80, 0.83, 0.87, 1), "hatch": (0.95, 0.80, 0.30, 1), "merged": (0.95, 0.55, 0.20, 1),
    "centre_wing": (0.55, 0.72, 0.90, 1), "outer_wing": (0.72, 0.84, 0.96, 1), "ctrl": (0.30, 0.45, 0.75, 1),
    "boom": (0.12, 0.12, 0.12, 1), "node": (0.55, 0.58, 0.62, 1), "motor": (0.25, 0.25, 0.28, 1),
    "prop": (0.85, 0.25, 0.22, 0.30), "tail": (0.91, 0.87, 0.76, 1), "gear": (0.35, 0.65, 0.40, 1),
    "ref": (1.0, 0.0, 0.6, 1),
}


# ---------------------------------------------------------------- 기본 도형
def read_foil(name):
    pts = []
    for ln in (FOILS / name).read_text().splitlines()[1:]:
        s = ln.split()
        if len(s) == 2:
            pts.append((float(s[0]), float(s[1])))
    return np.array(pts)


SD7062 = read_foil("sd7062.dat")


def foil_wire(foil, chord, map3d, te=0.6):
    """Selig 점 → 닫힌 Wire (윗면 스플라인 + 아랫면 스플라인 + TE 직선). map3d(u, v) → 3D 점, u = 시위 방향 mm."""
    i0 = int(np.argmin(foil[:, 0]))
    pts = []
    for i, (u, v) in enumerate(foil):
        v = v + (0.5 if i <= i0 else -0.5) * te / chord * u      # 뒷전 두께 te (스플라인 퇴화 방지)
        pts.append(Vector(*map3d(u * chord, v * chord)))
    up, lo = pts[: i0 + 1], pts[i0:]
    return Wire([Edge.make_spline(up), Edge.make_spline(lo), Edge.make_line(pts[-1], pts[0])])


def wing_seg(g, y0, y1):
    """SD7062 직사각 날개 조각 y0..y1 (상반각 0, 설치각 0)"""
    w = foil_wire(SD7062, g["c"], lambda u, v: (u, y0, g["zChord"] + v))
    return Solid.extrude(Face(w), (0, y1 - y0, 0))


def box(x0, x1, y0, y1, z0, z1):
    return Solid.make_box(x1 - x0, y1 - y0, z1 - z0, Plane((x0, y0, z0)))


def cyl_x(x0, x1, y, z, r):
    return Solid.make_cylinder(r, x1 - x0, Plane((x0, y, z), z_dir=(1, 0, 0)))


def cyl_z(x, y, z0, z1, r):
    return Solid.make_cylinder(r, z1 - z0, Plane((x, y, z0)))


BIG = 5000.0


def xslab(x0, x1):
    return box(x0, x1, -BIG, BIG, -BIG, BIG)


def solid_of(shape):
    """불리언 결과 → Solid (여러 개면 가장 큰 것) 또는 Compound 그대로"""
    sols = shape.solids()
    if len(sols) == 1:
        return sols[0]
    return Compound(children=list(sols)) if sols else shape


# ---------------------------------------------------------------- 동체 + 날개 뿌리 필렛
# 사용자 피드백 1 (2026-10-05): 날개 LE 뿌리(합친 중앙 조각)와 앞 동체가 만나는 곳의 오목한 꺾임을 없앤다.
# 방법: 동체를 x 단면 로프트로 만들되, 각 단면 = 2D [동체 단면 ∪ 날개 뿌리 렌즈] 를 반경 r(x) 로 "닫기"
#   (shapely buffer(+r).buffer(−r) = 오목 모서리만 반경 r 원호로 채움, 볼록 모서리는 그대로).
#   - 날개 뿌리 렌즈 = 뿌리 근처(|y| ≤ FIL_Y1)에서 시위를 앞(LE 페어링)·뒤(TE 페어링)로 늘린 SD7062 단면.
#     평면에서 늘린 양은 (1 − (y/Y1)²)² 꼴(가운데 최대, |y| = Y1 에서 날개 LE/TE 선에 접함). LE 쪽은 앞으로 갈수록 아래로 숙인다.
#   - 위·아래 필렛 = 닫기 반경 r(x) (가운데 0.13c ≈ 30, 앞뒤 끝으로 갈수록 작게).
#   - 새들 윗선은 렌즈 윗면을 2 mm 덮도록 매끈하게 올린다 (앞 동체 윗면 → 날개 윗면 단차 없음).
#   - 렌즈는 날개보다 FIL_INSET 만큼 안쪽(얇게)이고 |y| = FIL_YA..FIL_Y1 에서 둥글게 끝나 실제 날개(wing_seg) 안에 묻힌다.
#     (렌즈 끝이 x 를 따라 끊김 없이 움직여야 로프트가 꼬이지 않는다: LE 앞 페어링 끝 → Y1 → 시위 안 Y1 → TE 뒤)
# 한 로프트를 x 로만 자르므로 분할선(x = 0, c 등)에서 면이 이어지고 턱이 없다. 시위 밖 페어링은 옆 동체 조각에 붙는다.
FIL_R_MID, FIL_R_END = 0.13, 0.05          # 필렛 반경 / c (가운데, 앞뒤 끝). R-C3 0.11/0.04 보다 조금 크게 (요청 0.10~0.15c)
FIL_E_LE, FIL_E_TE = 0.22, 0.12            # 뿌리 시위 연장 / c (LE 앞, TE 뒤)
FIL_D_LE, FIL_D_POW = 0.10, 1.5            # LE 페어링 앞끝 숙임 / c, 숙임 곡선 지수 (x = 0 에서 기울기 0)
FIL_Y1 = 105.0                             # 평면 필렛이 날개 LE/TE 선에 접하는 |y| = 렌즈 끝 (합친 조각 반폭 115 안)
FIL_YA, FIL_YCAP, FIL_INSET = 93.0, FIL_Y1, 0.6   # 렌즈 둥근 끝 시작·끝 |y|, 렌즈를 날개면보다 안쪽으로 (mm, 불리언 안정)
FIL_YP = 86.0                              # 평면 연장(LE 앞·TE 뒤)이 0 이 되는 |y| (리뷰 v2 #5: 둥근 끝 FIL_YA 보다 안쪽 →
                                           #   렌즈 끝 말림이 날개 LE/TE 밖으로 나오지 않음, 아랫면 노치·TE 뾰족점 없앰)
FIL_R_LE_NOSE = 1.5                        # LE/TE 페어링 끝 모서리(렌즈 끝 부리) 둥글기 반경 (mm, 시위 밖, 리뷰 v2 #5/#9 주름)
N_SEC = 200                                # 단면 점 수 (200 → 320: 렌즈 끝 부리 근처 점 간격)


def _foil_fn(foil):
    i0 = int(np.argmin(foil[:, 0]))
    up, lo = foil[: i0 + 1][::-1], foil[i0:]
    return (lambda u: np.interp(u, up[:, 0], up[:, 1])), (lambda u: np.interp(u, lo[:, 0], lo[:, 1]))


SD_UP, SD_LO = _foil_fn(SD7062)


def smooth01(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def fus_section_pts(g, x, zt=None, n_pts=36):
    """x 위치 단면 점 (y, z). 아래 반 = 둥근 사각(초타원 n 3), 위 반 = 새들(폭 0.8W까지 좁아짐), 꼬리 끝 = 원"""
    H, W = g["H"], g["W"]
    w = float(ds.fus_halfwidth(g, x))
    zb = float(ds.fus_bottom(g, x))
    zt0 = float(ds.fus_top(g, x))
    zt = zt0 if zt is None else zt
    ze = min((zb + zt0) / 2, zb + H / 2)                      # 적도: 몸통은 0, 꼬리 끝은 추력선
    tail_t = np.clip((W / 2 - w) / max(W / 2 - g["rT"], 1e-6), 0, 1) if x > 0 else 0.0
    n_lo = 3.0 - 1.0 * tail_t                                 # R-F7 둥근 사각 → 꼬리 끝 원(R-F5)
    n_hi = 2.6 - 0.6 * tail_t
    k = 1 - 0.2 * float(np.clip((zt - H / 2) / 15.0, 0, 1)) * (1 - tail_t)   # R-C2 새들 폭 0.8W
    th = np.linspace(0, 2 * np.pi, n_pts, endpoint=False)
    s, co = np.sin(th), np.cos(th)
    up = s >= 0
    z = np.where(up, ze + (zt - ze) * np.abs(s) ** (2 / n_hi), ze - (ze - zb) * np.abs(s) ** (2 / n_lo))
    y = np.where(up, w * (1 - (1 - k) * s * s) * np.sign(co) * np.abs(co) ** (2 / n_hi),
                 w * np.sign(co) * np.abs(co) ** (2 / n_lo))
    return np.c_[y, z]


class RootFillet:
    """날개 뿌리 렌즈 + 필렛 단면 (x 별 2D). 좌표는 위와 같다."""

    def __init__(self, g):
        from scipy.ndimage import gaussian_filter1d, maximum_filter1d
        self.g, c = g, g["c"]
        self.c = c
        self.E_le, self.E_te = FIL_E_LE * c, FIL_E_TE * c
        self.D_le = FIL_D_LE * c
        self.x0, self.x1 = -self.E_le, c + self.E_te           # 렌즈가 있는 x 범위
        self.xa, self.xb = 0.30 * c, 0.60 * c                  # 이 사이는 실제 날개 시위 그대로
        self.zc_ch = g["zChord"]

        # 새들 윗선: 렌즈 윗면(y=0)을 2 mm 덮도록 매끈하게 올림
        self.xg = np.arange(g["xN"], g["xT"] + 0.5, 1.0)
        top0 = ds.fus_top(g, self.xg)
        need = np.zeros_like(top0)
        for i, x in enumerate(self.xg):
            if self.x0 < x < self.x1:
                r = self.lens_z(x, np.array([0.0]))
                if r is not None and r[2][0]:
                    need[i] = max(0.0, r[0][0] + 2.0 - top0[i])
        self.top = top0 + gaussian_filter1d(maximum_filter1d(need, 41), 12)
        self.raise_max = float((self.top - top0).max())

    # --- 평면 모양: 뿌리 시위 연장. 가운데(y=0)에서 E, |y| = FIL_Y1 에서 0 (날개 LE/TE 선에 접함).
    #     (1 − (y/Y1)²)² 꼴이라 단면(x 고정)에서 렌즈가 바깥으로 갈수록 서서히 얇아진다 (턱 없이 새들 → 렌즈 끝).
    def x_le(self, y):
        q = np.clip(np.abs(y) / FIL_YP, 0, 1)
        return -self.E_le * (1 - q * q) ** 2

    def x_te(self, y):
        q = np.clip(np.abs(y) / FIL_YP, 0, 1)
        return self.c + self.E_te * (1 - q * q) ** 2

    def dz(self, x):
        """렌즈 높이 이동: LE 앞은 아래로 숙임(앞끝 −D_le), TE 뒤는 꼬리 원뿔 윗선을 따라 내려감"""
        c = self.c
        if x < 0:
            return -self.D_le * min(-x / self.E_le, 1.0) ** FIL_D_POW
        if x > c:
            return float(smooth01((x - c) / 40.0)) * float(ds.fus_top(self.g, x) - ds.fus_top(self.g, c))
        return 0.0

    def umap(self, x, xl, xt):
        """x → 익형 좌표 u (mm, 0..c). 0.3c~0.6c 는 그대로, 앞뒤는 늘린 시위로 매끈하게(Hermite)"""
        c, xa, xb = self.c, self.xa, self.xb
        u = np.full_like(xl, float(x))
        h00 = lambda t: 2 * t ** 3 - 3 * t ** 2 + 1
        h10 = lambda t: t ** 3 - 2 * t ** 2 + t
        h01 = lambda t: -2 * t ** 3 + 3 * t ** 2
        h11 = lambda t: t ** 3 - t ** 2
        if x < xa:
            h = xa - xl; t = (x - xl) / h; m0 = xa / h
            u = h10(t) * h * m0 + h01(t) * xa + h11(t) * h
        elif x > xb:
            h = xt - xb; t = (x - xb) / h; m1 = (c - xb) / h
            u = h00(t) * xb + h10(t) * h + h01(t) * c + h11(t) * h * m1
        return np.clip(u, 0, c)

    def lens_z(self, x, y):
        """(zu, zl, ok) 배열. ok = 그 y 에 렌즈가 있음"""
        xl, xt = self.x_le(y), self.x_te(y)
        ok = (x > xl) & (x < xt)
        if not ok.any():
            return None
        u = self.umap(x, xl, xt) / self.c
        zz = self.zc_ch + self.dz(x)
        te = 0.6 * u                                              # foil_wire 와 같은 뒷전 두께
        zu = zz + self.c * SD_UP(u) + 0.5 * te - FIL_INSET
        zl = zz + self.c * SD_LO(u) - 0.5 * te + FIL_INSET
        # 렌즈 끝: 시위 안(0 ≤ x ≤ c)에서만 타원으로 둥글게 닫음 → 날개 안에 묻힘. 시위 밖(LE/TE 페어링)은 얇게 하지 않고
        # 평면 끝(익형 앞전/뒷전)까지 그대로 → 날개 LE/TE 로 단차 없이 이어진다 (리뷰 v2 #5, #9).
        ya, ye = self.cap_y(x)
        t = np.clip((np.abs(y) - ya) / (ye - ya), 0, 1)
        k = np.sqrt(np.clip(1 - t * t, 0, 1))
        zm, hh = (zu + zl) / 2, (zu - zl) / 2
        zu, zl = zm + hh * k, zm - hh * k
        ok &= ((zu - zl) > 0.3) | ((t > 0.9) & (hh > 0.15))
        return zu, zl, ok

    def cap_y(self, x):
        """시위 안 렌즈 둥근 끝 |y| 범위 (시작, 끝). x = 0, c 에서 평면 끝 FIL_YP 로 시작해 25 mm 안에 FIL_YCAP 까지 넓어진다
        (x = 0 앞뒤로 렌즈 폭이 한 번에 바뀌면 로프트가 꼬여 노치가 생김). 시위 밖은 둥근 끝 없음(아주 먼 값)."""
        if x < 0 or x > self.c:
            return 1e4, 1e4 + 1
        w = float(smooth01(x / 25.0) * smooth01((self.c - x) / 25.0))
        ye = FIL_YP + (FIL_YCAP - FIL_YP) * w
        return ye - (FIL_YCAP - FIL_YA), ye

    def y_end(self, x):
        """렌즈가 있는 |y| 끝 (단면 표본 범위)"""
        if x < 0 or x > self.c:
            e = (-x / self.E_le) if x < 0 else ((x - self.c) / self.E_te)
            return FIL_YP * math.sqrt(max(1 - math.sqrt(min(max(e, 0.0), 1.0)), 0.0))
        return self.cap_y(x)[1]

    def radius(self, x):
        c = self.c
        a = smooth01((x - self.x0) / (0.50 * c)) * smooth01((self.x1 - x) / (0.35 * c))
        return float(c * (FIL_R_END + (FIL_R_MID - FIL_R_END) * a))

    def lens_poly(self, x):
        from shapely.geometry import Polygon
        if not (self.x0 < x < self.x1):
            return None
        ye = self.y_end(x)
        if ye < 2:
            return None
        y = ye * np.sin(np.linspace(0, np.pi / 2, 90))         # 끝 쪽 촘촘히
        r = self.lens_z(x, y)
        if r is None:
            return None
        zu, zl, ok = r
        n = int(np.argmin(ok)) if not ok.all() else len(y)     # 안쪽부터 이어진 부분만
        if n < 2:
            return None
        if n < len(y):                                          # 끝점을 두께 0.3 이 되는 곳으로 보간 (x 따라 연속으로 움직임)
            d0, d1 = zu[n - 1] - zl[n - 1] - 0.3, zu[n] - zl[n] - 0.3
            f = float(np.clip(d0 / (d0 - d1), 0, 1)) if d0 != d1 else 0.0
            ys = y[n - 1] + f * (y[n] - y[n - 1])
            zs = (zu[n - 1] + zl[n - 1]) / 2 + f * ((zu[n] + zl[n]) / 2 - (zu[n - 1] + zl[n - 1]) / 2)
            if ys - y[n - 1] > 0.05:
                y, zu, zl = np.r_[y[:n], ys], np.r_[zu[:n], zs + 0.15], np.r_[zl[:n], zs - 0.15]
            else:
                y, zu, zl = y[:n], zu[:n], zl[:n]
        else:
            y, zu, zl = y[:n], zu[:n], zl[:n]
        top = np.c_[np.r_[-y[::-1], y[1:]], np.r_[zu[::-1], zu[1:]]]
        bot = np.c_[np.r_[y[::-1], -y[1:]], np.r_[zl[::-1], zl[1:]]]
        P = Polygon(np.r_[top, bot])
        return P if P.is_valid else P.buffer(0)

    def section(self, x):
        """닫기까지 한 2D 단면 (shapely Polygon), 반경 (렌즈 없으면 None)"""
        from shapely.geometry import Polygon
        zt = float(np.interp(x, self.xg, self.top))
        F = Polygon(fus_section_pts(self.g, x, zt=zt, n_pts=240))
        L = self.lens_poly(x)
        if L is None:
            return F, None
        r = self.radius(x)
        U = F.union(L)
        if x < 0:                 # LE 페어링: 렌즈 끝 부리(볼록)를 작은 반경으로 둥글게 (시위 안 부리는 날개 속)
            r2 = FIL_R_LE_NOSE * float(smooth01((x - self.x0) / 12.0) * smooth01((self.x1 - x) / 12.0))
            if r2 > 0.05:
                U = U.buffer(-r2, quad_segs=16).buffer(r2, quad_segs=16)
        U = U.buffer(r, quad_segs=24).buffer(-r, quad_segs=24)
        if U.geom_type != "Polygon":
            U = max(U.geoms, key=lambda q: q.area)
        return U, r


def arc_sample(poly, n):
    """좌우 대칭 단면 → 오른쪽 반(아래 y=0 → 위 y=0)을 호 길이로 같은 간격 n//2+1 점, 왼쪽은 거울.
    시작 = 아래 가운데, 반시계(y 오른쪽 +, z 위 +). 렌즈가 커지거나 줄어도 점이 연속으로 움직인다(로프트 꼬임 방지)."""
    from shapely.geometry import LineString, box as sbox
    from shapely.geometry.polygon import orient
    E = np.asarray(orient(poly, 1.0).exterior.coords)[:-1]
    zmin, zmax = E[:, 1].min(), E[:, 1].max()
    cut = poly.exterior.intersection(LineString([(0, zmin - 50), (0, zmax + 50)]))
    zs = sorted(q.y for q in getattr(cut, "geoms", [cut]))
    zb, zt = zs[0], zs[-1]
    # 오른쪽 반 외곽선 = y ≥ 0 부분, 아래 → 위
    R = poly.intersection(sbox(0, zmin - 50, 1e4, zmax + 50))
    if R.geom_type != "Polygon":
        R = max(R.geoms, key=lambda q: q.area)
    Er = np.asarray(orient(R, 1.0).exterior.coords)[:-1]
    on_axis = np.abs(Er[:, 0]) < 1e-6
    # 반시계 순서에서 축 위 아래 점(zb)에서 시작해 축 위 위 점(zt)까지 가는 경로 (축 선분은 빼고)
    i0 = int(np.argmin(np.where(on_axis, np.abs(Er[:, 1] - zb), 1e9)))
    Er = np.roll(Er, -i0, axis=0)
    i1 = int(np.argmin(np.where(np.abs(Er[:, 0]) < 1e-6, np.abs(Er[:, 1] - zt), 1e9)))
    half = LineString(Er[: i1 + 1])
    m = n // 2
    ts = np.linspace(0, half.length, m + 1)
    P = np.array([half.interpolate(t).coords[0] for t in ts])
    P[0, 0] = P[-1, 0] = 0.0
    L = P[1:-1][::-1] * [-1, 1]
    return np.r_[P, L]


def fus_wire(RF, x):
    g, c = RF.g, RF.c
    poly, r = RF.section(x)
    pts = arc_sample(poly, N_SEC)
    # 모든 단면이 같은 매개변수(균일)를 쓰게 해서 로프트가 점 i ↔ 점 i 로 잇도록 한다 (꼬임 방지)
    par = list(np.linspace(0, 1, len(pts) + 1))
    return Wire([Edge.make_spline([Vector(x, y, z) for y, z in pts], periodic=True, parameters=par)]), pts


def fuselage_solid(g):
    """동체 + 날개 뿌리 필렛 (한 로프트). 반환: (Solid, 기수 방식, RootFillet, 단면 x 목록)"""
    from build123d import Vertex
    xN, Ln, c, xT = g["xN"], g["Ln"], g["c"], g["xT"]
    RF = RootFillet(g)
    xs = [xN + Ln * s for s in (0.01, 0.04, 0.10, 0.20, 0.35, 0.55, 0.78, 1.0)]
    xs += [v for v in (-0.85 * c, -0.6 * c) if v > xs[-1] + 5]
    # 렌즈 구간은 촘촘히 (렌즈 끝이 빨리 움직이는 LE·TE 근처 4 mm)
    # 렌즈 끝 |y| 는 x = 0, c 에서 기울기가 무한대(평면 필렛이 LE/TE 선에 접함) → 그 근처는 제곱 간격으로 더 촘촘히 (리뷰 v2 #5, #9 주름)
    g0 = -(np.linspace(np.sqrt(44.0), 0.0, 19) ** 2)                        # −44 … 0, 0 근처 간격 ≈ 0.1~0.4 mm
    g1 = c + np.linspace(0.0, np.sqrt(44.0), 19) ** 2                       # c … c + 44
    dense = np.r_[np.linspace(RF.x0 - 45, -48, 8)[:-1], g0[:-1], np.linspace(0, 25, 7), np.linspace(25, c - 25, 9)[1:-1],
                  np.linspace(c - 25, c, 7)[:-1], g1, np.arange(c + 48, RF.x1 + 12, 4.0), np.linspace(RF.x1 + 12, xT, 5)]
    dense = np.unique(np.round(dense, 3))
    xs += [float(v) for v in dense if v > xs[-1] + 5]
    wires = [fus_wire(RF, x)[0] for x in xs]
    try:
        return Solid.make_loft([Vertex(xN, 0, 0)] + wires, ruled=False), "vertex-nose", RF, xs
    except Exception:
        return Solid.make_loft(wires, ruled=False), "flat-nose", RF, xs


# ---------------------------------------------------------------- ∩ 꼬리 (Mugin 형, tail_study.md T-Q1~T-Q15)
# 사용자 피드백 2 (2026-10-05) "전체적인 꼬리 퀄리티가 MUGIN보다 좀 아쉬움".
#   핀(z 단면 로프트, NACA 0012, LE 후퇴 + 위끝 둥글게) → 1/4 원 굽힘(같은 단면 sweep, R_c = 0.25 c_h) → 수평판(같은 단면 압출).
#   핀 뿌리 = 붐 포드(x 단면 로프트): 붐 슬리브 Ø(OD+6) + 핀 뿌리 띠 + 가로 필렛(닫기 반경) + 등지느러미 필렛(r_LE, 붐 윗면 → 핀 LE)
#   + 뒤꿈치(포드 아랫면이 반경 1.2 D_p 로 말려 올라가 핀 TE 에서 닫힘). 붐 튜브는 뒤꿈치 안에서 끝난다.
# [목업 전용 치수] T-Q3/T-Q4(핀 뿌리 시위 c_fr, x_s)와 T-Q11(튜브 끝)은 draw_shape R-T1/R-T4/R-B5 와 다르다
#   → 통합 담당이 SHAPE.md/draw_shape.py 에 반영할 때까지 여기서만 계산한다 (CHANGE_REQUESTS 경유).
TQ_T, TQ_TE = 0.12, 0.8          # NACA 0012, 출력 TE 두께 (T-Q1)
TQ_RC = 0.25                     # 굽힘 중심선 반경 / c_h (T-Q6)
TQ_ELEV, TQ_RUD = 0.70, 0.40     # 승강타 힌지 / c_h, 방향타 시위 / c_h (T-Q12; T-Q13 0.30 → 0.40, 리뷰 v2 #4 방향타 면적)
TQ_HGAP, TQ_EGAP = 1.2, 2.0      # 힌지 틈, 조종면 끝 틈 (T-Q14)
TQ_JOINT = 10.0                  # 굽힘 끝 → 판 이음 (T-Q8)
TQ_FIL_YZ = 7.0                  # 핀 ↔ 포드 가로 필렛 반경 (보기용)
TQ_INSET = 0.2                   # 포드 속 핀 띠를 핀 겉면보다 안쪽으로 (불리언 안정, 작을수록 필렛 ↔ 핀 옆면 이음선이 작다)
TQ_TOP_EASE = 75.0               # 핀 LE 가 위끝에서 수직(굽힘과 접선)으로 서서히 바뀌는 높이 (40 → 75, 리뷰 v2 #7 무릎)
TQ_HEEL_TE_H, TQ_HEEL_TE_W = 3.0, 0.5   # 뒤꿈치 끝(x = te) 단면 높이·반폭 = 핀 TE 두께로 닫힘 (리뷰 v2 #1~#3)
TQ_N_SEC = 160


def naca_unit(u):
    """NACA 00xx 반두께 / (t/c), 닫힌 TE"""
    u = np.clip(u, 0, 1)
    return 5 * (0.2969 * np.sqrt(u) - 0.1260 * u - 0.3516 * u ** 2 + 0.2843 * u ** 3 - 0.1036 * u ** 4)


def naca_pts(tc, n=41):
    """Selig 순서 (윗면 TE → LE → 아랫면 TE) 단위 시위 점"""
    u = (1 - np.cos(np.linspace(0, np.pi, n))) / 2
    yt = tc * naca_unit(u)
    return np.r_[np.c_[u[::-1], yt[::-1]], np.c_[u[1:], -yt[1:]]]


class TailQ:
    """∩ 꼬리 치수와 모양 함수 (오른쪽 핀 기준, y = +yb). 좌표는 위와 같다."""

    def __init__(self, g):
        self.g = g
        b, c, ch, hf = g["b"], g["c"], g["ch"], g["hf"]
        xs = g["xs"]
        for _ in range(10):                                              # T-Q3 ↔ T-Q4 고정점
            lh = xs + 0.25 * ch - 0.25 * c
            cfr = float(np.clip(ds.ceil5(ds.P["Vv"] * b * b * c / (hf * lh) - ch), 1.2 * ch, min(1.6 * ch, 230)))
            xs_n = ds.ceil5(max(3.30 * c, g["xr"] + g["R"] + g["gapF"] + cfr - ch))
            if xs_n == xs:
                break
            xs = xs_n
        self.xs, self.cfr, self.ch, self.hf = xs, cfr, ch, hf
        self.lh = xs + 0.25 * ch - 0.25 * c
        self.te = xs + ch
        self.yb, self.zB, self.rB = g["yb"], g["zB"], g["rB"]
        self.t = TQ_T * ch
        self.zm = g["zStab"] + 0.06 * ch                                 # 수평판 시위면 (아랫면 = zStab)
        self.Rc = TQ_RC * ch
        self.z_top = self.zm - self.Rc                                   # 핀 곧은 부분 위끝 = 굽힘 시작
        self.z_r = self.zB + self.rB                                     # 핀 뿌리 기준 높이 (T-Q5)
        self.k = (cfr - ch) / (self.z_top - self.z_r)                    # LE 기울기 dx/dz
        self.sweep_deg = math.degrees(math.atan(self.k))
        # 포드 (T-Q10)
        self.Dp = g["OD"] + 6.0
        self.rp = self.Dp / 2
        self.z_pt = self.zB - self.rp + 1.2 * self.Dp                    # 포드 윗면 (핀 뿌리 쪽)
        self.Lh = 1.2 * self.Dp                                          # 뒤꿈치 반경
        self.x_end = self.te                                             # 포드 로프트 끝 = 핀 TE (리뷰 v2 #3)
        self.x_h0 = self.x_end - self.Lh                                 # 뒤꿈치 시작
        self.z_hc = self.z_pt - TQ_HEEL_TE_H                             # 뒤꿈치 아랫면이 te 에서 닿는 높이
        self.x_tube = self.te - self.Lh - 5                              # T-Q11 튜브 끝 (뒤꿈치 안)
        # 등지느러미 필렛 (T-Q9): 포드 윗면(수평)과 LE 직선에 접하는 오목 원
        x0 = self.te - cfr
        self.disk_edge = g["xr"] + g["R"]
        self.r_le = 5 * math.floor(min(0.35 * cfr, 2 * (x0 - self.disk_edge)) / 5)
        s = math.hypot(1, self.k)
        self.zc = self.z_pt + self.r_le
        self.xc = (x0 - self.k * self.z_r) + self.k * self.zc - self.r_le * s
        self.z_tan = self.zc - self.r_le * self.k / s
        self.z_cap = self.z_tan + 14.0                                    # 포드 속 핀 띠 위끝 (핀 속에 묻힘)
        self.x_p0 = self.xc - 30.0                                        # 포드 앞끝 (슬리브 시작)
        # 조종면·이음
        self.xe = xs + TQ_ELEV * ch
        self.xrud = self.te - TQ_RUD * ch
        self.y_joint = self.yb - self.Rc - TQ_JOINT
        self.y_elev = self.yb - self.Rc - 5
        self.z_r0 = self.z_pt + TQ_FIL_YZ + 2                            # 방향타 아래끝: 포드 필렛 바로 위
        self.z_r1 = self.z_top - 3                                       # 방향타 위끝: 굽힘 시작 바로 아래

    # --- 핀 평면형
    def x_le(self, z):
        z = np.asarray(z, float)
        E = TQ_TOP_EASE
        ze = self.z_top - E
        lin = self.te - self.cfr + self.k * (z - self.z_r)
        p0 = self.te - self.cfr + self.k * (ze - self.z_r)
        t = np.clip((z - ze) / E, 0, 1)
        h = (2 * t ** 3 - 3 * t ** 2 + 1) * p0 + (t ** 3 - 2 * t ** 2 + t) * self.k * E + (-2 * t ** 3 + 3 * t ** 2) * self.xs
        return np.where(z > ze, h, lin)

    def le_eff(self, z):
        """등지느러미 필렛까지 포함한 LE"""
        z = np.asarray(z, float)
        xl = self.x_le(z)
        dz = np.clip(z - self.zc, -self.r_le, 0)
        xd = self.xc + np.sqrt(np.maximum(self.r_le ** 2 - dz ** 2, 0))
        xd = np.where(z < self.z_pt, self.xc, xd)
        xd = np.where(z > self.z_tan, np.inf, xd)
        return np.minimum(xl, xd)

    def t_abs(self, z):
        return TQ_T * np.minimum(self.te - self.x_le(z), self.cfr)

    def hw(self, x, z):
        """핀(+등지느러미) 반두께 at (x, z). 등지느러미는 익형 앞 30 % 를 앞으로 늘린 모양 (최대 두께 뒤는 핀 그대로)"""
        z = np.asarray(z, float)
        xl = self.x_le(z)
        cf = self.te - xl
        le = self.le_eff(z)
        xm = xl + 0.3 * cf
        u = np.where(x >= xm, np.clip((x - xl) / cf, 0, 1),
                     0.3 * np.clip((x - le) / np.maximum(xm - le, 1e-6), 0, 1))
        h = self.t_abs(z) * naca_unit(u) + 0.5 * TQ_TE * u
        return np.where(x > le, h, 0.0)

    # --- 포드 (붐 슬리브 + 뒤꿈치)
    def pod_dims(self, x):
        """포드 반폭, 아랫면, 윗면. 뒤꿈치(x > x_h0): 옆에서 아랫면이 타원 1/4 로 말려 올라가고(te 에서 z_hc),
        반폭은 핀 TE 반두께까지 줄어 뒤에서 보면 둥근 물방울로 닫힌다 (Mugin, tail_study 1.2 / 리뷰 v2 #1~#3)."""
        r0 = self.rB + 0.6
        w = r0 + (self.rp - r0) * float(smooth01((x - self.x_p0) / 20.0))
        zt = self.zB + w + (self.z_pt - self.zB - self.rp) * float(smooth01((x - self.x_p0 - 4.0) / 26.0))   # 등지느러미 시작(xc) 전에 다 높아짐
        zb = self.zB - w
        if x > self.x_h0:
            t = min((x - self.x_h0) / (self.te - self.x_h0), 1.0)
            q = math.sqrt(max(1 - t * t, 0.0))
            zb = self.z_hc - (self.z_hc - zb) * q
            w = TQ_HEEL_TE_W + (w - TQ_HEEL_TE_W) * (1 - t * t) ** 0.75
        return w, zb, zt

    def pod_section(self, x):
        from shapely.geometry import Polygon
        w, zb, zt = self.pod_dims(x)
        ze = float(np.clip(self.zB, zb + 0.3 * (zt - zb), zt - 0.3 * (zt - zb)))
        th = np.linspace(0, 2 * np.pi, 120, endpoint=False)
        s, co = np.sin(th), np.cos(th)
        n = 2.3
        y = w * np.sign(co) * np.abs(co) ** (2 / n)
        z = np.where(s >= 0, ze + (zt - ze) * np.abs(s) ** (2 / n), ze - (ze - zb) * np.abs(s) ** (2 / n))
        P = Polygon(np.c_[y, z])
        # 핀 뿌리 띠 (포드 속 → 핀 속에 묻힘)
        zz = np.r_[np.arange((zb + zt) / 2, self.z_cap, 0.75), self.z_cap]
        h = self.hw(x, zz) - TQ_INSET
        tc = np.clip((zz - (self.z_cap - 12.0)) / 12.0, 0, 1)
        h = h * np.sqrt(np.clip(1 - tc * tc, 0, 1))
        ok = h > 0.05
        nn = int(np.argmin(ok)) if not ok.all() else len(zz)
        if nn >= 2:
            zz, h = zz[:nn], h[:nn]
            S = Polygon(np.r_[np.c_[h, zz], np.c_[-h[::-1], zz[::-1]]])
            if not S.is_valid:
                S = S.buffer(0)
            P = P.union(S)
        r = TQ_FIL_YZ                                                    # TE 까지 같은 반경 (리뷰 v2 #1: 어깨 턱 없앰)
        P = P.buffer(r, quad_segs=16).buffer(-r, quad_segs=16)
        if P.geom_type != "Polygon":
            P = max(P.geoms, key=lambda q: q.area)
        return P

    def pod_solid(self):
        xs = np.r_[self.x_p0, np.arange(self.x_p0 + 3, self.xc - 4, 6.0), np.arange(self.xc - 4, self.xc + 70, 3.0),
                   np.arange(self.xc + 70, self.x_h0, 8.0),
                   self.x_h0 + (self.te - self.x_h0) * np.sin(np.linspace(0, np.pi / 2, 22))]   # 뒤꿈치 끝 쪽 촘촘히
        xs = np.unique(np.round(xs, 3))
        wires = []
        for x in xs:
            pts = arc_sample(self.pod_section(float(x)), TQ_N_SEC)
            par = list(np.linspace(0, 1, len(pts) + 1))
            wires.append(Wire([Edge.make_spline([Vector(float(x), self.yb + py, pz) for py, pz in pts],
                                                periodic=True, parameters=par)]))
        return Solid.make_loft(wires, ruled=False), len(xs)

    # --- 핀 + 굽힘 + 판 토막
    def fin_wire(self, z):
        xl = float(self.x_le(z))
        cf = self.te - xl
        tc = float(self.t_abs(z)) / cf
        return foil_wire(naca_pts(tc), cf, lambda u, v: (xl + u, self.yb + v, z), te=TQ_TE)

    def fin_solid(self):
        E = TQ_TOP_EASE
        zz = np.r_[np.linspace(self.zB, self.z_top - E, 6), np.linspace(self.z_top - E, self.z_top, 10)[1:]]
        fin = Solid.make_loft([self.fin_wire(float(z)) for z in zz], ruled=False)
        top = Face(self.fin_wire(self.z_top))
        p0 = Vector(self.xs, self.yb, self.z_top)
        a = math.radians(45)
        pm = Vector(self.xs, self.yb - self.Rc + self.Rc * math.cos(a), self.z_top + self.Rc * math.sin(a))
        p1 = Vector(self.xs, self.yb - self.Rc, self.zm)
        bend = Solid.sweep(top, Wire([Edge.make_three_point_arc(p0, pm, p1)]), is_frenet=True)
        return fin, bend

    def stab_wire(self, y):
        return foil_wire(naca_pts(TQ_T), self.ch, lambda u, v: (self.xs + u, y, self.zm + v), te=TQ_TE)

    def stab_span(self, y0, y1):
        return Solid.extrude(Face(self.stab_wire(y0)), (0, y1 - y0, 0))

    def fin_side_area(self, n=2000):
        """핀 한 개 옆 투영 면적 (zB ~ zStab, 등지느러미 포함, 포드 윗면 아래는 직선 LE 연장으로)"""
        z = np.linspace(self.zB, self.g["zStab"], n)
        le = np.where(z < self.z_pt, self.x_le(z), self.le_eff(z))
        le = np.where(z > self.z_top, self.xs, le)
        return float(np.trapezoid(self.te - le, z)) if hasattr(np, "trapezoid") else float(np.trapz(self.te - le, z))


def build_tail(g, add):
    """∩ 꼬리 부품 (T-Q1~T-Q15). 반환: (TailQ, 정보 dict)"""
    T = TailQ(g)
    yb, BIGZ = T.yb, 400.0
    t0 = time.time()
    pod, n_pod = T.pod_solid()
    fin, bend = T.fin_solid()
    stub = T.stab_span(T.yb - T.Rc, T.y_joint)                       # 굽힘 끝 → 판 이음 (−y 방향)
    # 뒤꿈치는 포드 로프트 단면이 직접 닫는다 (모서리 필렛 없음). 핀은 뒤꿈치 구간에서 포드 윗면 조금 아래까지만 남겨 포드 속에 묻는다.
    fin_c = solid_of(fin - box(T.x_h0 - 1, T.te + 5, yb - 40, yb + 40, T.zB - 80, T.z_pt - 2.5))
    part = solid_of(fin_c + pod)
    heel_fillet = "loft (단면으로 닫음)"
    part = solid_of(part + bend + stub)
    # 승강타 끝 자리 (판 토막 안), 방향타 자리
    part = solid_of(part - box(T.xe - TQ_HGAP / 2, T.te + 5, T.y_joint - 1, T.y_elev + TQ_EGAP, T.zm - 30, T.zm + 30))
    part = solid_of(part - box(T.xrud - TQ_HGAP / 2, T.te + 5, yb - 40, yb + 40, T.z_r0 - TQ_EGAP, T.z_r1 + TQ_EGAP))
    rud = solid_of(fin & box(T.xrud + TQ_HGAP / 2, T.te + 5, yb - 40, yb + 40, T.z_r0, T.z_r1))
    for s, side in ((1, "R"), (-1, "L")):
        p, r = (part, rud) if s > 0 else (part.mirror(Plane.XZ), rud.mirror(Plane.XZ))
        add("tail", f"fin_{side}_with_bend_pod", p, "tail")
        add("tail", f"rudder_{side}", r, "ctrl")
    # 수평판 가운데 (|y| ≤ y_joint) 3 조각, 승강타 자리 뺌
    yj = T.y_joint
    cuts = [-yj + 2 * yj * k / 3 for k in range(4)]
    for k in range(3):
        sp = T.stab_span(cuts[k], cuts[k + 1])
        sp = solid_of(sp - box(T.xe - TQ_HGAP / 2, T.te + 5, -T.y_elev - TQ_EGAP, T.y_elev + TQ_EGAP, -BIGZ, BIGZ))
        add("tail", f"h_stab_{k + 1}", sp, "tail")
    # 승강타 좌우 (가운데 틈 2), 반쪽마다 2 토막 (혀 + M3 이음, 수평판 이음과 엇갈림)
    ym = (TQ_EGAP / 2 + T.y_elev) / 2
    for s, side in ((1, "R"), (-1, "L")):
        for k, (ya, yb_) in enumerate(((TQ_EGAP / 2, ym), (ym, T.y_elev))):
            y0, y1 = sorted((s * ya, s * yb_))
            el = solid_of(T.stab_span(y0, y1) & box(T.xe + TQ_HGAP / 2, T.te + 5, y0, y1, -BIGZ, BIGZ))
            add("tail", f"elevator_{side}{k + 1}", el, "ctrl")
    # 정보
    Sv1 = T.fin_side_area()
    b, c = g["b"], g["c"]
    info = dict(
        xs=T.xs, ch=T.ch, cfr=T.cfr, c_tip=T.ch, hf=T.hf, lh=round(T.lh, 2), te=T.te,
        Vh=round(2 * yb * T.ch * T.lh / (b * c * c), 4),
        Vv_formula=round((T.cfr + T.ch) * T.hf * T.lh / (b * c * b), 4),
        Vv_measured=round(2 * Sv1 * T.lh / (b * c * b), 4), Sv_one_fin_mm2=round(Sv1, 0),
        sweep_LE_deg=round(T.sweep_deg, 1), R_bend=T.Rc, R_bend_outer=round(T.Rc + T.t / 2, 1),
        R_bend_inner=round(T.Rc - T.t / 2, 1), t=round(T.t, 1), z_stab_chordline=round(T.zm, 1),
        r_LE_fillet=T.r_le, dorsal_start_x=round(T.xc, 1), fin_root_LE_x=round(T.te - T.cfr, 1),
        rear_disk_edge_x=round(T.disk_edge, 1), fin_root_LE_minus_disk=round(T.te - T.cfr - T.disk_edge, 1),
        pod_D=T.Dp, pod_x=[round(T.x_p0, 1), round(T.x_end, 1)], heel_R=round(T.Lh, 1), tube_end_x=round(T.x_tube, 1),
        tube_grip=round(T.x_tube - T.x_p0, 1), elev_hinge_x=T.xe, elev_chord=round(T.te - T.xe, 1),
        elev_half_span=round(T.y_elev - TQ_EGAP / 2, 1), rudder_hinge_x=T.xrud, rudder_chord=round(T.te - T.xrud, 1),
        rudder_z=[round(T.z_r0, 1), round(T.z_r1, 1)], stab_joint_y=T.y_joint, stab_cuts_y=[round(v, 1) for v in cuts],
        elev_cuts_y=[round(TQ_EGAP / 2, 1), round(ym, 1), round(T.y_elev, 1)], hinge_gap=TQ_HGAP, end_gap=TQ_EGAP,
        fillet_yz=TQ_FIL_YZ, heel_edge_fillet=heel_fillet, n_pod_sec=n_pod, t_tail_s=round(time.time() - t0, 1),
    )
    return T, info


# ---------------------------------------------------------------- 조립
def build(b, c):
    t0 = time.time()
    g = ds.design(b, c)
    parts = []   # (group, name, shape, color_key)

    def add(group, name, shp, col):
        parts.append((group, name, shp, col))

    # --- 동체: 앞 조각들 (xN..0), 합친 중앙 조각 (0..c), 뒤 조각 (c..xT)
    fus, nose_mode, RF, fus_xs = fuselage_solid(g)
    fcuts, hatch = front_split(g)
    for k in range(len(fcuts) - 1):
        piece = solid_of(fus & xslab(fcuts[k], fcuts[k + 1]))
        if hatch and fcuts[k] < hatch[0] < fcuts[k + 1]:
            hb = box(hatch[0], hatch[1], -BIG, BIG, g["H"] / 2 - 18, BIG)   # 해치 = 평평한 지붕 한 장
            add("fuselage", "hatch", solid_of(piece & hb), "hatch")
            piece = solid_of(piece - hb)
        add("fuselage", f"fus_front_{k + 1}", piece, "fuselage")
    add("fuselage", "fus_rear_tailcone", solid_of(fus & xslab(c, g["xT"] + 1)), "fuselage")

    # --- 합친 중앙 조각 = 동체 중앙 구간(0..c) + 날개 뿌리(|y| ≤ MERGED_Y), 한 솔리드
    # (로프트 렌즈 끝이 단면 사이에서 |y| 115 를 살짝 넘을 수 있어(날개 속) 합친 조각 폭으로 자른다)
    mid = solid_of(fus & box(0, c, -MERGED_Y, MERGED_Y, -BIG, BIG))
    root = wing_seg(g, -MERGED_Y, MERGED_Y)
    merged = solid_of(mid + root)
    add("centre", "merged_centre_fus_mid_plus_wing_root", merged, "merged")

    # --- 날개: 중앙익 L/R (MERGED_Y..yb), 바깥 날개 조각 (yb..b/2, ≤ 235씩) + 보조익
    yb, half = g["yb"], b / 2
    for s, side in ((1, "R"), (-1, "L")):
        y0, y1 = sorted((s * MERGED_Y, s * yb))
        add("wing", f"centre_wing_{side}", wing_seg(g, y0, y1), "centre_wing")
        n_o = math.ceil((half - yb) / ds.P["seg"])
        ocuts = [yb + (half - yb) * k / n_o for k in range(n_o + 1)]
        ya0, ya1 = g["yA0"], g["yA1"]
        xh = AIL_HINGE * c
        for k in range(n_o):
            y0, y1 = sorted((s * ocuts[k], s * ocuts[k + 1]))
            seg = wing_seg(g, y0, y1)
            lo, hi = max(ocuts[k], ya0), min(ocuts[k + 1], ya1)
            if hi > lo:
                yy = sorted((s * lo, s * hi))
                seg = solid_of(seg - box(xh - GAP / 2, c + 5, yy[0], yy[1], -BIG, BIG))
            add("wing", f"outer_wing_{side}{k + 1}", seg, "outer_wing")
        yy = sorted((s * ya0, s * ya1))
        ail = solid_of(wing_seg(g, yy[0], yy[1]) & box(xh + GAP / 2, c + 5, yy[0], yy[1], -BIG, BIG))
        add("wing", f"aileron_{side}", ail, "ctrl")

    # --- 붐 · 노드블록 · 리프트 모터 · 프롭 (튜브 뒤끝은 꼬리 뒤꿈치 안 = T-Q11, 앞끝은 PLA 둥근 마개)
    rB = g["rB"]
    tube_end = TailQ(g).x_tube
    for s, side in ((1, "R"), (-1, "L")):
        y = s * yb
        add("booms", f"boom_{side}_carbon_OD{g['OD']}", cyl_x(g["xB0"], tube_end, y, g["zB"], rB), "boom")
        add("booms", f"boom_cap_front_{side}", boom_cap(g["xB0"], y, g["zB"], rB), "node")
        add("booms", f"nodeblock_{side}", box(0.15 * c, 0.70 * c, y - rB - 6, y + rB + 6,
                                              g["zB"] - rB - 6, g["zW"] + 6), "node")
        for xm, fr in ((g["xf"], "front"), (g["xr"], "rear")):
            z0 = g["zB"] + rB
            clamp = box(xm - 22, xm + 22, y - rB - 5, y + rB + 5, g["zB"] - rB - 5, z0 + 3)
            add("lift", f"lift_mount_{side}_{fr}", solid_of(clamp + cyl_z(xm, y, z0 + 3, z0 + MOUNT_H, 17)), "node")
            add("lift", f"lift_motor_MN501S_{side}_{fr}", cyl_z(xm, y, z0 + MOUNT_H, z0 + MOUNT_H + MN501_H, MN501_D / 2), "motor")
            add("lift", f"lift_prop_{g['DL_in']}in_{side}_{fr}",
                cyl_z(xm, y, g["zProp"] - PROP_T / 2, g["zProp"] + PROP_T / 2, g["R"]), "prop")

    # --- 푸셔 (6S AT3520급, 12″)
    xT, zt = g["xT"], g["zThr"]
    xM0 = xT + FW_GAP + MOUNT_T                                       # 모터 캔 앞면
    xP = pusher_xP(g)
    plate = cyl_x(xT + FW_GAP, xM0, 0, zt, 24)
    for ang in (45, 135, 225, 315):                                   # 스탠드오프 4개 (방화벽 → 마운트 판)
        a_ = math.radians(ang)
        plate = solid_of(plate + cyl_x(xT - 2, xT + FW_GAP, 18 * math.cos(a_), zt + 18 * math.sin(a_), 2.5))
    add("pusher", "pusher_mount_plate", plate, "node")
    add("pusher", "pusher_motor_AT3520", cyl_x(xM0, xM0 + AT3520_L, 0, zt, AT3520_D / 2), "motor")
    spin = Solid.make_cone(15, 3, 30, Plane((xP - PROP_T / 2, 0, zt), z_dir=(1, 0, 0)))
    add("pusher", "pusher_spinner", spin, "motor")
    add("pusher", f"pusher_prop_{g['DP_in']:.0f}in",
        Solid.make_cylinder(g["Rp"], PROP_T, Plane((xP - PROP_T / 2, 0, zt), z_dir=(1, 0, 0))), "prop")

    # --- ∩ 꼬리 (Mugin 형, T-Q1~T-Q15): 핀+굽힘+포드 L/R, 방향타 L/R, 수평판 3 조각, 승강타 4 토막
    T, tail_info = build_tail(g, add)

    # --- 착륙장치: PLA 아치 2개 (R-G, 2026-10-05 PLA 결정)
    for xg, nm in zip(g["xg"], ("front", "rear")):
        add("gear", f"gear_arch_{nm}", gear_arch(g, xg), "gear")

    # --- 참고: CG 표시 (동체 안, 30 % MAC)
    add("reference", "ref_CG_30pctMAC", Solid.make_sphere(8, Plane((g["xCG"], 0, 0))), "ref")
    # 꼬리 목업 치수(T-Q3/T-Q4/T-Q11)로 g 를 덮어 쓴 사본을 돌려준다 (draw_shape 규칙값은 tail_info.rule_draw_shape)
    tail_info["rule_draw_shape"] = dict(xs=g["xs"], cv=g["cv"], cfr=round(g["cfr"], 2), xB1=g["xB1"],
                                        Vh=round(g["Vh"], 4), Vv=round(g["Vv"], 4))
    # xB1 = 실제 튜브 끝(T-Q11), 꼬리 TE 는 x_tail_te 로 따로 (리뷰 v2 #12)
    g = dict(g, xs=T.xs, cv=T.ch, cfr=T.cfr, lh=T.lh, xB1=T.x_tube, x_tail_te=T.te, Vh=tail_info["Vh"],
             Vv=tail_info["Vv_measured"])
    xP = pusher_xP(g)
    tail_info["checks_mockup"] = mockup_tail_checks(g, T, xP, tail_info)
    return g, parts, dict(tail=tail_info, nose=nose_mode, hatches=[hatch] if hatch else [], front_cuts=fcuts, xP=xP,
                          saddle_x0=saddle_start(g), fillet_raise=RF.raise_max, n_fus_sec=len(fus_xs),
                          t_build=time.time() - t0)


CAP_WALL, CAP_GRIP = 1.6, 15.0                   # 붐 앞 마개 벽 두께, 튜브 물림 길이 (리뷰 v2 #10)


def boom_cap(x0, y, z, r, L=22.0):
    """붐 앞끝 PLA 마개: 튜브 겉에 CAP_GRIP 만큼 씌우고(벽 CAP_WALL) 앞은 반타원 (길이 L)"""
    ws = []
    for f in np.linspace(0, 1, 7)[:-1]:
        rr = (r + CAP_WALL) * math.sqrt(1 - f * f)
        ws.append(Wire([Edge.make_circle(rr, Plane((x0 - L * f, y, z), z_dir=(1, 0, 0)))]))
    from build123d import Vertex
    nose = Solid.make_loft(ws + [Vertex(x0 - L, y, z)])
    return solid_of(nose + cyl_x(x0, x0 + CAP_GRIP, y, z, r + CAP_WALL))


def mockup_tail_checks(g, T, xP, ti):
    """draw_shape 점검 중 꼬리에 걸린 것을 목업 꼬리 값(x_s, c_fr, 튜브 끝)으로 다시 돈다 (리뷰 v2 #12).
    반환: [(이름, 값, 기준, 통과)]"""
    P = ds.P
    wake = g["zStab"] - (g["zThr"] + g["Rp"]) - (T.xs - xP) * ds.TAN(P["alpha_wake"])
    Lb = T.x_tube - g["xB0"]
    rdf = T.te - T.cfr - (g["xr"] + g["R"])
    return [
        ("Vh", round(ti["Vh"], 3), "0.55~0.75", 0.55 <= ti["Vh"] <= 0.75),
        ("Vv (측정, 핀 투영)", round(ti["Vv_measured"], 4), "0.045 ± 0.003 (R-T 목표), 0.035~0.055 (점검)",
         0.042 <= ti["Vv_measured"] <= 0.048),
        ("수평판 시위 / 핀 뿌리 ≤ 230", f"{T.ch:.0f} / {T.cfr:.0f}", "≤ 230", max(T.ch, T.cfr) <= 230),
        ("붐 튜브 길이 (2 m 재고)", round(Lb, 1), f"≤ {P['Lboom_max']:.0f}", Lb <= P["Lboom_max"]),
        ("후류(α−ε 6°) ↔ 수평판 (목업 xP)", round(wake, 1), "≥ 20", wake >= 19.5),
        ("뒤 디스크 가장자리 ↔ 핀 뿌리 LE", round(rdf, 1), f"≥ 0.15 R = {0.15 * g['R']:.1f}", rdf >= 0.15 * g["R"] - 0.05),
        ("수평판 AR", round(2 * g["yb"] / T.ch, 2), "≤ 7.0", 2 * g["yb"] / T.ch <= 7.0 + 1e-6),
    ]


def pusher_xP(g):
    """목업 프롭면 x = 방화벽 + 틈 + 마운트 판 + 모터 캔 + 허브 (리뷰 D1)"""
    return g["xT"] + FW_GAP + MOUNT_T + AT3520_L + HUB_T


def saddle_start(g, tol=0.2):
    xs = np.arange(g["xN"], 0, 1.0)
    return float(xs[np.argmax(ds.fus_top(g, xs) > g["H"] / 2 + tol)])


def front_split(g):
    """앞 동체(x_N..0) 분할 + 해치 한 장 (R-C4, R-C6).
    해치 = 해치 구역 [x_N + 0.2 L_f, min(LE − 0.15c, 새들 시작 − 10)] 안의 평평한 지붕 한 장(≤ 195).
    분할선 = 해치 앞뒤로 CUT_KEEP 떨어진 곳, 조각 ≤ 235. 안 되면 균등 분할 + 해치 없음."""
    seg, keep = ds.P["seg"], CUT_KEEP
    hz0 = g["xN"] + 0.20 * g["Lf"]
    hz1 = min(-0.15 * g["c"], saddle_start(g) - 10)
    a = hz0
    c1 = math.floor((a - keep) / 5) * 5
    e = min(hz1, a + ds.P["hatch_max"], c1 + seg - keep)          # 해치 조각 ≤ 235
    c2 = math.ceil((e + keep) / 5) * 5
    cuts = [g["xN"]]
    # c1 앞은 균등 분할
    n1 = math.ceil((c1 - g["xN"]) / seg - 1e-9)
    cuts += [g["xN"] + (c1 - g["xN"]) * k / n1 for k in range(1, n1 + 1)]
    cuts.append(c2)
    n2 = math.ceil((0 - c2) / seg - 1e-9)
    cuts += [c2 + (0 - c2) * k / n2 for k in range(1, n2 + 1)]
    lens = np.diff(cuts)
    gear_ok = all(abs(xc - xg) >= 20 for xc in cuts[1:-1] for xg in g["xg"])
    if e - a > 40 and c2 - c1 <= seg and lens.min() > 40 and lens.max() <= seg and gear_ok:
        return cuts, (a, e)
    n = math.ceil(-g["xN"] / seg)
    return [g["xN"] + (-g["xN"]) * k / n for k in range(n + 1)], None


def gear_arch(g, xg):
    """정면에서 본 아치 (발 ±track/2, 지면 zG) → x 방향으로 GEAR_W 두께 압출"""
    t, zb = g["track"] / 2, float(ds.fus_bottom(g, xg))
    a = 0.32 * g["W"]
    outer = [(-t, g["zG"]), (-a, zb), (a, zb), (t, g["zG"])]
    # 안쪽 선 = 각 선분을 GEAR_T 만큼 안쪽(아래/안)으로 평행이동한 선의 교점
    def off(p, q):
        d = np.subtract(q, p); n = np.array([d[1], -d[0]]) / np.hypot(*d)   # 진행 방향 오른쪽 = 아래쪽
        return np.add(p, -n * GEAR_T), np.add(q, -n * GEAR_T)
    segs = [off(outer[i], outer[i + 1]) for i in range(3)]
    def isect(s1, s2):
        p, r = s1[0], s1[1] - s1[0]; q, sv = s2[0], s2[1] - s2[0]
        cr = lambda m, n: m[0] * n[1] - m[1] * n[0]
        tt = cr(q - p, sv) / cr(r, sv)
        return p + tt * r
    inner = [segs[0][0], isect(segs[0], segs[1]), isect(segs[1], segs[2]), segs[2][1]]
    # 발끝은 지면에 수평으로 자른다
    inner[0] = (inner[0][0] + (g["zG"] - inner[0][1]) * 0, g["zG"])
    inner[-1] = (inner[-1][0], g["zG"])
    poly = outer + inner[::-1]
    # 다각형이 시계/반시계 섞이지 않게 바깥 → 안쪽 역순
    pts = [Vector(xg - GEAR_W / 2, y, z) for (y, z) in poly]
    face = Face(Wire.make_polygon(pts, close=True))
    return Solid.extrude(face, (GEAR_W, 0, 0))


# ---------------------------------------------------------------- STEP
def export(parts, path):
    groups = {}
    for grp, name, shp, col in parts:
        shp.label = name
        shp.color = Color(*COL[col])
        groups.setdefault(grp, []).append(shp)
    kids = []
    for grp, lst in groups.items():
        cp = Compound(children=lst)
        cp.label = grp
        kids.append(cp)
    asm = Compound(children=kids)
    asm.label = path.stem
    export_step(asm, str(path))
    return asm


# ---------------------------------------------------------------- 렌더 (화가 알고리즘, 정사영)
def subdivide(V, T, lmax=30.0, it=6):
    """긴 삼각형을 4분할 (화가 알고리즘 깊이 정렬 오류 줄이기)"""
    for _ in range(it):
        tri = V[T]
        e = np.max(np.linalg.norm(tri - np.roll(tri, 1, axis=1), axis=2), axis=1)
        big = e > lmax
        if not big.any():
            break
        Tb = T[big]
        m01 = (V[Tb[:, 0]] + V[Tb[:, 1]]) / 2; m12 = (V[Tb[:, 1]] + V[Tb[:, 2]]) / 2; m20 = (V[Tb[:, 2]] + V[Tb[:, 0]]) / 2
        n0 = len(V); k = len(Tb)
        V = np.vstack([V, m01, m12, m20])
        i01, i12, i20 = np.arange(n0, n0 + k), np.arange(n0 + k, n0 + 2 * k), np.arange(n0 + 2 * k, n0 + 3 * k)
        new = np.vstack([np.c_[Tb[:, 0], i01, i20], np.c_[i01, Tb[:, 1], i12], np.c_[i20, i12, Tb[:, 2]], np.c_[i01, i12, i20]])
        T = np.vstack([T[~big], new])
    return V, T


def tess(parts):
    out = []
    for grp, name, shp, col in parts:
        v, t = shp.tessellate(0.25, 0.15)
        V = np.array([[p.X, p.Y, p.Z] for p in v]); T = np.array(t, int)
        if len(T):
            V, T = subdivide(V, T, 60.0 if col == "prop" else 30.0)
            out.append((name, col, V, T))
    return out


VIEWS = {
    # name: (screen-right, screen-up, toward-viewer)
    "top": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),          # 위에서, 기수 왼쪽, 오른날개 위쪽
    "side": ((1, 0, 0), (0, 0, 1), (0, 1, 0)),         # 오른쪽에서, 기수 왼쪽
    "front": ((0, -1, 0), (0, 0, 1), (-1, 0, 0)),      # 앞에서 (오른날개가 화면 왼쪽)
}


def iso_basis(az=-35, el=25):
    # 카메라 = 앞-오른쪽-위 (기수 −x, 오른쪽 +y)
    a, e = math.radians(az), math.radians(el)
    d = np.array([-math.cos(e) * math.cos(a), -math.cos(e) * math.sin(a), math.sin(e)])   # toward viewer
    up0 = np.array([0, 0, 1.0])
    r = np.cross(up0, d); r /= np.linalg.norm(r)
    u = np.cross(d, r)
    return r, u, d


def render(meshes, view, path, title, g):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    plt.rcParams["font.family"] = "Malgun Gothic"
    plt.rcParams["axes.unicode_minus"] = False
    r, u, d = (np.array(a, float) for a in (VIEWS[view] if view in VIEWS else iso_basis()))
    light = d * 0.7 + u * 0.5 + r * 0.2; light /= np.linalg.norm(light)
    polys, cols, depth = [], [], []
    for name, ck, V, T in meshes:
        P2 = np.c_[V @ r, V @ u]; D = V @ d
        tri = V[T]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        nn = np.linalg.norm(n, axis=1); nn[nn == 0] = 1
        n = n / nn[:, None]
        shade = 0.35 + 0.65 * np.abs(n @ light)
        base = np.array(COL[ck])
        rgba = np.c_[np.clip(base[None, :3] * shade[:, None], 0, 1), np.full(len(T), base[3])]
        polys.append(P2[T]); cols.append(rgba); depth.append(D[T].mean(axis=1))
    polys = np.concatenate(polys); cols = np.concatenate(cols); depth = np.concatenate(depth)
    order = np.argsort(depth)
    fig, ax = plt.subplots(figsize=(15, 10))
    pc = PolyCollection(polys[order], facecolors=cols[order], edgecolors=cols[order], linewidths=0.15)
    ax.add_collection(pc)
    allp = polys.reshape(-1, 2)
    lo, hi = allp.min(0), allp.max(0); pad = 0.04 * (hi - lo).max()
    ax.set_xlim(lo[0] - pad, hi[0] + pad); ax.set_ylim(lo[1] - pad, hi[1] + pad)
    ax.set_aspect("equal")
    if view == "iso":
        ax.axis("off")
    else:
        ax.grid(lw=0.3, color="#ddd"); ax.tick_params(labelsize=7)
        lab = {"top": ("x (뒤 +) mm", "y (오른쪽 +) mm"), "side": ("x (뒤 +) mm", "z (위 +) mm"),
               "front": ("-y (화면 오른쪽 = 왼날개) mm", "z (위 +) mm")}[view]
        ax.set_xlabel(lab[0], fontsize=8); ax.set_ylabel(lab[1], fontsize=8)
    ax.set_title(title, fontsize=11, loc="left")
    from matplotlib.patches import Patch
    leg = [("동체 조각", "fuselage"), ("해치", "hatch"), ("합친 중앙 조각", "merged"), ("중앙익 L/R", "centre_wing"),
           ("바깥 날개", "outer_wing"), ("조종면", "ctrl"), ("카본 붐", "boom"), ("노드블록·마운트", "node"),
           ("모터", "motor"), ("프롭 디스크", "prop"), ("꼬리", "tail"), ("착륙장치(PLA)", "gear")]
    ax.legend(handles=[Patch(fc=COL[k][:3], ec="#333", label=t) for t, k in leg], fontsize=7, loc="lower right",
              ncol=2, framealpha=0.9)
    fig.savefig(path, dpi=140, bbox_inches="tight")
    plt.close(fig)


def _zbuffer_image(meshes, r, u, d, C, half, npx=620):
    """간단한 z-버퍼 래스터라이저 (numpy): 삼각형을 화면에서 1.2 px 이하로 쪼개 점으로 찍고 픽셀마다 가장 앞 점을 고른다.
    정점 법선을 보간(부드러운 음영)하므로 면이 꺾이는 곳(오목 모서리·턱)은 음영이 끊겨 보인다."""
    W_, H_ = npx, int(npx * 0.8)
    s = W_ / (2 * half)                                       # px / mm
    c2 = np.array([C @ r, C @ u])
    light = d * 0.55 + u * 0.65 + r * 0.30; light /= np.linalg.norm(light)
    zbuf = np.full(H_ * W_, -np.inf); nbuf = np.zeros((H_ * W_, 3)); kbuf = np.full(H_ * W_, -1)
    for ci, (name, ck, V, T) in enumerate(meshes):
        P = np.c_[(V @ r - c2[0]) * s + W_ / 2, (c2[1] - V @ u) * s + H_ / 2]
        D = V @ d
        fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        vn = np.zeros_like(V)
        for k in range(3):
            np.add.at(vn, T[:, k], fn)
        vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
        tp = P[T]
        vis = ((tp[:, :, 0].max(1) >= 0) & (tp[:, :, 0].min(1) < W_) & (tp[:, :, 1].max(1) >= 0) & (tp[:, :, 1].min(1) < H_))
        vis &= (fn @ d) > 0                                   # 뒷면 버림 (OCC 면 방향 = 바깥)
        T = T[vis]
        A = np.c_[P, D, vn]
        tri_all = A[T]                                        # (n, 3, 6) 정점 속성: x, y, depth, 법선
        e_all = np.max(np.linalg.norm(tri_all[:, :, :2] - np.roll(tri_all[:, :, :2], 1, axis=1), axis=2), axis=1)
        n_all = np.clip(np.ceil(e_all / 0.9), 1, 600).astype(int)   # 삼각형마다 무게중심 격자 (점 간격 ≤ 0.9 px)
        for nv in np.unique(n_all):
            ii, jj = np.meshgrid(np.arange(nv + 1), np.arange(nv + 1), indexing="ij")
            m_ = (ii + jj) <= nv
            Wb = np.c_[ii[m_], jj[m_], nv - ii[m_] - jj[m_]] / nv
            sel = tri_all[n_all == nv]
            step = max(1, 400000 // len(Wb))
            for j in range(0, len(sel), step):
                pts = np.einsum("kc,scd->skd", Wb, sel[j:j + step]).reshape(-1, 6)
                ix, iy = np.floor(pts[:, 0]).astype(int), np.floor(pts[:, 1]).astype(int)
                ok = (ix >= 0) & (ix < W_) & (iy >= 0) & (iy < H_)
                pts, pix = pts[ok], (iy * W_ + ix)[ok]
                w = pts[:, 2] > zbuf[pix]                         # 앞쪽 후보만, 깊이 오름차순 → 같은 픽셀은 마지막(가장 앞)이 남음
                pix, pts = pix[w], pts[w]
                o = np.argsort(pts[:, 2], kind="stable")
                pix, pts = pix[o], pts[o]
                w = np.ones(len(pix), bool)
                zbuf[pix[w]] = pts[w, 2]; nbuf[pix[w]] = pts[w, 3:]; kbuf[pix[w]] = ci
    pix = np.nonzero(kbuf >= 0)[0]
    Z, N, K = zbuf[pix], nbuf[pix], kbuf[pix]
    N = N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
    N = np.where((N @ d)[:, None] < 0, -N, N)                 # 뒷면 법선 뒤집기
    diff = np.clip(N @ light, 0, 1)
    h = light + d; h /= np.linalg.norm(h)
    spec = np.clip(N @ h, 0, 1) ** 40
    base = np.array([COL[meshes[k][1]][:3] for k in range(len(meshes))])[K]
    col = np.clip(base * (0.28 + 0.72 * diff)[:, None] + 0.25 * spec[:, None], 0, 1)
    img = np.ones((H_ * W_, 3))
    img[pix] = col
    img = img.reshape(H_, W_, 3)
    # 실루엣·깊이 단차 선 (깊이가 갑자기 바뀌는 곳)
    zf = np.where(np.isfinite(zbuf), zbuf, -1e9).reshape(H_, W_)
    edge = np.zeros((H_, W_), bool)
    edge[:, 1:] |= np.abs(zf[:, 1:] - zf[:, :-1]) > 6
    edge[1:, :] |= np.abs(zf[1:, :] - zf[:-1, :]) > 6
    img[edge] *= 0.35
    return img


def render_closeup(parts, path, title, centre, half, views):
    """뿌리 필렛 근접 그림: 중심 centre 둘레 ±half 만, 고운 메시, z-버퍼. views = [(부제, az, el), ...] 나란히"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = "Malgun Gothic"
    plt.rcParams["axes.unicode_minus"] = False
    C = np.asarray(centre, float)
    meshes = []
    for grp, name, shp, col in parts:
        bb = shp.bounding_box()
        if (bb.min.X > C[0] + half or bb.max.X < C[0] - half or bb.min.Y > C[1] + half
                or bb.max.Y < C[1] - half or bb.min.Z > C[2] + half or bb.max.Z < C[2] - half) \
                or col == "prop":
            continue
        q = 1.6 * half                                        # 긴 부품(붐 등)은 보이는 상자만 잘라 쓴다 (래스터 시간)
        if max(bb.size.X, bb.size.Y, bb.size.Z) > 2 * q:
            try:
                shp = shp & box(C[0] - q, C[0] + q, C[1] - q, C[1] + q, C[2] - q, C[2] + q)
            except Exception:                                 # noqa: BLE001
                pass
        v, t = shp.tessellate(0.05, 0.06)
        V = np.array([[p.X, p.Y, p.Z] for p in v]); T = np.array(t, int)
        if len(T):
            V, T = subdivide(V, T, max(4.0, half / 25), it=8)
        if len(T):
            keep = (np.abs(V[T] - C).min(axis=1) < 2.5 * half).all(axis=1)
            if keep.any():
                meshes.append((name, col, V, T[keep]))
    fig, axs = plt.subplots(1, len(views), figsize=(7.5 * len(views), 6.4))
    for ax, (sub, az, el) in zip(np.atleast_1d(axs), views):
        r, u, d = iso_basis(az, el)
        ax.imshow(_zbuffer_image(meshes, r, u, d, C, half), interpolation="lanczos")
        ax.axis("off"); ax.set_title(sub, fontsize=10)
    fig.suptitle(title, fontsize=10, x=0.01, y=1.04, ha="left")
    fig.tight_layout()
    fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- main
def main():
    a = [float(v) for v in sys.argv[1:]]
    b = a[0] if a else 2000.0
    c = a[1] if len(a) > 1 else 235.0
    stem = f"b{int(b)}_c{int(c)}"
    g, parts, info = build(b, c)
    step = HERE / f"quadplane_mockup_{stem}.step"
    asm = export(parts, step)
    bb = asm.bounding_box()
    rows = []
    for grp, name, shp, col in parts:
        pb = shp.bounding_box()
        rows.append(dict(group=grp, name=name, size=[round(pb.size.X, 1), round(pb.size.Y, 1), round(pb.size.Z, 1)],
                         min=[round(pb.min.X, 1), round(pb.min.Y, 1), round(pb.min.Z, 1)],
                         n_solids=len(shp.solids()), volume_cm3=round(shp.volume / 1000, 1)))
    t_r = time.time()
    IMG.mkdir(parents=True, exist_ok=True)
    meshes = tess(parts)
    head = (f"목업 b {b:.0f} × c {c:.0f}  |  리프트 {g['DL_in']}″×4 (기하 상한), 푸셔 {g['DP_in']:.0f}″  |  "
            f"붐 간격 {2 * g['yb']:.0f}, 팔 d {g['d']:.0f}  |  ∩ 꼬리 {2 * g['yb']:.0f}×{g['ch']:.0f}, 핀 {g['hf']:.0f}  |  "
            f"Vh {g['Vh']:.2f} Vv {g['Vv']:.3f}  |  전장 {g['x_tail_te'] - g['xN']:.0f} (프롭 포함 "
            f"{max(g['x_tail_te'], info['xP']) - min(g['xN'], g['xf'] - g['R']):.0f})")
    imgs = {}
    for v, t in (("iso", "등각 (앞-오른쪽-위)"), ("top", "평면도 (위에서, 기수 왼쪽)"),
                 ("side", "측면도 (오른쪽에서)"), ("front", "정면도 (앞에서)")):
        p = IMG / f"mockup_{stem}_{v}.png"
        render(meshes, v, p, f"{t}\n{head}", g)
        imgs[v] = str(p)
    c_ = g["c"]
    fil_txt = (f"뿌리 필렛 r {FIL_R_MID * c_:.0f} (끝 {FIL_R_END * c_:.0f}), LE 페어링 {FIL_E_LE * c_:.0f} 앞·{FIL_D_LE * c_:.0f} 숙임, "
               f"TE 페어링 {FIL_E_TE * c_:.0f} 뒤, 평면 필렛 끝 |y| {FIL_Y1:.0f} (합친 조각 반폭 {MERGED_Y:.0f})")
    near = [q for q in parts if q[0] in ("fuselage", "centre", "wing", "pusher")]
    tl = info["tail"]
    tail_txt = (f"∩ 꼬리 (Mugin 형): NACA0012, 핀 {tl['cfr']:.0f}→{tl['c_tip']:.0f} LE {tl['sweep_LE_deg']}°, 굽힘 R {tl['R_bend']:.0f}, "
                f"등지느러미 r {tl['r_LE_fillet']}, 포드 Ø{tl['pod_D']:.0f}·뒤꿈치 R {tl['heel_R']:.0f}  |  Vh {tl['Vh']:.3f} Vv {tl['Vv_measured']:.4f}")
    near_t = [q for q in parts if q[0] in ("tail", "booms")]
    for nm, ctr, hh, vv in (("closeup_tail", (g["xs"] - 20, g["yb"] - 40, 165), 150,
                             (("앞-오른쪽-위", -35, 22), ("뒤-오른쪽-위", -145, 25), ("뒤-안쪽-아래", 150, -15))),
                            ("closeup_tail_side", (g["xs"] - 20, g["yb"], 160), 150,
                             (("오른쪽 옆 (기수 화면 오른쪽)", -90, 0), ("뒤에서", 180, 6)))):
        p = IMG / f"{nm}.png"
        render_closeup(near_t, p, f"{nm}  |  {tail_txt}", ctr, hh, vv)
        imgs[nm] = str(p)
    for nm, ctr, vv in (("closeup_le_root", (-25, 70, 70), (("앞-오른쪽-위", -40, 22), ("앞-오른쪽-아래", -40, -18),
                                                            ("위-앞", -60, 60))),
                        ("closeup_te_root", (c_ + 15, 55, 60), (("뒤-오른쪽-위", -140, 22), ("뒤-오른쪽-아래", -140, -18),
                                                               ("오른쪽 옆", -95, 5)))):
        p = IMG / f"{nm}.png"
        render_closeup(near, p, f"{nm}  |  {fil_txt}", ctr, 170, vv)
        imgs[nm] = str(p)
    summary = dict(
        made=datetime.datetime.now().isoformat(timespec="seconds"),
        inputs=dict(b=b, c=c, source="design/shape/draw_shape.py design()"),
        step=str(step), images=imgs, nose=info["nose"], t_build_s=round(info["t_build"], 1),
        t_render_s=round(time.time() - t_r, 1),
        bbox=dict(min=[round(bb.min.X, 1), round(bb.min.Y, 1), round(bb.min.Z, 1)],
                  max=[round(bb.max.X, 1), round(bb.max.Y, 1), round(bb.max.Z, 1)],
                  size=[round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)]),
        key=dict(L_total_rule=round(g["L_total"], 1), Lf=g["Lf"], W=g["W"], H=g["H"], xN=g["xN"], xT=g["xT"],
                 xP_rule_R_P2=g["xP"], xP_mockup=round(info["xP"], 1), yb=g["yb"], d=g["d"], xf=g["xf"], xr=g["xr"], DL_in=g["DL_in"], R=round(g["R"], 1),
                 Rp=round(g["Rp"], 1), OD=g["OD"], xs=g["xs"], ch=g["ch"], cv=g["cv"], cfr=g["cfr"], hf=g["hf"],
                 zStab=g["zStab"], track=g["track"], hG=g["hG"], xg=g["xg"], xCG=g["xCG"],
                 Vh=round(g["Vh"], 3), Vv=round(g["Vv"], 4), hatches=[[round(v, 1) for v in h] for h in info["hatches"]],
                 saddle_start_x=info["saddle_x0"],
                 L_airframe_nose_to_tailTE=round(g["x_tail_te"] - g["xN"], 1), boom_tube_x=[g["xB0"], round(g["xB1"], 1)],
                 L_overall_incl_prop_disks=round(max(g["x_tail_te"], info["xP"]) - min(g["xN"], g["xf"] - g["R"]), 1),
                 pusher_checks=dict(
                     wake6deg_to_stab=round(g["zStab"] - (g["zThr"] + g["Rp"]) - (g["xs"] - info["xP"]) * ds.TAN(6.0), 1),
                     rear_disk_to_pusher_plane=round(g["xr"] - g["R"] - info["xP"], 1),
                     tip_to_ground=round(g["zThr"] - g["Rp"] - g["zG"], 1),
                     plane_behind_TE_c=round((info["xP"] - g["c"]) / g["c"], 3)),
                 front_cuts=[round(v, 1) for v in info["front_cuts"]],
                 root_fillet=dict(r_mid=round(FIL_R_MID * c_, 1), r_end=round(FIL_R_END * c_, 1),
                                  le_ext=round(FIL_E_LE * c_, 1), le_droop=round(FIL_D_LE * c_, 1),
                                  te_ext=round(FIL_E_TE * c_, 1), y_end=FIL_Y1, merged_half_width=MERGED_Y,
                                  saddle_raise_max=round(info["fillet_raise"], 1), n_sections=info["n_fus_sec"]),
                 failed_checks_draw_shape=[k[0] for k in g["checks"] if not k[3]],
                 failed_checks_mockup_tail=[k[0] for k in info["tail"]["checks_mockup"] if not k[3]],
                 tail=info["tail"]),
        parts=rows,
    )
    (HERE / f"mockup_{stem}.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1, default=float),
                                              encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("step", "bbox", "nose", "t_build_s", "t_render_s")}, ensure_ascii=False))
    kk = summary["key"]
    print(f"Vh {kk['Vh']}  Vv {kk['Vv']}  전장(기수→꼬리 TE) {kk['L_airframe_nose_to_tailTE']}  "
          f"전장(프롭 디스크 포함) {kk['L_overall_incl_prop_disks']}  xP 목업 {kk['xP_mockup']} (R-P2 {kk['xP_rule_R_P2']})")
    print("front cuts", kk["front_cuts"], "hatch", kk["hatches"], "saddle x0", kk["saddle_start_x"])
    print("pusher", kk["pusher_checks"])
    for r_ in rows:
        print(f"{r_['group']:10s} {r_['name']:42s} {r_['size']}  solids={r_['n_solids']}")


if __name__ == "__main__":
    main()
