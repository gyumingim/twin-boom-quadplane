const C=require('./load.js'); const fs=require('fs');
const out={};
for(const m of [8.9,9.0,9.1,9.2]){ const D=C.computeDesign({mVtol:m}); const A=D.aero;
  const row=[]; for(let V=0;V<=26.001;V+=0.5){ const d=A.dragAt(Math.max(V,0.5),m,D.wing.CLe); row.push([V,d.D,d.q]); }
  out[m]={tab:row,fPar:A.fPar,gear:A.fParts.gear,Vs:A.Vs_v,Vtr:A.Vtr,Vcr:A.Vcr,CLe:D.wing.CLe,acc:D.parts.accTr,TpTr:D.parts.TpTr,Dtr:D.parts.Dtr, xCG:A.xCG, xCGfly:A.xCGfly, pushX:D.push.x, pushZ:D.push.z};
}
// flight numbers
const fsrc=fs.readFileSync(require('path').resolve(__dirname,'..','..','..','modules','flight.js'),'utf8'); const vm=require('vm');
const fm={exports:{}}; vm.runInNewContext(fsrc,{module:fm,console,Math,JSON,Object,Array,Number,String,isFinite,window:{}});
const D=C.computeDesign({}); const N=fm.exports.flightNumbers(D);
out.flight={vMin:N.vMin,vTrim:N.vTrim,tAcc:N.tAcc,dAcc:N.dAcc,transFail:N.transFail,Vs:N.Vs,as:N.qAssist||N.assist};
const Df=C.computeDesign({legFair:1}); out.fair={tAcc:fm.exports.flightNumbers(Df).tAcc};
const Dold=C.computeDesign({gear:'arch'}); out.old={tAcc:fm.exports.flightNumbers(Dold).tAcc,acc:Dold.parts.accTr,gear:Dold.aero.fParts.gear,fPar:Dold.aero.fPar,m:Dold.I.mVtol};
console.log(JSON.stringify(out.flight),JSON.stringify(out.fair),JSON.stringify(out.old), out[8.9].xCG, out[8.9].xCGfly, out[8.9].pushX);
fs.writeFileSync('drag.json',JSON.stringify(out));
