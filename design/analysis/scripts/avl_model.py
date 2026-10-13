"""Build AVL geometry (.avl), body (.dat) and mass (.mass) files from geom.json (computeDesign dump).
Coordinates: x aft from nose, y right, z up. Units: metres, kg."""
import json, math, os
NU = 1.5e-5; G = 9.81; RHO = 1.225
HERE = os.path.dirname(os.path.abspath(__file__))
POL = json.load(open(os.path.join(HERE, '..', 'xfoil', 'polars.json')))


def lin(x, x0, x1, y0, y1):
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def cdcl(key):
    """3-point CD(CL) for AVL CDCL from an XFOIL polar"""
    p = sorted(POL[key], key=lambda r: r[0])
    if key.startswith('N00'):
        lo = min(p, key=lambda r: abs(r[0] + 6)); mn = min(p, key=lambda r: abs(r[0])); hi = min(p, key=lambda r: abs(r[0] - 6))
    else:
        lo = min(p, key=lambda r: abs(r[0] + 4)); mn = min(p, key=lambda r: r[2]); hi = min(p, key=lambda r: abs(r[0] - 12))
    return (lo[1], lo[2], mn[1], mn[2], hi[1], hi[2])


def wing_fn(g):
    w = g['wing']; yb, half = w['yb'], w['b'] / 2
    chord = lambda y: w['cr'] if y <= yb else lin(y, yb, half, w['cr'], w['ct'])
    inc = lambda y: w['inc0'] if y <= yb else lin(y, yb, half, w['inc0'], w['incTip'])
    zle = lambda y: w['zLEyb'] if y <= yb else lin(y, yb, half, w['zLEyb'], w['zLEtip'])
    return chord, inc, zle


def wing_sections(g):
    w = g['wing']; mm = 1e-3
    chord, inc, zle = wing_fn(g)
    ys = sorted(set([0, w['yb'], w['ail']['y1'], w['ail']['y2'], w['b'] / 2]))
    return [dict(y=y * mm, x=w['xLE'] * mm, z=zle(y) * mm, c=chord(y) * mm, inc=inc(y),
                 ail=(w['ail']['y1'] <= y <= w['ail']['y2'])) for y in ys]


def write_avl(g, path, body=True, tail=True, nchord=10, xcg=None):
    w, t, f = g['wing'], g['tail'], g['fus']; mm = 1e-3
    xcg = (xcg if xcg is not None else g['aero']['xCG']) * mm
    L = []; A = L.append
    A(f"Quadplane b={w['b']:.0f} (computeDesign snapshot)")
    A("0.0                      ! Mach")
    A("0  0  0.0                ! iYsym iZsym Zsym")
    A(f"{w['S']*1e-6:.6f} {w['MAC']*mm:.5f} {w['b']*mm:.4f}   ! Sref Cref Bref")
    A(f"{xcg:.5f} 0.0 {g['parts']['zCG']*mm:.5f}            ! Xref Yref Zref")
    A("0.0                      ! CDp (profile drag via CDCL)")
    A("#==============================================================")
    A("SURFACE\nWing\n%d 1.0 0 0" % nchord)
    A("YDUPLICATE\n0.0\nANGLE\n0.0")
    A("CDCL\n%.4f %.5f %.4f %.5f %.4f %.5f" % cdcl('SD7062_200000'))
    secs = wing_sections(g); half = w['b'] / 2 * mm
    for i, s in enumerate(secs):
        ns = 0
        if i < len(secs) - 1:
            ns = max(3, int(round(40 * (secs[i + 1]['y'] - s['y']) / half)))
        A("SECTION")
        A(f"{s['x']:.5f} {s['y']:.5f} {s['z']:.5f} {s['c']:.5f} {s['inc']:.4f}  {ns} 1.0")
        A("AFILE\n../../xfoil/sd7062.dat")
        A("CLAF\n1.0")   # XFOIL viscous lift slope 6.22/rad = 0.99*2pi
        if s['ail']:
            A(f"CONTROL\naileron 1.0 {w['ail']['hinge']:.3f} 0 0 0 -1")
    if tail:
        nacaS = '%04d' % round(t['tcS'] * 100); nacaF = '%04d' % round(t['tcF'] * 100)
        c2 = cdcl(f'N{nacaS}_160000' if f'N{nacaS}_160000' in POL else 'N0009_160000')   # rev3 Mugin tail NACA 0012
        A("#==============================================================")
        A("SURFACE\nStab\n8 1.0 0 0\nYDUPLICATE\n0.0\nANGLE\n0.0")
        A("CDCL\n%.4f %.5f %.4f %.5f %.4f %.5f" % c2)
        xh = 1 - t['elevC'] / t['ch']
        hb = (t.get('Bfc') or t['bs']) / 2      # rev3.8 GV293 tail: stab span = Bfc (between the canted fin tops)
        for y, ns in ((0, 10), (hb, 0)):
            A("SECTION")
            A(f"{t['xs']*mm:.5f} {y*mm:.5f} {t['zStabCL']*mm:.5f} {t['ch']*mm:.5f} 0.0 {ns} 1.0")
            A(f"NACA\n{nacaS}\nCLAF\n1.0")
            A(f"CONTROL\nelevator 1.0 {xh:.4f} 0 0 0 1")
        zb = g['boom']['z']; ztop = t['zStabCL']
        if t.get('cant') is not None and t.get('Bfc'):
            # rev3.8 GV293 canted fins (computeDesign 6: cant inward, LE sweep swLE, TE sweep swTE, top = stab mid-plane z_m at y = Bfc/2).
            # Root extended down to the boom centre line (carry-over through the boom, as before); LE/TE lines extrapolated from X0 / xFinTE at z_r.
            # The R bend (Rbend) between fin and stab is not modelled (sharp corner at (Bfc/2, z_m)).
            dz = t['zr'] - zb
            x_le0 = t['X0'] - math.tan(math.radians(t['swLE'])) * dz
            x_te0 = t['xFinTE'] - math.tan(math.radians(t['swTE'])) * dz
            fin_secs = ((x_le0, w['yb'], zb, x_te0 - x_le0, 8), (t['xs'], t['Bfc'] / 2, ztop, t['ch'], 0))
        else:
            fin_secs = ((t['xFinLE'], t['bs'] / 2, zb, t['cfr'], 8), (t['xs'], t['bs'] / 2, ztop, t['cft'], 0))
        for side, name in ((1, 'FinR'), (-1, 'FinL')):
            A("#==============================================================")
            A(f"SURFACE\n{name}\n8 1.0 0 0")
            A("CDCL\n%.4f %.5f %.4f %.5f %.4f %.5f" % c2)
            for (x, yy, z, c, ns) in fin_secs:
                A("SECTION")
                A(f"{x*mm:.5f} {side*yy*mm:.5f} {z*mm:.5f} {c*mm:.5f} 0.0 {ns} 1.0")
                A(f"NACA\n{nacaF}\nCLAF\n1.0")
                A(f"CONTROL\nrudder 1.0 {1-t['rudC']/c:.4f} 0 0 0 1")
    if body:
        A("#==============================================================")
        A("BODY\nFuselage\n24 1.0\nBFIL\nfus_body.dat")
    open(path, 'w').write("\n".join(L) + "\n")
    st = f['st']; up = []; lo = []
    for s in st:
        r = math.sqrt(max(s['w'], 0) * max(s['hh'], 0))
        up.append((s['x'] * mm, (s['zc'] + r) * mm)); lo.append((s['x'] * mm, (s['zc'] - r) * mm))
    pts = list(reversed(up)) + lo[1:]
    open(os.path.join(os.path.dirname(path), 'fus_body.dat'), 'w').write(
        "fuselage equiv-round\n" + "\n".join(f"{x:.5f} {z:.5f}" for x, z in pts) + "\n")


def mass_items(g, config):
    """Distribute computeDesign mass-budget items in 3-D. config 'vtol' (A+V+B) or 'plane' (A+B)."""
    w, t, b, lift = g['wing'], g['tail'], g['boom'], g['lift']; mm = 1e-3
    yb = w['yb']; half = w['b'] / 2; out = []
    chord, _, _ = wing_fn(g)

    def pt(m, x, y, z, ixx=0, iyy=0, izz=0, tag=''):
        out.append([m, x * mm, y * mm, z * mm, ixx, iyy, izz, tag])

    def span_line(m, x, z, y0, y1, tag, weight=None, n=12):
        ys = [y0 + (y1 - y0) * (i + 0.5) / n for i in range(n)]
        ws = [weight(y) if weight else 1 for y in ys]; s = sum(ws)
        for y, wt in zip(ys, ws):
            for sg in (1, -1):
                pt(m * wt / s / 2, x, sg * y, z, tag=tag)

    def x_line(m, x0, x1, y, z, tag, sym=True):
        l = (x1 - x0) * mm; xc = (x0 + x1) / 2
        if sym:
            iyy = (m / 2) * l * l / 12
            for sg in (1, -1):
                pt(m / 2, xc, sg * y, z, 0, iyy, iyy, tag)
        else:
            iyy = m * l * l / 12; pt(m, xc, y, z, 0, iyy, iyy, tag)

    for q in g['parts']['items']:
        if config == 'plane' and q['c'] == 'V':
            continue
        n, m, x, z = q['n'], q['g'] / 1000., q['x'], q['z']
        if '주익 출력물' in n: span_line(m, x, z, 0, half, n, chord, 24)
        elif '중앙 주스파' in n: span_line(m, x, z, 0, yb, n)
        elif '외측 주스파' in n: span_line(m, x, z, yb, w['yEnd'], n)
        elif '뒤 스파' in n: span_line(m, x, z, 0, 0.9 * half, n)
        elif '토크봉' in n or '보조익 서보' in n:
            for sg in (1, -1): pt(m / 2, x, sg * w['ail']['ym'], z, tag=n)
        elif '수평꼬리' in n: span_line(m, x, z, 0, (t.get('Bfc') or t['bs']) / 2, n, None, 6)   # rev3.8: stab span Bfc
        elif n.startswith('카본: 붐 Ø'): x_line(m, 2 * x - b['x1'], b['x1'], yb, z, n)
        elif '붐 앞 연장' in n: x_line(m, b['x0'], 2 * x - b['x0'], yb, z, n)
        elif '리프트 전원선' in n: x_line(m, lift['xf'], lift['xr'], yb, z, n)
        elif n.startswith('리프트'):   # motors, props, ESC, mounts: half front, half rear, both booms
            for xx in (lift['xf'], lift['xr']):
                for sg in (1, -1): pt(m / 4, xx, sg * yb, z, tag=n)
        elif any(k in n for k in ('붐 리브', '조인트블록', '수직꼬리', '방향타')):
            for sg in (1, -1): pt(m / 2, x, sg * yb, z, tag=n)
        elif any(k in n for k in ('동체 외피', '동체 내부', '배선', '기타 출력물')):
            x_line(m, 0.05 * g['fus']['L'], 0.95 * g['fus']['L'], 0, z, n, sym=False)
        elif '붐 다리' in n or '착륙다리' in n:   # rev3.4 boom legs: elbows/feet/tubes at the 4 leg stations on both booms
            lg = ((g['fus'].get('gear') or {}).get('legs') or {})
            xs = lg.get('x') or [x, x]
            for xx in xs:
                for sg in (1, -1): pt(m / (2 * len(xs)), xx, sg * yb, z, tag=n)
        elif '배터리' in n: pt(m, x, 0, z, tag='BATTERY')
        else: pt(m, x, 0, z, tag=n)
    return out


def balance(items, m_target, xcg_mm):
    """scale to target mass, then move battery so CG = design xCG; return CG & inertia about CG"""
    m0 = sum(i[0] for i in items); k = m_target / m0
    for i in items: i[0] *= k
    bat = [i for i in items if i[7] == 'BATTERY'][0]
    M = sum(i[0] for i in items); Mx = sum(i[0] * i[1] for i in items)
    bat[1] += (xcg_mm * 1e-3 * M - Mx) / bat[0]
    cg = [sum(i[0] * i[j] for i in items) / M for j in (1, 2, 3)]
    Ixx = sum(i[0] * ((i[2] - cg[1]) ** 2 + (i[3] - cg[2]) ** 2) + i[4] for i in items)
    Iyy = sum(i[0] * ((i[1] - cg[0]) ** 2 + (i[3] - cg[2]) ** 2) + i[5] for i in items)
    Izz = sum(i[0] * ((i[1] - cg[0]) ** 2 + (i[2] - cg[1]) ** 2) + i[6] for i in items)
    Ixz = sum(i[0] * (i[1] - cg[0]) * (i[3] - cg[2]) for i in items)
    return dict(m=M, cg=cg, Ixx=Ixx, Iyy=Iyy, Izz=Izz, Ixz=Ixz, xBat=bat[1], scale=k, m_budget=m0)


def write_mass(items, path, title):
    L = ["# " + title, "Lunit = 1.0 m", "Munit = 1.0 kg", "Tunit = 1.0 s", "g   = 9.81", "rho = 1.225",
         "#  mass   x   y   z   Ixx  Iyy  Izz   (item inertia about own CG)"]
    for i in items:
        tag = i[7].encode('ascii', 'ignore').decode() or 'item'
        L.append(f"{i[0]:.5f} {i[1]:.5f} {i[2]:.5f} {i[3]:.5f} {i[4]:.6f} {i[5]:.6f} {i[6]:.6f}   ! {tag}")
    open(path, 'w').write("\n".join(L) + "\n")
