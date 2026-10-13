"""Proportion statistics from vtol_docs/vtol_dataset.json (read only).
Output: printed tables used by gather_reference.md. Run: python design/shape/gather_reference_stats.py
Coordinates in dataset: x measured from wing root LE, + aft (mm)."""
import json, statistics as st, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
d = json.load(open(ROOT/'vtol_docs/vtol_dataset.json', encoding='utf-8'))
A = d['aircraft']
# Not ∩/U-tail + single pusher + 4 lift on the boom (excluded from CORE)
EXCLUDE = {4:'H-tail',5:'H-tail, 8 rotor',6:'H-tail',14:'H-tail',15:'H-tail, 8 rotor',21:'H-tail',
           25:'H-tail',27:'8 rotor',38:'separate lift arms',45:'tractor, not pusher',46:'inv-V tail',
           47:'H-tail',48:'inv-V tail',53:'inv-V tail',60:'8 rotor',62:'H-tail',63:'8 rotor',
           68:'inv-V tail',75:'H-tail'}
# clones (same mould) -> keep first index only
CLONE = {13:1,18:1,19:1,61:1, 40:22,42:22, 11:10, 50:49, 56:55}
def f(n,k):
    v=n.get(k); return v if isinstance(v,(int,float)) and v>0 else None
def ratios(n):
    b=f(n,'span_mm'); c=f(n,'mean_chord_mm'); S=f(n,'wing_area_dm2')
    if c is None and b and S: c=S*1e4/b
    r={}
    def put(name,val):
        if val is not None: r[name]=val
    L=f(n,'length_mm'); Lf=f(n,'fuselage_length_mm'); bs=f(n,'boom_spacing_mm'); bl=f(n,'boom_length_mm')
    D=f(n,'lift_prop_in'); Dp=f(n,'pusher_prop_in')
    xf=n.get('front_lift_x_mm'); xr=n.get('rear_lift_x_mm'); xp=n.get('pusher_x_mm'); le=f(n,'wing_le_from_nose_mm')
    hs=f(n,'htail_span_mm'); hc=f(n,'htail_chord_mm'); Sh=f(n,'htail_area_dm2'); hv=f(n,'vtail_height_mm'); lt=f(n,'tail_arm_mm')
    fw=f(n,'fuselage_width_mm'); cs=f(n,'center_section_span_mm'); xs=n.get('stab_le_x_mm')
    if b:
        put('L/b', L and L/b); put('Lfus/b', Lf and Lf/b); put('boomSpacing/b', bs and bs/b)
        put('boomLen/b', bl and bl/b); put('Dlift/b', D and D*25.4/b); put('Dpush/b', Dp and Dp*25.4/b)
        put('motorPitch(xr-xf)/b', (xf is not None and xr is not None) and (xr-xf)/b or None)
        put('tailArm/b', lt and lt/b); put('fusWidth/b', fw and fw/b)
        put('AR', f(n,'aspect_ratio') or (S and b*b/(S*1e4)))
    if c:
        put('xFrontLift/c', xf is not None and xf/c or None); put('xRearLift/c', xr is not None and xr/c or None)
        put('xPusher/c', xp is not None and xp/c or None); put('noseToLE/c', le and le/c)
        put('xStabLE/c', xs is not None and xs/c or None); put('tailArm/c', lt and lt/c)
        put('fusWidth/c', fw and fw/c); put('Lfus/c', Lf and Lf/c)
    if bs:
        put('htailSpan/boomSpacing', hs and hs/bs); put('finHeight/boomSpacing', hv and hv/bs)
        put('Dlift/boomSpacing', D and D*25.4/bs); put('centreSection/boomSpacing', cs and cs/bs)
        put('Dpush/boomSpacing', Dp and Dp*25.4/bs)
    if D and xf is not None and xr is not None: put('motorPitch/Dlift', (xr-xf)/(D*25.4))
    if Lf and le: put('noseToLE/Lfus', le/Lf)
    if le and xf is not None: put('frontMotorAheadOfNose/c (+=motor ahead of nose)', c and (-(xf)-le)/c)
    if bs and fw and D: put('liftTipToFuselageGap/Dlift', (bs/2-fw/2-D*25.4/2)/(D*25.4))
    if bs and D: put('liftTipGapBetweenBooms/Dlift (bs-D)/D', (bs-D*25.4)/(D*25.4))
    if xp is not None and xr is not None and xf is not None and D: put('pusherPlane between motors (xp-xf)/(xr-xf)', (xp-xf)/(xr-xf))
    if le and Lf: put('podTailBehindLE/Lfus', (Lf-le)/Lf)
    if hv and D: put('finHeight/Dlift', hv/(D*25.4))
    if lt and D: put('tailArm/Dlift', lt/(D*25.4))
    if Sh and S and lt and c: put('Vh', Sh*lt/(S*c))
    if hv and S and lt and b:
        fc = hc or (Sh*1e4/hs if Sh and hs else None)
        if fc: put('Vv_est(2 fins, fin chord=stab chord)', 2*hv*fc*1e-4*lt/(S*b))
    if Sh and S: put('Sh/S', Sh/S)
    if hc and c: put('htailChord/c', hc/c)
    if xp is not None and c: put('pusherBehindTE/c', (xp-c)/c)
    return r
def table(idxs,label):
    rows={}
    for i in idxs:
        for k,v in ratios(A[i]['num']).items(): rows.setdefault(k,[]).append((v,i))
    print(f'\n## {label}  (n aircraft={len(idxs)})')
    print('| ratio | n | median | P25 | P75 | min | max |')
    print('|---|---|---|---|---|---|---|')
    for k,vs in rows.items():
        x=sorted(v for v,_ in vs)
        q=st.quantiles(x,n=4) if len(x)>=4 else [x[0],st.median(x),x[-1]]
        print(f'| {k} | {len(x)} | {st.median(x):.3f} | {q[0]:.3f} | {q[2]:.3f} | {x[0]:.3f} | {x[-1]:.3f} |')
core=[i for i in range(len(A)) if i not in EXCLUDE and i not in CLONE]
small=[i for i in core if (f(A[i]['num'],'span_mm') or 1e9)<=3000]
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    print('CORE:',[ (i,A[i]['name'][:28]) for i in core])
    table(core,'CORE: ∩/U tail + single rear pusher + 4 lift, clones removed')
    table(small,'SMALL: CORE with span <= 3000 mm')
    table([0,1,2],'MUGIN GV293 / GV360 / GV400')
    for i in [2,0,1,12,22,26,28,7]:
        print(f'\n### {i} {A[i]["name"][:40]}'); 
        for k,v in ratios(A[i]['num']).items(): print(f'  {k}: {v:.3f}')
