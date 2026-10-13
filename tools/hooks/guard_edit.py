"""PreToolUse 훅: 고정 요구사항·참고자료·설정·잠긴 폴더 편집을 막는다(종료 코드 2 = 차단).

- 입력은 바이트로 읽어 UTF-8 로 해석한다 (Windows 에서 stdin 이 cp949 면 한글 경로가 깨져 JSON 해석이 실패하던 문제, 감사 agents N1).
- Edit/Write 계열인데 입력을 해석하지 못하면 막는다(fail-closed). 프로젝트 밖 경로는 허용.
- 경로 비교는 대소문자·슬래시 방향을 맞춘 뒤 한다(os.path.normcase).
- 잠금: design/locks/*.lock — 첫 줄 = 역할 이름, 다음 줄부터 잠글 경로(프로젝트 기준 상대 경로). AGENT_ROLE 이 같으면 통과.
시험: python tools/hooks/test_hooks.py
"""
import json
import os
import sys

BLOCK = ["design/REQUIREMENTS.md", "vtol_docs/", "mugin_docs/", "dummy/", ".claude/settings"]
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


def out(msg: str, code: int) -> None:
    try:
        sys.stderr.buffer.write((msg + "\n").encode("utf-8"))
        sys.stderr.flush()
    except Exception:
        pass
    sys.exit(code)


def norm(p: str) -> str:
    return os.path.normcase(os.path.normpath(os.path.abspath(p))).replace("\\", "/")


def main() -> None:
    raw = sys.stdin.buffer.read()
    data = None
    for enc in ("utf-8-sig", "cp949"):
        try:
            data = json.loads(raw.decode(enc))
            break
        except Exception:
            continue
    if not isinstance(data, dict):
        out("guard_edit: 훅 입력(JSON)을 해석하지 못해 편집을 막았다(fail-closed). tools/hooks/test_hooks.py 로 확인하라.", 2)
    tool = data.get("tool_name") or ""
    ti = data.get("tool_input") or {}
    p = ti.get("file_path") or ti.get("notebook_path") or ""
    if not p:
        if tool in EDIT_TOOLS:
            out(f"guard_edit: {tool} 입력에 file_path 가 없어 막았다.", 2)
        sys.exit(0)
    root_raw = os.environ.get("CLAUDE_PROJECT_DIR") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    try:
        root = norm(root_raw)
        if not os.path.isabs(p):
            p = os.path.join(data.get("cwd") or root_raw, p)
        full = norm(p)
    except Exception as e:  # noqa: BLE001
        out(f"guard_edit: 경로를 해석하지 못해 막았다: {e}", 2)
    if not (full == root or full.startswith(root + "/")):
        sys.exit(0)  # 프로젝트 밖 (스크래치 등)
    rel = full[len(root) + 1:]
    for b in BLOCK:
        bn = os.path.normcase(b).replace("\\", "/")
        if rel == bn.rstrip("/") or rel.startswith(bn):
            out(f"{rel} 는 보호된 파일이다. 요구 변경은 design/CHANGE_REQUESTS.md 에 적어라.", 2)
    locks = os.path.join(root_raw, "design", "locks")
    me = os.environ.get("AGENT_ROLE", "")
    # 역할 이름(AGENT_ROLE)이 없는 세션·서브에이전트는 잠금으로 막지 않는다 — 워크플로 서브에이전트는 역할을 못 받아
    # 잠금을 만든 워크플로 자신의 모듈 담당까지 막혔던 문제(2026-10-05 rev3). 잠금은 역할을 가진 에이전트끼리의 약속.
    if os.path.isdir(locks) and me:
        for name in sorted(os.listdir(locks)):
            if not name.endswith(".lock"):
                continue
            try:
                with open(os.path.join(locks, name), encoding="utf-8") as f:
                    lines = f.read().split("\n")
            except Exception:
                continue
            owner = lines[0].strip()
            paths = [os.path.normcase(x.strip()).replace("\\", "/") for x in lines[1:] if x.strip() and not x.startswith("#")]
            if owner != me and any(rel == x.rstrip("/") or rel.startswith(x) for x in paths):
                out(f"{rel} 는 '{owner}' 가 작업 중이다({name}). 읽기만 하라. (python tools/lock.py list)", 2)
    sys.exit(0)


if __name__ == "__main__":
    main()
