"""assembly_views.py — 조립 분해도 (서브어셈블리별) 렌더러

읽는 것
  out/manifest.json   parts.<name>: stl(출력 방향), orientation, rz, bbox_datum(기체 좌표), hardware_detail
                      refs.<name>: 구입품(카본 튜브·봉, 구입 마운트) STEP (회색, 분해하지 않음)
  out/stl/*.stl       출력 방향 STL → orientation·rz 역변환 + bbox_datum 중심 맞춤으로 기체 좌표 복원
                      (크기가 bbox_datum 과 안 맞으면 out/step/<name>.step 을 직접 테셀레이션)
  out/hw/*.json, out/*hardware*.json   추가 나사 기록 (tools/screw_audit.load_records 와 같은 규약)

만드는 것
  out/img/asm_wing.png, asm_fuselage.png, asm_tail.png, asm_nodes.png  (+ asm_other.png 필요 시)
     왼쪽 = 등각 분해도, 오른쪽 위 = 위/옆 분해도, 오른쪽 아래 = 나사 표 (부품별 M3x8/12/20 개수)
     부품 이름 라벨, 나사 위치 = 길이별 색 점 + 드라이버 진입 방향 선(머리 쪽 바깥으로 80 mm 축선)
  out/asm_views.json  그림별 부품·분해 이동량·나사 목록 (조립 설명서용)
  out/cache/asm/*.npz 기체 좌표 메쉬 캐시 (원본 mtime 기준 자동 갱신)

그룹 규칙 (manifest parts.<name>.meta.asm = "wing"|["wing","fuselage"] 이 있으면 그것을 우선)
  wing     : wing_*, ail_*, servo_cover*, horn_ail*
  fuselage : fus_*, gear_*, *centre_body* / *center_body* / cbody*  (중앙 동체는 wing 에도 문맥용으로 표시)
  tail     : tail_*
  nodes    : node_*
  refs     : 접두어로 같은 그룹에 붙임 (wing_ref_→wing, nodes_ref_/bought_lift→nodes, tail_ref_→tail,
             fus_ref_/ref_gear→fuselage)

사용
  python tools/assembly_views.py                 # 전 그룹
  python tools/assembly_views.py --groups wing tail --explode 0.5 --no-refs
  python tools/assembly_views.py --view 35 25    # 등각 방위각/고도
"""
from __future__ import annotations

import argparse
import json
import os
import re
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.dirname(HERE)
OUT = os.path.join(CAD, "out")
IMG = os.path.join(OUT, "img")
CACHE = os.path.join(OUT, "cache", "asm")
sys.path.insert(0, HERE)

SCREW_COL = {8: "#1f9e4a", 12: "#e08a00", 20: "#d1203a"}
SCREW_BAD = "#7a00c2"
DRIVER_LEN = 80.0
PALETTE = ["#4e79a7", "#f28e2b", "#59a14f", "#e15759", "#76b7b2", "#edc948", "#b07aa1",
           "#ff9da7", "#9c755f", "#8cd17d", "#86bcb6", "#f1ce63", "#a0cbe8", "#ffbe7d",
           "#d4a6c8", "#79706e"]
REF_COL = "#3a3a3a"
GROUP_TITLE = {"wing": "날개 (중앙·외측 패널·에일러론)", "fuselage": "동체 (중앙 동체·쉘·해치·방화벽)",
               "tail": "꼬리 (수평·수직 꼬리·붐 연결)", "nodes": "노드 블록 (붐·날개 결합)",
               "other": "기타 부품"}
# 그룹별 분해 축 가중치 (부품 중심 - 그룹 중심) × explode × w
EXPLODE_W = {"wing": (0.6, 0.35, 0.8), "fuselage": (0.45, 0.6, 0.9), "tail": (0.6, 0.45, 0.7),
             "nodes": (0.8, 0.8, 1.0), "other": (0.6, 0.6, 0.6)}
ISO_VIEW = {"wing": (-160.0, 32.0)}     # 그룹별 기본 등각 방향 (--view 로 덮어씀)
VIEWS2 = {"wing": ("top", "front"), "fuselage": ("side", "top"), "tail": ("top", "side"),
          "nodes": ("side", "front"), "other": ("top", "side")}


# ------------------------------------------------------------------ 그룹
def _cbody(n):
    return bool(re.search(r"centre_body|center_body|cbody|centerbody|centrebody", n))


def part_groups(name, entry):
    meta = (entry or {}).get("meta") or {}
    a = meta.get("asm") or meta.get("group")
    if a:
        return [a] if isinstance(a, str) else list(a)
    if _cbody(name):
        return ["fuselage", "wing"]
    if re.match(r"(wing_|ail_|servo_cover|horn_ail)", name):
        return ["wing"]
    if re.match(r"(fus_|gear_|fuse)", name):
        return ["fuselage"]
    if name.startswith("tail_"):
        return ["tail"]
    if name.startswith("node"):
        return ["nodes"]
    return ["other"]


def ref_groups(name):
    if name.startswith("wing_ref"):
        return ["wing"]
    if name.startswith(("nodes_ref", "node_ref", "bought_lift")):
        return ["nodes"]
    if name.startswith("tail_ref"):
        return ["tail"]
    if name.startswith(("fus_ref", "ref_gear", "fuse_ref")):
        return ["fuselage"]
    return []


# ------------------------------------------------------------------ STL / 메쉬
def read_stl(path):
    """→ (N,3,3) float 삼각형"""
    with open(path, "rb") as f:
        data = f.read()
    if len(data) >= 84:
        n = struct.unpack("<I", data[80:84])[0]
        if 84 + n * 50 == len(data):
            rec = np.frombuffer(data, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]),
                                count=n, offset=84)
            return rec["v"].astype(np.float64)
    txt = data.decode("ascii", "ignore")
    v = np.array(re.findall(r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", txt), dtype=np.float64)
    return v.reshape(-1, 3, 3)


def _orient_matrix(orientation, rz):
    """cadlib.orient 의 Rot(0,0,rz) * loc 회전 행렬 (3x3). build123d 로 같은 규약 사용"""
    from build123d import Location, Rot
    if isinstance(orientation, str) and orientation.upper() in ("X", "Y", "Z"):
        loc = {"Z": Rot(0, 0, 0), "X": Rot(0, -90, 0), "Y": Rot(90, 0, 0)}[orientation.upper()]
    else:
        s = str(orientation)
        mo = re.search(r"orientation=\(([^)]*)\)", s)
        mp = re.search(r"position=\(([^)]*)\)", s)
        ang = tuple(float(x) for x in mo.group(1).split(",")) if mo else (0, 0, 0)
        pos = tuple(float(x) for x in mp.group(1).split(",")) if mp else (0, 0, 0)
        loc = Location(pos, ang)
    t = (Rot(0, 0, float(rz or 0)) * loc).wrapped.Transformation()
    return np.array([[t.Value(i, j) for j in range(1, 4)] for i in range(1, 4)])


def tess_step(path, tol=0.3, ang=0.3):
    from build123d import import_step
    shp = import_step(path)
    verts, tris = shp.tessellate(tol, ang)
    V = np.array([[v.X, v.Y, v.Z] for v in verts], dtype=np.float64)
    T = np.array(tris, dtype=np.int64).reshape(-1, 3)
    return V[T] if len(T) else np.zeros((0, 3, 3))


def decimate(tri, cell):
    """정점 군집화 단순화 (격자 cell mm)"""
    if len(tri) == 0 or cell <= 0:
        return tri
    v = tri.reshape(-1, 3)
    q = np.floor(v / cell).astype(np.int64)
    _, inv, cnt = np.unique(q, axis=0, return_inverse=True, return_counts=True)
    inv = inv.reshape(-1)
    acc = np.zeros((cnt.size, 3))
    np.add.at(acc, inv, v)
    rep = acc / cnt[:, None]
    f = inv.reshape(-1, 3)
    keep = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    ff = f[keep]
    idx = np.unique(np.sort(ff, axis=1), axis=0, return_index=True)[1]
    return rep[ff[np.sort(idx)]]


def _bbox_center_size(bb):
    mn, mx = np.array(bb["min"], float), np.array(bb["max"], float)
    return (mn + mx) / 2, mx - mn


def load_part_mesh(name, e, cell, log):
    """기체 좌표 삼각형 (캐시)"""
    os.makedirs(CACHE, exist_ok=True)
    stl = os.path.join(OUT, e.get("stl", f"stl/{name}.stl"))
    stp = os.path.join(OUT, e.get("step", f"step/{name}.step"))
    src = stl if os.path.exists(stl) else stp
    if not os.path.exists(src):
        log.append(f"{name}: 메쉬 없음")
        return None
    key = f"{os.path.getmtime(src):.0f}_{cell:.2f}_{e.get('orientation')}_{e.get('rz')}"
    cp = os.path.join(CACHE, f"{name}.npz")
    if os.path.exists(cp):
        z = np.load(cp, allow_pickle=False)
        if str(z["key"]) == key:
            return z["tri"]
    c_d, s_d = _bbox_center_size(e["bbox_datum"])
    tri = None
    if src == stl:
        raw = read_stl(stl)
        try:
            R = _orient_matrix(e.get("orientation", "Z"), e.get("rz", 0))
            v = raw.reshape(-1, 3) @ R            # = R^T v  (R 직교) → 모델 방향
            mn, mx = v.min(0), v.max(0)
            if np.all(np.abs((mx - mn) - s_d) <= np.maximum(2.0, 0.03 * s_d)):
                v = v + (c_d - (mn + mx) / 2)
                tri = v.reshape(-1, 3, 3)
            else:
                log.append(f"{name}: STL 크기 {np.round(mx-mn,1)} ≠ bbox_datum {np.round(s_d,1)} → STEP 사용")
        except Exception as ex:   # noqa: BLE001
            log.append(f"{name}: 방향 역변환 실패 ({ex}) → STEP 사용")
    if tri is None:
        if not os.path.exists(stp):
            return None
        tri = tess_step(stp)
    tri = decimate(tri, cell)
    np.savez_compressed(cp, tri=tri, key=np.array(key))
    return tri


def load_ref_mesh(name, r, log):
    os.makedirs(CACHE, exist_ok=True)
    stp = os.path.join(OUT, r.get("step", ""))
    if not os.path.isfile(stp):
        return None
    cp = os.path.join(CACHE, f"ref__{name}.npz")
    key = f"{os.path.getmtime(stp):.0f}"
    if os.path.exists(cp):
        z = np.load(cp, allow_pickle=False)
        if str(z["key"]) == key:
            return z["tri"]
    try:
        tri = decimate(tess_step(stp, 0.5, 0.5), 1.5)
    except Exception as ex:   # noqa: BLE001
        log.append(f"ref {name}: 테셀레이션 실패 {ex}")
        return None
    np.savez_compressed(cp, tri=tri, key=np.array(key))
    return tri


# ------------------------------------------------------------------ 나사
def load_screws(manifest_path):
    try:
        from screw_audit import load_records, _nominal_len
        screws, inserts, _ = load_records(manifest_path)
    except Exception as ex:   # noqa: BLE001
        print(f"[경고] screw_audit 불러오기 실패 ({ex}) — manifest 만 읽음", file=sys.stderr)
        man = json.load(open(manifest_path, encoding="utf-8"))
        screws, inserts = [], []
        for p, e in man.get("parts", {}).items():
            for h in e.get("hardware_detail", []) or []:
                if h.get("kind") == "screw":
                    screws.append(dict(h, part=p))

        def _nominal_len(h):
            for k in ("screw_len", "screw_length"):
                if h.get(k) is not None:
                    return float(h[k]), k
            m = re.search(r"M3\s*[x×X]\s*(\d+)", str(h.get("label") or ""))
            return (float(m.group(1)), "label") if m else (None, None)
    out = []
    for i, h in enumerate(screws):
        try:
            pos = np.array(h["pos"], float)
            ax = np.array(h.get("axis") or h.get("dir"), float)
            ax = ax / (np.linalg.norm(ax) or 1)
        except Exception:   # noqa: BLE001
            continue
        L, _ = _nominal_len(h)
        out.append({"id": h.get("id") or f"{h['part']}#{h.get('_idx', i + 1)}", "part": h["part"],
                    "pos": pos, "axis": ax, "len": None if L is None else int(round(L)),
                    "surface": h.get("head_surface") or h.get("cb_surface") or ""})
    return out


# ------------------------------------------------------------------ 투영 / 그리기
def view_basis(view):
    """→ (right, up, toward-viewer) 단위벡터. 기체 좌표: x 뒤, y 오른쪽(우익), z 위"""
    if isinstance(view, tuple):
        az, el = np.radians(view[0]), np.radians(view[1])
        d = np.array([-np.cos(el) * np.cos(az), -np.cos(el) * np.sin(az), np.sin(el)])   # 눈 방향(물체→눈)
    else:
        d = {"top": np.array([0, 0, 1.0]), "side": np.array([0, -1.0, 0]),
             "front": np.array([-1.0, 0, 0]), "under": np.array([0, 0, -1.0])}[view]
    up0 = np.array([0, 0, 1.0]) if abs(d[2]) < 0.95 else np.array([-1.0, 0, 0])
    r = np.cross(up0, d)
    r /= np.linalg.norm(r)
    u = np.cross(d, r)
    return r, u, d


VIEW_NAME = {"top": "위에서 (앞 = 위쪽)", "side": "왼쪽 옆에서 (앞 = 왼쪽)", "front": "앞에서",
             "under": "아래에서"}


def draw_view(ax, items, refs, screws, view, title, labels=True, show_axes=True):
    from matplotlib.collections import PolyCollection, LineCollection
    from matplotlib.colors import to_rgb
    r, u, d = view_basis(view)
    light = d * 0.6 + u * 0.55 + r * 0.25
    light /= np.linalg.norm(light)
    polys, cols, depth = [], [], []

    def add(tri, rgb, alpha=1.0, shade=True):
        if tri is None or len(tri) == 0:
            return
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        nn = np.linalg.norm(n, axis=1)
        ok = nn > 1e-12
        tri, n = tri[ok], n[ok] / nn[ok, None]
        facing = n @ d
        tri, n, facing = tri[facing > -1e-6], n[facing > -1e-6], facing[facing > -1e-6]   # 뒷면 제거
        lam = np.clip(n @ light, 0, 1) if shade else np.full(len(tri), 0.7)
        k = (0.38 + 0.62 * lam)[:, None]
        c = np.clip(np.array(rgb)[None, :] * k + 0.08 * (1 - k), 0, 1)
        P = np.stack([tri @ r, tri @ u], axis=-1)
        polys.append(P)
        cols.append(np.hstack([c, np.full((len(c), 1), alpha)]))
        depth.append((tri @ d).mean(1))

    for it in items:
        add(it["tri"] + it["off"], to_rgb(it["color"]))
    for rf in refs:
        add(rf["tri"], to_rgb(REF_COL), 1.0)
    if not polys:
        ax.set_axis_off()
        return
    P = np.concatenate(polys)
    C = np.concatenate(cols)
    D = np.concatenate(depth)
    o = np.argsort(D)
    ax.add_collection(PolyCollection(P[o], facecolors=C[o], edgecolors=C[o], linewidths=0.15))
    allp = P.reshape(-1, 2)
    lo, hi = allp.min(0), allp.max(0)

    # 나사: 드라이버 축선(머리 바깥 80 mm) + 점
    segs, scol, pts, pcol = [], [], [], []
    for s in screws:
        p = s["pos"] + s["off"]
        q = p - s["axis"] * DRIVER_LEN
        segs.append([[p @ r, p @ u], [q @ r, q @ u]])
        c = SCREW_COL.get(s["len"], SCREW_BAD)
        scol.append(c)
        pts.append([p @ r, p @ u])
        pcol.append(c)
    if segs:
        ax.add_collection(LineCollection(segs, colors=scol, linewidths=0.8, alpha=0.75, zorder=4))
        pts = np.array(pts)
        ax.scatter(pts[:, 0], pts[:, 1], s=16, c=pcol, edgecolors="white", linewidths=0.6, zorder=5)
        lo = np.minimum(lo, np.array(segs).reshape(-1, 2).min(0))
        hi = np.maximum(hi, np.array(segs).reshape(-1, 2).max(0))

    if labels:
        span = hi - lo
        used = []
        for it in items:
            c = it["center"] + it["off"]
            x, y = c @ r, c @ u
            # 겹침 회피: 이미 놓인 라벨과 가까우면 아래로 민다
            ty = y
            for _ in range(12):
                if all(abs(ty - uy) > span[1] * 0.035 or abs(x - ux) > span[0] * 0.14 for ux, uy in used):
                    break
                ty -= span[1] * 0.04
            used.append((x, ty))
            ax.annotate(it["name"], (x, y), (x, ty), fontsize=7.5, ha="center", va="center", zorder=6,
                        color="#111", bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=it["color"], lw=0.9,
                                                alpha=0.88),
                        arrowprops=None if ty == y else dict(arrowstyle="-", color="#555", lw=0.6))
    pad = (hi - lo) * 0.04 + 5
    ax.set_xlim(lo[0] - pad[0], hi[0] + pad[0])
    ax.set_ylim(lo[1] - pad[1], hi[1] + pad[1])
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#ccc")
    ax.set_title(title, fontsize=10)
    if show_axes:   # 좌표축 표시
        ox, oy = lo[0] - pad[0] * 0.5, lo[1] - pad[1] * 0.5
        L = max(hi - lo) * 0.06
        for vec, nm, cc in ((np.eye(3)[0], "x(뒤)", "#c0392b"), (np.eye(3)[1], "y(우)", "#27ae60"),
                            (np.eye(3)[2], "z(위)", "#2c6fbb")):
            dx, dy = vec @ r, vec @ u
            if abs(dx) + abs(dy) < 0.15:
                continue
            ax.annotate("", (ox + dx * L, oy + dy * L), (ox, oy),
                        arrowprops=dict(arrowstyle="->", color=cc, lw=1.1), annotation_clip=False)
            ax.text(ox + dx * L * 1.25, oy + dy * L * 1.25, nm, fontsize=6.5, color=cc, ha="center",
                    va="center")


# ------------------------------------------------------------------ 분해 이동량
def explode_offsets(items, group, k):
    if not items:
        return
    w = np.array(EXPLODE_W.get(group, (0.6, 0.6, 0.6)))
    # 서로 떨어진 무리(예: 좌·우 노드 블록)는 무리 안에서만 분해 — bbox 간격 < 40 mm 이면 같은 무리
    n = len(items)
    par = list(range(n))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for i in range(n):
        for j in range(i + 1, n):
            gap = np.maximum(items[i]["mn"] - items[j]["mx"], items[j]["mn"] - items[i]["mx"]).max()
            if gap < 40:
                par[find(i)] = find(j)
    clus = {}
    for i in range(n):
        clus.setdefault(find(i), []).append(items[i])
    for mem in clus.values():
        G = np.mean([it["center"] for it in mem], 0)
        for it in mem:
            it["off"] = (it["center"] - G) * w * k
    # 다른 부품 bbox 안에 들어있는 부품(해치, FC 판, 방화벽, 캡 등) → 담고 있는 부품 밖으로 더 민다
    for it in items:
        best = None
        for jt in items:
            if jt is it or jt["vol"] <= it["vol"] * 1.5:
                continue
            inside = np.all(it["mn"] >= jt["mn"] - 1) and np.all(it["mx"] <= jt["mx"] + 1)
            if inside and (best is None or jt["vol"] < best["vol"]):
                best = jt
        if best is None:
            continue
        rel = it["center"] - best["center"]
        hs = (best["mx"] - best["mn"]) / 2
        # 가장 가까운 bbox 면 쪽으로 (벽에 붙은 부품은 그 면 밖으로)
        frac = np.abs(rel) / np.maximum(hs, 1e-6)
        ax_ = int(np.argmax(frac * np.array([0.7, 1.0, 1.2])))
        sgn = 1.0 if rel[ax_] >= 0 else -1.0
        if ax_ == 2 or frac[ax_] < 0.25:
            ax_, sgn = 2, (1.0 if rel[2] >= -hs[2] * 0.2 else -1.0)
        push = np.zeros(3)
        push[ax_] = sgn * (hs[ax_] + (it["mx"][ax_] - it["mn"][ax_]) * 0.6 + 25) * min(1.0, k * 1.6)
        it["off"] = best["off"] + push


# ------------------------------------------------------------------ 메인
def render_group(group, items, refs, screws, out_png, view_iso, k):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for fn in ("Malgun Gothic", "AppleGothic", "NanumGothic", "Noto Sans CJK KR"):
        if any(fn == f.name for f in font_manager.fontManager.ttflist):
            plt.rcParams["font.family"] = fn
            break
    plt.rcParams["axes.unicode_minus"] = False

    # 분해 상태의 투영 종횡비로 배치 선택 (날개처럼 긴 그룹은 위아래로 쌓음)
    allv = np.concatenate([(it["tri"] + it["off"]).reshape(-1, 3) for it in items])
    def _asp(view):
        r, u, _ = view_basis(view)
        w = np.ptp(allv @ r)
        h = np.ptp(allv @ u)
        return w / max(h, 1e-6)
    v2a, v2b = VIEWS2.get(group, ("top", "side"))
    wide = group == "wing" or _asp(view_iso) > 2.0
    if wide:
        fig = plt.figure(figsize=(17, 12.5), dpi=130)
        gs = fig.add_gridspec(3, 2, width_ratios=[3.6, 1], height_ratios=[2.1, 1, 0.8], wspace=0.03,
                              hspace=0.14, left=0.01, right=0.99, top=0.94, bottom=0.02)
        ax0 = fig.add_subplot(gs[0, :])
        ax1 = fig.add_subplot(gs[1, 0])
        ax2 = fig.add_subplot(gs[2, 0])
        axt = fig.add_subplot(gs[1:, 1])
    else:
        fig = plt.figure(figsize=(17, 10.5), dpi=130)
        gs = fig.add_gridspec(2, 3, width_ratios=[1.6, 1, 0.42], wspace=0.04, hspace=0.12,
                              left=0.01, right=0.99, top=0.93, bottom=0.02)
        ax0 = fig.add_subplot(gs[:, 0])
        ax1 = fig.add_subplot(gs[0, 1])
        ax2 = fig.add_subplot(gs[1, 1])
        axt = fig.add_subplot(gs[:, 2])
    draw_view(ax0, items, refs, screws, view_iso, f"등각 분해도 (방위 {view_iso[0]:.0f}°, 고도 {view_iso[1]:.0f}°)")
    draw_view(ax1, items, refs, screws, v2a, f"분해도 — {VIEW_NAME[v2a]}", labels=True)
    draw_view(ax2, items, refs, screws, v2b, f"분해도 — {VIEW_NAME[v2b]}", labels=False)

    # 나사 표 (부품별 M3x8 / x12 / x20)
    rows = {}
    for s in screws:
        rows.setdefault(s["part"], {8: 0, 12: 0, 20: 0, "bad": 0})
        if s["len"] in (8, 12, 20):
            rows[s["part"]][s["len"]] += 1
        else:
            rows[s["part"]]["bad"] += 1
    tot = {L: sum(r[L] for r in rows.values()) for L in (8, 12, 20)}
    bad = sum(r["bad"] for r in rows.values())
    cells = [[p, str(rr[8] or ""), str(rr[12] or ""), str(rr[20] or ""), str(rr["bad"] or "")]
             for p, rr in sorted(rows.items())]
    cells.append(["합계", str(tot[8]), str(tot[12]), str(tot[20]), str(bad or "")])
    axt.set_axis_off()
    axt.set_title("나사 표 (부품별 개수)", fontsize=10)
    if cells:
        tb = axt.table(cellText=cells, colLabels=["부품", "x8", "x12", "x20", "길이?"],
                       colWidths=[0.44, 0.14, 0.14, 0.14, 0.14], loc="upper center", cellLoc="center")
        tb.auto_set_font_size(False)
        tb.set_fontsize(7.5 if len(cells) < 25 else 6.5)
        tb.scale(1, 1.25)
        for (ri, ci), c in tb.get_celld().items():
            c.set_edgecolor("#bbb")
            if ri == 0:
                c.set_facecolor("#eee")
                c.set_text_props(fontweight="bold",
                                 color={1: SCREW_COL[8], 2: SCREW_COL[12], 3: SCREW_COL[20], 4: SCREW_BAD}.get(ci, "#111"))
            elif ri == len(cells):
                c.set_facecolor("#f4f4f4")
                c.set_text_props(fontweight="bold")
            if ci == 0 and ri > 0:
                c.set_text_props(ha="left")
                c._loc = "left"
    note = ("점 = 나사 입구(카운터보어 Ø6×3.2)" + chr(10) + "선 = 머리 바깥쪽 드라이버 축선 80 mm" + chr(10) +
            "회색 = 카본 튜브·봉 / 구입품 (분해 안 함)" + chr(10) + "분해 이동량은 out/asm_views.json")
    axt.text(0.5, 0.02, note, transform=axt.transAxes, fontsize=7.5, ha="center", va="bottom", color="#444")

    from matplotlib.lines import Line2D
    hand = [Line2D([], [], marker="o", ls="-", color=SCREW_COL[L], lw=0.8, ms=5, label=f"M3x{L}") for L in (8, 12, 20)]
    if bad:
        hand.append(Line2D([], [], marker="o", ls="-", color=SCREW_BAD, lw=0.8, ms=5, label="길이 오류/없음"))
    if refs:
        hand.append(Line2D([], [], color=REF_COL, lw=4, label="카본 튜브·봉 / 구입품"))
    ax0.legend(handles=hand, loc="lower right" if wide else "upper left", fontsize=8, framealpha=0.9,
               title=f"나사 점 + 드라이버 축선 {DRIVER_LEN:.0f} mm (머리 바깥쪽)", title_fontsize=7.5)
    fig.suptitle(f"조립 분해도 — {GROUP_TITLE.get(group, group)}   ·   부품 {len(items)}개, 나사 {len(screws)}개",
                 fontsize=14, fontweight="bold")
    fig.savefig(out_png)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(description="서브어셈블리 분해도 PNG (out/img/asm_*.png)")
    ap.add_argument("--manifest", default=os.path.join(OUT, "manifest.json"))
    ap.add_argument("--groups", nargs="*", default=None, help="wing fuselage tail nodes other")
    ap.add_argument("--explode", type=float, default=0.45, help="분해 배율 (0 = 조립 상태)")
    ap.add_argument("--view", type=float, nargs=2, default=None, metavar=("AZ", "EL"),
                    help="등각 방위각/고도 (도). 기본 -130 28 = 왼쪽 앞 위에서 (날개 -160 32)")
    ap.add_argument("--cell", type=float, default=0.0, help="메쉬 단순화 격자 mm (0 = 그룹 크기로 자동)")
    ap.add_argument("--no-refs", action="store_true", help="카본 튜브·구입품 표시 안 함")
    ap.add_argument("--prefix", default="asm_")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:   # noqa: BLE001
        pass
    man = json.load(open(a.manifest, encoding="utf-8"))
    parts = {n: e for n, e in man.get("parts", {}).items() if not n.startswith("_")}
    groups = {}
    for n, e in parts.items():
        for g in part_groups(n, e):
            groups.setdefault(g, []).append(n)
    want = a.groups or [g for g in ("wing", "fuselage", "tail", "nodes", "other") if g in groups]
    screws_all = load_screws(a.manifest)
    log, summary = [], {"explode": a.explode, "view": list(a.view) if a.view else "default", "images": {}}
    os.makedirs(IMG, exist_ok=True)
    for gi, g in enumerate(want):
        names = sorted(groups.get(g, []))
        if not names:
            print(f"[{g}] 부품 없음 — 건너뜀")
            continue
        ext = np.max([_bbox_center_size(parts[n]["bbox_datum"])[1].max() for n in names])
        cell = a.cell or float(np.clip(ext / 900.0, 0.4, 2.5))
        items = []
        for i, n in enumerate(names):
            e = parts[n]
            tri = load_part_mesh(n, e, cell, log)
            if tri is None or len(tri) == 0:
                continue
            v = tri.reshape(-1, 3)
            mn, mx = v.min(0), v.max(0)
            items.append({"name": n, "tri": tri, "mn": mn, "mx": mx, "center": (mn + mx) / 2,
                          "vol": float(np.prod(np.maximum(mx - mn, 1))), "color": PALETTE[i % len(PALETTE)],
                          "off": np.zeros(3)})
        explode_offsets(items, g, a.explode)
        offs = {it["name"]: it["off"] for it in items}
        refs = []
        if not a.no_refs:
            for rn, r in man.get("refs", {}).items():
                if g in ref_groups(rn):
                    t = load_ref_mesh(rn, r, log)
                    if t is not None and len(t) and items:
                        # 그룹 부품 영역(+여유) 밖의 튜브 구간은 잘라냄 (긴 붐이 그림을 덮지 않게)
                        tmn, tmx = t.min(1), t.max(1)
                        pieces = []
                        for it in items:      # 각 부품 bbox(+여유) 상자로 잘라 붙임 (긴 삼각형은 상자 경계로 눌러 자름)
                            mrg = 0.25 * (it["mx"] - it["mn"]).max() + 40
                            lo_, hi_ = it["mn"] - mrg, it["mx"] + mrg
                            sel = np.all((tmx >= lo_) & (tmn <= hi_), axis=1)
                            if sel.any():
                                pieces.append(np.clip(t[sel], lo_, hi_))
                        t = np.concatenate(pieces) if pieces else t[:0]
                        if len(t):
                            refs.append({"name": rn, "tri": t})
        scr = []
        for s in screws_all:
            if s["part"] in offs:
                scr.append(dict(s, off=offs[s["part"]]))
        png = os.path.join(IMG, f"{a.prefix}{g}.png")
        render_group(g, items, refs, scr, png, tuple(a.view) if a.view else ISO_VIEW.get(g, (-130.0, 28.0)), a.explode)
        print(f"[{g}] 부품 {len(items)}  구입품 {len(refs)}  나사 {len(scr)}  → {png}")
        summary["images"][g] = {
            "png": os.path.relpath(png, OUT).replace("\\", "/"),
            "parts": [{"name": it["name"], "explode_offset_mm": [round(float(x), 1) for x in it["off"]]}
                      for it in items],
            "refs": [rf["name"] for rf in refs],
            "screws": [{"id": s["id"], "part": s["part"], "pos": [round(float(x), 2) for x in s["pos"]],
                        "axis": [round(float(x), 4) for x in s["axis"]], "len": s["len"],
                        "head_surface": s["surface"]} for s in scr],
            "screw_counts": {str(L): sum(1 for s in scr if s["len"] == L) for L in (8, 12, 20)},
        }
    summary["log"] = log
    with open(os.path.join(OUT, "asm_views.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    for line in log:
        print("  ·", line)
    print(f"→ {os.path.join(OUT, 'asm_views.json')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
