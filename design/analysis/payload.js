/* =====================================================================
   payload.js  —  정찰(RECON) 탑재물 파라메트릭 사양
   대상: 3D 프린트 트윈붐 쿼드플레인 VTOL (날개폭 1.2 ~ 2.5 m, 기준 1.8 m)
   좌표계: airframe_design.html 의 computeDesign() 과 같음
           x = 코 끝에서 뒤로 (+), y = 오른쪽 (+), z = 위 (+), 단위 mm / g / W
   사용:
     node   : const P=require('./payload.js'); P.payloadFor(G) ; P.noseEffect(computeDesign, inputs)
     browser: <script src="payload.js"></script> → window.Payload.payloadFor(G)
   G = computeDesign(inputs) 의 반환 객체 (fus.wAt/ztAt/zbAt, fus.st, fus.comp.gps, parts, aero, I 사용)
   가격·무게·전력: 2026-10 제조사/판매처 조사값 (변동 가능). 환율 1 USD = 1,400 KRW 가정.
   ===================================================================== */
(function (root) {
  'use strict';
  const USD_KRW = 1400;

  /* ---------- 부품 카탈로그 (조사값) ----------
     dims = [x(앞뒤), y(좌우), z(높이)] mm ,  W = [평균, 최대] W ,  V = [최소, 최대] V            */
  const CAT = {
    /* 짐벌 카메라 */
    A8MINI: { n: 'SIYI A8 mini (3축, 4K 8MP 1/1.7", 6× 디지털 줌)', g: 95, dims: [55, 55, 70], W: [5, 12], V: [11, 25.2], usd: 257,
      io: 'Ethernet(영상·제어) / UART(ArduPilot MNT1_TYPE=8) / S.Bus / HDMI·CVBS(옵션)', rec: '4K30 micro-SD 녹화', head: 40,
      src: 'https://shop.siyi.biz/products/siyi-a8-mini-gimbal-camera' },
    ZR10:   { n: 'SIYI ZR10 (3축, 2K 4MP, 10× 광학 / 30× 하이브리드 줌)', g: 381, dims: [101, 101, 121], W: [3, 9], V: [11, 25.2], usd: 530,
      io: 'Ethernet / UART / S.Bus', rec: '2K micro-SD 녹화', head: 78,
      src: 'https://www.arrishobby.com/products/siyi-zr10-2k-4mp-qhd-30x-hybrid-zoom-gimbal-camera-with-2560x1440-hdr-night-vision-3-axis-stabilizer' },
    GM3:    { n: 'CaddxFPV GM3 V2 3축 짐벌 + Walksnail Avatar 카메라', g: 48 + 9, dims: [61.5, 47, 46], W: [1.6 + 1, 8], V: [9, 25.2], usd: 131 + 45,
      io: 'UART(MAVLink/CRSF) / PWM / S.Bus — 영상은 Walksnail VTX 로 바로', rec: 'VTX 내부 1080p 녹화', head: 22,
      src: 'https://www.caddxfpv.com/products/caddxfpv-gm3' },
    /* 영상·데이터 링크 */
    HM30:   { n: 'SIYI HM30 에어 유닛 (2.4 GHz, 1080p 영상 + RC S.Bus + MAVLink 텔레메트리)', g: 74, dims: [70, 55, 16], W: [2.8, 12], V: [12.6, 25.2], usd: 369,
      note: '가격은 지상기(5.5" 화면 조종기) 포함 Fly More 콤보', src: 'https://siyi.biz/en/product/image-digital-link/hm30/spec/' },
    O4LITE: { n: 'DJI O4 Air Unit (Lite) — 고정 FPV 카메라 + 5.8 GHz 디지털 VTX', g: 9.3, dims: [11.5, 10.5, 16.5], vtx: [30.5, 30.5, 5], W: [4.5, 6], V: [3.7, 13.2], usd: 130,
      note: '고글(DJI Goggles 3 / N3) 별도. 입력 최대 13.2 V → FC 9 V 레일 사용', src: 'https://oscarliang.com/dji-o4-air-unit-lite/' },
    WSVTX:  { n: 'Walksnail Avatar HD VTX V2 (듀얼 안테나)', g: 17.6, dims: [33, 33, 10.5], W: [5, 7.5], V: [6, 25.2], usd: 129,
      note: '고글(Walksnail Goggles L/X) 별도', src: 'https://www.caddxfpv.com/products/walksnail-avatar-hd-vtx-v2-only-dual-antennas' },
    /* 보조 */
    PI02W:  { n: 'Raspberry Pi Zero 2 W (컴패니언 컴퓨터, MAVLink 라우터·로깅·영상 처리)', g: 10, dims: [65, 30, 5], W: [1.2, 3], V: [5, 5], usd: 15,
      src: 'https://www.cnx-software.com/2021/12/09/raspberry-pi-zero-2-w-power-consumption/' },
    BEC12:  { n: '탑재물 전용 12 V 4 A BEC (예: Matek UBEC DUO, 5~12 V 조절)', g: 10, dims: [40, 20, 8], W: [0, 0], V: [9, 36], usd: 12 },
    BEC5:   { n: '5 V 3 A BEC (컴패니언 전용)', g: 6, dims: [25, 15, 6], W: [0, 0], V: [7, 26], usd: 6 }
  };

  /* ---------- 등급 (날개폭·무게에 따라 자동 선택) ---------- */
  const TIERS = {
    L: { key: 'L', n: '대형 — 10× 광학 줌 (ZR10)', gimbal: 'ZR10', link: 'HM30', fpv: 'O4LITE' },
    M: { key: 'M', n: '표준 — 3축 4K 짐벌 (A8 mini)', gimbal: 'A8MINI', link: 'HM30', fpv: 'O4LITE' },
    S: { key: 'S', n: '경량 — FPV 겸용 3축 짐벌 (GM3 + Walksnail)', gimbal: 'GM3', link: 'WSVTX', fpv: null }
  };
  const ORDER = ['L', 'M', 'S'];

  const r1 = v => Math.round(v * 10) / 10, rnd = Math.round;

  /** 동체 코 안에 탑재물을 배치하고 질량·위치·전력·배선을 계산 */
  function payloadFor(G, opts) {
    const o = Object.assign({ tier: 'auto', companion: false, fracMax: 0.12, minAntGps: 250 }, opts || {});
    const F = G.fus, I = G.I, b = I.b, k = b / 1800, tW = (G.print && G.print.tF) || 1.2;
    const wAt = F.wAt, ztAt = F.ztAt, zbAt = F.zbAt;
    const mLim = o.fracMax * I.mVtol * 1000;
    const tries = o.tier === 'auto' ? ORDER : [o.tier];
    let best = null;
    for (const t of tries) {
      const P = layout(G, TIERS[t], o, tW);
      P.massLimit = rnd(mLim);
      if (o.tier !== 'auto') { best = P; break; }
      if (P.fit && P.mass <= mLim) { best = P; break; }
      best = P;           // 마지막(경량)이라도 반환
    }
    return best;
  }

  function layout(G, T, o, tW) {
    const F = G.fus, I = G.I, b = I.b, k = b / 1800;
    const wAt = F.wAt, ztAt = F.ztAt, zbAt = F.zbAt;
    const gm = CAT[T.gimbal];
    const [Lg, Wg, Hg] = gm.dims;
    const items = [], add = (id, n, g, x, y, z, extra) => items.push(Object.assign({ id, n, g: r1(g), x: rnd(x), y: rnd(y), z: rnd(z) }, extra || {}));
    const notes = [];

    /* 1) 짐벌 팬(요) 축 x_g : 앞쪽 끝이 들어갈 만큼 코가 넓어지는 첫 위치 */
    const halfNeed = Wg / 2 + tW + 3, rSweep = 0.55 * Math.hypot(Lg, Wg);   // 요 회전 시 몸체가 쓸고 지나가는 반경
    let xFpvRear = 0;                                                     // 코 끝 FPV 카메라 뒤끝 (짐벌은 그 뒤 6 mm 부터)
    if (T.fpv) { const c = CAT[T.fpv]; let xc = 2; while (xc < 60 && !(2 * wAt(xc) >= c.dims[1] + 2 * tW + 2 && ztAt(xc) - zbAt(xc) >= c.dims[2] + 2 * tW + 2)) xc += 1; xFpvRear = xc + c.dims[0] + 4; }
    let xg = Math.max(Lg / 2 + 10, xFpvRear + 6 + Lg / 2);
    while (xg < F.L * 0.4 && wAt(xg - Lg / 2) < halfNeed) xg += 1;
    xg = Math.ceil(xg);
    /* 2) 아래로 돌출량 p : 렌즈 중심 높이 z_l 에서 수평(0°) 전방 시야가 코 아랫면에 가리지 않게 */
    const rHead = gm.head / 2;
    let zFrontMin = Infinity;
    for (let x = 2; x <= xg - Lg / 2; x += 1) zFrontMin = Math.min(zFrontMin, zbAt(x));
    const zl = zFrontMin - 3;                                             // 렌즈 중심 z (머리 일부는 창 안쪽에 남음)
    const zBot = zl - rHead;                                              // 짐벌 최하단
    const p = Math.max(0.2 * Hg, zbAt(xg) - zBot);                        // 동체 아랫면 아래 돌출
    const zBot2 = zbAt(xg) - p, zTop = zBot2 + Hg;
    const hInside = ztAt(xg) - tW - 4;                                    // 윗면 안쪽 한계
    const fitV = zTop <= hInside, fitW = wAt(xg) >= Wg / 2 + tW + 2;
    const xBulk = rnd(xg + rSweep + 6);                                   // 짐벌 칸 뒤 격벽 (배터리 앞 한계)
    add('gimbal', gm.n, gm.g, xg, 0, zBot2 + 0.45 * Hg, { dims: gm.dims, W: gm.W, V: gm.V, usd: gm.usd, where: '코 아래 턱(chin) 창, 위에서 거꾸로 매달림', src: gm.src });
    add('gmount', '짐벌 방진 마운트판 + 댐퍼 볼 4개 (PETG 출력)', 14 * Math.pow(gm.g / 95, 0.5), xg, 0, zTop + 3, { where: '짐벌 위 선반 (코 내부 링 프레임 2장에 볼트)' });
    const win = { x1: rnd(xg - Lg / 2 - 6), x2: rnd(xg + rSweep + 2), w: rnd(Math.min(2 * wAt(xg) - 2 * tW - 4, Wg + 12)), p: r1(p), zl: r1(zl), zBot: r1(zBot2) };
    add('window', '턱 창 테두리 + 앞쪽 TPU 범퍼 립', 8 * Math.pow(gm.g / 95, 0.4), (win.x1 + win.x2) / 2, 0, zbAt(xg) - 2, { where: '창 둘레 보강 (외피가 끊긴 곳)' });

    /* 3) 링크 (HM30 은 짐벌 위 코 상부, Walksnail VTX 도 같은 자리) */
    const ln = CAT[T.link];
    const zShelf = zTop + 8;
    let xLink = xg, zLink = zShelf + ln.dims[2] / 2 + 2;
    const fitLink = () => wAt(xLink - ln.dims[0] / 2) >= ln.dims[1] / 2 + tW + 1 && [-0.5, 0, 0.5].every(f => zLink + ln.dims[2] / 2 <= ztAt(xLink + f * ln.dims[0]) - tW - 2);
    while (!fitLink() && xLink + 1 + ln.dims[0] / 2 <= xBulk) xLink += 1;  // 짐벌 칸 안에서 뒤로 밀어 봄
    if (!fitLink()) { xLink = xBulk + ln.dims[0] / 2 + 6; zLink = ztAt(xLink) - tW - 4 - ln.dims[2] / 2; notes.push('링크 모듈이 짐벌 위에 안 들어가 격벽 뒤 윗선반으로 이동'); }
    add('link', ln.n, ln.g, xLink, 0, zLink, { dims: ln.dims, W: ln.W, V: ln.V, usd: ln.usd, where: xLink + ln.dims[0] / 2 <= xBulk ? '짐벌 마운트판 위 (팬이 위를 향하게, 창으로 공기 유입)' : '격벽 뒤 윗선반', note: ln.note, src: ln.src });

    /* 4) 고정 FPV 카메라 (코 끝) */
    let fpv = null;
    if (T.fpv) {
      const c = CAT[T.fpv];
      let xc = 2; while (xc < 60 && !(2 * wAt(xc) >= c.dims[1] + 2 * tW + 2 && ztAt(xc) - zbAt(xc) >= c.dims[2] + 2 * tW + 2)) xc += 1;
      xc = xc + c.dims[0] / 2;
      const zc = (ztAt(xc) + zbAt(xc)) / 2 + 0.15 * (ztAt(xc) - zbAt(xc));
      add('fpvcam', c.n + ' — 카메라', 4.5, xc, 0, zc, { dims: c.dims, where: '코 끝, 앞으로 5° 아래 (렌즈 구멍 Ø14)' });
      add('fpvvtx', 'DJI O4 Lite VTX 보드', 4.8, xBulk + 22, 0, ztAt(xBulk + 22) - tW - 10, { dims: c.vtx, W: c.W, V: c.V, usd: c.usd, where: '격벽 뒤 윗선반 (카메라 케이블 50 mm → 연장 케이블 필요 시 DJI 정품 120 mm)', note: c.note, src: c.src });
      fpv = { x: rnd(xc), z: rnd(zc) };
    } else notes.push('경량 등급: 짐벌 카메라가 FPV 겸용 (앞 고정 모드 ↔ 아래 정찰 모드 스위치 전환)');

    /* 5) 안테나 — GPS 에서 멀리, 지면 닿지 않게 */
    const gps = { x: F.comp.gps.x, y: 0, z: ztAt(Math.min(F.comp.gps.x, F.L - 1)) + F.comp.gps.h };
    const zG = F.gear.zG, B = G.boom, Lf = G.lift;
    const ants = [];
    const dist = a => Math.hypot(a.x - gps.x, a.y - gps.y, a.z - gps.z);
    if (ln === CAT.HM30) {
      const len = rnd(Math.min(110, (B.z - B.r - zG) - 45));      // 2.4 GHz 소형 다이폴 (지면 여유 ≥ 40)
      const xa = rnd(Lf.xf + Lf.R + 30);                           // 앞 리프트 프롭 원판 뒤
      [-1, 1].forEach(s => ants.push({ n: 'HM30 2.4 GHz 다이폴 (' + (s < 0 ? '왼' : '오른') + ' 붐 아래, 수직 아래 방향)', x: xa, y: s * B.y, z: rnd(B.z - B.r - len / 2), len, band: '2.4 GHz', coax: rnd(Math.abs(xa - xLink) + B.y + 120) }));
      ants.forEach(a => add('ant_' + a.y, a.n + ' + RG316 동축 ' + a.coax + ' mm', 8 + 0.013 * a.coax, a.x, a.y, a.z, { where: '붐 아래 3D 출력 클립' }));
    }
    const xv = rnd(Math.max(xBulk + 30, 0.25 * F.L0));
    if (T.fpv === 'O4LITE') {
      const a = { n: 'O4 Lite 5.8 GHz 다이폴 80 mm (동체 윗면, 위로 수직)', x: xv, y: 0, z: rnd(ztAt(xv) + 40), len: 80, band: '5.8 GHz', coax: 0 };
      ants.push(a); add('ant_vtx', a.n, 2, a.x, a.y, a.z, { where: '해치 앞부분 관통 그로밋' });
    }
    if (ln === CAT.WSVTX) {
      [-1, 1].forEach(s => { const a = { n: 'Walksnail 5.8 GHz 다이폴 (윗면 ' + (s < 0 ? '왼' : '오른') + ', 45° 바깥)', x: xv, y: s * 25, z: rnd(ztAt(xv) + 30), len: 70, band: '5.8 GHz', coax: 0 }; ants.push(a); add('ant_ws' + s, a.n, 3, a.x, a.y, a.z, { where: '해치 앞부분' }); });
    }
    ants.forEach(a => { a.dGps = rnd(dist(a)); a.ok = a.dGps >= o.minAntGps; a.zFree = rnd(a.z - a.len / 2 - zG); });

    /* 6) 전원·배선·컴패니언 */
    const cells = G.parts.cells, vMax = cells * 4.2;
    const needBec = [gm, ln].some(c => c.V[1] < vMax + 0.01 || c.V[0] > cells * 3.5);
    add('bec', CAT.BEC12.n, CAT.BEC12.g, xBulk + 12, 0, 0, { usd: CAT.BEC12.usd, where: '격벽 뒤 옆벽' });
    if (o.companion) {
      add('cc', CAT.PI02W.n + ' + 방열판·케이스', CAT.PI02W.g + 8, xBulk + 60, 0, ztAt(xBulk + 60) - tW - 8, { dims: CAT.PI02W.dims, W: CAT.PI02W.W, V: CAT.PI02W.V, usd: CAT.PI02W.usd + 6, where: '해치 아래 윗선반', src: CAT.PI02W.src });
      add('bec5', CAT.BEC5.n, CAT.BEC5.g, xBulk + 60, 15, 0, { usd: CAT.BEC5.usd });
    }
    const harn = 12 * k + (T.link === 'HM30' ? 6 : 0);
    add('harness', '탑재물 배선 (이더넷·UART·전원 XT30, 실리콘선)', harn, (xg + xBulk) / 2 + 30, 0, 0);

    /* 7) 합계 */
    const mass = r1(items.reduce((s, q) => s + q.g, 0));
    const xCG = items.reduce((s, q) => s + q.g * q.x, 0) / mass, zCG = items.reduce((s, q) => s + q.g * q.z, 0) / mass;
    const pw = items.filter(q => q.W).map(q => ({ n: q.n, avg: q.W[0], pk: q.W[1], V: q.V }));
    const Wavg = r1(pw.reduce((s, q) => s + q.avg, 0)), Wpk = r1(pw.reduce((s, q) => s + q.pk, 0));
    const Pcr = G.parts.Pcr;
    const usd = items.reduce((s, q) => s + (q.usd || 0), 0);
    /* 돌출 항력 (순항 속도, CD 0.6) */
    const q = 0.5 * 1.225 * G.aero.Vcr ** 2, Ap = (Wg * Math.max(0, p)) / 1e6, dD = 0.6 * q * Ap, Dtot = I.mVtol * 9.81 / G.parts.o.LD;
    const fit = fitV && fitW;
    if (!fitV) notes.push('짐벌 높이가 코 안쪽 높이를 넘음 → 돌출량 증가 또는 상부 블리스터 필요');
    if (!fitW) notes.push('짐벌 폭이 코 폭을 넘음');
    if (needBec) notes.push(cells + 'S 만충 ' + vMax.toFixed(1) + ' V 가 짐벌·링크 입력 상한(25.2 V)과 같음 → 리프트 ESC 회생 스파이크로 순간 초과 가능: 짐벌은 12 V BEC, HM30 은 (최소 12.6 V 라 12 V BEC 불가) 배터리 직결 + 저 ESR 콘덴서·TVS 필터');
    if (cells <= 4 && ln === CAT.HM30) notes.push('4S 는 방전 끝(3.3 V/셀 = 13.2 V)에서 HM30 최소 12.6 V 에 가까움 → 저전압 경보를 3.4 V/셀 이상으로');
    const gearClr = rnd(zBot2 - F.gear.zG);
    return {
      tier: T.key, tierName: T.n, b, cells, fit, fitV, fitW,
      gimbal: { id: T.gimbal, x: xg, zTop: r1(zTop), zBot: r1(zBot2), zLens: r1(zl), protrude: r1(p), rSweep: r1(rSweep), dims: gm.dims, gearClr },
      window: win, bulkhead: xBulk, fpv, antennas: ants, gps,
      items, mass, xCG: r1(xCG), zCG: r1(zCG),
      power: { list: pw, Wavg, Wpk, Ipk12: r1(Wpk / 12), Pcr: r1(Pcr), frac: r1(100 * Wavg / Pcr) },
      drag: { dD: +dD.toFixed(3), frac: r1(100 * dD / Dtot), Ap_cm2: r1(Ap * 1e4) },
      cost: { usd: rnd(usd), krw: rnd(usd * USD_KRW / 1000) * 1000 },
      notes
    };
  }

  /* =====================================================================
     코 연장 효과: computeDesign 의 자동 코 연장 논리를 그대로 따라 하되,
     무게예산에 탑재물 항목을 더하고, 배터리 앞 한계를 짐벌 격벽 뒤로 옮김.
       need = xBatMin' − xBat'   ( > 3 mm 이면 코를 더 늘림 )
       xBat' = [x_CG·(m_비배터리 + m_탑재 + m_배터리) − M_비배터리 − M_탑재] / m_배터리
       xBatMin' = max(원래 xBatMin, 격벽 x + 5 + 배터리 길이/2)
     mode 'fixed' : 입력 VTOL 무게 그대로 (탑재물이 여유를 먹음)
     mode 'add'   : 입력 VTOL·비행기 무게 += 탑재물 (날개·배터리·모터가 같이 커짐)
     ===================================================================== */
  function evalAt(cd, I, e, opts, useVol) {
    const D = cd(Object.assign({}, I, { noseExt: e })), P = (opts && opts.none) ? { items: [], bulkhead: -1e9 } : payloadFor(D, opts), p = D.parts;
    const nb = p.items.filter(q => q.c !== 'B'), bat = p.items.find(q => q.c === 'B');
    const mNB = nb.reduce((s, q) => s + q.g, 0), Mx = nb.reduce((s, q) => s + q.g * q.x, 0);
    const mPay = P.items.reduce((s, q) => s + q.g, 0), MxP = P.items.reduce((s, q) => s + q.g * q.x, 0);
    const xCG = D.aero.xCG;
    const xBat = (xCG * (mNB + mPay + bat.g) - Mx - MxP) / bat.g;
    const xBatMin = useVol ? Math.max(p.xBatMin, P.bulkhead + 5 + p.batLen / 2) : p.xBatMin;
    const mTot = mNB + mPay + bat.g;
    const zAll = (p.items.reduce((s, q) => s + q.g * q.z, 0) + P.items.reduce((s, q) => s + q.g * q.z, 0)) / mTot;
    return { D, P, ext: e, xBat, xBatMin, xBatMax: p.xBatMax, need: xBatMin - xBat, mTot, zCG: zAll, mBat: bat.g, batLen: p.batLen };
  }
  /* 자동 코 연장: need ≤ 3 mm 가 되는 가장 짧은 연장 (5 mm 단위, 구간 이분법 — need 는 연장에 대해 단조 감소) */
  function autoExt(cd, I, opts, useVol) {
    const eMax = Math.round(0.30 * I.b / 5) * 5, f = e => evalAt(cd, I, e, opts, useVol);
    let R0 = f(0); if (R0.need <= 3) return R0;
    let lo = 0, hi = 40, Rh = f(hi);
    while (Rh.need > 3 && hi < eMax) { lo = hi; hi = Math.min(eMax, hi * 2); Rh = f(hi); }
    while (hi - lo > 5) { const m = Math.round((lo + hi) / 10) * 5; if (m === lo || m === hi) break; const Rm = f(m); if (Rm.need <= 3) { hi = m; Rh = Rm; } else lo = m; }
    return Rh;
  }
  function noseEffect(cd, inputs, opts) {
    const I0 = Object.assign({ b: 1800, mPlane: 2.3, mVtol: 3.3 }, inputs || {}, { noseExt: 'auto' });
    const base = cd(I0);
    const P0 = payloadFor(base, opts);
    const pick = Object.assign({}, opts || {}, { tier: P0.tier });          // 등급 고정 (무게 바뀌어도 같은 부품)
    const sum = R => ({ ext: R.ext, L: R.D.fus.L, xBat: rnd(R.xBat), xBatMin: rnd(R.xBatMin), xBatMax: rnd(R.xBatMax), mTot: rnd(R.mTot), zCG: r1(R.zCG), mBat: R.mBat, xCG: R.D.aero.xCG, cr: R.D.wing.cr, mVtol: R.D.I.mVtol });
    const none = autoExt(cd, I0, { none: true }, false);                   // 탑재물 없음 (같은 이분법으로 다시 계산한 기준값)
    const fixedVol = autoExt(cd, I0, pick, true), fixedMassOnly = autoExt(cd, I0, pick, false);
    const mp = P0.mass / 1000, I1 = Object.assign({}, I0, { mVtol: +(I0.mVtol + mp).toFixed(3), mPlane: +(I0.mPlane + mp).toFixed(3) });
    const none1 = autoExt(cd, I1, { none: true }, false), addVol = autoExt(cd, I1, pick, true);
    return {
      inputs: I0, tier: P0.tier, payload: P0, autoHtml: base.fus.ext,
      base: sum(none), fixed: sum(fixedVol), fixedMassOnly: sum(fixedMassOnly),
      addBase: sum(none1), add: sum(addVol),
      shrink: { fixed: none.ext - fixedVol.ext, fixedMassOnly: none.ext - fixedMassOnly.ext, add: none1.ext - addVol.ext }
    };
  }

  const API = { CAT, TIERS, USD_KRW, payloadFor, noseEffect, evalAt, autoExt };
  if (typeof module !== 'undefined' && module.exports) module.exports = API; else root.Payload = API;
})(typeof window !== 'undefined' ? window : this);
