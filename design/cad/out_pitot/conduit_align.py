"""conduit_align.py — 피토 배선 통로 조각 이음 정렬 점검 (CR-P1, 통합 담당, 읽기 전용)

날개 피토판 + 동체 피토판 STEP 을 같은 기체 좌표로 읽어, 통로 축 (iface_pitot.CONDUIT x, z) 위 Ø9.6 시험 원통이
동체 안 y 60 → 칸 안쪽 벽 (iface_pitot.BAY_Y[0]) 바로 앞 사이에서 각 조각과 겹치는 부피를 잰다 (모두 0 이어야 함).
Ø16 원통과의 겹침(재료 고리)은 통로 둘레에 실제로 재료가 있다는 확인용.

  python out_pitot/conduit_align.py [STEP 폴더 (기본 out_pitot/step)]   → out_pitot/conduit_align.json
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from build123d import Plane, Solid, import_step  # noqa: E402

import iface_pitot as PT  # noqa: E402

STEP = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "step"


def vol(a) -> float:
    return 0.0 if a is None else sum(x.volume for x in a.solids())


def main() -> int:
    x, z = PT.CONDUIT["x"], PT.CONDUIT["z"]
    y_in, y_out = 60.0, PT.BAY_Y[0] - 0.5
    res = {"made": time.strftime("%Y-%m-%dT%H:%M:%S"), "step_dir": str(STEP),
           "conduit": {"x": x, "z": z, "test_d": 9.6, "y": [y_in, y_out]}, "parts": {}}
    names = {"R": ["wing_CR", "wing_NR", "wing_OR1", "wing_OR2", "fus_centre"],
             "L": ["wing_CL", "wing_NL", "wing_OL1", "wing_OL2", "fus_centre"]}
    cache = {}
    for side, s in (("R", 1), ("L", -1)):
        y0, y1 = sorted((s * y_in, s * y_out))
        pl = Plane(origin=(x, y0, z), z_dir=(0, 1, 0))
        cyl, big = Solid.make_cylinder(4.8, y1 - y0, pl), Solid.make_cylinder(8.0, y1 - y0, pl)
        for n in names[side]:
            t = time.time()
            sh = cache.get(n) or import_step(str(STEP / f"{n}.step"))
            cache[n] = sh
            bb = sh.bounding_box()
            hit = bb.min.Y <= y1 and bb.max.Y >= y0
            r = {"y_bb": [round(bb.min.Y, 1), round(bb.max.Y, 1)],
                 "common_d9.6_mm3": round(vol(sh & cyl), 3) if hit else 0.0,
                 "material_ring_d16_mm3": round(vol(sh & big), 1) if hit else 0.0, "s": round(time.time() - t, 1)}
            res["parts"][f"{n}@{side}"] = r
            print(n, side, r, flush=True)
    res["ok"] = all(p["common_d9.6_mm3"] < 0.5 for p in res["parts"].values())
    (HERE / "conduit_align.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print("OK" if res["ok"] else "FAIL")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
