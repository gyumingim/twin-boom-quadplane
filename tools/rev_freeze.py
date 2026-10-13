#!/usr/bin/env python3
"""rev_freeze.py — 리비전 입력 고정 (감사 process P2 / N2)

리비전을 시작할 때 설계 입력의 해시를 tools/rev_freeze.json 에 적어 두고, verify.py [3] 이 그 뒤 바뀌었는지 FAIL 로 알린다.
고정 대상: REQUIREMENTS.md, computeDesign 원천(airframe_design.html 의 computeDesign 스크립트), design/cad/geom_*.json 의 inputs,
          design/cad/REV*_REQUIREMENTS.md
사용
  python tools/rev_freeze.py show            # 지금 해시
  python tools/rev_freeze.py save rev3       # 리비전 시작 때만 (사용자 확인 뒤, 통합 담당) — tools/rev_freeze.json 을 씀
  python tools/rev_freeze.py check           # 고정과 비교 (verify.py 가 부름)
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "design"
FREEZE = ROOT / "tools" / "rev_freeze.json"


def _h(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:12]


def current() -> dict[str, str]:
    out: dict[str, str] = {}
    req = D / "REQUIREMENTS.md"
    if req.exists():
        out["design/REQUIREMENTS.md"] = _h(req.read_bytes())
    html = D / "airframe_design.html"
    if html.exists():
        t = html.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"<script[^>]*>((?:(?!</script>).)*function computeDesign.*?)</script>", t, re.S)
        out["computeDesign 원천"] = _h((m.group(1) if m else t).encode("utf-8"))
    for g in sorted((D / "cad").glob("geom_*.json")):
        try:
            inp = json.loads(g.read_text(encoding="utf-8")).get("inputs")
            out[f"design/cad/{g.name} inputs"] = _h(json.dumps(inp, sort_keys=True).encode())
        except Exception:
            out[f"design/cad/{g.name} inputs"] = "읽기 실패"
    for r in sorted((D / "cad").glob("REV*_REQUIREMENTS.md")):
        out[f"design/cad/{r.name}"] = _h(r.read_bytes())
    return out


def compare() -> list[str]:
    """고정과 다른 항목 이름 목록 (고정 파일 없으면 [])."""
    if not FREEZE.exists():
        return []
    fz = json.loads(FREEZE.read_text(encoding="utf-8"))
    now = current()
    return [k for k, v in (fz.get("hashes") or {}).items() if now.get(k) != v]


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    cmd = sys.argv[1] if len(sys.argv) > 1 else "show"
    if cmd == "save":
        rev = sys.argv[2] if len(sys.argv) > 2 else "rev?"
        FREEZE.write_text(json.dumps({"rev": rev, "time": datetime.now().isoformat(timespec="seconds"),
                                      "hashes": current()}, ensure_ascii=False, indent=1), encoding="utf-8")
        print("고정:", FREEZE, "— PROGRESS.md 리비전 표에 해시를 한 줄 적고 커밋하라")
        return 0
    if cmd == "check":
        d = compare()
        print("고정과 같음" if not d else "바뀜: " + ", ".join(d))
        return 1 if d else 0
    for k, v in current().items():
        print(f"{v}  {k}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
