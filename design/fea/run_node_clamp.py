"""run_node_clamp.py — 해석 2: 노드 클램프 (node_clamp_main_R / rear_R) + 캡 (node_cap_main_R / rear_R) 3D FEA.

    python run_node_clamp.py stiffness   → results/node_clamp.json (수직 강성 → airframe_model 이 읽음)
    python run_node_clamp.py stress      → 하중은 results/boom_legs_base.json 의 클램프 최대 힘 (단단한 착지 모든 경우의 최대)

모델: 클램프 위 반쪽 = 스파 구멍 면 고정 (카본 스파 강체로 봄). 붐 → 홈 면 압력 (cos 분포, 위 반원).
     캡 나사 인서트 = 구멍 벽에 축 방향 (−z) 전단 (인서트 널링이 벽에 힘을 넘김).
     캡 = 나사 머리 자리 (카운터보어 바닥 고리) 를 z 고정, 붐 → 캡 홈 압력 (아래 반원).
예압 0.3 Nm → 나사당 500 N (K 0.2, 추정), 크리프 뒤 300 N. 합 = 4 × 예압이 홈을 누름.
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
from materials import PLA, INSERT_M3, SCREW_M3  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"; IMG = HERE / "img"
YB, ZB, RG = 365.0, 54.5, 12.6
CL = {
    "main": {"part": "node_clamp_main_R", "cap": "node_cap_main_R", "x": (451.75, 495.75),
             "screws": [(458.75, 347.0), (458.75, 383.0), (488.75, 347.0), (488.75, 383.0)],
             "bores": [("y", 473.75, 85.507, 12.6), ("y", 473.75, 85.507, 9.15)]},
    "rear": {"part": "node_clamp_rear_R", "cap": "node_cap_rear_R", "x": (542.0, 570.0),
             "screws": [(549.0, 347.0), (549.0, 383.0), (563.0, 347.0), (563.0, 383.0)],
             "bores": [("y", 556.0, 81.266, 5.1)]},
}
PRE = SCREW_M3["preload_0p3Nm_N"]


def sel_groove(s, x0, x1, upper=True):
    x = s.fmid
    r = np.hypot(x[1] - YB, x[2] - ZB)
    side = (x[2] > ZB + 0.05) if upper else (x[2] < ZB - 0.05)
    return s.facets_where(lambda X: (np.abs(r - RG) < 0.12) & side & (X[0] > x0 - 0.1) & (X[0] < x1 + 0.1))


def sel_bores(s, bores):
    out = []
    for ax, xc, zc, rr in bores:
        r = np.hypot(s.fmid[0] - xc, s.fmid[2] - zc)
        out.append(s.facets_where(lambda X, r=r, rr=rr: np.abs(r - rr) < 0.15))
    return np.concatenate(out)


def sel_insert(s, xs, ys, z0, z1):
    r = np.hypot(s.fmid[0] - xs, s.fmid[1] - ys)
    return s.facets_where(lambda X: (r > 1.9) & (r < 2.35) & (X[2] > z0) & (X[2] < z1))


def groove_pressure(s, fac, F, up=True):
    """홈 면에 cos 분포 압력, 합력 F (N, 위 +z / 아래 −z)."""
    sg = 1.0 if up else -1.0
    def t(x, n):
        c = np.clip(sg * (x[2] - ZB) / RG, 0, None)
        return -n * c
    return s.add_traction(fac, t, F_target=sg * F, comp=(0, 0, 1))


def insert_pull(s, fac, F):
    def t(x, n):
        z = 0 * x[0]
        return np.array([z, z, z - 1.0])
    return s.add_traction(fac, t, F_target=-F, comp=(0, 0, 1))


def clamp_model(which, h=2.0):
    c = CL[which]
    m = mesh_step(c["part"], h=h)
    s = Solid(m)
    fg = sel_groove(s, *c["x"], upper=True)
    fb = sel_bores(s, c["bores"])
    fi = [sel_insert(s, xs, ys, ZB - 0.1, ZB + 7.5) for xs, ys in c["screws"]]
    return s, fg, fb, fi


def cap_model(which, h=1.6):
    c = CL[which]
    m = mesh_step(c["cap"], h=h)
    s = Solid(m)
    fg = sel_groove(s, *c["x"], upper=False)
    # 머리 자리: 카운터보어 바닥 (z ≈ 캡 바닥 + 3.2), 고리 r 1.75 ~ 3.0
    zmin = m.p[2].min()
    seats = []
    for xs, ys in c["screws"]:
        r = np.hypot(s.fmid[0] - xs, s.fmid[1] - ys)
        seats.append(s.facets_where(lambda X, r=r: (np.abs(X[2] - (zmin + 3.2)) < 0.05) & (r > 1.7) & (r < 3.05)))
    return s, fg, seats


def run_stiffness():
    res = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "k_vert_N_per_mm": {}, "note": ""}
    for which in ("main", "rear"):
        t0 = time.time()
        s, fg, fb, fi = clamp_model(which)
        s.fix(fb)
        groove_pressure(s, fg, 1000.0, up=True)
        s.solve()
        uz = s.mean_disp(fg, 2)
        k_body = 1000.0 / uz
        # 접촉 · 붐 링 변형 · 캡 · 나사 늘음은 이 모델에 없음 → 몸체 강성의 1/2 을 실효 값으로 (추정)
        res["k_vert_N_per_mm"][which] = round(0.5 * k_body, 0)
        res.setdefault("k_body_N_per_mm", {})[which] = round(k_body, 0)
        print(which, "몸체 강성", round(k_body), "N/mm", f"({time.time() - t0:.0f} s, 요소 {s.m.t.shape[1]})", flush=True)
    res["note"] = "k_vert = 0.5 × 몸체 강성 (스파 구멍 고정, 홈 cos 압력). 0.5 = 접촉·붐 링·캡·나사 유연성 (추정)."
    json.dump(res, open(OUT / "node_clamp.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def frame_clamp_loads():
    """boom_legs_base.json 에서 클램프 힘 (설계 착지 6 g 정적 + 단단한 착지 모든 경우의 시간 최대).
    클램프 국부 모멘트 My (붐 굽힘이 클램프 하나에 걸리는 몫) 가 크다 → 끝 지압 F_end = Fz/2 ± 1.5·My/Lc."""
    B = json.load(open(OUT / "boom_legs_base.json", encoding="utf-8"))
    out = {}
    for which in ("main", "rear"):
        best = {"My": (0.0, ""), "F_end_down": (0.0, ""), "F_end_up": (0.0, ""), "Tx": (0.0, ""), "Fy": (0.0, "")}
        for case, r in B["hard"].items():
            tm = r["time_max"]
            for sd in ("R", "L"):
                for q in best:
                    v = abs(tm.get(f"clamp_{which}_{sd}_{q}", 0.0))
                    if v > best[q][0]:
                        best[q] = (v, case)
        d = B["design_landing_6g"]["clamps"]
        dz = max((d[f"{which}_{sd}"] for sd in "RL"), key=lambda o: o["F_end_down"])
        out[which] = {"hard": best, "design": dz}
    return out


def linear_groove(s, fac, Lc, xc, F0, My, up=True, sign_part=+1):
    """홈 면 cos 압력, 길이 방향 선하중 q(x) = F0/Lc + 12·My·(x−xc)/Lc³ 의 (sign_part) 부분만 (위 홈: 양수 부분, 아래 캡: 음수 부분)."""
    sg = 1.0 if up else -1.0
    def t(x, n):
        q = F0 / Lc + 12 * My * (x[0] - xc) / Lc ** 3
        q = np.clip(sign_part * q, 0, None)
        c = np.clip(sg * (x[2] - ZB) / RG, 0, None)
        return -n * (2 * q / (math.pi * RG)) * c
    return s.add_traction(fac, t)


def run_stress():
    res = json.load(open(OUT / "node_clamp.json", encoding="utf-8"))
    loads = frame_clamp_loads()
    res["frame_loads"] = loads
    res["cases"] = {}
    for which in ("main", "rear"):
        L = loads[which]
        x0, x1 = CL[which]["x"]; Lc = x1 - x0; xc = (x0 + x1) / 2
        scr = CL[which]["screws"]
        hard_My = L["hard"]["My"][0]
        design_My = abs(L["design"]["My"]); design_Fz = L["design"]["Fz"]
        sets = {"preload": (0.0, 0.0), "design_6g": (design_Fz, design_My), "hard": (0.0, hard_My)}
        res["cases"][which] = {}
        for cname, (Fz, My) in sets.items():
            F_neg = max(0.0, 1.5 * My / Lc - Fz / 2)          # 아래로 당기는 끝 힘 (뒤끝 +x 쪽이 아래로 가게 My > 0 로 둠)
            # 그 끝 나사 2개: 이음이 열리기 전 P + φ·F/2 (φ 0.5), 열리면 F/2
            per_end = max(PRE + 0.5 * F_neg / 2, F_neg / 2)
            ins_F = [per_end if sx > xc else PRE for sx, sy in scr]
            t0 = time.time()
            s, fg, fb, fi = clamp_model(which)
            s.fix(fb)
            b = linear_groove(s, fg, Lc, xc, 4 * PRE + Fz, -My, up=True, sign_part=+1)   # 앞끝 (−x) 이 위로 밀림
            for f_, Fi in zip(fi, ins_F):
                insert_pull(s, f_, Fi)
            s.solve()
            st = s.stress()
            vol = np.abs(s.ib.dx).sum(axis=1)
            r = {"Fz": round(Fz, 1), "My_Nm": round(My / 1000, 2), "F_end_down": round(F_neg, 1), "insert_N": [round(v, 1) for v in ins_F],
                 "groove_up_resultant": round(float(s.resultant(b)[2]), 1)}
            for k in ("vm", "p1", "szz", "pxy", "tauz"):
                rb, mx = robust_max(st[k], vol)
                r[k] = {"robust": round(rb, 2), "max": round(mx, 2)}
            cen = st["cen"]
            near = np.zeros(cen.shape[1], bool)
            for xs, ys in scr:
                near |= (np.hypot(cen[0] - xs, cen[1] - ys) < 5.0) & (cen[2] < ZB + 9)
            r["insert_zone_szz"] = round(robust_max(st["szz"][near], vol[near], 0.01)[0], 2)
            r["insert_zone_tauz"] = round(robust_max(st["tauz"][near], vol[near], 0.01)[0], 2)
            r["margin_xy"] = round(PLA["allow_xy"] / max(r["pxy"]["robust"], 1e-6), 2)
            r["margin_z"] = round(PLA["allow_z"] / max(r["szz"]["robust"], 1e-6), 2)
            r["margin_shear_z"] = round(PLA["allow_shear_z"] / max(r["tauz"]["robust"], 1e-6), 2)
            r["insert_margin_vs_test"] = round(INSERT_M3["pull_test_N"] / max(ins_F), 2)
            r["insert_margin_vs_design"] = round(INSERT_M3["pull_design_N"] / max(ins_F), 2)
            res["cases"][which][cname] = r
            if cname == "hard":
                plot_surface(s, st["vm"], IMG / f"clamp_{which}_hard_vm.png", f"node_clamp_{which}_R  hard landing My {My/1000:.0f} N·m  von Mises (MPa)",
                             vmax=max(5, r["vm"]["robust"] * 1.2), view=(-25, -60))
                plot_surface(s, np.clip(st["szz"], 0, None), IMG / f"clamp_{which}_hard_szz.png",
                             f"node_clamp_{which}_R  hard  σzz layer-normal tension (MPa)", vmax=max(3, r["szz"]["robust"] * 1.2), view=(-25, -60), cmap="magma")
            print(which, cname, "My", round(My / 1000, 1), "F_end↓", round(F_neg), "insert", round(max(ins_F)),
                  {k: r[k]["robust"] for k in ("vm", "szz", "pxy", "tauz")}, "ins zone σzz", r["insert_zone_szz"], f"{time.time() - t0:.0f} s", flush=True)
            # ---------------------------------------------------------------- 캡
            s, fg, seats = cap_model(which)
            for f_ in seats:
                s.fix(f_, comps=(2,))
            allseat = np.concatenate(seats)
            s.fix(allseat[:3], comps=(0, 1))
            s.elastic_support(allseat, 0.0, 50.0)
            groove_pressure(s, fg, 4 * PRE, up=False)
            if F_neg > 0:
                linear_groove(s, fg, Lc, xc, Fz, -My, up=False, sign_part=-1)
            s.solve()
            st = s.stress()
            vol = np.abs(s.ib.dx).sum(axis=1)
            cen = st["cen"]
            far = np.ones(cen.shape[1], bool)
            for xs, ys in scr:
                far &= np.hypot(cen[0] - xs, cen[1] - ys) > 4.5
            rc = {}
            for k in ("vm", "p1", "szz", "pxy", "tauz"):
                rc[k] = {"robust": round(robust_max(st[k], vol)[0], 2), "far_from_seats": round(robust_max(st[k][far], vol[far], 0.005)[0], 2),
                         "max": round(float(st[k].max()), 1)}
            rc["margin_xy_far"] = round(PLA["allow_xy"] / max(rc["pxy"]["far_from_seats"], 1e-6), 2)
            rc["margin_sustained_preload"] = None
            res["cases"][which][f"cap_{cname}"] = rc
            if cname in ("preload", "hard"):
                plot_surface(s, st["vm"], IMG / f"cap_{which}_{cname}_vm.png", f"node_cap_{which}_R  {cname}  von Mises (view from below)",
                             vmax=max(5, rc["vm"]["far_from_seats"] * 1.5), view=(-35, -60))
            print(which, f"cap_{cname}", {k: rc[k]["far_from_seats"] for k in ("vm", "szz", "pxy", "tauz")}, flush=True)
        pre = res["cases"][which]["cap_preload"]["pxy"]["far_from_seats"]
        res["cases"][which]["cap_preload"]["margin_sustained_preload"] = round(PLA["sustained_frac"] * PLA["UTS_xy"] / max(pre, 1e-6), 2)
    json.dump(res, open(OUT / "node_clamp.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True); IMG.mkdir(exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else "stiffness"
    if mode == "stiffness":
        run_stiffness()
    else:
        run_stress()
