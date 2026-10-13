#!/usr/bin/env node
/* =====================================================================
   design/sizing/sweep_corrected.js — 점검 반영 스윕 (sweep.js 의 보정판)
   check_numbers.md · check_feasibility.md 가 찾은 "모델 불일치"를 계산기 사본(메모리)에만 넣고 다시 닫는다.
   계산기 파일 design/airframe_design.html 은 읽기만 한다(공용 파일 = 통합 담당 소유). 아래 보정은
   통합 담당에게 보낼 제안과 같고, 계산기에 들어가면 이 스크립트의 보정은 지운다.

   보정 (모두 추정):
     C1 순항 속도 1.7·Vs → 1.4·Vs                       (check_numbers 2장)
     C2 항력 D = q·f + W²/(q·π·e·b²), e 0.80,
        f = 0.011·S + 0.0195·(b/1800) m²              (pusher_layout.md 5.1 CD0 0.057 부품 합산, check_numbers 2장)
        순항·천이 항력 모두 이 식 (계산기는 L/D 8 고정)
     C3 붐 간격 비 ρ: b < 2000 → 0.356, b ≥ 2000 → 1/3 (SHAPE.md R-B1·R-L1, 3장 표) → b 1800 리프트 17″
     C4 호버 효율 0.65 → 0.5875 (×0.80 = 0.47, MN501-S 공식 표 역산, check_numbers 1-2)
     C6 리프트 프롭 = SHAPE R-L1 상한 (어림식 R ≤ 0.18·b − 100 mm, 최대 18″)
     C5 조각 분할 길이 240 → 235 (이음 여유 5 mm, SHAPE R-W5, 사용자 "다른 부품은 240") — 한계 강화
   출력물 무게 시나리오 (KCAL, 계산기 CAD 보정계수):
     calc  1.11  계산기 그대로
     light 0.85  rev3 경량 목표(출력물 약 1.4~1.6 kg, CHANGE_REQUESTS rev3 5번)
     heavy 1.72  CAD 를 전부 PLA 로 바꾼 추세 ×1.55 (mass_closure.md 1-1, 위험)
   판정 한계는 sweep.js 와 같다(느슨하게 하지 않음). "사용자 결정안" 판정(실속 ≤ 15, 천이 1 m/s²)은
   사용자가 고를 수 있게 따로 보여 주는 것이고 요구사항을 바꾸지 않는다.
   실행: node design/sizing/sweep_corrected.js   출력: sweep_corrected.json, sweep_corrected.csv
   ===================================================================== */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const ROOT = path.resolve(__dirname, '..', '..');
const HTML = path.join(ROOT, 'design', 'airframe_design.html');
const OUT = __dirname;
const html = fs.readFileSync(HTML, 'utf8');
const SRC0 = html.match(/<script>([\s\S]*?)<\/script>/)[1];

const PATCHES = [
  ['C1', 'Math.round(17*Vs_v)/10', 'Math.round(14*Vs_v)/10'],
  ['C2', 'Dcr=mV*G/o.LD, Dtr=mV*G/o.LD', 'Dcr=__drag(mV,Vcr,W.S/1e6,b), Dtr=__drag(mV,Vtr,W.S/1e6,b)'],
  ['C4', 'Thov**1.5/sq(A1)/(0.65*o.etaM)', 'Thov**1.5/sq(A1)/(0.5875*o.etaM)'],
  ['C5', 'const segMax=Math.min(PR.Z-6,PART_MAX)', 'const segMax=Math.min(PR.Z-6,PART_MAX-5)'],
  ['KCAL', 'const KCAL=1.11;', 'var KCAL=__KCAL;'],
];
function drag(m, V, S, bmm) {           // N. 추정 항력 모델 (C2)
  const q = 0.5 * 1.225 * V * V, b = bmm / 1000, W = m * 9.81;
  const f = 0.011 * S + 0.0195 * (bmm / 1800);
  return q * f + W * W / (q * Math.PI * 0.80 * b * b);
}
function makeCalc(kcal) {
  let src = SRC0;
  for (const [id, a, b] of PATCHES) {
    if (src.split(a).length !== 2) throw new Error('patch ' + id + ' target not unique/missing — 계산기가 바뀌었음, 스크립트 확인');
    src = src.replace(a, b);
  }
  const mod = { exports: {} };
  const ctx = vm.createContext({ module: mod, console, Math, JSON, __drag: drag, __KCAL: kcal });
  vm.runInContext(src, ctx);
  return mod.exports;
}
const MASS = { calc: 1.11, light: 0.85, heavy: 1.72 };
const MASSK = { calc: '계산기 출력물', light: '경량 목표(rev3)', heavy: '전부 PLA 추세 ×1.55' };
const CALC = Object.fromEntries(Object.entries(MASS).map(([k, v]) => [k, makeCalc(v)]));

const SPANS = []; for (let b = 1600; b <= 3000; b += 100) SPANS.push(b);
const CHORDS = [235, 240, 245, 250];
const SUPPLIES = ['pack12s', 'boost'];
const LIM = { TW: 2.0, Vs: 12, pieceMax: 240, chordMax: 250, vib: 1.0, boomMPa: 150, cruiseRatio: 1.2, cruiseMin: 20 };
const ALT = { Vs: 15 };                 // 사용자 결정안 (판정 따로, 요구사항 아님)
const boomRatio = b => (b < 2000 ? 0.356 : 1 / 3);   // C3
// C6 리프트 프롭 상한 = SHAPE R-L1 어림식 R ≤ 0.18·b − 100 (푸셔 후류 여유 포함, b 1600 14″ / 1800 17″ / ≥ 1900 18″)
const liftPropMax = b => Math.min(18, Math.floor(2 * (0.18 * b - 100) / 25.4));
const r1 = v => Math.round(v * 10) / 10, r2 = v => Math.round(v * 100) / 100, r3 = v => Math.round(v * 1000) / 1000;

function evalPoint(CD, inp) {
  const s = CD.designSummary(inp);
  if (s.error) return { b: inp.b, chord: inp.chord, supply: inp.pushSupply, error: s.error };
  const D = CD.computeDesign(Object.assign({}, inp, { mVtol: s.closure.mVtol, mPlane: s.closure.mPlane }));
  const p = D.parts;
  const etaB = p.supply === 'boost' ? p.etaBoost || 0.94 : 1;
  let cruiseEndur;
  if (p.supply === 'pack12s') { const E12 = p.mAh12 / 1000 * 12 * 3.7; cruiseEndur = (0.8 * E12 - 2 * p.PpE * 10 / 3600) / p.Pcr * 60; }
  else cruiseEndur = (0.8 * p.Ebat - p.Ehov) / (p.Pcr / etaB) * 60;
  const chk = D.checks;
  const printRed = chk.filter(c => c.grp === '3D 프린트' && c.st === 'r').map(c => c.name);
  const propChk = chk.find(c => /푸셔 프롭 크기/.test(c.name));
  const T = s.struct, P = s.pusher;
  const crRatio = P.Tcr / P.Dcr, trRatio = P.Ttr / P.TtrReq, trRatio1 = p.TpTr / p.TtrMin;
  const _printRed = printRed;
  const pass = {
    closure: !!s.closure.converged,
    TW: s.lift.TW >= LIM.TW,
    TWsag: s.lift.TWsag >= LIM.TW,
    stall: s.aero.Vs <= LIM.Vs,
    print: s.printed.maxPiece <= Math.min(LIM.pieceMax, s.printed.pieceLimit) && inp.chord <= LIM.chordMax && printRed.length === 0,
    spar: !T.sparOuter.over && !T.sparCentre.over && T.sparOuter.MPa <= T.sparOuter.allow && T.sparCentre.MPa <= T.sparCentre.allow,
    boom: !T.boom.over && T.boom.MPa <= LIM.boomMPa && T.boomVib.margin >= LIM.vib,
    pushTr: trRatio >= 1,
    pushCr: crRatio >= LIM.cruiseRatio,
    pushProp: !(propChk && propChk.st === 'r'),
    endur: cruiseEndur >= LIM.cruiseMin - 0.05,
  };
  const fails = Object.keys(pass).filter(k => !pass[k]);
  const passAlt = Object.assign({}, pass, { stall: s.aero.Vs <= ALT.Vs, pushTr: trRatio1 >= 1 });
  const failsAlt = Object.keys(passAlt).filter(k => !passAlt[k]);
  const m = s.closure.mVtol;
  return {
    b: inp.b, chord: inp.chord, supply: inp.pushSupply, boomRatio: r3(inp.boomRatio),
    AUW_kg: m, mPlane_kg: s.closure.mPlane, S_m2: s.wing.S_m2, AR: s.wing.AR,
    liftProp_in: s.lift.prop, TW: s.lift.TW, TWsag: s.lift.TWsag, hoverThrottle: s.lift.hoverThrottle,
    liftThrust_kgf: r1(s.lift.TW * m), massForTW2sag_kg: r2(s.lift.TWsag * m / 2),
    Vs: s.aero.Vs, Vcr: s.aero.Vcr, Vtr: s.aero.Vtr, WL_gdm2: s.aero.WL_gdm2, LDcr: r1(m * 9.81 / p.Dcr),
    bat6s_mAh: s.battery.mAh, bat6s_pack_mAh: s.battery.mAhPack, bat6s_g: s.battery.g, batC: s.battery.C,
    bat12s_mAh: s.battery.pack12s ? s.battery.pack12s.mAh : 0, bat12s_g: s.battery.pack12s ? s.battery.pack12s.g : 0,
    boost: s.pusher.boost ? s.pusher.boost.module + ' ' + s.pusher.boost.g + ' g' : '',
    printed_g: s.printed.g, carbon_g: s.printed.carbon_g, nParts: s.printed.nParts, maxPiece_mm: s.printed.maxPiece,
    sparOuter: T.sparOuter.tube, sparOuter_MPa: T.sparOuter.MPa, sparCentre: T.sparCentre.tube, sparCentre_MPa: T.sparCentre.MPa,
    sparMargin: r2(T.sparOuter.allow / Math.max(T.sparOuter.MPa, T.sparCentre.MPa)),
    boomTube: T.boom.tube, boom_MPa: T.boom.MPa, boomVibMargin: T.boomVib.margin,
    pushProp: P.prop, pushLimit_in: P.limitIn,
    pushTtr_N: P.Ttr, pushTtrReq_N: P.TtrReq, pushTtrMin_N: r1(p.TtrMin), pushTrRatio: r2(trRatio), pushTrRatio1: r2(trRatio1),
    pushTcr_N: P.Tcr, drag_N: P.Dcr, pushCrRatio: r2(crRatio), pushPcr_W: P.Pcr,
    hoverOnly_min: s.battery.hoverMin, cruiseEndur_min: r1(cruiseEndur), noseExt_mm: s.noseExt,
    printRed: _printRed, pass, fails, nFail: fails.length, feasible: fails.length === 0,
    passAlt, failsAlt, feasibleAlt: failsAlt.length === 0,
    minMargin: r3(Math.min(s.lift.TWsag / LIM.TW, LIM.Vs / s.aero.Vs, trRatio, crRatio / LIM.cruiseRatio)),
  };
}

const t0 = Date.now();
const rows = [];
for (const mk of Object.keys(MASS)) for (const sup of SUPPLIES) for (const b of SPANS) for (const c of CHORDS) {
  const r = evalPoint(CALC[mk], { b, chord: c, pushSupply: sup, pushMotor: 'm5020', pushRule: '3d', boomRatio: boomRatio(b), liftProp: liftPropMax(b) });
  r.mass = mk; rows.push(r);
}
const ok = rows.filter(r => !r.error);
const summary = {};
for (const mk of Object.keys(MASS)) {
  const R = ok.filter(r => r.mass === mk);
  const cnt = {}; R.forEach(r => r.fails.forEach(k => cnt[k] = (cnt[k] || 0) + 1));
  summary[mk] = { n: R.length, feasible: R.filter(r => r.feasible).length, feasibleAlt: R.filter(r => r.feasibleAlt).length, failCount: cnt,
    bestTWsag: R.reduce((a, r) => (r.TWsag > a.TWsag ? r : a), R[0]), minVs: R.reduce((a, r) => (r.Vs < a.Vs ? r : a), R[0]) };
  summary[mk].bestTWsag = (({ b, chord, supply, AUW_kg, TW, TWsag }) => ({ b, chord, supply, AUW_kg, TW, TWsag }))(summary[mk].bestTWsag);
  summary[mk].minVs = (({ b, chord, supply, AUW_kg, Vs, WL_gdm2 }) => ({ b, chord, supply, AUW_kg, Vs, WL_gdm2 }))(summary[mk].minVs);
}
const pick = (mk, b, c, sup) => ok.find(r => r.mass === mk && r.b === b && r.chord === c && r.supply === sup);
// 후보: 권장(b 2000/c 240/12S 팩), 작은 기체(b 1800/c 240), 큰 기체(b 2200/c 240), 승압기 비교(b 2000/c 240)
const CAND = [
  ['A', '권장 — 균형', 2000, 240, 'pack12s', '리프트 18″와 푸셔 12″가 기본 붐 간격(ρ 1/3)으로 함께 들어가는 가장 작은 날개폭. 간격 여유가 B 보다 크다'],
  ['B', '가장 높은 T/W', 1900, 240, 'pack12s', '붐 간격을 ρ 0.356 까지 넓혀 18″ 를 넣은 폭. 가장 가볍고 T/W 가 가장 높지만 프롭 간격 여유가 작다(추정)'],
  ['C', '작고 가벼움(운반)', 1800, 240, 'pack12s', 'SHAPE R-L1 로 17″. 운반이 쉽지만 리프트 추력이 약 10 % 줄어 T/W 가 낮다'],
  ['D', '큰 날개', 2200, 240, 'pack12s', '날개 하중이 조금 낮고 AR 이 크다. 대신 무게가 늘어 T/W 가 떨어진다'],
  ['E', '승압기 비교', 2000, 240, 'boost', 'A 와 같은 크기에 6S 한 계통 + 6S→12S 승압기(40 A 급). 전원 결정 비교용'],
];
const candidates = CAND.map(([id, tag, b, c, sup, why]) => ({ id, tag, why, b, chord: c, supply: sup,
  byMass: Object.fromEntries(Object.keys(MASS).map(mk => [mk, pick(mk, b, c, sup)])) }));

const meta = {
  generated: new Date().toISOString(), script: 'design/sizing/sweep_corrected.js',
  source: { file: 'design/airframe_design.html', mtime: fs.statSync(HTML).mtime.toISOString() },
  corrections: PATCHES.map(p => p[0]).concat(['C3', 'C6']), massScenarios: MASS, limits: LIM, altLimits: { Vs: ALT.Vs, transitionAccel_ms2: 1 },
  nPoints: rows.length, nErrors: rows.length - ok.length, runtime_s: (Date.now() - t0) / 1000,
  note: '모든 수치는 추정. 계산기 사본에만 보정을 넣었다(계산기 파일은 그대로). M5020 277 g [확인 필요].',
};
fs.writeFileSync(path.join(OUT, 'sweep_corrected.json'), JSON.stringify({ meta, summary, candidates, rows }, null, 1));
const COLS = ['mass', 'b', 'chord', 'supply', 'boomRatio', 'AUW_kg', 'S_m2', 'AR', 'liftProp_in', 'TW', 'TWsag', 'hoverThrottle', 'Vs', 'Vcr', 'Vtr', 'WL_gdm2', 'LDcr',
  'bat6s_pack_mAh', 'bat6s_g', 'batC', 'bat12s_mAh', 'bat12s_g', 'boost', 'printed_g', 'carbon_g', 'nParts', 'maxPiece_mm', 'sparMargin', 'boomVibMargin',
  'pushProp', 'pushTrRatio', 'pushTrRatio1', 'pushCrRatio', 'pushPcr_W', 'cruiseEndur_min', 'nFail', 'feasible', 'feasibleAlt', 'fails', 'failsAlt'];
const esc = v => { const s = String(v == null ? '' : v); return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
fs.writeFileSync(path.join(OUT, 'sweep_corrected.csv'), '﻿' + [COLS.join(',')].concat(ok.map(r => COLS.map(k => esc(Array.isArray(r[k]) ? r[k].join(' ') : r[k])).join(','))).join('\n') + '\n');
console.log(`points ${rows.length}, errors ${rows.length - ok.length}, ${meta.runtime_s}s`);
for (const mk of Object.keys(MASS)) console.log(mk, 'feasible', summary[mk].feasible, 'alt', summary[mk].feasibleAlt, JSON.stringify(summary[mk].failCount), 'bestTW', JSON.stringify(summary[mk].bestTWsag), 'minVs', JSON.stringify(summary[mk].minVs));
for (const c of candidates) for (const mk of Object.keys(MASS)) { const r = c.byMass[mk]; console.log(c.id, mk, r.AUW_kg, r.liftProp_in, r.TW, r.TWsag, 'Vs', r.Vs, 'Vcr', r.Vcr, 'LD', r.LDcr, 'tr', r.pushTrRatio, r.pushTrRatio1, 'cr', r.pushCrRatio, 'pr', r.printed_g, 'piece', r.maxPiece_mm, 'C', r.batC, r.fails.join(','), '| alt', r.failsAlt.join(',')); }
