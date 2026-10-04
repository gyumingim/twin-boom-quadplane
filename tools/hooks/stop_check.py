"""Stop 훅: 끝내기 전에 verify.py --no-cad 를 돌리고, FAIL 이면 한 번 막는다."""
import json, os, pathlib, subprocess, sys
sys.stderr.reconfigure(encoding="utf-8")
try:
    data = json.load(sys.stdin)
except Exception:
    data = {}
if data.get("stop_hook_active"):      # 이미 한 번 막았으면 무한 반복 방지
    sys.exit(0)
root = pathlib.Path(__file__).resolve().parents[2]
env = dict(os.environ, PYTHONIOENCODING="utf-8")
r = subprocess.run([sys.executable, str(root / "tools" / "verify.py"), "--no-cad"],
                   capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, cwd=root)
if r.returncode != 0:
    tail = "\n".join(r.stdout.splitlines()[-8:])
    print("verify.py 가 FAIL 이다. 고치거나, 고칠 수 없으면 이유를 PROGRESS.md 에 적고 보고하라.\n" + tail, file=sys.stderr)
    sys.exit(2)
sys.exit(0)
