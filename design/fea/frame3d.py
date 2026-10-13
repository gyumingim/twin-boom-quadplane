"""frame3d.py — 작은 3D 보(프레임) 유한요소 풀이기 (Euler-Bernoulli 12 DOF, 집중질량, 정적 · 관성 경감 · 시간 적분 + 땅 접촉).

단위: N, mm, t, s.  자유도 순서: 절점마다 (ux, uy, uz, rx, ry, rz).
검증: tests (python frame3d.py) — 외팔보 끝 처짐/응력, 1 자유도 낙하 최대 힘을 손계산과 비교.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla


def tube(D, d, E, G, rho=1.55e-9, name=""):
    A = math.pi / 4 * (D ** 2 - d ** 2)
    I = math.pi / 64 * (D ** 4 - d ** 4)
    return {"A": A, "Iy": I, "Iz": I, "J": 2 * I, "E": E, "G": G, "rho": rho, "D": D, "d": d, "Z": I / (D / 2), "name": name or f"tube {D}/{d}"}


def rod(D, E, G, rho, name=""):
    return tube(D, 0.0, E, G, rho, name or f"rod {D}")


def rigid(scale=1.0):
    # 강체 연결 (E 를 크게). 조건수 때문에 무한대 대신 카본의 약 1e3 배 강성.
    return {"A": 2000.0 * scale, "Iy": 2e5 * scale, "Iz": 2e5 * scale, "J": 4e5 * scale, "E": 2e6, "G": 8e5, "rho": 0.0, "D": 0, "d": 0, "Z": 1e9, "name": "rigid"}


@dataclass
class Model:
    X: list = field(default_factory=list)          # 절점 좌표
    tags: dict = field(default_factory=dict)       # 이름 → 절점 번호
    els: list = field(default_factory=list)        # (n1, n2, sec, vref, group)
    mass: dict = field(default_factory=dict)       # 절점 → 질량 t
    rot_inertia: dict = field(default_factory=dict)  # 절점 → (Ixx, Iyy, Izz) t·mm²
    springs: list = field(default_factory=list)    # (n1, n2|None, dof, k)  None = 땅

    def node(self, x, y, z, tag=None, tol=1e-6):
        p = np.array([x, y, z], float)
        for i, q in enumerate(self.X):
            if np.linalg.norm(q - p) < tol:
                if tag:
                    self.tags[tag] = i
                return i
        self.X.append(p)
        i = len(self.X) - 1
        if tag:
            self.tags[tag] = i
        return i

    def beam(self, n1, n2, sec, group="", vref=None, nseg=1):
        """n1 → n2 를 nseg 개 요소로. 중간 절점 만듦. 요소 번호 목록 반환."""
        p1, p2 = self.X[n1], self.X[n2]
        ids, prev = [], n1
        for k in range(1, nseg + 1):
            nk = n2 if k == nseg else self.node(*(p1 + (p2 - p1) * k / nseg))
            self.els.append((prev, nk, sec, vref, group))
            ids.append(len(self.els) - 1)
            prev = nk
        return ids

    def add_mass(self, n, m_t):
        self.mass[n] = self.mass.get(n, 0.0) + m_t

    @property
    def nn(self):
        return len(self.X)

    # ------------------------------------------------------------------ 요소
    @staticmethod
    def _T(p1, p2, vref):
        ex = p2 - p1
        L = np.linalg.norm(ex)
        ex = ex / L
        v = np.array([0, 0, 1.0]) if vref is None else np.asarray(vref, float)
        if abs(np.dot(v, ex)) > 0.99:
            v = np.array([1.0, 0, 0]) if abs(ex[0]) < 0.9 else np.array([0, 1.0, 0])
        ez = np.cross(ex, v); ez /= np.linalg.norm(ez)
        ey = np.cross(ez, ex)
        R = np.vstack([ex, ey, ez])
        T = np.zeros((12, 12))
        for i in range(4):
            T[3 * i:3 * i + 3, 3 * i:3 * i + 3] = R
        return T, L

    @staticmethod
    def _klocal(sec, L):
        E, G, A, Iy, Iz, J = sec["E"], sec["G"], sec["A"], sec["Iy"], sec["Iz"], sec["J"]
        k = np.zeros((12, 12))
        a = E * A / L
        k[0, 0] = k[6, 6] = a; k[0, 6] = k[6, 0] = -a
        t = G * J / L
        k[3, 3] = k[9, 9] = t; k[3, 9] = k[9, 3] = -t
        # 굽힘 xy 평면 (Iz): uy, rz
        c = E * Iz / L ** 3
        idx = [1, 5, 7, 11]
        kb = c * np.array([[12, 6 * L, -12, 6 * L], [6 * L, 4 * L * L, -6 * L, 2 * L * L],
                           [-12, -6 * L, 12, -6 * L], [6 * L, 2 * L * L, -6 * L, 4 * L * L]])
        for i in range(4):
            for j in range(4):
                k[idx[i], idx[j]] = kb[i, j]
        # 굽힘 xz 평면 (Iy): uz, ry (부호 반대)
        c = E * Iy / L ** 3
        idx = [2, 4, 8, 10]
        kb = c * np.array([[12, -6 * L, -12, -6 * L], [-6 * L, 4 * L * L, 6 * L, 2 * L * L],
                           [-12, 6 * L, 12, 6 * L], [-6 * L, 2 * L * L, 6 * L, 4 * L * L]])
        for i in range(4):
            for j in range(4):
                k[idx[i], idx[j]] = kb[i, j]
        return k

    def assemble(self):
        n = 6 * self.nn
        rows, cols, vals = [], [], []
        self._cache = []
        for (a, b, sec, vref, grp) in self.els:
            T, L = self._T(self.X[a], self.X[b], vref)
            kl = self._klocal(sec, L)
            kg = T.T @ kl @ T
            dofs = np.r_[6 * a:6 * a + 6, 6 * b:6 * b + 6]
            rows.append(np.repeat(dofs, 12)); cols.append(np.tile(dofs, 12)); vals.append(kg.ravel())
            self._cache.append((T, kl, L, dofs))
        for (a, b, dof, k) in self.springs:
            if b is None:
                rows.append([6 * a + dof]); cols.append([6 * a + dof]); vals.append([k])
            else:
                i, j = 6 * a + dof, 6 * b + dof
                rows.append([i, i, j, j]); cols.append([i, j, i, j]); vals.append([k, -k, -k, k])
        K = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n))
        m = np.zeros(n)
        # 요소 자체 질량 (튜브) 을 양 끝 절점에 반씩
        for (a, b, sec, vref, grp), (T, kl, L, dofs) in zip(self.els, self._cache):
            me = sec["rho"] * sec["A"] * L
            for nd in (a, b):
                m[6 * nd:6 * nd + 3] += me / 2
        for nd, mt in self.mass.items():
            m[6 * nd:6 * nd + 3] += mt
        m[0::6] += 1e-9; m[1::6] += 1e-9; m[2::6] += 1e-9   # 질량 없는 절점 (수치 안정, 1 mg)
        # 회전 관성: 작은 값(수치 안정) + 지정 값
        for nd in range(self.nn):
            m[6 * nd + 3:6 * nd + 6] += 1e-9 + 1e-3 * m[6 * nd] * 25.0
        for nd, (ix, iy, iz) in self.rot_inertia.items():
            m[6 * nd + 3] += ix; m[6 * nd + 4] += iy; m[6 * nd + 5] += iz
        self.K, self.m = K, m
        return K, m

    def total_mass(self):
        return self.m[0::6].sum()

    def cg(self):
        mx = self.m[0::6]
        return (np.array(self.X) * mx[:, None]).sum(0) / mx.sum()

    # ------------------------------------------------------------------ 풀이
    def solve_static(self, F, fixed_dofs, K=None):
        K = self.K if K is None else K
        n = K.shape[0]
        free = np.setdiff1d(np.arange(n), fixed_dofs)
        u = np.zeros(n)
        Kff = K[free][:, free].tocsc()
        u[free] = spla.spsolve(Kff, F[free])
        R = K @ u - F
        return u, R

    def element_forces(self, u):
        """요소 국소 끝 힘 (12) → 요소마다 dict: N, Vy, Vz, T, My, Mz (양 끝 중 큰 굽힘)."""
        out = []
        for (a, b, sec, vref, grp), (T, kl, L, dofs) in zip(self.els, self._cache):
            fl = kl @ (T @ u[dofs])
            N = -fl[0]
            Tq = -fl[3]
            M1 = math.hypot(fl[4], fl[5]); M2 = math.hypot(fl[10], fl[11])
            out.append({"N": N, "T": Tq, "M1": M1, "M2": M2, "Mmax": max(M1, M2), "V": math.hypot(fl[1], fl[2]),
                        "fl": fl})
        return out

    def force_matrix(self):
        """요소 국소 끝 힘 = B @ u (희소). 요소 단면 성질 배열도 같이."""
        rows, cols, vals = [], [], []
        for e, (T, kl, L, dofs) in enumerate(self._cache):
            Bm = kl @ T
            rows.append(np.repeat(np.arange(12 * e, 12 * e + 12), 12)); cols.append(np.tile(dofs, 12)); vals.append(Bm.ravel())
        self.B = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(12 * len(self.els), 6 * self.nn))
        self.secA = np.array([s[2]["A"] for s in self.els]); self.secZ = np.array([s[2]["Z"] for s in self.els])
        self.secRJ = np.array([(s[2]["D"] / 2) / s[2]["J"] if s[2]["J"] > 0 else 0 for s in self.els])
        self.grp = np.array([s[4] for s in self.els])
        return self.B

    def fast_stress(self, u):
        fl = (self.B @ u).reshape(-1, 12)
        N = -fl[:, 0]; Tq = -fl[:, 3]
        M1 = np.hypot(fl[:, 4], fl[:, 5]); M2 = np.hypot(fl[:, 10], fl[:, 11])
        M = np.maximum(M1, M2)
        sig = np.abs(N) / self.secA + M / self.secZ
        tau = np.abs(Tq) * self.secRJ
        return {"N": N, "T": Tq, "M": M, "M1": M1, "M2": M2, "sig": sig, "tau": tau, "fl": fl}

    def stresses(self, u, groups=None):
        ef = self.element_forces(u)
        res = []
        for e, (a, b, sec, vref, grp) in zip(ef, self.els):
            if groups and grp not in groups:
                continue
            if sec["name"] == "rigid":
                continue
            sig = abs(e["N"]) / sec["A"] + e["Mmax"] / sec["Z"]
            tau = abs(e["T"]) * (sec["D"] / 2) / sec["J"] if sec["J"] > 0 else 0
            res.append({"grp": grp, "a": a, "b": b, "sig": sig, "sig_b": e["Mmax"] / sec["Z"], "tau": tau, "N": e["N"], "M": e["Mmax"], "T": e["T"],
                        "xa": self.X[a].tolist(), "xb": self.X[b].tolist()})
        return res


# ====================================================================== 시간 적분 (HHT-α) + 땅 접촉
def drop_sim(model: Model, feet: list[int], z_ground_gap: dict, v0, g=9810.0, t_end=0.08, dt=2e-5,
             k_contact=5000.0, c_contact=0.0, friction="stick", mu_ext=None, alpha=-0.05, damp_zeta=0.02, f_damp=15.0,
             record_every=5, extra_force=None, monitor=None, mu_s=0.5):
    """모든 절점 초기 속도 v0 (3,), 처음 변형 0 (자유낙하 상태 = 내부력 0). 중력 g (−z).
    feet: 접촉 절점, z_ground_gap: foot → 시작 시 땅까지 틈 (mm, ≥ 0).
    friction: 'stick' (닿은 뒤 x·y 를 그 자리에 스프링으로 붙임, k 같은 값) | 'free' (미끄럼 0)
              | 'coulomb' (stick 과 같되 옆 힘 > mu_s·N 이면 붙은 점을 끌고 감 = 미끄럼, 한 단계 늦은 갱신).
    mu_ext: (fx, fy) — 접촉 수직력 × 이 값을 x·y 로 더함 (옆으로 미끄러지는 착지, 운동 마찰).
    Rayleigh 강성 비례 감쇠: f_damp Hz 에서 damp_zeta.
    반환: 시간 이력 (발 수직력, 최대 응력 등) 과 '최대 순간' 변위."""
    K, m = model.K, model.m
    n = K.shape[0]
    M = sp.diags(m)
    beta_r = 2 * damp_zeta / (2 * math.pi * f_damp)
    C = beta_r * K
    a_ = alpha
    gamma = 0.5 - a_; beta = 0.25 * (1 - a_) ** 2
    u = np.zeros(n); v = np.zeros(n)
    for i in range(model.nn):
        v[6 * i:6 * i + 3] = v0
    Fg = np.zeros(n); Fg[2::6] = -m[2::6] * g
    # 접촉 상태
    active = {f: False for f in feet}
    anchor = {f: None for f in feet}
    gap0 = dict(z_ground_gap)

    def contact_K(act):
        rows, cols, vals = [], [], []
        for f, on in act.items():
            if on:
                rows.append(6 * f + 2); cols.append(6 * f + 2); vals.append(k_contact)
            if friction in ("stick", "coulomb") and anchor[f] is not None:
                # 붙은 뒤에는 x·y 를 계속 붙여 둠 (잠깐 튀어 오를 때 다시 붙이며 생기는 떨림 방지)
                for d in (0, 1):
                    rows.append(6 * f + d); cols.append(6 * f + d); vals.append(k_contact)
        if not rows:
            return sp.csr_matrix((n, n))
        return sp.csr_matrix((vals, (rows, cols)), shape=(n, n))

    a = (Fg - K @ u - C @ v) / m
    hist = {"t": [], "N": {f: [] for f in feet}, "u": []}
    peak = {"Nsum": -1, "t": 0, "u": None}
    Kc = contact_K(active)
    changed = False
    _lu = {}
    def build(Kc):
        key = (tuple(sorted(f for f, on in active.items() if on)), tuple(sorted(f for f in feet if anchor[f] is not None)))
        if key not in _lu:
            Keff = (M / (beta * dt * dt) + (1 + a_) * gamma / (beta * dt) * C + (1 + a_) * (K + Kc)).tocsc()
            _lu[key] = spla.splu(Keff)
        return _lu[key]
    lu = build(Kc)
    t = 0.0
    step = 0
    Fext_prev = Fg.copy()
    Kc_prev = Kc
    while t < t_end - 1e-12:
        for it in range(6):
            Kc = contact_K(active)
            # 접촉 힘 상수항: k·(−gap) (z), stick 은 anchor 로
            Fc = np.zeros(n)
            for f, on in active.items():
                if on:
                    Fc[6 * f + 2] += -k_contact * gap0[f]
                if friction in ("stick", "coulomb") and anchor[f] is not None:
                    Fc[6 * f + 0] += k_contact * anchor[f][0]
                    Fc[6 * f + 1] += k_contact * anchor[f][1]
            Fext = Fg + Fc
            if extra_force is not None:
                Fext = Fext + extra_force(t + dt)
            if mu_ext is not None:
                # 지난 단계 수직력 비례
                for f, on in active.items():
                    if on:
                        Nf = max(0.0, -k_contact * (u[6 * f + 2] + gap0[f]))
                        Fext[6 * f + 0] += mu_ext[0] * Nf
                        Fext[6 * f + 1] += mu_ext[1] * Nf
            lu = build(Kc)
            # HHT-α: M a1 + (1+α)(C v1 + (K+Kc) u1) − α(C v0 + (K+Kc0) u0) = (1+α) F1 − α F0
            up = u + dt * v + dt * dt * (0.5 - beta) * a
            vp = v + dt * (1 - gamma) * a
            rhs = ((1 + a_) * Fext - a_ * Fext_prev + a_ * (C @ v + (K + Kc_prev) @ u)
                   + M @ (up / (beta * dt * dt)) + (1 + a_) * C @ (gamma / (beta * dt) * up - vp))
            u1 = lu.solve(rhs)
            # 접촉 상태 갱신
            changed = False
            new = dict(active)
            for f in feet:
                pen = -(u1[6 * f + 2] + gap0[f])
                Nf = k_contact * pen
                if not active[f] and pen > 0:
                    new[f] = True; changed = True
                    if anchor[f] is None:
                        anchor[f] = (u[6 * f + 0], u[6 * f + 1])
                elif active[f] and Nf < 0:
                    new[f] = False; changed = True
            active = new
            if not changed:
                break
        a1 = (u1 - up) / (beta * dt * dt)
        v1 = vp + gamma * dt * a1
        u, v, a = u1, v1, a1
        Fext_prev = Fext
        Kc_prev = contact_K(active)
        t += dt; step += 1
        Ns = {f: (k_contact * max(0.0, -(u[6 * f + 2] + gap0[f])) if active[f] else 0.0) for f in feet}
        if friction == "coulomb":
            for f in feet:
                if anchor[f] is None:
                    continue
                dx = np.array([anchor[f][0] - u[6 * f], anchor[f][1] - u[6 * f + 1]])
                fh = k_contact * np.linalg.norm(dx)
                lim = mu_s * Ns[f]
                if fh > lim:
                    sc = lim / fh if fh > 0 else 0.0
                    anchor[f] = (u[6 * f] + dx[0] * sc, u[6 * f + 1] + dx[1] * sc)
        if step % record_every == 0:
            if monitor is not None:
                monitor(t, u, Ns)
            hist["t"].append(t)
            for f in feet:
                hist["N"][f].append(Ns[f])
        yield_now = sum(Ns.values())
        if yield_now > peak["Nsum"]:
            peak = {"Nsum": yield_now, "t": t, "u": u.copy(), "N": Ns}
        hist.setdefault("snap", [])
        if step % (record_every * 4) == 0:
            hist["snap"].append((t, u.copy(), Ns))
    return hist, peak


# ====================================================================== 자체 점검
def _selftest():
    E, G = 70000.0, 4600.0
    s = tube(25, 23, E, G)
    md = Model()
    a = md.node(0, 0, 0); b = md.node(447, 0, 0)
    md.beam(a, b, s, nseg=10)
    md.assemble()
    F = np.zeros(6 * md.nn); F[6 * b + 2] = 131.0
    u, R = md.solve_static(F, np.arange(6))
    d_ana = 131 * 447 ** 3 / (3 * E * s["Iy"])
    st = md.stresses(u)
    smax = max(r["sig"] for r in st)
    print(f"외팔보 끝 처짐 {u[6 * b + 2]:.3f} (해석 {d_ana:.3f}), 뿌리 응력 {smax:.1f} (해석 {131 * 447 / s['Z']:.1f})")
    # 1 자유도 낙하: 강체 질량 8.9 kg 을 스프링 k (=외팔보 4개 등가) 로
    # 1 자유도 낙하: 질량 8.9 kg + 선형 스프링 k → F_max = m g + sqrt((m g)^2 + 2 k E)
    md2 = Model()
    n0 = md2.node(0, 0, 0); n1 = md2.node(0, 0, -100)
    k = 64.4
    sec = {"A": k * 100 / 1e5, "Iy": 1e3, "Iz": 1e3, "J": 1e3, "E": 1e5, "G": 1e5, "rho": 0, "D": 1, "d": 0, "Z": 1, "name": "spring"}
    md2.beam(n0, n1, sec)
    md2.add_mass(n0, 8.9e-3)
    md2.springs += [(n0, None, d, 1e4) for d in (0, 1, 3, 4, 5)] + [(n1, None, d, 1e4) for d in (3, 4, 5)]
    md2.assemble()
    hist, peak = drop_sim(md2, [n1], {n1: 0.0}, np.array([0, 0, -1500.0]), k_contact=1e5, t_end=0.06, dt=1e-5, damp_zeta=0.0, alpha=0.0)
    mg = 8.9 * 9.81; Ek = 0.5 * 8.9e-3 * 1500 ** 2
    F_ana = mg + math.sqrt(mg ** 2 + 2 * k * Ek)
    print(f"1 자유도 낙하 최대 힘 {peak['Nsum']:.1f} N (해석 {F_ana:.1f} N)")
    return abs(u[6 * b + 2] / d_ana - 1) < 0.01 and abs(peak["Nsum"] / F_ana - 1) < 0.03


if __name__ == "__main__":
    _selftest()
