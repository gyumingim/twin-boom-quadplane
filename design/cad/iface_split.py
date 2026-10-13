"""iface_split.py — rev3 출력 조각 분할선 · 조각 목록 (모든 모듈이 같은 값을 읽는다)

소유: 통합 담당 (CLAUDE.md 4장). 모듈 담당은 읽기만 하고, 바꿀 것이 있으면 보고서로 요청한다.
기준: REQUIREMENTS rev3 (출력 240×240×240, 대각 배치 허용, 합친 중앙 조각), SHAPE.md R-C1·R-W5·R-T7, geom_2050.json.
모든 값은 geom(computeDesign) 에서 계산한다 — 숫자를 복사해 두지 않는다 (감사 v2 CAD N3).

좌표: x 코 끝 0 → 뒤 +, y 오른쪽 +, z 위 +, mm. 오른쪽(+y) 기준, 왼쪽은 y 부호 반대.

분할 (b 2050 값은 `python iface_split.py` 로 확인)
  동체 x  : 코 조각 [0 .. XC0] 을 ≤ 236 같은 길이로 / 합친 중앙 조각 [XC0 .. XC1] / 꼬리 조각 [XC1 .. L]
  합친 중앙 조각 = 동체 중앙 구간 + 날개 뿌리 (|y| ≤ STUB_FACE_Y, 혀 LT 가 더 나감), 시위 방향 = 출력 Z
  날개 y  : 중앙날개 C [YS .. 노드 안쪽 면 − 0.5] (좌우 1조각씩) / 노드블록 [yIn .. yOut] /
            바깥 날개 [yOut + 0.5 .. b/2] 를 ≤ 235 같은 길이로 (보조익 서보·바깥 스파 끝 ±15 피함)
  보조익 y: [y1 .. y2] 를 바깥 날개 분할선에서 자름 (힌지·서보 자리 일치)
  꼬리    : rev3.8 GV293식 (CR-T1): 수평판 [−YJ .. +YJ] (YJ = floor5(굽힘 끝 T2y − 15) = 270 @ b 2050) 을 C [−100 .. 100] / R / L 3조각,
            핀 + 굽힘 + 붐 포드 좌우 1조각씩 (핀 조각이 굽힘 끝에서 YJ 까지 토막을 가짐).
            승강타 = 가운데 0 에서 R/L 로 나뉘고 (서보 2, 봉 2, 키 없음), |y| ELEV_KEY_Y (215) 에서 안·바깥 조각 (토크 키). 방향타 좌우 1조각
            (rev3.7: YJ = yb − 0.25·c_h − 10, 수평판 ≤ 235 같은 길이, 승강타 = 수평판과 같은 분할)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

PRINT_MAX = 240.0          # REQUIREMENTS rev3: 240 × 240 × 240 (대각 배치 허용)
SEG_MAX = 235.0            # 설계용 조각 한 변 (여유 5)
WING_SEG_MAX = 235.0       # 날개 조각 날개폭 방향 (세워서 Z)
GAP_Y = 0.5                # 날개 조각 ↔ 노드블록 틈
TAIL_JOINT = 10.0          # (rev3.7) 굽힘 끝 → 수평판 이음 (mockup TQ_JOINT) — rev3.8 은 TAIL_JOINT_IN
TAIL_RC_K = 0.25           # (rev3.7 호환 이름) rev3.8 은 굽힘 반경을 g.tail.Rbend (computeDesign r5(0.22·c_h)) 에서 직접 읽음
TAIL_JOINT_IN = 15.0       # rev3.8: 핀 조각 토막 끝 = 굽힘 끝 T2y − 15 를 5 mm 로 내림 (평평한 돌출을 rev3.7 수준으로, 개념 v2 검토 A2)
STAB_C_HALF = 100.0        # rev3.8: 수평판 가운데 조각 C = |y| ≤ 100 (혀 포함 222 ≤ 240, 개념 v2 에서 서보 칸·혀·리브 간섭 0 확인 — b 2050)
ELEV_KEY_Y = 215.0         # rev3.8: 승강타 안·바깥 조각 나눔 |y| (토크 키, parts_tail KEY_L 그대로). 가운데 y 0 은 R/L 분리 (키 없음)
ELEV_KNUCKLE_Y = {"C": (40.0,), "RL": (125.0, 200.0, 250.0)}   # rev3.8 승강타 너클 |y| (C 조각 40, R/L 조각 125·200·250 — 홈 100~111 피함)
SERVO_KEEP = 27.0          # 보조익 서보 중심 ± (분할선 금지)
SPAR_END_KEEP = 15.0       # 바깥 스파 끝 ± (분할선 금지)


def _even(a: float, b: float, seg: float) -> list[float]:
    """[a, b] 를 seg 이하 같은 길이로 나눈 안쪽 분할선"""
    n = max(1, math.ceil((b - a) / seg - 1e-9))
    return [round(a + (b - a) * k / n, 1) for k in range(1, n)]


def _avoid(cuts: list[float], keep: list[tuple[float, float]], lo: float, hi: float, seg: float) -> list[float]:
    """분할선이 금지 구간에 들어가면 가까운 끝으로 옮김 (옮긴 뒤 조각 ≤ seg 확인)"""
    out = []
    for c in cuts:
        for a, b in keep:
            if a < c < b:
                c = a if c - a < b - c else b
        out.append(round(c, 1))
    edges = [lo, *out, hi]
    assert all(e1 - e0 <= seg + 1e-6 for e0, e1 in zip(edges, edges[1:])), f"조각 > {seg}: {edges}"
    return out


# ------------------------------------------------------------------ 동체 · 합친 중앙 조각
def centre_x(g) -> tuple[float, float]:
    import iface_wing_fus as IF
    return IF.centre_x(g)


def fus_cuts(g) -> list[float]:
    import iface_wing_fus as IF
    return IF.fus_cuts(g)


# ------------------------------------------------------------------ 날개
def wing_y(g) -> dict:
    """오른쪽 날개 y 구간 (왼쪽은 부호 반대)"""
    import iface_wing_fus as IF
    import iface_wing_node as WN
    yIn, yOut = WN.node_in_y(g), WN.node_face_y(g)
    half = float(g.wing.b) / 2
    o0 = yOut + GAP_Y
    keep = [(float(g.wing.ail.ym) - SERVO_KEEP, float(g.wing.ail.ym) + SERVO_KEEP),
            (float(g.spar.yEnd) - SPAR_END_KEEP, float(g.spar.yEnd) + SPAR_END_KEEP)]
    outer = _avoid(_even(o0, half, WING_SEG_MAX), keep, o0, half, WING_SEG_MAX)
    centre = (IF.YS, yIn - GAP_Y)
    assert centre[1] - centre[0] <= WING_SEG_MAX, f"중앙날개 조각 {centre[1] - centre[0]:.1f} > {WING_SEG_MAX}"
    return {"stub_face": IF.STUB_FACE_Y, "centre": centre, "node": (yIn, yOut), "outer": [o0, *outer, half], "outer_cuts": outer}


def aileron_y(g) -> list[float]:
    """보조익 [y1, (바깥 날개 분할선 중 보조익 안), y2]"""
    y1, y2 = float(g.wing.ail.y1), float(g.wing.ail.y2)
    cuts = [c for c in wing_y(g)["outer_cuts"] if y1 + 20 < c < y2 - 20]
    edges = [y1, *cuts, y2]
    assert all(b - a <= WING_SEG_MAX for a, b in zip(edges, edges[1:])), f"보조익 조각 > {WING_SEG_MAX}: {edges}"
    return edges


# ------------------------------------------------------------------ 꼬리
def _gv293(g) -> bool:
    return "T2" in g.tail and "cant" in g.tail


def tail_joint_y(g) -> float:
    """수평판 ↔ 핀 조각 (굽힘 끝 토막) 이음 |y|.
    rev3.8 (GV293식): floor5(T2y − TAIL_JOINT_IN) — b 2050: T2y 285.8 → 270. rev3.7: yb − 0.25·c_h − 10"""
    if _gv293(g):
        return 5.0 * math.floor((float(g.tail.T2[0]) - TAIL_JOINT_IN) / 5.0 + 1e-9)
    return float(g.wing.yb) - TAIL_RC_K * float(g.tail.ch) - TAIL_JOINT


def stab_cuts(g) -> list[float]:
    """수평판 조각 경계 |y| 목록 (양 끝 ±YJ 포함). rev3.8: [−YJ, −100, 100, YJ] = L / C / R (b 2050: [−270, −100, 100, 270])"""
    yj = tail_joint_y(g)
    if _gv293(g):
        assert yj - STAB_C_HALF <= SEG_MAX and 2 * STAB_C_HALF <= SEG_MAX, f"수평판 조각 > {SEG_MAX}: yj {yj}"
        return [-yj, -STAB_C_HALF, STAB_C_HALF, yj]
    return [-yj, *_even(-yj, yj, SEG_MAX), yj]


def elev_cuts(g) -> list[float]:
    """rev3.8 승강타 나눔 y: 0 = R/L 분리 (서보 2·봉 2, 키 없음), ±ELEV_KEY_Y = 안·바깥 조각 (토크 키). 끝 = ±(T2y − 2)"""
    import iface_tail as IT
    ye = IT.dims(g)["elev_half_span"]
    assert ELEV_KEY_Y < ye - 20, f"승강타 키 y {ELEV_KEY_Y} 가 끝 {ye} 에 너무 가까움"
    return [-ye, -ELEV_KEY_Y, 0.0, ELEV_KEY_Y, ye]


def _part_list_rev37(g) -> list[dict]:
    """(rev3.7 이전 목록 — rev3.8 4단계에서 이름을 바꿔 part_list 가 새 목록을 돌려줌. 이 함수는 rev3.8 목록의 바탕으로만 씀)
    rev3.1 출력 조각 목록 (이름 · 담당 모듈 · 분할 방향 길이 mm · 출력 방식). 이름은 rev3 manifest 와 맞춤 (+ rev3.1 새 파트).
    실제 출력 크기 판정은 cadlib.export_part 의 fits_bed. 방식: cadlib.LIGHT_RULES 키."""
    W, F = g.wing, g.fus
    x0, _ = centre_x(g)
    fc = fus_cuts(g)
    wy = wing_y(g)
    rows = []
    edges = [0.0, *fc, float(F.L)]
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        name = "fus_centre" if abs(a - x0) < 1e-6 else (f"fus_nose_{i + 1}" if b <= x0 + 1e-6 else "fus_tail")
        rows.append({"name": name, "module": "fuselage", "len": round(b - a, 1), "axis": "x", "rule": "fuselage_shell"})
    rows += [{"name": "fus_hatch", "module": "fuselage", "len": None, "axis": "x", "rule": "fuselage_shell", "note": "fus_common.hatch_span(g)"},
             {"name": "fus_firewall", "module": "fuselage", "len": None, "axis": "-", "rule": "block", "note": "fus_common.firewall_pattern(g)"},
             {"name": "fus_fc_plate", "module": "fuselage", "len": None, "axis": "-", "rule": "block", "note": "rev3 동체 D7 (배터리 받침은 중앙 조각 일체 → fus_bat_tray 없음)"}]
    rows += [{"name": "fus_coupler_x207", "module": "fuselage", "len": None, "axis": "x", "rule": "block",
              "note": "x 207 U 커플러 링 (CR-J1 2026-10-10, 옛 이음판 R·L·B 3장 대신)"}]
    a_ = aileron_y(g)
    for sd in ("R", "L"):
        rows.append({"name": f"wing_C{sd}", "module": "wing", "len": round(wy["centre"][1] - wy["centre"][0], 1), "axis": "y", "rule": "wing_panel"})
        rows.append({"name": f"wing_N{sd}", "module": "wing", "len": round(wy["node"][1] - wy["node"][0], 1), "axis": "y", "rule": "wing_panel",
                     "note": "rev3.1 새 조각: 노드 구간 날개 (클램프 창 2개, iface_wing_node.node_clamps)"})
        o = wy["outer"]
        for k, (a, b) in enumerate(zip(o, o[1:])):
            rows.append({"name": f"wing_O{sd}{k + 1}", "module": "wing", "len": round(b - a, 1), "axis": "y", "rule": "wing_panel"})
        for k, (a, b) in enumerate(zip(a_, a_[1:])):
            rows.append({"name": f"ail_{sd}{k + 1}", "module": "wing", "len": round(b - a, 1), "axis": "y", "rule": "aileron"})
        rows.append({"name": f"servo_cover_{sd}", "module": "wing", "len": None, "axis": "-", "rule": "block"})
        for kind in ("main", "rear"):
            rows.append({"name": f"node_clamp_{kind}_{sd}", "module": "nodes", "len": None, "axis": "-", "rule": "block",
                         "note": "rev3.1 클램프 (붐 위 반쪽 + 소켓/관통), iface_wing_node.node_clamps"})
            rows.append({"name": f"node_cap_{kind}_{sd}", "module": "nodes", "len": None, "axis": "-", "rule": "block", "note": "붐 아래 반쪽 캡 (M3×20)"})
        for k in ("in", "out"):   # rev3.1 노드 담당 e8f1aed: 75 mm 부싱 → 양 끝 15 mm 고리 2개
            rows.append({"name": f"node_spar_ring_{k}_{sd}", "module": "nodes", "len": 15.0, "axis": "y", "rule": "block",
                         "note": "바깥 스파 겹침 고리 Ø22.9/Ø18.3 × 15, 채움 100 % [확인 필요 R2: 스파 겹침 이음]"})
        rows.append({"name": f"node_boom_nose_{sd}", "module": "nodes", "len": None, "axis": "-", "rule": "block"})
        rows.append({"name": f"tail_fin_{sd}", "module": "tail", "len": None, "axis": "z", "rule": "tail_surface", "note": "핀 + 굽힘 + 붐 포드 (iface_tail.fin_piece_box)"})
        rows.append({"name": f"tail_rudder_{sd}", "module": "tail", "len": None, "axis": "z", "rule": "control_surface"})
        rows.append({"name": f"tail_boom_plug_{sd}", "module": "tail", "len": None, "axis": "x", "rule": "block"})
        rows.append({"name": f"tail_servo_cover_{sd}", "module": "tail", "len": None, "axis": "-", "rule": "block"})
        rows.append({"name": f"tail_rod_cap_{sd}", "module": "tail", "len": None, "axis": "-", "rule": "block"})
        rows.append({"name": f"horn_ail_{sd}", "module": "small", "len": None, "axis": "-", "rule": "block", "note": "노출 혼 (iface_ctrl.horn_sites)"})
        rows.append({"name": f"horn_rud_{sd}", "module": "small", "len": None, "axis": "-", "rule": "block", "note": "노출 혼"})
    rows.append({"name": "horn_ele", "module": "small", "len": None, "axis": "-", "rule": "block", "note": "노출 혼 (가운데 1개)"})
    rows.append({"name": "tail_servo_cover_E", "module": "tail", "len": None, "axis": "-", "rule": "block"})
    for k in ("front", "rear"):
        rows.append({"name": f"gear_arch_{k}_C", "module": "small", "len": None, "axis": "-", "rule": "gear", "note": "PLA 착륙장치 아치 (iface_gear.gear_bolts M3×20 ×4)"})
        for sd in ("R", "L"):
            rows.append({"name": f"gear_leg_{k}_{sd}", "module": "small", "len": None, "axis": "-", "rule": "gear"})
    sc = stab_cuts(g)
    for k, (a, b) in enumerate(zip(sc, sc[1:])):
        rows.append({"name": f"tail_stab_{k + 1}", "module": "tail", "len": round(b - a, 1), "axis": "y", "rule": "tail_surface"})
        rows.append({"name": f"tail_elev_{k + 1}", "module": "tail", "len": round(b - a, 1), "axis": "y", "rule": "control_surface"})
    for r in rows:
        r["ok"] = r["len"] is None or r["len"] <= PRINT_MAX
    rows.append({"name": "_wing_chord", "module": "wing", "len": round(float(W.cr), 1), "axis": "x (세워 출력 = Z)",
                 "note": "합친 중앙 조각 시위 ≤ 240 (REQUIREMENTS rev3)", "ok": float(W.cr) <= PRINT_MAX})
    return rows


def part_list(g) -> list[dict]:
    """rev3.8 출력 조각 목록 (계획서 A-4 — 4단계 통합 빌드 커밋에서 이름 바꿈: 옛 part_list 는 _part_list_rev37).
    꼬리 21조각 (C/R/L 수평판, 승강타 안·바깥 R/L, 서보 덮개 ER/EL/R/L, 마개 2종), 해치 A·B (CR-H1), 동체 x 207 접착 띠 (CR-B1, U 커플러 링 대신),
    승강타 혼 R/L. 걸쇠는 구입품이라 출력 목록에 없음 (fus_common.latch_sites). 전자장비 받침 이름은 동체 담당 제안 (3b)."""
    # 4단계 (동체 담당 보고 a8dfa69 요청 2): FC 판 없음 (CR-E1 폰 + STM32), 전자장비 받침은 코 2 일체 출력 → 따로 된 파트 없음
    drop = {"fus_hatch", "fus_coupler_x207", "horn_ele", "tail_servo_cover_E", "fus_fc_plate"}
    rows = [dict(r) for r in _part_list_rev37(g) if r["name"] not in drop and not r["name"].startswith(("tail_stab_", "tail_elev_", "tail_servo_cover_"))]
    import fus_common as FC
    for nm, a, b in FC.hatch_panels(g):
        rows.append({"name": f"fus_hatch_{nm}", "module": "fuselage", "len": round(b - a, 1), "axis": "x", "rule": "fuselage_shell",
                     "note": f"rev3.8 넓은 해치 {nm} (x {a:.1f}~{b:.1f}, 옆 이음선 z {FC.hatch_seam_z(g):g}, CR-H1)"})
    rows.append({"name": "fus_bond_band_x207", "module": "fuselage", "len": round(2 * FC.BOND_L, 1), "axis": "x", "rule": "fuselage_shell",
                 "note": "rev3.8 x 207 접착 띠 (U, 윗끝 z 18.25, CR-B1 — 옛 fus_coupler_x207)"})
    sc = stab_cuts(g)
    for nm, (a, b) in zip(("L", "C", "R"), zip(sc, sc[1:])):
        rows.append({"name": f"tail_stab_{nm}", "module": "tail", "len": round(b - a, 1), "axis": "y", "rule": "tail_surface"})
    ec = elev_cuts(g)
    for sd in ("R", "L"):
        rows.append({"name": f"tail_elev_in_{sd}", "module": "tail", "len": round(ELEV_KEY_Y, 1), "axis": "y", "rule": "control_surface",
                     "note": "가운데 y 0 ~ 215 (가운데 끝 막힘, 봉 반쪽 D컷)"})
        rows.append({"name": f"tail_elev_out_{sd}", "module": "tail", "len": round(ec[-1] - ELEV_KEY_Y, 1), "axis": "y", "rule": "control_surface"})
        rows.append({"name": f"tail_servo_cover_E{sd}", "module": "tail", "len": None, "axis": "-", "rule": "block", "note": "승강타 서보 덮개 (y ±154)"})
        rows.append({"name": f"tail_servo_cover_{sd}", "module": "tail", "len": None, "axis": "-", "rule": "block", "note": "방향타 서보 덮개"})
        rows.append({"name": f"tail_rod_cap2_{sd}", "module": "tail", "len": None, "axis": "-", "rule": "block", "note": "방향타 봉 출구 마개 (핀 스파 마개와 따로)"})
        rows.append({"name": f"horn_ele_{sd}", "module": "small", "len": None, "axis": "-", "rule": "block", "note": "노출 혼 (승강타 반쪽마다 1, y ±154)"})
    for r in rows:
        r["ok"] = r.get("len") is None or r["len"] <= PRINT_MAX
    return rows


part_list_rev38 = part_list   # 2단계 이름 (tools/rev38_expect 문서가 가리킴)


def tail_piece_names_rev38() -> list[str]:
    """rev3.8 꼬리 21조각 이름 (계획서 A-4)"""
    out = [f"tail_stab_{k}" for k in ("C", "R", "L")]
    for sd in ("R", "L"):
        out += [f"tail_elev_in_{sd}", f"tail_elev_out_{sd}", f"tail_fin_{sd}", f"tail_rudder_{sd}", f"tail_boom_plug_{sd}",
                f"tail_servo_cover_E{sd}", f"tail_servo_cover_{sd}", f"tail_rod_cap_{sd}", f"tail_rod_cap2_{sd}"]
    return out


def summary(g) -> dict:
    return {"centre_x": centre_x(g), "fus_cuts": fus_cuts(g), "wing_y": wing_y(g), "aileron_y": aileron_y(g),
            "tail_joint_y": tail_joint_y(g), "stab_cuts": stab_cuts(g), "parts": part_list(g)}


if __name__ == "__main__":
    import json
    import geom
    print(json.dumps(summary(geom.load()), indent=1, ensure_ascii=False, default=float))
