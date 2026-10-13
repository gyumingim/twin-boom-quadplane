"""airframe_model.py — 전체 기체 보 모델 (붐 2 · 주스파 · 뒤스파 · 동체 강체 · 꼬리 ∩ · 다리 4).

치수 원천: design/cad/geom_2050.json (computeDesign 결과 캐시, 읽기만) + iface 값 (노드 클램프 x, 다리 x).
질량 원천: design/cad/out/mass_cg.json 항목 (읽기만), 합을 설계 이륙 무게 8.9 kg 로 맞춤 (동체 질량을 늘림, 보수적).
좌표: x 뒤 +, y 오른쪽 +, z 위 +, mm.  질량 t.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from frame3d import Model, tube, rod, rigid
from materials import CARBON_TUBE as CF, PLA

ROOT = Path(__file__).resolve().parents[2]
GEOM = ROOT / "design/cad/geom_2050.json"
MASS = ROOT / "design/cad/out/mass_cg.json"

E_CF, G_CF, RHO_CF = CF["E"], CF["G"], CF["rho"]
# 노드 클램프 수직 강성 (N/mm). 해석 2 (solid_node_clamp.py) 의 3D FEA 결과로 바꿈 — results/node_clamp.json 이 있으면 그 값.
K_CLAMP_DEFAULT = {"main": 5000.0, "rear": 5000.0}
try:
    _nc = json.load(open(Path(__file__).resolve().parent / "results/node_clamp.json", encoding="utf-8"))
    K_CLAMP_DEFAULT = {"main": float(_nc["k_vert_N_per_mm"]["main"]), "rear": float(_nc["k_vert_N_per_mm"]["rear"])}
except Exception:  # noqa: BLE001
    pass


def load_geom():
    g = json.load(open(GEOM, encoding="utf-8"))
    G = g["G"]
    return {
        "mVtol": g["inputs"]["mVtol"],
        "boom": {"y": G["boom"]["y"], "z": G["boom"]["z"], "x0": -64.0, "x1": 1367.8, "D": G["boom"]["OD"], "d": G["boom"]["ID"]},
        "lift": {"xf": G["lift"]["xf"], "xr": G["lift"]["xr"], "Tmax": G["lift"]["Tmax"], "Thov": G["lift"]["Thov"]},
        "spar": {"x": G["wing"]["xTube"], "z": G["wing"]["zTube0"], "xr": G["wing"]["xRear"], "zr": g["K"]["node"]["zR"],
                 "cD": G["spar"]["centre"]["D"], "cd": G["spar"]["centre"]["d"], "oD": G["spar"]["outer"]["D"], "od": G["spar"]["outer"]["d"],
                 "yEnd": G["spar"]["yEnd"], "yCend": G["spar"]["LenC"] / 2, "yOstart": 287.0,   # 바깥 스파가 중앙 스파 속 y 287–362 (node_spar_ring_in/out, iface spar_overlap 75)
                 "rD": G["spar"]["rearT"]["D"], "rd": G["spar"]["rearT"]["d"], "GJskin": G["struct"]["GJskin"]},
        "wing": {"b": G["wing"]["b"], "c": G["wing"]["cr"], "xLE": G["wing"]["xLE"], "yAC": G["wing"]["yAC"]},
        "node": {"main": (451.75, 473.75, 495.75), "rear": (542.0, 556.0, 570.0)},
        "legs": {"x": G["fus"]["gear"]["legs"]["x"], "zG": G["fus"]["gear"]["zG"], "D": 16.0, "d": 14.0,
                 "z_sock_top": 39.0, "sock": 40.0, "foot_t": 6.0, "clampL": 40.0},
        "tail": {"x": G["tail"]["xStabRod"], "zS": G["tail"]["zStabCL"], "zFinTop": G["tail"]["zFinTop"], "stabD": 10.0, "finD": 8.0, "find": 6.0},
        "fusW": G["fus"]["W"],
        "struct": G["struct"], "boomG": G["boom"], "sparG": G["spar"],
    }


def mass_items():
    d = json.load(open(MASS, encoding="utf-8"))
    return d["items"], d


def build(var: dict | None = None):
    """var: 설계 변경안. 키:
       leg_x (앞, 뒤), boom (D, d), k_clamp (노드 클램프 수직·옆 강성 N/mm, None = 강체), k_clamp_rot (붐 축 회전 N·mm/rad),
       leg (D, d), elbow_krot (엘보 굽힘 강성 N·mm/rad, None = 강체), mtot (kg), brace (True: 다리 ↔ 붐 대각 버팀대)"""
    var = dict(var or {})
    gm = load_geom()
    B, S, Lg, T = gm["boom"], gm["spar"], gm["legs"], gm["tail"]
    md = Model()
    md.meta = {"var": var, "geom": gm}
    yb, zb = B["y"], B["z"]
    bD, bd = var.get("boom", (B["D"], B["d"]))
    sec_boom = tube(bD, bd, E_CF, G_CF, RHO_CF, "boom")
    lD, ld = var.get("leg", (Lg["D"], Lg["d"]))
    sec_leg = tube(lD, ld, E_CF, G_CF, RHO_CF, "leg")
    sec_c = tube(S["cD"], S["cd"], E_CF, G_CF, RHO_CF, "spar_c")
    sec_o = tube(S["oD"], S["od"], E_CF, G_CF, RHO_CF, "spar_o")
    # 겹침 구간 (바깥 스파가 중앙 스파 속): 굽힘 강성 합, 질량 합
    sec_ov = dict(sec_c); sec_ov.update({"Iy": sec_c["Iy"] + sec_o["Iy"], "Iz": sec_c["Iz"] + sec_o["Iz"], "J": sec_c["J"] + sec_o["J"],
                                         "A": sec_c["A"] + sec_o["A"], "name": "spar_ov"})
    sec_ov["Z"] = sec_c["Z"]  # 응력은 따로 계산 (나누기 비율) — 아래 report 에서
    # 날개 외피 비틀림 강성 GJskin 을 주스파 요소 J 에 더함 (리브는 강체로 두 스파 연결)
    gj_extra = S["GJskin"] / G_CF
    for s_ in (sec_c, sec_o, sec_ov):
        s_["J_tube"] = s_["J"]; s_["J"] = s_["J"] + gj_extra
    sec_r = tube(S["rD"], S["rd"], E_CF, G_CF, RHO_CF, "spar_r")
    sec_pla_join = rod(10.0, PLA["E"], PLA["E"] / 2.7, 0.0, "pla_join")
    xf_leg, xr_leg = var.get("leg_x", tuple(Lg["x"]))
    xm = gm["lift"]["xf"], gm["lift"]["xr"]
    nm, nr = gm["node"]["main"], gm["node"]["rear"]

    tags = {}
    for side, sy in (("R", 1), ("L", -1)):
        y = sy * yb
        # 붐 절점: 중요 x + 약 20 mm 간격
        xs = sorted(set([B["x0"], xm[0], xm[1], xf_leg, xr_leg, xf_leg - 20, xf_leg + 20, xr_leg - 20, xr_leg + 20, *nm, *nr,
                         T["x"], 1265.0, B["x1"]] + list(np.arange(-40, 1360, 20.0))))
        xs = [x for x in xs if B["x0"] <= x <= B["x1"]]
        # 가까운 점 합치기
        xs2 = []
        for x in xs:
            if not xs2 or x - xs2[-1] > 4.0:
                xs2.append(x)
            elif x in (xf_leg, xr_leg, *nm, *nr, xm[0], xm[1], T["x"]):
                xs2[-1] = x
        prev = None
        for x in xs2:
            n = md.node(x, y, zb)
            if prev is not None:
                md.beam(prev, n, sec_boom, group=f"boom_{side}")
            prev = n
        tags[f"boom_{side}"] = [md.node(x, y, zb) for x in xs2]
        # 리프트 모터 (모터+프롭+마운트+ESC) — 마운트 위 강체 연결
        for k, x in (("Mf", xm[0]), ("Mr", xm[1])):
            nb = md.node(x, y, zb)
            nt = md.node(x, y, 92.0, tag=f"{k}_{side}")
            md.beam(nb, nt, rigid(), group="rigid")
            md.add_mass(nt, (175 + 39 + 30 + 28) * 1e-6)
        # 다리 (엘보 강체 → 소켓 입구 z = 소켓 위끝 − 깊이 → 카본 관 → 발)
        for k, x in (("legF", xf_leg), ("legR", xr_leg)):
            nb = md.node(x, y, zb)
            z_mouth = Lg["z_sock_top"] - Lg["sock"]
            z_mid = Lg["z_sock_top"] - Lg["sock"] / 2
            ne = md.node(x, y, z_mid, tag=f"{k}_elbow_{side}")
            md.beam(nb, ne, rigid(), group="rigid")
            if var.get("elbow_krot"):
                # 엘보 굽힘 유연성: 소켓 가운데에 회전 스프링 (x, y 축) — 겹친 절점 두 개
                ne2 = len(md.X); md.X.append(np.array([x, y, z_mid]))
                for dof in (0, 1, 2, 5):
                    md.springs.append((ne, ne2, dof, 1e7))
                for dof in (3, 4):
                    md.springs.append((ne, ne2, dof, var["elbow_krot"]))
                ne = ne2
            nmo = md.node(x, y, z_mouth, tag=f"{k}_mouth_{side}")
            md.beam(ne, nmo, rigid(), group="rigid")   # 소켓 속 (관 + PLA, 강체로 봄)
            z_foot_sock = Lg["zG"] + Lg["foot_t"]
            nf = md.node(x, y, Lg["zG"], tag=f"{k}_foot_{side}")
            nfs = md.node(x, y, z_foot_sock)
            md.beam(nmo, nfs, sec_leg, group=f"leg_{k}_{side}", vref=(1, 0, 0), nseg=8)
            md.beam(nfs, nf, rigid(), group="rigid")
            md.add_mass(nf, 14.5e-6)
            md.add_mass(nb, (36.1 + 19.8) * 1e-6)
            if var.get("brace"):
                # 대각 버팀대: 다리 관 아래 1/3 지점 ↔ 붐 (노드 쪽으로 brace_dx), 카본 Ø10/8
                bdx = var["brace"]
                sgn = 1 if k == "legF" else -1
                zq = z_mouth - (z_mouth - z_foot_sock) * 0.33
                cand = [i for i, p in enumerate(md.X) if abs(p[0] - x) < 1e-6 and abs(p[1] - y) < 1e-6 and z_foot_sock < p[2] < z_mouth]
                nq = min(cand, key=lambda i: abs(md.X[i][2] - zq))
                # 다리 관을 나눈 절점 중 가장 가까운 것 쓰기
                xb_t = x + sgn * bdx
                nb2 = min(tags[f"boom_{side}"], key=lambda i: abs(md.X[i][0] - xb_t))
                md.beam(nq, nb2, tube(10, 8, E_CF, G_CF, RHO_CF, "brace"), group=f"brace_{k}_{side}", nseg=4)
        # 노드 클램프: 붐 절점 ↔ (겹친) 클램프 절점 (스프링) ↔ 스파 절점 (강체)
        for k, (x0, xc, x1), zs, xsp in (("main", nm, S["z"], S["x"]), ("rear", nr, S["zr"], S["xr"])):
            nbm = md.node(xc, y, zb)
            ncl = len(md.X); md.X.append(np.array([xc, y, zb]))
            # 클램프 = 붐을 길이 Lc 에 걸쳐 받치는 탄성 받침. 수직·옆 강성 kc (N/mm, 클램프 PLA + 접촉, 해석 2 의 3D FEA 값),
            # 굽힘 회전 강성 = kc·Lc²/12 (짧은 소켓처럼), 붐 축 비틀림 kr (마찰 + 핀; 미끄럼 전은 강하게 봄)
            kc = var.get("k_clamp", K_CLAMP_DEFAULT[k])
            Lc = x1 - x0
            kr = var.get("k_clamp_rot", 1e9)
            for dof in (0, 1, 2):
                md.springs.append((nbm, ncl, dof, kc if dof in (1, 2) else 1e6))
            md.springs.append((nbm, ncl, 3, kr))
            for dof in (4, 5):
                md.springs.append((nbm, ncl, dof, kc * Lc ** 2 / 12))
            nsp = md.node(xsp, y, zs)
            md.beam(ncl, nsp, rigid(), group="rigid")
            tags[f"clamp_{k}_{side}"] = (nbm, ncl)
            md.add_mass(nbm, ((35.2 + 15.3 + 5.6) if k == "main" else (20.1 + 10.6)) * 1e-6)
        if var.get("node_block"):
            # 주 · 뒤 클램프를 한 덩어리 노드 블록으로 (x 451–570 한 파트): 두 클램프 절점을 PLA 블록 보로 잇기
            a_, b_ = tags[f"clamp_main_{side}"][1], tags[f"clamp_rear_{side}"][1]
            blk = {"A": 44.0 * 30.0, "Iy": 44.0 * 30.0 ** 3 / 12, "Iz": 30.0 * 44.0 ** 3 / 12, "J": 1.5e5, "E": PLA["E"], "G": PLA["E"] / 2.7,
                   "rho": 0.0, "D": 30.0, "d": 0, "Z": 44.0 * 30.0 ** 2 / 6, "name": "node_block"}
            md.beam(a_, b_, blk, group="node_block")
        # 붐 앞끝 마개, 꼬리 플러그, 리프트 전원선 (붐마다 113 g 고르게)
        md.add_mass(md.node(B["x0"], y, zb), 4.6e-6)
        bn = tags[f"boom_{side}"]
        for n in bn:
            md.add_mass(n, 113e-6 / len(bn))

    # ---------------------------------------------------------------- 주스파 · 뒤스파 (y 절점 공유: 리브)
    yv = sorted(set([0.0, 37.5, 75.0, 120, 170, 220, 260, 287.0, 302.0, 330, 347.0, 362.0, 365.0, 380, 400.0, 403.0, 430, 460, 500, 550,
                     600, 650, 700, 750, 800, 850, S["yEnd"]]))
    for sy in (1, -1):
        prev_m = prev_r = None
        for y in yv:
            Y = sy * y
            if sy < 0 and y == 0:
                prev_m = md.node(S["x"], 0, S["z"]); prev_r = md.node(S["xr"], 0, S["zr"]); continue
            nmn = md.node(S["x"], Y, S["z"])
            if prev_m is not None:
                ya = abs(md.X[prev_m][1]); ymid = (ya + y) / 2
                sec = sec_c if ymid < S["yOstart"] else (sec_ov if ymid < S["yCend"] else sec_o)
                grp = "spar_c" if ymid < S["yOstart"] else ("spar_ov" if ymid < S["yCend"] else "spar_o")
                md.beam(prev_m, nmn, sec, group=f"{grp}_{'R' if sy > 0 else 'L'}", vref=(0, 0, 1))
            prev_m = nmn
            if y <= 923:
                nrn = md.node(S["xr"], Y, S["zr"])
                if prev_r is not None:
                    ya = abs(md.X[prev_r][1]); ymid = (ya + y) / 2
                    sec = sec_pla_join if 400.0 <= ymid <= 403.0 else sec_r
                    md.beam(prev_r, nrn, sec, group=f"spar_r_{'R' if sy > 0 else 'L'}", vref=(0, 0, 1))
                prev_r = nrn
                # 리브: 주스파 ↔ 뒤스파. 동체 속 (|y| ≤ 75) · 노드 클램프 구간 (339–391) 은 강체,
                # 그 밖은 날개 외피 (PLA 위·아래 0.45 mm, 높이 약 0.12c) 를 xz 평면 보로 본 것 (폭 = 이웃 절점 간격의 반씩)
                i_ = yv.index(y)
                w = (yv[min(i_ + 1, len(yv) - 1)] - yv[max(i_ - 1, 0)]) / 2 or 20.0
                if y <= 75.0 or 339.0 <= y <= 391.0:
                    md.beam(nmn, nrn, rigid(), group="rigid")
                else:
                    h_ = 0.12 * gm["wing"]["c"]; t_ = 0.45
                    Af = t_ * w
                    rib = {"A": 2 * Af, "Iy": 2 * Af * (h_ / 2) ** 2 + 1.0, "Iz": 2 * t_ * w ** 3 / 12 + 1.0, "J": 4 * (h_ * w) ** 2 * t_ / (2 * (h_ + w)) * 0 + 2 * Af * (h_ / 2) ** 2,
                           "E": PLA["E"], "G": PLA["E"] / 2.7, "rho": 0.0, "D": h_, "d": 0, "Z": 2 * Af * (h_ / 2), "name": "rib"}
                    rs = var.get("rib_scale", 1.0)
                    if rs != 1.0:
                        rib = dict(rib); rib["E"] = rib["E"] * rs; rib["G"] = rib["G"] * rs
                    md.beam(nmn, nrn, rib, group="rib", vref=(0, 1, 0))
    # 노드 클램프 강체 절점을 스파 절점에 연결 (이미 같은 절점: md.node 가 같은 좌표면 같은 번호)
    # ---------------------------------------------------------------- 꼬리 ∩ (핀 = 카본 Ø8/6 만, 수평판 = 카본 봉 Ø10)
    sec_fin = tube(T["finD"], T["find"], E_CF, G_CF, RHO_CF, "fin")
    sec_stab = rod(T["stabD"], E_CF, G_CF, RHO_CF, "stab")
    for sy in (1, -1):
        y = sy * yb
        n0 = md.node(T["x"], y, zb)
        n1 = md.node(T["x"], y, T["zS"])
        md.beam(n0, n1, sec_fin, group="fin", vref=(1, 0, 0), nseg=4)
        md.add_mass(md.node(T["x"], y, (zb + T["zS"]) / 2), (66.8 + 12.6 + 2.8 + 2.2 + 45.0 + 8.4) * 1e-6)
    ns = [md.node(T["x"], y, T["zS"]) for y in np.linspace(-yb, yb, 9)]
    for a, b in zip(ns[:-1], ns[1:]):
        md.beam(a, b, sec_stab, group="stab")
    for n in ns:
        md.add_mass(n, (46 + 79 + 15.6 + 25.2 + 2.2 + 45 + 6.4) * 1e-6 / len(ns))

    # ---------------------------------------------------------------- 날개 질량 (주 65 % / 뒤 35 %)
    def wing_mass(y0, y1, m_g):
        for sy in (1, -1):
            pts = [y for y in yv if y0 <= y <= y1] or [min(yv, key=lambda q: abs(q - (y0 + y1) / 2))]
            for y in pts:
                md.add_mass(md.node(S["x"], sy * y, S["z"]), 0.65 * m_g * 1e-6 / len(pts))
                yr = max(q for q in yv if q <= 923.0 and q <= max(y, 0.0)) if y > 0 else 0.0
                md.add_mass(md.node(S["xr"], sy * yr, S["zr"]), 0.35 * m_g * 1e-6 / len(pts))
    wing_mass(0, 287, 102.1)
    wing_mass(287, 443, 99.9 + 5.6)
    wing_mass(443, 637, 105.1 + 18.6)
    wing_mass(637, 831, 117.3 + 21.1 + 5.3 + 45 + 1.6 + 35.5 + 5.6)   # 보조익 서보 45, 피토 35.5
    wing_mass(831, 1025, 95.2 + 14.2)
    # ---------------------------------------------------------------- 동체 강체 (배터리 · 동체 · 푸셔 · 전장)
    fus_pts = [(2460, 241.8, -25.9), (153.8, 522.1, 36.4), (122.0, 326.5, -13.1), (75.8, 132.0, -10.7), (48.1, 679.2, 12.2),
               (27.1, 761.3, 32.4), (26.4, 238.5, 62.8), (21.2, 483.8, -30.2), (24.4, 207.1, -21.0),
               (218, 798, 33), (48, 838, 33), (10, 769, 32.5), (60, 651, 33), (292, 383, 0), (95, 486, 35), (178.8, 500, 20)]
    md.assemble()
    m_struct = md.total_mass()  # 지금까지 (t)
    m_fus0 = sum(p[0] for p in fus_pts) * 1e-6
    m_target = var.get("mtot", gm["mVtol"]) * 1e-3
    # 설계 무게까지 모자란 질량 = '닫힘 여유' 점질량, CG 가 설계 CG (x 494) 에 오도록 x 를 정함 (동체 속, 강체에 포함)
    scale = 1.0
    m_extra = m_target - m_struct - m_fus0
    mx_now = (np.array(md.X)[:, 0] * md.m[0::6]).sum() + sum(p[0] * 1e-6 * p[1] for p in fus_pts)
    x_cg_target = var.get("x_cg", 494.0)
    x_extra = float(np.clip((x_cg_target * m_target - mx_now) / max(m_extra, 1e-9), 100.0, 760.0))
    fus_pts = fus_pts + [(m_extra * 1e6, x_extra, 20.0)]
    P = np.array([[p[1], 0.0, p[2]] for p in fus_pts]); W = np.array([p[0] for p in fus_pts]) * 1e-6 * scale
    cgf = (P * W[:, None]).sum(0) / W.sum()
    d = P - cgf
    Ixx = (W * (d[:, 1] ** 2 + d[:, 2] ** 2)).sum(); Iyy = (W * (d[:, 0] ** 2 + d[:, 2] ** 2)).sum(); Izz = (W * (d[:, 0] ** 2 + d[:, 1] ** 2)).sum()
    # 배터리 자체 크기 (215 × 약 90 × 60) 관성 더함
    mb = 2460e-6 * scale
    Iyy += mb * (215 ** 2 + 60 ** 2) / 12; Ixx += mb * (90 ** 2 + 60 ** 2) / 12; Izz += mb * (215 ** 2 + 90 ** 2) / 12
    nF = md.node(*cgf, tag="fus")
    md.add_mass(nF, W.sum())
    md.rot_inertia[nF] = (Ixx, Iyy, Izz)
    yF = gm["fusW"] / 2
    for sy in (1, -1):
        md.beam(nF, md.node(S["x"], sy * yF, S["z"]), rigid(), group="rigid")
        md.beam(nF, md.node(S["xr"], sy * yF, S["zr"]), rigid(), group="rigid")
    md.tags.update({k: v for k, v in tags.items() if not isinstance(v, list)})
    md.boom_nodes = {k: v for k, v in tags.items() if isinstance(v, list)}
    md.assemble()
    md.force_matrix()
    md.meta.update({"fus_scale": scale, "m_extra_kg": m_extra * 1e3, "x_extra": x_extra, "fus_mass_kg": W.sum() * 1e3, "fus_cg": cgf.tolist(), "fus_I": (Ixx, Iyy, Izz),
                    "m_total_kg": md.total_mass() * 1e3, "cg": md.cg().tolist(), "leg_x": (xf_leg, xr_leg),
                    "sec": {"boom": sec_boom, "leg": sec_leg, "spar_c": sec_c, "spar_o": sec_o, "spar_r": sec_r}})
    return md


def feet(md):
    return [md.tags[f"{k}_foot_{s}"] for k in ("legF", "legR") for s in ("R", "L")]


def boom_stress_outside_clamps(md, st, side=None):
    """붐 요소 중 노드 클램프 구간 (x0..x1) 안쪽은 빼고 최대 σ (클램프 가장자리 = 실제 최대)."""
    gm = md.meta["geom"]
    spans = [gm["node"]["main"][::2], gm["node"]["rear"][::2]]
    lx = md.meta["leg_x"]
    spans += [(lx[0] - 20, lx[0] + 20), (lx[1] - 20, lx[1] + 20)]
    best = {}
    for i, (a, b, sec, vref, grp) in enumerate(md.els):
        if not grp.startswith("boom"):
            continue
        if side and not grp.endswith(side):
            continue
        xa, xb = md.X[a][0], md.X[b][0]
        xm = (xa + xb) / 2
        inside = any(s0 < xm < s1 for s0, s1 in spans)
        if inside:
            continue
        reg = "front" if xm < gm["node"]["main"][0] else ("mid" if xm < gm["node"]["rear"][2] else "rear")
        key = (grp, reg)
        if key not in best or st["sig"][i] > best[key][0]:
            best[key] = (float(st["sig"][i]), float(xm), float(st["M"][i]), float(st["tau"][i]), float(st["T"][i]))
    return best


def group_max(md, st, prefix, val="sig"):
    idx = [i for i, e in enumerate(md.els) if e[4].startswith(prefix)]
    if not idx:
        return None
    i = max(idx, key=lambda j: st[val][j])
    a, b = md.els[i][0], md.els[i][1]
    return {"val": float(st[val][i]), "el": i, "grp": md.els[i][4], "x": ((md.X[a] + md.X[b]) / 2).round(1).tolist(),
            "M": float(st["M"][i]), "N": float(st["N"][i]), "T": float(st["T"][i]), "tau": float(st["tau"][i])}


def spar_overlap_split(md, st):
    """겹침 구간 모멘트를 두 관의 EI 비로 나눠 각 관 응력."""
    out = []
    sc, so = md.meta["sec"]["spar_c"], md.meta["sec"]["spar_o"]
    fc = sc["Iy"] / (sc["Iy"] + so["Iy"])
    for i, e in enumerate(md.els):
        if e[4].startswith("spar_ov"):
            M = st["M"][i]
            out.append((M * fc / sc["Z"], M * (1 - fc) / so["Z"]))
    return out


if __name__ == "__main__":
    md = build()
    print("절점", md.nn, "요소", len(md.els), "질량", round(md.meta["m_total_kg"], 3), "kg  CG", np.round(md.meta["cg"], 1),
          "동체 질량", round(md.meta["fus_mass_kg"], 3), "여유 질량", round(md.meta["m_extra_kg"]), "g @x", round(md.meta["x_extra"]), "I", np.round(md.meta["fus_I"],0))
