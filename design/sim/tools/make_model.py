#!/usr/bin/env python3
"""design/sim/tools/make_model.py — 이 기체용 ArduPilot SITL QuadPlane 모델 JSON 만들기.

입력 (읽기만):
  design/sim/data/design_inputs.json   (extract_design.js 가 computeDesign + flight.js 에서 뽑은 값)
  design/cad/out/mass_cg.json          (CAD 질량 항목 → 관성 모멘트)
출력:
  design/sim/model/twinboom_quadplane.json   (SITL --model quadplane:<이 파일>)
  design/sim/data/inertia.json               (관성 계산 근거)

SITL 모델 구조 (ArduPilot 4.7.1 libraries/SITL):
  - SIM_QuadPlane: 기체 질량 = (JSON mass) × 1.5  → JSON mass = m / 1.5
  - SIM_Frame: 리프트 모터 4개, 총 최대추력(만충 전압) = mass_json·g / hoverThrOut, 추력 ∝ (전압/만충)²
               회전 가속 = 토크 / moment_inertia
  - SIM_Plane: 공력 모멘트(N·m)를 관성으로 나누지 않고 그대로 각가속도로 씀 → 모멘트 계수를 Ixx/Iyy/Izz 로 나눠 넣음
  - 푸셔: 패치(design/sim/patches/sim_plane_pusher.patch)로 thrust_max_N · thrust_v0 · thrust_vref · fwd_current_max_A 키 추가
모든 공력 미계수는 손 계산 추정 (아래 주석의 식). 측정값 아님.
"""
import json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SIM = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(SIM))
g0, RHO = 9.80665, 1.225

# 변형 (2026-10-09): 환경변수 SIM_VARIANT=bare|fair → data/design_inputs_<v>.json 읽고 model/twinboom_quadplane_<v>.json, data/inertia_<v>.json 씀
VAR = os.environ.get('SIM_VARIANT', '')
SUF = ('_' + VAR) if VAR else ''
D = json.load(open(os.path.join(SIM, 'data', 'design_inputs%s.json' % SUF), encoding='utf8'))
MC = json.load(open(os.path.join(ROOT, 'design', 'cad', 'out', 'mass_cg.json'), encoding='utf8'))
I, W, A, L, P, Pt, T, F = D['I'], D['wing'], D['aero'], D['lift'], D['push'], D['parts'], D['tail'], D['flight']

# ---------------------------------------------------------------- 1. 관성 (CAD 질량 항목, 점질량)
cg = np.array(MC['cg'], float)  # mm, CAD 좌표 (x 뒤로, y 오른쪽, z 위)
xf, xr, yb, zp = L['xf'], L['xr'], W['yb'], L['zProp']
pts = []  # (kg, x, y, z) mm
moved = []
for it in MC['items']:
    m = it['mass_g'] / 1000.0
    n = it['name']
    x, y, z = it.get('x'), it.get('y'), it.get('z')
    if x is None:
        continue
    # computeDesign 묶음 항목 (y=0, x=486 로 뭉쳐 있음) 을 실제 위치로 나눔
    if '리프트 모터 ×4' in n or '리프트 프롭' in n:
        for sx, sy in ((xf, yb), (xf, -yb), (xr, yb), (xr, -yb)):
            pts.append((m / 4, sx, sy, zp if '프롭' in n else zp - 25))
        moved.append(n); continue
    if '리프트 ESC' in n:  # 붐 안 모터 가까이 (추정: 모터에서 붐 안쪽 150 mm)
        for sx, sy in ((xf + 150, yb), (xf + 150, -yb), (xr - 150, yb), (xr - 150, -yb)):
            pts.append((m / 4, sx, sy, 54.5))
        moved.append(n); continue
    if '리프트 전원선' in n:  # 붐 따라 고르게 (노드 x 474 ~ 모터)
        for sx in np.linspace(xf, xr, 9):
            for sy in (yb, -yb):
                pts.append((m / 18, sx, sy, 54.5))
        moved.append(n); continue
    if '보조익 서보' in n:
        for sy in (700, -700):
            pts.append((m / 2, 520, sy, 72))
        moved.append(n); continue
    if '승강타 1 + 방향타 2' in n:
        pts += [(m / 3, 1343, 0, 256), (m / 3, 1343, 360, 120), (m / 3, 1343, -360, 120)]
        moved.append(n); continue
    if it.get('cat') == 'hw':
        pts.append((m, x, 0, z)); continue
    pts.append((m, x, y, z))
pts = np.array(pts)
mt = pts[:, 0].sum()
c = (pts[:, 0:1] * pts[:, 1:]).sum(0) / mt
r = (pts[:, 1:] - c) / 1000.0  # m
mm = pts[:, 0]
Ixx = float((mm * (r[:, 1] ** 2 + r[:, 2] ** 2)).sum())
Iyy = float((mm * (r[:, 0] ** 2 + r[:, 2] ** 2)).sum())
Izz = float((mm * (r[:, 0] ** 2 + r[:, 1] ** 2)).sum())
Ixz = float(-(mm * r[:, 0] * r[:, 2]).sum())
# 점질량은 날개·꼬리 판의 자기 관성을 빠뜨림 → 날개 시위 방향·꼬리 등은 작아 무시. 큰 판(날개)은 y 로 퍼진 조각들이라 대부분 들어감.
# 설계 무게(I.mVtol)로 축척: CAD 8.607 kg → 설계 8.9 kg (추가 질량은 같은 분포 가정)
mDesign = I['mVtol']
k = mDesign / mt
inertia = {'cad_mass_kg': round(mt, 3), 'cad_cg_mm': [round(v, 1) for v in c], 'design_mass_kg': mDesign, 'scale': round(k, 4),
           'Ixx': round(Ixx * k, 3), 'Iyy': round(Iyy * k, 3), 'Izz': round(Izz * k, 3), 'Ixz_body': round(Ixz * k, 4),
           'unscaled': {'Ixx': round(Ixx, 3), 'Iyy': round(Iyy, 3), 'Izz': round(Izz, 3)},
           'redistributed_items': moved,
           'note': 'CAD mass_cg.json 점질량 합. 리프트 모터·프롭·ESC·전원선·서보 묶음은 실제 위치로 나눔 (ESC 위치 추정). 설계 무게로 같은 비율 축척. 추정.',
           'source': 'design/cad/out/mass_cg.json time ' + MC['time']}
Ixx, Iyy, Izz = inertia['Ixx'], inertia['Iyy'], inertia['Izz']

# ---------------------------------------------------------------- 2. 리프트 (SIM_Frame)
m = mDesign
mjson = m / 1.5
Vref, Vmax = 6 * 3.7, 6 * 4.2
Tmax_ref = L['Tmax']                                # N/모터 @ 22.2 V (T-MOTOR 표, computeDesign)
Tmax_full = Tmax_ref * (Vmax / Vref) ** 2           # SITL 추력 ∝ 전압² → 22.2 V 에서 표와 같게 맞춤
hoverThrOut = mjson * g0 / (4 * Tmax_full)
PhovE = Pt['PhovE']                                  # W/모터 @ 설계 호버 (computeDesign)
W_per_N = PhovE / (m * g0 / 4)
refVoltage = Vref
refCurrent = W_per_N * (mjson * g0) / refVoltage     # SITL 은 frame mass(=m/1.5) 기준 hover_power 로 W/N 을 정함
# 모터 위치 (몸체 NED, CG 기준 m). CAD: x 뒤로 + → 몸체 x = (cg_x − x)
cgx, cgz = MC['cg'][0], MC['cg'][2]
def mpos(x, y):
    return [round((cgx - x) / 1000, 4), round(y / 1000, 4), round(-(zp - cgz) / 1000, 4)]
# ArduPilot QUAD X 순서: M1 앞오른쪽(반시계), M2 뒤왼쪽(반시계), M3 앞왼쪽(시계), M4 뒤오른쪽(시계)
motors = {1: mpos(xf, yb), 2: mpos(xr, -yb), 3: mpos(xf, -yb), 4: mpos(xr, yb)}
diag = float(np.mean([math.hypot(v[0], v[1]) for v in motors.values()]))

# ---------------------------------------------------------------- 3. 공력 (SIM_Plane, last_letter 식)
S, b, cbar = W['S'] / 1e6, W['b'] / 1000, W['MAC'] / 1000
AR = b * b / S
aw, at = A['aw'], A['at']
St = T['Sht'] / 1e6
eta, deps = A['etaT'], A['deps']
CLa = aw + at * (St / S) * (1 - deps) * eta          # 기체 전체 양력 기울기 /rad
CLcr, alphaF = A['CLcr'], math.radians(A['alphaF'])
CL0 = CLcr - CLa * alphaF                            # 몸체 받음각 0 의 CL (순항점 통과)
CLmax = I['CLmax']
Mc = 50.0                                            # 실속 시그모이드 날카로움 (기본값)
def liftC(al, a0):
    md = 0.8
    al = min(max(al, -a0 - md), a0 + md)
    sg = (1 + math.exp(-Mc * (al - a0)) + math.exp(Mc * (al + a0))) / (1 + math.exp(-Mc * (al - a0))) / (1 + math.exp(Mc * (al + a0)))
    return (1 - sg) * (CL0 + CLa * al) + sg * (2 * math.copysign(1, al) * math.sin(al) ** 2 * math.cos(al))
def clpeak(a0):
    return max(liftC(math.radians(x / 10), a0) for x in range(0, 300))
lo, hi = 0.05, 0.5
for _ in range(60):                                   # alpha_stall 를 모델 CL 최대 = CLmax 가 되게 이분법
    mid = (lo + hi) / 2
    if clpeak(mid) < CLmax: lo = mid
    else: hi = mid
alpha_stall = (lo + hi) / 2
# 항력 극선: computeDesign dragAt(V) (8.9 kg, CL ≤ CLmax) 를 CD = CD0 + CL²/(π e AR) 로 맞춤 (V 16~30)
Vs_, CLs, CDs = [], [], []
for row in D['pusherCurve']:
    V = row['V']
    if V < 16 or not row['D'] == row['D']: continue
    q = 0.5 * RHO * V * V * S
    CL = m * g0 / q
    if CL > CLmax: continue
    CLs.append(CL); CDs.append(row['D'] / q); Vs_.append(V)
CLs, CDs = np.array(CLs), np.array(CDs)
kfit, CD0 = np.polyfit(CLs ** 2, CDs, 1)
e_fit = 1 / (math.pi * AR * kfit)
# SITL 의 CD 는 (CL0+CLa·α)² 을 쓰므로 CL 같음 → 그대로
# 꼬리 · 조종면
Vh, Vv, lh, lv = A['Vh'], A['Vv'], A['lh'] / 1000, A['lv'] / 1000
Sv = T['Sv'] / 1e6
SM = A['SM']
tau_e, tau_r, tau_a = 0.52, 0.60, 0.45               # 조종면 효율 (시위비 0.30 / 0.40 / 0.25, 교과서 그림 판독, 추정)
de_max, dr_max, da_max = math.radians(13.5), math.radians(20), math.radians(17)   # flight.js 타각 (위/아래 평균)
av = 3.0                                              # 수직꼬리 양력 기울기 /rad (핀 2개 ∩ 끝판 효과, 추정)
y1, y2 = 0.446, 0.953                                 # 보조익 y 범위 m (computeDesign wing.ail)
Cma = -CLa * SM
Cmq = -2 * at * Vh * (lh / cbar) * eta
Cmde = at * tau_e * Vh * eta * de_max                 # 단위 입력(−1~1)당, 양수 = 기수 들기 (SITL 기본 부호)
Cm0 = -Cma * alphaF                                   # 순항 받음각에서 승강타 0 으로 트림 (설계 꼬리 붙임각과 맞춤 가정)
CLq = 2 * at * Vh * eta
CLde = at * tau_e * (St / S) * eta * de_max
Clda = aw * tau_a * cbar * (y2 ** 2 - y1 ** 2) / (S * b) * da_max
Clp = -aw / 6 * 0.85                                  # 직사각형 날개 띠 이론 −CLα/6, 3D 감소 0.85
Clr = CLcr / 4
Clb = -0.04                                           # 고익 + 핀이 CG 위 (상반각 0), 추정
Cnb = Vv * av * eta - 0.03                            # 핀 − 동체 불안정 기여 (추정)
Cnr = -2 * Vv * av * (lv / b) * eta - 0.02
Cnp = -CLcr / 8
Cndr = Vv * av * tau_r * eta * dr_max                 # 단위 입력당
Cnda = -0.08 * Clda                                   # 역요 (차동 30 % 로 작게, 추정)
CYb = -(Sv / S) * av * eta - 0.05
CYdr = -(Sv / S) * av * tau_r * eta * dr_max          # SITL 기본 부호 (c_y_deltar 음수)
Cldr = 0.0
coef = {
    's': S, 'b': b, 'c': cbar,
    'c_lift_0': CL0, 'c_lift_a': CLa, 'c_lift_q': CLq, 'c_lift_deltae': CLde,
    'mcoeff': Mc, 'oswald': e_fit, 'alpha_stall': alpha_stall,
    'c_drag_p': float(CD0), 'c_drag_q': 0.0, 'c_drag_deltae': 0.0,
    'c_y_0': 0.0, 'c_y_b': CYb, 'c_y_p': 0.0, 'c_y_r': 0.0, 'c_y_deltaa': 0.0, 'c_y_deltar': CYdr,
    # 아래 모멘트 계수는 ÷ 관성 (SIM_Plane 이 N·m 를 그대로 rad/s² 로 씀)
    'c_l_0': 0.0, 'c_l_p': Clp / Ixx, 'c_l_b': Clb / Ixx, 'c_l_r': Clr / Ixx, 'c_l_deltaa': Clda / Ixx, 'c_l_deltar': Cldr / Ixx,
    'c_m_0': Cm0 / Iyy, 'c_m_a': Cma / Iyy, 'c_m_q': Cmq / Iyy, 'c_m_deltae': Cmde / Iyy,
    'c_n_0': 0.0, 'c_n_b': Cnb / Izz, 'c_n_p': Cnp / Izz, 'c_n_r': Cnr / Izz, 'c_n_deltaa': Cnda / Izz, 'c_n_deltar': Cndr / Izz,
    'CGOffset': [0.0, 0.0, 0.0],
}
raw = {'CLa': CLa, 'CL0': CL0, 'alpha_stall_deg': math.degrees(alpha_stall), 'CD0': float(CD0), 'e': e_fit, 'Cma': Cma, 'Cmq': Cmq, 'Cm0': Cm0,
       'Cmde_per_unit': Cmde, 'CLq': CLq, 'CLde_per_unit': CLde, 'Clda_per_unit': Clda, 'Clp': Clp, 'Clr': Clr, 'Clb': Clb,
       'Cnb': Cnb, 'Cnr': Cnr, 'Cnp': Cnp, 'Cndr_per_unit': Cndr, 'Cnda_per_unit': Cnda, 'CYb': CYb, 'CYdr_per_unit': CYdr,
       'drag_fit_points': [[v, round(cl, 3), round(cd, 4)] for v, cl, cd in zip(Vs_, CLs, CDs)]}

# ---------------------------------------------------------------- 4. 푸셔 (패치 키)
curve = [(r_['V'], r_['T']) for r_ in D['pusherCurve'] if r_['T'] == r_['T']]
T0 = curve[0][1]
vv = np.array([v for v, t in curve if 10 <= v <= 30]); tt = np.array([t for v, t in curve if 10 <= v <= 30])
# T(V) = T0 (1 − V/V0) 최소제곱 (전 스로틀)
V0 = float(1 / (np.sum(vv * (1 - tt / T0)) / np.sum(vv * vv)))
# 기준 전압: computeDesign pushPerf.T 는 공칭 cells·3.6 V (6S 21.6 V) 에서 푼 값 → SITL 패치의 thrust_vref 도 21.6 (2026-10-09 고침, 옛 22.2 는 추력 약 5 % 과소)
VPUSH = Pt.get('Vpush', 21.6)
push = {'thrust_max_N': T0, 'thrust_v0': V0, 'thrust_vref': VPUSH, 'fwd_current_max_A': Pt['Ipush']}

model = {
    'mass': round(mjson, 4), 'diagonal_size': round(diag, 4),
    'refSpd': 15.0, 'refAngle': 20.0, 'refVoltage': refVoltage, 'refCurrent': round(refCurrent, 2), 'refAlt': 50.0, 'refTempC': 20.0,
    'refBatRes': 0.006, 'maxVoltage': Vmax, 'battCapacityAh': 22.0, 'propExpo': F['expo'], 'refRotRate': 90.0,
    'hoverThrOut': round(hoverThrOut, 4), 'pwmMin': 1000.0, 'pwmMax': 2000.0, 'spin_min': 0.15, 'spin_max': 0.95, 'slew_max': 0.0,
    'disc_area': round(4 * math.pi * (L['R'] / 1000) ** 2, 4), 'mdrag_coef': 0.1,
    'moment_inertia': [Ixx, Iyy, Izz], 'num_motors': 4.0,
}
for i, p in motors.items():
    model['motor%d_position' % i] = p
for k_, v in coef.items():
    model[k_] = [float(x) for x in v] if isinstance(v, list) else float(v)
model.update({k_: float(v) for k_, v in push.items()})

os.makedirs(os.path.join(SIM, 'model'), exist_ok=True)
# AP_JSON 파서는 문자열 키 값·지수 표기에 약함 → 숫자만, 고정소수점으로 씀. 주석은 '#' 줄 (AP_JSON 이 지움)
def fnum(v):
    return ('%.6f' % v).rstrip('0').rstrip('.') if v != int(v) else '%.1f' % v
lines_ = ['# twin-boom quadplane SITL model - design/sim/tools/make_model.py (estimates). SIM_QuadPlane mass = 1.5 x "mass"; moment coefs already divided by inertia', '{']
items_ = list(model.items())
for i_, (k_, v) in enumerate(items_):
    val = '[' + ', '.join(fnum(x) for x in v) + ']' if isinstance(v, list) else fnum(v)
    lines_.append('  "%s": %s%s' % (k_, val, ',' if i_ < len(items_) - 1 else ''))
lines_.append('}')
open(os.path.join(SIM, 'model', 'twinboom_quadplane%s.json' % SUF), 'w', encoding='utf8', newline='\n').write('\n'.join(lines_) + '\n')
inertia['lift'] = {'Tmax_ref_N_22v2': Tmax_ref, 'Tmax_full_N_25v2': Tmax_full, 'hoverThrOut_json': hoverThrOut,
                   'thrust_frac_hover_22v2': m * g0 / 4 / Tmax_ref, 'thrust_frac_hover_25v2': m * g0 / 4 / Tmax_full,
                   'W_per_N': W_per_N, 'refCurrent': refCurrent, 'motors_body_m': motors}
inertia['aero_raw'] = raw
inertia['pusher'] = push
json.dump(inertia, open(os.path.join(SIM, 'data', 'inertia%s.json' % SUF), 'w', encoding='utf8'), indent=1, ensure_ascii=False)
print(json.dumps({k_: inertia[k_] for k_ in ('cad_mass_kg', 'Ixx', 'Iyy', 'Izz')}, ensure_ascii=False))
print(json.dumps(inertia['lift'], ensure_ascii=False))
print(json.dumps({k_: (round(v, 4) if isinstance(v, float) else v) for k_, v in raw.items() if k_ != 'drag_fit_points'}))
print('pusher', push)
