// What-if: computeDesign range / cruise checks with the boom-leg parasite drag instead of the old gear allowance.
// Reads design_snapshot.js (written by load_design.js), replaces the fParts 'gear' term (rev3.4b computeDesign: legDrag.f,
// its own boom-leg formula; 0.003*b/1800 only for the old belly arch) with a constant flat-plate area, and evaluates computeDesign.
// Does NOT modify airframe_design.html.  Label 'computeDesign' = unchanged calculator.
// Usage: node leg_range.js <b> <out.json> <label=f_m2> [<label=f_m2> ...]   (masses 8.9 9.2 9.4, override with MASSES=8.6,9.0)
const fs = require('fs'), path = require('path'), vm = require('vm');
require('./load_design.js');   // refreshes design_snapshot.js from airframe_design.html
const code = fs.readFileSync(path.join(__dirname, 'design_snapshot.js'), 'utf8');
const PAT = 'gear:legsOn?legDrag.f:0.003*b/1800';
if (!code.includes(PAT)) { console.error('fParts gear term not found: ' + PAT); process.exit(2); }
const [b, out, ...vars] = process.argv.slice(2);
const masses = (process.env.MASSES || '8.9,9.2,9.4').split(',').map(Number);
function load(src) {
  const mod = { exports: {} };
  vm.runInNewContext(src, { module: mod, console, Math, JSON, Object, Array, Number, String, isFinite, Error, Set, Map });
  return mod.exports.computeDesign;
}
const variants = [['computeDesign', null]].concat(vars.map(v => { const [k, f] = v.split('='); return [k, +f]; }));
const res = { b: +b, pattern: PAT, generated: new Date().toISOString(), rows: [] };
const pick = (D, re) => (D.checks || []).filter(c => re.test(c.name)).map(c => ({ name: c.name, val: c.val, st: c.st }));
for (const [label, f] of variants) {
  const cd = load(f === null ? code : code.replace(PAT, 'gear:' + f));
  for (const m of masses) {
    const D = cd({ b: +b, mVtol: m });   // mPlane = calculator default
    const A = D.aero, P = D.parts;
    const rng = pick(D, /비행거리/)[0];
    const km = rng ? +((rng.val.match(/([\d.]+)\s*km/) || [])[1]) : null;
    const minCr = rng ? +((rng.val.match(/([\d.]+)\s*분/) || [])[1]) : null;
    res.rows.push({ label, f_gear: f === null ? D.aero.fParts.gear : f, m, km, min_cruise: minCr, fPar: A.fPar, LDmax: A.LDmax, VLDmax: A.VLDmax,
      Vcr: A.Vcr, LDcr: P.LDcr, PcrTot: P.PcrTot, Dcr: P.Dcr, TpCr: P.TpCr,
      red: (D.checks || []).filter(c => c.st === 'r').map(c => c.name + ': ' + c.val),
      cruise_checks: pick(D, /순항|천이|비행거리/) });
  }
}
fs.writeFileSync(out, JSON.stringify(res, null, 1));
for (const r of res.rows) console.log(r.label.padEnd(14), 'm', r.m, 'f_gear', r.f_gear.toFixed(4), 'fPar', r.fPar.toFixed(4), 'LDmax', r.LDmax.toFixed(2), '@', r.VLDmax.toFixed(1),
  'range', r.km, 'km', r.min_cruise, 'min', 'red:', r.red.length ? r.red.join(' | ') : '-');
