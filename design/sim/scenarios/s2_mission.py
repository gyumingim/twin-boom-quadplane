#!/usr/bin/env python3
"""S2 AUTO 임무: VTOL 이륙 30 m → 고정익 천이 → 순항 사각 경로 (약 4 km) → 역천이 → VTOL 착륙 (Q_LAND_FINAL_SPD 0.5)
   측정 (로그 분석은 analyze.py): 천이 시간·속도·고도 변화, 순항 스로틀·속도, 역천이 거리, 착지 하강률"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from simlib import Sim, offset
from pymavlink import mavutil
C = mavutil.mavlink

def mission():
    alt = 60
    it = [(C.MAV_CMD_NAV_VTOL_TAKEOFF, 0, 0, 0, 0, 0, 0, 30)]
    for n, e in ((700, 0), (700, 700), (-300, 700), (-300, 0)):
        lat, lon = offset(n, e)
        it.append((C.MAV_CMD_NAV_WAYPOINT, 0, 0, 0, 0, lat, lon, alt))
    lat, lon = offset(300, 0)
    it.append((C.MAV_CMD_NAV_WAYPOINT, 0, 0, 0, 0, lat, lon, alt))
    lat, lon = offset(0, 0)
    it.append((C.MAV_CMD_NAV_VTOL_LAND, 0, 0, 0, 0, lat, lon, 0))
    return it

def run(out, name='s2_mission', extra=()):
    s = Sim(name, extra_defaults=extra)
    try:
        s.wait_ready()
        s.upload_mission(mission())
        s.set_mode('AUTO')
        s.rc(ch1=1500, ch2=1500, ch3=1000, ch4=1500, ch8=1100)
        s.arm()
        s.rc(ch1=1500, ch2=1500, ch3=1500, ch4=1500, ch8=1100)  # 스로틀 중립 (AUTO 는 무시)
        s.wait(900, cond=lambda q: q.t_boot > 60 and not q.armed(), every=10)
        res = {'texts': s.texts, 'final_mode': s.mode(), 'dist_home_end_m': s.dist_home()}
    finally:
        s.close()
    res['log'] = s.latest_log()
    json.dump(res, open(out, 'w'), indent=1, ensure_ascii=False)
    print(json.dumps({k: res[k] for k in ('final_mode', 'dist_home_end_m', 'log')}))

if __name__ == '__main__':
    run(sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser('~/qpsim_runs/s2_result.json'))
