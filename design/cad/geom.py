"""geom.py — 설계 수치(computeDesign + partsDerive + payloadFor)를 파이썬 객체로.

    from geom import load
    g = load()                      # rev3.3b 기본값 b=2050, mVtol=8.9, mPlane=7.3 (닫힘 무게, 날개 3 % · CAD 보정 출력물 + 피토) → geom_2050.json 캐시
    g = load(b=2200)                # 입력이 바뀌면 node 로 dump_cad.js 실행 → geom_2200_<해시>.json
    g.wing.cr, g.wing.xTube, g.K.node.xB0, g.payload.gimbal.x ...
    g.wing_section(300)             # [(x,y,z),...] JS sec(y) 와 같은 전역 좌표 (SD7062)
    g.fus_at(400)                   # {'w','zt','zb','rc'}  (반폭, 윗면, 아랫면, 모서리 R)

좌표: x 코 끝 0 → 뒤 +,  y 오른쪽 +,  z 위 +,  mm.
JSON 캐시 규칙: 소스(airframe_design.html, parts.js, payload.js, dump_cad.js)가 JSON 보다
새것이거나 입력이 다르면 다시 덤프한다. node 가 없으면 기존 JSON 을 그대로 쓴다.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import shutil
import subprocess
from bisect import bisect_left
from pathlib import Path

CAD_DIR = Path(__file__).resolve().parent
DESIGN_DIR = CAD_DIR.parent
FOIL_DIR = CAD_DIR / "foils"
DUMP_JS = CAD_DIR / "dump_cad.js"
SOURCES = [DESIGN_DIR / "airframe_design.html", DESIGN_DIR / "modules" / "parts.js",
           DESIGN_DIR / "analysis" / "payload.js", DUMP_JS]
# rev3 (REQUIREMENTS rev3, 2026-10-05): b 2050 · c 235 · MN501-S 18″ · AT3520 + 12×10E · G-Tech 6S 22000 (2460 g).
# rev3.1 (2026-10-05): mVtol 8.55 / mPlane 6.95 = computeDesign 무게 닫힘(여유 10 %) — 날개 꽉 찬 외형 + 벽 1 + 자이로이드 5 % (슬라이서 보정 1276 g)
#   + 날개 밖 예산 880 g = 출력물 2157 g 에서 (사용자 결정 2026-10-05, T/W 1.7/1.6 완화). rev3 은 8.1 / 6.5 (출력물 1.8 kg 관문 기준). 스파·붐 튜브 치수는 8.1 과 같음.
# (rev3 문구) mVtol 8.1 / mPlane 6.5 = computeDesign 무게 닫힘(여유 10 %)을 출력물 관문 1.8 kg 에서 푼 값 (구조·T/W 보수 기준).
# 출력물 목표 1.5 kg 이면 닫힘 7.75 kg — 무게 예산은 cadlib.MASS_BUDGET_G. computeDesign 기본값과 같아야 한다(verify 가 비교).
# rev3.3 (2026-10-08, 통합 담당): mVtol 9.1 / mPlane 7.5 = computeDesign 무게 닫힘(여유 10 %) — 출력물을 CAD 실측으로 보정한 모델
#   (airframe_design.html CADCAL: 2493 g + 피토 41 g = 2534 g, 피토 구입품 71 g) 에서. printG 0 = 보정 모델 그대로, pitot 1 = 날개 피토 2개 기본 설치.
#   8.55 → 9.1 에서 바뀌는 형상: 배터리 칸 x 1 mm 뿐 (스파·붐 튜브 같음). 하중(착륙장치·노드)은 g.I.mVtol 을 읽는 곳에서 커짐.
# rev3.3b (2026-10-08, 통합 담당, DECISIONS "날개 자이로이드 5 → 3 %"): mVtol 8.9 / mPlane 7.3 = 닫힘 (추정 8.09 × 1.10) — 출력물 2385 g
#   (computeDesign wingInfill 3, CADCAL 을 rev3.3 통합 빌드 2600.8 g 로 다시 맞춤, 날개 3 % 는 manifest 분해로 다시 계산한 1153.9 g). 형상 변화는 배터리 칸 x 뿐.
# rev3.5 (2026-10-09, 통합 담당, FEA 반영 — 엘보 보스 R16 · 다리 Ø18 · 핀 스파 Ø10 · 바깥 스파 겹침 길이 639 · CADCAL small 331.1 / nodes 185.8):
#   추정 8.199 × 1.10 → 닫힘 mVtol 9.0 / mPlane 7.45 (T/W 1.76 / 배터리 끝 1.601). 출력물 계산기 2523 g > 관문 2500 (보고).
# rev3.5b (2026-10-09, 통합 담당, DECISIONS 2026-10-09 위임 결정 — 배터리 끝 T/W ≥ 1.55, 출력물 관문 2.55 kg):
#   추정 8.20 × 1.10 → 닫힘 mVtol 9.05 / mPlane 7.45 (T/W 1.75 / 배터리 끝 1.59 ≥ 1.55).
# rev3.6 (2026-10-09, 통합 담당, DECISIONS 2026-10-09 위임 결정 '다리 덮개 + 엘보·발 다듬기' — SITL S7): 덮개 4 + 다듬기 CAD +113.2 g (CADCAL.legFairG)
#   → 추정 8.32 × 1.10 → 닫힘 mVtol 9.2 / mPlane 7.55 (T/W 1.73 / 배터리 끝 1.57 ≥ 1.55). 형상 변화 없음 (다리 길이 · 땅 z · 배터리 x 그대로).
# rev3.8 (2026-10-11, 통합 담당, CR-E1 폰 + STM32 · CR-T1 · CR-B1 · CR-H2): 폰 묶음 +195 g · 승강타 서보 +1 · 접착제 +8 · 걸쇠 +13, 접착 이음 −95 g · 나사 −23 g (추정)
#   → 추정 8.40 × 1.10 = 9.24 → 닫힘 mVtol 9.25 / mPlane 7.7 (T/W 1.72 / 배터리 끝 1.56 ≥ 1.55). 배터리 x 268 → 271 (CG 목표 494 → 486, 꼬리 AR 4.5 로 중립점 앞)
DEFAULT_INPUTS = {"b": 2050, "mPlane": 7.7, "mVtol": 9.25, "Vs": 10.1, "taper": 1.0, "chord": 235, "liftProp": 18,
                  "pushMotor": "at3520", "pushProp": 12, "battery": "gtech22000", "printG": 0, "pitot": 1}
# build_all.py 가 다른 날개폭을 돌릴 때: 환경변수 CAD_INPUTS='{"b":1500,"mPlane":1.7,"mVtol":2.4}'
# → 모든 파트 모듈의 geom.load() 기본 입력이 이 값이 됨 (명시한 인자가 우선)
ENV_INPUTS = json.loads(os.environ["CAD_INPUTS"]) if os.environ.get("CAD_INPUTS") else {}


class NS(dict):
    """dict + 속성 접근 (재귀). g.wing.cr == g['wing']['cr']"""

    def __getattr__(self, k):
        try:
            return self[k]
        except KeyError as e:
            raise AttributeError(k) from e

    def __setattr__(self, k, v):
        self[k] = v

    @staticmethod
    def wrap(o):
        if isinstance(o, dict):
            return NS({k: NS.wrap(v) for k, v in o.items()})
        if isinstance(o, list):
            return [NS.wrap(v) for v in o]
        return o


def _json_path(inputs: dict) -> Path:
    b = inputs.get("b", 2050)
    bs = f"{b:g}"
    extra = {k: v for k, v in inputs.items() if k != "b"}
    if extra == {k: v for k, v in DEFAULT_INPUTS.items() if k != "b"}:
        return CAD_DIR / f"geom_{bs}.json"
    h = hashlib.md5(json.dumps(inputs, sort_keys=True).encode()).hexdigest()[:8]
    return CAD_DIR / f"geom_{bs}_{h}.json"


def _stale(p: Path, inputs: dict) -> bool:
    if not p.exists():
        return True
    t = p.stat().st_mtime
    if any(s.exists() and s.stat().st_mtime > t for s in SOURCES):
        return True
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        I = d.get("inputs", {})
        return any(I.get(k) != v for k, v in inputs.items() if k not in ("mVtol", "mPlane") or v != "auto")
    except Exception:
        return True


def dump(inputs: dict, out: Path | None = None) -> Path:
    """node dump_cad.js 실행 → JSON 경로"""
    out = out or _json_path(inputs)
    node = shutil.which("node")
    if not node:
        raise RuntimeError("node 를 찾을 수 없음 (PATH)")
    r = subprocess.run([node, str(DUMP_JS), json.dumps(inputs), str(out)], cwd=str(CAD_DIR),
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError("dump_cad.js 실패:\n" + r.stderr)
    return out


def load(refresh: bool = False, **inputs) -> "Geom":
    """설계 입력 → Geom. 예: load(), load(b=2000), load(b=1600, mVtol='auto')"""
    I = dict(DEFAULT_INPUTS)
    I.update(ENV_INPUTS)
    I.update(inputs)
    if I.get("mVtol") == "auto":
        I.pop("mPlane", None)
    p = _json_path(I)
    if refresh or _stale(p, I):
        try:
            dump(I, p)
        except RuntimeError:
            if not p.exists():
                raise
    with open(p, encoding="utf-8") as f:
        return Geom(json.load(f), p)


# ---------------------------------------------------------------- airfoils
def read_dat(path) -> list[tuple[float, float]]:
    """Selig .dat (TE→윗면→LE→아랫면→TE) → [(x/c, z/c)]"""
    pts = []
    for line in Path(path).read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.split()
        if len(s) >= 2:
            try:
                pts.append((float(s[0]), float(s[1])))
            except ValueError:
                pass
    return pts


def foil(name: str) -> list[tuple[float, float]]:
    """'sd7062' | 'naca0009' | 'naca0010' ... (foils/<name>.dat)"""
    p = FOIL_DIR / f"{name.lower().replace(' ', '')}.dat"
    if not p.exists() and name.lower().startswith("naca00"):
        write_naca4sym(int(name[-2:]) / 100, p)
    return read_dat(p)


def naca4sym_pts(t: float, n: int = 60) -> list[tuple[float, float]]:
    """NACA 00tt Selig 순서 (코사인 간격, 닫힌 TE 계수 -0.1036)"""
    yt = lambda x: 5 * t * (0.2969 * math.sqrt(x) - 0.1260 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1036 * x ** 4)
    xs = [(1 - math.cos(math.pi * i / n)) / 2 for i in range(n + 1)]
    up = [(x, yt(x)) for x in reversed(xs)]
    lo = [(x, -yt(x)) for x in xs[1:]]
    return up + lo


def write_naca4sym(t: float, path) -> Path:
    path = Path(path)
    name = f"NACA 00{round(t * 100):02d}"
    with open(path, "w", encoding="utf-8") as f:
        f.write(name + "\n")
        for x, z in naca4sym_pts(t):
            f.write(f"  {x:.5f}  {(0.0 if abs(z) < 5e-6 else z):.5f}\n")
    return path


def _interp(xs, ys, x):
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    i = bisect_left(xs, x)
    t = (x - xs[i - 1]) / ((xs[i] - xs[i - 1]) or 1e-9)
    return ys[i - 1] + t * (ys[i] - ys[i - 1])


def _split_af(pts):
    """Selig → (윗면 x증가, 아랫면 x증가)"""
    i0 = min(range(len(pts)), key=lambda i: pts[i][0])
    return list(reversed(pts[: i0 + 1])), pts[i0:]


# ---------------------------------------------------------------- Geom
class Geom:
    """설계 JSON 래퍼.  g.G (computeDesign 전부), g.K (partsDerive), g.payload, 단축: g.wing g.fus g.tail g.boom g.spar ..."""

    def __init__(self, d: dict, path: Path | None = None):
        self.raw = d
        self.path = path
        self.inputs = NS.wrap(d["inputs"])
        self.G = NS.wrap(d["G"])
        self.K = NS.wrap(d["K"])
        self.payload = NS.wrap(d["payload"])
        self.samples = d["samples"]
        for k in ("wing", "fus", "tail", "boom", "lift", "push", "spar", "struct", "aero", "parts", "print", "PR", "clr"):
            setattr(self, k, self.G[k])
        self.segMax = self.G.segMax
        self.b = self.wing.b
        self._sd = foil("sd7062")
        up, lo = _split_af(self._sd)
        self._up = ([p[0] for p in up], [p[1] for p in up])
        self._lo = ([p[0] for p in lo], [p[1] for p in lo])
        rows = self.samples["fus"]["rows"]
        self._fx = [r[0] for r in rows]
        self._fcol = {c: [r[i] for r in rows] for i, c in enumerate(self.samples["fus"]["cols"])}

    # ---- 주익 (JS 와 같은 공식) ----
    def chord(self, y: float) -> float:
        W = self.wing
        a = abs(y)
        return W.cr if a <= W.yb else W.cr - (W.cr - W.ct) / W.so * (a - W.yb)

    def inc(self, y: float) -> float:
        W = self.wing
        a = abs(y)
        return W.inc0 if a <= W.yb else W.inc0 + (W.incTip - W.inc0) * (a - W.yb) / W.so

    def z_tube(self, y: float) -> float:
        W = self.wing
        return W.zTube0 + max(0.0, abs(y) - W.yb) * math.tan(math.radians(W.dih))

    def sd_camber(self, xc: float) -> float:
        return (_interp(*self._up, xc) + _interp(*self._lo, xc)) / 2

    def wing_section_xz(self, y: float) -> list[tuple[float, float]]:
        """JS sec(y).pts 와 같은 (x, z) 목록 — 스파 튜브 중심(캠버선 위)을 축으로 비틀림"""
        W = self.wing
        c = self.chord(y)
        fs = (W.xTube - W.xLE) / c
        a = math.radians(self.inc(y))
        ca, sa = math.cos(a), math.sin(a)
        cam = self.sd_camber(fs) * c
        zt = self.z_tube(y)
        out = []
        for px, pz in self._sd:
            X, Z = px * c - fs * c, pz * c - cam
            out.append((W.xTube + X * ca + Z * sa, zt + (-X * sa + Z * ca)))
        return out

    def wing_section(self, y: float) -> list[tuple[float, float, float]]:
        """전역 3D 점 (x, y, z). y<0 이면 왼쪽 날개."""
        return [(x, y, z) for x, z in self.wing_section_xz(y)]

    def wing_surf(self, y: float):
        """(up(x), lo(x)) 함수: 그 단면에서 x 의 윗면/아랫면 z"""
        pts = self.wing_section_xz(y)
        up, lo = _split_af(pts)
        ux, uz = [p[0] for p in up], [p[1] for p in up]
        lx, lz = [p[0] for p in lo], [p[1] for p in lo]
        return (lambda x: _interp(ux, uz, x)), (lambda x: _interp(lx, lz, x))

    # ---- 동체 ----
    def fus_at(self, x: float) -> NS:
        """반폭 w, 윗면 zt, 아랫면 zb, 모서리 R rc (JS wAt/ztAt/zbAt 샘플 보간)"""
        return NS({k: _interp(self._fx, self._fcol[k], x) for k in ("w", "zt", "zb", "rc")})

    @property
    def fus_rows(self):
        return self.samples["fus"]["rows"]

    # ---- 꼬리 ----
    def fin_le(self, z: float) -> float:
        f = self.samples["fin"]
        return f["xLEr"] + (self.tail.xs - f["xLEr"]) * (z - f["zr"]) / (f["zTop"] - f["zr"])

    def fin_chord(self, z: float) -> float:
        return self.tail.xFinTE - self.fin_le(z)

    # rev3.8 GV293식 (CR-T1): 기운 핀 (cant), LE 후퇴 swLE, TE 후퇴 swTE — 경로 높이 z 의 1차식 (computeDesign tail.X0 · zr · cfr).
    # 옛 fin_le/fin_chord (samples.fin, TE 수직 가정) 는 호환용으로 남김 (4단계에서 정리). 같은 식: iface_tail.fin_le_x / fin_te_x / fin_y
    def fin_le_at(self, z: float) -> float:
        T = self.tail
        if "X0" not in T:
            return self.fin_le(z)
        return float(T.X0) + math.tan(math.radians(float(T.swLE))) * (z - float(T.zr))

    def fin_te_at(self, z: float) -> float:
        T = self.tail
        if "X0" not in T:
            return float(T.xFinTE)
        return float(T.X0) + float(T.cfr) + math.tan(math.radians(float(T.swTE))) * (z - float(T.zr))

    def fin_x_at(self, z: float, frac: float = 0.30) -> float:
        """핀 시위 frac 선 x at z (기본 0.30 = 핀 스파 축, 계획서 A-2 'K.fin.xSp 는 기운 선')"""
        a = self.fin_le_at(z)
        return a + frac * (self.fin_te_at(z) - a)

    def fin_y_at(self, z: float) -> float:
        """오른쪽 핀 중심선 y at z (붐 중심 (yb, z_B) 에서 안쪽으로 cant 기욺)"""
        return float(self.wing.yb) - (z - float(self.boom.z)) * math.tan(math.radians(float(self.tail.get("cant", 0.0))))

    # ---- 분할 ----
    def cuts(self, key: str) -> list[float]:
        """print.cuts: 'C'(중앙날개 y) 'O'(외측 y) 'A'(보조익 y) 'F'(동체 x) 'S'(수평꼬리 y) 'Fin'"""
        return list(self.print.cuts[key].cuts)

    def summary(self) -> dict:
        W, F, T, B, S = self.wing, self.fus, self.tail, self.boom, self.spar
        return {
            "b": W.b, "S_dm2": W.Sdm2, "AR": round(W.AR, 2), "cr": W.cr, "ct": W.ct, "yb": W.yb,
            "xLE": W.xLE, "xTube": W.xTube, "xRear": W.xRear, "zTube0": round(W.zTube0, 2), "dih": W.dih,
            "inc0/incTip": (W.inc0, W.incTip), "spar_centre": (S.centre.D, S.centre.d), "spar_outer": (S.outer.D, S.outer.d),
            "rearRod": S.rearRod, "yEnd": S.yEnd, "LenC": S.LenC, "LenO": S.LenO,
            "fus_LxWxH": (F.L, F.W, F.H), "noseExt": F.ext, "boom": (B.OD, B.ID, B.y, B.z, B.x0, B.x1),
            "tail": (T.type, T.xs, T.ch, T.bs, T.afS, T.afF, T.hf, T.zStabCL), "xCG": self.aero.xCG,
            "lift_xf/xr": (self.lift.xf, self.lift.xr), "push_x": self.push.x, "segMax": self.segMax,
        }


if __name__ == "__main__":
    import sys
    kw = {}
    for a in sys.argv[1:]:
        k, v = a.split("=")
        try:
            kw[k] = v if v == "auto" else float(v)
        except ValueError:
            kw[k] = v
    g = load(**kw)
    print(g.path)
    for k, v in g.summary().items():
        print(f"  {k:14s} {v}")
    # JS 단면과 비교
    js = next(s for s in g.samples["wingSecs"] if abs(s["y"] - g.wing.b / 2) < 1e-6)
    py = g.wing_section_xz(js["y"])
    err = max(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(js["pts"], py))
    print(f"  tip section max |py - js| = {err:.4f} mm  (dat vs html 좌표 차이 포함)")
