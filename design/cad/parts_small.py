"""parts_small.py — 소품 (rev3.4 → rev3.8, build123d 0.11): 붐 다리 착륙장치 (안장 엘보 · 발) · 노출 조종 혼 6개 · 붐 드릴 지그

rev3.4 (2026-10-08, REQUIREMENTS "착륙장치: 붐 다리", DECISIONS 2026-10-08) — 동체 아래 PLA 아치 (gear_arch_* · gear_leg_*) 를 없애고 붐 다리로:
  · 엘보 4곳 (앞 x 27 · 뒤 x 945 @ b 2050, 양쪽 붐) = 두 반쪽 안장 클램프 gear_elbow_{front,rear}_{low,cap}_{R,L}
    (위 반쪽 윗면 카운터보어 → 아래 반쪽 인서트 M3×12 × 4 (rev3.4b: 아치 + 날개판 cap), rev3.5: 아래 반쪽 패드 면에서 강철 M3×12 나사 핀 2개 (±45°) → 붐 벽 Ø3.5 구멍 legF/legR_o·_i (iface_boom 드릴 지그 J-leg45 쌍)),
    아래 반쪽 밑 다리 소켓 Ø16.2 깊이 40 + 홈 조임 M3×12. 발 4 gear_foot_{front,rear}_{R,L} (Ø36 원판 + 소켓 20 + M3×12).
  · 카본 다리 관 Ø16/14 롤랩 × 4 = 참조 ref_gear_leg_* (구입품, 무게는 mass_cg 가 STEP 부피 × 1.55).
  · 치수 = iface_legs (← computeDesign F.gear.legs). 출력 프로필 'gear' (벽 4 + 자이로이드 5 %), 소켓·안장·인서트·핀 둘레 modifier 100 %.
  · 붐 앞끝 마개 node_boom_nose 는 그대로 (노드 담당). 옛 아치 코드는 git 기록 (cad-rev3.3) 에 있음.
  · rev3.6 (2026-10-09, DECISIONS 위임 결정 '다리 덮개 + 엘보·발 다듬기', SITL S7): 덮개 gear_fair_{front,rear}_{R,L} (눈물방울 t/c 0.33, 벽 1줄, 나사 없음 —
    엘보·발 꼬리의 키가 양 끝 홈에 들어가 회전 방지), 엘보 아래 반쪽 · 발 = 보스 뒤 꼬리 + 키, 클램프 몸 앞뒤 세로 모서리 모따기 / R. 치수 = iface_legs (fairing, TAIL_*, KEY_*).
  · 조종 혼 = iface_ctrl.HORN / horn_sites(g) 의 **노출 혼** (horn_ail_R/L · horn_ele_R/L · horn_rud_R/L), 기체 좌표에 놓음.
    rev3.8 (CR-T1 GV293 꼬리, 계획서 3f): 승강타 혼 1개 (y 20) → 반쪽마다 1개 horn_ele_R/L (y ±154, iface 의 옛 horn_ele 별칭은 건너뜀).
    꼬리 겉면은 iface_tail 값으로 직접 계산 (tail_half — parts_tail.TG 는 꼬리 담당이 고치는 중이라 읽지 않음). 방향타 혼은 기운 핀 (cant 15°)
    안쪽 면 법선 방향, 출력 회전 = out → +Z (x 축 ±(90 + cant)). 바뀐 서보 자리·덮개와의 x 여유·푸시로드 어긋남 점검 = horn_servo_checks.
    바닥 22 × 8, 윗면 = 겉면 + 돌출 5.0 쐐기 (리뷰 H1: 혼 길이 전체에서 돌출 ≤ 5; 승강타는 인서트 지붕 때문에 5.22 → R3),
    혼 바닥면에 M3 인서트 (막힌 6.7, 축 = 혼 앞끝 + 5). 나사 M3×8 은 조종면 반대쪽 겉면에서
    (카운터보어·나사 기록은 조종면 담당 — 여기서는 인서트만 기록, mate = 나사 id).
    링크 구멍 Ø1.6 (겉면 위 HORN.hole_h). iface 의 hole_x (6, 11) 중 6 은 인서트 구멍(Ø4.2, 챔퍼 Ø6.2, 깊이 6.7)과 겹쳐
    HORN_LINK_X (인서트 뒤) 로 옮김 → 통합 담당에 iface 변경 요청 (보고서).
    출력: 혼 바닥(주머니 바닥, 유일한 평면)을 베드, 인서트 입구가 아래. 프로필 'block', 혼 전체 modifier 100 %.
  나사: 기체 전체 M3×8 / M3×12 / M3×20 만, 모두 겉면에서 일직선 → HwLog 에 screw_len 으로 기록.

빠진 것: GPS 받침 (GPS 모델·자리 [확인 필요]).
치수 출처: geom.load() → computeDesign / partsDerive(K), iface_legs, iface_ctrl, iface_tail, iface_boom. 숫자 복사 없음.
좌표: x 코 끝 +뒤, y +오른쪽, z +위, mm.

실행:  python parts_small.py          → out/stl, out/step, out/manifest.json, out/small_report.json, out/img/small_*.png
       python parts_small.py --noimg
       python parts_small.py --tools     → 출력 도구만 (드릴 지그 · 떼는 멈춤판 · 붐 받침) → out_tools/ (stl, step, manifest.json, tools_report.json, img)
       python parts_small.py --no-tools  → 기체 소품만 (기본은 소품 뒤에 도구도 만듦)
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

CAD_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(CAD_DIR))

import geom                      # noqa: E402
import cadlib as C               # noqa: E402
import fus_common as FC          # noqa: E402
import iface_ctrl as IC          # noqa: E402
import iface_legs as ILG         # noqa: E402
import iface_wing_node as IFN    # noqa: E402
from build123d import Axis, Edge, Face, Plane, Pos, Rot, Solid, Vector, Wire  # noqa: E402

IMG_DIR = C.OUT_DIR / "img"
PRINT_LIM = C.PRINT_MAX


# ---------------------------------------------------------------- 노출 혼 (iface_ctrl.HORN)
H = IC.HORN
HORN_PROT_MAX = IC.HORN_PROTRUDE_MAX                      # 5.0 — 리뷰 H1: 혼 길이 전체에서 겉면 → 윗면 ≤ 이 값 (윗면 = 겉면 + 돌출 쐐기)
HORN_ROOF = 0.8          # 인서트 막힌 구멍 (6.7) 위 지붕 최소 (층 0.2 × 4, 혼은 100 % modifier). 나사 축 높이 ≥ 6.7 + 0.8 = 7.5
HORN_LINK_X = (12.0, 17.0)   # 링크 구멍 (혼 앞끝 → 뒤), 인서트 보스 뒤. 같은 높이 (겉면 + hole_h) 라 팔 길이는 같음: 예비 위치 (타각 조정은 서보 쪽, R4)
HORN_EDGE_CH = 1.0       # 돌출 윗변 앞·뒤 모따기 (걸림 줄임)
FIN_T = None             # 리뷰 M3 지느러미 두께 (예 2.5). None = 끔 — 승강타 혼이 부피 1000 mm³ (verify 조각 의심) 아래로 떨어지고 (760),
                         # 앞쪽 인서트 블록 (폭 8) 이 앞에서 오는 클레비스 턱·Z-벤드 다리를 어차피 막음 → 링크는 R4 결정 뒤 (보고서)
FIN_BASE = 0.3           # 지느러미 시작 = 겉면 + 이 값 (그 아래는 주머니를 채우는 넓은 바닥)
FIN_RAMP = 2.0           # 넓은 앞부분 → 지느러미 경사 길이 (x)


def box(x0, x1, y0, y1, z0, z1) -> Solid:
    return Solid.make_box(x1 - x0, y1 - y0, z1 - z0, Plane((x0, y0, z0)))


def one(shape, name="", warn=None) -> Solid:
    sols = shape.solids() if hasattr(shape, "solids") else [shape]
    if len(sols) == 1:
        return sols[0]
    sols = sorted(sols, key=lambda s: -s.volume)
    if warn is not None:
        warn.append(f"{name}: 솔리드 {len(sols)}개 → 가장 큰 것만 ({[round(s.volume, 1) for s in sols]})")
    return sols[0]


def cut_all(a, tools):
    """구멍 도구를 한 번에 빼기 (REV3 C9)"""
    tools = [t for t in tools if t is not None]
    return a.cut(*tools) if tools else a


def teardrop_roof(pos, direction, r, length, up) -> Solid:
    """수평 구멍 위쪽 45° 티어드롭 지붕 (cadlib.bore 와 같은 모양): 입구 pos 에서 direction 으로 length, 반지름 r, 출력 위 = up"""
    from build123d import Location
    pl = C._plane(pos, direction, up=up)                      # local Y = 위, 구멍은 local −Z
    k, q = r * math.sqrt(2), r / math.sqrt(2)
    roof = Face(Wire.make_polygon([Vector(-q, q, 0), Vector(0, k, 0), Vector(q, q, 0), Vector(0, 0, 0)], close=True))
    roof = Solid.extrude(roof, Vector(0, 0, -(length + 2 * C.OVERSHOOT))).moved(Location((0, 0, C.OVERSHOOT)))
    return pl.location * roof


def teardrop_screw(pos, direction, length, up) -> list:
    """clearance_hole (Ø3.5 + 카운터보어 Ø6 × 3.2) 의 티어드롭 지붕 2개"""
    return [teardrop_roof(pos, direction, C.SCREW_D / 2, length, up),
            teardrop_roof(pos, direction, C.CBORE_D / 2, C.CBORE_DEPTH, up)]


class Ctx:
    def __init__(self, g):
        self.g, self.K = g, g.K
        self.warn: list[str] = []


# ====================================================================== 1. 붐 다리 착륙장치 (rev3.4, iface_legs — REQUIREMENTS 2026-10-08)
# 엘보 = 두 반쪽 안장 클램프 (앞·뒤 같은 단면, 다리 소켓이 클램프 가운데), 발 = 원판 + 소켓. 오른쪽·왼쪽을 sd (y 부호) 로 따로 그림
# (나사 기록이 기체 좌표 그대로 맞게 — 거울 복사를 하지 않음). 치수: iface_legs (← computeDesign F.gear.legs). 숫자 복사 없음.
# 출력 (서포트 없음): 아래 반쪽 = 그린 그대로 (소켓 보스 바닥을 베드, 몸 아랫면 45° 모따기 + 원뿔), 위 반쪽 = 윗면을 베드 (홈이 위),
#   발 = 원판 바닥을 베드. 귀는 베드(또는 원판)까지 내려 매달린 면 없음.
# 나사: 위 반쪽 날개판 윗면 카운터보어 → 아래 반쪽 인서트 M3×12 × 4 (물림 6.2), 소켓 조임 M3×12 (x 방향, 귀 뒤 → 앞, 물림 6.1).
LOW_CHAMFER = 10.0        # 아래 반쪽 몸 아랫모서리 45° 모따기 (원뿔 위 평평한 바닥만 남김 — 서포트 없이 출력)
CAP_EDGE_R = 3.0          # 위 반쪽 윗면 긴 모서리 R (베드 면 모서리)
SLIT_EAR_DX = (10.0, 8.5) # 귀 x 범위 = 홈 평면 −10 … +8.5 (머리 쪽 = +x)


def _lcyl_x(r, x0, x1, y, z) -> Solid:
    return Solid.make_cylinder(r, x1 - x0, Plane(origin=(x0, y, z), z_dir=(1, 0, 0)))


def _lcyl_z(r, z0, z1, x, y) -> Solid:
    return Solid.make_cylinder(r, z1 - z0, Plane(origin=(x, y, z0)))


def _lcone_z(r0, r1, z0, z1, x, y) -> Solid:
    return Solid.make_cone(r0, r1, z1 - z0, Plane(origin=(x, y, z0)))


def _boss_revolve(R0, R1, z0, zcb, zct, rf, xl, yc) -> Solid:
    """rev3.5 엘보 소켓 보스 (반경 R0, z0 ~ zcb) + 오목 필렛 rf + 원뿔 (R0 → R1, zcb ~ zct) 를 단면 회전 하나로.
    (BRep fillet 뒤 용골 fuse 가 한 자리 (뒤 오른쪽) 에서만 무효 → 회전체로 만들면 안정)"""
    th = math.atan((R1 - R0) / (zct - zcb))
    t = rf * math.tan(th / 2)                       # 모서리 → 접점 거리
    cx, cz = R0 + rf, zcb - t                       # 필렛 중심 (재료 밖)
    p2, p4 = (R0, zcb - t), (R0 + t * math.sin(th), zcb + t * math.cos(th))
    am = (math.atan2(p2[1] - cz, p2[0] - cx) + math.atan2(p4[1] - cz, p4[0] - cx)) / 2
    p3 = (cx + rf * math.cos(am), cz + rf * math.sin(am))
    V = lambda p: Vector(xl + p[0], yc, p[1])        # noqa: E731
    pts = [(0, z0), (R0, z0), p2]
    w = Wire([Edge.make_line(V(pts[0]), V(pts[1])), Edge.make_line(V(pts[1]), V(p2)), Edge.make_three_point_arc(V(p2), V(p3), V(p4)),
              Edge.make_line(V(p4), V((R1, zct))), Edge.make_line(V((R1, zct)), V((0, zct))), Edge.make_line(V((0, zct)), V(pts[0]))])
    return Solid.revolve(Face(w), 360, Axis((xl, yc, 0), (0, 0, 1)))


def _fixed(s):
    """OCC 불리언 뒤 무효 솔리드 고침 (rev3.5 엘보 — 같은 모양인데 한 곳만 무효가 나옴)"""
    try:
        return s if s.is_valid else s.fix()
    except Exception:  # noqa: BLE001
        return s


def _fuse_all(sols):
    sols = [s for s in sols if s is not None]
    return sols[0].fuse(*sols[1:]) if len(sols) > 1 else sols[0]


def _tail_prism(xl, yc, hw0, x0, x_te, z0, z1) -> Solid:
    """rev3.6 보스 뒤 꼬리 (평면 사다리꼴: 축 뒤 x0 반폭 hw0 -> 뒷전 x_te 반폭 TAIL_TE_HW), z0 ~ z1. 보스 안쪽 (x 0 ~ x0) 도 채워 보스와 겹치게."""
    pts = [(0.0, hw0), (x0, hw0), (x_te, ILG.TAIL_TE_HW), (x_te, -ILG.TAIL_TE_HW), (x0, -hw0), (0.0, -hw0)]
    w = Wire.make_polygon([Vector(xl + a, yc + b, z0) for a, b in pts], close=True)
    return Solid.extrude(Face(w), Vector(0, 0, z1 - z0))


def _key_xz(xl, yc, z_base, down: bool) -> Solid:
    """rev3.6 덮개 키 (x-z 다각형, 두께 KEY_T). down = 엘보 (보스 밑에서 아래로, 앞 모서리 45° — 눕혀 출력 때 매달린 면 없음), 아니면 발 (위로)."""
    k0, k1 = ILG.KEY_X
    h = ILG.KEY_H
    if down:
        pts = [(k0, z_base + 0.01), (k1, z_base + 0.01), (k1, z_base - h), (k0 + h, z_base - h)]
    else:
        pts = [(k0, z_base - 0.01), (k1, z_base - 0.01), (k1, z_base + h), (k0, z_base + h)]
    w = Wire.make_polygon([Vector(xl + a, yc - ILG.KEY_T / 2, z) for a, z in pts], close=True)
    return Solid.extrude(Face(w), Vector(0, ILG.KEY_T, 0))


def _octa_prism(xa, xb, yc, hw, ch, z0, z1) -> Solid:
    """rev3.6 클램프 몸 평면 = 직사각 (xa..xb, yc +- hw) 의 네 세로 모서리를 45° ch 로 자른 팔각 기둥 (intersect 용)"""
    P = [(xa + ch, yc - hw), (xb - ch, yc - hw), (xb, yc - hw + ch), (xb, yc + hw - ch), (xb - ch, yc + hw), (xa + ch, yc + hw),
         (xa, yc + hw - ch), (xa, yc - hw + ch)]
    return Solid.extrude(Face(Wire.make_polygon([Vector(a, b, z0) for a, b in P], close=True)), Vector(0, 0, z1 - z0))


def _slit_clamp(body, hw, pid, xa, ya, sd, z_lo, z_hi, z_screw, z_ear_lo, mods, boss_r=None, ear_x0=None):
    """소켓 보스 (축 xa, ya) 의 바깥(y 부호 sd) 쪽 세로 홈 + 귀, M3×12 1개 (x 방향, 귀 뒤면 → −x, 인서트 = 홈 앞면).
    귀는 z_ear_lo (베드 또는 발 원판 윗면) 까지 내려 매달린 면이 없음. rev3.5: ear_x0 = 귀 앞끝 x (엘보는 눕혀 출력 → 베드 면 x0 까지)."""
    rb = (ILG_.legs_tube_D + C.BORE_CLR) / 2
    boss_r = ILG.BOSS_R if boss_r is None else boss_r
    e0, e1 = rb + 1.75 + 0.5, rb + 1.75 + 0.5 + 9.0          # 귀 y (축에서), 나사 축 y = rb + 1.75 + 3.5 + 0.5
    ys = ya + sd * (rb + 1.75 + 3.5 + 0.5)
    ex0 = xa - SLIT_EAR_DX[0] if ear_x0 is None else ear_x0
    ear = box(ex0, xa + SLIT_EAR_DX[1], *sorted((ya + sd * (boss_r - 2.0), ya + sd * e1)), z_ear_lo, z_screw + 7.0)
    body = one(body.fuse(ear).clean(), pid + " ear")
    body = body.cut(box(xa - ILG.SLIT_W / 2, xa + ILG.SLIT_W / 2, *sorted((ya + sd * (rb - 0.5), ya + sd * (e1 + 1.0))), z_lo - 1.0, z_hi))
    head = Vector(xa + SLIT_EAR_DX[1], ys, z_screw)
    body = body.cut(C.clearance_hole(head, (-1, 0, 0), length=SLIT_EAR_DX[1] - ILG.SLIT_W / 2 + 0.3, log=hw,
                                     label="M3x12 leg socket slit clamp (ear rear face -> insert, horizontal)",
                                     id=f"{pid}-slit", screw_len=ILG.SLIT_SCREW, head_surface="rear"))
    ins = Vector(xa - ILG.SLIT_W / 2, ys, z_screw)
    body = body.cut(C.insert_hole(ins, (-1, 0, 0), log=hw, label="M3 insert (leg socket slit clamp)"))
    mods.append(_lcyl_x(4.5, xa - ILG.SLIT_W / 2 - C.INSERT_DEPTH - 1.0, xa + SLIT_EAR_DX[1], ys, z_screw))
    return body


class _ILGVals:
    """iface_legs 값 묶음 (geom 이 있어야 정해지는 것)"""
    legs_tube_D = 16.0


ILG_ = _ILGVals()


def build_leg_elbow(g, S: dict, sd: int, tag: str, warn: list):
    """안장 엘보 한 곳 (S = iface_legs.stations 한 줄, sd = +1 오른쪽 / −1 왼쪽) → (아래 반쪽, 위 반쪽, hw_low, hw_cap, mods_low, mods_cap, info)"""
    side = "R" if sd > 0 else "L"
    yc, zc, xl = sd * S["y"], S["z_axis"], S["x"]
    xa, xb = S["x0"], S["x1"]
    rG, hw_ = S["groove_r"], ILG.CLAMP_HALF_W
    D = ILG.legs(g)
    rb = (D["tube_D"] + C.BORE_CLR) / 2
    pid_l, pid_c = f"gear_elbow_{tag}_low_{side}", f"gear_elbow_{tag}_cap_{side}"
    hw_l, hw_c = C.HwLog(), C.HwLog()
    mods_l, mods_c = [], []
    # ---- 아래 반쪽 (rev3.5, FEA 74b6cb5 A·C): 몸 (아랫모서리 45° 모따기) + 원뿔 + 소켓 보스 R BOSS_R (필렛 CONE_FILLET)
    #      출력 = 눕혀서 (ILG.PRINT_ORIENT 'X': 클램프 앞끝 면 x0 이 베드) → 소켓 축이 층 평면 안. 보스·원뿔 −x 쪽 45° 용골이 베드까지,
    #      소켓 가로 구멍은 +x (출력 위) 쪽 평평한 티어드롭 지붕, 붐 홈은 세로 (서포트 없음).
    zl, zs = S["z_low_bot"], S["z_split_low"]
    lo = box(xa, xb, yc - hw_, yc + hw_, zl, zs)
    try:
        lo = lo.chamfer(LOW_CHAMFER, None, lo.edges().filter_by_position(Axis.Z, zl - 0.01, zl + 0.01))
    except Exception as e:  # noqa: BLE001
        warn.append(f"{pid_l}: 아랫모서리 모따기 실패 {e}")
    R0, R1 = ILG.BOSS_R, hw_ - 1.0
    bc = _boss_revolve(R0, R1, S["z_elbow_bot"], S["z_cone_bot"], S["z_cone_top"], ILG.CONE_FILLET, xl, yc)   # 보스 + 필렛 + 원뿔 한 회전체
    fillet_ok = bool(bc.is_valid)

    def _tri(r, z):   # 45° 용골 단면 (−x = 베드 쪽): 원 r 에 접하는 삼각형, 꼭짓점 x = 축 − r√2
        q, k = r / math.sqrt(2) - 1.5, r * math.sqrt(2)      # 밑변을 원 안 1.5 (거의 접하는 면 → OCC 불리언 실패 피함)
        return Wire.make_polygon([Vector(xl - q, yc + q, z), Vector(xl - k, yc, z), Vector(xl - q, yc - q, z)], close=True)
    keel = Solid.extrude(Face(_tri(R0, S["z_elbow_bot"])), Vector(0, 0, S["z_cone_bot"] - S["z_elbow_bot"] + 0.01))
    keel = keel.fuse(Solid.make_loft([_tri(R0, S["z_cone_bot"]), _tri(R1, S["z_cone_top"])]))
    bck = _fixed(one(bc.fuse(keel), pid_l, warn))
    lo = _fixed(one(lo.fuse(bck), pid_l, warn))
    # 강철 나사 핀 패드 (rev3.5 C): ±45° 축 위 패드 면 (붐 축에서 r_face) — 베드 면 x0 부터 핀 x + PIN_PAD_HALF 까지 기둥
    pads, pin_rows = [], []
    for P in S["pins"]:
        u = Vector(P["u"][0], sd * P["u"][1], P["u"][2])
        v = Vector(0, -u.Z, u.Y)
        o = Vector(xa - 1.0, yc, zc)                     # 베드 면보다 1 앞에서 시작 → 아래 intersect 가 x0 로 자름 (같은 면 불리언 피함)
        rf, ri = P["r_face"], P["r_face"] - ILG.PIN_PAD_DEPTH
        pts = [o + u * rf + v * ILG.PIN_PAD_HALF, o + u * rf - v * ILG.PIN_PAD_HALF, o + u * ri - v * ILG.PIN_PAD_HALF, o + u * ri + v * ILG.PIN_PAD_HALF]
        pads.append(Solid.extrude(Face(Wire.make_polygon(pts, close=True)), Vector(P["x"] + ILG.PIN_PAD_HALF - xa + 1.0, 0, 0)))
    for pd in pads:
        lo = _fixed(one(lo.fuse(pd), pid_l, warn))
    lo = _fixed(one(lo.intersect(box(xa, xb, yc - hw_ - 10, yc + hw_ + 10, S["z_elbow_bot"] - 1, zs + 1)), pid_l, warn))   # 원뿔 R1 · 용골 꼭짓점을 클램프 x 범위로
    # rev3.6 다듬기: 클램프 몸 앞뒤 세로 모서리 45° 모따기 (팔각 기둥과 교집합 — 보스·원뿔·용골은 반폭 21.5 < 22.5 - 4 안이라 그대로)
    try:
        lo2 = one(lo.intersect(_octa_prism(xa, xb, yc, hw_, ILG.CLAMP_CH, S["z_elbow_bot"] - 2, zs + 2)), pid_l, warn)
        if lo2.is_valid and abs(lo2.volume - lo.volume) < 0.05 * lo.volume:
            lo = _fixed(one(lo2, pid_l, warn))
        else:
            warn.append(f"{pid_l}: 세로 모서리 모따기 결과 이상 — 건너뜀")
    except Exception as e:  # noqa: BLE001
        warn.append(f"{pid_l}: 세로 모서리 모따기 실패 {e}")
    shaped = bool(D.get("fair"))
    if shaped:   # rev3.6 다듬기: 보스 뒤 꼬리 (뒷전 = 덮개 뒷전 x, 높이 = 소켓 보스) + 덮개 키 (보스 밑에서 아래로)
        Fr = S["fair"]
        tail = _tail_prism(xl, yc, ILG.TAIL_HW0, ILG.TAIL_X0, Fr["tail_te_dx"], S["z_elbow_bot"], S["z_cone_bot"])   # 보스 높이만 (원뿔 위까지 하면 +4 g/개)
        tail = tail.fuse(_key_xz(xl, yc, S["z_elbow_bot"], down=True))
        lo = _fixed(one(lo.fuse(tail).clean(), pid_l, warn))
    lo = _fixed(one(lo.cut(_lcyl_x(rG, xa - 1, xb + 1, yc, zc)), pid_l, warn))
    sock = C.bore(Vector(xl, yc, S["z_elbow_bot"]), (0, 0, 1), D["sock"], D["tube_D"], teardrop_up=(1, 0, 0), log=hw_l,
                  label=f"carbon leg Ø{D['tube_D']:g}/{D['tube_d']:g} socket (horizontal in print, flat teardrop +x)")
    sock = one(sock.intersect(box(xl - rb - 5, xl + rb + ILG.SOCK_TD_FLAT, yc - rb - 5, yc + rb + 5, S["z_elbow_bot"] - 5, S["z_sock_top"] + 5)), pid_l + " socket", [])
    lo = _fixed(one(lo.cut(sock), pid_l, warn))
    mods_l.append(one(bc.intersect(box(xa, xb, yc - hw_, yc + hw_, S["z_elbow_bot"] - 1, S["z_cone_top"] + 0.5)), pid_l, warn))  # 보스·필렛·원뿔 전체 100 % (용골은 출력 받침이라 블록 채움)
    lo = _slit_clamp(lo, hw_l, pid_l, xl, yc, sd, S["z_elbow_bot"], S["z_elbow_bot"] + 26.0, S["z_elbow_bot"] + 12.0,
                     S["z_elbow_bot"], mods_l, ear_x0=xa)
    for k, (x, y) in enumerate(S["screws"]):
        y = sd * y
        lo = lo.cut(C.insert_hole(Vector(x, y, zs), (0, 0, -1), log=hw_l, label=f"M3 insert (leg elbow clamp {k + 1}, from split face)"))
        mods_l.append(_lcyl_z(5.0, zs - C.INSERT_DEPTH - 1.0, zs, x, y))
    # 강철 M3×12 나사 핀 2개: 인서트 = 홈 면에서 눌러 넣음 (reverse), 나사 = 패드 면 카운터보어 → 인서트 관통 → 붐 벽 Ø3.5 구멍
    for j, P in enumerate(S["pins"]):
        u = Vector(P["u"][0], sd * P["u"][1], P["u"][2])
        o = Vector(P["x"], yc, zc)
        g_pt, head = o + u * P["r_groove"], o + u * P["r_face"]
        lo = lo.cut(C.insert_hole(g_pt, (u.X, u.Y, u.Z), log=None))
        hw_l.add("insert", g_pt, (u.X, u.Y, u.Z), id=f"{pid_l}-pin{j + 1}-ins",
                 label="M3 insert (steel pin, pressed from groove side — screw enters from back)",
                 d=C.INSERT_D, depth=C.INSERT_DEPTH, chamfer=C.INSERT_CHAMFER, reverse=True)
        lo = lo.cut(C.clearance_hole(head, (-u.X, -u.Y, -u.Z), length=P["clear_len"], log=hw_l, id=f"{pid_l}-pin{j + 1}",
                                     label=f"M3x{P['screw_len']} steel anti-rotation pin screw (pad face -> insert -> boom wall hole)",
                                     screw_len=P["screw_len"], head_surface="lower45", tip_r_from_boom_axis=P["r_tip"]))
        mods_l.append(Solid.make_cylinder(5.0, P["r_face"] - P["r_groove"] + 0.5, Plane(origin=g_pt - u * 0.5, z_dir=u)))
        pin_rows.append({"angle": P["angle"], "x": P["x"], "head": [round(c, 2) for c in head], "tip_r": P["r_tip"]})
    lo = one(lo, pid_l, warn)
    mods_l.append(_lcyl_x(rG + IFN.CLAMP_WALL, xa, xb, yc, zc))                 # 안장 둘레 3 mm
    # ---- 위 반쪽 (cap): 붐 위 아치 + 나사 날개판 (rev3.4b 감량) — 날개판 윗면 카운터보어 → 아래 반쪽 인서트 M3×12
    #   옛: 상자 (분할면 ~ 붐 위 + 4, 폭 45) + M3×20. 지금: 아치 (홈 r + 벽 CAP_TOP, 꽉 참) ∪ 날개판 (폭 45, 두께 CAP_FLANGE_T).
    zc0, zt, zf = S["z_split_cap"], S["z_cap_top"], S["z_flange_top"]
    r_arch = zt - zc
    cap = box(xa, xb, yc - hw_, yc + hw_, zc0, zf)
    arch = one(_lcyl_x(r_arch, xa, xb, yc, zc).cut(box(xa - 1, xb + 1, yc - r_arch - 1, yc + r_arch + 1, zc - r_arch - 1, zc0)), pid_c, warn)
    cap = one(cap.fuse(arch), pid_c, warn)
    try:
        cap = cap.fillet(CAP_EDGE_R, cap.edges().filter_by_position(Axis.Z, zf - 0.01, zf + 0.01)
                         .filter_by(lambda e: abs(e.tangent_at(0.5).X) > 0.9 and abs(e.center().Y - yc) > hw_ - 0.5))
    except Exception as e:  # noqa: BLE001
        warn.append(f"{pid_c}: 날개판 바깥 모서리 R 실패 {e}")
    try:   # rev3.6 다듬기: 앞뒤 세로 모서리 45° 모따기 (아래 반쪽과 같은 팔각 기둥, 윗면 R3 뒤에)
        cap2 = one(cap.intersect(_octa_prism(xa, xb, yc, hw_, ILG.CLAMP_CH, zc0 - 1, zt + 1)), pid_c, warn)
        cap = cap2 if (cap2.is_valid and abs(cap2.volume - cap.volume) < 0.08 * cap.volume) else cap
    except Exception as e:  # noqa: BLE001
        warn.append(f"{pid_c}: 세로 모서리 모따기 실패 {e}")
    cap = one(cap, pid_c, warn).cut(_lcyl_x(rG, xa - 1, xb + 1, yc, zc))
    seat = zf - C.CBORE_DEPTH
    for k, (x, y) in enumerate(S["screws"]):
        y = sd * y
        cap = cap.cut(C.clearance_hole(Vector(x, y, zf), (0, 0, -1), length=zf - zc0, log=hw_c,
                                       label=f"M3x{ILG.SCREW_LEN} leg elbow cap flange -> lower half insert (from top)", id=f"{pid_c}-{k + 1}",
                                       screw_len=ILG.SCREW_LEN, head_surface="upper"))
        mods_c.append(_lcyl_z(5.0, zc0, zf, x, y))
    mods_c.append(one(arch.cut(_lcyl_x(rG - 0.5, xa - 1, xb + 1, yc, zc)), pid_c, warn))   # 아치 전체 100 % (홈 위 벽 3.9)
    cap = one(cap, pid_c, warn)
    engage = round(zs - (seat - ILG.SCREW_LEN), 2)
    info = {"x": [xa, xb], "leg_x": xl, "y": yc, "screw_seat_z": seat, "screw_tip_z": round(seat - ILG.SCREW_LEN, 2),
            "insert_entry_z": zs, "engage": engage, "steel_pins": pin_rows, "boss_R": ILG.BOSS_R, "cone_fillet": ILG.CONE_FILLET if fillet_ok else 0.0,
            "print_orientation": ILG.PRINT_ORIENT, "tail_te_x": round(xl + S["fair"]["tail_te_dx"], 2) if shaped else None,
            "z_socket": [S["z_elbow_bot"], S["z_sock_top"]], "slit_screw": "M3×12 (x 방향, 귀 뒤 → 앞)"}
    if not (5.0 <= engage <= C.INSERT_DEPTH - 0.1):
        warn.append(f"{pid_c}: 인서트 물림 {engage} (5 ~ 6.6 밖)")
    return lo, cap, hw_l, hw_c, _fuse_all(mods_l), _fuse_all(mods_c), info


def build_leg_foot(g, S: dict, sd: int, tag: str, warn: list):
    side = "R" if sd > 0 else "L"
    pid = f"gear_foot_{tag}_{side}"
    D = ILG.legs(g)
    x, y, zg = S["x"], sd * S["y"], S["z_ground"]
    ft, fs = D["foot_t"], D["foot_sock"]
    rb = (D["tube_D"] + C.BORE_CLR) / 2
    hw, mods = C.HwLog(), []
    s = _lcyl_z(ILG.FOOT_D / 2, zg, zg + ft, x, y)
    try:
        s = s.fillet(ILG.FOOT_FILLET, s.edges().filter_by_position(Axis.Z, zg - 0.01, zg + 0.01))
    except Exception as e:  # noqa: BLE001
        warn.append(f"{pid}: 발 모서리 R 실패 {e}")
    s = s.fuse(_lcone_z(ILG.FOOT_D / 2 - 2.0, ILG.FOOT_BOSS_R, zg + ft - 0.01, zg + ft + ILG.FOOT_CONE, x, y))
    s = s.fuse(_lcyl_z(ILG.FOOT_BOSS_R, zg + ft + ILG.FOOT_CONE - 0.01, zg + ft + fs + 2.0, x, y))
    if D.get("fair"):   # rev3.6 다듬기: 보스 뒤 꼬리 (원판 위 ~ 보스 위끝) + 덮개 키 (위로)
        te = S["fair"]["tail_te_dx"]
        s = s.fuse(_tail_prism(x, y, ILG.TAIL_HW0_FOOT, ILG.TAIL_X0 - 2.0, te, zg + ft - 0.01, zg + ft + fs + 2.0))
        s = s.fuse(_key_xz(x, y, zg + ft + fs + 2.0, down=False))
    s = one(s, pid, warn)
    s = s.cut(C.bore(Vector(x, y, zg + ft + fs + 2.0), (0, 0, -1), fs + 2.0, D["tube_D"], log=hw, label="carbon leg socket (foot)"))
    mods.append(_lcyl_z(rb + ILG.MOD_SOCKET_WALL, zg + ft - 1.0, zg + ft + fs + 2.0, x, y))
    s = _slit_clamp(s, hw, pid, x, y, sd, zg + ft + 2.0, zg + ft + fs + 3.0, zg + ft + 13.0, zg + ft - 0.01, mods, boss_r=ILG.FOOT_BOSS_R)
    return one(s, pid, warn), hw, _fuse_all(mods)


def build_leg_fairing(g, S: dict, sd: int, tag: str, warn: list):
    """rev3.6 다리 덮개 (눈물방울 소매) 한 개 — 꽉 찬 외형 (단면 - 관 구멍 - 양 끝 키 홈). 출력 = 세워서, 벽 1줄 · 위/아래 0 · 채움 0."""
    side = "R" if sd > 0 else "L"
    pid = f"gear_fair_{tag}_{side}"
    Fr = S["fair"]
    x, y = S["x"], sd * S["y"]
    up = [(x + a, y + b) for a, b in Fr["pts"]]
    lo_ = [(x + a, y - b) for a, b in reversed(Fr["pts"][1:-1])]
    poly = up + [(up[-1][0], y - Fr["pts"][-1][1])] + lo_
    w = Wire.make_polygon([Vector(a, b, Fr["z0"]) for a, b in poly], close=True)
    s = Solid.extrude(Face(w), Vector(0, 0, Fr["z1"] - Fr["z0"]))
    s = s.cut(_lcyl_z(Fr["r_bore"], Fr["z0"] - 1, Fr["z1"] + 1, x, y))
    sx0, sx1 = Fr["slot"]["x"]
    hwS, dS = Fr["slot"]["hw"], Fr["slot"]["depth"]
    s = s.cut(box(x + sx0, x + sx1, y - hwS, y + hwS, Fr["z0"] - 1, Fr["z0"] + dS))
    s = s.cut(box(x + sx0, x + sx1, y - hwS, y + hwS, Fr["z1"] - dS, Fr["z1"] + 1))
    return one(s, pid, warn)


def build_legs(g, parts: dict, refs: dict, info: dict, warn: list):
    """붐 다리 4곳: 엘보 (아래·위 반쪽) × 4 + 발 × 4 = 출력 12, 카본 다리 관 참조 4."""
    D = ILG.legs(g)
    ILG_.legs_tube_D = D["tube_D"]
    rows = {}
    for S in ILG.stations(g):
        tag = S["tag"]
        for sd in (1, -1):
            side = "R" if sd > 0 else "L"
            lo, cap, hw_l, hw_c, m_l, m_c, inf = build_leg_elbow(g, S, sd, tag, warn)
            ft, hw_f, m_f = build_leg_foot(g, S, sd, tag, warn)
            common = dict(material="PLA", construction="gyroid", profile="block")   # 노드 클램프와 같은 벽 3 + 5 % (하중 자리는 modifier 100 %)
            parts[f"gear_elbow_{tag}_low_{side}"] = dict(shape=lo, hw=hw_l, modifiers=[m_l], orientation=ILG.PRINT_ORIENT, **common,
                meta={"what": f"붐 다리 {tag} 엘보 아래 반쪽 ({side}) — 붐 안장 + 다리 소켓 Ø{D['tube_D'] + C.BORE_CLR:g} 깊이 {D['sock']:g} (보스 R{ILG.BOSS_R:g}) + 강철 나사 핀 2",
                      "print": "rev3.5 눕혀서 — 클램프 앞끝 면 (x0) 을 베드에 (orientation 'X'): 소켓 축이 층 평면 안 (FEA 74b6cb5 A1), "
                               "붐 홈 세로, 소켓 가로 구멍 평평한 티어드롭 지붕, 보스·원뿔 45° 용골 · 귀 · 핀 패드가 베드까지 — 서포트 없음", "x_range": inf["x"],
                      "notes": [f"인서트 4 (분할면에서 아래로) ← 위 반쪽 M3×{ILG.SCREW_LEN}, 물림 {inf['engage']}", "소켓 조임 M3×12 1 (귀 뒤 → 앞)",
                                f"강철 M3×{ILG.PIN_SCREW} 나사 핀 2 (±45°, x {S['pins'][0]['x']:g}): 인서트는 홈 쪽에서 눌러 넣고 나사는 패드 면 카운터보어에서 → 붐 벽 Ø{IFN.ANTI_ROT_HOLE_D} 구멍 "
                                f"(iface_boom {'legF' if tag == 'front' else 'legR'}_o/_i), 끝 = 붐 안쪽 면 + {ILG.PIN_TIP_PAST}",
                                "modifier 100 %: 보스·필렛·원뿔 전체 (FEA A2, 용골은 출력 받침이라 블록 채움) · 안장 둘레 3 · 인서트 r 5 (하중 받는 자리)"]})
            parts[f"gear_elbow_{tag}_cap_{side}"] = dict(shape=cap, hw=hw_c, modifiers=[m_c], orientation=Rot(180, 0, 0), **common,
                meta={"what": f"붐 다리 {tag} 엘보 위 반쪽 ({side}) — 붐 위 아치 + 나사 날개판 (윗면 카운터보어 M3×{ILG.SCREW_LEN} ×4, rev3.4b 감량)",
                      "print": "윗면을 베드에 (뒤집어, 홈이 위) — 서포트 없음", "x_range": inf["x"],
                      "notes": ["modifier 100 %: 아치 전체 (홈 위 벽 3.9) · 나사 둘레 r 5", f"날개판 두께 {ILG.CAP_FLANGE_T:g}, 머리 밑 {ILG.CAP_FLANGE_T - C.CBORE_DEPTH:.1f}"]})
            parts[f"gear_foot_{tag}_{side}"] = dict(shape=ft, hw=hw_f, modifiers=[m_f], orientation="Z", **common,
                meta={"what": f"붐 다리 {tag} 발 ({side}) — 원판 Ø{ILG.FOOT_D:g} × {D['foot_t']:g} + 소켓 깊이 {D['foot_sock']:g}",
                      "print": "원판 바닥을 베드에 — 서포트 없음", "notes": ["소켓 조임 M3×12 1", "고무 패드는 선택 (붙이지 않고 끼우는 캡형만)"]})
            if D.get("fair"):
                Fr = S["fair"]
                fa = build_leg_fairing(g, S, sd, tag, warn)
                parts[f"gear_fair_{tag}_{side}"] = dict(
                    shape=fa, hw=C.HwLog(), modifiers=None, orientation="Z", material="PLA", construction="vase", wall=ILG.FAIR_WALL,
                    meta={"what": f"붐 다리 {tag} 유선형 덮개 ({side}) — 눈물방울 두께 {Fr['T']:g} · 시위 {Fr['C']:g} (t/c {Fr['tc']}), 길이 {Fr['L']:g}, 관 구멍 Ø{2 * Fr['r_bore']:g}",
                          "print": "세워서 (아래끝 면을 베드) — 벽 1줄 · 위/아래 층 0 · 채움 0 (vase 와 같은 얇은 벽, 관 구멍 둘레도 1줄). 서포트 없음",
                          "notes": [f"나사 없음: 엘보 보스 밑 ↔ 발 보스 위 사이에 갇힘 (틈 {ILG.FAIR_GAP:g})",
                                    f"회전 방지: 양 끝 뒤쪽 홈 폭 {2 * Fr['slot']['hw']:.1f} 깊이 {Fr['slot']['depth']:g} ← 엘보 · 발 꼬리 키 {ILG.KEY_T:g} (덮개 방향 = 엘보 = 붐 강철 핀)",
                                    "조립: 덮개를 관에 → 관을 엘보 소켓에 (위 키) → 발 (아래 키) → 발 홈 조임 M3×12",
                                    "SITL S7 (design/sim/SITL_REPORT.md 6절): 맨 다리는 21 V 에서 천이 못 끝냄 → 필수 (DECISIONS 2026-10-09)"]})
            refs[f"ref_gear_leg_{tag}_{side}"] = (C.ref_tube((S["x"], sd * S["y"], S["z_rod_bot"]), (S["x"], sd * S["y"], S["z_sock_top"]),
                                                             D["tube_D"], D["tube_d"]),
                                                  f"카본 다리 관 Ø{D['tube_D']:g}/{D['tube_d']:g} 롤랩 × {S['rod_L']:g} (구입, {tag} {side})")
            rows[f"{tag}_{side}"] = inf
    info["legs"] = {"stations": rows, "tube": f"Ø{D['tube_D']:g}/{D['tube_d']:g} × {D['tube_L']:g} × 4", "tube_g_each": ILG.mass_tube_g(g),
                    "clearances": ILG.clearances(g), "boom_sigma_land_MPa": D["sigLand"], "hard_landing": D["hard"],
                    "checks": [{"name": n, "ok": ok, "detail": d_} for n, ok, d_ in ILG.checks(g)]}


# ====================================================================== 2. 노출 혼 (iface_ctrl.HORN, horn_sites)
def _naca_half_unit(u):
    """닫힌 TE NACA 00xx 반두께 / t (parts_tail.naca_unit 과 같은 식 — 꼬리 담당 파일을 import 하지 않으려고 여기 둠)"""
    u = min(1.0, max(0.0, float(u)))
    return 5 * (0.2969 * math.sqrt(u) - 0.1260 * u - 0.3516 * u * u + 0.2843 * u ** 3 - 0.1036 * u ** 4)


def tail_half(g, surface: str, x: float, z: float) -> float:
    """꼬리 조종면 반두께 (중심면 → 겉면, 면에 수직) at 기체 x (방향타는 경로 높이 z). 값 = iface_tail (TQ_T, TQ_TE, dims, fin_le_x/te_x).
    rev3.8: parts_tail.TG (꼬리 담당이 고쳐 쓰는 중) 대신 iface 만 읽음. 승강타 = 직사각 수평판 (시위 ch 일정),
    방향타 = 기운 핀 (그 높이의 LE·TE, TE 후퇴 반영). 두께 방향은 iface_ctrl.horn_sites 와 같이 면 법선."""
    import iface_tail as IT
    d = IT.dims(g)
    if surface == "elevator":
        x0, cc = d["xs"], d["ch"]
    elif IT.is_gv293(g):
        x0 = IT.fin_le_x(g, z)
        cc = IT.fin_te_x(g, z) - x0
    else:
        x0 = d["te"] - d["cfr"]
        cc = d["cfr"]
    u = min(1.0, max(0.0, (x - x0) / cc))
    return IT.TQ_T * cc * _naca_half_unit(u) + 0.5 * IT.TQ_TE * u


def tail_midplane_point(g, surface: str, sgn: float) -> Vector:
    """조종면 중심면 위의 한 점 (승강타: z = 수평판 시위면 / 방향타: 핀 뿌리 (yb, z_boom) — 기운 핀 면은 이 점과 x 축·핀 기울기 방향을 품음)"""
    import iface_tail as IT
    d = IT.dims(g)
    if surface == "elevator":
        return Vector(0.0, 0.0, d["z_chord"])
    return Vector(0.0, sgn * float(g.wing.yb), float(g.boom.z))


def horn_surface(c: Ctx, site: dict):
    """혼 자리의 주머니 바닥 (org = 기체 좌표의 혼 앞끝 · 폭 가운데 · 주머니 바닥) 과 hs(xl) = 주머니 바닥 → 겉면 거리 (out 방향, 혼 폭 안 최소).
    주머니 바닥 = site centre − out × pocket (조종면 담당이 자르는 규칙과 같음: 승강타 z = centre.z + pocket, 방향타 = centre 에서 면 안쪽으로 pocket).
      보조익 (parts_wing.aileron_parts): 천장 z = max(lo(주머니 앞끝), lo(주머니 뒤끝)) + pocket, 겉면 = g.wing_surf(y) 의 lo
      승강타·방향타 (rev3.8): 겉면 = 중심면 + tail_half (iface_tail 값). 방향타는 기운 핀 (cant) 이라 out 이 y·z 둘 다 가짐 →
        혼 폭 방향 (Plane y = out × x = 핀 스팬 방향) 으로 −W/2, 0, +W/2 세 높이에서 그 높이의 핀 시위로 겉면을 구해 최소."""
    L, W = H["L"], H["W"]
    cx, cy, cz = site["centre"]
    pk = float(site["pocket"])
    x_front = cx - L / 2
    if site["surface"] == "aileron":
        ya = abs(cy)
        lo_c = c.g.wing_surf(ya)[1]
        los = [c.g.wing_surf(ya + dy)[1] for dy in (-W / 2, 0.0, W / 2)]
        hl = L / 2 + H["clr"]
        zf = max(lo_c(cx - hl), lo_c(cx + hl)) + pk
        org = Vector(x_front, cy, zf)

        def hs(xl):
            return min(zf - lo(x_front + xl) for lo in los)
        return org, hs
    out = Vector(*site["out_dir"])
    wdir = out.cross(Vector(1, 0, 0))                          # 혼 폭 방향 (Plane y)
    org = Vector(x_front, cy, cz) - out * pk
    sgn = 1.0 if cy >= 0 else -1.0
    P0 = tail_midplane_point(c.g, site["surface"], sgn)
    d_floor = (org - P0).dot(out)                              # 중심면 → 주머니 바닥 (out 방향)
    g = c.g
    surf = site["surface"]

    def hs(xl):
        return float(min(tail_half(g, surf, x_front + xl, org.Z + w * wdir.Z) for w in (-W / 2, 0.0, W / 2)) - d_floor)
    return org, hs


def horn_print_rot(out: Vector):
    """혼 바닥을 베드에 (out → +Z). out 은 y-z 평면 (x 성분 0) → x 축 회전 θ = atan2(out.y, out.z).
    축 정렬 out 이면 옛 값 그대로 ('Z', 180, ±90). 기운 핀 방향타 (rev3.8) 는 ±(90 + cant)."""
    assert abs(out.X) < 1e-6, f"혼 out 에 x 성분 {out.X}"
    if abs(out.Z - 1) < 1e-6:
        return "Z"
    return Rot(round(math.degrees(math.atan2(out.Y, out.Z)), 4), 0, 0)


def make_horn(c: Ctx, site: dict, hw: C.HwLog):
    """국부 좌표: x = 혼 앞끝(힌지 쪽, 0) → 뒤 (L), y = 혼 폭 (±W/2), z = 혼 바닥(주머니 바닥, 0) → 겉면 밖.
    리뷰 H1: 윗면 = 겉면 hs(x) + 돌출 (쐐기) → 혼 길이 전체에서 돌출 = prot (보조익·방향타 5.0). 나사 축 높이가 인서트 6.7 + 지붕 0.8 보다
    낮으면 (얇은 승강타) prot 를 그만큼 올림 → 사용자 R3.
    리뷰 M3: 인서트 뒤 (x ≥ 나사 축 + 보스 반경) 는 겉면 위를 두께 FIN_T 지느러미로 (링크 구멍 = 지느러미, y 관통).
    출력: 혼 바닥(주머니 바닥 면, 평평)을 베드 — 윗면이 쐐기라 바닥이 유일한 평면. 인서트 입구는 베드 쪽 (챔퍼), 링크 구멍 티어드롭 위 = out."""
    L, W = H["L"], H["W"]
    org, hs = horn_surface(c, site)
    sx = H["screw_x"]
    h_screw = hs(sx)
    prot = max(HORN_PROT_MAX, C.INSERT_DEPTH + HORN_ROOF - h_screw)
    ch = HORN_EDGE_CH

    def ztop(xl):
        return hs(xl) + prot

    xs_top = [ch] + [float(k) for k in range(2, int(L - ch))] + [L - ch]
    prof = [(0.0, 0.0), (L, 0.0), (L, ztop(L) - ch)] + [(x, ztop(x)) for x in reversed(xs_top)] + [(0.0, ztop(0.0) - ch)]
    f = Face(Wire.make_polygon([Vector(x, -W / 2, z) for x, z in prof], close=True))
    horn = Solid.extrude(f, Vector(0, W, 0))
    # 지느러미: x ≥ fx0 에서 겉면 + FIN_BASE 위의 |y| > FIN_T/2 를 깎음 (앞쪽은 FIN_RAMP 경사)
    fx0 = sx + C.INSERT_BOSS_D / 2
    big = ztop(0.0) + 10.0
    cut_pts = [(fx0, big), (fx0, ztop(fx0)), (fx0 + FIN_RAMP, hs(fx0 + FIN_RAMP) + FIN_BASE)]
    cut_pts += [(x, hs(x) + FIN_BASE) for x in [fx0 + FIN_RAMP + 1.0 * k for k in range(1, int(L - fx0 - FIN_RAMP) + 1)] if x < L]
    cut_pts += [(L + 1.0, hs(L) + FIN_BASE), (L + 1.0, big)]
    tools = []
    for y0, y1 in (((FIN_T / 2, W / 2 + 1.0), (-W / 2 - 1.0, -FIN_T / 2)) if FIN_T else ()):
        ff = Face(Wire.make_polygon([Vector(x, y0, z) for x, z in cut_pts], close=True))
        tools.append(Solid.extrude(ff, Vector(0, y1 - y0, 0)))
    r = H["hole_d"] / 2
    tools.append(C.insert_hole(Vector(sx, 0.0, 0.0), (0, 0, 1)))
    for hx in HORN_LINK_X:
        zh = hs(hx) + H["hole_h"]
        tools.append(Solid.make_cylinder(r, W + 2, Plane(origin=(hx, -W / 2 - 1, zh), z_dir=(0, 1, 0))))
        tools.append(teardrop_roof(Vector(hx, -W / 2 - 1, zh), (0, 1, 0), r, W + 2, (0, 0, 1)))   # 출력 위 = +z (바닥 베드) (C10)
    horn = one(cut_all(horn, tools))
    out = Vector(*site["out_dir"])
    pl = Plane(origin=org, x_dir=(1, 0, 0), z_dir=out)
    g_horn = pl.location * horn
    ins_pos = org + Vector(sx, 0, 0)                          # 혼 바닥 = 주머니 바닥, local x = 기체 x
    sid = f"{site['id']}_screw"
    hw.add("insert", ins_pos, out, label="M3 인서트 (혼 바닥, 막힌 6.7) ← 조종면 반대쪽 겉면 M3×8", d=C.INSERT_D, depth=C.INSERT_DEPTH,
           chamfer=C.INSERT_CHAMFER, id=f"{site['id']}_ins", mate=sid,
           note="나사·카운터보어는 조종면 담당이 기록 (iface_ctrl.HORN: 반대쪽 겉면 카운터보어 Ø6 × 3.2, 바닥 1.6, 물림 6.4). "
                "짝 이름은 모듈마다 다름 → iface_ctrl 공용 이름 함수 요청 (리뷰 M4)")
    holes = []
    for hx in HORN_LINK_X:
        p = org + Vector(hx, 0, 0) + out * (hs(hx) + H["hole_h"])
        if site["surface"] == "rudder":           # 힌지축 (핀 중심면 위) ↔ 링크 구멍 = 중심면에서 out 방향 거리 (기운 핀도 맞음)
            arm = abs((p - tail_midplane_point(c.g, "rudder", 1.0 if site["centre"][1] >= 0 else -1.0)).dot(out))
        else:
            arm = abs(p.Z - site["hinge_z"])
        holes.append({"x_from_front": hx, "above_surface": H["hole_h"], "arm_mm": round(arm, 2),
                      "flesh_above_mm": round(prot - H["hole_h"] - r, 2)})
    xs_chk = sorted({0.0, ch, sx, *[float(k) for k in range(1, int(L) + 1)]})
    prof_rows = []
    for x in xs_chk:
        top = ztop(x) - (ch if x in (0.0, L) else 0.0)
        prof_rows.append({"x": round(x, 1), "pocket_depth": round(hs(x), 2), "protrude": round(top - hs(x), 2)})
    prot_max = max(r_["protrude"] for r_ in prof_rows)
    # 출력 방향: 혼 바닥 베드 → out 이 +Z 가 되게
    rot = horn_print_rot(out)
    meta = {"site": site["id"], "surface": site["surface"], "side": site["side"], "pocket_iface": site["pocket"],
            "pocket_depth_front_screw_back": [round(hs(0.0), 2), round(h_screw, 2), round(hs(L), 2)],
            "protrude_iface": site["protrude"], "protrude_target": round(prot, 2), "protrude_max_along_length": round(prot_max, 2),
            "protrude_ok_5": prot_max <= HORN_PROT_MAX + 0.01,
            "protrude_rule": f"윗면 = 겉면 + {prot:.2f} (쐐기, 혼 길이 전체). 나사 축 높이 {h_screw + prot:.2f} ≥ 인서트 {C.INSERT_DEPTH} + 지붕 {HORN_ROOF}",
            "height_front_screw_back": [round(ztop(0.0), 2), round(ztop(sx), 2), round(ztop(L), 2)], "base": [L, W],
            "insert": {"x_from_front": sx, "depth": C.INSERT_DEPTH, "roof_mm": round(ztop(sx) - C.INSERT_DEPTH, 2)},
            "fin": ({"t": FIN_T, "x_from": round(fx0, 2), "ramp": FIN_RAMP, "base_above_surface": FIN_BASE, "confirm": "R4 [확인 필요]"} if FIN_T else
                    "없음 (FIN_T None): 지느러미면 승강타 혼 부피 760 < 1000, 앞 인서트 블록이 링크를 막음 → R4 뒤. 지금은 L-벤드 + 키퍼처럼 두께와 무관한 링크"),
            "link_holes": holes, "link_hole_d": H["hole_d"],
            "link_note": f"구멍 Ø{H['hole_d']} (iface) — Ø{IC.PUSHROD_D:g} 푸시로드 Z-벤드면 드릴로 Ø{IC.PUSHROD_D + 0.1:.1f} 로 넓힘. 링크 부품 R4 [확인 필요]",
            "profile_along_length": prof_rows,
            "screw": f"M3×{H['screw']} (조종면 담당 기록, id {sid})", "iface_hole_x": list(H["hole_x"]), "hole_x_used": list(HORN_LINK_X),
            "hole_x_note": "iface hole_x 6 은 인서트 구멍 (축 5, 보스 반경 4.1) 과 겹침 → 12 / 17 (iface 변경 요청)",
            "teardrop": "링크 구멍 위쪽 45° (출력 위 = 겉면 밖 쪽)", "edge_chamfer": ch}
    return g_horn, rot, meta


def build_horns(c: Ctx, parts: dict, info: dict):
    # rev3.8 (계획서 3f, H4): 승강타 혼 2개 horn_ele_R / horn_ele_L (y ±154). iface 의 옛 'horn_ele' 항목 (alias_of 있음) 은 건너뜀 —
    # 별칭은 4단계에서 iface 가 지움. 옛 manifest 의 horn_ele 는 main() 의 '내 것인데 이번에 없는 파트' 정리가 지움.
    sites = [st for st in IC.horn_sites(c.g) if not st.get("alias_of")]
    info["horn"] = {}
    info["horn_skipped_alias"] = [st["id"] for st in IC.horn_sites(c.g) if st.get("alias_of")]
    for st in sites:
        hw = C.HwLog()
        h, rot, m = make_horn(c, st, hw)
        nm = st["id"]
        if not m["protrude_ok_5"]:
            c.warn.append(f"{nm}: 돌출 최대 {m['protrude_max_along_length']} > {HORN_PROT_MAX} (사용자 R3)")
        parts[nm] = dict(shape=h, material="PLA", construction="gyroid", profile="block", modifiers=[h], hw=hw, orientation=rot,
                         rz=0.0, qty=1,
                         meta=dict(m, what=f"노출 혼 ({st['surface']}, {st['side']} 면) — 쐐기 윗면 겉면 + {m['protrude_target']}, M3 인서트",
                                   construction_choice="gyroid 'block' 프로필, 혼 전체 modifier 100 % (사실상 꽉 참)",
                                   print="혼 바닥(주머니 바닥 면)을 베드, 인서트 입구 아래, 서포트 없음"))
        info["horn"][nm] = {k: m[k] for k in ("pocket_depth_front_screw_back", "protrude_target", "protrude_max_along_length",
                                              "protrude_ok_5", "height_front_screw_back", "insert", "fin", "link_holes")}
    info["pushrod_guide"] = "없음 (rev3 리뷰 D8 그대로)"
    info["horn_servo"] = horn_servo_checks(c, sites)
    for r in info["horn_servo"]:
        if not r["ok"]:
            c.warn.append(f"{r['horn']}: 서보 덮개 ↔ 혼 {r['detail']}")


HORN_COVER_GAP_MIN = 3.0   # 서보 덮개 (귀 포함) 뒤끝 ↔ 혼 앞끝 x 최소 (덮개 나사 머리·드라이버와 혼이 겹치지 않게)


def horn_servo_checks(c: Ctx, sites: list) -> list:
    """rev3.8 꼬리 서보 자리 바뀐 것 (iface_tail.servo_sites: 승강타 R/L y ±154, 방향타 = 기운 핀 안쪽 면 포드 + 36) 과 혼 맞춤 점검.
    덮개 (parts_tail, 꼬리 담당) 의 x 범위는 iface 로 추정 = 서보 칸 가운데 ± max(칸 L/2 + 틈, 귀 ear/2) — 실제 덮개 모양은 꼬리 담당 파일.
    · 덮개 뒤끝 → 혼 앞끝 x ≥ HORN_COVER_GAP_MIN
    · 푸시로드: 서보 칸 가운데 ↔ 혼 첫 링크 구멍 사이 옆 어긋남 (승강타 |Δy|, 방향타 핀 면 위 스팬 방향 Δ) — 정보 (승강타는 0 이어야 곧은 로드)"""
    import iface_tail as IT
    if not IT.is_gv293(c.g):
        return []
    sv = IT.servo_sites(c.g)
    out = []
    for st in sites:
        if st["surface"] == "aileron":
            continue
        if st["surface"] == "elevator":
            key = "elevator_R" if st["centre"][1] > 0 else "elevator_L"
        else:
            key = "rudder"
        sc = IC.SERVO_CLASS["elevator" if st["surface"] == "elevator" else "rudder"]
        s_ = sv[key]
        half = max(sc["L"] / 2 + IC.SERVO_CLEAR, sc["ear"] / 2)
        cov_back = s_["x"] + half
        horn_front = st["centre"][0] - H["L"] / 2
        gap = horn_front - cov_back
        if st["surface"] == "elevator":
            off = abs(st["centre"][1] - s_["y"])
            off_name = "dy"
        else:
            sgn = 1.0 if st["centre"][1] > 0 else -1.0
            wdir = Vector(*st["out_dir"]).cross(Vector(1, 0, 0))
            off = abs((Vector(0, st["centre"][1], st["centre"][2]) - Vector(0, sgn * s_["y"], s_["z"])).dot(wdir))
            off_name = "span"
        ok = gap >= HORN_COVER_GAP_MIN
        out.append({"horn": st["id"], "servo": key, "servo_x": round(s_["x"], 2), "cover_back_x_est": round(cov_back, 2),
                    "horn_front_x": round(horn_front, 2), "gap_x": round(gap, 2), f"pushrod_offset_{off_name}": round(off, 2), "ok": ok,
                    "detail": f"덮개 뒤끝 (추정) {cov_back:.1f} → 혼 앞끝 {horn_front:.1f} = {gap:.1f} mm (≥ {HORN_COVER_GAP_MIN}), "
                              f"푸시로드 옆 어긋남 {off:.1f} mm"})
    return out


# ====================================================================== 3. 출력 도구 (노드 클램프 개선 2026-10-07)
# 붐 드릴 지그 · 붐 받침 · 떼는 끝 멈춤판 → design/cad/out_tools/ (기체 manifest·무게·출력 목록에 넣지 않음, out_tools/manifest.json 따로)
# 클램프 틈 시편 (tool_clamp_coupon_*) 은 노드 담당 소유 (parts_nodes.build_coupons → out_tools/nodes_coupons.json) — 여기서 만들지 않음.
# 치수 출처: iface_boom.drill_jig / boom_holes, iface_wing_node.boom_groove_d. 숫자 복사 없음.
# 지그 좌표 (기체 좌표 아님): x = 멈춤판 안쪽 면(붐 끝면)에서 붐 쪽 +, y = 옆, z = 탁자 위 높이. 붐 축 = (y 0, z axis_height).
TOOLS_DIR = C.CAD_DIR / "out_tools" if hasattr(C, "CAD_DIR") else CAD_DIR / "out_tools"
JIG_RIDGE_HW = 8.0        # 위 반쪽 가운데 등 (부싱 줄) y 반폭 — 그 바깥은 낮은 어깨 (나사 머리 자리)
JIG_TD_FLAT = 0.5         # 위 반쪽 붐 구멍 티어드롭 지붕을 r + 0.5 에서 평평하게 (다리 9.6, 분할면을 베드에 출력)
JIG_ENGAGE = 5.5          # 반쪽 고정 M3×20 이 발 인서트에 물리는 길이 (인서트 6.7 안)
JIG_SCREW_EDGE = 7.0      # 반쪽 고정 나사 x = 지그 양 끝에서 안쪽 (앞쪽은 아래 JIG_SCREW_X0)
JIG_SCREW_X0 = 15.0       # 앞쪽 나사 x (J-nose 6 / J-tail2 25 사이, 이름 글자 피함)
JIG_SIGHT = (4.5, 9.0)    # 보기 창 (부싱 축에서 x 거리 범위, 폭 iface JIG_SIGHT_W) — 위에서 붐 기준선이 보임
JIG_TICK_Y = (5.0, 12.0)  # J-node 가로 눈금 창 |y| 범위 (폭 JIG_SIGHT_W, x = 부싱) — 붐에 그은 둘레 표시선이 보임
JIG_PEN = {"dx": 10.0, "pocket": (6.0, 8.0), "floor_above_bore": 2.0, "slot_len": 5.0}   # 펜 주머니 (마지막 부싱 + 10)
JIG_END_WALL = 4.0        # 펜 주머니 ↔ 지그 끝 벽
JIG_STOP_T6 = 6.0         # 떼는 멈춤판 두께 (iface JIG_STOP_T 4 → 6: M3×8 카운터보어 3.2 + 바닥 2.8)
JIG_STOP_Z_SCREW = 9.0    # 멈춤판 나사 높이 (발 끝면 인서트, 수평)
JIG_STOP_SCREW = 8        # M3×8 (멈춤판 → 발 끝면 인서트, 물림 5.2)
JIG_ENGRAVE = 0.6         # 글자 새김 깊이
JIG_FOOT_CH = 0.5         # 발 홈 위 가장자리 모따기 (1.0 → 0.5: 인서트 입구 모따기와 벽 0.44 → 0.94, 리뷰 D7)
JIG_BLOCK_CH = 0.5        # 위 반쪽 홈 가장자리 모따기 (분할면 = 베드 면, 첫 층 퍼짐 입술 방지, 리뷰 D4)
STAND_L = 20.0            # 붐 받침 x 길이
STAND_TOP_BELOW_AXIS = 2.0


def _xcyl(r, x0, x1, y, z) -> Solid:
    return Solid.make_cylinder(r, x1 - x0, Plane(origin=(x0, y, z), z_dir=(1, 0, 0)))


def _td_x(r, x0, x1, z, up=True, flat=1.0) -> Solid:
    """x 축 구멍 (y 0, 높이 z) + 위(up) 또는 아래 티어드롭, 꼭대기 r + flat 에서 평평 (parts_nodes.td_bore 와 같은 모양)"""
    k, q, dd = r * math.sqrt(2), r / math.sqrt(2), r + flat
    s = 1 if up else -1
    pts = [(-q, s * q), (-(k - dd), s * dd), (k - dd, s * dd), (q, s * q), (0, 0)]
    f = Face(Wire.make_polygon([Vector(x0, u, z + v) for u, v in pts], close=True))
    return _xcyl(r, x0, x1, 0.0, z).fuse(Solid.extrude(f, Vector(x1 - x0, 0, 0)))


def _engrave(text, pos, x_dir, normal, h=4.0, depth=JIG_ENGRAVE):
    """겉면 pos (글자 가운데) 에서 normal 반대쪽으로 depth 만큼 새길 글자 솔리드 (normal = 겉면 바깥, 그 쪽에서 읽힘)"""
    from build123d import Text, extrude
    t = Text(text, h, font="Arial")
    sol = extrude(t, amount=-(depth + C.OVERSHOOT))           # 글자 평면 법선 = 겉면 바깥 → 밖에서 바로 읽힘, 안쪽으로 새김
    pl = Plane(origin=Vector(pos) + Vector(normal) * C.OVERSHOOT, x_dir=x_dir, z_dir=normal)
    return pl.location * sol


def _ivol(a, b) -> float:
    """두 솔리드 겹친 부피 (없으면 0)"""
    r = a.intersect(b)
    if r is None:
        return 0.0
    return float(sum(x.volume for x in r.solids())) if hasattr(r, "solids") else float(r.volume)


def _log_screw(hw, sid, pos, d, L, surface, cb_depth, label, **kw):
    assert L in C.SCREW_LENGTHS, (sid, L)
    hw.add("screw", pos, d, id=sid, axis=[round(float(v), 4) for v in Vector(d).normalized()], screw_len=L,
           head_surface=surface, counterbore=[C.CBORE_D, round(cb_depth, 3)] if cb_depth else None,
           label=f"M3x{L} SHCS {label}", d=C.SCREW_D, **kw)


def build_drill_jig(g) -> dict:
    """iface_boom.drill_jig → 발 · 위 반쪽 · 떼는 멈춤판 · 붐 받침. 반환 {name: part dict} + '_info'"""
    import iface_boom as IB
    J = IB.drill_jig(g)
    H = {h["id"].split("-")[1]: h for h in IB.boom_holes(g)}
    rG = J["bore_d"] / 2                       # 12.75
    zA = J["axis_height"]                      # 18.75 (탁자 → 붐 축)
    gap = J["split_gap"]
    zF = zA - gap                              # 발 윗면
    rB = float(g.boom.OD) / 2
    W = J["half_w"]
    yS = rG + 4.5                              # 반쪽 고정 나사 y (iface: ±(rG + 4.5))
    roof = zA + rG + JIG_TD_FLAT               # 위 반쪽 구멍 평평한 지붕
    zT = roof + J["guide_len"]                 # 등 윗면 (부싱 길이 = guide_len 은 지붕부터)
    JIG_SCREW_ = IB.JIG_SCREW
    zS = zF - JIG_ENGAGE + JIG_SCREW_ + C.CBORE_DEPTH  # 어깨 윗면: 머리 자리 = 윗면 − 3.2
    assert JIG_SCREW_ in C.SCREW_LENGTHS
    bush = sorted(J["bushings"], key=lambda b: b["x_local"])
    xs_b = [b["x_local"] for b in bush]
    xp = max(xs_b) + JIG_PEN["dx"]             # 펜 주머니 가운데 x
    Lb = xp + JIG_PEN["pocket"][0] / 2 + JIG_END_WALL   # 지그 길이 (멈춤판 제외)
    x_screws = (JIG_SCREW_X0, Lb - JIG_SCREW_EDGE)
    warn = []

    # ---------------------------------------------------------------- 발 (아래 반쪽)
    hw_f = C.HwLog()
    foot = box(0, Lb, -W, W, 0, zF)
    cuts = [_xcyl(rG, -1, Lb + 1, 0, zA)]
    # 홈 위 가장자리 모따기 JIG_FOOT_CH (붐 넣기 쉽게)
    for sg in (-1, 1):
        yc = sg * math.sqrt(rG ** 2 - gap ** 2)
        f = Face(Wire.make_polygon([Vector(-1, yc, zF + 0.01), Vector(-1, yc + sg * JIG_FOOT_CH, zF + 0.01),
                                    Vector(-1, yc, zF - JIG_FOOT_CH)], close=True))
        cuts.append(Solid.extrude(f, Vector(Lb + 2, 0, 0)))
    mods_f = []
    for i, x in enumerate(x_screws):
        for sg in (-1, 1):
            p = (x, sg * yS, zF)
            cuts.append(C.insert_hole(p, (0, 0, -1), log=hw_f, label=f"M3 insert (jig half screw {i * 2 + (sg > 0) + 1})"))
            mods_f.append(Solid.make_cylinder(5.0, C.INSERT_DEPTH + 1.0, Plane(origin=(x, sg * yS, zF - C.INSERT_DEPTH - 1.0))))
    for sg in (-1, 1):                         # 떼는 멈춤판 인서트 (끝면 x 0, 수평)
        p = (0, sg * yS, JIG_STOP_Z_SCREW)
        cuts.append(C.insert_hole(p, (1, 0, 0), log=hw_f, label="M3 insert (stop plate)"))
        mods_f.append(Solid.make_cylinder(5.0, C.INSERT_DEPTH + 1.0, Plane(origin=p, z_dir=(1, 0, 0))))
    # 발 옆면 표시: 앞쪽 (멈춤판 쪽) 화살표 대신 글자
    cuts.append(_engrave("< STOP", (22.0, -W, zF / 2), (1, 0, 0), (0, -1, 0), h=5.0))
    foot = one(cut_all(foot, cuts), "tool_drill_jig_foot", warn)

    # ---------------------------------------------------------------- 위 반쪽 (부싱)
    hw_b = C.HwLog()
    blk = box(0, Lb, -W, W, zA, zS).fuse(box(0, Lb, -JIG_RIDGE_HW, JIG_RIDGE_HW, zA, zT))
    cuts = [_td_x(rG, -1, Lb + 1, zA, up=True, flat=JIG_TD_FLAT)]
    # 홈 가장자리 모따기 (분할면 z = zA 가 베드 면 → 첫 층 퍼짐이 홈 안으로 입술을 만들지 않게, 리뷰 D4)
    for sg in (-1, 1):
        f = Face(Wire.make_polygon([Vector(-1, sg * rG, zA - 0.01), Vector(-1, sg * (rG + JIG_BLOCK_CH), zA - 0.01),
                                    Vector(-1, sg * rG, zA + JIG_BLOCK_CH)], close=True))
        cuts.append(Solid.extrude(f, Vector(Lb + 2, 0, 0)))
    mods_b = []
    sw = IB.JIG_SIGHT_W / 2
    pen_lo, pen_hi = xp - JIG_PEN["pocket"][0] / 2 - 1.0, xp + JIG_PEN["pocket"][0] / 2 + 1.0
    bush_rows = []
    for b in bush:
        x = b["x_local"]
        r_b = J["bush_print_d"] / 2
        if b.get("pair"):
            # rev3.5 다리 핀 ±45° 안내 쌍 (iface_boom J-leg45): 45° 돌린 정사각 덧살 (면 = 붐 축에서 JIG_LEG45_FACE_R, 출력 45° 면) + 안내 구멍
            hh = IB.JIG_LEG45_PAD / 2
            r0, r1 = rG + 2.0, IB.JIG_LEG45_FACE_R
            guides = []
            for a in b["angles_deg"]:
                ar = math.radians(a)
                u = Vector(0, math.sin(ar), math.cos(ar))        # 지그에서는 설치 아래가 위 → z 부호 +
                v = Vector(0, u.Z, -u.Y)
                o = Vector(x - hh, 0, zA)
                pts = [o + u * r0 + v * hh, o + u * r1 + v * hh, o + u * r1 - v * hh, o + u * r0 - v * hh]
                blk = blk.fuse(Solid.extrude(Face(Wire.make_polygon(pts, close=True)), Vector(2 * hh, 0, 0)))
                oc = Vector(x, 0, zA)
                cuts.append(Solid.make_cylinder(r_b, r1 - rG + 3.0, Plane(origin=oc + u * (rG - 1.0), z_dir=u)))
                mods_b.append(Solid.make_cylinder(J["bush_mod100_r"], r1 - rG, Plane(origin=oc + u * rG, z_dir=u)))
                guides.append({"angle_deg": a, "face_r": r1, "guide_len": round(r1 - rG, 2)})
            for sg in (-1, 1):                                    # 가로 눈금 창 (등 가운데, 45° 안내와 안 겹침)
                y0_, y1_ = sorted((sg * 1.5, sg * 6.0))
                cuts.append(box(x - sw, x + sw, y0_, y1_, zA + 3.0, zT + 1))
            cuts.append(box(x - 0.4, x + 0.4, -JIG_RIDGE_HW - 1, JIG_RIDGE_HW + 1, zT - 0.5, zT + 1))
            dF, dR = H["legF_o"]["from_front"], H["legR_o"]["from_rear"]
            cuts.append(_engrave("LEG45", (x - 10.0, (JIG_RIDGE_HW + W) / 2 - 1.0, zS), (0, 1, 0), (0, 0, 1), h=3.2))
            cuts.append(_engrave(f"F{dF:g} R{dR:g}", (x - 10.0, -(JIG_RIDGE_HW + W) / 2 + 1.0, zS), (0, 1, 0), (0, 0, 1), h=2.6))
            bush_rows.append({"id": b["id"], "x_local": x, "hole": "legF_o/_i · legR_o/_i", "from_end": {"legF_front": dF, "legR_rear": dR},
                              "ref_end": "표시선", "guides_45": guides, "tick_window_y_abs": [1.5, 6.0]})
            continue
        cuts.append(Solid.make_cylinder(r_b, zT - zA + 2.0, Plane(origin=(x, 0, zA))))     # 안내 구멍 (지붕까지 뚫음)
        mods_b.append(Solid.make_cylinder(J["bush_mod100_r"], zT - roof, Plane(origin=(x, 0, roof))))
        wins = []
        for sgn in (-1, 1):
            a0, a1 = sorted((x + sgn * JIG_SIGHT[0], x + sgn * JIG_SIGHT[1]))
            others = [xo for xo in xs_b if xo != x]
            clash = any(a1 > xo - JIG_SIGHT[0] and a0 < xo + JIG_SIGHT[0] for xo in others) or (a1 > pen_lo and a0 < pen_hi)
            if a0 < 1.5 or a1 > Lb - 1.5 or clash:
                continue
            cuts.append(box(a0, a1, -sw, sw, zA + rG - 1.5, zT + 1))
            wins.append([round(a0, 2), round(a1, 2)])
        # 가로 눈금 홈 (윗면 V 대신 폭 0.8 × 깊이 0.5 홈) — 모든 부싱
        cuts.append(box(x - 0.4, x + 0.4, -JIG_RIDGE_HW - 1, JIG_RIDGE_HW + 1, zT - 0.5, zT + 1))
        # 이름·거리 새김 (어깨 윗면, y 방향으로 읽힘)
        name = b["id"].split("-")[1].upper()
        hid = {"NOSE": "nose", "NODE": "node", "TAIL1": "tail1", "TAIL2": "tail2"}[name]
        dist = H[hid]["from_front"] if H[hid]["ref_end"] == "front" else H[hid]["from_rear"]
        cuts.append(_engrave(name, (x, (JIG_RIDGE_HW + W) / 2 - 1.0, zS), (0, 1, 0), (0, 0, 1), h=3.2))
        cuts.append(_engrave(f"{dist:g}", (x, -(JIG_RIDGE_HW + W) / 2 + 1.0, zS), (0, 1, 0), (0, 0, 1), h=3.2))
        bush_rows.append({"id": b["id"], "x_local": x, "hole": hid, "from_end": dist, "ref_end": H[hid]["ref_end"],
                          "sight_windows_x": wins})
    # J-node 가로 눈금 창 (붐 둘레 표시선이 보임)
    xn = J["node_ticks"]["x_local"]
    for sg in (-1, 1):
        y0_, y1_ = sorted((sg * JIG_TICK_Y[0], sg * JIG_TICK_Y[1]))
        cuts.append(box(xn - sw, xn + sw, y0_, y1_, zA + 3.0, zT + 1))
    # 윗면 기준 홈 (부싱 줄, 전 길이)
    cuts.append(box(-1, Lb + 1, -sw, sw, zT - 0.5, zT + 1))
    # 펜 주머니 + 펜 홈 (부싱 줄 위)
    pz0 = zA + rG + JIG_PEN["floor_above_bore"]
    px, py = JIG_PEN["pocket"][0] / 2, JIG_PEN["pocket"][1] / 2
    cuts.append(box(xp - px, xp + px, -py, py, pz0, zT + 1))
    cuts.append(box(xp - JIG_PEN["slot_len"] / 2, xp + JIG_PEN["slot_len"] / 2, -IB.JIG_PEN_SLOT_W / 2, IB.JIG_PEN_SLOT_W / 2,
                    zA + rG - 1.5, pz0 + 0.1))
    cuts.append(_engrave("PEN", (xp, (JIG_RIDGE_HW + W) / 2 - 1.0, zS), (0, 1, 0), (0, 0, 1), h=3.2))
    # 반쪽 고정 나사 (위에서 아래로, 어깨 윗면 카운터보어 → 발 인서트)
    k = 0
    for x in x_screws:
        for sg in (-1, 1):
            k += 1
            p = (x, sg * yS, zS)
            L_ = zS - zA
            cuts.append(C.clearance_hole(p, (0, 0, -1), length=L_))
            mods_b.append(Solid.make_cylinder(5.0, L_, Plane(origin=(x, sg * yS, zA))))
            engage = (zS - C.CBORE_DEPTH) - JIG_SCREW_ - zF
            _log_screw(hw_b, f"tool_drill_jig_block-{k}", p, (0, 0, -1), JIG_SCREW_, "upper", C.CBORE_DEPTH,
                       "jig half -> foot insert (from top, vertical)", length=round(L_, 2), engage=round(-engage, 2),
                       head_part="tool_drill_jig_block", insert_part="tool_drill_jig_foot")
    blk = one(cut_all(blk, cuts), "tool_drill_jig_block", warn)

    # ---------------------------------------------------------------- 떼는 멈춤판
    hw_s = C.HwLog()
    zstop = zA + rB + 2.0                      # 붐 끝면 전체 + 2 (OD + 4)
    stop = box(-JIG_STOP_T6, 0, -W, W, 0, zstop)
    cuts = []
    for i, sg in enumerate((-1, 1)):
        p = (-JIG_STOP_T6, sg * yS, JIG_STOP_Z_SCREW)
        cuts.append(C.clearance_hole(p, (1, 0, 0), length=JIG_STOP_T6))
        engage = JIG_STOP_SCREW - (JIG_STOP_T6 - C.CBORE_DEPTH)
        _log_screw(hw_s, f"tool_drill_jig_stop-{i + 1}", p, (1, 0, 0), JIG_STOP_SCREW, "outer", C.CBORE_DEPTH,
                   "stop plate -> foot end-face insert (horizontal)", length=JIG_STOP_T6, engage=round(engage, 2),
                   head_part="tool_drill_jig_stop", insert_part="tool_drill_jig_foot")
    cuts.append(_engrave("END", (-JIG_STOP_T6, 0, zstop - 6.0), (0, -1, 0), (-1, 0, 0), h=5.0))
    stop = one(cut_all(stop, cuts), "tool_drill_jig_stop", warn)

    # ---------------------------------------------------------------- 붐 받침
    # 받침 홈 원 중심 = zA (지그 발 홈과 같은 원) → 붐이 홈 바닥에 놓이면 축 = zA − (rG − rB) = 발 위 붐 축과 같음 (리뷰 D8)
    zc = zA
    z_axis_rest = zA - (rG - rB)               # 발·받침 위에 놓인 붐 축 높이 (18.5)
    stand = box(0, STAND_L, -W, W, 0, zA - STAND_TOP_BELOW_AXIS).cut(_xcyl(rG, -1, STAND_L + 1, 0, zc))
    stand = one(stand, "tool_boom_stand", warn)

    # ---------------------------------------------------------------- 점검 (조립 상태: 붐 끝면이 멈춤판에 닿음)
    boom = _xcyl(rB, 0.0, Lb + 30.0, 0.0, zA).cut(_xcyl(float(g.boom.ID) / 2, -1, Lb + 31, 0, zA))
    chk = {}
    for a, b, sa, sb in (("foot", "block", foot, blk), ("foot", "stop", foot, stop), ("block", "stop", blk, stop),
                         ("foot", "boom", foot, boom), ("block", "boom", blk, boom), ("stand", "boom", stand, boom)):
        try:
            v = _ivol(sa, sb)
        except Exception:  # noqa: BLE001
            v = -1.0
        chk[f"{a}^{b}_mm3"] = round(v, 3)
    # 부싱 축이 붐 축을 지나는가 · 안내 길이
    guide = round(zT - roof, 2)
    drill_cut = [round(float(b["x_local"]), 3) for b in bush]
    info = {"length_total": round(Lb + JIG_STOP_T6, 2), "length_no_stop": round(Lb, 2), "half_w": W, "height": round(zT, 2),
            "axis_height": zA, "bore_d": 2 * rG, "split_gap": gap, "foot_top": round(zF, 2), "shoulder_top": round(zS, 2),
            "roof_flat": round(roof, 2), "guide_len": guide, "bush_print_d": J["bush_print_d"], "bushings": bush_rows,
            "pen": {"x": round(xp, 2), "slot_w": IB.JIG_PEN_SLOT_W, "floor_to_boom_top": round(pz0 - (zA + rB), 2)},
            "node_tick_windows": {"x": xn, "y_abs": list(JIG_TICK_Y), "w": IB.JIG_SIGHT_W},
            "screws_half": {"n": len(x_screws) * 2, "len": JIG_SCREW_, "x": list(x_screws), "y": [-yS, yS],
                            "head": "어깨 윗면 카운터보어 (위에서 조임 — 탁자 위에서 지그를 들지 않음)",
                            "engage_in_foot_insert": JIG_ENGAGE},
            "stop": {"t": JIG_STOP_T6, "screws": f"M3×{JIG_STOP_SCREW} ×2 (발 끝면 인서트, y ±{yS})", "top_z": round(zstop, 2),
                     "why_removable": "붐 가운데(노드 구멍)와 기준선 긋기에서는 지그가 붐을 따라 지나가야 함 — 고정 멈춤판이면 붐 끝에서만 쓸 수 있음"},
            "stand": {"n": IB.STAND_N, "L": STAND_L, "groove_r": rG, "groove_centre_z": round(zc, 2), "top_z": zA - STAND_TOP_BELOW_AXIS,
                      "boom_axis_on_stand": round(z_axis_rest, 3), "boom_axis_on_foot": round(zA - rG + rB, 3)},
            "interference": chk, "drill_axes_x_local": drill_cut,
            "deviations_from_iface": [
                f"멈춤판을 발과 한 몸 → 떼는 판 (tool_drill_jig_stop, 두께 {JIG_STOP_T6}, M3×{JIG_STOP_SCREW} ×2): 한 몸이면 J-node 와 기준선 긋기에서 지그가 붐 위를 지나갈 수 없음",
                f"반쪽 고정 나사 방향: iface '발 아랫면 → 위 인서트' → '위 어깨 윗면 → 발 인서트' (탁자 위에서 지그를 뒤집지 않고 조이고 풂)",
                f"지그 길이 {J['length']} → {round(Lb + JIG_STOP_T6, 2)} (펜 주머니를 마지막 부싱 + {JIG_PEN['dx']} 에 둠), 높이 {J['height']} → {round(zT, 2)} (위 반쪽 구멍 티어드롭 평평 지붕 +{JIG_TD_FLAT} 위로 안내 {J['guide_len']})"],
            "iface_spec": {k_: J[k_] for k_ in ("length", "height", "axis_height", "bore_d", "split_gap", "bush_print_d", "guide_len")}}
    prof_note = "벽 4 + 채움 20 % (block), 부싱 둘레 r 4 · 인서트 보스 r 5 modifier 100 %"
    parts = {
        "tool_drill_jig_foot": dict(shape=foot, hw=hw_f, modifiers=mods_f, orientation="Z", qty=1,
                                    meta={"what": "드릴 지그 아래 반쪽 (평평한 발 = 롤 기준, 붐 반원 홈, 인서트 6)",
                                          "print": "발 아랫면을 베드에, 서포트 없음", "profile_note": prof_note}),
        "tool_drill_jig_block": dict(shape=blk, hw=hw_b, modifiers=mods_b, orientation="Z", qty=1,
                                     meta={"what": "드릴 지그 위 반쪽 (수직 부싱 4 + 다리 핀 ±45° 안내 쌍 J-leg45 · 보기 창 · 눈금 창 · 펜 주머니 · 글자)",
                                           "print": "분할면(아랫면, 그린 그대로 orientation Z)을 베드에, 서포트 없음 — 부싱 축이 Z (구멍이 둥글게), "
                                                    "붐 구멍은 위로 향한 평평한 티어드롭 지붕 (다리 약 9.6), 홈 가장자리 0.5 모따기, 글자는 어깨 윗면",
                                           "profile_note": prof_note}),
        "tool_drill_jig_stop": dict(shape=stop, hw=hw_s, modifiers=[stop], orientation="X", qty=1,
                                    meta={"what": "떼는 끝 멈춤판 (붐 끝면이 닿는 면 = 지그 x 0)", "print": "넓은 면(바깥 면)을 베드에, 100 %"}),
        "tool_boom_stand": dict(shape=stand, hw=None, modifiers=None, orientation="Z", qty=IB.STAND_N,
                                meta={"what": f"붐 받침 (붐 축 높이 {round(zA - (rG - float(g.boom.OD) / 2), 3)}, 지그 발 위와 같음)",
                                      "print": "바닥을 베드에, 홈 위"}),
    }
    return {"parts": parts, "info": info, "warn": warn, "boom": boom}


def _render_combined(items, path, views):
    """여러 부품을 한 그림에 (뷰 여러 개) — 도구 조립 확인용"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    import numpy as np
    plt.rcParams["font.family"] = ["Malgun Gothic", "DejaVu Sans"]
    cols = ["#2563eb", "#16a34a", "#dc2626", "#9ca3af"]
    light = np.array([0.4, -0.5, 0.8]) / np.linalg.norm([0.4, -0.5, 0.8])
    fig = plt.figure(figsize=(6.0 * len(views), 5.5), dpi=100)
    for k, (el, az, tt) in enumerate(views):
        ax = fig.add_subplot(1, len(views), k + 1, projection="3d")
        allv = []
        for i, (_nm, shp) in enumerate(items):
            v, t = _tri(shp, 0.1)
            if not t:
                continue
            V = np.array(v)
            tri = V[np.array(t)]
            nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            nn = np.linalg.norm(nrm, axis=1, keepdims=True)
            sh = 0.35 + 0.65 * np.abs((nrm / np.where(nn == 0, 1, nn)) @ light)
            base = np.array(matplotlib.colors.to_rgb(cols[i % len(cols)]))
            ax.add_collection3d(Poly3DCollection(tri, facecolors=np.clip(sh[:, None] * base[None, :], 0, 1), edgecolors="none"))
            allv.append(V)
        A_ = np.vstack(allv)
        lo, hi = A_.min(0), A_.max(0)
        ctr, r = (lo + hi) / 2, (hi - lo).max() / 2 * 0.75
        ax.set_xlim(ctr[0] - r, ctr[0] + r); ax.set_ylim(ctr[1] - r, ctr[1] + r); ax.set_zlim(ctr[2] - r, ctr[2] + r)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=el, azim=az)
        ax.set_title(tt, fontsize=10)
        ax.tick_params(labelsize=6)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path


def export_tools(g, noimg=False) -> int:
    """도구를 out_tools/ 로 (cadlib 출력 경로를 잠시 바꿔 export_part 를 그대로 씀 — out/manifest.json 은 건드리지 않음)"""
    global IMG_DIR
    t0 = time.time()
    jig = build_drill_jig(g)
    t_build = round(time.time() - t0, 1)
    allp = dict(jig["parts"])
    saved = {k: getattr(C, k) for k in ("OUT_DIR", "STL_DIR", "STEP_DIR", "REF_DIR", "MANIFEST")}
    TOOLS_DIR.mkdir(parents=True, exist_ok=True)
    report, bad = {}, []
    try:
        C.OUT_DIR, C.STL_DIR, C.STEP_DIR = TOOLS_DIR, TOOLS_DIR / "stl", TOOLS_DIR / "step"
        C.REF_DIR, C.MANIFEST = TOOLS_DIR / "step" / "ref", TOOLS_DIR / "manifest.json"
        old = C._load_manifest()
        for nm in list(old.get("parts", {})):
            if nm not in allp and old["parts"][nm].get("meta", {}).get("module") == "parts_small.py":
                C.remove_from_manifest(nm)
        for nm, p in allp.items():
            s = p["shape"]
            chk = check_part(nm, s)
            meta = dict(p.get("meta", {}), qty=p.get("qty", 1), module="parts_small.py", tool=True, t_build_s=t_build,
                        not_in_airframe_mass=True)
            e = C.export_part(s, nm, "PLA", orientation=p.get("orientation", "Z"), rz=0.0, construction="gyroid",
                              profile="block", hw=p.get("hw"), meta=meta, modifiers=p.get("modifiers"))
            pb = e["bbox_print"]
            chk["fits"] = bool(e["fits_bed"]) and max(pb) <= 230.0 + 1e-6
            if not (chk["valid"] and chk["n_solids"] == 1 and chk["closed"] and chk["fits"]):
                bad.append(nm)
            scr = [it for it in (p["hw"].items if p.get("hw") else []) if it["kind"] == "screw"]
            if any(it.get("screw_len") not in C.SCREW_LENGTHS for it in scr):
                bad.append(f"{nm}: screw length")
            report[nm] = dict(chk, qty=p.get("qty", 1), bbox_print=pb, mass_g=e["est_mass_g"], modifier_mm3=e.get("modifier_mm3"),
                              hw=e["hardware"], screws=[{"id": it["id"], "len": it["screw_len"], "engage": it.get("engage")} for it in scr],
                              print=p["meta"].get("print"))
    finally:
        for k, v in saved.items():
            setattr(C, k, v)
    for k, v in jig["info"]["interference"].items():
        if v is None or v < 0 or v > 0.01:
            bad.append(f"간섭 {k} = {v}")
    tot = round(sum(r["mass_g"] * r["qty"] for r in report.values()), 1)
    import iface_boom as IB
    import iface_wing_node as IFN
    out = {"about": "출력 도구 (기체 아님) — 붐 드릴 지그 · 떼는 멈춤판 · 붐 받침. parts_small.py --tools. 기체 manifest·무게 계산에 넣지 않음. "
                    "틈 시편은 노드 담당 out_tools/nodes_coupons.json.",
           "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "inputs": {"b": float(g.b), "boom_OD": float(g.boom.OD), "boom_ID": float(g.boom.ID),
                                                                    "boom_groove_d": IFN.boom_groove_d(g), "boom_od_measured": IFN.boom_od_measured(),
                                                                    "holes": IB.boom_holes(g), "boom_ends": IB.boom_ends(g)},
           "jig": jig["info"], "procedure_iface": IB.drill_procedure(g), "parts": report, "mass_total_g": tot,
           "warn": jig["warn"], "bad": bad, "build_s": t_build}
    (TOOLS_DIR / "tools_report.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(f"\n도구 {len(report)}종 → {TOOLS_DIR} (만든 시간 {t_build} s)")
    for nm, r in report.items():
        print(f"{nm:28s} x{r['qty']} print {r['bbox_print']} vol {r['vol']} valid {r['valid']} closed {r['closed']} fits {r['fits']} "
              f"{r['mass_g']} g  {r['hw']}")
    print("간섭:", jig["info"]["interference"])
    print(f"도구 무게 합 {tot} g (기체 무게 아님)")
    print("실패:" if bad else "검사: 도구 모두 유효 · 닫힌 솔리드 1개 · 230 안 · 간섭 0", *bad, sep="\n  ")
    if not noimg:
        keep = IMG_DIR
        try:
            IMG_DIR = TOOLS_DIR / "img"
            for f in list(IMG_DIR.glob("small_*.png")):
                f.unlink()
            boom_vis = jig["boom"] & box(-10, jig["info"]["length_no_stop"] + 25, -30, 30, 0, 60)
            asm_items = [(n, jig["parts"][n]["shape"]) for n in ("tool_drill_jig_foot", "tool_drill_jig_block", "tool_drill_jig_stop")]
            render({"jig_parts": [(n, p["shape"]) for n, p in jig["parts"].items()]})
            _render_combined(asm_items + [("boom (ref)", boom_vis)], IMG_DIR / "small_jig_assembly.png",
                             [(30, -60, "조립 (붐 끝 → 멈춤판, 지그 좌표)"), (90, -90, "위에서 (부싱 · 보기 창 · 글자)"), (0, 0, "끝에서 (x 방향)")])
        finally:
            IMG_DIR = keep
    return 0 if not bad else 1


# ====================================================================== 조립 / 검사 / 그림
def build(g=None, **inputs) -> dict:
    g = g or geom.load(**inputs)
    c = Ctx(g)
    parts: dict = {}
    info: dict = {}
    t0 = time.time()
    refs: dict = {}
    build_legs(g, parts, refs, info, c.warn)
    build_horns(c, parts, info)
    info["time_s"] = round(time.time() - t0, 1)
    parts["_refs"] = refs
    parts["_info"] = info
    parts["_warn"] = c.warn
    return parts


def check_part(name, s) -> dict:
    from OCP.BRep import BRep_Tool
    sols = s.solids()
    closed = all(BRep_Tool.IsClosed_s(sh.wrapped) for so in sols for sh in so.shells())
    bb = s.bounding_box()
    return {"valid": bool(s.is_valid), "n_solids": len(sols), "closed": closed,
            "dims": [round(bb.size.X, 2), round(bb.size.Y, 2), round(bb.size.Z, 2)], "vol": round(s.volume, 1)}


def _tri(shape, tol=0.2):
    vs, ts = shape.tessellate(tol, 0.3)
    return [(v.X, v.Y, v.Z) for v in vs], ts


def render(groups: dict, assembly: dict | None = None):
    """groups = {이미지이름: [(파트이름, shape), ...]} → out/img/small_<이름>.png"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    import numpy as np
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams["font.family"] = ["Malgun Gothic", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    light = np.array([0.4, -0.5, 0.8])
    light = light / np.linalg.norm(light)

    def draw(ax, items, title, elev=28, azim=-55):
        allv = []
        for _nm, shp, col in items:
            v, t = _tri(shp)
            if not t:
                continue
            V, T = np.array(v), np.array(t)
            tri = V[T]
            nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            nn = np.linalg.norm(nrm, axis=1, keepdims=True)
            nrm = nrm / np.where(nn == 0, 1, nn)
            sh = 0.35 + 0.65 * np.abs(nrm @ light)
            base = np.array(matplotlib.colors.to_rgb(col))
            ax.add_collection3d(Poly3DCollection(tri, facecolors=np.clip(sh[:, None] * base[None, :], 0, 1), edgecolors="none"))
            allv.append(V)
        if not allv:
            return
        A_ = np.vstack(allv)
        lo, hi = A_.min(0), A_.max(0)
        ctr, r = (lo + hi) / 2, (hi - lo).max() / 2 * 1.05
        ax.set_xlim(ctr[0] - r, ctr[0] + r)
        ax.set_ylim(ctr[1] - r, ctr[1] + r)
        ax.set_zlim(ctr[2] - r, ctr[2] + r)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=elev, azim=azim)
        ax.set_title(title, fontsize=9)
        ax.tick_params(labelsize=6)

    cols = ["#2563eb", "#16a34a", "#dc2626", "#9333ea", "#ea580c", "#0891b2", "#ca8a04", "#4b5563"]
    out = []
    for gname, items in groups.items():
        n = len(items)
        nc = min(4, n)
        nr = math.ceil(n / nc)
        fig = plt.figure(figsize=(4.0 * nc, 3.6 * nr), dpi=100)
        for i, (nm, shp) in enumerate(items):
            ax = fig.add_subplot(nr, nc, i + 1, projection="3d")
            bb = shp.bounding_box()
            draw(ax, [(nm, shp, cols[i % len(cols)])], f"{nm}\n{bb.size.X:.0f}×{bb.size.Y:.0f}×{bb.size.Z:.0f}")
        fig.tight_layout()
        p = IMG_DIR / f"small_{gname}.png"
        fig.savefig(p)
        plt.close(fig)
        out.append(p)
    if assembly:
        fig = plt.figure(figsize=(15, 6.5), dpi=100)
        for k, (el, az, tt) in enumerate([(22, -60, "붐 다리 오른쪽 (기체 좌표)"), (0, -90, "옆에서 (y 방향)")]):
            ax = fig.add_subplot(1, 2, k + 1, projection="3d")
            draw(ax, [(nm, s, col) for nm, (s, col) in assembly.items()], tt, elev=el, azim=az)
        fig.tight_layout()
        p = IMG_DIR / "small_gear_assembly.png"
        fig.savefig(p)
        plt.close(fig)
        out.append(p)
    return out


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    noimg = "--noimg" in argv
    t_all = time.time()
    g = geom.load()
    if "--tools" in argv:                     # 출력 도구만 (드릴 지그 · 붐 받침 · 틈 시편 → out_tools/)
        return export_tools(g, noimg)
    parts = build(g)
    refs = parts.pop("_refs")
    info = parts.pop("_info")
    warn = parts.pop("_warn")
    report, bad = {}, []
    old = C._load_manifest()
    for sec in ("parts", "refs"):
        for nm, e in list(old.get(sec, {}).items()):
            mine = e.get("meta", {}).get("module") == "parts_small.py" or nm.startswith(
                ("gps_", "horn_", "gear_", "gimbal_", "ref_gps", "ref_gear"))
            if mine and nm not in parts and nm not in refs:
                C.remove_from_manifest(nm)
                for f in (C.STL_DIR / f"{nm}.stl", C.STEP_DIR / f"{nm}.step", C.REF_DIR / f"{nm}.step"):
                    if f.exists():
                        f.unlink()
                print("  제거:", nm)
    for nm, p in parts.items():
        s = p["shape"]
        chk = check_part(nm, s)
        meta = dict(p.get("meta", {}), qty=p.get("qty", 1), module="parts_small.py", t_build_s=info["time_s"])
        e = C.export_part(s, nm, p["material"], orientation=p.get("orientation", "Z"), rz=p.get("rz", 0.0),
                          construction=p["construction"], fill=p.get("fill"), wall=p.get("wall", 0.5), hw=p.get("hw"), meta=meta,
                          profile=p.get("profile"), modifiers=p.get("modifiers"))
        chk["fits"] = bool(e["fits_bed"])
        if not (chk["valid"] and chk["n_solids"] == 1 and chk["closed"] and chk["fits"]):
            bad.append((nm, chk, e["bbox_print"]))
        report[nm] = dict(chk, mat=p["material"], qty=meta["qty"], bbox_print=e["bbox_print"], mass=e["est_mass_g"],
                          construction=p["construction"], profile=p.get("profile"), modifier_mm3=e.get("modifier_mm3"),
                          modifier_stl=e.get("modifier_stl"), mass_breakdown=e.get("mass_breakdown"), hw=e["hardware"])
        if nm.startswith("horn_") and chk["vol"] < 1000.0:
            bad.append((nm, {"vol_lt_1000": chk["vol"]}, e["bbox_print"]))
    for nm, (s, what) in refs.items():
        C.export_ref(s, nm, what, meta={"module": "parts_small.py", "rho": 1.55, "kind": "carbon"})
    old_hw = C.OUT_DIR / "hw" / "gear_foot.json"
    if old_hw.exists():
        old_hw.unlink()                       # rev2 카본 아치 발 나사 기록 (파트가 없어짐)
    tot = sum(r["mass"] * r["qty"] for r in report.values())
    tgt, gate = C.mass_budget(float(g.b))["small"]
    info["mass_total_g"] = round(tot, 1)
    info["budget"] = {"target": tgt, "gate": gate, "status": "OK" if tot <= tgt else ("GATE" if tot <= gate else "OVER")}
    (C.OUT_DIR / "small_report.json").write_text(
        json.dumps({"info": info, "parts": report, "warn": warn, "bad": [b[0] for b in bad], "time": time.strftime("%Y-%m-%dT%H:%M:%S")},
                   ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(f"\n소품 {len(parts)}종 (만든 시간 {info['time_s']} s)")
    for nm, r in report.items():
        print(f"{nm:20s} {r['mat']:4s} x{r['qty']} print {r['bbox_print']} vol {r['vol']} valid {r['valid']} closed {r['closed']} "
              f"fits {r['fits']} {r['mass']} g (mod {r['modifier_mm3']} mm3)  {r['hw']}")
    print(f"[예산] small {tot:.1f} g (목표 {tgt}, 관문 {gate}) → {info['budget']['status']}")
    lg = info["legs"]
    print(f"[붐 다리] 관 {lg['tube']} ({lg['tube_g_each']} g/개), 붐 응력 착지 {lg['boom_sigma_land_MPa']} MPa, 여유 {lg['clearances']}")
    for ck in lg["checks"]:
        print(f"    {'OK ' if ck['ok'] else 'NG '} {ck['name']}: {ck['detail']}")
        if not ck["ok"]:
            bad.append((ck["name"], ck, None))
    print("혼:", json.dumps(info["horn"], ensure_ascii=False, default=str))
    if warn:
        print("경고:", *warn, sep="\n  ")
    print("실패:" if bad else "검사: 모든 파트 유효 · 닫힌 솔리드 1개 · 240³ 안", *bad, sep="\n  ")
    if not noimg:
        for f in list(IMG_DIR.glob("small_*.png")):
            f.unlink()
        gear = [(n, parts[n]["shape"]) for n in parts if n.startswith("gear_") and n.endswith("_R")]
        horns = [(n, parts[n]["shape"]) for n in parts if n.startswith("horn_")]
        asm = {n: (parts[n]["shape"], "#2563eb" if "_cap_" in n else ("#16a34a" if "_low_" in n else "#ea580c"))
               for n in parts if n.startswith("gear_") and n.endswith("_R")}
        asm.update({n: (s, "#374151") for n, (s, _w) in refs.items() if n.startswith("ref_gear_leg") and n.endswith("_R")})
        imgs = render({"gear_parts": gear, "horns": horns}, asm)
        print("그림:", *[str(p) for p in imgs], sep="\n  ")
    rc_tools = 0 if "--no-tools" in argv else export_tools(g, noimg)
    print(f"전체 {time.time() - t_all:.0f} s")
    return 0 if not bad and rc_tools == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
