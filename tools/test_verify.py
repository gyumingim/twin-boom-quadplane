#!/usr/bin/env python3
"""test_verify.py — verify.py 변형(mutation) 시험: 일부러 틀린 CAD 출력물을 넣으면 FAIL 이 나는지 (감사 agents A6)

임시 폴더에 가짜 design/cad/out (manifest.json, screw_audit.json, STL)을 만들고
  python tools/verify.py --only cad --cad-out <임시> --baseline <없음> --json-out <임시>
를 돌려, 넣은 결함마다 기대한 점검이 FAIL(또는 WARN)을 내는지 본다. 프로젝트 파일은 쓰지 않는다.
사용: python tools/test_verify.py
"""
from __future__ import annotations

import json
import math
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def box_stl(path: Path, lx: float, ly: float, lz: float, rz_deg: float = 0.0) -> None:
    c, s = math.cos(math.radians(rz_deg)), math.sin(math.radians(rz_deg))
    P = [(x, y, z) for x in (0, lx) for y in (0, ly) for z in (0, lz)]
    P = [(x * c - y * s, x * s + y * c, z) for x, y, z in P]
    F = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    with open(path, "wb") as f:
        f.write(b"\0" * 80 + struct.pack("<I", len(F)))
        for a, b, d in F:
            f.write(struct.pack("<3f", 0, 0, 0) + b"".join(struct.pack("<3f", *P[i]) for i in (a, b, d)) + b"\0\0")


def part(name, size, bbox_print, material="PLA", rz=0.0, vol=50000.0, fits=True, meta=None):
    return {"name": name, "material": material, "rz": rz, "bbox_datum": {"size": size}, "bbox_print": bbox_print,
            "fits_bed": fits, "volume_mm3": vol, "stl": f"stl/{name}.stl", "time": "2099-01-01T00:00:00", "meta": meta or {}}


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="verify_mut_") as td:
        out = Path(td) / "out"
        (out / "stl").mkdir(parents=True)
        parts = {
            "ok_part": part("ok_part", [100, 50, 20], [100, 50, 20]),
            "too_big_241": part("too_big_241", [241, 20, 10], [241, 20, 10], fits=True),       # 플래그는 True 로 속임
            "lw_part": part("lw_part", [100, 50, 20], [100, 50, 20], material="LW"),
            "tiny_part": part("tiny_part", [12, 12, 5], [12, 12, 5], vol=400.0, meta={"x_range": [480, 715]}),
            "diag_only": part("diag_only", [250, 20, 10], [226.5, 142.3, 10], rz=30.0),
            "rot_but_fits": part("rot_but_fits", [200, 20, 10], [183.2, 117.3, 10], rz=30.0),
        }
        for n, v in parts.items():
            sz = v["bbox_datum"]["size"]
            box_stl(out / "stl" / f"{n}.stl", *sz, rz_deg=v["rz"])
        (out / "manifest.json").write_text(json.dumps({"parts": parts}), encoding="utf-8")
        (out / "screw_audit.json").write_text(json.dumps({
            "ok": True, "n_screws": 3, "n_violations": 0, "n_warnings": 0,
            "counts_by_length": {"M3x8": 1, "M3x10": 1, "unknown": 1}}), encoding="utf-8")
        (out / "driver_path_check.json").write_text(json.dumps({"ok": True, "n_screws": 2, "n_blocked": 0}), encoding="utf-8")
        res = Path(td) / "v.json"
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        subprocess.run([sys.executable, str(ROOT / "tools" / "verify.py"), "--only", "cad", "--cad-out", str(out),
                        "--baseline", str(Path(td) / "none.json"), "--json-out", str(res)],
                       capture_output=True, text=True, encoding="utf-8", env=env, cwd=ROOT)
        rows = {r["name"]: r for r in json.loads(res.read_text(encoding="utf-8"))["results"]}

    expect = [
        ("파트 241 mm (fits_bed 플래그가 True 여도)", "manifest fits_bed (240 mm)", "FAIL", "too_big_241"),
        ("LW 재료", "manifest 재료 = 일반 PLA", "FAIL", "lw_part"),
        ("12×12×5 조각", "조각 의심 (부피·크기·x_range)", "FAIL", "tiny_part"),
        ("대각 배치 파트는 허용(막지 않음)", "베드 배치 회전 rz≠0 (대각 허용)", "PASS", "diag_only"),
        ("M3×10 · 길이 미기록", "나사 길이 기록 (8/12/20 만)", "FAIL", "M3x10"),
        ("도구 사이 나사 수 다름", "도구 사이 나사 수 일치", "WARN", "screw_audit 3"),
    ]
    fails = 0
    for what, key, want, needle in expect:
        r = rows.get(key)
        ok = bool(r) and r["status"] == want and needle in r["detail"]
        fails += not ok
        print(f"  [{'PASS' if ok else 'FAIL'}] {what}: {key} → {r['status'] if r else '없음'} (기대 {want})"
              + ("" if ok else f" | {r['detail'][:150] if r else ''}"))
    ok_clean = all("ok_part" not in (rows.get(k) or {}).get("detail", "") for k, *_ in
                   [("manifest 재료 = 일반 PLA",), ("조각 의심 (부피·크기·x_range)",), ("manifest fits_bed (240 mm)",)])
    fails += not ok_clean
    print(f"  [{'PASS' if ok_clean else 'FAIL'}] 정상 파트는 지적하지 않음")
    print(f"verify mutation test: {'PASS' if not fails else 'FAIL'} ({fails} 실패)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
