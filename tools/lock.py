#!/usr/bin/env python3
"""lock.py — 작업 중 표시(잠금) 만들기·풀기·보기 (감사 agents A1, process P9)

잠금 파일 design/locks/<이름>.lock : 첫 줄 = 역할(AGENT_ROLE), 다음 줄부터 잠글 경로(프로젝트 기준), '#' 줄은 메모.
tools/hooks/guard_edit.py 가 이 파일을 읽어, 다른 역할이 잠긴 경로를 Edit/Write 하면 막는다(종료 코드 2).
(Bash 로 쓰는 것은 훅이 막지 못한다 — 규칙으로 지킨다.)

사용
  python tools/lock.py list                                    # 잠금 목록 + PROGRESS '지금 작업 중' 표에 붙일 줄
  python tools/lock.py claim cad-rev2 design/cad/ design/modules/ --note "rev2 마무리"
  python tools/lock.py release cad-rev2
워크플로 스크립트: 시작 단계에서 claim, 마지막 단계(커밋 뒤)에서 release. 중단되면 잠금이 남으므로
다시 띄울 때 list 로 확인하고 같은 역할 이름으로 이어서 쓴다.
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCKS = ROOT / "design" / "locks"


def read(lk: Path) -> dict:
    lines = lk.read_text(encoding="utf-8").split("\n")
    return {"name": lk.stem, "owner": lines[0].strip(),
            "paths": [l.strip() for l in lines[1:] if l.strip() and not l.startswith("#")],
            "notes": [l[1:].strip() for l in lines[1:] if l.startswith("#")],
            "mtime": datetime.fromtimestamp(lk.stat().st_mtime).strftime("%Y-%m-%d %H:%M")}


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    a = sys.argv[1:]
    cmd = a[0] if a else "list"
    if cmd == "claim" and len(a) >= 3:
        role, rest = a[1], a[2:]
        note = ""
        if "--note" in rest:
            i = rest.index("--note")
            note, rest = " ".join(rest[i + 1:]), rest[:i]
        others = [read(l) for l in LOCKS.glob("*.lock")] if LOCKS.exists() else []
        clash = [(o["owner"], p) for o in others if o["owner"] != role for p in rest
                 for q in o["paths"] if p.startswith(q) or q.startswith(p)]
        if clash:
            print("이미 잠김: " + ", ".join(f"{p} ← {o}" for o, p in clash))
            return 1
        LOCKS.mkdir(parents=True, exist_ok=True)
        (LOCKS / f"{role}.lock").write_text(
            role + "\n" + "\n".join(rest) + f"\n# 시작 {datetime.now().isoformat(timespec='minutes')}"
            + (f"\n# {note}" if note else "") + "\n", encoding="utf-8")
        print(f"잠금: {role} → {', '.join(rest)}  (에이전트 환경에 AGENT_ROLE={role})")
        return 0
    if cmd == "release" and len(a) >= 2:
        lk = LOCKS / f"{a[1]}.lock"
        if lk.exists():
            lk.unlink()
            print("풀림:", a[1])
            return 0
        print("잠금 없음:", a[1])
        return 1
    locks = [read(l) for l in sorted(LOCKS.glob("*.lock"))] if LOCKS.exists() else []
    if not locks:
        print("잠금 없음 (design/locks)")
        return 0
    print("| 경로 | 누가 | 시작 | 메모 |\n|---|---|---|---|")
    for l in locks:
        print(f"| {', '.join('`' + p + '`' for p in l['paths'])} | {l['owner']} | {l['mtime']} | {'; '.join(l['notes'])} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
