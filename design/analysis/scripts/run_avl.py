"""AVL analysis driver.  python run_avl.py <casedir> [<casedir> ...]
casedir (under ../avl) must contain geom.json from dump_geom.js.  Writes results.json into casedir."""
import json, os, sys, re, math, subprocess, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from avl_model import write_avl, mass_items, balance, write_mass, POL, NU, G, RHO

HERE = os.path.dirname(os.path.abspath(__file__))
AVL = os.path.join(HERE, '..', 'tools', 'avl352.exe')
CDO_EXTRA = {'vtol': 0.025, 'plane': 0.012}   # parasite drag of parts AVL does not model (fuselage skin friction, booms, stopped props/motors, gear)
NUM = r'[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?'


def avl(cmds, cwd, tag):
    script = "PLOP\nG F\n\n" + cmds + "\n\n\n\nQUIT\n"
    open(os.path.join(cwd, tag + '.in'), 'w').write(script)
    r = subprocess.run([AVL], input=script, text=True, cwd=cwd, capture_output=True, timeout=300)
    open(os.path.join(cwd, tag + '.log'), 'w').write(r.stdout)
    return r.stdout


def clean(cwd, pat):
    for f in glob.glob(os.path.join(cwd, pat)): os.remove(f)


def parse_kv(path):
    txt = open(path).read()
    d = {}
    for k, v in re.findall(r"([A-Za-z][\w']*)\s*=\s*(" + NUM + ")", txt):
        if k not in d: d[k] = float(v)
    for name in ('aileron', 'elevator', 'rudder'):
        m = re.search(name + r"\s*=\s*(" + NUM + ")", txt)
        if m: d[name] = float(m.group(1))
    return d


def parse_fs(path):
    txt = open(path).read()
    out = {}
    for blk in re.split(r"\n\s*Surface #", txt)[1:]:
        name = blk.split('\n')[0].split(None, 1)[1].strip()
        clsurf = float(re.search(r"CLsurf\s*=\s*(" + NUM + ")", blk).group(1))
        rows = []
        for line in blk.split('\n'):
            t = line.split()
            if len(t) == 15 and t[0].isdigit():
                rows.append(dict(y=float(t[2]), z=float(t[3]), c=float(t[4]), area=float(t[5]), ccl=float(t[6]), cl=float(t[9])))
        out[name] = dict(CL=clsurf, strips=rows)
    return out


def parse_modes(log):
    modes = []
    for m in re.finditer(r"mode\s+\d+:\s*(" + NUM + r")\s+(" + NUM + r")\s*\n(.*?)\n(.*?)\n(.*?)\n(.*?)\n", log):
        re_, im = float(m.group(1)), float(m.group(2))
        rows = [m.group(i) for i in range(3, 7)]
        vals = {}
        for r in rows:
            for k, a, b in re.findall(r"(\w+)\s*:\s*(" + NUM + r")\s+(" + NUM + ")", r):
                vals[k] = math.hypot(float(a), float(b))
        lon = vals.get('u', 0) / 10 + vals.get('w', 0) / 10 + vals.get('q', 0) + vals.get('the', 0)
        lat = vals.get('v', 0) / 10 + vals.get('p', 0) + vals.get('r', 0) + vals.get('phi', 0)
        modes.append(dict(re=re_, im=im, axis='lon' if lon > lat else 'lat'))
    # classify
    res = {}
    lon = [m for m in modes if m['axis'] == 'lon' and m['im'] >= 0]
    lat = [m for m in modes if m['axis'] == 'lat' and m['im'] >= 0]
    osc = sorted([m for m in lon if m['im'] > 0], key=lambda m: -math.hypot(m['re'], m['im']))
    if len(osc) >= 2: res['short'] = osc[0]; res['phugoid'] = osc[-1]
    elif len(osc) == 1:
        res['short' if math.hypot(osc[0]['re'], osc[0]['im']) > 2 else 'phugoid'] = osc[0]
        reals = sorted([m for m in lon if m['im'] == 0], key=lambda m: m['re'])
        if reals: res['short_real'] = reals
    dr = [m for m in lat if m['im'] > 0]
    if dr: res['dutch'] = max(dr, key=lambda m: m['im'])
    rl = sorted([m for m in lat if m['im'] == 0], key=lambda m: m['re'])
    if rl: res['roll'] = rl[0]; res['spiral'] = rl[-1]
    for k, m in list(res.items()):
        if isinstance(m, dict):
            wn = math.hypot(m['re'], m['im']); m['wn'] = wn; m['zeta'] = -m['re'] / wn if wn else 0
            m['period'] = 2 * math.pi / m['im'] if m['im'] else None
            m['t_half_or_double'] = math.log(2) / abs(m['re']) if m['re'] else None
    return res, modes


# ---------------- local section CLmax (2-D) ----------------
def clmax_real(Re):
    """2-D SD7062 clmax 'wind-tunnel-like': design table CLmax3D(Re)/0.9 (UIUC reading)"""
    t = [[5e4, 1.05], [8e4, 1.15], [1e5, 1.20], [1.5e5, 1.24], [2e5, 1.27], [3e5, 1.30]]
    if Re <= t[0][0]: v = t[0][1]
    elif Re >= t[-1][0]: v = t[-1][1]
    else:
        for i in range(1, len(t)):
            if Re <= t[i][0]:
                v = t[i - 1][1] + (Re - t[i - 1][0]) / (t[i][0] - t[i - 1][0]) * (t[i][1] - t[i - 1][1]); break
    return v / 0.9


XF = sorted([(int(k.split('_')[1]), max(r[1] for r in v)) for k, v in POL.items() if k.startswith('SD7062') and int(k.split('_')[1]) >= 100000])


def clmax_xfoil(Re):
    if Re <= XF[0][0]: return XF[0][1] - (XF[0][0] - Re) / XF[0][0] * 0.6   # drop below 100k (XFOIL 60k poorly converged)
    if Re >= XF[-1][0]: return XF[-1][1]
    for i in range(1, len(XF)):
        if Re <= XF[i][0]:
            return XF[i - 1][1] + (Re - XF[i - 1][0]) / (XF[i][0] - XF[i - 1][0]) * (XF[i][1] - XF[i - 1][1])


def run_case(cdir):
    g = json.load(open(os.path.join(cdir, 'geom.json'), encoding='utf-8'))
    w, a, t = g['wing'], g['aero'], g['tail']
    S = w['S'] * 1e-6; mm = 1e-3; MAC = w['MAC']; xLE = w['xLE']
    R = {'b': w['b'], 'inputs': g['inputs'], 'hand': {k: a[k] for k in ('NPf', 'SM', 'Vh', 'Vv', 'Vs_v', 'Vs_p', 'aw', 'at', 'deps', 'dFus', 'etaT', 'xCG', 'xNP', 'Vcr', 'alphaF', 'itExact', 'iEff', 'CLcr', 'cgFwd', 'cgAft')},
         'geom': {'S': w['S'], 'MAC': MAC, 'AR': w['AR'], 'cr': w['cr'], 'ct': w['ct'], 'xLE': xLE, 'Sht': t['Sht'], 'Sv': t['Sv'], 'ch': t['ch'], 'bs': t['bs'], 'afS': t['afS'], 'Wf': g['fus']['W'], 'L': g['fus']['L'], 'CLe': w['CLe']}}
    clean(cdir, '*.txt'); clean(cdir, '*.eig')
    write_avl(g, os.path.join(cdir, 'plane.avl'))
    write_avl(g, os.path.join(cdir, 'wingbody.avl'), tail=False)
    write_avl(g, os.path.join(cdir, 'wingtail.avl'), body=False)
    write_avl(g, os.path.join(cdir, 'wing.avl'), body=False, tail=False)
    mass = {}
    for cfg in ('vtol', 'plane'):
        m = g['inputs']['mVtol'] if cfg == 'vtol' else g['inputs']['mPlane']
        it = mass_items(g, cfg); r = balance(it, m, a['xCG']); write_mass(it, os.path.join(cdir, cfg + '.mass'), f"{cfg} b={w['b']}")
        mass[cfg] = r
    R['mass'] = mass

    # ---- 1. neutral points (CL 0.5, untrimmed is fine for NP)
    nps = {}
    for f in ('plane', 'wingbody', 'wingtail', 'wing'):
        avl(f"LOAD {f}.avl\nMASS vtol.mass\nMSET 0\nOPER\nA C 0.5\nX\nST np_{f}.txt\n", cdir, 'np_' + f)
        d = parse_kv(os.path.join(cdir, f'np_{f}.txt'))
        nps[f] = dict(Xnp=d['Xnp'] / mm, NPf=(d['Xnp'] / mm - xLE) / MAC, CLa=d['CLa'], Cma=d['Cma'])
    R['np'] = nps
    # stab-only isolated slope, elevator effectiveness (tau)
    st_avl = open(os.path.join(cdir, 'wingtail.avl')).read()
    head, rest = st_avl.split('#====', 1)
    stab_only = head + '#====' + '#===='.join(x for x in rest.split('#====') if 'SURFACE\nStab' in x)
    open(os.path.join(cdir, 'stab.avl'), 'w').write(stab_only)
    avl("LOAD stab.avl\nOPER\nA A 2\nX\nST st_stab.txt\n", cdir, 'st_stab')
    d = parse_kv(os.path.join(cdir, 'st_stab.txt'))
    R['stab_iso'] = dict(CLa_Sref=d['CLa'], CLde_Sref=d['CLd01'] * 180 / math.pi, tau=d['CLd01'] * 180 / math.pi / d['CLa'], CLa_own=d['CLa'] * w['S'] / t['Sht'])
    # downwash: stab CL in full config at alpha 0 and 4 deg (elevator 0)
    avl("LOAD plane.avl\nOPER\nA A 0\nX\nFS fs_a0.txt\nA A 4\nX\nFS fs_a4.txt\n", cdir, 'dw')
    f0, f4 = parse_fs(os.path.join(cdir, 'fs_a0.txt')), parse_fs(os.path.join(cdir, 'fs_a4.txt'))
    dCLs = (f4['Stab']['CL'] + f4['Stab (YDUP)']['CL'] - f0['Stab']['CL'] - f0['Stab (YDUP)']['CL']) / (4 * math.pi / 180)
    R['downwash'] = dict(dCLstab_da_inconfig=dCLs, ratio=dCLs / d['CLa'])   # = eta*(1-deps/da)
    # wing-alone
    avl("LOAD wing.avl\nOPER\nA A 0\nX\nFT ft_wing0.txt\n", cdir, 'w0')
    R['wing_CL0'] = parse_kv(os.path.join(cdir, 'ft_wing0.txt'))['CLtot']

    # ---- 2. trimmed CL sweep at design, fwd and aft CG
    CLs = [round(0.1 * i, 2) for i in range(1, 17)]
    sweeps = {}
    for tag, xcg in (('design', a['xCG']), ('fwd', a['cgFwd']), ('aft', a['cgAft'])):
        cmds = f"LOAD plane.avl\nMASS vtol.mass\nMSET 0\nOPER\nM\nX {xcg*mm:.5f}\n\n"
        for cl in CLs:
            cmds += f"A C {cl}\nD2 PM 0\nX\nFT sw_{tag}_{cl}.txt\n" + (f"FS fs_{tag}_{cl}.txt\n" if tag == 'design' else "")
        avl(cmds, cdir, 'sweep_' + tag)
        rows = []
        for cl in CLs:
            d = parse_kv(os.path.join(cdir, f'sw_{tag}_{cl}.txt'))
            row = dict(CL=cl, alpha=d['Alpha'], de=d['elevator'], CDi=d.get('CDind'), CDv=d.get('CDvis'), Xref=d['Xref'])
            if tag == 'design':
                fs = parse_fs(os.path.join(cdir, f'fs_{tag}_{cl}.txt'))
                row['wing'] = [(s['y'], s['c'], s['cl']) for s in fs['Wing']['strips']]
                row['stab'] = [(s['y'], s['c'], s['cl']) for s in fs['Stab']['strips']]
                row['CLwing'] = fs['Wing']['CL'] * 2; row['CLstab'] = (fs['Stab']['CL'] + fs['Stab (YDUP)']['CL'])
            rows.append(row)
        sweeps[tag] = rows
    R['sweep'] = sweeps

    # ---- 3. critical-section stall (per mass)
    Wf2 = g['fus']['W'] / 2 * mm
    stall = {}
    for cfg in ('vtol', 'plane'):
        m = mass[cfg]['m']; out = {}
        for model, fn in (('real', clmax_real), ('xfoil', clmax_xfoil)):
            prev = None; res = None; hist = []
            for row in sweeps['design']:
                V = math.sqrt(2 * m * G / (RHO * S * row['CL']))
                worst = max(((cl / fn(V * c / NU), y, cl, fn(V * c / NU)) for (y, c, cl) in row['wing'] if y > Wf2), key=lambda q: q[0])
                hist.append(dict(CL=row['CL'], V=V, ratio=worst[0], y=worst[1]))
                if res is None and worst[0] >= 1 and prev:
                    f = (1 - prev[1]) / (worst[0] - prev[1]); CLm = prev[0] + f * (row['CL'] - prev[0])
                    res = dict(CLmax=CLm, Vs=math.sqrt(2 * m * G / (RHO * S * CLm)), y_first=worst[1] / mm, eta_first=worst[1] / (w['b'] / 2 * mm),
                               alpha=prev[2] + f * (row['alpha'] - prev[2]), de=prev[3] + f * (row['de'] - prev[3]))
                prev = (row['CL'], worst[0], row['alpha'], row['de'])
            if res is None:
                last = hist[-1]; CLm = last['CL'] / last['ratio']
                res = dict(CLmax=CLm, Vs=math.sqrt(2 * m * G / (RHO * S * CLm)), y_first=last['y'] / mm, eta_first=last['y'] / (w['b'] / 2 * mm), extrap=True,
                           alpha=sweeps['design'][-1]['alpha'], de=sweeps['design'][-1]['de'])
            res['hist'] = hist; out[model] = res
        stall[cfg] = out
    R['stall'] = stall

    # ---- 4. cruise / slow trimmed cases with stability derivatives and modes
    #      (CDo extra is entered in AVL's M menu, so FT CDtot / CDvis already include it)
    cases = {}
    for cfg in ('vtol', 'plane'):
        m = mass[cfg]['m']; Vs = stall[cfg]['real']['Vs']
        for tag, V in (('cruise', a['Vcr']), ('slow', 1.3 * Vs)):
            CL = 2 * m * G / (RHO * V * V * S)
            k = f"{cfg}_{tag}"
            cmds = (f"LOAD plane.avl\nMASS {cfg}.mass\nMSET 0\nOPER\nA C {CL:.5f}\nD2 PM 0\nM\nV {V:.4f}\nCD {CDO_EXTRA[cfg]}\n\n"
                    f"X\nST st_{k}.txt\nFT ft_{k}.txt\n\nMODE\nN\nW\neig_{k}.eig\n\n")
            log = avl(cmds, cdir, 'case_' + k)
            st = parse_kv(os.path.join(cdir, f'st_{k}.txt')); ft = parse_kv(os.path.join(cdir, f'ft_{k}.txt'))
            modes, raw = parse_modes(log)
            cases[k] = dict(V=V, CL=CL, alpha=ft['Alpha'], de=ft['elevator'], CD=ft['CDtot'], CDi=ft['CDind'], CDv=ft['CDvis'], e=ft.get('e'),
                            LD=CL / ft['CDtot'], CDo_extra=CDO_EXTRA[cfg], st=st, modes=modes, eig=[(q['re'], q['im'], q['axis']) for q in raw])
    R['cases'] = cases

    # ---- 5. control authority (from vtol cruise derivatives; all per degree)
    st = cases['vtol_cruise']['st']
    rad = 180 / math.pi
    Clda, Cnda, Cmde, CLde, Cndr, Clr_dr, CYdr = st['Cld01'], st['Cnd01'], st['Cmd02'], st['CLd02'], st['Cnd03'], st['Cld03'], st['CYd03']
    Clp, Cnb, Clb, CYb = st['Clp'], st['Cnb'], st['Clb'], st['CYb']
    ctrl = {}
    ctrl['pb2V_15'] = abs(Clda * 15 / Clp)
    for k in ('vtol_cruise', 'vtol_slow', 'plane_cruise', 'plane_slow'):
        c = cases[k]; ctrl['p_15_' + k] = ctrl['pb2V_15'] * 2 * c['V'] / (w['b'] * mm) * rad   # deg/s
    ctrl['adverse_yaw_ratio'] = Cnda / Clda
    # steady sideslip: Cnb*beta + Cndr*dr = 0  (beta in rad, dr deg) -> beta per deg rudder
    ctrl['beta_per_dr'] = -Cndr / (Cnb / rad)
    ctrl['beta_25'] = abs(ctrl['beta_per_dr'] * 25)
    for k in ('vtol_slow', 'plane_slow'):
        ctrl['xwind_' + k] = cases[k]['V'] * math.tan(ctrl['beta_25'] * math.pi / 180)
    ctrl['Cmde'] = Cmde; ctrl['Clda'] = Clda; ctrl['Cndr'] = Cndr; ctrl['Cnda'] = Cnda
    # elevator range: de at CLmax(real) for fwd CG
    def de_at(tag, CLq):
        rows = R['sweep'][tag]
        for i in range(1, len(rows)):
            if rows[i]['CL'] >= CLq:
                f = (CLq - rows[i - 1]['CL']) / (rows[i]['CL'] - rows[i - 1]['CL']); return rows[i - 1]['de'] + f * (rows[i]['de'] - rows[i - 1]['de'])
        r0, r1 = rows[-2], rows[-1]; return r1['de'] + (CLq - r1['CL']) * (r1['de'] - r0['de']) / (r1['CL'] - r0['CL'])
    CLm = stall['vtol']['real']['CLmax']
    ctrl['de_stall'] = {tag: de_at(tag, CLm) for tag in ('fwd', 'design', 'aft')}
    ctrl['de_cruise'] = {tag: de_at(tag, cases['vtol_cruise']['CL']) for tag in ('fwd', 'design', 'aft')}
    R['ctrl'] = ctrl
    json.dump(R, open(os.path.join(cdir, 'results.json'), 'w'), indent=1)
    return R


if __name__ == '__main__':
    for c in sys.argv[1:]:
        R = run_case(c)
        h, n = R['hand'], R['np']
        print(f"== {c}  b={R['b']}")
        print(f" NP hand {h['NPf']:.3f}  AVL {n['plane']['NPf']:.3f}  wb {n['wingbody']['NPf']:.3f}  wt {n['wingtail']['NPf']:.3f}  w {n['wing']['NPf']:.3f}")
        print(f" SM hand {h['SM']:.3f} AVL {n['plane']['NPf']-(h['xCG']-R['geom']['xLE'])/R['geom']['MAC']:.3f}")
        for cfg in ('vtol', 'plane'):
            s = R['stall'][cfg]
            print(f" {cfg}: Vs hand {h['Vs_v' if cfg=='vtol' else 'Vs_p']:.2f}  AVL-real {s['real']['Vs']:.2f} (CLmax {s['real']['CLmax']:.3f}, y {s['real']['y_first']:.0f})  AVL-xfoil {s['xfoil']['Vs']:.2f}")
        for k, c in R['cases'].items():
            md = c['modes']
            print(f" {k}: V {c['V']:.1f} CL {c['CL']:.3f} a {c['alpha']:.2f} de {c['de']:.2f} L/D {c['LD']:.1f} | " + ", ".join(f"{m}:{md[m]['re']:.2f}{md[m]['im']:+.2f}j" for m in ('short', 'phugoid', 'dutch', 'roll', 'spiral') if m in md))
        print(' ctrl', {k: (round(v, 3) if isinstance(v, float) else v) for k, v in R['ctrl'].items()})
