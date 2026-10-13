"""B6: 새 꼬리 식(닫힌 상수 없음, 고정점 반복)을 computeDesign 결과(b = 1500/1800/2050/2200)에 넣어 본다. 읽기만."""
import json, math
from pathlib import Path
H = Path(__file__).resolve().parent
D = json.load(open(H / "cd_dump.json", encoding="utf-8"))
CANT, SWLE, SWTE, TCS = 15.0, 14.0, 12.0, 0.12
kL, kT, ta, w6 = math.tan(math.radians(SWLE)), math.tan(math.radians(SWTE)), math.tan(math.radians(CANT)), math.tan(math.radians(6))
VVT = 0.045
ceil5 = lambda v: math.ceil(v / 5 - 1e-9) * 5
ceil1 = lambda v: math.ceil(v - 1e-9)
ceilh = lambda v: math.ceil(v * 2 - 1e-9) / 2


def new_tail(d, round_ch=ceil1, swte=SWTE):
    kT = math.tan(math.radians(swte))
    S, MAC, b, yb, xAC = d["S"], d["MAC"], d["b"], d["yb"], d["xACw"]
    zB, rB = d["zB"], d["rB"]
    z_r = zB + rB
    T = d["tail"]
    VhRef = max(0.60, T["Vh"])                       # 지금 식이 같은 b 에서 주는 Vh (≥ 0.60 SHAPE 목표)
    X0 = ceil5(d["xr"] + d["R"] + max(25, 0.15 * d["R"]))   # 지금 x_s 식의 디스크 간격 항 그대로 (핀 뿌리 LE)
    ch, hf = 120.0, 200.0
    for it in range(60):
        zm = zB + hf + TCS * ch / 2
        xs = X0 + kL * (zm - z_r)
        hf_wake = d["pz"] + d["pR"] + 20 + (xs - d["px"]) * w6 - zB   # computeDesign: RpRule+(zThrEst−zBest)+20+(xs−xPP)tan6
        hfN = max(hf_wake + 1.0, 0.25 * 2 * yb)
        yI = yb - (zB + hfN + TCS * ch / 2 - zB) * ta
        Bfc = 2 * yI
        lh = xs + 0.25 * ch - xAC
        chN = max(VhRef * S * MAC / (Bfc * lh), Bfc / 7, 120.0)
        dd = abs(chN - ch) + abs(hfN - hf)
        ch, hf = chN, hfN
        if dd < 1e-3:
            break
    ch = round_ch(ch); hf = ceilh(hf)
    # 반올림 뒤 한 번 더 (xs, lh 다시)
    zm = zB + hf + TCS * ch / 2
    xs = X0 + kL * (zm - z_r)
    yI = yb - (zm - zB) * ta; Bfc = 2 * yI
    lh = xs + 0.25 * ch - xAC
    Sh = Bfc * ch; Vh = Sh * lh / (S * MAC)
    cfr = ch + (zm - z_r) * (kL - kT)
    c_mid_root = ch + (zm - zB) * (kL - kT)
    Sv = 2 * hf * (c_mid_root + ch) / 2
    zmid = zB + hf / 2
    xl = X0 + kL * (zmid - z_r); xt = X0 + cfr + kT * (zmid - z_r)
    lv = xl + 0.25 * (xt - xl) - xAC
    Vv = Sv * lv / (S * b); Vv_c = Vv * math.cos(math.radians(CANT))
    stab_under = zB + hf
    return {"swTE": swte, "it": it + 1, "X0": X0, "disk_gap_x": round(X0 - d["xr"] - d["R"], 1), "hf": hf, "zStabUnder": round(stab_under, 2),
            "zm": round(zm, 2), "xs": round(xs, 1), "ch": ch, "Bfc": round(Bfc, 1), "lh": round(lh, 1), "cfr": round(cfr, 1),
            "Vh": round(Vh, 4), "VhRef": round(VhRef, 4), "Vh_ok": Vh >= VhRef - 1e-9, "Vv_cant": round(Vv_c, 4),
            "Vv_ok_0045": Vv_c >= VVT, "stabPush": round(stab_under - (d["pz"] + d["pR"]), 1), "ARt": round(Bfc / ch, 2)}


def new_tail_vv(d, round_ch=ceil1):
    """Vv·cos15 < 0.045 이면 TE 후퇴 swTE 를 12° 에서 0.5° 씩 줄여 핀 뿌리 시위를 늘린다 (0° 까지)"""
    sw = SWTE
    while True:
        r = new_tail(d, round_ch, sw)
        if r["Vv_ok_0045"] or sw <= 0:
            return r
        sw = round(sw - 0.5, 1)


out = {}
for b, d in D.items():
    T = d["tail"]
    out[b] = {"current": {k: round(T[k], 4) if isinstance(T[k], float) else T[k] for k in ("xs", "ch", "hf", "cfr", "Vh", "Vv", "lh", "zStabUnder", "xFinLE")},
              "current_stabPush": round(d["stabPush"], 1), "current_disk_gap_x": round(d["rearDiskFin"], 1),
              "new_ceil1": new_tail_vv(d), "new_ceil5": new_tail_vv(d, ceil5)}
json.dump(out, open(H.parent.parent / "work" / "param_eval.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for b, o in out.items():
    n = o["new_ceil1"]
    print(b, "cur", o["current"]["ch"], o["current"]["Vh"], o["current"]["Vv"], o["current_stabPush"], "| new", n)
    print("   ceil5:", {k: o["new_ceil5"][k] for k in ("ch", "Vh", "Vv_cant", "Vv_ok_0045", "swTE")})
