# 단면 강성 비교 (추정, 얇은 벽 단면 이론): 닫힌 동체 vs 지금 해치 개구부 vs 넓은 개구부 + 레일. 해치가 받는 몫은 0 으로 둠 (보수적).
import sys, json
sys.path.insert(0, r"C:\Users\a3162\Desktop\비행기\design\cad")
sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path
import numpy as np
from shapely.geometry import box as sbox, Polygon
from shapely.ops import unary_union
import geom, parts_fus_shell as SH, parts_fus_hatch as PH, fus_common as fc

HERE = Path(__file__).resolve().parent
g = geom.load(b=2050); oml = SH.Oml(g); T = oml.T
E = 3500.0; Gm = 1300.0    # PLA 추정 (MPa)
P = json.load(open(HERE / "build_out.json", encoding="utf-8"))["P"] if (HERE / "build_out.json").exists() else {"z_seam": 20.0}
zs = P["z_seam"]

def ring(x, a, b):
    return oml.section(x, a).difference(oml.section(x, b))

def props(poly):
    """면적, 도심, Iyy(수직 굽힘: z 방향), Izz(옆 굽힘) — 다각형 Green 정리"""
    A = Cy = Cz = Iy = Iz = 0.0
    geoms = getattr(poly, "geoms", [poly])
    for pg in geoms:
        for k, rg in enumerate([pg.exterior, *pg.interiors]):
            c = np.array(rg.coords); y, z = c[:, 0], c[:, 1]
            sgn = 1.0
            cr = y[:-1] * z[1:] - y[1:] * z[:-1]
            a = cr.sum() / 2
            # 방향 보정: 바깥 +, 구멍 −
            want = 1 if k == 0 else -1
            if np.sign(a) != want:
                y, z = y[::-1], z[::-1]; cr = y[:-1] * z[1:] - y[1:] * z[:-1]; a = cr.sum() / 2
            A += a
            Cy += ((y[:-1] + y[1:]) * cr).sum() / 6
            Cz += ((z[:-1] + z[1:]) * cr).sum() / 6
            Iy += ((z[:-1] ** 2 + z[:-1] * z[1:] + z[1:] ** 2) * cr).sum() / 12
            Iz += ((y[:-1] ** 2 + y[:-1] * y[1:] + y[1:] ** 2) * cr).sum() / 12
    cy, cz = Cy / A, Cz / A
    return A, Iy - A * cz * cz, Iz - A * cy * cy

def props_c(poly):
    return poly.centroid.y

def J_closed(x):
    mid = oml.section(x, T / 2)
    Am = mid.area; s = mid.exterior.length
    return 4 * Am * Am * T / s

def J_open(poly_parts):
    # Σ b t³ / 3 (얇은 판) — 각 판 (길이 b, 두께 t)
    return sum(b * t ** 3 / 3 for b, t in poly_parts)

out = {}
for x in (120.0, 300.0):
    full = ring(x, 0, T)
    w, zt, zb, rc = oml.base(x)
    # 지금: 개구부 = 평면 윤곽 |y| < hw + 0.15 의 윗부분 (z > z0 프리즘) + 턱 (안쪽 1.6, 윤곽 −4..+5)
    hw = oml.hw(x)
    cur_open = full.difference(sbox(-hw - 0.15, PH.hatch_z0(oml, *fc.hatch_span(g)), hw + 0.15, 300))
    lip = ring(x, T / 2, T + PH.LIP_T).intersection(sbox(-hw - 5, -300, hw + 5, 300)).difference(sbox(-hw + 4, -300, hw - 4, 300))
    lip = lip.intersection(sbox(-300, PH.hatch_z0(oml, *fc.hatch_span(g)), 300, 300))
    cur = unary_union([cur_open, lip])
    hx1_, hx2_ = fc.hatch_span(g)
    in_old = hx1_ <= x <= hx2_
    if not in_old:
        cur_open = cur = full
    # 새: z < zs 만 + 레일 (턱 7×2.4, 덧벽 1.6×12, 세움턱 1.6×8)
    new_open = full.intersection(sbox(-300, -300, 300, zs - 0.15))
    shelf = ring(x, T / 2, P.get("shelf_w", 7.0)).intersection(sbox(-300, zs - 0.15 - P.get("shelf_t", 2.4), 300, zs - 0.15))
    dbl = ring(x, T / 2, T + P.get("dbl_t", 1.6)).intersection(sbox(-300, zs - 0.15 - P.get("dbl_h", 12.0), 300, zs - 0.15))
    l0 = T + P.get("band_t", 1.6) + P.get("gap", 0.3)
    lipn = ring(x, l0, l0 + P.get("lip_t", 1.6)).intersection(sbox(-300, zs - 0.65, 300, zs + P.get("lip_h", 8.0)))
    lip_here = any(p[0] <= x <= p[1] for p in P.get("lip_segs", [P.get("lip_x", (60, 384))]))   # v2: 세움턱은 토막
    new = unary_union([new_open, shelf] + ([lipn] if lip_here else []))   # 덧벽은 나사 둘레만 → 단면에 안 넣음
    newbare = new_open
    r = {}
    for name, pg in (("closed", full), ("current_opening", cur), ("new_bare", newbare), ("new_with_rails", new)):
        A_, Iy, Iz = props(pg)
        r[name] = {"A_mm2": round(A_, 1), "EI_vert_Nm2": round(E * Iy * 1e-6, 1), "EI_lat_Nm2": round(E * Iz * 1e-6, 1)}
    r["closed"]["GJ_Nm2"] = round(Gm * J_closed(x) * 1e-6, 1)
    # 열린 단면 J: 외피 둘레 (얇은 판) + 레일 (턱 7×2.4, 덧벽, 세움턱) — 판 길이는 대략
    per_open = new_open.length / 2
    r["current_opening"]["GJ_Nm2"] = round(Gm * J_open([(cur_open.length / 2, T), (2 * 9.0, 1.6)]) * 1e-6, 3) if in_old else r["closed"]["GJ_Nm2"]
    r["current_opening"]["closed_here"] = not in_old
    # 수직 굽힘 응력 (추정): 배터리 2.46 kg × 4 g 착지, 팔 = 중앙 조각 앞 414 − 배터리 중심 268
    M = 2.46 * 9.81 * 4 * (414.2 - 268.4)
    for nm in ("current_opening", "new_with_rails"):
        A_, Iy, Iz = props(cur if nm == "current_opening" else new)
        miny, minz, maxy, maxz = (cur if nm == "current_opening" else new).bounds
        cz = props_c(cur if nm == "current_opening" else new)
        r[nm]["sigma_4g_MPa"] = round(M * max(abs(maxz - cz), abs(minz - cz)) / Iy, 2)
    r["new_bare"]["GJ_Nm2"] = round(Gm * J_open([(per_open, T)]) * 1e-6, 3)
    r["new_with_rails"]["GJ_Nm2"] = round(Gm * J_open([(per_open, T), (2 * P.get("shelf_w", 5.0), P.get("shelf_t", 1.6)), (2 * P.get("lip_h", 6.0) * lip_here, P.get("lip_t", 1.2))]) * 1e-6, 3)
    r["note"] = "추정: 얇은 벽 이론, 해치 몫 0 (나사 2+2 로 해치가 닫히면 비틀림은 닫힌 단면 쪽으로 크게 회복 — 계산 안 함)"
    out[f"x{x:.0f}"] = r
json.dump(out, open(HERE / "stiffness.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
