# v2: 외피 이동량 (skin_new_opening / skin_old_opening) 을 단면 넓이 적분으로 따로 냄 (GK 와 메시가 15 % 다름 → 세 번째 방법)
import sys, json; sys.path.insert(0, r"C:\Users\a3162\Desktop\비행기\design\cad"); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from shapely.geometry import box as sbox
import geom, parts_fus_shell as SH, parts_fus_hatch as PH, fus_common as fc
g = geom.load(b=2050); oml = SH.Oml(g); T = oml.T
b = json.load(open("build_out.json", encoding="utf-8")); P = b["P"]; zs = P["z_seam"]; K = 0.15; xr = P["x_rear"]
hx1, hx2 = fc.hatch_span(g); z0o = PH.hatch_z0(oml, hx1, hx2); kf = PH.HATCH_KERF
def integ(f, a, bb, dx=0.25):
    xs = np.arange(a, bb + 1e-9, dx); ys = np.array([f(x) for x in xs]); return float(np.trapezoid(ys, xs))
ring = lambda x: oml.section(x, 0.0).difference(oml.section(x, T))
new = integ(lambda x: ring(x).intersection(sbox(-300, zs - K, 300, 300)).area, 0.05, xr + K)
old = integ(lambda x: ring(x).intersection(sbox(-(oml.hw(x) + kf), z0o, oml.hw(x) + kf, 300)).area, hx1 - kf, hx2 + kf)
out = {"method": "Oml.section 단면 (외피 링) ∩ 영역 넓이, x 0.25 간격 사다리꼴 적분", "skin_new_opening": round(new, 1), "skin_old_opening": round(old, 1)}
json.dump(out, open("skin_slices.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(out)
