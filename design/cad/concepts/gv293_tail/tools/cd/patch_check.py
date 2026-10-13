from pathlib import Path

p = Path(__file__).resolve().parent.parent / "check.py"
s = p.read_text(encoding="utf-8")


def rep(a, b):
    global s
    assert a in s, a[:70]
    s = s.replace(a, b)


s = s.replace("elev_rod_D3_x2", "elev_rod_D3_total")
rep('''    "pusher_wake_ok": z_under_min >= wake_need,
}''', '''    "pusher_wake_ok": z_under_min >= wake_need,
    "pusher_wake_margin_at_stab_LE": round(z_under_min - wake_need, 1),
    "pusher_wake_6deg_plus20_at_stab_TE": round(PU["z"] + PU["R"] + 20 + (P.xs + P.ch - PU["x"]) * math.tan(math.radians(6)), 1),
    "pusher_wake_note": "지금 설계와 같은 정의(수평판 LE 에서 평가)라 여유는 작다. 수평판 TE 에서 재면 6°+20 선이 아랫면보다 위 — 지금 꼬리도 같음 (개선 아님, 퇴보 아님)",
}''')
rep('''M["tail_volume"]["elev_power_ratio_est"] = round(e_new / e_cur, 3)''', '''M["tail_volume"]["elev_power_ratio_est"] = round(e_new / e_cur, 3)
M["tail_volume"]["elev_power_ratio_by_frac_est"] = {
    f"{f:.2f}": round(f * ch * 2 * (P.y_elev_end - 0.5) / 1e4 * tau(f) * lh / e_cur, 3) for f in (0.22, 0.25, 0.30)}
# 방향타 (검토 A4): 면적 × τ(비율) × l_v × cos(기울기) — 지금 방향타 비율 48/132.5 = 0.36 (핀 가운데 높이)
RUD_FRAC_CUR = 48.0 / 132.5
rud_cur = M["tail_volume"]["rud_area_dm2_each"]["current"] * tau(RUD_FRAC_CUR) * cur_g["lv"]
rud_h = (P.rud_z1 - P.rud_z0) / math.cos(P.a)
c160 = P.x_te(160) - P.x_le(160)
M["tail_volume"]["rud_power_ratio_by_frac_est"] = {
    f"{f:.2f}": {"area_dm2_each": round(rud_h * f * c160 / 1e4, 3),
                 "ratio": round(rud_h * f * c160 / 1e4 * tau(f) * lv * math.cos(P.a) / rud_cur, 3)} for f in (0.20, 0.25, 0.30)}
M["tail_volume"]["rud_power_ratio_est"] = M["tail_volume"]["rud_power_ratio_by_frac_est"][f"{P.rud_frac:.2f}"]["ratio"]
M["tail_volume"]["control_power_def"] = ("면적 × τ(조종면 시위비) × 꼬리 팔 (방향타는 × cos15). τ(f) = 1 − (1 − f)^1.6 거친 근사 (얇은 날개 이론 비슷). "
                                         "지금: 승강타 0.30, 방향타 0.36. 추정 — AVL 로 확인")''')
rep('''# ---------------------------------------------------------------- 꼬리 용적''', '''# ---------------------------------------------------------------- 출력성: 핀 조각 아래 향 면 (검토 A2, z 위로 세워 출력)
def overhang(t, zmin=150.0):
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    vol = float(np.einsum("ij,ij->i", t[:, 0], n).sum() / 6)
    if vol < 0:
        n = -n
    a = np.linalg.norm(n, axis=1) / 2
    nz = n[:, 2] / np.maximum(2 * a, 1e-12)
    c = t.mean(1)
    up = c[:, 2] > zmin
    o45 = up & (nz < -math.cos(math.radians(45)))
    flat = up & (nz < -math.cos(math.radians(15)))
    yy = np.abs(c[flat, 1])
    return {"area_over45_cm2": round(float(a[o45].sum()) / 100, 1), "area_flat15_cm2": round(float(a[flat].sum()) / 100, 1),
            "flat15_abs_y_range": [round(float(yy.min()), 1), round(float(yy.max()), 1)] if len(yy) else None,
            "flat15_z_range": [round(float(c[flat, 2].min()), 1), round(float(c[flat, 2].max()), 1)] if len(yy) else None}


oh_new = overhang(mesh["tail_fin_R"])
oh_cur = overhang(R.load_cache(["tail_fin_R.npz"]))
fin_bottom = float(mesh["tail_fin_R"].reshape(-1, 3)[:, 2].min())
M["printability_fin"] = {
    "new": oh_new, "current": oh_cur, "fin_print_bottom_z": round(fin_bottom, 1),
    "stub_flat_len_y": round(P.T2[0] - P.y_j, 1), "stub_flat_len_y_prev_concept": round(P.T2[0] - 215.0, 1),
    "stub_height_above_bed": round(P.zm - P.t / 2 - fin_bottom, 1),
    "note": "z 위로 세워 출력할 때 높이 150 위에서 아래를 보는 면. over45 = 서포트 필요 (45° 넘음), flat15 = 거의 수평 (15° 안). "
            "굽힘 안쪽 아랫면은 지금 꼬리도 같은 R 30 굽힘이라 비슷. v2 는 수평판 토막을 70 → 16 mm 로 줄임",
}

# ---------------------------------------------------------------- 꼬리 용적''')
rep('''        q = Vector(s["pos"][0] + 4.0, s["pos"][1], s["pos"][2] + 1.5)
        if not part.is_inside(q) and not s["id"].startswith("tail_pod"):
            note.append("확인: 카운터보어 옆 4 mm 에 살 없음")''', '''        q = Vector(s["pos"][0] + 4.0, s["pos"][1], s["pos"][2] + 1.5)
        if not part.is_inside(q) and not s["id"].startswith("tail_pod"):
            note.append("확인: 카운터보어 옆 4 mm 에 살 없음")
        if "tongue_top_z" in s:   # 머리 받침 (카운터보어 바닥 위, 구멍 Ø3.4 와 Ø6 사이) 에 살이 있어야
            if not part.is_inside(Vector(s["pos"][0] + 2.4, s["pos"][1], s["seat_z"] + 0.6)):
                ok = False; note.append("머리 받침에 살 없음")
    ip = parts.get(s["insert_part"])
    if ip is not None and "tongue_top_z" in s:
        if not ip.is_inside(Vector(s["pos"][0] + 3.2, s["pos"][1], s["tip_z"] - 1.0)):
            ok = False; note.append("인서트 둘레 살 없음")
        if ip.is_inside(Vector(s["pos"][0], s["pos"][1], s["tip_z"] - 1.0)):
            ok = False; note.append("인서트 구멍 없음")
    if "reach_into_insert_part" in s and s["reach_into_insert_part"] < 6.5:
        ok = False; note.append(f"물림 {s['reach_into_insert_part']:.2f} < 6.5 (지금 규칙 6.65)")''')
rep('''    sc_out.append({"id": s["id"], "len": s["len"], "pos": [round(x, 1) for x in s["pos"]], "dir": s["dir"],
                   "head_part": s["head_part"], "insert_part": s["insert_part"], "ok": ok, "note": "; ".join(note)})''',
    '''    e = {"id": s["id"], "len": s["len"], "pos": [round(x, 1) for x in s["pos"]], "dir": s["dir"],
         "head_part": s["head_part"], "insert_part": s["insert_part"], "ok": ok, "note": "; ".join(note)}
    for k in ("seat_z", "tongue_top_z", "tip_z", "reach_into_insert_part", "insert_top_z", "skin_above_insert", "upper_surface_z"):
        if k in s:
            e[k] = round(s[k], 2)
    sc_out.append(e)''')
rep('''               "deferred": "덮개 4·봉 마개 4 의 M3×8 (lobe 두께 4.4) 와 조종면 혼 나사는 지금 parts_tail 코드 그대로 쓸 예정 — 개념 모델엔 위치만"}''',
    '''               "scope": "점검한 나사 = 수평판 이음 M3×8 8개 (C↔R, C↔L, R↔핀 R, L↔핀 L 이음마다 혀 2개) + 포드 M3×12 4개. 덮개·마개·혼 나사는 모델에 없음 (점검 안 함)",
               "rule": "지금 parts_tail.lap_joint 와 같음: 카운터보어 Ø6.0 × 3.2 → 받침 1.2 → 홈 틈 0.15 → 인서트 Ø4.2 × 6.7, 물림 6.65",
               "deferred": "덮개 4·봉 마개 4 의 M3×8 (lobe 두께 4.4) 와 조종면 혼 나사는 지금 parts_tail 코드 그대로 쓸 예정 — 개념 모델엔 없음. "
                           "마개가 2 → 4 개로 느는 lobe 자리 (기운 핀 굽힘 윗면) 는 확인 안 됨",
               "pod_note": "포드 카운터보어 Ø6.0 × 3.2 가 포드 벽 3.0 을 다 뚫어 머리가 카본 붐 겉면에 닿음 — 지금 꼬리 STEP 도 같음 (기존 사항, 통합 담당에 알림)"}''')
rep('''    "servo_delta": "+1 승강타 서보 (9~13 g 급, 지금 1 → 2개) + 배선",''', '''    "servo_delta": "+1 승강타 서보 (9~13 g 급, 지금 1 → 2개) + 배선 약 2~3 g (추정)",''')
rep('''M["mass_est"]["cg_shift_x_mm_est"] = round(dmom / 8324.5, 1)''', '''M["mass_est"]["cg_shift_x_mm_est"] = round(dmom / 8324.5, 1)
_dp, _dc = M["mass_est"]["printed_delta_g"], M["mass_est"]["carbon_delta_g"]
M["mass_est"]["tail_total_delta_g_est"] = [round(_dp + _dc + 9 + 2, 1), round(_dp + _dc + 13 + 3, 1)]
M["mass_est"]["tail_total_note"] = "출력물 Δ + 카본 Δ + 승강타 서보 1개 (9~13 g) + 배선 (2~3 g). 모두 추정 — 가벼워지지 않음"''')
rep('''soft.append("CG 약 +%.1f mm 뒤로 (추정, 꼬리 무게중심 이동 + 서보 1개)" % me["cg_shift_x_mm_est"])''', '''if M["tail_volume"]["rud_power_ratio_est"] < 0.8:
    soft.append(f"방향타 조종력 (면적×효율×팔×cos15) 지금의 약 {M['tail_volume']['rud_power_ratio_est']:.2f} 배 (추정) — 방향타 면적 "
                f"{M['tail_volume']['rud_area_dm2_each']['new']:.3f} vs 지금 {M['tail_volume']['rud_area_dm2_each']['current']:.3f} dm² (개당), "
                f"GV293 비율 0.20 을 따른 결과. [확인 필요] rudFrac 0.20 / 0.30")
soft.append("꼬리 전체 무게 (출력물 + 카본 + 서보 1개 + 배선) 약 %+.0f ~ %+.0f g (추정)" % tuple(me["tail_total_delta_g_est"]))
soft.append("CG 약 +%.1f mm 뒤로 (추정, 꼬리 무게중심 이동 + 서보 1개)" % me["cg_shift_x_mm_est"])''')
rep('''"나사 M3×8/12/20, 겉면 카운터보어에서 일직선, 끝이 겉면 안",''', '''"나사 M3×8/12/20, 겉면 카운터보어에서 일직선, 끝이 겉면 안, 이음 물림 ≥ 6.5, 받침·인서트 둘레 살",''')
p.write_text(s, encoding="utf-8")
print("ok")
