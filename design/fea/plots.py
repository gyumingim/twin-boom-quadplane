"""plots.py — 보고서 그림 (results/*.json → img/*.png). 색: dataviz 기본 범주 팔레트 (밝은 면) 순서대로."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
R = HERE / "results"; IMG = HERE / "img"
C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]
INK, MUTED, GRID = "#222222", "#6b6a63", "#e4e3dc"
plt.rcParams.update({"font.family": "Malgun Gothic", "axes.unicode_minus": False, "axes.edgecolor": MUTED,
                     "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED, "axes.grid": True,
                     "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False})


def hist_plot(B):
    cases = [("level", "수평 4발"), ("nose_up5_rear2", "기수 들림 5° (뒤 2발 먼저)"), ("roll5_side2", "옆 기울임 5°"), ("level_side_mu05", "수평 + 옆 미끄럼 1 m/s, μ 0.5")]
    fig, axs = plt.subplots(2, 1, figsize=(8.5, 6.2), sharex=True)
    for (k, lab), col in zip(cases, C):
        h = B["hard"][k]["hist"]
        t = [r[0] * 1000 for r in h]
        axs[0].plot(t, [r[1] for r in h], color=col, lw=2, label=lab)
        axs[1].plot(t, [r[2] for r in h], color=col, lw=2, label=lab)
    axs[0].set_ylabel("발 수직력 합 (N)"); axs[0].set_ylim(0, 2500)
    axs[0].text(0.5, 2350, "첫 0.5 ms 의 국부 충격 (약 5 kN) 은 잘라서 표시", fontsize=8, color=MUTED)
    axs[1].set_ylabel("붐 최대 굽힘+축 응력 (MPa)")
    axs[1].axhline(350, color=INK, lw=1, ls="--"); axs[1].text(1, 355, "카본 허용 350 MPa", fontsize=8, color=INK)
    axs[1].set_xlabel("시간 (ms)"); axs[1].set_xlim(0, 110)
    axs[0].legend(fontsize=8, frameon=False)
    axs[0].set_title("단단한 착지 1.5 m/s — 시간 적분 (전체 보 모델, 8.9 kg)", fontsize=11, color=INK)
    fig.tight_layout(); fig.savefig(IMG / "boom_hard_history.png", dpi=120); plt.close(fig)


def margins_plot(B, NC, EL, SP):
    H = B["hard"]
    worst = lambda key: max(r["time_max"].get(key, 0) for r in H.values())
    rows = [
        ("붐 (단단한 착지 최대)", 350 / max(r["boom_max"] for r in H.values())),
        ("다리 관 Ø16/14 (앞 미끄럼 μ0.5)", 350 / max(r["leg_max"] for r in H.values())),
        ("중앙 스파 (착지)", 350 / worst("spar_c")),
        ("바깥 스파 (착지, 옆 기울임)", 350 / worst("spar_o")),
        ("뒤 스파 Ø10/8 (착지)", 350 / worst("spar_r")),
        ("핀 스파 Ø8/6 (착지, 외피 무시)", 350 / worst("fin")),
        ("주스파 비행 6 g", SP["summary"]["F2_cD_6g_mainonly"]["margin_centre"]),
        ("바깥 스파 비행 6 g", SP["summary"]["F2_cD_6g_mainonly"]["margin_outer"]),
        ("주 클램프 인서트 (단단한, 강성 상한)", NC["cases"]["main"]["hard"]["insert_margin_vs_test"]),
        ("주 캡 다리 (단단한, UTS 63)", 63 / NC["cases"]["main"]["cap_hard"]["pxy"]["far_from_seats"]),
        ("엘보 보스 층간 (설계 μ0.5, 허용 12)", EL["cases"]["design_131N_side_mu05_out"]["margin_boss_z"]),
        ("엘보 보스 층간 (단단한 앞, UTS 31)", 31 / EL["cases"]["hard_fwd"]["boss_szz"]),
        ("엘보 비틀림 (설계 μ0.5, 지금)", EL["torsion"]["margin_design_now"]),
    ]
    fig, ax = plt.subplots(figsize=(8.5, 5.6))
    names = [r[0] for r in rows][::-1]; vals = [r[1] for r in rows][::-1]
    ax.barh(names, vals, color=C[0], height=0.6)
    for i, v in enumerate(vals):
        ax.text(v + 0.04, i, f"{v:.2f}", va="center", fontsize=8, color=INK)
    ax.axvline(1.0, color=INK, lw=1.2); ax.axvline(1.25, color=MUTED, lw=1, ls="--")
    ax.text(1.27, len(vals) - 0.6, "목표 1.25", fontsize=8, color=MUTED)
    ax.set_xlabel("여유 = 허용 / 계산 (1 미만 = 부족)")
    ax.set_title("항목별 여유 (모두 추정, 기준은 보고서 2절)", fontsize=11, color=INK)
    ax.grid(axis="y", visible=False)
    fig.tight_layout(); fig.savefig(IMG / "margins.png", dpi=120); plt.close(fig)


def variants_plot():
    labs = [("base", "지금 (기준)"), ("boom_25x22", "붐 Ø25/22"), ("leg_18x16", "다리 Ø18/16"), ("leg_18x16_boom_25x22", "다리 18/16 + 붐 25/22"),
            ("brace_150", "대각 버팀대"), ("legs_in_100_850", "다리 안쪽 x100/850"), ("legs_ends", "다리 붐 끝 x-50/1150"),
            ("clamp_soft_2000", "클램프 무름 (민감도)")]
    boom, leg, names = [], [], []
    for k, n in labs:
        f = R / ("boom_legs_base.json" if k == "base" else f"boom_legs_var_{k}.json")
        if not f.exists():
            continue
        d = json.load(open(f, encoding="utf-8"))
        cs = ["level", "nose_up5_rear2", "roll5_side2", "level_side_mu05", "level_fwd_mu05"]
        boom.append(max(d["hard"][c]["boom_max"] for c in cs if c in d["hard"]))
        leg.append(max(d["hard"][c]["leg_max"] for c in cs if c in d["hard"]))
        names.append(n)
    import numpy as np
    y = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    ax.barh(y - 0.19, boom, height=0.36, color=C[0], label="붐 최대")
    ax.barh(y + 0.19, leg, height=0.36, color=C[1], label="다리 관 최대")
    for i in range(len(names)):
        ax.text(boom[i] + 3, i - 0.19, f"{boom[i]:.0f}", va="center", fontsize=8, color=INK)
        ax.text(leg[i] + 3, i + 0.19, f"{leg[i]:.0f}", va="center", fontsize=8, color=INK)
    ax.set_yticks(y); ax.set_yticklabels(names); ax.invert_yaxis()
    ax.axvline(280, color=MUTED, ls="--", lw=1); ax.text(282, len(names) - 0.4, "350/1.25", fontsize=8, color=MUTED)
    ax.set_xlabel("단단한 착지 1.5 m/s 경우들 중 최대 응력 (MPa)")
    ax.set_title("설계 변경안 비교 (붐 · 다리 카본 응력)", fontsize=11, color=INK)
    ax.legend(frameon=False, fontsize=8, loc="lower right"); ax.grid(axis="y", visible=False)
    fig.tight_layout(); fig.savefig(IMG / "variants.png", dpi=120); plt.close(fig)


if __name__ == "__main__":
    B = json.load(open(R / "boom_legs_base.json", encoding="utf-8"))
    NC = json.load(open(R / "node_clamp.json", encoding="utf-8"))
    EL = json.load(open(R / "elbow.json", encoding="utf-8"))
    SP = json.load(open(R / "spar.json", encoding="utf-8"))
    hist_plot(B); margins_plot(B, NC, EL, SP); variants_plot()
