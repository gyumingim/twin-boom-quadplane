"""SHAPE FREEZE 규칙 구현 + 3면도 (design/shape/SHAPE.md 2장 규칙과 1:1 대응). v2: 리뷰 3건 반영. v3 (rev3, 2026-10-05):
합친 중앙 조각(R-C1), 대각 배치 허용, 뿌리 필렛 목업 값(R-C3), Mugin 꼬리(R-T1·T4·T8, 목업 TailQ 와 같은 식), AT3520 푸셔.

실행:  python design/shape/draw_shape.py            # b=2050 c=235, b=2400 c=240 그림 + 표 출력
       python design/shape/draw_shape.py 2000 250   # 임의 b, c 그림 하나 더
출력:  design/shape/img/shape_b{b}_c{c}.svg / .png, design/shape/img/shape_values.json
읽기 전용 입력: design/analysis/xfoil/sd7062.dat (없으면 근사 익형 사용)

좌표: x = 날개 뿌리 앞전(LE) 0, 뒤로 +.  y = 오른쪽 +.  z = 동체 중심선 0, 위로 +.  단위 mm.
규칙 기호는 SHAPE.md 와 같다 (R-xx 번호).
"""
import json, math, pathlib, sys, datetime

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, Polygon, FancyBboxPatch

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
IMG = HERE / "img"
IN = 25.4

# ---------------------------------------------------------------- 고정 상수 (SHAPE.md 1장·2장)
# v2 (2026-10-04): review_aero.md / review_build.md / review_consistency.md 수정 반영.
P = dict(
    DP_in=12.0,          # R-P1 푸셔 프롭 설계값 (상한 약 12″, DECISIONS.md:23)
    DL_range=(13, 18),   # R-L1 후보. 17~18″ = MN501-S 공식 권장, 13~16″ = 추력 추정값
    rho0=1 / 3,          # R-B1 붐 간격 비율 하한 (computeDesign 기본)
    rho_max=0.36,        # R-B1 상한 (상용기 최대 0.369)
    cFus=20.0, cFus_k=0.13,   # R-B1 ① 리프트 팁↔동체 ≥ max(20, 0.13·D_L) (CORE P25, review_aero 8)
    wake_k=0.8, wake_m=10.0,  # R-B1 ② 천이 후류(수축) 0.8·Rp + 10
    cruise_m=15.0,       # R-B1 ② 순항 후류(무수축) Rp + 15 (review_aero 4, R-L2 겹침 판정과 같은 값)
    hMot=50.0,           # R-L3 붐 윗면→리프트 프롭면 = MN501-S 높이 34 + 마운트 16 (임시)
    zB_off=0.0,          # R-B4 붐 축 = 날개 아랫면 (노드블록 안에 반쯤 묻음, review_build M8 ①)
    zThr_k=0.20,         # R-P3 추력선 z = 0.20·H = 꼬리 끝 원 중심
    xT_min=1.30,         # R-F4 동체 끝 x ≥ 1.30·c (review_aero 2·4)
    bot0=0.25, side0=0.35, top0=0.30,   # R-F8 아랫면·옆면·윗면(새들 꼭대기) 수렴 시작 (×c)
    ang_bot=18.0, ang_top=15.0,         # R-F4 수렴각 상한 (deg)
    cover=3.0,           # R-C2 새들이 날개 윗면을 덮는 최소 두께 (TE까지)
    pStand=73.0,         # R-P2 방화벽 → 프롭면 = AT3520 공식 길이 65 + 어댑터 8 (computeDesign 과 같음)
    rT_min=35.0,         # R-F5 꼬리 끝 반지름 하한 (AT3520 Ø43 → 반지름 21.5 + 여유)
    nose_c=2.15,         # R-F3 기수→LE ≥ 2.15·c
    nose_lead=0.30,      # R-F3 기수가 앞 모터보다 0.30·c 앞
    Vh=0.60, ARh_max=7.0, ch_min=120.0,  # R-T3 (review_aero 1·11, ∩ 끝판 효과로 AR_h 7 허용)
    Vv=0.045, cv_min=100.0,              # R-T4/T5 (review_aero 6)
    bs_fin=0.25,         # R-T5 핀 높이 ≥ 0.25·붐 간격 (Mugin 0.25~0.36)
    alpha_wake=6.0,      # R-T5 후류 상승각 α−ε (deg)
    fin_root=1.15,       # (v2 값, 쓰지 않음) v3 은 아래 Mugin 규칙
    tq_rc=0.25,          # R-T8 핀↔수평판 굽힘 중심선 반경 / c_h (목업 TQ_RC)
    tq_elev=0.70, tq_rud=0.40,           # R-T8 승강타 힌지 / c_h, 방향타 시위 / c_h (목업 TQ_ELEV / TQ_RUD)
    cfr_min=1.2, cfr_max=1.6, cfr_cap=230.0,   # R-T4 핀 뿌리 c_fr ∈ [1.2, 1.6]·c_h, ≤ 230 (평면 출력)
    tail_joint=10.0,     # R-T7 굽힘 끝 → 수평판 이음
    fil_mid=0.13, fil_end=0.05, fil_le=0.22, fil_te=0.12, fil_droop=0.10,   # R-C3 뿌리 필렛·페어링 / c (목업 RootFillet)
    fil_y1=103.0, stub_face=104.2, tongue_LT=13.5,   # R-C1 필렛 끝 |y|, 합친 조각 끝면, 혀 길이 (iface_fillet / iface_wing_fus)
    bat_L=215.0, hatch_clr=15.0,          # R-C4 해치 ≥ 배터리 길이 + 15 (G-Tech 6S 22000 길이 [확인 필요])
    gear_track=0.18, gear_h=0.04, gear_x=0.15,  # R-G
    seg=235.0,           # 부품 조각 한 변 설계값 (240 − 여유 5). 대각 배치 허용 (REQUIREMENTS rev3)
    hatch_max=195.0,     # R-C4 해치 한 장 길이 상한 (동체 조각 235 − 이음 20×2)
    BED=250.0, MARGIN=6.0, brim=5.0,     # 날개 조각 대각 맞춤 (c + t + 2·brim)/√2 ≤ BED − MARGIN
    OD_struct=25.0,      # R-B3 강도·진동 최소 OD 임시값 [확인 필요] (geom_1800.json boom.OD 25, 낡은 입력)
    Lboom_max=1950.0, spar_max=980.0, spar_ins=50.0,
)
TUBES = [20, 22, 25, 30]     # R-B3 시판 튜브 클램프 크기 (review_build C3)


def TAN(deg): return math.tan(math.radians(deg))
def r5(v): return 5 * round(v / 5)
def ceil5(v): return 5 * math.ceil(v / 5 - 1e-9)


def load_airfoil():
    f = ROOT / "design/analysis/xfoil/sd7062.dat"
    try:
        pts = []
        for ln in f.read_text().splitlines()[1:]:
            s = ln.split()
            if len(s) == 2:
                pts.append((float(s[0]), float(s[1])))
        a = np.array(pts)
        if len(a) > 20:
            return a
    except OSError:
        pass
    x = np.linspace(0, 1, 40)            # 근사: 14 % 두께, 4 % 캠버
    t = 0.14 / 0.2 * (0.2969 * np.sqrt(x) - 0.126 * x - 0.3516 * x**2 + 0.2843 * x**3 - 0.1015 * x**4)
    cam = 0.04 * np.sin(np.pi * x)
    return np.vstack([np.c_[x[::-1], (cam + t)[::-1]], np.c_[x[1:], (cam - t)[1:]]])


AF = load_airfoil()
AF_UP = AF[: np.argmin(AF[:, 0]) + 1][::-1]
T_REL = AF[:, 1].max() - AF[:, 1].min()


def af_up(zChord, c, xc):
    return zChord + np.interp(np.asarray(xc) / c, AF_UP[:, 0], AF_UP[:, 1]) * c


# ---------------------------------------------------------------- 규칙 (SHAPE.md 2장)
def design(b, c=240.0, DL_in=None, DP_in=None):
    assert c <= 250, "시위 c ≤ 250 (요구)"
    g = dict(b=b, c=c)
    DP_in = DP_in or P["DP_in"]
    Rp = DP_in * IN / 2
    # R-F1 동체 단면
    W = max(120, r5(0.072 * b)); H = max(115, r5(0.069 * b))
    # R-W2 날개 높이 (고익): 뿌리 아랫면 = 동체 윗면
    zW = H / 2
    ylo = AF[:, 1].min()
    zChord = zW - ylo * c
    zWtop = zW + T_REL * c
    # R-B3 붐 튜브: 클램프 집합 {20,22,25,30} 중 max(0.012b, 강도 최소) 이상
    od_req = max(0.012 * b, P["OD_struct"])
    OD = next((t for t in TUBES if t >= od_req), TUBES[-1])
    od_ok = od_req <= TUBES[-1]
    rB = OD / 2
    zB = zW + P["zB_off"]                 # R-B4
    zProp = zB + rB + P["hMot"]           # R-L3
    zThr = P["zThr_k"] * H                # R-P3
    dz = zProp - zThr
    wake_h = math.sqrt(max(0.0, (P["wake_k"] * Rp + P["wake_m"]) ** 2 - dz ** 2))
    wake_c = math.sqrt(max(0.0, (Rp + P["cruise_m"]) ** 2 - dz ** 2))

    def yb_need(R):                       # R-B1
        return max(R + W / 2 + max(P["cFus"], P["cFus_k"] * 2 * R), R + wake_h, R + wake_c, Rp + rB + 15)

    # R-L1 리프트 프롭 기하 상한: ρ ≤ ρmax 안에 들어가는 가장 큰 인치 (실제 선택은 추력표)
    fit = [n for n in range(P["DL_range"][0], P["DL_range"][1] + 1)
           if yb_need(n * IN / 2) <= P["rho_max"] * b / 2]
    DL_fit = max(fit) if fit else None
    DL_in = DL_in or DL_fit or P["DL_range"][0]
    R = DL_in * IN / 2
    yb = max(r5(P["rho0"] * b / 2), ceil5(yb_need(R)))
    rho = 2 * yb / b
    # R-W3 CG
    xCG = 0.30 * c
    # R-F5 꼬리 끝, R-F4 동체 끝 (수렴각 규칙), R-P2 푸셔
    rT = max(P["rT_min"], 0.25 * H)
    dz_bot = H / 2 + zThr - rT
    z_top0 = float(af_up(zChord, c, P["top0"] * c)) + 0.03 * c
    dz_top = z_top0 - (zThr + rT)
    cand = [P["xT_min"] * c,
            P["bot0"] * c + 1.5 * dz_bot / TAN(P["ang_bot"]),
            P["top0"] * c + 1.5 * dz_top / TAN(P["ang_top"])]
    xT = ceil5(max(cand))
    xT_rule = ["1.30c", "아랫면 18°", "윗면 15°"][int(np.argmax(cand))]
    # 새들(꼬리 원뿔 윗선)이 뿌리 날개 윗면을 TE까지 3 mm 이상 덮도록 x_T를 늘린다
    stub = dict(H=H, xN=-10 * c, Ln=1.2 * W, c=c, zThr=zThr, rT=rT, zChord=zChord)
    xx = np.linspace(P["top0"] * c, c, 60)
    for _ in range(60):
        stub["xT"] = xT
        if np.min(fus_top(stub, xx) - af_up(zChord, c, xx)) >= P["cover"]:
            break
        xT += 5
        xT_rule = "새들 덮개"
    xP = xT + P["pStand"]
    # R-L2 앞뒤 팔
    conflict = math.hypot(yb - R, dz) < Rp + P["cruise_m"]
    d_front = xCG + R + 15
    d_rear = (xP + 40 + R - xCG) if conflict else (c + 15 + R - xCG)
    d = ceil5(max(0.25 * b, d_front, d_rear))
    d_rule = ["0.25b", "앞(LE)", "뒤(푸셔)" if conflict else "뒤(TE)"][int(np.argmax([0.25 * b, d_front, d_rear]))]
    xf, xr = xCG - d, xCG + d
    # R-F3 기수
    xN = r5(min(-P["nose_c"] * c, xf - P["nose_lead"] * c))
    Lf = xT - xN
    Ln = 1.2 * W                          # R-F2 달걀형 기수 길이
    # R-T ∩ 꼬리 — v3 Mugin식 (고정점 반복, 목업 TailQ / computeDesign 6절과 같은 식)
    #   핀 끝 시위 = c_h (굽힘 R 로 수평판과 같은 단면), 핀 뿌리 c_fr = clamp(ceil5(Vv·b²·c/(h_f·l_h) − c_h), 1.2c_h, min(1.6c_h, 230))
    span_h = 2 * yb
    gapF = max(25.0, 0.15 * R)            # R-T1 핀 LE ↔ 뒤 디스크

    def cfr_of(hf_, lh_, ch_):
        return float(np.clip(ceil5(P["Vv"] * b * b * c / (hf_ * lh_) - ch_), P["cfr_min"] * ch_, min(P["cfr_max"] * ch_, P["cfr_cap"])))

    ch, cfr, hf = 0.6 * c, 0.8 * c, 200.0
    for _ in range(50):
        xs = ceil5(max(3.30 * c, xr + R + gapF + cfr - ch))
        lh = xs + 0.25 * ch - 0.25 * c
        ch_n = max(P["Vh"] * b * c * c / (span_h * lh), span_h / P["ARh_max"], P["ch_min"])
        hP = Rp + (zThr - zB) + 20 + (xs - xP) * TAN(P["alpha_wake"])
        hf_n = max(hP, P["bs_fin"] * span_h)
        cfr_n = cfr_of(hf_n, lh, ch_n)
        if abs(ch_n - ch) + abs(cfr_n - cfr) + abs(hf_n - hf) < 0.01:
            break
        ch, cfr, hf = ch_n, cfr_n, hf_n
    ch, hf = ceil5(ch), ceil5(hf)
    hf_rule = "푸셔 후류" if hP >= P["bs_fin"] * span_h else "0.25·붐간격"
    xs = ceil5(max(3.30 * c, xr + R + gapF + cfr - ch))
    for _ in range(10):
        lh = xs + 0.25 * ch - 0.25 * c
        cfr = cfr_of(hf, lh, ch)
        xs_n = ceil5(max(3.30 * c, xr + R + gapF + cfr - ch))
        if xs_n == xs:
            break
        xs = xs_n
    lh = xs + 0.25 * ch - 0.25 * c
    cv = ch                               # 핀 끝 시위 = 수평판 시위
    Vh = span_h * ch * lh / (b * c * c)
    ARh = span_h / ch
    Sv = (cfr + cv) * hf                  # 핀 2장 합
    Vv = Sv * lh / (b * c * b)
    Rbend = P["tq_rc"] * ch
    zStab = zB + hf
    # R-B5 붐 범위
    xB0, xB1 = xf - 35, xs + ch
    # R-W4 보조익
    yA0, yA1 = max(0.40 * b / 2, yb + 20), 0.93 * b / 2
    # R-G 착륙장치
    track = r5(P["gear_track"] * b)
    hG = max(r5(P["gear_h"] * b), ceil5(Rp + 30 - zThr - H / 2))
    zG = -H / 2 - hG
    xg = (r5(xCG - P["gear_x"] * Lf), r5(xCG + P["gear_x"] * Lf))
    # R-C4 해치 구역과 동체 조각 (균등 분할 — keepout 반영은 CAD 단계)
    # R-C1 (v3): 코 조각 [x_N .. −0.5] 을 ≤ 236 같은 길이로 + 합친 중앙 조각 [−0.5 .. c + 1.2] + 꼬리 조각 [c + 1.2 .. x_T]
    n_front = max(1, math.ceil((-0.5 - xN) / 236.0))
    cuts = [xN + (-0.5 - xN) * k / n_front for k in range(n_front + 1)] + [c + 1.2, xT]
    n_F = len(cuts) - 1
    # R-C4 (v3): 해치 한 장, 길이 = min(배터리 + 15, 235), 합친 조각 앞 분할선 − 20 에서 끝 (분할선을 넘어도 됨)
    hatch_len = min(P["seg"], P["bat_L"] + P["hatch_clr"])
    hatches = [(-0.5 - 20.0 - hatch_len, -0.5 - 20.0)]
    saddle_top = float(af_up(zChord, c, 0.30 * c)) + 0.03 * c
    sec_h = saddle_top + H / 2            # 동체 조각 단면 높이 (아랫면~새들 윗면)
    t_wing = T_REL * c
    diag = (c + t_wing + 2 * P["brim"]) / math.sqrt(2)
    g.update(dict(
        DP_in=DP_in, Rp=Rp, DL_in=DL_in, DL_fit=DL_fit, R=R, W=W, H=H, zW=zW, zChord=zChord, zWtop=zWtop,
        OD=OD, od_req=od_req, od_ok=od_ok, rB=rB, zB=zB, zProp=zProp, zThr=zThr, dz=dz, wake_h=wake_h,
        wake_c=wake_c, yb=yb, rho=rho, xCG=xCG, xT=xT, xT_rule=xT_rule, xP=xP, conflict=conflict, d=d,
        d_rule=d_rule, xf=xf, xr=xr, xN=xN, Lf=Lf, Ln=Ln, rT=rT, span_h=span_h, ch=ch, cv=cv, xs=xs, lh=lh,
        Vh=Vh, ARh=ARh, cfr=cfr, hf=hf, hf_rule=hf_rule, Sv=Sv, Vv=Vv, zStab=zStab, xB0=xB0, xB1=xB1,
        Lboom=xB1 - xB0, yA0=yA0, yA1=yA1, track=track, hG=hG, zG=zG, xg=xg, AR=b / c, S_dm2=b * c / 1e4,
        L_total=max(xB1, xP) - min(xN, xf - R), H_total=zStab + 0.10 * ch - zG,
        fillet_mid=P["fil_mid"] * c, fillet_end=P["fil_end"] * c, fil_le=P["fil_le"] * c, fil_te=P["fil_te"] * c,
        fil_droop=P["fil_droop"] * c, cuts=cuts, hatches=hatches, sec_h=sec_h, Rbend=Rbend,
        elev_hinge=xs + P["tq_elev"] * ch, rud_chord=P["tq_rud"] * ch, tail_joint_y=yb - Rbend - P["tail_joint"],
        merged_w=2 * (P["stub_face"] + P["tongue_LT"]), merged_x=(-0.5, c + 1.2),
        TE_push_c=(xP - c) / c, diag=diag, spar=span_h + 2 * P["spar_ins"], gapF=gapF,
    ))
    sl = slopes(g)
    g["slope"] = sl
    g["chk"] = dict(
        tip_fus=yb - R - W / 2, tip_fus_D=(yb - R - W / 2) / (2 * R),
        wake_hover=math.hypot(yb - R, dz) - (P["wake_k"] * Rp + P["wake_m"]),
        wake_cruise=math.hypot(yb - R, dz) - Rp,
        fdisk_LE=-(xf + R), rdisk_TE=xr - R - c, rdisk_push=xr - R - xP,
        rdisk_fin=(xs + ch - cfr) - (xr + R), push_stab=zStab - (zThr + Rp),
        push_stab_alpha=zStab - (zThr + Rp) - (xs - xP) * TAN(P["alpha_wake"]),
        push_ground=(zThr - Rp) - zG, nose_ahead_motor=xf - xN,
    )
    xx = np.linspace(P["top0"] * c, c, 60)
    g["saddle_cover"] = float(np.min(fus_top(g, xx) - af_up(zChord, c, xx)))
    k = g["chk"]
    g["checks"] = [
        ("새들이 날개 윗면을 덮음 (0.30c~TE)", f"{g['saddle_cover']:.0f}", "≥ 3", g["saddle_cover"] >= 2.99),   # (이름, 값, 기준, 통과)
        ("동체 조각 단면 W × (H + 새들)", f"{W:.0f} × {sec_h:.0f}", "≤ 235", max(W, sec_h) <= 235),
        ("날개 조각 대각 (c+t+2·brim)/√2", f"{diag:.0f}", f"≤ {P['BED'] - P['MARGIN']:.0f}", diag <= P["BED"] - P["MARGIN"]),
        ("수평판 시위 / 핀 뿌리 (평면 출력)", f"{ch:.0f} / {cfr:.0f}", "≤ 230", max(ch, cfr) <= 230),
        ("합친 중앙 조각 시위 (세워 출력 Z)", f"{c + 1.7:.0f}", "≤ 240", c + 1.7 <= 240),
        ("합친 중앙 조각 폭 2·(끝면 + 혀)", f"{2 * (P['stub_face'] + P['tongue_LT']):.0f}", "≤ 240", 2 * (P["stub_face"] + P["tongue_LT"]) <= 240),
        ("꼬리 조각 x (동체 끝 − 합친 조각 뒤)", f"{xT - (c + 1.2):.0f}", "≤ 236", xT - (c + 1.2) <= 236),
        ("핀+굽힘+포드 조각 높이", f"{hf + 0.12 * ch + (OD + 6) / 2:.0f}", "≤ 240", hf + 0.12 * ch + (OD + 6) / 2 <= 240),
        ("붐 튜브 OD (클램프 구매 가능)", f"Ø{OD} (필요 {od_req:.1f})", "필요 ≤ 30", od_ok),
        ("붐 길이 (2 m 재고)", f"{xB1 - xB0:.0f}", f"≤ {P['Lboom_max']:.0f}", xB1 - xB0 <= P["Lboom_max"]),
        ("중앙 스파 2yb + 2·50 (1 m 재고)", f"{span_h + 2 * P['spar_ins']:.0f}", f"≤ {P['spar_max']:.0f}",
         span_h + 2 * P["spar_ins"] <= P["spar_max"]),
        ("동체 수렴각 아래/옆/위", f"{sl['bot']:.0f}° / {sl['side']:.0f}° / {sl['top']:.0f}°", "≤ 18 / 18 / 15",
         sl["bot"] <= 18.5 and sl["side"] <= 18.5 and sl["top"] <= 15.5),
        ("Vh", f"{Vh:.2f}", "0.55~0.75", 0.55 <= Vh <= 0.75),
        ("Vv", f"{Vv:.3f}", "0.035~0.055", 0.035 <= Vv <= 0.055),
        ("수평판 AR", f"{ARh:.1f}", "≤ 7.0", ARh <= 7.0 + 1e-6),
        ("날개 AR", f"{b / c:.1f}", "≤ 10 (computeDesign 점검)", b / c <= 10.0 + 1e-6),
        ("순항 후류 ↔ 뒤 디스크 (3D)", f"{k['wake_cruise']:.0f}", "≥ 15", k["wake_cruise"] >= 14.5),
        ("후류(α−ε 6°) ↔ 수평판", f"{k['push_stab_alpha']:.0f}", "≥ 20", k["push_stab_alpha"] >= 19.5),
        ("리프트 팁 ↔ 동체 / D_L", f"{k['tip_fus_D']:.2f}", "≥ 0.13", k["tip_fus_D"] >= 0.13 - 1e-3),
        ("푸셔 팁 ↔ 지면", f"{k['push_ground']:.0f}", "≥ 30", k["push_ground"] >= 29.5),
    ]
    g["pieces"] = dict(
        fuselage=n_F, hatch=len(hatches), merged=1, centre_wing=2 * math.ceil((yb - P["stub_face"]) / P["seg"]),
        outer_wing_each=math.ceil((b / 2 - yb) / P["seg"]),
        stab=math.ceil(2 * (yb - Rbend - P["tail_joint"]) / P["seg"]), fin_each=1,
    )
    return g


# ---------------------------------------------------------------- 외형 곡선
def smooth(t):
    t = np.clip(t, 0, 1)
    return 3 * t**2 - 2 * t**3


def fus_halfwidth(g, x):
    W, xN, Ln, c, xT, rT = g["W"], g["xN"], g["Ln"], g["c"], g["xT"], g["rT"]
    x = np.asarray(x, float)
    s = np.clip((x - xN) / Ln, 0, 1)
    nose = W / 2 * np.sqrt(1 - (1 - s) ** 2)
    x0 = P["side0"] * c
    tail = W / 2 + (rT - W / 2) * smooth((x - x0) / (xT - x0))
    return np.where(x < xN + Ln, nose, np.where(x < x0, W / 2, tail))


def fus_bottom(g, x):
    H, xN, Ln, c, xT = g["H"], g["xN"], g["Ln"], g["c"], g["xT"]
    x = np.asarray(x, float)
    s = np.clip((x - xN) / Ln, 0, 1)
    nose = -H / 2 * np.sqrt(1 - (1 - s) ** 2)
    x0 = P["bot0"] * c
    zt_end = g["zThr"] - g["rT"]
    tail = -H / 2 + (zt_end + H / 2) * smooth((x - x0) / (xT - x0))
    return np.where(x < xN + Ln, nose, np.where(x < x0, -H / 2, tail))


def af_upper(g, xc):
    """뿌리 익형 윗면 z (x: 0..c)"""
    return af_up(g["zChord"], g["c"], xc)


def fus_top(g, x):
    """기수 → 새들 페어링(R-C2, 꼭대기 0.30c) → 꼬리 원뿔(smoothstep, ≤ 15°)"""
    from scipy.interpolate import PchipInterpolator
    H, xN, Ln, c, xT = g["H"], g["xN"], g["Ln"], g["c"], g["xT"]
    x = np.asarray(x, float)
    s = np.clip((x - xN) / Ln, 0, 1)
    nose = H / 2 * np.sqrt(1 - (1 - s) ** 2)
    add = 0.03 * c
    x7 = P["top0"] * c
    kx = [xN + Ln, -0.6 * c, -0.15 * c, x7]
    kz = [H / 2, H / 2, float(af_upper(g, 0.0)) + add * 0.4, float(af_upper(g, x7)) + add]
    if kx[0] >= kx[1]:
        kx, kz = kx[1:], kz[1:]
    mid = PchipInterpolator(kx, kz)(np.clip(x, kx[0], kx[-1]))
    z7 = kz[-1]
    tail = z7 + (g["zThr"] + g["rT"] - z7) * smooth((x - x7) / (xT - x7))
    mid = np.where(x > x7, tail, mid)
    return np.where(x < xN + Ln, np.maximum(nose, np.minimum(mid, nose)), mid)


def slopes(g):
    """동체 뒤쪽(x 0 ~ x_T) 외형 최대 기울기 (deg)"""
    out = {}
    for k, f, x0 in (("bot", fus_bottom, 0.0), ("side", fus_halfwidth, 0.0), ("top", fus_top, 0.30 * g["c"])):
        x = np.linspace(x0, g["xT"], 800)
        z = f(g, x)
        out[k] = float(np.degrees(np.arctan(np.max(np.abs(np.gradient(z, x))))))
    return out


# ---------------------------------------------------------------- 그림
INK, WING, FUS, PROP, TAIL, DIM, GRD = "#222", "#dfe7f1", "#c9d3df", "#d9534f", "#e9e2cf", "#2a6fb0", "#8a8a8a"


def dim(ax, p0, p1, text, off=(0, 0), fs=7.5, col=DIM, rot=None):
    (x0, y0), (x1, y1) = p0, p1
    ox, oy = off
    ax.annotate("", (x0 + ox, y0 + oy), (x1 + ox, y1 + oy),
                arrowprops=dict(arrowstyle="<->", color=col, lw=0.7, shrinkA=0, shrinkB=0))
    for (x, y) in (p0, p1):
        if ox or oy:
            ax.plot([x, x + ox * 1.08], [y, y + oy * 1.08], color=col, lw=0.4)
    xm, ym = (x0 + x1) / 2 + ox, (y0 + y1) / 2 + oy
    if rot is None:
        rot = 90 if abs(x1 - x0) < abs(y1 - y0) else 0
    ax.text(xm, ym, text, color=col, fontsize=fs, ha="center", va="center", rotation=rot,
            bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.9))


def top_view(ax, g):
    b, c, yb, R = g["b"], g["c"], g["yb"], g["R"]
    # 날개 (직사각, 상반각 0)
    ax.add_patch(Rectangle((0, -b / 2), c, b, fc=WING, ec=INK, lw=0.8, zorder=2))
    for s in (1, -1):  # 보조익
        y0, y1 = sorted((s * g["yA0"], s * g["yA1"]))
        ax.add_patch(Rectangle((0.75 * c, y0), 0.25 * c, y1 - y0, fc="#b9c8da", ec=INK, lw=0.5, zorder=3))
    # 중앙익 영역 (붐 사이, 날개 조각으로 출력)
    ax.add_patch(Rectangle((0, -yb), c, 2 * yb, fc="#cfdbe9", ec=INK, lw=0.5, ls="--", zorder=3))
    # 동체 평면
    x = np.linspace(g["xN"], g["xT"], 300)
    w = fus_halfwidth(g, x)
    ax.add_patch(Polygon(np.r_[np.c_[x, w], np.c_[x[::-1], -w[::-1]]], fc=FUS, ec=INK, lw=0.9, zorder=5))
    # 새들 페어링 (R-C2)
    xs_ = np.linspace(-0.6 * g["c"], g["c"], 60)
    ws = 0.4 * g["W"] * np.sin(np.clip((xs_ + 0.6 * c) / (1.6 * c), 0, 1) * np.pi) ** 0.6
    ax.plot(xs_, ws, color=INK, lw=0.4, zorder=6); ax.plot(xs_, -ws, color=INK, lw=0.4, zorder=6)
    # 붐
    for s in (1, -1):
        ax.add_patch(Rectangle((g["xB0"], s * yb - g["rB"]), g["Lboom"], 2 * g["rB"], fc="#555", ec=INK, lw=0.5, zorder=4))
        for xm in (g["xf"], g["xr"]):
            ax.add_patch(Circle((xm, s * yb), R, fc=PROP, alpha=0.10, ec=PROP, lw=0.8, zorder=7))
            ax.add_patch(Circle((xm, s * yb), 22, fc="#333", ec=INK, lw=0.5, zorder=8))
        # 핀 (위에서 보면 붐 위 얇은 판)
        ax.add_patch(Rectangle((g["xs"] + g["ch"] - g["cfr"], s * yb - 4), g["cfr"], 8, fc=TAIL, ec=INK, lw=0.5, zorder=8))
    # 수평판
    ax.add_patch(Rectangle((g["xs"], -yb), g["ch"], 2 * yb, fc=TAIL, ec=INK, lw=0.8, zorder=6))
    ax.add_patch(Rectangle((g["xs"] + 0.65 * g["ch"], -yb + 10), 0.35 * g["ch"], 2 * yb - 20, fc="#d8ceb2", ec=INK, lw=0.4, zorder=7))
    # 푸셔
    ax.add_patch(Rectangle((g["xP"] - 6, -g["Rp"]), 12, 2 * g["Rp"], fc=PROP, ec=PROP, lw=0.6, zorder=9, alpha=0.8))
    # 착륙장치 (숨은선)
    for xg in g["xg"]:
        ax.plot([xg, xg], [-g["track"] / 2, g["track"] / 2], color=GRD, lw=1.2, ls="--", zorder=11)
    # CG
    ax.plot(g["xCG"], 0, marker="o", ms=7, mfc="white", mec=INK, zorder=12)
    ax.plot(g["xCG"], 0, marker="+", ms=7, mec=INK, zorder=13)
    ax.text(g["xCG"] + 12, -18, "CG 30%MAC", fontsize=6.5, zorder=13)
    # 치수
    L = max(g["xB1"], g["xP"]); x0 = min(g["xN"], g["xf"] - R)
    dim(ax, (L + 150, -b / 2), (L + 150, b / 2), f"b {b:.0f}")
    dim(ax, (g["xB1"] + 20, -yb), (g["xB1"] + 20, yb), f"붐 간격 {2*yb:.0f} (ρ {g['rho']:.3f})")
    dim(ax, (0, -b / 2 - 40), (c, -b / 2 - 40), f"c {c:.0f}", fs=7)
    dim(ax, (g["xf"], yb + R + 40), (g["xr"], yb + R + 40), f"모터 간격 2d {2*g['d']:.0f}")
    dim(ax, (g["xf"] - R, -yb - R - 40), (g["xf"] + R, -yb - R - 40), f"D_L {g['DL_in']:.0f}″")
    dim(ax, (g["xN"], -b / 2 + 120), (g["xT"], -b / 2 + 120), f"동체 {g['Lf']:.0f}")
    dim(ax, (0, -b / 2 + 220), (g["xs"], -b / 2 + 220), f"수평판 LE {g['xs']:.0f}")
    ax.text(g["xs"] + g["ch"] / 2, 0, f"c_h {g['ch']:.0f}", rotation=90, fontsize=6.5, ha="center", va="center", zorder=10)
    ax.text(g["xP"] + 20, g["Rp"] + 10, f"푸셔 {g['DP_in']:.0f}″", fontsize=6.5, color=PROP, zorder=10)
    ax.text(c * 0.88, g["yA1"] - 40, "보조익", fontsize=6.5, rotation=90, ha="center", va="top", zorder=10)
    ax.text(c * 0.5, yb - 30, "중앙익 (날개 조각)", fontsize=6.5, ha="center", va="top", zorder=10)
    ax.set_xlim(x0 - 60, L + 260); ax.set_ylim(-b / 2 - 90, b / 2 + 40)
    ax.set_title("평면도 (위에서, 기수 왼쪽)", fontsize=9, loc="left")


def side_view(ax, g):
    c = g["c"]
    ax.axhline(g["zG"], color=GRD, lw=0.8)
    # 붐 (가장 뒤)
    ax.add_patch(Rectangle((g["xB0"], g["zB"] - g["rB"]), g["Lboom"], 2 * g["rB"], fc="#666", ec=INK, lw=0.5, zorder=2))
    # 핀 (사다리꼴: 뿌리 1.15·c_v, 끝 c_v, TE를 수평판 TE에 맞춤)
    te = g["xs"] + g["ch"]
    ax.add_patch(Polygon([(te - g["cfr"], g["zB"]), (te, g["zB"]), (te, g["zStab"]), (te - g["cv"], g["zStab"])],
                         fc=TAIL, ec=INK, lw=0.8, zorder=3))
    ax.add_patch(Rectangle((g["xs"], g["zStab"]), g["ch"], 0.10 * g["ch"], fc=TAIL, ec=INK, lw=0.8, zorder=4))
    # 리프트 모터·프롭
    for xm in (g["xf"], g["xr"]):
        ax.add_patch(Rectangle((xm - 20, g["zB"] + g["rB"]), 40, g["hMot"] if "hMot" in g else P["hMot"], fc="#333", ec=INK, lw=0.5, zorder=5))
        ax.plot([xm - g["R"], xm + g["R"]], [g["zProp"]] * 2, color=PROP, lw=2.0, zorder=6, solid_capstyle="round")
    # 날개 뿌리 익형
    ax.add_patch(Polygon(np.c_[AF[:, 0] * c, g["zChord"] + AF[:, 1] * c], fc=WING, ec=INK, lw=0.8, alpha=0.85, zorder=10))  # 오른쪽 날개 끝 단면(앞에 보임)
    # 동체
    x = np.linspace(g["xN"], g["xT"], 400)
    zt, zb = fus_top(g, x), fus_bottom(g, x)
    ax.add_patch(Polygon(np.r_[np.c_[x, zt], np.c_[x[::-1], zb[::-1]]], fc=FUS, ec=INK, lw=0.9, zorder=8))
    for (ha, he) in g["hatches"]:   # 해치 = 동체 조각 하나의 지붕 (R-C4)
        hx = np.linspace(ha, he, 30)
        ax.plot(hx, fus_top(g, hx) - 1.5, color=INK, lw=1.4, ls=":", zorder=9)
    for xc in g["cuts"][1:-1]:      # 동체 조각 분할선 (코 ≤ 236 / 합친 중앙 조각 / 꼬리)
        ax.plot([xc, xc], [fus_bottom(g, xc), fus_top(g, xc)], color=INK, lw=0.5, ls="--", zorder=9)
    # 노드블록 (붐을 날개 아랫면에 반쯤 묻어 잡는 블록, R-B6)
    ax.add_patch(Rectangle((0.15 * c, g["zB"] - g["rB"] - 6), 0.55 * c, g["rB"] + 6, fc="#9aa7b5", ec=INK, lw=0.5, zorder=11))
    # 푸셔
    ax.add_patch(Rectangle((g["xT"], g["zThr"] - 22), g["xP"] - g["xT"], 44, fc="#333", ec=INK, lw=0.5, zorder=8))
    ax.plot([g["xP"], g["xP"]], [g["zThr"] - g["Rp"], g["zThr"] + g["Rp"]], color=PROP, lw=2.0, zorder=9)
    ax.plot([g["xN"] - 30, max(g["xB1"], g["xP"]) + 30], [g["zThr"]] * 2, color=PROP, lw=0.4, ls="-.", zorder=1)
    # 착륙장치 (아치 2개 — 옆에서는 판 두께로 보임)
    for xg in g["xg"]:
        ax.plot([xg, xg], [fus_bottom(g, xg), g["zG"]], color=INK, lw=2.2, zorder=7)
    ax.plot(g["xCG"], 0, marker="o", ms=7, mfc="white", mec=INK, zorder=12)
    ax.plot(g["xCG"], 0, marker="+", ms=7, mec=INK, zorder=13)
    # 치수
    dim(ax, (g["xs"] - 40, g["zB"]), (g["xs"] - 40, g["zStab"]), f"핀 {g['hf']:.0f}")
    dim(ax, (g["xg"][0] - 40, g["zG"]), (g["xg"][0] - 40, -g["H"] / 2), f"{g['hG']:.0f}", fs=6.5)
    dim(ax, (g["xN"] + g["Ln"] + 30, -g["H"] / 2), (g["xN"] + g["Ln"] + 30, g["H"] / 2), f"H {g['H']:.0f}", fs=6.5)
    dim(ax, (g["xN"], g["zG"] - 35), (g["xT"], g["zG"] - 35), f"동체 {g['Lf']:.0f}")
    dim(ax, (min(g["xN"], g["xf"] - g["R"]), g["zG"] - 80), (max(g["xB1"], g["xP"]), g["zG"] - 80), f"전장 {g['L_total']:.0f}")
    dim(ax, (0, g["zG"] - 125), (g["xP"], g["zG"] - 125), f"LE→푸셔 {g['xP']:.0f}", fs=6.5)
    ax.text(g["xP"] + 12, g["zThr"] + g["Rp"] - 10, f"푸셔 {g['DP_in']:.0f}″", fontsize=6.5, color=PROP)
    ax.text(g["xN"], g["zG"] + 12, "달걀형 기수 · 같은 높이 해치(점선) · 동체 조각 분할(파선)", fontsize=6.5)
    ax.set_xlim(min(g["xN"], g["xf"] - g["R"]) - 60, max(g["xB1"], g["xP"]) + 120)
    ax.set_ylim(g["zG"] - 160, g["zStab"] + 60)
    ax.set_title("측면도 (오른쪽에서)", fontsize=9, loc="left")


def front_view(ax, g):
    b, yb, R = g["b"], g["yb"], g["R"]
    ax.axhline(g["zG"], color=GRD, lw=0.8)
    # 푸셔 디스크 (뒤, 숨은선)
    ax.add_patch(Circle((0, g["zThr"]), g["Rp"], fc="none", ec=PROP, lw=0.8, ls="--", zorder=1))
    # 핀·수평판
    for s in (1, -1):
        ax.add_patch(Rectangle((s * yb - 4, g["zB"]), 8, g["hf"], fc=TAIL, ec=INK, lw=0.6, zorder=2))
    ax.add_patch(Rectangle((-yb - 4, g["zStab"]), 2 * yb + 8, 0.10 * g["ch"], fc=TAIL, ec=INK, lw=0.7, zorder=3))
    # 날개 (상반각 0)
    ax.add_patch(Rectangle((-b / 2, g["zW"]), b, g["zWtop"] - g["zW"], fc=WING, ec=INK, lw=0.8, zorder=4))
    # 동체 단면 (둥근 사각)
    W, H = g["W"], g["H"]
    rr = 0.6 * min(W, H) / 2
    ax.add_patch(FancyBboxPatch((-W / 2 + rr, -H / 2 + rr), W - 2 * rr, H - 2 * rr,
                                boxstyle=f"round,pad={rr}", fc=FUS, ec=INK, lw=0.9, zorder=5))
    # 새들 페어링
    tt = np.linspace(0, np.pi, 40)
    ax.add_patch(Polygon(np.c_[0.4 * W * np.cos(tt), g["zWtop"] + 0.03 * g["c"] * np.sin(tt) ** 0.5],
                         fc=FUS, ec=INK, lw=0.6, zorder=5))
    # 붐·모터·프롭
    for s in (1, -1):
        ax.add_patch(Circle((s * yb, g["zB"]), g["rB"], fc="#555", ec=INK, lw=0.5, zorder=6))
        ax.add_patch(Rectangle((s * yb - 20, g["zB"] + g["rB"]), 40, P["hMot"], fc="#333", ec=INK, lw=0.5, zorder=6))
        ax.plot([s * yb - R, s * yb + R], [g["zProp"]] * 2, color=PROP, lw=2.0, zorder=7, solid_capstyle="round")
    # 착륙장치 아치
    t = g["track"] / 2; zb = -H / 2
    ax.plot([-t, -0.32 * W, 0.32 * W, t], [g["zG"], zb, zb, g["zG"]], color=INK, lw=2.0, zorder=4)
    # 치수
    dim(ax, (-yb, g["zStab"] + 45), (yb, g["zStab"] + 45), f"수평판 폭 {2*yb:.0f}")
    dim(ax, (yb + 30, g["zB"]), (yb + 30, g["zStab"]), f"핀 {g['hf']:.0f}")
    dim(ax, (-t, g["zG"] - 30), (t, g["zG"] - 30), f"기어 폭 {g['track']:.0f}", fs=6.5)
    dim(ax, (-W / 2, g["zWtop"] + 40), (W / 2, g["zWtop"] + 40), f"W {W:.0f}", fs=6.5)
    dim(ax, (yb + R + 25, g["zThr"]), (yb + R + 25, g["zProp"]), f"dz {g['dz']:.0f}", fs=6.5, rot=0)
    ax.text(-yb + 10, g["zThr"] - g["Rp"] - 22, f"푸셔 {g['DP_in']:.0f}″ (숨은선)", fontsize=6.5, color=PROP)
    ax.set_xlim(-b / 2 - 40, b / 2 + 40)
    ax.set_ylim(g["zG"] - 80, g["zStab"] + 90)
    ax.set_title("정면도 (앞에서)", fontsize=9, loc="left")


def draw(g, stem):
    plt.rcParams["font.family"] = "Malgun Gothic"
    plt.rcParams["axes.unicode_minus"] = False
    b = g["b"]
    xlen = max(g["xB1"], g["xP"]) + 220 - (min(g["xN"], g["xf"] - g["R"]) - 60)
    fig = plt.figure(figsize=(16, 13))
    gs = fig.add_gridspec(2, 2, width_ratios=[xlen, b * 0.95], height_ratios=[b + 130, 620], wspace=0.06, hspace=0.12)
    ax1 = fig.add_subplot(gs[0, 0]); ax2 = fig.add_subplot(gs[1, 0]); ax3 = fig.add_subplot(gs[1, 1])
    axt = fig.add_subplot(gs[0, 1]); axt.axis("off")
    top_view(ax1, g); side_view(ax2, g); front_view(ax3, g)
    for ax in (ax1, ax2, ax3):
        ax.set_aspect("equal"); ax.tick_params(labelsize=6); ax.grid(lw=0.2, color="#ddd")
    k = g["chk"]
    lines = [
        f"트윈붐 쿼드플레인 형상 (SHAPE.md 규칙)  b = {b:.0f}, c = {g['c']:.0f} mm",
        "",
        f"날개: 직사각 SD7062, 상반각 0, 고익, AR {g['AR']:.1f}, S {g['S_dm2']:.1f} dm²",
        f"동체: L {g['Lf']:.0f} × W {g['W']:.0f} × H {g['H']:.0f}, 기수 x {g['xN']:.0f}",
        f"붐: 간격 {2*g['yb']:.0f} (ρ {g['rho']:.3f}), 튜브 Ø{g['OD']}, 길이 {g['Lboom']:.0f}",
        f"리프트: {g['DL_in']:.0f}″ ×4 (기하 상한 {g['DL_fit']}″, 실제는 추력표), d {g['d']:.0f} ({g['d_rule']})",
        f"   모터 x {g['xf']:.0f} / {g['xr']:.0f}, 프롭면 z {g['zProp']:.0f}",
        f"푸셔: {g['DP_in']:.0f}″, 프롭면 x {g['xP']:.0f} (TE + {g['TE_push_c']:.2f}c), z {g['zThr']:.0f}",
        f"동체 끝 x_T {g['xT']:.0f} ({g['xT_rule']}), 수렴각 아래 {g['slope']['bot']:.0f}° / 위 {g['slope']['top']:.0f}°",
        f"∩ 꼬리: 폭 {g['span_h']:.0f} × c_h {g['ch']:.0f} (AR {g['ARh']:.1f}), LE x {g['xs']:.0f}",
        f"   Vh {g['Vh']:.2f}, 핀 {g['hf']:.0f} × {g['cv']:.0f}~{g['cfr']:.0f} ({g['hf_rule']}), Vv {g['Vv']:.3f}, 굽힘 R {g['Rbend']:.0f}",
        f"착륙장치: 아치 2개, 폭 {g['track']:.0f}, 높이 {g['hG']:.0f}, x {g['xg'][0]} / {g['xg'][1]}",
        f"CG 목표: x {g['xCG']:.0f} (30 % MAC)",
        "",
        "여유 (mm)",
        f"  리프트 팁↔동체 {k['tip_fus']:.0f} ({k['tip_fus_D']:.2f}D)   순항 후류↔뒤 디스크 {k['wake_cruise']:.0f}",
        f"  앞 디스크↔LE {k['fdisk_LE']:.0f}   뒤 디스크↔TE {k['rdisk_TE']:.0f}",
        f"  뒤 디스크↔푸셔면 {k['rdisk_push']:.0f}   뒤 디스크↔핀 {k['rdisk_fin']:.0f}",
        f"  후류(α-ε 6°)↔수평판 {k['push_stab_alpha']:.0f}   푸셔 팁↔지면 {k['push_ground']:.0f}",
        "",
        "출력 조각 (≤ 240, 대각 배치 허용)",
        "  동체 {fuselage}(합친 중앙 조각 {merged} 포함) · 해치 {hatch} · 중앙익 {centre_wing} · 바깥 날개 {outer_wing_each}×2".format(**g["pieces"]),
        "  수평판 {stab} · 핀+굽힘+포드 {fin_each}×2".format(**g["pieces"]),
        f"  뿌리 필렛 {g['fillet_mid']:.0f}/{g['fillet_end']:.0f} (0.13c/0.05c), LE 페어링 {g['fil_le']:.0f}, TE {g['fil_te']:.0f}",
        f"  동체 단면 {g['W']:.0f} × {g['sec_h']:.0f}, 날개 대각 {g['diag']:.0f} (≤ 244)",
        "점검 실패: " + (", ".join(c_[0] for c_ in g["checks"] if not c_[3]) or "없음"),
        "",
        f"좌표: x 날개 뿌리 LE=0 뒤로+, z 동체 중심선=0.  {datetime.date.today()}",
    ]
    axt.text(0.0, 1.0, "\n".join(lines), va="top", ha="left", fontsize=8.5, family="Malgun Gothic", transform=axt.transAxes)
    IMG.mkdir(parents=True, exist_ok=True)
    for ext in ("svg", "png"):
        fig.savefig(IMG / f"{stem}.{ext}", dpi=150 if ext == "png" else None, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 표 출력 (SHAPE.md 3장)
def size_table(spans, c):
    rows = [design(b, c) for b in spans]
    keys = [
        ("리프트 프롭 기하 상한", lambda g: f"{g['DL_fit']}″" if g["DL_fit"] else "없음(13″ 강제)"),
        ("붐 간격 2yb (ρ)", lambda g: f"{2*g['yb']:.0f} ({g['rho']:.3f})"),
        ("동체 L × W × H", lambda g: f"{g['Lf']:.0f}×{g['W']:.0f}×{g['H']:.0f}"),
        ("기수 x / 동체 끝 x (정한 규칙)", lambda g: f"{g['xN']:.0f} / {g['xT']:.0f} ({g['xT_rule']})"),
        ("모터 팔 d (정한 규칙)", lambda g: f"{g['d']:.0f} ({g['d_rule']})"),
        ("앞 / 뒤 모터 x", lambda g: f"{g['xf']:.0f} / {g['xr']:.0f}"),
        ("푸셔 프롭면 x (TE 뒤)", lambda g: f"{g['xP']:.0f} ({g['TE_push_c']:.2f}c)"),
        ("붐 튜브 · 길이", lambda g: f"Ø{g['OD']} · {g['Lboom']:.0f}"),
        ("수평판 LE x · 폭 × 시위", lambda g: f"{g['xs']:.0f} · {g['span_h']:.0f}×{g['ch']:.0f}"),
        ("수평판 AR · Vh", lambda g: f"{g['ARh']:.1f} · {g['Vh']:.2f}"),
        ("핀 높이 × 시위(끝~뿌리) · Vv", lambda g: f"{g['hf']:.0f}×{g['cv']:.0f}~{g['cfr']:.0f} · {g['Vv']:.3f}"),
        ("날개 AR · S dm²", lambda g: f"{g['AR']:.1f} · {g['S_dm2']:.1f}"),
        ("착륙장치 폭 × 높이", lambda g: f"{g['track']:.0f}×{g['hG']:.0f}"),
        ("전장 · 전고", lambda g: f"{g['L_total']:.0f} · {g['H_total']:.0f}"),
        ("여유: 팁↔동체 / 순항 후류 / 후류↔수평판", lambda g: f"{g['chk']['tip_fus']:.0f} / {g['chk']['wake_cruise']:.0f} / {g['chk']['push_stab_alpha']:.0f}"),
        ("수렴각 아래 / 옆 / 위", lambda g: f"{g['slope']['bot']:.0f}° / {g['slope']['side']:.0f}° / {g['slope']['top']:.0f}°"),
        ("동체 조각 단면 W × 높이", lambda g: f"{g['W']:.0f}×{g['sec_h']:.0f}"),
        ("조각: 동체(합친 포함)/해치/중앙익/바깥날개/수평판/핀", lambda g: "{fuselage}/{hatch}/{centre_wing}/{outer_wing_each}×2/{stab}/{fin_each}×2".format(**g["pieces"])),
        ("점검 실패", lambda g: ", ".join(c_[0].split(" (")[0] for c_ in g["checks"] if not c_[3]) or "없음"),
    ]
    out = ["| 항목 | " + " | ".join(f"b={g['b']}" for g in rows) + " |",
           "|---|" + "---|" * len(rows)]
    for name, f in keys:
        out.append(f"| {name} | " + " | ".join(f(g) for g in rows) + " |")
    return "\n".join(out), rows


def chord_table(b, chords):
    rows = [design(b, c) for c in chords]
    keys = [("CG x = 0.30c", "xCG"), ("동체 끝 x_T", "xT"), ("푸셔면 x", "xP"), ("기수 x", "xN"),
            ("동체 길이", "Lf"), ("모터 팔 d", "d"), ("수평판 LE x", "xs"), ("수평판 시위 c_h", "ch"),
            ("Vh", "Vh"), ("핀 높이", "hf"), ("핀 끝 시위 c_v", "cv"), ("Vv", "Vv"),
            ("뿌리 필렛 가운데 0.13c", "fillet_mid"), ("날개 AR", "AR"), ("날개 조각 대각 발자국", "diag")]
    out = ["| 항목 | " + " | ".join(f"c={c:.0f}" for c in chords) + " |", "|---|" + "---|" * len(chords)]
    for name, k in keys:
        out.append(f"| {name} | " + " | ".join(
            (f"{g[k]:.2f}" if k == "Vh" else f"{g[k]:.3f}" if k == "Vv" else f"{g[k]:.1f}" if k == "AR" else f"{g[k]:.0f}") for g in rows) + " |")
    return "\n".join(out)


def main():
    extra = [float(a) for a in sys.argv[1:]]
    spans = [1800, 2000, 2050, 2200, 2400]
    t, rows = size_table(spans, 235)
    print("## 크기별 예시 (c = 235, 푸셔 12″)\n" + t)
    t2, rows2 = size_table([2050, 2400], 240)
    print("\n## c = 240\n" + t2)
    print("\n## 시위별 (b = 2050)\n" + chord_table(2050, [230, 235, 240]))
    figs = [(2050, 235), (2400, 240)]
    if extra:
        figs.append((extra[0], extra[1] if len(extra) > 1 else 240))
    dump = {"made": datetime.datetime.now().isoformat(timespec="seconds"), "params": P, "cases": {}}
    for b, c in figs:
        g = design(b, c)
        stem = f"shape_b{int(b)}_c{int(c)}"
        draw(g, stem)
        dump["cases"][stem] = {k: v for k, v in g.items()}
        print(f"그림: {IMG / stem}.svg/.png")
    for g in rows + rows2:
        dump["cases"].setdefault(f"table_b{g['b']}_c{int(g['c'])}", g)
    (IMG / "shape_values.json").write_text(json.dumps(dump, ensure_ascii=False, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
