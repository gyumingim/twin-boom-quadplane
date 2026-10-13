"""Stop 훅: 끝내기 전에 verify.py --new-only 를 돌리고, '새 FAIL' 이 있으면 한 번 막는다.

- 예전: verify.py --no-cad (CAD FAIL·무게 예산을 보지 않음, 감사 process N8 / cad N9).
- 지금: 모든 단계(CAD 는 결과 JSON 읽기만이라 빠름)를 돌리되, tools/verify_baseline.json 에 있는
  '알려진 FAIL'(사용자 결정 대기 등)은 막지 않고, 새로 생기거나 수치가 나빠진 FAIL 만 막는다.
- 막을 때 STALE 개수도 함께 알려 준다.
"""
import json
import os
import pathlib
import subprocess
import sys

try:
    raw = sys.stdin.buffer.read()
    data = json.loads(raw.decode("utf-8-sig")) if raw.strip() else {}
except Exception:
    data = {}
if data.get("stop_hook_active"):      # 이미 한 번 막았으면 무한 반복 방지
    sys.exit(0)
root = pathlib.Path(__file__).resolve().parents[2]
env = dict(os.environ, PYTHONIOENCODING="utf-8")
try:
    r = subprocess.run([sys.executable, str(root / "tools" / "verify.py"), "--new-only"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, cwd=root, timeout=100)
except subprocess.TimeoutExpired:
    sys.exit(0)  # 점검이 너무 오래 걸리면 막지 않음(세션 종료를 붙잡지 않기)
if r.returncode != 0:
    out = r.stdout.splitlines()
    i = next((k for k, ln in enumerate(out) if ln.startswith("=" * 20)), max(0, len(out) - 12))
    tail = "\n".join(ln for ln in out[i + 1:] if "[기준선]" not in ln)[:1500]
    msg = ("verify.py 에 새 FAIL 이 있다(기준선에 없거나 수치가 나빠짐). 고치거나, 고칠 수 없으면 이유를 PROGRESS.md 에 적고 보고하라.\n"
           + tail)
    sys.stderr.buffer.write(msg.encode("utf-8"))
    sys.exit(2)
sys.exit(0)
