"""make_variant_summary.py — 피토판 (CR-P1) 빌드 요약 out_pitot/pitot_variant.json + iface 사본 pitot_iface.json (통합 담당)

입력: out_pitot/wing_report_pitot.json (WING_PITOT=1 날개 빌드), out_pitot/fus_check_pitot.json (FUS_PITOT=1 동체 빌드),
      out_pitot/conduit_align.json, out/manifest.json (기본판 = 피토 꺼짐) 와 피토판 manifest (인자로 경로).
  python out_pitot/make_variant_summary.py <피토판 날개 manifest.json> <피토판 동체 manifest.json>
설명서(build_guide.js)가 두 JSON 을 PITOT_IFACE 로 넣는다.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAD = HERE.parent
sys.path.insert(0, str(CAD))

J = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))  # noqa: E731


def delta(base, var, prefix):
    out, tot = {}, 0.0
    for n, e in var.items():
        if n.startswith("_") or not n.startswith(prefix):
            continue
        b = base.get(n, {}).get("est_mass_g", 0.0)
        d = e["est_mass_g"] - b
        if abs(d) > 0.05:
            out[n] = {"base_g": round(b, 1), "pitot_g": round(e["est_mass_g"], 1), "d_g": round(d, 1)}
            tot += d
    return out, round(tot, 1)


def main() -> int:
    base = J(CAD / "out" / "manifest.json")["parts"]
    wv = J(sys.argv[1])["parts"]
    fv = J(sys.argv[2])["parts"]
    wr = J(HERE / "wing_report_pitot.json")
    al = J(HERE / "conduit_align.json")
    dw, tw = delta(base, wv, ("wing_", "pitot_cover"))
    df, tf = delta(base, fv, ("fus_",))
    pit = wr.get("pitot", {})
    n_ok = sum(1 for v in pit.get("items", {}).values() if v.get("ok"))
    gate = (wr.get("budget") or [None, None])[1]
    res = {
        "made": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "status": "CR-P1 피토판 (rev3.3 대기) — out/ 기본판에는 없음",
        "source": {"wing": "WING_PITOT=1 CAD_OUT=<폴더> python parts_wing.py (커밋 8c21f51)",
                   "fuselage": "FUS_PITOT=1 CAD_OUT=<폴더> python parts_fuselage.py (커밋 4659cc0)",
                   "git": subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=CAD, capture_output=True, text=True).stdout.strip()},
        "wing": {"pitot_checks": f"{n_ok}/{len(pit.get('items', {}))}", "ok": wr.get("ok"), "mass_gate_ok": wr.get("mass_gate_ok"),
                 "gate": ("통과" if wr.get("mass_gate_ok") else f"FAIL {wr.get('mass_total_g')} > {gate}"),
                 "solids_bed_interf": "20 솔리드 유효 · 240 이내 · 간섭 0 · 드라이버 길 15/15 (날개 담당 보고 7.2)"},
        "align": {"ok": al.get("ok"), "parts": len(al.get("parts", {})),
                  "common_mm3": round(sum(p["common_d9.6_mm3"] for p in al.get("parts", {}).values()), 3)},
        "mass": {"wing_g": tw, "fus_g": tf, "printed_g": round(tw + tf, 1), "wing_total_g": wr.get("mass_total_g"), "wing_gate_g": gate,
                 "parts": {**dw, **df}, "note": "모델 g (PLA 밀도, 슬라이서 보정 전). 구입품은 pitot_iface.json mass_total_g (추정)"},
    }
    (HERE / "pitot_variant.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    subprocess.run([sys.executable, str(CAD / "iface_pitot.py"), "--json"], cwd=CAD, check=True)
    print(json.dumps(res["mass"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
