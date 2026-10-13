"""PC bridge: phone TCP sensor stream (via adb forward) -> browser (Server-Sent Events) + live page.

Run:  python live_bridge.py      then open http://localhost:8793/
"""
import json
import os
import socket
import subprocess
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ADB = os.path.join(os.path.dirname(HERE), "platform-tools", "adb.exe")
PKG = "com.quadplane.imurate"
HTTP_PORT = 8793
NAMES = {1: "acc", 4: "gyro", 15: "quat", 6: "baro", 2: "mag"}

lock = threading.Lock()
ring = deque(maxlen=4000)                          # (seq, key, row) — each client reads what is newer than its own seq
seq = [0]
hist = {k: deque(maxlen=6000) for k in NAMES.values()}   # (ts_ns, rx_ns) for stats
latest = {}
state = {"connected": False, "lines": 0, "err": ""}


def adb(*a):
    return subprocess.run([ADB, *a], capture_output=True, text=True, timeout=20)


def reader():
    while True:
        try:
            adb("forward", "tcp:8766", "tcp:8766")
            adb("shell", "am", "start", "-n", f"{PKG}/.MainActivity", "--ez", "stream", "true")
            time.sleep(1.5)
            s = socket.create_connection(("127.0.0.1", 8766), timeout=5)
            s.settimeout(5)
            state.update(connected=True, err="")
            buf = b""
            while True:
                chunk = s.recv(65536)
                if not chunk:
                    raise ConnectionError("stream closed")
                buf += chunk
                *lines, buf = buf.split(b"\n")
                with lock:
                    for ln in lines:
                        p = ln.decode("ascii", "ignore").split(",")
                        if len(p) < 4:
                            continue
                        k = NAMES.get(int(p[0]))
                        if not k:
                            continue
                        ts, rx = int(p[1]), int(p[2])
                        vals = [float(x) for x in p[3:]]
                        seq[0] += 1
                        ring.append((seq[0], k, [ts, *vals[:4]]))
                        hist[k].append((ts, rx))
                        latest[k] = vals
                        state["lines"] += 1
        except Exception as e:  # noqa: BLE001
            state.update(connected=False, err=str(e))
            time.sleep(2)


def stats(k):
    h = list(hist[k])
    if len(h) < 10:
        return None
    t_end = h[-1][0]
    h = [x for x in h if t_end - x[0] < 2_000_000_000]
    if len(h) < 3:
        return None
    dts = sorted((b[0] - a[0]) / 1e6 for a, b in zip(h, h[1:]))
    lat = sorted((x[1] - x[0]) / 1e6 for x in h)
    span = (h[-1][0] - h[0][0]) / 1e9
    pick = lambda a, p: a[min(len(a) - 1, int(p * (len(a) - 1)))]
    return {"hz": round((len(h) - 1) / span, 1), "dt50": round(pick(dts, .5), 3), "dtmax": round(dts[-1], 3),
            "lat50": round(pick(lat, .5), 2), "lat99": round(pick(lat, .99), 2), "latmax": round(lat[-1], 2)}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path.startswith("/stream"):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            last_stats = 0
            with lock:
                mine = seq[0]
            try:
                while True:
                    out = {k: [] for k in NAMES.values()}
                    with lock:
                        for sq, k, row in ring:
                            if sq > mine:
                                out[k].append(row)
                        mine = seq[0]
                    msg = {"s": out, "st": state}
                    if time.time() - last_stats > 0.5:
                        msg["stats"] = {k: stats(k) for k in NAMES.values()}
                        last_stats = time.time()
                    self.wfile.write(b"data: " + json.dumps(msg).encode() + b"\n\n")
                    self.wfile.flush()
                    time.sleep(1 / 30)
            except Exception:  # noqa: BLE001
                return
        js = self.path.startswith("/three.min.js")
        path = os.path.join(HERE, "three.min.js" if js else "live.html")
        body = open(path, "rb").read()
        self.send_response(200)
        self.send_header("Content-Type", "application/javascript" if js else "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    threading.Thread(target=reader, daemon=True).start()
    print(f"open http://localhost:{HTTP_PORT}/", flush=True)
    ThreadingHTTPServer(("127.0.0.1", HTTP_PORT), H).serve_forever()
