"""parts_fuselage.py — rev3 동체 모듈 실행 (build_all.py 가 부름)

    python parts_fuselage.py            # 만들고 검사하고 cl.OUT_DIR (CAD_OUT 환경변수) 의 stl/step/manifest 에 내보냄
    python parts_fuselage.py --no-export   # 만들고 검사만
    from parts_fuselage import build; parts, refs, oml, info = build()

모듈:
  parts_fus_shell.py     외형 Oml (목업 RootFillet 방식 단면 닫기) · 메시 커널 · 외피 조각 (코 1·2, 합친 중앙 조각, 꼬리) · 겹침 이음 · 이음판
  parts_fus_hatch.py     해치 (나사 4, 자석 없음) · 방화벽 (AT3520 시판 마운트, 패턴 [확인 필요 B9])
  parts_fus_internal.py  배터리 받침 (코 조각 일체) · 착륙장치 인서트 보스 + 반 격벽 · 전자장비 판
출력: out/fus_rev3_check.json (검사 · OML 돌출 · 무게 · 예산), out/img/fus_rev3_*.png

rev3.8 (2026-10-11, 동체 담당 — 계획서 design/cad/REV3_8_PLAN.md 2-B · 2-C, fus_common.BOND = True 일 때만. False 면 rev3.7a 그대로):
  * 접착 이음 (CR-B1): x 207 U 커플러 링 → 접착 U 띠 fus_bond_band_x207, x 414 · 651 → 포드 단면 슬리브 + 뿌리 깃 (렌즈 구간 제외).
    이음 나사 24 · 인서트 24 · 혀 · 패드 없음. 접착 이음 표 = info["bond"] (fus_rev3_check.json).
  * 넓은 해치 A·B (CR-H1) + 둘레 턱 · 세움턱 · 기수/뒤 지붕 덧판 + 구입 토글 걸쇠 2 (CR-H2, 나사 M3×8 8 + 인서트 8) — 해치 나사 4 없음.
  * 전자장비 칸 (CR-E1): FC 판 없음 → 코 2 에 폰 홀스터 · STM32 보드 · 수신기 · 푸셔 ESC 받침 (일체, 나사 없음).

rev3.2 (2026-10-06): 기본 커널 = NURBS (parts_fus_shell 머리말). `--mesh` (또는 FUS_KERNEL=mesh) = rev3.1 메시 커널.
  NURBS 에서 p.shape = OCC BRep (겉면 B-spline), p.m = 검사용 닫힌 메시 (= STL 삼각형, _check_mesh).
  rev3.2 리뷰 반영 (2026-10-06, reviews/rev3_2_fus_nurbs_review.md D1·D3·D5·D6):
  * STL = 절대 처짐 0.01 mm / 0.2 rad + ForceFaceDeflection (mesh_abs). cadlib.export_stl (build123d '상대' 처짐) 은 이 프로세스에서만
    _export_stl_abs 로 바꿔 끼움. 내보낸 삼각형으로 STL 점검 (stl_check / _stl_eval): 비다양체·열린 모서리 0, 곡면 오차 ≤ 0.05 mm,
    |STL 부피 − BRep 부피| ≤ 0.5 % → 못 넘으면 BAD. BRep 모서리 허용 오차 (edge_tols) 는 참고로 기록.
  * 부피·부피 중심 = 절대 처짐 메시 두 개 (0.01 · 0.02) Richardson 외삽 (mesh_props) — OCC 적분 쓰지 않음.
rev3 수정 (2026-10-05, 리뷰 rev3_fus_review.md D1~D10):
  * 외피 조각·해치·방화벽 = manifold3d 메시 불리언 (늘 닫힌 2-다양체) → MESH_TOL 로 줄여 평면 삼각형 BRep 솔리드 → export_part.
    (매끈한 BRep 로프트 + OCC 불리언은 조각마다 수십~수백 초, 결과가 자주 무효 — D1·D3·C9)
  * 무게: 부피 = BRepGProp eps 적분 (AccSolid). build123d 기본 .volume 은 로프트에서 9~18 % 틀렸음. fill 은 슬라이서 채움 뜻 그대로 (D2).
    light 파트 (방화벽·FC 판) = LIGHT_RULES block (벽 1.05 + 채움 6.81 %) + 100 % modifier (rev3.3 리뷰 D1: out/stl/<파트>__mod100.stl 내보냄,
    manifest est_mass_g 에 포함 — min(겹친 부피, 부피 − 벽 몫) · (1 − 채움), cadlib.gyroid_mass 와 같은 식).
  * 검사 = 메시 기준 (솔리드 수, 열린 모서리, 인서트 벽, 구멍, OML 돌출 x 0.2 간격·허용 0.3, 겹침).
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

CAD_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(CAD_DIR))

import geom  # noqa: E402
from build123d import Compound, Solid, Vector  # noqa: E402
import cadlib as cl  # noqa: E402
import fus_common as fc  # noqa: E402
import iface_wing_fus as IF  # noqa: E402
import parts_fus_hatch  # noqa: E402
import parts_fus_internal  # noqa: E402
import parts_fus_shell as SH  # noqa: E402

ORIENT = {"fus_nose_1": fc.NOSE_UP, "fus_nose_2": fc.NOSE_DOWN, "fus_centre": fc.NOSE_UP, "fus_tail": fc.NOSE_UP}
PRINT_NOTE = {"fus_nose_1": "뒤 분할면을 베드에 (코가 위) — 서포트 없음 (달걀 코 끝 Ø≈0 꼭지는 위)",
              "fus_nose_2": "앞 분할면을 베드에 (뒤끝 혀가 위)",
              "fus_centre": "시위 방향 = 출력 Z (앞 분할면 위, 뒤 분할면을 베드에) — 날개 뿌리가 옆으로 수평, 서포트 없음",
              "fus_tail": "뒤 끝(방화벽 쪽)을 베드에, 앞끝 혀가 위"}
RHO = 1.24
NOSE_MIN_X = 0.06       # oml_check 코 끝 비교 x 하한 (NOSE_X0 0.05 마개 바로 뒤)


class AccSolid(Solid):
    """build123d Solid 와 같고 .volume 만 정확한 적분 (BRepGProp eps 1e-4).
    build123d 기본 .volume (eps 없음) 은 매끈한 로프트에서 9~18 % 틀림 (2026-10-05 시험: OML 14.48 → 정확 13.28 dm³ = 메시).
    cadlib.export_part 가 part.volume 으로 무게를 내므로 fill 에 보정 계수를 넣지 않고 부피 자체를 바로잡는다 (리뷰 D2).
    → 통합 담당 요청: cadlib 부피 계산을 eps 적분으로 (모든 모듈 로프트 파트에 해당)."""

    @property
    def volume(self):
        return acc_volume(self)


_VOL = {}


def acc_volume(shape, eps=1e-4):
    """부피 mm³.
    메시 커널 (평면 BRep): BRepGProp eps 적분 (rev3.1 과 같음).
    NURBS: mesh_props — 절대 처짐 BRepMesh (ForceFaceDeflection) 두 개 (STL_TOL · 2·STL_TOL) 의 부호 부피를 Richardson 외삽 (모양마다 한 번, 캐시).
      얇은 외피 + 큰 B-spline 면에서 OCC 적분이 틀림 (2026-10-06, 합친 중앙 조각): eps 1e-4 → 55 914, eps 1e-3 → 57 029,
      GK 1e-4 → 123 069 ~ 127 142 (실행마다 다름). 리뷰 rev3_2 D2·D3.
      절대 처짐 메시 수렴 (합친 중앙 조각, 2026-10-06 fix): (0.02, 0.3) 127 249 · (0.01, 0.2) 127 302 · (0.005, 0.5) 127 331 ·
      (0.003, 0.3) 127 343 mm³ → mesh_props 의 Richardson 외삽 (0.01 · 0.02) 127 355."""
    return mesh_props(shape)[0]


_PROPS = {}


def mesh_props(shape):
    """(부피 mm³, 부피 중심 (x, y, z) mm). 캐시.
    NURBS: 절대 처짐 메시 두 개 (STL_TOL, 2·STL_TOL) 의 부호 부피 · 1차 모멘트를 Richardson 외삽.
    메시 커널: BRepGProp eps 1e-4 (평면 삼각형 BRep 에서는 정확)."""
    key = hash(shape.wrapped)
    if key in _PROPS:
        return _PROPS[key]
    if not SH.is_nurbs():
        from OCP.BRepGProp import BRepGProp
        from OCP.GProp import GProp_GProps
        p = GProp_GProps()
        BRepGProp.VolumeProperties_s(shape.wrapped, p, 1e-4, False)
        c = p.CentreOfMass()
        r = (float(p.Mass()), (round(c.X(), 2), round(c.Y(), 2), round(c.Z(), 2)))
    else:
        # Richardson 외삽: 메시 부피 오차는 처짐 d 에 거의 비례 → V ≈ 2·V(d) − V(2d).
        # V(d) = STL 삼각형 (STL_TOL / STL_ANG — 이미 있으면 그대로), V(2d) = 복사본을 (2·STL_TOL, VOL_ANG2) 로.
        # 합친 중앙 조각: V(0.02) 127 249 · V(0.01) 127 302 → 127 355; 직접 고운 메시 0.005 → 127 331, 0.003 → 127 343 (차 ≤ 0.01 %).
        # 0.005 직접 메시 (파트 합 약 70 s) 대신 약 10 s.
        from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
        if not _has_mesh(shape.wrapped):
            mesh_abs(shape.wrapped, STL_TOL, STL_ANG)
        v1, c1 = _vol_cg(_stl_tris(shape.wrapped))
        cp = BRepBuilderAPI_Copy(shape.wrapped, True, False).Shape()   # 복사본 (삼각형 없이) — 원본의 STL 삼각형을 건드리지 않음
        mesh_abs(cp, 2 * STL_TOL, VOL_ANG2, clean=False)
        v2, c2 = _vol_cg(_stl_tris(cp))
        v = 2 * v1 - v2
        c = tuple(round((2 * v1 * a - v2 * b) / v, 2) for a, b in zip(c1, c2))
        r = (v, c)
    _PROPS[key] = r
    return r


STL_FULL_AT_BUILD = True        # main(): 내보낼 때는 False (내보낸 삼각형으로 점검)
VOL_ANG2 = 0.3                  # 부피 외삽용 거친 메시 각도 (처짐 2·STL_TOL)
STL_TOL, STL_ANG = 0.01, 0.2    # NURBS STL 절대 처짐 + ForceFaceDeflection. 리뷰 rev3_2 D1: build123d export_stl 은 '상대' 처짐이라
                                # 큰 B-spline 면에서 오차 1.15 mm (삼각형 변 95~207 mm). 절대 0.01 만으로는 면 처짐이 모서리 쪽 값으로
                                # 커져 1.5 mm → ForceFaceDeflection 으로 면 처짐을 강제하면 실제 오차 ≤ 0.04 mm (2026-10-06 fix)
STL_MAX_DEV = 0.05              # STL 문턱: 삼각형 점 → 곡면 거리 (mm)
STL_MAX_DVOL = 0.005            # STL 문턱: |STL 부피 − BRep 부피| / BRep 부피
STL_RETRY = ((0.008, 0.2), (0.009, 0.2), (0.007, 0.2), (0.006, 0.2), (0.002, 0.2))   # 문턱을 못 넘으면 차례로 다시 메시 (rev3.3, 문턱 그대로). BRepMesh 결과가 처짐값에 들쭉날쭉 (nose_2: 0.01·0.005·0.003 실패, 0.008·0.002 통과)


def mesh_abs(wrapped, tol, ang, clean=True):
    """절대 처짐 BRepMesh (ForceFaceDeflection — 면 처짐을 모서리 처짐으로 키우지 않음). wrapped = TopoDS_Shape.
    clean=False 면 이미 있는 (같거나 더 고운) 삼각형은 OCC 가 그대로 둠."""
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRepTools import BRepTools
    from OCP.IMeshTools import IMeshTools_Parameters
    if clean:
        BRepTools.Clean_s(wrapped)
    P = IMeshTools_Parameters()
    P.Deflection, P.Angle, P.Relative, P.InParallel = tol, ang, False, True
    P.ForceFaceDeflection = True
    BRepMesh_IncrementalMesh(wrapped, P)


def _has_mesh(wrapped):
    """모든 면에 삼각형이 있는지"""
    from OCP.BRep import BRep_Tool
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS
    ex = TopExp_Explorer(wrapped, TopAbs_FACE)
    while ex.More():
        if BRep_Tool.Triangulation_s(TopoDS.Face_s(ex.Current()), TopLoc_Location()) is None:
            return False
        ex.Next()
    return True


def _stl_bytes(wrapped):
    """현재 삼각형 그대로 이진 STL 바이트 (StlAPI_Writer)"""
    import os as _os
    import tempfile
    from OCP.StlAPI import StlAPI_Writer
    fd, fn = tempfile.mkstemp(suffix=".stl")
    _os.close(fd)
    try:
        w = StlAPI_Writer()
        w.ASCIIMode = False
        w.Write(wrapped, fn)
        return open(fn, "rb").read()
    finally:
        _os.remove(fn)


def _stl_tris(wrapped=None, data=None):
    """삼각형 배열 (n, 3, 3) — 이진 STL 바이트에서 (없으면 현재 삼각형으로 만듦)"""
    import struct
    import numpy as np
    data = _stl_bytes(wrapped) if data is None else data
    n = struct.unpack_from("<I", data, 80)[0]
    return np.frombuffer(data, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", 9), ("a", "<u2")]), count=n,
                         offset=84)["v"].reshape(-1, 3, 3).astype(np.float64)


def _vol_cg(v):
    """삼각형 (n,3,3) → (부피, 부피 중심). 부호 부피 합 (작은 틈은 무관)"""
    import numpy as np
    o = v.reshape(-1, 3).mean(axis=0)
    w = v - o
    dv = np.einsum("ij,ij->i", w[:, 0], np.cross(w[:, 1], w[:, 2])) / 6.0
    vol = float(dv.sum())
    c = (w.sum(axis=1) / 4.0 * dv[:, None]).sum(axis=0) / vol + o
    return abs(vol), tuple(round(float(x), 2) for x in c)


def _bad_edges(v):
    """삼각형 (n,3,3) 의 비다양체·열린 모서리 수 (꼭짓점 1e-4 병합)"""
    import numpy as np
    _, inv = np.unique(np.round(v.reshape(-1, 3) * 1e4).astype(np.int64), axis=0, return_inverse=True)
    tri = inv.reshape(-1, 3)
    tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
    e = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1)
    _, cnt = np.unique(e, axis=0, return_counts=True)
    return int((cnt != 2).sum())


def _bspline_eval(bs):
    """Geom_BSplineSurface → 벡터화 계산기 f(uv (n,2)) → (n,3)  (scipy NdBSpline; 주기 곡면은 비주기로 바꾼 복사본)"""
    import numpy as np
    from OCP.Geom import Geom_BSplineSurface
    from scipy.interpolate import NdBSpline
    s = bs.Copy()                   # OCP 는 파생형 (Geom_BSplineSurface) 으로 돌려줌
    if not isinstance(s, Geom_BSplineSurface):
        raise TypeError(type(s))
    if s.IsUPeriodic():
        s.SetUNotPeriodic()
    if s.IsVPeriodic():
        s.SetVNotPeriodic()
    nu, nv = s.NbUPoles(), s.NbVPoles()
    ku, kv = s.UKnotSequence(), s.VKnotSequence()
    tu = np.array([ku.Value(i) for i in range(1, ku.Length() + 1)])
    tv = np.array([kv.Value(i) for i in range(1, kv.Length() + 1)])
    rat = s.IsURational() or s.IsVRational()
    C = np.empty((nu, nv, 4))
    for i in range(1, nu + 1):
        for j in range(1, nv + 1):
            p = s.Pole(i, j)
            w = s.Weight(i, j) if rat else 1.0
            C[i - 1, j - 1] = (p.X() * w, p.Y() * w, p.Z() * w, w)
    nd = NdBSpline((tu, tv), C, (s.UDegree(), s.VDegree()))

    def f(uv):
        r = nd(uv)
        return r[:, :3] / r[:, 3:4]
    return f


_DEV_W = ((1 / 3, 1 / 3, 1 / 3), (.5, .5, 0), (0, .5, .5), (.5, 0, .5), (2 / 3, 1 / 6, 1 / 6), (1 / 6, 2 / 3, 1 / 6), (1 / 6, 1 / 6, 2 / 3))


def mesh_dev(wrapped, thr=0.025):
    """현재 삼각형의 곡면 오차 (mm). 곡면 면마다 (B-spline 은 벡터화, 원통·원뿔 등은 점마다) 삼각형 점 7개
    (무게중심 · 변 가운데 3 · 1/6 점 3) 를 UV 로 보간 → 그 UV 의 곡면 점과 거리 (= 곡면까지 거리의 상한).
    상한이 thr 를 넘는 점만 ShapeAnalysis_Surface 로 실제 거리를 잼 (날개 LE 부리처럼 UV 가 몹시 찌그러진 곳).
    반환 {"max", "face", "at", "n_over" (STL_MAX_DEV 넘는 점 + 삼각형 없는 면 수), "n_tri"}. 평면 면은 오차 0."""
    import numpy as np
    from OCP.BRep import BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_BSplineSurface, GeomAbs_Plane
    from OCP.ShapeAnalysis import ShapeAnalysis_Surface
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS
    from OCP.gp import gp_Pnt, gp_Pnt2d
    W = np.array(_DEV_W)
    cache, out = {}, {"max": 0.0, "face": None, "at": None, "n_over": 0, "n_tri": 0}
    ex = TopExp_Explorer(wrapped, TopAbs_FACE)
    fi = -1
    while ex.More():
        f = TopoDS.Face_s(ex.Current())
        ex.Next()
        fi += 1
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(f, loc)
        if tri is None:
            out["n_over"] += 1          # 삼각형 없는 면 = STL 구멍
            continue
        out["n_tri"] += tri.NbTriangles()
        ad = BRepAdaptor_Surface(f, False)     # 면 위치 적용된 곡면 (BSpline() 도 위치 적용 복사본) ↔ 삼각형 점도 위치 적용
        typ = ad.GetType()
        if typ == GeomAbs_Plane or not tri.HasUVNodes():
            continue
        n, nt = tri.NbNodes(), tri.NbTriangles()
        tr = loc.Transformation()
        P = np.array([(lambda q: (q.X(), q.Y(), q.Z()))(tri.Node(k).Transformed(tr)) for k in range(1, n + 1)])
        UV = np.array([(lambda q: (q.X(), q.Y()))(tri.UVNode(k)) for k in range(1, n + 1)])
        T = np.array([(lambda t: (t.Value(1), t.Value(2), t.Value(3)))(tri.Triangle(k)) for k in range(1, nt + 1)]) - 1
        if typ == GeomAbs_BSplineSurface:
            bs = ad.BSpline()
            p1, pn = bs.Pole(1, 1), bs.Pole(bs.NbUPoles(), bs.NbVPoles())
            key = (bs.NbUPoles(), bs.NbVPoles(), bs.Bounds(), p1.X(), p1.Y(), p1.Z(), pn.X(), pn.Y(), pn.Z())
            ev = cache.get(key)
            if ev is None:
                ev = cache[key] = _bspline_eval(bs)
        else:
            def ev(uv, ad=ad):
                return np.array([(lambda q: (q.X(), q.Y(), q.Z()))(ad.Value(u, v)) for u, v in uv])
        sas = None
        for w in W:
            q = np.einsum("j,ijk->ik", w, P[T])
            uv = np.einsum("j,ijk->ik", w, UV[T])
            d = np.linalg.norm(ev(uv) - q, axis=1)
            lo = np.where(d <= thr, d, -1.0)
            k = int(np.argmax(lo))
            if lo[k] > out["max"]:
                out.update(max=float(lo[k]), face=fi, at=[round(float(x), 1) for x in q[k]], type=str(typ).split("_")[-1])
            sus = np.nonzero(d > thr)[0]
            if len(sus) == 0:
                continue
            # 실제 거리의 상한을 좁힘 (벡터화): 삼각형 UV 상자 (10 % 넓힘) 에 9×9 격자 → 가장 가까운 격자점 둘레로 1/4 씩 줄여 3 단계
            # (마지막 간격 = 상자/128). 격자점은 참 곡면 점이라 결과는 늘 실제 거리의 상한. 그래도 문턱을 넘으면 국소 투영
            # (ShapeAnalysis_Surface). 전역 투영 (Extrema) 은 렌즈 끝·좁은 면에서 엉뚱한 극값을 돌려줘 0.15~0.39 mm 를 잘못 냈음 (2026-10-06).
            lo_uv, hi_uv = UV[T[sus]].min(axis=1), UV[T[sus]].max(axis=1)
            pad = (hi_uv - lo_uv) * 0.1 + 1e-9
            cen, half = (lo_uv + hi_uv) / 2, (hi_uv - lo_uv) / 2 + pad
            t = np.linspace(-1.0, 1.0, 9)
            umin, umax, vmin, vmax = ad.FirstUParameter(), ad.LastUParameter(), ad.FirstVParameter(), ad.LastVParameter()
            Q = q[sus]
            for _lvl in range(3):
                uu = cen[:, 0, None] + half[:, 0, None] * t[None, :]
                vv = cen[:, 1, None] + half[:, 1, None] * t[None, :]
                G = np.stack(np.broadcast_arrays(uu[:, :, None], vv[:, None, :]), axis=-1).reshape(len(sus), -1, 2)
                G[..., 0] = np.clip(G[..., 0], umin, umax)
                G[..., 1] = np.clip(G[..., 1], vmin, vmax)
                Sg = ev(G.reshape(-1, 2)).reshape(G.shape[0], G.shape[1], 3)
                dg = np.linalg.norm(Sg - Q[:, None, :], axis=-1)
                j = dg.argmin(axis=1)
                gmin = dg[np.arange(len(sus)), j]
                cen = G[np.arange(len(sus)), j]
                half = half / 4
            garg_uv = cen
            for i_, k in enumerate(sus):
                g = float(gmin[i_])
                if g > thr:                  # 격자 상한이 thr 를 넘는 점만 국소 투영으로 좁힘 (드묾)
                    if sas is None:
                        sas = ShapeAnalysis_Surface(BRep_Tool.Surface_s(f))
                    sas.NextValueOfUV(gp_Pnt2d(*garg_uv[i_]), gp_Pnt(*q[k]), 1e-5)
                    g = min(g, sas.Gap())
                if g > STL_MAX_DEV:
                    out["n_over"] += 1
                if g > out["max"]:
                    out.update(max=float(g), face=fi, at=[round(float(x), 1) for x in q[k]], type=str(typ).split("_")[-1])
    out["max"] = round(out["max"], 4)
    return out


def _stl_eval(wrapped, v, vol_ref=None, full=True):
    """삼각형 v (n,3,3) (= 쓸 STL) 과 그 삼각형을 가진 형상 wrapped 로 STL 점검 값. full=False 면 모서리만."""
    r = {"n_tri": int(len(v)), "bad_edges": _bad_edges(v),
         "limits": {"dev_mm": STL_MAX_DEV, "dvol": STL_MAX_DVOL, "mesh": [STL_TOL, STL_ANG, "abs", "ForceFaceDeflection"]}}
    if not full:
        return r
    dev = mesh_dev(wrapped)
    vs, _ = _vol_cg(v)
    r.update(dev_max_mm=dev["max"], dev_at=dev["at"], dev_face=[dev["face"], dev.get("type")], dev_n_over=dev["n_over"], vol_stl=round(vs, 1))
    r["edge_tol"] = edge_tols(wrapped)
    if vol_ref:
        stl_ok(r, vol_ref)
    return r


def edge_tols(wrapped, lim=STL_MAX_DEV):
    """BRep 모서리 허용 오차 (불리언 교선 근사 오차). 경계 삼각형은 이 만큼 다듬은 면 밖으로 나갈 수 있음 — mesh_dev (곡면 기준) 가
    보지 못하는 몫이라 따로 기록 (문턱 판정에는 넣지 않음, 보고서 참고). 반환 {"max", "n_over", "at": [(tol, 자리)…]}"""
    from OCP.BRep import BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp
    from OCP.TopTools import TopTools_IndexedMapOfShape
    from OCP.TopoDS import TopoDS
    mp = TopTools_IndexedMapOfShape()
    TopExp.MapShapes_s(wrapped, TopAbs_EDGE, mp)
    rows = []
    for k in range(1, mp.Extent() + 1):
        e = TopoDS.Edge_s(mp.FindKey(k))
        t = BRep_Tool.Tolerance_s(e)
        if t > lim:
            c = BRepAdaptor_Curve(e)
            p = c.Value((c.FirstParameter() + c.LastParameter()) / 2)
            rows.append((round(t, 3), [round(p.X(), 1), round(p.Y(), 1), round(p.Z(), 1)]))
    rows.sort(reverse=True)
    mx = max([BRep_Tool.Tolerance_s(TopoDS.Edge_s(mp.FindKey(k))) for k in range(1, mp.Extent() + 1)] or [0.0])
    return {"max": round(mx, 4), "n_over": len(rows), "at": rows[:12]}


def stl_ok(r, vol_ref):
    """문턱 판정: 모서리 0, 곡면 오차 ≤ STL_MAX_DEV (넘는 점 0), |부피 차| ≤ STL_MAX_DVOL (기준 = acc_volume, 0.01 · 0.02 메시 Richardson 외삽)"""
    dv = (r["vol_stl"] - vol_ref) / vol_ref
    r.update(vol_ref=round(vol_ref, 1), dvol=round(dv, 5))
    r["ok"] = (r["bad_edges"] == 0 and r["dev_max_mm"] <= STL_MAX_DEV and r["dev_n_over"] == 0 and abs(dv) <= STL_MAX_DVOL)
    return r


def stl_check(shape, full=True):
    """내보낼 STL 점검 (리뷰 rev3_2 D1): 절대 처짐 (STL_TOL / STL_ANG, ForceFaceDeflection) 으로 다시 메시 →
    비다양체·열린 모서리 · 곡면 오차 · 부피 차. 삼각형은 shape 에 남음.
    내보낼 때는 _export_stl_abs 가 실제로 쓴 삼각형으로 같은 점검을 다시 하고 그 값이 최종 (export_parts)."""
    mesh_abs(shape.wrapped, STL_TOL, STL_ANG)
    v = _stl_tris(shape.wrapped)
    return _stl_eval(shape.wrapped, v, acc_volume(shape) if full else None, full)


_STL_LOG = {}


def _export_stl_abs(to_export, file_path, tolerance=STL_TOL, angular_tolerance=STL_ANG, ascii_format=False):
    """cadlib.export_stl 대신 (이 모듈 프로세스 안에서만, NURBS): build123d export_stl 은 '상대' 처짐 (리뷰 D1) →
    절대 처짐 + ForceFaceDeflection 메시 (이미 같은 설정 삼각형이 있으면 그대로) 를 쓰고,
    쓴 파일의 삼각형 · 형상의 삼각형으로 STL 점검 (모서리 · 곡면 오차 · 부피) → _STL_LOG[파일] (부피 기준은 export_parts 가 채움)."""
    from pathlib import Path as _P
    from OCP.StlAPI import StlAPI_Writer
    t0 = time.time()
    if not _has_mesh(to_export.wrapped):  # stl_check 가 만든 삼각형 (같은 설정) 을 그대로 씀
        mesh_abs(to_export.wrapped, tolerance, angular_tolerance)
    w = StlAPI_Writer()
    w.ASCIIMode = bool(ascii_format)
    ok = w.Write(to_export.wrapped, str(file_path))
    if ok and not ascii_format:
        r = _stl_eval(to_export.wrapped, _stl_tris(data=_P(file_path).read_bytes()))
        mesh_used = [tolerance, angular_tolerance]
        if not _stl_pass(r):
            # rev3.3: 같은 설정이 B-spline 면 안쪽에 긴 삼각형 (변 ~10 mm, 곡면 오차 0.11) 을 남긴 경우가 있었음 (fus_nose_2 바닥,
            # 배터리 칸이 6 mm 앞으로 옮겨진 뒤). 문턱은 그대로 두고 더 고운 설정으로 다시 메시해 처음 통과하는 것을 씀.
            tried = [dict(r, mesh=mesh_used)]
            for tol2, ang2 in STL_RETRY:
                mesh_abs(to_export.wrapped, tol2, ang2, clean=True)
                ok = w.Write(to_export.wrapped, str(file_path))
                r2 = _stl_eval(to_export.wrapped, _stl_tris(data=_P(file_path).read_bytes()))
                tried.append(dict(r2, mesh=[tol2, ang2]))
                if _stl_pass(r2):
                    r, mesh_used = r2, [tol2, ang2]
                    break
            else:
                best = min(tried, key=lambda q: (q["bad_edges"], q["dev_n_over"], q["dev_max_mm"]))
                tol2, ang2 = best["mesh"]
                if [tol2, ang2] != [STL_RETRY[-1][0], STL_RETRY[-1][1]]:
                    mesh_abs(to_export.wrapped, tol2, ang2, clean=True)
                    ok = w.Write(to_export.wrapped, str(file_path))
                    best = _stl_eval(to_export.wrapped, _stl_tris(data=_P(file_path).read_bytes()))
                r, mesh_used = best, [tol2, ang2]
            r["retry"] = [{"mesh": q["mesh"], "dev_max_mm": q["dev_max_mm"], "dev_n_over": q["dev_n_over"], "bad_edges": q["bad_edges"]} for q in tried]
            r["limits"] = dict(r["limits"], mesh=[*mesh_used, "abs", "ForceFaceDeflection"])
        _STL_LOG[str(_P(file_path))] = r
        _STL_LOG[str(_P(file_path))]["t_s"] = round(time.time() - t0, 1)
    return ok


def _stl_pass(r):
    """문턱 (부피 빼고 — 부피 기준은 export_parts 가 채움): 모서리 0, 곡면 오차 ≤ STL_MAX_DEV, 넘는 점 0"""
    return r["bad_edges"] == 0 and r["dev_max_mm"] <= STL_MAX_DEV and r["dev_n_over"] == 0


def _patch_cadlib_volume():
    """cadlib.acc_volume (eps 적분, 통합 담당 파일) 이 NURBS 동체에서 틀리므로 이 모듈 프로세스 안에서만 acc_volume (메시 부피) 로 바꿈.
    cadlib.export_stl (build123d, 상대 처짐) 도 절대 처짐 _export_stl_abs 로 바꿈 (리뷰 rev3_2 D1).
    → 통합 담당 요청: cadlib.acc_volume · export_stl 의 NURBS 대응 (reviews/rev3_2_fus_nurbs_build.md 7장)."""
    cl.export_stl = _export_stl_abs
    def gk(shape, eps: float = 1e-4) -> float:
        try:
            v = acc_volume(shape, eps)
            if v > 0:
                return v
        except Exception:  # noqa: BLE001
            pass
        return float(shape.volume)
    cl.acc_volume = gk


def _mesh_tris(p):
    import numpy as np
    mesh = p.m.to_mesh64()
    V = np.asarray(mesh.vert_properties)[:, :3].astype(float)
    return V[np.asarray(mesh.tri_verts).astype(np.int64)]


def finish(shells, log=print):
    """조각마다 모아 둔 형상을 한 번에 (rev3.2, 커널 공통 식):
        속' = (속 ∪ 개구부) − 더할 것 (패드·혀·받침·보스·격벽·턱 — 겉면 밖으로 나간 몫은 몸이 자름)
        조각 = (몸 − 속') ∪ 밖으로 나간 것 (분할면 너머 혀) − (혀 자리 + 구멍 + 티어드롭)   (C9)"""
    for name, d in shells.items():
        t0 = time.time()
        cav = d["cav"]
        if d.get("pre"):
            cav = SH.k_add(cav, *d["pre"])
        if d.get("add"):
            cav = SH.k_sub(cav, *(d["add"] if SH.is_nurbs() else [SH.m_of(d["add"])]))
        M = SH.k_sub(d["body"], cav)
        if d.get("add_out"):
            M = SH.k_add(M, *(d["add_out"] if SH.is_nurbs() else [SH.m_of(d["add_out"])]))
        tools = d.get("pre_tools", []) + d.get("tools", []) + SH.teardrop_tools(d["hw"].items, d["up"])
        if tools:
            M = SH.k_sub(M, *(tools if SH.is_nurbs() else [SH.m_of(tools)]))
        d["m"] = M
        d["t_finish"] = round(time.time() - t0, 1)
        log(f"{name}: 해치·내부·방화벽 형상 합침 (더함 {len(SH._flat(d.get('add', [])))}, 밖 {len(SH._flat(d.get('add_out', [])))}, "
            f"도구 {len(tools)}, {d['t_finish']} s)")


def to_brep(name, M, log=print):
    """메시 → (가장 큰 조각, MESH_TOL 로 줄인 메시, 평면 삼각형 BRep)"""
    parts_ = M.decompose()
    if len(parts_) > 1:
        vs = sorted((q.volume() for q in parts_), reverse=True)
        fc.CUT_WARN.append(f"{name}: 메시 조각 {len(vs)}개 → 가장 큰 것 ({vs[0]:.0f}) 만, 버린 것 {sum(vs[1:]):.1f} mm³")
        M = max(parts_, key=lambda q: q.volume())
    import manifold3d as m3
    import numpy as np

    def fresh(Mx):
        """원래 면 관계를 지운 새 메시 — simplify 가 불리언 원래 면(도구 면) 경계를 지키느라 얇은 삼각형을 남기지 않게"""
        mm = Mx.to_mesh64()
        return m3.Manifold(m3.Mesh64(vert_properties=np.asarray(mm.vert_properties)[:, :3].copy(),
                                     tri_verts=np.asarray(mm.tri_verts).astype(np.uint64)))
    Ms = fresh(M)
    for _ in range(6):                     # simplify 는 한 번에 다 줄이지 못함 (얇은 삼각형이 남아 BRep 무효) → 줄지 않을 때까지
        M2 = fresh(Ms.simplify(SH.MESH_TOL))
        if M2.status() != m3.Error.NoError or M2.is_empty():
            break
        done = M2.num_tri() >= Ms.num_tri()
        Ms = M2
        if done:
            break
    B = AccSolid(SH.m2brep(Ms).wrapped)
    return Ms, B


def _one_solid(name, s):
    """불리언 결과 (Solid / Compound) → Solid 하나. 여러 개면 가장 큰 것 + 경고 (메시 to_brep 와 같은 규칙)"""
    sols = s.solids() if hasattr(s, "solids") else [s]
    if len(sols) == 1:
        return sols[0]
    vs = sorted((acc_volume(q) for q in sols), reverse=True)
    fc.CUT_WARN.append(f"{name}: 솔리드 {len(vs)}개 → 가장 큰 것 ({vs[0]:.0f}) 만, 버린 것 {sum(vs[1:]):.1f} mm³")
    return max(sols, key=acc_volume)


def _tess_manifold(shape, tol, ang, q):
    """cadlib.to_manifold 과 같지만 각도 허용·꼭짓점 병합 격자를 고를 수 있음.
    절대 처짐 (mesh_abs, clean=False) — 이미 있는 STL 삼각형 (0.01) 은 OCC 가 그대로 씀 → 검사 메시 = 내보낸 STL 과 같은 삼각형."""
    import manifold3d as m3
    import numpy as np
    if not _has_mesh(shape.wrapped):      # 이미 STL 삼각형 (stl_check) 이 있으면 그대로 — BRepMesh 는 clean=False 여도 각도가 다르면 다시 만듦
        mesh_abs(shape.wrapped, tol, ang, clean=False)
    v = _stl_tris(shape.wrapped).reshape(-1, 3)
    uq, inv = np.unique(np.round(v * q).astype(np.int64), axis=0, return_inverse=True)
    tri = inv.reshape(-1, 3).astype(np.uint32)
    tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
    mm = m3.Mesh(vert_properties=(uq / q).astype(np.float32), tri_verts=tri)
    M = m3.Manifold(mm)
    if M.status() != m3.Error.NoError:
        mm.merge()                       # 열린 모서리 양쪽 꼭짓점을 허용 오차 안에서 합침 (BRepMesh 작은 면 경계 어긋남)
        M = m3.Manifold(mm)
    return None if (M.status() != m3.Error.NoError or M.is_empty()) else M


def _unify(shape):
    from build123d import Compound
    from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
    u = ShapeUpgrade_UnifySameDomain(shape.wrapped, True, True, False)
    u.Build()
    return Compound(u.Shape())


def _check_mesh(name, shape):
    """NURBS BRep → 검사·그림용 닫힌 메시 (BRepMesh 0.03 / 0.2 rad). 닫히지 않으면 병합 격자 1e-3 → 허용 오차 0.06"""
    import os as _os
    if _os.environ.get("FUS_DUMP"):
        from OCP.BRepTools import BRepTools
        _os.makedirs(_os.environ["FUS_DUMP"], exist_ok=True)
        BRepTools.Write_s(shape.wrapped, _os.path.join(_os.environ["FUS_DUMP"], name + ".brep"))
    for tol, ang, q in ((0.03, 0.2, 1e4), (0.03, 0.2, 1e3), (0.06, 0.3, 1e3), (0.1, 0.5, 1e3)):
        M = _tess_manifold(shape, tol, ang, q)     # 이미 STL_TOL 삼각형이 있으면 그대로 씀 (BRepMesh 는 거칠게 다시 만들지 않음)
        if M is not None:
            return M
    raise RuntimeError(f"{name}: 검사용 메시가 닫히지 않음")


def build(g=None, verbose=True):
    g = g or geom.load()
    t0 = time.time()

    def log(m):
        if verbose:
            print(f"  [{time.time() - t0:6.1f}s] {m}", flush=True)
    oml = SH.Oml(g)
    shells, joiners = SH.build_shells(g, oml, log=log)
    if SH.bond_on():     # rev3.8 (fus_common.BOND): 넓은 해치 A·B + 걸쇠 (CR-H1·H2) — 접착 띠 윗끝·매끈한 받는 외피에 기댐 (계획서 3b 순서 C → B)
        hatches, hinfo = parts_fus_hatch.build_hatch38(g, oml, shells, log=log)
    else:
        hatch, hinfo = parts_fus_hatch.build_hatch(g, oml, shells, log=log)
        hatches = [hatch]
    fwp = parts_fus_hatch.build_firewall(g, oml, shells, log=log)
    fcp, binfo = parts_fus_internal.add_internal(g, oml, shells, log=log)
    finish(shells, log)
    parts = {}
    nurbs = SH.is_nurbs()
    kern = ({"kernel": "nurbs (OCC B-spline 곡면 + OCC 불리언)", "sections": len(oml.grid()), "points": SH.NURBS_NS,
             "poles_u": SH.NURBS_NP, "v": "PCHIP C1 (겹 매듭 2)", "fuzzy": SH.FUZZY}
            if nurbs else {"kernel": "manifold3d", "tol": SH.MESH_TOL, "sections": len(oml.grid()), "points": SH.N_SEC})
    meta_common = {"rev": "3.2" if nurbs else 3, "geom": Path(g.path).name if getattr(g, "path", None) else None, "T": oml.T,
                   "fillet": {"r_mid_c": 0.13, "r_end_c": 0.05, "le_ext_c": 0.22, "te_ext_c": 0.12, "src": "iface_fillet.py"},
                   "mesh": kern}
    for name, d in shells.items():
        meta = {**meta_common, "x_range": [round(v, 2) for v in d["x"]], "notes": d["notes"], "print": PRINT_NOTE[name],
                "t_finish_s": d.get("t_finish")}
        if name == "fus_centre":
            meta["joint"] = IF.summary(g)
        p = fc.Part(name, None, "PLA", "shell", ORIENT[name], d["hw"], inserts=d["ins"], meta=meta)
        p.m = d["m"]
        if nurbs:
            p.shape, p.m = p.m, None
        parts[name] = p
    for p in (*joiners, *hatches, fwp, *([fcp] if fcp is not None else [])):
        if nurbs or isinstance(p.shape, Solid):
            p.m = None if nurbs else SH.m_of(p.shape, 0.005)
        else:
            p.m, p.shape = p.shape, None
        parts[p.name] = p
    for n, p in parts.items():
        if nurbs:
            p.shape = AccSolid(_one_solid(n, p.shape).wrapped)
            # rev3.8 (2026-10-13): 면마다 쓰는 UV 구간만 남긴 곡면으로 (형상 그대로) — 해치 STEP 0.7·1.5 GB → 수십 MB, Fusion 삼각형 문제 원인
            p.shape, p.meta["trim_faces"] = SH.trim_face_surfaces(p.shape, n, log)
            p.stl = stl_check(p.shape, full=STL_FULL_AT_BUILD)
            if p.stl["bad_edges"]:           # 불리언이 남긴 넓이 0 조각 면 → BRepMesh 실패 → 같은 곡면 면 합치기
                u = _unify(p.shape)
                if u.is_valid and len(u.solids()) == 1:
                    p.shape = AccSolid(u.solids()[0].wrapped)
                    p.stl = stl_check(p.shape, full=STL_FULL_AT_BUILD)
                    log(f"{n}: STL 비다양체 모서리 → UnifySameDomain")
            p.stl_bad = p.stl["bad_edges"]
            if "ok" in p.stl:
                log(f"{n}: STL 점검 삼각형 {p.stl['n_tri']} · 곡면 오차 최대 {p.stl['dev_max_mm']} mm · 부피 차 {p.stl['dvol'] * 100:+.3f} % · "
                    f"모서리 {p.stl['bad_edges']} → {'OK' if p.stl['ok'] else 'BAD'} (최대 자리 {p.stl['dev_at']} {p.stl['dev_face']})")
            p.m = _check_mesh(n, p.shape)
        elif p.shape is None:
            p.m, p.shape = to_brep(n, p.m, log)
        else:
            p.shape = AccSolid(p.shape.wrapped)
    log("NURBS BRep (검사용 메시 = BRepMesh 0.03)" if nurbs else "메시 → BRep (평면 삼각형)")
    info = {"kernel": SH.KERNEL, "rev38": SH.bond_on(), "hatch": hinfo, "battery": binfo, "t_build_s": round(time.time() - t0, 1), "grid_n": len(oml.grid()),
            "refined": getattr(oml, "n_refined", 0), "op_warn": list(SH.OP_LOG),
            "loft_s": {str(k[1]): v for k, v in oml._cache.items() if isinstance(k, tuple) and k[0] == "t"}}
    if SH.bond_on():
        info["bond"] = SH.bond_table(oml, g)
    log(f"빌드 끝 ({len(parts)} 파트)")
    return parts, {}, oml, info


def _mod_solids(p):
    """light 파트의 modifier 100 % 솔리드 (build123d 형상만; 메시 커널의 manifold 는 거름)"""
    return [q for q in (getattr(p, "modifiers", None) or []) if q is not None and hasattr(q, "wrapped")]


def mod_overlap(p):
    """modifier 솔리드 ∩ 파트 부피 mm³ (캐시). 솔리드가 없으면 meta modifier_100 의 *_mm3 합 (메시 커널 예비)."""
    if getattr(p, "_mod_v", None) is not None:
        return p._mod_v
    mods = _mod_solids(p)
    v = None
    if mods:
        try:
            mc = mods[0] if len(mods) == 1 else Compound(children=mods)
            v = abs(float(acc_volume(p.shape & mc)))
        except Exception as e:  # noqa: BLE001
            print(f"[경고] {p.name}: modifier 겹친 부피 실패 {e} → meta 합", file=sys.stderr)
    if v is None:
        v = sum(x for k, x in (p.meta.get("modifier_100") or {}).items() if k.endswith("_mm3"))
    p._mod_v = v
    return v


def light_mass_mod(p):
    """light 파트 무게 g = cadlib.light_mass (벽 + 채움) + modifier 100 % 몫.
       modifier 몫 = min(겹친 부피, 부피 − 벽 몫) · (1 − 채움) — cadlib.gyroid_mass 의 modifier 식과 같음 (벽 몫과 겹쳐 두 번 세지 않음, 리뷰 rev3.3 D2).
       → (g, 무게에 넣은 modifier 부피 mm³, 겹친 부피 mm³). export_parts 가 같은 값을 export_part(modifier_mm3=) 로 넘김 → manifest 와 같음."""
    lr = p.meta.get("light", {})
    wall, inf = lr.get("wall", 1.2), (p.fill if p.fill is not None else lr.get("infill", 0.15))
    vb, area = acc_volume(p.shape), float(p.shape.area)
    shell = min(vb, area * wall)
    ov = mod_overlap(p)
    mod_eff = max(0.0, min(ov, vb - shell))
    g = cl.light_mass(p.shape, wall, inf, RHO) + mod_eff * (1.0 - inf) * RHO / 1000
    return g, mod_eff, ov


def mass_fix(parts):
    """무게 (g) = manifest est_mass_g 와 같은 식: shell = 부피 × ρ, light = light_mass_mod (벽 + 채움 + modifier 100 %, 리뷰 rev3.3 D1·D2)."""
    out = {}
    for n, p in parts.items():
        vb = p.shape.volume
        vm, am = p.m.volume(), p.m.surface_area()
        if p.construction == "light":
            gm, mod_eff, ov = light_mass_mod(p)
            p.meta["mass_with_modifier_g"] = round(gm, 1)
            p.meta["modifier_100"]["overlap_mm3"] = round(ov, 1)
            p.meta["modifier_100"]["counted_mm3"] = round(mod_eff, 1)
            p.meta["modifier_100"]["full_solid_g"] = round(acc_volume(p.shape) * RHO / 1000, 1)
            mass = gm
            if gm > p.meta["modifier_100"]["full_solid_g"] + 0.05:      # 리뷰 D2: 꽉 찬 무게보다 클 수 없음
                print(f"[경고] {n}: light 무게 {gm:.1f} g > 꽉 찬 {p.meta['modifier_100']['full_solid_g']} g", file=sys.stderr)
        else:
            mass = vb * RHO / 1000
        p.meta["mass_basis"] = {"vol_mm3": round(vb, 1), "mesh_vol_mm3": round(vm, 1), "area_mm2": round(am, 1),
                                "cg_mm": list(mesh_props(p.shape)[1]),
                                "note": ("부피 · 부피 중심 = 절대 처짐 메시 (0.01 · 0.02 mm, Richardson 외삽) 부호 부피 · 1차 모멘트 (OCC 적분은 NURBS 얇은 외피에서 틀림, 리뷰 rev3_2 D2)"
                                         if SH.is_nurbs() else "부피 = BRepGProp eps 1e-4 적분 (AccSolid) = 메시 부피")
                                        + ". light = 벽 + 채움 + modifier 100 % (min(겹친 부피, 부피 − 벽 몫) · (1 − 채움), cadlib.gyroid_mass 식)"}
        out[n] = round(mass, 1)
    return out


def _wall_pts(pos, d, depth=cl.INSERT_DEPTH, wall=cl.INSERT_WALL, n=12):
    """cadlib.insert_wall_ok 와 같은 점 (반지름 2.1 + wall − 0.05, 깊이 3곳)"""
    pl = cl._plane(pos, d)
    R = cl.INSERT_D / 2 + wall - 0.05
    out = []
    for zz in (-cl.INSERT_CHAMFER - 0.3, -depth / 2, -depth + 0.3):
        for i in range(n):
            a = 2 * math.pi * i / n
            q = pl.from_local_coords(Vector(R * math.cos(a), R * math.sin(a), zz))
            out.append((q.X, q.Y, q.Z))
    return out


def check(parts):
    """fus_common.check 와 같은 항목을 메시로 (평면 삼각형 BRep 의 is_inside 는 점당 0.6 s 라 느림)"""
    rep = {}
    for n, p in parts.items():
        s = p.shape
        r = {"solids": len(p.m.decompose()), "valid": bool(s.is_valid), "volume": round(s.volume, 1),
             "brep_solids": len(s.solids()), "face_types": SH.face_types(s), "stl_bad_edges": getattr(p, "stl_bad", None),
             "stl": getattr(p, "stl", None)}
        slack, rz, dd = fc.best_rz(s, p.orient)
        r.update(fits=slack >= 0, rz=rz, dims=[round(v, 1) for v in dd], slack=round(slack, 1))
        if getattr(p, "stl", None) is not None:      # NURBS: 내보낼 STL 삼각형 그대로 (fc._closed_mesh 의 상대 처짐 다시 메시는 작은 면 삼각형을 바꿈)
            bad = p.stl["bad_edges"]
        else:
            bad, ne = fc._closed_mesh(s)
        r["open_edges"] = bad
        wall_bad = []
        for pos, dr in p.inserts:
            if not all(SH.m_points_inside(p.m, _wall_pts(pos, dr))):
                wall_bad.append([round(v, 1) for v in pos])
        r["inserts_wall_ok"] = (not wall_bad) if p.inserts else None
        r["inserts_bad"] = wall_bad or None
        qs, miss = [], []
        for it in p.hw.items:
            if it["kind"] in ("insert", "screw", "bore"):
                dv = Vector(*it["dir"])
                q = Vector(*it["pos"]) + dv * (1.2 if it["kind"] == "screw" else 3.0)
                qs.append(((q.X, q.Y, q.Z), it["pos"]))
        if qs:
            ins = SH.m_points_inside(p.m, [q for q, _ in qs])
            miss = [pp for (q, pp), i in zip(qs, ins) if i]
        r["holes_ok"] = not miss
        r["holes_missing"] = miss
        r["ok"] = (r["solids"] == 1 and r["brep_solids"] == 1 and r["valid"] and r["fits"] and bad == 0 and not r["stl_bad_edges"]
                   and (r["stl"] is None or r["stl"].get("ok", True))
                   and r["inserts_wall_ok"] is not False and not miss)
        rep[n] = r
    return rep


def export_parts(parts, rep):
    """fus_common.export_all 과 같지만 light 파트의 벽 두께(meta light.wall)를 넘김 (export_all 은 wall 을 안 넘겨 기본 0.5)"""
    import json as _json
    m = _json.loads(cl.MANIFEST.read_text(encoding="utf-8")) if cl.MANIFEST.exists() else {"parts": {}}
    for k in [k for k in m.get("parts", {}) if k.startswith("fus_")] + [k for k in m.get("refs", {}) if k.startswith("fus_")]:
        cl.remove_from_manifest(k)
    out = {}
    for n, p in parts.items():
        r = rep[n]
        meta = dict(p.meta)
        meta["check"] = {k: r[k] for k in ("solids", "valid", "open_edges", "stl_bad_edges", "stl", "face_types", "inserts_wall_ok",
                                           "holes_ok", "dims", "slack")}
        wall = (p.meta.get("light") or {}).get("wall", 0.5)
        kw = {"stl_tol": STL_TOL, "stl_ang": STL_ANG} if SH.is_nurbs() else {}
        if p.construction == "light":      # rev3.3 리뷰 D1: modifier 100 % → __mod100.stl + manifest 무게 (mass_fix 와 같은 값)
            mods = _mod_solids(p)
            kw.update(modifiers=mods or None, modifier_mm3=light_mass_mod(p)[1])
        out[n] = cl.export_part(p.shape, n, p.material, orientation=p.orient, rz=r["rz"], construction=p.construction,
                                fill=p.fill, wall=wall, hw=p.hw, meta=meta, **kw)
        if p.construction == "light":
            em, fm = out[n]["est_mass_g"], round(light_mass_mod(p)[0], 1)
            if abs(em - fm) > 0.15 or (_mod_solids(p) and not out[n].get("modifier_stl")):
                print(f"[경고] {n}: manifest {em} g ↔ mass_fix {fm} g, modifier_stl {out[n].get('modifier_stl')}", file=sys.stderr)
                r["ok"] = False
        st = _STL_LOG.get(str(cl.STL_DIR / f"{n}.stl"))
        if r.get("stl") is not None and st is not None:      # 최종 STL 점검 = 실제로 쓴 삼각형 (리뷰 D1)
            stl_ok(st, acc_volume(p.shape))
            st["edge_tol"] = edge_tols(p.shape.wrapped)      # 기체 좌표로
            st["dev_at_frame"] = "STL (출력 방향) 좌표"
            st["build_n_tri"] = r["stl"]["n_tri"]
            r["stl"] = st
            r["stl_bad_edges"] = st["bad_edges"]
            r["ok"] = r["ok"] and st["ok"] and st["bad_edges"] == 0
    return out


def oml_check(parts, oml, g, tol=0.3):
    """이론 외형(단면 + 합친 조각은 날개 뿌리) 밖으로 tol 넘게 나간 메시 꼭짓점 (x 0.2 간격 단면과 비교)"""
    import numpy as np
    from shapely.geometry import Point
    from shapely.geometry import box as sbox
    from shapely.geometry import Polygon
    up, lo = g.wing_surf(0.0)
    wpoly = Polygon(g.wing_section_xz(0.0)).buffer(0)
    SF = IF.STUB_FACE_Y
    out = {}
    for n, p in parts.items():
        mesh = p.m.to_mesh64()
        V = np.unique(np.round(np.asarray(mesh.vert_properties)[:, :3], 2), axis=0)
        bad, worst, at = 0, 0.0, None
        polys = {}
        for x, y, z in V[:: max(1, len(V) // 12000)]:
            if n == "fus_centre" and abs(y) > SF + 0.3:
                continue                                           # 혀 (중앙날개 C 속)
            if n == "fus_centre" and abs(y) <= SF + 0.2 and wpoly.distance(Point(x, z)) <= tol:
                continue                                           # 날개 뿌리 겉형 (xz 익형 단면) 안 — 그 점의 x 에서 바로 비교
            xk = round(min(max(x, 0.6), oml.L) * 5) / 5
            if x < 5.0:                    # 달걀 코 끝 (단면 크기 ~ √x): 0.2 반올림이 0.5 mm 넘게 틀림 → 그 x 그대로
                xk = round(min(max(x, NOSE_MIN_X), oml.L), 3)
            if xk not in polys:
                P = oml.section(xk)
                if n == "fus_centre" and oml.xw0 <= xk <= oml.xw1:
                    P = P.union(sbox(-SF - 0.2, lo(xk), SF + 0.2, up(xk)))
                polys[xk] = P
            d = polys[xk].exterior.distance(Point(y, z)) if not polys[xk].contains(Point(y, z)) else 0.0
            if d > tol:
                bad += 1
                if d > worst:
                    worst, at = d, [round(x, 1), round(y, 1), round(z, 1)]
        out[n] = {"n_out": bad, "max_mm": round(worst, 2), "at": at}
    return out


def interference(parts):
    """서로 닿는 파트 쌍의 겹침 부피 (메시)"""
    names = list(parts)
    res = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            A, B = parts[a].m.bounding_box(), parts[b].m.bounding_box()
            if A[3] < B[0] or B[3] < A[0] or A[4] < B[1] or B[4] < A[1] or A[5] < B[2] or B[5] < A[2]:
                continue
            I = parts[a].m ^ parts[b].m
            v = I.volume()
            ar = I.surface_area()
            t = 2 * v / ar if ar > 0 else 0.0
            if v > 1.0:
                res[f"{a} × {b}"] = {"mm3": round(v, 1), "thick": round(t, 3)}
    return res


def render(parts, out_dir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    col = {"fus_nose_1": "#60a5fa", "fus_nose_2": "#93c5fd", "fus_centre": "#f59e0b", "fus_tail": "#60a5fa", "fus_hatch": "#10b981",
           "fus_firewall": "#ef4444", "fus_fc_plate": "#a855f7", "fus_hatch_A": "#10b981", "fus_hatch_B": "#34d399", "fus_bond_band_x207": "#a855f7"}
    if SH.is_nurbs():       # 검사 메시는 STL 삼각형 (0.01 mm, 조각당 최대 116 만) → 그림용으로만 0.05 mm 로 줄임 (그림 시간)
        from types import SimpleNamespace
        tris = {n: _mesh_tris(SimpleNamespace(m=p.m.simplify(0.05))) for n, p in parts.items()}
    else:
        tris = {n: _mesh_tris(p) for n, p in parts.items()}
    files = []
    for tag, views, expl in (("iso", ((24, -55), (24, 125)), 0.0), ("exploded", ((22, -60),), 1.0), ("side_top", ((0, -90), (90, -90)), 0.0)):
        fig = plt.figure(figsize=(7.5 * len(views), 6.5))
        for i, (el, az) in enumerate(views):
            ax = fig.add_subplot(1, len(views), i + 1, projection="3d")
            for n, t in tris.items():
                if not len(t):
                    continue
                dz = 0.0
                if expl:
                    dz = {"fus_hatch": 90.0, "fus_hatch_A": 90.0, "fus_hatch_B": 110.0, "fus_fc_plate": -40.0, "fus_firewall": 0.0}.get(n, 0.0)
                    dx = {"fus_nose_1": -60, "fus_nose_2": -30, "fus_tail": 40, "fus_firewall": 90}.get(n, 0)
                    t = t + np.array([dx, 0, dz])
                nrm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
                nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
                e, a = np.radians(el), np.radians(az)
                vd = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
                base = np.array(matplotlib.colors.to_rgb(col.get(n, "#9ca3af")))
                sh = 0.35 + 0.65 * np.abs(nrm @ vd)
                ax.add_collection3d(Poly3DCollection(t, facecolors=np.clip(np.outer(sh, base), 0, 1), edgecolor="none"))
            ax.set_xlim(-80, 880); ax.set_ylim(-480, 480); ax.set_zlim(-480, 480)
            ax.set_box_aspect((1, 1, 1)); ax.view_init(el, az); ax.set_axis_off()
        fig.suptitle(f"rev3 동체 ({tag}) — 코 1·2 파랑, 합친 중앙 조각 주황, 해치 초록, 방화벽 빨강, FC 판 보라", fontsize=10)
        fig.tight_layout()
        fn = out_dir / f"fus_rev3_{tag}.png"
        fig.savefig(fn, dpi=95)
        plt.close(fig)
        files.append(str(fn))
    return files


def main():
    kw = fc.cli_kw()
    if "--mesh" in sys.argv:
        SH.set_kernel("mesh")
    if SH.is_nurbs():
        _patch_cadlib_volume()
    g = geom.load(**kw)
    t0 = time.time()
    print(f"동체 rev3 빌드 ({SH.KERNEL}): b={g.b}, L={g.fus.L}, 분할 {[round(c, 1) for c in IF.fus_cuts(g)]}", flush=True)
    export = "--no-export" not in sys.argv
    globals()["STL_FULL_AT_BUILD"] = not export
    parts, refs, oml, info = build(g)
    tt = {}
    t1 = time.time()
    masses = mass_fix(parts)
    tt["mass"] = time.time() - t1
    t1 = time.time()
    rep = check(parts)
    tt["check"] = time.time() - t1
    t1 = time.time()
    om = oml_check(parts, oml, g)
    tt["oml"] = time.time() - t1
    t_chk = time.time()
    itf = interference(parts)
    tt["interference"] = time.time() - t_chk
    tot = sum(masses.values())
    tot_manifest = tot      # rev3.3 리뷰 D1·D2: mass_fix = manifest est_mass_g 식 (modifier 100 % 포함), export 뒤 manifest 값으로 다시 확인
    bud = cl.mass_budget(float(g.b))["fuselage"]
    if export:
        t_exp = time.time()
        for n, p in parts.items():
            p.meta["oml_check"] = om[n]
            p.meta["t_build_s"] = info["t_build_s"]
        export_parts(parts, rep)
        info["t_export_s"] = round(time.time() - t_exp, 1)
    info["t_steps_s"] = {k: round(v, 1) for k, v in tt.items()}
    print(f"  시간: 빌드 {info['t_build_s']} s · " + " · ".join(f"{k} {v:.0f} s" for k, v in tt.items())
          + (f" · 내보내기 {info['t_export_s']} s (그중 STL 쓰기·점검 {sum(v.get('t_s', 0) for v in _STL_LOG.values()):.0f} s)"
             if export else ""), flush=True)
    bad = []
    for n, r in rep.items():
        ok = r["ok"] and om[n]["n_out"] == 0
        if not ok:
            bad.append(n)
        print(f"  {'OK ' if ok else 'BAD'} {n:20s} {masses[n]:6.1f} g  solids={r['solids']}/{r['brep_solids']} valid={r['valid']} open={r['open_edges']} stl_bad={r['stl_bad_edges']} "
              f"ins={r['inserts_wall_ok']} holes={r['holes_ok']} print={r['dims']} rz={r['rz']} OML out={om[n]['n_out']} ({om[n]['max_mm']}) "
              f"faces={r['face_types']}")
        if r.get("stl") and "ok" in r["stl"]:
            st = r["stl"]
            print(f"    STL: 삼각형 {st['n_tri']} · 곡면 오차 최대 {st['dev_max_mm']} mm (문턱 {STL_MAX_DEV}, 넘는 점 {st['dev_n_over']}) · "
                  f"부피 {st['vol_stl']:.0f} / BRep {st['vol_ref']:.0f} ({st['dvol'] * 100:+.3f} %, 문턱 ±{STL_MAX_DVOL * 100:.1f}) · "
                  f"모서리 {st['bad_edges']} → {'OK' if st['ok'] else 'BAD'}"
                  + (f" | BRep 모서리 허용오차 최대 {st['edge_tol']['max']} ({st['edge_tol']['n_over']} 개 > {STL_MAX_DEV}, 참고)"
                     if st.get("edge_tol", {}).get("n_over") else ""))
        if r["inserts_bad"]:
            print(f"    인서트 벽 부족: {r['inserts_bad']}")
        if r["holes_missing"]:
            print(f"    구멍 안 뚫림: {r['holes_missing']}")
    if export:
        try:
            man = json.loads(cl.MANIFEST.read_text(encoding="utf-8"))["parts"]
            tot_manifest = sum(float(man[n]["est_mass_g"]) for n in parts)
            if abs(tot_manifest - tot) > 0.5:
                print(f"  [경고] manifest 합 {tot_manifest:.1f} g ↔ mass_fix 합 {tot:.1f} g")
        except Exception as e:  # noqa: BLE001
            print(f"  [경고] manifest 다시 읽기 실패 {e}")
    def _verdict(v):
        return 'OK' if v <= bud[0] else ('관문 안' if v <= bud[1] else 'OVER')
    # rev3.3: 관문 판정 기준 = manifest est_mass_g (cadlib.budget_report · build_all [예산] · verify 와 같은 값). modifier 100 % 포함 합은 참고
    print(f"  무게 합 (manifest est_mass_g, modifier 100 % 포함, 관문 기준) {tot_manifest:.1f} g — 목표 {bud[0]} / 관문 {bud[1]} → {_verdict(tot_manifest)}"
          + "".join(f" | {n} {masses[n]:.1f} g (modifier {parts[n].meta['modifier_100'].get('counted_mm3')} mm³)"
                    for n in parts if parts[n].construction == "light"))
    print(f"  겹침 {itf or '없음'}  ({time.time() - t_chk:.0f} s)")
    if fc.CUT_WARN:
        print("  불리언 경고:", *fc.CUT_WARN, sep="\n    ")
    info.update(t_total_s=round(time.time() - t0, 1))
    res = {"made": time.strftime("%Y-%m-%dT%H:%M:%S"), "b": g.b, "kernel": SH.KERNEL,
           "parts": {n: {**{k: rep[n][k] for k in ("solids", "brep_solids", "valid", "open_edges", "stl_bad_edges", "stl", "face_types",
           "inserts_wall_ok", "holes_ok", "dims", "rz", "slack", "fits")}, "inserts_bad": rep[n].get("inserts_bad"), "mass_g": masses[n], "oml": om[n], "cg_mm": parts[n].meta.get("mass_basis", {}).get("cg_mm"),
           "construction": parts[n].construction, "faces": len(parts[n].shape.faces())} for n in parts},
           "mass_total_g": round(tot, 1), "mass_total_manifest_g": round(tot_manifest, 1), "budget": bud,
           "interference": itf, "cut_warn": list(fc.CUT_WARN), "info": info}
    if export:
        cl.OUT_DIR.mkdir(parents=True, exist_ok=True)
        info.update(t_total_s=round(time.time() - t0, 1))
        (cl.OUT_DIR / "fus_rev3_check.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        try:
            print("그림:", *render(parts, cl.OUT_DIR / "img"), sep="\n  ")
        except Exception as e:  # noqa: BLE001
            print("그림 실패:", e)
    print(f"끝 {time.time() - t0:.0f} s")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
