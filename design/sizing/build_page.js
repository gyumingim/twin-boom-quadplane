#!/usr/bin/env node
/* design/sizing/build_page.js — sweep_corrected.json → sizing.html (자체 완결 한국어 페이지, 인라인 SVG)
   실행: node design/sizing/sweep_corrected.js && node design/sizing/build_page.js */
'use strict';
const fs = require('fs'), path = require('path');
const J = JSON.parse(fs.readFileSync(path.join(__dirname, 'sweep_corrected.json'), 'utf8'));
const rows = J.rows.filter(r => !r.error);
const SPANS = [...new Set(rows.map(r => r.b))].sort((a, b) => a - b);
const CHORDS = [235, 240, 245, 250];
const get = (mass, b, c, sup) => rows.find(r => r.mass === mass && r.b === b && r.chord === c && r.supply === sup);
const SUPK = { boost: '승압기', pack12s: '12S 팩' };
const MASSK = { calc: '계산기 출력물 (KCAL 1.11)', light: '경량 목표 (출력물 약 1.3~1.6 kg)', heavy: '전부 PLA 추세 ×1.55 (위험)' };
const CRIT = { closure: '무게 닫힘', TW: 'T/W 22.2 V', TWsag: 'T/W 21 V', stall: '실속 ≤ 12', print: '출력', spar: '스파', boom: '붐', pushTr: '푸셔 천이 2 m/s²', pushCr: '푸셔 순항', pushProp: '푸셔 프롭', endur: '순항 20 분' };
const CRITALT = Object.assign({}, CRIT, { stall: '실속 ≤ 15', pushTr: '푸셔 천이 1 m/s²' });
const f = (v, d = 2) => (typeof v === 'number' ? v.toFixed(d) : String(v));
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

/* ---------- 선 그래프 (정적 SVG, 점마다 <title> 툴팁) ---------- */
function lineChart({ id, title, ylab, series, yMin, yMax, yStep, bands = [], refs = [], unit = '' }) {
  const W = 640, H = 300, L = 52, R = 16, T = 16, B = 40;
  const x = b => L + (b - SPANS[0]) / (SPANS[SPANS.length - 1] - SPANS[0]) * (W - L - R);
  const y = v => T + (1 - (v - yMin) / (yMax - yMin)) * (H - T - B);
  let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-labelledby="${id}-t" class="chart"><title id="${id}-t">${esc(title)}</title>`;
  for (const bd of bands) {          // 통과 영역 음영
    const y1 = y(Math.min(bd.to, yMax)), y2 = y(Math.max(bd.from, yMin));
    s += `<rect x="${L}" y="${y1}" width="${W - L - R}" height="${y2 - y1}" class="${bd.cls}"/>`;
    s += `<text x="${W - R - 4}" y="${y1 + 13}" text-anchor="end" class="bandlab">${esc(bd.label)}</text>`;
  }
  for (let v = yMin; v <= yMax + 1e-9; v += yStep) {
    s += `<line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" class="grid"/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end" class="tick">${+v.toFixed(2)}</text>`;
  }
  for (const b of SPANS) if (b % 200 === 0) s += `<text x="${x(b)}" y="${H - B + 16}" text-anchor="middle" class="tick">${b}</text>`;
  s += `<text x="${(L + W - R) / 2}" y="${H - 6}" text-anchor="middle" class="axlab">날개폭 b (mm)</text>`;
  s += `<text x="12" y="${T + (H - T - B) / 2}" transform="rotate(-90 12 ${T + (H - T - B) / 2})" text-anchor="middle" class="axlab">${esc(ylab)}</text>`;
  for (const rf of refs) s += `<line x1="${L}" x2="${W - R}" y1="${y(rf.v)}" y2="${y(rf.v)}" class="ref"/><text x="${L + 4}" y="${y(rf.v) - 4}" class="reflab">${esc(rf.label)}</text>`;
  s += `<line x1="${L}" x2="${W - R}" y1="${H - B}" y2="${H - B}" class="axis"/>`;
  for (const se of series) {
    const pts = se.pts.filter(p => p.v != null);
    s += `<polyline points="${pts.map(p => x(p.b).toFixed(1) + ',' + y(p.v).toFixed(1)).join(' ')}" class="ln ${se.cls}${se.dash ? ' dash' : ''}"/>`;
    for (const p of pts) s += `<circle cx="${x(p.b).toFixed(1)}" cy="${y(p.v).toFixed(1)}" r="3.2" class="pt ${se.cls}"><title>${esc(se.name)} · b ${p.b}: ${f(p.v)}${unit}${p.extra ? ' · ' + p.extra : ''}</title></circle>`;
  }
  return s + '</svg>';
}
const legend = items => '<div class="legend">' + items.map(i => `<span><i class="sw ${i.cls}${i.dash ? ' dash' : ''}"></i>${esc(i.name)}</span>`).join('') + '</div>';

const SUP = 'pack12s';
const chMass = lineChart({
  id: 'c1', title: '닫힘 무게 대 날개폭 (시위별, 12S 팩)', ylab: '닫힘 무게 AUW (kg)', yMin: 5, yMax: 14, yStep: 1, unit: ' kg',
  bands: [{ from: 0, to: 7.2, cls: 'okband', label: '21 V 에서 T/W 2.0 이 되는 무게 (18″, 약 7.2 kg 이하)' }],
  series: CHORDS.map((c, i) => ({ name: '시위 ' + c + ' (계산기 출력물)', cls: 's' + (i + 1), pts: SPANS.map(b => { const r = get('calc', b, c, SUP); return { b, v: r.AUW_kg, extra: `리프트 ${r.liftProp_in}″` }; }) }))
    .concat([{ name: '시위 240 (경량 목표)', cls: 's1', dash: true, pts: SPANS.map(b => ({ b, v: get('light', b, 240, SUP).AUW_kg })) }]),
});
const chTW = lineChart({
  id: 'c2', title: '리프트 T/W (배터리 끝 21 V) 대 날개폭 (시위 240, 12S 팩)', ylab: 'T/W @ 21 V', yMin: 0.8, yMax: 2.6, yStep: 0.2,
  bands: [{ from: 2.0, to: 9, cls: 'okband', label: '요구 T/W ≥ 2.0 (21 V) 통과' }], refs: [{ v: 2.0, label: '2.0' }],
  series: Object.keys(MASSK).map((mk, i) => ({ name: MASSK[mk], cls: 's' + (i + 1), pts: SPANS.map(b => { const r = get(mk, b, 240, SUP); return { b, v: r.TWsag, extra: `${f(r.AUW_kg)} kg, ${r.liftProp_in}″` }; }) })),
});
const chVs = lineChart({
  id: 'c3', title: '실속 속도 대 날개폭 (시위 240, 12S 팩)', ylab: '실속 Vs (m/s, VTOL 무게)', yMin: 10, yMax: 17, yStep: 1, unit: ' m/s',
  bands: [{ from: 0, to: 12, cls: 'okband', label: '요구 ≤ 12 m/s (아무 점도 닿지 않음)' }, { from: 12, to: 15, cls: 'altband', label: '사용자 결정안 ≤ 15 m/s' }],
  refs: [{ v: 12, label: '12' }, { v: 15, label: '15' }],
  series: Object.keys(MASSK).map((mk, i) => ({ name: MASSK[mk], cls: 's' + (i + 1), pts: SPANS.map(b => { const r = get(mk, b, 240, SUP); return { b, v: r.Vs, extra: `날개 하중 ${r.WL_gdm2} g/dm²` }; }) })),
});
const lgChord = legend(CHORDS.map((c, i) => ({ name: '시위 ' + c, cls: 's' + (i + 1) })).concat([{ name: '시위 240, 경량 목표', cls: 's1', dash: true }]));
const lgMass = legend(Object.keys(MASSK).map((mk, i) => ({ name: MASSK[mk], cls: 's' + (i + 1) })));

/* ---------- 실현 영역 지도 (b × 시위, 경량 목표) ---------- */
function mapTable(mass, sup) {
  let h = `<div class="tblwrap"><table class="map"><caption>${esc(MASSK[mass])} · ${SUPK[sup]} — 칸 = 탈락 기준 (지금 요구 / 사용자 결정안)</caption><thead><tr><th>b \\ 시위</th>${CHORDS.map(c => `<th>${c}</th>`).join('')}</tr></thead><tbody>`;
  for (const b of SPANS) {
    h += `<tr><th>${b}</th>`;
    for (const c of CHORDS) {
      const r = get(mass, b, c, sup);
      const cls = r.feasible ? 'm-ok' : r.feasibleAlt ? 'm-alt' : r.failsAlt.length === 1 ? 'm-near' : 'm-no';
      const txt = r.feasible ? '통과' : r.feasibleAlt ? '결정안 통과' : r.failsAlt.map(k => CRITALT[k]).join(', ');
      h += `<td class="${cls}" title="b ${b} / 시위 ${c}: ${f(r.AUW_kg)} kg, T/W ${f(r.TW)}/${f(r.TWsag)}, Vs ${f(r.Vs)} · 지금 요구 탈락: ${r.fails.map(k => CRIT[k]).join(', ') || '없음'}">${esc(txt)}</td>`;
    }
    h += '</tr>';
  }
  return h + '</tbody></table></div>';
}
const mapLegend = '<div class="legend"><span><i class="sw m-ok"></i>지금 요구 통과 (없음)</span><span><i class="sw m-alt"></i>사용자 결정안(실속 ≤ 15, 천이 1 m/s²)이면 통과</span><span><i class="sw m-near"></i>결정안에서 1개 탈락</span><span><i class="sw m-no"></i>2개 이상 탈락</span></div>';

/* ---------- 후보 카드 ---------- */
function card(c) {
  const a = c.byMass.calc, l = c.byMass.light, h = c.byMass.heavy;
  const rec = c.id === 'A';
  const row = (k, fn) => `<tr><th>${k}</th><td>${fn(a)}</td><td>${fn(l)}</td></tr>`;
  return `<article class="card${rec ? ' rec' : ''}"><header><span class="badge">${c.id}</span><div><h3>${esc(c.tag)}${rec ? ' <em>추천</em>' : ''}</h3><p class="sub">b ${c.b} mm · 시위 ${c.chord} mm · 푸셔 전원 ${SUPK[c.supply]}</p></div></header>
<p class="why">${esc(c.why)}</p>
<div class="tblwrap"><table class="kv"><thead><tr><th></th><th>계산기 출력물</th><th>경량 목표</th></tr></thead><tbody>
${row('닫힘 무게 (VTOL / 비행기)', r => `<b>${f(r.AUW_kg)}</b> / ${f(r.mPlane_kg)} kg`)}
${row('날개 넓이 · AR · 날개 하중', r => `${f(r.S_m2)} m² · ${f(r.AR, 1)} · ${r.WL_gdm2} g/dm²`)}
${row('리프트 프롭 · 최대 추력', r => `${r.liftProp_in}″ · ${f(r.liftThrust_kgf, 1)} kgf`)}
${row('T/W 22.2 V / 21 V', r => `${f(r.TW)} / <b class="${r.TWsag >= 2 ? 'ok' : 'bad'}">${f(r.TWsag)}</b>`)}
${row('호버 스로틀', r => f(r.hoverThrottle))}
${row('실속 / 순항 / 천이 (m/s)', r => `<b class="${r.Vs <= 12 ? 'ok' : r.Vs <= 15 ? 'mid' : 'bad'}">${f(r.Vs, 1)}</b> / ${f(r.Vcr, 1)} / ${f(r.Vtr, 1)}`)}
${row('순항 L/D (항력 모델)', r => f(r.LDcr, 1))}
${row('배터리', r => `6S ${r.bat6s_pack_mAh} mAh ${r.bat6s_g} g (${f(r.batC, 1)} C)` + (r.bat12s_mAh ? ` + 12S ${r.bat12s_mAh} mAh ${r.bat12s_g} g` : ` + 승압기 ${esc(r.boost)}`))}
${row('순항 (호버 120 s 뒤) · 호버만', r => `${f(r.cruiseEndur_min, 1)} 분 · ${f(r.hoverOnly_min, 1)} 분`)}
${row('출력물 · 카본 · 조각 수', r => `${r.printed_g} g · ${r.carbon_g} g · ${r.nParts}개`)}
${row('가장 긴 조각 (분할 ≤ 235)', r => `${r.maxPiece_mm} mm`)}
${row('스파 외측 / 중앙 (허용 350 MPa)', r => `${r.sparOuter} ${r.sparOuter_MPa} / ${r.sparCentre} ${r.sparCentre_MPa} (×${f(r.sparMargin)})`)}
${row('붐 · 진동 여유', r => `${r.boomTube} ${r.boom_MPa} MPa · ×${f(r.boomVibMargin)}`)}
${row('푸셔 프롭 / 상한', r => `${esc(r.pushProp)} / ${f(r.pushLimit_in, 1)}″`)}
${row('천이 추력 / 요구 2 m/s² · 1 m/s²', r => `${f(r.pushTtr_N, 1)} N / ${f(r.pushTtrReq_N, 1)} · ${f(r.pushTtrMin_N, 1)} N (×${f(r.pushTrRatio)} · <b class="${r.pushTrRatio1 >= 1 ? 'ok' : 'bad'}">×${f(r.pushTrRatio1)}</b>)`)}
${row('순항 추력 / 항력 · 순항 전력', r => `${f(r.pushTcr_N, 1)} / ${f(r.drag_N, 1)} N (×${f(r.pushCrRatio)}) · ${r.pushPcr_W} W`)}
${row('지금 요구 탈락', r => r.fails.map(k => CRIT[k]).join(', ') || '없음')}
${row('사용자 결정안 탈락', r => `<b class="${r.feasibleAlt ? 'ok' : 'bad'}">${r.failsAlt.map(k => CRITALT[k]).join(', ') || '없음'}</b>`)}
</tbody></table></div>
<p class="note">출력물이 전부 PLA 추세(×1.55)로 무거워지면: ${f(h.AUW_kg)} kg, T/W ${f(h.TW)} / ${f(h.TWsag)}, 실속 ${f(h.Vs, 1)} m/s — 어떤 기준으로도 탈락.</p></article>`;
}

const S = J.summary;
const sCount = mk => `${S[mk].feasible} / ${S[mk].n}`;
const A = J.candidates.find(c => c.id === 'A');

const page = `<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>쿼드플레인 크기 고르기</title>
<style>
:root{color-scheme:light;--bg:#fcfcfb;--card:#ffffff;--ink:#0b0b0b;--ink2:#52514e;--muted:#8a8984;--line:#e4e3de;--grid:#eeede8;
--s1:#2a78d6;--s2:#eb6834;--s3:#1baf7a;--s4:#eda100;--ok:#0f7a3d;--mid:#9a6a00;--bad:#c23b3a;
--okband:rgba(27,175,122,.13);--altband:rgba(237,161,0,.14);--m-ok:#bfe8d4;--m-alt:#d6ecdf;--m-near:#fbe7c2;--m-no:#f1f0ec;--acc:#2a78d6}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){color-scheme:dark;--bg:#1a1a19;--card:#232322;--ink:#ffffff;--ink2:#c3c2b7;--muted:#8f8e86;--line:#3a3936;--grid:#2e2e2c;
--s1:#3987e5;--s2:#d95926;--s3:#199e70;--s4:#c98500;--ok:#5fd394;--mid:#e5b34a;--bad:#ff8a88;
--okband:rgba(25,158,112,.18);--altband:rgba(201,133,0,.18);--m-ok:#1f5a40;--m-alt:#24463a;--m-near:#5a4518;--m-no:#2b2b29;--acc:#3987e5}}
:root[data-theme="dark"]{color-scheme:dark;--bg:#1a1a19;--card:#232322;--ink:#ffffff;--ink2:#c3c2b7;--muted:#8f8e86;--line:#3a3936;--grid:#2e2e2c;
--s1:#3987e5;--s2:#d95926;--s3:#199e70;--s4:#c98500;--ok:#5fd394;--mid:#e5b34a;--bad:#ff8a88;
--okband:rgba(25,158,112,.18);--altband:rgba(201,133,0,.18);--m-ok:#1f5a40;--m-alt:#24463a;--m-near:#5a4518;--m-no:#2b2b29;--acc:#3987e5}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 system-ui,-apple-system,"Segoe UI","Apple SD Gothic Neo","Malgun Gothic",sans-serif}
main{max-width:980px;margin:0 auto;padding:24px 16px 64px}
h1{font-size:1.6rem;margin:0 0 4px}h2{font-size:1.2rem;margin:36px 0 10px;padding-top:8px;border-top:1px solid var(--line)}h3{font-size:1.05rem;margin:0}
p{margin:8px 0}.lead{color:var(--ink2)}.meta,.note{color:var(--muted);font-size:.85rem}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:16px 0}
.tile{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px}.tile b{display:block;font-size:1.4rem}.tile span{color:var(--ink2);font-size:.85rem}
.chart{width:100%;height:auto;display:block;background:var(--card);border:1px solid var(--line);border-radius:10px}
.grid{stroke:var(--grid);stroke-width:1}.axis{stroke:var(--muted);stroke-width:1}.tick{fill:var(--muted);font-size:11px}.axlab{fill:var(--ink2);font-size:12px}
.ref{stroke:var(--ink2);stroke-width:1;stroke-dasharray:4 3}.reflab{fill:var(--ink2);font-size:11px}
.okband{fill:var(--okband)}.altband{fill:var(--altband)}.bandlab{fill:var(--ink2);font-size:11px}
.ln{fill:none;stroke-width:2;stroke-linejoin:round}.ln.dash{stroke-dasharray:6 4}
.pt{stroke:var(--card);stroke-width:1.5}.pt:hover{r:6}
.ln.s1{stroke:var(--s1)}.ln.s2{stroke:var(--s2)}.ln.s3{stroke:var(--s3)}.ln.s4{stroke:var(--s4)}
.pt.s1{fill:var(--s1)}.pt.s2{fill:var(--s2)}.pt.s3{fill:var(--s3)}.pt.s4{fill:var(--s4)}
.legend{display:flex;flex-wrap:wrap;gap:6px 16px;margin:8px 0 4px;color:var(--ink2);font-size:.85rem}
.sw{display:inline-block;width:18px;height:10px;border-radius:3px;margin-right:6px;vertical-align:middle;border:1px solid var(--line)}
.sw.s1{background:var(--s1)}.sw.s2{background:var(--s2)}.sw.s3{background:var(--s3)}.sw.s4{background:var(--s4)}
.sw.dash{background:repeating-linear-gradient(90deg,var(--s1) 0 5px,transparent 5px 8px)}
.sw.m-ok,td.m-ok{background:var(--m-ok)}.sw.m-alt,td.m-alt{background:var(--m-alt)}.sw.m-near,td.m-near{background:var(--m-near)}.sw.m-no,td.m-no{background:var(--m-no)}
.figs{display:grid;gap:22px}
.tblwrap{overflow-x:auto;-webkit-overflow-scrolling:touch}
table{border-collapse:collapse;width:100%;font-size:.86rem}th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
thead th{color:var(--ink2);font-weight:600}caption{text-align:left;color:var(--ink2);padding:6px 0;font-size:.85rem}
table.map td{text-align:center;font-size:.78rem;min-width:84px;border:2px solid var(--bg)}table.map th{text-align:center}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,440px),1fr));gap:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px}.card.rec{border:2px solid var(--acc)}
.card header{display:flex;gap:10px;align-items:center}.badge{flex:none;width:32px;height:32px;border-radius:50%;background:var(--acc);color:#fff;display:grid;place-items:center;font-weight:700}
.card h3 em{font-style:normal;font-size:.75rem;background:var(--acc);color:#fff;border-radius:6px;padding:1px 6px;margin-left:4px;vertical-align:middle}
.sub{margin:0;color:var(--ink2);font-size:.85rem}.why{color:var(--ink2);font-size:.88rem}
table.kv th{width:42%;color:var(--ink2);font-weight:500}
.ok{color:var(--ok)}.mid{color:var(--mid)}.bad{color:var(--bad)}
.choose{background:var(--card);border:2px solid var(--acc);border-radius:12px;padding:16px}
.choose ol{padding-left:20px;margin:6px 0}.choose li{margin:10px 0}.choose .rec{font-weight:600}
ul{padding-left:20px}code{font-size:.85em;background:var(--grid);padding:1px 4px;border-radius:4px}
a{color:var(--acc);word-break:break-all}
</style></head><body><main>
<h1>쿼드플레인 크기 고르기 — 날개폭 × 시위 스윕</h1>
<p class="lead">리프트 T-MOTOR MN501-S 360KV ×4 (6S) · 푸셔 MFE M5020 KV200 (12S, 12×12E) · 순항 20분 · 탑재물 없음 · 무게 여유 10 % · 일반 PLA · 날개 조각만 시위 ≤ 250·세워서 대각, 다른 부품 240×240×240.</p>
<p class="meta">만든 시각 ${J.meta.generated} · <code>design/sizing/sweep_corrected.js</code> (계산기 수정 시각 ${J.meta.source.mtime}) · ${J.meta.nPoints}점, 오류 ${J.meta.nErrors} · <b>모든 숫자는 추정이다</b> (실측 없음).</p>

<div class="tiles">
<div class="tile"><b>${sCount('calc')}</b><span>지금 요구를 모두 통과한 점 (계산기 출력물 무게)</span></div>
<div class="tile"><b>${S.light.feasibleAlt}</b><span>경량 목표 + 사용자 결정안(실속 ≤ 15, 천이 1 m/s²)이면 통과하는 점 / ${S.light.n}</span></div>
<div class="tile"><b>약 7.2 kg</b><span>18″ 리프트로 21 V 에서 T/W 2.0 이 되는 최대 무게</span></div>
<div class="tile"><b>${f(S.light.minVs.Vs, 1)} m/s</b><span>가장 낮은 실속 (경량 목표에서도 12 에 못 닿음)</span></div>
</div>

<section class="choose" id="choose">
<h2 style="border:0;margin-top:0;padding-top:0">사용자가 고를 것</h2>
<p><b>추천: 후보 A — 날개폭 2000 mm, 시위 240 mm, 푸셔 전원 별도 12S 팩.</b> 경량 목표를 지키면 닫힘 ${f(A.byMass.light.AUW_kg)} kg, T/W ${f(A.byMass.light.TW)} / ${f(A.byMass.light.TWsag)} (22.2 / 21 V), 실속 ${f(A.byMass.light.Vs, 1)} m/s (추정).</p>
<ol>
<li><b>날개폭 · 시위</b> — <span class="rec">추천 2000 / 240 (A)</span>. 더 가볍고 T/W 가 높은 1900 / 240 (B)도 있으나 붐 간격을 ρ 0.356 까지 넓혀야 하고 프롭 간격 여유가 작다. 1800 (C)은 17″ 라 T/W 가 모자라고, 2200 (D)은 무거워 T/W 가 떨어진다. 시위 250 은 실속을 약 0.2 m/s 낮추지만 무게가 늘어 이득이 작다.</li>
<li><b>푸셔 12S 전원</b> — <span class="rec">추천 별도 12S 팩</span> (A ${f(A.byMass.light.AUW_kg)} kg 대 승압기 E ${f(J.candidates.find(c => c.id === 'E').byMass.light.AUW_kg)} kg). 시판 승압기(40 A 급 약 434 g)는 비행용이 아니며 회생 전류·발열이 검증되지 않았다. 승압기는 벤치 시험(6S 입력 25~30 A, 20분, 온도·전압 튀김 확인)을 통과하면 다시 본다 — 장점은 배터리 하나·호버만 약 8 분.</li>
<li><b>실속 기준</b> — 지금 요구 "약 10~12 m/s"는 <b>어떤 점도 닿지 않는다</b> (최저 ${f(S.light.minVs.Vs, 1)} m/s). 같은 급 상용 VTOL 은 14~18 m/s 다(아래 근거). <span class="rec">추천: 약 15 m/s 이하로 바꾸기</span> — 바꾸면 CHANGE_REQUESTS 에 적고 다음 리비전에 반영한다. 지금 판정 한계는 바꾸지 않았다.</li>
<li><b>푸셔 천이 가속 기준</b> — "1.3·Vs 에서 2 m/s²"는 출처 없는 설계 가정이다. M5020 + 12″ 로는 어떤 점도 못 맞춘다(A ×${f(A.byMass.light.pushTrRatio)}). <span class="rec">추천: 1 m/s² (또는 "0 → 천이 속도 ≤ 약 15 s")</span> — A 는 1 m/s² 에서 ×${f(A.byMass.light.pushTrRatio1)}.</li>
<li><b>출력물 무게 목표 (필수 조건)</b> — 계산기 출력물 그대로면 A 는 21 V T/W ${f(A.byMass.calc.TWsag)} 로 탈락한다. <span class="rec">출력물 약 1.5 kg 이하 (rev3 경량화)</span>가 되어야 T/W 2.0 을 넘는다. 시편 무게를 저울로 잰 뒤 다시 계산한다.</li>
</ol>
<p class="note">함께 고칠 것(통합 담당): 6S 팩이 방전율 약 30 C 에 붙어 있다(A). 6S 를 5000 mAh 이상으로 키우면 전압 처짐 여유가 생긴다(팩 약 +75 g, 닫힘 약 +0.1~0.15 kg, T/W 약 −0.04, 추정). 중앙 스파 Ø22×20 은 여유 ×1.02~1.13 이라 한 단계 굵게(예: Ø25×22) 권장.</p>
</section>

<h2>그래프</h2>
<div class="figs">
<figure style="margin:0">${chMass}${lgChord}<figcaption class="note">시위 4개 선이 거의 겹친다 — 시위는 무게를 거의 바꾸지 않는다. b 1800 → 1900 에서 무게가 뛰는 것은 리프트 프롭이 17″ → 18″ 로 커져 붐·모터·배터리가 함께 커지기 때문이다. 초록 음영 = 21 V 에서 T/W 2.0 이 되는 무게 (18″ 기준).</figcaption></figure>
<figure style="margin:0">${chTW}${lgMass}<figcaption class="note">초록 음영 = 요구 통과. 18″ 리프트 최대 추력이 약 15.9 kgf 로 고정이라 T/W 는 무게로만 정해진다. 경량 목표에서만 b 1900~2000 이 2.0 을 넘는다(시위 235 이면 2100 까지).</figcaption></figure>
<figure style="margin:0">${chVs}${lgMass}<figcaption class="note">초록 = 지금 요구(≤ 12), 노랑 = 사용자 결정안(≤ 15). 시위 ≤ 250 에서는 날개 넓이가 b 에 비례하지만 무게도 함께 늘어 실속이 거의 줄지 않는다.</figcaption></figure>
</div>

<h2>실현 가능 영역 (경량 목표)</h2>
${mapLegend}
${mapTable('light', 'pack12s')}
${mapTable('light', 'boost')}
<p class="note">계산기 출력물 무게에서는 사용자 결정안으로도 통과하는 점이 없다(가장 가까운 b 1900~2000 은 21 V T/W 1.82~1.93). 전부 PLA 추세(×1.55)면 모든 점이 4개 이상 탈락한다. 칸에 마우스를 올리면 무게·T/W·실속이 보인다.</p>

<h2>후보 카드</h2>
<div class="cards">${J.candidates.map(card).join('\n')}</div>

<h2>이번 계산에 넣은 보정 (점검 결과 반영)</h2>
<ul>
<li><b>순항 속도 1.7·Vs → 1.4·Vs</b>, 순항·천이 항력을 L/D 8 고정 대신 <b>부품 합산 항력 + 유도 항력</b>으로 (f = 0.011·S + 0.0195·b/1800 m², e 0.80). 1.7·Vs 에서 L/D 8 은 낙관적이었다(실제 약 6.6) — <code>check_numbers.md</code> 2장. 결과 순항 L/D 약 8.2~8.7.</li>
<li><b>붐 간격·리프트 프롭 = SHAPE R-B1·R-L1</b>: b &lt; 2000 은 ρ 0.356, 프롭 상한 R ≤ 0.18·b − 100 (b 1800 → 17″) — <code>design/shape/SHAPE.md</code>.</li>
<li><b>호버 효율 0.52 → 0.47</b> (MN501-S 공식 표 역산).</li>
<li><b>조각 분할 240 → 235 mm</b> (이음 여유 5 mm, 한계 강화 — 사용자 "다른 부품은 240"). A 의 가장 긴 조각 223 mm.</li>
<li><b>출력물 무게 시나리오 3개</b>: 계산기(KCAL 1.11), 경량 목표(0.85), 전부 PLA 추세(1.72). 경량화가 결과를 가장 크게 바꾼다.</li>
<li>판정 한계(T/W ≥ 2.0 @ 21 V, 실속 ≤ 12, 천이 2 m/s², 순항 추력 ×1.2, 스파·붐·진동, 출력 240)는 그대로다. 결정안 판정은 따로 보여 줄 뿐이다.</li>
<li>계산기 파일(<code>airframe_design.html</code>)은 바꾸지 않았다. 위 보정은 통합 담당에게 보내는 제안이다. 반영되면 <code>sweep_corrected.js</code> 의 사본 보정은 지운다.</li>
</ul>

<h2>근거 · 출처</h2>
<ul>
<li>같은 급 상용 VTOL 실속 14~18 m/s, 날개 하중 90~277 g/dm²: <code>vtol_docs/vtol_dataset.json</code> (각 기체 sources), 예: <a href="https://www.muginuav.com/product/mugin-2-pro-2930mm-h-tail-full-carbon-fiber-vtol-uav-platform/">Mugin GV293</a> — <code>check_feasibility.md</code> 3장</li>
<li>MN501-S 추력: <a href="https://store.tmotor.com/product/mn501-s-kv360-motor-navigator-type.html">T-MOTOR MN501-S KV360</a>, <code>design/research/rev3_prep/mn501s_max_weight.md</code></li>
<li>M5020 12S 추력표(±15 %, 추정): <code>design/research/rev3_prep/m5020_pusher.md</code>, <a href="https://www.apcprop.com/files/PER3_12x10E.dat">APC PER3</a></li>
<li>승압기 1800 W 40 A 약 434 g: <a href="https://www.amazon.com/Pasotim-Converter-Supply-Adjustable-Charger/dp/B0BJ264JL3">Pasotim</a>, <a href="https://robocraze.com/products/1800w-40a-dc-to-dc-adjustable-power-supply-step-up-module">Robocraze</a>. 1200 W 20 A(242 g)는 21 V 입력에서 약 420 W 로 부족: <a href="https://electrobes.com/product/1200w-20a-dc-converter-boost-step-up-power-supply-module-in-8-60v-out-12-83v-with-heat-sink-12v-to-24v-48v/">electrobes</a></li>
<li>배터리 150 Wh/kg 점검: <a href="https://genstattu.com/tattu-4500mah-22-2v-25c-6s1p-lipo-battery-pack-with-xt60-plug.html">Tattu 6S 4500 650 g</a></li>
<li>ArduPilot 천이: <a href="https://ardupilot.org/plane/docs/quadplane-transitions.html">QuadPlane transitions</a> · 호버 스로틀: <a href="https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html">VTOL tuning</a></li>
<li>내부: <code>design/sizing/SIZING.md</code>, <code>sweep.md</code>(보정 전), <code>check_numbers.md</code>, <code>check_feasibility.md</code>, <code>sweep_corrected.csv/json</code></li>
</ul>
</main></body></html>
`;
fs.writeFileSync(path.join(__dirname, 'sizing.html'), page);
console.log('sizing.html', page.length, 'bytes');
