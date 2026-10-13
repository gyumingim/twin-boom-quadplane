/* =====================================================================
   guide.js — 단계별 제작 안내서(build_guide.html)의 조립 로직
   buildGuide(D) → { stage0: html, stage1: html, …, stage6: html, app: html }
   D = computeDesign(inputs). 본문 렌더 함수(sec0…secP)와 4개 모듈
   (render_parts / render_assembly / render_wiring / render_flight)을 단계 순서로 다시 배치하고,
   각 단계 머리말(목표·입력·결과물·예상 시간·다음 단계 체크리스트)과 전체 일정을 D에서 실시간 계산.
   전역 이름 충돌을 피하려고 IIFE 안에 두고 buildGuide / guideTime / GUIDE_STAGES 만 내보냄.
   ===================================================================== */
(function (root) {
'use strict';
const nf = (v, d) => { d = d || 0; if (v == null || !isFinite(v)) return '–'; const r = Number(v).toFixed(d); return /^-0(\.0*)?$/.test(r) ? r.slice(1) : r; };
const ex = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const cv = (v, d) => `<b class="gv">${typeof v === 'number' ? nf(v, d == null ? (Number.isInteger(v) ? 0 : 1) : d) : v}</b>`;
const rng = (a, d) => `${nf(a[0], d)}~${nf(a[1], d)}`;
const stc = s => s === 'g' ? '양호' : s === 'a' ? '주의' : s === 'r' ? '불량' : '참고';
const badge = s => `<span class="st ${s}">${stc(s)}</span>`;

/* 단계 정의 (내비게이션·제목) */
const STAGES = [
  { id: 'stage0', n: '0', t: '요약 · 검증 · 일정', short: '요약' },
  { id: 'stage1', n: '1', t: '형상 — CAD(build123d) 결과 검토', short: '형상' },
  { id: 'stage2', n: '2', t: '부품 상세 도면', short: '부품 도면' },
  { id: 'stage3', n: '3', t: '출력 · 조립', short: '출력·조립' },
  { id: 'stage4', n: '4', t: '전장 · 배선', short: '전장·배선' },
  { id: 'stage5', n: '5', t: '비행 제어기 설정 · 시험 비행', short: 'FC·시험' },
  { id: 'stage6', n: '6', t: '실측 보정', short: '실측 보정' },
  { id: 'app', n: '부록', t: '사용한 공식', short: '공식' }
];

/* ---------- 모듈 출력 나누기 ---------- */
function splitAt(h, re) { const i = h.search(re); return i < 0 ? [h, ''] : [h.slice(0, i), h.slice(i)]; }
const stripH2 = h => h.replace(/<h2[^>]*>[\s\S]*?<\/h2>/, '');
/** 모듈의 "3-1." 같은 번호 붙은 h3 에 id 를 달고 목차 [[id, 라벨]] 을 돌려줌 */
function tagH3(h) {
  const toc = [];
  const html = h.replace(/<h3([^>]*)>(\d-\d+)\.?\s*([^<]*)/g, (m, at, num, title) => {
    if (/\sid=/.test(at)) return m;
    const id = 'h' + num, lab = num + ' ' + title.split(/\s[(—·]|\s\(/)[0].trim().slice(0, 14);
    toc.push([id, lab]);
    return `<h3${at} id="${id}">${num}. ${title}`;
  });
  return { html, toc };
}
function sec6Parts(h) {
  const idx = [], re = /<div class="part"><h3>([A-G])\./g; let m;
  while ((m = re.exec(h))) idx.push([m.index, m[1]]);
  const out = { intro: h.slice(0, idx.length ? idx[0][0] : h.length) };
  idx.forEach((q, i) => { out[q[1]] = h.slice(q[0], i + 1 < idx.length ? idx[i + 1][0] : h.length); });
  return out;
}
/* 본문(airframe_design.html) 렌더 함수에 남은 옛 접착·Fusion 문구를 요구사항(접착 없이 M3 나사)에 맞게 바꿈.
   본문 파일은 계산 담당 소유라 여기서 출력 문자열만 고친다. 본문이 고쳐지면 이 치환은 아무 일도 하지 않는다. */
function legacy(h) {
  const cut = h.indexOf('<h3>Fusion에서 출력용으로 준비하기</h3>');
  if (cut >= 0) h = h.slice(0, cut) + '<p class="note">옛 Fusion 출력 준비·접착 조립 순서는 삭제했습니다. 출력·조립은 아래 3-1~8(시험편 · 슬라이서 · 인서트 · 나사)과 CAD 출력물을 따릅니다.</p>';
  return h
    .replace(/조각마다 10 mm 겹침 칼라\(턱\) 두고 CA\/에폭시 접착\./g, '조각마다 겹침 칼라(턱) + M3 나사·열압입 인서트로 체결 (접착 없음, 형상은 CAD 기준).')
    .replace(/외측 패널에 접착, 붐 리브 소켓에/g, '외측 패널에 끼움(접착 없음, 덮는 부품 나사로 빠짐 방지), 붐 리브 소켓에')
    .replace(/접착면\(끝면\) 상하 3층/g, '맞댐면(끝면) 상하 3층')
    .replace(/0 \/ 0 \(접착면만 높이 범위 수정자로 3층\)/g, '0 / 0 (맞댐면만 높이 범위 수정자로 3층)');
}
function safe(name, fn) {
  try { return fn(); }
  catch (e) { if (typeof console !== 'undefined') console.error(name, e); return `<div class="gerr">${ex(name)} 렌더 오류: ${ex(e && e.message || e)}</div>`; }
}

/* ---------- 일정 모델 ---------- */
/* 손 작업 h 는 Fusion 기본 기능(스케치·로프트·분할)을 아는 취미 제작자 기준 추정. 처음 쓰는 사람은 1·2단계 × 1.5~2. */
function guideTime(D, Q, X) {
  const R = D.print, nP = R.nParts || 60;
  const split = !!((R.chC && R.chC.n > 1) || (R.chO && R.chO.n > 1));
  const SH = root.assemblyStepHours || [];
  const T = {};
  T.s0 = [0.5, 1];
  T.s1 = [Math.round(12 + nP * 0.08 + (split ? 3 : 0)), Math.round(24 + nP * 0.15 + (split ? 6 : 0))];
  T.nPartDw = 11;
  T.s2 = [T.nPartDw * 1, Math.round(T.nPartDw * 2.2)];
  T.s3 = SH.length ? SH.reduce((s, q) => [s[0] + q[0], s[1] + q[1]], [0, 0]) : [30, 48];
  T.nCure = SH.length ? SH.reduce((s, q) => s + (q[2] || 0), 0) : 6;   // rev3.8: q[2] = 24 h 경화 횟수 (동체 접착 3곳)
  T.printH = Q && isFinite(Q.printH) ? Q.printH : 0;
  const multi = X && X.nPack > 1;
  T.s4 = [8 + (multi ? 2 : 0), 14 + (multi ? 3 : 0)];
  T.s5set = [4, 8]; T.s5field = [7, 9];                 // T0~T8 → 비행장 나가는 날 수
  T.s5 = [T.s5set[0] + T.s5field[0] * 2, T.s5set[1] + T.s5field[1] * 3];
  T.s6 = [3, 6];
  T.ship = [10, 21];                                     // 전장 부품 해외 배송 (0단계에서 주문)
  /* 달력 일수: pace = 하루 손 작업 h, 프린터는 하루 16 h 무인 가동 */
  T.cal = (pace, lo) => {
    const v = a => lo ? a[0] : a[1];
    const d1 = (v(T.s0) + v(T.s1)) / pace;                 // 형상 완료 → 큰 조각부터 출력 시작
    const printEnd = d1 + T.printH * (lo ? 1 : 1.15) / 16; // 실패 재출력 15 %
    const s2end = d1 + v(T.s2) / pace;
    const handEnd = d1 + (v(T.s2) + v(T.s3)) / pace;
    const cure = pace >= 5 ? T.nCure * (lo ? 0.5 : 1) : T.nCure * (lo ? 0 : 0.3);  // 집중 작업은 경화 대기가 일정에 걸림
    const asmEnd = Math.max(printEnd + (lo ? 0.5 : 1), handEnd) + cure;
    const ship = v(T.ship);
    const s4start = Math.max(asmEnd, ship);
    const s4end = s4start + v(T.s4) / pace;
    return { d1, printEnd, s2end, handEnd, asmEnd, ship, s4start, s4end };
  };
  T.paces = [{ k: '집중', pace: 6, s: '하루 손 작업 6 h (휴가·방학)' }, { k: '퇴근·주말', pace: 2, s: '주 14 h 안팎 (평일 저녁 1 h + 주말 4~5 h)' }];
  T.to4 = T.paces.map(p => ({ p, lo: T.cal(p.pace, true), hi: T.cal(p.pace, false) }));
  T.hands4 = [T.s0[0] + T.s1[0] + T.s2[0] + T.s3[0] + T.s4[0], T.s0[1] + T.s1[1] + T.s2[1] + T.s3[1] + T.s4[1]];
  return T;
}

function ganttSvg(T) {
  const P = T.to4[0], lo = P.lo, hi = P.hi, pace = P.p.pace;
  const maxD = Math.ceil(Math.max(hi.s4end, hi.ship) / 5) * 5 + 2;
  const W = 1100, x0 = 210, x1 = W - 30, rowH = 44, top = 56;
  const rows = [
    ['전장 부품 주문·배송', 0, lo.ship, hi.ship, 'var(--gs4)', '0단계에서 주문 (모터·ESC·FC·배터리)'],
    ['1 형상 모델링', 0, lo.d1, hi.d1, 'var(--gs1)', rng(T.s1) + ' h'],
    ['2 부품 상세 도면', lo.d1, lo.s2end, hi.s2end, 'var(--gs2)', rng(T.s2) + ' h · 출력과 병행'],
    ['프린터 가동', lo.d1, lo.printEnd, hi.printEnd, 'var(--gs3)', nf(T.printH) + ' h (16 h/일)'],
    ['3 조립 (손 작업)', lo.s2end, lo.asmEnd, hi.asmEnd, 'var(--gs5)', rng(T.s3) + ' h + 경화 ' + T.nCure + '회'],
    ['4 전장·배선', lo.s4start, lo.s4end, hi.s4end, 'var(--gs6)', rng(T.s4) + ' h']
  ];
  const H = top + rows.length * rowH + 50;
  const X = d => x0 + (x1 - x0) * d / maxD;
  let s = `<svg class="dwg gantt" viewBox="0 0 ${W} ${H}" role="img" aria-label="4단계까지 일정 막대그래프 (집중 작업 기준)">`;
  s += `<text class="ttl" x="14" y="26">4단계까지 일정 — ${ex(P.p.k)} (${ex(P.p.s)})</text>`;
  const step = maxD > 60 ? 10 : 5;
  for (let d = 0; d <= maxD; d += step) {
    s += `<line x1="${X(d)}" y1="${top - 8}" x2="${X(d)}" y2="${top + rows.length * rowH}" class="g-grid"/><text class="g-ax" x="${X(d)}" y="${top - 14}" text-anchor="middle">${d}일</text>`;
  }
  const yb = top + rows.length * rowH + 4;
  s += `<line x1="${X(lo.s4end)}" y1="${top - 6}" x2="${X(lo.s4end)}" y2="${yb}" class="g-mark"/><line x1="${X(hi.s4end)}" y1="${top - 6}" x2="${X(hi.s4end)}" y2="${yb}" class="g-mark"/>`;
  const tw = t => [...String(t)].reduce((a, ch) => a + (/[ᄀ-￿]/.test(ch) ? 12.5 : 7), 0);
  rows.forEach((r, i) => {
    const y = top + i * rowH + 8, h = 24;
    s += `<text class="g-lab" x="${x0 - 10}" y="${y + 17}" text-anchor="end">${ex(r[0])}</text>`;
    s += `<g><title>${ex(r[0])}: ${nf(r[1], 1)}일째 시작 → ${nf(r[2], 1)}~${nf(r[3], 1)}일째 끝 · ${ex(r[5])}</title>`;
    if (r[3] > r[2]) s += `<rect x="${X(r[2])}" y="${y}" width="${Math.max(2, X(r[3]) - X(r[2]))}" height="${h}" rx="4" fill="${r[4]}" fill-opacity=".28" stroke="${r[4]}" stroke-dasharray="4 3"/>`;
    s += `<rect x="${X(r[1])}" y="${y}" width="${Math.max(3, X(r[2]) - X(r[1]) - 2)}" height="${h}" rx="4" fill="${r[4]}"/>`;
    s += `<rect x="${X(r[1])}" y="${y - 6}" width="${Math.max(3, X(r[3]) - X(r[1]))}" height="${h + 12}" fill="transparent"/></g>`;
    const lx = X(r[3]) + 6, fits = lx + tw(r[5]) <= W - 4;
    s += `<text class="g-val" x="${fits ? lx : W - 4}" y="${y + 17}"${fits ? '' : ' text-anchor="end"'}>${ex(r[5])}</text>`;
  });
  s += `<text class="g-end" x="${(X(lo.s4end) + X(hi.s4end)) / 2}" y="${yb + 22}" text-anchor="middle">4단계 완료 ≈ ${nf(lo.s4end)}~${nf(hi.s4end)}일째</text>`;
  s += `<rect x="${x0}" y="${H - 22}" width="26" height="11" rx="3" fill="var(--gs1)"/><text class="g-ax" x="${x0 + 32}" y="${H - 12}">빠른 경우</text><rect x="${x0 + 120}" y="${H - 22}" width="26" height="11" rx="3" fill="var(--gs1)" fill-opacity=".28" stroke="var(--gs1)" stroke-dasharray="4 3"/><text class="g-ax" x="${x0 + 152}" y="${H - 12}">늦어지는 경우까지 (재출력·경화 대기·배송 지연)</text>`;
  return s + `</svg>`;
}

/* ---------- 단계 머리말 ---------- */
function head(st, o, chkKey) {
  const li = a => `<ul>${a.map(x => `<li>${x}</li>`).join('')}</ul>`;
  const chk = o.chk.map((t, i) => `<label class="gchk"><input type="checkbox" data-gk="${chkKey}:${i}"> <span>${t}</span></label>`).join('');
  return `<div class="sh">
<div class="sh-top"><span class="sh-n">${st.n === '부록' ? '부록' : st.n + '단계'}</span><span class="sh-t">${ex(st.t)}</span><span class="sh-time">예상 ${o.timeShort}</span></div>
<div class="sh-grid">
<div class="sh-b sh-goal"><h4>목표</h4><p>${o.goal}</p></div>
<div class="sh-b"><h4>필요한 입력</h4>${li(o.inp)}</div>
<div class="sh-b"><h4>결과물</h4>${li(o.out)}</div>
<div class="sh-b sh-tm"><h4>예상 시간</h4>${o.time}</div>
</div>
${o.toc && o.toc.length ? `<div class="sh-toc">${o.toc.map(t => `<a href="#${t[0]}">${t[1]}</a>`).join('')}</div>` : ''}
<div class="gate" id="${chkKey}-gate"><div class="gate-h"><span>다음 단계로 가기 전 체크리스트</span><span class="gate-p" data-gp="${chkKey}"></span></div>${chk}</div>
</div><div class="sbody">`;
}
const sub = (id, num, title, body) => `<div class="gsub" id="${id}"><h2 class="gsub-h"><span class="gsub-n">${num}</span>${title}</h2>${body}</div>`;
const nextLink = (k) => { const i = STAGES.findIndex(s => s.id === k); const n = STAGES[i + 1]; return `</div><div class="gnext"><a href="#${k}-gate">↑ 이 단계 체크리스트</a>${n ? `<a href="#${n.id}">다음: ${n.n === '부록' ? '부록' : n.n + '단계'} ${ex(n.t)} →</a>` : ''}</div>`; };

/* ---------- 본체 ---------- */
function buildGuide(D) {
  const W = D.wing, F = D.fus, A = D.aero, T = D.tail, B = D.boom, L = D.lift, P = D.push, S = D.spar, R = D.print, p = D.parts, I = D.I, C = D.checks;
  const Q = safe('assemblyDerive', () => root.assemblyDerive(D));
  const X = safe('computeWiring', () => root.computeWiring(D));
  const N = safe('flightNumbers', () => root.flightNumbers(D));
  const K = safe('partsDerive', () => root.partsDerive(D));
  const okQ = typeof Q === 'object', okX = typeof X === 'object', okN = typeof N === 'object', okK = typeof K === 'object';
  const TM = guideTime(D, okQ ? Q : null, okX ? X : null);
  const nR = C.filter(c => c.st === 'r').length, nA = C.filter(c => c.st === 'a').length;
  const out = {};
  const S1 = sec6Parts(safe('sec6', () => sec6(D)));
  const asm = safe('render_assembly', () => root.render_assembly(D, I));
  const asmSt = (asm.match(/^\s*<style>[\s\S]*?<\/style>/) || [''])[0];
  const [asm1, asm3] = splitAt(asm, /<h2 class="a-h2"><span class="a-stage">3단계/);
  const fl = safe('render_flight', () => root.render_flight(D, I));
  const [fl5r, fl6r] = splitAt(fl, /<h2 style="margin-top:28px">6단계/);
  const fl5 = tagH3(stripH2(fl5r)), fl6 = tagH3(stripH2(fl6r));
  const asm3t = tagH3(asm3 ? asmSt + '<div class="asm">' + stripH2(asm3) : asm);
  const wrt = tagH3(safe('render_wiring', () => root.render_wiring(D, I)));
  const dd = (a, b) => `${nf(a)}~${nf(b)}일`;
  const wk = (a, b) => `${nf(a / 7, 1)}~${nf(b / 7, 1)}주`;
  const to4 = TM.to4;

  /* ===== 0단계 ===== */
  {
    const st = STAGES[0];
    const massDiff = (p.mVest - I.mVtol) / I.mVtol;
    const mSt = Math.abs(massDiff) <= 0.1 ? 'g' : Math.abs(massDiff) <= 0.2 ? 'a' : 'r';
    const prBad = (R.chk || []).filter(c => c.st === 'r').length;
    const o = {
      goal: `입력값(날개폭·무게·꼬리·프린터)을 확정하고, 설계 검증표에 <b>불량(빨강)</b>이 없는지 확인한 뒤 배송이 오래 걸리는 전장 부품을 먼저 주문합니다.`,
      inp: [`날개폭 b ${cv(W.b)} mm, VTOL 무게 ${cv(I.mVtol)} kg, 비행기 무게 ${cv(I.mPlane)} kg`, `꼬리 ${I.tail === 'pi' ? '∩' : 'U'} · 랜딩기어 ${F.gear.type === 'arch' ? '아치' : '붐 다리'} · 프린터 ${ex(D.PR.name)}`, `(고급) 실속속도 ${cv(I.Vs)} m/s, 테이퍼 ${cv(I.taper)}, 붐 간격비 ${cv(I.boomRatio, 3)}`],
      out: [`핵심 수치: 날개 면적 ${cv(W.Sdm2, 1)} dm², AR ${cv(W.AR, 2)}, CG x ${cv(A.xCG)} mm`, `검증표 (양호 / 주의 ${nA} / 불량 ${nR})`, `전체 일정 (0-2) · 부품 주문 목록 (4단계 4-A)`],
      timeShort: '0.5~1 h', time: `<p>${cv('0.5~1')} h. 단, 전장 부품 배송이 ${cv(rng(TM.ship))}일 걸리므로 <b>오늘 주문</b>해야 4단계에서 기다리지 않습니다.</p>`,
      toc: [['s0', '0-1 핵심 수치·검증'], ['g-time', '0-2 전체 일정'], ['g-map', '0-3 단계 지도']],
      chk: [
        `검증표 불량(빨강) ${cv(nR)}개 → 0개여야 시작 ${badge(nR ? 'r' : 'g')}${nR ? ' (' + C.filter(c => c.st === 'r').map(c => ex(c.name)).join(', ') + ')' : ''}`,
        `주의(노랑) ${cv(nA)}개는 내용을 읽고 받아들일지 결정`,
        `무게 예산 추정 VTOL ${cv(p.mVest, 2)} kg vs 입력 ${cv(I.mVtol, 2)} kg (차이 ${cv(nf(massDiff * 100, 0) + ' %')}) ${badge(mSt)} — 10 % 넘게 다르면 고급 입력의 “b에 맞춰 무게 채우기”`,
        `프린터 검사 불량 ${cv(prBad)}개 (3단계 3-0 표) ${badge(prBad ? 'r' : 'g')}`,
        `전장 부품 주문: ${p.cells}S ${p.mAh} mAh 배터리, 리프트 프롭 ${L.inch}" ×4 + 예비 (모터는 보유 T-MOTOR MN501-S ×4, 알루미늄 마운트 구매), 푸셔 ${P.isPM ? P.motor.name + ' (구매) + ' + P.propName : P.inch + '×' + p.pitchIn + ' 프롭'} ×1, ESC ×5 (리프트 ${p.escLift} A ×4, 푸셔 ${p.escPush} A 6S ×1 — 배터리 하나), STM32 보드 Matek H743-WING V3 (폰 Samsung Galaxy S24 는 보유, CR-E1 — 4단계 4-6)·GPS (4단계 섹션 4-A 목록), 해치 토글 걸쇠 Savigny 40018 IB ×2 (RS 687-231) · 2액 에폭시 30분형 (동체 접착, rev3.8), 대기속도계 2개 = 양쪽 날개 피토 (Matek ASPD-DLVR ×2, DeviceMart · 피토 머리 ×2 · 카본관 10×8 · JST-GH 4P CAN 선 ×2 — 4단계 4-12 구입 목록, CR-P1 사용자 확인 뒤)`,
        `카본 튜브·봉 주문: 주스파 ${tubeTxt(S.centre)} / ${tubeTxt(S.outer)}, 붐 ${tubeTxt(B.tube)} ×2 (길이 ${B.L}), 꼬리 ${tubeTxt(T.stabSp)} · ${tubeTxt(T.finSp)}`
      ]
    };
    let h = head(st, o, 'stage0');
    h += sub('s0', '0-1', '입력값 · 핵심 수치 · 설계 검증', safe('sec0', () => sec0(D)));
    /* 일정 */
    let t = `<div class="cards g-ans">` + to4.map(q => `<div class="card g"><div class="k">4단계(전장·배선)까지 — ${ex(q.p.k)}</div><div class="v">${dd(q.lo.s4end, q.hi.s4end)}</div><div class="s">${wk(q.lo.s4end, q.hi.s4end)} · ${ex(q.p.s)}</div></div>`).join('') +
      `<div class="card"><div class="k">4단계까지 손 작업 합계</div><div class="v">${rng(TM.hands4)} h</div><div class="s">+ 프린터 ${nf(TM.printH)} h 무인 가동</div></div>` +
      `<div class="card a"><div class="k">첫 비행(5단계 T2 호버)까지 더</div><div class="v">+${nf(TM.s5set[0] + 2)}~${nf(TM.s5set[1] + 4)} h</div><div class="s">비행 제어기 설정 + 묶음 호버. 전체 T0~T8 은 비행장 ${rng(TM.s5field)}회</div></div></div>`;
    t += ganttSvg(TM);
    t += `<p class="cap">진한 막대 = 빠른 경우, 연한 점선 막대 = 늦어지는 경우(출력 실패 15 % 재출력, 배송 ${TM.ship[1]}일)까지. 막대에 마우스를 올리면 시작·끝 일자가 나옵니다. 출력은 1단계에서 큰 조각(날개·동체) 모델이 끝나면 바로 시작해 2단계 작업과 겹칩니다.</p>`;
    const rows = [
      ['0', '요약·검증·부품 주문', rng(TM.s0, 1), '–', '즉시'],
      ['1', '형상 — CAD 결과 검토', rng(TM.s1), '–', 'build123d 코드 CAD 산출물(design/cad/out) 기준'],
      ['2', '부품 상세 도면 ' + TM.nPartDw + '종 + 시험편', rng(TM.s2), '시험편 P0 포함', '실물 모터·서보 구멍 실측 필요'],
      ['3', '출력 · 조립', rng(TM.s3), nf(TM.printH) + ' h 출력' + (TM.nCure ? ' + 동체 접착 경화 24 h × ' + TM.nCure : ' (접착 없음 → 경화 대기 0)'), '프린터 1대 기준 · 하루 16 h 가동 ≈ ' + nf(Math.ceil(TM.printH / 16)) + '일'],
      ['4', '전장 · 배선', rng(TM.s4), '배송 ' + rng(TM.ship) + '일', '배송은 0단계부터 병행'],
      ['5', 'STM32 펌웨어 (ArduPilot 참고) 설정 · 시험 비행 T0~T8', rng(TM.s5), '비행장 ' + rng(TM.s5field) + '회', '날씨에 따라 2~6주'],
      ['6', '실측 보정', rng(TM.s6), '–', '6-1·6-2 는 5단계 T1 전에 실시']
    ];
    t += `<div class="tw"><table><tr><th>단계</th><th class="l">내용</th><th>손 작업 h</th><th>기계·대기</th><th class="l">메모</th></tr>${rows.map(r => `<tr><td><b>${r[0]}</b></td><td class="l">${r[1]}</td><td>${r[2]}</td><td>${r[3]}</td><td class="l">${r[4]}</td></tr>`).join('')}
<tr><th></th><th class="l">0~4단계 합계</th><th>${rng(TM.hands4)}</th><th>${nf(TM.printH)} h 출력</th><th class="l">달력: 집중 ${dd(to4[0].lo.s4end, to4[0].hi.s4end)} · 퇴근·주말 ${dd(to4[1].lo.s4end, to4[1].hi.s4end)}</th></tr></table></div>`;
    t += `<p class="note">손 작업 시간은 CAD 검토·납땜을 해 본 취미 제작자 기준 추정입니다. 3단계 손 작업·경화 횟수와 출력 시간은 3단계 모듈의 조립 순서표·출력 계획에서, 1단계 시간은 출력 조각 수(${R.nParts}개)에서 계산하므로 날개폭·프린터를 바꾸면 같이 바뀝니다.</p>`;
    h += sub('g-time', '0-2', '전체 일정 — 4단계까지 얼마나 걸리나', t);
    /* 단계 지도 */
    const map = [
      ['stage1', '1', 'CAD 외형·분할·나사 점검 결과 검토', `조각 ${R.nParts}개`],
      ['stage2', '2', '기능 부품 11종 정밀 도면', '노드블록·모터마운트·서보 베이…'],
      ['stage3', '3', '시험편 → 출력 → 카본 재단 → 나사 조립', `출력 ${nf(TM.printH)} h`],
      ['stage4', '4', '배터리·ESC·STM32 보드·폰·서보 배선, 전원 시험', okX ? `${X.cells}S · 피크 ${nf(X.Ipeak)} A` : ''],
      ['stage5', '5', 'STM32 펌웨어 (ArduPilot 은 참고) → T0~T8 시험 비행', okN ? `실속 ${nf(N.Vs, 1)} m/s · 비행장 ${nf(N.fieldLen)} m` : ''],
      ['stage6', '6', '무게·CG·추력 실측 → 설계 갱신', okN ? `CG 허용 x ${nf(N.cgLo)}~${nf(N.cgHi)}` : '']
    ];
    h += sub('g-map', '0-3', '단계 지도', `<div class="gmap">${map.map(m => `<a class="gmap-c" href="#${m[0]}"><span class="gmap-n">${m[1]}</span><b>${m[2]}</b><span>${m[3]}</span></a>`).join('<span class="gmap-ar">→</span>')}</div>`);
    out.stage0 = `<section class="stage" id="stage0">${h}${nextLink('stage0')}</section>`;
  }

  /* ===== 1단계 ===== */
  {
    const st = STAGES[1];
    const clrRows = C.filter(c => c.grp === '간섭·VTOL');
    const clrBad = clrRows.filter(c => c.st === 'r').length;
    const o = {
      goal: `동체·주익·꼬리·붐·랜딩기어의 <b>외형 전체</b>는 build123d 코드 CAD(design/cad, 치수 원천 = computeDesign → geom.py)가 만듭니다. 이 단계에서는 CAD 산출물(STEP·STL·점검 JSON)을 아래 그림·표와 대조해 치수·간섭·분할·나사 점검을 확인합니다. 아래 “Fusion 작업 순서”는 CAD 를 직접 다시 그릴 때만 쓰는 참고입니다.`,
      inp: [`0단계에서 확정한 입력값 (불량 0개)`, `1-2 사용자 매개변수 표 + 익형 CSV 7개 (버튼으로 받기)`, `동체 단면표 (1-3), 날개·꼬리 치수표 (1-4·1-6)`],
      out: [`CAD 산출물 검토 기록: design/cad/out (조립 STEP, 조각 STL, screw_audit · driver_path_check · mass_cg 결과)`, `프롭 원판 바디 5개, 간섭 0`, `출력용 분할 조각 ${cv(R.nParts)}개 (3단계에서 3MF 로 내보냄)`],
      timeShort: rng(TM.s1) + ' h', time: `<p>${cv(rng(TM.s1))} h (손 작업). 순서대로 하면 ${cv(nf(TM.to4[0].lo.d1, 1))}~${cv(nf(TM.to4[0].hi.d1, 1))}일 (하루 6 h). 날개·동체 조각이 끝나면 바로 3단계 출력을 걸어 두세요.</p>`,
      toc: [['g1-plan', '1-0 순서'], ['s1', '1-1 3면도'], ['s6', '1-2 매개변수·CSV'], ['s2', '1-3 동체'], ['s3', '1-4 주익'], ['s5', '1-5 붐·모터'], ['sS', '1-5b 구조'], ['s4', '1-6 꼬리'], ['g1-gear', '1-7 기어'], ['g1-clr', '1-8 간섭']],
      chk: [
        `CAD 조립 모델 측정: 날개 끝~끝 ${cv(W.b)} ±1 mm, 동체 길이 ${cv(F.L)} ±1, 붐 중심 간격 ${cv(W.bc)} ±0.5`,
        `주스파 구멍 중심 x ${cv(W.xTube)} · z ${cv(W.zTube0)}, 뒤스파 x ${cv(W.xRear)} 가 중앙날개·외측패널·붐 리브에서 한 축으로 이어짐`,
        `설치각 뿌리 ${cv(W.inc0)}° / 끝 ${cv(W.incTip)}°, 상반각 ${cv(W.dih)}° (외측 패널만), 수평꼬리 0°`,
        `CG 표시점 x ${cv(A.xCG)} (30 % MAC) 를 동체 옆면에 스케치로 남김`,
        `프롭 원판 간섭 검사 통과 — 아래 1-8 표 불량 ${cv(clrBad)}개 ${badge(clrBad ? 'r' : 'g')}`,
        `분할 바디: 조각 최대 높이 ${cv(R.Zu)} mm 이하, 조각 ${cv(R.nParts)}개, 각 경계에 겹침 턱`,
        `파일 저장 + 버전 이름 “b${W.b}_형상완료”`
      ]
    };
    let h = head(st, o, 'stage1');
    h += sub('g1-plan', '1-0', '모델링 순서 (전체 흐름)', stripH2(asm1).replace('위쪽 문서의 그림을 열어 놓고', '아래 1-1~1-8 의 그림을 보면서').replace('</p>', ' 표의 “볼 절” 링크를 누르면 이 안내서의 해당 그림으로 이동합니다 (10·11번은 3단계 3-0, 4단계 4-A 에 있습니다).</p>') + '</div>');
    h += sub('s1', '1-1', '전체 3면도로 형상 익히기', safe('sec1', () => sec1(D)));
    h += sub('s6', '1-2', '매개변수 + 익형 CSV (CAD 입력 대조용)', S1.intro + (S1.A || '') + (S1.B || ''));
    h += sub('s2', '1-3', '동체 (포드)', legacy(safe('sec2', () => sec2(D))) + `<h3>참고: 수작업 모델링 순서 (Fusion, CAD 대체 시)</h3>` + (S1.C || ''));
    h += sub('s3', '1-4', '주익 (중앙날개 + 외측 패널)', legacy(safe('sec3', () => sec3(D))) + `<h3>참고: 수작업 모델링 순서 (Fusion, CAD 대체 시)</h3>` + (S1.D || ''));
    h += sub('s5', '1-5', '붐 · 리프트 모터 · 푸셔 · 붐 리브', safe('sec5', () => sec5(D)) + `<h3>참고: 수작업 모델링 순서 (Fusion, CAD 대체 시)</h3>` + (S1.F || ''));
    h += sub('sS', '1-5b', '구조 · 스파 · 붐 규격 (모델에 넣을 튜브 지름)', legacy(safe('secStruct', () => secStruct(D))));
    h += sub('s4', '1-6', '꼬리 (' + (I.tail === 'pi' ? '∩' : 'U') + ')', safe('sec4', () => sec4(D)) + `<h3>참고: 수작업 모델링 순서 (Fusion, CAD 대체 시)</h3>` + (S1.E || ''));
    h += sub('g1-gear', '1-7', '랜딩기어', S1.G || `<p class="note">붐 다리 방식은 1-5 의 Fusion 작업 F 마지막 항목(착륙 다리)에 들어 있습니다: ${tubeTxt(F.gear.legs ? F.gear.legs.tube : B.tube)} 다리 4개${F.gear.legs ? ', 길이 ' + cv(F.gear.legs.h) : ''}. 상세 형상은 2단계 9번.</p>`);
    h += sub('g1-clr', '1-8', '간섭 검사 (프롭 원판 바디)', `<p class="note">각 프롭 회전면을 두께 1 mm 원판 바디로 만들어 두고 <b>검사 → 간섭</b>을 실행합니다. 아래 값은 설계상 최소 여유(mm)입니다. 모델에서 측정한 값이 이보다 작으면 모델링 오류입니다. 판정 기준은 0단계 검증표와 같습니다.</p>
<div class="tw"><table><tr><th class="l">위치</th><th>설계 값</th><th class="l">기준</th><th>판정</th></tr>${clrRows.map(c => `<tr><td class="l">${ex(c.name)}</td><td>${ex(c.val)}</td><td class="l">${ex(c.rule)}</td><td>${badge(c.st)}</td></tr>`).join('')}</table></div>
${okK && K.fw && K.fw.spacer != null ? `<p class="note">2단계 6번(푸셔 방화벽)에서 실제 모터 길이를 넣으면 푸셔 프롭면이 뒤로 이동할 수 있습니다. 그 경우 “방화벽 ↔ 푸셔 프롭면”과 뒤 리프트 원판 여유를 다시 측정하세요.</p>` : ''}`);
    out.stage1 = `<section class="stage" id="stage1">${h}${nextLink('stage1')}</section>`;
  }

  /* ===== 2단계 ===== */
  {
    const st = STAGES[2];
    const n = okK ? K.node : null;
    const o = {
      goal: `1단계 외형 안에 들어가는 <b>기능 부품 11종</b>(붐 리브, 날개 접합, 새들(→ 일체형 중앙 몸체로 대체), 넓은 해치 A·B + 걸쇠, 모터 마운트(구매품), 방화벽, 서보 베이, 핀 조인트, 랜딩기어, 배터리 트레이, GPS (옛 FC 선반은 rev3.8 비움))을 정확한 치수로 그리고, 시험편으로 끼움새를 확인합니다.`,
      inp: [`1단계 CAD 조립 모델 (기준 위치)`, `실물 모터·서보·STM32 보드·걸쇠의 구멍 패턴 (캘리퍼 실측)`, `볼트·인서트·토글 걸쇠 (아래 구매 목록)`],
      out: [`부품 11종 바디 (전역 좌표 그대로)`, `시험편 출력: 스파 소켓·붐 클램프·인서트 구멍 끼움 확인`, `하드웨어 구매 목록 (부품 도면 끝)`],
      timeShort: rng(TM.s2) + ' h', time: `<p>${cv(rng(TM.s2))} h (부품당 1~2.2 h). 3단계 출력과 병행합니다. 시험편 출력 ${cv('2~4')} h 별도.</p>`,
      toc: [['pd-p1', '1 붐 리브'], ['pd-p2', '2 날개 접합'], ['pd-p3', '3 새들·볼트'], ['pd-p4', '4 해치'], ['pd-p5', '5 모터 마운트'], ['pd-p6', '6 방화벽'], ['pd-p7', '7 서보 베이'], ['pd-p8', '8 핀 조인트'], ['pd-p9', '9 랜딩기어'], ['pd-p10', '10 배터리 트레이'], ['pd-p11', '11 FC·GPS'], ['pd-bom', '구매 목록']],
      chk: [
        `시험편: 주스파 Ø${cv(S.centre.D)} 소켓(Ø${nf(S.centre.D + 0.2, 1)}), 외측 Ø${cv(S.outer.D)} 소켓, 붐 Ø${cv(B.OD)} 클램프가 손으로 밀어 들어가고 흔들림 없음`,
        `M3 인서트 시험: 구멍 Ø4.0 × 깊이 6 에 인두로 수직 압입, 볼트 조여도 돌지 않음`,
        n ? `붐 리브(노드블록) 예상 무게 ${cv(nf(n.g))} g/개 (${ex(n.mat || '')}) — 출력 후 저울로 재서 6-1 표에 기록` : `붐 리브 도면 확인`,
        `구매 알루미늄 마운트를 붐에서 돌려 리프트 모터 3° 바깥 기울임, 회전 방향 표와 모터 번호 일치 (4단계 4-5 와 같음)`,
        `실물 서보를 포켓에 넣어 보고 혼 높이·푸시로드 길이 확인 (도면 7번)`,
        `푸셔 모터 실물 길이로 방화벽 스페이서 다시 계산 → 프롭 원판 간섭 재확인 (1-8)`,
        `M3×8/12/20 나사·인서트·토글 걸쇠 2 · 2액 에폭시 (동체 이음, CR-B1) 주문 (수량 + 20 %)`
      ]
    };
    let h = head(st, o, 'stage2');
    h += safe('render_parts', () => root.render_parts(D, I));
    out.stage2 = `<section class="stage" id="stage2">${h}${nextLink('stage2')}</section>`;
  }

  /* ===== 3단계 ===== */
  {
    const st = STAGES[3];
    const byM = R.byMat || {};
    const matTxt = Object.keys(byM).map(k => `${(typeof MAT !== 'undefined' && MAT[k] ? MAT[k].n : k)} ${nf(byM[k].buy || byM[k].g)} g`).join(', ');
    const o = {
      goal: `시험편으로 출력 설정을 확정한 뒤 1·2단계 조각을 모두 출력하고, 카본 튜브를 재단해 끼움 + M3 나사(열압입 인서트)로 기체를 조립합니다. ${TM.nCure ? '<b>rev3.8: 동체 조각 이음 3곳만 2액 에폭시로 접착</b>합니다 — 해치 밖을 지나는 배선을 먼저 넣고 벤치 시험한 뒤에 붙입니다 (3-9, 3-11). 접착 틈 시편 T9 는 사용자가 나중에 하는 일이고, 지금은 임시값으로 진행합니다.' : '접착제는 쓰지 않습니다.'} 끝나면 전장품을 뺀 기체가 완성되고 조종면이 움직입니다. 배선용 당김 실과 붐 구멍도 이 단계에서 준비합니다(4단계 1~2번).`,
      inp: [`분할 바디 → 3MF (조각 ${cv(R.nParts)}개)`, `필라멘트: ${matTxt}`, okQ ? `카본 재단표 ${Q.cut.length}종, 열압입 인서트 ${cv(Q.insTotal)}개, M3×8/12/20 나사` : `카본 재단표, 인서트, M3 나사`],
      out: [`조립된 기체 (전장 제외), 출력물 합계 약 ${cv(nf(R.mPrinted))} g`, `시험편 6종 측정 기록`, `조종면 타각 조정 완료`],
      timeShort: rng(TM.s3) + ' h + 출력 ' + nf(TM.printH) + ' h',
      time: `<p>손 작업 ${cv(rng(TM.s3))} h, 프린터 ${cv(nf(TM.printH))} h (하루 16 h → 약 ${cv(nf(Math.ceil(TM.printH / 16)))}일). ${TM.nCure ? '동체 접착 경화 대기 24 h × ' + TM.nCure + '회 (한 번에 이음 하나).' : '접착이 없어 경화 대기는 없습니다.'}</p>`,
      toc: [['sP', '3-0 분할·재료']].concat(asm3t.toc),
      chk: [
        `출력물 무게를 재서 합계가 추정 ${cv(nf(R.mPrinted))} g 의 ±15 % 안 (넘으면 6단계 6-1 표에 기록)`,
        `붐 중심 간격 ${cv(W.bc)} ±0.5 mm${okQ ? `, 붐 리브 대각선 ${cv(nf(Q.diagNode))} 두 값 차이 ≤ 1 mm` : ''}`,
        okQ ? `설치각: 뿌리 ${cv(nf(Q.incRoot, 1))}° / 끝 ${cv(nf(Q.incTip, 1))}° (±0.2°, 디지털 각도계)` : `설치각 확인`,
        W.dih ? (okQ ? `상반각: 날개 끝 스파 높이가 뿌리보다 ${cv(nf(Q.dzTip, 1))} mm 높음` : `상반각 확인`) : `상반각 0°: 좌우 날개 끝 스파 높이가 뿌리와 같음 (±1 mm)`,
        `수평꼬리 0° · 핀 수직 (직각자), 리프트 모터면 바깥 3°`,
        `조종면 타각이 3-6 표와 같음, 걸림·유격 없음`,
        `배선 당김 실·붐 구멍 준비 완료 (4단계 4-11 의 1~2번)`,
        `모든 나사 머리가 겉면과 같은 높이, 조임 후 인서트가 돌지 않음`
      ]
    };
    let h = head(st, o, 'stage3');
    h += sub('sP', '3-0', '3D 프린트 분할 · 재료 · 무게', legacy(safe('secP', () => secP(D))));
    h += sub('g3-asm', '3-1~8', '시험편 · 출력 · 인서트 · 나사 조립', asm3t.html);
    out.stage3 = `<section class="stage" id="stage3">${h}${nextLink('stage3')}</section>`;
  }

  /* ===== 4단계 ===== */
  {
    const st = STAGES[4];
    const gR = okX ? X.gpsRec : null;
    const mw = okX ? X.mWire : null;
    const o = {
      goal: `부품 추천표대로 전장품을 고르고, 배터리 → PDB → ESC → 모터, <b>STM32 보드</b> → 서보·GPS·수신기, 보드 ↔ <b>폰 S24</b>(USB-C)를 배선한 뒤, 프롭 없이 전원·모터 번호·회전 방향을 확인합니다. rev3.8 (CR-E1): ArduPilot FC 대신 폰 + STM32, 장비는 모두 넓은 해치 밑. 해치 밖을 지나는 선은 3단계 동체 접착 <b>전에</b> 넣습니다.`,
      inp: [`조립된 기체 (3단계), 당김 실이 들어간 날개·붐`, okX ? `배터리 ${X.cells}S ${X.packAh} mAh${X.nPack > 1 ? ' (' + X.packS + 'S 팩 ' + X.nPack + '개 직렬)' : ''}, 메인 커넥터 ${ex(X.cMain.n)}` : `배터리·커넥터`, `ESC ×5, STM32 보드 (Matek H743-WING V3 권장), 폰 S24 + USB-C 직각 케이블, GPS, 수신기, 서보 ×6, 실리콘 전선`],
      out: [`배선 완료 기체, 스모크 스토퍼 첫 전원 통과`, `모터 테스트 A~D 회전 방향 확인`, okX ? `전선 무게 약 ${cv(nf(mw.total))} g (예산 ${cv(nf(mw.budget))} g)` : `전선 무게 기록`],
      timeShort: rng(TM.s4) + ' h',
      time: `<p>${cv(rng(TM.s4))} h. 부품 배송(${cv(rng(TM.ship))}일)이 0단계부터 병행되므로 보통 대기 없음.</p><p><b>4단계 완료까지 달력:</b> 집중 ${cv(dd(to4[0].lo.s4end, to4[0].hi.s4end))}, 퇴근·주말 ${cv(dd(to4[1].lo.s4end, to4[1].hi.s4end))}</p>`,
      toc: [['s8', '4-A 부품 추천·무게']].concat(wrt.toc),
      chk: [
        `멀티미터: 메인 +/− 단락 없음 → 스모크 스토퍼로 첫 전원`,
        okX ? `서보 BEC 출력 ${cv(nf(X.Vs, 1))} V, STM32 보드 5 V 확인, 폰 USB 연결 확인` : `BEC 전압 확인`,
        `모터 테스트 A~D 순서·회전 방향이 4-5 그림과 같음 (프롭 없이)`,
        gR ? `GPS 마스트 x ${cv(gR.x)} 높이 ${cv(gR.h)} (전원선에서 ≥100 mm) ${badge(gR.ok ? 'g' : 'a')}` : `GPS 위치 확인`,
        okX ? `리프트 ESC 정격 ${badge(X.escOkL ? 'g' : 'r')} · 푸셔 ESC 정격 ${badge(X.escOkP ? 'g' : 'r')}` : `ESC 정격 확인`,
        mw ? `전선 무게 ${cv(nf(mw.total))} g vs 예산 ${cv(nf(mw.budget))} g ${badge(mw.total <= mw.budget ? 'g' : 'a')} — 넘으면 6단계 무게표에 반영` : `전선 무게 기록`,
        `날개 착탈 커넥터 분리·결합 후에도 서보·ESC 신호 정상`
      ]
    };
    let h = head(st, o, 'stage4');
    h += sub('s8', '4-A', '동력 · 부품 추천 · 무게 예산', safe('secParts', () => secParts(D)));
    h += sub('g4-wr', '4-B', '배선도 · 배선 경로 · 출력 매핑', wrt.html);
    out.stage4 = `<section class="stage" id="stage4">${h}${nextLink('stage4')}</section>`;
  }

  /* ===== 5단계 ===== */
  {
    const st = STAGES[5];
    const o = {
      goal: `비행 제어는 폰 + STM32 (CR-E1) 입니다. STM32 펌웨어(자체, [확인 필요: 펌웨어 단계])를 보정한 뒤, T0(벤치) → T8(장거리)까지 GO/NO-GO 기준을 지키며 한 단계씩 시험 비행합니다. 아래 ArduPilot QuadPlane 파라미터는 <b>ArduPilot 을 쓸 때만 참고</b>입니다 (자체 펌웨어 전 같은 보드에 ArduPilot 을 올려 시험할 때).`,
      inp: [`배선 완료 기체 (4단계), 조종기·텔레메트리`, `(ArduPilot 을 쓸 때만) 파라미터 파일 quadplane_b${W.b}.param (아래 다운로드)`, okN ? `탁 트인 비행장 길이 ≥ ${cv(nf(N.fieldLen))} m, 바람 약한 날` : `비행장`],
      out: [`보정·튜닝된 파라미터 (QAutotune, 비행기 튜닝)`, `T0~T8 비행 로그`, `실제 호버 스로틀·실속속도 (6단계 6-5 에 입력)`],
      timeShort: rng(TM.s5) + ' h',
      time: `<p>설정·보정 ${cv(rng(TM.s5set))} h + 비행장 ${cv(rng(TM.s5field))}회 (회당 2~3 h). 날씨에 따라 달력으로 2~6주.</p>`,
      toc: fl5.toc,
      chk: [
        `펌웨어 설정(ArduPilot 이면 파라미터 파일) 적용 후 가속도·나침반·조종기·ESC 보정 완료`,
        `조종면 방향 확인 표 전부 맞음 (안정화 모드, 승강타 두 쪽 같은 방향)`,
        okN ? `CG 가 x ${cv(nf(N.cgLo))}~${cv(nf(N.cgHi))} 안 (6단계 6-2 로 측정한 뒤 T2 진행)` : `CG 확인`,
        okN ? `T2 묶음 호버: 호버 스로틀 ≤ ${cv(nf(N.hovThrMax, 2))}, 진동 Z < 30 m/s²` : `T2 묶음 호버`,
        `T3 QAutotune 완료, 자유 호버 안정`,
        `T5 첫 천이: 천이 완료 후 FBWA 비행, 역천이 착륙`,
        `페일세이프(배터리·조종기 신호 끊김) 동작 확인 (T7)`
      ]
    };
    let h = head(st, o, 'stage5');
    h += fl5.html;
    out.stage5 = `<section class="stage" id="stage5">${h}${nextLink('stage5')}</section>`;
  }

  /* ===== 6단계 ===== */
  {
    const st = STAGES[6];
    const o = {
      goal: `설계의 무게·무게중심·추력은 추정치(±20 %)입니다. 부품을 저울로 재고, 두 저울로 CG 를 측정하고, 첫 호버 로그로 실제 추력 여유를 확인해서 설계 입력값을 실측값으로 고칩니다.`,
      inp: [`주방 저울 2개 (5 kg / 1 g), 받침대`, `조립 완료 기체 + 배터리`, `5단계 T2~T3 비행 로그 (호버 스로틀), T6 실속속도`],
      out: [`측정 무게표, 실제 CG 위치와 배터리 이동량`, `새 AIRSPEED_MIN·Q_ASSIST_SPEED 등`, `위쪽 입력값 갱신 (VTOL 무게, 코 연장 고정)`],
      timeShort: rng(TM.s6) + ' h',
      time: `<p>${cv(rng(TM.s6))} h. 6-1·6-2(무게·CG)는 <b>5단계 T1 전에</b>, 6-5(로그 계산)는 T3·T6 뒤에 합니다.</p>`,
      toc: fl6.toc,
      chk: [
        `실측 VTOL 무게 기록 — 설계 입력 ${cv(I.mVtol)} kg 와 10 % 넘게 다르면 입력값을 고치고 0단계 검증표 다시 확인`,
        okN ? `실측 CG 가 x ${cv(nf(N.cgLo))}~${cv(nf(N.cgHi))} 안 (목표 ${cv(A.xCG)})` : `CG 확인`,
        `배터리 위치 표시 (트레이 눈금)`,
        okN ? `로그 호버 스로틀 → 추력/무게 ≥ ${cv(nf(N.hovTWgo, 1))}` : `추력 여유 확인`,
        `측정 실속속도로 AIRSPEED_MIN 갱신`,
        `<b>코 연장 입력을 만든 값(${cv(F.ext || 0)} mm)으로 고정</b>한 뒤 입력 갱신 — 이미 만든 기체를 새 치수로 다시 만들지 않기`
      ]
    };
    let h = head(st, o, 'stage6');
    h += fl6r ? fl6.html : '<p class="note">6단계 내용은 5단계 모듈 출력에 포함되어 있습니다.</p>';
    out.stage6 = `<section class="stage" id="stage6">${h}${nextLink('stage6')}</section>`;
  }

  /* ===== 부록 ===== */
  out.app = `<section class="stage" id="app"><div class="sh"><div class="sh-top"><span class="sh-n">부록</span><span class="sh-t">사용한 공식</span></div></div><div class="sbody"><div class="gsub" id="s7">${safe('sec7', () => sec7(D))}</div></div></section>`;
  return out;
}

root.buildGuide = buildGuide;
root.guideTime = guideTime;
root.GUIDE_STAGES = STAGES;
if (typeof module !== 'undefined' && module.exports) module.exports = { buildGuide, guideTime, GUIDE_STAGES: STAGES };
})(typeof window !== 'undefined' ? window : globalThis);
