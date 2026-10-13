"""asm_mesh.py — 점검 도구 공용: out/step (기체 좌표) → 면 방향을 지킨 OCC 메시 → manifold3d 메시 불리언

rev3.8 새 점검 (hatch_motion · avionics_access · bond_check) 이 같이 쓴다. 쓰기는 하지 않는다 (읽기 전용).
- STL 은 출력 방향이라 기체 좌표로 되돌릴 때 bbox 맞춤 오차가 난다 (fus_nose_1 약 1.8 mm, BSpline bbox 가 느슨함) →
  여기서는 STEP (기체 좌표 그대로) 을 BRepMesh 로 삼각형화한다 (절대 처짐 tol, 뒤집힌 면은 삼각형 뒤집음 —
  concepts/wide_hatch/accvol.occ_mesh 와 같은 방법: build123d tessellate 는 일부 면 방향이 뒤집혀 부피가 틀렸음).
- 불리언·부피 = manifold3d (CPU, 정확한 메시 불리언). 간섭 판정 기준은 부피 mm³.
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CAD = HERE.parent
OUT = CAD / "out"
if str(CAD) not in sys.path:
    sys.path.insert(0, str(CAD))

MESH_TOL = 0.02      # mm 절대 처짐 (개념 check_motion 과 같음)
MESH_ANG = 0.1       # rad


def m3():
    import manifold3d
    return manifold3d


def occ_mesh(shape, tol=MESH_TOL, ang=MESH_ANG):
    """TopoDS 또는 build123d Shape → (V, F) 꼭짓점 병합, 면 방향 지킴"""
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS
    s = getattr(shape, "wrapped", shape)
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
                p = tr.Node(i).Transformed(T)
                V[i - 1] = (p.X(), p.Y(), p.Z())
            F = np.empty((tr.NbTriangles(), 3), np.int64)
            for i in range(1, tr.NbTriangles() + 1):
                a, b, c = tr.Triangle(i).Get()
                F[i - 1] = (a - 1, b - 1, c - 1)
            if f.Orientation() == TopAbs_REVERSED:
                F = F[:, ::-1]
            Vs.append(V)
            Fs.append(F + off)
            off += n
        ex.Next()
    if not Vs:
        return np.zeros((0, 3)), np.zeros((0, 3), np.int64)
    V = np.concatenate(Vs)
    F = np.concatenate(Fs)
    key = np.round(V / 1e-5).astype(np.int64)
    _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    V = V[idx]
    F = inv.reshape(-1)[F]
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    return V, F


def to_manifold(V, F):
    M3 = m3()
    return M3.Manifold(M3.Mesh(vert_properties=np.asarray(V, np.float32), tri_verts=np.asarray(F, np.uint32)))


def box(x0, x1, y0, y1, z0, z1):
    M3 = m3()
    lo = np.array([min(x0, x1), min(y0, y1), min(z0, z1)], float)
    hi = np.array([max(x0, x1), max(y0, y1), max(z0, z1)], float)
    return M3.Manifold.cube(list(hi - lo)).translate(list(lo))


def hull_of(*ms):
    """manifold 여럿의 볼록 껍질 (직선 이동 상자의 쓸린 부피 = 시작·끝 상자의 볼록 껍질)"""
    M3 = m3()
    pts = np.concatenate([np.asarray(m.to_mesh().vert_properties)[:, :3] for m in ms])
    return M3.Manifold.hull_points(pts.astype(np.float32))


def cylinder(p0, d, length, r, seg=32):
    """p0 에서 단위벡터 d 로 length, 반지름 r"""
    M3 = m3()
    c = M3.Manifold.cylinder(float(length), float(r), float(r), seg)     # +z 방향
    d = np.asarray(d, float) / np.linalg.norm(d)
    z = np.array([0, 0, 1.0])
    ax = np.cross(z, d)
    s, cth = np.linalg.norm(ax), float(np.dot(z, d))
    if s < 1e-9:
        R = np.eye(3) if cth > 0 else np.diag([1, -1, -1.0])
    else:
        k = ax / s
        K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        R = np.eye(3) + s * K + (1 - cth) * K @ K
    M = np.hstack([R, np.asarray(p0, float).reshape(3, 1)])
    return c.transform(M.tolist())


def vol(m) -> float:
    return float(m.volume()) if m is not None else 0.0


def inter_vol(a, b) -> float:
    if a is None or b is None:
        return 0.0
    return round(float((a ^ b).volume()), 3)


def rot_y(m, pivot_xz, deg):
    """y 축 둘레로 회전: +deg 이면 뒤 (+x) 가 위 (+z) 로 (해치 A 뒤를 들어 올림)"""
    px, pz = pivot_xz
    return m.translate([-px, 0, -pz]).rotate([0, -deg, 0]).translate([px, 0, pz])


class Assembly:
    """manifest 의 파트 STEP → manifold (필요할 때 한 번만)"""

    def __init__(self, manifest_path=None, tol=MESH_TOL, refs=True):
        self.manifest_path = Path(manifest_path or OUT / "manifest.json")
        self.out = self.manifest_path.parent
        self.man = json.load(open(self.manifest_path, encoding="utf-8"))
        self.tol = tol
        self._m, self._raw, self._shape = {}, {}, {}
        self.notes = []
        self.with_refs = refs
        try:
            from build_all import REF_DUPLICATES
            self.ref_dups = set(REF_DUPLICATES)
        except Exception:   # noqa: BLE001
            self.ref_dups = set()

    def parts(self, prefix=None):
        return [n for n, e in self.man.get("parts", {}).items() if not n.startswith("_")
                and not (e.get("meta") or {}).get("local_coords") and (prefix is None or n.startswith(prefix))]

    def refs(self):
        return [n for n in self.man.get("refs", {}) if n not in self.ref_dups] if self.with_refs else []

    def has(self, name):
        return name in self.man.get("parts", {}) or name in self.man.get("refs", {})

    def entry(self, name):
        return self.man.get("parts", {}).get(name) or self.man.get("refs", {}).get(name)

    def bbox(self, name):
        e = self.entry(name) or {}
        b = e.get("bbox_datum")
        if b and "min" in b:
            return np.array(b["min"], float), np.array(b["max"], float)
        m = self.get(name)
        if m is None:
            return None
        lo, hi = m.bounding_box()[:3], m.bounding_box()[3:]
        return np.array(lo, float), np.array(hi, float)

    def shape(self, name):
        if name in self._shape:
            return self._shape[name]
        e = self.entry(name)
        s = None
        if e and e.get("step") and (self.out / e["step"]).exists():
            from build123d import import_step
            s = import_step(str(self.out / e["step"]))
        else:
            self.notes.append(f"{name}: STEP 없음")
        self._shape[name] = s
        return s

    def get(self, name):
        if name in self._m:
            return self._m[name]
        s = self.shape(name)
        m = None
        if s is not None:
            t0 = time.time()
            V, F = occ_mesh(s, self.tol)
            m = to_manifold(V, F)
            st = str(m.status())
            if not st.endswith("NoError"):
                self.notes.append(f"{name}: manifold 상태 {st} — 간섭 부피 신뢰 낮음")
            self._raw[name] = (V, F)
            if time.time() - t0 > 20:
                self.notes.append(f"{name}: 메시 {time.time() - t0:.0f} s")
        self._m[name] = m
        return m

    def union(self, names):
        M3 = m3()
        ms = [self.get(n) for n in names]
        ms = [m for m in ms if m is not None]
        if not ms:
            return M3.Manifold()
        return M3.Manifold.batch_boolean(ms, M3.OpType.Add) if len(ms) > 1 else ms[0]

    def near(self, lo, hi, names=None, pad=1.0):
        """bbox 가 [lo, hi] 상자와 겹치는 파트·참조 이름"""
        lo, hi = np.asarray(lo, float) - pad, np.asarray(hi, float) + pad
        out = []
        for n in (names if names is not None else self.parts() + self.refs()):
            b = self.bbox(n)
            if b is None:
                continue
            if (b[1] < lo).any() or (b[0] > hi).any():
                continue
            out.append(n)
        return out


def per_body_interference(asm, moving, names, tol_report=0.0):
    """moving (manifold) 과 names 각각의 간섭 부피 {name: mm³} (> tol_report 만)"""
    lo, hi = np.array(moving.bounding_box()[:3]), np.array(moving.bounding_box()[3:])
    res = {}
    for n in asm.near(lo, hi, names):
        m = asm.get(n)
        v = inter_vol(moving, m)
        if v > tol_report:
            res[n] = v
    return res


def load_geom():
    import geom
    return geom.load()


def stamp(argv, extra=None):
    d = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "argv": list(argv) if argv is not None else sys.argv[1:]}
    if extra:
        d.update(extra)
    return d


def write_json(path, d):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=_jsonable)


def _jsonable(o):
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (set, tuple)):
        return list(o)
    return str(o)


def r3(x, n=2):
    return [round(float(v), n) for v in x]


def deg2rad(d):
    return d * math.pi / 180
