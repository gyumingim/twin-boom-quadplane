"""iface_tail.py — ∩ 꼬리 인터페이스: 붐 포드, 굽힘, 수평판 이음, 조종면, 나사 자리, 서보·봉·배선 통로

rev3.8 (통합 담당 2026-10-11, CR-T1 GV293식 — DECISIONS 2026-10-11, 계획서 design/cad/REV3_8_PLAN.md A-3, 개념 design/cad/concepts/gv293_tail):
  핀이 안쪽으로 cant 15° 기욺, LE 후퇴 14° / TE 후퇴 swTE (12°, Vv 가 모자라면 줄임), 둥근 굽힘 (90° − cant), 직사각 수평판.
  경로 (y-z, 오른쪽): 핀 중심선 = (yb, z_B) 에서 안쪽으로 기운 직선 → 굽힘 원호 (중심 C, 반경 Rbend, 접점 T1·T2) → 수평판 z_m.
  x_le(z) = X0 + tan(swLE)·(z − z_r),  x_te(z) = X0 + c_fr + tan(swTE)·(z − z_r)   (z = 경로 높이, z_r = 붐 윗면) — fin_le_x / fin_te_x.
  승강타 가운데 2분할 · 서보 2 (elevator_R/L, y ±ELEV_SERVO_Y) · 힌지봉 2 (elev_rods). 서보선 통로 Ø6 (wire_path, Q13).
  2단계 규칙 (H4) 의 servo_sites['elevator'] 별칭은 4단계 (통합 빌드) 에서 지움. dims 옛 키 (z_bend0, sweep_LE_deg …) 는 rev3.7 경로 호환으로 남김.

소유: 통합 담당. 꼬리 담당(parts_tail.py)이 만들고, 노드·동체 담당은 읽기만 한다(붐 길이·뒤 디스크 간격).
근거: REQUIREMENTS rev3.8 8행, SHAPE.md R-T1~T8 (rev3.8), computeDesign tail (X0, cant, swLE, swTE, Bfc, zm, zr, T1, T2, C, Rbend, elevC, rudC).
좌표: CAD 좌표 (x 코 끝 0), 오른쪽 핀(y = +yb) 기준, 왼쪽은 y 부호 반대.

조각 (rev3.8, 이름 바꾸기는 4단계 — iface_split.part_list_rev38): 핀 + 굽힘 + 붐 포드 = 좌우 1조각 (tail_fin_R/L), 수평판 C/R/L,
      승강타 안·바깥 R/L, 방향타 좌우, 붐 끝 플러그, 서보 덮개 ER/EL/R/L, 마개 2종.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import iface_split as SP  # noqa: E402

TQ_T = 0.12              # NACA 0012 (computeDesign 고정)
TQ_TE = 0.8              # 출력 TE 두께
TQ_TOP_EASE = 75.0       # 핀 LE 가 위끝에서 굽힘과 접선이 되도록 바뀌는 높이
TQ_FIL_YZ = 7.0          # 핀 ↔ 포드 가로 필렛 반경
POD_FRONT_PAD = 30.0     # 포드 앞끝 = 등지느러미 필렛 시작 − 30
HEEL_TUBE_CLR = 5.0      # 붐 튜브 끝 = 뒤꿈치 시작 − 5
LAP_SCREW = 8            # 수평판 ↔ 굽힘, 수평판 조각끼리: M3×8 아랫면에서 곧게 (iface_wing_node 와 같은 lap 이음)
POD_SCREW = 12           # 포드 ↔ 붐: M3×12 포드 아랫면에서 +z 로, 붐 벽 Ø3.5 → 붐 속 PLA 플러그 인서트
PLUG_CLR = 0.2           # 붐 플러그 외경 = 붐 ID − 0.2
ELEV_SERVO_Y = 154.0     # rev3.8 승강타 서보·혼 |y| (수평판 R/L 조각 안, 개념 v2 에서 리브·혀·봉과 간섭 0 확인 — b 2050)
RUD_SERVO_DZ = 36.0      # rev3.8 방향타 서보 칸 가운데 z = 포드 윗면 + 36 (개념 z 112, 범위 100~124: 핀 스파 뒤, 기운 핀 안쪽 면)
ELEV_ROD_IN = 2.5        # rev3.8 승강타 반쪽 봉 안쪽 끝 |y| (구멍은 |y| 2.0 에서 막힘 = 가운데 끝 벽 1.5 + 틈)
ELEV_BORE_STOP = 2.0     # 승강타 봉 구멍 막힌 끝 |y|
ELEV_ROD_OUT = 3.0       # 봉 바깥 끝 = T2y + 3 (굽힘 시작 너머 핀 조각 소켓)
WIRE_D = 6.0             # rev3.8 서보선 통로 Ø (Q13 — 수평판 자이로이드 3 % 라 모델 통로)
WIRE_U_STAB = 0.385      # rev3.8 4단계: 서보선 통로 시위 위치 (수평판·토막·굽힘·핀 위쪽) — 꼬리 모델 (parts_tail eb1cae8) 실제 값
WIRE_U_FIN = 0.57        # 핀 아래쪽 (방향타 서보 칸 뒤 · 힌지면 벽 앞)
WIRE_W = 1.5             # 시위면 법선 쪽 오프셋 (수평판에서 위, 푸시로드 홈과 틈)
WIRE_Z_SWITCH = (200.0, 160.0)   # 핀에서 U_STAB → U_FIN 으로 옮겨 가는 경로 높이 구간


def is_gv293(g) -> bool:
    """geom 이 rev3.8 GV293식 꼬리 키를 갖는가 (computeDesign tail.cant)"""
    return "cant" in g.tail and "X0" in g.tail


def fin_y(g, z: float) -> float:
    """오른쪽 핀 중심선 y at 경로 높이 z (곧은 핀 구간: (yb, z_B) 에서 안쪽으로 cant 기욺)"""
    T = g.tail
    return float(g.wing.yb) - (z - float(g.boom.z)) * math.tan(math.radians(float(T.get("cant", 0.0))))


def fin_le_x(g, z: float) -> float:
    """핀 LE x at 경로 높이 z (rev3.8: X0 + tan(swLE)·(z − z_r))"""
    T = g.tail
    if not is_gv293(g):
        return float(g.fin_le(z))
    return float(T.X0) + math.tan(math.radians(float(T.swLE))) * (z - float(T.zr))


def fin_te_x(g, z: float) -> float:
    """핀 TE x at 경로 높이 z (rev3.8: X0 + c_fr + tan(swTE)·(z − z_r))"""
    T = g.tail
    if not is_gv293(g):
        return float(T.xFinTE)
    return float(T.X0) + float(T.cfr) + math.tan(math.radians(float(T.swTE))) * (z - float(T.zr))


def fin_spar_x(g, z: float) -> float:
    """핀 스파 축 x at z = 시위 30 % 선 (rev3.8: 기운 선, z 의 함수 — computeDesign xStabRod 와 같은 0.30)"""
    return fin_le_x(g, z) + 0.30 * (fin_te_x(g, z) - fin_le_x(g, z))


def dims(g) -> dict:
    """꼬리 치수 (mm). rev3.8: 경로 (기운 핀 → 굽힘 → 수평판) 정의, 값은 computeDesign tail. 옛 키는 그대로 (H4)"""
    T, B, L = g.tail, g.boom, g.lift
    ch, cfr, hf = float(T.ch), float(T.cfr), float(T.hf)
    yb, zB, rB = float(g.wing.yb), float(B.z), float(B.OD) / 2
    te = float(T.xFinTE)
    Rc = float(T.Rbend)
    t = TQ_T * ch
    gv = is_gv293(g)
    zm = float(T.zm) if gv else float(T.zStabUnder) + 0.06 * ch       # 수평판 시위면
    z_r = zB + rB                                              # 핀 뿌리 기준 높이
    z_top = float(T.T1[1]) if gv else zm - Rc                  # 핀 곧은 부분 위끝 = 굽힘 시작 (rev3.8: 접점 T1)
    Dp = float(T.podD)
    rp = Dp / 2
    z_pt = zB - rp + 1.2 * Dp                                  # 포드 윗면
    heel = float(T.heelR)
    x0 = float(T.X0) if gv else te - cfr                       # 핀 뿌리 LE
    disk_edge = float(L.xr) + float(L.R)
    r_le = 5 * math.floor(min(0.35 * cfr, 2 * (x0 - disk_edge)) / 5)    # 등지느러미 필렛 반경
    k = math.tan(math.radians(float(T.swLE))) if gv else (cfr - ch) / max(1.0, z_top - z_r)
    s = math.hypot(1, k)
    zc = z_pt + r_le
    xc = (x0 - k * z_r) + k * zc - r_le * s                    # 등지느러미 필렛 시작 x
    x_p0 = xc - POD_FRONT_PAD
    x_tube = te - heel - HEEL_TUBE_CLR
    yj = SP.tail_joint_y(g)
    T2y = float(T.T2[0]) if gv else yb - Rc
    d = {"xs": float(T.xs), "ch": ch, "cfr": cfr, "c_tip": ch, "hf": hf, "te": te, "t": t, "Rbend": Rc,
         "z_chord": zm, "z_bend0": z_top, "z_root": z_r, "sweep_LE_deg": math.degrees(math.atan(k)),
         "pod_D": Dp, "pod_top": z_pt, "pod_x0": x_p0, "heel_R": heel, "tube_end_x": x_tube, "tube_grip": x_tube - x_p0,
         "dorsal_r": r_le, "dorsal_x": xc, "fin_root_LE": x0, "rear_disk_edge": disk_edge, "fin_LE_minus_disk": x0 - disk_edge,
         "stab_joint_y": yj, "stab_cuts": SP.stab_cuts(g),
         "elev_hinge_x": float(T.xs) + ch - float(T.elevC), "elev_chord": float(T.elevC),
         "elev_half_span": (T2y - 2.0) if gv else yb - Rc - 5 - 1.0,
         "rud_hinge_x": te - float(T.rudC), "rud_chord": float(T.rudC),
         "rud_z": (z_pt + TQ_FIL_YZ + 2, z_top - 7.5),
         "stab_rod": {"x": float(T.xStabRod), "z": zm, "D": float(T.stabRod), "socket": float(g.K.fin.sockS)},
         "fin_rod": {"x": float(g.K.fin.xSp), "D": float(T.finRod), "socket": float(g.K.fin.sockF)},
         "airfoil": "NACA 0012"}
    if gv:
        d.update({   # rev3.8 새 키
            "cant": float(T.cant), "swLE": float(T.swLE), "swTE": float(T.swTE), "X0": x0, "Bfc": float(T.Bfc),
            "T1": tuple(map(float, T.T1)), "T2": tuple(map(float, T.T2)), "C": tuple(map(float, T.C)),
            "fin_tip_y": float(T.Bfc) / 2, "te_top": float(T.xs) + ch,
            "rud_hinge_root_x": te - float(T.rudC), "rud_hinge_sweep_deg": float(T.swTE),   # 방향타 힌지 = TE 와 평행 (시위 일정)
            "rud_z": (z_pt + 9.0, z_top - 7.5),
            "fin_rod": {"x": fin_spar_x(g, z_r), "D": float(T.finRod), "socket": float(g.K.fin.sockF),
                        "axis": [(fin_spar_x(g, z_r), fin_y(g, z_r), z_r), (fin_spar_x(g, z_top), fin_y(g, z_top), z_top)],
                        "note": "rev3.8: 기운 핀 안 30 % 시위 선 (x·y 가 z 의 함수, fin_spar_x / fin_y). 소켓 보스는 이 선을 따라 L 190 (A-5)"},
            "stab_rod_end_y": T2y + 6.7,   # 수평판 봉 소켓 끝 |y| (개념 292.5)
        })
    return d


def fin_piece_box(g) -> dict:
    """핀 + 굽힘 + 포드 한 조각 경계 상자 (출력 240 점검용, 추정 — 실제는 parts_tail 메시).
    rev3.8: 핀이 기울고 후퇴해서 축 정렬 x 가 240 을 넘으므로 **z 축 회전을 허용** (대각 배치 허용, REQUIREMENTS 31행).
    포드·핀·굽힘·토막의 꼭짓점 점구름을 z 축으로 −45~45° 돌려 가장 작은 상자 (개념 CAD: R −28° → 198 × 199 × 234, TC B4)"""
    d = dims(g)
    yb, zB = float(g.wing.yb), float(g.boom.z)
    rp, tt = d["pod_D"] / 2, d["t"] / 2
    pts = []
    for x in (d["pod_x0"], d["te"]):
        for y in (yb - rp, yb + rp):
            for z in (zB - rp, d["pod_top"]):
                pts.append((x, y, z))
    if is_gv293(g):
        for z in (d["z_root"], d["z_bend0"]):
            for x in (fin_le_x(g, z), fin_te_x(g, z)):
                for dy in (-tt - 4.0, tt + 4.0):   # 뿌리 두께 늘림 4 포함 (보수)
                    pts.append((x, fin_y(g, z) + dy, z))
        for x in (d["xs"], d["te_top"]):
            for y in (d["stab_joint_y"], d["T2"][0]):
                for z in (d["z_chord"] - tt, d["z_chord"] + tt):
                    pts.append((x, y, z))
    else:
        for x in (d["fin_root_LE"], d["te"]):
            for z in (d["z_root"], d["z_chord"] + d["t"] / 2):
                pts.append((x, yb, z))
        for y in (d["stab_joint_y"], yb + max(d["t"] / 2, d["pod_D"] / 2)):
            pts.append((d["xs"], y, d["z_chord"]))
    zspan = max(q[2] for q in pts) - min(q[2] for q in pts)
    best = None
    for k in range(-45, 46):
        a = math.radians(k)
        xr = [x * math.cos(a) - y * math.sin(a) for x, y, _ in pts]
        yr = [x * math.sin(a) + y * math.cos(a) for x, y, _ in pts]
        bx = {"x": max(xr) - min(xr), "y": max(yr) - min(yr), "z": zspan, "rz_deg": k}
        if best is None or max(bx["x"], bx["y"]) < max(best["x"], best["y"]) - 1e-9:
            best = bx
    best["axis_aligned_xy"] = (round(max(q[0] for q in pts) - min(q[0] for q in pts), 1), round(max(q[1] for q in pts) - min(q[1] for q in pts), 1))
    best["ok"] = max(best["x"], best["y"], best["z"]) <= SP.PRINT_MAX
    best["note"] = "추정 (꼭짓점 상자). rz = 위에서 볼 때 반시계 + (물체 기준). 왼쪽 조각은 부호 반대"
    return best


def pod_screws(g) -> list[dict]:
    """포드 ↔ 붐 고정 M3×12 2개 (오른쪽): 포드 아랫면에서 +z, 붐 벽 Ø3.5 관통(드릴), 붐 속 PLA 플러그의 막힌 인서트"""
    d = dims(g)
    zb = float(g.boom.z) - d["pod_D"] / 2
    xs = (d["pod_x0"] + 35.0, d["tube_end_x"] - 25.0)
    return [{"id": f"tail_pod_R-{i + 1}", "pos": (x, float(g.wing.yb), zb), "dir": (0, 0, 1), "screw_len": POD_SCREW,
             "head_surface": "lower", "insert_in": "tail_boom_plug_R", "drill_boom": 3.5} for i, x in enumerate(xs)]


def stab_lap_sites(g) -> list[dict]:
    """수평판 이음 혀 x 와 이음 y (오른쪽 굽힘 이음 + 평판 조각 이음). 나사 M3×8 아랫면에서 곧게, 혀는 안쪽(−y 쪽) 조각이 가짐"""
    d = dims(g)
    # rev3.8: 혀 x = xs + 0.16c / 0.47c (봉 0.30c 와 승강타 힌지 0.70c 사이, 개념 v2 — TN 7-3). rev3.7: 0.15c / 0.55c
    fr = (0.16, 0.47) if is_gv293(g) else (0.15, 0.55)
    xs = (d["xs"] + fr[0] * d["ch"], d["xs"] + fr[1] * d["ch"])
    rod = d["stab_rod"]
    for x in xs:
        assert abs(x - rod["x"]) >= 6.5 + rod["D"] / 2 + 3.0, f"혀 x {x} 가 수평판 봉과 겹침"
        assert x + 6.5 < d["elev_hinge_x"] - 3.0, f"혀 x {x} 가 승강타 힌지와 겹침"
    ys = [y for y in d["stab_cuts"] if y > 0]
    return [{"y": y, "tongue_x": xs, "screw_len": LAP_SCREW, "head_surface": "lower"} for y in ys]


def servo_sites(g) -> dict:
    """꼬리 서보 자리 (오른쪽 기준). 크기는 iface_ctrl.SERVO_CLASS.
    rev3.8: 승강타 2개 elevator_R / elevator_L (수평판 R/L 조각, y ±ELEV_SERVO_Y, 혼 y 같음), 방향타 = 기운 핀 안쪽 면, 핀 스파 뒤
            (z = 포드 윗면 + RUD_SERVO_DZ). 옛 'elevator' 별칭은 4단계에서 지움 (rev3.7 경로에만 'elevator').
    rev3.7: 승강타 1 (y 0, 혼 y 20), 방향타 = 핀 뿌리 (포드 위 40)."""
    d = dims(g)
    import cadlib as _C
    import iface_ctrl as _CT

    def behind(rod_x, rod_D, k):   # 서보 칸 = 봉 바로 뒤 (parts_tail elev_servo / rudder_servo 와 같은 식), x = 칸 가운데
        x0 = rod_x + (rod_D + _C.BORE_CLR) / 2 + 1.5
        return x0 + (_CT.SERVO_CLASS[k]["L"] + 2 * _CT.SERVO_CLEAR) / 2
    if not is_gv293(g):
        return {"elevator": {"x": behind(d["stab_rod"]["x"], d["stab_rod"]["D"], "elevator"), "y": 0.0, "z": d["z_chord"], "horn_y": 20.0},
                "rudder": {"x": behind(d["fin_rod"]["x"], d["fin_rod"]["D"], "rudder"), "y": float(g.wing.yb), "z": d["pod_top"] + 40.0,
                           "horn_z": d["rud_z"][0] + 15.0}}
    xe = behind(d["stab_rod"]["x"], d["stab_rod"]["D"], "elevator")
    ye = float(getattr(g.tail, "ySvE", None) or ELEV_SERVO_Y)   # rev3.8 4단계: 원천 = computeDesign tail.ySvE (상수는 옛 geom 대비 기본값)
    cuts = d["stab_cuts"]
    assert cuts[2] + 20 < ye < cuts[3] - 20, f"승강타 서보 y {ye} 가 수평판 R 조각 ({cuts[2]}~{cuts[3]}) 끝에 너무 가까움"
    assert ye + 12.5 < SP.ELEV_KEY_Y, "승강타 서보가 승강타 키 y 를 넘음"
    zr = d["pod_top"] + RUD_SERVO_DZ
    out = {"elevator_R": {"x": xe, "y": ye, "z": d["z_chord"], "horn_y": ye, "piece": "tail_stab_R", "surface_piece": "tail_elev_in_R"},
           "elevator_L": {"x": xe, "y": -ye, "z": d["z_chord"], "horn_y": -ye, "piece": "tail_stab_L", "surface_piece": "tail_elev_in_L"},
           "rudder": {"x": behind(fin_spar_x(g, zr), d["fin_rod"]["D"], "rudder"), "y": fin_y(g, zr), "z": zr,
                      "horn_z": d["rud_z"][0] + 15.0, "face": "inboard (핀 사이 쪽)", "cant_deg": d["cant"]}}
    # rev3.8 4단계 (통합 담당): H4 별칭 out["elevator"] 지움 — 읽는 곳 (iface_ctrl·parts_tail·parts_small) 이 모두 elevator_R/L 로 바뀜
    return out


def elev_rods(g) -> list[dict]:
    """rev3.8 승강타 힌지봉 반쪽마다 1개 (계획서 A-3): y ELEV_ROD_IN (2.5) → T2y + 3, D컷 (토크 전달). 구멍은 |y| ELEV_BORE_STOP (2.0) 에서 막힘
    (가운데 끝 벽 1.5). 두 반쪽은 묶이지 않음 (TC A3) — 서보 2개가 각각 돌림. 봉 Ø = iface_ctrl.HINGE_ROD_D['elevator']"""
    import iface_ctrl as _CT
    d = dims(g)
    y1 = d["T2"][0] + ELEV_ROD_OUT if is_gv293(g) else d["elev_half_span"]
    out = []
    for sd, s in (("R", 1), ("L", -1)):
        out.append({"id": f"elev_rod_{sd}", "D": _CT.HINGE_ROD_D["elevator"], "dcut": True, "x_hinge": d["elev_hinge_x"], "z": d["z_chord"],
                    "y0": s * ELEV_ROD_IN, "y1": s * y1, "length": round(y1 - ELEV_ROD_IN, 1), "bore_stop_y": s * ELEV_BORE_STOP,
                    "note": "축 x = 힌지선 (parts_tail ROD_OFF 는 꼬리 담당), 가운데 끝 막힘, 바깥 끝은 핀 조각 소켓"})
    return out


def wire_path(g) -> list[dict]:
    """rev3.8 서보선 통로 Ø WIRE_D (Q13). 수평판은 자이로이드 3 % 라 모델 통로가 필요.
    4단계 (통합 담당, 꼬리 담당 보고 eb1cae8 요청 2): 실제 모델 경로로 바꿈 — 수평판·토막·굽힘·핀 위쪽은 시위 WIRE_U_STAB (봉 구멍 0.30 뒤 ·
    이음 혀 2 (0.47) 앞), 시위면에서 WIRE_W 위. 핀 아래쪽 (경로 높이 WIRE_Z_SWITCH[1] 아래) 은 시위 WIRE_U_FIN (방향타 서보 칸 뒤 · 힌지면 벽 앞).
    옛 점 (수평판 시위 0.20 · 핀 0.15) 은 수평판 봉 구멍과 이음 혀·인서트 위를 지나 쓰지 않았다.
    모델의 정확한 점열 (서보 칸 안 굽이, 굽힘 6 등분, 시위면 법선 오프셋) 은 parts_tail.wire_points — 여기 점은 같은 규칙의 요약 (설명서·배선 길이용)."""
    if not is_gv293(g):
        return []
    d = dims(g)
    sv = servo_sites(g)
    zc = d["z_chord"]
    zw = zc + WIRE_W
    xw_s = d["xs"] + WIRE_U_STAB * d["ch"]
    C, T1, T2 = d["C"], d["T1"], d["T2"]
    mid = math.radians(45.0 + d["cant"] / 2)              # 굽힘 원호 가운데 각 (T1 쪽 cant ~ T2 쪽 90°)
    bm = (C[0] + d["Rbend"] * math.cos(mid), C[1] + d["Rbend"] * math.sin(mid))

    def xu(z, u):
        return fin_le_x(g, z) + u * (fin_te_x(g, z) - fin_le_x(g, z))
    za = min(WIRE_Z_SWITCH[0], T1[1] - 5.0)
    zb = min(WIRE_Z_SWITCH[1], za - 10.0)
    zl = d["z_root"] + 10.0
    xt = d["tube_end_x"]
    pts = [("servo_E_R", (sv["elevator_R"]["x"], sv["elevator_R"]["y"], zw)),
           ("stab_turn", (xw_s, sv["elevator_R"]["y"] + 40.0, zw)),
           ("stab_C_R_cut", (xw_s, d["stab_cuts"][2], zw)) if d["stab_cuts"][2] > sv["elevator_R"]["y"] + 40.0 else None,
           ("stab_R_fin_cut", (xw_s, d["stab_joint_y"], zw)),
           ("bend_T2", (xu(T2[1], WIRE_U_STAB), T2[0], T2[1] + WIRE_W)),
           ("bend_mid", (xu(bm[1], WIRE_U_STAB), bm[0], bm[1])),
           ("bend_T1", (xu(T1[1], WIRE_U_STAB), T1[0], T1[1])),
           (f"fin_z{za:g}", (xu(za, WIRE_U_STAB), fin_y(g, za), za)),
           (f"fin_z{zb:g}", (xu(zb, WIRE_U_FIN), fin_y(g, zb), zb)),
           ("fin_root", (xu(zl, WIRE_U_FIN), fin_y(g, zl), zl)),
           ("pod", (xt + 6.0, float(g.wing.yb), float(g.boom.z) + 6.0)),
           ("boom_entry", (xt - 4.0, float(g.wing.yb), float(g.boom.z)))]
    pr = [(n, tuple(round(v, 2) for v in q)) for n, q in (p for p in pts if p)]
    return [{"id": "wire_R", "D": WIRE_D, "points": pr, "carries": ["승강타 R 서보", "방향타 R 서보 (핀 아래쪽에서 합류)"],
             "u_stab": WIRE_U_STAB, "u_fin": WIRE_U_FIN, "w": WIRE_W, "z_switch": WIRE_Z_SWITCH,
             "note": "Q13 기본 (DECISIONS 2026-10-11). 모델 점열 = parts_tail.wire_points (같은 규칙). 붐 속 = 리프트 전원선과 같은 관"},
            {"id": "wire_L", "D": WIRE_D, "points": [(n, (q[0], -q[1], q[2])) for n, q in pr],
             "carries": ["승강타 L 서보", "방향타 L 서보"], "note": "wire_R 의 y 거울"}]


def summary(g) -> dict:
    out = {"dims": dims(g), "fin_piece_box": fin_piece_box(g), "pod_screws": pod_screws(g),
           "stab_lap": stab_lap_sites(g), "servo": servo_sites(g)}
    if is_gv293(g):
        out.update({"elev_rods": elev_rods(g), "wire_path": wire_path(g), "elev_cuts": SP.elev_cuts(g),
                    "elev_knuckle_y": SP.ELEV_KNUCKLE_Y, "piece_names_rev38": SP.tail_piece_names_rev38()})
    return out


if __name__ == "__main__":
    import json
    import geom
    print(json.dumps(summary(geom.load()), indent=1, ensure_ascii=False, default=float))
