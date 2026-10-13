"""iface_boom.py — 카본 붐 드릴 구멍 목록 · 드릴 지그 · 노드 클램프 틈 시편 (노드 클램프 개선 N1·N2, 2026-10-07)

소유: 통합 담당. 읽는 쪽:
  * 노드 담당 (parts_nodes.py): 앞끝 마개 구멍 x (BOOM_NOSE_HOLE_FROM_END), 주 캡 회전 방지 핀 (iface_wing_node.anti_rot_pin),
    틈 시편 3종 (coupon_set) → design/cad/out_tools/ (기체 출력 목록·무게 계산에 넣지 않음).
  * 소품 담당 (parts_small.py): 드릴 지그 + 붐 받침 (drill_jig) → design/cad/out_tools/.
  * 꼬리 담당 (parts_tail.py): 포드 구멍은 iface_tail.pod_screws 그대로 (이 파일은 읽기만).
  * 조립 설명서: drill_procedure(g) 순서.
근거: REQUIREMENTS "붐 회전 방지" 줄 (2026-10-07), DECISIONS 2026-10-07, ASSEMBLY_RESEARCH.md N1·N2·4.6·4.10,
      Stork 지그 방식 · RJX/ZDRONA 튜브 구멍 (출처는 조사 문서 표).

붐 한 개에 구멍 8개 (rev3.5: 다리 엘보마다 강철 나사 핀 2개 = ±45°), 모두 **벽 한 겹**, 지름 3.5 같은 드릴.
아래 벽(맨 아래, y = 붐 축) 4개 + 다리 엘보 ±45° 4개:
  nose   앞끝 마개 M3×8  — 앞끝 면에서 6.0      (parts_nodes.NOSE_SCREW_X — 노드 담당이 이 파일 값을 읽도록 바꿀 것)
  node   노드 회전 방지 핀 — 주 클램프 가운데 x = W.xTube (앞끝에서 537.75 @ b 2050)
  tail1  꼬리 포드 M3×12 앞 — iface_tail.pod_screws[0] (뒤끝에서 139.39)
  tail2  꼬리 포드 M3×12 뒤 — iface_tail.pod_screws[1] (뒤끝에서 25.0)
  legF_o / legF_i   앞 다리 엘보 강철 M3×12 나사 핀 — iface_legs (앞 다리 x − 14, 붐 아래에서 +y 45° / −y 45°) — 표시선 + 지그 J-leg45 쌍
  legR_o / legR_i   뒤 다리 엘보 강철 M3×12 나사 핀 — iface_legs (뒤 다리 x − 14) — 표시선 + J-leg45 쌍
  (rev3.4 의 아래 벽 legF · legR (PLA 핀 x + 13) 은 rev3.5 에서 없앰 — FEA 74b6cb5 4.1절: PLA 핀 + 마찰 8.6 N·m < 필요 15.7)
뒤끝 = iface_tail.dims(g)["tube_end_x"] (붐 자르는 길이 = 뒤끝 − geom boom.x0). geom boom.x1 이 아님 (꼬리 포드가 붐 끝을 정함).

롤 기준: 아래 벽 구멍들이 한 직선 위 (붐 축과 평행한 한 모선 = 기준선), 다리 핀 구멍은 그 모선에서 ±45°.
드릴 때는 붐을 뒤집어(설치 아래 = 위) 지그 발을 평평한 탁자에 놓고 위에서 곧게 (±45° 는 지그 위 반쪽의 45° 안내 J-leg45 쌍으로) 뚫는다.
±45° 쌍이 대칭이라 왼쪽·오른쪽 붐이 같은 구멍 · 같은 지그 · 같은 순서.
처음에 지그를 붐을 따라 밀며 펜 홈으로 기준선(모선)을 한 번 긋고, 구멍마다 지그 위 보기 홈의 가운데 선을 그 선에 맞춘다.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import iface_legs as ILG  # noqa: E402
import iface_tail as IT  # noqa: E402
import iface_wing_node as IF  # noqa: E402

HOLE_D = IF.ANTI_ROT_HOLE_D            # 3.5 — 모든 붐 구멍 같은 드릴
BOOM_NOSE_HOLE_FROM_END = 6.0          # 앞끝 마개 나사 = 붐 앞끝 면 + 6 (parts_nodes.NOSE_SCREW_X 와 같아야 함, check 에서 비교)
HOLE_TOL_X = 0.5                       # 구멍 x 허용 (지그 = 끝면 기준 ±0.3, 노드 구멍은 줄자 표시 ±0.5)
HOLE_MIN_EDGE = 3.0                    # 구멍 가장자리 ↔ 구입 모터 마운트 클램프 끝 / 포드·클램프 끝 최소 거리

# ------------------------------------------------------------------ 드릴 지그 (소품 담당, 출력 도구 — 기체에 안 들어감)
JIG_STOP_T = 4.0          # 끝 멈춤판 두께 (붐 끝면이 닿는 면 = 지그 국소 x 0)
JIG_END_PAD = 10.0        # 마지막 부싱 뒤 여유
JIG_BORE_CLR = 0.3        # 지그 붐 구멍 = 붐 홈 지름 + 0.3 (끼우고 빼기 쉽게, 나사로 조여 잡음)
JIG_SPLIT_GAP = 1.0       # 지그 두 반쪽 사이 틈 (노드 클램프와 같은 원리)
JIG_HALF_W = 25.0         # 지그 y 반폭 (발 폭 50 — 탁자 위에서 롤 기준)
JIG_FOOT_T = 6.0          # 붐 아래(탁자 쪽) 최소 두께
JIG_GUIDE_L = 12.0        # 부싱(드릴 안내) 길이 = 붐 위 지그 벽 두께
JIG_BUSH_PRINT_D = 3.7    # 출력 안내 구멍 그린 지름 (출력 후 약 3.5~3.6 — 같은 Ø3.5 드릴로 한 번 다듬음)
JIG_LINER = {"option": True, "what": "황동 파이프 OD 5.0 × ID 3.5 (벽 0.75), 길이 12 — 지그 구멍 Ø5.0 에 압입",
             "status": "[확인 필요] 선택 구매 — 출력 안내 구멍은 기체 2대분(구멍 8개)에는 충분(추정). 여러 대를 뚫을 때만",
             "printed_hole_d": 5.0}
JIG_SIGHT_W = 1.5         # 보기 홈 (지그 윗면, x 방향 전 길이, 부싱 줄과 같은 모선) — 기준선이 보임
JIG_PEN_SLOT_W = 1.2      # 펜 홈 (끝 멈춤판 반대쪽 끝, 0.5 mm 펜 심)
JIG_LEG45_DX = 26.0      # rev3.5: 다리 핀 ±45° 안내 쌍 = 마지막 수직 부싱 + 26 (45° 안내 덧살 · 글자 자리)
JIG_LEG45_PAD = 9.0       # 45° 안내 덧살 단면 한 변 (안내 구멍 Ø3.7 + 벽)
JIG_LEG45_FACE_R = 26.0   # 45° 안내 덧살 바깥 면 = 붐 축에서 거리 (안내 길이 = 이 값 − 지그 붐 구멍 반지름 ≥ 12)
JIG_SCREW = 20            # 반쪽 고정 M3×20, 발 아랫면 카운터보어 → 위 반쪽 인서트 (노드 캡과 같은 방식)
JIG_SCREWS = 4
STAND_N = 2               # 붐 받침 (지그와 같은 축 높이의 V/반원 받침) — 1.4 m 붐이 처지지 않게
PRINT_MAX = 230.0         # 도구도 240 안 (여유 10)

# ------------------------------------------------------------------ 틈 시편 (노드 담당, 출력 도구)
COUPON_L = 24.0           # 시편 x 길이
COUPON_STUB_L = 40.0      # 카본 붐 토막 길이 (시편 양쪽으로 8 씩 나옴 — 비틀림 시험 손잡이)
COUPON_HALF_W = 22.5      # = parts_nodes.low_half_w (캡 y 반폭) = 캡 나사 18 + 인서트 2.1 + 벽 2.4 (rev3.3 N4, rev3.1 21.5)
COUPON_TOP = 6.0          # 붐 위 벽 (위 반쪽 높이 = 붐 반지름 + 6, 날개 겉면 없음)


def boom_ends(g) -> dict:
    x0 = float(g.boom.x0)
    x1 = float(IT.dims(g)["tube_end_x"])
    return {"x_front": x0, "x_rear": round(x1, 3), "cut_length": round(x1 - x0, 2), "geom_boom_x1": float(g.boom.x1)}


def hole_dir(h: dict, sd: int = 1) -> tuple:
    """구멍 축 (붐 축 → 바깥, 기체 좌표). angle_deg 0 = 맨 아래 (0, 0, −1), +45 = 아래에서 +y 쪽 (왼쪽 붐은 sd −1 로 y 부호 반대)."""
    import math
    a = math.radians(float(h.get("angle_deg", 0.0)))
    return (0.0, sd * math.sin(a), -math.cos(a))


def boom_holes(g) -> list[dict]:
    """한 붐(오른쪽)의 드릴 구멍 8개 (rev3.5: 다리 핀 legF_o/_i · legR_o/_i = ±45°). 왼쪽 붐 = 같은 x · 같은 각도 쌍 — 붐은 대칭 부품이라 같은 지그·같은 순서."""
    e = boom_ends(g)
    x0, x1 = e["x_front"], e["x_rear"]
    yb = float(g.boom.y)
    ps = IT.pod_screws(g)
    rows = [("nose", x0 + BOOM_NOSE_HOLE_FROM_END, "front", "앞끝 마개 M3×8 (node_boom_nose → 마개 인서트)", "node_boom_nose_R"),
            ("node", float(g.wing.xTube), "front", "노드 주 캡 회전 방지 핀 Ø3.2 (나사 없음)", "node_cap_main_R"),
            ("tail1", float(ps[0]["pos"][0]), "rear", "꼬리 포드 M3×12 앞 (tail_boom_plug 인서트)", "tail_fin_R"),
            ("tail2", float(ps[1]["pos"][0]), "rear", "꼬리 포드 M3×12 뒤 (tail_boom_plug 인서트)", "tail_fin_R")]
    rows = [r + (0.0,) for r in rows]
    rows += [(h["hid"], float(h["x"]), h["ref_end"], h["what"], h["part"], float(h["angle_deg"])) for h in ILG.boom_leg_holes(g)]   # rev3.5 붐 다리 ±45°
    out = []
    for hid, x, ref, what, part, ang in rows:
        out.append({"id": f"boom_R-{hid}", "x": round(x, 3), "y": yb, "wall": "bottom" if ang == 0 else f"bottom {ang:+g}° (y {'+' if ang > 0 else '−'})",
                    "angle_deg": ang, "d": HOLE_D,
                    "from_front": round(x - x0, 2), "from_rear": round(x1 - x, 2), "ref_end": ref,
                    "what": what, "mate_part": part, "tol_x": HOLE_TOL_X})
    return out


def drill_jig(g) -> dict:
    """드릴 지그 사양 (지그 국소 좌표: x = 끝 멈춤판 안쪽 면에서 붐 쪽으로 +, 부싱 축 = 지그 발 법선).
    한 지그로 앞끝(nose) 과 뒤끝(tail1·tail2) 을 끝면 기준으로 뚫고, 노드 구멍은 줄자 표시 + 가운데 선 부싱으로 뚫는다."""
    H = {h["id"].split("-")[1]: h for h in boom_holes(g)}
    bush = [{"id": "J-nose", "x_local": H["nose"]["from_front"], "use": "앞끝에 멈춤판 → 구멍 nose"},
            {"id": "J-tail2", "x_local": H["tail2"]["from_rear"], "use": "뒤끝에 멈춤판 → 구멍 tail2"},
            {"id": "J-tail1", "x_local": H["tail1"]["from_rear"], "use": "뒤끝에 멈춤판 → 구멍 tail1"}]
    xs = sorted(b["x_local"] for b in bush)
    gaps = [b - a for a, b in zip(xs, xs[1:])]
    # 노드 구멍용 부싱: 가장 넓은 빈칸 가운데 (양옆 눈금 홈 — 붐 표시선에 맞춤)
    i = max(range(len(gaps)), key=lambda k: gaps[k])
    xn = round((xs[i] + xs[i + 1]) / 2, 2)
    bush.append({"id": "J-node", "x_local": xn, "use": "멈춤판 안 씀 — 붐에 그은 표시선 (노드: 앞끝에서 from_front) 에 이 부싱 양옆 눈금 홈을 맞춤"})
    # rev3.5 다리 핀 ±45° 쌍: 마지막 부싱 뒤 JIG_LEG45_DX (멈춤판 안 씀, 표시선 + 가로 눈금 창 — 앞 legF 는 앞끝, 뒤 legR 는 뒤끝에서 잰 표시선)
    x45 = round(max(b["x_local"] for b in bush) + JIG_LEG45_DX, 2)
    bush.append({"id": "J-leg45", "x_local": x45, "angles_deg": list(ILG.PIN_ANGLES), "pair": True,
                 "use": "멈춤판 안 씀 — 붐 표시선 (legF: 앞끝에서 from_front · legR: 뒤끝에서 from_rear) 에 이 쌍의 가로 눈금 창을 맞추고 +45° · −45° 두 구멍"})
    L = JIG_STOP_T + max(b["x_local"] for b in bush) + JIG_END_PAD
    rG = IF.boom_groove_d(g) / 2 + JIG_BORE_CLR / 2
    axis_h = JIG_FOOT_T + rG                                  # 탁자 ↔ 붐 축
    top = axis_h + rG + JIG_GUIDE_L                           # 지그 전체 높이
    return {"owner": "소품 담당 (parts_small.py) → design/cad/out_tools/", "material": "일반 PLA, 금속 없음 (선택: 황동 라이너)",
            "parts": {"tool_drill_jig_foot": "아래 반쪽 (탁자에 놓는 평평한 발, 붐 반원 홈, 끝 멈춤판 포함)",
                      "tool_drill_jig_block": "위 반쪽 (부싱 5개 · 보기 홈 · 펜 홈 · 인서트 4)",
                      "tool_boom_stand": f"붐 받침 ×{STAND_N} (축 높이 {axis_h:.2f}, 반원 홈 + 폭 50 발)"},
            "length": round(L, 2), "half_w": JIG_HALF_W, "height": round(top, 2), "axis_height": round(axis_h, 2),
            "bore_d": round(2 * rG, 3), "split_gap": JIG_SPLIT_GAP, "stop": {"x_local": 0.0, "t": JIG_STOP_T, "covers": "붐 끝면 전체 (OD 보다 4 크게)"},
            "bushings": bush, "bush_print_d": JIG_BUSH_PRINT_D, "guide_len": JIG_GUIDE_L, "bush_axis": "발 법선 (탁자에 수직), 붐 축을 지남",
            "bush_mod100_r": 4.0, "liner": JIG_LINER,
            "sight_slot": {"w": JIG_SIGHT_W, "where": "윗면 전 길이, 부싱 줄 위 (붐 모선 = 롤 기준선이 보임)"},
            "node_ticks": {"x_local": xn, "what": "J-node 부싱 양옆 0.5 깊이 V 홈 2개 (y ±(부싱 보스 반경 + 2)) — 표시선 맞춤"},
            "pen_slot": {"w": JIG_PEN_SLOT_W, "where": "멈춤판 반대쪽 끝, 부싱 줄 위 — 지그를 밀며 기준선 긋기"},
            "screws": {"n": JIG_SCREWS, "len": JIG_SCREW, "how": "발 아랫면 카운터보어 Ø6×3.2 → 위 반쪽 인서트, x 양끝 2개씩 y ±(rG+4.5)"},
            "print": {"foot": "발을 베드에", "block": "윗면을 베드에 (부싱 축 = Z → 구멍이 둥글게)", "profile": "벽 4 + 채움 20 %, 부싱 둘레 r 4 · 멈춤판 100 %"},
            "print_ok": L <= PRINT_MAX and 2 * JIG_HALF_W <= PRINT_MAX and top <= PRINT_MAX}


def drill_procedure(g) -> list[str]:
    """조립 설명서용 순서 (붐 2개 같은 순서)."""
    H = {h["id"].split("-")[1]: h for h in boom_holes(g)}
    e = boom_ends(g)
    return [f"붐 2개를 같은 길이 {e['cut_length']:.1f} mm 로 자르고 끝면을 직각으로 다듬는다 (두 붐을 나란히 놓고 함께 잰다).",
            "탁자 위에 붐 받침 2개와 지그 발을 놓고 붐을 올린다. 지그 위 반쪽을 M3×20 4개로 가볍게 조인다 (붐이 지그 안에서 돌지 않을 만큼).",
            "지그를 붐 끝에서 끝까지 밀며 펜 홈으로 기준선(맨 위 모선)을 긋는다 — 이 선이 설치 상태의 맨 아래가 된다. 붐은 이후 돌리지 않는다.",
            f"앞끝을 멈춤판에 대고 J-nose 로 구멍 nose (앞끝에서 {H['nose']['from_front']:.1f}).",
            f"붐 2개를 나란히 맞대고 앞끝에서 {H['node']['from_front']:.2f} 에 직각 표시선을 함께 긋는다. 지그 J-node 눈금 홈을 표시선에, 보기 홈을 기준선에 맞추고 구멍 node.",
            f"지그를 뒤집어 뒤끝을 멈춤판에 대고 J-tail2 (뒤끝에서 {H['tail2']['from_rear']:.1f}), J-tail1 (뒤끝에서 {H['tail1']['from_rear']:.2f}).",
            f"다리 핀 구멍 (rev3.5, 엘보마다 ±45° 2개): 붐 2개를 나란히 맞대고 앞끝에서 {H['legF_o']['from_front']:.1f} (legF), 뒤끝에서 {H['legR_o']['from_rear']:.1f} (legR) 에 직각 표시선을 함께 긋는다. "
            "멈춤판을 떼고 J-leg45 쌍의 가로 눈금 창을 표시선에, 보기 홈을 기준선에 맞춘 뒤 45° 안내 두 곳으로 각각 뚫는다 (붐을 돌리지 않음).",
            "드릴: 날카로운 Ø3.5 HSS(또는 초경), 저속, 구멍 자리에 마스킹 테이프, 부싱에 끝까지 대고 곧게. 뒷벽(위 벽 반대편)을 뚫지 않게 드릴에 깊이 표시 (붐 지름 25 이하에서 멈춤).",
            "카본 가루: 마스크, 젖은 걸레·청소기 (불지 않음). 구멍 가장자리는 #400 사포로 매끈하게 (Skywalker 경고: 균열 시작점).",
            f"확인: 구멍 8개 x 가 표 ±{HOLE_TOL_X}, 아래 벽 4개는 기준선 위 · 다리 4개는 기준선 ±45°. 노드 캡 핀 (Ø{IF.ANTI_ROT_PIN_D}) · 다리 엘보 강철 M3×12 나사 핀 · 마개 · 포드 나사를 시험 조립해 붐이 돌지 않는지."]


def coupon_set(g) -> dict:
    """N1 틈 시편 3종 (+ 선택 1). 노드 캡과 같은 단면 (붐 홈 · 분할면 · 인서트 2 · M3×20 2) 을 길이 COUPON_L 로 자른 것."""
    B = g.boom
    rB = float(B.OD) / 2
    zB = float(B.z)
    dG = IF.boom_groove_d(g)
    z_cap0, cb_depth = IF.cap_bottom(g)                      # node_clamps 와 같은 캡 바닥 (rev3.5 홈 밑 다리 ≥ 7, 카운터보어 깊어짐)
    sy = IF.CAP_SCREW_DY                                      # 캡 나사 y (= node_clamps, rev3.3 N4 ± 18)
    common = {"length_x": COUPON_L, "half_w": COUPON_HALF_W, "groove_d": dG, "split_z_rel_axis": 0.0,
              "upper_top_rel_axis": round(rB + COUPON_TOP, 2), "cap_bottom_rel_axis": round(z_cap0 - zB, 2),
              "screws": [{"y_rel": -sy, "len": IF.CLAMP_SCREW}, {"y_rel": sy, "len": IF.CLAMP_SCREW}],
              "inserts": "위 반쪽 분할면에서 위로 (cadlib.insert_hole)", "cap_counterbore": f"아랫면 Ø6×{cb_depth:g}", "cap_cbore_depth": cb_depth,
              "print": "실제 클램프와 같은 방향·프로필 (분할면 베드, block + 붐 홈 둘레 3 mm · 보스 100 %)",
              "stub": f"카본 붐 토막 {COUPON_STUB_L:.0f} mm (붐을 자르고 남은 조각, 실측 지름 기록)"}
    sets = [{"id": f"tool_clamp_coupon_g{str(gp).replace('.', '')}", "split_gap": gp,
             "residual_gap_est": IF.clamp_residual_gap(g, gp), "pin": False} for gp in IF.CLAMP_GAP_COUPONS]
    sets.append({"id": "tool_clamp_coupon_pin", "split_gap": IF.CLAMP_SPLIT_GAP, "residual_gap_est": IF.clamp_residual_gap(g),
                 "pin": True, "optional": True, "why": "핀 Ø3.2 ↔ 드릴 구멍 Ø3.5 끼움 확인 + 지그 연습 (토막에 지그로 구멍 1개)"})
    test = [f"양쪽 나사를 번갈아 {IF.CAP_TORQUE_NM:.2f} Nm 로 조인다 (토크 드라이버, rev3.5 FEA 74b6cb5 권장 — 예압 약 330 N, 캡 크리프 여유). 분할면 틈을 양쪽에서 필러 게이지로 잰다 (남는 틈).",
            "토막을 호스 클램프 + 막대(100 mm) 로 잡고 손저울로 당겨 미끄러지는 비틀림(N·m)을 잰다 (시편은 바이스에, 핀 없는 3종).",
            "24 시간 뒤 남는 틈과 나사 토크(풀림 표시선)를 다시 잰다 (크리프).",
            "고르는 기준: 24 시간 뒤 남는 틈 ≥ 0.2, 나사 둘레·홈 균열 없음, 미끄럼 비틀림이 가장 큰 것. 비슷하면 기본 1.0 유지.",
            "결과(값 · 사진)를 design/cad/reviews/ 에 적고, 통합 담당이 iface_wing_node.CLAMP_SPLIT_GAP · BOOM_OD_MEASURED 를 다음 리비전에서 바꾼다.",
            "rev3.5 모멘트 시편 (FEA 6절 B3): 붐 토막 + 주 클램프 + 캡 을 바이스에 물리고 토막 끝에 추를 달아 끝 열림이 시작되는 모멘트를 잰다 — "
            "나쁘면 iface_wing_node.MAIN_CLAMP_LONG (56 mm · 캡 나사 6) 을 켠다 (CAD_NODE_MAIN_LONG=1)."]
    return {"owner": "노드 담당 (parts_nodes.py) → design/cad/out_tools/ (기체 출력 목록·무게에 넣지 않음)",
            "common": common, "coupons": sets, "test": test,
            "note": "N5 (출력 방향 — 붐 축을 Z 로 세움) 시편은 같은 단면을 세워 한 세트 더 뽑을 수 있음 (노드 담당 선택)"}


def checks(g) -> list[tuple[str, bool, str]]:
    out = []
    H = {h["id"].split("-")[1]: h for h in boom_holes(g)}
    r = HOLE_D / 2
    # 앞끝 마개 구멍 ↔ 앞 구입 모터 마운트 클램프 (열·조임 영역)
    m = g.K.mot
    xf = float(g.lift.xf)
    mount0 = xf - float(m.cL) / 2
    e = mount0 - (H["nose"]["x"] + r)
    out.append(("nose hole clear of front bought mount", e >= HOLE_MIN_EDGE, f"구멍 끝 ↔ 마운트 앞끝 {e:.2f} mm (≥ {HOLE_MIN_EDGE})"))
    # 마개 꽂힘 안에 있는가 (parts_nodes NOSE_SPIGOT 13.5)
    out.append(("nose hole inside plug spigot", BOOM_NOSE_HOLE_FROM_END + r <= 13.5 - 2.0, f"{BOOM_NOSE_HOLE_FROM_END + r:.2f} ≤ 11.5"))
    # 노드 구멍이 주 클램프 안 (클램프가 감쌈)
    C = IF.node_clamps(g)["main"]
    em = min(H["node"]["x"] - r - C["x"][0], C["x"][1] - (H["node"]["x"] + r))
    out.append(("node hole inside main clamp", em >= HOLE_MIN_EDGE, f"클램프 끝까지 {em:.2f} mm"))
    pin = C["anti_rot_pin"]
    out.append(("pin reaches through wall", pin["z_tip"] > pin["boom_inner_z"], f"핀 끝 z {pin['z_tip']} > 붐 안쪽 {pin['boom_inner_z']}"))
    out.append(("pin clear of cap screws", all(abs(cs["pos"][0] - pin["pos"][0]) >= 6.0 or abs(cs["pos"][1] - pin["pos"][1]) >= 6.0
                                               for cs in C["cap_screws"]), "캡 나사 축과 6 mm 이상"))
    # 꼬리 구멍이 포드 안
    d = IT.dims(g)
    et = min(H["tail1"]["x"] - r - d["pod_x0"], d["tube_end_x"] - (H["tail2"]["x"] + r))
    out.append(("tail holes inside pod", et >= HOLE_MIN_EDGE, f"포드 끝까지 {et:.2f} mm"))
    # 구멍끼리 간격
    import math
    rB = float(g.boom.OD) / 2
    pts = [(h["x"],) + tuple(rB * c for c in hole_dir(h)[1:]) for h in H.values()]
    gmin = min(math.dist(a, b) for i_, a in enumerate(pts) for b in pts[i_ + 1:])
    out.append(("hole spacing ≥ 3 d", gmin >= 3 * HOLE_D, f"최소 {gmin:.1f} (붐 겉면 위 중심 거리, ±45° 쌍 = 같은 x)"))
    # rev3.4 다리 핀 구멍: 엘보 클램프 안 · 구입 마운트 클램프와 떨어짐
    for h in ILG.boom_leg_holes(g):
        x0c, x1c = h["clamp_x"]
        e = min(h["x"] - r - x0c, x1c - (h["x"] + r))
        out.append((f"{h['hid']} hole inside leg clamp", e >= HOLE_MIN_EDGE, f"클램프 끝까지 {e:.2f} mm"))
        dm = min(abs(h["x"] - xm) - float(m.cL) / 2 - r for xm in (float(g.lift.xf), float(g.lift.xr)))
        out.append((f"{h['hid']} hole clear of bought mounts", dm >= HOLE_MIN_EDGE, f"마운트 클램프 끝까지 {dm:.2f} mm"))
    J = drill_jig(g)
    out.append(("drill jig printable", J["print_ok"], f"L {J['length']} × W {2 * JIG_HALF_W} × H {J['height']} (≤ {PRINT_MAX})"))
    bx = sorted(b["x_local"] for b in J["bushings"])
    out.append(("leg45 guide length ≥ 12", JIG_LEG45_FACE_R - J["bore_d"] / 2 >= JIG_GUIDE_L, f"{JIG_LEG45_FACE_R - J['bore_d'] / 2:.2f}"))
    bmin = min(b - a for a, b in zip(bx, bx[1:]))
    out.append(("jig bushing spacing", bmin >= 12.0, f"부싱 최소 간격 {bmin:.1f} (보스 Ø8 + 4)"))
    out.append(("split gap > groove slack", IF.clamp_residual_gap(g) > 0.2, f"남는 틈 추정 {IF.clamp_residual_gap(g)}"))
    out.append(("coupon 0.3 = old (reference)", IF.clamp_residual_gap(g, 0.3) <= 0.15, f"0.3 시편 남는 틈 {IF.clamp_residual_gap(g, 0.3)} (옛 값 재현)"))
    # parts_nodes 의 마개 상수와 같은가 (읽기만)
    try:
        import parts_nodes as PN
        same = abs(float(PN.NOSE_SCREW_X) - BOOM_NOSE_HOLE_FROM_END) < 1e-6
        out.append(("parts_nodes.NOSE_SCREW_X == iface", same, f"{PN.NOSE_SCREW_X} vs {BOOM_NOSE_HOLE_FROM_END}"))
    except Exception as ex:  # noqa: BLE001
        out.append(("parts_nodes.NOSE_SCREW_X == iface", False, f"읽기 실패 {ex}"))
    return out


def summary(g) -> dict:
    return {"boom_ends": boom_ends(g), "holes": boom_holes(g), "drill_jig": drill_jig(g), "procedure": drill_procedure(g),
            "coupons": coupon_set(g), "anti_rot_pin": IF.anti_rot_pin(g),
            "clamp": {"split_gap": IF.CLAMP_SPLIT_GAP, "groove_d": IF.boom_groove_d(g), "boom_od_measured": IF.boom_od_measured(),
                      "residual_gap_est": IF.clamp_residual_gap(g), "main_cap_screws": IF.MAIN_CAP_SCREW_N,
                      "rear_cap_screws": IF.REAR_CAP_SCREW_N, "rear_screw_dx": IF.REAR_CAP_SCREW_DX},
            "checks": [{"name": n, "ok": ok, "detail": dt} for n, ok, dt in checks(g)]}


if __name__ == "__main__":
    import json
    import geom
    g_ = geom.load()
    s_ = summary(g_)
    print(json.dumps(s_, indent=1, ensure_ascii=False, default=float))
    bad = [c for c in s_["checks"] if not c["ok"]]
    print(f"checks {len(s_['checks']) - len(bad)}/{len(s_['checks'])}", file=sys.stderr)
    sys.exit(1 if bad else 0)
