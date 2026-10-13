"""붐 진동 해석 (rev3 준비) — 읽기 전용 계산. 결과는 표준출력으로만.

기하 값은 2026-10-04 airframe_design.html computeDesign({b}) 출력(붐/스파/노드)을 옮겨 적은 것.
모델 (모두 Euler-Bernoulli 보 유한요소, 붐 축 = x, 위 = z, 옆(날개폭) = y):
  dof/절점 = [w(z), th_y(피치), v(y), th_z(요), phi(축 비틀림)]
  A. 강체 노드: 주스파 x 와 뒤스파 x 절점을 완전 고정 (calc 의 외팔과 같은 가정) → 결과 × KNODE 0.85 = calc 비교값
  B. 날개 결합: 두 스파 절점 사이를 강체 블록으로 묶고, 블록 중심을 날개에 스프링으로 연결
       수직 w·롤 phi : 중앙 스파+뒤 튜브(+외피 추정 ×SKIN) 외팔 (길이 Lt) 끝 강성 2×2
       피치 th_y     : computeDesign 의 kTheta (노드 비틀림 강성)
       옆 v·요 th_z  : 날개 면내 → 고정
     바깥 날개 패널은 노드에 붙은 강체 질량으로 (추정)
끝 질량: 모터 + 프롭 + 마운트, 붐 축 위로 높이 h 만큼 떨어짐 (옆 굽힘-비틀림 결합).
"""
import numpy as np
from scipy.linalg import eigh

RHO_CF = 1.55e-9      # t/mm^3  (N, mm, t 단위계 → Hz 는 sqrt(K/M)/2pi)
MAT = {  # E, G [MPa]  (추정: 롤랩 0/±45/90 혼합, 인발 UD)
    'rollwrap': (70000.0, 15000.0),
    'pultruded': (115000.0, 4500.0),
}
GEOM = {  # computeDesign 2026-10-04
    1500: dict(x0=41, x1=1300, xf=76, xr=886, xT=468.75, xR=551, Lt=104, kTheta=1056074, Ic=1331.25, Ir=137.44, prop=13, xtail=1165 + 0.25 * 135),
    1800: dict(x0=66, x1=1410, xf=101, xr=1041, xT=558.75, xR=641, Lt=141, kTheta=856605, Ic=1936.0, Ir=137.44, prop=15, xtail=1280 + 0.25 * 130),
    2200: dict(x0=176, x1=1670, xf=211, xr=1311, xT=748.75, xR=831, Lt=188.5, kTheta=646366, Ic=1936.0, Ir=137.44, prop=15, xtail=1550 + 0.25 * 120),
}
TUBES = [(20, 18), (22, 20), (25, 23), (25, 22), (28, 25)]


def tube(D, d):
    I = np.pi * (D**4 - d**4) / 64
    return dict(A=np.pi * (D * D - d * d) / 4, I=I, J=2 * I, r=D / 2)


def tip_masses(prop_in, m_motor_g=225.0, m_mount_g=30.0, r=12.5):
    """[(x-offset 0, 높이 h mm, m t, Jx, Jy, Jz t·mm²)] for motor, prop, mount."""
    mp = 0.12 * prop_in**2 / 1e6           # t
    Dp = prop_in * 25.4
    mm = m_motor_g / 1e6
    Rm, Hm = 28.0, 36.0
    Jm_t = mm * (3 * Rm**2 + Hm**2) / 12
    Jm_p = 0.5 * mm * Rm**2
    Jp_t = mp * Dp**2 / 24                 # 회전 중 평균 (막대 m D²/12 의 절반)
    Jp_p = mp * Dp**2 / 12
    h_mount, h_motor, h_prop = r + 3, r + 5 + Hm / 2, r + 50     # 프롭면 = 붐 중심 + r + 50 (calc hMot 50)
    return [
        (h_motor, mm, Jm_t, Jm_t, Jm_p),
        (h_prop, mp, Jp_t, Jp_t, Jp_p),
        (h_mount, m_mount_g / 1e6, 0.0, 0.0, 0.0),
    ]


NDOF = 5


def beam_el(L, E, G, A, I, J):
    k = np.zeros((10, 10)); m = np.zeros((10, 10))
    # bending in xz: dofs (w, th_y) idx 0,1 / 5,6 ; xy: (v, th_z) idx 2,3 / 7,8 ; torsion 4 / 9
    kb = E * I / L**3 * np.array([[12, 6 * L, -12, 6 * L], [6 * L, 4 * L * L, -6 * L, 2 * L * L],
                                  [-12, -6 * L, 12, -6 * L], [6 * L, 2 * L * L, -6 * L, 4 * L * L]])
    mb = RHO_CF * A * L / 420 * np.array([[156, 22 * L, 54, -13 * L], [22 * L, 4 * L * L, 13 * L, -3 * L * L],
                                          [54, 13 * L, 156, -22 * L], [-13 * L, -3 * L * L, -22 * L, 4 * L * L]])
    for (a, b) in ((0, 1), (2, 3)):
        idx = [a, b, a + 5, b + 5]
        sgn = np.array([1, 1, 1, 1]) if a == 0 else np.array([1, -1, 1, -1])  # 부호 관례 무관(대칭)
        k[np.ix_(idx, idx)] += kb * np.outer(sgn, sgn)
        m[np.ix_(idx, idx)] += mb * np.outer(sgn, sgn)
    kt = G * J / L; mt = RHO_CF * J * L / 6
    k[np.ix_([4, 9], [4, 9])] += kt * np.array([[1, -1], [-1, 1]])
    m[np.ix_([4, 9], [4, 9])] += mt * np.array([[2, 1], [1, 2]])
    return k, m


def build(b, Dd, mat='rollwrap', mode='rigid', m_motor=225.0, skin=1.5, wing_outer_kg=0.33, wing_y=270.0,
          tail_kg=None, seg=12.0):
    g = GEOM[b]; tb = tube(*Dd); E, G = MAT[mat]
    keyx = sorted({g['x0'], g['x1'], g['xf'], g['xr'], g['xT'], g['xR'], min(g['xtail'], g['x1'])})
    xs = [keyx[0]]
    for a, c in zip(keyx[:-1], keyx[1:]):
        n = max(1, int(np.ceil((c - a) / seg)))
        xs += list(np.linspace(a, c, n + 1)[1:])
    xs = np.array(xs); N = len(xs)
    nd = N * NDOF + (6 if mode == 'wing' else 0)
    K = np.zeros((nd, nd)); M = np.zeros((nd, nd))
    node = lambda x: int(np.argmin(abs(xs - x)))
    iT, iR = node(g['xT']), node(g['xR'])
    for e in range(N - 1):
        L = xs[e + 1] - xs[e]
        Ef = E * (1e4 if (mode == 'wing' and iT <= e < iR) else 1.0)   # 블록 안 = 강체
        Gf = G * (1e4 if (mode == 'wing' and iT <= e < iR) else 1.0)
        ke, me = beam_el(L, Ef, Gf, tb['A'], tb['I'], tb['J'])
        idx = list(range(e * NDOF, e * NDOF + 10))
        K[np.ix_(idx, idx)] += ke; M[np.ix_(idx, idx)] += me
    # 끝 질량 (모터 앞·뒤)
    for xm in (g['xf'], g['xr']):
        i = node(xm) * NDOF
        for (h, m, Jx, Jy, Jz) in tip_masses(g['prop'], m_motor, r=tb['r']):
            # 질량 위치: w, v - h*phi  (옆 변위 = v - h·phi)
            T = np.zeros((3, NDOF)); T[0, 0] = 1; T[1, 2] = 1; T[1, 4] = -h
            Mloc = np.diag([m, m]); M[i:i + 5, i:i + 5] += T[:2].T @ Mloc @ T[:2]
            M[i + 4, i + 4] += Jx; M[i + 1, i + 1] += Jy; M[i + 3, i + 3] += Jz
    # 꼬리 절반 질량 (calc mTailHalf 0.02·mV = 88 g) — 붐 끝
    mt = (tail_kg if tail_kg is not None else 0.088) / 1e3
    it = node(min(g['xtail'], g['x1'])) * NDOF
    M[it, it] += mt; M[it + 2, it + 2] += mt
    fixed = []
    if mode == 'rigid':
        for i in (iT, iR):
            fixed += list(range(i * NDOF, i * NDOF + 5))
    else:
        # 블록 중심 = iT~iR 중간; 블록은 강체 요소로 이미 묶임. iT 절점에 날개 스프링을 건다.
        i = iT * NDOF
        EIw = MAT['rollwrap'][0] * (g['Ic'] + g['Ir']) * skin
        Lt = g['Lt']
        kw = EIw / Lt**3 * np.array([[12, -6 * Lt], [-6 * Lt, 4 * Lt * Lt]])   # [w, phi(롤)]
        K[np.ix_([i, i + 4], [i, i + 4])] += kw
        K[i + 1, i + 1] += g['kTheta']
        fixed += [i + 2, i + 3]      # 옆·요 = 날개 면내 (고정)
        # 바깥 날개 패널 강체 질량 (노드에서 y 로 wing_y 떨어짐): w_panel = w + y·phi
        mw = wing_outer_kg / 1e3
        T = np.zeros((1, NDOF)); T[0, 0] = 1; T[0, 4] = wing_y
        M[i:i + 5, i:i + 5] += mw * (T.T @ T)
        M[i + 1, i + 1] += mw * 235.0**2 / 12   # 패널 피치 관성 (시위 235)
        nd = N * NDOF
        K = K[:nd, :nd]; M = M[:nd, :nd]
    free = [d for d in range(K.shape[0]) if d not in set(fixed)]
    w2, V = eigh(K[np.ix_(free, free)], M[np.ix_(free, free)])
    f = np.sqrt(np.clip(w2, 0, None)) / (2 * np.pi)
    out = []
    for k_ in range(min(10, len(f))):
        vec = np.zeros(K.shape[0]); vec[free] = V[:, k_]
        en = vec * (M @ vec)          # 질량 가중 에너지로 모드 분류
        parts = [en[j::NDOF].sum() for j in range(NDOF)]
        lab = ['수직굽힘', '피치', '옆굽힘', '요', '비틀림'][int(np.argmax(np.abs(parts)))]
        # 앞/뒤 어느 쪽이 주로 움직이나
        amp = np.abs(vec[0::NDOF]) + np.abs(vec[2::NDOF])
        side = '앞' if amp[:iT + 1].max() >= amp[iR:].max() else '뒤'
        out.append((f[k_], lab, side))
    return out


def cantilever_simple(b, Dd, m_motor=225.0, E=70000.0):
    """calc 와 같은 1자유도 식: k = 3EI/a³, m = 끝질량 + 0.236 보질량."""
    g = GEOM[b]; tb = tube(*Dd); aF = g['xT'] - g['xf']
    mtip = (m_motor + 0.12 * g['prop']**2 + 30) / 1e6
    k = 3 * E * tb['I'] / aF**3
    m = mtip + 0.236 * RHO_CF * tb['A'] * aF
    return np.sqrt(k / m) / (2 * np.pi)


if __name__ == '__main__':
    np.set_printoptions(precision=1, suppress=True)
    print('== 1자유도 (calc 식, 강체 노드) / ×0.85 ==')
    for b in GEOM:
        for Dd in TUBES:
            f = cantilever_simple(b, Dd)
            print(b, Dd, round(f, 1), round(0.85 * f, 1))
    for mat in ('rollwrap', 'pultruded'):
        for mode in ('rigid', 'wing'):
            print(f'\n== FE {mat} {mode} ==')
            for b in GEOM:
                for Dd in TUBES:
                    r = build(b, Dd, mat=mat, mode=mode)
                    print(b, Dd, ' | '.join(f'{f:.1f} {l}{s}' for f, l, s in r[:7]))
    print('\n== 민감도 b1800 25/23 롤랩 wing: 모터 무게 / 외피 계수 ==')
    for mm in (200, 225, 260, 300):
        for sk in (1.0, 1.5, 2.5):
            r = build(1800, (25, 23), mode='wing', m_motor=mm, skin=sk)
            print(mm, sk, ' | '.join(f'{f:.1f} {l}{s}' for f, l, s in r[:6]))


# ---------------------------------------------------------------- 회전수 대역
RHO_AIR = 1.225


def rpm_for_thrust(T_N, prop_in=15, Ct=0.10):
    D = prop_in * 0.0254
    return 60 * np.sqrt(T_N / (Ct * RHO_AIR * D**4))


def rpm_full(kv, cells=12, vcell=3.7, eta=0.85):
    return kv * cells * vcell * eta


def rpm_report(modes_hz=(9.6, 23.2, 27.2, 31.6, 34.7)):
    print('\n== 호버 회전수 (15", Ct 0.10 / 0.09~0.12 범위) ==')
    for m in (4.4, 5.15, 6.7):
        T = m * 9.81 / 4
        r = rpm_for_thrust(T); lo, hi = rpm_for_thrust(T, Ct=0.12), rpm_for_thrust(T, Ct=0.09)
        print(f'{m} kg  T {T:.1f} N  rpm {r:.0f} ({lo:.0f}~{hi:.0f})  1P {r/60:.1f} Hz  2P {r/30:.1f} Hz')
    print('\n== KV 별: 전속 rpm(3.5/3.7/4.2 V/셀) · 호버 출력비 · 최대추력 · 모드 통과 출력비 ==')
    for kv in (160, 170, 210, 220):
        rl, rn, rh = rpm_full(kv, vcell=3.5), rpm_full(kv), rpm_full(kv, vcell=4.2)
        Tmax = 0.10 * RHO_AIR * (rn / 60)**2 * (15 * 0.0254)**4
        hov = [rpm_for_thrust(m * 9.81 / 4) / rn for m in (4.4, 5.15, 6.7)]
        cross = {f: (f * 60 / rh, f * 60 / rl) for f in modes_hz}
        print(f'KV{kv}: full {rl:.0f}/{rn:.0f}/{rh:.0f} rpm, Tmax(공칭) {Tmax/9.81:.2f} kgf/개 (x4 {4*Tmax/9.81:.1f}), '
              f'호버 출력 {hov[0]:.2f}/{hov[1]:.2f}/{hov[2]:.2f}')
        print('   통과 출력비(만충~저전압): ' + ', '.join(f'{f}Hz {a:.2f}~{b:.2f}' for f, (a, b) in cross.items()))
        for u in (0.10, 0.12, 0.15, 0.20, 0.30):
            print(f'   u={u:.2f}: 1P {u*rl/60:.1f}~{u*rh/60:.1f} Hz, 추력 {0.10*RHO_AIR*(u*rn/60)**2*(15*0.0254)**4:.2f} N')


if __name__ == '__main__':
    rpm_report()
