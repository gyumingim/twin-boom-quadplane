#!/usr/bin/env python3
"""design/sim/tools/analyze_s7.py — S7 천이 재시험 로그 → results/s7_results.json + plots/s7_*.png (WSL, pymavlink·matplotlib)

쓰는 법: python3 analyze_s7.py <RUN_DIR> <OUT_DIR>
기준 (design/research/pusher2/PUSHER_TRANSITION.md 4-4, 제안 단계):
  T1  21 V 에서 0 → AIRSPEED_MIN(21) ≤ 12 s (거리 ≤ 200 m)
  T2  21 V, AIRSPEED_MIN 에서 남는 가속 (T − D)/m ≥ 0.6 m/s²
  T3  21 V 순항 상승률 ≥ 1.5 m/s
"""
import os, sys, json, math, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze import read, between, mean, msg_time, landing, plt, BLUE, ORANGE, AQUA, YELLOW, INK, INK2

HERE = os.path.dirname(os.path.abspath(__file__))
SIM = os.path.dirname(HERE)
G0, RHO = 9.80665, 1.225
AIRSPEED_MIN = 21.0


def seq_windows(res):
    """임무 순번 → (시작 t, 끝 t)"""
    st = res.get('seq_t', [])
    w = {}
    for i, (t, s) in enumerate(st):
        t2 = st[i + 1][0] if i + 1 < len(st) else None
        w.setdefault(s, (t, t2))
    return w


def load_model(var):
    txt = open(os.path.join(SIM, 'model', 'twinboom_quadplane_%s.json' % var), encoding='utf8').read()
    return json.loads('\n'.join(l for l in txt.splitlines() if not l.lstrip().startswith('#')))


def model_accel(var, volt_v, V, cl_cap=None):
    """SITL 모델 식 그대로 (수평, 전 스로틀 푸셔) 남는 가속 m/s². 날개 CL 은 무게 전부 (cl_cap 이 있으면 그 값으로 자름 — 나머지는 리프트 모터가 받침)"""
    M = load_model(var)
    m = M['mass'] * 1.5
    S, b = M['s'], M['b']
    AR = b * b / S
    q = 0.5 * RHO * V * V
    CL = m * G0 / (q * S)
    if cl_cap: CL = min(CL, cl_cap)
    D = q * S * (M['c_drag_p'] + CL * CL / (math.pi * M['oswald'] * AR))
    vs = volt_v / M['thrust_vref']
    T = M['thrust_max_N'] * (vs * vs - vs * V / M['thrust_v0'])
    return {'T_N': T, 'D_N': D, 'mass_kg': m, 'accel': (T - D) / m, 'climb_equiv_ms': (T - D) * V / (m * G0)}


def model_time(var, volt_v, v_end=AIRSPEED_MIN):
    """수평, 푸셔만, 0 → v_end 적분 (SITL 모델 식, CL ≤ 1.25, 리프트 로터 항력·기수 숙임 없음) — T1 의 '오프라인' 값"""
    t, v, x, dt = 0.0, 0.0, 0.0, 0.01
    while v < v_end and t < 120:
        v += model_accel(var, volt_v, max(v, 0.5), cl_cap=1.25)['accel'] * dt; x += v * dt; t += dt
    return {'t_s': t, 'dist_m': x}


def analyze(name, d, res):
    r = {'variant': res.get('variant'), 'volt_case': res.get('volt'), 'tag': res.get('tag', ''), 'overrides': res.get('overrides', [])}
    th = res.get('t_hover_end')
    if th:
        q = between(d['QTUN'], th - 30, th)
        rc = between(d['RCOU'], th - 30, th)
        r['hover'] = {'ThO': mean([x.get('ThO') for x in q]), 'ThH': q[-1].get('ThH') if q else None,
                      'lift_pwm_mean': mean([sum(x['C%d' % i] for i in (5, 6, 7, 8)) / 4 for x in rc]),
                      'lift_pwm_max': max([max(x['C%d' % i] for i in (5, 6, 7, 8)) for x in rc] or [0]),
                      'curr_A': mean([x.get('Curr') for x in between(d['BAT'], th - 30, th)]),
                      'volt_V': mean([x.get('Volt') for x in between(d['BAT'], th - 30, th)]),
                      'THST_HOVER_learned_param': res.get('THST_HOVER_learned')}
    ts = msg_time(d, 'Transition started'); ta = msg_time(d, 'Transition airspeed reached'); td = msg_time(d, 'Transition done')
    tf = msg_time(d, 'Transition failed')
    T = {'start_t': ts, 'airspeed_reached_t': ta, 'done_t': td, 'failed_t': tf}
    if ts and ta:
        seg = between(d['POS'], ts, td or ta)
        alts = [x['RelHomeAlt'] for x in seg]
        g = between(d['GPS'], ts, ta)
        dist = math.hypot((g[-1]['Lat'] - g[0]['Lat']) * 111320, (g[-1]['Lng'] - g[0]['Lng']) * 111320 * math.cos(math.radians(g[0]['Lat']))) if len(g) > 1 else None
        ar = [x for x in between(d['ARSP'], ta - 2.0, ta + 0.3)]
        acc = None
        if len(ar) > 3:   # 최소제곱 기울기 = AIRSPEED_MIN 직전 2 s 의 가속
            tt = [x['t'] for x in ar]; vv = [x['Airspeed'] for x in ar]
            tm, vm = mean(tt), mean(vv)
            acc = sum((a - tm) * (b - vm) for a, b in zip(tt, vv)) / sum((a - tm) ** 2 for a in tt)
        rcl = between(d['RCOU'], ts, ta)
        T.update({'t_to_airspeed_min_s': ta - ts, 't_total_s': (td - ts) if td else None, 'ground_dist_to_min_m': dist,
                  'alt_start': alts[0], 'alt_min': min(alts), 'alt_max': max(alts), 'alt_loss_max_m': alts[0] - min(alts),
                  'alt_gain_max_m': max(alts) - alts[0],
                  'pusher_ThO_mean': mean([x.get('ThO') for x in between(d['CTUN'], ts, ta)]),
                  'lift_pwm_mean': mean([sum(x['C%d' % i] for i in (5, 6, 7, 8)) / 4 for x in rcl]),
                  'pitch_mean_deg': mean([x.get('Pitch') for x in between(d['ATT'], ts, ta)]),
                  'accel_at_min_ms2': acc,
                  'volt_mean_V': mean([x.get('Volt') for x in between(d['BAT'], ts, ta)]),
                  'curr_peak_A': max([x.get('Curr', 0) for x in between(d['BAT'], ts, td or ta)] or [0])})
    r['transition'] = T
    W = seq_windows(res)

    def cruise(seq, skip=20, tail=3):
        if seq not in W or W[seq][1] is None: return None
        a, b = W[seq][0] + skip, W[seq][1] - tail
        c = between(d['CTUN'], a, b)
        return {'window': [round(a, 1), round(b, 1)], 'airspeed': mean([x.get('Airspeed') for x in between(d['ARSP'], a, b)]),
                'ThO': mean([x.get('ThO') for x in c]), 'ThO_max': max([x.get('ThO', 0) for x in c] or [0]),
                'curr_A': mean([x.get('Curr') for x in between(d['BAT'], a, b)]), 'volt_V': mean([x.get('Volt') for x in between(d['BAT'], a, b)]),
                'pitch_deg': mean([x.get('Pitch') for x in between(d['ATT'], a, b)])}
    r['cruise22'] = cruise(4)
    r['cruise23'] = cruise(7)
    if 11 in W and W[11][1]:   # 순번 11 = CONTINUE_AND_CHANGE_ALT 최대 상승
        seg = between(d['POS'], W[11][0], W[11][1])
        tpk = max(seg, key=lambda x: x['RelHomeAlt'])['t'] if seg else 0   # 최고 고도까지만 (울타리 RTL 등으로 내려가는 부분 뺌)
        p = [x for x in seg if 40 <= x['RelHomeAlt'] <= 100 and x['t'] <= tpk]
        if len(p) > 5:
            a, b = p[0]['t'], p[-1]['t']
            ar = between(d['ARSP'], a, b)
            v1 = mean([x['Airspeed'] for x in ar[:10]]); v2 = mean([x['Airspeed'] for x in ar[-10:]])
            climb = (p[-1]['RelHomeAlt'] - p[0]['RelHomeAlt']) / (b - a)
            q_ast = [x for x in between(d['QTUN'], a, b) if x.get('Ast')]
            r['climb'] = {'window': [round(a, 1), round(b, 1)], 'climb_ms': climb, 'vtol_assist_samples': len(q_ast),
                          'energy_climb_ms': climb + mean([x['Airspeed'] for x in ar]) * (v2 - v1) / (b - a) / G0,
                          'airspeed': mean([x['Airspeed'] for x in ar]), 'ThO': mean([x.get('ThO') for x in between(d['CTUN'], a, b)]),
                          'curr_A': mean([x.get('Curr') for x in between(d['BAT'], a, b)]), 'volt_V': mean([x.get('Volt') for x in between(d['BAT'], a, b)])}
    ta2 = msg_time(d, 'VTOL airbrake'); tp2 = msg_time(d, 'VTOL position2')
    if ta2 and tp2:
        g = between(d['GPS'], ta2, tp2); seg = between(d['POS'], ta2, tp2)
        r['back_transition'] = {'t_s': tp2 - ta2, 'alt_change_m': seg[-1]['RelHomeAlt'] - seg[0]['RelHomeAlt'],
                                'alt_max_gain_m': max(x['RelHomeAlt'] for x in seg) - seg[0]['RelHomeAlt'],
                                'ground_dist_m': math.hypot((g[-1]['Lat'] - g[0]['Lat']) * 111320,
                                                            (g[-1]['Lng'] - g[0]['Lng']) * 111320 * math.cos(math.radians(g[0]['Lat']))) if len(g) > 1 else None}
    landing(d, r)
    ta3 = msg_time(d, 'VTOL airbrake') or msg_time(d, 'VTOL approach') or 1e9
    qd = d['QTUN']; qdt = sorted(b['t'] - a['t'] for a, b in zip(qd, qd[1:]))[len(qd) // 2] if len(qd) > 2 else 0   # 중앙값 간격 (QTUN 은 VTOL 동작 때만 기록)
    r['assist_after_transition_s'] = round(len([x for x in qd if td and td + 1 < x['t'] < ta3 and x.get('Ast')]) * qdt, 1) if td else None
    r['retransitions'] = max(0, len([x for x in d['MSG'] if 'Transition started' in x['Message']]) - 1)
    r['hit_ground'] = [x['Message'] for x in d['MSG'] if 'Hit ground' in x['Message']]
    r['curr_peak_flight_A'] = max([x.get('Curr', 0) for x in d['BAT']] or [0])
    r['dist_home_end_m'] = res.get('dist_home_end_m')
    r['mAh_used'] = d['BAT'][-1].get('CurrTot') if d['BAT'] else None
    volt = 21.0 if res.get('volt') == '21' else T.get('volt_mean_V') or 24.5
    r['model_offline'] = {'volt_used_V': volt, 'at_airspeed_min': model_accel(res['variant'], volt, AIRSPEED_MIN),
                          'level_pusher_only_0_to_min': model_time(res['variant'], volt)}
    return r


def plot_case(name, d, res, r):
    fig, ax = plt.subplots(4, 1, figsize=(9, 8), sharex=True)
    t0 = (r['transition'].get('start_t') or 0) - 20
    keep = lambda rows: [x for x in rows if x['t'] >= t0]
    P = keep(d['POS']); ax[0].plot([x['t'] - t0 for x in P], [x['RelHomeAlt'] for x in P], color=BLUE); ax[0].set_ylabel('고도 m')
    A = keep(d['ARSP']); ax[1].plot([x['t'] - t0 for x in A], [x['Airspeed'] for x in A], color=BLUE); ax[1].set_ylabel('대기속도 m/s')
    for y, lab in ((21, 'AIRSPEED_MIN 21'), (22, '22'), (23, '23')):
        ax[1].axhline(y, color=INK2, lw=0.7, ls=':')
    ax[1].text(1, 21.3, 'AIRSPEED_MIN 21', fontsize=7, color=INK2)
    C = keep(d['CTUN']); ax[2].plot([x['t'] - t0 for x in C], [x.get('ThO') for x in C], color=BLUE, label='푸셔 ThO %')
    R = keep(d['RCOU']); ax[2].plot([x['t'] - t0 for x in R], [(sum(x['C%d' % i] for i in (5, 6, 7, 8)) / 4 - 1000) / 10 for x in R], color=ORANGE, label='리프트 평균 %')
    ax[2].legend(loc='upper right', fontsize=7, frameon=False); ax[2].set_ylabel('출력 %')
    B = keep(d['BAT']); ax[3].plot([x['t'] - t0 for x in B], [x.get('Curr') for x in B], color=BLUE); ax[3].set_ylabel('전류 A')
    a3 = ax[3].twinx(); a3.plot([x['t'] - t0 for x in B], [x.get('Volt') for x in B], color=AQUA, lw=1); a3.set_ylabel('전압 V', color=AQUA)
    ax[3].set_xlabel('천이 시작 20 s 전부터 시간 s')
    T = r['transition']
    for tm, lab in ((T.get('start_t'), '천이 시작'), (T.get('airspeed_reached_t'), 'MIN 도달')):
        if tm:
            for a_ in ax: a_.axvline(tm - t0, color=YELLOW, lw=0.9)
            ax[0].text(tm - t0, ax[0].get_ylim()[1], ' ' + lab, rotation=90, va='top', fontsize=7, color=INK)
    lab = {'bare': '맨 다리 9.05 kg', 'fair': '다리 덮개+다듬기 9.138 kg', 'r38': 'rev3.8 9.25 kg (덮개·GV293 꼬리·폰)', 'r37a': 'rev3.7a 9.2 kg (같은 방법 기준)'}.get(res['variant'], res['variant']) + (' · 배터리 21 V 고정' if res['volt'] == '21' else ' · 만충 25.2 V 시작 (감쇠 모델)')
    if res.get('overrides'): lab += ' · ' + ', '.join(res['overrides'])
    fig.suptitle('S7 %s — 천이 %s' % (lab, ('%.1f s' % T['t_to_airspeed_min_s']) if T.get('t_to_airspeed_min_s') else '실패 (Q_TRANS_FAIL)'), color=INK, fontsize=11, x=0.01, ha='left')
    fig.tight_layout()
    return fig


def plot_compare(cases):
    fig, ax = plt.subplots(1, 1, figsize=(8, 4.2))
    col = {'s7_bare_25': BLUE, 's7_bare_21': ORANGE, 's7_fair_25': AQUA, 's7_fair_21': YELLOW, 's7_r38_25': '#7a52c7', 's7_r38_21': '#c2417a', 's7_r37a_25': '#5b8c2a', 's7_r37a_21': '#8a6d3b'}
    lab = {'s7_bare_25': '맨 다리 · 만충', 's7_bare_21': '맨 다리 · 21 V', 's7_fair_25': '덮개 · 만충', 's7_fair_21': '덮개 · 21 V', 's7_r38_25': 'rev3.8 · 만충', 's7_r38_21': 'rev3.8 · 21 V', 's7_r37a_25': 'rev3.7a · 만충', 's7_r37a_21': 'rev3.7a · 21 V'}
    extra_cols = iter(['#7a52c7', '#c2417a', '#5b8c2a', '#8a6d3b', '#3b6e8a', '#999999'])
    for name, (d, r) in cases.items():
        if name not in col: col[name] = next(extra_cols, INK)
        if name not in lab: lab[name] = name.replace('s7_', '').replace('_', ' ')
        ts = r['transition'].get('start_t')
        if not ts: continue
        A = [x for x in d['ARSP'] if ts <= x['t'] <= ts + 36]
        ax.plot([x['t'] - ts for x in A], [x['Airspeed'] for x in A], color=col.get(name, INK), label='%s (%s)' % (lab.get(name, name), ('%.1f s' % r['transition']['t_to_airspeed_min_s']) if r['transition'].get('t_to_airspeed_min_s') else '실패'), lw=1.6 if name.count('_') == 2 else 1.0)
    ax.axhline(21, color=INK2, lw=0.8, ls=':'); ax.axvline(12, color=INK2, lw=0.8, ls='--'); ax.axvline(35, color=ORANGE, lw=0.8, ls='--'); ax.text(34.8, 25.5, 'Q_TRANS_FAIL 35', fontsize=8, color=ORANGE, ha='right')
    ax.text(12.2, 2, 'T1 12 s', fontsize=8, color=INK2); ax.text(0.3, 21.3, 'AIRSPEED_MIN 21', fontsize=8, color=INK2)
    ax.set_xlabel('천이 시작부터 s'); ax.set_ylabel('대기속도 m/s'); ax.legend(fontsize=8, frameon=False, loc='lower right')
    fig.suptitle('S7 천이 대기속도 비교 (SITL, 추정 모델)', color=INK, fontsize=11, x=0.01, ha='left')
    fig.tight_layout()
    return fig


def main(run, outd):
    os.makedirs(os.path.join(outd, 'plots'), exist_ok=True)
    allr, cases = {}, {}
    for sd in sorted(glob.glob(os.path.join(run, 's7_*'))):
        if not os.path.isdir(sd): continue
        name = os.path.basename(sd)
        bins = sorted(glob.glob(os.path.join(sd, 'logs', '*.BIN')))
        resf = os.path.join(run, name + '_result.json')
        if not bins or not os.path.exists(resf): continue
        print('==', name, bins[-1], flush=True)
        d = read(bins[-1]); res = json.load(open(resf))
        r = analyze(name, d, res)
        r['messages'] = [(round(x['t'], 1), x['Message']) for x in d['MSG'] if any(k in x['Message'] for k in ('Transition', 'VTOL', 'Land', 'failed', 'Hit ground', 'airspeed', 'Battery', 'Fence'))][:40]
        fig = plot_case(name, d, res, r); fig.savefig(os.path.join(outd, 'plots', name + '.png'), dpi=110); plt.close(fig)
        allr[name] = r; cases[name] = (d, r)
    if cases:
        fig = plot_compare(cases); fig.savefig(os.path.join(outd, 'plots', 's7_compare.png'), dpi=110); plt.close(fig)
    json.dump(allr, open(os.path.join(outd, 's7_results.json'), 'w'), indent=1, ensure_ascii=False, default=str)
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != 'messages'} for k, v in allr.items()}, indent=1, ensure_ascii=False, default=str))


if __name__ == '__main__':
    main(os.path.expanduser(sys.argv[1]), sys.argv[2])
