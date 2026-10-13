# v2 점검 (검토 1·3): 닫힌 상태 간섭, 해치 A 열기 궤적 (0–10°, 축 3곳) + 혀 빼기, 해치 B 들어 올리기, 출력 오버행 면적.
# 입력: check_mesh.npz (build_concept.py 가 쓴 고운 메시, tol 0.05), build_out.json. 방법: manifold3d 메시 불리언 (CPU). 결과: check_motion.json
import json, sys, time
from pathlib import Path
import numpy as np
import manifold3d as m3
sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
M = np.load(HERE / "check_mesh.npz")
info = json.load(open(HERE / "build_out.json", encoding="utf-8")); P = info["P"]


def man(name):
    V, F = M[name + "_V"], M[name + "_F"]
    key = np.round(V / 1e-4).astype(np.int64)
    _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    Vu = V[idx]; Fu = inv.reshape(-1)[F]
    ok = (Fu[:, 0] != Fu[:, 1]) & (Fu[:, 1] != Fu[:, 2]) & (Fu[:, 0] != Fu[:, 2])
    mm = m3.Manifold(m3.Mesh(vert_properties=Vu.astype(np.float32), tri_verts=Fu[ok].astype(np.uint32)))
    st = str(mm.status())
    return mm, st, Vu, Fu[ok]


t0 = time.time()
S, ST, RAW = {}, {}, {}
for n in ("hatch_A", "hatch_B", "rail_nose1", "rail_nose2", "skin_low", "a_tongue"):
    S[n], ST[n], *RAW[n] = man(n)
    print(n, ST[n], round(S[n].volume(), 1), f"{time.time() - t0:.1f}s", flush=True)
out = {"made": time.strftime("%Y-%m-%d %H:%M"), "method": "manifold3d 메시 불리언 (check_mesh.npz = 면 방향 지킨 OCC 메시 tol 0.02, accvol.occ_mesh)",
       "status": ST, "vol_mesh_mm3": {k: round(v.volume(), 1) for k, v in S.items()}}

def iv(a, b):
    return round((a ^ b).volume(), 3)

# ---- 1. 닫힌 상태 간섭 (부피 mm³) + 최소 틈
pairs = [("hatch_A", "hatch_B"), ("hatch_A", "rail_nose1"), ("hatch_A", "rail_nose2"), ("hatch_A", "skin_low"),
         ("hatch_B", "rail_nose1"), ("hatch_B", "rail_nose2"), ("hatch_B", "skin_low")]
out["closed_interference_mm3"] = {f"{a}∩{b}": iv(S[a], S[b]) for a, b in pairs}
out["closed_min_gap_mm"] = {f"{a}↔{b}": round(S[a].min_gap(S[b], 2.0), 3) for a, b in pairs}
print("closed", out["closed_interference_mm3"], out["closed_min_gap_mm"], flush=True)

# ---- 2. 해치 A 열기: 뒤를 들어 앞 혀 둘레로 회전 (뒤 위로). 축 = 지붕 덧판 뒤 모서리 ↔ 혀 윗면 접점
obst = S["rail_nose1"] + S["rail_nose2"] + S["skin_low"] + S["hatch_B"]
TV = RAW["a_tongue"][0]
sel = (TV[:, 0] > P["roof_x"][1] - 1.5) & (TV[:, 0] < P["roof_x"][1] + 0.3) & (np.abs(TV[:, 1]) < 3.0)
zp = float(TV[sel, 2].max())
pivots = {"P0 지붕 뒤 모서리": (P["roof_x"][1], zp), "P0−2 (x 앞 2)": (P["roof_x"][1] - 2.0, zp), "P0+2 (x 뒤 2)": (P["roof_x"][1] + 2.0, zp),
          "혀 끝 아래": (P["tongue_x"][0], zp - P["tongue_t"])}
A = S["hatch_A"]

def rot(mm, piv, deg):            # 뒤 (+x) 가 위로: y 축 둘레 −deg
    return mm.translate([-piv[0], 0, -piv[1]]).rotate([0, -deg, 0]).translate([piv[0], 0, piv[1]])

sweep = {}
for nm, pv in pivots.items():
    row = []
    for d in range(0, 11):
        row.append(iv(rot(A, pv, d), obst))
    sweep[nm] = row
    print("sweep", nm, pv, row, flush=True)
out["open_A"] = {"pivot_z": round(zp, 2), "pivots": {k: [round(v[0], 2), round(v[1], 2)] for k, v in pivots.items()},
                 "deg": list(range(0, 11)), "interference_mm3": sweep,
                 "obstacles": "rail_nose1 + rail_nose2 (지붕 덧판·턱·세움턱·보스) + 이음선 아래 동체 외피 (x < 240) + 해치 B (닫힘)"}
# 혀 빼기: 8° 들고 뒤로 0–10 mm
slide = []
for s in range(0, 11):
    slide.append(iv(rot(A, pivots["P0 지붕 뒤 모서리"], 8).translate([s, 0, 0]), obst))
out["open_A"]["slide_back_at_8deg_mm"] = list(range(0, 11)); out["open_A"]["slide_interference_mm3"] = slide
print("slide", slide, flush=True)
# ---- 3. 해치 B: A 를 뗀 뒤 곧게 들어 올림 0–10 mm
obB = S["rail_nose1"] + S["rail_nose2"] + S["skin_low"]
liftB = [iv(S["hatch_B"].translate([0, 0, h]), obB) for h in range(0, 11)]
out["lift_B_mm"] = list(range(0, 11)); out["lift_B_interference_mm3"] = liftB
print("liftB", liftB, flush=True)

# ---- 4. 출력 오버행 (아래를 보는 면 > 45°). 해치 A·B·레일1 = 뒤끝 베드 (위 = −x, 아래 = +x), 레일2 = 코 2 조각 (위 = +x, 아래 = −x)
def overhang(name, down, bins):
    V, F = RAW[name]
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    n = np.cross(b - a, c - a); ar = np.linalg.norm(n, axis=1) / 2; n = n / (2 * ar[:, None] + 1e-12)
    cen = (a + b + c) / 3
    xb = V[:, 0].max() if down > 0 else V[:, 0].min()
    bed = np.abs(cen[:, 0] - xb) < 0.1
    oh = (n[:, 0] * down > 0.72) & ~bed
    res = {"total_mm2": round(float(ar[oh].sum()), 1), "bed_mm2": round(float(ar[bed].sum()), 1)}
    left = oh.copy()
    for lab, f in bins:
        mk = left & f(cen)
        res[lab] = round(float(ar[mk].sum()), 1); left &= ~mk
    res["기타"] = round(float(ar[left].sum()), 1)
    return res

ribs = [70.0, 110.0, 150.0, P["rearrib_x"] + 0.6, 250.0, 295.0, 340.0]
scr = [P["scr_x_A"], P["scr_x_B"]]
bins = [("혀·기수 (x<25)", lambda c: c[:, 0] < 25),
        ("나사 패드 Ø11 (원통 아래쪽)", lambda c: np.any([np.abs(c[:, 0] - x) < 6.5 for x in scr], 0) & (c[:, 2] < 33)),
        ("리브 (45° 기울임 계단 0.5)", lambda c: np.any([(c[:, 0] > x - 4.5) & (c[:, 0] < x + 1.0) for x in ribs], 0)),
        ("누름 띠 0.2", lambda c: np.any([np.abs(c[:, 0] - x - 0.6) < 1.0 for x in P["ridge_x"]], 0))]
out["overhang_mm2"] = {"hatch_A (위 −x)": overhang("hatch_A", +1, bins), "hatch_B (위 −x)": overhang("hatch_B", +1, bins),
                       "rail_nose1 (코1, 위 −x)": overhang("rail_nose1", +1, bins[:1]), "rail_nose2 (코2, 위 +x)": overhang("rail_nose2", -1, [])}
print("overhang", json.dumps(out["overhang_mm2"], ensure_ascii=False), flush=True)
json.dump(out, open(HERE / "check_motion.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("끝", f"{time.time() - t0:.1f}s")
