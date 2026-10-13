"""SHAPE.md + draw_shape.py 결과 → shape.html (한 파일, 외부 자원은 Google Fonts만).

실행: python design/shape/build_page.py   (먼저 draw_shape.py 를 실행해 img/*.svg 를 만든다)
"""
import datetime, html, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import draw_shape as ds  # noqa: E402

MD = (HERE / "SHAPE.md").read_text(encoding="utf-8")


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
    s = re.sub(r"(https?://[^\s,)]+)", r'<a href="\1">링크</a>', s)
    s = s.replace("&lt;br&gt;", "<br>")
    return s


def section(title_prefix):
    """'## 1.' 같은 머리글부터 다음 '## ' 직전까지"""
    m = re.search(rf"^## {re.escape(title_prefix)}.*?$", MD, re.M)
    rest = MD[m.end():]
    n = re.search(r"^## ", rest, re.M)
    return rest[: n.start()] if n else rest


def blocks(text):
    """마크다운 조각 → HTML (표, ###, 목록, 문단만)"""
    out, lines, i = [], text.strip().splitlines(), 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, body = rows[0], [r for r in rows[2:]]
            t = ['<div class="tw"><table><thead><tr>' + "".join(f"<th>{inline(h)}</th>" for h in head) + "</tr></thead><tbody>"]
            for r in body:
                t.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
            t.append("</tbody></table></div>")
            out.append("".join(t))
            continue
        if ln.startswith("### "):
            out.append(f"<h3>{inline(ln[4:])}</h3>")
        elif ln.lstrip().startswith("- ") or re.match(r"^\d+\. ", ln):
            items = []
            while i < len(lines) and (lines[i].lstrip().startswith("- ") or re.match(r"^\d+\. ", lines[i])):
                items.append(re.sub(r"^\s*(- |\d+\. )", "", lines[i]))
                i += 1
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ul>")
            continue
        elif ln.strip() and ln.strip() != "---":
            out.append(f"<p>{inline(ln)}</p>")
        i += 1
    return "\n".join(out)


def svg(stem):
    s = (HERE / "img" / f"{stem}.svg").read_text(encoding="utf-8")
    s = s[s.index("<svg"):]
    s = re.sub(r'<svg([^>]*?)\swidth="[^"]+"\s+height="[^"]+"', r'<svg\1 role="img" aria-label="' + stem + '"', s, count=1)
    # 두 SVG를 한 쪽에 넣으므로 id 충돌을 막는다
    p = stem.replace("shape_", "") + "-"
    s = re.sub(r'\sid="([^"]+)"', lambda m: f' id="{p}{m.group(1)}"', s)
    s = re.sub(r'url\(#([^)]+)\)', lambda m: f"url(#{p}{m.group(1)})", s)
    s = re.sub(r'(xlink:href|href)="#([^"]+)"', lambda m: f'{m.group(1)}="#{p}{m.group(2)}"', s)
    return s


def checks_table(gs):
    head = "<tr><th>점검</th><th>기준</th>" + "".join(f"<th>b={g['b']:.0f}, c={g['c']:.0f}</th>" for g in gs) + "</tr>"
    rows = []
    for k in range(len(gs[0]["checks"])):
        name, _, crit, _ = gs[0]["checks"][k]
        cells = "".join(
            f'<td class="{"ok" if g["checks"][k][3] else "bad"}">{html.escape(g["checks"][k][1])} '
            f'{"통과" if g["checks"][k][3] else "실패"}</td>' for g in gs)
        rows.append(f"<tr><td>{html.escape(name)}</td><td>{html.escape(crit)}</td>{cells}</tr>")
    return f'<div class="tw"><table><thead>{head}</thead><tbody>{"".join(rows)}</tbody></table></div>'


g18, g24 = ds.design(2050, 235), ds.design(2400, 240)   # (이름은 옛것) rev3: b 2050 c 235, b 2400 c 240
made = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

KEY = [
    ("중앙부", "합친 중앙 조각 = 동체 중앙 + 날개 뿌리, 필렛 0.13c"),
    ("붐 간격", "2yb ≈ b/3, 후류·동체 여유로 넓힘(ρ ≤ 0.36)"),
    ("모터 팔", "d = 0.25b (CG 기준 앞뒤 대칭)"),
    ("동체 단면", "W 0.072b × H 0.069b"),
    ("기수", "LE 앞 2.15c, 달걀형"),
    ("동체 끝·푸셔", "수렴각 ≤ 18°/15° → TE 뒤 0.5~0.7c"),
    ("수평꼬리", "Vh 0.60, 폭 = 붐 간격, LE ≥ 3.30c"),
    ("수직핀", "Mugin식: 끝 = c_h, 뿌리 1.2~1.6c_h, 굽힘 R 0.25c_h, Vv 0.045"),
    ("CG", "30 % MAC"),
]

page = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>쿼드플레인 형상 규칙</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;600;700&family=JetBrains+Mono:wght@400&display=swap" rel="stylesheet">
<style>
:root {{
  --bg: #f6f5f1; --surface: #ffffff; --ink: #1d1f22; --muted: #5d636b; --line: #dcd9d2;
  --accent: #2a6fb0; --ok: #2f7d4a; --ok-bg: #e7f3ea; --bad: #b3261e; --bad-bg: #fbe9e7; --code: #efede7;
}}
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{
    --bg: #15171a; --surface: #1e2126; --ink: #e7e5e0; --muted: #a2a8b0; --line: #343840;
    --accent: #7fb2e5; --ok: #8fd3a5; --ok-bg: #1d3325; --bad: #f2a199; --bad-bg: #3a1f1d; --code: #2a2e34;
  }}
}}
:root[data-theme="dark"] {{
  --bg: #15171a; --surface: #1e2126; --ink: #e7e5e0; --muted: #a2a8b0; --line: #343840;
  --accent: #7fb2e5; --ok: #8fd3a5; --ok-bg: #1d3325; --bad: #f2a199; --bad-bg: #3a1f1d; --code: #2a2e34;
}}
* {{ box-sizing: border-box; }}
html {{ -webkit-text-size-adjust: 100%; }}
body {{ margin: 0; background: var(--bg); color: var(--ink);
  font-family: "Noto Sans KR", "Malgun Gothic", system-ui, sans-serif; font-size: 15px; line-height: 1.6; }}
main {{ max-width: 1120px; margin: 0 auto; padding: 24px 16px 64px; }}
header h1 {{ font-size: 1.6rem; margin: 0 0 4px; letter-spacing: -0.01em; }}
header p {{ margin: 4px 0; color: var(--muted); }}
nav {{ display: flex; flex-wrap: wrap; gap: 6px 14px; margin: 16px 0 8px; font-size: 0.9rem; }}
nav a {{ color: var(--accent); text-decoration: none; }}
h2 {{ font-size: 1.25rem; margin: 40px 0 10px; padding-top: 8px; border-top: 1px solid var(--line); }}
h3 {{ font-size: 1.05rem; margin: 24px 0 8px; }}
a {{ color: var(--accent); }}
code {{ font-family: "JetBrains Mono", Consolas, monospace; font-size: 0.85em; background: var(--code); padding: 1px 4px; border-radius: 4px; overflow-wrap: anywhere; }}
.tw {{ overflow-x: auto; margin: 8px 0 16px; border: 1px solid var(--line); border-radius: 8px; background: var(--surface); }}
table {{ border-collapse: collapse; width: 100%; font-size: 0.86rem; }}
th, td {{ text-align: left; vertical-align: top; padding: 7px 10px; border-bottom: 1px solid var(--line); }}
th {{ background: var(--code); font-weight: 600; white-space: nowrap; }}
tbody tr:last-child td {{ border-bottom: 0; }}
td {{ min-width: 64px; }}
td.ok {{ color: var(--ok); background: var(--ok-bg); white-space: nowrap; }}
td.bad {{ color: var(--bad); background: var(--bad-bg); white-space: nowrap; font-weight: 600; }}
.keys {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 10px; margin: 16px 0; }}
.key {{ background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 10px 12px; }}
.key b {{ display: block; font-size: 0.8rem; color: var(--muted); font-weight: 600; }}
.key span {{ font-size: 0.95rem; }}
figure {{ margin: 16px 0 28px; }}
.paper {{ background: #ffffff; border-radius: 8px; border: 1px solid var(--line); padding: 6px; overflow-x: auto; }}
.paper svg {{ display: block; width: 100%; min-width: 640px; height: auto; }}
figcaption {{ color: var(--muted); font-size: 0.85rem; margin-top: 6px; }}
.note {{ color: var(--muted); font-size: 0.85rem; }}
ul {{ padding-left: 20px; }}
footer {{ margin-top: 48px; color: var(--muted); font-size: 0.8rem; }}
</style>
</head>
<body>
<main>
<header>
  <h1>트윈붐 쿼드플레인 형상 규칙</h1>
  <p>날개폭 b · 시위 c(≤ 250) · 프롭 지름의 비율로 정한 형상 고정안 (v2, 리뷰 3건 반영). 크기와 무게는 아직 정하지 않았고, 나중에 크기 스윕이 이 규칙으로 고른다.</p>
  <p class="note">원본: <code>design/shape/SHAPE.md</code>, <code>draw_shape.py</code> · 만든 시각 {made}</p>
</header>
<nav>
  <a href="#fixed">1. 고정 항목</a><a href="#rules">2. 비례 규칙</a><a href="#sizes">3. 크기별 예시</a>
  <a href="#views">4. 3면도</a><a href="#checks">5. 점검</a><a href="#open">6. 열린 항목</a><a href="#review">7. 리뷰 반영</a><a href="#proposal">8. 통합 담당 제안</a>
</nav>

<div class="keys">
{"".join(f'<div class="key"><b>{html.escape(a)}</b><span>{html.escape(b)}</span></div>' for a, b in KEY)}
</div>

<h2 id="fixed">1. 고정 항목</h2>
{blocks(section("1."))}

<h2 id="rules">2. 비례 규칙</h2>
{blocks(section("2."))}

<h2 id="sizes">3. 크기별 예시</h2>
{blocks(section("3."))}

<h2 id="views">4. 3면도</h2>
<figure>
  <div class="paper">{svg("shape_b2050_c235")}</div>
  <figcaption>b = 2050, c = 235 (rev3). 리프트 프롭 18″ (기하 상한과 같음). 평면도·측면도·정면도, 오른쪽 위에 치수·여유·조각 수·점검 결과.</figcaption>
</figure>
<figure>
  <div class="paper">{svg("shape_b2400_c240")}</div>
  <figcaption>b = 2400, c = 240. 리프트 프롭 18″, 붐 Ø30. 같은 규칙으로 크기만 바꾼 결과.</figcaption>
</figure>

<h2 id="checks">5. 점검 결과 (draw_shape.py)</h2>
<p>각 규칙이 지켜졌는지 코드가 다시 잰 값이다. 수렴각·후류 여유는 기하 근사이고 측정값이 아니다(추정).</p>
{checks_table([g18, g24, ds.design(2800, 240)])}

<h2 id="open">6. 열린 항목</h2>
{blocks(section("4."))}

<h2 id="review">7. 리뷰 반영 내역</h2>
<p>리뷰 원문: <code>review_aero.md</code>, <code>review_build.md</code>, <code>review_consistency.md</code>.</p>
{blocks(section("6."))}

<h2 id="proposal">8. 통합 담당(computeDesign)에게 보낼 제안</h2>
<p class="note">이 작업은 computeDesign·CAD를 고치지 않는다. 아래는 통합 담당에게 넘길 목록이다.</p>
{blocks(section("5."))}

<footer>공력·여유 값 중 측정하지 않은 것은 추정이다. 확정 전 AVL 재실행과 사용자 확인(U1~U5)이 필요하다.</footer>
</main>
</body>
</html>
"""
(HERE / "shape.html").write_text(page, encoding="utf-8")
print("shape.html", len(page) // 1024, "KB")
