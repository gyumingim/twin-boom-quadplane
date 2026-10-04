"""PreToolUse 훅: 고정 요구사항·참고자료·잠긴 폴더 편집을 막는다(종료 코드 2 = 차단)."""
import json, os, pathlib, sys
sys.stderr.reconfigure(encoding="utf-8")
try:
    data = json.load(sys.stdin)
except Exception:
    sys.exit(0)
ti = data.get("tool_input") or {}
p = ti.get("file_path") or ti.get("notebook_path") or ""
root = pathlib.Path(os.environ.get("CLAUDE_PROJECT_DIR") or pathlib.Path(__file__).resolve().parents[2]).resolve()
try:
    rel = pathlib.Path(p).resolve().relative_to(root).as_posix()
except Exception:
    sys.exit(0)
BLOCK = ["design/REQUIREMENTS.md", "vtol_docs/", "mugin_docs/", "dummy/", ".claude/settings"]
for b in BLOCK:
    if rel == b or rel.startswith(b):
        print(f"{rel} 는 보호된 파일이다. 요구 변경은 design/CHANGE_REQUESTS.md 에 적어라.", file=sys.stderr)
        sys.exit(2)
# 잠금 파일: design/locks/*.lock — 첫 줄 = 역할 이름, 다음 줄부터 잠글 경로
locks = root / "design" / "locks"
me = os.environ.get("AGENT_ROLE", "")
for lk in (locks.glob("*.lock") if locks.exists() else []):
    lines = lk.read_text(encoding="utf-8").split("\n")
    owner, paths = lines[0].strip(), [l.strip() for l in lines[1:] if l.strip()]
    if owner != me and any(rel.startswith(x) for x in paths):
        print(f"{rel} 는 '{owner}' 가 작업 중이다({lk.name}). 읽기만 하라.", file=sys.stderr)
        sys.exit(2)
sys.exit(0)
