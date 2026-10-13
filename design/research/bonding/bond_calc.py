"""bond_calc.py — 동체 조각 접착 겹침 이음 계산 (rev3.8, CR-B1)  [조사·해석 담당, 읽기 전용 계산]

실행:  python -X utf8 design/research/bonding/bond_calc.py      → 같은 폴더 bond_calc.json
입력:  design/cad/geom.py (b=2050 단면, 없으면 아래 고정값), design/cad/out/mass_cg.json (질량·위치)
내용:
  1. 이음 3곳(x 207.1 / 414.2 / 650.7) 단면 성질 (얇은 벽 둥근 사각형, 외피 0.45)
  2. 이음에 걸리는 하중: 앞(또는 뒤) 질량 × 하중배수 n → 전단 V, 굽힘 M → 외피 축 흐름 q = σ·t (N/mm)
  3. Volkersen 탄성 전단 지연: 끝 응력 집중, 특성 길이 1/ω, 틈·슬리브 두께 영향
  4. 탄성-완전소성 전단 지연 (Hart-Smith 방식, 수치 사격법): 겹침 길이 L 별 이음 능력 P(L) [N/mm 둘레]
  5. 출력 공차 몬테카를로: 틈 0.10/0.15/0.20 에서 간섭(틈 < 0.02) · 굶주림(틈 > 0.35) 둘레 비율
  6. 슬리브·접착제 무게 vs L
모든 재료값은 '추정'(출처는 BOND_DESIGN.md). 측정값 아님.
"""
import json, math, os, sys, random, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CAD = os.path.join(ROOT, "design", "cad")

# ---------------------------------------------------------------- 재료 (추정)
E_PLA = 3000.0          # MPa, FEA_REPORT.md 재료표 (등방 3.0 GPa)
UTS_Z = 31.0            # MPa 층 사이 인장 (CNC Kitchen, FEA_REPORT.md) — 동체는 x 를 세워 출력하므로 축 방향 = 층 사이
ALLOW_Z = 12.0          # MPa 층 사이 인장 설계 허용 (FEA_REPORT.md)
RHO_PLA = 1.24e-3       # g/mm3
RHO_EPOXY = 1.15e-3     # g/mm3
T_SKIN = 0.45           # 외피 (parts_fus_shell.SKIN_T)
T_SLEEVE = 1.2          # 계획서 BOND_T

# 접착제: G [MPa], tau_p [MPa] (PLA 계면 포함 유효 전단 항복, 추정), gamma_f (전단 파단 변형률, 추정), 쓸 수 있는 틈 [mm]
ADH = {
    "epoxy30":  dict(name="2액 에폭시 30분형 (인성형)", E=1900.0, nu=0.38, tau_p=6.0, gamma_f=0.10, gap_ok=(0.05, 0.5)),
    "epoxy5":   dict(name="2액 에폭시 5분형",           E=2000.0, nu=0.38, tau_p=6.0, gamma_f=0.04, gap_ok=(0.05, 0.5)),
    "ca_thin":  dict(name="CA 순간접착제 (묽은형)",       E=1500.0, nu=0.40, tau_p=8.0, gamma_f=0.02, gap_ok=(0.0, 0.10)),
    "ca_gel":   dict(name="CA 젤형",                      E=1500.0, nu=0.40, tau_p=7.0, gamma_f=0.02, gap_ok=(0.0, 0.25)),
    "pu_foam":  dict(name="PU 발포형 (Gorilla 류)",      E=300.0,  nu=0.45, tau_p=2.0, gamma_f=0.30, gap_ok=(0.0, 0.3)),
    "mma":      dict(name="구조용 아크릴 MMA (DP8005 류)", E=800.0, nu=0.40, tau_p=8.0, gamma_f=0.30, gap_ok=(0.1, 1.0)),
}
for a in ADH.values():
    a["G"] = a["E"] / (2 * (1 + a["nu"]))


# ---------------------------------------------------------------- 1. 단면
def joint_sections():
    fixed = {207.1: dict(w=75.0, zt=68.60, zb=-71.0, rc=44.53),
             414.2: dict(w=75.0, zt=69.0, zb=-71.0, rc=42.0),
             650.7: dict(w=56.26, zt=68.88, zb=-38.53, rc=35.92)}
    src = "고정값 (geom 불러오기 실패)"
    try:
        sys.path.insert(0, CAD)
        import geom  # noqa
        g = geom.load(b=2050)
        out = {}
        for x in fixed:
            f = g.fus_at(x)
            out[x] = dict(w=float(f.w), zt=float(f.zt), zb=float(f.zb), rc=float(f.rc))
        fixed, src = out, "geom.load(b=2050).fus_at(x)"
    except Exception as e:  # noqa
        src += f" ({e})"
    return fixed, src


def ring_points(s, inset, step=0.5, z_cut=None):
    """둥근 사각형 (반폭 w, zt..zb, 모서리 rc) 을 inset 만큼 안쪽으로 줄인 둘레 점 (y, z).
    위 가운데 (0, zt) 에서 시작해 시계 방향으로 돈다. z_cut 이면 z <= z_cut 인 이어진 구간만 (열린 U)."""
    w, zt, zb = s["w"] - inset, s["zt"] - inset, s["zb"] + inset
    rc = max(0.5, s["rc"] - inset)
    ey, zT, zB = w - rc, zt - rc, zb + rc
    path = []
    def line(p, q):
        n = max(1, int(math.hypot(q[0] - p[0], q[1] - p[1]) / step))
        for i in range(n):
            path.append((p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n))
    def arc(cy, cz, a0, a1):
        n = max(2, int(abs(a1 - a0) * rc / step))
        for i in range(n):
            a = a0 + (a1 - a0) * i / n
            path.append((cy + rc * math.cos(a), cz + rc * math.sin(a)))
    line((0, zt), (ey, zt)); arc(ey, zT, math.pi / 2, 0)
    line((w, zT), (w, zB)); arc(ey, zB, 0, -math.pi / 2)
    line((ey, zb), (-ey, zb)); arc(-ey, zB, -math.pi / 2, -math.pi)
    line((-w, zB), (-w, zT)); arc(-ey, zT, math.pi, math.pi / 2)
    line((-ey, zt), (0, zt))
    if z_cut is not None:
        path = [p for p in path if p[1] <= z_cut]
    return path


def thin_wall_props(pts, t, closed=True):
    """길이 가중 얇은 벽 성질: 둘레 S, 도심 z, I_yy (수평축 굽힘), 끝 거리 c"""
    segs = []
    m = len(pts)
    rng = range(m) if closed else range(m - 1)
    for i in rng:
        a, b = pts[i], pts[(i + 1) % m]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        segs.append((L, (a[1] + b[1]) / 2, (a[0] + b[0]) / 2))
    S = sum(L for L, _, _ in segs)
    zc = sum(L * z for L, z, _ in segs) / S
    I = sum(t * L * (z - zc) ** 2 for L, z, _ in segs)
    Iz = sum(t * L * y ** 2 for L, _, y in segs)
    c = max(abs(z - zc) for _, z, _ in segs)
    cy = max(abs(y) for _, _, y in segs)
    return dict(S=S, zc=zc, I=I, Iz=Iz, c=c, cy=cy)


# ---------------------------------------------------------------- 2. 하중
def joint_loads(sections):
    mpath = os.path.join(CAD, "out", "mass_cg.json")
    m = json.load(open(mpath, encoding="utf-8"))
    items = [r for r in m["items"] if abs(r["y"]) < 130]
    bat = m["battery"]
    slide = (bat["x_center_range"][1] - bat["x_center_range"][0]) / 2
    # CR-E1: 폰(S24 167 g + 케이스 [확인 필요] 약 30 g) + STM32H7 보드 + 수신기 등이 해치 밑으로 옴 (추정 300 g, x 280)
    extra_fwd = [dict(name="CR-E1 해치 밑 전자장비 (폰·STM32·수신기 등, 추정)", mass_g=300.0, x=280.0)]
    moved = "FC·GPS·수신기"   # x 486 의 FC 묶음은 해치 밑으로 옮김 → 위 300 g 에 포함으로 보고 뺌
    res = {}
    for xj in sections:
        if xj < 600:
            side = "fwd"
            sel = [r for r in items if r["x"] < xj and moved not in r["name"]]
            sel = [dict(name=r["name"], mass_g=r["mass_g"], x=r["x"]) for r in sel]
            sel += extra_fwd
            if xj < 300:   # x 207: 배터리는 이음을 가로지름 → 앞으로 다 밀었을 때 이음 앞 몫만 (보수: 그 몫이 코 1 에 얹힘)
                sel = [r for r in sel if not r["name"].startswith("배터리")]
                xc = bat["x_center_range"][0]                 # 가장 앞 중심 (223.5)
                x_front = xc - bat["len"] / 2
                frac = max(0.0, (xj - x_front) / bat["len"])
                sel.append(dict(name=f"배터리 중 이음 앞 몫 {frac:.2f} (가장 앞 위치)", mass_g=bat["mass_g"] * frac, x=(x_front + xj) / 2))
                sel = [r for r in sel if r["x"] < xj]          # CR-E1 장비 (x 280 가정) 은 이음 뒤 → 빠짐
            else:          # x 414: 배터리를 가장 앞으로 민 경우 (팔이 가장 김)
                for r in sel:
                    if r["name"].startswith("배터리"):
                        r["x"] = bat["x_center_range"][0]
            arm = lambda r: xj - r["x"]
        else:
            side = "aft"
            sel = [dict(name=r["name"], mass_g=r["mass_g"], x=r["x"]) for r in items if xj - 1 < r["x"] < 1000]
            arm = lambda r: r["x"] - xj
        Wg = sum(r["mass_g"] for r in sel)
        Mg = sum(r["mass_g"] * arm(r) for r in sel)      # g·mm
        res[xj] = dict(side=side, mass_g=round(Wg, 1), moment_gmm=round(Mg), items=[(r["name"][:40], round(r["mass_g"], 1), round(r["x"])) for r in sel])
    return res, mpath


# ---------------------------------------------------------------- 3·4. 전단 지연
def shear_lag(P, L, eta, ad, t1=T_SKIN, t2=T_SLEEVE, E1=E_PLA, E2=E_PLA, n=800, plastic=True):
    """겹침 [0, L]. x=0: 슬리브 쪽 분할면 (외피 R 끝 N1=0, 슬리브 N2=P), x=L: 슬리브 끝 (N1=P, N2=0).
    δ = u1 - u2 (미끄럼), δ'' = (k1 + k2)·τ(δ/η),  δ'(0) = -P·k2,  δ'(L) = P·k1  (k = 1/(E t)).
    유한차분 + 뉴턴 (탄성-완전소성 τ). 돌려줌: (최대 |γ|, τ 분포 [MPa] 리스트)"""
    import numpy as np
    from scipy.linalg import solve_banded
    k1, k2 = 1 / (E1 * t1), 1 / (E2 * t2)
    c = k1 + k2
    G, tp = ad["G"], ad["tau_p"]
    h = L / n
    m = n + 1
    d = np.zeros(m)
    dl, dr = -P * k2, P * k1

    def tau(dd):
        g = dd / eta
        if not plastic:
            return G * g, np.full_like(g, G / eta)
        t = np.clip(G * g, -tp, tp)
        dt = np.where(np.abs(G * g) < tp, G / eta, 0.0)
        return t, dt

    for it in range(200):
        t, dt = tau(d)
        F = np.empty(m)
        F[1:-1] = (d[:-2] - 2 * d[1:-1] + d[2:]) / h**2 - c * t[1:-1]
        F[0] = (2 * d[1] - 2 * d[0] - 2 * h * dl) / h**2 - c * t[0]
        F[-1] = (2 * d[-2] - 2 * d[-1] + 2 * h * dr) / h**2 - c * t[-1]
        ab = np.zeros((3, m))
        ab[1, :] = -2 / h**2 - c * dt
        ab[0, 1:] = 1 / h**2
        ab[2, :-1] = 1 / h**2
        ab[0, 1] = 2 / h**2
        ab[2, -2] = 2 / h**2
        # 소성 구간만 있을 때 특이 → 아주 작은 기울기 추가
        ab[1, :] -= 1e-9
        step = solve_banded((1, 1), ab, -F)
        d += step
        if np.max(np.abs(step)) < 1e-12:
            break
    t, _ = tau(d)
    # 평형 확인: ∫τ dx = P (소성 한계 tp·L 보다 P 가 크면 풀 수 없음 → γ 큰 값)
    integ = float(np.trapezoid(t, dx=h))
    if abs(integ - P) > 1e-3 * max(1.0, P):
        return 1e9, list(t)
    return float(np.max(np.abs(d)) / eta), list(t)


def capacity(L, eta, ad, **kw):
    """γ_max = γ_f 이 되는 P [N/mm 둘레] (이분법)"""
    lo, hi = 0.0, 200.0
    for _ in range(40):
        P = (lo + hi) / 2
        g, _ = shear_lag(P, L, eta, ad, n=400, **kw)
        if g > ad["gamma_f"]:
            hi = P
        else:
            lo = P
    return lo


def volkersen(L, eta, ad, t1=T_SKIN, t2=T_SLEEVE):
    """탄성 Volkersen: ω, 끝 응력 집중 τmax/τavg"""
    G = ad["G"]
    w = math.sqrt(G / eta * (1 / (E_PLA * t1) + 1 / (E_PLA * t2)))
    gmax, taus = shear_lag(1.0, L, eta, ad, t1=t1, t2=t2, plastic=False)
    tmax = max(abs(t) for t in taus)
    return dict(omega=w, len_char=1 / w, tau_max_per_P=tmax, tau_avg_per_P=1 / L, Kt=tmax * L,
                tau_end0=abs(taus[0]), tau_endL=abs(taus[-1]))


# ---------------------------------------------------------------- 5. 공차
def tolerance_mc(gap_nom, sig=0.07, seam=0.15, seam_frac=0.02, warp_amp=0.10, N=20000, seed=1):
    """둘레 한 점의 실제 틈 = 공칭 + 슬리브 바깥 오차 + 외피 안쪽 오차 + 휨(저주파) + 이음매(z-seam) 혹.
    sig: 두 면 합친 표준편차 (추정, FDM ±0.15~0.3 표기의 1σ 근사), warp_amp: 단면 휨 진폭 (추정)"""
    rnd = random.Random(seed)
    inter = starve = 0
    for i in range(N):
        g = gap_nom + rnd.gauss(0, sig) + warp_amp * math.sin(2 * math.pi * rnd.random())
        if rnd.random() < seam_frac:
            g -= seam
        if g < 0.02:
            inter += 1
        if g > 0.35:
            starve += 1
    return dict(gap=gap_nom, sigma=sig, warp=warp_amp, interference_frac=round(inter / N, 3), starved_frac=round(starve / N, 3))


# ---------------------------------------------------------------- main
def main():
    secs, ssrc = joint_sections()
    props = {}
    for x, s in secs.items():
        if x < 300:   # x 207: 띠는 U (윗끝 z 18.25), 위는 해치 → U 만
            pts = ring_points(s, 0.0, z_cut=18.25)
            pr = thin_wall_props(pts, T_SKIN, closed=False)
        else:
            pr = thin_wall_props(ring_points(s, 0.0), T_SKIN)
        props[x] = {k: round(v, 1) for k, v in pr.items()}

    loads, mpath = joint_loads(secs)
    g0 = 9.81e-3   # N/g
    cases = {"설계 착지 6 g (4 g × 1.5)": 6.0, "단단한 착지 추정 10 g": 10.0}
    demand = {}
    for x in secs:
        p, ld = props[x], loads[x]
        d = {}
        for cn, n in cases.items():
            V = ld["mass_g"] * g0 * n
            M = ld["moment_gmm"] * g0 * n          # N·mm
            sig = M * p["c"] / p["I"]               # MPa, 외피 끝 섬유
            q_ax = sig * T_SKIN                     # N/mm 둘레 (축 방향 흐름)
            q_sh = V / (2 * (secs[x]["zt"] - secs[x]["zb"]))   # 옆벽 전단 흐름 근사
            d[cn] = dict(V_N=round(V, 1), M_Nm=round(M / 1000, 2), sigma_skin_MPa=round(sig, 2),
                         q_axial_Nmm=round(q_ax, 2), q_shear_Nmm=round(q_sh, 2),
                         q_total_Nmm=round(math.hypot(q_ax, q_sh), 2))
        demand[x] = d

    skin_cap = dict(UTS=round(UTS_Z * T_SKIN, 2), allow=round(ALLOW_Z * T_SKIN, 2), sleeve_UTS=round(UTS_Z * T_SLEEVE, 2))

    # Volkersen 탄성
    volk = {}
    for gap in (0.10, 0.15, 0.20):
        for ts in (0.8, 1.2, 1.6):
            v = volkersen(12.0, gap, ADH["epoxy30"], t2=ts)
            volk[f"gap{gap:.2f}_ts{ts}"] = {k: round(val, 4) for k, val in v.items()}

    # 탄소성 능력 vs L
    Ls = [3, 4, 5, 6, 8, 10, 12, 15, 20]
    cap = {}
    for key, ad in ADH.items():
        eta = 0.15 if key not in ("ca_thin", "ca_gel") else 0.05
        cap[key] = dict(name=ad["name"], eta=eta, P=[round(capacity(L, eta, ad), 2) for L in Ls])
    cap_gap = {}
    for gap in (0.05, 0.10, 0.15, 0.20, 0.30):
        cap_gap[f"{gap:.2f}"] = [round(capacity(L, gap, ADH["epoxy30"]), 2) for L in Ls]
    cap_ts = {}
    for ts in (0.8, 1.2, 1.6):
        cap_ts[str(ts)] = [round(capacity(L, 0.15, ADH["epoxy30"], t2=ts), 2) for L in Ls]
    # 포화 길이: 능력이 L=20 값의 95 % 에 닿는 최소 L
    def sat(row):
        top = row[-1]
        for L, p in zip(Ls, row):
            if p >= 0.95 * top:
                return L
        return None
    sat_len = {k: sat(v["P"]) for k, v in cap.items()}
    # 공백 (부분 젖음) 감안: 끝에서부터 빈 곳이 있으면 유효 L 이 줄어듦 → 필요 L = 포화 L + 빈 곳 여유
    tol = [tolerance_mc(gp, sig=s) for gp in (0.10, 0.15, 0.20) for s in (0.05, 0.07, 0.10)]

    # 무게 vs L (sleeve.json 부피에서 mm 당 기울기, 계획서 렌즈 몫 빼기 전 값)
    sleeve_mm3_per_mm = {"x414": (8806.2 - 7302.6) / 2, "x651": (6363.7 - 5251.5) / 2, "x207_U(2쪽)": (8249.7 - 6874.8) / 2}
    g_per_mm = sum(sleeve_mm3_per_mm.values()) * RHO_PLA
    bond_area_L12 = 19500.0   # mm2 (계획서 C-6 추정, 3곳 합)
    epoxy_g = {f"{gp:.2f}": round(bond_area_L12 * gp * RHO_EPOXY, 2) for gp in (0.10, 0.15, 0.20)}

    # 설계 하중에서 탄성 끝 응력 (에폭시 30분, 틈 0.15, 슬리브 1.2, L 12)
    kt = volk["gap0.15_ts1.2"]
    peak = {str(x): {cn: dict(tau_avg=round(v["q_total_Nmm"] / 12.0, 3), tau_peak=round(v["q_total_Nmm"] * kt["tau_max_per_P"], 2))
                     for cn, v in demand[x].items()} for x in secs}
    # 경험식 검토: 문헌 평균 겹침 전단 강도 τ̄ × L × 결함 몫 (1 - f) ≥ 외피 UTS 흐름 (이음이 외피보다 약하지 않게)
    emp = {}
    for tbar in (1.8, 2.0, 3.0, 4.0):
        for f in (0.0, 0.3):
            emp[f"tau{tbar}_defect{f}"] = round(skin_cap["UTS"] / (tbar * (1 - f)), 1)

    out = dict(
        time=datetime.datetime.now().isoformat(timespec="seconds"),
        inputs=dict(geom=ssrc, mass=os.path.relpath(mpath, ROOT), E_PLA=E_PLA, UTS_Z=UTS_Z, ALLOW_Z=ALLOW_Z,
                    T_SKIN=T_SKIN, T_SLEEVE=T_SLEEVE, adhesives={k: {kk: (round(vv, 4) if isinstance(vv, float) else vv) for kk, vv in v.items()} for k, v in ADH.items()},
                    note="재료·접착제 값은 추정 (BOND_DESIGN.md 출처). 측정 아님."),
        sections={str(k): dict(secs[k], **props[k]) for k in secs},
        loads={str(k): v for k, v in loads.items()},
        demand={str(k): v for k, v in demand.items()},
        skin_capacity_Nmm=skin_cap,
        volkersen_L12=volk,
        capacity_vs_L=dict(L=Ls, by_adhesive=cap, epoxy30_by_gap=cap_gap, epoxy30_by_sleeve_t=cap_ts, saturation_L95=sat_len),
        tolerance_mc=tol,
        tau_at_demand_L12=peak,
        L_required_empirical_mm=dict(rule="L ≥ (외피 UTS 흐름 13.95 N/mm) / (τ̄ · (1 − 결함 몫))", values=emp),
        weight=dict(sleeve_mm3_per_mm_L=sleeve_mm3_per_mm, printed_g_per_mm_L=round(g_per_mm, 2),
                    epoxy_fill_g_L12=epoxy_g, note="접착제 실제 무게는 넘침·흘림 ×2~3 (계획서 C-6 8 g)"),
    )
    with open(os.path.join(HERE, "bond_calc.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    # 요약 출력
    print("단면:", {k: (v["S"], v["I"], v["c"]) for k, v in props.items()})
    for x in secs:
        print(x, loads[x]["mass_g"], "g", loads[x]["moment_gmm"], "g·mm", demand[x])
    print("외피 능력 N/mm:", skin_cap)
    print("Volkersen L12:", {k: (v["len_char"], v["Kt"]) for k, v in volk.items()})
    print("L:", Ls)
    for k, v in cap.items():
        print(f"  {k:8s} η{v['eta']}: {v['P']}  포화 L95 = {sat_len[k]}")
    print("에폭시30 틈별:", cap_gap)
    print("에폭시30 슬리브 두께별:", cap_ts)
    for t in tol:
        print("  공차", t)
    print("설계 하중 끝 응력:", peak)
    print("경험식 필요 L:", emp)
    print("무게 g/mm L:", round(g_per_mm, 2), "에폭시 채움 g:", epoxy_g)


if __name__ == "__main__":
    main()
