# 지금 해치의 동체 쪽 덧붙임 (턱 + 패드) 부피 — parts_fus_hatch.build_hatch 를 빈 조각 사전으로 불러 'add' 를 잼 (저장소 읽기만)
# v2: 정밀 부피 (accvol: GK 1e-5 + 메시, 큰 값). v1 값 (GK 1e-3) 은 v1_gk1e3 로 남김
import sys, json; sys.path.insert(0, r"C:\Users\a3162\Desktop\비행기\design\cad"); sys.stdout.reconfigure(encoding="utf-8")
import geom, cadlib as cl, parts_fus_shell as SH, parts_fus_hatch as PH
import accvol
g = geom.load(b=2050); oml = SH.Oml(g)
shells = {n: {"x": x, "hw": cl.HwLog(), "ins": [], "notes": []} for n, x in (("fus_nose_1", [0.05, 207.1]), ("fus_nose_2", [207.1, 414.21]))}
hatch, info = PH.build_hatch(g, oml, shells, log=print)
hs = hatch.shape if hasattr(hatch, "shape") else None
out = {"method": "accvol.both (GK 1e-5 IsUseSpan = 주 값, + OCC 메시 교차 확인) + net_inside_skin (외피 안쪽면 안 몫, GK)", "old_hatch": accvol.both(hs), "v1_gk1e3": {"old_hatch": SH.k_volume(hs)}}
out["old_hatch_mm3"] = out["old_hatch"]["use"]
for n, d in shells.items():
    det = [accvol.both(a) for a in d.get("add", [])]
    # 순 증가분 = 외피 안쪽면 (inset T) 안의 부피 (외피와 겹치는 몫은 외피 무게에 이미 있음; 겉면 밖 몫은 finish 가 잘라냄)
    for q, a in zip(det, d.get("add", [])):
        bb = a.bounding_box()
        q["net_inside_skin"] = round(accvol.gk(SH.k_int(a, SH.k_body(oml, oml.T, bb.min.X - 1.0, bb.max.X + 1.0))), 1)
    out[n + "_detail"] = det
    out[n] = [round(q["use"]) for q in det]
    out["v1_gk1e3"][n] = [round(SH.k_volume(a)) for a in d.get("add", [])]
json.dump(out, open("old_extras.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False); print(json.dumps(out, ensure_ascii=False))
