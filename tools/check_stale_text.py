#!/usr/bin/env python3
"""check_stale_text.py — 산출물 문서에 남은 낡은 문구 찾기 (읽기 전용, 감사 S12 / N9 / N8 / A2 / P5)

요구사항(REQUIREMENTS.md)과 맞지 않는 표현을 찾아 파일:줄로 보여 준다. 고치는 것은 각 파일 소유자.
같은 줄에 부정 표현(없이·금지·아님·않·제외·옛·이전·대신)이 있으면 '올바른 안내'로 보고 세지 않는다.

사용: python tools/check_stale_text.py [--all]   (--all: 줄 내용까지 전부 출력)
verify.py [5] 에서 WARN 으로 부름.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "design"
ALLOWED_SCREW = {8, 12, 20}

FILES = [
    "design/airframe_design.html", "design/build_guide.html",
    "design/modules/*.js",
    "design/cad/README.md", "design/cad/build_all.py", "design/cad/cadlib.py", "design/cad/print_list.html",
    "design/analysis/README.md", "design/analysis/aero_summary.md", "design/analysis/aero_report.html",
]
NEG = re.compile(r"없이|없음|금지|아님|아니|않|제외|옛|이전|예전|대신|폐기|무효|쓰지 말|→\s*PLA|no LW|not ")

# (이름, 정규식, 이유)
RULES = [
    ("LW-PLA", re.compile(r"LW[\s\-‑]?PLA|발포\s*PLA|\bvase\b|꽃병 모드", re.I), "요구: 출력물 전부 일반 PLA, vase 아님"),
    ("접착", re.compile(r"CA\s*접착|순간\s*접착|에폭시|epoxy|접착제|본드로|접착해|접착한"), "요구: M3 나사 + 인서트, 동체 조각 이음만 접착 (CR-B1)"),
    ("M4 나일론", re.compile(r"M4\s*나일론|나일론\s*볼트|nylon bolt", re.I), "요구: 나사는 M3 만"),
    ("시위 245", re.compile(r"시위\s*245|245\s*mm\s*시위|chord\s*245|c245"), "요구: 시위 235 mm"),
    ("상반각 2°", re.compile(r"상반각\s*2\s*°|dihedral\s*2\s*°|dih2"), "요구: 상반각 0°"),
    ("3.3 kg", re.compile(r"(?<![\d.])3\.3\s*kg"), "요구: 설계 무게 약 4.4 kg"),
    ("뒤 스파 카본봉", re.compile(r"뒤\s*스파\s*카본\s*봉"), "감사 N9: 낡은 표기"),
    ("외피(0.8–1.2)", re.compile(r"외피\s*\(\s*0\.8\s*[–-]\s*1\.2\s*\)"), "cadlib T_SKIN 0.44 와 다름"),
]
# rev3.8 (2026-10-11, 요구 변경 CR-B1 — 리비전 시작 때만 고침, 한계 완화 아님): 동체 조각 이음 접착 문맥은 낡은 문구가 아니다.
# '접착 없이'·'접착 없음'·'접착제는 쓰지 않습니다' 같은 옛 문구는 이 예외 문맥이 아닐 때 그대로 잡힌다.
EXEMPT = {
    "접착": re.compile(r"동체\s*(조각|외피)?\s*(사이|끼리)?\s*(이음)?[^\n]{0,20}(접착|에폭시)|BOND_|CR-B1"),
}
SCREW_RE = re.compile(r"M3\s*[×xX*]\s*(\d+)(?![.\d])")  # M3×5.7 인서트·M3×2(개수)는 아래에서 제외


def files() -> list[Path]:
    out = []
    for pat in FILES:
        out += sorted(ROOT.glob(pat)) if "*" in pat else [ROOT / pat]
    return [p for p in out if p.exists()]


def scan() -> dict[str, list[tuple[str, int, str]]]:
    hits: dict[str, list] = {}
    for p in files():
        rel = p.relative_to(ROOT).as_posix()
        for i, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            neg = bool(NEG.search(line))
            for name, rx, _ in RULES:
                if rx.search(line) and not neg and not (name in EXEMPT and EXEMPT[name].search(line)):
                    hits.setdefault(name, []).append((rel, i, line.strip()[:160]))
            for m in SCREW_RE.finditer(line):
                n = int(m.group(1))
                key = f"M3×{n} (허용 8/12/20 외)"
                if n >= 6 and n not in ALLOWED_SCREW and not neg and not any(h[:2] == (rel, i) for h in hits.get(key, [])):
                    hits.setdefault(key, []).append((rel, i, line.strip()[:160]))
    return hits


def run(report) -> None:
    hits = scan()
    total = sum(len(v) for v in hits.values())
    if not hits:
        report("consist", "낡은 문구 (LW-PLA·접착·M4·245·허용 외 나사)", "PASS", f"{len(files())}개 파일")
        return
    by_file: dict[str, int] = {}
    for v in hits.values():
        for f, _, _ in v:
            by_file[f] = by_file.get(f, 0) + 1
    detail = ("; ".join(f"{k} {len(v)}" for k, v in sorted(hits.items(), key=lambda kv: -len(kv[1])))
              + " | 파일: " + ", ".join(f"{f.split('/')[-1]} {n}" for f, n in sorted(by_file.items(), key=lambda kv: -kv[1])[:6])
              + " (자세히: python tools/check_stale_text.py)")
    report("consist", "낡은 문구 (LW-PLA·접착·M4·245·허용 외 나사)", "WARN", f"{total}곳 — " + detail, metric=total)


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    full = "--all" in sys.argv
    hits = scan()
    reasons = {n: r for n, _, r in RULES}
    for name, v in sorted(hits.items(), key=lambda kv: -len(kv[1])):
        print(f"\n## {name} — {len(v)}곳 ({reasons.get(name, '요구: M3×8/12/20 만')})")
        for f, i, t in (v if full else v[:12]):
            print(f"  {f}:{i}  {t}")
        if not full and len(v) > 12:
            print(f"  … {len(v) - 12}곳 더 (--all)")
    print(f"\n합계 {sum(len(v) for v in hits.values())}곳, 검사 파일 {len(files())}개")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
