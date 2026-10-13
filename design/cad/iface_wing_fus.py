"""iface_wing_fus.py — 중앙날개 C(L/R) ↔ 합친 중앙 조각(동체 중앙 구간 + 날개 뿌리 = 센터바디) 인터페이스

rev3 (2026-10-05, 통합 담당): REQUIREMENTS rev3 "동체 중앙 구간 + 날개 뿌리 = 한 출력물(합친 중앙 조각)" 그대로.
  * 혀 x 는 iface_wing_node.tongue_x(g) (geom 에서 계산, 옛 고정값 562/604 폐기).
  * 뿌리 필렛·LE/TE 페어링 치수는 iface_fillet.py. 필렛 평면 끝(FIL_Y1) < STUB_FACE_Y 라 필렛 면이 분할선에서 끊기지 않는다.
  * LE 앞 / TE 뒤 페어링은 앞·뒤 동체 조각(코 마지막 조각, 꼬리 조각)에 붙는다 — 합친 조각 x 는 앞전 − 0.5 .. 뒷전 + 1.2.
  * 합친 조각 출력: 시위 방향(x) = Z (높이 ≈ 236.7 ≤ 240), 베드 평면 = y 폭 2 × (STUB_FACE_Y + LT) ≈ 235.4 × z 높이.

소유: 동체 모듈 (parts_fus_shell.py 가 스텁·혀를 만듦). parts_wing.py 가 import 해서 C1/C3 뿌리를 만듦.
겹침 이음 형상은 iface_wing_node.py 의 공용 lap 이음 (혀 · 패드 · 혀 자리 · 나사 구멍) 을 그대로 씀.

항목 F (Mugin 식 일체 날개 뿌리)
  * 동체 가운데 조각과 중앙날개 뿌리 스텁이 한 파트 = 센터바디 `fus_shell_centre` (x XC0..XC1, y ±STUB_FACE_Y).
    날개 단면 (cadlib.wing_station: SD7062, 시위 235, 붙임각 computeDesign, 상반각 0) 그대로 y ±STUB_FACE_Y 까지,
    동체 포드와 오목 필렛으로 이어짐 (틈 · 새들 선 없음). 새들판 · 날개 볼트 4개 없음.
  * 동체 분할 x (fus_cuts): 코 0–160 / 160–320 / 320–XC0 / 센터바디 XC0–XC1 / 꼬리 XC1–L
    XC0 = 앞전 − 0.5, XC1 = 뒷전 + 1.2 (센터바디 x 길이 ≈ 236.5, y 폭 2 × (STUB_FACE_Y + LT) ≈ 235)
  * 스텁 끝면 y = ±STUB_FACE_Y (끝 리브, 스파 Ø16.2 · 뒤봉 Ø4.2 · 배선 Ø10 구멍). 혀 2개 (x TONGUE_X) 가
    끝면에서 바깥으로 LT 만큼 나옴 = 센터바디 = 'A 파트' (혀 + 인서트, iface_wing_node.tongue(anchor=True)).
  * C3 (오른쪽) / C1 (왼쪽) = 'B 파트': 뿌리 y = ±YS (틈 GAP 0.3), 아랫면 안쪽 패드 + 카운터보어, 혀 자리.
  * 나사: C3/C1 아랫면 바깥에서 아랫면 안쪽 법선(거의 +z) 으로 곧게 M3×8, 머리 카운터보어 Ø6 × 3.2 (플러시).
  * 정렬: 혀 겹침 + 카본 메인 스파 Ø16 · 뒤봉 Ø4 가 센터바디를 끊김 없이 지나감 (센터바디 속 슬리브).

parts_wing.py 가 쓰는 것 (오른쪽 s=+1 로 부르고 왼쪽은 거울):
  YS, wing_pads(g, s), wing_cuts(g, s), wing_screw_hw(g, s, hw), stub_tongues(g, s), summary(g)["sites"]
동체가 쓰는 것: STUB_FACE_Y, centre_x, fus_cuts, stub_tongues, stub_insert_cuts, stub_insert_hw, spar
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cadlib as cl  # noqa: E402
import iface_wing_node as L  # noqa: E402

# ------------------------------------------------------------------ 동체 분할 · 센터바디
NOSE_CUTS = (160.0, 320.0)        # 예전 고정값 (코 연장 0 일 때). 지금은 nose_cuts(g) 가 XC0 을 같은 길이로 나눔
NOSE_SEG_MAX = 236.0              # 코 쪽 조각 최대 x 길이 (베드 240 − 여유)
CENTRE_PAD = (0.5, 1.2)           # 센터바디 앞끝 = 날개 앞전 − 0.5 (= 등 페어링 ↔ 날개 구간 경계), 뒤끝 = 뒷전 + 1.2
BED_LIMIT = 240.0

# ------------------------------------------------------------------ 스텁 · 이음
STUB_FACE_Y = 104.2               # 센터바디 스텁 끝면 (혀 뿌리면). 필렛 끝 iface_fillet.FIL_Y1 (103) 보다 바깥
GAP = 0.3                         # 칼선
YS = STUB_FACE_Y + GAP            # 104.5 = 중앙날개 C3 안쪽 끝 (C1 = −YS)
TONGUE_X = L.TONGUE_X             # geom 에서 계산 (iface_wing_node.tongue_x) — 스파 슬리브와 뒤봉 사이, 배선 통로 피함
SCREW_LEN = L.SCREW_LEN           # 8
END_RIB = 1.6                     # 스텁 끝 리브 두께


def centre_x(g):
    """센터바디 x 범위 (앞, 뒤)"""
    pts = g.wing_section_xz(0.0)
    x0 = min(p[0] for p in pts) - CENTRE_PAD[0]
    x1 = max(p[0] for p in pts) + CENTRE_PAD[1]
    assert x1 - x0 <= BED_LIMIT - 1.0, f"센터바디 길이 {x1 - x0:.1f} > {BED_LIMIT - 1}"
    return x0, x1


def nose_cuts(g):
    """센터바디 앞 (0..XC0) 을 NOSE_SEG_MAX 이하 같은 길이로 나눈 분할 x (computeDesign 코 연장 noseExt 를 따라감)"""
    import math
    x0, _ = centre_x(g)
    n = max(1, math.ceil(x0 / NOSE_SEG_MAX))
    return [round(x0 * k / n, 1) for k in range(1, n)]


def fus_cuts(g):
    """동체 분할 x 목록 (geom print.cuts 'F' 대신)"""
    x0, x1 = centre_x(g)
    assert g.fus.L - x1 <= BED_LIMIT - 1.0, f"꼬리 조각 {g.fus.L - x1:.1f} > {BED_LIMIT - 1}"
    return [*nose_cuts(g), x0, x1]


def _root(s):
    return s * STUB_FACE_Y


# ------------------------------------------------------------------ 센터바디 (A) 쪽
def stub_tongues(g, s) -> list:
    """s 쪽 혀 2개 (닻 포함 → 날개 외형과 교차해서 쓸 것)"""
    return [L.tongue(g, x, _root(s), s, anchor=True) for x in TONGUE_X]


def stub_insert_cuts(g, s) -> list:
    return [L.insert_cut(g, x, _root(s), s) for x in TONGUE_X]


def _jid(s, i):
    return f"stub-C{'3' if s > 0 else '1'}@{'R' if s > 0 else 'L'}-{i + 1}"


def stub_insert_hw(g, s, hw: cl.HwLog):
    for i, x in enumerate(TONGUE_X):
        L.insert_rec(g, x, _root(s), s, hw, _jid(s, i))


# ------------------------------------------------------------------ 중앙날개 (B) 쪽
def wing_pads(g, s) -> list:
    return [L.pad(g, x, _root(s), s, gap=GAP) for x in TONGUE_X]


def wing_cuts(g, s) -> list:
    out = []
    for x in TONGUE_X:
        out += [L.envelope(g, x, _root(s), s, gap=GAP), L.screw_cut(g, x, _root(s), s)]
    return out


def wing_screw_hw(g, s, hw: cl.HwLog):
    for i, x in enumerate(TONGUE_X):
        L.screw_rec(g, x, _root(s), s, hw, _jid(s, i), f"centre wing C{'3' if s > 0 else '1'} -> centre body stub")


# ------------------------------------------------------------------ 스파
def spar(g):
    """{'spar': (x, z, D), 'rod': (x, z, D)} — 센터바디를 끊김 없이 지남 (중앙날개 상반각 0, 비틀림 0)"""
    W, S = g.wing, g.spar
    up, lo = g.wing_surf(W.yb)
    return {"spar": (float(W.xTube), float(W.zTube0), float(S.centre.D)),
            "rod": (float(W.xRear), (up(W.xRear) + lo(W.xRear)) / 2, float(S.rearRod))}


def summary(g) -> dict:
    rows = []
    for s in (1, -1):
        for i, x in enumerate(TONGUE_X):
            o, d = L.screw_axis(g, x, _root(s), s)
            ins = o + d * L.P
            rows.append({"id": _jid(s, i), "screw_pos": [round(v, 3) for v in o], "axis": [round(v, 4) for v in d],
                         "insert_pos": [round(v, 3) for v in ins], "screw": f"M3x{SCREW_LEN}", "head_surface": "lower"})
    x0, x1 = centre_x(g)
    return {"stub_face_y": STUB_FACE_Y, "wing_root_y": YS, "gap": GAP, "tongue_x": TONGUE_X, "centre_x": [x0, x1],
            "fus_cuts": fus_cuts(g), "tongue": {"P": L.P, "TT": L.TT, "TW": L.TW, "LT": L.LT, "VI": L.VI},
            "spar": spar(g), "sites": rows}


if __name__ == "__main__":
    import json
    import geom
    print(json.dumps(summary(geom.load()), indent=1, ensure_ascii=False, default=str))
