"""run_elbow.py — 해석 3: 다리 엘보 아래 반쪽 (gear_elbow_front_low_R, 뒤도 같은 모양) 3D FEA + 회전 방지 핀 / 비틀림 손계산.

    python run_elbow.py     → results/elbow.json, img/elbow_*.png
하중 (results/boom_legs_base.json 에서): 다리 관 위끝 (소켓 입구) 의 축력 N, 옆 힘 V (= 모멘트 / 다리 노출 길이).
소켓 안 지압 = 관을 강체로 보고 깊이 방향 직선 분포 q(s) (평형 두 식), 둘레는 cos 분포 (반원).
축력 = 소켓 지붕 (z 39~46) 에 위로. 지지 = 붐 홈 면 + 캡 나사 인서트 구멍 고정 (붐 · 캡 강체로 봄).
층 방향: 출력은 그린 그대로 (밑면 −z 쪽 베드, 소켓 축 = 출력 z) → 다리 굽힘은 층 사이 인장 σzz 로 감.
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solid_fea import mesh_step, Solid, robust_max, plot_surface  # noqa: E402
from materials import PLA, FRICTION, SCREW_M3, CARBON_TUBE  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"; IMG = HERE / "img"
XL, YL = 27.0, 365.0          # 앞 엘보 다리 축
YB, ZB, RG = 365.0, 54.5, 12.6
Z_MOUTH, DEPTH, R_SOCK = -1.0, 40.0, 8.1
L_CANT = 39.0 - 40.0 - (-185.0)   # 소켓 입구 → 땅 184 mm
H_AXIS = ZB - (-185.0)            # 붐 축 → 땅 239.5 mm
SCREWS = [(15.0, 347.0), (15.0, 383.0), (39.0, 347.0), (39.0, 383.0)]


def q_coeffs(V):
    """q(s) = A + B s (s: 입구 0 → 깊이 L), ∫q = V, ∫q s = −L_cant V."""
    L = DEPTH
    M = np.array([[L, L * L / 2], [L * L / 2, L ** 3 / 3]])
    A, B = np.linalg.solve(M, [V, -L_CANT * V])
    return A, B


def model():
    m = mesh_step("gear_elbow_front_low_R", h=1.8, hmin=0.6)
    s = Solid(m)
    x = s.fmid
    r_leg = np.hypot(x[0] - XL, x[1] - YL)
    sock = s.facets_where(lambda X: (np.abs(r_leg - R_SOCK) < 0.15) & (X[2] > Z_MOUTH - 0.1) & (X[2] < Z_MOUTH + DEPTH + 0.2))
    roof = s.facets_where(lambda X: (r_leg < R_SOCK - 0.05) & (X[2] > 38.5) & (X[2] < 39.6))   # 소켓 지붕 z 39 (그 위 z 42~ 는 붐 홈 바닥)
    r_bm = np.hypot(x[1] - YB, x[2] - ZB)
    groove = s.facets_where(lambda X: np.abs(r_bm - RG) < 0.12)
    ins = []
    for xs, ys in SCREWS:
        r = np.hypot(x[0] - xs, x[1] - ys)
        ins.append(s.facets_where(lambda X, r=r: (r > 1.9) & (r < 2.35) & (X[2] > 46.5) & (X[2] < 54.2)))
    return s, sock, roof, groove, np.concatenate(ins)


def apply_leg_load(s, sock, roof, N_ax, Vx, Vy):
    V = math.hypot(Vx, Vy)
    if V > 1e-9:
        d = np.array([Vx, Vy, 0.0]) / V
        A, B = q_coeffs(V)
        def t(x, n):
            ss = x[2] - Z_MOUTH
            q = A + B * ss
            # q > 0: 관이 +d 쪽 벽을 누름 (그 벽 바깥 법선 n 은 −d 쪽)
            nd = n[0] * d[0] + n[1] * d[1]
            c = np.clip(-np.sign(q) * nd, 0, None)
            p = 2 * np.abs(q) / (math.pi * R_SOCK) * c
            return -n * p
        b = s.add_traction(sock, t)
        R = s.resultant(b)
    else:
        R = np.zeros(3)
    if N_ax > 0:
        s.add_traction(roof, lambda x, n: -n, F_target=N_ax, comp=(0, 0, 1))
    return R


def frame_loads():
    B = json.load(open(OUT / "boom_legs_base.json", encoding="utf-8"))
    H = B["hard"]
    def leg(case, side="R", k="legF"):
        tm = H[case]["time_max"]
        return abs(tm[f"legbase_{k}_{side}_N"]), abs(tm[f"legbase_{k}_{side}_M"]), abs(tm[f"legbase_{k}_{side}_T"])
    out = {}
    for case in ("level", "nose_down5_front2", "level_side_mu05", "level_fwd_mu05", "roll5_side2"):
        if case in H:
            for k in ("legF", "legR"):
                for sd in ("R", "L"):
                    N, M, T = leg(case, sd, k)
                    out[f"{case}|{k}_{sd}"] = {"N": N, "M_Nmm": M, "T_Nmm": T}
    return out


def run():
    FL = frame_loads()
    def worst(pred, key):
        c = [(v[key], k) for k, v in FL.items() if pred(k)]
        return max(c) if c else (0.0, "")
    Nmax, Ncase = worst(lambda k: True, "N")
    Mside, Mside_case = worst(lambda k: "side" in k, "M_Nmm")
    Mfwd, Mfwd_case = worst(lambda k: ("fwd" in k) or k.startswith("level|") or "nose" in k, "M_Nmm")
    Nside = FL[Mside_case]["N"] if Mside_case else 0.0
    Nfwd = FL[Mfwd_case]["N"] if Mfwd_case else 0.0
    F_design = 6 * 8.9 * 9.81 / 4
    cases = {
        "design_131N_side_mu05_out": (F_design, 0.0, 0.5 * F_design),
        "design_131N_side_mu05_in": (F_design, 0.0, -0.5 * F_design),
        "hard_side_out": (Nside, 0.0, Mside / L_CANT),
        "hard_side_in": (Nside, 0.0, -Mside / L_CANT),
        "hard_fwd": (Nfwd, Mfwd / L_CANT, 0.0),
        "hard_axial_max": (Nmax, 0.0, 0.0),
    }
    res = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "frame_loads": FL,
           "picked": {"N_max": [Nmax, Ncase], "M_side": [Mside, Mside_case], "M_fwd": [Mfwd, Mfwd_case]}, "cases": {}}
    for cname, (N_ax, Vx, Vy) in cases.items():
        t0 = time.time()
        s, sock, roof, groove, ins = model()
        s.fix(groove); s.fix(ins)
        R = apply_leg_load(s, sock, roof, N_ax, Vx, Vy)
        s.solve()
        st = s.stress()
        vol = np.abs(s.ib.dx).sum(axis=1)
        r = {"N_ax": round(N_ax, 1), "Vx": round(Vx, 1), "Vy": round(Vy, 1), "M_mouth_Nm": round(math.hypot(Vx, Vy) * L_CANT / 1000, 2),
             "resultant_check": np.round(R, 1).tolist()}
        for k in ("vm", "p1", "szz", "pxy", "tauz"):
            rb, mx = robust_max(st[k], vol)
            r[k] = {"robust": round(rb, 2), "max": round(mx, 2)}
        # 보스 · 원뿔 구간 (소켓 둘레, z −1 ~ 36) 의 층 사이 인장
        cen = st["cen"]
        boss = (np.hypot(cen[0] - XL, cen[1] - YL) < 12.6) & (cen[2] < 36.5)
        r["boss_szz"] = round(robust_max(st["szz"][boss], vol[boss], 0.005)[0], 2)
        r["boss_vm"] = round(robust_max(st["vm"][boss], vol[boss], 0.005)[0], 2)
        A, B = q_coeffs(math.hypot(Vx, Vy)) if math.hypot(Vx, Vy) > 0 else (0, 0)
        r["socket_bearing_peak_MPa"] = round(max(abs(A), abs(A + B * DEPTH)) * 2 / (math.pi * R_SOCK) if A else 0.0, 2)
        r["roof_bearing_MPa"] = round(N_ax / (math.pi / 4 * (16 ** 2 - 14 ** 2)), 2)
        r["margin_z"] = round(PLA["allow_z"] / max(r["szz"]["robust"], 1e-6), 2)
        r["margin_xy"] = round(PLA["allow_xy"] / max(r["pxy"]["robust"], 1e-6), 2)
        r["margin_boss_z"] = round(PLA["allow_z"] / max(r["boss_szz"], 1e-6), 2)
        res["cases"][cname] = r
        if cname in ("hard_side_out", "hard_fwd", "design_131N_side_mu05_out"):
            plot_surface(s, np.clip(st["szz"], 0, None), IMG / f"elbow_{cname}_szz.png",
                         f"gear_elbow_front_low_R  {cname}  σzz layer-normal tension (MPa)", vmax=max(3, r["szz"]["robust"] * 1.3), view=(15, -35), cmap="magma")
            plot_surface(s, st["vm"], IMG / f"elbow_{cname}_vm.png", f"gear_elbow_front_low_R  {cname}  von Mises (MPa)",
                         vmax=max(5, r["vm"]["robust"] * 1.3), view=(15, -35))
        print(cname, {k: r[k]["robust"] for k in ("vm", "szz", "pxy", "tauz")}, "boss σzz", r["boss_szz"], f"{time.time() - t0:.0f} s", flush=True)
    # ---------------------------------------------------------------- 붐 축 비틀림 (엘보가 붐 위에서 돌기)
    mu = FRICTION["carbon_PLA"]
    tq = {}
    for P in (500.0, 300.0):
        Fs = 4 * P
        T_fric = mu * (8 / math.pi) * Fs * 12.5      # 두 반쪽 cos 분포 접촉 → 법선 합 8/π · ΣF
        tq[f"friction_Nm_P{int(P)}"] = round(T_fric / 1000, 2)
    pin_A = math.pi / 4 * 3.2 ** 2
    tq["pla_pin_Nm_allow"] = round(pin_A * PLA["allow_shear_z"] * 12.0 / 1000, 2)
    tq["pla_pin_Nm_test"] = round(pin_A * 25.0 * 12.0 / 1000, 2)
    # 대안: 강철 M3 나사를 핀으로 (아래 반쪽 인서트 → 붐 구멍), 카본 벽 지압 3 × 1 × 250 = 750 N, PLA 인서트 둘레 지압 5 × 6.7 × 15 = 500 N → 작은 쪽
    tq["steel_pin_screw_N"] = min(3 * 1.0 * CARBON_TUBE["bearing_allow"], 5.0 * 6.7 * PLA["bearing_allow"])
    tq["steel_pin_screw_Nm_each"] = round(tq["steel_pin_screw_N"] * 12.5 / 1000, 2)
    demand = {"design_side_mu05_Nm": round(0.5 * F_design * H_AXIS / 1000, 2),
              "hard_side_mu05_Nm": round((Mside / L_CANT) * H_AXIS / 1000, 2),
              "design_side_mu03_Nm": round(0.3 * F_design * H_AXIS / 1000, 2)}
    tq["demand"] = demand
    cap_now = tq["friction_Nm_P300"] + tq["pla_pin_Nm_allow"]
    tq["capacity_now_Nm"] = round(cap_now, 2)
    tq["margin_design_now"] = round(cap_now / demand["design_side_mu05_Nm"], 2)
    tq["margin_hard_now"] = round(cap_now / demand["hard_side_mu05_Nm"], 2)
    cap_fix = tq["friction_Nm_P300"] + 2 * tq["steel_pin_screw_Nm_each"]
    tq["capacity_2_steel_pins_Nm"] = round(cap_fix, 2)
    tq["margin_design_2pins"] = round(cap_fix / demand["design_side_mu05_Nm"], 2)
    tq["margin_hard_2pins"] = round(cap_fix / demand["hard_side_mu05_Nm"], 2)
    res["torsion"] = tq
    # 다리 관 소켓 조임 (M3×12 하나) 의 축 방향 마찰: 관 축력은 지붕 지압으로 받으므로 필요 없음 (확인용)
    json.dump(res, open(OUT / "elbow.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(json.dumps(tq, ensure_ascii=False))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True); IMG.mkdir(exist_ok=True)
    run()
