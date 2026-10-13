/* =====================================================================
   parts.js — 2단계 "부품 상세 도면"
   render_parts(G, inputs) → HTML 문자열 (인라인 SVG)
   G = computeDesign(inputs) 의 반환 객체만 사용. 추가 수치는 partsDerive(G) 에서 계산.
   전역 이름 충돌을 피하려고 전부 IIFE 안에 두고 render_parts / partsDerive 만 내보냄.
   좌표: x = 코 끝 0, 뒤쪽 + · y = 오른쪽 + · z = 위 + (본문과 같음). 단위 mm.
   ===================================================================== */
(function (root) {
'use strict';
const D2R = Math.PI / 180;
/* ---------------- 작은 유틸 ---------------- */
const fm = (v, d) => { d = d || 0; if (v == null || !isFinite(v)) return '–'; const r = Number(v).toFixed(d); return (r === '-0' || /^-0\.0*$/.test(r)) ? r.replace('-', '') : r; };
const f1 = v => fm(v, 1), f0 = v => fm(v, 0);
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const STD = [4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 90, 100, 110, 120];
const bLen = need => STD.find(L => L >= need - 0.01) || Math.ceil(need / 10) * 10;          // 필요 길이 이상 가장 짧은 규격
const bFloor = need => STD.slice().reverse().find(L => L <= need + 0.01) || STD[0];        // 필요 길이 이하 가장 긴 규격
/* 고정 요구사항 (REQUIREMENTS.md rev 2026-10-04): M3 나사는 ×8 · ×12 · ×20 세 가지만, 전부 열압입 인서트에 겉면에서 일직선으로 */
const M3L = [8, 12, 20];
const m3Len = need => M3L.find(L => L >= need - 0.01) || 20;                                 // 필요 길이 이상 가장 짧은 허용 길이
const m3Floor = need => M3L.slice().reverse().find(L => L <= need + 0.01) || 8;
const INS = 'M3 열압입 인서트 (구멍 Ø4.2 + 입구 챔퍼 1, 막힌 깊이 6.7, 보스 Ø8 이상)';
const c = (v, d) => `<code>${typeof v === 'number' ? fm(v, d == null ? (Number.isInteger(v) ? 0 : 1) : d) : v}</code>`;
const tubeTxt = p => p.rod ? 'Ø' + p.D + ' 카본 솔리드봉' : 'Ø' + p.D + '×' + p.d + ' 카본튜브';
const ip = (a, x) => { if (x <= a[0][0]) return a[0][1]; for (let i = 1; i < a.length; i++) if (x <= a[i][0]) { const t = (x - a[i - 1][0]) / ((a[i][0] - a[i - 1][0]) || 1e-9); return a[i - 1][1] + t * (a[i][1] - a[i - 1][1]); } return a[a.length - 1][1]; };
function polyArea(p) { let a = 0; for (let i = 0; i < p.length; i++) { const q = p[(i + 1) % p.length]; a += p[i][0] * q[1] - q[0] * p[i][1]; } return Math.abs(a) / 2; }
function polyLen(p) { let s = 0; for (let i = 1; i < p.length; i++) s += Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]); return s; }
const arcPts = (cu, cv, r, a0, a1, n) => { n = n || 24; const o = []; for (let i = 0; i <= n; i++) { const a = (a0 + (a1 - a0) * i / n) * D2R; o.push([cu + r * Math.cos(a), cv + r * Math.sin(a)]); } return o; };
/** 축 (u0,v0)→(u1,v1) 을 따라 반폭 h 인 기울어진 사각형 */
const tiltRect = (u0, v0, u1, v1, h) => { const L = Math.hypot(u1 - u0, v1 - v0) || 1, nx = -(v1 - v0) / L * h, ny = (u1 - u0) / L * h; return [[u0 + nx, v0 + ny], [u1 + nx, v1 + ny], [u1 - nx, v1 - ny], [u0 - nx, v0 - ny]]; };
/* 날개 단면 (전역 x,z) → 윗면/아랫면 보간 */
function splitAf(pts) { let i0 = 0; pts.forEach((p, i) => { if (p[0] < pts[i0][0]) i0 = i; }); return { up: pts.slice(0, i0 + 1).reverse(), lo: pts.slice(i0) }; }
function wingSec(G, y) { const s = G.wing.sec(y), sp = splitAf(s.pts); const up = x => ip(sp.up, x), lo = x => ip(sp.lo, x); return { s, pts: s.pts, up, lo, mid: x => (up(x) + lo(x)) / 2, t: x => up(x) - lo(x), c: s.c }; }
const nacaY = (t, xc) => { xc = clamp(xc, 0, 1); return 5 * t * (0.2969 * Math.sqrt(xc) - 0.1260 * xc - 0.3516 * xc * xc + 0.2843 * xc ** 3 - 0.1036 * xc ** 4); };
function nacaPts(t, ch, xLE, v0, n) { n = n || 40; const up = [], lo = []; for (let i = 0; i <= n; i++) { const xc = (1 - Math.cos(Math.PI * i / n)) / 2, h = nacaY(t, xc) * ch; up.push([xLE + xc * ch, v0 + h]); lo.push([xLE + xc * ch, v0 - h]); } return up.concat(lo.reverse()); }
/* 동체 단면 (둥근 사각형) */
function fusAt(G, x) { const F = G.fus, st = F.st; let rc = st[st.length - 1].rc; for (let i = 1; i < st.length; i++) { if (x <= st[i].x) { const t = (x - st[i - 1].x) / ((st[i].x - st[i - 1].x) || 1); rc = st[i - 1].rc + t * (st[i].rc - st[i - 1].rc); break; } } return { w: F.wAt(x), zt: F.ztAt(x), zb: F.zbAt(x), rc }; }
function hwAt(sec, z, inset) { inset = inset || 0; const w = sec.w - inset, zt = sec.zt - inset, zb = sec.zb + inset, r = Math.max(0, Math.min(sec.rc - inset, w, (zt - zb) / 2)); if (z < zb || z > zt || w <= 0) return 0; let dz = 0; if (z < zb + r) dz = zb + r - z; else if (z > zt - r) dz = z - (zt - r); else return w; return w - r + Math.sqrt(Math.max(0, r * r - dz * dz)); }
function rrectPts(cu, w, zt, zb, r, n) { n = n || 8; const pts = [], hh = (zt - zb) / 2, zc = (zt + zb) / 2; r = Math.max(0, Math.min(r, w, hh)); const cs = [[cu + w - r, zc + hh - r, 0], [cu - w + r, zc + hh - r, 90], [cu - w + r, zc - hh + r, 180], [cu + w - r, zc - hh + r, 270]]; for (const [x, z, a0] of cs) for (let i = 0; i <= n; i++) { const a = (a0 + 90 * i / n) * D2R; pts.push([x + r * Math.cos(a), z + r * Math.sin(a)]); } return pts; }
/* 모터 볼트 패턴 (외경 기준 대표값 — 실물 확인) */
function motorPat(D) {
  if (D <= 30) return { t: '16 × 19 mm 십자 (M3) · 22xx급', pts: [[8, 0], [-8, 0], [0, 9.5], [0, -9.5]], m: 3, pr: 9.5 };
  if (D <= 38) return { t: '19 × 25 mm 십자 (M3) · 28xx급', pts: [[9.5, 0], [-9.5, 0], [0, 12.5], [0, -12.5]], m: 3, pr: 12.5 };
  if (D <= 48) return { t: 'Ø25 원 위 4개 십자 (M3) · 35xx급', pts: [[12.5, 0], [-12.5, 0], [0, 12.5], [0, -12.5]], m: 3, pr: 12.5 };
  if (D <= 56) return { t: 'Ø30 원 위 4개 십자 (M3) · 40xx급', pts: [[15, 0], [-15, 0], [0, 15], [0, -15]], m: 3, pr: 15 };
  return { t: 'Ø35 원 위 4개 십자 (M4) · 50xx급', pts: [[17.5, 0], [-17.5, 0], [0, 17.5], [0, -17.5]], m: 4, pr: 17.5 };
}
const awgOf = I => I <= 20 ? { g: 16, d: 2.6 } : I <= 30 ? { g: 14, d: 3.2 } : I <= 45 ? { g: 12, d: 4.0 } : { g: 10, d: 5.2 };
/* 서보 대표 치수: L 길이(시위방향), W 두께, H 축방향 높이, tab 탭 포함 길이, pitch 탭 구멍 간격, tq kg·cm */
const SERVO = {
  9: { n: '9 g급 메탈기어 (예: EMAX ES08MD II)', L: 23, W: 12, H: 24, tab: 32, pitch: 28, tq: 2.0 },
  13: { n: '13 g급 메탈기어 (예: Corona DS-939MG)', L: 23, W: 12.5, H: 29, tab: 32.5, pitch: 28, tq: 2.7 },
  22: { n: '22 g급 (예: Hitec HS-5085MG)', L: 29, W: 13, H: 30, tab: 39, pitch: 35, tq: 3.6 },
  40: { n: '40 g 표준 서보', L: 40, W: 20, H: 38, tab: 54, pitch: 48, tq: 8 },
  s10: { n: '슬림 윙서보 두께 10 mm (예: KST X10급)', L: 23.5, W: 10, H: 24.5, tab: 32, pitch: 28, tq: 4.0 },
  s8: { n: '슬림 윙서보 두께 8 mm (예: KST X08급)', L: 23.5, W: 8, H: 17, tab: 32, pitch: 28, tq: 2.5 }
};

/* ---------------- SVG 도면 도구 ---------------- */
let UID = 0;
const twd = s => [...String(s)].reduce((a, ch) => a + (/[ᄀ-￿]/.test(ch) ? 12.5 : 7.2), 0);
function mkView(spec, s, ox, oy, P, hp) {
  const e = [], n = v => Math.round(v * 10) / 10;
  const X = u => ox + P.l + (u - spec.u0) * s, Y = v => oy + P.t + (spec.v1 - v) * s;
  const V = {
    s, X, Y, u0: spec.u0, u1: spec.u1, v0: spec.v0, v1: spec.v1, pv: px => px / s,
    add(x) { e.push(x); return V; },
    line(u1, v1, u2, v2, cl) { return V.add(`<line class="${cl || 'pd-o'}" x1="${n(X(u1))}" y1="${n(Y(v1))}" x2="${n(X(u2))}" y2="${n(Y(v2))}"/>`); },
    poly(pts, cl, close, st) { if (!pts || pts.length < 2) return V; return V.add(`<path class="${cl || 'pd-o'}"${st ? ` style="${st}"` : ''} d="${pts.map((p, i) => (i ? 'L' : 'M') + n(X(p[0])) + ' ' + n(Y(p[1]))).join('')}${close ? 'Z' : ''}"/>`); },
    rect(u1, v1, u2, v2, cl, st) { return V.poly([[u1, v1], [u2, v1], [u2, v2], [u1, v2]], cl, true, st); },
    sec(pts) { return V.poly(pts, 'pd-sec', true, `fill:url(#${hp})`); },
    secR(u1, v1, u2, v2) { return V.sec([[u1, v1], [u2, v1], [u2, v2], [u1, v2]]); },
    circ(u, v, r, cl, st) { return V.add(`<circle class="${cl || 'pd-o'}"${st ? ` style="${st}"` : ''} cx="${n(X(u))}" cy="${n(Y(v))}" r="${n(Math.max(0.6, r * s))}"/>`); },
    secC(u, v, r) { return V.circ(u, v, r, 'pd-sec', `fill:url(#${hp})`); },
    cm(u, v, r) { const L = r * s + 5; return V.add(`<path class="pd-cl" d="M${n(X(u) - L)} ${n(Y(v))}H${n(X(u) + L)}M${n(X(u))} ${n(Y(v) - L)}V${n(Y(v) + L)}"/>`); },
    txt(u, v, str, o) { o = o || {}; const x = X(u) + (o.dx || 0), y = Y(v) + (o.dy || 0); const rot = o.rot ? ` transform="rotate(${o.rot} ${n(x)} ${n(y)})"` : ''; return V.add(`<text class="${o.c || 'pd-t'}" x="${n(x)}" y="${n(y)}" text-anchor="${o.a || 'middle'}" dominant-baseline="middle"${rot}>${esc(str)}</text>`); },
    /* 가로 치수: u1~u2, 기준 높이 vRef 에서 화면 off px (양수=아래) 만큼 떨어진 치수선 */
    dimH(u1, u2, vRef, off, label, vRef2) {
      const x1 = X(u1), x2 = X(u2), y1 = Y(vRef), y2 = Y(vRef2 == null ? vRef : vRef2), yl = Math.max(y1, y2) * (off > 0 ? 1 : 0) + Math.min(y1, y2) * (off > 0 ? 0 : 1) + off; const sg = off > 0 ? 1 : -1;
      e.push(`<line class="pd-de" x1="${n(x1)}" y1="${n(y1 + sg * 3)}" x2="${n(x1)}" y2="${n(yl + sg * 4)}"/><line class="pd-de" x1="${n(x2)}" y1="${n(y2 + sg * 3)}" x2="${n(x2)}" y2="${n(yl + sg * 4)}"/>`);
      const lab = label == null ? f1(Math.abs(u2 - u1)) : String(label), w = twd(lab), L = Math.abs(x2 - x1), xa = Math.min(x1, x2), xb = Math.max(x1, x2), shortD = L < w + 22;
      e.push(`<line class="pd-dl" x1="${n(xa - (shortD ? 14 : 0))}" y1="${n(yl)}" x2="${n(xb + (shortD ? 14 : 0))}" y2="${n(yl)}"/>`);
      const ar = (x, d) => e.push(`<path class="pd-da" d="M${n(x)} ${n(yl)}l${n(-d * 8)} -3v6z"/>`);
      if (shortD) { ar(xa, -1); ar(xb, 1); e.push(`<text class="pd-dt" x="${n(xb + 17)}" y="${n(yl)}" text-anchor="start" dominant-baseline="middle">${esc(lab)}</text>`); }
      else { ar(xa, 1); ar(xb, -1); e.push(`<text class="pd-dt" x="${n((xa + xb) / 2)}" y="${n(yl)}" text-anchor="middle" dominant-baseline="middle">${esc(lab)}</text>`); }
      return V;
    },
    /* 세로 치수: v1~v2, 기준 uRef 에서 화면 off px (양수=오른쪽) */
    dimV(v1, v2, uRef, off, label, uRef2) {
      const y1 = Y(v1), y2 = Y(v2), x1 = X(uRef), x2 = X(uRef2 == null ? uRef : uRef2), xl = (off > 0 ? Math.max(x1, x2) : Math.min(x1, x2)) + off; const sg = off > 0 ? 1 : -1;
      e.push(`<line class="pd-de" x1="${n(x1 + sg * 3)}" y1="${n(y1)}" x2="${n(xl + sg * 4)}" y2="${n(y1)}"/><line class="pd-de" x1="${n(x2 + sg * 3)}" y1="${n(y2)}" x2="${n(xl + sg * 4)}" y2="${n(y2)}"/>`);
      const lab = label == null ? f1(Math.abs(v2 - v1)) : String(label), w = twd(lab), L = Math.abs(y2 - y1), ya = Math.min(y1, y2), yb = Math.max(y1, y2), shortD = L < w + 22;
      e.push(`<line class="pd-dl" x1="${n(xl)}" y1="${n(ya - (shortD ? 14 : 0))}" x2="${n(xl)}" y2="${n(yb + (shortD ? 14 : 0))}"/>`);
      const ar = (y, d) => e.push(`<path class="pd-da" d="M${n(xl)} ${n(y)}l-3 ${n(-d * 8)}h6z"/>`);
      if (shortD) { ar(ya, -1); ar(yb, 1); e.push(`<text class="pd-dt" x="${n(xl + sg * 6)}" y="${n((ya + yb) / 2)}" text-anchor="${sg > 0 ? 'start' : 'end'}" dominant-baseline="middle">${esc(lab)}</text>`); }
      else { ar(ya, 1); ar(yb, -1); e.push(`<text class="pd-dt" x="${n(xl)}" y="${n((ya + yb) / 2)}" text-anchor="middle" dominant-baseline="middle" transform="rotate(-90 ${n(xl)} ${n((ya + yb) / 2)})">${esc(lab)}</text>`); }
      return V;
    },
    /* 지시선 */
    note(u, v, dx, dy, text, cl) { const x = X(u), y = Y(v), ex = x + dx + (dx >= 0 ? 8 : -8); e.push(`<circle cx="${n(x)}" cy="${n(y)}" r="2.3" fill="#334155"/><polyline class="pd-ld" points="${n(x)},${n(y)} ${n(x + dx)},${n(y + dy)} ${n(ex)},${n(y + dy)}"/>`); return V.add(`<text class="${cl || 'pd-t'}" x="${n(ex + (dx >= 0 ? 3 : -3))}" y="${n(y + dy)}" text-anchor="${dx >= 0 ? 'start' : 'end'}" dominant-baseline="middle">${esc(text)}</text>`); },
    /* 각도 표시 (세계 각도, 반시계 +) */
    ang(u, v, rpx, a0, a1, label) { const x = X(u), y = Y(v), p = a => [x + rpx * Math.cos(a * D2R), y - rpx * Math.sin(a * D2R)]; const A = p(a0), B = p(a1), m = p((a0 + a1) / 2); e.push(`<path class="pd-dl" d="M${n(A[0])} ${n(A[1])}A${rpx} ${rpx} 0 0 ${a1 > a0 ? 0 : 1} ${n(B[0])} ${n(B[1])}"/>`); return V.add(`<text class="pd-dt" x="${n(m[0] + 8)}" y="${n(m[1])}" text-anchor="start" dominant-baseline="middle">${esc(label)}</text>`); },
    arrow(u, v, du, dv, label) { const x = X(u), y = Y(v), x2 = x + du, y2 = y + dv, L = Math.hypot(du, dv) || 1, ux = du / L, uy = dv / L; e.push(`<line class="pd-arw" x1="${n(x)}" y1="${n(y)}" x2="${n(x2)}" y2="${n(y2)}"/><path fill="#0f766e" d="M${n(x2)} ${n(y2)}L${n(x2 - ux * 9 - uy * 4)} ${n(y2 - uy * 9 + ux * 4)}L${n(x2 - ux * 9 + uy * 4)} ${n(y2 - uy * 9 - ux * 4)}Z"/>`); return label ? V.add(`<text class="pd-ax" x="${n(x2 + ux * 6)}" y="${n(y2 + uy * 6 + (Math.abs(uy) > 0.5 ? uy * 6 : 0))}" text-anchor="${ux > 0.5 ? 'start' : ux < -0.5 ? 'end' : 'middle'}" dominant-baseline="middle">${esc(label)}</text>`) : V; },
    vt(t) { const bar = [5, 10, 20, 50, 100, 200].find(m => m * s >= 40) || 200, bx = ox + 6, by = oy + 32; return V.add(`<text class="pd-vt" x="${n(ox + 6)}" y="${n(oy + 16)}">${esc(t)}</text><rect x="${n(bx)}" y="${by - 3}" width="${n(bar * s / 2)}" height="4" fill="#111827"/><rect x="${n(bx + bar * s / 2)}" y="${by - 3}" width="${n(bar * s / 2)}" height="4" fill="#fff" stroke="#111827" stroke-width=".8"/><text class="pd-ts" x="${n(bx + bar * s + 5)}" y="${by}" dominant-baseline="middle">${bar} mm</text>`); },
    out() { return e.join(''); }
  };
  return V;
}
/** rows: [[view,...],...]  view = {title,u0,u1,v0,v1,draw(V),pad?} — 한 장 안의 모든 뷰는 같은 축척 */
function sheet(title, rows, opt) {
  opt = opt || {}; const Wmax = opt.W || 1080, gap = 22, P0 = { l: 64, r: 64, t: 50, b: 60 }, hp = 'pdh' + (++UID);
  const pads = rows.map(row => row.map(v => Object.assign({}, P0, v.pad || {})));
  const sRow = rows.map((row, ri) => { const sumDu = row.reduce((a, v) => a + (v.u1 - v.u0), 0), fixed = pads[ri].reduce((a, p) => a + p.l + p.r, 0) + (row.length - 1) * gap; let s = (Wmax - fixed) / sumDu; row.forEach(v => { s = Math.min(s, (v.hMax || opt.hMax || 430) / (v.v1 - v.v0)); }); return Math.min(s, opt.sMax || 7); });
  let y = 30, Wt = 0; const L = [];
  rows.forEach((row, ri) => { const s = sRow[ri]; const ws = row.map((v, i) => (v.u1 - v.u0) * s + pads[ri][i].l + pads[ri][i].r), hs = row.map((v, i) => (v.v1 - v.v0) * s + pads[ri][i].t + pads[ri][i].b); const rw = ws.reduce((a, b) => a + b, 0) + (row.length - 1) * gap; L.push({ row, ws, rw, y, P: pads[ri], s }); y += Math.max(...hs) + gap; Wt = Math.max(Wt, rw); });
  Wt = Math.max(Wt, 520); const H = y - gap + 34; const parts = [];
  L.forEach(R => { let x = (Wt - R.rw) / 2; R.row.forEach((v, i) => { const V = mkView(v, R.s, x, R.y, R.P[i], hp); try { v.draw(V); } catch (err) { V.txt(v.u0, v.v1, '그림 오류: ' + err.message, { a: 'start' }); } if (v.title) V.vt(v.title); parts.push(V.out()); x += R.ws[i] + gap; }); });
  return `<svg class="pd-dwg" viewBox="0 0 ${fm(Wt, 0)} ${fm(H, 0)}" style="max-width:${Math.ceil(Wt)}px" xmlns="http://www.w3.org/2000/svg"><defs><pattern id="${hp}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="#fde68a"/><line x1="0" y1="0" x2="0" y2="6" stroke="#b45309" stroke-width="1.1"/></pattern></defs><text class="pd-st" x="12" y="20">${esc(title)}</text>${parts.join('')}</svg>`;
}

/* =====================================================================
   partsDerive(G) : 부품 도면에 필요한 추가 수치 (모두 G 에서 계산)
   ===================================================================== */
function partsDerive(G) {
  const W = G.wing, F = G.fus, T = G.tail, B = G.boom, L = G.lift, P = G.push, S = G.spar, X = G.struct, A = G.aero, R = G.print, Q = G.parts, PR = G.PR || {};
  const K = { hw: [] };
  const hw = (n, q, where) => K.hw.push({ n, q, where });
  /* 요구사항: 출력물은 전부 일반 PLA (LW-PLA·PETG·ASA·PA-CF·TPU 없음) */
  K.mat = { hi: 'PLA', cf: 'PLA', gen: 'PLA', tpu: 'PLA' };
  K.rho = { 'PLA': 1.24 };
  void PR;
  const g = (vol, m) => Math.round(vol / 1000 * K.rho[m]);
  const tF = R.tF, tW = R.tW, ring = (Do, Di, len) => Math.PI / 4 * (Do * Do - Di * Di) * len;
  K.tF = tF; K.tW = tW;

  /* ---------- P1 붐 리브 (노드블록) ---------- */
  const ws = wingSec(G, W.yb), nd = {}; K.node = nd;
  Object.assign(nd, { yIn: W.yb - S.wBlk / 2, yOut: W.yb + S.wBlk / 2, xB0: S.xBlk0, xB1: S.xBlk1, xT: W.xTube, xR: W.xRear, zT: W.zTube0, zR: ws.mid(W.xRear), dC: S.centre.D, dO: S.outer.D, dR: S.rearRod });
  nd.bC = nd.dC + 0.2; nd.bO = nd.dO + 0.3; nd.bR = nd.dR + 0.2; nd.bRo = nd.dR + 0.3;
  nd.insC = S.insC; nd.insO = S.insO; nd.insR = Math.min(40, Math.floor((S.wBlk - 6) / 2));
  nd.web0 = nd.yIn + S.insC; nd.web1 = nd.yOut - S.insO;
  nd.tSk = 1.2; nd.tPl = 3; nd.tube = 3;
  nd.tanD = Math.tan(W.dih * D2R); nd.zOut = nd.zT + (S.wBlk / 2) * nd.tanD;
  const pu = [], pl = []; for (let i = 0; i <= 24; i++) { const x = nd.xB0 + (nd.xB1 - nd.xB0) * i / 24; pu.push([x, ws.up(x)]); pl.push([x, ws.lo(x)]); }
  nd.prof = pu.concat(pl.reverse()); nd.up = ws.up; nd.lo = ws.lo; nd.ws = ws;
  nd.zTopMax = Math.max(...pu.map(p => p[1])); nd.zBotMin = Math.min(...nd.prof.map(p => p[1]));
  nd.zTop = ws.up(nd.xT); nd.zBot = ws.lo(nd.xT); nd.hT = nd.zTop - nd.zBot;
  nd.nb2 = Math.ceil(X.nBoltClamp / 2); nd.cL = Math.max(25, nd.nb2 * 12 + 4); nd.cw = 4; nd.rb = B.OD / 2 + 0.1; nd.Ro = nd.rb + nd.cw; nd.eOff = nd.rb + 3.6; nd.eW = 4.5; nd.eT = 6;
  nd.clampX = [nd.xT, nd.xR];
  nd.boltX = xc => { const a = []; for (let i = 0; i < nd.nb2; i++) a.push(nd.nb2 === 1 ? xc : xc - (nd.cL / 2 - 6) + i * (nd.cL - 12) / (nd.nb2 - 1)); return a; };
  nd.Lclamp = m3Len(nd.eT + 5.5);
  nd.awg = awgOf(2 * Q.Ilift);
  const Atot = 2 * Math.PI / 4 * nd.awg.d ** 2 + 3 * Math.PI / 4 * 2.6 * 2.6; nd.dPass = Math.max(8, Math.ceil(Math.sqrt(Atot / 0.45 * 4 / Math.PI)));
  nd.xW = (nd.xT + nd.xR) / 2; nd.zW = ws.mid(nd.xW);
  nd.passRoom = (nd.xR - nd.dR / 2 - 3) - (nd.xT + nd.dC / 2 + 3); nd.passOK = nd.passRoom >= nd.dPass + 2;
  nd.yWv = W.yb - B.r - 2; nd.dWv = 8;
  nd.bh = { w: Math.min(Math.round(0.45 * B.OD), 10), l: 0 }; nd.bh.l = Math.min(2 * nd.bh.w + 4, Math.max(nd.bh.w, (nd.xR - nd.xT - nd.cL) - 8));
  nd.yRet = nd.yOut - 0.875 * S.insO; nd.zOutRet = nd.zT + (nd.yRet - W.yb) * nd.tanD;
  nd.engAvail = (nd.zOutRet - nd.bO / 2) - (nd.zBot + nd.tSk); nd.eng = clamp(nd.engAvail - 1, 4, 8);
  nd.Lret = m3Floor((nd.zTop - 3.2) - (nd.zOutRet - nd.bO / 2 - nd.eng));
  const Ap = polyArea(nd.prof), per = polyLen(pu) + polyLen(pl);
  nd.vol = 2 * Ap * nd.tPl + 0.6 * Ap * 6 + per * (S.wBlk - 2 * nd.tPl) * nd.tSk + ring(nd.dC + 6, nd.bC, nd.insC) + ring(nd.dO + 6, nd.bO, nd.insO) + 2 * ring(nd.dR + 6, nd.bR, nd.insR)
    + 2 * (ring(2 * nd.Ro, 2 * nd.rb, nd.cL) * 0.55 + 2 * (2 * nd.eW) * (2 * nd.eT) * nd.cL + (2 * (nd.eOff + nd.eW)) * Math.max(0, nd.zBot - B.z) * nd.cL * 0.6) + 100 * nd.hT;
  nd.mat = K.mat.cf; nd.g = g(nd.vol, nd.mat);
  hw('M3×' + nd.Lclamp + ' 소켓헤드', 2 * 2 * X.nBoltClamp, '붐 리브 클램프');
  hw(INS, 2 * 2 * X.nBoltClamp, '붐 리브 클램프');
  hw('M3×' + nd.Lret + ' 소켓헤드', 2, '외측 날개 고정');
  hw(INS, 2, '외측 날개 고정');

  /* ---------- P2 날개 접합 · 스파 ---------- */
  const jn = {}; K.join = jn;
  jn.LenC = S.LenC; jn.LenO = S.LenO; jn.LrC = Math.round(2 * (nd.yIn + nd.insR));
  const kk = (W.cr - W.ct) / W.so, cNeed = (W.xRear + nd.dR / 2 + 4 - W.xLE) / 0.75;
  jn.yHalf = Math.round(0.45 * W.b);
  let yC = cNeed <= W.chord(W.ail.y2) ? Infinity : W.yb + (W.cr - cNeed) / kk; yC = Math.max(yC, W.ail.y1);
  jn.rodClash = yC < jn.yHalf; jn.yRodEnd = jn.rodClash ? Math.floor((yC - 5) / 5) * 5 : jn.yHalf;
  jn.yRodEnd = Math.max(jn.yRodEnd, nd.yOut + 30);
  jn.LrO = Math.round(jn.yRodEnd - (nd.yOut - nd.insR));
  jn.gap = 0.5; jn.rise = (S.yEnd - W.yb) * nd.tanD;

  /* ---------- P3 새들 · 날개 볼트 ---------- */
  const sd = {}; K.sad = sd; const w0 = wingSec(G, 0);
  sd.bolts = F.bolts.map(b => { const tw = w0.up(b[0]) - F.zSad; return { x: b[0], y: b[1], tw }; });
  sd.hBoss = 6; sd.tPlate = 2; sd.blk = { a: 16, h: 12 };
  sd.L = bLen(sd.hBoss + tF + sd.tPlate + 8.5);
  sd.bolts.forEach(b => { b.cb = b.tw - sd.hBoss; });
  sd.x0 = sd.bolts[0].x - 14; sd.x1 = sd.bolts[sd.bolts.length - 1].x + 14;
  sd.zPl = F.zSad - tF;                              // 보강판 윗면
  sd.outline = []; for (let i = 0; i <= 20; i++) { const x = sd.x0 + (sd.x1 - sd.x0) * i / 20; sd.outline.push([x, Math.max(5, hwAt(fusAt(G, x), sd.zPl - sd.tPlate, tF) - 0.5)]); }
  sd.slot = { x0: Math.round(W.xTube + S.centre.D / 2 + 6), x1: Math.round(W.xRear - S.rearRod / 2 - 6), w: 16 };
  sd.slotOK = sd.bolts.every(b => b.x + 9 < sd.slot.x0 || b.x - 9 > sd.slot.x1) && sd.slot.x1 - sd.slot.x0 >= 20;
  /* 요구사항 F: 날개 뿌리 + 동체 중앙부 = 한 출력물(중앙 몸체) → 새들 볼트·M4 너트블록 없음 */

  /* ---------- P4 해치 ---------- */
  const ht = {}; K.hatch = ht; ht.x1 = F.hatch.x1; ht.x2 = F.hatch.x2; ht.len = ht.x2 - ht.x1;
  ht.hw = x => Math.max(4, F.wAt(x) - 6);
  ht.xm = Math.round(ht.x1 + 0.55 * ht.len); ht.xr = ht.x2 - 25;
  ht.mag = [[ht.xm, 1], [ht.xm, -1], [ht.xr, 1], [ht.xr, -1]].map(([x, sg]) => [x, sg * (ht.hw(x) * 0.62)]);
  ht.tongW = 15; ht.tongL = 10; ht.tongY = 0.45 * ht.hw(ht.x1 + 10);
  ht.lipW = 8; ht.lipT = 1.6; ht.nLip = Math.ceil((ht.len + 10) / G.segMax);
  ht.notch = 18;
  /* rev3.8 넓은 해치 (CR-H1·H2): computeDesign fus.hatch 의 panels·cut·latch 가 있으면 새 해치 (A·B + 걸쇠 2), 없으면 옛 해치 (자석) */
  ht.wide = !!(F.hatch.latch && F.hatch.cut);
  if (ht.wide) {
    const Lh = F.hatch.latch;
    Object.assign(ht, { cut: F.hatch.cut, seamZ: F.hatch.seamZ, open: [F.hatch.open.x1, F.hatch.open.x2], lx: Lh.x, zBody: Lh.zBody, zKeeper: Lh.zKeeper, prot: Lh.protrude || 6.5,
      product: (Lh.product || 'Savigny 40018 IB').split(' — ')[0], abL: 12, nose: [7, 24], noseY: 8, ledgeW: (F.hatch.ledge || {}).w || 3.5, ledgeT: (F.hatch.ledge || {}).t || 1.6 });   // abL·nose = fus_common HATCH_AB_TONGUE · HATCH_NOSE_TONGUE (CAD 값이 기준)
    hw('토글 걸쇠 Savigny 40018 IB (걸이판 포함)', 2, '해치 B 앞 좌우 (CR-H2)');
  } else hw('네오디뮴 자석 Ø6×3 (N52)', 8, '해치 4쌍');

  /* ---------- P5 리프트 모터 마운트 ---------- */
  const mm = {}; K.mot = mm;
  Object.assign(mm, { cL: Math.max(28, Math.round(1.4 * B.OD)), cw: 3.5, rb: B.OD / 2 + 0.1, eW: 4.5, eT: 6, mpl: L.motorD + 12, tP: 4, tilt: 3, pat: motorPat(L.motorD) });
  mm.Ro = mm.rb + mm.cw; mm.eOff = mm.rb + 3.6; mm.zTop = B.z + B.r + 5; mm.dCtr = Math.max(8, Math.round(0.32 * L.motorD));
  mm.Lear = bLen(mm.eT + 5.5); mm.Lx = bLen(2 * (mm.eOff + mm.eW) + 3); mm.Lmot = bLen(mm.tP + 3.5);
  mm.escL = Math.round(30 + 0.7 * Q.escLift); mm.escW = Math.round(22 + 0.12 * Q.escLift);
  mm.dz = (mm.mpl / 2) * Math.tan(mm.tilt * D2R);
  mm.legs = F.gear.type === 'legs'; mm.legD = F.gear.legs.tube.D;
  mm.pos = [{ n: 'M1', s: '오른쪽 앞', x: L.xf, y: W.yb, r: 'CCW (반시계)' }, { n: 'M2', s: '왼쪽 뒤', x: L.xr, y: -W.yb, r: 'CCW (반시계)' }, { n: 'M3', s: '왼쪽 앞', x: L.xf, y: -W.yb, r: 'CW (시계)' }, { n: 'M4', s: '오른쪽 뒤', x: L.xr, y: W.yb, r: 'CW (시계)' }];
  mm.vol = ring(2 * mm.Ro, 2 * mm.rb, mm.cL) + 2 * (2 * mm.eW) * (2 * mm.eT) * mm.cL * 0.8 + mm.mpl * mm.mpl * mm.tP * 0.75 + 4 * 3 * 8 * (mm.mpl - mm.cL) / 2;
  mm.mat = K.mat.hi; mm.g = g(mm.vol, mm.mat);
  /* 요구사항: 리프트 모터 마운트는 구매품 (출력하지 않음). 모터는 사용자 보유 T-MOTOR MN501-S KV360 ×4 (바닥 M3 ×4, PCD [확인 필요]) */
  hw('리프트 모터 마운트 (구매품, Ø' + B.OD + ' 붐 클램프형)', 4, 'T-MOTOR MN501-S ×4');
  hw('모터 고정 나사 (모터·마운트 동봉품)', 16, '리프트 모터');

  /* ---------- P6 푸셔 방화벽 ---------- */
  const fw = {}; K.fw = fw; const s11 = F.st[F.st.length - 1];
  const off = tF + 0.2; Object.assign(fw, { t: X.tFw, w: s11.w - off, zt: s11.zt - off, zb: s11.zb + off, rc: Math.max(1, s11.rc - off), zc: s11.zc, x1: F.L, x0: F.L - X.tFw, lip: 6, lipT: 2, pat: motorPat(P.motorD) });
  fw.dCtr = Math.max(8, Math.round(0.32 * P.motorD));
  fw.hh = (fw.zt - fw.zb) / 2;
  fw.scr = [[1, 0.4], [1, -0.4], [-1, 0.4], [-1, -0.4]].map(([sy, k]) => [sy * fw.w, fw.zc + k * fw.hh]);
  { const dy = fw.w - 6 - fw.pat.pr, need = fw.pat.m / 2 + 0.2 + 2.1 + 1.2; const hz = dy >= need ? 0 : Math.sqrt(Math.max(0, need * need - dy * dy)) + 0.5; fw.rodDz = hz; fw.rods = [[fw.w - 6, fw.zc + hz], [-(fw.w - 6), fw.zc + hz]]; fw.rodClear = Math.hypot(dy, hz) - (fw.pat.m / 2 + 0.2 + 2.1); fw.rodFit = fw.zc + hz + 2.1 + 1.5 <= fw.zt - 3; }
  fw.wireZ = fw.zc - (fw.pat.pr + 8); fw.wireOK = fw.wireZ - 4 >= fw.zb + 2;
  fw.standoff = F.mount.standoff; fw.lMotEst = P.motorL ? Math.round(P.motorL) : Math.round(0.62 * P.motorD);   // 모터 길이: 설계 본문 공식값(AT3520 65) 우선, 없으면 0.62·외경 추정
  fw.spacer = Math.max(0, Math.round(fw.standoff - fw.lMotEst - 8));
  fw.Lmot = bLen(fw.t + 4); fw.Lrad = m3Len(tF + 5);
  fw.mat = K.mat.cf; fw.g = g(polyArea(rrectPts(0, fw.w, fw.zt, fw.zb, fw.rc)) * fw.t * 0.9 + polyLen(rrectPts(0, fw.w, fw.zt, fw.zb, fw.rc)) * fw.lip * fw.lipT, fw.mat);
  hw('M3×' + fw.Lrad + ' 소켓헤드', 4, '방화벽 고정 (겉면에서 일직선)');
  hw(INS, 4, '방화벽 턱');
  hw('푸셔 알루미늄 모터 마운트 (구매품) + 동봉 나사', 1, '푸셔 모터 → PLA 방화벽');

  /* ---------- P7 서보 베이 ---------- */
  const sv = {}; K.servo = sv; const sG = Q.servoG;
  const base = SERVO[sG] || SERVO[9];
  const choose = (tAvail, room, tqNeed) => {
    const fitT = sp => sp.W + 2 * tW + 1.7 <= tAvail, fitL = sp => sp.tab <= room;
    if (fitT(base) && fitL(base) && base.tq >= tqNeed) return { sp: base, how: '표준', bulge: 0 };
    for (const k of ['s10', 's8']) { const sp = SERVO[k]; if (fitT(sp) && fitL(sp) && sp.tq >= tqNeed) return { sp, how: '슬림', bulge: 0 }; }
    return { sp: base, how: '돌출 커버', bulge: Math.max(0, base.W + 2 * tW + 1.7 - tAvail) };
  };
  const mkSurf = (o) => {
    // o: {name, xLE, ch, hinge, xSpar, rSpar, xMassC, thick(x), need, delta, xRod?, rRod?}
    const tAt = x0 => { let m = Infinity; for (let i = 0; i <= 6; i++) m = Math.min(m, o.thick(x0 - 12 + 24 * i / 6)); return m; };
    const rank = p => ({ '표준': 0, '슬림': 1, '돌출 커버': 2 })[p.how];
    const zones = [{ lo: o.xSpar + o.rSpar + 2, hi: (o.xRod != null && o.xRod < o.hinge - 3 ? o.xRod - o.rRod - 2 : o.hinge - 3), front: false },
                   { lo: o.xLE + 0.10 * o.ch, hi: o.xSpar - o.rSpar - 2, front: true }];
    let best = null;
    const zMax = zones.reduce((a, z) => (z.hi - z.lo > a.hi - a.lo ? z : a));   // 모든 칸이 20 mm 미만이면 가장 넓은 칸을 쓰고 '돌출 커버'로 처리
    for (const z of zones) { const room = z.hi - z.lo; if (room < 20 && z !== zMax) continue; if (room < 20 && zones.some(q => q.hi - q.lo >= 20)) continue; const tryX = x => clamp(x, z.lo + 16, Math.max(z.lo + 16, z.hi - 16)); const xc0 = z.front ? tryX((z.lo + z.hi) / 2) : tryX(o.xMassC); const pick = choose(tAt(xc0), room, o.need); const sp = pick.sp; const xc = z.front ? clamp((z.lo + z.hi) / 2, z.lo + sp.tab / 2, Math.max(z.lo + sp.tab / 2, z.hi - sp.tab / 2)) : clamp(o.xMassC, z.lo + sp.tab / 2, Math.max(z.lo + sp.tab / 2, z.hi - sp.tab / 2)); const cand = { z, room, pick, sp, xc, tAv: tAt(xc) };
      if (!best || rank(pick) < rank(best.pick) || (rank(pick) === rank(best.pick) && pick.bulge < best.pick.bulge - 0.2)) best = cand; }
    const { room, pick, sp, xc, tAv } = best, lo = best.z.lo, hi = best.z.hi, front = best.z.front;
    const xShaft = xc + 0.23 * sp.L;
    const tH = o.thick(o.hinge);
    let rS = 2 * Math.ceil((sp.W / 2 + 1.2 + 6) / 2), dArm, hHorn, thS;
    const tC = o.thick(xc); for (let it = 0; it < 8; it++) { dArm = rS - (sp.W / 2 + 1.2); hHorn = Math.round((rS - (sp.W / 2 + 1.2 + tW) + tC / 2) * 2) / 2; thS = Math.asin(Math.min(1, hHorn * Math.sin(o.delta * D2R) / rS)) / D2R; if (thS <= 55) break; rS += 2; }
    const zHorn = hHorn - tH / 2;                          // 혼 구멍이 힌지 위치 외피 밖으로 나온 거리 (팔 구멍과 같은 높이 → 푸시로드가 시위선과 평행)
    const Lp = Math.abs(o.hinge - xShaft);
    return Object.assign({}, o, { lo, hi, room, xc, sp, pick, tAv, front, xShaft, rS, hHorn, dArm, tH, zHorn, Lp, thS, rod: Lp > 250 ? 2 : 1.5, slotL: Math.ceil(2 * rS * Math.sin(Math.max(thS, 20) * D2R) + 6), slotW: 4, pocketX: sp.tab + 4, pocketS: sp.H + 4, depth: sp.W + 1.2 + 0.5 });
  };
  // 보조익: y = ym
  const wa = wingSec(G, W.ail.ym), cA = W.chord(W.ail.ym), xHa = W.xLE + 0.75 * cA;
  sv.ail = mkSurf({ k: 'ail', name: '보조익 (좌우 각 1)', where: '주익 y = ±' + f0(W.ail.ym), xLE: W.xLE, ch: cA, hinge: xHa, xSpar: W.xTube, rSpar: S.outer.D / 2, xRod: (W.ail.ym <= jn.yRodEnd ? W.xRear : null), rRod: S.rearRod / 2, xMassC: W.xLE + 0.45 * cA, thick: x => wa.t(x), need: 2 * Q.tqAil, delta: 25, side: '아랫면', span: 'y', vMid: x => wa.mid(x), outline: wa.pts.map(p => [p[0], p[1] - wa.mid(W.xLE + 0.45 * cA)]), surfC: 0.25 * cA });
  // 승강타: 수평판 중앙 y = 0
  const tS = T.tcS, xHe = T.xs + T.ch - T.elevC;
  sv.ele = mkSurf({ k: 'ele', name: (T.nElevServo || 1) > 1 ? '승강타 (반쪽 2장 · 서보 2)' : '승강타 (1개)', where: (T.nElevServo || 1) > 1 ? '수평판 R/L 조각 y ±' + (T.ySvE || 154) + ' (rev3.8)' : '수평꼬리 중앙 y = 0', xLE: T.xs, ch: T.ch, hinge: xHe, xSpar: T.xStabRod, rSpar: T.stabRod / 2, xRod: null, xMassC: T.xStabRod + 0.18 * T.ch + 12, thick: x => 2 * nacaY(tS, (x - T.xs) / T.ch) * T.ch, need: 2 * Q.tqEle, delta: 20, side: '아랫면', span: 'y', outline: nacaPts(tS, T.ch, T.xs, 0), surfC: T.elevC });
  // 방향타: 핀 아래쪽
  const zr = B.z + B.r + 2, finLEz = z => T.xFinLE + (T.cfr - T.cft) * (z - B.z) / T.hf * 0 + (T.xs - (T.xFinLE + (T.cfr - T.cft) * (zr - B.z) / T.hf)) * (z - zr) / (T.zFinTop - zr) + (T.xFinLE + (T.cfr - T.cft) * (zr - B.z) / T.hf) - T.xFinLE;
  const fj = {}; K.fin = fj;
  fj.zr = zr; fj.xLEr = T.xFinLE + (T.cfr - T.cft) * (zr - B.z) / T.hf; fj.cr = T.xFinTE - fj.xLEr;
  fj.xLE = z => fj.xLEr + (T.xs - fj.xLEr) * (z - zr) / (T.zFinTop - zr); fj.ch = z => T.xFinTE - fj.xLE(z);
  fj.thick = (x, z) => 2 * nacaY(T.tcF, (x - fj.xLE(z)) / fj.ch(z)) * fj.ch(z);
  void finLEz;
  const sockF = X.sockF;
  const zSvR0 = zr + sockF + 8;
  const tmpR = SERVO[sG] || SERVO[9];
  fj.zSv = Math.min(zSvR0 + tmpR.H / 2, zr + 0.45 * (T.zFinTop - zr));
  const xHr = T.xFinTE - T.rudC;
  sv.rud = mkSurf({ k: 'rud', name: '방향타 (좌우 핀 각 1)', where: '수직꼬리 z = ' + f0(fj.zSv), xLE: fj.xLE(fj.zSv), ch: fj.ch(fj.zSv), hinge: xHr, xSpar: T.xStabRod, rSpar: T.finRod / 2, xRod: null, xMassC: T.xStabRod + 0.2 * fj.ch(fj.zSv) + 10, thick: x => fj.thick(x, fj.zSv), need: 2 * Q.tqRud, delta: 25, side: '안쪽 면 (동체 쪽)', span: 'z', outline: nacaPts(T.tcF, fj.ch(fj.zSv), fj.xLE(fj.zSv), 0), surfC: T.rudC });
  ['ail', 'ele', 'rud'].forEach(k => { const q = sv[k], nS = k === 'ele' ? 1 : 2; hw('서보 ' + q.sp.n, nS, q.name); hw('서보 동봉 나사 (서보 탭)', 2 * nS, '서보 탭'); hw('M3×8 소켓헤드', 4 * nS, '서보 덮개'); hw(INS, 4 * nS, '서보 덮개'); hw('푸시로드 Ø' + q.rod + ' 강선 ' + Math.ceil(q.Lp + 30) + ' mm + M2 클레비스', nS, q.name); hw('조종 혼 (구멍 높이 ' + fm(q.hHorn, 1) + ' mm)', nS, q.name); });

  /* ---------- P8 붐-핀 조인트 · 수평꼬리 코너블록 ---------- */
  Object.assign(fj, { jointL: T.jointL, rb: B.OD / 2 + 0.1, xS0: T.xFinTE - T.jointL, xS1: T.xFinTE, cap: 2, xSp: T.xStabRod, dF: T.finRod, bF: T.finRod + 0.2, sockF, sockS: X.sockS });
  fj.Ro = fj.rb + 3; fj.tLocR = fj.thick(fj.xSp, zr + 5);
  fj.wb = clamp((fj.tLocR - 2 * tW - 0.4 - fj.bF) / 2, 1.0, 2.5); fj.bossOD = fj.bF + 2 * fj.wb; fj.bossFit = fj.tLocR - 2 * tW - 0.4 >= fj.bossOD;
  fj.shoe0 = fj.xSp - fj.bossOD / 2 - 4; fj.shoe1 = fj.xS0;
  fj.xCross = fj.xS0 + T.jointL / 2; fj.Lcross = 8;
  fj.zSpTop = T.type === 'pi' ? T.zStabCL - T.stabRod / 2 - 0.1 - 2 : T.zFinTop - 8; /* U: 핀 끝 8 mm 아래까지 */ fj.zElb0 = fj.zSpTop - sockF;
  fj.LfS = Math.round(fj.zSpTop - zr); fj.LsS = Math.round(T.type === 'pi' ? 2 * W.yb : 2 * (W.yb - fj.rb - 2));   // ∩: 두 핀 중심 사이 · U: 두 붐 슬리브 안쪽 면(벽 2) 사이
  fj.elbFitS = T.tS - 2 * 1.0 >= T.stabRod + 0.2;
  fj.vJ = ring(2 * fj.Ro, 2 * fj.rb, T.jointL) + Math.PI * fj.Ro * fj.rb * 2 * Math.max(0, fj.shoe1 - fj.shoe0) * 0.0 + Math.PI * fj.Ro * 2 * Math.max(0, fj.shoe1 - fj.shoe0) * 0.5 + ring(fj.bossOD, fj.bF, sockF) + Math.PI * fj.Ro * fj.Ro * fj.cap;
  fj.matJ = K.mat.hi; fj.gJ = g(fj.vJ, fj.matJ);
  fj.vE = (2 * T.ch * 0.8) * (fj.sockS + T.tFt / 2) * 1.2 + (2 * T.cft * 0.8) * (sockF + 3) * 1.2 + ring(T.stabRod + 2.2, T.stabRod + 0.2, fj.sockS) + ring(fj.bossOD, fj.bF, sockF);
  fj.matE = K.mat.gen; fj.gE = g(fj.vE, fj.matE);
  hw('M3×8 소켓헤드', 2 * 2, '붐-핀 조인트 (겉면 → 붐 플러그 인서트)');
  hw(INS, 2 * 2, '붐-핀 조인트');

  /* ---------- P9 랜딩기어 ---------- */
  const gr = {}; K.gear = gr; const Fg = F.gear; gr.type = Fg.type;
  if (Fg.type === 'arch') {
    Object.assign(gr, { wG: X.wG, tG: X.tG, track: Fg.track, zG: Fg.zG, x1: Fg.x1, x2: Fg.x2, wTop: Math.round(0.64 * F.W), hp: { L: 30, W: F.W - 16, t: 8 } });
    gr.arch = [Fg.x1, Fg.x2].map(x => { const zb = F.zbAt(x), sl = Math.atan((F.zbAt(x + 5) - F.zbAt(x - 5)) / 10) / D2R; return { x, zb, h: zb - Fg.zG, slope: sl, wedge: Math.abs(sl) > 0.7 ? Math.ceil(30 * Math.tan(Math.abs(sl) * D2R) * 2) / 2 + 1 : 0 }; });
    gr.Rb = clamp(Math.round(0.2 * gr.arch[0].h), 8, 30);
    gr.boltY = []; const nb = X.nBoltGear; for (let i = 0; i < nb; i++) gr.boltY.push(nb === 1 ? 0 : -(gr.wTop / 2 - 8) + i * (gr.wTop - 16) / (nb - 1));
    gr.arch.forEach(a => { a.L = Math.round(gr.wTop + 2 * Math.hypot(gr.track / 2 - gr.wTop / 2, a.h) + 20); a.Lb = m3Len(gr.tG + a.wedge + 0 + 6 + 1); });
    gr.arch.forEach((a, i) => hw('M3×' + a.Lb + ' 소켓헤드', nb, '랜딩기어 ' + (i ? '뒤' : '앞') + ' 아치'));
    hw(INS, 2 * nb, '기어 하드포인트');
  } else {
    /* rev3.4 붐 다리 (REQUIREMENTS 2026-10-08): computeDesign F.gear.legs (x · 관 · 길이 · 땅 z) 그대로. CAD 치수는 design/cad/iface_legs.py */
    Object.assign(gr, { tube: Fg.legs.tube, h: Fg.legs.h, x: Fg.legs.x, y: Fg.legs.y, zG: Fg.zG, sock: Fg.legs.sock, foot: 36, footT: Fg.legs.footT,
      footSock: Fg.legs.footSock, clampL: Fg.legs.clampL, zSockTop: Fg.legs.zSockTop, fair: Fg.legs.fair !== false, fairT: Fg.legs.fairT || 20, fairC: Fg.legs.fairC || 60 });
    hw('카본튜브 ' + tubeTxt(Fg.legs.tube) + ' 롤랩 × ' + Fg.legs.h + ' mm', 4, '착륙 다리');
    hw('M3×20 소켓헤드', 16, '붐 다리 안장 엘보 (아래 반쪽 → 위 반쪽 인서트, 4개 × 4)');
    hw('M3×12 소켓헤드', 8, '다리 소켓 조임 (엘보 4 + 발 4)');
    hw(INS, 24, '붐 다리 엘보 · 발');
    if (gr.fair) hw('PLA 다리 유선형 덮개 gear_fair_{front,rear}_{R,L} (출력, 벽 1줄 · 위/아래 0 · 채움 0, 하나 약 17 g, 나사 없음)', 4, '붐 다리 (rev3.6, 필수 — 3-8c)');
  }
  hw('PLA 발 (출력, 나사 고정)', 4, '랜딩기어');

  /* ---------- P10 배터리 트레이 ---------- */
  const bt = {}; K.bat = bt; const cb = F.comp.bat;
  Object.assign(bt, { x1: F.bay.x1, x2: F.bay.x2, z1: cb.z1, z2: cb.z2, t: 1.6, len: Q.batLen, xB: Q.xBat });
  const Abat = Q.mBat / 2.0 * 1000 / Math.max(40, Q.batLen); bt.bw = Math.round(Math.sqrt(Abat * 1.35)); bt.bh = Math.round(Abat / bt.bw);
  bt.outline = []; for (let i = 0; i <= 24; i++) { const x = bt.x1 + (bt.x2 - bt.x1) * i / 24; bt.outline.push([x, Math.max(4, hwAt(fusAt(G, x), bt.z1, tF) - 1)]); }
  bt.minHalf = Math.min(...bt.outline.map(p => p[1])); bt.atB = hwAt(fusAt(G, Q.xBat), bt.z1 + bt.t + 1, tF) - 1;
  bt.xNarrow = bt.outline.reduce((m, p) => p[1] < m[1] ? p : m)[0];
  bt.fitW = 2 * bt.atB >= bt.bw + 2;
  const sB = fusAt(G, Q.xBat); bt.hAvail = sB.zt - tF - (bt.z1 + bt.t);
  bt.fitH = bt.hAvail >= bt.bh + 3;
  bt.strapL = Math.ceil((2 * (bt.bw + bt.bh) + 70) / 10) * 10;
  bt.slots = [Q.xBat - 0.3 * Q.batLen, Q.xBat + 0.3 * Q.batLen].map(x => clamp(x, bt.x1 + 12, bt.x2 - 12));
  bt.rail = { a: 8, t: 1.6 };
  bt.mat = K.mat.gen; bt.g = g(polyArea(bt.outline.concat(bt.outline.slice().reverse().map(p => [p[0], -p[1]]))) * bt.t * 0.6 + 2 * (bt.x2 - bt.x1) * 2 * bt.rail.a * bt.rail.t, bt.mat);
  hw('벨크로 스트랩 20 mm × ' + bt.strapL + ' mm', 2, '배터리');

  /* ---------- P11 FC · GPS ---------- */
  const fc = {}; K.fc = fc; const cf = F.comp.fc, cg = F.comp.gps;
  Object.assign(fc, { x1: cf.x1, x2: cf.x2, z1: cf.z1, z2: cf.z2, t: 2 });
  fc.xm = (fc.x1 + fc.x2) / 2; fc.half = Math.min(hwAt(fusAt(G, fc.x1), fc.z1, tF), hwAt(fusAt(G, fc.x2), fc.z1, tF)) - 1;
  fc.board = { L: 54, W: 36 }; fc.fitB = 2 * fc.half >= fc.board.W + 4 && (fc.x2 - fc.x1) >= fc.board.L + 4;
  fc.gx = cg.x; fc.zWing = w0.up(cg.x); fc.zGps = F.zSad + cg.h; fc.base = 3; fc.plate = 2;
  fc.mast = Math.round(fc.zGps - fc.plate - (fc.zWing + fc.base)); fc.mastOK = fc.mast >= 10;
  fc.gpsPlate = 40;
  hw('고무 방진 그로밋 M3 + 나일론 스탠드오프', 4, 'FC');
  return K;
}

/* =====================================================================
   부품별 도면
   ===================================================================== */
/* ---- P1 붐 리브 ---- */
function drawNode(G, K) {
  const W = G.wing, B = G.boom, n = K.node, S = G.spar, X = G.struct;
  const vB = B.z - n.Ro - 10, vT = n.zTopMax + 8;
  const side = { title: 'A. 측면도 — y = ' + f0(W.yb) + ' 단면 (왼쪽 = 기수)', u0: n.xB0 - 40, u1: n.xB1 + 40, v0: vB, v1: vT, pad: { t: 92, b: 74 }, draw: V => {
    const xs = []; for (let x = V.u0 + 2; x <= V.u1 - 2; x += 3) xs.push(x);
    V.poly(xs.map(x => [x, n.up(x)]), 'pd-lwl'); V.poly(xs.map(x => [x, n.lo(x)]), 'pd-lwl');
    V.rect(V.u0 + 2, B.z - B.r, V.u1 - 2, B.z + B.r, 'pd-cf');
    V.poly(n.prof, 'pd-p', true);
    for (const xc of n.clampX) { V.rect(xc - n.cL / 2, B.z, xc + n.cL / 2, n.lo(xc) + 0.6, 'pd-p'); V.rect(xc - n.cL / 2, B.z - n.Ro, xc + n.cL / 2, B.z, 'pd-p2'); V.line(xc - n.cL / 2 - 4, B.z, xc + n.cL / 2 + 4, B.z, 'pd-cut'); for (const bx of n.boltX(xc)) { V.rect(bx - 1.5, B.z - n.eT - 2, bx + 1.5, B.z + 5.7, 'pd-bolt'); } }
    V.line(V.u0 + 2, B.z + B.r, V.u1 - 2, B.z + B.r, 'pd-hid'); V.line(V.u0 + 2, B.z - B.r, V.u1 - 2, B.z - B.r, 'pd-hid');
    V.circ(n.xT, n.zT, (n.dC + 6) / 2, 'pd-hid'); V.circ(n.xT, n.zT, n.bC / 2, 'pd-hole'); V.cm(n.xT, n.zT, n.bC / 2);
    V.circ(n.xR, n.zR, (n.dR + 6) / 2, 'pd-hid'); V.circ(n.xR, n.zR, n.bR / 2, 'pd-hole'); V.cm(n.xR, n.zR, n.bR / 2);
    V.circ(n.xW, n.zW, n.dPass / 2, 'pd-wireh'); V.line(n.xW, n.lo(n.xW), n.xW, n.zW - n.dPass / 2, 'pd-wire');
    V.rect(n.xW - n.bh.l / 2, B.z - n.bh.w / 2, n.xW + n.bh.l / 2, B.z + n.bh.w / 2, 'pd-wireh');
    V.line(n.xT + 3, n.zTop, n.xT + 3, n.zOutRet - n.bO / 2 - n.eng, 'pd-boltl');
    V.dimH(n.xB0, n.xB1, n.zTopMax, -58, '블록 길이 ' + f0(S.lBlk));
    V.dimH(n.xB0, n.xT, n.zTopMax, -30, f1(n.xT - n.xB0)); V.dimH(n.xT, n.xR, n.zTopMax, -30, '스파 간격 ' + f1(n.xR - n.xT)); V.dimH(n.xR, n.xB1, n.zTopMax, -30, f1(n.xB1 - n.xR));
    V.dimH(n.xT - n.cL / 2, n.xT + n.cL / 2, B.z - n.Ro, 20, '클램프 ' + n.cL); V.dimH(n.xR - n.cL / 2, n.xR + n.cL / 2, B.z - n.Ro, 20, '' + n.cL);
    V.dimH(n.xT, n.xW, B.z - n.Ro, 46, f1(n.xW - n.xT));
    V.dimV(B.z, n.zT, n.xB0, -22, f1(n.zT - B.z));
    V.dimV(n.zBot, n.zTop, n.xT, -70, '스파 위치 높이 ' + f1(n.hT));
    V.note(n.xT, n.zT + n.bC / 2, -40, -26, '주스파 소켓', 'pd-ts');
    V.note(n.xR, n.zR - n.bR / 2, -40, 34, '뒤스파 Ø' + f1(n.bR), 'pd-ts');
    V.note(n.xW, n.zW, 30, 16, '배선 통로 Ø' + n.dPass, 'pd-ts');
    V.note(n.xR + n.cL / 2, B.z - n.Ro / 2, 22, 10, '캡 (분리 출력)', 'pd-ts');
    V.txt(n.xT, vB, 'N2  x ' + f0(n.xT), { c: 'pd-ts', dy: 34 }); V.txt(n.xR, vB, 'N3  x ' + f0(n.xR), { c: 'pd-ts', dy: 34 });
    V.txt(V.u0 + 2, B.z, '붐 ' + tubeTxt(B.tube), { a: 'start', c: 'pd-ts', dy: -B.r * V.s - 9 });
  } };
  const front = { title: 'B. 단면 A-A — x = ' + f1(n.xT) + ' (뒤에서 본 방향, 오른쪽 = 날개끝)', u0: n.yIn - 34, u1: n.yOut + 40, v0: vB, v1: vT, pad: { t: 92, b: 74 }, draw: V => {
    const zb = n.zBot, zt = n.zTop;
    V.rect(V.u0 + 2, n.zT - n.dC / 2, n.web0, n.zT + n.dC / 2, 'pd-cf');
    V.poly(tiltRect(n.web1, n.zT - (W.yb - n.web1) * n.tanD, V.u1 - 2, n.zT + (V.u1 - 2 - W.yb) * n.tanD, n.dO / 2), 'pd-cf', true);
    V.secR(n.yIn, zb, n.yOut, zt);
    V.rect(n.yIn + n.tPl, zb + n.tSk, n.web0, zt - n.tSk, 'pd-void'); V.rect(n.web1, zb + n.tSk, n.yOut - n.tPl, zt - n.tSk, 'pd-void');
    V.secR(n.yIn, n.zT - n.dC / 2 - 3, n.web0, n.zT + n.dC / 2 + 3); V.rect(n.yIn, n.zT - n.bC / 2, n.web0, n.zT + n.bC / 2, 'pd-hole'); V.rect(n.yIn - 0.1, n.zT - n.dC / 2, n.web0, n.zT + n.dC / 2, 'pd-cf');
    const zw = y => n.zT + (y - W.yb) * n.tanD;
    V.sec(tiltRect(n.web1, zw(n.web1), n.yOut, zw(n.yOut), n.dO / 2 + 3)); V.poly(tiltRect(n.web1, zw(n.web1), n.yOut, zw(n.yOut), n.bO / 2), 'pd-hole', true); V.poly(tiltRect(n.web1, zw(n.web1), n.yOut + 0.1, zw(n.yOut + 0.1), n.dO / 2), 'pd-cf', true);
    V.secR(n.yRet - 5, zb + n.tSk, n.yRet + 5, n.zOutRet - n.bO / 2); V.secR(n.yRet - 5, n.zOutRet + n.bO / 2, n.yRet + 5, zt - n.tSk);
    V.rect(n.yRet - 1.5, n.zOutRet - n.bO / 2 - n.eng, n.yRet + 1.5, zt - 3.2, 'pd-bolt'); V.rect(n.yRet - 2.75, zt - 3.2, n.yRet + 2.75, zt, 'pd-bolt');
    // 클램프 단면
    const yb = W.yb, eo = n.eOff + n.eW;
    V.secR(yb - eo, B.z, yb + eo, zb); V.sec(arcPts(yb, B.z, n.Ro, 180, 360, 20).concat([[yb + eo, B.z], [yb + eo, B.z - n.eT], [yb - eo, B.z - n.eT], [yb - eo, B.z]]));
    V.circ(yb, B.z, n.rb, 'pd-hole'); V.circ(yb, B.z, B.r, 'pd-cf'); V.circ(yb, B.z, B.tube.d / 2, 'pd-void');
    V.line(yb - eo - 5, B.z, yb + eo + 5, B.z, 'pd-cut');
    for (const sg of [-1, 1]) { V.rect(yb + sg * n.eOff - 1.5, B.z - n.eT - 2, yb + sg * n.eOff + 1.5, B.z + 5.7, 'pd-bolt'); V.rect(yb + sg * n.eOff - 2.75, B.z - n.eT - 2, yb + sg * n.eOff + 2.75, B.z - n.eT, 'pd-bolt'); V.rect(yb + sg * n.eOff - 2, B.z, yb + sg * n.eOff + 2, B.z + 5.7, 'pd-ins'); }
    V.dimH(n.yIn, n.yOut, zt, -58, '블록 폭 ' + f0(S.wBlk));
    V.dimH(n.yIn, n.web0, zt, -30, '중앙 ' + n.insC); V.dimH(n.web0, n.web1, zt, -44, '벽 6'); V.dimH(n.web1, n.yOut, zt, -30, '외측 ' + n.insO);
    V.dimH(yb - n.eOff, yb + n.eOff, B.z - n.Ro, 20, '볼트 간격 ' + f1(2 * n.eOff));
    V.dimH(n.yRet, n.yOut, B.z - n.Ro, 46, f1(n.yOut - n.yRet));
    V.dimV(n.zT - n.bC / 2, n.zT + n.bC / 2, n.yIn, -18, 'Ø' + f1(n.bC));
    V.note(n.yOut - 6, zw(n.yOut - 6) - n.bO / 2, 26, 30, 'Ø' + f1(n.bO) + ' (착탈)', 'pd-ts');
    if (W.dih) V.ang(n.yOut, zw(n.yOut), 36, 0, W.dih * 4, '상반각 ' + W.dih + '°');
    V.note(n.yRet, zt - 1.6, 36, -14, '고정 M3×' + n.Lret, 'pd-ts');
    V.note(yb - n.eOff, B.z - n.eT - 2, -30, 14, 'M3×' + n.Lclamp, 'pd-ts');
    V.txt(n.yIn - 4, zb - 4, '← 동체 쪽', { a: 'end', c: 'pd-ts' });
  } };
  const top = { title: 'C. 평면도 (위에서, 점선 = 숨은 선)', u0: n.xB0 - 40, u1: n.xB1 + 40, v0: n.yIn - 26, v1: n.yOut + 26, pad: { t: 46, b: 70 }, draw: V => {
    V.rect(V.u0 + 2, W.yb - B.r, V.u1 - 2, W.yb + B.r, 'pd-cfh');
    V.rect(n.xB0, n.yIn, n.xB1, n.yOut, 'pd-p');
    V.rect(n.xT - (n.dC + 6) / 2, n.yIn, n.xT + (n.dC + 6) / 2, n.web0, 'pd-hid'); V.rect(n.xT - (n.dO + 6) / 2, n.web1, n.xT + (n.dO + 6) / 2, n.yOut, 'pd-hid');
    V.rect(n.xR - (n.dR + 6) / 2, n.yIn, n.xR + (n.dR + 6) / 2, n.yIn + n.insR, 'pd-hid'); V.rect(n.xR - (n.dR + 6) / 2, n.yOut - n.insR, n.xR + (n.dR + 6) / 2, n.yOut, 'pd-hid');
    V.line(n.xB0, n.web0, n.xB1, n.web0, 'pd-hid'); V.line(n.xB0, n.web1, n.xB1, n.web1, 'pd-hid');
    V.rect(n.xW - n.dPass / 2, n.yIn, n.xW + n.dPass / 2, n.yOut, 'pd-wireh'); V.circ(n.xW, n.yWv, n.dWv / 2, 'pd-wireh');
    for (const xc of n.clampX) { V.rect(xc - n.cL / 2, W.yb - n.eOff - n.eW, xc + n.cL / 2, W.yb + n.eOff + n.eW, 'pd-hid'); for (const bx of n.boltX(xc)) for (const sg of [-1, 1]) V.circ(bx, W.yb + sg * n.eOff, 1.7, 'pd-o'); }
    V.circ(n.xT, n.yRet, 3.25, 'pd-hole'); V.circ(n.xT, n.yRet, 1.7, 'pd-o');
    V.dimH(n.xB0, n.xT, n.yIn, 22, f1(n.xT - n.xB0)); V.dimH(n.xT, n.xR, n.yIn, 22, f1(n.xR - n.xT)); V.dimH(n.xR, n.xB1, n.yIn, 22, f1(n.xB1 - n.xR));
    V.dimH(n.xB0, n.xB1, n.yIn, 46, '' + f0(S.lBlk));
    V.dimV(n.yIn, n.yOut, n.xB1, 22, '' + f0(S.wBlk));
    V.dimV(n.yIn, n.yRet, n.xB0, -20, f1(n.yRet - n.yIn), n.xT);
    V.note(n.xW, n.yOut - 6, 24, -18, '배선 통로 (y 관통)', 'pd-ts');
    V.note(n.xT, n.yRet, -26, -16, '고정볼트', 'pd-ts');
    V.txt(n.xB0 - 20, n.yOut + 14, '날개끝 ↑', { c: 'pd-ts' });
  } };
  return sheet('부품 1 · 붐 리브 (노드블록) ×2 — 오른쪽 블록 (왼쪽은 대칭)', [[side], [front, top]], { hMax: 360 });
}
function partNode(G, K) {
  const W = G.wing, B = G.boom, n = K.node, S = G.spar, X = G.struct;
  const rows = [
    ['위치', 'x ' + f0(n.xB0) + ' ~ ' + f0(n.xB1) + ', y ' + f1(n.yIn) + ' ~ ' + f1(n.yOut) + ' (중심 y = ±' + W.yb + ')'],
    ['바깥 모양', '날개 접합 단면(y = ' + W.yb + ')을 x ' + f0(n.xB0) + '~' + f0(n.xB1) + ' 로 자른 모양 × 폭 ' + S.wBlk + ' (날개 외피와 같은 높이)'],
    ['벽 두께', '윗/아랫면 외피 ' + n.tSk + ' · 양 옆판 ' + n.tPl + ' · 가운데 벽 6 · 소켓관 벽 ' + n.tube],
    ['중앙 주스파 소켓', 'Ø' + f1(n.bC) + ' (끼움 +0.2, 접착 없음), 안쪽 면에서 깊이 ' + n.insC + ', 중심 (x ' + f1(n.xT) + ', z ' + f1(n.zT) + '), 수평'],
    ['외측 주스파 소켓', 'Ø' + f1(n.bO) + ' (착탈 +0.3), 바깥 면에서 깊이 ' + n.insO + ', 바깥 면 중심 z ' + f1(n.zOut) + (W.dih ? ', 위로 ' + W.dih + '°' : ', 수평 (평평한 날개, 상반각 0°)')],
    ['뒤스파 소켓 (양쪽)', 'Ø' + f1(n.bR) + ' 안쪽 / Ø' + f1(n.bRo) + ' 바깥, 각 깊이 ' + n.insR + ', 중심 (x ' + f1(n.xR) + ', z ' + f1(n.zR) + ')'],
    ['붐 클램프 ×2', 'x ' + f1(n.xT) + ' / ' + f1(n.xR) + ', 길이 ' + n.cL + ', 구멍 Ø' + f1(2 * n.rb) + ', 벽 ' + n.cw + ', z = ' + f1(B.z) + ' 에서 위/아래 분할, 귀 볼트 y = ±' + f1(n.eOff) + ' (붐 중심 기준)'],
    ['클램프 볼트', 'M3×' + n.Lclamp + ' ×' + X.nBoltClamp + '/클램프 (아래 캡 나사 관통 Ø3.5 + 머리 자리 Ø6.0×3.2, 위쪽 인서트 Ø4.2 + 챔퍼 1, 깊이 6.7) · 극한 반력 ' + f0(X.R2) + ' / ' + f0(X.R3) + ' N'],
    ['외측 날개 고정볼트', 'M3×' + n.Lret + ' 소켓헤드, (x ' + f1(n.xT) + ', y ' + f1(n.yRet) + '), 윗면 머리 자리 Ø6.0 × 3.2, 나사 관통 Ø3.5, 아래쪽 인서트 (Ø4.2 + 챔퍼 1, 깊이 6.7) — 나사가 겉면에서 일직선으로 들어감 (PLA 에 직접 탭 금지), 주변 Ø10 기둥'],
    ['배선 통로', 'y 방향 관통 Ø' + n.dPass + ' at (x ' + f1(n.xW) + ', z ' + f1(n.zW) + ') + 아래에서 올라오는 Ø' + n.dWv + ' at y ' + f1(n.yWv) + ' · 붐 안쪽 옆면 타원 구멍 ' + n.bh.w + '×' + n.bh.l + ' (중립축) · 전원선 ' + n.awg.g + ' AWG ×2 + 신호선' + (n.passOK ? '' : ' <b>⚠ 소켓 사이 공간 ' + f1(n.passRoom) + ' mm 부족 → 통로를 타원으로</b>')],
    ['재료 · 출력', n.mat + ' · 앞면(x = ' + f0(n.xB0) + ' 평면)을 베드에 세워서, y 방향 카본 구멍은 위쪽 45° 티어드롭 (인서트 구멍은 티어드롭 금지) · 벽 3줄 · 자이로이드 5 % (block 프로필, CAD 노드 클램프) · 인서트 보스는 modifier 로 100 % · 추정 ' + n.g + ' g/개']
  ];
  return { rows, recipe: [
    `새 컴포넌트 <b>NodeBlock_R</b>. <b>구성 → 평면 간격띄우기</b>: XZ 평면에서 y = ${c(n.yIn, 1)} 평면.`,
    `그 평면에 스케치: <b>교차</b>(Wing 바디) 또는 “주익 접합” CSV 곡선을 투영 → x = ${c(n.xB0)} 과 ${c(n.xB1)} 세로선으로 잘라 닫힌 윤곽 1개.`,
    `<b>돌출</b> 새 바디, +y 방향 ${c(S.wBlk)} (y = ${c(n.yOut, 1)} 까지).`,
    `<b>셸</b>: 면 선택 없이 안쪽 두께 ${c(n.tSk)} → 속 빈 상자.`,
    `양 끝 면을 각각 스케치(면 투영) → 안쪽으로 ${c(n.tPl)} <b>돌출 결합</b>. 평면 y = ${c(n.web0, 1)} 에 같은 윤곽 → +y ${c(6)} 결합 (가운데 벽). 가운데 벽에 Ø12 경량 구멍 2개 (소켓·통로 피해서).`,
    `소켓관: y = ${c(n.yIn, 1)} 면에 원 Ø${c(n.dC + 6)} 중심 (x ${c(n.xT, 1)}, z ${c(n.zT, 1)}) → 결합 ${c(n.insC)}. 원 Ø${c(n.dR + 6)} (x ${c(n.xR, 1)}, z ${c(n.zR, 1)}) → 결합 ${c(n.insR)}, 바깥 면에서도 같은 관.`,
    `외측 소켓 (기울어짐): x = ${c(n.xT, 1)} 의 YZ 평행 평면에 선 그리기 — (y ${c(n.yOut, 1)}, z ${c(n.zOut, 1)}) 에서 안쪽으로 길이 ${c(n.insO)}, 수평에서 ${c(W.dih)}° 아래로. <b>구성 → 경로를 따라 평면</b>으로 선 끝에 평면 → 원 Ø${c(n.dO + 6)} → <b>스윕 결합</b>.`,
    `고정볼트 기둥: XY 평면 스케치 원 Ø10 (x ${c(n.xT, 1)}, y ${c(n.yRet, 1)}) → 블록 높이 전체 <b>돌출 결합</b>.`,
    `클램프: YZ 평면을 x = ${c(n.xT - n.cL / 2, 1)} 로 간격띄우기 → 스케치: 원 Ø${c(2 * n.Ro, 1)} (y ${c(W.yb)}, z ${c(B.z, 1)}) + 직사각형 y ${c(W.yb - n.eOff - n.eW, 1)}~${c(W.yb + n.eOff + n.eW, 1)}, z ${c(B.z - n.eT, 1)}~${c(n.zBot + 1, 1)} → +x ${c(n.cL)} <b>결합</b>. x = ${c(n.xR - n.cL / 2, 1)} 에서 반복.`,
    `구멍 (모든 결합 다음): 중앙 소켓 Ø${c(n.bC, 1)} 깊이 ${c(n.insC)} · 외측 Ø${c(n.bO, 1)} (같은 기울어진 선으로 <b>스윕 잘라내기</b>) · 뒤스파 Ø${c(n.bR, 1)} / Ø${c(n.bRo, 1)} 깊이 ${c(n.insR)} · 붐 Ø${c(2 * n.rb, 1)} 두 클램프 관통 (x 방향).`,
    `배선: x = ${c(n.xW, 1)} 평면에 원 Ø${c(n.dPass)} (z ${c(n.zW, 1)}) → y 전체 <b>관통 잘라내기</b>. 아래면에서 원 Ø${c(n.dWv)} (y ${c(n.yWv, 1)}) 을 통로까지 잘라내기.`,
    `고정볼트: 윗면 점 (x ${c(n.xT, 1)}, y ${c(n.yRet, 1)}) → <b>구멍</b> 머리 자리 Ø6.0×3.2, 나사 관통 Ø3.5 를 외측 소켓 아래면까지, 그 아래 인서트 Ø4.2 + 챔퍼 1, 깊이 6.7 (나사 길이는 8/12/20 중 하나로 맞춤).`,
    `XY 평면을 z = ${c(B.z, 1)} 로 간격띄우기 → <b>바디 분할</b>: 아래 두 조각 = 클램프 캡 (따로 출력). 분할면 위 점 (x 각 클램프 볼트, y ${c(W.yb)}±${c(n.eOff, 1)}) → 블록 쪽 인서트 Ø4.2 + 챔퍼 1, 깊이 6.7 (막힌 구멍), 캡 쪽 나사 관통 Ø3.5 + 머리 자리 Ø6.0×3.2.`,
    `조립 메모: 접착 없음. 중앙 스파·외측 스파는 소켓에 끼우기만 하고, 빠짐은 그 위를 덮는 부품의 M3 나사(인서트)가 막습니다. 붐 클램프 안쪽에 0.3 mm 고무 테이프 (미끄럼 방지). 왼쪽 블록은 XZ 평면 대칭.`
  ] };
}

/* ---- P2 날개 접합 ---- */
function drawJoin(G, K) {
  const W = G.wing, S = G.spar, n = K.node, j = K.join, t = n.tanD;
  const yE = Math.max(S.yEnd, j.yRodEnd) + 40, zT = n.zT;
  const all = { title: 'A. 정면 (뒤에서 본 오른쪽 절반, 높이 방향 3배 확대)', u0: -10, u1: yE, v0: 3 * (W.zSad - zT) - 40, v1: 3 * (Math.max(W.zWingTop, zT + (S.yEnd - W.yb) * t + 15) - zT) + 20, pad: { t: 80, b: 70 }, draw: V => {
    const Z = z => 3 * (z - zT);
    // 날개 윤곽 (단면 높이 근사)
    const ys = []; for (let y = 0; y <= W.b / 2; y += 10) ys.push(y);
    V.poly(ys.map(y => { const s = G.wing.sec(y); return [y, Z(s.zMax)]; }).concat(ys.slice().reverse().map(y => { const s = G.wing.sec(y); return [y, Z(s.zMin)]; })), 'pd-lw', true);
    V.rect(0, Z(zT - n.dC / 2), n.web0, Z(zT + n.dC / 2), 'pd-cf');
    V.poly(tiltRect(n.web1, Z(zT - (W.yb - n.web1) * t), S.yEnd, Z(zT + (S.yEnd - W.yb) * t), 3 * n.dO / 2), 'pd-cf', true);
    V.line(0, Z(n.zR - zT + zT) - 18, n.yIn + n.insR, Z(n.zR) - 18, 'pd-rod');
    V.line(n.yOut - n.insR, Z(n.zR + (n.yOut - n.insR - W.yb) * t) - 18, j.yRodEnd, Z(n.zR + (j.yRodEnd - W.yb) * t) - 18, 'pd-rod');
    V.rect(n.yIn, Z(n.zBot), n.yOut, Z(n.zTop), 'pd-p');
    V.line(0, -25, 0, V.v1 - 5, 'pd-cl'); V.txt(0, V.v1 - 6, '동체 중심 y=0', { a: 'start', dx: 4, c: 'pd-ts' });
    if (j.rodClash) { V.line(j.yRodEnd, -20, j.yRodEnd, V.v1 - 20, 'pd-cut'); V.txt(j.yRodEnd, V.v1 - 20, '뒤스파 끝 (보조익 힌지 간섭 전)', { a: 'end', dx: -4, c: 'pd-red' }); }
    V.rect(G.wing.ail.y1, V.v0 + 6, G.wing.ail.y2, V.v0 + 12, 'pd-ctl'); V.txt((G.wing.ail.y1 + G.wing.ail.y2) / 2, V.v0 + 9, '보조익', { c: 'pd-ts', dy: 12 });
    V.dimH(0, n.web0, Z(zT), -64, '중앙 주스파 ½ = ' + f0(S.LenC / 2) + ' (전체 ' + S.LenC + ')');
    V.dimH(n.web1, S.yEnd, Z(zT + (S.yEnd - W.yb) * t), -40, '외측 주스파 ' + S.LenO, Z(zT));
    V.dimH(0, n.yIn + n.insR, -20, 30, '중앙 뒤스파 ½ = ' + f0(j.LrC / 2));
    V.dimH(n.yOut - n.insR, j.yRodEnd, -20, 56, '외측 뒤스파 ' + j.LrO);
    V.note(W.yb, Z(n.zTop), 10, -22, '붐 리브 (부품 1)', 'pd-ts');
  } };
  const det = { title: 'B. 접합부 확대 (실제 비율) — 끼우는 순서와 틈', u0: n.yIn - 30, u1: n.yOut + 70, v0: n.zBot - 12, v1: n.zTop + 26, pad: { t: 70, b: 64 }, draw: V => {
    const zw = y => zT + (y - W.yb) * t;
    V.rect(V.u0 + 2, n.zBot + 0.5, n.yIn, n.zTop - 0.5, 'pd-lw'); V.rect(n.yOut + j.gap, zw(n.yOut) - n.hT / 2, V.u1 - 2, zw(V.u1) + n.hT / 2 - 1, 'pd-lw');
    V.rect(n.yIn, n.zBot, n.yOut, n.zTop, 'pd-p');
    V.rect(V.u0 + 2, zT - n.dC / 2, n.web0, zT + n.dC / 2, 'pd-cf');
    V.poly(tiltRect(n.web1, zw(n.web1), V.u1 - 2, zw(V.u1 - 2), n.dO / 2), 'pd-cf', true);
    V.rect(n.yRet - 1.5, n.zOutRet - n.bO / 2 - n.eng, n.yRet + 1.5, n.zTop, 'pd-bolt');
    V.dimH(n.yOut, n.yOut + j.gap, n.zTop, -22, '틈 ' + j.gap);
    V.dimH(n.web1, n.yRet, n.zBot, 22, f1(n.yRet - n.web1));
    V.dimH(n.web1, n.yOut, n.zBot, 44, '삽입 ' + n.insO);
    V.note(n.yRet, n.zTop, -20, -24, 'M3×' + n.Lret + ' (스파 Ø3.2 관통)', 'pd-ts');
    V.note(n.yOut + 30, zw(n.yOut + 30) + n.dO / 2, 10, 24, '외측 패널 (스파 끼움)', 'pd-ts');
    V.note(n.yIn - 15, zT + n.dC / 2, -8, -26, '중앙 몸체 (스파 끼움)', 'pd-ts');
  } };
  return sheet('부품 2 · 날개 중앙↔외측 접합 · 스파 길이', [[all], [det]], { hMax: 300 });
}
function partJoin(G, K) {
  const W = G.wing, S = G.spar, n = K.node, j = K.join;
  const rows = [
    ['중앙 주스파', tubeTxt(S.centre) + ' × ' + S.LenC + ' mm 1개 — 두 붐 리브 안쪽 소켓에 각 ' + n.insC + ' 끼움 (접착 없음, 덮는 부품 나사로 빠짐 방지)'],
    ['외측 주스파', tubeTxt(S.outer) + ' × ' + S.LenO + ' mm 2개 — 외측 패널에 ' + (S.LenO - n.insO) + ' 끼움, 블록에 ' + n.insO + ' 끼움 (착탈, 접착 없음)'],
    ['중앙 뒤스파', '카본봉 Ø' + S.rearRod + ' × ' + j.LrC + ' mm 1개 (블록 소켓 각 ' + n.insR + ')'],
    ['외측 뒤스파', '카본봉 Ø' + S.rearRod + ' × ' + j.LrO + ' mm 2개 (y ' + f0(n.yOut - n.insR) + ' → ' + j.yRodEnd + ')' + (j.rodClash ? ' <b>— 본문의 “전폭 90 %” 대신 여기서 끊음: 그 바깥은 뒤스파 x ' + f0(W.xRear) + ' 가 보조익 힌지선(75 % 시위) 뒤로 넘어가 보조익을 관통</b>' : '')],
    ['외측 스파 끝', 'y = ' + f0(S.yEnd) + ', 튜브 끝 두께 여유 ' + f1(S.fitEnd - S.outer.D) + ' mm, 끝을 사포로 둥글게, 날개 끝 조각의 막힌 소켓이 끝막이 역할'],
    ['상반각', W.dih ? '외측 ' + W.dih + '° — 스파 끝 높이 상승 ' + f1(j.rise) + ' mm (y ' + W.yb + ' → ' + f0(S.yEnd) + ')' : '0° (평평한 날개, 요구사항) — 스파는 일직선'],
    ['접합면', '블록 바깥 면 ↔ 외측 패널 뿌리면 틈 ' + j.gap + ' (조립 시 0, 페인트·테이프 두께용). 뿌리 리브는 패널과 한 몸으로 PLA 출력 (따로 붙이지 않음)'],
    ['고정', 'M3×' + n.Lret + ' 1개/쪽 (부품 1). 비행 하중은 스파 굽힘으로 전달, 볼트는 빠짐 방지용']
  ];
  return { rows, recipe: [
    `Wing 컴포넌트의 중앙 스파 구멍과 외측 스파 구멍(본문 D단계)을 그대로 쓰되, 외측 패널 뿌리 쪽 구멍만 블록 바깥 면(y = ${c(n.yOut, 1)})에서 시작하게 맞춥니다.`,
    `외측 패널 뿌리 리브: 평면 y = ${c(n.yOut + j.gap, 1)} 에 외측 패널 단면 투영 → 두께 2 <b>돌출</b> (패널과 한 몸, PLA), 스파 Ø${c(n.dO + 0.2, 1)} · 뒤스파 Ø${c(n.dR + 0.2, 1)} 구멍.`,
    `카본 자르기: 중앙 ${c(S.LenC)}, 외측 ${c(S.LenO)} ×2, 뒤스파 ${c(j.LrC)} + ${c(j.LrO)} ×2. 다이아몬드 휠, 끝 모따기 0.5.`,
    `시험 끼움: 외측 스파를 블록에 끝까지 → 패널을 밀어 틈 0 확인 → 블록 윗면 머리 자리로 M3×${n.Lret} 를 일직선으로 꽂아 인서트에 체결 (드릴 가공 없음).`,
  ] };
}

/* ---- P4 해치 (rev3.8: 넓은 해치 A·B + 구입 토글 걸쇠 2, CR-H1·H2) — 값은 computeDesign fus.hatch (= fus_common hatch_*, LATCH). CAD 가 기준, 이 그림은 개략 ---- */
function drawHatch(G, K) {
  const F = G.fus, h = K.hatch, tF = K.tF;
  if (!h.wide) return drawHatchOld(G, K);
  const plan = { title: 'A. 평면 (위에서) — 해치 A · B · 앞 혀 · 걸쇠', u0: -10, u1: h.x2 + 30, v0: -F.W / 2 - 20, v1: F.W / 2 + 20, pad: { t: 46, b: 70 }, draw: V => {
    const xs = []; for (let x = V.u0; x <= V.u1; x += 3) xs.push(x);
    V.poly(xs.map(x => [x, F.wAt(x)]).concat(xs.slice().reverse().map(x => [x, -F.wAt(x)])), 'pd-lw', true);
    const pan = (a, b) => { const hx = []; for (let x = a; x <= b; x += 3) hx.push(x); hx.push(b); V.poly(hx.map(x => [x, F.wAt(x)]).concat(hx.slice().reverse().map(x => [x, -F.wAt(x)])), 'pd-hatch', true); };
    pan(h.x1, h.cut); pan(h.cut, h.x2);
    V.rect(h.cut, -F.wAt(h.cut) + 4, h.cut + h.abL, F.wAt(h.cut) - 4, 'pd-hid');                       // A 뒤 혀 (B 밑)
    V.rect(h.nose[0], -h.noseY, h.nose[1], h.noseY, 'pd-p2');                                          // A 앞 혀 (기수 지붕 밑)
    V.rect(h.open[0], -F.wAt(h.open[0] + 40) + 6, h.open[1], F.wAt(h.open[1]) - 6, 'pd-hid');           // 열리는 구간
    for (const sg of [-1, 1]) { const w = F.wAt(h.lx); V.rect(h.lx - 9.75, sg > 0 ? w : -w - h.prot, h.lx + 9.75, sg > 0 ? w + h.prot : -w, 'pd-p2'); }
    V.line(V.u0 + 2, 0, V.u1 - 2, 0, 'pd-cl');
    V.dimH(h.x1, h.cut, -F.W / 2, 24, 'A ' + f1(h.cut - h.x1)); V.dimH(h.cut, h.x2, -F.W / 2, 24, 'B ' + f1(h.x2 - h.cut));
    V.dimH(h.x1, h.x2, -F.W / 2, 48, '해치 ' + f1(h.x2 - h.x1));
    V.note(h.nose[1], 0, 20, -24, 'A 앞 혀 → 기수 지붕 밑', 'pd-ts');
    V.note(h.cut + h.abL / 2, F.wAt(h.cut) - 8, 10, -26, 'A 뒤 혀 ' + h.abL + ' → B 밑', 'pd-ts');
    V.note(h.lx, F.wAt(h.lx) + h.prot, 16, 18, '토글 걸쇠 ×2 (x ' + f1(h.lx) + ')', 'pd-ts');
  } };
  const s = fusAt(G, h.lx);
  const sec = { title: 'B. 단면 — x = ' + f1(h.lx) + ' (걸쇠 자리, 개략)', u0: -s.w - 22, u1: s.w + 22, v0: s.zb - 6, v1: s.zt + 10, pad: { t: 46, b: 50 }, draw: V => {
    const pts = rrectPts(0, s.w, s.zt, s.zb, s.rc, 16);
    V.poly(pts, 'pd-lw', true);
    V.poly(pts.filter(p => p[1] >= h.seamZ - 0.01), 'pd-hatch');
    for (const sg of [-1, 1]) {
      V.line(sg * (s.w - 3), h.seamZ, sg * (s.w + 3), h.seamZ, 'pd-cut');
      V.rect(sg > 0 ? s.w : -s.w - h.prot, h.zBody - 8, sg > 0 ? s.w + h.prot : -s.w, h.zBody + 18, 'pd-p2');   // 걸쇠 본체 (동체 쪽)
      V.rect(sg > 0 ? s.w : -s.w - 1.5, h.zKeeper - 4.25, sg > 0 ? s.w + 1.5 : -s.w, h.zKeeper + 4.25, 'pd-p2');  // 걸이판 (해치 B 쪽)
      V.secR(sg * (s.w - h.ledgeW), h.seamZ - h.ledgeT, sg * s.w, h.seamZ);                                   // 둘레 턱
    }
    V.dimV(h.zBody, h.zKeeper, s.w + h.prot + 4, 10, '구멍줄 ' + f1(h.zKeeper - h.zBody));
    V.note(s.w, h.seamZ, 14, -20, '옆 이음선 z ' + h.seamZ, 'pd-ts');
    V.note(-s.w, h.seamZ - h.ledgeT, -14, 20, '둘레 턱 ' + h.ledgeW + '×' + h.ledgeT, 'pd-ts');
  } };
  return sheet('부품 4 · 넓은 해치 A·B + 토글 걸쇠 2 (rev3.8)', [[plan], [sec]], { hMax: 260, sMax: 3.4 });
}
function partHatch(G, K) {
  const F = G.fus, h = K.hatch;
  if (!h.wide) return partHatchOld(G, K);
  const rows = [
    ['해치 범위', 'x ' + h.x1 + ' ~ ' + h.x2 + ' (기수 끝 ~ 날개 앞전 − 25), 옆 이음선 z ' + h.seamZ + ' — 동체 폭 전체를 덮음. 열리는 구간 x ' + h.open[0] + ' ~ ' + h.open[1]],
    ['두 장', 'A x ' + h.x1 + ' ~ ' + h.cut + ' (+ 뒤 혀 ' + h.abL + '), B x ' + h.cut + ' ~ ' + h.x2 + ' — 경계 = 코 분할선 (출력 240 이내). CAD fus_hatch_A / fus_hatch_B, 따로 출력 (칼로 잘라내지 않음)'],
    ['둘레 턱 (동체 쪽)', '턱 ' + h.ledgeW + ' × ' + h.ledgeT + ' + 세움턱 토막 4개/쪽 — 해치가 앉아 <b>겉면과 같은 높이</b>'],
    ['A 앞 혀', '기수 지붕 덧판 밑으로 들어가는 혀 (x ' + h.nose[0] + ' ~ ' + h.nose[1] + ', y ±' + h.noseY + ') — 시편 T10'],
    ['A·B 물림', 'A 뒤끝 혀 ' + h.abL + ' mm 가 B 앞 가장자리 밑으로 → B 가 A 뒤를 누름 (DECISIONS 2026-10-11, 조사 의견 (b))'],
    ['걸쇠', h.product + ' ×2, B 앞쪽 좌우 x ' + f1(h.lx) + '. 본체(동체 옆, 구멍줄 z ' + h.zBody + ') + 걸이판(해치 B 옆, z ' + h.zKeeper + '), 구멍 Ø3.2 → M3×8 + 인서트 4개씩, 겉면 법선으로 곧게. 겉면 돌출 ' + h.prot + ' mm (REQUIREMENTS 13행 예외, CR-H2)'],
    ['열기 · 닫기', '열기: 걸쇠 2 풀기 → B 들기 → A 뒤를 8° 이하로 들어 뒤로 약 6 mm 밀어 앞 혀 빼기. 닫기: A 먼저 → B → 걸쇠 (3단계 3-12)']
  ];
  return { rows, recipe: [
    `해치 형상·턱·혀·걸쇠 보스는 build123d CAD (<code>parts_fus_hatch.py</code>, <code>fus_common.hatch_panels · latch_sites</code>) 가 만듭니다. 이 표는 확인용입니다.`,
    `걸쇠 실물이 오면 구멍 피치(8.5 / 10.5)·잠금 거리 31.1·레버 공간을 재서 다르면 통합 담당에게 알립니다 (시편 T11).`
  ] };
}

/* ---- P4 옛 해치 (rev3.7 이전, 자석) ---- */
function drawHatchOld(G, K) {
  const F = G.fus, h = K.hatch, tF = K.tF;
  const plan = { title: 'A. 평면 (위에서) — 해치 · 자석 · 걸쇠 혀', u0: h.x1 - 30, u1: h.x2 + 30, v0: -F.W / 2 - 12, v1: F.W / 2 + 12, pad: { t: 46, b: 70 }, draw: V => {
    const xs = []; for (let x = V.u0; x <= V.u1; x += 3) xs.push(x);
    V.poly(xs.map(x => [x, F.wAt(x)]).concat(xs.slice().reverse().map(x => [x, -F.wAt(x)])), 'pd-lw', true);
    const hx = []; for (let x = h.x1; x <= h.x2; x += 3) hx.push(x); hx.push(h.x2);
    V.poly(hx.map(x => [x, h.hw(x) + 4]).concat(hx.slice().reverse().map(x => [x, -h.hw(x) - 4])), 'pd-hid', true);
    V.poly(hx.map(x => [x, h.hw(x)]).concat(hx.slice().reverse().map(x => [x, -h.hw(x)])), 'pd-hatch', true);
    for (const sg of [-1, 1]) V.rect(h.x1 - h.tongL, sg * h.tongY - h.tongW / 2, h.x1 + 8, sg * h.tongY + h.tongW / 2, 'pd-p2');
    for (const m of h.mag) { V.rect(m[0] - 6, m[1] - 6, m[0] + 6, m[1] + 6, 'pd-p2'); V.circ(m[0], m[1], 3.1, 'pd-mag'); }
    V.poly(arcPts(h.x2, 0, h.notch / 2, 90, 270, 12), 'pd-o');
    V.rect(h.xm - 2, -h.hw(h.xm) + 3, h.xm + 2, h.hw(h.xm) - 3, 'pd-hid');
    V.line(V.u0 + 2, 0, V.u1 - 2, 0, 'pd-cl');
    V.dimH(h.x1, h.x2, -F.W / 2, 24, '해치 길이 ' + h.len);
    V.dimH(h.x1, h.xm, -F.W / 2, 48, '' + (h.xm - h.x1)); V.dimH(h.xm, h.xr, -F.W / 2, 48, '' + (h.xr - h.xm)); V.dimH(h.xr, h.x2, -F.W / 2, 48, '' + (h.x2 - h.xr));
    V.dimV(-h.hw(h.xm), h.hw(h.xm), h.xm, 18, '평면 폭 ' + f0(2 * h.hw(h.xm)));
    V.dimV(h.mag[0][1], h.mag[1][1], h.xr, -16, f0(h.mag[2][1] * 2), h.xr);
    V.note(h.x1 - h.tongL / 2, h.tongY, -10, -20, '걸쇠 혀 ' + h.tongW + '×' + h.tongL, 'pd-ts');
    V.note(h.x2 - h.notch / 2, 0, 14, -22, '손가락 홈 Ø' + h.notch, 'pd-ts');
    V.note(h.mag[0][0], h.mag[0][1], 18, -14, '자석 Ø6×3', 'pd-ts');
    V.note(h.xm, h.hw(h.xm) - 6, -30, -18, '가로 보강 리브', 'pd-ts');
  } };
  const s = fusAt(G, h.xr), hw = h.hw(h.xr), r = Math.max(0, Math.min(s.rc, s.w, (s.zt - s.zb) / 2));
  const zCut = hw <= s.w - r ? s.zt : (s.zt - r) + Math.sqrt(Math.max(0, r * r - (hw - (s.w - r)) ** 2));
  const sec = { title: 'B. 단면 — x = ' + h.xr + ' (자석 위치)', u0: -s.w - 16, u1: s.w + 16, v0: zCut - 26, v1: s.zt + 10, pad: { t: 46, b: 50 }, draw: V => {
    V.poly(rrectPts(0, s.w, s.zt, s.zb, s.rc, 16).filter(p => p[1] > zCut - 22), 'pd-lw');
    const top = rrectPts(0, s.w, s.zt, s.zb, s.rc, 16).filter(p => p[1] >= zCut - 0.01 && p[1] >= s.zt - r - 1 && Math.abs(p[0]) <= hw + 0.01);
    V.poly(top, 'pd-hatch');
    for (const sg of [-1, 1]) { const y = sg * (hw + 0.3); V.line(y, zCut - 3, y, zCut + 3, 'pd-cut'); V.secR(sg * (hw - 4), zCut - tF - h.lipT, sg * (hw + 4), zCut - tF); const ym = h.mag[2][1] * sg; V.secR(ym - 6, zCut - tF - 4.5, ym + 6, zCut - tF - 0.5); V.circ(ym, zCut - tF - 2.5, 1.6, 'pd-mag'); }
    V.dimH(-hw, hw, zCut, 20, '' + f0(2 * hw));
    V.dimV(zCut, s.zt, s.w, 14, f1(s.zt - zCut));
    V.note(hw - 2, zCut - tF - h.lipT, 12, 18, '립 ' + h.lipW + '×' + h.lipT + ' (4 mm 걸침)', 'pd-ts');
    V.note(0, s.zt, 20, -14, '칼선 0.6 mm 로 잘라낸 해치', 'pd-ts');
  } };
  return sheet('부품 4 · 윗 해치 + 잠금 (앞 혀 2 + 자석 4쌍)', [[plan], [sec]], { hMax: 260, sMax: 3.4 });
}
function partHatchOld(G, K) {
  const F = G.fus, h = K.hatch;
  const rows = [
    ['해치 범위', 'x ' + h.x1 + ' ~ ' + h.x2 + ' (길이 ' + h.len + '), 동체 테두리에서 6 mm 안쪽, 외피 두께 ' + K.tF],
    ['해치 출력', '해치는 따로 출력 (CAD fus_hatch_*), 칼로 잘라내지 않음. 프린터 Z ' + G.segMax + ' 를 넘으면 2조각'],
    ['테두리 턱 (동체 쪽)', '동체 개구부 <b>안쪽</b> 턱 ' + h.lipW + ' 폭 — 셸과 한 몸으로 출력. 해치가 턱에 앉아 <b>겉면과 같은 높이</b> (요구사항: 돌출·단차 없음)'],
    ['앞 걸쇠 혀', h.tongW + '×(' + h.tongL + '+8)×1.6 ×2, y = ±' + f0(h.tongY) + ' — 해치와 한 몸으로 출력, 10 mm 가 동체 앞 턱 아래로 들어감'],
    ['자석', 'Ø6×3 N52 4쌍: (x ' + h.xm + ', y ±' + f0(Math.abs(h.mag[0][1])) + '), (x ' + h.xr + ', y ±' + f0(Math.abs(h.mag[2][1])) + '). 출력 구멍에 압입 (구멍 지름은 시편으로, 보통 Ø6.0~6.1) — 접착 없음. 극성 표시 후 넣기'],
    ['보강', '해치 안쪽 x ' + h.xm + ' 에 가로 리브 4×4 (해치 비틀림 방지)'],
    ['열기', '뒤 손가락 홈 Ø' + h.notch + ' 를 들어 올림 → 뒤로 당겨 혀 빼기']
  ];
  return { rows, recipe: [
    `Fuselage: XY 평면 스케치 — x ${c(h.x1)}~${c(h.x2)} 에서 동체 평면 윤곽을 ${c(6)} 안쪽으로 <b>간격띄우기</b> (뒤 가운데 Ø${c(h.notch)} 반원 홈 추가).`,
    `개구부로 잘라 해치를 별도 바디로 분리 → 동체 쪽에 안쪽 턱, 해치 쪽에 혀를 한 몸으로 붙임.`,
    `자석 구멍은 압입 지름 (시편 결과) 깊이 3.2.`
  ] };
}

/* ---- P5' 구매품 리프트 모터 마운트 (요구사항: 리프트 모터 마운트는 구매품) ---- */
function partMotBought(G, K) {
  const B = G.boom, L = G.lift, m = K.mot, Q = G.parts;
  const pos = m.pos.map(p => `<tr><td>${p.n}</td><td class="l">${p.s}</td><td>${f0(p.x)}</td><td>${f0(p.y)}</td><td class="l">${p.r}</td><td class="l">${p.y > 0 ? '+y (오른쪽)' : '−y (왼쪽)'} 으로 ${m.tilt}°</td></tr>`).join('');
  const rows = [
    ['모터', '사용자 보유 <b>T-MOTOR MN501-S KV360</b> ×4 (6S, 175 g, Ø55.6 × 33.9 mm — <a href="https://store.tmotor.com/product/mn501-s-kv360-motor-navigator-type.html">공식 사양</a>). ' + G.lift.inch + '" 프롭 최대추력 모터당 약 ' + (G.lift.Tmax / 9.81).toFixed(2) + ' kgf (6S 22.2 V, 추정)'],
    ['마운트 고르는 기준', 'Ø' + B.OD + ' 카본 붐용 클램프형 (안지름 ' + B.OD + ' mm), 알루미늄. 모터 바닥 고정 M3 ×4 (동봉 M3×8, 나사 물림 ≤ 5 mm — <a href="https://www.electricwingman.com/t-motor-mn501-s">판매처 표기</a>). <b>바닥 구멍 PCD [확인 필요]</b>: 모터 실측 또는 T-MOTOR 도면으로 확정한 뒤 마운트 구멍 패턴이 맞는 것을 고름'],
    ['위치', '앞 x ' + f0(L.xf) + ' · 뒤 x ' + f0(L.xr) + ' (붐에 마커로 N1·N4 표시), 프롭면 z ' + f1(L.zProp)],
    ['3° 바깥 기울임', '평평한 구매 마운트는 붐 둘레로 ' + m.tilt + '° 돌려서 조이면 모터 축이 바깥쪽으로 기울어짐 (붐이 둥글어서 쐐기 불필요). 각도계 0.1° 로 맞춘 뒤 클램프 조임'],
    ['회전 방지', '구매 마운트의 클램프 나사로 고정. 미끄러지면 클램프 안에 0.3 mm 고무 테이프. 붐에 구멍 뚫기는 구조 담당 결정(감사 6번) 전까지 하지 않음'],
    ['ESC', Q.escLift + ' A (약 ' + m.escL + '×' + m.escW + '), 붐 아래 마운트 옆 (CG 쪽)에 케이블타이 2개 · 배선은 붐 안'],
    ['출력물', '없음 (PLA 모터 마운트는 모터 열·크리프 때문에 쓰지 않음)']
  ];
  return { rows, extra: `<div class="pd-tw"><table><tr><th>모터</th><th class="l">위치</th><th>x</th><th>y</th><th class="l">회전 (위에서)</th><th class="l">기울임</th></tr>${pos}</table></div><p class="pd-note">ArduPilot Quad-X 기본 순서. 기울임은 대각선 모터쌍이 같은 방향 요 모멘트를 내도록 “바깥쪽”입니다.</p>`, recipe: [
    `구매 마운트를 실물로 받은 뒤 클램프 길이·높이를 캘리퍼로 재서 CAD 의 BOUGHT_MOUNT 값과 비교 (다르면 CHANGE_REQUESTS.md 에 기록).`
  ] };
}

/* ---- P6 방화벽 ---- */
function drawFw(G, K) {
  const F = G.fus, P = G.push, f = K.fw, tF = K.tF, s11 = F.st[F.st.length - 1];
  const rear = { title: 'A. 뒤에서 본 방화벽 (y 오른쪽 +)', u0: -s11.w - 16, u1: s11.w + 16, v0: s11.zb - 12, v1: s11.zt + 10, pad: { t: 48, b: 64, r: 120 }, draw: V => {
    V.poly(rrectPts(0, s11.w, s11.zt, s11.zb, s11.rc, 12), 'pd-lw', true);
    V.poly(rrectPts(0, f.w, f.zt, f.zb, f.rc, 12), 'pd-p', true);
    V.circ(0, f.zc, P.motorD / 2, 'pd-hid'); V.circ(0, f.zc, f.dCtr / 2, 'pd-hole'); V.cm(0, f.zc, P.motorD / 2);
    for (const p of f.pat.pts) V.circ(p[0], f.zc + p[1], f.pat.m / 2 + 0.2, 'pd-hole');
    for (const r of f.rods) V.circ(r[0], r[1], 2.1, 'pd-cf');
    for (const sp of f.scr) V.line(sp[0], sp[1], sp[0] - Math.sign(sp[0]) * 6, sp[1], 'pd-boltl');
    if (f.wireOK) V.poly(arcPts(-5, f.wireZ, 4, 90, 270, 8).concat(arcPts(5, f.wireZ, 4, -90, 90, 8)), 'pd-hole', true);
    V.dimH(-f.w, f.w, f.zb, 22, '판 폭 ' + f1(2 * f.w));
    V.dimV(f.zb, f.zt, f.w, 20, '높이 ' + f1(f.zt - f.zb));
    V.dimV(f.zb, f.zc, -f.w, -20, '추력선 ' + f1(f.zc - f.zb));
    V.note(f.pat.pts[0][0], f.zc, 40, -f.hh * V.s * 0.9, f.pat.t, 'pd-ts');
    V.note(f.rods[0][0], f.rods[0][1], 24, 10, '롱저론 Ø4 소켓', 'pd-ts');
    if (f.wireOK) V.note(5, f.wireZ, 30, 14, '모터선 장공 18×8', 'pd-ts');
  } };
  const xs0 = F.L - 40;
  const side = { title: 'B. 측면 단면 (y = 0)', u0: xs0, u1: P.x + 14, v0: s11.zb - 12, v1: s11.zt + 10, pad: { t: 48, b: 64, r: 150 }, draw: V => {
    const xs = []; for (let x = xs0; x <= F.L; x += 2) xs.push(x); xs.push(F.L);
    V.poly(xs.map(x => [x, F.ztAt(x)]), 'pd-o'); V.poly(xs.map(x => [x, F.zbAt(x)]), 'pd-o');
    V.poly(xs.map(x => [x, F.ztAt(x) - tF]), 'pd-hid'); V.poly(xs.map(x => [x, F.zbAt(x) + tF]), 'pd-hid');
    V.secR(f.x0, f.zb, f.x1, f.zt); V.secR(f.x0 - f.lip, f.zt - f.lipT, f.x0, f.zt); V.secR(f.x0 - f.lip, f.zb, f.x0, f.zb + f.lipT);
    V.rect(F.L, f.zc - P.motorD / 2, F.L + f.lMotEst, f.zc + P.motorD / 2, 'pd-mot');
    if (f.spacer > 0) V.rect(F.L + f.lMotEst, f.zc - 6, F.L + f.lMotEst + f.spacer, f.zc + 6, 'pd-p2');
    V.line(P.x, f.zc - P.R * 0.25, P.x, f.zc + P.R * 0.25, 'pd-prop');
    V.line(xs0 + 2, f.zc, P.x + 10, f.zc, 'pd-cl');
    V.line(xs0, f.zc + 1, f.x0, f.zc + 1, 'pd-rod');
    V.dimH(f.x0, f.x1, f.zt, -22, '' + f.t); V.dimH(f.x0 - f.lip, f.x0, f.zt, -44, '턱 ' + f.lip);
    V.dimH(F.L, P.x, f.zb, 22, '모터면→프롭면 ' + f1(f.standoff));
    V.txt(F.L, s11.zb - 6, 'x ' + F.L, { c: 'pd-ts', dy: 8 });
  } };
  return sheet('부품 6 · 푸셔 모터 방화벽 (꼬리콘 끝 S11)', [[rear, side]], { hMax: 320 });
}
function partFw(G, K) {
  const F = G.fus, P = G.push, f = K.fw;
  const rows = [
    ['판', 'S11 단면 (반폭 ' + G.fus.st[11].w + ', z ' + G.fus.st[11].zb + '~' + G.fus.st[11].zt + ', R' + G.fus.st[11].rc + ') 을 ' + f1(K.tF + 0.2) + ' 안쪽으로 오프셋 → 반폭 ' + f1(f.w) + ', z ' + f1(f.zb) + '~' + f1(f.zt) + ', R' + f1(f.rc) + ', 두께 ' + f.t + ', x ' + f0(f.x0) + '~' + f0(f.x1)],
    ['턱', '앞쪽으로 ' + f.lip + ' mm, 벽 ' + f.lipT + ' (꼬리콘 안에 끼움), 옆면 반경방향 M3×' + f.Lrad + ' 4개 (y ±' + f1(f.w) + ', z ' + f.scr.slice(0, 2).map(p => f1(p[1])).join(' / ') + ') — 인서트 보스 Ø8, 구멍 Ø4.2 + 챔퍼 1, 깊이 6.7'],
    ['모터', '추력선 (y 0, z ' + f1(f.zc) + '), 다운·사이드 스러스트 0°. 구매한 알루미늄 마운트(X 마운트 판)를 방화벽에 고정 — 모터·마운트 동봉 나사, 모터 열이 PLA 에 바로 닿지 않게 와셔·간격 확보. 참고 패턴 ' + f.pat.t + ', 중앙 Ø' + f.dCtr],
    ['스탠드오프', '모터면→프롭면 설계 ' + f1(f.standoff) + ' mm. 모터 길이 (' + (P.motorL ? '공식 ' : '추정 ') + f.lMotEst + ') + 프롭 어댑터 (약 8) ' + (f.spacer > 0 ? '가 모자라므로 스페이서 링 ≈ ' + f.spacer + ' mm (실측 후 출력)' : (f.lMotEst + 8 > f.standoff + 1 ? '가 더 길어 프롭면이 약 ' + f0(f.lMotEst + 8 - f.standoff) + ' mm 뒤로 감 → 뒤 리프트 디스크 여유 (검증표 ' + f0(G.clr.rearDiskPusher) + ' mm) 에서 빼서 확인' : '와 거의 같음 — 스페이서 없음'))],
    ['롱저론', 'Ø4 카본봉 소켓 2개 (y ±' + f1(f.w - 6) + ', z ' + f1(f.rods[0][1]) + ', 깊이 15) → 앞쪽 날개 뒤 볼트 너트블록까지 (모터 볼트와 벽 ' + f1(f.rodClear) + ' mm)' + (f.rodFit ? '' : ' <b>⚠ 판이 작아 소켓이 모서리에 걸림 → Ø3 봉</b>') + ' — CAD rev2 (단순 동체 셸)에서 롱저론을 쓰지 않으면 생략'],
    ['배선', f.wireOK ? '모터선 장공 18×8, 중심 z ' + f1(f.wireZ) : '<b>판 높이 부족 → 모터선은 중앙 구멍으로</b>'],
    ['재료 · 출력', f.mat + ' (밝은 색) 벽 3 · 자이로이드 6.8 % (CAD fus_firewall, light), 패드·러그·인서트 보스는 modifier 100 %, 판 면을 베드에 눕혀서 · 추정 ' + f.g + ' g. PLA 는 50~60 °C 부터 물러지므로 첫 지상 시험 뒤 모터 주변 온도 확인']
  ];
  return { rows, recipe: [
    `Fuselage 의 별도 바디: YZ 평면을 x = ${c(F.L)} 로 간격띄우기 → S11 단면 투영 → <b>간격띄우기</b> −${c(K.tF + 0.2, 1)}.`,
    `앞(−x)으로 ${c(f.t)} 돌출 (새 바디 “Firewall”). 같은 윤곽 + 안쪽 ${c(f.lipT)} 이중 윤곽 → 추가로 ${c(f.lip)} 돌출 결합 (턱).`,
    `뒷면 스케치: 모터 패턴 점 (중심 y 0, z ${c(f.zc, 1)}) → <b>구멍</b> Ø${c(f.pat.m + 0.4, 1)}; 중앙 Ø${c(f.dCtr)}; 롱저론 Ø4.2 깊이 15 at y ±${c(f.w - 6, 1)}.`,
    `턱 안쪽 보스 4개 Ø8 (반경방향 깊이 6) → 인서트 구멍 Ø4.2 + 챔퍼 1, 깊이 6.7. 동체 외피에 같은 위치 나사 관통 Ø3.5 + 머리 자리 Ø6.0×3.2 (겉면과 같은 높이).`
  ] };
}

/* ---- P7 서보 ---- */
function drawServo(G, K, q) {
  const tW = K.tW, sp = q.sp, half = q.tAv / 2;
  const isAil = q.k === 'ail';
  const ws = isAil ? wingSec(G, G.wing.ail.ym) : null;
  const vOf = isAil ? (x => ws.mid(x)) : (() => 0);
  const outline = q.outline.map(p => isAil ? [p[0], p[1] + ws.mid(G.wing.xLE + 0.45 * q.ch) - vOf(p[0])] : p);
  const u0 = q.xLE - 8, u1 = q.xLE + q.ch + 12;
  const thickMax = Math.max(...outline.map(p => Math.abs(p[1])));
  const secV = { title: 'A. 단면 (' + (q.k === 'rud' ? '위에서 본 수평 단면, 아래 = 안쪽 면' : '시위방향, 아래 = 아랫면') + ')', u0, u1, v0: -Math.max(thickMax, q.hHorn) - 22, v1: thickMax + 12, pad: { t: 48, b: 64 }, draw: V => {
    const lo = x => -q.thick(x) / 2;
    V.poly(outline.filter(p => p[0] >= u0 - 5), 'pd-lw', true);
    V.rect(q.hinge + 0.5, -q.tH / 2, q.xLE + q.ch, q.tH / 2, 'pd-ctl');
    V.line(q.hinge, -q.tH / 2 - 6, q.hinge, q.tH / 2 + 6, 'pd-cl');
    V.circ(q.xSpar, 0, q.rSpar, 'pd-cf'); if (q.xRod != null) V.circ(q.xRod, 0, q.rRod, 'pd-cf');
    const zb = lo(q.xc); const bx0 = q.xc - sp.L / 2;
    V.rect(bx0, zb + tW + 1.2, bx0 + sp.L, zb + tW + 1.2 + sp.W, 'pd-srv');
    V.rect(q.xc - sp.tab / 2, zb + tW + 1.2 + sp.W * 0.55, q.xc + sp.tab / 2, zb + tW + 1.2 + sp.W * 0.55 + 2.5, 'pd-srv');
    V.rect(q.xc - sp.tab / 2 - 2, zb, q.xc + sp.tab / 2 + 2, zb + 1.2, 'pd-p2');
    const sz = zb + tW + 1.2 + sp.W / 2; V.circ(q.xShaft, sz, 2.5, 'pd-o');
    V.line(q.xShaft, sz, q.xShaft, sz - q.rS, 'pd-arm');
    for (const a of [-q.thS, q.thS]) V.line(q.xShaft, sz, q.xShaft + q.rS * Math.sin(a * D2R), sz - q.rS * Math.cos(a * D2R), 'pd-hid');
    const zArm = sz - q.rS, zH = -q.hHorn;
    V.line(q.hinge, -q.tH / 2, q.hinge, zH, 'pd-arm'); V.line(q.hinge - 3, -q.tH / 2, q.hinge + 5, -q.tH / 2, 'pd-arm');
    V.line(q.xShaft, zArm, q.hinge, zH, 'pd-rodp');
    V.dimH(q.xLE, q.xShaft, zArm, 52, '축 ' + f1(q.xShaft - q.xLE) + ' (LE에서)');
    V.dimH(q.xShaft, q.hinge, zArm, 28, '푸시로드 ' + f1(q.Lp));
    V.dimV(zArm, sz, q.xShaft, -20, '팔 ' + q.rS);
    V.dimV(zH, 0, q.hinge, 18, '혼 ' + fm(q.hHorn, 1));
    V.dimV(zb, zb + 1.2 + tW + sp.W + 0.5, q.xc + sp.tab / 2, 16, '포켓 ' + f1(q.depth));
    V.note(q.xc - sp.L / 4, zb + 1.2 + tW + sp.W, -18, -22, sp.n, 'pd-ts');
    V.note(q.xSpar, q.rSpar, -6, -24, '스파', 'pd-ts');
    V.txt(q.hinge, q.tH / 2 + 8, '힌지 x ' + f1(q.hinge), { c: 'pd-ts' }); if (q.front) V.txt(q.xSpar, -q.tH / 2 - 4, '푸시로드는 외피 밖, 스파 옆으로 지나감', { c: 'pd-ts', dy: 10 });
    if (q.pick.bulge > 0) V.txt(q.xc, zb - 4, '돌출 커버 ' + f1(q.pick.bulge) + ' mm', { c: 'pd-red' });
  } };
  const plan = { title: 'B. 포켓 (' + q.side + '에서 본 모습)', u0: q.xc - sp.tab / 2 - 22, u1: q.hinge + 20, v0: -sp.H / 2 - 22, v1: sp.H / 2 + 22, pad: { t: 48, b: 64 }, draw: V => {
    V.rect(V.u0 + 2, V.v0 + 2, V.u1 - 2, V.v1 - 2, 'pd-lw');
    V.rect(q.hinge, V.v0 + 2, V.u1 - 2, V.v1 - 2, 'pd-ctl');
    V.rect(q.xc - q.pocketX / 2 - 3, -q.pocketS / 2 - 3, q.xc + q.pocketX / 2 + 3, q.pocketS / 2 + 3, 'pd-p2');
    V.rect(q.xc - q.pocketX / 2, -q.pocketS / 2, q.xc + q.pocketX / 2, q.pocketS / 2, 'pd-hid');
    V.rect(q.xc - sp.L / 2, -sp.H / 2, q.xc + sp.L / 2, sp.H / 2, 'pd-hid');
    for (const sx of [-1, 1]) for (const sy of [-1, 1]) V.circ(q.xc + sx * (q.pocketX / 2 + 1), sy * (q.pocketS / 2 + 1), 0.9, 'pd-o');
    const ys = -sp.H / 2 - 1.5; V.rect(q.xShaft - q.slotL / 2, ys - q.slotW / 2, q.xShaft + q.slotL / 2, ys + q.slotW / 2, 'pd-hole');
    V.line(q.xShaft, ys, q.hinge + 6, ys, 'pd-rodp'); V.rect(q.hinge + 2, ys - 1, q.hinge + 14, ys + 1, 'pd-p');
    V.dimH(q.xc - q.pocketX / 2, q.xc + q.pocketX / 2, -q.pocketS / 2, 20, '포켓 ' + q.pocketX);
    V.dimV(-q.pocketS / 2, q.pocketS / 2, q.xc + q.pocketX / 2, 18, '' + q.pocketS);
    V.dimH(q.xShaft - q.slotL / 2, q.xShaft + q.slotL / 2, ys, -26, '팔 슬롯 ' + q.slotL + '×' + q.slotW);
    V.txt(q.xc - q.pocketX / 2 - 6, sp.H / 2 + 12, '↑ ' + (q.span === 'z' ? '핀 위쪽' : '날개끝/오른쪽'), { a: 'start', c: 'pd-ts' });
  } };
  return sheet('부품 7' + ({ ail: 'a', ele: 'b', rud: 'c' })[q.k] + ' · ' + q.name + ' 서보 베이 · 링키지 — ' + q.where, [[secV], [plan]], { hMax: 240, sMax: 5 });
}
function partServo(G, K) {
  const s = K.servo, Q = G.parts;
  const tr = q => `<tr><td class="l">${q.name}</td><td class="l">${q.where}</td><td class="l">${q.sp.n}${q.pick.how !== '표준' ? ' <b>(' + q.pick.how + (q.pick.bulge ? ' ' + f1(q.pick.bulge) + ' mm' : '') + ')</b>' : ''}</td><td>${f1(q.tAv)}</td><td>${fm(q.need, 2)}</td><td>±${q.delta}°</td><td>±${fm(q.thS, 0)}°</td><td>${q.rS}</td><td>${fm(q.hHorn, 1)}</td><td>${f1(q.Lp)} / Ø${q.rod}</td><td>${f0(q.xShaft)}</td><td>${q.pocketX}×${q.pocketS}×${f1(q.depth)}</td></tr>`;
  const extra = `<div class="pd-tw"><table><tr><th class="l">조종면</th><th class="l">위치</th><th class="l">서보</th><th>자리 두께</th><th>필요 토크 kg·cm (×2)</th><th>조종면 각</th><th>서보 회전각</th><th>서보 팔</th><th>혼 높이</th><th>푸시로드 길이 / 강선</th><th>축 x</th><th>포켓 x×폭×깊이</th></tr>${['ail', 'ele', 'rud'].map(k => tr(s[k])).join('')}</table></div>
  <p class="pd-note">링키지: 푸시로드가 시위선과 평행하도록 혼 구멍을 서보 팔 구멍과 같은 높이, 즉 힌지축(시위선) 아래 h 에 둡니다 (보조익 h = ${fm(s.ail.hHorn, 1)}). 그러면 서보 회전각 θ = asin(h · sinδ / r) 가 되고, STM32 펌웨어 출력 한계(ArduPilot 이면 SERVOn_MIN/MAX)로 이 각도만큼만 움직이게 맞춥니다 (θ 가 작을수록 서보 힘이 남음). 무게예산의 서보는 ${Q.servoG} g급입니다. 꼬리처럼 얇은 곳은 두께가 모자라면 슬림 서보로 바꾸고, 슬림도 안 맞으면 표준 서보 + 돌출 커버를 씁니다. 서보 선은 보조익 → 날개 속 → 붐 리브 배선 통로 → 중앙 몸체 안 / 꼬리 → 핀 속 → 붐-핀 조인트 → 붐 속 순서로 지나갑니다.</p>`;
  const rows = [
    ['서보 고정', K.mat.gen + ' 서보 프레임 (서보 동봉 나사) + 덮개 (M3×8 4개 → 인서트, 외피와 같은 높이) — 핫글루·CA 없음'],
    ['팔 자리', '서보는 축이 조종면 길이방향(날개폭/핀 높이)과 평행하게 눕힘, 팔은 덮개의 슬롯으로 나옴'],
    ['보조익 차동', '위 25° / 아래 18° 는 STM32 펌웨어에서 설정 (ArduPilot 이면 FC 설정, 기구는 대칭)'],
    ['힌지', '1 mm 틈 + 45° 경사, 0.1 mm 폴리 힌지 테이프 (위·아래) 또는 출력 핀 힌지 — 접착 힌지(CA) 금지'],
    ['승강타 서보 위치', (G.tail.nElevServo || 1) > 1 ? 'rev3.8: 승강타 반쪽마다 서보 1개, 수평판 R/L 조각 아랫면 칸 (y ±' + (G.tail.ySvE || 154) + ', 봉 바로 뒤). 혼 horn_ele_R/L. 두 서보는 STM32 출력 S9 · S10 (4단계 4-6) — 지상에서 같은 방향·같은 각 맞춤' : '무게예산은 핀 안이지만, 링키지가 곧게 가도록 수평꼬리 중앙 (스파 뒤) 에 둡니다. x 차이 거의 없음 → CG 영향 무시']
  ];
  return { rows, extra, recipe: [
    `각 조종면 컴포넌트에서 ${s.ail.side} 면에 스케치: 포켓 직사각형 (치수표) → 깊이만큼 <b>돌출 잘라내기</b>.`,
    `포켓 가장자리 1.5 mm 턱 (덮개 자리): 포켓보다 3 mm 큰 사각형을 1.2 깊이로 잘라내기.`,
    `덮개는 별도 바디: 턱 윤곽 → 1.2 돌출, 팔 슬롯 (치수표) 잘라내기, 모서리 나사 관통 Ø3.5 + 머리 자리 Ø6.0×3.2 4개 (포켓 쪽은 인서트 보스 Ø8).`,
    `배선 통로 Ø6: 서보 포켓에서 뿌리 쪽으로 (보조익: 날개폭 방향 시위 ${f0(100 * (s.ail.xc - s.ail.xLE) / s.ail.ch)} % 위치, 승강타: 핀 쪽으로, 방향타: 핀 아래 조인트로).`
  ] };
}

/* ---- P8 붐-핀 조인트 · 코너블록 ---- */
function drawFin(G, K) {
  const T = G.tail, B = G.boom, W = G.wing, j = K.fin, X = G.struct;
  const isPi = T.type === 'pi';
  const zTopV = isPi ? T.zStabCL + T.tS / 2 + 10 : T.zFinTop + 10;
  const side = { title: 'A. 측면 (y = ' + W.yb + ' 핀 중심면)', u0: Math.min(j.xLEr, T.xs) - 20, u1: T.xFinTE + 30, v0: B.z - j.Ro - 14, v1: zTopV, pad: { t: 50, b: 70 }, draw: V => {
    V.rect(V.u0 + 2, B.z - B.r, T.xFinTE, B.z + B.r, 'pd-cf');
    V.poly([[j.xLEr, j.zr], [T.xFinTE, j.zr], [T.xFinTE, T.zFinTop], [T.xs, T.zFinTop]], 'pd-lw', true);
    V.rect(T.xFinTE - T.rudC, j.zr, T.xFinTE, T.zFinTop, 'pd-ctl');
    if (isPi) { V.poly(nacaPts(T.tcS, T.ch, T.xs, T.zStabCL), 'pd-lw', true); V.rect(T.xs + T.ch - T.elevC, T.zStabCL - T.tS / 3, T.xs + T.ch, T.zStabCL + T.tS / 3, 'pd-ctl'); }
    V.rect(j.xS0, B.z - j.Ro, j.xS1 + j.cap, B.z + j.Ro, 'pd-p');
    if (j.shoe1 > j.shoe0) V.rect(j.shoe0, B.z, j.shoe1, j.zr, 'pd-p');
    V.rect(j.xSp - j.bossOD / 2, j.zr, j.xSp + j.bossOD / 2, j.zr + j.sockF, 'pd-p');
    V.line(j.xSp, j.zr, j.xSp, j.zSpTop, 'pd-rod');
    if (isPi) { V.poly([[T.xs, j.zElb0], [T.xFinTE - T.rudC - 1, j.zElb0], [T.xFinTE - T.rudC - 1, T.zStabUnder], [T.xs + T.ch - T.elevC - 1, T.zStabUnder], [T.xs + T.ch - T.elevC - 1, T.zStabCL + T.tS / 2], [T.xs, T.zStabCL + T.tS / 2]], 'pd-p2', true); V.circ(j.xSp, T.zStabCL, T.stabRod / 2, 'pd-cf'); }
    V.line(j.xCross, B.z - j.Ro - 3, j.xCross, B.z + j.Ro + 3, 'pd-boltl');
    V.dimH(j.xS0, j.xS1, B.z - j.Ro, 20, '슬리브 ' + j.jointL);
    V.dimH(j.xSp, j.xS1, B.z - j.Ro, 44, f1(j.xS1 - j.xSp));
    V.dimV(j.zr, j.zr + j.sockF, j.xSp - j.bossOD / 2, -16, '소켓 ' + j.sockF);
    V.dimV(j.zr, j.zSpTop, T.xFinTE + j.cap, 20, '핀 스파 ' + j.LfS);
    if (isPi) V.dimV(j.zElb0, T.zStabUnder, T.xs, -16, f1(T.zStabUnder - j.zElb0));
    V.note(j.xCross, B.z + j.Ro, 14, -26, 'M3×' + j.Lcross + ' 관통', 'pd-ts');
    V.note(j.xSp, j.zr + j.sockF, -30, -18, '핀 스파 보스 Ø' + f1(j.bossOD), 'pd-ts');
    if (isPi) V.note(T.xs + 8, T.zStabCL + T.tS / 2, -10, -16, '코너블록', 'pd-ts');
  } };
  const front = { title: 'B. 정면 (x = ' + f1(j.xSp) + ', 뒤에서 본 오른쪽 핀)', u0: W.yb - j.sockS - 30, u1: W.yb + 36, v0: B.z - j.Ro - 14, v1: zTopV, pad: { t: 50, b: 70 }, draw: V => {
    const y = W.yb, tl = j.tLocR / 2;
    V.rect(y - tl, j.zr, y + tl, T.zFinTop, 'pd-lw');
    if (isPi) { V.rect(V.u0 + 2, T.zStabUnder, y + T.tFt / 2, T.zStabUnder + T.tS, 'pd-lw'); V.rect(y - j.sockS, T.zStabUnder, y + T.tFt / 2, T.zStabUnder + T.tS, 'pd-p2'); V.rect(y - T.tFt / 2, j.zElb0, y + T.tFt / 2, T.zStabUnder, 'pd-p2'); V.rect(V.u0 + 2, T.zStabCL - T.stabRod / 2, y, T.zStabCL + T.stabRod / 2, 'pd-cf'); }
    V.circ(y, B.z, B.r, 'pd-cf'); V.poly(arcPts(y, B.z, j.Ro, -20, 200, 24), 'pd-p'); V.rect(y - j.bossOD / 2, j.zr, y + j.bossOD / 2, j.zr + j.sockF, 'pd-p');
    V.rect(y - j.dF / 2, j.zr, y + j.dF / 2, j.zSpTop, 'pd-cf');
    V.dimH(y - j.bossOD / 2, y + j.bossOD / 2, j.zr + j.sockF, -18, 'Ø' + f1(j.bossOD));
    if (isPi) { V.dimH(y - j.sockS, y, T.zStabUnder + T.tS, -22, '스파 소켓 ' + j.sockS); V.dimV(T.zStabUnder, T.zStabUnder + T.tS, y + T.tFt / 2, 16, f1(T.tS)); }
    V.dimV(j.zr - 2, j.zr, y + j.Ro, 14, '2');
    V.note(y + j.dF / 2, (j.zr + j.zSpTop) / 2, 14, 0, tubeTxt(T.finSp), 'pd-ts');
  } };
  return sheet('부품 8 · 붐-핀 조인트블록 ×2 + 수평꼬리 코너블록 ×2', [[side, front]], { hMax: 380 });
}
function partFin(G, K) {
  const T = G.tail, B = G.boom, j = K.fin, isPi = T.type === 'pi';
  const rows = [
    ['붐 슬리브', 'x ' + f0(j.xS0) + ' ~ ' + f0(j.xS1) + ' (길이 ' + j.jointL + ') + 끝막이 ' + j.cap + ', 안지름 Ø' + f1(2 * j.rb) + ', 벽 3, 붐 끝이 막이에 닿을 때까지'],
    ['고정 나사', 'M3×8 2개/쪽, x ' + f1(j.xCross) + ' 부근, 겉면에서 일직선으로 붐 플러그 인서트에 (너트·관통 볼트 없음). 꼬리 비틀림 ' + fm(G.struct.MtBoomTail / 1000, 2) + ' N·m 을 받음 → 나사를 풀면 꼬리가 분리됨'],
    ['받침 (shoe)', j.shoe1 > j.shoe0 ? 'x ' + f1(j.shoe0) + ' ~ ' + f1(j.shoe1) + ', 붐 위 반원 안장 (벽 2), 윗면 평평 z ' + f1(j.zr) + ' = 핀 뿌리면' : '슬리브 위에 바로 핀 뿌리'],
    ['핀 스파 보스', 'x ' + f1(j.xSp) + ', Ø' + f1(j.bossOD) + ' (벽 ' + f1(j.wb) + '), 소켓 Ø' + f1(j.bF) + ' 깊이 ' + j.sockF + ', 핀 안으로 들어감' + (j.bossFit ? '' : ' <b>⚠ 핀 두께 ' + f1(j.tLocR) + ' 부족 → 핀 뿌리 국부 두껍게</b>')],
    ['핀 스파', tubeTxt(T.finSp) + ' × ' + j.LfS + ' ×2 (z ' + f1(j.zr) + ' → ' + f1(j.zSpTop) + ')'],
    isPi ? ['코너블록', K.mat.gen + ' 셸 1.2: 핀 꼭대기 (z ' + f1(j.zElb0) + '~' + f1(T.zStabUnder) + ', 아래에서 핀 스파 소켓 ' + j.sockF + ') + 수평판 끝 (y ' + f0(G.wing.yb - j.sockS) + '~' + f1(G.wing.yb + T.tFt / 2) + ', 수평판 스파 소켓 Ø' + f1(T.stabRod + 0.2) + ' 깊이 ' + j.sockS + ') — 방향타·승강타 앞까지만' + (j.elbFitS ? '' : ' <b>⚠ 수평판 두께 ' + f1(T.tS) + ' 에 소켓벽 1 mm 이하</b>')] : ['수평판 소켓', 'U 꼬리: 수평판이 붐 높이 — 코너블록 대신 조인트블록 안쪽 면에 소켓관 (y ' + f1(G.wing.yb - j.rb - 2 - j.sockS) + '~' + f1(G.wing.yb - j.rb - 2) + ', Ø' + f1(T.stabRod + 0.2) + ' 깊이 ' + j.sockS + ', x ' + f1(j.xSp) + ')'],
    ['수평판 스파', tubeTxt(T.stabSp) + ' × ' + j.LsS + (isPi ? ' (두 핀 중심 사이), 양쪽 코너블록에 ' : ' (두 붐 슬리브 안쪽 면 사이), 양쪽 조인트블록 소켓에 ') + j.sockS + ' 끼움 (접착 없음, 코너블록 나사로 빠짐 방지)'],
    ['설치각', '수평판 0° (기준선과 평행). 코너블록 나사를 조이기 전에 평평한 바닥 위 받침 2개로 시위선 높이를 같게'],
    ['재료 · 출력', '조인트블록 ' + j.matJ + ' (붐 축이 베드와 평행, 티어드롭) ≈ ' + j.gJ + ' g/개 · 코너블록 ' + j.matE + ' ≈ ' + j.gE + ' g/개']
  ];
  return { rows, recipe: [
    `새 컴포넌트 <b>FinJoint_R</b>: YZ 평면 x = ${c(j.xS0)} → 원 Ø${c(2 * j.Ro, 1)} (y ${c(G.wing.yb)}, z ${c(B.z, 1)}) → +x ${c(j.jointL + j.cap)} 돌출. 안쪽 Ø${c(2 * j.rb, 1)} 를 길이 ${c(j.jointL)} 만 잘라내기 (끝막이 남김).`,
    `받침: XZ 평면 (y ${c(G.wing.yb)}) 스케치 x ${c(j.shoe0, 1)}~${c(j.shoe1, 1)}, z ${c(B.z, 1)}~${c(j.zr, 1)} → 대칭 돌출 폭 = 그 위치 핀 두께 → 붐 Ø${c(2 * j.rb, 1)} 로 아래 반원 잘라내기.`,
    `보스: 받침 윗면에 원 Ø${c(j.bossOD, 1)} (x ${c(j.xSp, 1)}) → 위로 ${c(j.sockF)} 결합 → 가운데 Ø${c(j.bF, 1)} 잘라내기 깊이 ${c(j.sockF)}.`,
    `고정 나사 자리: 슬리브 겉면 (x ${c(j.xCross, 1)}) 에 나사 관통 Ø3.5 + 머리 자리 Ø6.0×3.2, 붐 플러그 쪽 인서트 Ø4.2 + 챔퍼 1, 깊이 6.7.`,
    isPi ? `코너블록: Tail 바디에서 핀 꼭대기 z ${c(j.zElb0, 1)} 위 + 수평판 y ${c(G.wing.yb - j.sockS)} 바깥을 <b>바디 분할</b>로 떼어냄 → 셸 1.2 → 소켓관 (핀 Ø${c(j.bossOD, 1)}, 수평판 Ø${c(T.stabRod + 2.2, 1)}) 결합 → 구멍 잘라내기.` : `U 꼬리는 수평판 소켓을 슬리브 옆에 둡니다.`,
    `핀 (PLA 셸) 바디에는 같은 위치에 보스 Ø${c(j.bossOD + 0.4, 1)} 구멍 (깊이 ${c(j.sockF)}) 과 스파 Ø${c(j.dF + 0.3, 1)} 관통.`
  ] };
}

/* ---- P9 랜딩기어 ---- */
function drawGear(G, K) {
  const F = G.fus, g = K.gear, L = G.lift, B = G.boom, tF = K.tF;
  if (g.type !== 'arch') {
    const v = { title: '붐 착륙 다리 (모터 마운트 바로 안쪽 안장 엘보)', u0: -40, u1: 40, v0: -g.h - 20, v1: 20, pad: { t: 50, b: 60 }, draw: V => {
      V.rect(-g.tube.D / 2 - 3, -25, g.tube.D / 2 + 3, 0, 'pd-p'); V.rect(-g.tube.D / 2, -g.h, g.tube.D / 2, -1, 'pd-cf'); V.rect(-15, -g.h - 12, 15, -g.h + 10, 'pd-tpu');
      V.dimV(-g.h, 0, g.tube.D / 2 + 3, 20, '다리 ' + g.h); V.dimH(-15, 15, -g.h - 12, 18, 'PLA 발 Ø' + g.foot); V.dimV(-25, 0, -g.tube.D / 2 - 3, -18, '소켓 ' + g.sock);
    } };
    return sheet('부품 9 · 착륙 다리 ×4', [[v]], { hMax: 380, sMax: 2.2 });
  }
  const a = g.arch[0], s1 = fusAt(G, a.x);
  const legPts = (ar) => { const top = ar.zb - g.tG; return [[-g.track / 2, g.zG], [-g.wTop / 2, top], [g.wTop / 2, top], [g.track / 2, g.zG]]; };
  const front = { title: 'A. 정면 — 앞 아치 x = ' + a.x + ' (뒤 아치 x = ' + g.arch[1].x + ' 는 높이만 다름)', u0: -g.track / 2 - 45, u1: g.track / 2 + 45, v0: g.zG - 22, v1: s1.zt + 8, pad: { t: 50, b: 70 }, draw: V => {
    V.poly(rrectPts(0, s1.w, s1.zt, s1.zb, s1.rc, 12), 'pd-lw', true);
    V.line(V.u0 + 2, g.zG, V.u1 - 2, g.zG, 'pd-gnd');
    V.secR(-g.hp.W / 2, a.zb + tF, g.hp.W / 2, a.zb + tF + g.hp.t);
    const p = legPts(a); V.poly(p, 'pd-gear');
    for (const sg of [-1, 1]) V.rect(sg * g.track / 2 - 10, g.zG, sg * g.track / 2 + 10, g.zG + 12, 'pd-tpu');
    for (const yb of g.boltY) { V.rect(yb - 1.5, a.zb - g.tG - 2, yb + 1.5, a.zb + tF + 6, 'pd-bolt'); V.rect(yb - 2, a.zb + tF, yb + 2, a.zb + tF + 5.7, 'pd-ins'); }
    V.dimH(-g.track / 2, g.track / 2, g.zG, 22, '발 간격 ' + g.track);
    V.dimH(-g.wTop / 2, g.wTop / 2, a.zb, -30, '윗면 ' + g.wTop);
    V.dimV(g.zG, a.zb, -g.track / 2, -18, '높이 ' + f0(a.h));
    V.dimH(-g.hp.W / 2, g.hp.W / 2, s1.zt, -14, '하드포인트 ' + g.hp.W);
    V.note(g.track / 4, (a.zb + g.zG) / 2, 30, -10, '카본판 ' + g.wG + '×' + g.tG, 'pd-ts');
    V.note(g.track / 2, g.zG + 12, -40, -16, 'PLA 발 캡', 'pd-ts');
  } };
  const x0 = g.x1 - 60, x1 = g.x2 + 60;
  const side = { title: 'B. 측면 — 바닥 기울기와 쐐기', u0: x0, u1: x1, v0: g.zG - 16, v1: F.zbAt(g.x1) + 30, pad: { t: 50, b: 70 }, draw: V => {
    const xs = []; for (let x = x0; x <= x1; x += 3) xs.push(x);
    V.poly(xs.map(x => [x, F.zbAt(x)]), 'pd-o'); V.line(x0, g.zG, x1, g.zG, 'pd-gnd');
    for (const ar of g.arch) { V.rect(ar.x - g.wG / 2, g.zG, ar.x + g.wG / 2, ar.zb - g.tG - ar.wedge, 'pd-gearf'); V.secR(ar.x - g.hp.L / 2, ar.zb + tF, ar.x + g.hp.L / 2, ar.zb + tF + g.hp.t); if (ar.wedge > 0) V.poly([[ar.x - 15, ar.zb - g.tG], [ar.x + 15, ar.zb - g.tG], [ar.x + 15, F.zbAt(ar.x + 15)], [ar.x - 15, F.zbAt(ar.x - 15)]], 'pd-p2', true); V.dimV(g.zG, ar.zb, ar.x + g.wG / 2, 16, f0(ar.h)); }
    V.line(G.aero.xCG, g.zG - 10, G.aero.xCG, F.zbAt(G.aero.xCG) + 20, 'pd-cl'); V.txt(G.aero.xCG, F.zbAt(G.aero.xCG) + 24, 'CG ' + G.aero.xCG, { c: 'pd-ts' });
    V.dimH(g.x1, g.x2, g.zG, 22, '아치 간격 ' + (g.x2 - g.x1));
    g.arch.forEach(ar => { if (ar.wedge > 0) V.note(ar.x - 15, F.zbAt(ar.x - 15), -16, 22, '쐐기 ' + f1(Math.abs(ar.slope)) + '° (최대 ' + ar.wedge + ' mm)', 'pd-ts'); });
  } };
  return sheet('부품 9 · 랜딩기어 아치 ×2 + 동체 하드포인트', [[front, side]], { hMax: 300 });
}
function partGear(G, K) {
  const g = K.gear, X = G.struct;
  if (g.type !== 'arch') return { rows: [['다리', tubeTxt(g.tube) + ' 롤랩 × ' + g.h + ' ×4, 붐 x ' + g.x.join(' / ') + ' 의 PLA 안장 엘보 소켓 Ø' + f1(g.tube.D + 0.2) + ' 깊이 ' + g.sock + ' (M3×12 홈 조임)'], ['엘보', '두 반쪽 안장 클램프 길이 ' + g.clampL + ', 아래 반쪽 카운터보어 → 위 반쪽 인서트 M3×20 ×4, 아래 반쪽 PLA 핀 Ø3.2 → 붐 아래 벽 Ø3.5 구멍 (회전 방지)'], ['발', 'PLA Ø' + g.foot + ' × ' + g.footT + ' + 소켓 깊이 ' + g.footSock + ' (M3×12 홈 조임)'], ...(g.fair ? [['덮개', 'gear_fair_* ×4: 눈물방울 두께 ' + g.fairT + ' × 시위 ' + g.fairC + ' (t/c 0.33), 길이 약 155, 관 구멍 Ø' + f1(g.tube.D + 0.4) + ', 나사 없음 — 엘보 ↔ 발 사이에 갇히고 양 끝 뒤쪽 홈 ↔ 엘보 · 발 꼬리 키 (회전 방지), 벽 1줄 약 17 g']] : []), ['지지 사각형', (g.x[1] - g.x[0]) + ' × ' + (2 * g.y) + ' mm, 땅 z ' + g.zG]], recipe: [`붐 x ${g.x.join(' / ')} 에 길이 ${c(g.clampL)} 두 반쪽 안장 클램프 (붐 홈 = 붐 실측 + 0.2, 분할 틈 1.0).`, `아래 반쪽 밑에 소켓 보스 R12.5 → 소켓 Ø${c(g.tube.D + 0.2, 1)} 깊이 ${c(g.sock)}, 바깥쪽 세로 홈 1.2 + 귀 + M3×12.`, `발 (PLA): 원판 Ø${c(g.foot)} × ${c(g.footT)} + 소켓 ${c(g.footSock)}, 같은 홈 조임.`] };
  const rows = [
    ['아치 (카본판)', g.wG + ' × ' + g.tG + ' mm 판, 앞 아치 x ' + g.arch[0].x + ' 높이 ' + f0(g.arch[0].h) + ' / 뒤 x ' + g.arch[1].x + ' 높이 ' + f0(g.arch[1].h) + ', 윗면 평평 ' + g.wTop + ', 발 간격 ' + g.track + ', 굽힘 R ' + g.Rb + ', 펼친 길이 ≈ ' + g.arch.map(a => a.L).join(' / ')],
    ['볼트', 'M3 ×' + X.nBoltGear + '/아치, y = ' + g.boltY.map(f0).join(', ') + ' (길이 ' + g.arch.map(a => a.Lb).join(' / ') + '), 아래에서 체결'],
    ['하드포인트', K.mat.gen + ' ' + g.hp.L + '×' + g.hp.W + '×' + g.hp.t + ' 동체 바닥 셸과 한 몸으로 출력, 인서트 M3 (Ø4.2 + 챔퍼 1, 깊이 6.7) — 극한 발하중 ' + f0(X.FfootU) + ' N'],
    ['쐐기', g.arch.map(a => 'x ' + a.x + ': 바닥 기울기 ' + f1(a.slope) + '° → ' + (a.wedge ? '쐐기 최대 ' + a.wedge + ' mm' : '쐐기 없음')).join(' · ') + ' (아치를 수직으로)'],
    ['발', 'PLA 캡 20×12, 판 끝에 끼우고 M3×12 로 고정 (접착 없음)'],
    ['카본판 대안', '없으면 ' + K.mat.hi + ' 출력 판 (두께 ×2.2, 무게 증가)']
  ];
  return { rows, recipe: [
    `YZ 평면 x = ${c(g.x1)} 간격띄우기 → 스케치 선: (±${c(g.wTop / 2)}, ${c(g.arch[0].zb - g.tG, 1)}) 수평 → (±${c(g.track / 2)}, ${c(g.zG)}) 로 내려감, 꺾임 모깎기 R${c(g.Rb)}.`,
    `<b>스윕</b>(또는 두께 ${c(g.tG)} 로 <b>판금 플랜지</b>) 폭 ${c(g.wG)} (x 방향 대칭).`,
    `하드포인트: 동체 바닥 안쪽 면에 ${c(g.hp.L)}×${c(g.hp.W)} 사각형 → 위로 ${c(g.hp.t)} 돌출 (셸과 결합) → 인서트 구멍 Ø4.2 + 챔퍼 1, 깊이 6.7.`,
    `뒤 아치 x = ${c(g.x2)} 반복 (높이 ${c(g.arch[1].h, 0)}).`
  ] };
}

/* ---- P10 배터리 트레이 ---- */
function drawBat(G, K) {
  const F = G.fus, b = K.bat, tF = K.tF;
  const plan = { title: 'A. 평면 (위에서) — 트레이 · 스트랩 슬롯 · CG 눈금', u0: b.x1 - 30, u1: b.x2 + 30, v0: -F.W / 2 - 12, v1: F.W / 2 + 12, pad: { t: 46, b: 70 }, draw: V => {
    const xs = []; for (let x = V.u0; x <= V.u1; x += 3) xs.push(Math.max(0.5, x));
    V.poly(xs.map(x => [x, F.wAt(x)]).concat(xs.slice().reverse().map(x => [x, -F.wAt(x)])), 'pd-lw', true);
    V.poly(b.outline.concat(b.outline.slice().reverse().map(p => [p[0], -p[1]])), 'pd-p', true);
    V.rect(b.xB - b.len / 2, -b.bw / 2, b.xB + b.len / 2, b.bw / 2, 'pd-bat');
    for (const xs2 of b.slots) for (const sg of [-1, 1]) V.rect(xs2 - 11, sg * (b.bw / 2 + 3), xs2 + 11, sg * (b.bw / 2 + 6), 'pd-hole');
    for (let d = -G.fus.cgRange; d <= G.fus.cgRange; d += 10) { const x = b.xB + d; if (x < b.x1 || x > b.x2) continue; V.line(x, b.bw / 2 + 8, x, b.bw / 2 + (d % 20 === 0 ? 14 : 11), 'pd-o'); if (d % 20 === 0) V.txt(x, b.bw / 2 + 19, (d > 0 ? '+' : '') + d, { c: 'pd-ts' }); }
    V.dimH(b.x1, b.x2, -F.W / 2, 22, '트레이 ' + (b.x2 - b.x1));
    V.dimH(b.xB - b.len / 2, b.xB + b.len / 2, -b.bw / 2, 48, '배터리 ≈ ' + f0(b.len));
    V.dimV(-b.minHalf, b.minHalf, b.xNarrow, -18, '최소 ' + f0(2 * b.minHalf));
    V.note(b.xB, 0, 18, -18, '배터리 중심 x ' + f0(b.xB) + ' (CG 맞음)', 'pd-ts');
  } };
  const s = fusAt(G, b.xB);
  const sec = { title: 'B. 단면 — x = ' + f0(b.xB), u0: -s.w - 14, u1: s.w + 14, v0: s.zb - 6, v1: s.zt + 8, pad: { t: 46, b: 60 }, draw: V => {
    V.poly(rrectPts(0, s.w, s.zt, s.zb, s.rc, 12), 'pd-lw', true); V.poly(rrectPts(0, s.w - tF, s.zt - tF, s.zb + tF, Math.max(0, s.rc - tF), 12), 'pd-hid', true);
    const h = b.atB; V.secR(-h, b.z1, h, b.z1 + b.t);
    for (const sg of [-1, 1]) V.sec([[sg * h, b.z1], [sg * (h - b.rail.a), b.z1], [sg * (h - b.rail.a), b.z1 - b.rail.t], [sg * (h + 0.5), b.z1 - b.rail.t], [sg * (h + 0.5), b.z1 + b.rail.a - b.rail.t]]);
    V.rect(-b.bw / 2, b.z1 + b.t + 1, b.bw / 2, b.z1 + b.t + 1 + b.bh, 'pd-bat');
    V.poly([[-b.bw / 2 - 1, b.z1], [-b.bw / 2 - 1, b.z1 + b.t + b.bh + 2], [b.bw / 2 + 1, b.z1 + b.t + b.bh + 2], [b.bw / 2 + 1, b.z1]], 'pd-strap');
    V.dimH(-b.bw / 2, b.bw / 2, b.z1 + b.t + 1 + b.bh, -20, '' + b.bw);
    V.dimV(b.z1 + b.t + 1, b.z1 + b.t + 1 + b.bh, b.bw / 2, 16, '' + b.bh);
    V.dimV(s.zb, b.z1, -h, -18, '바닥 z ' + f0(b.z1));
    V.note(h - 3, b.z1 - 1, 14, 18, 'L 레일 ' + b.rail.a + '×' + b.rail.a + '×' + b.rail.t, 'pd-ts');
  } };
  return sheet('부품 10 · 배터리 트레이 + 레일', [[plan], [sec]], { hMax: 240 });
}
function partBat(G, K) {
  const b = K.bat, Q = G.parts;
  const rows = [
    ['배터리 (무게예산)', Q.cells + 'S ' + Q.mAh + ' mAh ≈ ' + f0(Q.mBat) + ' g, 추정 ' + f0(b.len) + ' × ' + b.bw + ' × ' + b.bh + ' (실물로 확인)'],
    ['트레이', K.mat.gen + ' ' + b.t + ' mm, x ' + b.x1 + ' ~ ' + b.x2 + ', 윗면 z ' + f0(b.z1 + b.t) + ', 폭은 동체 안쪽 −1 (최소 ' + f0(2 * b.minHalf) + ' at x ' + f0(b.xNarrow) + '), 경량 구멍 40 %'],
    ['레일', 'L 앵글 ' + b.rail.a + '×' + b.rail.a + '×' + b.rail.t + ' ×2 — CAD rev2 는 배터리 바닥을 동체 셸 바닥과 한 몸으로 출력 (따로 붙이는 레일 없음)'],
    ['고정', '벨크로 패드 + 스트랩 20×' + b.strapL + ' ×2, 슬롯 22×3 at x ' + b.slots.map(f0).join(', ')],
    ['CG 맞춤', '배터리 중심 x ' + f0(b.xB) + ' 에서 CG ' + G.aero.xCG + ' (30 % MAC). 트레이 눈금 ±' + G.fus.cgRange + ' (10 mm 간격) 으로 밀어 맞춤'],
    ['맞음 검사', (b.fitW ? '폭 OK' : '<b>⚠ 폭 부족 (' + f0(2 * b.atB) + ' < ' + (b.bw + 2) + ')</b>') + ' · ' + (b.fitH ? '높이 OK (여유 ' + f0(b.hAvail - b.bh) + ')' : '<b>⚠ 높이 부족</b>')],
    ['재료 · 출력', K.mat.gen + ', 평평하게, 추정 ' + b.g + ' g']
  ];
  return { rows, recipe: [
    `Fuselage: XY 평면을 z = ${c(b.z1)} 로 간격띄우기 → 그 높이 동체 안쪽 단면을 <b>교차</b>로 투영, x ${c(b.x1)}~${c(b.x2)} 로 자르고 −1 간격띄우기.`,
    `위로 ${c(b.t)} 돌출 (새 바디 “BatteryTray”). 슬롯 22×3 (치수표) · 경량 구멍 (Ø20 육각 배열, 테두리 6 남김) 잘라내기.`,
    `레일: 트레이 가장자리 아래에 L 단면 스케치 → x 방향 ${c(b.x2 - b.x1)} 돌출.`,
    `눈금: 트레이 윗면에 0.4 깊이 홈 10 mm 간격 (배터리 중심 x ${c(b.xB, 0)} = 0).`
  ] };
}

/* ---- P11 FC · GPS ---- */
function drawFc(G, K) {
  const F = G.fus, f = K.fc, W = G.wing, w0 = wingSec(G, 0), tF = K.tF;
  const plan = { title: 'A. FC 선반 (위에서)', u0: f.x1 - 20, u1: f.x2 + 20, v0: -f.half - 14, v1: f.half + 14, pad: { t: 46, b: 64 }, draw: V => {
    V.rect(f.x1, -f.half, f.x2, f.half, 'pd-p');
    V.rect(f.xm - f.board.L / 2, -f.board.W / 2, f.xm + f.board.L / 2, f.board.W / 2, 'pd-hid');
    for (const sx of [-1, 1]) for (const sy of [-1, 1]) { V.circ(f.xm + sx * 15.25, sy * 15.25, 1.7, 'pd-hole'); V.circ(f.xm + sx * 10, sy * 10, 1.1, 'pd-hole'); }
    V.rect(f.x1 + 4, -f.half + 4, f.x1 + 10, -f.half + 18, 'pd-hole'); V.rect(f.x2 - 10, f.half - 18, f.x2 - 4, f.half - 4, 'pd-hole');
    V.arrow(f.xm + 8, 0, -40, 0, '앞');
    V.dimH(f.x1, f.x2, -f.half, 22, '' + (f.x2 - f.x1)); V.dimV(-f.half, f.half, f.x2, 18, f0(2 * f.half));
    V.dimH(f.xm - 15.25, f.xm + 15.25, f.half, -18, '30.5'); V.note(f.xm + 10, 10, 30, -18, '20×20 (M2)', 'pd-ts');
  } };
  const u0 = f.gx - 80, u1 = f.gx + 50;
  const gps = { title: 'B. GPS 마스트 (y = 0 측면)', u0, u1, v0: F.zSad - 10, v1: f.zGps + 14, pad: { t: 46, b: 64 }, draw: V => {
    V.poly(w0.pts.filter(p => p[0] > u0 && p[0] < u1), 'pd-lwl'); V.rect(u0 + 2, F.zSad - 6, u1 - 2, F.zSad, 'pd-lw');
    V.rect(f.gx - 12, f.zWing, f.gx + 12, f.zWing + f.base, 'pd-p');
    V.rect(f.gx - 3, f.zWing + f.base - 6, f.gx + 3, f.zGps - f.plate, 'pd-cf');
    V.rect(f.gx - f.gpsPlate / 2, f.zGps - f.plate, f.gx + f.gpsPlate / 2, f.zGps, 'pd-p');
    V.rect(f.gx - 12, f.zGps, f.gx + 12, f.zGps + 8, 'pd-el');
    V.dimV(f.zWing + f.base, f.zGps - f.plate, f.gx + f.gpsPlate / 2, 16, '마스트 ' + f.mast);
    V.dimV(F.zSad, f.zGps, u0 + 6, -10, '새들 위 ' + F.comp.gps.h);
    V.dimH(f.gx - f.gpsPlate / 2, f.gx + f.gpsPlate / 2, f.zGps, -20, '' + f.gpsPlate);
    V.note(f.gx - 12, f.zWing + 1.5, -24, 14, '받침 Ø24×' + f.base, 'pd-ts');
    V.txt(f.gx, F.zSad - 3, 'x ' + f.gx, { c: 'pd-ts', dy: 14 });
  } };
  const s = fusAt(G, f.xm);
  const sec = { title: 'C. FC 단면 x = ' + f0(f.xm), u0: -s.w - 10, u1: s.w + 10, v0: s.zb + 30, v1: s.zt + 6, pad: { t: 46, b: 54 }, draw: V => {
    V.poly(rrectPts(0, s.w, s.zt, s.zb, s.rc, 12).filter(p => p[1] > s.zb + 30), 'pd-lw');
    V.secR(-f.half, f.z1, f.half, f.z1 + f.t);
    for (const sg of [-1, 1]) V.secR(sg * f.half, f.z1 - 6, sg * (f.half - 6), f.z1);
    V.rect(-f.board.W / 2, f.z1 + f.t + 6, f.board.W / 2, f.z1 + f.t + 7.6, 'pd-el');
    for (const sg of [-1, 1]) V.rect(sg * 15.25 - 2, f.z1 + f.t, sg * 15.25 + 2, f.z1 + f.t + 6, 'pd-tpu');
    V.dimV(f.z1, f.z1 + f.t, f.half, 14, '' + f.t); V.note(15.25, f.z1 + f.t + 3, 18, -16, '방진 그로밋', 'pd-ts');
  } };
  void gps;   /* 요구사항: 겉면 돌출 없음 → GPS 마스트 그림 생략 (GPS 는 해치 아래 동체 안) */
  return sheet('부품 11 · FC 선반 (GPS 는 해치 아래 동체 안)', [[plan, sec]], { hMax: 260 });
}
function partFc(G, K) {
  const f = K.fc, F = G.fus;
  const rows = [
    ...(G.fus.comp.mcu ? [['rev3.8 (CR-E1)', '<b>FC 선반은 쓰지 않습니다.</b> STM32 보드(' + (G.fus.comp.mcu.name || 'Matek H743-WING V3') + ')는 해치 밑 왼쪽 벽 x ' + G.fus.comp.mcu.x1 + '~' + G.fus.comp.mcu.x2 + ' 받침(fus_mcu_mount), 폰 S24 는 오른쪽 벽 x ' + (G.fus.comp.phone || {}).x1 + '~' + (G.fus.comp.phone || {}).x2 + ' 홀스터(fus_phone_holster) — 둘 다 동체 담당 CAD. 아래 줄은 옛 FC 선반 참고']] : []),
    ['FC 선반', K.mat.gen + ' ' + f.t + ' mm, x ' + f.x1 + ' ~ ' + f.x2 + ', 윗면 z ' + f0(f.z1 + f.t) + ', 폭 ' + f0(2 * f.half) + ', 셸 안쪽 인서트 보스에 M3×8 로 고정 (접착 없음)'],
    ['FC 구멍', '30.5×30.5 (M3) + 20×20 (M2) 둘 다 — 쓰는 FC 에 맞춰 사용, 고무 그로밋 + 나일론 스탠드오프 6 mm, 화살표 앞으로' + (f.fitB ? '' : ' <b>⚠ 54×36 보드 들어가지 않음</b>')],
    ['배선 구멍', '선반 대각 모서리 6×14 2개 (서보·ESC 신호선)'],
    ['GPS', '<b>요구사항: 겉면 돌출 없음</b> → 마스트 대신 해치 바로 아래 동체 안 (x ≈ ' + f.gx + ', y 0) 에 GPS 판을 M3×8 로 고정. PLA 해치는 GPS 신호를 막지 않음. 전원선·ESC 에서 10 cm 이상'],
    ['GPS 선', '동체 안에서 바로 FC 로. 나침반 화살표 앞으로, 전원선에서 10 cm 이상']
  ];
  return { rows, recipe: [
    `XY 평면 z = ${c(f.z1)} 간격띄우기 → 사각형 x ${c(f.x1)}~${c(f.x2)}, y ±${c(f.half, 1)} → ${c(f.t)} 위로 돌출 → 구멍 패턴 (중심 x ${c(f.xm, 0)}).`,
    `GPS: Wing 바디 윗면 점 (x ${c(f.gx)}, y 0) 에 받침 원 Ø24 → ${c(f.base)} 돌출, 가운데 Ø6.2 깊이 6 (튜브 소켓), Ø3 선 구멍 관통.`,
    `GPS 판: 평면 z = ${c(f.zGps - f.plate, 1)} 에 ${c(f.gpsPlate)} 정사각형 → ${c(f.plate)} 돌출, 아래 튜브 소켓 보스 Ø10×6.`
  ] };
}

/* =====================================================================
   하드웨어 합계 · 렌더
   ===================================================================== */
function bom(K) {
  const m = {}; K.hw.forEach(h => { const k = h.n; if (!m[k]) m[k] = { n: k, q: 0, w: [] }; m[k].q += h.q; if (!m[k].w.includes(h.where)) m[k].w.push(h.where); });
  return Object.values(m).sort((a, b) => a.n.localeCompare(b.n, 'ko'));
}
const CSS = `<style>
.pd{font-size:14.5px}
.pd .pd-dwg{width:100%;height:auto;display:block;background:#fff;border:1px solid #d7dce4;border-radius:8px;margin:10px auto 6px}
.pd-dwg text{font-family:"Malgun Gothic","Apple SD Gothic Neo","Noto Sans KR",sans-serif}
.pd-o{fill:none;stroke:#111827;stroke-width:1.5}
.pd-p{fill:#fde68a;stroke:#92400e;stroke-width:1.5}
.pd-p2{fill:#bae6fd;stroke:#0369a1;stroke-width:1.3}
.pd-lw{fill:#f1f5f9;stroke:#64748b;stroke-width:1.1}
.pd-lwl{fill:none;stroke:#94a3b8;stroke-width:1.1;stroke-dasharray:6 3}
.pd-cf{fill:#4b5563;stroke:#111827;stroke-width:1}
.pd-cfh{fill:none;stroke:#4b5563;stroke-width:1.2;stroke-dasharray:8 3}
.pd-hole{fill:#fff;stroke:#111827;stroke-width:1.1}
.pd-void{fill:#fff;stroke:#9ca3af;stroke-width:.7}
.pd-hid{fill:none;stroke:#6b7280;stroke-width:1;stroke-dasharray:5 3}
.pd-cl{fill:none;stroke:#64748b;stroke-width:.8;stroke-dasharray:14 3 2 3}
.pd-sec{stroke:#92400e;stroke-width:1.3}
.pd-bolt{fill:#cbd5e1;stroke:#334155;stroke-width:.9}
.pd-boltl{fill:none;stroke:#334155;stroke-width:3;stroke-linecap:round;opacity:.8}
.pd-ins{fill:#facc15;stroke:#854d0e;stroke-width:.8}
.pd-mag{fill:#fca5a5;stroke:#991b1b;stroke-width:1}
.pd-cut{fill:none;stroke:#dc2626;stroke-width:1.3;stroke-dasharray:10 3 2 3}
.pd-hatch{fill:none;stroke:#0369a1;stroke-width:3}
.pd-srv{fill:#bfdbfe;stroke:#1e3a8a;stroke-width:1.2}
.pd-ctl{fill:#93c5fd;stroke:#1e40af;stroke-width:1.1}
.pd-arm{fill:none;stroke:#1e3a8a;stroke-width:3;stroke-linecap:round}
.pd-rodp{fill:none;stroke:#7c2d12;stroke-width:2}
.pd-rod{fill:none;stroke:#374151;stroke-width:3}
.pd-mot{fill:#d1d5db;stroke:#111827;stroke-width:1.1}
.pd-prop{fill:none;stroke:#ea580c;stroke-width:3}
.pd-el{fill:#fecaca;stroke:#b91c1c;stroke-width:1.1}
.pd-bat{fill:#dcfce7;stroke:#15803d;stroke-width:1.4}
.pd-strap{fill:none;stroke:#7c3aed;stroke-width:2;stroke-dasharray:4 2}
.pd-tpu{fill:#bbf7d0;stroke:#15803d;stroke-width:1.1}
.pd-gear{fill:none;stroke:#111827;stroke-width:4;stroke-linejoin:round}
.pd-gearf{fill:#374151;stroke:#111827}
.pd-gnd{fill:none;stroke:#64748b;stroke-width:1.5;stroke-dasharray:2 3}
.pd-wire{fill:none;stroke:#7c3aed;stroke-width:1.6}
.pd-wireh{fill:#ede9fe;stroke:#7c3aed;stroke-width:1.1;stroke-dasharray:4 2}
.pd-de{fill:none;stroke:#d97706;stroke-width:.7}
.pd-dl{fill:none;stroke:#b45309;stroke-width:.9}
.pd-da{fill:#b45309}
.pd-dt{fill:#92400e;font-size:12.5px;font-weight:700;paint-order:stroke;stroke:#fff;stroke-width:4px;stroke-linejoin:round}
.pd-t{fill:#111827;font-size:12.5px;paint-order:stroke;stroke:#fff;stroke-width:3.5px;stroke-linejoin:round}
.pd-ts{fill:#1f2937;font-size:11.5px;paint-order:stroke;stroke:#fff;stroke-width:3.5px;stroke-linejoin:round}
.pd-red{fill:#b91c1c;font-size:12px;font-weight:700;paint-order:stroke;stroke:#fff;stroke-width:3.5px}
.pd-vt{fill:#1e3a8a;font-size:13.5px;font-weight:700}
.pd-st{fill:#0f172a;font-size:15.5px;font-weight:700}
.pd-ld{fill:none;stroke:#334155;stroke-width:.8}
.pd-arw{stroke:#0f766e;stroke-width:1.6}
.pd-ax{fill:#0f766e;font-size:12px;font-weight:700}
.pd-part{border:1px solid #d7dce4;border-radius:12px;padding:12px 16px;margin:16px 0;background:#fcfdff}
.pd-part h3{margin:4px 0 6px;font-size:18px;color:#1e3a8a}
.pd-badges{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0 8px}
.pd-badges span{background:#eef2ff;border:1px solid #c7d2fe;border-radius:12px;padding:1px 10px;font-size:12.5px;color:#3730a3}
.pd-tw{overflow-x:auto}
.pd table{border-collapse:collapse;width:100%;font-size:13.5px;margin:6px 0 10px}
.pd th,.pd td{border:1px solid #d7dce4;padding:4px 7px;text-align:right;vertical-align:top}
.pd th{background:#eef2f7;text-align:center}
.pd td.l,.pd th.l{text-align:left}
.pd td.k{text-align:left;white-space:nowrap;font-weight:700;background:#f8fafc;width:150px}
.pd code{font-family:Consolas,"D2Coding",monospace;background:#f1f5f9;padding:0 4px;border-radius:4px;font-size:13px}
.pd ol.pd-rc>li{margin:0 0 6px}
.pd details>summary{cursor:pointer;font-weight:700;color:#1d4ed8;margin:6px 0}
.pd .pd-note{color:#4b5563;font-size:13.5px}
.pd ul.pd-ck{list-style:none;padding-left:4px;margin:6px 0}
.pd ul.pd-ck li:before{content:"☐ ";color:#15803d;font-weight:700}
.pd .pd-legend{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:12.5px;margin:6px 0}
.pd .pd-legend i{display:inline-block;width:22px;height:11px;margin-right:5px;vertical-align:middle;border:1px solid #555}
.pd .pd-idx{columns:2 300px;font-size:14px}
.pd .pd-warn{border:1px solid #fcd34d;background:#fffbeb;border-radius:10px;padding:8px 14px;margin:8px 0;font-size:14px}
</style>`;

function card(id, title, badges, svg, info, checks) {
  const rows = info.rows.map(r => `<tr><td class="k">${r[0]}</td><td class="l">${r[1]}</td></tr>`).join('');
  return `<div class="pd-part" id="${id}"><h3>${title}</h3><div class="pd-badges">${badges.map(b => `<span>${b}</span>`).join('')}</div>${svg}
<div class="pd-tw"><table>${rows}</table></div>${info.extra || ''}
<details><summary>모델링 메모 (참고 — 실제 형상은 cad/ build123d 코드가 기준)</summary><ol class="pd-rc">${info.recipe.map(s => `<li>${s}</li>`).join('')}</ol></details>
<details><summary>출력 후 확인 체크리스트</summary><ul class="pd-ck">${checks.map(s => `<li>${s}</li>`).join('')}</ul></details></div>`;
}

function render_parts(G, inputs) {
  const K = partsDerive(G);
  const W = G.wing, B = G.boom, T = G.tail, F = G.fus, n = K.node, X = G.struct;
  const legend = `<div class="pd-legend"><span><i style="background:#fde68a;border-color:#92400e"></i>이 부품 (출력)</span><span><i style="background:#bae6fd"></i>딸린 출력물 (캡·덮개·쐐기)</span><span><i style="background:#f1f5f9"></i>주변 기체 (PLA 셸)</span><span><i style="background:#4b5563"></i>카본 (스파·붐)</span><span><i style="background:repeating-linear-gradient(45deg,#fde68a 0 3px,#b45309 3px 4px)"></i>단면 (잘린 면)</span><span><i style="background:#cbd5e1"></i>볼트</span><span><i style="background:#facc15"></i>열압입 인서트</span><span><i style="background:#ede9fe;border-style:dashed"></i>배선 통로</span><span><i style="background:#fff;border:1px dashed #6b7280"></i>숨은 선</span><span><i style="background:#fff;border:1px dashed #dc2626"></i>분할면</span></div>`;
  const list = [
    ['pd-p1', '1. 붐 리브 (노드블록) ×2'], ['pd-p2', '2. 날개 중앙↔외측 접합 · 스파 길이'], ['pd-p3', '3. (없어짐) 동체 새들 + 날개 볼트 → 중앙 몸체'], ['pd-p4', '4. 윗 해치 + 잠금'],
    ['pd-p5', '5. 리프트 모터 마운트 ×4 (구매품, 3° 기울임)'], ['pd-p6', '6. 푸셔 방화벽'], ['pd-p7', '7. 서보 베이 (보조익 · 승강타 · 방향타) + 링키지'],
    ['pd-p8', '8. 붐-핀 조인트 + 수평꼬리 코너블록'], ['pd-p9', '9. 랜딩기어 ' + (K.gear.type === 'arch' ? '아치 + 하드포인트' : '다리')], ['pd-p10', '10. 배터리 트레이'], ['pd-p11', G.fus.comp.mcu ? '11. (rev3.8 비움) FC 선반 · GPS' : '11. FC 선반 · GPS (동체 안)']
  ];
  let h = CSS + `<div class="pd">`;
  h += `<p class="pd-note">날개폭 b = <b>${W.b}</b> mm, VTOL 무게 ${G.I.mVtol} kg 기준으로 모든 치수가 자동 계산됩니다. 좌표는 본문과 같습니다 (x = 코 끝 0, 뒤쪽 +; y = 오른쪽 +; z = 위 +). 그림 속 “x 590” 같은 값은 기체 전체 기준 위치이고, 나머지 치수는 부품 안 거리입니다. CAD 에서도 각 부품을 기체 조립 위치에 그대로 둡니다.</p>`;
  h += `<div class="pd-warn"><b>고정 요구사항 반영 (REQUIREMENTS.md rev 2026-10-04)</b> — 이 도면 묶음은 코드 CAD(<code>design/cad</code>, build123d) 이전에 만든 참고 도면입니다. 치수·형상이 다르면 <b>CAD 가 기준</b>입니다. 재료·체결 문구는 요구사항에 맞게 고쳤습니다: 출력물은 <b>전부 일반 PLA</b>, <b>M3 나사 + 열압입 인서트</b> (rev3.8 예외: 동체 조각 이음 3곳만 에폭시 접착, CR-B1), 나사 길이는 <b>M3×8 · ×12 · ×20</b> 세 가지만, 모든 나사는 <b>겉면에서 일직선</b>으로, 날개는 <b>평평</b>(상반각 0°), 날개 뿌리와 동체 중앙부는 <b>한 출력물(중앙 몸체)</b>. 그래서 부품 3(새들 + 날개 볼트)은 없어졌고, 부품 5(리프트 모터 마운트)는 구매품입니다. <b>rev3.8:</b> 해치는 넓은 해치 A·B + 구입 토글 걸쇠 (부품 4), 비행 제어는 폰 + STM32 보드로 바뀌어 옛 FC 선반(부품 11) 자리는 비고 보드·폰은 해치 밑 옆벽에 붙습니다 (4단계 4-6, CR-E1).</div>`;
  h += legend;
  h += `<h3>공통 규칙</h3><div class="pd-tw"><table><tr><th class="l">항목</th><th class="l">값</th><th class="l">메모</th></tr>
<tr><td class="l">카본 고정 구멍 (빼지 않음)</td><td class="l">외경 + 0.2</td><td class="l">접착 없음 — 끼운 뒤 그 위를 덮는 부품의 M3 나사가 빠짐을 막음. 지름은 시편(링 게이지)으로 확정</td></tr>
<tr><td class="l">카본 착탈 구멍</td><td class="l">외경 + 0.3</td><td class="l">출력 후 드릴로 손으로 한 번 훑기</td></tr>
<tr><td class="l">M3 열압입 인서트</td><td class="l">구멍 Ø4.2 + 입구 챔퍼 1 mm, 막힌 깊이 6.7, 보스 외경 ≥ 8</td><td class="l">인서트 M3 × 5.7. 인두 225~240 °C (PLA), 90 % 까지 인두로 → 평평한 금속판으로 표면과 맞춤 (<a href="https://www.cnckitchen.com/blog/tipps-amp-tricks-fr-gewindeeinstze-im-3d-druck-3awey">CNC Kitchen</a>). 가로 구멍은 시편으로 지름 따로 확인</td></tr>
<tr><td class="l">나사 관통 · 머리 자리</td><td class="l">관통 Ø3.5 · 머리 자리 Ø6.0 × 3.2</td><td class="l">머리가 겉면과 같은 높이 (돌출 없음). 나사는 겉면에 수직, 일직선으로만</td></tr>
<tr><td class="l">나사 길이</td><td class="l">M3×8 · M3×12 · M3×20 만</td><td class="l">체결판 두께 + 인서트 물림 ≤ 5.7 → 나사 끝이 구멍 바닥에 닿지 않게</td></tr>
<tr><td class="l">수평 카본 구멍 (출력 방향 기준)</td><td class="l">위쪽 45° 티어드롭</td><td class="l">서포트 없이 둥글게 나옴. 인서트 구멍에는 티어드롭을 쓰지 않음</td></tr>
<tr><td class="l">재료</td><td class="l">전부 일반 PLA (밝은 색)</td><td class="l">프린터: ${G.PR.name}. PLA 는 50~60 °C 부터 물러짐 → 직사광선·차 안 보관 금지, 모터·ESC 주변 온도 확인</td></tr>
<tr><td class="l">출력 설정</td><td class="l">날개·꼬리 수평판: 벽 1 · 자이로이드 3 % · 블록류(노드·엘보·혼·덮개): 벽 3 · 자이로이드 5 % · 셸(동체·핀): 벽 2 · 채움 0</td><td class="l">모든 인서트 보스는 모디파이어(Ø12 원기둥: 벽 3+, 채움 100 %)로 꽉 채움 — 자세한 값은 3단계 3-1</td></tr></table></div>`;
  h += `<h3>부품 목록</h3><ol class="pd-idx">${list.map(l => `<li><a href="#${l[0]}">${l[1].replace(/^\d+\.\s/, '')}</a></li>`).join('')}</ol>`;

  const P1 = partNode(G, K);
  h += card('pd-p1', '1. 붐 리브 (노드블록) ×2 — 날개 · 붐 · 스파가 만나는 곳', [n.mat, '≈ ' + n.g + ' g/개', '앞면을 베드에 세워서', 'M3 클램프 볼트 ' + 2 * X.nBoltClamp + '/개'], drawNode(G, K), P1, [
    '중앙 스파가 소켓 끝 (' + n.insC + ') 까지 들어가고 흔들림 없음', '외측 스파가 손으로 밀어 들어가고 (Ø' + f1(n.bO) + '), 빠질 때 걸림 없음', '두 블록을 중앙 스파에 끼웠을 때 붐 구멍 중심 간격 = ' + W.bc + ' ± 0.5',
    '클램프를 조였을 때 붐이 손 힘으로 돌지 않음', '배선 통로로 ' + n.awg.g + ' AWG 두 가닥 + 서보선이 지나감', W.dih ? '상반각: 외측 스파 끝이 블록 윗면 기준 ' + f1(K.join.rise) + ' mm 올라감' : '평평한 날개: 외측 스파가 블록 윗면과 평행 (끝 높이 차 ≤ 1 mm)', '인서트 보스 단면 (시편) 이 꽉 차 있음']);
  h += card('pd-p2', '2. 날개 중앙↔외측 접합 · 스파 · 고정볼트', ['카본 6개', '착탈식 외측 패널'], drawJoin(G, K), partJoin(G, K), [
    '카본 6개 길이 확인 (' + [G.spar.LenC, G.spar.LenO, K.join.LrC, K.join.LrO].join(' / ') + ')', '외측 패널을 끼웠을 때 블록 면과 틈 0', '양쪽 날개끝 높이 차 ≤ 3 mm (평평한 바닥에서)', '고정볼트 체결 후 패널을 당겨도 빠지지 않음']);
  h += `<div class="pd-part" id="pd-p3"><h3>3. (없어짐) 동체 새들 + 날개 볼트</h3><p class="pd-note">요구사항 F: 날개 뿌리와 동체 중앙부를 <b>한 출력물(중앙 몸체)</b>로 만들어 Mugin GV400 처럼 매끄럽게 잇습니다. 그래서 새들 면, 옛 날개 볼트(M4 나일론)·너트블록, 새들 보강판은 모두 없음 (이 기체 나사는 M3×8/12/20 만). 중앙 몸체와 바깥 날개 조각은 겹침 혀 + M3 나사(겉면에서 일직선)로 잇습니다. ${G.fus.bond ? '<b>rev3.8: 중앙 몸체와 앞·뒤 동체 조각은 슬리브 + 2액 에폭시로 접착</b> (CR-B1, 3단계 3-11)' : '중앙 몸체와 앞·뒤 동체 조각도 같은 방식'} — 위치는 CAD (<code>fus_centre</code>, <code>wing_C*</code>) 기준.</p></div>`;
  h += K.hatch.wide ? card('pd-p4', '4. 넓은 해치 A·B + 토글 걸쇠 (rev3.8)', ['해치 2장', '구입 걸쇠 2', '자석 없음'], drawHatch(G, K), partHatch(G, K), [
    '해치 A·B 가 둘레 턱에 앉아 겉면과 같은 높이 (단차 ≤ 0.5)', 'A 앞 혀가 기수 지붕 밑으로 들어가고, A 뒤 혀가 B 밑으로 들어감', '걸쇠 2개를 잠그면 뒤집어 흔들어도 안 열림', '걸쇠 레버가 열리는 공간에 걸리는 것 없음'])
    : card('pd-p4', '4. 윗 해치 + 잠금', ['자석 4쌍', '앞 걸쇠 혀 2'], drawHatch(G, K), partHatch(G, K), [
    '해치가 칼선을 따라 깔끔히 떨어지고 외피 손상 없음', '앞 혀가 립 아래로 들어가고 닫았을 때 단차 ≤ 0.5', '자석 극성이 맞고 거꾸로 들어 흔들어도 떨어지지 않음']);
  h += card('pd-p5', '5. 리프트 모터 마운트 ×4 — 구매품 (출력하지 않음)', ['구매품', 'Ø' + B.OD + ' 붐 클램프', 'T-MOTOR MN501-S ×4'], '', partMotBought(G, K), [
    '4개 모두 모터 축이 “바깥쪽” ' + K.mot.tilt + '° (오른쪽 붐 +y, 왼쪽 −y) — 각도계로 확인', '모터 나사가 코일에 닿지 않음 (나사 끝 ≤ 모터 나사 깊이)', '프롭면 높이 z ' + f1(G.lift.zProp) + ' ± 1, 4개 같은 높이', '클램프를 조인 뒤 마운트가 붐에서 손 힘으로 돌지 않음']);
  h += card('pd-p6', '6. 푸셔 방화벽', [K.fw.mat, '두께 ' + K.fw.t, '≈ ' + K.fw.g + ' g'], drawFw(G, K), partFw(G, K), [
    '방화벽이 꼬리콘 끝에 턱까지 꽉 끼워짐', '모터 축이 동체 기준선과 평행 (다운·사이드 0°)', '프롭면 x ' + f1(G.push.x) + ' (스탠드오프 ' + f1(K.fw.standoff) + ')', '방화벽 M3 나사 4개가 겉면과 같은 높이']);
  h += card('pd-p7', '7. 서보 베이 · 링키지 (보조익 2 · 승강타 ' + (G.tail.nElevServo || 1) + ' · 방향타 2)', ['PLA 프레임 + 덮개', '서보 ' + G.parts.servoG + ' g급 기준'], drawServo(G, K, K.servo.ail) + drawServo(G, K, K.servo.ele) + drawServo(G, K, K.servo.rud), partServo(G, K), [
    '서보 중립에서 팔이 외피에 수직', '조종면 각도: 보조익 ±25°, 승강타 ±20°, 방향타 ±25° (각도기)', '끝까지 움직였을 때 서보가 끼지 않음 (전류 확인)', '덮개가 외피와 같은 높이']);
  h += card('pd-p8', '8. 붐-핀 조인트 + 수평꼬리 코너블록', [K.fin.matJ, '꼬리 = M3×8 나사로 분리'], drawFin(G, K), partFin(G, K), [
    '슬리브가 붐 끝까지 들어감 (끝막이 닿음)', '두 핀이 수직이고 평행 (직각자)', '수평판이 기준선과 평행 (설치각 0°), 좌우 높이 같음', '고정 나사를 풀면 꼬리 전체가 빠짐']);
  h += card('pd-p9', '9. 랜딩기어', [K.gear.type === 'arch' ? '카본판 ' + X.wG + '×' + X.tG : '카본튜브 다리', 'PLA 발'], drawGear(G, K), partGear(G, K), [
    '지면에서 푸셔 프롭 팁 여유 ≥ 30 mm (검증표 ' + f0(G.clr.pushGround) + ')', '기체를 놓았을 때 좌우로 기울지 않음', '볼트 아래 끝이 동체 안 배선에 닿지 않음']);
  h += card('pd-p10', '10. 배터리 트레이 · 레일', ['PLA', '≈ ' + K.bat.g + ' g'], drawBat(G, K), partBat(G, K), [
    '배터리가 해치로 넣고 뺄 수 있음', '스트랩 2개로 묶고 흔들어 움직이지 않음', '실제 CG 측정 후 눈금 위치 기록']);
  h += card('pd-p11', G.fus.comp.mcu ? '11. GPS · (옛) FC 선반 — rev3.8 보드는 해치 밑 옆벽' : '11. FC 선반 · GPS (동체 안)', ['PLA', '방진 그로밋'], drawFc(G, K), partFc(G, K), [
    'FC 화살표가 앞쪽, 기판이 동체 기준선과 평행', 'GPS 화살표 앞쪽, 해치 아래에서 수평', '선이 날개를 뗄 때 커넥터로 분리됨']);

  const bm = bom(K);
  h += `<h3 id="pd-bom">하드웨어 합계 (구매 목록)</h3><div class="pd-tw"><table><tr><th class="l">품목</th><th>수량</th><th class="l">쓰는 곳</th></tr>${bm.map(r => `<tr><td class="l">${esc(r.n)}</td><td>${r.q}</td><td class="l">${esc(r.w.join(', '))}</td></tr>`).join('')}</table></div>
<p class="pd-note">이 표는 이 참고 도면 기준 개수입니다. 실제 나사·인서트 개수와 길이는 CAD 의 <code>cad/out/screw_audit.json</code> (나사 길이 8/12/20 만 허용, 위반 0 이어야 함) 이 기준입니다. 볼트·인서트는 20 % 여유를 더 사세요. 서보 · 모터 · FC 의 구멍 패턴은 대표값이므로 실물을 받은 뒤 캘리퍼로 확인하세요.</p>`;
  if (K.join.rodClash) h += `<p class="pd-note"><b>본문과 다른 점</b>: 본문 구조표의 뒤스파 “전폭의 90 %” 를 그대로 쓰면 y ≈ ${f0(K.join.yRodEnd + 5)} 바깥에서 뒤스파(x ${f0(W.xRear)})가 보조익 힌지선 뒤로 넘어가 보조익을 관통합니다. 여기서는 외측 뒤스파를 y ${K.join.yRodEnd} 에서 끊었습니다 (보조익 비틀림은 토크봉이 받음).</p>`;
  h += `</div>`;
  return h;
}

root.render_parts = render_parts;
root.partsDerive = partsDerive;
if (typeof module !== 'undefined' && module.exports) module.exports = { render_parts, partsDerive };
})(typeof window !== 'undefined' ? window : globalThis);
