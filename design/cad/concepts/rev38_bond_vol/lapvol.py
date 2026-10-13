# 동체 겹침 이음 (혀·패드) 와 U 링 블록 부피 — 저장소 읽기만
import sys, json; sys.path.insert(0, r"C:\Users\a3162\Desktop\비행기\design\cad"); sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"C:\Users\a3162\AppData\Local\Temp\claude\c--Users-a3162-Desktop----\27548596-eef5-4a58-bd39-e92ba44d822c\scratchpad\viewer\hatch\concept")
import geom, cadlib as cl, parts_fus_shell as SH
import accvol
g = geom.load(b=2050); oml = SH.Oml(g)
import iface_wing_fus as IF
cuts = IF.fus_cuts(g); xc0, xc1 = IF.centre_x(g)
out = {"cuts": cuts, "xc": [xc0, xc1]}
def L(a):
    return a if isinstance(a, list) else [a]
def gv(a):
    return round(sum(accvol.gk(q) for q in L(a)), 1)
def net(a):
    if isinstance(a, list):
        return round(sum(net(q) for q in a), 1)
    bb = a.bounding_box()
    return round(accvol.gk(SH.k_int(a, SH.k_body(oml, oml.T, bb.min.X - 1.0, bb.max.X + 1.0))), 1)
for c in cuts:
    sig = SH.joint_dir(cuts, xc0, c)
    r = {"sig": sig}
    if sig != 0:
        own, o = SH.lap_tongue(oml, c, sig)
        own = own if isinstance(own, list) else [own]
        r["tongue_own_gross"] = [round(accvol.gk(q), 1) for q in own]
        r["tongue_own_net"] = [net(q) for q in own]
        r["tongue_out_gross"] = gv(o)
        r["tongue_out_net"] = net(o)
        p = SH.lap_pad(oml, c, sig)
        r["pad_gross"] = gv(p); r["pad_net"] = net(p)
    else:
        part = SH.joiner_ring(oml, c)
        r["ring_total"] = round(accvol.gk(part.shape), 1)
        r["ring_blocks_mod"] = [round(accvol.gk(q), 1) for q in part.modifiers]
        r["ring_meta"] = part.meta
        # 받는 쪽 패드 (코1 뒤, 코2 앞)
        r["pad_net_each_side"] = [net(SH.lap_pad(oml, c, s)) for s in (-1, 1)]
    out[f"x{c:.0f}"] = r
    print(c, json.dumps(r, ensure_ascii=False, default=str)[:600], flush=True)
json.dump(out, open("lapvol.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=str)
