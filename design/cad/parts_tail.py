"""parts_tail.py — ∩(pi) 꼬리 출력 파트 (build123d 0.11, Fusion/MCP 안 씀) — 개정판: 100 % PLA · 나사 체결 · 단순화

    python parts_tail.py            # 만들고 검사하고 out/ 로 내보냄 + out/img/tail_small_tail_*.png
    from parts_tail import build; P = build()   # {이름: Part(dict)} — P[k]['shape'] 등

파트 (오른쪽 R 을 만들고 XZ 평면 대칭으로 왼쪽 L — 거울 대칭 쌍):
  tail_stab_C          수평꼬리 가운데 y -100..100 (LW-PLA) — 승강타 힌지 너클 2, 승강타 서보 포켓(아랫면),
                       분할면 나사 접근창 4 (아랫면, M3×10 머리)
  tail_stab_R/L        수평꼬리 바깥 y 100..306.3 (LW-PLA) — 예전 코너블록을 합침. 핀 위에 얹혀 M3×16 2개(위→핀 인서트),
                       핀 스파 소켓 Ø8 (아래), 수평 스파·힌지봉 막힌 구멍 (= 끝막이), 분할면 M3 인서트 2
  tail_elev_C/R/L      승강타 3조각 (LW-PLA) — Ø3 카본 힌지봉에 돌고, Ø3 D컷 토크봉으로 한 몸. C 에 혼 일체
  tail_fin_R/L         수직꼬리 고정면 z 62..수평꼬리 아랫면 (LW-PLA) — 방향타 너클 3, 위·아래 M3 인서트 2+2,
                       방향타 서보 포켓 (안쪽 면)
  tail_rudder_R/L      방향타 (LW-PLA) — Ø3 힌지봉, 혼 일체 (안쪽 면), 너클 자리 홈 3
  tail_joint_R/L       붐-핀 조인트 (PLA) — 붐 슬리브 + 핀 스파 보스 + 아래 용골.
                       M3×35 2개가 아래(용골)에서 슬리브·붐을 지나 핀 뿌리 인서트로 → 붐·조인트·핀 한 번에 고정
나사: M3×10 (수평꼬리 분할 4), M3×16 (수평꼬리→핀 4), M3×35 (조인트→붐→핀 4). 접착 없음.
카본: Ø10×8 수평 스파 580, Ø8×6 핀 스파 178 ×2, Ø3 봉 (승강타 힌지 579, 토크봉 535 D컷, 방향타 힌지 168 ×2).
좌표: x 코 끝 0 → 뒤 +, y 오른쪽 +, z 위 +, mm.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

from build123d import Box, Face, Plane, Pos, Solid, Vector, Wire

CAD_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(CAD_DIR))
import cadlib as C  # noqa: E402
import geom  # noqa: E402

PRINT_LIM = 240.0  # 출력 한계 (축 정렬, 대각 배치 안 씀)
GAP = 0.5          # 힌지 틈
TE_T = 0.6         # 출력용 뒷전 두께
ROD = 3.0          # Ø3 카본봉 (힌지 · 토크봉)
WIRE_D = 4.0       # 서보 선 통로
X_WIRE = 1306.0    # 선 통로 x (스파 뒤, 힌지 앞)
X_SEG_SCR = (1252.0, 1292.0)   # 수평꼬리 분할면 M3 / 핀 위 M3 x
X_FIN_BOLT = (1240.0, 1290.0)  # 조인트→붐→핀 M3×35 x
Z_KEEL = 31.2      # 조인트 용골 바닥 z (M3×35: 머리 자리 34.4 → 핀 뿌리 인서트 63.3 에 6.1 물림)
LW_WALL = 0.9      # LW-PLA 2줄 벽 (질량 추정)
LW_INFILL = 0.05   # 채움 5 %
SCREWS = {"M3x10": 0, "M3x16": 0, "M3x35": 0}


# ------------------------------------------------------------------ 작은 도구
def box(x0, x1, y0, y1, z0, z1) -> Solid:
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def one(s) -> Solid:
    sol = s.solids() if hasattr(s, "solids") else [s]
    sol = sorted(sol, key=lambda q: -q.volume)
    if len(sol) > 1:
        small = [round(q.volume, 2) for q in sol[1:]]
        if max(small) > 1.0:
            print(f"  [경고] 조각 {len(sol)}개 (버린 부피 {small})", file=sys.stderr)
    return sol[0]


def cyl(p0, p1, d) -> Solid:
    p0, p1 = Vector(p0), Vector(p1)
    return Plane(origin=p0, z_dir=(p1 - p0).normalized()).location * Solid.make_cylinder(d / 2, (p1 - p0).length)


def prism(pts3, vec) -> Solid:
    return Solid.extrude(Face(Wire.make_polygon([Vector(p) for p in pts3], close=True)), Vector(vec))


def mirror_y(s):
    return s.mirror(Plane.XZ)


def mirror_hw(hw: C.HwLog) -> C.HwLog:
    m = C.HwLog()
    for it in hw.items:
        q = dict(it)
        q["pos"] = [it["pos"][0], -it["pos"][1], it["pos"][2]]
        q["dir"] = [it["dir"][0], -it["dir"][1], it["dir"][2]]
        m.items.append(q)
    return m


def naca_yt(t, xc):
    xc = min(max(xc, 0.0), 1.0)
    return 5 * t * (0.2969 * math.sqrt(xc) - 0.1260 * xc - 0.3516 * xc ** 2 + 0.2843 * xc ** 3 - 0.1036 * xc ** 4)


def d_bore(p0, axis, length, d=ROD + 0.2, flat=1.1, up=(0, 0, 1)) -> Solid:
    """D컷 봉 구멍: 원 Ø3.2 ∩ (위쪽 평면 = 중심 + flat). 봉은 한쪽을 2.5 두께로 갈아 씀 (토크 전달)"""
    c = cyl(p0, Vector(p0) + Vector(axis) * length, d)
    u = Vector(up)
    big = 50.0
    ctr = Vector(p0) + Vector(axis) * (length / 2) - u * (big / 2 - flat)
    a = Vector(axis)
    sx = abs(a.X) * (length + 2) + (1 - abs(a.X)) * big
    sy = abs(a.Y) * (length + 2) + (1 - abs(a.Y)) * big
    sz = abs(a.Z) * (length + 2) + (1 - abs(a.Z)) * big
    return one(c & (Pos(ctr.X, ctr.Y, ctr.Z) * Box(sx, sy, sz)))


def axis_dims(shape):
    bb = shape.bounding_box()
    return [round(bb.size.X, 2), round(bb.size.Y, 2), round(bb.size.Z, 2)]


def lw_fill(shape) -> float:
    """LW-PLA 2벽 + 채움 5 % 의 '솔리드 대비 질량 계수'"""
    v, a = float(shape.volume), float(shape.area)
    return round(min(1.0, (a * LW_WALL + v * LW_INFILL) / v), 3)


# ------------------------------------------------------------------ 형상 수치
class TailGeo:
    def __init__(self, g: geom.Geom):
        T, B, F = g.tail, g.boom, g.K.fin
        self.g = g
        self.yF = g.wing.yb
        assert abs(self.yF - B.y) < 1e-6
        self.afS = T.afS.lower().replace(" ", "")
        self.afF = T.afF.lower().replace(" ", "")
        self.tcS, self.tcF = T.tcS, T.tcF
        self.xs, self.ch = T.xs, T.ch
        self.zCL = T.zStabCL
        self.xTE = T.xFinTE
        self.hE = T.xs + T.ch - T.elevC
        self.hR = T.xFinTE - T.rudC
        self.xSp = T.xStabRod
        self.dS, self.dSi = T.stabSp.D, T.stabSp.d
        self.dF, self.dFi = T.finSp.D, T.finSp.d
        self.zr = F.zr
        self.tFt = T.tFt
        self.yTip = self.yF + self.tFt / 2               # 수평꼬리 끝
        self.cut = 100.0                                 # 분할 y ±100 (print.cuts.S)
        cs = list(g.print.cuts["S"].cuts)
        if cs and abs(abs(cs[0]) - self.cut) > 1e-6:
            self.cut = abs(cs[-1])
        self.ySpS = self.yF - 10.0                       # 수평 스파 끝 (핀 스파와 비켜감)
        self.ySpanE = self.yF - 31.0                     # 승강타 끝 y (269)
        self.kW = 10.0                                   # 가운데 너클 폭 (y cut-10..cut)
        self.zB, self.rBoom = B.z, B.OD / 2
        self.rb, self.Ro, self.cap = F.rb, F.Ro, F.cap
        self.xS1 = B.x1                                  # 붐 끝 x
        self.bossOD = F.bossOD
        self.sockF = F.sockF
        self.svE = g.K.servo.ele
        self.svR = g.K.servo.rud
        self.dE, self.dR = self.svE.delta, self.svR.delta
        self.xRodE = self.hE + 7.0                       # 승강타 토크봉 x
        self.rcE = self.stab_half_t(self.hE)             # 승강타 앞전 반지름 (힌지 축 둘레)
        self.rcR = max(self.fin_half_t(self.hR, z) for z in (62, 120, 230))
        self.zRud0 = self.zB + self.Ro + 0.9             # 방향타 아래 z (슬리브 위 0.9)
        self.zStabLo_hR = self.zCL - self.stab_half_t(self.hR)
        self.zRud1 = self.zStabLo_hR - 0.9               # 방향타 위 z
        self.kBandsR = [(self.zr, 72.0), (143.0, 153.0), (221.0, 260.0)]   # 핀 너클 z 띠
        self.zFinSpTop = 240.0                           # 핀 스파 꼭대기 (수평꼬리 안 소켓)
        self.xJ0 = self.fin_le(self.zr) - 2.0            # 조인트 앞끝

    def fin_le(self, z):
        return self.g.fin_le(z)

    def fin_chord(self, z):
        return self.xTE - self.fin_le(z)

    def fin_half_t(self, x, z):
        c = self.fin_chord(z)
        return naca_yt(self.tcF, (x - self.fin_le(z)) / c) * c

    def stab_half_t(self, x):
        return naca_yt(self.tcS, (x - self.xs) / self.ch) * self.ch


# ------------------------------------------------------------------ 기본 외형
def fin_body(tg: TailGeo, z0, z1, n=4) -> Solid:
    zs = [z0 + (z1 - z0) * i / (n - 1) for i in range(n)]
    secs = [C.airfoil_section(tg.afF, tg.fin_chord(z), 0, (tg.fin_le(z), tg.yF, z), 0.0, False, te_thick=TE_T, plane="XY")
            for z in zs]
    return C.loft_sections(secs, ruled=True)


def stab_body(tg: TailGeo, y0, y1) -> Solid:
    f = C.airfoil_section(tg.afS, tg.ch, 0, (tg.xs, y0, tg.zCL), 0.0, False, te_thick=TE_T, plane="XZ")
    s = Solid.extrude(f, Vector(0, y1 - y0, 0))
    return s if s.volume > 0 else Solid.extrude(f, Vector(0, y0 - y1, 0))


def hinge_zone_y(tg: TailGeo, r, y0, y1):
    """승강타 쪽 영역 (축 y, 힌지 x hE, z zCL): x ≥ hE  ∪  반지름 r 원통"""
    return box(tg.hE, 1600, y0, y1, tg.zCL - 30, tg.zCL + 30).fuse(cyl((tg.hE, y0, tg.zCL), (tg.hE, y1, tg.zCL), 2 * r))


def hinge_zone_z(tg: TailGeo, r, z0, z1):
    """방향타 쪽 영역 (축 z, 힌지 x hR, y yF)"""
    return box(tg.hR, 1600, tg.yF - 30, tg.yF + 30, z0, z1).fuse(cyl((tg.hR, tg.yF, z0), (tg.hR, tg.yF, z1), 2 * r))


def knuckle_zone_y(tg: TailGeo, y0, y1):
    r = tg.rcE
    return box(tg.hE - r - GAP - 2, tg.hE, y0, y1, tg.zCL - 30, tg.zCL + 30).fuse(
        cyl((tg.hE, y0, tg.zCL), (tg.hE, y1, tg.zCL), 2 * r))


def knuckle_zone_z(tg: TailGeo, z0, z1):
    r = tg.rcR
    return box(tg.hR - r - GAP - 2, tg.hR, tg.yF - 30, tg.yF + 30, z0, z1).fuse(
        cyl((tg.hR, tg.yF, z0), (tg.hR, tg.yF, z1), 2 * r))


def horn_xz(x_h, z_surf, h, y0, t=2.5, down=True):
    """승강타 혼 (xz 평면 윤곽, y 두께 t): x_h = 힌지, z_surf = 아랫면, 가운데 구멍이 아랫면에서 h 아래"""
    s = -1 if down else 1
    arc = [(3.5 * math.cos(math.pi * i / 12), h + 3 + 3.5 * math.sin(math.pi * i / 12)) for i in range(13)]
    poly = [(2.0, -4.0), (22.0, -4.0), (22.0, 1.5)] + arc + [(-3.5, h - 3), (-1.0, h - 7), (2.0, 0.0)]
    pts = [(x_h + u, y0, z_surf + s * v) for u, v in poly]
    hn = prism(pts, (0, t, 0))
    for dz in (-3.0, 0.0, 3.0):
        hn = hn - cyl((x_h, y0 - 1, z_surf + s * (h + dz)), (x_h, y0 + t + 1, z_surf + s * (h + dz)), 1.6)
    return one(hn)


# ------------------------------------------------------------------ 수평꼬리 + 승강타
def make_stab_and_elev(tg: TailGeo):
    yT, cut, yE = tg.yTip, tg.cut, tg.ySpanE
    body = stab_body(tg, -yT, yT)
    # 고정면 = 몸 − (승강타 영역 + 틈), 끝(|y| > yE+GAP) 은 전체 시위 남김
    fixed = body - hinge_zone_y(tg, tg.rcE + GAP, -(yE + GAP), yE + GAP)
    # 가운데 너클 (C 조각, y ±(cut-kW .. cut))
    for s in (1, -1):
        y0, y1 = sorted((s * (cut - tg.kW), s * cut))
        fixed = fixed.fuse(body & knuckle_zone_y(tg, y0, y1))
    fixed = one(fixed.clean())
    hw = {k: C.HwLog() for k in ("C", "R", "L")}

    def seg_of(y):
        return "C" if abs(y) < cut else ("R" if y > 0 else "L")

    # 스파 Ø10 (막힌 끝 ±ySpS), 힌지봉 Ø3 (막힌 끝 ±(yE+20.5)), 선 통로 Ø4
    fixed = fixed - C.bore((tg.xSp, -tg.ySpS, tg.zCL), (0, 1, 0), 2 * tg.ySpS, tg.dS)
    yHr = yE + 20.5
    fixed = fixed - C.bore((tg.hE, -yHr, tg.zCL), (0, 1, 0), 2 * yHr, ROD)
    fixed = fixed - C.bore((X_WIRE, -tg.yF, tg.zCL), (0, 1, 0), 2 * tg.yF, WIRE_D, clearance=0)
    for k in hw:
        hw[k].add("bore", (tg.xSp, 0, tg.zCL), (0, 1, 0), label=f"Ø{tg.dS} 수평 스파 (|y|≤{tg.ySpS:g}, 바깥 조각은 막힘)",
                  d=tg.dS + C.BORE_CLR)
        hw[k].add("bore", (tg.hE, 0, tg.zCL), (0, 1, 0), label=f"Ø{ROD:g} 승강타 힌지봉 (|y|≤{yHr:g})", d=ROD + C.BORE_CLR)
    # 분할면 나사: C 끝 리브 4 mm 를 지나 바깥 조각 인서트로 (M3×10), 머리는 C 아랫면 접근창 안
    for s in (1, -1):
        for x in X_SEG_SCR:
            win = box(x - 4.5, x + 4.5, s * (cut - 20), s * (cut - 4), tg.zCL - 20, tg.zCL + 3.2)
            fixed = fixed - win
            fixed = fixed - C.clearance_hole((x, s * (cut - 4), tg.zCL), (0, s, 0), length=4.0, counterbore=False,
                                             log=hw["C"], label="M3×10 분할면 (머리 = 아랫면 접근창)")
            if s > 0:
                fixed = fixed - C.insert_hole((x, s * cut, tg.zCL), (0, s, 0), log=hw["R"], label="M3 insert 분할면")
            SCREWS["M3x10"] += 1
    # 핀 위 나사: 바깥 조각 윗면 카운터보어 → 핀 꼭대기 인서트 (M3×16)  — 바깥 L 은 R 의 거울이라 R 쪽만 깎음
    for s in (1,):
        for x in X_SEG_SCR:
            zt = tg.zCL + tg.stab_half_t(x)
            zl = tg.zCL - tg.stab_half_t(x)
            fixed = fixed - C.clearance_hole((x, s * tg.yF, zt), (0, 0, -1), length=zt - zl, log=hw["R" if s > 0 else "L"],
                                             label="M3×16 수평꼬리→핀 (윗면 카운터보어)")
            SCREWS["M3x16"] += 2
        # 핀 스파 소켓 Ø8 (아래 → z 240)
        zl = tg.zCL - tg.stab_half_t(tg.xSp)
        fixed = fixed - C.bore((tg.xSp, s * tg.yF, zl - 1), (0, 0, 1), tg.zFinSpTop - zl + 1, tg.dF,
                               log=hw["R" if s > 0 else "L"], label=f"Ø{tg.dF} 핀 스파 소켓 (z {tg.zFinSpTop:g} 까지)")
        # 선 통로: 바깥 조각 y=yF 에서 아래로 (핀으로)
        fixed = fixed - C.bore((X_WIRE, s * tg.yF, tg.zCL + 1), (0, 0, -1), 20, WIRE_D + 0.6, clearance=0)  # 같은 지름 T 교차 회피
    # 승강타 서보 포켓 (C 아랫면, 스파 뒤): x 1282.4..1316.4, y ±10.5, 위 z 240.3, 팔 홈 → 힌지
    sv = tg.svR                                      # 승강타도 방향타와 같은 슬림 서보 (두께 8) — 서보 1종
    px1 = tg.hE - tg.rcE - GAP - 1.2
    px0 = px1 - 34.0
    zp = min(tg.zCL + tg.stab_half_t(px1), tg.zCL + tg.stab_half_t(px0)) - 1.4
    fixed = fixed - box(px0, px1, -sv.pocketS / 2, sv.pocketS / 2, tg.zCL - 20, zp)
    zlo = tg.zCL - tg.stab_half_t(px1)
    fixed = fixed - box(px1 - 1, tg.hE, 2.0, 2.0 + sv.slotW + 2, tg.zCL - 20, zlo + 3)
    hw["C"].add("pocket", ((px0 + px1) / 2, 0, zp), (0, 0, 1), label="승강타 서보 포켓 (아랫면)", size=[34, sv.pocketS, zp - zlo],
                servo=sv.sp.n)
    fixed = one(fixed)
    segs = {"C": one(fixed & box(1100, 1500, -cut, cut, 0, 400)),
            "R": one(fixed & box(1100, 1500, cut, yT + 5, 0, 400))}
    # 인서트 벽 검사
    chk = [C.insert_wall_ok(segs["R"], (x, cut, tg.zCL), (0, 1, 0)) for x in X_SEG_SCR]
    # ---- 승강타
    e = body & hinge_zone_y(tg, tg.rcE, -yE, yE)
    e = one(e)
    e = e - C.bore((tg.hE, -yE - 1, tg.zCL), (0, 1, 0), 2 * yE + 2, ROD)
    yR = yE - 1.0
    e = e - d_bore((tg.xRodE, -yR, tg.zCL), (0, 1, 0), 2 * yR)
    e = one(e)
    yC = cut - tg.kW - GAP
    elev = {"C": one(e & box(1200, 1500, -yC, yC, 0, 400)),
            "R": one(e & box(1200, 1500, cut + GAP, yE + 1, 0, 400))}
    # 혼 일체 (C 아랫면, y 6.75..9.25)
    zs = tg.zCL - tg.stab_half_t(tg.hE)
    elev["C"] = one(elev["C"].fuse(horn_xz(tg.hE, zs, tg.svE.hHorn, 6.75, t=2.5)).clean())
    elev["C"] = one(elev["C"] - d_bore((tg.xRodE, -yR, tg.zCL), (0, 1, 0), 2 * yR)
                    - C.bore((tg.hE, -yE - 1, tg.zCL), (0, 1, 0), 2 * yE + 2, ROD))
    ehw = {k: C.HwLog() for k in ("C", "R")}
    for k in ehw:
        ehw[k].add("bore", (tg.hE, 0, tg.zCL), (0, 1, 0), label=f"Ø{ROD:g} 힌지봉 (돎)", d=ROD + C.BORE_CLR)
        ehw[k].add("bore", (tg.xRodE, 0, tg.zCL), (0, 1, 0), label=f"Ø{ROD:g} D컷 토크봉 (평면 2.5)", d=ROD + C.BORE_CLR)
    info = {"cut": cut, "elev_y": {"C": cut - tg.kW - GAP, "R": [cut + GAP, yE]}, "insert_wall_ok": chk,
            "servo_pocket_x": [round(px0, 2), round(px1, 2)], "servo_pocket_ztop": round(zp, 2), "hinge_rod_y": yHr}
    return segs, hw, elev, ehw, info


# ------------------------------------------------------------------ 수직꼬리 + 방향타 + 조인트
def joint_env(tg: TailGeo):
    x0, x1 = tg.xJ0, tg.xS1 + tg.cap
    return cyl((x0 - 1, tg.yF, tg.zB), (x1 + 1, tg.yF, tg.zB), 2 * (tg.Ro + 0.2))


def make_fin_R(tg: TailGeo, stab_full: Solid):
    hw = C.HwLog()
    yF = tg.yF
    body = fin_body(tg, tg.zr, tg.zCL)
    body = one(body - stab_full)                                           # 위 = 수평꼬리 아랫면에 맞춤
    f = body - hinge_zone_z(tg, tg.rcR + GAP, 0, 300)
    for (z0, z1) in tg.kBandsR:
        f = f.fuse(body & knuckle_zone_z(tg, z0, z1))
    f = one(f.clean())
    f = one(f - joint_env(tg))
    # 핀 스파 Ø8 관통 + 조인트 보스 구멍 (Ø bossOD+0.4, z 62..62+sockF+0.5)
    f = f - C.bore((tg.xSp, yF, tg.zr), (0, 0, 1), 300, tg.dF, log=hw, label=f"Ø{tg.dF} 핀 스파 (관통)")
    f = f - C.bore((tg.xSp, yF, tg.zr), (0, 0, 1), tg.sockF + 0.5, tg.bossOD + 0.4, clearance=0, log=hw, label="조인트 보스 구멍")
    # 방향타 힌지봉 Ø3 (아래 슬리브 ~ 위 수평꼬리 사이 관통)
    f = f - C.bore((tg.hR, yF, 300), (0, 0, -1), 300 - tg.zB, ROD, log=hw, label=f"Ø{ROD:g} 방향타 힌지봉")
    # 선 통로
    f = f - C.bore((X_WIRE, yF, 300), (0, 0, -1), 300 - tg.zr + 1, WIRE_D, clearance=0)
    # 뿌리 인서트 (아래에서 M3×35) + 꼭대기 인서트 (위에서 M3×16, 끝 Ø3 연장 3)
    ok = []
    zRoot = tg.zB + tg.Ro + 0.2                                            # 핀 아랫면 (슬리브 위에 얹힘)
    for x in X_FIN_BOLT:
        f = f - C.insert_hole((x, yF, zRoot), (0, 0, 1), log=hw, label="M3 insert 뿌리 (조인트 M3×35)")
        ok.append(C.insert_wall_ok(body, (x, yF, zRoot), (0, 0, 1)))
    for x in X_SEG_SCR:
        zt = tg.zCL - tg.stab_half_t(x)
        f = f - C.insert_hole((x, yF, zt), (0, 0, -1), log=hw, label="M3 insert 꼭대기 (수평꼬리 M3×16)")
        f = f - cyl((x, yF, zt - C.INSERT_DEPTH + 0.1), (x, yF, zt - C.INSERT_DEPTH - 3), 3.0)
        ok.append(C.insert_wall_ok(body, (x, yF, zt), (0, 0, -1)))
    # 방향타 서보 포켓 (안쪽 면 -y, 스파 앞)
    sv = tg.svR
    px1 = tg.xSp - (tg.dF + C.BORE_CLR) / 2 - 1.9
    px0 = px1 - 34.0
    zc = tg.g.K.fin.zSv
    yin = yF - tg.fin_half_t((px0 + px1) / 2, zc)
    yfl = min(yin + sv.depth, yF + tg.fin_half_t(px0, zc) - 1.2)
    f = f - box(px0, px1, yF - 20, yfl, zc - sv.pocketS / 2, zc + sv.pocketS / 2)
    # 선 홈: 포켓 → 선 통로 (안쪽 면 깊이 2, 폭 4)
    f = f - box(px1 - 1, X_WIRE, yF - 20, yF - tg.fin_half_t(tg.xSp, zc) + 2.0, zc + sv.pocketS / 2 - 4, zc + sv.pocketS / 2)
    hw.add("pocket", ((px0 + px1) / 2, yin, zc), (0, 1, 0), label="방향타 서보 포켓 (안쪽 면)",
           size=[34, sv.pocketS, round(yfl - yin, 2)], servo=sv.sp.n)
    return one(f), hw, ok


def make_rudder_R(tg: TailGeo):
    yF = tg.yF
    body = fin_body(tg, tg.zRud0 - 1, tg.zRud1 + 1)
    r = one(body & hinge_zone_z(tg, tg.rcR, tg.zRud0, tg.zRud1))
    for (z0, z1) in tg.kBandsR:                                             # 너클 자리 홈
        r = r - box(tg.hR - 10, tg.hR + tg.rcR + GAP + 0.6, yF - 20, yF + 20, z0 - GAP, z1 + GAP)
    r = one(r)
    r = one(r - C.bore((tg.hR, yF, tg.zRud1 + 1), (0, 0, -1), tg.zRud1 - tg.zRud0 + 2, ROD))
    # 혼 일체 (안쪽 면 -y, z = 서보 높이): xy 윤곽 → z 두께 2.5 + 아래 45° 받침
    h = tg.svR.hHorn
    zH = tg.g.K.fin.zSv
    ys = yF - tg.fin_half_t(tg.hR, zH)
    arc = [(3.5 * math.cos(math.pi * i / 12), h + 3 + 3.5 * math.sin(math.pi * i / 12)) for i in range(13)]
    poly = [(2.0, -3.0), (22.0, -3.0), (22.0, 1.5)] + arc + [(-3.5, h - 3), (-1.0, h - 7), (2.0, 0.0)]
    hn = prism([(tg.hR + u, ys - v, zH - 1.25) for u, v in poly], (0, 0, 2.5))
    L = h - 5.0
    gus = prism([(tg.hR + 4, ys + 1, zH - 1.25), (tg.hR + 4, ys - L, zH - 1.25), (tg.hR + 4, ys + 1, zH - 1.25 - L - 1)],
                (16, 0, 0))
    hn = hn.fuse(gus)
    for dy in (-3.0, 0.0, 3.0):
        hn = hn - cyl((tg.hR, ys - h - dy, zH - 5), (tg.hR, ys - h - dy, zH + 5), 1.6)
    r = one(r.fuse(one(hn)).clean())
    hw = C.HwLog()
    hw.add("bore", (tg.hR, yF, tg.zRud0), (0, 0, 1), label=f"Ø{ROD:g} 방향타 힌지봉 (돎)", d=ROD + C.BORE_CLR)
    hw.add("hole", (tg.hR, ys - h, zH), (0, 0, 1), label="혼 구멍 Ø1.6 ×3 (푸시로드 Ø1.5 Z벤드)", d=1.6)
    return r, hw


def make_joint_R(tg: TailGeo):
    """붐-핀 조인트 (PLA): 슬리브 + 핀 스파 보스 + 바닥 용골 (평평, 출력 바닥면)"""
    hw = C.HwLog()
    yF, zB = tg.yF, tg.zB
    x0, x1 = tg.xJ0, tg.xS1 + tg.cap
    sl = cyl((x0, yF, zB), (x1, yF, zB), 2 * tg.Ro)
    boss = cyl((tg.xSp, yF, tg.zr - 1), (tg.xSp, yF, tg.zr + tg.sockF), tg.bossOD)
    keel = box(x0 + 3, x1 - 3, yF - 5, yF + 5, Z_KEEL, zB)
    j = one(sl.fuse(boss, keel).clean())
    j = one(j - box(x0 - 5, x1 + 5, yF - 30, yF + 30, 0, Z_KEEL))
    jb = C.bore((x0, yF, zB), (1, 0, 0), tg.xS1 - x0, 2 * tg.rBoom, teardrop_up=(0, 0, 1), log=hw,
                label=f"Ø{2 * tg.rBoom:g} 붐 (끝막이 {tg.cap})")
    jb = jb - box(x0 - 5, x1 + 5, yF - 30, yF + 30, zB + tg.rb + 1.0, 200)
    j = one(j - jb)
    j = one(j - C.bore((tg.xSp, yF, tg.zr + tg.sockF), (0, 0, -1), tg.sockF, tg.dF, log=hw,
                        label=f"Ø{tg.dF} 핀 스파 소켓 {tg.sockF}"))
    j = one(j - C.bore((X_WIRE, yF, tg.zr), (0, 0, -1), tg.zr - zB, WIRE_D, clearance=0))
    for x in X_FIN_BOLT:
        j = one(j - C.clearance_hole((x, yF, Z_KEEL), (0, 0, 1), length=zB + tg.Ro + 1 - Z_KEEL, log=hw,
                                     label="M3×35 조인트→붐→핀 (아래 카운터보어)"))
        SCREWS["M3x35"] += 2          # R + L(거울)
    return j, hw


# ------------------------------------------------------------------ 조립
def build(g: geom.Geom | None = None) -> dict:
    for k in SCREWS:
        SCREWS[k] = 0
    g = g or geom.load()
    tg = TailGeo(g)
    P: dict = {}
    segs, shw, elev, ehw, sinfo = make_stab_and_elev(tg)
    lw_note = ("LW-PLA 2줄 벽 + 채움 5 % (gyroid). 인서트·나사·스파 구멍 둘레 10 mm 는 슬라이서 보강(100 %) — "
               "단일 벽 vase 는 인서트를 못 받으므로 안 씀")
    P["tail_stab_C"] = dict(shape=segs["C"], hw=shw["C"], material="LW", construction="solid", orientation="Y",
                            meta={"what": "수평꼬리 가운데 (y ±100) + 승강타 힌지 너클 2 + 승강타 서보 포켓",
                                  "construction": lw_note, "hinge_x": tg.hE})
    for sd in ("R", "L"):
        s = segs["R"] if sd == "R" else mirror_y(segs["R"])
        P[f"tail_stab_{sd}"] = dict(shape=s, hw=shw["R"] if sd == "R" else mirror_hw(shw["R"]), material="LW", construction="solid", orientation="Y",
                                    meta={"what": f"수평꼬리 바깥 {sd} (y {tg.cut:g}..{tg.yTip:.1f}, 예전 코너블록 합침) — 핀 위에 M3×16 2",
                                          "construction": lw_note, "mirror_of": "tail_stab_R" if sd == "L" else None})
    P["tail_elev_C"] = dict(shape=elev["C"], hw=ehw["C"], material="LW", construction="solid", orientation="Y",
                            meta={"what": "승강타 가운데 + 혼 일체 (아랫면)", "hinge_x": tg.hE, "deflect": f"±{tg.dE + 5}°",
                                  "construction": lw_note + " / 혼 부분은 100 %"})
    for sd in ("R", "L"):
        s = elev["R"] if sd == "R" else mirror_y(elev["R"])
        P[f"tail_elev_{sd}"] = dict(shape=s, hw=ehw["R"] if sd == "R" else mirror_hw(ehw["R"]), material="LW",
                                    construction="solid", orientation="Y",
                                    meta={"what": f"승강타 바깥 {sd}", "hinge_x": tg.hE, "construction": lw_note})
    stab_full = stab_body(tg, tg.yF - 40, tg.yF + 40)
    fin, fhw, fok = make_fin_R(tg, stab_full)
    rud, rhw = make_rudder_R(tg)
    jnt, jhw = make_joint_R(tg)
    for sd in ("R", "L"):
        m = (lambda s: s) if sd == "R" else mirror_y
        mh = (lambda h: h) if sd == "R" else mirror_hw
        P[f"tail_fin_{sd}"] = dict(shape=m(fin), hw=mh(fhw), material="LW", construction="solid", orientation="Z",
                                   meta={"what": f"수직꼬리 고정면 {sd} (위 = 수평꼬리 아랫면, 방향타 너클 3)", "hinge_x": tg.hR,
                                         "construction": lw_note})
        P[f"tail_rudder_{sd}"] = dict(shape=m(rud), hw=mh(rhw), material="LW", construction="solid", orientation="Z",
                                      meta={"what": f"방향타 {sd} z {tg.zRud0:.1f}..{tg.zRud1:.1f} + 혼 일체 (안쪽 면)",
                                            "deflect": f"±{tg.dR + 5}°", "construction": lw_note + " / 혼 아래 45° 받침"})
        P[f"tail_joint_{sd}"] = dict(shape=m(jnt), hw=mh(jhw), material="PLA", construction="solid", fill=0.7,
                                     orientation="Z",
                                     meta={"what": f"붐-핀 조인트 {sd}: 슬리브 + 핀 스파 보스 + 용골",
                                           "construction": "PLA 벽 4 + 채움 40 % (붐 축 수평, 용골 바닥이 베드)"})
    for k, v in P.items():
        if v["material"] == "LW":
            v["fill"] = lw_fill(v["shape"])
    yF = tg.yF
    refs = {
        "tail_ref_stab_spar": (C.ref_tube((tg.xSp, -tg.ySpS, tg.zCL), (tg.xSp, tg.ySpS, tg.zCL), tg.dS, tg.dSi),
                               f"카본 튜브 Ø{tg.dS}×{tg.dSi} × {2 * tg.ySpS:g} (수평꼬리 스파)"),
        "tail_ref_elev_hinge": (C.ref_tube((tg.hE, -sinfo["hinge_rod_y"] + 0.5, tg.zCL), (tg.hE, sinfo["hinge_rod_y"] - 0.5, tg.zCL), ROD),
                                f"카본봉 Ø{ROD:g} × {2 * sinfo['hinge_rod_y'] - 1:g} (승강타 힌지봉)"),
        "tail_ref_elev_torque": (d_bore((tg.xRodE, -(tg.ySpanE - 1.5), tg.zCL), (0, 1, 0), 2 * (tg.ySpanE - 1.5), d=ROD, flat=1.0),
                                 f"카본봉 Ø{ROD:g} × {2 * (tg.ySpanE - 1.5):g} (승강타 토크봉, 한쪽 평면 2.5 로 갈아 D컷)"),
    }
    zRb, zRt = tg.zB + tg.Ro + 0.1, tg.zStabLo_hR - 0.2
    for sd, s in (("R", 1), ("L", -1)):
        refs[f"tail_ref_fin_spar_{sd}"] = (C.ref_tube((tg.xSp, s * yF, tg.zr), (tg.xSp, s * yF, tg.zFinSpTop - 0.5), tg.dF, tg.dFi),
                                           f"카본 튜브 Ø{tg.dF}×{tg.dFi} × {tg.zFinSpTop - 0.5 - tg.zr:.0f} (핀 스파)")
        refs[f"tail_ref_rud_hinge_{sd}"] = (C.ref_tube((tg.hR, s * yF, zRb), (tg.hR, s * yF, zRt), ROD),
                                            f"카본봉 Ø{ROD:g} × {zRt - zRb:.0f} (방향타 힌지봉)")
        refs[f"tail_ref_boom_end_{sd}"] = (C.ref_tube((1200, s * yF, tg.zB), (tg.xS1, s * yF, tg.zB), 2 * tg.rBoom, g.boom.ID),
                                           "붐 끝 x 1200..1370 (조립 확인용 일부)")
    P["_refs"] = refs
    P["_info"] = {"stab": sinfo, "fin_insert_wall_ok": fok, "tg": tg, "screws": dict(SCREWS)}
    return P


# ------------------------------------------------------------------ 검사 · 그림
def check(name, shape) -> dict:
    from OCP.BRep import BRep_Tool
    sol = shape.solids() if hasattr(shape, "solids") else [shape]
    closed = all(BRep_Tool.IsClosed_s(sh.wrapped) for so in sol for sh in so.shells())
    d = axis_dims(shape)
    return {"name": name, "valid": bool(shape.is_valid), "n_solids": len(sol), "closed": closed,
            "fits240": all(v <= PRINT_LIM for v in d), "dims": d, "vol_cm3": round(shape.volume / 1000, 2)}


def render(P: dict, out_dir: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    plt.rcParams["font.family"] = ["Malgun Gothic", "DejaVu Sans"]
    out_dir.mkdir(parents=True, exist_ok=True)
    col = {"stab": "#9ec5e8", "elev": "#f2a65a", "fin": "#a3d9a5", "rudder": "#f28e8e", "joint": "#777777"}
    light = np.array([0.4, -0.5, 0.8]); light /= np.linalg.norm(light)
    mesh = []
    for k, v in P.items():
        if k.startswith("_"):
            continue
        vs, ts = v["shape"].tessellate(0.3, 0.3)
        c = next(cc for kk, cc in col.items() if f"_{kk}_" in k + "_")
        V = np.array([(p.X, p.Y, p.Z) for p in vs]); T = np.array(ts)
        mesh.append((k, V[T], c))
    ref = []
    for k, (s, _) in P["_refs"].items():
        vs, ts = s.tessellate(0.5, 0.5)
        V = np.array([(p.X, p.Y, p.Z) for p in vs]); ref.append(V[np.array(ts)])

    def shade(tri, c):
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        nn = np.linalg.norm(n, axis=1, keepdims=True); n = n / np.where(nn == 0, 1, nn)
        sh = 0.35 + 0.65 * np.abs(n @ light)
        return np.clip(sh[:, None] * np.array(matplotlib.colors.to_rgb(c))[None, :], 0, 1)

    def iso(fn, elev, azim, xl=(1190, 1390), yl=(-320, 320), zl=(25, 255), title="", only=None):
        fig = plt.figure(figsize=(12, 8), dpi=110)
        ax = fig.add_subplot(111, projection="3d")
        for k, tri, c in mesh:
            if only and not only(k):
                continue
            ax.add_collection3d(Poly3DCollection(tri, facecolors=shade(tri, c), edgecolors="none"))
        for tri in ref:
            ax.add_collection3d(Poly3DCollection(tri, facecolor="#222222", edgecolor="none", alpha=0.5))
        ax.set_xlim(*xl); ax.set_ylim(*yl); ax.set_zlim(*zl)
        ax.set_box_aspect((xl[1] - xl[0], yl[1] - yl[0], zl[1] - zl[0]))
        ax.view_init(elev=elev, azim=azim)
        ax.set_title(title)
        fig.tight_layout(); fig.savefig(out_dir / fn); plt.close(fig)

    iso("tail_small_tail_iso.png", 22, -135, title="꼬리 조립 (뒤-왼쪽 위)")
    iso("tail_small_tail_under.png", -25, -60, title="꼬리 아래 (분할 접근창 · 서보 포켓 · 용골)")
    iso("tail_small_tail_right.png", 12, -55, xl=(1200, 1390), yl=(200, 320), zl=(25, 255),
        title="오른쪽 핀 / 조인트 / 바깥 수평꼬리 / 방향타")
    # 파트 낱개 (출력 크기 확인)
    names = [k for k in P if not k.startswith("_") and not k.endswith("_L")]
    nc = 4; nr = math.ceil(len(names) / nc)
    fig = plt.figure(figsize=(4.2 * nc, 3.8 * nr), dpi=100)
    for i, k in enumerate(names):
        ax = fig.add_subplot(nr, nc, i + 1, projection="3d")
        tri = next(t for kk, t, c in mesh if kk == k)
        c = next(c for kk, t, c in mesh if kk == k)
        ax.add_collection3d(Poly3DCollection(tri, facecolors=shade(tri, c), edgecolors="none"))
        A = tri.reshape(-1, 3); lo, hi = A.min(0), A.max(0); ctr = (lo + hi) / 2; r = (hi - lo).max() / 2 * 1.05
        ax.set_xlim(ctr[0] - r, ctr[0] + r); ax.set_ylim(ctr[1] - r, ctr[1] + r); ax.set_zlim(ctr[2] - r, ctr[2] + r)
        ax.set_box_aspect((1, 1, 1)); ax.view_init(elev=-20 if "stab" in k or "elev" in k else 25, azim=-60)
        d = axis_dims(P[k]["shape"])
        ax.set_title(f"{k}\n{d[0]:.0f}×{d[1]:.0f}×{d[2]:.0f}", fontsize=9); ax.tick_params(labelsize=6)
    fig.tight_layout(); fig.savefig(out_dir / "tail_small_tail_parts.png"); plt.close(fig)


def main():
    import time
    t0 = time.time()
    g = geom.load()
    P = build(g)
    print(f"build {time.time() - t0:.1f}s")
    ok = True
    for k, v in P.items():
        if k.startswith("_"):
            continue
        r = check(k, v["shape"])
        good = r["valid"] and r["n_solids"] == 1 and r["fits240"] and r["closed"]
        ok &= good
        print(("OK  " if good else "FAIL"), r)
    # 예전 파트 정리 (코너블록 등)
    old = C._load_manifest()
    for sec in ("parts", "refs"):
        for nm in list(old.get(sec, {})):
            if nm.startswith("tail_") and nm not in P and nm not in P["_refs"]:
                C.remove_from_manifest(nm)
                for f in (C.STL_DIR / f"{nm}.stl", C.STEP_DIR / f"{nm}.step", C.REF_DIR / f"{nm}.step"):
                    if f.exists():
                        f.unlink()
                print("  제거:", nm)
    for k, v in P.items():
        if k.startswith("_"):
            continue
        meta = dict(v["meta"], module="parts_tail.py", qty=1)
        e = C.export_part(v["shape"], k, v["material"], orientation=v.get("orientation", "Z"), rz=0.0,
                          construction=v["construction"], fill=v.get("fill"), hw=v["hw"], meta=meta,
                          bed=PRINT_LIM, margin=0.0)
        print(f"  {k:18s} {e['material']:4s} print {e['bbox_print']} {e['est_mass_g']} g  hw {e['hardware']}")
        ok &= e["fits_bed"]
    for k, (s, what) in P["_refs"].items():
        C.export_ref(s, k, what, meta={"module": "parts_tail.py"})
    render(P, C.OUT_DIR / "img")
    print("info:", {k: v for k, v in P["_info"].items() if k != "tg"})
    print("결과:", "통과" if ok else "실패", f"({time.time() - t0:.1f}s)")
    return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
