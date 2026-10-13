#!/usr/bin/env node
/* design/sizing/range_final.js — 비행거리 최대화 스윕, 검산 정정 반영판 (2026-10-05)
   사이징 담당. range_sweep.js(커밋 d407b0d) 다음 판. 계산기 design/airframe_design.html 의 designSummary 를 메모리로 불러 씀 — 계산기 파일은 고치지 않음.
   실행 (저장소 루트):  node design/sizing/range_final.js      → range_final.json · range_final.csv (약 2~4 분)
   검산(check_range_numbers.md · check_range_feasibility.md) 정정을 메모리 패치로 반영:
     정정 3   배터리 = 시판 6S 팩 표(무게·정격 C, 출처 아래 PACKS). 150 Wh/kg 한 값 대신. 격자 = 시판 크기만 (6000~16000).
     정정 3b  11000 같은 없는 크기 제외.
     착륙장치 PLA (DECISIONS 2026-10-05): 카본판 무게 × 2.1 (같은 굽힘 강성 PLA, check_range_numbers 2장 추정 +160 g).
     정정 1   순항 속도 1.4·Vs 는 "탐색 하한"이라고 표시. 민감도로 1.3·Vs 하한과 하한 없음(공력 최적) 값을 따로 냄.
     정정 2   푸셔 모델을 공식 시험 토크에 맞춘 값(유효 KV 482, R 0.081 Ω) = 민감도(낙관 쪽). 본 계산은 계산기 모델(보수 쪽).
     위험     항력 × 1.3 (출력 표면·이음매), CLmax 1.10 → 후보마다 민감도.
   출력물 시나리오 (KCAL 메모리 패치): light 1.5 kg · gate 1.8 kg (리뷰 권고 무게 관문) · calc 계산기(KCAL 1.11) · pla 전부 PLA 추세(KCAL 1.72)
   T/W 기준 세트(사용자 "기준완화 해봐"): S 현행 / R1 / R2. 판정 한계(HARD, verify.py)는 바꾸지 않음. 모든 수치는 추정. */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm'), os = require('os'), cp = require('child_process');
const ROOT = path.resolve(__dirname, '..', '..');
const HTML = path.join(ROOT, 'design', 'airframe_design.html');
const OUT = __dirname;

/* 시판 6S LiPo 팩 (판매처 표기 무게, 연속 정격 C) */
const PACKS = [
  { mAh: 6000, g: 885, C: 35, name: 'Tattu 6S 6000 35C', src: 'https://www.buddyrc.com/products/tattu-35c-22-2v-6s-6000mah-lipo-battery-pack-with-xt60-plug' },
  { mAh: 7000, g: 870, C: 25, name: 'Tattu 6S 7000 25C', src: 'https://genstattu.com/tattu-7000mah-6s1p-25c-22-2v-lipo-battery-pack-with-xt60-plug.html' },
  { mAh: 8000, g: 1160, C: 25, name: 'Tattu 6S 8000 25C', src: 'https://www.getfpv.com/tattu-8000mah-6s-25c-lipo-battery.html' },
  { mAh: 10000, g: 1400, C: 25, name: 'Tattu G-TECH 6S 10000 25C', src: 'https://store.foxtech.com/tattu-g-tech-22-2v-6s-10000mah-25c-lipo-battery/' },
  { mAh: 12000, g: 1670, C: 15, name: 'Tattu Plus 6S 12000 15C', src: 'https://www.getfpv.com/tattu-plus-12000mah-22-2v-15c-6s-lipo-smart-battery-pack.html' },
  { mAh: 16000, g: 1932, C: 15, name: 'Tattu 6S 16000 15C', src: 'https://www.getfpv.com/tattu-16000mah-6s-15c-lipo-battery.html' },
];
const GEARK = 2.1;
const GRID = { b: Array.from({ length: 17 }, (_, i) => 1700 + 50 * i), chord: [235, 240, 245, 250], mAh: PACKS.map(p => p.mAh) };
const CHORD_MAX_CENTRE = 240;
const CRIT = {
  S: { name: '현행', TW: 2.0, TWsag: 2.0 },
  R1: { name: '완화1', TW: 2.0, TWsag: 1.67 },
  R2: { name: '완화2', TW: 1.80, TWsag: 1.67 },
};
const SCEN = { light: { name: '출력물 1.5 kg (경량 목표)', g: 1500 }, gate: { name: '출력물 1.8 kg (무게 관문)', g: 1800 }, calc: { name: '계산기 출력물 (KCAL 1.11)' }, pla: { name: '전부 PLA 추세 (KCAL 1.72)' } };

function patchJS(o) {
  const html = fs.readFileSync(HTML, 'utf8');
  let js = html.slice(html.indexOf('<script>') + 8, html.lastIndexOf('</script>'));
  const rep = (a, b) => { if (!js.includes(a)) throw new Error('패치 대상 없음: ' + a.slice(0, 60)); js = js.replace(a, b); };
  rep('const KCAL=1.11;', 'var KCAL=' + o.kcal + ';');
  rep('const mBat=Ebat/o.packWhkg*1000;', 'const mBat=(__PACKG(mAh)>0)?__PACKG(mAh):Ebat/o.packWhkg*1000;');
  rep('2*X.wG*X.tG*(F.gear.track+2*F.gear.h)/1000*1.6,', '2*X.wG*X.tG*(F.gear.track+2*F.gear.h)/1000*1.6*' + GEARK + ',');
  rep('const Vlo=Math.max(1.4*Vs_v,8)', 'const Vlo=Math.max(' + (o.vlo || 1.4) + '*Vs_v,8)');
  if (o.drag && o.drag !== 1) {
    rep('const fPar=1.10*', 'const fPar=' + o.drag + '*1.10*');
    rep('return {D:q*Sm2*cdw+q*fPar+Di', 'return {D:q*Sm2*cdw*' + o.drag + '+q*fPar+Di');
  }
  if (o.fit) rep("kv:550,cells:6,mass:218,massSrc:'공식 (케이블 포함)',propDef:12,model:true,R:0.14,", "kv:482,cells:6,mass:218,massSrc:'공식 (케이블 포함)',propDef:12,model:true,R:0.081,");
  return js;
}
function load(o) {
  const js = patchJS(o), mod = { exports: {} };
  const __PACKG = m => { const p = PACKS.find(q => q.mAh === Math.round(m)); return p ? p.g : 0; };
  vm.runInNewContext(js, { module: mod, console, Math, JSON, __PACKG }, { filename: 'airframe_design.html' });
  return mod.exports;
}
const r2 = v => Math.round(v * 100) / 100, r1 = v => Math.round(v * 10) / 10;
const packOf = m => PACKS.find(p => p.mAh === m);

function compact(s, scen, b, chord, mAh) {
  if (s.error) return { scen, b, chord, mAhIn: mAh, error: s.error };
  const st = s.struct, rg = s.range;
  return {
    scen, b, chord, mAhIn: mAh,
    AUW: s.closure.mVtol, mVest: s.closure.mVest, conv: s.closure.converged,
    mAh: s.battery.mAh, batG: s.battery.g, Wh: s.battery.Wh, C: s.battery.C, Crating: s.battery.Crating, Ipeak: s.battery.Ipeak, hoverOnlyMin: s.battery.hoverMin,
    liftProp: s.lift.prop, TW: s.lift.TW, TWsag: s.lift.TWsag, hoverThr: s.lift.hoverThrottle,
    Vs: s.aero.Vs, Vcr: rg.Vcr, Vtr: s.aero.Vtr, LD: s.aero.LDcr, LDmax: s.aero.LDmax, WL: s.aero.WL_gdm2, S_m2: s.wing.S_m2, AR: s.wing.AR,
    accTr: s.pusher.accTr, accTrSag: s.pusher.accTrSag, crRatio: s.pusher.crRatio, pushProp: s.pusher.prop,
    PcrW: rg.PcrW, PhovW: rg.hoverW, km: rg.km, cruiseMin: rg.cruiseMin, flightMin: rg.flightMin, budgetWh: rg.budgetWh,
    printedG: s.printed.g, carbonG: s.printed.carbon_g, nParts: s.printed.nParts, maxPiece: s.printed.maxPiece,
    sparO: st.sparOuter.tube, sparOm: r2(st.sparOuter.allow / Math.max(1, st.sparOuter.MPa)),
    sparC: st.sparCentre.tube, sparCm: r2(st.sparCentre.allow / Math.max(1, st.sparCentre.MPa)),
    boomT: st.boom.tube, boomM: r2(150 / Math.max(1, st.boom.MPa)), vibM: st.boomVib.margin,
    rho: s.shape.rho, bc: s.shape.bc, dArm: s.shape.dArm,
    pass: s.pass,
  };
}

function worker(scen, kcal, file) {
  const C = load({ kcal });
  const rows = [];
  for (const b of GRID.b) for (const c of GRID.chord) for (const m of GRID.mAh)
    rows.push(compact(C.designSummary({ b, chord: c, batMah: m, batC: packOf(m).C }), scen, b, c, m));
  fs.writeFileSync(file, JSON.stringify(rows));
}

const BASE_KEYS = ['closure', 'stall', 'transition', 'cruiseThrust', 'spar', 'boom', 'battC', 'print', 'shape', 'energy'];
function judge(r, crit) {
  if (r.error) return ['error'];
  const f = BASE_KEYS.filter(k => !r.pass[k]);
  if (r.chord > CHORD_MAX_CENTRE) f.push('chord240');
  if (!(r.TW >= crit.TW - 1e-9)) f.push('TW');
  if (!(r.TWsag >= crit.TWsag - 1e-9)) f.push('TWsag');
  return f;
}
function marginScore(r, crit) {
  return Math.min(r.TW / crit.TW, r.TWsag / crit.TWsag, 15 / r.Vs, r.accTr / 1.0, r.crRatio / 1.2, r.sparOm, r.sparCm, r.boomM, r.vibM, r.Crating / r.C);
}
// 왕복 반경 (맞바람 w 로 나가고 뒷바람으로 돌아옴): t·(V²−w²)/(2V)
const radius = (min, V, w) => r1(min / 60 * 3.6 * (V * V - w * w) / (2 * V));

function main() {
  const t0 = Date.now();
  const C0 = load({ kcal: 1.11 });
  const P0 = C0.designSummary({ b: 2000, chord: 240, batMah: 12000, batC: 15 }).printed.g;
  const KC = { light: +(1.11 * 1500 / P0).toFixed(4), gate: +(1.11 * 1800 / P0).toFixed(4), calc: 1.11, pla: 1.72 };
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'range_final_'));
  const jobs = Object.keys(KC).map(sc => new Promise((res, rej) => {
    const f = path.join(tmp, sc + '.json');
    const ch = cp.fork(__filename, ['--worker', sc, String(KC[sc]), f], { stdio: 'inherit' });
    ch.on('exit', code => code === 0 ? res(JSON.parse(fs.readFileSync(f, 'utf8'))) : rej(new Error(sc + ' exit ' + code)));
  }));
  Promise.all(jobs).then(parts => finish([].concat(...parts), KC, P0, t0, tmp)).catch(e => { console.error(e); process.exit(1); });
}

function finish(rows, KC, P0, t0, tmp) {
  fs.rmSync(tmp, { recursive: true, force: true });
  for (const r of rows) { r.fails_by = {}; for (const k in CRIT) r.fails_by[k] = judge(r, CRIT[k]); }
  const ok = (r, k) => r.fails_by[k].length === 0;
  const scens = Object.keys(KC), crits = Object.keys(CRIT);
  const summary = {}, cand = {};
  for (const sc of scens) for (const k of crits) {
    const rs = rows.filter(r => r.scen === sc), f = rs.filter(r => ok(r, k));
    const best = f.slice().sort((a, b) => b.km - a.km)[0] || null;
    const failCount = {}; for (const r of rs) for (const x of r.fails_by[k]) failCount[x] = (failCount[x] || 0) + 1;
    const onlyStallTr = rs.filter(r => !ok(r, k) && r.fails_by[k].every(x => x === 'stall' || x === 'transition')).length;
    summary[sc + '.' + k] = { feasible: f.length, n: rs.length, bRange: f.length ? [Math.min(...f.map(r => r.b)), Math.max(...f.map(r => r.b))] : null, best, failCount, onlyStallTr };
    if (!f.length) { cand[sc + '.' + k] = null; continue; }
    const maxKm = best.km;
    const A = best;
    const B = f.filter(r => r.km >= 0.85 * maxKm).sort((a, b) => marginScore(b, CRIT[k]) - marginScore(a, CRIT[k]) || b.km - a.km)[0];
    const Cc = f.filter(r => r.km >= 0.6 * maxKm).sort((a, b) => a.b - b.b || a.AUW - b.AUW || b.km - a.km)[0];
    cand[sc + '.' + k] = { A, B, C: Cc, scores: { A: r2(marginScore(A, CRIT[k])), B: r2(marginScore(B, CRIT[k])), C: r2(marginScore(Cc, CRIT[k])) } };
  }

  /* 민감도: 후보 점마다 같은 b·시위·팩으로 다시 닫음 */
  const SENS = { v13: { vlo: 1.3 }, vfree: { vlo: 0.01 }, fit: { fit: true }, drag13: { drag: 1.3 }, cl110: { cl: 1.10 } };
  const calcCache = {};
  const getC = (sc, key) => { const id = sc + '|' + key; if (!calcCache[id]) calcCache[id] = load(Object.assign({ kcal: KC[sc] }, SENS[key] || {})); return calcCache[id]; };
  const sensDone = {};
  for (const id in cand) {
    const c = cand[id]; if (!c) continue;
    for (const slot of ['A', 'B', 'C']) {
      const r = c[slot], key = r.scen + '|' + r.b + '|' + r.chord + '|' + r.mAh;
      if (!sensDone[key]) {
        const o = {};
        for (const sk in SENS) {
          const inp = { b: r.b, chord: r.chord, batMah: r.mAh, batC: packOf(r.mAh).C };
          if (SENS[sk].cl) inp.CLmax = SENS[sk].cl;
          const s = getC(r.scen, sk).designSummary(inp);
          o[sk] = s.error ? { error: s.error } : { km: s.range.km, Vcr: s.range.Vcr, PcrW: s.range.PcrW, cruiseMin: s.range.cruiseMin, flightMin: s.range.flightMin,
            AUW: s.closure.mVtol, Vs: s.aero.Vs, accTr: s.pusher.accTr, TWsag: s.lift.TWsag, LDmax: s.aero.LDmax, fails: s.fails };
        }
        o.wind = { r0: radius(r.cruiseMin, r.Vcr, 0), r5: radius(r.cruiseMin, r.Vcr, 5), r8: radius(r.cruiseMin, r.Vcr, 8), oneWay5: r1(r.cruiseMin / 60 * 3.6 * (r.Vcr - 5)), oneWay8: r1(r.cruiseMin / 60 * 3.6 * (r.Vcr - 8)) };
        o.TWterm19 = r2(r.TWsag * 0.88);
        sensDone[key] = o;
      }
      r.sens = sensDone[key];
    }
  }

  const meta = {
    generated: new Date().toISOString(), runtime_s: (Date.now() - t0) / 1000,
    source: { calculator: 'design/airframe_design.html', mtime: fs.statSync(HTML).mtime.toISOString(), commit_hint: '2c70175' },
    grid: GRID, packs: PACKS, gearK: GEARK, kcal: KC, printedRefG_b2000_c240_calc: P0, crit: CRIT, scen: SCEN, chordMaxCentre: CHORD_MAX_CENTRE,
    note: '모든 수치는 추정. 판정 = 계산기 pass.* (HARD 그대로, 방전율은 팩 정격) + 시위 ≤ 240 + T/W 기준 세트. 순항 속도 = 1.4·Vs 탐색 하한(실속 여유). 배터리 = 시판 팩 무게, 닫힘 여유 10 % 는 배터리 포함 전체에 적용(그대로).',
  };
  fs.writeFileSync(path.join(OUT, 'range_final.json'), JSON.stringify({ meta, summary, candidates: cand, rows }));
  const cols = ['scen', 'b', 'chord', 'mAhIn', 'AUW', 'mVest', 'batG', 'Wh', 'C', 'Crating', 'liftProp', 'TW', 'TWsag', 'hoverThr', 'Vs', 'Vcr', 'LD', 'LDmax', 'accTr', 'accTrSag', 'crRatio',
    'PcrW', 'PhovW', 'km', 'cruiseMin', 'flightMin', 'printedG', 'carbonG', 'nParts', 'maxPiece', 'sparOm', 'sparCm', 'boomM', 'vibM', 'rho'];
  const csv = [cols.concat(crits.map(k => 'ok_' + k), crits.map(k => 'fails_' + k), ['error']).join(',')].concat(rows.map(r =>
    cols.map(c => r[c] == null ? '' : String(r[c]).replace(/,/g, ';')).concat(crits.map(k => ok(r, k) ? 1 : 0), crits.map(k => r.fails_by[k].join(' ')), [r.error || '']).join(',')));
  fs.writeFileSync(path.join(OUT, 'range_final.csv'), '﻿' + csv.join('\n') + '\n');
  console.error('done ' + rows.length + ' rows, ' + meta.runtime_s + ' s, KCAL', JSON.stringify(KC));
  for (const key in summary) { const s = summary[key], b = s.best; console.error(key, 'feasible', s.feasible, b ? `best b${b.b} c${b.chord} ${b.mAh} ${b.AUW}kg ${b.km}km TW ${b.TW}/${b.TWsag} Vs ${b.Vs} acc ${b.accTr} ${b.flightMin}min` : '-'); }
}

if (process.argv[2] === '--worker') worker(process.argv[3], +process.argv[4], process.argv[5]);
else if (require.main === module) main();
module.exports = { load, GRID, CRIT, PACKS };
