"""parts_nodes.py — 붐 리브(노드블록) ×2 + 리프트 모터 마운트 ×4 + 푸셔 방화벽 (build123d 0.11)

기준: modules/parts.js  P1(K.node) · P5(K.mot) · P6(K.fw),  공통 규칙: cadlib.py
    python parts_nodes.py          → 모든 파트 만들기 + 검사 + STL/STEP/매니페스트 + 그림(out/img/nodes_*.png)
    from parts_nodes import build; parts = build()      # {이름: Solid}

좌표: x 코 끝 +뒤, y 오른쪽 +, z 위 +, mm.  오른쪽(+y)을 만들고 왼쪽은 XZ 평면 대칭.

parts.js 와 다르게 만든 곳 (규칙 우선 / 형상 충돌 해결) — DEVIATIONS 에도 같은 내용
  * M3 인서트 Ø4.2×6.7 + 챔퍼, 볼트 Ø3.5, 카운터보어 Ø6.0×3.2 (parts.js Ø4.0×6 / Ø3.4 / Ø6×2, Ø6.5)
  * 구입품 구멍 공칭+0.2 (외측 스파 Ø10.2, 외측 뒤봉 Ø4.2 — parts.js +0.3)
  * 클램프 귀 볼트 간격 eOff 13.7 → 노드 14.0 (붐 구멍 Ø20.2 와 인서트 사이 벽 1.5 → 1.8 ≥ 1.6), 리프트 마운트 17.0
  * 위 귀 높이 6 → 8 (인서트 깊이 6.7 이 귀 안에 들어가게), 캡 윗면 0.3 mm 낮춤 (조임 틈)
  * 노드블록 외형 = y 300 단면 단순 돌출 대신 실제 주익 로프트 (y 258–300 수평, 300–342 상반각) → 외피와 단차 0
  * 노드블록은 속 빈 상자 대신 솔리드 모델 (슬라이서 벽 4 + 채움 40 %) — 규칙의 '하중 파트 = 솔리드'
  * 중앙 스파 소켓 접착 → M3×25 관통 1개 (y ±268)
  * 외측 패널 고정 (통합 수정): 날개 OR1 뿌리 리브 → 노드블록 바깥면 y 342 인서트 2개 (x 560 · 600, −y), M3×10. 중앙 스파만 M3×25 관통 1개
  * 외측 뒤봉 소켓도 주 스파와 평행하게 2° (끼우려면 평행해야 함). 축은 외측 뒤봉 구간 가운데 y 단면의 x 657 중간점을 지남
  * 리프트 마운트 모터 볼트: 판 아래 머리 자리(Ø6 우물)를 붐 구멍 쪽으로 뚫음 → 붐에 끼우기 전에 모터 먼저 체결
  * 리프트 마운트 냉각 구멍 4개(0/90/180/270°, r 19.8) → 2개(±x, r 21): ±y 쪽은 귀/리브와 겹침
  * 방화벽 모터 볼트: 앞면 보스 Ø9×3.2 + 카운터보어 Ø6×3.2 (판 5 mm 에 바로 카운터보어하면 1.8 mm 만 남음)
  * 방화벽 모터선 장공 중심 z 8.5 → 7.5 (아래 모터 볼트 보스와 겹침 방지)
  * 방화벽 롱저론 소켓: 앞쪽 보스 12 mm + 뒤판 2 mm 남김 (parts.js: 뒷면에서 깊이 15 → 판을 뚫음)
"""
from __future__ import annotations

import copy
import math
import sys
from pathlib import Path

from build123d import Box, Location, Plane, Pos, Rot, Solid, Vector, extrude, RectangleRounded, Polygon, Compound

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cadlib as cl  # noqa: E402
import geom  # noqa: E402

D2R = math.pi / 180
CLAMP_GAP = 0.3       # 캡 윗면을 분할면에서 내린 양 (조임 여유)
EOFF = 14.0           # 귀 볼트 y 간격 (붐 중심 기준) — 노드블록 클램프
EOFF_M = 17.0         # 리프트 마운트 귀 볼트 (판 아래 모터볼트 머리 우물과 겹치지 않게)
SLOT_M = 1.0          # 모터 구멍 반지름 방향 장공 ±
EAR_UP = 8.0          # 위 귀 높이 (분할면 위)
RET_YS = ()              # (통합 수정) 외측 패널은 날개 뿌리 리브 → 노드블록 바깥면 인서트 M3×10 2개로 고정 → 수직 스파 관통 볼트 없앰
FACE_X = (560.0, 600.0)  # 날개 모듈 ROOT_X 와 같은 값: 노드블록 바깥면(y 342) 인서트 x, −y 방향
CTR_Y = 268.0            # 중앙 스파 고정 M3 (접착 대신, 스파 관통) y
RET_L = 25               # 그 나사 길이 (M3x25)
# 방화벽은 동체 모듈의 fus_firewall 이 외피 소켓 · 반경 볼트 구멍과 맞춰져 있어 그것을 씀 (조립 검사에서 두 방화벽이 겹침).
# 이 모듈의 firewall() 은 비교용으로 남겨 두고 내보내지 않음. True 로 바꾸면 다시 'firewall' 파트를 냄.
BUILD_FIREWALL = False
# 리프트 모터 마운트는 구입품 (사용자 요청): 시판 Ø20 튜브 클램프 모터 마운트 (CNC 알루미늄).
# 가정 제품: 클램프 블록 길이 32 (x) × 폭 34 × 높이 34, 붐 구멍 Ø20, 모터판 42×42×3,
#           모터 구멍 M3 16×19 / 19×19 / Ø25 십자 겸용, 클램프 M3×2 (옆), 개당 약 18 g.
BUILD_LIFT_MOUNTS = False
BOUGHT_MOUNT = {"clampL": 32.0, "clampW": 34.0, "plate": 42.0, "tPlate": 3.0, "g": 18.0,
                "what": "구입품: Ø20 튜브 클램프 모터 마운트 (CNC 알루미늄, 모터판 42×42×3, 모터 구멍 M3 16×19 / 19×19 / Ø25 겸용, 클램프 M3×2, 약 18 g)"}

DEVIATIONS = [
    "M3 인서트 Ø4.2×6.7+1×45° 챔퍼 / 볼트 통과 Ø3.5 / 카운터보어 Ø6.0×3.2 사용 (parts.js 의 Ø4.0×6, Ø3.4, Ø6×2·Ø6.5 대신 규칙 값)",
    "구입품 구멍은 모두 공칭+0.2: 외측 스파 Ø10.2 (parts.js 10.3), 외측 뒤봉 Ø4.2 (parts.js 4.3)",
    "클램프 귀 볼트 간격 ±13.7 → 노드 ±14.0 (붐 구멍 Ø20.2 와 인서트 사이 벽 1.5 → 1.8, 규칙 ≥ 1.6), 리프트 마운트 ±17.0 (판 아래 모터볼트 머리 우물과 간섭 회피, 귀 끝 ±21.5)",
    "위쪽 귀 높이 6 → 8 (인서트 깊이 6.7 수용), 캡 윗면 0.3 낮춤 (조임 틈) → 귀 볼트 M3×8 (parts.js M3×12 는 인서트 구멍 바닥에 닿음)",
    "노드블록 외형을 y 300 단면 돌출 대신 실제 주익 로프트(y 258–342, y 300 꺾임)로 → 중앙/외측 외피와 단차 0",
    "노드블록·마운트·방화벽은 솔리드 모델 (속 빈 상자 아님): 슬라이서 벽 4줄 + 채움 40 % 로 질량 추정",
    "외측 패널 고정: 수직 스파 관통 볼트 대신 날개 뿌리 리브 → 노드블록 바깥면 인서트 M3×10 2개 (날개 모듈과 맞춤, 통합 단계)",
    "외측 뒤봉 소켓도 외측 주 스파와 평행하게 2° (평행해야 패널을 y 방향으로 끼울 수 있음). 축은 외측 뒤봉 구간 가운데(y 576) 단면의 x 657 중간점을 지남 → 외측 패널 모듈도 같은 축을 써야 함 (와시아웃 때문에 끝에서 단면 중간선과 약 ±2.5 mm 차이)",
    "접착 없음 (개정 5): 중앙 스파 Ø16 소켓은 접착 대신 M3×25 관통 1개 (x 538.75, y ±268, 스파 Ø3.2 드릴), 뒤봉 Ø4 는 양쪽 노드블록 사이에 갇힘. 100 % PLA: 노드블록·캡 PLA, 벽 5줄 + 자이로이드 45 %",
    "리프트 마운트: 모터 볼트 머리 우물 Ø6 이 붐 구멍으로 열림 → 모터를 마운트에 먼저 체결한 뒤 붐에 끼움. 모터 구멍 장공 ±1.0 (parts.js 3 mm)",
    "리프트 마운트 냉각 구멍 4 → 2개 (±x, r 21), 판 아래 리브: y 방향 1개 + x 방향 2개(y ±16) — 붐 위로는 리브 못 내림",
    "방화벽 모터 볼트: 앞면 보스 Ø9×3.2 안에 카운터보어 Ø6×3.2 (판 5 에 바로 파면 1.8 남음) → M3×8",
    "방화벽 모터선 장공 중심 z 8.5 → 7.5 (아래 모터 볼트 보스와 겹침 방지)",
    "방화벽 롱저론 소켓 Ø4.2: 앞쪽 보스(x 783–795)에서 깊이 15, 뒷면 2 mm 남김. 축은 parts.js 대로 x 평행 — 실제 롱저론 목표점(682, ±39)까지는 약 8° 틀어짐 → 확인 필요",
]


# ------------------------------------------------------------------ 작은 도구
def one(shape, what=""):
    """불리언 결과에서 솔리드 하나만 꺼냄 (여러 개면 오류)"""
    sols = shape.solids() if hasattr(shape, "solids") else [shape]
    if len(sols) != 1:
        vols = [round(s.volume, 1) for s in sols]
        raise RuntimeError(f"{what}: 솔리드 {len(sols)}개 {vols}")
    return sols[0]


def xcyl(r, x0, x1, y, z):
    return Solid.make_cylinder(r, x1 - x0, Plane(origin=(x0, y, z), z_dir=(1, 0, 0)))


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def mirror_hw(hw: cl.HwLog) -> cl.HwLog:
    m = cl.HwLog()
    for it in hw.items:
        it2 = copy.deepcopy(it)
        it2["pos"][1] = -it2["pos"][1]
        it2["dir"][1] = -it2["dir"][1]
        m.items.append(it2)
    return m


def mirror_y(s):
    return s.mirror(Plane.XZ)


def bolt_len(L):
    """표준 M3 길이 중 L 이하 최대"""
    std = [5, 6, 8, 10, 12, 14, 16, 20, 25, 30, 35, 40]
    return max([v for v in std if v <= L + 1e-6] or [std[0]])


# ------------------------------------------------------------------ 붐 클램프 공통
def clamp_bodies(xc, yc, zc, L, Ro, eo_out, z_ear_lo, z_top):
    """(위 본체용 덩어리, 캡) — 원통 Ro + 귀 상자. 위 = z ≥ zc, 캡 = z ≤ zc - gap"""
    ring = xcyl(Ro, xc - L / 2, xc + L / 2, yc, zc)
    ear = box(xc - L / 2, xc + L / 2, yc - eo_out, yc + eo_out, z_ear_lo, z_top)
    full = ring.fuse(ear)
    upper = full.intersect(box(xc - L, xc + L, yc - 3 * eo_out, yc + 3 * eo_out, zc, z_top + 50))
    cap = full.intersect(box(xc - L, xc + L, yc - 3 * eo_out, yc + 3 * eo_out, zc - 3 * Ro, zc - CLAMP_GAP))
    return one(upper, "clamp upper"), one(cap, "clamp cap")


def ear_bolts(body, cap, xs, yc, zc, z_cap_bot, hw_body, hw_cap, label, eoff=EOFF):
    """귀 볼트: 본체 쪽 인서트 (분할면에서 +z), 캡 쪽 Ø3.5 + 아래 카운터보어"""
    for bx in xs:
        for sg in (-1, 1):
            p = (bx, yc + sg * eoff, zc)
            body = body.cut(cl.insert_hole(p, (0, 0, 1), log=hw_body, label=f"M3 insert ({label})"))
            cap = cap.cut(cl.clearance_hole((bx, yc + sg * eoff, z_cap_bot), (0, 0, 1),
                                            length=(zc - CLAMP_GAP) - z_cap_bot, log=hw_cap, label=f"M3x8 SHCS ({label})"))
    return one(body, "ear body"), one(cap, "ear cap")


# ------------------------------------------------------------------ P1 노드블록
def node_block(g):
    """오른쪽 노드블록 + 캡 2개. 반환 (block, [cap_front, cap_rear], hw_block, [hw_caps], info)"""
    W, B, S = g.wing, g.boom, g.spar
    n, J = g.K.node, g.K.join
    yb, bz = W.yb, B.z
    hw = cl.HwLog()
    hwc = [cl.HwLog(), cl.HwLog()]

    # 외형: 실제 주익 로프트 ∩ x 553..675
    wing = cl.wing_segment(g, n.yIn, n.yOut)
    blk = one(wing.intersect(box(n.xB0, n.xB1, n.yIn - 1, n.yOut + 1, -200, 400)), "node outer")

    # 붐 클램프 (위쪽은 블록에 결합, 아래 캡 따로)
    eo_out = EOFF + 4.5
    caps = []
    for k, xc in enumerate(n.clampX):
        x0, x1 = xc - n.cL / 2, xc + n.cL / 2
        lo_max = 0.0
        for yy in (yb - eo_out, yb, yb + eo_out):
            _, lo = g.wing_surf(yy)
            lo_max = max(lo_max, max(lo(x0 + (x1 - x0) * i / 10) for i in range(11)))
        upper, cap = clamp_bodies(xc, yb, bz, n.cL, n.Ro, eo_out, bz - n.eT, lo_max + 2.0)
        blk = one(blk.fuse(upper), "node+clamp")
        caps.append(cap)

    # 붐 구멍 (블록 + 캡 모두)
    boom_cut = cl.bore((n.xB0 - 1, yb, bz), (1, 0, 0), n.xB1 - n.xB0 + 2, B.OD)
    blk = one(blk.cut(boom_cut), "node boom bore")
    caps = [one(c.cut(boom_cut), "cap bore") for c in caps]
    hw.add("bore", (n.xB0, yb, bz), (1, 0, 0), label=f"boom Ø{B.OD} clamp", d=B.OD + cl.BORE_CLR, length=n.cL)

    # 귀 볼트
    for k, xc in enumerate(n.clampX):
        blk, caps[k] = ear_bolts(blk, caps[k], [xc], yb, bz, bz - n.eT, hw, hwc[k], "boom clamp")

    td = (1, 0, 0)      # 출력: 앞면(x 최소) 베드 → +x 가 위 → 수평 구멍 지붕은 +x
    # 중앙 주스파 소켓 (수평, 안쪽 면에서)
    blk = blk.cut(cl.bore((n.xT, n.yIn, n.zT), (0, 1, 0), n.insC, S.centre.D, teardrop_up=td, log=hw,
                          label=f"centre spar Ø{S.centre.D} socket (slip fit, M3 cross-bolt, no glue)"))
    # 외측 주스파 소켓 (2° 위로 — 바깥 면에서 안쪽-아래로)
    t = math.tan(W.dih * D2R)
    dO = Vector(0, -1, -t).normalized()
    pO = Vector(n.xT, n.yOut, g.z_tube(n.yOut))
    blk = blk.cut(cl.bore(pO, dO, n.insO, S.outer.D, teardrop_up=td, log=hw,
                          label=f"outer spar Ø{S.outer.D} socket 2° (slip fit)"))
    # 뒤봉 소켓: 안쪽 수평, 바깥쪽 외측 패널 뒤봉 축 (2°)
    def mid(y, x):
        u, l = g.wing_surf(y)
        return (u(x) + l(x)) / 2
    zRi = mid(yb, n.xR)
    blk = blk.cut(cl.bore((n.xR, n.yIn, zRi), (0, 1, 0), n.insR, S.rearRod, teardrop_up=td, log=hw,
                          label=f"rear rod Ø{S.rearRod} inner socket"))
    yE = J.yRodEnd
    ym = (n.yOut + yE) / 2                       # 외측 뒤봉 구간 가운데
    slope = t                                    # 주 스파와 평행 (끼움 방향이 같아야 함)
    pR = Vector(n.xR, n.yOut, mid(ym, n.xR) + slope * (n.yOut - ym))
    dR = Vector(0, -1, -slope).normalized()
    blk = blk.cut(cl.bore(pR, dR, n.insR, S.rearRod, teardrop_up=td, log=hw,
                          label=f"rear rod Ø{S.rearRod} outer socket (slope {math.degrees(math.atan(slope)):.2f}°)"))

    # 배선 통로: y 관통 Ø dPass + 아래에서 Ø8 수직
    blk = blk.cut(cl.bore((n.xW, n.yIn - 1, n.zW), (0, 1, 0), n.yOut - n.yIn + 2, n.dPass, clearance=0, teardrop_up=td))
    blk = blk.cut(Solid.make_cylinder(n.dWv / 2, n.zW - (bz - 20), Plane(origin=(n.xW, n.yWv, bz - 20))))
    hw.add("wire", (n.xW, n.yIn, n.zW), (0, 1, 0), label=f"wire pass Ø{n.dPass} (y) + Ø{n.dWv} up at y {n.yWv}")

    # 외측 패널 고정 M3 2개 (개정 5): x xTube, y RET_YS, 외측 스파를 수직으로 관통 (스파 Ø3.2 드릴).
    #  머리는 아랫면 깊은 카운터보어 Ø6 안 (아랫면 매끈), 인서트는 윗면에서 아래로 압입 → 나사 끝이 인서트 위 0.5 아래.
    ret = []
    for yy in RET_YS + (CTR_Y,):
        up, lo = g.wing_surf(yy)
        zt, zb = up(n.xT), lo(n.xT)
        tip = zt - 0.5                                   # 나사 끝 (인서트 거의 끝까지 물림)
        seat = tip - RET_L                               # 머리 받침면
        cb = seat - zb                                   # 카운터보어 깊이 (머리 3 + 여유)
        assert cb >= cl.CBORE_DEPTH, (yy, cb)
        zs = g.z_tube(yy)
        rs = (S.centre.D if yy < n.web0 else S.outer.D) / 2 + 0.5
        assert seat < zs - rs and zt - cl.INSERT_DEPTH > zs + rs, ("retention vs spar", yy)
        blk = blk.cut(cl.clearance_hole((n.xT, yy, zb), (0, 0, 1), length=zt - zb - 1.0, cb_depth=cb, log=hw,
                                        label=f"M3x{RET_L} SHCS " + ("centre-spar cross-bolt" if yy == CTR_Y else "outer-panel retention") + ", head recessed below (drill spar Ø3.2)"))
        blk = blk.cut(cl.insert_hole((n.xT, yy, zt), (0, 0, -1), log=hw, label="M3 insert (retention, pressed from top, flush)"))
        ret.append({"x": n.xT, "y": yy, "z_top": round(zt, 2), "z_bot": round(zb, 2), "cbore_depth": round(cb, 2),
                    "screw": f"M3x{RET_L}", "spar_hole_z": round(zs, 2)})
    # (통합 수정) 외측 패널 뿌리 리브 M3×10 2개 → 바깥면 y=yOut 인서트 (−y 방향, z = 그 단면 캠버 중간)
    face = []
    for xf in FACE_X:
        zf = mid(n.yOut, xf)
        blk = blk.cut(cl.insert_hole((xf, n.yOut, zf), (0, -1, 0), log=hw, label="M3 insert (outer panel root, M3x10 from wing rib)"))
        blk = blk.cut(Solid.make_cylinder(cl.SCREW_D / 2, 10.0, Plane(origin=(xf, n.yOut, zf), z_dir=(0, -1, 0))))
        face.append([xf, n.yOut, round(zf, 2)])
    blk = one(blk, "node final")
    info = {"ret": ret, "face_inserts": face,
            "outer_spar_axis": {"p_entry": [round(v, 2) for v in pO], "dir": [round(v, 4) for v in dO]},
            "rear_outer_axis": {"p_entry": [round(v, 2) for v in pR], "dir": [round(v, 4) for v in dR], "slope_deg": round(math.degrees(math.atan(slope)), 3)},
            "rear_inner_z": round(zRi, 2)}
    # 인서트 벽 검사
    ins_ok = all(cl.insert_wall_ok(blk, it["pos"], it["dir"])
                 for it in hw.items if it["kind"] == "insert")
    info["insert_wall_ok"] = ins_ok
    return blk, caps, hw, hwc, info


# ------------------------------------------------------------------ P5 리프트 모터 마운트
def lift_mount(g, xc, side):
    """side +1 = 오른쪽 붐(y +300), −1 = 왼쪽. 반환 (body, cap, hw_body, hw_cap, info)"""
    B, L, m = g.boom, g.lift, g.K.mot
    yc, bz = side * g.wing.yb, B.z
    hw, hwc = cl.HwLog(), cl.HwLog()
    eo_out = EOFF_M + m.eW
    tilt = -m.tilt * side                         # Rot X 각 (+y 쪽 붐은 법선이 +y 로)
    plate_loc = Location((xc, yc, m.zTop)) * Rot(tilt, 0, 0)
    nrm = Vector(0, -math.sin(tilt * D2R), math.cos(tilt * D2R))   # Rx(tilt)·ez

    upper, cap = clamp_bodies(xc, yc, bz, m.cL, m.Ro, eo_out, bz - m.eT, bz + EAR_UP)
    # 받침(사다리꼴) — 귀 위에서 판 아래까지
    ped_top = m.zTop - m.tP + 1.0
    sk = Plane.YZ.offset(xc - m.cL / 2) * Polygon(
        (yc - eo_out, bz), (yc + eo_out, bz), (yc + eo_out, bz + EAR_UP), (yc + m.Ro * 0.7, ped_top),
        (yc - m.Ro * 0.7, ped_top), (yc - eo_out, bz + EAR_UP), align=None)
    ped = extrude(sk, m.cL)
    body = one(upper.fuse(ped.solids()[0]), "mount ped")
    # 모터판 + 리브 (판 좌표계)
    plate = plate_loc * Pos(0, 0, -m.tP / 2) * Box(m.mpl, m.mpl, m.tP)
    rib_h = 8.0
    ribs = [plate_loc * Pos(0, 0, -m.tP - rib_h / 2 + 0.5) * Box(3, m.mpl, rib_h + 1)]
    ribs += [plate_loc * Pos(0, sg * 16, -m.tP - rib_h / 2 + 0.5) * Box(m.mpl, 3, rib_h + 1) for sg in (-1, 1)]
    for s in [plate] + ribs:
        body = one(body.fuse(s), "mount plate/ribs")
    # 붐 구멍
    boom_cut = cl.bore((xc - m.mpl, yc, bz), (1, 0, 0), 2 * m.mpl, B.OD)
    body = one(body.cut(boom_cut), "mount bore")
    cap = one(cap.cut(boom_cut), "mount cap bore")
    hw.add("bore", (xc - m.cL / 2, yc, bz), (1, 0, 0), label=f"boom Ø{B.OD} clamp", d=B.OD + cl.BORE_CLR, length=m.cL)
    # 귀 볼트 4개 (x ± (cL/2-6))
    bxs = [xc - (m.cL / 2 - 6), xc + (m.cL / 2 - 6)]
    body, cap = ear_bolts(body, cap, bxs, yc, bz, bz - m.eT, hw, hwc, "lift clamp", eoff=EOFF_M)
    # 회전방지 관통볼트 (y 방향, 분할면 높이, 머리는 바깥쪽)
    p_out = (xc, yc + side * eo_out, bz)
    rot_cut = cl.clearance_hole(p_out, (0, -side, 0), length=2 * eo_out, log=hw,
                                label="M3x40 anti-rotation through-bolt + nyloc (boom Ø3.2)")
    body = one(body.cut(rot_cut), "mount antirot")
    cap = one(cap.cut(rot_cut), "cap antirot")
    # 모터 구멍: Ø25 원 위 4개를 45° 돌려, 반지름 방향 장공 3 + 판 아래 머리 우물 Ø6
    pr = m.pat.pr
    for p in m.pat.pts:
        u, v = (p[0] + p[1]) / math.sqrt(2), (p[1] - p[0]) / math.sqrt(2)
        a = math.atan2(v, u)
        cu, sv = math.cos(a), math.sin(a)
        for r in (pr - SLOT_M, pr - SLOT_M / 2, pr, pr + SLOT_M / 2, pr + SLOT_M):
            lp = plate_loc * Pos(r * cu, r * sv, 0)
            pos = lp.position
            body = body.cut(Solid.make_cylinder(cl.SCREW_D / 2, m.tP + 1, Plane(origin=pos + nrm * 0.5, z_dir=-nrm)))
            body = body.cut(Solid.make_cylinder(cl.CBORE_D / 2, 14, Plane(origin=pos - nrm * m.tP, z_dir=-nrm)))
        body = one(body, "motor holes")
        c = (plate_loc * Pos(pr * cu, pr * sv, 0)).position
        hw.add("screw", c, -nrm, label=f"M3x{m.Lmot} motor screw (from below, radial slot ±1.0)", d=cl.SCREW_D,
               length=m.tP, counterbore=None)
    # 가운데 Ø dCtr (판 두께만), 냉각 2개
    body = body.cut(Solid.make_cylinder(m.dCtr / 2, m.tP + 0.5, Plane(origin=plate_loc.position + nrm * 0.5, z_dir=-nrm)))
    for sx in (-1, 1):
        q = (plate_loc * Pos(sx * 21, 0, 0)).position
        body = body.cut(Solid.make_cylinder(1.65, m.tP + 1, Plane(origin=q + nrm * 0.5, z_dir=-nrm)))
    body = one(body, "mount final")
    ins_ok = all(cl.insert_wall_ok(body, it["pos"], it["dir"]) for it in hw.items if it["kind"] == "insert")
    info = {"x": xc, "y": yc, "tilt_deg": m.tilt, "normal": [round(v, 4) for v in nrm], "plate_top_centre_z": m.zTop,
            "insert_wall_ok": ins_ok, "print_rot_x": 180 + m.tilt * side}
    return body, cap, hw, hwc, info


# ------------------------------------------------------------------ P6 방화벽
def firewall(g):
    f, F = g.K.fw, g.fus
    hw = cl.HwLog()
    zc, w, hh, rc = f.zc, f.w, f.hh, f.rc
    outer = lambda x0, L, off=0.0: extrude(Plane.YZ.offset(x0) * (Pos(0, zc) *
                                           RectangleRounded(2 * (w - off), 2 * (hh - off), rc - off)), L)
    plate = outer(f.x0, f.t).solids()[0]
    lip = outer(f.x0 - f.lip, f.lip).solids()[0].cut(outer(f.x0 - f.lip - 1, f.lip + 2, f.lipT).solids()[0])
    body = one(plate.fuse(lip), "fw plate+lip")
    prism = outer(f.x0 - 20, f.t + 20).solids()[0]           # 바깥 윤곽 (보스 자르기용)

    # 반경방향 인서트 보스 4개
    xs = f.x0 - f.lip / 2

    def y_surf(z):
        dz = abs(z - zc) - (hh - rc)
        return w if dz <= 0 else (w - rc) + math.sqrt(max(0.0, rc * rc - dz * dz))
    rad = []
    for (sy, zz) in [(1, p[1]) for p in f.scr if p[0] > 0] + [(-1, p[1]) for p in f.scr if p[0] < 0]:
        ys = sy * y_surf(zz)
        boss = Solid.make_cylinder(4.0, 8.2, Plane(origin=(xs, ys + sy * 0.5, zz), z_dir=(0, -sy, 0)))
        body = one(body.fuse(boss.intersect(prism).solids()[0]), "fw boss")
        rad.append(((xs, ys, zz), (0, -sy, 0)))
    for p, d in rad:
        body = body.cut(cl.insert_hole(p, d, log=hw, label=f"M3 insert (radial, M3x{f.Lrad} from fuselage skin)"))
    # 롱저론 소켓 보스 + Ø4.2 깊이 15 (앞에서)
    x_rod0 = f.x0 - 12
    for (ry, rz) in f.rods:
        body = one(body.fuse(xcyl(4.0, x_rod0, f.x0 + 0.5, ry, rz)), "rod boss")
        body = body.cut(cl.bore((x_rod0, ry, rz), (1, 0, 0), 15, 4.0, log=hw, label="longeron Ø4 socket depth 15"))
    # 모터 볼트: 앞면 보스 Ø9×3.2 + 카운터보어 Ø6×3.2 + Ø3.5
    hb = cl.CBORE_DEPTH
    for p in f.pat.pts:
        body = one(body.fuse(xcyl(4.5, f.x0 - hb, f.x0 + 0.5, p[0], zc + p[1])), "fw bolt boss")
    for p in f.pat.pts:
        body = body.cut(cl.clearance_hole((f.x0 - hb, p[0], zc + p[1]), (1, 0, 0), length=f.t + hb, log=hw,
                                          label="M3x8 pusher motor screw (head front)"))
    # 가운데 구멍, 모터선 장공 18×8
    body = body.cut(xcyl(f.dCtr / 2, f.x0 - hb - 1, f.x1 + 1, 0, zc))
    wz = f.wireZ - 1.0
    slot = xcyl(4, f.x0 - 1, f.x1 + 1, -5, wz).fuse(xcyl(4, f.x0 - 1, f.x1 + 1, 5, wz)).fuse(box(f.x0 - 1, f.x1 + 1, -5, 5, wz - 4, wz + 4))
    body = one(body.cut(slot), "fw final")
    hw.add("wire", (f.x1, 0, wz), (-1, 0, 0), label="motor wire slot 18x8")
    ins_ok = all(cl.insert_wall_ok(body, it["pos"], it["dir"]) for it in hw.items if it["kind"] == "insert")
    return body, hw, {"insert_wall_ok": ins_ok, "wire_slot_z": wz}


# ------------------------------------------------------------------ 참조 솔리드
def refs(g):
    W, B, S, n, J = g.wing, g.boom, g.spar, g.K.node, g.K.join
    t = math.tan(W.dih * D2R)
    out = {}
    for sd, nm in ((1, "R"), (-1, "L")):
        out[f"nodes_ref_boom_{nm}"] = cl.ref_tube((B.x0, sd * B.y, B.z), (B.x1, sd * B.y, B.z), B.OD, B.ID)
        y0, y1 = n.web1, S.yEnd
        out[f"nodes_ref_outer_spar_{nm}"] = cl.ref_tube((W.xTube, sd * y0, g.z_tube(y0)), (W.xTube, sd * y1, g.z_tube(y1)),
                                                        S.outer.D, S.outer.d)
    out["nodes_ref_centre_spar"] = cl.ref_tube((W.xTube, -S.LenC / 2, W.zTube0), (W.xTube, S.LenC / 2, W.zTube0),
                                               S.centre.D, S.centre.d)
    if not BUILD_LIFT_MOUNTS:
        for p in g.K.mot.pos:
            out[f"bought_lift_mount_{p.n}"] = bought_mount(g, p.x, 1 if p.y > 0 else -1)
    return out


def bought_mount(g, xc, side):
    """구입품 리프트 모터 마운트 외형 (참조용): 붐 클램프 블록 + 3° 바깥으로 기울인 모터판"""
    B, m, M = g.boom, g.K.mot, BOUGHT_MOUNT
    yc, bz = side * g.wing.yb, B.z
    tilt = -m.tilt * side
    blk = box(xc - M["clampL"] / 2, xc + M["clampL"] / 2, yc - M["clampW"] / 2, yc + M["clampW"] / 2,
              bz - M["clampW"] / 2, m.zTop - M["tPlate"] + 0.5)
    plate = Location((xc, yc, m.zTop)) * Rot(tilt, 0, 0) * Pos(0, 0, -M["tPlate"] / 2) * Box(M["plate"], M["plate"], M["tPlate"])
    s = one(blk.fuse(plate), "bought mount")
    s = one(s.cut(xcyl((B.OD + 0.1) / 2, xc - 40, xc + 40, yc, bz)), "bought mount bore")
    return s


# ------------------------------------------------------------------ build
_INFO: dict = {}


def build(g=None):
    """{이름: Solid} — 출력 파트만 (참조 솔리드 제외). 부가 정보는 parts_nodes._INFO"""
    g = g or geom.load()
    parts, hws = {}, {}
    blk, caps, hw, hwc, ninfo = node_block(g)
    parts["node_block_R"], hws["node_block_R"] = blk, hw
    parts["node_block_L"], hws["node_block_L"] = one(mirror_y(blk)), mirror_hw(hw)
    for k, tag in enumerate(("front", "rear")):
        parts[f"node_cap_{tag}_R"], hws[f"node_cap_{tag}_R"] = caps[k], hwc[k]
        parts[f"node_cap_{tag}_L"], hws[f"node_cap_{tag}_L"] = one(mirror_y(caps[k])), mirror_hw(hwc[k])
    _INFO["node"] = ninfo
    _INFO["mount"] = {}
    if BUILD_LIFT_MOUNTS:                    # 기본 False: 리프트 모터 마운트는 구입품 (refs 의 bought_lift_mount_*)
        for p in g.K.mot.pos:
            side = 1 if p.y > 0 else -1
            body, cap, h1, h2, minfo = lift_mount(g, p.x, side)
            nm = p.n
            parts[f"lift_mount_{nm}"], hws[f"lift_mount_{nm}"] = body, h1
            parts[f"lift_cap_{nm}"], hws[f"lift_cap_{nm}"] = cap, h2
            minfo.update({"name": p.n, "where": p.s, "rot": p.r})
            _INFO["mount"][nm] = minfo
    _INFO["fw"] = None
    if BUILD_FIREWALL:
        fw, fhw, finfo = firewall(g)
        parts["firewall"], hws["firewall"] = fw, fhw
        _INFO["fw"] = finfo
    _INFO["hw"] = hws
    return parts


# ------------------------------------------------------------------ 그림
def render(parts: dict, refs_: dict, path, views, title=""):
    import matplotlib
    matplotlib.use("Agg")
    matplotlib.rcParams["font.family"] = "Malgun Gothic"
    matplotlib.rcParams["axes.unicode_minus"] = False
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    import numpy as np

    n = len(views)
    fig = plt.figure(figsize=(6.5 * n, 6.5))
    light = np.array([0.4, -0.5, 0.75])
    light /= np.linalg.norm(light)
    for i, (sel, elev, azim, vt) in enumerate(views):
        ax = fig.add_subplot(1, n, i + 1, projection="3d")
        allv = []
        for name, (shape, color) in sel.items():
            vs, tris = shape.tessellate(0.15, 0.3)
            V = np.array([[v.X, v.Y, v.Z] for v in vs])
            T = np.array(tris)
            P = V[T]
            nr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
            nr /= (np.linalg.norm(nr, axis=1)[:, None] + 1e-12)
            sh = 0.35 + 0.65 * np.abs(nr @ light)
            base = np.array(matplotlib.colors.to_rgb(color))
            fc = np.clip(base[None, :] * sh[:, None], 0, 1)
            pc = Poly3DCollection(P, facecolors=fc, edgecolors="none", alpha=1.0 if not name.startswith("ref") else 0.35)
            ax.add_collection3d(pc)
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
    fig.savefig(path, dpi=110)
    plt.close(fig)


# ------------------------------------------------------------------ main
def main():
    import json
    import time
    from OCP.BRep import BRep_Tool
    t0 = time.time()
    g = geom.load()
    parts = build(g)
    hws = _INFO["hw"]
    rf = refs(g)
    print(f"build {time.time() - t0:.1f}s, {len(parts)} parts")

    mat = {"node": "PLA", "lift": "PLA", "fire": "PLA"}   # 100 % PLA (사용자 요청)
    rows, bad = [], []
    for name, s in parts.items():
        key = name.split("_")[0]
        material = {"node": mat["node"], "lift": mat["lift"], "firewall": mat["fire"]}[key]
        fb = cl.fits_bed(s)
        valid = s.is_valid and len(s.solids()) == 1 and s.volume > 0
        closed = all(BRep_Tool.IsClosed_s(sh.wrapped) for sh in s.shells())
        # 출력 방향
        if name.startswith("node_block"):
            o, note = "X", "앞면(x 최소, 평면)을 베드에, +x 위 — y 방향 구멍은 +x 티어드롭"
        elif name.startswith("node_cap") or name.startswith("lift_cap"):
            o, note = Rot(180, 0, 0), "분할면(윗면)을 베드에 — 카운터보어 위쪽"
        elif name.startswith("lift_mount"):
            o = Rot(_INFO["mount"][name.split("_")[-1]]["print_rot_x"], 0, 0)
            note = "모터판 윗면을 베드에 (3° 보정해 평평하게) — 반원 붐 홈이 위로 열림"
        else:
            o, note = Rot(0, 90, 0), "뒷면(x 800, 모터면)을 베드에 — 턱·보스 위로"
        meta = {"source": "modules/parts.js " + ("P1 K.node" if key == "node" else "P5 K.mot" if key == "lift" else "P6 K.fw"),
                "construction_choice": "솔리드 하중 파트, 일반 PLA (벽 5줄 + 채움 45 % 자이로이드 — PA-CF 대신 PLA 라 벽·채움을 올림, fill 0.5 로 질량 추정). PLA 는 55 °C 근처에서 물러지므로 뙤약볕 차 안 보관 금지",
                "print_note": note, "deviations": DEVIATIONS}
        if key == "node":
            meta["node_info"] = _INFO["node"]
        if key == "lift":
            meta["mount_info"] = _INFO["mount"][name.split("_")[-1]]
        if key == "firewall":
            meta["fw_info"] = _INFO["fw"]
        e = cl.export_part(s, name, material, orientation=o, construction="solid", fill=0.5, hw=hws[name], meta=meta)
        ok = valid and closed and fb["ok"] and e["fits_bed"]
        if not ok:
            bad.append(name)
        rows.append((name, material, e["bbox_print"], e["bbox_datum"]["size"], e["est_mass_g"], e["hardware"], valid, closed, fb["ok"], e["fits_bed"]))
    if not BUILD_FIREWALL:                       # 예전에 내보낸 방화벽 정리 (fus_firewall 사용)
        cl.remove_from_manifest("firewall")
        for f in (cl.STL_DIR / "firewall.stl", cl.STEP_DIR / "firewall.step", cl.OUT_DIR / "img" / "nodes_firewall.png"):
            f.unlink(missing_ok=True)
    if not BUILD_LIFT_MOUNTS:                    # 예전에 내보낸 출력용 리프트 마운트 정리 (구입품으로 바뀜)
        for k in [f"lift_{t}_{p.n}" for p in g.K.mot.pos for t in ("mount", "cap")]:
            cl.remove_from_manifest(k)
            for f in (cl.STL_DIR / f"{k}.stl", cl.STEP_DIR / f"{k}.step"):
                f.unlink(missing_ok=True)
        (cl.OUT_DIR / "img" / "nodes_mount.png").unlink(missing_ok=True)
    for nm, s in rf.items():
        if nm.startswith("bought_"):
            cl.export_ref(s, nm, BOUGHT_MOUNT["what"] + f" — {nm[-2:]} (x {s.bounding_box().center().X:.0f}, 3° 바깥 기울임)",
                          meta={"kind": "bought", "mass_g": BOUGHT_MOUNT["g"], "module": "nodes"})
            continue
        what = "Ø20×18 붐" if "boom" in nm else "카본 스파"
        cl.export_ref(s, nm, what)

    for r in rows:
        print(f"{r[0]:18s} {r[1]:5s} print {r[2]} datum {r[3]} {r[4]:6.1f} g valid={r[6]} closed={r[7]} fits={r[8]}/{r[9]} hw={r[5]}")
    print("node info", json.dumps({k: v for k, v in _INFO["node"].items()}, ensure_ascii=False))
    print("fw info", _INFO["fw"])
    print("mount insert walls", {k: v["insert_wall_ok"] for k, v in _INFO["mount"].items()})
    print("FAIL:" if bad else "ALL OK", bad)

    # 그림
    img = cl.OUT_DIR / "img"
    P = parts
    C1, C2, C3, CR = "#3b6fb6", "#d08a2c", "#7a4fa8", "#555555"
    render({"node_block_R": (P["node_block_R"], C1), "node_cap_front_R": (P["node_cap_front_R"], C2),
            "node_cap_rear_R": (P["node_cap_rear_R"], C2)}, rf, img / "nodes_block.png",
           [({"node_block_R": (P["node_block_R"], C1), "cf": (P["node_cap_front_R"], C2), "cr": (P["node_cap_rear_R"], C2)}, 20, -60, "오른쪽 노드블록 + 캡 (앞-아래에서)"),
            ({"node_block_R": (P["node_block_R"], C1), "cf": (P["node_cap_front_R"], C2), "cr": (P["node_cap_rear_R"], C2)}, -25, 50, "아래-뒤에서"),
            ({"node_block_R": (P["node_block_R"], C1)}, 0, 0, "옆 (y 방향으로 봄): 소켓·통로")],
           "node_block_R")
    if "lift_mount_M1" in P:
      render({}, rf, img / "nodes_mount.png",
           [({"m": (P["lift_mount_M1"], C1), "c": (P["lift_cap_M1"], C2)}, 25, -55, "리프트 마운트 M1 (오른쪽 앞)"),
            ({"m": (P["lift_mount_M1"], C1), "c": (P["lift_cap_M1"], C2)}, 0, 0, "앞에서 (x 축 방향): 3° 바깥 기울임"),
            ({"m": (P["lift_mount_M1"], C1)}, -60, -30, "아래에서: 리브·머리 우물")],
           "lift_mount_M1")
    if "firewall" in P:
      render({}, rf, img / "nodes_firewall.png",
           [({"f": (P["firewall"], C3)}, 20, -150, "방화벽 앞(동체 안)쪽"),
            ({"f": (P["firewall"], C3)}, 10, 20, "방화벽 뒤(모터)쪽")], "firewall")
    asm = {k: (v, C1 if "block" in k or "mount" in k else C2 if "cap" in k else C3) for k, v in P.items()}
    asm.update({k: (v, CR) for k, v in rf.items()})
    render({}, rf, img / "nodes_assembly.png", [(asm, 30, -60, "조립 위치 (기체 좌표, 참조 = 회색)")], "assembly")
    print(f"done {time.time() - t0:.1f}s")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
