"""iface_gear.py — PLA 착륙장치 아치 ↔ 동체 볼트 인터페이스 (rev3.1, 통합 담당)

소유: 통합 담당. 소품 담당(parts_small: 아치 패드·카운터보어)과 동체 담당(parts_fus_internal: 반 격벽 보스·인서트)이 같은 값을 읽는다.
rev3 에서 갈라진 것: 소품 = M3×20, 동체 문서 = M3×12, 볼트 y ±40 2개/아치 (PROGRESS "사용자 결정 필요 (3)", reviews/rev3_fus_build.md 7.3·8.1-4).
rev3.1 결정 (통합 담당, 인터페이스 값):
  * 볼트 = **M3×20** (나사 3종 안). 아래에서 위로: 아치 패드 카운터보어 Ø6 × 3.2 (머리 플러시) → 패드 → 동체 바닥 → 반 격벽 보스 인서트 (막힌 6.7).
  * **아치당 4개** (x ± 12, y ± 38): 한 발 착지 때 먼 볼트 인장 518 N (rev3 8.1 kg, 2개) → 약 288 N (8.55 kg, 4개, 추정). 바닥 평평한 반폭은 x 370 에서 33,
    x 600 에서 28 이라 y 를 더 벌리면 모서리 곡면으로 올라감 → y 는 ±38 (rev3 ±40 과 거의 같은 자리, 입구는 반경 5.2 둘레 최고점) 으로 두고 개수를 늘림.
  * 패드 두께 = 3.2 + 20 − 물림 6.4 − (입구 ↔ 겉면 틈) → gear_bolts(g)['pad_t'] (x 370 ≈ 15, x 600 ≈ 14, 추정 — 동체 OML 은 geom fus_at 근사).
  * 출력: 아치 = 블록류 자이로이드 (cadlib.SLICER_PROFILES['gear'] 벽 4 + 5 %), 볼트 패드 = modifier 100 %.
하중 (추정, 동체 보고서와 같은 가정): 착지 4 g × 1.5 × mVtol (rev3.1 8.55 kg → 503 N), 아치 하나 ≤ 60 % = 302 N.
"""
from __future__ import annotations

import math

SCREW_LEN = 20
ENGAGE = 6.4            # 인서트 물림 (막힌 6.7 안)
CBORE = 3.2
DX = 12.0               # 아치 가운데 x 에서 앞뒤 볼트 간격 절반
DY = 38.0               # 볼트 y (좌우)
PER_ARCH = 4


def _floor_z(g, x: float, y: float) -> float:
    """동체 바닥 z (geom fus_at 근사: 평평한 바닥 + 모서리 반경 rc)"""
    f = g.fus_at(x)
    w, zb, rc = float(f["w"]), float(f["zb"]), float(f["rc"])
    yf = w - rc
    if abs(y) <= yf:
        return zb
    dy = min(rc, abs(y) - yf)
    return zb + rc - math.sqrt(max(0.0, rc * rc - dy * dy))


def gear_bolts(g) -> dict:
    gr = g.fus.gear
    out = []
    for xa in (float(gr.x1), float(gr.x2)):
        for dx in (-DX, DX):
            for sy in (-1, 1):
                x, y = xa + dx, sy * DY
                zs = _floor_z(g, x, y)
                ze = max(_floor_z(g, x + 5.2 * math.cos(t), y + 5.2 * math.sin(t)) for t in [k * math.pi / 6 for k in range(12)])
                gap = ze - zs
                out.append({"arch_x": xa, "pos_surface": (round(x, 2), round(y, 2), round(zs, 2)), "z_entry": round(ze, 2),
                            "dir": (0, 0, 1), "screw_len": SCREW_LEN, "head_surface": "lower (arch pad)",
                            "pad_t": round(CBORE + SCREW_LEN - ENGAGE - gap, 2)})
    load = 4 * 1.5 * float(g.inputs.mVtol) * 9.81
    arch = 0.6 * load
    far = arch * 145.0 / (2 * DY) / 2
    return {"screw": f"M3x{SCREW_LEN}", "per_arch": PER_ARCH, "sites": out,
            "load_N": {"landing_total": round(load), "one_arch": round(arch), "far_bolt_one_foot": round(far)},
            "supersedes": "rev3 소품 M3×20 ×2 (y ±40) / 동체 문서 M3×12 → rev3.1 M3×20 ×4 (x ±12, y ±38)"}


if __name__ == "__main__":
    import json
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import geom
    print(json.dumps(gear_bolts(geom.load()), indent=1, ensure_ascii=False))
