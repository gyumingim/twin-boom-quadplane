"""make_coupons.py — rev3.8 시편 STL (계획서 design/cad/REV3_8_PLAN.md 1.5단계, 통합 담당 2026-10-11)

시험은 **사용자 할 일** (PROGRESS.md '사용자 할 일', [확인 필요] Q5·Q6·Q15). 결과가 나오면 fus_common.BOND_GAP / BOND_L / HATCH_NOSE_TONGUE 값을 바꾼다.
시편 때문에 2·3단계 구현을 멈추지 않는다 (사용자 지시 2026-10-11).

  A. 접착 이음 링 (CR-B1, design/research/bonding/BOND_DESIGN.md 4절):
     x 650.7 포드 단면 (computeDesign 둥근 사각형 — 렌즈 구간 없음) 실물 크기. 받는 링 R (외피 0.45, 높이 30, 먼 끝 잡이 띠 2 × 6) +
     내미는 링 S (외피 0.45 높이 25 + 깃 3 + 슬리브 1.2 × L, 먼 끝 잡이 띠). A10-12 · A15-12 · A20-12 · A15-6 · A15-9, 대조 C0 (외피 링 60, 양 끝 잡이 띠).
  H. 해치 A 앞 혀 ↔ 기수 지붕 덧판 (CR-H1, 개념 concepts/wide_hatch HN 1·4절): 기수 x 3~32 외피 + 덧판 (x 6~12.6, |y| 11, 1.0) =
     고정 쪽, 해치 A 앞부분 (x 12.9~32, 이음선 z 20 위) + 앞 혀 (x 7~24, |y| 8, inset 1.95~3.95, 틈 0.5) = 해치 쪽.
  L. 걸쇠 자리 (CR-H2, design/research/hatch_latch/LATCH_OPTIONS.md, fus_common.LATCH): 옆면 평판 (x 233 의 평평한 옆면 근사) 두 장 —
     동체 쪽 (z −20 ~ 19.7, 본체 보스 2 + 둘레 턱) / 해치 B 쪽 (z 20.3 ~ 40, 걸이판 보스 2). 실물 걸쇠를 대고 구멍·행정·레버 공간을 확인.

단면은 geom (computeDesign) 둥근 사각형 근사 — 실제 동체 OML (parts_fus_shell.Oml) 과 1 mm 안쪽 차이가 있을 수 있음 (추정).
모든 치수는 fus_common (BOND_* · LATCH · HATCH_*) 과 geom 에서 읽는다. 출력: 같은 폴더 *.stl + coupons.json.
사용: cd design/cad && python coupons/make_coupons.py
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import geom  # noqa: E402
import fus_common as FC  # noqa: E402
from build123d import (Box, Cylinder, Plane, Pos, RectangleRounded, Rot, Solid, Vector, export_stl)  # noqa: E402

T_SKIN = 0.45          # 동체 외피 (cadlib T_SKIN 0.44~0.45, 벽 1줄)
GRIP_T, GRIP_H = 2.0, 6.0
RING_R_H = 30.0
RING_S_SKIN_H = 25.0
C0_H = 60.0
X_RING = 650.7         # 꼬리 ↔ 중앙 조각 이음 (BOND_DESIGN 4-1)
TOL = 0.02             # STL 처짐 (mm)


def rr_solid(sec, inset, z0, z1):
    """둥근 사각형 단면 (geom fus_at: w, zt, zb, rc) 을 inset 만큼 안으로 줄여 z0..z1 로 세운 솔리드 (시편 좌표: 단면 = XY, 동체 x → z)"""
    w, zt, zb, rc = sec["w"] - inset, sec["zt"] - inset, sec["zb"] + inset, max(0.3, sec["rc"] - inset)
    f = RectangleRounded(2 * w, zt - zb, min(rc, w - 0.01, (zt - zb) / 2 - 0.01)).faces()[0]
    f = Pos(0, (zt + zb) / 2, z0) * f
    return Solid.extrude(f, Vector(0, 0, z1 - z0))


def band(sec, i0, i1, z0, z1):
    """inset i0..i1 띠 (z0..z1)"""
    return rr_solid(sec, i0, z0, z1) - rr_solid(sec, i1, z0 - 0.1, z1 + 0.1)


def ring_pair(sec, gap, L):
    """(R, S, meta). R: 접합면 z=0 (베드), 먼 끝 z 24..30 에 잡이 띠. S: 먼 끝 z 0..6 잡이 띠 (베드), 깃 z 25..28, 슬리브 z 28..28+L"""
    T = T_SKIN
    R = band(sec, 0.0, T, 0.0, RING_R_H) + band(sec, T - 0.05, T + GRIP_T, RING_R_H - GRIP_H, RING_R_H)
    zs = RING_S_SKIN_H + FC.BOND_COLLAR_L
    S = (band(sec, 0.0, T, 0.0, zs)
         + band(sec, T - 0.05, T + GRIP_T, 0.0, GRIP_H)
         + band(sec, T - 0.2, T + gap + FC.BOND_T, RING_S_SKIN_H, zs)          # 깃 (자기 외피 ↔ 슬리브)
         + band(sec, T + gap, T + gap + FC.BOND_T, zs - 0.1, zs + L))          # 슬리브
    return R, S, {"gap": gap, "L": L, "R_h": RING_R_H, "S_skin_h": RING_S_SKIN_H, "collar": FC.BOND_COLLAR_L, "sleeve_t": FC.BOND_T,
                  "fit": "S 슬리브를 R 의 z=0 쪽 (접합면) 에 끼움 → 접합면끼리 맞닿음"}


def skin_loft(g, x0, x1, inset_out, inset_in, n=16):
    """기수 외피 (x0..x1) 를 inset_out..inset_in 띠로 — x 단면 로프트 (시편 좌표 = 기체 좌표)"""
    def sec_face(x, inset):
        s = g.fus_at(x)
        w, zt, zb, rc = s.w - inset, s.zt - inset, s.zb + inset, max(0.3, s.rc - inset)
        f = RectangleRounded(2 * w, zt - zb, min(rc, w - 0.01, (zt - zb) / 2 - 0.01))
        pl = Plane(origin=(x, 0, (zt + zb) / 2), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
        return pl.location * f.faces()[0]
    xs = [x0 + (x1 - x0) * k / n for k in range(n + 1)]
    outer = Solid.make_loft([sec_face(x, inset_out).outer_wire() for x in xs])
    inner = Solid.make_loft([sec_face(x, inset_in).outer_wire() for x in xs])
    return outer - inner


def hatch_nose(g):
    """H 시편: 고정 쪽 (기수 외피 + 지붕 덧판) / 해치 쪽 (A 앞부분 외피 + 앞 혀 + 목). 기체 좌표"""
    seam = FC.hatch_seam_z(g)
    nt = FC.HATCH_NOSE_TONGUE
    rx0, rx1 = nt["roof_plate_x"]
    x_lo, x_hi = 3.0, 32.0
    gap_edge = 0.3                                    # 고정 지붕 뒤끝 ↔ 해치 앞끝 틈
    skin = skin_loft(g, x_lo, x_hi, 0.0, T_SKIN)
    above = Pos((rx1 + x_hi + 5) / 2, 0, seam + 50) * Box(x_hi + 5 - rx1, 200, 100)     # x > rx1, z > seam
    fixed = skin - above
    doubler = skin_loft(g, rx0, rx1, T_SKIN - 0.05, T_SKIN + nt["roof_plate_t"]) & (Pos((rx0 + rx1) / 2, 0, 0) * Box(rx1 - rx0, 2 * nt["roof_plate_y_half"], 200))
    fixed = fixed + doubler
    hatch_skin = skin & (Pos((rx1 + gap_edge + x_hi + 5) / 2, 0, seam + 0.3 + 50) * Box(x_hi + 5 - rx1 - gap_edge, 200, 100))
    i0, i1 = nt["inset"]
    tongue = skin_loft(g, nt["x"][0], nt["x"][1], i0, i1) & (Pos(sum(nt["x"]) / 2, 0, 0) * Box(nt["x"][1] - nt["x"][0], 2 * nt["y_half"], 200))
    tongue = tongue & (Pos(0, 0, 50) * Box(400, 400, 100))   # 위쪽 (지붕 밑) 만: z > 0
    neck = skin_loft(g, nt["neck_x_min"], nt["x"][1], T_SKIN - 0.05, i0 + 0.05) & (Pos((nt["neck_x_min"] + nt["x"][1]) / 2, 0, 0) * Box(nt["x"][1] - nt["neck_x_min"], 2 * nt["y_half"], 200))
    neck = neck & (Pos(0, 0, seam + 0.3 + 50) * Box(400, 400, 100))
    hatch = hatch_skin + tongue + neck
    meta = {"x": (x_lo, x_hi), "roof_plate": {"x": (rx0, rx1), "y_half": nt["roof_plate_y_half"], "t": nt["roof_plate_t"]},
            "tongue": {"x": nt["x"], "y_half": nt["y_half"], "inset": nt["inset"], "neck_x_min": nt["neck_x_min"]},
            "gap_tongue_roof_inset": round(i0 - (T_SKIN + nt["roof_plate_t"]), 2), "edge_gap": gap_edge, "seam_z": seam,
            "test": "해치 쪽을 8° 이하로 기울여 혀를 지붕 밑에 넣고 내림 → 들림·흔들림·걸림, 뒤로 6 mm 빼서 빠지는지"}
    return fixed, hatch, meta


def latch_plates(g):
    """L 시편: 옆면 평판 두 장 (x 233 평평한 옆면, 외피 0.45 + 가장자리 테 2 × 3). 시편 좌표: u = 기체 x − 걸쇠 x, v = 기체 z, 판 바깥면 = w 0"""
    L = FC.LATCH
    site = FC.latch_sites(g)[0]
    seam = FC.hatch_seam_z(g)
    zb, zk = site["z_body_row"], site["z_keeper_row"]
    U = 22.0
    rim = (2.0, 3.0)                                   # 테 폭 × 높이 (안쪽으로) — 0.45 판을 다루기 쉽게 (시편만)
    led = FC.HATCH_LEDGE
    boss_depth = 6.7 + 1.0                             # 인서트 막힌 구멍 6.7 + 바닥 1.0 (REQUIREMENTS 33행), 겉면에서
    boss_d = max(L["boss_d_min"], 8.0)

    def plate(v0, v1):
        p = Pos(0, (v0 + v1) / 2, -T_SKIN / 2) * Box(2 * U, v1 - v0, T_SKIN)
        fr = (Pos(0, (v0 + v1) / 2, -rim[1] / 2) * Box(2 * U, v1 - v0, rim[1])) - (Pos(0, (v0 + v1) / 2, -rim[1] / 2) * Box(2 * U - 2 * rim[0], v1 - v0 - 2 * rim[0], rim[1] + 1))
        return p + fr

    def bosses(v, pitch):
        out = None
        for k in (-1, 1):
            b = Pos(k * pitch / 2, v, -boss_depth / 2) * Cylinder(boss_d / 2, boss_depth)
            h = Pos(k * pitch / 2, v, -6.7 / 2 + 0.01) * Cylinder(4.2 / 2, 6.7 + 0.02)            # 인서트 Ø4.2 × 6.7 (겉면에서)
            ch = Pos(k * pitch / 2, v, -0.5) * Cylinder(4.2 / 2 + 1.0, 1.0)                          # 입구 모따기 1 (근사: 단)
            s = b - h - ch
            out = s if out is None else out + s
        return out
    lo = plate(-20.0, seam - 0.3) + bosses(zb, L["body_pitch"])
    shelf = Pos(0, seam - 0.3 - led["t"] / 2, -(T_SKIN + led["w"]) / 2) * Box(2 * U - 2 * rim[0], led["t"], T_SKIN + led["w"])   # 둘레 턱 3.5 × 1.6
    lo = lo + shelf
    hi = plate(seam + 0.3, seam + 20.0) + bosses(zk, L["keeper_pitch"])
    meta = {"x_latch": site["x"], "z_body_row": zb, "z_keeper_row": zk, "row_dist": round(zk - zb, 2), "body_pitch": L["body_pitch"],
            "keeper_pitch": L["keeper_pitch"], "insert": "Ø4.2 × 6.7 막힌 (겉면에서 넣음)", "boss": {"d": boss_d, "depth_from_outer": boss_depth},
            "seam_z": seam, "gap_at_seam": 0.6, "rim": rim,
            "test": "실물 걸쇠 (Savigny 40018 IB 또는 대체품) 를 대고 M3×8 로 조여 잠금 → 두 판이 당겨 붙는지 (행정), 레버가 열린 자리 반경, 구멍 위치 오차"}
    return lo, hi, meta


def main() -> int:
    t0 = time.time()
    g = geom.load()
    out = {"generated": time.strftime("%Y-%m-%dT%H:%M:%S"), "by": "통합 담당 (rev3.8 1단계)", "units": "mm",
           "inputs": {"BOND_GAP_now": FC.BOND_GAP, "BOND_L_now": FC.BOND_L, "BOND_T": FC.BOND_T, "BOND_COLLAR_L": FC.BOND_COLLAR_L,
                      "geom": str(getattr(g, "path", "geom_2050.json")), "x_ring": X_RING},
           "files": {}}
    sec = {k: float(v) for k, v in g.fus_at(X_RING).items()}
    out["ring_section"] = sec
    for gap, L in ((0.10, 12.0), (0.15, 12.0), (0.20, 12.0), (0.15, 6.0), (0.15, 9.0)):
        nm = f"A{int(round(gap * 100)):02d}-{int(L)}"
        R, S, m = ring_pair(sec, gap, L)
        for part, sol in (("R", R), ("S", S)):
            f = HERE / f"coupon_bond_{nm}_{part}.stl"
            export_stl(sol, str(f), tolerance=TOL)
            out["files"][f.name] = {"volume_mm3": round(sol.volume, 1), "mass_g_PLA": round(sol.volume * 1.24e-3, 1), **m}
    C0 = band(sec, 0.0, T_SKIN, 0.0, C0_H) + band(sec, T_SKIN - 0.05, T_SKIN + GRIP_T, 0.0, GRIP_H) + band(sec, T_SKIN - 0.05, T_SKIN + GRIP_T, C0_H - GRIP_H, C0_H)
    f = HERE / "coupon_bond_C0_control.stl"
    export_stl(C0, str(f), tolerance=TOL)
    out["files"][f.name] = {"volume_mm3": round(C0.volume, 1), "mass_g_PLA": round(C0.volume * 1.24e-3, 1), "what": "이음 없는 대조 링 (외피만, 양 끝 잡이 띠)"}
    fixed, hatch, mh = hatch_nose(g)
    for nm, sol in (("fixed", fixed), ("hatch", hatch)):
        f = HERE / f"coupon_hatch_nose_{nm}.stl"
        export_stl(sol, str(f), tolerance=TOL)
        out["files"][f.name] = {"volume_mm3": round(sol.volume, 1), "mass_g_PLA": round(sol.volume * 1.24e-3, 1), "valid": sol.is_valid, **mh}
    lo, hi, ml = latch_plates(g)
    for nm, sol in (("fuselage", lo), ("hatch", hi)):
        f = HERE / f"coupon_latch_{nm}.stl"
        export_stl(sol, str(f), tolerance=TOL)
        out["files"][f.name] = {"volume_mm3": round(sol.volume, 1), "mass_g_PLA": round(sol.volume * 1.24e-3, 1), "valid": sol.is_valid, **ml}
    out["total_PLA_g"] = round(sum(v["mass_g_PLA"] for v in out["files"].values()), 1)
    out["seconds"] = round(time.time() - t0, 1)
    (HERE / "coupons.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    print(json.dumps({k: v["mass_g_PLA"] for k, v in out["files"].items()}, ensure_ascii=False), out["total_PLA_g"], "g", out["seconds"], "s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
