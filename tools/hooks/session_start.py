"""SessionStart 훅: 세션 시작·재개·압축 후 진행 상태를 Claude 맥락에 넣는다.

PROGRESS.md 와 최근 커밋에 더해, PROGRESS 가 낡았는지·커밋 안 된 변경 수·작업 중 잠금을 짧게 알린다
(감사 agents N9, process N4/N5). 중단된 워크플로를 다시 띄울 때는 tools/checkpoint.py status 를 먼저 보라고 안내.
"""
import pathlib
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
root = pathlib.Path(__file__).resolve().parents[2]
progress = root / "PROGRESS.md"


def git(*a):
    try:
        return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=10).stdout
    except Exception:
        return ""


print("== PROGRESS.md ==")
print(progress.read_text(encoding="utf-8")[:6000] if progress.exists() else "(없음)")
print("== 최근 커밋 ==\n" + git("log", "--oneline", "-5"))
notes = []
last = git("log", "-1", "--format=%ct").strip()
if progress.exists() and last.isdigit() and progress.stat().st_mtime + 60 < int(last):
    notes.append("PROGRESS.md 가 마지막 커밋보다 오래됨 — 위 내용이 실제와 다를 수 있음. verify.py 결과를 우선한다.")
n_dirty = len([ln for ln in git("status", "--porcelain").splitlines() if ln.strip()])
if n_dirty:
    notes.append(f"커밋 안 된 변경 {n_dirty}개 — 중단된 워크플로를 다시 띄우기 전에 `python tools/checkpoint.py status`.")
locks = sorted((root / "design" / "locks").glob("*.lock")) if (root / "design" / "locks").exists() else []
if locks:
    notes.append("작업 중 잠금: " + ", ".join(l.stem + "(" + l.read_text(encoding="utf-8").split("\n")[0].strip() + ")" for l in locks))
if notes:
    print("== 주의 ==\n- " + "\n- ".join(notes))
