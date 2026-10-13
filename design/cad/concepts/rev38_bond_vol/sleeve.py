# 접착 슬리브·띠 부피 (추정용) — 저장소 읽기만
import sys, json; sys.path.insert(0, r"C:\Users\a3162\Desktop\비행기\design\cad"); sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"C:\Users\a3162\AppData\Local\Temp\claude\c--Users-a3162-Desktop----\27548596-eef5-4a58-bd39-e92ba44d822c\scratchpad\viewer\hatch\concept")
import geom, parts_fus_shell as SH, accvol
g = geom.load(b=2050); oml = SH.Oml(g)
T = oml.T
out = {"T": T}
for gap in (0.15,):
    for t in (1.2,):
        for L in (10.0, 12.0, 15.0):
            for c, sig in ((414.2054, -1), (650.6542, +1)):   # 슬리브가 받는 조각 속으로: 414 → +x (중앙), 651 → −x (중앙)
                xa, xb = sorted((c, c - sig * L))
                band = SH.k_sub(SH.k_body(oml, T + gap, xa, xb), SH.k_body(oml, T + gap + t, xa - 1, xb + 1))
                out[f"x{c:.0f}_g{gap}_t{t}_L{L}"] = round(accvol.gk(band), 1)
            c = 207.1
            band = SH.k_sub(SH.k_body(oml, T + gap, c - L, c + L), SH.k_body(oml, T + gap + t, c - L - 1, c + L + 1))
            full = accvol.gk(band)
            for zt in (16.9, 18.25):
                u = SH.k_sub(band, SH.k_box(c - 2 * L, c + 2 * L, -300, 300, zt, zt + 400))
                out[f"x207_U{zt}_g{gap}_t{t}_L2x{L}"] = round(accvol.gk(u), 1)
            out[f"x207_full_L2x{L}"] = round(full, 1)
            print(json.dumps(out), flush=True)
json.dump(out, open("sleeve.json", "w"), indent=1)
