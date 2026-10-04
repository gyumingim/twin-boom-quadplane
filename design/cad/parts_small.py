"""parts_small.py — 작은 출력 파트 (build123d 0.11, Fusion/MCP 안 씀) — 개정판: 100 % PLA · 나사 체결 · 단순화

  랜딩기어 발 : gear_foot ×4 (앞·뒤 아치 다리 끝, 같은 파트 4개 — 왼쪽은 z 축 180° 돌려 씀)
                카본판 끝을 홈에 끼우고 M3×16 1개 (아래·바깥 면 카운터보어 → 위 인서트), 카본판에 Ø3.2 구멍
  보조익 혼   : horn_ail ×2 (같은 파트) — 받침판 6.5 에 M3×10 2개 (카운터보어) → 보조익 아랫면 인서트

  빠진 것 (개정): 짐벌 마운트판·받침 블록 (탑재 카메라 없음), GPS 마스트 받침·GPS 판·Ø6 마스트 (GPS 는
  중앙날개 윗면에 Dual Lock — 파트 2 + 카본 1 종 줄임), 승강타·방향타 혼 (parts_tail 조종면에 일체),
  TPU 발 → PLA, 배터리·FC·해치·기어 하드포인트 (parts_fuselage 가 만듦).

치수 출처: geom.load() → computeDesign / partsDerive(K).  좌표: x 코 끝 +뒤, y +오른쪽, z +위, mm.
M3 인서트 Ø4.2 (1×45° 챔퍼, 깊이 6.7, 벽 ≥1.6), 통과 Ø3.5, 카운터보어 Ø6.0×3.2 (cadlib). 출력 한계 240³ (축 정렬).

실행:  python parts_small.py          → out/stl, out/step, out/manifest.json, out/img/tail_small_*.png
       python parts_small.py --noimg
"""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path

CAD_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(CAD_DIR))

import geom                      # noqa: E402
import cadlib as C               # noqa: E402
from build123d import Face, Location, Plane, Solid, Vector, Wire  # noqa: E402

IMG_DIR = C.OUT_DIR / "img"
PRINT_LIM = 240.0
HORN_T = 2.5              # 혼 팔 두께
HORN_BASE_T = 6.5         # 혼 받침판 두께 = 카운터보어 3.2 + 3.3 (M3×10 → 인서트 6.7 물림)
HORN_HOLE = 1.6           # 푸시로드 Ø1.5 Z벤드 / M2 클레비스
FOOT_SCREW_U = 22.0       # 발 나사: 카본판 끝에서 22 mm (카본판 Ø3.2 구멍 자리)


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


class Ctx:
    def __init__(self, g):
        self.g, self.K, self.tF = g, g.K, float(g.K.tF)
        self.warn: list[str] = []

    def z_floor(self, x, y, inset):
        f = self.g.fus_at(x)
        w, zt, zb = f.w - inset, f.zt - inset, f.zb + inset
        r = max(0.5, min(f.rc - inset, 0.98 * w, 0.98 * (zt - zb) / 2))
        yc, a = w - r, abs(y)
        return zb if a <= yc else zb + r - math.sqrt(max(0.0, r * r - (a - yc) ** 2))


# ====================================================================== 1. 랜딩기어 발
def gear_geom(c: Ctx):
    """아치 다리 끝 위치 · 각도 (동체 모듈 하드포인트/쐐기와 같은 계산)"""
    gr = c.K.gear
    out = []
    for i, ar in enumerate(gr.arch):
        x = ar.x
        x0, x1 = x - gr.hp.L / 2, x + gr.hp.L / 2
        z_strip_top = c.z_floor(x, 0, 0.0)
        if ar.wedge > 0:
            z_strip_top = min(c.z_floor(xx, 0, 0.0) for xx in (x0, x, x1)) - 3.0 + 1.0
        zc = z_strip_top - gr.tG / 2
        E = (gr.track / 2, gr.zG + 5.0)
        A = (gr.wTop / 2, zc)
        u = Vector(0, A[0] - E[0], A[1] - E[1]).normalized()
        out.append(dict(tag="front" if i == 0 else "rear", x=x, zc=zc, z_strip_top=z_strip_top, E=E, A=A, u=u,
                        leg_len=math.hypot(A[0] - E[0], A[1] - E[1]),
                        angle=math.degrees(math.atan2(u.Z, -u.Y))))
    return out


def make_foot(c: Ctx, leg, hw: C.HwLog, slot_us=None):
    """다리 끝 국부 좌표 (u = 다리 방향 안쪽 위, n = 다리 법선 바깥 위, x) 로 만든 PLA 발 (+y 쪽)"""
    gr = c.K.gear
    x = leg["x"]
    E = Vector(x, leg["E"][0], leg["E"][1])
    u = leg["u"]
    n = Vector(0, -u.Z, u.Y)
    if n.Z < 0:
        n = -n
    xa = Vector(1, 0, 0)

    def L(a, b, n0, n1, w0, w1, uu=None):
        """국부 상자: u a..b, n n0..n1, x w0..w1"""
        uu = uu or u
        nn = Vector(0, -uu.Z, uu.Y)
        nn = nn if nn.Z > 0 else -nn
        pl = Plane(origin=E, x_dir=uu, z_dir=uu.cross(nn))
        # pl.y_dir = z_dir × x_dir
        sg = 1 if pl.y_dir.dot(nn) > 0 else -1
        zs = 1 if pl.z_dir.dot(xa) > 0 else -1
        n0_, n1_ = sorted((sg * n0, sg * n1))
        w0_, w1_ = sorted((zs * w0, zs * w1))
        return pl.location * box(a, b, n0_, n1_, w0_, w1_)

    hx = gr.wG / 2 + 3.0
    foot = L(-6, FOOT_SCREW_U + 9, -11, 10, -hx, hx)
    foot = one(foot & box(x - 50, x + 50, E.Y - 80, E.Y + 80, gr.zG, gr.zG + 200))          # 바닥 평평 (z = zG)
    try:
        foot = foot.fillet(2.0, [e for e in foot.edges() if abs(e.tangent_at(0.5).X) > 0.99])
    except Exception:
        c.warn.append("gear_foot: 모깎기 실패 (모서리 그대로)")
    slot = None
    for uu in (slot_us or [u]):                      # 앞·뒤 다리 각이 다르면 두 각의 홈을 합침 (나사가 눌러 고정)
        sl = L(-0.5, 60, -(gr.tG + 0.4) / 2, (gr.tG + 0.4) / 2, -(gr.wG + 0.4) / 2, (gr.wG + 0.4) / 2, uu)
        slot = sl if slot is None else slot.fuse(sl)
    foot = one(foot - slot)
    p_ins = E + u * FOOT_SCREW_U + n * 10.0
    p_scr = E + u * FOOT_SCREW_U - n * 11.0
    foot = foot - C.insert_hole(p_ins, -n, log=hw, label="M3 insert (발 위)")
    foot = foot - C.clearance_hole(p_scr, n, length=11.0 + (gr.tG + 0.4) / 2 + 0.5, log=hw,
                                   label="M3×16 발 고정 (아래·바깥 카운터보어, 카본판 Ø3.2 관통)")
    foot = one(foot)
    ok = C.insert_wall_ok(foot, p_ins, -n)
    return foot, ok


def build_gear(c: Ctx, parts: dict, refs: dict):
    gr = c.K.gear
    legs = gear_geom(c)
    for lg in legs:
        x, zc, u, E = lg["x"], lg["zc"], lg["u"], lg["E"]
        strips = [box(x - gr.wG / 2, x + gr.wG / 2, -gr.wTop / 2, gr.wTop / 2, zc - gr.tG / 2, zc + gr.tG / 2)]
        for s in (1, -1):
            e3 = Vector(x, s * E[0], E[1])
            us = Vector(0, s * u.Y, u.Z)
            pl = Plane(origin=e3, x_dir=us, z_dir=(1, 0, 0))
            strips.append(pl.location * Solid.make_box(lg["leg_len"], gr.tG, gr.wG,
                                                       Plane((0, -gr.tG / 2, -gr.wG / 2))))
        ref = strips[0]
        for s_ in strips[1:]:
            ref = ref.fuse(s_)
        refs[f"ref_gear_arch_{lg['tag']}"] = (ref, f"카본판 아치 {gr.wG}×{gr.tG} (구입/가공품), 다리 끝에서 22 mm 에 Ø3.2 구멍")
    da = abs(legs[0]["angle"] - legs[1]["angle"])
    if da <= 4.0:            # 앞·뒤 다리 각이 4° 안 (발이 ±2° 기울어도 무방) → 같은 파트 (평균 각) 4개
        avg = dict(legs[0])
        a = math.radians((legs[0]["angle"] + legs[1]["angle"]) / 2)
        avg["u"] = Vector(0, -math.cos(a), math.sin(a))
        hw = C.HwLog()
        foot, ok = make_foot(c, avg, hw, slot_us=[l["u"] for l in legs])
        parts["gear_foot"] = dict(shape=foot, material="PLA", construction="solid", fill=0.6, hw=hw, orientation="Z", qty=4,
                                  meta={"what": "랜딩기어 발 ×4 (앞·뒤·좌·우 같은 파트, 왼쪽은 z 축 180° 돌림)",
                                        "leg_angle": [round(l["angle"], 1) for l in legs],
                                        "angle_used": round(math.degrees(a), 1), "insert_wall_ok": ok,
                                        "slot": f"{gr.wG + 0.4}×{gr.tG + 0.4}",
                                        "construction_choice": "PLA 벽 3 + 채움 40 %, 바닥 평평 (z = zG) 이 베드"})
    else:
        for lg in legs:
            hw = C.HwLog()
            foot, ok = make_foot(c, lg, hw)
            parts[f"gear_foot_{lg['tag']}"] = dict(shape=foot, material="PLA", construction="solid", fill=0.6, hw=hw,
                                                   orientation="Z", qty=2,
                                                   meta={"what": f"랜딩기어 발 ({lg['tag']}) ×2 (왼쪽은 z 축 180° 돌림)",
                                                         "leg_angle": round(lg["angle"], 1), "insert_wall_ok": ok})
    return {l["tag"]: dict(x=l["x"], z_strip_top=round(l["z_strip_top"], 2), leg_angle=round(l["angle"], 1),
                           leg_len=round(l["leg_len"], 1)) for l in legs}, round(da, 2)


# ====================================================================== 2. 보조익 혼 (나사 체결)
def build_horn_ail(c: Ctx, parts: dict):
    q = c.K.servo["ail"]
    h = float(q.hHorn)
    arc = [(3.5 * math.cos(math.pi * i / 12), h + 3 + 3.5 * math.sin(math.pi * i / 12)) for i in range(13)]
    poly = [(2.0, HORN_BASE_T - 0.5), (22.0, HORN_BASE_T - 0.5), (22.0, HORN_BASE_T + 1.5)] + arc + \
           [(-3.5, h - 3), (-1.0, h - 7)]
    arm = Solid.extrude(Face(Wire.make_polygon([(x, -HORN_T / 2, z) for x, z in poly], close=True)), (0, HORN_T, 0))
    base = box(2.0, 24.0, -8.5, 8.5, 0.0, HORN_BASE_T)
    hn = one(arm.fuse(base).clean())
    hw = C.HwLog()
    for dz in (-3.0, 0.0, 3.0):
        hn = hn - Plane(origin=(0, -5, h + dz), z_dir=(0, 1, 0)).location * Solid.make_cylinder(HORN_HOLE / 2, 10)
    hw.add("hole", (0, 0, h), (0, 1, 0), label=f"푸시로드 Ø{HORN_HOLE} ×3", d=HORN_HOLE)
    holes = [(13.0, 4.6), (13.0, -4.6)]
    for (x, y) in holes:
        hn = hn - C.clearance_hole((x, y, HORN_BASE_T), (0, 0, -1), length=HORN_BASE_T, log=hw,
                                   label="M3×10 혼 → 보조익 인서트")
    hn = one(hn)
    parts["horn_ail"] = dict(
        shape=hn, material="PLA", construction="solid", fill=1.0, hw=hw, orientation="Z", qty=2,
        meta={"what": "보조익 조종 혼 ×2 (같은 파트) — 국부 좌표 (x=0 힌지선, z=0 보조익 아랫면, 받침판 6.5)",
              "local_coords": True, "hole_height": h, "holes": [h - 3, h, h + 3],
              "screw_xy_from_hinge": holes, "servo": q.sp.n, "pushrod": f"Ø{q.rod} 강선, 길이 ≈ {q.Lp:.0f} + 30",
              "construction_choice": "PLA 100 % (받침판이 베드)",
              "interface_wing": "보조익 아랫면 (힌지에서 뒤로 13, 스팬 ±4.6) M3 인서트 2 (Ø4.2 깊이 6.7, 면에 수직) — 접착 홈 대신"})
    return holes


# ====================================================================== 조립 / 검사 / 그림
def build(g=None, **inputs) -> dict:
    g = g or geom.load(**inputs)
    c = Ctx(g)
    parts: dict = {}
    refs: dict = {}
    info = {}
    t0 = time.time()
    info["gear"], info["foot_angle_diff"] = build_gear(c, parts, refs)
    info["horn_ail_screws"] = build_horn_ail(c, parts)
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
    d = [round(bb.size.X, 2), round(bb.size.Y, 2), round(bb.size.Z, 2)]
    return {"valid": bool(s.is_valid), "n_solids": len(sols), "closed": closed, "fits": all(v <= PRINT_LIM for v in d),
            "dims": d, "vol": round(s.volume, 1)}


def _tri(shape, tol=0.15):
    vs, ts = shape.tessellate(tol, 0.3)
    return [(v.X, v.Y, v.Z) for v in vs], ts


def render(groups: dict, assembly: dict | None = None):
    """groups = {이미지이름: [(파트이름, shape), ...]} → out/img/small_<이름>.png (등각 투영, 음영)"""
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

    def draw(ax, items, title, elev=28, azim=-55, alpha=1.0):
        allv = []
        for nm, shp, col in items:
            v, t = _tri(shp)
            if not t:
                continue
            V = np.array(v)
            T = np.array(t)
            tri = V[T]
            n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            nn = np.linalg.norm(n, axis=1, keepdims=True)
            n = n / np.where(nn == 0, 1, nn)
            sh = 0.35 + 0.65 * np.abs(n @ light)
            base = np.array(matplotlib.colors.to_rgb(col))
            fc = np.clip(sh[:, None] * base[None, :], 0, 1)
            pc = Poly3DCollection(tri, facecolors=fc, edgecolors="none", alpha=alpha)
            ax.add_collection3d(pc)
            allv.append(V)
        if not allv:
            return
        A = np.vstack(allv)
        lo, hi = A.min(0), A.max(0)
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
        nc = min(3, n)
        nr = math.ceil(n / nc)
        fig = plt.figure(figsize=(4.2 * nc, 3.8 * nr), dpi=110)
        for i, (nm, shp) in enumerate(items):
            ax = fig.add_subplot(nr, nc, i + 1, projection="3d")
            bb = shp.bounding_box()
            draw(ax, [(nm, shp, cols[i % len(cols)])], f"{nm}\n{bb.size.X:.0f}×{bb.size.Y:.0f}×{bb.size.Z:.0f}")
        fig.tight_layout()
        p = IMG_DIR / f"tail_small_{gname}.png"
        fig.savefig(p)
        plt.close(fig)
        out.append(p)
    if assembly:
        fig = plt.figure(figsize=(15, 6.5), dpi=110)
        for k, (el, az, tt) in enumerate([(22, -60, "조립 (기체 좌표, 등각)"), (0, -90, "옆에서 (y 방향)")]):
            ax = fig.add_subplot(1, 2, k + 1, projection="3d")
            items = [(nm, s, col) for nm, (s, col) in assembly.items()]
            draw(ax, items, tt, elev=el, azim=az)
        fig.tight_layout()
        p = IMG_DIR / "tail_small_gear_assembly.png"
        fig.savefig(p)
        plt.close(fig)
        out.append(p)
    return out


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    noimg = "--noimg" in argv
    g = geom.load()
    parts = build(g)
    refs = parts.pop("_refs")
    info = parts.pop("_info")
    warn = parts.pop("_warn")
    report, bad = {}, []
    old = C._load_manifest()
    for sec in ("parts", "refs"):
        for nm, e in list(old.get(sec, {}).items()):
            mine = e.get("meta", {}).get("module") == "parts_small.py" or nm.startswith(
                ("gps_", "horn_", "gear_foot", "gimbal_", "ref_gps", "ref_gear_arch"))
            if mine and nm not in parts and nm not in refs:
                C.remove_from_manifest(nm)
                for f in (C.STL_DIR / f"{nm}.stl", C.STEP_DIR / f"{nm}.step", C.REF_DIR / f"{nm}.step"):
                    if f.exists():
                        f.unlink()
                print("  제거:", nm)
    for nm, p in parts.items():
        s = p["shape"]
        chk = check_part(nm, s)
        if not (chk["valid"] and chk["n_solids"] == 1 and chk["closed"] and chk["fits"]):
            bad.append((nm, chk))
        meta = dict(p.get("meta", {}), qty=p.get("qty", 1), module="parts_small.py")
        e = C.export_part(s, nm, p["material"], orientation=p.get("orientation", "Z"), rz=0.0,
                          construction=p["construction"], fill=p.get("fill"), hw=p.get("hw"), meta=meta,
                          bed=PRINT_LIM, margin=0.0)
        report[nm] = dict(chk, mat=p["material"], qty=meta["qty"], bbox_print=e["bbox_print"], mass=e["est_mass_g"],
                          hw=e["hardware"])
        if not e["fits_bed"]:
            bad.append((nm, {"export_fit": e["bbox_print"]}))
    for nm, (s, what) in refs.items():
        C.export_ref(s, nm, what, meta={"module": "parts_small.py"})
    print(f"\n작은 파트 {len(parts)}종 (만든 시간 {info['time_s']} s)")
    for nm, r in report.items():
        print(f"{nm:14s} {r['mat']:4s} x{r['qty']} dims {r['dims']} valid {r['valid']} closed {r['closed']} "
              f"fits {r['fits']} {r['mass']} g  {r['hw']}")
    print("참조:", {k: v[1] for k, v in refs.items()})
    print("정보:", info)
    if warn:
        print("경고:", *warn, sep="\n  ")
    print("실패:" if bad else "검사: 모든 파트 유효 · 닫힌 솔리드 1개 · 240³ 안 (축 정렬)", *bad, sep="\n  ")
    if not noimg:
        for f in IMG_DIR.glob("small_*.png"):
            f.unlink()
        groups = {"parts": [(n, parts[n]["shape"]) for n in parts]}
        asm = {}
        for n, p in parts.items():
            if n.startswith("gear_foot"):
                legs = info["gear"]
                for tag, lg in legs.items():
                    dx = lg["x"] - legs["front"]["x"]
                    asm[f"{n}_{tag}_R"] = (p["shape"].moved(Location((dx, 0, 0))), "#2563eb")
                    asm[f"{n}_{tag}_L"] = (p["shape"].moved(Location((dx, 0, 0))).mirror(Plane.XZ), "#2563eb")
        for n, (s, _w) in refs.items():
            asm[n] = (s, "#111111")
        imgs = render(groups, asm)
        print("그림:", *[str(p) for p in imgs], sep="\n  ")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
