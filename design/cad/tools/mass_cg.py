"""mass_cg.py — 기체 전체 무게 · 무게중심(CG) 계산 도구

읽는 것
  out/manifest.json   parts.*  : 출력물 (부피·겉넓이·재료·제작방식·est_mass_g, STEP = 기체 좌표)
                      refs.*   : 카본 튜브/봉 (STEP 부피 × ρ_carbon), 구입품 (meta.kind == "bought", meta.mass_g)
                      hardware_detail[] : 인서트 · 나사(screw_len) · 자석 → 개수 × 단위 무게, 위치 = 기록 pos
  geom (computeDesign): parts.items 의 출력물이 아닌 항목 (모터·ESC·서보·FC·배선·배터리 …),
                        aero.xCG / cgFwd / cgAft / cgHov (목표 CG), K.bat (배터리 베이)

파트별 무게 규칙 (위에서부터 먼저 맞는 것)
  meta.mass_g                  직접 지정 (g, 1개당)
  meta.rho_eff                 유효 밀도 g/cm³ — 예: LW-PLA 발포 0.6–0.8.  solid/shell: 부피 × rho_eff × fill
                               vase: 겉넓이 × wall × rho_eff  (+ meta.rib_mass_g)
  그 밖                         manifest est_mass_g (cadlib.export_part: solid 부피×ρ×fill, shell 부피×ρ, vase 넓이×벽×ρ)
  meta.qty / meta.instances    개수. instances = [[x,y,z], ...] 이면 그 위치들을 CG 로 씀
  meta.exclude_mass = true     계산에서 뺌

파트 무게중심: STEP 의 부피 중심 (vase 는 겉면 중심). out/cache/mass_cg_centroids.json 에 캐시
  (파일 크기·수정시각이 같으면 다시 안 읽음). STEP 이 없으면 bbox 중심.

출력
  표 (stdout), out/mass_cg.json, out/img/tool-mass_cg.png
  out/mass_cg_baseline.json 이 없으면 이번 결과를 기준(baseline)으로 저장 → 다음부터 무게 변화 표시
  (--set-baseline 로 기준 갱신)

rev3.8 (계획서 C-5 · D-2, CR-B1 · CR-H2 · CR-E1)
  - 접착제 (동체 이음): computeDesign 예산 줄 '접착제' 는 빼고 geom print.mBond (원천 하나, M8) 로 한 줄. x = 이음 3곳의
    접착 면적 가중 평균 (x 207 띠는 양쪽 2면, x 414 · 651 슬리브는 1면, 둘레 = 타원 근사 — 추정)
  - 걸쇠 2 (예산 '해치 토글 걸쇠'): 위치 = fus_common.latch_sites (좌우 겉면, 본체·걸이판 구멍줄 가운데 z). CAD 참조에 걸쇠가 있으면 예산 줄은 뺌
  - 폰 · STM32 + 수신기 · 푸셔 ESC: 위치 = computeDesign fus.comp 상자 가운데 (y 포함; 예산 줄은 y 0 이었음)
  - 해치 자석 설계값 줄 (K.hatch.mag) 은 지움 — rev3 부터 자석 금지 (REQUIREMENTS), CAD 에 자석 기록이 있으면 경고
  - 인서트만 있고 나사가 없는 기록 (n_insert_without_screw) 은 0 이어야 함 → 아니면 경고

사용
  python tools/mass_cg.py [--out-dir out] [--no-png] [--fast] [--set-baseline] [--quiet]
  python tools/mass_cg.py --no-png --out <다른 곳>/mass_cg.json --cache <다른 곳>/c.json --baseline <다른 곳>/b.json   # out/ 에 안 씀 (시험용)
"""
from __future__ import annotations

import argparse
import ast
import datetime
import json
import math
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.dirname(HERE)
sys.path.insert(0, CAD)

RHO_PLA = 1.24
RHO_CF = 1.55                 # 카본 튜브/봉 (롤랩·인발) g/cm³
M_INSERT = 0.45               # M3×5.7 황동 열압입 인서트 g
M_MAGNET = 0.64               # 네오디뮴 Ø6×3 g
M_PUSH_XMOUNT = 10.0          # 구입 알루미늄 X 마운트 (푸셔) g — refs 에 없을 때만


def m_screw(L):               # M3 소켓헤드 강 볼트 ≈ 0.35 + 0.045·L g (build_all 과 같음)
    return 0.35 + 0.045 * float(L)


CAT = {"printed": "출력물", "carbon": "카본 (구입)", "bought": "구입품·전장", "hw": "나사·인서트·자석", "battery": "배터리"}
LABEL_RE = re.compile(r"M3\s*[x×X\*]\s*(\d+(?:\.\d+)?)")


# ------------------------------------------------------------------ 입력
def out_dir_default():
    return os.environ.get("CAD_OUT") or os.path.join(CAD, "out")


def ref_duplicates():
    """build_all.REF_DUPLICATES 를 실행 없이 읽음 (조립 확인용 중복 참조)"""
    try:
        src = open(os.path.join(CAD, "build_all.py"), encoding="utf-8").read()
        for node in ast.parse(src).body:
            if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "REF_DUPLICATES" for t in node.targets):
                return set(ast.literal_eval(node.value).keys())
    except Exception:  # noqa: BLE001
        pass
    return set()


def load_geom():
    try:
        import geom
        g = geom.load()
        return g, str(getattr(g, "path", None) or "geom.load()")
    except Exception as ex:  # noqa: BLE001
        p = os.path.join(CAD, "geom_2050.json")
        print(f"[경고] geom.load() 실패 ({ex}) → {p} 직접 읽음", file=sys.stderr)
        import geom
        return geom.Geom(json.load(open(p, encoding="utf-8")), p), p


def G_(g, *path, default=None):
    """g.G.x.y 또는 g.x.y — Geom 래퍼/원본 dict 둘 다"""
    for root in (g, getattr(g, "d", None), (g.get("G") if isinstance(g, dict) else None)):
        cur = root
        ok = True
        for k in path:
            try:
                cur = cur[k] if isinstance(cur, dict) else getattr(cur, k)
            except (KeyError, AttributeError, TypeError):
                ok = False
                break
        if ok and cur is not None:
            return cur
    return default


# ------------------------------------------------------------------ STEP 중심 (캐시)
class Centroids:
    def __init__(self, out_dir, fast=False, cache_path=None):
        self.path = cache_path or os.path.join(out_dir, "cache", "mass_cg_centroids.json")
        self.read_path = self.path if os.path.exists(self.path) else os.path.join(out_dir, "cache", "mass_cg_centroids.json")
        self.out = out_dir
        self.fast = fast
        try:
            self.c = json.load(open(self.read_path, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            self.c = {}
        self.dirty = False
        self._imp = None

    def get(self, rel):
        p = os.path.join(self.out, rel)
        if not os.path.exists(p):
            return None
        st = os.stat(p)
        key = rel.replace("\\", "/")
        e = self.c.get(key)
        if e and e["size"] == st.st_size and abs(e["mtime"] - st.st_mtime) < 1e-3 and e.get("vol_method") == "mesh_abs":
            return e
        if self.fast:
            return None
        try:
            if self._imp is None:
                from build123d import import_step
                from OCP.BRepGProp import BRepGProp
                from OCP.GProp import GProp_GProps
                self._imp = (import_step, BRepGProp, GProp_GProps)
            import_step, BRepGProp, GProp_GProps = self._imp
            s = import_step(p)
            # 부피 · 부피 중심 = cadlib.mesh_props (절대 처짐 메시 외삽) — BRepGProp 적분은 NURBS 에서 틀림 (리뷰 rev3_2 D2)
            import cadlib as _cl
            vol, cv = _cl.mesh_props(s)
            gs = GProp_GProps(); BRepGProp.SurfaceProperties_s(s.wrapped, gs)
            cs = gs.CentreOfMass()
            e = {"size": st.st_size, "mtime": st.st_mtime, "vol": vol, "area": gs.Mass(), "vol_method": "mesh_abs",
                 "cv": list(cv), "cs": [cs.X(), cs.Y(), cs.Z()]}
        except Exception as ex:  # noqa: BLE001
            print(f"[경고] STEP 읽기 실패 {rel}: {ex}", file=sys.stderr)
            return None
        self.c[key] = e
        self.dirty = True
        return e

    def save(self):
        if self.dirty:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            json.dump(self.c, open(self.path, "w", encoding="utf-8"), indent=0)


def bbox_center(e):
    b = e.get("bbox_datum") or {}
    if "min" in b:
        return [(a + c) / 2 for a, c in zip(b["min"], b["max"])]
    return None


# ------------------------------------------------------------------ 분류
def group_of(name):
    n = name.lower()
    if n.startswith(("wing_", "ail_", "servo_cover", "horn_ail", "centre_body")):
        return "주익"
    if n.startswith("fus_") or "centre_body" in n or "center_body" in n:
        return "동체"
    if n.startswith("node_"):
        return "노드블록"
    if n.startswith("tail_"):
        return "꼬리"
    if n.startswith("gear_"):
        return "랜딩기어"
    return "기타 출력물"


def part_mass(e):
    """(1개 무게 g, 근거 문자열)"""
    m = e.get("meta") or {}
    if m.get("mass_g") is not None:
        return float(m["mass_g"]), "meta.mass_g"
    if m.get("rho_eff") is not None:
        r = float(m["rho_eff"])
        if e.get("construction") == "vase":
            w = float(e.get("wall") or m.get("wall") or 0.45)
            return e["area_mm2"] * w * r / 1000 + float(m.get("rib_mass_g", 0)), f"vase rho_eff {r}"
        f = float(e.get("fill") or 1.0)
        return e["volume_mm3"] * r * f / 1000, f"rho_eff {r}×fill {f}"
    # rev3.3 꼬리 리뷰 D4: 단일벽 조종면 modifier 몫 (meta.modifier_extra_g) 도 더함 — cadlib.entry_mass_g 와 같은 장부
    return (float(e["est_mass_g"]) + float(m.get("modifier_extra_g") or 0)
            + float(m.get("rib_mass_g", 0) if e.get("construction") == "vase" else 0)), "manifest est_mass_g (+ modifier_extra_g)"


def part_mass_as_pla(e):
    """같은 형상·제작방식을 일반 PLA(1.24)로 출력했을 때 (LW → PLA 단순 교체 비교용)"""
    m, _ = part_mass(e)
    r = float((e.get("meta") or {}).get("rho_eff") or e.get("rho") or RHO_PLA)
    return m * RHO_PLA / r if r > 0 else m


def instance_positions(name, e, c, g):
    """[(x,y,z), ...] 개수만큼. local_coords 파트는 설계값 힌트로 배치"""
    m = e.get("meta") or {}
    q = int(m.get("qty", 1) or 1)
    if m.get("instances"):
        return [list(map(float, p)) for p in m["instances"]], "meta.instances"
    if name == "horn_ail" or (m.get("local_coords") and "ail" in name):
        xle, cr = float(G_(g, "wing", "xLE", default=480)), float(G_(g, "wing", "cr", default=235))
        h = float(G_(g, "wing", "ail", "hinge", default=0.75)); ym = float(G_(g, "wing", "ail", "ym", default=598.5))
        z = float(G_(g, "wing", "zTube0", default=78)) - 10
        pts = [[xle + h * cr, s * ym, z] for s in (1, -1)]
        return (pts * ((q + 1) // 2))[:q], "설계 힌트 (보조익 혼 위치)"
    if m.get("local_coords"):
        return [c] * q, "국부 좌표 (위치 불확실)"
    if name == "gear_foot" and q == 4:
        x1, x2 = float(G_(g, "fus", "gear", "x1", default=455)), float(G_(g, "fus", "gear", "x2", default=645))
        dx = c[0] - x1
        return [[x + dx, s * abs(c[1]), c[2]] for x in (x1, x2) for s in (1, -1)], "설계 힌트 (기어 x1/x2 × 좌우)"
    if q == 1:
        return [c], "STEP"
    # 개수 > 1 이고 위치 정보 없음 → 좌우 대칭으로 가정
    return [[c[0], (1 if i % 2 == 0 else -1) * c[1], c[2]] for i in range(q)], "같은 위치 × 개수 (y 대칭 가정)"


# ------------------------------------------------------------------ 하드웨어
def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def hardware_items(man):
    ins, scr, mag = [], [], []
    for n, e in man["parts"].items():
        if n.startswith("_") or (e.get("meta") or {}).get("exclude_mass"):
            continue
        q = int((e.get("meta") or {}).get("qty", 1) or 1)
        for h in e.get("hardware_detail", []) or []:
            k = h.get("kind", "")
            for _ in range(q):
                if k == "insert":
                    ins.append((n, h))
                elif k == "screw":
                    scr.append((n, h))
                elif k == "magnet":
                    mag.append((n, h))
    # 나사: 같은 축·같은 입구점 기록은 하나로 (여러 파트를 지나는 경우)
    uniq = []
    for n, h in scr:
        p, d = h["pos"], h.get("dir") or h.get("axis") or [0, 0, -1]
        dup = False
        for u in uniq:
            w = [p[i] - u[1]["pos"][i] for i in range(3)]
            ud = u[1].get("dir") or u[1].get("axis") or [0, 0, -1]
            along = _dot(w, ud)
            off = math.sqrt(max(0.0, _dot(w, w) - along * along))
            if _dot(d, ud) > 0.95 and off < 0.6 and abs(along) < 25:
                dup = True
                break
        if not dup:
            uniq.append((n, h))

    def L_of(h):
        for k in ("screw_len", "screw_length", "nominal_len"):
            if h.get(k):
                return float(h[k]), True
        mm = LABEL_RE.search(str(h.get("label", "")))
        if mm:
            return float(mm.group(1)), True
        return 12.0, False

    # 인서트마다 맞는 나사가 있는지 (없으면 12 mm 로 추가)
    matched = 0
    extra = []
    for n, h in ins:
        p, d = h["pos"], h.get("dir") or [0, 0, -1]
        if h.get("reverse"):     # rev3.5: 홈 쪽에서 눌러 넣은 인서트 (나사가 뒤에서 관통) → 나사 쪽에서 본 입구·방향으로 바꿔 짝 찾기
            dep = float(h.get("depth") or 6.7)
            p, d = [p[i] + d[i] * dep for i in range(3)], [-v for v in d]
        ok = False
        for sn, s in uniq:
            sd = s.get("dir") or s.get("axis") or [0, 0, -1]
            if _dot(sd, d) < 0.9:
                continue
            w = [p[i] - s["pos"][i] for i in range(3)]
            along = _dot(w, sd)
            off = math.sqrt(max(0.0, _dot(w, w) - along * along))
            if off < 1.0 and -1.0 < along < 30.0:
                ok = True
                break
        if ok:
            matched += 1
        else:
            extra.append((n, h))
    items = []
    lens = defaultdict(int)
    nolen = 0
    for n, h in uniq:
        L, known = L_of(h)
        nolen += 0 if known else 1
        lens[int(round(L))] += 1
        items.append({"name": f"M3×{L:g} ({n})", "m": m_screw(L), "p": h["pos"]})
    for n, h in extra:
        lens[12] += 1
        items.append({"name": f"M3×12 추정 (인서트만 기록: {n})", "m": m_screw(12), "p": h["pos"]})
    for n, h in ins:
        items.append({"name": f"인서트 ({n})", "m": M_INSERT, "p": h["pos"]})
    for n, h in mag:
        items.append({"name": f"자석 ({n})", "m": M_MAGNET, "p": h["pos"]})
    info = {"screws_by_len": dict(sorted(lens.items())), "n_screw_records": len(scr), "n_screws": len(uniq) + len(extra),
            "n_inserts": len(ins), "n_insert_without_screw": len(extra), "n_screw_no_len": nolen, "n_magnets": len(mag)}
    return items, info


# ------------------------------------------------------------------ rev3.8 출력물 밖 항목 (접착제 · 걸쇠 · 폰 · STM32 · ESC)
def _ellipse_perim(a, b):
    """라마누잔 근사 둘레"""
    a, b = abs(a), abs(b)
    return math.pi * (3 * (a + b) - math.sqrt((3 * a + b) * (a + 3 * b)))


def _box_c(b):
    return [(float(b["x1"]) + float(b["x2"])) / 2, (float(b["y1"]) + float(b["y2"])) / 2, (float(b["z1"]) + float(b["z2"])) / 2]


def rev38_rows(g, items, refs, warns):
    """→ (rows, consumed_item_names, info). computeDesign 예산 줄을 위치가 더 정확한 rev3.8 줄로 바꿈 (무게는 그대로)"""
    rows, used, info = [], set(), {}

    def by(pre):
        return next((it for it in items if str(it["n"]).startswith(pre)), None)

    comp = G_(g, "fus", "comp", default={}) or {}
    grp = "rev3.8 장비·걸쇠·접착제"
    # 1) 접착제 — 원천 print.mBond (M8)
    mb = G_(g, "print", "mBond", default=None)
    glue_items = [it for it in items if "접착제" in str(it["n"])]
    if mb is not None and float(mb) > 0:
        try:
            import iface_wing_fus as _IF
            cuts = [float(c) for c in _IF.fus_cuts(g)]
        except Exception as ex:  # noqa: BLE001
            cuts = []
            warns.append(f"접착제 위치: 분할선 읽기 실패 ({ex}) → 예산 x 사용")
        wts = []
        for i, c in enumerate(cuts):
            try:
                f = g.fus_at(c)
            except Exception:  # noqa: BLE001
                continue
            P = _ellipse_perim(float(f["w"]), (float(f["zt"]) - float(f["zb"])) / 2)
            wts.append((c, P * (2.0 if i == 0 else 1.0)))   # x 207 = 따로 출력한 띠 (양쪽 2면), 나머지 = 슬리브 1면
        if wts:
            xg = sum(c * w for c, w in wts) / sum(w for _, w in wts)
            src = "geom print.mBond; x = 이음 접착 면적 가중 (추정)"
        else:
            xg = float(glue_items[0]["x"]) if glue_items else 430.0
            src = "geom print.mBond; x = 예산 값"
        rows.append({"name": "접착제 (동체 이음 3곳, CR-B1)", "cat": "bought", "group": grp, "material": "adhesive",
                     "qty": 1, "mass_g": float(mb), "x": xg, "y": 0.0, "z": 0.0, "src": src})
        info["bond"] = {"g": float(mb), "x": round(xg, 1), "joints_x_weight": [[round(c, 1), round(w)] for c, w in wts], "src": src}
        for it in glue_items:
            used.add(it["n"])
            if abs(float(it["g"]) - float(mb)) > 0.05:
                warns.append(f"접착제 예산 줄 {it['g']} g ≠ print.mBond {mb} g (원천은 print.mBond)")
    elif glue_items:
        warns.append("print.mBond 없음 — 접착제 예산 줄은 기존대로 뺌 (skip '접착제')")
    # 2) 걸쇠
    has_latch_ref = any("latch" in k.lower() for k in refs)
    it = by("해치 토글 걸쇠")
    if it is not None:
        used.add(it["n"])
        if has_latch_ref:
            info["latch"] = {"g": 0.0, "src": "CAD 참조에 걸쇠 있음 → 예산 줄 뺌 (참조 meta.mass_g 로 셈)"}
        else:
            try:
                import fus_common as _FC
                sites = _FC.latch_sites(g)
                pts = [[s["x"], s["y_skin"] + s["side"] * float(_FC.LATCH["protrude"]) / 2, (s["z_body_row"] + s["z_keeper_row"]) / 2]
                       for s in sites]
                psrc = "fus_common.latch_sites (겉면 + 돌출/2)"
            except Exception as ex:  # noqa: BLE001
                pts = [[float(it["x"]), 0.0, float(it["z"])]]
                psrc = f"예산 위치 (latch_sites 실패: {ex})"
            X = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
            rows.append({"name": f"해치 토글 걸쇠 ×{len(pts)} (CR-H2, 구입)", "cat": "bought", "group": grp, "material": "bought",
                         "qty": len(pts), "mass_g": float(it["g"]), "x": X[0], "y": X[1], "z": X[2], "pts": pts,
                         "src": "computeDesign 무게; " + psrc})
            info["latch"] = {"g": float(it["g"]), "x": round(X[0], 1), "z": round(X[2], 1), "src": psrc}
    else:
        warns.append("예산에 '해치 토글 걸쇠' 줄 없음 (CR-H2)")
    # 3) 폰 · STM32 (+ 수신기) · 푸셔 ESC — fus.comp 상자 가운데
    for key, pre, sub in (("phone", "폰 ", None), ("mcu", "STM32 보드", "rx"), ("esc", "푸셔 ESC", None)):
        it = by(pre)
        b = comp.get(key) if isinstance(comp, dict) else None
        if it is None:
            warns.append(f"예산에 '{pre.strip()}' 줄 없음 (CR-E1)")
            continue
        if not b:
            continue
        used.add(it["n"])
        m = float(it["g"])
        c = _box_c(b)
        src = f"computeDesign 무게; 위치 = fus.comp.{key} 상자 가운데"
        if sub and comp.get(sub) and b.get("g") is not None and float(b["g"]) < m:
            mm, ms = float(b["g"]), m - float(b["g"])
            cs = _box_c(comp[sub])
            c = [(mm * c[i] + ms * cs[i]) / m for i in range(3)]
            src += f" ({mm:g} g) + fus.comp.{sub} ({ms:g} g)"
        rows.append({"name": str(it["n"]), "cat": "bought", "group": grp, "material": "bought", "qty": 1, "mass_g": m,
                     "x": c[0], "y": c[1], "z": c[2], "src": src})
        info[key] = {"g": m, "xyz": [round(v, 1) for v in c], "budget_xz": [it["x"], it["z"]], "src": src}
    # 4) 통합 담당 장부 (cadlib.rev38_nonprint) 와 같은지
    try:
        import cadlib as _cl
        ref = _cl.rev38_nonprint(g)
        info["cadlib_rev38_nonprint"] = ref
        for k, v in (("bond_g", (info.get("bond") or {}).get("g")), ("latch_g", (info.get("latch") or {}).get("g")),
                     ("phone_g", (info.get("phone") or {}).get("g")), ("mcu_g", (info.get("mcu") or {}).get("g"))):
            if v is not None and abs(float(ref.get(k, 0)) - float(v)) > 0.05 and not (k == "latch_g" and has_latch_ref):
                warns.append(f"rev3.8 {k}: mass_cg {v} g ≠ cadlib.rev38_nonprint {ref.get(k)} g")
    except Exception as ex:  # noqa: BLE001
        warns.append(f"cadlib.rev38_nonprint 읽기 실패: {ex}")
    return rows, used, info


# ------------------------------------------------------------------ 계산
def compute(out_dir, fast=False, drop_stale=False, cache_path=None):
    man = json.load(open(os.path.join(out_dir, "manifest.json"), encoding="utf-8"))
    g, gsrc = load_geom()
    C = Centroids(out_dir, fast, cache_path)
    warns = []
    rows = []          # 표 1줄 = 파트(개수 합) / 항목

    # --- 오래된(지운 파트일 가능성) 매니페스트 항목
    newest = defaultdict(str)
    for n, e in man["parts"].items():
        k = group_of(n)
        newest[k] = max(newest[k], e.get("time", ""))
    stale = set()
    for n, e in man["parts"].items():
        if n.startswith("_"):
            continue
        t, tn = e.get("time", ""), newest[group_of(n)]
        try:
            dt = (datetime.datetime.fromisoformat(tn) - datetime.datetime.fromisoformat(t)).total_seconds() / 60
        except Exception:  # noqa: BLE001
            dt = 0
        if dt > 30:
            stale.add(n)
            warns.append(f"{n}: 같은 묶음 최신 파트보다 {dt:.0f} 분 오래됨 — 지워진 파트인지 확인" + (" (계산에서 뺌)" if drop_stale else ""))

    # --- 출력물
    mats = defaultdict(float)
    as_pla = 0.0
    for n, e in man["parts"].items():
        meta = e.get("meta") or {}
        if n.startswith("_") or meta.get("exclude_mass") or (drop_stale and n in stale):
            continue
        m1, how = part_mass(e)
        cen = C.get(e.get("step", "")) if e.get("step") else None
        if cen:
            c = cen["cs"] if e.get("construction") == "vase" else cen["cv"]
            csrc = "STEP 겉면 중심" if e.get("construction") == "vase" else "STEP 부피 중심"
        else:
            c, csrc = bbox_center(e), "bbox 중심"
            warns.append(f"{n}: STEP 중심 없음 → bbox 중심 사용")
        pts, psrc = instance_positions(n, e, c, g)
        q = len(pts)
        X = [sum(p[i] for p in pts) / q for i in range(3)]
        mat = e.get("material", "?")
        if mat not in ("PLA",):
            warns.append(f"{n}: 재료 {mat} — 단일 재료(PLA) 아님")
        mats[mat] += m1 * q
        as_pla += part_mass_as_pla(e) * q
        rows.append({"name": n, "cat": "printed", "group": group_of(n), "material": mat, "construction": e.get("construction"),
                     "qty": q, "mass_g": m1 * q, "x": X[0], "y": X[1], "z": X[2], "pts": pts,
                     "src": f"{how}; {csrc}" + (f"; {psrc}" if psrc != "STEP" else "")})

    # --- 카본 · 구입품 (refs)
    dups = ref_duplicates()
    refs = man.get("refs", {})
    has_bought_lift = any(k.startswith("bought_lift") for k in refs)
    has_push_mount = any(("push" in k or "xmount" in k) and ((v.get("meta") or {}).get("kind") == "bought" or k.startswith("bought_"))
                         for k, v in refs.items())
    n_carbon = 0
    for n, e in refs.items():
        meta = e.get("meta") or {}
        if n in dups or "boom_end" in n or meta.get("exclude_mass"):
            continue
        bought = n.startswith("bought_") or meta.get("kind") == "bought"
        cen = C.get(e.get("step", "")) if e.get("step") else None
        c = cen["cv"] if cen else bbox_center(e)
        if bought:
            if meta.get("mass_g") is None:
                warns.append(f"{n}: 구입품 mass_g 없음 → 0 g")
            m = float(meta.get("mass_g") or 0)
            rows.append({"name": n, "cat": "bought", "group": "구입품 (CAD 참조)", "material": "bought", "qty": 1, "mass_g": m,
                         "x": c[0], "y": c[1], "z": c[2], "src": "refs meta.mass_g; STEP 중심"})
        else:
            if meta.get("mass_g") is not None:
                m, src = float(meta["mass_g"]), "meta.mass_g"
            elif cen:
                rho = float(meta.get("rho", RHO_CF))
                m, src = cen["vol"] * rho / 1000, f"STEP 부피 × {rho}"
            else:
                warns.append(f"{n}: 카본 참조 STEP 없음 → 무게 0")
                m, src = 0.0, "없음"
            n_carbon += 1
            rows.append({"name": n, "cat": "carbon", "group": "카본 튜브·봉·판", "material": "carbon", "qty": 1, "mass_g": m,
                         "x": c[0], "y": c[1], "z": c[2], "src": src + "; STEP 중심", "what": e.get("what", "")})

    # --- computeDesign 예산 중 출력물이 아닌 것
    items = list(G_(g, "parts", "items", default=[]) or [])
    skip = ["출력물", "동체 내부", "붐 리브", "조인트블록", "방화벽", "접착제", "배터리"]
    if has_bought_lift:
        skip.append("리프트 모터 마운트")
    if n_carbon:
        skip.append("카본")
    # rev3.5 (TRACK A 0-w 남은 일): computeDesign '나사·열압입 인서트' (구조 × CADCAL.hwFrac, CAD 나사 실측으로 보정한 값) 은
    # 아래 '나사 · 인서트 · 자석' 줄 (manifest hardware_detail) 과 같은 물건 → CAD 기록이 있으면 빼서 두 번 세지 않음 (rev3.4b 약 179 g 중복)
    if any((e.get("hardware_detail") or []) for e in man["parts"].values()):
        skip.append("나사·열압입 인서트")
    carbon_budget = sum(float(it["g"]) for it in items if str(it["n"]).startswith("카본"))
    r38_rows, r38_used, r38_info = rev38_rows(g, items, refs, warns)
    rows += r38_rows
    bat = None
    for it in items:
        nm = str(it["n"])
        if it.get("c") == "B" or nm.startswith("배터리"):
            bat = it
            continue
        if nm in r38_used or any(k in nm for k in skip):
            continue
        cat = "carbon" if nm.startswith("카본") else "bought"
        rows.append({"name": nm, "cat": cat, "group": "전장·모터·서보 (computeDesign)" if cat == "bought" else "카본 (computeDesign)",
                     "material": "bought", "qty": 1, "mass_g": float(it["g"]), "x": float(it["x"]), "y": 0.0, "z": float(it["z"]),
                     "src": "computeDesign parts.items"})
    if not has_push_mount:
        fx = float(G_(g, "fus", "mount", "x", default=770)); fz = float(G_(g, "fus", "mount", "zc", default=29))
        rows.append({"name": "푸셔 알루미늄 X 마운트 (구입, 추정)", "cat": "bought", "group": "전장·모터·서보 (computeDesign)",
                     "material": "bought", "qty": 1, "mass_g": M_PUSH_XMOUNT, "x": fx + 4, "y": 0.0, "z": fz, "src": "추정값 (refs 에 없음)"})

    # --- 나사 · 인서트 · 자석
    hw, hwinfo = hardware_items(man)
    # rev3.8 (계획서 B-0 · H5): 해치 자석 설계값 줄 (K.hatch.mag) 을 지움 — rev3 부터 자석 금지, 해치는 걸쇠 (CR-H2)
    if hwinfo["n_magnets"]:
        warns.append(f"CAD 자석 기록 {hwinfo['n_magnets']}개 — rev3 부터 자석 금지 (REQUIREMENTS), 해치는 걸쇠 (CR-H2)")
    if hwinfo["n_insert_without_screw"]:
        warns.append(f"나사 없는 인서트 기록 {hwinfo['n_insert_without_screw']}개 (0 이어야 함, 계획서 C-5) — M3×12 로 추정해 더함")
    if hw:
        M = sum(h["m"] for h in hw)
        X = [sum(h["m"] * h["p"][i] for h in hw) / M for i in range(3)]
        rows.append({"name": f"나사 {hwinfo['n_screws']} · 인서트 {hwinfo['n_inserts']} · 자석", "cat": "hw", "group": "나사·인서트·자석",
                     "material": "steel/brass", "qty": len(hw), "mass_g": M, "x": X[0], "y": X[1], "z": X[2], "src": "manifest hardware_detail"})

    # --- 배터리 베이 (동체 모듈 meta 우선)
    bay = None
    for n, e in man["parts"].items():
        for k in ("battery_bay", "bat_bay", "battery"):
            v = (e.get("meta") or {}).get(k)
            if isinstance(v, dict) and "x1" in v and "x2" in v:
                bay = dict(v, src=f"{n}.meta.{k}")
                break
        if bay:
            break
    if not bay:
        kb = G_(g, "K", "bat", default={}) or {}
        bay = {"x1": float(kb.get("x1", 50)), "x2": float(kb.get("x2", 253)), "z1": float(kb.get("z1", -49)),
               "src": "computeDesign K.bat (동체 meta 에 battery_bay 없음)"}
    bat_len = float(G_(g, "parts", "batLen", default=160))
    bat_h = float(G_(g, "K", "bat", "bh", default=34))
    bat_m = float(bat["g"]) if bat else float(G_(g, "parts", "mBat", default=506))
    bat_x0 = float(bat["x"]) if bat else float(G_(g, "parts", "xBat", default=134))
    bat_z = float(bay.get("z_floor", bay.get("z1", -49) + float(G_(g, "K", "bat", "t", default=1.6)))) + bat_h / 2
    bxmin, bxmax = float(bay["x1"]) + bat_len / 2, float(bay["x2"]) - bat_len / 2

    # --- 목표
    A = G_(g, "aero", default={}) or {}
    xM = float(A.get("xCG", 551))                     # 모터 배치 기준(호버 중심)
    xT = float(A.get("xCGfly", xM))                    # 비행 CG 목표 (computeDesign xCGfly, 정안정 범위 안)
    cgHov = float(A.get("cgHov", 22.5))
    lo, hi = max(float(A.get("cgFwd", xT - 10)), xM - cgHov), min(float(A.get("cgAft", xT + 20)), xM + cgHov)
    zT = float(G_(g, "parts", "zCG", default=float("nan")))

    nb = [r for r in rows]
    Mnb = sum(r["mass_g"] for r in nb)
    Mx = sum(r["mass_g"] * r["x"] for r in nb)
    My = sum(r["mass_g"] * r["y"] for r in nb)
    Mz = sum(r["mass_g"] * r["z"] for r in nb)
    Mtot = Mnb + bat_m

    def cg_with(xb):
        return (Mx + bat_m * xb) / Mtot, My / Mtot, (Mz + bat_m * bat_z) / Mtot

    x_need = (xT * Mtot - Mx) / bat_m
    x_fit = min(max(x_need, bxmin), bxmax)
    cg0 = cg_with(bat_x0)
    cgF = cg_with(x_fit)
    rows.append({"name": f"{bat['n'] if bat else '배터리 LiPo'} (CG 맞춤 위치)", "cat": "battery", "group": "배터리", "material": "bought",
                 "qty": 1, "mass_g": bat_m, "x": x_fit, "y": 0.0, "z": bat_z, "src": "computeDesign 무게, x = CG 맞춤 (베이 안으로 제한)"})

    C.save()

    groups = defaultdict(lambda: [0.0, 0.0, 0.0])
    for r in rows:
        gg = groups[r["group"]]
        gg[0] += r["mass_g"]; gg[1] += r["mass_g"] * r["x"]; gg[2] += r["mass_g"] * r["z"]
    gtab = [{"group": k, "mass_g": round(v[0], 1), "x": round(v[1] / v[0], 1) if v[0] else None,
             "z": round(v[2] / v[0], 1) if v[0] else None} for k, v in sorted(groups.items(), key=lambda kv: -kv[1][0])]
    cats = defaultdict(float)
    for r in rows:
        cats[r["cat"]] += r["mass_g"]
    printed = cats["printed"]
    design_m = float(G_(g, "inputs", "mVtol", default=3.3)) * 1000

    ok_x = lo <= cgF[0] <= hi
    rep = {
        "time": datetime.datetime.now().isoformat(timespec="seconds"),
        "manifest": os.path.join(out_dir, "manifest.json"), "geom": gsrc,
        "total_g": round(Mtot, 1), "design_mVtol_g": round(design_m), "delta_vs_design_g": round(Mtot - design_m, 1),
        "by_category_g": {CAT[k]: round(v, 1) for k, v in cats.items()},
        "printed_by_material_g": {k: round(v, 1) for k, v in mats.items()},
        "printed_if_all_PLA_same_geometry_g": round(as_pla, 1),
        "carbon_budget_computeDesign_g": round(carbon_budget, 1),
        "hardware": hwinfo,
        "battery": {"mass_g": bat_m, "len": round(bat_len, 1), "bay": bay, "x_center_range": [round(bxmin, 1), round(bxmax, 1)],
                    "x_budget": round(bat_x0, 1), "x_needed_for_target": round(x_need, 1), "x_used": round(x_fit, 1),
                    "z": round(bat_z, 1), "fits_target": bxmin - 1e-6 <= x_need <= bxmax + 1e-6,
                    "shift_from_budget": round(x_fit - bat_x0, 1)},
        "target": {"x": xT, "x_range": [round(lo, 1), round(hi, 1)], "cgFwd": A.get("cgFwd"), "cgAft": A.get("cgAft"),
                   "cgHov": cgHov, "z_budget": round(zT, 1) if zT == zT else None,
                   "z_prop_plane": G_(g, "lift", "zProp"), "z_thrust_line": G_(g, "push", "z")},
        "cg_battery_at_budget_x": [round(v, 1) for v in cg0],
        "cg": [round(v, 1) for v in cgF],
        "cg_x_ok": ok_x,
        "cg_x_margin_mm": {"to_fwd": round(cgF[0] - lo, 1), "to_aft": round(hi - cgF[0], 1)},
        "groups": gtab,
        "rev38_nonprint": r38_info,
        "items": [{k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items() if k != "pts"} for r in rows],
        "stale_candidates": sorted(stale),
        "warnings": warns,
        "assumptions": {"rho_PLA": RHO_PLA, "rho_carbon": RHO_CF, "insert_g": M_INSERT, "magnet_g": M_MAGNET,
                        "rev38": "접착제 = print.mBond (면적 가중 x, 추정), 걸쇠 = latch_sites 위치, 폰·STM32·ESC = fus.comp 상자 가운데",
                        "screw_g": "0.35 + 0.045·L", "payload": "없음 (코 페이로드 없음)",
                        "note": "출력물 무게는 슬라이서 설정(벽·채움)에 따라 ±15 %. 전장·모터 위치는 computeDesign 값."},
    }
    return rep, rows


# ------------------------------------------------------------------ 기준 비교 · 출력
def baseline_compare(rep, path, set_base):
    base = None
    if os.path.exists(path) and not set_base:
        try:
            base = json.load(open(path, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            base = None
    if base is None:
        json.dump(rep, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return {"baseline": path, "saved_now": True}
    bg = {g["group"]: g["mass_g"] for g in base.get("groups", [])}
    cg = {g["group"]: g["mass_g"] for g in rep["groups"]}
    return {"baseline": path, "baseline_time": base.get("time"), "saved_now": False,
            "total_before_g": base["total_g"], "total_now_g": rep["total_g"], "delta_g": round(rep["total_g"] - base["total_g"], 1),
            "printed_before_g": base["by_category_g"].get(CAT["printed"]), "printed_now_g": rep["by_category_g"].get(CAT["printed"]),
            "printed_material_before": base.get("printed_by_material_g"),
            "cg_before": base.get("cg"), "cg_now": rep["cg"],
            "groups": {k: {"before": bg.get(k, 0.0), "now": cg.get(k, 0.0), "delta": round(cg.get(k, 0.0) - bg.get(k, 0.0), 1)}
                       for k in sorted(set(bg) | set(cg))}}


def print_table(rep, rows, quiet=False, f=sys.stdout):
    P = lambda *a: print(*a, file=f)
    if not quiet:
        P(f"{'항목':44s} {'분류':10s} {'개':>3s} {'g':>8s} {'x':>7s} {'y':>7s} {'z':>7s}")
        P("-" * 92)
        for r in sorted(rows, key=lambda r: (r["cat"], r["group"], -r["mass_g"])):
            nm = r["name"] if len(r["name"]) <= 44 else r["name"][:43] + "…"
            P(f"{nm:44s} {CAT[r['cat']][:10]:10s} {r['qty']:3d} {r['mass_g']:8.1f} {r['x']:7.1f} {r['y']:7.1f} {r['z']:7.1f}")
        P("-" * 92)
    P(f"{'묶음':34s} {'g':>8s} {'x':>7s} {'z':>7s}")
    for gr in rep["groups"]:
        P(f"{gr['group']:34s} {gr['mass_g']:8.1f} {gr['x']:7.1f} {gr['z']:7.1f}")
    P("-" * 60)
    for k, v in rep["by_category_g"].items():
        P(f"  {k:24s} {v:8.1f} g")
    P(f"  출력물 재료별: {rep['printed_by_material_g']}  (같은 형상 전부 PLA 라면 {rep['printed_if_all_PLA_same_geometry_g']} g)")
    hw = rep["hardware"]
    P(f"  나사 {hw['n_screws']} (길이별 {hw['screws_by_len']}), 인서트 {hw['n_inserts']}, 자석 {hw.get('n_magnets', 0)}, "
      f"나사 없는 인서트 {hw.get('n_insert_without_screw', 0)}")
    for k, v in (rep.get("rev38_nonprint") or {}).items():
        if isinstance(v, dict) and "g" in v:
            P(f"  rev3.8 {k:6s} {v['g']:7.1f} g  위치 {v.get('xyz') or [v.get('x'), None, v.get('z')]}  ({v.get('src', '')})")
    T, B = rep["target"], rep["battery"]
    P(f"전체 {rep['total_g']:.0f} g  (설계 mVtol {rep['design_mVtol_g']} g, 차이 {rep['delta_vs_design_g']:+.0f} g)")
    P(f"배터리 {B['mass_g']:.0f} g: 예산 위치 x {B['x_budget']} 이면 CG {rep['cg_battery_at_budget_x']}")
    P(f"  목표 CG x {T['x']} 에 필요한 배터리 중심 x {B['x_needed_for_target']}  (베이 안 가능 {B['x_center_range'][0]} ~ {B['x_center_range'][1]})"
      f" → {'가능' if B['fits_target'] else '불가 — 베이 끝 ' + str(B['x_used']) + ' 로 제한'}")
    P(f"CG (배터리 x {B['x_used']}) = x {rep['cg'][0]}  y {rep['cg'][1]}  z {rep['cg'][2]}   "
      f"허용 x {T['x_range'][0]} ~ {T['x_range'][1]} → {'통과' if rep['cg_x_ok'] else '벗어남'}"
      f"  (z 예산 {T['z_budget']}, 프롭면 z {T['z_prop_plane']}, 추력선 z {T['z_thrust_line']})")
    bc = rep.get("baseline_compare") or {}
    if bc and not bc.get("saved_now"):
        P(f"기준({bc.get('baseline_time')}) 대비: 전체 {bc['total_before_g']:.0f} → {bc['total_now_g']:.0f} g ({bc['delta_g']:+.0f} g), "
          f"출력물 {bc['printed_before_g']} → {bc['printed_now_g']} g, CG {bc['cg_before']} → {bc['cg_now']}")
        for k, v in bc["groups"].items():
            if abs(v["delta"]) >= 1:
                P(f"    {k:32s} {v['before']:8.1f} → {v['now']:8.1f}  ({v['delta']:+.1f})")
    elif bc:
        P(f"기준 저장: {bc['baseline']} (다음 실행부터 무게 변화 표시)")
    for w in rep["warnings"][:30]:
        P("[경고]", w)
    if len(rep["warnings"]) > 30:
        P(f"[경고] … 외 {len(rep['warnings']) - 30}")


def render_png(rep, rows, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for fn in ("Malgun Gothic", "NanumGothic", "AppleGothic"):
        if any(f.name == fn for f in font_manager.fontManager.ttflist):
            plt.rcParams["font.family"] = fn
            break
    plt.rcParams["axes.unicode_minus"] = False
    ink, ink2, grid = "#0b0b0b", "#52514e", "#e4e3df"
    col = {"printed": "#2a78d6", "carbon": "#eb6834", "other": "#1baf7a"}
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(15, 6.2), gridspec_kw={"width_ratios": [2.3, 1]}, facecolor="#fcfcfb")
    for a in (ax, bx):
        a.set_facecolor("#fcfcfb")
        for s in a.spines.values():
            s.set_color(grid)
        a.tick_params(colors=ink2)
    T = rep["target"]
    ax.axvspan(T["x_range"][0], T["x_range"][1], color="#2a78d6", alpha=0.08, lw=0)
    ax.axvline(T["x"], color=ink2, lw=1, ls="--")
    ax.text(T["x"], 1.0, f" 목표 x {T['x']:g}", transform=ax.get_xaxis_transform(), va="top", color=ink2, fontsize=9)
    labels = {"printed": "출력물", "carbon": "카본 (구입)", "other": "구입품·전장·배터리·나사"}
    for r in sorted(rows, key=lambda r: -r["mass_g"]):
        k = r["cat"] if r["cat"] in ("printed", "carbon") else "other"
        pts = r.get("pts") or [[r["x"], r["y"], r["z"]]]
        per = r["mass_g"] / len(pts)
        for p in pts:
            ax.scatter(p[0], p[2], s=max(10, per * 1.6), color=col[k], alpha=0.55, edgecolor="#fcfcfb", linewidth=2, zorder=3)
    B = rep["battery"]
    ax.annotate(f"배터리 {B['mass_g']:.0f} g (x {B['x_used']:.0f})", (B["x_used"], B["z"]), xytext=(0, -30),
                textcoords="offset points", ha="center", fontsize=9, color=ink2)
    cg = rep["cg"]
    ax.scatter([cg[0]], [cg[2]], marker="X", s=160, color=ink, zorder=5)
    from matplotlib.lines import Line2D
    hs = [Line2D([], [], marker="o", ls="", ms=9, color=col[k], alpha=0.7, label=labels[k]) for k in ("printed", "carbon", "other")]
    hs.append(Line2D([], [], marker="X", ls="", ms=10, color=ink, label=f"CG x {cg[0]:.0f}, z {cg[2]:.0f}"))
    ax.set_xlabel("x (mm, 코 끝 0 → 뒤)", color=ink2)
    ax.set_ylabel("z (mm)", color=ink2)
    ax.grid(color=grid, lw=0.6)
    ax.set_aspect("equal", adjustable="datalim")
    ax.legend(handles=hs, loc="lower right", fontsize=9, frameon=False, title="원 넓이 ∝ 무게", title_fontsize=8)
    ok = "통과" if rep["cg_x_ok"] else "벗어남"
    ax.set_title(f"옆에서 본 무게 분포 — 전체 {rep['total_g']:.0f} g, CG x {cg[0]:.0f} ({ok}, 허용 {T['x_range'][0]:.0f}~{T['x_range'][1]:.0f})",
                 color=ink, fontsize=12, loc="left")
    gs = rep["groups"][::-1]
    bx.barh([g["group"] for g in gs], [g["mass_g"] for g in gs], color="#2a78d6", height=0.6)
    for i, g in enumerate(gs):
        bx.text(g["mass_g"], i, f" {g['mass_g']:.0f} g", va="center", fontsize=9, color=ink)
    bx.set_xlabel("g", color=ink2)
    bx.grid(axis="x", color=grid, lw=0.6)
    bx.set_axisbelow(True)
    bx.set_xlim(0, max(g["mass_g"] for g in gs) * 1.25)
    bx.set_title("묶음별 무게", color=ink, fontsize=12, loc="left")
    fig.tight_layout()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, dpi=110)
    plt.close(fig)
    return path


def main(argv=None):
    ap = argparse.ArgumentParser(description="기체 무게 · 무게중심 계산")
    ap.add_argument("--out-dir", default=out_dir_default())
    ap.add_argument("--json", "--out", dest="json", default=None, help="기본 <out>/mass_cg.json")
    ap.add_argument("--cache", default=None, help="STEP 중심 캐시 파일 (기본 <out>/cache/mass_cg_centroids.json; 이 파일이 없으면 기본 것을 읽음)")
    ap.add_argument("--baseline", default=None, help="무게 비교 기준 파일 (기본 <out>/mass_cg_baseline.json, 없으면 이번 결과를 저장)")
    ap.add_argument("--png", default=None, help="기본 <out>/img/tool-mass_cg.png")
    ap.add_argument("--no-png", action="store_true")
    ap.add_argument("--fast", action="store_true", help="STEP 을 새로 읽지 않음 (캐시 없으면 bbox 중심)")
    ap.add_argument("--drop-stale", action="store_true", help="오래된(지워진 듯한) 매니페스트 항목을 뺌")
    ap.add_argument("--set-baseline", action="store_true", help="이번 결과를 무게 비교 기준으로 저장")
    ap.add_argument("--quiet", action="store_true", help="파트 표 없이 요약만")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    rep, rows = compute(a.out_dir, fast=a.fast, drop_stale=a.drop_stale, cache_path=a.cache)
    rep["argv"] = sys.argv[1:] if argv is None else list(argv)
    rep["baseline_compare"] = baseline_compare(rep, a.baseline or os.path.join(a.out_dir, "mass_cg_baseline.json"), a.set_baseline)
    jp = a.json or os.path.join(a.out_dir, "mass_cg.json")
    json.dump(rep, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print_table(rep, rows, a.quiet)
    if not a.no_png:
        try:
            print("그림:", render_png(rep, rows, a.png or os.path.join(a.out_dir, "img", "tool-mass_cg.png")))
        except Exception as ex:  # noqa: BLE001
            print("[경고] 그림 실패:", ex)
    print("JSON:", jp)
    return 0


if __name__ == "__main__":
    sys.exit(main())
