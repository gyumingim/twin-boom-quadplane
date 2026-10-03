/* =====================================================================
   4단계 「전장·배선」 모듈
   render_wiring(G, inputs) → HTML 문자열 (인라인 SVG 포함)
   G = computeDesign(inputs) 의 결과 객체만 사용합니다. 추가로 필요한 값은
   computeWiring(G) 안에서 G 로부터 계산합니다 (날개폭·무게를 바꾸면 전부 다시 계산).
   좌표: x = 코끝 0, +x 뒤쪽 · y = +오른쪽 · z = 위쪽 (설계도 본문과 같음), 단위 mm·A·V·W
   ===================================================================== */
(function(root){
'use strict';

/* ---------------- 상수 ---------------- */
// [AWG, 단면적 mm², 저항 mΩ/m, 허용전류 A(실리콘 연선, 수십 초 피크 기준 — 호버·이륙 피크는 짧음), 바깥지름 mm, 무게 g/m]
const AWG=[[26,0.13,134,2.5,1.2,3],[24,0.205,84.2,4,1.4,5],[22,0.326,52.9,7,1.6,7],[20,0.518,33.3,11,1.9,10],[18,0.823,20.9,18,2.3,14],
  [16,1.31,13.2,28,2.9,21],[14,2.08,8.28,40,3.5,32],[12,3.31,5.21,60,4.2,48],[10,5.26,3.28,85,5.2,75],[8,8.37,2.06,120,6.6,115],[6,13.3,1.30,160,8.3,175],[4,21.2,0.815,210,10.5,270]];
const SIG_OD=1.2;                      // 26 AWG 신호선 1가닥 바깥지름
const SERVO_PK={9:0.8,13:1.2,22:2.0,40:3.0};   // 서보 무게(g) → 순간 최대전류 A (걸림 직전)
const CONDUIT=[6,8,10,12,14,16,20,25];  // 날개 배선 통로(빨대·PTFE·카본 튜브) 안지름 후보

/* ---------------- 작은 도구 ---------------- */
const nf=(v,d)=>{ if(v==null||!isFinite(v)) return '–'; d=d||0; const r=Number(v).toFixed(d); return r==='-0'?'0':r; };
const up10=v=>Math.ceil(v/10)*10, rnd=Math.round;
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
const f1=v=>(Math.round(v*10)/10).toString();
const m2=v=>nf(v/1000,2)+' m';

/** 전류 I(A), 편도 길이 len(mm), 전압 V, 허용 전압강하 비율 pct 를 만족하는 가장 가는 선 (필요하면 병렬 가닥) */
function pickWire(I,len,V,pct,minAwg){
  for(let n=1;n<=4;n++) for(const w of AWG){
    if(minAwg&&w[0]>minAwg) continue;
    const R=2*len/1000*w[2]/1000/n, drop=R*I;
    if(w[3]*n>=I&&drop<=pct*V) return {awg:w[0],n,mm2:w[1],od:w[4],gpm:w[5],amp:w[3]*n,R,drop,dropPct:100*drop/V,txt:(n>1?n+'×':'')+w[0]+' AWG'};
  }
  const w=AWG[AWG.length-1], R=2*len/1000*w[2]/1000/4;
  return {awg:w[0],n:4,mm2:w[1],od:w[4],gpm:w[5],amp:w[3]*4,R,drop:R*I,dropPct:100*R*I/V,txt:'4×'+w[0]+' AWG',over:true};
}
/** 서보 연장선: 26~20 AWG 중 피크 전류에서 왕복 전압강하 ≤ 0.3 V */
function pickServo(I,len){
  for(const w of AWG.slice(0,4)){ const drop=2*len/1000*w[2]/1000*I; if(drop<=0.3&&w[3]>=I) return {awg:w[0],od:w[4],gpm:w[5],drop,txt:w[0]+' AWG'}; }
  const w=AWG[3]; return {awg:20,od:w[4],gpm:w[5],drop:2*len/1000*w[2]/1000*I,txt:'20 AWG',over:true};
}
/** 전원 커넥터 (순간 최대전류 기준) */
function pickConn(Ipk,anti){
  const T=[['XT30',30],['XT60',60],[anti?'XT90-S (스파크 방지)':'XT90',90],[anti?'AS150U (스파크 방지)':'AS150',150]];
  for(const t of T) if(1.2*Ipk<=t[1]) return {n:t[0],max:t[1]};   // 정격의 83 % 이하로 사용
  const k=Math.ceil(1.2*Ipk/150); return {n:'AS150U ×'+k+' 병렬',max:150*k};
}
const bullet=I=>(I*=1.2,I<=20)?'2 mm 불릿':I<=40?'3.5 mm 불릿':I<=60?'4 mm 불릿':I<=100?'5.5 mm 불릿':'6.5 mm 불릿';
const st=s=>`<span class="st ${s}">${{g:'양호',a:'주의',r:'부족'}[s]}</span>`;

/** 점(px,pz) ~ 선분 (ax,az)-(bx,bz) 거리 */
function dSeg(px,pz,ax,az,bx,bz){ const dx=bx-ax,dz=bz-az,L2=dx*dx+dz*dz; let t=L2?((px-ax)*dx+(pz-az)*dz)/L2:0; t=clamp(t,0,1); return Math.hypot(px-(ax+t*dx),pz-(az+t*dz)); }

/** 루트 단면에서 x 위치의 두께 (W.sec(0).pts 로 보간) */
function thickAt(sec,x){
  const pts=sec.pts, zs=[];
  for(let i=1;i<pts.length;i++){ const a=pts[i-1],b=pts[i]; if((a[0]-x)*(b[0]-x)<=0&&a[0]!==b[0]){ const t=(x-a[0])/(b[0]-a[0]); zs.push(a[1]+t*(b[1]-a[1])); } }
  if(zs.length<2) return {t:0,zt:sec.zTube,zb:sec.zTube};
  return {t:Math.max(...zs)-Math.min(...zs),zt:Math.max(...zs),zb:Math.min(...zs)};
}

/* =====================================================================
   computeWiring(G) : 배선용 파생 값 (모두 G 에서 계산)
   ===================================================================== */
function computeWiring(G){
  const p=G.parts,W=G.wing,F=G.fus,B=G.boom,L=G.lift,P=G.push,T=G.tail,A=G.aero,S=G.spar,c=F.comp;
  const b=W.b, cells=p.cells, Vb=p.Vb, Vfull=cells*4.2, Vmin=cells*3.3;
  /* ---- 전류 ---- */
  const IlMax=p.Ilift, IlHov=p.PhovE/Vb, IlHovW=IlHov*Math.pow(p.ThovW/p.Thov,1.5);
  const IpMax=p.Ipush, IpCr=p.Pcr/Vb;
  const nServo=5, svPk=SERVO_PK[p.servoG]||1.5, Vs=p.servoG>=22?7.4:6.0;
  const IsvPk=nServo*svPk, IsvAvg=0.25*IsvPk;
  const becA=[3,5,8,10,12,15,20].find(a=>a>=1.5*0.6*IsvPk)||20;     // 서보 5개 중 60 %가 동시에 피크 → ×1.5 여유
  const Iav5=1.0, Pav=5*Iav5;                                          // FC+GPS+RX+텔레메트리+대기속도계+부저/LED ≈ 5 V 1 A
  const IbrPk=(Vs*0.6*becA+Pav)/0.85/Vmin;                             // 항전장비 가지(퓨즈 뒤) 최대 입력전류
  const fuseA=[2,3,5,7.5,10,15,20].find(f=>f>=1.5*IbrPk)||20;
  const Ipeak=p.Ipeak, Ihov=4*IlHov+(Pav+Vs*IsvAvg)/0.85/Vb;
  /* ---- 배터리 팩 수 ---- */
  const nPack=p.mAh<=6000?1:(p.mAh<=12000?2:Math.ceil(p.mAh/6000));
  const packAh=Math.ceil(p.mAh/nPack/100)*100, Crec=Math.ceil(1.3*p.Creq/5)*5;
  /* ---- 위치 (mm) ---- */
  const xc=rnd((W.xTube+W.xRear)/2);                                   // 날개 배선 통로 x = 주스파~뒤스파 중간 (붐 리브 안)
  const xFC=rnd((c.fc.x1+c.fc.x2)/2), zFC=rnd((c.fc.z1+c.fc.z2)/2);
  const xP=rnd(clamp(Math.min(c.fc.x1-40,W.xLE+0.05*W.cr),F.bay.x2+40,c.esc.x1-60));   // PDB 중심 (배터리 베이 뒤, FC 앞 바닥)
  const pdbL=rnd(clamp(0.03*b,40,80)), pdbW=rnd(clamp(0.022*b,30,60));
  const zP0=rnd(F.zbAt(xP)+5), zP=zP0+6;                               // PDB 바닥판 위 (FC 선반보다 아래)
  const xBatC=rnd(p.xBat), zBat=rnd((c.bat.z1+c.bat.z2)/2);
  const xEscP=rnd((c.esc.x1+c.esc.x2)/2), zEscP=rnd((c.esc.z1+c.esc.z2)/2);
  const xRx=rnd((c.rx.x1+c.rx.x2)/2), zRx=rnd((c.rx.z1+c.rx.z2)/2);
  const drop=W.zTube0-B.z;                                             // 날개 통로 → 붐 중심 높이차
  const ym=W.ail.ym, xSvA=rnd(W.xLE+0.45*W.chord(ym)), yJ=rnd(W.yb+S.wBlk/2);
  const xSvT=rnd(T.xFinLE+0.35*T.cfr), zSvT=rnd(B.z+0.4*T.hf);
  const sec0=W.sec(0), thk=thickAt(sec0,xc), zCond=rnd((thk.zt+thk.zb)/2);
  /* ---- 경로 길이 (편도, mm) ---- */
  const Lmain=rnd((xP-pdbL/2)-F.bay.x2+F.cgRange+40+Math.abs(zP-zBat));                  // 배터리 커넥터 → PDB (CG 조정 여유 포함)
  const LfeedF=rnd(Math.abs(xc-xP)+(F.zSad-zP)+40);                                       // PDB → 날개 뿌리 커넥터 (동체 안)
  const LfeedW=rnd(W.yb+drop+30);                                                         // 뿌리 커넥터 → 붐 진입 (날개 통로)
  const Lfront=rnd(xc-L.xf+40), Lrear=rnd(L.xr-xc+40);                                    // 붐 안 분기 → 앞/뒤 ESC
  const Lphase=rnd(L.hMot+B.r+60);                                                        // ESC → 리프트 모터 3상
  const Lpush=rnd(Math.abs(c.esc.x1-xP)+Math.abs(zEscP-zP)+40);                          // PDB → 푸셔 ESC
  const Lpmot=rnd(F.L-c.esc.x2+F.mount.gMot+40);                                          // 푸셔 ESC → 모터
  const Lfuse=rnd(Math.abs(xFC-xP)+(zFC-zP)+60);                                          // PDB → 퓨즈 → FC/BEC
  const LfcRoot=rnd(Math.abs(xc-xFC)+Math.max(0,F.zSad-zFC)+40);                         // FC → 날개 뿌리 신호 커넥터
  const LsigF=rnd(LfcRoot+LfeedW+(xc-L.xf)+40), LsigR=rnd(LfcRoot+LfeedW+(L.xr-xc)+40); // FC → 앞/뒤 ESC 신호
  const Lail=rnd(LfcRoot+ym+Math.abs(xSvA-xc)+40);                                        // FC → 보조익 서보
  const Lrud=rnd(LfcRoot+LfeedW+(xSvT-xc)+0.4*T.hf+40), Lele=Lrud+40;                     // FC → 방향타(핀 안), 승강타(오른쪽 핀)
  /* ---- 선 굵기 ---- */
  const wMain=pickWire(Ipeak,Lmain,Vb,0.02);
  const wPack=nPack>1?pickWire(Ipeak/nPack,120,Vb,0.02):null;
  const wFeed=pickWire(2*IlMax,LfeedF+LfeedW,Vb,0.025);
  const wFront=pickWire(IlMax,Lfront,Vb,0.015), wRear=pickWire(IlMax,Lrear,Vb,0.015);
  const wBr=wFront.awg<=wRear.awg?wFront:wRear;                        // 앞뒤 같은 굵기로 통일 (굵은 쪽)
  const wPh=pickWire(IlMax,Lphase,Vb,0.02);
  const wPush=pickWire(IpMax,Lpush,Vb,0.02), wPm=pickWire(IpMax,Lpmot,Vb,0.02);
  const wFuse=pickWire(fuseA,Lfuse,Vb,0.02);
  const sAil=pickServo(svPk,Lail), sRud=pickServo(svPk,Lele);
  /* ---- 커넥터 ---- */
  const cMain=pickConn(Ipeak,cells>=5||Ipeak>45), cPack=nPack>1?pickConn(Ipeak/nPack,true):null;
  const cFeed=pickConn(2*IlMax,false), cEscIn=pickConn(IlMax,false), cPush=pickConn(IpMax,false);
  const capV=cells<=4?35:(cells<=6?50:63);
  const capUF=(LfeedF+LfeedW+Math.max(Lfront,Lrear))>600?1000:470;
  /* ---- ESC 정격 확인 ---- */
  const escOkL=p.escLift>=1.3*IlMax, escOkP=p.escPush>=1.3*IpMax;
  /* ---- 붐·통로 채움률 ---- */
  const ar=d=>Math.PI*d*d/4;
  const fillF=(2*ar(wBr.od)*wBr.n+2*ar(SIG_OD))/ar(B.ID);
  const fillR=(2*ar(wBr.od)*wBr.n+2*ar(SIG_OD)+3*ar(sRud.od)*2)/ar(B.ID);   // 오른쪽 뒤: 방향타 + 승강타
  const bundle=2*ar(wFeed.od)*wFeed.n+4*ar(SIG_OD)+3*ar(sRud.od)*2+3*ar(sAil.od);   // 오른쪽(가장 많음): 전원 2 + ESC 신호 2쌍 + 방향타 + 승강타 + 보조익
  const condID=CONDUIT.find(d=>bundle/ar(d)<=0.40)||CONDUIT[CONDUIT.length-1];
  const condRoom=thk.t-2*G.print.tW-3;                                  // 외피·여유 빼고 들어갈 수 있는 지름
  const holeD=Math.ceil(Math.sqrt(4*(2*ar(wBr.od)*wBr.n+4*ar(SIG_OD)+6*ar(sRud.od))/Math.PI/0.6)/2)*2;   // 붐 진입 구멍
  /* ---- 나침반 거리: 전류가 흐르는 길 (x–z 평면, y = 0) ---- */
  const zSad=F.zSad;
  const paths=[
    {n:'배터리 → PDB 메인선',seg:[[F.bay.x2,zBat],[xP,zP]],need:100},
    {n:'PDB',seg:[[xP-pdbL/2,zP],[xP+pdbL/2,zP]],need:100},
    {n:'리프트 피드 (동체 안 → 뿌리)',seg:[[xP,zP],[xc,zP]],seg2:[[xc,zP],[xc,zSad]],need:100},
    {n:'리프트 피드 (날개 통로, y=0 지점)',seg:[[xc,zCond],[xc,zCond]],need:100},
    {n:'푸셔 전원선',seg:[[xP,zP],[c.esc.x1,zEscP]],need:100},
    {n:'푸셔 ESC',seg:[[c.esc.x1,zEscP],[c.esc.x2,zEscP]],need:150},
    {n:'푸셔 모터 (자석)',seg:[[F.L,P.z],[F.L+F.mount.gMot,P.z]],need:150}
  ];
  const dist=(gx,gz)=>paths.map(q=>{ let d=dSeg(gx,gz,q.seg[0][0],q.seg[0][1],q.seg[1][0],q.seg[1][1]); if(q.seg2) d=Math.min(d,dSeg(gx,gz,q.seg2[0][0],q.seg2[0][1],q.seg2[1][0],q.seg2[1][1])); return {n:q.n,d,need:q.need}; })
     .concat([{n:'리프트 모터 (가장 가까운 것, 자석)',d:Math.min(...[L.xf,L.xr].map(x=>Math.hypot(gx-x,W.yb,gz-(L.zProp-L.hMot/2)))),need:150}]);
  const zTopAt=x=>{ const t=thickAt(sec0,x); return t.t>0?t.zt:sec0.zMax; };
  const gpsZ=(h)=>zSad+h+5;                                            // GPS 퍽 중심 (마스트 끝 + 5)
  const minRatio=ds=>Math.min(...ds.map(q=>q.d/q.need));
  const gpsDesign={x:c.gps.x,h:c.gps.h,ds:dist(c.gps.x,gpsZ(c.gps.h))};
  gpsDesign.ok=minRatio(gpsDesign.ds)>=1;
  let gpsRec=null;
  const hMax=Math.max(c.gps.h+10,rnd(2.5*c.gps.h));
  for(let h=c.gps.h;h<=hMax&&!gpsRec;h+=5){
    let best=null;
    for(let x=rnd(W.xLE+0.05*W.cr);x<=W.xLE+0.95*W.cr;x+=5){
      if(gpsZ(h)-zTopAt(x)<20) continue;
      const ds=dist(x,gpsZ(h)); if(minRatio(ds)<1) continue;
      const cost=Math.abs(x-c.gps.x); if(!best||cost<best.cost) best={x,h,ds,cost};
    }
    if(best) gpsRec=best;
  }
  if(!gpsRec){ // 못 찾으면 가장 여유가 큰 곳
    let best=null; for(let x=rnd(W.xLE+0.05*W.cr);x<=W.xLE+0.95*W.cr;x+=5){ const ds=dist(x,gpsZ(hMax)), r=minRatio(ds); if(!best||r>best.r) best={x,h:hMax,ds,r}; }
    gpsRec=Object.assign(best,{fail:true});
  }
  gpsRec.ok=!gpsRec.fail; gpsRec.same=gpsDesign.ok;
  if(gpsDesign.ok) gpsRec={x:c.gps.x,h:c.gps.h,ds:gpsDesign.ds,ok:true,same:true};
  const Lgps=rnd((zTopAt(gpsRec.x)-zSad)+gpsRec.h+Math.abs(gpsRec.x-xFC)+(zSad-zFC)+60);
  const dFCpdb=Math.hypot(xFC-xP,zFC-zP);
  /* ---- 전력 예산 ---- */
  const Psv=Vs*IsvAvg, Pavi=(Pav+Psv)/0.85;
  const phases=[
    {n:'지상 대기 (모터 정지)',P:Pavi},
    {n:'호버 (리프트 4개)',P:4*p.PhovE+Pavi},
    {n:'천이 (리프트 호버 + 푸셔 최대)',P:4*p.PhovE+p.PpE+Pavi},
    {n:'순항 (푸셔만, '+nf(p.Vcr,1)+' m/s)',P:p.Pcr+Pavi},
    {n:'순간 최대 (리프트 4개 최대 + 푸셔 30 %)',P:Ipeak*Vb}
  ].map(q=>Object.assign(q,{I:q.P/Vb,C:q.P/Vb/(p.mAh/1000)}));
  const Euse=p.mAh/1000*Vb*0.8;
  const tHov=Euse/phases[1].P*60, tCr=Euse/phases[3].P*60;
  /* ---- 배선 무게 ---- */
  const wg=(w,len,k)=>w.gpm*w.n*len/1000*k;
  const sg=(w,len,k)=>w.gpm*len/1000*k;
  const mWire={
    lift:wg(wFeed,LfeedF+LfeedW,4)+wg(wBr,Lfront+Lrear,4)+wg(wPh,Lphase,12),
    main:wg(wMain,Lmain,2)+(wPack?wg(wPack,120,2*nPack):0)+wg(wPush,Lpush,2)+wg(wPm,Lpmot,3)+wg(wFuse,Lfuse,2),
    sig:4*3/1000*(LsigF+LsigR)+sg(sAil,Lail,3*2)+sg(sRud,Lrud,3*2)+sg(sRud,Lele,3)+0.004*(Lgps+300)*6,
    conn:(cMain.max>=90?20:10)*(nPack>1?2:1)+2*(cFeed.max>=60?9:4)+4*(cEscIn.max>=60?9:4)+(capUF>600?6:4)*4+12*1.2+2*8+10
  };
  mWire.total=mWire.lift+mWire.main+mWire.sig+mWire.conn;
  const itemG=key=>{const q=(p.items||[]).find(i=>i.n.indexOf(key)===0); return q?q.g:0;};
  mWire.budget=itemG('리프트 전원선')+itemG('배선·커넥터');
  return {cells,Vb,Vfull,Vmin,IlMax,IlHov,IlHovW,IpMax,IpCr,nServo,svPk,Vs,IsvPk,IsvAvg,becA,Iav5,Pav,IbrPk,fuseA,Ipeak,Ihov,nPack,packAh,Crec,
    xc,xFC,zFC,xP,zP,zP0,pdbL,pdbW,xBatC,zBat,xEscP,zEscP,xRx,zRx,drop,ym,xSvA,yJ,xSvT,zSvT,thk,zCond,
    Lmain,LfeedF,LfeedW,Lfront,Lrear,Lphase,Lpush,Lpmot,Lfuse,LfcRoot,LsigF,LsigR,Lail,Lrud,Lele,Lgps,
    wMain,wPack,wFeed,wBr,wPh,wPush,wPm,wFuse,sAil,sRud,cMain,cPack,cFeed,cEscIn,cPush,capV,capUF,escOkL,escOkP,
    fillF,fillR,bundle,condID,condRoom,holeD,gpsDesign,gpsRec,dFCpdb,phases,Euse,tHov,tCr,mWire};
}

/* =====================================================================
   SVG 도구 (자체 포함)
   ===================================================================== */
function Svg(W,H,title){ this.W=W; this.H=H; this.e=[]; if(title) this.e.push(`<text class="ttl" x="14" y="24">${esc(title)}</text>`); }
Svg.prototype={
  add(s){this.e.push(s);return this;},
  line(x1,y1,x2,y2,cls,sty){return this.add(`<line class="${cls||'ol'}" x1="${f1(x1)}" y1="${f1(y1)}" x2="${f1(x2)}" y2="${f1(y2)}"${sty?` style="${sty}"`:''}/>`);},
  pl(pts,cls,close,sty){ if(!pts.length) return this; return this.add(`<path class="${cls||'ol'}" d="${pts.map((q,i)=>(i?'L':'M')+f1(q[0])+' '+f1(q[1])).join('')}${close?'Z':''}"${sty?` style="${sty}"`:''}/>`);},
  rect(x,y,w,h,cls,rx,sty){return this.add(`<rect class="${cls||'ol'}" x="${f1(x)}" y="${f1(y)}" width="${f1(w)}" height="${f1(h)}" rx="${rx||0}"${sty?` style="${sty}"`:''}/>`);},
  circ(x,y,r,cls,sty){return this.add(`<circle class="${cls||'ol'}" cx="${f1(x)}" cy="${f1(y)}" r="${f1(Math.max(0.5,r))}"${sty?` style="${sty}"`:''}/>`);},
  txt(x,y,s,cls,a,sty){return this.add(`<text class="${cls||'lbl'}" x="${f1(x)}" y="${f1(y)}" text-anchor="${a||'middle'}" dominant-baseline="middle"${sty?` style="${sty}"`:''}>${esc(s)}</text>`);},
  /* 둥근 상자 + 제목 + 여러 줄 */
  blk(x,y,w,h,title,lines,cls){ this.rect(x,y,w,h,cls||'wr-blk',6); this.txt(x+w/2,y+16,title,'wr-bt'); (lines||[]).forEach((s,i)=>this.txt(x+w/2,y+35+i*16,s,'wr-bs')); return this; },
  /* 라벨 배경 박스 */
  tag(x,y,s,cls,a){ const w=[...String(s)].reduce((q,ch)=>q+(/[ᄀ-￿]/.test(ch)?12.5:7),0)+10; const x0=a==='start'?x-4:(a==='end'?x-w+4:x-w/2);
    this.rect(x0,y-10,w,20,'wr-tagbg',4); return this.txt(x,y,s,cls||'wr-tag',a||'middle'); },
  svg(){return `<svg class="dwg" viewBox="0 0 ${f1(this.W)} ${f1(this.H)}" style="max-width:${Math.ceil(this.W)}px" xmlns="http://www.w3.org/2000/svg"><defs>
<marker id="wrArr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="#334155"/></marker>
<marker id="wrArrB" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="#1d4ed8"/></marker>
<marker id="wrArrR" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0L10 5L0 10Z" fill="#c2410c"/></marker>
<marker id="wrArrC" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0L10 5L0 10Z" fill="#0369a1"/></marker>
</defs>${this.e.join('')}</svg>`;}
};
/* 전원선 굵기 → 그림 선 두께 */
const pw=w=>clamp(2+(16-w.awg)*0.45+(w.n-1)*1.2,1.6,7);

/* =====================================================================
   그림 1 : 배선 계통도
   ===================================================================== */
function drawSchematic(G,X){
  const p=G.parts, s=new Svg(1200,900,'그림 4-1. 배선 계통도 (전원 → 분배 → ESC·모터, 항전장비, 서보)');
  // 배터리
  s.blk(20,300,170,150,'배터리'+(X.nPack>1?' ×'+X.nPack+' 병렬':''),[`LiPo ${X.cells}S ${X.packAh} mAh`,`${nf(X.Vb,1)} V (만충 ${nf(X.Vfull,1)} V)`,`${X.Crec} C 이상`,`약 ${nf(p.mBat)} g`],'bat');
  // 전류센서
  s.blk(250,330,110,90,'전류센서',[`정격 ≥ ${up10(1.2*X.Ipeak)} A`,'→ FC CURR/VBAT'],'wr-blk');
  s.line(190,375,250,375,'wr-pw',`stroke-width:${pw(X.wMain)}`); s.tag(220,355,X.cMain.n.split(' ')[0],'wr-tagr');
  // 아밍 플러그 & PDB
  s.blk(390,250,100,70,'아밍 플러그',['+선 차단','(ESC 전원만)'],'wr-arm');
  s.pl([[360,360],[375,360],[375,285],[390,285]],'wr-pw',false,`stroke-width:${pw(X.wMain)}`);
  s.rect(520,50,90,460,'wr-pdb',6); s.txt(565,70,'PDB','wr-bt'); s.txt(565,90,'ESC 버스','wr-bs');
  s.txt(565,480,'+/− 패드','wr-bs');
  s.pl([[490,285],[520,285]],'wr-pw',false,`stroke-width:${pw(X.wMain)}`);
  s.tag(440,230,X.wMain.txt+' · '+nf(X.Ipeak)+' A 피크','wr-tagr');
  // ESC 행
  const rows=[{m:'M3',pos:'앞 왼쪽',y:70,side:'L',sv:7,rot:'CW'},{m:'M2',pos:'뒤 왼쪽',y:160,side:'L',sv:6,rot:'CCW'},{m:'M1',pos:'앞 오른쪽',y:265,side:'R',sv:5,rot:'CCW'},{m:'M4',pos:'뒤 오른쪽',y:355,side:'R',sv:8,rot:'CW'}];
  const conn=[{side:'L',y:115,lab:'왼쪽'},{side:'R',y:310,lab:'오른쪽'}];
  for(const cn of conn){
    s.line(610,cn.y,660,cn.y,'wr-pw',`stroke-width:${pw(X.wFeed)}`);
    s.rect(660,cn.y-26,62,52,'wr-con',4); s.txt(691,cn.y-8,'뿌리','wr-bs'); s.txt(691,cn.y+9,X.cFeed.n,'wr-bs');
    s.tag(636,cn.y-38,X.wFeed.txt,'wr-tagr');
    const rr=rows.filter(r=>r.side===cn.side);
    s.pl([[722,cn.y],[745,cn.y]],'wr-pw',false,`stroke-width:${pw(X.wFeed)}`);
    s.pl([[745,rr[0].y+18],[745,rr[1].y+18]],'wr-pw',false,`stroke-width:${pw(X.wBr)}`);
    s.circ(745,cn.y,3.5,'wr-dot');
  }
  for(const r of rows){
    const y=r.y;
    s.line(745,y+18,800,y+18,'wr-pw',`stroke-width:${pw(X.wBr)}`);
    s.add(`<g><line class="wr-cap" x1="780" y1="${y+8}" x2="780" y2="${y+28}"/><line class="wr-cap" x1="786" y1="${y+8}" x2="786" y2="${y+28}"/></g>`);
    s.rect(800,y,150,64,'esc',5);
    s.txt(875,y+16,'ESC '+r.m+' ('+r.pos+')','wr-bt'); s.txt(875,y+34,p.escLift+' A · 붐 '+(r.pos.indexOf('앞')===0?'N1':'N4')+' 아래','wr-bs'); s.txt(875,y+51,'신호 ← SERVO'+r.sv,'wr-bsb');
    for(let k=-1;k<=1;k++) s.line(950,y+32+k*8,1040,y+32+k*8,'wr-ph');
    s.circ(1070,y+32,28,'motor'); s.txt(1070,y+26,r.m,'wr-bt'); s.txt(1070,y+43,r.rot,'wr-bs');
    s.txt(1125,y+32,'리프트','wr-bs','start');
  }
  s.tag(995,48,X.wPh.txt+' 3상 · '+bullet(X.IlMax),'wr-tagr');
  s.tag(772,232,X.wBr.txt,'wr-tagr');
  s.txt(783,56,'C '+X.capUF+' µF '+X.capV+' V','wr-bsr');
  // 푸셔
  const yP=440;
  s.line(610,yP+18,800,yP+18,'wr-pw',`stroke-width:${pw(X.wPush)}`); s.tag(690,yP,X.wPush.txt+' · '+nf(X.IpMax)+' A','wr-tagr');
  s.rect(800,yP,150,64,'esc',5); s.txt(875,yP+16,'푸셔 ESC','wr-bt'); s.txt(875,yP+34,p.escPush+' A · 꼬리콘 안','wr-bs'); s.txt(875,yP+51,'신호 ← SERVO3','wr-bsb');
  for(let k=-1;k<=1;k++) s.line(950,yP+32+k*8,1040,yP+32+k*8,'wr-ph');
  s.circ(1070,yP+32,28,'motor'); s.txt(1070,yP+32,'푸셔','wr-bt');
  // 항전 가지: 전류센서 아래 → 퓨즈 → BEC, FC
  s.pl([[305,420],[305,560]],'wr-pw',false,'stroke-width:2');
  s.rect(280,560,50,26,'wr-fuse',4); s.txt(305,573,X.fuseA+' A','wr-bs');
  s.txt(340,573,'퓨즈','wr-bs','start');
  s.pl([[305,586],[305,620],[350,620]],'wr-pw',false,'stroke-width:2');
  s.blk(350,595,140,72,'BEC',[nf(X.Vs,1)+' V · '+X.becA+' A','서보 전용'],'wr-blk');
  s.pl([[305,620],[305,720],[560,720]],'wr-pw',false,'stroke-width:2'); s.tag(420,705,'VBAT '+X.wFuse.txt,'wr-tagr');
  // 서보
  s.blk(20,700,200,130,'서보 5개 ('+p.servoG+' g급)',['보조익 왼/오른 (SERVO1·9)','승강타 (SERVO2)','방향타 왼/오른 (SERVO4·10)','피크 '+nf(X.svPk,1)+' A/개']);
  s.pl([[420,667],[420,690],[200,690],[200,700]],'wr-sv',false); s.tag(300,680,'서보 레일 +'+nf(X.Vs,1)+' V','wr-tago');
  // FC
  s.rect(560,580,230,260,'box',8); s.txt(675,600,'FC (비행제어기)','wr-bt'); s.txt(675,620,'H743-WING 급, 출력 ≥ 10','wr-bs');
  ['SERVO1~4, 9~10 : 조종면·푸셔','SERVO5~8 : 리프트 M1~M4','UART : GPS · 수신기 · 텔레메트리','I2C : 나침반 · 대기속도계','CURR/VBAT : 전류센서','부저 · LED 패드'].forEach((t,i)=>s.txt(575,648+i*24,t,'wr-bs','start'));
  s.add(`<path d="M675 815 L675 790" stroke="#0f172a" stroke-width="2.4" marker-end="url(#wrArr)"/>`); s.txt(690,806,'앞(기수)','wr-bs','start');
  s.pl([[230,420],[230,470],[540,470],[540,600],[560,600]],'wr-sig',false); s.txt(245,484,'전류·전압 신호','wr-bsb','start');
  // FC → ESC 신호 버스
  s.pl([[765,580],[765,yP+56]],'wr-sig'); for(const r of rows.concat([{y:yP}])) s.pl([[765,r.y+56],[800,r.y+56]],'wr-sig');
  s.pl([[765,yP+56],[765,70+56]],'wr-sig');
  s.tag(708,545,'ESC 신호 5 (+GND 꼬음)','wr-tagb');
  // 서보 신호
  s.pl([[560,780],[240,780],[220,780]],'wr-sig'); s.tag(400,795,'서보 신호 5','wr-tagb');
  // 주변기기
  const per=[['GPS · 나침반','UART + I2C',560],['수신기 (ELRS)','UART (CRSF)',620],['텔레메트리','UART (MAVLink)',680],['대기속도계','I2C · 피토관',740],['부저 · LED','FC 패드',800]];
  per.forEach(([a,bb,y])=>{ s.rect(900,y-22,180,46,'wr-per',6); s.txt(990,y-7,a,'wr-bt'); s.txt(990,y+11,bb,'wr-bs'); s.line(790,y,900,y,'wr-sig'); });
  s.txt(1090,560,'≥ '+'100 mm','wr-bsr','start'); s.txt(1090,576,'전원선에서','wr-bsr','start');
  // 범례
  const ly=870; s.line(20,ly,60,ly,'wr-pw','stroke-width:4'); s.txt(66,ly,'전원 (+/− 한 쌍, 꼬아서)','wr-bs','start');
  s.line(250,ly,290,ly,'wr-ph'); s.txt(296,ly,'모터 3상','wr-bs','start');
  s.line(380,ly,420,ly,'wr-sig'); s.txt(426,ly,'신호 (GND 와 함께)','wr-bs','start');
  s.line(560,ly,600,ly,'wr-sv'); s.txt(606,ly,'서보 전원','wr-bs','start');
  s.add(`<g><line class="wr-cap" x1="700" y1="${ly-9}" x2="700" y2="${ly+9}"/><line class="wr-cap" x1="706" y1="${ly-9}" x2="706" y2="${ly+9}"/></g>`); s.txt(714,ly,'ESC 입력 콘덴서','wr-bs','start');
  return s.svg();
}

/* =====================================================================
   그림 2 : 배선 경로 평면도 (실제 형상, 기수 위)
   ===================================================================== */
function drawRouting(G,X){
  const W=G.wing,F=G.fus,B=G.boom,L=G.lift,T=G.tail,P=G.push,c=F.comp;
  const xmin=Math.min(0,L.xf-L.R)-30, xmax=Math.max(B.x1,P.x)+50;
  const padL=40,padR=40,padT=60,padB=70, Wpx=1150;
  const s0=(Wpx-padL-padR)/(W.b+40);
  const Hpx=(xmax-xmin)*s0+padT+padB;
  const s=new Svg(Wpx,Hpx,'그림 4-2. 배선 경로 평면도 (위에서 본 모습, 기수가 위) — 왼쪽: 전원선 · 오른쪽: 신호·서보선');
  const cx=Wpx/2, X_=y=>cx+y*s0, Y_=x=>padT+(x-xmin)*s0;
  const P_=(y,x)=>[X_(y),Y_(x)];
  // 기체
  const fusL=[],fusR=[]; for(let x=0;x<=F.L;x+=Math.max(4,F.L/80)){ fusL.push(P_(-F.wAt(x),x)); fusR.push(P_(F.wAt(x),x)); } fusL.push(P_(-F.wAt(F.L),F.L)); fusR.push(P_(F.wAt(F.L),F.L));
  const wing=[[-W.b/2,W.xLE],[W.b/2,W.xLE],[W.b/2,W.xLE+W.ct],[W.yb,W.xLE+W.cr],[-W.yb,W.xLE+W.cr],[-W.b/2,W.xLE+W.ct]].map(q=>P_(q[0],q[1]));
  s.pl(wing,'wing',true,'fill-opacity:.45');
  s.pl(fusL.concat(fusR.reverse()),'fus',true);
  for(const sy of[-1,1]){
    s.rect(X_(sy*W.yb)-B.OD*s0/2,Y_(B.x0),B.OD*s0,(B.x1-B.x0)*s0,'boom','0','fill-opacity:.35');
    for(const x of[L.xf,L.xr]){ s.circ(X_(sy*W.yb),Y_(x),L.R*s0,'prop','fill-opacity:.3'); s.circ(X_(sy*W.yb),Y_(x),L.motorD/2*s0,'motor'); }
  }
  s.rect(X_(-T.bs/2),Y_(T.xs),T.bs*s0,T.ch*s0,'tail','0','fill-opacity:.5');
  s.line(X_(-P.R),Y_(P.x),X_(P.R),Y_(P.x),'propl');
  // 구성품
  s.rect(X_(-F.W/2+10),Y_(F.bay.x1),(F.W-20)*s0,(F.bay.x2-F.bay.x1)*s0,'bat');
  s.rect(X_(-X.pdbW/2),Y_(X.xP-X.pdbL/2),X.pdbW*s0,X.pdbL*s0,'wr-pdb');
  s.rect(X_(-F.W/2+16),Y_(c.fc.x1),(F.W-32)*s0,(c.fc.x2-c.fc.x1)*s0,'box');
  s.rect(X_(-F.W/2+12),Y_(c.esc.x1),(F.W-24)*s0,(c.esc.x2-c.esc.x1)*s0,'esc');
  s.rect(X_(-F.W/2+16),Y_(c.rx.x1),(F.W-32)*s0,(c.rx.x2-c.rx.x1)*s0,'box');
  s.circ(X_(0),Y_(X.gpsRec.x),Math.max(6,25*s0),'wr-gps');
  s.line(X_(0),Y_(-40),X_(0),Y_(10),'wr-pit');
  // 루트 커넥터·조인트
  s.rect(X_(0)-7,Y_(X.xc)-7,14,14,'wr-con',2);
  // ESC 위치 (마운트 아래, 붐 바깥쪽으로 그려 표시)
  const escBox=(sy,x)=>{ s.rect(X_(sy*W.yb)+(sy>0?6:-6-18*1.0),Y_(x)-15,18,30,'esc',2); };
  // 전원선 (왼쪽 절반)
  const r=(pts,cls,sty)=>s.pl(pts.map(q=>P_(q[0],q[1])),cls,false,sty);
  const off=7/s0;   // 화면 7 px 만큼 붐에서 띄움
  r([[-6/s0,F.bay.x2],[-6/s0,X.xP-X.pdbL/2]],'wr-pw',`stroke-width:${pw(X.wMain)}`);
  r([[-X.pdbW/2,X.xP],[-X.pdbW/2-4/s0,X.xP],[-X.pdbW/2-4/s0,X.xc-off],[-W.yb+off,X.xc-off]],'wr-pw',`stroke-width:${pw(X.wFeed)}`);
  r([[X.pdbW/2,X.xP],[X.pdbW/2+3/s0,X.xP],[X.pdbW/2+3/s0,X.xc-off],[W.yb-off*1.6,X.xc-off]],'wr-pw',`stroke-width:${pw(X.wFeed)};stroke-opacity:.45`);
  r([[-W.yb+off,X.xc-off],[-W.yb+off,L.xf]],'wr-pw',`stroke-width:${pw(X.wBr)}`);
  r([[-W.yb+off,X.xc-off],[-W.yb+off,L.xr]],'wr-pw',`stroke-width:${pw(X.wBr)}`);
  r([[0,X.xP+X.pdbL/2],[0,c.esc.x1]],'wr-pw',`stroke-width:${pw(X.wPush)}`);
  r([[0,c.esc.x2],[0,F.L]],'wr-ph');
  escBox(-1,L.xf); escBox(-1,L.xr); escBox(1,L.xf); escBox(1,L.xr);
  // 신호·서보 (오른쪽 절반)
  r([[W.yb-off,X.xc+off],[W.yb-off,L.xf]],'wr-sig');
  r([[W.yb-off,X.xc+off],[W.yb-off,X.xSvT]],'wr-sig');
  r([[F.W/2-14,X.xFC],[F.W/2-14,X.xc+off],[W.yb-off,X.xc+off]],'wr-sig');
  r([[W.yb-off,X.xc+off],[X.yJ,X.xc+off],[X.ym,X.xc+off],[X.ym,X.xSvA]],'wr-sv');
  r([[W.yb-off,X.xSvT],[W.yb+off,X.xSvT]],'wr-sv');
  r([[-W.yb+off,X.xc+off],[-W.yb+off*2,X.xc+off],[-X.ym,X.xc+off],[-X.ym,X.xSvA]],'wr-sv','stroke-opacity:.45');
  r([[-W.yb+2*off,X.xc+off],[-W.yb+2*off,X.xSvT]],'wr-sig','stroke-opacity:.45');
  // 서보 위치
  for(const sy of[-1,1]){ s.rect(X_(sy*X.ym)-6,Y_(X.xSvA)-9,12,18,'wr-servo',2); s.rect(X_(sy*W.yb)+(sy>0?8:-20),Y_(X.xSvT)-9,12,18,'wr-servo',2); s.rect(X_(sy*X.yJ)-5,Y_(X.xc+off)-5,10,10,'wr-con',2); }
  s.rect(X_(W.yb)+22,Y_(X.xSvT)-9,12,18,'wr-servo',2);
  // 붐 진입 구멍
  for(const sy of[-1,1]) s.circ(X_(sy*W.yb),Y_(X.xc),4,'wr-hole');
  // 라벨 — 전원 (왼쪽)
  const lx=X_(-W.yb)-14;
  s.tag(lx,(Y_(L.xf)+Y_(X.xc))/2,'앞 ESC 전원 '+X.wBr.txt+' · '+m2(X.Lfront),'wr-tagr','end');
  s.tag(lx,(Y_(L.xr)+Y_(X.xc))/2,'뒤 ESC 전원 '+X.wBr.txt+' · '+m2(X.Lrear),'wr-tagr','end');
  s.tag((X_(-W.yb)+X_(-F.W/2))/2,Y_(X.xc)-off*s0-16,'피드 '+X.wFeed.txt+' · '+m2(X.LfeedF+X.LfeedW),'wr-tagr');
  s.tag(X_(-F.W/2)-8,(Y_(F.bay.x2)+Y_(X.xP))/2,'메인 '+X.wMain.txt+' · '+m2(X.Lmain),'wr-tagr','end');
  s.tag(X_(0),Y_(P.x)+20,'푸셔 전원 '+X.wPush.txt+' · '+m2(X.Lpush)+' (ESC 꼬리콘 안)','wr-tagr');
  s.tag(X_(-W.yb)-14,Y_(L.xf)-L.R*s0*0.55,'ESC M3 (N1 아래)','wr-tag','end');
  s.tag(X_(-W.yb)-14,Y_(L.xr)+L.R*s0*0.55,'ESC M2 (N4 아래)','wr-tag','end');
  // 라벨 — 신호 (오른쪽)
  const rx_=X_(W.yb)+14;
  s.tag(rx_,(Y_(L.xf)+Y_(X.xc))/2,'앞 ESC 신호 · '+m2(X.LsigF),'wr-tagb','start');
  s.tag(rx_,(Y_(X.xSvT)+Y_(X.xc))/2,'방향타·승강타 '+X.sRud.txt+' · '+m2(X.Lele),'wr-tagb','start');
  s.tag(X_(X.ym)+10,Y_(X.xSvA)+26,'보조익 서보 '+X.sAil.txt+' · '+m2(X.Lail),'wr-tago','start');
  s.tag(X_(X.yJ)+6,Y_(X.xc)-22,'패널 조인트 커넥터 y '+X.yJ,'wr-tag','start');
  s.tag(X_(0)+12,Y_(X.xc)+22,'뿌리 커넥터 x '+X.xc,'wr-tag','start');
  s.tag(X_(F.W/2)+10,Y_(X.gpsRec.x)-14,'GPS x '+X.gpsRec.x,'wr-tagg','start');
  s.tag(X_(0)+12,Y_(-28),'피토관','wr-tag','start');
  s.tag(X_(W.yb)+14,Y_(W.xLE+W.cr)+18,'붐 진입 구멍 Ø'+X.holeD+' (x '+X.xc+')','wr-tag','start');
  return s.svg();
}

/* =====================================================================
   그림 3 : 동체 측면 배치
   ===================================================================== */
function drawSide(G,X){
  const W=G.wing,F=G.fus,P=G.push,c=F.comp,B=G.boom;
  const gR=X.gpsRec, gD=X.gpsDesign;
  const u0=-80,u1=Math.max(F.L,P.x)+40;
  const zTop=Math.max(F.zSad+Math.max(gR.h,gD.h)+30,W.sec(0).zMax+20), zBot=F.zbMin-30;
  const Wpx=1150, pl=40,pr=40,pt=60,pb=50, s0=(Wpx-pl-pr)/(u1-u0), Hpx=(zTop-zBot)*s0+pt+pb;
  const s=new Svg(Wpx,Hpx,'그림 4-3. 동체 측면 — 전장품 위치와 동체 안 배선 (z = 0 기준선)');
  const X_=x=>pl+(x-u0)*s0, Y_=z=>pt+(zTop-z)*s0, P_=(x,z)=>[X_(x),Y_(z)];
  const top=[],bot=[]; for(let x=0;x<=F.L;x+=Math.max(3,F.L/120)){ top.push(P_(x,F.ztAt(x))); bot.push(P_(x,F.zbAt(x))); } top.push(P_(F.L,F.ztAt(F.L))); bot.push(P_(F.L,F.zbAt(F.L)));
  s.pl(top.concat(bot.reverse()),'fus',true);
  s.pl(W.sec(0).pts.map(q=>P_(q[0],q[1])),'wingg',true);
  s.line(X_(B.x0),Y_(B.z),X_(Math.min(B.x1,u1-10)),Y_(B.z),'boomh');
  const R=(x1,z1,x2,z2,cls,lab)=>{ s.rect(X_(x1),Y_(z2),(x2-x1)*s0,(z2-z1)*s0,cls); if(lab) s.txt(X_((x1+x2)/2),Y_((z1+z2)/2),lab,'lbls'); };
  R(c.bat.x1,c.bat.z1,c.bat.x2,c.bat.z2,'bat','배터리');
  R(X.xP-X.pdbL/2,X.zP0,X.xP+X.pdbL/2,X.zP0+12,'wr-pdb');
  R(c.fc.x1,c.fc.z1,c.fc.x2,c.fc.z2,'box','FC');
  R(c.rx.x1,c.rx.z1,c.rx.x2,c.rx.z2,'box','RX');
  R(c.esc.x1,c.esc.z1,c.esc.x2,c.esc.z2,'esc','ESC');
  s.rect(X_(F.L),Y_(P.z+P.motorD/2),(F.mount.gMot)*s0,P.motorD*s0,'motor');
  // 전원선
  const r=(pts,cls,sty)=>s.pl(pts.map(q=>P_(q[0],q[1])),cls,false,sty);
  r([[c.bat.x2,X.zBat],[c.bat.x2+F.cgRange*0.5,X.zBat],[X.xP-X.pdbL/2,X.zP]],'wr-pw',`stroke-width:${pw(X.wMain)}`);
  r([[X.xP+X.pdbL/2,X.zP],[X.xc,X.zP],[X.xc,F.zSad]],'wr-pw',`stroke-width:${pw(X.wFeed)}`);
  r([[X.xP+X.pdbL/2,X.zP-3],[c.esc.x1,X.zP-3],[c.esc.x1,X.zEscP]],'wr-pw',`stroke-width:${pw(X.wPush)}`);
  r([[c.esc.x2,X.zEscP],[F.L,P.z]],'wr-ph');
  // 신호
  r([[c.fc.x2,X.zFC],[X.xc+8,X.zFC],[X.xc+8,F.zSad]],'wr-sig');
  r([[c.fc.x1,X.zFC],[X.xRx,X.zFC],[X.xRx,c.rx.z2]],'wr-sig');
  r([[c.fc.x2,X.zFC+4],[X.xEscP,X.zFC+4],[X.xEscP,c.esc.z2]],'wr-sig');
  // 피토관
  const zn=(F.ztAt(5)+F.zbAt(5))/2;
  r([[-50,zn],[0,zn]],'wr-pit'); r([[0,zn],[30,zn],[c.fc.x1-25,X.zFC-6]],'wr-tube');
  s.rect(X_(c.fc.x1-25)-8,Y_(X.zFC-6)-6,16,12,'wr-per',2);
  // 루트 커넥터
  s.rect(X_(X.xc)-8,Y_(F.zSad)-8,16,10,'wr-con',2);
  // GPS (설계 / 권장)
  const mast=(x,h,cls,lab,dx,dy)=>{ const zt=F.zSad+h; s.line(X_(x),Y_(F.zSad+ (W.sec(0).zMax-F.zSad)*0.6),X_(x),Y_(zt),cls); s.rect(X_(x)-20*s0-6,Y_(zt+10),40*s0+12,10*s0+4,cls==='wr-mastg'?'wr-gps':'wr-gpso'); s.txt(X_(x)+dx,Y_(zt+6)+(dy||0),lab,cls==='wr-mastg'?'wr-bsg':'lbls',dx>0?'start':'end'); };
  if(!gR.same) mast(gD.x,gD.h,'wr-masto','설계 위치 (x '+gD.x+', 높이 '+gD.h+')',gD.x>=gR.x?30:-30,gD.x>=gR.x?18:0);
  mast(gR.x,gR.h,'wr-mastg',(gR.same?'GPS 마스트 x '+gR.x+', 높이 '+gR.h:'권장 GPS x '+gR.x+', 높이 '+gR.h),(!gR.same&&gD.x>=gR.x)?-30:30);
  // 라벨
  const T=(x,z,dx,dy,t,cls)=>{ s.add(`<polyline class="lead" points="${f1(X_(x))},${f1(Y_(z))} ${f1(X_(x)+dx)},${f1(Y_(z)+dy)}"/>`); s.tag(X_(x)+dx+(dx>=0?4:-4),Y_(z)+dy,t,cls||'wr-tag',dx>=0?'start':'end'); };
  T(X.xP,X.zP0+6,-30,62,'PDB x '+X.xP+' (바닥, FC IMU와 '+nf(X.dFCpdb)+' mm)','wr-tagr');
  T(-50,zn,10,-40,'피토관 (코 앞 50)');
  T(c.fc.x1-25,X.zFC-6,-20,-46,'대기속도 센서 (튜브 '+m2(c.fc.x1+5)+')');
  T(X.xc,F.zSad,40,-30,'날개 뿌리 커넥터 (전원 '+X.cFeed.n+' ×2 + 신호 8핀 ×2)');
  T(c.bat.x2,X.zBat,30,58,X.cMain.n.split(' ')[0]+' 메인 커넥터 (선 여유 ±'+F.cgRange+')','wr-tagr');
  T(F.L,P.z-P.motorD/2,-10,46,'푸셔 3상 '+X.wPm.txt+' · '+bullet(X.IpMax));
  return s.svg();
}

/* =====================================================================
   그림 4 : 모터 번호·회전 방향 (ArduPilot Quad X) + FC 방향
   ===================================================================== */
function drawMotors(G,X){
  const W=G.wing,F=G.fus,L=G.lift,B=G.boom,P=G.push,c=F.comp;
  const yb=W.yb, d=L.d, R=L.R;
  const spanY=yb+R+60, xa=L.xf-R-70, xb=L.xr+R+90;
  const Wpx=1000, s0=Math.min((Wpx-380)/(2*spanY),620/(xb-xa));
  const Hpx=(xb-xa)*s0+110;
  const s=new Svg(Wpx,Hpx,'그림 4-4. 리프트 모터 번호·회전 방향 (위에서 본 모습, 기수가 위) — ArduPilot Quad X');
  const cx=390, X_=y=>cx+y*s0, Y_=x=>70+(x-xa)*s0;
  // 기체 윤곽
  const fl=[],fr=[]; for(let x=0;x<=F.L;x+=F.L/60){ fl.push([X_(-F.wAt(x)),Y_(x)]); fr.push([X_(F.wAt(x)),Y_(x)]); }
  s.pl(fl.concat(fr.reverse()),'fus',true);
  s.pl([[-Math.min(W.b/2,spanY+40),W.xLE],[Math.min(W.b/2,spanY+40),W.xLE],[Math.min(W.b/2,spanY+40),W.xLE+W.chord(Math.min(W.b/2,spanY+40))],[yb,W.xLE+W.cr],[-yb,W.xLE+W.cr],[-Math.min(W.b/2,spanY+40),W.xLE+W.chord(Math.min(W.b/2,spanY+40))]].map(q=>[X_(q[0]),Y_(q[1])]),'wing',true,'fill-opacity:.35');
  for(const sy of[-1,1]) s.rect(X_(sy*yb)-B.OD*s0/2,Y_(Math.max(B.x0,xa)),B.OD*s0,(Math.min(B.x1,xb)-Math.max(B.x0,xa))*s0,'boom','0','fill-opacity:.5');
  const M=[{m:'M1',y:yb,x:L.xf,rot:'CCW',sv:5,t:'A',pos:'앞 오른쪽'},{m:'M2',y:-yb,x:L.xr,rot:'CCW',sv:6,t:'C',pos:'뒤 왼쪽'},{m:'M3',y:-yb,x:L.xf,rot:'CW',sv:7,t:'D',pos:'앞 왼쪽'},{m:'M4',y:yb,x:L.xr,rot:'CW',sv:8,t:'B',pos:'뒤 오른쪽'}];
  for(const m of M){
    const px=X_(m.y), py=Y_(m.x), rr=R*s0, cw=m.rot==='CW';
    s.circ(px,py,rr,cw?'wr-cw':'wr-ccw');
    s.circ(px,py,L.motorD/2*s0+3,'motor');
    // 회전 화살표 (호)
    const ra=rr*0.78, a0=cw?200:340, a1=cw?340:200, A=a=>a*Math.PI/180;
    const sx=px+ra*Math.cos(A(a0)), sy_=py+ra*Math.sin(A(a0)), ex=px+ra*Math.cos(A(a1)), ey=py+ra*Math.sin(A(a1));
    s.add(`<path d="M${f1(sx)} ${f1(sy_)} A${f1(ra)} ${f1(ra)} 0 0 ${cw?1:0} ${f1(ex)} ${f1(ey)}" fill="none" stroke="${cw?'#0369a1':'#c2410c'}" stroke-width="3" marker-end="url(#${cw?'wrArrC':'wrArrR'})"/>`);
    const ia=m.y>0?'end':'start', io_=L.motorD/2*s0+10, ix=px+(m.y>0?-io_:io_); s.txt(ix,py-10,m.m,'wr-big',ia); s.txt(ix,py+10,m.rot,'wr-bt',ia); s.txt(ix,py+26,m.rot==='CW'?'시계':'반시계','wr-bs',ia);
    const tx=m.y>0?px+rr+12:px-rr-12, an=m.y>0?'start':'end';
    s.txt(tx,py-24,m.m+' · '+m.pos,'wr-bt',an); s.txt(tx,py-6,'SERVO'+m.sv+' (Motor'+m.m.slice(1)+')','wr-bs',an);
    s.txt(tx,py+12,'프롭: '+(cw?'CW용 (R 표시)':'CCW용 (일반)'),'wr-bs',an); s.txt(tx,py+30,'모터 테스트 '+m.t+' 순서','wr-bs',an);
    // 바깥쪽 기울임
    const ox=m.y>0?1:-1; s.add(`<line x1="${f1(px+ox*(L.motorD/2*s0+4))}" y1="${f1(py)}" x2="${f1(px+ox*(L.motorD/2*s0+26))}" y2="${f1(py)}" stroke="#15803d" stroke-width="2.4" marker-end="url(#wrArr)"/>`);
  }
  // 푸셔
  s.line(X_(-P.R),Y_(P.x),X_(P.R),Y_(P.x),'propl'); s.txt(X_(P.R)+10,Y_(P.x),'푸셔 · SERVO3 (Throttle)','wr-bs','start');
  // FC
  const fcx=X_(0), fcy=Y_((c.fc.x1+c.fc.x2)/2), fw=Math.max(26,(F.W-36)*s0);
  s.rect(fcx-fw/2,fcy-fw/2,fw,fw,'box',3);
  s.add(`<line x1="${f1(fcx)}" y1="${f1(fcy+fw/2-4)}" x2="${f1(fcx)}" y2="${f1(fcy-fw/2+2)}" stroke="#0f172a" stroke-width="2.6" marker-end="url(#wrArr)"/>`);
  s.txt(fcx,fcy+fw/2+14,'FC 화살표 → 기수','wr-bs');
  s.add(`<line x1="${f1(Wpx-60)}" y1="120" x2="${f1(Wpx-60)}" y2="70" stroke="#0f172a" stroke-width="3" marker-end="url(#wrArr)"/>`); s.txt(Wpx-60,140,'앞(기수)','wr-bt');
  s.txt(Wpx-60,Hpx-46,'초록 화살표 = 마운트','wr-bsg'); s.txt(Wpx-60,Hpx-30,'바깥쪽 3° 기울임','wr-bsg');
  s.add(`<line x1="${f1(X_(yb)+R*s0+185)}" y1="${f1(Y_(L.xf))}" x2="${f1(X_(yb)+R*s0+185)}" y2="${f1(Y_(L.xr))}" class="dimln"/>`);
  s.tag(X_(yb)+R*s0+185,(Y_(L.xf)+Y_(L.xr))/2,'앞뒤 '+(2*d),'wr-tag');
  s.line(X_(-yb),Y_(xa)+18,X_(yb),Y_(xa)+18,'dimln'); s.tag(X_(0),Y_(xa)+18,'좌우 '+(2*yb),'wr-tag');
  return s.svg();
}

/* =====================================================================
   render_wiring(G, inputs)
   ===================================================================== */
function render_wiring(G,inputs){
  const X=computeWiring(G), p=G.parts, W=G.wing, F=G.fus, L=G.lift, B=G.boom, A=G.aero, T=G.tail;
  const css=`<style>
.wr .wr-blk{fill:#f8fafc;stroke:#334155;stroke-width:1.3}.wr .wr-arm{fill:#fff7ed;stroke:#c2410c;stroke-width:1.6}
.wr .wr-pdb{fill:#fee2e2;stroke:#991b1b;stroke-width:1.6}.wr .wr-con{fill:#fde68a;stroke:#92400e;stroke-width:1.3}
.wr .wr-per{fill:#eff6ff;stroke:#1d4ed8;stroke-width:1.2}.wr .wr-fuse{fill:#fff;stroke:#b91c1c;stroke-width:1.6}
.wr .wr-pw{fill:none;stroke:#dc2626;stroke-linejoin:round;stroke-linecap:round}.wr .wr-ph{fill:none;stroke:#7c2d12;stroke-width:1.4}
.wr .wr-sig{fill:none;stroke:#1d4ed8;stroke-width:1.6;stroke-dasharray:6 3}.wr .wr-sv{fill:none;stroke:#ea580c;stroke-width:1.8;stroke-dasharray:2 3}
.wr .wr-cap{stroke:#0f172a;stroke-width:2.2}.wr .wr-dot{fill:#dc2626}
.wr .wr-tube{fill:none;stroke:#64748b;stroke-width:1.6;stroke-dasharray:3 2}.wr .wr-pit{fill:none;stroke:#334155;stroke-width:3}
.wr .wr-gps{fill:#bbf7d0;stroke:#15803d;stroke-width:1.6}.wr .wr-gpso{fill:#f1f5f9;stroke:#94a3b8;stroke-width:1.2;stroke-dasharray:3 2}
.wr .wr-mastg{stroke:#15803d;stroke-width:2.4}.wr .wr-masto{stroke:#94a3b8;stroke-width:1.6;stroke-dasharray:4 3}
.wr .wr-servo{fill:#fed7aa;stroke:#9a3412;stroke-width:1.1}.wr .wr-hole{fill:#fff;stroke:#0f172a;stroke-width:1.6}
.wr .wr-cw{fill:rgba(3,105,161,.10);stroke:#0369a1;stroke-width:1.6;stroke-dasharray:7 4}.wr .wr-ccw{fill:rgba(194,65,12,.10);stroke:#c2410c;stroke-width:1.6;stroke-dasharray:7 4}
.wr .wr-bt{fill:#0f172a;font-size:13.5px;font-weight:700}.wr .wr-bs{fill:#374151;font-size:12px}.wr .wr-bsb{fill:#1d4ed8;font-size:12px}
.wr .wr-bsr{fill:#b91c1c;font-size:11.5px;font-weight:700}.wr .wr-bsg{fill:#15803d;font-size:12.5px;font-weight:700}.wr .wr-big{fill:#0f172a;font-size:20px;font-weight:800}
.wr .wr-tagbg{fill:#fff;fill-opacity:.93;stroke:#cbd5e1;stroke-width:.8}.wr .wr-tag{fill:#111827;font-size:12px}
.wr .wr-tagr{fill:#b91c1c;font-size:12px;font-weight:700}.wr .wr-tagb{fill:#1d4ed8;font-size:12px;font-weight:700}
.wr .wr-tago{fill:#c2410c;font-size:12px;font-weight:700}.wr .wr-tagg{fill:#15803d;font-size:12px;font-weight:700}
.wr .wr-param{font-family:Consolas,"D2Coding",monospace;font-size:13px;background:#0f172a;color:#e2e8f0;border-radius:8px;padding:10px 14px;white-space:pre-wrap;line-height:1.5}
.wr td{text-align:left}.wr .wr-two{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:12px}
.wr ul.wr-chk{list-style:none;padding-left:4px}.wr ul.wr-chk li{margin:0 0 6px;padding-left:26px;position:relative}
.wr ul.wr-chk li:before{content:"";position:absolute;left:0;top:3px;width:15px;height:15px;border:2px solid #475569;border-radius:3px;background:#fff}
.wr .wr-warn{border-left:5px solid #b91c1c;background:#fef2f2;padding:8px 12px;border-radius:6px;margin:8px 0}
.wr .wr-tip{border-left:5px solid #1d4ed8;background:#eff6ff;padding:8px 12px;border-radius:6px;margin:8px 0}
</style>`;
  /* ---- 요약 카드 ---- */
  const card=(k,v,sub,cls)=>`<div class="card ${cls||''}"><div class="k">${k}</div><div class="v">${v}</div><div class="s">${sub||''}</div></div>`;
  let h=`<div class="wr">${css}
<p class="note">이 단계는 <b>기체 조립(3단계)이 끝난 뒤, 첫 시험비행 전</b>에 하는 전기 작업입니다. 숫자는 모두 이 설계도(날개폭 ${W.b} mm, VTOL ${G.I.mVtol} kg, ${X.cells}S)의 계산값에서 나오며, 위쪽 입력을 바꾸면 다시 계산됩니다. 단, <b>붐 안으로 지나가는 선과 당김줄은 붐을 붐 리브(노드블록)에 접착하기 전에</b> 넣어야 하므로 3단계 중에 4-10의 1~3번을 먼저 하세요.</p>
<div class="cards">
${card('배터리',X.cells+'S '+(X.nPack>1?X.nPack+'×':'')+X.packAh+' mAh',nf(X.Vb,1)+' V, '+X.Crec+' C 이상','g')}
${card('순간 최대 전류',nf(X.Ipeak)+' A','호버 평균 '+nf(X.Ihov,1)+' A','a')}
${card('메인 커넥터',X.cMain.n.split(' ')[0],'메인선 '+X.wMain.txt,'g')}
${card('붐 피드 (한쪽)',X.wFeed.txt,nf(2*X.IlMax,1)+' A · '+X.cFeed.n+' (날개 뿌리)','g')}
${card('리프트 ESC',p.escLift+' A ×4','모터당 최대 '+nf(X.IlMax,1)+' A',X.escOkL?'g':'r')}
${card('서보 BEC',nf(X.Vs,1)+' V '+X.becA+' A','서보 5개 피크 합 '+nf(X.IsvPk,1)+' A','g')}
${card('항전 퓨즈',X.fuseA+' A','FC·BEC 가지만 (모터선엔 없음)','g')}
${card('GPS 마스트',(X.gpsRec.same?'설계대로':'x '+X.gpsRec.x+' · h '+X.gpsRec.h),X.gpsRec.same?'전원선과 거리 충분':'설계 위치는 전원선에 가까움',X.gpsRec.same?'g':'a')}
</div>`;
  /* ---- 4-1 계통도 ---- */
  h+=`<h3>4-1. 배선 계통도</h3>`+drawSchematic(G,X)+
  `<p class="cap">빨간 굵은 선 = 전원(+/− 한 쌍, 그림 선 두께 ∝ 선 굵기), 파란 점선 = 신호, 주황 점선 = 서보 전원. 배터리 → 전류센서 → (1) <b>아밍 플러그</b> → PDB → 리프트 ESC 4개·푸셔 ESC, (2) <b>${X.fuseA} A 퓨즈</b> → FC 전원·서보 BEC. 아밍 플러그를 빼면 모터 쪽 전원만 끊기고 FC·GPS·텔레메트리는 켜진 채로 남습니다. FC 보드에 PDB·전류센서·서보 BEC가 내장된 경우(H743-WING 계열) 그 보드 정격이 표의 값 이상인지 확인하고 해당 블록을 보드로 대신합니다.</p>`;
  /* ---- 4-2 전류·선 굵기 표 ---- */
  const seg=(no,name,I,w,len,qty,conn,note)=>`<tr><td>${no}</td><td class="l">${name}</td><td>${nf(I,1)}</td><td><b>${w.txt}</b></td><td>${len}</td><td><b>${up10(len+50)}</b></td><td>${qty}</td><td class="l">${conn}</td><td>${w.drop!=null?nf(w.drop,2)+' V ('+nf(w.dropPct!=null?w.dropPct:100*w.drop/X.Vb,1)+' %)':'–'}</td><td class="l">${note||''}</td></tr>`;
  h+=`<h3>4-2. 전류 · 선 굵기 · 커넥터 · 자를 길이</h3>
<p class="note">선 굵기는 <b>순간 최대 전류에서 허용전류(실리콘선, 튜브 안) 이상</b>이면서 <b>왕복 전압강하</b>가 메인·푸셔 ≤ 2 %, 붐 피드 ≤ 2.5 %, 붐 분기 ≤ 1.5 %가 되는 가장 가는 선입니다. “자를 길이” = 경로 길이 + 50 mm(납땜·여유), 10 mm 올림. 전원선은 +/− 두 가닥을 <b>함께 꼬아서</b>(10 cm에 3~4회) 지나가게 하세요(나침반 간섭·전압 스파이크 감소).</p>
<div class="tw"><table><tr><th>#</th><th class="l">구간</th><th>피크 A</th><th>선 굵기</th><th>경로 mm</th><th>자를 길이</th><th>가닥 수</th><th class="l">커넥터·끝 처리</th><th>전압강하</th><th class="l">메모</th></tr>`+
  (X.nPack>1?seg('0','배터리 '+X.nPack+'개 병렬 하네스 (팩마다)',X.Ipeak/X.nPack,X.wPack,120,X.nPack*2,X.cPack.n+' → 병렬 Y','같은 셀 수·용량·전압 팩만 병렬'):'')+
  seg(1,'배터리 → 전류센서 → PDB (메인)',X.Ipeak,X.wMain,X.Lmain,2,X.cMain.n+' (배터리 쪽) · PDB 납땜','배터리를 ±'+F.cgRange+' mm 밀 수 있게 여유 포함')+
  seg(2,'PDB → 날개 뿌리 커넥터 (동체 안, 좌·우)',2*X.IlMax,X.wFeed,X.LfeedF,4,'PDB 납땜 → '+X.cFeed.n+' (동체 쪽 암)','날개를 떼어낼 때 분리')+
  seg(3,'뿌리 커넥터 → 붐 진입 (날개 통로, 좌·우)',2*X.IlMax,X.wFeed,X.LfeedW,4,X.cFeed.n+' (날개 쪽 수) → 붐 안 분기 납땜','분기점은 열수축 2겹 + 붐 리브 안')+
  seg(4,'붐 안 분기 → 앞 ESC (N1)',X.IlMax,X.wBr,X.Lfront,4,'분기 납땜 → '+X.cEscIn.n+' (ESC 교체용)','ESC 입력에 콘덴서 '+X.capUF+' µF '+X.capV+' V')+
  seg(5,'붐 안 분기 → 뒤 ESC (N4)',X.IlMax,X.wBr,X.Lrear,4,'분기 납땜 → '+X.cEscIn.n,'')+
  seg(6,'리프트 ESC → 모터 3상',X.IlMax,X.wPh,X.Lphase,12,bullet(X.IlMax),'모터 기본선이 짧으면 연장, 길면 자름')+
  seg(7,'PDB → 푸셔 ESC',X.IpMax,X.wPush,X.Lpush,2,'PDB 납땜 → '+X.cPush.n,'꼬리콘 안 바닥을 따라')+
  seg(8,'푸셔 ESC → 모터 3상',X.IpMax,X.wPm,X.Lpmot,3,bullet(X.IpMax)+' (방화벽 관통 그로밋)','')+
  seg(9,'전류센서 뒤 → 퓨즈 → FC·BEC',X.fuseA,X.wFuse,X.Lfuse,2,'미니 블레이드 퓨즈 '+X.fuseA+' A','아밍 플러그 <b>앞</b>에서 분기')+
  `</table></div>
<div class="tw"><table><tr><th class="l">신호·서보선</th><th>경로 mm</th><th>자를 길이</th><th>선</th><th>수량</th><th class="l">메모</th></tr>
<tr><td class="l">FC → 앞 리프트 ESC 신호</td><td>${X.LsigF}</td><td><b>${up10(X.LsigF+50)}</b></td><td>26 AWG 2심 꼬음 (신호+GND)</td><td>2</td><td class="l">ESC 신호선은 반드시 GND와 함께 꼬아서. 길이 > 40 cm → DShot300 이하 또는 일반 PWM</td></tr>
<tr><td class="l">FC → 뒤 리프트 ESC 신호</td><td>${X.LsigR}</td><td><b>${up10(X.LsigR+50)}</b></td><td>26 AWG 2심 꼬음</td><td>2</td><td class="l">ESC의 BEC 빨간선(+5 V)은 빼서 절연</td></tr>
<tr><td class="l">FC → 보조익 서보 (좌·우)</td><td>${X.Lail}</td><td><b>${up10(X.Lail+50)}</b></td><td>${X.sAil.txt} 3심</td><td>2</td><td class="l">패널 조인트(y ${X.yJ})에서 서보 커넥터 + 안전 클립, 피크 강하 ${nf(X.sAil.drop,2)} V</td></tr>
<tr><td class="l">FC → 방향타 서보 (핀 안, 좌·우)</td><td>${X.Lrud}</td><td><b>${up10(X.Lrud+50)}</b></td><td>${X.sRud.txt} 3심</td><td>2</td><td class="l">붐 안을 지나 N5 조인트블록 구멍으로 핀에 들어감</td></tr>
<tr><td class="l">FC → 승강타 서보 (오른쪽 핀)</td><td>${X.Lele}</td><td><b>${up10(X.Lele+50)}</b></td><td>${X.sRud.txt} 3심</td><td>1</td><td class="l">피크 강하 ${nf(X.sRud.drop,2)} V (≤ 0.3 V)</td></tr>
<tr><td class="l">FC → GPS·나침반 (마스트)</td><td>${X.Lgps}</td><td><b>${up10(X.Lgps+50)}</b></td><td>GPS 기본 케이블 (JST-GH 6핀)</td><td>1</td><td class="l">날개 위 마스트 → 날개 뿌리 구멍 → FC. 모자라면 실드 연장선</td></tr>
<tr><td class="l">FC → 수신기 · 텔레메트리</td><td>${rnd(Math.abs(X.xFC-X.xRx)+60)}</td><td><b>${up10(Math.abs(X.xFC-X.xRx)+110)}</b></td><td>JST-GH 4핀</td><td>2</td><td class="l">안테나는 동체 밖, 두 안테나를 90°로</td></tr>
<tr><td class="l">피토관 → 대기속도 센서 (실리콘 튜브)</td><td>${rnd(G.fus.comp.fc.x1+25)}</td><td><b>${up10(G.fus.comp.fc.x1+75)}</b></td><td>안지름 2 mm 튜브 ×2</td><td>2</td><td class="l">센서는 FC 옆 (I2C 선 ≤ 15 cm). 꺾이지 않게 동체 벽에 클립</td></tr>
</table></div>
<p class="note">ESC 정격 확인: 리프트 ${p.escLift} A / 최대 ${nf(X.IlMax,1)} A ${st(X.escOkL?'g':'r')} · 푸셔 ${p.escPush} A / 최대 ${nf(X.IpMax,1)} A ${st(X.escOkP?'g':'r')} (ESC 정격 ≥ 1.3 × 최대전류). 커넥터 정격(순간): XT30 30 A · XT60 60 A · XT90 90 A · AS150 150 A.</p>`;
  /* ---- 4-3 경로 평면도 ---- */
  h+=`<h3>4-3. 배선 경로와 길이 (평면도)</h3>`+drawRouting(G,X)+
  `<p class="cap">왼쪽 날개에는 전원선, 오른쪽 날개에는 신호·서보선만 표시했습니다 (실제로는 양쪽 다 같은 구성, 오른쪽에만 승강타 서보 추가). 노란 사각형 = 커넥터, 흰 원 = 붐 진입 구멍, 작은 빨간 상자 = 리프트 ESC(모터 마운트 아래).</p>
<div class="tw"><table><tr><th class="l">경로 구간</th><th>위치</th><th class="l">작업 방법</th></tr>
<tr><td class="l">동체 안 (배터리 → PDB → 뿌리)</td><td>x ${F.bay.x2} → ${X.xP} → ${X.xc}</td><td class="l">PDB는 바닥판(z ≈ ${X.zP0})에 M3 나일론 스페이서로, 전원선은 <b>동체 왼쪽 벽</b>, 신호선은 <b>오른쪽 벽</b>을 따라 (서로 ≥ 20 mm)</td></tr>
<tr><td class="l">날개 통로 (뿌리 → 붐)</td><td>x = ${X.xc} (주스파 ${rnd(W.xTube)}와 뒤스파 ${rnd(W.xRear)} 사이), z ≈ ${X.zCond}</td><td class="l">안지름 <b>${X.condID} mm</b> 통로(빨대·PTFE 튜브) — 그 자리 날개 두께 ${nf(X.thk.t,1)} mm, 들어갈 수 있는 지름 ${nf(X.condRoom,1)} mm ${st(X.condID+1<=X.condRoom?'g':(X.condID+1<=X.condRoom+3?'a':'r'))}. 날개 출력물에 미리 구멍을 모델링(Fusion: 루트 단면에서 y 방향 원 돌출 잘라내기)</td></tr>
<tr><td class="l">붐 진입</td><td>x ${X.xc}, y ±${W.yb} (붐 리브 안)</td><td class="l">붐 옆면 위쪽에 Ø${X.holeD} 구멍 (붐 외경 ${B.OD}의 ${nf(100*X.holeD/B.OD)} %${X.holeD>0.4*B.OD?' → 크면 타원 구멍 2개로 나눔':''}), 모서리 사포 + 고무 그로밋/열수축. 구멍은 N2·N3 클램프 사이(굽힘 모멘트가 낮은 곳)</td></tr>
<tr><td class="l">붐 안 (앞·뒤)</td><td>앞 ${nf(X.xc-L.xf)} mm · 뒤 ${nf(L.xr-X.xc)} mm, 붐 안지름 ${B.ID}</td><td class="l">채움률 앞 ${nf(100*X.fillF)} % ${st(X.fillF<=0.35?'g':(X.fillF<=0.5?'a':'r'))} · 뒤(오른쪽) ${nf(100*X.fillR)} % ${st(X.fillR<=0.35?'g':(X.fillR<=0.5?'a':'r'))} (≤ 35 % 양호). 붐 접착 전에 당김줄(낚싯줄 2가닥) 넣어 두기</td></tr>
<tr><td class="l">붐 → ESC → 모터</td><td>N1 x ${L.xf} · N4 x ${L.xr}</td><td class="l">마운트 바로 뒤 붐 아랫면에 구멍 Ø${Math.max(6,Math.ceil(X.wBr.od*2+2))}, ESC는 붐 아래에 케이블타이 2개 + 방진 테이프 (프롭 바람으로 냉각)</td></tr>
<tr><td class="l">붐 → 꼬리 서보</td><td>N5 x ${rnd(T.xFinTE-T.jointL)} → 서보 x ${X.xSvT}, z ${X.zSvT}</td><td class="l">조인트블록 위쪽 Ø6 구멍으로 핀 뿌리에 들어감. 핀 안 서보 자리까지 ${nf(0.4*T.hf)} mm</td></tr>
</table></div>`;
  /* ---- 4-4 측면 ---- */
  h+=`<h3>4-4. 동체 안 배치 (측면)</h3>`+drawSide(G,X)+
  `<p class="cap">배터리 위에 FC 선반, PDB는 FC 앞쪽 바닥(FC IMU와 ${nf(X.dFCpdb)} mm). 피토관은 코 앞 50 mm 이상 내밀어 프롭 바람·동체 경계층을 피하고, 튜브로 FC 옆 센서까지 연결합니다. 긴 회색 점선 = 붐 높이(z ${G.boom.z}, y = ±${W.yb}). 회색 점선 마스트 = 설계 본문의 GPS 위치, 초록 = 이 단계의 권장 위치.</p>`;
  /* ---- 4-5 모터 번호 ---- */
  h+=`<h3>4-5. 모터 번호 · 회전 방향 · FC 방향</h3>`+drawMotors(G,X)+
  `<div class="tw"><table><tr><th>모터</th><th class="l">위치 (x, y)</th><th>회전 (위에서)</th><th>프롭</th><th>FC 출력</th><th>SERVOn_FUNCTION</th><th>모터 테스트</th><th class="l">ESC 위치</th></tr>
<tr><td><b>M1</b></td><td class="l">앞 오른쪽 (${L.xf}, +${W.yb})</td><td>반시계 CCW</td><td>CCW용</td><td>SERVO5</td><td>33</td><td>A</td><td class="l">오른쪽 붐 N1 아래</td></tr>
<tr><td><b>M2</b></td><td class="l">뒤 왼쪽 (${L.xr}, −${W.yb})</td><td>반시계 CCW</td><td>CCW용</td><td>SERVO6</td><td>34</td><td>C</td><td class="l">왼쪽 붐 N4 아래</td></tr>
<tr><td><b>M3</b></td><td class="l">앞 왼쪽 (${L.xf}, −${W.yb})</td><td>시계 CW</td><td>CW용</td><td>SERVO7</td><td>35</td><td>D</td><td class="l">왼쪽 붐 N1 아래</td></tr>
<tr><td><b>M4</b></td><td class="l">뒤 오른쪽 (${L.xr}, +${W.yb})</td><td>시계 CW</td><td>CW용</td><td>SERVO8</td><td>36</td><td>B</td><td class="l">오른쪽 붐 N4 아래</td></tr></table></div>
<p class="note">ArduPilot 모터 테스트(Mission Planner → 설정 → 선택 하드웨어 → Motor Test)는 <b>A = 앞 오른쪽부터 시계방향</b>(A M1 → B M4 → C M2 → D M3)으로 돌립니다. 테스트 순서와 위치가 다르면 SERVOn_FUNCTION 또는 신호선을 바꾸고, 회전 방향이 반대면 <b>모터 3상 선 중 아무 2가닥을 맞바꾸거나</b> ESC 설정에서 반전합니다. 리프트 모터 간격이 앞뒤 ${2*L.d} × 좌우 ${2*W.yb} mm 직사각형이라도 Quad X(Q_FRAME_TYPE = 1)를 그대로 씁니다 (피치·롤 게인은 따로 튜닝). 마운트 바깥쪽 3° 기울임은 이 회전 방향일 때만 요 조종력을 키웁니다.</p>
<div class="wr-tip"><b>FC 방향:</b> FC 화살표가 <b>기수(−x) 쪽</b>을 향하게, 부품면이 위로 오게 설치 → <span class="mono">AHRS_ORIENTATION = 0</span>. 위치는 x ${G.fus.comp.fc.x1}~${G.fus.comp.fc.x2} (CG x ${A.xCG} 근처 — IMU가 CG에 가까울수록 좋음), 방진 겔 패드 4개. 다른 방향으로 놓으면 Mission Planner의 가속도 보정 전에 AHRS_ORIENTATION 을 먼저 바꿉니다. GPS 모듈 화살표도 기수 방향 → <span class="mono">COMPASS_ORIENT = 0</span> (자동 감지되면 그대로).</div>`;
  /* ---- 4-6 출력 배정·파라미터 ---- */
  h+=`<h3>4-6. FC 출력 배정 · 포트 · 배선 관련 ArduPilot 파라미터</h3>
<div class="wr-two"><div class="tw"><table><tr><th>FC 출력</th><th class="l">연결</th><th>FUNCTION</th><th class="l">비고</th></tr>
<tr><td>SERVO1</td><td class="l">보조익 왼쪽</td><td>4</td><td class="l">Aileron</td></tr>
<tr><td>SERVO2</td><td class="l">승강타</td><td>19</td><td class="l">Elevator (오른쪽 핀)</td></tr>
<tr><td>SERVO3</td><td class="l">푸셔 ESC</td><td>70</td><td class="l">Throttle</td></tr>
<tr><td>SERVO4</td><td class="l">방향타 왼쪽</td><td>21</td><td class="l">Rudder</td></tr>
<tr><td>SERVO5~8</td><td class="l">리프트 ESC M1~M4</td><td>33~36</td><td class="l">한 타이머 그룹에 모음</td></tr>
<tr><td>SERVO9</td><td class="l">보조익 오른쪽</td><td>4</td><td class="l">필요하면 SERVO9_REVERSED</td></tr>
<tr><td>SERVO10</td><td class="l">방향타 오른쪽</td><td>21</td><td class="l">필요하면 SERVO10_REVERSED</td></tr>
<tr><td>UART</td><td class="l">GPS · 수신기(CRSF) · 텔레메트리</td><td colspan="2" class="l">SERIALn_PROTOCOL = 5 / 23 / 2</td></tr>
<tr><td>I2C</td><td class="l">나침반(GPS 안) · 대기속도계</td><td colspan="2" class="l">ARSPD_TYPE = 1 (MS4525), ARSPD_USE = 1</td></tr>
</table></div>
<div class="wr-param"># 배선·전원 관련 (나머지는 5단계 설정에서)
Q_ENABLE = 1   Q_FRAME_CLASS = 1   Q_FRAME_TYPE = 1
Q_M_PWM_TYPE = ${X.LsigR>400?'0   # 신호선 '+X.LsigR+' mm → 일반 PWM (또는 5 = DShot300)':'6   # DShot600 (신호선 짧음)'}
Q_M_PWM_MIN = 1000   Q_M_PWM_MAX = 2000   # PWM일 때 ESC 보정
BATT_MONITOR = 4     # 아날로그 전압·전류
BATT_CAPACITY = ${p.mAh}
BATT_LOW_VOLT = ${nf(3.55*X.cells,1)}   BATT_CRT_VOLT = ${nf(3.4*X.cells,1)}
BATT_FS_LOW_ACT = 1  BATT_FS_CRT_ACT = 4   # RTL / QLAND
BATT_AMP_PERVLT, BATT_VOLT_MULT = 전류센서 문서 값 → 실측 보정
AHRS_ORIENTATION = 0   COMPASS_ORIENT = 0
ARMING_RUDDER = 0      # 러더 스틱 아밍 끔 → 스위치로만
RC7_OPTION = 153       # 아밍/디스아밍 스위치
RC8_OPTION = 31        # 모터 비상정지
BRD_SAFETY_DEFLT = 0   # 안전 버튼 없음 (아밍 플러그로 대신)</div></div>
<p class="note">FC의 PWM 출력은 몇 개씩 <b>타이머 그룹</b>으로 묶여 같은 그룹은 같은 프로토콜·주파수를 씁니다. 리프트 4개(SERVO5~8)를 한 그룹에, 서보(50 Hz)는 다른 그룹에 두세요 — FC 제조사 문서의 그룹 표를 확인합니다. ESC의 BEC 출력(빨간선)은 FC 서보 레일에 연결하지 마세요 (BEC 충돌).</p>`;
  /* ---- 4-7 커넥터 핀·채움 ---- */
  const pinsPerSide=X.svPk*2>2.5?2:1;
  h+=`<h3>4-7. 날개 뿌리 커넥터 (날개를 떼어낼 때 분리하는 곳)</h3>
<div class="tw"><table><tr><th>핀</th><th class="l">왼쪽 (8핀)</th><th class="l">오른쪽 (8핀)</th><th>선</th></tr>
<tr><td>1</td><td class="l">서보 + ${nf(X.Vs,1)} V</td><td class="l">서보 + ${nf(X.Vs,1)} V</td><td>${X.sRud.txt}</td></tr>
<tr><td>2</td><td class="l">서보 GND</td><td class="l">서보 GND</td><td>${X.sRud.txt}</td></tr>
<tr><td>3</td><td class="l">ESC M3 신호 (SERVO7)</td><td class="l">ESC M1 신호 (SERVO5)</td><td>26 AWG</td></tr>
<tr><td>4</td><td class="l">ESC M2 신호 (SERVO6)</td><td class="l">ESC M4 신호 (SERVO8)</td><td>26 AWG</td></tr>
<tr><td>5</td><td class="l">ESC 신호 GND</td><td class="l">ESC 신호 GND</td><td>26 AWG</td></tr>
<tr><td>6</td><td class="l">보조익 왼쪽 (SERVO1)</td><td class="l">보조익 오른쪽 (SERVO9)</td><td>${X.sAil.txt}</td></tr>
<tr><td>7</td><td class="l">방향타 왼쪽 (SERVO4)</td><td class="l">방향타 오른쪽 (SERVO10)</td><td>${X.sRud.txt}</td></tr>
<tr><td>8</td><td class="l">${pinsPerSide>1?'서보 + (2번째 핀)':'예비'}</td><td class="l">승강타 (SERVO2)</td><td>${X.sRud.txt}</td></tr>
<tr><td>전원</td><td class="l">${X.cFeed.n} 1개</td><td class="l">${X.cFeed.n} 1개</td><td>${X.wFeed.txt}</td></tr></table></div>
<p class="note">8핀 신호 커넥터 예: GX12 8핀 항공 커넥터(나사 잠금) 또는 JST-SM 8P. 서보 피크 합(한쪽 서보 2개 동시) ${nf(2*X.svPk,1)} A ${pinsPerSide>1?'→ 핀 1개 정격(약 2.5 A)을 넘으므로 + 와 GND 를 2핀씩 씀 (오른쪽은 GND 겸용 9핀 이상 커넥터 사용)':'≤ 핀 정격 약 2.5 A'}. 전원 커넥터 수/암 방향: <b>전원이 오는 쪽(동체)이 암(구멍)</b>. 커넥터는 동체 새들 앞쪽 x ≈ ${X.xc}에 고정하고 선에 50 mm 여유 고리를 둡니다.</p>
<div class="tw"><table><tr><th class="l">채움률 검사</th><th>안지름</th><th>들어가는 선</th><th>채움률</th><th>판정</th></tr>
<tr><td class="l">붐 앞쪽 (분기 → N1)</td><td>${B.ID}</td><td class="l">${X.wBr.txt} ×2 + 신호 2심</td><td>${nf(100*X.fillF)} %</td><td>${st(X.fillF<=0.35?'g':(X.fillF<=0.5?'a':'r'))}</td></tr>
<tr><td class="l">붐 뒤쪽 오른쪽 (분기 → N4 → 핀)</td><td>${B.ID}</td><td class="l">${X.wBr.txt} ×2 + 신호 2심 + 서보선 2개</td><td>${nf(100*X.fillR)} %</td><td>${st(X.fillR<=0.35?'g':(X.fillR<=0.5?'a':'r'))}</td></tr>
<tr><td class="l">날개 통로 (오른쪽)</td><td>${X.condID}</td><td class="l">${X.wFeed.txt} ×2 + ESC 신호 4심 + 서보선 3개</td><td>${nf(100*X.bundle/(Math.PI*X.condID*X.condID/4))} %</td><td>${st(X.condID+1<=X.condRoom?'g':'a')}</td></tr>
</table></div>
${X.fillR>0.5?`<div class="wr-warn">붐 안이 너무 꽉 찹니다 → 서보선은 붐 아랫면에 열수축 슬리브로 붙여 따로 보내세요.</div>`:''}
${X.condID+1>X.condRoom?`<div class="wr-warn">통로가 날개 두께에 안 들어갑니다 → 전원선은 날개 아랫면 홈(깊이 ${nf(X.wFeed.od+1,1)} mm)으로, 신호선만 통로로 보내세요.</div>`:''}`;
  /* ---- 4-8 전력 예산 ---- */
  h+=`<h3>4-8. 전력 예산</h3>
<div class="tw"><table><tr><th class="l">비행 상태</th><th>전력 W</th><th>전류 A</th><th>배터리 C</th><th class="l">메모</th></tr>`+
  X.phases.map((q,i)=>`<tr><td class="l">${q.n}</td><td>${nf(q.P)}</td><td>${nf(q.I,1)}</td><td>${nf(q.C,1)}</td><td class="l">${['FC·GPS·RX·텔레메트리 '+nf(X.Pav)+' W + 서보 평균 '+nf(X.Vs*X.IsvAvg,1)+' W (BEC 효율 85 %)','모터당 '+nf(p.PhovE)+' W, 최악 CG 시 앞(뒤) 모터 '+nf(X.IlHovW,1)+' A','천이 15~25 초','L/D '+p.o.LD+' 가정','설계 순간 피크 → 메인선·커넥터·배터리 C 기준'][i]}</td></tr>`).join('')+
  `<tr><td class="l"><b>사용 가능 에너지 (80 %)</b></td><td colspan="4" class="l"><b>${nf(X.Euse)} Wh</b> → 호버만 ${nf(X.tHov,1)} 분 · 순항만 ${nf(X.tCr,1)} 분 · 설계 임무(호버 ${p.o.hoverS} 초 + 순항 ${p.o.cruiseMin} 분) 필요 ${nf(p.Ereq)} Wh</td></tr>
<tr><td class="l"><b>배선 무게 (추정)</b></td><td colspan="4" class="l">리프트 전원 ${nf(X.mWire.lift)} g + 메인·푸셔 ${nf(X.mWire.main)} g + 신호·서보 ${nf(X.mWire.sig)} g + 커넥터·콘덴서 ${nf(X.mWire.conn)} g = <b>${nf(X.mWire.total)} g</b> — 무게 예산(8단계)의 배선 항목은 ${nf(X.mWire.budget)} g${X.mWire.total>X.mWire.budget?' → <b>'+nf(X.mWire.total-X.mWire.budget)+' g 더 무거움</b>: 실측 후 무게예산·CG에 반영':' → 예산 안'}</td></tr></table></div>`;
  /* ---- 4-9 노이즈·나침반 ---- */
  const dRow=(q)=>`<tr><td class="l">${q.n}</td><td>${nf(q.d)}</td><td>≥ ${q.need}</td><td>${st(q.d>=q.need?'g':(q.d>=0.7*q.need?'a':'r'))}</td></tr>`;
  const gD=X.gpsDesign, gR=X.gpsRec;
  h+=`<h3>4-9. 노이즈 · 나침반 배치 규칙</h3>
<div class="wr-two"><div class="tw"><table><tr><th class="l">나침반(GPS 퍽)까지 거리 — ${gR.same?'설계 위치':'설계 위치 x '+gD.x+', 높이 '+gD.h}</th><th>mm</th><th>기준</th><th>판정</th></tr>${gD.ds.map(dRow).join('')}</table></div>`+
  (gR.same?'':`<div class="tw"><table><tr><th class="l">권장 위치 x ${gR.x}, 마스트 높이 ${gR.h}${gR.fail?' (기준을 다 맞추는 곳 없음 — 가장 나은 곳)':''}</th><th>mm</th><th>기준</th><th>판정</th></tr>${gR.ds.map(dRow).join('')}</table></div>`)+`</div>
<p class="note">${gR.same?'설계 본문의 GPS 마스트 위치(x '+gD.x+', 높이 '+gD.h+')가 모든 거리 기준을 만족합니다.':'설계 본문의 마스트 위치는 날개 안 리프트 피드(최대 '+nf(2*X.IlMax)+' A)와 너무 가깝습니다. <b>마스트를 x '+gR.x+'로 옮기고 높이를 '+gR.h+' mm</b>로 하세요 (날개 출력물의 마스트 소켓 위치도 같이 수정).'} 거리는 동체 중심면(y = 0)에서 잰 값, 전원선은 +/−를 꼬았다고 가정한 기준입니다.</p>
<ul class="wr-chk">
<li><b>전원선은 항상 +/− 꼬아서</b> 같은 길로. 루프(고리) 면적이 작을수록 자기장이 줄어 나침반 오차가 작습니다.</li>
<li>나침반은 전원선·PDB·배터리에서 <b>≥ 100 mm</b>, ESC·모터(자석)에서 <b>≥ 150 mm</b>. 철 나사·자석(해치 자석 포함) ≥ 80 mm.</li>
<li>FC 내장 나침반은 끄고(COMPASS_USE2/3 = 0) GPS 안의 외부 나침반만 사용.</li>
<li>ESC 신호선은 반드시 GND선과 함께 꼬고, 전원선과는 <b>반대쪽 벽</b>으로 (교차할 때는 직각으로).</li>
<li>FC는 PDB·메인선에서 ≥ 30 mm 떨어뜨리고(현재 ${nf(X.dFCpdb)} mm ${st(X.dFCpdb>=30?'g':'a')}), 방진 패드 위에.</li>
<li>리프트 ESC 입력마다 저ESR 콘덴서 <b>${X.capUF} µF ${X.capV} V</b> (배터리선이 길어서 생기는 전압 스파이크 흡수, ESC에서 30 mm 안).</li>
<li>수신기 안테나는 카본 붐·스파와 전원선에서 ≥ 50 mm, 두 안테나를 90° 엇갈리게. 텔레메트리 안테나는 수신기 안테나에서 ≥ 100 mm.</li>
<li>I2C 선(나침반·대기속도계)은 30 cm 이하가 이상적. GPS 케이블이 ${X.Lgps} mm라 길면 꼬인 실드선으로 연장하고, 문제가 생기면 DroneCAN GPS로 교체.</li>
<li>완성 후 <b>COMPASS_MOT 보정</b>(프롭 장착, 기체 고정, 스로틀을 천천히 올림): 간섭이 30 % 이하면 양호, 60 % 이상이면 GPS를 더 멀리.</li>
</ul>`;
  /* ---- 4-10 안전 ---- */
  h+=`<h3>4-10. 안전 — 아밍 · 퓨즈 · 첫 전원</h3>
<div class="wr-warn"><b>프롭은 모든 배선·설정·모터 방향 확인이 끝날 때까지 끼우지 않습니다.</b> 리프트 프롭(${L.inch}")은 손가락을 자를 수 있습니다.</div>
<ul class="wr-chk">
<li><b>메인 커넥터 ${X.cMain.n}</b>: ${X.cells}S에서 연결 순간 불꽃·커넥터 손상을 막음.</li>
<li><b>아밍 플러그</b>: 메인 + 선에 끼우는 짧은 점퍼(${X.cMain.n.split(' ')[0]} 수/암 한 쌍, ${X.wMain.txt}). 동체 옆면 x ≈ ${rnd((F.bay.x2+X.xP)/2)}에서 해치를 열지 않고 뺄 수 있게. 빼면 ESC 5개 전원만 끊김.</li>
<li><b>퓨즈는 항전장비 가지에만</b> (${X.fuseA} A 미니 블레이드): FC·BEC 배선 합선 시 화재 방지. <b>모터 전원선에는 퓨즈를 넣지 않습니다</b> — 비행 중 끊어지면 바로 추락합니다. 대신 위 표의 선 굵기·커넥터 정격을 지킵니다.</li>
<li>조종기: 아밍 스위치(RC7) + 모터 비상정지 스위치(RC8), 러더 스틱 아밍 끔. 페일세이프는 수신기에서 “신호 없음” 출력.</li>
<li>첫 전원은 <b>스모크 스토퍼(전류 제한기)</b> 또는 실험용 전원(전류 제한 1 A)으로. 퓨즈 대신 쓰는 1회용 점검 도구입니다.</li>
<li>배터리 경보: BATT_LOW ${nf(3.55*X.cells,1)} V(셀당 3.55 V) → RTL, BATT_CRT ${nf(3.4*X.cells,1)} V → 그 자리 수직 착륙.</li>
</ul>`;
  /* ---- 4-11 작업 순서 ---- */
  h+=`<h3>4-11. 작업 순서 (체크리스트)</h3>
<ol class="steps">
<li><b>[3단계 중에]</b> 붐을 붐 리브에 접착하기 <b>전에</b> 붐 진입 구멍 Ø${X.holeD}(x ${X.xc}), 앞뒤 ESC 구멍(x ${L.xf}, ${L.xr}), 꼬리 쪽 구멍(x ${rnd(T.xFinTE-T.jointL)})을 뚫고 사포질, 붐마다 당김줄 2가닥을 넣어 둡니다.</li>
<li><b>[3단계 중에]</b> 날개 중앙부 출력 조각에 안지름 ${X.condID} mm 통로를 끼워 넣고, 뿌리(y = 0, x ${X.xc})와 붐 위(y = ±${W.yb})에 출구 구멍을 냅니다.</li>
<li>4-2 표대로 선을 자르고 양 끝에 번호표(예: “L-F +”)를 붙입니다. 전원선은 빨강/검정, 꼬아 둡니다.</li>
<li>붐 안 배선: 분기 납땜(피드 ${X.wFeed.txt} → 앞·뒤 ${X.wBr.txt}) 후 열수축 2겹, 당김줄로 앞·뒤 ESC 자리와 꼬리까지 당깁니다. 서보선(방향타${'·승강타'})도 같이.</li>
<li>ESC를 마운트 아래 붐에 고정, 입력에 ${X.cEscIn.n} + 콘덴서 ${X.capUF} µF ${X.capV} V 납땜, ESC BEC 빨간선 절연.</li>
<li>모터 3상 선을 ${bullet(X.IlMax)}로 연결 (순서는 아직 아무렇게나 — 9번에서 방향 확인).</li>
<li>동체: PDB·전류센서·아밍 플러그·퓨즈·BEC 설치, 메인선 ${X.wMain.txt}, 날개 뿌리 커넥터(전원 ${X.cFeed.n} ×2, 신호 8핀 ×2) 고정.</li>
<li>FC(화살표 기수 방향)·수신기·텔레메트리·대기속도 센서·부저/LED 연결, GPS 마스트 x ${gR.x} 높이 ${gR.h}.</li>
<li><b>전원 점검 (프롭 없음)</b>: 멀티미터로 메인 +/− 사이 단락 없음 확인 → 스모크 스토퍼로 첫 전원 → BEC 출력 ${nf(X.Vs,1)} V, FC 5 V 확인.</li>
<li>ArduPilot 설치·4-6 파라미터 입력 → 가속도·나침반·조종기 보정 → ESC 보정(PWM일 때) → <b>모터 테스트 A~D</b>로 번호·회전 방향 확인 (4-5 그림과 같아야 함).</li>
<li>조종면 방향 확인: FBWA 모드에서 기체를 오른쪽으로 기울이면 오른쪽 보조익이 내려가야 함 (반대면 SERVOn_REVERSED).</li>
<li>전류·전압 보정: 멀티미터 전압과 비교해 BATT_VOLT_MULT, 충전량으로 BATT_AMP_PERVLT 보정.</li>
<li>프롭 장착(CW/CCW 확인) → 기체를 묶고 COMPASS_MOT → 호버 시험(5단계).</li>
</ol>
<p class="note">이 단계의 추가 계산값(전류, 길이, 선 굵기, 거리)은 모두 4단계 모듈 computeWiring(G)에서 설계 객체로부터 계산합니다. 선 허용전류·무게는 실리콘 연선 일반값, 서보 피크 전류는 ${p.servoG} g급 경험값(${nf(X.svPk,1)} A)입니다.</p>
</div>`;
  return h;
}

root.render_wiring=render_wiring;
root.computeWiring=computeWiring;
if(typeof module!=='undefined'&&module.exports) module.exports={render_wiring,computeWiring};
})(typeof window!=='undefined'?window:globalThis);
