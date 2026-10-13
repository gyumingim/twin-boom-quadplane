"""Build ../aero_report.html and ../aero_summary.md from ../avl/*/results.json, ../avl/b2050/leg_range.json, ../xfoil/polars.json
rev3.8 (2026-10-12): b 2050, chord 235, GV293-style pi tail (fins canted 15 deg inward, LE/TE sweep 14/12, stab span Bfc, NACA 0012,
elevator split in 2 (one AVL control), elevator/rudder 0.30 chord), boom legs O18 + fairings, VTOL 8.9 / 9.25 / 9.4 kg (9.25 = calculator default
after rev3.8), flight CG = computeDesign xCGfly; span comparison b1500/1800/2200 at the same 9.25 kg.
Comparison with the previous tail: ../avl/ref_rev3.6.json (compact copy of the rev3.6 AVL results, git 0ffb9e0; same tail through rev3.7a).
computeDesign legDrag now uses the CAD sub-part CDs (f = run_avl.leg_drag f_fair_mid)."""
import json, os, math, html, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); AN = os.path.join(HERE, '..')
MAIN = 'b2050'
MASS_CASES = ['b2050_m8.9', 'b2050', 'b2050_m9.4']
SPAN_CASES = ['b1500', 'b1800', 'b2050', 'b2200']
CASES = sorted(set(MASS_CASES + SPAN_CASES))
R = {c: json.load(open(os.path.join(AN, 'avl', c, 'results.json'), encoding='utf-8')) for c in CASES}
GM = json.load(open(os.path.join(AN, 'avl', MAIN, 'geom.json'), encoding='utf-8'))
LR = json.load(open(os.path.join(AN, 'avl', MAIN, 'leg_range.json'), encoding='utf-8'))
POL = json.load(open(os.path.join(AN, 'xfoil', 'polars.json')))
G, RHO = 9.81, 1.225
DE_MAX = 20.0
r0 = R[MAIN]; h0 = r0['hand']; g0 = r0['geom']; MAC = g0['MAC']; XLE = g0['xLE']


def f(v, n=2):
    return '—' if v is None else f"{v:.{n}f}"


def pct(x):
    return (x - XLE) / MAC * 100


def derived(c):
    r = R[c]; h = r['hand']; g = r['geom']; np_ = r['np']
    xd = r.get('xdes', h['xCG']); xcgf = (xd - g['xLE']) / g['MAC']
    tail = np_['plane']['NPf'] - np_['wingbody']['NPf']
    np_eta = np_['wingbody']['NPf'] + 0.9 * tail          # AVL tail efficiency 1.0 -> 0.9 (viscous wake), estimate
    return dict(xd=xd, xcgf=xcgf, NP=np_['plane']['NPf'], SM=np_['plane']['NPf'] - xcgf, NP_eta=np_eta, SM_eta=np_eta - xcgf,
                SM_hand=h['NPf'] - xcgf, tail=tail, deps=1 - r['downwash']['ratio'])


D = {c: derived(c) for c in CASES}
d0 = D[MAIN]
st0 = r0['stall']['vtol']['real']
c0 = r0['ctrl']
cr0 = r0['cases']['vtol_cruise']; sl0 = r0['cases']['vtol_slow']; ns0 = r0['cases']['vtol_nearstall']
LEG = r0['legs']
cdd = cr0['CDo_detail']
S0 = g0['S'] * 1e-6


def lr(label, m):
    for q in LR['rows']:
        if q['label'] == label and abs(q['m'] - m) < 1e-6: return q


def ld_curve(c, cdo):
    """L/D vs V from the trimmed AVL sweep (CDi + CDvis) + extra parasite CDo"""
    r = R[c]; S = r['geom']['S'] * 1e-6; m = r['mass']['vtol']['m']; out = []
    for row in r['sweep']['design']:
        V = math.sqrt(2 * m * G / (RHO * S * row['CL']))
        out.append((V, row['CL'] / (row['CDi'] + row['CDv'] + cdo)))
    return out


CDO_CD = cdd['CDo_cd']; CDO_LEG = cdd['CDo_new']
k11 = 1.10
CDO_BARE = CDO_CD + k11 * (LEG['f_mid'] - cdd['f_gear_cd']) / S0
CDO_LOW = CDO_CD + k11 * (LEG['f_fair_low'] - cdd['f_gear_cd']) / S0
CDO_HIGH = CDO_CD + k11 * (LEG['f_fair_high'] - cdd['f_gear_cd']) / S0
FCD = cdd['f_gear_cd']; FM = LEG['f_fair_mid']; FA = LEG['fair_parts_A']; FPM = LEG['f_fair_parts_mid']; CDF = LEG['CD_fair']
dCD_leg = CDO_LEG - CDO_CD
LD_of = lambda cdo: cr0['CL'] / (cr0['CD'] - cr0['CDo_extra'] + cdo)
M0 = r0['inputs']['mVtol']; ML, MH = R['b2050_m8.9']['inputs']['mVtol'], R['b2050_m9.4']['inputs']['mVtol']
MS = f"{ML:g} / {M0:g} / {MH:g}"

# ---------- rev3.8: previous tail (rev3.6 AVL, same tail through rev3.7a) for comparison ----------
REF = json.load(open(os.path.join(AN, 'avl', 'ref_rev3.6.json'), encoding='utf-8'))
O0 = REF['cases'][MAIN]
O0_SM_eta = O0['NPwb'] + 0.9 * (O0['NPf'] - O0['NPwb']) - (O0['xdes'] - O0['xLE']) / O0['MAC']
st_cr = cr0['st']
SPIRAL_LIM = 4.0


def cmp_table(fmt='html'):
    """old (rev3.6 Mugin tail) vs new (rev3.8 GV293 tail) at b 2050"""
    o, n = O0, st_cr
    rows = [
        ('VTOL 무게 (kg)', f"{O0['m']:g}", f"{M0:g}", ''),
        ('비행 CG xCGfly (mm)', f"{O0['xdes']:.0f}", f"{d0['xd']:.0f}", 'computeDesign 값 (배터리로 맞춤)'),
        ('꼬리 Vh / Vv (손)', f"{O0['Vh']:.3f} / {O0['Vv']:.4f}", f"{h0['Vh']:.3f} / {h0['Vv']:.4f} (Vv·cos² {GM['tail']['VvCos2']:.4f})", '기준 Vh ≥ 0.655, Vv·cos² ≥ 0.045'),
        ('중립점 NP AVL (mm)', f"{O0['Xnp']:.0f}", f"{r0['np']['plane']['Xnp']:.0f}", ''),
        ('SM AVL @ xCGfly', f"{O0['SM'] * 100:.1f} %", f"**{d0['SM'] * 100:.1f} %**", '목표 15~25 %'),
        ('SM 꼬리효율 0.9 보정 / 손', f"{O0_SM_eta * 100:.1f} / {O0['SMhand_xdes'] * 100:.1f} %", f"{d0['SM_eta'] * 100:.1f} / {d0['SM_hand'] * 100:.1f} %", ''),
        ('Cm_α (/rad)', f"{O0['Cma']:.3f}", f"{n['Cma']:.3f}", '음수 = 세로 안정'),
        ('CL_α (/rad)', f"{O0['CLa']:.3f}", f"{n['CLa']:.3f}", ''),
        ('실속 Vs AVL (m/s)', f"{O0['Vs']:.2f}", f"{st0['Vs']:.2f}", '요구 ≤ 약 15.5, verify 허용 17.1'),
        ('트림 CLmax', f"{O0['CLmax']:.3f}", f"{st0['CLmax']:.3f}", ''),
        ('순항 V / CL / CD', f"{O0['Vcr']:.1f} / {O0['CLcr']:.3f} / {O0['CDcr']:.4f}", f"{cr0['V']:.1f} / {cr0['CL']:.3f} / {cr0['CD']:.4f}", 'CD 에 다리·붐 등 AVL 밖 CD₀ 포함'),
        ('순항 L/D', f"{O0['LD']:.2f}", f"{cr0['LD']:.2f}", ''),
        ('순항 트림 α / δe (°)', f"{O0['a_cr']:.2f} / {O0['de_cr']:+.2f}", f"{cr0['alpha']:.2f} / {cr0['de']:+.2f}", '수평판 붙임각 0°'),
        ('1.1·Vs 트림 δe (°)', f"{O0['de_ns']:+.2f}", f"{ns0['de']:+.2f}", ''),
        ('실속 트림 δe 최악 / 여유 (±20°)', f"{min(O0['de_stall'].values()):+.1f} / {O0['de_margin']:.1f}", f"{min(c0['de_stall'].values()):+.1f} / {c0['de_margin_stall']:.1f}", ''),
        ('Cn_β (/rad)', f"{o['Cnb']:.4f}", f"**{n['Cnb']:.4f}**", '양수 = 방향 안정'),
        ('Cl_β (/rad)', f"{o['Clb']:.4f}", f"**{n['Clb']:.4f}**", '음수 = 옆놀이 안정 (상반각 효과)'),
        ('CY_β (/rad)', f"{o['CYb']:.3f}", f"{n['CYb']:.3f}", ''),
        ('Cm_δe (/°)', f"{O0['Cmde']:.5f}", f"{n['Cmd02']:.5f}", f"승강타 효율 {n['Cmd02'] / O0['Cmde'] * 100 - 100:+.1f} %"),
        ('CL_δe (/°)', f"{O0['CLde']:.5f}", f"{n['CLd02']:.5f}", ''),
        ('Cn_δr (/°)', f"{O0['Cndr']:.6f}", f"{n['Cnd03']:.6f}", f"방향타 효율 {n['Cnd03'] / O0['Cndr'] * 100 - 100:+.1f} %"),
        ('Cl_δr (/°) 방향타→옆놀이', f"{O0['Cldr']:.6f}", f"**{n['Cld03']:.6f}**", f"Cl_δr/Cn_δr {O0['Cldr'] / O0['Cndr']:+.3f} → {n['Cld03'] / n['Cnd03']:+.3f}"),
        ('CY_δr (/°)', f"{O0['CYdr']:.5f}", f"{n['CYd03']:.5f}", ''),
        ('Cl_δa (/°)', f"{O0['Clda']:.5f}", f"{n['Cld01']:.5f}", ''),
        ('방향타 25° 정상 옆미끄럼 β', f"{O0['beta25']:.1f}°", f"{c0['beta_25']:.1f}°", ''),
        ('더치롤 ζ / ωn (순항)', f"{O0['dutch'][0]:.3f} / {O0['dutch'][1]:.2f}", f"{md0['dutch']['zeta']:.3f} / {md0['dutch']['wn']:.2f}", 'ζ ≥ 0.08'),
        ('나선 2배 시간 순항 / 1.1·Vs (s)', f"{O0['spiral_t2'][0]:.1f} / {O0['spiral_t2'][1]:.2f}", f"{md0['spiral']['t_half_or_double']:.1f} / {ns0['modes']['spiral']['t_half_or_double']:.2f}", f'기준 ≥ {SPIRAL_LIM:g} s'),
        ('승강타 τ / 하강류 비 η(1−dε/dα)', f"{O0['tau']:.3f} / {O0['dw']:.3f}", f"{r0['stab_iso']['tau']:.3f} / {r0['downwash']['ratio']:.3f}", ''),
    ]
    if fmt == 'md':
        return '| 항목 | rev3.6 꼬리 (3.6c/3.7a 같음) | **rev3.8 GV293 꼬리** | 메모 |\n|---|---|---|---|\n' + '\n'.join(f"| {a} | {b} | {c} | {d} |" for a, b, c, d in rows)
    bold = lambda s: html.escape(s).replace('**', '') if '**' not in s else '<b>' + html.escape(s.replace('**', '')) + '</b>'
    return '\n'.join(f"<tr><th>{html.escape(a)}</th><td>{html.escape(b)}</td><td>{bold(c)}</td><td>{html.escape(d)}</td></tr>" for a, b, c, d in rows)
F_OLD = next(q['f_gear'] for q in LR['rows'] if q['label'] == 'old_gear')
CDO_OLD = CDO_CD + k11 * (F_OLD - cdd['f_gear_cd']) / S0
LD_OLD = cr0['CL'] / (cr0['CD'] - cr0['CDo_extra'] + CDO_OLD)
SER = ['var(--s1)', 'var(--s2)', 'var(--s3)', 'var(--s4)']


def nice_ticks(lo, hi, n=5):
    span = hi - lo; step = 10 ** math.floor(math.log10(span / n))
    for m in (1, 2, 2.5, 5, 10):
        if span / (step * m) <= n: step *= m; break
    t0 = math.ceil(lo / step) * step; ticks = []
    v = t0
    while v <= hi + 1e-9: ticks.append(round(v, 10)); v += step
    return ticks


def line_chart(series, xlabel, ylabel, xr=None, yr=None, refs=(), w=640, h=300, pts_only=False, labels=None):
    """series: [(name, [(x,y),...], dash)]; refs: [('h'|'v', value, label)]"""
    L, Rm, T, B = 56, 16, 14, 44
    xs = [p[0] for s in series for p in s[1]]; ys = [p[1] for s in series for p in s[1]]
    xr = xr or (min(xs), max(xs)); yr = yr or (min(ys), max(ys))
    X = lambda v: L + (v - xr[0]) / (xr[1] - xr[0]) * (w - L - Rm)
    Y = lambda v: T + (1 - (v - yr[0]) / (yr[1] - yr[0])) * (h - T - B)
    o = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img" aria-label="{html.escape(ylabel)} vs {html.escape(xlabel)}">']
    for t in nice_ticks(*yr):
        o.append(f'<line x1="{L}" x2="{w-Rm}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" class="grid"/><text x="{L-6}" y="{Y(t)+4:.1f}" class="tick" text-anchor="end">{t:g}</text>')
    for t in nice_ticks(*xr):
        o.append(f'<text x="{X(t):.1f}" y="{h-B+16}" class="tick" text-anchor="middle">{t:g}</text>')
    o.append(f'<line x1="{L}" x2="{w-Rm}" y1="{h-B}" y2="{h-B}" class="axis"/>')
    if yr[0] < 0 < yr[1]: o.append(f'<line x1="{L}" x2="{w-Rm}" y1="{Y(0):.1f}" y2="{Y(0):.1f}" class="axis"/>')
    o.append(f'<text x="{(L+w-Rm)/2}" y="{h-6}" class="lab" text-anchor="middle">{html.escape(xlabel)}</text>')
    o.append(f'<text x="14" y="{(T+h-B)/2}" class="lab" text-anchor="middle" transform="rotate(-90 14 {(T+h-B)/2})">{html.escape(ylabel)}</text>')
    for kind, v, lab in refs:
        if kind == 'h':
            o.append(f'<line x1="{L}" x2="{w-Rm}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="ref"/><text x="{L+6}" y="{Y(v)-5:.1f}" class="tick">{html.escape(lab)}</text>')
        else:
            o.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{T}" y2="{h-B}" class="ref"/><text x="{X(v)+4:.1f}" y="{T+10}" class="tick">{html.escape(lab)}</text>')
    for i, (name, pts, dash) in enumerate(series):
        col = SER[i % 4]
        if not pts_only:
            d = ' '.join(f"{'M' if j==0 else 'L'}{X(x):.1f},{Y(y):.1f}" for j, (x, y) in enumerate(pts))
            o.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="2" {"stroke-dasharray=\"6 4\"" if dash else ""} stroke-linejoin="round"/>')
        for j, (x, y) in enumerate(pts):
            r = 5 if pts_only else 3.5
            tip = f"{name}: x={x:.3g}, y={y:.3g}" + (f" — {labels[i][j]}" if labels else '')
            o.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="{r}" fill="{col}" stroke="var(--bg)" stroke-width="1.5" class="pt"><title>{html.escape(tip)}</title></circle>')
            if labels and labels[i][j]:
                o.append(f'<text x="{X(x)+8:.1f}" y="{Y(y)-6:.1f}" class="tick">{html.escape(labels[i][j])}</text>')
    o.append('</svg>')
    leg = ''.join(f'<span class="lg"><i style="background:{SER[i%4]}"></i>{html.escape(s[0])}</span>' for i, s in enumerate(series)) if len(series) > 1 else ''
    return f'<figure>{"<div class=legend>"+leg+"</div>" if leg else ""}{"".join(o)}</figure>'


CSS = """
:root{--bg:#fcfcfb;--card:#ffffff;--ink:#0b0b0b;--ink2:#52514e;--muted:#8a8984;--line:#e6e5e0;--grid:#eeede8;--s1:#2a78d6;--s2:#eb6834;--s3:#1baf7a;--s4:#eda100;--warn:#b54708;--ok:#067647;--accent:#2a78d6}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#1a1a19;--card:#232322;--ink:#fff;--ink2:#c3c2b7;--muted:#8f8e86;--line:#3a3936;--grid:#2e2d2b;--s1:#3987e5;--s2:#d95926;--s3:#199e70;--s4:#c98500;--warn:#f79009;--ok:#32d583;--accent:#3987e5}}
:root[data-theme="dark"]{--bg:#1a1a19;--card:#232322;--ink:#fff;--ink2:#c3c2b7;--muted:#8f8e86;--line:#3a3936;--grid:#2e2d2b;--s1:#3987e5;--s2:#d95926;--s3:#199e70;--s4:#c98500;--warn:#f79009;--ok:#32d583;--accent:#3987e5}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 "Pretendard","Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif}
main{max-width:980px;margin:0 auto;padding:28px 16px 80px}h1{font-size:26px;margin:0 0 4px}h2{font-size:20px;margin:40px 0 10px;padding-top:8px;border-top:1px solid var(--line)}h3{font-size:16px;margin:22px 0 6px}
p,li{color:var(--ink2)}b,strong{color:var(--ink)}.sub{color:var(--muted);font-size:13px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:18px 0}.tile{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}.tile .k{font-size:12px;color:var(--muted)}.tile .v{font-size:24px;font-weight:700;color:var(--ink)}.tile .n{font-size:12px;color:var(--ink2)}
.tbl{overflow-x:auto;margin:8px 0 14px}table{border-collapse:collapse;width:100%;font-size:13.5px;background:var(--card)}th,td{border-bottom:1px solid var(--line);padding:7px 8px;text-align:left;vertical-align:top}thead th{color:var(--muted);font-weight:600;font-size:12.5px}tbody th{font-weight:600;color:var(--ink)}td small{color:var(--muted)}
figure{margin:10px 0 18px;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px}figcaption{font-size:13px;color:var(--ink2);margin-top:4px}
.chart{width:100%;height:auto;display:block}.chart .grid{stroke:var(--grid);stroke-width:1}.chart .axis{stroke:var(--muted);stroke-width:1}.chart .ref{stroke:var(--muted);stroke-width:1;stroke-dasharray:3 3}.chart .tick{fill:var(--muted);font-size:11px}.chart .lab{fill:var(--ink2);font-size:12px}.chart .pt:hover{r:6}
.legend{display:flex;flex-wrap:wrap;gap:14px;font-size:12.5px;color:var(--ink2);margin:0 0 6px 6px}.lg i{display:inline-block;width:14px;height:3px;border-radius:2px;margin-right:6px;vertical-align:middle}
.warn{color:var(--warn)}.ok{color:var(--ok)}.box{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:8px;padding:10px 14px;margin:12px 0}.box.w{border-left-color:var(--warn)}
code{font-family:ui-monospace,Consolas,monospace;font-size:12.5px;background:var(--grid);padding:1px 4px;border-radius:4px}ol li,ul li{margin:4px 0}
"""


# ---------- charts ----------
ch_pol = line_chart([(f"SD7062 Re {int(k.split('_')[1])//1000}k", [(q[0], q[1]) for q in POL[k]], False) for k in ('SD7062_150000', 'SD7062_200000', 'SD7062_300000')],
                    '받음각 α (°)', '단면 양력계수 cl', xr=(-6, 18), yr=(-0.4, 1.8), refs=[('h', 1.41, '풍동 기준 cl_max ≈ 1.41 (Re 200k)')])
ch_tail = line_chart([(f"NACA 0012 Re {int(k.split('_')[1])//1000}k", [(q[0], q[1]) for q in POL[k]], False) for k in ('N0012_100000', 'N0012_160000', 'N0012_250000') if k in POL],
                     '받음각 α (°)', '단면 양력계수 cl', xr=(-14, 14), yr=(-1.2, 1.2))


def span_ratio(c):
    import importlib.util
    spec = importlib.util.spec_from_file_location('ra', os.path.join(HERE, 'run_avl.py')); ra = importlib.util.module_from_spec(spec); spec.loader.exec_module(ra)
    r = R[c]; st = r['stall']['vtol']['real']; CLm = st['CLmax']; rows = r['sweep']['design']
    for i in range(1, len(rows)):
        if rows[i]['CL'] >= CLm: break
    a, b = rows[i - 1], rows[i]; t = (CLm - a['CL']) / (b['CL'] - a['CL'])
    S = r['geom']['S'] * 1e-6; m = r['mass']['vtol']['m']; V = math.sqrt(2 * m * G / (RHO * S * CLm))
    half = r['b'] / 2 / 1000; out = []
    for (y, cc, c_0), (_, _, c_1) in zip(a['wing'], b['wing']):
        cl = c_0 + t * (c_1 - c_0); out.append((y / half, cl / ra.clmax_real(V * cc / 1.5e-5)))
    return out


ch_span = line_chart([(f"VTOL {R[c]['inputs']['mVtol']} kg", span_ratio(c), i == 1) for i, c in enumerate(['b2050', 'b2050_m9.4'])],
                     '반날개 위치 2y/b (0=중앙, 1=날개끝)', '국부 cl / 국부 cl_max (트림 CLmax 에서)', xr=(0, 1), yr=(0, 1.1),
                     refs=[('h', 1.0, '실속 시작'), ('v', GM['wing']['yb'] / (GM['wing']['b'] / 2), '붐'), ('v', GM['wing']['ail']['y1'] / (GM['wing']['b'] / 2), '보조익 시작')])

TAGN = {'design': f'비행 CG xCGfly {r0["cg_tags"]["design"]:.0f} ({pct(r0["cg_tags"]["design"]):.1f}% MAC)', 'fwd': f'앞 한계 {r0["cg_tags"]["fwd"]:.0f} ({pct(r0["cg_tags"]["fwd"]):.1f}%)',
        'aft': f'뒤 한계 {r0["cg_tags"]["aft"]:.0f} ({pct(r0["cg_tags"]["aft"]):.1f}%)', 'hov': f'호버 기준 {r0["cg_tags"].get("hov", 0):.0f} ({pct(r0["cg_tags"].get("hov", XLE)):.1f}%)'}
ch_de = line_chart([(TAGN[t], [(q['CL'], q['de']) for q in r0['sweep'][t]], t == 'aft') for t in ('hov', 'design', 'fwd', 'aft') if t in r0['sweep']],
                   '기체 양력계수 CL (트림)', '필요 승강타 δe (°, −=뒷전 위)', xr=(0.1, 1.6), yr=(-14, 6),
                   refs=[('v', st0['CLmax'], 'CLmax'), ('v', cr0['CL'], '순항')])

ldO = ld_curve(MAIN, CDO_OLD); ldA = ld_curve(MAIN, CDO_CD); ldB = ld_curve(MAIN, CDO_LEG); ldC = ld_curve(MAIN, CDO_BARE)
ch_ld = line_chart([('옛 착륙장치 몫 (f 0.0034)', [(v, l) for v, l in ldO if 14 <= v <= 30], True),
                    (f'computeDesign 덮개 다리 (f {FCD:.4f})', [(v, l) for v, l in ldA if 14 <= v <= 30], False),
                    (f'CAD 부분별 덮개 다리 추정 (f {FM:.4f}, 중간값)', [(v, l) for v, l in ldB if 14 <= v <= 30], False),
                    (f'맨 다리 (덮개 없음, f {LEG["f_mid"]:.4f})', [(v, l) for v, l in ldC if 14 <= v <= 30], True)],
                   '대기속도 V (m/s)', f'양항비 L/D (VTOL {M0:g} kg)', xr=(14, 30), yr=(0, 12),
                   refs=[('v', h0['Vcr'], f"순항 {h0['Vcr']:.1f}"), ('v', st0['Vs'], 'Vs')])


def eigpts(k):
    md = r0['cases'][k]['modes']; nm = {'short': '단주기', 'phugoid': '장주기', 'dutch': '더치롤', 'roll': '롤', 'spiral': '나선'}
    pts, labs = [], []
    for m in nm:
        if m in md: pts.append((md[m]['re'], md[m]['im'])); labs.append(nm[m])
    return pts, labs


p1, l1 = eigpts('vtol_cruise'); p2, l2 = eigpts('vtol_nearstall')
ch_eig = line_chart([(f"순항 {cr0['V']:.1f} m/s", p1, False), (f"1.1·Vs {ns0['V']:.1f} m/s", p2, False)], '실수부 (1/s, 음수=안정)', '허수부 (rad/s)',
                    xr=(-9, 1), yr=(-0.5, 7), refs=[('v', 0, '안정 경계')], pts_only=True, labels=[l1, [''] * len(l2)])


# ---------- tables ----------
def mass_rows():
    out = []
    for c in MASS_CASES:
        r = R[c]; d = D[c]; s = r['stall']['vtol']['real']; ct = r['ctrl']; cc = r['cases']
        out.append(f"<tr><th>{r['inputs']['mVtol']:g} kg</th><td><b>{s['Vs']:.2f}</b> <small>(손 {r['hand']['Vs_v']:.2f})</small></td><td>{s['CLmax']:.3f}</td>"
                   f"<td>{cc['vtol_cruise']['V']:.1f} / α {cc['vtol_cruise']['alpha']:.1f}° / δe {cc['vtol_cruise']['de']:+.1f}°</td>"
                   f"<td>{cc['vtol_nearstall']['V']:.1f} / α {cc['vtol_nearstall']['alpha']:.1f}° / δe {cc['vtol_nearstall']['de']:+.1f}°</td>"
                   f"<td>{ct['de_stall']['design']:+.1f}° / {ct['de_stall'][ct['de_stall_worst_tag']]:+.1f}° ({ct['de_stall_worst_tag']})</td><td>{ct['de_margin_stall']:.1f}°</td>"
                   f"<td>{cc['vtol_cruise']['LD']:.1f} <small>(computeDesign 식 {cc['vtol_cruise']['LD_cd_gear']:.1f})</small></td>"
                   f"<td>{min(cc[k]['modes']['spiral']['t_half_or_double'] for k in cc):.1f}</td></tr>")
    return '\n'.join(out)


def sm_rows():
    rows = []
    for t in ('hov', 'fwd', 'design', 'aft'):
        if t not in r0['cg_tags']: continue
        x = r0['cg_tags'][t]; xf = (x - XLE) / MAC
        rows.append(f"<tr><th>{TAGN[t]}</th><td>{(h0['NPf'] - xf) * 100:.1f} %</td><td><b>{(d0['NP'] - xf) * 100:.1f} %</b></td><td>{(d0['NP_eta'] - xf) * 100:.1f} %</td>"
                    f"<td>{c0['de_cruise'][t]:+.1f}°</td><td>{c0['de_stall'][t]:+.1f}°</td></tr>")
    return '\n'.join(rows)


def mode_rows():
    names = [('short', '단주기 (피치)'), ('phugoid', '장주기'), ('dutch', '더치롤'), ('roll', '롤 수렴'), ('spiral', '나선')]
    out = []
    for key, nm in names:
        cells = []
        for k in ('vtol_cruise', 'vtol_slow', 'vtol_nearstall'):
            m = r0['cases'][k]['modes'].get(key)
            if not m: cells.append('—'); continue
            if m['im'] > 0:
                cells.append(f"{m['re']:.2f} ± {m['im']:.2f}j<br><small>ωn {m['wn']:.2f} · ζ {m['zeta']:.2f} · 주기 {m['period']:.1f} s</small>")
            else:
                tt = m['t_half_or_double']
                cells.append(f"{m['re']:.3f}<br><small>{'시정수 %.2f s' % (1 / abs(m['re'])) if (m['re'] < 0 and key == 'roll') else ('반감 %.1f s' % tt if m['re'] < 0 else '<b class=warn>2배 시간 %.1f s</b>' % tt)}</small>")
        out.append(f"<tr><th>{nm}</th>" + ''.join(f'<td>{x}</td>' for x in cells) + '</tr>')
    return '\n'.join(out)


def span_rows():
    out = []
    for c in SPAN_CASES:
        r = R[c]; d = D[c]; s = r['stall']['vtol']['real']; cc = r['cases']
        out.append(f"<tr><th>{r['b']:.0f}{' (기준)' if c == MAIN else ''}</th><td>{r['geom']['AR']:.2f}</td><td>{d['xd']:.0f} ({d['xcgf'] * 100:.1f}%)</td>"
                   f"<td>{d['SM_hand'] * 100:.1f} / <b>{d['SM'] * 100:.1f}</b></td><td>{r['hand']['Vh']:.3f} / {r['hand']['Vv']:.3f}</td>"
                   f"<td><b>{s['Vs']:.2f}</b></td><td>{s['eta_first']:.2f}</td><td>{cc['vtol_cruise']['V']:.1f}</td><td>{cc['vtol_cruise']['LD']:.1f}</td>"
                   f"<td>{r['ctrl']['de_margin_stall']:.1f}°</td><td>{cc['vtol_cruise']['modes']['spiral']['t_half_or_double']:.1f}</td></tr>")
    return '\n'.join(out)


def range_rows():
    out = []
    labs = [('old_gear', '옛 착륙장치 몫 (배 아치 0.003·b/1800)'), ('computeDesign', 'computeDesign 지금 (덮개 다리, 부분별 CD = CAD 중간)'), ('fair_low', 'CAD 덮개 다리 낮은 추정'),
            ('fair_mid', '<b>CAD 덮개 다리 중간 추정 (부분별 CD)</b>'), ('fair_high', 'CAD 덮개 다리 높은 추정'), ('bare_mid', '맨 다리 (덮개 없음, rev3.5)')]
    for lab, nm in labs:
        cells = []
        for m in (ML, M0, MH):
            q = lr(lab, m)
            acc = next((x['val'] for x in q['cruise_checks'] if '천이 가속' in x['name']), '')
            accv = acc.split(' m/s²')[0] if acc else '—'
            cells.append(f"{q['km']:.1f} km · {q['min_cruise']:.0f} 분<br><small>L/D<sub>max</sub> {q['LDmax']:.2f} · 천이 가속 {accv} m/s²</small>")
        out.append(f"<tr><th>{nm}</th><td>{lr(lab, M0)['f_gear']:.4f}</td>" + ''.join(f'<td>{x}</td>' for x in cells) + '</tr>')
    return '\n'.join(out)


fp = h0['fParts']
FPN = {'fus': '동체 마찰', 'boom': '붐 2개', 'tail': '꼬리 (AVL CDCL 로 대신)', 'liftMot': '멈춘 리프트 모터 4', 'liftProp': '멈춘 리프트 프롭 4', 'gear': '착륙장치 (computeDesign 덮개 다리 식)', 'misc': '기타'}
fp_rows = '\n'.join(f"<tr><th>{FPN.get(k, k)}</th><td>{v:.4f}</td><td>{k11 * v / S0:.4f}</td></tr>" for k, v in fp.items()) + \
    f"<tr><th><b>CAD 덮개 다리 추정 (gear 대신)</b></th><td><b>{FM:.4f}</b> <small>({LEG['f_fair_low']:.4f}~{LEG['f_fair_high']:.4f})</small></td><td><b>{k11 * FM / S0:.4f}</b></td></tr>"

q89o = lr('old_gear', M0); q89 = lr('computeDesign', M0); q89m = lr('fair_mid', M0); q89b = lr('bare_mid', M0)
def acc_of(q, v21=False):
    a = next((x['val'] for x in q['cruise_checks'] if '천이 가속' in x['name']), '')
    if not a: return None
    return float(a.split('21 V ')[1].split()[0]) if v21 and '21 V ' in a else float(a.split(' m/s²')[0])
rng_loss = (1 - q89m['km'] / q89['km']) * 100
now = datetime.date.today().isoformat()
md0 = cr0['modes']
spiral_min = min(R[c]['cases'][k]['modes']['spiral']['t_half_or_double'] for c in CASES for k in R[c]['cases'])   # rev3.8: all mass + span cases
spiral_min_m = min(R[c]['cases'][k]['modes']['spiral']['t_half_or_double'] for c in MASS_CASES for k in R[c]['cases'])
Vs_m = {R[c]['inputs']['mVtol']: R[c]['stall']['vtol']['real']['Vs'] for c in MASS_CASES}

SM_SHIFT_X = r0['np']['plane']['Xnp'] - 0.20 * MAC   # CG for AVL SM 20 %
H = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>쿼드플레인 공력 해석</title><style>{CSS}</style></head><body><main>
<h1>쿼드플레인 공력 해석 (AVL + XFOIL) — 최종 형상 b 2050</h1>
<div class="sub">생성 {now} · 입력: airframe_design.html computeDesign() 스냅샷 (src {r0['hash']['design_src']}, 형상 해시 {r0['hash']['shape']}) · 날개폭 {r0['b']:.0f} mm, 직사각형 시위 {g0['cr']:.0f} mm, 상반각 {g0['dih']}°, AR {g0['AR']:.2f} ·
GV293식 ∩ 꼬리 (rev3.8: 수평 {GM['tail']['ch']}×{GM['tail']['Bfc']} mm, 핀 안쪽 {GM['tail']['cant']}° 기울기, 핀 시위 {GM['tail']['cfr']}→{GM['tail']['cft']}, LE/TE 후퇴 {GM['tail']['swLE']}/{GM['tail']['swTE']}°, 승강타 2분할·방향타 시위 {GM['tail']['elevFrac']:.2f}/{GM['tail']['rudFrac']:.2f}, NACA 0012) · 붐 다리 착륙장치 4개 · VTOL {MS} kg · 비행 CG = xCGfly {d0['xd']:.0f} mm ({d0['xcgf'] * 100:.1f} % MAC, 배터리로 맞춤)</div>

<div class="tiles">
<div class="tile"><div class="k">정안정 여유 SM @ xCGfly</div><div class="v">{d0['SM'] * 100:.1f} %</div><div class="n">AVL · 꼬리효율 0.9 보정 {d0['SM_eta'] * 100:.1f} % · 손 {d0['SM_hand'] * 100:.1f} % · 목표 15~25 %</div></div>
<div class="tile"><div class="k">중립점 NP (AVL)</div><div class="v">{r0['np']['plane']['Xnp']:.0f} mm</div><div class="n">{d0['NP'] * 100:.1f} % MAC · 손 {h0['xNP']:.0f} mm</div></div>
<div class="tile"><div class="k">실속 {MS} kg</div><div class="v">{Vs_m[M0]:.1f} m/s</div><div class="n">{Vs_m[ML]:.2f} / <b>{Vs_m[M0]:.2f}</b> / {Vs_m[MH]:.2f} · 요구 ≤ 약 15.5</div></div>
<div class="tile"><div class="k">순항 트림 {cr0['V']:.1f} m/s</div><div class="v">δe {cr0['de']:+.1f}°</div><div class="n">α {cr0['alpha']:.1f}° · 꼬리 0° 그대로 OK · 실속 승강타 여유 {c0['de_margin_stall']:.1f}°</div></div>
<div class="tile"><div class="k">방향 안정 Cn_β / 옆놀이 Cl_β</div><div class="v">{st_cr['Cnb']:.3f}</div><div class="n">/rad (rev3.6 {O0['Cnb']:.3f}) · Cl_β <b class="warn">{st_cr['Clb']:.4f}</b> (rev3.6 {O0['Clb']:.4f}) — 기운 핀이 상반각 효과를 거의 지움</div></div>
<div class="tile"><div class="k">방향타 → 옆놀이 Cl_δr</div><div class="v">{st_cr['Cld03']:.5f} /°</div><div class="n">Cn_δr {st_cr['Cnd03']:.5f} /° 의 {abs(st_cr['Cld03'] / st_cr['Cnd03']) * 100:.0f} % — 결합 무시할 만큼 작음</div></div>
</div>

<div class="box w"><b>한 줄 결론 (rev3.8 GV293 꼬리, {M0:g} kg):</b> 세로는 안정하고 조종도 충분합니다 — 비행 CG {d0['xd']:.0f} mm 에서 AVL 정안정 여유 {d0['SM'] * 100:.1f} % (꼬리효율 0.9 보정 {d0['SM_eta'] * 100:.1f} %, 손계산 {d0['SM_hand'] * 100:.1f} %), Cm_α {st_cr['Cma']:.2f} /rad. AVL 값은 목표 15~25 % 보다 조금 크지만 보정값·손계산은 안에 듭니다(안정 쪽).
방향 안정 Cn_β {st_cr['Cnb']:.3f} /rad (rev3.6 {O0['Cnb']:.3f}, {(st_cr['Cnb'] / O0['Cnb'] - 1) * 100:+.0f} %), 방향타 효율 Cn_δr {(st_cr['Cnd03'] / O0['Cndr'] - 1) * 100:+.0f} %, 방향타→옆놀이 결합 Cl_δr {st_cr['Cld03']:.5f} /° (Cn_δr 의 {abs(st_cr['Cld03'] / st_cr['Cnd03']) * 100:.0f} %) — 걱정했던 결합은 무시할 만합니다.
<b>주의 1 — 옆놀이 안정 Cl_β 가 거의 0</b>: {O0['Clb']:.4f} → {st_cr['Clb']:.4f} /rad. 핀이 안쪽으로 {GM['tail']['cant']}° 기울면 옆미끄럼 때 두 핀의 수직 성분이 반상반각처럼 작용해 수직 핀의 상반각 효과를 지웁니다 (같은 형상에서 핀만 세우면 −0.0127). 나선 발산 2배 시간은 1.1·Vs 에서 {ns0['modes']['spiral']['t_half_or_double']:.2f} s, 무게·날개폭 경우 중 최소 {spiral_min:.2f} s (기준 ≥ {SPIRAL_LIM:g} s) 로 경계에 붙었습니다. 비행제어기(FBWA·자동)는 문제없지만 MANUAL 저속에서는 옆으로 기울면 스스로 돌아오지 않습니다. AVL 이 빼는 고익 동체 효과는 안정 쪽(추정)입니다.
<b>주의 2 — 실속</b> {Vs_m[M0]:.2f} m/s ({M0:g} kg) 로 요구 "약 15.5" 대비 {Vs_m[M0] - 15.5:+.2f} m/s (verify 허용 17.1 안). 승강타는 순항 트림 {cr0['de']:+.1f}°, 실속 트림 최악 {min(c0['de_stall'].values()):+.1f}° 로 ±{DE_MAX:.0f}° 중 {c0['de_margin_stall']:.1f}° 남습니다(승강타 효율 {(st_cr['Cmd02'] / O0['Cmde'] - 1) * 100:+.0f} %).</div>

<h2>1. 무엇을 어떻게 계산했나 (이번 판에서 바뀐 것)</h2>
<ul>
<li><b>형상</b>: 지금 computeDesign 그대로(b 2050, 시위 235, <b>rev3.8 GV293식 ∩ 꼬리</b>, 붐 다리 + 유선형 덮개 legFair 1). 형상 해시 {r0['hash']['shape']} = <code>design/cad/geom_2050.json</code> 과 같음. 무게는 계산기 기본 {M0:g} kg (rev3.8 닫힘 무게 = computeDesign mVtol 기본값) 과 앞뒤 {ML:g} / {MH:g} kg 세 경우를 따로 돌림. 질량 분포는 무게예산 항목(합 {r0['mass']['vtol']['m_budget']:.2f} kg)을 위치별로 놓고 목표 무게로 비례 확대, 배터리 위치로 CG 를 xCGfly 에 맞춤(배터리 중심 x ≈ {r0['mass']['vtol']['xBat'] * 1000:.0f} mm). 붐 다리 엘보·발·관 질량은 다리 4곳(x {GM['fus']['gear']['legs']['x'][0]} / {GM['fus']['gear']['legs']['x'][1]}, y ±{GM['fus']['gear']['legs']['y']})에 둠.</li>
<li><b>기준 CG</b>: 이전 판은 30 % MAC(호버 기준 x {h0['xCG']:.0f})였고, 이번엔 REQUIREMENTS 대로 비행 CG = computeDesign <code>xCGfly</code> = {d0['xd']:.0f} mm. 앞/뒤 한계(손계산 {h0['cgFwd']:.0f} / {h0['cgAft']:.0f})와 호버 기준 CG 에서도 트림을 계산.</li>
<li><b>XFOIL</b>: 꼬리가 NACA 0012 가 되어 NACA 0012 극곡선(Re 100k·160k·250k)을 새로 만들어 꼬리 형상항력(CDCL)에 씀. 주익 SD7062 극곡선은 그대로.</li>
<li><b>AVL</b>: 주익(직사각형), 수평판 1 (폭 Bfc {GM['tail']['Bfc']}, 승강타 2분할은 같은 방향으로 움직이는 한 조종면) + <b>안쪽으로 {GM['tail']['cant']}° 기운</b> 후퇴 핀 2 (뿌리 = 붐 중심 y {GM['wing']['yb']}, 끝 = 수평판 가운데 면 y {GM['tail']['Bfc'] / 2:.1f}; 핀↔수평판 둥근 굽힘 R{GM['tail']['Rbend']}·포드는 생략), 동체 등가 원형 단면. 경우: 순항(computeDesign Vcr), 1.3·Vs, <b>1.1·Vs(실속 근처)</b> 트림 + 안정 미계수 + 고유모드.</li>
<li><b>AVL 밖 항력</b>: computeDesign 의 부품별 평판 면적 <code>fParts</code> (꼬리 제외, ×1.10 간섭). 착륙장치 항목은 computeDesign 이 이제 <b>CAD 부분별 덮개 다리 CD</b> 를 그대로 씀 (f {FCD:.4f} = run_avl 추정 {FM:.4f}, 7절).</li>
<li><b>실속</b>: 임계단면법 — 트림 상태 날개 띠마다 국부 cl 을 그 레이놀즈수의 2D cl_max(풍동 기준, Re 200k 1.41)와 비교, 처음 1 에 닿는 CL 을 기체 CLmax 로 봄. XFOIL cl_max(약 1.6)는 낙관적이라 참고만.</li>
</ul>

<h2>2. 정안정 · 중립점 · 꼬리 용적</h2>
<div class="tbl"><table><thead><tr><th>CG</th><th>SM 손계산</th><th>SM AVL</th><th>SM AVL 꼬리효율 0.9 (추정)</th><th>순항 δe</th><th>실속 트림 δe</th></tr></thead><tbody>
{sm_rows()}
</tbody></table></div>
<ul>
<li>중립점: AVL {r0['np']['plane']['Xnp']:.1f} mm ({d0['NP'] * 100:.1f} % MAC), 손계산 {h0['xNP']:.1f} mm ({h0['NPf'] * 100:.1f} %). 이번에도 손계산이 NP 를 약 {(d0['NP'] - h0['NPf']) * MAC:.0f} mm 앞에 둬 <b>안전 쪽</b>. AVL 은 꼬리 효율 1.0(점성 후류 없음)이고 붐·멈춘 리프트 프롭·다리를 빼므로 실제 NP 는 AVL 보다 조금 앞 → 실제 SM 은 약 {d0['SM_eta'] * 100:.0f}~{d0['SM'] * 100:.0f} % 로 봄.</li>
<li>xCGfly {d0['xd']:.0f} 에서 SM {d0['SM'] * 100:.1f} % (AVL) 은 목표 15~25 % 의 위쪽 끝(약간 큼). 안정 쪽이라 첫 비행은 그대로 좋고, 로그로 확인한 뒤 CG 를 뒤로 옮기면(AVL SM 20 % 는 x ≈ {SM_SHIFT_X:.0f}, 호버 허용 {h0['xCG']:.0f}±{GM['aero']['cgHov']:.0f} 안에서는 최대 {h0['xCG'] + GM['aero']['cgHov']:.0f}) 트림 항력이 조금 줄어듦.</li>
<li>뒤 한계 {h0['cgAft']:.0f} 에서도 AVL SM {(d0['NP'] - (h0['cgAft'] - XLE) / MAC) * 100:.1f} % — 여전히 안정.</li>
<li><b>꼬리 용적</b>: Vh = {h0['Vh']:.3f} (요구 ≈ 0.60), Vv = {h0['Vv']:.4f} (요구 ≈ 0.045) → 요구대로. AVL Cnβ = {cr0['st']['Cnb']:.3f} /rad (0.05~0.10 권장 범위, rev3.6 {O0['Cnb']:.3f}), Clβ = {cr0['st']['Clb']:.4f} /rad (rev3.6 {O0['Clb']:.4f} — 상반각 0° 에 핀 안쪽 기울기가 상반각 효과를 지움, 6절).</li>
<li>하강류 dε/dα: AVL {d0['deps']:.3f} vs 손 {h0['deps']:.3f} (∩ 수평판이 주익보다 약 {GM['tail']['zStabCL'] - GM['wing']['zTube0']:.0f} mm 높아 덜 받음). 동체 NP 이동: AVL {(r0['np']['wing']['NPf'] - r0['np']['wingbody']['NPf']) * 100:.1f} % MAC vs 손 {h0['dFus'] * 100:.1f} %.</li>
</ul>

<h2>3. 실속 (무게별)</h2>
<div class="tbl"><table><thead><tr><th>VTOL 무게</th><th>Vs AVL (m/s)</th><th>트림 CLmax</th><th>순항 V / α / δe</th><th>1.1·Vs V / α / δe</th><th>실속 δe 비행 CG / 최악</th><th>승강타 여유 (±{DE_MAX:.0f}°)</th><th>순항 L/D (다리 포함)</th><th>나선 2배 최소 s</th></tr></thead><tbody>
{mass_rows()}
</tbody></table></div>
<p>첫 실속 위치 2y/b ≈ {st0['eta_first']:.2f} (동체 옆~붐 안쪽, 붐 = {GM['wing']['yb'] / (GM['wing']['b'] / 2):.2f}) — 보조익 구간은 여유가 있어 <b>끝실속 위험 낮음</b>. 실속 받음각 ≈ {st0['alpha']:.1f}°.
요구 "실속 ≤ 약 15.5 m/s" 대비 {ML:g} kg {Vs_m[ML] - 15.5:+.2f}, {M0:g} kg {Vs_m[M0] - 15.5:+.2f}, {MH:g} kg {Vs_m[MH] - 15.5:+.2f} m/s (verify 허용 17.1 안; 15.5 를 맞추려면 약 {M0 * (15.5 / Vs_m[M0]) ** 2:.1f} kg 이하). 천이 완료 속도는 1.3·Vs = {1.3 * Vs_m[M0]:.1f} m/s ({M0:g} kg).</p>
{ch_span}
<h3>XFOIL 극곡선</h3>
{ch_pol}
{ch_tail}
<p class="sub">NACA 0012 cl_max: Re 100k {max(q[1] for q in POL['N0012_100000']):.2f}, 160k {max(q[1] for q in POL['N0012_160000']):.2f}, 250k {max(q[1] for q in POL['N0012_250000']):.2f}. 실속 트림에서 수평판 cl 은 최대 약 {max(abs(x[2]) for x in r0['sweep']['design'][-1]['stab']):.2f} 라 꼬리 실속 걱정 없음. 저레이놀즈 XFOIL 은 고받음각에서 일부 수렴하지 않아 90 s 에서 끊고 그때까지의 점만 씀.</p>

<h2>4. 세로 트림 · 승강타</h2>
{ch_de}
<ul>
<li>순항 {cr0['V']:.1f} m/s (CL {cr0['CL']:.2f}): 비행 CG 에서 δe {cr0['de']:+.1f}°, α {cr0['alpha']:.1f}° → <b>수평꼬리 붙임각 0° 그대로 OK</b> (손계산 권장 {h0['itExact']:+.2f}°).</li>
<li>실속 근처 1.1·Vs {ns0['V']:.1f} m/s: δe {ns0['de']:+.1f}°. 실속 트림(CLmax {st0['CLmax']:.2f}): 비행 CG {c0['de_stall']['design']:+.1f}°, 가장 앞 CG(호버 기준 {h0['xCG']:.0f}) {c0['de_stall'].get('hov', c0['de_stall']['fwd']):+.1f}° → 서보 계산 타각 ±{DE_MAX:.0f}° 에서 <b>{c0['de_margin_stall']:.1f}° 남음</b>. 플레어·돌풍 여유 충분.</li>
<li>Cm_δe = {c0['Cmde']:.4f} /° (승강타 30 % 시위, τ = {r0['stab_iso']['tau']:.2f}). 권장 타각: 위 15° / 아래 10°.</li>
</ul>

<h2>5. 동안정 (고유모드, {M0:g} kg)</h2>
<p>관성모멘트(CG 기준): Ixx {r0['mass']['vtol']['Ixx']:.3f}, Iyy {r0['mass']['vtol']['Iyy']:.3f}, Izz {r0['mass']['vtol']['Izz']:.3f} kg·m².</p>
<div class="tbl"><table><thead><tr><th>모드</th><th>순항 {cr0['V']:.1f} m/s</th><th>1.3·Vs {sl0['V']:.1f} m/s</th><th>1.1·Vs {ns0['V']:.1f} m/s</th></tr></thead><tbody>
{mode_rows()}
</tbody></table></div>
{ch_eig}
<ul>
<li><b>단주기</b> ζ {md0['short']['zeta']:.2f}, <b>장주기</b> ζ {md0['phugoid']['zeta']:.2f} (주기 {md0['phugoid']['period']:.0f} s) — 안정.</li>
<li><b>더치롤</b> ζ {md0['dutch']['zeta']:.2f}, ωn {md0['dutch']['wn']:.1f} rad/s — 안정 (ζ ≥ 0.08 권장 충족). 실속 근처 ζ {ns0['modes']['dutch']['zeta']:.2f}.</li>
<li><b>나선</b>: 약한 발산 — 2배 시간 순항 {md0['spiral']['t_half_or_double']:.1f} s, 실속 근처 {ns0['modes']['spiral']['t_half_or_double']:.1f} s (verify 기준 ≥ {SPIRAL_LIM:g} s; 이 무게 셋 최소 {spiral_min_m:.2f} s, 날개폭 경우까지 최소 {spiral_min:.2f} s). rev3.6 ({O0['spiral_t2'][0]:.1f} / {O0['spiral_t2'][1]:.2f} s) 보다 조금 짧아짐 — 상반각 0° 에 핀 안쪽 기울기까지 더해져 Clβ ≈ {cr0['st']['Clb']:.4f} 로 거의 0 이기 때문. 비행제어기(FBWA/자동)는 문제 없고, MANUAL 저속 비행만 수 초마다 수평 보정 필요. 상반각 1~2° 면 안정 쪽으로 가지만 요구사항(0°) 변경이라 제안만.</li>
<li>무게 {ML:g}~{MH:g} kg 사이 모드 변화는 작음(표 3 의 나선 열).</li>
</ul>

<h2>6. 조종면</h2>
<div class="tbl"><table><thead><tr><th>조종면</th><th>AVL 미계수 (/°)</th><th>결과</th></tr></thead><tbody>
<tr><th>보조익 (y {GM['wing']['ail']['y1']:.0f}~{GM['wing']['ail']['y2']:.0f})</th><td>Cl_δa {c0['Clda']:.4f}</td><td>±15° 에서 pb/2V {c0['pb2V_15']:.3f} (기준 0.07) → 롤속도 순항 {c0['p_15_vtol_cruise']:.0f} °/s. 실제는 AVL 의 약 70 % 로 봐도 충분, ±12° 권장. 역요 Cn_δa/Cl_δa {c0['adverse_yaw_ratio']:+.3f}</td></tr>
<tr><th>승강타</th><td>Cm_δe {c0['Cmde']:.4f}</td><td>실속 트림 필요 {c0['de_stall'][c0['de_stall_worst_tag']]:+.1f}° (최악 CG), 여유 {c0['de_margin_stall']:.1f}°</td></tr>
<tr><th>방향타 2개 (기운 핀)</th><td>Cn_δr {c0['Cndr']:.5f}<br>Cl_δr {st_cr['Cld03']:.6f}<br>CY_δr {st_cr['CYd03']:.5f}</td><td>25° 에서 정상 옆미끄럼 {c0['beta_25']:.0f}°, 1.3·Vs 측풍 대응 ≈ {c0['xwind_vtol_slow']:.1f} m/s. <b>방향타→옆놀이 결합</b> Cl_δr/Cn_δr = {st_cr['Cld03'] / st_cr['Cnd03']:+.3f} (rev3.6 {O0['Cldr'] / O0['Cndr']:+.3f}): 방향타 25° 의 옆놀이 모멘트는 보조익 {abs(25 * st_cr['Cld03'] / st_cr['Cld01']):.2f}° 와 같음 — 무시할 만함</td></tr>
</tbody></table></div>

<h2>6b. 꼬리 비교 — rev3.6 Mugin 꼬리 (3.6c·3.7a 같은 꼬리) 대 rev3.8 GV293 꼬리 (b 2050)</h2>
<p class="sub">이전 값: <code>analysis/avl/ref_rev3.6.json</code> (git 0ffb9e0 결과 요약, 9.2 kg, xCGfly 494). 미계수는 순항 트림 안정축 기준. 이번: {M0:g} kg, xCGfly {d0['xd']:.0f}.</p>
<div class="tbl"><table><thead><tr><th>항목</th><th>rev3.6 꼬리</th><th>rev3.8 GV293 꼬리</th><th>메모</th></tr></thead><tbody>
{cmp_table()}
</tbody></table></div>
<ul>
<li><b>Cl_β 가 왜 0 으로 갔나</b>: 같은 rev3.8 형상에서 핀만 세운 AVL 비교 (추정용 별도 계산) — 핀 수직 Cl_β −0.0127, 핀 {GM['tail']['cant']}° 기울임 {st_cr['Clb']:.4f} /rad. Cn_β·Cn_δr 은 거의 같음 (0.0876 → 0.0868, 0.00133 → 0.00135). 기울기가 옆놀이 쪽 이득을 지우고 방향 쪽은 그대로 둠.</li>
<li><b>Cl_δr</b>: 핀이 수직이면 방향타 옆힘이 CG 위에서 작용해 약간 반대 옆놀이(−), 기울면 핀 수직 성분이 반대로 작용해 부호가 바뀌고 크기는 더 작아짐 → 실질 결합 없음.</li>
<li><b>Vh·Vv 여유</b>: Vh {h0['Vh']:.4f} (기준 {GM['tail']['VhRef']:.4f}), Vv·cos² {GM['tail']['VvCos2']:.4f} (기준 0.045) — 손계산 여유는 작지만 AVL 결과(SM {d0['SM'] * 100:.0f} %, Cn_β {st_cr['Cnb']:.3f})는 이전 꼬리보다 같거나 큼.</li>
</ul>

<h2>7. 붐 다리 항력과 비행거리 영향 (추정, rev3.6 덮개 다리 — rev3.8 에서 바뀌지 않음)</h2>
<p>AVL 은 다리를 모델링하지 않으므로 평판 면적 f = CD·A 로 따로 계산했습니다. rev3.6 CAD (<code>design/cad/iface_legs.py</code>, <code>parts_small.py</code>, 읽기만): 노출 관 {LEG['L_exp']:.0f} mm (엘보 보스 밑 {GM['fus']['gear']['legs']['Lcant']} − 발 보스 위 {GM['fus']['gear']['legs']['footT'] + GM['fus']['gear']['legs']['footSock'] + 2}) 에 눈물방울 덮개 (두께 {LEG['fairT']:.0f} · 시위 {GM['fus']['gear']['legs']['fairC']} mm, t/c 0.33, 끝 틈 0.5 ×2),
엘보 아래 반쪽 = 소켓 보스 Ø{2 * LEG['bossR']:.0f} + <b>보스 높이만 뒤 꼬리</b>(반폭 11 → 1.2, 덮개 뒷전까지) + 원뿔 R{LEG['bossR']:.0f}→21.5 (꼬리 없음) + 안장 클램프 몸 폭 45 (앞뒤 세로 모서리 4 mm 모따기, 붐 원 제외),
발 = 원판 Ø36 × {GM['fus']['gear']['legs']['footT']} (그대로) + 원뿔·보스 Ø27 + 뒤 꼬리. computeDesign 은 이제(지난 수정 요청 반영) 관 덮개 CD {GM['aero']['legDrag']['fairCD']} 와 아래 부분별 CD 를 그대로 써서 f {FCD:.4f} m² — 이 표의 중간값과 같음.</p>
<div class="tbl"><table><thead><tr><th>부분 (×4)</th><th>정면 면적 1개 (mm²)</th><th>CD 낮음/중간/높음</th><th>f 중간 (m², ×4)</th><th>근거 (추정)</th></tr></thead><tbody>
<tr><th>관 덮개</th><td>{FA['fair'] * 1e6:.0f}</td><td>{CDF['fair'][0]} / {CDF['fair'][1]} / {CDF['fair'][2]}</td><td>{FPM['fair']:.4f}</td><td>t/c 0.33 유선형 지주, Re<sub>c</sub> {LEG['Re_fair_c'] / 1000:.0f}k — 층류 박리 거품 위험이라 높음 0.16 (Hoerner, <i>Fluid-Dynamic Drag</i>, 1965, 6장; NASA GRC <a href="https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/shape-effects-on-drag/">shape effects</a>)</td></tr>
<tr><th>엘보 소켓 보스 + 꼬리</th><td>{FA['boss_tail'] * 1e6:.0f}</td><td>{CDF['boss_tail'][0]} / {CDF['boss_tail'][1]} / {CDF['boss_tail'][2]}</td><td>{FPM['boss_tail']:.4f}</td><td>원기둥 + 쐐기 뒤몸 (꼬리가 어깨 R16 안쪽 반폭 11 에서 시작, 반각 약 16°) — 원기둥 1.0 의 약 60 % (Hoerner 3장 뒤몸·분리판)</td></tr>
<tr><th>엘보 원뿔 (꼬리 없음)</th><td>{FA['cone'] * 1e6:.0f}</td><td>{CDF['cone'][0]} / {CDF['cone'][1]} / {CDF['cone'][2]}</td><td>{FPM['cone']:.4f}</td><td>그대로 (CAD: 꼬리를 원뿔 위까지 올리면 +4 g/개)</td></tr>
<tr><th>안장 클램프 몸</th><td>{FA['clamp'] * 1e6:.0f}</td><td>{CDF['clamp'][0]} / {CDF['clamp'][1]} / {CDF['clamp'][2]}</td><td>{FPM['clamp']:.4f}</td><td>폭 45 각진 몸, 모서리 모따기 4 (r/w 0.09) + 붐 경계층(약 10 mm) 안 돌출부 (Hoerner 8장)</td></tr>
<tr><th>발 원판 Ø36</th><td>{FA['foot_disc'] * 1e6:.0f}</td><td>{CDF['foot_disc'][0]} / {CDF['foot_disc'][1]} / {CDF['foot_disc'][2]}</td><td>{FPM['foot_disc']:.4f}</td><td>그대로 (땅 닿는 면)</td></tr>
<tr><th>발 원뿔·보스 + 꼬리</th><td>{FA['foot_tail'] * 1e6:.0f}</td><td>{CDF['foot_tail'][0]} / {CDF['foot_tail'][1]} / {CDF['foot_tail'][2]}</td><td>{FPM['foot_tail']:.4f}</td><td>짧은 원기둥 + 뒤 꼬리</td></tr>
<tr><th>합계 f (m²)</th><td></td><td><b>{LEG['f_fair_low']:.4f} / {FM:.4f} / {LEG['f_fair_high']:.4f}</b></td><td><b>{FM:.4f}</b></td><td>computeDesign {FCD:.4f} (중간값 반영됨). 뒤 다리 차폐 이득은 빼서 보수적</td></tr>
<tr><th>참고: 맨 다리 (rev3.5)</th><td>정면 {LEG['A_frontal_total'] * 1e6:.0f}</td><td>{LEG['f_low']:.4f} / {LEG['f_mid']:.4f} / {LEG['f_high']:.4f}</td><td>{LEG['f_mid']:.4f}</td><td>computeDesign fBare {GM['aero']['legDrag']['fBare']:.4f} — 같은 식이라 일치 (Re<sub>d</sub> {LEG['Re_d'] / 1000:.0f}k 원기둥 CD 1.0)</td></tr>
</tbody></table></div>
<h3>AVL 밖 항력 항목 (computeDesign fParts, m²)</h3>
<div class="tbl"><table><thead><tr><th>항목</th><th>f (m²)</th><th>ΔCD₀ (×1.10 / S {S0:.3f} m²)</th></tr></thead><tbody>
{fp_rows}
</tbody></table></div>
<p>순항 {cr0['V']:.1f} m/s, {M0:g} kg: AVL 밖 CD₀ 옛 배 아치 {CDO_OLD:.4f} · computeDesign 덮개 다리 {CDO_CD:.4f} → <b>{CDO_LEG:.4f}</b> (CAD 부분별, ΔCD₀ +{dCD_leg:.4f}; 낮음 {CDO_LOW - CDO_CD:+.4f} · 높음 {CDO_HIGH - CDO_CD:+.4f}) · 맨 다리 {CDO_BARE:.4f}. 전체 CD {cr0['CD']:.4f} (유도 {cr0['CDi']:.4f}, AVL 점성+추가 {cr0['CDv']:.4f}) → <b>L/D {LD_OLD:.2f} (옛) · {cr0['LD_cd_gear']:.2f} (computeDesign) → {cr0['LD']:.2f} (CAD 덮개 다리)</b> · 맨 다리 {LD_of(CDO_BARE):.2f}.</p>
{ch_ld}
<h3>계산기 비행거리 (computeDesign 의 gear 항목만 바꿔 다시 계산 — leg_range.js, html 은 안 고침)</h3>
<div class="tbl"><table><thead><tr><th>가정</th><th>f gear (m²)</th><th>{ML:g} kg</th><th>{M0:g} kg</th><th>{MH:g} kg</th></tr></thead><tbody>
{range_rows()}
</tbody></table></div>
<div class="box w"><b>판단:</b> 덮개 효과는 큼 — 맨 다리 대비 {M0:g} kg 비행거리 {q89b['km']:.1f} → {q89m['km']:.1f} km (CAD 중간 추정 = computeDesign). 천이 가속 {acc_of(q89m):.2f} m/s² (21 V {acc_of(q89m, True):.2f}) — 1 m/s² 미달은 계산기에서도 빨강(추정, SITL S7 이 판정). 남은 다리 항력의 큰 몫: 클램프 {FPM['clamp']:.4f} · 보스 {FPM['boss_tail']:.4f} · 원뿔 {FPM['cone']:.4f} m² (엘보 꼬리를 원뿔 위까지 +4 g/개). 불확실성: f {LEG['f_fair_low']:.4f}~{LEG['f_fair_high']:.4f} m² (계산기 비행거리 {lr('fair_high', M0)['km']:.1f}~{lr('fair_low', M0)['km']:.1f} km). 첫 비행 순항 전류로 보정.</div>

<h2>8. 날개폭별 비교 (모두 {M0:g} kg, 같은 computeDesign)</h2>
<div class="tbl"><table><thead><tr><th>b (mm)</th><th>AR</th><th>비행 CG (MAC %)</th><th>SM % 손/AVL</th><th>Vh / Vv</th><th>Vs AVL</th><th>첫 실속 2y/b</th><th>순항 V</th><th>순항 L/D (다리 포함)</th><th>승강타 여유</th><th>나선 2배 s</th></tr></thead><tbody>
{span_rows()}
</tbody></table></div>
<p class="sub">b1500·1800·2200 은 verify 의 형상 해시 비교용으로 지금 computeDesign 기본 입력({M0:g} kg)에서 다시 돌림 — 보조익 시작 위치가 무게에 따라 조금 바뀌어(형상 해시에 들어감) 다른 무게로 돌리면 해시가 안 맞음. 같은 무게 비교라 작은 날개는 실속이 높음.</p>

<h2>9. computeDesign · 꼬리 관련 제안 (통합 담당에게 — 이 작업은 html 을 고치지 않음)</h2>
<ol>
<li><b>다리 항력</b>: 부분별 CD 반영 확인 — computeDesign f {FCD:.4f} = CAD 중간 추정 {FM:.4f} m². 더 고칠 것 없음.</li>
<li><b>실속</b>: 손계산 Vs {h0['Vs_v']:.2f} vs AVL {Vs_m[M0]:.2f} m/s ({M0:g} kg), 차이 {(Vs_m[M0] / h0['Vs_v'] - 1) * 100:+.1f} %. 더 고칠 것 없음.</li>
<li><b>xCGfly</b>: AVL SM {d0['SM'] * 100:.1f} % (보정 {d0['SM_eta'] * 100:.1f} %, 손 {d0['SM_hand'] * 100:.1f} %). 목표 위쪽 끝 — 비행시험 뒤 CG 를 약 {max(0, SM_SHIFT_X - d0['xd']):.0f} mm 뒤로(호버 허용 안) 옮기는 것은 선택.</li>
<li><b>옆놀이 안정 (Cl_β ≈ 0, 나선 2배 최소 {spiral_min:.2f} s)</b>: 지금 요구사항 안에서는 고칠 것 없음 (비행제어기가 처리). 다음 리비전 후보 (CHANGE_REQUESTS 로): 주익 상반각 1~2° 또는 핀 기울기 축소. 핀만 세우면 Cl_β −0.0127 (AVL, 추정용 비교). verify 나선 기준 경계라 b1800 처럼 4 s 아래로 가는 경우는 WARN.</li>
<li><b>Vh·Vv·cos² 여유</b>: AVL 은 이전 꼬리보다 SM·Cn_β 가 같거나 커서 ch ceil5 · swTE 축소(계획서 R5 대책)는 필요 없음.</li>
</ol>

<h2>10. 한계 · 파일</h2>
<ul class="sub">
<li>AVL 은 붐·멈춘 리프트 프롭·다리·핀 굽힘(R{GM['tail']['Rbend']})·고익 동체 옆놀이 효과를 모델링하지 않음. 핀 뿌리는 붐 중심선까지 늘려 붐 안 이어짐을 흉내냄. 실속은 임계단면법(풍동 기준 cl_max). 무게 분포는 무게예산 비례 확대. 다리 항력은 CAD 부분별 정면 면적 × 문헌 CD 손 추정 (낮음~높음 약 −28~+39 %).</li>
<li><code>analysis/avl/b2050</code> ({M0:g} kg 기준), <code>b2050_m8.9</code>, <code>b2050_m9.4</code>, <code>b1500</code>·<code>b1800</code>·<code>b2200</code> ({M0:g} kg) — plane.avl, *.mass, st_*/ft_*/fs_*, eig_*, results.json, *.in/*.log; <code>b2050/leg_range.json</code> (비행거리 what-if).</li>
<li><code>analysis/scripts/</code> — dump_geom.js → run_avl.py (+ run_xfoil.py N0012) → leg_range.js → make_report.py. README 6절 참고.</li>
</ul>
</main></body></html>"""
open(os.path.join(AN, 'aero_report.html'), 'w', encoding='utf-8').write(H)

md = f"""# 공력 해석 요약 (AVL 3.52 + XFOIL 6.99) — rev3.8 형상 b 2050 (GV293 꼬리)

생성 {now}. 입력: `airframe_design.html` computeDesign() 스냅샷 (형상 해시 {r0['hash']['shape']} = `design/cad/geom_2050.json`): b 2050, 시위 235, 상반각 0°, **GV293식 ∩ 꼬리** (핀 안쪽 {GM['tail']['cant']}° 기울기, 수평판 {GM['tail']['ch']}×{GM['tail']['Bfc']}, 핀 시위 {GM['tail']['cfr']}→{GM['tail']['cft']}, 승강타 2분할·방향타 시위 {GM['tail']['elevFrac']:.2f}/{GM['tail']['rudFrac']:.2f}, NACA 0012), 붐 다리 4개 + 덮개. VTOL {MS} kg ({M0:g} = 계산기 기본), 비행 CG = xCGfly {d0['xd']:.0f} mm ({d0['xcgf'] * 100:.1f} % MAC). 상세: `aero_report.html` (6b절 = 꼬리 비교).

## 판정 (리뷰 H1)
- **세로 안정·조종: 문제 없음.** SM AVL {d0['SM'] * 100:.1f} % (꼬리효율 0.9 보정 {d0['SM_eta'] * 100:.1f} %, 손 {d0['SM_hand'] * 100:.1f} %) — 목표 15~25 %의 위쪽 끝 (AVL 원값은 조금 넘지만 안정 쪽). Cm_α {st_cr['Cma']:.3f} /rad. 실속 트림 승강타 여유 {c0['de_margin_stall']:.1f}° (±20°).
- **방향 안정 Cn_β {st_cr['Cnb']:.4f} /rad** (이전 {O0['Cnb']:.4f}, {(st_cr['Cnb'] / O0['Cnb'] - 1) * 100:+.0f} %) — 권장 0.05~0.10 안.
- **방향타→옆놀이 Cl_δr {st_cr['Cld03']:.6f} /°** = Cn_δr 의 {abs(st_cr['Cld03'] / st_cr['Cnd03']) * 100:.0f} % (방향타 25° ≈ 보조익 {abs(25 * st_cr['Cld03'] / st_cr['Cld01']):.2f}°) — 무시할 만함. 방향타 효율 {(st_cr['Cnd03'] / O0['Cndr'] - 1) * 100:+.0f} %, 승강타 효율 {(st_cr['Cmd02'] / O0['Cmde'] - 1) * 100:+.0f} %.
- **주의: 옆놀이 안정 Cl_β ≈ 0** ({O0['Clb']:.4f} → {st_cr['Clb']:.4f} /rad). 핀 {GM['tail']['cant']}° 기울기가 상반각 효과를 지움 (핀만 세우면 −0.0127, AVL 비교). 나선 발산 2배 시간 1.1·Vs {ns0['modes']['spiral']['t_half_or_double']:.2f} s, 전체 경우 최소 {spiral_min:.2f} s (기준 ≥ {SPIRAL_LIM:g} s; b2050 8.9 kg 과 b1800 이 4 s 바로 아래 → verify 는 b1800 만 WARN). b1500·b1800 은 Cl_β 가 조금 양수(옆놀이 약간 불안정). 비행제어기 모드는 문제 없음, MANUAL 저속만 주의. 고칠 방법(상반각 1~2° 또는 핀 기울기 축소)은 요구사항 변경이라 다음 리비전 후보.
- 실속 {Vs_m[M0]:.2f} m/s ({M0:g} kg) — 요구 약 15.5 보다 {Vs_m[M0] - 15.5:+.2f}, verify 허용 17.1 안 (이전과 같은 이야기).

## 이전 꼬리와 비교 (b 2050)
""" + cmp_table('md') + f"""

이전 = rev3.6 AVL (git 0ffb9e0, 9.2 kg, xCGfly 494). rev3.6c·3.7a 는 꼬리 공력 형상이 같아 AVL 을 다시 돌리지 않았음 → 같은 값. 요약 사본 `avl/ref_rev3.6.json`.

## 고유모드 ({M0:g} kg 순항)
- 단주기 {md0['short']['re']:.2f}±{md0['short']['im']:.2f}j (ζ {md0['short']['zeta']:.2f}), 장주기 ζ {md0['phugoid']['zeta']:.3f} (주기 {md0['phugoid']['period']:.0f} s)
- 더치롤 {md0['dutch']['re']:.2f}±{md0['dutch']['im']:.2f}j (ζ {md0['dutch']['zeta']:.2f}; 1.1·Vs ζ {ns0['modes']['dutch']['zeta']:.2f})
- 롤 시정수 {1 / abs(md0['roll']['re']):.2f} s
- 나선 약한 발산: 2배 시간 순항 {md0['spiral']['t_half_or_double']:.1f} s, 1.1·Vs {ns0['modes']['spiral']['t_half_or_double']:.2f} s (기준 ≥ {SPIRAL_LIM:g} s)

## 무게별 ({MS} kg)
| 항목 | {ML:g} kg | {M0:g} kg | {MH:g} kg |
|---|---|---|---|
| 실속 AVL (손) | {Vs_m[ML]:.2f} ({R['b2050_m8.9']['hand']['Vs_v']:.2f}) | **{Vs_m[M0]:.2f}** ({h0['Vs_v']:.2f}) | {Vs_m[MH]:.2f} ({R['b2050_m9.4']['hand']['Vs_v']:.2f}) |
| 순항 L/D | {R['b2050_m8.9']['cases']['vtol_cruise']['LD']:.2f} | {cr0['LD']:.2f} | {R['b2050_m9.4']['cases']['vtol_cruise']['LD']:.2f} |
| 나선 2배 최소 (s) | {min(q['modes']['spiral']['t_half_or_double'] for q in R['b2050_m8.9']['cases'].values()):.2f} | {min(q['modes']['spiral']['t_half_or_double'] for q in r0['cases'].values()):.2f} | {min(q['modes']['spiral']['t_half_or_double'] for q in R['b2050_m9.4']['cases'].values()):.2f} |
| 계산기 비행거리 (km) | {lr('computeDesign', ML)['km']:.1f} | {q89['km']:.1f} | {lr('computeDesign', MH)['km']:.1f} |

## 날개폭 비교 ({M0:g} kg; SM AVL @ 비행 CG, Vs AVL, 순항 L/D 다리 포함)
""" + '\n'.join(f"- b{R[c]['b']:.0f}: SM {D[c]['SM'] * 100:.1f} % (손 {D[c]['SM_hand'] * 100:.1f}), Vs {R[c]['stall']['vtol']['real']['Vs']:.2f} m/s, L/D {R[c]['cases']['vtol_cruise']['LD']:.1f}, Cn_β {R[c]['cases']['vtol_cruise']['st']['Cnb']:.3f}, Cl_β {R[c]['cases']['vtol_cruise']['st']['Clb']:+.4f}, 나선 2배 순항 {R[c]['cases']['vtol_cruise']['modes']['spiral']['t_half_or_double']:.1f} / 1.1·Vs {R[c]['cases']['vtol_nearstall']['modes']['spiral']['t_half_or_double']:.2f} s (이전 SM {REF['cases'][c]['SM'] * 100:.1f} %, Cl_β {REF['cases'][c]['Clb']:+.4f})" for c in SPAN_CASES) + f"""

## 붐 다리 항력 (추정, rev3.6 덮개 다리 그대로)
- computeDesign 이 부분별 CD 를 반영: f {FCD:.4f} m² = CAD 중간 추정 {FM:.4f} ({LEG['f_fair_low']:.4f}~{LEG['f_fair_high']:.4f}). 맨 다리 {LEG['f_mid']:.4f}
- 계산기 비행거리 {M0:g} kg {q89['km']:.1f} km ({lr('fair_high', M0)['km']:.1f}~{lr('fair_low', M0)['km']:.1f}), 맨 다리면 {q89b['km']:.1f} km. 천이 가속 {acc_of(q89m):.2f} m/s² (21 V {acc_of(q89m, True):.2f}) — 판정은 SITL S7 (통합 담당)

## computeDesign · 꼬리 제안 (통합 담당)
1. 다리 항력·실속 식: 더 고칠 것 없음 (반영 확인)
2. xCGfly: AVL SM {d0['SM'] * 100:.1f} % (목표 위쪽 끝) — 비행시험 뒤 CG 뒤로 이동은 선택
3. Cl_β ≈ 0: 이번 리비전은 그대로 (요구사항 안). 다음 리비전 후보로 CHANGE_REQUESTS 에 올릴지 사용자 판단 — 주익 상반각 1~2° 또는 핀 기울기 축소
4. Vh·Vv 여유 대책(ch ceil5, swTE 축소)은 AVL 결과로 보면 필요 없음

## 한계
AVL 은 붐·멈춘 프롭·다리·핀 굽힘(R{GM['tail']['Rbend']})·고익 동체 옆놀이 효과 미포함 (고익 효과는 Cl_β 를 안정 쪽으로 — 추정). 핀 뿌리는 붐 중심선까지 늘림. 승강타 2분할은 같은 방향 한 조종면으로 봄. 실속은 임계단면법. 다리 항력·비행거리는 추정 (첫 비행 순항 전류로 보정).
"""
open(os.path.join(AN, 'aero_summary.md'), 'w', encoding='utf-8').write(md)
print('SM', round(d0['SM'] * 100, 1), 'Vs', {k: round(v, 2) for k, v in Vs_m.items()}, 'LD', round(cr0['LD_cd_gear'], 2), '->', round(cr0['LD'], 2), 'range', q89['km'], '->', q89m['km'])
