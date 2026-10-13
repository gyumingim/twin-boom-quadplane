"""Prop-clearance rules for the twin-boom quadplane (read-only on project files).
Output: printed tables used by design/shape/gather_clearance.md.
Run: python design/shape/gather_clearance.py

Part A  dataset clearances (vtol_docs/vtol_dataset.json, core set as in gather_reference_stats.py)
Part B  parametric rule model (ratios from computeDesign, airframe_design.html lines cited in the .md)
Part C  minimum span per lift prop N = 13..18 with a 12" pusher
Part D  cross-check against computeDesign (node, read-only, inputs only)
"""
import json, math, pathlib, re, shutil, statistics as st, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
IN = 25.4

# ---------------------------------------------------------------- Part A
EXCLUDE = {4, 5, 6, 14, 15, 21, 25, 27, 38, 45, 46, 47, 48, 53, 60, 62, 63, 68, 75}
CLONE = {13, 18, 19, 61, 40, 42, 11, 50, 56}


def num(n, k):
    v = n.get(k)
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def part_a():
    d = json.load(open(ROOT / 'vtol_docs/vtol_dataset.json', encoding='utf-8'))
    rows = []
    for i, a in enumerate(d['aircraft']):
        if i in EXCLUDE or i in CLONE:
            continue
        n = a['num']
        b, bs, fw = num(n, 'span_mm'), num(n, 'boom_spacing_mm'), num(n, 'fuselage_width_mm')
        Dl, Dp = num(n, 'lift_prop_in'), num(n, 'pusher_prop_in')
        xf, xr, xp = num(n, 'front_lift_x_mm'), num(n, 'rear_lift_x_mm'), num(n, 'pusher_x_mm')
        cr = num(n, 'root_chord_mm') or num(n, 'mean_chord_mm')
        hv, xs = num(n, 'vtail_height_mm'), num(n, 'stab_le_x_mm')
        if not (b and bs and Dl):
            continue
        R, Rp = Dl * IN / 2, (Dp * IN / 2 if Dp else None)
        r = {'name': a['name'][:34], 'b': b, 'rho': bs / b, 'R': R, 'Dl/b': 2 * R / b}
        if fw: r['cFus'] = bs / 2 - R - fw / 2; r['cFus/R'] = r['cFus'] / R
        if Rp: r['latP'] = bs / 2 - R - Rp; r['Rp/R'] = Rp / R; r['pushBoom'] = bs / 2 - Rp
        if xf is not None and xf < 0: r['gLE/D'] = (-xf - R) / (2 * R)
        if xr is not None and cr: r['gTE/D'] = (xr - R - cr) / (2 * R)
        if xr is not None and xp is not None: r['rearDisk-push/D'] = (xr - R - xp) / (2 * R)
        if xp is not None and cr: r['pushTE/c'] = (xp - cr) / cr
        if hv and Rp: r['hFin/Rp'] = hv / Rp
        if xs is not None and xp is not None and Rp: r['tailLE-push/Dp'] = (xs - xp) / (2 * Rp)
        rows.append(r)
    keys = ['rho', 'Dl/b', 'cFus', 'cFus/R', 'latP', 'Rp/R', 'gLE/D', 'gTE/D', 'rearDisk-push/D',
            'pushTE/c', 'hFin/Rp', 'tailLE-push/Dp']
    print('## A. dataset clearance stats (core set, n per metric)')
    print('| metric | n | min | p25 | median | p75 | max |')
    print('|---|---|---|---|---|---|---|')
    for k in keys:
        v = sorted(r[k] for r in rows if k in r)
        if len(v) < 3:
            continue
        q = st.quantiles(v, n=4)
        fmt = (lambda x: f'{x:.0f}') if k in ('cFus', 'latP') else (lambda x: f'{x:.3f}')
        print(f'| {k} | {len(v)} | {fmt(v[0])} | {fmt(q[0])} | {fmt(q[1])} | {fmt(q[2])} | {fmt(v[-1])} |')
    print()
    print('| aircraft | b | rho | lift" | push" | cFus | latP | gLE/D | gTE/D |')
    print('|---|---|---|---|---|---|---|---|---|')
    for r in sorted(rows, key=lambda r: r['b']):
        if r['b'] > 3200:
            continue
        g = lambda k, f='{:.0f}': (f.format(r[k]) if k in r else '-')
        print(f"| {r['name']} | {r['b']:.0f} | {r['rho']:.3f} | {2*r['R']/IN:.1f} | "
              f"{(2*r['R']*r['Rp/R']/IN) if 'Rp/R' in r else 0:.1f} | {g('cFus')} | {g('latP')} | "
              f"{g('gLE/D','{:.2f}')} | {g('gTE/D','{:.2f}')} |")
    print()


# ---------------------------------------------------------------- Part B
P = dict(
    Dp_in=12.0,      # pusher prop (DECISIONS 2026-10-04)
    rB=12.5,         # boom radius (Ø25 at b 1800, computeDesign boomT)
    kWf=0.072,       # fuselage width / b      (airframe_design.html computeDesign, 2026-10-04 snapshot)
    kHf=0.069,       # fuselage height / b     (airframe_design.html computeDesign, 2026-10-04 snapshot)
    cFus=20.0,       # lift tip ↔ fuselage side (airframe_design.html computeDesign, 2026-10-04 snapshot)
    hMot=50.0,       # boom top → lift prop plane, MN501-S H 34 + 14 (airframe_design.html computeDesign, 2026-10-04 snapshot)
    wake=0.80,       # pusher wake radius / Rp at rear lift disk (pusher_layout.md §2)
    cWake=10.0,      # wake ↔ rear lift disk nearest point (pusher_layout.md §7)
    cPushBoom=15.0,  # pusher tip ↔ boom (airframe_design.html computeDesign, 2026-10-04 snapshot)
    cStab=20.0,      # pusher tip ↔ ∩ stab underside (pusher_layout.md §6)
    rho0=1/3,        # structural/default boom ratio (airframe_design.html computeDesign, 2026-10-04 snapshot)
)


def lateral(b, N, p=P, dz=None):
    """Required boom half-spacing yb (mm) from each lateral rule."""
    R, Rp = N * IN / 2, p['Dp_in'] * IN / 2
    kh = p['kHf'] * b / 125
    zSad, zThr = 62 * kh, 29 * kh                         # ST0 table, airframe_design.html computeDesign
    zB = zSad - p['rB'] - 2
    zProp = zB + p['rB'] + p['hMot']
    if dz is None:
        dz = zProp - zThr
    need = p['wake'] * Rp + p['cWake']
    lat_w = math.sqrt(max(0.0, need * need - dz * dz))
    return {
        'struct': p['rho0'] * b / 2,
        'fus': R + p['kWf'] * b / 2 + p['cFus'],
        'wake3D': R + lat_w,
        'pushBoom': Rp + p['rB'] + p['cPushBoom'],
        'plan2D': R + Rp + 5,                              # old 2D rule (airframe_design.html computeDesign, 2026-10-04 snapshot)
        'dz': dz, 'zThr': zThr, 'zB': zB,
    }


def rho_max(b, ail0=0.40):
    """aileron start y = ail0·b/2 must be ≥ yb + 20 (airframe_design.html computeDesign, 2026-10-04 snapshot)."""
    return ail0 - 40 / b


def min_span(N, rules=('struct', 'fus', 'wake3D', 'pushBoom'), rho_cap=None, p=P, dz=None):
    for b in range(1200, 3001, 5):
        L = lateral(b, N, p, dz)
        yb = max(L[k] for k in rules)
        cap = (rho_cap if rho_cap else rho_max(b)) * b / 2
        if yb <= cap + 1e-9:
            gov = max(rules, key=lambda k: L[k])
            return b, 2 * yb / b, gov
    return None, None, None


def part_bc():
    print('## B. lateral requirement at b 1800 (yb mm), 12" pusher')
    print('| lift" | struct 1/3 | fus | wake3D | pushBoom | 2D old | dz |')
    print('|---|---|---|---|---|---|---|')
    for N in range(13, 19):
        L = lateral(1800, N)
        print(f"| {N} | {L['struct']:.0f} | {L['fus']:.0f} | {L['wake3D']:.0f} | {L['pushBoom']:.0f} | {L['plan2D']:.0f} | {L['dz']:.0f} |")
    print()
    print('## C. minimum span b (mm) for 12" pusher + N" lift')
    cases = [
        ('A rho fixed 1/3 (current)', dict(rules=('fus', 'wake3D', 'pushBoom'), rho_cap=1/3)),
        ('B rho ≤ 0.36', dict(rho_cap=0.36)),
        ('C rho ≤ 0.40-40/b (aileron limit)', dict()),
        ('D like C, dz raised to 132 (wake rule off)', dict(dz=132)),
        ('E old 2D rule, rho ≤ aileron limit', dict(rules=('struct', 'fus', 'plan2D', 'pushBoom'))),
    ]
    print('| lift" | ' + ' | '.join(c[0] for c in cases) + ' |')
    print('|---|' + '---|' * len(cases))
    for N in range(13, 19):
        cells = []
        for _, kw in cases:
            b, rho, gov = min_span(N, **kw)
            cells.append(f'{b} (ρ {rho:.3f}, {gov})' if b else '>3000')
        print(f'| {N} | ' + ' | '.join(cells) + ' |')
    print()


# ---------------------------------------------------------------- Part D
NODE_JS = r"""
const M=require(process.argv[2]); const cases=JSON.parse(process.argv[3]); const out=[];
for(const c of cases){ try{ const D=M.computeDesign(c);
 const W=D.wing,L=D.lift,T=D.tail,B=D.boom,F=D.fus,Pu=D.push;
 out.push({in:c,yb:W.yb,cr:W.cr,xLE:W.xLE,Wf:F.W,L:F.L,R:L.R,inch:L.inch,geoIn:L.geoIn,d:L.d,xf:L.xf,xr:L.xr,zProp:L.zProp,
  rB:B.r,zB:B.z,xPP:Pu.x,zThr:Pu.z,zStabUnder:T.zStabUnder,hf:T.hf,xFinLE:T.xFinLE,xs:T.xs,ch:T.ch,xCG:D.aero.xCG,
  ail1:W.ail.y1,clr:D.clr}); }catch(e){ out.push({in:c,err:String(e)}); } }
console.log(JSON.stringify(out));
"""


def part_d():
    nd = shutil.which('node')
    html = (ROOT / 'design/airframe_design.html').read_text(encoding='utf-8')
    body = next((m.group(1) for m in re.finditer(r'<script[^>]*>(.*?)</script>', html, re.S)
                 if 'function computeDesign' in m.group(1)), None)
    if not nd or body is None:
        print('## D. skipped (node or computeDesign missing)'); return
    cases = [dict(b=b, chord=c, mVtol=5.0, mPlane=4.5, liftMotor='mn501s', liftProp=N)
             for b in (1800, 2000, 2200) for c in (235, 250) for N in (15, 16, 17, 18)]
    with tempfile.TemporaryDirectory() as td:
        lib = pathlib.Path(td) / 'lib.js'; lib.write_text(body, encoding='utf-8')
        run = pathlib.Path(td) / 'run.js'; run.write_text(NODE_JS, encoding='utf-8')
        r = subprocess.run([nd, str(run), str(lib), json.dumps(cases)], capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        print('## D. node failed:', r.stderr[-300:]); return
    res = json.loads(r.stdout.strip().splitlines()[-1])
    Rp = P['Dp_in'] * IN / 2
    print('## D. computeDesign cross-check (mVtol 5.0, pusher forced 12" in our check)')
    print('| b | c | lift" asked→used | yb | Wf | diskFus | dz | wake3D margin | pushBoom | stab-push | frontDiskLE | rearDiskTE | rearDiskPush | rearDiskFin | d | xs-xPP | hf |')
    print('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for o in res:
        if 'err' in o:
            print('| err', o['in'], o['err'][:80]); continue
        c = o['clr']; dz = o['zProp'] - o['zThr']
        wm = math.hypot(o['yb'] - o['R'], dz) - (P['wake'] * Rp + P['cWake'])
        print(f"| {o['in']['b']} | {o['cr']} | {o['in']['liftProp']}→{o['inch']} | {o['yb']:.0f} | {o['Wf']:.0f} | "
              f"{c['diskFus']:.0f} | {dz:.0f} | {wm:.0f} | {o['yb']-o['rB']-Rp:.0f} | {o['zStabUnder']-(o['zThr']+Rp):.0f} | "
              f"{c['frontDiskLE']:.0f} | {c['rearDiskTE']:.0f} | {c['rearDiskPusher']:.0f} | {c['rearDiskFin']:.0f} | {o['d']} | {o['xs']-o['xPP']:.0f} | {o['hf']} |")
    print()


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    part_a(); part_bc(); part_d()
