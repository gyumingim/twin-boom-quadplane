# 넓은 해치 개념 (Mugin식: 기수 끝 ~ 날개 앞, 옆 이음선 어깨 아래) — 저장소는 읽기만, 결과는 이 폴더에만.
# 실행: python build_concept.py   (CPU, NURBS 커널 = parts_fus_shell 기본)
import sys, json, time, math
from pathlib import Path
sys.path.insert(0, r"C:\Users\a3162\Desktop\비행기\design\cad")
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import geom, cadlib as cl, fus_common as fc, parts_fus_shell as SH, iface_wing_fus as IF
from build123d import Plane, Solid, Vector, export_step, Compound

HERE = Path(__file__).resolve().parent
(HERE / "parts").mkdir(exist_ok=True)
t0 = time.time()
def log(*a):
    print(f"[{time.time() - t0:6.1f}s]", *a, flush=True)

g = geom.load(b=2050)
oml = SH.Oml(g)
T = oml.T
cuts = IF.fus_cuts(g)
XC0 = cuts[1]                      # 합친 중앙 조각 앞 414.21
XS = cuts[0]                       # 코 분할선 207.1
K = 0.15                           # 칼선 반쪽 (기존 HATCH_KERF)

# ---------------- 치수 (개념) ----------------
P = dict(
    z_seam=20.0,                   # 옆 이음선 z (어깨 끝 z ≈ 23~27 아래, 옆 평면 위쪽) — Mugin "어깨선 아래"
    x_rear=390.0,                  # 해치 뒤끝 = 날개 앞전 415 − 25 (Mugin 25~70), 중앙 조각 분할선 − 24 (JOINT_KEEPOUT 20 밖)
    x_split=XS,                    # 해치 두 장 경계 = 코 분할선 207.1 (U 커플러 링 바로 위)
    band_t=1.2, band_h=7.0,        # 해치 아래 가장자리 띠 (외피 안쪽 두께 1.2, 이음선 위 높이 7)
    rib_t=1.2, rib_d=3.5,          # 해치 리브 (지금 해치와 같음)
    tab_l=12.0, tab_t=1.2,         # 뒤 해치(B) 앞 혀: 앞 해치(A) 뒤끝 아래로 12 mm, 두께 1.4, 외피 안쪽 0.3 틈
    shelf_w=5.0, shelf_t=1.6,      # 동체 레일 턱 (겉면에서 안쪽 5, 두께 1.6)
    dbl_t=1.6, dbl_h=12.0, dbl_len=40.0,  # 덧벽은 나사 보스 둘레 x ±20 만 (전체 길이 덧벽은 무게 +21 g 이라 뺌)
    lip_t=1.2, lip_h=6.0,          # 동체 레일 세움턱 (해치 띠 안쪽 0.3 틈, 이음선 위 8) — 좌우 맞춤
    lip_x=(60.0, 384.0),
    scr_z=25.5, hp_d=11.0, hp_t=5.2, gap=0.3, boss=(12.0, 12.0, 8.0),
    scr_x_A=XS - fc.JOINT_KEEPOUT, # 187.1 (분할선 ±20 밖)
    scr_x_B=378.0,
    catch_x=(18.0, 30.0), tongue=(22.0, 40.0), tongue_y=12.0, tongue_z=(15.5, 18.0),
    rear_fl=(385.0, 393.0), rear_fl_t=1.6,
)
zs = P["z_seam"]

def safe(x, dirn):
    st = list(oml.grid())
    for _ in range(12):
        if all(abs(x - q) >= 1.0 for q in st):
            return x
        x += 0.5 * dirn
    return x

XA, XB = safe(1.0, -1), safe(P["rear_fl"][1] + 4.0, +1)
log("구간", XA, XB)
body = {}
def B(inset):
    k = round(inset, 3)
    if k not in body:
        body[k] = SH.k_body(oml, inset, XA, XB)
        log(f"  body inset {inset:.2f}")
    return body[k]

box = SH.k_box
add, sub, inter, vol = SH.k_add, SH.k_sub, SH.k_int, SH.k_volume

def _plane(O, n):
    n = Vector(*n).normalized(); xd = Vector(1, 0, 0); xd = (xd - n * xd.dot(n)).normalized()
    return Plane(origin=O, x_dir=xd, z_dir=n)
def _lbox(pl, x0, x1, y0, y1, z0, z1):
    return pl.location * Solid.make_box(x1 - x0, y1 - y0, z1 - z0, Plane((x0, y0, z0)))
def _lcyl(pl, d, z0, z1):
    return pl.location * Solid.make_cylinder(d / 2, z1 - z0, Plane((0, 0, z0)))

O = B(0.0); I_T = B(T)
hz0 = zs + K
xr = P["x_rear"]
# ---------------- 해치 (A 앞, B 뒤) ----------------
Hraw = inter(O, box(XA, xr - K, -200, 200, hz0, 250))
log("Hraw", round(vol(Hraw)))
xsA = [70.0, 110.0, 150.0]          # A 가로 리브 (나사 187 앞)
xsB = [250.0, 295.0, 340.0]         # B 가로 리브
I_rib = B(P["rib_d"]); I_band = B(T + P["band_t"])
R = []
for x in xsA + xsB:
    R.append(sub(box(x - P["rib_t"] / 2, x + P["rib_t"] / 2, -200, 200, hz0, 250), I_rib))
for (a, b) in ((40.0, XS - 14.0), (XS + 6.0, xr - 8.0)):
    R.append(sub(box(a, b, -P["rib_t"] / 2, P["rib_t"] / 2, hz0, 250), I_rib))      # 가운데 세로 리브
# 아래 가장자리 띠 (A: 앞 ~ 194.5, B: 207.25 ~ 384.5)
R.append(sub(box(XA, XS - P["tab_l"] - 0.6, -200, 200, hz0, zs + P["band_h"]), I_band))
R.append(sub(box(XS + K, P["rear_fl"][0] - 0.5, -200, 200, hz0, zs + P["band_h"]), I_band))
# 나사 패드 (해치 쪽) + 동체 쪽 보스·구멍
hw_h, hw_f = cl.HwLog(), cl.HwLog()
holes_h, bosses, ins_holes, lip_env, screws = [], [], [], [], []
for pan, x in (("A", P["scr_x_A"]), ("B", P["scr_x_B"])):
    for s in (1, -1):
        Os, t_, n = oml.frame_side(x, P["scr_z"], s)
        pl = _plane(Os, n)
        R.append(_lcyl(pl, P["hp_d"], -P["hp_t"], 1.0))
        sid = f"hatch{pan}-{'R' if s > 0 else 'L'}"
        holes_h.append(cl.clearance_hole(Os, -n, length=P["hp_t"], counterbore=True, log=hw_h, id=sid, screw_len=8,
                                         head_surface="hatch_side", label=f"M3×8 해치 {pan} 옆면 바깥에서 곧게"))
        bx, by, bz = P["boss"]
        d0 = P["hp_t"] + P["gap"]
        bosses.append((x, d0, bz, by))
        ip = Os - n * d0
        ins_holes.append(cl.insert_hole(ip, -n, log=hw_f, label=f"M3 인서트 레일 보스 해치 {pan}"))
        lip_env.append(_lcyl(pl, P["hp_d"] + 1.0, -d0 + 0.01, 1.5))
        screws.append({"id": sid, "panel": pan, "x": round(x, 1), "z": P["scr_z"], "side": s, "len": 8,
                       "pos": [round(v, 2) for v in Os], "dir_in": [round(-v, 3) for v in n]})
H = sub(Hraw, sub(I_T, *R))
H = sub(H, *holes_h)
log("H", round(vol(H)))
A = inter(H, box(XA, XS - K, -200, 200, hz0, 250))
Bp = inter(H, box(XS + K, xr, -200, 200, hz0, 250))
# B 앞 혀 (A 뒤끝 아래) + 이음
I_tab0, I_tab1 = B(T + 0.3), B(T + 0.3 + P["tab_t"])
tab = inter(sub(I_tab0, I_tab1), box(XS - P["tab_l"], XS + 4.0, -200, 200, hz0, 250))
con = inter(sub(B(T / 2), I_tab1), box(XS + K, XS + 4.0, -200, 200, hz0, 250))
Bp = add(Bp, tab, con)
# A 앞 혀 (코 걸이에 끼움) + 세로 판
ty, (tz0, tz1) = P["tongue_y"], P["tongue_z"]
tongue = box(P["tongue"][0], P["tongue"][1], -ty, ty, tz0, tz1)
web = inter(box(P["tongue"][1] - 2.4, P["tongue"][1], -ty, ty, tz0, 250), B(T / 2))     # 세로 판 두께 2.4 (혀 → 해치 외피)
A = add(A, tongue, web)
log("A", round(vol(A)), "B", round(vol(Bp)))

# ---------------- 동체 레일 (코 1·코 2 조각에 붙는 부분) ----------------
I_half = B(T / 2)
shelf = inter(sub(I_half, B(P["shelf_w"])), box(XA, xr + K, -200, 200, zs - K - P["shelf_t"], zs - K))
hl = P["dbl_len"] / 2
dbl = add(None, *[inter(sub(I_half, B(T + P["dbl_t"])), box(x - hl, x + hl, -200, 200, zs - K - P["dbl_h"], zs - K)) for x in (P["scr_x_A"], P["scr_x_B"])])
dbl = sub(dbl, box(XS - 15.0, XS + 15.0, -200, 200, -200, 250))          # U 커플러 링 · 이음 패드 자리 (링이 대신)
l0 = T + P["band_t"] + P["gap"]
lip = inter(sub(B(l0), B(l0 + P["lip_t"])), box(P["lip_x"][0], P["lip_x"][1], -200, 200, zs - K - 0.5, zs + P["lip_h"]))
lip = sub(lip, *lip_env)
# 뒤 턱 (B 뒤끝 아래, x 385–396)
I_fl = B(T + 0.3 + P["rear_fl_t"])
rfl = add(inter(sub(I_tab0, I_fl), box(P["rear_fl"][0], xr + K, -200, 200, zs - K - 0.5, 250)),
          inter(sub(I_half, I_fl), box(xr + K, P["rear_fl"][1], -200, 200, zs - K - 0.5, 250)))
# 코 걸이 (A 혀가 들어가는 슬롯)
cx0, cx1 = P["catch_x"]
catch = inter(box(cx0, cx1, -ty - 5.0, ty + 5.0, tz0 - 2.5, zs - K), I_half)
catch = sub(catch, box(P["tongue"][0] - 0.3, cx1 + 1.0, -ty - 0.4, ty + 0.4, tz0 - 0.3, tz1 + 0.3))
bl = []
for (x, d0, bz, by) in bosses:
    hb = P["boss"][0] / 2
    I_d = B(d0 + bz)
    bl.append(inter(sub(I_half, I_d), box(x - hb, x + hb, -200, 200, zs - K - 4.0, zs - K)))                 # 발 (높이 4): 이음선 아래 외피·턱·덧벽에 붙음
    bl.append(inter(sub(B(d0), I_d), box(x - hb, x + hb, -200, 200, zs - K - 0.5, P["scr_z"] + 5.0)))         # 보스 (해치 패드 안쪽 0.3 틈, 인서트 위 5)
bos = add(None, *bl)
rail = add(shelf, dbl, lip, rfl, catch, bos)
rail = sub(rail, *ins_holes)
log("rail", round(vol(rail)))
rail1 = inter(rail, box(XA, XS - K, -200, 200, -200, 250))
rail2 = inter(rail, box(XS + K, XB, -200, 200, -200, 250))

# ---------------- 무게 비교용: 외피가 바뀌는 양 ----------------
skin = sub(O, I_T)
new_region = inter(skin, box(XA, xr + K, -200, 200, zs - K, 250))
z0_old = SH.hatch_z0 if hasattr(SH, "hatch_z0") else None
hx1, hx2 = fc.hatch_span(g)
import parts_fus_hatch as PH
z0o = PH.hatch_z0(oml, hx1, hx2)
old_prism = oml.outline_prism(PH.HATCH_KERF, hx1 - PH.HATCH_KERF, hx2 + PH.HATCH_KERF, z0o)
old_region = inter(skin, old_prism)
V = {k: vol(v) for k, v in dict(hatch_A=A, hatch_B=Bp, rail_nose1=rail1, rail_nose2=rail2, skin_new_opening=new_region,
                                  skin_old_opening=old_region, shelf=shelf, doubler=dbl, lip=lip, rear_flange=rfl, nose_catch=catch,
                                  bosses=bos).items()}
log("V", {k: round(v) for k, v in V.items()})

# ---------------- 내보내기 ----------------
parts = {"hatch_A": A, "hatch_B": Bp, "rail_nose1": rail1, "rail_nose2": rail2}
for k, v in parts.items():
    export_step(v, str(HERE / "parts" / f"{k}.step"))
export_step(Compound([A, Bp]), str(HERE / "hatch.step"))
cutter = box(0.0, xr + K, -200, 200, zs - K, 250)
export_step(cutter, str(HERE / "parts" / "fus_cut_region.step"))
log("STEP 저장")

def tris(shape, tol=0.15, ang=0.25):
    vs, fs = shape.tessellate(tol, ang)
    V_ = np.array([[v.X, v.Y, v.Z] for v in vs], np.float32)
    return V_[np.array(fs, np.int64)]
mesh = {k: tris(v) for k, v in parts.items()}
np.savez_compressed(HERE / "mesh.npz", **mesh)
bb = {k: (lambda b: [round(b.min.X, 2), round(b.min.Y, 2), round(b.min.Z, 2), round(b.max.X, 2), round(b.max.Y, 2), round(b.max.Z, 2)])(v.bounding_box())
      for k, v in parts.items()}
json.dump({"P": {k: (list(v) if isinstance(v, tuple) else v) for k, v in P.items()}, "V_mm3": V, "bbox": bb, "screws": screws,
           "inserts": [{"pos": [round(c, 2) for c in it["pos"]], "dir": [round(c, 3) for c in it["dir"]]} for it in hw_f.items] if hw_f.items and "pos" in hw_f.items[0] else [],
           "old_hatch": [hx1, hx2, round(z0o, 2)], "cuts": cuts, "T": T,
           "made": time.strftime("%Y-%m-%d %H:%M"), "kernel": SH.KERNEL},
          open(HERE / "build_out.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
log("끝")
