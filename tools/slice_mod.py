"""tools/slice_mod.py (rev3.1 통합 담당, 2026-10-05) — Bambu Studio CLI slice of a part WITH its __mod100.stl as a modifier volume (100 % infill).
Builds a generic 3MF (no Bambu Application metadata — with it the CLI crashes on missing plate/project data) (object = normal part + modifier part, per-part setting sparse_infill_density 100 %) and slices it.
Also slices the plain STL (no modifier) for comparison. Usage: python slice_mod.py part1 part2 ... [--jobs 4] [--json out.json]
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import tempfile
import re
import shutil
import struct
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import slice_calibrate as SC  # noqa: E402

OUT = ROOT / "design" / "cad" / "out"
WORK = Path(tempfile.gettempdir()) / "slice_mod_work"


def read_stl(p: Path):
    b = p.read_bytes()
    if b[:5] == b"solid" and b"facet" in b[:400]:
        tri = []
        cur = []
        for ln in b.decode(errors="replace").splitlines():
            ln = ln.strip()
            if ln.startswith("vertex"):
                cur.append(tuple(float(v) for v in ln.split()[1:4]))
                if len(cur) == 3:
                    tri.append(cur)
                    cur = []
        return tri
    n = struct.unpack("<I", b[80:84])[0]
    tri = []
    for i in range(n):
        o = 84 + 50 * i
        v = struct.unpack("<12f", b[o:o + 48])
        tri.append([v[3:6], v[6:9], v[9:12]])
    return tri


def mesh_xml(tri, oid):
    idx, verts, faces = {}, [], []
    for t in tri:
        f = []
        for v in t:
            k = (round(v[0], 5), round(v[1], 5), round(v[2], 5))
            if k not in idx:
                idx[k] = len(verts)
                verts.append(k)
            f.append(idx[k])
        if len(set(f)) == 3:
            faces.append(f)
    vs = "".join(f'<vertex x="{x}" y="{y}" z="{z}"/>' for x, y, z in verts)
    fs = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in faces)
    return f'<object id="{oid}" type="model"><mesh><vertices>{vs}</vertices><triangles>{fs}</triangles></mesh></object>'


def make_3mf(stl: Path, mod: Path, dst: Path, name: str, mod_over: dict):
    t1, t2 = read_stl(stl), read_stl(mod)
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
             'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">'
             '<resources>'
             + mesh_xml(t1, 2) + mesh_xml(t2, 3) +
             '<object id="1" type="model"><components><component objectid="2"/><component objectid="3"/></components></object>'
             '</resources><build><item objectid="1" printable="1"/></build></model>')
    md = "".join(f'<metadata key="{k}" value="{v}"/>' for k, v in mod_over.items())
    cfg = ('<?xml version="1.0" encoding="UTF-8"?>\n<config><object id="1"><metadata key="name" value="' + name + '"/>'
           '<part id="2" subtype="normal_part"><metadata key="name" value="' + name + '"/></part>'
           '<part id="3" subtype="modifier_part"><metadata key="name" value="mod100"/>' + md + '</part></object>'
           '<plate><metadata key="plater_id" value="1"/><metadata key="plater_name" value=""/><metadata key="locked" value="false"/>'
           '<model_instance><metadata key="object_id" value="1"/><metadata key="instance_id" value="0"/><metadata key="identify_id" value="1"/></model_instance>'
           '</plate></config>')
    ct = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)
        z.writestr("Metadata/model_settings.config", cfg)


def overrides(pv):
    pr = pv.get("slicer_profile") or {}
    over = {"wall_loops": str(int(pr.get("walls", 2))), "sparse_infill_density": f"{round(100 * float(pr.get('infill') or 0))}%"}
    if pr.get("top") is not None:
        over["top_shell_layers"] = str(int(pr["top"]))
    if pr.get("bottom") is not None:
        over["bottom_shell_layers"] = str(int(pr["bottom"]))
    return over


def run(exe, name, pv):
    stl = OUT / pv["stl"]
    over = overrides(pv)
    r0 = SC.slice_one(exe, stl, WORK, name + "_plain", over)
    res = {"name": name, "est_mass_g": pv.get("est_mass_g"), "profile": pv.get("slicer_profile"), "plain_g": r0["g"], "plain_time": r0["time"]}
    mod = OUT / "stl" / (Path(pv["stl"]).stem + "__mod100.stl")
    if mod.is_file():
        tmf = WORK / f"{name}.3mf"
        make_3mf(stl, mod, tmf, name, {"sparse_infill_density": "100%"})
        r1 = SC.slice_one(exe, tmf, WORK, name + "_mod", over)
        res.update(mod_g=r1["g"], mod_time=r1["time"], mod_err=r1["err"])
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("parts", nargs="+")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--json")
    a = ap.parse_args()
    WORK.mkdir(exist_ok=True)
    exe = SC.find_bambu()
    man = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))["parts"]
    t = time.time()
    rows = []
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        futs = {ex.submit(run, exe, n, man[n]): n for n in a.parts if n in man}
        for f in cf.as_completed(futs):
            r = f.result()
            rows.append(r)
            print(json.dumps(r, ensure_ascii=False), flush=True)
    if a.json:
        Path(a.json).write_text(json.dumps({"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "slicer": str(exe), "t_s": round(time.time() - t, 1),
                                            "rows": sorted(rows, key=lambda r: r["name"])}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
