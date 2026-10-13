"""run_spar.py — 해석 4: 날개 스파 (카본) 뿌리 굽힘 · 바깥 스파 여유 (비행 하중, 관성 경감, 전체 보 모델).

    python run_spar.py   → results/spar.json, img/spar_moment.png
경우 (모두 극한 = 제한 × 1.5):
  F1 돌풍 3.8 g (제한) → 5.7 g, 양력만 (리프트 모터 끔)
  F2 computeDesign 기준 6 g (= 4 g × 1.5), 비교용
  F3 호버 최대 추력 × 1.5 (리프트 모터 4개 Tmax × 1.5, 날개 양력 0) → 동체가 매달린 '착지와 같은 부호'
  F4 천이 (제한 1.5 g × 1.5 = 2.25 g, 날개 60 % + 리프트 40 %)
양력 분포: Schrenk (직사각 날개, 0.5 · (직사각 + 타원)), 주스파 절점에. 날개 끝 (y 926–1025) 몫은 스파 끝 절점에.
동체 강체 절점을 고정 → 반력이 0 에 가까운지 확인 (관성 경감 평형).
겹침 구간 (y 287–362, 바깥 스파가 중앙 스파 속): 모멘트를 두 관 EI 비로 나눔 + 양 끝 고리 지압 (짝힘 간격 60 mm).
Pratt 돌풍 하중 계수 (참고): CS-23 식, U_de 10 / 15.24 m/s.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import scipy.sparse.linalg as spla

sys.path.insert(0, str(Path(__file__).resolve().parent))
from airframe_model import build, group_max, spar_overlap_split  # noqa: E402
from materials import CARBON_TUBE as CF, PLA, G_MM  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"; IMG = HERE / "img"


def pratt(V, Ude, m=8.9, S=0.48175, c=0.235, a=5.0, rho=1.225):
    ws = m * 9.81 / S
    mu = 2 * ws / (rho * c * a * 9.81)
    Kg = 0.88 * mu / (5.3 + mu)
    return 1 + Kg * rho * Ude * V * a / (2 * ws), Kg, mu


def solve_flight(md, n_ult, wing_frac, motor_frac=0.0, Tmotor_each=None):
    gm = md.meta["geom"]
    S = gm["spar"]
    W = md.total_mass() * G_MM          # N (t·mm/s² = N)
    F = np.zeros(6 * md.nn)
    F[2::6] -= n_ult * md.m[2::6] * G_MM   # 관성 (아래)
    # 양력 (날개 몫)
    L_tot = wing_frac * n_ult * W
    b2 = gm["wing"]["b"] / 2
    nodes = [i for i, p in enumerate(md.X) if abs(p[0] - S["x"]) < 1e-6 and abs(p[2] - S["z"]) < 1e-6]
    ys = np.array([md.X[i][1] for i in nodes])
    order = np.argsort(ys)
    nodes = [nodes[i] for i in order]; ys = ys[order]
    # 각 절점의 지배 폭 (끝 절점은 날개 끝까지)
    edges = np.concatenate([[-b2], (ys[1:] + ys[:-1]) / 2, [b2]])
    yy = np.linspace(-b2, b2, 4001)
    sch = 0.5 * (1 + 4 / math.pi * np.sqrt(np.clip(1 - (2 * yy / gm["wing"]["b"]) ** 2, 0, 1)))
    cum = np.concatenate([[0], np.cumsum((sch[1:] + sch[:-1]) / 2 * np.diff(yy))])
    tot = cum[-1]
    for i, nd in enumerate(nodes):
        part = (np.interp(edges[i + 1], yy, cum) - np.interp(edges[i], yy, cum)) / tot
        F[6 * nd + 2] += L_tot * part
    # 리프트 모터 추력
    if motor_frac > 0 or Tmotor_each:
        T = Tmotor_each if Tmotor_each else motor_frac * n_ult * W / 4
        for k in ("Mf", "Mr"):
            for s in ("R", "L"):
                F[6 * md.tags[f"{k}_{s}"] + 2] += T
    nF = md.tags["fus"]
    fixed = np.arange(6 * nF, 6 * nF + 6)
    free = np.setdiff1d(np.arange(6 * md.nn), fixed)
    u = np.zeros(6 * md.nn)
    u[free] = spla.spsolve(md.K[free][:, free].tocsc(), F[free])
    R = md.K @ u - F
    st = md.fast_stress(u)
    out = {"n_ult": n_ult, "wing_frac": wing_frac, "L_wing_N": L_tot, "fus_reaction": R[fixed].round(2).tolist(),
           "unbalance_vs_W": float(abs(R[6 * nF + 2]) / (n_ult * W))}
    for g in ("spar_c", "spar_o", "spar_r", "boom"):
        out[g] = group_max(md, st, g)
    ov = spar_overlap_split(md, st)
    out["ov_centre_tube"] = max(a for a, b in ov); out["ov_outer_tube"] = max(b for a, b in ov)
    # 겹침 구간 모멘트 (y 287 / 362 근처 요소) → 고리 지압
    Mjoin = 0.0
    prof = []
    for i, e in enumerate(md.els):
        if e[4].startswith(("spar_c_R", "spar_ov_R", "spar_o_R")):
            ym = (md.X[e[0]][1] + md.X[e[1]][1]) / 2
            prof.append((ym, float(st["M"][i]) / 1000, e[4]))
            if e[4].startswith("spar_o_R") and ym < 380:
                Mjoin = max(Mjoin, float(st["M"][i]))
    prof.sort()
    out["moment_profile_Nm"] = prof
    out["M_at_overlap_end_Nm"] = Mjoin / 1000
    # 고리: 바깥 스파 모멘트 M 을 두 고리 (15 mm, 가운데 간격 60) 의 지압 짝힘으로 → F = M / 60, p = F / (18 × 15)
    Fr = Mjoin / 60.0
    out["ring_force_N"] = Fr
    out["ring_bearing_MPa"] = Fr / (18.0 * 15.0)
    out["fus_dz_tip"] = float(u[6 * max(nodes, key=lambda i: md.X[i][1]) + 2])
    return out


def run():
    md = build()
    W = md.total_mass() * G_MM
    gm = md.meta["geom"]
    Tmax = gm["lift"]["Tmax"]
    cases = {
        "F1_gust_3p8g_x1.5": solve_flight(md, 3.8 * 1.5, 1.0),
        "F2_cD_6g": solve_flight(md, 6.0, 1.0),
        "F3_hover_Tmax_x1.5": solve_flight(md, 4 * 1.5 * Tmax / W, 0.0, Tmotor_each=1.5 * Tmax),
        "F4_transition_2.25g": solve_flight(md, 2.25, 0.6, motor_frac=0.4),
    }
    md0 = build({"rib_scale": 1e-4})      # 보수: 뒤스파 분담 없음 (주스파 혼자)
    cases["F1_gust_3p8g_x1.5_mainonly"] = solve_flight(md0, 3.8 * 1.5, 1.0)
    cases["F2_cD_6g_mainonly"] = solve_flight(md0, 6.0, 1.0)
    res = {"W_N": W, "Tmax_each_N": Tmax, "pratt": {}, "cases": cases}
    for V, U in ((18.0, 10.0), (20.0, 15.24), (28.0, 7.62), (28.0, 15.24)):
        n, Kg, mu = pratt(V, U)
        res["pratt"][f"V{V:.0f}_U{U}"] = {"n": round(n, 2), "Kg": round(Kg, 3), "mu_g": round(mu, 1)}
    # 여유 (σ 허용 350)
    summ = {}
    for k, c in cases.items():
        summ[k] = {"centre_MPa": round(c["spar_c"]["val"], 1), "centre_y": c["spar_c"]["x"][1],
                   "overlap_centre_MPa": round(c["ov_centre_tube"], 1), "overlap_outer_MPa": round(c["ov_outer_tube"], 1),
                   "outer_MPa": round(c["spar_o"]["val"], 1), "outer_y": c["spar_o"]["x"][1],
                   "rear_MPa": round(c["spar_r"]["val"], 1),
                   "margin_centre": round(CF["sig_allow"] / max(c["spar_c"]["val"], c["ov_centre_tube"]), 2),
                   "margin_outer": round(CF["sig_allow"] / max(c["spar_o"]["val"], c["ov_outer_tube"]), 2),
                   "ring_bearing_MPa": round(c["ring_bearing_MPa"], 1), "ring_margin": round(PLA["bearing_allow"] / max(c["ring_bearing_MPa"], 1e-6), 2),
                   "tip_dz_mm": round(c["fus_dz_tip"], 1), "unbalance": round(c["unbalance_vs_W"], 3)}
    res["summary"] = summ
    json.dump(res, open(OUT / "spar.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=float)
    # 그림: 스파 모멘트 분포
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = "Malgun Gothic"; plt.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(figsize=(8, 4.2))
    for k, c in cases.items():
        p = c["moment_profile_Nm"]
        ax.plot([q[0] for q in p], [q[1] for q in p], label=k)
    for y_, t_ in ((287, "겹침 시작"), (362, "중앙 스파 끝"), (365, ""), (926, "스파 끝")):
        ax.axvline(y_, color="0.7", lw=0.8)
        if t_:
            ax.text(y_ + 4, ax.get_ylim()[1] * 0.92 if ax.get_ylim()[1] > 0 else 1, t_, fontsize=8, color="0.4")
    ax.set_xlabel("y (mm, 오른쪽 반날개)"); ax.set_ylabel("주스파 굽힘 모멘트 (N·m)")
    ax.set_title("주스파 모멘트 분포 (극한 하중, 관성 경감, 전체 보 모델)")
    ax.legend(fontsize=8); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(IMG / "spar_moment.png", dpi=120); plt.close(fig)
    print(json.dumps({"summary": summ, "pratt": res["pratt"]}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True); IMG.mkdir(exist_ok=True)
    run()
