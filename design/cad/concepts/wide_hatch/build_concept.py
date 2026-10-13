# 넓은 해치 개념 v2 (Mugin식: 기수 끝 ~ 날개 앞, 옆 이음선 어깨 아래) — 저장소는 읽기만, 결과는 이 폴더에만.
# v2 (2026-10-11 검토 check.md 반영): 코 걸이를 기수 끝 지붕 밑으로 (축 = 이음선 맨 앞), 리브 45° 기울임 + 세움턱 홈,
#   A 뒤 리브·누름 띠 (B 혀 위), A 나사 x 186, 세움턱 x 192.6–213.1 끊음, 정밀 부피 (accvol), 링 올림 몫. v1 = v1/build_concept.py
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
    shelf_w=3.5, shelf_t=1.6,      # 동체 레일 턱 (겉면에서 안쪽 3.5, 두께 1.6) — v2 무게: 5 → 3.5 (해치 띠 inset 0.45–1.65 를 받고 1.85 남음)
    dbl_t=1.6, dbl_h=12.0, dbl_len=40.0,  # 덧벽은 나사 보스 둘레 x ±20 만 (전체 길이 덧벽은 무게 +21 g 이라 뺌)
    lip_t=1.2, lip_h=6.0,          # 동체 레일 세움턱 (해치 띠 안쪽 0.3 틈, 이음선 위 8) — 좌우 맞춤
    lip_x=(60.0, 384.0),
    lip_segs=((60.0, 90.0), (140.0, 170.0), (230.0, 260.0), (330.0, 360.0)),   # v2 무게: 세움턱을 전체 길이 (x 60–384) → 장마다 2 토막 30 mm (좌우 맞춤만). B 혀·링·A 뒤 리브 자리 (x 189–213) 는 비움
    scr_z=25.5, hp_d=11.0, hp_t=5.2, gap=0.3, boss=(12.0, 12.0, 8.0),
    scr_x_A=XS - fc.JOINT_KEEPOUT - 1.1, # v2: 186.0 (분할선 ±20 경계에서 1.1 여유; v1 187.1 은 경계에 붙음)
    scr_x_B=378.0,
    # v2 코 걸이 (검토 1): A 앞 혀를 기수 끝 지붕 (x < 12.6, 이음선 아래 동체 외피) 밑으로 → 여는 축 = 이음선 맨 앞 → 축 앞 이음선 없음
    roof_x=(6.0, 12.6), roof_t=1.0, roof_y=11.0,           # 동체 쪽: 기수 끝 지붕 덧판 (외피 안쪽 1.0)
    tongue_x=(7.0, 24.0), tongue_t=2.0, tongue_y=8.0, tongue_gap=0.5, tongue_zlo=6.0, conn_x0=13.6,  # A 쪽: 지붕 밑 혀 (단면 inset 틈 0.5 ≈ 법선 0.3)
    rib_tilt_step=0.5,                                      # v2 리브 45° 기울임 (깊이 0.5 마다 앞으로 0.5) — 출력 (뒤끝 베드, 위 = −x) 오버행 45°
    rearrib_x=XS - 12.0 - 1.9,                              # v2 A 뒤 가로 리브 (x 193.2–194.4, B 혀 바로 앞)
    ridge_x=(200.1, 205.1), ridge_w=1.2, ridge_t=0.2,       # v2 A 누름 띠 (B 혀 위 0.3 틈 → 0.1)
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
xsA = [70.0, 110.0, 150.0, P["rearrib_x"] + 0.6]   # A 가로 리브 (v2: 뒤 리브 추가 — 바깥층 x 193.2–194.4, 안쪽 층은 앞으로 기울어 190.2–191.4)
xsB = [250.0, 295.0, 340.0]         # B 가로 리브
I_rib = B(P["rib_d"]); I_band = B(T + P["band_t"])
R = []
# v2 리브: 깊이 층 j (inset j·0.5 ~ (j+1)·0.5) 마다 x 를 앞으로 j·0.5 → 아랫면 45° (뒤끝 베드 출력, 위 = −x). 부피는 곧은 리브와 같음.
# v1 은 곧은 리브 (inset 0–3.5) 가 세움턱 (inset 1.95–3.15, z ≤ 26) 을 뚫었음 (v2 에서 발견) → 세움턱 높이 + 0.3 까지는 띠 깊이 (T + 1.2) 로 홈
nst = int(round(P["rib_d"] / P["rib_tilt_step"]))
lip_zone = inter(box(XA, xr, -200, 200, hz0, zs + P["lip_h"] + 0.3), B(T + P["band_t"]))   # 띠 깊이보다 안쪽 (v2 첫 빌드는 sub 로 거꾸로 잘라 간섭 남음)
for x in xsA + xsB:
    lay = []
    for j in range(nst):
        dx = j * P["rib_tilt_step"]
        lay.append(inter(sub(B(j * P["rib_tilt_step"]), B((j + 1) * P["rib_tilt_step"])),
                         box(x - P["rib_t"] / 2 - dx, x + P["rib_t"] / 2 - dx, -200, 200, hz0, 250)))
    rib = add(None, *lay)
    R.append(sub(rib, inter(lip_zone, box(x - P["rib_t"] / 2 - P["rib_d"] - 1, x + P["rib_t"] / 2 + 1, -200, 200, -200, 250))))
# v2 누름 띠 (검토 4): A 뒤끝 x 200·205 에서 외피를 0.2 두껍게 → B 혀 위 틈 0.3 → 0.1 (A 뒤 리브 + 나사 x 186 이 받침)
for xr0 in P["ridge_x"]:
    R.append(inter(sub(B(T / 2), B(T + P["ridge_t"])), box(xr0, xr0 + P["ridge_w"], -200, 200, hz0, 250)))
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
# v2 A 앞 혀: 기수 끝 지붕 덧판 밑 (외피를 따라 굽은 판, 두께 2) + 이음선 뒤 (x ≥ 13.1) 에서 A 외피까지 잇는 목
ty = P["tongue_y"]
ti0 = T + P["roof_t"] + P["tongue_gap"]; ti1 = ti0 + P["tongue_t"]
tongue = inter(sub(B(ti0), B(ti1)), box(P["tongue_x"][0], P["tongue_x"][1], -ty, ty, P["tongue_zlo"], 250))
neck = inter(sub(B(T / 2), B(ti0)), box(P["conn_x0"], P["tongue_x"][1], -ty, ty, P["tongue_zlo"], 250))
tongue = add(tongue, neck)
tongue = sub(tongue, inter(sub(O, B(T + 0.3)), box(XA, P["tongue_x"][1] + 1.0, -200, 200, -200, zs + K)))   # 이음선 아래 동체 외피에서 0.3 떨어짐
A = add(A, tongue)
log("A", round(vol(A)), "B", round(vol(Bp)))

# ---------------- 동체 레일 (코 1·코 2 조각에 붙는 부분) ----------------
I_half = B(T / 2)
shelf = inter(sub(I_half, B(P["shelf_w"])), box(XA, xr + K, -200, 200, zs - K - P["shelf_t"], zs - K))
shelf = sub(shelf, box(XA, P["tongue_x"][1] + 0.5, -P["tongue_y"] - 0.5, P["tongue_y"] + 0.5, -200, 250))   # v2: 기수 끝은 혀 목 자리 (턱이 목과 겹쳤음)
hl = P["dbl_len"] / 2
dbl = add(None, *[inter(sub(I_half, B(T + P["dbl_t"])), box(x - hl, x + hl, -200, 200, zs - K - P["dbl_h"], zs - K)) for x in (P["scr_x_A"], P["scr_x_B"])])
dbl = sub(dbl, box(XS - 15.0, XS + 15.0, -200, 200, -200, 250))          # U 커플러 링 · 이음 패드 자리 (링이 대신)
l0 = T + P["band_t"] + P["gap"]
lip = inter(sub(B(l0), B(l0 + P["lip_t"])), add(None, *[box(a, b_, -200, 200, zs - K - 0.5, zs + P["lip_h"]) for a, b_ in P["lip_segs"]]))
lip = sub(lip, *lip_env)
# 뒤 턱 (B 뒤끝 아래, x 385–396)
I_fl = B(T + 0.3 + P["rear_fl_t"])
rfl = add(inter(sub(I_tab0, I_fl), box(P["rear_fl"][0], xr + K, -200, 200, zs - K - 0.5, 250)),
          inter(sub(I_half, I_fl), box(xr + K, P["rear_fl"][1], -200, 200, zs - K - 0.5, 250)))
# v2 코 걸이 = 기수 끝 지붕 덧판 (x 6–12.6, 이음선 아래 외피 안쪽 1.0) — 블록·슬롯 바닥 없음 (A 는 레일 턱이 아래에서 받침)
catch = inter(sub(I_half, B(T + P["roof_t"])), box(P["roof_x"][0], P["roof_x"][1], -P["roof_y"], P["roof_y"], P["tongue_zlo"], zs - K))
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
# v2 U 커플러 링 올림 몫 (notes 4-4: ztop → 레일 턱 아래면 z_seam − 0.15 − 1.6) — 띠 (inset SKIN_T + RING_CLR, 두께 RING_T) 만
LT = SH.LAP_LT; ri = SH.SKIN_T + SH.RING_CLR
zm_, _ = SH.lap_mid_z(oml, XS)
side_ = next(q for q in SH._sites(oml, XS, 1) if q["key"] == "R")
ztop_old = zm_ + side_["hp"] + SH.LAP_CLR + SH.RING_WEB
ztop_new = zs - K - P["shelf_t"]
ring_add = inter(sub(B(ri), B(ri + SH.RING_T)), box(XS - LT, XS + LT, -300, 300, ztop_old, ztop_new)) if ztop_new > ztop_old else None
import accvol
parts_v = dict(hatch_A=A, hatch_B=Bp, rail_nose1=rail1, rail_nose2=rail2, skin_new_opening=new_region,
               skin_old_opening=old_region, shelf=shelf, doubler=dbl, lip=lip, rear_flange=rfl, nose_catch=catch,
               bosses=bos, a_tongue=tongue, ring_raise=ring_add)
VA = {}
for k, v in parts_v.items():
    VA[k] = accvol.both(v)
    log("  vol", k, VA[k])
V = {k: VA[k]["use"] for k in VA}
V_gk3 = {k: round(vol(v), 1) for k, v in parts_v.items() if v is not None}     # v1 방식 (참고: 흔들림 확인용)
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
# 간섭·열기 궤적 점검용 메시 (check_motion.py): 고운 메시 + 이음선 아래 동체 외피 (x < 240)
skin_low = inter(skin, box(XA, 240.0, -200, 200, -200, zs - K))
chk = {}
for k, v in dict(hatch_A=A, hatch_B=Bp, rail_nose1=rail1, rail_nose2=rail2, skin_low=skin_low, a_tongue=tongue).items():
    Vv, Ff = accvol.occ_mesh(v, tol=0.02, ang=0.1)
    chk[k + "_V"] = Vv; chk[k + "_F"] = Ff
np.savez_compressed(HERE / "check_mesh.npz", **chk)
log("check_mesh 저장")
json.dump({"P": {k: (list(v) if isinstance(v, tuple) else v) for k, v in P.items()}, "V_mm3": V, "V_detail": VA, "V_gk1e3_v1method": V_gk3,
           "ring": {"ztop_old": round(ztop_old, 2), "ztop_new": round(ztop_new, 2)}, "bbox": bb, "screws": screws,
           "inserts": [{"pos": [round(c, 2) for c in it["pos"]], "dir": [round(c, 3) for c in it["dir"]]} for it in hw_f.items] if hw_f.items and "pos" in hw_f.items[0] else [],
           "old_hatch": [hx1, hx2, round(z0o, 2)], "cuts": cuts, "T": T,
           "made": time.strftime("%Y-%m-%d %H:%M"), "kernel": SH.KERNEL},
          open(HERE / "build_out.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
log("끝")
