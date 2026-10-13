"""Geometry hash for AVL inputs (audit item 8).

shape_hash : aerodynamic shape only, positions relative to the wing LE / spar height
             (wing b, chord, taper, incidence, dihedral, aileron; tail size and position
             relative to the wing). Does not change with mass or nose extension.
             Same keys can be read from design/cad/geom_*.json (G.wing / G.tail), so the
             CAD cache and the AVL run can be compared.
case_hash  : shape_hash + mass inputs + CG + fuselage length (everything AVL sees).
"""
import hashlib, json


def _r(v, n=2):
    return None if v is None else round(float(v), n)


def shape_dict(wing, tail):
    w, t = wing, tail
    xLE, z0 = w['xLE'], w['zTube0']
    return {
        'wing': {k: _r(w.get(k)) for k in ('b', 'cr', 'ct', 'yb', 'inc0', 'incTip', 'dih')},
        'ail': {k: _r((w.get('ail') or {}).get(k), 3) for k in ('y1', 'y2', 'hinge')},
        'tail': {'type': t.get('type'), 'dxs': _r(t['xs'] - xLE), 'dzs': _r(t['zStabCL'] - z0), 'ch': _r(t['ch']), 'bs': _r(t['bs']),
                 'cfr': _r(t['cfr']), 'cft': _r(t['cft']), 'dxFin': _r(t['xFinLE'] - xLE), 'elevC': _r(t['elevC']), 'rudC': _r(t['rudC']),
                 'tcS': _r(t['tcS'], 3), 'tcF': _r(t['tcF'], 3)},
    }


def h12(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=True).encode()).hexdigest()[:12]


def shape_hash(wing, tail):
    return h12(shape_dict(wing, tail))


def case_hash(g):
    d = shape_dict(g['wing'], g['tail'])
    d['mass'] = {'mVtol': _r(g['inputs']['mVtol']), 'mPlane': _r(g['inputs']['mPlane'])}
    d['cg'] = _r(g['aero']['xCG'] - g['wing']['xLE'])
    d['fus'] = {'L': _r(g['fus']['L']), 'W': _r(g['fus']['W']), 'dxLE': _r(g['wing']['xLE'])}
    return h12(d)
