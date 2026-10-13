#!/usr/bin/env python3
"""verify_baseline.py — '알려진 FAIL' 기준선 만들기 (Stop 훅의 --new-only 가 씀)

기준선에 있는 FAIL 은 Stop 훅이 막지 않는다(예: 사용자 결정을 기다리는 무게 목표). 수치(metric)가 기준선보다
나빠지면 다시 '새 FAIL' 이 된다. 기준선은 리비전 시작·끝, 또는 사용자가 FAIL 을 '알고 넘어가기'로 정했을 때만 갱신한다.
사용
  python tools/verify_baseline.py show     # 지금 기준선
  python tools/verify_baseline.py save     # verify.py 전체를 돌려 지금의 FAIL·STALE 을 기준선으로 저장 (통합 담당)
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "tools" / "verify_baseline.json"


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if len(sys.argv) > 1 and sys.argv[1] == "save":
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "v.json"
            subprocess.run([sys.executable, str(ROOT / "tools" / "verify.py"), "--json-out", str(out),
                            "--baseline", os.devnull], cwd=ROOT, capture_output=True)
            d = json.loads(out.read_text(encoding="utf-8"))
        known = {f"{r['group']}/{r['name']}": {"status": r["status"], "metric": r.get("metric"), "detail": r["detail"][:200]}
                 for r in d["results"] if r["status"] in ("FAIL", "STALE")}
        BASE.write_text(json.dumps({
            "_about": "verify.py --new-only 가 '알려진 FAIL' 로 보는 목록. metric 이 커지면 새 FAIL. 리비전 경계에서만 갱신(tools/verify_baseline.py save).",
            "created": datetime.now().isoformat(timespec="seconds"), "known": known}, ensure_ascii=False, indent=1),
            encoding="utf-8")
        print(f"{len(known)}개 저장: {BASE}")
        return 0
    if not BASE.exists():
        print("기준선 없음")
        return 0
    d = json.loads(BASE.read_text(encoding="utf-8"))
    print("생성", d.get("created"))
    for k, v in (d.get("known") or {}).items():
        print(f"  {v.get('status'):5} {k}  (metric {v.get('metric')})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
