"""run_boom_legs.py — 해석 1: 붐 + 다리 (전체 기체 보 모델, 정적 + 단단한 착지 시간 적분).

    python run_boom_legs.py            → results/boom_legs.json, img/boom_*.png
하중 경우: 1 g 지상 정지 · 설계 착지 (4 g × 1.5, 다리당 약 131 N, 관성 경감 포함) · 단단한 착지 1.5 m/s
(수평 4발 · 기수 들림 5° = 뒤 2발 먼저 · 기수 숙임 5° · 옆 기울임 5°) · 옆/앞 미끄럼 마찰 μ 0.5 · 설계 변경안 비교.
"""
from __future__ import annotations

import copy
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import scipy.sparse as sp

sys.path.insert(0, str(Path(__file__).resolve().parent))
from frame3d import drop_sim  # noqa: E402
from airframe_model import build, feet, boom_stress_outside_clamps, group_max, spar_overlap_split  # noqa: E402
from materials import CARBON_TUBE as CF, G_MM  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"; IMG = HERE / "img"
K_FOOT = 5.0e3      # 발~붐 국부 직렬 강성 (땅·PLA 발 · 관 축 18.5e3 · 소켓 지붕 PLA 2.8e4 · 붐 링 약 1e4 → 약 4.8e3 N/mm, 추정). 민감도 2e4 / 1e5 따로.
V_SINK = 1500.0     # mm/s


def ground_K(md, kz=K_FOOT, horiz="min", kh=1e6):
    rows, cols, vals = [], [], []
    F = feet(md)
    for f in F:
        rows.append(6 * f + 2); vals.append(kz)
    fr = md.tags["legF_foot_R"]; fl = md.tags["legF_foot_L"]; rr = md.tags["legR_foot_R"]
    if horiz == "min":
        hs = [(fr, 0), (fr, 1), (fl, 0), (rr, 1)]   # 미끄럼 (마찰 0) — 강체 운동만 막음 (하나 남는 구속은 아주 작음)
        hs = [(fr, 0), (fr, 1), (fl, 0)]
    else:
        hs = [(f, d) for f in F for d in (0, 1)]
    for f, d in hs:
        rows.append(6 * f + d); vals.append(kh)
    n = md.K.shape[0]
    Kg = sp.csr_matrix((vals, (rows, rows)), shape=(n, n))
    return md.K + Kg


def spring_forces(md, u):
    """노드 클램프 스프링 힘 (붐 → 클램프): z, y, 붐 축 비틀림."""
    out = {}
    for k in ("main", "rear"):
        for s in ("R", "L"):
            a, b = md.tags[f"clamp_{k}_{s}"]
            kz = [sk for (p, q, d, sk) in md.springs if p == a and q == b and d == 2][0]
            ky = [sk for (p, q, d, sk) in md.springs if p == a and q == b and d == 1][0]
            kr = [sk for (p, q, d, sk) in md.springs if p == a and q == b and d == 3][0]
            kb = [sk for (p, q, d, sk) in md.springs if p == a and q == b and d == 4][0]
            out[f"{k}_{s}"] = {"Fz": float(kz * (u[6 * a + 2] - u[6 * b + 2])), "Fy": float(ky * (u[6 * a + 1] - u[6 * b + 1])),
                               "Tx": float(kr * (u[6 * a + 3] - u[6 * b + 3])),
                               "My": float(kb * (u[6 * a + 4] - u[6 * b + 4])), "Mz": float(kb * (u[6 * a + 5] - u[6 * b + 5]))}
            # 클램프 끝 지압 (짧은 소켓처럼 직선 분포): 끝 힘 = Fz/2 ± 1.5·My/Lc  → 아래쪽 (캡 · 나사) 으로 가는 최대
            Lc = 44.0 if k == "main" else 28.0
            o = out[f"{k}_{s}"]
            o["F_end_up"] = float(o["Fz"] / 2 + 1.5 * abs(o["My"]) / Lc)
            o["F_end_down"] = float(-o["Fz"] / 2 + 1.5 * abs(o["My"]) / Lc)
    return out


def leg_base_loads(md, u, st):
    """다리 관 위끝 (소켓 입구) 요소의 모멘트 · 축력 · 비틀림 → 엘보 하중."""
    out = {}
    for k in ("legF", "legR"):
        for s in ("R", "L"):
            idx = [i for i, e in enumerate(md.els) if e[4] == f"leg_{k}_{s}"]
            i = idx[0]
            fl = st["fl"][i]
            out[f"{k}_{s}"] = {"N": float(-fl[0]), "Vy": float(fl[1]), "Vz": float(fl[2]), "T": float(-fl[3]),
                               "My": float(fl[4]), "Mz": float(fl[5]), "M": float(math.hypot(fl[4], fl[5])),
                               "sig_leg_max": float(max(st["sig"][j] for j in idx))}
    return out


def summarize(md, u, Ns=None):
    st = md.fast_stress(u)
    bo = boom_stress_outside_clamps(md, st)
    res = {"boom": {f"{g}|{r}": {"sig": v[0], "x": v[1], "M_Nm": v[2] / 1000, "tau": v[3], "T_Nm": v[4] / 1000} for (g, r), v in bo.items()},
           "boom_max": max(v[0] for v in bo.values()),
           "leg_max": group_max(md, st, "leg_"), "spar_c": group_max(md, st, "spar_c"), "spar_o": group_max(md, st, "spar_o"),
           "spar_r": group_max(md, st, "spar_r"), "fin": group_max(md, st, "fin"), "stab": group_max(md, st, "stab"),
           "clamps": spring_forces(md, u), "legs": leg_base_loads(md, u, st),
           "boom_tau_max": float(max(st["tau"][i] for i, e in enumerate(md.els) if e[4].startswith("boom")))}
    ov = spar_overlap_split(md, st)
    if ov:
        res["spar_ov_c"] = float(max(a for a, b in ov)); res["spar_ov_o"] = float(max(b for a, b in ov))
    if Ns is not None:
        res["feet_N"] = {str(k): float(v) for k, v in Ns.items()}
    res["fus_dz"] = float(u[6 * md.tags["fus"] + 2])
    return res


def static_case(md, nz_g, horiz="min", extra=None):
    """관성 하중 nz_g × m g (−z) + 땅 반력."""
    K = ground_K(md, horiz=horiz)
    F = np.zeros(K.shape[0]); F[2::6] = -nz_g * md.m[2::6] * G_MM
    if extra is not None:
        F += extra
    import scipy.sparse.linalg as spla
    u = spla.spsolve(K.tocsc(), F)
    Ns = {k: float(-K_FOOT * u[6 * f + 2]) for k, f in zip(["FR", "FL", "RR", "RL"], feet(md))}
    r = summarize(md, u)
    r["feet_N"] = Ns
    return r, u


def hard_case(md, pitch_deg=0.0, roll_deg=0.0, friction="coulomb", mu=None, kc=K_FOOT, t_end=0.12, dt=2e-5, v=V_SINK, vh=(0.0, 0.0), mu_s=0.5):
    F = feet(md)
    gap = {}
    xs = [md.X[f][0] for f in F]; xmin = min(xs)
    for f in F:
        x, y = md.X[f][0], md.X[f][1]
        gp = 0.0
        if pitch_deg > 0:      # 기수 들림: 뒤발 먼저
            gp += (max(xs) - x) * math.tan(math.radians(pitch_deg))
        elif pitch_deg < 0:
            gp += (x - xmin) * math.tan(math.radians(-pitch_deg))
        if roll_deg > 0:       # 오른쪽 먼저
            gp += (365 - y) * math.tan(math.radians(roll_deg))
        gap[f] = gp
    track = {"sig_boom": (0, 0, None), "sig_leg": (0, 0, None), "Nsum": (0, 0, None)}
    keep = {}

    def mon(t, u, Ns):
        st = md.fast_stress(u)
        bo = boom_stress_outside_clamps(md, st)
        sb = max(v[0] for v in bo.values())
        il = [i for i, e in enumerate(md.els) if e[4].startswith("leg_")]
        sl = float(st["sig"][il].max())
        Nsum = sum(Ns.values())
        for k, val in (("sig_boom", sb), ("sig_leg", sl), ("Nsum", Nsum)):
            if val > track[k][0]:
                track[k] = (val, t, u.copy(), dict(Ns))
        # 클램프 힘 · 스파 최대 (시간 최대)
        sf = spring_forces(md, u)
        for kk, v in sf.items():
            for q in ("Fz", "Fy", "Tx", "My", "Mz", "F_end_up", "F_end_down"):
                key = f"clamp_{kk}_{q}"
                if abs(v[q]) > abs(keep.get(key, 0)):
                    keep[key] = v[q]
        for g_ in ("spar_c", "spar_o", "spar_r", "fin", "stab"):
            gm_ = group_max(md, st, g_)
            if gm_ and gm_["val"] > keep.get(g_, 0):
                keep[g_] = gm_["val"]
        lb = leg_base_loads(md, u, st)
        for kk, v in lb.items():
            for q in ("M", "T", "N"):
                key = f"legbase_{kk}_{q}"
                if abs(v[q]) > abs(keep.get(key, 0)):
                    keep[key] = v[q]
        tb = float(max(st["tau"][i] for i, e in enumerate(md.els) if e[4].startswith("boom")))
        keep["boom_tau"] = max(keep.get("boom_tau", 0), tb)
        keep.setdefault("hist", []).append((t, Nsum, sb, sl, float(u[6 * md.tags["fus"] + 2]), [float(Ns[f]) for f in F]))

    hist, peak = drop_sim(md, F, gap, np.array([vh[0], vh[1], -v]), mu_s=mu_s, t_end=t_end, dt=dt, k_contact=kc, friction=friction,
                          mu_ext=mu, alpha=-0.1, damp_zeta=0.02, f_damp=15.0, record_every=5, monitor=mon)
    sb, tb, ub, Nb = track["sig_boom"]
    res = {"v": v, "vh": list(vh), "mu_s": mu_s, "pitch": pitch_deg, "roll": roll_deg, "friction": friction, "mu": mu, "kc": kc,
           "boom_max": sb, "t_boom": tb, "leg_max": track["sig_leg"][0], "Nsum_max": track["Nsum"][0], "t_N": track["Nsum"][1],
           "at_boom_peak": summarize(md, ub, Nb), "time_max": {k: v for k, v in keep.items() if k != "hist"},
           "foot_N_at_boom_peak": [float(v) for v in Nb.values()]}
    res["fus_dz_min"] = float(min(h[4] for h in keep["hist"]))
    res["hist"] = keep["hist"][::2]
    return res


def energy_method(md):
    """computeDesign 과 같은 손계산 (붐 외팔보, 노드 클램프 고정, 다리·발·PLA 눌림 무시) — 비교용."""
    gm = md.meta["geom"]
    sec = md.meta["sec"]["boom"]
    EI = CF["E"] * sec["Iy"]
    xL = md.meta["leg_x"]
    aF = gm["node"]["main"][1] - xL[0]; aR = xL[1] - gm["node"]["rear"][1]
    kF, kR = 3 * EI / aF ** 3, 3 * EI / aR ** 3
    m = gm["mVtol"] * 1e-3; Ek = 0.5 * m * V_SINK ** 2
    def drop(k):
        a = 0.5 * k; b = -m * G_MM
        return (-b + math.sqrt(b * b + 4 * a * Ek)) / (2 * a)
    d4, dR2, dF2 = drop(2 * kF + 2 * kR), drop(2 * kR), drop(2 * kF)
    s = lambda F, a: F * a / sec["Z"]
    return {"aF": aF, "aR": aR, "kF": kF, "kR": kR, "d4": d4, "dR2": dR2, "dF2": dF2,
            "sig4_F": s(kF * d4, aF), "sig4_R": s(kR * d4, aR), "sigR2": s(kR * dR2, aR), "sigF2": s(kF * dF2, aF),
            "design_F": s(6 * gm["mVtol"] * 9.81 / 4, aF), "design_R": s(6 * gm["mVtol"] * 9.81 / 4, aR)}


def run_all(var=None, label="base", full=True, cases=None):
    md = build(var)
    t0 = time.time()
    R = {"label": label, "var": var or {}, "meta": {k: v for k, v in md.meta.items() if k not in ("geom", "sec", "var")},
         "energy_method": energy_method(md)}
    R["static_1g"] = static_case(md, 1.0)[0]
    R["design_landing_6g"] = static_case(md, 6.0)[0]
    R["design_landing_6g_stick"] = static_case(md, 6.0, horiz="stick")[0]
    cases = cases or ([("level", 0, 0), ("nose_up5_rear2", 5, 0), ("nose_down5_front2", -5, 0), ("roll5_side2", 0, 5)] if full
                      else [("level", 0, 0), ("nose_up5_rear2", 5, 0)])
    R["hard"] = {}
    for name, p, r in cases:
        R["hard"][name] = hard_case(md, p, r)
        print(f"  [{label}] {name}: 붐 {R['hard'][name]['boom_max']:.0f} MPa, 다리 {R['hard'][name]['leg_max']:.0f}, ΣN {R['hard'][name]['Nsum_max']:.0f} N  ({time.time() - t0:.0f} s)", flush=True)
    if full:
        R["hard"]["level_free"] = hard_case(md, 0, 0, friction="free")
        R["hard"]["level_side_mu05"] = hard_case(md, 0, 0, vh=(0.0, 1000.0))
        R["hard"]["level_fwd_mu05"] = hard_case(md, 0, 0, vh=(1000.0, 0.0))
        R["hard"]["level_side_mu05_v2"] = hard_case(md, 0, 0, vh=(0.0, 2000.0))
        R["hard"]["level_side_inward_mu05"] = hard_case(md, 0, 0, vh=(0.0, -1000.0))
        R["hard"]["level_kc2e4"] = hard_case(md, 0, 0, kc=2e4)
        R["hard"]["level_side_mu05_kc2e4"] = hard_case(md, 0, 0, vh=(0.0, 1000.0), kc=2e4)
        R["hard"]["level_stick"] = hard_case(md, 0, 0, friction="stick")
        R["hard"]["v1p0_level_side_mu05"] = hard_case(md, 0, 0, vh=(0.0, 1000.0), v=1000.0)
        R["hard"]["roll5_side_mu05"] = hard_case(md, 0, 5, vh=(0.0, 1000.0))
        R["hard"]["v1p0_level"] = hard_case(md, 0, 0, v=1000.0)
        R["hard"]["level_kc1e5"] = hard_case(md, 0, 0, kc=1e5, dt=1e-5)
        for k in ("level_free", "level_side_mu05", "level_fwd_mu05", "level_kc2e4", "level_kc1e5", "level_side_mu05_kc2e4", "level_stick", "v1p0_level_side_mu05", "v1p0_level", "level_side_mu05_v2", "level_side_inward_mu05", "roll5_side_mu05"):
            print(f"  [{label}] {k}: 붐 {R['hard'][k]['boom_max']:.0f} MPa, 다리 {R['hard'][k]['leg_max']:.0f}", flush=True)
    return R, md


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating, np.integer)):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    return o


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True); IMG.mkdir(exist_ok=True)
    which = sys.argv[1] if len(sys.argv) > 1 else "base"
    allR = {}
    if which in ("base", "all"):
        R, md = run_all(None, "base", full=True)
        allR["base"] = R
        json.dump(clean(R), open(OUT / "boom_legs_base.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    if which in ("variants", "all"):
        VARS = {
            "clamp_soft_2000": {"k_clamp": 2000.0},
            "clamp_20000": {"k_clamp": 20000.0},
            "elbow_soft": {"elbow_krot": 3.0e6},
            "boom_25x22": {"boom": (25.0, 22.0)},
            "legs_ends": {"leg_x": (-50.0, 1150.0)},
            "legs_rear_aft_1060": {"leg_x": (27.0, 1060.0)},
            "legs_in_100_850": {"leg_x": (100.0, 850.0)},
            "leg_18x16": {"leg": (18.0, 16.0)},
            "leg_18x16_boom_25x22": {"leg": (18.0, 16.0), "boom": (25.0, 22.0)},
            "brace_150": {"brace": 150.0},
            "node_block": {"node_block": True},
            "foot_pad_soft_300": {"_kc": 300.0},
            "foot_pad_soft_150": {"_kc": 150.0},
        }
        only = sys.argv[2].split(",") if len(sys.argv) > 2 else None
        for lab, v in VARS.items():
            if only and lab not in only:
                continue
            v2 = {k: x for k, x in v.items() if not k.startswith("_")}
            md = build(v2)
            kc = v.get("_kc", K_FOOT)
            R = {"label": lab, "var": v, "energy_method": energy_method(md),
                 "design_landing_6g": static_case(md, 6.0)[0], "hard": {}}
            for name, p, r in [("level", 0, 0), ("nose_up5_rear2", 5, 0), ("roll5_side2", 0, 5)]:
                R["hard"][name] = hard_case(md, p, r, kc=kc, t_end=0.16 if kc < 1000 else 0.12)
                print(f"  [{lab}] {name}: 붐 {R['hard'][name]['boom_max']:.0f}, 다리 {R['hard'][name]['leg_max']:.0f}, ΣN {R['hard'][name]['Nsum_max']:.0f}", flush=True)
            R["hard"]["level_side_mu05"] = hard_case(md, 0, 0, vh=(0.0, 1000.0), kc=kc, t_end=0.16 if kc < 1000 else 0.12)
            R["hard"]["level_fwd_mu05"] = hard_case(md, 0, 0, vh=(1000.0, 0.0), kc=kc, t_end=0.16 if kc < 1000 else 0.12)
            print(f"  [{lab}] side/fwd: 붐 {R['hard']['level_side_mu05']['boom_max']:.0f}/{R['hard']['level_fwd_mu05']['boom_max']:.0f}, 다리 {R['hard']['level_side_mu05']['leg_max']:.0f}/{R['hard']['level_fwd_mu05']['leg_max']:.0f}", flush=True)
            allR[lab] = R
            json.dump(clean(R), open(OUT / f"boom_legs_var_{lab}.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
