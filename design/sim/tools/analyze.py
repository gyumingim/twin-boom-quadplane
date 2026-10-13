#!/usr/bin/env python3
"""design/sim/tools/analyze.py — SITL DataFlash 로그 → 지표 JSON + 그림 PNG (WSL 에서 실행, pymavlink·matplotlib)

쓰는 법: python3 analyze.py <RUN_DIR> <OUT_DIR>
  RUN_DIR 의 시나리오 폴더(s1_hover, s2_mission, s3a_..., ...) 마다 logs/*.BIN 마지막 파일을 읽음
  OUT_DIR/results.json, OUT_DIR/plots/<시나리오>.png
"""
import os, sys, json, glob, math
from pymavlink import DFReader
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from matplotlib import font_manager
for _f in ('/mnt/c/Windows/Fonts/malgun.ttf', '/usr/share/fonts/truetype/nanum/NanumGothic.ttf'):
    if os.path.exists(_f):   # 한글 글꼴 (WSL 에서는 Windows 맑은 고딕)
        font_manager.fontManager.addfont(_f)
        plt.rcParams['font.family'] = font_manager.FontProperties(fname=_f).get_name()
        break
plt.rcParams['axes.unicode_minus'] = False
BLUE, ORANGE, AQUA, YELLOW = '#2a78d6', '#eb6834', '#1baf7a', '#eda100'
INK, INK2, GRID, SURF = '#0b0b0b', '#52514e', '#e4e3df', '#fcfcfb'
plt.rcParams.update({'font.size': 9, 'axes.edgecolor': INK2, 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2,
                     'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.6, 'axes.spines.top': False, 'axes.spines.right': False,
                     'figure.facecolor': SURF, 'axes.facecolor': SURF, 'lines.linewidth': 1.6})

TYPES = ['QTUN', 'CTUN', 'ARSP', 'BAT', 'MODE', 'MSG', 'POS', 'RCOU', 'ATT', 'GPS', 'TECS']


def read(path):
    r = DFReader.DFReader_binary(path, zero_time_base=True)
    d = {t: [] for t in TYPES}
    t0 = None
    while True:
        m = r.recv_match(type=TYPES)
        if m is None: break
        t = m.get_type()
        row = m.to_dict(); row['t'] = getattr(m, 'TimeUS', 0) / 1e6
        d[t].append(row)
    return d


def col(rows, k):
    return [r['t'] for r in rows], [r.get(k) for r in rows]


def between(rows, t1, t2):
    return [r for r in rows if t1 <= r['t'] <= t2]


def mean(v):
    v = [x for x in v if x is not None and x == x]
    return sum(v) / len(v) if v else float('nan')


def msg_time(d, text, after=0):
    for r in d['MSG']:
        if r['t'] >= after and text in r['Message']:
            return r['t']
    return None


def modes(d):
    out = []
    for r in d['MODE']:
        out.append((round(r['t'], 1), r.get('Mode'), r.get('ModeNum'), r.get('Rsn')))
    return out


def mode_name(num):
    names = {0: 'MANUAL', 2: 'STABILIZE', 5: 'FBWA', 10: 'AUTO', 11: 'RTL', 12: 'LOITER', 15: 'GUIDED', 17: 'QSTABILIZE', 18: 'QHOVER',
             19: 'QLOITER', 20: 'QLAND', 21: 'QRTL', 22: 'QAUTOTUNE', 25: 'LOITERALTQLAND'}
    return names.get(num, str(num))


def plot(name, d, title, marks=()):
    fig, ax = plt.subplots(4, 1, figsize=(9, 8), sharex=True)
    t, a = col(d['POS'], 'RelHomeAlt'); ax[0].plot(t, a, color=BLUE); ax[0].set_ylabel('고도 m (집 기준)')
    t, v = col(d['ARSP'], 'Airspeed'); ax[1].plot(t, v, color=BLUE); ax[1].set_ylabel('대기속도 m/s')
    for y, lab in ((15.4, '실속 15.4'), (18, 'Q_ASSIST 18'), (21, 'AIRSPEED_MIN 21')):
        ax[1].axhline(y, color=INK2, lw=0.8, ls=':'); ax[1].text(t[-1] if t else 0, y + 0.3, lab, color=INK2, fontsize=7, ha='right')
    t, th = col(d['CTUN'], 'ThO'); ax[2].plot(t, th, color=BLUE, label='푸셔 CTUN.ThO %')
    if d['RCOU']:
        tt = [r['t'] for r in d['RCOU']]
        lift = [(sum(r.get('C%d' % i, 1000) for i in (5, 6, 7, 8)) / 4 - 1000) / 10 for r in d['RCOU']]
        ax[2].plot(tt, lift, color=ORANGE, label='리프트 평균 출력 % (RCOU 5~8)')
    ax[2].set_ylabel('출력 %'); ax[2].legend(loc='upper right', fontsize=7, frameon=False)
    t, cur = col(d['BAT'], 'Curr'); ax[3].plot(t, cur, color=BLUE); ax[3].set_ylabel('배터리 전류 A'); ax[3].set_xlabel('시간 s (SITL)')
    for r in d['MODE']:
        for a_ in ax: a_.axvline(r['t'], color=INK2, lw=0.6, alpha=0.5)
        ax[0].text(r['t'], ax[0].get_ylim()[1], ' ' + mode_name(r.get('ModeNum')), rotation=90, va='top', fontsize=7, color=INK2)
    for tm, lab in marks:
        if tm is None: continue
        for a_ in ax: a_.axvline(tm, color=YELLOW, lw=0.8)
        ax[3].text(tm, ax[3].get_ylim()[1], ' ' + lab, rotation=90, va='top', fontsize=7, color=INK)
    fig.suptitle(title, color=INK, fontsize=11, x=0.01, ha='left')
    fig.tight_layout()
    return fig


def analyze_s1(d):
    r = {}
    q = d['QTUN']
    r['THST_HOVER_final'] = q[-1].get('ThH') if q else None
    hov = [x for x in q if x.get('Alt', 0) > 20 and abs(x.get('CRt', 0)) < 0.2]
    if hov:
        t1, t2 = hov[len(hov) // 2]['t'], hov[-1]['t']
        r['hover_window_s'] = [round(t1, 1), round(t2, 1)]
        r['hover_ThO_mean'] = mean([x.get('ThO') for x in between(q, t1, t2)])
        r['hover_curr_A'] = mean([x.get('Curr') for x in between(d['BAT'], t1, t2)])
        r['hover_volt_V'] = mean([x.get('Volt') for x in between(d['BAT'], t1, t2)])
        rc = between(d['RCOU'], t1, t2)
        r['hover_lift_pwm_mean'] = mean([sum(x['C%d' % i] for i in (5, 6, 7, 8)) / 4 for x in rc])
    r['ThH_track'] = [(round(x['t'], 0), round(x.get('ThH'), 3)) for x in q[::max(1, len(q) // 20)]]
    return r


def landing(d, r):
    th = [x for x in d['MSG'] if 'Land final' in x['Message']]
    if th:
        t1 = th[-1]['t']
        q = [x for x in d['QTUN'] if x['t'] > t1 and x.get('Alt', 99) > 0.3]
        r['final_descent_CRt_mean'] = mean([x.get('CRt') for x in q[len(q) // 3:]])
    return r


def analyze_mission(d):
    r = {}
    ts = msg_time(d, 'Transition started'); ta = msg_time(d, 'Transition airspeed reached'); td = msg_time(d, 'Transition done')
    r['transition'] = {'start_t': ts, 'airspeed_reached_t': ta, 'done_t': td}
    if ts and td:
        seg = between(d['POS'], ts, td)
        alts = [x['RelHomeAlt'] for x in seg]
        r['transition'].update({'t_to_airspeed_s': (ta - ts) if ta else None, 't_total_s': td - ts,
                                'alt_start': alts[0], 'alt_min': min(alts), 'alt_end': alts[-1], 'alt_loss_max_m': alts[0] - min(alts),
                                'pusher_ThO_mean': mean([x.get('ThO') for x in between(d['CTUN'], ts, td)]),
                                'curr_peak_A': max([x.get('Curr', 0) for x in between(d['BAT'], ts, td)] or [0])})
        g = between(d['GPS'], ts, td)
        if len(g) > 1:
            la0, lo0, la1, lo1 = g[0]['Lat'], g[0]['Lng'], g[-1]['Lat'], g[-1]['Lng']
            r['transition']['ground_dist_m'] = math.hypot((la1 - la0) * 111320, (lo1 - lo0) * 111320 * math.cos(math.radians(la0)))
    # 순항: 고도 ±3 m, 천이 끝 30 s 뒤 ~ VTOL 접근 전
    tv = msg_time(d, 'VTOL approach') or msg_time(d, 'VTOL airbrake')
    if td:
        t2 = tv if tv else d['CTUN'][-1]['t']
        cr = [x for x in between(d['CTUN'], td + 30, t2 - 5)]
        r['cruise'] = {'window': [round(td + 30, 1), round(t2 - 5, 1)],
                       'airspeed_mean': mean([x.get('Airspeed') for x in between(d['ARSP'], td + 30, t2 - 5)]),
                       'ThO_mean': mean([x.get('ThO') for x in cr]),
                       'curr_A': mean([x.get('Curr') for x in between(d['BAT'], td + 30, t2 - 5)]),
                       'volt_V': mean([x.get('Volt') for x in between(d['BAT'], td + 30, t2 - 5)]),
                       'pitch_deg': mean([x.get('Pitch') for x in cr])}
    ta2 = msg_time(d, 'VTOL airbrake'); tp2 = msg_time(d, 'VTOL position2')
    if ta2 and tp2:
        g = between(d['GPS'], ta2, tp2)
        seg = between(d['POS'], ta2, tp2)
        r['back_transition'] = {'t_s': tp2 - ta2, 'alt_change_m': seg[-1]['RelHomeAlt'] - seg[0]['RelHomeAlt'] if seg else None,
                                'alt_max_gain_m': max(x['RelHomeAlt'] for x in seg) - seg[0]['RelHomeAlt'] if seg else None}
        if len(g) > 1:
            r['back_transition']['ground_dist_m'] = math.hypot((g[-1]['Lat'] - g[0]['Lat']) * 111320,
                                                              (g[-1]['Lng'] - g[0]['Lng']) * 111320 * math.cos(math.radians(g[0]['Lat'])))
    ov = [x['Message'] for x in d['MSG'] if 'Overshoot' in x['Message']]
    r['vtol_overshoot_msgs'] = ov
    landing(d, r)
    b = d['BAT']
    if b:
        r['mAh_used_total'] = b[-1].get('CurrTot'); r['flight_s'] = b[-1]['t'] - b[0]['t']
    return r


def analyze_generic(d, res):
    r = {'modes': [(m[0], mode_name(m[2]), m[3]) for m in modes(d)]}
    landing(d, r)
    q = d['QTUN']
    tp = res.get('pullup_t') or res.get('trigger_t') or 0
    a = [x for x in q if x.get('Ast') and x['t'] > tp]   # 천이 중 Ast 는 빼고, 조작 뒤만
    r['assist_active_samples'] = len(a)
    if a: r['assist_first_t'] = a[0]['t']
    if d['ARSP']:
        r['airspeed_min_flying'] = min([x['Airspeed'] for x in d['ARSP'] if x['t'] > 60 and
                                        any(abs(p['t'] - x['t']) < 0.5 and p['RelHomeAlt'] > 40 for p in d['POS'][::5])] or [float('nan')])
    return r


def analyze_s6(d, res):
    r = {}
    def win(a, b):
        rc = between(d['RCOU'], a, b)
        lift = [sum(x['C%d' % i] for i in (5, 6, 7, 8)) / 4 for x in rc]
        mx = [max(x['C%d' % i] for i in (5, 6, 7, 8)) for x in rc]
        return {'ThO': mean([x.get('ThO') for x in between(d['QTUN'], a, b)]), 'lift_pwm_mean': mean(lift), 'lift_pwm_max': max(mx) if mx else None,
                'volt': mean([x.get('Volt') for x in between(d['BAT'], a, b)]), 'curr': mean([x.get('Curr') for x in between(d['BAT'], a, b)]),
                'roll_abs_max': max([abs(x.get('Roll', 0)) for x in between(d['ATT'], a, b)] or [0]),
                'pitch_abs_max': max([abs(x.get('Pitch', 0)) for x in between(d['ATT'], a, b)] or [0]),
                'climb_max': max([x.get('CRt', 0) for x in between(d['QTUN'], a, b)] or [0])}
    tf, tl, tc, tw, twe = (res.get(k) for k in ('t_full', 't_low', 't_climb_end', 't_wind', 't_wind_end'))
    if tf and tl:
        r['hover_full_25V'] = win(tf - 20, tf)
        r['hover_low_21V'] = win(tl - 20, tl)
    if tl and tc:
        r['climb_full_stick_21V'] = win(tl + 2, tc)
    if tw and twe:
        r['hover_wind_8ms'] = win(tw + 10, twe)
    r['pwm_max_possible'] = 1000 + 0.95 * 1000
    return r


def main(run, outd):
    os.makedirs(os.path.join(outd, 'plots'), exist_ok=True)
    allr = {}
    for sd in sorted(glob.glob(os.path.join(run, 's*'))):
        if not os.path.isdir(sd): continue
        name = os.path.basename(sd)
        if name.startswith('s7'): continue   # S7 은 analyze_s7.py 가 따로 봄
        bins = sorted(glob.glob(os.path.join(sd, 'logs', '*.BIN')))
        if not bins: continue
        print('==', name, bins[-1], flush=True)
        d = read(bins[-1])
        resf = os.path.join(run, name + '_result.json')
        res = json.load(open(resf)) if os.path.exists(resf) else {}
        if name.startswith('s1'):
            r = analyze_s1(d); landing(d, r)
            fig = plot(name, d, 'S1 호버 + Q_M_THST_HOVER 학습 (QLOITER 26 m)')
        elif name.startswith('s2'):
            r = analyze_mission(d)
            T = r['transition']
            fig = plot(name, d, 'S2 AUTO: VTOL 이륙 → 천이 → 순항 → 역천이 → VTOL 착륙',
                       [(T.get('start_t'), '천이 시작'), (T.get('airspeed_reached_t'), 'MIN 도달'), (T.get('done_t'), '천이 끝')])
        elif name.startswith('s6'):
            r = analyze_s6(d, res)
            fig = plot(name, d, 'S6 여유: 배터리 끝 21 V 호버·최대 상승, 바람 8 m/s 호버', [(res.get('t_full'), '21 V 로'), (res.get('t_low'), '최대 상승'), (res.get('t_wind'), '바람 8 m/s')])
        else:
            r = analyze_generic(d, res)
            mk = [(res.get('trigger_t'), '발동'), (res.get('pullup_t'), '기수 들기')]
            fig = plot(name, d, name, mk)
        r['scenario_result'] = {k: v for k, v in res.items() if k not in ('texts',)}
        r['messages'] = [(round(x['t'], 1), x['Message']) for x in d['MSG'] if not x['Message'].startswith(('GPS', 'EKF', 'Baro', 'Airspeed 1 cal', 'ArduPilot', 'AHRS', 'Field', 'PreArm', 'Frame', 'RCOut', 'IMU', 'u-blox', 'Param', 'ArduPlane', 'Board', 'Mission: ', 'fmuv', 'ChibiOS', 'Plane', 'SITL'))][:80]
        fig.savefig(os.path.join(outd, 'plots', name + '.png'), dpi=110)
        plt.close(fig)
        allr[name] = r
    json.dump(allr, open(os.path.join(outd, 'results.json'), 'w'), indent=1, ensure_ascii=False, default=str)
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk not in ('messages', 'ThH_track', 'modes')} for k, v in allr.items()}, indent=1, ensure_ascii=False, default=str))


if __name__ == '__main__':
    main(os.path.expanduser(sys.argv[1]), sys.argv[2])
