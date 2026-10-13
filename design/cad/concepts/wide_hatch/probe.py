import sys; sys.path.insert(0, r'C:\Users\a3162\Desktop\비행기\design\cad')
import geom, fus_common as fc, parts_fus_shell as SH, iface_wing_fus as IF
g = geom.load(b=2050)
print("L", g.fus.L, "xLE", g.wing.xLE, "cr", g.wing.cr)
print("cuts", IF.fus_cuts(g), "centre", IF.centre_x(g))
print("bat", fc.battery_tray(g))
print("hatch", fc.hatch_span(g))
oml = SH.Oml(g)
print("T", oml.T, "xw", oml.xw0, oml.xw1)
for x in range(0, 780, 25):
    f = g.fus_at(x); w, zt, zb, rc = oml.base(x)
    print(x, "w", round(float(f.w),1), "zt", round(zt,1), "top", round(float(oml.top[int(x)]),1) if x < len(oml.top) else '', "zb", round(zb,1), "rc", round(rc,1), "hw", round(oml.hw(x),1))
print("K.fc", dict(g.K.fc) if hasattr(g.K.fc,'keys') else g.K.fc)
