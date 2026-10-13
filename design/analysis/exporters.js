/* =====================================================================
   exporters.js — computeDesign() 결과(G)를 해석 프로그램 입력 파일로 변환
     · AVL      : .avl (기하) + .mass (질량) + 동체 BFILE(.dat)
     · XFLR5    : Plane XML (주익 + 수평꼬리 + 쌍수직꼬리 + 점질량)
     · OpenVSP  : .vspscript (vspscript.exe 또는 vsp GUI 의 File > Run Script 로 실행 → .vsp3 저장)
     · 익형     : sd7062.dat (XFLR5·XFOIL·AVL 공용)
   좌표계 (세 프로그램 공통, 설계도와 같음): x = 코 끝에서 뒤쪽 +, y = 오른쪽 날개 +, z = 위 +
   단위: AVL·OpenVSP = mm·g, XFLR5 = m·kg (파일 안에 단위 선언)
   사용: 브라우저 <script src="exporters.js"> → window.Exporters / node require('./exporters')
   ===================================================================== */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.Exporters = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  /* SD7062 좌표 (airframe_design.html 과 같은 값, Selig 형식 TE→윗면→LE→아랫면→TE) */
  const SD7062 = [[1.00000,0.0],[0.99652,0.00057],[0.98634,0.00242],[0.97004,0.00571],[0.94818,0.01036],[0.92127,0.01615],[0.88967,0.02289],[0.85381,0.03049],[0.81427,0.03885],[0.77166,0.04778],[0.72662,0.05702],[0.67973,0.06626],[0.63154,0.07517],[0.58254,0.08347],[0.53322,0.09089],[0.48402,0.09723],[0.43540,0.10229],[0.38779,0.10592],[0.34159,0.10801],[0.29720,0.10846],[0.25496,0.10722],[0.21521,0.10428],[0.17825,0.09965],[0.14432,0.09340],[0.11363,0.08562],[0.08637,0.07647],[0.06269,0.06616],[0.04272,0.05491],[0.02650,0.04300],[0.01410,0.03081],[0.00562,0.01871],[0.00103,0.00711],[0.00027,-0.00327],[0.00425,-0.01115],[0.01414,-0.01701],[0.02991,-0.02205],[0.05099,-0.02623],[0.07710,-0.02948],[0.10798,-0.03179],[0.14328,-0.03319],[0.18265,-0.03367],[0.22570,-0.03327],[0.27199,-0.03206],[0.32105,-0.03010],[0.37238,-0.02747],[0.42547,-0.02426],[0.47979,-0.02064],[0.53477,-0.01680],[0.58975,-0.01295],[0.64403,-0.00927],[0.69692,-0.00593],[0.74768,-0.00307],[0.79557,-0.00079],[0.83990,0.00087],[0.87998,0.00189],[0.91518,0.00230],[0.94491,0.00216],[0.96864,0.00163],[0.98593,0.00092],[0.99646,0.00027],[1.00000,0.00000]];

  const DEG = Math.PI / 180;
  const n = (v, d) => { const r = Number(v).toFixed(d == null ? 2 : d); return r === '-0.00' || /^-0\.?0*$/.test(r) ? r.replace('-', '') : r; };
  const pad = (s, w) => String(s).padStart(w);
  const nacaCode = tc => String(Math.round(tc * 100)).padStart(4, '0');      // 0.09 → "0009"
  const xmlEsc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

  /* ---------------- 공통 기하 요약 ---------------- */
  /** G 에서 해석용 평면형 값을 뽑아냄 (모두 mm, °) */
  function planform(G) {
    const W = G.wing, T = G.tail, B = G.boom, F = G.fus;
    const leZ = y => { const s = W.sec(y); return s.pts.reduce((m, p) => p[0] < m[0] ? p : m)[1]; };   // 비틀린 단면의 LE 높이
    const ySt = [0, W.yb, W.ail.y1, W.ail.y2, W.b / 2].filter((y, i, a) => a.indexOf(y) === i).sort((a, b) => a - b);
    const wing = ySt.map(y => ({ y, x: W.xLE, z: leZ(y), c: W.chord(y), inc: W.incAt(y),
      ail: y >= W.ail.y1 - 1e-6 && y <= W.ail.y2 + 1e-6 }));
    const isPi = T.type === 'pi';
    // 수직꼬리: 붐 중심 zB 에서 시위 cfr, zB+hf 에서 cft, TE 는 수직(x = xFinTE)
    const finC = z => T.cfr - (T.cfr - T.cft) * (z - B.z) / T.hf;
    const z0 = B.z + B.r, z1 = isPi ? T.zStabCL : B.z + T.hf;               // 붐 윗면 ~ (∩: 수평꼬리 시위선 / U: 핀 끝)
    let fin = [z1, z0].map(z => ({ z, c: finC(z), x: T.xFinTE - finC(z), y: B.y }));   // 위 → 아래 (AVL 권장 순서)
    // rev3.8 GV293 꼬리: 핀이 안쪽으로 cant° 기욺 (뿌리 y = 붐, 끝 y = Bfc/2), LE·TE 후퇴 swLE·swTE (computeDesign 6절과 같은 식)
    const canted = isPi && T.cant != null && T.Bfc;
    if (canted) {
      const tC = Math.tan(T.cant * DEG), tL = Math.tan(T.swLE * DEG), tT = Math.tan(T.swTE * DEG), zr = T.zr != null ? T.zr : z0;
      fin = [z1, z0].map(z => { const xl = T.X0 + tL * (z - zr), xt = T.xFinTE + tT * (z - zr); return { z, x: xl, c: xt - xl, y: B.y - (z - B.z) * tC }; });
    }
    return {
      W, T, B, F, isPi, wing, canted,
      stab: { x: T.xs, z: T.zStabCL, c: T.ch, half: canted ? T.Bfc / 2 : W.yb, inc: G.aero.itStab || 0, tc: T.tcS, hinge: 1 - T.elevC / T.ch },
      fin: { y: B.y, sec: fin, tc: T.tcF, rudC: T.rudC, cant: canted ? T.cant : 0 },
      ail: { hinge: W.ail.hinge }
    };
  }

  /** 동체 단면 → 등가 원형 직경 (AVL BODY, 단면적 같게) */
  function fusEquiv(G, step) {
    const F = G.fus, st = F.st; step = step || 10;
    const rcAt = x => { for (let i = 1; i < st.length; i++) if (x <= st[i].x) { const t = (x - st[i - 1].x) / ((st[i].x - st[i - 1].x) || 1); return st[i - 1].rc + t * (st[i].rc - st[i - 1].rc); } return st[st.length - 1].rc; };
    const out = [];
    for (let x = 0; x <= F.L + 1e-6; x += step) {
      const xx = Math.min(x, F.L), w = F.wAt(xx), zt = F.ztAt(xx), zb = F.zbAt(xx), h = zt - zb, r = Math.min(rcAt(xx), w, h / 2);
      const A = Math.max(0, 2 * w * h - (4 - Math.PI) * r * r);
      out.push({ x: xx, zc: (zt + zb) / 2, d: Math.sqrt(4 * A / Math.PI) });
      if (xx >= F.L) break;
    }
    if (out[out.length - 1].x < F.L) { const x = F.L; out.push({ x, zc: (F.ztAt(x) + F.zbAt(x)) / 2, d: out[out.length - 1].d }); }
    return out;
  }

  /* ---------------- 질량 분포 ----------------
     computeParts 의 무게예산 항목(x,z 만 있음)을 이름으로 분류해 y 방향으로 펼침 → 롤·요 관성모멘트가 나오게.
     cfg: 'vtol' = 전체, 'plane' = VTOL 전용(V) 항목 제외. payload = {g, x, z} 추가 탑재물(선택). */
  function massItems(G, opt) {
    opt = opt || {};
    const cfg = opt.cfg || 'vtol';
    const W = G.wing, T = G.tail, B = G.boom, L = G.lift, F = G.fus, S = G.spar;
    const out = [];
    const put = (name, g, x, y, z, grp) => { if (g > 0) out.push({ n: name, g, x, y, z, grp: grp || 'point' }); };
    const strips = (name, g, y0, y1, fx, fz, wfun, nS, grp) => {          // 좌우 대칭으로 띠 nS 개씩
      nS = nS || 8; const ys = [], ws = [];
      for (let i = 0; i < nS; i++) { const y = y0 + (i + 0.5) * (y1 - y0) / nS; ys.push(y); ws.push(wfun ? wfun(y) : 1); }
      const sw = ws.reduce((a, b) => a + b, 0);
      ys.forEach((y, i) => { const gi = g * ws[i] / sw / 2; put(name + ' R' + (i + 1), gi, fx(y), y, fz(y), grp); put(name + ' L' + (i + 1), gi, fx(y), -y, fz(y), grp); });
    };
    const pair = (name, g, x, y, z, grp) => { put(name + ' R', g / 2, x, y, z, grp); put(name + ' L', g / 2, x, -y, z, grp); };
    const quad = (name, g, z, grp) => { ['앞', '뒤'].forEach((s, i) => pair(name + ' ' + s, g / 2, i ? L.xr : L.xf, B.y, z, grp)); };
    const items = (G.parts && G.parts.items) || [];
    for (const it of items) {
      if (cfg === 'plane' && it.c === 'V') continue;
      const nm = it.n, g = it.g;
      const has = s => nm.indexOf(s) >= 0;
      if (has('주익 출력물')) strips('주익', g, 0, W.b / 2, y => W.xLE + 0.45 * W.chord(y), y => W.zTubeAt(y), y => W.chord(y), 10, 'wing');
      else if (has('외측 주스파')) strips('외측 주스파', g, W.yb, S.yEnd, () => W.xTube, y => W.zTubeAt(y), null, 4, 'wing');
      else if (has('중앙 주스파')) strips('중앙 주스파', g, 0, W.yb, () => W.xTube, () => W.zTube0, null, 3, 'wing');
      else if (has('뒤 스파')) strips('뒤 스파', g, 0, 0.45 * W.b, () => W.xRear, y => W.zTubeAt(y), null, 6, 'wing');
      else if (has('보조익 서보')) pair('보조익 서보', g, it.x, W.ail.ym, W.zTubeAt(W.ail.ym), 'point');
      else if (has('수평꼬리 출력물')) strips('수평꼬리', g, 0, W.yb, () => it.x, () => it.z, null, 3, 'stab');
      else if (has('수직꼬리 출력물')) pair('수직꼬리', g, it.x, B.y, it.z, 'fin');
      else if (has('수평꼬리 스파')) { const gs = (G.struct && G.struct.gStab) || g / 2; strips('수평꼬리 스파', gs, 0, W.yb, () => T.xStabRod, () => T.zStabCL, null, 3, 'point'); pair('핀 스파', g - gs, T.xStabRod, B.y, (B.z + T.zFinTop) / 2, 'point'); }
      else if (has('붐 리브') || has('조인트블록') || has('승강타 1 + 방향타') || has('붐 앞 연장부') || has('리프트 전원선') || /^카본: 붐 /.test(nm)) pair(nm, g, it.x, B.y, it.z, 'point');
      else if (has('리프트 모터 마운트') || has('리프트 모터') || has('리프트 프롭') || has('리프트 ESC')) quad(nm, g, it.z, 'point');
      else if (has('랜딩기어') || has('착륙다리')) pair(nm, g, it.x, F.gear.type === 'legs' ? B.y : F.gear.track / 2, it.z, 'point');
      else put(nm, g, it.x, 0, it.z, 'point');
    }
    if (opt.payload && opt.payload.g > 0) put(opt.payload.n || '탑재물', opt.payload.g, opt.payload.x, 0, opt.payload.z, 'point');
    return out;
  }
  function massSummary(list) {
    const m = list.reduce((s, q) => s + q.g, 0);
    const c = k => list.reduce((s, q) => s + q.g * q[k], 0) / m;
    const x = c('x'), y = c('y'), z = c('z');
    let Ixx = 0, Iyy = 0, Izz = 0;
    list.forEach(q => { const dx = q.x - x, dy = q.y - y, dz = q.z - z; Ixx += q.g * (dy * dy + dz * dz); Iyy += q.g * (dx * dx + dz * dz); Izz += q.g * (dx * dx + dy * dy); });
    return { m, x, y, z, Ixx: Ixx * 1e-9, Iyy: Iyy * 1e-9, Izz: Izz * 1e-9 };   // g·mm² → kg·m²
  }

  /* ---------------- 익형 파일 ---------------- */
  function sd7062Dat() { return 'SD7062\n' + SD7062.map(p => ' ' + p[0].toFixed(5) + '  ' + p[1].toFixed(5)).join('\n') + '\n'; }
  function nacaDat(tc, nPts) {
    nPts = nPts || 60; const up = [], lo = [];
    for (let i = 0; i <= nPts; i++) { const x = (1 - Math.cos(Math.PI * i / nPts)) / 2; const yt = 5 * tc * (0.2969 * Math.sqrt(x) - 0.1260 * x - 0.3516 * x * x + 0.2843 * x ** 3 - 0.1015 * x ** 4); up.push([x, yt]); lo.push([x, -yt]); }
    const pts = up.reverse().concat(lo.slice(1));
    return 'NACA ' + nacaCode(tc) + '\n' + pts.map(p => ' ' + p[0].toFixed(5) + '  ' + p[1].toFixed(5)).join('\n') + '\n';
  }

  /* =====================================================================
     1. AVL (.avl + .mass + 동체 bfile)
     ===================================================================== */
  function toAVL(G, opt) {
    opt = Object.assign({ name: 'quadplane', body: false, cfg: 'vtol', CDp: 0.030, payload: null }, opt || {});
    const P = planform(G), W = P.W, T = P.T, A = G.aero;
    const ml = massItems(G, opt), ms = massSummary(ml);
    const bodyFile = opt.name + '_fus.dat';
    const L = [];
    const ln = s => L.push(s);
    ln(opt.name + '  b=' + W.b + 'mm  (airframe_design.html computeDesign 자동 생성)');
    ln('# 단위: 길이 mm, 각도 deg.  x 뒤 +, y 오른쪽 +, z 위 +.  원점 = 동체 코 끝');
    ln('# 주익 SD7062, 꼬리 ' + T.afS + ', 꼬리 형식 ' + (P.isPi ? '∩ (수평꼬리가 수직꼬리 위)' : 'U (수평꼬리가 붐 높이)'));
    ln('#Mach'); ln('0.0');
    ln('#IYsym  IZsym  Zsym'); ln('0  0  0.0');
    ln('#Sref(mm2)  Cref(mm)  Bref(mm)'); ln(n(W.S, 0) + '  ' + n(W.MAC, 2) + '  ' + n(W.b, 1));
    ln('#Xref  Yref  Zref   (설계 CG = 30% MAC, z = 무게예산 z_CG)'); ln(n(ms.x, 1) + '  0.0  ' + n(ms.z, 1));
    ln('#CDp  (동체·붐·모터·기어 기생항력 대략값 — 실측/CFD로 보정)'); ln(n(opt.CDp, 4));
    ln('');
    // ---- 주익 ----
    ln('#' + '='.repeat(60));
    ln('SURFACE'); ln('Wing');
    ln('#Nchord  Cspace'); ln('12  1.0');
    ln('COMPONENT'); ln('1');
    ln('YDUPLICATE'); ln('0.0');
    ln('ANGLE'); ln('0.0');
    const half = W.b / 2, NS = opt.nSpanWing || 30;
    P.wing.forEach((s, i) => {
      const next = P.wing[i + 1];
      const ns = next ? Math.max(2, Math.round(NS * (next.y - s.y) / half)) : 0;
      ln('#' + '-'.repeat(50) + '  y=' + n(s.y, 0) + (s.y === W.yb ? ' (붐 위치, 중앙/외측 경계)' : '') + (s.y === W.ail.y1 ? ' (보조익 시작)' : '') + (s.y === W.ail.y2 ? ' (보조익 끝)' : '') + (s.y === half ? ' (날개끝)' : ''));
      ln('SECTION');
      ln('#Xle  Yle  Zle  Chord  Ainc  Nspan  Sspace');
      ln([n(s.x, 2), n(s.y, 2), n(s.z, 2), n(s.c, 2), n(s.inc, 3), ns, next ? '1.0' : '0'].join('  '));
      ln('AIRFOIL'); SD7062.forEach(p => ln(' ' + p[0].toFixed(5) + '  ' + p[1].toFixed(5)));
      ln('');
      if (s.ail) { ln('CONTROL'); ln('#name  gain  Xhinge  XYZhvec  SgnDup'); ln('aileron  1.0  ' + n(P.ail.hinge, 3) + '  0. 0. 0.  -1.0'); }
    });
    ln('');
    // ---- 수평꼬리 ----
    const st = P.stab, nc = nacaCode(st.tc);
    ln('#' + '='.repeat(60));
    ln('SURFACE'); ln('Horizontal tail');
    ln('#Nchord  Cspace'); ln('8  1.0');
    ln('COMPONENT'); ln('2');
    ln('YDUPLICATE'); ln('0.0');
    ln('ANGLE'); ln(n(st.inc, 2));
    [0, st.half].forEach((y, i) => {
      ln('SECTION'); ln('#Xle  Yle  Zle  Chord  Ainc  Nspan  Sspace');
      ln([n(st.x, 2), n(y, 2), n(st.z, 2), n(st.c, 2), '0.0', i ? 0 : Math.max(6, Math.round(NS * st.half / half)), i ? '0' : '1.0'].join('  '));
      ln('NACA'); ln(nc);
      ln('CONTROL'); ln('#name  gain  Xhinge  XYZhvec  SgnDup'); ln('elevator  1.0  ' + n(st.hinge, 3) + '  0. 0. 0.  1.0');
    });
    ln('');
    // ---- 수직꼬리 2장 (오른쪽을 정의, YDUPLICATE 로 왼쪽) ----
    const fn = P.fin, ncf = nacaCode(fn.tc), hFin = fn.sec[0].z - fn.sec[1].z;
    ln('#' + '='.repeat(60));
    ln('SURFACE'); ln('Fin (twin, on booms)');
    ln('#Nchord  Cspace'); ln('8  1.0');
    ln('COMPONENT'); ln('2');
    ln('YDUPLICATE'); ln('0.0');
    ln('ANGLE'); ln('0.0');
    fn.sec.forEach((s, i) => {
      ln('SECTION'); ln('#Xle  Yle  Zle  Chord  Ainc  Nspan  Sspace');
      ln([n(s.x, 2), n(s.y, 2), n(s.z, 2), n(s.c, 2), '0.0', i ? 0 : Math.max(5, Math.round(NS * hFin / half)), i ? '0' : '1.0'].join('  '));
      ln('NACA'); ln(ncf);
      ln('CONTROL'); ln('#name  gain  Xhinge  XYZhvec  SgnDup   (두 방향타가 같은 쪽으로 → 대칭복사 부호 -1)');
      ln('rudder  1.0  ' + n(1 - fn.rudC / s.c, 3) + '  0. 0. 0.  -1.0');
    });
    ln('');
    // 동체: AVL 세장체 모델은 날개 와류가 동체 축에 가까우면 행렬이 특이해져 발산함(b=1200 에서 확인) → 기본은 주석 처리.
    //       켜려면 opt.body=true 이거나 아래 줄 앞의 '#' 를 지움. 동체 불안정 효과는 손계산 ΔFus 로 따로 빼서 볼 것.
    ln('#' + '='.repeat(60));
    ln('# 동체(포드): 같은 단면적의 원형으로 근사한 ' + bodyFile + ' (같은 폴더).');
    ln('# AVL 동체 모델은 이 기체(높은 날개가 동체에 붙음)에서 수치 발산이 날 수 있어 기본은 꺼 둠.');
    const bl = ['BODY', 'Fuselage pod', '#Nbody  Bspace', '24  1.0', 'BFILE', bodyFile];
    bl.forEach(t => ln((opt.body ? '' : '#') + t));
    ln('');
    const avl = L.join('\n') + '\n';

    // ---- .mass ----
    const M = [];
    const m = s => M.push(s);
    m('# ' + opt.name + '  질량 분포 (' + (opt.cfg === 'plane' ? '비행기 모드: VTOL 전용 부품 제외' : 'VTOL 전체') + ')  b=' + W.b + 'mm');
    m('# 무게예산(computeParts) 항목을 좌우로 펼친 점질량. 추정 ±20 % — 실측 무게·CG 로 보정할 것');
    m('# 합계 ' + n(ms.m, 0) + ' g,  CG x=' + n(ms.x, 1) + ' z=' + n(ms.z, 1) + ' mm,  Ixx=' + n(ms.Ixx, 4) + ' Iyy=' + n(ms.Iyy, 4) + ' Izz=' + n(ms.Izz, 4) + ' kg·m²');
    m('Lunit = 0.001 m'); m('Munit = 0.001 kg'); m('Tunit = 1.0 s');
    m('g   = 9.81'); m('rho = 1.225');
    m('#  mass(g)   x(mm)     y(mm)     z(mm)    Ixx  Iyy  Izz   ! 항목');
    ml.forEach(q => m(pad(n(q.g, 2), 9) + ' ' + pad(n(q.x, 1), 9) + ' ' + pad(n(q.y, 1), 9) + ' ' + pad(n(q.z, 1), 9) + '    0    0    0   ! ' + q.n));
    const mass = M.join('\n') + '\n';

    // ---- 동체 bfile (원형 등가, 실제 mm 좌표 그대로) ----
    const fe = fusEquiv(G);
    const top = fe.slice().reverse().map(q => [q.x, q.zc + q.d / 2]);
    const bot = fe.slice(1).map(q => [q.x, q.zc - q.d / 2]);
    const bfile = 'Fuselage_equiv_round\n' + top.concat(bot).map(p => ' ' + p[0].toFixed(2) + '  ' + p[1].toFixed(2)).join('\n') + '\n';

    // ---- 실행 예시 명령 ----
    const run = [
      'LOAD ' + opt.name + '.avl', 'MASS ' + opt.name + '.mass', 'MSET', '0', 'OPER',
      'C1', 'V ' + n(A.Vcr, 1), '', 'D2 PM 0', 'X', 'ST', '', '', 'QUIT'
    ].join('\n') + '\n';
    return { avl, mass, bfile, bodyFile, run, massSummary: ms, items: ml };
  }

  /* =====================================================================
     2. XFLR5 Plane XML (v6.x "Import plane from XML")
     ===================================================================== */
  function toXFLR5(G, opt) {
    opt = Object.assign({ name: 'Quadplane b' + G.wing.b, cfg: 'vtol', payload: null }, opt || {});
    const P = planform(G), W = P.W, T = P.T, B = P.B;
    const k = 0.001;                                       // mm → m
    const v3 = (x, y, z) => n(x * k, 5) + ', ' + n(y * k, 5) + ', ' + n(z * k, 5);
    const ml = massItems(G, opt);
    const sumG = grp => ml.filter(q => q.grp === grp).reduce((s, q) => s + q.g, 0) / 1000;
    const pts = ml.filter(q => q.grp === 'point');
    const ind = (d, s) => '    '.repeat(d) + s;
    const X = [];
    const x = (d, s) => X.push(ind(d, s));
    const section = (d, s) => {
      x(d, '<Section>');
      x(d + 1, '<y_position>' + n(s.y * k, 5) + '</y_position>');
      x(d + 1, '<Chord>' + n(s.c * k, 5) + '</Chord>');
      x(d + 1, '<xOffset>' + n(s.off * k, 5) + '</xOffset>');
      x(d + 1, '<Dihedral>' + n(s.dih, 3) + '</Dihedral>');
      x(d + 1, '<Twist>' + n(s.tw, 3) + '</Twist>');
      x(d + 1, '<x_number_of_panels>' + s.nx + '</x_number_of_panels>');
      x(d + 1, '<x_panel_distribution>COSINE</x_panel_distribution>');
      x(d + 1, '<y_number_of_panels>' + s.ny + '</y_number_of_panels>');
      x(d + 1, '<y_panel_distribution>' + (s.yd || 'UNIFORM') + '</y_panel_distribution>');
      x(d + 1, '<Left_Side_FoilName>' + xmlEsc(s.foil) + '</Left_Side_FoilName>');
      x(d + 1, '<Right_Side_FoilName>' + xmlEsc(s.foil) + '</Right_Side_FoilName>');
      x(d, '</Section>');
    };
    const wingXml = (d, w) => {
      x(d, '<wing>');
      x(d + 1, '<Name>' + xmlEsc(w.name) + '</Name>');
      x(d + 1, '<Type>' + w.type + '</Type>');
      x(d + 1, '<Color>'); x(d + 2, '<red>' + w.rgb[0] + '</red>'); x(d + 2, '<green>' + w.rgb[1] + '</green>'); x(d + 2, '<blue>' + w.rgb[2] + '</blue>'); x(d + 2, '<alpha>255</alpha>'); x(d + 1, '</Color>');
      x(d + 1, '<Description>' + xmlEsc(w.desc || '') + '</Description>');
      x(d + 1, '<Position>' + v3(w.pos[0], w.pos[1], w.pos[2]) + '</Position>');
      x(d + 1, '<Tilt_angle>' + n(w.tilt || 0, 3) + '</Tilt_angle>');
      x(d + 1, '<Symetric>true</Symetric>');
      x(d + 1, '<isFin>' + !!w.fin + '</isFin>');
      x(d + 1, '<isDoubleFin>' + !!w.dbl + '</isDoubleFin>');
      x(d + 1, '<isSymFin>false</isSymFin>');
      x(d + 1, '<Inertia>'); x(d + 2, '<Volume_Mass>' + n(w.mass, 4) + '</Volume_Mass>'); x(d + 1, '</Inertia>');
      x(d + 1, '<Sections>'); w.secs.forEach(s => section(d + 2, s)); x(d + 1, '</Sections>');
      x(d, '</wing>');
    };
    // 주익: 루트 LE 를 Position 으로, 각 단면 xOffset = 0 (LE 직선), 패널 상반각은 "그 단면 → 다음 단면" 값
    const half = W.b / 2, NY = 30;
    const wsecs = P.wing.map((s, i) => {
      const nx = P.wing[i + 1];
      return { y: s.y, c: s.c, off: s.x - W.xLE, dih: nx ? (nx.y > W.yb + 1e-6 ? W.dih : 0) : 0, tw: s.inc, nx: 13,
        ny: nx ? Math.max(2, Math.round(NY * (nx.y - s.y) / half)) : 1, yd: nx && nx.y >= half - 1e-6 ? 'INVERSE SINE' : 'UNIFORM', foil: 'SD7062' };
    });
    const st = P.stab, afS = 'NACA ' + nacaCode(st.tc), fn = P.fin, afF = 'NACA ' + nacaCode(fn.tc);
    const ssecs = [0, st.half].map((y, i) => ({ y, c: st.c, off: 0, dih: 0, tw: 0, nx: 9, ny: i ? 1 : 8, foil: afS }));
    const fb = fn.sec[1], ft = fn.sec[0];                  // 아래(뿌리), 위(끝)
    const fsecs = [{ y: 0, c: fb.c, off: 0, dih: 0, tw: 0, nx: 9, ny: 6, foil: afF },
                   { y: ft.z - fb.z, c: ft.c, off: ft.x - fb.x, dih: 0, tw: 0, nx: 9, ny: 1, foil: afF }];
    x(0, '<?xml version="1.0" encoding="UTF-8"?>');
    x(0, '<!DOCTYPE explane>');
    x(0, '<explane version="1.0">');
    x(1, '<Units>'); x(2, '<length_unit_to_meter>1</length_unit_to_meter>'); x(2, '<mass_unit_to_kg>1</mass_unit_to_kg>'); x(1, '</Units>');
    x(1, '<Plane>');
    x(2, '<Name>' + xmlEsc(opt.name) + '</Name>');
    x(2, '<Description>' + xmlEsc('airframe_design.html 자동 생성. b=' + W.b + ' mm, 원점=코 끝, x 뒤+, z 위+. 익형 SD7062 / ' + afS + ' 를 먼저 불러올 것.') + '</Description>');
    x(2, '<Inertia>');
    pts.forEach(q => { x(3, '<Point_Mass>'); x(4, '<Tag>' + xmlEsc(q.n) + '</Tag>'); x(4, '<Mass>' + n(q.g / 1000, 5) + '</Mass>'); x(4, '<coordinates>' + v3(q.x, q.y, q.z) + '</coordinates>'); x(3, '</Point_Mass>'); });
    x(2, '</Inertia>');
    x(2, '<has_body>false</has_body>');
    wingXml(2, { name: 'Main Wing', type: 'MAINWING', rgb: [186, 206, 250], pos: [W.xLE, 0, P.wing[0].z], secs: wsecs, mass: sumG('wing'),
      desc: '중앙 직사각형 + 외측 테이퍼, 상반각 외측만 ' + W.dih + '°, 설치각 ' + W.inc0 + '° → 끝 ' + W.incTip + '°' });
    wingXml(2, { name: 'Elevator', type: 'ELEVATOR', rgb: [228, 208, 160], pos: [st.x, 0, st.z], tilt: st.inc, secs: ssecs, mass: sumG('stab'),
      desc: (P.isPi ? '∩ 꼬리: 수직꼬리 위' : 'U 꼬리: 붐 높이') + ', 폭 = ' + (P.canted ? '기운 두 핀 위끝 사이 Bfc ' + n(2 * st.half, 1) : '붐 간격') });
    wingXml(2, { name: 'Fin', type: 'FIN', rgb: [200, 160, 160], pos: [fb.x, fb.y, fb.z], fin: true, dbl: true, secs: fsecs, mass: sumG('fin'),
      desc: '쌍수직꼬리 (뿌리 y=±' + n(fb.y, 0) + ' mm' + (P.canted ? ', 안쪽 ' + fn.cant + '° 기울기 — XFLR5 에서는 수직으로 들어감, 기울기는 손으로' : '') + ')' });
    x(1, '</Plane>');
    x(0, '</explane>');
    return { xml: X.join('\n') + '\n', foils: { 'sd7062.dat': sd7062Dat(), ['naca' + nacaCode(st.tc) + '.dat']: nacaDat(st.tc), ['naca' + nacaCode(fn.tc) + '.dat']: nacaDat(fn.tc) } };
  }

  /* =====================================================================
     3. OpenVSP (.vspscript — AngelScript, OpenVSP 3.3x 이상)
     ===================================================================== */
  function toOpenVSP(G, opt) {
    opt = Object.assign({ name: 'quadplane', props: true, out: '' }, opt || {});
    const P = planform(G), W = P.W, T = P.T, B = P.B, F = P.F, Lf = G.lift, Pu = G.push;
    const S = [];
    const s = t => S.push(t);
    const f = v => n(v, 4);
    s('// ' + opt.name + '  b=' + W.b + ' mm — airframe_design.html computeDesign() 자동 생성');
    s('// 실행: vspscript.exe -script ' + opt.name + '.vspscript   또는  vsp.exe 메뉴 File > Run Script...');
    s('// 단위 mm, 원점 = 동체 코 끝, x 뒤 +, y 오른쪽 +, z 위 +.  실행하면 같은 폴더에 ' + (opt.out || opt.name + '.vsp3') + ' 저장');
    s('');
    s('void SetP(string id, string parm, string grp, double v) { SetParmVal(id, parm, grp, v); }');
    s('void SetX(string xs, string parm, double v) { string p = GetXSecParm(xs, parm); if (p.length() > 0) SetParmVal(p, v); else Print("parm 없음: " + parm); }');
    s('void Place(string id, double x, double y, double z) { SetP(id,"X_Rel_Location","XForm",x); SetP(id,"Y_Rel_Location","XForm",y); SetP(id,"Z_Rel_Location","XForm",z); }');
    s('');
    s('void main()');
    s('{');
    s('    ClearVSPModel();');
    s('    SetVSP3FileName("' + (opt.out || opt.name + '.vsp3') + '");');
    // SD7062 좌표 배열
    const iLE = SD7062.reduce((bi, p, i, a) => p[0] < a[bi][0] ? i : bi, 0);
    const up = SD7062.slice(0, iLE + 1).reverse(), lo = SD7062.slice(iLE);
    s('    array<vec3d> sdUp, sdLo;');
    s('    ' + up.map(p => 'sdUp.push_back(vec3d(' + p[0] + ',' + p[1] + ',0));').join(' '));
    s('    ' + lo.map(p => 'sdLo.push_back(vec3d(' + p[0] + ',' + p[1] + ',0));').join(' '));
    s('');
    // ---- 주익: XSec_0(뿌리) + 패널1(중앙, span yb) + 패널2(외측, span so) ----
    s('    //==== 주익 (SD7062, 중앙 직사각형 + 외측 테이퍼, LE 직선) ====');
    s('    string wid = AddGeom("WING", "");');
    s('    SetGeomName(wid, "MainWing");');
    s('    InsertXSec(wid, 1, XS_FILE_AIRFOIL);');
    s('    Place(wid, ' + f(W.xLE) + ', 0, ' + f(P.wing[0].z) + ');');
    const panels = [{ span: W.yb, rc: W.cr, tc: W.cr, dih: 0, tw: W.inc0 }, { span: W.so, rc: W.cr, tc: W.ct, dih: W.dih, tw: W.incTip }];
    panels.forEach((p, i) => {
      const k = i + 1;
      s('    SetDriverGroup(wid, ' + k + ', SPAN_WSECT_DRIVER, ROOTC_WSECT_DRIVER, TIPC_WSECT_DRIVER);');
      s('    SetP(wid,"Span","XSec_' + k + '",' + f(p.span) + '); SetP(wid,"Root_Chord","XSec_' + k + '",' + f(p.rc) + '); SetP(wid,"Tip_Chord","XSec_' + k + '",' + f(p.tc) + ');');
      s('    SetP(wid,"Sweep","XSec_' + k + '",0); SetP(wid,"Sweep_Location","XSec_' + k + '",0); SetP(wid,"Dihedral","XSec_' + k + '",' + f(p.dih) + ');');
      s('    SetP(wid,"Twist","XSec_' + k + '",' + f(p.tw) + '); SetP(wid,"Twist_Location","XSec_' + k + '",0.25);');
      s('    Update();');
    });
    s('    SetP(wid,"Twist","XSec_0",' + f(W.inc0) + '); SetP(wid,"Twist_Location","XSec_0",0.25);');
    s('    string wsurf = GetXSecSurf(wid, 0);');
    s('    for (int i = 0; i < 3; i++) { ChangeXSecShape(wsurf, i, XS_FILE_AIRFOIL); SetAirfoilPnts(GetXSec(wsurf, i), sdUp, sdLo); }');
    s('    Update();');
    s('');
    // ---- 동체 ----
    const st = F.st;
    s('    //==== 동체 포드 (설계 단면표 S0~S11, 둥근 사각형) ====');
    s('    string fid = AddGeom("FUSELAGE", "");');
    s('    SetGeomName(fid, "Pod");');
    s('    SetP(fid,"Length","Design",' + f(F.L) + ');');
    s('    string fsurf = GetXSecSurf(fid, 0);');
    s('    while (GetNumXSec(fsurf) < ' + st.length + ') InsertXSec(fid, 1, XS_ROUNDED_RECTANGLE);');
    s('    array<double> fx = {' + st.map(q => f(q.x / F.L)).join(',') + '};');
    s('    array<double> fz = {' + st.map(q => f(q.zc / F.L)).join(',') + '};');
    s('    array<double> fw = {' + st.map(q => f(2 * q.w)).join(',') + '};');
    s('    array<double> fh = {' + st.map(q => f(2 * q.hh)).join(',') + '};');
    s('    array<double> fr = {' + st.map(q => f(Math.min(q.rc, q.w, q.hh))).join(',') + '};');
    s('    int nfs = ' + st.length + ';');
    s('    for (int pass = 0; pass < 3; pass++) {                // 이웃 단면 제한 때문에 앞→뒤, 뒤→앞으로 반복');
    s('        for (int i = 1; i < nfs - 1; i++) SetParmVal(GetXSecParm(GetXSec(fsurf, i), "XLocPercent"), fx[i]);');
    s('        for (int i = nfs - 2; i >= 1; i--) SetParmVal(GetXSecParm(GetXSec(fsurf, i), "XLocPercent"), fx[i]);');
    s('        Update(); }');
    s('    for (int i = 0; i < nfs; i++) {');
    s('        if (i == 0) { ChangeXSecShape(fsurf, 0, XS_POINT); }');
    s('        else { ChangeXSecShape(fsurf, i, XS_ROUNDED_RECTANGLE); string xs = GetXSec(fsurf, i);');
    s('            SetX(xs, "RoundedRect_Width", fw[i]); SetX(xs, "RoundedRect_Height", fh[i]); SetX(xs, "RoundRectXSec_Radius", fr[i]); }');
    s('        SetParmVal(GetXSecParm(GetXSec(fsurf, i), "ZLocPercent"), fz[i]);');
    s('        if (i > 0) { SetXSecContinuity(GetXSec(fsurf, i), 1); SetXSecTanAngles(GetXSec(fsurf, i), XSEC_BOTH_SIDES, 0); SetXSecTanStrengths(GetXSec(fsurf, i), XSEC_BOTH_SIDES, 0.25); }');
    s('    }');
    s('    SetXSecTanAngles(GetXSec(fsurf, 0), XSEC_BOTH_SIDES, 90);   // 둥근 코');
    s('    Update();');
    s('');
    // ---- 붐 ----
    s('    //==== 붐 2개 (카본 Ø' + B.OD + ', y=±' + n(B.y, 0) + ') ====');
    s('    string bid = AddGeom("FUSELAGE", "");');
    s('    SetGeomName(bid, "Boom");');
    s('    SetP(bid,"Length","Design",' + f(B.L) + ');');
    s('    string bsurf = GetXSecSurf(bid, 0);');
    s('    for (int i = 0; i < GetNumXSec(bsurf); i++) { ChangeXSecShape(bsurf, i, XS_CIRCLE); string xs = GetXSec(bsurf, i); SetX(xs, "Circle_Diameter", ' + f(B.OD) + '); SetXSecTanAngles(xs, XSEC_BOTH_SIDES, 0); SetXSecTanStrengths(xs, XSEC_BOTH_SIDES, 0); }');
    s('    Place(bid, ' + f(B.x0) + ', ' + f(B.y) + ', ' + f(B.z) + ');');
    s('    SetP(bid,"Sym_Planar_Flag","Sym",SYM_XZ);');
    s('    Update();');
    s('');
    // ---- 수평꼬리 ----
    const sb = P.stab;
    s('    //==== 수평꼬리 (' + T.afS + ', 폭 ' + n(2 * sb.half, 0) + ', 시위 ' + n(sb.c, 0) + ') ====');
    s('    string hid = AddGeom("WING", "");');
    s('    SetGeomName(hid, "HTail");');
    s('    SetDriverGroup(hid, 1, SPAN_WSECT_DRIVER, ROOTC_WSECT_DRIVER, TIPC_WSECT_DRIVER);');
    s('    SetP(hid,"Span","XSec_1",' + f(sb.half) + '); SetP(hid,"Root_Chord","XSec_1",' + f(sb.c) + '); SetP(hid,"Tip_Chord","XSec_1",' + f(sb.c) + ');');
    s('    SetP(hid,"Sweep","XSec_1",0); SetP(hid,"Sweep_Location","XSec_1",0);');
    s('    Place(hid, ' + f(sb.x) + ', 0, ' + f(sb.z) + '); SetP(hid,"Y_Rel_Rotation","XForm",' + f(-sb.inc) + ');');
    s('    Update();');
    s('    string hsurf = GetXSecSurf(hid, 0);');
    s('    for (int i = 0; i < 2; i++) { ChangeXSecShape(hsurf, i, XS_FOUR_SERIES); SetX(GetXSec(hsurf, i), "Camber", 0); SetX(GetXSec(hsurf, i), "ThickChord", ' + f(sb.tc) + '); }');
    s('    Update();');
    s('');
    // ---- 수직꼬리 ----
    const fb = P.fin.sec[1], ft = P.fin.sec[0], hF = ft.z - fb.z, swp = Math.atan2(ft.x - fb.x, hF) / DEG;
    s('    //==== 수직꼬리 2장 (' + T.afF + ', 붐 위, 높이 ' + n(hF, 0) + ') : 날개를 x축으로 90° 세움 + XZ 대칭 ====');
    s('    string vid = AddGeom("WING", "");');
    s('    SetGeomName(vid, "Fin");');
    s('    SetDriverGroup(vid, 1, SPAN_WSECT_DRIVER, ROOTC_WSECT_DRIVER, TIPC_WSECT_DRIVER);');
    s('    SetP(vid,"Span","XSec_1",' + f(hF) + '); SetP(vid,"Root_Chord","XSec_1",' + f(fb.c) + '); SetP(vid,"Tip_Chord","XSec_1",' + f(ft.c) + ');');
    s('    SetP(vid,"Sweep","XSec_1",' + f(swp) + '); SetP(vid,"Sweep_Location","XSec_1",0);');
    s('    SetP(vid,"Sym_Planar_Flag","Sym",0);');
    s('    Place(vid, ' + f(fb.x) + ', ' + f(fb.y) + ', ' + f(fb.z) + '); SetP(vid,"X_Rel_Rotation","XForm",' + f(90 + (P.fin.cant || 0)) + ');   // rev3.8: 90 + 안쪽 기울기');
    s('    SetP(vid,"Sym_Planar_Flag","Sym",SYM_XZ);');
    s('    Update();');
    s('    string vsurf = GetXSecSurf(vid, 0);');
    s('    for (int i = 0; i < 2; i++) { ChangeXSecShape(vsurf, i, XS_FOUR_SERIES); SetX(GetXSec(vsurf, i), "Camber", 0); SetX(GetXSec(vsurf, i), "ThickChord", ' + f(P.fin.tc) + '); }');
    s('    Update();');
    if (opt.props) {
      s('');
      s('    //==== 프롭 디스크 (리프트 ' + Lf.inch + '" ×4 위향, 푸셔 ' + Pu.inch + '") ====');
      [[Lf.xf, 'LiftFront'], [Lf.xr, 'LiftRear']].forEach(([xx, nm]) => {
        s('    { string pid = AddGeom("PROP", ""); SetGeomName(pid, "' + nm + '"); SetP(pid,"Diameter","Design",' + f(2 * Lf.R) + ');');
        s('      Place(pid, ' + f(xx) + ', ' + f(B.y) + ', ' + f(Lf.zProp) + '); SetP(pid,"Y_Rel_Rotation","XForm",-90); SetP(pid,"Sym_Planar_Flag","Sym",SYM_XZ); }');
      });
      s('    { string pid = AddGeom("PROP", ""); SetGeomName(pid, "Pusher"); SetP(pid,"Diameter","Design",' + f(2 * Pu.R) + ');');
      s('      Place(pid, ' + f(Pu.x) + ', 0, ' + f(Pu.z) + '); }');
    }
    s('    Update();');
    s('');
    s('    WriteVSPFile(GetVSPFileName(), SET_ALL);');
    s('    Print("저장: " + GetVSPFileName());');
    s('    while (GetNumTotalErrors() > 0) { ErrorObj err = PopLastError(); Print(err.GetErrorString()); }');
    s('}');
    return { script: S.join('\n') + '\n' };
  }

  /** 한 번에 모든 파일 {파일명: 내용} */
  function exportAll(G, opt) {
    opt = opt || {};
    const base = opt.name || ('quadplane_b' + G.wing.b);
    const a = toAVL(G, Object.assign({}, opt, { name: base }));
    const x = toXFLR5(G, Object.assign({}, opt, { name: 'Quadplane b' + G.wing.b }));
    const v = toOpenVSP(G, Object.assign({}, opt, { name: base }));
    const files = {};
    files[base + '.avl'] = a.avl; files[base + '.mass'] = a.mass; files[a.bodyFile] = a.bfile; files[base + '_avl_cmd.txt'] = a.run;
    files[base + '_xflr5.xml'] = x.xml; Object.assign(files, x.foils);
    files[base + '.vspscript'] = v.script;
    files['README_열기안내.txt'] = guideText(G, base, a.massSummary);
    return { files, mass: a.massSummary };
  }

  /** 각 파일 여는 방법 (한국어, 파일과 함께 저장) */
  function guideText(G, base, ms) {
    const W = G.wing, A = G.aero, T = G.tail;
    const afS = 'NACA ' + nacaCode(T.tcS), afF = 'NACA ' + nacaCode(T.tcF);
    return [
      '해석 파일 열기 안내 — ' + base + '  (날개폭 ' + W.b + ' mm, VTOL ' + G.I.mVtol + ' kg)',
      '좌표: 원점 = 동체 코 끝, x 뒤쪽 +, y 오른쪽 날개 +, z 위 +.  설계 CG x = ' + A.xCG + ' mm (30% MAC), 손계산 중립점 x = ' + n(A.xNP, 1) + ' mm',
      '질량 파일 합계 ' + n(ms.m, 0) + ' g, CG x = ' + n(ms.x, 1) + ' / z = ' + n(ms.z, 1) + ' mm (무게예산 추정값, ±20 %)',
      '',
      '■ 1. AVL (와류격자법, 안정성·트림)  — 필요한 파일: ' + base + '.avl, ' + base + '.mass  (+ 선택: ' + base + '_fus.dat)',
      '  ① avl.exe 와 위 파일들을 같은 폴더에 둔다. (analysis/tools/avl352.exe)',
      '  ② 명령창(cmd)에서 그 폴더로 이동 후:  avl352.exe < ' + base + '_avl_cmd.txt',
      '     → 순항속도 ' + n(A.Vcr, 1) + ' m/s 수평비행 트림(승강타로 Cm=0) 후 안정미계수(ST) 출력.',
      '  ③ 직접 칠 때:  LOAD ' + base + '.avl → MASS ' + base + '.mass → MSET 0 → OPER → C1 → V ' + n(A.Vcr, 1) + ' → (엔터) → D2 PM 0 → X → ST',
      '  ④ 볼 값: "Neutral point Xnp" (중립점 mm), Cma (음수면 세로 안정), Cnb (양수면 방향 안정), Clb (음수면 가로 안정),',
      '     트림 결과의 Alpha (동체 받음각), elevator (트림 승강타 각, +는 뒷전 아래).',
      '  ⑤ 정안정 여유 SM = (Xnp − CG x) / MAC(' + n(W.MAC, 1) + ' mm).  AVL 은 동체 효과를 빼고 계산하므로',
      '     손계산 동체 보정 ΔFus = ' + n(100 * A.dFus, 1) + ' % MAC 를 AVL 결과에서 빼서 비교할 것.',
      '  ⑥ 동체 모델(BODY)은 기본 꺼짐(주석). 켜려면 .avl 끝의 "#BODY" 블록 각 줄 앞 # 를 지운다 (작은 기체에서 발산할 수 있음).',
      '',
      '■ 2. XFLR5 (v6.4x 이상) — 필요한 파일: ' + base + '_xflr5.xml, sd7062.dat, naca' + nacaCode(T.tcS) + '.dat' + (T.tcF !== T.tcS ? ', naca' + nacaCode(T.tcF) + '.dat' : ''),
      '  ① File > Open 으로 sd7062.dat, naca' + nacaCode(T.tcS) + '.dat 를 연다. (익형 이름이 "SD7062", "' + afS + '"' + (afF !== afS ? ', "' + afF + '"' : '') + ' 이어야 연결됨)',
      '  ② Modules > XFoil Direct Analysis → Analysis > Batch analysis: Type 1, Re 40,000 ~ 400,000 (간격 20,000), α −6° ~ 14°.',
      '     두 익형 모두. (VLM 점성 항력은 이 폴라에서 보간 — 폴라가 없으면 해석이 멈춤)',
      '  ③ Modules > Wing and Plane Design → Plane > Import Plane from XML file → ' + base + '_xflr5.xml',
      '  ④ Analysis > Define an Analysis: Type 2 (고정 양력) 또는 Type 1, 방법 VLM2, "Use plane inertia" 체크, α −4° ~ 12°.',
      '     Cm–α 기울기가 음수, Cm=0 인 α 가 트림 자세. 안정성은 Type 7 (Stability) 로 고유모드 확인.',
      '  ⑤ 수직꼬리는 "Double fin" (붐 위 y=±' + n(G.boom.y, 0) + ' mm) 으로 들어감. 질량은 점질량 + 날개 Volume_Mass 로 들어있음.',
      '',
      '■ 3. OpenVSP (3.3x 이상, 검증 3.53.1) — 필요한 파일: ' + base + '.vspscript',
      '  ※ OpenVSP 는 한글이 들어간 경로(예: 바탕화면\\비행기)에 저장을 못 한다. 스크립트를 C:\\vsp 같은 영문 폴더로 복사해서 실행.',
      '  ① vsp.exe 실행 → File > Run Script... → ' + base + '.vspscript  (또는 명령창: vspscript.exe -script ' + base + '.vspscript)',
      '  ② 주익(SD7062, 중앙+외측), 동체 포드(단면 S0~S11), 붐 2, 수평꼬리, 수직꼬리 2, 프롭 디스크 5개가 만들어지고 ' + base + '.vsp3 로 저장.',
      '  ③ 공력 확인(CFD 대용): Analysis > VSPAERO → Geometry Set = All, Panel 또는 VLM, Sref ' + n(W.S, 0) + ' mm², cref ' + n(W.MAC, 1) + ' mm, bref ' + W.b + ' mm,',
      '     Xcg ' + A.xCG + ' mm, Vinf ' + n(A.Vcr, 1) + ', Re/cref 는 속도·시위로 계산 (순항 MAC 기준 약 ' + Math.round(A.re.macCr / 1000) + 'k). 프롭 디스크는 해석 전 Set 에서 빼는 것이 좋음.',
      '  ④ 단위는 mm. 정밀 CFD(OpenFOAM, SU2 등)로 갈 때는 File > Export > STL 로 표면을 내보낸다.',
      '',
      '■ 손계산과 다를 때',
      '  · 이 파일들은 설계도 계산(computeDesign)의 형상을 그대로 옮긴 것이고, 질량은 무게예산 추정값이다. 실기 무게·CG 를 재면 .mass 를 고쳐 다시 계산.',
      '  · 와류격자법(AVL/XFLR5 VLM)은 실속·박리를 못 본다. 실속속도·CLmax 는 XFLR5 폴라(XFOIL)나 비행시험으로 확인.',
      ''
    ].join('\r\n');
  }

  return { planform, massItems, massSummary, fusEquiv, sd7062Dat, nacaDat, toAVL, toXFLR5, toOpenVSP, exportAll, guideText, SD7062 };
});
