"""compare_ref.py — GV293 사진 윤곽 vs 개념 꼬리 (같은 축척) → concept/compare_ref.png

윗줄: 사진 위에 개념 꼬리 윤곽. 개념을 GV293 크기로 키움 (MAC 비 331/235 = 1.409) — 모양 비교.
      측면 = GV400 2023 (GV293 과 같은 꼬리, measure.py 와 같은 축척 2.499 mm/px, 기준점 = 가까운 핀 뿌리 LE · 붐 윗면)
      정면 = GV293 2023 콜라주 (k = 0.241 px/mm, 기준 = 미익 윗면 · 가운데)
아랫줄: 실제 mm (같은 축척) — GV293 측정 윤곽(검정) vs 개념(파랑), 기준 = 핀 뿌리 LE · 붐 윗면 / 붐 윗면 · 가운데
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
REF = OUT.parent / "ref"
sys.path.insert(0, str(HERE))
import rlib as R  # noqa: E402
import tailgen as TG  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

P = TG.TP()
RAW = json.load(open(OUT.parent / "work" / "measure_raw.json", encoding="utf-8"))
FIN = RAW["final"]
tri, pidx, names, npr = R.load_concept()
SC = 331.0 / 235.0          # GV293 MAC / 우리 MAC

side_parts = [n for n in names[:npr] if not n.endswith("_L") and not n.endswith("EL")]
side_tri = np.concatenate([tri[pidx == names.index(n)] for n in side_parts])
front_tri = np.concatenate([tri[pidx == i] for i in range(npr)])


def mask_from(tri2d, size):
    im = Image.new("L", size, 0)
    d = ImageDraw.Draw(im)
    for t in tri2d:
        d.polygon([tuple(p) for p in t], fill=255)
    return np.asarray(im) > 0


def overlay(ax, img, tri2d, color="#ff2a2a"):
    ax.imshow(img)
    m = mask_from(tri2d, img.size)
    ax.contourf(m.astype(float), levels=[0.5, 1.5], colors=[color], alpha=0.22)
    ax.contour(m.astype(float), levels=[0.5], colors=[color], linewidths=1.6)
    ax.set_axis_off()


# ---------------- 측면 사진
S = dict(box=(1640, 1260, 1920, 1470), up=4)
side_img = Image.open(REF / "src" / "GV400_2023_edition.jpg").convert("RGB").crop(S["box"])
side_img = side_img.resize((side_img.width * S["up"], side_img.height * S["up"]), Image.LANCZOS)
mmpx = RAW["side"]["scale_mm_per_px"]
ax0, az0 = 1779.0, 1409.0                     # 가까운 핀 뿌리 LE x, 붐 윗면 y (원본 px)


def side_px(tri3):
    x = ax0 + (tri3[:, :, 0] - P.X0) * SC / mmpx
    y = az0 - (tri3[:, :, 2] - (P.zB + P.rB)) * SC / mmpx
    return np.stack([(x - S["box"][0]) * S["up"], (y - S["box"][1]) * S["up"]], -1)


# ---------------- 정면 사진
F = dict(box=(330, 200, 650, 345), up=5)
front_img = Image.open(REF / "src" / "GV293_2023_edition_collage.png").convert("RGB").crop(F["box"])
front_img = front_img.resize((front_img.width * F["up"], front_img.height * F["up"]), Image.LANCZOS)
sL, sR = RAW["front"]["slope_L"], RAW["front"]["slope_R"]
xL_top = 370.5 + sL * (322 - 250)
xR_top = 609 - sR * (322 - 250)
cx = (xL_top + xR_top) / 2
k = float(np.mean([s["k_px_per_mm"] for s in RAW["front"]["solutions"]]))
z_top = P.zm + P.t / 2


def front_px(tri3):
    x = cx + tri3[:, :, 1] * SC * k
    y = 250.0 - (tri3[:, :, 2] - z_top) * SC * k
    return np.stack([(x - F["box"][0]) * F["up"], (y - F["box"][1]) * F["up"]], -1)


fig = plt.figure(figsize=(18, 12.5))
gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 0.85])
a = fig.add_subplot(gs[0, 0])
overlay(a, side_img, side_px(side_tri))
a.set_title(f"측면 사진 (GV400 2023 = GV293 꼬리) + 개념 윤곽 ×{SC:.2f} (MAC 비, 빨강)\n기준: 가까운 핀 뿌리 LE · 붐 윗면, 축척 {mmpx:.2f} mm/px (measure.py)", fontsize=10)
b = fig.add_subplot(gs[0, 1])
overlay(b, front_img, front_px(front_tri))
b.set_title(f"정면 사진 (GV293 2023) + 개념 윤곽 ×{SC:.2f} (MAC 비, 빨강)\n기준: 미익 윗면 · 가운데, k {k:.3f} px/mm (붐 간격 950 가정). 개념이 넓어 보이는 것 = 우리 붐 간격/MAC 가 8 % 큼", fontsize=10)

# ---------------- 실제 mm (같은 축척)
c = fig.add_subplot(gs[1, 0])
d = fig.add_subplot(gs[1, 1])
# GV293 측정 윤곽 (옆): 기준 = 핀 뿌리 LE, 붐 윗면 = 0
h, cr, ct = FIN["fin_h_boomtop"], FIN["fin_chord_root"], FIN["fin_chord_top"]
sLE, sTE = math.tan(math.radians(FIN["sweep_LE_deg"])), math.tan(math.radians(FIN["sweep_TE_deg"]))
st = FIN["stab_t"]
fin_poly = np.array([[0, 0], [h * sLE, h], [h * sLE + ct, h], [cr + h * sTE * 0 + (h * sTE), h], [cr, 0]])
fin_poly = np.array([[0, 0], [h * sLE, h], [cr + h * sTE, h], [cr, 0], [0, 0]])
c.plot(fin_poly[:, 0], fin_poly[:, 1], color="k", lw=1.6, ls="--")
c.plot([h * sLE, cr + h * sTE], [h - st, h - st], color="k", lw=0.8, ls="--")
bd = FIN["boom_d"]
c.plot([-250, cr + h * sTE], [0, 0], color="k", lw=0.8, ls=":")
c.plot([-250, cr + 10], [-bd, -bd], color="k", lw=0.8, ls=":")
c.text(-245, -bd + 5, f"GV293 붐 Ø{bd:.0f}", fontsize=8)
zz = np.array([0.08, 0.9]) * h
hx = zz * sLE + (1 - FIN["rudder_ratio"]) * (cr + zz * (sTE - sLE))
c.plot(hx, zz, color="k", lw=0.7, ls="--")
c.text(hx[1] + 4, zz[1], f"러더 {FIN['rudder_ratio']:.2f} c", fontsize=7)
# 개념 (옆 투영, 오른쪽 부품) 실제 mm
sp = side_tri.copy()
sp2 = np.stack([sp[:, :, 0] - P.X0, sp[:, :, 2] - (P.zB + P.rB)], -1)
from matplotlib.collections import PolyCollection  # noqa: E402
c.add_collection(PolyCollection(sp2, facecolors=(0.25, 0.47, 0.8, 0.35), edgecolors="none"))
c.plot([-250, 300], [-2 * P.rB, -2 * P.rB], color="#3b6fb6", lw=0.8, ls=":")
c.text(-245, -2 * P.rB + 4, f"우리 붐 Ø{2 * P.rB:.0f}", fontsize=8, color="#3b6fb6")
c.set_aspect("equal"); c.set_xlim(-260, 330); c.set_ylim(-80, 330); c.grid(True, lw=0.3, alpha=0.5)
c.set_xlabel("x - 핀 뿌리 LE (mm)"); c.set_ylabel("z - 붐 윗면 (mm)")
c.set_title("옆 — 실제 mm 같은 축척: GV293 측정 (검정 점선) vs 개념 (파랑)", fontsize=10)
c.legend(handles=[Line2D([], [], color="k", ls="--", label=f"GV293: 높이 {h:.0f}, 시위 {cr:.0f}/{ct:.0f}, 후퇴 {FIN['sweep_LE_deg']:.0f}°/{FIN['sweep_TE_deg']:.0f}°"),
                  Line2D([], [], color="#3b6fb6", lw=6, alpha=0.5,
                         label=f"개념: 높이 {P.zm + P.t / 2 - P.zB - P.rB:.0f}, 시위 {P.c_root:.0f}/{P.ch:.0f}, 후퇴 {P.swLE:.0f}°/{P.swTE:.0f}°")],
         fontsize=8, loc="upper right")
# 정면 실제 mm: 기준 = 가운데, 붐 윗면 = 0
yb_g, cant = 950 / 2, math.radians(FIN["cant_deg"])
hb = FIN["fin_h_boomcenter"]
for s in (-1, 1):
    d.plot([s * yb_g, s * (yb_g - hb * math.tan(cant))], [-bd / 2, hb - bd / 2], color="k", lw=1.6, ls="--")
    d.add_patch(plt.Circle((s * yb_g, -bd / 2), bd / 2, fill=False, color="k", ls="--"))
yt = yb_g - hb * math.tan(cant)
d.plot([-yt, yt], [h, h], color="k", lw=1.6, ls="--")
d.plot([-FIN["stab_outer_width"] / 2, FIN["stab_outer_width"] / 2], [h + 12, h + 12], color="k", lw=0.8)
d.text(0, h + 16, f"GV293 바깥폭 {FIN['stab_outer_width']:.0f}", ha="center", fontsize=8)
fp = front_tri.copy()
fp2 = np.stack([fp[:, :, 1], fp[:, :, 2] - (P.zB + P.rB)], -1)
d.add_collection(PolyCollection(fp2, facecolors=(0.25, 0.47, 0.8, 0.35), edgecolors="none"))
M = json.load(open(OUT / "metrics.json", encoding="utf-8"))
ow = M["geometry"]["stab_outer_width_fin_lines"]
d.plot([-ow / 2, ow / 2], [P.zm + P.t / 2 - P.zB - P.rB - 30] * 2, color="#3b6fb6", lw=0.8)
d.text(0, P.zm + P.t / 2 - P.zB - P.rB - 26, f"개념 바깥폭 {ow:.0f}", ha="center", fontsize=8, color="#3b6fb6")
d.set_aspect("equal"); d.set_xlim(-560, 560); d.set_ylim(-80, 340); d.grid(True, lw=0.3, alpha=0.5)
d.set_xlabel("y (mm)"); d.set_ylabel("z - 붐 윗면 (mm)")
d.set_title(f"정면 — 실제 mm 같은 축척: GV293 (붐 간격 950, 기울기 {FIN['cant_deg']:.0f}°) vs 개념 (붐 간격 730, 기울기 {P.cant:.0f}°)", fontsize=10)
fig.suptitle("GV293 꼬리 (사진·측정) vs GV293식 개념 — 윗줄 MAC 비로 키워 모양 비교, 아랫줄 실제 크기", fontsize=13)
fig.tight_layout()
fig.savefig(OUT / "compare_ref.png", dpi=100)
print("ok")
