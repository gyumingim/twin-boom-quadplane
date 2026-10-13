# v2 지표 (검토 check.md 반영). 입력: build_out.json, old_extras.json, net_vol.json, skin_slices.json, check_motion.json, stiffness.json
import json, time, math
import sys; sys.stdout.reconfigure(encoding="utf-8")
L = lambda f: json.load(open(f, encoding="utf-8"))
b, st, old, nv, sk, ck = L("build_out.json"), L("stiffness.json"), L("old_extras.json"), L("net_vol.json"), L("skin_slices.json"), L("check_motion.json")
P, V, VD, bb = b["P"], b["V_mm3"], b["V_detail"], b["bbox"]; rho = 1.24e-3
xr, zs = P["x_rear"], P["z_seam"]
GATE, NOW = 2660.0, 2658.7

# ---- 무게 (검토 2): 모든 부피 = GK 1e-5 (OCC 메시·단면 적분과 교차 확인). 동체 쪽 덧붙임은 외피 안쪽면 안 몫 (순 증가분)
o1, o2 = old["fus_nose_1_detail"], old["fus_nose_2_detail"]
T_ = dict(
    new_hatches=VD["hatch_A"]["gk5"] + VD["hatch_B"]["gk5"],
    new_rails_net=nv["rail_nose1"]["inside_skin"] + nv["rail_nose2"]["inside_skin"],
    ring_raise=VD["ring_raise"]["gk5"],
    old_hatch=old["old_hatch"]["gk5"],
    old_lip_net=o1[0]["net_inside_skin"] + o2[0]["net_inside_skin"],
    old_pads_net=sum(q["net_inside_skin"] for q in o1[1:] + o2[1:]),
    skin_shift=VD["skin_new_opening"]["gk5"] - VD["skin_old_opening"]["gk5"],
)
d = T_["new_hatches"] + T_["new_rails_net"] + T_["ring_raise"] - T_["old_hatch"] - T_["old_lip_net"] - T_["old_pads_net"] - T_["skin_shift"]
# 비교: 덧붙임을 겉 부피 그대로 (외피 겹침 포함) 셌을 때
d_gross = (T_["new_hatches"] + V["rail_nose1"] + V["rail_nose2"] + T_["ring_raise"] - T_["old_hatch"] - o1[0]["gk5"] - o2[0]["gk5"]
           - sum(q["gk5"] for q in o1[1:] + o2[1:]) - T_["skin_shift"])
w_in = 75 - 0.45
sw = ck["open_A"]["interference_mm3"]
# 국부 좌굴 (검토 6, 추정): 평판 σcr = k π² E / (12 (1 − ν²)) (t / b)², k 4 (네 변 단순 지지), E 3500, ν 0.35, t 0.45
def scr(bw, k=4.0, E=3500.0, nu=0.35, t=0.45):
    return k * math.pi ** 2 * E / (12 * (1 - nu ** 2)) * (t / bw) ** 2
m = {
 "made": time.strftime("%Y-%m-%d %H:%M"), "version": "v2 (검토 check.md 반영; v1 = v1/metrics.json)",
 "inputs": "geom b=2050 (geom_2050.json), parts_fus_shell.Oml (NURBS), build_concept.py P (v2), cache/fus_*.npz (rev3.7a, 렌더만)",
 "hatch": {
  "panels": 2, "why_two": "Mugin 은 1장이지만 길이 377 > 출력 240 → 코 분할선 x 207.1 에서 2장 (U 커플러 링 위). R-C6 예외 필요 (rules 참고)",
  "x_range": [round(bb["hatch_A"][0], 1), xr], "length_mm": round(xr - bb["hatch_A"][0], 1), "length_ratio": round((xr - bb["hatch_A"][0]) / 765, 3),
  "mugin_ratio_measured": [0.43, 0.58], "rear_gap_to_wing_LE_mm": 415 - xr, "mugin_rear_gap_mm": [25, 70], "seam_z": zs,
  "A": {"x": [bb["hatch_A"][0], bb["hatch_A"][3]], "bbox_mm": [round(bb["hatch_A"][3] - bb["hatch_A"][0], 1), round(bb["hatch_A"][4] - bb["hatch_A"][1], 1), round(bb["hatch_A"][5] - bb["hatch_A"][2], 1)],
        "vol_cm3": round(VD["hatch_A"]["gk5"] / 1e3, 2), "mass_g": round(VD["hatch_A"]["gk5"] * rho, 1),
        "fix": f"앞 혀 (x {P['tongue_x'][0]:g}–{P['tongue_x'][1]:g}, 두께 {P['tongue_t']:g}) → 기수 끝 지붕 덧판 밑 (나사 없음) + 뒤 M3×8 2 (x {P['scr_x_A']:.1f}, 옆면)"},
  "B": {"x": [bb["hatch_B"][0], bb["hatch_B"][3]], "bbox_mm": [round(bb["hatch_B"][3] - bb["hatch_B"][0], 1), round(bb["hatch_B"][4] - bb["hatch_B"][1], 1), round(bb["hatch_B"][5] - bb["hatch_B"][2], 1)],
        "vol_cm3": round(VD["hatch_B"]["gk5"] / 1e3, 2), "mass_g": round(VD["hatch_B"]["gk5"] * rho, 1),
        "fix": f"앞 혀 12 → A 뒤끝 아래 (A 뒤 리브 + 누름 띠 x {P['ridge_x'][0]:g}·{P['ridge_x'][1]:g} 가 0.1 틈으로 누름) + 뒤 M3×8 2 (x {P['scr_x_B']:g}, 옆면)"},
  "screws": "M3×8 4 (지금과 같은 수), 옆면 겉면 법선으로 곧게, 머리 카운터보어 플러시, 인서트 4. 접착 없음, 자석·구입 걸쇠 없음",
 },
 "open_close": {
  "order": "열기: A 나사 2 풀기 → A 뒤를 들어 (≤ 8°) 기수 지붕 둘레로 돌림 → 뒤로 약 6 mm 밀어 혀 빼기 → B 나사 2 풀고 곧게 들기. 닫기는 반대 (B 먼저)",
  "pivot": "기수 끝 지붕 덧판 뒤 모서리 (x 12.6) ↔ A 혀 윗면 접점 = 이음선 맨 앞 (x 12.75) 바로 앞 → 축 앞에 이음선 없음 (혀만)",
  "sweep_deg": ck["open_A"]["deg"], "sweep_interference_mm3": sw,
  "slide_back_at_8deg_mm": ck["open_A"]["slide_back_at_8deg_mm"], "slide_interference_mm3": ck["open_A"]["slide_interference_mm3"],
  "lift_B_interference_mm3": ck["lift_B_interference_mm3"],
  "closed_interference_mm3": ck["closed_interference_mm3"], "closed_min_gap_mm": ck["closed_min_gap_mm"],
  "method": "측정 (CAD 메시 불리언, check_motion.py). '혀 끝 아래' 축은 혀 윗면이 지붕을 뚫어야 하는 축이라 실제로는 생기지 않음 — 비교용",
 },
 "print": {
  "orientation": "해치 A·B: x 를 세워 뒤끝을 베드에 (위 = −x), 높이 ≤ 195. 바닥 접촉은 뒤끝 0.45 외피 테두리 + 띠뿐 (A 106 mm², B 107 mm²) → 브림 8 mm 이상 명시",
  "overhang_mm2_(>45°)": ck["overhang_mm2"],
  "note": "측정 (메시 법선, 아래쪽 45° 넘는 면). v1 의 세로판 (24×20 수평 아랫면) 과 코 걸이 블록 아랫면은 없앰. 리브는 45° 기울임 (깊이 0.5 마다 0.5 계단) — 계단 0.5 의 수평 면이 '리브' 면적으로 잡히지만 한 계단 0.5 mm 라 서포트 불필요 (추정). 나사 패드 Ø11 원통 아래쪽은 짧은 아치 (서포트 불필요 추정, 슬라이서 확인)",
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
  "nose_space": f"기수 끝 x {P['tongue_x'][0]:g}–13 안쪽 (z ≈ 9–18) 에 A 혀가 들어감 → 그 자리에 다른 부품 (피토·카메라 등) 금지 [확인 필요]",
 },
 "mass": {
  "rho_g_cm3": 1.24, "method": "부피 GK 1e-5 (accvol.gk) — v1 의 GK 1e-3 은 B 를 25.15 로 적게 셈. 외피 이동량은 단면 적분으로, 해치·레일은 면 방향 지킨 OCC 메시로 교차 확인 (차이 ≤ 0.5 %)",
  "terms_cm3": {k: round(v / 1e3, 2) for k, v in T_.items()},
  "new_hatches_g": round(T_["new_hatches"] * rho, 1), "new_rails_net_g": round(T_["new_rails_net"] * rho, 1), "ring_raise_g": round(T_["ring_raise"] * rho, 2),
  "removed_old_hatch_g": round(T_["old_hatch"] * rho, 1), "removed_old_lip_net_g": round(T_["old_lip_net"] * rho, 1), "removed_old_pads_net_g": round(T_["old_pads_net"] * rho, 1),
  "fuselage_skin_moved_to_hatch_g": round(T_["skin_shift"] * rho, 1),
  "rails_breakdown_cm3_gross": {k: round(V[k] / 1e3, 2) for k in ("shelf", "doubler", "lip", "rear_flange", "nose_catch", "bosses")},
  "a_tongue_cm3": round(V["a_tongue"] / 1e3, 2),
  "delta_printed_g": round(d * rho, 1), "delta_if_gross_volumes_g": round(d_gross * rho, 1),
  "printed_after_g_est": round(NOW + d * rho, 1), "gate_g": GATE, "margin_to_gate_g": round(GATE - NOW - d * rho, 1),
  "note": ("추정 (100 % 밀도 PLA). 옛 패드는 v1 에서 겉 부피 4.9 cm³ (상한) 로 빼서 Δ 를 적게 냈음 — 외피 안 순 몫은 3.2–3.3 cm³. "
           "v2 첫 빌드 (턱 5, 세움턱 전체 길이) 는 Δ ≈ +5.0 g 로 관문을 넘어 턱 3.5 · 세움턱 30 mm 토막 4개/쪽으로 줄였음. 링은 100 % 로 셈 (실제 light 라 더 가벼움). CAD 반영 뒤 mass_cg.py 로 다시 재야 함"),
 },
 "stiffness_est": st,
 "loads_and_buckling_est": {
  "now": "강성 계산의 하중은 배터리 4 g 착지 모멘트뿐 (지금 다리는 붐에 있음)",
  "after_CR_L3": "CR-L3 (동체 아래 카본 U 다리) 이면 착지 하중이 동체 바닥으로 들어옴 → x 300 EI 감소와 x 120 열린 단면 (GJ ≈ 0) 이 실제 하중 경로가 됨 → CR-F2·L3 반영 뒤 다시 계산 + FEA",
  "panel_buckling_MPa": {"b60_flat": round(scr(60), 2), "b40_flat": round(scr(40), 2), "b30_flat": round(scr(30), 2)},
  "note": "추정: 0.45 평판 (네 변 단순 지지). 배터리 4 g 굽힘 응력 3.8–3.9 MPa 보다 훨씬 낮음 → 압축 쪽 외피는 강도보다 국부 좌굴이 먼저 (곡면·레일·리브가 있으면 더 높지만 계산 안 함)",
 },
 "rules": {
  "R-C6": f"SHAPE.md R-C6 · fus_common.JOINT_KEEPOUT (분할선 ±20 안에 패드·해치 끝·기어 자리 금지) 에 걸림: A·B 경계 = 분할선 x {P['x_split']:.1f}. CR-H1 에 'R-C6 예외: 해치 경계 = 코 분할선 (U 커플러 링이 받침)' 명시 + 사용자 승인 필요. A 나사는 x {P['scr_x_A']:.1f} (분할선에서 {P['x_split'] - P['scr_x_A']:.1f}) 로 금지 구역 밖",
  "prior_user_decision": "CHANGE_REQUESTS.md 52행 (2026-10-05): '해치는 자석 대신 나사(인서트) 고정 — 100 % PLA 지시'. 이 개념은 그 결정대로 나사만 씀. 걸쇠·자석 대안을 CR 로 올리면 이 결정을 함께 인용",
  "pending_CR": "CR-F2 (GV500식 동체) · CR-L3 (동체 아래 카본 U 다리) 대기 중 → 동체 외형이 바뀌면 이음선 z 20, 레일, 부피, 열기 궤적을 모두 다시 냄. CR-H1 은 그 뒤에",
 },
 "files": ["hatch.step", "parts/hatch_A.step", "parts/hatch_B.step", "parts/rail_nose1.step", "parts/rail_nose2.step", "parts/fus_cut_region.step", "mesh.npz", "check_mesh.npz",
           "check_motion.json", "net_vol.json", "skin_slices.json", "old_extras.json",
           "top.png", "side.png", "iso.png", "closeup_latch.png", "open_motion.png", "compare_current.png", "compare_mugin.png", "notes.md"],
}
json.dump(m, open("metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(m["mass"], ensure_ascii=False, indent=1)); print(m["hatch"]["A"]); print(m["hatch"]["B"])
