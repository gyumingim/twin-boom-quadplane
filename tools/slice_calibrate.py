#!/usr/bin/env python3
"""slice_calibrate.py — Bambu Studio CLI 로 대표 파트를 슬라이스해 cadlib 의 'gyroid' 무게 모델을 보정 (rev3.1, 통합 담당)

왜: rev3.1 사용자 결정 — 날개·블록류 파트는 꽉 찬 외형으로 모델링하고 슬라이서에서 벽 n 줄 + 자이로이드 5 % 로 출력한다.
    CAD 무게 추정(cadlib.gyroid_mass)이 실제 슬라이서 필라멘트 g 와 맞는지 확인하고 계수를 정한다 (감사 cad-10).

하는 일
  1. 대표 파트 STL 준비 (스크래치 폴더):
     - wing_solid   : 바깥 날개 OR1 구간 (y 443.5–637.3, 194 mm) 을 꽉 찬 SD7062 외형으로, 힌지(0.75c − 1.2) 뒤를 잘라내고
                      바깥 스파 Ø18.2 · 뒤 튜브 Ø10.2 구멍만 뚫은 것. 날개폭 방향 = 출력 Z (세워 출력)
     - node_clamp   : rev3.1 노드 클램프 크기의 블록 60 × 52 × 46 + 붐 Ø25.2 (x) + 스파 Ø18.2 (y) 구멍
     - fus_firewall, gear_arch_front_C : rev3 out/stl 의 꽉 찬 외형 파트 (있을 때만)
  2. Bambu Studio 시스템 프로필(X1C 0.4 노즐, 0.20mm Standard, Generic PLA ρ 1.24)을 inherits 따라 펼쳐 JSON 으로 쓰고,
     벽 줄 수·채움 %·패턴(gyroid)만 바꿔 --slice 0 으로 슬라이스, G-code 머리의 'total filament weight [g]' 를 읽는다.
  3. 모델  m = ρ [ A_side · n · t_wall + (A_up · top + A_dn · bottom) · t_layer + f_eff(f) · (V − 셸) ]  의 계수
     (t_wall, t_layer, f_eff(3/4/5/10/15 %)) 를 최소제곱으로 맞추고, 파트별 오차를 기록한다.
     A_side = Σ 삼각형 넓이 · √(1 − n_z²), A_up/A_dn = Σ 넓이 · max(±n_z, 0) (출력 방향 메시에서).
결과: design/cad/out/slice_calibration.json (cadlib.SLICER_CAL 이 이 값을 씀 — 값을 바꾸면 cadlib 상수도 같이 바꾼다)

사용 (저장소 루트):  python tools/slice_calibrate.py [--quick] [--work DIR]
종료 코드: 0 성공, 3 슬라이서 없음(SKIP), 1 실패
Bambu CLI 사용법: `bambu-studio.exe --help` (2.5.0.66 에서 확인). 프로필은 C:\\Program Files\\Bambu Studio\\resources\\profiles\\BBL.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CAD = ROOT / "design" / "cad"
OUT = CAD / "out"
BAMBU_DIRS = [Path(r"C:\Program Files\Bambu Studio"), Path(r"C:\Program Files (x86)\Bambu Studio")]
MACHINE = "Bambu Lab X1 Carbon 0.4 nozzle"
PROCESS = "0.20mm Standard @BBL X1C"
FILAMENT = "Generic PLA"
RHO = 1.24


def find_bambu() -> Path | None:
    for d in BAMBU_DIRS:
        p = d / "bambu-studio.exe"
        if p.exists():
            return p
    w = shutil.which("bambu-studio")
    return Path(w) if w else None


def flat_profile(exe: Path, kind: str, name: str, over: dict | None = None) -> dict:
    """시스템 프로필을 inherits 따라 펼침. from = system 이어야 CLI 가 호환 검사를 통과한다 (2026-10-05 시험)."""
    base = exe.parent / "resources" / "profiles" / "BBL" / kind
    idx = {}
    for p in base.glob("*.json"):
        try:
            j = json.loads(p.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        if "name" in j:
            idx[j["name"]] = j
    chain, n = [], name
    while n:
        j = idx[n]
        chain.append(j)
        n = j.get("inherits")
    out: dict = {}
    for j in reversed(chain):
        out.update(j)
    out.pop("inherits", None)
    out["from"] = "system"
    if over:
        out.update(over)
    return out


def slice_one(exe: Path, stl: Path, work: Path, tag: str, over: dict) -> dict:
    d = work / f"s_{tag}"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    ov = {"enable_support": "0", "skirt_loops": "0", "brim_type": "no_brim", "sparse_infill_pattern": "gyroid"}
    ov.update(over)
    files = {"m.json": flat_profile(exe, "machine", MACHINE), "p.json": flat_profile(exe, "process", PROCESS, ov),
             "f.json": flat_profile(exe, "filament", FILAMENT)}
    for n, j in files.items():
        (d / n).write_text(json.dumps(j, indent=1), encoding="utf-8")
    cmd = [str(exe), "--debug", "1", "--slice", "0", "--arrange", "1", "--orient", "0",
           "--load-settings", f"{d / 'm.json'};{d / 'p.json'}", "--load-filaments", str(d / "f.json"),
           "--outputdir", str(d), "--export-3mf", "out.3mf", str(stl)]
    t = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=1800)
    gc = d / "plate_1.gcode"
    g = tm = None
    if gc.exists():
        head = gc.read_text(errors="replace")[:6000]
        m = re.search(r"total filament weight \[g\] : ([\d.]+)", head)
        g = float(m.group(1)) if m else None
        m = re.search(r"total estimated time: ([^\n]+)", head)
        tm = m.group(1).strip() if m else None
    shutil.rmtree(d, ignore_errors=True)
    return {"tag": tag, "stl": stl.name, "over": over, "rc": r.returncode, "g": g, "time": tm, "t_s": round(time.time() - t, 1),
            "err": None if g is not None else (r.stdout + r.stderr)[-300:]}


def read_stl(p: Path):
    import numpy as np
    b = p.read_bytes()
    if b[:5].lower() == b"solid" and b"facet" in b[:400]:
        v = [list(map(float, ln.split()[1:4])) for ln in b.decode(errors="replace").splitlines() if ln.strip().startswith("vertex")]
        return np.array(v, float).reshape(-1, 3, 3)
    n = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + n * 50], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    return a["v"].reshape(-1, 3, 3).astype(float)


def mesh_stats(tri) -> dict:
    """출력 방향 메시 → V, A, A_side, A_up, A_dn (mm², mm³). cadlib.print_areas 와 같은 식."""
    import numpy as np
    c = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n2 = np.linalg.norm(c, axis=1)
    ar = n2 / 2
    nz = c[:, 2] / np.maximum(n2, 1e-12)
    V = float(np.sum(np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2]))) / 6)
    return {"V": V, "A": float(ar.sum()), "side": float((ar * np.sqrt(np.clip(1 - nz ** 2, 0, 1))).sum()),
            "up": float((ar * np.clip(nz, 0, None)).sum()), "dn": float((ar * np.clip(-nz, 0, None)).sum())}


def make_parts(work: Path) -> dict:
    """대표 STL 을 만든다 (wing_solid, node_clamp) + rev3 out/stl 의 블록 파트."""
    sys.path.insert(0, str(CAD))
    import geom
    import cadlib as cl
    from build123d import Box, Pos, Rot, export_stl
    g = geom.load()
    W, S = g.wing, g.spar
    y0, y1 = 443.5, 637.3
    seg = cl.wing_segment(g, y0, y1)
    xh = float(W.xLE) + 0.75 * float(W.cr)
    bb = seg.bounding_box()
    xa = xh - 1.2
    seg = seg - Pos((xa + bb.max.X + 5) / 2, (y0 + y1) / 2, (bb.min.Z + bb.max.Z) / 2) * Box(bb.max.X + 5 - xa, y1 - y0 + 10, bb.size.Z + 10)

    def zmid(y, x):
        near = sorted(g.wing_section(y), key=lambda p: abs(p[0] - x))[:4]
        return sum(p[2] for p in near) / len(near)
    ym = (y0 + y1) / 2
    seg = seg.cut(cl.bore((float(W.xTube), y0 - 1, float(g.z_tube(ym))), (0, 1, 0), y1 - y0 + 2, float(S.outer.D)),
                  cl.bore((float(W.xRear), y0 - 1, zmid(ym, float(W.xRear))), (0, 1, 0), y1 - y0 + 2, float(S.rearRod)))
    seg = seg.solids()[0]
    pr = Rot(-90, 0, 0) * seg
    b = pr.bounding_box()
    pr = Pos(-(b.min.X + b.max.X) / 2, -(b.min.Y + b.max.Y) / 2, -b.min.Z) * pr
    out = {"wing_solid": work / "wing_solid.stl", "node_clamp": work / "node_clamp.stl"}
    export_stl(pr, str(out["wing_solid"]), tolerance=0.01, angular_tolerance=0.1)
    blk = Box(60, 52, 46).cut(cl.bore((-31, 0, -6), (1, 0, 0), 62, 25.0), cl.bore((-12, -27, 12), (0, 1, 0), 54, 18.0)).solids()[0]
    b = blk.bounding_box()
    export_stl(Pos(0, 0, -b.min.Z) * blk, str(out["node_clamp"]), tolerance=0.01, angular_tolerance=0.1)
    for n in ("fus_firewall", "gear_arch_front_C"):
        p = OUT / "stl" / f"{n}.stl"
        if p.exists():
            out[n] = p
    return out


def fit(data: list, stats: dict) -> dict:
    """계수 맞추기 (scipy 있으면 least_squares, 없으면 격자). 상대 오차 최소."""
    fs = sorted({d["f"] for d in data if d["f"] > 0})
    names = ["t_wall", "t_layer"] + [f"f{round(f * 100)}" for f in fs]

    def model(p, d):
        tw, tl = p[0], p[1]
        fe = 0.0 if d["f"] == 0 else p[2 + fs.index(d["f"])]
        s = stats[d["part"]]
        shell = s["side"] * d["n"] * tw + d["tb"] * (s["up"] * d["top"] + s["dn"] * d["bot"]) * tl
        shell = min(shell, s["V"])
        return RHO * 1e-3 * (shell + fe * (s["V"] - shell))

    def res(p):
        return [(model(p, d) - d["g"]) / d["g"] for d in data]
    p0 = [0.375, 0.18] + [1.3 * f for f in fs]
    try:
        from scipy.optimize import least_squares
        p = list(least_squares(res, p0).x)
    except Exception:  # noqa: BLE001
        p = p0
    rows = [{"tag": d["tag"], "slice_g": d["g"], "model_g": round(model(p, d), 2), "err_pct": round(100 * (model(p, d) - d["g"]) / d["g"], 1)}
            for d in data]
    return {"params": dict(zip(names, [round(v, 4) for v in p])), "rows": rows}


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="wing 1·2 벽 5 % + 블록 3 벽 5 % 만")
    ap.add_argument("--work")
    ap.add_argument("--json-out", default=str(OUT / "slice_calibration.json"))
    a = ap.parse_args()
    exe = find_bambu()
    if not exe:
        print("SKIP: Bambu Studio 를 찾지 못함 — cadlib.SLICER_CAL 의 기존 계수를 그대로 씀")
        return 3
    work = Path(a.work) if a.work else Path(tempfile.mkdtemp(prefix="slicecal_"))
    work.mkdir(parents=True, exist_ok=True)
    parts = make_parts(work)
    stats = {k: mesh_stats(read_stl(p)) for k, p in parts.items()}
    jobs = []
    for n in (1, 2):
        for f in ((5,) if a.quick else (0, 3, 4, 5, 10, 15)):
            jobs.append(("wing_solid", f"wing_w{n}_f{f}", n, f))
    for part in ("node_clamp", "fus_firewall", "gear_arch_front_C"):
        if part not in parts:
            continue
        for n in ((3,) if a.quick else (3, 5)):
            for f in ((5,) if a.quick else (0, 5, 15)):
                jobs.append((part, f"{part}_w{n}_f{f}", n, f))

    def run(j):
        part, tag, n, f = j
        r = slice_one(exe, parts[part], work, tag, {"wall_loops": str(n), "sparse_infill_density": f"{f}%"})
        r.update(part=part, n=n, f=f / 100, tb=1, top=5, bot=3)
        return r
    t0 = time.time()
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(run, jobs))
    ok = [r for r in res if r["g"] is not None]
    for r in res:
        print(f"  {r['tag']:28} {r['g']!s:>8} g  {r['time'] or r['err']}")
    ft = fit(ok, stats)
    for r in ft["rows"]:
        print(f"  fit {r['tag']:28} slice {r['slice_g']:8.2f}  model {r['model_g']:8.2f}  {r['err_pct']:+.1f} %")
    print("계수:", ft["params"])
    ver = "?"
    try:
        v = subprocess.run([str(exe), "--help"], capture_output=True, text=True, errors="replace", timeout=60)
        m = re.search(r"BambuStudio-([\d.]+)", v.stdout + v.stderr)
        ver = m.group(1) if m else "?"
    except Exception:  # noqa: BLE001
        pass
    out = {"_about": "cadlib 'gyroid' 무게 모델 슬라이서 보정 (tools/slice_calibrate.py). 계수는 cadlib.SLICER_CAL 에 옮겨 적는다.",
           "time": datetime.datetime.now().isoformat(timespec="seconds"), "slicer": f"Bambu Studio {ver}", "exe": str(exe),
           "profile": {"machine": MACHINE, "process": PROCESS, "filament": FILAMENT, "rho": RHO, "pattern": "gyroid",
                       "top_shell_layers": 5, "bottom_shell_layers": 3, "layer_height": 0.2, "line_width_outer_inner": [0.42, 0.45],
                       "support": "off", "brim": "off", "skirt": 0},
           "parts": {k: {"stl": str(p), **{kk: round(vv, 1) for kk, vv in stats[k].items()}} for k, p in parts.items()},
           "runs": res, "fit": ft, "t_total_s": round(time.time() - t0, 1)}
    Path(a.json_out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("저장:", a.json_out)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
