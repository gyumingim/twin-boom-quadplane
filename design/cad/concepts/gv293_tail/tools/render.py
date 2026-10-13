"""render.py — side/front/top/iso.png, compare_current.png (CPU, matplotlib)"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
sys.path.insert(0, str(HERE))
import rlib as R  # noqa: E402
import tailgen as TG  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

P = TG.TP()
M = json.load(open(OUT / "metrics.json", encoding="utf-8"))
Gm = R.G
L, PU, W, BO = Gm["lift"], Gm["push"], Gm["wing"], Gm["boom"]
tri, pidx, names, npr = R.load_concept()
groups_new = [(tri[pidx == i], R.part_color(n), 1.0) for i, n in enumerate(names)]
bg_wing = R.load_cache(["wing_*.npz"], xmin=560)
bg_boom = R.load_cache(["ref__nodes_ref_boom_*.npz"], xmin=600)
bg_fus = R.load_cache(["fus_tail.npz"], xmin=600)
cur_tail = R.load_cache(["tail_*.npz"])
cur_carb = R.load_cache(["ref__tail_ref_*.npz"])
BG = [(bg_wing, R.COL["bg"], 1.0), (bg_boom, (0.35, 0.35, 0.35), 1.0), (bg_fus, (0.86, 0.86, 0.86), 1.0)]
legend_new = [Patch(color=R.COL["tail"], label="핀·수평판 출력 조각"), Patch(color=R.COL["ctrl"], label="승강타·방향타"),
              Patch(color=R.COL["small"], label="덮개·마개·붐 플러그"), Patch(color=R.COL["carbon"], label="카본 봉·붐"),
              Line2D([], [], color="#c0392b", lw=1.5, label=f'뒤 리프트 프롭 원판 Ø{L["D"]:.0f} (z {L["zProp"]})'),
              Line2D([], [], color="#e67e22", lw=1.5, label=f'푸셔 프롭 Ø{2 * PU["R"]:.0f} (x {PU["x"]})')]
C = M["clearance"]
TV = M["tail_volume"]
GEO = M["geometry"]


def finish(ax, xl, yl, xlabel, ylabel, title):
    ax.set_xlim(*xl); ax.set_ylim(*yl); ax.set_xlabel(xlabel); ax.set_ylabel(ylabel)
    ax.grid(True, lw=0.3, alpha=0.5); ax.set_title(title, fontsize=11)


def side_png():
    fig, ax = plt.subplots(figsize=(15, 8.2))
    Mv = R.draw(ax, BG + groups_new, "side")
    R.disks(ax, Mv)
    tip = PU["z"] + PU["R"]
    zu = C["stab_under_above_pusher_tip"]["z_under_min"]
    ax.plot([PU["x"], 1500], [tip, tip], color="#e67e22", lw=0.8, ls="--")
    xw = np.linspace(PU["x"], 1500, 10)
    ax.plot(xw, tip + 20 + (xw - PU["x"]) * math.tan(math.radians(6)), color="#e67e22", lw=0.8, ls=":")
    ax.text(1100, tip + 20 + (1100 - PU["x"]) * math.tan(math.radians(6)) - 9, "푸셔 후류 6° 선 + 20", color="#b35900", fontsize=8)
    ax.annotate("", (1480, zu), (1480, tip), arrowprops=dict(arrowstyle="<->", lw=0.9))
    ax.text(1484, (zu + tip) / 2, f'푸셔 끝 ↔ 수평판 아랫면\n{C["stab_under_above_pusher_tip"]["new"]:.1f} (지금 69.6)', fontsize=8, va="center")
    de = L["xr"] + L["R"]
    ax.annotate("", (P.X0, P.zB + P.rB), (de, P.zB + P.rB), arrowprops=dict(arrowstyle="<->", lw=0.9))
    ax.text(de - 2, P.zB + P.rB - 14, f"{P.X0 - de:.1f}", fontsize=8)
    g = C["rear_disk_3D_min_gap"]
    ax.plot([g["at"][0]], [g["at"][2]], "o", color="#c0392b", ms=4)
    ax.text(g["at"][0] - 120, g["at"][2] + 8, f'원판 3D 최소 틈 {g["new"]:.1f} (지금 {g["current"]:.1f})', fontsize=8, color="#8e2b20")
    # 후퇴각 표시
    z0, z1 = P.z_r, P.T1[1]
    ax.plot([P.x_le(z0), P.x_le(z0)], [z0, z1], color="k", lw=0.5, ls=":")
    ax.text(P.x_le(z0) - 70, (z0 + z1) / 2, f"LE 후퇴 {P.swLE:.0f}°\nTE 후퇴 {P.swTE:.0f}°", fontsize=8)
    for z, lab in ((P.zB - P.rB, "붐 아랫면"), (P.zB + P.rB, "붐 윗면"), (P.zm + P.t / 2, "수평판 윗면"), (P.zm - P.t / 2, "수평판 아랫면")):
        ax.axhline(z, color="k", lw=0.35, ls=":")
        ax.text(1503, z, f"{lab} z {z:.1f}", fontsize=7, va="center")
    ax.text(P.xs, P.zm + P.t / 2 + 8, f"수평판 LE x {P.xs:.0f} · 시위 {P.ch:.0f} · TE x {P.xs + P.ch:.0f}", fontsize=8)
    ax.annotate(f"핀 뿌리 시위 {P.c_root:.0f} (붐 윗면 높이)\n핀 위 시위 = 수평판 시위 {P.ch:.0f}", (P.X0 + 40, P.zB + P.rB + 2), (1040, 22),
                fontsize=8, arrowprops=dict(arrowstyle="->", lw=0.7))
    ax.annotate("포드 앞끝 x %.0f (붐 나사 x %.0f·%.0f 지금 그대로)" % (P.pod_x0, *P.pod_screw_x), (P.pod_x0, P.zB - P.rB), (1010, 5),
                fontsize=8, arrowprops=dict(arrowstyle="->", lw=0.7))
    ax.legend(handles=legend_new, fontsize=7.5, loc="upper left")
    finish(ax, (900, 1600), (-10, 330), "x (mm, 코 끝 0)", "z (mm)",
           f"GV293식 꼬리 개념 — 옆 (오른쪽에서, x-z)   Vh {TV['Vh']['new']:.3f} (지금 {TV['Vh']['current']:.3f}) · "
           f"Vv {TV['Vv_eff_cant']['new']:.4f} 기울기 보정 (지금 {TV['Vv_eff_cant']['current']:.4f})")
    fig.tight_layout(); fig.savefig(OUT / "side.png", dpi=120); plt.close(fig)


def front_png():
    fig, ax = plt.subplots(figsize=(14, 7.2))
    Mv = R.draw(ax, BG + groups_new, "front")
    R.disks(ax, Mv)
    for s in (-1, 1):
        ax.add_patch(plt.Circle((s * BO["y"], BO["z"]), BO["r"], fill=False, color="#333", lw=0.8))
        yb_top = P.yb - (P.zm - P.zB) * math.tan(P.a)
        ax.plot([s * P.yb, s * yb_top], [P.zB, P.zm], color="k", lw=0.6, ls="--")
    ax.annotate(f"핀 안쪽 기울기 {P.cant:.0f}° (GV293 측정 15°)", (P.yb - 40, 150), (380, 200), fontsize=9,
                arrowprops=dict(arrowstyle="->", lw=0.7))
    ax.annotate("", (-P.Bfc / 2, P.zm), (P.Bfc / 2, P.zm), arrowprops=dict(arrowstyle="<->", lw=0.8))
    ax.text(0, P.zm - 16, f"핀 중심 사이 {P.Bfc:.0f} (수평판 시위면)", ha="center", fontsize=8)
    ow = GEO["stab_outer_width_fin_lines"]
    ax.annotate("", (-ow / 2, P.zm + P.t / 2 + 24), (ow / 2, P.zm + P.t / 2 + 24), arrowprops=dict(arrowstyle="<->", lw=0.8))
    ax.text(0, P.zm + P.t / 2 + 29, f"바깥폭 {ow:.0f} (핀 바깥선을 수평판 윗면까지 연장, GV293 측정과 같은 정의) = 붐 간격 {2 * P.yb:.0f} × {ow / (2 * P.yb):.2f} (GV293 0.88)", ha="center", fontsize=8)
    tip = PU["z"] + PU["R"]
    ax.annotate("", (40, P.zm - P.t / 2), (40, tip), arrowprops=dict(arrowstyle="<->", lw=0.8))
    ax.text(46, (P.zm + tip) / 2 - 10, f'{C["stab_under_above_pusher_tip"]["new"]:.1f}', fontsize=8)
    ax.text(0, -50, "뒤에서 본 그림 (화면 오른쪽 = 기체 오른쪽 +y)", ha="center", fontsize=8, color="#555")
    finish(ax, (-560, 560), (-70, 330), "y (mm)", "z (mm)",
           f"GV293식 꼬리 개념 — 정면 (y-z)   R {P.Rb:.0f} 굽힘 {90 - P.cant:.0f}°, 수평판 AR(핀 중심) {TV['stab_AR_fin_cc']}")
    fig.tight_layout(); fig.savefig(OUT / "front.png", dpi=120); plt.close(fig)


def top_png():
    fig, ax = plt.subplots(figsize=(11, 10))
    Mv = R.draw(ax, BG + groups_new, "top")
    R.disks(ax, Mv)
    ax.text(P.xs + P.ch + 8, 0, f"승강타 2분할\n(가운데 y 0)\n시위 {P.elev_frac * P.ch:.0f} = {P.elev_frac:.2f} c", fontsize=8, va="center")
    for s in (-1, 1):
        ax.plot([P.x_rod], [s * P.elev_servo_y], "s", color="#b03a2e", ms=4)
    ax.text(P.x_rod - 140, P.elev_servo_y, "승강타 서보 (반쪽마다)", fontsize=8, va="center")
    for s in (-1, 1):   # v2 수평판 이음 (C / R / L, 핀 토막)
        for y, lab in ((P.y_c, "이음 C↔R/L"), (P.y_j, "이음 ↔ 핀")):
            ax.plot([P.xs - 6, P.xs + P.elev_x - P.xs], [s * y, s * y], color="#1f3a93", lw=0.9, ls="--")
            if s > 0:
                ax.text(P.xs - 8, y, f"{lab} |y| {y:.0f}", fontsize=7, ha="right", va="center", color="#1f3a93")
    ax.text(P.xs + P.ch + 8, -P.y_es, f"승강타 조각 나눔 |y| {P.y_es:.0f}\n힌지봉 Ø3 은 y 0 에서 둘로", fontsize=7, va="center")
    ax.axvline(P.xs, color="k", lw=0.3, ls=":")
    ax.legend(handles=legend_new, fontsize=7.5, loc="lower left")
    finish(ax, (700, 1560), (-470, 470), "x (mm)", "y (mm)", "GV293식 꼬리 개념 — 위 (x-y)")
    fig.tight_layout(); fig.savefig(OUT / "top.png", dpi=110); plt.close(fig)


def iso_png():
    fig, axs = plt.subplots(1, 2, figsize=(17, 8))
    wing_all = R.load_cache(["wing_*.npz"])
    boom_all = R.load_cache(["ref__nodes_ref_boom_*.npz"])
    fus_all = R.load_cache(["fus_*.npz"])
    near = [(R.load_cache(["ref__nodes_ref_boom_*.npz"], xmin=1000), (0.35, 0.35, 0.35), 1.0)]
    Mv = R.draw(axs[0], near + groups_new, ("iso", -140, 24))
    for s in (-1, 1):
        R.proj_line(axs[0], R.circle3((L["xr"], s * W["yb"], L["zProp"]), L["R"], (0, 0, 1)), Mv, color="#c0392b", lw=1.0)
    axs[0].autoscale_view(); axs[0].set_axis_off(); axs[0].set_title("꼬리 가까이 — 뒤·오른쪽 위에서 (빨강 = 뒤 리프트 프롭 원판)", fontsize=10)
    far = [(wing_all, R.COL["bg"], 1.0), (boom_all, (0.35, 0.35, 0.35), 1.0), (fus_all, (0.86, 0.86, 0.86), 1.0)]
    Mv = R.draw(axs[1], far + groups_new, ("iso", -35, 22), Lmax=25.0)
    R.disks(axs[1], Mv, lw=0.9)
    axs[1].autoscale_view(); axs[1].set_axis_off(); axs[1].set_title("기체 전체 — 앞·오른쪽 위에서 (날개·붐·동체 = 회색)", fontsize=10)
    for ax in axs:
        ax.set_aspect("equal")
    axs[0].legend(handles=legend_new[:5], fontsize=7.5, loc="lower left")
    fig.suptitle("GV293식 ∩ 꼬리 개념 — 3D", fontsize=12)
    fig.tight_layout(); fig.savefig(OUT / "iso.png", dpi=110); plt.close(fig)


def compare_current_png():
    fig, axs = plt.subplots(2, 2, figsize=(17, 11.5), gridspec_kw={"height_ratios": [1, 1.05]})
    old = [(cur_tail, R.COL["old"], 0.55), (cur_carb, (0.3, 0.3, 0.3), 0.55)]
    new = [(t, c, 0.55) for t, c, _ in groups_new]

    def both(ax, view):
        # 지금 = 회색 채움, 새 = 파랑 반투명 위에
        Mv = R.draw(ax, BG[1:2] + old, view)
        R.draw(ax, new, view)
        R.disks(ax, Mv, lw=1.0)
    both(axs[0, 0], "side")
    finish(axs[0, 0], (1000, 1520), (0, 300), "x", "z", "옆 (x-z)")
    both(axs[0, 1], "front")
    finish(axs[0, 1], (-460, 460), (0, 300), "y (뒤에서)", "z", "정면 (y-z)")
    both(axs[1, 0], "top")
    finish(axs[1, 0], (1000, 1520), (-420, 420), "x", "y", "위 (x-y)")
    ax = axs[1, 1]; ax.set_axis_off()
    rows = [("항목", "지금", "새 개념"),
            ("Vh", f"{TV['Vh']['current']:.3f}", f"{TV['Vh']['new']:.3f}"),
            ("Vv (새 = 기울기 보정)", f"{TV['Vv_eff_cant']['current']:.4f}", f"{TV['Vv_eff_cant']['new']:.4f}"),
            ("수평판 시위 / 면적 dm²", f"120 / {TV['Sh_current_dm2']:.2f}", f"{P.ch:.0f} / {TV['Sh_dm2']:.2f}"),
            ("핀 중심 사이 / 바깥폭", "730 / 744", f"{P.Bfc:.0f} / {GEO['stab_outer_width_fin_lines']:.0f}"),
            ("핀 기울기 / LE·TE 후퇴", "0° / 8.6°·0°", f"{P.cant:.0f}° / {P.swLE:.0f}°·{P.swTE:.0f}°"),
            ("핀 뿌리 / 위 시위", "145 / 120", f"{P.c_root:.0f} / {P.ch:.0f}"),
            ("수평판 윗면 z / 아랫면 z", "268.9 / 254.5", f"{P.zm + P.t / 2:.1f} / {P.zm - P.t / 2:.1f}"),
            ("꼬리 팔 lh", f"{TV['lh_current']:.0f}", f"{TV['lh']:.0f}"),
            ("승강타 / 방향타 시위 비", "0.30 / 0.33~0.40", f"{P.elev_frac:.2f} / {P.rud_frac:.2f}"),
            ("승강타 서보", "1", "2 (반쪽마다)"),
            ("리프트 원판 3D 최소 틈", f"{C['rear_disk_3D_min_gap']['current']:.1f}", f"{C['rear_disk_3D_min_gap']['new']:.1f}"),
            ("푸셔 끝 ↔ 수평판 아랫면", "69.6", f"{C['stab_under_above_pusher_tip']['new']:.1f}"),
            ("출력 조각 수", "17", f"{npr}"),
            ("출력물 무게 (추정)", "355.8", f"{M['mass_est']['printed_new_total_g']:.1f}"),
            ("카본 (추정)", "106.4", f"{106.4 + M['mass_est']['carbon_delta_g']:.1f}")]
    tb = ax.table(cellText=rows[1:], colLabels=rows[0], loc="center", cellLoc="center", colWidths=[0.42, 0.25, 0.25])
    tb.auto_set_font_size(False); tb.set_fontsize(9.5); tb.scale(1, 1.55)
    for (r_, c_), cell in tb.get_celld().items():
        if r_ == 0:
            cell.set_facecolor("#dfe7f3")
    fig.legend(handles=[Patch(color=R.COL["old"], alpha=0.6, label="지금 꼬리 (viewer/cache 메시)"),
                        Patch(color=R.COL["tail"], alpha=0.6, label="새 개념 (반투명)")], loc="upper right", fontsize=9)
    fig.suptitle("지금 ∩ 꼬리 (회색) vs GV293식 개념 (색) — 같은 기체 좌표", fontsize=13)
    fig.tight_layout(); fig.savefig(OUT / "compare_current.png", dpi=105); plt.close(fig)


if __name__ == "__main__":
    which = sys.argv[1:] or ["side", "front", "top", "iso", "cmp"]
    if "side" in which: side_png()
    if "front" in which: front_png()
    if "top" in which: top_png()
    if "iso" in which: iso_png()
    if "cmp" in which: compare_current_png()
    print("ok")
