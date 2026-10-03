"""Build ../aero_report.html and ../aero_summary.md from ../avl/*/results.json and ../xfoil/polars.json"""
import json, os, math, html, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); AN = os.path.join(HERE, '..')
CASES = ['b1800', 'b1800_taper065', 'b1200', 'b2500']
R = {c: json.load(open(os.path.join(AN, 'avl', c, 'results.json'))) for c in CASES}
POL = json.load(open(os.path.join(AN, 'xfoil', 'polars.json')))
CDO = {'vtol': 0.025, 'plane': 0.012}
G, RHO = 9.81, 1.225


def f(v, n=2):
    return '—' if v is None else f"{v:.{n}f}"


# ---------- derived numbers ----------
def derived(c):
    r = R[c]; h = r['hand']; g = r['geom']; np_ = r['np']
    xcgf = (h['xCG'] - g['xLE']) / g['MAC']
    X = g['Wf'] ** 2 * g['L'] / (g['S'] * g['MAC'])
    tail_hand = h['etaT'] * h['Vh'] * (h['at'] / h['aw']) * (1 - h['deps'])
    d = dict(xcgf=xcgf, X=X, tail_hand=tail_hand,
             NP_avl=np_['plane']['NPf'], SM_avl=np_['plane']['NPf'] - xcgf,
             dfus_avl=np_['wing']['NPf'] - np_['wingbody']['NPf'], tail_avl=np_['plane']['NPf'] - np_['wingbody']['NPf'],
             deps_avl=1 - r['downwash']['ratio'], kf_avl=(np_['wing']['NPf'] - np_['wingbody']['NPf']) / X)
    return d


D = {c: derived(c) for c in CASES}

# fit correction factors for hand NP formula: NP = 0.25 + eta*Vh*(at/aw)*(1-ke*deps) - kf*X
# fuselage coefficient straight from AVL (+0.05 margin for booms / stopped lift props not in AVL);
# downwash factor fitted so the hand NP lands 0.01 MAC ahead of AVL (conservative)
KF_R = round(sum(D[c]['kf_avl'] for c in CASES) / len(CASES) + 0.05, 2)
best = None
for ke in [0.50 + 0.01 * i for i in range(51)]:
    err = 0
    for c in CASES:
        h = R[c]['hand']
        npc = 0.25 + h['etaT'] * h['Vh'] * (h['at'] / h['aw']) * (1 - ke * h['deps']) - KF_R * D[c]['X']
        err += (npc - (D[c]['NP_avl'] - 0.01)) ** 2
    if best is None or err < best[0]: best = (err, ke)
KE = KF = None
KE_R = round(best[1], 2)
for c in CASES:
    h = R[c]['hand']
    D[c]['NP_rec'] = 0.25 + h['etaT'] * h['Vh'] * (h['at'] / h['aw']) * (1 - KE_R * h['deps']) - KF_R * D[c]['X']


def ld_curve(c, cfg):
    r = R[c]; S = r['geom']['S'] * 1e-6; m = r['mass'][cfg]['m']; out = []
    for row in r['sweep']['design']:
        V = math.sqrt(2 * m * G / (RHO * S * row['CL']))
        CD = row['CDi'] + row['CDv'] + CDO[cfg]
        out.append((V, row['CL'] / CD, row['CL'], 0.5 * RHO * V ** 3 * S * CD))
    return out


# ---------- SVG charts ----------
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


# Chart 1: XFOIL SD7062 cl-alpha
ch_pol = line_chart([(f"Re {int(k.split('_')[1])//1000}k", [(r[0], r[1]) for r in POL[k]], False) for k in ('SD7062_100000', 'SD7062_200000', 'SD7062_300000')],
                    '받음각 α (°)', '단면 양력계수 cl', xr=(-6, 18), yr=(-0.4, 1.8), refs=[('h', 1.41, '풍동 기준 cl_max ≈ 1.41 (Re 200k)')])
ch_drag = line_chart([(f"Re {int(k.split('_')[1])//1000}k", [(r[2], r[1]) for r in POL[k] if r[0] <= 14], False) for k in ('SD7062_100000', 'SD7062_200000', 'SD7062_300000')],
                     '단면 항력계수 cd', '단면 양력계수 cl', xr=(0, 0.06), yr=(-0.4, 1.8))


# Chart 2: span loading at stall, rect vs taper 0.65
def span_ratio(c):
    r = R[c]; st = r['stall']['vtol']['real']; CLm = st['CLmax']; rows = r['sweep']['design']
    # interpolate strip cl at CLm between the bracketing sweep rows
    for i in range(1, len(rows)):
        if rows[i]['CL'] >= CLm: break
    a, b = rows[i - 1], rows[i]; t = (CLm - a['CL']) / (b['CL'] - a['CL'])
    S = r['geom']['S'] * 1e-6; m = r['mass']['vtol']['m']; V = math.sqrt(2 * m * G / (RHO * S * CLm))
    import importlib.util
    spec = importlib.util.spec_from_file_location('ra', os.path.join(HERE, 'run_avl.py')); ra = importlib.util.module_from_spec(spec); spec.loader.exec_module(ra)
    half = r['b'] / 2 / 1000; out = []; cl_pts = []
    for (y, cc, c0), (_, _, c1) in zip(a['wing'], b['wing']):
        cl = c0 + t * (c1 - c0); cm = ra.clmax_real(V * cc / 1.5e-5)
        out.append((y / half, cl / cm)); cl_pts.append((y / half, cl))
    return out, cl_pts, CLm
sr_rect, cl_rect, clm_rect = span_ratio('b1800'); sr_tap, cl_tap, clm_tap = span_ratio('b1800_taper065')
yb_frac = 1 / 3
ch_span = line_chart([('직사각형 (현재 설계, λ=1)', sr_rect, False), ('테이퍼 λ=0.65 (비교)', sr_tap, True)],
                     '반날개 위치 2y/b (0=중앙, 1=날개끝)', '국부 cl / 국부 cl_max', xr=(0, 1), yr=(0, 1.1),
                     refs=[('h', 1.0, '실속 시작'), ('v', yb_frac, '붐 위치 (중앙부 끝)'), ('v', R['b1800']['geom']['Wf'] / 2 / 900, '동체')])

# Chart 3: elevator trim vs CL
sw = R['b1800']['sweep']
ch_de = line_chart([(f"앞 한계 CG ({(R['b1800']['hand']['cgFwd']-510)/245*100:.0f}% MAC)", [(q['CL'], q['de']) for q in sw['fwd']], False),
                    ('설계 CG (30% MAC)', [(q['CL'], q['de']) for q in sw['design']], False),
                    (f"뒤 한계 CG ({(R['b1800']['hand']['cgAft']-510)/245*100:.0f}% MAC)", [(q['CL'], q['de']) for q in sw['aft']], True)],
                   '기체 양력계수 CL (트림)', '필요 승강타 δe (°, +=뒷전 아래)', xr=(0.1, 1.6), yr=(-12, 6),
                   refs=[('v', R['b1800']['stall']['vtol']['real']['CLmax'], 'CLmax(실속)'), ('v', R['b1800']['cases']['vtol_cruise']['CL'], '순항')])

# Chart 4: L/D vs speed
ldv = ld_curve('b1800', 'vtol'); ldp = ld_curve('b1800', 'plane')
ch_ld = line_chart([('VTOL 3.3 kg (리프트 모터·프롭 달림)', [(v, ld) for v, ld, _, _ in ldv if v <= 28], False),
                    ('비행기 2.3 kg', [(v, ld) for v, ld, _, _ in ldp if v <= 28], False)],
                   '대기속도 V (m/s)', '양항비 L/D', xr=(7, 28),
                   refs=[('v', R['b1800']['hand']['Vcr'], '설계 순항 16.7'), ('h', 8, '설계 가정 L/D 8')], yr=(0, 16))

# Chart 5: root locus (vtol cruise + slow)
def eigpts(k):
    md = R['b1800']['cases'][k]['modes']; names = {'short': '단주기', 'phugoid': '장주기', 'dutch': '더치롤', 'roll': '롤', 'spiral': '나선'}
    pts = []; labs = []
    for m in ('short', 'phugoid', 'dutch', 'roll', 'spiral'):
        if m in md: pts.append((md[m]['re'], md[m]['im'])); labs.append(names[m])
    return pts, labs
p1, l1 = eigpts('vtol_cruise'); p2, l2 = eigpts('vtol_slow')
ch_eig = line_chart([('VTOL 순항 16.7 m/s', p1, False), ('VTOL 저속 1.3Vs', p2, False)], '실수부 (1/s, 음수=안정)', '허수부 (rad/s)',
                    xr=(-14, 1), yr=(-0.5, 7), refs=[('v', 0, '안정 경계')], pts_only=True, labels=[l1, [''] * len(l2)])

# ---------- tables ----------
G18 = json.load(open(os.path.join(AN, 'avl', 'b1800', 'geom.json'), encoding='utf-8'))
r18 = R['b1800']; h18 = r18['hand']; d18 = D['b1800']


def mode_rows(c):
    out = []
    names = [('short', '단주기 (피치)'), ('phugoid', '장주기 (퓨고이드)'), ('dutch', '더치롤'), ('roll', '롤 수렴'), ('spiral', '나선')]
    for key, nm in names:
        cells = []
        for k in ('vtol_cruise', 'vtol_slow', 'plane_cruise', 'plane_slow'):
            m = R[c]['cases'][k]['modes'].get(key)
            if not m: cells.append('—'); continue
            if m['im'] > 0:
                cells.append(f"{m['re']:.2f} ± {m['im']:.2f}j<br><small>ωn {m['wn']:.2f} rad/s · ζ {m['zeta']:.2f} · 주기 {m['period']:.1f} s</small>")
            else:
                tt = m['t_half_or_double']
                cells.append(f"{m['re']:.3f}<br><small>{'시정수 %.2f s' % (1/abs(m['re'])) if m['re']<0 and key=='roll' else ('반감 %.1f s' % tt if m['re']<0 else '<b class=warn>2배 시간 %.1f s</b>' % tt)}</small>")
        out.append(f"<tr><th>{nm}</th>" + ''.join(f'<td>{c_}</td>' for c_ in cells) + '</tr>')
    return '\n'.join(out)


def cmp_rows():
    rows = []
    def row(name, hand, avl, unit='', note='', n=3):
        diff = '' if hand is None or avl is None else f"{(avl-hand):+.{n}f}"
        rows.append(f"<tr><th>{name}</th><td>{f(hand,n)}{unit}</td><td><b>{f(avl,n)}</b>{unit}</td><td>{diff}</td><td>{note}</td></tr>")
    st = r18['stall']
    row('중립점 NP (MAC 비율)', h18['NPf'], d18['NP_avl'], '', '손계산이 보수적 (NP를 앞쪽으로 봄)')
    row('정안정 여유 SM @ CG 30% MAC', h18['SM'], d18['SM_avl'], '', '권장 10~20 %')
    row('NP 위치 (mm, 코 기준)', h18['xNP'], r18['np']['plane']['Xnp'], ' mm', '', 0)
    row('주익 단독 공력중심 (MAC 비율)', 0.25, r18['np']['wing']['NPf'], '', '손계산 가정 0.25 ✔')
    row('동체에 의한 NP 이동 ΔFus', -h18['dFus'], -d18['dfus_avl'], '', '손계산이 2배 크게 봄')
    row('꼬리 기여 (NP 이동)', d18['tail_hand'], d18['tail_avl'], '', '')
    row('하강류 기울기 dε/dα', h18['deps'], d18['deps_avl'], '', 'AVL은 꼬리가 높아(∩) 덜 받음')
    row('주익 양력경사 a_w (1/rad)', h18['aw'], r18['np']['wing']['CLa'], '', 'Helmbold ✔')
    row('수평꼬리 양력경사 a_t (1/rad, 자기 면적)', h18['at'], r18['stab_iso']['CLa_own'], '', '')
    row('기체 전체 CLα (1/rad)', None, r18['np']['plane']['CLa'], '', '')
    row('순항 받음각 α (°)', h18['alphaF'], r18['cases']['vtol_cruise']['alpha'], '°', '', 2)
    row('순항 트림: 꼬리 설치각/승강타 (°)', h18['itExact'], r18['cases']['vtol_cruise']['de'], '°', '손: 필요한 꼬리 설치각 / AVL: 꼬리 0°일 때 필요한 승강타 → 꼬리 0° 그대로 OK', 2)
    row('실속속도 VTOL 3.3 kg (m/s)', h18['Vs_v'], st['vtol']['real']['Vs'], ' m/s', f"XFOIL cl_max 쓰면 {st['vtol']['xfoil']['Vs']:.2f} (낙관)", 2)
    row('실속속도 비행기 2.3 kg (m/s)', h18['Vs_p'], st['plane']['real']['Vs'], ' m/s', f"XFOIL cl_max 쓰면 {st['plane']['xfoil']['Vs']:.2f}", 2)
    row('트림 CLmax (기체)', r18['geom']['CLe'], st['vtol']['real']['CLmax'], '', '손: 주익 3D CLmax = 0.9×2D', 3)
    row('수직꼬리 용적 Vv → Cnβ (1/rad)', h18['Vv'], r18['cases']['vtol_cruise']['st']['Cnb'], '', '왼쪽 Vv, 오른쪽 Cnβ (0.05~0.10 권장)', 3)
    row('순항 L/D (VTOL, 16.7 m/s)', 8.0, r18['cases']['vtol_cruise']['LD'], '', '추가 항력 CD0 +0.025 가정 (아래 설명)', 1)
    return '\n'.join(rows)


def span_rows():
    out = []
    for c, nm in (('b1200', '1200'), ('b1800', '1800 (기본)'), ('b2500', '2500'), ('b1800_taper065', '1800, 테이퍼 0.65')):
        r = R[c]; h = r['hand']; d = D[c]; st = r['stall']
        out.append(f"<tr><th>{nm}</th><td>{r['inputs']['mVtol']:.2f} / {r['inputs']['mPlane']:.2f}</td><td>{r['geom']['AR']:.2f}</td>"
                   f"<td>{h['NPf']:.3f} / <b>{d['NP_avl']:.3f}</b></td><td>{h['SM']*100:.1f} / <b>{d['SM_avl']*100:.1f}</b></td>"
                   f"<td>{h['Vs_v']:.2f} / <b>{st['vtol']['real']['Vs']:.2f}</b></td><td>{st['vtol']['real']['eta_first']:.2f}</td>"
                   f"<td>{r['cases']['vtol_cruise']['de']:+.1f}</td><td>{r['ctrl']['de_stall']['fwd']:+.1f}</td><td>{r['cases']['vtol_cruise']['LD']:.1f}</td>"
                   f"<td>{r['cases']['vtol_cruise']['modes']['spiral']['t_half_or_double']:.1f}</td></tr>")
    return '\n'.join(out)


def corr_rows():
    out = []
    for c in CASES:
        out.append(f"<tr><th>{c}</th><td>{R[c]['hand']['NPf']:.3f}</td><td>{D[c]['NP_rec']:.3f}</td><td><b>{D[c]['NP_avl']:.3f}</b></td><td>{D[c]['deps_avl']:.3f} / {R[c]['hand']['deps']:.3f}</td><td>{D[c]['kf_avl']:.2f}</td></tr>")
    return '\n'.join(out)


c18 = r18['ctrl']; m18 = r18['mass']
vc = r18['cases']['vtol_cruise']
best_ld_v = max(ldv, key=lambda q: q[1]); best_ld_p = max(ldp, key=lambda q: q[1])
CLm_ratio = {c: R[c]['stall']['vtol']['real']['CLmax'] / R[c]['geom']['CLe'] for c in CASES}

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

now = datetime.date.today().isoformat()
H = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>쿼드플레인 공력 해석</title><style>{CSS}</style></head><body><main>
<h1>쿼드플레인 공력 해석 (AVL + XFOIL)</h1>
<div class="sub">날개폭 1800 mm 기본형 · VTOL 3.3 kg / 비행기 2.3 kg · 설계 CG = 주익 앞전 + 30 % MAC ({h18['xCG']:.0f} mm) · 생성 {now} · 입력: airframe_design.html 의 computeDesign() (해석 시점 스냅샷: 주익 테이퍼비 1.0 = 직사각형, 시위 {r18['geom']['cr']:.0f} mm)</div>

<div class="tiles">
<div class="tile"><div class="k">정안정 여유 SM (AVL)</div><div class="v">{d18['SM_avl']*100:.0f} %</div><div class="n">손계산 {h18['SM']*100:.0f} % · 권장 10~20 %</div></div>
<div class="tile"><div class="k">중립점 NP (AVL)</div><div class="v">{r18['np']['plane']['Xnp']:.0f} mm</div><div class="n">{d18['NP_avl']*100:.1f} % MAC · 손계산 {h18['xNP']:.0f} mm</div></div>
<div class="tile"><div class="k">실속속도 VTOL 3.3 kg</div><div class="v">{r18['stall']['vtol']['real']['Vs']:.1f} m/s</div><div class="n">손계산 {h18['Vs_v']:.1f} · 비행기 2.3 kg: {r18['stall']['plane']['real']['Vs']:.1f}</div></div>
<div class="tile"><div class="k">실속 시작 위치</div><div class="v">붐 안쪽</div><div class="n">중앙부(동체~붐) 먼저 → 보조익 살아 있음 ✔</div></div>
<div class="tile"><div class="k">순항 L/D (16.7 m/s)</div><div class="v">{vc['LD']:.1f}</div><div class="n">설계 가정 8 · 최대 {best_ld_v[1]:.1f} @ {best_ld_v[0]:.1f} m/s</div></div>
</div>

<div class="box"><b>한 줄 결론:</b> 기체는 세로·가로 모두 안정하고(나선 모드만 아주 약하게 불안정 — 일반 RC기 수준, 비행제어기가 잡음), 손계산 중립점은 AVL보다 <b>약 {(d18['NP_avl']-h18['NPf'])*r18['geom']['MAC']:.0f} mm 앞</b>으로 나와 <b>안전한 쪽</b>입니다. 실속속도는 손계산보다 <b>{(r18['stall']['vtol']['real']['Vs']/h18['Vs_v']-1)*100:+.0f} %</b> (직사각형 날개는 중앙부 하중이 커서 3D CLmax가 조금 낮음). 순항 16.7 m/s 에서 VTOL 상태 L/D ≈ {vc['LD']:.0f} (붐·멈춘 프롭 항력 추정 포함) 로 <b>설계 가정 8 은 약간 보수적</b>이라 그대로 두어도 됩니다. 항속을 늘리려면 순항을 {best_ld_v[0]:.0f}~{best_ld_v[0]+1.5:.0f} m/s 로 낮추면 L/D ≈ {best_ld_v[1]:.0f}.</div>

<h2>1. 무엇을 어떻게 계산했나</h2>
<ul>
<li><b>XFOIL 6.99</b> (MIT, 패널법 + 경계층): SD7062 Re 60k~300k, NACA 0009 Re 60k~250k, Ncrit 9 (보통 바람). → 단면 양력·항력·모멘트 곡선(폴라).</li>
<li><b>AVL 3.52</b> (MIT, 와류격자법 VLM): 주익(중앙 직사각형 + 외측 패널, 상반각 2°, 설치각 2.5° → 날개끝 −1.5°), ∩ 꼬리(수평판 1 + 수직핀 2), 동체(등가 원형 단면 slender body), 보조익·승강타·방향타. 질량 파일은 무게 예산 항목을 실제 위치(붐 위 모터 앞/뒤, 날개 길이 방향 분포 등)에 나눠 놓고 관성모멘트를 계산.</li>
<li><b>실속</b>: AVL은 실속을 모르므로 <i>임계단면법</i> — 트림 상태 날개 띠(strip)마다 국부 cl 을 그 띠의 레이놀즈수에서의 2D cl_max 와 비교, 처음으로 1에 닿는 CL 을 기체 CLmax 로 봄. 2D cl_max 는 설계 파일과 같은 풍동 기준값(CLmax3D/0.9: Re 100k 1.33, 200k 1.41)을 쓰고, XFOIL 값(약 1.59, 낙관적)은 참고로만 표시.</li>
<li><b>AVL이 빠뜨리는 것</b>: 붐(Ø{20} 튜브), 멈춘 리프트 프롭·모터, 랜딩기어, 동체 마찰항력 → 항력에 CD0 +{CDO['vtol']} (VTOL) / +{CDO['plane']} (비행기) 를 따로 더함(추정). 붐·멈춘 프롭의 피치 효과도 빠지므로 NP는 실제보다 1~2 % MAC 뒤로 나올 수 있음 → 손계산이 보수적인 게 오히려 좋음.</li>
</ul>

<h2>2. 손계산 vs AVL (b = 1800)</h2>
<div class="tbl"><table><thead><tr><th>항목</th><th>손계산 (computeDesign)</th><th>AVL/XFOIL</th><th>차이</th><th>메모</th></tr></thead><tbody>
{cmp_rows()}
</tbody></table></div>

<h2>3. 실속: 어디서 먼저 떨어지나</h2>
<p>트림 CLmax 에서의 날개 띠별 <b>국부 cl / 국부 cl_max</b>. 1에 닿는 곳이 처음 실속하는 곳입니다. 현재 설계(직사각형)는 <b>동체 옆 ~ 붐(2y/b ≈ 0.07~0.33)</b> 전체가 거의 동시에 1에 닿고, 날개끝은 0.6 근처라 <b>보조익 구간이 한참 여유</b> — 끝 실속(스핀 진입) 위험이 낮은 좋은 분포입니다. 다만 중앙부가 일찍 한계에 닿아 기체 CLmax 가 {r18['stall']['vtol']['real']['CLmax']:.2f} (테이퍼 0.65 이면 {R['b1800_taper065']['stall']['vtol']['real']['CLmax']:.2f}) 로 손계산 {r18['geom']['CLe']:.2f} 보다 낮습니다.</p>
{ch_span}
<p class="sub">실속 시작 위치(반날개 비율): 1200 → {R['b1200']['stall']['vtol']['real']['eta_first']:.2f}, 1800 → {r18['stall']['vtol']['real']['eta_first']:.2f}, 2500 → {R['b2500']['stall']['vtol']['real']['eta_first']:.2f} (모두 붐 위치 = 중앙부 바깥 끝). 실속 시 받음각 ≈ {r18['stall']['vtol']['real']['alpha']:.1f}°, 승강타 {r18['stall']['vtol']['real']['de']:+.1f}°.</p>

<h3>XFOIL 폴라 (SD7062)</h3>
{ch_pol}
{ch_drag}
<p class="sub">XFOIL은 저레이놀즈에서 cl_max 를 0.15~0.2 높게 주는 경향이 있어(실속 박리 과소평가) 실속 판정에는 풍동 기준값을 썼습니다. 영양력각 ≈ −4.2°, cl 경사 6.2 /rad (=0.99·2π), Cm ≈ −0.08 — 설계 파일 가정(−4°, −0.09)과 잘 맞습니다. 수평꼬리 NACA 0009 는 Re 100~160k 에서 cl_max ≈ 0.82~0.85; AVL 트림에서 꼬리 cl 은 최대 0.19 라 <b>꼬리 실속 걱정 없음</b>.</p>

<h2>4. 세로 트림·승강타</h2>
{ch_de}
<ul>
<li>순항(CL {vc['CL']:.2f}): 설계 CG 에서 승강타 {vc['de']:+.1f}° — <b>수평꼬리 설치각 0° 그대로 맞음</b> (손계산은 {h18['itExact']:+.2f}° 권장, 차이 무시 가능).</li>
<li>실속 직전 + 앞 한계 CG: 승강타 {c18['de_stall']['fwd']:+.1f}° 필요 → 승강타 타각 ±20° 중 절반도 안 씀. <b>승강타 권장 타각: 위 15° / 아래 10°</b> (+ 지수(expo) 30 %).</li>
<li>Cm_δe = {c18['Cmde']:.4f} /° (τ = {r18['stab_iso']['tau']:.2f}, 35 % 시위 승강타).</li>
</ul>

<h2>5. 동안정 (고유모드)</h2>
<p>AVL MODE 해석. 실수부 &lt; 0 이면 안정. 관성모멘트(설계 CG 기준): VTOL Ixx {m18['vtol']['Ixx']:.3f}, Iyy {m18['vtol']['Iyy']:.3f}, Izz {m18['vtol']['Izz']:.3f} kg·m² / 비행기 Ixx {m18['plane']['Ixx']:.3f}, Iyy {m18['plane']['Iyy']:.3f}, Izz {m18['plane']['Izz']:.3f} kg·m². (리프트 모터 4개가 붐 위 앞뒤에 있어 VTOL 쪽 Iyy·Izz 가 큼)</p>
<div class="tbl"><table><thead><tr><th>모드</th><th>VTOL 순항 {r18['cases']['vtol_cruise']['V']:.1f} m/s</th><th>VTOL 저속 {r18['cases']['vtol_slow']['V']:.1f} m/s</th><th>비행기 순항 {r18['cases']['plane_cruise']['V']:.1f} m/s</th><th>비행기 저속 {r18['cases']['plane_slow']['V']:.1f} m/s</th></tr></thead><tbody>
{mode_rows('b1800')}
</tbody></table></div>
{ch_eig}
<ul>
<li><b>단주기</b> ζ ≈ {r18['cases']['vtol_cruise']['modes']['short']['zeta']:.2f}: 잘 감쇠됨 (0.35~1.3 권장 범위 안).</li>
<li><b>장주기</b> ζ ≈ {r18['cases']['vtol_cruise']['modes']['phugoid']['zeta']:.2f}: 약하지만 안정 — 보통 RC기 수준, TECS(ArduPilot)가 처리.</li>
<li><b>더치롤</b> ζ ≈ {r18['cases']['vtol_cruise']['modes']['dutch']['zeta']:.2f}, ωn {r18['cases']['vtol_cruise']['modes']['dutch']['wn']:.1f} rad/s: 안정 (ζ ≥ 0.08 권장).</li>
<li><b>나선</b>: 약하게 불안정, 2배 시간 순항 {r18['cases']['vtol_cruise']['modes']['spiral']['t_half_or_double']:.0f} s / 저속 {r18['cases']['vtol_slow']['modes']['spiral']['t_half_or_double']:.0f} s. 외측 상반각 2°, 고익이라 Clβ = {r18['cases']['vtol_cruise']['st']['Clb']:.3f} /rad 로 작음 (나선 조건 ClβCnr/ClrCnβ = {r18['cases']['vtol_cruise']['st']['Clb']*r18['cases']['vtol_cruise']['st']['Cnr']/(r18['cases']['vtol_cruise']['st']['Clr']*r18['cases']['vtol_cruise']['st']['Cnb']):.2f}, 1 이상이면 안정). 비행제어기 쓰면 문제 없음. 수동(MANUAL) 비행 시 수 초마다 수평 보정이 필요한 정도.</li>
</ul>

<h2>6. 조종면 효율</h2>
<div class="tbl"><table><thead><tr><th>조종면</th><th>AVL 미계수 (/°)</th><th>결과</th><th>판정</th></tr></thead><tbody>
<tr><th>보조익 (y {G18['wing']['ail']['y1']}~{G18['wing']['ail']['y2']} mm, 25 % 시위)</th><td>Cl_δa = {c18['Clda']:.4f}</td><td>±15° 에서 pb/2V = {c18['pb2V_15']:.3f} → 롤속도 순항 {c18['p_15_vtol_cruise']:.0f} °/s, 저속 {c18['p_15_vtol_slow']:.0f} °/s</td><td class="ok">충분 (기준 0.07). 실제는 AVL의 ~70 % → 0.13. <b>타각 ±12° 면 충분</b>. 역요(adverse yaw) Cn_δa/Cl_δa = {c18['adverse_yaw_ratio']:+.3f} 무시 가능</td></tr>
<tr><th>승강타 (35 % 시위)</th><td>Cm_δe = {c18['Cmde']:.4f}</td><td>실속 트림에 필요 {c18['de_stall']['fwd']:+.1f}° (앞 CG) / {c18['de_stall']['design']:+.1f}° (설계 CG)</td><td class="ok">충분</td></tr>
<tr><th>방향타 2개 (35 % 시위)</th><td>Cn_δr = {c18['Cndr']:.5f}</td><td>정상 옆미끄럼 β/δr = {abs(c18['beta_per_dr']):.2f} → 25° 에서 β {c18['beta_25']:.0f}°, 저속 측풍 대응 ≈ {c18['xwind_vtol_slow']:.1f} m/s</td><td class="ok">충분 (Cnβ 대비 방향타가 큼 → 타각 ±20° 권장)</td></tr>
</tbody></table></div>

<h2>7. 항력·양항비 (참고)</h2>
{ch_ld}
<p>VTOL 상태 최대 L/D ≈ <b>{best_ld_v[1]:.1f} @ {best_ld_v[0]:.1f} m/s</b>, 비행기 상태 ≈ <b>{best_ld_p[1]:.1f} @ {best_ld_p[0]:.1f} m/s</b>. 설계의 순항속도 1.7·Vs = {h18['Vcr']:.1f} m/s 는 최대 L/D 속도보다 빨라 L/D ≈ {vc['LD']:.1f} (설계 가정 8 보다 조금 좋음). 붐·멈춘 프롭 항력(CD0 +0.025)은 추정치라 ±30 % 불확실 — 첫 비행 로그(전류·대기속도)로 보정하세요.</p>

<h2>8. 날개폭별 빠른 비교</h2>
<div class="tbl"><table><thead><tr><th>b (mm)</th><th>VTOL/비행기 kg</th><th>AR</th><th>NP 손/AVL</th><th>SM % 손/AVL</th><th>Vs VTOL 손/AVL</th><th>첫 실속 2y/b</th><th>순항 δe°</th><th>실속 δe° (앞CG)</th><th>순항 L/D</th><th>나선 2배 s</th></tr></thead><tbody>
{span_rows()}
</tbody></table></div>
<p class="sub">1200·2500 은 computeDesign 의 autoMass(무게 자동)로 정한 무게. 둘 다 AR 하한 5.5 에 걸려 형상 비율이 거의 같음. 모든 경우 손계산 SM 이 AVL 보다 4~5 %p 낮아(보수적) 안전.</p>

<h2>9. 손계산 공식 수정 제안 (computeDesign)</h2>
<ol>
<li><b>동체 NP 이동</b> <code>dFus = 0.526·Wf²·L/(S·MAC)</code> → <b><code>{KF_R:.2f}·Wf²·L/(S·MAC)</code></b>. AVL slender-body 결과는 계수 {min(D[c]['kf_avl'] for c in CASES):.2f}~{max(D[c]['kf_avl'] for c in CASES):.2f}. 붐·멈춘 리프트 프롭의 불안정 효과를 덮으려고 조금 크게 둠.</li>
<li><b>하강류</b> <code>deps = 2·aw/(π·AR)</code> → <b><code>{KE_R:.2f}·2·aw/(π·AR)</code></b> (∩ 꼬리: 수평판이 주익보다 약 {G18['tail']['zStabCL']-G18['wing']['zTube0']:.0f} mm 높아 하강류를 덜 받음). AVL 의 dε/dα 는 손 공식의 약 {sum(D[c]['deps_avl']/R[c]['hand']['deps'] for c in CASES)/4:.2f} 배 ({', '.join(f"{c} {D[c]['deps_avl']:.2f}" for c in CASES)}) 이지만, AVL 은 꼬리 효율 η=1 (점성 후류 무시) 이라 η 0.9 를 유지하고 계수는 {KE_R:.2f} 로 보수적으로 둠 — 이 조합이면 손계산 NP 가 AVL 보다 약 1 % MAC 앞(안전 쪽)에 옴.</li>
<li>위 두 개를 바꾼 NP (η 0.9 유지):
<div class="tbl"><table><thead><tr><th>case</th><th>현재 손계산 NP</th><th>수정 공식 NP</th><th>AVL NP</th><th>dε/dα AVL / 손</th><th>동체 계수 AVL</th></tr></thead><tbody>{corr_rows()}</tbody></table></div>
→ 수정하면 손계산 SM 이 약 {(sum(D[c]['NP_rec']-R[c]['hand']['NPf'] for c in CASES)/4)*100:.0f} %p 커짐. <b>단, 첫 비행은 지금처럼 CG 30 % MAC (SM 17~22 %) 로</b> 하고, 비행 로그로 확인한 뒤 CG 를 33~35 % MAC 까지 뒤로 옮기면 트림 항력이 조금 줄고 코 연장(noseExt)도 줄일 수 있습니다.</li>
<li><b>3D CLmax</b> <code>CLmax3D = 0.9 × 2D</code> → 테이퍼비별로: <b>λ = 1.0 (현재 직사각형): ×{0.9*CLm_ratio['b1800']:.2f}</b>, λ = 0.65: ×{0.9*CLm_ratio['b1800_taper065']:.2f}. (AVL/손 비율: {', '.join(f"{c} {CLm_ratio[c]:.3f}" for c in CASES)}). 직사각형이면 같은 Vs 를 위해 날개 면적 약 {(1/CLm_ratio['b1800']-1)*100:.0f} % 증가가 필요 — 또는 Vs 목표를 {r18['stall']['vtol']['real']['Vs']:.1f} m/s 로 받아들이기 (천이 완료속도 1.3·Vs = {1.3*r18['stall']['vtol']['real']['Vs']:.1f} m/s 로 갱신).</li>
<li><b>순항 L/D</b> <code>LD: 8</code> (전력·배터리 계산) — AVL+추정 항력으로 1.7·Vs 에서 {vc['LD']:.1f} 라 <b>8 유지 (보수적)</b>. 항속 목적이면 <code>Vcr = 1.3·Vs ≈ {1.3*r18['stall']['vtol']['real']['Vs']:.1f} m/s</code> 에서 L/D ≈ {r18['cases']['vtol_slow']['LD']:.0f} (단, 실속 여유가 작아지므로 바람 센 날은 1.6·Vs 이상).</li>
<li><b>수평꼬리 설치각</b> itExact 계산은 유지하되 도면 0° 그대로 — AVL 순항 승강타 {vc['de']:+.1f}° 로 확인.</li>
<li><b>보조익·승강타 서보 토크</b>: 실제 필요 타각이 작으므로(보조익 ±12°, 승강타 15°) 서보 토크 계산의 25°/20° 는 여유로 남겨도 됨.</li>
<li><b>비행기 전용(2.3 kg) 구성</b>: VTOL 부품을 떼면 같은 CG 를 위해 배터리 중심이 약 {m18['plane']['xBat']*1000:.0f} mm (VTOL 은 {m18['vtol']['xBat']*1000:.0f} mm) 로 앞으로 가야 함 → 배터리 베이 앞 한계 확인 필요.</li>
</ol>

<h2>10. "CFD로 공력 체크 되나?"</h2>
<p>네. 이 보고서가 그 1단계입니다. 이 크기 RC 기체는 보통 <b>XFOIL(단면) + AVL(기체 전체 VLM)</b> 로 안정성·트림·실속 위치를 보고, 이 조합이 손계산 오차(±20 %)를 대부분 없앱니다. 더 나아가려면:</p>
<ul>
<li><b>OpenVSP + VSPAERO</b> (무료): 동체·붐·프롭 디스크까지 넣은 패널법 — 붐·리프트 프롭 간섭과 프롭 후류 효과를 볼 수 있음. 다음 단계로 추천.</li>
<li><b>OpenFOAM / SU2 (RANS CFD)</b>: 실속 후 거동, 동체·붐 항력을 직접 계산. 메쉬 작업과 계산 시간이 크고(PC에서 경우당 수 시간), 저레이놀즈 천이 예측이 어려워 오히려 XFOIL보다 실속을 틀리게 낼 수 있음. 항력 정밀화가 꼭 필요할 때만 권장.</li>
<li>가장 확실한 검증은 <b>첫 비행 로그</b>: 실속속도, 순항 전류(→ L/D), 트림 승강타 위치를 이 표와 비교.</li>
</ul>

<h2>11. 파일</h2>
<ul class="sub">
<li><code>analysis/tools/</code> — avl352.exe, xfoil699/xfoil.exe, 문서</li>
<li><code>analysis/xfoil/</code> — sd7062.dat, *.pol, polars.json</li>
<li><code>analysis/avl/b1800/</code> (b1200, b2500, b1800_taper065 동일) — plane.avl(전체), wingbody/wingtail/wing/stab.avl, fus_body.dat, vtol.mass, plane.mass, st_*.txt(안정 미계수), ft_*/fs_*(힘·띠 하중), eig_*.eig, results.json, *.in/*.log(AVL 입력·출력 그대로)</li>
<li><code>analysis/scripts/</code> — load_design.js / dump_geom.js (computeDesign → geom.json), run_xfoil.py, avl_model.py, run_avl.py, make_report.py. 다시 돌리기: <code>node dump_geom.js 1800 3.3 2.3 ../avl/b1800/geom.json && python run_avl.py ../avl/b1800 && python make_report.py</code></li>
</ul>
</main></body></html>"""
open(os.path.join(AN, 'aero_report.html'), 'w', encoding='utf-8').write(H)

# ---------- markdown summary ----------
md = f"""# 공력 해석 요약 (AVL 3.52 + XFOIL 6.99)

입력: `airframe_design.html` computeDesign() 스냅샷 (b=1800, 직사각형 날개 λ=1, 시위 {r18['geom']['cr']:.0f} mm, VTOL 3.3 kg / 비행기 2.3 kg, CG = 30 % MAC = {h18['xCG']:.0f} mm). 상세: `aero_report.html`.

## b = 1800 핵심 수치 (손계산 → AVL)
| 항목 | 손계산 | AVL/XFOIL |
|---|---|---|
| 중립점 NP (% MAC) | {h18['NPf']*100:.1f} | **{d18['NP_avl']*100:.1f}** ({r18['np']['plane']['Xnp']:.0f} mm) |
| 정안정 여유 SM | {h18['SM']*100:.1f} % | **{d18['SM_avl']*100:.1f} %** |
| 실속 VTOL 3.3 kg | {h18['Vs_v']:.2f} m/s | **{r18['stall']['vtol']['real']['Vs']:.2f} m/s** (CLmax {r18['stall']['vtol']['real']['CLmax']:.3f}) |
| 실속 비행기 2.3 kg | {h18['Vs_p']:.2f} m/s | **{r18['stall']['plane']['real']['Vs']:.2f} m/s** |
| 첫 실속 위치 | — | 2y/b ≈ {r18['stall']['vtol']['real']['eta_first']:.2f} (중앙부, 붐 안쪽) → 끝실속 아님 |
| dε/dα | {h18['deps']:.3f} | {d18['deps_avl']:.3f} |
| 동체 ΔNP | −{h18['dFus']:.3f} | −{d18['dfus_avl']:.3f} |
| Cmα / CLα (1/rad) | — | {r18['np']['plane']['Cma']:.3f} / {r18['np']['plane']['CLa']:.3f} |
| Cnβ / Clβ (1/rad) | Vv {h18['Vv']:.3f} | {vc['st']['Cnb']:.4f} / {vc['st']['Clb']:.4f} |
| 순항 16.7 m/s 트림 | α {h18['alphaF']:.2f}°, it {h18['itExact']:.2f}° | α {vc['alpha']:.2f}°, δe {vc['de']:+.2f}° (꼬리 0° OK) |
| 순항 L/D (VTOL) | 8 (가정) | {vc['LD']:.1f} (CD0 +0.025 가정), 최대 {best_ld_v[1]:.1f} @ {best_ld_v[0]:.1f} m/s |

## 고유모드 (VTOL 순항 16.7 m/s)
- 단주기 {vc['modes']['short']['re']:.2f}±{vc['modes']['short']['im']:.2f}j (ζ {vc['modes']['short']['zeta']:.2f})
- 장주기 {vc['modes']['phugoid']['re']:.3f}±{vc['modes']['phugoid']['im']:.2f}j (ζ {vc['modes']['phugoid']['zeta']:.3f}, 주기 {vc['modes']['phugoid']['period']:.1f} s)
- 더치롤 {vc['modes']['dutch']['re']:.2f}±{vc['modes']['dutch']['im']:.2f}j (ζ {vc['modes']['dutch']['zeta']:.2f})
- 롤 {vc['modes']['roll']['re']:.1f} (시정수 {1/abs(vc['modes']['roll']['re']):.2f} s)
- 나선 +{vc['modes']['spiral']['re']:.3f} (약한 불안정, 2배 시간 {vc['modes']['spiral']['t_half_or_double']:.0f} s; 저속 {r18['cases']['vtol_slow']['modes']['spiral']['t_half_or_double']:.0f} s)

## 조종면
- 보조익 ±15° → pb/2V {c18['pb2V_15']:.3f} (기준 0.07, 충분 → ±12° 권장)
- 승강타: 실속 트림 필요 {c18['de_stall']['fwd']:+.1f}° (앞 CG) — ±20° 중 여유 큼
- 방향타 25° → 정상 옆미끄럼 {c18['beta_25']:.0f}°, 저속 측풍 ≈ {c18['xwind_vtol_slow']:.1f} m/s

## 날개폭 비교 (NP%MAC 손/AVL, SM 손/AVL, Vs 손/AVL)
""" + '\n'.join(f"- {c}: m {R[c]['inputs']['mVtol']}/{R[c]['inputs']['mPlane']} kg, NP {R[c]['hand']['NPf']*100:.1f}/{D[c]['NP_avl']*100:.1f}, SM {R[c]['hand']['SM']*100:.1f}/{D[c]['SM_avl']*100:.1f} %, Vs {R[c]['hand']['Vs_v']:.2f}/{R[c]['stall']['vtol']['real']['Vs']:.2f} m/s, 순항 L/D {R[c]['cases']['vtol_cruise']['LD']:.1f}" for c in CASES) + f"""

## computeDesign 공식 수정 제안
1. `dFus = 0.526·Wf²L/(S·MAC)` → `{KF_R:.2f}·Wf²L/(S·MAC)` (AVL {min(D[c]['kf_avl'] for c in CASES):.2f}~{max(D[c]['kf_avl'] for c in CASES):.2f}, 붐·멈춘 프롭 여유 포함)
2. `deps = 2aw/(πAR)` → `{KE_R:.2f}·2aw/(πAR)` (∩ 꼬리 높이 효과; AVL 만 보면 ×0.8, η 0.9 유지와 함께 보수적으로 {KE_R:.2f})
3. `CLmax3D = 0.9×2D` → λ=1: ×{0.9*CLm_ratio['b1800']:.2f}, λ=0.65: ×{0.9*CLm_ratio['b1800_taper065']:.2f} (직사각형은 중앙부가 먼저 한계)
4. 전력 계산 `LD:8` 유지 (AVL 1.7Vs 에서 {vc['LD']:.1f}, 보수적). 항속 목적이면 1.3Vs ≈ {1.3*r18['stall']['vtol']['real']['Vs']:.1f} m/s 에서 L/D ≈ {r18['cases']['vtol_slow']['LD']:.0f}
5. 수평꼬리 0° 유지 (AVL 순항 δe {vc['de']:+.1f}°), 첫 비행 CG 30 % MAC 유지 후 로그 보고 33~35 % 까지 이동 가능
6. 비행기 전용 2.3 kg 구성: 같은 CG 위해 배터리 중심 {m18['plane']['xBat']*1000:.0f} mm 필요 (VTOL {m18['vtol']['xBat']*1000:.0f} mm) — 베이 앞 한계 확인

## 한계
AVL은 붐·멈춘 리프트 프롭·랜딩기어를 모델링하지 않음(항력은 CD0 +0.025/+0.012 로 따로 추가, 추정). 실속은 임계단면법(풍동 기준 cl_max). XFOIL cl_max(≈1.59)는 낙관적이라 참고만.

## 파일
- 보고서: `analysis/aero_report.html`
- 도구: `analysis/tools/avl352.exe`, `analysis/tools/xfoil699/xfoil.exe`
- 입력/출력: `analysis/avl/<case>/` (plane.avl, *.mass, st_*.txt, eig_*.eig, results.json), `analysis/xfoil/*.pol`
- 스크립트: `analysis/scripts/` (dump_geom.js → run_avl.py → make_report.py)
"""
open(os.path.join(AN, 'aero_summary.md'), 'w', encoding='utf-8').write(md)
print('rec', KE_R, KF_R)
for c in CASES: print(c, round(D[c]['NP_avl'], 3), round(D[c]['NP_rec'], 3), round(R[c]['hand']['NPf'], 3))
