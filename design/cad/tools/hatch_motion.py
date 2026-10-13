"""hatch_motion.py — 넓은 해치 A·B 여닫기 · 배터리 빼기 · 걸쇠 행정 공간 점검 (CR-H1 · CR-H2, 계획서 B-4 · M6)

개념 concepts/wide_hatch/check_motion.py 를 조립 출력물 (out/manifest.json → out/step, 기체 좌표) 로 옮긴 것.
방법: STEP → OCC 메시 (처짐 0.02) → manifold3d 메시 불리언. 간섭 = 겹친 부피 mm³.

무엇을 보나
  0 닫힘      해치 A·B 각각 ↔ 다른 모든 동체 파트 (그리고 A ↔ B) 간섭 ≤ 0.1 mm³
  1 여는 순서  fus_common.HATCH_AB_TONGUE['on'] == 'A' (A 뒤 혀가 B 앞 가장자리 밑) 이면 B 를 먼저 들어 올리고 A 를 연다
  2 B 들기    B 를 곧게 위로 0~10 mm (A 는 닫힘) — 간섭 ≤ 0.1.
             rev3.8 B 뒤 혀 (parts_fus_hatch.H38_REAR) 가 있으면: B 앞을 들어 뒤 혀 둘레로 0~10° (축 ±2) → 8° 에서 앞으로 0~6 mm → 위로 30 (판정, 같은 한계)
  3 A 돌리기  축 = 기수 지붕 덧판 뒤 모서리 x 12.6 (HATCH_NOSE_TONGUE roof_plate_x[1]), z = A 앞 혀 윗면.
             0~10° (뒤가 위로), 축 x ±2 mm 도 (계획서 B-4) — B 는 뗀 상태. 간섭 ≤ 0.1
  4 A 빼기    8° 에서 뒤로 0~6 mm 미끄럼 (판정), 7~10 mm 는 기록만
  5 배터리    밀어 맞춤 앞·가운데·뒤 (x_bat − cg_slide, x_bat, x_bat + cg_slide) 3위치에서 해치 A·B 를 뗀 뒤
             (뒤끝이 개구부 open.x2 너머면 먼저 앞으로 민 다음) 곧게 들어 올려 빼는 쓸린 부피 ↔ 동체 파트 간섭 ≤ 0.1 (M6).
             배터리 상자 = battery_tray bat_LWH, 사방 0.5 mm 여유 (배터리 치수 [확인 필요])
  6 개구부    open.x2 − open.x1 ≥ 350, 선반 높이 (이음선 − 0.3) 에서 잰 배터리 옆 여유 ≥ 25 (구조만 — HM access).
             장비 칸 (fus.comp 폰·STM32·수신기·ESC 상자) 까지 포함한 여유는 따로 기록 (경고)
  7 걸쇠 행정  걸쇠마다 겉면 밖 상자 (x ± 본체 폭/2 + 1, |y| 겉면 ~ 겉면 + 레버 반경 20, z 본체 아래 8 ~ 걸이판 위 + 행정 3)
             ↔ 모든 파트·참조 간섭 ≤ 0.1, 그리고 인서트 보스 (Ø8 × 깊이 7.7, 겉면에서 안쪽) ↔ 장비 칸·배터리 3위치 겹침 0 과 최소 틈 기록

새 해치 파트 (fus_hatch_A · fus_hatch_B) 가 없으면 (rev3.7a 출력물) 옛 fus_hatch 로 2·5 만 재고 FAIL (기대 FAIL).

사용
  python tools/hatch_motion.py                       # → out/hatch_motion.json
  python tools/hatch_motion.py --out <경로>.json      # 시험용 (out/ 에 안 씀)
  python tools/hatch_motion.py --strict              # 불합격이면 종료코드 1
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CAD = HERE.parent
OUT = CAD / "out"
sys.path.insert(0, str(CAD))
sys.path.insert(0, str(HERE))
import asm_mesh as AM   # noqa: E402

VOL_TOL = 0.1            # mm³ (HM open_close)
DEG = list(range(0, 11))
SLIDE_JUDGE = 6          # mm, 8° 에서 이만큼 뒤로 빼기 (판정)
SLIDE_REC = 10
LIFT_B = list(range(0, 11))
BAT_CLR = 0.5            # 배터리 상자 사방 여유
OPEN_MIN = 350.0
SIDE_GAP_MIN = 25.0
PIVOT_DX = (0.0, -2.0, 2.0)


def obstacles(asm, exclude):
    return [n for n in asm.parts("fus_") if n not in exclude]


def interf(asm, moving, names):
    """moving ↔ names 간섭 합 (mm³) 과 몸통별"""
    per = AM.per_body_interference(asm, moving, names, tol_report=0.0)
    return round(sum(per.values()), 3), {k: v for k, v in per.items() if v > 0.0005}


def pivot_z(asm, A, xp, g):
    """A 앞 혀 윗면 z: x ∈ [xp − 1.5, xp + 0.3], |y| < 3 의 A 꼭짓점 중 겉면 (가장 위) 보다 1.2 이상 아래인 것의 최대"""
    V, _ = asm._raw.get(A, (None, None))
    if V is None:
        return None, "A 메시 없음"
    sel = (V[:, 0] > xp - 1.5) & (V[:, 0] < xp + 0.3) & (np.abs(V[:, 1]) < 3.0)
    if not sel.any():
        return None, "축 근처에 A 꼭짓점 없음"
    z = V[sel, 2]
    top = float(z.max())
    below = z[z < top - 1.2]
    if len(below):
        return float(below.max()), f"A 혀 윗면 (겉면 z {top:.2f} 아래 최대)"
    import fus_common as FC
    return top - float(FC.HATCH_NOSE_TONGUE["inset"][0]), "겉면 − 혀 inset (혀 꼭짓점 못 찾음)"


def _b_rear_tongue():
    """B 뒤 혀 (parts_fus_hatch.H38_REAR, rev3.8 동체 담당) 가 있으면 그 dict, 없으면 None"""
    try:
        import fus_common as FC
        if not FC.BOND:
            return None
        import parts_fus_hatch as PH
        return getattr(PH, "H38_REAR", None)
    except Exception:   # noqa: BLE001
        return None


def bat_box(xc, LWH, zb, clr=BAT_CLR):
    L, W, H = LWH
    return AM.box(xc - L / 2 + clr, xc + L / 2 - clr, -W / 2 + clr, W / 2 - clr, zb + clr, zb + H - clr)


def comp_boxes(g):
    c = g.fus.comp
    out = {}
    for k in ("phone", "mcu", "rx", "esc"):
        b = c.get(k) if hasattr(c, "get") else None
        if b:
            out[k] = (float(b.x1), float(b.x2), float(b.y1), float(b.y2), float(b.z1), float(b.z2))
    return out


def side_gap(asm, names, x, z, extra_boxes=()):
    """(x, 0, z) 에서 ±y 로 처음 닿는 거리 (메시 광선)"""
    from screw_audit import _ray_hits
    res = {}
    for sgn in (1, -1):
        best = None
        o = np.array([x, 0.0, z])
        d = np.array([0.0, float(sgn), 0.0])
        for n in names:
            if n not in asm._raw:
                asm.get(n)
            V, F = asm._raw.get(n, (None, None))
            if V is None:
                continue
            tri = V[F]
            lo, hi = tri.min(1), tri.max(1)
            sel = (lo[:, 0] <= x) & (hi[:, 0] >= x) & (lo[:, 2] <= z) & (hi[:, 2] >= z)
            if not sel.any():
                continue
            t = _ray_hits(o, d, tri[sel], 500.0)
            if t is not None and (best is None or t < best):
                best = t
        for b in extra_boxes:
            x1, x2, y1, y2, z1, z2 = b
            if x1 <= x <= x2 and z1 <= z <= z2:
                yy = y1 if (sgn > 0 and y1 > 0) else (-y2 if (sgn < 0 and y2 < 0) else None)
                if yy is not None:
                    best = yy if best is None else min(best, yy)
        res["+y" if sgn > 0 else "-y"] = None if best is None else round(float(best), 2)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description="해치 여닫기 · 배터리 빼기 · 걸쇠 공간 점검 (계획서 B-4)")
    ap.add_argument("--manifest", default=str(OUT / "manifest.json"))
    ap.add_argument("--out", default=str(OUT / "hatch_motion.json"))
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:   # noqa: BLE001
        pass
    t0 = time.time()
    g = AM.load_geom()
    import fus_common as FC
    asm = AM.Assembly(a.manifest)
    H = g.fus.hatch
    ox1, ox2 = float(H.open.x1), float(H.open.x2)
    seam = FC.hatch_seam_z(g)
    new = asm.has("fus_hatch_A") and asm.has("fus_hatch_B")
    legacy = (not new) and asm.has("fus_hatch")
    hatches = ["fus_hatch_A", "fus_hatch_B"] if new else (["fus_hatch"] if legacy else [])
    obs = obstacles(asm, set(hatches))
    rep = AM.stamp(argv, {"about": "해치 A·B 여닫기, 배터리 빼기, 걸쇠 공간 (계획서 B-4, M6). 간섭 = manifold3d 메시 겹침 부피",
                          "manifest": str(Path(a.manifest).resolve()), "new_hatch": new, "legacy_hatch": legacy,
                          "tol_mm3": VOL_TOL, "checks": {}, "notes": []})
    C = rep["checks"]
    fus_top = max(float(asm.bbox(n)[1][2]) for n in asm.parts("fus_"))
    print(f"해치 {hatches}, 장애물 {len(obs)} 파트, 동체 윗면 z {fus_top:.1f}", flush=True)

    # ---- 0 닫힘
    if hatches:
        cl = {}
        for h in hatches:
            v, per = interf(asm, asm.get(h), obs)
            cl[h] = {"mm3": v, "by": per}
        if new:
            cl["A∩B"] = {"mm3": AM.inter_vol(asm.get("fus_hatch_A"), asm.get("fus_hatch_B"))}
            cl["A↔B_min_gap"] = round(float(asm.get("fus_hatch_A").min_gap(asm.get("fus_hatch_B"), 2.0)), 3)
        C["0_closed"] = {"ok": all(v["mm3"] <= VOL_TOL for k, v in cl.items() if isinstance(v, dict)), "detail": cl}
    else:
        C["0_closed"] = {"ok": False, "detail": "해치 파트 없음"}

    # ---- 1 순서 · 2 B 들기 · 3 A 돌리기 · 4 A 빼기
    order = "B 먼저 (A 뒤 혀가 B 밑)" if FC.HATCH_AB_TONGUE.get("on") == "A" else "A 먼저 (B 앞 혀가 A 밑)"
    C["1_order"] = {"ok": True, "order": order}
    if new:
        A, B = asm.get("fus_hatch_A"), asm.get("fus_hatch_B")
        b_first = FC.HATCH_AB_TONGUE.get("on") == "A"
        obB = obs + (["fus_hatch_A"] if b_first else [])
        lift = [interf(asm, B.translate([0, 0, h]), obB)[0] for h in LIFT_B]
        rear = _b_rear_tongue()
        if rear is None:
            C["2_lift_B"] = {"ok": all(v <= VOL_TOL for v in lift), "mm": LIFT_B, "mm3": lift,
                             "with": "A 닫힘" if b_first else "A 뗌"}
        else:
            # rev3.8 4단계 (통합 담당 최소 수정, 2026-10-11): 동체 담당 a8dfa69 가 B 뒤 혀 (닫힌 지붕 덧판 밑 x2 + 5.75) 를 넣어
            #   B 는 곧게 들 수 없다 (설계된 여는 길 = 걸쇠 풀기 → B 앞을 들어 뒤 혀 둘레로 ≤ 10° → 앞으로 밀어 혀 빼기 → 위로).
            #   그 길을 A 돌리기 (3·4) 와 같은 방식 · 같은 한계 (0.1 mm³) 로 판정한다. 곧게 들기는 기록만.
            import math
            import parts_fus_shell as SH
            oml = SH.Oml(g)
            x2 = float(FC.hatch_panels(g)[1][2])
            xpB = x2 + rear["roof_dx"][0]
            zpB = float(oml.surf_top(xpB, 0.0)) - float(FC.HATCH_NOSE_TONGUE["inset"][0])
            aB = math.atan((float(oml.surf_top(xpB + 3.0, 0.0)) - float(oml.surf_top(xpB - 3.0, 0.0))) / 6.0)
            dB = (-math.cos(aB - math.radians(8)), -math.sin(aB - math.radians(8)))
            swB = {f"x {xpB + dx:.1f}": [interf(asm, AM.rot_y(B, (xpB + dx, zpB), -d), obB)[0] for d in DEG] for dx in PIVOT_DX}
            slB = [interf(asm, AM.rot_y(B, (xpB, zpB), -8).translate([dB[0] * t, 0, dB[1] * t]), obB)[0] for t in range(0, SLIDE_REC + 1)]
            upB = {t: interf(asm, AM.rot_y(B, (xpB, zpB), -8).translate([dB[0] * t, 0, dB[1] * t + 30.0]), obB)[0] for t in (4, 6, 8)}
            ok2 = all(v <= VOL_TOL for row in swB.values() for v in row) and all(v <= VOL_TOL for v in slB[:SLIDE_JUDGE + 1])                 and upB[SLIDE_JUDGE] <= VOL_TOL
            C["2_lift_B"] = {"ok": ok2, "path": "B 앞 들기 (뒤 혀 = 축) 0~10° → 8° 에서 앞으로 0~6 mm (판정) → 위로 30 mm",
                             "pivot": [round(xpB, 2), round(zpB, 2)], "deg": DEG, "rotate_mm3": swB,
                             "slide_dir_xz": [round(dB[0], 3), round(dB[1], 3)], "slide_mm": list(range(0, SLIDE_REC + 1)), "slide_mm3": slB,
                             "lift_after_slide_mm3": upB, "straight_lift_mm3_info": lift,
                             "with": "A 닫힘" if b_first else "A 뗌",
                             "note": "B 뒤 혀 때문에 곧게 들기는 막힘 (정보). 판정은 설계된 여는 길 — 동체 담당 motion.json 과 같은 축·방향"}
            lift = slB
        xp = float(FC.HATCH_NOSE_TONGUE["roof_plate_x"][1])
        zp, zsrc = pivot_z(asm, "fus_hatch_A", xp, g)
        obA = obs + ([] if b_first else ["fus_hatch_B"])
        sweep = {}
        for dx in PIVOT_DX:
            sweep[f"x {xp + dx:.1f}"] = [interf(asm, AM.rot_y(A, (xp + dx, zp), d), obA)[0] for d in DEG]
        k0 = f"x {xp:.1f}"
        C["3_rotate_A"] = {"ok": all(v <= VOL_TOL for row in sweep.values() for v in row), "pivot": [xp, round(zp, 2)], "pivot_z_src": zsrc,
                           "deg": DEG, "mm3": sweep, "with": "B 뗌" if b_first else "B 닫힘"}
        sl = [interf(asm, AM.rot_y(A, (xp, zp), 8).translate([s, 0, 0]), obA)[0] for s in range(0, SLIDE_REC + 1)]
        C["4_slide_A_at_8deg"] = {"ok": all(v <= VOL_TOL for v in sl[:SLIDE_JUDGE + 1]), "mm": list(range(0, SLIDE_REC + 1)), "mm3": sl,
                                  "judged_up_to_mm": SLIDE_JUDGE}
        _ = k0
    elif legacy:
        Hh = asm.get("fus_hatch")
        lift = [interf(asm, Hh.translate([0, 0, h]), obs)[0] for h in LIFT_B]
        C["2_lift_B"] = {"ok": False, "legacy_lift_mm3": lift, "note": "옛 해치 fus_hatch 를 들어 본 값 — 새 해치 A·B 없음 (기대 FAIL)"}
        for k in ("3_rotate_A", "4_slide_A_at_8deg"):
            C[k] = {"ok": False, "note": "새 해치 A 없음"}
    else:
        for k in ("2_lift_B", "3_rotate_A", "4_slide_A_at_8deg"):
            C[k] = {"ok": False, "note": "해치 파트 없음"}

    # ---- 5 배터리
    bt = FC.battery_tray(g)
    LWH = tuple(float(v) for v in bt["bat_LWH"])
    zb = float(bt["z_floor"]) + float(bt["t"])
    xs = {"앞": bt["x_bat"] - bt["cg_slide"], "가운데": bt["x_bat"], "뒤": bt["x_bat"] + bt["cg_slide"]}
    x_open2 = ox2 if new else (float(asm.bbox("fus_hatch")[1][0]) if legacy else ox2)
    x_open1 = ox1 if new else (float(asm.bbox("fus_hatch")[0][0]) if legacy else ox1)
    lift_h = fus_top + 5.0 - zb
    bres = {}
    for nm, xc in xs.items():
        b0 = bat_box(xc, LWH, zb)
        v0, per0 = interf(asm, b0, obs)
        rear, front = xc + LWH[0] / 2, xc - LWH[0] / 2
        dx_fwd = max(0.0, rear - (x_open2 - 1.0))
        dx_back = max(0.0, (x_open1 + 1.0) - front)
        segs = []
        cur = b0
        if dx_fwd > 0:
            nxt = cur.translate([-dx_fwd, 0, 0])
            segs.append(("앞으로 %.1f" % dx_fwd, AM.hull_of(cur, nxt)))
            cur = nxt
        elif dx_back > 0:
            nxt = cur.translate([dx_back, 0, 0])
            segs.append(("뒤로 %.1f" % dx_back, AM.hull_of(cur, nxt)))
            cur = nxt
        segs.append(("위로 %.0f" % lift_h, AM.hull_of(cur, cur.translate([0, 0, lift_h]))))
        sv = {}
        for lab, sw in segs:
            v, per = interf(asm, sw, obs)
            sv[lab] = {"mm3": v, "by": per}
        bres[nm] = {"x_centre": round(xc, 1), "x_range": [round(front, 1), round(rear, 1)], "closed_mm3": v0, "closed_by": per0,
                    "path": sv, "ok": v0 <= VOL_TOL and all(s["mm3"] <= VOL_TOL for s in sv.values())}
    C["5_battery"] = {"ok": all(r["ok"] for r in bres.values()) and bool(hatches), "bat_LWH": LWH, "clearance_each_side": BAT_CLR,
                      "z_bottom": round(zb, 2), "positions": bres, "opening_x": [round(x_open1, 1), round(x_open2, 1)],
                      "note": "배터리 치수 [확인 필요] (유사품 추정). 끈·벨크로는 모델 없음"}

    # ---- 6 개구부 · 옆 여유
    zs = seam - 0.3
    xs_meas = [bt["x_bat"] + k * LWH[0] / 4 for k in (-1, 0, 1)]
    st = [side_gap(asm, obs, x, zs) for x in xs_meas]
    boxes = list(comp_boxes(g).values())
    se = [side_gap(asm, obs, x, zs, boxes) for x in xs_meas]
    hw = LWH[1] / 2
    g_struct = min(v for d in st for v in d.values() if v is not None) - hw if st else None
    g_equip = min(v for d in se for v in d.values() if v is not None) - hw if se else None
    olen = ox2 - ox1
    C["6_opening"] = {"ok": new and olen >= OPEN_MIN and g_struct is not None and g_struct >= SIDE_GAP_MIN,
                      "open_x": [ox1, ox2], "open_len": olen, "need_len": OPEN_MIN, "z_measure": zs,
                      "side_gap_struct_mm": None if g_struct is None else round(g_struct, 1), "need_side_gap": SIDE_GAP_MIN,
                      "side_gap_with_equipment_mm": None if g_equip is None else round(g_equip, 1),
                      "rays_struct": dict(zip([round(x, 1) for x in xs_meas], st)),
                      "rays_with_equipment": dict(zip([round(x, 1) for x in xs_meas], se))}
    if g_equip is not None and g_equip < SIDE_GAP_MIN:
        rep["notes"].append(f"[경고] 장비 칸 (폰·STM32·ESC 상자) 까지 넣으면 배터리 옆 여유 {g_equip:.1f} mm < {SIDE_GAP_MIN} — "
                            "배터리를 옆에서 손가락으로 잡기 어려움 (끈 손잡이로 들어 올림 등 확인 필요). 판정은 계획서대로 구조만")

    # ---- 7 걸쇠 행정 공간 + 인서트 보스 ↔ 장비
    L = FC.LATCH
    try:
        sites = FC.latch_sites(g)
    except Exception as ex:   # noqa: BLE001
        sites = []
        rep["notes"].append(f"latch_sites 실패: {ex}")
    lat = {}
    allnames = asm.parts() + asm.refs()
    cboxes = comp_boxes(g)
    bats = {nm: bat_box(xc, LWH, zb, 0.0) for nm, xc in xs.items()}
    for s in sites:
        sd, y0 = s["side"], abs(float(s["y_skin"]))
        bw = float(L["body_LWH"][1]) / 2 + 1.0
        z0 = s["z_body_row"] - 8.0
        z1 = s["z_keeper_row"] + float(L["keeper_WH"][1]) / 2 + float(L["stroke"])
        env = AM.box(s["x"] - bw, s["x"] + bw, sd * (y0 + 0.05), sd * (y0 + float(L["lever_swing_r"])), z0, z1)
        v, per = interf(asm, env, allnames)
        bosses = []
        for sc in s["screws"]:
            p = np.array(sc["pos"], float)
            d = np.array(sc["dir"], float)
            cyl = AM.cylinder(p, d, float(L["boss_depth_min"]), float(L["boss_d_min"]) / 2)
            hits, gmin = {}, None
            for k, bx in cboxes.items():
                bm = AM.box(*bx)
                vv = AM.inter_vol(cyl, bm)
                gg = float(cyl.min_gap(bm, 30.0))
                gmin = gg if gmin is None else min(gmin, gg)
                if vv > 0:
                    hits[k] = vv
            for k, bm in bats.items():
                vv = AM.inter_vol(cyl, bm)
                gg = float(cyl.min_gap(bm, 30.0))
                gmin = gg if gmin is None else min(gmin, gg)
                if vv > 0:
                    hits["배터리 " + k] = vv
            bosses.append({"id": sc["id"], "overlap": hits, "min_gap_mm": None if gmin is None else round(gmin, 2)})
        lat[s["id"]] = {"envelope": [round(s["x"] - bw, 1), round(s["x"] + bw, 1), round(sd * (y0 + 0.05), 1),
                                     round(sd * (y0 + float(L["lever_swing_r"])), 1), round(z0, 1), round(z1, 1)],
                        "envelope_mm3": v, "envelope_by": per, "bosses": bosses,
                        "ok": v <= VOL_TOL and all(not b["overlap"] for b in bosses)}
    C["7_latch_space"] = {"ok": bool(sites) and all(r["ok"] for r in lat.values()), "latches": lat,
                          "product": L.get("product"), "confirmed": L.get("confirmed"),
                          "note": "레버 반경·행정은 추정 [확인 필요]. 걸쇠 몸체는 CAD 에 없어 상자로 봄"}

    ok = all(v.get("ok") for v in C.values())
    rep["ok"] = ok
    rep["expected_fail"] = not new
    if not new:
        rep["notes"].append("새 해치 fus_hatch_A/B 없음 (rev3.7a 출력물) — FAIL 이 기대값. 동체 담당 빌드 뒤 다시 돌릴 것")
    rep["notes"] += asm.notes
    rep["time_s"] = round(time.time() - t0, 1)
    AM.write_json(a.out, rep)
    for k, v in C.items():
        brief = {kk: vv for kk, vv in v.items() if kk in ("mm3", "open_len", "side_gap_struct_mm", "side_gap_with_equipment_mm", "pivot", "order", "note")}
        print(f"{k:20s} {'OK ' if v.get('ok') else 'BAD'} {brief}")
    for nm, r in C["5_battery"]["positions"].items():
        print(f"   배터리 {nm} x {r['x_range']}: 닫힘 {r['closed_mm3']} {r['closed_by']}  경로 " +
              ", ".join(f"{lab} {s['mm3']} {s['by']}" for lab, s in r["path"].items()))
    for nm, r in C["7_latch_space"]["latches"].items():
        print(f"   {nm}: 행정 상자 {r['envelope_mm3']} {r['envelope_by']}  보스 최소 틈 {[b['min_gap_mm'] for b in r['bosses']]} 겹침 {[b['overlap'] for b in r['bosses'] if b['overlap']]}")
    for n_ in rep["notes"]:
        print("[메모]", n_)
    print(f"결과: {'통과' if ok else '불합격'}{' (새 해치 없음 — 기대 FAIL)' if not new and not ok else ''}  {rep['time_s']} s → {a.out}")
    return 1 if (a.strict and not ok) else 0


if __name__ == "__main__":
    sys.exit(main())
