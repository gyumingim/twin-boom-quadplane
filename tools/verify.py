#!/usr/bin/env python3
"""verify.py — 프로젝트 빠른 점검 진입점 (읽기 전용: 프로젝트 파일을 고치지 않음)

단계 (--only 로 고름)
  1. html    : design/ 아래 HTML 인라인 <script> 와 design/modules·analysis/*.js 를 `node --check` (문법)
  2. design  : computeDesign() 스모크 b = 1500/1800/2050/2200 (+ T/W, 호버 스로틀, 닫힘 무게)
               + 무게 닫힘 게이트: b=1800 입력 mVtol ≥ 1.10 × 무게예산 추정 (REQUIREMENTS '여유 10 %')
  3. cad     : design/cad/out 점검 결과 JSON 을 '읽기만' (도구를 다시 돌리지 않음)
               screw_audit / driver_path_check / mass_cg / manifest / geom_*.json / print_list.html
               STALE(결과가 입력보다 오래됨)은 PASS 로 세지 않음
  4. aero    : design/analysis/avl/b*/results.json — 형상 해시, 무게 차이, 나선 모드, 실속, 문서 신선도
  5. consist : 파일 사이 값 일치 (리프트 모터 상수·무게 기준), 낡은 문구, ArduPilot 4.7.1 파라미터 이름
  6. process : 기준 문서 git 추적, 커밋 안 된 변경, 하네스 파일 변경, PROGRESS 신선도, CR 형식, 도구 버전, 훅 자체 시험

사용
  python tools/verify.py                     # 전부
  python tools/verify.py --no-cad            # CAD 결과 읽기 생략 (예전과 같은 뜻)
  python tools/verify.py --only html design
  python tools/verify.py --strict            # STALE 도 FAIL 로 셈
  python tools/verify.py --new-only          # tools/verify_baseline.json 에 없는 '새 FAIL' 만 종료 코드에 반영 (Stop 훅이 씀)
  python tools/verify.py --json-out PATH     # 결과를 JSON 으로도 저장 (PATH 는 프로젝트 밖 권장)

종료 코드: FAIL 이 하나라도 있으면 1, 아니면 0. (--new-only: 새 FAIL 만, --strict: STALE 포함)
상태: PASS · FAIL · WARN(알림) · STALE(입력보다 오래된 결과 — 근거로 쓰지 말 것) · SKIP · INFO
한계값: tools/limits.json. 알려진 FAIL 목록(기준선): tools/verify_baseline.json (tools/verify_baseline.py 로 리비전 시작 때만 갱신)
CAD 도구를 새로 돌리려면 (결과 파일을 쓰므로 CAD 담당 에이전트만):
  cd design/cad && python tools/screw_audit.py --no-png --strict
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
DESIGN = ROOT / "design"
CAD = DESIGN / "cad"
CAD_OUT = CAD / "out"
ANALYSIS = DESIGN / "analysis"
sys.dont_write_bytecode = True  # 읽기 전용: tools/·design/analysis/scripts 에 __pycache__ 를 만들지 않음
sys.path.insert(0, str(TOOLS))

try:
    sys.stdout.reconfigure(encoding="utf-8")  # Windows 콘솔 한글
except Exception:
    pass

DEFAULT_LIMITS = {
    "bed_mm": 240, "bed_height_warn_mm": 238, "screw_lengths": [8, 12, 20], "printed_g_at_1800": [1400, 1600],
    "printed_scale_exp": 2, "mass_margin": 1.10, "requirement_span_mm": 1800, "requirement_mVtol_kg": 4.4,
    "tw_min": 2.0, "cad_vs_design_printed_tol": 0.15, "tiny_part_volume_mm3": 1000, "tiny_part_min_dim_mm": 15,
    "aero_mass_budget_tol": 0.10, "aero_spiral_double_min_s": 4.0, "aero_stall_req_ms": 10.0, "aero_stall_tol": 1.10,
    "uncommitted_warn": 100, "golden_volume_tol": 0.10, "golden_bbox_tol_mm": 5.0,
}


def _limits() -> dict:
    lim = dict(DEFAULT_LIMITS)
    try:
        lim.update({k: v for k, v in json.loads((TOOLS / "limits.json").read_text(encoding="utf-8")).items()
                    if not k.startswith("_")})
    except Exception:
        pass
    return lim


LIM = _limits()
STEP_WARN_MB = 60.0   # 파트 STEP 크기 경고 (2026-10-13, hatch_diag F4)
results: list[dict] = []


def report(group: str, name: str, status: str, detail: str = "", metric=None) -> None:
    results.append({"group": group, "name": name, "status": status, "detail": detail, "metric": metric})
    print(f"  [{status:5}] {name}" + (f" — {detail}" if detail else ""), flush=True)


def node() -> str | None:
    return shutil.which("node")


def _load(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return e


def _ts(s: str | None) -> float | None:
    """'2026-10-04T20:44:44' (현지) 또는 '...Z' (UTC) → epoch"""
    if not s:
        return None
    try:
        if s.endswith("Z"):
            return datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
        return datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S").timestamp()
    except Exception:
        return None


def _hm(t: float) -> str:
    return datetime.fromtimestamp(t).strftime("%m-%d %H:%M")


def _git(*args: str) -> tuple[int, str]:
    try:
        r = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=30)
        return r.returncode, r.stdout
    except Exception as e:  # noqa: BLE001
        return 1, str(e)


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
const bs = JSON.parse(process.argv[3]);
const pick = (o, ks) => { const r = {}; if (o) for (const k of ks) r[k] = o[k]; return r; };
const out = [];
for (const b of bs) {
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
    r.mVtol = D.I.mVtol; r.TWact = D.parts.TWact; r.thrHover = D.parts.thrHover; r.cells = D.parts.cells;
    r.mPrinted = D.print && D.print.mPrinted;
    r.wing = pick(D.wing, ['b','cr','ct','yb','inc0','incTip','dih','xLE','zTube0','ail']);
    r.tail = pick(D.tail, ['type','xs','zStabCL','ch','bs','cfr','cft','xFinLE','elevC','rudC','tcS','tcF']);
    if (M.autoMass) {
      const am = M.autoMass({ b });
      const Dc = M.computeDesign({ b, mVtol: am.mVtol, mPlane: am.mPlane });
      r.closed = { mVtol: am.mVtol, TWact: Dc.parts.TWact, thrHover: Dc.parts.thrHover, mVest: Dc.parts.mVest };
    }
  } catch (e) { r.error = String(e && e.stack || e).split('\n').slice(0, 2).join(' | '); }
  out.push(r);
}
console.log(JSON.stringify(out));
"""
_DESIGN_CACHE: dict = {}


def design_eval(bs=(1500, 1800, 2050, 2200)) -> dict:
    """computeDesign 을 node 로 한 번 돌려 b 별 결과를 캐시. 실패하면 {'_error': ...}"""
    key = tuple(sorted(set(bs)))
    if key in _DESIGN_CACHE:
        return _DESIGN_CACHE[key]
    nd = node()
    if not nd:
        return {"_error": "node 를 찾을 수 없음"}
    html = DESIGN / "airframe_design.html"
    text = html.read_text(encoding="utf-8", errors="replace")
    body = next((m.group("body") for m in js_blocks(text) if "function computeDesign" in m.group("body")), None)
    if body is None:
        return {"_error": "airframe_design.html 에서 computeDesign 을 못 찾음"}
    with tempfile.TemporaryDirectory(prefix="verify_cd_") as td:
        lib = Path(td) / "airframe_design_lib.js"
        lib.write_text(body, encoding="utf-8")
        runner = Path(td) / "smoke.js"
        runner.write_text(SMOKE_JS, encoding="utf-8")
        try:
            r = subprocess.run([nd, str(runner), str(lib), json.dumps(list(key))], capture_output=True,
                               text=True, encoding="utf-8", timeout=120)
        except subprocess.TimeoutExpired:
            return {"_error": "120 s 시간 초과"}
    if r.returncode != 0:
        lines = r.stderr.strip().splitlines()
        return {"_error": "불러오기 실패: " + (lines[-1] if lines else "?")}
    out = {item["b"]: item for item in json.loads(r.stdout.strip().splitlines()[-1])}
    out["_src_sha"] = hashlib.sha256(body.encode("utf-8")).hexdigest()[:12]
    out["_default_mVtol"] = _default_mvtol(text)
    _DESIGN_CACHE[key] = out
    return out


def _default_mvtol(text: str | None = None) -> float | None:
    if text is None:
        p = DESIGN / "airframe_design.html"
        text = p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""
    m = re.search(r"const I=Object\.assign\(\{[^}]*?mVtol:([\d.]+)", text)
    return float(m.group(1)) if m else None


def check_design() -> None:
    print("\n[2] computeDesign 스모크 테스트 (b = 1500 / 1800 / 2050 / 2200)")
    ev = design_eval()
    if "_error" in ev:
        report("design", "computeDesign", "FAIL", ev["_error"])
        return
    for b in (1500, 1800, 2050, 2200):
        item = ev.get(b) or {"error": "결과 없음"}
        if "error" in item:
            report("design", f"b={b}", "FAIL", item["error"])
            continue
        n = item["nums"]
        problems = []
        if item["nonfinite"]:
            problems.append("유한하지 않은 값: " + ",".join(item["nonfinite"]))
        if not item["bAgree"]:
            problems.append("D.I.b 불일치")
        if isinstance(n.get("cr"), (int, float)) and n["cr"] > LIM["bed_mm"]:
            problems.append(f"시위 {n['cr']} mm > {LIM['bed_mm']}")
        cl = item.get("closed") or {}
        detail = (f"시위 {n.get('cr')} mm, AR {n.get('AR'):.2f}, xCG {n.get('xCG')}, "
                  f"입력 {item.get('mVtol')} kg / 추정 {n.get('mVest')} kg, "
                  f"T/W {item.get('TWact', float('nan')):.2f}, 호버 스로틀 {100 * item.get('thrHover', float('nan')):.0f} %"
                  + (f", 닫힘 무게 {cl.get('mVtol')} kg (T/W {cl.get('TWact', float('nan')):.2f}, "
                     f"호버 {100 * cl.get('thrHover', float('nan')):.0f} %)" if cl else "")
                  + f", 출력물 {item.get('mPrinted')} g, 빨간 점검 {len(item['red'])}/{item['nChecks']}")
        if problems:
            report("design", f"b={b}", "FAIL", "; ".join(problems) + " | " + detail)
        elif item["red"]:
            report("design", f"b={b}", "WARN", detail + " → " + ", ".join(item["red"][:4]))
        else:
            report("design", f"b={b}", "PASS", detail)

    # 무게 닫힘 게이트 (감사 sizing N6, process P10/P11/N3): 요구 날개폭에서 입력 ≥ 여유 × 추정
    b = int(LIM["requirement_span_mm"])
    item = ev.get(b)
    if item and "error" not in item:
        mv, est, k = item["mVtol"], item["nums"]["mVest"], LIM["mass_margin"]
        cl = item.get("closed") or {}
        tw_c = cl.get("TWact")
        if not isinstance(est, (int, float)) or not isinstance(mv, (int, float)) or est != est:
            report("design", f"무게 닫힘 b={b} (여유 {round((k - 1) * 100)} %)", "FAIL",
                   f"추정 무게가 숫자가 아님(mVest={est!r}) — computeDesign 이 깨졌거나 편집 중", metric=None)
            return
        need = k * est
        msg = (f"입력 {mv} kg vs 필요 {k:.2f} × 추정 {est:.3f} = {need:.2f} kg"
               + (f" → 닫힘 무게 {cl.get('mVtol')} kg, 그때 T/W {tw_c:.2f}" if cl else "")
               + (f" (< {LIM['tw_min']})" if tw_c is not None and tw_c < LIM["tw_min"] else ""))
        if mv + 1e-9 >= need:
            report("design", f"무게 닫힘 b={b} (여유 {round((k - 1) * 100)} %)", "PASS", msg)
        else:
            report("design", f"무게 닫힘 b={b} (여유 {round((k - 1) * 100)} %)", "FAIL",
                   msg + f" | 초과 {100 * (need / mv - 1):.0f} % — 무게 목표·셀 수는 사용자 결정(CHANGE_REQUESTS)",
                   metric=round(est * 1000))
        if tw_c is not None and tw_c < LIM["tw_min"]:
            report("design", f"닫힘 무게에서 T/W b={b}", "WARN",
                   f"T/W {tw_c:.2f} < {LIM['tw_min']} (REQUIREMENTS 리프트 추력/무게 ≥ {LIM['tw_min']})", metric=round(tw_c, 2))


# --------------------------------------------------------------------------- 3. CAD 결과 (읽기만)
def _stl_vertices(p: Path):
    import numpy as np  # build123d 환경에 있음
    data = p.read_bytes()
    if data[:5].lower() == b"solid" and b"facet" in data[:400]:
        v = re.findall(rb"vertex\s+(\S+)\s+(\S+)\s+(\S+)", data)
        return np.array(v, dtype=float)
    n = int.from_bytes(data[80:84], "little")
    rec = np.frombuffer(data, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
    return rec["v"].reshape(-1, 3).astype(float)


def _xy_extent_unrotated(p: Path, rz: float) -> tuple[float, float] | None:
    """STL(출력 방향, rz 회전 포함)을 -rz / +rz 로 되돌린 XY 크기. 회전 방향 규약을 몰라 두 쪽을 계산하고
    바운딩 박스 넓이가 작은 쪽(= 축에 맞춘 원래 자세)을 고른다."""
    try:
        import numpy as np
        v = _stl_vertices(p)
        best = None
        for sgn in (-1, 1):
            a = math.radians(sgn * rz)
            x = v[:, 0] * math.cos(a) - v[:, 1] * math.sin(a)
            y = v[:, 0] * math.sin(a) + v[:, 1] * math.cos(a)
            ext = (float(np.ptp(x)), float(np.ptp(y)))
            if best is None or ext[0] * ext[1] < best[0] * best[1]:
                best = ext
        return best
    except Exception:
        return None


def check_cad(cad_out: Path, ev_design: dict | None) -> None:
    print(f"\n[3] CAD 점검 결과 읽기 ({cad_out.relative_to(ROOT).as_posix() if cad_out.is_relative_to(ROOT) else cad_out}, 도구는 다시 돌리지 않음)")
    manifest = cad_out / "manifest.json"
    if not manifest.exists():
        report("cad", "manifest.json", "SKIP", "CAD 출력 없음")
        return
    m_mtime = manifest.stat().st_mtime
    report("cad", "manifest.json", "INFO", "수정 " + datetime.fromtimestamp(m_mtime).strftime("%Y-%m-%d %H:%M"))
    md = _load(manifest)
    parts = (md.get("parts") or {}) if isinstance(md, dict) else {}
    design_mv = _default_mvtol()
    bed, hwarn = LIM["bed_mm"], LIM["bed_height_warn_mm"]

    def is_stale(p: Path) -> bool:
        return p.stat().st_mtime < m_mtime

    def stale_txt(p: Path) -> str:
        return f" (STALE: manifest {_hm(m_mtime)} 보다 오래됨 {_hm(p.stat().st_mtime)})" if is_stale(p) else ""

    def ok_status(ok: bool, p: Path) -> str:
        if not ok:
            return "FAIL"
        return "STALE" if is_stale(p) else "PASS"

    def argv_txt(d: dict) -> str:
        a = d.get("argv") or d.get("args")
        return "" if a else ", 실행 인자 기록 없음(부분 실행 여부 모름)"

    n_screws: dict[str, int] = {}
    # ---- screw_audit
    p = cad_out / "screw_audit.json"
    if p.exists():
        d = _load(p)
        if isinstance(d, Exception):
            report("cad", "screw_audit", "FAIL", f"읽기 실패: {d}")
        else:
            n_screws["screw_audit"] = d.get("n_screws")
            report("cad", "screw_audit", ok_status(bool(d.get("ok")), p),
                   f"나사 {d.get('n_screws')}개, 위반 {d.get('n_violations')}, 경고 {d.get('n_warnings')}"
                   + argv_txt(d) + stale_txt(p), metric=d.get("n_violations"))
            unk = (d.get("counts_by_length") or {}).get("unknown", 0)
            bad_len = {k: v for k, v in (d.get("counts_by_length") or {}).items()
                       if k != "unknown" and not any(k == f"M3x{n}" for n in LIM["screw_lengths"])}
            if unk or bad_len:
                report("cad", "나사 길이 기록 (8/12/20 만)", "FAIL",
                       f"길이 미기록(unknown) {unk}개" + (f", 허용 외 {bad_len}" if bad_len else "")
                       + " — HwLog.add(..., screw_len=8|12|20) 필요" + stale_txt(p), metric=unk + sum(bad_len.values()))
            else:
                report("cad", "나사 길이 기록 (8/12/20 만)", "STALE" if is_stale(p) else "PASS",
                       str(d.get("counts_by_length")) + stale_txt(p))
    else:
        report("cad", "screw_audit", "SKIP", "결과 파일 없음")

    # ---- driver_path_check
    p = cad_out / "driver_path_check.json"
    if p.exists():
        d = _load(p)
        if isinstance(d, Exception):
            report("cad", "driver_path_check", "FAIL", f"읽기 실패: {d}")
        else:
            n_screws["driver_path_check"] = d.get("n_screws")
            report("cad", "driver_path_check", ok_status(bool(d.get("ok")), p),
                   f"나사 {d.get('n_screws')}개, 막힘 {d.get('n_blocked')}, 기록오류 {d.get('n_invalid')}, "
                   f"머리돌출 {d.get('n_head_protrudes')}" + argv_txt(d) + stale_txt(p), metric=d.get("n_blocked"))
    else:
        report("cad", "driver_path_check", "SKIP", "결과 파일 없음")

    # ---- mass_cg
    p = cad_out / "mass_cg.json"
    if p.exists():
        d = _load(p)
        if isinstance(d, Exception):
            report("cad", "mass_cg", "FAIL", f"읽기 실패: {d}")
        else:
            n_screws["mass_cg(기록)"] = (d.get("hardware") or {}).get("n_screw_records")
            mat = d.get("printed_by_material_g") or {}
            printed = sum(v for v in mat.values() if isinstance(v, (int, float)))
            non_pla = {k: v for k, v in mat.items() if k.upper() != "PLA" and v}
            # rev3.3 (통합 담당 2026-10-08): 한계값은 b 1800 기준 → mass_cg 가 쓴 날개폭(요구 날개폭)으로 (b/1800)^exp 축척해 비교.
            #   전에는 b 2050 CAD 출력물을 b 1800 값 그대로와 비교했고, 목표보다 가벼워도 FAIL 이었다. 이제 관문(hi) 초과 = FAIL, 목표(lo) 초과는 문구로만.
            #   값 자체는 limits.json 그대로 (REQUIREMENTS 2026-10-08: 목표 2300 · 관문 2500 @ b 2050).
            k_b = (float(LIM["requirement_span_mm"]) / 1800.0) ** float(LIM.get("printed_scale_exp", 2))
            lo, hi = (round(v * k_b) for v in LIM["printed_g_at_1800"])
            msgs = [f"총 {d.get('total_g')} g, 출력물 {printed:.0f} g (b {LIM['requirement_span_mm']} 목표 {lo} · 관문 {hi}"
                    + (" — 목표 초과" if printed > lo else "") + ")",
                    f"CG 범위 안 = {d.get('cg_x_ok')}, 여유 {d.get('cg_x_margin_mm')}"]
            bad = d.get("cg_x_ok") is False or printed > hi or bool(non_pla)
            if non_pla:
                msgs.append(f"PLA 아닌 재료 {non_pla} (요구사항: 전부 일반 PLA)")
            report("cad", "mass_cg", "FAIL" if bad else ("STALE" if is_stale(p) else "PASS"),
                   "; ".join(msgs) + argv_txt(d) + stale_txt(p), metric=round(printed))
            # 무게 기준 (감사 sizing N6, structure N1)
            dm = d.get("design_mVtol_g")
            if dm and design_mv and abs(dm - design_mv * 1000) > 1:
                report("cad", "mass_cg 무게 기준", "STALE",
                       f"mass_cg 가 design_mVtol {dm:.0f} g 기준 — computeDesign/REQUIREMENTS {design_mv * 1000:.0f} g 과 다름 "
                       f"(geom 입력이 옛 값, 차이 {d.get('delta_vs_design_g')} g 은 옛 기준 대비)")
            # CAD PLA 환산 대 computeDesign 출력물 (±15 %)
            pla_all = d.get("printed_if_all_PLA_same_geometry_g")
            item = (ev_design or {}).get(int(LIM["requirement_span_mm"])) if ev_design else None
            mp = item.get("mPrinted") if item and "error" not in item else None
            if pla_all and mp:
                ratio = pla_all / mp - 1
                tol = LIM["cad_vs_design_printed_tol"]
                report("cad", f"CAD 출력물(PLA 환산) 대 computeDesign (±{tol * 100:.0f} %)",
                       "FAIL" if abs(ratio) > tol else ("STALE" if is_stale(p) else "PASS"),
                       f"CAD {pla_all:.0f} g vs 계산기 {mp:.0f} g → {ratio * 100:+.0f} %" + stale_txt(p),
                       metric=round(abs(ratio) * 100))
            elif pla_all:
                report("cad", "CAD 출력물(PLA 환산) 대 computeDesign", "SKIP", "design 단계 결과 없음 (--only cad)")
    else:
        report("cad", "mass_cg", "SKIP", "결과 파일 없음")

    # ---- 도구 사이 나사 수 (부분 실행 탐지, 감사 N4/N7)
    vals = {k: v for k, v in n_screws.items() if isinstance(v, int)}
    if len(vals) >= 2:
        same = len(set(vals.values())) == 1
        report("cad", "도구 사이 나사 수 일치", "PASS" if same else "WARN",
               ", ".join(f"{k} {v}" for k, v in vals.items())
               + ("" if same else " — 한 도구가 부분 실행(--only)이거나 다른 시점의 manifest 를 읽었을 수 있음"),
               metric=None if same else max(vals.values()) - min(vals.values()))

    # ---- rev3.8 점검 3종 (CAD 점검 도구 담당 b606433, 계획서 B-4 · C-5 · CR-E1). fc_access 는 CR-E1 로 avionics_access 가 대신함.
    #   ok=False 면 FAIL. 단, 도구가 expected_fail=True (BOND=False 옛 형상이라 아직 판정 대상 아님) 를 적었으면 WARN 으로 알림만.
    for fname, label, summ in (
            ("bond_check.json", "bond_check (동체 접착 이음)",
             lambda d: f"이음 {len(d.get('joints') or [])}곳, 접착 면적 합 {d.get('total_bond_area_mm2')} mm²"),
            ("hatch_motion.json", "hatch_motion (해치 여닫기·배터리·걸쇠)",
             lambda d: "불합격 항목 " + (", ".join(k for k, v in (d.get("checks") or {}).items() if isinstance(v, dict) and not v.get("ok")) or "없음")),
            ("avionics_access.json", "avionics_access (전자장비 손 닿음)",
             lambda d: "불합격 장비 " + (", ".join(k for k, v in (d.get("items") or {}).items() if isinstance(v, dict) and v.get("ok") is False) or "없음") + f", 닫힌 동체 속 확인 필요 {d.get('n_closed_warn')}")):
        p = cad_out / fname
        if not p.exists():
            report("cad", label, "SKIP", "결과 파일 없음 — cd design/cad && python tools/" + fname.replace(".json", ".py") + " --strict")
            continue
        d = _load(p)
        if isinstance(d, Exception) or not isinstance(d, dict):
            report("cad", label, "FAIL", f"읽기 실패: {d}")
            continue
        try:
            s = summ(d)
        except Exception as e:  # noqa: BLE001
            s = f"요약 실패 {e}"
        if not d.get("ok") and d.get("expected_fail"):
            report("cad", label, "WARN", "기대 FAIL (옛 형상, 도구가 expected_fail 표시) — " + s + argv_txt(d) + stale_txt(p))
        else:
            report("cad", label, ok_status(bool(d.get("ok")), p), s + argv_txt(d) + stale_txt(p))

    # ---- geom_*.json 입력 (감사 structure N1, process P2/N2)
    geom_gen = {}
    for g in sorted(CAD.glob("geom_*.json")):
        gd = _load(g)
        if isinstance(gd, Exception):
            report("cad", g.name, "FAIL", f"읽기 실패: {gd}")
            continue
        gi = gd.get("inputs") or {}
        gen = _ts((gd.get("meta") or {}).get("generated"))
        geom_gen[g.name] = gen
        if design_mv and gi.get("mVtol") is not None and abs(float(gi["mVtol"]) - design_mv) > 1e-6:
            report("cad", f"{g.name} 입력 무게", "FAIL",
                   f"inputs.mVtol {gi['mVtol']} kg ≠ computeDesign/REQUIREMENTS {design_mv} kg — CAD 스파·노드 치수가 옛 무게 기준 "
                   f"(geom.py DEFAULT_INPUTS, 통합 담당)")
        html = DESIGN / "airframe_design.html"
        if gen and html.exists() and html.stat().st_mtime > gen + 60:
            report("cad", f"{g.name} 신선도", "STALE",
                   f"생성 {_hm(gen)} < airframe_design.html 수정 {_hm(html.stat().st_mtime)} — computeDesign 이 바뀐 뒤 다시 만들지 않음")

    # ---- 리비전 입력 고정 (tools/rev_freeze.json, 감사 P2/N2)
    rf = TOOLS / "rev_freeze.json"
    if rf.exists():
        try:
            import rev_freeze  # tools/rev_freeze.py
            diffs = rev_freeze.compare()
            report("cad", "리비전 입력 고정 (rev_freeze)", "FAIL" if diffs else "PASS",
                   ("고정 뒤 바뀜: " + ", ".join(diffs)) if diffs else "고정한 입력과 같음")
        except Exception as e:  # noqa: BLE001
            report("cad", "리비전 입력 고정 (rev_freeze)", "WARN", f"비교 실패: {e}")
    else:
        report("cad", "리비전 입력 고정 (rev_freeze)", "INFO", "고정 기록 없음 — 리비전 시작 때 python tools/rev_freeze.py save")

    if not isinstance(md, dict):
        report("cad", "manifest 읽기", "FAIL", str(md))
        return
    real = {n: v for n, v in parts.items() if isinstance(v, dict) and not n.startswith("_")}

    # ---- 베드 한계
    over = [n for n, v in parts.items() if isinstance(v, dict) and (
        v.get("fits_bed") is False or any(x > bed + 0.01 for x in (v.get("bbox_print") or [])))]
    report("cad", f"manifest fits_bed ({bed} mm)", "FAIL" if over else "PASS",
           ("베드 초과: " + ", ".join(over[:8])) if over else f"{len(parts)}개 파트", metric=len(over))

    # ---- 재료 (감사 printing N7)
    non_pla = {n: v.get("material") for n, v in real.items() if str(v.get("material", "")).upper() != "PLA"}
    report("cad", "manifest 재료 = 일반 PLA", "FAIL" if non_pla else "PASS",
           (f"{len(non_pla)}개: " + ", ".join(f"{n}({m})" for n, m in list(non_pla.items())[:8])) if non_pla
           else f"{len(real)}개 모두 PLA", metric=len(non_pla))

    # ---- 회전 배치 rz (대각 배치는 허용 — 사용자 확인 2026-10-05, '대각 금지'는 요구사항에 잘못 들어갔던 문구) · 높이 여유
    # 돌린 뒤에도 베드 안에 드는지는 위 '베드 초과' 점검(bbox_print)이 본다. 여기서는 몇 개가 대각인지 알려만 준다.
    rot_fail, rot_warn, tall = [], [], []
    for n, v in real.items():
        rz = float(v.get("rz") or 0.0)
        bp = v.get("bbox_print") or [0, 0, 0]
        if len(bp) == 3 and bp[2] > hwarn:
            tall.append(f"{n} {bp[2]:.1f}")
        if abs(rz) < 1e-6:
            continue
        stl = cad_out / str(v.get("stl", ""))
        ext = _xy_extent_unrotated(stl, rz) if stl.is_file() else None
        if ext is None:
            rot_warn.append(f"{n} rz {rz:g}° (rz=0 크기 계산 못 함)")
        elif max(ext) > bed:
            rot_fail.append(f"{n} rz {rz:g}° (rz=0 이면 {ext[0]:.0f}×{ext[1]:.0f})")
        else:
            rot_warn.append(f"{n} rz {rz:g}° (rz=0 으로도 {ext[0]:.0f}×{ext[1]:.0f} 들어감)")
    rot_all = rot_fail + rot_warn
    report("cad", "베드 배치 회전 rz≠0 (대각 허용)", "PASS",
           (f"대각·회전 배치 {len(rot_all)}개(허용): " + "; ".join(rot_all[:6])) if rot_all else "모든 파트 rz = 0",
           metric=len(rot_all) or None)
    report("cad", f"출력 높이 여유 (≤ {hwarn} mm)", "WARN" if tall else "PASS",
           ", ".join(tall[:6]) if tall else "", metric=len(tall) or None)

    # ---- 조각 의심 (부피·크기·x_range, 감사 cad N2)
    tiny = []
    for n, v in real.items():
        vol = v.get("volume_mm3") or 0
        size = (v.get("bbox_datum") or {}).get("size") or [0, 0, 0]
        xr = (v.get("meta") or {}).get("x_range")
        why = []
        if vol and vol < LIM["tiny_part_volume_mm3"]:
            why.append(f"부피 {vol:.0f} mm³")
        if size and max(size) < LIM["tiny_part_min_dim_mm"]:
            why.append(f"최대 치수 {max(size):.1f} mm")
        if isinstance(xr, (list, tuple)) and len(xr) == 2 and size and size[0] < 0.5 * abs(xr[1] - xr[0]):
            why.append(f"x 크기 {size[0]:.1f} < meta.x_range {xr[0]:.0f}~{xr[1]:.0f} 의 절반")
        if why:
            tiny.append(f"{n} ({', '.join(why)})")
    report("cad", "조각 의심 (부피·크기·x_range)", "FAIL" if tiny else "PASS",
           "; ".join(tiny[:6]) if tiny else f"{len(real)}개 정상 범위", metric=len(tiny))

    # ---- 골든 스냅숏 비교 (tools/golden_parts.json 이 있을 때만)
    gp = TOOLS / "golden_parts.json"
    if gp.exists():
        gold = _load(gp)
        if isinstance(gold, dict):
            dev = []
            for n, gv in (gold.get("parts") or {}).items():
                v = real.get(n)
                if v is None:
                    dev.append(f"{n} 없음")
                    continue
                vol0, vol = gv.get("volume_mm3") or 0, v.get("volume_mm3") or 0
                if vol0 and abs(vol / vol0 - 1) > LIM["golden_volume_tol"]:
                    dev.append(f"{n} 부피 {vol0:.0f}→{vol:.0f}")
                s0, s1 = gv.get("size") or [], (v.get("bbox_datum") or {}).get("size") or []
                if len(s0) == 3 and len(s1) == 3 and max(abs(a - b) for a, b in zip(s0, s1)) > LIM["golden_bbox_tol_mm"]:
                    dev.append(f"{n} 크기 {s0}→{s1}")
            report("cad", "골든 스냅숏 (부피·크기)", "FAIL" if dev else "PASS",
                   ("; ".join(dev[:6])) if dev else f"{len(gold.get('parts') or {})}개 일치 (기준 {gold.get('created')})",
                   metric=len(dev))
    else:
        report("cad", "골든 스냅숏 (부피·크기)", "INFO", "기준 없음 — 리비전 끝에 python tools/snapshot_golden.py save")

    # ---- 설계값 시점 섞임 (감사 cad N1): 파트 시각 < geom 생성 / < 모듈 소스 수정
    gen1800 = geom_gen.get(f"geom_{int(LIM['requirement_span_mm'])}.json")
    old_geom, old_src = [], []
    for n, v in real.items():
        t = _ts(v.get("time"))
        if t is None:
            continue
        if gen1800 and t < gen1800:
            old_geom.append(n)
        mod = (v.get("meta") or {}).get("module")
        if mod and (CAD / mod).exists() and (CAD / mod).stat().st_mtime > t + 60:
            old_src.append(n)
    if old_geom or old_src:
        report("cad", "manifest 설계값 시점 섞임", "STALE",
               (f"geom_1800.json({_hm(gen1800)}) 보다 오래된 파트 {len(old_geom)}/{len(real)}개" if gen1800 else "")
               + (f"; 모듈 소스가 더 새로운 파트 {len(old_src)}개 ({', '.join(old_src[:4])})" if old_src else "")
               + " — 해시(geom_sha·src_sha) 도입 전까지 시각으로 판정", metric=len(old_geom) + len(old_src))
    else:
        report("cad", "manifest 설계값 시점 섞임", "PASS", "모든 파트가 geom·모듈 소스보다 새로움")

    # ---- 고아·시험 파일 (감사 cad N10)
    referenced = set()
    for v in parts.values():
        if isinstance(v, dict):
            referenced.add(str(v.get("stl", "")).replace("\\", "/"))
            for mo in ((v.get("meta") or {}).get("modifiers") or []):
                if isinstance(mo, dict):
                    referenced.add(str(mo.get("stl", "")).replace("\\", "/"))
    stl_dir = cad_out / "stl"
    orphans = [f.name for f in stl_dir.glob("*.stl") if f"stl/{f.name}" not in referenced] if stl_dir.exists() else []
    selftest = [n for n in parts if n.startswith("_")]
    if orphans or selftest:
        report("cad", "고아·시험 파일 (out/stl)", "WARN",
               "; ".join(x for x in [
                   f"manifest 에 없는 STL {len(orphans)}개 ({', '.join(orphans[:4])})" if orphans else "",
                   f"시험 항목 {', '.join(selftest)}" if selftest else ""] if x) + " — 정리는 rev2 종료 때",
               metric=len(orphans) + len(selftest))
    else:
        report("cad", "고아·시험 파일 (out/stl)", "PASS", "")

    # ---- 오버행 면적 (감사 printing P14) — 근사(추정)라 INFO 만, 자세히: python tools/overhang_check.py
    try:
        import overhang_check
        oh = []
        for n, v in real.items():
            sp = cad_out / str(v.get("stl", ""))
            if sp.is_file():
                oh.append((overhang_check.analyse(sp, 45.0)["overhang_mm2"], n))
        oh.sort(reverse=True)
        report("cad", "오버행 45° 면적 (추정)", "INFO",
               ", ".join(f"{n} {a:.0f} mm²" for a, n in oh[:4]) + f" … (500 mm² 넘는 파트 {sum(a > 500 for a, _ in oh)}개, "
               "내부 구멍 천장 포함 근사 — 슬라이서 미리보기로 확인)")
    except Exception as e:  # noqa: BLE001
        report("cad", "오버행 45° 면적 (추정)", "SKIP", str(e)[:120])

    # ---- 파트 STEP 크기 (2026-10-13 새 점검, WARN): 작은 면이 곡면 전체를 들고 다니면 STEP 이 수백 MB~GB
    #      (rev3.8 해치 B 1.5 GB → Fusion 보기용 STEP 삼각형). 기준 60 MB
    big = []
    for n in parts:
        sp = cad_out / "step" / f"{n}.step"
        if sp.is_file() and sp.stat().st_size > STEP_WARN_MB * 1e6:
            big.append((sp.stat().st_size / 1e6, n))
    big.sort(reverse=True)
    report("cad", f"파트 STEP 크기 ≤ {STEP_WARN_MB:g} MB", "WARN" if big else "PASS",
           ", ".join(f"{n} {mb:.0f} MB" for mb, n in big) or f"{len(parts)} 파트 모두 이하")

    # ---- print_list.html 신선도 (감사 printing N8)
    pl = CAD / "print_list.html"
    if pl.exists():
        report("cad", "print_list.html 신선도", "STALE" if pl.stat().st_mtime < m_mtime else "PASS",
               f"수정 {_hm(pl.stat().st_mtime)} vs manifest {_hm(m_mtime)}")


# --------------------------------------------------------------------------- 4. aero
def check_aero(ev_design: dict | None) -> None:
    print("\n[4] 공력 결과 (design/analysis/avl, 읽기만)")
    avl = ANALYSIS / "avl"
    dirs = sorted(d for d in avl.glob("b*") if re.fullmatch(r"b\d+", d.name) and (d / "results.json").exists()) \
        if avl.exists() else []
    if not dirs:
        report("aero", "AVL results.json", "SKIP", "결과 없음")
        return
    try:
        sys.path.insert(0, str(ANALYSIS / "scripts"))
        from geom_hash import shape_hash  # type: ignore
    except Exception as e:  # noqa: BLE001
        shape_hash = None
        report("aero", "geom_hash 불러오기", "WARN", str(e))
    newest_res = 0.0
    for d in dirs:
        b = int(d.name[1:])
        rp = d / "results.json"
        newest_res = max(newest_res, rp.stat().st_mtime)
        r = _load(rp)
        if isinstance(r, Exception):
            report("aero", f"{d.name} results.json", "FAIL", f"읽기 실패: {r}")
            continue
        h = (r.get("hash") or {}).get("shape")
        # 형상 해시: CAD geom 캐시와, 지금 computeDesign 과
        if shape_hash and h:
            cmp = []
            g = CAD / f"geom_{b}.json"
            gd = _load(g) if g.exists() else None
            if isinstance(gd, dict):
                try:
                    hc = shape_hash(gd["G"]["wing"], gd["G"]["tail"])
                    cmp.append(("geom", hc))
                except Exception:
                    pass
            item = (ev_design or {}).get(b)
            if item and "error" not in item and item.get("wing"):
                try:
                    cmp.append(("computeDesign", shape_hash(item["wing"], item["tail"])))
                except Exception:
                    pass
            if cmp:
                bad = [f"{k} {v}" for k, v in cmp if v != h]
                report("aero", f"{d.name} 형상 해시", "STALE" if bad else "PASS",
                       f"AVL {h}" + (" ≠ " + ", ".join(bad) + " — 형상이 바뀐 뒤 AVL 을 다시 돌리지 않음" if bad
                                     else " = " + ", ".join(k for k, _ in cmp)))
            else:
                report("aero", f"{d.name} 형상 해시", "INFO", f"AVL {h} (비교 대상 없음)")
        elif not h:
            report("aero", f"{d.name} 형상 해시", "WARN", "results.json 에 hash.shape 없음")
        # 무게: AVL 이 쓴 m 과 무게예산 추정
        mv = ((r.get("mass") or {}).get("vtol") or {})
        if mv.get("m") and mv.get("m_budget"):
            dif = mv["m_budget"] / mv["m"] - 1
            report("aero", f"{d.name} 해석 무게 대 무게예산", "WARN" if abs(dif) > LIM["aero_mass_budget_tol"] else "PASS",
                   f"AVL m {mv['m']} kg vs 예산 추정 {mv['m_budget']} kg ({dif * 100:+.0f} %)"
                   + (" — 닫힘 무게로 다시 해석 필요" if abs(dif) > LIM["aero_mass_budget_tol"] else ""))
        # 나선 모드 배가 시간
        worst = None
        for cname, c in (r.get("cases") or {}).items():
            sp = ((c or {}).get("modes") or {}).get("spiral") or {}
            if sp.get("re") is not None and sp["re"] > 0 and sp.get("t_half_or_double"):
                if worst is None or sp["t_half_or_double"] < worst[1]:
                    worst = (cname, sp["t_half_or_double"])
        if worst:
            lim = LIM["aero_spiral_double_min_s"]
            report("aero", f"{d.name} 나선 모드", "WARN" if worst[1] < lim else "PASS",
                   f"발산, 배가 시간 최소 {worst[1]:.1f} s ({worst[0]}) 기준 ≥ {lim:g} s")
        # 실속
        st = (((r.get("stall") or {}).get("vtol") or {}).get("real") or {}).get("Vs")
        if st:
            lim = LIM["aero_stall_req_ms"] * LIM["aero_stall_tol"]
            report("aero", f"{d.name} 실속 (VTOL 무게)", "WARN" if st > lim else "PASS",
                   f"AVL {st:.1f} m/s vs 요구 약 {LIM['aero_stall_req_ms']:g} m/s (허용 {lim:.1f})")
    # 문서·export 신선도 (감사 aero P5)
    docs = [ANALYSIS / "README.md", ANALYSIS / "aero_summary.md", ANALYSIS / "aero_report.html"]
    exp = ANALYSIS / "export"
    if exp.exists():
        for sub in sorted(exp.iterdir()):
            if sub.is_dir():
                files = [f for f in sub.rglob("*") if f.is_file()]
                if files:
                    docs.append(max(files, key=lambda f: f.stat().st_mtime))
    old = [f"{p.relative_to(ANALYSIS).as_posix()} {_hm(p.stat().st_mtime)}" for p in docs
           if p.exists() and p.stat().st_mtime < newest_res]
    report("aero", "공력 문서·export 신선도", "STALE" if old else "PASS",
           (f"results.json({_hm(newest_res)}) 보다 오래됨: " + ", ".join(old[:6])) if old else "문서가 결과보다 새로움",
           metric=len(old) or None)


# --------------------------------------------------------------------------- 5. consist
def check_consist() -> None:
    print("\n[5] 파일 사이 일치·낡은 문구·파라미터 이름")
    for mod in ("check_consistency", "check_stale_text", "check_params"):
        try:
            m = __import__(mod)
            m.run(report)
        except Exception as e:  # noqa: BLE001
            report("consist", mod, "WARN", f"실행 실패: {e}")


# --------------------------------------------------------------------------- 6. process
TRACKED_DOCS = ["design/REQUIREMENTS.md", "design/DECISIONS.md", "design/CHANGE_REQUESTS.md",
                "design/cad/REV2_REQUIREMENTS.md", "CLAUDE.md", "PROGRESS.md", "design/OWNERSHIP.md", "tools/verify.py"]
HARNESS = ["tools/verify.py", "tools/hooks/", "design/cad/tools/", ".claude/settings.json", "tools/limits.json"]
AREAS = [("design/cad/", "CAD"), ("design/analysis/", "공력"), ("design/modules/", "설명서 모듈"),
         ("design/build_guide.html", "설명서"), ("design/airframe_design.html", "계산기"),
         ("design/research/", "조사"), ("tools/", "하네스"), ("design/", "기준 문서"), ("", "루트")]


def check_process() -> None:
    print("\n[6] 진행·하네스 (git, PROGRESS, CR, 도구 버전, 훅)")
    rc, _ = _git("rev-parse", "--is-inside-work-tree")
    if rc != 0:
        report("process", "git", "SKIP", "git 저장소 아님")
    else:
        rc, tracked = _git("ls-files", "--", *TRACKED_DOCS)
        tracked_set = set(tracked.split())
        missing = [p for p in TRACKED_DOCS if (ROOT / p).exists() and p not in tracked_set]
        report("process", "기준 문서 git 추적", "FAIL" if missing else "PASS",
               ("커밋된 적 없음: " + ", ".join(missing) + " — 기준선을 증명할 수 없음(경로 지정 커밋 필요)") if missing
               else f"{len(tracked_set)}개 추적", metric=len(missing))
        rc, st = _git("status", "--porcelain")  # 미추적 폴더는 1개로 셈(checkpoint.py 와 같은 기준)
        lines = [ln for ln in st.splitlines() if ln.strip()]
        paths = [ln[3:].strip().strip('"') for ln in lines]
        if "design/REQUIREMENTS.md" in tracked_set and any(p == "design/REQUIREMENTS.md" for p in paths):
            report("process", "REQUIREMENTS.md 변경", "WARN", "HEAD 와 다름 — 리비전 중 요구 변경은 CHANGE_REQUESTS 로")
        by_area: dict[str, int] = {}
        for p in paths:
            for pre, name in AREAS:
                if p.startswith(pre):
                    by_area[name] = by_area.get(name, 0) + 1
                    break
        newest = []
        for p in paths[:2000]:
            f = ROOT / p
            if f.is_file():
                newest.append(f.stat().st_mtime)
        age = f", 가장 오래된 미커밋 변경 {_hm(min(newest))}" if newest else ""
        report("process", "커밋 안 된 변경", "WARN" if len(paths) > LIM["uncommitted_warn"] else "PASS",
               f"{len(paths)}개 (" + ", ".join(f"{k} {v}" for k, v in sorted(by_area.items(), key=lambda kv: -kv[1]))
               + f"){age} — 워크플로 단계마다 자기 경로만 커밋 (tools/checkpoint.py status)",
               metric=len(paths))
        changed_h = sorted({p for p in paths for h in HARNESS if p == h.rstrip("/") or p.startswith(h)})
        report("process", "하네스 파일 변경 (HEAD 대비)", "WARN" if changed_h else "PASS",
               ("검토·커밋 전 변경: " + ", ".join(changed_h[:8]) + " — 점검 도구를 고쳐 통과시키는 일을 막기 위해 표시")
               if changed_h else "verify·훅·CAD 점검 도구가 HEAD 와 같음", metric=len(changed_h) or None)
        rc, last = _git("log", "-1", "--format=%ct")
        prog = ROOT / "PROGRESS.md"
        if prog.exists() and last.strip().isdigit():
            lt = int(last.strip())
            pt = prog.stat().st_mtime
            issues = []
            if pt + 60 < lt:
                issues.append(f"마지막 커밋 {_hm(lt)} 보다 오래됨 ({_hm(pt)})")
            txt = prog.read_text(encoding="utf-8")
            sj = _load(ROOT / ".claude" / "settings.json")
            if isinstance(sj, dict) and sj.get("hooks") and re.search(r"승인 대기[^\n]*훅", txt):
                issues.append("'훅 승인 대기' 문구가 있으나 훅은 이미 설치됨")
            report("process", "PROGRESS.md 신선도", "WARN" if issues else "PASS",
                   "; ".join(issues) if issues else f"수정 {_hm(pt)}")
            locks = sorted((DESIGN / "locks").glob("*.lock")) if (DESIGN / "locks").exists() else []
            rows = len(re.findall(r"^\|\s*`", txt.split("## 작업 흐름")[0], re.M))
            report("process", "작업 중 표시 (locks · PROGRESS 표)", "INFO",
                   f"design/locks/*.lock {len(locks)}개, PROGRESS '지금 작업 중' 표 {rows}줄"
                   + (" — 잠금 없이 작업 중 (tools/lock.py claim 권장)" if not locks else ""))
        rc, tags = _git("tag")
        report("process", "리비전 태그", "INFO", f"{len(tags.split())}개" + (" — 리비전 끝에 태그(cad-rev2 등)" if not tags.split() else ""))
    # CHANGE_REQUESTS 형식 (감사 process N6)
    cr = DESIGN / "CHANGE_REQUESTS.md"
    if cr.exists():
        t = cr.read_text(encoding="utf-8")
        has_table = bool(re.search(r"^\|\s*ID\s*\|.*상태", t, re.M))
        report("process", "CHANGE_REQUESTS 형식", "PASS" if has_table else "WARN",
               "표(ID|…|상태) 있음" if has_table else "ID·상태·영향·반영 리비전 칸이 있는 표가 없음 (통합 담당)")
    req = DESIGN / "REQUIREMENTS.md"
    if req.exists():
        n = req.read_text(encoding="utf-8").count("[확인 필요]")
        report("process", "REQUIREMENTS [확인 필요]", "INFO", f"{n}개")
    # 도구 버전 고정 (감사 cad-1, printing N4)
    tc = _load(TOOLS / "toolchain.json")
    if isinstance(tc, dict):
        import importlib.metadata as im
        diffs = []
        for pkg, want in (tc.get("python_packages") or {}).items():
            try:
                have = im.version(pkg)
            except Exception:
                have = None
            if have != want:
                diffs.append(f"{pkg} {have or '없음'} (고정 {want})")
        nd = node()
        if nd and tc.get("node_major"):
            try:
                v = subprocess.run([nd, "--version"], capture_output=True, text=True, timeout=10).stdout.strip()
                if not v.lstrip("v").startswith(f"{tc['node_major']}."):
                    diffs.append(f"node {v} (고정 {tc['node_major']}.x)")
            except Exception:
                pass
        report("process", "도구 버전 고정 (tools/toolchain.json)", "WARN" if diffs else "PASS",
               "; ".join(diffs) if diffs else "build123d·OCP·node 가 고정 버전과 같음")
    # 훅 자체 시험 (감사 agents N1)
    th = TOOLS / "hooks" / "test_hooks.py"
    if th.exists():
        try:
            r = subprocess.run([sys.executable, str(th), "--quick"], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=60, cwd=ROOT)
            last = (r.stdout.strip().splitlines() or ["?"])[-1]
            report("process", "훅 자체 시험 (guard·stop·session)", "PASS" if r.returncode == 0 else "FAIL",
                   last if r.returncode == 0 else (r.stdout + r.stderr).strip().splitlines()[-3:].__str__())
        except subprocess.TimeoutExpired:
            report("process", "훅 자체 시험 (guard·stop·session)", "FAIL", "60 s 시간 초과")


# --------------------------------------------------------------------------- main
def _key(r: dict) -> str:
    return f"{r['group']}/{r['name']}"


def load_baseline(p: Path) -> dict:
    d = _load(p) if p.exists() else {}
    return (d.get("known") or {}) if isinstance(d, dict) else {}


def is_known(r: dict, base: dict) -> bool:
    b = base.get(_key(r))
    if not b:
        return False
    bm, m = b.get("metric"), r.get("metric")
    if isinstance(bm, (int, float)) and isinstance(m, (int, float)):
        return m <= bm  # 나빠지면 새 FAIL
    return True


ALL_GROUPS = ["html", "design", "cad", "aero", "consist", "process"]


def main() -> int:
    ap = argparse.ArgumentParser(description="빠른 점검 (읽기 전용)")
    ap.add_argument("--only", nargs="+", choices=ALL_GROUPS)
    ap.add_argument("--no-cad", action="store_true", help="CAD 결과 읽기 생략")
    ap.add_argument("--strict", action="store_true", help="STALE 도 FAIL 로 셈")
    ap.add_argument("--new-only", action="store_true", help="기준선에 없는 새 FAIL 만 종료 코드에 반영")
    ap.add_argument("--baseline", default=str(TOOLS / "verify_baseline.json"))
    ap.add_argument("--json-out", help="결과 JSON 저장 경로 (프로젝트 밖 권장)")
    ap.add_argument("--cad-out", help=argparse.SUPPRESS)  # 변형 시험용: 다른 CAD out 폴더
    a = ap.parse_args()
    groups = list(a.only or ALL_GROUPS)
    if a.no_cad and "cad" in groups:
        groups.remove("cad")
    t0 = time.time()
    print(f"verify.py — {ROOT}")
    ev = None
    if "html" in groups:
        with tempfile.TemporaryDirectory(prefix="verify_") as td:
            check_html(Path(td))
    if "design" in groups:
        check_design()
    if any(g in groups for g in ("design", "cad", "aero")):
        ev = design_eval()
        if "_error" in ev:
            ev = None
    if "cad" in groups:
        check_cad(Path(a.cad_out).resolve() if a.cad_out else CAD_OUT, ev)
    if "aero" in groups:
        check_aero(ev)
    if "consist" in groups:
        check_consist()
    if "process" in groups:
        check_process()

    base = load_baseline(Path(a.baseline))
    fail_like = [r for r in results if r["status"] == "FAIL" or (a.strict and r["status"] == "STALE")]
    new = [r for r in fail_like if not is_known(r, base)]
    known = [r for r in fail_like if is_known(r, base)]
    n = {s: sum(1 for r in results if r["status"] == s) for s in ("PASS", "FAIL", "WARN", "STALE", "SKIP", "INFO")}
    print("\n" + "=" * 60)
    print(f"PASS {n['PASS']}  FAIL {n['FAIL']}  WARN {n['WARN']}  STALE {n['STALE']}  SKIP {n['SKIP']}"
          f"  ({time.time() - t0:.1f} s)")
    if n["STALE"]:
        print(f"STALE {n['STALE']}개 = 입력보다 오래된 결과. 근거로 쓰지 말고 담당이 다시 돌릴 것"
              + (" (--strict 이므로 FAIL 로 셈)" if a.strict else " (--strict 면 FAIL)"))
    failed = new if a.new_only else fail_like
    print("RESULT: " + ("FAIL" if failed else "PASS")
          + (f"  (새 FAIL {len(new)}, 기준선에 있는 FAIL {len(known)})" if base or a.new_only else ""))
    for r in fail_like:
        tag = "기준선" if is_known(r, base) else "새로"
        print(f"  {r['status']} {_key(r)}" + (f"  [{tag}]" if base else ""))
    if a.json_out:
        Path(a.json_out).write_text(json.dumps({
            "time": datetime.now().isoformat(timespec="seconds"), "argv": sys.argv[1:], "groups": groups,
            "counts": n, "result": "FAIL" if failed else "PASS",
            "new_fail": [_key(r) for r in new], "known_fail": [_key(r) for r in known], "results": results},
            ensure_ascii=False, indent=1), encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
