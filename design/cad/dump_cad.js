// dump_cad.js — computeDesign + partsDerive + payloadFor 를 CAD용 JSON 하나로 덤프
// Usage: node dump_cad.js '<inputs JSON>' out.json
//   inputs 예: {"b":1800,"mPlane":2.3,"mVtol":3.3}   ("mVtol":"auto" → autoMass)
// 함수(wAt, sec 등)는 JSON 으로 못 나가므로 샘플링해서 같이 넣음 (samples.*).
const path = require('path'), fs = require('fs');
const DES = path.join(__dirname, '..');
const { computeDesign, autoMass } = require(path.join(DES, 'analysis', 'scripts', 'load_design.js'));
const { partsDerive } = require(path.join(DES, 'modules', 'parts.js'));
const Pay = require(path.join(DES, 'analysis', 'payload.js'));

const [inpJson, out] = process.argv.slice(2);
let I = JSON.parse(inpJson || '{}');
if (I.mVtol === 'auto') { delete I.mVtol; delete I.mPlane; Object.assign(I, autoMass(I)); }
const G = computeDesign(I);
const K = partsDerive(G);
let P = null; try { P = Pay.payloadFor(G); } catch (e) { P = { error: String(e) }; }

const plain = o => JSON.parse(JSON.stringify(o, (k, v) => typeof v === 'function' ? undefined : v));
const W = G.wing, F = G.fus, T = G.tail;

/* --- 날개 단면 샘플 (JS sec() 그대로, 전역 x,z) --- */
const ys = new Set([0, W.yb, W.b / 2, G.spar.yEnd, W.ail.y1, W.ail.y2, W.ail.ym]);
for (const c of W.cuts.c.cuts.concat(W.cuts.o.cuts, (G.print.cuts.A || {}).cuts || [])) ys.add(Math.abs(c));
for (let y = 0; y <= W.b / 2 + 1e-6; y += 25) ys.add(y);
const wingSecs = [...ys].sort((a, b) => a - b).map(y => { const s = W.sec(y); return { y, c: s.c, fs: s.fs, inc: s.inc, zTube: s.zTube, zMax: s.zMax, zMin: s.zMin, pts: s.pts }; });

/* --- 동체 외형 샘플 (반폭 w, 윗면 zt, 아랫면 zb, 모서리 R rc) --- */
const st = F.st, fusS = [];
const rcAt = x => { let rc = st[st.length - 1].rc; for (let i = 1; i < st.length; i++) if (x <= st[i].x) { const t = (x - st[i - 1].x) / ((st[i].x - st[i - 1].x) || 1); rc = st[i - 1].rc + t * (st[i].rc - st[i - 1].rc); break; } return rc; };
for (let x = 0; x <= F.L + 1e-6; x += (x < 40 ? 1 : 2)) fusS.push([+x.toFixed(3), F.wAt(x), F.ztAt(x), F.zbAt(x), rcAt(x)]);
if (fusS[fusS.length - 1][0] < F.L) fusS.push([F.L, F.wAt(F.L), F.ztAt(F.L), F.zbAt(F.L), rcAt(F.L)]);

/* --- 핀(수직꼬리) 앞전/시위 선형식 --- */
const fj = K.fin; const finLin = { zr: fj.zr, xLEr: fj.xLEr, cr: fj.cr, zTop: T.zFinTop, xLEtop: fj.xLE(T.zFinTop), chTop: fj.ch(T.zFinTop) };

const g = {
  meta: { generated: new Date().toISOString(), src: ['airframe_design.html', 'modules/parts.js', 'analysis/payload.js'], units: 'mm, g, deg', datum: 'x nose tip +aft, y +right, z up' },
  inputs: plain(G.I),
  G: plain(G),
  K: plain(K),
  payload: plain(P),
  samples: { wingSecs, fus: { cols: ['x', 'w', 'zt', 'zb', 'rc'], rows: fusS }, fin: finLin }
};
fs.writeFileSync(out, JSON.stringify(g));
console.log(out, 'b', W.b, 'mV', G.I.mVtol, 'mP', G.I.mPlane, 'L', F.L, 'cr', W.cr);
