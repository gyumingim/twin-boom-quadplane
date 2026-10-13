#!/usr/bin/env python3
"""check_consistency.py — 같은 값이 파일마다 다르게 적혀 있지 않은지 (읽기 전용, 감사 V-10 / N1 / N3)

1. 리프트 모터 상수: airframe_design.html 프리셋 · modules/flight.js · modules/wiring.js (+ build_guide.html 사본)
   name / kv / cells / 최대추력(kgf) 를 뽑아 서로 비교
2. 무게 기준: REQUIREMENTS '설계 무게 약 X kg' · computeDesign 기본 mVtol · cad/geom_*.json inputs.mVtol ·
   analysis/avl/b*/results.json inputs.mVtol · cad/out/mass_cg.json design_mVtol_g
3. 대기 중 변경 요청이 기준과 다른 모터를 말하는지 (CHANGE_REQUESTS 의 '리프트 모터 =' 줄) — 참고(INFO)

사용: python tools/check_consistency.py   (verify.py [5] 에서도 부름)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "design"

MOTOR_SRC = [
    ("airframe_design.html m5015", D / "airframe_design.html", r"m5015\s*:\s*\{(?P<b>[^}]*)"),
    ("modules/flight.js M5015", D / "modules" / "flight.js", r"const\s+M5015\s*=\s*\{(?P<b>[^}]*)"),
    ("modules/wiring.js LIFT_MOTOR", D / "modules" / "wiring.js", r"const\s+LIFT_MOTOR\s*=\s*\{(?P<b>[^}]*)"),
]


def _field(body: str, key: str):
    m = re.search(rf"\b{key}\s*:\s*'?([^,'}}]+)'?", body)
    if not m:
        return None
    v = m.group(1).strip()
    try:
        return float(v)
    except ValueError:
        return v


def motors() -> dict[str, dict]:
    out = {}
    for label, p, rx in MOTOR_SRC:
        if not p.exists():
            continue
        m = re.search(rx, p.read_text(encoding="utf-8", errors="replace"))
        if not m:
            continue
        b = m.group("b")
        out[label] = {"name": _field(b, "name"), "kv": _field(b, "kv"), "cells": _field(b, "cells"),
                      "TmaxKgf": _field(b, "TmaxKgf") if _field(b, "TmaxKgf") is not None else _field(b, "TmaxKg")}
    return out


def masses() -> dict[str, float]:
    out: dict[str, float] = {}
    req = D / "REQUIREMENTS.md"
    if req.exists():
        m = re.search(r"설계 무게\(VTOL\)\s*약\s*([\d.]+)\s*kg", req.read_text(encoding="utf-8"))
        if m:
            out["REQUIREMENTS 설계 무게"] = float(m.group(1))
    html = D / "airframe_design.html"
    if html.exists():
        m = re.search(r"const I=Object\.assign\(\{[^}]*?mVtol:([\d.]+)", html.read_text(encoding="utf-8", errors="replace"))
        if m:
            out["computeDesign 기본 mVtol"] = float(m.group(1))
    for g in sorted((D / "cad").glob("geom_*.json")):
        try:
            out[f"cad/{g.name} inputs.mVtol"] = float(json.loads(g.read_text(encoding="utf-8"))["inputs"]["mVtol"])
        except Exception:
            pass
    for r in sorted((D / "analysis" / "avl").glob("b*/results.json")):
        if not re.fullmatch(r"b\d+", r.parent.name):
            continue
        try:
            out[f"avl/{r.parent.name} inputs.mVtol"] = float(json.loads(r.read_text(encoding="utf-8"))["inputs"]["mVtol"])
        except Exception:
            pass
    mc = D / "cad" / "out" / "mass_cg.json"
    if mc.exists():
        try:
            v = json.loads(mc.read_text(encoding="utf-8")).get("design_mVtol_g")
            if v:
                out["cad/out/mass_cg design_mVtol_g"] = float(v) / 1000
        except Exception:
            pass
    return out


def pending_motor() -> str | None:
    cr = D / "CHANGE_REQUESTS.md"
    if not cr.exists():
        return None
    hits = re.findall(r"리프트 모터\s*=\s*([^\n(]+)", cr.read_text(encoding="utf-8"))
    return hits[-1].strip(" *") if hits else None


def run(report) -> None:
    ms = motors()
    if len(ms) < 2:
        report("consist", "리프트 모터 상수", "SKIP", "비교할 정의가 2개 미만")
    else:
        diffs = []
        for key in ("kv", "cells", "TmaxKgf"):
            vals = {k: v[key] for k, v in ms.items() if v.get(key) is not None}
            if len(set(vals.values())) > 1:
                diffs.append(f"{key}: " + ", ".join(f"{k.split()[0]}={v:g}" if isinstance(v, float) else f"{k}={v}"
                                                   for k, v in vals.items()))
        report("consist", "리프트 모터 상수 (html·flight·wiring)", "WARN" if diffs else "PASS",
               "; ".join(diffs) if diffs else ", ".join(f"{k.split()[0]} KV{v['kv']:g}" for k, v in ms.items()
                                                       if isinstance(v.get("kv"), float)),
               metric=len(diffs))
    pm = pending_motor()
    if pm and ms and not any(pm.split()[0].lower() in str(v.get("name", "")).lower() for v in ms.values()):
        report("consist", "대기 중 변경 요청: 리프트 모터", "INFO",
               f"CHANGE_REQUESTS 가 '{pm[:50]}' 로 바꾸자고 함 — 코드는 아직 {next(iter(ms.values())).get('name')} (다음 리비전에서 반영)")
    mm = masses()
    if not mm:
        report("consist", "무게 기준", "SKIP", "읽을 값 없음")
        return
    ref = mm.get("REQUIREMENTS 설계 무게") or mm.get("computeDesign 기본 mVtol")
    off = {k: v for k, v in mm.items() if ref and abs(v - ref) > 1e-6}
    detail = ", ".join(f"{k} {v:g}" for k, v in mm.items())
    report("consist", "무게 기준 (REQUIREMENTS·계산기·geom·AVL·mass_cg)", "WARN" if off else "PASS",
           (f"기준 {ref:g} kg 과 다름: " + ", ".join(f"{k} {v:g}" for k, v in off.items())) if off else detail,
           metric=len(off))


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    rows = []
    run(lambda g, n, s, d="", metric=None: rows.append((s, n, d)))
    for s, n, d in rows:
        print(f"[{s:5}] {n} — {d}")
    print("\n모터 정의:")
    for k, v in motors().items():
        print(f"  {k:32} {v}")
    print("무게 값:")
    for k, v in masses().items():
        print(f"  {k:40} {v:g} kg")
    return 1 if any(s in ("WARN", "FAIL") for s, _, _ in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
