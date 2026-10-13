#!/usr/bin/env node
/* design/sizing/build_range_page.js — range_final.json → range.html (자체 포함 한국어 페이지, 인라인 SVG 차트)
   실행 (저장소 루트): node design/sizing/range_final.js && node design/sizing/build_range_page.js */
'use strict';
const fs = require('fs'), path = require('path');
const D = JSON.parse(fs.readFileSync(path.join(__dirname, 'range_final.json'), 'utf8'));
const SC = Object.keys(D.meta.kcal), CR = Object.keys(D.meta.crit);
const FK = { closure: 'closure', stall: '실속', transition: '천이', cruiseThrust: '순항추력', spar: '스파', boom: '붐', battC: '방전율', print: '출력', shape: '형상', energy: '에너지', chord240: '시위>240', TW: 'T/W', TWsag: 'T/W21V', error: '오류' };
// 압축 행: [scen, b, chord, mAh, km, AUW, TW, TWsag, Vs, acc, flightMin, cruiseMin, Vcr, failsS, failsR1, failsR2]
const rows = D.rows.filter(r => !r.error).map(r => [SC.indexOf(r.scen), r.b, r.chord, r.mAh, r.km, r.AUW, r.TW, r.TWsag, r.Vs, r.accTr, r.flightMin, r.cruiseMin, r.Vcr,
  ...CR.map(k => r.fails_by[k].map(x => FK[x] || x).join(' '))]);
const DATA = { sc: SC.map(s => D.meta.scen[s].name), cr: CR.map(k => ({ k, n: D.meta.crit[k].name, TW: D.meta.crit[k].TW, TWsag: D.meta.crit[k].TWsag })), b: D.meta.grid.b, ch: D.meta.grid.chord, m: D.meta.grid.mAh, rows };

const C = (sc, k) => D.candidates[sc + '.' + k];
const pick = (sc, k, s) => C(sc, k)[s];
const card = (tag, title, r, k, note, rec) => {
  const z = r.sens;
  return `<article class="card${rec ? ' rec' : ''}"><div class="tag">${tag}</div><h3>${title}</h3>
<div class="big">${r.km} km <span>순항 ${r.cruiseMin}분 · 전체 ${r.flightMin}분</span></div>
<dl>
<dt>날개폭 / 시위</dt><dd>${r.b} / ${r.chord} mm · 리프트 ${r.liftProp}″ · 푸셔 ${r.pushProp}</dd>
<dt>배터리</dt><dd>6S ${r.mAh} mAh · ${r.batG} g · ${r.Wh} Wh · ${r.C} C / 정격 ${r.Crating} C</dd>
<dt>닫힘 무게</dt><dd>${r.AUW} kg (출력물 ${r.printedG} g)</dd>
<dt>T/W 22.2 V / 21 V</dt><dd>${r.TW} / ${r.TWsag} (부하 19 V 추정 ${z.TWterm19})</dd>
<dt>실속 · 천이 가속</dt><dd>${r.Vs} m/s · ${r.accTr} m/s² (21 V ${r.accTrSag})</dd>
<dt>순항</dt><dd>${r.Vcr} m/s (1.4·Vs) · ${r.PcrW} W · L/D ${r.LD}</dd>
<dt>민감도 (추정)</dt><dd>1.3·Vs ${z.v13.km} · 맞춘 푸셔 ${z.fit.km} · 항력×1.3 ${z.drag13.km} · CLmax 1.10 실속 ${z.cl110.Vs} m/s</dd>
<dt>왕복 반경</dt><dd>무풍 ${z.wind.r0} · 바람 5 m/s ${z.wind.r5} · 8 m/s ${z.wind.r8} km</dd>
</dl><p class="cn">${note}</p></article>`;
};
const cards = [
  card('추천 · 기준 S', '현행 기준, 출력물 1.5 kg 이면', pick('light', 'S', 'A'), 'S', '같은 기체에 출력물이 1.8 kg 이면 8000 mAh 팩 → 21.9 km, 계산기 무게(약 2.1 kg)면 7000 mAh → 17.5 km. 기체는 그대로, 팩만 바꾼다.', true),
  card('완화 R1', '21 V T/W ≥ 1.67, 출력물 1.8 kg', pick('gate', 'R1', 'A'), 'R1', '같은 b 2050 / 235 기체에 12000 15C 팩. 출력물 1.5 kg 이면 16000 팩 → 52.1 km. 부하 전압에서 T/W 약 1.65 = 호버 스로틀 약 0.6 한계.', false),
  card('완화 R2', '22.2 V ≥ 1.8, 출력물 1.5 kg', pick('light', 'R2', 'A'), 'R2', '거리 최대지만 T/W 여유가 가장 작다. 부하 19 V 에서 T/W 약 1.47 (호버 스로틀 약 0.68) — 권하지 않음.', false),
  card('작고 가벼움 · 기준 S', '가장 작은 통과 기체', pick('light', 'S', 'C'), 'S', '18″ 대신 17″ 프롭. 운반·출력 부담이 가장 작다. b 2050 보다 약 8 km 짧다.', false),
];

const css = `:root{--bg:#f7f7f5;--surface:#fcfcfb;--card:#ffffff;--ink:#0b0b0b;--ink2:#52514e;--ink3:#7a7975;--line:#e3e2dc;--grid:#ecebe6;--accent:#2a78d6;
--s1:#2a78d6;--s2:#eb6834;--s3:#1baf7a;--s4:#eda100;--seq0:#dbe8f8;--seq1:#2a78d6;--seq2:#0e3f80;--fail:#e8e7e2;--failtw:#f3d9cf;--warn:#b54708;--rec:#1baf7a}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#121211;--surface:#1a1a19;--card:#20201f;--ink:#ffffff;--ink2:#c3c2b7;--ink3:#8f8e86;--line:#353532;--grid:#2a2a28;--accent:#3987e5;
--s1:#3987e5;--s2:#d95926;--s3:#199e70;--s4:#c98500;--seq0:#1d324d;--seq1:#3987e5;--seq2:#b9d5f7;--fail:#2a2a28;--failtw:#4a2c22;--warn:#f0a36b;--rec:#199e70}}
:root[data-theme="dark"]{--bg:#121211;--surface:#1a1a19;--card:#20201f;--ink:#ffffff;--ink2:#c3c2b7;--ink3:#8f8e86;--line:#353532;--grid:#2a2a28;--accent:#3987e5;
--s1:#3987e5;--s2:#d95926;--s3:#199e70;--s4:#c98500;--seq0:#1d324d;--seq1:#3987e5;--seq2:#b9d5f7;--fail:#2a2a28;--failtw:#4a2c22;--warn:#f0a36b;--rec:#199e70}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 system-ui,-apple-system,"Segoe UI","Apple SD Gothic Neo","Malgun Gothic",sans-serif}
main{overflow-wrap:anywhere;max-width:1040px;margin:0 auto;padding:20px 16px 60px}
h1{font-size:1.6rem;margin:.2em 0 .1em;line-height:1.3}h2{font-size:1.2rem;margin:2em 0 .5em;padding-top:.6em;border-top:1px solid var(--line)}h3{font-size:1.02rem;margin:.2em 0 .4em}
p,li{color:var(--ink)}.sub{color:var(--ink2);margin:0 0 1em}.note{color:var(--ink2);font-size:.88rem}
.hero{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(190px,100%),1fr));gap:10px;margin:16px 0}
.stat{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}.stat b{display:block;font-size:1.5rem;font-variant-numeric:tabular-nums}.stat span{color:var(--ink2);font-size:.85rem}
.ctl{display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center;background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:10px 12px;position:sticky;top:0;z-index:2}
.ctl label{font-size:.88rem;color:var(--ink2);display:flex;flex-wrap:wrap;gap:4px;align-items:center;max-width:100%;min-width:0}select{font:inherit;color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:6px;padding:4px 6px;max-width:100%}
.fig{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:12px;margin:12px 0}.fig h3{margin:0 0 2px}.fig .cap{color:var(--ink2);font-size:.85rem;margin:4px 0 0}
svg{display:block;width:100%;height:auto}svg text{fill:var(--ink2);font-size:14px;font-family:inherit}svg .ax{stroke:var(--line)}svg .gr{stroke:var(--grid)}
.legend{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:.85rem;color:var(--ink2);margin:4px 0}.legend i{display:inline-block;width:14px;height:3px;border-radius:2px;vertical-align:middle;margin-right:5px}
.legend i.dot{width:9px;height:9px;border-radius:50%}.legend i.box{width:12px;height:12px;border-radius:2px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px}.card.rec{border:2px solid var(--rec)}
.tag{display:inline-block;font-size:.75rem;color:var(--ink2);border:1px solid var(--line);border-radius:99px;padding:1px 8px}.rec .tag{color:var(--ink);border-color:var(--rec)}
.big{font-size:1.7rem;font-weight:700;font-variant-numeric:tabular-nums}.big span{display:block;font-size:.85rem;font-weight:400;color:var(--ink2)}
dl{display:grid;grid-template-columns:auto 1fr;gap:3px 10px;margin:8px 0;font-size:.86rem}dt{color:var(--ink2)}dd{margin:0;font-variant-numeric:tabular-nums}
.cn{font-size:.85rem;color:var(--ink2);margin:6px 0 0}
.tw{overflow-x:auto;-webkit-overflow-scrolling:touch}table{border-collapse:collapse;font-size:.86rem;min-width:100%}th,td{border-bottom:1px solid var(--line);padding:5px 8px;text-align:left;vertical-align:top;font-variant-numeric:tabular-nums}th{color:var(--ink2);font-weight:600}
.choose li{margin:.5em 0}.warn{color:var(--warn)}code{font-size:.9em}a{color:var(--accent)}
#tip{position:fixed;pointer-events:none;background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:6px 8px;font-size:.8rem;box-shadow:0 2px 8px rgba(0,0,0,.15);display:none;z-index:9;max-width:260px}`;

const best = pick('light', 'S', 'A');
const html = `<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>비행거리 최적 크기</title><style>${css}</style></head>
<body><main>
<h1>비행거리 최적 크기 — 6S 푸셔</h1>
<p class="sub">트윈붐 쿼드플레인 · 리프트 MN501-S 360KV ×4 · 푸셔 AT3520 KV550 + APC 12×10E · 6S 배터리 하나. 만든 날 ${new Date(D.meta.generated).toLocaleDateString('sv-SE')} · 계산 <code>design/sizing/range_final.js</code> (계산기 <code>airframe_design.html</code> 커밋 2c70175, 메모리 패치). <b>모든 숫자는 추정이다.</b></p>

<div class="hero">
<div class="stat"><b>b 2050 / 235</b><span>거리 최적 기체 (출력물 시나리오·기준 거의 모두 같음)</span></div>
<div class="stat"><b>${best.km} km</b><span>현행 기준 S, 출력물 1.5 kg, 6S 10000 · 전체 ${best.flightMin}분</span></div>
<div class="stat"><b>21.9 km</b><span>같은 기준, 출력물 1.8 kg (6S 8000)</span></div>
<div class="stat"><b>0 점</b><span>실속·천이 때문에만 떨어진 점 — 거리를 막는 것은 T/W</span></div>
</div>

<h2>답: 실속·천이 대신 비행거리로 할 수 있나</h2>
<ul>
<li><b>된다.</b> 목표를 비행거리(km)로 두고 실속 ≤ 15 m/s, 천이 가속 ≥ 1 m/s², T/W ≥ 2.0, 구조는 필수 조건으로 남겼다. 실속·천이 때문에만 탈락한 점은 0 개다. 통과점의 실속은 최대 ${Math.max(...D.rows.filter(r => CR.some(k => !r.fails_by[k].length)).map(r => r.Vs))} m/s, 천이 가속은 최소 ${Math.min(...D.rows.filter(r => CR.some(k => !r.fails_by[k].length)).map(r => r.accTr))} m/s² 다.</li>
<li><b>비행거리를 막는 것은 리프트 T/W(특히 21 V)와 출력물 무게다.</b> 배터리를 키우면 무게가 늘어 T/W 가 먼저 한계에 닿는다.</li>
<li><b>기준 완화(요청하신 것)</b>: R1(21 V ≥ 1.67)이면 같은 기체로 약 +60 % 더 간다. 하지만 부하 전압에서 호버 스로틀이 약 0.6 한계에 닿는다. 그래서 추천은 현행 S 이고, R1 은 출력물을 저울로 잰 뒤의 선택지로 둔다.</li>
</ul>

<div class="ctl">
<label>출력물 무게 <select id="selS">${SC.map((s, i) => `<option value="${i}"${s === 'light' ? ' selected' : ''}>${D.meta.scen[s].name}</option>`).join('')}</select></label>
<label>T/W 기준 <select id="selK">${CR.map((k, i) => `<option value="${i}">${k} ${D.meta.crit[k].name} (22.2 V ≥ ${D.meta.crit[k].TW}, 21 V ≥ ${D.meta.crit[k].TWsag})</option>`).join('')}</select></label>
</div>

<div class="fig"><h3>날개폭별 최대 비행거리 (시위별)</h3><div class="legend" id="lg1"></div><div id="c1"></div>
<p class="cap">각 날개폭에서 통과한 팩 가운데 가장 먼 값. 시위 245·250 은 합친 중앙 조각(시위 ≤ 240) 결정 때문에 쓸 수 없어 점선(비교용). b 2050 의 봉우리는 18″ 리프트 프롭이 들어가는 첫 날개폭이라서 생긴다(붐 간격 비 0.356, 한계 0.36 — 여유 약 8 mm).</p></div>

<div class="fig"><h3>배터리 용량별 비행거리 (상위 날개폭, 시위 235)</h3><div class="legend" id="lg2"></div><div id="c2"></div>
<p class="cap">채운 점 = 고른 기준 통과, 빈 점 = 탈락(대부분 T/W). 세로 점선 = 그 날개폭에서 T/W 기준을 넘는 마지막 팩(T/W 상한). 팩은 시판 6S 크기·무게만.</p></div>

<div class="fig"><h3>통과 영역 (날개폭 × 배터리, 시위 235·240 중 나은 쪽)</h3><div class="legend"><span><i class="box" style="background:var(--seq1)"></i>통과 — 진할수록 멀리</span><span><i class="box" style="background:var(--failtw)"></i>T/W 로만 탈락</span><span><i class="box" style="background:var(--fail)"></i>다른 사유 탈락</span></div><div id="c3"></div>
<p class="cap">칸 숫자 = 비행거리 km (통과 칸만). 칸에 손가락·마우스를 올리면 탈락 사유가 나온다.</p></div>

<h2>후보</h2>
<div class="cards">${cards.join('')}</div>
<p class="note">비행거리 = (배터리 80 % − 이륙 호버 1 분 − 착륙 호버 1.5 분 − 앞·뒤 천이) ÷ 순항 전력 × 순항 속도. 순항 속도는 1.4·Vs(실속 여유 하한)에 붙어 있다. 공력만 보면 약 1.22·Vs 가 가장 멀리 가지만 실속에 너무 가깝다. 1.3·Vs 로 날면 약 +3 %. 무풍 편도 길이이며 왕복 반경은 그 절반 이하다.</p>

<h2>검산 정정 반영</h2>
<div class="tw"><table><tr><th>정정</th><th>반영</th><th>영향</th></tr>
<tr><td>배터리 150 Wh/kg 한 값</td><td>시판 6S 팩 무게·정격 C 표 (6000~16000)</td><td>큰 팩이 가벼워짐, 12000·16000 은 15C 로 판정</td></tr>
<tr><td>없는 팩 크기 (11000)</td><td>시판 크기만 격자에</td><td>후보 B 가 사라짐</td></tr>
<tr><td>착륙장치 PLA (결정 2026-10-05)</td><td>카본판 무게 × 2.1 (약 +160 g)</td><td>닫힘 무게 +0.15~0.2 kg</td></tr>
<tr><td>"최대 비행거리 속도" 이름</td><td>1.4·Vs 하한이라고 표시, 1.3·Vs·하한 없음 따로 계산</td><td>+3~5 %</td></tr>
<tr><td>푸셔 모델 토크 12 % 낮음</td><td>맞춘 모델(KV 482, R 0.081 Ω)은 민감도로</td><td>거리 +7~11 %, 본 계산은 보수 쪽</td></tr>
<tr><td>항력 (출력 표면·이음매)</td><td>×1.3 민감도</td><td>거리 −20 %</td></tr>
<tr><td>CLmax 1.25 가정</td><td>1.10 민감도</td><td>추천안 실속 14.4 m/s (통과), R1·R2 무거운 점은 탈락</td></tr>
<tr><td>21 V = 모터 단자 전압</td><td>부하 19 V 추정 T/W (× 0.88) 표시</td><td>S 추천안 1.84, R1 1.65</td></tr></table></div>

<h2>배터리 팩 (판매처 표기)</h2>
<div class="tw"><table><tr><th>팩</th><th>무게</th><th>Wh</th><th>Wh/kg</th><th>정격</th><th>출처</th></tr>
${D.meta.packs.map(p => `<tr><td>${p.name}</td><td>${p.g} g</td><td>${Math.round(p.mAh / 1000 * 22.2)}</td><td>${Math.round(p.mAh / 1000 * 22.2 / p.g * 1000)}</td><td>${p.C} C</td><td><a href="${p.src}">링크</a></td></tr>`).join('')}</table></div>
<p class="note">8000 mAh 는 판매처마다 1050~1174 g 로 다르다(무거운 쪽 사용). 닫힘 여유 10 % 는 배터리를 포함한 전체에 그대로 곱했다.</p>

<h2>사용자가 고를 것</h2>
<ol class="choose">
<li><b>T/W 기준</b> — <b>추천: 현행 S 유지</b> (22.2 V·21 V 모두 ≥ 2.0). R1 은 +60 % 거리지만 배터리 끝·부하 전압에서 호버 스로틀이 약 0.6 으로 여유가 없다. 고르면 <code>CHANGE_REQUESTS.md</code> 로 가고 다음 리비전에서 반영한다.</li>
<li><b>기체 크기</b> — <b>추천: b 2050 / 시위 235, 리프트 18″, 푸셔 12×10E.</b> 거의 모든 시나리오·기준에서 거리 최적이 이 점이다. <span class="warn">단, 18″ 가 들어갈 여유가 약 8 mm 뿐</span> — 형상 담당이 실제 추력선 높이로 다시 재야 한다. 안 되면 b 2100 (S·1.5 kg 기준 21.6 km)으로.</li>
<li><b>배터리</b> — 기체는 그대로 두고 <b>출력물을 저울로 잰 뒤</b> 고른다. S 기준(b 2050 출력물 기준): 약 1.55 kg → 6S 10000 25C (31.7 km), 약 1.93 kg → 6S 8000 25C (21.9 km), 약 2.19 kg → 6S 7000 25C (17.5 km).</li>
<li><b>출력물 무게 관문</b> — 거리를 정하는 가장 큰 변수. 현행 기준에서 출력물 약 0.3 kg 마다 비행거리 약 10 km (팩 한 단계). 전부 PLA 추세(KCAL 1.72)면 통과점이 없다. 추천: rev3 CAD 시작 전 출력물 ≤ 1.8 kg 을 관문으로.</li>
</ol>

<h2>남은 위험 (측정할 것)</h2>
<ul><li>실제 출력물 무게 (시편 출력 후 저울) · 팩 내부저항과 147 A 부하 전압 · AT3520 + 12×10E 정지 추력 · 첫 비행 순항 전력(항력 보정) · CLmax.</li>
<li>스파 외측 응력 여유가 추천안에서 1.01 (경계). 통합 담당이 튜브 규격을 확인해야 한다.</li></ul>
<p class="note">근거 문서: <code>design/sizing/RANGE.md</code>, 검산 <code>check_range_numbers.md</code>, <code>check_range_feasibility.md</code>. 모터: <a href="https://store.tmotor.com/product/mn501-s-kv360-motor-navigator-type.html">MN501-S</a>, <a href="https://store.tmotor.com/product/at3520-long-shaft-fixed-wing-motor.html">AT3520</a>. 호버 스로틀 정상 범위: <a href="https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html">ArduPilot</a>.</p>
</main>
<div id="tip"></div>
<script>
const D=${JSON.stringify(DATA)};
const $=id=>document.getElementById(id);
const NS='http://www.w3.org/2000/svg';
const tip=$('tip');
function showTip(e,t){tip.textContent=t;tip.style.display='block';const x=Math.min(e.clientX+12,innerWidth-270);tip.style.left=x+'px';tip.style.top=(e.clientY+12)+'px';}
function hideTip(){tip.style.display='none';}
function el(n,a,p){const e=document.createElementNS(NS,n);for(const k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e;}
function hov(node,t){node.addEventListener('mousemove',e=>showTip(e,t));node.addEventListener('mouseleave',hideTip);node.addEventListener('touchstart',e=>{showTip(e.touches[0],t);},{passive:true});}
const COL=['var(--s1)','var(--s2)','var(--s3)','var(--s4)'];
function frame(W,H,m,xs,ys,xl,yl,xt,yt){const s=el('svg',{viewBox:'0 0 '+W+' '+H,role:'img'});
 const X=v=>m.l+(v-xs[0])/(xs[1]-xs[0])*(W-m.l-m.r), Y=v=>H-m.b-(v-ys[0])/(ys[1]-ys[0])*(H-m.t-m.b);
 yt.forEach(v=>{el('line',{x1:m.l,x2:W-m.r,y1:Y(v),y2:Y(v),class:'gr'},s);const t=el('text',{x:m.l-6,y:Y(v)+4,'text-anchor':'end'},s);t.textContent=v;});
 xt.forEach(v=>{const t=el('text',{x:X(v),y:H-m.b+16,'text-anchor':'middle'},s);t.textContent=v;});
 el('line',{x1:m.l,x2:W-m.r,y1:H-m.b,y2:H-m.b,class:'ax'},s);
 let t=el('text',{x:(m.l+W-m.r)/2,y:H-4,'text-anchor':'middle'},s);t.textContent=xl;
 t=el('text',{x:12,y:m.t-8},s);t.textContent=yl;return {s,X,Y};}
const sel=()=>({si:+$('selS').value,ki:+$('selK').value});
const ok=(r,ki)=>r[13+ki]==='';
function yMax(){return 60;}
function chart1(){const {si,ki}=sel(),W=720,H=300,m={l:44,r:16,t:28,b:42};
 const f=frame(W,H,m,[1700,2500],[0,yMax()],'날개폭 b (mm)','비행거리 km',[1700,1900,2100,2300,2500],[0,10,20,30,40,50,60]);
 const lg=$('lg1');lg.innerHTML='';
 D.ch.forEach((c,ci)=>{const pts=[];D.b.forEach(b=>{const q=D.rows.filter(r=>r[0]===si&&r[1]===b&&r[2]===c&&(r[13+ki]===''||r[13+ki]==='시위>240'));if(q.length){const best=q.sort((a,z)=>z[4]-a[4])[0];pts.push(best);}else pts.push(null);});
  let d='',pen=false;pts.forEach((p,i)=>{if(!p){pen=false;return;}d+=(pen?'L':'M')+f.X(p[1]).toFixed(1)+' '+f.Y(p[4]).toFixed(1);pen=true;});
  el('path',{d,fill:'none',stroke:COL[ci],'stroke-width':2,'stroke-dasharray':c>240?'5 4':'','stroke-linejoin':'round'},f.s);
  pts.forEach(p=>{if(!p)return;const g=el('circle',{cx:f.X(p[1]),cy:f.Y(p[4]),r:4,fill:c>240?'var(--surface)':COL[ci],stroke:COL[ci],'stroke-width':2},f.s);
   const h=el('circle',{cx:f.X(p[1]),cy:f.Y(p[4]),r:11,fill:'transparent'},f.s);
   hov(h,'b '+p[1]+' / 시위 '+p[2]+' · 6S '+p[3]+' mAh · '+p[5]+' kg · '+p[4]+' km · T/W '+p[6]+' / '+p[7]+' · 전체 '+p[10]+'분'+(c>240?' (시위>240, 비교용)':''));});
  lg.insertAdjacentHTML('beforeend','<span><i style="background:'+COL[ci]+'"></i>시위 '+c+(c>240?' (비교용)':'')+'</span>');});
 $('c1').innerHTML='';$('c1').appendChild(f.s);}
function chart2(){const {si,ki}=sel(),W=720,H=300,m={l:44,r:16,t:28,b:42};
 // 상위 날개폭: 이 시나리오·기준에서 거리 최대 b 4 개 (시위 235)
 const bestB=D.b.map(b=>{const q=D.rows.filter(r=>r[0]===si&&r[1]===b&&r[2]===235&&ok(r,ki));return {b,km:q.length?Math.max(...q.map(r=>r[4])):-1};}).filter(x=>x.km>0).sort((a,z)=>z.km-a.km).slice(0,4).map(x=>x.b).sort((a,z)=>a-z);
 const bs=bestB.length?bestB:[1950,2050,2100,2200];
 const f=frame(W,H,m,[5000,17000],[0,yMax()],'배터리 6S 용량 (mAh)','비행거리 km',[6000,8000,10000,12000,16000],[0,10,20,30,40,50,60]);
 const lg=$('lg2');lg.innerHTML='';
 bs.forEach((b,i)=>{const q=D.rows.filter(r=>r[0]===si&&r[1]===b&&r[2]===235).sort((a,z)=>a[3]-z[3]);
  el('path',{d:q.map((r,j)=>(j?'L':'M')+f.X(r[3]).toFixed(1)+' '+f.Y(r[4]).toFixed(1)).join(''),fill:'none',stroke:COL[i],'stroke-width':2,'stroke-linejoin':'round'},f.s);
  const pass=q.filter(r=>ok(r,ki));if(pass.length){const last=pass[pass.length-1];el('line',{x1:f.X(last[3]),x2:f.X(last[3]),y1:f.Y(last[4])-14,y2:H-m.b,stroke:COL[i],'stroke-dasharray':'3 3','stroke-width':1.5},f.s);}
  q.forEach(r=>{const p=ok(r,ki);el('circle',{cx:f.X(r[3]),cy:f.Y(r[4]),r:4.5,fill:p?COL[i]:'var(--surface)',stroke:COL[i],'stroke-width':2},f.s);
   const h=el('circle',{cx:f.X(r[3]),cy:f.Y(r[4]),r:11,fill:'transparent'},f.s);
   hov(h,'b '+b+' · 6S '+r[3]+' mAh · '+r[5]+' kg · '+r[4]+' km · T/W '+r[6]+' / '+r[7]+(p?' · 통과':' · 탈락: '+r[13+ki]));});
  lg.insertAdjacentHTML('beforeend','<span><i style="background:'+COL[i]+'"></i>b '+b+'</span>');});
 lg.insertAdjacentHTML('beforeend','<span><i class="dot" style="border:2px solid var(--ink3)"></i>빈 점 = 탈락</span><span>┊ T/W 상한</span>');
 $('c2').innerHTML='';$('c2').appendChild(f.s);}
function chart3(){const {si,ki}=sel(),bs=D.b,ms=D.m,cw=40,chh=34,l=58,t=10,W=l+bs.length*cw+8,H=t+ms.length*chh+44;
 const s=el('svg',{viewBox:'0 0 '+W+' '+H,role:'img'});
 const kmMax=Math.max(1,...D.rows.filter(r=>r[0]===si&&r[2]<=240&&ok(r,ki)).map(r=>r[4]));
 ms.slice().reverse().forEach((mAh,yi)=>{const y=t+yi*chh;const tx=el('text',{x:l-6,y:y+chh/2+4,'text-anchor':'end'},s);tx.textContent=(mAh/1000)+'k';
  bs.forEach((b,xi)=>{const x=l+xi*cw;const q=D.rows.filter(r=>r[0]===si&&r[1]===b&&r[3]===mAh&&r[2]<=240);
   const p=q.filter(r=>ok(r,ki)).sort((a,z)=>z[4]-a[4])[0];let fill,txt;
   if(p){const a=p[4]/kmMax;fill='color-mix(in oklab, var(--seq1) '+Math.round(35+65*a)+'%, var(--seq0))';txt='b '+b+' / 시위 '+p[2]+' · 6S '+mAh+' · '+p[5]+' kg · '+p[4]+' km · 전체 '+p[10]+'분 · T/W '+p[6]+' / '+p[7];}
   else{const r=q.sort((a,z)=>a[13+ki].split(' ').length-z[13+ki].split(' ').length)[0];const why=r?r[13+ki]:'?';const twOnly=r&&why.split(' ').every(w=>w==='T/W'||w==='T/W21V');fill=twOnly?'var(--failtw)':'var(--fail)';txt='b '+b+' · 6S '+mAh+' · 탈락: '+why+(r?' (T/W '+r[6]+' / '+r[7]+', '+r[5]+' kg)':'');}
   const rc=el('rect',{x:x+1,y:y+1,width:cw-2,height:chh-2,rx:3,fill},s);hov(rc,txt);
   if(p){const tt=el('text',{x:x+cw/2,y:y+chh/2+4,'text-anchor':'middle',style:'fill:'+(p[4]/kmMax>0.55?'#fff':'var(--ink)')+';font-size:10px;pointer-events:none'},s);tt.textContent=Math.round(p[4]);}});});
 bs.forEach((b,xi)=>{if(xi%2)return;const tx=el('text',{x:l+xi*cw+cw/2,y:t+ms.length*chh+16,'text-anchor':'middle'},s);tx.textContent=b;});
 let tx=el('text',{x:l+bs.length*cw/2,y:H-4,'text-anchor':'middle'},s);tx.textContent='날개폭 b (mm)';
 $('c3').innerHTML='';const wrap=document.createElement('div');wrap.className='tw';wrap.appendChild(s);s.style.minWidth='620px';$('c3').appendChild(wrap);}
function draw(){chart1();chart2();chart3();}
$('selS').addEventListener('change',draw);$('selK').addEventListener('change',draw);
draw();
</script>
</body></html>
`;
fs.writeFileSync(path.join(__dirname, 'range.html'), html);
console.error('range.html', html.length, 'bytes');
