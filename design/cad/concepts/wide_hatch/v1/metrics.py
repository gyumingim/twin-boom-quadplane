import json, time
b = json.load(open("build_out.json", encoding="utf-8")); st = json.load(open("stiffness.json", encoding="utf-8")); old = json.load(open("old_extras.json"))
P, V, bb = b["P"], b["V_mm3"], b["bbox"]; rho = 1.24e-3
xr, zs = P["x_rear"], P["z_seam"]
new_h = V["hatch_A"] + V["hatch_B"]; new_r = V["rail_nose1"] + V["rail_nose2"]
old_h = old["old_hatch_mm3"]; old_lip = old["fus_nose_1"][0] + old["fus_nose_2"][0]; old_pad = sum(old["fus_nose_1"][1:] + old["fus_nose_2"][1:])
skin_shift = V["skin_new_opening"] - V["skin_old_opening"]
d = new_h + new_r - old_h - old_lip - old_pad - skin_shift
w_in = 75 - 0.45
m = {
 "made": time.strftime("%Y-%m-%d %H:%M"), "inputs": "geom b=2050 (geom_2050.json), parts_fus_shell.Oml (NURBS), cache/fus_*.npz (rev3.7a), build_concept.py P",
 "hatch": {
  "panels": 2, "why_two": "Mugin 은 1장이지만 길이 377 > 출력 240 → 코 분할선 x 207.1 에서 2장 (U 커플러 링 위)",
  "x_range": [round(bb["hatch_A"][0], 1), xr], "length_mm": round(xr - bb["hatch_A"][0], 1), "length_ratio": round((xr - bb["hatch_A"][0]) / 765, 3),
  "mugin_ratio_measured": [0.43, 0.58], "rear_gap_to_wing_LE_mm": 415 - xr, "mugin_rear_gap_mm": [25, 70],
  "seam_z": zs, "seam_note": "옆 이음선 z 20 (어깨 끝 z 23–27 아래, 옆 평면 위쪽) = Mugin '어깨선 아래'. 해치가 동체 폭 전체 (150) 를 덮음",
  "A": {"x": [bb["hatch_A"][0], bb["hatch_A"][3]], "bbox_mm": [round(bb["hatch_A"][3] - bb["hatch_A"][0], 1), 150.0, round(bb["hatch_A"][5] - bb["hatch_A"][2], 1)],
        "vol_cm3": round(V["hatch_A"] / 1e3, 2), "mass_g": round(V["hatch_A"] * rho, 1), "fix": "앞 혀 → 코 걸이 슬롯 (나사 없음) + 뒤 M3×8 2 (x 187.1, 옆면)"},
  "B": {"x": [bb["hatch_B"][0], bb["hatch_B"][3]], "bbox_mm": [round(bb["hatch_B"][3] - bb["hatch_B"][0], 1), 150.0, round(bb["hatch_B"][5] - bb["hatch_B"][2], 1)],
        "vol_cm3": round(V["hatch_B"] / 1e3, 2), "mass_g": round(V["hatch_B"] * rho, 1), "fix": "앞 혀 12 → 해치 A 뒤끝 아래 (A 나사가 누름) + 뒤 M3×8 2 (x 378, 옆면)"},
  "print": "두 장 다 x 를 세워 (뒤끝을 베드에), 높이 ≤ 195, 바닥 150 × ≤ 76 → 240 안. A 앞 혀·세로판은 x 아래쪽 = 오버행 없음 (추정, 슬라이서 확인 필요)",
  "screws": "M3×8 4 (지금과 같은 수), 옆면 겉면 법선으로 곧게, 머리 카운터보어 플러시. 인서트 4",
 },
 "opening": {
  "clear_x": [30.0, P["rear_fl"][0]], "clear_len_mm": P["rear_fl"][0] - 30.0, "clear_width_mm_at_shelf": round(2 * (75 - P["shelf_w"]), 1),
  "clear_width_mm_below_seam": round(2 * w_in, 1), "opening_bottom_z": zs,
  "current": {"clear_x": [157.4, 379.4], "clear_len_mm": 222.0, "clear_width_mm": 130.0, "opening_bottom_z_approx": 35.3},
 },
 "access": {
  "battery": "Tattu 6S 22000 (215×88×65, 치수 [확인 필요]) x 160.9–375.9, 윗면 z ≈ 2.6",
  "battery_end_margin_mm": {"new_front": round(160.9 - 30.0, 1), "new_rear": round(P["rear_fl"][0] - 375.9, 1), "current_front": 3.5, "current_rear": 3.5},
  "battery_side_gap_mm_per_side": {"new_at_shelf": round((2 * (75 - P["shelf_w"]) - 88) / 2, 1), "new_below_seam": round((2 * w_in - 88) / 2, 1), "current": 21.0},
  "finger_drop_to_battery_top_mm": {"new": round(zs - 2.6, 1), "current_approx": round(35.3 - 2.6, 1)},
  "fc": "FC 판 x 432–540 은 날개 아래 합친 중앙 조각 안 → 해치로 바로 손 닿지 않음 (지금도 같음). 개구부 뒤끝 385 → FC 앞 47 mm (지금 52.6). 커넥터·배선만 손가락 (추정)",
 },
 "mass": {
  "rho_g_cm3": 1.24, "new_hatches_g": round(new_h * rho, 1), "new_rails_g": round(new_r * rho, 1),
  "rails_breakdown_cm3": {k: round(V[k] / 1e3, 2) for k in ("shelf", "doubler", "lip", "rear_flange", "nose_catch", "bosses")},
  "removed_old_hatch_g": round(old_h * rho, 1), "removed_old_lip_g": round(old_lip * rho, 1), "removed_old_pads_g_upper": round(old_pad * rho, 1),
  "fuselage_skin_moved_to_hatch_g": round(skin_shift * rho, 1),
  "delta_printed_g": round(d * rho, 1),
  "note": "추정. 옛 패드 부피는 finish 의 겉면 자르기 전 값 (상한) → 실제 Δ 는 약 −4 ~ +0 g. 지금 출력물 2658.7 g, 관문 2660 g (여유 1.3 g) → CAD 반영 뒤 mass_cg.py 로 다시 재야 함",
 },
 "stiffness_est": st,
 "stiffness_summary": "추정 (해치 몫 0): x 300 수직 굽힘 EI 1730 → 740 N·m² (−57 %), 옆 굽힘 3232 → 2204, 비틀림은 지금도 열린 단면 (0.046 → 0.038). x 120 (지금은 닫힘) 은 EI 1891 → 689, GJ 1475 → 0.04 (열린 단면). 4 g 착지 배터리 모멘트 굽힘 응력 3.8–3.9 MPa (지금 1.7–1.8) — PLA 인장 약 50 MPa 대비 작음. 해치를 나사 4 로 닫으면 일부 회복 (계산 안 함)",
 "files": ["hatch.step", "parts/hatch_A.step", "parts/hatch_B.step", "parts/rail_nose1.step", "parts/rail_nose2.step", "parts/fus_cut_region.step", "mesh.npz",
           "top.png", "side.png", "iso.png", "closeup_latch.png", "compare_current.png", "compare_mugin.png", "notes.md"],
}
json.dump(m, open("metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(m["mass"], ensure_ascii=False), m["hatch"]["A"], m["hatch"]["B"])
