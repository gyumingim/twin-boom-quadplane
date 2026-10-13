"""tools/step_lite.py — 가벼운 보기용 조립 STEP (rev3.1 통합 담당, 2026-10-05)

out/quadplane_assembly.step 은 약 260 MB 다(동체 메시 커널 결과·꼬리 핀이 면 수만 개). Fusion 에서 열어 보기만 할 때 쓰도록
out/step/*.step (기체 좌표) 을 다시 모아 **큰 파트만 단순화**한 조립 STEP 을 만든다.
  * 파일이 LIMIT_MB 보다 작은 파트 → BREP 그대로
  * 큰 파트 → BREP 삼각분할 (tol 0.1) → manifold3d simplify(SIMPLIFY_TOL) → 삼각형 면 껍질(shell)로 내보냄 (형상 오차 ≤ 약 SIMPLIFY_TOL mm, 보기용)
  * 카본 참조는 out/step/ref/*.step 중 build_all.REF_DUPLICATES 에 없는 것만
rev3.3 (2026-10-08): 먼저 B-스플라인 제어점 줄이기(restrict, 편차 0.3 mm, STEP 다시 읽어 유효 · 겉넓이 ±1 % 확인)를 해 BREP 그대로 남김
  (꼬리 핀 200 → 약 5 MB). 안 되면 삼각형 단순화, 삼각형 STEP 이 원본보다 크면 원본 BREP. 결과 92 MB, 101 솔리드.
rev3.8 (2026-10-13): 편차 0.3 이 실패하면 0.1 → 0.05 로 다시 시도 (해치·코 1 은 0.3 에서 무효였음), 실패 이유 rows.tried.
  fus_ 파트 (--no-tri) 는 삼각형 단순화 금지 — 줄이기가 모두 실패하면 원본 BREP (Fusion 거친 삼각형·찢어짐 원인이었음).
치수 확인·가공에는 쓰지 않는다 (원본: out/step/<파트>.step, out/quadplane_assembly.step).

사용: python tools/step_lite.py [--limit-mb 1.5] [--tol 1.0] [--prefix fus_] [--out out/quadplane_assembly_lite.step]
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

CAD = Path(__file__).resolve().parent.parent
OUT = CAD / "out"


def ref_duplicates() -> set:
    src = (CAD / "build_all.py").read_text(encoding="utf-8")
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "REF_DUPLICATES" for t in node.targets):
            return set(ast.literal_eval(node.value).keys())
    return set()


BSPLINE_LADDER = (0.1, 0.05)   # rev3.8: restrict 편차를 이 순서로 줄여 다시 시도
MAX_SEW_TRI = 20000   # 이 수보다 많은 삼각형은 이음이 너무 느림 (rev3.3)
TRI_BYTES = 2500      # 삼각형 면 1개의 STEP 크기 (이음 뒤, 실측 약 2.5 kB — rev3.3)


def restrict(shape, tol3d: float = 0.3, max_seg: int = 20):
    """rev3.3: B-스플라인 면의 제어점 줄이기 (ShapeCustom.BSplineRestriction, 차수 ≤ 5 · 구간 ≤ max_seg, 편차 tol3d).
    BREP 그대로라 Fusion 에서 면으로 보임. 꼬리 핀 200 MB → 5 MB. 결과가 무효이거나 겉넓이가 1 % 넘게 바뀌면 None."""
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.GeomAbs import GeomAbs_C0
    from OCP.ShapeCustom import ShapeCustom, ShapeCustom_RestrictionParameters
    from build123d import Shape
    r = ShapeCustom.BSplineRestriction_s(shape.wrapped, tol3d, 0.01, 5, max_seg, GeomAbs_C0, GeomAbs_C0, True, False,
                                         ShapeCustom_RestrictionParameters())
    if r is None or r.IsNull():
        return None, "실패"
    import tempfile                                   # 판정은 STEP 으로 쓰고 다시 읽은 것으로 (Fusion 이 받는 것과 같음)
    from build123d import export_step, import_step
    with tempfile.TemporaryDirectory() as td:
        tp = os.path.join(td, "r.step")
        export_step(Shape(r), tp)
        rr = import_step(tp)
    if not BRepCheck_Analyzer(rr.wrapped).IsValid():
        return None, "무효 (다시 읽기)"
    r = rr.wrapped
    a0, a1 = float(shape.area), float(rr.area)
    if abs(a1 - a0) > 0.01 * a0:
        return None, f"겉넓이 {a0:.0f} → {a1:.0f}"
    return r, f"겉넓이 차 {100 * (a1 - a0) / a0:+.2f} %"


def simplify(shape, tol: float, src_mb: float | None = None):
    import manifold3d as m3
    from OCP.BRep import BRep_Builder
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon
    from OCP.gp import gp_Pnt
    from OCP.TopoDS import TopoDS_Compound
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS
    def tess(defl, ang):
        BRepMesh_IncrementalMesh(shape.wrapped, defl, False, ang, True)
        Pl, Tl, off = [], [], 0
        ex = TopExp_Explorer(shape.wrapped, TopAbs_FACE)
        while ex.More():                       # 삼각분할이 없는 면(퇴화 면)은 건너뜀
            f = TopoDS.Face_s(ex.Current())
            loc = TopLoc_Location()
            tri = BRep_Tool.Triangulation_s(f, loc)
            if tri is not None:
                tr = loc.Transformation()
                for i in range(1, tri.NbNodes() + 1):
                    q = tri.Node(i).Transformed(tr)
                    Pl.append((q.X(), q.Y(), q.Z()))
                rev = f.Orientation() == TopAbs_REVERSED
                for i in range(1, tri.NbTriangles() + 1):
                    a, b, c = tri.Triangle(i).Get()
                    Tl.append((off + a - 1, off + c - 1, off + b - 1) if rev else (off + a - 1, off + b - 1, off + c - 1))
                off += tri.NbNodes()
            ex.Next()
        P = np.array(Pl, dtype=np.float32)
        T = np.array(Tl, dtype=np.uint32)
        return P, T

    P, T = tess(0.1, 0.3)
    mesh = m3.Mesh(vert_properties=P, tri_verts=T)
    mesh.merge()
    man = m3.Manifold(mesh)
    if man.status() == m3.Error.NoError and man.num_tri() > 0:
        # rev3.3: 이음(sewing) 이 삼각형 수에 비해 매우 느림 (fus_centre 8.3 만 개 → 1 시간 넘게 안 끝남).
        #   MAX_SEW_TRI 이하가 될 때까지 단순화 편차를 2 배씩 키움 (보기용, 쓴 편차는 보고서 rows 의 tol_used)
        tt, sm = tol, man.simplify(tol)
        while sm.num_tri() > MAX_SEW_TRI and tt < 8 * tol:
            tt *= 2
            sm = man.simplify(tt)
        simplify.tol_used = tt
        s = sm.to_mesh()
        V = np.asarray(s.vert_properties)[:, :3]
        F = np.asarray(s.tri_verts)
    else:                                   # 열린·비다양체 메시 (꼬리 셸 등): 단순화 대신 거친 삼각분할 (편차 tol)
        from OCP.BRepTools import BRepTools
        BRepTools.Clean_s(shape.wrapped)
        V, F = tess(tol, 0.5)
        simplify.tol_used = tol
    if src_mb is not None and len(F) * TRI_BYTES / 1e6 > src_mb:   # 이음 전에 판정 (fus_centre 13 만 개 이음은 수십 분)
        return None, len(T), len(F)
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Sewing
    sew = BRepBuilderAPI_Sewing(1e-3)
    n = 0
    for a, b, c in F:
        pts = [gp_Pnt(*map(float, V[i])) for i in (a, b, c)]
        if pts[0].Distance(pts[1]) < 1e-6 or pts[1].Distance(pts[2]) < 1e-6 or pts[0].Distance(pts[2]) < 1e-6:
            continue
        pg = BRepBuilderAPI_MakePolygon(pts[0], pts[1], pts[2], True)
        f = BRepBuilderAPI_MakeFace(pg.Wire(), True)
        if f.IsDone():
            sew.Add(f.Face())
            n += 1
    sew.Perform()                          # 이웃 삼각형이 모서리·꼭짓점을 공유 → STEP 엔티티 수 감소
    return sew.SewedShape(), len(T), n


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit-mb", type=float, default=1.5)
    ap.add_argument("--tol", type=float, default=1.0)
    ap.add_argument("--out", default=str(OUT / "quadplane_assembly_lite.step"))
    ap.add_argument("--digits", type=int, default=0, help="소수 자릿수 자르기 (0 = 그대로). rev3.3: 자르면 곡선 매개변수가 범위를 벗어나 다시 읽기 실패 → 기본 0")
    ap.add_argument("--prefix", default="fus_,tail_fin", help="단순화할 파트 이름 앞부분 (쉼표). 꼬리 셸은 비다양체라 삼각형으로 바꾸면 오히려 커짐")
    ap.add_argument("--no-bspline", dest="bspline", action="store_false", help="B-스플라인 제어점 줄이기 끄기 (rev3.3 기본 켬)")
    ap.add_argument("--bspline-tol", type=float, default=0.3, help="B-스플라인 줄이기 편차 mm")
    ap.add_argument("--no-tri", default="fus_", help="삼각형 단순화를 하지 않을 파트 이름 앞부분 (쉼표) — B-스플라인 줄이기 실패 시 원본 BREP")
    a = ap.parse_args()
    from build123d import Compound, import_step
    from OCP.BRep import BRep_Builder
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
    from OCP.TopoDS import TopoDS_Compound
    man = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    dup = ref_duplicates()
    files = []
    for n, e in man["parts"].items():
        if n.startswith("_"):
            continue
        p = OUT / "step" / f"{n}.step"
        if p.is_file():
            files.append((n, p, "part"))
    for p in sorted((OUT / "step" / "ref").glob("*.step")):
        if p.stem.startswith("_"):   # 시험 파트·참조(_selftest_*)는 기체가 아님
            continue
        if p.stem not in dup:
            files.append((p.stem, p, "ref"))
    comp = TopoDS_Compound()
    bb = BRep_Builder()
    bb.MakeCompound(comp)
    t0 = time.time()
    rows = []
    for n, p, kind in files:
        mb = p.stat().st_size / 1e6
        sh = import_step(str(p))
        tried = []
        if kind == "part" and mb > a.limit_mb and a.bspline:
            # rev3.8 (2026-10-13): 편차 0.3 이 외피 0.45 · 층 0.5 · 틈 0.3 보다 커서 해치·코 1 이 무효 → 삼각형 (Fusion 거친 삼각형·찢어짐).
            #   편차를 BSPLINE_LADDER 순서로 줄여 다시 시도하고, 실패 이유를 rows 에 남김
            r = None
            for tl in [a.bspline_tol] + [q for q in BSPLINE_LADDER if q < a.bspline_tol]:
                r, why = restrict(sh, tl)
                tried.append({"tol3d": tl, "check": why})
                if r is not None:
                    break
            if r is not None:
                bb.Add(comp, r)
                rows.append({"name": n, "src_mb": round(mb, 1), "mode": "bspline", "tol3d": tried[-1]["tol3d"], "check": why, "tried": tried})
                print(f"  {n}: {mb:.1f} MB → B-스플라인 줄임 (편차 {tried[-1]['tol3d']}, {why})", flush=True)
                continue
            print(f"  {n}: B-스플라인 줄이기 안 씀 ({tried})", flush=True)
        if kind == "part" and mb > a.limit_mb and n.startswith(tuple(q for q in a.no_tri.split(",") if q)):
            # rev3.8: 동체 파트는 삼각형 단순화 금지 (편차 1 mm 가 외피 0.45 mm 보다 커 보기용으로도 틀림) → 원본 BREP
            rows.append({"name": n, "src_mb": round(mb, 1), "mode": "brep (삼각형 금지)", "tried": tried})
            print(f"  {n}: {mb:.1f} MB BREP 그대로 (삼각형 금지)", flush=True)
            bb.Add(comp, sh.wrapped)
            continue
        if kind == "part" and mb > a.limit_mb and n.startswith(tuple(a.prefix.split(","))):
            try:
                c, nt0, nt1 = simplify(sh, a.tol, mb)
                if c is None:    # rev3.3: 삼각형 면 STEP 이 원본 BREP 보다 커지면 (fus_centre 등) BREP 그대로
                    rows.append({"name": n, "src_mb": round(mb, 1), "mode": "brep (삼각형 면이 더 큼)", "tri_out": nt1})
                    print(f"  {n}: {mb:.1f} MB BREP 유지 (삼각형 {nt1} ≈ {nt1 * TRI_BYTES / 1e6:.0f} MB)", flush=True)
                    bb.Add(comp, sh.wrapped)
                    continue
                bb.Add(comp, c)
                rows.append({"name": n, "src_mb": round(mb, 1), "mode": "simplified", "tri_in": nt0, "tri_out": nt1,
                             "tol_used": getattr(simplify, "tol_used", a.tol)})
                print(f"  {n}: {mb:.1f} MB → 단순화 삼각형 {nt0} → {nt1}, 편차 {getattr(simplify, 'tol_used', a.tol)} mm ({time.time() - t0:.0f} s)", flush=True)
                continue
            except Exception as ex:  # noqa: BLE001
                rows.append({"name": n, "src_mb": round(mb, 1), "mode": f"brep (simplify failed: {ex})"})
        else:
            rows.append({"name": n, "src_mb": round(mb, 2), "mode": "brep"})
        bb.Add(comp, sh.wrapped)
    w = STEPControl_Writer()
    w.Transfer(comp, STEPControl_AsIs)
    ok = w.Write(a.out) == IFSelect_RetDone
    if ok and a.digits > 0:                # 보기용: 실수 자릿수 줄이기 (기본 소수 4자리 = 0.1 µm) → 파일 크기 감소
        import re
        rx = re.compile(r"(-?\d+\.\d{%d})\d+" % a.digits)
        txt = Path(a.out).read_text(encoding="latin-1")
        Path(a.out).write_text(rx.sub(lambda mm: mm.group(1), txt), encoding="latin-1")   # rev3.3: 옛 치환 문자열이 제어문자(0x01)로 깨져 숫자를 지웠음
    size = os.path.getsize(a.out) / 1e6 if ok else None
    rep = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "out": a.out, "size_mb": round(size, 1) if size else None, "limit_mb": a.limit_mb,
           "simplify_tol_mm": a.tol, "n_items": len(rows), "t_s": round(time.time() - t0, 1), "rows": rows,
           "note": "보기용. B-스플라인 줄인 파트 (편차 tol3d) · 삼각형 면 껍질 (mode simplified) 은 치수·가공에 쓰지 말 것"}
    (OUT / "assembly_lite_report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{a.out}: {rep['size_mb']} MB, {len(rows)} 항목, 단순화 {sum(r['mode'] == 'simplified' for r in rows)}, {rep['t_s']} s")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
