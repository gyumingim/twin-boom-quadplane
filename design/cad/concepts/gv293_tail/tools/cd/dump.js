const M=require('./cd_lib.js'); const out={};
for(const b of [1500,1800,2050,2200]){const D=M.computeDesign({b});
 out[b]={S:D.wing.S,MAC:D.wing.MAC,b:D.wing.b,yb:D.wing.yb,xACw:D.aero.xACw,xr:D.lift.xr,R:D.lift.R,zProp:D.lift.zProp,
 zB:D.boom.z,rB:D.boom.r,pz:D.push.z,pR:D.push.R,px:D.push.x,
 tail:(({xs,ch,hf,cfr,cft,Vh,Vv,lh,lv,Sht,Sv,zStabUnder,xFinLE,xFinTE,tcS,bs,elevC,rudC})=>({xs,ch,hf,cfr,cft,Vh,Vv,lh,lv,Sht,Sv,zStabUnder,xFinLE,xFinTE,tcS,bs,elevC,rudC}))(D.tail),
 stabPush:D.clr.stabPush, rearDiskFin:D.clr.rearDiskFin};}
require('fs').writeFileSync('cd_dump.json',JSON.stringify(out,null,1)); console.log(JSON.stringify(out[2050]));
