#!/usr/bin/env python3
"""design/sim/tools/make_params.py — flight.js 파라미터 표 → SITL 용 .parm

입력: design/sim/data/design_inputs.json (extract_design.js 가 flight.js paramList 를 그대로 담음)
출력: design/sim/params/twinboom_flightjs.parm   — flight.js 값 그대로 (SITL 에서 의미 없는 하드웨어 항목만 뺌)
      design/sim/params/sitl_overrides.parm      — SITL 전용 (채널 배치·센서 종류·고정익 게인 시작값)
SITL 실행 때 --defaults <ArduPilot>/Tools/autotest/default_params/quadplane.parm,twinboom_flightjs.parm,sitl_overrides.parm
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
SIM = os.path.dirname(HERE)
VAR = os.environ.get('SIM_VARIANT', '')   # 2026-10-09 변형: bare|fair → *_<v>.json / *_<v>.parm
SUF = ('_' + VAR) if VAR else ''
D = json.load(open(os.path.join(SIM, 'data', 'design_inputs%s.json' % SUF), encoding='utf8'))

# SITL 에서는 하드웨어가 없거나 다른 채널 배치를 쓰는 항목 (뺌)
SKIP_PREFIX = ('SERVO', 'CAN_', 'ARSPD', 'INS_HNTCH', 'INS_LOG_BAT', 'Q_M_PWM_TYPE', 'FLTMODE', 'Q_AUTOTUNE')
SKIP = {'Q_ENABLE', 'Q_FRAME_CLASS', 'Q_FRAME_TYPE', 'THR_FS_VALUE', 'LOG_DISARMED'}
KEEP_ARSPD = {'ARSPD_WIND_MAX', 'ARSPD_WIND_WARN'}

lines = ['# twinboom quadplane — flight.js (ArduPlane 4.7.1) 값, design/sim/tools/make_params.py 가 만듦',
         '# 원천: design/modules/flight.js paramList(computeDesign 기본 입력), ' + D['generated'], '']
skipped = []
for r in D['params']:
    n, v = r['name'], r['value']
    if (n.startswith(SKIP_PREFIX) and n not in KEEP_ARSPD) or n in SKIP:
        skipped.append(n); continue
    lines.append('%-20s %s' % (n, v))
os.makedirs(os.path.join(SIM, 'params'), exist_ok=True)
open(os.path.join(SIM, 'params', 'twinboom_flightjs%s.parm' % SUF), 'w', encoding='utf8').write('\n'.join(lines) + '\n')

ov = """# SITL 전용 덮어쓰기 (실기체에 넣지 말 것)
# 채널: SIM_Plane 은 SERVO1 보조익 · 2 승강타 · 3 스로틀 · 4 방향타 · 5~8 리프트 모터를 가정 (flight.js 의 실제 배치와 다름 — 동역학에는 영향 없음)
# rev3.8 (2026-10-11 통합 담당, 설명서 담당 ae72fe3 요청 2): 실기체 출력 배정은 design/modules/wiring.js OUT_MAP 한 곳 (S1 푸셔 · S3~6 리프트 · S7/8 보조익 ·
#   S9/10 승강타 R/L · S11/12 방향타 L/R, STM32 보드 기준). SITL 은 SIM_Plane 고정 채널이라 위 SERVO1~4 를 그대로 둔다 (실기체에 넣지 말 것).
#   비상정지 (H1): 채널 8 = 비행 모드 (FLTMODE_CH 8) 와 겹치지 않게 채널 9 로 옮김 (wiring.js rcChanMap 과 같음).
SERVO1_FUNCTION 4
SERVO2_FUNCTION 19
SERVO3_FUNCTION 70
SERVO4_FUNCTION 21
Q_M_PWM_TYPE 0
RC9_OPTION 31
ARSPD_TYPE 100
ARSPD_USE 1
FLTMODE_CH 8
FLTMODE1 17
FLTMODE2 18
FLTMODE3 19
FLTMODE4 5
FLTMODE5 10
FLTMODE6 11
LOG_DISARMED 0
LOG_BITMASK 65534
# 시동 검사: SITL 에는 실제 RC 가 없으니 RC 검사만 그대로
ARMING_RUDDER 2
# 스크립트 RC 덮어쓰기가 끊겨도 RC 실패로 보지 않음 (RC 실패 시험은 덮어쓰기를 풀고 SIM_RC_FAIL=1)
RC_OVERRIDE_TIME -1
"""
open(os.path.join(SIM, 'params', 'sitl_overrides.parm'), 'w', encoding='utf8').write(ov)
print('flight.js params kept', len(lines) - 3, 'skipped', len(skipped), skipped)
