/* 자동 생성: node build_core.js — airframe_design.html 의 계산 코드 사본 (2026-10-03T21:08:05.803Z) */
var DesignCore=(function(){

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
  const I=Object.assign({b:1800,mPlane:2.3,mVtol:3.3,Vs:9.8,CLmax:1.25,taper:1,boomRatio:1/3,tail:'pi',printer:'x1c',bedX:256,bedY:256,bedZ:256,noseExt:'auto',gear:'arch',VD:28},inp||{});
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


return {computeDesign, autoMass, SD7062, naca00};
})();
