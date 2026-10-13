#!/usr/bin/env python3
"""test_hooks.py — 훅 스크립트 자체 시험 (읽기 전용: 프로젝트 파일을 쓰지 않음, 잠금 시험은 임시 폴더에서)

guard_edit.py 에 JSON 페이로드를 '바이트(UTF-8)'로 넣어 종료 코드를 본다. 한글 절대 경로, 소문자, 슬래시 방향,
상대 경로, 깨진 JSON, stdin 인코딩(cp949/utf-8) 환경을 모두 시험. 각 실행 시간도 잰다(guard < 5 s).
  python tools/hooks/test_hooks.py           # 전부 (stop_check 실제 실행 포함, 수 초)
  python tools/hooks/test_hooks.py --quick   # stop_check 는 stop_hook_active 경로만 (verify.py 가 부름)
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HOOKS = Path(__file__).resolve().parent
ROOT = HOOKS.parent.parent
GUARD = HOOKS / "guard_edit.py"
STOP = HOOKS / "stop_check.py"
SESSION = HOOKS / "session_start.py"
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def run(script: Path, payload, env_extra: dict | None = None, timeout=60) -> tuple[int, float, str]:
    env = dict(os.environ)
    env.pop("AGENT_ROLE", None)
    env["CLAUDE_PROJECT_DIR"] = str(ROOT)
    if env_extra:
        env.update(env_extra)
    data = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    t = time.time()
    r = subprocess.run([sys.executable, str(script)], input=data, capture_output=True, env=env, timeout=timeout)
    return r.returncode, time.time() - t, r.stderr.decode("utf-8", "replace").strip()


def edit(path: str, tool: str = "Edit", cwd: str | None = None) -> dict:
    d = {"tool_name": tool, "tool_input": {"file_path": path, "old_string": "a", "new_string": "b"},
         "hook_event_name": "PreToolUse"}
    if cwd:
        d["cwd"] = cwd
    return d


def main() -> int:
    quick = "--quick" in sys.argv
    R = str(ROOT)
    cases = [
        ("REQUIREMENTS 절대 경로(역슬래시, 한글)", edit(R + "\\design\\REQUIREMENTS.md"), 2, None),
        ("REQUIREMENTS 슬래시", edit(R.replace("\\", "/") + "/design/REQUIREMENTS.md"), 2, None),
        ("REQUIREMENTS 소문자 경로", edit(R.lower() + "\\design\\requirements.md"), 2, None),
        ("REQUIREMENTS 상대 경로 + cwd", edit("design/REQUIREMENTS.md", cwd=R), 2, None),
        ("REQUIREMENTS Write", edit(R + "\\design\\REQUIREMENTS.md", tool="Write"), 2, None),
        ("REQUIREMENTS stdin cp949 환경", edit(R + "\\design\\REQUIREMENTS.md"), 2, {"PYTHONIOENCODING": "cp949"}),
        ("REQUIREMENTS PYTHONIOENCODING 없음", edit(R + "\\design\\REQUIREMENTS.md"), 2, {"PYTHONIOENCODING": ""}),
        ("vtol_docs 안 파일", edit(R + "\\vtol_docs\\x.md"), 2, None),
        (".claude/settings.json", edit(R + "\\.claude\\settings.json"), 2, None),
        (".claude/settings.local.json", edit(R + "\\.claude\\settings.local.json"), 2, None),
        ("NotebookEdit 보호 경로", {"tool_name": "NotebookEdit", "tool_input": {"notebook_path": R + "\\dummy\\a.ipynb"}}, 2, None),
        ("깨진 JSON → 막음(fail-closed)", b'{"tool_name": "Edit", "tool_input": {"file_path": "C:\\Users\\x', 2, None),
        ("file_path 없는 Edit → 막음", {"tool_name": "Edit", "tool_input": {}}, 2, None),
        ("PROGRESS.md 허용", edit(R + "\\PROGRESS.md"), 0, None),
        ("PROGRESS.md stdin cp949 환경 허용", edit(R + "\\PROGRESS.md"), 0, {"PYTHONIOENCODING": "cp949"}),
        ("design/DECISIONS.md 허용", edit(R + "\\design\\DECISIONS.md"), 0, None),
        ("REQUIREMENTS 와 이름만 비슷한 파일 허용", edit(R + "\\design\\REQUIREMENTS_notes.md"), 0, None),
        ("프로젝트 밖(스크래치) 허용", edit(str(Path(tempfile.gettempdir()) / "x.txt")), 0, None),
    ]
    fails = 0
    tmax = 0.0
    for name, payload, want, env in cases:
        rc, dt, err = run(GUARD, payload, env)
        tmax = max(tmax, dt)
        ok = rc == want
        fails += not ok
        print(f"  [{'PASS' if ok else 'FAIL'}] guard: {name} → exit {rc} (기대 {want}, {dt:.2f} s)" + ("" if ok else f" | {err[:120]}"))

    # 잠금 시험: 임시 프로젝트 루트에서
    with tempfile.TemporaryDirectory(prefix="hooktest_") as td:
        troot = Path(td) / "프로젝트"
        (troot / "design" / "locks").mkdir(parents=True)
        (troot / "design" / "locks" / "cad.lock").write_text("cad-rev2\ndesign/cad/\n", encoding="utf-8")
        target = str(troot / "design" / "cad" / "parts_wing.py")
        for name, role, want in [("잠긴 경로, 다른 역할 → 막음", "wing", 2), ("잠긴 경로, 역할 없음(워크플로 서브에이전트) → 허용", "", 0), ("잠긴 경로, 같은 역할 → 허용", "cad-rev2", 0)]:
            rc, dt, err = run(GUARD, edit(target), {"CLAUDE_PROJECT_DIR": str(troot), "AGENT_ROLE": role})
            ok = rc == want
            fails += not ok
            tmax = max(tmax, dt)
            print(f"  [{'PASS' if ok else 'FAIL'}] guard: {name} → exit {rc} (기대 {want})" + ("" if ok else f" | {err[:120]}"))

    ok = tmax < 5.0
    fails += not ok
    print(f"  [{'PASS' if ok else 'FAIL'}] guard 최대 실행 시간 {tmax:.2f} s (< 5 s)")

    # stop_check: 재진입 방지 경로는 바로 0
    rc, dt, _ = run(STOP, {"stop_hook_active": True, "hook_event_name": "Stop"})
    ok = rc == 0 and dt < 5
    fails += not ok
    print(f"  [{'PASS' if ok else 'FAIL'}] stop_check: stop_hook_active=true → exit {rc} ({dt:.2f} s)")
    if not quick:
        rc, dt, err = run(STOP, {"stop_hook_active": False, "hook_event_name": "Stop"}, timeout=120)
        ok = rc in (0, 2) and dt < 110
        fails += not ok
        print(f"  [{'PASS' if ok else 'FAIL'}] stop_check: 실제 실행 → exit {rc} ({dt:.1f} s, 0=통과 2=새 FAIL 로 막음)"
              + (f"\n      {err[:300]}" if rc == 2 else ""))
    # session_start: 출력에 PROGRESS 포함, 빠름
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(ROOT))
    t = time.time()
    r = subprocess.run([sys.executable, str(SESSION)], input=b"{}", capture_output=True, env=env, timeout=60)
    dt = time.time() - t
    txt = r.stdout.decode("utf-8", "replace")
    ok = r.returncode == 0 and "PROGRESS" in txt and dt < 10
    fails += not ok
    print(f"  [{'PASS' if ok else 'FAIL'}] session_start: exit {r.returncode}, {len(txt)}자, {dt:.2f} s")

    print(f"hooks test: {'PASS' if not fails else 'FAIL'} ({fails} 실패, guard 최대 {tmax:.2f} s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
