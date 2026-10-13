#!/usr/bin/env node
/* tools/calc_sweep.js — 계산기(design/airframe_design.html 의 computeDesign)를 node 에서 부르는 진입점 (읽기만, 결과는 stdout/파일)

   쓰는 법 (저장소 루트에서):
     node tools/calc_sweep.js --b 1700:2500:100 --chord 235,250 --mah 4000:12000:1000 > sweep.json
     node tools/calc_sweep.js --b 2050 --chord 235 --mah 0              # 한 점, rev3 배터리 프리셋 (G-Tech 6S 22000)
     node tools/calc_sweep.js --b 2000 --chord 240 --mah 0 --set battery=auto   # 배터리 자동 (임무 + 순항 20 분)
     node tools/calc_sweep.js --b 2000 --chord 240 --mah 8000 --csv out.csv --set liftProp=17,batC=30
   옵션:
     --b      날개폭 mm. "a:b:step", "a,b,c" 또는 섞어서 "0,4000:12000:1000"
     --chord  시위 mm (≤ 250). 같은 형식
     --mah    6S 배터리 용량 mAh. 0 = 배터리 프리셋(rev3 기본 G-Tech 22000, 2460 g) 또는 --set battery=auto 이면 자동(임무 + 순항 20 분)
     --set    k=v,... 그 밖의 computeDesign 입력 (예: batC=30, liftProp=17, pushProp=11, Vcr=18)
     --csv    파일 경로 — 요약 표를 CSV(UTF-8 BOM)로도 씀
     --best   필수 조건을 모두 통과한 점 가운데 비행거리 최대 점들을 stderr 로 요약
   출력(JSON): {meta, rows:[designSummary(...)]} — designSummary 의 키는 airframe_design.html "스윕 진입점" 머리말 참고
     rows[i].pass  = 필수 조건별 true/false (closure, TW, TWsag, stall, transition, cruiseThrust, spar, boom, battC, print, shape, energy)
     rows[i].range = {km, cruiseMin, flightMin, Vcr, PcrW, maxEnduranceCruiseMin, budgetWh{...}}
   라이브러리로: const C = require('./tools/calc_sweep.js').load();  C.designSummary({b:2000, chord:240, batMah:8000})
   모든 수치는 추정 (모델 설명은 airframe_design.html 주석). */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const HTML = path.resolve(__dirname, '..', 'design', 'airframe_design.html');

function load() {
  const html = fs.readFileSync(HTML, 'utf8');
  const js = html.slice(html.indexOf('<script>') + 8, html.lastIndexOf('</script>'));
  const mod = { exports: {} };
  vm.runInNewContext(js, { module: mod, console, Math, JSON }, { filename: 'airframe_design.html' });
  return mod.exports;
}
function range(spec) {
  if (spec == null) return null;
  const o = [];
  for (const part of String(spec).split(',')) {
    if (part.includes(':')) { const [a, b, st] = part.split(':').map(Number); for (let v = a; v <= b + 1e-9; v += (st || 1)) o.push(+v.toFixed(6)); }
    else if (part !== '') o.push(Number(part));
  }
  return o;
}
function main() {
  const a = process.argv.slice(2), opt = {};
  for (let i = 0; i < a.length; i++) if (a[i].startsWith('--')) { const k = a[i].slice(2); opt[k] = (a[i + 1] && !a[i + 1].startsWith('--')) ? a[++i] : true; }
  const C = load();
  const bs = range(opt.b) || [2050], chords = range(opt.chord) || [235], mahs = range(opt.mah) || [0];
  const base = {};
  if (opt.set) for (const kv of String(opt.set).split(',')) { const [k, v] = kv.split('='); base[k] = isNaN(+v) ? v : +v; }
  const t0 = Date.now();
  const rows = C.sweep(bs, chords, base, mahs);
  const meta = { generated: new Date().toISOString(), source: { file: 'design/airframe_design.html', mtime: fs.statSync(HTML).mtime.toISOString() },
    grid: { b: bs, chord: chords, mAh: mahs }, base, hard: C.HARD, n: rows.length, runtime_s: (Date.now() - t0) / 1000,
    note: '모든 수치는 추정. 필수 조건 = DECISIONS 2026-10-05 (실속 ≤ 15, 천이 ≥ 1 m/s², T/W ≥ 1.8 @22.2 V · ≥ 1.7 @21 V (REQUIREMENTS rev3), 닫힘 여유 10 %, 순항 추력 ≥ 1.2 D, 구조, 방전율, 출력, 형상)' };
  process.stdout.write(JSON.stringify({ meta, rows }, null, 1) + '\n');
  if (opt.csv) {
    const cols = [['b', r => r.inputs.b], ['chord', r => r.inputs.chord], ['mAh_in', r => r.inputs.batMah], ['AUW_kg', r => r.closure && r.closure.mVtol],
      ['mAh', r => r.battery && r.battery.mAh], ['bat_g', r => r.battery && r.battery.g], ['C', r => r.battery && r.battery.C], ['liftProp', r => r.lift && r.lift.prop],
      ['TW', r => r.lift && r.lift.TW], ['TWsag', r => r.lift && r.lift.TWsag], ['Vs', r => r.aero && r.aero.Vs], ['Vcr', r => r.aero && r.aero.Vcr],
      ['LDcr', r => r.aero && r.aero.LDcr], ['accTr', r => r.pusher && r.pusher.accTr], ['crRatio', r => r.pusher && r.pusher.crRatio],
      ['range_km', r => r.range && r.range.km], ['cruise_min', r => r.range && r.range.cruiseMin], ['flight_min', r => r.range && r.range.flightMin],
      ['printed_g', r => r.printed && r.printed.g], ['feasible', r => r.feasible], ['fails', r => (r.fails || []).join(' ')], ['error', r => r.error || '']];
    const esc = v => { const s = String(v == null ? '' : v); return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
    fs.writeFileSync(opt.csv, '﻿' + [cols.map(c => c[0]).join(',')].concat(rows.map(r => cols.map(c => esc(c[1](r))).join(','))).join('\n') + '\n');
  }
  if (opt.best) {
    const ok = rows.filter(r => r.feasible).sort((x, y) => y.range.km - x.range.km).slice(0, 10);
    process.stderr.write('feasible ' + rows.filter(r => r.feasible).length + ' / ' + rows.length + '\n');
    for (const r of ok) process.stderr.write(`b ${r.inputs.b} c ${r.inputs.chord} ${r.battery.mAh} mAh  AUW ${r.closure.mVtol} kg  range ${r.range.km} km  cruise ${r.range.cruiseMin} min  TWsag ${r.lift.TWsag}  Vs ${r.aero.Vs}\n`);
  }
}
if (require.main === module) main();
module.exports = { load };
