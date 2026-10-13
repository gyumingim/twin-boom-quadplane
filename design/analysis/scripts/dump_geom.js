// Usage: node dump_geom.js b mVtol mPlane out.json   (mVtol/mPlane 'auto' -> autoMass)
const {computeDesign,autoMass}=require('./load_design.js');
const [b,mv,mp,out]=process.argv.slice(2);
let I={b:+b}; if(process.env.TAPER) I.taper=+process.env.TAPER;
if(mv==='auto'){ Object.assign(I,autoMass({b:+b})); } else { I.mVtol=+mv; I.mPlane=+mp; }
const D=computeDesign(I);
const W=D.wing,T=D.tail,F=D.fus,A=D.aero,B=D.boom,L=D.lift,P=D.push,S=D.spar,pa=D.parts;
const plain=o=>JSON.parse(JSON.stringify(o,(k,v)=>typeof v==='function'?undefined:v));
const g={inputs:plain(D.I), checks:plain((D.checks||[]).filter(c=>/비행거리|CG 허용|실속|꼬리/.test(c.name))),
 wing:{b:W.b,bc:W.bc,yb:W.yb,so:W.so,cr:W.cr,ct:W.ct,S:W.S,AR:W.AR,MAC:W.MAC,yMAC:W.yMAC,xLE:W.xLE,inc0:W.inc0,incTip:W.incTip,dih:W.dih,zTube0:W.zTube0,xTube:W.xTube,ail:W.ail,CLe:W.CLe,
   zChordRoot:W.sec(0).pts.reduce((m,p)=>p[0]<m[0]?p:m)[1], zTE_root:W.sec(0).pts[0][1], zLEtip:W.sec(W.b/2).pts.reduce((m,p)=>p[0]<m[0]?p:m)[1], zTEtip:W.sec(W.b/2).pts[0][1],
   zLEyb:W.sec(W.yb).pts.reduce((m,p)=>p[0]<m[0]?p:m)[1], zTEyb:W.sec(W.yb).pts[0][1], yEnd:S.yEnd},
 tail:plain(T), fus:{L:F.L,W:F.W,H:F.H,st:F.st,zbMin:F.zbMin,gear:plain(F.gear)}, boom:{y:B.y,z:B.z,r:B.r,x0:B.x0,x1:B.x1,L:B.L},
 lift:{xf:L.xf,xr:L.xr,R:L.R,inch:L.inch,zProp:L.zProp,hMot:L.hMot}, push:{x:P.x,z:P.z,R:P.R,inch:P.inch},
 aero:plain(A), parts:{mVest:pa.mVest,mPest:pa.mPest,xBat:pa.xBat,zCG:pa.zCG,items:pa.items,cells:pa.cells,mAh:pa.mAh},
 struct:{xBlk0:S.xBlk0,xBlk1:S.xBlk1,LenC:S.LenC,LenO:S.LenO}};
require('fs').writeFileSync(out,JSON.stringify(g,null,1));
console.log(out,'checks',(D.checks||[]).filter(c=>/비행거리/.test(c.name)).map(c=>c.val).join(''));
console.log(out,'b',g.wing.b,'mV',D.I.mVtol,'mP',D.I.mPlane,'S',g.wing.S,'MAC',g.wing.MAC.toFixed(1),'xCG',A.xCG,'NPf',A.NPf.toFixed(3));
