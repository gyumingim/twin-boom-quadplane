const M=require('./cd_lib.js'); const D=M.computeDesign({b:2050});
for(const k of Object.keys(D)){const v=D[k]; if(v&&typeof v==='object'&&!Array.isArray(v)) console.log(k, Object.keys(v).join(','));}
