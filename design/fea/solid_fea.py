"""solid_fea.py — STEP → gmsh 사면체 → scikit-fem 선형 탄성 (P2) 공용 도구.

재료: 출력 PLA 등방 E 3.0 GPa, ν 0.35 (강성). 강도는 층 방향별로 따로 판정 (materials.PLA).
층 방향: 모든 노드·엘보 파트는 z 가 출력 방향 (분할면/밑면을 베드에) → 층 사이 수직 응력 = σzz.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import gmsh
import skfem as fem
from skfem.models.elasticity import linear_elasticity, lame_parameters
from skfem.helpers import dot

try:
    import pypardiso
    def _solve(A, b):
        return pypardiso.spsolve(A.tocsr(), b)
except Exception:  # noqa: BLE001
    import scipy.sparse.linalg as spla
    def _solve(A, b):
        return spla.spsolve(A.tocsc(), b)

from materials import PLA

STEP_DIR = Path(__file__).resolve().parents[2] / "design/cad/out/step"


def mesh_step(name, h=2.0, hmin=0.8):
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
    gmsh.clear()
    gmsh.model.occ.importShapes(str(STEP_DIR / f"{name}.step"))
    gmsh.model.occ.synchronize()
    gmsh.option.setNumber("Mesh.MeshSizeMax", h)
    gmsh.option.setNumber("Mesh.MeshSizeMin", hmin)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 12)
    gmsh.option.setNumber("Mesh.Algorithm3D", 10)
    gmsh.model.mesh.generate(3)
    nt, xyz, _ = gmsh.model.mesh.getNodes()
    xyz = xyz.reshape(-1, 3)
    idx = {int(t): i for i, t in enumerate(nt)}
    et, etags, enodes = gmsh.model.mesh.getElements(3)
    tets = None
    for t_, en in zip(et, enodes):
        if t_ == 4:
            tets = np.array([idx[int(q)] for q in en]).reshape(-1, 4)
    gmsh.finalize()
    used = np.unique(tets)
    remap = -np.ones(len(xyz), int); remap[used] = np.arange(len(used))
    m = fem.MeshTet(xyz[used].T, remap[tets].T)
    return m


class Solid:
    def __init__(self, mesh, E=PLA["E"], nu=PLA["nu"]):
        self.m = mesh
        self.e = fem.ElementVector(fem.ElementTetP2())
        self.ib = fem.Basis(mesh, self.e, intorder=2)
        self.E, self.nu = E, nu
        lam, mu = lame_parameters(E, nu)
        self.lam, self.mu = lam, mu
        self.K = fem.asm(linear_elasticity(lam, mu), self.ib)
        self.f = np.zeros(self.ib.N)
        self.fixed = []
        self.springs = None
        bf = mesh.boundary_facets()
        self.bfac = bf
        self.fmid = mesh.p[:, mesh.facets[:, bf]].mean(axis=1)   # (3, nbf)

    # ------------------------------------------------------------ 면 고르기
    def facets_where(self, fn):
        sel = fn(self.fmid)
        return self.bfac[sel]

    def facet_area(self, facets):
        fb = fem.FacetBasis(self.m, fem.ElementTetP1(), facets=facets)
        @fem.Functional
        def one(w):
            return 1.0 + 0 * w.x[0]
        return one.assemble(fb)

    # ------------------------------------------------------------ 하중
    def add_traction(self, facets, tfun, F_target=None, comp=None):
        """tfun(x, n) → (3, ...) 면 힘 밀도 모양. F_target 이 있으면 comp 방향 (단위 벡터) 합력이 F_target 이 되게 크기 조정."""
        fb = fem.FacetBasis(self.m, self.e, facets=facets, intorder=3)
        @fem.LinearForm
        def L(v, w):
            return dot(tfun(w.x, w.n), v)
        b = L.assemble(fb)
        if F_target is not None:
            c = np.asarray(comp, float)
            R = np.array([b[self.ib.nodal_dofs[i]].sum() + b[self.ib.edge_dofs[i]].sum() for i in range(3)])
            s = F_target / float(np.dot(R, c)) if abs(np.dot(R, c)) > 1e-12 else 0.0
            b *= s
        self.f += b
        return b

    def resultant(self, b):
        return np.array([b[self.ib.nodal_dofs[i]].sum() + b[self.ib.edge_dofs[i]].sum() for i in range(3)])

    def fix(self, facets, comps=(0, 1, 2)):
        dofs = self.ib.get_dofs(facets=facets)
        names = [["u^1", "u^2", "u^3"][c] for c in comps]
        self.fixed.append(np.asarray(dofs.all(names), int))

    def elastic_support(self, facets, k_n, k_t=0.0):
        """면 탄성 지지 (단위 면적당 강성 N/mm³): 법선 k_n, 접선 k_t."""
        fb = fem.FacetBasis(self.m, self.e, facets=facets, intorder=3)
        @fem.BilinearForm
        def S(u, v, w):
            n = w.n
            un = dot(u, n); vn = dot(v, n)
            return k_n * un * vn + k_t * (dot(u, v) - un * vn)
        A = S.assemble(fb)
        self.springs = A if self.springs is None else self.springs + A

    def solve(self):
        K = self.K if self.springs is None else self.K + self.springs
        fx = np.unique(np.concatenate([np.asarray(a, int).ravel() for a in self.fixed if len(a)])) if self.fixed else np.array([], int)
        free = np.setdiff1d(np.arange(self.ib.N), fx)
        u = np.zeros(self.ib.N)
        u[free] = _solve(K[free][:, free], self.f[free])
        self.u = u
        return u

    # ------------------------------------------------------------ 응력 (요소 평균)
    def stress(self, u=None):
        u = self.u if u is None else u
        uh = self.ib.interpolate(u)
        G = uh.grad   # (3, 3, nel, nqp)
        eps = 0.5 * (G + np.transpose(G, (1, 0, 2, 3)))
        tr = eps[0, 0] + eps[1, 1] + eps[2, 2]
        sig = 2 * self.mu * eps
        for i in range(3):
            sig[i, i] += self.lam * tr
        s = sig.mean(axis=3)  # (3,3,nel)
        vm = np.sqrt(0.5 * ((s[0, 0] - s[1, 1]) ** 2 + (s[1, 1] - s[2, 2]) ** 2 + (s[2, 2] - s[0, 0]) ** 2)
                     + 3 * (s[0, 1] ** 2 + s[1, 2] ** 2 + s[0, 2] ** 2))
        S = np.moveaxis(s, 2, 0)
        ev = np.linalg.eigvalsh(S)
        p1 = ev[:, -1]
        # 층 안 (xy 평면) 최대 주응력: 2×2
        sxx, syy, sxy = s[0, 0], s[1, 1], s[0, 1]
        pxy = (sxx + syy) / 2 + np.sqrt(((sxx - syy) / 2) ** 2 + sxy ** 2)
        tauz = np.hypot(s[0, 2], s[1, 2])          # 층 경계면 전단
        cen = self.m.p[:, self.m.t].mean(axis=1)
        vol = self.ib.dx.sum(axis=1) if hasattr(self.ib, "dx") else None
        return {"vm": vm, "p1": p1, "szz": s[2, 2], "pxy": pxy, "tauz": tauz, "cen": cen, "vol": vol, "s": s}

    def disp_at(self, pts):
        """점 위치의 변위 (가까운 꼭짓점 값)."""
        P = self.m.p
        out = []
        ux = self.u[self.ib.nodal_dofs]
        for q in np.atleast_2d(pts):
            i = np.argmin(((P.T - q) ** 2).sum(1))
            out.append(ux[:, i])
        return np.array(out)

    def mean_disp(self, facets, comp):
        """면 위 꼭짓점 변위 평균 (comp 성분)."""
        nodes = np.unique(self.m.facets[:, facets])
        return float(self.u[self.ib.nodal_dofs[comp, nodes]].mean())


def robust_max(val, vol, frac=0.002):
    """특이점 (날카로운 모서리 · 하중 경계) 영향을 줄인 최대: 부피 상위 frac (0.2 %) 를 뺀 값 + 진짜 최대."""
    order = np.argsort(val)[::-1]
    v = vol[order]; c = np.cumsum(v) / v.sum()
    k = np.searchsorted(c, frac)
    return float(val[order[min(k, len(order) - 1)]]), float(val[order[0]])


def plot_surface(sol, field, fname, title, vmax=None, view=(25, -60), cmap="viridis", label="MPa"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    m = sol.m
    bf = sol.bfac
    f2t = m.f2t[0, bf]
    tris = m.p[:, m.facets[:, bf]].transpose(2, 1, 0)   # (nf, 3, 3)
    val = field[f2t]
    vmax = vmax or np.percentile(val, 99.5)
    fig = plt.figure(figsize=(8, 6.5))
    ax = fig.add_subplot(111, projection="3d")
    norm = matplotlib.colors.Normalize(0, vmax)
    pc = Poly3DCollection(tris, facecolors=plt.get_cmap(cmap)(norm(val)), edgecolor="none")
    ax.add_collection3d(pc)
    mn, mx = m.p.min(1), m.p.max(1)
    c = (mn + mx) / 2; r = (mx - mn).max() / 2
    ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
    ax.set_xlabel("x"); ax.set_ylabel("y"); ax.set_zlabel("z")
    ax.view_init(*view)
    sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap); sm.set_array([])
    fig.colorbar(sm, ax=ax, shrink=0.6, label=label)
    ax.set_title(title, fontsize=10)
    fig.tight_layout()
    fig.savefig(fname, dpi=110)
    plt.close(fig)
