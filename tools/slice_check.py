#!/usr/bin/env python3
"""slice_check.py — 슬라이서 CLI 로 실제 출력 가능성·무게·시간 확인 (감사 cad-10, printing N4)

rev3.1 (2026-10-05): Bambu Studio CLI 지원 (C:/Program Files/Bambu Studio, 2.5.0.66 확인). Prusa/Orca 가 없고 Bambu 가 있으면 Bambu 로,
  manifest 의 'slicer_profile' (벽 줄 수 · 채움 % · 패턴) 대로 슬라이스한다 (프로필 펼치기·슬라이스는 tools/slice_calibrate.py 의 함수).
  gyroid 무게 모델 보정은 tools/slice_calibrate.py (결과 design/cad/out/slice_calibration.json → cadlib.SLICER_CAL).

지금 이 PC 의 PATH 에는 PrusaSlicer/OrcaSlicer 가 없다(2026-10-04 확인). 설치는 사용자에게 요청한다.
버전은 tools/toolchain.json 의 slicer.version_prefix(2.9.) 로 고정 — PrusaSlicer 3.0 알파가 외부 3MF 의 모디파이어 볼륨을
조용히 무시한다는 보고가 있어서다: https://github.com/prusa3d/PrusaSlicer/issues/15694
CLI 사용법: https://manpages.ubuntu.com/manpages/noble/man1/prusa-slicer.1.html ,
            https://forum.prusa3d.com/forum/prusaslicer/how-to-get-slicing-info-from-the-command-line/?language=en

하는 일 (슬라이서가 있을 때)
  1. 버전 확인 → 2.9.x 아니면 경고
  2. 각 파트 STL 을 --export-gcode 로 임시 폴더에 슬라이스, G-code 끝의 'filament used [g]' 와 'estimated printing time' 을 읽음
  3. 모디파이어(<파트>__mod100.stl)가 있는 파트는 모디파이어 없이 한 번 더 슬라이스해 무게 차이를 보고
     (차이가 거의 0이면 모디파이어가 무시된 것 — N4 의 증상). ※ 모디파이어를 CLI 에서 겹치는 방법은 3MF 프로젝트가 필요해
     지금은 '모디파이어 없음' 무게만 재고, 3MF 경로는 TODO 로 남김.
  4. manifest est_mass_g 와 비교
결과는 --json-out 으로만 저장(프로젝트 파일을 쓰지 않음).

사용
  python tools/slice_check.py --which              # 슬라이서 찾기만
  python tools/slice_check.py [--config my.ini] [파트 ...] [--json-out PATH]
종료 코드: 슬라이서 없음 = 3 (SKIP), 슬라이스 실패 있음 = 1
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "design" / "cad" / "out"
CANDIDATES = ["prusa-slicer-console", "prusa-slicer", "PrusaSlicer-console", "PrusaSlicer", "orca-slicer", "OrcaSlicer"]
WIN_DIRS = [r"C:\Program Files\Prusa3D\PrusaSlicer", r"C:\Program Files\OrcaSlicer"]


def find_slicer() -> str | None:
    for c in CANDIDATES:
        p = shutil.which(c)
        if p:
            return p
    for d in WIN_DIRS:
        for exe in ("prusa-slicer-console.exe", "orca-slicer.exe"):
            p = Path(d) / exe
            if p.exists():
                return str(p)
    return None


def version(exe: str) -> str:
    try:
        r = subprocess.run([exe, "--help"], capture_output=True, text=True, timeout=60, errors="replace")
        m = re.search(r"(\d+\.\d+\.\d+[\w.\-+]*)", r.stdout + r.stderr)
        return m.group(1) if m else "?"
    except Exception as e:  # noqa: BLE001
        return f"? ({e})"


def slice_one(exe: str, stl: Path, cfg: str | None, td: Path) -> dict:
    g = td / (stl.stem + ".gcode")
    cmd = [exe, "--export-gcode", "--output", str(g)] + (["--load", cfg] if cfg else []) + [str(stl)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900, errors="replace")
    if r.returncode != 0 or not g.exists():
        return {"ok": False, "err": (r.stderr or r.stdout)[-300:]}
    tail = g.read_text(errors="replace")[-20000:]
    grams = re.search(r";\s*(?:total )?filament used \[g\]\s*=\s*([\d.]+)", tail)
    tm = re.search(r";\s*estimated printing time.*?=\s*([^\n]+)", tail)
    return {"ok": True, "g": float(grams.group(1)) if grams else None, "time": tm.group(1).strip() if tm else None}


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("parts", nargs="*")
    ap.add_argument("--which", action="store_true")
    ap.add_argument("--config")
    ap.add_argument("--json-out")
    a = ap.parse_args()
    exe = find_slicer()
    if not exe:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import slice_calibrate as SC
        bx = SC.find_bambu()
        if bx:
            return bambu_main(a, bx, SC)
    tc = json.loads((ROOT / "tools" / "toolchain.json").read_text(encoding="utf-8")).get("slicer", {})
    if not exe:
        print("SKIP: 슬라이서를 찾지 못함 (PATH, " + ", ".join(WIN_DIRS) + ").")
        print(f"  사용자에게 요청: {tc.get('name', 'PrusaSlicer')} {tc.get('version_prefix', '2.9.')}x 설치 후 PATH 에 추가")
        return 3
    v = version(exe)
    print(f"슬라이서: {exe}  버전 {v}")
    if tc.get("version_prefix") and not v.startswith(tc["version_prefix"]):
        print(f"  WARN: 고정 버전 {tc['version_prefix']}x 와 다름 — {tc.get('why', '')}")
    if a.which:
        return 0
    man = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    rows, bad = [], 0
    with tempfile.TemporaryDirectory(prefix="slice_") as td:
        for n, pv in (man.get("parts") or {}).items():
            if n.startswith("_") or (a.parts and n not in a.parts):
                continue
            stl = OUT / str(pv.get("stl", ""))
            if not stl.is_file():
                continue
            r = slice_one(exe, stl, a.config, Path(td))
            r.update(name=n, est_mass_g=pv.get("est_mass_g"), has_modifier=bool((pv.get("meta") or {}).get("modifiers")))
            bad += not r["ok"]
            rows.append(r)
            print(f"  {n:24} {'OK ' if r['ok'] else 'ERR'} {r.get('g')!s:>8} g (manifest {pv.get('est_mass_g')} g) {r.get('time') or ''}"
                  + ("  [모디파이어 미적용 무게]" if r["has_modifier"] else "") + ("" if r["ok"] else "  " + r["err"][:120]))
    if a.json_out:
        Path(a.json_out).write_text(json.dumps({"slicer": exe, "version": v, "parts": rows}, ensure_ascii=False, indent=1),
                                    encoding="utf-8")
    return 1 if bad else 0


def bambu_main(a, exe, SC) -> int:
    """Bambu Studio 로 manifest 파트를 각자의 slicer_profile 로 슬라이스 (modifier 는 아직 CLI 에서 겹치지 않음 → 모디파이어 없는 무게)"""
    print(f"슬라이서: Bambu Studio {exe}")
    if a.which:
        return 0
    man = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    rows, bad = [], 0
    with tempfile.TemporaryDirectory(prefix="slice_") as td:
        for n, pv in (man.get("parts") or {}).items():
            if n.startswith("_") or (a.parts and n not in a.parts):
                continue
            stl = OUT / str(pv.get("stl", ""))
            if not stl.is_file():
                continue
            pr = pv.get("slicer_profile") or {}
            over = {"wall_loops": str(int(pr.get("walls", 2))), "sparse_infill_density": f"{round(100 * float(pr.get('infill') or 0))}%"}
            if pr.get("top") is not None:
                over["top_shell_layers"] = str(int(pr["top"]))
            if pr.get("bottom") is not None:
                over["bottom_shell_layers"] = str(int(pr["bottom"]))
            r = SC.slice_one(exe, stl, Path(td), n, over)
            r.update(name=n, est_mass_g=pv.get("est_mass_g"), has_modifier=bool(pv.get("modifier_stl")))
            r["ok"] = r["g"] is not None
            bad += not r["ok"]
            rows.append(r)
            print(f"  {n:24} {'OK ' if r['ok'] else 'ERR'} {r.get('g')!s:>8} g (manifest {pv.get('est_mass_g')} g) {r.get('time') or ''}"
                  + ("  [모디파이어 미적용 무게]" if r["has_modifier"] else ""))
    if a.json_out:
        Path(a.json_out).write_text(json.dumps({"slicer": str(exe), "parts": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
