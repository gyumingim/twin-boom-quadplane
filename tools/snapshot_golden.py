#!/usr/bin/env python3
"""snapshot_golden.py — CAD 파트 부피·크기 골든 스냅숏 (감사 cad N2)

verify.py [3] 이 tools/golden_parts.json 이 있으면 manifest 와 비교해 부피 ±10 %, 크기 ±5 mm 를 넘는 파트를 FAIL 로 알린다
(예: fus_shell_centre 가 12×12×5 mm 조각으로 내보내진 일). 한계값은 tools/limits.json.
사용
  python tools/snapshot_golden.py show       # 지금 manifest 요약
  python tools/snapshot_golden.py save       # 리비전 끝(사용자·리뷰 담당이 결과를 확인한 뒤)에만 — tools/golden_parts.json 을 씀
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "design" / "cad" / "out" / "manifest.json"
GOLD = ROOT / "tools" / "golden_parts.json"


def snapshot() -> dict:
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    return {n: {"volume_mm3": v.get("volume_mm3"), "size": (v.get("bbox_datum") or {}).get("size"),
                "material": v.get("material"), "time": v.get("time")}
            for n, v in (m.get("parts") or {}).items() if isinstance(v, dict) and not n.startswith("_")}


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    snap = snapshot()
    if len(sys.argv) > 1 and sys.argv[1] == "save":
        GOLD.write_text(json.dumps({"created": datetime.now().isoformat(timespec="seconds"),
                                    "manifest_mtime": datetime.fromtimestamp(MANIFEST.stat().st_mtime).isoformat(timespec="seconds"),
                                    "parts": snap}, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{len(snap)}개 파트 저장: {GOLD}")
        return 0
    for n, v in snap.items():
        print(f"{n:24} {v['volume_mm3']!s:>10} mm³  {v['size']}  {v['material']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
