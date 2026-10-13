#!/usr/bin/env python3
"""check_params.py — 문서·모듈에 적힌 ArduPilot 파라미터 이름을 ArduPlane 4.7.1 목록과 대조 (읽기 전용, 감사 V-10)

목록: tools/data/ardupilot_plane_4.7.1_params.txt
      (출처 https://autotest.ardupilot.org/Parameters/versioned/Plane/stable-4.7.1/apm.pdef.xml)
대상: design/modules/*.js, design/build_guide.html (flight 절), design/airframe_design.html

사용
  python tools/check_params.py            # 모르는 이름 표
  python tools/check_params.py --fetch    # 목록을 다시 받음 (tools/data 를 씀, 통합 담당만)
같은 줄에 '옛|이전|old|renamed|→|대신|없음' 이 있으면 설명용으로 보고 '참고'로만 센다.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIST = ROOT / "tools" / "data" / "ardupilot_plane_4.7.1_params.txt"
URL = "https://autotest.ardupilot.org/Parameters/versioned/Plane/stable-4.7.1/apm.pdef.xml"
TARGETS = ["design/modules/flight.js", "design/modules/wiring.js", "design/modules/guide.js",
           "design/modules/build_guide.js", "design/airframe_design.html", "design/build_guide.html"]
NAME_RE = re.compile(r"\b([A-Z][A-Z0-9]{0,7}_[A-Z0-9_]*[A-Z0-9])\b")
EXPLAIN_RE = re.compile(r"옛|이전|예전|old|renamed|→|->|대신|없음|deprecated", re.I)


def load_names() -> set[str]:
    if not LIST.exists():
        return set()
    return {ln.strip() for ln in LIST.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("#")}


def scan(names: set[str]) -> tuple[dict, dict]:
    """반환: unknown {name: [(file, line)]}, explained {name: [...]}"""
    prefixes = {n.split("_")[0] for n in names}
    unknown: dict[str, list] = {}
    explained: dict[str, list] = {}
    for rel in TARGETS:
        p = ROOT / rel
        if not p.exists():
            continue
        for i, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for m in NAME_RE.finditer(line):
                n = m.group(1)
                pre = n.split("_")[0]
                if pre not in prefixes or n in names:
                    continue
                # 묶음 표기(BATT_*, COMPASS_MOT → COMPASS_MOT_X 같은 접두)는 건너뜀
                if line[m.end():m.end() + 1] in ("*", "x") or any(k.startswith(n + "_") for k in names):
                    continue
                # JS 식별자(const ESC_A=, ESC_A.find)는 파라미터가 아님
                after = line[m.end():m.end() + 2]
                if re.match(r"\s*=[^=]|\.|\[", after) or re.search(r"(const|let|var)\s+$", line[:m.start()]):
                    continue
                # 같은 줄에 올바른 이름이 함께 있으면 '옛 이름 안내'로 봄 (예: Q_A_ACC_R_MAX … 'Q_A_ACCEL_R_MAX = ')
                other_ok = any(x.group(1) in names for x in NAME_RE.finditer(line))
                bucket = explained if (EXPLAIN_RE.search(line) or other_ok) else unknown
                bucket.setdefault(n, []).append((rel, i))
    return unknown, explained


def run(report) -> None:
    """verify.py 에서 부름. report(group, name, status, detail, metric=None)"""
    names = load_names()
    if not names:
        report("consist", "ArduPilot 파라미터 이름 (4.7.1)", "SKIP", f"목록 없음: {LIST.relative_to(ROOT)}")
        return
    unknown, explained = scan(names)
    if unknown:
        top = ", ".join(f"{n}({v[0][0].split('/')[-1]}:{v[0][1]})" for n, v in sorted(unknown.items())[:8])
        report("consist", "ArduPilot 파라미터 이름 (4.7.1)", "WARN",
               f"4.7.1 목록에 없는 이름 {len(unknown)}개: {top}" + (" …" if len(unknown) > 8 else "")
               + (f" (설명 문맥 {len(explained)}개 제외)" if explained else ""), metric=len(unknown))
    else:
        report("consist", "ArduPilot 파라미터 이름 (4.7.1)", "PASS",
               f"모두 목록에 있음 (설명 문맥 {len(explained)}개 제외)")


def fetch() -> int:
    import urllib.request
    import datetime
    print("받는 중:", URL)
    xml = urllib.request.urlopen(URL, timeout=60).read().decode("utf-8", "replace")
    names = sorted({re.sub(r"^[A-Za-z0-9]+:", "", n)
                    for n in re.findall(r'<param [^>]*name="([^"]+)"', xml)})
    LIST.parent.mkdir(parents=True, exist_ok=True)
    LIST.write_text("# ArduPlane stable-4.7.1 parameter names (apm.pdef.xml 에서 추출, vehicle/library 접두 제거)\n"
                    f"# source: {URL}\n# fetched: {datetime.date.today()}, {len(names)} names. "
                    "갱신: python tools/check_params.py --fetch\n" + "\n".join(names) + "\n", encoding="utf-8")
    print(len(names), "개 저장:", LIST)
    return 0


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if "--fetch" in sys.argv:
        return fetch()
    names = load_names()
    unknown, explained = scan(names)
    print(f"목록 {len(names)}개 ({LIST.relative_to(ROOT).as_posix()})")
    print(f"\n4.7.1 목록에 없는 이름 {len(unknown)}개")
    for n, locs in sorted(unknown.items()):
        print(f"  {n:24} " + ", ".join(f"{f}:{l}" for f, l in locs[:4]))
    print(f"\n설명 문맥(옛 이름 안내 등) {len(explained)}개 — 참고")
    for n, locs in sorted(explained.items()):
        print(f"  {n:24} " + ", ".join(f"{f}:{l}" for f, l in locs[:2]))
    return 1 if unknown else 0


if __name__ == "__main__":
    sys.exit(main())
