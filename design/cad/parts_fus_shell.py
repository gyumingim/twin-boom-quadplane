"""parts_fus_shell.py — rev3 동체 외형(OML) · 외피 조각 (코 2 + 합친 중앙 조각 + 꼬리) · 분할면 겹침 이음

    python parts_fuselage.py            # 동체 모듈 전체 (이 파일 + parts_fus_hatch + parts_fus_internal), 기본 NURBS 커널
    python parts_fuselage.py --mesh     # 예비: 옛 manifold3d 메시 커널 (평면 삼각형 BRep)
    from parts_fus_shell import Oml, build_shells

rev3.2 (2026-10-06, 동체 담당) — NURBS 커널 (CHANGE_REQUESTS "동체 곡면화", Fusion 360 에서 편집·필렛 가능한 곡면):
  * 겉면 = 단면 점 NURBS_NS 개를 주기 3차 B-spline (극점 NURBS_NP, 같은 균일 매듭) 으로 최소제곱 맞춤 → 단면마다 같은 매듭이라
    극점 열을 x 방향으로 PCHIP (C1 Hermite, 겹 매듭 2) 로 이어 Geom_BSplineSurface 하나 (inset 마다 하나, 동체 전체 길이).
    조각 = 같은 곡면을 매개변수 범위 [xa, xb] 로 자른 면 + 평면 마개 2 (꿰매기) → 분할선이 정확히 같은 곡선, 불리언 없음.
    안쪽 면(외피 속·턱·리브 깊이·혀 깊이)도 같은 방법, 바깥 점을 안쪽 경계에 투영한 점 → 바깥과 같은 매개변수 대응.
  * 형상 붙이기 = 조각마다 OCC 불리언 3번: 몸 − ((속 ∪ 개구부) − 더할 것) → ∪ 밖으로 나간 것(혀) → − 구멍 도구 (한 번에 여러 도구).
    '더할 것'을 속에서 빼므로 겉면으로 자르기(clip_o)가 필요 없음 = 겉면과 겹치는 면이 생기지 않음 (OCC 불리언 안정).
  * 메시 커널(rev3.1)은 KERNEL = 'mesh' (--mesh 또는 FUS_KERNEL=mesh) 로 그대로 쓸 수 있음 (같은 식).

rev3 (2026-10-05, 동체 담당) — REQUIREMENTS rev3 / REV3_REQUIREMENTS 4-2:
  * 외형 = 목업 RootFillet 방식 (design/shape/mockup/mockup.py, iface_fillet.py): x 단면마다 2D
    [동체 둥근 사각 ∪ 등 덮개(새들) ∪ 날개 뿌리 렌즈] 를 반경 r(x) 로 닫기(shapely buffer(+r).buffer(−r)) → 한 로프트.
    분할선은 이 로프트를 x 로만 자르므로 LE/TE 페어링·새들 면이 분할선에서 끊기지 않는다.
    렌즈 = 날개 y=0 단면(SD7062, 붙임각 포함)을 앞(0.22c)·뒤(0.12c)로 늘린 것, 날개면보다 0.6 안쪽, |y| ≤ 103.
  * 기수 = 달걀형 (폭·아랫면 x 0..XN_W 타원, 윗면 x 0..XN_T 타원, 끝 꼭짓점).
  * 외피 = 바깥 − 안쪽 (단면 buffer(−T) 를 0.4 로 열기·닫기), T = SKIN_T 0.45. 단면 점 고리로 바로 만든 닫힌 메시 (manifold3d).
    단면 x = grid() (곡률 기준 간격 + 직선 보간이 이론 단면 밖으로 0.2 넘는 구간에 단면 추가 — 리뷰 D3 돌출).
  * 합친 중앙 조각 = (OML ∪ 날개 뿌리 겉형) − 한 공간 속 (동체 속 + 날개 뿌리 속, 끝 리브 1.6) — 리뷰 D1 (꽉 찬 뿌리) 수정.
  * 불리언은 모두 메시 (늘 닫힌 2-다양체, 조각당 1 s 이하) → parts_fuselage.to_brep 가 평면 삼각형 BRep 로 바꿔 내보냄 (C1·C9).
  * 조각 = iface_wing_fus.fus_cuts(g): 코 1 [0, c0] · 코 2 [c0, XC0] · 합친 중앙 조각 [XC0, XC1] (동체 + 날개 뿌리 |y| ≤ 104.2
    + 혀, 시위 = 출력 Z) · 꼬리 [XC1, L] (방화벽 소켓).
  * 분할면 이음 (항목 A, C2): 좌우 옆면 + 바닥 겹침 혀, 겉면 바깥에서 겉면 법선으로 곧게 M3×8 (머리 Ø6×3.2 묻힘) — 바닥 = 리뷰 D4.
    합친 조각은 x 236.5 + 혀 13.5 > 240 이라 앞뒤 모두 B(패드). 코 2 뒤끝·꼬리 앞끝 = A(혀). 코 1 | 코 2 = 이음판(양쪽 B).
    → 감사 v2 의 '분할면 안쪽 카운터보어' 이음(fus_common.joint_body)은 쓰지 않는다 (REV3 4-2 7번).
좌표: x 코 끝 0 → 뒤 +, y 오른쪽 +, z 위 +, mm.
"""
from __future__ import annotations

import math
import os
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cadlib as cl  # noqa: E402
import iface_fillet as FI  # noqa: E402
import iface_wing_fus as IF  # noqa: E402
import iface_wing_node as LJ  # noqa: E402
import iface_pitot as IP  # noqa: E402
from build123d import Face, Plane, Solid, Vector, Wire  # noqa: E402

# ---------------------------------------------------------------- 외형 상수 (동체 담당)
XN_W = 130.0        # 폭·아랫면 달걀 코 길이 (끝에서 fus_at 과 기울기가 거의 같음)
XN_T = 200.0        # 윗면 달걀 코 길이
CAP_K = 0.8         # 등 덮개(새들) 반폭 = 0.8 w (목업 R-C2)
CAP_DROP = 15.0     # 등 덮개 타원 중심 = 동체 윗면 − 15
NOSE_X0 = 0.05      # 코 끝 평면 마개 x
N_SEC = 320         # 단면 점 수 (목업 200 → 320: 렌즈 끝 둥근 부리)
TAIL_EXT = 2.0      # 로프트를 L 뒤로 이만큼 늘려 자름 (끝면 공면 불리언 피함)
BIG = 2000.0
SKIN_T = 0.45       # 동체 외피 두께. computeDesign K.tF = 0.63 이면 동체 모듈 609 g (관문 384 초과, 2026-10-05 빌드) →
                    # REQUIREMENTS 관문(출력물 ≤ 1.8 kg)이 계산기 값보다 위라 0.45 (외피 1줄, LIGHT_RULES wing_panel 과 같음). None = K.tF
REFINE_TOL = 0.2    # 단면 사이 직선 보간 허용 돌출 (C5 0.3 안)
REFINE_HMIN = 0.25  # 보탤 단면 최소 간격
INNER_OPEN = 0.4    # 안쪽 단면 열기·닫기 반경


def _ss(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def box(x0, x1, y0, y1, z0, z1) -> Solid:
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    z0, z1 = sorted((z0, z1))
    return Solid.make_box(x1 - x0, y1 - y0, z1 - z0, Plane((x0, y0, z0)))


def cyl(p0, d, length, dia) -> Solid:
    return Solid.make_cylinder(dia / 2, length, Plane(origin=Vector(*p0), z_dir=Vector(*d)))


def xslab(x0, x1):
    return box(x0, x1, -BIG, BIG, -BIG, BIG)


MESH_TOL = 0.05     # 메시 줄이기 허용 오차 (mm) — 출력·조립 점검에 충분, STEP 크기 때문에


def m_of(x, tol=0.01):
    """build123d 형상 / manifold / 목록 / None → manifold (합집합)"""
    import manifold3d as m3
    if x is None:
        return None
    if isinstance(x, m3.Manifold):
        return x
    if isinstance(x, (list, tuple)):
        ms = [m_of(q, tol) for q in x]
        ms = [q for q in ms if q is not None and not q.is_empty()]
        if not ms:
            return None
        return m3.Manifold.batch_boolean(ms, m3.OpType.Add) if len(ms) > 1 else ms[0]
    M = cl.to_manifold(x, tol)
    if M is None:
        raise RuntimeError(f"메시로 바꾸지 못함 (닫힌 형상 아님) @ {x.bounding_box().center()}")
    return M


def m_add(a, *bs):
    import manifold3d as m3
    ms = [q for q in (a, *bs) if q is not None]
    return m3.Manifold.batch_boolean(ms, m3.OpType.Add) if len(ms) > 1 else (ms[0] if ms else None)


def m_sub(a, *bs):
    import manifold3d as m3
    bs = [q for q in bs if q is not None]
    return m3.Manifold.batch_boolean([a, *bs], m3.OpType.Subtract) if bs else a


def m_box(x0, x1, y0, y1, z0, z1):
    import manifold3d as m3
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    z0, z1 = sorted((z0, z1))
    return m3.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def m_slab(x0, x1):
    return m_box(x0, x1, -BIG, BIG, -BIG, BIG)


def ring_mesh(secs):
    """단면 고리 [(x, P (N,2) (y,z) 반시계 = +x 법선)] → 닫힌 manifold (양 끝 평면 마개)"""
    import manifold3d as m3
    n = len(secs[0][1])
    V = np.concatenate([np.c_[np.full(n, x), P] for x, P in secs]).astype(np.float64)
    tris = []
    j = np.arange(n)
    j1 = (j + 1) % n
    for i in range(len(secs) - 1):
        a, b, c, d = i * n + j, i * n + j1, (i + 1) * n + j1, (i + 1) * n + j
        tris.append(np.c_[a, b, c])
        tris.append(np.c_[a, c, d])
    for k, flip in ((0, True), (len(secs) - 1, False)):
        P = secs[k][1]
        t = np.asarray(m3.triangulate([P.astype(np.float64)]), dtype=np.int64).reshape(-1, 3)
        t = t + k * n
        tris.append(t[:, ::-1] if flip else t)
    T = np.concatenate(tris).astype(np.uint64)
    M = m3.Manifold(m3.Mesh64(vert_properties=V, tri_verts=T))
    if M.status() != m3.Error.NoError or M.is_empty():
        raise RuntimeError(f"단면 고리 메시 실패 {M.status()}")
    if M.volume() < 0:
        raise RuntimeError("단면 고리 메시 방향 뒤집힘")
    return M


def m_points_inside(M, pts):
    """점들이 메시 안인지 (광선 홀짝, numpy) — 인서트 벽·구멍 점검용"""
    mesh = M.to_mesh64()
    V = np.asarray(mesh.vert_properties)[:, :3].astype(np.float64)
    T = np.asarray(mesh.tri_verts).astype(np.int64)
    A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    e1, e2 = B - A, C - A
    d = np.array([0.5773, 0.5774, 0.5775])
    d = d / np.linalg.norm(d)
    h = np.cross(d, e2)
    det = np.einsum("ij,ij->i", e1, h)
    ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    out = []
    for p in pts:
        s = np.asarray(p, dtype=np.float64) - A
        u = np.einsum("ij,ij->i", s, h) * inv
        q = np.cross(s, e1)
        v = (q @ d) * inv
        t = np.einsum("ij,ij->i", e2, q) * inv
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-9)
        out.append(bool(hit.sum() % 2))
    return out


def _fallback_normal(p):
    """넓이가 거의 0 인 (한 줄로 선) 삼각형: 가장 긴 변에 수직인 아무 방향"""
    d = p[np.argmax([np.linalg.norm(p[(k + 1) % 3] - p[k]) for k in range(3)])] - p[0]
    a = np.array([1.0, 0.0, 0.0]) if abs(d[0]) < 0.9 * (np.linalg.norm(d) + 1e-30) else np.array([0.0, 1.0, 0.0])
    n = np.cross(d if np.linalg.norm(d) > 1e-15 else np.array([0.0, 0.0, 1.0]), a)
    return n / np.linalg.norm(n)


def m2brep(M):
    """manifold → build123d Solid (평면 삼각형 면, 꼭짓점·모서리 공유 — 꿰매기 없음).
    1e-6 격자로 꼭짓점을 합치고 넓이 0 삼각형은 버린 뒤, 모서리를 직접 만든다 (MakeEdge 의 거리 검사 없이)."""
    from OCP.BRep import BRep_Builder
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    from OCP.Geom import Geom_Line, Geom_Plane
    from OCP.gp import gp_Dir, gp_Pnt
    from OCP.TopAbs import TopAbs_FORWARD, TopAbs_REVERSED
    from OCP.TopoDS import TopoDS, TopoDS_Edge, TopoDS_Face, TopoDS_Shell, TopoDS_Solid, TopoDS_Wire
    mesh = M.to_mesh64()
    V0 = np.asarray(mesh.vert_properties)[:, :3].astype(float)
    T0 = np.asarray(mesh.tri_verts).astype(np.int64)
    V, inv = np.unique(np.round(V0 * 1e6).astype(np.int64), axis=0, return_inverse=True)
    V = V / 1e6
    Tr = inv.reshape(-1)[T0]
    Tr = Tr[(Tr[:, 0] != Tr[:, 1]) & (Tr[:, 1] != Tr[:, 2]) & (Tr[:, 0] != Tr[:, 2])]
    B = BRep_Builder()
    vs = [BRepBuilderAPI_MakeVertex(gp_Pnt(*map(float, p))).Vertex() for p in V]
    edges = {}

    def edge(i, j):
        k = (i, j) if i < j else (j, i)
        e = edges.get(k)
        if e is None:
            p0, p1 = V[k[0]], V[k[1]]
            dv = p1 - p0
            ln = float(np.linalg.norm(dv))
            e = TopoDS_Edge()
            B.MakeEdge(e, Geom_Line(gp_Pnt(*map(float, p0)), gp_Dir(*map(float, dv / ln))), 1e-7)
            B.Add(e, vs[k[0]].Oriented(TopAbs_FORWARD))
            B.Add(e, vs[k[1]].Oriented(TopAbs_REVERSED))
            B.Range(e, 0.0, ln)
            edges[k] = e
        return e if i < j else TopoDS.Edge_s(e.Reversed())
    sh = TopoDS_Shell()
    B.MakeShell(sh)
    P = V[Tr]
    N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    nl = np.linalg.norm(N, axis=1)
    for t, n, ln, p in zip(Tr, N, nl, P):
        w = TopoDS_Wire()
        B.MakeWire(w)
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            B.Add(w, edge(int(a), int(b)))
        w.Closed(True)
        nn = n / ln if ln > 1e-12 else _fallback_normal(p)
        f = TopoDS_Face()
        B.MakeFace(f, Geom_Plane(gp_Pnt(*map(float, p[0])), gp_Dir(*map(float, nn))), 1e-7)
        B.Add(f, w)
        B.Add(sh, f)
    sh.Closed(True)
    so = TopoDS_Solid()
    B.MakeSolid(so)
    B.Add(so, sh)
    s = Solid(so)
    return s if s.volume > 0 else Solid(so.Reversed())


def clip_o(oml, shape, x0=None, x1=None):
    """형상 ∩ 바깥 OML (∩ x 구간) — 패드·혀·받침이 겉면 밖으로 나가지 않게.
    NURBS: 겉면으로 자르지 않음 (finish 가 몸 − (속 − 더할 것) 으로 붙여 겉면 밖은 저절로 빠짐) → x 구간만"""
    if is_nurbs():
        sh = _flat([shape])
        if x0 is None:
            return sh
        return [k_int(s, k_slab(x0, x1)) for s in sh]
    M = m_of(shape) ^ oml.mbody(0.0)
    return M ^ m_slab(x0, x1) if x0 is not None else M


# ================================================================ 커널 (rev3.2): NURBS (OCC) 기본, 메시 (manifold3d) 예비
KERNEL = os.environ.get("FUS_KERNEL", "nurbs").lower()
NURBS_NS = 640      # 단면 맞춤 점 (반쪽 320, 호 길이 같은 간격)
NURBS_NP = 320      # 둘레 방향 극점 (주기 3차 균일 B-spline) — 640 / 320 에서 단면 바깥쪽 오차 ≤ 0.05 (2026-10-06 시험)
NURBS_LAM = 1e-5    # 맞춤 2차 차분 벌점 (투영으로 몰린 안쪽 점에서 출렁임 막기)
FUZZY = 1e-4        # OCC 불리언 퍼지 (실패 시 1e-3)
NURBS_TOL = 0.12    # 단면 사이 곡면이 이론 단면 밖으로 나가도 되는 값 (C5 0.3 안, 검사 메시 0.03 · 맞춤 0.05 여유)
PROJ_MIX = 0.25    # 안쪽 단면 점 = 0.75 × (바깥 점 투영 위치) + 0.25 × (호 길이 같은 간격): 투영만 → 점이 몰려 고리,
                    # 같은 간격만 → 렌즈가 생기고 없어지는 곳에서 곡면이 접혀 OCC cut 이 멈춤 (2026-10-06 시험)
WI_OPEN, WI_N = 1.0, 600   # 날개 띠 속 단면: 열기·닫기 1.0 (TE 모서리 둥글게) + 스플라인 점 600 → 날개 겉면까지 벽 ≥ 0.43 (240 점은 0.06)
OP_LOG = []         # 불리언 경고


def set_kernel(name):
    global KERNEL
    if name not in ("nurbs", "mesh"):
        raise ValueError(name)
    KERNEL = name


def is_nurbs():
    return KERNEL == "nurbs"


def _flat(xs):
    out = []
    for x in xs:
        if x is None:
            continue
        if isinstance(x, (list, tuple)):
            out += _flat(x)
        else:
            out.append(x)
    return out


def _wrap(topo):
    """OCC 결과 → Solid (하나) / Compound (여럿) / None"""
    from build123d import Compound
    sols = Compound(topo).solids()
    if not sols:
        return None
    return sols[0] if len(sols) == 1 else Compound(list(sols))


def _b_once(kind, a, tools, fuzzy):
    """OCC 불리언 한 번 (퍼지 fuzzy) → 결과 또는 None"""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
    from OCP.TopTools import TopTools_ListOfShape
    op = {"cut": BRepAlgoAPI_Cut, "fuse": BRepAlgoAPI_Fuse, "common": BRepAlgoAPI_Common}[kind]()
    la, lb = TopTools_ListOfShape(), TopTools_ListOfShape()
    la.Append(a.wrapped)
    for t in tools:
        lb.Append(t.wrapped)
    op.SetArguments(la)
    op.SetTools(lb)
    op.SetRunParallel(True)
    op.SetFuzzyValue(fuzzy)
    op.Build()
    return _wrap(op.Shape()) if op.IsDone() else None


def _vol(x) -> float:
    try:
        return float(sum(abs(q.volume) for q in x.solids()))
    except Exception:  # noqa: BLE001
        return float("nan")


def _common_ok(r, a, tools) -> bool:
    """교집합 부피 ≤ 가장 작은 입력 부피 (+ 0.5 % + 1 mm³)"""
    vmin = min([_vol(a)] + [_vol(t) for t in tools])
    vr = _vol(r)
    return not (vr == vr and vmin == vmin) or vr <= vmin * 1.005 + 1.0


def _n_sol(x):
    return len(x.solids()) if hasattr(x, "solids") else 1


def _gk_vol(x, eps=1e-4):
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    if x is None:
        return 0.0
    p = GProp_GProps()
    BRepGProp.VolumePropertiesGK_s(x.wrapped, p, eps)
    return abs(float(p.Mass()))


RETRY_VOL_REL = 1e-3        # 재시도 결과 ↔ 원래 결과의 가장 큰 솔리드: 부피 차 ≤ 0.1 % (리뷰 rev3.3 D3)
RETRY_LEFT_MM3 = 0.5        # 재시도 결과 ∩ 원래 도구들 (도구별) 부피 ≤ 0.5 mm³ — 합칠 때 잃은 도구(안 잘린 구멍)를 잡음


def _retry_ok(r, r2, tools, fz):
    """rev3.3 리뷰 D3: 섬 재시도 결과 r2 를 받기 전 확인.
       (1) 부피(r2) ≈ 부피(r 의 가장 큰 솔리드) (|차| ≤ 0.1 %) — 떨어진 섬만 버린 결과여야 함
       (2) 도구마다 r2 ∩ 도구 부피 ≤ 0.5 mm³ — 도구를 합칠 때 하나를 잃어 구멍이 안 잘린 결과를 거부"""
    try:
        big = max(r.solids(), key=lambda q: _gk_vol(q))
        v_big, v2 = _gk_vol(big), _gk_vol(r2)
        dv = abs(v2 - v_big) / max(v_big, 1e-9)
        if dv > RETRY_VOL_REL:
            return False, f"부피 차 {dv * 100:.3f} % > {RETRY_VOL_REL * 100:g} %"
        left = 0.0
        for t in tools:
            c = _b_once("common", r2, [t], fz)
            left = max(left, _gk_vol(c) if c is not None else 0.0)
            if left > RETRY_LEFT_MM3:
                return False, f"도구 안 남은 부피 {left:.2f} mm³ > {RETRY_LEFT_MM3:g} (도구 @ {t.bounding_box().center()})"
        return True, f"부피 차 {dv * 100:.4f} %, 도구 안 남은 부피 최대 {left:.3f} mm³"
    except Exception as e:  # noqa: BLE001
        return False, f"확인 실패 {e}"


def b_op(kind, a, tools, fuzzy=FUZZY):
    """OCC 불리언 (여러 도구 한 번에, 병렬, 퍼지). 결과가 무효면 퍼지 1e-3 으로 다시"""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
    from OCP.TopTools import TopTools_ListOfShape
    tools = _flat(tools)
    if not tools:
        return a
    last = None
    for fz in (fuzzy, 1e-3):
        op = {"cut": BRepAlgoAPI_Cut, "fuse": BRepAlgoAPI_Fuse, "common": BRepAlgoAPI_Common}[kind]()
        la, lb = TopTools_ListOfShape(), TopTools_ListOfShape()
        la.Append(a.wrapped)
        for t in tools:
            lb.Append(t.wrapped)
        op.SetArguments(la)
        op.SetTools(lb)
        op.SetRunParallel(True)
        op.SetFuzzyValue(fz)
        op.Build()
        if not op.IsDone():
            continue
        r = _wrap(op.Shape())
        if r is not None and r.is_valid and kind == "cut" and _vol(r) > _vol(a) * 1.005 + 1.0:
            # rev3.5 (통합 담당 2026-10-09): 빼기 결과가 입력보다 큼 (해치 턱 − (개구부 − 속) 17.8 → 31.5 cm³, 배터리 x 1 mm 이동 뒤) → 다음 퍼지 / 아래 살짝 옮겨 다시
            OP_LOG.append(f"cut 결과 부피 {_vol(r):.0f} > 입력 {_vol(a):.0f} → 다시 (퍼지 {fz}) @ {a.bounding_box().center()}")
            last = None
            continue
        if r is not None and r.is_valid and kind == "common" and not _common_ok(r, a, tools) and _n_sol(r) > 1:
            # rev3.5: 맞는 조각들 + 상자 전체 같은 가짜 솔리드 하나 → 입력보다 큰 솔리드만 버림
            from build123d import Compound
            va = _vol(a)
            keep = [q for q in r.solids() if abs(q.volume) <= va * 1.005 + 1.0]
            if keep:
                r2 = keep[0] if len(keep) == 1 else Compound(children=keep)
                if _common_ok(r2, a, tools):
                    OP_LOG.append(f"common 결과에서 입력보다 큰 솔리드 {_n_sol(r) - len(keep)} 개 버림 (부피 {_vol(r):.0f} → {_vol(r2):.0f}) @ {a.bounding_box().center()}")
                    r = r2
        if r is not None and r.is_valid and kind == "common" and not _common_ok(r, a, tools):
            # rev3.5 (통합 담당 2026-10-09): 교집합이 입력보다 커지는 결과 (해치 턱 lip ∩ 조각 상자 → 상자 전체 37 dm³ 가 '더할 것'
            # 으로 들어가 코 조각 속이 비지 않음, 배터리 칸 x 1 mm 이동 뒤 재현). 다음 퍼지 → 그래도 크면 아래에서 a − (a − b) 로.
            OP_LOG.append(f"common 결과 부피 {_vol(r):.0f} > 입력 → 다시 (퍼지 {fz}) @ {a.bounding_box().center()}")
            last = r
            continue
        if r is not None and r.is_valid:
            if kind == "cut" and len(tools) > 1 and _n_sol(r) > _n_sol(a):
                # rev3.3 (해치 앞 나사): 유효하지만 도구 (구멍·티어드롭) 모양 섬이 떨어진 솔리드로 남는 결과가 있었음 (병렬 OCC,
                # 같은 입력을 다시 돌리면 1 개 — 비결정적). 도구를 먼저 합쳐 한 번에 자른 결과가 유효하고 솔리드가 적으면 그것을 씀.
                U = _b_once("fuse", tools[0], tools[1:], fz)
                r2 = _b_once("cut", a, [U], fz) if U is not None and U.is_valid else None
                if r2 is not None and r2.is_valid and _n_sol(r2) < _n_sol(r):
                    ok2, why = _retry_ok(r, r2, tools, fz)
                    if ok2:
                        OP_LOG.append(f"cut 결과 솔리드 {_n_sol(r)} 개 (입력 {_n_sol(a)}) → 도구를 합쳐 다시: {_n_sol(r2)} 개 ({why}) "
                                      f"@ {a.bounding_box().center()}")
                        return r2
                    OP_LOG.append(f"cut 결과 솔리드 {_n_sol(r)} 개 — 합친 도구 재시도 거부 ({why}) → 원래 결과 (_one_solid 경고로 막힘) "
                                  f"@ {a.bounding_box().center()}")
            return r
        last = r
    if kind == "cut":                              # rev3.5: 빼기 결과가 커지면 도구를 아주 조금 옮겨 다시 (같은 면 겹침 피하기)
        from build123d import Pos
        for dp in ((0.013, 0.007, 0.011), (-0.011, 0.0, -0.009), (0.0, -0.017, 0.006)):
            tt = [Pos(*dp) * t for t in tools]
            for fz in (fuzzy, 1e-3):
                r = _b_once("cut", a, tt, fz)
                if r is not None and r.is_valid and _vol(r) <= _vol(a) * 1.005 + 1.0:
                    OP_LOG.append(f"cut 도구를 {dp} 옮겨 다시 → 부피 {_vol(r):.0f} (입력 {_vol(a):.0f}) @ {a.bounding_box().center()}")
                    return r
        cur = a                                    # 그래도 안 되면 a − (a ∩ 도구) (큰 도구를 겹친 부분만으로 줄여서)
        for t in tools:
            ov = _b_once("common", cur, [t], fuzzy)
            if ov is None or not ov.is_valid or not _common_ok(ov, cur, [t]):
                cur = None
                break
            if _vol(ov) < 1e-6:
                continue
            r = _b_once("cut", cur, [ov], fuzzy)
            if r is None or not r.is_valid or abs(_vol(r) - (_vol(cur) - _vol(ov))) > 0.01 * _vol(cur) + 1.0:
                cur = None
                break
            cur = r
        if cur is not None:
            OP_LOG.append(f"cut → a − (a ∩ 도구) 로 대신 → 부피 {_vol(cur):.0f} (입력 {_vol(a):.0f}) @ {a.bounding_box().center()}")
            return cur
    if kind == "common" and _n_sol(a) > 1:       # rev3.5: 솔리드 여러 개인 a → 솔리드마다 교집합, 입력보다 큰 결과(뒤집힌 조각)는 버림
        from build123d import Compound
        keep, drop = [], 0
        for q in a.solids():
            rq = q
            for t in tools:
                rq = _b_once("common", rq, [t], fuzzy) if rq is not None else None
            if rq is not None and rq.is_valid and _common_ok(rq, q, tools):
                keep += list(rq.solids())
            else:
                drop += 1
        if keep:
            OP_LOG.append(f"common 을 솔리드 {_n_sol(a)} 개마다 (버린 것 {drop}) @ {a.bounding_box().center()}")
            return keep[0] if len(keep) == 1 else Compound(children=keep)
    if kind == "common":                          # rev3.5: a ∩ b = a − (a − b) (교집합 결과가 입력보다 클 때)
        cur = a
        for t in tools:
            dlt = _b_once("cut", cur, [t], fuzzy)
            r2 = _b_once("cut", cur, [dlt], fuzzy) if dlt is not None and dlt.is_valid else None
            if r2 is None or not r2.is_valid or not _common_ok(r2, cur, [t]):
                break
            cur = r2
        else:
            OP_LOG.append(f"common → a − (a − b) 로 대신 (부피 {_vol(cur):.0f}) @ {a.bounding_box().center()}")
            return cur
    if len(tools) > 1 and kind == "cut":        # 도구끼리 겹친 곳(카운터보어·티어드롭·원뿔)이 문제면 도구를 먼저 합쳐 한 번에
        U = _b_once("fuse", tools[0], tools[1:], fuzzy)
        if U is not None and U.is_valid:
            r = _b_once("cut", a, [U], fuzzy)
            if r is not None and r.is_valid:
                OP_LOG.append(f"cut 도구 {len(tools)} 개를 먼저 합쳐 한 번에 (여러 도구 cut 은 무효) @ {a.bounding_box().center()}")
                return r
    if len(tools) > 1 and kind in ("cut", "fuse"):
        # 한 번에 안 되면 도구를 하나씩 (무효 결과를 내는 도구는 아주 작게 옮겨 다시, 그래도 안 되면 건너뛰고 기록)
        from build123d import Pos
        cur = a
        for i0 in range(0, len(tools), 8):         # 8 개씩 한 번에, 그 묶음이 무효면 하나씩
            chunk = tools[i0:i0 + 8]
            r = _b_once(kind, cur, chunk, fuzzy)
            if r is not None and r.is_valid:
                cur = r
                continue
            for t in chunk:
                for tt in (t, Pos(0.013, 0.007, 0.011) * t, Pos(-0.011, 0.0, -0.009) * t):
                    r = _b_once(kind, cur, [tt], fuzzy)
                    if r is not None and r.is_valid:
                        cur = r
                        break
                else:
                    OP_LOG.append(f"{kind} 도구 건너뜀 @ {t.bounding_box().center()}")
        if cur.is_valid:
            OP_LOG.append(f"{kind} 도구 {len(tools)} 개를 하나씩 적용 (한 번에는 무효) @ {a.bounding_box().center()}")
            return cur
        last = cur
    OP_LOG.append(f"{kind} 결과 무효/실패 (도구 {len(tools)}) @ {a.bounding_box().center()}")
    return last if last is not None else a


def k_of(x, tol=0.01):
    """형상 / 목록 → 커널 객체 (메시: manifold, NURBS: build123d 형상 목록 그대로)"""
    if is_nurbs():
        return x
    return m_of(x, tol)


def k_add(a, *bs):
    if is_nurbs():
        bs = _flat(bs)
        if a is None:
            if not bs:
                return None
            a, bs = bs[0], bs[1:]
        return b_op("fuse", a, bs) if bs else a
    return m_add(m_of(a) if a is not None else None, *[m_of(b) for b in bs if b is not None])


def k_sub(a, *bs):
    if is_nurbs():
        return b_op("cut", a, _flat(bs))
    return m_sub(m_of(a), *[m_of(b) for b in bs if b is not None])


def k_int(a, *bs):
    if is_nurbs():
        for b in _flat(bs):
            a = b_op("common", a, [b])
        return a
    M = m_of(a)
    for b in bs:
        M = M ^ m_of(b)
    return M


def k_box(x0, x1, y0, y1, z0, z1):
    return box(x0, x1, y0, y1, z0, z1) if is_nurbs() else m_box(x0, x1, y0, y1, z0, z1)


def k_slab(x0, x1):
    return k_box(x0, x1, -BIG, BIG, -BIG, BIG)


def k_body(oml, inset, xa, xb):
    """inset 만큼 안쪽 외형의 x 구간 [xa, xb] 솔리드 (양 끝 평면)"""
    if is_nurbs():
        return oml.bbody(inset, xa, xb)
    return oml.mbody(inset) ^ m_slab(xa, xb)


def k_cav(oml, a, b):
    return oml.bcav(a, b) if is_nurbs() else oml.mcav(a, b)


def k_volume(x):
    if x is None:
        return 0.0
    if is_nurbs():
        from OCP.BRepGProp import BRepGProp
        from OCP.GProp import GProp_GProps
        p = GProp_GProps()
        BRepGProp.VolumePropertiesGK_s(x.wrapped, p, 1e-3)      # 작은 형상(러그) 용. 큰 외피는 parts_fuselage.acc_volume (메시)
        return float(p.Mass())
    return float(x.volume())


# ---- NURBS 곡면 (주기 3차 B-spline × PCHIP C1) ----
def _pbasis(N, n):
    """균일 주기 3차 B-spline 기저 (N 점 매개변수 k/N, 극점 n) — OCC 주기 매듭 0..n 과 같은 극점 번호 (2026-10-06 확인)"""
    t = np.arange(N) / N * n
    i = np.floor(t).astype(int)
    u = t - i
    B = np.zeros((N, n))
    bs = [(1 - u) ** 3 / 6, (3 * u ** 3 - 6 * u ** 2 + 4) / 6, (-3 * u ** 3 + 3 * u ** 2 + 3 * u + 1) / 6, u ** 3 / 6]
    for k in range(4):
        B[np.arange(N), (i + k) % n] += bs[k]
    return B


_FIT = {}


def fit_matrix(N=None, n=None, lam=None):
    N, n, lam = N or NURBS_NS, n or NURBS_NP, NURBS_LAM if lam is None else lam
    key = (N, n, lam)
    if key not in _FIT:
        B = _pbasis(N, n)
        D = np.zeros((n, n))
        for i in range(n):
            D[i, i], D[i, (i - 1) % n], D[i, (i + 1) % n] = -2.0, 1.0, 1.0
        _FIT[key] = np.linalg.solve(B.T @ B + lam * D.T @ D, B.T)
    return _FIT[key]


def _simple(C, k=6):
    """극점 C (n, 2) 의 주기 곡선이 자기 교차 없는지 (극점당 k 점)"""
    from shapely.geometry import LinearRing
    n = len(C)
    key = ("eval", n, k)
    if key not in _FIT:
        _FIT[key] = _pbasis(n * k, n)
    return LinearRing(_FIT[key] @ C).is_simple


def _mid_loops(X, P):
    """단면 사이 가운데 x 의 곡선 (Hermite 가운데 = 극점의 (P0 + P1)/2 + h (m0 − m1)/8) 이 자기 교차하는 x 목록"""
    from scipy.interpolate import PchipInterpolator
    X = np.asarray(X, dtype=float)
    sl = PchipInterpolator(X, P, axis=0).derivative()(X)
    h = np.diff(X)[:, None, None]
    Mid = 0.5 * (P[:-1] + P[1:]) + h * (sl[:-1] - sl[1:]) / 8.0
    return [float(0.5 * (X[j] + X[j + 1])) for j in range(len(Mid)) if not _simple(Mid[j])]


def bspline_surface(X, P):
    """단면 x 목록 X (ns) · 단면 극점 P (ns, n, 2) → Geom_BSplineSurface (u 주기 0..n, v = x, x 방향 C1 PCHIP)"""
    from OCP.Geom import Geom_BSplineSurface
    from OCP.gp import gp_Pnt
    from OCP.TColgp import TColgp_Array2OfPnt
    from OCP.TColStd import TColStd_Array1OfInteger, TColStd_Array1OfReal
    from scipy.interpolate import PchipInterpolator
    X = np.asarray(X, dtype=float)
    P = np.asarray(P, dtype=float)
    ns, n = len(X), P.shape[1]
    sl = PchipInterpolator(X, P, axis=0).derivative()(X)
    h = np.diff(X)
    V = [(X[0], P[0]), (X[0] + h[0] / 3, P[0] + h[0] * sl[0] / 3)]
    for j in range(1, ns - 1):
        V.append((X[j] - h[j - 1] / 3, P[j] - h[j - 1] * sl[j] / 3))
        V.append((X[j] + h[j] / 3, P[j] + h[j] * sl[j] / 3))
    V += [(X[-1] - h[-1] / 3, P[-1] - h[-1] * sl[-1] / 3), (X[-1], P[-1])]
    arr = TColgp_Array2OfPnt(1, n, 1, len(V))
    for jv, (x, Q) in enumerate(V):
        for iu in range(n):
            arr.SetValue(iu + 1, jv + 1, gp_Pnt(float(x), float(Q[iu, 0]), float(Q[iu, 1])))
    uk, um = TColStd_Array1OfReal(1, n + 1), TColStd_Array1OfInteger(1, n + 1)
    for i in range(n + 1):
        uk.SetValue(i + 1, float(i))
        um.SetValue(i + 1, 1)
    vk, vm = TColStd_Array1OfReal(1, ns), TColStd_Array1OfInteger(1, ns)
    for j in range(ns):
        vk.SetValue(j + 1, float(X[j]))
        vm.SetValue(j + 1, 4 if j in (0, ns - 1) else 2)
    return Geom_BSplineSurface(arr, uk, vk, um, vm, 3, 3, True, False)


def surface_solid(S, xa, xb):
    """곡면 S 의 v(=x) 구간 [xa, xb] 면 + 평면 마개 2 → 닫힌 Solid (같은 곡면을 쓰므로 이웃 조각과 경계 곡선이 같음)"""
    from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeSolid,
                                    BRepBuilderAPI_MakeWire, BRepBuilderAPI_Sewing)
    from OCP.BRepLib import BRepLib
    from OCP.TopAbs import TopAbs_SHELL
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    u0, u1, _, _ = S.Bounds()
    f = BRepBuilderAPI_MakeFace(S, u0, u1, float(xa), float(xb), 1e-7).Face()
    sw = BRepBuilderAPI_Sewing(1e-5)
    sw.Add(f)
    for v in (xa, xb):
        e = BRepBuilderAPI_MakeEdge(S.VIso(float(v))).Edge()
        sw.Add(BRepBuilderAPI_MakeFace(BRepBuilderAPI_MakeWire(e).Wire(), True).Face())
    sw.Perform()
    ex = TopExp_Explorer(sw.SewedShape(), TopAbs_SHELL)
    mk = BRepBuilderAPI_MakeSolid()
    while ex.More():
        mk.Add(TopoDS.Shell_s(ex.Current()))
        ex.Next()
    so = mk.Solid()
    BRepLib.OrientClosedSolid_s(so)
    s = Solid(so)
    if not s.is_valid:
        raise RuntimeError(f"NURBS 조각 솔리드 무효 x {xa:.1f}–{xb:.1f}")
    return s


TRIM_MARGIN = 0.02      # 면 UV 범위 바깥 여유 (범위의 2 %)
TRIM_KEEP_U = 0.95      # 주기 u (둘레) 범위가 이보다 넓으면 u 는 자르지 않음
TRIM_VOL_REL = 1e-5     # 자르기 전·후 GK 부피 차 문턱 (상대) — 같은 곡면이므로 사실상 0


def _trim_faces_inplace(sh, margin=TRIM_MARGIN):
    """sh (TopoDS_Shape, 복사본) 의 B-스플라인 면마다 곡면 복사본을 그 면의 UV 범위 (+ margin) 로 CheckAndSegment
    (매듭 삽입·추출 → 같은 곡면 · 같은 매개변수) 해 바꾸고, 면 모서리의 pcurve 를 새 곡면에 다시 붙임 → (바꾼 면, 극점 전, 극점 후)"""
    from OCP.BRep import BRep_Builder, BRep_Tool
    from OCP.BRepTools import BRepTools
    from OCP.Geom import Geom_BSplineSurface
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS
    bb = BRep_Builder()
    n = p0 = p1 = 0
    faces = []
    ex = TopExp_Explorer(sh, TopAbs_FACE)
    while ex.More():
        faces.append(TopoDS.Face_s(ex.Current()))
        ex.Next()
    for f in faces:
        loc = TopLoc_Location()
        S = BRep_Tool.Surface_s(f, loc)
        if not isinstance(S, Geom_BSplineSurface):
            continue
        U0, U1, V0, V1 = S.Bounds()
        u0, u1, v0, v1 = BRepTools.UVBounds_s(f)
        du, dv = max(u1 - u0, 1e-3), max(v1 - v0, 1e-3)
        a0, a1 = u0 - margin * du - 1e-3, u1 + margin * du + 1e-3
        b0, b1 = max(V0, v0 - margin * dv - 1e-3), min(V1, v1 + margin * dv + 1e-3)
        if S.IsUPeriodic():
            if a1 - a0 >= TRIM_KEEP_U * (U1 - U0):
                a0, a1 = U0, U1
        else:
            a0, a1 = max(U0, a0), min(U1, a1)
        if (a1 - a0) >= 0.9 * (U1 - U0) and (b1 - b0) >= 0.9 * (V1 - V0):
            continue
        N = S.Copy()
        if not isinstance(N, Geom_BSplineSurface):
            continue
        try:
            N.CheckAndSegment(a0, a1, b0, b1)
        except Exception:  # noqa: BLE001
            continue
        p0 += S.NbUPoles() * S.NbVPoles()
        p1 += N.NbUPoles() * N.NbVPoles()
        pcs = []
        ee = TopExp_Explorer(f, TopAbs_EDGE)
        while ee.More():
            e = TopoDS.Edge_s(ee.Current())
            ee.Next()
            if BRep_Tool.IsClosed_s(e, f):
                c1 = BRep_Tool.CurveOnSurface_s(e, f, 0.0, 0.0)
                c2 = BRep_Tool.CurveOnSurface_s(TopoDS.Edge_s(e.Reversed()), f, 0.0, 0.0)
                pcs.append((e, c1, c2))
            else:
                pcs.append((e, BRep_Tool.CurveOnSurface_s(e, f, 0.0, 0.0), None))
        if any(c is None for _, c, _ in pcs):
            continue
        bb.UpdateFace(f, N, loc, BRep_Tool.Tolerance_s(f))
        for e, c1, c2 in pcs:
            et = BRep_Tool.Tolerance_s(e)
            if c2 is None:
                bb.UpdateEdge(e, c1, N, loc, et)
            else:
                bb.UpdateEdge(e, c1, c2, N, loc, et)
        n += 1
    return n, p0, p1


def trim_face_surfaces(shape, name="", log=None):
    """rev3.8 해치 STEP 부풀음 수정 (2026-10-13 진단 hatch_diag F1): 불리언이 만든 작은 면도 inset 몸 곡면 전체 (둘레 320 × x 1–401 극점
    약 5.6 만) 를 들고 있어 STEP 이 면마다 그 곡면을 씀 (해치 B 1.5 GB). 면마다 그 면이 쓰는 UV 구간만 남긴 곡면으로 바꿈 — 형상 그대로.
    복사본에서 하고, BRepCheck 유효 · 솔리드 수 같음 · GK 부피 차 ≤ TRIM_VOL_REL 이 아니면 원래 형상을 돌려줌. → (형상, 정보 dict)"""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
    from OCP.BRepCheck import BRepCheck_Analyzer
    t0 = time.time()
    cp = BRepBuilderAPI_Copy(shape.wrapped, True, False).Shape()
    try:
        n, p0, p1 = _trim_faces_inplace(cp)
    except Exception as e:  # noqa: BLE001
        return shape, {"ok": False, "why": f"예외 {e}"}
    if n == 0:
        return shape, {"ok": True, "faces": 0}
    new = type(shape)(cp)
    why = None
    if not BRepCheck_Analyzer(cp).IsValid():
        why = "무효"
    elif _n_sol(new) != _n_sol(shape):
        why = "솔리드 수"
    else:
        v0, v1 = _gk_vol(shape), _gk_vol(new)
        if abs(v1 - v0) > TRIM_VOL_REL * max(v0, 1.0):
            why = f"부피 {v0:.1f} → {v1:.1f}"
    info = {"ok": why is None, "faces": n, "poles": [p0, p1], "t_s": round(time.time() - t0, 1)}
    if why:
        info["why"] = why
    if log:
        log(f"{name}: 면 곡면 자르기 {n} 면 · 극점 {p0} → {p1} " + ("OK" if why is None else f"안 씀 ({why})") + f" ({info['t_s']} s)")
    return (shape if why else new), info


def face_types(shape):
    """{'BSpline': n, 'Plane': n, ...} — 면 곡면 종류 (GeomAbs)"""
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_SurfaceType
    names = {getattr(GeomAbs_SurfaceType, k): k.replace("GeomAbs_", "") for k in dir(GeomAbs_SurfaceType) if k.startswith("GeomAbs_")}
    out = {}
    for f in shape.faces():
        t = names.get(BRepAdaptor_Surface(f.wrapped).GetType(), "?")
        out[t] = out.get(t, 0) + 1
    return out


# ================================================================ 외형 (OML)
class Oml:
    """rev3 동체 외형: 단면(shapely) · 로프트 · 표면 점/법선"""

    def __init__(self, g):
        from scipy.ndimage import gaussian_filter1d, maximum_filter1d
        self.g = g
        F = g.fus
        self.L = float(F.L)
        self.T = SKIN_T if SKIN_T else float(g.K.tF)
        self.c = float(g.wing.cr)
        self.xLE = float(g.wing.xLE)
        v = FI.values(g)
        self.fv = v
        self.x0, self.x1 = v["x0"], v["x1"]
        pts = g.wing_section_xz(0.0)
        i0 = min(range(len(pts)), key=lambda i: pts[i][0])
        up = sorted(pts[:i0 + 1], key=lambda p: p[0])
        lo = sorted(pts[i0:], key=lambda p: p[0])
        self._ux, self._uz = np.array([p[0] for p in up]), np.array([p[1] for p in up])
        self._lx, self._lz = np.array([p[0] for p in lo]), np.array([p[1] for p in lo])
        self.xw0, self.xw1 = float(min(p[0] for p in pts)), float(max(p[0] for p in pts))
        self.wup, self.wlo = g.wing_surf(0.0)
        self.z0 = float(F.st[0].zt)
        f = g.fus_at(XN_W)
        self._nW = (float(f.w), float(f.zb), float(f.rc))
        self._nT = float(g.fus_at(XN_T).zt)
        self._cache = {}
        # 새들(등 덮개) 윗선: 렌즈 윗면(y=0)을 SADDLE_COVER 덮도록 매끈하게 (목업 RootFillet.__init__ 와 같음)
        self.xg = np.arange(0.0, self.L + TAIL_EXT + 1.0, 1.0)
        top0 = np.array([self.base(x)[1] for x in self.xg])
        need = np.zeros_like(top0)
        for i, x in enumerate(self.xg):
            if self.x0 < x < self.x1:
                r = self.lens_z(x, np.array([0.0]))
                if r is not None and r[2][0]:
                    need[i] = max(0.0, r[0][0] + FI.SADDLE_COVER - top0[i])
        self.top0 = top0
        self.top = top0 + gaussian_filter1d(maximum_filter1d(need, 41), 12)

    # ---- 동체 기본 단면 (둥근 사각, 달걀 코) ----
    def base(self, x):
        """(w, zt, zb, rc) — 렌즈·덮개 없는 동체"""
        xc = min(max(x, 0.0), self.L)
        f = self.g.fus_at(xc)
        w, zt, zb, rc = float(f.w), float(f.zt), float(f.zb), float(f.rc)
        if xc < XN_W:
            e = math.sqrt(max(0.0, 1 - (1 - xc / XN_W) ** 2))
            wN, zbN, rcN = self._nW
            w = wN * e
            zb = self.z0 + (zbN - self.z0) * e
        if xc < XN_T:
            e = math.sqrt(max(0.0, 1 - (1 - xc / XN_T) ** 2))
            zt = self.z0 + (self._nT - self.z0) * e
        hh = (zt - zb) / 2
        if xc < XN_W:
            full = min(w, hh)
            rc = full + (min(self._nW[2], full) - full) * float(_ss(xc / XN_W)) if full > 0 else 0.0
        rc = max(0.5, min(rc, w, hh))
        return w, zt, zb, rc

    def zt(self, x):
        return float(np.interp(x, self.xg, self.top))

    # ---- 날개 뿌리 렌즈 (목업 RootFillet, CAD 좌표) ----
    def x_le(self, y):
        return np.array([FI.x_le(self.g, v) for v in np.atleast_1d(y)])

    def x_te(self, y):
        return np.array([FI.x_te(self.g, v) for v in np.atleast_1d(y)])

    def dz(self, x):
        if x < self.xLE:
            return -self.fv["le_droop"] * min((self.xLE - x) / self.fv["le_ext"], 1.0) ** FI.FIL_D_POW
        xte = self.xLE + self.c
        if x > xte:
            return float(_ss((x - xte) / 40.0)) * (self.base(x)[1] - self.base(xte)[1])
        return 0.0

    def umap(self, x, xl, xt):
        """x → 날개 시위 좌표 u (mm, 0..c). 0.3c~0.6c 는 그대로, 앞뒤는 늘린 시위 (Hermite, 목업과 같음)"""
        c = self.c
        xa, xb = FI.FIL_XA * c, FI.FIL_XB * c
        xm = x - self.xLE
        xl, xt = xl - self.xLE, xt - self.xLE
        u = np.full_like(xl, float(xm))
        h00 = lambda t: 2 * t ** 3 - 3 * t ** 2 + 1  # noqa: E731
        h10 = lambda t: t ** 3 - 2 * t ** 2 + t  # noqa: E731
        h01 = lambda t: -2 * t ** 3 + 3 * t ** 2  # noqa: E731
        h11 = lambda t: t ** 3 - t ** 2  # noqa: E731
        if xm < xa:
            h = xa - xl
            t = (xm - xl) / h
            u = h10(t) * h * (xa / h) + h01(t) * xa + h11(t) * h
        elif xm > xb:
            h = xt - xb
            t = (xm - xb) / h
            u = h00(t) * xb + h10(t) * h + h01(t) * c + h11(t) * h * ((c - xb) / h)
        return np.clip(u, 0, c)

    def cap_y(self, x):
        xm = x - self.xLE
        if xm < 0 or xm > self.c:
            return 1e4, 1e4 + 1
        w = float(_ss(xm / 25.0) * _ss((self.c - xm) / 25.0))
        ye = FI.FIL_YP + (FI.FIL_Y1 - FI.FIL_YP) * w
        return ye - (FI.FIL_Y1 - FI.FIL_YA), ye

    def y_end(self, x):
        xm = x - self.xLE
        if xm < 0 or xm > self.c:
            e = (-xm / self.fv["le_ext"]) if xm < 0 else ((xm - self.c) / self.fv["te_ext"])
            return FI.FIL_YP * math.sqrt(max(1 - math.sqrt(min(max(e, 0.0), 1.0)), 0.0))
        return self.cap_y(x)[1]

    def lens_z(self, x, y):
        xl, xt = self.x_le(y), self.x_te(y)
        ok = (x > xl) & (x < xt)
        if not ok.any():
            return None
        u = self.umap(x, xl, xt)
        xw = self.xw0 + u / self.c * (self.xw1 - self.xw0)
        un = u / self.c
        zz = self.dz(x)
        zu = np.interp(xw, self._ux, self._uz) + zz + 0.3 * un - FI.FIL_INSET
        zl = np.interp(xw, self._lx, self._lz) + zz - 0.3 * un + FI.FIL_INSET
        ya, ye = self.cap_y(x)
        t = np.clip((np.abs(y) - ya) / (ye - ya), 0, 1)
        k = np.sqrt(np.clip(1 - t * t, 0, 1))
        zm, hh = (zu + zl) / 2, (zu - zl) / 2
        zu, zl = zm + hh * k, zm - hh * k
        ok &= ((zu - zl) > 0.3) | ((t > 0.9) & (hh > 0.15))
        return zu, zl, ok

    def lens_poly(self, x):
        from shapely.geometry import Polygon
        if not (self.x0 < x < self.x1):
            return None
        ye = self.y_end(x)
        if ye < 2:
            return None
        y = ye * np.sin(np.linspace(0, np.pi / 2, 90))
        r = self.lens_z(x, y)
        if r is None:
            return None
        zu, zl, ok = r
        n = int(np.argmin(ok)) if not ok.all() else len(y)
        if n < 2:
            return None
        if n < len(y):
            d0, d1 = zu[n - 1] - zl[n - 1] - 0.3, zu[n] - zl[n] - 0.3
            f = float(np.clip(d0 / (d0 - d1), 0, 1)) if d0 != d1 else 0.0
            ys = y[n - 1] + f * (y[n] - y[n - 1])
            zs = (zu[n - 1] + zl[n - 1]) / 2 + f * ((zu[n] + zl[n]) / 2 - (zu[n - 1] + zl[n - 1]) / 2)
            if ys - y[n - 1] > 0.05:
                y, zu, zl = np.r_[y[:n], ys], np.r_[zu[:n], zs + 0.15], np.r_[zl[:n], zs - 0.15]
            else:
                y, zu, zl = y[:n], zu[:n], zl[:n]
        top = np.c_[np.r_[-y[::-1], y[1:]], np.r_[zu[::-1], zu[1:]]]
        bot = np.c_[np.r_[y[::-1], -y[1:]], np.r_[zl[::-1], zl[1:]]]
        P = Polygon(np.r_[top, bot])
        return P if P.is_valid else P.buffer(0)

    # ---- 단면 ----
    @staticmethod
    def rrect_poly(w, zt, zb, rc, n=240):
        from shapely.geometry import Polygon
        r = max(0.5, min(rc, w - 0.01, (zt - zb) / 2 - 0.01))
        pts = []
        q = n // 4
        for cy, cz, a0 in ((w - r, zt - r, 0.0), (-(w - r), zt - r, 90.0), (-(w - r), zb + r, 180.0), (w - r, zb + r, 270.0)):
            for k in range(q + 1):
                a = math.radians(a0 + 90.0 * k / q)
                pts.append((cy + r * math.cos(a), cz + r * math.sin(a)))
        return Polygon(pts).buffer(0)

    def section(self, x, inset=0.0):
        """닫기까지 한 2D 단면 (shapely Polygon, (y, z)) — inset 만큼 안쪽"""
        key = (round(x, 3), round(inset, 3))
        if key in self._cache:
            return self._cache[key]
        from shapely.geometry import Polygon
        w, zt0, zb, rc = self.base(x)
        U = self.rrect_poly(w, zt0, zb, rc)
        F0 = U
        zt = self.zt(x)
        if zt > zt0 + 0.3 and x > 1.0:              # 등 덮개 (새들): 타원 중심 zt0 − CAP_DROP, 반폭 0.8 w
            zc = zt0 - CAP_DROP
            a, b = CAP_K * w, zt - zc
            th = np.linspace(0, np.pi, 120)
            cap = Polygon(np.c_[np.r_[a * np.cos(th), [-a, a]], np.r_[zc + b * np.sin(th), [zc - 1, zc - 1]]])
            U = U.union(cap)
        Lp = self.lens_poly(x)
        if Lp is not None:
            U = U.union(Lp)
            if x < self.xLE:                         # LE 페어링 끝 부리(볼록) 둥글게 (목업과 같음, 시위 안 부리는 날개 속)
                r2 = FI.FIL_R_LE_NOSE * float(_ss((x - self.x0) / 12.0) * _ss((self.x1 - x) / 12.0))
                if r2 > 0.05:
                    Ub = U.buffer(-r2, quad_segs=16).buffer(r2, quad_segs=16)
                    if Ub.geom_type != "Polygon":
                        Ub = max(Ub.geoms, key=lambda q: q.area)
                    U = Ub.union(F0)
        if Lp is not None or zt > zt0 + 0.3:
            r = FI.radius(self.g, x)
            U = U.buffer(r, quad_segs=24).buffer(-r, quad_segs=24)
        if U.geom_type != "Polygon":
            U = max(U.geoms, key=lambda q: q.area)
        if inset > 0:
            U = U.buffer(-inset, quad_segs=16)
            if U.geom_type != "Polygon" and not U.is_empty:
                U = max(U.geoms, key=lambda q: q.area)
        self._cache[key] = U
        return U

    # ---- 표면 점 · 법선 ----
    def _cross(self, x, line, inset=0.0):
        P = self.section(min(max(x, 0.6), self.L + TAIL_EXT), inset)
        q = P.exterior.intersection(line)
        return [p for p in getattr(q, "geoms", [q]) if hasattr(p, "x")]

    def surf_top(self, x, y, inset=0.0):
        from shapely.geometry import LineString
        return max(p.y for p in self._cross(x, LineString([(y, -500), (y, 500)]), inset))

    def surf_bot(self, x, y, inset=0.0):
        from shapely.geometry import LineString
        return min(p.y for p in self._cross(x, LineString([(y, -500), (y, 500)]), inset))

    def surf_side(self, x, z, s, inset=0.0):
        """가로선 z 와 단면 s 쪽 경계의 |y|"""
        from shapely.geometry import LineString
        ys = [p.x for p in self._cross(x, LineString([(-500, z), (500, z)]), inset)]
        return max(ys) if s > 0 else -min(ys)

    def frame_top(self, x, y):
        """윗면 점 O 와 바깥 법선 n"""
        h = 0.8
        O = Vector(x, y, self.surf_top(x, y))
        a = Vector(2 * h, 0, self.surf_top(x + h, y) - self.surf_top(x - h, y))
        b = Vector(0, 2 * h, self.surf_top(x, y + h) - self.surf_top(x, y - h))
        n = a.cross(b).normalized()
        return O, (n if n.Z > 0 else -n)

    def frame_bot(self, x, y):
        h = 0.8
        O = Vector(x, y, self.surf_bot(x, y))
        a = Vector(2 * h, 0, self.surf_bot(x + h, y) - self.surf_bot(x - h, y))
        b = Vector(0, 2 * h, self.surf_bot(x, y + h) - self.surf_bot(x, y - h))
        n = a.cross(b).normalized()
        return O, (n if n.Z < 0 else -n)

    def frame_side(self, x, z, s):
        """옆면 점 O, x 접선 t, 바깥 법선 n"""
        h = 1.5
        O = Vector(x, s * self.surf_side(x, z, s), z)
        t = Vector(2 * h, s * (self.surf_side(x + h, z, s) - self.surf_side(x - h, z, s)), 0)
        v = Vector(0, s * (self.surf_side(x, z + h, s) - self.surf_side(x, z - h, s)), 2 * h)
        n = t.cross(v).normalized()
        return O, t.normalized(), (n if n.Y * s > 0 else -n)

    # ---- 로프트 ----
    GRID_HMIN, GRID_GROW, GRID_HMAX = 1.0, 0.25, 7.0   # HMIN 0.12 (목업) 이면 TE 근처 단면이 너무 촘촘해 안쪽 로프트가 꼬여 외피 불리언이 무효 (T 0.45, 2026-10-05 시험)

    def grid(self):
        """로프트 단면 x: 간격 h(x) = min(HMAX, HMIN + GROW·(가까운 기준점까지 거리)) — 이웃 간격 비가 작아
        로프트 스플라인이 출렁이지 않는다 (간격이 0.09 → 13 으로 튀면 안쪽 로프트가 바깥을 뚫음). 기준점 = 날개 LE · TE (렌즈 끝이
        빨리 움직임), 코 끝, 분할선"""
        if "grid" in self._cache:
            return self._cache["grid"]
        import iface_wing_fus as _IF
        L = self.L
        crit = [(self.xLE, self.GRID_HMIN), (self.xLE + self.c, self.GRID_HMIN), (0.0, 0.6),
                (self.x0, 1.0), (self.x1, 1.0)] + [(c, 1.5) for c in _IF.fus_cuts(self.g)]

        def h(x):
            return min(self.GRID_HMAX, min(h0 + self.GRID_GROW * abs(x - c) for c, h0 in crit))
        xs, x = [], 0.6
        while x < L:
            xs.append(round(x, 4))
            x += h(x)
        if L - xs[-1] < 0.5 * h(L):
            xs.pop()
        xs += [L, L + TAIL_EXT]
        xs = self._refine(xs)
        self._cache["grid"] = xs
        return xs

    def _refine(self, xs):
        """단면 사이 직선(ruled) 보간이 이론 단면 밖으로 REFINE_TOL 넘게 나가는 구간에 가운데 단면을 더함 (C5, 리뷰 D3:
        새들 덮개 모서리·LE/TE 페어링처럼 단면이 x 로 빨리 바뀌는 곳에서 1.4~2.0 mm 돌출이 나왔음)"""
        from shapely.geometry import Point
        from shapely import prepared
        samp = {}

        def S(x):
            if x not in samp:
                samp[x] = self.sample(x, 0.0)
            return samp[x]

        def bad(x0, x1):
            xm = 0.5 * (x0 + x1)
            P = self.section(xm).buffer(REFINE_TOL)
            pp = prepared.prep(P)
            mid = 0.5 * (S(x0) + S(x1))
            return any(not pp.contains(Point(y, z)) for y, z in mid[::2])
        out = [xs[0]]
        stack = list(zip(xs[:-1], xs[1:]))[::-1]
        while stack:
            x0, x1 = stack.pop()
            if x1 <= self.L and x1 - x0 > 2 * REFINE_HMIN and bad(x0, x1):
                xm = round(0.5 * (x0 + x1), 4)
                stack += [(xm, x1), (x0, xm)]
                continue
            out.append(x1)
        self.n_refined = len(out) - len(xs)
        return out

    def _half(self, poly):
        """좌우 대칭 단면의 오른쪽 반 경계 (아래 가운데 → 위 가운데) LineString"""
        from shapely.geometry import LineString, box as sbox
        from shapely.geometry.polygon import orient
        E = np.asarray(orient(poly, 1.0).exterior.coords)[:-1]
        zmin, zmax = E[:, 1].min(), E[:, 1].max()
        cutl = poly.exterior.intersection(LineString([(0, zmin - 50), (0, zmax + 50)]))
        zs = sorted(q.y for q in getattr(cutl, "geoms", [cutl]) if hasattr(q, "y"))
        zb, zt = zs[0], zs[-1]
        R = poly.intersection(sbox(0, zmin - 50, 1e4, zmax + 50))
        if R.geom_type != "Polygon":
            R = max(R.geoms, key=lambda q: q.area)
        Er = np.asarray(orient(R, 1.0).exterior.coords)[:-1]
        on_axis = np.abs(Er[:, 0]) < 1e-6
        i0 = int(np.argmin(np.where(on_axis, np.abs(Er[:, 1] - zb), 1e9)))
        Er = np.roll(Er, -i0, axis=0)
        i1 = int(np.argmin(np.where(np.abs(Er[:, 0]) < 1e-6, np.abs(Er[:, 1] - zt), 1e9)))
        return LineString(Er[: i1 + 1])

    def sample(self, x, inset):
        """단면 점 N_SEC 개: 아래 가운데에서 시작해 반시계, 좌우 거울 (목업 arc_sample).
        바깥(inset 0)은 호 길이 같은 간격. 안쪽은 바깥 점을 안쪽 경계에 투영한 위치(단조) — 점 i ↔ 점 i 가
        바깥과 같은 곳을 가리켜 로프트가 꼬이거나 바깥으로 부풀지 않는다 (얇은 렌즈 끝이 buffer(−T) 로 사라져도)."""
        from shapely.geometry import Point
        m = N_SEC // 2
        Ho = self._half(self.section(x, 0.0))
        P = np.array([Ho.interpolate(t).coords[0] for t in np.linspace(0, Ho.length, m + 1)])
        if inset > 0:
            Hi = self._half(self.section(x, inset))
            s = np.array([Hi.project(Point(p)) for p in P])
            s[0], s[-1] = 0.0, Hi.length
            eps = Hi.length / (m * 50.0)
            for i in range(1, m + 1):
                s[i] = max(s[i], s[i - 1] + eps)
            s = np.minimum(s, Hi.length)
            for i in range(m - 1, 0, -1):
                s[i] = min(s[i], s[i + 1] - eps)
            P = np.array([Hi.interpolate(t).coords[0] for t in s])
        P[0, 0] = P[-1, 0] = 0.0
        Lh = P[1:-1][::-1] * [-1, 1]
        return np.r_[P, Lh]

    def inner_poly(self, x, inset, centre=False):
        """안쪽 단면: 바깥 단면(합친 조각이면 날개 띠 포함)을 inset 만큼 줄이고 0.4 로 열기·닫기 (얇은 렌즈·TE 끝 부리를 지워
        안쪽 로프트가 바깥에 붙거나 꼬이지 않게 — 옛 방식의 꼬리 열린 모서리 383 원인)"""
        from shapely.geometry import box as sbox
        P = self.section_c(x) if centre else self.section(x)
        Q = P.buffer(-inset, quad_segs=16)
        if centre:
            yc = IF.STUB_FACE_Y - IF.END_RIB
            Q = Q.intersection(sbox(-yc, -500, yc, 500))
        Q = Q.buffer(-INNER_OPEN, quad_segs=8).buffer(INNER_OPEN, quad_segs=8)
        if Q.geom_type != "Polygon":
            Q = max(Q.geoms, key=lambda q: q.area)
        return Q

    def section_c(self, x):
        """합친 중앙 조각 단면 = 동체 단면 ∪ 날개 띠 (|y| ≤ STUB_FACE_Y, 직사각 날개라 x 마다 위·아래 z 하나)"""
        from shapely.geometry import box as sbox
        P = self.section(x)
        if self.xw0 < x < self.xw1:
            zu, zl = float(self.wup(x)), float(self.wlo(x))
            if zu - zl > 0.05:
                P = P.union(sbox(-IF.STUB_FACE_Y, zl, IF.STUB_FACE_Y, zu))
        return P

    def inner_pts(self, x, inset, centre=False):
        m = N_SEC // 2
        H = self._half(self.inner_poly(x, inset, centre))
        P = np.array([H.interpolate(t).coords[0] for t in np.linspace(0, H.length, m + 1)])
        P[0, 0] = P[-1, 0] = 0.0
        return np.r_[P, P[1:-1][::-1] * [-1, 1]]

    def mbody(self, inset=0.0):
        """닫힌 메시 (manifold): inset 0 = 바깥 OML (x NOSE_X0 .. L+2), inset > 0 = 안쪽 (코 앞 xi 평면 마개)"""
        key = ("mbody", round(inset, 3))
        if key not in self._cache:
            t0 = time.time()
            xs = self.grid()
            if inset <= 0:
                secs = [(NOSE_X0, self.sample(NOSE_X0, 0.0))] + [(x, self.sample(x, 0.0)) for x in xs]
                self.nose = f"flat cap x {NOSE_X0}"
            else:
                xi = 1.5 + 2.5 * inset
                secs = [(x, self.inner_pts(x, inset)) for x in [xi] + [x for x in xs if x > xi + 1.0]]
            self._cache[key] = ring_mesh(secs)
            self._cache[("t", round(inset, 3))] = round(time.time() - t0, 1)
        return self._cache[key]

    def mcav(self, a, b):
        """합친 중앙 조각의 속 (동체 속 + 날개 뿌리 속 한 공간, 끝 리브 END_RIB 남김) — 닫힌 메시.
        (옛 방식: 날개 W − 날개 속 cav 불리언이 듣지 않아 날개 뿌리 끝 30 mm 가 꽉 찬 덩어리 → 리뷰 D1)"""
        key = ("mcav", round(a, 3), round(b, 3))
        if key not in self._cache:
            xs = [a - 1.0] + [x for x in self.grid() if a - 0.5 < x < b + 0.5] + [b + 1.0]
            self._cache[key] = ring_mesh([(x, self.inner_pts(x, self.T, centre=True)) for x in xs])
        return self._cache[key]

    # ---- NURBS (rev3.2) ----
    def sample_proj(self, x, inset=0.0, centre=False, n=None):
        """NURBS 단면 점 n 개 (아래 가운데에서 반시계, 좌우 거울). 바깥 = 호 길이 같은 간격. 안쪽 = inner_poly (buffer(−inset) + 0.4
        열기·닫기) 경계 위, 바깥 점의 투영 위치와 같은 간격을 PROJ_MIX 로 섞은 위치 (단조) — 바깥과 거의 같은 매개변수 대응."""
        from shapely.geometry import Point
        m = (n or NURBS_NS) // 2
        Ho = self._half(self.section_c(x) if centre else self.section(x))
        P = np.array([Ho.interpolate(t).coords[0] for t in np.linspace(0, Ho.length, m + 1)])
        if inset > 0:
            Hi = self._half(self.inner_poly(x, inset, centre))
            s = np.array([Hi.project(Point(p)) for p in P])
            s[0], s[-1] = 0.0, Hi.length
            s = np.maximum.accumulate(np.minimum(s, Hi.length))
            s = (1.0 - PROJ_MIX) * s + PROJ_MIX * np.linspace(0, Hi.length, m + 1)
            P = np.array([Hi.interpolate(t).coords[0] for t in s])
        P[0, 0] = P[-1, 0] = 0.0
        return np.r_[P, P[1:-1][::-1] * [-1, 1]]

    def nsurf(self, inset=0.0, centre=None):
        """inset 곡면 (동체 전체 길이, 캐시). centre=(a, b) 이면 합친 중앙 조각 속 (날개 띠 포함) [a−1, b+1].
        → (Geom_BSplineSurface, x 첫, x 끝)"""
        key = ("nsurf", round(inset, 3), centre and (round(centre[0], 3), round(centre[1], 3)))
        if key not in self._cache:
            t0 = time.time()
            xs = self.grid()
            if centre:
                a, b = centre
                X = [a - 1.0] + [x for x in xs if a - 0.5 < x < b + 0.5] + [b + 1.0]
            elif inset <= 0:
                X = [NOSE_X0] + list(xs)
                self.nose = f"flat cap x {NOSE_X0}"
            else:
                xi = 1.5 + 2.5 * inset
                X = [xi] + [x for x in xs if x > xi + 1.0]
            fixed = []

            def fit(x):
                Q = self.sample_proj(x, inset, bool(centre))
                for lam in (NURBS_LAM, 1e-3, 1e-2, 1e-1, 1.0):     # 맞춤 곡선에 고리(자기 교차)가 생기면 더 매끈하게
                    C = fit_matrix(lam=lam) @ Q
                    if _simple(C):
                        break
                if lam != NURBS_LAM:
                    fixed.append((round(x, 1), lam))
                return C
            P = [fit(x) for x in X]
            if inset <= 0 and not centre:       # 단면 사이 (PCHIP) 곡면이 이론 단면 밖으로 NURBS_TOL 넘으면 가운데 단면 추가 (C5)
                X, P = self._refine_nurbs(list(X), P, fit)
            P = np.array(P)
            S = bspline_surface(X, P)
            loops = [round(x, 1) for x in _mid_loops(X, P)]
            if fixed or loops:
                OP_LOG.append(f"NURBS 곡면 inset {inset:g}{' (centre)' if centre else ''}: 맞춤 매끈함 올린 단면 {fixed}, "
                              f"단면 사이 고리 {loops}")
            self._cache[key] = (S, float(X[0]), float(X[-1]))
            self._cache[("t", round(inset, 3) if not centre else "centre")] = round(time.time() - t0, 1)
        return self._cache[key]

    def _refine_nurbs(self, X, P, fit, passes=4):
        """가운데 x 의 곡면 곡선 (Hermite 가운데) 점이 이론 단면(section) 밖으로 NURBS_TOL 넘게 나간 구간에 단면을 더함"""
        from scipy.interpolate import PchipInterpolator
        from shapely import prepared
        from shapely.geometry import Point
        n = P[0].shape[0]
        E = _pbasis(n * 2, n)
        added = 0
        for _ in range(passes):
            A = np.array(P)
            sl = PchipInterpolator(np.asarray(X), A, axis=0).derivative()(np.asarray(X))
            new = []
            for j in range(len(X) - 1):
                h = X[j + 1] - X[j]
                if h < 2 * REFINE_HMIN or X[j + 1] > self.L:
                    continue
                xm = 0.5 * (X[j] + X[j + 1])
                C = E @ (0.5 * (A[j] + A[j + 1]) + h * (sl[j] - sl[j + 1]) / 8.0)
                pp = prepared.prep(self.section(xm).buffer(NURBS_TOL))
                if any(not pp.contains(Point(y, z)) for y, z in C):
                    new.append(xm)
            if not new:
                break
            for xm in new:
                k = int(np.searchsorted(X, xm))
                X.insert(k, round(xm, 4))
                P.insert(k, fit(xm))
            added += len(new)
        self.n_refined_nurbs = added
        return X, P

    def bbody(self, inset, xa, xb):
        """NURBS inset 외형의 x 구간 솔리드 (곡면 범위로 잘림)"""
        S, x0, x1 = self.nsurf(inset)
        xa, xb = max(xa, x0), min(xb, x1)
        key = ("bbody", round(inset, 3), round(xa, 3), round(xb, 3))
        if key not in self._cache:
            Sx = S.Copy()                      # 그 구간 극점만 (knot 삽입 = 같은 곡면) — 면 데이터·메시·STEP 크기를 줄임
            u0, u1, _, _ = S.Bounds()
            Sx.CheckAndSegment(u0, u1, float(xa), float(xb))
            self._cache[key] = surface_solid(Sx, xa, xb)
        return self._cache[key]

    def bcav(self, a, b):
        """합친 중앙 조각의 속 (NURBS) = 동체 속 (inset T, 렌즈·필렛 속 포함) ∪ 날개 띠 속 (y=0 익형을 T 안쪽 + 0.4 열기·닫기,
        |y| ≤ 끝면 − 끝 리브 로 y 방향 밀기). mcav (날개 띠를 합친 단면을 x 로 로프트) 와 같은 공간이지만, 띠가 TE·LE 에서 사라지는
        x 구간의 접힌 곡면이 없다 (그 곡면은 BRepMesh 가 0.02 에서 끝나지 않았음, 2026-10-06 시험)."""
        key = ("bcav", round(a, 3), round(b, 3))
        if key not in self._cache:
            from build123d import Edge
            from shapely.geometry import Polygon
            Pw = Polygon(self.g.wing_section_xz(0.0)).buffer(0).buffer(-self.T, quad_segs=16)
            Pw = Pw.buffer(-WI_OPEN, quad_segs=8).buffer(WI_OPEN, quad_segs=8)
            if Pw.geom_type != "Polygon":
                Pw = max(Pw.geoms, key=lambda q: q.area)
            yc = IF.STUB_FACE_Y - IF.END_RIB
            ring = Pw.exterior
            pts = [Vector(ring.interpolate(t).coords[0][0], -yc, ring.interpolate(t).coords[0][1])
                   for t in np.linspace(0, ring.length, WI_N + 1)[:-1]]
            Wi = Solid.extrude(Face(Wire([Edge.make_spline(pts, periodic=True)])), Vector(0, 2 * yc, 0))
            self._cache[key] = k_add(self.bbody(self.T, a - 1.0, b + 1.0), Wi)
        return self._cache[key]

    def hw(self, x):
        """해치 개구부 반폭 (fus_common.Fus.hw 와 같은 식: 동체 반폭 − 6)"""
        return max(4.0, float(self.g.fus_at(x).w) - 6.0)

    def outline_prism(self, d, xa, xb, z0=0.0, z1=200.0, step=4.0):
        """해치 평면 윤곽 (|y| < hw + d) 프리즘. NURBS: 옆선 = 스플라인 (평면 조각 면 대신 매끈한 옆면 2)"""
        from build123d import Edge
        n = max(8, int(math.ceil((xb - xa) / step)))
        xs = [xa + (xb - xa) * i / n for i in range(n + 1)]
        up = [Vector(x, self.hw(x) + d, z0) for x in xs]
        lo = [Vector(x, -(self.hw(x) + d), z0) for x in reversed(xs)]
        if is_nurbs():
            w = Wire([Edge.make_spline(up), Edge.make_line(up[-1], lo[0]), Edge.make_spline(lo), Edge.make_line(lo[-1], up[0])])
            return Solid.extrude(Face(w), Vector(0, 0, z1 - z0))
        return Solid.extrude(Face(Wire.make_polygon(up + lo, close=True)), Vector(0, 0, z1 - z0))




# ================================================================ 분할면 겹침 이음 (항목 A · B · H · I, REV3 4-2 7번)
# 자리(site) 3곳 = 좌우 옆면 (평평한 구간 가운데 z, 나사 2개 = z ± Z_SEP) + 바닥 (y = 0 중심, 나사 2개 = y ± BOT_Y, 리뷰 D4).
# 치수는 날개 이음과 같음 (iface_wing_node P·TT·LT·VI·LA·CLR).
#   A (혀): 분할면에서 상대 조각 속으로 LT 나온 판 (겉면에서 P 안쪽, 두께 TT) + 자기 조각 속 닻 (겉면까지 채움, 끝 45°).
#           인서트 Ø4.2×6.7 막힌 구멍을 혀 바깥면에서 안쪽 법선으로.
#   B (덮개): 외피를 그 자리만 P 두껍게 한 패드 (끝 45°) + 카운터보어 Ø6×3.2 · 통과 Ø3.5 · 맞닿는 면 0.4 릴리프.
#           M3×8 이 겉면 바깥에서 겉면 법선으로 곧게 (머리는 겉면 아래 = 돌출 없음, 드라이버 경로 = 기체 밖).
LAP_P, LAP_TT, LAP_LT, LAP_VI, LAP_LA = LJ.P, LJ.TT, LJ.LT, LJ.VI, LJ.LA
LAP_CLR, LAP_PAST, LAP_RELIEF = LJ.CLR, LJ.PAD_PAST, LJ.RELIEF
LAP_TW = 13.0           # 인서트 하나당 혀 폭
LAP_PW = 15.0           # 인서트 하나당 패드 폭
Z_SEP = 8.5             # 옆면 나사 2개 = 가운데 z ± Z_SEP
BOT_Y = 12.0            # 바닥 나사 2개 = y ± BOT_Y (배터리 받침 리브 y ±26 안쪽, 바닥 평평한 반폭 ≥ 20 안)
LAP_SCREW = 8           # M3×8: 머리 자리 3.2 → 끝 11.2, 인서트 입구 5.2 → 물림 6.0
PRINT_UP_X = {"fus_nose_1": -1.0, "fus_nose_2": 1.0, "fus_centre": -1.0, "fus_tail": -1.0}   # 출력 위쪽 = 모델 ±x (parts_fuselage.ORIENT)


def joint_dir(cuts, xc0, c):
    """분할면 c 의 혀 방향 σ: −1 = 뒤 조각 앞끝에 혀, +1 = 앞 조각 뒤끝에 혀, 0 = 이음판 (양쪽 B).
    합친 조각 앞뒤는 B (x 236.5 + 혀 > 240) → 코 마지막 조각 뒤끝 혀(+1), 꼬리 앞끝 혀(−1), 나머지 코 이음은 이음판
    (코 1 은 뒤 분할면, 코 2 는 앞 분할면을 베드에 두고 출력하므로 x 207 에는 혀를 내밀 수 없음)."""
    nose = [q for q in cuts if q < xc0 - 1e-6]
    if abs(c - xc0) < 1e-6:
        return +1 if nose else 0
    if c > xc0 + 1e-6:
        return -1
    return 0


def lap_mid_z(oml, c, half=20.0):
    lo, hi = -1e9, 1e9
    for k in range(9):
        x = min(max(c - half + 2 * half * k / 8, 1.0), oml.L)
        w, zt, zb, rc = oml.base(x)
        lo, hi = max(lo, zb + rc), min(hi, zt - rc)
    return (lo + hi) / 2, (hi - lo) / 2


def _sites(oml, c, sig):
    """[site] — 인서트 축 x = c + σ·VI. site = dict(key, O 겉면 점, t 겉면 x 접선, nin 안쪽 법선, u 폭 방향, offs 나사 u 위치,
    h 혀 반폭, hp 패드 반폭, head 머리 쪽 겉면 이름)"""
    key = ("sites", round(c, 3), sig)
    if key in oml._cache:
        return oml._cache[key]
    zm, _ = lap_mid_z(oml, c)
    xs = c + sig * LAP_VI
    out = []
    for s in (1, -1):
        O, t, n = oml.frame_side(xs, zm, s)
        out.append({"key": "R" if s > 0 else "L", "O": O, "t": t, "nin": -n, "u": Vector(0, 0, 1), "offs": (Z_SEP, -Z_SEP),
                    "h": Z_SEP + LAP_TW / 2, "hp": Z_SEP + LAP_PW / 2, "head": "side"})
    hh = 0.8
    O = Vector(xs, 0.0, oml.surf_bot(xs, 0.0))
    t = Vector(2 * hh, 0, oml.surf_bot(xs + hh, 0.0) - oml.surf_bot(xs - hh, 0.0)).normalized()
    out.append({"key": "B", "O": O, "t": t, "nin": Vector(-t.Z, 0, t.X), "u": Vector(0, 1, 0), "offs": (BOT_Y, -BOT_Y),
                "h": BOT_Y + LAP_TW / 2, "hp": BOT_Y + LAP_PW / 2, "head": "lower"})
    oml._cache[key] = out
    return out


def _ins_tag(st, k, off):
    if st["key"] == "B":
        return f"B{'R' if off > 0 else 'L'}"
    return f"{st['key']}{k + 1}"


def _lprism(st, sig, vw, u0, u1):
    """국소 (v, w) 다각형 (v = 분할면 쪽 x 접선 방향 거리 − VI, w = 겉면에서 안쪽 깊이) → u 방향 u0..u1"""
    O, t, nin, u = st["O"], st["t"], st["nin"], st["u"]
    pts = [O + t * (sig * v) + nin * w + u * u0 for v, w in vw]
    return Solid.extrude(Face(Wire.make_polygon(pts, close=True)), u * (u1 - u0))


LAP_RAMP_T = 2.0        # 혀 닻 = 45° 경사 벽 두께 (옛 꽉 찬 삼각 닻 대신 — 혀 하나 약 −9 g, 출력 시 오버행 45°)


def lap_tongue(oml, c, sig):
    """혀 판 (상대 조각 속 LT + 자기 조각 속 LA) + 판 끝에서 겉면으로 내려가는 45° 경사 벽 (닻).
    자기 조각 쪽 겉면 깊이 P 안은 상대 조각 외피와 겹치지 않게 분할면에서 자름 (리뷰 후 겹침 점검)."""
    import fus_common as fc
    P, TT, LT, LA, VI = LAP_P, LAP_TT, LAP_LT, LAP_LA, LAP_VI
    k = LAP_RAMP_T * math.sqrt(2)
    vw = [(LT, P), (LT, P + TT), (-LA, P + TT), (-LA - (P + TT + 3.0), -3.0), (-LA - (P + TT + 3.0) + k, -3.0),
          (-LA - TT + k, P)]
    sh = [_lprism(st, sig, [(v - VI, w) for v, w in vw], -st["h"], st["h"]) for st in _sites(oml, c, sig)]
    x0, x1 = sorted((c - sig * (LA + P + TT + 5.0), c + sig * (LT + 2.0)))
    if is_nurbs():
        # → (자기 조각 속: 몸이 저절로 자름, 분할면 너머: 상대 조각 속 깊이 P 안쪽만 = ∩ inset P 외형)
        xo0, xo1 = sorted((c - sig * 0.5, c + sig * (LT + 2.0)))
        own = [k_int(s, k_slab(x0, x1)) for s in sh]
        out = k_int(k_add(None, *[k_int(s, k_slab(xo0, xo1)) for s in sh]), oml.bbody(P, xo0 - 1.0, xo1 + 1.0))
        return own, out
    M = clip_o(oml, fc.fuse(None, *sh), x0, x1)
    xa, xb = sorted((c, c + sig * (LT + 5.0)))
    M = M - ((oml.mbody(0.0) - oml.mbody(P)) ^ m_slab(xa, xb))
    return M, M


def lap_insert_sites(oml, c, sig):
    out = []
    for st in _sites(oml, c, sig):
        for k, off in enumerate(st["offs"]):
            out.append((_ins_tag(st, k, off), st["O"] + st["u"] * off + st["nin"] * LAP_P, st["nin"]))
    return out


def bottom_lap_top(oml, c):
    """분할면 c 바닥 이음(혀·이음판)의 가장 높은 z (배터리 바닥이 이보다 위여야 함). rev3.8 BOND: 슬리브·띠 바닥 윗면"""
    if bond_on():
        return bond_bottom_top(oml, c)
    zs = []
    for sig in (-1, 1):
        st = next(q for q in _sites(oml, c, sig) if q["key"] == "B")
        zs.append(st["O"].Z + (LAP_P + LAP_TT + LAP_CLR) * st["nin"].Z)
    return max(zs)


def lap_pad(oml, c, sig):
    import fus_common as fc
    P, LT, VI = LAP_P, LAP_LT, LAP_VI
    vp = LT + LAP_CLR + LAP_PAST
    vw = [(0.0, -3.0), (0.0, P), (vp, P), (vp + P + 3.0, -3.0)]
    sh = [_lprism(st, sig, [(v - VI, w) for v, w in vw], -st["hp"], st["hp"]) for st in _sites(oml, c, sig)]
    x0, x1 = sorted((c, c + sig * (vp + P + 6.0)))
    return clip_o(oml, fc.fuse(None, *sh), x0, x1)


def lap_envelope(oml, c, sig):
    import fus_common as fc
    P, TT, LT, VI, C = LAP_P, LAP_TT, LAP_LT, LAP_VI, LAP_CLR
    vw = [(-1.0, P), (LT + C, P), (LT + C, P + TT + C), (-1.0, P + TT + C)]
    return fc.fuse(None, *[_lprism(st, sig, [(v - VI, w) for v, w in vw], -st["h"] - C, st["h"] + C) for st in _sites(oml, c, sig)])


def lap_screw_cuts(oml, c, sig, hwl, tag):
    out = []
    r = cl.SCREW_D / 2
    for st in _sites(oml, c, sig):
        n = st["nin"]
        for k, off in enumerate(st["offs"]):
            p = st["O"] + st["u"] * off
            it = _ins_tag(st, k, off)
            jid = f"fus-lap-x{c:.0f}-{tag}{it}"
            where = "아랫면 바깥에서 위로" if st["key"] == "B" else "옆면 바깥에서"
            out.append(cl.clearance_hole(p, n, length=LAP_P, counterbore=True, log=hwl, id=jid, screw_len=LAP_SCREW,
                                         head_surface=st["head"],
                                         label=f"M3×{LAP_SCREW} 동체 분할면 겹침 이음 x {c:.1f} ({where} 곧게, 머리 Ø6×3.2 묻힘)"))
            out.append(Solid.make_cone(r, r + LAP_RELIEF + 0.3, LAP_RELIEF + 0.3, Plane(origin=p + n * (LAP_P - LAP_RELIEF), z_dir=n)))
    return out


def apply_lap(oml, d, cuts, xc0, c, side, notes):
    """조각 d 의 분할면 c 에 겹침 이음 (모아 두었다가 parts_fuselage.finish 가 한 번에). side = 'front' / 'rear'"""
    sig = joint_dir(cuts, xc0, c)
    to_me = -1 if side == "rear" else +1
    hwl = d["hw"]
    if sig == -to_me:                                  # A: 혀가 이 조각에서 상대 쪽으로
        own, out = lap_tongue(oml, c, sig)
        d.setdefault("add", []).append(own)
        d.setdefault("add_out", []).append(out)
        for tag, p, dd in lap_insert_sites(oml, c, sig):
            d.setdefault("tools", []).append(cl.insert_hole(p, dd, log=hwl, label=f"M3 인서트 동체 겹침 이음 혀 x {c:.1f}"))
            hwl.items[-1]["id"] = f"fus-lap-x{c:.0f}-{tag}-ins"
            d["ins"].append((tuple(p), tuple(dd)))
        notes.append(f"x {c:.1f} 이음 A (혀): 좌우 옆면 혀 {LAP_TW + 2 * Z_SEP:g} + 바닥 혀 {LAP_TW + 2 * BOT_Y:g} "
                     f"(길이 {LAP_LT:g}, 두께 {LAP_TT:g}, 겉면 안쪽 {LAP_P:g}), 인서트 2+2+2")
    else:                                              # B: 혀·이음판이 이 조각 속으로
        d.setdefault("add", []).append(lap_pad(oml, c, to_me))
        d.setdefault("pre_tools", []).append(lap_envelope(oml, c, to_me))
        d.setdefault("tools", []).extend(lap_screw_cuts(oml, c, to_me, hwl, "F" if side == "rear" else "B"))
        notes.append(f"x {c:.1f} 이음 B ({'이음판' if sig == 0 else '혀'} 를 덮음): 옆면·바닥 패드 {LAP_P:g}, "
                     f"M3×{LAP_SCREW} 옆면 2+2 + 바닥 2 (겉면 바깥에서 곧게)")


def joiner_plate(oml, c, key):
    """이음판 (σ = 0 분할면): 앞·뒤 조각 패드 안쪽에 걸치는 판, 인서트 4 — 따로 출력, 바깥면을 베드에.
    key = 'R' / 'L' (옆면) / 'B' (바닥, 리뷰 D4)"""
    import fus_common as fc
    from build123d import Rot
    P, TT, LT, VI = LAP_P, LAP_TT, LAP_LT, LAP_VI
    hwl = cl.HwLog()
    ins, sh, tools = [], [], []
    for sig in (-1, 1):
        st = next(q for q in _sites(oml, c, sig) if q["key"] == key)
        sh.append(_lprism(st, sig, [(v - VI, w) for v, w in [(-0.5, P), (LT, P), (LT, P + TT), (-0.5, P + TT)]], -st["h"], st["h"]))
    J = fc.fuse(None, *sh)
    for sig in (-1, 1):
        for tag, p, dd in lap_insert_sites(oml, c, sig):
            if tag[0] == key:
                tools.append(cl.insert_hole(p, dd, log=hwl, label=f"M3 인서트 이음판 x {c:.1f}"))
                hwl.items[-1]["id"] = f"fus-lap-x{c:.0f}-{'F' if sig < 0 else 'B'}{tag}-ins"
                ins.append((tuple(p), tuple(dd)))
    J = fc.cut(J, fc.fuse(None, *tools))
    name = f"fus_joiner_x{c:.0f}_{key}"
    where = {"R": "오른쪽 옆면", "L": "왼쪽 옆면", "B": "바닥"}[key]
    w = 2 * (Z_SEP if key != "B" else BOT_Y) + LAP_TW
    meta = {"x_range": [round(c - LT, 2), round(c + LT, 2)], "print": "바깥면을 베드에 — 인서트 축 = 출력 Z, 서포트 없음",
            "notes": [f"동체 분할면 x {c:.1f} 이음판 ({where}): {2 * LT:g}×{w:g}×{TT:g}, 인서트 4. "
                      f"두 코 조각 패드 안쪽에 얹혀 M3×{LAP_SCREW} 4개로 조임 (채움 100 %)"]}
    orient = Rot(0, 0, 0) if key == "B" else Rot(90 * (-1 if key == "R" else 1), 0, 0)
    return fc.Part(name, J, "PLA", "shell", orient, hwl, inserts=ins, meta=meta)


RING_CLR = 0.3          # U 커플러 띠 ↔ 외피 안쪽면 틈
RING_T = 1.2            # U 커플러 띠 두께 (벽 3줄)
RING_WEB = 2.0          # 패드 옆 세로 턱 폭 (띠 → 블록)
RING_WEB_T = 3.0        # 패드 위 연결판 두께 (블록 끝 → 세로 턱)


def joiner_ring(oml, c):
    """U 커플러 링 (σ = 0 분할면, CR-J1 2026-10-10 사용자 결정): 옛 이음판 3장 (R · L · B) 을 외피 안쪽 둘레 띠로 이어 한 부품.
    띠 = 외피 안쪽 (inset SKIN_T + RING_CLR) 을 따라 두께 RING_T, x c ± LT (두 코 조각 속 반씩) → 끼우면 단면이 저절로 맞음.
    이음 블록 3곳 = 옛 이음판과 같은 자리·두께 (패드 위 P..P+TT, 인서트 2+2+2 · 2+2+2) → 나사·패드·드라이버 경로 그대로.
    패드 자리 (w 0..P) 는 띠를 비움, 패드 옆에 턱 RING_WEB 로 띠 ↔ 블록을 이음. 위 (해치 자리) 는 옆 블록 위 + 턱에서 끊어 U.
    출력: 분할면 쪽 끝 (x c + LT) 을 베드에 세워 (높이 2·LT 27), 인서트 구멍은 수평 → 티어드롭."""
    import fus_common as fc
    P, TT, LT, VI = LAP_P, LAP_TT, LAP_LT, LAP_VI
    ri = SKIN_T + RING_CLR
    hwl = cl.HwLog()
    ins, blocks, webs, keep = [], [], [], []
    for sig in (-1, 1):
        for st in _sites(oml, c, sig):
            blocks.append(_lprism(st, sig, [(v - VI, w) for v, w in [(-0.5, P), (LT, P), (LT, P + TT), (-0.5, P + TT)]], -st["h"], st["h"]))
            e = st["hp"] + LAP_CLR
            keep.append(_lprism(st, sig, [(v - VI, w) for v, w in [(-1.0, -3.0), (LT + 1.0, -3.0), (LT + 1.0, P), (-1.0, P)]], -e, e))
            for sg in (1, -1):        # 블록 끝 → 패드 위 얇은 판 (두께 RING_WEB_T) → 패드 옆 세로 턱 → 띠 (감량: 옛 턱은 블록 두께 전체)
                a, b = sorted((sg * (st["h"] - 0.5), sg * (e + RING_WEB)))
                webs.append(_lprism(st, sig, [(v - VI, w) for v, w in [(-0.5, P), (LT, P), (LT, P + RING_WEB_T), (-0.5, P + RING_WEB_T)]], a, b))
                a, b = sorted((sg * e, sg * (e + RING_WEB)))
                webs.append(_lprism(st, sig, [(v - VI, w) for v, w in [(-0.5, -3.0), (LT, -3.0), (LT, P + RING_WEB_T), (-0.5, P + RING_WEB_T)]], a, b))
    band = k_sub(k_body(oml, ri, c - LT, c + LT), k_body(oml, ri + RING_T, c - LT - 1.0, c + LT + 1.0))
    band = k_add(band, *webs)
    band = k_sub(band, *keep)
    J = k_add(band, *blocks)
    J = k_int(J, k_body(oml, ri, c - LT, c + LT))
    zm, _ = lap_mid_z(oml, c)
    side = next(q for q in _sites(oml, c, 1) if q["key"] == "R")
    ztop = zm + side["hp"] + LAP_CLR + RING_WEB
    J = k_sub(J, k_box(c - 2 * LT, c + 2 * LT, -300.0, 300.0, ztop, ztop + 400.0))
    tools = []
    for sig in (-1, 1):
        for tag, pp, dd in lap_insert_sites(oml, c, sig):
            tools.append(cl.insert_hole(pp, dd, log=hwl, label=f"M3 인서트 U 커플러 링 x {c:.1f}"))
            hwl.items[-1]["id"] = f"fus-lap-x{c:.0f}-{'F' if sig < 0 else 'B'}{tag}-ins"
            ins.append((tuple(pp), tuple(dd)))
    up = (PRINT_UP_X["fus_nose_1"], 0.0, 0.0)
    J = k_sub(J, *tools, *teardrop_tools(hwl.items, up))
    name = f"fus_coupler_x{c:.0f}"
    rule = cl.LIGHT_RULES["block"]
    blk_v = sum(k_volume(q) for q in blocks)
    meta = {"x_range": [round(c - LT, 2), round(c + LT, 2)], "print": "x 축을 세워 (분할면 쪽 끝을 베드에), 인서트 구멍 티어드롭, 서포트 없음",
            "light": {"wall": rule["wall"], "infill": rule["infill"], "rule": "LIGHT_RULES block"},
            "modifier_100": {"blocks_mm3": round(blk_v, 1), "note": "이음 블록 6 (인서트 12 둘레) 채움 100 % — out/stl/fus_coupler_x207__mod100.stl"},
            "notes": [f"동체 분할면 x {c:.1f} U 커플러 링 (CR-J1): 띠 {RING_T:g} (외피 안쪽 + {RING_CLR:g} 틈) + 이음 블록 3곳 {TT:g} "
                      f"(옛 이음판 R·L·B 자리), 인서트 6+6, 위는 해치 자리라 z {ztop:.1f} 에서 끊음 (U). "
                      f"두 코 조각 패드에 M3×{LAP_SCREW} 12개. light: 벽 {rule['wall']:g} + 채움 {rule['infill'] * 100:g} %, 블록 modifier 100 %",
                      "배터리 받침 리브·옆 가이드 자리 홈은 parts_fuselage.build 가 add_internal 뒤에 판다 (rev3.7 리뷰 M2)"]}
    part = fc.Part(name, J, "PLA", "light", fc.NOSE_UP, hwl, inserts=ins, meta=meta, fill=rule["infill"])
    part.modifiers = list(blocks)
    return part


# ================================================================ rev3.8 접착 이음 (CR-B1, 계획서 C-2 · C-3, 동체 담당 2026-10-11)
# fus_common.BOND 가 True 일 때만 쓴다 (False 면 위 rev3.7 나사 겹침 이음 그대로 — 되돌리기 스위치, 계획서 R1).
# 치수는 fus_common BOND_* (통합 담당) — 여기서는 모양만 정한다.
#   x 414 · 651 (σ = ±1): 슬리브 = 포드 단면 (둥근 사각 ∪ 등 덮개, 날개 뿌리 렌즈 없음 — H3) 을 T + 틈 안쪽으로 두께 BOND_T, 상대 조각 속으로 BOND_L.
#       자기 조각 쪽 분할면 BOND_COLLAR_L 는 깃 (inset T − 0.2 … T + 틈 + 두께) 으로 외피와 슬리브를 한 덩어리로 잇는다.
#       렌즈 구간 (실제 단면 − 포드 단면) 에는 슬리브가 없다 → 그 구간은 분할면 맞대기 접착만 (계획서 C-2).
#   x 207 (σ = 0, 두 코 조각이 이 면을 베드에 둠): 따로 출력하는 U 띠 (실제 단면 — x 207 은 렌즈 없음), 윗끝 z = 이음선 − 1.75 (= 18.25).
#       멈춤: 띠 U 양 끝 (윗끝) 에 혀 2 × 1.6 (x c ± 1) 이 해치 둘레 턱 (z 18.25–19.85) 의 홈 (x c ± 1.15) 에 앉음 → 띠가 한쪽으로 밀리지 않음.
#       (계획서 C-3 의 '둘레 멈춤 띠 + 분할면 1×45° 모따기' 는 외피 0.45 를 모따기가 다 먹어 분할면 겉 모서리가 칼날이 됨 → 턱 홈 방식으로 바꿈)
BAND_TAB_W = 2.0        # 띠 멈춤 혀 x 폭 (fus_common.BOND_STOP_RIDGE[0])
BAND_TAB_CLR = 0.15     # 턱 홈 ↔ 혀 x 틈 (한쪽)


def bond_on() -> bool:
    import fus_common as fc
    return bool(fc.BOND)


class PodOml(Oml):
    """렌즈 (날개 뿌리 페어링) 없는 포드 단면 — 접착 슬리브용 (계획서 C-2 H3). 등 덮개 (새들) 는 그대로 (실제 외피와 같음)"""

    def lens_poly(self, x):
        return None


def pod_oml(oml):
    if "pod" not in oml._cache:
        oml._cache["pod"] = PodOml(oml.g)
    return oml._cache["pod"]


def _bond_k():
    import fus_common as fc
    return fc.BOND_GAP, fc.BOND_T, fc.BOND_L, fc.BOND_COLLAR_L


def bond_sleeve(oml, c, sig):
    """x c 접착 슬리브 (σ = +1: 앞 조각 뒤끝에서 뒤로, −1: 뒤 조각 앞끝에서 앞으로) → (own 깃 [자기 조각 속], out 슬리브 [분할면 너머])"""
    gap, t, L, LC = _bond_k()
    T = oml.T
    P = pod_oml(oml)
    xa, xb = sorted((c - sig * LC, c))
    # 깃 바깥 = 실제 외피 가운데 (inset T/2, 외피 속에 묻힘), 안 = 포드 슬리브 안쪽면. 포드 inset T − 0.2 를 바깥으로 쓰면 두 NURBS 맞춤 차이로
    # 외피 안쪽면과 0.2 사이 조각 면이 생겨 STL 비다양체 54 (2026-10-11, x 411 윗면). 렌즈 구간은 3 mm 길이만큼 외피 ~ 포드 사이를 채움 (약 0.3 g, 추정)
    own = k_sub(oml.bbody(T / 2, xa, xb), P.bbody(T + gap + t, xa - 1.0, xb + 1.0))
    xo0, xo1 = sorted((c - sig * 0.5, c + sig * L))
    out = k_sub(P.bbody(T + gap, xo0, xo1), P.bbody(T + gap + t, xo0 - 1.0, xo1 + 1.0))
    return own, out


def bond_bottom_top(oml, c):
    """x c 접착 슬리브·띠 바닥 윗면 z (배터리 바닥이 이보다 위여야 함)"""
    gap, t, _, _ = _bond_k()
    return oml.surf_bot(c, 0.0) + oml.T + gap + t


def band_top_z(g):
    import fus_common as fc
    return fc.hatch_seam_z(g) - fc.BOND_BAND_TOP_DZ


def band_tab_z(g):
    """멈춤 혀 z 구간 = 해치 둘레 턱 아랫면 ~ 윗면 (fus_common.HATCH_LEDGE t)"""
    import fus_common as fc
    z0 = band_top_z(g)
    return z0, z0 + fc.HATCH_LEDGE["t"]


def band_tab_notch(oml, g, c):
    """둘레 턱 (해치 담당 코드가 만듦) 에서 띠 멈춤 혀 자리를 파는 도구 — 외피 안쪽 면 (inset T) 안쪽만 (외피는 그대로)"""
    z0, z1 = band_tab_z(g)
    h = BAND_TAB_W / 2 + BAND_TAB_CLR
    return k_int(k_box(c - h, c + h, -300.0, 300.0, z0 - 0.3, z1 + 0.3), k_body(oml, oml.T, c - 3.0, c + 3.0))


def bond_band(oml, g, c):
    """x 207 접착 U 띠 Part (fus_bond_band_x207): 실제 단면 inset T + 틈, 두께 BOND_T, x c ± BOND_L, 윗끝 band_top_z, 멈춤 혀 2"""
    import fus_common as fc
    gap, t, L, _ = _bond_k()
    T = oml.T
    ztop = band_top_z(g)
    ring = k_sub(k_body(oml, T + gap, c - L, c + L), k_body(oml, T + gap + t, c - L - 1.0, c + L + 1.0))
    band = k_sub(ring, k_box(c - 2 * L, c + 2 * L, -300.0, 300.0, ztop, ztop + 400.0))
    z0, z1 = band_tab_z(g)
    h = BAND_TAB_W / 2
    tabs = k_int(k_sub(k_body(oml, T + gap, c - h, c + h), k_body(oml, T + gap + t, c - h - 1.0, c + h + 1.0)),
                 k_box(c - h, c + h, -300.0, 300.0, z0 - 0.2, z1))
    J = k_add(band, tabs)
    zm, _ = lap_mid_z(oml, c)
    side_y = oml.surf_side(c, zm, 1)
    meta = {"x_range": [round(c - L, 2), round(c + L, 2)],
            "print": "x 축을 세워 (한쪽 끝을 베드에, 높이 2·L) — 구멍 없음, 서포트 없음 (멈춤 혀 2 × 1.6 은 작은 내밈)",
            "bond": {"x": round(c, 2), "kind": "band", "L_each": L, "gap": gap, "t": t, "top_z": round(ztop, 2),
                     "adhesive": fc.BOND_ADHESIVE, "surface": fc.BOND_SURFACE},
            "notes": [f"동체 분할면 x {c:.1f} 접착 U 띠 (CR-B1): 외피 안쪽 + 틈 {gap:g}, 두께 {t:g}, x {c - L:.1f}~{c + L:.1f} "
                      f"(양쪽 {L:g}), 윗끝 z {ztop:.2f} (해치 둘레 턱 아래, 이음선 {fc.hatch_seam_z(g):g} − {fc.BOND_BAND_TOP_DZ:g}), 옆면 반폭 {side_y:.1f}",
                      f"멈춤 혀 2 (U 양 끝, x {c:.1f} ± {h:g}, z {z0:.2f}~{z1:.2f}) → 코 1·코 2 둘레 턱 홈 (± {h + BAND_TAB_CLR:g}) 에 앉음",
                      f"접착제 {fc.BOND_ADHESIVE} [확인 필요 Q4], 틈 {gap:g} [확인 필요 Q5 — 시편 coupons/], 겹침 {L:g} [Q6]. 나사·인서트 없음",
                      "출력: 채움 = 얇은 띠 3줄 (꽉 참)"]}
    return fc.Part(f"fus_bond_band_x{c:.0f}", J, "PLA", "shell", fc.NOSE_UP, cl.HwLog(), inserts=[], meta=meta)


def apply_joint(oml, d, cuts, xc0, c, side, notes):
    """분할면 이음: BOND 이면 접착 (슬리브 + 깃 / 받는 쪽 매끈 / x 207 은 따로 띠), 아니면 rev3.7 나사 겹침 이음 (apply_lap)"""
    if not bond_on():
        return apply_lap(oml, d, cuts, xc0, c, side, notes)
    gap, t, L, LC = _bond_k()
    sig = joint_dir(cuts, xc0, c)
    to_me = -1 if side == "rear" else +1
    if sig == 0:
        notes.append(f"x {c:.1f} 접착 (CR-B1): U 띠 fus_bond_band_x{c:.0f} 가 들어옴 — 외피 안쪽 {L:g} 매끈 (덧붙임 없음), 둘레 턱에 띠 멈춤 혀 홈")
        d.setdefault("bond", []).append({"x": c, "kind": "band_receiver"})
    elif sig == -to_me:
        own, out = bond_sleeve(oml, c, sig)
        d.setdefault("add", []).append(own)
        d.setdefault("add_out", []).append(out)
        notes.append(f"x {c:.1f} 접착 슬리브 (CR-B1): 포드 단면만 (렌즈 구간은 분할면 맞대기 접착), 외피 안쪽 + 틈 {gap:g}, 두께 {t:g}, "
                     f"상대 조각 속으로 {L:g}, 뿌리 깃 {LC:g} (inset {oml.T - 0.2:.2f}~{oml.T + gap + t:.2f}). 나사·인서트 없음")
        d.setdefault("bond", []).append({"x": c, "kind": "sleeve_owner", "sig": sig})
    else:
        notes.append(f"x {c:.1f} 접착 (CR-B1): 상대 조각 슬리브가 들어옴 — 외피 안쪽 {L + 2:g} 매끈 (덧붙임 없음)")
        d.setdefault("bond", []).append({"x": c, "kind": "sleeve_receiver", "sig": sig})


def bond_table(oml, g, n=96):
    """접착 이음 표 (계획서 C-4): x, 슬리브 쪽, 겹침, 틈 실측 (포드 단면 슬리브 바깥 ↔ 받는 외피 안쪽, 접착되는 곳만), 접착 면적, 렌즈 맞대기 면적"""
    from shapely.geometry import Point
    gap, t, L, LC = _bond_k()
    T = oml.T
    cuts = IF.fus_cuts(g)
    xc0, _ = IF.centre_x(g)
    P = pod_oml(oml)
    rows = []
    ztop = band_top_z(g)
    for c in cuts:
        sig = joint_dir(cuts, xc0, c)
        xs = [c + k * L / 4 for k in range(-4, 5)] if sig == 0 else [c + sig * L * k / 4 for k in range(5)]
        gaps, bonded_len = [], []
        for x in xs:
            src = (oml if sig == 0 else P).section(x, T + gap)      # 슬리브·띠 바깥면 (단면)
            skin_in = oml.section(x, T)                               # 받는 조각 외피 안쪽면
            ring = src.exterior
            m = 0
            for k in range(n):
                q = ring.interpolate(ring.length * k / n)
                if sig == 0 and q.y > ztop:
                    continue
                dd = skin_in.exterior.distance(Point(q.x, q.y))
                if dd <= gap + 0.1:
                    gaps.append(dd)
                    m += 1
            bonded_len.append(ring.length * m / n)
        area = (sum(bonded_len) / len(bonded_len)) * (2 * L if sig == 0 else L)
        sec, sec_i = oml.section(c), oml.section(c, T)
        skin_face = sec.difference(sec_i)
        pod_face = P.section(c).difference(P.section(c, T)) if sig != 0 else skin_face
        lens_butt = max(0.0, skin_face.area - skin_face.intersection(P.section(c)).area) if sig != 0 else 0.0
        rows.append({"x": round(c, 2), "kind": "band (따로 출력)" if sig == 0 else ("앞 조각 슬리브 → 뒤" if sig > 0 else "뒤 조각 슬리브 → 앞"),
                     "overlap_mm": 2 * L if sig == 0 else L, "gap_nominal": gap, "gap_min": round(min(gaps), 3) if gaps else None,
                     "gap_max": round(max(gaps), 3) if gaps else None, "bond_area_mm2": round(area, 0),
                     "butt_face_mm2": round(skin_face.area, 1), "lens_butt_mm2": round(lens_butt, 1),
                     "pod_face_mm2": round(pod_face.area, 1), "n_pts": len(gaps)})
    return rows


# ================================================================ 출력 방향 티어드롭 (C10, 리뷰 D9)
def teardrop_tools(items, up):
    """출력 시 수평인 인서트 구멍 (Ø4.2) · 카운터보어 (Ø6) 위쪽 45° 지붕. items = HwLog 항목, up = 출력 위 방향 (모델 좌표)"""
    out = []
    U = Vector(*up).normalized()
    for it in items:
        if it.get("no_teardrop"):          # rev3.8 걸쇠 인서트 (겉면 바로 밑 티어드롭이 B-spline 겉면과 조각 면을 만듦 — parts_fus_hatch 주석)
            continue
        if it["kind"] == "insert":
            r, dep = cl.INSERT_D / 2, cl.INSERT_DEPTH
        elif it["kind"] == "screw" and it.get("counterbore"):
            r, dep = cl.CBORE_D / 2, cl.CBORE_DEPTH
        else:
            continue
        a = Vector(*it["dir"]).normalized()
        rr = U - a * U.dot(a)
        if rr.length < 0.7:                    # 축이 출력 Z 에 가까움 → 필요 없음
            continue
        rr = rr.normalized()
        sv = a.cross(rr).normalized()
        q, k = r / math.sqrt(2), r * math.sqrt(2)
        p0 = Vector(*it["pos"]) - a * 0.5
        pts = [p0 + sv * (-q) + rr * q, p0 + rr * k, p0 + sv * q + rr * q, p0]
        bottom = 0.0
        if is_nurbs():
            # 지붕 변이 원통에 접하면 (접선 접촉) OCC cut 이 원통 속을 섬으로 남기거나 원통 면이 무효 (2026-10-06).
            # rev3.2 fix (리뷰 D5·D6): 3 % 키운 연 모양은 원통 밖 0.06 mm 띠 · 0.0001 mm 모서리 · 0.28 mm² 조각 면을 남겨
            # BRepMesh 가 겉면 일부를 빠뜨림 → 밑변이 구멍 중심을 지나는 삼각형 (밑변 끝 ±0.8 r, 원 안쪽) + 꼭짓점 r√2:
            # 빗변이 원과 분명한 각도로 만나고 (접하지 않음) 원 밖 조각이 없음. 빗변 기울기 약 60° (≥ 45°, 서포트 없음).
            # 지붕 끝은 구멍 바닥보다 0.4 앞 (≥ 0.3 폭 평면 — 조각 면 없음)
            pts = [p0 + sv * (-0.8 * r), p0 + rr * k, p0 + sv * (0.8 * r)]
            bottom = 0.4
        out.append(Solid.extrude(Face(Wire.make_polygon(pts, close=True)), a * (dep + 0.5 - bottom)))
    return out


# ================================================================ 외피 조각
SLEEVE = 1.2        # 스파·뒤봉 슬리브 벽
T_WEB = 1.2         # 스파·뒤봉 웨브
SLEEVE_L = 30.0     # 끝면에서 안쪽으로 슬리브·웨브 길이 (|y| SF−30..SF)


def piece_names(g):
    cuts = IF.fus_cuts(g)
    xc0, xc1 = IF.centre_x(g)
    edges = [0.0, *cuts, float(g.fus.L)]
    out = []
    k = 0
    for a, b in zip(edges, edges[1:]):
        if abs(a - xc0) < 1e-6:
            out.append(("fus_centre", a, b))
        elif b >= float(g.fus.L) - 1e-6:
            out.append(("fus_tail", a, b))
        else:
            k += 1
            out.append((f"fus_nose_{k}", a, b))
    return out


# ================================================================ 피토 배선 입구 (CR-P1, iface_pitot — rev3.3 기본 켬)
PITOT_ENTRY = IP.enabled("FUS_PITOT")   # rev3.3 (DECISIONS 2026-10-08 "전부 추천대로"): 피토 기본 설치. 끄려면 FUS_PITOT=0 (iface_pitot.enabled, 날개 WING_PITOT 과 같은 함수)
PT_LIP = 0.2            # 나팔 둥근 끝이 Ø10 구멍보다 이만큼 큼 (원통과 접하는 면 → OCC 불리언 실패 피함), 리브 속 원뿔로 Ø10 에 이어짐
PT_BOSS_W = 1.2         # 나팔 입 둘레 벽
PT_LUG_L = 6.0          # 리브 안쪽 받침 길이 (|y|)
PT_LUG_X = (435.0, 445.0)
PT_LUG_V = 2.0          # 리브 받침 윗면 V 홈 깊이 (90°, 위가 열림 — 타이 없음, 리뷰 D1)
# 눌러 끼우는 U 클립 (리뷰 D1: 타이 대신, 날개 쪽에서 당기면 빠짐). 케이블 약 Ø3 (iface_pitot.CONDUIT why_d) [확인 필요: 구매 후 실측]
PT_SEAT_D = 3.3         # 클립 자리 (마름모, 내접원 지름) — 케이블 Ø3 + 0.3
PT_NECK = 2.6           # 클립 목 폭 (케이블 Ø3 을 눌러 넣음, 약 0.85 D)
PT_LEAD = 0.5           # 목 입구 45° 안내 모따기
PT_WALL_XM = 449.0      # 옆벽 클립 가운데 x (앞 겹침 이음 패드 x ≤ 440.5 뒤, 클립 앞끝 x 445.1)
PT_WALL_Z = (15.0, -10.0)    # 옆벽 클립 가운데 z (옆벽이 평평한 z ≤ 20, 겹침 패드 z −17..15 는 x 로 피함)
PT_WALL_D = 6.0         # 옆벽에서 나온 깊이
PT_WALL_H = 10.0        # 옆벽 클립 높이 (z)
PT_TD_ROOF = 55.0       # 리브 구멍 티어드롭 지붕 기울기 (°, 수평에서). 원과 45° 지점에서 만남 (리뷰 D2). 접하면 OCC 불리언 실패 (teardrop_tools 주석)


def snap_slot_2d(seat_d=PT_SEAT_D, neck=PT_NECK, a_closed=0.6, depth=None, lead=PT_LEAD):
    """눌러 끼우는 U 클립 홈 단면 (b, a): a = 막힌 쪽(0) → 열린 끝(depth), b = 가로. 자리 = 마름모 (면 모두 45°, 서포트 없음),
    목 = 폭 neck 직선 + 입구 45° 모따기. depth None 이면 목 직선 1.2. 반환 (점 목록, depth, 정보)"""
    h = seat_d / 2 * math.sqrt(2)          # 마름모 반대각 (내접원 반지름 seat_d/2)
    a_s = a_closed + h
    a_n = a_s + h - neck / 2               # 목 시작 (마름모 변이 폭 neck 이 되는 곳)
    if depth is None:
        depth = a_n + 1.2 + lead
    e = lead + 1.0
    pts = [(0.0, a_s - h), (h, a_s), (neck / 2, a_n), (neck / 2, depth - lead), (neck / 2 + e, depth + 1.0),
           (-(neck / 2 + e), depth + 1.0), (-neck / 2, depth - lead), (-neck / 2, a_n), (-h, a_s)]
    return pts, depth, {"seat_center_a": round(a_s, 2), "half_diag": round(h, 2), "neck_len": round(depth - lead - a_n, 2)}


def _revolve_y(prof_ry, xc, zc):
    """(r, y) 다각형·호 → y 축 (x = xc, z = zc) 회전체. prof_ry = [('L', (r, y)) | ('A', (r_mid, y_mid), (r, y))]"""
    from build123d import Axis, Edge
    P = [Vector(xc + r, y, zc) for r, y in [prof_ry[0][1]]]
    edges = []
    cur = P[0]
    for it in prof_ry[1:] + [("L", prof_ry[0][1])]:
        if it[0] == "L":
            nxt = Vector(xc + it[1][0], it[1][1], zc)
            edges.append(Edge.make_line(cur, nxt))
        else:
            mid = Vector(xc + it[1][0], it[1][1], zc)
            nxt = Vector(xc + it[2][0], it[2][1], zc)
            edges.append(Edge.make_three_point_arc(cur, mid, nxt))
        cur = nxt
    return Solid.revolve(Face(Wire(edges)), 360.0, Axis((xc, 0.0, zc), (0.0, 1.0, 0.0)))


def _prism_xz(pts_xz, y0, y1):
    return Solid.extrude(Face(Wire.make_polygon([Vector(px, y0, pz) for px, pz in pts_xz], close=True)), Vector(0, y1 - y0, 0))


def pitot_entry(g, oml, d, notes):
    """합친 중앙 조각 끝 리브 L/R: 피토 배선 통로 입구 (iface_pitot.CONDUIT / GROMMET).
      * 끝 리브 구멍 Ø10 @ (440, ±104.2, 84) — 날개 C 통로와 같은 (x, z, Ø). 날개 쪽 이음 면 입구 0.8 × 45° 챔퍼.
      * 동체 쪽 PLA 나팔 입구 (R 2) = 45° 원뿔대 보스 (서포트 없음) 속에 둥근 입, 위쪽 (출력 위 = −x) 티어드롭 지붕
        (리브 속 Ø10 구간: 지붕 55°, 원과 45° 지점에서 만남 — 리뷰 D2).
      * 리브 안쪽 받침 (나팔 바로 아래, 날개 뿌리 바닥에 붙음): 윗면 90° V 홈, 위가 열림 — 타이 없음 (리뷰 D1).
      * 옆벽 눌러 끼우는 U 클립 2 (x 449, z 15 / −10): 목이 동체 안쪽을 봄 → 날개 쪽에서 당기면 케이블이 빠짐 (리뷰 D1).
      * FC 판 쪽 케이블 클립은 parts_fus_internal (FC 판)."""
    import iface_pitot as PT
    SF, RIB = IF.STUB_FACE_Y, IF.END_RIB
    xc, zc = PT.CONDUIT["x"], PT.CONDUIT["z"]
    dc, fr, ch = PT.GROMMET["rib_hole_d"], PT.GROMMET["flare_r"], PT.CONDUIT["chamfer"]
    rc = dc / 2
    yi = SF - RIB                 # 끝 리브 안쪽 면 |y|
    yf = yi - fr                  # 나팔 입 |y|
    rm = rc + fr + PT_LIP         # 나팔 입 반지름 (7.2)
    rb = rm + PT_BOSS_W           # 보스 입 바깥 반지름
    # 날개 뿌리 바닥 안쪽 (받침 x · y 구간의 가장 높은 값)
    zf = max(g.wing_surf(yy)[1](xx) for yy in (yi - PT_LUG_L, yi) for xx in (PT_LUG_X[0] - 1, xc, PT_LUG_X[1] + 1)) + oml.T
    zl = zc - rm                  # 받침 윗면 = 나팔 입 바닥 (케이블이 턱 없이 나옴)
    add, tools = [], []
    hwl = d["hw"]
    walls = []
    sl, wd, sinfo = snap_slot_2d(depth=PT_WALL_D)
    hb = sinfo["half_diag"]
    wx0, wx1 = PT_WALL_XM - hb - 1.6, PT_WALL_XM + hb + 1.6          # 클립 끝 x 폭 (자리 양옆 1.6)
    # 티어드롭 (출력 위 −x). A: 나팔 구간 — 꼭짓점 r√2 (< 나팔 입 7.2, 보스 벽을 뚫지 않음). B: 리브 속 Ø10 구간 — 지붕 PT_TD_ROOF,
    # 원과 45° 지점 P 에서 분명한 각도 (10°) 로 만나 원 안쪽 Q 로 (접하지 않음 → OCC 안전). 45° 위 원호가 남지 않음 (리뷰 D2)
    q45 = rc / math.sqrt(2)
    ua = q45 * (1.0 + math.tan(math.radians(PT_TD_ROOF)))         # B 꼭짓점 (8.59)
    du, dw = q45 - ua, q45                                         # 꼭짓점 → P (u = −x 쪽 거리, w = z 쪽)
    dl = math.hypot(du, dw)
    qu, qw = q45 + 0.25 * rc * du / dl, q45 + 0.25 * rc * dw / dl  # Q (원 안쪽)
    for s in (1, -1):
        # 나팔 보스: 45° 원뿔대 (입 r rb → 리브 면 r rb + fr), 리브 속 0.2 겹침
        add.append(Solid.make_cone(rb, rb + fr + 0.2, fr + 0.2, Plane(origin=Vector(xc, s * yf, zc), z_dir=Vector(0, s, 0))))
        # 리브 안쪽 받침: x–z 다각형을 y 로 (아랫면 = 출력 아래 +x 쪽 45°), 윗면 V 홈 (면 45°, 위가 열림)
        xa = lambda z: PT_LUG_X[1] - (z - zf)                                       # noqa: E731
        y0, y1 = s * (yi + 0.2), s * (yi - PT_LUG_L)
        add.append(_prism_xz([(PT_LUG_X[0], zf - 6.0), (xa(zf - 6.0), zf - 6.0), (xa(zl), zl), (PT_LUG_X[0], zl)], y0, y1))
        tools.append(_prism_xz([(xc, zl - PT_LUG_V), (xc + PT_LUG_V + 1.0, zl + 1.0), (xc - PT_LUG_V - 1.0, zl + 1.0)],
                               s * (yi - 0.3), s * (yi - PT_LUG_L - 1.0)))
        # 구멍 Ø10 (나팔 입 앞 1 → 이음 면 + 1)
        tools.append(cyl((xc, s * (yf - 1.0), zc), (0, s, 0), (SF + 1.0) - (yf - 1.0), dc))
        # 나팔 둥근 입 (호 중심 r rm, y = 리브 안쪽 면, 반지름 fr) + 리브 속 0.4 원뿔로 Ø10 에 이어짐
        q = fr / math.sqrt(2)
        prof = [("L", (0.0, s * yf)), ("L", (rm, s * yf)), ("A", (rm - q, s * (yi - q)), (rm - fr, s * yi)),
                ("L", (rc - 0.05, s * (yi + 0.4))), ("L", (0.0, s * (yi + 0.4)))]
        tools.append(_revolve_y(prof, xc, zc))
        # 이음 면 챔퍼 0.8 × 45°
        tools.append(Solid.make_cone(rc + ch + 0.05, rc - 0.1, ch + 0.15, Plane(origin=Vector(xc, s * (SF + 0.05), zc), z_dir=Vector(0, -s, 0))))
        # 티어드롭 A (나팔 구간 yf → yi + 0.3): 밑변 ±0.8 r, 꼭짓점 r√2
        triA = [(xc, zc - 0.8 * rc), (xc - rc * math.sqrt(2), zc), (xc, zc + 0.8 * rc)]
        tools.append(_prism_xz(triA, s * yf, s * (yi + 0.3)))
        # 티어드롭 B (리브 속 yi − 0.1 → 이음 면 + 0.05)
        kite = [(xc - ua, zc), (xc - qu, zc + qw), (xc + 0.3, zc), (xc - qu, zc - qw)]
        tools.append(_prism_xz(kite, s * (yi - 0.1), s * (SF + 0.05)))
        hwl.add("bore", (xc, s * SF, zc), (0, -s, 0), label=f"피토 배선 Ø{dc:g} (끝 리브 + 나팔 R{fr:g}, CR-P1 iface_pitot)", d=dc,
                length=RIB + fr)
        # 옆벽 눌러 끼우는 U 클립 2 (홈 축 z, 목 = 동체 안쪽 −|y|). 단면 x–y (w = 벽에서 안쪽 깊이), z 로 PT_WALL_H
        for zw in PT_WALL_Z:
            z0w = zw - PT_WALL_H / 2
            yw = min(oml.surf_side(x, z, s, oml.T) for x in (wx0, PT_WALL_XM, wx1 + wd + 1.5) for z in (z0w, zw, z0w + PT_WALL_H))
            ww = [(wx0, -1.5), (wx1 + wd + 1.5, -1.5), (wx1, wd), (wx0, wd)]           # 아랫면 (+x) 45°
            add.append(Solid.extrude(Face(Wire.make_polygon([Vector(px, s * (yw - pw), z0w) for px, pw in ww], close=True)),
                                     Vector(0, 0, PT_WALL_H)))
            tools.append(Solid.extrude(Face(Wire.make_polygon([Vector(PT_WALL_XM + pb, s * (yw - pa), z0w - 1.0) for pb, pa in sl],
                                                              close=True)), Vector(0, 0, PT_WALL_H + 2.0)))
            walls.append({"x": [round(wx0, 2), round(wx1, 2)], "y_wall": round(s * yw, 2), "z": zw,
                          "seat_center_y": round(s * (yw - sinfo["seat_center_a"]), 2)})
    d.setdefault("add", []).extend(add)
    d.setdefault("tools", []).extend(tools)
    d["pitot"] = {"hole": [(xc, s * SF, zc) for s in (1, -1)], "d": dc, "flare_r": fr, "mouth_r": rm, "boss_r": rb, "lug_top_z": round(zl, 2),
                  "floor_z": round(zf, 2), "lug_v_groove": {"depth": PT_LUG_V, "bottom_z": round(zl - PT_LUG_V, 2), "angle": 90},
                  "teardrop": {"flare_apex_r": round(rc * math.sqrt(2), 2), "bore_apex_r": round(ua, 2), "bore_roof_deg": PT_TD_ROOF,
                               "bore_contact_deg_from_top": 45.0},
                  "wall_clips": walls, "clip": {"seat_d": PT_SEAT_D, "neck": PT_NECK, "lead": PT_LEAD, **sinfo, "depth": wd},
                  "ties": 0}
    notes.append(f"피토 배선 입구 (CR-P1, iface_pitot): 끝 리브 Ø{dc:g} @ (x {xc:g}, y ±{SF:g}, z {zc:g}) — 날개 C 통로와 같은 자리 · 지름, "
                 f"이음 면 챔퍼 {ch:g} × 45°, 동체 쪽 PLA 나팔 R{fr:g} (입 Ø{2 * rm:.1f}, 45° 원뿔대 보스). 티어드롭: 나팔 구간 꼭짓점 r√2, "
                 f"리브 속 지붕 {PT_TD_ROOF:g}° (원과 45° 지점에서 만남, 꼭짓점 {ua:.2f}). "
                 f"리브 안쪽 받침 (윗면 z {zl:.1f} = 나팔 입 바닥, 90° V 홈 {PT_LUG_V:g}, 위가 열림), 옆벽 눌러 끼우는 U 클립 2 "
                 f"(x {PT_WALL_XM:g}, z {', '.join(f'{v:g}' for v in PT_WALL_Z)}, 자리 {PT_SEAT_D:g} · 목 {PT_NECK:g}, 목 = 동체 안쪽) "
                 f"→ FC 판 아래 클립 (x 450, y ±30). 타이 0 · 나사 없음 — 바깥 날개를 뗄 때 날개 쪽에서 당기면 빠짐")


def centre_features(g, oml, d, notes):
    """합친 중앙 조각: 스파·뒤봉 슬리브 + 웨브 (끝면 쪽), 날개 C L/R 혀 (iface_wing_fus), 스파·뒤봉·배선 구멍"""
    import fus_common as fc
    SF = IF.STUB_FACE_Y
    stub = cl.wing_segment(g, -SF, SF)
    sp = IF.spar(g)
    (xs, zs, Ds), (xr, zr, Dr) = sp["spar"], sp["rod"]
    keep = []
    for s in (1, -1):                       # 슬리브·웨브는 끝면 쪽 SLEEVE_L 만 (스파는 카본 연속 — 가운데는 동체 속 빈 공간)
        y0 = -SF if s < 0 else SF - SLEEVE_L
        keep += [cyl((xs, y0, zs), (0, 1, 0), SLEEVE_L, Ds + cl.BORE_CLR + 2 * SLEEVE),
                 cyl((xr, y0, zr), (0, 1, 0), SLEEVE_L, Dr + cl.BORE_CLR + 2 * SLEEVE),
                 box(xs - T_WEB / 2, xs + T_WEB / 2, y0, y0 + SLEEVE_L, 0, 200),
                 box(xr - T_WEB / 2, xr + T_WEB / 2, y0, y0 + SLEEVE_L, 0, 200)]
    add = [fc.common(fc.fuse(None, *keep), stub)]
    out = []
    for s in (1, -1):
        ya, yb = sorted((s * (SF - 40.0), s * (SF + 20.0)))
        oml_w = cl.wing_segment(g, ya, yb)
        tg = [fc.common(t, oml_w) for t in IF.stub_tongues(g, s)]
        add += tg
        if is_nurbs():      # 끝면 너머만 (끝면 안쪽 닻은 몸이 자름 — 날개 겉면과 겹친 면이 생기지 않게)
            yo0, yo1 = sorted((s * SF, s * (SF + 30.0)))
            out += [fc.common(t, box(-500, 1500, yo0, yo1, -500, 500)) for t in tg]
        else:
            out += tg
    d.setdefault("add", []).extend(add)
    d.setdefault("add_out", []).extend(out)
    YL = SF + 20.0
    n = g.K.node
    hwl = d["hw"]
    tools = [cl.bore((xs, -YL, zs), (0, 1, 0), 2 * YL, Ds), cl.bore((xr, -YL, zr), (0, 1, 0), 2 * YL, Dr),
             cyl((float(n.xW), -YL, float(n.zW)), (0, 1, 0), 2 * YL, float(n.dPass))]
    hwl.add("bore", (xs, -SF, zs), (0, 1, 0), label=f"메인 스파 Ø{Ds:g} (Ø{Ds + cl.BORE_CLR:.1f}, 관통)", d=Ds + cl.BORE_CLR, length=2 * SF)
    hwl.add("bore", (xr, -SF, zr), (0, 1, 0), label=f"뒤봉 Ø{Dr:g} (Ø{Dr + cl.BORE_CLR:.1f}, 관통)", d=Dr + cl.BORE_CLR, length=2 * SF)
    hwl.add("hole", (float(n.xW), -SF, float(n.zW)), (0, 1, 0), label=f"배선 Ø{n.dPass} (끝 리브)", d=float(n.dPass))
    for s in (1, -1):
        tools += IF.stub_insert_cuts(g, s)
        k0 = len(hwl.items)
        IF.stub_insert_hw(g, s, hwl)
        for it in hwl.items[k0:]:
            d["ins"].append((tuple(it["pos"]), tuple(it["dir"])))
    d.setdefault("tools", []).extend(tools)
    notes += [f"합친 중앙 조각: 동체 중앙 구간 + 날개 뿌리 (y ±{SF:g}, SD7062 c {g.wing.cr:g}, 붙임각 {g.inc(0):g}°, 상반각 0) 한 출력물. "
              f"뿌리 필렛 = 단면 닫기 반경 {FI.FIL_R_END}c–{FI.FIL_R_MID}c (iface_fillet), 렌즈 끝 |y| {FI.FIL_Y1:g} < 끝면 {SF:g}",
              f"외피 = (동체 OML ∪ 날개 뿌리 겉형) − 한 공간 속 (동체 속 + 날개 뿌리 속, x 단면 메시 하나, 외피 {oml.T:g}, 끝 리브 {IF.END_RIB}) "
              "— 날개 뿌리 속이 꽉 찬 덩어리·짝 없는 날개 아랫면 없음 (리뷰 D1)",
              f"스파 Ø{Ds:g} 슬리브 (x {xs:g}, z {zs:.1f}) · 뒤봉 Ø{Dr:g} 슬리브 (x {xr:g}, z {zr:.1f}) + 웨브 {T_WEB} — 끝면 쪽 {SLEEVE_L:g} 만",
              f"혀 2 × 2 (x {', '.join(f'{v:g}' for v in IF.TONGUE_X)}): 중앙날개 C 가 덮고 아랫면 M3×8 (나사 기록 = 날개 파트)",
              "날개 뿌리 속 = 동체 속 (한 공간, 배선·손 접근)"]
    if PITOT_ENTRY:
        pitot_entry(g, oml, d, notes)


def build_shells(g, oml, verbose=True, log=print):
    """→ {이름: dict(body 몸, cav 속, hw, ins, notes, x, up, add, add_out, pre, pre_tools, tools)} + 이음판 Part 목록.
    조각 = 몸 − 속 (몸 = 바깥 ∩ x 구간, 합친 조각은 ∪ 날개 뿌리; 속 = 안쪽 [a−1, b+1] 또는 한 공간 속). 이음·해치·내부 형상은
    d['add'] / d['add_out'] / d['pre'] / d['pre_tools'] / d['tools'] 에 모았다가 parts_fuselage.finish 가 조각마다 한 번에 (C9):
    몸 − ((속 ∪ pre) − add) ∪ add_out − (pre_tools + tools)."""
    T = oml.T
    t0 = time.time()
    if is_nurbs():
        oml.nsurf(0.0)
        oml.nsurf(T)
        log(f"NURBS 곡면 바깥 {oml._cache[('t', 0.0)]} s, 안쪽 {oml._cache[('t', round(T, 3))]} s (단면 {len(oml.grid())}, "
            f"점 {NURBS_NS} → 극점 {NURBS_NP}, 바깥 곡면 돌출 맞춤 +{getattr(oml, 'n_refined_nurbs', 0)} 단면, 코 {getattr(oml, 'nose', '?')})")
    else:
        oml.mbody(0.0)
        oml.mbody(T)
        log(f"메시 로프트 바깥 {oml._cache[('t', 0.0)]} s, 안쪽 {oml._cache[('t', round(T, 3))]} s (단면 {len(oml.grid())}, "
            f"돌출 맞춤 +{getattr(oml, 'n_refined', 0)}, 점 {N_SEC}, 코 {getattr(oml, 'nose', '?')})")
    cuts = IF.fus_cuts(g)
    xc0, xc1 = IF.centre_x(g)
    SF = IF.STUB_FACE_Y
    shells = {}
    for name, a, b in piece_names(g):
        notes = []
        d = {"hw": cl.HwLog(), "ins": [], "notes": notes, "x": (a, b), "up": (PRINT_UP_X[name], 0.0, 0.0)}
        if name == "fus_centre":
            W = cl.wing_segment(g, -SF, SF)
            d["body"] = k_add(k_body(oml, 0.0, a, b), k_of(W, 0.005))
            d["cav"] = k_cav(oml, a, b)
            centre_features(g, oml, d, notes)
        else:
            d["body"] = k_body(oml, 0.0, a, b)
            d["cav"] = k_body(oml, T, a - 1.0, b + 1.0)
            if a <= 0:
                notes.append(f"코: 달걀형 (폭·아랫면 타원 {XN_W:g}, 윗면 타원 {XN_T:g}), 끝 {getattr(oml, 'nose', '?')}, 구멍·창 없음")
        for c, side in ((a, "front"), (b, "rear")):
            if any(abs(c - q) < 1e-6 for q in cuts):
                apply_joint(oml, d, cuts, xc0, c, side, notes)
        if name == "fus_nose_2":
            notes.append(f"LE 뿌리 페어링 (x {oml.x0:.0f}–{b:.0f}) 포함 — 같은 로프트를 x 로만 잘라 합친 조각과 면이 이어짐")
        if name == "fus_tail":
            notes.append(f"TE 뿌리 페어링 (x {a:.0f}–{oml.x1:.0f}) 포함, 새들 윗선이 꼬리콘으로 내려감")
        if is_nurbs():
            notes.append(f"외피 {T:g} (NURBS: 단면 {len(oml.grid())} 개, 주기 3차 B-spline 극점 {NURBS_NP} × x 방향 PCHIP C1 — "
                         "겉면 = B-spline 곡면 하나, 분할면 = 평면)")
        else:
            notes.append(f"외피 {T:g} (메시 커널 manifold3d, 단면 {len(oml.grid())} × 점 {N_SEC}, 내보내기 허용 오차 {MESH_TOL})")
        shells[name] = d
        log(f"{name} 몸·속 ({a:.1f}–{b:.1f}) 준비 ({time.time() - t0:.1f} s)")
    if bond_on():      # rev3.8 CR-B1: U 커플러 링 → 접착 U 띠 (나사·인서트 없음)
        joiners = [bond_band(oml, g, c) for c in cuts if joint_dir(cuts, xc0, c) == 0]
    else:
        joiners = [joiner_ring(oml, c) for c in cuts if joint_dir(cuts, xc0, c) == 0]     # CR-J1: 옛 joiner_plate R·L·B → U 커플러 링 1개
    return shells, joiners
