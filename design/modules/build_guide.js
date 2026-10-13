/* build_guide.js — ../build_guide.html 생성기
   node build_guide.js
   airframe_design.html 의 CSS · 입력 막대 · 스크립트(computeDesign + 모든 렌더 함수)를 복사하고
   parts / assembly / wiring / flight / guide 모듈을 인라인해서 하나의 HTML 로 만듦.
   airframe_design.html 은 읽기만 함. 설계 파일이나 모듈을 고친 뒤 다시 실행하면 됨. */
'use strict';
const fs = require('fs'), path = require('path');
const DIR = path.resolve(__dirname, '..');
const SRC = path.join(DIR, 'airframe_design.html');
const OUT = path.join(DIR, 'build_guide.html');
const html = fs.readFileSync(SRC, 'utf8');
const need = (cond, msg) => { if (!cond) throw new Error('build_guide: ' + msg); };

/* ---- 1. 설계 파일에서 조각 뽑기 ---- */
const css = html.slice(html.indexOf('<style>') + 7, html.indexOf('</style>'));
const b0 = html.indexOf('<div id="bar">'), b1 = html.indexOf('<main>');
need(b0 > 0 && b1 > b0, '입력 막대(#bar)를 찾지 못함');
let bar = html.slice(b0, b1).trim();
bar = bar.replace(/<nav>[\s\S]*?<\/nav>/, '%%NAV%%');
need(bar.includes('%%NAV%%'), 'nav 를 찾지 못함');
bar = bar.replace('<b>쿼드플레인 설계도</b>', '<b>쿼드플레인 제작 안내서</b>');
const s0 = html.indexOf('<script>'), s1 = html.lastIndexOf('</script>');
let script = html.slice(s0 + 8, s1);
const u0 = script.indexOf('/* ===================== 화면 갱신');
const u1 = script.indexOf("if(typeof module!=='undefined') module.exports");
need(u0 > 0 && u1 > u0, '화면 갱신 블록을 찾지 못함');
script = script.slice(0, u0) + '/* (화면 갱신 블록은 build_guide 의 안내서 컨트롤러로 대체) */\n' + script.slice(u1);
/* ---- 1b. 대기속도계 2개 (CR-P1) — design/cad/iface_pitot.py 사본 (out_pitot/pitot_iface.json) + 피토판 빌드 요약 (pitot_variant.json).
   없으면 PITOT_IFACE = null 이고 wiring 4-12 절을 건너뜀. 다시 만들기: cd design/cad && python out_pitot/make_variant_summary.py <manifest 2개> */
const PITOT_DIR = path.join(DIR, 'cad', 'out_pitot');
let pitot = null;
try {
  pitot = JSON.parse(fs.readFileSync(path.join(PITOT_DIR, 'pitot_iface.json'), 'utf8'));
  const vf = path.join(PITOT_DIR, 'pitot_variant.json');
  if (fs.existsSync(vf)) pitot.variant = JSON.parse(fs.readFileSync(vf, 'utf8'));
  delete pitot.handoff;
} catch (e) { console.warn('build_guide: pitot_iface.json 없음 → 4-12 절 생략'); }
const pitotJs = 'var PITOT_IFACE = ' + JSON.stringify(pitot).replace(/</g, String.fromCharCode(92) + 'u003c') + ';';   // </script> 방지
const mod = n => { const s = fs.readFileSync(path.join(__dirname, n), 'utf8'); need(!/<\/script/i.test(s), n + ' 안에 </script 가 있음'); return s; };

/* ---- 2. 단계 내비게이션 ---- */
const STAGES = [['stage0', '0', '요약·일정'], ['stage1', '1', '형상'], ['stage2', '2', '부품 도면'], ['stage3', '3', '출력·조립'], ['stage4', '4', '전장·배선'], ['stage5', '5', 'FC·시험'], ['stage6', '6', '실측 보정'], ['app', '부록', '공식']];
const nav = `<nav id="stnav">${STAGES.map(s => `<a href="#${s[0]}" data-st="${s[0]}"><b>${s[1]}</b> ${s[2]} <span class="np"></span></a>`).join('')}</nav>`;
bar = bar.replace('%%NAV%%', nav);

/* ---- 3. 안내서 전용 CSS ---- */
const gcss = `
:root{--gs1:#2a78d6;--gs2:#eb6834;--gs3:#1baf7a;--gs4:#eda100;--gs5:#e87ba4;--gs6:#008300;--gs7:#4a3aa7}
#bar{flex-wrap:wrap}
#stnav{flex-basis:100%;display:flex;flex-wrap:wrap;gap:4px;font-size:13px;margin-top:2px}
#stnav a{color:#cbd5e1;text-decoration:none;border:1px solid #334155;border-radius:16px;padding:2px 10px;background:#1e293b;white-space:nowrap}
#stnav a b{color:#93c5fd;margin-right:2px}
#stnav a .np{color:#94a3b8;font-size:11.5px}
#stnav a.on{background:#2563eb;border-color:#2563eb;color:#fff}#stnav a.on b,#stnav a.on .np{color:#fff}
#stnav a.done{border-color:#22c55e}#stnav a.done .np{color:#86efac}
[id]{scroll-margin-top:calc(var(--barH,120px) + 10px)}
section.stage{padding:0 0 4px;overflow:hidden}
.sbody{padding:0 20px}
.sh{background:linear-gradient(180deg,#eff6ff,#fff);border-bottom:1px solid var(--line);padding:16px 20px 14px;margin-bottom:14px}
.sh-top{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;margin-bottom:10px}
.sh-n{background:#1d4ed8;color:#fff;font-weight:800;border-radius:8px;padding:3px 12px;font-size:17px}
.sh-t{font-size:24px;font-weight:800;color:#0f172a}
.sh-time{margin-left:auto;background:#0f172a;color:#fff;border-radius:16px;padding:3px 12px;font-size:13.5px;font-weight:700}
.sh-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:10px}
.sh-b{background:#fff;border:1px solid var(--line);border-radius:10px;padding:8px 12px;font-size:14px}
.sh-b h4{margin:0 0 4px;font-size:13px;color:#1e3a8a;letter-spacing:.02em}
.sh-b ul{margin:0;padding-left:18px}.sh-b li{margin:0 0 3px}.sh-b p{margin:0 0 4px}
.sh-goal{border-left:5px solid #1d4ed8}.sh-tm{border-left:5px solid #f59e0b}
.gv{color:#1d4ed8;font-weight:700}
.sh-toc{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 0}
.sh-toc a{font-size:13px;text-decoration:none;color:#1e3a8a;background:#e0e7ff;border-radius:6px;padding:2px 9px}
.gate{margin-top:12px;border:2px solid #16a34a;border-radius:10px;background:#f0fdf4;padding:8px 14px}
.gate-h{display:flex;justify-content:space-between;font-weight:800;color:#166534;margin-bottom:4px}
.gate-p{font-weight:700;color:#15803d}
.gchk{display:flex;gap:8px;align-items:flex-start;margin:4px 0;font-size:14px;cursor:pointer}
.gchk input{margin-top:4px;width:16px;height:16px;flex:none}
.gchk input:checked+span{color:#6b7280;text-decoration:line-through;text-decoration-color:#9ca3af}
.gsub{margin:0 0 18px;padding-top:6px;border-top:1px dashed #cbd5e1}
.gsub:first-of-type{border-top:0}
h2.gsub-h{font-size:20px;border-bottom:0;margin:8px 0 10px;display:flex;align-items:center;gap:10px}
.gsub-n{background:#e0e7ff;color:#1e3a8a;border-radius:6px;padding:1px 9px;font-size:15px;font-weight:800}
.gnext{display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;margin:8px 20px 14px;padding-top:10px;border-top:1px solid var(--line);font-size:14px}
.gnext a{color:#1d4ed8;text-decoration:none;font-weight:700}
.gerr{border:2px solid #b91c1c;background:#fee2e2;color:#7f1d1d;border-radius:8px;padding:8px 12px;margin:8px 0;font-weight:700}
.g-ans .v{font-size:22px}
.gmap{display:flex;flex-wrap:wrap;align-items:stretch;gap:6px}
.gmap-c{flex:1 1 140px;border:1px solid var(--line);border-radius:10px;padding:8px 10px;text-decoration:none;color:var(--ink);background:#fafbfc;display:flex;flex-direction:column;gap:2px;font-size:13px}
.gmap-c b{font-size:14px}.gmap-c span:last-child{color:var(--mut)}
.gmap-n{background:#1d4ed8;color:#fff;border-radius:50%;width:24px;height:24px;display:inline-flex;align-items:center;justify-content:center;font-weight:800}
.gmap-ar{align-self:center;color:#94a3b8;font-weight:800}
.gantt .g-grid{stroke:#e5e7eb;stroke-width:1}
.gantt .g-ax{fill:#6b7280;font-size:12px}
.gantt .g-lab{fill:#111827;font-size:14px;font-weight:700}
.gantt .g-val{fill:#374151;font-size:12.5px;paint-order:stroke;stroke:#fff;stroke-width:4px;stroke-linejoin:round}
.gantt .g-mark{stroke:#0f172a;stroke-width:1.4;stroke-dasharray:5 4}
.gantt .g-end{fill:#0f172a;font-size:14px;font-weight:800}
h1 small{display:block;font-size:14px;font-weight:400;color:var(--mut);margin-top:4px}
@media (max-width:700px){#bar{padding:8px 12px}#bar label{flex-wrap:wrap;max-width:100%}#mhint{flex-basis:100%}#bar select{max-width:calc(100vw - 90px)}main{overflow-x:hidden}.sh,.sbody{padding-left:12px;padding-right:12px}.gnext{margin-left:12px;margin-right:12px}.sh-t{font-size:20px}.sh-time{margin-left:0}#stnav{overflow-x:auto;flex-wrap:nowrap}}
text.wr-big,text.wr-bt,text.wr-bs,text.wr-bsg{paint-order:stroke;stroke:#fff;stroke-width:3px;stroke-linejoin:round}
@media print{#stnav{display:none}.gate{break-inside:avoid}}
`;

/* ---- 4. 컨트롤러 ---- */
const ctrl = `
(function(){
  if(typeof document==='undefined') return;
  const $=id=>document.getElementById(id);
  const ids=['in_b','in_mp','in_mv','in_tail','in_printer','in_vs','in_cl','in_chord','in_motor','in_lprop','in_cells','in_taper','in_boom','in_bedx','in_bedy','in_bedz','in_nose','in_gear'];
  const readInputs=()=>({b:+$('in_b').value,mPlane:+$('in_mp').value,mVtol:+$('in_mv').value,tail:$('in_tail').value,printer:$('in_printer').value,Vs:+$('in_vs').value,CLmax:+$('in_cl').value,taper:+$('in_taper').value,boomRatio:+$('in_boom').value,bedX:+$('in_bedx').value,bedY:+$('in_bedy').value,bedZ:+$('in_bedz').value,noseExt:($('in_nose').value.trim()===''?'auto':+$('in_nose').value),gear:$('in_gear').value,chord:($('in_chord').value.trim()===''?0:+$('in_chord').value),liftMotor:$('in_motor').value,liftProp:($('in_lprop')?+$('in_lprop').value:0),cells:+$('in_cells').value});
  const hint=()=>{ const b=+$('in_b').value; $('mhint').textContent=b>0?'설계 기준 4.4 kg(여유 10 % 포함, b 1800) · 1.5~2.5 m 데이터 1기뿐이라 축척은 참고만':''; };
  const KEY='qpGuide.chk.v1'; let store={};
  try{ store=JSON.parse(localStorage.getItem(KEY)||'{}')||{}; }catch(e){ store={}; }
  const save=()=>{ try{ localStorage.setItem(KEY,JSON.stringify(store)); }catch(e){} };
  const barH=()=>{ const b=$('bar'); if(b) document.documentElement.style.setProperty('--barH',b.offsetHeight+'px'); };
  function progress(){
    GUIDE_STAGES.forEach(s=>{
      const boxes=Array.from(document.querySelectorAll('[data-gk^="'+s.id+':"]')), n=boxes.filter(x=>x.checked).length, t=boxes.length;
      document.querySelectorAll('[data-gp="'+s.id+'"]').forEach(e=>{ e.textContent=t?n+' / '+t+' 완료':''; });
      const a=document.querySelector('#stnav a[data-st="'+s.id+'"]'); if(a){ a.querySelector('.np').textContent=t?n+'/'+t:''; a.classList.toggle('done',!!t&&n===t); }
    });
  }
  document.addEventListener('change',e=>{ const k=e.target&&e.target.dataset&&e.target.dataset.gk; if(!k) return; store[k]=e.target.checked; save(); progress(); });
  let D=null;
  function render(){
    hint();
    try{ const I=readInputs(); if(!(I.b>=600&&I.mVtol>0&&I.mPlane>0&&I.mPlane<=I.mVtol&&I.taper>0.2&&I.boomRatio>0.1)) throw new Error('입력값 확인 (비행기 무게 ≤ VTOL 무게)');
      if(I.printer==='custom'&&!(I.bedX>=100&&I.bedY>=100&&I.bedZ>=100)) throw new Error('프린터 베드 크기 확인');
      D=computeDesign(I); window.__D=D;
      const out=buildGuide(D);
      for(const k in out){ const el=$('g_'+k); if(el) el.innerHTML=out[k]; }
      document.querySelectorAll('[data-gk]').forEach(el=>{ el.checked=!!store[el.dataset.gk]; });
      progress();
      $('nose_now').textContent=D.noseAuto?'(자동: '+D.fus.ext+' mm)':'';
      $('err').textContent='';
    }catch(e){ $('err').textContent='오류: '+e.message; console.error(e); }
    barH();
  }
  ids.forEach(id=>$(id).addEventListener('input',render));
  $('in_printer').addEventListener('change',()=>{ const P=PRINTERS[$('in_printer').value]; if(P){ $('in_bedx').value=P.X; $('in_bedy').value=P.Y; $('in_bedz').value=P.Z; } render(); });
  $('btn_mass').addEventListener('click',()=>{ const btn=$('btn_mass'); btn.disabled=true; btn.textContent='계산 중…';
    setTimeout(()=>{ try{ const m=autoMass(readInputs()); $('in_mv').value=m.mVtol; $('in_mp').value=m.mPlane; render(); }catch(e){ $('err').textContent='오류: '+e.message; } btn.disabled=false; btn.textContent='b에 맞춰 무게 채우기'; },20); });
  document.addEventListener('click',e=>{ const b=e.target.closest('[data-csv]'); if(!b||!D) return; const k=b.dataset.csv;
    if(k==='mm'){ const all=['root','join','end','tip','stab','finR','finT'].map(n=>'# '+n+' (x,y,z mm)\\n'+sectionCSV(D,n,'mm')).join('\\n\\n'); download('sections_b'+D.I.b+'_mm.txt',all); }
    else download(k+'_b'+D.I.b+'_cm.csv',sectionCSV(D,k,'cm')); });
  try{ const q=new URLSearchParams(location.search); const map={b:'in_b',mp:'in_mp',mv:'in_mv',tail:'in_tail',vs:'in_vs',taper:'in_taper',boom:'in_boom',printer:'in_printer',nose:'in_nose',gear:'in_gear',chord:'in_chord',motor:'in_motor',lprop:'in_lprop',cells:'in_cells'}; for(const k in map) if(q.has(k)) $(map[k]).value=q.get(k);
    const P=PRINTERS[$('in_printer').value]; if(P){ $('in_bedx').value=P.X; $('in_bedy').value=P.Y; $('in_bedz').value=P.Z; } }catch(e){}
  /* 현재 단계 표시 */
  let tick=false;
  const active=()=>{ tick=false; const off=(parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--barH'))||120)+40; let cur=GUIDE_STAGES[0].id;
    GUIDE_STAGES.forEach(s=>{ const el=$(s.id); if(el&&el.getBoundingClientRect().top<=off) cur=s.id; });
    document.querySelectorAll('#stnav a').forEach(a=>a.classList.toggle('on',a.dataset.st===cur)); };
  window.addEventListener('scroll',()=>{ if(!tick){ tick=true; requestAnimationFrame(active); } },{passive:true});
  window.addEventListener('resize',barH);
  render(); active();
  if(location.hash){ const t=document.getElementById(location.hash.slice(1)); if(t) setTimeout(()=>t.scrollIntoView(),50); }
})();
`;

/* ---- 5. 조립 ---- */
const stamp = new Date().toISOString().slice(0, 16).replace('T', ' ');
const page = `<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>쿼드플레인 단계별 제작 안내서</title>
<!-- 자동 생성: modules/build_guide.js (${stamp}) · 원본 airframe_design.html + modules/*.js. 직접 고치지 말고 원본을 고친 뒤 다시 생성하세요. -->
<style>
${css}
${gcss}
</style>
</head>
<body>
${bar}

<main>
  <h1>트윈붐 쿼드플레인 단계별 제작 안내서<small>0 요약 → 1 형상 → 2 부품 도면 → 3 출력·조립 → 4 전장·배선 → 5 비행 제어기·시험 → 6 실측 보정. 위쪽 막대에서 날개폭·무게를 바꾸면 모든 그림·표·일정이 즉시 다시 계산됩니다.</small></h1>
  <p class="note">단위는 mm, 각도는 °입니다. 좌표 기준: <b>x = 0 은 동체 코 끝, +x 는 뒤쪽</b> · <b>y = 날개폭 방향(+우측)</b> · <b>z = 위쪽, z = 0 은 동체 기준선</b>. 각 단계는 <b>목표 · 필요한 입력 · 결과물 · 예상 시간 · 다음 단계로 가기 전 체크리스트</b>로 시작합니다. 체크 표시는 이 브라우저에만 저장됩니다.</p>
${STAGES.map(s => `  <div id="g_${s[0]}"></div>`).join('\n')}
</main>

<script>
${script}
</script>
<script>
${mod('parts.js')}
</script>
<script>
${mod('assembly.js')}
</script>
<script>
${pitotJs}
</script>
<script>
${mod('wiring.js')}
</script>
<script>
${mod('flight.js')}
</script>
<script>
${mod('guide.js')}
</script>
<script>
"use strict";
${ctrl}
</script>
</body>
</html>
`;
/* 원본 설계 문서의 '섹션 N' 표기를 안내서의 절 번호로 바꿈 (원본은 수정하지 않음) */
const SECMAP = [['섹션 9의', '3-0 절의'], ['섹션 8 부품 추천', '4-A 절 부품 추천'], ['섹션 8 예상 무게', '4-A 절 예상 무게'], ['(8번 섹션)', '(4-A 절)'], ['섹션 2의', '1-3 절의'], ['섹션 0의', '0-1 절의'], ['구조 표는 섹션 7.', '구조 표는 1-5b 절.'], ['섹션 8 참고', '4-A 절 참고']];
let pageOut = page;
for (const [f, t] of SECMAP) pageOut = pageOut.split(f).join(t);
fs.writeFileSync(OUT, pageOut, 'utf8');
console.log('wrote', OUT, (pageOut.length / 1024).toFixed(0) + ' KB');
