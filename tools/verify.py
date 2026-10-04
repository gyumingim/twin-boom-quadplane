#!/usr/bin/env python3
"""verify.py — 프로젝트 빠른 점검 진입점 (읽기 전용)

무엇을 하나 (오늘 있는 점검만 묶음, 아무 파일도 고치지 않음)
  1. html   : design/ 아래 HTML 의 인라인 <script> 를 임시 파일로 빼서 `node --check` (문법)
              + design/modules/*.js, design/analysis/*.js 도 `node --check`
  2. design : airframe_design.html 의 computeDesign() 을 node 로 불러 b = 1500/1800/2200 스모크 테스트
              (예외 없음, 주요 치수가 유한한 수, 시위 ≤ 240 mm, checks 중 빨간색(st=='r') 개수 표시)
  3. cad    : design/cad/out/ 의 점검 결과 JSON 을 '읽기만' 함 (도구를 다시 돌리지 않음)
              screw_audit.json / driver_path_check.json / mass_cg.json 의 ok 값,
              manifest.json 보다 오래된 결과는 STALE 로 표시

사용
  python tools/verify.py              # 전부
  python tools/verify.py --only html design
  python tools/verify.py --no-cad     # CAD 결과 읽기 생략

종료 코드: FAIL 이 하나라도 있으면 1, 아니면 0 (WARN/STALE 은 0)
CAD 도구를 새로 돌리려면 (결과 파일을 쓰므로 CAD 담당 에이전트만):
  cd design/cad && python tools/screw_audit.py --no-png --strict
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
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DESIGN = ROOT / "design"
CAD_OUT = DESIGN / "cad" / "out"

try:
    sys.stdout.reconfigure(encoding="utf-8")  # Windows 콘솔 한글
except Exception:
    pass

results: list[tuple[str, str, str, str]] = []  # (group, name, status, detail)


def report(group: str, name: str, status: str, detail: str = "") -> None:
    results.append((group, name, status, detail))
    print(f"  [{status:5}] {name}" + (f" — {detail}" if detail else ""), flush=True)


def node() -> str | None:
    return shutil.which("node")


# --------------------------------------------------------------------------- 1. html
SCRIPT_RE = re.compile(r"<script(?P<attrs>[^>]*)>(?P<body>.*?)</script>", re.S | re.I)
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
JS_TYPES = ("", "text/javascript", "application/javascript", "module")


def js_blocks(text: str) -> list[re.Match]:
    """HTML 주석을 뺀 뒤, src 없고 JS 타입인 인라인 <script> 블록만."""
    text = COMMENT_RE.sub("", text)
    out = []
    for m in SCRIPT_RE.finditer(text):
        attrs = m.group("attrs").lower()
        if "src=" in attrs:
            continue
        t = re.search(r"type\s*=\s*[\"']?([^\"'\s>]+)", attrs)
        if t and t.group(1) not in JS_TYPES:
            continue
        out.append(m)
    return out


def check_html(tmp: Path) -> None:
    print("\n[1] HTML/JS 문법 (node --check)")
    nd = node()
    if not nd:
        report("html", "node", "FAIL", "node 를 찾을 수 없음")
        return
    html_files = sorted(
        p for p in DESIGN.rglob("*.html")
        if "_preQA" not in p.name and "_v0" not in p.name and "out" not in p.parts
    )
    for html in html_files:
        rel = html.relative_to(ROOT).as_posix()
        text = html.read_text(encoding="utf-8", errors="replace")
        blocks = js_blocks(text)
        if not blocks:
            continue
        errs = []
        for i, m in enumerate(blocks):
            body = m.group("body")
            if not body.strip():
                continue
            is_mod = "module" in m.group("attrs").lower()
            f = tmp / f"{html.stem}_{i}.{'mjs' if is_mod else 'js'}"
            f.write_text(body, encoding="utf-8")
            r = subprocess.run([nd, "--check", str(f)], capture_output=True, text=True, encoding="utf-8")
            if r.returncode != 0:
                first = next((ln for ln in r.stderr.splitlines() if "Error" in ln), r.stderr.strip()[:200])
                errs.append(f"script#{i}: {first}")
        report("html", rel, "FAIL" if errs else "PASS",
               "; ".join(errs) if errs else f"{len(blocks)} script")
    js_files = sorted((DESIGN / "modules").glob("*.js")) + sorted((DESIGN / "analysis").glob("*.js"))
    bad = []
    for js in js_files:
        r = subprocess.run([nd, "--check", str(js)], capture_output=True, text=True, encoding="utf-8")
        if r.returncode != 0:
            first = next((ln for ln in r.stderr.splitlines() if "Error" in ln), "syntax error")
            bad.append(f"{js.relative_to(ROOT).as_posix()}: {first}")
    report("html", f"design/modules + design/analysis *.js ({len(js_files)}개)",
           "FAIL" if bad else "PASS", "; ".join(bad))


# --------------------------------------------------------------------------- 2. computeDesign
SMOKE_JS = r"""
const M = require(process.argv[2]);
const out = [];
for (const b of [1500, 1800, 2200]) {
  const r = { b };
  try {
    const D = M.computeDesign({ b });
    const nums = { cr: D.wing && D.wing.cr, S: D.wing && D.wing.S, AR: D.wing && D.wing.AR,
                   xCG: D.aero && D.aero.xCG, mVest: D.parts && D.parts.mVest };
    r.nums = nums;
    r.nonfinite = Object.entries(nums).filter(([k, v]) => !(typeof v === 'number' && isFinite(v))).map(([k]) => k);
    r.bAgree = D.I && D.I.b === b;
    const ch = Array.isArray(D.checks) ? D.checks : [];
    r.red = ch.filter(c => c.st === 'r').map(c => c.name);
    r.nChecks = ch.length;
  } catch (e) { r.error = String(e && e.stack || e).split('\n').slice(0, 2).join(' | '); }
  out.push(r);
}
console.log(JSON.stringify(out));
"""


def check_design(tmp: Path) -> None:
    print("\n[2] computeDesign 스모크 테스트 (b = 1500 / 1800 / 2200)")
    nd = node()
    if not nd:
        report("design", "node", "FAIL", "node 를 찾을 수 없음")
        return
    html = DESIGN / "airframe_design.html"
    text = html.read_text(encoding="utf-8", errors="replace")
    body = next((m.group("body") for m in js_blocks(text)
                 if "function computeDesign" in m.group("body")), None)
    if body is None:
        report("design", "computeDesign", "FAIL", "airframe_design.html 에서 함수를 못 찾음")
        return
    lib = tmp / "airframe_design_lib.js"
    lib.write_text(body, encoding="utf-8")
    runner = tmp / "smoke.js"
    runner.write_text(SMOKE_JS, encoding="utf-8")
    try:
        r = subprocess.run([nd, str(runner), str(lib)], capture_output=True, text=True,
                           encoding="utf-8", timeout=120)
    except subprocess.TimeoutExpired:
        report("design", "computeDesign", "FAIL", "120 s 시간 초과")
        return
    if r.returncode != 0:
        report("design", "computeDesign 불러오기", "FAIL", r.stderr.strip().splitlines()[-1:] and r.stderr.strip().splitlines()[-1])
        return
    for item in json.loads(r.stdout.strip().splitlines()[-1]):
        b = item["b"]
        if "error" in item:
            report("design", f"b={b}", "FAIL", item["error"])
            continue
        n = item["nums"]
        problems = []
        if item["nonfinite"]:
            problems.append("유한하지 않은 값: " + ",".join(item["nonfinite"]))
        if not item["bAgree"]:
            problems.append("D.I.b 불일치")
        if isinstance(n.get("cr"), (int, float)) and n["cr"] > 240:
            problems.append(f"시위 {n['cr']} mm > 240")
        detail = (f"시위 {n.get('cr')} mm, AR {n.get('AR')}, xCG {n.get('xCG')}, "
                  f"추정 {n.get('mVest')} kg, 빨간 점검 {len(item['red'])}/{item['nChecks']}")
        if problems:
            report("design", f"b={b}", "FAIL", "; ".join(problems) + " | " + detail)
        elif item["red"]:
            report("design", f"b={b}", "WARN", detail + " → " + ", ".join(item["red"][:4]))
        else:
            report("design", f"b={b}", "PASS", detail)


# --------------------------------------------------------------------------- 3. CAD 결과 (읽기만)
def _load(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return e


def check_cad() -> None:
    print("\n[3] CAD 점검 결과 읽기 (design/cad/out, 도구는 다시 돌리지 않음)")
    manifest = CAD_OUT / "manifest.json"
    if not manifest.exists():
        report("cad", "manifest.json", "SKIP", "CAD 출력 없음")
        return
    m_mtime = manifest.stat().st_mtime
    report("cad", "manifest.json", "INFO",
           "수정 " + datetime.fromtimestamp(m_mtime).strftime("%Y-%m-%d %H:%M"))

    def stale(p: Path) -> str:
        return " (STALE: manifest 보다 오래됨)" if p.stat().st_mtime < m_mtime else ""

    p = CAD_OUT / "screw_audit.json"
    if p.exists():
        d = _load(p)
        if isinstance(d, Exception):
            report("cad", "screw_audit", "FAIL", f"읽기 실패: {d}")
        else:
            st = "PASS" if d.get("ok") else "FAIL"
            report("cad", "screw_audit", st,
                   f"나사 {d.get('n_screws')}개, 위반 {d.get('n_violations')}, 경고 {d.get('n_warnings')}" + stale(p))
    else:
        report("cad", "screw_audit", "SKIP", "결과 파일 없음")

    p = CAD_OUT / "driver_path_check.json"
    if p.exists():
        d = _load(p)
        if isinstance(d, Exception):
            report("cad", "driver_path_check", "FAIL", f"읽기 실패: {d}")
        else:
            st = "PASS" if d.get("ok") else "FAIL"
            report("cad", "driver_path_check", st,
                   f"나사 {d.get('n_screws')}개, 막힘 {d.get('n_blocked')}, 기록오류 {d.get('n_invalid')}, "
                   f"머리돌출 {d.get('n_head_protrudes')}" + stale(p))
    else:
        report("cad", "driver_path_check", "SKIP", "결과 파일 없음")

    p = CAD_OUT / "mass_cg.json"
    if p.exists():
        d = _load(p)
        if isinstance(d, Exception):
            report("cad", "mass_cg", "FAIL", f"읽기 실패: {d}")
        else:
            mat = d.get("printed_by_material_g") or {}
            printed = sum(v for v in mat.values() if isinstance(v, (int, float)))
            non_pla = {k: v for k, v in mat.items() if k.upper() != "PLA" and v}
            msgs = [f"총 {d.get('total_g')} g, 출력물 {printed:.0f} g (목표 1400~1600)",
                    f"CG 범위 안 = {d.get('cg_x_ok')}, 여유 {d.get('cg_x_margin_mm')}"]
            bad = d.get("cg_x_ok") is False or not (1400 <= printed <= 1600) or bool(non_pla)
            if non_pla:
                msgs.append(f"PLA 아닌 재료 {non_pla} (요구사항: 전부 일반 PLA)")
            report("cad", "mass_cg", "FAIL" if bad else "PASS", "; ".join(msgs) + stale(p))
    else:
        report("cad", "mass_cg", "SKIP", "결과 파일 없음")

    # manifest: 베드 한계
    d = _load(manifest)
    if isinstance(d, dict):
        over = [n for n, v in (d.get("parts") or {}).items()
                if isinstance(v, dict) and v.get("fits_bed") is False]
        report("cad", "manifest fits_bed (240 mm)", "FAIL" if over else "PASS",
               ("베드 초과: " + ", ".join(over[:8])) if over else f"{len(d.get('parts') or {})}개 파트")


# --------------------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser(description="빠른 점검 (읽기 전용)")
    ap.add_argument("--only", nargs="+", choices=["html", "design", "cad"])
    ap.add_argument("--no-cad", action="store_true")
    a = ap.parse_args()
    groups = a.only or ["html", "design", "cad"]
    if a.no_cad and "cad" in groups:
        groups.remove("cad")
    print(f"verify.py — {ROOT}")
    with tempfile.TemporaryDirectory(prefix="verify_") as td:
        tmp = Path(td)
        if "html" in groups:
            check_html(tmp)
        if "design" in groups:
            check_design(tmp)
    if "cad" in groups:
        check_cad()
    n = {s: sum(1 for r in results if r[2] == s) for s in ("PASS", "FAIL", "WARN", "SKIP", "INFO")}
    print("\n" + "=" * 60)
    print(f"PASS {n['PASS']}  FAIL {n['FAIL']}  WARN {n['WARN']}  SKIP {n['SKIP']}")
    print("RESULT: " + ("FAIL" if n["FAIL"] else "PASS"))
    for g, name, s, det in results:
        if s == "FAIL":
            print(f"  FAIL {g}/{name}")
    return 1 if n["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
