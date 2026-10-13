# CPU 렌더 (matplotlib 화가 알고리즘). 입력: ../../cache/fus_*.npz (지금 동체), mesh.npz (새 해치·레일), build_out.json
import json, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection, LineCollection
from matplotlib.patches import Patch
sys.stdout.reconfigure(encoding="utf-8")
plt.rcParams["font.family"] = ["Malgun Gothic", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
HERE = Path(__file__).resolve().parent
CACHE = HERE.parent.parent / "cache"
RES = HERE.parent / "research"
info = json.load(open(HERE / "build_out.json", encoding="utf-8"))
P = info["P"]; zs = P["z_seam"]; xr = P["x_rear"]; XS = P["x_split"]
M = np.load(HERE / "mesh.npz")
ld = lambda n: np.load(CACHE / f"{n}.npz")["tri"].astype(np.float32)
nose1, nose2, centre, tail, old_h = (ld(n) for n in ("fus_nose_1", "fus_nose_2", "fus_centre", "fus_tail", "fus_hatch"))
fus_old = np.concatenate([nose1, nose2, centre, tail])
def cut_open(tri):
    c = tri.mean(1)
    keep = ~((c[:, 0] < xr + 0.2) & (c[:, 2] > zs - 0.2))
    return tri[keep]
fus_new = np.concatenate([cut_open(nose1), cut_open(nose2), centre, tail])
HA, HB, R1, R2 = (M[k] for k in ("hatch_A", "hatch_B", "rail_nose1", "rail_nose2"))
rails = np.concatenate([R1, R2])

C_FUS = np.array([0.80, 0.81, 0.84]); C_A = np.array([0.18, 0.47, 0.82]); C_B = np.array([0.10, 0.62, 0.55])
C_RAIL = np.array([0.93, 0.55, 0.20]); C_OLD = np.array([0.45, 0.45, 0.48])
Lgt = np.array([-0.35, -0.55, 0.75]); Lgt /= np.linalg.norm(Lgt)

def basis(view):
    if view == "top":  return np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1.]])
    if view == "side": return np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.]])
    if view == "front": return np.array([[0, -1, 0], [0, 0, 1], [-1, 0, 0.]])
    az, el = view
    a, e = np.radians(az), np.radians(el)
    f = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    u = np.cross([0, 0, 1.], f); u /= np.linalg.norm(u); v = np.cross(f, u)
    return np.array([u, v, f])

def draw(ax, items, R, edge=0.12):
    polys, cols, dep = [], [], []
    for tri, base, alpha in items:
        if len(tri) == 0: continue
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); n /= (np.linalg.norm(n, axis=1)[:, None] + 1e-12)
        lam = np.abs(n @ Lgt)
        c = np.clip(base[None] * (0.45 + 0.55 * lam[:, None]), 0, 1)
        c = np.concatenate([c, np.full((len(c), 1), alpha)], 1)
        t = tri @ R.T
        polys.append(t[:, :, :2]); cols.append(c); dep.append(t[:, :, 2].mean(1))
    Pp = np.concatenate(polys); C = np.concatenate(cols); D = np.concatenate(dep)
    o = np.argsort(D)
    ax.add_collection(PolyCollection(Pp[o], facecolors=C[o], edgecolors=C[o], linewidths=edge, antialiased=False))
    allp = Pp.reshape(-1, 2)
    return allp.min(0), allp.max(0)

def fig_view(items, view, fn, title, lim=None, legend=None, w=12):
    R = basis(view)
    fig, ax = plt.subplots(figsize=(w, w * 0.5), dpi=150)
    lo, hi = draw(ax, items, R)
    if lim is None:
        pad = 15; lim = ((lo[0] - pad, hi[0] + pad), (lo[1] - pad, hi[1] + pad))
    ax.set_xlim(*lim[0]); ax.set_ylim(*lim[1]); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(title, fontsize=11)
    if legend: ax.legend(handles=legend, loc="lower right", fontsize=8, frameon=False)
    fig.savefig(HERE / fn, bbox_inches="tight"); plt.close(fig); print("저장", fn)
    return ax

leg = [Patch(color=C_A, label=f"해치 A (앞, x ~{XS:.0f})"), Patch(color=C_B, label=f"해치 B (뒤, {XS:.0f}–{xr:.0f})"),
       Patch(color=C_RAIL, label="동체 레일·턱·기수 지붕 덧판 (새)"), Patch(color=C_FUS, label="동체 (지금 외형)")]
closed = [(fus_new, C_FUS, 1.0), (rails, C_RAIL, 1.0), (HA, C_A, 1.0), (HB, C_B, 1.0)]
fig_view(closed, "top", "top.png", "위 — 넓은 해치 2장 (기수 끝 ~ 날개 앞 25 mm, 옆 이음선 z 20)", legend=leg)
fig_view(closed, "side", "side.png", f"옆 (왼쪽, 앞 = 왼쪽) — 이음선 z {zs:g} (어깨 아래), 분할선 x {XS:.1f} = 해치 A·B 경계", legend=leg)
lift = np.array([0, 0, 70.0], np.float32)
expl = [(fus_new, C_FUS, 1.0), (rails, C_RAIL, 1.0), (HA + lift + np.array([-30, 0, 0], np.float32), C_A, 1.0), (HB + lift * 1.6, C_B, 1.0)]
fig_view(expl, (-135, 28), "iso.png", "등각 (왼쪽 앞 위) — 해치를 들어 올린 모습: 레일 턱·세움턱 토막·보스, 기수 지붕 덧판 (v2)", legend=leg)

# ---------- 비교: 지금 해치 (회색) vs 새 해치
fig, axs = plt.subplots(2, 2, figsize=(14, 6.4), dpi=150)
for row, (items, ttl) in enumerate(((([(fus_old, C_FUS, 1.0), (old_h, C_OLD, 1.0)]), f"지금: 해치 x {info['old_hatch'][0]}–{info['old_hatch'][1]} (230 mm, 동체의 30 %), 패드 4"),
                                    (closed, f"새: 해치 2장 x ~13–{xr:.0f} ({xr - 13:.0f} mm, 동체의 {(xr - 13) / 765 * 100:.0f} %), 레일 전체 길이"))):
    for col, view in enumerate(("top", "side")):
        ax = axs[row, col]
        draw(ax, items, basis(view))
        ax.set_xlim(-15, 780); ax.set_ylim((-90, 90) if view == "top" else (-85, 120)); ax.set_aspect("equal"); ax.axis("off")
        ax.set_title(("위 · " if view == "top" else "옆 · ") + ttl, fontsize=9)
fig.tight_layout(); fig.savefig(HERE / "compare_current.png", bbox_inches="tight"); plt.close(fig); print("저장 compare_current.png")

# ---------- 단면 클로즈업 (메시 평면 자르기)
def slice_mesh(tri, axis, val):
    d = tri[:, :, axis] - val
    segs = []
    s = np.sign(d)
    m = (s.max(1) > 0) & (s.min(1) < 0)
    for t, dd in zip(tri[m], d[m]):
        pts = []
        for i in range(3):
            j = (i + 1) % 3
            if (dd[i] > 0) != (dd[j] > 0):
                a = dd[i] / (dd[i] - dd[j]); pts.append(t[i] + a * (t[j] - t[i]))
        if len(pts) == 2: segs.append(pts)
    return np.array(segs)

def sec(ax, axis, val, uv, xl, yl, ttl, notes=()):
    for tri, c, lab in ((fus_new, C_OLD, "동체 외피"), (rails, C_RAIL, "레일 (동체 쪽)"), (HA, C_A, "해치 A"), (HB, C_B, "해치 B")):
        S = slice_mesh(tri, axis, val)
        if len(S): ax.add_collection(LineCollection(S[:, :, uv], colors=[c], linewidths=1.3, label=lab))
    ax.set_xlim(*xl); ax.set_ylim(*yl); ax.set_aspect("equal"); ax.grid(alpha=0.25, lw=0.5)
    ax.set_title(ttl, fontsize=9)
    for (x, y, t) in notes: ax.annotate(t, (x, y), fontsize=7.5, color="#222")

sA = [s for s in info["screws"] if s["panel"] == "A" and s["side"] > 0][0]
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), dpi=150)
sec(axs[0], 0, sA["x"], [1, 2], (40, 82), (0, 40), f"① x {sA['x']} 단면 (오른쪽 나사) — 해치 띠·패드 → 0.3 틈 → 레일 보스 + 인서트",
    [(44, 4, f"덧벽 {P['dbl_t']:g}×{P['dbl_h']:g} (나사 둘레 x ±20)"), (44, 15.5, f"턱 {P['shelf_w']:g}×{P['shelf_t']:g} (기수 혀 목 자리 빼고 전체 길이) + 보스 발"), (44, 35, f"해치 A 외피 + 띠 {P['band_t']:g}"), (44, 31, f"세움턱 {P['lip_t']:g}×{P['lip_h']:g} 은 30 mm 토막 4개/쪽 (x " + ", ".join(f"{p[0]:.0f}–{p[1]:.0f}" for p in P['lip_segs']) + ") — 이 단면엔 없음"),
     (62, 27, "M3×8 (옆면 바깥에서 곧게)")])
axs[0].annotate("", xy=(sA["pos"][1] - 9, sA["z"]), xytext=(sA["pos"][1] + 5, sA["z"]), arrowprops=dict(arrowstyle="->", color="k"))
sec(axs[1], 1, 0.0, [0, 2], (0, 45), (0, 35), "② y 0 단면 (기수, v2) — A 앞 혀가 기수 끝 지붕 덧판 밑으로 (여는 축 = 이음선 맨 앞)",
    [(2, 31, "기울여 혀를 넣고 뒤를 내림 — 축 앞에 이음선 없음"), (1, 4, f"지붕 덧판 x {P['roof_x'][0]:g}–{P['roof_x'][1]:g} (동체 쪽, 외피 + {P['roof_t']:g})"),
     (22, 12, f"혀 두께 {P['tongue_t']:g}, x {P['tongue_x'][0]:g}–{P['tongue_x'][1]:g}")])
sec(axs[2], 1, 0.0, [0, 2], (180, 225), (50, 75), f"③ y 0 단면 x {XS:.1f} — B 앞 혀 12 mm 가 A 뒤끝 아래로 (v2: A 뒤 리브 + 누름 띠 2)",
    [(181, 52, "A 를 나중에 덮음 → A 뒤 나사 (x 186) + 뒤 리브 → 누름 띠 x 200·205 가 B 혀를 누름 (틈 0.1)")])
fig.tight_layout(); fig.savefig(HERE / "closeup_latch.png", bbox_inches="tight"); plt.close(fig); print("저장 closeup_latch.png")

# ---------- Mugin 비교
from PIL import Image
fig = plt.figure(figsize=(15, 8.2), dpi=130)
gs = fig.add_gridspec(2, 3, height_ratios=[1.25, 1])
for i, (fn, ttl) in enumerate((("ev350_top_hatch_measured.png", "EV350E 위 (공식 렌더, 측정 0.50)"),
                               ("gv500c_top_hatch_measured.jpg", "GV500C 위 (공식 렌더, 측정 0.58)"))):
    ax = fig.add_subplot(gs[0, i]); ax.imshow(Image.open(RES / fn)); ax.axis("off"); ax.set_title(ttl, fontsize=9)
ax = fig.add_subplot(gs[0, 2]); draw(ax, closed, basis("top") @ np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.]]).T if False else np.array([[0, -1, 0], [-1, 0, 0], [0, 0, 1.]]))
ax.set_xlim(-95, 95); ax.set_ylim(-780, 15); ax.set_aspect("equal"); ax.axis("off"); ax.set_title(f"우리 (새, 기수 위) — {(xr - 13) / 765:.2f}", fontsize=9)
ax = fig.add_subplot(gs[1, :])
names = ["EV460 (개구부)", "EV350E", "GV500C", "우리 지금", "우리 새 (A+B)"]
vals = [0.43, 0.50, 0.58, 230 / 765, (xr - 13) / 765]
cols = ["#9aa0a6", "#9aa0a6", "#9aa0a6", "#c9ccd1", "#2b78d0"]
ax.barh(names, vals, color=cols, height=0.55)
for i, v in enumerate(vals): ax.text(v + 0.006, i, f"{v:.2f}", va="center", fontsize=9, color="#222")
ax.axvspan(0.43, 0.58, color="#9aa0a6", alpha=0.12)
ax.set_xlim(0, 0.7); ax.set_xlabel("해치 길이 / 동체 길이 (Mugin = 사진 픽셀 측정)")
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.invert_yaxis(); ax.grid(axis="x", alpha=0.25)
fig.suptitle("Mugin 해치 비율 vs 우리 — 회색 띠 = Mugin 측정 범위 0.43–0.58", fontsize=11)
fig.tight_layout(); fig.savefig(HERE / "compare_mugin.png", bbox_inches="tight"); plt.close(fig); print("저장 compare_mugin.png")

# ---------- v2 열기 동작 (검토 1): y 0 단면, 닫힘 vs A 8° (지붕 뒤 모서리 축) — check_motion.json 값 표시
ck = json.load(open(HERE / "check_motion.json", encoding="utf-8"))
pv = ck["open_A"]["pivots"]["P0 지붕 뒤 모서리"]
def rotA(tri, deg):
    a = np.radians(deg); c, s_ = np.cos(a), np.sin(a)
    X = tri[..., 0] - pv[0]; Z = tri[..., 2] - pv[1]
    out = tri.copy(); out[..., 0] = pv[0] + X * c - Z * s_; out[..., 2] = pv[1] + X * s_ + Z * c
    return out
fig, axs = plt.subplots(1, 2, figsize=(16, 5.2), dpi=150, gridspec_kw={"width_ratios": [2.2, 1]})
for ax, (xl, yl) in zip(axs, (((-5, 240), (-20, 95)), ((0, 40), (0, 32)))):
    for tri, c, lw in ((fus_new, C_OLD, 1.0), (rails, C_RAIL, 1.0), (HB, C_B, 1.0), (HA, C_A, 1.6)):
        S_ = slice_mesh(tri, 1, 0.0)
        if len(S_): ax.add_collection(LineCollection(S_[:, :, [0, 2]], colors=[c], linewidths=lw))
    S_ = slice_mesh(rotA(HA, 8.0), 1, 0.0)
    ax.add_collection(LineCollection(S_[:, :, [0, 2]], colors=["#d0342c"], linewidths=1.0, linestyles="--"))
    ax.plot([pv[0]], [pv[1]], "ko", ms=4)
    ax.set_xlim(*xl); ax.set_ylim(*yl); ax.set_aspect("equal"); ax.grid(alpha=0.25, lw=0.5)
sw = ck["open_A"]["interference_mm3"]
axs[0].set_title("y 0 단면: 파랑 = A 닫힘, 빨강 점선 = A 를 8° 들었을 때 (검정 점 = 축, 지붕 덧판 뒤 모서리)", fontsize=9)
axs[1].set_title("기수 확대 — 축 앞에는 혀만 있고 이음선이 없음", fontsize=9)
txt = "간섭 부피 mm³ (0–10°, check_motion.py):\n" + "\n".join(f"{k}: {max(v):.3f} (최대)" for k, v in sw.items())
axs[0].text(2, 88, txt, fontsize=7.5, va="top", family="Malgun Gothic")
fig.tight_layout(); fig.savefig(HERE / "open_motion.png", bbox_inches="tight"); plt.close(fig); print("저장 open_motion.png")
