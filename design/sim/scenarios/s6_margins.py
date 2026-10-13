#!/usr/bin/env python3
"""S6 여유 점검: 배터리 끝 전압(21.0 V = 3.5 V/셀) 호버 + 바람 8 m/s 호버 (QLOITER) — 리프트 출력 여유
쓰는 법: python3 s6_margins.py"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from simlib import Sim, RUN_DIR

NEUTRAL = dict(ch1=1500, ch2=1500, ch3=1500, ch4=1500, ch8=1100)

def run(name='s6_margins'):
    s = Sim(name)
    res = {}
    try:
        s.wait_ready()
        s.set_mode('QLOITER')
        s.rc(**dict(NEUTRAL, ch3=1000)); s.arm()
        s.rc(**dict(NEUTRAL, ch3=1800))
        s.wait(60, cond=lambda q: q.rel_alt() > 25, every=5)
        s.rc(**NEUTRAL); s.wait(40, every=10)
        res['t_full'] = s.t_boot
        s.set_param('SIM_BATT_VOLTAGE', 21.0)      # 배터리 끝 (부하 전 21 V 로 재설정)
        s.wait(40, every=10); res['t_low'] = s.t_boot
        s.rc(**dict(NEUTRAL, ch3=2000))             # 배터리 끝에서 최대 상승
        s.wait(15, every=5); res['t_climb_end'] = s.t_boot
        s.rc(**NEUTRAL); s.wait(10, every=5)
        s.set_param('SIM_BATT_VOLTAGE', 25.2)
        s.set_param('SIM_WIND_SPD', 8); s.set_param('SIM_WIND_DIR', 270); s.set_param('SIM_WIND_TURB', 2)
        s.wait(5); res['t_wind'] = s.t_boot
        s.wait(60, every=10); res['t_wind_end'] = s.t_boot
        s.set_mode('QLAND')
        s.wait(200, cond=lambda q: not q.armed(), every=10)
    finally:
        s.close()
        res['log'] = s.latest_log(); res['texts'] = s.texts
        json.dump(res, open(os.path.join(RUN_DIR, name + '_result.json'), 'w'), indent=1, ensure_ascii=False)
        print({k: v for k, v in res.items() if k != 'texts'})

if __name__ == '__main__':
    run()
