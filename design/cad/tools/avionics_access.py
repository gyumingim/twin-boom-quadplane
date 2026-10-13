"""avionics_access.py — 해치를 열었을 때 전자장비·배터리에 손이 닿는가, 정비할 것이 닫힌 동체 속에 없는가 (CR-E1 · Q20 · H2)

계획서 C-5 의 'fc_access' 를 CR-E1 (FC 대신 폰 + STM32, 장비 칸을 넓은 해치 바로 밑) 에 맞춰 바꾼 것.
동체 조각을 접착 (CR-B1) 하면 해치 밖 닫힌 동체는 다시 열 수 없다 → 정비할 장비는 모두 해치 개구부 밑에 있어야 한다.

무엇을 보나 (장비 상자 = computeDesign fus.comp: phone · mcu (STM32) · rx (수신기) · esc (푸셔 ESC), 배터리 = battery_tray)
  1 개구부 안   장비 상자 x 가 해치 개구부 open.x1 ~ open.x2 안 (밖이면 닫힌 동체 속 → 불합격)
  2 빼는 길     해치 A·B 를 뗀 상태에서 장비 상자를 곧게 위로 동체 윗면 + 5 까지 들어 올리는 쓸린 부피 ↔
                동체 파트 (해치 제외) + 다른 장비 상자 + 배터리 (가운데 위치) 간섭 ≤ 0.1 mm³
  3 손 깊이     개구부 (이음선 z) 에서 장비 윗면까지 깊이 (기록), 장비 윗면 위 기둥 (x·y 상자 그대로) 이 비었는가 = 2 와 같음
  4 닫힌 동체   computeDesign parts.items 중 출력물·카본이 아닌 것이 동체 안 (x 0 ~ 방화벽, |y| ≤ 동체 반폭) 이면서
                개구부 밖이면 목록. 배선·전원선·케이블 은 정비 불필요 (OK), 그 밖 (예: GPS·대기속도계·전원모듈) 은 경고
                — 정비가 필요한지 사용자 확인 [확인 필요]. CAD 에 옛 FC 판 (fus_fc_plate) 이 남아 있으면 경고
  5 걸쇠 보스   걸쇠 인서트 보스 ↔ 장비 상자 최소 틈 (hatch_motion 7 과 같은 값, 여기서는 기록만)

새 해치 (fus_hatch_A · B) 가 없는 출력물 (rev3.7a) 에서는 닫힌 지붕 때문에 2 가 FAIL (기대 FAIL).

사용
  python tools/avionics_access.py                   # → out/avionics_access.json
  python tools/avionics_access.py --out <경로>.json  # 시험용 (out/ 에 안 씀)
  python tools/avionics_access.py --strict
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAD = HERE.parent
OUT = CAD / "out"
sys.path.insert(0, str(CAD))
sys.path.insert(0, str(HERE))
import asm_mesh as AM   # noqa: E402

VOL_TOL = 0.1
ITEMS = ("phone", "mcu", "rx", "esc")
NO_SERVICE = ("배선", "전원선", "케이블", "커넥터", "잡자재")
SKIP_ITEM = ("출력물", "카본", "나사", "접착제", "배터리", "모터", "프롭", "서보", "피토", "리프트", "걸쇠",
             "노드블록", "조인트블록", "방화벽", "다리", "마운트")   # 구조·출력물·동체 밖 모듈


def main(argv=None):
    ap = argparse.ArgumentParser(description="전자장비·배터리 손 닿음 점검 (CR-E1)")
    ap.add_argument("--manifest", default=str(OUT / "manifest.json"))
    ap.add_argument("--out", default=str(OUT / "avionics_access.json"))
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:   # noqa: BLE001
        pass
    t0 = time.time()
    g = AM.load_geom()
    import fus_common as FC
    asm = AM.Assembly(a.manifest, refs=False)
    H = g.fus.hatch
    ox1, ox2 = float(H.open.x1), float(H.open.x2)
    seam = FC.hatch_seam_z(g)
    new = asm.has("fus_hatch_A") and asm.has("fus_hatch_B")
    hatches = {"fus_hatch_A", "fus_hatch_B", "fus_hatch"}
    obs = [n for n in asm.parts("fus_") if n not in hatches]
    fus_top = max(float(asm.bbox(n)[1][2]) for n in asm.parts("fus_"))
    comp = g.fus.comp
    boxes = {}
    for k in ITEMS:
        b = comp.get(k)
        if b:
            boxes[k] = (float(b.x1), float(b.x2), float(b.y1), float(b.y2), float(b.z1), float(b.z2))
    bt = FC.battery_tray(g)
    L, W, Hb = (float(v) for v in bt["bat_LWH"])
    zb = float(bt["z_floor"]) + float(bt["t"])
    xb = float(bt["x_bat"])
    bat = (xb - L / 2, xb + L / 2, -W / 2, W / 2, zb, zb + Hb)
    rep = AM.stamp(argv, {"about": "해치 밑 장비 칸 손 닿음 · 닫힌 동체 정비 대상 (CR-E1, 계획서 C-5 fc_access 대체)",
                          "manifest": str(Path(a.manifest).resolve()), "new_hatch": new, "open_x": [ox1, ox2], "seam_z": seam,
                          "fus_top_z": round(fus_top, 1), "tol_mm3": VOL_TOL, "items": {}, "closed_fuselage": [], "notes": []})
    ok = True
    for k, bx in boxes.items():
        x1, x2, y1, y2, z1, z2 = bx
        inside = ox1 - 1e-6 <= x1 and x2 <= ox2 + 1e-6
        m = AM.box(*bx)
        lift = fus_top + 5.0 - z1
        sw = AM.hull_of(m, m.translate([0, 0, lift]))
        v, per = 0.0, {}
        bb = sw.bounding_box()
        for n in asm.near(bb[:3], bb[3:], obs):
            vv = AM.inter_vol(sw, asm.get(n))
            if vv > 0.0005:
                per[n] = vv
                v += vv
        # 다른 장비 · 배터리가 길에 있으면 '먼저 뺄 것' (순서) — 구조 간섭과 따로
        first = {}
        for k2, b2 in list(boxes.items()) + [("배터리", bat)]:
            if k2 == k:
                continue
            vv = AM.inter_vol(sw, AM.box(*b2))
            if vv > 0.0005:
                first[k2] = vv
        v = round(v, 3)
        it = {"box": [round(q, 1) for q in bx], "name": comp[k].get("name", k), "side": comp[k].get("side"),
              "in_opening": inside, "lift_mm": round(lift, 1), "lift_mm3": v, "lift_by": per, "remove_first": first,
              "depth_from_opening_mm": round(seam - z2, 1), "top_above_seam": z2 > seam,
              "ok": inside and v <= VOL_TOL}
        rep["items"][k] = it
        ok = ok and it["ok"]
    # 배터리 (가운데 위치) 손 깊이만 — 빼는 길은 hatch_motion 5
    rep["items"]["battery"] = {"box": [round(q, 1) for q in bat], "in_opening": ox1 <= bat[0] and bat[1] <= ox2,
                               "depth_from_opening_mm": round(seam - bat[5], 1), "ok": ox1 <= bat[0] and bat[1] <= ox2,
                               "note": "빼는 길 (밀어 맞춤 3위치) 은 hatch_motion 5"}
    ok = ok and rep["items"]["battery"]["ok"]
    # ---- 4 닫힌 동체 속 항목
    fx_end = float(g.K.fw.x0) if hasattr(g.K, "fw") else float(g.fus.L)
    for itm in list(g.parts.get("items", []) or []):
        nm = str(itm["n"])
        if any(s in nm for s in SKIP_ITEM) or itm.get("c") == "B":
            continue
        x, z = float(itm["x"]), float(itm["z"])
        if not (0.0 < x < fx_end):
            continue
        try:
            f = g.fus_at(x)
            in_body = float(f.zb) < z < float(f.zt)
        except Exception:   # noqa: BLE001
            in_body = True
        if not in_body or (ox1 <= x <= ox2):
            continue
        bits = [b.strip() for b in nm.replace("(", "·").replace(")", "·").split("·") if b.strip()]
        svc_bits = [b for b in bits if not any(s in b for s in NO_SERVICE)]
        svc = bool(svc_bits)
        rep["closed_fuselage"].append({"item": nm, "x": x, "z": z, "needs_service": ("확인 필요: " + ", ".join(svc_bits)) if svc else "아니오 (배선)",
                                       "level": "WARN" if svc else "OK"})
    if asm.has("fus_fc_plate"):
        lg = (comp.get("fc") or {}).get("legacy")
        rep["closed_fuselage"].append({"item": "CAD 파트 fus_fc_plate (옛 FC 판)", "x": [round(float(v), 1) for v in asm.bbox("fus_fc_plate")[0][:1]] +
                                       [round(float(asm.bbox("fus_fc_plate")[1][0]), 1)],
                                       "needs_service": "장비 없음이면 불필요" if lg else "확인 필요", "level": "WARN",
                                       "note": f"comp.fc: {lg or '비우지 않음'} — 빼거나 (무게) 용도를 정할 것"})
    # ---- 5 걸쇠 보스 틈 (기록)
    try:
        bos = []
        L_ = FC.LATCH
        for s in FC.latch_sites(g):
            for sc in s["screws"]:
                cyl = AM.cylinder(sc["pos"], sc["dir"], float(L_["boss_depth_min"]), float(L_["boss_d_min"]) / 2)
                gaps = {k: round(float(cyl.min_gap(AM.box(*bx), 30.0)), 2) for k, bx in boxes.items()}
                bos.append({"id": sc["id"], "min_gap_mm": gaps})
        rep["latch_boss_gaps"] = bos
    except Exception as ex:   # noqa: BLE001
        rep["notes"].append(f"걸쇠 보스 틈 계산 실패: {ex}")
    warn = [c for c in rep["closed_fuselage"] if c["level"] == "WARN"]
    rep["n_closed_warn"] = len(warn)
    rep["ok"] = ok
    rep["expected_fail"] = not new
    if not new:
        rep["notes"].append("새 해치 fus_hatch_A/B 없음 (rev3.7a 출력물) — 닫힌 지붕 때문에 FAIL 이 기대값")
    rep["notes"] += asm.notes
    rep["time_s"] = round(time.time() - t0, 1)
    AM.write_json(a.out, rep)
    for k, it in rep["items"].items():
        print(f"{k:8s} {'OK ' if it['ok'] else 'BAD'} 상자 {it['box']} 개구부 안 {it['in_opening']} 깊이 {it['depth_from_opening_mm']} "
              + (f"들기 {it.get('lift_mm3')} {it.get('lift_by')} 먼저 뺄 것 {list(it.get('remove_first') or [])}" if "lift_mm3" in it else it.get("note", "")))
    for c in rep["closed_fuselage"]:
        print(f"닫힌 동체 {c['level']:4s} {c['item']} x {c['x']} 정비 {c['needs_service']}")
    for b in rep.get("latch_boss_gaps", []):
        print(f"   걸쇠 보스 {b['id']}: {b['min_gap_mm']}")
    for n_ in rep["notes"]:
        print("[메모]", n_)
    print(f"결과: {'통과' if ok else '불합격'}{' (새 해치 없음 — 기대 FAIL)' if not new and not ok else ''}, 닫힌 동체 경고 {len(warn)}  "
          f"{rep['time_s']} s → {a.out}")
    return 1 if (a.strict and not ok) else 0


if __name__ == "__main__":
    sys.exit(main())
