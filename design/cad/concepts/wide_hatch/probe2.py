import sys; sys.path.insert(0, r'C:\Users\a3162\Desktop\비행기\design\cad')
import geom, parts_fus_shell as SH, numpy as np
g = geom.load(b=2050); oml = SH.Oml(g)
for c in (207.1, 414.2053976555878):
    zm,_ = SH.lap_mid_z(oml, c); side = next(q for q in SH._sites(oml, c, 1) if q["key"]=="R")
    print(c, "zm", zm, "hp", side["hp"], "h", side["h"], "ztop", zm+side["hp"]+SH.LAP_CLR+SH.RING_WEB)
for x in (15,20,25,30,40,60,100,207.1,300,390):
    p = oml.section(x)
    print(x, [round(v,1) for v in p.bounds])
print(SH.is_nurbs(), SH.SKIN_T)
import inspect; print(inspect.signature(SH.k_body), inspect.signature(oml.frame_side))
