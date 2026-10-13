# v2: 새 레일의 순 증가분 = 외피 안쪽면 (inset T) 안의 부피 (레일은 inset T/2 부터 만들어 외피와 반 겹침 → 그 몫은 외피 무게에 이미 있음)
# 방법: check_mesh.npz 레일 메시 ∩ 안쪽 몸체 메시 (manifold3d), 안쪽 몸체 = parts_fus_shell.k_body(oml, T, -0.5, 403)
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, r"C:\Users\a3162\Desktop\비행기\design\cad"); sys.stdout.reconfigure(encoding="utf-8")
import manifold3d as m3
import geom, parts_fus_shell as SH
import accvol
HERE = Path(__file__).resolve().parent
g = geom.load(b=2050); oml = SH.Oml(g)
IT = SH.k_body(oml, oml.T, -0.5, 403.0)
V, F = accvol.occ_mesh(IT)
mI = m3.Manifold(m3.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32)))
M = np.load(HERE / "check_mesh.npz")
out = {"inner_body_status": str(mI.status())}
for n in ("rail_nose1", "rail_nose2", "hatch_A", "hatch_B"):
    m = m3.Manifold(m3.Mesh(vert_properties=M[n + "_V"].astype(np.float32), tri_verts=M[n + "_F"].astype(np.uint32)))
    out[n] = {"all": round(m.volume(), 1), "inside_skin": round((m ^ mI).volume(), 1)}
json.dump(out, open(HERE / "net_vol.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(out)
