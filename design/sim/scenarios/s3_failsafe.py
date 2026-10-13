#!/usr/bin/env python3
"""S3~S5 안전장치·실속 근처 시나리오
  s3a  배터리 LOW (flight.js BATT_FS_LOW_ACT 6 = Loiter to QLand) — 고정익 순항 중 집에서 약 700 m 에서 발동
  s3b  배터리 LOW, BATT_FS_LOW_ACT 1 (RTL → Q_RTL_MODE 1 로 집 위 QRTL) 비교
  s4   RC 끊김 (QLOITER 호버, 집에서 약 60 m) — Q_OPTIONS 비트 5 → QRTL 기대
  s5a  실속 근처 FBWA: 스로틀 0 + 기수 들기 → Q_ASSIST_SPEED 18 도움 확인
  s5b  같은 조작, Q_ASSIST_SPEED 0 (도움 끔) 비교
쓰는 법: python3 s3_failsafe.py s3a|s3b|s4|s5a|s5b|all
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from simlib import Sim, offset, RUN_DIR
from pymavlink import mavutil
C = mavutil.mavlink
NEUTRAL = dict(ch1=1500, ch2=1500, ch3=1500, ch4=1500, ch8=1100)


def loop_mission(alt=60, n=700, takeoff=30):
    it = [(C.MAV_CMD_NAV_VTOL_TAKEOFF, 0, 0, 0, 0, 0, 0, takeoff)]
    pts = ((n, 0), (n, n), (0, n), (0, 0))
    for a, b in pts:
        lat, lon = offset(a, b)
        it.append((C.MAV_CMD_NAV_WAYPOINT, 0, 0, 0, 0, lat, lon, alt))
    it.append((C.MAV_CMD_DO_JUMP, 2, 20, 0, 0, 0, 0, 0))
    return it


def start_auto(s, mission):
    s.wait_ready()
    s.upload_mission(mission)
    s.set_mode('AUTO')
    s.rc(**dict(NEUTRAL, ch3=1000))
    s.arm()
    s.rc(**NEUTRAL)


def finish(s, name, res):
    s.close()
    res['log'] = s.latest_log()
    res['texts'] = s.texts
    out = os.path.join(RUN_DIR, name + '_result.json')
    json.dump(res, open(out, 'w'), indent=1, ensure_ascii=False)
    print(json.dumps({k: v for k, v in res.items() if k != 'texts'}, ensure_ascii=False))


def s3(name, act):
    s = Sim(name)
    res = {'BATT_FS_LOW_ACT': act}
    try:
        start_auto(s, loop_mission())
        if act != 6:
            s.set_param('BATT_FS_LOW_ACT', act)
        # 첫 고정익 구간 뒤, 집에서 멀어진 곳 (두 번째 다리 중간) 에서 발동
        s.wait(400, cond=lambda q: q.t_boot > 110 and q.dist_home() > 650, every=10)
        res['trigger_t'] = s.t_boot; res['trigger_dist_m'] = s.dist_home(); res['trigger_alt'] = s.rel_alt()
        s.set_param('BATT_LOW_MAH', 21900)        # 남은 용량 < 21900 mAh → 즉시 LOW
        s.wait(900, cond=lambda q: not q.armed(), every=10)
        res['end_t'] = s.t_boot; res['end_mode'] = s.mode(); res['land_dist_home_m'] = s.dist_home()
    finally:
        finish(s, name, res)


def s4(name='s4_rcloss'):
    s = Sim(name)
    res = {}
    try:
        s.wait_ready()
        s.set_mode('QLOITER')
        s.rc(**dict(NEUTRAL, ch3=1000))
        s.arm()
        s.rc(**dict(NEUTRAL, ch3=1800))
        s.wait(60, cond=lambda q: q.rel_alt() > 25, every=5)
        s.rc(**dict(NEUTRAL, ch2=1250))           # 앞으로 이동
        s.wait(60, cond=lambda q: q.dist_home() > 60, every=5)
        s.rc(**NEUTRAL)
        s.wait(10, every=5)
        res['trigger_t'] = s.t_boot; res['trigger_dist_m'] = s.dist_home(); res['trigger_alt'] = s.rel_alt()
        s.set_param('SIM_RC_FAIL', 1)
        s.rc_release()
        s.wait(300, cond=lambda q: not q.armed(), every=5)
        res['end_t'] = s.t_boot; res['end_mode'] = s.mode(); res['land_dist_home_m'] = s.dist_home()
    finally:
        finish(s, name, res)


def s5(name, assist):
    s = Sim(name)
    res = {'Q_ASSIST_SPEED': assist}
    try:
        # 울타리 FENCE_RADIUS 1500 안 (처음 판은 3 km 직선이라 울타리 RTL 이 먼저 걸렸음)
        start_auto(s, loop_mission(alt=100, n=600))
        if assist != 18:
            s.set_param('Q_ASSIST_SPEED', assist)
        s.wait(300, cond=lambda q: q.rel_alt() > 95 and q.airspeed() > 19 and q.mode() == 'AUTO', every=10)
        s.set_mode('FBWA')
        s.rc(**dict(NEUTRAL, ch3=1700))
        s.wait(10, every=5)
        res['pullup_t'] = s.t_boot; res['pullup_alt'] = s.rel_alt(); res['pullup_aspd'] = s.airspeed()
        s.rc(**dict(NEUTRAL, ch3=1000, ch2=1900))  # 스로틀 0 + 기수 들기 (SITL 에서 RC2 높음 = 기수 들기; 1100 은 급강하였음)
        mins = {'aspd': 99, 'alt': 999}
        def track(q):
            mins['aspd'] = min(mins['aspd'], q.airspeed()); mins['alt'] = min(mins['alt'], q.rel_alt())
            return False
        s.wait(40, cond=track, every=2)
        res['min_aspd'] = mins['aspd']; res['min_alt'] = mins['alt']; res['alt_loss_m'] = res['pullup_alt'] - mins['alt']
        s.rc(**dict(NEUTRAL, ch3=1700))            # 회복
        s.wait(20, every=5)
        res['recover_alt'] = s.rel_alt(); res['recover_aspd'] = s.airspeed()
        s.set_mode('RTL')
        s.wait(600, cond=lambda q: not q.armed(), every=20)
        res['end_mode'] = s.mode(); res['land_dist_home_m'] = s.dist_home()
    finally:
        finish(s, name, res)


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what in ('s3a', 'all'): s3('s3a_batt_act6', 6)
    if what in ('s3b', 'all'): s3('s3b_batt_act1', 1)
    if what in ('s4', 'all'): s4()
    if what in ('s5a', 'all'): s5('s5a_assist18', 18)
    if what in ('s5b', 'all'): s5('s5b_assist0', 0)
