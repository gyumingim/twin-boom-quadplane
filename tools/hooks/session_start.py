"""SessionStart 훅: 세션 시작·재개·압축 후 진행 상태를 Claude 맥락에 넣는다."""
import pathlib, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")
root = pathlib.Path(__file__).resolve().parents[2]
progress = root / "PROGRESS.md"
print("== PROGRESS.md ==")
print(progress.read_text(encoding="utf-8")[:6000] if progress.exists() else "(없음)")
log = subprocess.run(["git", "-C", str(root), "log", "--oneline", "-5"],
                     capture_output=True, text=True, encoding="utf-8", errors="replace")
print("== 최근 커밋 ==\n" + log.stdout)
