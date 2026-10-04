# -*- coding: utf-8 -*-
"""
공용 헬퍼 (Fusion 360 Python API) — 각 단계 스크립트에 이 파일 내용을 그대로 붙여 넣어 사용.
(Fusion MCP 스크립트는 import 가 안 되므로 self-contained 여야 함)

좌표계 (설계 = Fusion 모델 좌표 그대로):
  X = 기수(코 끝 x=0)에서 뒤쪽 +,  Y = 오른쪽 날개 +,  Z = 위 +
  설계값은 전부 mm, Fusion API 는 cm  →  모든 헬퍼는 mm 를 받아서 내부에서 /10.

체결 규격 (사용자 지정, 모든 볼트 체결부 동일):
  M3 열압입 인서트 구멍 Ø4.2, 입구 챔퍼 1 mm×45°, 깊이 6.7 (M3×5.7 인서트 + 1), 주변 벽 ≥ 1.6
  볼트 통과 구멍 Ø3.5, 머리 카운터보어 Ø6.0 깊이 3.2
  카본 튜브/봉 소켓 = 공칭 + 0.2 mm
"""
import adsk.core, adsk.fusion, math, traceback

# ---------- 규격 상수 (mm) ----------
INSERT_D = 4.2
INSERT_CHAMFER = 1.0
INSERT_DEPTH = 6.7
INSERT_WALL = 1.6
SCREW_CLEAR_D = 3.5
HEAD_CB_D = 6.0
HEAD_CB_DEPTH = 3.2
CARBON_CLEAR = 0.2
BED = 250.0
BED_MARGIN = 5.0
BED_USABLE = BED - 2 * BED_MARGIN   # 240

def cm(v):
    """mm -> cm"""
    return v / 10.0

def P(x, y, z=0.0):
    """mm 좌표 -> Point3D (cm)"""
    return adsk.core.Point3D.create(cm(x), cm(y), cm(z))

def V(x, y, z):
    v = adsk.core.Vector3D.create(x, y, z)
    v.normalize()
    return v

def app_design():
    app = adsk.core.Application.get()
    des = adsk.fusion.Design.cast(app.activeProduct)
    return app, des, des.rootComponent

# ---------- 컴포넌트 ----------
def find_comp(root, name):
    for o in root.occurrences:
        if o.component.name == name:
            return o.component, o
    return None, None

def get_or_create_comp(root, name):
    c, o = find_comp(root, name)
    if c:
        return c, o
    o = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    o.component.name = name
    return o.component, o

def delete_comp(root, name):
    """자기 단계에서 만든 컴포넌트를 다시 만들 때만 사용 (재실행 시 중복 방지)."""
    c, o = find_comp(root, name)
    if o:
        o.deleteMe()
        return True
    return False

# ---------- 작업평면 ----------
def plane_x(comp, x_mm, name=None):
    """YZ 평면을 x 만큼 이동 (동체/날개 단면 평면: 날개는 plane_y 사용)"""
    return _offset(comp, comp.yZConstructionPlane, x_mm, name)

def plane_y(comp, y_mm, name=None):
    return _offset(comp, comp.xZConstructionPlane, y_mm, name)

def plane_z(comp, z_mm, name=None):
    return _offset(comp, comp.xYConstructionPlane, z_mm, name)

def _offset(comp, base, d_mm, name):
    pi = comp.constructionPlanes.createInput()
    pi.setByOffset(base, adsk.core.ValueInput.createByReal(cm(d_mm)))
    pl = comp.constructionPlanes.add(pi)
    if name:
        pl.name = name
    return pl

def offset_plane(comp, base_plane, d_mm, name=None):
    return _offset(comp, base_plane, d_mm, name)

# ---------- 스케치 ----------
def sketch_on(comp, plane, name=None):
    sk = comp.sketches.add(plane)
    if name:
        sk.name = name
    return sk

def _skpt(sk, p3):
    """모델 좌표 3D 점(mm 튜플) -> 스케치 좌표 Point3D"""
    return sk.modelToSketchSpace(P(*p3))

def closed_spline(sk, pts3d, sharp_te=True):
    """pts3d: 모델 좌표 mm [(x,y,z),...]. 에어포일처럼 TE 가 첫/끝 점이면 sharp_te=True:
    열린 스플라인 + TE 직선으로 닫음 (TE 뾰족 유지). 아니면 닫힌 스플라인.
    반환: 스케치 프로파일 (가장 큰 것)."""
    oc = adsk.core.ObjectCollection.create()
    pts = list(pts3d)
    if sharp_te:
        if _dist(pts[0], pts[-1]) < 1e-3:
            pts = pts[:-1]
        for p in pts:
            oc.add(_skpt(sk, p))
        sp = sk.sketchCurves.sketchFittedSplines.add(oc)
        sk.sketchCurves.sketchLines.addByTwoPoints(sp.endSketchPoint, sp.startSketchPoint)
    else:
        if _dist(pts[0], pts[-1]) < 1e-3:
            pts = pts[:-1]
        for p in pts:
            oc.add(_skpt(sk, p))
        sp = sk.sketchCurves.sketchFittedSplines.add(oc)
        sp.isClosed = True
    return largest_profile(sk)

def polyline_closed(sk, pts3d):
    lines = sk.sketchCurves.sketchLines
    sp = [_skpt(sk, p) for p in pts3d]
    first = None; prev = None
    for i, p in enumerate(sp):
        if i == 0:
            continue
        ln = lines.addByTwoPoints(prev if prev else sp[0], p)
        if first is None:
            first = ln
        prev = ln.endSketchPoint
    lines.addByTwoPoints(prev, first.startSketchPoint)
    return largest_profile(sk)

def largest_profile(sk):
    best = None; ba = -1
    for pr in sk.profiles:
        a = pr.areaProperties().area
        if a > ba:
            ba = a; best = pr
    return best

def _dist(a, b):
    return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3)))

# ---------- 로프트 / 돌출 ----------
def loft(comp, profiles, name=None, op=adsk.fusion.FeatureOperations.NewBodyFeatureOperation):
    li = comp.features.loftFeatures.createInput(op)
    for pr in profiles:
        li.loftSections.add(pr)
    li.isSolid = True
    f = comp.features.loftFeatures.add(li)
    if name and f.bodies.count:
        f.bodies.item(0).name = name
    return f

def airfoil_loft(comp, sections, name=None, prefix='AF'):
    """sections: [(plane_y_mm, [(x,y,z)...]), ...]  각 단면 점들은 모델 좌표 mm, 같은 y 평면 위.
    y 평면(XZ offset)에 스케치 → 열린 스플라인+TE 선 → 로프트(새 바디)."""
    profs = []
    for i, (y, pts) in enumerate(sections):
        pl = plane_y(comp, y, '%s_y%.0f' % (prefix, y))
        sk = sketch_on(comp, pl, '%s_sec%d' % (prefix, i))
        profs.append(closed_spline(sk, pts, sharp_te=True))
    return loft(comp, profs, name)

def extrude(comp, prof, dist_mm, name=None, sym=False,
            op=adsk.fusion.FeatureOperations.NewBodyFeatureOperation):
    ex = comp.features.extrudeFeatures
    ei = ex.createInput(prof, op)
    d = adsk.core.ValueInput.createByReal(cm(dist_mm))
    if sym:
        ei.setSymmetricExtent(d, True)
    else:
        ei.setDistanceExtent(False, d)
    f = ex.add(ei)
    if name and f.bodies.count:
        f.bodies.item(0).name = name
    return f

# ---------- 임시 B-rep (원기둥/튜브/박스) ----------
def TM():
    return adsk.fusion.TemporaryBRepManager.get()

def t_cyl(p1, p2, d1, d2=None):
    """p1,p2 mm 튜플, 지름 mm. 원뿔이면 d2."""
    if d2 is None:
        d2 = d1
    return TM().createCylinderOrCone(P(*p1), cm(d1 / 2), P(*p2), cm(d2 / 2))

def t_box(c, lx, ly, lz):
    """축정렬 박스: 중심 c(mm), 크기 mm"""
    ob = adsk.core.OrientedBoundingBox3D.create(P(*c), adsk.core.Vector3D.create(1, 0, 0),
                                                adsk.core.Vector3D.create(0, 1, 0), cm(lx), cm(ly), cm(lz))
    return TM().createBox(ob)

def t_union(a, b):
    TM().booleanOperation(a, b, adsk.fusion.BooleanTypes.UnionBooleanType); return a

def t_cut(a, b):
    TM().booleanOperation(a, b, adsk.fusion.BooleanTypes.DifferenceBooleanType); return a

def t_tube(p1, p2, od, idia=0.0):
    b = t_cyl(p1, p2, od)
    if idia and idia > 0:
        # 안쪽 구멍을 양 끝으로 조금 길게
        ax = [p2[i] - p1[i] for i in range(3)]; L = math.sqrt(sum(a * a for a in ax)); u = [a / L for a in ax]
        q1 = tuple(p1[i] - u[i] for i in range(3)); q2 = tuple(p2[i] + u[i] for i in range(3))
        t_cut(b, t_cyl(q1, q2, idia))
    return b

def add_temp_bodies(comp, items, feat_name=None):
    """items: [(tempBody, name)] -> 컴포넌트 바디로 추가 (파라메트릭이면 BaseFeature 안에)."""
    _, des, _ = app_design()
    out = []
    if des.designType == adsk.fusion.DesignTypes.ParametricDesignType:
        bf = comp.features.baseFeatures.add()
        if feat_name:
            bf.name = feat_name
        bf.startEdit()
        for tb, nm in items:
            b = comp.bRepBodies.add(tb, bf); b.name = nm; out.append(b)
        bf.finishEdit()
        # finishEdit 후 바디 참조가 바뀔 수 있으므로 이름으로 다시 찾음
        out = [comp.bRepBodies.itemByName(nm) for _, nm in items]
    else:
        for tb, nm in items:
            b = comp.bRepBodies.add(tb); b.name = nm; out.append(b)
    return out

# ---------- 체결 구멍 공구 (임시 바디, 대상에서 빼기) ----------
def insert_hole_tool(p, d, depth=INSERT_DEPTH, dia=INSERT_D, chamfer=INSERT_CHAMFER, over=0.5):
    """M3 열압입 인서트 구멍: 표면점 p(mm), 재료 안쪽 방향 d. Ø4.2 깊이 6.7 + 입구 1×45° 챔퍼.
    over: 표면 밖으로 공구를 연장하는 길이 (깨끗한 절단용)."""
    u = _unit(d); r = dia / 2
    pa = _along(p, u, -over); pc = _along(p, u, chamfer); pb = _along(p, u, depth)
    body = t_cyl(pa, pb, dia)
    cone = t_cyl(pa, pc, 2 * (r + chamfer + over), dia)      # 45°: 반지름이 거리만큼 줄어듦
    return t_union(body, cone)

def clearance_hole_tool(p, d, length, dia=SCREW_CLEAR_D, cb_d=HEAD_CB_D, cb_depth=HEAD_CB_DEPTH, over=0.5, head_free=0.0):
    """볼트 통과 구멍 Ø3.5 (길이 length) + 머리 카운터보어 Ø6 깊이 3.2.
    p = 머리쪽 표면점, d = 재료 안쪽 방향. cb_depth=0 이면 카운터보어 없음.
    head_free: 표면 밖으로 머리 여유 공간 (렌치 접근용)도 같이 파낼 길이."""
    u = _unit(d)
    pa = _along(p, u, -over); pb = _along(p, u, length + over)
    tool = t_cyl(pa, pb, dia)
    if cb_depth > 0:
        t_union(tool, t_cyl(_along(p, u, -(over + head_free)), _along(p, u, cb_depth), cb_d))
    return tool

def socket_tool(p, d, depth, nominal_d, clear=CARBON_CLEAR, over=0.5):
    """카본 튜브/봉 소켓: 지름 = 공칭 + 0.2"""
    u = _unit(d)
    return t_cyl(_along(p, u, -over), _along(p, u, depth), nominal_d + clear)

def cut_tools(comp, target_body, tools, feat_name=None):
    """임시 공구 바디들을 컴포넌트에 넣고 대상 바디에서 Combine-Cut.
    (모든 형상을 임시 B-rep 으로 만드는 경우엔 t_cut 으로 미리 빼고 add_temp_bodies 하는 것이 더 빠름)"""
    if not tools:
        return None
    tb = tools[0]
    for t in tools[1:]:
        t_union(tb, t)
    nm = (feat_name or 'TOOL') + '_tmp'
    tool_body = add_temp_bodies(comp, [(tb, nm)], feat_name)[0]
    oc = adsk.core.ObjectCollection.create(); oc.add(tool_body)
    ci = comp.features.combineFeatures.createInput(target_body, oc)
    ci.operation = adsk.fusion.FeatureOperations.CutFeatureOperation
    ci.isKeepToolBodies = False
    return comp.features.combineFeatures.add(ci)

def _unit(d):
    L = math.sqrt(sum(a * a for a in d)); return tuple(a / L for a in d)

def _along(p, u, s):
    return tuple(p[i] + u[i] * s for i in range(3))

# ---------- 출력 크기 검사 ----------
def bbox_mm(body):
    bb = body.boundingBox
    a = bb.minPoint; b = bb.maxPoint
    return ((b.x - a.x) * 10, (b.y - a.y) * 10, (b.z - a.z) * 10)

def fits_bed(body, usable=BED_USABLE):
    """축정렬 bbox 기준 (보수적). 세 변을 정렬해서 각각 ≤ 240 이면 OK.
    대각선 배치가 필요한 부품은 별도 확인 (주익 시위 245 > 240 → 베드 위 대각선 배치)."""
    dims = sorted(bbox_mm(body))
    return all(v <= usable for v in dims), dims

def report_bodies(comp):
    for b in comp.bRepBodies:
        ok, dims = fits_bed(b)
        print('  %-28s %7.1f x %7.1f x %7.1f mm  vol %8.1f cm3  bed %s' % (
            b.name, dims[0], dims[1], dims[2], b.volume, 'OK' if ok else 'CHECK'))

# ---------- 사용자 파라미터 ----------
def param(des, name):
    p = des.userParameters.itemByName(name)
    return p.value * 10 if p and p.unit == 'mm' else (p.value if p else None)
