// Snapshot computeDesign from ../../airframe_design.html (read-only) and expose it.
const fs=require('fs'),path=require('path'),vm=require('vm');
const src=path.join(__dirname,'..','..','airframe_design.html');
const html=fs.readFileSync(src,'utf8');
const m=html.match(/<script>([\s\S]*?)<\/script>/);
const code=m[1];
fs.writeFileSync(path.join(__dirname,'design_snapshot.js'),code);
const mod={exports:{}};
vm.runInNewContext(code,{module:mod,console,Math,JSON,Object,Array,Number,String,isFinite,Error,Set,Map});
module.exports=mod.exports;
