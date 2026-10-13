"""iface_ctrl.py — 조종면 공통 인터페이스 (rev3 → rev3.1): 힌지 틈, 혼, 푸시로드 통로, 서보 자리 크기, 보조익 카본 힌지봉

rev3.1 (사용자 결정 2026-10-05, DECISIONS · CHANGE_REQUESTS "rev3.1 요청"):
  * 혼은 **겉으로 노출** (돌출 약 5 mm 허용 — REQUIREMENTS "돌출 없음 / 혼 홈 안 ≤ 2~3" 의 예외, 사용자 결정). 숨은 혼 홈 HORN_RECESS 는 폐기(호환용 이름만 남김).
    → HORN, horn_sites(g): 조종면별 혼 위치·면·두께 점검·링크 구멍 높이.
  * 보조익 힌지 = 카본 봉 Ø3 [확인 필요] 이 고정면 너클과 보조익 앞전을 꿰는 방식 → AILERON_HINGE, aileron_knuckles(g).

소유: 통합 담당. 날개 담당(보조익) · 꼬리 담당(승강타·방향타) · 소품 담당(혼) 이 같은 값을 읽는다.
근거: REQUIREMENTS rev3 "조종면 혼·푸시로드는 홈 안에 숨김(돌출 ≤ 2~3 mm)", DECISIONS 2026-10-05 (혼 B안: 홈 안, PLA 출력, 나사 고정, 조정 가능),
      목업 TQ_HGAP 1.2 / TQ_EGAP 2.0, computeDesign parts.tqAil/tqEle/tqRud (서보 토크 추정).
"""
from __future__ import annotations

import math

# ---- 힌지·틈 (mockup TQ_HGAP / TQ_EGAP)
HINGE_GAP = 1.2          # 고정면 ↔ 조종면 힌지 틈
END_GAP = 2.0            # 조종면 끝 ↔ 이웃 (분할 이음·핀) 틈
HINGE_BEVEL_DEG = 45.0   # 조종면 앞쪽 경사 (아래로 꺾임 여유)
HINGE_ROD_D = {"aileron": 3.0, "elevator": 3.0, "rudder": 2.0}   # 카본 힌지/토크봉 (computeDesign 토크봉 Ø3, b > 2000). 보조익 Ø3 = rev3.1 기본 [확인 필요]

# ---- (rev3, 폐기) 숨은 혼 홈 — rev3.1 에서 쓰지 않음. 옛 모듈 import 호환용으로 이름만 남김
HORN_RECESS = {"L": 26.0, "W": 9.0, "D": 6.0}   # rev3 조종면 아랫면 홈 (폐기)
HORN_PROTRUDE_MAX = 5.0  # rev3.1: 혼이 겉면 밖으로 나오는 최대 (사용자 결정 "약 5 mm 노출", rev3 의 2.5 대체)
HORN_SCREW = 8           # 혼 고정 M3×8. rev3 날개 실제 방식: 조종면 윗면에서 넣어 혼 윗면 인서트(막힌 구멍 6.7)에 물림 (머리 밑 바닥 1.57, 물림 6.43, 머리 돌출 0). 꼬리·소품 혼 방식은 [확인 필요: 혼 재설계]
HORN_HOLES = (6.0, 9.0, 12.0)   # 혼 링크 구멍 높이 (힌지선 아래, 조정용 3개). rev3 날개 두께에서는 6 만 돌출 한도 안 — 9·12 는 서보(B11) 확정 뒤 다시 정함
PUSHROD_CHANNEL = {"W": 5.0, "D": 4.5}          # 고정면 아랫면 푸시로드 홈 (서보 자리 → 혼 홈). 출력 천장 오버행 ≤ 4: +y 벽 45° 모따기 (날개 1.5, 혼 홈 2.5) 권장
PUSHROD_D = 2.0          # 강선/카본 푸시로드 Ø2 (Z 벤드 또는 볼링크) [확인 필요: 링크 부품]
HORN_MIN_THICK = 8.0     # 혼 자리 조종면 두께 ≥ 인서트 6.7 + 바닥 1.3 (주의: HORN_RECESS D 를 빼지 않은 값 — 혼 재설계 때 다시 정함)

# ---- 서보 (모델 미정 → 크기는 [확인 필요]. CAD 는 아래 외곽 + 여유로 자리만 만들고, 모델이 정해지면 값만 바꾼다)
#   토크 요구 = 2 × computeDesign 추정 (안전계수 2): 보조익 약 4.3 kg·cm, 승강타 약 1.5, 방향타 약 1.1 (b 2050, Vmax 41 m/s, 추정)
SERVO_CLASS = {
    "aileron": {"cls": "슬림 날개 서보 25 g급 (≥ 5 kg·cm)", "L": 30.0, "W": 12.5, "H": 30.0, "ear": 40.0, "confirmed": False},
    "elevator": {"cls": "9~13 g 슬림 (≥ 1.5 kg·cm)", "L": 23.5, "W": 10.0, "H": 24.0, "ear": 32.5, "confirmed": False},
    "rudder": {"cls": "9~13 g 슬림 (≥ 1.5 kg·cm)", "L": 23.5, "W": 10.0, "H": 24.0, "ear": 32.5, "confirmed": False},
}
SERVO_CLEAR = 0.4        # 서보 자리 둘레 틈
SERVO_COVER_SCREWS = 2   # 서보 덮개 M3×8 (아랫면에서 곧게, 플러시 카운터보어)


# ---- rev3.1 노출 혼 (소품 담당 parts_small 이 혼을, 조종면 담당(날개·꼬리)이 혼 자리 주머니·나사 구멍을 만든다)
#   혼 = PLA 블록 (블록 프로필, 작아서 modifier 100 % = 사실상 꽉 참). 조종면 혼 쪽 면에 주머니 깊이 HORN["pocket"] 로 박히고
#   겉면 밖으로 HORN["protrude"] (5.0) 나온다 → 혼 높이 = pocket + protrude = 8.0 = 인서트 6.7 + 지붕 1.3 (C4).
#   고정: M3×8 1개, **반대쪽 겉면**에서 곧게 (카운터보어 Ø6 × 3.2 플러시) → 조종면 바닥 HORN["floor"] 1.6 통과 → 혼 속 인서트 (막힌 6.7).
#         물림 = 8 − 1.6 = 6.4 (≤ 6.7). 조종면 두께(나사 축) ≥ pocket + 3.2 + floor = 7.8 필요 → horn_sites 가 점검 (thick_ok).
#   돌림 멈춤 = 혼 바닥 사각(주머니에 꼭 맞음, 틈 0.15). 링크 구멍 Ø1.6 (Ø2 Z-벤드/클레비스 핀 [확인 필요]) 2개, 겉면 위 HORN["hole_h"].
HORN = {"L": 22.0, "W": 8.0, "pocket": 3.0, "protrude": HORN_PROTRUDE_MAX, "floor": 1.6, "clr": 0.15,
        "screw": 8, "insert_depth": 6.7, "hole_d": 1.6, "hole_h": 2.6, "hole_x": (6.0, 11.0),   # 구멍: 겉면 위 2.6, 혼 앞끝에서 뒤로 6 / 11
        "x_from_hinge": 4.0,   # 혼 앞끝 = 힌지선(+틈/2) 뒤 4 mm (조종면 가장 두꺼운 곳). 혼 L 은 힌지선에 수직(시위 방향)
        "screw_x": 5.0,        # 나사 축 = 혼 앞끝에서 뒤로 5 (두꺼운 쪽). 링크 구멍은 그 뒤 (hole_x)
        "pocket_min": 2.0}     # 얇은 조종면: 주머니를 2.0 까지 얕게 → 돌출 = 8.0 − 주머니 (≤ 6.0, 5 넘으면 보고)
THICK_NEED = HORN["pocket"] + 3.2 + HORN["floor"]   # 7.8 (주머니 3.0 기준)
# rev3.1 통합 (꼬리 리뷰 D2/D4): 꼬리 힌지봉 축은 힌지선 뒤 ROD_OFF 3.0 (parts_tail) 이라 x_from_hinge 4 에서는 혼 주머니가 봉 구멍을 뚫음
# (승강타 벽 0.03 / 방향타 0.86, 꼬리 horn_checks 2026-10-05 23:2x) → 조종면별 x_from_hinge. 벽 ≥ 0.9 에 필요한 이동 1.65 / 1.15 + 여유 0.35.
# 승강타는 뒤로 갈수록 얇아져 돌출이 늘어날 수 있음 → R3 (사용자) 판정 범위. 보조익은 봉이 힌지선 위라 그대로 4.
X_FROM_HINGE = {"aileron": HORN["x_from_hinge"], "elevator": 6.0, "rudder": 5.5}


def _pocket(t: float) -> tuple[float, float, bool]:
    """두께 t 에서 주머니·돌출: 주머니 = min(3.0, t − 3.2 − floor) (≥ pocket_min 이어야 가능), 돌출 = 8.0 − 주머니"""
    pk = min(HORN["pocket"], t - 3.2 - HORN["floor"])
    ok = pk >= HORN["pocket_min"] - 1e-9
    pk = max(pk, HORN["pocket_min"])
    return round(pk, 2), round(HORN["pocket"] + HORN["protrude"] - pk, 2), ok


def _naca_t(xc: float, tc: float = 0.12) -> float:
    """NACA 00xx 단위시위 두께 (전체)"""
    x = max(0.0, min(1.0, xc))
    return 2 * 5 * tc * (0.2969 * math.sqrt(x) - 0.1260 * x - 0.3516 * x * x + 0.2843 * x ** 3 - 0.1015 * x ** 4)


def horn_sites(g) -> list[dict]:
    """노출 혼 자리 (오른쪽 + 왼쪽). 항목: id, surface, side(혼 쪽 면), centre(혼 바닥 가운데, 겉면 위 점), out_dir(겉면 밖),
    screw_dir(나사 머리 → 혼), thick_at_screw(나사 축 조종면 두께) / thick_ok(≥ 7.8), hole_above_hinge(링크 구멍 ↔ 힌지축 거리 = 혼 팔).
    보조익: 아랫면, y = aileron(g)['horn_y']. 승강타: 아랫면, y = iface_tail.servo_sites elevator horn_y.
    방향타: 안쪽 면(핀 사이 쪽), z = servo_sites rudder horn_z. 왼쪽은 y 부호 반대.
    rev3.8 (CR-T1, 계획서 A-3b): 승강타 혼 2개 horn_ele_R / horn_ele_L (y = servo_sites elevator_R/L horn_y, ±154).
      (2단계 호환 별칭 'horn_ele' 는 4단계 통합 빌드에서 지움 — 소품 3f · 꼬리 3a 가 horn_ele_R/L 로 바꿈.) 방향타 혼은 기운 핀 (cant) 안쪽 면, 두께는 그 높이의 핀 시위 (TE 후퇴 반영)."""
    import iface_tail as T
    out = []
    a = aileron(g)
    xh = a["hinge_x"] + HINGE_GAP / 2
    xc = xh + HORN["x_from_hinge"] + HORN["L"] / 2
    xsc = xh + HORN["x_from_hinge"] + HORN["screw_x"]
    up, lo = g.wing_surf(a["horn_y"])
    zh = (up(a["hinge_x"]) + lo(a["hinge_x"])) / 2
    t_ax = up(xsc) - lo(xsc)
    holes_a = [round(zh - lo(xh + HORN["x_from_hinge"] + d) + HORN["hole_h"], 2) for d in HORN["hole_x"]]
    for sd, sgn in (("R", 1), ("L", -1)):
        out.append({"id": f"horn_ail_{sd}", "surface": "aileron", "side": "lower", "centre": (xc, sgn * a["horn_y"], lo(xc)),
                    "out_dir": (0, 0, -1), "screw_dir": (0, 0, -1), "screw_head": "upper", "thick_at_screw": round(t_ax, 2),
                    "thick_ok": t_ax >= THICK_NEED, "hinge_z": round(zh, 2), "hole_above_hinge": holes_a})
    d = T.dims(g)
    sv = T.servo_sites(g)
    ch, xs0 = d["ch"], d["xs"]
    xe = d["elev_hinge_x"] + HINGE_GAP / 2 + X_FROM_HINGE["elevator"] + HORN["L"] / 2
    te = _naca_t((xe - HORN["L"] / 2 + HORN["screw_x"] - xs0) / ch) * ch
    th = _naca_t((d["elev_hinge_x"] - xs0) / ch) * ch

    def ele(hid, key):
        return {"id": hid, "surface": "elevator", "side": "lower", "centre": (xe, sv[key]["horn_y"], d["z_chord"] - te / 2),
                "out_dir": (0, 0, -1), "screw_dir": (0, 0, -1), "screw_head": "upper", "thick_at_screw": round(te, 2),
                "thick_ok": te >= THICK_NEED, "hinge_z": d["z_chord"], "hole_above_hinge": [round(th / 2 + HORN["hole_h"], 2)] * 2,
                "fallback": "두께 < 7.8: 혼을 힌지 쪽으로 (x_from_hinge 2) 또는 주머니 2.0 + 돌출 6.0 (사용자 예외 '약 5' — 꼬리 담당이 보고서에)"}
    if T.is_gv293(g):   # rev3.8: 반쪽마다 혼 1 (옛 이름 별칭 horn_ele 은 4단계에서 지움)
        out.append(ele("horn_ele_R", "elevator_R"))
        out.append(ele("horn_ele_L", "elevator_L"))
    else:
        out.append(ele("horn_ele", "elevator"))
    zr = sv["rudder"]["horn_z"]
    if T.is_gv293(g):   # rev3.8: 기운 핀 — 그 높이의 LE·TE (TE 후퇴), 방향타 힌지 = TE 와 평행 (시위 rudC 일정)
        x0f, xtf = T.fin_le_x(g, zr), T.fin_te_x(g, zr)
        cf = xtf - x0f
        xh = xtf - float(g.tail.rudC)
        ca, sa = math.cos(math.radians(d["cant"])), math.sin(math.radians(d["cant"]))
    else:
        frac = max(0.0, min(1.0, (zr - d["z_root"]) / max(1.0, d["z_bend0"] - d["z_root"])))
        cf = d["cfr"] + (d["c_tip"] - d["cfr"]) * frac
        x0f = d["te"] - cf
        xh = d["rud_hinge_x"]
        ca, sa = 1.0, 0.0
    xr = xh + HINGE_GAP / 2 + X_FROM_HINGE["rudder"] + HORN["L"] / 2
    tr = _naca_t((xr - HORN["L"] / 2 + HORN["screw_x"] - x0f) / cf) * cf
    thr = _naca_t((xh - x0f) / cf) * cf
    for sd, sgn in (("R", 1), ("L", -1)):
        yc = sgn * (T.fin_y(g, zr) if T.is_gv293(g) else float(g.wing.yb))
        n_in = (0.0, -sgn * ca, -sa)            # 안쪽 면 바깥 방향 (기운 핀 면의 법선, 핀 사이 쪽)
        out.append({"id": f"horn_rud_{sd}", "surface": "rudder", "side": "inboard",
                    "centre": (xr, yc + n_in[1] * tr / 2, zr + n_in[2] * tr / 2),
                    "out_dir": n_in, "screw_dir": n_in, "screw_head": "outboard", "thick_at_screw": round(tr, 2),
                    "thick_ok": tr >= THICK_NEED, "hinge_y": yc, "hinge_x": round(xh, 2), "hole_above_hinge": [round(thr / 2 + HORN["hole_h"], 2)] * 2})
    for r in out:
        pk, pr, ok = _pocket(r["thick_at_screw"])
        r["pocket"], r["protrude"], r["thick_ok"] = pk, pr, ok
        r["protrude_over_5"] = pr > HORN_PROTRUDE_MAX + 1e-9
        r["screw_x_global"] = round(r["centre"][0] - HORN["L"] / 2 + HORN["screw_x"], 2)
        r["screw_len"] = HORN["screw"]
        r["x_from_hinge"] = X_FROM_HINGE[r["surface"]]
        r["centre"] = tuple(round(float(v), 2) for v in r["centre"])
        for kk in ("out_dir", "screw_dir"):
            r[kk] = tuple(round(float(v), 4) for v in r[kk])
    return out


# ---- rev3.1 보조익 카본 힌지봉 (사용자 결정: 힌지 축에 카본 봉)
#   봉 Ø3 [확인 필요] 이 보조익 앞전 속을 길게 지나고(보조익이 봉 둘레로 돎), 고정면 너클(뒤로 나온 탭)이 일정 간격으로 봉을 잡는다.
#   보조익은 너클 자리만 노치(너클 폭 + 2 × 0.5). 봉은 O1 뿌리면(노드 구간 N 조각을 붙이기 전)에서 밀어 넣고, 바깥 끝은 고정면 막힌 구멍 (rev3 parts_wing 과 같음).
#   구멍 = 봉 + 0.2 (Ø3.2; 날개 조각은 세워 출력이라 축이 Z → 티어드롭 불필요), 너클·보조익 앞전 봉 둘레 modifier 100 %.
AILERON_HINGE = {"rod_d": HINGE_ROD_D["aileron"], "bore_d": HINGE_ROD_D["aileron"] + 0.2, "knuckle_w": 6.0, "notch_clr": 0.5,
                 "pitch_max": 65.0, "boss_r": 3.0, "modifier_r": 3.5,
                 "rod_entry": "O1 root face (y 443.5), before the node-zone piece N is fitted", "rod_blind_end": "fixed wing, y2 + 8",
                 "confirmed_d": False}


def aileron_knuckles(g) -> list[float]:
    """오른쪽 고정면 너클 가운데 y 목록. 보조익 조각마다 양 끝(끝 틈 안쪽) + 그 사이 간격 ≤ pitch_max. 왼쪽 = 부호 반대.
    이웃 조각 끝 너클이 가까우면(분할선 양쪽) 하나로 합침 = 분할선 위 너클 (rev3 KNUCKLE 자리와 같음)."""
    import iface_split as SP
    e = SP.aileron_y(g)
    w = AILERON_HINGE["knuckle_w"]
    ys = []
    for a, b in zip(e, e[1:]):
        lo_, hi_ = a + END_GAP + w / 2, b - END_GAP - w / 2
        n = max(1, math.ceil((hi_ - lo_) / AILERON_HINGE["pitch_max"]))
        ys += [round(lo_ + (hi_ - lo_) * k / n, 1) for k in range(n + 1)]
    out, anchor = [], []
    for y in sorted(ys):
        if out and y - out[-1] < w + 2 * END_GAP + 1:
            out[-1] = round((out[-1] + y) / 2, 1)
            anchor[-1] = True                      # 합친 너클 = 분할선 위 (고정)
        else:
            out.append(y)
            anchor.append(False)
    # rev3.1 통합 (날개 리뷰 D6): 합치면 이웃 간격이 pitch_max 를 넘음 (65.4 / 66.3) → 고정 너클(양 끝 + 분할선 위) 사이를 다시 고르게 나눔
    anc = [y for y, a_ in zip(out, anchor) if a_] + [out[0], out[-1]]
    anc = sorted(set(anc))
    res = []
    for a, b in zip(anc, anc[1:]):
        n = max(1, math.ceil((b - a) / AILERON_HINGE["pitch_max"] - 1e-9))
        res += [round(a + (b - a) * k / n, 1) for k in range(n)]
    res.append(anc[-1])
    return res


def servo_need(g) -> dict:
    """조종면별 필요 토크 kg·cm (= 2 × computeDesign 추정)"""
    p = g.parts
    return {"aileron": 2 * float(p.tqAil), "elevator": 2 * float(p.tqEle), "rudder": 2 * float(p.tqRud)}


def aileron(g) -> dict:
    """보조익 힌지·서보 자리 (오른쪽). 힌지선 = 75 % 시위, 서보 중심 y = ail.ym, x = 앞전 + 0.45c (computeDesign)"""
    W = g.wing
    c = float(W.cr)
    return {"y1": float(W.ail.y1), "y2": float(W.ail.y2), "hinge_x": float(W.xLE) + 0.75 * c, "chord": 0.25 * c,
            "servo_y": float(W.ail.ym), "servo_x": float(W.xLE) + 0.45 * c, "horn_y": float(W.ail.ym) + 20.0}


if __name__ == "__main__":
    import json
    import geom
    g = geom.load()
    print(json.dumps({"need_kgcm": servo_need(g), "aileron": aileron(g), "servo": SERVO_CLASS, "horn": HORN, "horn_sites": horn_sites(g),
                      "aileron_hinge": AILERON_HINGE, "aileron_knuckles_R": aileron_knuckles(g)}, indent=1, ensure_ascii=False, default=float))
