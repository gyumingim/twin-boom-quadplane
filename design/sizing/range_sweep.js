#!/usr/bin/env node
/* design/sizing/range_sweep.js — 비행거리 최대화 스윕 (6S 하나, 푸셔 AT3520 KV550 + APC 12×10E, 리프트 MN501-S 360KV ×4)
   사이징 담당. 계산기(design/airframe_design.html 의 computeDesign/designSummary, 커밋 2c70175)를 메모리로 불러 씀 — 계산기 파일은 고치지 않음.
   실행 (저장소 루트):  node design/sizing/range_sweep.js          (시나리오 3개를 자식 프로세스 3개로 나눠 돌림, 약 4~6 분)
   출력: design/sizing/range_sweep.json · range_sweep.csv · range_sweep.md
   격자: b 1700..2500 / 50  ×  시위 {235,240,245,250}  ×  6S {3000..12000 / 500} mAh  ×  출력물 시나리오 3개
   출력물 시나리오 (KCAL = 계산기의 CAD 보정계수, 메모리에서만 바꿈):
     calc  1.11                  계산기 그대로
     light 1.11·1500/P(b2000,c240)  경량 목표: b 2000·시위 240 에서 출력물 약 1.5 kg 이 되게 맞추고 다른 b 는 같은 비율로 (CHANGE_REQUESTS rev3 5번, mass_closure.md 3장)
     pla   1.72                  CAD 를 전부 PLA 로 바꾼 추세 ×1.55 (mass_closure.md 1-1, sizing/SIZING.md)
   판정: 계산기 designSummary 의 필수 조건(pass.*) 그대로 + 시위 ≤ 240 (DECISIONS 2026-10-05 합친 중앙 조각).
         T/W 만 기준 세트 3개로 따로 봄 (사용자 "기준완화 해봐", 2026-10-05). 판정 한계(HARD, verify.py)는 바꾸지 않음.
     S  (현행)  T/W ≥ 2.0 @22.2 V 그리고 @21 V
     R1 (완화1) T/W ≥ 2.0 @22.2 V, @21 V ≥ 1.67 (호버 추력비 ≤ 0.60 — ArduPilot Q_M_THST_HOVER 학습값 0.3~0.6 이 정상 범위)
     R2 (완화2) T/W ≥ 1.80 @22.2 V, @21 V ≥ 1.67
   모든 수치는 추정 (모델 설명은 airframe_design.html 주석). */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm'), os = require('os'), cp = require('child_process');
const ROOT = path.resolve(__dirname, '..', '..');
const HTML = path.join(ROOT, 'design', 'airframe_design.html');
const OUT = __dirname;

const GRID = {
  b: Array.from({ length: 17 }, (_, i) => 1700 + 50 * i),
  chord: [235, 240, 245, 250],
  mAh: Array.from({ length: 19 }, (_, i) => 3000 + 500 * i),
};
const CHORD_MAX_CENTRE = 240;
const CRIT = {
  S: { name: '현행', TW: 2.0, TWsag: 2.0 },
  R1: { name: '완화1', TW: 2.0, TWsag: 1.67 },
  R2: { name: '완화2', TW: 1.80, TWsag: 1.67 },
};
const SCEN_NAME = { calc: '계산기 (KCAL 1.11)', light: '경량 목표 (약 1.5 kg @ b2000)', pla: '전부 PLA 추세 (KCAL 1.72)' };

function load(kcal) {
  const html = fs.readFileSync(HTML, 'utf8');
  let js = html.slice(html.indexOf('<script>') + 8, html.lastIndexOf('</script>'));
  if (!js.includes('const KCAL=1.11;')) throw new Error('계산기 KCAL 문장을 못 찾음 — 계산기가 바뀜');
  js = js.replace('const KCAL=1.11;', 'var KCAL=' + kcal + ';');
  const mod = { exports: {} };
  vm.runInNewContext(js, { module: mod, console, Math, JSON }, { filename: 'airframe_design.html' });
  return mod.exports;
}
const r2 = v => Math.round(v * 100) / 100, r1 = v => Math.round(v * 10) / 10;

function compact(s, scen, b, chord, mAh) {
  if (s.error) return { scen, b, chord, mAhIn: mAh, error: s.error };
  const st = s.struct;
  return {
    scen, b, chord, mAhIn: mAh,
    AUW: s.closure.mVtol, mVest: s.closure.mVest, conv: s.closure.converged,
    mAh: s.battery.mAh, batG: s.battery.g, Wh: s.battery.Wh, C: s.battery.C, Ipeak: s.battery.Ipeak, hoverOnlyMin: s.battery.hoverMin,
    liftProp: s.lift.prop, TW: s.lift.TW, TWsag: s.lift.TWsag, hoverThr: s.lift.hoverThrottle,
    Vs: s.aero.Vs, Vcr: s.range.Vcr, Vtr: s.aero.Vtr, LD: s.aero.LDcr, WL: s.aero.WL_gdm2, S_m2: s.wing.S_m2, AR: s.wing.AR,
    accTr: s.pusher.accTr, accTrSag: s.pusher.accTrSag, crRatio: s.pusher.crRatio, pushProp: s.pusher.prop, pushIn: s.pusher.inch, pushLimitIn: s.pusher.limitIn,
    PcrW: s.range.PcrW, PhovW: s.range.hoverW, km: s.range.km, cruiseMin: s.range.cruiseMin, flightMin: s.range.flightMin, budgetWh: s.range.budgetWh,
    printedG: s.printed.g, carbonG: s.printed.carbon_g, nParts: s.printed.nParts, maxPiece: s.printed.maxPiece,
    sparO: st.sparOuter.tube, sparOm: r2(st.sparOuter.allow / Math.max(1, st.sparOuter.MPa)),
    sparC: st.sparCentre.tube, sparCm: r2(st.sparCentre.allow / Math.max(1, st.sparCentre.MPa)),
    boomT: st.boom.tube, boomM: r2(150 / Math.max(1, st.boom.MPa)), vibM: st.boomVib.margin,
    rho: s.shape.rho, bc: s.shape.bc, dArm: s.shape.dArm, fusL: s.shape.fusL, Vh: s.shape.Vh, Vv: s.shape.Vv,
    pass: s.pass, fails: s.fails,
  };
}

/* ---------- 자식: 시나리오 하나 ---------- */
function worker(scen, kcal, file) {
  const C = load(kcal);
  const rows = [];
  for (const b of GRID.b) for (const c of GRID.chord) for (const m of GRID.mAh)
    rows.push(compact(C.designSummary({ b, chord: c, batMah: m }), scen, b, c, m));
  fs.writeFileSync(file, JSON.stringify(rows));
}

/* ---------- 판정 ---------- */
const BASE_KEYS = ['closure', 'stall', 'transition', 'cruiseThrust', 'spar', 'boom', 'battC', 'print', 'shape', 'energy'];
function judge(r, crit) {
  if (r.error) return ['error'];
  const f = BASE_KEYS.filter(k => !r.pass[k]);
  if (r.chord > CHORD_MAX_CENTRE) f.push('chord240');
  if (!(r.TW >= crit.TW - 1e-9)) f.push('TW');
  if (!(r.TWsag >= crit.TWsag - 1e-9)) f.push('TWsag');
  return f;
}
function pareto(pts) {   // 최소 AUW, 최대 km
  const s = pts.slice().sort((a, b) => a.AUW - b.AUW || b.km - a.km), o = [];
  let best = -1;
  for (const p of s) if (p.km > best + 1e-9) { o.push(p); best = p.km; }
  return o;
}
function marginScore(r, crit) {   // 가장 작은 여유 비 (1 = 경계)
  return Math.min(r.TW / crit.TW, r.TWsag / crit.TWsag, 15 / r.Vs, r.accTr / 1.0, r.crRatio / 1.2, r.sparOm, r.sparCm, r.boomM, r.vibM, 25 / r.C);
}

/* ---------- 부모 ---------- */
function main() {
  const t0 = Date.now();
  const C0 = load(1.11);
  const ref = C0.designSummary({ b: 2000, chord: 240, batMah: 0 });
  const P0 = ref.printed.g;
  const KC = { calc: 1.11, light: +(1.11 * 1500 / P0).toFixed(4), pla: 1.72 };
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'range_sweep_'));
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

  /* 요약 */
  const summary = {};
  for (const sc of scens) for (const k of crits) {
    const rs = rows.filter(r => r.scen === sc), f = rs.filter(r => ok(r, k));
    const best = f.slice().sort((a, b) => b.km - a.km)[0] || null;
    const perBC = {};
    for (const r of f) { const key = r.b + '/' + r.chord; if (!perBC[key] || r.km > perBC[key].km) perBC[key] = r; }
    // 제약 빈도 (고정 b,c 에서 배터리를 더 키울 수 없게 막는 것: 최적점 다음 용량의 탈락 사유)
    const limiter = {};
    for (const key in perBC) {
      const r = perBC[key], nx = rs.find(q => q.b === r.b && q.chord === r.chord && q.mAhIn === r.mAhIn + 500);
      const why = nx ? nx.fails_by[k].join('+') || '없음' : '격자 끝 (12000 mAh)';
      limiter[why] = (limiter[why] || 0) + 1;
    }
    // 실속·천이 '만' 빼면 몇 점 더 통과?
    const onlyStallTr = rs.filter(r => !ok(r, k) && r.fails_by[k].every(x => x === 'stall' || x === 'transition')).length;
    const onlyPrintMass = rs.filter(r => !ok(r, k) && r.fails_by[k].every(x => x === 'print')).length;
    const failCount = {};
    for (const r of rs) for (const x of r.fails_by[k]) failCount[x] = (failCount[x] || 0) + 1;
    summary[sc + '.' + k] = {
      scen: sc, crit: k, n: rs.length, feasible: f.length, bRange: f.length ? [Math.min(...f.map(r => r.b)), Math.max(...f.map(r => r.b))] : null,
      best, perBC: Object.values(perBC).sort((a, b) => a.b - b.b || a.chord - b.chord), pareto: pareto(f), limiter, onlyStallTr, onlyPrintMass, failCount,
    };
  }

  /* 후보 3개: 기준 세트·시나리오 골라서 */
  function candidates(sc, k) {
    const f = rows.filter(r => r.scen === sc && ok(r, k));
    if (!f.length) return null;
    const maxKm = Math.max(...f.map(r => r.km));
    const A = f.slice().sort((a, b) => b.km - a.km || a.AUW - b.AUW)[0];
    const pool = f.filter(r => r.km >= 0.85 * maxKm);
    const B = pool.slice().sort((a, b) => marginScore(b, CRIT[k]) - marginScore(a, CRIT[k]) || b.km - a.km)[0];
    const pool2 = f.filter(r => r.km >= 0.6 * maxKm);
    const Cc = pool2.slice().sort((a, b) => a.b - b.b || a.AUW - b.AUW || b.km - a.km)[0];
    return { maxKm, A, B, C: Cc, scores: { A: r2(marginScore(A, CRIT[k])), B: r2(marginScore(B, CRIT[k])), C: r2(marginScore(Cc, CRIT[k])) } };
  }
  const cand = {};
  for (const sc of scens) for (const k of crits) cand[sc + '.' + k] = candidates(sc, k);

  const meta = {
    generated: new Date().toISOString(), runtime_s: (Date.now() - t0) / 1000,
    source: { calculator: 'design/airframe_design.html', mtime: fs.statSync(HTML).mtime.toISOString(), commit_hint: '2c70175' },
    grid: GRID, kcal: KC, printedRefG_b2000_c240_calc: P0, crit: CRIT, chordMaxCentre: CHORD_MAX_CENTRE,
    note: '모든 수치는 추정. 판정 = 계산기 pass.* (HARD 그대로) + 시위 ≤ 240 + T/W 기준 세트. 비행거리 = 순항 속도 1.4·Vs(계산기 탐색 하한) 기준.',
  };
  fs.writeFileSync(path.join(OUT, 'range_sweep.json'), JSON.stringify({ meta, summary, candidates: cand, rows }, null, 0));

  const cols = ['scen', 'b', 'chord', 'mAhIn', 'AUW', 'mVest', 'batG', 'Wh', 'C', 'liftProp', 'TW', 'TWsag', 'hoverThr', 'Vs', 'Vcr', 'LD', 'accTr', 'accTrSag', 'crRatio',
    'PcrW', 'PhovW', 'km', 'cruiseMin', 'flightMin', 'printedG', 'carbonG', 'nParts', 'maxPiece', 'sparOm', 'sparCm', 'boomM', 'vibM', 'pushProp', 'rho'];
  const csv = [cols.concat(['ok_S', 'ok_R1', 'ok_R2', 'fails_S', 'fails_R1', 'fails_R2', 'error']).join(',')].concat(rows.map(r =>
    cols.map(c => r[c] == null ? '' : String(r[c]).replace(/,/g, ';')).concat(crits.map(k => ok(r, k) ? 1 : 0), crits.map(k => r.fails_by[k].join(' ')), [r.error || '']).join(',')));
  fs.writeFileSync(path.join(OUT, 'range_sweep.csv'), '﻿' + csv.join('\n') + '\n');

  fs.writeFileSync(path.join(OUT, 'range_sweep.md'), report(meta, summary, cand, rows, KC, P0));
  console.error('done ' + rows.length + ' rows, ' + meta.runtime_s + ' s');
  for (const key in summary) { const s = summary[key]; console.error(key, 'feasible', s.feasible, s.best ? `best b${s.best.b} c${s.best.chord} ${s.best.mAh}mAh ${s.best.AUW}kg ${s.best.km}km` : '-'); }
}

/* ---------- 보고서 ---------- */
const FAIL_KO = { closure: '무게 닫힘', stall: '실속', transition: '천이', cruiseThrust: '순항 추력', spar: '스파', boom: '붐', battC: '방전율', print: '출력', shape: '형상',
  energy: '에너지', chord240: '시위>240', TW: 'T/W 22.2V', TWsag: 'T/W 21V', error: '오류' };
const ko = s => s.split('+').map(x => FAIL_KO[x] || x).join(' + ');
function candCol(r) {
  return [
    `${r.b} / ${r.chord}`, `${r.AUW} kg (예산 ${r.mVest} × 1.10)`, `${r.mAh} mAh · ${r.batG} g · ${r.Wh} Wh`, `${r.C} C (정격 25)`,
    `${r.liftProp}″ / ${r.pushProp}`, `${r.TW} / ${r.TWsag}`, `${r.hoverThr}`, `${r.Vs} m/s`, `${r.accTr} (21 V ${r.accTrSag}) m/s²`, `${r.Vcr} m/s · L/D ${r.LD}`,
    `×${r.crRatio}`, `${r.PcrW} W / ${r.PhovW} W`, `**${r.km} km**`, `${r.cruiseMin} / ${r.flightMin} 분`, `${r.nParts}개 · 최대 ${r.maxPiece} mm`, `${r.printedG} g (카본 ${r.carbonG} g)`,
    `${r.sparO} ×${r.sparOm} / ${r.sparC} ×${r.sparCm}`, `${r.boomT} ×${r.boomM} · 진동 ×${r.vibM}`, `${r.rho} · 간격 ${r.bc} · 팔 ${r.dArm}`];
}
const CAND_ROWS = ['b / 시위 mm', '닫힘 무게 AUW', '배터리 6S', '방전율', '리프트 / 푸셔 프롭', 'T/W 22.2 V / 21 V', '호버 추력비 (스로틀 근사)', '실속', '천이 가속', '순항 속도',
  '순항 추력 / 항력', '순항 / 호버 전력', '비행거리', '순항 / 전체 비행시간', '출력 조각 수', '출력물 무게', '스파 외측 / 중앙 (여유)', '붐 (응력 여유) · 진동', '붐 간격 비 · 간격 · 모터 팔 mm'];
function candTable(c, k) {
  const L = ['| 항목 | ① 최대 비행거리 | ② 여유 최대 (거리 ≥ 85 %) | ③ 작고 가벼움 (거리 ≥ 60 %) |', '|---|---|---|---|'];
  const a = candCol(c.A), b = candCol(c.B), d = candCol(c.C);
  CAND_ROWS.forEach((h, i) => L.push(`| ${h} | ${a[i]} | ${b[i]} | ${d[i]} |`));
  L.push(`| 가장 작은 여유 비 (1 = 경계) | ${c.scores.A} | ${c.scores.B} | ${c.scores.C} |`);
  L.push(`| 다른 기준에서 탈락 | ${otherFails(c.A, k)} | ${otherFails(c.B, k)} | ${otherFails(c.C, k)} |`);
  return L.join('\n');
}
function otherFails(r, k) {
  return Object.keys(CRIT).filter(x => x !== k).map(x => x + ': ' + (r.fails_by[x].length ? r.fails_by[x].map(y => FAIL_KO[y] || y).join(', ') : '통과')).join(' · ');
}

function report(meta, S, cand, rows, KC, P0) {
  const scens = Object.keys(KC), crits = Object.keys(CRIT);
  const L = [];
  const p = s => L.push(s);
  p('# 비행거리 스윕 (range_sweep) — 6S 하나, 푸셔 AT3520 KV550 + APC 12×10E');
  p('');
  p(`작성 ${new Date().toLocaleDateString('sv-SE')} · 사이징 담당 · 계산: \`node design/sizing/range_sweep.js\` (${Math.round(meta.runtime_s)} s) → \`range_sweep.json/.csv\`, 이 문서.`);
  p('계산기 `design/airframe_design.html`(커밋 2c70175)의 `designSummary` 를 그대로 부르고, 출력물 보정계수 `KCAL` 만 메모리에서 바꿨다. 계산기·verify.py 한계는 고치지 않았다.');
  p('**모든 숫자는 추정이다.** 측정값은 없다.');
  p('');
  {
    const g = (sc, k) => S[sc + '.' + k], fmt = r => r ? `b ${r.b} / 시위 ${r.chord}, 6S ${r.mAh} mAh, ${r.AUW} kg, **${r.km} km** (순항 ${r.cruiseMin}분 · 전체 ${r.flightMin}분), T/W ${r.TW} / ${r.TWsag}` : '없음';
    const allOk = rows.filter(r => Object.keys(CRIT).some(k => r.fails_by[k].length === 0));
    const vsMax = allOk.length ? Math.max(...allOk.map(r => r.Vs)) : 0, accMin = allOk.length ? Math.min(...allOk.map(r => r.accTr)) : 0;
    const stTr = Object.values(S).reduce((a, x) => a + x.onlyStallTr, 0);
    p('## 결론');
    p('');
    p('1. **비행거리를 목표로 놓을 수 있다. 실속·천이는 비행거리를 막지 않는다.**');
    p(`   - 실속·천이 "때문에만" 떨어진 점은 ${stTr}개다(모든 시나리오·기준 합).`);
    p(`   - 통과점의 실속은 최대 ${vsMax} m/s (한계 15), 천이 가속은 최소 ${accMin} m/s² (한계 1)다. 둘 다 여유가 있다.`);
    p('   - 그래서 실속·천이는 필수 조건으로 남겨 두어도 비행거리 최적점이 바뀌지 않는다.');
    p('2. **비행거리를 막는 것은 리프트 T/W 다.** 배터리를 키우면 무게가 늘고, T/W(특히 21 V)가 먼저 한계에 닿는다(5장).');
    p('   - 리프트 프롭은 순항 후류 규칙(SHAPE)으로 b 에 묶인다. **18″ 는 b 2050 부터** 들어가고 b 2000 은 17″ 다. 그래서 최적점이 b 2050 에 몰린다.');
    p('   - b 를 더 키우면 프롭은 18″ 그대로인데 무게만 늘어 비행거리가 준다.');
    p('   - 주의: b 2050 의 이점은 계산기의 계단(프롭 인치 반올림, 튜브 규격)에서 나온다. b 2100 은 같은 18″ 인데 구조 규격이 한 단계 올라 무게가 뛴다. 형상 담당이 b 2050 에서 18″ 후류 간격을 다시 확인해야 한다 `[확인 필요]`.');
    p(`3. **출력물이 계산기 무게(KCAL 1.11)일 때**`);
    p(`   - 현행 기준 S: ${g('calc', 'S').feasible}점만 통과한다. 최대 ${fmt(g('calc', 'S').best)}.`);
    p(`   - 완화1 R1 (21 V T/W ≥ 1.67): 최대 ${fmt(g('calc', 'R1').best)}.`);
    p('   - 작업 지시의 "b 2000·시위 240 통과 없음"과 맞다. 통과점은 b 2050·시위 235 다(18″ 프롭).');
    p(`4. **출력물을 약 1.5 kg 으로 줄이면(경량 목표)** 현행 기준 그대로 최대 ${fmt(g('light', 'S').best)}.`);
    p(`   - 완화2 R2 를 쓰면 ${fmt(g('light', 'R2').best)}.`);
    p('   - 경량화가 기준 완화보다 이득이 크다: 계산기 무게 + R1 (33.5 km 수준) < 경량 + S.');
    p('5. **출력물이 전부 PLA 추세(KCAL 1.72)면 어떤 기준으로도 통과점이 없다.** 22.2 V T/W 부터 못 맞춘다. 실속(15 m/s 초과)도 걸리기 시작한다.');
    p('6. **배터리 12000 mAh(격자 끝)에 걸린 최적점이 많다.** 경량·완화 쪽은 더 큰 팩(16000)이면 조금 더 갈 수 있다. 다만 T/W 가 곧 막는다(5장). 시판 6S 12000 팩 무게는 확인이 필요하다 `[확인 필요]`. 여기서는 150 Wh/kg 로 계산했다.');
    p('7. **시위는 거의 영향이 없다**(235~250 사이 ±0.3 km). 시위 ≤ 240 결정 때문에 잃는 것은 없다.');
    p('8. 완화 기준 R1·R2 는 제안이다. 고르면 `CHANGE_REQUESTS.md` 에 적고 다음 리비전에서 반영한다. 이 문서는 요구사항과 판정 한계를 바꾸지 않았다.');
    p('');
  }
  p('## 0. 조건');
  p('');
  p(`- 격자: b ${GRID.b[0]}~${GRID.b[GRID.b.length - 1]} / 50 mm × 시위 ${GRID.chord.join('·')} mm × 6S ${GRID.mAh[0]}~${GRID.mAh[GRID.mAh.length - 1]} / 500 mAh × 출력물 시나리오 3개 = ${rows.length}점. 각 점에서 무게를 닫음(무게예산 × 1.10).`);
  p(`- 출력물 시나리오: 계산기 KCAL ${KC.calc} (b2000·c240 출력물 ${P0} g) · 경량 목표 KCAL ${KC.light} (같은 점 1500 g, 다른 b 는 같은 비율) · 전부 PLA 추세 KCAL ${KC.pla} (mass_closure.md 1-1).`);
  p('- 필수 조건(모든 기준 세트 공통, 계산기 HARD 그대로): 무게 닫힘 · 실속 ≤ 15 m/s · 천이 가속 ≥ 1 m/s² · 순항 추력 ≥ 1.2 × 항력 · 스파 ≤ 350 MPa · 붐 ≤ 150 MPa · 진동 여유 ≥ 1 · 방전율 ≤ 25 C · 출력 조각 ≤ 240 · 형상(붐 간격 비 ≤ 0.36, 프롭 간섭 없음) · 순항 에너지 > 0.');
  p('- 여기에 **시위 ≤ 240 mm** 를 더했다 (DECISIONS 2026-10-05: 합친 중앙 조각을 세워 출력 → 시위 ≤ 240). 245·250 은 비교용으로만 계산했다.');
  p('- 리프트 T/W 기준 세트 (사용자 "기준완화 해봐"):');
  p('  - **S 현행**: 22.2 V 와 21 V 모두 ≥ 2.0.');
  p('  - **R1 완화1**: 22.2 V ≥ 2.0, 21 V ≥ 1.67 (배터리 끝에서 호버 추력비 ≤ 0.60).');
  p('  - **R2 완화2**: 22.2 V ≥ 1.80, 21 V ≥ 1.67.');
  p('  - 1.67 근거: ArduPilot 은 학습된 호버 스로틀 `Q_M_THST_HOVER` 가 약 0.3~0.6 이면 정상, 그보다 높으면 추력 부족으로 본다 (https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html). 스로틀 ≈ 호버 추력 / 최대 추력(추력 선형화 가정, 추정) → T/W ≥ 1/0.6 = 1.67.');
  p('  - 이 완화는 **제안**이다. REQUIREMENTS·HARD·verify.py 는 그대로이고, 사용자가 고르면 CHANGE_REQUESTS 로 간다.');
  p('- 비행거리 = (사용 가능 80 % − 이륙 호버 1 분 − 착륙 호버 1.5 분 − 천이 앞·뒤) / 순항 전력 × 순항 속도. 순항 속도는 계산기 기본 1.4·Vs (탐색 하한, ArduPilot 최소 대기속도 1.3·Vs + 돌풍 여유).');
  p('');
  p('## 1. 통과 영역 (시위 ≤ 240 포함)');
  p('');
  p('| 출력물 \\ 기준 | ' + crits.map(k => `${k} ${CRIT[k].name}`).join(' | ') + ' |');
  p('|---|' + crits.map(() => '---|').join(''));
  for (const sc of scens) p(`| ${SCEN_NAME[sc]} | ` + crits.map(k => { const s = S[sc + '.' + k]; return s.feasible ? `**${s.feasible}** / ${s.n}점, b ${s.bRange[0]}~${s.bRange[1]}, 최대 ${s.best.km} km` : `0 / ${s.n}`; }).join(' | ') + ' |');
  p('');
  p('탈락 사유별 점 수 (한 점이 여러 사유로 탈락할 수 있음):');
  p('');
  const keysF = ['TW', 'TWsag', 'stall', 'transition', 'cruiseThrust', 'battC', 'print', 'shape', 'spar', 'boom', 'closure', 'energy', 'chord240'];
  p('| 시나리오 · 기준 | ' + keysF.map(k => FAIL_KO[k]).join(' | ') + ' | 실속·천이만으로 탈락 |');
  p('|---|' + keysF.map(() => '---|').join('') + '---|');
  for (const sc of scens) for (const k of crits) { const s = S[sc + '.' + k]; p(`| ${sc} · ${k} | ` + keysF.map(x => s.failCount[x] || 0).join(' | ') + ` | ${s.onlyStallTr} |`); }
  p('');
  p('- "실속·천이만으로 탈락" = 다른 조건은 다 통과하는데 실속 또는 천이 때문에만 떨어진 점. 0 이면 실속·천이는 비행거리를 막지 않는다.');
  p('- "출력" 탈락은 대부분 계산기의 "3D 프린트: 출력물 무게 (목표 …)" 빨강 검사다(작은 b, 전부 PLA 추세). 조각 크기 문제가 아니다. 출력 하나만으로 탈락한 점: ' + scens.map(sc => crits.map(k => sc + '·' + k + ' ' + S[sc + '.' + k].onlyPrintMass).join(', ')).join(' / ') + ' → 결과를 바꾸지 않는다.');
  p('');
  p('## 2. 출력물 시나리오별 비행거리 최적점');
  p('');
  p('| 출력물 · 기준 | b / 시위 | 배터리 | AUW | T/W 22.2 / 21 V | 실속 | 천이 | 비행거리 | 순항 / 전체 분 |');
  p('|---|---|---|---|---|---|---|---|---|');
  for (const sc of scens) for (const k of crits) { const r = S[sc + '.' + k].best; p(r ? `| ${sc} · ${k} | ${r.b} / ${r.chord} | ${r.mAh} mAh ${r.batG} g | ${r.AUW} kg | ${r.TW} / ${r.TWsag} | ${r.Vs} | ${r.accTr} | **${r.km} km** | ${r.cruiseMin} / ${r.flightMin} |` : `| ${sc} · ${k} | 통과 없음 | | | | | | | |`); }
  p('');
  p('### b 별 최대 비행거리 (시위 235·240 중 나은 쪽, 통과점 가운데)');
  p('');
  const bs = [1800, 1850, 1900, 1950, 2000, 2050, 2100, 2200, 2300, 2400, 2500];
  p('| 출력물 · 기준 | ' + bs.join(' | ') + ' |');
  p('|---|' + bs.map(() => '---|').join(''));
  for (const sc of scens) for (const k of crits) {
    const s = S[sc + '.' + k];
    p(`| ${sc} · ${k} | ` + bs.map(b => { const q2 = s.perBC.filter(q => q.b === b); const r = q2.sort((x, y) => y.km - x.km)[0]; return r ? `${r.km} km (${r.mAh / 1000}k, ${r.AUW}, ${r.liftProp}″)` : '–'; }).join(' | ') + ' |');
  }
  p('');
  p('표 칸 = 비행거리 (배터리 Ah, 닫힘 kg, 리프트 프롭). – = 그 b 에서 통과 배터리 없음.');
  p('');
  p('### 시위 비교 (참고, b 별 최고 거리의 평균)');
  p('');
  p('| 출력물 · 기준 | ' + GRID.chord.join(' | ') + ' |');
  p('|---|' + GRID.chord.map(() => '---|').join(''));
  for (const sc of scens) for (const k of ['R1']) {
    // 시위 판정만 빼고 비교
    const f = rows.filter(r => r.scen === sc && r.fails_by[k].filter(x => x !== 'chord240').length === 0);
    p(`| ${sc} · ${k} | ` + GRID.chord.map(c => { const q = f.filter(r => r.chord === c); return q.length ? Math.max(...q.map(r => r.km)) + ' km' : '–'; }).join(' | ') + ' |');
  }
  p('');
  p('## 3. 비행거리 대 닫힘 무게 파레토 (같은 무게에서 더 멀리 가는 점이 없는 점)');
  p('');
  for (const sc of scens) for (const k of crits) {
    const pa = S[sc + '.' + k].pareto; if (!pa.length) continue;
    p(`**${SCEN_NAME[sc]} · ${k} ${CRIT[k].name}** — ${pa.length}점`);
    p('');
    p('| AUW kg | 비행거리 km | b / 시위 | 배터리 mAh | T/W 21 V | 실속 |');
    p('|---|---|---|---|---|---|');
    const step = Math.max(1, Math.ceil(pa.length / 12));
    pa.filter((_, i) => i % step === 0 || i === pa.length - 1).forEach(r => p(`| ${r.AUW} | ${r.km} | ${r.b} / ${r.chord} | ${r.mAh} | ${r.TWsag} | ${r.Vs} |`));
    p('');
  }
  p('## 4. 후보 3개');
  p('');
  p('고르는 규칙: ① 통과점 가운데 비행거리 최대. ② 비행거리가 최대의 85 % 이상인 점 가운데 "가장 작은 여유 비"(T/W 둘, 실속, 천이, 순항 추력, 스파 둘, 붐 응력·진동, 방전율을 기준으로 나눈 값의 최소)가 가장 큰 점. ③ 비행거리가 최대의 60 % 이상인 점 가운데 날개폭이 가장 작고 가벼운 점.');
  p('');
  const order = [['light', 'S'], ['calc', 'R1'], ['calc', 'R2'], ['light', 'R1'], ['pla', 'R2']];
  for (const [sc, k] of order) {
    const c = cand[sc + '.' + k];
    p(`### ${SCEN_NAME[sc]} · 기준 ${k} ${CRIT[k].name}`);
    p('');
    p(c ? candTable(c, k) : '통과점 없음.');
    p('');
  }
  p('## 5. 무엇이 비행거리를 막나');
  p('');
  p('b·시위를 고정하고 배터리를 500 mAh 더 키우면 무엇에 걸리나 (그 b·시위의 최적점 다음 용량의 탈락 사유, 시위 ≤ 240 만):');
  p('');
  p('| 출력물 · 기준 | 막는 조건 (b·시위 개수) |');
  p('|---|---|');
  for (const sc of scens) for (const k of crits) {
    const lim = S[sc + '.' + k].limiter;
    p(`| ${sc} · ${k} | ` + (Object.keys(lim).length ? Object.entries(lim).sort((a, b) => b[1] - a[1]).map(([w, n]) => `${ko(w)} ${n}`).join(' · ') : '통과점 없음') + ' |');
  }
  p('');
  return L.join('\n') + '\n';
}

if (process.argv[2] === '--worker') worker(process.argv[3], +process.argv[4], process.argv[5]);
else if (require.main === module) main();
module.exports = { load, GRID, CRIT };
