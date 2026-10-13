#!/usr/bin/env python3
"""checkpoint.py — 세션 한도·중단 대비 체크포인트 (감사 agents N5, process N4)

워크플로가 사용 한도 등으로 중간에 죽으면 커밋 안 된 변경만 남는다. 이 도구는
  status : 영역(소유 경로)별 커밋 안 된 변경, 잠금, 낡은 결과, 마지막 verify 상태를 한눈에 보여 주고 '다시 시작하는 법'을 안내
  save   : 지정한 경로만 WIP 커밋 (git add -A 금지 규칙을 지키려고 경로를 반드시 받음)
을 한다. save 는 커밋을 만들므로 사용자가 원할 때·워크플로의 단계 끝에서만 쓴다(이 도구가 스스로 부르지 않음).

사용
  python tools/checkpoint.py status
  python tools/checkpoint.py save "cad rev2: wing parts" design/cad/parts_wing.py design/cad/out/manifest.json
  python tools/checkpoint.py save --dry-run "msg" design/analysis/

재개 요령(요약)
  1. status 로 무엇이 남았는지 본다. 잠금(design/locks)이 남아 있으면 같은 역할 이름으로 이어서 한다.
  2. 단계 결과 파일(.done.json 같은 완료 표시)이 있는 단계는 건너뛰게 워크플로를 짠다 — 다시 돌리면 실패한 에이전트 뒤의 단계가 모두 다시 돈다.
  3. 다시 띄우기 전에 save 로 지금까지를 WIP 커밋해 두면, 재실행이 덮어써도 되돌릴 수 있다.
  4. Claude Code 의 체크포인트(rewind)는 Bash·서브에이전트가 바꾼 파일을 되돌리지 못한다 — git 이 유일한 안전망.
     https://code.claude.com/docs/en/checkpointing
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AREAS = [("design/cad/", "CAD (cad 담당·통합)"), ("design/analysis/", "공력 (공력 담당)"),
         ("design/modules/", "설명서 모듈"), ("design/build_guide.html", "설명서"),
         ("design/airframe_design.html", "계산기 (통합)"), ("design/research/", "조사"),
         ("tools/", "하네스 (통합)"), ("design/", "기준 문서 (사용자·통합)"), ("", "루트")]


def git(*a: str) -> tuple[int, str]:
    r = subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout + r.stderr


def status() -> int:
    _, st = git("status", "--porcelain")
    rows = [(ln[:2], ln[3:].strip().strip('"')) for ln in st.splitlines() if ln.strip()]
    by: dict[str, list] = {}
    for code, p in rows:
        for pre, name in AREAS:
            if p.startswith(pre):
                by.setdefault(name, []).append((code, p))
                break
    _, last = git("log", "-1", "--format=%h %ci %s")
    print(f"마지막 커밋: {last.strip()}")
    print(f"커밋 안 된 항목: {len(rows)}개 (폴더째 미추적은 1개로 셈)")
    for name, items in sorted(by.items(), key=lambda kv: -len(kv[1])):
        newest = max(((ROOT / p).stat().st_mtime for _, p in items if (ROOT / p).exists()), default=0)
        print(f"  {name:28} {len(items):5}개  최근 수정 {datetime.fromtimestamp(newest).strftime('%m-%d %H:%M') if newest else '-'}")
        for code, p in items[:3]:
            print(f"      {code} {p}")
    locks = sorted((ROOT / "design" / "locks").glob("*.lock")) if (ROOT / "design" / "locks").exists() else []
    print("잠금: " + (", ".join(f"{l.stem}({l.read_text(encoding='utf-8').splitlines()[0]})" for l in locks) or "없음"))
    out = ROOT / "design" / "cad" / "out"
    man = out / "manifest.json"
    if man.exists():
        old = [p.name for p in out.glob("*.json") if p.name != "manifest.json" and p.stat().st_mtime < man.stat().st_mtime]
        print(f"manifest 보다 오래된 CAD 결과: {', '.join(old) or '없음'}")
    print("\n다음: python tools/verify.py --new-only  →  자기 소유 경로만 save  →  워크플로 재개 (위 docstring '재개 요령')")
    return 0


def save(args: list[str]) -> int:
    dry = "--dry-run" in args
    args = [x for x in args if x != "--dry-run"]
    if len(args) < 2:
        print("사용: checkpoint.py save [--dry-run] \"메시지\" 경로1 [경로2 ...]  (git add -A 금지 — 경로를 지정)")
        return 2
    msg, paths = args[0], args[1:]
    bad = [p for p in paths if p in (".", "-A", "--all", "*")]
    if bad:
        print("전체 추가는 금지(CLAUDE.md 6장):", bad)
        return 2
    if dry:
        _, st = git("status", "--porcelain", "--", *paths)
        print(f"[dry-run] WIP: {msg}\n{st}")
        return 0
    rc, o = git("add", "--", *paths)
    if rc:
        print(o)
        return rc
    rc, o = git("commit", "-m", f"WIP: {msg}", "--", *paths)
    print(o.strip())
    return rc


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    a = sys.argv[1:]
    if not a or a[0] == "status":
        return status()
    if a[0] == "save":
        return save(a[1:])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
