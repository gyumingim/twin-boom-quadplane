/* =====================================================================
   assembly.js — 1단계 "형상" 정리 계획 + 3단계 "출력·조립"
   render_assembly(G, inputs) → HTML 문자열 (인라인 SVG 포함)
   G = computeDesign(inputs) 의 반환 객체만 사용. 모든 숫자는 G에서 실시간으로 계산.
   전역 이름 충돌을 피하려고 전부 IIFE 안에 두고 render_assembly / assemblyDerive 만 내보냄.
   ===================================================================== */
(function (root) {
  'use strict';
  const DEGR = Math.PI / 180;
  /* ---------- 작은 유틸 ---------- */
  const f = (v, d) => { d = d || 0; if (!isFinite(v)) return '–'; const r = Number(v).toFixed(d); return (r === '-0' || /^-0\.0*$/.test(r)) ? r.replace('-', '') : r; };
  const r5 = v => Math.round(v / 5) * 5, up5 = v => Math.ceil(v / 5) * 5, up50 = v => Math.ceil(v / 50) * 50, up10 = v => Math.ceil(v / 10) * 10;
  const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const tubeTxt = p => p.rod ? 'Ø' + p.D + ' 봉' : 'Ø' + p.D + '×' + p.d;
  const interp = (arr, x) => { if (x <= arr[0][0]) return arr[0][1]; for (let i = 1; i < arr.length; i++) if (x <= arr[i][0]) { const t = (x - arr[i - 1][0]) / ((arr[i][0] - arr[i - 1][0]) || 1e-9); return arr[i - 1][1] + t * (arr[i][1] - arr[i - 1][1]); } return arr[arr.length - 1][1]; };
  /** NACA 00tt 단위시위 (TE→윗면→LE→아랫면→TE) */
  const naca = (t, n) => { n = n || 30; const u = [], l = []; for (let i = 0; i <= n; i++) { const x = (1 - Math.cos(Math.PI * i / n)) / 2, y = 5 * t * (0.2969 * Math.sqrt(x) - 0.1260 * x - 0.3516 * x * x + 0.2843 * x ** 3 - 0.1036 * x ** 4); u.push([x, y]); l.push([x, -y]); } return u.reverse().concat(l.slice(1)); };
  /** 날개 단면 점들(전역 x,z) → LE/TE/윗면/아랫면 */
  const splitSec = pts => { let iLE = 0, dm = 0; pts.forEach((p, i) => { const d = Math.hypot(p[0] - pts[0][0], p[1] - pts[0][1]); if (d > dm) { dm = d; iLE = i; } });   /* LE = TE에서 가장 먼 점 (시위선 끝) */ const lo = pts.slice(iLE).slice().sort((a, b) => a[0] - b[0]), upp = pts.slice(0, iLE + 1).slice().sort((a, b) => a[0] - b[0]); return { le: pts[iLE], te: pts[0], lo, up: upp }; };

  /* ---------- SVG 도우미 (화면 좌표) ---------- */
  function Svg(w, h) {
    const o = [];
    const S = {
      w, h, o,
      add: s => { o.push(s); return S; },
      line: (x1, y1, x2, y2, c) => S.add(`<line x1="${f(x1, 1)}" y1="${f(y1, 1)}" x2="${f(x2, 1)}" y2="${f(y2, 1)}" class="${c || 'a-ol'}"/>`),
      rect: (x, y, w2, h2, c, rx) => S.add(`<rect x="${f(Math.min(x, x + w2), 1)}" y="${f(Math.min(y, y + h2), 1)}" width="${f(Math.abs(w2), 1)}" height="${f(Math.abs(h2), 1)}" class="${c || 'a-ol'}"${rx ? ` rx="${rx}"` : ''}/>`),
      poly: (pts, c, closed) => S.add(`<${closed === false ? 'polyline' : 'polygon'} points="${pts.map(p => f(p[0], 1) + ',' + f(p[1], 1)).join(' ')}" class="${c || 'a-ol'}"/>`),
      circ: (x, y, r, c) => S.add(`<circle cx="${f(x, 1)}" cy="${f(y, 1)}" r="${f(r, 1)}" class="${c || 'a-ol'}"/>`),
      text: (x, y, t, c, anchor, rot) => S.add(`<text x="${f(x, 1)}" y="${f(y, 1)}" class="${c || 'a-lbl'}" text-anchor="${anchor || 'start'}"${rot ? ` transform="rotate(${rot} ${f(x, 1)} ${f(y, 1)})"` : ''}>${esc(t)}</text>`),
      arrow: (x1, y1, x2, y2, c) => { const a = Math.atan2(y2 - y1, x2 - x1), L = 8; S.line(x1, y1, x2, y2, c || 'a-arr'); return S.add(`<polygon points="${f(x2, 1)},${f(y2, 1)} ${f(x2 - L * Math.cos(a - 0.4), 1)},${f(y2 - L * Math.sin(a - 0.4), 1)} ${f(x2 - L * Math.cos(a + 0.4), 1)},${f(y2 - L * Math.sin(a + 0.4), 1)}" class="a-arrh"/>`); },
      /** 수평 치수 (y = 치수선 높이) */
      dimH: (x1, x2, yRef1, yRef2, y, t) => { S.line(x1, yRef1, x1, y + (y > yRef1 ? 5 : -5), 'a-dimext'); S.line(x2, yRef2, x2, y + (y > yRef2 ? 5 : -5), 'a-dimext'); S.line(x1, y, x2, y, 'a-dim'); S.add(tick(x1, y, 1) + tick(x2, y, -1)); return S.text((x1 + x2) / 2, y - 5, t, 'a-dimt', 'middle'); },
      /** 수직 치수 (x = 치수선 위치) */
      dimV: (y1, y2, xRef1, xRef2, x, t, side, dy) => { S.line(xRef1, y1, x + (x > xRef1 ? 5 : -5), y1, 'a-dimext'); S.line(xRef2, y2, x + (x > xRef2 ? 5 : -5), y2, 'a-dimext'); S.line(x, y1, x, y2, 'a-dim'); S.add(tickV(x, y1, y2 > y1 ? 1 : -1) + tickV(x, y2, y2 > y1 ? -1 : 1)); return S.text(side === 'l' ? x - 6 : x + 6, (y1 + y2) / 2 + 5 + (dy || 0), t, 'a-dimt', side === 'l' ? 'end' : 'start'); },
      num: (x, y, n, c) => { S.circ(x, y, 11, c || 'a-numc'); return S.text(x, y + 4.5, n, 'a-numt', 'middle'); },
      lead: (x1, y1, x2, y2, t, anchor) => { S.line(x1, y1, x2, y2, 'a-lead'); S.circ(x1, y1, 2, 'a-dot'); return S.text(x2 + (anchor === 'end' ? -4 : 4), y2 + 4, t, 'a-lbl', anchor || 'start'); },
      svg: (title) => `<svg class="a-dwg" viewBox="0 0 ${f(w)} ${f(h)}" xmlns="http://www.w3.org/2000/svg" role="img"${title ? ` aria-label="${esc(title)}"` : ''}>${o.join('')}</svg>`
    };
    function tick(x, y, d) { return `<polygon points="${f(x, 1)},${f(y, 1)} ${f(x + 9 * d, 1)},${f(y - 3.2, 1)} ${f(x + 9 * d, 1)},${f(y + 3.2, 1)}" class="a-dimar"/>`; }
    function tickV(x, y, d) { return `<polygon points="${f(x, 1)},${f(y, 1)} ${f(x - 3.2, 1)},${f(y + 9 * d, 1)} ${f(x + 3.2, 1)},${f(y + 9 * d, 1)}" class="a-dimar"/>`; }
    return S;
  }

  /* =====================================================================
     파생 수치 (조립 단계 전용) — 모두 G에서 계산
     ===================================================================== */
  function derive(D) {
    const W = D.wing, F = D.fus, T = D.tail, B = D.boom, L = D.lift, P = D.push, S = D.spar, A = D.aero, X = D.struct, R = D.print, p = D.parts, b = W.b;
    const isPi = T.type === 'pi';
    /* --- 뒤 스파 봉 분할 (외측 패널 탈착식) --- */
    const insR = Math.max(15, Math.round(S.wBlk / 2 - 3));
    const rearC = Math.round(2 * (W.yb - S.wBlk / 2 + insR)), rearO = Math.round(S.yEnd - (W.yb + S.wBlk / 2 - insR));
    const cEndC = W.yb - S.wBlk / 2 + S.insC, oStart = W.yb + S.wBlk / 2 - S.insO;   // 중앙 스파 끝 y, 외측 스파 시작 y
    const sockGap = oStart - cEndC;
    /* --- 카본 절단표 --- */
    const finAbove = T.hf - B.r - 2;
    void finAbove;
    const finSparL = Math.round((T.type === 'pi' ? T.zStabCL - T.stabRod / 2 - 2.1 : T.zFinTop - 8) - (B.z + B.r + 2));   // parts.js LfS 와 같은 값 (붐 위 2 mm → ∩: 수평판 스파 아래 / U: 핀 끝 8 mm 아래)
    const stabSparL = Math.round(T.type === 'pi' ? 2 * W.yb : 2 * (W.yb - B.OD / 2 - 2.1));   // parts.js LsS 와 같은 값
    const gearArchL = Math.round(0.64 * F.W + 2 * Math.hypot((F.gear.track - 0.64 * F.W) / 2, F.gear.h) + 20);
    const cut = [
      { n: '중앙 주스파', t: tubeTxt(S.centre), q: 1, L: S.LenC, m: '양 끝에서 ' + S.insC + ' mm 표시 (붐 리브 소켓 깊이)' },
      { n: '외측 주스파', t: tubeTxt(S.outer), q: 2, L: S.LenO, m: '안쪽 끝에서 ' + S.insO + ' mm = 소켓 구간 (접착 금지)' },
      { n: '뒤 스파 봉 (중앙)', t: 'Ø' + S.rearRod + ' 봉', q: 1, L: rearC, m: '양 끝 ' + insR + ' mm 소켓' },
      { n: '뒤 스파 봉 (외측)', t: 'Ø' + S.rearRod + ' 봉', q: 2, L: rearO, m: '안쪽 끝 ' + insR + ' mm = 소켓 구간 (접착 금지)' },
      { n: '붐', t: tubeTxt(B.tube), q: 2, L: B.L, m: '앞끝 x ' + B.x0 + ' 기준으로 N1~N5 위치 표시' },
      { n: '수평꼬리 스파', t: tubeTxt(T.stabSp), q: 1, L: stabSparL, m: '양 끝 ' + X.sockS + ' mm 핀 코너블록 삽입' },
      { n: '핀 스파', t: tubeTxt(T.finSp), q: 2, L: finSparL, m: '아래 끝 ' + X.sockF + ' mm 는 조인트블록 보스 소켓 안' },
      { n: '보조익 토크봉', t: 'Ø2 봉', q: 2, L: Math.round(W.ail.y2 - W.ail.y1 - 20), m: '힌지 앞 4 mm, 조종면 안쪽' },
      { n: '승강타 토크봉', t: 'Ø2 봉', q: 1, L: Math.round(T.bs - T.tFt - 10), m: '두 핀 사이 전체' }
    ];
    if (F.gear.type === 'arch') cut.push({ n: '랜딩기어 아치 (카본판)', t: X.wG + '×' + X.tG + ' 판', q: 2, L: gearArchL, m: '열성형 대신 판을 굽힘 지그에 고정 후 에폭시 적층 또는 기성 아치 구매' });
    else cut.push({ n: '착륙 다리', t: tubeTxt(F.gear.legs.tube), q: 4, L: F.gear.legs.h, m: '끝에 TPU 발 Ø30' });
    /* --- 크래들(비틀림 지그) : 외측 패널은 스파가 보드와 평행 (패널 로컬 z = z − zTube(y)) --- */
    const lowAt = (y, xq) => interp(splitSec(W.sec(y).pts).lo, xq);
    const crad = (y, f0, f1, nStep) => { const c = W.chord(y), z0 = W.zTubeAt(y), pts = []; for (let i = 0; i <= nStep; i++) { const fr = f0 + (f1 - f0) * i / nStep, xq = W.xLE + fr * c; pts.push({ fr, x: xq, dx: xq - W.xTube, zl: lowAt(y, xq) - z0 }); } return { y, c, inc: W.incAt(y), pts }; };
    const yOin = Math.round(W.yb + S.wBlk / 2 + 15), yOtip = Math.round(b / 2 - 20), yOmid = Math.round((yOin + yOtip) / 2);
    const cradO = [yOin, yOmid, yOtip].map(y => crad(y, 0.05, 0.70, 13));
    const cradC = crad(0, 0.05, 0.90, 17);
    const baseMin = 12;
    const zrefO = Math.min(...cradO.flatMap(c => c.pts.map(q => q.zl))) - baseMin;
    const zrefC = Math.min(...cradC.pts.map(q => q.zl)) - baseMin;
    cradO.forEach(c => c.pts.forEach(q => q.h = q.zl - zrefO)); cradC.pts.forEach(q => q.h = q.zl - zrefC);
    const yCc = [0, Math.round(W.yb - S.wBlk / 2 - 15)];
    const cradleT = 6, cradleG = Math.round(((cradC.pts.reduce((s, q) => s + q.h, 0) / cradC.pts.length + 8) * 0.85 * W.cr * cradleT * 1.24 * 0.6 * 3 + cradO.reduce((s, c) => s + (c.pts.reduce((a, q) => a + q.h, 0) / c.pts.length + 8) * 0.65 * c.c * cradleT * 1.24 * 0.6 * 2, 0)) / 1000);
    /* --- 상반각 확인: 중앙날개를 중앙 크래들에 올렸을 때 날개 끝 스파 아래 하면 높이 --- */
    const zBoardC = W.zTube0 + zrefC;                          // 중앙 크래들 보드의 전역 z
    const tipLowSpar = lowAt(b / 2 - 20, W.xTube) - zBoardC;
    const rootLowSpar = lowAt(0, W.xTube) - zBoardC;
    const dzTip = (b / 2 - W.yb) * Math.tan(W.dih * DEGR);
    const wedge = { L: 200, rise: 200 * Math.tan(W.dih * DEGR) };
    /* --- 마스터 조립 기준대 (동체 기준선 z=0 이 보드와 평행) --- */
    const Z0 = Math.floor(F.zbMin - 30);
    const xA = Math.round(F.xBel0 + 25), xB = Math.round(F.xBel1 - 25);
    const stands = [{ x: xA, h: F.zbAt(xA) - Z0 }, { x: xB, h: F.zbAt(xB) - Z0 }];
    /* 시위선 끝점: TE = 단면 첫 점(정확), LE = TE에서 시위 c 만큼 설치각 방향 */
    const chordEnds = y => { const q = W.sec(y), te = q.pts[0], a = q.inc * DEGR; return { te, le: [te[0] - q.c * Math.cos(a), te[1] + q.c * Math.sin(a)] }; };
    const s0 = chordEnds(0), sT = chordEnds(b / 2);
    const xVb = [Math.round(B.x0 + 40), Math.round(T.xFinTE - T.jointL - 40)];
    const hgt = {
      boomBot: B.z - B.r - Z0, boomAx: B.z - Z0, rootLE: s0.le[1] - Z0, rootTE: s0.te[1] - Z0, tipLE: sT.le[1] - Z0, tipTE: sT.te[1] - Z0,
      stab: T.zStabCL - Z0, finTop: T.zFinTop - Z0, saddle: F.zSad - Z0, thrust: P.z - Z0, prop: L.zProp - Z0, tube: W.zTube0 - Z0,
      xRootLE: s0.le[0], xRootTE: s0.te[0], xTipLE: sT.le[0], xTipTE: sT.te[0]
    };
    const incRoot = Math.atan2(s0.le[1] - s0.te[1], s0.te[0] - s0.le[0]) / DEGR, incTip = Math.atan2(sT.le[1] - sT.te[1], sT.te[0] - sT.le[0]) / DEGR;
    const diagNode = Math.hypot(L.xr - L.xf, 2 * W.yb);
    /* --- 서보·혼·링키지 --- */
    const sv = p.servoG;
    const arm = sv <= 9 ? 10 : sv <= 13 ? 12 : sv <= 22 ? 14 : 16;            // 서보 암 구멍 반지름 (mm)
    const wire = sv <= 13 ? 1.2 : sv <= 22 ? 1.5 : 2.0;
    const cA1 = 0.25 * W.chord(W.ail.y1), cA2 = 0.25 * W.chord(W.ail.y2);
    const surf = [
      { k: 'ail', n: '보조익', c: cA1, lo: 12, hi: 20, dn: 0.70, note: '아래쪽은 위쪽의 70 % (차동) · 엑스포 30 %', tq: p.tqAil },
      { k: 'ele', n: '승강타', c: T.elevC, lo: 10, hi: 15, dn: 1, note: '엑스포 30 %', tq: p.tqEle },
      { k: 'rud', n: '방향타 (2장 같은 방향)', c: T.rudC, lo: 15, hi: 25, dn: 1, note: '엑스포 20 % · VTOL 중에는 쓰지 않음', tq: p.tqRud }
    ];
    surf.forEach(s => { s.mmLo = s.c * Math.sin(s.lo * DEGR); s.mmHi = s.c * Math.sin(s.hi * DEGR); s.mmDn = s.mmHi * s.dn; s.horn = Math.max(10, Math.round(2 * arm * Math.sin(40 * DEGR) / Math.sin(s.hi * DEGR)) / 2); });
    const xSvA = W.xLE + 0.45 * W.chord(W.ail.ym), xSvT = T.xFinLE + 0.35 * T.cfr;
    const zSvR = B.z + 0.4 * T.hf, zSvE = isPi ? T.zFinTop - 30 : B.z + 0.4 * T.hf;
    const xHA = W.xLE + 0.75 * W.chord(W.ail.ym), xHE = T.xs + T.ch - T.elevC, xHR = T.xFinTE - T.rudC;
    const rod = { ail: Math.round(xHA - xSvA - 4), ele: Math.round(Math.abs(xHE - xSvT) - 4), rud: Math.round(xHR - xSvT - 4) };
    const xFC = (F.comp.fc.x1 + F.comp.fc.x2) / 2;
    const lead = {
      ail: up50(W.ail.ym + Math.abs(W.zTube0 - F.comp.fc.z1) + Math.abs(xSvA - xFC) + 150),
      rud: up50(W.yb + Math.abs(xSvT - xFC) + (zSvR - B.z) + 150),
      ele: up50(W.yb + Math.abs(xSvT - xFC) + (zSvE - B.z) + 150)
    };
    /* --- 인서트·볼트 수량 --- */
    const nGear = F.gear.type === 'arch' ? 2 * X.nBoltGear : 4 * 2;
    const ins = [
      ['붐 리브 붐 클램프', 2 * 2 * X.nBoltClamp], ['외측 스파 고정 (소켓 안쪽 25 %)', 2], ['리프트 모터 마운트 클램프', 4 * 2], ['붐-핀 조인트블록', 2 * 2],
      ['푸셔 방화벽', 4], ['랜딩기어 하드포인트', nGear], ['해치 앞 탭·FC 트레이', 4]
    ];
    const insTotal = ins.reduce((s, q) => s + q[1], 0);
    const wingBolt = X.FboltWing * 5 <= 350 ? 'M4 나일론' : X.FboltWing * 5 <= 900 ? 'M5 나일론' : 'M4 강철 (나일론으로 부족)';
    /* --- 작업대 --- */
    const boardL = up50(D.overall.len + 150), boardW = up50(2 * W.yb + 2 * B.r + 250), boardO = up50(W.so + 150);
    /* --- 지그 재료 (PLA) --- */
    const jigG = cradleG + Math.round(2 * 70 * 40 * 6 * 1.24 * 0.6 / 1000 * 4 + 4 * 50 * 40 * 20 * 1.24 * 0.25 / 1000);
    /* --- 출력 단계 시간 --- */
    const ph = k => (R.parts.find(q => q.k === k) || { h: 0, g: 0, q: 0 });
    const aC = W.bc * W.cr, aO = 2 * W.so * (W.cr + W.ct) / 2, shC = aC / (aC + aO);
    const printH = Object.values(R.byMat).reduce((s, m) => s + m.h, 0);
    return {
      insR, rearC, rearO, cEndC, oStart, sockGap, cut, finSparL, stabSparL, gearArchL,
      cradO, cradC, zrefO, zrefC, yCc, cradleT, baseMin, tipLowSpar, rootLowSpar, dzTip, wedge, zBoardC,
      Z0, stands, xVb, hgt, incRoot, incTip, diagNode,
      arm, wire, surf, xSvA, xSvT, zSvR, zSvE, xHA, xHE, xHR, rod, lead, xFC,
      ins, insTotal, wingBolt, boardL, boardW, boardO, jigG, shC, printH, ph, isPi
    };
  }

  /* =====================================================================
     렌더
     ===================================================================== */
  function render_assembly(G, inputs) {
    const D = G, W = D.wing, F = D.fus, T = D.tail, B = D.boom, L = D.lift, P = D.push, S = D.spar, A = D.aero, X = D.struct, R = D.print, p = D.parts, b = W.b, PR = D.PR || R.P;
    const Q = derive(D);
    const c = v => `<span class="a-v">${typeof v === 'number' ? f(v, Number.isInteger(v) ? 0 : 1) : v}</span>`;
    const chk = items => `<div class="a-chk"><div class="a-chkh">확인 체크리스트</div>${items.map(t => `<label><input type="checkbox"> <span>${t}</span></label>`).join('')}</div>`;
    const ol = items => `<ol class="a-steps">${items.map(i => `<li>${i}</li>`).join('')}</ol>`;
    const isNum = x => typeof x === 'number' || /^[sd.,-–/×+±~()%°≤≥:mkgh·]*$/.test(String(x).replace(/<[^>]*>/g, '').replace(/mm|kg·cm|kg|°/g, ''));
    const tbl = (head, rows, cls) => `<div class="a-tw"><table class="a-t${cls ? ' ' + cls : ''}"><tr>${head.map((h, i) => `<th${i === 0 ? ' class="l"' : ''}>${h}</th>`).join('')}</tr>${rows.map(r => `<tr>${r.map((x, i) => `<td${(i === 0 || !isNum(x)) ? ' class="l"' : ''}>${x}</td>`).join('')}</tr>`).join('')}</table></div>`;
    let h = STYLE;
    h += `<div class="asm">`;

    /* ================= 1단계 : 형상 ================= */
    h += `<h2 class="a-h2"><span class="a-stage">1단계</span> 형상 — Fusion 360 모델링 순서 정리</h2>`;
    h += `<p class="a-note">아래 순서대로 위쪽 문서의 그림을 열어 놓고 Fusion에서 모델링하세요. 앞 단계의 결과(위치·크기)가 다음 단계의 기준이 되도록 순서를 잡았습니다. 숫자는 지금 입력값(날개폭 ${c(b)} mm, VTOL ${c(D.I.mVtol)} kg) 기준이며 입력을 바꾸면 같이 바뀝니다.</p>`;
    const s1 = [
      ['s0', '0-1 절', '입력값·핵심 수치·검증표 확인', `빨간 “불량” 항목이 없어야 시작. 날개 면적 ${c(f(W.Sdm2, 1))} dm², AR ${c(f(W.AR, 2))}, 정안정 여유 ${c(f(100 * A.SM, 1))} %`],
      ['s1', '1-1 절', '전체 3면도로 형상 익히기', `전체 길이 ${c(D.overall.len)}, 높이 ${c(f(D.overall.height))}, CG x ${c(A.xCG)}`],
      ['s6', '1-2 절', '사용자 매개변수 등록 + 익형 CSV 받기', `매개변수 표를 그대로 입력, CSV 7개 저장 (뿌리·접합·스파끝·끝·수평판·핀 2)`],
      ['s2', '1-3 절', '동체 (포드)', `길이 ${c(F.L)}, 폭 ${c(F.W)}, 높이 ${c(F.H)}, 새들 z ${c(F.zSad)}. 단면 ${F.st.length - 1}개 → 로프트 → 셸 ${c(R.tF)}`],
      ['s3', '1-4 절', '주익 (중앙날개 + 외측 패널)', `시위 ${c(W.cr)} → ${c(W.ct)}, 스파 x ${c(f(W.xTube))}, 설치각 ${W.inc0}° → ${W.incTip}°, 상반각 ${W.dih}°`],
      ['s5', '1-5 · 1-5b 절', '붐 · 붐 리브(노드블록) · 모터 마운트', `붐 ${tubeTxt(B.tube)} 길이 ${c(B.L)}, 리브 ${c(S.wBlk)}×${c(S.lBlk)}, 모터 x ${c(L.xf)} / ${c(L.xr)}`],
      ['s4', '1-6 절', '꼬리 (' + (Q.isPi ? '∩' : 'U') + ')', `수평판 ${T.afS} ${c(T.bs)}×${c(T.ch)}, 핀 높이 ${c(T.hf)}, 조인트블록 ${c(T.jointL)}`],
      ['g1-gear', '1-7 절', '랜딩기어', F.gear.type === 'arch' ? `아치 2개 x ${c(F.gear.x1)} / ${c(F.gear.x2)}, 발 간격 ${c(F.gear.track)}` : `붐 다리 4개 ${tubeTxt(F.gear.legs.tube)} 길이 ${c(F.gear.legs.h)}`],
      ['g1-clr', '1-8 절', '간섭 검사 (프롭 원판 바디)', `푸셔↔리프트 디스크 ${c(f(D.clr.pushDisk, 1))}, 뒤 디스크↔핀 ${c(f(D.clr.rearDiskFin, 1))}, 푸셔 지면 ${c(f(D.clr.pushGround, 1))} mm`],
      ['sP', '3-0 절', '출력용 분할 · 3MF 내보내기', `분할 조각 ${c(R.nParts)}개, 조각 최대 높이 ${c(R.Zu)}`],
      ['s8', '4-A 절', '무게 예산·배터리 위치 확인', `추정 VTOL ${c(f(p.mVest, 2))} kg, 배터리 중심 x ${c(f(p.xBat))}`]
    ];
    h += flowSvg(s1);
    h += tbl(['순서', '볼 절 (누르면 이동)', '모델링 작업', '끝났을 때 확인할 숫자'], s1.map((r, i) => [`<b>${i + 1}</b>`, `<a href="#${r[0]}" data-render="${r[1].split(' ')[0]}">${r[1]}</a>`, r[2], r[3]]), 'a-left');
    h += `<div class="a-box"><b>Fusion 컴포넌트 구조 (이 이름으로 만들면 3단계 표와 바로 맞습니다)</b><pre class="a-pre">Quadplane (최상위)
├─ Fuselage   ─ 외피 · 링프레임 · 배터리트레이 · 방화벽 · 날개 너트블록${F.gear.type === 'arch' ? ' · 기어 하드포인트' : ''}
├─ Wing_C     ─ 중앙날개 (조각 ${R.cuts.C.n}) · 붐 리브 R/L
├─ Wing_OR / Wing_OL ─ 외측 패널 (조각 ${R.cuts.O.n}) · 보조익 (조각 ${R.cuts.A.n}) · 서보 포켓
├─ Boom_R / Boom_L   ─ 붐 튜브 · 모터 마운트 ×2 · 조인트블록
├─ Tail       ─ 수평판 (조각 ${R.cuts.S.n}) · 승강타 · 핀 R/L · 방향타 R/L
├─ Gear       ─ ${F.gear.type === 'arch' ? '아치 ×2' : '다리 ×4'}
└─ Jigs       ─ 3단계의 크래들·기준대·V블록 (출력용)</pre></div>`;
    h += chk([`Fusion 검사 → 측정: 날개 끝~끝 ${c(b)} ±1, 동체 길이 ${c(F.L)} ±1, 붐 중심 간격 ${c(W.bc)} ±0.5`,
      `검사 → 간섭: 프롭 원판(두께 1 mm 바디)과 다른 바디 겹침 없음`,
      `검사 → 질량 특성(재료 밀도 무시)으로 날개 면적 대신 평면도 스케치 면적 = ${c(f(W.Sdm2 * 1e4))} mm² ±1 %`,
      `모든 구멍: 튜브 슬리브 = 외경 + 0.3, 블록 소켓 = 외경 + 0.2`]);

    /* ================= 3단계 : 출력·조립 ================= */
    h += `<h2 class="a-h2"><span class="a-stage">3단계</span> 출력 · 조립</h2>`;
    const asmH = STEPS_H.reduce((s, q) => [s[0] + q[0], s[1] + q[1]], [0, 0]);
    h += `<div class="a-cards">
      <div class="a-card"><div class="k">출력 부품</div><div class="v">${R.nParts}개</div><div class="s">+ 지그 약 ${Q.jigG} g (PLA)</div></div>
      <div class="a-card"><div class="k">출력 시간 (프린터 1대)</div><div class="v">${f(Q.printH)} h</div><div class="s">하루 16 h 가동 시 약 ${f(Math.ceil(Q.printH / 16))}일</div></div>
      <div class="a-card"><div class="k">손 작업 시간</div><div class="v">${asmH[0]}~${asmH[1]} h</div><div class="s">에폭시 경화 대기 별도 (약 ${STEPS_H.filter(q => q[2]).length}회 × 24 h)</div></div>
      <div class="a-card"><div class="k">카본 부품</div><div class="v">${Q.cut.reduce((s, q) => s + q.q, 0)}개</div><div class="s">${f(R.mCarbon)} g</div></div>
      <div class="a-card"><div class="k">M3 열압입 인서트</div><div class="v">${Q.insTotal}개</div><div class="s">예비 포함 ${up10(Q.insTotal * 1.3)}개 구매</div></div></div>`;

    /* ---- 3-1 출력 순서 ---- */
    h += `<h3 class="a-h3">3-1. 출력 순서와 부품별 설정</h3>`;
    const warn = [];
    const mats = R.parts.map(q => q.mat);
    if (mats.includes('PACF') && !PR.hard) warn.push(`프린터(${PR.name})에 경화강 노즐이 없습니다 → PA-CF 부품(붐 리브·방화벽)은 경화강 노즐로 바꾸거나 PETG-CF 대신 <b>PETG 100 % 채움</b>으로 출력하고 붐 리브 벽을 +1 mm 두껍게.`);
    if ((mats.includes('PACF') || mats.includes('ASA')) && !PR.enc) warn.push(`프린터(${PR.name})가 밀폐형이 아닙니다 → ASA·PA-CF는 휘기 쉬우니 종이상자 덮개 + 브림 8 mm, 또는 ASA 대신 PETG.`);
    R.chk.filter(q => q.st !== 'g').forEach(q => warn.push(`${q.name}: ${q.val} — ${q.rule}`));
    if (warn.length) h += `<div class="a-warn"><b>출력 전 주의</b><ul>${warn.map(w => `<li>${w}</li>`).join('')}</ul></div>`;
    const ph = Q.ph, wing = ph('wing');
    const phases = [
      ['P0', '시험 조각', 'PETG + LW-PLA', '튜브 끼움 링 게이지 ' + new Set([S.centre.D, S.outer.D, S.rearRod, B.OD, T.stabRod, T.finRod]).size + '종 (Ø' + [...new Set([S.centre.D, S.outer.D, S.rearRod, B.OD, T.stabRod, T.finRod])].sort((a, b) => a - b).join(' / Ø') + ', 각 +0.2/+0.3/+0.4) · 외측 패널 끝 조각 1개 · M3 인서트 시험 블록', 2, '공차 결정 → CAD 구멍 지름 확정'],
      ['P1', '지그', 'PLA', `중앙 크래들 ×3 · 외측 크래들 3종 ×2 · 동체 받침 ×2 · 붐 V블록 ×4 · 상반각 쐐기 · 3° 모터 쐐기`, Math.round(Q.jigG / 25), '조립 전에 미리'],
      ['P2', '구조 블록', 'PA-CF / ASA / PETG', `붐 리브 ×2 · 조인트블록 ×2 · 방화벽 · 모터 마운트 ×${ph('lmt').q} · 동체 내부 프레임 ×${ph('fin2').q}`, ph('node').h + ph('fj').h + ph('fw').h + ph('lmt').h + ph('fin2').h, '카본과 맞춰 보며 조립의 기준이 됨'],
      ['P3', '중앙날개', 'LW-PLA', `${R.cuts.C.n}조각 (분할 y = ${R.cuts.C.cuts.join(', ') || '–'})`, wing.h * Q.shC, '붐 리브와 맞춤 확인'],
      ['P4', '외측 패널 + 보조익', 'LW-PLA', `패널 ${R.cuts.O.n}조각 ×2 · 보조익 ${R.cuts.A.n}조각 ×2`, wing.h * (1 - Q.shC), '첫 조각 무게를 예상과 비교'],
      ['P5', '동체', 'LW-PLA', `${R.cuts.F.n}조각 (분할 x = ${R.cuts.F.cuts.join(', ')})`, ph('fus').h, '칼라 겹침 맞춤 확인'],
      ['P6', '꼬리', 'LW-PLA', `수평판 ${R.cuts.S.n}조각 · 승강타 · 핀 ×2 · 방향타 ×2`, ph('stab').h + ph('fin').h, '브림 8 mm (넘어짐 방지)'],
      ['P7', '기타', 'PETG', '서보 커버 · 혼 · GPS 마스트 · 해치 탭', ph('misc').h, '–']
    ];
    h += tbl(['순서', '묶음', '재료', '부품', '시간 h', '메모'], phases.map(r => [`<b>${r[0]}</b>`, r[1], r[2], r[3], f(r[4], 1), r[5]]));
    const SET = {
      LW: `노즐 0.4 · 230~245 °C · 유량 50~58 % (벽 두께를 캘리퍼로 ${R.tW} mm에 맞춤) · 벽 1줄 (동체 2줄 = ${R.tF}) · 채움 0 % · 상하 0층 · 팬 0~30 % · 베드 55 °C · 레이어 0.25 · 솔기 = TE`,
      PETG: '240 °C · 베드 80 °C · 벽 4 · 상하 5층 · 채움 40 % 자이로이드 · 팬 30 %',
      ASA: '255 °C · 베드 100 °C · 밀폐 · 팬 0~20 % · 벽 4 · 채움 40 % · 브림 5 mm',
      PACF: '80 °C 8 h 건조 → 280~300 °C · 경화강 노즐 · 밀폐 · 벽 5 · 상하 6 · 채움 50 % 자이로이드',
      PCF: '250 °C · 경화강 노즐 · 벽 5 · 상하 6층 · 채움 50 % 자이로이드',
      PLA: '210 °C · 벽 3 · 채움 20 % 자이로이드'
    };
    const MATN = { LW: 'LW-PLA', PETG: 'PETG', ASA: 'ASA', PACF: 'PA-CF', PCF: 'PETG-CF', PLA: 'PLA' };
    const POST = {
      wing: `실밥을 칼로 정리 → 끝면을 유리판 위 #240 사포로 평탄화 → 스파 구멍에 튜브를 돌려 넣어 확인 → 무게 기록 (전체 예상 ${wing.g} g)`,
      fus: '칼라(겹침 턱) 끼움 확인, 해치 칼선 홈이 살아 있는지 확인, 무게 기록',
      stab: '세워 출력 후 넘어짐 흔적(층 밀림) 검사, 끝면 평탄화', fin: '뿌리면 평탄화, 스파 구멍 Ø' + f(T.finRod + 0.2, 1) + ' 드릴로 정리',
      fin2: 'M3 인서트 열압입 (인두 230 °C), 날개 너트블록 M' + (Q.wingBolt.includes('M5') ? 5 : 4) + ' 너트 매립',
      node: `소켓 Ø${f(S.centre.D + 0.2, 1)} / Ø${f(S.outer.D + 0.2, 1)} / Ø${f(S.rearRod + 0.2, 1)} 드릴로 리밍, 붐 클램프 Ø${f(B.OD + 0.2, 1)}, 인서트 280 °C. 출력 직후 PA-CF는 너무 건조해 깨지기 쉬움 → 하루 실내 보관 후 조립`,
      lmt: `3° 쐐기로 모터판 기울기 확인 (모터 외경 ${L.motorD} 기준 높이차 ${f(L.motorD * Math.tan(3 * DEGR), 1)} mm), 인서트 2개씩`,
      fj: `붐 슬리브 Ø${f(B.OD + 0.2, 1)} 리밍, 핀 스파 소켓 Ø${f(T.finRod + 0.2, 1)} 깊이 ${X.sockF}`,
      fw: '모터 볼트 패턴 드릴 (모터 동봉 십자판 기준), 인서트 4', misc: '–'
    };
    const usedM = [...new Set(R.parts.map(q => q.mat))];
    h += tbl(['재료', '슬라이서 설정 (이 재료의 모든 부품 공통)'], usedM.map(k => [`<b>${MATN[k] || k}</b>`, SET[k] || '–']).concat([['<b>PLA (지그)</b>', SET.PLA]]));
    h += tbl(['부품', '수량', '재료', '출력 방향', '후가공', '무게 g', '시간 h'],
      R.parts.map(q => [q.n, q.q, MATN[q.mat] || q.mat, q.how, POST[q.k] || '–', q.g, f(q.h, 1)]), 'a-small');
    h += `<p class="a-note">재료별 합계: ${Object.entries(R.byMat).map(([k, m]) => `${MATN[k] || k} 출력물 ${m.g} g / 구매 ${m.buy} g / ${m.h} h`).join(' · ')}. 지그는 PLA ${Q.jigG} g (${SET.PLA}).</p>`;

    /* ---- 3-2 접착 ---- */
    h += `<h3 class="a-h3">3-2. 접착제 고르기 (에폭시 vs CA)</h3>`;
    h += tbl(['붙이는 곳', '접착제', '표면 준비', '경화', '주의'], [
      ['카본 튜브 ↔ LW-PLA 날개 슬리브', '<b>30분 에폭시</b> (얇게)', '튜브 #240 사포 → IPA 닦기', '24 h', '튜브에 바르고 돌리면서 밀어 넣기. 슬리브 벽이 1줄이라 과하면 무거워짐'],
      ['LW-PLA 조각 끝면 ↔ 끝면', '<b>중점도 CA</b> + 촉진제 소량', '유리판 #240 평탄화', '즉시', '촉진제는 반대 면에만 살짝. 위치 조정이 필요하면 5분 에폭시'],
      ['카본 ↔ PA-CF/ASA 붐 리브·조인트블록', '<b>30분 에폭시</b> + M3 볼트', '소켓 안 #120 사포, 튜브 #240', '24 h', 'CA는 나일론(PA)·매끈한 카본에 잘 안 붙음 → 금지'],
      ['붐 리브 ↔ 날개 포켓', '30분 에폭시 + 미세풍선(마이크로벌룬)', '포켓 #240', '24 h', '틈 메움 겸용, 무게 절약'],
      ['PETG 프레임·트레이 ↔ 동체 외피', '중점도 CA 또는 5분 에폭시', '#240', '즉시 / 15분', '배터리 트레이는 5분 에폭시 (충격)'],
      ['방화벽 ↔ 꼬리콘', '<b>볼트만</b> (M3 ×4)', '–', '–', '모터 교체를 위해 접착하지 않음'],
      ['혼 ↔ 조종면', '5분 에폭시', '슬롯 #240', '15분', 'LW-PLA는 얇으니 혼 반대편에 1 mm 받침판'],
      ['힌지', '힌지 테이프 (위+아래) 또는 Ø1.5 핀', '–', '–', '얇은 CA가 힌지 틈으로 스며들지 않게 주의'],
      ['서보 ↔ 포켓', '나사 + 핫글루 한 점', '–', '–', '서보 케이스에 CA 금지 (교체 불가)']
    ]);
    h += `<p class="a-note">공통: 에폭시는 20 °C 이상에서 경화 (겨울엔 히터 옆). 접착 전 반드시 <b>마른 상태로 끼워 맞춘 뒤</b> 붙입니다. CA 연기는 투명 부품을 하얗게 만들므로 환기.</p>`;

    /* ---- 3-3 스파·붐 삽입 ---- */
    h += `<h3 class="a-h3">3-3. 스파 · 붐 끼우는 순서</h3>`;
    h += sparSvg(D, Q);
    h += `<p class="a-cap">오른쪽 반날개 평면도 (x = 코에서 뒤쪽, 위 = 동체 중심선 y=0). 주황 = 에폭시 접착 구간, 빨간 빗금 = <b>접착 금지</b> (외측 패널을 뽑을 수 있게). 붐 리브 안에서 중앙 스파 끝과 외측 스파 끝 사이 틈 ${c(f(Q.sockGap, 1))} mm.</p>`;
    h += tbl(['순서', '부품', '어디에', '깊이 / 위치', '고정'], [
      ['①', `중앙 주스파 ${tubeTxt(S.centre)} L ${S.LenC}`, '중앙날개 조각 전체를 관통', `양 끝이 붐 리브 소켓에 ${S.insC} mm (스파 끝 y = ±${f(Q.cEndC)})`, '날개 안: 에폭시 · 소켓: 에폭시'],
      ['②', `뒤 스파 봉 Ø${S.rearRod} L ${Q.rearC}`, '중앙날개 60 % 시위', `양 끝 ${Q.insR} mm 소켓`, '에폭시'],
      ['③', '붐 리브 R/L', `중앙날개 포켓 (y ${f(W.yb - S.wBlk / 2)} ~ ${f(W.yb)})`, `중심 y ±${W.yb}, x ${S.xBlk0} ~ ${S.xBlk1}`, '에폭시 + 미세풍선'],
      ['④', `외측 주스파 ${tubeTxt(S.outer)} L ${S.LenO}`, '외측 패널 조각 전체', `안쪽 ${S.insO} mm 가 패널 밖으로 나옴 (y ${f(Q.oStart)} → ${f(S.yEnd)})`, '패널 안: 에폭시 · 소켓 구간: <b>접착 금지</b>, M3 볼트 1'],
      ['⑤', `외측 뒤 봉 Ø${S.rearRod} L ${Q.rearO}`, '외측 패널 60 % 시위', `안쪽 ${Q.insR} mm 가 나옴`, '패널 안: 에폭시 · 소켓: 접착 금지 (설치각 키 역할)'],
      ['⑥', `붐 ${tubeTxt(B.tube)} L ${B.L}`, '붐 리브 아래 클램프 2개 (x ' + f(W.xTube) + ', ' + f(W.xRear) + ')', `붐 앞끝 x ${B.x0}, 뒤끝 x ${B.x1}`, `M3 ${X.nBoltClamp}개 × 2 클램프, 정렬 후 에폭시`],
      ['⑦', '조인트블록 + 핀', '붐 뒤끝', `슬리브 ${T.jointL} mm, 블록 뒤끝 = 붐 뒤끝 x ${f(T.xFinTE)}`, 'M3 ×2 + 에폭시'],
      ['⑧', `수평꼬리 스파 ${tubeTxt(T.stabSp)} L ${Q.stabSparL}`, `수평판 x ${f(T.xStabRod)}`, `양 끝 핀 코너블록 ${X.sockS} mm`, '에폭시']
    ]);

    /* ---- 3-4 지그 ---- */
    h += `<h3 class="a-h3">3-4. 정렬 지그 (설치각 · 비틀림 · 상반각 · 붐 평행)</h3>`;
    h += `<p class="a-note">지그는 PLA로 출력하는 <b>두께 ${Q.cradleT} mm 판</b>입니다. 윗변이 날개 아랫면 모양 그대로라서 날개를 올리기만 하면 설치각과 비틀림이 맞습니다. 바닥은 평평한 작업대(평탄도 ±0.5 mm)에 양면테이프로 붙이고, <b>작업대에 주스파 기준선 한 줄</b>을 긋고 모든 크래들의 “스파 표시”를 그 선에 맞춥니다.</p>`;
    h += cradleSvg(D, Q);
    const fr = Q.cradO[0].pts.map(q => q.fr);
    h += tbl(['시위 위치'].concat(fr.map(x => f(100 * x) + '%')), [
      ['외측 ① y ' + Q.cradO[0].y + ' : 스파선에서 x'].concat(Q.cradO[0].pts.map(q => f(q.dx))),
      ['　높이 h'].concat(Q.cradO[0].pts.map(q => f(q.h, 1))),
      ['외측 ② y ' + Q.cradO[1].y + ' : x'].concat(Q.cradO[1].pts.map(q => f(q.dx))),
      ['　높이 h'].concat(Q.cradO[1].pts.map(q => f(q.h, 1))),
      ['외측 ③ y ' + Q.cradO[2].y + ' : x'].concat(Q.cradO[2].pts.map(q => f(q.dx))),
      ['　높이 h'].concat(Q.cradO[2].pts.map(q => f(q.h, 1)))
    ], 'a-small');
    h += tbl(['시위 위치'].concat(Q.cradC.pts.map(q => f(100 * q.fr) + '%')), [
      ['중앙 (y 0, ±' + Q.yCc[1] + ') : x'].concat(Q.cradC.pts.map(q => f(q.dx))),
      ['　높이 h'].concat(Q.cradC.pts.map(q => f(q.h, 1)))
    ], 'a-small');
    h += `<p class="a-note">Fusion: 각 크래들 = XZ 평면 스케치에서 위 표의 (x, h) 점을 <b>맞춤점 스플라인</b>으로 잇고, 양 끝을 바닥(h=0)까지 수직선으로 내려 닫은 뒤 ${Q.cradleT} mm 돌출. 바닥 쪽에 스파 기준선 맞춤용 V홈 표시(x = 0). 외측 크래들은 75 % 앞에서 끝나서 보조익이 걸리지 않습니다. 왼쪽 패널도 같은 크래들을 씁니다 (시위 방향 단면은 좌우 같음).</p>`;
    h += jigSvg(D, Q);
    h += `<p class="a-cap">마스터 조립 기준대 (측면). 작업대 = 동체 기준선(z=0) 아래 ${c(-Q.Z0)} mm. 동체 받침 2개가 기준선을 작업대와 평행하게 만들고, 그 위에서 모든 높이를 자로 잽니다.</p>`;
    h += tbl(['재는 곳 (작업대에서 높이)', '목표 mm', '허용', '이 값이 맞으면'], [
      ['동체 받침 A (x ' + Q.stands[0].x + ') / B (x ' + Q.stands[1].x + ') 블록 높이', f(Q.stands[0].h, 1) + ' / ' + f(Q.stands[1].h, 1), '±0.3', '동체 기준선이 수평'],
      ['주익 뿌리 LE (x ' + f(Q.hgt.xRootLE) + ') / TE (x ' + f(Q.hgt.xRootTE) + ')', f(Q.hgt.rootLE, 1) + ' / ' + f(Q.hgt.rootTE, 1), '±0.5', '뿌리 설치각 ' + f(Q.incRoot, 1) + '° (목표 ' + W.inc0 + '°)'],
      ['날개 끝 LE (x ' + f(Q.hgt.xTipLE) + ') / TE (x ' + f(Q.hgt.xTipTE) + ')', f(Q.hgt.tipLE, 1) + ' / ' + f(Q.hgt.tipTE, 1), '±1, 좌우 차 ≤ 2', '끝 설치각 ' + f(Q.incTip, 1) + '° + 상반각 ' + W.dih + '°'],
      ['붐 아랫면 (V블록 x ' + Q.xVb.join(', ') + ')', f(Q.hgt.boomBot, 1), '±0.5', '붐이 기준선과 평행, 좌우 같은 높이'],
      ['수평판 LE / TE (x ' + f(T.xs) + ' / ' + f(T.xs + T.ch) + ', 시위선)', f(Q.hgt.stab, 1) + ' / ' + f(Q.hgt.stab, 1), '±0.5', '수평판 설치각 0° (주익과 차 ' + W.inc0 + '°)'],
      [Q.isPi ? '핀 꼭대기 (수평판 아랫면)' : '핀 꼭대기', f(Q.hgt.finTop, 1), '좌우 차 ≤ 1', '핀 수직 (직각자로 확인)'],
      ['붐 중심 간격 (앞·뒤에서)', f(W.bc), '±0.5', '붐 평행'],
      ['대각선 N1(왼) ↔ N4(오), N1(오) ↔ N4(왼)', f(Q.diagNode, 1), '두 값 차 ≤ 2', '붐이 같은 길이만큼 앞뒤로 나옴 (직사각형)']
    ]);
    h += `<div class="a-box"><b>상반각 확인</b> — 중앙날개를 중앙 크래들 위에 놓고 외측 패널을 꽂았을 때, 날개 끝(y ${f(b / 2 - 20)})의 주스파 바로 아래 하면이 작업대에서 <b>${f(Q.tipLowSpar, 1)} mm</b> (뿌리 같은 위치 ${f(Q.rootLowSpar, 1)} mm, 상반각만의 상승 ${f(Q.dzTip, 1)} mm). 좌우 차 ≤ 2 mm.
      간단 게이지: 길이 ${Q.wedge.L} mm, 한쪽 끝 높이 ${f(Q.wedge.rise, 1)} mm 쐐기 (= ${W.dih}°) 를 외측 패널 아랫면 스파 위치에 대고 수평계가 0°이면 정상.
      <br><b>리프트 모터 3° 쐐기</b> — 길이 ${L.motorD} mm, 높이차 ${f(L.motorD * Math.tan(3 * DEGR), 1)} mm. 모터판 위에 올려 수평계 0°이면 바깥쪽 3° 기울기 맞음.</div>`;

    /* ---- 3-5 서보 ---- */
    h += `<h3 class="a-h3">3-5. 서보 설치</h3>`;
    h += servoSvg(D, Q);
    h += `<p class="a-cap">평면도 (오른쪽 반). 초록 사각형 = 서보 위치, 보라 점선 = 연장선 경로 (날개 안 → 붐 리브 → 붐 안 → 핀).</p>`;
    h += tbl(['서보', '수량', '위치 (x, y, z)', '필요 토크', '연장선 길이', '푸시로드'], [
      ['보조익', 2, `${f(Q.xSvA)}, ±${f(W.ail.ym)}, 날개 아랫면 포켓`, f(p.tqAil * 2, 2) + ' kg·cm', Q.lead.ail + ' mm', `Ø${Q.wire} 피아노선 약 ${Q.rod.ail} mm`],
      ['승강타', 1, `${f(Q.xSvT)}, +${W.yb} (오른쪽 핀), z ${f(Q.zSvE)}`, f(p.tqEle * 2, 2) + ' kg·cm', Q.lead.ele + ' mm', `Ø${Q.wire} 약 ${Q.rod.ele} mm`],
      ['방향타', 2, `${f(Q.xSvT)}, ±${W.yb} (각 핀), z ${f(Q.zSvR)}`, f(p.tqRud * 2, 2) + ' kg·cm', Q.lead.rud + ' mm', `Ø${Q.wire} 약 ${Q.rod.rud} mm`]
    ]);
    h += `<p class="a-note">서보 등급: <b>${p.servoG} g급, ${f(p.servoNeed, 2)} kg·cm 이상 메탈기어 디지털</b> (안전계수 2 포함). 연장선은 50 mm 단위로 올림, 날개를 동체에서 뗄 수 있게 날개 뿌리에서 커넥터(JST-SM 또는 MPX 6핀)로 한 번 끊습니다.</p>`;
    h += ol([
      `서보를 서보 테스터(또는 FC 연결 후 중립 출력 1500 µs)로 <b>중립</b>에 놓고 나서 서보 암을 끼웁니다. 암은 푸시로드와 직각이 되게.`,
      `보조익 서보: 날개 아랫면 포켓에 넣고 나사 2개 + 핫글루 한 점. 서보 암은 아래로 나오게, 커버를 덮고 M2 나사.`,
      `연장선은 미리 넣어 둔 <b>당김 실(나일론 실)</b>로 날개 안 → 붐 리브 구멍 → (꼬리 서보는 붐 안) 순서로 당겨 넣습니다. 붐 안 선은 끝을 테이프로 감싸 덜그럭거리지 않게.`,
      `꼬리 서보는 핀 안 포켓. 방향타 2개는 Y 케이블로 묶거나 FC 출력 2개를 따로 씁니다 (따로 쓰면 각자 중립 조정 가능, 권장).`,
      `서보 선 커넥터에 열수축 튜브 또는 안전 클립 (진동으로 빠짐 방지).`
    ]);
    h += chk([`모든 서보가 중립일 때 조종면이 중립 (TE 정렬 ±0.5 mm)`, `서보를 끝까지 움직여도 조종면·혼이 걸리지 않음 (서보 웅 소리 없음)`, `연장선이 스파·붐 클램프 볼트에 눌리지 않음`]);

    /* ---- 3-6 혼·링키지·타각 ---- */
    h += `<h3 class="a-h3">3-6. 컨트롤 혼 · 링키지 · 타각</h3>`;
    h += throwSvg(D, Q);
    h += tbl(['조종면', '면 시위 (힌지→TE)', '작은 타각 (평소)', '큰 타각 (최대)', 'TE에서 mm (작은 / 큰)', '혼 높이 (서보 암 ' + Q.arm + ' mm)', '메모'],
      Q.surf.map(s => [s.n, f(s.c, 1) + ' mm', '±' + s.lo + '°', s.dn < 1 ? `위 ${s.hi}° / 아래 ${f(s.hi * s.dn)}°` : '±' + s.hi + '°', `${f(s.mmLo, 1)} / ${f(s.mmHi, 1)}${s.dn < 1 ? ' (아래 ' + f(s.mmDn, 1) + ')' : ''}`, f(s.horn, 1) + ' mm', s.note]));
    h += `<p class="a-note">혼 높이 = 힌지선에서 혼 구멍까지. 서보 암 ${Q.arm} mm가 ±40° 돌 때 큰 타각이 나오도록 계산했습니다 (서보 분해능을 다 씀). 타각은 <b>조종면 안쪽 끝(시위가 가장 긴 곳)의 TE</b>에서 자로 잽니다. ArduPilot에서는 SERVOn_MIN/MAX/TRIM 으로 큰 타각을 맞추고, 작은 타각은 송신기 듀얼레이트로.</p>`;
    h += ol([
      `혼은 PETG 출력 (두께 2 mm) 또는 기성 나일론 혼. 혼 구멍이 <b>힌지선 바로 위</b>에 오게 (앞뒤로 어긋나면 위·아래 타각이 달라짐).`,
      `푸시로드: Ø${Q.wire} 피아노선. 서보 쪽은 Z벤드, 혼 쪽은 금속 클레비스 + 실리콘 링. 길이는 서보·조종면 둘 다 중립에서 맞춤.`,
      `보조익 차동: 서보 암을 중립에서 <b>앞쪽으로 약 15°</b> 기울여 끼우거나 FC에서 차동 설정 (위 100 % / 아래 70 %).`,
      `큰 타각에서 서보 전류를 확인 (웅 소리 = 끝에서 걸림) → SERVOn_MIN/MAX를 조금 줄임.`,
      `조종 방향 확인: 스틱 오른쪽 → 오른쪽 보조익 위, 스틱 당김 → 승강타 위, 러더 오른쪽 → 방향타 오른쪽 (뒤에서 볼 때).`
    ]);

    /* ---- 3-7 단계별 조립 ---- */
    h += `<h3 class="a-h3">3-7. 단계별 조립 (각 단계 끝에 체크리스트)</h3>`;
    const st = F.st;
    const steps = [
      ['작업대·지그 준비', [
        `작업대: 조립용 ${Q.boardL} × ${Q.boardW} mm, 외측 패널용 ${Q.boardO} mm 이상. MDF 18 mm 또는 석고보드 (평탄도를 1 m 직선자로 확인).`,
        `작업대에 동체 중심선(x축)과 주스파 기준선(x = ${f(W.xTube)} 위치에 수직선)을 연필로 긋습니다.`,
        `P1 지그 출력물: 중앙 크래들 ×3, 외측 크래들 ①②③ ×2, 동체 받침 A/B, 붐 V블록 ×4, ${W.dih}° 쐐기, 3° 쐐기.`],
        [`직선자 아래 틈 ≤ 0.5 mm`, `크래들 바닥 V홈이 모두 스파 기준선 위`, `동체 받침 높이 A ${f(Q.stands[0].h, 1)} / B ${f(Q.stands[1].h, 1)} (캘리퍼)`]],
      ['공차 확인 · 인서트', [
        `P0 링 게이지로 각 튜브가 <b>손으로 밀어 들어가고 흔들림 없는</b> 구멍 지름을 찾아 CAD를 고칩니다 (기본: 슬리브 +0.3, 소켓 +0.2).`,
        `M3 인서트 시험 블록에 인서트를 인두로 압입 (PETG 230 °C, ASA 250 °C, PA-CF 280 °C) → 볼트 0.6 N·m 조여 빠지는지 확인.`,
        `P2 구조 블록 전부에 인서트 압입 (총 ${Q.insTotal}개).`],
        [`튜브 6종 맞춤 지름 기록`, `인서트가 기울지 않음 (볼트를 끼워 수직 확인)`, `붐 리브 클램프 Ø${f(B.OD + 0.2, 1)}에 붐이 볼트 없이 헐겁게 들어가고, 볼트 조이면 고정`]],
      ['카본 절단', [
        `아래 절단표대로 자릅니다 (다이아몬드 디스크 또는 고운 쇠톱 + 마스킹테이프 감고, <b>방진 마스크 + 물 적시며</b>).`,
        `끝을 #240으로 모따기, 접착 구간 겉면 #240 사포 → IPA.`,
        `마커로 표시: 중앙 스파 양 끝 ${S.insC} mm, 외측 스파 안쪽 ${S.insO} mm, 붐 위 N1~N5 위치.`],
        [`길이 ±1 mm`, `끝면 갈라짐 없음`, `외측 스파·외측 뒤 봉의 소켓 구간에는 사포질 하지 않음 (헐거워짐)`]],
      ['중앙날개', [
        `중앙 크래들 3개를 y = 0, ±${Q.yCc[1]} 에 붙입니다.`,
        `조각 ${R.cuts.C.n}개를 중앙 스파·뒤 봉 위에 <b>마른 상태로</b> 끼워 크래들 위에 놓고 TE 직선·틈을 확인.`,
        `가운데 조각부터: 스파 통과부에 30분 에폭시, 끝면에 중점도 CA → 다음 조각. 크래들에 테이프로 눌러 둔 채 24 h 경화.`],
        [`폭 ${W.bc} ±1 (붐 리브 포켓 포함)`, `모든 크래들에서 하면이 뜨지 않음 (종이 한 장이 안 들어감)`, `스파 양 끝이 같은 길이로 튀어나옴 (${f(W.yb - S.wBlk / 2)} 위치 기준 ${f(Q.cEndC - (W.yb - S.wBlk / 2))} mm)`, `무게 기록`]],
      ['붐 리브 장착', [
        `붐 리브를 스파 끝·뒤 봉 끝에 마른 상태로 끼우고 포켓에 앉힙니다.`,
        `붐 클램프 2개 아랫면이 작업대와 평행한지 (양쪽 리브가 같은 높이) 확인 → 30분 에폭시 + 미세풍선.`,
        `외측 소켓 방향이 위로 ${W.dih}° 인지 외측 스파를 꽂아 쐐기 게이지로 확인한 뒤 경화.`],
        [`두 리브 바깥면 사이 ${f(W.bc + S.wBlk)} ±1`, `클램프 구멍 중심 간격 ${W.bc} ±0.5`, `외측 스파가 소켓에 끝까지 (${S.insO} mm) 들어감`]],
      ['외측 패널 ×2', [
        `외측 크래들 ①②③을 y ${Q.cradO.map(q => q.y - W.yb).join(' / ')} (패널 뿌리에서 거리) 위치에 붙입니다.`,
        `외측 스파·뒤 봉을 패널 조각에 꿰고 크래들 위에서 마른 맞춤 → 에폭시·CA (소켓 구간 ${S.insO} / ${Q.insR} mm 에는 바셀린 바르고 접착 금지).`,
        `경화 후 중앙날개에 꽂아 상반각 확인 → 소켓 안쪽 25 % 위치에 M3 볼트 구멍을 붐 리브와 함께 Ø2.5 드릴 → 인서트.`,
        `보조익을 칼선에서 떼어 힌지 (테이프 위·아래), 토크봉 Ø2.`],
        [`비틀림: 크래들 3개 모두 뜨는 곳 없음`, `날개 끝 스파 아래 하면 높이 ${f(Q.tipLowSpar, 1)} mm (좌우 차 ≤ 2)`, `패널을 손으로 뽑고 꽂을 수 있음, 볼트로 고정 시 흔들림 없음`, `좌·우 패널 무게 차 ≤ 5 %`]],
      ['동체', [
        `코 → 꼬리 순으로 칼라에 맞춰 조각 ${R.cuts.F.n}개 접착 (분할 x ${R.cuts.F.cuts.join(', ')}). 동체 받침 위에서 윗면 새들(z ${F.zSad})이 일직선인지 직선자로 확인.`,
        `링 프레임 · 배터리 트레이 (베이 x ${F.bay.x1} ~ ${F.bay.x2}) · 날개 너트블록 (x ${F.bolts.map(q => q[0]).join(', ')}, y ±${F.bolts[0][1]})${F.gear.type === 'arch' ? ` · 기어 하드포인트 (x ${F.gear.x1}, ${F.gear.x2})` : ''} 접착.`,
        `방화벽 (두께 ${X.tFw}) 을 꼬리콘에 끼우고 M3 ×4. 해치를 칼선 따라 잘라내고 자석 Ø6×3 4개 + 앞쪽 탭.`],
        [`동체 길이 ${F.L} ±2`, `새들 직선 (틈 ≤ 0.5)`, `해치가 저절로 열리지 않음 (뒤집어 흔들어 봄)`, `무게 기록`]],
      ['날개-동체 결합', [
        `동체를 마스터 기준대 받침 A/B 위에 올리고 중앙날개를 새들에 얹습니다.`,
        `날개 볼트 구멍을 동체 너트블록 구멍에 맞춰 위에서 드릴 → ${Q.wingBolt} 볼트 2개 (볼트 1개 극한 하중 ${f(X.FboltWing)} N).`,
        `작업대에서 뿌리 LE / TE 높이를 재서 설치각 확인.`],
        [`뿌리 LE ${f(Q.hgt.rootLE, 1)} / TE ${f(Q.hgt.rootTE, 1)} mm (±0.5)`, `날개 중심선 = 동체 중심선 (LE에서 좌우 끝까지 거리 차 ≤ 2)`, `볼트를 풀고 다시 조여도 같은 위치`]],
      ['붐 결합', [
        `붐 V블록 4개를 x ${Q.xVb.join(', ')}, y ±${W.yb} 에 놓고 (V블록 윗면 = 붐 아랫면 ${f(Q.hgt.boomBot, 1)} mm).`,
        `붐을 리브 클램프에 끼우고 앞끝을 x ${B.x0} 에 맞춤 (붐 표시 N1 = x ${L.xf}).`,
        `대각선 두 개를 줄자로 재서 맞춘 뒤 클램프 볼트 조임 → 클램프 틈에 30분 에폭시.`],
        [`붐 간격 앞·뒤 모두 ${W.bc} ±0.5`, `대각선 ${f(Q.diagNode)} (차 ≤ 2)`, `붐 아랫면 높이 앞·뒤·좌·우 ${f(Q.hgt.boomBot, 1)} ±0.5`]],
      ['꼬리', [
        `핀을 조인트블록 칼라에 에폭시, 핀 스파 ${tubeTxt(T.finSp)} L ${Q.finSparL} 을 소켓에.`,
        `조인트블록을 붐 끝에 끼워 뒤끝을 x ${f(T.xFinTE)} 에 맞추고 핀이 작업대에 <b>수직</b>인지 직각자로 확인 → M3 ×2.`,
        `수평판 조각을 꼬리 스파에 꿰어 접착 → ${Q.isPi ? '핀 꼭대기에 얹고' : '두 붐 사이 핀 아래쪽 블록에'} 스파 양 끝을 코너블록 ${X.sockS} mm 에 에폭시. LE/TE 높이를 맞춰 설치각 0°.`,
        `승강타·방향타 힌지, 토크봉.`],
        [`수평판 LE = TE = ${f(Q.hgt.stab, 1)} mm (±0.5)`, `핀 꼭대기 좌우 높이 차 ≤ 1`, `방향타 2장이 같이 중립`, `꼬리 무게 기록`]],
      ['서보 · 링키지', [`3-5, 3-6 순서대로 서보 5개, 혼, 푸시로드 설치. 타각을 표대로.`],
        [`TE 타각 mm 가 표와 ±1`, `조종 방향 맞음`, `링키지 덜그럭 없음 (TE를 손으로 흔들어 0.5 mm 이하)`]],
      ['모터 마운트 · 모터', [
        `리프트 모터 마운트를 붐 표시 N1 (x ${L.xf}), N4 (x ${L.xr}) 에 클램프. 모터판 바깥쪽 3° (3° 쐐기 + 수평계).`,
        `리프트 모터 4개 (회전 방향 표시: 오른쪽 앞 CCW, 왼쪽 뒤 CCW, 왼쪽 앞 CW, 오른쪽 뒤 CW), 푸셔 모터를 방화벽에.`,
        `프롭을 <b>배터리 없이</b> 손으로 끼워 돌려 보며 아래 간섭값을 자로 확인 → 다시 뺌 (첫 시험 전까지 프롭 장착 금지).`],
        [`모터 중심 간격 앞뒤 ${f(2 * L.d)} (±1), 좌우 ${W.bc}`, `푸셔 디스크 ↔ 리프트 디스크 여유 ≥ ${f(Math.max(0, D.clr.pushDisk - 3), 1)} mm (계산 ${f(D.clr.pushDisk, 1)})`, `뒤 리프트 디스크 ↔ 핀 LE ≥ ${f(D.clr.rearDiskFin - 3)} mm`, `뒤 리프트 디스크 ↔ 주익 TE ≥ ${f(D.clr.rearDiskTE - 3)} mm`, `프롭 끝 ↔ 동체 ≥ ${f(D.clr.diskFus - 3)} mm`]],
      ['랜딩기어', [F.gear.type === 'arch' ? `아치 2개를 하드포인트 x ${F.gear.x1}, ${F.gear.x2} 에 M3 ${X.nBoltGear}개씩. 발 간격 ${F.gear.track}, 높이 ${F.gear.h}.` : `다리 4개를 모터 마운트 아래 소켓에, 길이 ${F.gear.legs.h}, TPU 발.`],
        [`지면에 놓았을 때 푸셔 프롭 끝 지면 여유 ≥ ${f(D.clr.pushGround - 3)} mm`, `기체가 좌우로 기울지 않음 (날개 끝 높이 차 ≤ 5)`]],
      ['무게 · 무게중심 기록', [
        `전체 무게 (배터리 제외/포함)를 저울로 재서 아래 칸에 적고 예상과 비교.`,
        `배터리를 베이 x ${F.bay.x1} ~ ${F.bay.x2} 안에서 밀어 <b>CG = x ${A.xCG}</b> (코 끝에서, 30 % MAC) 에 맞춤. CG 받침은 날개 아랫면 x ${A.xCG}, y ±${f(W.yb - 30)} 두 점.`,
        `배터리 위치를 동체 안쪽에 표시 + 벨크로·스트랩.`],
        [`VTOL 무게 예상 ${f(p.mVest, 2)} kg (입력 ${D.I.mVtol}) — 차이 ±10 % 이내`, `CG x ${A.xCG} ±${f(Math.max(3, 0.02 * W.MAC))} (허용 범위 ${f(A.cgFwd)} ~ ${f(A.cgAft)})`, `좌우 균형: 기체 중심선에서 들었을 때 한쪽으로 기울지 않음`, `배선 단계로 넘어가기 전 모든 볼트 나사고정제 (중강도, 플라스틱 근처는 금지 → 나일록 너트)`]]
    ];
    steps.forEach((s, i) => {
      const hh = STEPS_H[i] || [1, 2, 0];
      h += `<div class="a-step"><div class="a-stephd"><span class="a-sn">${i + 1}</span><b>${s[0]}</b><span class="a-hrs">손 작업 ${hh[0]}~${hh[1]} h${hh[2] ? ' · 경화 24 h' : ''}</span></div>${ol(s[1])}${i === 2 ? cutTable(Q, tbl) : ''}${chk(s[2])}</div>`;
    });

    /* ---- 3-8 쇼핑리스트 ---- */
    h += `<h3 class="a-h3">3-8. 구매 목록 (구조 · 공구 · 소모품)</h3>`;
    const fil = Object.entries(R.byMat).map(([k, m]) => [`필라멘트 ${MATN[k] || k}`, `${m.buy} g → ${Math.ceil(m.buy / 1000)} kg 스풀`, k === 'LW' ? '흰색/밝은색 (검정 금지: 햇볕에 휨)' : k === 'PACF' ? '개봉 후 건조함 보관' : '']);
    fil.push(['필라멘트 PLA (지그)', `${Q.jigG} g → 1 kg 스풀`, '아무 색']);
    h += `<div class="a-grid2"><div>`;
    h += `<h4 class="a-h4">재료·부품</h4>` + tbl(['품목', '규격·수량', '메모'], fil.concat([
      [`카본 튜브 ${tubeTxt(B.tube)}`, `${B.L} mm ×2 → <b>${([1000, 1500, 2000, 2500, 3000].find(v => v >= B.L + 10) || 3000) / 1000} m 짜리</b> 2개 (이음 없이)`, '롤랩(roll-wrapped) 권장'],
      [`카본 튜브 ${tubeTxt(S.centre)}`, `${S.LenC} mm ×1`, '중앙 주스파'],
      [`카본 튜브 ${tubeTxt(S.outer)}`, `${S.LenO} mm ×2`, '외측 주스파'],
      [`카본 봉 Ø${S.rearRod}`, `${Q.rearC} + ${Q.rearO}×2 = ${Q.rearC + 2 * Q.rearO} mm`, '뒤 스파'],
      [`카본 ${tubeTxt(T.stabSp)} / ${tubeTxt(T.finSp)}`, `${Q.stabSparL} ×1 / ${Q.finSparL} ×2`, '꼬리 스파'],
      ['카본 봉 Ø2', `${Q.cut.filter(q => q.t === 'Ø2 봉').reduce((s, q) => s + q.q * q.L, 0)} mm`, '토크봉'],
      F.gear.type === 'arch' ? [`카본 판 ${X.tG} mm`, `${X.wG}×${Q.gearArchL} ×2`, '랜딩기어 아치'] : [`카본 튜브 ${tubeTxt(F.gear.legs.tube)}`, `${F.gear.legs.h} ×4`, '착륙 다리'],
      ['M3 열압입 인서트 (길이 4~5.7)', `${up10(Q.insTotal * 1.3)}개`, Q.ins.map(q => q[0] + ' ' + q[1]).join(', ')],
      ['M3 볼트 (6·10·16·20 혼합)', '약 ' + up10(Q.insTotal * 1.2 + 16) + '개', '모터 볼트는 모터 동봉품'],
      [`날개 볼트 ${Q.wingBolt}`, '4개 (예비 2)', '추락 시 먼저 끊어져 날개 보호'],
      ['서보 ' + p.servoG + ' g급 메탈기어 디지털', '5개 (+예비 1)', f(p.servoNeed, 2) + ' kg·cm 이상'],
      ['서보 연장선', `${Q.lead.ail} ×2, ${Q.lead.ele} ×1, ${Q.lead.rud} ×2`, '22~26 AWG'],
      [`피아노선 Ø${Q.wire}`, `1 m ×1`, '푸시로드'],
      ['클레비스·실리콘 링·Z벤드 공구', '6세트', ''],
      ['힌지 테이프 (투명 폴리)', '1롤', '보조익·승강타·방향타'],
      ['네오디뮴 자석 Ø6×3', '4개', '해치'],
      ['벨크로 스트랩 20 mm', '2개', '배터리']
    ]));
    h += `</div><div><h4 class="a-h4">접착제·소모품</h4>` + tbl(['품목', '양', '용도'], [
      ['30분 에폭시', '2세트 (각 50 ml 내외)', '스파·붐·리브'],
      ['5분 에폭시', '1세트', '혼·트레이'],
      ['중점도 CA + 촉진제', '20 g + 1병', '조각 끝면'],
      ['저점도(얇은) CA', '20 g', '힌지 테이프 끝 고정, 작은 틈'],
      ['미세풍선 (마이크로벌룬)', '50 ml', '에폭시 증량·틈 메움'],
      ['사포 #120 / #240 / #400', '각 5장', ''],
      ['IPA (이소프로필 알코올)', '250 ml', '탈지'],
      ['마스킹테이프·양면테이프', '각 1', '지그 고정'],
      ['바셀린', '소량', '접착 금지 구간'],
      ['열수축 튜브·케이블 타이', '1세트', '서보 선'],
      ['나일론 당김 실', '5 m', '선 통과'],
      ['중강도 나사고정제', '1', '금속-금속 볼트만']
    ]) + `<h4 class="a-h4">공구</h4>` + tbl(['공구', '규격', '용도'], [
      ['디지털 캘리퍼', '150 mm', '벽 두께·구멍'],
      ['드릴 비트 세트', 'Ø2.5 · ' + [...new Set([S.rearRod, T.finRod, T.stabRod, S.outer.D, S.centre.D].concat(B.OD <= 13 ? [B.OD] : []))].sort((a, b) => a - b).map(d => 'Ø' + f(d + 0.2, 1)).join(' · ') + (B.OD > 13 ? ' · 리머/스텝드릴 Ø' + f(B.OD + 0.2, 1) : ''), '구멍 리밍 (손으로 돌림)'],
      ['인두 + 인서트 팁', 'M3', '인서트 압입'],
      ['카본 절단', '다이아몬드 디스크 회전공구 또는 고운 쇠톱', '물 적시며, 방진 마스크 FFP2'],
      ['직선자', '1 m 금속', '평탄도'],
      ['직각자', '300 mm', '핀 수직'],
      ['디지털 각도계 / 수평계', '0.1° 단위', '설치각·3° 모터'],
      ['줄자', '3 m', '대각선'],
      ['저울', `5 kg / 1 g 단위`, '무게·CG'],
      ['CG 받침', `날개 아랫면 2점 (x ${A.xCG})`, '무게중심'],
      ['서보 테스터', '1', '중립 맞춤'],
      ['칼·핫글루건·히트건(약하게)', '–', '정리·서보']
    ]) + `</div></div>`;
    h += `<p class="a-note">모터·ESC·배터리·비행제어기 등 전장품은 <a href="#s8">섹션 8 부품 추천</a>을 따릅니다. 이 단계에서는 배선 통로(당김 실)만 준비하고, 실제 배선은 다음 단계에서 합니다.</p>`;
    h += `</div>`;
    return h;
  }

  /* 단계별 손 작업 시간 [최소, 최대, 24h 경화 여부] */
  const STEPS_H = [[1, 2, 0], [2, 3, 0], [1, 2, 0], [3, 4, 1], [1, 2, 1], [4, 6, 1], [4, 6, 1], [1, 2, 0], [2, 3, 1], [4, 6, 1], [3, 5, 0], [2, 3, 0], [1, 2, 0], [1, 2, 0]];

  function cutTable(Q, tbl) {
    return tbl(['카본 부품', '규격', '수량', '길이 mm', '표시·메모'], Q.cut.map(q => [q.n, q.t, q.q, `<b>${q.L}</b>`, q.m]));
  }

  /** 긴 제목을 공백 기준 두 줄로 */
  function wrap2(t, n) { if (t.length <= n) return [t]; const ws = t.split(' '); let a = '', i = 0; while (i < ws.length && (a + ' ' + ws[i]).trim().length <= n) { a = (a + ' ' + ws[i]).trim(); i++; } if (!a) { a = t.slice(0, n); return [a, t.slice(n)]; } const b2 = ws.slice(i).join(' '); return [a, b2.length > n + 4 ? b2.slice(0, n + 3) + '…' : b2]; }

  /* ---------- 그림 1: 1단계 흐름도 ---------- */
  function flowSvg(items) {
    const n = items.length, perRow = 4, rows = Math.ceil(n / perRow), bw = 236, bh = 80, gx = 40, gy = 36, W0 = 1100;
    const x0 = (W0 - (perRow * bw + (perRow - 1) * gx)) / 2, H0 = 30 + rows * (bh + gy);
    const s = Svg(W0, H0);
    const pos = i => { const r = Math.floor(i / perRow), k = i % perRow, col = r % 2 ? perRow - 1 - k : k; return [x0 + col * (bw + gx), 20 + r * (bh + gy)]; };
    items.forEach((it, i) => {
      const [x, y] = pos(i);
      s.rect(x, y, bw, bh, i < 3 ? 'a-boxp' : i < 9 ? 'a-boxm' : 'a-boxo', 10);
      s.num(x + 20, y + 22, String(i + 1));
      const tl = wrap2(it[2], 13); tl.forEach((t, k) => s.text(x + 38, y + 27 + k * 19, t, 'a-btxt'));
      s.text(x + 38, y + bh - 10, it[1], 'a-bsub');
      if (i < n - 1) {
        const [x2, y2] = pos(i + 1);
        if (y2 === y) { const dir = x2 > x ? 1 : -1; s.arrow(dir > 0 ? x + bw + 4 : x - 4, y + bh / 2, dir > 0 ? x2 - 4 : x2 + bw + 4, y2 + bh / 2); }
        else s.arrow(x + bw / 2, y + bh + 3, x2 + bw / 2, y2 - 3);
      }
    });
    return s.svg('1단계 모델링 순서 흐름도') + `<p class="a-cap">파랑 = 준비, 회색 = 형상 모델링, 주황 = 출력 준비·검증. 각 상자 아래 번호는 이 안내서에서 열어 볼 절 번호입니다 (아래 표의 링크를 누르면 바로 이동).</p>`;
  }

  /* ---------- 그림 2: 스파·붐 삽입 (오른쪽 반날개 평면) ---------- */
  function sparSvg(D, Q) {
    const W = D.wing, B = D.boom, S = D.spar, L = D.lift, T = D.tail, F = D.fus;
    const xMin = Math.min(0, B.x0) - 30, xMax = B.x1 + 40, yMax = W.b / 2 + 30;
    const W0 = 1100, sc = Math.min((W0 - 140) / (xMax - xMin), 560 / yMax), ox = 90 - xMin * sc, oy = 60;
    const H0 = oy + yMax * sc + 70;
    const X = x => ox + x * sc, Y = y => oy + y * sc;
    const s = Svg(W0, H0);
    s.add(`<defs><pattern id="aHatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="6" stroke="#dc2626" stroke-width="2"/></pattern></defs>`);
    s.text(W0 / 2, 24, '스파·붐 끼우는 순서 — 오른쪽 반날개 평면도', 'a-ttl', 'middle');
    // 동체
    const fp = []; for (let x = 0; x <= F.L; x += 10) fp.push([X(x), Y(F.wAt(x))]); fp.push([X(F.L), Y(F.wAt(F.L))]); fp.push([X(F.L), Y(0)]); fp.push([X(0), Y(0)]);
    s.poly(fp, 'a-fus');
    // 주익
    s.poly([[X(W.xLE), Y(0)], [X(W.xLE + W.cr), Y(0)], [X(W.xLE + W.cr), Y(W.yb)], [X(W.xLE + W.ct), Y(W.b / 2)], [X(W.xLE), Y(W.b / 2)]], 'a-wing');
    s.line(X(W.xLE - 10), Y(W.yb), X(W.xLE + W.cr + 10), Y(W.yb), 'a-cut');
    // 꼬리
    s.poly([[X(T.xs), Y(0)], [X(T.xs + T.ch), Y(0)], [X(T.xs + T.ch), Y(W.yb)], [X(T.xs), Y(W.yb)]], 'a-tail');
    // 붐 리브
    s.rect(X(S.xBlk0), Y(W.yb - S.wBlk / 2), (S.xBlk1 - S.xBlk0) * sc, S.wBlk * sc, 'a-node');
    // 붐
    s.rect(X(B.x0), Y(W.yb - B.r), B.L * sc, 2 * B.r * sc, 'a-boom');
    // 조인트블록
    s.rect(X(T.xFinTE - T.jointL), Y(W.yb - B.r - 3), T.jointL * sc, (2 * B.r + 6) * sc, 'a-node');
    // 스파: 중앙(접착), 외측(패널 접착 + 소켓 금지)
    const sw = Math.max(5, S.centre.D * sc);
    const bar = (x, y1, y2, wpx, cls) => s.rect(X(x) - wpx / 2, Y(y1), wpx, (y2 - y1) * sc, cls);
    bar(W.xTube, 0, Q.cEndC, sw, 'a-epoxy');
    bar(W.xTube, Q.oStart, W.yb + S.wBlk / 2, Math.max(4, S.outer.D * sc), 'a-noglue');
    bar(W.xTube, W.yb + S.wBlk / 2, S.yEnd, Math.max(4, S.outer.D * sc), 'a-epoxy');
    bar(W.xRear, 0, W.yb - S.wBlk / 2 + Q.insR, 3.5, 'a-epoxy');
    bar(W.xRear, W.yb + S.wBlk / 2 - Q.insR, W.yb + S.wBlk / 2, 3.5, 'a-noglue');
    bar(W.xRear, W.yb + S.wBlk / 2, S.yEnd, 3.5, 'a-epoxy');
    // 수평꼬리 스파
    bar(T.xStabRod, 0, W.yb + 3, 3.5, 'a-epoxy');
    // 노드 표시
    B.nodes.forEach((nd, i) => { s.line(X(nd.x), Y(W.yb + B.r + 4), X(nd.x), Y(W.yb + B.r + 4) + 16, 'a-lead'); s.text(X(nd.x), Y(W.yb + B.r + 4) + 30, 'N' + (i + 1), 'a-lbls', 'middle'); });
    s.circ(X(L.xf), Y(W.yb), L.motorD / 2 * sc, 'a-motor'); s.circ(X(L.xr), Y(W.yb), L.motorD / 2 * sc, 'a-motor');
    // 번호
    s.num(X(W.xTube) - 22, Y(W.yb * 0.35), '1');
    s.num(X(W.xRear) + 22, Y(W.yb * 0.35), '2');
    s.num(X(S.xBlk1) + 22, Y(W.yb - S.wBlk / 2) - 6, '3');
    s.num(X(W.xTube) - 22, Y((W.yb + S.yEnd) / 2), '4');
    s.num(X(W.xRear) + 22, Y((W.yb + S.yEnd) / 2), '5');
    s.num(X(B.x0) + 30, Y(W.yb) - 20, '6');
    s.num(X(B.x1) + 20, Y(W.yb), '7');
    s.num(X(T.xStabRod) + 18, Y(W.yb * 0.5), '8');
    // 치수
    const xd1 = X(W.xTube) - 52;
    s.dimV(Y(0), Y(Q.cEndC), X(W.xTube) - 6, X(W.xTube) - 6, xd1 - 10, '중앙 스파 반 ' + f(S.LenC / 2), 'l');
    s.dimV(Y(Q.oStart), Y(S.yEnd), X(W.xTube) - 6, X(W.xTube) - 6, xd1 - 10, '외측 스파 ' + S.LenO, 'l');
    const xd2 = X(S.xBlk1) + 60;
    s.dimV(Y(W.yb - S.wBlk / 2), Y(W.yb + S.wBlk / 2), X(S.xBlk1), X(S.xBlk1), xd2, '리브 폭 ' + S.wBlk, null, -Math.max(22, S.wBlk * sc / 2 + 10));
    s.dimH(X(B.x0), X(B.x1), Y(W.yb + B.r), Y(W.yb + B.r), Y(W.yb + B.r) + 58, '붐 길이 ' + B.L + '  (x ' + B.x0 + ' ~ ' + B.x1 + ')');
    s.dimH(X(W.xTube), X(W.xRear), Y(0), Y(0), oy - 12, f(W.xRear - W.xTube));
    // 범례
    const lx = X(T.xs) - 10, ly = Y(W.yb) + 84;
    s.rect(lx, ly, 26, 10, 'a-epoxy'); s.text(lx + 32, ly + 10, '에폭시 접착', 'a-lbls');
    s.rect(lx, ly + 20, 26, 10, 'a-noglue'); s.text(lx + 32, ly + 30, '접착 금지 (소켓 구간)', 'a-lbls');
    s.rect(lx, ly + 40, 26, 10, 'a-node'); s.text(lx + 32, ly + 50, '붐 리브 / 조인트블록', 'a-lbls');
    s.lead(X(S.xBlk0) + 4, Y(W.yb - S.wBlk / 2) + 4, X(S.xBlk0) - 60, Y(W.yb - S.wBlk / 2) - 34, '소켓 ' + S.insC + ' | 틈 ' + f(Q.sockGap, 1) + ' | ' + S.insO, 'end');
    return s.svg('스파 붐 삽입 순서');
  }

  /* ---------- 그림 3: 크래들 지그 ---------- */
  function cradleSvg(D, Q) {
    const W = D.wing;
    const all = [{ c: Q.cradC, name: '중앙 크래들 ×3 (y 0, ±' + Q.yCc[1] + ')', y: 0 }].concat(Q.cradO.map((c, i) => ({ c, name: '외측 크래들 ' + '①②③'[i] + ' ×2 (y ' + c.y + ')', y: c.y })));
    const W0 = 1100, colW = 530, sc = Math.min((colW - 90) / (W.cr * 1.05), 1.6);
    const maxH = Math.max(...all.map(a => Math.max(...a.c.pts.map(q => q.h)))) + 0.16 * W.cr;
    const rowH = maxH * sc + 95, H0 = 40 + 2 * rowH;
    const s = Svg(W0, H0);
    s.text(W0 / 2, 24, '비틀림 · 설치각 크래들 (윗변 = 날개 아랫면, 바닥 = 작업대)', 'a-ttl', 'middle');
    all.forEach((a, i) => {
      const col = i % 2, row = Math.floor(i / 2);
      const bx = 20 + col * (colW + 20), by = 40 + row * rowH + rowH - 40;   // 작업대 선
      const xs0 = bx + 55 - (a.c.pts[0].dx - (-0.25 * W.cr)) * 0;
      const X = dx => bx + 55 + (dx + 0.27 * W.cr) * sc, Z = hh => by - hh * sc;
      // 날개 단면 (같은 로컬 좌표)
      const sec = W.sec(a.y).pts, z0 = W.zTubeAt(a.y), zr = a.y === 0 ? Q.zrefC : Q.zrefO;
      s.poly(sec.map(q => [X(q[0] - W.xTube), Z(q[1] - z0 - zr)]), 'a-wingsec');
      // 크래들
      const top = a.c.pts.map(q => [X(q.dx), Z(q.h)]);
      s.poly([[top[0][0], by]].concat(top, [[top[top.length - 1][0], by]]), 'a-jig');
      s.line(bx, by, bx + colW, by, 'a-ground');
      // 스파 표시
      s.line(X(0), by - 6, X(0), by + 12, 'a-spar'); s.text(X(0) - 4, by + 16, '스파선', 'a-lbls', 'end');
      s.circ(X(0), Z(z0 - z0 - zr), Math.max(3, (a.y < W.yb ? D.spar.centre.D : D.spar.outer.D) / 2 * sc), 'a-sparc');
      // 치수
      const p0 = a.c.pts[0], p1 = a.c.pts[a.c.pts.length - 1];
      s.dimV(by, Z(p0.h), X(p0.dx), X(p0.dx), X(p0.dx) - 22, f(p0.h, 1), 'l');
      s.dimV(by, Z(p1.h), X(p1.dx), X(p1.dx), X(p1.dx) + 22, f(p1.h, 1));
      s.dimH(X(p0.dx), X(p1.dx), by, by, by + 40, '길이 ' + f(p1.dx - p0.dx) + '  (' + f(p0.dx) + ' ~ ' + f(p1.dx) + ')');
      s.text(bx + 8, by - maxH * sc - 12, a.name + ' · 설치각 ' + f(a.c.inc, 2) + '°', 'a-lbl');
    });
    return s.svg('크래들 지그');
  }

  /* ---------- 그림 4: 마스터 조립 기준대 (측면 + 정면) ---------- */
  function jigSvg(D, Q) {
    const W = D.wing, F = D.fus, B = D.boom, T = D.tail, L = D.lift, Hh = Q.hgt;
    const xMin = Math.min(0, B.x0) - 40, xMax = B.x1 + 120;
    const zMin = Q.Z0 - 25, zMax = Math.max(T.zFinTop, T.zStabCL + T.tS, L.zProp) + 30;
    const W0 = 1100, sc = (W0 - 120) / (xMax - xMin), ox = 40 - xMin * sc;
    const sideH = (zMax - zMin) * sc;
    // 정면
    const yMax = W.b / 2 + 20, scF = Math.min((W0 - 330) / (2 * yMax), sc * 1.6);
    const frontH = (zMax - zMin) * scF;
    const H0 = 50 + sideH + 60 + frontH + 70;
    const s = Svg(W0, H0);
    const X = x => ox + x * sc, Z = z => 40 + (zMax - z) * sc;
    s.text(W0 / 2, 24, '마스터 조립 기준대 — 측면 (작업대에서 높이를 잼)', 'a-ttl', 'middle');
    s.line(X(xMin), Z(Q.Z0), X(xMax), Z(Q.Z0), 'a-ground');
    s.text(X(xMax) - 4, Z(Q.Z0) + 16, '작업대 (z = ' + Q.Z0 + ')', 'a-lbls', 'end');
    // 동체
    const tp = [], bt = []; for (let x = 0; x <= F.L; x += 8) { tp.push([X(x), Z(F.ztAt(x))]); bt.push([X(x), Z(F.zbAt(x))]); }
    tp.push([X(F.L), Z(F.ztAt(F.L))]); bt.push([X(F.L), Z(F.zbAt(F.L))]);
    s.poly(tp.concat(bt.reverse()), 'a-fus');
    // 기준선
    s.line(X(xMin + 10), Z(0), X(F.L + 60), Z(0), 'a-cl'); s.text(X(xMin + 12), Z(0) - 6, '동체 기준선 z=0', 'a-lbls');
    // 붐
    s.rect(X(B.x0), Z(B.z + B.r), B.L * sc, 2 * B.r * sc, 'a-boomL');
    // 주익 뿌리
    s.poly(W.sec(0).pts.map(q => [X(q[0]), Z(q[1])]), 'a-wing');
    // 수평판
    const st = naca(T.tcS, 24).map(([x, z]) => [X(T.xs + x * T.ch), Z(T.zStabCL + z * T.ch)]);
    s.poly(st, 'a-tail');
    // 핀
    const zr = B.z + B.r + 2;
    s.poly([[X(T.xFinLE + (T.cfr - T.cft) * (zr - B.z) / T.hf), Z(zr)], [X(T.xFinTE), Z(zr)], [X(T.xFinTE), Z(T.zFinTop)], [X(T.xs), Z(T.zFinTop)]], 'a-tail');
    // 받침
    Q.stands.forEach((sd, i) => { s.rect(X(sd.x - 35), Z(Q.Z0 + sd.h), 70 * sc, sd.h * sc, 'a-jig'); s.dimV(Z(Q.Z0), Z(Q.Z0 + sd.h), X(sd.x + 35), X(sd.x + 35), X(sd.x + 35) + 14, (i ? 'B ' : 'A ') + f(sd.h, 1)); });
    Q.xVb.forEach(x => { s.rect(X(x - 25), Z(B.z - B.r), 50 * sc, (B.z - B.r - Q.Z0) * sc, 'a-jig'); });
    s.dimV(Z(Q.Z0), Z(B.z - B.r), X(Q.xVb[0] - 25), X(Q.xVb[0] - 25), X(Q.xVb[0] - 25) - 10, '붐 아래 ' + f(Hh.boomBot, 1), 'l');
    // 높이 치수
    s.dimV(Z(Q.Z0), Z(Q.Z0 + Hh.rootLE), X(Hh.xRootLE), X(Hh.xRootLE), X(Hh.xRootLE) - 30, 'LE ' + f(Hh.rootLE, 1), 'l');
    s.dimV(Z(Q.Z0), Z(Q.Z0 + Hh.rootTE), X(Hh.xRootTE), X(Hh.xRootTE), X(Hh.xRootTE) + 26, 'TE ' + f(Hh.rootTE, 1));
    s.dimV(Z(Q.Z0), Z(T.zStabCL), X(T.xs), X(T.xs), X(T.xs) - 26, '수평판 LE ' + f(Hh.stab, 1), 'l');
    s.dimV(Z(Q.Z0), Z(T.zStabCL), X(T.xs + T.ch), X(T.xs + T.ch), X(T.xs + T.ch) + 30, 'TE ' + f(Hh.stab, 1));
    s.text(X(L.xf) + 8, Z(B.z - B.r) + 14, 'N1', 'a-lbls'); s.text(X(L.xr) + 8, Z(B.z - B.r) + 14, 'N4', 'a-lbls');
    // ---- 정면도 ----
    const fy0 = 50 + sideH + 60, cx = W0 / 2;
    const FX = y => cx + y * scF, FZ = z => fy0 + (zMax - z) * scF;
    s.text(W0 / 2, fy0 - 16, '정면 (코에서 봄) — 상반각 · 붐 간격 · 핀 수직', 'a-ttl', 'middle');
    s.line(FX(-yMax), FZ(Q.Z0), FX(yMax), FZ(Q.Z0), 'a-ground');
    const ys = []; const N = 20; for (let i = 0; i <= N; i++) ys.push(-W.b / 2 + W.b * i / N); ys.push(-W.yb, W.yb, 0); ys.sort((a, b) => a - b);
    const secs = ys.map(y => W.sec(y));
    s.poly(secs.map(q => [FX(q.y), FZ(q.zMax)]).concat(secs.slice().reverse().map(q => [FX(q.y), FZ(q.zMin)])), 'a-wing');
    // 동체 단면 (최대)
    const sM = F.st[6]; s.rect(FX(-sM.w), FZ(sM.zt), 2 * sM.w * scF, (sM.zt - sM.zb) * scF, 'a-fus', 6);
    [-1, 1].forEach(sg => {
      s.circ(FX(sg * W.yb), FZ(B.z), Math.max(3, B.r * scF), 'a-boom');
      s.rect(FX(sg * W.yb) - 2.5, FZ(T.zFinTop), 5, (T.zFinTop - B.z - B.r) * scF, 'a-tail');
      s.rect(FX(sg * W.yb) - 14, FZ(B.z - B.r), 28, (B.z - B.r - Q.Z0) * scF, 'a-jig');
    });
    s.rect(FX(-W.yb - (Q.isPi ? 3 : -B.r)), FZ(T.zStabCL + T.tS / 2), (2 * W.yb + (Q.isPi ? 6 : -2 * B.r)) * scF, Math.max(3, T.tS * scF), 'a-tail');
    s.dimH(FX(-W.yb), FX(W.yb), FZ(B.z), FZ(B.z), FZ(Q.Z0) + 30, '붐 간격 ' + W.bc);
    const tipZ = W.sec(W.b / 2).zMin;
    s.dimV(FZ(Q.Z0), FZ(tipZ), FX(W.b / 2), FX(W.b / 2), FX(W.b / 2) + 16, '끝 아랫면 ' + f(tipZ - Q.Z0, 1), null, -14);
    s.dimV(FZ(Q.Z0), FZ(tipZ), FX(-W.b / 2), FX(-W.b / 2), FX(-W.b / 2) - 16, f(tipZ - Q.Z0, 1) + ' (좌우 같게)', 'l', -14);
    s.dimV(FZ(Q.Z0), FZ(T.zFinTop), FX(W.yb) + 3, FX(W.yb) + 3, FX(W.yb) + 40, '핀 꼭대기 ' + f(Hh.finTop, 1), null, -(T.zFinTop - Q.Z0) * scF / 2 + 18);
    s.text(FX(0), FZ(Q.Z0) + 58, '날개 끝은 위로 ' + f(Q.dzTip, 1) + ' mm (상반각 ' + W.dih + '°), 핀은 작업대에 직각', 'a-lbls', 'middle');
    return s.svg('마스터 조립 기준대');
  }

  /* ---------- 그림 5: 서보 배치 평면 ---------- */
  function servoSvg(D, Q) {
    const W = D.wing, F = D.fus, B = D.boom, T = D.tail, S = D.spar;
    const xMin = -30, xMax = B.x1 + 60, yMax = W.b / 2 + 20;
    const W0 = 1100, sc = Math.min((W0 - 80) / (xMax - xMin), 380 / yMax), ox = 40 - xMin * sc, oy = 40;
    const H0 = oy + yMax * sc + 40;
    const s = Svg(W0, H0);
    const X = x => ox + x * sc, Y = y => oy + y * sc;
    const fp = []; for (let x = 0; x <= F.L; x += 10) fp.push([X(x), Y(F.wAt(x))]); fp.push([X(F.L), Y(F.wAt(F.L))]); fp.push([X(F.L), Y(0)]); fp.push([X(0), Y(0)]);
    s.poly(fp, 'a-fus');
    s.poly([[X(W.xLE), Y(0)], [X(W.xLE + W.cr), Y(0)], [X(W.xLE + W.cr), Y(W.yb)], [X(W.xLE + W.ct), Y(W.b / 2)], [X(W.xLE), Y(W.b / 2)]], 'a-wing');
    const hx = y => W.xLE + 0.75 * W.chord(y);
    s.poly([[X(hx(W.ail.y1)), Y(W.ail.y1)], [X(W.xLE + W.chord(W.ail.y1)), Y(W.ail.y1)], [X(W.xLE + W.chord(W.ail.y2)), Y(W.ail.y2)], [X(hx(W.ail.y2)), Y(W.ail.y2)]], 'a-ctrl');
    s.rect(X(B.x0), Y(W.yb - B.r), B.L * sc, 2 * B.r * sc, 'a-boom');
    s.poly([[X(T.xs), Y(0)], [X(T.xs + T.ch), Y(0)], [X(T.xs + T.ch), Y(W.yb)], [X(T.xs), Y(W.yb)]], 'a-tail');
    s.rect(X(T.xs + T.ch - T.elevC), Y(0), T.elevC * sc, W.yb * sc, 'a-ctrl');
    // 서보
    const sv = (x, y, t) => { s.rect(X(x) - 9, Y(y) - 6, 18, 12, 'a-servo'); s.text(X(x), Y(y) - 10, t, 'a-lbls', 'middle'); };
    sv(Q.xSvA, W.ail.ym, '보조익 서보');
    sv(Q.xSvT, W.yb, '방향타 + 승강타 서보 (핀 안)');
    // FC
    s.rect(X(D.fus.comp.fc.x1), Y(-12), (D.fus.comp.fc.x2 - D.fus.comp.fc.x1) * sc, 24 * sc + 4, 'a-fc'); s.text(X(Q.xFC), Y(0) + 24, 'FC', 'a-lbls', 'middle');
    // 경로
    s.poly([[X(Q.xFC), Y(6)], [X(W.xTube + 20), Y(6)], [X(W.xTube + 20), Y(W.ail.ym)], [X(Q.xSvA), Y(W.ail.ym)]], 'a-route', false);
    s.poly([[X(Q.xFC), Y(10)], [X(W.xRear - 10), Y(10)], [X(W.xRear - 10), Y(W.yb)], [X(Q.xSvT), Y(W.yb)]], 'a-route', false);
    s.text(X(W.xTube + 20) - 6, Y((W.yb + W.ail.ym) / 2 + 30), '보조익 연장선 ' + Q.lead.ail, 'a-lbls', 'end');
    s.text(X((W.xRear + Q.xSvT) / 2), Y(W.yb) + 22, '붐 안 → 꼬리 연장선 ' + Q.lead.rud + ' / ' + Q.lead.ele, 'a-lbls', 'middle');
    return s.svg('서보 배치');
  }

  /* ---------- 그림 6: 타각·혼 ---------- */
  function throwSvg(D, Q) {
    const W0 = 1100, H0 = 300, s = Svg(W0, H0);
    s.text(W0 / 2, 22, '조종면 타각 (작은 = 실선, 큰 = 점선) 과 혼 높이', 'a-ttl', 'middle');
    const pw = (W0 - 40) / 3;
    Q.surf.forEach((sf, i) => {
      const bx = 20 + i * pw, cy = 150, hxp = bx + 120, sc = Math.min(2.4, (pw - 160) / sf.c);
      s.text(bx + pw / 2, 50, sf.n, 'a-lbl', 'middle');
      // 고정부 (앞쪽 판)
      s.poly([[bx + 20, cy], [hxp, cy - 6], [hxp, cy + 6]], 'a-wingsec');
      const tip = a => [hxp + sf.c * sc * Math.cos(a * DEGR), cy - sf.c * sc * Math.sin(a * DEGR)];
      s.line(hxp, cy, hxp + sf.c * sc, cy, 'a-ol');
      [sf.lo, -sf.lo].forEach(a => { const t = tip(a); s.line(hxp, cy, t[0], t[1], 'a-thr'); });
      [sf.hi, -sf.hi * sf.dn].forEach(a => { const t = tip(a); s.line(hxp, cy, t[0], t[1], 'a-thr2'); });
      const tU = tip(sf.hi), tD = tip(-sf.hi * sf.dn);
      s.text(tU[0] + 6, tU[1], '위 ' + f(sf.mmHi, 1) + ' mm', 'a-dimt');
      s.text(tD[0] + 6, tD[1] + 12, '아래 ' + f(sf.mmDn, 1) + ' mm', 'a-dimt');
      s.text(hxp + sf.c * sc + 6, cy + 4, '작은 ±' + f(sf.mmLo, 1), 'a-lbls');
      s.circ(hxp, cy, 3, 'a-dot'); s.text(hxp, cy + 22, '힌지', 'a-lbls', 'middle');
      // 혼
      const hp = sf.horn * 2.2;
      s.line(hxp + 10, cy + 6, hxp + 10, cy + 6 + hp, 'a-horn'); s.circ(hxp + 10, cy + 6 + hp, 3, 'a-dot');
      s.line(bx + 30, cy + 6 + hp, hxp + 10, cy + 6 + hp, 'a-rod');
      s.text(bx + 30, cy + 6 + hp + 18, '혼 ' + f(sf.horn, 1) + ' mm · 서보 암 ' + Q.arm + ' mm', 'a-lbls');
      s.text(bx + pw / 2, H0 - 12, '면 시위 ' + f(sf.c, 1) + ' mm', 'a-lbls', 'middle');
    });
    return s.svg('타각과 혼');
  }

  /* ---------- 스타일 (이 모듈 전용, a- 접두사) ---------- */
  const STYLE = `<style>
.asm{--a-ink:#1f2937;--a-mut:#6b7280;--a-line:#d7dce4;--a-acc:#1d4ed8}
.asm .a-h2{font-size:21px;margin:26px 0 10px;padding-bottom:6px;border-bottom:2px solid #e5e7eb}
.asm .a-stage{display:inline-block;background:#1d4ed8;color:#fff;border-radius:6px;padding:1px 9px;margin-right:8px;font-size:15px;vertical-align:2px}
.asm .a-h3{font-size:17px;margin:24px 0 8px;color:#1e3a8a}
.asm .a-h4{font-size:15px;margin:10px 0 4px}
.asm .a-note,.asm .a-cap{color:var(--a-mut);font-size:13.5px}
.asm .a-v{font-family:Consolas,"D2Coding",monospace;background:#f1f5f9;padding:0 4px;border-radius:4px;font-size:13px;color:#111827}
.asm .a-tw{overflow-x:auto;margin:6px 0 12px}
.asm table.a-t{border-collapse:collapse;width:100%;font-size:13.5px}
.asm table.a-t th,.asm table.a-t td{border:1px solid var(--a-line);padding:4px 7px;text-align:right;vertical-align:top}
.asm table.a-t th{background:#eef2f7;text-align:center;white-space:nowrap}
.asm table.a-t td.l,.asm table.a-t th.l{text-align:left}
.asm table.a-small{font-size:12.5px}
.asm table.a-left td{text-align:left}
.asm .a-box{border:1px solid #c7d2fe;background:#eef2ff;border-radius:10px;padding:10px 14px;margin:10px 0;font-size:14px}
.asm .a-pre{font-family:Consolas,"D2Coding",monospace;font-size:13px;margin:6px 0 0;white-space:pre-wrap}
.asm .a-warn{border:1px solid #fcd34d;background:#fffbeb;border-radius:10px;padding:8px 14px;margin:8px 0;font-size:14px}
.asm .a-warn ul{margin:4px 0 0 18px;padding:0}
.asm .a-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:10px;margin:8px 0 6px}
.asm .a-card{border:1px solid var(--a-line);border-left:5px solid #1d4ed8;border-radius:10px;padding:8px 12px;background:#fafbfc}
.asm .a-card .k{font-size:12.5px;color:var(--a-mut)}.asm .a-card .v{font-size:21px;font-weight:700}.asm .a-card .s{font-size:12px;color:var(--a-mut)}
.asm .a-steps{margin:6px 0 6px 0;padding-left:22px}.asm .a-steps>li{margin:0 0 6px}
.asm .a-step{border:1px solid var(--a-line);border-radius:12px;padding:10px 16px;margin:12px 0;background:#fcfdff}
.asm .a-stephd{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;font-size:16px}
.asm .a-sn{display:inline-flex;width:28px;height:28px;border-radius:50%;background:#1d4ed8;color:#fff;align-items:center;justify-content:center;font-weight:700;font-size:14px}
.asm .a-hrs{margin-left:auto;font-size:12.5px;color:#92400e;background:#fef3c7;border-radius:12px;padding:1px 10px}
.asm .a-chk{border-top:1px dashed #cbd5e1;margin-top:6px;padding-top:6px;display:grid;gap:3px}
.asm .a-chkh{font-size:12.5px;font-weight:700;color:#15803d}
.asm .a-chk label{display:flex;gap:8px;align-items:flex-start;font-size:14px;cursor:pointer}
.asm .a-chk input{margin-top:4px;width:16px;height:16px;flex:none}
.asm .a-chk input:checked+span{color:#15803d;text-decoration:line-through}
.asm .a-grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
@media (max-width:860px){.asm .a-grid2{grid-template-columns:1fr}.asm .a-hrs{margin-left:0}}
.asm .a-dwg{width:100%;height:auto;display:block;background:#fff;border:1px solid var(--a-line);border-radius:8px;margin:8px auto 4px}
.asm .a-dwg text{font-family:"Malgun Gothic","Apple SD Gothic Neo","Noto Sans KR",sans-serif}
.a-dwg .a-ol{fill:none;stroke:#1f2937;stroke-width:1.5}
.a-dwg .a-fus{fill:#e5e7eb;stroke:#374151;stroke-width:1.5}
.a-dwg .a-wing{fill:#dbeafe;stroke:#1e3a8a;stroke-width:1.5}
.a-dwg .a-wingsec{fill:#dbeafe;fill-opacity:.55;stroke:#1e3a8a;stroke-width:1.1}
.a-dwg .a-tail{fill:#ccfbf1;stroke:#115e59;stroke-width:1.5}
.a-dwg .a-ctrl{fill:#93c5fd;stroke:#1e3a8a;stroke-width:1}
.a-dwg .a-boom{fill:#4b5563;stroke:#111827;stroke-width:1}
.a-dwg .a-node{fill:#fde68a;stroke:#92400e;stroke-width:1.3}
.a-dwg .a-motor{fill:#9ca3af;stroke:#111827;stroke-width:1}
.a-dwg .a-epoxy{fill:#f97316;stroke:#9a3412;stroke-width:.8}
.a-dwg .a-noglue{fill:url(#aHatch);stroke:#dc2626;stroke-width:1.2}
.a-dwg .a-jig{fill:#fef3c7;fill-opacity:.8;stroke:#a16207;stroke-width:1.4}
.a-dwg .a-boomL{fill:#6b7280;fill-opacity:.45;stroke:#111827;stroke-width:1}
.a-dwg .a-ground{fill:none;stroke:#475569;stroke-width:2}
.a-dwg .a-cl{fill:none;stroke:#64748b;stroke-width:1;stroke-dasharray:16 4 3 4}
.a-dwg .a-cut{fill:none;stroke:#dc2626;stroke-width:1.3;stroke-dasharray:10 3 2 3}
.a-dwg .a-spar{fill:none;stroke:#7c3aed;stroke-width:2}
.a-dwg .a-sparc{fill:#ede9fe;stroke:#6d28d9;stroke-width:1.3}
.a-dwg .a-servo{fill:#bbf7d0;stroke:#15803d;stroke-width:1.4}
.a-dwg .a-fc{fill:#fef9c3;stroke:#a16207;stroke-width:1.2}
.a-dwg .a-route{fill:none;stroke:#7c3aed;stroke-width:1.6;stroke-dasharray:6 4}
.a-dwg .a-thr{fill:none;stroke:#1d4ed8;stroke-width:2}
.a-dwg .a-thr2{fill:none;stroke:#dc2626;stroke-width:1.6;stroke-dasharray:6 4}
.a-dwg .a-horn{fill:none;stroke:#111827;stroke-width:3;stroke-linecap:round}
.a-dwg .a-rod{fill:none;stroke:#6b7280;stroke-width:1.6}
.a-dwg .a-dim{fill:none;stroke:#b45309;stroke-width:1}
.a-dwg .a-dimext{fill:none;stroke:#d97706;stroke-width:.8}
.a-dwg .a-dimar{fill:#b45309}
.a-dwg .a-dimt{fill:#92400e;font-size:13.5px;font-weight:700;paint-order:stroke;stroke:#fff;stroke-width:4px;stroke-linejoin:round}
.a-dwg .a-lbl{fill:#111827;font-size:14px;paint-order:stroke;stroke:#fff;stroke-width:3.5px;stroke-linejoin:round}
.a-dwg .a-lbls{fill:#374151;font-size:12.5px;paint-order:stroke;stroke:#fff;stroke-width:3px;stroke-linejoin:round}
.a-dwg .a-ttl{fill:#0f172a;font-size:16px;font-weight:700}
.a-dwg .a-lead{fill:none;stroke:#334155;stroke-width:.9}
.a-dwg .a-dot{fill:#334155}
.a-dwg .a-arr{fill:none;stroke:#475569;stroke-width:1.6}
.a-dwg .a-arrh{fill:#475569}
.a-dwg .a-numc{fill:#1d4ed8;stroke:#fff;stroke-width:1.5}
.a-dwg .a-numt{fill:#fff;font-size:13px;font-weight:700}
.a-dwg .a-boxp{fill:#dbeafe;stroke:#1d4ed8;stroke-width:1.4}
.a-dwg .a-boxm{fill:#f1f5f9;stroke:#475569;stroke-width:1.4}
.a-dwg .a-boxo{fill:#ffedd5;stroke:#c2410c;stroke-width:1.4}
.a-dwg .a-btxt{fill:#0f172a;font-size:14.5px;font-weight:700}
.a-dwg .a-bsub{fill:#475569;font-size:12px;font-family:Consolas,monospace}
@media print{.asm .a-step{break-inside:avoid-page}}
</style>`;

  root.render_assembly = render_assembly;
  root.assemblyDerive = derive;
  root.assemblyStepHours = STEPS_H;   /* [최소 h, 최대 h, 24h 경화] — 일정 계산용 (build_guide) */
  if (typeof module !== 'undefined' && module.exports) module.exports = { render_assembly, assemblyDerive: derive };
})(typeof window !== 'undefined' ? window : globalThis);
