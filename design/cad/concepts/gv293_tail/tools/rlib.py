"""rlib.py — CPU 음영 렌더 (matplotlib PolyCollection, 깊이 정렬)"""
from __future__ import annotations

import glob
import json
import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.collections import PolyCollection  # noqa: E402

VIEWER = r"C:\Users\a3162\AppData\Local\Temp\claude\c--Users-a3162-Desktop----\27548596-eef5-4a58-bd39-e92ba44d822c\scratchpad\viewer"
CACHE = os.path.join(VIEWER, "cache")
CONCEPT = os.path.join(VIEWER, "gv293tail", "concept")
GEOM = r"C:\Users\a3162\Desktop\비행기\design\cad\geom_2050.json"

for f in ["Malgun Gothic", "NanumGothic"]:
    if any(f == x.name for x in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = f
        break
plt.rcParams["axes.unicode_minus"] = False

G = json.load(open(GEOM, encoding="utf-8"))["G"]


def load_cache(patterns, xmin=None):
    out = []
    for p in patterns:
        for f in sorted(glob.glob(os.path.join(CACHE, p))):
            t = np.load(f)["tri"].astype(np.float64)
            if xmin is not None:
                t = t[t[:, :, 0].max(1) > xmin]
            out.append(t)
    return np.concatenate(out) if out else np.zeros((0, 3, 3))


def load_concept(only_printed=None):
    d = np.load(os.path.join(CONCEPT, "mesh.npz"))
    tri, part, names = d["tri"].astype(np.float64), d["part"], list(d["names"])
    return tri, part, names, int(d["n_printed"])


def view_matrix(view):
    """행: 화면 x, 화면 y, 보는 사람 쪽(깊이 +)"""
    if view == "side":     # 오른쪽(+y)에서 봄: 화면 x = 기체 x, 화면 y = z
        return np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]], float)
    if view == "front":    # 앞에서 봄 (−x 쪽 사람): 화면 x = −y? 뒤에서 보면 y 그대로. 여기선 뒤(+x)에서 봄: 화면 x = y
        return np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float)
    if view == "top":      # 위에서: 화면 x = x, 화면 y = y (아래로 −), 깊이 = z
        return np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1]], float)
    if isinstance(view, tuple):     # ("iso", az, el)
        _, az, el = view
        az, el = np.radians(az), np.radians(el)
        d = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])   # 사람 쪽 방향
        up = np.array([0, 0, 1.0])
        sx = np.cross(up, d); sx /= np.linalg.norm(sx)
        sy = np.cross(d, sx)
        return np.array([sx, sy, d])
    raise ValueError(view)


LIGHT = np.array([0.35, 0.45, 0.82])
LIGHT /= np.linalg.norm(LIGHT)


def draw(ax, groups, view, lw=0.3, Lmax=10.0):
    """groups: list of (tri, rgb, alpha). 모두 모아 깊이 정렬 (긴 삼각형은 나눔)"""
    M = view_matrix(view)
    groups = [(subdivide(t, Lmax) if Lmax else t, c, a) for t, c, a in groups]
    polys, cols, depth = [], [], []
    for tri, rgb, a in groups:
        if len(tri) == 0:
            continue
        P = tri @ M.T
        n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        nn = np.linalg.norm(n, axis=1) + 1e-12
        n = n / nn[:, None]
        L = LIGHT @ np.eye(3)
        inten = 0.40 + 0.60 * np.abs(n @ L)
        c = np.clip(np.array(rgb)[None, :] * inten[:, None], 0, 1)
        polys.append(P[:, :, :2]); cols.append(np.c_[c, np.full(len(c), a)]); depth.append(P[:, :, 2].mean(1))
    polys, cols, depth = np.concatenate(polys), np.concatenate(cols), np.concatenate(depth)
    o = np.argsort(depth)
    pc = PolyCollection(polys[o], facecolors=cols[o], edgecolors=cols[o] if lw else "none", linewidths=lw)
    ax.add_collection(pc)
    ax.set_aspect("equal")
    return M


def proj_line(ax, pts, M, **kw):
    P = np.asarray(pts) @ M.T
    ax.plot(P[:, 0], P[:, 1], **kw)


def circle3(c, r, normal, n=180):
    c = np.asarray(c, float); normal = np.asarray(normal, float) / np.linalg.norm(normal)
    a = np.array([1, 0, 0.0]) if abs(normal[0]) < 0.9 else np.array([0, 1, 0.0])
    u = np.cross(normal, a); u /= np.linalg.norm(u); v = np.cross(normal, u)
    t = np.linspace(0, 2 * np.pi, n)
    return c + r * (np.outer(np.cos(t), u) + np.outer(np.sin(t), v))


def disks(ax, M, lw=1.4):
    L, P = G["lift"], G["push"]
    yb = G["wing"]["yb"]
    for s in (-1, 1):
        proj_line(ax, circle3((L["xr"], s * yb, L["zProp"]), L["R"], (0, 0, 1)), M, color="#c0392b", lw=lw)
    proj_line(ax, circle3((P["x"], 0, P["z"]), P["R"], (1, 0, 0)), M, color="#e67e22", lw=lw)


COL = {"tail": (0.25, 0.47, 0.80), "ctrl": (0.30, 0.68, 0.55), "small": (0.85, 0.65, 0.20), "carbon": (0.2, 0.2, 0.2),
       "bg": (0.80, 0.80, 0.80), "old": (0.55, 0.55, 0.55)}


def part_color(name):
    if name.startswith("ref_"):
        return COL["carbon"]
    if any(k in name for k in ("elev", "rudder")):
        return COL["ctrl"]
    if any(k in name for k in ("cover", "cap", "plug")):
        return COL["small"]
    return COL["tail"]


def subdivide(tri, Lmax=8.0, it=6):
    """긴 삼각형을 4 개로 나눔 (깊이 정렬 오류 줄이기 / 거리 계산 정밀)"""
    for _ in range(it):
        e = np.stack([np.linalg.norm(tri[:, 1] - tri[:, 0], axis=1), np.linalg.norm(tri[:, 2] - tri[:, 1], axis=1),
                      np.linalg.norm(tri[:, 0] - tri[:, 2], axis=1)], 1).max(1)
        big = e > Lmax
        if not big.any():
            break
        T = tri[big]
        a, b, c = T[:, 0], T[:, 1], T[:, 2]
        ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        new = np.concatenate([np.stack([a, ab, ca], 1), np.stack([ab, b, bc], 1), np.stack([ca, bc, c], 1), np.stack([ab, bc, ca], 1)])
        tri = np.concatenate([tri[~big], new])
    return tri
