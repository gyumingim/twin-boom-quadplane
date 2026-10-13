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
     고정 요구사항 (design/REQUIREMENTS.md rev 2026-10-04) — 이 모듈의 문구는 모두 이 값을 따른다
     ===================================================================== */
  const REQ = {
    screws: [8, 12, 20],                                  // M3 나사 길이는 이 세 가지만
    insHole: 4.2, insChamfer: 1.0, insDepth: 6.7, insLen: 5.7, boss: 8.0,
    clrHole: 3.5, headD: 6.0, headH: 3.2,
    ironT: [225, 240],                                    // PLA 인서트 압입 인두 온도 (CNC Kitchen)
    solidArea: [50, 70],                                  // 솔리드 채움 임계 면적 mm²
    massTarget: [1400, 1600],                             // 출력물 무게 목표 g
    shellGph: 11, blockGph: 20                            // 얇은 벽 PLA 실측 범위 10~12 g/h (감사 printing.md 4), 블록류 대략값
  };
  const SRC = {
    cnc: 'https://www.cnckitchen.com/blog/tipps-amp-tricks-fr-gewindeeinstze-im-3d-druck-3awey',
    cncStr: 'https://www.cnckitchen.com/blog/are-our-heat-set-insert-datasheets-wrong',
    lab: 'https://3dlabprint.com/faq/prusaslicer/',
    prusaInfill: 'https://help.prusa3d.com/article/infill_42',
    prusaSrc: 'https://github.com/prusa3d/PrusaSlicer/blob/version_2.8.1/src/libslic3r/LayerRegion.cpp#L888-L895',
    prusaCli: 'https://github.com/prusa3d/PrusaSlicer/wiki/Command-Line-Interface',
    orcaBug: 'https://github.com/SoftFever/OrcaSlicer/issues/6750',
    insGuide: 'https://insertguide.com/guides/pull-out-strength-heat-set-inserts-3d-printed-parts/',
    apBuild: 'https://ardupilot.org/plane/docs/quadplane-building.html'
  };
  const SHELL = ['wing', 'fus', 'stab', 'fin'];            // 단일벽 셸 부품 (computeDesign 의 parts.k)

  /* =====================================================================
     파생 수치 (조립 단계 전용) — 모두 G에서 계산
     ===================================================================== */
  /* 승강타 서보 |y| — iface_tail.ELEV_SERVO_Y (b 2050). computeDesign 에 키가 없어 여기 적음 (통합 담당 요청: G.tail.ySvE). 다른 모듈은 window.WIRING_ELEV_SERVO_Y 와 같은 값 */
  const ELEV_SERVO_Y = 154;
  function derive(D) {
    const W = D.wing, F = D.fus, T = D.tail, B = D.boom, L = D.lift, P = D.push, S = D.spar, A = D.aero, X = D.struct, R = D.print, p = D.parts, b = W.b;
    const BOND = !!(F.bond && F.bond.L);                                       // rev3.8 (CR-B1): 동체 조각 3곳 접착 (computeDesign fus.bond)
    const bondWhere = BOND ? ['코 1 ↔ 띠 ↔ 코 2 (x ' + F.hatch.cut + ', 해치 A·B 경계와 같은 분할선)', '코 2 ↔ 중앙 몸체 (중앙 몸체 앞 분할선)', '중앙 몸체 ↔ 꼬리 조각 (중앙 몸체 뒤 분할선)'] : [];   // 분할선 x 는 CAD iface_wing_fus.fus_cuts (b 2050: 207.1 · 414.2 · 650.7)
    const isPi = T.type === 'pi';
    /* --- 뒤 스파 봉 분할 (외측 패널 탈착식) --- */
    const insR = Math.max(15, Math.round(S.wBlk / 2 - 3));
    const rearC = Math.round(2 * (W.yb - S.wBlk / 2 + insR)), rearO = Math.round(S.yEnd - (W.yb + S.wBlk / 2 - insR));
    const cEndC = W.yb - S.wBlk / 2 + S.insC, oStart = W.yb + S.wBlk / 2 - S.insO;   // 중앙 스파 끝 y, 외측 스파 시작 y
    const sockGap = oStart - cEndC;
    /* --- 카본 절단표 (접착 없음: 끼운 뒤 덮는 부품의 나사가 빠짐을 막음) --- */
    const finSparL = Math.round((T.type === 'pi' ? T.zStabCL - T.stabRod / 2 - 2.1 : T.zFinTop - 8) - (B.z + B.r + 2));   // parts.js LfS 와 같은 값
    const stabSparL = Math.round(T.type === 'pi' ? 2 * W.yb : 2 * (W.yb - B.OD / 2 - 2.1));   // parts.js LsS 와 같은 값
    const gearArchL = Math.round(0.64 * F.W + 2 * Math.hypot((F.gear.track - 0.64 * F.W) / 2, F.gear.h) + 20);
    const cut = [
      { n: '중앙 주스파', t: tubeTxt(S.centre), q: 1, L: S.LenC, m: '양 끝에서 ' + S.insC + ' mm 표시 (노드블록 소켓 깊이)' },
      { n: '외측 주스파', t: tubeTxt(S.outer), q: 2, L: S.LenO, m: '안쪽 끝에서 ' + S.insO + ' mm = 착탈 소켓 구간 (사포질 금지)' },
      { n: '뒤 스파 봉 (중앙)', t: 'Ø' + S.rearRod + ' 봉', q: 1, L: rearC, m: '양 끝 ' + insR + ' mm 소켓' },
      { n: '뒤 스파 봉 (외측)', t: 'Ø' + S.rearRod + ' 봉', q: 2, L: rearO, m: '안쪽 끝 ' + insR + ' mm = 착탈 소켓 구간' },
      { n: '붐', t: tubeTxt(B.tube), q: 2, L: B.L, m: '앞끝 x ' + B.x0 + ' 기준으로 N1~N5 위치 표시' },
      { n: '수평꼬리 스파', t: tubeTxt(T.stabSp), q: 1, L: stabSparL, m: '양 끝 ' + X.sockS + ' mm 코너블록 소켓' },
      { n: '핀 스파', t: tubeTxt(T.finSp), q: 2, L: finSparL, m: '아래 끝 ' + X.sockF + ' mm 는 꼬리 조인트 보스 소켓 안' },
      { n: '보조익 토크봉', t: 'Ø2 봉', q: 2, L: Math.round(W.ail.y2 - W.ail.y1 - 20), m: '힌지 앞 4 mm, 조종면 안쪽' },
      (T.nElevServo || 1) > 1
        ? { n: '승강타 힌지봉 반쪽 (D컷)', t: 'Ø3 봉', q: 2, L: Math.round((T.T2[0] + 3 - 2.5) * 10) / 10, m: '반쪽마다 1개 (가운데 y ±2.5 → 핀 조각 소켓). 한쪽 끝 D컷 (토크 전달), 가운데 끝은 구멍이 막힘 — 길이 = iface_tail.elev_rods (CAD 값이 기준)' }
        : { n: '승강타 토크봉', t: 'Ø2 봉', q: 1, L: Math.round(T.bs - T.tFt - 10), m: '두 핀 사이 전체' }
    ];
    if (F.gear.type === 'arch') cut.push({ n: '랜딩기어 아치 (카본판)', t: X.wG + '×' + X.tG + ' 판', q: 2, L: gearArchL, m: '옛 방식 (rev3.3 까지) — 지금 기본은 붐 다리 (REQUIREMENTS 2026-10-08)' });
    else cut.push({ n: '착륙 다리 (붐 다리, 롤랩)', t: tubeTxt(F.gear.legs.tube), q: 4, L: F.gear.legs.h, m: '네 개 같은 길이 (1 m 관 하나로 4개). 끝면 직각, 위 = 엘보 소켓 ' + F.gear.legs.sock + ' · 아래 = 발 소켓 ' + F.gear.legs.footSock + ', 관에 구멍 없음' });
    /* --- 상반각 (요구사항: 0°) --- */
    const dzTip = (b / 2 - W.yb) * Math.tan(W.dih * DEGR);
    const wedge = { L: 200, rise: 200 * Math.tan(W.dih * DEGR) };
    /* --- 마스터 조립 기준대 (동체 기준선 z=0 이 보드와 평행) --- */
    const Z0 = Math.floor(F.zbMin - 30);
    const xA = Math.round(F.xBel0 + 25), xB = Math.round(F.xBel1 - 25);
    const stands = [{ x: xA, h: F.zbAt(xA) - Z0 }, { x: xB, h: F.zbAt(xB) - Z0 }];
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
    const cA1 = 0.25 * W.chord(W.ail.y1);
    const surf = [
      { k: 'ail', n: '보조익', c: cA1, lo: 12, hi: 20, dn: 0.70, note: '아래쪽은 위쪽의 70 % (차동) · 엑스포 30 %', tq: p.tqAil },
      { k: 'ele', n: (T.nElevServo || 1) > 1 ? '승강타 (반쪽 2장, 서보 2 — 같은 방향·같은 각)' : '승강타', c: T.elevC, lo: 10, hi: 15, dn: 1, note: '엑스포 30 %', tq: p.tqEle },
      { k: 'rud', n: '방향타 (2장 같은 방향)', c: T.rudC, lo: 15, hi: 25, dn: 1, note: '엑스포 20 % · VTOL 중에는 쓰지 않음', tq: p.tqRud }
    ];
    surf.forEach(s => { s.mmLo = s.c * Math.sin(s.lo * DEGR); s.mmHi = s.c * Math.sin(s.hi * DEGR); s.mmDn = s.mmHi * s.dn; s.horn = Math.max(10, Math.round(2 * arm * Math.sin(40 * DEGR) / Math.sin(s.hi * DEGR)) / 2); });
    const xSvA = W.xLE + 0.45 * W.chord(W.ail.ym), xSvT = T.xFinLE + 0.35 * T.cfr;
    const zSvR = B.z + 0.4 * T.hf, zSvE = isPi ? T.zFinTop - 30 : B.z + 0.4 * T.hf;
    const xHA = W.xLE + 0.75 * W.chord(W.ail.ym), xHE = T.xs + T.ch - T.elevC, xHR = T.xFinTE - T.rudC;
    const rod = { ail: Math.round(xHA - xSvA - 4), ele: Math.round(Math.abs(xHE - xSvT) - 4), rud: Math.round(xHR - xSvT - 4) };
    const cFC = F.comp.mcu || F.comp.fc;                                         // rev3.8 (CR-E1): 'FC' 자리 = STM32 보드 (해치 밑 왼쪽 벽)
    const xFC = (cFC.x1 + cFC.x2) / 2;
    const nEle = T.nElevServo || 1, ySvE = T.ySvE || ELEV_SERVO_Y, xSvE = (T.xStabRod || T.xs + 0.3 * T.ch) + 20, zSvE2 = T.zm || T.zStabCL;   // 승강타 서보 R/L (수평판 R/L 조각, iface_tail.servo_sites — CAD 값이 기준)
    const lead = {
      ail: up50(W.ail.ym + Math.abs(W.zTube0 - cFC.z1) + Math.abs(xSvA - xFC) + 150),
      rud: up50(W.yb + Math.abs(xSvT - xFC) + (zSvR - B.z) + 150),
      ele: nEle > 1 ? up50(W.yb + Math.abs(xSvE - xFC) + (zSvE2 - B.z) + Math.max(0, W.yb - ySvE) + 150) : up50(W.yb + Math.abs(xSvT - xFC) + (zSvE - B.z) + 150)
    };
    /* --- 나사·인서트 (요구사항: M3 ×8/×12/×20 만, 전부 인서트, 겉면에서 일직선)
           개수는 이 계산기의 분할 수로 낸 추정값. 실제 개수·길이는 CAD 의 cad/out/screw_audit.json 이 기준 --- */
    const cuts = R.cuts || {}, nC = (cuts.C && cuts.C.n) || 3, nO = (cuts.O && cuts.O.n) || 3, nF = (cuts.F && cuts.F.n) || 4, nS = (cuts.S && cuts.S.n) || 3;
    const nGear = F.gear.type === 'arch' ? 2 * X.nBoltGear + 2 : 8;      // rev3.4 붐 다리: 소켓 홈 조임 M3×12 = 엘보 4 + 발 4 (클램프 M3×20 16 은 아래 줄)
    const ins = [
      // [연결부, 개수, 나사 길이, 메모]
      ['중앙 날개 조각 ↔ 중앙 몸체 (겹침 혀)', 4 * Math.max(1, nC - 1), 8, '혀 쪽 인서트, 덮는 쪽 머리 자리'],
      ['외측 날개 조각 이음 · 노드블록 ↔ 외측 패널', 2 * nO * 2, 8, '패널 1개당 ' + 2 * nO + '개'],
      ['노드블록 붐 클램프 캡', 2 * 2 * X.nBoltClamp, 8, '아래에서 위로 일직선 (캡 → 블록 인서트)'],
      ['동체 조각 이음 (겹침 혀)', BOND ? 0 : 4 * Math.max(1, nF - 1), 8, '중앙 몸체 앞·뒤'],   // rev3.8 (CR-B1): 접착 이음 → 나사 0 (아래 '접착 이음' 줄)
      [BOND ? '해치 토글 걸쇠 2개 (본체 2 + 걸이판 2 씩, CR-H2)' : '해치 앞 혀 · FC 판 · GPS 판', BOND ? 2 * 4 : 4 + 4, 8, BOND ? '걸쇠 본체 → 동체(코 2) 인서트, 걸이판 → 해치 B 인서트. 옆 겉면 법선으로 곧게 (screw id latch_*)' : '해치는 자석, FC·GPS 판은 나사'],
      ['GPS 판', BOND ? 4 : 0, 8, '날개 위 마스트 판'],
      ['서보 덮개 (날개 2 · 꼬리 ' + (2 + nEle) + ')', 4 * 2 + 2 * (2 + nEle), 8, '덮개는 겉면과 같은 높이. 꼬리: 승강타 ER/EL + 방향타 R/L, 2개씩'],
      ['꼬리 조인트 ↔ 붐 플러그 · 핀 뿌리', 2 * 2 + 2 * 2, 8, '좌·우 각 4'],
      ['수평판 ↔ 핀 코너 (∩ 꼬리)', isPi ? 2 * 2 : 0, 12, '수평판 조각 수 ' + nS],
      ['푸셔 방화벽 ↔ 꼬리 셸', 4, 12, '알루미늄 모터 마운트는 동봉 나사로 방화벽에'],
      [F.gear.type === 'arch' ? '랜딩기어 마운트 · 발' : '붐 다리 소켓 · 발', nGear, 12, F.gear.type === 'arch' ? '아치 ' + X.nBoltGear + '개 × 2 + 쐐기 2' : '붐 다리 소켓 홈 조임 (엘보 4 + 발 4)'],
      ['붐 다리 안장 엘보 (위 반쪽 → 아래 반쪽 인서트)', F.gear.type === 'arch' ? 0 : 16, 20, '엘보 4곳 × 4, 위에서 아래로 (3-8c)']
    ].filter(q => q[1] > 0);
    const bondRows = BOND ? [['동체 조각 접착 이음 3곳', 0, 0, '나사 없음 — 2액 에폭시 30분형, 슬리브 ' + F.bond.t + ' × 겹침 ' + F.bond.L + ', 틈 ' + F.bond.gap + ' (임시)']] : [];
    const insTotal = ins.reduce((s, q) => s + q[1], 0);
    const byLen = REQ.screws.map(Lm => [Lm, ins.filter(q => q[2] === Lm).reduce((s, q) => s + q[1], 0)]);
    const perInsN = Math.max(X.R2, X.R3) / Math.max(1, X.nBoltClamp);      // 붐 클램프 인서트 1개 극한 하중 (N)
    /* --- 작업대 · 높이 확인 받침 (PLA) --- */
    const boardL = up50(D.overall.len + 150), boardW = up50(2 * W.yb + 2 * B.r + 250), boardO = up50(W.so + 150);
    const jigG = Math.round(2 * 70 * 40 * 6 * 1.24 * 0.6 / 1000 * 4 + 4 * 50 * 40 * 20 * 1.24 * 0.25 / 1000);
    /* --- 출력물 무게·시간 (공식 추정 → 3-2 에서 슬라이서 값으로 교체) --- */
    const plaG = q => q.mat === 'PLA' ? q.g : Math.round((q.v || q.g) * 1.24);          // 옛 재료로 계산된 부품도 PLA 로 환산
    const est = R.parts.map(q => { const g = plaG(q), shell = SHELL.includes(q.k); return { k: q.k, n: q.n, q: q.q, how: q.how, g, h: +(g / (shell ? REQ.shellGph : REQ.blockGph)).toFixed(1), shell }; });
    const pm = est.reduce((s, q) => s + q.g, 0);
    const printH = Math.round(est.reduce((s, q) => s + q.h, 0));
    const ph = k => (R.parts.find(q => q.k === k) || { h: 0, g: 0, q: 0 });
    const Tmot = p.Tmax || 31.9;                                              // 리프트 모터 1개 최대추력 (N)
    return {
      insR, rearC, rearO, cEndC, oStart, sockGap, cut, finSparL, stabSparL, gearArchL,
      dzTip, wedge, Z0, stands, xVb, hgt, incRoot, incTip, diagNode,
      arm, wire, surf, xSvA, xSvT, zSvR, zSvE, xHA, xHE, xHR, rod, lead, xFC, cFC, nEle, ySvE, xSvE, zSvE2, bondRows, bondWhere,
      BOND, ins, insTotal, byLen, perInsN, boardL, boardW, boardO, jigG, est, pm, printH, ph, isPi, Tmot
    };
  }

  /* =====================================================================
     렌더
     ===================================================================== */
  function render_assembly(G, inputs) {
    const D = G, W = D.wing, F = D.fus, T = D.tail, B = D.boom, L = D.lift, S = D.spar, A = D.aero, X = D.struct, R = D.print, p = D.parts, b = W.b, PR = D.PR || R.P || {};
    const Q = derive(D);
    const c = v => `<span class="a-v">${typeof v === 'number' ? f(v, Number.isInteger(v) ? 0 : 1) : v}</span>`;
    const chk = items => `<div class="a-chk"><div class="a-chkh">확인 체크리스트</div>${items.map(t => `<label><input type="checkbox"> <span>${t}</span></label>`).join('')}</div>`;
    const ol = items => `<ol class="a-steps">${items.map(i => `<li>${i}</li>`).join('')}</ol>`;
    const isNum = x => typeof x === 'number' || /^[sd.,-–/×+±~()%°≤≥:mkgh·]*$/.test(String(x).replace(/<[^>]*>/g, '').replace(/mm|kg·cm|kg|°/g, ''));
    const tbl = (head, rows, cls) => `<div class="a-tw"><table class="a-t${cls ? ' ' + cls : ''}"><tr>${head.map((h, i) => `<th${i === 0 ? ' class="l"' : ''}>${h}</th>`).join('')}</tr>${rows.map(r => `<tr>${r.map((x, i) => `<td${(i === 0 || !isNum(x)) ? ' class="l"' : ''}>${x}</td>`).join('')}</tr>`).join('')}</table></div>`;
    const a = (u, t) => `<a href="${u}" target="_blank" rel="noopener">${t}</a>`;
    const ins = `구멍 Ø${REQ.insHole} + 입구 챔퍼 ${REQ.insChamfer} mm, 막힌 깊이 ${REQ.insDepth}, 보스 외경 ≥ ${REQ.boss}`;
    let h = STYLE;
    h += `<div class="asm">`;

    /* ================= 1단계 : 형상 ================= */
    h += `<h2 class="a-h2"><span class="a-stage">1단계</span> 형상 — CAD 결과 검토 순서</h2>`;
    h += `<p class="a-note">형상은 <code>design/cad</code> 의 build123d 코드 CAD 가 만듭니다 (DECISIONS 2026-10-04). 아래 순서대로 위쪽 문서의 그림과 CAD 결과(<code>cad/out</code>)를 나란히 놓고 숫자를 대조하세요. 숫자는 지금 입력값(날개폭 ${c(b)} mm, VTOL ${c(D.I.mVtol)} kg) 기준이며 입력을 바꾸면 같이 바뀝니다. 고정 요구사항: 평평한 직사각형 날개(상반각 0°), 날개 뿌리 + 동체 중앙부 = 한 출력물(중앙 몸체), 전부 일반 PLA, M3 나사 + 열압입 인서트. ${Q.BOND ? '<b>rev3.8 예외: 동체 조각 이음 3곳만 에폭시 접착</b> (CR-B1, 날개·꼬리·카본은 그대로 접착 없음). 해치는 넓은 해치 A·B + 구입 토글 걸쇠 2개 (CR-H1·H2). 비행 제어는 폰 + STM32 (CR-E1).' : '접착 없음.'}</p>`;
    const s1 = [
      ['s0', '0-1 절', '입력값·핵심 수치·검증표 확인', `빨간 “불량” 항목이 없어야 시작. 날개 면적 ${c(f(W.Sdm2, 1))} dm², AR ${c(f(W.AR, 2))}, 정안정 여유 ${c(f(100 * A.SM, 1))} %`],
      ['s1', '1-1 절', '전체 3면도로 형상 익히기', `전체 길이 ${c(D.overall.len)}, 높이 ${c(f(D.overall.height))}, CG x ${c(A.xCG)}`],
      ['s6', '1-2 절', '매개변수 표 · 익형 CSV 대조', `CAD 입력(geom.py 캐시)과 같은지 확인`],
      ['s2', '1-3 절', '동체 + 중앙 몸체', `길이 ${c(F.L)}, 폭 ${c(F.W)}, 높이 ${c(F.H)}. 날개 뿌리는 중앙 몸체와 한 덩어리`],
      ['s3', '1-4 절', '주익 (중앙 + 외측 패널)', `시위 ${c(W.cr)}, 스파 x ${c(f(W.xTube))}, 설치각 ${W.inc0}° → ${W.incTip}°, 상반각 ${W.dih}°`],
      ['s5', '1-5 · 1-5b 절', '붐 · 노드블록 · 모터 마운트(구매품)', `붐 ${tubeTxt(B.tube)} 길이 ${c(B.L)}, 노드 ${c(S.wBlk)}×${c(S.lBlk)}, 모터 x ${c(L.xf)} / ${c(L.xr)}`],
      ['s4', '1-6 절', '꼬리 (' + (Q.isPi ? '∩' : 'U') + ')', `수평판 ${T.afS} ${c(T.bs)}×${c(T.ch)}, 핀 높이 ${c(T.hf)}, 꼬리 조인트 ${c(T.jointL)}`],
      ['g1-gear', '1-7 절', '랜딩기어', F.gear.type === 'arch' ? `아치 2개 x ${c(F.gear.x1)} / ${c(F.gear.x2)}, 발 간격 ${c(F.gear.track)}` : `붐 다리 4개 ${tubeTxt(F.gear.legs.tube)} 길이 ${c(F.gear.legs.h)}, 엘보 x ${F.gear.legs.x.join(' / ')} (3-8c)`],
      ['g1-clr', '1-8 절', '간섭 검사 (프롭 원판)', `푸셔↔리프트 디스크 ${c(f(D.clr.pushDisk, 1))}, 뒤 디스크↔핀 ${c(f(D.clr.rearDiskFin, 1))}, 푸셔 지면 ${c(f(D.clr.pushGround, 1))} mm`],
      ['sP', '3-0 절', '출력용 분할 · 3MF', `분할 조각 ${c(R.nParts)}개, 조각 최대 240 mm`],
      ['s8', '4-A 절', '무게 예산·배터리 위치 확인', `추정 VTOL ${c(f(p.mVest, 2))} kg, 배터리 중심 x ${c(f(p.xBat))}`]
    ];
    h += flowSvg(s1);
    h += tbl(['순서', '볼 절 (누르면 이동)', '검토 작업', '끝났을 때 확인할 숫자'], s1.map((r, i) => [`<b>${i + 1}</b>`, `<a href="#${r[0]}" data-render="${r[1].split(' ')[0]}">${r[1]}</a>`, r[2], r[3]]), 'a-left');
    h += `<div class="a-box"><b>CAD 부품 이름 (cad/out/manifest.json) — 3단계 표와 같은 이름</b><pre class="a-pre">Quadplane
├─ 동체 (rev3.8) ─ fus_nose_1 · fus_bond_band_x207 (접착 띠) · fus_nose_2 · fus_centre (중앙 몸체 = 날개 뿌리 일체) · fus_tail · fus_firewall
│                 · fus_hatch_A · fus_hatch_B (넓은 해치, CR-H1) · fus_phone_holster · fus_mcu_mount (전자장비 받침, 이름은 동체 담당 제안) · 배터리 트레이
├─ 주익          ─ wing_CR/CL · wing_NR/NL · wing_OR1~3 / wing_OL1~3 · ail_R1~3 / ail_L1~3 · servo_cover_R/L · horn_ail_R/L
├─ 노드          ─ node_clamp_main/rear_R/L · node_cap_main/rear_R/L · node_spar_ring_in/out_R/L · node_boom_nose_R/L
├─ 꼬리 (21조각) ─ tail_stab_C/R/L · tail_elev_in_R/L · tail_elev_out_R/L · tail_fin_R/L · tail_rudder_R/L · tail_boom_plug_R/L
│                 · tail_servo_cover_ER/EL (승강타) · tail_servo_cover_R/L (방향타) · tail_rod_cap_R/L · tail_rod_cap2_R/L   + 혼 horn_ele_R/L · horn_rud_R/L
├─ 착륙장치      ─ gear_elbow_{front,rear}_{low,cap}_{R,L} · gear_foot_{front,rear}_{R,L} (붐 다리, rev3.4) · gear_fair_{front,rear}_{R,L} (다리 유선형 덮개, rev3.6)
└─ 구매품        ─ 카본 스파·붐·봉 · 리프트 모터 마운트 ×4 · 푸셔 알루미늄 마운트 · M3 인서트 · M3×8/12/20 · 토글 걸쇠 ×2 · 2액 에폭시 (동체 이음, CR-B1) · 폰 S24 · STM32 보드</pre>
<p class="a-note">이름은 <code>iface_split.part_list_rev38()</code> 기준입니다. 실제 <code>manifest.json</code> 이름 바꾸기는 rev3.8 4단계 통합 빌드에서 하므로, 그 전 산출물에는 옛 이름(tail_joint_*, fus_hatch, fus_coupler_x207, horn_ele)이 남아 있을 수 있습니다.</p></div>`;
    h += chk([`CAD 측정: 날개 끝~끝 ${c(b)} ±1, 동체 길이 ${c(F.L)} ±1, 붐 중심 간격 ${c(W.bc)} ±0.5`,
      `manifest.json: 모든 부품 material = PLA, fits_bed = true (240 × 240 × 240 이내, 대각 배치 없음)`,
      `screw_audit.json: 나사 길이 8 / 12 / 20 만, 위반 0`,
      `인서트 구멍 = ${ins}; 나사 관통 Ø${REQ.clrHole}, 머리 자리 Ø${REQ.headD} × ${REQ.headH}`,
      `겉면 돌출 없음 (착륙장치·붐·모터·프롭·피토관 제외${Q.BOND ? ' · 해치 토글 걸쇠 2개 6.5 mm — REQUIREMENTS 13행 예외 (CR-H2)' : ''}), 해치는 동체 면과 같은 높이`]);

    /* ================= 3단계 : 출력·조립 ================= */
    h += `<h2 class="a-h2"><span class="a-stage">3단계</span> 출력 · 조립 (PLA · 나사${Q.BOND ? ' + 동체 접착 3곳' : '만 · 접착 없음'})</h2>`;
    const asmH = STEPS_H.reduce((s, q) => [s[0] + q[0], s[1] + q[1]], [0, 0]), nCure = STEPS_H.reduce((s, q) => s + (q[2] || 0), 0);
    const massSt = Q.pm <= REQ.massTarget[1] ? (Q.pm >= REQ.massTarget[0] ? '목표 안' : '목표보다 가벼움') : '목표 초과';
    h += `<div class="a-cards">
      <div class="a-card"><div class="k">출력 부품</div><div class="v">${R.nParts}개</div><div class="s">+ 높이 확인 받침 약 ${Q.jigG} g</div></div>
      <div class="a-card"><div class="k">출력물 무게 (공식 추정)</div><div class="v">${f(Q.pm)} g</div><div class="s">목표 ${REQ.massTarget[0]}~${REQ.massTarget[1]} g · ${massSt} · 슬라이서로 다시 (3-2)</div></div>
      <div class="a-card"><div class="k">출력 시간 (공식 추정)</div><div class="v">${f(Q.printH)} h</div><div class="s">셸 ${REQ.shellGph} g/h · 블록 ${REQ.blockGph} g/h · 하루 16 h 면 약 ${f(Math.ceil(Q.printH / 16))}일</div></div>
      <div class="a-card"><div class="k">손 작업 시간</div><div class="v">${asmH[0]}~${asmH[1]} h</div><div class="s">${nCure ? '+ 동체 접착 경화 24 h × ' + nCure + '회 (한 번에 이음 하나)' : '접착 없음 → 경화 대기 없음'}</div></div>
      <div class="a-card"><div class="k">M3 열압입 인서트</div><div class="v">${Q.insTotal}개</div><div class="s">추정 · 예비 포함 ${up10(Q.insTotal * 1.3)}개 구매</div></div>
      <div class="a-card"><div class="k">M3 나사 (3종만)</div><div class="v">${Q.byLen.map(q => '×' + q[0]).join(' · ')}</div><div class="s">${Q.byLen.map(q => '×' + q[0] + ' ' + q[1] + '개').join(' · ')}</div></div></div>`;
    h += `<div class="a-box"><b>3단계의 순서</b> — ① 시편으로 먼저 확인 (3-0) → ② 슬라이서 설정 확정 (3-1) → ③ 슬라이서로 무게·시간 다시 내기, 예산 확인 후 <b>출력 동결</b> (3-2) → ④ 전체 출력, 인서트 압입 (3-3) → ⑤ 나사 조립 (3-4 ~ 3-9)${Q.BOND ? ' — 동체는 <b>전자장비를 먼저 넣고 벤치 시험한 뒤 접착</b> (3-9 의 5·6번, 3-11)' : ''}. 실물 확인 없이 최종 기체를 바로 뽑지 않습니다 (감사 개선 5번, ${a(SRC.apBuild, 'ArduPilot 쿼드플레인 제작')}).</div>`;

    /* ---- 3-0 시편 ---- */
    h += `<h3 class="a-h3" id="a-coupon">3-0. 시편 먼저 — 전체 기체 출력 전에 실물로 답하기</h3>`;
    h += `<p class="a-note">아래 시편은 <b>본 출력과 같은 프린터 · 같은 PLA · 같은 슬라이서 설정(3-1)</b>으로 뽑습니다. 시편을 다른 설정으로 뽑으면 결과를 옮겨 쓸 수 없습니다. 모든 시편은 저울(1 g)로 무게, 슬라이서 예상 시간과 실제 시간을 같이 적습니다.</p>`;
    const tq = f(Q.perInsN * 1.5);
    h += tbl(['시편', '출력할 것', '잴 것', '합격 기준', '결과를 반영할 곳'], [
      ['<b>T1</b> 인서트 구멍', `작은 블록에 보스 Ø${REQ.boss} 구멍 Ø4.0 / 4.1 / 4.2 / 4.3 (챔퍼 1, 깊이 ${REQ.insDepth}). <b>세로 구멍</b>(출력 Z 축) 4개 + <b>가로 구멍</b>(벽에 난 구멍, 세워 뽑는 날개와 같은 방향) 4개`, '인서트가 똑바로 들어가는지, 표면 높이, 버(구멍 바닥에 밀린 플라스틱), M3×8 를 5회 풀고 조인 뒤 헛돎', `세로·가로 각각 “똑바로 · 표면 0 ~ −0.3 mm · 헛돎 없음” 인 가장 작은 지름. CNC Kitchen 시험에서 출력 구멍은 Ø4.2 가 가장 강했음 (${a(SRC.cncStr, 'CNC Kitchen')})`, 'CAD 인서트 구멍 지름 (세로 · 가로 따로). 요구사항 값 Ø4.2 와 다르면 CHANGE_REQUESTS.md 에 기록'],
      ['<b>T2</b> 보스 단면', 'T1 블록을 보스 가운데로 톱으로 자름 (또는 같은 보스를 셸 부품 프로파일로 한 번 더)', '구멍 벽과 보스 바깥 벽 사이가 꽉 찼는지 (빈 줄·틈)', '빈 틈 없음. 슬라이서 미리보기에서도 보스 높이 가운데 층이 꽉 참', '3-1 모디파이어 설정 확정'],
      ['<b>T3</b> 카본 끼움 링', `튜브 외경 Ø${[...new Set([S.centre.D, S.outer.D, S.rearRod, B.OD, T.stabRod, T.finRod])].sort((x, y) => x - y).join(' / Ø')} 각각 +0.1 / +0.2 / +0.3 / +0.4 링 (세로·가로)`, '손으로 밀어 들어가는지, 흔들림', '고정 구멍: 손으로 들어가고 흔들림 없음 · 착탈 구멍: 손으로 빼고 꽂을 수 있음', 'CAD 슬리브·소켓 지름'],
      ['<b>T4</b> 날개 이음', '중앙 몸체 ↔ 바깥 날개 조각 이음부를 양쪽 각 약 60 mm 만 잘라 출력 (겹침 혀 · 머리 자리 · 스파 구멍 포함)', '나사가 겉면에서 일직선으로 들어가는지, 머리 높이, 이음 틈, 스파 끼움, 무게', `머리가 겉면과 같은 높이 (±0.2), 이음 틈 ≤ 0.3, 손으로 비틀어 유격 없음, 나사 5회 풀고 조여도 헛돎 없음`, 'CAD 혀 두께·나사 길이 (8/12/20 중 무엇이 맞는지)'],
      ['<b>T5</b> 노드 클램프', '틈 시편 <code>design/cad/out_tools/stl/tool_clamp_coupon_upper</code> + 캡 <code>_g03_cap · _g08_cap · _g12_cap</code> (+ 핀 시편 <code>_pin_cap</code>), 그다음 실물 <code>node_clamp_main_R</code> + <code>node_cap_main_R</code> 1세트', '조인 뒤 남는 분할면 틈 (필러 게이지), 24 시간 뒤 틈 · 표시선, 미끄럼 비틀림, 무게·시간', `24 시간 뒤 남는 틈 ≥ 0.2, 홈·나사 둘레 균열 없음, 붐이 손 힘으로 돌지 않음, 무게 ≤ 모델 × 1.10. 모터 1개 최대추력 × 1.5 (≈ ${f(Q.Tmot * 1.5 / 9.81, 1)} kg) 를 1분 매달아 미끄러짐 없음 (3-8b A)`, '틈 · 붐 실측 지름 → 통합 담당 (iface_wing_node.CLAMP_SPLIT_GAP · BOOM_OD_MEASURED, 다음 리비전)'],
      ['<b>T6</b> 꼬리 이음', '<code>tail_boom_plug_R</code> + 붐 토막 (구멍 tail1 · tail2 를 지그로)', '붐에 끼움, M3×12 체결, 핀 포드 끼움', '손으로 밀어 들어가고 흔들림 없음, 나사 5회 풀고 조여도 헛돎 없음', 'CAD 꼬리 이음 치수'],
      ['<b>T7</b> 날개 외피 3 %', '날개 조각 하나 (<code>wing_OR3</code> 가 가장 작음) — 같은 3 % 설정', '손가락 누름 (10 N) 자국, 앞전 · 윗면 처짐, 무게', '10 N 누름에 영구 자국 없음, 손으로 잡고 비틀 때 갈라짐 없음, 무게 ≤ 모델 × 1.10 (기준은 추정 — design/test/coupons.md C5)', '3 % 가 약하면 벽 2줄 (+38 % 무게) — 통합 담당 · 사용자 결정'],
      ['<b>T8</b> 붐 다리 엘보', '<code>gear_elbow_front_low_R</code> + <code>gear_elbow_front_cap_R</code> + <code>gear_foot_front_R</code> + 다리 관 · 붐 토막 (legF 구멍)', '다리 끝에 옆 힘을 걸어 엘보가 붐에서 도는 토크, 소켓 미끄럼', '설계 옆 힘에서 돌지 않음, 균열 없음 (값 · 방법 design/test/coupons.md C7)', '엘보 핀 · 클램프 (3-8c)']
    ].concat(Q.BOND ? [
      ['<b>T9</b> 동체 접착 링 (rev3.8, <b>사용자 할 일</b>)', '<code>design/cad/coupons/</code> <code>coupon_bond_A10-12 · A15-12 · A20-12 · A15-6 · A15-9</code> (R/S 쌍) + <code>coupon_bond_C0_control</code>. 동체와 같은 설정, 단면이 바닥에 오게 세워서', '① 마른 끼움 (손힘으로 끝까지 · 흔들림 · 종이 틈 8곳) ② 3-11 순서로 에폭시 접착, 24 h 뒤 폭 10 mm 띠로 잘라 물 1 L 씩 매달아 끊기 — 끊긴 무게 · 끊긴 곳', `힘 없이 끝까지 들어가는 가장 작은 틈. 접착 띠 평균 ≥ 대조 × 0.8 (대조 약 14 kg, 추정), 계면 파괴 ≤ 20 %`, `<code>fus_common.BOND_GAP</code> (지금 ${F.bond.gap}, <b>임시</b> [확인 필요 Q5]) · <code>BOND_L</code> ${F.bond.L} → 통합 담당. 결과는 PROGRESS.md '사용자 할 일'`],
      ['<b>T10</b> 해치 A 앞 혀', '<code>coupon_hatch_nose_fixed</code> + <code>coupon_hatch_nose_hatch</code>', '해치 쪽을 8° 이하로 기울여 혀를 지붕 덧판 밑에 넣고 내리기 → 들림 · 흔들림 · 걸림, 뒤로 6 mm 빼서 빠지는지', '걸림 없이 들어가고, 닫으면 손으로 들어도 안 들림', '<code>fus_common.HATCH_NOSE_TONGUE</code> 틈 0.5'],
      ['<b>T11</b> 걸쇠 자리', '<code>coupon_latch_fuselage</code> + <code>coupon_latch_hatch</code> + 실물 토글 걸쇠 1개', '걸쇠를 M3×8 + 인서트로 달고 잠그기: 두 판이 당겨 붙는지(행정), 구멍 위치, 레버가 열리는 공간', '잠그면 틈 0, 손으로 열고 닫기 쉬움, 보스 균열 없음', '<code>fus_common.LATCH</code> (피치 8.5 / 10.5, 잠금 거리 31.1, 행정)']
    ] : []));
    h += `<div class="a-box"><b>출력 동결 조건 (G-B)</b> — T1~T8 모두 합격${Q.BOND ? ' (T9~T11 은 사용자가 나중에 하는 시편 — 결과 전에는 임시값으로 진행하고, 결과가 나오면 값을 바꿔 해당 조각만 다시 출력)' : ''} · 슬라이서 재산출 출력물 무게 ≤ 목표 상한 × 1.05 (= ${f(REQ.massTarget[1] * 1.05)} g) · CAD screw_audit 위반 0. 셋 다 맞으면 CAD 에 태그를 달고 전체를 출력합니다. 하나라도 안 맞으면 CAD 를 고치고 해당 시편만 다시 뽑습니다.</div>`;
    h += `<div class="a-box"><b>단계별 시험 계획</b> — 시편 출력 목록 · 잴 것 · 합격 기준 · 무게 비교 · 모터/ESC 벤치 · 테더 호버 · 착륙 다리 낙하 시험 · 첫 비행 점검표는 <code>design/test/TEST_PLAN.md</code> 와 <code>design/test/coupons.md</code> 에 한곳으로 모았습니다.</div>`;
    h += `<p class="a-note">밀도 보정: T4·T5 의 실측 무게 ÷ CAD 부피로 실제 g/cm³ 를 구해 무게 추정 계수를 고칩니다 (단일벽 셸은 벽 두께 ${R.tW} mm 를 캘리퍼로 같이 잼).</p>`;

    /* ---- 3-1 슬라이서 설정 ---- */
    h += `<h3 class="a-h3" id="a-slicer">3-1. 슬라이서 설정 — 일반 PLA 하나, 프로파일 (날개 3 % · 블록 5 % · 셸) + modifier 100 %</h3>`;
    const warn = [];
    const mats = [...new Set(R.parts.map(q => q.mat))].filter(m => m !== 'PLA');
    if (mats.length) warn.push(`계산기(computeDesign)가 아직 PLA 가 아닌 재료(${mats.join(', ')})를 쓰는 부품이 있습니다 → 요구사항대로 전부 PLA 로 출력하고, 무게는 PLA 밀도 1.24 로 바꿔 계산했습니다.`);
    (R.chk || []).filter(q => q.st !== 'g').forEach(q => warn.push(`${q.name}: ${q.val} — ${q.rule}`));
    if (warn.length) h += `<div class="a-warn"><b>출력 전 주의</b><ul>${warn.map(w => `<li>${w}</li>`).join('')}</ul></div>`;
    h += tbl(['프로파일', '쓰는 부품', '설정 (PrusaSlicer 기준 이름)', '근거'], [
      ['<b>A. 날개 (자이로이드 3 %)</b>', '날개 조각 <code>wing_C*/N*/O*</code> · 보조익 <code>ail_*</code> · 꼬리 수평판 <code>tail_stab_*</code> (rev3.3)', `꽉 찬 외형 모델 · 벽 <b>1줄</b> (0.45) · 위 5 / 아래 3층 · 채움 <b>자이로이드 3 %</b> (DECISIONS 2026-10-08, rev3.3 까지 5 %) · 층 0.2 · 세워 출력 · 브림 8 · 서포트 없음. 벽 2줄은 무게 +38 %`, '<code>design/cad/cadlib.py</code> SLICER_PROFILES[wing] · <code>design/cad/print_list.html</code>'],
      ['<b>B. 블록 / 착륙장치 (자이로이드 5 %)</b>', '노드 클램프·캡·스파 고리 · 붐 앞 마개 · 꼬리 붐 플러그·봉 마개 · 서보·피토 덮개 · 혼 · 붐 다리 엘보 <code>gear_elbow_*</code> · 발 <code>gear_foot_*</code> · 방화벽 · FC 판', `꽉 찬 외형 모델 · 벽 3줄 (manifest 값, 하중 큰 곳은 3~5) · 위 5 / 아래 3층 · 채움 <b>자이로이드 5 %</b> · 인서트 보스·클램프 홈·소켓·핀 둘레는 <code>__mod100.stl</code> modifier 로 100 %`, '<code>cadlib.py</code> SLICER_PROFILES[block] · manifest <code>slicer_profile</code>'],
      ['<b>A2. 셸 · 단일벽 (rev3 유지)</b>', '꼬리 핀·굽힘·포드 <code>tail_fin_*</code> · 동체 외피 <code>fus_nose_*</code> <code>fus_centre</code> <code>fus_tail</code> · 해치 <code>fus_hatch_A/B</code> · 접착 띠 <code>fus_bond_band_x207</code> (셸, 벽 2 — 접착 슬리브는 꽉 찬 3줄) / 승강타·방향타 <code>tail_elev_*</code> <code>tail_rudder_*</code> · 다리 유선형 덮개 <code>gear_fair_*</code> (단일벽 0.45, 덮개는 위/아래 층 0)', `모델 속이 이미 비어 있음 → 벽 2줄 (단일벽 파트는 1줄) · 채움 0 % (꼬리 굽힘·포드 아랫면만 tree 서포트 + 브림 8). 일반 PLA 단일벽이며 vase(나선) 모드는 쓰지 않음 · 힌지 띠·혼 자리·보스는 modifier 100 %`, a(SRC.lab, '3DLabPrint 셸 설정 (참고)')],
      ['<b>C. 보스 모디파이어</b>', '<b>모든 부품의 모든 인서트 보스</b> (모든 프로파일)', `보스마다 원기둥 모디파이어 Ø12 (보스 Ø${REQ.boss} + 2), 높이 = 보스 높이 + 1 → 그 안에서 벽 3 이상 + 채움 100 % (+ 위·아래 솔리드 3층)`, a(SRC.insGuide, '인서트 당김 강도는 보스 둘레 솔리드 양에 좌우')]
    ]);
    h += `<div class="a-warn"><b>중요 — 채움 0 % 인 셸·단일벽(프로파일 A2)에서는 임계 면적 설정이 듣지 않습니다.</b> PrusaSlicer 는 “Solid infill threshold area” 를 <b>채움 밀도가 0 보다 클 때만</b> 적용합니다 (소스 코드 ${a(SRC.prusaSrc, 'LayerRegion.cpp: <code>fill_density.value &gt; 0</code> 조건')}). 3DLabPrint 식 셸 설정은 채움 0 % 이므로, 이 설정만 믿으면 보스가 바깥 1줄 + 구멍 1줄로만 나오고 가운데가 비어서 인서트가 빠집니다. → <b>모든 부품에 CAD 가 내보낸 modifier(<code>__mod100.stl</code>, C)</b>를 씁니다. OrcaSlicer·Bambu Studio 의 같은 기능(“minimum sparse infill threshold”)도 듣지 않는다는 보고가 있어 (${a(SRC.orcaBug, 'OrcaSlicer #6750')}) 모디파이어가 확실합니다.</div>`;
    h += ol([
      `CAD 가 파트마다 modifier 볼륨 <code>design/cad/out/stl/&lt;파트&gt;__mod100.stl</code> 을 함께 내보냅니다 (인서트 보스·클램프 홈·혀·너클·소켓). 슬라이서에서 본 파트를 불러온 뒤 <b>오른쪽 클릭 → 부품/modifier 추가 → 파일</b>로 같은 원점에 얹고 채움 100 % · 벽 3 이상으로 둡니다. 파일이 없는 부품만 손으로 Ø12 원기둥을 놓습니다.`,
      `슬라이스 후 미리보기에서 보스 높이 가운데 층을 골라 구멍 둘레가 꽉 찼는지 봅니다 (T2 와 같은 확인).`,
      `인서트 구멍에는 티어드롭(뾰족 지붕)을 쓰지 않습니다. 가로 구멍 지름은 T1 의 가로 결과를 씁니다 (가로 구멍은 위쪽이 처져 작아짐, ${a(SRC.cnc, 'CNC Kitchen')}).`,
      `밝은 색 PLA 를 씁니다. PLA 는 50~60 °C 부터 물러지므로 햇볕 아래 차 안 보관 금지.`
    ]);
    const POST = {
      wing: '실밥 정리 → 이음 혀 면을 유리판 위 #240 으로 평탄화 → 스파 구멍에 튜브를 돌려 넣어 확인 → 인서트 압입 → 무게 기록',
      fus: Q.BOND ? '접착 슬리브 마른 끼움 확인 (접착은 3-9 의 6번), 해치 A·B 가 턱에 같은 높이로 앉는지, 걸쇠 인서트 압입, 무게 기록' : '겹침 혀 맞춤 확인, 해치가 턱에 같은 높이로 앉는지, 인서트 압입, 무게 기록',
      stab: '세워 출력 후 층 밀림 검사, 이음면 평탄화, 인서트 압입', fin: '뿌리면 평탄화, 스파 구멍 Ø' + f(T.finRod + 0.2, 1) + ' 드릴로 손 리밍',
      fin2: '인서트 압입 (3-3)',
      node: `소켓 Ø${f(S.centre.D + 0.2, 1)} / Ø${f(S.outer.D + 0.3, 1)} / Ø${f(S.rearRod + 0.2, 1)} 손 리밍, 붐 클램프 Ø${f(B.OD + 0.2, 1)}, 인서트 압입`,
      fj: `붐 슬리브 Ø${f(B.OD + 0.2, 1)} 리밍, 핀 스파 소켓 Ø${f(T.finRod + 0.2, 1)} 깊이 ${X.sockF}, 인서트 압입`,
      fw: '알루미늄 마운트 구멍 맞춤, 인서트 4', misc: '인서트 압입'
    };
    h += tbl(['부품', '수량', '프로파일', '출력 방향', '출력 후', '무게 g (추정)', '시간 h (추정)'],
      Q.est.map(q => [q.n, q.q, q.shell ? 'A 셸 + C' : 'B 블록 + C', q.how, POST[q.k] || '인서트 압입', q.g, f(q.h, 1)]), 'a-small');
    h += `<p class="a-note">무게 = CAD 계산 부피 × PLA 1.24, 시간 = 무게 ÷ (셸 ${REQ.shellGph} g/h, 블록 ${REQ.blockGph} g/h). 얇은 벽 PLA 출력 실적이 대략 10~12 g/h 라서 그 값을 썼습니다 (감사 printing.md 4). <b>둘 다 공식 추정</b>이라 3-2 에서 슬라이서 값으로 바꿉니다.</p>`;

    /* ---- 3-2 슬라이서 재산출 ---- */
    h += `<h3 class="a-h3" id="a-reslice">3-2. 슬라이서로 무게 · 시간 다시 내기 (출력 동결 전 필수)</h3>`;
    h += ol([
      `CAD 출력 <code>cad/out/stl/*.stl</code> 을 3-1 프로파일(A 또는 B) + 보스 모디파이어(C)로 모두 슬라이스해 프로젝트(3MF)로 저장합니다.`,
      `PrusaSlicer 는 명령줄로 한 번에 돌릴 수 있습니다: <code>prusa-slicer --export-gcode --load shell.ini --output part.gcode part.stl</code> (${a(SRC.prusaCli, 'PrusaSlicer CLI')}). G-code 끝의 <code>; filament used [g]</code> 와 <code>; estimated printing time (normal mode)</code> 두 줄을 부품별로 모읍니다. Bambu Studio 를 쓰면 슬라이스 화면의 무게·시간을 아래 표에 옮겨 적습니다.`,
      `아래 표의 빈 칸을 채워 공식 추정과 비교합니다. 합계가 <b>${f(REQ.massTarget[1] * 1.05)} g (목표 상한 × 1.05)</b> 를 넘으면 출력하지 말고 CAD 를 줄입니다 (셸 두께·노드블록 채움·꼬리 블록).`,
      `T4·T5 시편의 저울 무게 ÷ 슬라이서 무게 = 보정 계수. 전체 합계에 곱해 최종 예상으로 씁니다.`,
      `확정한 무게·시간을 무게 예산(4-A 절)과 일정에 반영하고, 슬라이서 버전·프로파일 파일을 CAD 태그와 같이 보관합니다.`
    ]);
    h += tbl(['부품', '공식 g', '공식 h', '슬라이서 g', '슬라이서 h', '실측 g'], Q.est.map(q => [q.n, q.g, f(q.h, 1), '', '', '']).concat([['<b>합계</b>', `<b>${f(Q.pm)}</b>`, `<b>${f(Q.printH)}</b>`, '', '', '']]), 'a-small a-fill');

    /* ---- 3-3 인서트 ---- */
    h += `<h3 class="a-h3" id="a-insert">3-3. 열압입 인서트 넣기 (PLA, 225~240 °C)</h3>`;
    h += tbl(['항목', '값', '메모'], [
      ['인서트', `M3 × ${REQ.insLen} (황동, 바깥 널링)`, '전부 같은 인서트 1종'],
      ['구멍', ins, '요구사항 값. 시편 T1 결과로 세로·가로 지름 확인'],
      ['인두 온도', `${REQ.ironT[0]}~${REQ.ironT[1]} °C`, `출력 온도 + 10~20 °C (PLA 약 225 °C) ${a(SRC.cnc, 'CNC Kitchen 팁')}. CNC Kitchen 강도 시험은 240 °C 로 설치 ${a(SRC.cncStr, 'CNC Kitchen')}`],
      ['넣는 방법', '인두로 약 90 % → 평평한 금속판으로 마지막 눌러 표면과 맞춤', '인두는 구멍 축과 일직선, 힘으로 밀지 않음'],
      ['챔퍼 1 mm 영향', '위쪽 약 1 mm 덜 물림 (5.7 중 약 17 %)', '인서트를 표면과 같은 높이로 넣으면 충분 (감사 printing.md 10)']
    ]);
    h += ol([
      `인두에 M3 인서트 전용 팁을 끼우고 <b>${REQ.ironT[0]}~${REQ.ironT[1]} °C</b> 로 맞춥니다. 처음엔 ${REQ.ironT[0]} °C 로 시작해 T1 에서 제일 깨끗한 온도를 고릅니다.`,
      `부품을 작업대에 고정하고 <b>구멍 축이 수직</b>이 되게 놓습니다 (가로 구멍이면 부품을 돌려 구멍이 위를 보게). 인서트를 챔퍼 위에 똑바로 세웁니다.`,
      `인두를 구멍 축과 <b>일직선</b>으로 대고 인두 무게로 천천히 내려가게 합니다. 표면 위 약 0.5~1 mm 남았을 때(약 90 %) 멈추고 인두를 똑바로 뺍니다.`,
      `<b>바로</b> 평평한 금속판(알루미늄 블록, 스패너 평면 등)으로 인서트를 눌러 표면과 같은 높이로 맞추고 5~10 초 그대로 둡니다. 판이 인서트를 수직으로 바로잡아 줍니다 (${a(SRC.cnc, 'CNC Kitchen')}).`,
      `식은 뒤 M3 나사를 손으로 끼워 수직인지 보고, 인서트 윗면이 표면과 같거나 0.3 mm 이내로 낮은지 확인합니다 (튀어나오면 덮는 부품이 뜸).`,
      `실패하면 인두로 다시 데워 뽑습니다. 구멍이 커졌으면 큰 인서트로 바꾸지 말고 그 부품을 다시 출력합니다 (인서트 1종 유지).`
    ]);
    h += chk([`T1 시편으로 온도·구멍 지름 확정`, `모든 인서트가 수직 (나사를 끼워 눈으로 확인)`, `인서트 윗면 = 표면 0 ~ −0.3 mm`, `구멍 바닥에 막힌 플라스틱이 없어 나사가 끝까지 들어감`, `보스 둘레에 갈라짐 없음`]);

    /* ---- 3-4 나사 ---- */
    h += `<h3 class="a-h3" id="a-screw">3-4. 나사 체결 규칙 — M3 ×8 · ×12 · ×20 만</h3>`;
    h += tbl(['연결부', '개수 (추정)', '나사', '메모'], Q.ins.map(q => [q[0], q[1], 'M3×' + q[2], q[3]]).concat(Q.bondRows.map(q => [q[0], '–', '접착', q[3]])).concat([['<b>합계</b>', `<b>${Q.insTotal}</b>`, Q.byLen.map(q => '×' + q[0] + ' ' + q[1]).join(' · '), '실제 개수·길이는 cad/out/screw_audit.json 기준']]));
    h += ol([
      `모든 나사는 <b>겉면에서 수직으로 일직선</b>으로 꽂습니다. 옆으로 꺾이거나, 주머니 안이나, 해치 안으로 긴 드라이버를 넣어야 하는 나사는 없어야 합니다 (있으면 CAD 문제 → CHANGE_REQUESTS.md).`,
      `나사 머리는 머리 자리 Ø${REQ.headD} × ${REQ.headH} 에 묻혀 <b>겉면과 같은 높이</b>입니다 (돌출 금지).`,
      `조임은 짧은 L 렌치를 손끝으로 “멈출 때까지 + 살짝”. PLA 는 크리프가 있어 세게 조이면 풀리거나 보스가 갈라집니다. 나사고정제는 PLA 를 상하게 할 수 있어 쓰지 않습니다.`,
      `나사 길이는 “덮는 판 두께 + 인서트 물림 ≤ ${REQ.insLen}” 이 되게 CAD 에서 정해져 있습니다. 나사 끝이 구멍 바닥에 닿아 헛돌면 길이 표를 확인합니다.`,
      `구매품(리프트 모터 마운트, 푸셔 알루미늄 마운트, 모터, 서보)은 동봉 나사를 씁니다 — 출력물 체결 규칙의 예외.`,
      `비행 전마다, 특히 더운 날 뒤에는 모든 나사를 다시 확인합니다.`
    ]);

    /* ---- 3-5 스파·붐 ---- */
    h += `<h3 class="a-h3">3-5. 카본 스파 · 붐 끼우는 순서 (카본은 접착 없음)</h3>`;
    h += sparSvg(D, Q);
    h += `<p class="a-cap">오른쪽 반날개 평면도 (x = 코에서 뒤쪽, 위 = 동체 중심선 y=0). 주황 = 출력물 구멍에 끼워 고정 (덮는 부품의 나사가 빠짐을 막음), 빨간 빗금 = 착탈 구간 (외측 패널을 뽑을 수 있게). 노드블록 안에서 중앙 스파 끝과 외측 스파 끝 사이 틈 ${c(f(Q.sockGap, 1))} mm.</p>`;
    h += tbl(['순서', '부품', '어디에', '깊이 / 위치', '고정'], [
      ['①', `중앙 주스파 ${tubeTxt(S.centre)} L ${S.LenC}`, '중앙 몸체 · 중앙 날개 조각을 관통', `양 끝이 노드블록 소켓에 ${S.insC} mm (스파 끝 y = ±${f(Q.cEndC)})`, '끼움 — 노드블록 나사가 빠짐 방지'],
      ['②', `뒤 스파 봉 Ø${S.rearRod} L ${Q.rearC}`, '중앙 날개 60 % 시위', `양 끝 ${Q.insR} mm 소켓`, '끼움'],
      ['③', '노드블록 R/L', `중앙 날개 끝 (y ±${f(W.yb - S.wBlk / 2)} ~ ${f(W.yb)})`, `중심 y ±${W.yb}, x ${S.xBlk0} ~ ${S.xBlk1}`, 'M3 나사 (겹침 혀, 겉면에서)'],
      ['④', `외측 주스파 ${tubeTxt(S.outer)} L ${S.LenO}`, '외측 패널 조각 전체', `안쪽 ${S.insO} mm 가 패널 밖으로 나옴 (y ${f(Q.oStart)} → ${f(S.yEnd)})`, '패널 조각 나사로 고정 · 소켓 구간은 착탈'],
      ['⑤', `외측 뒤 봉 Ø${S.rearRod} L ${Q.rearO}`, '외측 패널 60 % 시위', `안쪽 ${Q.insR} mm 가 나옴`, '착탈 (설치각 키 역할)'],
      ['⑥', `붐 ${tubeTxt(B.tube)} L ${B.L}`, '노드블록 아래 클램프 2개 (x ' + f(W.xTube) + ', ' + f(W.xRear) + ')', `붐 앞끝 x ${B.x0}, 뒤끝 x ${B.x1}`, `캡 M3 ${X.nBoltClamp}개 × 2 클램프 (회전 고정 방식은 감사 6번, 구조 담당 결정)`],
      ['⑦', '꼬리 조인트 + 핀', '붐 뒤끝', `슬리브 ${T.jointL} mm, 블록 뒤끝 = 붐 뒤끝 x ${f(T.xFinTE)}`, 'M3×8 (겉면 → 붐 플러그 인서트)'],
      ['⑧', `수평꼬리 스파 ${tubeTxt(T.stabSp)} L ${Q.stabSparL}`, `수평판 x ${f(T.xStabRod)}`, `양 끝 코너 소켓 ${X.sockS} mm`, '끼움 — 코너 나사가 빠짐 방지']
    ]);

    /* ---- 3-6 정렬 확인 ---- */
    h += `<h3 class="a-h3">3-6. 정렬 확인 (설치각 · 붐 평행 · 핀 수직)</h3>`;
    h += `<p class="a-note">날개·꼬리·카본은 접착이 없어 출력물과 카본이 정렬을 정합니다${Q.BOND ? ' (동체 조각만 접착 — 3-11 에서 분할면 맞닿음 + 직선자로 정렬)' : ''}. 그래서 날개용 크래들 지그는 필요 없고, 나사를 다 조인 뒤 <b>평평한 작업대 위에서 높이를 재서 확인</b>만 합니다. 받침은 동체 받침 2개 + 붐 V블록 4개 (PLA, 약 ${Q.jigG} g).</p>`;
    h += jigSvg(D, Q);
    h += `<p class="a-cap">마스터 조립 기준대 (측면). 작업대 = 동체 기준선(z=0) 아래 ${c(-Q.Z0)} mm. 동체 받침 2개가 기준선을 작업대와 평행하게 만들고, 그 위에서 모든 높이를 자로 잽니다.</p>`;
    h += tbl(['재는 곳 (작업대에서 높이)', '목표 mm', '허용', '이 값이 맞으면'], [
      ['동체 받침 A (x ' + Q.stands[0].x + ') / B (x ' + Q.stands[1].x + ') 블록 높이', f(Q.stands[0].h, 1) + ' / ' + f(Q.stands[1].h, 1), '±0.3', '동체 기준선이 수평'],
      ['주익 뿌리 LE (x ' + f(Q.hgt.xRootLE) + ') / TE (x ' + f(Q.hgt.xRootTE) + ')', f(Q.hgt.rootLE, 1) + ' / ' + f(Q.hgt.rootTE, 1), '±0.5', '뿌리 설치각 ' + f(Q.incRoot, 1) + '° (목표 ' + W.inc0 + '°)'],
      ['날개 끝 LE (x ' + f(Q.hgt.xTipLE) + ') / TE (x ' + f(Q.hgt.xTipTE) + ')', f(Q.hgt.tipLE, 1) + ' / ' + f(Q.hgt.tipTE, 1), '±1, 좌우 차 ≤ 2', '끝 설치각 ' + f(Q.incTip, 1) + '°' + (W.dih ? ' + 상반각 ' + W.dih + '°' : ' (평평한 날개)')],
      ['붐 아랫면 (V블록 x ' + Q.xVb.join(', ') + ')', f(Q.hgt.boomBot, 1), '±0.5', '붐이 기준선과 평행, 좌우 같은 높이'],
      ['수평판 LE / TE (x ' + f(T.xs) + ' / ' + f(T.xs + T.ch) + ', 시위선)', f(Q.hgt.stab, 1) + ' / ' + f(Q.hgt.stab, 1), '±0.5', '수평판 설치각 0°'],
      [Q.isPi ? '핀 꼭대기 (수평판 아랫면)' : '핀 꼭대기', f(Q.hgt.finTop, 1), '좌우 차 ≤ 1', '핀 수직 (직각자로 확인)'],
      ['붐 중심 간격 (앞·뒤에서)', f(W.bc), '±0.5', '붐 평행'],
      ['대각선 N1(왼) ↔ N4(오), N1(오) ↔ N4(왼)', f(Q.diagNode, 1), '두 값 차 ≤ 2', '붐이 같은 길이만큼 앞뒤로 나옴']
    ]);
    h += `<div class="a-box">${W.dih ? `<b>상반각 확인</b> — 날개 끝은 위로 ${f(Q.dzTip, 1)} mm. 쐐기 게이지: 길이 ${Q.wedge.L} mm, 높이 ${f(Q.wedge.rise, 1)} mm (= ${W.dih}°).<br>` : `<b>평평한 날개</b> — 상반각 0° 라서 쐐기 게이지가 없습니다. 날개 끝 좌우 높이 차 ≤ 2 mm 만 확인합니다.<br>`}
      <b>리프트 모터 3° 바깥 기울임</b> — 구매한 마운트를 붐 둘레로 3° 돌려서 조입니다. 각도계(0.1°)를 모터 윗면에 대거나, 길이 ${L.motorD} mm · 높이차 ${f(L.motorD * Math.tan(3 * DEGR), 1)} mm 쐐기를 모터 윗면에 올려 수평계 0° 이면 맞습니다.</div>`;

    /* ---- 3-7 서보 ---- */
    h += `<h3 class="a-h3">3-7. 서보 설치</h3>`;
    h += servoSvg(D, Q);
    h += `<p class="a-cap">평면도 (오른쪽 반). 초록 사각형 = 서보 위치, 보라 점선 = 연장선 경로 (STM32 보드 → 날개 안 → 노드블록 → 붐 안 → 포드 → 기운 핀${Q.nEle > 1 ? ' → 수평판' : ''}).</p>`;
    h += tbl(['서보', '수량', '위치 (x, y, z)', '필요 토크', '연장선 길이', '푸시로드'], [
      ['보조익', 2, `${f(Q.xSvA)}, ±${f(W.ail.ym)}, 날개 아랫면 포켓`, f(p.tqAil * 2, 2) + ' kg·cm', Q.lead.ail + ' mm', `Ø${Q.wire} 피아노선 약 ${Q.rod.ail} mm`],
      Q.nEle > 1
        ? ['승강타 R / L (반쪽마다 1)', Q.nEle, `${f(Q.xSvE)}, ±${Q.ySvE} (수평판 R/L 조각 아랫면 칸), z ${f(Q.zSvE2)}`, f(p.tqEle, 2) + ' kg·cm (반쪽, 추정)', Q.lead.ele + ' mm', `노출 혼 horn_ele_R/L (y ±${Q.ySvE}) · Ø${Q.wire}`]
        : ['승강타', 1, `${f(Q.xSvT)}, +${W.yb} (오른쪽 핀), z ${f(Q.zSvE)}`, f(p.tqEle * 2, 2) + ' kg·cm', Q.lead.ele + ' mm', `Ø${Q.wire} 약 ${Q.rod.ele} mm`],
      ['방향타', 2, `${f(Q.xSvT)}, ±${W.yb} (기운 핀 안쪽 면), z ${f(Q.zSvR)}`, f(p.tqRud * 2, 2) + ' kg·cm', Q.lead.rud + ' mm', `Ø${Q.wire} 약 ${Q.rod.rud} mm`]
    ]);
    h += `<p class="a-note">서보 자리·혼 자리의 정확한 값은 CAD <code>iface_tail.servo_sites</code> · <code>iface_ctrl.horn_sites</code> 가 기준입니다 (위 x 는 계산기 추정). 출력 번호는 4단계 4-6 STM32 출력 표: 보조익 S7·S8, 승강타 R S9 · L S10, 방향타 L S11 · R S12.</p>`;
    h += `<p class="a-note">서보 등급: <b>${p.servoG} g급, ${f(p.servoNeed, 2)} kg·cm 이상 메탈기어 디지털</b> (안전계수 2 포함). 연장선은 50 mm 단위로 올림, 외측 패널을 뗄 수 있게 패널 뿌리에서 커넥터(JST-SM 또는 MPX 6핀)로 한 번 끊습니다.</p>`;
    h += ol([
      `서보를 서보 테스터(또는 STM32 보드 중립 출력 1500 µs)로 <b>중립</b>에 놓고 서보 암을 끼웁니다. 암은 푸시로드와 직각.`,
      `서보는 포켓의 서보 프레임에 <b>서보 동봉 나사</b>로 고정하고, 덮개를 M3×8 4개(인서트)로 덮습니다. 덮개는 겉면과 같은 높이. 핫글루·CA 는 쓰지 않습니다.`,
      `연장선은 미리 넣어 둔 <b>당김 실</b>로 날개 안 → 노드블록 통로 → (꼬리 서보는 붐 안) 순서로 당겨 넣습니다. 붐 안 선은 테이프로 감싸 덜그럭거리지 않게.`,
      `방향타 2개${Q.nEle > 1 ? '·승강타 2개' : ''}는 STM32 출력을 따로 씁니다 (각자 중립 조정 가능, 4단계 4-6 표).`,
      `서보 선 커넥터에 열수축 튜브 또는 안전 클립 (진동으로 빠짐 방지).`
    ]);
    h += chk([`모든 서보가 중립일 때 조종면이 중립 (TE 정렬 ±0.5 mm)`, `끝까지 움직여도 조종면·혼이 걸리지 않음`, `연장선이 스파·붐 클램프 나사에 눌리지 않음`].concat(Q.nEle > 1 ? [`승강타 두 쪽이 같은 방향·같은 각 (TE 높이 차 ≤ 0.5 mm, 위험 R7)`] : []));

    /* ---- 3-8 혼·링키지·타각 ---- */
    h += `<h3 class="a-h3">3-8. 컨트롤 혼 · 링키지 · 타각</h3>`;
    h += throwSvg(D, Q);
    h += tbl(['조종면', '면 시위 (힌지→TE)', '작은 타각 (평소)', '큰 타각 (최대)', 'TE에서 mm (작은 / 큰)', '혼 높이 (서보 암 ' + Q.arm + ' mm)', '메모'],
      Q.surf.map(s => [s.n, f(s.c, 1) + ' mm', '±' + s.lo + '°', s.dn < 1 ? `위 ${s.hi}° / 아래 ${f(s.hi * s.dn)}°` : '±' + s.hi + '°', `${f(s.mmLo, 1)} / ${f(s.mmHi, 1)}${s.dn < 1 ? ' (아래 ' + f(s.mmDn, 1) + ')' : ''}`, f(s.horn, 1) + ' mm', s.note]));
    h += `<p class="a-note">혼 높이 = 힌지선에서 혼 구멍까지. 서보 암 ${Q.arm} mm가 ±40° 돌 때 큰 타각이 나오도록 계산했습니다. 타각은 <b>조종면 안쪽 끝의 TE</b>에서 자로 잽니다. 큰 타각은 STM32 펌웨어 출력 한계(ArduPilot 을 쓸 때는 SERVOn_MIN/MAX/TRIM)로 맞추고, 작은 타각은 송신기 듀얼레이트로.</p>`;
    h += ol([
      `혼은 조종면과 <b>한 몸으로 PLA 출력</b>하거나, 혼 판을 M3×8 + 인서트로 조종면에 고정합니다 (접착 없음). 혼 구멍이 <b>힌지선 바로 위</b>에 오게.`,
      `힌지: 1 mm 틈 + 45° 경사, 폴리 힌지 테이프(위·아래) 또는 출력 핀 힌지. CA 힌지는 쓰지 않습니다.`,
      `푸시로드: Ø${Q.wire} 피아노선. 서보 쪽은 Z벤드, 혼 쪽은 금속 클레비스 + 실리콘 링. 서보·조종면 둘 다 중립에서 길이 맞춤.`,
      `보조익 차동: STM32 펌웨어(ArduPilot 이면 FC 설정)에서 위 100 % / 아래 70 %.`,
      `조종 방향 확인: 스틱 오른쪽 → 오른쪽 보조익 위, 스틱 당김 → 승강타 위${Q.nEle > 1 ? ' (두 쪽 함께)' : ''}, 러더 오른쪽 → 방향타 오른쪽 (뒤에서 볼 때).`
    ]);

    /* ---- 3-8b 노드 클램프 · 붐 구멍 · 조임 (노드 클램프 개선 N1~N3, 2026-10-07) ---- */
    h += nodeClampSection(D, Q, tbl);

    /* ---- 3-9 단계별 조립 ---- */
    h += `<h3 class="a-h3">3-9. 단계별 조립 (각 단계 끝에 체크리스트)</h3>`;
    const steps = [
      ['시편 출력 · 시험 (3-0)', [
        `T1~T6 시편을 3-1 설정으로 출력하고 표의 값을 잽니다.`,
        `결과(구멍 지름, 끼움 지름, 나사 길이, 노드블록 무게)를 CAD 담당에게 넘기고, 요구사항과 다른 값은 CHANGE_REQUESTS.md 에 적습니다.`],
        [`T1~T6 합격`, `실측 밀도 (g/cm³) 기록`, `시편 무게·시간을 슬라이서 값과 비교해 기록`]],
      ['슬라이서 재산출 · 출력 동결 (3-2)', [
        `모든 부품을 슬라이스해 무게·시간 표를 채웁니다.`,
        `합계 ≤ ${f(REQ.massTarget[1] * 1.05)} g 이고 screw_audit 위반 0 이면 CAD 태그 → 출력 동결.`],
        [`슬라이서 합계 무게 ${REQ.massTarget[0]}~${REQ.massTarget[1]} g 근처`, `프로파일·슬라이서 버전 저장`, `출력 순서 정함 (큰 셸 먼저, 프린터 1대 하루 16 h)`]],
      ['본 출력 · 인서트 압입', [
        `부품을 출력하면서 하나씩 무게를 재고 3-2 표의 “실측” 칸에 적습니다 (예상 대비 +10 % 넘으면 멈추고 원인 확인).`,
        `3-3 순서대로 모든 인서트를 압입합니다 (총 약 ${Q.insTotal}개).`],
        [`부품마다 무게 기록`, `인서트 전부 수직·표면 맞춤`, `겹침 혀 면 평탄 (#240)`]],
      ['카본 절단', [
        `아래 절단표대로 자릅니다 (다이아몬드 디스크 또는 고운 쇠톱 + 마스킹테이프 감고, <b>방진 마스크 + 물 적시며</b>).`,
        `끝을 #240으로 살짝 모따기. 착탈 구간은 사포질하지 않습니다 (헐거워짐).`,
        `마커로 표시: 중앙 스파 양 끝 ${S.insC} mm, 외측 스파 안쪽 ${S.insO} mm, 붐 위 N1~N5 위치.`],
        [`길이 ±1 mm`, `끝면 갈라짐 없음`]],
      ['동체 — 전자장비를 먼저 넣고 벤치 시험 (접착 전, rev3.8)', [
        `<b>접착 뒤에는 동체를 분해할 수 없습니다.</b> 해치(x ${F.hatch.x1}~${F.hatch.x2}) 밖 닫힌 동체 속에 들어가는 것을 지금 모두 넣습니다: 푸셔 모터 3상선(꼬아서, ESC 는 해치 밑), GPS 마스트 선, 날개 뿌리 커넥터 선, 꼬리·날개 서보 연장선, 리프트 ESC 신호선, 피토 CAN 선 2가닥, <b>여분 당김줄 2가닥 + 여분 서보 연장선 1가닥</b> (4단계 4-3·4-11).`,
        `방화벽을 꼬리 조각에 M3×12 4개로 고정하고 푸셔 모터 3상선을 방화벽 그로밋으로 냅니다.`,
        `해치 밑 장비(STM32 보드 x ${Q.cFC.x1}~${Q.cFC.x2} 왼쪽 벽, 수신기, 푸셔 ESC, 폰 홀스터 오른쪽 벽)는 접착 뒤에도 정비할 수 있지만, 배선 확인을 위해 지금 임시로 달아 둡니다.`,
        `벤치 시험 (프롭 없이, 스모크 스토퍼): 모터 4 + 푸셔 회전 · 서보 ${2 + 2 + Q.nEle}개 · 대기속도계 2개 · 폰 USB 연결이 모두 동작하는지 확인합니다 (4단계 4-11 의 9번).`,
        `배선 사진과 배선표(선 번호 · 경로)를 남깁니다 — 접착 뒤 꺼낼 수 없는 선의 기록입니다.`],
        [`해치 밖으로 지나는 선 전부 통로 안 · 번호표`, `여분 당김줄 2 + 여분 서보선 1 넣음`, `벤치 시험 전부 통과 (모터 · 서보 · 대기속도계 · 폰)`, `배선 사진 · 배선표 저장`]],
      ['동체 접착 3곳 (2액 에폭시 30분형 — 3-11)', [
        `3-11 순서대로 <b>한 번에 이음 하나</b>씩 붙이고, 이음마다 20 °C 이상에서 24 h 경화합니다: ① ${Q.bondWhere[0] || ''} → ② ${Q.bondWhere[1] || ''} → ③ ${Q.bondWhere[2] || ''}.`,
        `매번 평평한 판 위에서 분할면을 맞닿게 누르고 옆면 직선자로 맞춥니다. ②·③ 은 날개 뿌리를 기준으로 비틀림 0 을 봅니다.`],
        [`분할면 틈 0, 동체 길이 ${F.L} ±1`, `옆면 직선자에 틈 없음 (비틀림 0)`, `넘친 접착제 닦음 (배터리 칸 · 해치 턱)`, `이음마다 경화 24 h 지남`]],
      ['해치 A·B · 토글 걸쇠 (3-12)', [
        `걸쇠 본체 자리(동체 옆, 코 2)와 걸이판 자리(해치 B 옆)에 M3 인서트를 3-3 대로 넣습니다 (보스 깊이 ≥ 6).`,
        `걸쇠 2개를 M3×8 4개씩 (본체 2 + 걸이판 2) 겉면 법선으로 곧게 답니다.`,
        `해치 A → B 순서로 닫고 걸쇠를 잠가 겉면이 같은 높이인지 봅니다 (3-12 여닫기 순서).`],
        [`걸쇠 2개 잠금 · 해치 A·B 겉면 같은 높이 (±0.5)`, `뒤집어 흔들어도 해치가 안 열림`, `걸쇠 레버가 열리는 공간에 걸리는 것 없음`]],
      ['중앙 몸체 + 중앙 날개', [
        `중앙 몸체(날개 뿌리 일체, 이미 동체에 접착됨)에 중앙 주스파 · 뒤 봉을 끼우고 중앙 날개 조각을 양쪽에 꿰어 겹침 혀를 맞춥니다.`,
        `겉면에서 M3 나사를 일직선으로 꽂아 조입니다 (3-4).`],
        [`나사 머리 전부 겉면과 같은 높이`, `중앙 날개 폭 ${W.bc} ±1`, `무게 기록`]],
      ['노드블록 · 붐', [
        `노드블록을 중앙 스파 끝 · 뒤 봉 끝에 끼우고 중앙 날개 끝 혀에 나사로 고정합니다.`,
        `붐 V블록 4개를 x ${Q.xVb.join(', ')}, y ±${W.yb} 에 놓고 붐을 클램프에 끼워 앞끝을 x ${B.x0} 에 맞춥니다 (붐 표시 N1 = x ${L.xf}).`,
        `붐은 3-8b B 절대로 미리 구멍 4개를 뚫어 둡니다. 배선을 붐 위쪽에 붙이고, 노드 구멍에 캡 핀을 끼웁니다 (3-8b D).`,
        `대각선 두 개를 줄자로 재서 맞춘 뒤 클램프 캡 나사를 대각선 순서로 0.25~0.35 Nm 까지 조이고 표시선을 긋습니다.`],
        [`붐 간격 앞·뒤 모두 ${W.bc} ±0.5`, `대각선 ${f(Q.diagNode)} (차 ≤ 2)`, `붐 아랫면 높이 ${f(Q.hgt.boomBot, 1)} ±0.5`, `캡 핀이 붐 구멍에 들어감 · 붐이 손 힘으로 돌지 않음`, `분할면 틈 남아 있음 · 표시선`]],
      ['외측 날개 ×2', [
        `외측 주스파 · 외측 뒤 봉을 패널 조각에 꿰고 조각끼리 겹침 혀를 나사로 잇습니다.`,
        `완성한 패널을 노드블록 소켓에 꽂고 고정 나사로 잠급니다.`,
        `보조익 힌지 (테이프 위·아래), 토크봉 Ø2.`],
        [`날개 끝 좌우 높이 차 ≤ 2 mm (평평한 날개)`, `패널을 손으로 뽑고 꽂을 수 있음, 나사로 고정 시 흔들림 없음`, `좌·우 패널 무게 차 ≤ 5 %`]],
      ['꼬리' + (Q.nEle > 1 ? ' (rev3.8 GV293식, 21조각)' : ''), [
        `붐 끝에 붐 플러그(<code>tail_boom_plug_R/L</code>)를 넣고 기운 핀(<code>tail_fin_R/L</code>, 포드 일체)을 끼워 뒤끝을 x ${f(T.xFinTE)} 에 맞춘 뒤 겉면에서 M3 로 고정합니다. 붐 드릴 지그 구멍 위치는 CAD (<code>iface_boom.boom_holes</code>) 값을 씁니다 (3-8b).`,
        `핀 스파 ${tubeTxt(T.finSp)} L ${Q.finSparL} 를 꽂고, 핀이 기운 각(${T.cant || 0}°)대로 좌우 대칭인지 각도계로 확인합니다.`,
        Q.nEle > 1 ? `<b>승강타 서보 2개</b>: 서보 R/L 을 수평판 R/L(<code>tail_stab_R/L</code>) 아랫면 칸(y ±${Q.ySvE})에 넣고 → 선을 수평판 속 Ø6 통로 → 굽힘 → 기운 핀 → 포드 → 붐으로 당김 실로 보냅니다 → 덮개 <code>tail_servo_cover_ER/EL</code> 을 M3×8 2개씩으로 닫습니다.` : `수평판 조각을 꼬리 스파에 꿰어 나사로 잇고 ${Q.isPi ? '두 핀 꼭대기 코너에' : '두 붐 사이 조인트 소켓에'} 끼워 나사로 고정. LE/TE 높이를 맞춰 설치각 0°.`,
        Q.nEle > 1 ? `수평판 C·R·L 을 수평판 봉에 꿰어 잇고 핀 굽힘에 끼워 고정합니다 (LE/TE 높이를 맞춰 설치각 0°). 방향타 서보는 기운 핀 안쪽 면 칸에 넣고 덮개 <code>tail_servo_cover_R/L</code> 로 닫습니다.` : `승강타·방향타 힌지, 토크봉.`,
        Q.nEle > 1 ? `승강타 반쪽(<code>tail_elev_in/out_R/L</code>)을 대고 <b>반쪽 힌지봉 2개</b>(Ø3 D컷, ${(Q.cut.find(c => /힌지봉/.test(c.n)) || {}).L} mm)를 바깥(핀 쪽)에서 밀어 넣어 가운데 막힌 끝까지 넣습니다 → 마개 <code>tail_rod_cap2_R/L</code>. 혼 <code>horn_ele_R/L</code> 과 링키지를 답니다. 방향타 힌지도 같은 방법.` : '',
        Q.nEle > 1 ? `<b>두 승강타 서보의 중립과 방향을 지상에서 맞춥니다</b> (Q11): 스틱 중립에서 두 TE 높이 차 ≤ 0.5 mm, 스틱을 당기면 두 쪽이 함께 위로 — 반대면 왼쪽 출력(S10)을 반전합니다.` : ''].filter(Boolean),
        [`수평판 LE = TE = ${f(Q.hgt.stab, 1)} mm (±0.5)`, `핀 꼭대기 좌우 높이 차 ≤ 1`].concat(Q.nEle > 1 ? [`승강타 두 쪽 같은 방향·같은 각 (위험 R7)`, `힌지봉이 가운데 막힌 끝까지 들어감, 반쪽이 걸림 없이 움직임`] : []).concat([`꼬리 무게 기록`])],
      ['서보 · 링키지', [`3-7, 3-8 순서대로 서보 ${2 + 2 + Q.nEle}개, 혼, 푸시로드 설치. 타각을 표대로.`],
        [`TE 타각 mm 가 표와 ±1`, `조종 방향 맞음`, `링키지 덜그럭 없음 (TE를 손으로 흔들어 0.5 mm 이하)`]],
      ['모터 마운트 · 모터', [
        `구매한 리프트 모터 마운트 4개를 붐 표시 N1 (x ${L.xf}), N4 (x ${L.xr}) 에 끼우고, 붐 둘레로 바깥쪽 3° 돌려 조입니다 (3-6).`,
        `T-MOTOR MN501-S 4개를 동봉 M3 나사로, 나사 물림 5 mm 이하 (회전 방향: 오른쪽 앞 CCW, 왼쪽 뒤 CCW, 왼쪽 앞 CW, 오른쪽 뒤 CW). 푸셔 모터는 알루미늄 마운트로 PLA 방화벽에.`,
        `프롭을 <b>배터리 없이</b> 손으로 끼워 돌려 보며 아래 간섭값을 자로 확인 → 다시 뺌 (첫 시험 전까지 프롭 장착 금지).`],
        [`모터 중심 간격 앞뒤 ${f(2 * L.d)} (±1), 좌우 ${W.bc}`, `모터 나사 끝이 코일에 닿지 않음`, `푸셔 디스크 ↔ 리프트 디스크 여유 ≥ ${f(Math.max(0, D.clr.pushDisk - 3), 1)} mm (계산 ${f(D.clr.pushDisk, 1)})`, `뒤 리프트 디스크 ↔ 핀 LE ≥ ${f(D.clr.rearDiskFin - 3)} mm`, `프롭 끝 ↔ 동체 ≥ ${f(D.clr.diskFus - 3)} mm`]],
      ['랜딩기어', [F.gear.type === 'arch' ? `아치 2개를 기어 마운트 x ${F.gear.x1}, ${F.gear.x2} 에 M3×12 ${X.nBoltGear}개씩, 발은 M3×12. 발 간격 ${F.gear.track}, 높이 ${F.gear.h}.` : `붐 다리 4개: 3-8c 순서대로 엘보 (x ${F.gear.legs.x.join(' / ')}) → 다리 관 ${F.gear.legs.h} → 발. 클램프 M3×20, 소켓 홈 M3×12.`],
        [`지면에 놓았을 때 푸셔 프롭 끝 지면 여유 ≥ ${f(D.clr.pushGround - 3)} mm`, `기체가 좌우로 기울지 않음 (날개 끝 높이 차 ≤ 5)`].concat(F.gear.type === 'arch' ? [] : [`다리 4개 모두 수직 (추 실로 ±1°), 발 4개가 바닥에 함께 닿음`, `엘보 핀이 붐 구멍에 들어가 엘보가 돌지 않음`])],
      ['무게 · 무게중심 기록', [
        `전체 무게 (배터리 제외/포함)를 저울로 재서 적고 예상과 비교.`,
        `배터리를 베이 x ${F.bay.x1} ~ ${F.bay.x2} 안에서 밀어 <b>CG = x ${A.xCG}</b> (코 끝에서, 30 % MAC) 에 맞춤. CG 받침은 날개 아랫면 x ${A.xCG}, y ±${f(W.yb - 30)} 두 점.`,
        `배터리 위치를 동체 안쪽에 표시 + 벨크로·스트랩. 폰(약 ${(F.comp.phone || {}).g || 195} g, 오른쪽 벽)과 STM32·수신기·ESC(왼쪽 벽)를 단 상태로 잽니다 — 좌우 CG 차 약 +0.7 mm (추정, PHONE_STM32.md 5-3).`],
        [`VTOL 무게 예상 ${f(p.mVest, 2)} kg — 차이 ±10 % 이내`, `CG x ${A.xCG} ±${f(Math.max(3, 0.02 * W.MAC))} (허용 범위 ${f(A.cgFwd)} ~ ${f(A.cgAft)})`, `좌우 균형`, `모든 나사 다시 확인 (과조임 금지, PLA 쪽 나사고정제 금지)`, `붐 클램프 표시선 · 첫 비행 다음 날 재조임 일정 적음`]]
    ];
    steps.forEach((s, i) => {
      const hh = STEPS_H[i] || [1, 2, 0];
      h += `<div class="a-step"><div class="a-stephd"><span class="a-sn">${i + 1}</span><b>${s[0]}</b><span class="a-hrs">손 작업 ${hh[0]}~${hh[1]} h</span></div>${ol(s[1])}${i === 3 ? cutTable(Q, tbl) : ''}${chk(s[2])}</div>`;
    });

    /* ---- 3-10 구매 목록 ---- */
    h += `<h3 class="a-h3">3-10. 구매 목록 (구조 · 공구 · 소모품)</h3>`;
    const buyG = Math.round(Q.pm * 1.10 + Q.jigG + 300);              // 출력물 × 1.1 + 받침 + 시편
    h += `<div class="a-grid2"><div>`;
    h += `<h4 class="a-h4">재료·부품</h4>` + tbl(['품목', '규격·수량', '메모'], [
      ['필라멘트 PLA (일반, 밝은 색)', `약 ${buyG} g → ${Math.ceil(buyG / 1000)} kg 스풀`, '시편·받침·실패 재출력 포함. 검정 금지 (햇볕에 무름)'],
      [`카본 튜브 ${tubeTxt(B.tube)}`, `${B.L} mm ×2 → <b>${([1000, 1500, 2000, 2500, 3000].find(v => v >= B.L + 10) || 3000) / 1000} m 짜리</b> 2개 (이음 없이)`, '롤랩(roll-wrapped) 권장'],
      [`카본 튜브 ${tubeTxt(S.centre)}`, `${S.LenC} mm ×1`, '중앙 주스파'],
      [`카본 튜브 ${tubeTxt(S.outer)}`, `${S.LenO} mm ×2`, '외측 주스파'],
      [`카본 봉 Ø${S.rearRod}`, `${Q.rearC} + ${Q.rearO}×2 = ${Q.rearC + 2 * Q.rearO} mm`, '뒤 스파'],
      [`카본 ${tubeTxt(T.stabSp)} / ${tubeTxt(T.finSp)}`, `${Q.stabSparL} ×1 / ${Q.finSparL} ×2`, '꼬리 스파'],
      ['카본 봉 Ø2', `${Q.cut.filter(q => q.t === 'Ø2 봉').reduce((s, q) => s + q.q * q.L, 0)} mm`, '토크봉'],
      F.gear.type === 'arch' ? [`카본 아치 ${X.tG} mm`, `${X.wG}×${Q.gearArchL} ×2`, '기성품 권장'] : [`카본 롤랩 튜브 ${tubeTxt(F.gear.legs.tube)}`, `1 m ×1 (→ ${F.gear.legs.h} ×4)`, '붐 다리 (강도 판매처 값 [확인 필요])'],
      [`M3 열압입 인서트 M3×${REQ.insLen} (<b>3D 프린트용</b>)`, `${up10(Q.insTotal * 1.3 + 30)}개`, '시편용 30개 포함. 사출 성형용 인서트는 사지 않음 (3-8b C)'],
      ...Q.byLen.map(q => [`M3×${q[0]} 소켓헤드`, `${up10(q[1] * 1.2 + 10)}개`, '이 길이만 (요구사항)']),
      ['리프트 모터 마운트 (구매품)', `4개 (Ø${B.OD} 붐용)`, 'MN501-S 바닥 M3 ×4 패턴에 맞는 것 (PCD [확인 필요])'],
      ['푸셔 알루미늄 모터 마운트', '1개', 'X 마운트 판, 동봉 나사'],
      ['서보 ' + p.servoG + ' g급 메탈기어 디지털', (4 + Q.nEle) + '개 (+예비 1)', f(p.servoNeed, 2) + ' kg·cm 이상'],
      ['서보 연장선', `${Q.lead.ail} ×2, ${Q.lead.ele} ×${Q.nEle}, ${Q.lead.rud} ×2 + 여분 1`, '22~26 AWG. 여분 1가닥은 동체 접착 전에 통로에 넣어 둠'],
      [`피아노선 Ø${Q.wire}`, `1 m ×1`, '푸시로드'],
      ['클레비스·실리콘 링', (5 + Q.nEle) + '세트', ''],
      ['힌지 테이프 (투명 폴리)', '1롤', '보조익·승강타·방향타'],
      Q.BOND ? ['토글 걸쇠 Savigny 40018 IB (RS 687-231, 스테인리스, 걸이판 포함)', '2개 (2조 1팩) + 예비 1팩', `해치 B 앞 좌우 (x ${F.hatch.latch ? F.hatch.latch.x : ''}). 30 × 19.5 × 6.5, 구멍 Ø3.2, 147 N — 대체: Southco 97-30-160-12 + 97-37-103-24 (3-12)`] : ['네오디뮴 자석 Ø6×3', '8개', '해치 (압입)'],
      Q.BOND ? ['2액 에폭시 30분형 (인성형, 예: Araldite 2011)', '약 50 g 짜리 1개 (사용 약 8 g + 시편)', '동체 접착 3곳만. 5분형·CA·용제(DCM)·PU 발포형은 쓰지 않음 (3-11)'] : null,
      ['폰 Samsung Galaxy S24 + 젤/폼 패드 2 mm + 벨크로', '1 (사용자 보유)', '케이스 없이 [확인 필요]. 4단계 4-6'],
      ['STM32 보드 Matek H743-WING V3', '1', '4단계 4-6 (CR-E1)'],
      ['ㄱ자 USB-C ↔ USB-C 데이터 케이블', '≤ 300 mm 1개', '폰 ↔ 보드'],
      ['벨크로 스트랩 20 mm', '2개', '배터리']
    ].filter(Boolean));
    h += `</div><div><h4 class="a-h4">소모품</h4>` + tbl(['품목', '양', '용도'], [
      ['사포 #120 / #240', '각 5장', '이음면 평탄화'],
      ...(Q.BOND ? [['사포 P120~P180 / P220~P320', '각 3장', '접착 슬리브 바깥 / 받는 외피 안쪽 (3-11)'], ['혼합 컵·막대·니트릴 장갑', '1세트', '에폭시 (CR-B1)'], ['고무줄 · 마스킹테이프 (길이 방향 4줄)', '–', '접착 중 누르기']] : []),
      ['IPA (이소프로필 알코올)', '250 ml', '베드·부품 닦기' + (Q.BOND ? ' · 접착면 탈지 (아세톤 대신)' : '')],
      ['마스킹테이프·양면테이프', '각 1', '받침 고정, 카본 절단'],
      ['페인트 마커 (흰색·노랑)', '1', '나사 풀림 표시선 (3-8b D)'],
      ['열수축 튜브·케이블 타이', '1세트', '서보 선'],
      ['나일론 당김 실', '5 m', '선 통과']
    ]) + `<p class="a-note">${Q.BOND ? '접착제는 <b>동체 조각 이음 3곳에만</b> 2액 에폭시 30분형을 씁니다 (rev3.8, CR-B1). 날개·꼬리·카본·나사에는 CA·핫글루·에폭시를 쓰지 않습니다.' : '접착제(에폭시·CA·핫글루)는 쓰지 않습니다 (요구사항: 접착 없이 전부 나사).'}</p><h4 class="a-h4">공구</h4>` + tbl(['공구', '규격', '용도'], [
      ['인두 + M3 인서트 팁', `온도 조절 (${REQ.ironT[0]}~${REQ.ironT[1]} °C)`, '인서트 압입'],
      ['평평한 금속판', '알루미늄 블록 등', '인서트 표면 맞춤'],
      ['디지털 캘리퍼', '150 mm', '벽 두께·구멍·인서트 높이'],
      ['드릴 비트 세트 (손 리밍용)', [...new Set([S.rearRod, T.finRod, T.stabRod, S.outer.D, S.centre.D].concat(B.OD <= 13 ? [B.OD] : []))].sort((x, y) => x - y).map(d => 'Ø' + f(d + 0.2, 1)).join(' · ') + (B.OD > 13 ? ' · 스텝드릴 Ø' + f(B.OD + 0.2, 1) : ''), '카본 구멍 정리 (손으로 돌림)'],
      ['M3 육각 L 렌치 (짧은 것)', '2.5 mm', '나사 (과조임 방지)'],
      ['토크 드라이버', '0.1~0.6 Nm 범위, 2.5 mm 육각 비트', '붐 클램프 0.25~0.35 Nm (추정, 시편으로 확정)'],
      ['HSS 드릴 날', 'Ø3.5 ×2 (예비 1) · Ø6 1개', '붐 구멍 (드릴 지그) · 손으로 보풀 걷기'],
      ['필러 게이지', '0.05~1.0 mm', '클램프 분할면 틈 (시편 · 조립)'],
      ['카본 절단', '다이아몬드 디스크 또는 고운 쇠톱', '물 적시며, 방진 마스크 FFP2'],
      ['직선자 · 직각자', '1 m · 300 mm', '평탄도 · 핀 수직'],
      ['디지털 각도계', '0.1° 단위', '설치각·모터 3°'],
      ['줄자', '3 m', '대각선'],
      ['저울', `5 kg / 1 g 단위`, '시편·부품·전체 무게'],
      ['서보 테스터', '1', '중립 맞춤']
    ]) + `</div></div>`;
    h += `<p class="a-note">모터·ESC·배터리·STM32 보드·폰 등 전장품은 <a href="#s8">섹션 8 부품 추천</a>과 4단계 4-6 을 따릅니다. ${Q.BOND ? '동체는 접착하므로 해치 밖을 지나는 배선은 <b>이 단계(3-9 의 5번)에서 접착 전에</b> 넣고, 나머지 배선은 다음 단계에서 합니다.' : '이 단계에서는 배선 통로(당김 실)만 준비하고, 실제 배선은 다음 단계에서 합니다.'}</p>`;
    if (Q.BOND) h += bondSection(D, Q, tbl, ol, chk, a) + hatchSection(D, Q, tbl, ol, chk, a);
    h += `</div>`;
    return h;
  }

  /* 3-11 동체 접착 (rev3.8, CR-B1) — 근거 design/research/bonding/BOND_DESIGN.md (접착제 · 틈 · 겹침 · 표면 · 순서), 계획서 5절 '동체 접착 순서'.
     값의 원천: computeDesign fus.bond (= fus_common BOND_*). 틈은 임시값 — 사용자 시편 (T9) 결과로 바뀜. */
  function bondSection(D, Q, tbl, ol, chk, a) {
    const F = D.fus, K = F.bond;
    const SRC = { bd: '<code>design/research/bonding/BOND_DESIGN.md</code>', cp: '<code>design/cad/coupons/README.md</code>',
      ar: a('https://www.chemical-concepts.com/wp-content/uploads/2023/10/Araldite-2011-TDS.pdf', 'Araldite 2011 TDS'),
      mh: a('https://matterhackers.com/articles/how-to-bond-your-3d-printed-parts', 'MatterHackers 접착 안내'),
      uf: a('https://makerspace.uflib.ufl.edu/services/3dprocess/recommended-software-for-3d-printing/designing-for-3d-printing-tolerances-on-the-mk4-and-xl/', 'UF Makerspace 공차'),
      im: a('https://imaterialise.helpjuice.com/design-printing/1367050-how-to-design-parts-of-an-assembly', 'i.materialise 조립 설계'),
      yap: a('https://dataset-dl.liris.cnrs.fr/db_amethyst/PDFs/10.1016/j.ijadhadh.2020.102602.pdf', 'Yap 외 2020 (FDM 에폭시·CA)') };   // CR-B1
    let h = `<h3 class="a-h3" id="a-bond">3-11. 동체 접착 3곳 — 표면 처리 · 접착제 · 순서 · 경화 (rev3.8, CR-B1)</h3>`;
    h += `<div class="a-warn"><b>접착 뒤에는 동체를 분해할 수 없습니다.</b> 조각 하나가 깨지면 동체 전체를 다시 출력합니다 (계획서 위험 R1). 그래서 ① 시편 T9 로 끼움을 먼저 보고 ② <b>전자장비를 넣고 벤치 시험을 통과한 뒤</b>(3-9 의 5번) ③ 마른 상태로 모두 맞춰 본 다음에만 붙입니다. 접착 뒤 정비는 넓은 해치(x ${F.hatch.open ? F.hatch.open.x1 + '~' + F.hatch.open.x2 : F.hatch.x1 + '~' + F.hatch.x2})로만 합니다 — 폰·STM32 보드·수신기·푸셔 ESC·배터리가 모두 해치 밑에 있습니다 (CR-E1). 운반은 ${F.L} mm 한 덩어리입니다.</div>`;
    h += tbl(['항목', '값', '상태 · 근거'], [
      ['접착제', K.adhesive, `동체 이음 (CR-B1) 확정 권장. 틈 0.05~0.5 를 메우고, 둘레 380~510 mm 양면을 바르고 맞출 작업 시간이 있음. 계산 능력 17.9 N/mm > 외피 13.95 N/mm (추정, ${SRC.bd} 1·2절, ${SRC.ar})`],
      ['쓰지 않는 것', '5분 에폭시 · CA(순간접착제) · 용제(DCM) · PU 발포형', `5분형·CA 는 능력이 외피보다 약하고(추정) 작업 시간이 짧음, CA 최대 틈 0.1 은 출력 공차와 안 맞음. DCM 은 PLA 강도 −70 %. PU 는 부풀어 0.45 외피를 밀어냄 (${SRC.bd} 1절)`],
      ['접착 틈 (한쪽)', `<b>${K.gap} mm — 임시</b>`, `[확인 필요 Q5] 사용자 시편 T9 (0.10 / 0.15 / 0.20) 결과로 확정. 지금 값은 커뮤니티·제조사에서 흔한 접착 끼움 0.1~0.2 의 가운데 (${SRC.uf}: 미끄럼 끼움 0.20~0.25 · ${SRC.im}: 접착 부품은 틈 ±0.2 추가). 공차 계산상 0.10 은 둘레 21~27 % 가 간섭이라 쓰지 않음 (추정). 0.15 가 빡빡하면 0.20`],
      ['겹침 길이 L · 슬리브 두께 · 깃', `${K.L} mm · ${K.t} mm (벽 3줄, 꽉 참) · ${K.collar} mm`, `역학 포화는 3~5 mm 지만 결함 30 % 와 문헌 최저 강도 1.8 MPa 를 넣어도 이음 ≥ 외피가 되려면 L ≥ 11.1 (추정, Volkersen · Hart-Smith 해석, ${SRC.bd} 2절). 시편 L 6/9 결과로 다음 리비전에서 10 검토`],
      ['표면 처리', K.surface, `갈지 않은 FDM 에폭시 이음은 계면에서 떨어졌음 (${SRC.yap}). 외피(0.45, 한 줄)는 얇아지지 않게 가볍게만. 아세톤 대신 IPA (${SRC.mh})`],
      ['경화', K.cure, `PLA 는 50~60 °C 부터 물러지므로 45 °C 넘게 가열 경화하지 않음 (${SRC.ar} Tg 약 45 °C)`],
      ['접착제 무게', `약 ${D.print.mBond || 8} g (넘침 포함, 추정)`, `면적 약 ${K.areaMm2} mm² × 틈 × 1.15 g/cm³ — 무게 예산 print.mBond (CR-B1)`]
    ]);
    h += `<h4 class="a-h4">순서 (계획서 5절 + ${SRC.bd} 3절)</h4>`;
    h += ol([
      `<b>장비를 먼저 넣고 시험합니다</b> (3-9 의 5번). 해치 밖 닫힌 동체 속 선·당김줄을 모두 넣고, 벤치에서 모터·서보·대기속도계·폰 연결이 다 되는 것을 확인한 뒤에만 접착합니다. 배선 사진과 배선표를 남깁니다.`,
      `<b>마른 끼움</b>: 모든 이음을 접착제 없이 끼워 봅니다. 띠(<code>fus_bond_band_x207</code>)의 멈춤 띠가 V 홈에 앉는지, 슬리브가 손힘으로 끝까지 들어가는지, 분할면 틈이 0 이고 동체 길이가 ${F.L} ±1 인지 잽니다. 틈은 종이(80 g/m² ≈ 0.1 mm)로 8곳. 빡빡한 점은 <b>슬리브 바깥만</b> 갈아 냅니다 (외피는 갈지 않음). 해치 A·B 도 닫아 겉면 높이를 봅니다.`,
      `<b>표면</b>: 슬리브 바깥(L 전체 + 깃 옆)은 P120~P180 으로 광택이 없어질 때까지, 받는 외피 안쪽(분할면에서 L + 2)은 P220~P320 으로 가볍게 → 먼지 털기 → IPA 로 닦고 5분 말림. 맨손으로 만지지 않습니다.`,
      `<b>한 이음 분량만</b> 섞습니다 (약 3~5 g). 양쪽 면에 얇게 바르고, 슬리브 뿌리(깃 옆)에는 조금 더 바릅니다 (끼울 때 닦이는 끝 보충).`,
      `<b>① ${Q.bondWhere[0] || '코 1 + 띠'}</b>: 코 1 + 띠를 먼저, 그다음 코 2 를 띠에. 곧게 밀어 넣고(돌리지 않음 — 단면이 원이 아님) 평평한 판 위에서 분할면을 맞닿게 누르고 옆면 직선자로 맞춘 뒤 길이 방향 테이프 4줄 또는 고무줄로 누릅니다. 밖으로 나온 접착제는 IPA 천으로 바로 닦습니다. <b>20 °C 이상 24 h</b>.`,
      `<b>② ${Q.bondWhere[1] || '코 2 ↔ 중앙'}</b> → 24 h → <b>③ ${Q.bondWhere[2] || '중앙 ↔ 꼬리'}</b> → 24 h. 날개 뿌리를 기준 지그로 써서 비틀림 0 을 봅니다.`,
      `넘친 접착제는 안쪽(배터리 칸, 해치 턱)에서 닦습니다. 해치 A·B 를 닫아 (CR-B1) 겉면이 같은 높이인지 다시 확인합니다.`
    ]);
    h += chk([`시편 T9 결과를 PROGRESS.md 에 적음 (없으면 임시값 ${K.gap} 로 진행했다고 적음)`, `벤치 시험 통과 뒤 접착`, `이음마다 마른 끼움 · 분할면 틈 0 · 동체 길이 ${F.L} ±1`, `이음마다 24 h 경화 (한 번에 하나)`, `비틀림 0 (옆면 직선자 · 날개 뿌리)`, `해치 A·B 겉면 같은 높이`]);
    h += `<p class="a-note"><b>사용자 할 일 (나중에):</b> 접착 틈 시편 T9 (${SRC.cp}) — 지금 틈 ${K.gap} 은 임시값이고, 시편 결과가 나오면 통합 담당이 <code>fus_common.BOND_GAP</code> 을 바꾸고 접착 조각만 다시 출력합니다. 시편 때문에 다른 작업을 멈추지 않습니다.</p>`;
    return h;
  }

  /* 3-12 넓은 해치 A·B + 구입 토글 걸쇠 (rev3.8, CR-H1·CR-H2) — 근거 design/research/hatch_latch/LATCH_OPTIONS.md, fus_common.LATCH · latch_sites, 계획서 B절 */
  function hatchSection(D, Q, tbl, ol, chk, a) {
    const F = D.fus, H = F.hatch, Lt = H.latch || {};
    const SRC = { rs: a('https://uk.rs-online.com/web/p/door-latches/0687231', 'RS 687-231'), ds: a('https://nonprod.docs.rs-online.com/e37f/0900766b813883aa.pdf', 'RS 데이터시트'),
      sc: a('https://www.marek.eu/katalog-obrazku/produkt-8375/19129-97-en.pdf', 'Southco 97 카탈로그'), lo: '<code>design/research/hatch_latch/LATCH_OPTIONS.md</code>' };
    let h = `<h3 class="a-h3" id="a-hatch">3-12. 넓은 해치 A·B + 토글 걸쇠 2개 (rev3.8, CR-H1 · CR-H2)</h3>`;
    h += `<p class="a-note">해치 = 동체 위 뚜껑입니다. 기수 끝 x ${H.x1} 부터 날개 앞 x ${H.x2} 까지 덮고 옆 이음선은 z ${H.seamZ} 입니다. 길이가 출력 한계를 넘어 x ${H.cut} 에서 두 장(A 앞, B 뒤)으로 나눕니다. <b>A 뒤끝 혀(12 mm)가 B 앞 가장자리 밑으로</b> 들어가 B 가 A 뒤를 누르고, A 앞은 기수 지붕 밑 혀로 잡히며, <b>걸쇠 2개(B 앞쪽 좌우, x ${Lt.x})</b>가 두 장을 함께 잡습니다. 옛 해치 나사 4개와 자석은 없습니다.</p>`;
    h += tbl(['항목', '값', '근거'], [
      ['걸쇠 제품', `<b>${Lt.product || 'Savigny 40018 IB'}</b>`, `RC 기체·소형 케이스에 흔한 소형 스테인리스 와이어 고리 토글. 도면(구멍 피치·잠금 거리)이 공개되어 CAD 치수를 고정할 수 있음 (${SRC.rs}, ${SRC.ds}, ${SRC.lo})`],
      ['크기 · 힘', '30 × 19.5 × 6.5 mm, 클램프 147 N (15 kgf), 와이어 고리 Ø1.5 가 출력 공차 흡수', '제조사 값 (측정 아님). 해치 흡입 하중 약 15 N (추정) 대비 약 20 배'],
      ['부착', `걸쇠마다 M3×8 4개: 본체 2 (동체 옆, 구멍줄 z ${Lt.zBody}, 피치 8.5) + 걸이판 2 (해치 B 옆, z ${Lt.zKeeper}, 피치 10.5). 잠근 거리 31.1`, '구멍 Ø3.2 → M3 + 열압입 인서트 (보스 Ø ≥ 8, 깊이 ≥ 6). 나사는 옆 겉면 법선으로 곧게 (CAD screw id latch_*)'],
      ['겉면 돌출', `${Lt.protrude || 6.5} mm`, 'REQUIREMENTS 13행 돌출 예외 (CR-H2)'],
      ['대체품', 'Southco 97-30-160-12 + 걸이판 97-37-103-24 (135 N, 구멍 Ø3.3)', `조사 시점 품절 (${SRC.sc}). 바꾸면 구멍 피치가 달라 걸쇠 자리를 다시 그려야 함`]
    ]);
    h += `<h4 class="a-h4">여닫기</h4>`;
    h += ol([
      `<b>열기</b>: 걸쇠 2개를 풉니다 → 해치 B 를 곧게 들어 냅니다 (B 앞 가장자리가 A 뒤 혀에서 떨어짐) → A 뒤를 들어 8° 이하로 돌리고 뒤로 약 6 mm 밀어 기수 혀를 뺍니다.`,
      `<b>닫기</b> (반대 순서, A 먼저): A 기수 혀를 지붕 덧판 밑에 넣고 내림 → B 앞 가장자리를 A 뒤 혀 위로 얹고 뒤를 뒤 턱에 앉힘 → 걸쇠 2개 잠금.`,
      `배터리 교환·폰·STM32 정비는 해치 B 만 열어도 되는지 실물로 봅니다 (폰·보드는 x ${(F.comp.phone || F.comp.mcu || {}).x1 || ''} 부터).`
    ]);
    h += chk([`걸쇠 2개 잠금 상태에서 해치 A·B 겉면 같은 높이 (±0.5)`, `기체를 뒤집어 흔들어도 해치가 안 열림`, `걸쇠 레버가 열리는 반경 약 20 mm 안에 걸리는 것 없음`, `인서트 보스 둘레 균열 없음`]);
    h += `<p class="a-note"><b>사용자 할 일:</b> 걸쇠 실물을 사서 1조 무게·행정·레버 공간을 재고, 시편 T11 로 자리를 확인합니다 [확인 필요] (원화 가격·국내 재고 포함). 결과가 다르면 통합 담당이 <code>fus_common.LATCH</code> 를 고칩니다.</p>`;
    return h;
  }

  /* 단계별 손 작업 시간 [최소, 최대, 24h 경화 횟수] — rev3.8: 동체 접착 3곳 (한 번에 하나, 이음마다 24 h, BOND_DESIGN.md 3절). 3-9 steps 배열과 같은 순서 */
  const STEPS_H = [[2, 4, 0], [1, 2, 0], [3, 5, 0], [1, 2, 0], [3, 5, 0], [2, 3, 3], [1, 2, 0], [2, 4, 0], [2, 3, 0], [2, 3, 0], [3, 5, 0], [3, 5, 0], [1, 2, 0], [1, 2, 0], [1, 2, 0]];

  /* 3-8b 노드 클램프 · 붐 구멍 · 조임 — 노드 클램프 개선 N1~N3 (CHANGE_REQUESTS 2026-10-07),
     근거 design/research/assembly/ASSEMBLY_RESEARCH.md 규칙 4·6·7·8, N6. 꼬리 포드 구멍 위치는 CAD 값 (iface_boom.boom_holes, out_tools/tools_report.json). */
  function nodeClampSection(D, Q, tbl) {
    const W = D.wing, B = D.boom, L = D.lift;
    const a = (u, t) => `<a href="${u}" target="_blank" rel="noopener">${t}</a>`;
    const ol = items => `<ol class="a-steps">${items.map(i => `<li>${i}</li>`).join('')}</ol>`;
    const chk = items => `<div class="a-chk"><div class="a-chkh">확인 체크리스트</div>${items.map(t => `<label><input type="checkbox"> <span>${t}</span></label>`).join('')}</div>`;
    const NC = {
      holeD: 3.5, pinD: 3.2, noseFromFront: 6.0, tail2FromRear: 25.0, tail1FromRear: 139.4,   // iface_boom / iface_tail (CAD, b 2050)
      legPinDx: 13.0, legRFromRear: 409.8,                                                       // rev3.4 iface_legs.PIN_DX · iface_boom legR (CAD, b 2050)
      gaps: [0.3, 0.8, 1.2], gapDesign: 1.0, grooveClr: 0.2,                                     // iface_wing_node CLAMP_SPLIT_GAP · CLAMP_GAP_COUPONS
      tq: [0.25, 0.35], efc: 0.15
    };
    const nodeFromFront = W.xTube - B.x0;
    const tip1 = L.D * Math.sin(1 * Math.PI / 180), tip05 = L.D * Math.sin(0.5 * Math.PI / 180);
    const URL = {
      cnc: 'https://cnckitchen.com/blog/are-our-heat-set-insert-datasheets-wrong',
      loctite: 'https://assets.testequity.com/te1/Documents/pdf/loctite/Loctite_1329505_243_Technical-Datasheet_0125.pdf',
      bolt: 'https://boltscience.com/pages/vibloose.htm',
      apTips: 'https://ardupilot.org/plane/docs/quadplane-tips.html',
      arrow: 'https://arrowair.com/spearhead/reference-guide/ardupilot-quadplane'
    };
    let h = `<h3 class="a-h3">3-8b. 노드 클램프 · 붐 구멍 · 조임 (노드 클램프 개선 N1~N3)</h3>`;
    h += `<p class="a-note">붐은 노드 주 클램프(M3×20 4개)와 뒤 클램프(M3×20 <b>4개</b>, x ±7)로 잡습니다. 클램프와 캡 사이에는 일부러 <b>틈 ${f(NC.gapDesign, 1)} mm</b>를 남겨, 조이면 캡이 붐을 누르고 분할면은 닿지 않게 했습니다. 붐 회전은 마찰이 아니라 <b>붐 아래 벽의 Ø${NC.holeD} 구멍 + 캡의 PLA 핀 Ø${NC.pinD}</b>로 막습니다. 근거와 숫자는 <code>design/research/assembly/ASSEMBLY_RESEARCH.md</code>. 조임 토크·재조임 주기는 <b>추정</b>이며 시편 시험으로 확정합니다.</p>`;

    /* A. 시편 */
    h += `<h4 class="a-h4">A. 틈 시편 시험 (본 출력 전에, 붐 토막 사용)</h4>`;
    h += ol([
      `붐 지름을 캘리퍼로 세 곳(앞·가운데·뒤), 각 두 방향으로 잽니다. 평균이 ${f(B.OD, 1)} 와 0.05 넘게 다르면 CAD 담당에게 알려 <code>CAD_BOOM_OD_MEAS=실측값</code>으로 홈(실측 + ${f(NC.grooveClr, 1)})과 시편을 다시 내보낸 뒤 출력합니다. 다시 내보내기 전에 출력한 시편은 붐 지름 오차만큼 틈이 어긋납니다.`,
      `시편 3종 <code>tool_clamp_coupon_g03 / g08 / g12</code> (틈 ${NC.gaps.join(' / ')} mm)과 핀 시편 <code>tool_clamp_coupon_pin</code>을 실제 클램프와 같은 프로필·방향으로 출력합니다 (<code>design/cad/out_tools/</code>, 기체 무게에 안 들어감). 슬라이서 <b>첫 층 퍼짐 보정(elephant foot compensation) ${NC.efc} mm</b>를 켭니다.`,
      `인서트 압입 → 붐 토막(40 mm)을 끼우고 → 캡 나사 2개를 번갈아 2~3번에 나눠 조입니다 (토크 드라이버).`,
      `토크 ${NC.tq[0]} → ${f((NC.tq[0] + NC.tq[1]) / 2, 2)} → ${NC.tq[1]} Nm 단계마다 기록: ① 분할면 틈 (필러 게이지, 0이면 캡이 바닥에 닿음 = 실패) ② 토막을 손으로 비틀어 도는지 ③ 홈 가장자리 하얗게 변함·금.`,
      `<b>고르는 기준:</b> ${NC.tq[1]} Nm에서 <b>토막이 손 힘으로 돌지 않고, 분할면 틈이 남아 있는(캡이 바닥에 닿지 않는)</b> 틈 중 가장 작은 것. 결과를 CHANGE_REQUESTS.md 에 적고 CAD 담당이 <code>CLAMP_SPLIT_GAP</code>를 그 값으로 다시 내보냅니다. 시편은 길이 24 mm라 비틀림 값은 비교용입니다 (실제 클램프 44 / 28 mm).`,
      `<b>파손 토크 시험 (시편 1개 희생):</b> 0.05 Nm씩 올려 인서트가 돌거나 뽑히거나 홈이 갈라지는 토크를 적습니다. 조임 상한 = 파손 토크 × 0.5 와 ${NC.tq[1]} Nm 중 작은 값.`,
      `핀 시편으로 드릴 지그를 연습합니다: 붐 토막에 지그로 Ø${NC.holeD} 구멍을 뚫고 핀 캡을 닫아 핀이 구멍에 걸림 없이 들어가는지, 붐이 돌지 않는지 봅니다.`
    ]);
    h += chk([`틈 ${NC.gaps.join(' / ')} 결과표 (토크별 분할면 틈 · 회전 · 균열)`, `고른 틈과 조임 상한 기록`, `붐 실측 지름 기록`]);

    /* B. 붐 드릴 */
    const legs = D.fus.gear.type === 'legs' ? D.fus.gear.legs : null;
    const legFFromFront = legs ? legs.x[0] + NC.legPinDx - B.x0 : 0;
    h += `<h4 class="a-h4">B. 붐 구멍 뚫기 (드릴 지그, 붐 1개에 ${legs ? 6 : 4}개, 2개 붐 같은 순서)</h4>`;
    h += tbl(['구멍', '위치', '쓰는 곳'], [
      ['nose', `앞끝 면에서 ${f(NC.noseFromFront, 1)}`, '앞끝 마개 M3×8'],
      ['node', `앞끝 면에서 ${f(nodeFromFront, 2)} (= 주 스파 x ${f(W.xTube, 2)})`, '주 캡 회전 방지 핀 (나사 없음)'],
      ['tail1', `뒤끝 면에서 ${f(NC.tail1FromRear, 1)} (CAD 값)`, '꼬리 포드 M3×12 앞'],
      ['tail2', `뒤끝 면에서 ${f(NC.tail2FromRear, 1)} (CAD 값)`, '꼬리 포드 M3×12 뒤']
    ].concat(legs ? [
      ['legF', `앞끝 면에서 ${f(legFFromFront, 1)} (= 앞 다리 x ${legs.x[0]} + ${f(NC.legPinDx)})`, '앞 다리 엘보 회전 방지 핀 (나사 없음) — 부싱 J-legF'],
      ['legR', `뒤끝 면에서 ${f(NC.legRFromRear, 1)} (CAD 값, = 뒤 다리 x ${legs.x[1]} + ${f(NC.legPinDx)})`, '뒤 다리 엘보 회전 방지 핀 — 표시선 + 부싱 J-node']] : []));
    h += `<p class="a-note">${legs ? '여섯' : '네'} 구멍 모두 <b>설치 상태의 맨 아래 벽 한 겹</b>, 같은 모선(붐 축과 나란한 한 직선) 위, 지름 Ø${NC.holeD}, x 허용 ±0.5. 붐 자르는 길이와 꼬리 구멍 위치는 꼬리 포드가 정하므로 <code>design/cad/out_tools/tools_report.json</code> 의 값을 씁니다 (위 숫자는 b 2050 CAD 값).</p>`;
    h += ol([
      `붐 2개를 같은 길이로 자르고 끝면을 직각으로 다듬습니다 (두 붐을 나란히 놓고 함께 잼).`,
      `탁자에 붐 받침 2개와 지그 발을 놓고 붐을 올린 뒤, 지그 위 반쪽을 M3×20 4개로 가볍게 조입니다 (붐이 지그 안에서 돌지 않을 만큼).`,
      `지그를 붐 끝에서 끝까지 밀며 펜 홈으로 <b>기준선</b>을 한 번 긋습니다. 이 선이 설치했을 때 맨 아래가 됩니다. 이후 붐을 돌리지 않습니다 (받침 위에서 고무 띠로 붐을 눌러 둠).`,
      `앞끝을 멈춤판에 대고 부싱 J-nose 로 구멍 nose${legs ? `, 같은 자리에서 J-legF 로 구멍 legF (앞끝에서 ${f(legFFromFront, 1)})` : ''}.`,
      `지그를 뒤집어 뒤끝을 멈춤판에 대고 J-tail2, J-tail1. 두 구멍에 Ø${NC.holeD} 드릴 날 자루를 꽂아 수평인지 보며 기준선과 맞는지 확인합니다.`,
      `붐 2개를 나란히 맞대고 앞끝에서 ${f(nodeFromFront, 2)} 에 직각 표시선을 함께 긋습니다. J-node 양옆 눈금 홈을 표시선에, 보기 홈 가운데를 기준선에 맞추고 구멍 node.`,
      ...(legs ? [`같은 방법으로 <b>뒤끝에서 ${f(NC.legRFromRear, 1)}</b> 에 표시선을 함께 긋고 J-node 로 구멍 legR (뒤 다리 엘보 핀 — 지그 길이가 닿지 않아 표시선 방식).`] : []),
      `<b>드릴:</b> 날카로운 Ø${NC.holeD} HSS(또는 초경) 날, 저속, 구멍 자리에 마스킹 테이프, 부싱에 끝까지 대고 곧게, 누르지 말고 날이 자르게. 반대쪽 벽을 뚫지 않게 날에 테이프로 깊이 표시 (붐 지름보다 짧게).`,
      `<b>버 제거:</b> 구멍 가장자리 바깥은 #400 사포로, 안쪽은 Ø6 드릴 날을 손가락으로 반 바퀴 돌려 보풀만 걷어냅니다 (모따기 아님). 거친 가장자리는 균열 시작점입니다.`,
      `카본 가루: 방진 마스크(FFP2), 물 적신 걸레·청소기로 치움 (불지 않음).`
    ]);
    h += chk([`구멍 ${legs ? 6 : 4}개 x 가 표 ±0.5`, `${legs ? 6 : 4}개 모두 기준선 위 (눈으로 일직선)`, `가장자리 매끈, 결 갈라짐 없음`, `왼쪽·오른쪽 붐 구멍 위치 차 ≤ 0.5`]);

    /* C. 인서트 · 출력 메모 */
    h += `<h4 class="a-h4">C. 인서트 구매 · 클램프 출력 메모</h4>`;
    h += ol([
      `인서트는 <b>3D 프린트용 열압입 인서트</b>(M3, 길이 ${REQ.insLen}, 바깥이 굵은 널링·테이퍼, PLA용으로 파는 것)를 삽니다. <b>사출 성형용 인서트는 사지 않습니다</b> — 같은 M3에서 뽑힘 힘이 4배 넘게 약했습니다 (${a(URL.cnc, 'CNC Kitchen')}). 구멍 Ø${REQ.insHole} × 깊이 ${REQ.insDepth}, 인두 ${REQ.ironT[0]}~${REQ.ironT[1]} °C.`,
      `클램프 위 반쪽은 분할면을 베드에 둡니다. 홈 입구에 0.3×45° 모따기가 있지만 슬라이서 첫 층 퍼짐 보정 ${NC.efc} mm 도 켭니다.`,
      `캡은 <b>바닥(나사 머리 쪽)을 베드에</b> 둡니다. 카운터보어 어깨(높이 3.2)가 고리 모양 브리지가 되므로 슬라이서 브리지 설정을 켜고, 출력 뒤 머리 자리를 보고 처진 실은 칼로 걷어 냅니다.`,
      `붐 홈 둘레 3 mm 와 인서트 보스는 100 % 채움 modifier 그대로 (CAD 모듈 파일 <code>__mod100.stl</code>).`
    ]);

    /* D. 클램프 조립 · 조임 */
    h += `<h4 class="a-h4">D. 붐 클램프 조립 · 조임 · 표시선</h4>`;
    h += ol([
      `붐 안 배선(모터선·꼬리 서보선)은 <b>붐 위쪽(구멍 반대편)</b>에 테이프로 붙이거나 보호 튜브에 넣습니다. 노드 구멍으로 들여다봐 <b>전선이 구멍 위에 없는지</b> 확인한 뒤 캡을 닫습니다 (핀 끝이 붐 안으로 약간 들어가 피복을 누를 수 있음).`,
      `붐을 클램프 홈에 넣고 노드 구멍을 아래로 해 캡의 핀을 구멍에 끼웁니다. 붐을 앞뒤로 조금 움직여 핀이 끝까지 들어갔는지(캡이 기울지 않음) 봅니다.`,
      `나사는 <b>대각선 순서로 2~3번에 나눠</b> 조여 양쪽 분할면 틈이 같게 합니다. 마지막은 토크 드라이버로 <b>${NC.tq[0]}~${NC.tq[1]} Nm</b> (추정 — A의 시편 결과가 있으면 그 상한). 짧은 L 렌치를 손끝으로 돌리는 정도입니다.`,
      `조인 뒤 분할면 틈이 양쪽 모두 남아 있어야 합니다 (0이면 캡이 바닥에 닿은 것 → 붐을 누르는 힘이 없음, 캡 교체 또는 시편 결과로 틈 조정).`,
      `<b>풀림 표시선:</b> 페인트 마커로 나사 머리에서 캡 겉면까지 한 줄을 긋습니다. 선이 어긋나면 나사가 돈 것입니다.`,
      `<b>나사고정제·CA·접착제는 PLA 쪽 나사에 쓰지 않습니다.</b> 열가소성 플라스틱에 응력 균열 위험이 있습니다 (${a(URL.loctite, 'Loctite 243 TDS')}). 풀림은 미끄럼 없는 형상과 점검으로 막습니다 (${a(URL.bolt, 'Bolt Science')}). 금속끼리 닿는 모터 ↔ 구입 마운트 나사만 예외로 검토합니다.`,
      `구입 리프트 모터 마운트에 딸려 온 <b>M4 나사</b>는 M3 규칙의 예외로 그대로 씁니다 (금속 마운트끼리).`,
      `<b>재조임 주기 (추정):</b> 첫 비행한 날 다음 날 전부 다시 ${NC.tq[0]}~${NC.tq[1]} Nm 로 조이고 표시선을 새로 긋습니다. 그 뒤 <b>5~10회 비행마다</b> 재조임, 매 비행 전에는 표시선만 봅니다. PLA는 크리프로 예압이 줄어듭니다. 분할면 틈이 0이 되거나 홈에 금이 가면 캡·클램프를 새로 출력합니다.`
    ]);
    h += chk([`8개 클램프 나사 모두 ${NC.tq[0]}~${NC.tq[1]} Nm`, `분할면 틈 양쪽 남아 있음`, `표시선 그음`, `붐을 손으로 비틀어도 돌지 않음`, `PLA 쪽 나사에 고정제·접착제 없음`]);

    /* F. 붐 다리 (rev3.4, REQUIREMENTS 2026-10-08) — 3-8c */
    if (legs) {
      const hd = legs.hard;
      h += `<h3 class="a-h3">3-8c. 붐 다리 착륙장치 (카본 다리 4 + PLA 안장 엘보 · 발 · 유선형 덮개, rev3.4 · rev3.6)</h3>`;
      h += `<p class="a-note">옆에서 보면 冂 모양입니다. 다리는 리프트 모터 마운트 <b>바로 안쪽</b> (앞 x ${legs.x[0]} · 뒤 x ${legs.x[1]}, 모터 사이 쪽) 에 있습니다. 모터 바깥 끝에 두면 착지 하중으로 붐 응력이 허용 150 MPa 를 넘기 때문입니다 (지금 위치 앞 ${f(legs.sigLand[0])} · 뒤 ${f(legs.sigLand[1])} MPa, 4g × 1.5 착지, 추정). 땅 높이 z ${D.fus.gear.zG}: 푸셔 프롭 끝 ↔ 땅 ${f(D.clr.pushGround)} mm, 세게 내려 붐이 휘어도 약 ${f(D.clr.pushGroundHard)} mm (수직 ${legs.vSink} m/s, 추정). 엘보는 <code>gear_elbow_{front,rear}_{low,cap}_{R,L}</code>, 발은 <code>gear_foot_*</code>, 다리 유선형 덮개는 <code>gear_fair_{front,rear}_{R,L}</code> (rev3.6), 치수는 <code>design/cad/iface_legs.py</code>.</p>`;
      h += tbl(['부품', '개수', '나사 · 메모'], [
        ['엘보 아래 반쪽 (붐 안장 + 다리 소켓 + PLA 핀)', 4, '인서트 4 (분할면) + 소켓 홈 인서트 1, 그린 그대로 출력 (소켓 보스 바닥을 베드)'],
        ['엘보 위 반쪽', 4, '윗면 카운터보어 M3×20 × 4, 윗면을 베드에 출력'],
        ['발 Ø36', 4, '소켓 홈 M3×12 × 1, 원판 바닥을 베드에'],
        [`카본 다리 ${tubeTxt(legs.tube)} 롤랩`, 4, `길이 ${legs.h} (1 m 관 하나), 구멍 없음`],
        [`다리 유선형 덮개 <code>gear_fair_{front,rear}_{R,L}</code> (눈물방울 두께 ${legs.fairT || 20} × 시위 ${legs.fairC || 60}, 길이 약 155)`, 4, `<b>필수</b> (SITL S7). <b>나사 · 인서트 없음</b> — 엘보 보스 밑과 발 보스 위 사이에 끼워 갇힘 (위 · 아래 틈 각 0.5), 양 끝 뒤쪽 홈 (폭 3.2 · 깊이 9) 에 엘보 · 발 꼬리 키 (두께 2.8) 가 들어가 돌지 않음. 하나 약 17 g (모델 17.4), 4개 약 70 g`]
      ]);
      h += ol([
        `<b>출력:</b> 'block' 프로필 (벽 3 + 자이로이드 5 %, manifest 값), 소켓 둘레 · 안장 둘레 3 mm · 인서트 · 핀은 <code>__mod100.stl</code> modifier 로 채움 100 %. 서포트 없음 (아래 반쪽 밑면 45° 모따기).`,
        `<b>인서트:</b> 아래 반쪽 분할면 4개 + 소켓 홈 1개, 발 1개 (인두 ${REQ.ironT[0]}~${REQ.ironT[1]} °C, 3-3).`,
        `<b>붐 구멍:</b> 위 B 의 legF · legR (Ø${NC.holeD}, 맨 아래 벽). 붐 안 배선은 구멍 반대쪽 (위) 으로.`,
        `<b>엘보 끼우기:</b> 붐을 아래 반쪽 홈에 얹어 PLA 핀을 legF/legR 구멍에 끼움 → 위 반쪽을 덮고 M3×20 4개를 대각선 순서로 2~3번에 나눠 <b>${NC.tq[0]}~${NC.tq[1]} Nm</b> (노드 클램프와 같은 값, 추정). 분할면 틈이 양쪽 남아야 합니다. 풀림 표시선을 긋습니다. 프롭을 달기 <b>전</b>에 합니다 (앞 엘보 나사 드라이버가 프롭 날과 겹침).`,
        `<b>덮개 출력 (<code>gear_fair_*</code> 4개):</b> 세워서 (아래끝 면을 베드에, 길이 약 155 방향이 Z). <b>벽 1줄 (0.45) · 위/아래 층 0 · 채움 0</b> — 바깥 눈물방울 벽과 관 구멍 둘레가 각각 1줄입니다. 구멍이 있어 나선 vase 모드로는 안 되므로 보통 모드에서 이 설정으로 뽑습니다. 서포트 · modifier 없음, 브림 5 정도 (선택). 양 끝 뒤쪽 홈이 막히지 않았는지, 앞전 · 뒷전에 구멍이 없는지 봅니다. 하나 약 17 g (±10 %: 15.7~19.1 g, TEST_PLAN 부록 A).`,
        `<b>덮개 끼우기 (다리 관 → 엘보 전에):</b> 덮개는 나사가 없고 엘보 · 발 사이에 갇히므로 <b>다리 관을 엘보에 꽂기 전에</b> 관에 먼저 끼웁니다. 순서 = ① 덮개를 관에 밀어 끼움 (구멍 = 관 + 0.4, 손으로 미끄러짐) → ② 관 윗끝을 엘보 소켓에 꽂되 덮개 <b>위끝 홈</b>을 엘보 꼬리 <b>키</b>에 맞춰 함께 밀어 올림 → ③ 발을 관 아래끝에 끼우며 발 꼬리 키를 덮개 <b>아래끝 홈</b>에 맞춤 → ④ 엘보 귀 · 발 홈 M3×12 조임 (아래 다리 관 · 발 단계). 홈은 덮개 <b>뒤쪽</b>에만 있으므로 키가 들어가면 방향이 저절로 맞습니다 — 둥근 앞전이 <b>기체 앞 (비행 방향)</b>, 뾰족한 뒷전이 뒤. 키가 홈에 안 들어간 채로 조이지 않습니다 (덮개 끝이 눌려 깨짐).`,
        `<b>다리 관:</b> (덮개를 끼운 관) 끝면을 미리 #240 사포로 직각 · 매끈하게. 엘보 소켓 끝까지 (${legs.sock} mm) 밀어 넣고 귀의 M3×12 를 홈이 거의 닫힐 때까지 (손끝 힘, 약 ${NC.tq[0]} Nm). 관에 구멍을 뚫지 않습니다.`,
        `<b>발:</b> 발 소켓 (${legs.footSock} mm) 에 끼우고 M3×12 로 같은 방법 (덮개 아래끝 홈에 발 키가 들어간 상태로). 고무 패드는 선택 (끼우는 캡형만, 접착 금지).`,
        `<b>다리 유선형 덮개 확인:</b> 위 · 아래 끝 틈 각 약 0.5 (덮개가 위아래로 살짝 덜걱거림만, 끼임 없음). 덮개를 손으로 돌려도 돌지 않아야 합니다 (돌면 키가 홈에서 빠진 것 → 발을 풀고 다시). 뒷전이 비행 방향과 나란한지 <b>±2°</b>: 동체 중심선과 평행하게 실을 치고 덮개 위 · 아래 끝에서 앞전과 뒷전의 실까지 거리를 재어, 시위 ${legs.fairC || 60} mm 에서 차이 ≤ 2 mm (${legs.fairC || 60} × tan 2° ≈ ${f((legs.fairC || 60) * Math.tan(2 * Math.PI / 180), 1)}). 덮개 방향은 엘보 (붐 강철 핀) 를 따르므로 어긋나면 엘보 · 핀부터 봅니다. <b>덮개 없이 비행하지 않습니다.</b> 맨 다리는 항력이 커서 (다리 f ${legs.drag && legs.drag.fBare ? f(legs.drag.fBare, 3) : '0.019'} → 덮개 ${legs.drag && legs.drag.fFaired ? f(legs.drag.fFaired, 3) : '0.004'} m², 추정) 배터리 끝 21 V 에서 천이가 끝나지 않습니다 (SITL S7: 20.4 m/s 에서 멈춘 뒤 Q_TRANS_FAIL → QRTL, design/sim/SITL_REPORT.md 6장).`,
        `<b>확인:</b> 평평한 바닥에 세워 다리 4개가 함께 닿는지, 다리가 수직인지 (추 실 ±1°), 엘보를 손으로 비틀어 돌지 않는지 봅니다. 엘보 비틀림은 마찰 + 핀 1개라 옆으로 미끄러지는 착지는 피합니다 (아래 주의).`,
        `<b>점검:</b> 매 비행 전 표시선 · 엘보 금 · 다리 관 갈라짐 · 덮개 4개 달림 (금 · 찌그러짐 없음, 돌지 않음). 노드 클램프와 같은 재조임 주기 (첫 비행 다음 날, 그 뒤 5~10회마다).`
      ]);
      h += `<p class="a-note"><b>주의 (모두 추정):</b> 세게 내리면 (수직 ${legs.vSink} m/s, 다리·발 눌림 무시) 다리 힘이 최대 약 ${f(hd.Fleg)} N, 붐 응력이 다리 4개 ${f(hd.sigBoom4)} · 한쪽 끝 2개 ${f(hd.sigBoom)} MPa 까지 갈 수 있습니다 (설계 착지 하중 4g × 1.5 의 약 ${f(hd.Fleg / legs.FfootU, 1)} 배). 그래서 착지 마지막 속도를 낮게 둡니다 (Q_LAND_FINAL_SPD 0.5 m/s 이하 권장). 옆 마찰이 크면 붐이 비틀려 엘보 핀 Ø${NC.pinD} 에 걸리므로 풀밭 · 모래에서 옆으로 미끄러지는 착지를 피합니다. 첫 비행 전 낮은 높이에서 떨어뜨려 보는 시험을 권합니다.</p>`;
      h += chk([`엘보 8 반쪽 · 발 4 출력, 서포트 없음`, `덮개 <code>gear_fair_*</code> 4개 출력 (벽 1줄 · 위/아래 0 · 채움 0, 세워서), 하나 15.7~19.1 g`, `엘보 M3×20 16개 ${NC.tq[0]}~${NC.tq[1]} Nm, 표시선`, `다리 관 4개 같은 길이 ${legs.h} ±1`, `다리 유선형 덮개 4개: 위 · 아래 끝 홈에 엘보 · 발 키가 들어감, 앞전이 앞 · 뒷전이 뒤, 비행 방향과 나란함 ±2° (시위 ${legs.fairC || 60} 에서 ≤ 2 mm), 손으로 돌려도 돌지 않음, 위 · 아래 틈 남음`, `발 4개 바닥에 함께 닿음, 다리 수직`, `엘보가 붐에서 돌지 않음 (핀이 구멍에)`]);
    }

    /* E. 모터 정렬 */
    h += `<h4 class="a-h4">E. 리프트 모터 정렬 (1° 이내)</h4>`;
    h += `<p class="a-note">붐 롤은 노드 핀이 정하므로 모터 정렬은 클램프를 돌려 맞추지 않습니다. 기체를 수평으로 받치고 프롭 끝과 탁자 사이 높이를 앞뒤·좌우로 잽니다. 각도 = asin(끝 높이 차 ÷ 프롭 지름). 프롭 ${f(L.D)} mm 에서 <b>1° ≈ 끝 높이 차 ${f(tip1, 1)} mm</b>, 0.5° ≈ ${f(tip05, 1)} mm (18″ = 457 mm 에서 1° ≈ 8 mm). 의도한 바깥 기울기 대비 오차가 1° 넘으면 고칩니다. 측정 절차·계산기는 5-9 절 (${a(URL.apTips, 'ArduPilot QuadPlane tips')}, ${a(URL.arrow, 'Arrow Air')}).</p>`;
    return h;
  }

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
    // 노드블록
    s.rect(X(S.xBlk0), Y(W.yb - S.wBlk / 2), (S.xBlk1 - S.xBlk0) * sc, S.wBlk * sc, 'a-node');
    // 붐
    s.rect(X(B.x0), Y(W.yb - B.r), B.L * sc, 2 * B.r * sc, 'a-boom');
    // 꼬리 조인트
    s.rect(X(T.xFinTE - T.jointL), Y(W.yb - B.r - 3), T.jointL * sc, (2 * B.r + 6) * sc, 'a-node');
    // 스파: 중앙(끼움 고정), 외측(패널 끼움 고정 + 착탈 소켓)
    const sw = Math.max(5, S.centre.D * sc);
    const bar = (x, y1, y2, wpx, cls) => s.rect(X(x) - wpx / 2, Y(y1), wpx, (y2 - y1) * sc, cls);
    bar(W.xTube, 0, Q.cEndC, sw, 'a-fixed');
    bar(W.xTube, Q.oStart, W.yb + S.wBlk / 2, Math.max(4, S.outer.D * sc), 'a-noglue');
    bar(W.xTube, W.yb + S.wBlk / 2, S.yEnd, Math.max(4, S.outer.D * sc), 'a-fixed');
    bar(W.xRear, 0, W.yb - S.wBlk / 2 + Q.insR, 3.5, 'a-fixed');
    bar(W.xRear, W.yb + S.wBlk / 2 - Q.insR, W.yb + S.wBlk / 2, 3.5, 'a-noglue');
    bar(W.xRear, W.yb + S.wBlk / 2, S.yEnd, 3.5, 'a-fixed');
    // 수평꼬리 스파
    bar(T.xStabRod, 0, W.yb + 3, 3.5, 'a-fixed');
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
    s.rect(lx, ly, 26, 10, 'a-fixed'); s.text(lx + 32, ly + 10, '끼움 고정 (나사로 빠짐 방지)', 'a-lbls');
    s.rect(lx, ly + 20, 26, 10, 'a-noglue'); s.text(lx + 32, ly + 30, '착탈 구간 (소켓)', 'a-lbls');
    s.rect(lx, ly + 40, 26, 10, 'a-node'); s.text(lx + 32, ly + 50, '노드블록 / 꼬리 조인트', 'a-lbls');
    s.lead(X(S.xBlk0) + 4, Y(W.yb - S.wBlk / 2) + 4, X(S.xBlk0) - 60, Y(W.yb - S.wBlk / 2) - 34, '소켓 ' + S.insC + ' | 틈 ' + f(Q.sockGap, 1) + ' | ' + S.insO, 'end');
    return s.svg('스파 붐 삽입 순서');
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
    s.text(W0 / 2, fy0 - 16, '정면 (코에서 봄) — ' + (W.dih ? '상반각' : '날개 끝 높이') + ' · 붐 간격 · 핀 수직', 'a-ttl', 'middle');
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
    s.text(FX(0), FZ(Q.Z0) + 58, (W.dih ? '날개 끝은 위로 ' + f(Q.dzTip, 1) + ' mm (상반각 ' + W.dih + '°)' : '평평한 날개 (상반각 0°) — 끝 높이 좌우 같게') + ', 핀은 작업대에 직각', 'a-lbls', 'middle');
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
    if (Q.nEle > 1) s.rect(X(T.xs + T.ch - T.elevC), Y(1), T.elevC * sc, (W.yb - 1) * sc, 'a-ctrl'); else s.rect(X(T.xs + T.ch - T.elevC), Y(0), T.elevC * sc, W.yb * sc, 'a-ctrl');
    // 서보
    const sv = (x, y, t) => { s.rect(X(x) - 9, Y(y) - 6, 18, 12, 'a-servo'); s.text(X(x), Y(y) - 10, t, 'a-lbls', 'middle'); };
    sv(Q.xSvA, W.ail.ym, '보조익 서보');
    if (Q.nEle > 1) { sv(Q.xSvT, W.yb, '방향타 서보 (기운 핀)'); sv(Q.xSvE, Q.ySvE, '승강타 서보 R (L 대칭)'); }
    else sv(Q.xSvT, W.yb, '방향타 + 승강타 서보 (핀 안)');
    // STM32 보드 (rev3.8, 왼쪽 벽 — 평면도는 오른쪽 반이라 가운데에 표시)
    s.rect(X(Q.cFC.x1), Y(-12), (Q.cFC.x2 - Q.cFC.x1) * sc, 24 * sc + 4, 'a-fc'); s.text(X(Q.xFC), Y(0) + 24, D.fus.comp.mcu ? 'STM32' : 'FC', 'a-lbls', 'middle');
    // 경로
    s.poly([[X(Q.xFC), Y(6)], [X(W.xTube + 20), Y(6)], [X(W.xTube + 20), Y(W.ail.ym)], [X(Q.xSvA), Y(W.ail.ym)]], 'a-route', false);
    s.poly([[X(Q.xFC), Y(10)], [X(W.xRear - 10), Y(10)], [X(W.xRear - 10), Y(W.yb)], [X(Q.xSvT), Y(W.yb)]], 'a-route', false);
    s.text(X(W.xTube + 20) - 6, Y((W.yb + W.ail.ym) / 2 + 30), '보조익 연장선 ' + Q.lead.ail, 'a-lbls', 'end');
    if (Q.nEle > 1) s.poly([[X(Q.xSvT), Y(W.yb)], [X(Q.xSvE), Y(W.yb - 10)], [X(Q.xSvE), Y(Q.ySvE)]], 'a-route', false);
    s.text(X((W.xRear + Q.xSvT) / 2), Y(W.yb) + 22, '붐 안 → 꼬리 연장선 방향타 ' + Q.lead.rud + ' / 승강타 ' + Q.lead.ele, 'a-lbls', 'middle');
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
.asm table.a-fill td{min-width:64px;height:22px}
.asm code{font-family:Consolas,"D2Coding",monospace;background:#f1f5f9;padding:0 4px;border-radius:4px;font-size:12.5px}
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
.a-dwg .a-fixed{fill:#f97316;stroke:#9a3412;stroke-width:.8}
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
