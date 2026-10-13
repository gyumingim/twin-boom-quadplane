# 정밀 부피 (검토 지적 2): k_volume (GK 1e-3) 은 NURBS 얇은 외피에서 흔들림 → GK 1e-5 (IsUseSpan) + 고운 메시 부피를 함께 낸다.
import numpy as np


def gk(shape, eps=1e-5):
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    s = getattr(shape, "wrapped", shape)
    p = GProp_GProps()
    BRepGProp.VolumePropertiesGK_s(s, p, eps, True, True)   # OnlyClosed, IsUseSpan
    return float(p.Mass())


def occ_mesh(shape, tol=0.02, ang=0.1):
    """면 방향을 지킨 OCC 메시 (BRepMesh, 뒤집힌 면은 삼각형 뒤집음) + 꼭짓점 병합 → manifold 로 쓸 수 있음.
    (v2 초기에 쓴 build123d tessellate 메시는 일부 면 방향이 뒤집혀 부피가 틀렸음: lip −11.4 cm³, skin_new +15 %)"""
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopoDS import TopoDS
    from OCP.BRep import BRep_Tool
    from OCP.TopLoc import TopLoc_Location
    s = shape.wrapped
    BRepMesh_IncrementalMesh(s, tol, False, ang, True)
    Vs, Fs, off = [], [], 0
    ex = TopExp_Explorer(s, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face_s(ex.Current())
        loc = TopLoc_Location()
        tr = BRep_Tool.Triangulation_s(f, loc)
        if tr is not None:
            T = loc.Transformation()
            n = tr.NbNodes()
            V = np.empty((n, 3))
            for i in range(1, n + 1):
                p = tr.Node(i).Transformed(T); V[i - 1] = (p.X(), p.Y(), p.Z())
            F = np.empty((tr.NbTriangles(), 3), np.int64)
            for i in range(1, tr.NbTriangles() + 1):
                a, b, c = tr.Triangle(i).Get(); F[i - 1] = (a - 1, b - 1, c - 1)
            if f.Orientation() == TopAbs_REVERSED:
                F = F[:, ::-1]
            Vs.append(V); Fs.append(F + off); off += n
        ex.Next()
    V = np.concatenate(Vs); F = np.concatenate(Fs)
    key = np.round(V / 1e-5).astype(np.int64)
    _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    V = V[idx]; F = inv.reshape(-1)[F]
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    return V, F


def mesh(shape, tol=0.02, ang=0.1):
    V, F = occ_mesh(shape, tol, ang)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0), V, F


def both(shape):
    """{'gk5': mm³ (주 값), 'mesh': 방향 지킨 OCC 메시 mm³ (교차 확인), 'use': gk5}"""
    if shape is None:
        return {"gk5": 0.0, "mesh": 0.0, "use": 0.0}
    g5 = gk(shape)
    m, _, _ = mesh(shape)
    return {"gk5": round(g5, 1), "mesh": round(m, 1), "use": round(g5, 1), "diff_pct": round(100 * (g5 - m) / max(abs(m), 1e-9), 2)}
