const fs=require('fs'),vm=require('vm');
const ROOT=require("path").resolve(__dirname,"..","..","..","..");
const html=fs.readFileSync(ROOT+'/design/airframe_design.html','utf8');
let js=html.slice(html.indexOf('<script>')+8,html.lastIndexOf('</script>'));
js+='\n;module.exports.__int={pushSolve,pushPerf,APC12x10E,PUSH_MOTORS,RHO,IN,G};';
const mod={exports:{}};
vm.runInNewContext(js,{module:mod,console,Math,JSON},{filename:'a.html'});
module.exports=mod.exports;
