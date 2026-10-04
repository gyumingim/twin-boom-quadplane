
"use strict";
/* =====================================================================
   0. 기본 데이터 : SD7062 (14%) 좌표 (Selig 형식, TE→윗면→LE→아랫면→TE)
   ===================================================================== */
const SD7062 = [[1.00000,0.0],[0.99652,0.00057],[0.98634,0.00242],[0.97004,0.00571],[0.94818,0.01036],[0.92127,0.01615],[0.88967,0.02289],[0.85381,0.03049],[0.81427,0.03885],[0.77166,0.04778],[0.72662,0.05702],[0.67973,0.06626],[0.63154,0.07517],[0.58254,0.08347],[0.53322,0.09089],[0.48402,0.09723],[0.43540,0.10229],[0.38779,0.10592],[0.34159,0.10801],[0.29720,0.10846],[0.25496,0.10722],[0.21521,0.10428],[0.17825,0.09965],[0.14432,0.09340],[0.11363,0.08562],[0.08637,0.07647],[0.06269,0.06616],[0.04272,0.05491],[0.02650,0.04300],[0.01410,0.03081],[0.00562,0.01871],[0.00103,0.00711],[0.00027,-0.00327],[0.00425,-0.01115],[0.01414,-0.01701],[0.02991,-0.02205],[0.05099,-0.02623],[0.07710,-0.02948],[0.10798,-0.03179],[0.14328,-0.03319],[0.18265,-0.03367],[0.22570,-0.03327],[0.27199,-0.03206],[0.32105,-0.03010],[0.37238,-0.02747],[0.42547,-0.02426],[0.47979,-0.02064],[0.53477,-0.01680],[0.58975,-0.01295],[0.64403,-0.00927],[0.69692,-0.00593],[0.74768,-0.00307],[0.79557,-0.00079],[0.83990,0.00087],[0.87998,0.00189],[0.91518,0.00230],[0.94491,0.00216],[0.96864,0.00163],[0.98593,0.00092],[0.99646,0.00027],[1.00000,0.00000]];
const _iLE = SD7062.reduce((bi,p,i,a)=>p[0]<a[bi][0]?i:bi,0);
const AF_UP = SD7062.slice(0,_iLE+1).reverse();   // x 증가 순 윗면
const AF_LO = SD7062.slice(_iLE);                  // x 증가 순 아랫면
function interpArr(a,x){ if(x<=a[0][0]) return a[0][1]; for(let i=1;i<a.length;i++){ if(x<=a[i][0]){ const t=(x-a[i-1][0])/((a[i][0]-a[i-1][0])||1e-9); return a[i-1][1]+t*(a[i][1]-a[i-1][1]); } } return a[a.length-1][1]; }
const sdUp=x=>interpArr(AF_UP,x), sdLo=x=>interpArr(AF_LO,x);
const sdT=x=>sdUp(x)-sdLo(x), sdCam=x=>(sdUp(x)+sdLo(x))/2;
/** NACA 00tt 대칭익형, 단위 시위, TE→윗면→LE→아랫면→TE */
function naca00(t,n){ n=n||40; const up=[],lo=[]; for(let i=0;i<=n;i++){ const x=(1-Math.cos(Math.PI*i/n))/2; const yt=5*t*(0.2969*Math.sqrt(x)-0.1260*x-0.3516*x*x+0.2843*x*x*x-0.1036*x*x*x*x); up.push([x,yt]); lo.push([x,-yt]); } return up.reverse().concat(lo.slice(1)); }

/* ===================== 수치 유틸 ===================== */
const G=9.81, RHO=1.225, IN=25.4, DEG=Math.PI/180;
const r5=v=>Math.round(v/5)*5, ceil5=v=>Math.ceil(v/5)*5, rnd=v=>Math.round(v);
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
/** 단조 3차 보간(PCHIP) – 동체 단면표를 매끈하게 잇는 데 사용 */
function pchip(xs,ys){ const n=xs.length,h=[],d=[],m=new Array(n);
  for(let i=0;i<n-1;i++){h[i]=xs[i+1]-xs[i]; d[i]=(ys[i+1]-ys[i])/h[i];}
  m[0]=d[0]; m[n-1]=d[n-2];
  for(let i=1;i<n-1;i++){ if(d[i-1]*d[i]<=0) m[i]=0; else { const w1=2*h[i]+h[i-1], w2=h[i]+2*h[i-1]; m[i]=(w1+w2)/(w1/d[i-1]+w2/d[i]); } }
  return x=>{ if(x<=xs[0])return ys[0]; if(x>=xs[n-1])return ys[n-1]; let i=0; while(x>xs[i+1])i++; const t=(x-xs[i])/h[i],t2=t*t,t3=t2*t; return (2*t3-3*t2+1)*ys[i]+(t3-2*t2+t)*h[i]*m[i]+(-2*t3+3*t2)*ys[i+1]+(t3-t2)*h[i]*m[i+1]; }; }
/* ---------- 카본 튜브·봉 규격 (시판 외경×내경) ---------- */
const TUBE_STD=[[6,4],[8,6],[10,8],[12,10],[14,12],[16,14],[18,16],[20,18],[22,20],[25,22],[28,25],[30,27],[32,29],[35,32],[40,36]];
const RODS=[2,3,4,5,6,8,10,12];
const CF={E_tube:70000,E_rod:110000,sigTube:350,sigRod:600,sigPlate:300,rhoCF:1.55e-3/*g/mm³*/,pPrint:15,insertPull:150};
const tubeOf=(D,d)=>{const I=Math.PI*(D**4-d**4)/64; return {D,d,t:(D-d)/2,I,Z:2*I/D,A:Math.PI*(D*D-d*d)/4};};
const rodOf=d=>({D:d,d:0,t:d/2,I:Math.PI*d**4/64,Z:Math.PI*d**3/32,A:Math.PI*d*d/4,rod:true});
/** 조건 ok 를 만족하는 가장 가는 표준 튜브. 없으면 범위 안 가장 큰 튜브 + over:true (경고 표시) */
function pickBy(ok,minD,maxD){ for(const [D,d] of TUBE_STD){ if(D<(minD||0)||D>(maxD||1e9)) continue; const p=tubeOf(D,d); if(ok(p)) return p; }
  const c=TUBE_STD.filter(q=>q[0]<=(maxD||1e9)).pop()||TUBE_STD[0]; return Object.assign(tubeOf(c[0],c[1]),{over:true}); }
/** 꼬리 스파: 튜브 우선(가벼움) → 두께에 안 들어가면 솔리드봉(E 110 GPa) → 그래도 부족하면 weak:true */
function pickBeam(Mu,Ireq,maxD){ for(const [D,d] of TUBE_STD){ if(D<6||D>maxD) continue; const p=tubeOf(D,d); if(p.I>=Ireq&&Mu/p.Z<=CF.sigTube) return p; }
  for(const d of RODS){ if(d>maxD) break; const r=rodOf(d); if(r.I*CF.E_rod>=Ireq*CF.E_tube&&Mu/r.Z<=CF.sigRod) return r; }
  const dm=RODS.filter(d=>d<=maxD).pop()||2; return Object.assign(rodOf(dm),{weak:true}); }
const tubeTxt=p=>p.rod?'Ø'+p.D+' 봉':'Ø'+p.D+'×'+p.d;
const PROPS_IN=[5,6,7,8,9,10,11,12,13,14,15,16,17,18,20,22,24,26,28,30,32];
const nearestProp=v=>PROPS_IN.reduce((a,c)=>Math.abs(c-v)<Math.abs(a-v)?c:a,PROPS_IN[0]);
const floorProp=v=>PROPS_IN.filter(c=>c<=v+1e-9).pop()||PROPS_IN[0];
/** SD7062 3D CLmax 근사 (UIUC 2D 판독값 × 0.9, ±0.05) — 레이놀즈수에 따라 */
const NU=1.5e-5;
function CLmax3D(Re){ const t=[[5e4,1.05],[8e4,1.15],[1e5,1.20],[1.5e5,1.24],[2e5,1.27],[3e5,1.30]];
  if(Re<=t[0][0]) return t[0][1]; for(let i=1;i<t.length;i++) if(Re<=t[i][0]) return t[i-1][1]+(Re-t[i-1][0])/(t[i][0]-t[i-1][0])*(t[i][1]-t[i-1][1]); return 1.30; }

/* ---------- 3D 프린터·재료 ---------- */
const PRINTERS={
  x1c :{name:'Bambu X1C / X1E',       X:256,Y:256,Z:256,enc:true ,hard:true },
  p1s :{name:'Bambu P1S',             X:256,Y:256,Z:256,enc:true ,hard:false},
  a1  :{name:'Bambu A1 / P1P',        X:256,Y:256,Z:256,enc:false,hard:false},
  mk4 :{name:'Prusa MK4 / MK4S',      X:250,Y:210,Z:220,enc:false,hard:false},
  core:{name:'Prusa CORE One',        X:250,Y:220,Z:270,enc:true ,hard:false},
  e3  :{name:'Ender-3 (V2/S1/V3 SE)', X:220,Y:220,Z:250,enc:false,hard:false},
  a1m :{name:'Bambu A1 mini',         X:180,Y:180,Z:180,enc:false,hard:false}
};
const MAT={ /* rho = 출력물 밀도 g/cm³ (LW-PLA는 발포 후), gph = 대략 출력속도 g/h */
  LW  :{n:'LW-PLA (발포)',  rho:0.60,gph:12,set:'노즐 0.4 · 230~245 °C · 유량 50~58 % (출력한 벽 두께를 캘리퍼로 재서 목표 두께에 맞춤) · 베드 55 °C · 팬 0~30 % · 리트랙션 0.5~1 mm + 와이프 · 레이어 0.25 · 벽 속도 40~60 mm/s'},
  PLA :{n:'PLA',           rho:1.24,gph:25,set:'210 °C · 벽 3 · 채움 20 % 자이로이드'},
  PETG:{n:'PETG',          rho:1.27,gph:22,set:'240 °C · 베드 80 °C · 벽 4 · 상하 5층 · 채움 40 % 자이로이드 · 팬 30 %'},
  ASA :{n:'ASA',           rho:1.07,gph:20,set:'255 °C · 베드 100 °C · 밀폐 챔버 · 팬 0~20 % · 벽 4 · 채움 40 %'},
  PCF :{n:'PETG-CF',       rho:1.30,gph:18,set:'250 °C · 경화강 노즐 0.4/0.6 · 벽 5 · 상하 6층 · 채움 50 % 자이로이드'},
  PACF:{n:'PA-CF (PAHT-CF)',rho:1.20,gph:15,set:'280~300 °C · 경화강 노즐 · 밀폐 · 출력 전 80 °C 8 h 건조 · 벽 5 · 채움 50 %'}
};
const AF_PER=2.0595, AF_AREA=0.0882;   // SD7062 단위시위당 둘레·면적 (좌표에서 적분)
const nacaPer=tc=>{const q=naca00(tc,60); let s=0; for(let i=1;i<q.length;i++) s+=Math.hypot(q[i][0]-q[i-1][0],q[i][1]-q[i-1][1]); return s;}, nacaArea=tc=>0.685*tc;   // NACA 00xx 단위시위 둘레·면적
/** [a,b] 를 maxLen 이하 조각으로 균등 분할하되 avoid=[[x0,x1],..] 구간 안에서는 자르지 않음 (경계로 밀어냄, 안 되면 조각 수 +1) */
function smartCuts(a,b,maxLen,avoid){
  avoid=(avoid||[]).filter(z=>z[1]>a&&z[0]<b);
  const bad=x=>avoid.some(z=>x>z[0]&&x<z[1]);
  let ok=null; const n0=Math.max(1,Math.ceil((b-a)/maxLen));
  for(let n=n0;n<=n0+4&&!ok;n++){
    const cs=[]; let prev=a, fail=false;
    for(let i=1;i<n;i++){
      let x=a+(b-a)*i/n;
      if(bad(x)){ const z=avoid.find(z=>x>z[0]&&x<z[1]); x=(x-z[0]<=z[1]-x)?z[0]:z[1]; if(x-prev>maxLen||x<=prev+20) x=(x===z[0])?z[1]:z[0]; }
      if(x-prev>maxLen||x<=prev+20||bad(x)){fail=true;break;}
      cs.push(Math.round(x)); prev=x;
    }
    if(!fail&&b-prev<=maxLen) ok=cs;
  }
  if(!ok){ ok=[]; for(let i=1;i<n0;i++) ok.push(Math.round(a+(b-a)*i/n0)); }
  const all=[a].concat(ok,[b]), segs=all.slice(1).map((x,i)=>x-all[i]);
  return {cuts:ok,n:ok.length+1,segs:segs.map(Math.round),len:Math.max(...segs),maxSeg:Math.max(...segs)};
}
/** 세워서 출력할 단면(u × v, 브림 m 포함)이 X×Y 베드에 들어가는가 – 1° 간격으로 회전시켜 검사 */
function fitsBed(u,v,P,m){ m=(m==null?6:m); const X=P.X-2*m,Y=P.Y-2*m;
  for(let d=0;d<=90;d++){ const a=d*Math.PI/180, c=Math.cos(a), s=Math.sin(a);
    if(u*c+v*s<=X&&u*s+v*c<=Y) return d===0||d===90?'똑바로':'대각선 '+d+'°'; }
  return null; }
/** 시위가 베드에 안 들어가면 시위방향 분할: 첫 분할선 40 % (주스파 25 % 는 앞 조각 안), 나머지는 균등 */
function chordPieces(c,t,P){ if(fitsBed(c,t,P)) return {n:1,at:[]};
  for(let n=2;n<=5;n++){ const at=[0.40]; for(let i=1;i<n-1;i++) at.push(+(0.40+0.60*i/(n-1)).toFixed(2));
    const e=[0].concat(at,[1]); let ok=true;
    for(let i=0;i<n;i++){ const f0=e[i],f1=e[i+1]; if(!fitsBed((f1-f0)*c,t*(f0<0.45?1:0.85),P)) ok=false; }
    if(ok) return {n,at}; }
  return {n:0,at:[0.40],fail:true}; }

/* =====================================================================
   computeDesign(inputs) : 모든 치수·공식이 여기 한 곳에 있음 (테스트 가능)
   inputs = {b, mPlane, mVtol, Vs, CLmax, taper, boomRatio, tail:'pi'|'U', printer, bedX, bedY, bedZ,
             noseExt:'auto'|mm, gear:'arch'|'legs', VD}
   noseExt='auto' 이면: 배터리만으로 CG(30% MAC)를 맞출 수 있을 때까지 동체 앞부분(S3~S4 사이)을 자동으로 늘림
   반환: geometry 객체 (mm, kg, m/s, °)
   ===================================================================== */
function computeDesign(inp){
  const I=Object.assign({b:1800,mPlane:2.3,mVtol:3.3,Vs:10.1,CLmax:1.25,taper:1,boomRatio:1/3,tail:'pi',printer:'x1c',bedX:256,bedY:256,bedZ:256,noseExt:'auto',gear:'arch',VD:28},inp||{});
  /* ---------- 0. 코 연장 자동 (배터리 CG 맞춤) : 같은 함수를 noseExt 숫자로 다시 호출 ---------- */
  if(I.noseExt==='auto'||I.noseExt==null||I.noseExt===''||!isFinite(+I.noseExt)){
    const run=e=>computeDesign(Object.assign({},I,{noseExt:e})), needOf=d=>d.parts.xBatMin-d.parts.xBat, eMax=r5(0.30*I.b);
    let ext=0, D=run(0), need=needOf(D), slope=1.5;              // 코 1 mm 연장 → 배터리 필요 위치 약 1.5 mm 뒤로
    for(let it=0;it<8&&need>3&&ext<eMax;it++){
      const e2=Math.min(eMax,Math.max(ext+5,ceil5(ext+need/slope))), D2=run(e2), n2=needOf(D2);
      slope=Math.max(0.5,(need-n2)/(e2-ext)); ext=e2; D=D2; need=n2;
    }
    D.noseAuto=true; return D;
  }
  const ext=Math.max(0,r5(+I.noseExt));
  const b=I.b, lam=I.taper, mV=I.mVtol, mP=I.mPlane, k=b/1800;   // k = 1800mm 기준 축척
  const D={I,k,noseExt:ext};

  /* ---------- 1. 주익 평면형 ----------
     중앙부(붐 사이, 직사각형) + 외측 테이퍼 패널. LE 직선, TE만 테이퍼.
     S = cr·bc + (b−bc)·(cr+ct)/2  →  cr = S_req / [bc + (b−bc)(1+λ)/2]
     S_req = 2·m_vtol·g / (ρ·Vs²·CLmax),  CLmax = min(입력, SD7062 3D CLmax(Re_MAC))  (Re→cr→Re 반복)
     AR 은 5.5 ~ 10 으로 제한 (무게에 비해 날개폭이 작거나 클 때), 끝시위 ≥ max(90, 0.05b)            */
  const bc=r5(I.boomRatio*b), yb=bc/2, so=(b-bc)/2;
  const kS=bc+(b-bc)*(1+lam)/2, AR_MIN=5.5, AR_MAX=10, CT_MIN=Math.max(90,0.05*b);
  let CLe=I.CLmax, cr=0, Sreq=0, wingLimit='';
  for(let it=0;it<5;it++){
    Sreq=2*mV*G/(RHO*I.Vs*I.Vs*CLe)*1e6;                                   // mm²
    const crVs=Sreq/kS, crARmax=b*b/(AR_MAX*kS), crARmin=b*b/(AR_MIN*kS), crCt=CT_MIN/lam;
    let crRaw=Math.max(crVs,crARmax,crCt); wingLimit='';
    if(crVs<Math.max(crARmax,crCt)) wingLimit=crARmax>=crCt?'AR_MAX':'CT_MIN';   // 가벼움 → 시위를 키움 (Vs가 목표보다 낮아짐, 좋음)
    if(crRaw>crARmin){crRaw=crARmin; wingLimit='AR_MIN';}                    // 무게에 비해 날개폭 부족 → Vs 목표 달성 불가
    cr = wingLimit==='AR_MIN'?Math.floor(crRaw/5)*5:ceil5(crRaw);
    const ctI=lam*cr, MACi=(cr*cr*yb+so*(cr*cr+cr*ctI+ctI*ctI)/3)/(cr*yb+so*(cr+ctI)/2);
    const CLn=Math.min(I.CLmax,CLmax3D(I.Vs*MACi/1000/NU));
    if(Math.abs(CLn-CLe)<1e-4) break; CLe=CLn;
  }
  const bRec=r5(Math.sqrt(7.3*Sreq));                                      // 이 무게에 권장되는 날개폭 (AR 7.3)
  const ct=rnd(lam*cr);
  const Sh=cr*yb+so*(cr+ct)/2, S=2*Sh;                                     // 반날개, 전체 면적 mm²
  const Ic2=cr*cr*yb+so*(cr*cr+cr*ct+ct*ct)/3;                             // ∫c² dy (반쪽)
  const kk=(cr-ct)/so;
  const Icy=cr*yb*yb/2+cr*yb*so+cr*so*so/2-kk*yb*so*so/2-kk*so**3/3;       // ∫c·y dy (반쪽)
  const MAC=Ic2/Sh, yAC=Icy/Sh, AR=b*b/S;                                  // yAC = 반날개 면적 도심 (스파 하중 팔)
  const chord=y=>{const a=Math.abs(y); return a<=yb?cr:cr-kk*(a-yb);};
  let Ic2y=0; for(let i=0;i<400;i++){const y=(i+0.5)*(b/2)/400,c=chord(y); Ic2y+=c*c*y*(b/2)/400;}
  const yMAC=Ic2y/Ic2;                                                     // MAC 의 날개폭 방향 위치 ∫c²y/∫c²
  const inc0=2.5, incTip=-1.5, dih=2;
  const incAt=y=>{const a=Math.abs(y); return a<=yb?inc0:inc0+(incTip-inc0)*(a-yb)/so;};

  /* ---------- 2. 동체 ----------
     L0 = 0.35b (단, 푸셔 프롭면 = 주익 TE + 35 가 모터면 + 스탠드오프 g 와 맞도록 최소길이 보정)
     W = 0.072b, H = 0.069b, 주익 LE x = 0.54·L0.  코 연장 ext 는 S3~S4 사이에 끼워 넣음 (S4 이후 전부 +ext)  */
  const gMot=clamp(0.014*b,20,45);                                // 모터면→프롭면 길이(모터+어댑터)
  const L0=Math.max(r5(0.35*b), ceil5((cr+35-gMot)/0.46));
  const L=L0+ext;
  const Wf=r5(0.072*b), Hf=r5(0.069*b);
  const xLE=r5(0.54*L0)+ext;
  const kx=L0/630, kw=(Wf/2)/65, kh=Hf/125;
  //            x(630기준) 반폭  z윗면 z아랫면 모서리R계수
  const ST0=[[0,0,-5,-5,1],[15,35,25,-35,1],[40,52,40,-50,.95],[80,62,52,-60,.85],[130,65,60,-63,.7],[200,65,62,-63,.6],[300,65,62,-63,.6],[400,65,62,-63,.6],[460,63,62,-58,.6],[520,52,62,-40,.65],[580,40,61,-18,.75],[630,30,60,-2,.8]];
  const st=ST0.map((r,i)=>{const x=rnd(r[0]*kx)+(i>=4?ext:0), w=rnd(r[1]*kw), zt=rnd(r[2]*kh), zb=rnd(r[3]*kh); const hh=(zt-zb)/2; return {i,x,w,zt,zb,zc:(zt+zb)/2,hh,rc:rnd(r[4]*Math.min(w,hh)),rcf:r[4]};});
  st[11].x=L;
  const xFr=f=>{const x=f*L0; return rnd(x>=(ST0[3][0]+ST0[4][0])/2*kx?x+ext:x);};   // 기준 동체 비율 위치 → 연장 반영 x
  const x1=st[1].x, sub=st.slice(1);
  const pW=pchip(sub.map(s=>s.x),sub.map(s=>s.w)), pT=pchip(sub.map(s=>s.x),sub.map(s=>s.zt)), pB=pchip(sub.map(s=>s.x),sub.map(s=>s.zb));
  const nose=(x,f,v0,v1)=>v0+(v1-v0)*Math.sqrt(Math.max(0,x)/x1);
  const wAt=x=>x<x1?nose(x,0,0,st[1].w):pW(x), ztAt=x=>x<x1?nose(x,0,st[0].zt,st[1].zt):pT(x), zbAt=x=>x<x1?nose(x,0,st[0].zb,st[1].zb):pB(x);
  const zSad=st[5].zt, xSad0=st[5].x, xBel0=st[4].x, xBel1=st[8].x, zbMin=Math.min(...st.map(s=>s.zb));

  /* ---------- 3. 주익 높이·스파 위치 ----------
     주 스파: x = xLE + 0.25·cr 직선, 모든 단면은 스파 튜브 중심을 축으로 비틀림(워시아웃)
     루트 단면의 가장 낮은 점이 동체 평평한 상면 z_saddle 에 닿도록 튜브 높이를 결정       */
  const xTube=xLE+0.25*cr, xRear=xLE+0.60*cr;
  const secLocal=(c,fs,inc)=>{const a=inc*DEG,ca=Math.cos(a),sa=Math.sin(a),cam=sdCam(fs)*c; return SD7062.map(([px,pz])=>{const X=px*c-fs*c, Z=pz*c-cam; return [X*ca+Z*sa, -X*sa+Z*ca];});};
  const rootLoc=secLocal(cr,0.25,inc0);
  const zTube0=zSad-Math.min(...rootLoc.map(p=>p[1]));
  const zTubeAt=y=>{const a=Math.abs(y); return zTube0+Math.max(0,a-yb)*Math.tan(dih*DEG);};
  const sec=y=>{const c=chord(y), fs=(xTube-xLE)/c, inc=incAt(y), zt=zTubeAt(y); const pts=secLocal(c,fs,inc).map(p=>[xTube+p[0],zt+p[1]]); return {y,c,fs,inc,zTube:zt,pts,zMax:Math.max(...pts.map(p=>p[1])),zMin:Math.min(...pts.map(p=>p[1]))};};
  const sRoot=sec(0);
  const padLE=sRoot.pts.reduce((m,p)=>p[0]<m[0]?p:m)[1]-zSad;          // 중앙날개 하면 패드 앞쪽 두께
  const zWingTop=sRoot.zMax;

  /* ---------- 4. 무게·공력 기본 ---------- */
  const Sm2=S/1e6, MACm=MAC/1000;
  const Vs_v=Math.sqrt(2*mV*G/(RHO*Sm2*CLe)), Vs_p=Math.sqrt(2*mP*G/(RHO*Sm2*CLe));
  const WL_v=mV*1000/(S/1e4), WL_p=mP*1000/(S/1e4);           // g/dm²
  const xCG=rnd(xLE+0.30*MAC), xACw=xLE+0.25*MAC;

  /* ---------- 5. 리프트 프롭·모터 위치 ----------
     프롭 지름: 호버 디스크하중 DL ≈ 94.5 N/m² (3.3 kg → 13") 기준, 기하 제약으로 상한           */
  const Thov=mV*G/4, DLlift=94.5;
  const DliftReq=Math.sqrt(4*Thov/(Math.PI*DLlift))*1000/IN;
  const RmaxGeo=Math.min(yb-Wf/2-20, yb-10);
  let liftIn=nearestProp(DliftReq); if(liftIn*IN/2>RmaxGeo) liftIn=floorProp(2*RmaxGeo/IN);
  const R=liftIn*IN/2;
  const xPP=Math.max(xLE+cr+35, L+20);                          // 푸셔 프롭면 = 주익 TE+35 (모터 스탠드오프 최소 20 보장)
  const Tpush=0.5*mV*G, DLp=320;                                 // 푸셔 정추력 ≈ 0.5·m_vtol·g, 디스크하중 320 N/m²
  const DpReq=Math.sqrt(4*Tpush/(Math.PI*DLp))*1000/IN;
  const d0=r5(0.25*b);
  const dMinRear=xPP+40+R-xCG, dMinFront=xCG-xLE+R+15;
  const dArm=ceil5(Math.max(d0,dMinRear,dMinFront));
  const xf=xCG-dArm, xr=xCG+dArm;
  const TmaxEach=2*mV*G/4;                                       // 추력/무게 2.0 → 모터당 최대추력 N

  /* ---------- 6. 꼬리 평면형 ----------
     수평판: 폭 = 붐 간격, LE x = xLE + 3.22·MAC, 시위 = Vh 0.60 이 되도록 2차식 풀이
     Vh = Sh·lh/(S·MAC),  lh = (xs + 0.25ch) − (xLE + 0.25 MAC)                        */
  let xs=r5(xLE+3.22*MAC), ch=0, xsShift=0;
  const VhT=0.60;
  for(let it=0;it<5;it++){                                      // 뒤 리프트 프롭과 핀 LE 간섭 시 꼬리를 뒤로 이동
    const A2=0.25*bc, B2=bc*(xs-xACw), C2=-VhT*S*MAC;
    ch=r5((-B2+Math.sqrt(B2*B2-4*A2*C2))/(2*A2));
    const finLE=xs+ch-r5(1.15*ch), need=xr+R+25;
    if(finLE>=need) break; const dx=ceil5(need-finLE); xs+=dx; xsShift+=dx;
  }
  const Sht=bc*ch, lh=xs+0.25*ch-xACw, Vh=Sht*lh/(S*MAC), ARt=bc/ch;
  const hf=r5(0.10*b), cfr=r5(1.15*ch), cft=ch;
  const xFinTE=xs+ch, xFinLE=xFinTE-cfr;
  const Sv=2*hf*(cfr+cft)/2, cmf=2/3*(cfr+cft-cfr*cft/(cfr+cft)), xACf=xFinTE-0.75*cmf, lv=xACf-xACw, Vv=Sv*lv/(S*b);

  /* ---------- 7. 구조 사이징 (극한 6g = 4g × 1.5, V_D 급강하 속도) ----------
     주스파: 접합면에서 외피가 끊기므로 접합부·뿌리 모멘트를 튜브가 100% 부담, 허용 350 MPa
     외측 패널 양력 = n·m·g·(S_외/S), 모멘트 팔 = 사다리꼴 도심,  뿌리 모멘트 = n·m·g/2 · ȳ(반날개 면적도심)   */
  const nLim=4, SFa=1.5, nU=nLim*SFa, sigA=CF.sigTube, VD=I.VD, qD=0.5*RHO*VD*VD;
  const Lout=nU*mV*G*(so*(cr+ct)/2)/S, armOut=so*(cr+2*ct)/(3*(cr+ct));
  const Mjoin=Lout*armOut, Mroot=nU*mV*G/2*yAC;
  const yEnd=yb+0.85*so;
  const fitAt=y=>{const c=chord(y), fs=(xTube-xLE)/c; return c*sdT(fs)-4;};   // 튜브가 들어갈 수 있는 두께 (외피 2mm×2)
  const spO=pickBy(p=>Mjoin/p.Z<=sigA,8); spO.sig=Mjoin/spO.Z;
  const spC=pickBy(p=>Mroot/p.Z<=sigA,spO.D); spC.sig=Mroot/spC.Z;
  // 소켓 삽입 깊이: 출력물 지압 p = 6M/(D·ins²) ≤ 15 MPa  →  ins ≥ √(6M/(D·15)), 그리고 ≥ 3D, ≥ 30
  const insO=Math.max(30,3*spO.D,ceil5(Math.sqrt(6*Mjoin/(spO.D*CF.pPrint))));
  const insC=Math.max(30,3*spC.D,ceil5(Math.sqrt(6*Mjoin/(spC.D*CF.pPrint))));
  const rearRod=[3,4,5,6,8,10].find(v=>v>=0.4*spO.D)||10;
  // 노드블록 = 붐 리브: 주스파~뒤스파를 한 덩어리로 (앞 모터 단독 최대추력 시 날개 비틀림을 리브가 받음)
  const wBlk=insC+insO+6, rBlk=Math.max(spC.D,rearRod)/2+10;
  const xBlk0=rnd(xTube-rBlk), xBlk1=rnd(xRear+rBlk), lBlk=xBlk1-xBlk0;
  const LenC=rnd(2*(yb-wBlk/2+insC)), LenO=rnd(yEnd-(yb+wBlk/2-insO));
  // 붐 튜브: 호버(앞/뒤 외팔, 최대추력×1.5) + 비행(꼬리 제한하중·관성) + 강성(모터 기울어짐) + 진동(호버 1P)
  const mMot=0.045*mV, mTailHalf=0.02*mV;
  const aF=xTube-xf, aR=xr-xRear, aT=xs+0.25*ch-xRear;
  const TmaxU=SFa*TmaxEach, LtLim=qD*(Sht/1e6)*0.8;                // 수평꼬리 제한하중 (CL_t 0.8, 양쪽 합) N
  const MbF=TmaxU*aF, MbR=Math.max(TmaxU*aR, nU*G*(mMot*aR+mTailHalf*aT)+SFa*(LtLim/2)*aT), Mboom=Math.max(MbF,MbR);
  const nHov=Math.sqrt(Thov/(0.10*RHO*(2*R/1000)**4));            // 호버 회전수 rps (Ct≈0.10)
  const fnB=p=>{const kb=3*CF.E_tube*p.I/aF**3*1000, m=mMot+0.236*CF.rhoCF*p.A*aF/1000; return Math.sqrt(kb/m)/(2*Math.PI);};
  const tiltB=p=>TmaxEach*aF*aF/(2*CF.E_tube*p.I)*180/Math.PI;    // 최대추력 시 모터 기울어짐 °
  const boomOK=p=>Mboom/p.Z<=150&&tiltB(p)<=0.75&&(nHov/fnB(p)>=1.4||fnB(p)/nHov>=1.25)&&p.D/p.t<=25;
  const boomMinD=Math.max(10,(TUBE_STD.find(q=>q[0]>=0.011*b-0.5)||[40])[0]);
  const boomT=pickBy(boomOK,boomMinD); boomT.sig=Mboom/boomT.Z;
  // 꼬리 스파: 강성 지배 (수평판: 두 핀 꼭대기 사이 단순지지, 처짐 ≤ 1% 폭 / 핀: 끝 처짐 ≤ 2% 높이)
  //            스파가 두께에 안 들어가면 꼬리 익형을 NACA0009 → 0010 → 0012 로 두껍게
  const MstU=SFa*LtLim*bc/8, IreqSt=5*LtLim*bc**3/(384*CF.E_tube*0.01*bc);
  // 두께비 후보 중 처짐 기준을 만족하는 가장 가벼운 스파 (같으면 얇은 익형), 솔리드봉은 밀도 1.6 반영
  const lightest=(Mu,Ireq,c)=>{ let best=null; for(const tc of [0.09,0.10,0.12]){ const sp=pickBeam(Mu,Ireq,Math.floor(tc*c-3)); const w=(sp.weak?1e6:0)+sp.A*(sp.rod?1.6/1.55:1)*(1+0.15*(tc-0.09)/0.03);
      if(!best||w<best.w-1e-9) best={tc,sp,w}; } return best; };
  const bS=lightest(MstU,IreqSt,ch), tcS=bS.tc, stabSp=bS.sp;
  const SfOne=hf*(cfr+cft)/2/1e6, FfU=SFa*qD*SfOne*0.8, MfU=FfU*0.45*hf, IreqFin=(FfU/SFa)*hf**3/(3*CF.E_tube*0.02*hf);
  const bF=lightest(MfU,IreqFin,cft), tcF=bF.tc, finSp=bF.sp;
  const afS='NACA 00'+String(Math.round(tcS*100)).padStart(2,'0'), afF='NACA 00'+String(Math.round(tcF*100)).padStart(2,'0');

  /* ---------- 8. 붐 높이·푸셔·모터 ---------- */
  const rB=boomT.D/2;
  const zB=zSad-rB-2;
  const RpMax=Math.min(yb-rB-15, yb-R-5);                        // 붐 여유 15 & 리프트 디스크 안쪽 끝 5 mm 안
  let pushIn=nearestProp(DpReq); if(pushIn*IN/2>RpMax) pushIn=floorProp(2*RpMax/IN);
  const Rp=pushIn*IN/2;
  const zThr=st[11].zc;                                          // 추력선 = 모터면 중심
  const hMot=r5(clamp(0.022*b,25,60));                           // 붐 윗면→프롭면 (모터+마운트)
  const zProp=zB+rB+hMot;
  const motorD=rnd(clamp(liftIn*IN*0.13,24,70));                 // 리프트 모터 외경 (13" → 43)
  const pMotD=rnd(clamp(pushIn*IN*0.165,22,65));                 // 푸셔 모터 외경 (10" → 42)

  /* ---------- 9. 꼬리 높이·조종면 ---------- */
  const tS=tcS*ch, tFr=tcF*cfr, tFt=tcF*cft;
  const isPi=I.tail!=='U';
  const zStabUnder=isPi?zB+hf:zB-tS/2, zStabCL=isPi?zB+hf+tS/2:zB, zFinTop=zB+hf;
  const zTop=Math.max(isPi?zStabUnder+tS:zFinTop, zProp, zWingTop);
  const elevC=0.35*ch, rudC=0.35*ch;
  const stabRod=stabSp.D, finRod=finSp.D;
  const xStabRod=xs+0.30*ch;
  const jointL=Math.min(cfr,Math.max(3*boomT.D,60));            // 붐-핀 조인트블록 슬리브 길이 (가볍게)

  /* ---------- 10. 정안정 (중립점) ----------
     a = Helmbold 2πA/(2+√((A/κ)²+4)), κ = a0/2π (주익 0.90, 꼬리 0.95)
     NP/MAC = 0.25 + η·Vh·(a_t/a_w)·(1 − 2a_w/(πAR)) − ΔFus,  ΔFus = 0.526·Wf²·L/(S·MAC) (1800 기준 0.05)   */
  const helm=(A,kp)=>2*Math.PI*A/(2+Math.sqrt((A/kp)**2+4));
  const aw=helm(AR,0.90), at=helm(ARt,0.95), deps=2*aw/(Math.PI*AR), etaT=isPi?0.90:1.0;
  const dFus=0.526*Wf*Wf*L/(S*MAC);
  const NPf=0.25+etaT*Vh*(at/aw)*(1-deps)-dFus, xNP=xLE+NPf*MAC, SM=NPf-0.30;

  /* ---------- 10b. 트림·설치각·레이놀즈 ---------- */
  const aL0=-4.0, cmW=-0.09;                                     // SD7062: αL0 ≈ −4°, Cm ≈ −0.09
  let iEff=0,cSum=0; for(let i=0;i<=200;i++){const y=b/2*i/200,c=chord(y),w=(i%200?1:0.5); iEff+=c*incAt(y)*w; cSum+=c*w;} iEff/=cSum;
  const Vcr=I.Vcr||Math.round(17*Vs_v)/10, Vtr=1.3*Vs_v;        // 순항 1.7Vs, 천이 완료 1.3Vs
  const CLcr=2*mV*G/(RHO*Vcr*Vcr*Sm2), alphaF=CLcr/(aw*DEG)-(iEff-aL0), epsCr=deps*CLcr/(aw*DEG);
  const hCG=(xCG-xLE)/MAC, lt=xs+0.25*ch-xCG, VhC=Sht*lt/(S*MAC);
  const CLtReq=(cmW+CLcr*(hCG-(0.25-dFus)))/(etaT*VhC);
  const itExact=CLtReq/(at*DEG)-alphaF+epsCr, itStab=0;         // 도면 값 0°, 계산값은 참고 표시
  const CL0=aw*(iEff-aL0)*DEG, Vlevel=Math.sqrt(2*mV*G/(RHO*Sm2*CL0)), VlevelP=Math.sqrt(2*mP*G/(RHO*Sm2*CL0));
  const ReF=(V,c)=>V*c/1000/NU;
  const re={macVs:ReF(Vs_v,MAC),tipVs:ReF(Vs_v,ct),macCr:ReF(Vcr,MAC),stabVs:ReF(Vs_v,ch),stabCr:ReF(Vcr,ch)};
  const WCL=mV*1000/Math.pow(S/1e4,1.5);                         // 날개 큐브하중 g/dm³ (≈ oz/ft³)
  const cgFwd=xLE+(NPf-0.22)*MAC, cgAft=xLE+(NPf-0.08)*MAC, cgHov=0.05*dArm;

  /* ---------- 11. 붐 길이·노드 ---------- */
  const xB0=xf-35, xB1=xFinTE, Lboom=xB1-xB0;

  /* ---------- 12. 랜딩기어 ----------
     높이: 푸셔 팁 지면 여유 ≥ 30.  'arch' = 동체 배 아래 카본 아치 2개 (CG 앞뒤 대칭, 0.15·L0),
     'legs' = 리프트 모터 마운트(N1·N4) 아래 붐 다리 4개                                   */
  const track=r5(0.18*b);
  const hG=Math.max(r5(0.04*b), ceil5(zbMin-(zThr-Rp-30)));
  const zG=zbMin-hG;
  const aG=r5(0.15*L0);
  const xg1=Math.max(st[2].x+20,r5(xCG-aG)), xg2=Math.min(st[10].x-10,r5(xCG+aG));
  const legs={x:[xf,xr],y:yb,h:rnd((zB-rB)-zG),tube:I.b>=2000?tubeOf(10,8):tubeOf(8,6)};

  /* ---------- 13. 내부 배치 (배터리 베이는 무게예산 계산 뒤에 확정) ---------- */
  const cgRange=r5(0.06*L0);
  const hatch={x1:xFr(0.13),x2:xLE-10};
  const comp={
    fc:{x1:rnd(xCG-0.07*L0),x2:rnd(xCG+0.07*L0),z1:rnd(0.20*Hf),z2:rnd(0.30*Hf)},
    bat:{x1:0,x2:0,z1:0,z2:rnd(0.12*Hf)},
    rx:{x1:xFr(0.20),x2:xFr(0.30),z1:rnd(0.15*Hf),z2:rnd(0.35*Hf)},
    esc:{x1:xFr(0.80),x2:xFr(0.90),z1:rnd(zThr-0.12*Hf),z2:rnd(zThr+0.12*Hf)},
    gps:{x:rnd(xLE+0.55*cr),h:r5(clamp(0.035*b,40,90))},
    pay:{x1:rnd(0.03*L0),x2:rnd(0.13*L0)}
  };
  const bolts=[[xLE+0.12*cr,0.3*Wf],[xLE+0.70*cr,0.3*Wf]].map(p=>[rnd(p[0]),rnd(p[1])]);

  /* ---------- 14. 출력 분할 (프린터 Z − 6, 노드블록·서보·스파 끝·기어·볼트 자리를 피함) ---------- */
  const PR=I.printer==='custom'?{name:'사용자 지정',X:I.bedX,Y:I.bedY,Z:I.bedZ,enc:false,hard:false}:(PRINTERS[I.printer]||PRINTERS.x1c);
  const segMax=PR.Z-6, yA1=rnd(0.40*b/2), yA2=rnd(0.93*b/2), ymS=(yA1+yA2)/2;
  const cutsC=smartCuts(-yb,yb,segMax,[[yb-wBlk/2-15,yb],[-yb,-yb+wBlk/2+15]]);
  const cutsO=smartCuts(yb,b/2,segMax,[[yb,yb+wBlk/2+15],[ymS-27,ymS+27],[yEnd-15,yEnd+15]]);
  const avF=[[0,Math.max(40,0.10*L0)],[L-25,L]].concat(bolts.map(q=>[q[0]-15,q[0]+15]));
  if(I.gear!=='legs') avF.push([xg1-30,xg1+30],[xg2-30,xg2+30]);
  const cutsF=smartCuts(0,L,segMax,avF);
  const cutsS=smartCuts(-yb,yb,segMax,[[-yb,-yb+25],[yb-25,yb]]);
  const bedDiag=Math.hypot(PR.X,PR.Y);

  /* ---------- 15. 간섭·여유 ---------- */
  const clr={
    rearDiskPusher:(xr-R)-xPP, diskFus:yb-R-Wf/2, frontDiskLE:xLE-(xf+R), rearDiskTE:(xr-R)-(xLE+cr),
    rearDiskFin:(xFinLE)-(xr+R), diskLR:2*yb-2*R, diskFR:2*dArm-2*R, pushBoom:yb-rB-Rp, pushDisk:(yb-R)-Rp,
    pushGround:(zThr-Rp)-zG, stabPush:zStabUnder-(zThr+Rp), standoff:xPP-L
  };

  Object.assign(D,{
    wing:{b,bc,yb,so,cr,ct,lam,S,Sdm2:S/1e4,AR,MAC,yMAC,yAC,xLE,xTE:xLE+cr,xTEtip:xLE+ct,xTube,xRear,inc0,incTip,dih,zTube0,zSad,padLE,zWingTop,chord,incAt,zTubeAt,sec,
      ail:{y1:yA1,y2:yA2,hinge:0.75,ym:ymS},cuts:{c:cutsC,o:cutsO},Sreq,CLe,wingLimit,bRec},
    fus:{L,L0,ext,W:Wf,H:Hf,st,wAt,ztAt,zbAt,zSad,xSad0,xBel0,xBel1,zbMin,hatch,bay:{x1:0,x2:0},cgRange,comp,bolts,cuts:cutsF,
      gear:{type:I.gear==='legs'?'legs':'arch',track,x1:xg1,x2:xg2,h:hG,zG,legs},mount:{x:L,zc:zThr,standoff:xPP-L,gMot}},
    aero:{Vs_v,Vs_p,WL_v,WL_p,xCG,xACw,aw,at,deps,etaT,dFus,NPf,xNP,SM,Vh,Vv,lh,lv,iEff,Vcr,Vtr,CLcr,alphaF,itExact,itStab,Vlevel,VlevelP,re,WCL,cgFwd,cgAft,cgHov},
    tail:{type:isPi?'pi':'U',xs,xsShift,xs0:r5(xLE+3.22*MAC),ch,bs:bc,Sht,ARt,Vh,lh,hf,cfr,cft,xFinLE,xFinTE,Sv,Vv,lv,tS,tFr,tFt,tcS,tcF,afS,afF,zStabUnder,zStabCL,zFinTop,elevC,rudC,stabRod,finRod,stabSp,finSp,xStabRod,jointL,cuts:cutsS},
    boom:{OD:boomT.D,t:boomT.t,ID:boomT.d,tube:boomT,r:rB,y:yb,z:zB,x0:xB0,x1:xB1,L:Lboom,M:Mboom,MbF,MbR,sig:boomT.sig,tilt:tiltB(boomT),fn:fnB(boomT),nHov,aF,aR,aT,LtLim,
      nodes:[{n:'N1 앞 리프트모터 마운트',x:xf},{n:'N2 붐 리브 앞 클램프 (주스파)',x:rnd(xTube)},{n:'N3 붐 리브 뒤 클램프 (뒤스파)',x:rnd(xRear)},{n:'N4 뒤 리프트모터 마운트',x:xr},{n:'N5 붐-핀 조인트블록',x:rnd(xFinTE-jointL)}]},
    lift:{inch:liftIn,R,D:2*R,reqIn:DliftReq,d:dArm,d0,dMinRear,dMinFront,xf,xr,zProp,hMot,motorD,Thov,Tmax:TmaxEach,DL:Thov/(Math.PI*(R/1000)**2)},
    push:{inch:pushIn,R:Rp,reqIn:DpReq,x:xPP,z:zThr,T:Tpush,motorD:pMotD,RpMax},
    spar:{nU,nLim,SF:SFa,sigA,VD,qD,Mjoin,Mroot,outer:spO,centre:spC,yEnd,LenO,LenC,insO,insC,wBlk,lBlk,xBlk0,xBlk1,rearRod,
      fitEnd:fitAt(yEnd),fitRoot:cr*sdT(0.25)-4,blockFit:cr*sdT(0.25)-2-(spC.D+6),MstU,IreqSt,MfU,FfU,IreqFin},
    zTop,segMax,PR,bedDiag,clr
  });
  D.struct=computeStructure(D);
  D.print=printPlan(D,PR);
  D.parts=computeParts(D);
  /* 배터리 베이 확정: 무게예산이 정한 배터리 중심 ± (팩 길이/2 + CG 조정 여유) */
  const p=D.parts, bx1=Math.max(st[2].x+10,rnd(p.xBat-p.batLen/2-cgRange)), bx2=Math.min(xBel1,Math.max(bx1+rnd(p.batLen)+10,rnd(p.xBat+p.batLen/2+cgRange)));
  D.fus.bay={x1:bx1,x2:bx2};
  Object.assign(comp.bat,{x1:bx1,x2:bx2,z1:rnd(Math.max(zbAt(bx1),zbAt(bx2))+5)});
  Object.assign(comp.pay,{x1:bx2+5,x2:Math.min(xBel1-5,bx2+5+r5(0.12*L0))});   // 카메라/페이로드: 배터리 바로 뒤 배 아래 (CG 근처)
  D.overall={len:xB1-Math.min(0,xB0), lenProps:Math.max(xB1,xr+R)-Math.min(0,xB0,xf-R), height:zTop-zG};
  D.checks=makeChecks(D);
  return D;
}

/* =====================================================================
   구조 상세 (붐 리브 반력·볼트·랜딩기어 판·무게) — computeDesign 안에서 호출
   ===================================================================== */
function computeStructure(D){
  const W=D.wing,B=D.boom,T=D.tail,L=D.lift,F=D.fus,S=D.spar,I=D.I,mV=I.mVtol;
  const SFa=S.SF, nU=S.nU;
  const sRib=W.xRear-W.xTube, aF=B.aF, TmaxU=SFa*L.Tmax;
  const R3=TmaxU*aF/sRib, R2=TmaxU*(aF+sRib)/sRib;                     // 앞 모터 단독 최대추력 시 리브 클램프 반력
  const MtWing=TmaxU*Math.max(aF,L.xr-W.xTube);                         // 붐 → 날개 비틀림 N·mm
  const nBoltClamp=Math.max(2,Math.ceil(Math.max(R2,R3)/CF.insertPull));
  const mPod=0.50*mV, dxBolt=F.bolts[1][0]-F.bolts[0][0];
  const FboltWing=nU*mPod*G/4+0.3*2*MtWing/(2*dxBolt);                 // 날개 볼트 1개 극한 인장 N
  const FfootU=SFa*4*mV*G/4;                                            // 착지 4g×1.5, 발 1개
  const armG=F.gear.track/2-0.32*F.W, MgU=FfootU*armG;
  const wG=clamp(r5(0.011*W.b),15,40), tG=Math.ceil(Math.sqrt(6*MgU/(wG*CF.sigPlate))*2)/2;
  const nBoltGear=Math.max(2,Math.ceil(2*FfootU/(2*CF.insertPull)));
  const tFw=clamp(Math.round(0.0025*W.b),4,8);                          // 푸셔 방화벽(모터판) 두께
  const g=(p,len)=>p?(p.rod?CF.rhoCF*Math.PI*p.D*p.D/4*len:CF.rhoCF*p.A*len):0;
  const sockS=Math.max(25,3*T.stabRod), sockF=Math.max(25,3*T.finRod);
  return {sRib,R2,R3,MtWing,nBoltClamp,FboltWing,FfootU,armG,MgU,wG,tG,nBoltGear,tFw,sockS,sockF,
    gO:g(S.outer,S.LenO),gC:g(S.centre,S.LenC),gBoom:g(B.tube,B.L),gStab:g(T.stabSp,T.bs+2*T.tFt),gFin:g(T.finSp,T.hf+sockF),
    MtBoomTail:S.FfU*(0.45*T.hf+B.r)};
}

/* =====================================================================
   3D 프린트 분할·재료·무게 계획  printPlan(D, P)
   모든 값이 b·무게에 따라 자동 계산. 무게는 추정치(±20 %), 출력시간은 대략치.
   ===================================================================== */
function printPlan(D,P){
  const W=D.wing,F=D.fus,T=D.tail,B=D.boom,S=D.spar,L=D.lift,X=D.struct,b=W.b;
  const Zu=P.Z-6;                                                                // 세워 출력하는 조각 최대 높이
  const tW=+Math.min(0.70,Math.max(0.40,0.40+0.20*(b-1500)/1500)).toFixed(2);   // 날개·꼬리 외피 (LW-PLA 1줄)
  const tF=+(2*tW).toFixed(2);                                                   // 동체 외피 (2줄)
  const cC=W.cuts.c, cO=W.cuts.o, ym=W.ail.ym, wSv=12;
  const allO=[W.yb].concat(cO.cuts), chO=allO.map(y=>chordPieces(W.chord(y),0.14*W.chord(y),P));
  const chC=chordPieces(W.cr,0.14*W.cr,P);
  const nWingMain=cC.n*Math.max(1,chC.n)+2*chO.reduce((s,q)=>s+Math.max(1,q.n),0);
  const ailLen=W.ail.y2-W.ail.y1, cA=smartCuts(W.ail.y1,W.ail.y2,Zu,[[ym-wSv-10,ym+wSv+10]]);
  const cF=F.cuts, xb=F.bolts.map(q=>q[0]);
  const fusFit=fitsBed(F.W,F.H,P), fusHalves=fusFit?1:2;
  const cS=T.cuts;
  const finH=T.hf-(B.r+2), cFin=smartCuts(0,finH,Zu,[]);
  const fitStab=fitsBed(T.ch,T.tS,P), fitFin=fitsBed(T.cfr,T.tFr,P);
  /* ---- 체적 (cm³) → 무게 ---- */
  const ring=(OD,ID,len)=>Math.PI/4*(OD*OD-ID*ID)*len/1000;
  const nWingFaces=2*((cC.n-1)+2*(cO.n-1)+2);
  const vWing=AF_PER*W.S*tW/1000*1.25                                           // 외피 + 내부 웹(외피의 25 %)
            + nWingFaces*AF_AREA*W.cr*W.cr*0.8/1000                             // 접착 끝면 (0.8 mm)
            + (Math.PI*(S.centre.D+0.3)*S.LenC+2*Math.PI*(S.outer.D+0.3)*S.LenO+Math.PI*(S.rearRod+0.3)*0.9*b)*tW/1000; // 스파 슬리브
  const st=F.st, rcAt=x=>{for(let i=1;i<st.length;i++) if(x<=st[i].x){const t=(x-st[i-1].x)/((st[i].x-st[i-1].x)||1); return st[i-1].rc+t*(st[i].rc-st[i-1].rc);} return st[st.length-1].rc;};
  const perAt=x=>{const w=F.wAt(x),h=F.ztAt(x)-F.zbAt(x),r=Math.min(rcAt(x),w,h/2); return 4*w+2*h-(8-2*Math.PI)*r;};
  let Afus=0, AfusX=0; for(let x=0;x<F.L;x+=2){ const a=2*perAt(x+1); Afus+=a; AfusX+=a*(x+1); }
  const xFusC=AfusX/Afus;                                                       // 동체 외피 무게중심 x
  const vFus=Afus*tF/1000*1.20 + cF.cuts.reduce((s,x)=>s+perAt(x)*10*tF,0)/1000;   // 외피 + 내부 세로 리브 20 % + 겹침 칼라
  const gx=F.gear.type==='arch'?[F.gear.x1,F.gear.x2]:[];
  const vFusIn=cF.cuts.concat(gx).reduce((s,x)=>s+perAt(x)*6*2.5*0.9,0)/1000   // 링 프레임 6×2.5
            + (F.L0*0.30)*(F.W-12)*1.6*0.6/1000                                  // 배터리 트레이 1.6 mm (경량구멍 40 %)
            + gx.length*30*(F.W-16)*5*0.5/1000 + 2*xb.length*16*16*12*0.6/1000;  // 기어 하드포인트, M4 너트블록
  const s11=st[st.length-1], vFire=(2*s11.w)*(s11.zt-s11.zb)*Math.PI/4*X.tFw*0.9/1000;
  const vStab=nacaPer(T.tcS)*(T.bs+T.tFt)*T.ch*tW/1000*1.25+2*nacaArea(T.tcS)*T.ch*T.ch*(cS.n+1)*0.8/1000;
  const vFins=nacaPer(T.tcF)*T.Sv*tW/1000*1.25;
  const hBlk=W.cr*0.1395-2;
  // 붐 리브 1개 = 스파 소켓 2 + 뒤스파 소켓 2 + 시위방향 리브판 2장(4 mm) + 붐 클램프 2개(25 mm)
  const vNode=2*(ring(S.centre.D+6,S.centre.D+0.2,S.insC)+ring(S.outer.D+6,S.outer.D+0.2,S.insO)+2*ring(S.rearRod+6,S.rearRod+0.2,40)
            +2*S.lBlk*hBlk*4/1000*0.9+2*ring(B.OD+8,B.OD+0.2,25)*0.9);
  const mpl=L.motorD+12, clampL=Math.max(28,Math.round(1.4*B.OD));
  const vLiftMt=4*(ring(B.OD+7,B.OD+0.2,clampL)*0.9+mpl*mpl*4/1000*0.7);
  const vFinJ=2*(ring(B.OD+6,B.OD+0.2,T.jointL)*0.9+nacaPer(T.tcF)*T.cfr*15*2/1000);
  const vMisc=24*(b/1800)**2;
  const hiT=P.enc?'ASA':'PETG', cf=P.hard?(P.enc?'PACF':'PCF'):'PETG';
  const parts=[
    {k:'wing',n:'주익 (중앙 '+cC.n+'조각, 외측 '+cO.n+'조각×2'+(chC.n>1?', 시위방향 '+chC.n+'분할':'')+') + 보조익 '+cA.n+'조각×2',mat:'LW',v:vWing,q:nWingMain+2*cA.n,how:'안쪽(긴 시위) 면을 베드에 세워서'},
    {k:'fus' ,n:'동체 외피 '+cF.n+'조각'+(fusHalves>1?' × 좌우 반쪽':'')+' (해치는 조립 후 칼선 따라 잘라냄)',mat:'LW',v:vFus,q:cF.n*fusHalves,how:'분할면을 베드에, 코 쪽이 위'},
    {k:'stab',n:'수평꼬리 '+cS.n+'조각 + 승강타 '+cS.n+'조각',mat:'LW',v:vStab,q:2*cS.n,how:'분할면을 베드에 세워서, 브림 8 mm'},
    {k:'fin' ,n:'수직꼬리 2장 ('+cFin.n+'조각/장) + 방향타 2',mat:'LW',v:vFins,q:2*(cFin.n+1),how:'뿌리면을 베드에 세워서'},
    {k:'fin2',n:'동체 내부 링 프레임·배터리 트레이·기어 하드포인트·너트블록',mat:'PETG',v:vFusIn,q:cF.cuts.length+gx.length+1+2+xb.length,how:'평평하게 눕혀서'},
    {k:'node',n:'붐 리브(노드블록) ×2 (스파 소켓 + 앞·뒤 붐 클램프 일체, 길이 '+S.lBlk+')',mat:cf,v:vNode,q:2,how:'날개폭(y) 방향이 베드 평면에 놓이게 (구멍 위쪽 45° 티어드롭)'},
    {k:'lmt' ,n:'리프트 모터 마운트 ×4 (윗판+아래 캡)',mat:hiT,v:vLiftMt,q:8,how:'모터판 면을 베드에 (뒤집어서), 캡은 플랜지를 베드에'},
    {k:'fj'  ,n:'붐-핀 조인트블록 ×2 (붐 슬리브 '+T.jointL+' + 핀 뿌리 칼라)',mat:hiT,v:vFinJ,q:2,how:'붐 축이 베드와 평행, 티어드롭 구멍'},
    {k:'fw'  ,n:'푸셔 방화벽 (모터판, '+X.tFw+' mm)',mat:cf,v:vFire,q:1,how:'평평하게 눕혀서 100 % 채움'},
    {k:'misc',n:'서보 커버·혼·GPS 마스트 등',mat:'PETG',v:vMisc,q:Math.round(10+4*b/1800),how:'–'}
  ];
  parts.forEach(p=>{p.g=Math.round(p.v*MAT[p.mat].rho); p.fil=Math.round(p.g*1.08); p.h=+(p.g/MAT[p.mat].gph).toFixed(1);});
  /* ---- 카본 (구매품) : [이름, g, x, z, 구분 A=공통 V=VTOL전용] ---- */
  const rodG=(d,len)=>Math.PI*d*d/4*len/1000*1.6;
  const gxm=gx.length?(gx[0]+gx[1])/2:D.aero.xCG;
  const gearC=F.gear.type==='arch'
     ? ['랜딩기어 카본판 '+X.wG+'×'+X.tG+' ×2', 2*X.wG*X.tG*(F.gear.track+2*F.gear.h)/1000*1.6, gxm, F.zbMin-F.gear.h/2,'A']
     : ['붐 착륙다리 '+tubeTxt(F.gear.legs.tube)+' ×4, 길이 '+F.gear.legs.h+' + TPU 발', 4*(CF.rhoCF*F.gear.legs.tube.A*F.gear.legs.h+6), D.aero.xCG, B.z-F.gear.legs.h/2,'V'];
  const fracFront=Math.max(0,W.xLE-B.x0)/B.L;
  const carbon=[
    ['붐 '+tubeTxt(B.tube)+' ×2, 길이 '+B.L+' (주익 LE 뒤 부분)', 2*X.gBoom*(1-fracFront), (W.xLE+B.x1)/2, B.z,'A'],
    ['붐 앞 연장부 (VTOL 전용)', 2*X.gBoom*fracFront, (B.x0+W.xLE)/2, B.z,'V'],
    ['중앙 주스파 '+tubeTxt(S.centre)+', 길이 '+S.LenC, X.gC, W.xTube, W.zTube0,'A'],
    ['외측 주스파 '+tubeTxt(S.outer)+' ×2, 길이 '+S.LenO+' (소켓 '+S.insO+' 포함)', 2*X.gO, W.xTube, W.zTube0+10,'A'],
    ['뒤 스파 봉 Ø'+S.rearRod+' (전폭의 90 %)', rodG(S.rearRod,0.9*b), W.xRear, W.zTube0,'A'],
    ['수평꼬리 스파 '+tubeTxt(T.stabSp)+', 핀 스파 '+tubeTxt(T.finSp)+' ×2', X.gStab+2*X.gFin, T.xStabRod, (B.z+T.zFinTop)/2+20,'A'],
    ['보조익·승강타 토크봉 Ø'+(b>2000?3:2), rodG(b>2000?3:2,2*ailLen+T.bs), (W.xLE+0.8*W.cr+T.xs)/2, W.zTube0,'A'],
    gearC
  ].map(r=>({n:r[0],g:Math.round(r[1]),x:Math.round(r[2]),z:Math.round(r[3]),c:r[4]}));
  const mPrinted=parts.reduce((s,p)=>s+p.g,0), mCarbon=carbon.reduce((s,r)=>s+r.g,0);
  const mGlueHw=Math.round(0.08*(mPrinted+mCarbon)), mStruct=mPrinted+mCarbon+mGlueHw;
  const byMat={}; parts.forEach(p=>{const m=byMat[p.mat]=byMat[p.mat]||{g:0,fil:0,h:0}; m.g+=p.g; m.fil+=p.fil; m.h+=p.h;});
  for(const k in byMat){ byMat[k].buy=Math.round(byMat[k].fil*(k==='LW'?1.15:1.10)); byMat[k].h=Math.round(byMat[k].h); }
  const nParts=parts.reduce((s,p)=>s+p.q,0);
  /* ---- 출력 검사 ---- */
  const chk=[], add=(n,v,r,s)=>chk.push({name:n,val:v,rule:r,st:s});
  const fr=fitsBed(W.cr,0.14*W.cr,P);
  add('주익 뿌리 단면이 베드에 (세워서)',W.cr+' × '+fmt(0.14*W.cr),fr?fr:(chC.fail?'앞 40 % 조각('+fmt(0.4*W.cr)+')도 베드 초과 → 더 큰 프린터 필요':'불가 → 시위방향 '+chC.n+'분할 ('+chC.at.map(a=>Math.round(100*a)+' %').join(' · ')+')'),fr?'g':(chC.fail?'r':'a'));
  add('동체 최대 단면이 베드에 (세워서)',F.W+' × '+F.H,fusFit||'불가 → 좌우 반쪽 출력 (y=0 분할, 겹침 플랜지 8 mm)',fusFit?'g':'a');
  const mx=Math.max(cF.maxSeg,cO.maxSeg,cC.maxSeg,cS.maxSeg);
  add('조각 최대 높이',Math.round(mx)+' mm','≤ 프린터 Z − 6 = '+Zu,mx<=Zu?'g':'r');
  add('수평꼬리 단면',T.ch+' × '+fmt(T.tS),fitStab||'불가 → 시위방향 2분할',fitStab?'g':'a');
  add('수직꼬리 출력 높이',fmt(finH)+' mm',cFin.n>1?cFin.n+'조각 (각 '+fmt(finH/cFin.n)+')':'1조각 (Z 안에 들어감)',cFin.n===1?'g':'a');
  const slender=Math.max(cS.maxSeg/T.tS,cO.maxSeg/(0.14*W.ct));
  add('세워 출력 조각 넘어짐 위험 (높이/두께)',fmt(slender,1),'≤ 12 양호, 넘으면 브림 8 mm + 두 조각을 리브로 묶어 출력',slender<=12?'g':'a');
  const frac=mStruct/(1000*D.I.mVtol);
  add('구조 무게 추정 / VTOL 무게',fmt(mStruct/1000,2)+' / '+fmt(D.I.mVtol,2)+' kg',fmt(100*frac)+' % (≤ 45 % 양호, ≤ 55 % 주의)',frac<=0.45?'g':(frac<=0.55?'a':'r'));
  add('모터·ESC 주변 재료',P.enc?'ASA / PA-CF 가능':'개방형 → PETG(-CF)','LW-PLA는 55 °C 부근에서 물러짐: 모터 마운트·방화벽·ESC 주변 금지',P.enc?'g':'a');
  if(!P.hard) add('CF 필라멘트','경화강 노즐 없음','노드블록·방화벽은 PETG로 대체(무게 +10 %) 또는 경화강 노즐 교체 후 PETG-CF','a');
  return {P,Zu,tW,tF,cuts:{C:cC,O:cO,A:cA,F:cF,S:cS,Fin:cFin},chC,chO,fusHalves,finH,parts,carbon,mPrinted,mCarbon,mGlueHw,mStruct,byMat,nParts,chk,ym,xFusC};
}

/* =====================================================================
   VTOL 동력·부품·무게 예산 : computeParts(D, opt)
   운동량 이론: P_ideal = T^1.5/√(2ρA), P_elec = P_ideal/(FM·η_m), FM 0.65(호버)/0.55(최대), η_m 0.80
   정추력 T = C_T·ρ·n²·D⁴ (C_T 0.11 멀티콥터, 0.12 푸셔) → rpm,  KV(최소) = rpm/(셀수·3.7·0.85)
   무게예산: 출력물·카본은 printPlan 값, 나머지 부품은 경험식. 각 항목의 x·z 로 배터리 위치·z_CG 계산
   ===================================================================== */
function computeParts(D,opt){
  const o=Object.assign({cells:0,hoverS:120,cruiseMin:20,LD:8,packWhkg:150,TW:2.0,etaM:0.80},opt||{});
  const W=D.wing,F=D.fus,L=D.lift,P=D.push,B=D.boom,T=D.tail,S=D.spar,A=D.aero,I=D.I,R=D.print,b=I.b,mV=I.mVtol,mP=I.mPlane,k=b/1800;
  const A1=Math.PI*(L.R/1000)**2, Ap=Math.PI*(P.R/1000)**2, sq=a=>Math.sqrt(2*RHO*a);
  const cells=o.cells||(L.inch<=11?4:6), Vb=cells*3.7, Vld=cells*3.7*0.85;
  /* ---- 리프트 : CG 오차 ±cgRange 일 때 앞(뒤) 모터가 더 짐 ---- */
  const dCG=F.cgRange, shareMax=(1+dCG/L.d)/4;
  const Thov=mV*G/4, ThovW=mV*G*shareMax, Tmax=o.TW*mV*G/4;
  const PhovE=Thov**1.5/sq(A1)/(0.65*o.etaM), PmaxE=Tmax**1.5/sq(A1)/(0.55*o.etaM);
  const Dl=2*L.R/1000, rpmMax=60*Math.sqrt(Tmax/(0.11*RHO*Dl**4)), kvLift=rpmMax/Vld;
  const Ilift=PmaxE/Vb, escLift=[20,30,40,50,60,80].find(a=>a>=1.5*Ilift)||100;
  const headroomWorst=Tmax/ThovW, thrHover=Thov/Tmax;
  /* ---- 푸셔 ---- */
  const Tp=P.T, Dp=2*P.R/1000;
  const rpmP=60*Math.sqrt(Tp/(0.12*RHO*Dp**4)), kvPush=rpmP/Vld, PpE=Tp**1.5/sq(Ap)/(0.55*o.etaM);
  const Vcr=A.Vcr, Pcr=mV*G*Vcr/o.LD/(0.60*o.etaM);
  const pitchIn=Math.round(Vcr*1.35/(0.85*rpmP/60)/0.0254);
  const Ipush=PpE/Vb, escPush=[20,30,40,50,60,80].find(a=>a>=1.5*Ipush)||100;
  /* ---- 배터리 (호버 hoverS 초 + 순항 cruiseMin 분, 20% 잔량) ---- */
  const Ehov=4*PhovE*o.hoverS/3600, Ecr=Pcr*o.cruiseMin/60, Ereq=(Ehov+Ecr)/0.80;
  const mAh=Math.ceil(Ereq/Vb*1000/100)*100, Ipeak=4*Ilift+0.3*Ipush, Creq=Ipeak/(mAh/1000);
  const mBat=Ereq/o.packWhkg*1000, batLen=20*Math.cbrt(mBat);
  /* ---- 서보 토크 (RC 경험식, 서보 40° / 조종면 25°(승강타 20°), 안전계수 2) ---- */
  const Vmax=Math.max(25,2.8*A.Vs_v), mph=Vmax*2.237;
  const torq=(cCm,lCm,dS)=>8.5e-6*cCm*cCm*mph*mph*lCm*Math.sin(dS*DEG)*Math.tan(dS*DEG)/Math.tan(40*DEG)*0.072;
  const yA1=W.ail.y1,yA2=W.ail.y2, cAil=0.25*(W.chord(yA1)+W.chord(yA2))/2;
  const tqAil=torq(cAil/10,(yA2-yA1)/10,25), tqEle=torq(T.elevC/10,T.bs/10,20), tqRud=torq(T.rudC/10,T.hf/10,25);
  const servoNeed=2*Math.max(tqAil,tqEle,tqRud);
  const servoG=servoNeed<=1.8?9:servoNeed<=2.6?13:servoNeed<=3.5?22:40;
  /* ---- 무게 예산 (g) : {n, g, x, z, c}  c: A=공통 V=VTOL전용 B=배터리 ---- */
  const mMotor=Tn=>Tn/G*1000/18+10, mEsc=a=>0.5*a+8, mProp=inch=>0.12*inch*inch;
  const it=[]; const add=(n,g,x,z,c)=>it.push({n,g:Math.round(g),x:Math.round(x),z:Math.round(z),c});
  const pg=key=>(R.parts.find(q=>q.k===key)||{g:0}).g;
  add('주익 출력물 (LW-PLA)',pg('wing'),W.xLE+0.45*W.MAC,W.zTube0,'A');
  add('동체 외피 출력물',pg('fus'),R.xFusC,0,'A');
  add('동체 내부 프레임·트레이·너트블록 (PETG)',pg('fin2'),R.xFusC,-0.25*F.H,'A');
  add('수평꼬리 출력물',pg('stab'),T.xs+0.45*T.ch,T.zStabCL,'A');
  add('수직꼬리 출력물 ×2',pg('fin'),T.xFinTE-0.55*(T.cfr+T.cft)/2,(B.z+T.zFinTop)/2,'A');
  add('붐 리브(노드블록) ×2',pg('node'),(S.xBlk0+S.xBlk1)/2,B.z+B.r,'A');
  add('붐-핀 조인트블록 ×2',pg('fj'),T.xFinTE-T.jointL/2,B.z,'A');
  add('푸셔 방화벽',pg('fw'),F.L-2,P.z,'A');
  add('기타 출력물 (서보커버·혼·마스트)',pg('misc'),0.5*F.L,0,'A');
  add('리프트 모터 마운트 ×4',pg('lmt'),A.xCG,B.z+B.r,'V');
  R.carbon.forEach(q=>add('카본: '+q.n,q.g,q.x,q.z,q.c));
  const sMass=it.reduce((s,q)=>s+q.g,0), sX=it.reduce((s,q)=>s+q.g*q.x,0)/sMass, sZ=it.reduce((s,q)=>s+q.g*q.z,0)/sMass;
  add('접착제·볼트·인서트 (구조의 8 %)',R.mGlueHw,sX,sZ,'A');
  add('푸셔 모터',mMotor(Tp),F.L+F.mount.gMot/2,P.z,'A');
  add('푸셔 프롭 + 어댑터',mProp(P.inch)+5,P.x,P.z,'A');
  add('푸셔 ESC',mEsc(escPush),(F.comp.esc.x1+F.comp.esc.x2)/2,P.z,'A');
  const xSvA=W.xLE+0.45*W.chord(W.ail.ym), xSvT=T.xFinLE+0.35*T.cfr;
  add('보조익 서보 ×2 + 링키지',2*(servoG+5),xSvA,W.zTube0,'A');
  add('승강타 1 + 방향타 2 서보 (핀 안) + 링키지',3*(servoG+5),xSvT,B.z+0.4*T.hf,'A');
  add('FC·GPS·수신기·대기속도계·전원모듈',k<0.8?70:95,(F.comp.fc.x1+F.comp.fc.x2)/2,0.25*F.H,'A');
  add('배선·커넥터·잡자재',0.04*mP*1000,0.5*F.L,0,'A');
  add('리프트 모터 ×4',4*mMotor(Tmax),A.xCG,L.zProp-L.hMot/2,'V');
  add('리프트 프롭 ×4',4*mProp(L.inch),A.xCG,L.zProp,'V');
  add('리프트 ESC ×4',4*mEsc(escLift),A.xCG,B.z+B.r,'V');
  add('리프트 전원선 (붐 내부)',2*B.L*(cells>4?0.035:0.03)*2+20,A.xCG,B.z,'V');
  add('배터리 LiPo '+cells+'S '+mAh+' mAh',mBat,0,F.zbMin+0.25*F.H,'B');
  const sum=c=>it.filter(q=>c.includes(q.c)).reduce((s,q)=>s+q.g,0);
  const mVest=sum('AVB')/1000, mPest=sum('AB')/1000;
  /* ---- CG 맞추기 : 배터리 중심이 어디 있어야 x_CG(30% MAC)가 되나 ---- */
  const nb=it.filter(q=>q.c!=='B'), mNB=nb.reduce((s,q)=>s+q.g,0), Mx=nb.reduce((s,q)=>s+q.g*q.x,0);
  const bat=it.find(q=>q.c==='B'); const xBat=(A.xCG*(mNB+bat.g)-Mx)/bat.g; bat.x=Math.round(xBat);
  const xBatMin=F.st[2].x+10+batLen/2, xBatMax=F.xBel1-batLen/2;  // 코 안쪽(S2+10) ~ 평평한 바닥 끝
  const mTot=it.reduce((s,q)=>s+q.g,0), zCG=it.reduce((s,q)=>s+q.g*q.z,0)/mTot;
  const payMargin=I.mVtol*1000-mTot;   // 입력 무게 − 추정 = 페이로드 여유
  return {o,cells,Vb,Thov,ThovW,shareMax,Tmax,PhovE,PmaxE,rpmMax,kvLift,Ilift,escLift,headroomWorst,thrHover,
    Tp,rpmP,kvPush,PpE,Pcr,Vcr,pitchIn,Ipush,escPush,Ehov,Ecr,Ereq,mAh,Ipeak,Creq,mBat,batLen,
    Vmax,tqAil,tqEle,tqRud,servoNeed,servoG,items:it,mVest,mPest,xBat,xBatMin,xBatMax,zCG,payMargin};
}

/** 무게 자동 추정: 입력 VTOL 무게 ≥ 0.98 × 무게예산 추정 이 되는 가장 작은 값 (닫힘 무게).
    무게예산이 입력 무게에 거의 1:1로 따라 커지므로(구조·배터리·코 연장이 함께 커짐) 고정점 반복(+10 %)은 발산 → 구간 탐색 + 이분법 */
function autoMass(base,margin){
  margin=margin||0.98;
  const f=mv=>{ const D=computeDesign(Object.assign({},base,{mVtol:mv,mPlane:0.7*mv})); return {ok:mv>=margin*D.parts.mVest,D}; };
  let lo=0.6*Math.pow(base.b/1800,2.2), r=f(lo), n=0;
  while(r.ok&&lo>0.2&&n++<20){ lo/=1.15; r=f(lo); }
  let hi=lo*1.15, rh=f(hi); n=0;
  while(!rh.ok&&n++<40){ lo=hi; hi*=1.15; rh=f(hi); }
  for(let i=0;i<8;i++){ const mid=(lo+hi)/2, rm=f(mid); if(rm.ok){hi=mid;rh=rm;} else lo=mid; }
  const mv=Math.ceil(hi*20)/20, D=f(mv).D;
  return {mVtol:+mv.toFixed(2),mPlane:+Math.min(mv,Math.ceil(margin*D.parts.mPest*20)/20).toFixed(2)};
}

/** 규칙별 초록/노랑/빨강 판정 */
function makeChecks(D){
  const W=D.wing,A=D.aero,T=D.tail,L=D.lift,C=D.clr,S=D.spar,F=D.fus,I=D.I,B=D.boom,X=D.struct,p=D.parts;
  const rng=(v,g0,g1,a0,a1)=>(v>=g0&&v<=g1)?'g':((v>=a0&&v<=a1)?'a':'r');
  const ge=(v,g,a)=>v>=g?'g':(v>=a?'a':'r');
  const c=[];
  const add=(name,val,rule,st,grp)=>c.push({name,val,rule,st,grp:grp||'공력'});
  /* 공력 */
  add('실속속도 (VTOL 무게)',A.Vs_v.toFixed(2)+' m/s','목표 '+I.Vs+' m/s 이하'+(W.CLe<I.CLmax-1e-3?' (CLmax를 Re에 맞춰 '+W.CLe.toFixed(2)+' 사용)':''),A.Vs_v<=I.Vs+0.3?'g':(A.Vs_v<=I.Vs+1.5?'a':'r'));
  add('실속속도 (비행기 무게)',A.Vs_p.toFixed(2)+' m/s','참고값',A.Vs_p<=I.Vs+0.3?'g':'a');
  add('날개 큐브하중 WCL',A.WCL.toFixed(1)+' g/dm³','≤13 보통 · ≤20 VTOL 착륙이라 허용 · >20 과중',A.WCL<=13?'g':(A.WCL<=20?'a':'r'));
  add('가로세로비 AR',W.AR.toFixed(2),'5.5 ~ 10 (자동 제한)',rng(W.AR,6,10,5.4,10.1));
  if(W.wingLimit==='AR_MIN') add('날개폭 부족','AR '+W.AR.toFixed(2),'이 무게면 날개폭 ≥ '+W.bRec+' mm 권장 (또는 무게 감소)','r');
  if(W.wingLimit==='AR_MAX') add('날개 면적 AR 제한','AR 10','가벼워서 시위를 AR 10에 맞춤 → 실속속도가 목표보다 낮음 (좋음)','g');
  if(W.wingLimit==='CT_MIN') add('끝시위 하한','끝시위 '+W.ct+' mm','레이놀즈수 확보용 끝시위 ≥ '+Math.max(90,0.05*W.b)+' mm 로 시위를 키움','g');
  add('날개끝 Re (실속속도)',(A.re.tipVs/1e3).toFixed(0)+'k','≥ 80k (미만이면 터뷸레이터·워시아웃 4° 유지)',ge(A.re.tipVs,80e3,60e3));
  add('정안정 여유 SM',(A.SM*100).toFixed(1)+' %MAC','10 ~ 22 %',rng(A.SM*100,10,22,5,28));
  add('CG 허용범위',A.cgFwd.toFixed(0)+' ~ '+A.cgAft.toFixed(0)+' (호버 '+A.xCG+' ±'+A.cgHov.toFixed(0)+')','목표 CG x '+A.xCG+' 가 두 범위 안',(A.xCG>=A.cgFwd&&A.xCG<=A.cgAft)?'g':'r');
  add('수평꼬리 용적 Vh',A.Vh.toFixed(3),'0.50 ~ 0.70',rng(A.Vh,0.5,0.7,0.4,0.8));
  add('수직꼬리 용적 Vv',A.Vv.toFixed(3),'0.035 ~ 0.070 (∩ 꼬리는 실효 ×1.2)',rng(A.Vv,0.035,0.07,0.025,0.09));
  add('수평꼬리 AR',T.ARt.toFixed(2),'3 ~ 6',rng(T.ARt,3,6,2.5,7));
  add('수평꼬리 Re (실속속도)',(A.re.stabVs/1e3).toFixed(0)+'k','≥ 60k (미만이면 3~4 mm 평판 또는 터뷸레이터)',ge(A.re.stabVs,60e3,45e3));
  add('수평꼬리 설치각 (트림 계산)',A.itExact.toFixed(1)+'° → 도면 0°','|계산값| ≤ 1.5° 이면 0° 고정 + ±1° 심',Math.abs(A.itExact)<=1.5?'g':'a');
  add('동체 수평 속도 (VTOL/비행기 무게)',A.Vlevel.toFixed(1)+' / '+A.VlevelP.toFixed(1)+' m/s','순항 '+A.Vcr+' m/s 근처 (±3)',Math.abs(A.Vlevel-A.Vcr)<=3?'g':'a');
  add('천이 완료 속도 1.3Vs',A.Vtr.toFixed(1)+' m/s','푸셔가 이 속도까지 가속 가능해야 함','g');
  if(T.xsShift>0) add('수평꼬리 위치 보정',T.xs+' mm (+'+T.xsShift+')','뒤 리프트 프롭이 핀에 닿지 않게 3.22·MAC 기준보다 뒤로 이동','a');
  add('보조익 시작이 붐 바깥',W.ail.y1+' mm','≥ 붐 y + 20 ('+(W.yb+20)+')',W.ail.y1>=W.yb+20?'g':'r');
  /* 간섭 */
  const g2='간섭·VTOL';
  add('뒤 리프트 디스크 ↔ 푸셔 프롭면',C.rearDiskPusher.toFixed(0)+' mm','≥ 40 mm',ge(C.rearDiskPusher,40,20),g2);
  add('리프트 디스크 ↔ 동체 측면',C.diskFus.toFixed(0)+' mm','≥ 20 mm',ge(C.diskFus,20,10),g2);
  add('앞 리프트 디스크 ↔ 주익 LE',C.frontDiskLE.toFixed(0)+' mm','≥ 15 mm',ge(C.frontDiskLE,15,0),g2);
  add('뒤 리프트 디스크 ↔ 주익 TE',C.rearDiskTE.toFixed(0)+' mm','≥ 15 mm',ge(C.rearDiskTE,15,0),g2);
  add('뒤 리프트 디스크 ↔ 수직꼬리 LE',C.rearDiskFin.toFixed(0)+' mm','≥ 20 mm',ge(C.rearDiskFin,20,0),g2);
  add('좌우 리프트 디스크 간격',C.diskLR.toFixed(0)+' mm','≥ 20 mm',ge(C.diskLR,20,5),g2);
  add('푸셔 프롭 팁 ↔ 붐',C.pushBoom.toFixed(0)+' mm','≥ 15 mm',ge(C.pushBoom,15,5),g2);
  add('푸셔 프롭 팁 ↔ 리프트 디스크 안쪽 끝 (y)',C.pushDisk.toFixed(0)+' mm','≥ 5 mm',ge(C.pushDisk,5,0),g2);
  add('푸셔 프롭 팁 ↔ 지면',C.pushGround.toFixed(0)+' mm','≥ 30 mm',ge(C.pushGround,30,15),g2);
  if(T.type==='pi') add('수평꼬리 ↔ 푸셔 후류(팁 위)',C.stabPush.toFixed(0)+' mm','≥ 20 mm (∩ 꼬리)',ge(C.stabPush,20,0),g2);
  else add('수평꼬리 위치 (U)','붐 높이','푸셔 후류 안에 들어감 → 피치 트림 변화 주의','a',g2);
  add('푸셔 모터 스탠드오프',C.standoff.toFixed(0)+' mm','15 ~ 50 mm (모터면→프롭면)',rng(C.standoff,15,50,5,70),g2);
  add('리프트 프롭 크기',L.inch+'" (요구 '+L.reqIn.toFixed(1)+'")','디스크하중 기준 · 기하 상한 내',L.inch>=L.reqIn-0.8?'g':(L.inch>=L.reqIn-2.5?'a':'r'),g2);
  const Pp=D.push; add('푸셔 프롭 크기',Pp.inch+'" (요구 '+Pp.reqIn.toFixed(1)+'", 상한 '+(2*Pp.RpMax/IN).toFixed(1)+'")','정추력 0.5·W 기준 · 붐/리프트 디스크 사이 상한',Pp.inch>=Pp.reqIn-1.0?'g':(Pp.inch>=Pp.reqIn-3?'a':'r'),g2);
  if(F.gear.type==='arch'){ const mf=A.xCG-F.gear.x1, mr=F.gear.x2-A.xCG;
    add('CG가 두 랜딩기어 아치 사이',F.gear.x1+' < '+A.xCG+' < '+F.gear.x2,'앞뒤 여유 모두 ≥ 0.12·L0 ('+fmt(0.12*F.L0)+'), 작으면 붐 다리 4개 권장',(Math.min(mf,mr)>=0.12*F.L0)?'g':(Math.min(mf,mr)>=0.05*F.L0?'a':'r'),g2); }
  else add('착륙 다리 지지 사각형',(2*L.d)+' × '+W.bc+' mm','붐 다리 4개 (N1·N4 아래), CG가 사각형 중심','g',g2);
  const dz=p.zCG-D.push.z;
  add('추력선 ↔ 추정 z_CG',fmt(D.push.z,1)+' / '+fmt(p.zCG,1)+' mm','|Δz| ≤ 0.1·H ('+fmt(0.1*F.H)+'), 크면 스로틀에 피치 변화',Math.abs(dz)<=0.1*F.H?'g':'a',g2);
  /* 구조 */
  const g3='구조';
  add('주스파 외측 응력 (6g, 튜브 100%)',S.outer.sig.toFixed(0)+' MPa · '+tubeTxt(S.outer),'≤ '+S.sigA+' MPa',S.outer.over?'r':(S.outer.sig<=S.sigA?'g':'r'),g3);
  add('주스파 중앙 응력 (6g, 튜브 100%)',S.centre.sig.toFixed(0)+' MPa · '+tubeTxt(S.centre),'≤ '+S.sigA+' MPa',S.centre.over?'r':(S.centre.sig<=S.sigA?'g':'r'),g3);
  add('외측 스파 튜브가 날개 두께 안에',S.outer.D+' mm / 여유 '+(S.fitEnd-S.outer.D).toFixed(1)+' mm','튜브 끝 위치 두께 − 4mm 이내',S.fitEnd-S.outer.D>=0?'g':(S.fitEnd-S.outer.D>=-2?'a':'r'),g3);
  add('중앙 스파 튜브가 날개 두께 안에',S.centre.D+' mm / 여유 '+(S.fitRoot-S.centre.D).toFixed(1)+' mm','뿌리 두께 − 4mm 이내',S.fitRoot-S.centre.D>=0?'g':(S.fitRoot-S.centre.D>=-2?'a':'r'),g3);
  add('노드블록이 날개 두께 안에',(S.blockFit).toFixed(1)+' mm 여유','소켓 벽 3mm 포함',S.blockFit>=0?'g':(S.blockFit>=-4?'a':'r'),g3);
  add('붐 응력 (호버/비행 중 큰 값, 극한)',B.sig.toFixed(0)+' MPa · '+tubeTxt(B.tube),'≤ 150 MPa',B.tube.over?'r':(B.sig<=150?'g':'r'),g3);
  add('붐 모터 기울어짐 (최대추력)',B.tilt.toFixed(2)+'°','≤ 0.75°',B.tilt<=0.75?'g':(B.tilt<=1.2?'a':'r'),g3);
  const rr=B.nHov/B.fn; add('붐 1차 굽힘 진동수 vs 호버 1P',B.fn.toFixed(0)+' Hz / '+B.nHov.toFixed(0)+' Hz','1P/fn ≥ 1.4 (또는 fn/1P ≥ 1.25)',(rr>=1.4||1/rr>=1.25)?'g':((rr>=1.15||1/rr>=1.1)?'a':'r'),g3);
  add('수평꼬리 스파',tubeTxt(T.stabSp)+' · '+T.afS+(T.stabSp.weak?' (처짐 1% 초과)':''),'제한하중 처짐 ≤ 1% 폭',T.stabSp.weak?'a':'g',g3);
  add('핀 스파',tubeTxt(T.finSp)+' · '+T.afF+(T.finSp.weak?' (처짐 2% 초과)':''),'끝 처짐 ≤ 2% 높이',T.finSp.weak?'a':'g',g3);
  add('붐 리브 클램프 반력 (극한)',X.R2.toFixed(0)+' / '+X.R3.toFixed(0)+' N','M3 '+X.nBoltClamp+'개/클램프 (인서트 1개 150 N)','g',g3);
  add('날개 고정 볼트 1개 인장 (극한)',X.FboltWing.toFixed(0)+' N','M4 나일론 ≤ 250 N',X.FboltWing<=250?'g':'a',g3);
  /* 동력·무게 */
  const g4='동력·무게';
  const rW=I.mVtol/p.mVest;
  add('입력 VTOL 무게 / 무게예산 추정',I.mVtol+' / '+p.mVest.toFixed(2)+' kg (×'+rW.toFixed(2)+')','입력이 추정의 0.97~1.25배 (추정 ±20 %, 부족하면 “b에 맞춰 무게 채우기”)',rW>=0.97&&rW<=1.25?'g':(rW>=0.9&&rW<=1.45?'a':'r'),g4);
  add('최악 CG(±'+F.cgRange+') 리프트 추력 여유',p.headroomWorst.toFixed(2)+' 배','≥ 1.7',p.headroomWorst>=1.7?'g':(p.headroomWorst>=1.5?'a':'r'),g4);
  add('CG 맞춤 배터리 중심 x',Math.round(p.xBat)+' mm','동체 안 '+Math.round(p.xBatMin)+' ~ '+Math.round(p.xBatMax)+(F.ext?' (코 '+F.ext+' mm 연장 반영)':''),
      p.xBat>=p.xBatMin-3&&p.xBat<=p.xBatMax?'g':(p.xBat>=p.xBatMin-40&&p.xBat<=p.xBatMax+40?'a':'r'),g4);
  add('배터리 방전율',p.Creq.toFixed(0)+' C','≤ 30 C (일반 LiPo)',p.Creq<=30?'g':(p.Creq<=45?'a':'r'),g4);
  add('서보 필요 토크',p.servoNeed.toFixed(2)+' kg·cm',p.servoG+' g급 서보로 충분',p.servoNeed<=6?'g':'a',g4);
  /* 3D 프린트 */
  D.print.chk.forEach(q=>add(q.name,q.val,q.rule,q.st,'3D 프린트'));
  return c;
}

/* =====================================================================
   SVG 도면 도구
   ===================================================================== */
const f=v=>(Math.round(v*10)/10);
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
class V{
  /* u: 가로 월드좌표, v: 세로 월드좌표 (vDown=false 면 위쪽이 +) */
  constructor(o){ const p=this.p=Object.assign({l:50,r:50,t:44,b:50},o.pad||{});
    Object.assign(this,{u0:o.u0,u1:o.u1,v0:o.v0,v1:o.v1,down:!!o.vDown});
    this.s=o.s||((o.W||1100)-p.l-p.r)/(o.u1-o.u0);
    this.W=(o.u1-o.u0)*this.s+p.l+p.r; this.H=(o.v1-o.v0)*this.s+p.t+p.b; this.e=[]; this.title=o.title||''; }
  X(u){return this.p.l+(u-this.u0)*this.s}
  Y(v){return this.down?this.p.t+(v-this.v0)*this.s:this.p.t+(this.v1-v)*this.s}
  add(s){this.e.push(s);return this}
  line(u1,v1,u2,v2,c){return this.add(`<line class="${c||'ol'}" x1="${f(this.X(u1))}" y1="${f(this.Y(v1))}" x2="${f(this.X(u2))}" y2="${f(this.Y(v2))}"/>`)}
  pl(pts,c,close){ if(!pts.length) return this; const d=pts.map((q,i)=>(i?'L':'M')+f(this.X(q[0]))+' '+f(this.Y(q[1]))).join('')+(close?'Z':''); return this.add(`<path class="${c||'ol'}" d="${d}"/>`)}
  rect(u1,v1,u2,v2,c){return this.pl([[u1,v1],[u2,v1],[u2,v2],[u1,v2]],c,true)}
  circ(u,v,r,c){return this.add(`<circle class="${c||'ol'}" cx="${f(this.X(u))}" cy="${f(this.Y(v))}" r="${f(Math.max(r*this.s,0.5))}"/>`)}
  txt(u,v,s,o){o=o||{}; const x=this.X(u)+(o.dx||0), y=this.Y(v)+(o.dy||0); const rot=o.rot?` transform="rotate(${o.rot} ${f(x)} ${f(y)})"`:''; return this.add(`<text class="${o.c||'lbl'}" x="${f(x)}" y="${f(y)}" text-anchor="${o.a||'middle'}" dominant-baseline="${o.b||'middle'}"${o.size?` style="font-size:${o.size}px"`:''}${rot}>${esc(s)}</text>`)}
  /* 화면좌표 치수선: 대상점 A,B 에서 치수선 위치 L1,L2 로 보조선 */
  dimS(ax,ay,bx,by,l1x,l1y,l2x,l2y,label,vert){
    const e=[]; const ext=(px,py,qx,qy)=>{const dx=qx-px,dy=qy-py,L=Math.hypot(dx,dy); if(L<1)return; const ux=dx/L,uy=dy/L; e.push(`<line class="dimext" x1="${f(px+ux*3)}" y1="${f(py+uy*3)}" x2="${f(qx+ux*6)}" y2="${f(qy+uy*6)}"/>`);};
    ext(ax,ay,l1x,l1y); ext(bx,by,l2x,l2y);
    const dx=l2x-l1x,dy=l2y-l1y,L=Math.hypot(dx,dy)||1,ux=dx/L,uy=dy/L,nx=-uy,ny=ux;
    const ar=(x,y,dir)=>{const tx=x+ux*9*dir, ty=y+uy*9*dir; e.push(`<path class="dimar" d="M${f(x)} ${f(y)}L${f(tx+nx*3.2)} ${f(ty+ny*3.2)}L${f(tx-nx*3.2)} ${f(ty-ny*3.2)}Z"/>`);};
    const short=L<34;
    e.push(`<line class="dimln" x1="${f(l1x-(short?ux*14:0))}" y1="${f(l1y-(short?uy*14:0))}" x2="${f(l2x+(short?ux*14:0))}" y2="${f(l2y+(short?uy*14:0))}"/>`);
    if(short){ar(l1x,l1y,-1);ar(l2x,l2y,1);} else {ar(l1x,l1y,1);ar(l2x,l2y,-1);}
    let mx=(l1x+l2x)/2, my=(l1y+l2y)/2; const lab=esc(label);
    const tw=[...String(label)].reduce((a,ch)=>a+(/[\u1100-\uFFFF]/.test(ch)?13.5:7.7),0)+8;
    const bg=(x,y,anchor,rot)=>e.push(`<rect x="${f(anchor==='start'?x-3:x-tw/2)}" y="${f(y-9)}" width="${f(tw)}" height="18" rx="3" fill="#fff" fill-opacity=".92"${rot?` transform="rotate(-90 ${f(x)} ${f(y)})"`:''}/>`);
    if(vert){ if(short){ const yy=Math.min(l1y,l2y)-26; bg(mx,yy,'middle'); e.push(`<text class="dimt" x="${f(mx)}" y="${f(yy)}" text-anchor="middle" dominant-baseline="middle">${lab}</text>`); }
      else { bg(mx,my,'middle',true); e.push(`<text class="dimt" x="${f(mx)}" y="${f(my)}" text-anchor="middle" dominant-baseline="middle" transform="rotate(-90 ${f(mx)} ${f(my)})">${lab}</text>`); } }
    else { if(short){ mx=Math.max(l1x,l2x)+18; bg(mx,my,'start'); e.push(`<text class="dimt" x="${f(mx)}" y="${f(my)}" text-anchor="start" dominant-baseline="middle">${lab}</text>`);} else { bg(mx,my,'middle'); e.push(`<text class="dimt" x="${f(mx)}" y="${f(my)}" text-anchor="middle" dominant-baseline="middle">${lab}</text>`);} }
    return this.add(e.join(''));
  }
  /* 가로 치수: 점(u1,v1),(u2,v2) 의 u 간격, 치수선 높이 vLine */
  dimH(u1,v1,u2,v2,vLine,label){return this.dimS(this.X(u1),this.Y(v1),this.X(u2),this.Y(v2),this.X(u1),this.Y(vLine),this.X(u2),this.Y(vLine),label??fmt(Math.abs(u2-u1)),false)}
  /* 세로 치수: 점의 v 간격, 치수선 위치 uLine */
  dimV(u1,v1,u2,v2,uLine,label){return this.dimS(this.X(u1),this.Y(v1),this.X(u2),this.Y(v2),this.X(uLine),this.Y(v1),this.X(uLine),this.Y(v2),label??fmt(Math.abs(v2-v1)),true)}
  /* 화면 픽셀 오프셋 → 월드 거리 */
  pv(px){return px/this.s}
  /* 지시선 + 설명 */
  note(u,v,dx,dy,text,c){const x=this.X(u),y=this.Y(v); this.add(`<circle cx="${f(x)}" cy="${f(y)}" r="2.6" fill="#334155"/><polyline class="lead" points="${f(x)},${f(y)} ${f(x+dx)},${f(y+dy)} ${f(x+dx+(dx>=0?10:-10))},${f(y+dy)}"/>`); return this.add(`<text class="${c||'lbl'}" x="${f(x+dx+(dx>=0?13:-13))}" y="${f(y+dy)}" text-anchor="${dx>=0?'start':'end'}" dominant-baseline="middle">${esc(text)}</text>`)}
  cg(u,v,lab){const x=this.X(u),y=this.Y(v),r=9; return this.add(`<g><circle cx="${f(x)}" cy="${f(y)}" r="${r}" fill="#fff" stroke="#000" stroke-width="1.5"/><path d="M${f(x)} ${f(y)}L${f(x+r)} ${f(y)}A${r} ${r} 0 0 1 ${f(x)} ${f(y+r)}Z M${f(x)} ${f(y)}L${f(x-r)} ${f(y)}A${r} ${r} 0 0 1 ${f(x)} ${f(y-r)}Z" fill="#000"/><text class="lbl" x="${f(x+13)}" y="${f(y-12)}" style="font-weight:700">${esc(lab||'CG')}</text></g>`)}
  axes(u,v,lu,lv,len){const x=this.X(u),y=this.Y(v); const L=len||46; const dv=this.down?1:-1;
    return this.add(`<g><line class="axis" x1="${f(x)}" y1="${f(y)}" x2="${f(x+L)}" y2="${f(y)}"/><path d="M${f(x+L)} ${f(y)}l-7 -3.5v7z" fill="#0f766e"/><line class="axis" x1="${f(x)}" y1="${f(y)}" x2="${f(x)}" y2="${f(y+dv*L)}"/><path d="M${f(x)} ${f(y+dv*L)}l-3.5 ${-dv*7}h7z" fill="#0f766e"/><text class="axist" x="${f(x+L+4)}" y="${f(y+4)}">${lu}</text><text class="axist" x="${f(x+5)}" y="${f(y+dv*L+(dv>0?10:-2))}">${lv}</text><circle cx="${f(x)}" cy="${f(y)}" r="3" fill="#0f766e"/></g>`)}
  svg(){return `<svg class="dwg" viewBox="0 0 ${f(this.W)} ${f(this.H)}" style="max-width:${Math.ceil(this.W)}px" xmlns="http://www.w3.org/2000/svg">${this.title?`<text class="ttl" x="14" y="24">${esc(this.title)}</text>`:''}${this.e.join('')}</svg>`}
}
const fmt=(v,d)=>{d=d||0; const r=Number(v).toFixed(d); return r==='-0'?'0':r;};

/* ===================== 공용 형상 생성 ===================== */
function fusSidePts(F,step){step=step||4; const t=[],bt=[]; for(let x=0;x<=F.L+0.01;x+=step){t.push([x,F.ztAt(x)]);bt.push([x,F.zbAt(x)]);} t.push([F.L,F.ztAt(F.L)]); bt.push([F.L,F.zbAt(F.L)]); return t.concat(bt.reverse());}
function fusTopPts(F,step,sign){step=step||4; const a=[],c=[]; for(let x=0;x<=F.L+0.01;x+=step){a.push([x,F.wAt(x)]);c.push([x,-F.wAt(x)]);} a.push([F.L,F.wAt(F.L)]); c.push([F.L,-F.wAt(F.L)]); return a.concat(c.reverse());}
function rrect(cu,w,zt,zb,r,n){ n=n||8; const pts=[]; const hh=(zt-zb)/2, zc=(zt+zb)/2; r=Math.min(r,w,hh); const corners=[[cu+w-r,zc+hh-r,0],[cu-w+r,zc+hh-r,90],[cu-w+r,zc-hh+r,180],[cu+w-r,zc-hh+r,270]]; for(const [x,z,a0] of corners){ for(let i=0;i<=n;i++){const a=(a0+90*i/n)*DEG; pts.push([x+r*Math.cos(a),z+r*Math.sin(a)]);} } return pts;}
function wingFrontPts(D){ const W=D.wing; const ys=[]; const N=24; for(let i=0;i<=N;i++) ys.push(-W.b/2+(W.b/2-W.yb)*i/N); ys.push(-W.yb,0,W.yb); for(let i=0;i<=N;i++) ys.push(W.yb+(W.b/2-W.yb)*i/N); ys.sort((a,b)=>a-b); const s=ys.map(y=>W.sec(y)); return s.map(q=>[q.y,q.zMax]).concat(s.reverse().map(q=>[q.y,q.zMin]));}
function stabSecPts(D){const T=D.tail; return naca00(T.tcS,30).map(([x,z])=>[T.xs+x*T.ch,T.zStabCL+z*T.ch]);}
function finPoly(D){const T=D.tail,B=D.boom; const zr=B.z+B.r+2; return [[T.xFinLE+(T.cfr-T.cft)*(zr-B.z)/T.hf,zr],[T.xFinTE,zr],[T.xFinTE,T.zFinTop],[T.xs,T.zFinTop]];}

/* ===================== 섹션 0 : 요약 ===================== */
function sec0(D){
  const W=D.wing,A=D.aero,T=D.tail,L=D.lift,P=D.push,F=D.fus,B=D.boom,C=D.checks,S=D.spar,p=D.parts,R=D.print;
  const st=n=>{const c=C.find(x=>x.name.startsWith(n)); return c?c.st:'';};
  const card=(k,v,s,cls)=>`<div class="card ${cls||''}"><div class="k">${k}</div><div class="v">${v}</div><div class="s">${s||''}</div></div>`;
  const nG=C.filter(c=>c.st==='g').length, nA=C.filter(c=>c.st==='a').length, nR=C.filter(c=>c.st==='r').length;
  let h=`<div class="cards">`+
   card('날개 면적 S',fmt(W.Sdm2,1)+' dm²','필요 '+fmt(W.Sreq/1e4,1)+' dm² (CLmax '+fmt(W.CLe,2)+')')+
   card('가로세로비 AR',fmt(W.AR,2),'b²/S (5.5~10 자동 제한)',st('가로세로비'))+
   card('평균공력시위 MAC',fmt(W.MAC,1)+' mm','MAC 위치 y = '+fmt(W.yMAC)+' mm')+
   card('뿌리 / 끝 시위',W.cr+' / '+W.ct+' mm','테이퍼 '+W.lam)+
   card('무게중심 CG','x = '+A.xCG+' mm','30% MAC (LE 뒤 '+(A.xCG-W.xLE)+')',st('CG 허용'))+
   card('실속속도',fmt(A.Vs_v,2)+' m/s','비행기 무게: '+fmt(A.Vs_p,2)+' m/s',st('실속속도 (VTOL'))+
   card('날개 큐브하중',fmt(A.WCL,1)+' g/dm³','날개하중 '+fmt(A.WL_v,0)+' g/dm²',st('날개 큐브하중'))+
   card('수평꼬리 용적 Vh',fmt(A.Vh,3),'lh = '+fmt(A.lh)+' mm',st('수평꼬리 용적'))+
   card('수직꼬리 용적 Vv',fmt(A.Vv,3),'핀 2장 합계',st('수직꼬리 용적'))+
   card('정안정 여유',fmt(A.SM*100,1)+' %','NP x = '+fmt(A.xNP)+' mm',st('정안정'))+
   card('동체 길이',F.L+' mm',F.ext?'기본 '+F.L0+' + 코 연장 '+F.ext+' (배터리로 CG 맞춤)':'코 연장 없음',F.ext?'a':'g')+
   card('전장',fmt(D.overall.len)+' mm','프롭 포함 '+fmt(D.overall.lenProps)+' · 높이 '+fmt(D.overall.height))+
   card('붐 길이',fmt(B.L)+' mm',tubeTxt(B.tube)+' 카본튜브 2개',st('붐 응력'))+
   card('리프트 프롭',L.inch+' in','모터 간격 2×'+L.d+' mm',st('리프트 프롭'))+
   card('푸셔 프롭',P.inch+' in','추력선 z = '+fmt(P.z)+' mm')+
   card('추정 VTOL 무게',fmt(p.mVest,2)+' kg','입력 '+D.I.mVtol+' kg · 구조 '+fmt(R.mStruct/1000,2)+' kg',st('입력 VTOL'))+
   card('배터리',p.cells+'S '+p.mAh+' mAh','중심 x = '+fmt(p.xBat)+' (약 '+fmt(p.mBat)+' g)',st('CG 맞춤'))+
   card('검증 결과',nG+' / '+nA+' / '+nR,'양호 / 주의 / 불량',nR?'r':(nA?'a':'g'))+
   `</div>`;
  if(F.ext) h+=`<p class="note"><b>코 연장 ${F.ext} mm</b>: 꼬리·붐 뒷부분·꼬리 서보·푸셔가 무게를 뒤로 끌어서, 원래 동체 길이(${F.L0})로는 배터리를 맨 앞에 넣어도 CG가 30% MAC보다 뒤에 옵니다. 그래서 단면 S3와 S4 사이에 같은 단면의 직선 구간 ${F.ext} mm를 끼워 넣었습니다 (주익·붐·꼬리 전체가 그만큼 뒤로 이동). 고급 입력의 “코 연장”에 숫자를 넣으면 직접 정할 수 있고, 꼬리를 가볍게 만들거나 기수 쪽에 카메라를 실으면 연장을 줄일 수 있습니다.</p>`;
  const grpOrder=['공력','간섭·VTOL','구조','동력·무게','3D 프린트'];
  h+=`<h3>설계 규칙 검증 (자동)</h3><div class="tw"><table><tr><th class="l">항목</th><th>값</th><th class="l">기준</th><th>판정</th></tr>`+
    grpOrder.map(g=>{const cs=C.filter(c=>c.grp===g); if(!cs.length) return ''; return `<tr><th class="l" colspan="4" style="background:#e0e7ff">${g}</th></tr>`+
      cs.map(c=>`<tr><td class="l">${c.name}</td><td>${c.val}</td><td class="l">${c.rule}</td><td><span class="st ${c.st}">${{g:'양호',a:'주의',r:'불량'}[c.st]}</span></td></tr>`).join('');}).join('')+`</table></div>`;
  h+=`<p class="note">초록=규칙 만족, 노랑=허용 범위이지만 확인 필요, 빨강=규칙 위반(입력값 조정 필요). 무게중심(CG)·중립점·스파 강도·무게는 손계산 추정식이므로 첫 비행 전 실제 무게중심을 저울로 맞추고 지상 점검을 하세요.</p>`;
  const row=(a,b,c)=>`<tr><td class="l">${a}</td><td>${b}</td><td class="l">${c||''}</td></tr>`;
  h+=`<h3>주요 치수표</h3><div class="tw"><table><tr><th class="l">부위</th><th>값 (mm)</th><th class="l">비고</th></tr>`+
   row('날개폭 b',W.b)+row('중앙날개 폭 = 붐 간격',W.bc,'붐 중심 y = ±'+W.yb)+row('외측 패널 폭 (한쪽)',W.so)+
   row('주익 LE 위치',W.xLE,'코에서')+row('주익 TE (뿌리/끝)',W.xTE+' / '+W.xTEtip)+row('주 스파 x (직선)',fmt(W.xTube,1),'뿌리 25%, 끝 '+fmt((W.xTube-W.xLE)/W.ct*100,1)+'%')+
   row('설치각 중앙 / 끝',W.inc0+'° / '+W.incTip+'°','외측 패널 선형 워시아웃')+row('상반각 중앙 / 외측','0° / '+W.dih+'°')+
   row('보조익 y',W.ail.y1+' ~ '+W.ail.y2,'힌지 75% 시위')+
   row('동체 길이 / 폭 / 높이',F.L+' / '+F.W+' / '+F.H,F.ext?'코 연장 '+F.ext+' 포함':'')+row('수평꼬리 LE x / 폭 / 시위',T.xs+' / '+T.bs+' / '+T.ch,T.afS+', 설치각 0° (동체 기준선과 평행)')+
   row('수직꼬리 높이 / 뿌리 / 윗시위',T.hf+' / '+T.cfr+' / '+T.cft,T.afF+', 붐 중심선→수평판 아랫면')+
   row('앞 / 뒤 리프트 모터 x',L.xf+' / '+L.xr,'CG ∓ '+L.d)+row('붐 시작 / 끝 x',B.x0+' / '+B.x1,'길이 '+B.L)+row('붐 중심 z',fmt(B.z,1),'날개 하면 − 반지름 − 2')+
   row('붐 리브(노드블록) x',S.xBlk0+' ~ '+S.xBlk1,'폭 '+S.wBlk+' × 길이 '+S.lBlk+' (주스파~뒤스파)')+
   row('푸셔 프롭면 x',fmt(P.x),'max(주익 TE + 35, 동체 끝 + 20)')+
   (F.gear.type==='arch'?row('랜딩기어 아치 x / 폭 / 높이',F.gear.x1+', '+F.gear.x2+' / '+F.gear.track+' / '+F.gear.h,'CG ±'+fmt(A.xCG-F.gear.x1)):row('착륙 다리 (붐 4개) x / 길이',L.xf+', '+L.xr+' / '+F.gear.legs.h,tubeTxt(F.gear.legs.tube)+' + TPU 발'))+
   row('배터리 베이 x',F.bay.x1+' ~ '+F.bay.x2,'배터리 중심 '+fmt(p.xBat)+' 에서 CG 맞음')+
   row('유효 설치각 / 꼬리 설치각',fmt(A.iEff,2)+'° / 0°','결합각 뿌리 '+W.inc0+'°, 유효 '+fmt(A.iEff,2)+'° (트림 계산 꼬리 '+fmt(A.itExact,1)+'°)')+
   row('순항 / 천이 / 동체수평 속도',A.Vcr+' / '+fmt(A.Vtr,1)+' / '+fmt(A.Vlevel,1)+' m/s','순항 CL '+fmt(A.CLcr,2))+
   row('중립점 / SM / 동체보정',fmt(A.xNP)+' / '+fmt(A.SM*100,1)+' % / '+fmt(A.dFus*100,1)+' %MAC','NP=0.25+η·Vh·(a_t/a_w)(1−dε/dα)−0.526·Wf²L/(S·MAC)')+
   row('CG 허용 범위','x '+fmt(A.cgFwd)+' ~ '+fmt(A.cgAft),'호버 기준 '+A.xCG+' ±'+fmt(A.cgHov)+' mm (배터리 위치로 맞춤)')+
   row('레이놀즈수 MAC·끝·꼬리 (실속속도)',[A.re.macVs,A.re.tipVs,A.re.stabVs].map(v=>(v/1e3).toFixed(0)+'k').join(' / '))+
   `</table></div>`;
  return h;
}

/* ===================== 섹션 1 : 3면도 ===================== */
function sec1(D){
  const W=D.wing,F=D.fus,T=D.tail,B=D.boom,L=D.lift,P=D.push,A=D.aero;
  const uMax=W.b/2+150; const s=(1100-80)/(2*uMax);
  const legend=`<div class="legend"><span><i style="background:#dbeafe"></i>주익</span><span><i style="background:#e5e7eb"></i>동체</span><span><i style="background:#ccfbf1"></i>꼬리</span><span><i style="background:#4b5563"></i>붐</span><span><i style="background:#fff;border:1.5px dashed #ea580c"></i>프롭 회전면</span><span><i style="background:#93c5fd"></i>보조익/조종면</span><span><i style="background:#fde68a"></i>노드블록</span></div>`;
  // ---- 평면도
  const v0=Math.min(B.x0,L.xf-L.R)-60, v1=Math.max(B.x1,L.xr+L.R)+40;
  const t=new V({u0:-uMax,u1:uMax,v0,v1,s,vDown:true,pad:{l:40,r:40,t:120,b:70},title:'평면도 (위에서 본 모습, 코가 위쪽)'});
  t.pl(fusTopPts(F).map(p=>[p[1],p[0]]),'fus',true);
  for(const sy of[-1,1]) t.rect(sy*W.yb-B.r,B.x0,sy*W.yb+B.r,B.x1,'boom');
  if(T.type==='pi'){ for(const sy of[-1,1]) t.rect(sy*W.yb-T.tFr/2,T.xFinLE,sy*W.yb+T.tFr/2,T.xFinTE,'tail'); t.rect(-W.yb-T.tFt/2,T.xs,W.yb+T.tFt/2,T.xs+T.ch,'tail'); t.rect(-W.yb+T.tFt/2,T.xs+T.ch-T.elevC,W.yb-T.tFt/2,T.xs+T.ch,'tctrl'); }
  else { t.rect(-W.yb,T.xs,W.yb,T.xs+T.ch,'tail'); t.rect(-W.yb+T.tFt/2,T.xs+T.ch-T.elevC,W.yb-T.tFt/2,T.xs+T.ch,'tctrl'); for(const sy of[-1,1]) t.rect(sy*W.yb-T.tFr/2,T.xFinLE,sy*W.yb+T.tFr/2,T.xFinTE,'tail'); }
  const wp=[[-W.b/2,W.xLE],[W.b/2,W.xLE],[W.b/2,W.xLE+W.ct],[W.yb,W.xLE+W.cr],[-W.yb,W.xLE+W.cr],[-W.b/2,W.xLE+W.ct]];
  t.pl(wp,'wing',true);
  for(const sy of[-1,1]){ const a=W.ail; t.pl([[sy*a.y1,W.xLE+0.75*W.chord(a.y1)],[sy*a.y2,W.xLE+0.75*W.chord(a.y2)],[sy*a.y2,W.xLE+W.chord(a.y2)],[sy*a.y1,W.xLE+W.chord(a.y1)]],'ctrl',true); t.line(sy*W.yb,W.xLE,sy*W.yb,W.xLE+W.cr,'ol'); }
  t.line(-D.spar.yEnd,W.xTube,D.spar.yEnd,W.xTube,'spar');
  for(const sy of[-1,1]) t.rect(sy*W.yb-D.spar.wBlk/2,D.spar.xBlk0,sy*W.yb+D.spar.wBlk/2,D.spar.xBlk1,'node');
  for(const xm of[L.xf,L.xr]) for(const sy of[-1,1]){ t.circ(sy*W.yb,xm,L.R,'prop'); t.circ(sy*W.yb,xm,L.motorD/2,'motor'); }
  t.rect(-P.motorD/2,F.L,P.motorD/2,P.x-3,'motor'); t.line(-P.R,P.x,P.R,P.x,'propl');
  t.line(0,v0+10,0,v1-10,'cl');
  t.cg(0,A.xCG);
  t.axes(-uMax+20,v0-t.pv(80),'+y','+x',34);
  // 치수
  t.dimH(-W.b/2,W.xLE,W.b/2,W.xLE,v0-t.pv(70),'날개폭 '+W.b);
  t.dimH(-W.yb,B.x0,W.yb,B.x0,v0-t.pv(36),'붐 간격 '+W.bc);
  t.dimV(W.b/2,W.xLE,W.b/2,W.xLE+W.ct,W.b/2+t.pv(22),'끝 '+W.ct);
  t.dimV(-W.yb,W.xLE,-W.yb,W.xLE+W.cr,-W.yb-t.pv(20),'뿌리 '+W.cr);
  t.line(-uMax+t.pv(8),0,-F.wAt(5),0,'cl'); t.txt(-uMax+t.pv(8),0,'x=0 (코 끝)',{a:'start',dy:-10,c:'lbls'});
  t.dimV(-uMax+t.pv(20),0,-W.b/2,W.xLE,-W.b/2-t.pv(16),'LE '+W.xLE);
  t.dimV(-uMax+t.pv(20),0,-W.b/2,A.xCG,-W.b/2-t.pv(44),'CG '+A.xCG);
  t.dimV(-uMax+t.pv(20),0,-W.yb,T.xs,-W.b/2-t.pv(72),'수평꼬리 LE '+T.xs);
  t.dimV(-uMax+t.pv(20),0,-W.yb,B.x1,-W.b/2-t.pv(100),'붐 끝 '+B.x1);
  t.dimV(W.yb+L.R,L.xf,W.yb+L.R,L.xr,W.yb+L.R+t.pv(18),'리프트 모터 간격 '+(2*L.d));
  t.dimV(W.b/2,L.xf,W.b/2,B.x0,W.b/2+t.pv(40),'붐 앞끝 '+B.x0);
  t.dimH(-W.yb-L.R,L.xf,-W.yb+L.R,L.xf,L.xf-L.R-t.pv(14),'Ø'+fmt(2*L.R));
  t.txt(-W.yb,L.xf-L.R-t.pv(36),'리프트 프롭 '+L.inch+'"',{c:'lbl'});
  t.note(P.R*0.7,P.x,40,30,'푸셔 '+P.inch+'" (x='+fmt(P.x)+')');
  t.note(W.yb*1.0+W.so*0.6,W.xLE+0.85*W.chord(W.yb+W.so*0.6),30,40,'보조익');
  t.note(-W.yb*0.3,W.xTube,-40,-60,'주 스파 (직선)');
  // ---- 측면도
  const zTopV=D.zTop+30, zBot=F.gear.zG-30;
  const sx0=Math.min(B.x0,L.xf-L.R,0)-50, sx1=Math.max(B.x1,L.xr+L.R)+60;
  const sd=new V({u0:sx0,u1:sx1,v0:zBot,v1:zTopV,s,pad:{l:40,r:110,t:84,b:80},title:'측면도 (오른쪽에서 본 모습)'});
  sd.line(sx0,F.gear.zG,sx1,F.gear.zG,'ground');
  sd.pl(fusSidePts(F),'fus',true);
  if(F.gear.type==='arch') for(const xg of[F.gear.x1,F.gear.x2]) sd.line(xg,F.zbAt(xg),xg,F.gear.zG,'gear');
  else for(const xm of[L.xf,L.xr]) sd.line(xm,B.z-B.r,xm,F.gear.zG,'gear');
  sd.pl(W.sec(0).pts,'wing',true);
  sd.rect(B.x0,B.z-B.r,B.x1,B.z+B.r,'boom');
  for(const xm of[L.xf,L.xr]){ sd.rect(xm-L.motorD/2,B.z+B.r,xm+L.motorD/2,L.zProp-4,'motor'); sd.line(xm-L.R,L.zProp,xm+L.R,L.zProp,'propl'); }
  sd.rect(T.xFinTE-T.jointL,B.z-B.r-3,T.xFinTE,B.z+B.r+3,'node');
  sd.rect(D.spar.xBlk0,B.z-B.r-3,D.spar.xBlk1,B.z+B.r+3,'node');
  sd.pl(finPoly(D),'tail',true); sd.pl(stabSecPts(D),'tail',true);
  sd.rect(F.L,P.z-P.motorD/2,P.x-3,P.z+P.motorD/2,'motor'); sd.line(P.x,P.z-P.R,P.x,P.z+P.R,'propl');
  sd.line(sx0+10,0,sx1-10,0,'cl'); sd.txt(sx0+12,0,'z=0',{a:'start',dy:-9,c:'lbls'});
  sd.cg(A.xCG,0);
  sd.axes(sx0+15,zTopV-sd.pv(10),'+x','+z',36);
  const yl=zBot-sd.pv(20);
  sd.dimH(0,0,F.L,0,zBot-sd.pv(18),'동체 '+F.L);
  sd.dimH(B.x0,B.z,B.x1,B.z,zBot-sd.pv(46),'붐 '+B.L);
  sd.dimH(Math.min(0,B.x0),0,B.x1,B.z,zBot-sd.pv(72),'전장 '+fmt(D.overall.len));
  sd.dimV(B.x1,F.gear.zG,B.x1,D.zTop,sx1+sd.pv(60),'높이 '+fmt(D.overall.height));
  sd.dimV(T.xFinTE,B.z,T.xFinTE,T.zFinTop,T.xFinTE+sd.pv(26),'핀 '+T.hf);
  sd.dimV(P.x,F.gear.zG,P.x,P.z-P.R,P.x+sd.pv(24),null);
  sd.note(W.xLE+W.cr*0.5,W.sec(0).zMax,30,-26,'설치각 +'+W.inc0+'°');
  // ---- 정면도
  const fv=new V({u0:-uMax,u1:uMax,v0:zBot,v1:zTopV,s,pad:{l:40,r:40,t:60,b:90},title:'정면도 (앞에서 본 모습)'});
  fv.line(-uMax,F.gear.zG,uMax,F.gear.zG,'ground');
  fv.circ(0,P.z,P.R,'prop');
  const g=F.gear, wb=F.W*0.32;
  if(g.type==='arch') fv.add(`<path class="gear" d="M${f(fv.X(-g.track/2))} ${f(fv.Y(g.zG))} Q${f(fv.X(-g.track/2))} ${f(fv.Y(F.zbMin))} ${f(fv.X(-wb))} ${f(fv.Y(F.zbMin))} L${f(fv.X(wb))} ${f(fv.Y(F.zbMin))} Q${f(fv.X(g.track/2))} ${f(fv.Y(F.zbMin))} ${f(fv.X(g.track/2))} ${f(fv.Y(g.zG))}"/>`);
  else for(const sy of[-1,1]) fv.line(sy*W.yb,B.z-B.r,sy*W.yb,g.zG,'gear');
  const sm=F.st[6]; fv.pl(rrect(0,sm.w,sm.zt,sm.zb,sm.rc),'fus',true);
  fv.pl(wingFrontPts(D),'wing',true);
  for(const sy of[-1,1]){ const u=sy*W.yb;
    fv.rect(u-T.tFr/2,B.z,u+T.tFr/2,T.zFinTop,'tail');
    fv.circ(u,B.z,B.r+3,'node'); fv.circ(u,B.z,B.r,'boom');
    fv.rect(u-L.motorD/2,B.z+B.r,u+L.motorD/2,L.zProp-4,'motor'); fv.line(u-L.R,L.zProp,u+L.R,L.zProp,'propl'); }
  if(T.type==='pi') fv.rect(-W.yb-T.tFt/2,T.zStabUnder,W.yb+T.tFt/2,T.zStabUnder+T.tS,'tail'); else fv.rect(-W.yb,B.z-T.tS/2,W.yb,B.z+T.tS/2,'tail');
  fv.line(0,zBot+10,0,zTopV-10,'cl');
  fv.dimH(-W.b/2,W.sec(W.b/2).zMin,W.b/2,W.sec(W.b/2).zMin,g.zG-fv.pv(52),'날개폭 '+W.b);
  fv.dimH(-W.yb,T.zFinTop,W.yb,T.zFinTop,D.zTop+fv.pv(22),'붐 간격 '+W.bc);
  if(g.type==='arch') fv.dimH(-g.track/2,g.zG,g.track/2,g.zG,g.zG-fv.pv(26),'기어 폭 '+g.track); else fv.dimH(-W.yb,g.zG,W.yb,g.zG,g.zG-fv.pv(26),'착륙 다리 간격 '+W.bc);
  fv.dimV(W.yb,B.z,W.yb,T.zFinTop,W.yb+fv.pv(30),'핀 '+T.hf);
  fv.note(W.b/2-W.so*0.3,W.zTubeAt(W.b/2-W.so*0.3)+8,10,-40,'외측 상반각 '+W.dih+'°');
  fv.note(-P.R*0.7,P.z+P.R*0.7,-60,-40,'푸셔 Ø'+fmt(2*P.R));
  return legend+t.svg()+`<p class="cap">평면도: 점선 원 = 리프트 프롭 회전면 (${L.inch}"), 주황 굵은선 = 푸셔 프롭 회전면, 보라 점선 = 주 스파 튜브. ● CG = x ${A.xCG} mm (30% MAC), 리프트 모터 4개의 중심이 정확히 CG 위에 옵니다.</p>`+sd.svg()+`<p class="cap">측면도: 지면선은 랜딩기어 바닥(z = ${fmt(F.gear.zG)}). 푸셔 프롭 팁의 지면 여유 ${fmt(D.clr.pushGround)} mm. 노란 막대 = 붐 리브(노드블록, x ${D.spar.xBlk0}~${D.spar.xBlk1})와 붐-핀 조인트블록(길이 ${T.jointL}).${F.ext?' 동체는 코가 '+F.ext+' mm 연장된 상태입니다.':''}</p>`+fv.svg();
}

/* ===================== 섹션 2 : 동체 ===================== */
function sec2(D){
  const W=D.wing,F=D.fus,A=D.aero,P=D.push,c=F.comp,T=D.tail;
  const sR=W.sec(0);
  const u0=-40,u1=Math.max(F.L,P.x)+20, sd0pv=px=>px*(u1-u0)/(1100-180);   // 화면 px → mm (아래 V 의 축척과 같음)
  const v1=Math.max(sR.zMax,F.zSad+c.gps.h+10)+20+sd0pv(34), v0=F.zbMin-20;
  const sd=new V({u0,u1,v0,v1,W:1100,pad:{l:30,r:150,t:120,b:150},title:'동체 측면도 · 내부 배치 (단위 mm, z=0 기준선)'});
  sd.rect(F.xSad0,F.zSad,W.xLE+W.cr,F.zSad+2,'box');
  sd.pl(fusSidePts(F,3),'fus',true);
  for(const s of F.st){ if(s.i===0) continue; sd.line(s.x,s.zb,s.x,s.zt,'sta'); }
  F.st.forEach(s=>sd.txt(s.x,v1,'S'+s.i,{dy:-6,c:'lbls'}));
  // 구성품
  const bx=c.bat; sd.rect(bx.x1,bx.z1,bx.x2,bx.z2,'bat'); sd.txt((bx.x1+bx.x2)/2,(bx.z1+bx.z2)/2,'배터리 베이',{c:'lbls'});
  sd.rect(c.fc.x1,c.fc.z1,c.fc.x2,c.fc.z2,'box'); sd.txt((c.fc.x1+c.fc.x2)/2,(c.fc.z1+c.fc.z2)/2,'FC',{c:'lbls'});
  sd.rect(c.rx.x1,c.rx.z1,c.rx.x2,c.rx.z2,'box'); sd.txt((c.rx.x1+c.rx.x2)/2,(c.rx.z1+c.rx.z2)/2,'RX/텔레메트리',{c:'lbls'});
  sd.rect(c.esc.x1,c.esc.z1,c.esc.x2,c.esc.z2,'esc'); sd.txt((c.esc.x1+c.esc.x2)/2,(c.esc.z1+c.esc.z2)/2,'ESC',{c:'lbls'});
  sd.rect(c.pay.x1,F.zbAt((c.pay.x1+c.pay.x2)/2)+6,c.pay.x2,0,'hid');
  sd.rect(F.L-D.struct.tFw,F.st[11].zb+3,F.L,F.st[11].zt-3,'node');
  sd.rect(F.L,P.z-P.motorD/2,P.x-3,P.z+P.motorD/2,'motor'); sd.line(P.x,P.z-P.R*0.5,P.x,P.z+P.R*0.5,'propl');
  sd.pl(sR.pts,'wingg',true);
  sd.circ(W.xTube,sR.zTube,D.spar.centre.D/2,'sparh');
  sd.line(c.gps.x,F.zSad+(sR.zMax-F.zSad),c.gps.x,F.zSad+c.gps.h,'ol'); sd.rect(c.gps.x-20,F.zSad+c.gps.h,c.gps.x+20,F.zSad+c.gps.h+10,'box');
  sd.line(F.hatch.x1,F.ztAt(F.hatch.x1)+1,F.hatch.x1,F.ztAt(F.hatch.x1)-6,'hatch');
  const hp=[]; for(let x=F.hatch.x1;x<=F.hatch.x2;x+=4) hp.push([x,F.ztAt(x)]); sd.pl(hp,'hatch');
  if(F.gear.type==='arch') for(const xg of[F.gear.x1,F.gear.x2]) { sd.rect(xg-15,F.zbAt(xg),xg+15,F.zbAt(xg)+4,'node'); sd.line(xg,F.zbAt(xg),xg,F.zbAt(xg)-25,'gear'); }
  for(const xc of F.cuts.cuts){ sd.line(xc,F.zbAt(xc)-12,xc,F.ztAt(xc)+12,'cut'); sd.txt(xc,F.ztAt(xc),'분할 '+xc,{dy:-14,c:'cutt'}); }
  for(const b of F.bolts) sd.line(b[0],F.zSad-12,b[0],F.zSad+6,'hid');
  sd.line(u0+5,0,u1-5,0,'cl');
  sd.cg(A.xCG,0);
  sd.line(A.xCG-F.cgRange,F.zbMin-6,A.xCG+F.cgRange,F.zbMin-6,'cgr'); sd.txt(A.xCG,F.zbMin-6,'CG 허용 ±'+F.cgRange,{dy:13,c:'lbls'});
  sd.note(F.hatch.x1+(F.hatch.x2-F.hatch.x1)*0.45,F.ztAt(F.hatch.x1+(F.hatch.x2-F.hatch.x1)*0.45),-40,-38,'윗 해치 (칼선 홈 → 조립 후 잘라냄, 자석 고정)');
  sd.note(c.gps.x,F.zSad+c.gps.h+10,30,-10,'GPS 마스트 (날개 위)');
  sd.note(W.xLE+W.cr*0.8,F.zSad+1,40,-46,'날개 새들 (평평, z='+F.zSad+')');
  sd.note((c.pay.x1+c.pay.x2)/2,F.zbAt((c.pay.x1+c.pay.x2)/2)+8,-10,40,'카메라/페이로드 (배 아래 창)');
  sd.note(F.L-2,F.st[11].zb+4,16,46,'방화벽 '+D.struct.tFw+' mm (x='+F.L+')');
  if(F.gear.type==='arch') sd.note(F.gear.x1,F.zbAt(F.gear.x1)-20,-40,24,'기어 하드포인트');
  // 치수 행 (아래)
  const row=i=>v0-sd.pv(24+i*28);
  if(F.gear.type==='arch'){ sd.dimH(0,0,F.gear.x1,F.zbAt(F.gear.x1),row(0),'기어 '+F.gear.x1); sd.dimH(F.gear.x1,F.zbAt(F.gear.x1),F.gear.x2,F.zbAt(F.gear.x2),row(0),'기어 간격 '+(F.gear.x2-F.gear.x1)); }
  else sd.dimH(0,0,A.xCG,0,row(0),'CG '+A.xCG);
  sd.dimH(0,0,bx.x1,bx.z1,row(1),'베이 시작 '+bx.x1); sd.dimH(bx.x1,bx.z1,bx.x2,bx.z1,row(1),'배터리 베이 '+(bx.x2-bx.x1));
  sd.dimH(0,0,F.xBel0,F.zbAt(F.xBel0),row(2),'평평한 바닥 시작 '+F.xBel0); sd.dimH(F.xBel0,F.zbMin,F.xBel1,F.zbMin,row(2),'평평한 바닥 '+(F.xBel1-F.xBel0));
  sd.dimH(0,0,F.L,0,row(3),'동체 길이 '+F.L); sd.dimH(F.L,P.z,P.x,P.z,row(3),'스탠드오프 '+fmt(F.mount.standoff));
  // 치수 행 (위)
  const rowU=i=>v1+sd.pv(20+i*28);
  sd.dimH(0,0,F.hatch.x1,F.ztAt(F.hatch.x1),rowU(0),'해치 '+F.hatch.x1); sd.dimH(F.hatch.x1,F.ztAt(F.hatch.x1),F.hatch.x2,F.ztAt(F.hatch.x2),rowU(0),'해치 길이 '+(F.hatch.x2-F.hatch.x1));
  sd.dimH(0,0,F.xSad0,F.zSad,rowU(1),'새들 시작 '+F.xSad0); sd.dimH(0,0,W.xLE,sR.zMax,rowU(2),'주익 LE '+W.xLE);
  sd.dimH(W.xLE,sR.zMax,W.xLE+W.cr,sR.zMax,rowU(2),'뿌리 시위 '+W.cr);
  sd.dimV(F.st[6].x,F.st[6].zb,F.st[6].x,F.st[6].zt,F.st[6].x+sd.pv(18),'높이 '+(F.st[6].zt-F.st[6].zb));
  sd.dimV(F.L,0,F.L,P.z,F.L-sd.pv(16),null);
  // ---- 평면 윤곽
  const tv=new V({u0,u1,v0:-F.W/2-20,v1:F.W/2+20,W:1100,pad:{l:30,r:150,t:70,b:50},title:'동체 평면도 (위에서)'});
  tv.pl(fusTopPts(F,3),'fus',true);
  for(const s of F.st){ if(s.i===0) continue; tv.line(s.x,-s.w,s.x,s.w,'sta'); }
  tv.rect(W.xLE,-F.wAt(W.xLE),W.xLE+W.cr,F.wAt(W.xLE),'wingg');
  const hw=x=>Math.max(0,F.wAt(x)-6);
  const hpp=[]; for(let x=F.hatch.x1;x<=F.hatch.x2;x+=4) hpp.push([x,hw(x)]); for(let x=F.hatch.x2;x>=F.hatch.x1;x-=4) hpp.push([x,-hw(x)]); tv.pl(hpp,'hatch',true);
  for(const b of F.bolts) for(const sy of[-1,1]) tv.circ(b[0],sy*b[1],2.5,'ol');
  if(F.gear.type==='arch') for(const xg of[F.gear.x1,F.gear.x2]) tv.rect(xg-15,-F.wAt(xg)+8,xg+15,F.wAt(xg)-8,'hid');
  for(const xc of F.cuts.cuts) tv.line(xc,-F.wAt(xc)-10,xc,F.wAt(xc)+10,'cut');
  tv.line(u0+5,0,u1-5,0,'cl');
  tv.dimV(F.st[6].x,-F.st[6].w,F.st[6].x,F.st[6].w,F.st[6].x+tv.pv(16),'폭 '+(2*F.st[6].w));
  tv.dimV(F.st[2].x,-F.st[2].w,F.st[2].x,F.st[2].w,F.st[2].x+tv.pv(16),null);
  tv.dimV(F.L,-F.st[11].w,F.L,F.st[11].w,F.L+tv.pv(18),null);
  tv.note(F.bolts[1][0],F.bolts[1][1],30,-30,'날개 고정 볼트 4개 (M4 나일론)');
  tv.note(W.xLE+10,-F.wAt(W.xLE),20,30,'주익 자리');
  // ---- 단면표
  let tb=`<div class="tw"><table><tr><th>단면</th><th>x</th><th>반폭 w</th><th>z 윗면</th><th>z 아랫면</th><th>폭 2w</th><th>높이</th><th>중심 z</th><th>모서리 R</th></tr>`;
  for(const s of F.st) tb+=`<tr><td>S${s.i}</td><td><b>${s.x}</b></td><td>${s.w}</td><td>${s.zt}</td><td>${s.zb}</td><td>${2*s.w}</td><td>${s.zt-s.zb}</td><td>${fmt(s.zc,1)}</td><td>${s.rc}</td></tr>`;
  tb+=`</table></div>`;
  // ---- 단면 4개
  const pick=[3,5,7,10].map(i=>F.st[i]);
  const gap=F.W*0.95, span=pick.length*(F.W+gap);
  const cs=new V({u0:-F.W/2-gap*0.5,u1:-F.W/2-gap*0.5+span,v0:F.zbMin-30,v1:F.zSad+30,W:1100,pad:{l:20,r:20,t:60,b:40},title:'동체 단면 (앞에서 본 모습, 모서리 둥근 사각형)'});
  pick.forEach((s,j)=>{ const cu=j*(F.W+gap);
    cs.line(cu-F.W/2-gap*0.35,0,cu+F.W/2+gap*0.35,0,'cl'); cs.line(cu,s.zb-15,cu,s.zt+15,'cl');
    cs.pl(rrect(cu,s.w,s.zt,s.zb,s.rc),'fus',true);
    const tw=D.print.tF; cs.pl(rrect(cu,Math.max(1,s.w-tw),s.zt-tw,s.zb+tw,Math.max(0,s.rc-tw)),'hid',true);
    cs.txt(cu,F.zSad+26,'S'+s.i+'  x = '+s.x,{c:'lbl',size:14});
    cs.dimH(cu-s.w,s.zb,cu+s.w,s.zb,F.zbMin-cs.pv(22),''+2*s.w);
    cs.dimV(cu+s.w,s.zb,cu+s.w,s.zt,cu+s.w+cs.pv(18),''+(s.zt-s.zb));
    cs.txt(cu-s.w-cs.pv(6),s.zt,'z '+s.zt,{a:'end',c:'lbls'}); cs.txt(cu-s.w-cs.pv(6),s.zb,'z '+s.zb,{a:'end',c:'lbls'});
    cs.txt(cu,s.zc,'R'+s.rc,{c:'lbls'}); });
  const lay=`<div class="tw"><table><tr><th class="l">구성품</th><th>x 범위</th><th>z 범위</th><th class="l">메모</th></tr>
   <tr><td class="l">배터리 베이</td><td>${c.bat.x1} ~ ${c.bat.x2}</td><td>${c.bat.z1} ~ ${c.bat.z2}</td><td class="l">무게예산 기준 배터리(${D.parts.cells}S ${D.parts.mAh} mAh, 약 ${fmt(D.parts.batLen)} mm) 중심 <b>x ${fmt(D.parts.xBat)}</b>에서 CG = ${A.xCG}. 실제 무게중심을 재서 배터리를 ±${F.cgRange} 안에서 밀어 맞춤. 벨크로+스트랩.</td></tr>
   <tr><td class="l">FC (비행제어기)</td><td>${c.fc.x1} ~ ${c.fc.x2}</td><td>${c.fc.z1} ~ ${c.fc.z2}</td><td class="l">배터리 위 선반, CG 근처, 방진 마운트</td></tr>
   <tr><td class="l">GPS/나침반</td><td>${c.gps.x}</td><td>새들 + ${c.gps.h}</td><td class="l">날개 윗면 마스트 (전원선·배터리에서 멀리)</td></tr>
   <tr><td class="l">수신기/텔레메트리</td><td>${c.rx.x1} ~ ${c.rx.x2}</td><td>${c.rx.z1} ~ ${c.rx.z2}</td><td class="l">해치 아래, 안테나는 동체 밖</td></tr>
   <tr><td class="l">푸셔 ESC</td><td>${c.esc.x1} ~ ${c.esc.x2}</td><td>${c.esc.z1} ~ ${c.esc.z2}</td><td class="l">꼬리콘 안, 냉각 공기구멍</td></tr>
   <tr><td class="l">리프트 ESC 4개</td><td colspan="2">붐 위 각 모터 마운트 아래</td><td class="l">동체에는 배터리 → 붐 전원선만</td></tr>
   <tr><td class="l">윗 해치</td><td>${F.hatch.x1} ~ ${F.hatch.x2}</td><td>윗면</td><td class="l">테두리 6 mm 안쪽에 폭 0.6 mm 칼선 홈만 모델링 → 조각을 다 붙인 뒤 칼로 잘라냄 (분할선과 무관하게 한 장), 자석 4개</td></tr>
   <tr><td class="l">날개 새들</td><td>${F.xSad0} ~ ${F.L}</td><td>z = ${F.zSad}</td><td class="l">평평한 윗면. 중앙날개 아래에 쐐기 패드(앞 ${fmt(W.padLE,1)} → 뒤 0 mm) 일체 출력</td></tr>
   <tr><td class="l">날개 고정 볼트</td><td>${F.bolts.map(b=>b[0]).join(', ')}</td><td>y ±${F.bolts[0][1]}</td><td class="l">동체 안쪽에 M4 너트 매립 블록</td></tr>
   ${F.gear.type==='arch'?`<tr><td class="l">랜딩기어 하드포인트</td><td>${F.gear.x1}, ${F.gear.x2}</td><td>바닥</td><td class="l">30 × ${F.W-16} mm 합판/카본판 매립, M3 볼트 ${D.struct.nBoltGear}개씩 (CG 앞뒤 ±${fmt(A.xCG-F.gear.x1)})</td></tr>`:`<tr><td class="l">착륙 다리</td><td colspan="2">붐 N1·N4 아래 4개</td><td class="l">동체 바닥에는 하드포인트 없음</td></tr>`}
   <tr><td class="l">방화벽 (모터판)</td><td>${F.L-D.struct.tFw} ~ ${F.L}</td><td>추력선 z = ${fmt(P.z,1)}</td><td class="l">${D.struct.tFw} mm PETG-CF(없으면 PETG) 별도 출력, 꼬리콘 끝(S11)은 열어 두고 6 mm 턱에 끼워 M3 인서트 4개. 다운·사이드 스러스트 0°. LW-PLA는 55 °C에서 물러지므로 모터 주변 금지</td></tr>
   <tr><td class="l">무게중심 높이 (추정)</td><td colspan="2">z_CG ≈ ${fmt(D.parts.zCG,1)} (추력선 ${fmt(P.z,1)})</td><td class="l">추력선이 CG보다 ${fmt(D.parts.zCG-P.z,1)} mm ${D.parts.zCG>P.z?'아래 → 스로틀을 올리면 약하게 기수 들림':'위 → 스로틀을 올리면 약하게 기수 숙임'}. 무거운 부품(배터리)을 아래쪽에 두면 줄어듭니다.</td></tr>
   <tr><td class="l">출력 분할선</td><td colspan="2">${F.cuts.cuts.join(', ')} (${F.cuts.n}조각)</td><td class="l">조각마다 10 mm 겹침 칼라(턱) 두고 CA/에폭시 접착. 분할선은 기어·날개볼트·코끝·방화벽 자리를 피해 자동 배치</td></tr></table></div>`;
  return sd.svg()+`<p class="cap">회색 세로선 = 단면 위치(S0~S11). 빨간 일점쇄선 = 출력 분할선. 초록 막대 = CG 허용 범위. 점선 = 주익 뿌리 단면(동체 위에 얹힘).</p>`+tv.svg()+`<h3>단면표 (Fusion에 그대로 입력)</h3>`+tb+cs.svg()+`<p class="cap">단면은 <b>폭 2w × 높이, 모서리 R</b>의 둥근 사각형이며 중심이 z = 중심 z 에 놓입니다. 안쪽 점선 = 벽 두께 ${D.print.tF} mm (LW-PLA 2줄, 셸).</p><h3>내부 배치</h3>`+lay;
}

/* ===================== 섹션 3 : 날개 ===================== */
function sec3(D){
  const W=D.wing,S=D.spar,F=D.fus,B=D.boom;
  const v0=W.xLE-110, v1=W.xLE+W.cr+70;
  const pv=new V({u0:-40,u1:W.b/2+90,v0,v1,W:1100,pad:{l:20,r:30,t:70,b:60},vDown:true,title:'오른쪽 날개 평면도 (중앙 반쪽 + 외측 패널)'});
  pv.rect(0,W.xLE,F.W/2,W.xLE+W.cr,'fusg');
  pv.rect(W.yb-B.r,W.xLE-40,W.yb+B.r,W.xLE+W.cr+40,'boomh');
  pv.pl([[0,W.xLE],[W.b/2,W.xLE],[W.b/2,W.xLE+W.ct],[W.yb,W.xLE+W.cr],[0,W.xLE+W.cr]],'wing',true);
  const a=W.ail; pv.pl([[a.y1,W.xLE+0.75*W.chord(a.y1)],[a.y2,W.xLE+0.75*W.chord(a.y2)],[a.y2,W.xLE+W.chord(a.y2)],[a.y1,W.xLE+W.chord(a.y1)]],'ctrl',true);
  pv.line(W.yb,W.xLE+0.75*W.cr,W.b/2,W.xLE+0.75*W.ct,'hinge');
  pv.rect(W.yb-S.wBlk/2,S.xBlk0,W.yb+S.wBlk/2,S.xBlk1,'node');
  pv.line(0,W.xTube,W.yb-3,W.xTube,'spar'); pv.line(W.yb+3,W.xTube,S.yEnd,W.xTube,'spar');
  pv.line(0,W.xRear,W.yb,W.xRear,'hid'); pv.line(W.yb,W.xLE+0.6*W.cr,S.yEnd,W.xLE+0.6*W.chord(S.yEnd),'hid');
  const cuts=W.cuts.c.cuts.filter(y=>y>0).concat(W.cuts.o.cuts);
  for(const y of cuts){ pv.line(y,W.xLE-8,y,W.xLE+W.chord(y)+8,'cut'); pv.txt(y,W.xLE+W.chord(y)+18,''+y,{c:'cutt'}); }
  const ym=(a.y1+a.y2)/2; pv.rect(ym-12,W.xLE+0.45*W.chord(ym),ym+12,W.xLE+0.45*W.chord(ym)+23,'box');
  pv.line(0,v0+10,0,v1-5,'cl');
  pv.dimH(0,W.xLE,W.yb,W.xLE,W.xLE-pv.pv(28),'붐 y '+W.yb);
  pv.dimH(W.yb,W.xLE,W.b/2,W.xLE,W.xLE-pv.pv(28),'외측 패널 '+W.so);
  pv.dimH(0,W.xLE,W.b/2,W.xLE,W.xLE-pv.pv(58),'반 날개폭 '+(W.b/2));
  pv.dimH(0,W.xLE+W.cr,a.y1,W.xLE+W.chord(a.y1),v1-pv.pv(4),'보조익 시작 '+a.y1);
  pv.dimH(a.y1,W.xLE+W.chord(a.y1),a.y2,W.xLE+W.chord(a.y2),v1-pv.pv(4),'보조익 '+(a.y2-a.y1));
  pv.dimV(W.b/2,W.xLE,W.b/2,W.xLE+W.ct,W.b/2+pv.pv(22),'끝 시위 '+W.ct);
  pv.dimV(-10,W.xLE,-10,W.xLE+W.cr,-10-pv.pv(10),'뿌리 '+W.cr);
  pv.dimV(W.yb*0.45,W.xLE,W.yb*0.45,W.xTube,W.yb*0.45,'스파 '+fmt(W.xTube-W.xLE,1));
  pv.dimV(W.yb*0.75,W.xLE,W.yb*0.75,W.xRear,W.yb*0.75,'뒤스파 '+fmt(W.xRear-W.xLE));
  pv.note(W.yb+S.wBlk/2,S.xBlk0,40,-20,'붐 리브(노드블록) '+S.wBlk+'×'+S.lBlk);
  pv.note(ym,W.xLE+0.45*W.chord(ym)+12,-50,46,'보조익 서보');
  pv.note((W.yb+S.yEnd)/2,W.xTube,20,-26,'외측 스파 Ø'+S.outer.D+' ('+S.LenO+')');
  pv.note(W.yb*0.25,W.xTube,12,(0.75*W.cr+30)*pv.s,'중앙 스파 Ø'+S.centre.D+' (길이 '+S.LenC+')');
  pv.note(W.b/2*0.97,W.xLE+0.75*W.chord(W.b/2*0.97),20,30,'힌지선 75%');
  // ---- 정면 (상반각)
  const fv=new V({u0:-W.b/2-30,u1:W.b/2+30,v0:W.zTube0-40,v1:W.zTubeAt(W.b/2)+45,W:1100,pad:{l:20,r:20,t:50,b:40},title:'날개 정면도 (상반각)'});
  fv.pl(wingFrontPts(D),'wing',true);
  for(const sy of[-1,1]){ fv.line(sy*W.yb,W.zTube0-25,sy*W.yb,W.zTube0+30,'cut'); fv.circ(sy*W.yb,D.boom.z,D.boom.r,'boom'); }
  fv.line(-W.yb,W.zTube0,W.yb,W.zTube0,'spar'); fv.line(W.yb,W.zTube0,S.yEnd,W.zTubeAt(S.yEnd),'spar'); fv.line(-W.yb,W.zTube0,-S.yEnd,W.zTubeAt(S.yEnd),'spar');
  fv.line(W.yb,W.zTube0,W.b/2,W.zTube0,'chord');
  fv.dimV(W.b/2,W.zTube0,W.b/2,W.zTubeAt(W.b/2),W.b/2+fv.pv(10),'+'+fmt(W.zTubeAt(W.b/2)-W.zTube0,1));
  fv.note(W.yb+W.so*0.55,W.zTubeAt(W.yb+W.so*0.55),-20,-30,'외측 '+W.dih+'°');
  fv.note(0,W.zTube0,0,-30,'중앙 0°');
  // ---- 단면표
  const ys=[0].concat(W.cuts.c.cuts.filter(y=>y>0),[W.yb],W.cuts.o.cuts,[W.ail.y1,S.yEnd,W.ail.y2,W.b/2]).sort((p,q)=>p-q).filter((y,i,a)=>i===0||Math.abs(y-a[i-1])>0.5);
  const lab=y=>y===0?'뿌리(중심)':(y===W.yb?'붐/접합':(y===W.b/2?'날개 끝':(y===W.ail.y1?'보조익 시작':(y===W.ail.y2?'보조익 끝':(Math.abs(y-S.yEnd)<1?'외측 스파 끝':'출력 분할')))));
  let tb=`<div class="tw"><table><tr><th>y</th><th class="l">구분</th><th>시위</th><th>LE x</th><th>TE x</th><th>설치각°</th><th>주스파 %c</th><th>튜브중심 z</th><th>LE z</th><th>최대두께</th></tr>`;
  for(const y of ys){ const q=W.sec(y); const le=q.pts.reduce((m,p)=>p[0]<m[0]?p:m); tb+=`<tr><td><b>${fmt(y)}</b></td><td class="l">${lab(y)}</td><td>${fmt(q.c,1)}</td><td>${W.xLE}</td><td>${fmt(W.xLE+q.c,1)}</td><td>${fmt(q.inc,2)}</td><td>${fmt(q.fs*100,1)}</td><td>${fmt(q.zTube,1)}</td><td>${fmt(le[1],1)}</td><td>${fmt(q.c*0.14,1)}</td></tr>`; }
  tb+=`</table></div>`;
  // ---- 익형 단면
  const sc=(1100-140)/W.cr;
  const airf=(y,title,tubeD,showRear)=>{ const c=W.chord(y), fs=(W.xTube-W.xLE)/c, cam=sdCam(fs)*c;
    const v=new V({u0:-20,u1:c+20,v0:-0.035*c-48/sc,v1:0.11*c+(showRear?66:44)/sc,s:sc,pad:{l:60,r:60,t:44,b:16},title});
    const pts=SD7062.map(p=>[p[0]*c,p[1]*c]); v.pl(pts,'wing',true);
    v.line(0,0,c,0,'chord');
    v.line(0.75*c,sdLo(0.75)*c-6,0.75*c,sdUp(0.75)*c+6,'hinge');
    if(tubeD) v.circ(fs*c,cam,tubeD/2,'sparh'); else v.circ(fs*c,cam,S.outer.D/2,'hid');
    const xr=0.6*c, cr2=sdCam(0.6)*c; if(showRear) v.circ(xr,cr2,S.rearRod/2,'sparh');
    v.dimH(0,0,c,0,-0.035*c-v.pv(26),'시위 '+fmt(c,1));
    v.dimH(0,0,fs*c,cam,0.11*c+v.pv(14),'스파 '+fmt(fs*c,1));
    if(showRear) v.dimH(0,0,xr,cr2,0.11*c+v.pv(40),'뒤스파 '+fmt(xr,1));
    v.dimH(0.75*c,0,c,0,sdLo(0.75)*c-v.pv(16),'보조익 '+fmt(0.25*c,1));
    const xt=0.30*c; v.dimV(xt,sdLo(0.3)*c,xt,sdUp(0.3)*c,xt-v.pv(30),'두께 '+fmt(sdT(0.3)*c,1));
    v.dimV(fs*c+tubeD/2+4,0,fs*c,cam,fs*c+v.pv(36),'↑'+fmt(cam,1));
    v.note(fs*c,cam,40,-34,(tubeD?'스파 구멍 Ø'+(tubeD+0.3).toFixed(1):'스파 관통선 위치 (튜브 없음)'));
    return v.svg(); };
  const spT=`<div class="tw"><table><tr><th class="l">부재</th><th>규격 (외경×내경)</th><th>길이</th><th>위치</th><th>응력 (6g)</th><th class="l">메모</th></tr>
   <tr><td class="l">중앙 주스파</td><td>${tubeTxt(S.centre)} 카본튜브</td><td>${S.LenC}</td><td>x ${fmt(W.xTube,1)}, z ${fmt(W.zTube0,1)}</td><td>${fmt(S.centre.sig)} MPa</td><td class="l">양 끝이 붐 리브 소켓에 ${S.insC} mm 삽입 (튜브가 뿌리 모멘트 100% 부담)</td></tr>
   <tr><td class="l">외측 주스파 ×2</td><td>${tubeTxt(S.outer)} 카본튜브</td><td>${S.LenO}</td><td>y ${fmt(W.yb+S.wBlk/2-S.insO)} ~ ${fmt(S.yEnd)}, 상반각 ${W.dih}°</td><td>${fmt(S.outer.sig)} MPa</td><td class="l">외측 패널에 접착, 붐 리브 소켓에 ${S.insO} mm 꽂고 소켓 안쪽 끝 25% 구간에서 M3 볼트로 고정 (접합면 근처에 구멍 금지)</td></tr>
   <tr><td class="l">뒤 스파 (회전 방지)</td><td>Ø${S.rearRod} 카본봉</td><td>패널별</td><td>60% 시위선</td><td>–</td><td class="l">붐 리브 뒤쪽 소켓에 끼움</td></tr>
   <tr><td class="l">붐 리브 (노드블록) ×2</td><td>${S.wBlk}(폭) × ${S.lBlk}(시위) ${D.print.P.hard?'PA-CF/PETG-CF':'PETG'}</td><td>–</td><td>y = ±${W.yb}, x ${S.xBlk0} ~ ${S.xBlk1}</td><td>–</td><td class="l">주스파 소켓(중앙 ${S.insC}, 외측 ${S.insO}, ${W.dih}° 위로) + 뒤스파 소켓 + 아래 붐 클램프 2개(N2·N3)를 한 덩어리로. 날개폭(y) 방향을 베드 평면에 두고 출력</td></tr></table></div>
   <p class="note">스파 하중: 극한 ${S.nU}g (제한 ${S.nLim}g × ${S.SF}), 접합면에서 외피가 끊기므로 <b>튜브가 굽힘 100% 부담</b>, 허용응력 ${S.sigA} MPa. 접합부 모멘트 ${fmt(S.Mjoin/1000,1)} N·m, 루트 모멘트 ${fmt(S.Mroot/1000,1)} N·m. 소켓 깊이는 출력물 지압 15 MPa 기준. 튜브 끝 위치 날개 두께 여유 ${fmt(S.fitEnd-S.outer.D,1)} mm. 자세한 구조 표는 섹션 7.</p>`;
  return pv.svg()+`<p class="cap">빨간 일점쇄선 = 출력 조각 분할선 (y 값 표시, 조각 최대 ${D.segMax} mm). 굵은 검은선 y=${W.yb} = 중앙날개/외측패널 접합 (붐 위치). 보라 점선 = 주 스파 튜브, 회색 점선 = 뒤 스파(60%), 파란 점선 = 보조익 힌지(75%).</p>`+fv.svg()+`<h3>단면 위치별 치수·비틀림표</h3>`+tb+`<p class="note">설치각은 기준선(z=0) 대비. 모든 단면은 <b>주 스파 튜브 중심</b>을 축으로 회전시켜 놓습니다(튜브가 똑바로 관통). LE x는 비틀림 때문에 표시값과 0.5 mm 이내로 다를 수 있습니다.</p><h3>SD7062 단면 (실제 좌표, 시위선 수평으로 그림)</h3>`+
    airf(0,'뿌리 단면 y=0 (중앙날개, 설치각 +'+W.inc0+'°)',S.centre.D,true)+airf(W.yb+0.01,'외측 패널 뿌리 y='+W.yb+' (설치각 +'+W.inc0+'°)',S.outer.D,true)+airf(W.b/2,'날개 끝 y='+(W.b/2)+' (설치각 '+W.incTip+'°)',0,false)+`<h3>스파 · 노드블록</h3>`+spT;
}

/* ===================== 섹션 4 : 꼬리 ===================== */
function sec4(D){
  const W=D.wing,T=D.tail,B=D.boom,P=D.push;
  const isPi=T.type==='pi';
  const zMin=Math.min(B.z-B.r-30,P.z-P.R-10), zMax=(isPi?T.zStabUnder+T.tS:T.zFinTop)+40;
  const fv=new V({u0:-W.yb-110,u1:W.yb+110,v0:zMin,v1:zMax,W:1000,pad:{l:20,r:20,t:60,b:50},title:isPi?'∩ 꼬리 정면도 (뒤에서 본 모습)':'U 꼬리 정면도 (뒤에서 본 모습)'});
  fv.circ(0,P.z,P.R,'prop');
  for(const sy of[-1,1]){ const u=sy*W.yb; fv.circ(u,B.z,B.r+3,'node'); fv.circ(u,B.z,B.r,'boom');
    fv.pl([[u-T.tFr/2,B.z+B.r+2],[u+T.tFr/2,B.z+B.r+2],[u+T.tFt/2,T.zFinTop],[u-T.tFt/2,T.zFinTop]],'tail',true); }
  if(isPi) fv.rect(-W.yb-T.tFt/2,T.zStabUnder,W.yb+T.tFt/2,T.zStabUnder+T.tS,'tail'); else fv.rect(-W.yb,B.z-T.tS/2,W.yb,B.z+T.tS/2,'tail');
  const zr=isPi?T.zStabUnder+T.tS/2:B.z; fv.line(-W.yb,zr,W.yb,zr,'spar');
  fv.line(0,zMin+5,0,zMax-5,'cl');
  fv.dimH(-W.yb,zMax,W.yb,zMax,zMax-fv.pv(8),'붐 간격 = 수평판 폭 '+T.bs);
  fv.dimV(W.yb,B.z,W.yb,T.zFinTop,W.yb+fv.pv(40),'핀 높이 '+T.hf);
  if(isPi) fv.dimV(0,P.z+P.R,0,T.zStabUnder,fv.pv(30),'여유 '+fmt(D.clr.stabPush));
  fv.note(W.yb*0.5,zr,10,isPi?-36:36,'수평판 스파 '+tubeTxt(T.stabSp)+' (핀 코너블록에 '+D.struct.sockS+' 삽입)');
  fv.note(-W.yb,B.z,-30,40,'붐-핀 조인트블록');
  // 수평판 평면
  const sp=new V({u0:-W.yb-60,u1:W.yb+60,v0:T.xs-60,v1:T.xs+T.ch+60,W:1000,pad:{l:60,r:30,t:60,b:20},vDown:true,title:'수평꼬리 평면도 (위에서)'});
  sp.rect(-W.yb,T.xs,W.yb,T.xs+T.ch,'tail');
  sp.rect(-W.yb+T.tFt/2+1,T.xs+T.ch-T.elevC,W.yb-T.tFt/2-1,T.xs+T.ch,'tctrl');
  sp.line(-W.yb,T.xs+T.ch-T.elevC,W.yb,T.xs+T.ch-T.elevC,'hinge');
  sp.line(-W.yb,T.xStabRod,W.yb,T.xStabRod,'spar');
  for(const sy of[-1,1]) sp.rect(sy*W.yb-T.tFt/2,T.xs,sy*W.yb+T.tFt/2,T.xs+T.ch,'boom');
  for(const y of T.cuts.cuts) sp.line(y,T.xs-8,y,T.xs+T.ch+8,'cut');
  sp.line(0,T.xs-50,0,T.xs+T.ch+50,'cl');
  sp.dimH(-W.yb,T.xs,W.yb,T.xs,T.xs-sp.pv(28),'폭 '+T.bs);
  sp.dimV(W.yb,T.xs,W.yb,T.xs+T.ch,W.yb+sp.pv(26),'시위 '+T.ch);
  sp.dimV(-W.yb,T.xs+T.ch-T.elevC,-W.yb,T.xs+T.ch,-W.yb-sp.pv(26),'승강타 '+fmt(T.elevC,1));
  sp.dimV(-W.yb*0.6,T.xs,-W.yb*0.6,T.xStabRod,-W.yb*0.6,fmt(0.3*T.ch,1));
  sp.txt(0,T.xs+T.ch*0.15,'LE x = '+T.xs+',  '+T.afS+' (두께 '+fmt(T.tS,1)+'), 설치각 0°',{c:'lbl'});
  // 핀 측면
  const zt=isPi?T.zStabUnder+T.tS:T.zFinTop;
  const fs=new V({u0:T.xFinLE-90,u1:T.xFinTE+90,v0:B.z-B.r-40,v1:zt+50,W:800,pad:{l:20,r:20,t:60,b:50},title:'수직꼬리 측면도 (오른쪽 핀)'});
  fs.rect(T.xFinLE-80,B.z-B.r,T.xFinTE,B.z+B.r,'boom');
  fs.rect(T.xFinTE-T.jointL,B.z-B.r-3,T.xFinTE,B.z+B.r+3,'node');
  const fp=finPoly(D); fs.pl(fp,'tail',true);
  const xh=T.xFinTE-T.rudC; fs.pl([[xh,fp[0][1]],[T.xFinTE,fp[0][1]],[T.xFinTE,T.zFinTop],[xh,T.zFinTop]],'tctrl',true);
  fs.line(xh,fp[0][1]-4,xh,T.zFinTop+4,'hinge');
  fs.line(T.xStabRod,B.z,T.xStabRod,T.zFinTop,'spar');
  if(isPi) fs.pl(stabSecPts(D),'tail',true);
  fs.line(T.xFinLE-80,B.z,T.xFinTE+60,B.z,'cl');
  fs.dimH(T.xFinLE,B.z,T.xFinTE,B.z,B.z-B.r-fs.pv(24),'핀 뿌리 '+T.cfr);
  fs.dimH(T.xFinTE-T.jointL,B.z,T.xFinTE,B.z,B.z-B.r-fs.pv(50),'조인트 슬리브 '+T.jointL);
  fs.dimH(T.xs,T.zFinTop,T.xFinTE,T.zFinTop,zt+fs.pv(22),'윗 시위 '+T.cft);
  fs.dimV(T.xFinTE,B.z,T.xFinTE,T.zFinTop,T.xFinTE+fs.pv(30),'높이 '+T.hf);
  fs.dimH(xh,T.zFinTop*0.5+B.z*0.5,T.xFinTE,T.zFinTop*0.5+B.z*0.5,T.zFinTop*0.5+B.z*0.5,'방향타 '+fmt(T.rudC,1));
  fs.note(T.xStabRod,(B.z+T.zFinTop)/2,-60,-20,'핀 스파 '+tubeTxt(T.finSp)+' (소켓 '+D.struct.sockF+', 붐 관통 금지)');
  fs.note(T.xFinTE-T.jointL,B.z-B.r-3,-40,76,'붐 끝 삽입 '+T.jointL+' (M3×2)');
  fs.txt(fp[0][0]+0.15*(fp[3][0]-fp[0][0]),fp[0][1]+0.15*(fp[3][1]-fp[0][1]),'LE: 위로 갈수록 뒤로 '+(T.cfr-T.cft)+' (윗끝 x '+T.xs+')',{a:'end',dx:-10,c:'lbls'});
  // NACA 단면
  const sc=Math.min(5,(1000-120)/T.ch);
  const hc=T.tcS/2;
  const nv=new V({u0:-15,u1:T.ch+15,v0:-hc*T.ch-46/sc,v1:hc*T.ch+40/sc,s:sc,pad:{l:60,r:60,t:46,b:14},title:'수평꼬리 단면 '+T.afS});
  nv.pl(naca00(T.tcS,40).map(p=>[p[0]*T.ch,p[1]*T.ch]),'tail',true);
  nv.line(0,0,T.ch,0,'chord'); nv.line(T.ch-T.elevC,-0.04*T.ch-4,T.ch-T.elevC,0.04*T.ch+4,'hinge');
  nv.circ(0.3*T.ch,0,T.stabRod/2,'sparh');
  nv.dimH(0,0,T.ch,0,-hc*T.ch-nv.pv(18),'시위 '+T.ch);
  nv.dimH(0,0,0.3*T.ch,0,hc*T.ch+nv.pv(16),'스파 '+fmt(0.3*T.ch,1));
  nv.dimH(T.ch-T.elevC,0,T.ch,0,hc*T.ch+nv.pv(16),'승강타 '+fmt(T.elevC,1));
  const tb=`<div class="tw"><table><tr><th class="l">항목</th><th>값</th><th class="l">메모</th></tr>
   <tr><td class="l">수평판 폭 × 시위 / 면적</td><td>${T.bs} × ${T.ch} / ${fmt(T.Sht/1e4,1)} dm²</td><td class="l">AR ${fmt(T.ARt,2)}, ${T.afS}, Vh ${fmt(T.Vh,3)}</td></tr>
   <tr><td class="l">수평판 설치각</td><td>0° (동체 기준선과 평행)</td><td class="l">트림 계산값 ${fmt(D.aero.itExact,1)}° (±1° 불확실) → 0°로 만들고 핀 윗면 접합부에 ±1° 심(얇은 쐐기) 조정 여유</td></tr>
   <tr><td class="l">수평판 LE x / 꼬리 모멘트암 lh</td><td>${T.xs} / ${fmt(T.lh)}</td><td class="l">주익 AC → 꼬리 AC</td></tr>
   <tr><td class="l">핀 (2장) 높이 / 뿌리 / 윗 시위</td><td>${T.hf} / ${T.cfr} / ${T.cft}</td><td class="l">TE 수직, LE ${T.cfr-T.cft} mm 경사, 면적 합 ${fmt(T.Sv/1e4,1)} dm², Vv ${fmt(T.Vv,3)}</td></tr>
   <tr><td class="l">승강타 / 방향타 시위</td><td>${fmt(T.elevC,1)} / ${fmt(T.rudC,1)}</td><td class="l">35% (일정 시위, 힌지선 직선)</td></tr>
   <tr><td class="l">수평판 z</td><td>${isPi?'아랫면 '+fmt(T.zStabUnder,1):'중심 '+fmt(B.z,1)}</td><td class="l">${isPi?'핀 꼭대기에 얹힘 (∩)':'붐 높이 (U)'}</td></tr>
   <tr><td class="l">꼬리 스파</td><td>수평판 ${tubeTxt(T.stabSp)}, 핀 ${tubeTxt(T.finSp)}</td><td class="l">강성 기준(수평판 처짐 ≤ 1% 폭, 핀 끝 처짐 ≤ 2% 높이)으로 선택. 수평판 스파는 30% 시위, 핀 스파는 x=${fmt(T.xStabRod,1)} 수직</td></tr>
   <tr><td class="l">붐-핀 조인트블록</td><td>슬리브 길이 ${T.jointL}, 구멍 Ø${B.OD+0.2}, 외경 Ø${B.OD+6}</td><td class="l">붐 끝을 ${T.jointL} mm 삽입(M3 볼트 2개) + 핀 뿌리 칼라 일체. 핀 스파 소켓 ${D.struct.sockF} mm는 블록 안에서 끝남 (붐에 구멍 금지)</td></tr>
   <tr><td class="l">출력 분할 (수평판)</td><td>${T.cuts.n}조각</td><td class="l">${T.cuts.cuts.join(', ')||'분할 없음'}</td></tr>
   <tr><td class="l">서보</td><td colspan="2" class="l">방향타: 각 핀 뿌리 블록 위 (핀 두께 ${fmt(T.tFr,1)} mm → 슬림 서보) · 승강타: 수평판 두께 ${fmt(T.tS,1)} mm이므로 한쪽 핀 윗부분 내부 서보 + 짧은 푸시로드 권장</td></tr></table></div>`;
  return fv.svg()+sp.svg()+fs.svg()+nv.svg()+tb;
}

/* ===================== 섹션 5 : 붐·모터 ===================== */
function sec5(D){
  const W=D.wing,F=D.fus,T=D.tail,B=D.boom,L=D.lift,P=D.push,A=D.aero,C=D.clr;
  const u0=Math.min(L.xf-L.R,0)-50, u1=Math.max(B.x1,L.xr+L.R)+50;
  const pv=new V({u0,u1,v0:-30,v1:W.yb+L.R+50,W:1100,pad:{l:20,r:20,t:60,b:60},title:'붐·리프트 프롭 평면도 (오른쪽 절반, 위에서)'});
  pv.pl(fusTopPts(F).filter(p=>p[1]>=0).concat([[F.L,0],[0,0]]),'fus',true);
  pv.pl([[W.xLE,0],[W.xLE,W.yb+150],[W.xLE+W.chord(W.yb+150),W.yb+150],[W.xLE+W.cr,W.yb],[W.xLE+W.cr,0]],'wing',true);
  pv.rect(T.xs,0,T.xs+T.ch,W.yb,'tail');
  pv.rect(B.x0,W.yb-B.r,B.x1,W.yb+B.r,'boom');
  pv.rect(D.spar.xBlk0,W.yb-D.spar.wBlk/2,D.spar.xBlk1,W.yb+D.spar.wBlk/2,'node');
  for(const n of B.nodes) pv.rect(n.x-14,W.yb-B.r-4,n.x+14,W.yb+B.r+4,'node');
  for(const xm of[L.xf,L.xr]){ pv.circ(xm,W.yb,L.R,'prop'); pv.circ(xm,W.yb,L.motorD/2,'motor'); }
  pv.line(P.x,0,P.x,P.R,'propl');
  pv.line(u0+5,0,u1-5,0,'cl'); pv.line(A.xCG,-25,A.xCG,W.yb+L.R+30,'cl'); pv.cg(A.xCG,0);
  // 여유 치수(초록)
  const clrDim=(x1,y1,x2,y2,val,vert,off)=>{ if(vert) pv.dimV(x1,y1,x2,y2,off,'여유 '+fmt(val)); else pv.dimH(x1,y1,x2,y2,off,'여유 '+fmt(val)); };
  clrDim(P.x,P.R*0.4,L.xr-L.R,W.yb,C.rearDiskPusher,false,W.yb*0.25);
  pv.line(u0+5,F.W/2,u1-5,F.W/2,'hid'); pv.txt(u1-8,F.W/2,'동체 최대 반폭 y='+F.W/2,{a:'end',dy:-9,c:'lbls'});
  clrDim(L.xf,F.W/2,L.xf,W.yb-L.R,C.diskFus,true,L.xf);
  clrDim(L.xf+L.R,W.yb,W.xLE,W.yb,C.frontDiskLE,false,W.yb+pv.pv(-12));
  clrDim(L.xr+L.R,W.yb,T.xFinLE,W.yb,C.rearDiskFin,false,W.yb+L.R*0.55);
  clrDim(P.x,P.R,P.x,W.yb-B.r,C.pushBoom,true,P.x+pv.pv(14));
  pv.dimH(L.xf,W.yb,A.xCG,W.yb,W.yb+L.R+pv.pv(20),'d = '+L.d);
  pv.dimH(A.xCG,W.yb,L.xr,W.yb,W.yb+L.R+pv.pv(20),'d = '+L.d);
  pv.note(L.xf,W.yb+L.R*0.7,-30,-20,'Ø'+fmt(2*L.R)+' ('+L.inch+'")');
  // 측면 (붐 따라)
  const zt=Math.max(D.zTop,L.zProp)+40;
  const sv=new V({u0,u1,v0:B.z-B.r-60,v1:zt,W:1100,pad:{l:20,r:20,t:60,b:90},title:'붐 측면도 · 노드블록 위치 (x는 코 기준)'});
  sv.pl(W.sec(W.yb).pts,'wingg',true);
  sv.rect(B.x0,B.z-B.r,B.x1,B.z+B.r,'boom');
  sv.pl(finPoly(D),'tail',true); if(T.type==='pi') sv.pl(stabSecPts(D),'tail',true);
  for(const xm of[L.xf,L.xr]){ sv.rect(xm-L.motorD/2,B.z+B.r+3,xm+L.motorD/2,L.zProp-4,'motor'); sv.line(xm-L.R,L.zProp,xm+L.R,L.zProp,'propl'); }
  sv.rect(D.spar.xBlk0,B.z+B.r,D.spar.xBlk1,W.sec(W.yb).zMin+2,'node');
  B.nodes.forEach((n,i)=>{ const w=i===4?0:14; if(i<4) sv.rect(n.x-w,B.z-B.r-4,n.x+w,B.z+B.r+4,'node'); else sv.rect(T.xFinTE-T.jointL,B.z-B.r-3,T.xFinTE,B.z+B.r+3,'node'); sv.txt(n.x,B.z-B.r-14,'N'+(i+1),{c:'lbl'}); });
  if(F.gear.type==='legs') for(const xm of[L.xf,L.xr]) sv.line(xm,B.z-B.r,xm,B.z-B.r-sv.pv(30),'gear');
  sv.line(A.xCG,B.z-B.r-50,A.xCG,zt-10,'cl'); sv.txt(A.xCG,zt-14,'CG x='+A.xCG,{c:'lbl'});
  const r=i=>B.z-B.r-sv.pv(36+i*26);
  sv.dimH(B.x0,B.z,L.xf,B.z,r(0),'35'); sv.dimH(L.xf,B.z,A.xCG,B.z,r(0),'CG−'+L.d); sv.dimH(A.xCG,B.z,L.xr,B.z,r(0),'CG+'+L.d); sv.dimH(L.xr,B.z,B.x1,B.z,r(0),fmt(B.x1-L.xr));
  sv.dimH(B.x0,B.z,B.x1,B.z,r(1),'붐 길이 '+B.L+'  (x '+B.x0+' → '+B.x1+')');
  sv.dimV(L.xf-L.R,B.z,L.xf-L.R,L.zProp,L.xf-L.R-sv.pv(14),''); sv.txt(L.xf-L.R,L.zProp+sv.pv(14),'프롭면 z '+fmt(L.zProp)+' (붐 중심 +'+fmt(L.zProp-B.z)+')',{a:'start',c:'dimt'});
  let tb=`<div class="tw"><table><tr><th class="l">노드</th><th>x (코 기준)</th><th>x − CG</th><th class="l">구조</th></tr>`;
  const X=D.struct;
  const role=['모터 마운트 (붐 클램프 + ESC 자리), 붐 앞끝에서 35 mm'+(F.gear.type==='legs'?' + 착륙 다리 소켓':''),'붐 리브 앞 클램프 (리프트 하중 → 주스파), M3 '+X.nBoltClamp+'개, 극한 반력 '+fmt(X.R2)+' N','붐 리브 뒤 클램프 (뒤 스파, 비틀림 지지), M3 '+X.nBoltClamp+'개, 극한 반력 '+fmt(X.R3)+' N','모터 마운트 (붐 클램프 + ESC 자리)'+(F.gear.type==='legs'?' + 착륙 다리 소켓':''),'붐 끝 삽입 슬리브 '+T.jointL+' + 핀 뿌리 칼라'];
  B.nodes.forEach((n,i)=>tb+=`<tr><td class="l">${n.n}</td><td>${n.x}</td><td>${fmt(n.x-A.xCG)}</td><td class="l">${role[i]}</td></tr>`);
  tb+=`</table></div>`;
  const t2=`<div class="tw"><table><tr><th class="l">항목</th><th>값</th><th class="l">근거</th></tr>
   <tr><td class="l">붐 튜브</td><td>${tubeTxt(B.tube)} (벽 ${B.t}) × ${B.L} mm, 2개</td><td class="l">극한 굽힘 앞 ${fmt(B.MbF/1000,1)} / 뒤 ${fmt(B.MbR/1000,1)} N·m → ${fmt(B.sig)} MPa (≤150), 모터 기울어짐 ${fmt(B.tilt,2)}°, 1차 진동 ${fmt(B.fn)} Hz vs 호버 ${fmt(B.nHov)} Hz</td></tr>
   <tr><td class="l">붐 중심 y / z</td><td>±${W.yb} / ${fmt(B.z,1)}</td><td class="l">날개 하면 z ${W.zSad} − r ${B.r} − 2</td></tr>
   <tr><td class="l">리프트 모터 간격 d</td><td>${L.d}</td><td class="l">기본 0.25b = ${L.d0}, 푸셔 여유 최소 ${fmt(L.dMinRear)}, LE 여유 최소 ${fmt(L.dMinFront)} 중 최대</td></tr>
   <tr><td class="l">리프트 프롭</td><td>${L.inch}" ×4</td><td class="l">호버 모터당 ${fmt(L.Thov/G*1000)} g, 최대 ${fmt(L.Tmax/G*1000)} g (추력비 2.0), 디스크하중 ${fmt(L.DL)} N/m²</td></tr>
   <tr><td class="l">리프트 프롭면 z</td><td>${fmt(L.zProp,1)}</td><td class="l">붐 윗면 + 모터·마운트 ${L.hMot}</td></tr>
   <tr><td class="l">푸셔 프롭</td><td>${P.inch}" (요구 ${fmt(P.reqIn,1)}", 상한 ${fmt(2*P.RpMax/IN,1)}")</td><td class="l">정추력 목표 ${fmt(P.T/G*1000)} g (VTOL 무게의 50%)</td></tr>
   <tr><td class="l">푸셔 프롭면 x / 추력선 z</td><td>${fmt(P.x)} / ${fmt(P.z,1)}</td><td class="l">max(주익 TE + 35, 동체 끝 + 20), 모터면 중심</td></tr>
   <tr><td class="l">${F.gear.type==='legs'?'착륙 다리 (사용 중)':'붐 착륙 다리 (선택)'}</td><td>${tubeTxt(F.gear.legs.tube)} × ${F.gear.legs.h} mm ×4</td><td class="l">N1·N4 모터 마운트 아래, TPU 발 Ø30. 지지 사각형 ${2*L.d} × ${W.bc} mm. VTOL 착륙 때 배 아치보다 넘어짐에 강함 (고급 입력 “랜딩기어”에서 선택)</td></tr></table></div>`;
  return pv.svg()+`<p class="cap">초록이 아닌 주황 치수 중 “여유”가 붙은 값이 간섭 여유입니다. 값은 섹션 0의 검증표와 같습니다.</p>`+sv.svg()+tb+t2;
}

/* ===================== 섹션 6 : Fusion 360 ===================== */
function sec6(D){
  const W=D.wing,F=D.fus,T=D.tail,B=D.boom,L=D.lift,P=D.push,S=D.spar,A=D.aero,X=D.struct,R=D.print;
  const c=v=>`<code>${typeof v==='number'?fmt(v,Number.isInteger(v)?0:1):v}</code>`;
  const params=[['b',W.b,'날개폭'],['bc',W.bc,'중앙날개 폭 = 붐 간격'],['yb',W.yb,'붐 y'],['cr',W.cr,'뿌리 시위'],['ct',W.ct,'끝 시위'],['xLE',W.xLE,'주익 LE x'],['xSpar',+fmt(W.xTube,1),'주스파 x'],['xRear',+fmt(W.xRear,1),'뒤스파 x (60%)'],['zTube',+fmt(W.zTube0,1),'스파 중심 z (중앙)'],['inc0',W.inc0+' deg','중앙 설치각'],['incTip',W.incTip+' deg','끝 설치각'],['dih',W.dih+' deg','외측 상반각'],['Lf',F.L,'동체 길이'+(F.ext?' (코 연장 '+F.ext+' 포함)':'')],['noseExt',F.ext,'S3~S4 사이 직선 연장'],['Wf',F.W,'동체 폭'],['Hf',F.H,'동체 높이'],['zSad',F.zSad,'새들 높이'],['tSkinF',R.tF,'동체 외피 두께'],['dSparC',S.centre.D,'중앙 스파 외경'],['dSparO',S.outer.D,'외측 스파 외경'],['insC',S.insC,'중앙 스파 소켓 깊이'],['insO',S.insO,'외측 스파 소켓 깊이'],['wRib',S.wBlk,'붐 리브 폭(y)'],['xRib0',S.xBlk0,'붐 리브 앞끝 x'],['xRib1',S.xBlk1,'붐 리브 뒤끝 x'],['dBoom',B.OD,'붐 외경'],['zBoom',+fmt(B.z,1),'붐 중심 z'],['xBoom0',B.x0,'붐 앞끝'],['Lboom',B.L,'붐 길이'],['xMotF',L.xf,'앞 모터 x'],['xMotR',L.xr,'뒤 모터 x'],['xs',T.xs,'수평판 LE'],['ch',T.ch,'수평판 시위'],['tcS',T.tcS,'수평판 두께비 ('+T.afS+')'],['hf',T.hf,'핀 높이'],['cfr',T.cfr,'핀 뿌리 시위'],['jointL',T.jointL,'붐-핀 슬리브 길이'],['xPush',+fmt(P.x,1),'푸셔 프롭면'],['zThr',+fmt(P.z,1),'추력선 z'],['tFw',X.tFw,'방화벽 두께']];
  let h=`<p class="note">아래 숫자는 위 입력값으로 자동 계산된 값입니다. 날개폭을 바꾸면 이 순서표의 숫자도 바뀝니다. Fusion은 <b>환경설정 → 일반 → 디자인 → 기본 모델링 방향 = “Z up”</b>으로 두고 시작하세요. 그러면 XY 평면 = 평면도, XZ 평면 = 측면도, YZ 평면 = 정면도이고, 이 문서의 x(뒤쪽+), y(오른쪽+), z(위+)와 그대로 맞습니다.</p>`;
  h+=`<div class="part"><h3>A. 사용자 파라미터 만들기 (수정 → 매개변수 변경 → 사용자 매개변수 +)</h3><div class="tw"><table><tr><th class="l">이름</th><th>값</th><th class="l">설명</th></tr>${params.map(p=>`<tr><td class="l mono">${p[0]}</td><td>${p[1]}</td><td class="l">${p[2]}</td></tr>`).join('')}</table></div><p class="note">스케치 치수 입력 시 숫자 대신 이름(예: <span class="mono">cr</span>)을 쓰면 나중에 값만 바꿔 형상이 따라옵니다.</p></div>`;
  h+=`<div class="part"><h3>B. 익형 좌표 CSV 받기</h3><p>Fusion에는 .dat 가져오기가 없으므로 <b>유틸리티 → 추가 기능 → 스크립트 및 추가 기능 → ImportSplineCSV</b> 스크립트로 3D 위치까지 들어간 곡선을 불러옵니다. 아래 버튼의 CSV는 이미 시위·비틀림·높이·상반각이 적용된 <b>실제 3D 위치</b>입니다 (Fusion API 내부 단위인 cm, 한 줄 = x,y,z).</p><div class="btns">
   <button data-csv="root">주익 뿌리 y=0</button><button data-csv="join">주익 접합 y=${W.yb}</button><button data-csv="end">외측 스파 끝 y=${fmt(S.yEnd)}</button><button data-csv="tip">주익 끝 y=${W.b/2}</button><button data-csv="stab">수평판 단면 y=0</button><button data-csv="finR">핀 뿌리 단면</button><button data-csv="finT">핀 윗 단면</button><button data-csv="mm">(참고) 모든 단면 mm 단위 txt</button></div>
   <p class="note">ImportSplineCSV가 열린 곡선을 만들면 TE 두 점을 선으로 이어 닫으세요. 좌측 날개는 대칭(Mirror)으로 만듭니다.</p></div>`;
  const step=(t,items)=>`<div class="part"><h3>${t}</h3><ol class="steps">${items.map(i=>`<li>${i}</li>`).join('')}</ol></div>`;
  const st=F.st;
  h+=step('C. 동체 (포드)',[
    `새 컴포넌트 “Fuselage”. <b>구성 → 평면 간격띄우기</b>로 YZ 평면에서 x = ${st.slice(1).map(s=>c(s.x)).join(', ')} 위치에 평면 ${st.length-1}개를 만듭니다.${F.ext?` (S3 ${c(st[3].x)} 과 S4 ${c(st[4].x)} 사이가 코 연장 ${F.ext} mm 직선 구간입니다.)`:''}`,
    `각 평면에 스케치: <b>중심 사각형</b>을 원점 위 (y=0, z=중심 z)에 그리고 폭 = 2w, 높이 = z윗면 − z아랫면 입력 → 네 모서리에 <b>모깎기 R</b>. 숫자는 섹션 2의 단면표를 그대로 사용 (예: S6 폭 ${c(2*st[6].w)}, 높이 ${c(st[6].zt-st[6].zb)}, 중심 z ${c(st[6].zc)}, R ${c(st[6].rc)}).`,
    `코 끝: XZ 평면 스케치에 점 하나를 (x=0, z=${st[0].zt})에 찍습니다.`,
    `<b>로프트</b>: 코 끝 점 → S1 → … → S11 순서로 선택, 첫 프로파일 조건을 “점(뾰족)” 대신 <b>“접선(Tangent)”</b> 으로 두면 둥근 달걀형 코가 됩니다. 모양이 울면 XZ 평면에 윗/아랫 윤곽 스플라인을 그려 <b>레일</b>로 지정하세요.`,
    `윗면이 평평한지 확인: x ${c(F.xSad0)} ~ ${c(F.L)} 에서 z = ${c(F.zSad)} (새들). 필요하면 z=${F.zSad} 평면으로 <b>분할 바디</b> 후 위쪽 조각 삭제.`,
    `<b>셸</b> 두께 ${c(R.tF)} mm (LW-PLA 2줄). <b>꼬리콘 끝 S11 면(x ${c(F.L)})은 열어 둡니다</b> — 세워 출력할 때 맨 위 평평한 지붕은 채움 0 %로 실패합니다.`,
    `방화벽(모터판): 별도 바디. S11 단면 윤곽을 ${c(R.tF+0.2)} 안쪽으로 오프셋한 판, 두께 ${c(X.tFw)} mm, 앞쪽으로 6 mm 턱(꼬리콘 안에 끼움) + M3 인서트 4개 + 모터 볼트 패턴. 추력선 = (x ${c(F.L)}, z ${c(P.z)}), 다운/사이드 스러스트 0°. PETG-CF(없으면 PETG)로 출력 — LW-PLA 금지.`,
    `해치: XY 평면 스케치로 x ${c(F.hatch.x1)} ~ ${c(F.hatch.x2)}, 동체 테두리에서 6 mm 안쪽 윤곽 → <b>폭 0.6 mm, 외피 두께 절반 깊이</b>로 윗면에 홈만 <b>돌출 잘라내기</b>. 바디를 나누지 말고, 조각을 다 붙인 뒤 홈을 따라 칼로 잘라냅니다.`,
    `배터리 베이 바닥 선반 x ${c(F.bay.x1)} ~ ${c(F.bay.x2)} (배터리 중심 x ${c(D.parts.xBat)})`+(F.gear.type==='arch'?`, 랜딩기어 하드포인트 x ${c(F.gear.x1)}, ${c(F.gear.x2)}에 30 mm 폭 보강 리브`:'')+`, 날개 볼트 구멍 x ${F.bolts.map(b=>c(b[0])).join(', ')}, y ±${c(F.bolts[0][1])}.`,
    `출력 분할: YZ 평면 간격띄우기 x = ${F.cuts.cuts.map(c).join(', ')} 로 <b>분할 바디</b>, 각 경계에 10 mm 겹침 턱(안쪽 0.2 mm 틈) 추가. (분할 위치는 기어·날개볼트·코끝·방화벽을 피해 자동 배치)`]);
  h+=step('D. 주익',[
    `새 컴포넌트 “Wing”. B단계의 <b>뿌리 y=0</b>, <b>접합 y=${W.yb}</b>, <b>끝 y=${W.b/2}</b> CSV를 ImportSplineCSV로 불러옵니다 (각각 이미 설치각 ${W.inc0}° / ${W.inc0}° / ${W.incTip}°, 상반각 높이 반영).`,
    `직접 그리려면: XZ 평면에 SD7062 (시위 ${c(W.cr)}) 를 그리고, 스파 튜브 중심 (x ${c(W.xTube)}, z ${c(W.zTube0)}) 을 회전 중심으로 <b>${W.inc0}° 기수 올림</b> 회전. 끝 단면은 y=${W.b/2} 평면에 시위 ${c(W.ct)}, 같은 x ${c(W.xTube)}를 축으로 ${W.incTip}°, 튜브 중심 z ${c(W.zTubeAt(W.b/2))}.`,
    `중앙날개: 뿌리 → 접합 단면 <b>로프트</b> (단면이 같으므로 직선 돌출과 같음). 외측 패널: 접합 → 끝 단면 <b>로프트</b>, 레일 없이 직선.`,
    `주스파 구멍: 중앙은 <b>XZ 평면</b>(측면)에서 원 Ø${c(S.centre.D+0.3)}을 (x ${c(W.xTube)}, z ${c(W.zTube0)})에 그려 양방향 <b>돌출 잘라내기</b> 길이 ${c(W.bc)}. 외측은 접합면 위 원 Ø${c(S.outer.D+0.3)}을 <b>${W.dih}° 위로 기운 선</b>을 따라 <b>스윕 잘라내기</b> (y ${c(S.yEnd)} 까지).`,
    `뒤 스파 Ø${c(S.rearRod+0.3)}: 60% 시위 위치 (중앙 x ${c(W.xRear)}) 를 같은 방법으로 잘라냄.`,
    `보조익: y ${c(W.ail.y1)} ~ ${c(W.ail.y2)}, 힌지선 = 75% 시위선 (뿌리쪽 x ${c(W.xLE+0.75*W.chord(W.ail.y1))}, 끝쪽 x ${c(W.xLE+0.75*W.chord(W.ail.y2))}). 이 두 점을 지나는 수직 평면으로 <b>분할 바디</b>, 양 끝은 y 평면으로 분할. 힌지 쪽에 1 mm 틈 + 경사 45°(아래로 꺾임 여유). 서보 포켓 중심 y ${c(W.ail.ym)}.`,
    `붐 리브(노드블록) 자리: y = ${c(W.yb)} 중심, 폭 ${c(S.wBlk)}, x ${c(S.xBlk0)} ~ ${c(S.xBlk1)} (주스파와 뒤스파를 모두 덮음) 포켓을 중앙날개·외측패널에 반씩 잘라냄.`,
    `중앙날개 아래 쐐기 패드: 동체 폭 ${c(F.W)} 범위에서 날개 하면을 z = ${c(F.zSad)} 평면까지 채움 (앞쪽 두께 ${c(W.padLE)}).`,
    `출력 분할: y = ${W.cuts.c.cuts.concat(W.cuts.o.cuts).map(c).join(', ')} 평면으로 <b>분할 바디</b> (리브 포켓·서보 포켓·외측 스파 끝을 피해 자동 배치). 조각은 뿌리면을 바닥에 세워 출력 (최대 높이 ${D.segMax}).${R.chC.n>1?` 뿌리 시위가 베드에 안 들어가므로 시위 ${R.chC.at.map(a=>Math.round(a*100)+'%').join('·')} 위치에서 앞/뒤로도 분할.`:''}`,
    `날개·꼬리는 <b>셸 하지 않고 꽉 찬 바디</b>로 둡니다 (슬라이서가 벽 1줄 + 채움 0 %로 속을 비움). 내부 웹은 섹션 9의 0.1 mm 슬롯 방법으로.`,
    `오른쪽 완성 후 XZ 평면 기준 <b>대칭 복사</b>.`]);
  h+=step('E. 꼬리',[
    `수평판: XZ 평면에 ${T.afS} (시위 ${c(T.ch)}, LE x ${c(T.xs)}, 시위선 z ${c(T.zStabCL)}, <b>설치각 0°</b> = 시위선이 z=0 기준선과 평행) → y 양방향 <b>대칭 돌출</b> 총 ${c(T.bs+T.tFt)} (핀 윗면 두께 포함). 핀 윗면 접합부에 ±1° 심을 넣을 수 있게 볼트 구멍은 장공(길쭉한 구멍)으로.`,
    `승강타: x ${c(T.xs+T.ch-T.elevC)} 수직 평면으로 분할 (35%). 스파 ${tubeTxt(T.stabSp)} 구멍 Ø${c(T.stabRod+0.2)} x ${c(T.xStabRod)} 관통, 양 끝은 핀 꼭대기 코너블록에 ${c(X.sockS)} 삽입.`,
    `핀 (${T.afF}): y = ${c(W.yb)} 평면 아래 단면 (붐 위 z ${c(B.z+B.r+2)}) 시위 ${c(T.cfr)}, LE x ${c(finPoly(D)[0][0])} / 윗 단면 z ${c(T.zFinTop)} 시위 ${c(T.cft)}, LE x ${c(T.xs)}. 두 단면 모두 TE x = ${c(T.xFinTE)}. <b>로프트</b>.`,
    `방향타: x ${c(T.xFinTE-T.rudC)} 수직 평면 분할. 핀 스파 ${tubeTxt(T.finSp)} 수직 구멍 Ø${c(T.finRod+0.2)} x ${c(T.xStabRod)}, 아래 끝은 조인트블록 소켓 ${c(X.sockF)} (붐 관통 금지).`,
    `붐-핀 조인트블록: YZ 평면(정면)을 x ${c(T.xFinTE-T.jointL)} 로 간격띄우기 한 평면에 원 Ø${c(B.OD+6)} (y ${c(W.yb)}, z ${c(B.z)}) → x ${c(T.xFinTE-T.jointL)} ~ ${c(T.xFinTE)} 돌출(슬리브 ${T.jointL}), 안쪽 Ø${c(B.OD+0.2)} 구멍 (위쪽 45° 티어드롭), 핀 뿌리 칼라와 <b>결합</b>.`,
    `반대쪽 핀은 대칭 복사.`]);
  h+=step('F. 붐 · 모터 마운트 · 붐 리브',[
    `붐: YZ 평면 원 Ø${c(B.OD)} 중심 (y ${c(W.yb)}, z ${c(B.z)}), x ${c(B.x0)} 에서 길이 ${c(B.L)} 돌출 (실물은 ${tubeTxt(B.tube)} 카본튜브 구입 후 절단).`,
    `리프트 모터 마운트: x ${c(L.xf)}, ${c(L.xr)} 에서 붐을 감싸는 클램프 (길이 ${c(Math.max(28,Math.round(1.4*B.OD)))}, 벽 3.5, 구멍 Ø${c(B.OD+0.2)}) + 위쪽 모터판 (모터 외경 ${c(L.motorD)}). 모터판 윗면 z ≈ ${c(B.z+B.r+5)}, 프롭면 z ≈ ${c(L.zProp)}. 모터판 윗면을 붐 축 기준 <b>바깥쪽 3°</b> 기울임 (요 조종력, 섹션 8 참고).`,
    `붐 리브(노드블록): y ${c(W.yb)} 중심, 폭 ${c(S.wBlk)}, x ${c(S.xBlk0)} ~ ${c(S.xBlk1)} (길이 ${c(S.lBlk)}). 안쪽 소켓 Ø${c(S.centre.D+0.2)} 깊이 ${c(S.insC)} (수평), 바깥 소켓 Ø${c(S.outer.D+0.2)} 깊이 ${c(S.insO)} (${W.dih}° 위로), 뒤스파 소켓 Ø${c(S.rearRod+0.2)}. 아래로 붐 클램프 2개(x ${c(W.xTube)}, ${c(W.xRear)}, 각 25 mm, M3 ${X.nBoltClamp}개씩) 일체. 4 mm 리브판 2장으로 속을 비움.`,
    `<b>출력 방향</b>: 붐 리브는 <b>날개폭(y) 방향이 베드 평면에 놓이게</b> 눕혀 출력합니다. 접합부 굽힘응력(3~10 MPa)이 층 안쪽 방향으로 걸리게 하기 위함입니다 (층 사이 방향이면 층간 강도 10~15 MPa와 비슷해 위험).`,
    `외측 스파 고정 볼트(M3)는 소켓 <b>안쪽 끝 25% 구간</b>에 뚫습니다. 접합면 근처에 구멍을 내면 최대 모멘트 위치의 튜브가 약해집니다.`]
    .concat(F.gear.type==='legs'?[`착륙 다리: 모터 마운트 클램프 아래에 Ø${c(F.gear.legs.tube.D+0.2)} 소켓, 다리 튜브 ${tubeTxt(F.gear.legs.tube)} 길이 ${c(F.gear.legs.h)}, 끝에 TPU 발 Ø30.`]:[])
    .concat([`<b>조립 확인</b>: 검사 → 간섭 으로 프롭 회전면 원판(두께 1 mm 바디로 만들어 둠)과 날개·동체·꼬리가 겹치지 않는지 확인.`]));
  if(F.gear.type==='arch') h+=step('G. 랜딩기어 (배 아래 아치 2개)',[
    `YZ 평면(정면)을 간격띄우기 한 x = ${c(F.gear.x1)}, ${c(F.gear.x2)} 평면에 아치 스케치 (CG ${A.xCG} 앞뒤 ±${fmt(A.xCG-F.gear.x1)}): 각 위치의 동체 바닥 z (${c(F.zbAt(F.gear.x1))} / ${c(F.zbAt(F.gear.x2))}) 에서 폭 ${c(F.W*0.64)} 평평한 부분 → 반지름 곡선으로 내려가 지면 z ${c(F.gear.zG)}, 발 사이 폭 ${c(F.gear.track)}.`,
    `단면 ${X.wG}×${X.tG} mm (카본 판) 로 <b>스윕</b>. 동체 하드포인트에 M3 볼트 ${X.nBoltGear}개.`]);
  return h;
}

/* ===================== 섹션 7 : 구조 · 스파 ===================== */
function secStruct(D){
  const S=D.spar,X=D.struct,W=D.wing,B=D.boom,T=D.tail,F=D.fus,L=D.lift,f0=v=>fmt(v),f1=v=>fmt(v,1);
  const t=p=>p.rod?'Ø'+p.D+' 카본 솔리드봉':'Ø'+p.D+'×'+p.d+' 카본튜브 (벽 '+p.t+')';
  const row=(a,b,c,d,e)=>`<tr><td class="l">${a}</td><td>${b}</td><td>${c}</td><td>${d}</td><td class="l">${e}</td></tr>`;
  return `<p class="note">제한하중 ${S.nLim}g × 안전계수 ${S.SF} = 극한 ${S.nU}g (VTOL 무게 ${D.I.mVtol} kg 기준). 설계 최고속도 V<sub>D</sub> ${S.VD} m/s (동압 ${f0(S.qD)} Pa). 리프트 모터 최대추력 = 2×호버추력 (${f1(L.Tmax)} N/개), 극한 ×1.5.
카본 튜브 허용응력 350 MPa(극한), 솔리드봉 600 MPa, E 70 GPa(튜브) / 110 GPa(봉). 출력물 지압 허용 15 MPa, 열압입 인서트 1개 인발 150 N. 질량 가정: 모터 1세트 0.045·m, 꼬리 반쪽 0.02·m, 포드(배터리 포함) 0.5·m.</p>
<div class="tw"><table><tr><th class="l">부재</th><th>규격</th><th>설계 하중 (극한)</th><th>응력·여유</th><th class="l">근거 / 메모</th></tr>
${row('외측 주스파 ×2',t(S.outer)+(S.outer.over?' <b>(규격 부족)</b>':''),'M<sub>접합</sub> '+f1(S.Mjoin/1e3)+' N·m',f0(S.outer.sig)+' MPa, 두께여유 '+f1(S.fitEnd-S.outer.D),'접합면에서 외피가 끊기므로 <b>튜브가 100% 부담</b>. 소켓 삽입 '+S.insO+' mm, 길이 '+S.LenO+'. 무게 ≈ '+f0(X.gO)+' g/개')}
${row('중앙 주스파',t(S.centre)+(S.centre.over?' <b>(규격 부족)</b>':''),'M<sub>뿌리</sub> '+f1(S.Mroot/1e3)+' N·m',f0(S.centre.sig)+' MPa, 두께여유 '+f1(S.fitRoot-S.centre.D),'소켓 삽입 '+S.insC+' mm, 길이 '+S.LenC+'. 무게 ≈ '+f0(X.gC)+' g')}
${row('붐 ×2',t(B.tube)+(B.tube.over?' <b>(규격 부족)</b>':''),'앞 '+f1(B.MbF/1e3)+' / 뒤 '+f1(B.MbR/1e3)+' N·m',f0(B.sig)+' MPa (≤150)','모터 기울어짐 '+fmt(B.tilt,2)+'° (≤0.75°), 1차 진동 '+f0(B.fn)+' Hz vs 호버 '+f0(B.nHov*60)+' rpm ('+f0(B.nHov)+' Hz). 뒤쪽은 꼬리하중('+f0(B.LtLim)+' N)+관성이 지배. 무게 ≈ '+f0(X.gBoom)+' g/개')}
${row('붐 리브 ×2 (노드블록)','폭 '+S.wBlk+' × 길이 '+S.lBlk,'앞 모터 단독 최대추력','앞 클램프 '+f0(X.R2)+' N / 뒤 클램프 '+f0(X.R3)+' N','주스파(x '+f1(W.xTube)+')~뒤스파(x '+f1(W.xRear)+')를 한 덩어리로 연결. 붐→날개 비틀림 '+f1(X.MtWing/1e3)+' N·m. 클램프마다 M3 '+X.nBoltClamp+'개 + 인서트')}
${row('수평꼬리 스파',t(T.stabSp)+' · '+T.afS,'꼬리 제한하중 '+f0(B.LtLim)+' N (C<sub>L</sub> 0.8)','처짐 ≤ 1% 폭'+(T.stabSp.weak?' <b>미달</b>':''),'두 핀 꼭대기 사이 단순지지보, 30% 시위. 핀 코너블록에 양쪽 '+X.sockS+' mm 삽입. 두께비는 가장 가벼운 스파가 들어가는 값으로 자동 선택. 무게 ≈ '+f0(X.gStab)+' g')}
${row('핀 스파 ×2',t(T.finSp)+' · '+T.afF,'핀 측력 '+f0(S.FfU)+' N',fmt(S.MfU/1e3,2)+' N·m','붐-핀 조인트블록에 '+X.sockF+' mm 소켓 (붐 관통 금지). 붐 비틀림 '+fmt(X.MtBoomTail/1e3,2)+' N·m')}
${row('날개 고정 볼트 ×4','M4 나일론','6g 포드 관성 + 호버 피치 비틀림 30%',f0(X.FboltWing)+' N/개','≤ 250 N 이면 M4 나일론 OK (추락 시 끊어지는 퓨즈 역할), 넘으면 M5 나일론')}
${F.gear.type==='arch'?row('랜딩기어 판 ×2','카본판 폭 '+X.wG+' × 두께 '+X.tG,'발 1개 '+f0(X.FfootU)+' N (착지 4g×1.5)','팔 길이 '+f0(X.armG)+' mm','t = √(6M/(w·300MPa)). 아치당 M3 '+X.nBoltGear+'개, 동체 바닥 합판/카본 매립판'):row('착륙 다리 ×4',t(F.gear.legs.tube),'발 1개 '+f0(X.FfootU)+' N','–','모터 마운트 클램프 아래 소켓, 길이 '+F.gear.legs.h+' mm, TPU 발')}
${row('푸셔 방화벽','PETG-CF '+X.tFw+' mm + M3 인서트 4개','추력 '+f1(D.push.T)+' N','–','동체 꼬리콘 벽 ≥ 2.4 mm(6 perimeter), 방화벽에서 날개 뒤볼트 프레임까지 Ø4 카본봉 2개(롱저론) 권장')}
</table></div>
<h3>스파·붐 규격 선택 방법</h3><p class="note">시판 규격(외경×내경) ${TUBE_STD.map(q=>q[0]+'×'+q[1]).join(', ')} 중에서 조건을 만족하는 가장 가는 것을 고릅니다. 조건을 만족하는 규격이 없으면 “규격 부족”으로 표시하고 검증표에 빨강이 뜹니다. 붐은 ① 굽힘응력 ≤ 150 MPa ② 최대추력 모터 기울어짐 ≤ 0.75° ③ 1차 굽힘 진동수가 호버 회전수와 1.4배(또는 1/1.25배) 이상 떨어짐 ④ 외경/벽 ≤ 25 를 모두 만족해야 합니다.</p>`;
}

/* ===================== 섹션 8 : 동력 · 부품 · 무게 ===================== */
const PART_CAT=[
 {max:9,  cls:'S (b≈1.2 m, VTOL ≈1.3~1.8 kg)',
  lift:'2212~2216급 800~1000KV (예: SunnySky X2212 KV980, T-Motor MN2212 KV920)', liftUSD:[12,40],
  lprop:'8~9" 2날 (Gemfan/HQ 8045·9045 CW/CCW)', lpropUSD:[1,3],
  esc:'20~30A BLHeli_S/AM32 단품', escUSD:[8,15],
  push:'2216급 1100~1400KV (4S)', pushUSD:[12,30], pprop:'APC 6x4E / 7x5E', bat:'4S 2200~3000 mAh LiPo', batUSD:[25,40],
  servo:'9 g 디지털 메탈기어 (EMAX ES08MD II, 2.0 kg·cm)', servoUSD:10},
 {max:11, cls:'M (b≈1.5 m, VTOL ≈1.8~2.6 kg)',
  lift:'2814~3110급 600~750KV (예: T-Motor MN3110 KV700)', liftUSD:[20,55],
  lprop:'10~11" 2날 (1045·1155 또는 T-Motor 11x3.7)', lpropUSD:[2,10],
  esc:'30A (예: Hobbywing XRotor 30A 급)', escUSD:[12,20],
  push:'2820급 900~1100KV (4S)', pushUSD:[18,40], pprop:'APC 8x6E / 9x6E', bat:'4S 3300~4000 mAh LiPo', batUSD:[35,55],
  servo:'9~13 g 메탈기어 (ES08MD II / Corona DS-939MG 2.7 kg·cm)', servoUSD:10},
 {max:13, cls:'L (b≈1.8 m, VTOL ≈2.5~3.6 kg)',
  lift:'3508~3510급 340~400KV, 6S (예: T-Motor MN3510 KV360, SunnySky V3508 KV380)', liftUSD:[35,75],
  lprop:'12~13" (T-Motor 13x4.4 CF 또는 1245/1345 플라스틱)', lpropUSD:[4,15],
  esc:'30~40A (예: Hobbywing XRotor 40A)', escUSD:[18,30],
  push:'3520~3536급 500~600KV, 6S (예: T-Motor AT3520 KV550)', pushUSD:[35,65], pprop:'APC 10x7E 또는 폴딩 10x6', bat:'6S 3000~4000 mAh LiPo (또는 21700 6S2P 리튬이온)', batUSD:[55,90],
  servo:'9~13 g 메탈기어 (ES08MD II / DS-939MG)', servoUSD:10},
 {max:16, cls:'XL (b≈2.2 m, VTOL ≈3.8~5.5 kg)',
  lift:'4010~4014급 300~380KV, 6S (예: T-Motor MN4014 KV330, SunnySky V4006 KV380)', liftUSD:[50,100],
  lprop:'15~16" (T-Motor 15x5 / 16x5.4 CF 또는 1555 플라스틱)', lpropUSD:[8,25],
  esc:'40~50A (예: Hobbywing XRotor 50A 급)', escUSD:[25,45],
  push:'4120~4125급 450~550KV, 6S', pushUSD:[45,90], pprop:'APC 12x8E / 폴딩 12x8', bat:'6S 4500~5500 mAh LiPo', batUSD:[80,120],
  servo:'13~22 g 메탈기어 (DS-939MG / Hitec HS-5085MG 3.6 kg·cm)', servoUSD:20},
 {max:99, cls:'XXL (b≈2.5 m, VTOL ≈4.5~8 kg)',
  lift:'5008급 280~340KV, 6S (예: T-Motor MN5008 KV340)', liftUSD:[70,130],
  lprop:'17~18" (T-Motor 17x5.8 / 18x6.1 CF)', lpropUSD:[15,40],
  esc:'50~60A (예: Hobbywing XRotor 60A, T-Motor FLAME 60A)', escUSD:[35,60],
  push:'4130~5025급 380~450KV, 6S (예: T-Motor AT4130 KV450)', pushUSD:[60,110], pprop:'APC 13x8E / 14x8.5E', bat:'6S 5000~7000 mAh LiPo (또는 6S2P 21700)', batUSD:[100,160],
  servo:'22 g 메탈기어 (Hitec HS-5085MG)', servoUSD:30}
];
const AVIONICS={fc:'Matek H743-WING V3 (출력 13개, ArduPilot QuadPlane) — 리프트4+푸셔1+보조익2+승강타1+방향타2 = 10개 필요',usd:[150,230],
  items:'FC 약 $85 · GPS Matek M10Q-5883 약 $35 · 대기속도계 Matek ASPD-4525 약 $40 · ELRS 수신기 약 $20'};
function secParts(D){
  const p=D.parts, L=D.lift, P=D.push, A=D.aero, F=D.fus, W=D.wing, I=D.I;
  const cat=PART_CAT.find(c=>L.inch<=c.max), krw=u=>Math.round(u*1400/1000)*1000, won=u=>krw(u).toLocaleString('ko-KR')+'원';
  const rg=(a,n)=>`$${a[0]*(n||1)}~${a[1]*(n||1)} (${won(a[0]*(n||1))}~${won(a[1]*(n||1))})`;
  const row=(a,b,c)=>`<tr><td class="l">${a}</td><td>${b}</td><td class="l">${c||''}</td></tr>`;
  const gf=n=>fmt(n/G*1000)+' g';
  let h=`<h3>필요 동력 사양 (VTOL 무게 ${I.mVtol} kg 기준 자동 계산)</h3><div class="tw"><table><tr><th class="l">항목</th><th>계산값</th><th class="l">설명</th></tr>`+
   row('배터리 셀 수',p.cells+'S ('+fmt(p.Vb,1)+' V)','리프트 프롭 11" 이하 4S, 12" 이상 6S')+
   row('리프트 모터당 호버 추력',gf(p.Thov),'CG가 ±'+F.cgRange+' mm 틀어지면 앞(또는 뒤) 모터 '+gf(p.ThovW))+
   row('리프트 모터당 최대 추력 (추력비 2.0)',gf(p.Tmax),'최악 CG 시 여유 '+fmt(p.headroomWorst,2)+'배 (≥ 1.7)')+
   row('리프트 프롭 / 최대 rpm',L.inch+'" / '+fmt(p.rpmMax),'C_T 0.11 가정, 피치 4~5" 멀티콥터용')+
   row('리프트 모터 KV',fmt(p.kvLift)+' 이상 (권장 '+fmt(p.kvLift)+'~'+fmt(1.3*p.kvLift)+')','KV = rpm ÷ ('+p.cells+'셀×3.7×0.85)')+
   row('리프트 전력 (모터당) 호버 / 최대',fmt(p.PhovE)+' W / '+fmt(p.PmaxE)+' W','호버 합계 '+fmt(4*p.PhovE)+' W, 호버 추력비 ≈ '+fmt(100*p.thrHover)+' %')+
   row('리프트 ESC',p.escLift+' A 이상 ×4','최대전류 '+fmt(p.Ilift,1)+' A × 1.5')+
   row('푸셔 정추력 / 프롭',gf(p.Tp)+' / '+P.inch+'×'+p.pitchIn+'"','순항 '+fmt(p.Vcr,1)+' m/s에서 피치속도 ≈ 1.35×순항')+
   row('푸셔 모터 KV / 최대 전력',fmt(p.kvPush)+' 이상 / '+fmt(p.PpE)+' W','ESC '+p.escPush+' A 이상 (BEC 없는 것 + 별도 5~6V BEC)')+
   row('순항 전력',fmt(p.Pcr)+' W','L/D '+p.o.LD+', 프롭·모터 효율 0.48')+
   row('배터리 용량',p.mAh+' mAh ('+fmt(p.Ereq)+' Wh, 약 '+fmt(p.mBat)+' g, 길이 약 '+fmt(p.batLen)+' mm)','호버 '+p.o.hoverS+' s + 순항 '+p.o.cruiseMin+' 분 + 잔량 20%, 순간 '+fmt(p.Ipeak)+' A → '+fmt(p.Creq,0)+'C 이상')+
   row('서보 필요 토크',fmt(p.servoNeed,2)+' kg·cm','보조익 '+fmt(p.tqAil,2)+' / 승강타 '+fmt(p.tqEle,2)+' / 방향타 '+fmt(p.tqRud,2)+' (최고속 '+fmt(p.Vmax,0)+' m/s, 안전계수 2 포함)')+
   `</table></div>`;
  const vt=4*(cat.liftUSD[0]+cat.lpropUSD[0]+cat.escUSD[0]), vt2=4*(cat.liftUSD[1]+cat.lpropUSD[1]+cat.escUSD[1]);
  const all0=vt+cat.pushUSD[0]+cat.batUSD[0]+cat.servoUSD*5+AVIONICS.usd[0], all1=vt2+cat.pushUSD[1]+cat.batUSD[1]+cat.servoUSD*5+AVIONICS.usd[1];
  h+=`<h3>추천 부품 조합 — 등급 ${cat.cls}</h3><div class="tw"><table><tr><th class="l">부품</th><th class="l">추천 (예시, 위 계산값 만족 여부를 제조사 추력표로 확인)</th><th>수량</th><th>대략 가격</th></tr>`+
   `<tr><td class="l">리프트 모터</td><td class="l">${cat.lift}</td><td>4</td><td>${rg(cat.liftUSD,4)}</td></tr>`+
   `<tr><td class="l">리프트 프롭</td><td class="l">${cat.lprop} — CW 2 + CCW 2, 예비 포함 6~8개</td><td>4</td><td>${rg(cat.lpropUSD,4)}</td></tr>`+
   `<tr><td class="l">리프트 ESC</td><td class="l">${cat.esc} (모터 마운트 아래, 프롭 바람에 냉각)</td><td>4</td><td>${rg(cat.escUSD,4)}</td></tr>`+
   `<tr><td class="l">푸셔 모터 / 프롭</td><td class="l">${cat.push} / ${cat.pprop}</td><td>1</td><td>${rg(cat.pushUSD)}</td></tr>`+
   `<tr><td class="l">배터리</td><td class="l">${cat.bat}</td><td>1~2</td><td>${rg(cat.batUSD)}</td></tr>`+
   `<tr><td class="l">서보</td><td class="l">${cat.servo}</td><td>5</td><td>약 $${cat.servoUSD*5} (${won(cat.servoUSD*5)})</td></tr>`+
   `<tr><td class="l">비행제어</td><td class="l">${AVIONICS.fc}<br>${AVIONICS.items}</td><td>1식</td><td>${rg(AVIONICS.usd)}</td></tr>`+
   `<tr><td class="l"><b>VTOL 동력 세트만</b></td><td class="l">리프트 모터+프롭+ESC ×4</td><td></td><td><b>$${vt}~${vt2} (${won(vt)}~${won(vt2)})</b></td></tr>`+
   `<tr><td class="l"><b>전장 합계</b></td><td class="l">위 표 전체 (배터리 1개, 카본·필라멘트 제외)</td><td></td><td><b>$${all0}~${all1} (${won(all0)}~${won(all1)})</b></td></tr>`+
   `</table></div><p class="note">가격은 알리익스프레스·제조사 공식몰 기준 대략값(배송·관세 제외, 1 USD ≈ 1,400원)입니다. 모델명은 예시이며 같은 등급이면 브랜드가 달라도 됩니다. 모터를 고를 때는 제조사 추력표에서 <b>${L.inch}" 프롭, ${p.cells}S, 100% 스로틀 추력 ≥ ${gf(p.Tmax)}</b>이고 그때 전류가 ESC 정격의 70% 이하인지만 확인하면 됩니다.</p>`;
  h+=`<h3>무게 예산과 배터리 위치</h3><div class="tw"><table><tr><th class="l">항목</th><th>무게 g</th><th>x (코 기준)</th><th>x − CG</th><th>z</th><th class="l">구분</th></tr>`+
   p.items.map(q=>`<tr><td class="l">${q.n}</td><td>${q.g}</td><td>${q.x}</td><td>${q.x-A.xCG}</td><td>${q.z}</td><td class="l">${{A:'공통',V:'VTOL 전용',B:'배터리 (CG 맞춤 위치)'}[q.c]}</td></tr>`).join('')+`</table></div>`+
   `<div class="tw"><table>`+
   row('<b>추정 VTOL 무게 / 입력</b>','<b>'+fmt(p.mVest,2)+' / '+I.mVtol+' kg</b>','입력이 추정의 0.97~1.25배면 적정. 차이 '+fmt(p.payMargin)+' g = 페이로드(카메라) 여유'+(p.payMargin<0?' → 추정이 입력보다 '+fmt(-p.payMargin)+' g 무거움 (±20 % 추정 오차 안이면 실측 후 판단, 크면 “b에 맞춰 무게 채우기”)':''))+
   row('<b>추정 비행기 무게 / 입력</b>','<b>'+fmt(p.mPest,2)+' / '+I.mPlane+' kg</b>','VTOL 전용 부품 제외, 같은 배터리')+
   row('<b>CG를 30% MAC에 맞추는 배터리 중심 x</b>','<b>'+fmt(p.xBat)+'</b>','가능 범위 '+fmt(p.xBatMin)+' ~ '+fmt(p.xBatMax)+(F.ext?' (코 '+F.ext+' mm 연장으로 맞춤)':''))+
   row('<b>무게중심 높이 z_CG (추정)</b>','<b>'+fmt(p.zCG,1)+'</b>','추력선 z '+fmt(P.z,1))+
   `</table></div><p class="note">출력물·카본 무게는 섹션 9의 출력 계획 값(LW-PLA 0.60 g/cm³, 내부 웹 = 외피의 25 %)을 그대로 씁니다. 모터 무게 = 최대추력(gf)/18 + 10 g, LiPo 150 Wh/kg, 카본 1.55 g/cm³ 가정. 부품이 모이면 저울로 잰 값으로 바꾸고 배터리를 밀어서 CG를 맞추세요. 리프트 모터 4개는 CG 앞뒤로 같은 거리에 있으므로 CG 위치에 영향이 없습니다. 페이로드 칸(x ≈ ${fmt((F.comp.pay.x1+F.comp.pay.x2)/2)}, 배터리 바로 뒤)은 CG 근처라 무게중심 변화가 작습니다. 무거운 카메라를 코 끝에 달면 CG가 앞으로 당겨져 코 연장을 줄일 수 있습니다 (고급 입력 “코 연장”에 줄인 값 입력 후 검증표 확인).</p>`;
  h+=`<h3>리프트 모터 마운트 기울임 (요 조종력) · ArduPilot 초기값</h3><p class="note">쿼드플레인은 요(방향) 조종이 약하므로 리프트 모터 마운트 윗면을 붐 축 기준 <b>바깥쪽으로 3°</b> 기울여 출력하세요 (ArduPilot 기본 Quad-X 회전방향: 오른쪽 앞 M1 CCW, 왼쪽 뒤 M2 CCW, 왼쪽 앞 M3 CW, 오른쪽 뒤 M4 CW 일 때). 회전 방향을 반대로 쓰면 안쪽으로 기울입니다. 3°면 모터당 옆힘 ${fmt(p.Thov*Math.sin(3*DEG)/G*1000)} g × 팔 ${L.d} mm로 프롭 반토크보다 큰 요 모멘트가 추가되어 요 조종력이 약 2배가 됩니다.</p>
  <div class="tw"><table><tr><th class="l">파라미터</th><th>값</th><th class="l">설명</th></tr>`+
   row('Q_ENABLE / Q_FRAME_CLASS / Q_FRAME_TYPE','1 / 1 / 1','쿼드플레인, Quad, X')+
   row('Q_M_THST_HOVER',fmt(p.thrHover,2),'호버 추력비 초기값 (첫 호버 후 자동 학습값으로 교체)')+
   row('Q_ASSIST_SPEED',fmt(1.1*A.Vs_v,1)+' m/s','이 속도 아래로 떨어지면 리프트 모터가 도움')+
   row('AIRSPEED_MIN / ARSPD_FBW_MIN',fmt(1.3*A.Vs_v,0)+' m/s','천이 완료 속도 1.3·Vs')+
   row('AIRSPEED_CRUISE / TRIM_ARSPD_CM',fmt(A.Vcr,1)+' m/s','순항 1.7·Vs')+
   row('서보 출력','10채널','리프트 4 + 푸셔 1 + 보조익 2 + 승강타 1 + 방향타 2')+
   `</table></div>`;
  return h;
}

/* ===================== 섹션 9 : 3D 프린트 계획 ===================== */
function secP(D){
  const R=D.print, W=D.wing,F=D.fus,T=D.tail,B=D.boom,S=D.spar, P=R.P;
  const txtCell=x=>{const s=String(x).replace(/<[^>]*>/g,''); return s.length>8&&!/^[\s\d.,\-–/×→]*$/.test(s);};   // 긴 설명 글은 왼쪽 정렬 + 줄바꿈
  const tr=(...c)=>'<tr>'+c.map((x,i)=>`<td${i===0||txtCell(x)?' class="l"':''}>${x}</td>`).join('')+'</tr>';
  const segRow=(name,cut,fp,mat,how)=>tr(name,cut.n+' 조각',(cut.cuts.length?cut.cuts.join(', '):'–'),cut.segs.join(' / '),fp,MAT[mat].n,how);
  let h=`<p class="note">프린터: <b>${P.name}</b> (X ${P.X} × Y ${P.Y} × Z ${P.Z} mm${P.enc?', 밀폐형':''}${P.hard?', 경화강 노즐':''}). 날개·꼬리·동체 조각은 모두 <b>세워서</b> 출력하므로 조각 길이 한계 = Z − 6 = <b>${R.Zu} mm</b>. 분할선은 붐 리브 포켓, 서보 포켓, 외측 스파 끝(응력 집중), 랜딩기어 하드포인트, 날개 볼트 위치를 피해서 자동으로 옮겨집니다. 위쪽 막대의 “프린터”를 바꾸면 분할이 다시 계산됩니다.</p>`;
  h+=`<div class="cards">`+
    `<div class="card"><div class="k">출력 부품 수</div><div class="v">${R.nParts} 개</div><div class="s">카본 부품 제외</div></div>`+
    `<div class="card"><div class="k">출력물 무게</div><div class="v">${fmt(R.mPrinted)} g</div><div class="s">LW-PLA ${fmt((R.byMat.LW||{g:0}).g)} g</div></div>`+
    `<div class="card"><div class="k">구조 전체 (추정)</div><div class="v">${fmt(R.mStruct/1000,2)} kg</div><div class="s">출력 ${fmt(R.mPrinted)} + 카본 ${fmt(R.mCarbon)} + 접착·볼트 ${fmt(R.mGlueHw)} g</div></div>`+
    `<div class="card"><div class="k">외피 두께</div><div class="v">${R.tW} mm</div><div class="s">동체 ${R.tF} mm (2줄)</div></div>`+
    `<div class="card"><div class="k">대략 출력시간</div><div class="v">${fmt(Object.values(R.byMat).reduce((s,m)=>s+m.h,0))} h</div><div class="s">프린터 1대 기준</div></div></div>`;
  h+=`<h3>출력 검사</h3><div class="tw"><table><tr><th class="l">항목</th><th>값</th><th class="l">기준 / 조치</th><th>판정</th></tr>`+
    R.chk.map(c=>`<tr><td class="l">${c.name}</td><td>${c.val}</td><td class="l">${c.rule}</td><td><span class="st ${c.st}">${{g:'양호',a:'주의',r:'불량'}[c.st]}</span></td></tr>`).join('')+`</table></div>`;
  const chTxt=q=>q&&q.n>1?' (시위 '+q.at.map(a=>Math.round(a*100)+'%').join('·')+'에서 앞/뒤 분할)':'';
  h+=`<h3>분할표 (Fusion에서 이 위치로 “분할 바디”)</h3><div class="tw"><table><tr><th class="l">부위</th><th>조각 수</th><th>분할 위치</th><th>조각 길이</th><th>바닥 단면</th><th class="l">재료</th><th class="l">출력 방향</th></tr>`+
    segRow('중앙날개 (y)',R.cuts.C,W.cr+'×'+fmt(0.14*W.cr)+chTxt(R.chC),'LW','뿌리 쪽 면을 베드에')+
    segRow('외측 패널 ×2 (y)',R.cuts.O,W.cr+'→'+W.ct+chTxt(R.chO[0]),'LW','안쪽(긴 시위) 면을 베드에')+
    segRow('보조익 ×2 (y)',R.cuts.A,fmt(0.25*W.chord(W.ail.y1))+'×'+fmt(0.05*W.chord(W.ail.y1)),'LW','안쪽 면을 베드에, 힌지면이 Y축과 평행')+
    segRow('동체 (x)',R.cuts.F,F.W+'×'+F.H+(R.fusHalves>1?' (좌우 반쪽)':''),'LW','분할면을 베드에, 코 쪽이 위')+
    segRow('수평꼬리 (y)',R.cuts.S,T.ch+'×'+fmt(T.tS),'LW','분할면을 베드에, 브림 8 mm')+
    segRow('수직꼬리 ×2 (z)',R.cuts.Fin,T.cfr+'×'+fmt(T.tFr),'LW','뿌리면을 베드에')+
    `</table></div><p class="note">조각 경계마다: 날개·꼬리 = 접착면(끝면) 상하 3층 + 끝면 아래 3 mm만 채움 15 % (슬라이서 높이 범위 수정자). 동체 = 아래 조각 안쪽에 10 mm 겹침 칼라(바깥 지름 −2×${R.tF}−0.2 mm 틈). 주스파 튜브와 뒤 스파 봉이 모든 조각을 관통해 정렬을 잡아 주므로 별도 핀은 필요 없습니다.</p>`;
  h+=`<h3>부품별 재료 · 무게 · 출력시간</h3><div class="tw"><table><tr><th class="l">부품</th><th>개수</th><th class="l">재료</th><th>무게 g</th><th>필라멘트 g</th><th>시간 h</th><th class="l">출력 방향</th></tr>`+
    R.parts.map(p=>tr(p.n,p.q,MAT[p.mat].n,p.g,p.fil,p.h,p.how)).join('')+`</table></div>`;
  h+=`<div class="tw"><table><tr><th class="l">재료</th><th>출력물 g</th><th>필라멘트 g (지지대·브림 8 %)</th><th>구매 권장 g (실패 여유)</th><th>시간 h</th><th class="l">슬라이서 설정</th></tr>`+
    Object.entries(R.byMat).map(([k,m])=>tr(MAT[k].n,m.g,m.fil,m.buy,m.h,MAT[k].set)).join('')+`</table></div>`;
  h+=`<h3>카본 부품 (구매 · 절단)</h3><div class="tw"><table><tr><th class="l">부품</th><th>무게 g</th></tr>`+R.carbon.map(c=>tr(c.n,c.g)).join('')+tr('<b>합계</b>','<b>'+R.mCarbon+'</b>')+`</table></div>`;
  h+=`<h3>LW-PLA 조각 슬라이서 설정 (그대로 입력)</h3><div class="tw"><table><tr><th class="l">항목</th><th class="l">날개·꼬리 조각</th><th class="l">동체 조각</th></tr>`+
    tr('벽(외곽선) 수','1','2')+tr('목표 벽 두께',R.tW+' mm (라인 폭 '+R.tW+')',R.tF+' mm')+tr('채움','0 % (내부 웹은 CAD 0.1 mm 슬롯으로)','0 %')+tr('슬라이스 간격 닫기 반경','0.01 mm','0.01 mm')+tr('상단/하단 층','0 / 0 (접착면만 높이 범위 수정자로 3층)','0 / 3 (칼라 쪽)')+
    tr('솔기(seam) 위치','뒷전(TE) 끝','윗면 중심선 (해치 칼선과 겹치게)')+tr('브림','5 mm (꼬리 8 mm)','5 mm')+tr('Bambu Studio','“자동 유량 보정” 끔, 최대 체적속도 8 mm³/s, 스파이럴 Z 홉','같음')+tr('색','흰색/밝은색 (검정은 여름 햇볕에 60 °C 넘어 휨)','같음')+`</table></div>`;
  h+=`<h3>Fusion에서 출력용으로 준비하기</h3><ol class="steps">`+
    `<li>날개·꼬리는 <b>셸 하지 말고 꽉 찬 바디</b>로 둡니다. 슬라이서가 벽 1줄 + 채움 0 %로 속을 비웁니다.</li>`+
    `<li><b>내부 웹(지오데식)</b>: 평면도(XY) 스케치에 ±45° 대각선을 시위방향 간격 ${fmt(0.30*W.cr)} mm (끝에서 ${fmt(0.30*W.ct)} mm)로 그리고, 주스파·뒤 스파 위치에는 y방향 직선을 추가 → <b>돌출 잘라내기 두께 0.1 mm, 위아래 전체 관통</b>. 0.1 mm 틈은 노즐보다 좁아서 슬라이서가 틈 양쪽 벽을 붙여 2줄짜리 웹으로 출력하고, 외피에는 머리카락 같은 선만 남습니다. 슬라이서의 <b>“슬라이스 간격 닫기 반경(slice gap closing radius)” = 0.01</b> 로 바꾸세요 (기본 0.049면 틈이 메워져 웹이 사라짐).</li>`+
    `<li>스파 구멍(Ø${fmt(S.centre.D+0.3,1)} / Ø${fmt(S.outer.D+0.3,1)} / Ø${fmt(S.rearRod+0.3,1)})은 그대로 두면 자동으로 튜브 슬리브(벽 1줄)가 생깁니다. 서보 포켓 둘레는 0.1 mm 틈으로 감싸서 벽을 만듭니다.</li>`+
    `<li>분할표의 위치에 YZ/XZ 평면을 만들고 <b>분할 바디</b>. 각 조각을 <b>마우스 오른쪽 → 메시로 저장(3MF)</b>, 파일명은 <code>W_C1.3mf, W_O1R.3mf …</code>처럼 위치를 붙입니다. 왼쪽 패널은 미러 바디를 따로 내보냅니다.</li>`+
    `<li>동체 꼬리콘 끝(S11 면, x=${F.L})은 <b>열어 둡니다</b>. 세워 출력할 때 맨 위의 평평한 지붕은 채움 0 %로는 실패하므로, 대신 별도 PETG(-CF) 방화벽(${D.struct.tFw} mm)이 6 mm 턱으로 끼워지고 M3 4개로 고정됩니다.</li>`+
    `<li>해치: 동체 윗면에 <b>폭 0.6 mm, 외피 두께 절반 깊이</b>의 칼선 홈(x ${F.hatch.x1} ~ ${F.hatch.x2})만 파 둡니다. 조각을 다 붙인 뒤 칼로 잘라 내면 분할선과 상관없이 한 장짜리 해치가 됩니다.</li>`+
    `<li>붐 리브·조인트블록의 가로 구멍은 위쪽을 45° 지붕(티어드롭)으로 그려 서포트 없이 출력합니다. 구멍 지름 = 튜브 + 0.2 mm, 볼트는 M3 열압입 인서트. 붐 리브는 날개폭(y) 방향을 베드 평면에 둡니다.</li></ol>`;
  h+=`<h3>조립 순서</h3><ol class="steps">`+
    `<li>시험 출력: 외측 패널 끝 조각 1개로 유량·벽 두께(${R.tW} mm)·무게를 확인 (예상 무게와 15 % 넘게 다르면 유량 수정). 0.1 mm 슬롯 웹이 실제로 생기는지도 이 조각으로 확인.</li>`+
    `<li>카본 절단: 중앙 스파 ${S.LenC}, 외측 스파 ${S.LenO} ×2, 붐 ${B.L} ×2, 뒤 스파 봉, 꼬리 스파. 끝을 사포 #240으로 거칠게.</li>`+
    `<li>중앙날개: 조각을 중앙 스파 위에 차례로 끼우고 접착면에 얇은 CA, 스파 슬리브에는 5분 에폭시. 평평한 판 위에서 뒷전 직선 확인.</li>`+
    `<li>붐 리브를 중앙 스파 양 끝에 에폭시 → 굳기 전에 붐을 끼워 두 붐이 평행·같은 높이가 되게 지그로 고정 (붐 간격 ${W.bc}).</li>`+
    `<li>외측 패널: 외측 스파를 패널 조각들에 접착 (붐 리브 소켓에 꽂히는 ${S.insO} mm는 접착 금지). 워시아웃 ${W.inc0}°→${W.incTip}°가 슬리브로 자동 결정되는지 확인.</li>`+
    `<li>동체: 코 → 꼬리콘 순서로 칼라 접착, 링 프레임·배터리 트레이·기어 하드포인트·너트블록 접착, 방화벽 장착, 해치 잘라내기.</li>`+
    `<li>꼬리: 핀을 조인트블록 칼라에 접착 → 붐 끝에 끼워 M3 고정 → 수평꼬리 조각을 꼬리 스파에 꿰어 접착 → 핀 윗면에 얹고 스파를 핀 코너블록에 에폭시 (두 핀이 수직, 수평판 설치각 0° = 주익 기준선과 평행).</li>`+
    `<li>리프트 모터 마운트 4개를 붐에 x ${D.lift.xf} / ${D.lift.xr} 위치로 클램프 (모터축 확인 후 볼트 고정).</li>`+
    `<li>보조익·승강타·방향타 힌지(테이프 또는 Ø1.5 피아노선 핀), 서보, 배선, 랜딩기어.</li>`+
    `<li>무게중심 x = ${D.aero.xCG} 에 맞추고 (배터리 중심 약 x ${fmt(D.parts.xBat)}) 저울로 전체 무게 기록 → 섹션 8 예상 무게와 비교.</li></ol>`;
  return h;
}

/* ===================== 부록 : 공식 ===================== */
function sec7(D){
  const W=D.wing,A=D.aero,T=D.tail;
  return `<div class="formula">// 모두 computeDesign(inputs) 안에 있음 (이 페이지의 &lt;script&gt;)
날개면적   S_req = 2·m_vtol·g / (ρ·Vs²·CLmax)            ρ=1.225, g=9.81, CLmax = min(입력, SD7062 3D CLmax(Re_MAC))
평면형     S = cr·bc + (b−bc)·(cr+ct)/2,  cr = ceil5( S_req / [bc + (b−bc)(1+λ)/2] ),  ct = λ·cr
           AR 5.5~10 제한: cr ≥ b²/(10·k_S), cr ≤ b²/(5.5·k_S),  끝시위 ≥ max(90, 0.05b),  권장 b = √(7.3·S_req)
MAC        = ∫c² dy / ∫c dy ,  y_MAC = ∫c²y dy / ∫c² dy,  면적도심 ȳ = ∫c·y dy / ∫c dy (스파 하중 팔)
AR         = b²/S,   WCL = m[g] / S[dm²]^1.5
동체       L0 = max(0.35b, (cr+35−g)/0.46),  W = 0.072b,  H = 0.069b,  주익 LE = 0.54·L0 + 코연장
코 연장    배터리 중심이 S2+10+팩길이/2 보다 앞이어야 CG가 맞으면, S3~S4 사이에 직선 구간을 넣어 자동 연장 (할선법)
CG         x = xLE + 0.30·MAC
수평꼬리   xs = xLE + 3.22·MAC (뒤 리프트 프롭 끝+25 가 핀 LE 보다 뒤면 뒤로 이동),  Vh = bc·ch·lh/(S·MAC) = 0.60 → ch (2차식),  설치각 0°
수직꼬리   hf = 0.10b, 뿌리 1.15·ch, 윗시위 ch,  Vv = Sv·lv/(S·b)
양력경사   a = 2πA/(2+√((A/κ)²+4))  (Helmbold, κ 주익 0.90 / 꼬리 0.95)
중립점     NP/MAC = 0.25 + η·Vh·(a_t/a_w)·(1 − 2a_w/(πAR)) − 0.526·Wf²·L/(S·MAC),  η = 0.90(∩) / 1.0(U)
           SM = NP − 0.30  (현재 ${fmt(A.SM*100,1)} %),  CG 허용 = NP−0.22 ~ NP−0.08 MAC
트림       CL_t = (Cm + CL·(h_CG − h_ac)) / (η·Vh_CG),  i_t = CL_t/a_t − α + ε   (현재 ${fmt(A.itExact,1)}° → 도면 0°)
리프트 프롭 D = √(4·T_hover/(π·94.5)),  T_hover = m_vtol·g/4  → 인치 반올림, 동체 여유 20 mm 로 상한
모터 간격  d = max(0.25b, x_pusher+40+R−xCG, xCG−xLE+R+15),  앞 = xCG−d, 뒤 = xCG+d
푸셔 프롭  D = √(4·0.5·m_vtol·g/(π·320)),  반지름 ≤ min(yb − r_boom − 15, yb − R_lift − 5)
주스파     극한 6g, M_join = 6g·m·g·(S_외/S)·ȳ_외,  M_root = 6g·m·g/2·ȳ,  튜브 100% 부담, σ ≤ 350 MPa
소켓 깊이  ins ≥ max(30, 3D, √(6M/(D·15 MPa)))
붐         M_앞 = 1.5·T_max·(x_spar − x_f),  M_뒤 = max(1.5·T_max·(x_r − x_rear), 6g·g·(m_mot·a_R + m_tail·a_T) + 1.5·L_t/2·a_T)
           σ ≤ 150 MPa, 기울어짐 θ = T_max·a²/(2EI) ≤ 0.75°, f_n = √(3EI/a³ / m)/2π 와 호버 1P 분리
꼬리 스파  수평판 δ = 5wL⁴/(384EI) ≤ 1% 폭,  핀 δ ≤ 2% 높이,  L_t = q_D·S_h·0.8 (V_D ${D.spar.VD} m/s)
랜딩기어   높이 = max(0.04b, 바닥 − (추력선 − R_push − 30)),  아치 x = CG ± 0.15·L0, 판 t = √(6M/(w·300))
출력분할   조각 길이 ≤ 프린터 Z − 6, 부품 자리를 피해 분할 (smartCuts)</div>
<p class="note">기준 데이터: 상용 쿼드플레인 78종 중앙값 — 동체/날개폭 0.344, 붐간격/날개폭 0.322, 테이퍼 0.64, 리프트모터 앞뒤간격/날개폭 0.31, 수직꼬리높이/날개폭 0.069 (이 설계는 핀을 0.10b로 키워 ∩ 수평판을 푸셔 후류 위로 올림). 데이터셋 회귀: MTOW ≈ 5.0 kg × (b/1800)^2.51 (상용기는 날개하중이 훨씬 큼).</p>`;
}

/* ===================== CSV 내보내기 ===================== */
function sectionCSV(D,key,unit){
  const W=D.wing,T=D.tail,B=D.boom; const k=unit==='mm'?1:0.1; let pts=[];
  const ws=y=>{const q=W.sec(y); return q.pts.map(p=>[p[0],y,p[1]]);};
  if(key==='root') pts=ws(0); else if(key==='join') pts=ws(W.yb); else if(key==='end') pts=ws(D.spar.yEnd); else if(key==='tip') pts=ws(W.b/2);
  else if(key==='stab') pts=naca00(T.tcS,40).map(([x,z])=>[T.xs+x*T.ch,0,T.zStabCL+z*T.ch]);
  else if(key==='finR'||key==='finT'){ const fp=finPoly(D); const top=key==='finT'; const xl=top?fp[3][0]:fp[0][0], c=T.xFinTE-xl, z=top?T.zFinTop:fp[0][1]; pts=naca00(T.tcF,40).map(([x,yy])=>[xl+x*c,W.yb+yy*c,z]); }
  return pts.map(p=>p.map(v=>(v*k).toFixed(4)).join(',')).join('\n');
}
function download(name,text){ const a=document.createElement('a'); a.href=URL.createObjectURL(new Blob([text],{type:'text/plain'})); a.download=name; document.body.appendChild(a); a.click(); setTimeout(()=>{URL.revokeObjectURL(a.href); a.remove();},500); }

/* ===================== 화면 갱신 ===================== */
if(typeof document!=='undefined'){
  const $=id=>document.getElementById(id);
  const ids=['in_b','in_mp','in_mv','in_tail','in_printer','in_vs','in_cl','in_taper','in_boom','in_bedx','in_bedy','in_bedz','in_nose','in_gear'];
  const readInputs=()=>({b:+$('in_b').value,mPlane:+$('in_mp').value,mVtol:+$('in_mv').value,tail:$('in_tail').value,printer:$('in_printer').value,Vs:+$('in_vs').value,CLmax:+$('in_cl').value,taper:+$('in_taper').value,boomRatio:+$('in_boom').value,bedX:+$('in_bedx').value,bedY:+$('in_bedy').value,bedZ:+$('in_bedz').value,noseExt:($('in_nose').value.trim()===''?'auto':+$('in_nose').value),gear:$('in_gear').value});
  const hint=()=>{ const b=+$('in_b').value; $('mhint').textContent=b>0?'데이터셋 비율 참고: VTOL ≈ '+(3.3*Math.pow(b/1800,2.5)).toFixed(2)+' kg':''; };
  let D=null;
  function render(){
    hint();
    try{ const I=readInputs(); if(!(I.b>=600&&I.mVtol>0&&I.mPlane>0&&I.mPlane<=I.mVtol&&I.taper>0.2&&I.boomRatio>0.1)) throw new Error('입력값 확인 (비행기 무게 ≤ VTOL 무게)');
      if(I.printer==='custom'&&!(I.bedX>=100&&I.bedY>=100&&I.bedZ>=100)) throw new Error('프린터 베드 크기 확인');
      D=computeDesign(I); window.__D=D;
      $('c0').innerHTML=sec0(D); $('c1').innerHTML=sec1(D); $('c2').innerHTML=sec2(D); $('c3').innerHTML=sec3(D); $('c4').innerHTML=sec4(D); $('c5').innerHTML=sec5(D); $('c6').innerHTML=sec6(D);
      $('cS').innerHTML=secStruct(D); $('c8').innerHTML=secParts(D); $('cP').innerHTML=secP(D); $('c7').innerHTML=sec7(D);
      $('nose_now').textContent=D.noseAuto?'(자동: '+D.fus.ext+' mm)':'';
      $('err').textContent='';
    }catch(e){ $('err').textContent='오류: '+e.message; console.error(e); }
  }
  ids.forEach(id=>$(id).addEventListener('input',render));
  $('in_printer').addEventListener('change',()=>{ const P=PRINTERS[$('in_printer').value]; if(P){ $('in_bedx').value=P.X; $('in_bedy').value=P.Y; $('in_bedz').value=P.Z; } render(); });
  $('btn_mass').addEventListener('click',()=>{ const btn=$('btn_mass'); btn.disabled=true; btn.textContent='계산 중…';
    setTimeout(()=>{ try{ const m=autoMass(readInputs()); $('in_mv').value=m.mVtol; $('in_mp').value=m.mPlane; render(); }catch(e){ $('err').textContent='오류: '+e.message; } btn.disabled=false; btn.textContent='b에 맞춰 무게 채우기'; },20); });
  document.addEventListener('click',e=>{ const b=e.target.closest('[data-csv]'); if(!b||!D) return; const k=b.dataset.csv;
    if(k==='mm'){ const all=['root','join','end','tip','stab','finR','finT'].map(n=>'# '+n+' (x,y,z mm)\n'+sectionCSV(D,n,'mm')).join('\n\n'); download('sections_b'+D.I.b+'_mm.txt',all); }
    else download(k+'_b'+D.I.b+'_cm.csv',sectionCSV(D,k,'cm')); });
  try{ const q=new URLSearchParams(location.search); const map={b:'in_b',mp:'in_mp',mv:'in_mv',tail:'in_tail',vs:'in_vs',taper:'in_taper',boom:'in_boom',printer:'in_printer',nose:'in_nose',gear:'in_gear'}; for(const k in map) if(q.has(k)) $(map[k]).value=q.get(k);
    const P=PRINTERS[$('in_printer').value]; if(P){ $('in_bedx').value=P.X; $('in_bedy').value=P.Y; $('in_bedz').value=P.Z; } }catch(e){}
  render();
}
if(typeof module!=='undefined') module.exports={computeDesign,autoMass,sectionCSV,sec0,sec1,sec2,sec3,sec4,sec5,sec6,sec7,secStruct,secParts,secP};
