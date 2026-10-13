"""AVL analysis driver.  python run_avl.py <casedir> [<casedir> ...]
casedir (under ../avl) must contain geom.json from dump_geom.js.  Writes results.json into casedir."""
import json, os, sys, re, math, subprocess, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from avl_model import write_avl, mass_items, balance, write_mass, POL, NU, G, RHO
from geom_hash import shape_hash, case_hash
import datetime, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
AVL = os.path.join(HERE, '..', 'tools', 'avl352.exe')
CDO_EXTRA = {'vtol': 0.025, 'plane': 0.012}   # fallback only (old geom.json without aero.fPar)
# rev3.4 (2026-10-08): extra parasite drag now comes from computeDesign aero.fPar/fParts (flat-plate areas, m^2):
#   CDo_extra = 1.10*(sum fParts - tail)/S  (tail profile drag is already in AVL via CDCL).
#   Boom legs: computeDesign's 'gear' term (0.003*b/1800 m^2, inherited from the old belly arch gear) is replaced by
#   leg_drag() below (rev3.5: 4 x O18 carbon tube + PLA saddle elbow with R16 boss + foot). Both values are kept in results.json.
#   rev3.6 (2026-10-09): legs are faired by default (computeDesign legFair) -> cdo_extra uses leg_drag f_fair_mid (CAD sub-part CDs, LEG_CD_FAIR).
NU_AIR = 1.5e-5
LEG_CD = {'tube': (0.9, 1.0, 1.2), 'elbow': (0.7, 0.9, 1.1), 'foot': (0.6, 0.8, 1.0)}   # (low, mid, high)
# rev3.6 faired legs (iface_legs.py 2026-10-09: teardrop fairing t 20 / c 60 on the tube, tail behind the elbow socket boss only
# (z = boss bottom .. cone bottom), foot boss tail (foot top .. foot boss top), clamp body vertical edges 45 deg chamfer 4 (CLAMP_CH)).
# CD per sub-part (low, mid, high), each on its own frontal area - estimates (Hoerner, Fluid-Dynamic Drag 1965, ch.3 cylinders
# with afterbody/splitter, ch.6 streamline struts; ch.8 protuberances in a boundary layer):
LEG_CD_FAIR = {'fair': (0.07, 0.10, 0.16),        # t/c 0.33 strut at Re_c ~9e4 (laminar bubble risk -> high 0.16), on fairT x L
               'boss_tail': (0.45, 0.60, 0.80),   # R16 boss + 16 deg wedge tail starting inside the shoulder (y 11 vs R 16)
               'cone': (0.70, 0.90, 1.10),        # no tail on the cone (CAD: 'cone top would be +4 g')
               'clamp': (0.40, 0.60, 0.90),       # 45-wide block, 4 mm edge chamfers, sits in the boom boundary layer (~10 mm)
               'foot_disc': (0.60, 0.80, 1.00),   # O36 disc unchanged
               'foot_tail': (0.35, 0.50, 0.70)}   # foot cone + boss with tail


# rev3.5 CAD detail of the elbow lower half and the foot (design/cad/iface_legs.py, 2026-10-09; read-only copy - keep in step):
LEG_CAD = {'clamp_half_w': 22.5, 'cap_top': 4.0, 'cap_flange_t': 8.0, 'split_gap': 1.0, 'low_below': 6.0, 'cone_h': 14.0,
           'cone_r_top': 21.5, 'foot_d': 36.0, 'foot_cone': 6.0, 'foot_boss_r': 13.5, 'foot_boss_over': 2.0}


def leg_drag(g, V):
    """Parasite drag (flat-plate area f = CD*A, m^2) of the 4 boom legs, estimate.
    rev3.5 (2026-10-09): leg tube O18 (computeDesign LEG.tube), elbow socket boss R bossR (16, FEA) + cone + saddle clamp,
    foot = disc O36 + cone + boss R13.5 (CAD iface_legs / parts_small). Frontal areas from the CAD shapes:
      tube : bare tube between elbow boss bottom and foot boss top, subcritical cylinder Re_d ~2.5e4 -> CD 0.9/1.0/1.2
             (Hoerner, Fluid-Dynamic Drag 1965, ch.3; ends closed by elbow and foot so little end relief).
      elbow: boss (2 bossR x (sock - cone_h)) + cone (bossR -> 21.5, cone_h - 2.5) + clamp block 45 wide from
             boom bottom - 6 to flange top (boom + 0.5 + 8) + cap arch above, minus the boom disc (boom upstream shields it).
             Bluff short body CD 0.7/0.9/1.1.
      foot : disc O36 x footT + cone (36-4 -> 27) x 6 + boss O27 up to footT + footSock + 2. Short cylinder CD 0.6/0.8/1.0.
    No shielding credit for the rear legs (~50 d behind the front ones), no lift-prop / wing upwash corrections.
    Also returns f_cd_formula = computeDesign legDrag formula (elbow socket wall 3, foot 36 x 26) for comparison."""
    lg = ((g['fus'].get('gear') or {}).get('legs')) or None
    if not lg:
        return None
    C = LEG_CAD; mm2 = 1e-6; D = lg['tube']['D']
    rb = (g.get('boom') or {}).get('r', 12.5); Rb = lg.get('bossR', 12.5)
    foot_top = lg.get('footT', 6) + lg.get('footSock', 20) + C['foot_boss_over']   # foot boss top above ground
    L_exp = lg['Lcant'] - foot_top                      # Lcant = elbow boss bottom above ground
    A_tube = D * L_exp * mm2
    boss = 2 * Rb * (lg['sock'] - C['cone_h'])                                # elbow bottom .. cone bottom (sockTop - cone_h)
    cone_h = C['cone_h'] - (C['low_below'] - lg.get('sockTop', 3)) + 0.5       # cone top = block bottom + 0.5
    cone = (Rb + C['cone_r_top']) * cone_h
    z_flange = C['low_below'] + 2 * rb - rb + C['split_gap'] / 2 + C['cap_flange_t']   # block height from block bottom to flange top
    ra = rb + C['cap_top']; hf = C['split_gap'] / 2 + C['cap_flange_t']
    arch = ra * ra * (math.acos(hf / ra)) - hf * math.sqrt(ra * ra - hf * hf)      # circular segment of the cap arch above the flange
    block = 2 * C['clamp_half_w'] * z_flange + arch - math.pi * rb * rb
    A_elbow = (boss + cone + block) * mm2
    fd = C['foot_d']; rf = C['foot_boss_r']
    A_foot = (fd * lg.get('footT', 6) + (fd - 4 + 2 * rf) / 2 * C['foot_cone']
              + 2 * rf * (lg.get('footSock', 20) + C['foot_boss_over'] - C['foot_cone'])) * mm2
    out = {'n': 4, 'D': D, 'bossR': Rb, 'L_exp': L_exp, 'Re_d': V * D * 1e-3 / NU_AIR, 'A_tube': A_tube, 'A_elbow': A_elbow, 'A_foot': A_foot,
           'A_elbow_parts_mm2': {'boss': boss, 'cone': cone, 'clamp': block}, 'A_frontal_total': 4 * (A_tube + A_elbow + A_foot), 'CD': LEG_CD,
           'src': 'rev3.5 CAD (iface_legs BOSS_R 16, tube O18) frontal areas, CD estimates'}
    for i, k in enumerate(('low', 'mid', 'high')):
        out['f_' + k] = 4 * (LEG_CD['tube'][i] * A_tube + LEG_CD['elbow'][i] * A_elbow + LEG_CD['foot'][i] * A_foot)
    out['f_tube_mid'] = 4 * LEG_CD['tube'][1] * A_tube
    # rev3.5 option kept for comparison: fairing on the bare tube only (CD 0.10 on the tube diameter), elbow/foot bare
    out['f_tube_fair_only'] = 4 * (0.10 * A_tube + LEG_CD['elbow'][1] * A_elbow + LEG_CD['foot'][1] * A_foot)
    # rev3.6 faired legs (CAD): fairing frontal = fairT x (L_exp - 2 gaps 0.5); sub-part areas as above, foot split into disc / cone+boss
    fT = lg.get('fairT', 20.0); A_fair = fT * (L_exp - 1.0) * mm2
    foot_disc = fd * lg.get('footT', 6); foot_tail = A_foot / mm2 - foot_disc
    parts = {'fair': A_fair, 'boss_tail': boss * mm2, 'cone': cone * mm2, 'clamp': block * mm2, 'foot_disc': foot_disc * mm2, 'foot_tail': foot_tail * mm2}
    out['fair_parts_A'] = parts; out['CD_fair'] = LEG_CD_FAIR; out['fairT'] = fT; out['Re_fair_c'] = V * lg.get('fairC', 60.0) * 1e-3 / NU_AIR
    for i, k in enumerate(('low', 'mid', 'high')):
        out['f_fair_' + k] = 4 * sum(LEG_CD_FAIR[n][i] * a for n, a in parts.items())
    out['f_fair_parts_mid'] = {n: 4 * LEG_CD_FAIR[n][1] * a for n, a in parts.items()}
    out['f_faired_mid'] = out['f_fair_mid']    # name used by older reports
    # computeDesign rev3.6 legDrag (fairCD 0.10 on fairT x L, shapeK 0.4 on the whole elbow + foot)
    cdl = (g.get('aero') or {}).get('legDrag') or {}
    out['cd_legDrag'] = {k: cdl.get(k) for k in ('f', 'fBare', 'fFaired', 'fair', 'fairCD', 'shapeK', 'Lexp')}
    # computeDesign legDrag formula (rev3.4b, same as the 302f791 estimate): elbow = socket wall 3 + 6*clampL, foot 36 x 26
    Lx = lg['Lcant'] - (lg.get('footT', 6) + lg.get('footSock', 20))
    out['f_cd_formula'] = 4 * (1.0 * D * Lx + 0.9 * ((D + 6.2) * (lg['sock'] + lg.get('sockTop', 3)) + 6 * lg['clampL'])
                               + 0.8 * 36 * (lg.get('footT', 6) + lg.get('footSock', 20))) * mm2
    return out


def cdo_extra(g, cfg, V, legs=None):
    """returns (CDo_extra used in AVL, breakdown dict)"""
    a = g['aero']; S = g['wing']['S'] * 1e-6
    fp = a.get('fParts')
    if not fp:
        return CDO_EXTRA[cfg], {'source': 'fallback constant'}
    k = 1.10
    base = {n: v for n, v in fp.items() if n != 'tail'}
    f_cd = k * sum(base.values())                       # computeDesign assumption (gear = old allowance)
    ld = leg_drag(g, V)
    if legs is None:   # rev3.6: follow computeDesign legFair (faired legs -> CAD faired estimate, else bare)
        legs = 'fair_mid' if ((g['fus'].get('gear') or {}).get('legs') or {}).get('fair') else 'mid'
    f_legs = ld['f_' + legs] if (ld and legs) else fp.get('gear', 0)
    f_new = f_cd - k * fp.get('gear', 0) + k * f_legs
    if cfg == 'plane':                                   # VTOL parts off: no stopped lift motors / props
        dv = k * (fp.get('liftMot', 0) + fp.get('liftProp', 0)); f_new -= dv; f_cd -= dv
    return f_new / S, {'source': 'computeDesign fParts (tail removed) x1.10, gear -> boom-leg estimate (' + str(legs) + ')', 'legs_case': legs, 'f_cd': f_cd, 'f_new': f_new,
                       'f_legs': f_legs, 'f_gear_cd': fp.get('gear', 0), 'CDo_cd': f_cd / S, 'CDo_new': f_new / S, 'legs': ld}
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
    xdes = a.get('xCGfly', a['xCG'])     # flight CG target (REQUIREMENTS: computeDesign xCGfly, battery sets it)
    R = {'b': w['b'], 'inputs': g['inputs'], 'hand': {k: a.get(k) for k in ('NPf', 'SM', 'Vh', 'Vv', 'Vs_v', 'Vs_p', 'aw', 'at', 'deps', 'dFus', 'etaT', 'xCG', 'xNP', 'Vcr', 'alphaF', 'itExact', 'iEff', 'CLcr', 'cgFwd', 'cgAft', 'xCGfly', 'fPar', 'fParts', 'LDmax', 'VLDmax', 'eOsw')},
         'xdes': xdes, 'checks': g.get('checks'), 'gear': (g['fus'].get('gear') or {}).get('type'),
         'geom': {'S': w['S'], 'MAC': MAC, 'AR': w['AR'], 'cr': w['cr'], 'ct': w['ct'], 'xLE': xLE, 'Sht': t['Sht'], 'Sv': t['Sv'], 'ch': t['ch'], 'bs': t['bs'], 'Bfc': t.get('Bfc'), 'cant': t.get('cant'), 'Vh': t.get('Vh'), 'Vv': t.get('Vv'), 'VvCos2': t.get('VvCos2'), 'elevC': t['elevC'], 'rudC': t['rudC'], 'afS': t['afS'], 'Wf': g['fus']['W'], 'L': g['fus']['L'], 'CLe': w['CLe']}}
    snap = os.path.join(HERE, 'design_snapshot.js')
    R['hash'] = dict(shape=shape_hash(w, t), case=case_hash(g),
                     design_src=hashlib.sha256(open(snap, 'rb').read()).hexdigest()[:12] if os.path.exists(snap) else None,
                     run=datetime.datetime.now().isoformat(timespec='seconds'))
    R['geom'].update(dih=w['dih'], inc0=w['inc0'], incTip=w['incTip'], yb=w['yb'])
    if 'variant' in g: R['variant'] = g['variant']
    clean(cdir, '*.txt'); clean(cdir, '*.eig')
    write_avl(g, os.path.join(cdir, 'plane.avl'), xcg=xdes)
    write_avl(g, os.path.join(cdir, 'wingbody.avl'), tail=False, xcg=xdes)
    write_avl(g, os.path.join(cdir, 'wingtail.avl'), body=False, xcg=xdes)
    write_avl(g, os.path.join(cdir, 'wing.avl'), body=False, tail=False, xcg=xdes)
    clean(cdir, '*.mass')
    # quadplane: the aircraft flies with the lift motors on, so 'plane' (VTOL parts removed) only when mPlane differs
    CFGS = ['vtol'] + (['plane'] if abs(g['inputs']['mPlane'] - g['inputs']['mVtol']) > 1e-6 else [])
    R['cfgs'] = CFGS
    mass = {}
    for cfg in CFGS:
        m = g['inputs']['mVtol'] if cfg == 'vtol' else g['inputs']['mPlane']
        it = mass_items(g, cfg); r = balance(it, m, xdes); write_mass(it, os.path.join(cdir, cfg + '.mass'), f"{cfg} b={w['b']}")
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
    CGS = [('design', xdes), ('fwd', a['cgFwd']), ('aft', a['cgAft'])] + ([('hov', a['xCG'])] if abs(a['xCG'] - xdes) > 0.5 else [])
    R['cg_tags'] = {t: x for t, x in CGS}
    for tag, xcg in CGS:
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
    for cfg in CFGS:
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
    for cfg in CFGS:
        m = mass[cfg]['m']; Vs = stall[cfg]['real']['Vs']
        for tag, V in (('cruise', a['Vcr']), ('slow', 1.3 * Vs), ('nearstall', 1.1 * Vs)):
            CL = 2 * m * G / (RHO * V * V * S)
            k = f"{cfg}_{tag}"
            cdo, cdo_b = cdo_extra(g, cfg, V)
            cmds = (f"LOAD plane.avl\nMASS {cfg}.mass\nMSET 0\nOPER\nA C {CL:.5f}\nD2 PM 0\nM\nV {V:.4f}\nCD {cdo:.5f}\n\n"
                    f"X\nST st_{k}.txt\nFT ft_{k}.txt\n\nMODE\nN\nW\neig_{k}.eig\n\n")
            log = avl(cmds, cdir, 'case_' + k)
            st = parse_kv(os.path.join(cdir, f'st_{k}.txt')); ft = parse_kv(os.path.join(cdir, f'ft_{k}.txt'))
            modes, raw = parse_modes(log)
            cases[k] = dict(V=V, CL=CL, alpha=ft['Alpha'], de=ft['elevator'], CD=ft['CDtot'], CDi=ft['CDind'], CDv=ft['CDvis'], e=ft.get('e'),
                            LD=CL / ft['CDtot'], CDo_extra=cdo, CDo_detail={kk: vv for kk, vv in cdo_b.items() if kk != 'legs'},
                            LD_cd_gear=CL / (ft['CDtot'] - cdo + cdo_b.get('CDo_cd', cdo)),   # same case with computeDesign's old gear allowance
                            st=st, modes=modes, eig=[(q['re'], q['im'], q['axis']) for q in raw])
    R['legs'] = leg_drag(g, a['Vcr'])
    R['cases'] = cases

    # ---- 5. control authority (from vtol cruise derivatives; all per degree)
    st = cases['vtol_cruise']['st']
    rad = 180 / math.pi
    Clda, Cnda, Cmde, CLde, Cndr, Clr_dr, CYdr = st['Cld01'], st['Cnd01'], st['Cmd02'], st['CLd02'], st['Cnd03'], st['Cld03'], st['CYd03']
    Clp, Cnb, Clb, CYb = st['Clp'], st['Cnb'], st['Clb'], st['CYb']
    ctrl = {}
    ctrl['pb2V_15'] = abs(Clda * 15 / Clp)
    for k in [c_ for c_ in cases if not c_.endswith('nearstall')]:
        c = cases[k]; ctrl['p_15_' + k] = ctrl['pb2V_15'] * 2 * c['V'] / (w['b'] * mm) * rad   # deg/s
    ctrl['adverse_yaw_ratio'] = Cnda / Clda
    # steady sideslip: Cnb*beta + Cndr*dr = 0  (beta in rad, dr deg) -> beta per deg rudder
    ctrl['beta_per_dr'] = -Cndr / (Cnb / rad)
    ctrl['beta_25'] = abs(ctrl['beta_per_dr'] * 25)
    for k in [c_ for c_ in cases if c_.endswith('_slow')]:
        ctrl['xwind_' + k] = cases[k]['V'] * math.tan(ctrl['beta_25'] * math.pi / 180)
    ctrl['Cmde'] = Cmde; ctrl['Clda'] = Clda; ctrl['Cndr'] = Cndr; ctrl['Cnda'] = Cnda
    # rev3.8 (canted fins, review H1 / plan R5, M7): rudder -> roll coupling and directional/lateral static stability (per deg / per rad as AVL)
    ctrl.update(Cldr=Clr_dr, CYdr=CYdr, CLde=CLde, Cnb=Cnb, Clb=Clb, CYb=CYb, Clp=Clp, Cma=st['Cma'], CLa=st['CLa'],
                Cldr_over_Cndr=Clr_dr / Cndr if Cndr else None)
    # elevator range: de at CLmax(real) for fwd CG
    def de_at(tag, CLq):
        rows = R['sweep'][tag]
        for i in range(1, len(rows)):
            if rows[i]['CL'] >= CLq:
                f = (CLq - rows[i - 1]['CL']) / (rows[i]['CL'] - rows[i - 1]['CL']); return rows[i - 1]['de'] + f * (rows[i]['de'] - rows[i - 1]['de'])
        r0, r1 = rows[-2], rows[-1]; return r1['de'] + (CLq - r1['CL']) * (r1['de'] - r0['de']) / (r1['CL'] - r0['CL'])
    CLm = stall['vtol']['real']['CLmax']
    ctrl['de_stall'] = {tag: de_at(tag, CLm) for tag in R['cg_tags']}
    ctrl['de_cruise'] = {tag: de_at(tag, cases['vtol_cruise']['CL']) for tag in R['cg_tags']}
    DE_MAX = 20.0   # computeDesign servo-torque throw for the elevator (tqEle ... 20 deg)
    ctrl['de_max'] = DE_MAX; ctrl['de_stall_worst_tag'] = min(ctrl['de_stall'], key=ctrl['de_stall'].get)
    ctrl['de_margin_stall'] = DE_MAX - abs(ctrl['de_stall'][ctrl['de_stall_worst_tag']])
    R['ctrl'] = ctrl
    json.dump(R, open(os.path.join(cdir, 'results.json'), 'w'), indent=1)
    return R


if __name__ == '__main__':
    for c in sys.argv[1:]:
        R = run_case(c)
        h, n = R['hand'], R['np']
        print(f"== {c}  b={R['b']}  shape {R['hash']['shape']}  case {R['hash']['case']}")
        print(f" NP hand {h['NPf']:.3f}  AVL {n['plane']['NPf']:.3f}  wb {n['wingbody']['NPf']:.3f}  wt {n['wingtail']['NPf']:.3f}  w {n['wing']['NPf']:.3f}")
        print(f" SM hand(xCG) {h['SM']:.3f}  AVL @xdes {R['xdes']} {n['plane']['NPf']-(R['xdes']-R['geom']['xLE'])/R['geom']['MAC']:.3f}  Xnp {n['plane']['Xnp']:.1f}")
        for cfg in R['cfgs']:
            s = R['stall'][cfg]
            print(f" {cfg}: Vs hand {h['Vs_v' if cfg=='vtol' else 'Vs_p']:.2f}  AVL-real {s['real']['Vs']:.2f} (CLmax {s['real']['CLmax']:.3f}, y {s['real']['y_first']:.0f})  AVL-xfoil {s['xfoil']['Vs']:.2f}")
        for k, c in R['cases'].items():
            md = c['modes']
            print(f" {k}: V {c['V']:.1f} CL {c['CL']:.3f} a {c['alpha']:.2f} de {c['de']:.2f} L/D {c['LD']:.1f} | " + ", ".join(f"{m}:{md[m]['re']:.2f}{md[m]['im']:+.2f}j" for m in ('short', 'phugoid', 'dutch', 'roll', 'spiral') if m in md))
        print(' ctrl', {k: (round(v, 3) if isinstance(v, float) else v) for k, v in R['ctrl'].items()})
