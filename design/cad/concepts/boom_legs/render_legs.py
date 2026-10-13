"""render_legs.py — boom_legs 개념 그림 (matplotlib, tools/assembly_views 의 함수 재사용, 읽기만)

기체 메쉬 = out/manifest.json + out/stl (출력 방향 → 기체 좌표 복원), gear_* · node_boom_nose_* · __mod100 은 뺌.
캐시 = 이 폴더 cache/ (out/ 에는 쓰지 않음).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CAD = HERE.parents[1]
OUT = CAD / "out"
IMG = HERE / "img"
CACHE = HERE / "cache"
sys.path.insert(0, str(CAD / "tools"))
import assembly_views as AV  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
plt.rcParams["font.family"] = ["Malgun Gothic", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

COL = {"wing": "#c9d3de", "fus": "#d9cbb8", "tail": "#c6d7c3", "node": "#b9b0cf", "other": "#d0d0d0", "ref": "#555555",
       "elbow": "#e0592a", "cap": "#f2a33a", "foot": "#2f7fc1", "leg": "#202020", "boom": "#3a3a3a", "mount": "#7f7f7f"}


def _col(name):
    for p, c in (("wing_", "wing"), ("ail_", "wing"), ("servo_", "wing"), ("pitot", "wing"), ("fus_", "fus"), ("tail_", "tail"),
                 ("node_", "node")):
        if name.startswith(p):
            return COL[c]
    return COL["other"]


def tess(shape, tol=0.2, ang=0.3):
    v, t = shape.tessellate(tol, ang)
    V = np.array([[p.X, p.Y, p.Z] for p in v], float)
    T = np.array(t, int).reshape(-1, 3)
    return V[T]


def aircraft_items(cell=5.0, skip_refs=("nodes_ref_boom",)):
    os.makedirs(CACHE, exist_ok=True)
    man = json.load(open(OUT / "manifest.json", encoding="utf-8"))
    items, log = [], []
    for name, e in man["parts"].items():
        if name.startswith(("gear_", "node_boom_nose_", "_")) or "__mod" in name:
            continue
        cp = CACHE / f"{name}.npz"
        stl = OUT / e.get("stl", f"stl/{name}.stl")
        key = f"{stl.stat().st_mtime:.0f}_{cell}" if stl.exists() else "x"
        tri = None
        if cp.exists():
            z = np.load(cp)
            if str(z["key"]) == key:
                tri = z["tri"]
        if tri is None:
            if not stl.exists():
                continue
            raw = AV.read_stl(str(stl))
            R = AV._orient_matrix(e.get("orientation", "Z"), e.get("rz", 0))
            v = raw.reshape(-1, 3) @ R
            c_d, _ = AV._bbox_center_size(e["bbox_datum"])
            mn, mx = v.min(0), v.max(0)
            v = v + (c_d - (mn + mx) / 2)
            tri = AV.decimate(v.reshape(-1, 3, 3), cell)
            np.savez_compressed(cp, tri=tri, key=np.array(key))
        items.append({"name": name, "tri": tri, "off": np.zeros(3), "color": _col(name), "center": tri.reshape(-1, 3).mean(0)})
    for name, r in man.get("refs", {}).items():
        if name.startswith(skip_refs) or name.startswith("bought_lift_mount"):
            continue
        stp = OUT / r.get("step", "")
        if not stp.is_file():
            continue
        cp = CACHE / f"ref__{name}.npz"
        key = f"{stp.stat().st_mtime:.0f}"
        tri = None
        if cp.exists():
            z = np.load(cp)
            if str(z["key"]) == key:
                tri = z["tri"]
        if tri is None:
            tri = AV.decimate(AV.tess_step(str(stp), 0.5, 0.5), 1.5)
            np.savez_compressed(cp, tri=tri, key=np.array(key))
        items.append({"name": name, "tri": tri, "off": np.zeros(3), "color": COL["ref"], "center": tri.reshape(-1, 3).mean(0)})
    return items


def concept_items(parts, refs, mounts):
    it = []
    for k, s in parts.items():
        c = COL["elbow"] if ("elbow" in k or "rear_low" in k) else COL["cap"] if "cap" in k else COL["foot"]
        t = tess(s)
        it.append({"name": k, "tri": t, "off": np.zeros(3), "color": c, "center": t.reshape(-1, 3).mean(0)})
    for k, s in refs.items():
        t = tess(s, 0.3, 0.3)
        it.append({"name": k, "tri": t, "off": np.zeros(3), "color": COL["leg"] if "leg" in k else COL["boom"],
                   "center": t.reshape(-1, 3).mean(0)})
    for i, s in enumerate(mounts):
        t = tess(s, 0.3, 0.3)
        it.append({"name": f"lift_mount_{i}", "tri": t, "off": np.zeros(3), "color": COL["mount"], "center": t.reshape(-1, 3).mean(0)})
    return it


def crop(items, lo, hi):
    out = []
    lo, hi = np.array(lo, float), np.array(hi, float)
    for it in items:
        t = it["tri"]
        m = np.all((t >= lo) & (t <= hi), axis=(1, 2))
        if m.any():
            q = dict(it)
            q["tri"] = it["tri"][m]
            q["center"] = q["tri"].reshape(-1, 3).mean(0)
            out.append(q)
    return out


def ground_items(D, x0, x1, y0, y1):
    z = D["z_ground"]
    xs, ys = np.linspace(x0, x1, 2), np.linspace(y0, y1, 2)
    t1 = np.array([[[x0, y0, z], [x1, y0, z], [x1, y1, z]], [[x0, y0, z], [x1, y1, z], [x0, y1, z]]], float)
    t2 = t1[:, ::-1, :]
    return {"name": "ground", "tri": np.concatenate([t1, t2]), "off": np.zeros(3), "color": "#eef3e6", "center": np.array([0, 0, z])}


def render_all(parts, refs, D, mounts=()):
    IMG.mkdir(exist_ok=True)
    ac = aircraft_items()
    from build123d import Plane, Solid
    discs = [Solid.make_cylinder(D["push_R"], 2.0, Plane(origin=(D["push_x"], 0, D["push_z"]), z_dir=(1, 0, 0)))]
    for xx in (D["lift_xf"], D["lift_xr"]):
        for sd in (1, -1):
            discs.append(Solid.make_cylinder(D["lift_R"], 1.0, Plane(origin=(xx, sd * D["boom_y"], D["lift_prop_z"]))))
    for i, q in enumerate(discs):
        t = tess(q, 1.0, 0.3)
        ac.append({"name": f"prop_{i}", "tri": t, "off": np.zeros(3), "color": "#f3e9a8", "center": t.reshape(-1, 3).mean(0)})
    ci = concept_items(parts, refs, mounts)
    # 1) 전체 등각 (앞 왼쪽 위) + 아래 앞
    for fn, view, ttl in (("legs_iso.png", (35, 18), "붐 다리 개념 — 등각 (앞·왼쪽·위에서)"),
                          ("legs_iso_rear.png", (215, 14), "붐 다리 개념 — 등각 (뒤·오른쪽에서)")):
        fig, ax = plt.subplots(figsize=(15, 10), dpi=110)
        g = ground_items(D, -400, 1600, -650, 650)
        AV.draw_view(ax, [g] + ac + ci, [], [], view, ttl, labels=False)
        fig.tight_layout()
        fig.savefig(IMG / fn)
        plt.close(fig)
    # 2) 옆 (왼쪽에서) + 앞 + 간격 표시
    fig, axs = plt.subplots(1, 2, figsize=(18, 7.5), dpi=110, gridspec_kw={"width_ratios": [2.3, 1]})
    for ax, view, ttl in ((axs[0], "side", "왼쪽 옆 (앞 = 왼쪽) — 뒤집힌 ㄷ 모양 (프롭 = 얇은 원판)"), (axs[1], "front", "앞에서")):
        AV.draw_view(ax, ac + ci, [], [], view, ttl, labels=False)
        r, u, d = AV.view_basis(view)
        xl, xh = ax.get_xlim()
        zg = D["z_ground"]
        ax.axhline(zg, color="#3b7d2a", lw=1.5)
        ax.text(xl + 10, zg - 12, f"땅 z {zg:g}", color="#3b7d2a", fontsize=9, va="top")
        if view == "side":
            P = np.array([D["push_x"], 0, D["push_tip_z"]])
            ax.annotate(f"푸셔 프롭 끝 z {D['push_tip_z']:.1f}\n땅까지 {D['clr_push_tip']:.1f} mm", (P @ r, P @ u), (P @ r + 60, P @ u - 120),
                        fontsize=9, arrowprops=dict(arrowstyle="->", color="#b00"), color="#b00")
            F = np.array([300, 0, D["fus_bottom_z"]])
            ax.annotate(f"동체 바닥 z {D['fus_bottom_z']:.0f}\n땅까지 {D['clr_fus_bottom']:.0f} mm", (F @ r, F @ u), (F @ r - 80, F @ u - 120),
                        fontsize=9, arrowprops=dict(arrowstyle="->", color="#b00"), color="#b00")
            for xx, nm in ((D["x_leg_front"], "앞 다리"), (D["x_leg_rear"], "뒤 다리")):
                Q = np.array([xx, 0, zg])
                ax.text(Q @ r, Q @ u - 25, f"{nm} x {xx:g}", ha="center", fontsize=9, va="top")
        ax.set_ylim(zg - 60, ax.get_ylim()[1])
    fig.tight_layout()
    fig.savefig(IMG / "legs_side_front.png")
    plt.close(fig)
    # 3) 앞 엘보 확대 / 뒤 엘보 확대 (오른쪽 붐)
    y = D["boom_y"]
    for fn, lo, hi, views, ttl in (
            ("elbow_front_closeup.png", (D["x_leg_front"] - 60, y - 70, D["z_ground"] - 5), (D["x_leg_front"] + 110, y + 70, 140),
             [(30, 22), (210, -18), "side"], "앞 엘보 (오른쪽 붐 앞끝, 앞끝 마개 대신)"),
            ("elbow_rear_closeup.png", (D["x_leg_rear"] - 110, y - 70, D["z_ground"] - 5), (D["x_leg_rear"] + 100, y + 70, 140),
             [(30, 22), (210, -18), "side"], "뒤 클램프 엘보 (오른쪽 붐, 꼬리 포드 앞)")):
        sub = crop(ac + ci, lo, hi)
        fig, axs = plt.subplots(1, 3, figsize=(19, 8), dpi=110)
        for ax, v in zip(axs, views):
            nm = {"side": "왼쪽 옆 (앞 = 왼쪽)"}.get(v, f"등각 az {v[0]} el {v[1]}" if isinstance(v, tuple) else v)
            AV.draw_view(ax, sub, [], [], v, f"{ttl}\n{nm}", labels=(v == views[0]))
        fig.tight_layout()
        fig.savefig(IMG / fn)
        plt.close(fig)
    # 4) 출력 파트만 (오른쪽 세트, 나란히)
    fig, ax = plt.subplots(figsize=(14, 7), dpi=110)
    pr2 = []
    shift = 0.0
    for it in [i for i in ci if i["name"].endswith("_R") and i["name"].startswith("leg_")]:
        c = it["tri"].reshape(-1, 3)
        mn, mx = c.min(0), c.max(0)
        q = dict(it)
        q["off"] = np.array([shift - mn[0], -(mn[1] + mx[1]) / 2, -mn[2]])
        shift += (mx[0] - mn[0]) + 40
        pr2.append(q)
    AV.draw_view(ax, pr2, [], [], (35, 25), "출력 파트 (오른쪽 한 벌, 왼쪽은 거울) — 기체 방향으로 놓음", labels=True)
    fig.tight_layout()
    fig.savefig(IMG / "printed_parts_R.png")
    plt.close(fig)
    print("img:", sorted(p.name for p in IMG.glob("*.png")))
