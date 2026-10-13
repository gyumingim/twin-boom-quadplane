#!/usr/bin/env node
/* =====================================================================
   design/sizing/sweep.js — 날개폭 × 시위 × 푸셔 전원 스윕 (무게 닫힘, 여유 10 %)
   CHANGE_REQUESTS "사용자 정정 4": 무게·날개폭은 고정값이 아님 → 조건을 만족하는 조합 탐색.

   계산 원천: design/airframe_design.html 의 computeDesign / designSummary (읽기만 함, 수정하지 않음).
   실행:  node design/sizing/sweep.js          (저장소 루트 또는 아무 곳에서)
   출력:  design/sizing/sweep.csv, sweep.json, sweep.md

   격자: b = 1600..3000 (100 mm) × 시위 {235, 240, 245, 250} × 푸셔 전원 {boost(6S→12S 승압기), pack12s(별도 12S 팩)}
   고정: 리프트 MN501-S 360KV ×4 6S, 푸셔 MFE M5020 KV200 12S, 프롭 12×12E(상한 넘으면 계산기가 줄임), 3D 후류 규칙,
         순항 20 분 + 호버 120 s + 잔량 20 %, 탑재물 없음, 전부 PLA, 날개 조각 외 240 mm.
   판정 기준(계산기 검사표와 같은 한계, 느슨하게 하지 않음):
     closure  : 입력 무게 ≥ 1.10 × 무게예산 추정 (닫힘)
     TW       : 리프트 T/W ≥ 2.0 (22.2 V)
     TWsag    : 리프트 T/W ≥ 2.0 (21 V = 3.5 V/셀)
     stall    : 실속속도(VTOL 무게) ≤ 12 m/s
     print    : 조각 최대 높이 ≤ 240, 시위 ≤ 250, 검사표 "3D 프린트" 묶음에 빨강 없음
     spar     : 외측·중앙 스파 응력 ≤ 허용 350 MPa (6 g 극한)
     boom     : 붐 응력 ≤ 150 MPa, 진동 여유 ≥ 1 (1P/fn ≥ 1.4 또는 fn/1P ≥ 1.25)
     pushTr   : 푸셔 천이 추력(1.3 Vs) ≥ m·2 m/s² + 항력
     pushCr   : 푸셔 순항 추력 / 항력 ≥ 1.2 (계산기 빨강선; 2 미만은 주의)
     pushProp : 푸셔 프롭 크기 검사 빨강 아님 (상한 때문에 1″ 넘게 줄면 빨강)
     endur    : 순항 시간(호버 120 s 뒤, 잔량 20 %) ≥ 20 분 (배터리를 그렇게 크기 정하므로 항상 통과 — 확인용)
   모든 수치는 계산기 가정(L/D 8, 순항 1.7 Vs, 150 Wh/kg, 추력표 ±15 %)에 기댄 추정이다.
   ===================================================================== */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');

const ROOT = path.resolve(__dirname, '..', '..');
const HTML = path.join(ROOT, 'design', 'airframe_design.html');
const OUT = __dirname;

/* ---- 계산기 불러오기 (vm 문맥을 붙잡아 두어 민감도 때 computeParts 옵션을 덮어쓸 수 있게) ---- */
const html = fs.readFileSync(HTML, 'utf8');
const src = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const mod = { exports: {} };
const ctx = vm.createContext({ module: mod, console, Math, JSON });
vm.runInContext(src, ctx);
const CD = mod.exports;
const origComputeParts = ctx.computeParts;
/** computeParts 의 opt (LD, cruiseMin, hoverS, packWhkg …) 를 잠시 바꿔서 fn 실행 */
function withOpt(opt, fn) {
  if (!opt) return fn();
  ctx.computeParts = (D, o) => origComputeParts(D, Object.assign({}, o || {}, opt));
  try { return fn(); } finally { ctx.computeParts = origComputeParts; }
}

const htmlStat = fs.statSync(HTML);
const SPANS = []; for (let b = 1600; b <= 3000; b += 100) SPANS.push(b);
const CHORDS = [235, 240, 245, 250];
const SUPPLIES = ['boost', 'pack12s'];
const LIM = { TW: 2.0, Vs: 12, pieceMax: 240, chordMax: 250, vib: 1.0, boomMPa: 150, cruiseRatio: 1.2, cruiseRatioGood: 2.0, cruiseMin: 20 };

const r1 = v => Math.round(v * 10) / 10, r2 = v => Math.round(v * 100) / 100, r3 = v => Math.round(v * 1000) / 1000;

/* ---- 한 점 평가 ---- */
function evalPoint(inp, opt) {
  return withOpt(opt, () => {
    const s = CD.designSummary(inp);
    if (s.error) return { inputs: inp, error: s.error };
    // 닫힘 무게에서 computeDesign 을 다시 불러 요약에 없는 값(검사표, 순항 시간용 전력)을 얻는다
    const D = CD.computeDesign(Object.assign({}, inp, { mVtol: s.closure.mVtol, mPlane: s.closure.mPlane }));
    const p = D.parts, o = p.o;
    const etaB = p.supply === 'boost' ? p.etaBoost || 0.94 : 1;
    // 순항 시간 (분): 호버 hoverS 뒤 남은 에너지(80 % 사용)로 순항
    let cruiseEndur, cruiseOnly;
    if (p.supply === 'pack12s') {
      const E12 = p.mAh12 / 1000 * 12 * 3.7;
      cruiseEndur = (0.8 * E12 - 2 * p.PpE * 10 / 3600) / p.Pcr * 60;
      cruiseOnly = 0.8 * E12 / p.Pcr * 60;
    } else {
      cruiseEndur = (0.8 * p.Ebat - p.Ehov) / (p.Pcr / etaB) * 60;
      cruiseOnly = 0.8 * p.Ebat / (p.Pcr / etaB) * 60;
    }
    const chk = D.checks;
    const red = grp => chk.filter(c => c.grp === grp && c.st === 'r').map(c => c.name);
    const propChk = chk.find(c => /푸셔 프롭 크기/.test(c.name));
    const printRed = red('3D 프린트');
    const T = s.struct, P = s.pusher;
    const crRatio = P.Tcr / P.Dcr, trRatio = P.Ttr / P.TtrReq;
    const pass = {
      closure: !!s.closure.converged,
      TW: s.lift.TW >= LIM.TW,
      TWsag: s.lift.TWsag >= LIM.TW,
      stall: s.aero.Vs <= LIM.Vs,
      print: s.printed.maxPiece <= Math.min(LIM.pieceMax, s.printed.pieceLimit) && s.inputs.chord <= LIM.chordMax && printRed.length === 0,
      spar: !T.sparOuter.over && !T.sparCentre.over && T.sparOuter.MPa <= T.sparOuter.allow && T.sparCentre.MPa <= T.sparCentre.allow,
      boom: !T.boom.over && T.boom.MPa <= LIM.boomMPa && T.boomVib.margin >= LIM.vib,
      pushTr: trRatio >= 1,
      pushCr: crRatio >= LIM.cruiseRatio,
      pushProp: !(propChk && propChk.st === 'r'),
      endur: cruiseEndur >= LIM.cruiseMin - 0.05,
    };
    const fails = Object.keys(pass).filter(k => !pass[k]);
    // 부족량 (0 = 통과, 1 = 기준의 100 % 부족) — 순위용
    const short = {
      TW: Math.max(0, LIM.TW - s.lift.TW) / LIM.TW,
      TWsag: Math.max(0, LIM.TW - s.lift.TWsag) / LIM.TW,
      stall: Math.max(0, s.aero.Vs - LIM.Vs) / LIM.Vs,
      pushTr: Math.max(0, 1 - trRatio),
      pushCr: Math.max(0, LIM.cruiseRatio - crRatio) / LIM.cruiseRatio,
      spar: Math.max(0, Math.max(T.sparOuter.MPa / T.sparOuter.allow, T.sparCentre.MPa / T.sparCentre.allow) - 1),
      boom: Math.max(0, T.boom.MPa / LIM.boomMPa - 1, 1 - T.boomVib.margin),
      print: pass.print ? 0 : 0.5,
    };
    const worst = Math.max(...Object.values(short)), sum = Object.values(short).reduce((a, b) => a + b, 0);
    const mTot = s.closure.mVtol;
    return {
      b: s.inputs.b, chord: s.inputs.chord, supply: s.inputs.pushSupply,
      AUW_kg: mTot, mPlane_kg: s.closure.mPlane, mEst_kg: s.closure.mVest,
      S_m2: s.wing.S_m2, AR: s.wing.AR,
      liftProp_in: s.lift.prop, TW: s.lift.TW, TWsag: s.lift.TWsag, hoverThrottle: s.lift.hoverThrottle,
      liftThrust_kgf: r1(s.lift.TW * mTot), massForTW2sag_kg: r2(s.lift.TWsag * mTot / 2),
      Vs: s.aero.Vs, Vcr: s.aero.Vcr, Vtr: s.aero.Vtr, WL_gdm2: s.aero.WL_gdm2,
      S_forVs12_m2: r3(2 * mTot * 9.81 / (1.225 * 144 * (D.wing.CLe || 1.25))),
      bat6s_mAh: s.battery.mAh, bat6s_pack_mAh: s.battery.mAhPack, bat6s_g: s.battery.g, bat6s_Wh: s.battery.Wh, batC: s.battery.C,
      bat12s_mAh: s.battery.pack12s ? s.battery.pack12s.mAh : 0, bat12s_g: s.battery.pack12s ? s.battery.pack12s.g : 0,
      boost: s.pusher.boost ? s.pusher.boost.module + ' ' + s.pusher.boost.g + ' g' : '',
      printed_g: s.printed.g, carbon_g: s.printed.carbon_g, nParts: s.printed.nParts, maxPiece_mm: s.printed.maxPiece, pieceLimit_mm: s.printed.pieceLimit,
      sparOuter: T.sparOuter.tube, sparOuter_MPa: T.sparOuter.MPa, sparCentre: T.sparCentre.tube, sparCentre_MPa: T.sparCentre.MPa, sparAllow_MPa: T.sparOuter.allow,
      sparMargin: r2(T.sparOuter.allow / Math.max(T.sparOuter.MPa, T.sparCentre.MPa)),
      boomTube: T.boom.tube, boom_MPa: T.boom.MPa, boomVibMargin: T.boomVib.margin, boomFn_Hz: T.boomVib.fn, boom1P_Hz: T.boomVib.f1P,
      pushProp: P.prop, pushLimit_in: P.limitIn, pushCut: P.cut,
      pushTstatic_N: P.Tstatic, pushTtr_N: P.Ttr, pushTtrReq_N: P.TtrReq, pushTrRatio: r2(trRatio),
      pushTtrMin_N: r1(p.TtrMin), pushTrRatio1: r2(P.Ttr / p.TtrMin),
      pushTcr_N: P.Tcr, drag_N: P.Dcr, pushCrRatio: r2(crRatio), pushPcr_W: P.Pcr, pushCgMoment_kgmm: P.cgMoment_kgmm,
      hoverOnly_min: s.battery.hoverMin, cruiseEndur_min: r1(cruiseEndur), cruiseOnly_min: r1(cruiseOnly),
      noseExt_mm: s.noseExt, SM: s.aero.SM,
      pass, fails, nFail: fails.length, feasible: fails.length === 0,
      short: Object.fromEntries(Object.entries(short).map(([k, v]) => [k, r3(v)])), worstShort: r3(worst), sumShort: r3(sum),
      redChecks: s.red,
    };
  });
}

/* ---- 1. 본 스윕 ---- */
const t0 = Date.now();
const rows = [];
for (const sup of SUPPLIES) for (const b of SPANS) for (const c of CHORDS) {
  rows.push(evalPoint({ b, chord: c, pushSupply: sup, pushMotor: 'm5020', pushRule: '3d' }));
}
const errs = rows.filter(r => r.error);
const ok = rows.filter(r => !r.error);
const feasible = ok.filter(r => r.feasible);

/* ---- 2. 후보 3개 ----
   실현 가능한 점이 있으면 그 안에서: 가장 가벼운 / 여유 가장 큰(최악 부족량 → 0, 대신 최소 여유 비) / 가장 작은 b.
   없으면 "근접 후보": 구조·출력·닫힘은 통과한 점 중에서 같은 규칙(여유 = 최악 부족량이 가장 작은 점). */
function minMarginRatio(r) {   // 기준 대비 여유 비 (1 = 딱 맞음), 가장 작은 것
  return Math.min(r.TWsag / LIM.TW, LIM.Vs / r.Vs, r.pushTrRatio, r.pushCrRatio / LIM.cruiseRatio, r.sparMargin, r.boomVibMargin, LIM.boomMPa / r.boom_MPa);
}
ok.forEach(r => { r.minMargin = r3(minMarginRatio(r)); });
const pool = feasible.length ? feasible : ok.filter(r => r.pass.closure && r.pass.print && r.pass.spar && r.pass.boom);
const by = (f) => [...pool].sort(f);
const picked = [];
const pickFirst = (arr, tag, why) => { const r = arr.find(x => !picked.some(p => p.r === x)); if (r) picked.push({ tag, why, r }); };
// 근접 후보는 탈락 기준 수가 가장 적은 점들(푸셔 프롭이 줄어드는 점 제외)에서 고른다
const minFail = Math.min(...pool.map(r => r.nFail));
const useful = feasible.length ? pool : pool.filter(r => r.nFail === minFail);
const byMargin = (a, b) => b.minMargin - a.minMargin || a.AUW_kg - b.AUW_kg;
pickFirst([...useful].sort(byMargin), '여유 최대', feasible.length ? '실현 가능한 점 중 최소 여유 비가 가장 큼' : '탈락 기준이 가장 적은 점 중 기준 대비 가장 모자란 항목의 비율이 가장 큼');
pickFirst([...useful].sort((a, b) => a.AUW_kg - b.AUW_kg || a.b - b.b || byMargin(a, b)), '가장 가볍고 작음(운반)', feasible.length ? '실현 가능한 점 중 닫힘 무게 최소' : '탈락 기준이 가장 적은 점 중 닫힘 무게 최소 (날개폭도 최소)');
const other = picked[0].r.supply === 'boost' ? 'pack12s' : 'boost';
pickFirst([...useful].filter(r => r.supply === other).sort(byMargin), other === 'boost' ? '승압기 최선' : '12S 팩 최선', '다른 푸셔 전원 방식에서 여유 최대 (전원 결정 비교용)');

/* ---- 3. 민감도 (기준점 = 여유 최대 후보, 한 번에 하나만 바꿈) ----
   입력으로 바꿀 수 있는 것: liftProp, CLmax, Vcr, pushMotor, pushRule, chord, b
   computeParts 옵션(계산기 내부 가정, 검사표 한계 아님): LD, cruiseMin, packWhkg, hoverS  — 모두 "만약" 계산(추정) */
const ref = picked[0].r;
const refIn = { b: ref.b, chord: ref.chord, pushSupply: ref.supply, pushMotor: 'm5020', pushRule: '3d' };
const SENS = [
  ['기준점', {}, null],
  ['시위 235 → 250', { chord: 250 }, null],
  ['날개폭 −400 mm', { b: ref.b - 400 }, null],
  ['날개폭 +400 mm', { b: ref.b + 400 }, null],
  ['푸셔 전원 반대로', { pushSupply: ref.supply === 'boost' ? 'pack12s' : 'boost' }, null],
  ['리프트 프롭 16″ 고정', { liftProp: 16 }, null],
  ['리프트 프롭 17″ 고정', { liftProp: 17 }, null],
  ['CLmax 1.25 → 1.40 (플랩 등, 추정)', { CLmax: 1.40 }, null],
  ['순항속도 1.7Vs → 22 m/s 고정', { Vcr: 22 }, null],
  ['푸셔 AT3520 KV550 6S (대안)', { pushMotor: 'at3520', pushSupply: 'shared' }, null],
  ['L/D 8 → 10 (추정)', {}, { LD: 10 }],
  ['L/D 8 → 12 (추정)', {}, { LD: 12 }],
  ['순항 20 → 15 분', {}, { cruiseMin: 15 }],
  ['순항 20 → 10 분', {}, { cruiseMin: 10 }],
  ['배터리 150 → 200 Wh/kg (리튬이온급, 추정)', {}, { packWhkg: 200 }],
  ['호버 120 → 60 s', {}, { hoverS: 60 }],
  ['L/D 10 + 15 분 + 200 Wh/kg', {}, { LD: 10, cruiseMin: 15, packWhkg: 200 }],
];
const sens = SENS.map(([name, d, opt]) => {
  const r = evalPoint(Object.assign({}, refIn, d), opt);
  if (r.error) return { name, error: r.error };
  r.minMargin = r3(minMarginRatio(r));
  return { name, change: d, opt, AUW_kg: r.AUW_kg, liftProp_in: r.liftProp_in, TW: r.TW, TWsag: r.TWsag, Vs: r.Vs, WL_gdm2: r.WL_gdm2,
    pushTrRatio: r.pushTrRatio, pushCrRatio: r.pushCrRatio, sparMargin: r.sparMargin, boomVibMargin: r.boomVibMargin, printed_g: r.printed_g,
    bat_g: r.bat6s_g + r.bat12s_g, minMargin: r.minMargin, fails: r.fails };
});

/* ---- 4. 어떤 조합이면 되나: 큰 변화 묶음으로 실현 가능 여부 탐색 (추정) ---- */
const RESCUE = [
  ['L/D 12 + 200 Wh/kg + CLmax 1.4 (순항 20 분 유지)', { CLmax: 1.4 }, { LD: 12, packWhkg: 200 }],
  ['위 + 시위 250', { CLmax: 1.4, chord: 250 }, { LD: 12, packWhkg: 200 }],
  ['위 + 시위 250 + 푸셔 AT3520 6S', { CLmax: 1.4, chord: 250, pushMotor: 'at3520', pushSupply: 'shared' }, { LD: 12, packWhkg: 200 }],
];
const rescue = [];
for (const [name, d, opt] of RESCUE) for (const sup of (d.pushSupply ? [d.pushSupply] : SUPPLIES)) for (const b of [1800, 2000, 2200, 2400]) {
  const r = evalPoint(Object.assign({ b, chord: ref.chord, pushMotor: 'm5020', pushRule: '3d' }, d, { pushSupply: sup }), opt);
  if (!r.error) rescue.push({ name, b, chord: r.chord, supply: sup, AUW_kg: r.AUW_kg, TW: r.TW, TWsag: r.TWsag, Vs: r.Vs, pushTrRatio: r.pushTrRatio, fails: r.fails });
}

/* ---- 5. 파일 쓰기 ---- */
const meta = {
  generated: new Date().toISOString(), script: 'design/sizing/sweep.js',
  source: { file: 'design/airframe_design.html', mtime: htmlStat.mtime.toISOString(), bytes: htmlStat.size },
  grid: { b: SPANS, chord: CHORDS, supply: SUPPLIES }, fixed: { liftMotor: 'mn501s (6S)', pushMotor: 'm5020 KV200 12S', pushRule: '3d', massMargin: 1.10 },
  limits: LIM, runtime_s: (Date.now() - t0) / 1000, nPoints: rows.length, nErrors: errs.length, nFeasible: feasible.length,
  note: '모든 수치는 계산기 가정(L/D 8, 순항 1.7 Vs, 150 Wh/kg, 푸셔 추력표 ±15 %)에 기댄 추정. M5020 무게 277 g [확인 필요].',
};
fs.writeFileSync(path.join(OUT, 'sweep.json'), JSON.stringify({ meta, rows, candidates: picked.map(p => ({ tag: p.tag, why: p.why, row: p.r })), sensitivity: { ref: refIn, cases: sens }, rescue }, null, 1));

const CSV_COLS = ['b', 'chord', 'supply', 'AUW_kg', 'mPlane_kg', 'mEst_kg', 'S_m2', 'AR', 'liftProp_in', 'TW', 'TWsag', 'hoverThrottle', 'liftThrust_kgf', 'massForTW2sag_kg',
  'Vs', 'Vcr', 'Vtr', 'WL_gdm2', 'S_forVs12_m2', 'bat6s_mAh', 'bat6s_pack_mAh', 'bat6s_g', 'bat12s_mAh', 'bat12s_g', 'boost', 'printed_g', 'carbon_g', 'nParts', 'maxPiece_mm', 'pieceLimit_mm',
  'sparOuter', 'sparOuter_MPa', 'sparCentre', 'sparCentre_MPa', 'sparMargin', 'boomTube', 'boom_MPa', 'boomVibMargin', 'pushProp', 'pushLimit_in', 'pushTstatic_N', 'pushTtr_N', 'pushTtrReq_N', 'pushTrRatio', 'pushTtrMin_N', 'pushTrRatio1',
  'pushTcr_N', 'drag_N', 'pushCrRatio', 'pushPcr_W', 'hoverOnly_min', 'cruiseEndur_min', 'cruiseOnly_min', 'noseExt_mm', 'minMargin', 'worstShort',
  'pass_closure', 'pass_TW', 'pass_TWsag', 'pass_stall', 'pass_print', 'pass_spar', 'pass_boom', 'pass_pushTr', 'pass_pushCr', 'pass_pushProp', 'pass_endur', 'nFail', 'feasible', 'fails'];
const esc = v => { const s = String(v == null ? '' : v); return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
const csv = [CSV_COLS.join(',')].concat(ok.map(r => CSV_COLS.map(k => {
  if (k.startsWith('pass_')) return r.pass[k.slice(5)] ? 1 : 0;
  if (k === 'fails') return esc(r.fails.join(' '));
  return esc(r[k]);
}).join(','))).join('\n') + '\n';
fs.writeFileSync(path.join(OUT, 'sweep.csv'), '﻿' + csv);

/* ---- sweep.md (한국어) ---- */
const SUPK = { boost: '승압기', pack12s: '12S 팩', shared: '6S 공용' };
const CRIT = { closure: '무게 닫힘', TW: 'T/W 22.2 V', TWsag: 'T/W 21 V', stall: '실속 ≤ 12', print: '출력 240', spar: '스파', boom: '붐', pushTr: '푸셔 천이', pushCr: '푸셔 순항', pushProp: '푸셔 프롭', endur: '순항 20 분' };
const f = (v, d = 2) => (v == null || Number.isNaN(v)) ? '—' : (typeof v === 'number' ? v.toFixed(d) : String(v));
const L = [];
L.push('# 날개폭 × 시위 × 푸셔 전원 스윕 — 무게 닫힘(여유 10 %)', '');
L.push(`만든 시각 ${meta.generated} · 스크립트 \`design/sizing/sweep.js\` · 입력 \`design/airframe_design.html\` (수정 시각 ${meta.source.mtime}, 커밋 a5cdb1f 의 계산기)`, '');
L.push('고정: 리프트 T-MOTOR MN501-S 360KV ×4 (6S), 푸셔 MFE M5020 KV200 (12S) 12×12E (상한 넘으면 계산기가 줄임), 3D 후류 규칙, 순항 20 분 + 호버 120 s + 잔량 20 %, 탑재물 없음, 일반 PLA, 날개 조각만 시위 ≤ 250·대각, 그 밖의 출력물 240×240×240.');
L.push('격자: b 1600~3000 (100 mm) × 시위 235/240/245/250 × 푸셔 전원 {승압기 6S→12S, 별도 12S 팩} = ' + rows.length + '점, 오류 ' + errs.length + '점.', '');
L.push('**모든 숫자는 추정이다.** 계산기 가정: 순항 L/D 8, 순항속도 1.7·Vs, 배터리 150 Wh/kg, 푸셔 추력표 ±15 % (m5020_pusher.md), M5020 277 g [확인 필요], 승압기 무게 판매자 표기(electrobes 1200 W 242 g, Pasotim 1800 W 약 434 g). 판정 한계는 계산기 검사표와 같다(느슨하게 하지 않음).', '');
L.push('## 1. 결론', '');
if (feasible.length) {
  L.push(`실현 가능한 점: **${feasible.length}개** / ${ok.length}.`, '');
} else {
  L.push(`**실현 가능한 점이 없다 (0 / ${ok.length}).** 모든 점이 적어도 실속(≤ 12 m/s), 리프트 T/W ≥ 2.0(배터리 끝 21 V), 푸셔 천이 추력 가운데 하나 이상을 못 맞춘다.`);
  const cnt = {}; ok.forEach(r => r.fails.forEach(k => cnt[k] = (cnt[k] || 0) + 1));
  L.push('', '기준별 탈락 점 수: ' + Object.keys(CRIT).map(k => `${CRIT[k]} ${cnt[k] || 0}`).join(' · '), '');
  const bestTW = ok.reduce((a, r) => r.TWsag > a.TWsag ? r : a, ok[0]);
  const bestVs = ok.reduce((a, r) => r.Vs < a.Vs ? r : a, ok[0]);
  const bestTr = ok.reduce((a, r) => r.pushTrRatio > a.pushTrRatio ? r : a, ok[0]);
  L.push(`- 리프트 T/W 최고: ${f(bestTW.TW)} / ${f(bestTW.TWsag)} (22.2 / 21 V) — b ${bestTW.b}, 시위 ${bestTW.chord}, ${SUPK[bestTW.supply]}, ${f(bestTW.AUW_kg)} kg. 리프트 프롭은 붐·동체 간격(기하)과 MN501-S 권장 18″ 상한에 묶여, 날개폭을 키워도 최대 추력이 약 ${f(bestTW.liftThrust_kgf, 1)} kgf 에서 멈춘다. 21 V 에서 T/W 2.0 이 되려면 닫힘 무게가 ${f(bestTW.massForTW2sag_kg)} kg 이하여야 한다.`);
  L.push(`- 실속 최저: ${f(bestVs.Vs)} m/s — b ${bestVs.b}, 시위 ${bestVs.chord}, ${SUPK[bestVs.supply]} (날개 하중 ${bestVs.WL_gdm2} g/dm²). 12 m/s 가 되려면 그 무게에서 날개 넓이 ${f(bestVs.S_forVs12_m2, 3)} m² 필요(지금 ${f(bestVs.S_m2)} m²). 시위 ≤ 250 이라 넓이를 늘리려면 b 를 키워야 하고, 그러면 구조·배터리 무게가 더 빨리 늘어 날개 하중이 거의 줄지 않는다.`);
  L.push(`- 푸셔 천이 추력 비 최고: ${f(bestTr.pushTrRatio)} (요구 = m·2 m/s² + 항력) — b ${bestTr.b}, 시위 ${bestTr.chord}, ${SUPK[bestTr.supply]}. M5020 + 12″ 정추력이 약 20 N 에서 막혀 무게가 늘수록 비가 떨어진다.`);
  const g19 = ok.find(r => r.b === 1900 && r.chord === 235 && r.supply === 'boost');
  if (g19) L.push(`- b 1900 은 리프트 18″ 가 처음 들어가는 폭이라 T/W 가 가장 높지만(${f(g19.TW)} / ${f(g19.TWsag)}), 뒤 리프트 디스크가 푸셔 쪽으로 커져 3D 상한이 ${f(g19.pushLimit_in, 1)}″ 로 떨어지고 푸셔 프롭이 ${g19.pushProp} 로 줄어 순항 추력(×${f(g19.pushCrRatio)})·천이(×${f(g19.pushTrRatio)})가 무너진다. b 2000 부터 붐 간격이 넓어져 12″ 가 다시 들어간다.`);
  L.push('- 스파 응력·붐 응력·붐 진동·출력 240 규칙·무게 닫힘·순항 20 분은 거의 모든 점에서 통과(계산기가 튜브 굵기·배터리를 맞춰 고르므로).', '');
}
L.push('### 실현 가능 영역 (기준별 통과 지도, 시위 235 / 250, 각 칸 = 탈락 기준 수)', '');
for (const sup of SUPPLIES) {
  L.push(`**${SUPK[sup]}**`, '', '| b \\ 시위 | ' + CHORDS.join(' | ') + ' | 닫힘 kg (235) | T/W 21 V (235) | Vs (235) | 천이 비 (235) |', '|---|' + CHORDS.map(() => '---').join('|') + '|---|---|---|---|');
  for (const b of SPANS) {
    const cells = CHORDS.map(c => { const r = ok.find(x => x.b === b && x.chord === c && x.supply === sup); return r ? (r.feasible ? '**OK**' : r.nFail + ' (' + r.fails.map(k => CRIT[k]).join(', ') + ')') : 'err'; });
    const r0 = ok.find(x => x.b === b && x.chord === 235 && x.supply === sup) || {};
    L.push(`| ${b} | ${cells.join(' | ')} | ${f(r0.AUW_kg)} | ${f(r0.TWsag)} | ${f(r0.Vs)} | ${f(r0.pushTrRatio)} |`);
  }
  L.push('');
}
L.push('## 2. 후보 3개' + (feasible.length ? '' : ' (실현 가능한 점이 없어 "근접 후보" — 구조·출력·닫힘은 통과, 성능 기준은 못 맞춤)'), '');
const C = picked.map(p => p.r);
const rowsC = [
  ['고른 이유', ...picked.map(p => p.why)],
  ['날개폭 b / 시위', ...C.map(r => `${r.b} / ${r.chord} mm`)],
  ['푸셔 전원', ...C.map(r => SUPK[r.supply] + (r.boost ? ' (' + r.boost + ')' : ''))],
  ['닫힘 AUW (VTOL) / 비행기 무게', ...C.map(r => `${f(r.AUW_kg)} / ${f(r.mPlane_kg)} kg (예산 추정 ${f(r.mEst_kg)} × 1.10)`)],
  ['날개 넓이 / AR', ...C.map(r => `${f(r.S_m2)} m² / ${f(r.AR)}`)],
  ['리프트 프롭', ...C.map(r => r.liftProp_in + '″')],
  ['리프트 T/W 22.2 V / 21 V', ...C.map(r => `${f(r.TW)} / ${f(r.TWsag)} (최대 ${f(r.liftThrust_kgf, 1)} kgf)`)],
  ['호버 스로틀', ...C.map(r => f(r.hoverThrottle))],
  ['실속 / 순항 / 천이 속도', ...C.map(r => `${f(r.Vs)} / ${f(r.Vcr, 1)} / ${f(r.Vtr, 1)} m/s`)],
  ['날개 하중', ...C.map(r => r.WL_gdm2 + ' g/dm²')],
  ['배터리', ...C.map(r => `6S ${r.bat6s_mAh} mAh (시판 ${r.bat6s_pack_mAh}) ${r.bat6s_g} g` + (r.bat12s_mAh ? ` + 12S ${r.bat12s_mAh} mAh ${r.bat12s_g} g` : ''))],
  ['호버만 / 순항(호버 120 s 뒤) / 순항만', ...C.map(r => `${f(r.hoverOnly_min, 1)} / ${f(r.cruiseEndur_min, 1)} / ${f(r.cruiseOnly_min, 1)} 분`)],
  ['출력물 / 카본 / 조각 수', ...C.map(r => `${r.printed_g} g / ${r.carbon_g} g / ${r.nParts}개`)],
  ['조각 최대 높이 (한계)', ...C.map(r => `${r.maxPiece_mm} mm (≤ ${r.pieceLimit_mm})`)],
  ['스파 외측 / 중앙 (허용 350 MPa)', ...C.map(r => `${r.sparOuter} ${r.sparOuter_MPa} / ${r.sparCentre} ${r.sparCentre_MPa} MPa (여유 ×${f(r.sparMargin)})`)],
  ['붐 / 진동 여유', ...C.map(r => `${r.boomTube} ${r.boom_MPa} MPa / ×${f(r.boomVibMargin)} (fn ${r.boomFn_Hz} Hz, 1P ${r.boom1P_Hz} Hz)`)],
  ['푸셔 프롭 / 상한', ...C.map(r => `${r.pushProp} / ${f(r.pushLimit_in, 1)}″`)],
  ['푸셔 천이 추력 (요구)', ...C.map(r => `${f(r.pushTtr_N, 1)} N (${f(r.pushTtrReq_N, 1)} N) → ×${f(r.pushTrRatio)}`)],
  ['(참고) 천이 요구를 1 m/s² 로 낮추면', ...C.map(r => `요구 ${f(r.pushTtrMin_N, 1)} N → ×${f(r.pushTrRatio1)}`)],
  ['푸셔 순항 추력 / 항력', ...C.map(r => `${f(r.pushTcr_N, 1)} / ${f(r.drag_N, 1)} N → ×${f(r.pushCrRatio)} (순항 ${r.pushPcr_W} W)`)],
  ['코 연장', ...C.map(r => r.noseExt_mm + ' mm')],
  ['탈락 기준', ...C.map(r => r.fails.length ? r.fails.map(k => CRIT[k]).join(', ') : '없음')],
  ['최소 여유 비 (1 = 기준)', ...C.map(r => f(r.minMargin))],
];
L.push('| 항목 | ' + picked.map(p => p.tag).join(' | ') + ' |', '|---|' + picked.map(() => '---').join('|') + '|');
rowsC.forEach(rr => L.push('| ' + rr.join(' | ') + ' |'));
L.push('');
L.push('## 3. 민감도 — 무엇이 실현 불가로 미는가', '');
L.push(`기준점 = "${picked[0].tag}" 후보 (b ${ref.b}, 시위 ${ref.chord}, ${SUPK[ref.supply]}). 한 번에 하나만 바꾸고 무게를 다시 닫는다. L/D·순항 시간·Wh/kg·호버 시간은 계산기 내부 가정(computeParts 옵션)을 이 스크립트 안에서만 바꾼 "만약" 계산이다(계산기 파일은 그대로).`, '');
L.push('| 바꾼 것 | 닫힘 kg | 리프트 프롭 | T/W 22.2 / 21 V | Vs m/s | 날개 하중 | 천이 비 | 순항 비 | 배터리 g | 출력물 g | 탈락 |', '|---|---|---|---|---|---|---|---|---|---|---|');
sens.forEach(s => L.push(s.error ? `| ${s.name} | 오류 ${s.error} |||||||||| ` : `| ${s.name} | ${f(s.AUW_kg)} | ${s.liftProp_in}″ | ${f(s.TW)} / ${f(s.TWsag)} | ${f(s.Vs)} | ${s.WL_gdm2} | ${f(s.pushTrRatio)} | ${f(s.pushCrRatio)} | ${s.bat_g} | ${s.printed_g} | ${s.fails.map(k => CRIT[k]).join(', ') || '없음'} |`));
L.push('');
L.push('### 큰 변화를 묶으면 되는가 (추정)', '');
L.push('| 묶음 | b | 전원 | 닫힘 kg | T/W 22.2 / 21 V | Vs | 천이 비 | 탈락 |', '|---|---|---|---|---|---|---|---|');
rescue.forEach(r => L.push(`| ${r.name} | ${r.b} / ${r.chord} | ${SUPK[r.supply]} | ${f(r.AUW_kg)} | ${f(r.TW)} / ${f(r.TWsag)} | ${f(r.Vs)} | ${f(r.pushTrRatio)} | ${r.fails.map(k => CRIT[k]).join(', ') || '없음'} |`));
L.push('');
L.push('### 읽는 법', '');
L.push('- **리프트 T/W**: 리프트 프롭이 기하(붐 간격·동체 여유)와 MN501-S 18″ 상한에 묶여 최대 추력이 거의 고정이다. 그래서 T/W 는 오직 닫힘 무게로 정해지고, 무게를 줄이는 변화(L/D↑, 순항 시간↓, Wh/kg↑, 출력물 경량화)만 T/W 를 올린다. b 1800 이하에서는 프롭 지름이 16″ 이하로 줄어 T/W 가 급히 떨어진다.');
L.push('- **실속**: 시위 ≤ 250 이면 날개 넓이는 b 에 비례하지만 닫힘 무게는 b 에 대해 그보다 빠르게(대략 b^1.5~2) 늘어 날개 하중이 거의 줄지 않는다. 12 m/s 는 CLmax 를 올리거나(플랩) 무게를 크게 줄여야 닿는다.');
L.push('- **푸셔 천이**: M5020 + 12″ 의 1.3 Vs 추력이 약 13~17 N 이고 요구는 m·2 m/s² + m·g/8 이라 무게에 비례한다. 1 m/s² 가속(계산기 "주의" 선)으로 낮추거나 14″ 프롭(상한 확인 필요)이 아니면 못 맞춘다.');
const vsMin = Math.min(...rescue.map(r => r.Vs), ...sens.filter(x => !x.error).map(x => x.Vs));
L.push(`- **가장 어려운 기준은 실속 ≤ 12 m/s** 이다. 이 문서의 모든 민감도·묶음 경우에서도 최저 ${f(vsMin)} m/s 로 12 에 닿지 않는다. 시위 상한 250 mm 와 리프트·푸셔·배터리 무게를 함께 두면 날개 하중이 이 표의 가장 낙관적인 묶음에서도 약 125 g/dm² 아래로 내려가지 않는다(기본 가정에서는 약 155~177)(12 m/s 는 CLmax 1.25 에서 약 110 g/dm²). 실속 기준을 바꾸거나(사용자 결정), 시위 > 250(날개 조각 규칙 변경)·플랩이 필요하다.`);
L.push('- **푸셔 모터**: 같은 묶음에서 M5020(12S) 대신 AT3520 KV550(6S 공용, 대안으로만 기록)을 쓰면 천이 비가 약 0.8 → 1.2 로 올라 천이 기준을 통과한다(추력표 추정 ±15 %).');
L.push('- **승압기 vs 12S 팩**: 같은 b·시위에서 12S 팩이 대체로 가볍다(승압기 무게 + 6 % 손실 + 꼬리 쪽 무게로 코 연장이 길어짐). 대신 배터리 2계통·BATT2 페일세이프가 필요하다. 사용자 결정 [확인 필요].', '');
L.push('## 4. 파일', '', '- `design/sizing/sweep.csv` — 격자 전체(한 줄 = 한 점, pass_* 는 1/0)', '- `design/sizing/sweep.json` — 같은 내용 + 후보·민감도·묶음 결과, 입력 파일 수정 시각', '- 다시 돌리기: `node design/sizing/sweep.js` (약 ' + Math.ceil(meta.runtime_s) + ' s)', '');
L.push('출처: 승압기 1200 W 242 g https://electrobes.com/product/1200w-20a-dc-converter-boost-step-up-power-supply-module-in-8-60v-out-12-83v-with-heat-sink-12v-to-24v-48v/ · 1800 W 약 434 g https://www.amazon.com/Pasotim-Converter-Supply-Adjustable-Charger/dp/B0BJ264JL3 · 12S ESC 53 g https://www.makeflyeasy.com/index.php/mfe-12s-40a%E7%94%B5%E8%B0%83/ · 푸셔 추력표 design/research/rev3_prep/m5020_pusher.md · 계산식 design/research/audit/fixes_calculator.md "3차 수정".');
fs.writeFileSync(path.join(OUT, 'sweep.md'), L.join('\n') + '\n');

console.log(`points ${rows.length}, errors ${errs.length}, feasible ${feasible.length}, ${meta.runtime_s}s`);
picked.forEach(p => console.log(p.tag, p.r.b, p.r.chord, p.r.supply, p.r.AUW_kg, 'TW', p.r.TW, p.r.TWsag, 'Vs', p.r.Vs, 'tr', p.r.pushTrRatio, 'fails', p.r.fails.join(',')));
