/* export_verify.js — b = 1200 / 1800 / 2500 로 내보내기 파일을 만들고 검증
   node export_verify.js [b1 b2 ...]
   · export/b####/ 에 모든 파일 저장
   · XML 정상 여부 (python xml.etree 로 파싱)
   · tools/avl*.exe 가 있으면 .avl+.mass 를 실제로 읽혀 안정미계수(ST) → 중립점·Cma 출력
   · OpenVSP vspscript.exe 경로를 환경변수 VSPSCRIPT 로 주면 스크립트를 실행해 .vsp3 생성 */
'use strict';
const fs = require('fs'), path = require('path'), cp = require('child_process');
const core = require('./build_core').load();
const E = require('./exporters');
const spans = process.argv.slice(2).map(Number).filter(Boolean);
const BS = spans.length ? spans : [1200, 1800, 2500];
const OUT = path.join(__dirname, 'export');
const avlExe = ['avl.exe', 'avl352.exe', 'avl3.40.exe', 'avl3.35.exe'].map(f => path.join(__dirname, 'tools', f)).find(f => fs.existsSync(f));
const vspExe = process.env.VSPSCRIPT && fs.existsSync(process.env.VSPSCRIPT) ? process.env.VSPSCRIPT : null;

function xmlOK(file) {
  try { cp.execFileSync('python', ['-c', 'import sys,xml.etree.ElementTree as E; r=E.parse(sys.argv[1]).getroot(); print(r.tag, len(r.findall(".//wing")), len(r.findall(".//Point_Mass")))', file], { encoding: 'utf8' }); return true; }
  catch (e) { console.log('  XML 오류:', e.stdout || e.message); return false; }
}
function runAVL(dir, base) {
  const cmd = fs.readFileSync(path.join(dir, base + '_avl_cmd.txt'), 'utf8');   // 사용자에게 주는 명령 파일 그대로 사용
  const r = cp.spawnSync(avlExe, [], { cwd: dir, input: cmd, encoding: 'latin1', timeout: 60000 });
  return (r.stdout || '') + (r.stderr || '');
}
const grab = (txt, re) => { const m = txt.match(re); return m ? +m[1] : NaN; };

const summary = [];
for (const b of BS) {
  const inp = { b };
  if (b !== 1800) Object.assign(inp, core.autoMass({ b }));   // 1800 은 기본 3.3 kg, 나머지는 b 에 맞춘 무게
  const G = core.computeDesign(inp);
  const base = 'quadplane_b' + b, dir = path.join(OUT, 'b' + b);
  fs.mkdirSync(dir, { recursive: true });
  const ex = E.exportAll(G, { name: base });
  for (const [f, t] of Object.entries(ex.files)) fs.writeFileSync(path.join(dir, f), t, 'utf8');
  const row = { b, mVtol: G.I.mVtol, S: G.wing.S, MAC: +G.wing.MAC.toFixed(1), xCG: G.aero.xCG, xNP_hand: +G.aero.xNP.toFixed(1), SM_hand: +(100 * G.aero.SM).toFixed(1), mass_g: Math.round(ex.mass.m), xCGmass: +ex.mass.x.toFixed(1) };
  row.xml = xmlOK(path.join(dir, base + '_xflr5.xml'));
  if (avlExe) {
    const out = runAVL(dir, base);
    fs.writeFileSync(path.join(dir, base + '_avl_log.txt'), out);
    const err = /\*\*\*|Error|error|not found/i.test(out) ? (out.match(/.*(\*\*\*|rror|not found).*/g) || []).slice(0, 4) : [];
    row.avl_xNP = grab(out, /Xnp\s*=\s*([-\d.E+]+)/);
    row.avl_CLa = grab(out, /CLa\s*=\s*([-\d.E+]+)/);
    row.avl_Cma = grab(out, /Cma\s*=\s*([-\d.E+]+)/);
    row.avl_Cnb = grab(out, /Cnb\s*=\s*([-\d.E+]+)/);
    row.avl_Clb = grab(out, /Clb\s*=\s*([-\d.E+]+)/);
    row.avl_Cnd3 = grab(out, /Cnd0?3\s*=\s*([-\d.E+]+)/);     // rudder
    row.avl_trim_alpha = grab(out, /Alpha\s*=\s*([-\d.E+]+)/g.exec(out) ? /[\s\S]*Alpha\s*=\s*([-\d.E+]+)/ : /x^/);
    row.avl_trim_elev = grab(out, /[\s\S]*elevator\s*=\s*([-\d.E+]+)/);
    row.avl_CL = grab(out, /[\s\S]*CLtot\s*=\s*([-\d.E+]+)/);
    row.avl_SM = +(100 * (row.avl_xNP - row.xCGmass) / G.wing.MAC).toFixed(1);
    if (err.length) row.avl_msgs = err;
  }
  if (vspExe) {
    // OpenVSP 는 한글 경로에 .vsp3 를 못 씀 → 영문 임시 폴더에서 실행 후 복사
    const tmp = fs.mkdtempSync(path.join(require('os').tmpdir(), 'vspx_'));
    fs.writeFileSync(path.join(tmp, base + '.vspscript'), ex.files[base + '.vspscript']);
    const chk = 'void main(){ ReadVSPFile("' + base + '.vsp3"); Update(); array<string> @ids = FindGeoms();\n' +
      ' for (int i = 0; i < int(ids.size()); i++) { vec3d a = GetGeomBBoxMin(ids[i], 0, true); vec3d c = GetGeomBBoxMax(ids[i], 0, true);\n' +
      '  Print("BBOX " + GetGeomName(ids[i]) + " " + a.x() + " " + a.y() + " " + a.z() + " " + c.x() + " " + c.y() + " " + c.z()); }\n' +
      ' string w = FindGeomsWithName("MainWing")[0]; Print("AREA " + GetParmVal(w, "TotalArea", "WingGeom") + " " + GetParmVal(w, "TotalSpan", "WingGeom"));\n' +
      ' while (GetNumTotalErrors() > 0) { ErrorObj e = PopLastError(); Print("ERR " + e.GetErrorString()); } }\n';
    fs.writeFileSync(path.join(tmp, 'check.vspscript'), chk);
    const r = cp.spawnSync(vspExe, ['-script', base + '.vspscript'], { cwd: tmp, encoding: 'utf8', timeout: 180000 });
    const r2 = cp.spawnSync(vspExe, ['-script', 'check.vspscript'], { cwd: tmp, encoding: 'utf8', timeout: 180000 });
    const log = (r.stdout || '') + (r.stderr || '') + '\n--- check ---\n' + (r2.stdout || '') + (r2.stderr || '');
    fs.writeFileSync(path.join(dir, base + '_vsp_log.txt'), log);
    const v3 = path.join(tmp, base + '.vsp3');
    row.vsp3 = fs.existsSync(v3);
    if (row.vsp3) fs.copyFileSync(v3, path.join(dir, base + '.vsp3'));
    const am = log.match(/AREA ([\d.e+-]+) ([\d.e+-]+)/); if (am) { row.vsp_area = +(+am[1]).toFixed(0); row.vsp_span = +(+am[2]).toFixed(1); }
    row.vsp_bbox = (log.match(/BBOX .*/g) || []).map(l => { const p = l.trim().split(/\s+/); return p[1] + ' x' + Math.round(+p[2]) + '..' + Math.round(+p[5]) + ' y' + Math.round(+p[3]) + '..' + Math.round(+p[6]) + ' z' + Math.round(+p[4]) + '..' + Math.round(+p[7]); });
    row.vsp_err = (log.match(/(ERR .*|Error Code.*|parm 없음.*)/g) || []).slice(0, 5);
  }
  summary.push(row);
}
console.log(JSON.stringify(summary, null, 1));
console.log('AVL:', avlExe || '(없음)', ' VSP:', vspExe || '(VSPSCRIPT 미지정)');
