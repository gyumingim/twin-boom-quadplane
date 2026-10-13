#!/usr/bin/env node
/* design/sim/tools/extract_design.js — computeDesign + flight.js(flightNumbers, paramList) 값을 읽어
   design/sim/data/design_inputs.json 으로 저장 (읽기 전용: 다른 파일은 쓰지 않음).
   쓰는 법 (저장소 루트):  node design/sim/tools/extract_design.js
   변형 (2026-10-09, 천이 재시험): node design/sim/tools/extract_design.js --in '{"mVtol":9.05}' --out design/sim/data/design_inputs_bare.json [--legtrim]
     --legtrim = 푸셔 조사(design/research/pusher2/PUSHER_TRANSITION.md 2-2 B안) 관 덮개 CD 0.10 + 엘보·발 CD × 0.4 를 항력 곡선에 반영
                 (computeDesign fParts.gear 의 fBare/fFaired 차로 관 면적을 되돌려 구함, 간섭 1.10 그대로). 추정. */
'use strict';
const fs=require('fs'),path=require('path'),vm=require('vm');
const ROOT=path.resolve(__dirname,'..','..','..');
const html=fs.readFileSync(path.join(ROOT,'design','airframe_design.html'),'utf8');
const js=html.slice(html.indexOf('<script>')+8,html.lastIndexOf('</script>'));
const mod={exports:{}};
vm.runInNewContext(js,{module:mod,console,Math,JSON},{filename:'airframe_design.html'});
const C=mod.exports;
const fsrc=fs.readFileSync(path.join(ROOT,'design','modules','flight.js'),'utf8');
const fm={exports:{}}; const ctx={module:fm,console,Math,JSON,Object,Array,Number,String,isFinite,window:{}};
vm.runInNewContext(fsrc,ctx,{filename:'flight.js'});
const F=fm.exports;
const argv=process.argv.slice(2); const arg=(k)=>{const i=argv.indexOf(k); return i>=0?argv[i+1]:null;};
const INP=arg('--in')?JSON.parse(arg('--in')):{}; const LEGTRIM=argv.includes('--legtrim');
const G=C.computeDesign(INP);
const N=F.flightNumbers(G);
// paramList is not exported; re-run file with a hook that exposes it
const src2=fsrc.replace('root.flightNumbers=flightNumbers;','root.flightNumbers=flightNumbers; root.paramList=paramList;');
const ctx2={module:{exports:{}},console,Math,JSON,Object,Array,Number,String,isFinite};
ctx2.window=ctx2; ctx2.self=ctx2; ctx2.globalThis=ctx2;
vm.runInNewContext(src2.replace('(function(root){','(function(root){root=root||this;'),ctx2,{filename:'flight.js'});
let params=[];
try{ const P=(ctx2.paramList||ctx2.window.paramList); params=P(G,N).map(r=>({group:r.g,name:r.n,value:r.v,old:r.old,why:r.why})); }catch(e){ console.error('paramList 실패:',e.message); }
const pick=(o)=>{const s={}; for(const [k,v] of Object.entries(o||{})) if(typeof v!=='object'&&typeof v!=='function') s[k]=v; return s;};
// pusher thrust / drag curves sampled
const P=G.push, A=G.aero, W=G.wing;
let legInfo=null, dfRemove=0;
if(A.fParts&&A.fParts.gear!==undefined){ const Gb=C.computeDesign(Object.assign({},INP,{legFair:0})), Gf=C.computeDesign(Object.assign({},INP,{legFair:1}));
  const fBare=Gb.aero.fParts.gear, fFair=Gf.aero.fParts.gear, At4=(fBare-fFair)/0.9, rest=fBare-At4;   // At4 = 4·D·L노출 (m²), rest = 4·(0.9·A엘보+0.8·A발)
  const fTrim=0.10*At4+0.4*rest;
  legInfo={fBare,fFaired:fFair,fTrim,At4,rest,used:LEGTRIM?'trim':(+(INP.legFair||0)>0?'faired':'bare')};
  if(LEGTRIM) dfRemove=1.10*(A.fParts.gear-fTrim); }
const curve=[]; for(let V=0;V<=30.001;V+=1){ const T=(P.perf&&P.perf.T)?P.perf.T(V):NaN; let D=NaN; try{ const r=A.dragAt(Math.max(V,0.5),G.I.mVtol,W.CLe); D=r.D-dfRemove*r.q; }catch(e){} const Tsag=(P.perf&&P.perf.Tsag)?P.perf.Tsag(V):NaN; curve.push({V,T,D,Tsag}); }
const out={generated:new Date().toISOString(),variant:{inputs:INP,legtrim:LEGTRIM,legDrag:legInfo,dfRemove_m2:dfRemove},source:{computeDesign:'design/airframe_design.html',flight:'design/modules/flight.js'},
  I:G.I,wing:pick(G.wing),aero:pick(G.aero),lift:pick(G.lift),push:pick(G.push),parts:pick(G.parts),tail:pick(G.tail),fus:pick(G.fus),boom:pick(G.boom),
  flight:pick(N),pusherCurve:curve,params};
fs.mkdirSync(path.join(__dirname,'..','data'),{recursive:true});
const dst=arg('--out')?path.resolve(arg('--out')):path.join(__dirname,'..','data','design_inputs.json');
fs.writeFileSync(dst,JSON.stringify(out,null,1));
console.log('wrote',dst,'params',params.length);
