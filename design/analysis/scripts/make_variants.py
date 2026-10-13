"""Dihedral / washout what-if cases for the spiral-mode check (audit item 8).
python make_variants.py ../avl/b1800
Copies <base>/geom.json into ../avl/<base>_<tag>/geom.json with the outer-panel dihedral and
tip incidence changed. computeDesign itself is not changed (dih 0, washout 4 deg are the frozen design).
Outer panel = y from yb to b/2 (same as computeDesign: centre section flat, outer panels tilt).
LE height at the tip: + (b/2 - yb)*tan(dih); incidence change rotates the tip section about 25 % chord,
so the LE moves up by 0.25*c*sin(d_inc)."""
import json, math, os, sys, copy

VARIANTS = [  # tag, outer dihedral (deg), washout (deg) = inc0 - incTip
    ('wo1.5', 0, 1.5),
    ('wo0', 0, 0.0),
    ('dih2', 2, 4.0),
    ('dih1_wo1.5', 1, 1.5),
    ('dih2_wo1.5', 2, 1.5),
]


def make(base):
    g0 = json.load(open(os.path.join(base, 'geom.json'), encoding='utf-8'))
    w0 = g0['wing']; half = w0['b'] / 2; so = half - w0['yb']
    out = []
    for tag, dih, wo in VARIANTS:
        g = copy.deepcopy(g0); w = g['wing']
        inc_tip = w0['inc0'] - wo
        d_inc = inc_tip - w0['incTip']
        dz = so * math.tan(math.radians(dih - w0['dih'])) + 0.25 * w0['ct'] * math.sin(math.radians(d_inc))
        w['dih'] = dih; w['incTip'] = inc_tip
        w['zLEtip'] = w0['zLEtip'] + dz
        g['variant'] = dict(tag=tag, dih=dih, washout=wo, base=os.path.basename(os.path.normpath(base)))
        d = os.path.normpath(base) + '_' + tag
        os.makedirs(d, exist_ok=True)
        json.dump(g, open(os.path.join(d, 'geom.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        out.append(d); print(d, 'dih', dih, 'washout', wo, 'incTip', inc_tip, 'zLEtip', round(w['zLEtip'], 2))
    return out


if __name__ == '__main__':
    for b in sys.argv[1:]: make(b)
