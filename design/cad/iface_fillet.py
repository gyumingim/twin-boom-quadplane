"""iface_fillet.py — 날개 뿌리 필렛 · LE/TE 페어링 · 새들 규칙 (rev3, 합친 중앙 조각 ↔ 앞·뒤 동체 조각)

소유: 통합 담당. 동체 담당(parts_fus_shell.py)이 이 값으로 필렛을 만들고, 날개 담당은 읽기만 한다(중앙날개 C 는 필렛 없음).
근거: REQUIREMENTS rev3 "날개뿌리 필렛·페어링 — 뿌리 반지름 약 0.10~0.15c, 분할선에서 면이 끊기지 않게",
      목업 design/shape/mockup/mockup.py RootFillet + mockup_b2000_c235.json key.root_fillet (사용자 확인 목업 9f730e3),
      SHAPE.md R-C3 (rev3).
방법(목업과 같음): 동체를 x 단면 로프트로 만들고, 각 단면 = 2D [동체 단면 ∪ 날개 뿌리 렌즈] 를 반경 r(x) 로 "닫기"
  (shapely buffer(+r).buffer(−r) — 오목 모서리만 반경 r 원호로 채움). 한 로프트를 x 로만 자르므로 분할선에서 면이 이어진다.
  렌즈 = 뿌리 근처 |y| ≤ FIL_Y1 에서 시위를 앞(LE 페어링)·뒤(TE 페어링)로 늘린 SD7062 단면.

좌표: SHAPE 좌표가 아니라 CAD 좌표 (x 코 끝 0). 날개 뿌리 앞전 x = g.wing.xLE.

rev3 조정: 목업의 FIL_Y1 105 / FIL_YA 93 / FIL_YP 86 은 합친 조각 반폭 115 기준이었다. CAD 의 합친 조각 끝면은
  iface_wing_fus.STUB_FACE_Y = 104.2 (혀 포함 폭 235.4) 이므로 필렛이 끝면 안에서 끝나도록 2 mm 줄였다 (103 / 91 / 84).
"""
from __future__ import annotations

# ---- 반경·연장 (시위 c 비율) — 목업 값 그대로
FIL_R_MID = 0.13      # 필렛 닫기 반경 가운데 (b 2050, c 235 → 30.6 mm). 요구 0.10~0.15c
FIL_R_END = 0.05      # 앞뒤 끝 (11.8 mm)
FIL_E_LE = 0.22       # LE 앞 뿌리 시위 연장 (51.7 mm) — 코 마지막 조각에 붙음
FIL_E_TE = 0.12       # TE 뒤 연장 (28.2 mm) — 꼬리 조각에 붙음
FIL_D_LE = 0.10       # LE 페어링 앞끝 숙임 (23.5 mm)
FIL_D_POW = 1.5       # 숙임 곡선 지수 (x = 앞전에서 기울기 0)
FIL_XA, FIL_XB = 0.30, 0.60   # 이 시위 구간은 날개 단면 그대로 (렌즈 = 날개)
# ---- 평면 끝 |y| (mm, 절대값) — 합친 조각 끝면 104.2 안
FIL_Y1 = 103.0        # 평면 필렛이 날개 LE/TE 선에 접하는 |y| (= 렌즈 끝)
FIL_YA = 91.0         # 렌즈 둥근 끝 시작 |y|
FIL_YP = 84.0         # 평면 연장(LE 앞·TE 뒤)이 0 이 되는 |y|
FIL_INSET = 0.6       # 렌즈를 날개면보다 안쪽으로 (불리언 안정)
FIL_R_LE_NOSE = 1.5   # LE/TE 페어링 끝 모서리 둥글기
SADDLE_COVER = 2.0    # 새들 윗선이 렌즈 윗면을 덮는 두께 (앞 동체 윗면 → 날개 윗면 단차 없음)
N_SEC_MIN = 79        # 동체 로프트 단면 수 하한 (목업 79)


def _smooth01(t: float) -> float:
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def values(g) -> dict:
    """mm 값 (CAD 좌표). x0/x1 = 렌즈가 있는 x 범위"""
    c, xLE = float(g.wing.cr), float(g.wing.xLE)
    return {"c": c, "r_mid": FIL_R_MID * c, "r_end": FIL_R_END * c, "le_ext": FIL_E_LE * c, "te_ext": FIL_E_TE * c,
            "le_droop": FIL_D_LE * c, "x0": xLE - FIL_E_LE * c, "x1": xLE + c + FIL_E_TE * c,
            "xa": xLE + FIL_XA * c, "xb": xLE + FIL_XB * c, "y_end": FIL_Y1, "y_cap0": FIL_YA, "y_plan0": FIL_YP}


def radius(g, x: float) -> float:
    """x 에서 필렛 닫기 반경 (목업 RootFillet.radius 와 같은 식): 가운데 0.13c, 앞뒤 끝 0.05c"""
    v = values(g)
    c = v["c"]
    a = _smooth01((x - v["x0"]) / (0.50 * c)) * _smooth01((v["x1"] - x) / (0.35 * c))
    return c * (FIL_R_END + (FIL_R_MID - FIL_R_END) * a)


def x_le(g, y: float) -> float:
    """평면 LE 페어링 선 x (|y| ≤ FIL_YP 에서 앞으로 늘어남)"""
    q = min(abs(y) / FIL_YP, 1.0)
    return float(g.wing.xLE) - FIL_E_LE * float(g.wing.cr) * (1 - q * q) ** 2


def x_te(g, y: float) -> float:
    q = min(abs(y) / FIL_YP, 1.0)
    return float(g.wing.xLE) + float(g.wing.cr) + FIL_E_TE * float(g.wing.cr) * (1 - q * q) ** 2


def check(g) -> list[tuple[str, bool, str]]:
    """규칙 점검 (이름, 통과, 설명)"""
    import iface_wing_fus as IF
    v = values(g)
    x0c, x1c = IF.centre_x(g)
    return [
        ("필렛 반경 0.10~0.15c (가운데)", 0.10 <= FIL_R_MID <= 0.15, f"{FIL_R_MID}c = {v['r_mid']:.1f} mm"),
        ("필렛 평면 끝 < 합친 조각 끝면", FIL_Y1 < IF.STUB_FACE_Y, f"{FIL_Y1} < {IF.STUB_FACE_Y}"),
        ("LE 페어링은 코 조각 쪽 (합친 조각 앞)", v["x0"] < x0c, f"x {v['x0']:.1f} < {x0c:.1f}"),
        ("TE 페어링은 꼬리 조각 쪽 (합친 조각 뒤)", v["x1"] > x1c, f"x {v['x1']:.1f} > {x1c:.1f}"),
    ]


if __name__ == "__main__":
    import json
    import geom
    g = geom.load()
    print(json.dumps({"values": values(g), "radius_at": {f"{x:.0f}": round(radius(g, x), 1) for x in
                      (values(g)["x0"], float(g.wing.xLE), float(g.wing.xLE) + 0.3 * float(g.wing.cr), float(g.wing.xLE) + float(g.wing.cr), values(g)["x1"])},
                      "check": check(g)}, indent=1, ensure_ascii=False))
