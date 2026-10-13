#!/usr/bin/env node
/* design/sizing/owned_packs.js — 보유 배터리 6S 20000 mAh ×2 (사용자 "12S") 로 기체를 닫아 보는 계산 (2026-10-05, 사이징 담당)
   실행 (저장소 루트):  node design/sizing/owned_packs.js   → owned_packs.json (표는 OWNED_PACKS.md 에 옮김)
   계산기 design/airframe_design.html 의 designSummary 를 range_final.js 와 같은 방식(메모리 패치)으로 불러 씀. 계산기·CAD 는 고치지 않음.
   range_final.js 패치(KCAL, 시판 팩 무게, 착륙장치 PLA ×2.1)는 그대로 두고 아래를 더함 — 모두 추정:
     P1 팩 에너지 = Ah × 셀 × V_nom × k_E   (Li-ion/반고체 V_nom 3.6 V, 부하 강하 손실 k_E 0.95 / LiPo 3.7 V, 1.0)
     P2 12S 리프트 모터 추가 (T-MOTOR 공식 시험표, 47.6 V):
          V505 KV260   P16×5.4 7500 g 42.2 A / P17×5.8 8741 g 52.9 A, 255 g(선 포함)   https://store.tmotor.com/product/v505-vtol-motor.html
          MN6007II KV160 P21×6.3 5838 g 20.67 A / P22×6.6 6419 g 23.76 A, 159 g       https://store.tmotor.com/product/mn6007-kv160-motor-antigravity-type.html
          ESC FLAME 60A 12S 73 g  https://shop.tmotor.com/products/flame-60a-12s-esc
        호버 효율 보정 k_FM (계산기 FM·η 0.47 은 MN501-S 표 역산): V505 1.10, MN6007II 1.25 (위 표 40·60 % 점 운동량 이론 역산)
     P3 리프트 기하 상한 13~18″ → 13~22″ (MN501-S 는 propMax 18 이라 그대로)
     P4 12S 팩이면 푸셔 M5020 KV200(보유품, 계산기 tab12 표)을 승압기 없이 12S 로 (AT3520 KV550 은 4~6S 라 12S 불가)
   판정: 계산기 pass.* (방전율 battC 는 빼고 팩 종류별로 따로 봄) + 시위 ≤ 240 + T/W 기준.
     엄격 S  : 공칭(3.7 V/셀) T/W ≥ 2.0 이고 배터리 끝(3.5 V/셀) T/W ≥ 2.0     (= 계산기 HARD)
     완화 1.8: 두 전압 모두 ≥ 1.8
   Li-ion 부하 끝 3.3 V/셀 T/W = 3.7 V 값 × (3.3/3.7)^1.75 (계산기와 같은 T ∝ V^1.75, 추정)                                   */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const RF = require('./range_final.js');
const ROOT = path.resolve(__dirname, '..', '..');
const HTML = path.join(ROOT, 'design', 'airframe_design.html');
const GEARK = 2.1;

const MOT12 = `
  v505:{name:'T-MOTOR V505 KV260',kv:260,cells:12,cellsMax:12,mass:255,D:56,H:39,Vref:47.6,propRec:[16,17],propMax:17,propRef:16,TmaxKgf:7.5,
        thrust:{16:7.500,17:8.741},amps:{16:42.21,17:52.93},ct:{16:0.07,17:0.07},Ipeak:52,esc:{A:60,g:73,name:'T-MOTOR FLAME 60A 12S'},mount:30,
        src:'https://store.tmotor.com/product/v505-vtol-motor.html'},
  mn6007:{name:'T-MOTOR MN6007II KV160',kv:160,cells:12,cellsMax:12,mass:159,D:67,H:26,Vref:47.6,propRec:[21,22],propMax:22,propRef:21,TmaxKgf:5.84,
        thrust:{21:5.838,22:6.419},amps:{21:20.67,22:23.76},ct:{21:0.07,22:0.07},Ipeak:24,esc:{A:60,g:73,name:'T-MOTOR FLAME 60A 12S'},mount:30,
        src:'https://store.tmotor.com/product/mn6007-kv160-motor-antigravity-type.html'},
`;
const FMK = { mn501s: 1.0, v505: 1.10, mn6007: 1.25 };

function patchJS(o) {
  // o.chordMax: C(12S 확대안) 비교용으로 날개 조각 시위 상한 250 을 풀어 계산만 해 봄 (시위 > 240 은 표에서 'CR 필요' 로 따로 표시)
  const html = fs.readFileSync(HTML, 'utf8');
  let js = html.slice(html.indexOf('<script>') + 8, html.lastIndexOf('</script>'));
  const rep = (a, b) => { if (!js.includes(a)) throw new Error('패치 대상 없음: ' + a.slice(0, 60)); js = js.replace(a, b); };
  rep('const KCAL=1.11;', 'var KCAL=' + o.kcal + ';');
  if (o.chordMax) rep('const CHORD_MAX_WING=250;', 'const CHORD_MAX_WING=' + o.chordMax + ';');
  rep('const mBat=Ebat/o.packWhkg*1000;', 'const mBat=(__PACK.g>0)?__PACK.g:Ebat/o.packWhkg*1000;');
  rep('2*X.wG*X.tG*(F.gear.track+2*F.gear.h)/1000*1.6,', '2*X.wG*X.tG*(F.gear.track+2*F.gear.h)/1000*1.6*' + GEARK + ',');
  rep('const Ebat=mAh/1000*Vb,', 'const Ebat=mAh/1000*cells*__PACK.vnom*__PACK.kE,');
  rep("  generic:{name:'경험식 모터 (추력비 2.0 맞춤)'", MOT12 + "  generic:{name:'경험식 모터 (추력비 2.0 맞춤)'");
  rep('[13,14,15,16,17,18].filter(', '[13,14,15,16,17,18,19,20,21,22].filter(');
  rep("PM.cells>=10&&I.pushSupply==='boost'?12:6", "PM.cells>=10&&(I.pushSupply==='boost'||__PACK.n12)?12:6");
  rep('const PhovE=Thov**1.5/sq(A1)/(0.5875*o.etaM)', 'const PhovE=Thov**1.5/sq(A1)/(0.5875*(__FMK[L.motorKey]||1)*o.etaM)');
  return js;
}
const PACK = { g: 0, vnom: 3.7, kE: 1, n12: false };
function load(kcal, chordMax) {
  const js = patchJS({ kcal, chordMax }), mod = { exports: {} };
  vm.runInNewContext(js, { module: mod, console, Math, JSON, __PACK: PACK, __FMK: FMK }, { filename: 'airframe_design.html' });
  return mod.exports;
}
const r2 = v => Math.round(v * 100) / 100, r1 = v => Math.round(v * 10) / 10;

/* 팩 종류별 연속 / 순간 전류 (6S 20~22 Ah 팩 1개, battery_similar_products.md 1장) */
const PACKCLASS = [
  { k: 'SA10', name: 'Amprius SA10 6S5P 20 Ah (1.50 kg)', cont: 15, burst: 80, src: 'https://www.upgradeenergytech.com/products/green-v2-6s5p-20ah-amprius-sa10' },
  { k: '3C', name: '3C Li-ion / 고밀도 반고체 (mPower 1.73 kg, Tattu 300 Wh/kg 1.81 kg)', cont: 60, burst: 220, src: 'https://mpowerlithium.com/products/mpower-6s-20000mah-lithium-ion-battery-for-surveillance-drones' },
  { k: '5C', name: '5C 반고체 (Tattu 20000 5C 1.82 kg)', cont: 100, burst: 200, src: 'https://genstattu.com/tattu-semi-solid-state-20000mah-6s-5c-22-2v-lipo-battery-pack-with-xt90s-plug/' },
  { k: 'P50B', name: '21700 P50B 6S4P (WREKD 1.80 kg)', cont: 240, burst: 240, src: 'https://wrekd.com/products/6s4p-21-6v-molicel-p50b-20000mah-li-ion-battery-pack' },
];

const BASE_KEYS = ['closure', 'stall', 'transition', 'cruiseThrust', 'spar', 'boom', 'print', 'shape', 'energy'];
function run(C, inp, pack) {
  Object.assign(PACK, pack);
  const s = C.designSummary(Object.assign({ batC: 99 }, inp));
  if (s.error) return { error: s.error, inp };
  const cells = s.lift.cells, npar = pack.npar || 1, Vload = cells * 3.6;
  const twLi = r2(s.lift.TW * Math.pow(3.3 / 3.7, 1.75));
  const Ihov = s.range.hoverW / Vload, Ipk = s.battery.Ipeak;
  const r = {
    b: s.wing && inp.b, chord: inp.chord, lift: s.lift.prop + '″', liftMotor: inp.liftMotor || 'mn501s', push: s.pusher.motor + ' ' + s.pusher.prop + ' ' + s.pusher.cells + 'S',
    packG: pack.g, Wh: s.battery.Wh, cells,
    AUW: s.closure.mVtol, WL: s.aero.WL_gdm2, S: s.wing.S_m2, AR: s.wing.AR,
    TW: s.lift.TW, TWsag: s.lift.TWsag, TWli: twLi, hoverThr: s.lift.hoverThrottle, hoverThrLi: r2(s.lift.hoverThrottle * s.lift.TW / twLi),
    Vs: s.aero.Vs, Vtr: s.aero.Vtr, accTr: s.pusher.accTr, accTrSag: s.pusher.accTrSag, crRatio: s.pusher.crRatio,
    Vcr: s.range.Vcr, PcrW: s.range.PcrW, hoverW: s.range.hoverW,
    km: s.range.km, cruiseMin: s.range.cruiseMin, flightMin: s.range.flightMin, hoverOnlyMin: s.battery.hoverMin,
    IhovTot: r1(Ihov), IpkTot: Ipk, IhovPack: r1(Ihov / npar), IpkPack: r1(Ipk / npar), CcrPack: r2(s.range.PcrW / Vload / npar / (pack.Ah || 20)),
    printedG: s.printed.g, nParts: s.printed.nParts, maxPiece: s.printed.maxPiece, carbonG: s.printed.carbon_g,
    rho: s.shape.rho, sparOm: r2(s.struct.sparOuter.allow / Math.max(1, s.struct.sparOuter.MPa)), boomM: r2(150 / Math.max(1, s.struct.boom.MPa)), vibM: s.struct.boomVib.margin, boomTube: s.struct.boom.tube, sparO: s.struct.sparOuter.tube, sparC: s.struct.sparCentre.tube,
    fusL: s.shape.fusL, bc: s.shape.bc, dArm: s.shape.dArm, pushCut: s.pusher.cut, pushLimitIn: s.pusher.limitIn,
    fails: BASE_KEYS.filter(k => !s.pass[k]).concat(inp.chord > 240 && !inp.allowChord ? ['chord240'] : []),
    needCR: inp.chord > 240,
  };
  r.packOK = {};
  for (const pc of PACKCLASS) r.packOK[pc.k] = { hover: r.IhovPack <= pc.cont, peak: r.IpkPack <= pc.cont, peakBurst: r.IpkPack <= pc.burst };
  r.okS = r.fails.length === 0 && r.TW >= 2.0 && r.TWsag >= 2.0;
  r.ok18 = r.fails.length === 0 && r.TW >= 1.8 && r.TWsag >= 1.8;
  return r;
}

function main() {
  const t0 = Date.now();
  const C0 = load(1.11);
  Object.assign(PACK, { g: 1160, vnom: 3.7, kE: 1, n12: false });
  const Pref = C0.designSummary({ b: 2050, chord: 235, batMah: 8000, batC: 25 }).printed.g;   // 계산기 그대로 b 2050·235 출력물
  const SC = { p150: 1500, p180: 1800, p208: 2080 };
  const KC = {}; for (const k in SC) KC[k] = +(1.11 * SC[k] / Pref).toFixed(4);
  const Cs = {}; for (const k in KC) Cs[k] = load(KC[k]);
  const LI = m => ({ g: m, vnom: 3.6, kE: 0.95, n12: false, npar: 1, Ah: 20 });
  const PM = [1250, 1500, 1800];
  const out = { meta: { generated: new Date().toISOString(), calculator: 'design/airframe_design.html', mtime: fs.statSync(HTML).mtime.toISOString(), PrefG_b2050: Pref, KCAL: KC, FMK, packClass: PACKCLASS,
    note: '모든 수치 추정. 닫힘 여유 10 % 는 배터리 포함 전체(range_final 과 같음). 임무: 이륙 호버 1 분 + 착륙 1.5 분 + 천이 2회 + 잔량 20 %. 비행거리 = 순항 시간 × 순항 속도(1.4·Vs 하한).' } };

  /* A. 6S 20000 하나, b 2050 / 235 */
  out.A = [];
  for (const sc in SC) for (const m of PM) out.A.push(Object.assign({ case: 'A', scen: sc }, run(Cs[sc], { b: 2050, chord: 235, batMah: 20000 }, LI(m))));
  /* A 날개폭 스윕 1950~2400 */
  out.Asweep = [];
  for (const sc in SC) for (const m of PM) for (let b = 1950; b <= 2400; b += 50) for (const c of [235, 240])
    out.Asweep.push(Object.assign({ case: 'Asw', scen: sc }, run(Cs[sc], { b, chord: c, batMah: 20000 }, LI(m))));

  /* B. 두 팩 병렬 6S 40000 (+ 병렬 배선 80 g 추정), b 2050 과 스윕 */
  const LI2 = m => ({ g: 2 * m + 80, vnom: 3.6, kE: 0.95, n12: false, npar: 2, Ah: 20 });
  out.B = [];
  for (const sc in SC) for (const m of PM) out.B.push(Object.assign({ case: 'B', scen: sc }, run(Cs[sc], { b: 2050, chord: 235, batMah: 40000 }, LI2(m))));
  out.Bsweep = [];
  for (const sc in SC) for (const m of PM) for (let b = 1950; b <= 2700; b += 50) for (const c of [235, 240])
    out.Bsweep.push(Object.assign({ case: 'Bsw', scen: sc }, run(Cs[sc], { b, chord: c, batMah: 40000 }, LI2(m))));
  // B: 출력물을 얼마나 줄여야 통과하나 (b 1950~2700 중 아무 곳)
  out.Bprinted = [];
  for (const m of [1250, 1500, 1800]) for (let pg = 600; pg <= 2100; pg += 100) {
    const C = load(+(1.11 * pg / Pref).toFixed(4));
    let bestS = null, best18 = null, maxTW = null;
    for (let b = 1950; b <= 2700; b += 50) {
      const r = run(C, { b, chord: 235, batMah: 40000 }, LI2(m)); if (r.error) continue;
      if (!maxTW || r.TWsag > maxTW.TWsag) maxTW = r;
      if (r.okS && (!bestS || r.km > bestS.km)) bestS = r;
      if (r.ok18 && (!best18 || r.km > best18.km)) best18 = r;
    }
    out.Bprinted.push({ packG: m, printedAt2050: pg, maxTWsag: maxTW && { b: maxTW.b, TW: maxTW.TW, TWsag: maxTW.TWsag, AUW: maxTW.AUW, Vs: maxTW.Vs, fails: maxTW.fails },
      bestS: bestS && pick(bestS), best18: best18 && pick(best18) });
  }

  /* C. 두 팩 직렬 12S 20000, 리프트 12S 모터, 푸셔 M5020 KV200 12S */
  const LI12 = m => ({ g: 2 * m + 50, vnom: 3.6, kE: 0.95, n12: true, npar: 1, Ah: 20 });
  const LP12 = { g: 2 * 2500 + 50, vnom: 3.7, kE: 1, n12: true, npar: 1, Ah: 20 };   // LiPo 2.5 kg 참고
  out.C = [];
  const CsW = {}; for (const k in KC) CsW[k] = load(KC[k], 320);
  for (const sc in SC) for (const m of PM.concat(['lipo'])) for (let b = 2200; b <= 3000; b += 50) for (const lm of ['v505', 'mn6007']) for (const pp of [12, 14]) for (const c of [240, 260, 280, 300]) {
    if (pp === 12 && c !== 240) continue;
    const pk = m === 'lipo' ? LP12 : LI12(m);
    const r = run(CsW[sc], { b, chord: c, allowChord: true, batMah: 20000, liftMotor: lm, cells: 12, pushMotor: 'm5020', pushProp: pp }, pk);
    out.C.push(Object.assign({ case: 'C', scen: sc, packKind: m === 'lipo' ? 'LiPo 2.5 kg' : 'Li ' + m, pushProp: pp }, r));
  }

  /* D. 현재 추천 (6S 8000 25C LiPo 1160 g), range_final.js 의 load 그대로 */
  out.D = [];
  for (const sc in SC) {
    const C = RF.load({ kcal: KC[sc] });
    Object.assign(PACK, { g: 1160, vnom: 3.7, kE: 1, n12: false, npar: 1, Ah: 8 });
    const s = C.designSummary({ b: 2050, chord: 235, batMah: 8000, batC: 25 });
    out.D.push({ case: 'D', scen: sc, AUW: s.closure.mVtol, TW: s.lift.TW, TWsag: s.lift.TWsag, hoverThr: s.lift.hoverThrottle, Vs: s.aero.Vs, accTr: s.pusher.accTr, km: s.range.km,
      flightMin: s.range.flightMin, cruiseMin: s.range.cruiseMin, hoverW: s.range.hoverW, Ipk: s.battery.Ipeak, C: s.battery.C, printedG: s.printed.g, WL: s.aero.WL_gdm2, fails: s.fails });
  }
  out.meta.runtime_s = (Date.now() - t0) / 1000;
  fs.writeFileSync(path.join(__dirname, 'owned_packs.json'), JSON.stringify(out, null, 1));
  console.error('done', out.meta.runtime_s, 's  Pref', Pref, 'KCAL', JSON.stringify(KC));
}
function pick(r) { return { b: r.b, chord: r.chord, AUW: r.AUW, TW: r.TW, TWsag: r.TWsag, Vs: r.Vs, km: r.km, flightMin: r.flightMin, printedG: r.printedG }; }

if (require.main === module) main();
module.exports = { load, run, PACK, PACKCLASS };
