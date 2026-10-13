"""rev38_expect.py — rev3.8 나사 기대 목록 (screw_audit · driver_path_check 가 같이 씀, 읽기 전용)

계획서 design/cad/REV3_8_PLAN.md B-4 · C-5. 점검 한계는 그대로 두고 '무엇이 있어야/없어야 하는가' 만 갱신한다.
기대 목록의 원천은 공용 인터페이스 (통합 담당 소유) 하나:
  - 걸쇠 부착 나사 8개      fus_common.latch_sites(g)      id latch_{R,L}-{body1,body2,keeper3,keeper4}, M3×8, head_surface latch_body|latch_keeper
  - 해치 자체 나사          fus_common.hatch_screws(g, legacy=False) = [] (CR-H2: 해치 나사 4 → 걸쇠 2)
  - 동체 이음 나사          fus_common.BOND = True 이면 id 'fus-lap-' 0개 (CR-B1)
  - 꼬리 포드 나사          iface_tail.pod_screws(g) (오른쪽) + y 거울 (왼쪽), M3×12
  - 꼬리 수평판 이음 나사    iface_tail.stab_lap_sites(g): 이음 y 마다 혀 x 2곳, 좌우 → M3×8, head_surface lower

어느 부분이 rev3.8 로 빌드됐는지는 manifest 로 판단한다 (2단계 규칙 H4: 옛 경로가 그대로 빌드될 수 있음):
  - 새 해치  = 파트 fus_hatch_A 또는 fus_hatch_B 가 있음
  - 접착     = fus_common.BOND 가 True 이거나 파트 fus_bond_band_x207 이 있음
  - 새 꼬리  = 파트 tail_stab_C 가 있음 (iface_split.part_list_rev38 이름)
빌드 전 (rev3.7a 출력물) 에는 그 부분을 'pending' 으로만 보고하고 위반으로 세지 않는다. 빌드된 뒤에는 빠짐·남음이 위반이다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAD = HERE.parent
if str(CAD) not in sys.path:
    sys.path.insert(0, str(CAD))

POS_TOL = 1.5          # mm, 기대 위치와 기록 위치 (x·z) 차이
Y_SKIN_TOL = 4.0       # mm, 걸쇠 나사 y 는 OML 겉면에 맞춰 옮겨질 수 있음 (latch_sites 문서)
LATCH_EXCEPTION = "머리가 구입 토글 걸쇠 판 위에 앉음 — REQUIREMENTS 14행 걸쇠 돌출 예외 (CR-H2), 카운터보어 없음이 정상"


def _sid(s):
    return s.get("id") or f"{s.get('part')}#{s.get('_idx', 0)}"


def _pos(s):
    p = s.get("pos")
    return [float(v) for v in p] if isinstance(p, (list, tuple)) and len(p) == 3 else None


def _len(s):
    for k in ("screw_len", "screw_length", "nominal_len", "length"):
        if s.get(k) is not None:
            try:
                return float(s[k])
            except (TypeError, ValueError):
                pass
    return None


def is_latch_screw(s) -> bool:
    return str(_sid(s)).startswith("latch_") or str(s.get("head_surface") or "").startswith("latch_")


def build_state(part_names):
    names = set(part_names)
    st = {"hatch_new": bool({"fus_hatch_A", "fus_hatch_B"} & names), "bond_band": "fus_bond_band_x207" in names,
          "tail_new": "tail_stab_C" in names, "BOND": None, "errors": []}
    try:
        import fus_common as FC
        st["BOND"] = bool(FC.BOND)
    except Exception as ex:   # noqa: BLE001
        st["errors"].append(f"fus_common 읽기 실패: {ex}")
    st["bond_active"] = bool(st["BOND"]) or st["bond_band"]
    return st


def expected(g):
    """{group: [ {id, pos, len, head_surface, match: 'id'|'pos'} ]}"""
    import fus_common as FC
    import iface_tail as IT
    exp = {"latch": [], "hatch_self": [], "tail_pod": [], "tail_stab_lap": []}
    for site in FC.latch_sites(g):
        for s in site["screws"]:
            exp["latch"].append({"id": s["id"], "pos": list(map(float, s["pos"])), "len": float(s["screw_len"]),
                                 "head_surface": s["head_surface"], "y_free": True})
    exp["hatch_self"] = [dict(h) for h in FC.hatch_screws(g, legacy=False)]
    for s in IT.pod_screws(g):
        p = list(map(float, s["pos"]))
        exp["tail_pod"].append({"id": s["id"], "pos": p, "len": float(s["screw_len"]), "head_surface": s.get("head_surface")})
        exp["tail_pod"].append({"id": s["id"].replace("_R-", "_L-"), "pos": [p[0], -p[1], p[2]], "len": float(s["screw_len"]),
                                "head_surface": s.get("head_surface")})
    for site in IT.stab_lap_sites(g):
        for sg in (1, -1):
            for i, x in enumerate(site["tongue_x"]):
                exp["tail_stab_lap"].append({"id": f"lap{'R' if sg > 0 else 'L'}{int(round(site['y']))}-{i + 1}", "x": float(x),
                                             "y_cut": sg * float(site["y"]), "len": float(site["screw_len"]),
                                             "head_surface": site.get("head_surface")})
    return exp


def _find(screws, e, used):
    """id 가 같으면 그것, 아니면 위치로"""
    for s in screws:
        if id(s) not in used and _sid(s) == e.get("id"):
            return s
    for s in screws:
        if id(s) in used:
            continue
        p = _pos(s)
        if p is None:
            continue
        if "pos" in e:
            ep = e["pos"]
            dy = abs(p[1] - ep[1])
            if abs(p[0] - ep[0]) <= POS_TOL and abs(p[2] - ep[2]) <= POS_TOL and dy <= (Y_SKIN_TOL if e.get("y_free") else POS_TOL):
                return s
        else:   # 수평판 이음: x 와 이음 y 바깥쪽 0~12 mm (혀가 바깥 조각 쪽, rev3.7 기록 +5.8)
            sg = 1 if e["y_cut"] > 0 else -1
            off = sg * (p[1] - e["y_cut"])
            if abs(p[0] - e["x"]) <= POS_TOL and -1.0 <= off <= 12.0:
                return s
    return None


def check(screws, part_names, g=None):
    """기대 목록 대조. 반환 {state, groups{...}, violations[], pending[], info[]}"""
    st = build_state(part_names)
    rep = {"state": st, "groups": {}, "violations": [], "pending": [], "info": []}
    if g is None:
        try:
            import geom
            g = geom.load()
        except Exception as ex:   # noqa: BLE001
            rep["violations"].append(f"rev3.8 기대 목록: geom 읽기 실패 ({ex})")
            return rep
    try:
        exp = expected(g)
    except Exception as ex:   # noqa: BLE001
        rep["violations"].append(f"rev3.8 기대 목록 만들기 실패 ({ex})")
        return rep
    used = set()

    def group(name, active, items, why_pending):
        found, missing, wrong = [], [], []
        for e in items:
            s = _find(screws, e, used)
            if s is None:
                missing.append(e.get("id"))
                continue
            used.add(id(s))
            L = _len(s)
            issues = []
            if L is None or abs(L - e["len"]) > 1e-6:
                issues.append(f"길이 {L} ≠ 기대 M3×{e['len']:g}")
            p = _pos(s)
            if "pos" in e and p is not None:
                d = [abs(p[i] - e["pos"][i]) for i in range(3)]
                if d[0] > POS_TOL or d[2] > POS_TOL or d[1] > (Y_SKIN_TOL if e.get("y_free") else POS_TOL):
                    issues.append(f"위치 ({p[0]:.1f}, {p[1]:.1f}, {p[2]:.1f}) ≠ 기대 ({e['pos'][0]:.1f}, {e['pos'][1]:.1f}, {e['pos'][2]:.1f})")
            hs = s.get("head_surface")
            if e.get("head_surface") and hs != e["head_surface"]:
                issues.append(f"head_surface {hs!r} ≠ 기대 {e['head_surface']!r}")
            found.append({"expect": e.get("id"), "logged": _sid(s), "part": s.get("part"), "issues": issues})
            if issues:
                wrong.append(f"{_sid(s)}: " + "; ".join(issues))
        g_ = {"active": active, "n_expected": len(items), "n_found": len(found), "missing": missing, "wrong": wrong, "found": found}
        rep["groups"][name] = g_
        if active:
            rep["violations"] += [f"[rev3.8 {name}] 기대 나사 없음: {m}" for m in missing]
            rep["violations"] += [f"[rev3.8 {name}] {w}" for w in wrong]
        else:
            g_["pending"] = why_pending
            rep["pending"].append(f"{name}: {why_pending} (기대 {len(items)}, 지금 찾음 {len(found)})")

    group("latch", st["hatch_new"], exp["latch"], "새 해치 (fus_hatch_A/B) 아직 빌드 안 됨")
    group("tail_pod", st["tail_new"], exp["tail_pod"], "새 꼬리 (tail_stab_C) 아직 빌드 안 됨")
    group("tail_stab_lap", st["tail_new"], exp["tail_stab_lap"], "새 꼬리 (tail_stab_C) 아직 빌드 안 됨")

    # 없어야 하는 것
    old_hatch = [_sid(s) for s in screws if str(_sid(s)).startswith(("hatch-", "hatchA-", "hatchB-"))
                 or s.get("head_surface") in ("hatch_outer", "hatch_side")]
    allowed_hatch = len(exp["hatch_self"])
    rep["groups"]["hatch_self"] = {"active": st["hatch_new"], "n_expected": allowed_hatch, "n_found": len(old_hatch), "ids": old_hatch}
    if st["hatch_new"] and len(old_hatch) > allowed_hatch:
        rep["violations"].append(f"[rev3.8 hatch_self] 해치 고정은 걸쇠 (CR-H2) — 해치 나사 {len(old_hatch)}개가 남음: {old_hatch}")
    elif not st["hatch_new"]:
        rep["pending"].append(f"hatch_self: 옛 해치 나사 {len(old_hatch)}개 (rev3.7, 새 해치 빌드 뒤 0개여야 함)")
    lap = [_sid(s) for s in screws if str(_sid(s)).startswith("fus-lap-")]
    rep["groups"]["fus_lap"] = {"active": st["bond_active"], "n_expected": 0 if st["bond_active"] else None, "n_found": len(lap),
                                "BOND": st["BOND"], "bond_band_part": st["bond_band"]}
    if st["bond_active"] and lap:
        rep["violations"].append(f"[rev3.8 fus_lap] BOND=True (CR-B1 접착) 인데 동체 이음 나사 fus-lap-* {len(lap)}개가 남음")
    elif not st["bond_active"]:
        rep["pending"].append(f"fus_lap: BOND=False — 동체 이음 나사 {len(lap)}개 (rev3.7 나사 이음, 접착 빌드 뒤 0개여야 함)")
    if st["bond_band"] and st["BOND"] is False:
        rep["violations"].append("[rev3.8 fus_lap] fus_bond_band_x207 파트가 있는데 fus_common.BOND=False — 통합 담당이 BOND 를 켜야 함")
    for e in st["errors"]:
        rep["violations"].append(f"[rev3.8] {e}")
    rep["n_latch_screws_logged"] = sum(1 for s in screws if is_latch_screw(s))
    return rep


def summary_lines(rep):
    out = []
    st = rep.get("state", {})
    out.append(f"rev3.8 기대 목록: 새 해치 {st.get('hatch_new')}, 접착 BOND={st.get('BOND')} (띠 파트 {st.get('bond_band')}), 새 꼬리 {st.get('tail_new')}")
    for k, v in rep.get("groups", {}).items():
        out.append(f"  {k:14s} {'판정' if v.get('active') else '대기'}  기대 {v.get('n_expected')}  찾음 {v.get('n_found')}"
                   + (f"  빠짐 {v['missing']}" if v.get("missing") else "") + (f"  틀림 {len(v['wrong'])}" if v.get("wrong") else ""))
    for v in rep.get("violations", []):
        out.append("  위반: " + v)
    return out


if __name__ == "__main__":
    import json
    sys.stdout.reconfigure(encoding="utf-8")
    sys.path.insert(0, str(HERE))
    from screw_audit import load_records
    man = json.load(open(CAD / "out" / "manifest.json", encoding="utf-8"))
    sc, _, _ = load_records(str(CAD / "out" / "manifest.json"))
    r = check(sc, list(man["parts"]))
    print("\n".join(summary_lines(r)))
    print("pending:", *r["pending"], sep="\n  ")
    _ = math
