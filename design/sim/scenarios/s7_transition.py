#!/usr/bin/env python3
"""S7 천이 재시험 (2026-10-09): 갱신 기체 (9.05 kg 맨 다리 / 9.138 kg 다리 덮개 + 엘보·발 다듬기) × 배터리 (만충 25.2 V 감쇠 모델 / 21 V 고정)

순서: QLOITER 로 30 m 호버 60 s (호버 스로틀·학습) → [21 V 경우 여기서 전압 21 V 고정] → AUTO 로 바꿔 수평 천이 (30 m)
      → 22 m/s 순항 다리 (1150 m) → 23 m/s 순항 다리 (1150 m) → 22 m/s 로 직진하며 30 → 110 m 최대 상승 (CONTINUE_AND_CHANGE_ALT)
      → VTOL_LAND (역천이 · QLAND)
쓰는 법: python3 s7_transition.py <bare|fair> <25|21> [태그 PARAM=값 ...]   예) python3 s7_transition.py bare 21 trim85 TRIM_THROTTLE=85
결과: $RUN_DIR/s7_<v>_<V>[_태그]_result.json (임무 순번 바뀐 시각 포함), 로그 $RUN_DIR/s7_<v>_<V>[_태그]/logs
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from simlib import Sim, offset, RUN_DIR, SIM
from pymavlink import mavutil
C = mavutil.mavlink
NEUTRAL = dict(ch1=1500, ch2=1500, ch3=1500, ch4=1500, ch8=1100)
ALT, ALT_CLIMB = 30, 110


def speed(v):
    return (C.MAV_CMD_DO_CHANGE_SPEED, 0, v, -1, 0, 0, 0, 0)


def wp(n, e, alt):
    lat, lon = offset(n, e)
    return (C.MAV_CMD_NAV_WAYPOINT, 0, 0, 0, 0, lat, lon, alt)


def mission():
    # 순번 (0 = 집): 1 VTOL 이륙 · 2 천이 다리 · 3 · 4 순항 22 다리 · 5 · 6 속도 23 · 7 순항 23 다리 · 8 · 9 속도 22 · 10 · 11 최대 상승 · 12 VTOL 착륙
    # 상승: 웨이포인트 사이 고도는 경로 따라 선형 (그러면 상승률이 경로 기울기로 묶임) → CONTINUE_AND_CHANGE_ALT 로 서쪽 직진하며 TECS 최대 상승
    lat0, lon0 = offset(0, 0)
    return [(C.MAV_CMD_NAV_VTOL_TAKEOFF, 0, 0, 0, 0, 0, 0, ALT),
            wp(1000, 0, ALT), wp(1000, 600, ALT), wp(-150, 600, ALT), wp(-150, 0, ALT), speed(23),
            wp(1000, 0, ALT), wp(1000, 600, ALT), speed(22), wp(500, 600, ALT),
            (C.MAV_CMD_NAV_CONTINUE_AND_CHANGE_ALT, 1, 0, 0, 0, 0, 0, ALT_CLIMB),
            (C.MAV_CMD_NAV_VTOL_LAND, 0, 0, 0, 0, lat0, lon0, 0)]


def run(var, volt, tag='', overrides=()):
    name = 's7_%s_%s' % (var, volt) + ('_' + tag if tag else '')
    model = os.path.join(SIM, 'model', 'twinboom_quadplane_%s.json' % var)
    extra = [os.path.join(SIM, 'params', 'twinboom_flightjs_%s.parm' % var)]
    if volt == '21':
        extra.append(os.path.join(SIM, 'params', 's7_batt21.parm'))
    if overrides:   # 파라미터 시험값 (실행 폴더 밖 임시 파일 → Sim 이 실행 폴더로 복사)
        os.makedirs(RUN_DIR, exist_ok=True)
        f = os.path.join(RUN_DIR, name + '_overrides.parm')
        open(f, 'w').write('\n'.join(o.replace('=', ' ') for o in overrides) + '\n')
        extra.append(f)
    s = Sim(name, model=model, extra_defaults=extra)
    res = {'variant': var, 'volt': volt, 'tag': tag, 'overrides': list(overrides), 'seq_t': []}
    last = [-1]

    def track(q):
        mc = q.state.get('MISSION_CURRENT')
        if mc and mc.seq != last[0]:
            last[0] = mc.seq; res['seq_t'].append((round(q.t_boot, 2), mc.seq))
        return q.t_boot > 60 and not q.armed()
    try:
        s.wait_ready()
        s.upload_mission(mission())
        s.set_mode('QLOITER')
        s.rc(**dict(NEUTRAL, ch3=1000)); s.arm()
        s.rc(**dict(NEUTRAL, ch3=1800))
        s.wait(60, cond=lambda q: q.rel_alt() > ALT - 1, every=5)
        s.rc(**NEUTRAL)
        if volt == '21':
            s.set_param('SIM_BATT_CAP_AH', 0)          # 용량 0 = 전압 고정 (SITL 문서), 처짐 없음
            s.set_param('SIM_BATT_VOLTAGE', 21.0)
        s.wait(60, every=10)
        res['t_hover_end'] = s.t_boot
        res['THST_HOVER_learned'] = s.get_param('Q_M_THST_HOVER')
        s.cmd(C.MAV_CMD_DO_SET_MISSION_CURRENT, 2)
        s.wait(1)
        s.set_mode('AUTO')
        res['t_auto'] = s.t_boot
        s.wait(1500, cond=track, every=15)
        res.update({'final_mode': s.mode(), 'dist_home_end_m': s.dist_home(), 'texts': s.texts})
    finally:
        s.close()
        res['log'] = s.latest_log()
        json.dump(res, open(os.path.join(RUN_DIR, name + '_result.json'), 'w'), indent=1, ensure_ascii=False)
        print({k: v for k, v in res.items() if k not in ('texts', 'seq_t')})


if __name__ == '__main__':
    run(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else '', sys.argv[4:])
