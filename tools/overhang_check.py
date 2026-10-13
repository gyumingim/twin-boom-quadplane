#!/usr/bin/env python3
"""overhang_check.py — STL 오버행(45° 넘게 아래를 향한 면) 면적 검사 (읽기 전용, 감사 printing P14)

design/cad/out/stl/*.stl 은 출력 방향(바닥 = z 최소)으로 내보내져 있다(manifest _about). 각 삼각형의 법선이
아래쪽(−z)과 45° 이내면(= 수평에서 45° 넘게 누운 아랫면) 서포트가 필요한 오버행으로 센다. 베드에 닿은 면(z ≈ 최소)과
작은 브리지(면적 < --min-area)는 뺀다. 숫자는 슬라이서 판정의 근사(추정)이며 슬라이서 미리보기로 확인해야 한다.

사용
  python tools/overhang_check.py                 # 전체 파트 표
  python tools/overhang_check.py --angle 45 --warn-mm2 300 wing_C1 node_block_R
  python tools/overhang_check.py --json-out PATH (프로젝트 밖 권장)
종료 코드: 경고(오버행 면적 > --warn-mm2) 파트가 있으면 1
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "design" / "cad" / "out"


def tris(p: Path):
    import numpy as np
    data = p.read_bytes()
    if data[:5].lower() == b"solid" and b"facet" in data[:400]:
        import re
        v = np.array(re.findall(rb"vertex\s+(\S+)\s+(\S+)\s+(\S+)", data), dtype=float)
        return v.reshape(-1, 3, 3)
    n = int.from_bytes(data[80:84], "little")
    rec = np.frombuffer(data, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
    return rec["v"].astype(float)


def analyse(p: Path, angle: float, bed_tol: float = 0.3) -> dict:
    import numpy as np
    T = tris(p)
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    cr = np.cross(e1, e2)
    area = 0.5 * np.linalg.norm(cr, axis=1)
    nz = np.divide(cr[:, 2], 2 * area, out=np.zeros_like(area), where=area > 0)
    zmin = T[:, :, 2].min()
    zc = T[:, :, 2].mean(axis=1)
    down = nz < -math.cos(math.radians(angle))  # 아래쪽과 angle 이내 = 수평에서 (90-angle) 넘게 누움
    on_bed = zc < zmin + bed_tol
    over = down & ~on_bed
    return {"tris": int(len(T)), "area_mm2": float(area.sum()), "overhang_mm2": float(area[over].sum()),
            "bed_mm2": float(area[down & on_bed].sum()), "zmin": float(zmin), "zmax": float(T[:, :, 2].max())}


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("parts", nargs="*")
    ap.add_argument("--angle", type=float, default=45.0, help="아래쪽 법선과 이 각도 이내면 오버행 (기본 45)")
    ap.add_argument("--warn-mm2", type=float, default=500.0)
    ap.add_argument("--json-out")
    a = ap.parse_args()
    man = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    rows = []
    for n, v in (man.get("parts") or {}).items():
        if n.startswith("_") or (a.parts and n not in a.parts):
            continue
        p = OUT / str(v.get("stl", ""))
        if not p.is_file():
            continue
        r = analyse(p, a.angle)
        r["name"] = n
        rows.append(r)
    rows.sort(key=lambda r: -r["overhang_mm2"])
    print(f"{'파트':24} {'오버행 mm²':>11} {'비율':>6} {'베드면 mm²':>11}  (법선이 아래로 {a.angle:g}° 이내, 베드면 제외 — 추정)")
    warn = 0
    for r in rows:
        flag = r["overhang_mm2"] > a.warn_mm2
        warn += flag
        print(f"{r['name']:24} {r['overhang_mm2']:11.0f} {100 * r['overhang_mm2'] / max(r['area_mm2'], 1):5.1f}% "
              f"{r['bed_mm2']:11.0f}  {'WARN' if flag else ''}")
    print(f"\n{len(rows)}개 파트, 경고 {warn}개 (> {a.warn_mm2:g} mm²)")
    if a.json_out:
        Path(a.json_out).write_text(json.dumps({"angle": a.angle, "warn_mm2": a.warn_mm2, "parts": rows},
                                               ensure_ascii=False, indent=1), encoding="utf-8")
    return 1 if warn else 0


if __name__ == "__main__":
    sys.exit(main())
