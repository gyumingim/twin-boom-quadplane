#!/usr/bin/env python3
"""S1 호버 + 호버 스로틀 학습: QLOITER 로 25 m 상승 → 정지 호버 150 s, Q_M_THST_HOVER 학습값 추적"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from simlib import Sim

def run(out):
    s = Sim('s1_hover')
    try:
        s.wait_ready()
        s.set_mode('QLOITER')
        s.rc(ch1=1500, ch2=1500, ch3=1000, ch4=1500)
        s.arm()
        h0 = s.get_param('Q_M_THST_HOVER')
        s.rc(ch1=1500, ch2=1500, ch3=1800, ch4=1500)
        s.wait(60, cond=lambda q: q.rel_alt() > 25, every=5)
        s.rc(ch1=1500, ch2=1500, ch3=1500, ch4=1500)
        track = []
        for i in range(15):
            s.wait(10, every=10)
            track.append((round(s.t_boot, 1), s.get_param('Q_M_THST_HOVER'), round(s.rel_alt(), 2)))
            print('  THST_HOVER', track[-1], flush=True)
        # 착륙
        s.set_mode('QLAND')
        s.wait(120, cond=lambda q: not q.armed(), every=10)
        res = {'start_THST_HOVER': h0, 'track': track, 'final_THST_HOVER': track[-1][1], 'texts': s.texts[-40:]}
    finally:
        s.close()
    res['log'] = s.latest_log()
    json.dump(res, open(out, 'w'), indent=1, ensure_ascii=False)
    print(json.dumps({k: res[k] for k in ('start_THST_HOVER', 'final_THST_HOVER', 'log')}))

if __name__ == '__main__':
    run(sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser('~/qpsim_runs/s1_result.json'))
