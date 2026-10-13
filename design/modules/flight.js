/* =====================================================================
   flight.js — 5단계 "비행 제어기 설정·시험" + 6단계 "실측 보정"
   render_flight(G, inputs) → HTML 문자열 (인라인 SVG 포함)
   G = computeDesign(inputs)  (airframe_design.html 의 스크립트 블록이 먼저 로드되어 있어야 함: V 클래스 사용)
   모든 숫자는 G 에서 계산. 이 모듈이 추가로 계산하는 값은 flightNumbers(G) 에 모여 있음.
   ===================================================================== */
(function(root){
"use strict";
const g0=9.81, RHO_=1.225;
const nf=(v,d)=>{d=d||0; if(!isFinite(v)) return '—'; const r=Number(v).toFixed(d); return r==='-0'?'0':(d===0?r:r);};
const ex=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
const cl=(v,a,b)=>Math.max(a,Math.min(b,v));
const up=(v,s)=>Math.ceil(v/s-1e-9)*s, rd=(v,s)=>Math.round(v/s)*s;
const interp=(t,x)=>{ if(x<=t[0][0]) return t[0][1]; for(let i=1;i<t.length;i++) if(x<=t[i][0]) return t[i-1][1]+(x-t[i-1][0])/(t[i][0]-t[i-1][0])*(t[i][1]-t[i-1][1]); return t[t.length-1][1]; };
const fnv=s=>{ let h=0x811c9dc5; for(let i=0;i<s.length;i++){ h^=s.charCodeAt(i); h=Math.imul(h,0x01000193)>>>0; } return ('0000000'+h.toString(16)).slice(-8); };

/* 펌웨어 기준 — 파라미터 이름·단위는 아래 버전의 공식 파라미터 문서로 대조함 (2026-10-04)
   https://ardupilot.org/plane/docs/parameters-Plane-stable-V4.7.1.html
   4.6 → 4.7 이름·단위 변경: https://ardupilot.org/plane/docs/common-param-name-changes.html */
const FW={name:'ArduPlane',ver:'4.7.1',series:'4.7',doc:'https://ardupilot.org/plane/docs/parameters-Plane-stable-V4.7.1.html',chg:'https://ardupilot.org/plane/docs/common-param-name-changes.html'};
/* 사용자 리프트 모터 T-MOTOR MN501-S KV360 ×4 (6S) — 설계 페이지(G.lift.motor)에 프리셋이 없을 때(경험식 선택) 쓰는 같은 값.
   공식 사양 175 g · 6S 전용 · 피크 40 A/180 s · 권장 프롭 17~18" · 권장 ESC T-MOTOR AIR 40A
   (https://store.tmotor.com/product/mn501-s-kv360-motor-navigator-type.html).
   프롭별 최대추력(6S 22.2 V, 100 %)은 T-MOTOR 시험표 역산 추정 — design/research/rev3_prep/mn501s_max_weight.md "검증" 장.
   설계 페이지 LIFT_MOTORS.mn501s 와 같은 표. */
const LIFT_DEF={name:'T-MOTOR MN501-S KV360',kv:360,cells:6,mass:175,TmaxKgf:2.95,propRef:16,Vref:22.2,poles:28,
  thrust:{13:1.43,15:2.43,16:2.95,17:3.32,18:3.97,20:4.39},ct:{13:0.066,15:0.072,16:0.074,17:0.070,18:0.075,20:0.059},
  esc:{A:40,name:'T-MOTOR AIR 40A (공식 권장)'}};
/* 표 보간 (13" 미만은 D^3.5 축척, 추정) */
const tabAt=(tab,x,pw)=>{ const ks=Object.keys(tab).map(Number).sort((a,b)=>a-b); if(x<=ks[0]) return tab[ks[0]]*Math.pow(x/ks[0],pw); for(let i=1;i<ks.length;i++) if(x<=ks[i]){const a=ks[i-1],c=ks[i]; return tab[a]+(x-a)/(c-a)*(tab[c]-tab[a]);} return tab[ks[ks.length-1]]; };
/* ArduPilot 추력 곡선: thrust = (1−e)·a + e·a²  (a = 0~1 스로틀 비율) → a 를 푸는 식 */
const thrRatio=(f,e)=>e>0?(-(1-e)+Math.sqrt((1-e)*(1-e)+4*e*Math.max(0,f)))/(2*e):f;
/* SITL S7 (design/sim/SITL_REPORT.md 6장, 2026-10-09, 9.05 kg, 다리 유선형 덮개 가정) — 추정 모델이지만 이 모듈의 추정식보다 우선하는 값.
   덮개 · 21 V 최악 천이 17.1 s, 천이 최대 전류 97~103 A, 호버 학습값 만충 0.46 / 21 V 0.53 */
const SITL={trimThr:85,cruiseMargin:2,transWorst:17.1,transFail:25,hovFull:0.46,hov21:0.53,IpkTrans:103,
  ref:'design/sim/SITL_REPORT.md 6장 (S7)'};
const liftMaxV=(vn,e)=>vn*(1-e)+e*vn*vn;     // 전압 보상: 셀 전압 / 4.2 V 일 때 낼 수 있는 최대추력 비

/* ---------------------------------------------------------------------
   1. 설계값 → 비행 제어기 수치
   --------------------------------------------------------------------- */
function flightNumbers(G){
  const W=G.wing,A=G.aero,Fu=G.fus,L=G.lift,P=G.push,B=G.boom,T=G.tail,p=G.parts,I=G.I,S=G.spar;
  const m=I.mVtol, mg=m*g0, mAh=p.mAh;
  const Vs=A.Vs_v, Vcr=A.Vcr;
  /* 리프트 모터 (MN501-S). 설계 페이지가 프리셋을 주면 그 값, 없으면 위 LIFT_DEF 표로 같은 식을 계산 */
  const isLM=!!(L.motor&&L.motor.thrust), LM=isLM?L.motor:LIFT_DEF;
  const cells=isLM?(L.cells||p.cells||LM.cells):LM.cells, Vb=cells*3.7;
  const Dm=L.inch*0.0254, Ct=(isLM&&L.ct)?L.ct:tabAt(LIFT_DEF.ct,L.inch,0);          // C_T: T-MOTOR CF 프롭 역산 (0.066~0.075)
  const Tat=V=>tabAt(LM.thrust,L.inch,3.5)*Math.pow(V/LM.Vref,1.75)*g0;              // 프롭별 표 × 전압 보정 (설계 페이지 liftPerf 와 같은 식)
  const Tlift=(isLM&&L.Tmax>0)?L.Tmax:Tat(cells*3.7);                                // 모터 1개 최대추력 N (공칭 3.7 V/셀)
  const TliftLow=(isLM&&L.Tlow>0)?L.Tlow:Tat(cells*3.5);                             // 배터리 끝 3.5 V/셀 (6S 21 V)
  /* 속도 (m/s) — AIRSPEED_MIN ≥ 1.25·Vs (airspeed-parameters-setup), Q_ASSIST_SPEED ≈ MIN − 3 이고 실속보다 위 (quadplane-reliability) */
  const vMin=Math.ceil(1.3*Vs);                                   // AIRSPEED_MIN (옛 ARSPD_FBW_MIN) = 1.3·Vs 올림 → 항상 ≥ 1.25·Vs
  const vMax=Math.max(vMin+6,Math.min(Math.round(1.45*Vcr),Math.floor(0.85*S.VD)));   // ≤ 0.85·V_D (구조 설계 급강하 속도)
  const vTrim=cl(Math.max(rd(Vcr,0.5),vMin+SITL.cruiseMargin),vMin+1,vMax-2);   // AIRSPEED_CRUISE = 순항속도, MIN 과 2 m/s 이상 (SITL S7: 22 → 23)
  const vAssist=cl(vMin-3,Math.ceil(1.05*Vs),vMin-1);              // Q_ASSIST_SPEED : MIN − 3, 단 1.05·Vs 이상
  const windMax=Math.max(8,Math.round(Vs)), windWarn=Math.round(0.7*windMax);           // ARSPD_WIND_MAX / WARN (운용 풍속 한계 0.5·Vs 의 약 2배)
  /* 호버 */
  const expo=+interp([[5,0.55],[10,0.65],[20,0.75],[32,0.8]],L.inch).toFixed(2);   // 튜닝 문서 표 (5"=0.55, 10"=0.65, 20"=0.75)
  const thrHover=(mg/4)/Tlift;                                      // 호버 추력 비 (공칭 3.7 V/셀 최대추력 대비) — 추력/무게 판정용
  /* ArduPilot 은 Q_M_THST_HOVER 를 Q_M_BAT_VOLT_MAX(4.2 V/셀) 기준 최대추력에 대한 비로 학습한다 (전압 보상).
     SITL 4.7.1 (design/sim/SITL_REPORT.md 3.1): 22.2 V 기준 0.56 이 아니라 0.454 로 학습됨 → 4.2 V/셀 기준으로 환산 */
  const kVfull=Math.pow(4.2/3.7,1.75), TliftFull=Tlift*kVfull;     // 만충 최대추력 (Tat 와 같은 V^1.75 보정)
  const thrLearn=(mg/4)/TliftFull;                                  // 예상 학습 Q_M_THST_HOVER (4.2 V/셀 기준)
  const thrStart=Math.max(0.125,Math.min(0.25,Math.floor(0.8*thrHover*20)/20));  // 시작값: 문서 "0.25 또는 예상보다 낮게"
  const spinMin=0.15, spinMax=0.95;
  const rcouAt=(f,vCell)=>spinMin+(spinMax-spinMin)*thrRatio(Math.min(1,f/liftMaxV(vCell/4.2,expo)),expo);   // 실제 출력(RCOU) 비율
  const rcouFull=rcouAt(thrLearn,4.2), rcouLow=rcouAt(thrLearn,3.6);
  const hovTable=[4.4,5.0,5.5,5.9].concat(m).filter((x,i,a)=>a.indexOf(x)===i).sort((a,b)=>a-b).map(mm=>{ const f=(mm*g0/4)/Tlift, fLow=(mm*g0/4)/TliftLow;
    return {m:mm,f,fL:f/kVfull,tw:1/f,fLow,twLow:1/fLow,rcou:rcouAt(f/kVfull,3.85),me:Math.abs(mm-m)<1e-9}; });
  const headroomWorst=Tlift/p.ThovW;
  const A1=Math.PI*(Dm/2)**2, sq2=Math.sqrt(2*RHO_*A1);
  const PhovE=(p.PhovE>0)?p.PhovE:(mg/4)**1.5/sq2/(0.5875*0.80), PmaxE=Tlift**1.5/sq2/(0.55*0.80);   // 모터 1개 전기 동력 W (설계 본문 값 우선, 운동량 이론 FM·η 0.47 / 0.44)
  const Ihov=4*PhovE/Vb, Icr=p.Pcr/Vb, IliftMax=PmaxE/Vb;                              // A
  const rpmHov=60*Math.sqrt((mg/4)/(Ct*RHO_*Dm**4)), fHov=rpmHov/60;                  // 호버 회전 주파수 Hz (1P)
  const rpmMaxEst=60*Math.sqrt(Tlift/(Ct*RHO_*Dm**4));
  const notchF=Math.max(10,Math.round(0.8*fHov));                                       // ESC 텔레메트리 노치: 호버보다 낮게 (문서)
  const gyroF=Math.max(20,Math.round(289.22*Math.pow(L.inch,-0.838)));
  /* 4.7 단위 deg/s² (4.6 이하 centideg/s² 값의 1/100). 문서 시작값 표 보간 → 롤·피치는 50 % (보수적) */
  const accRPdoc=rd(interp([[10,1100],[20,500],[30,200]],L.inch),10);
  const accRP=Math.max(100,rd(0.5*accRPdoc,10)), accY=rd(interp([[6,75],[10,67.5],[20,45],[30,22.5]],L.inch),0.5);
  const accRPfull=accRPdoc*100;   // 옛(4.6 이하) 단위로 환산한 값 — 비교 표시용
  const rateP=+cl(0.25*10/L.inch,0.08,0.25).toFixed(3), rateD=+cl(0.004*10/L.inch,0.0015,0.004).toFixed(4);
  /* 붐 공진: 1P(호버) / 붐 1차 굽힘 fn — 설계 판정식과 같음 (1P/fn ≥ 1.4 또는 fn/1P ≥ 1.25) */
  const boomR=fHov/B.fn, boomOK=boomR>=1.4||1/boomR>=1.25, boomWarn=boomR>=1.15||1/boomR>=1.1;
  /* 천이: 설계 본문의 푸셔 모델 T(V) (AT3520 + APC 12×10E, 6S) 와 항력 극선 D(V) (CL ≤ CLmax, 리프트가 나머지 무게) 를 그대로 씀.
     설계 본문에 없으면 옛 근사: T(V) = Tp(1 − (V/V_pitch)²), D(V) = mg(0.02 + (V/Vcr)²/LD) */
  const Vpitch=Math.max(1.25*Vcr,0.85*p.rpmP/60*p.pitchIn*0.0254);
  const hasModel=!!(P.perf&&typeof P.perf.T==='function'&&typeof A.dragAt==='function');
  const Tf=hasModel?(V=>P.perf.T(V)):(V=>p.Tp*Math.max(0,1-(V/Vpitch)**2));
  const Df=hasModel?(V=>A.dragAt(Math.max(V,0.5),m,W.CLe).D):(V=>mg*(0.02+(V/Vcr)**2/p.o.LD));
  const series=[[0,0]]; let V=0,x=0,t=0,tAcc=NaN,dAcc=NaN,tCr=NaN; const dt=0.02;
  while(t<90){ const a=(Tf(V)-Df(V))/m; if(a<=0.02) break; V+=a*dt; x+=V*dt; t+=dt;
    if(isNaN(tAcc)&&V>=vMin){tAcc=t;dAcc=x;} if(V>=vTrim){tCr=t;break;} if(Math.abs(t/0.25-Math.round(t/0.25))<dt/0.5) series.push([t,V]); }
  series.push([t,V]);
  const vReach=V, a0=(Tf(0)-Df(0))/m;
  const transOK=!isNaN(tAcc);
  const transMs=5000, decel=2.0;
  const dRamp=transOK?(vMin+Math.min(vTrim,vMin+a0*0.5*transMs/1000))/2*transMs/1000:NaN;
  const dDec=vTrim*vTrim/(2*decel), tDec=vTrim/decel;
  const transFailEst=transOK?Math.max(10,up(2*tAcc+5,5)):20;      // 옛 식 2t + 5 (T1 을 만족하는 푸셔가 들어가면 이 식으로 돌아감)
  const transFail=SITL.transFail;                                  // SITL S7 최악 17.1 s × 약 1.5 → 25 s
  /* 선회·RTL */
  const r30=vTrim*vTrim/(g0*Math.tan(30*Math.PI/180));
  const loiterR=Math.max(40,up(1.5*r30,10));
  const fieldLen=up((transOK?dAcc+dRamp:60)+100+dDec+20,10);
  /* 배터리 */
  const mAhPerMinHov=Ihov*1000/60, mAhPerMinCr=Icr*1000/60;
  let lowMah=up(0.20*mAh+mAhPerMinHov*1.5+mAhPerMinCr*2,50), crtMah=up(0.10*mAh+mAhPerMinHov*1.0,50), batSmall=false;
  if(lowMah>0.45*mAh){ lowMah=rd(0.45*mAh,50); batSmall=true; } if(crtMah>=lowMah) crtMah=rd(0.6*lowMah,50);
  const usable=(mAh-lowMah)/1000;                                   // Ah (LOW 경고까지)
  const tHovOnly=usable/Ihov*60, tCrOnly=usable/Icr*60;              // 분
  const tMission=Math.max(0,(usable*1000-mAhPerMinHov*2)/mAhPerMinCr);     // 호버 2분 + 순항
  const vLow=+(cells*3.5).toFixed(1), vCrt=+(cells*3.35).toFixed(1), vArm=+(cells*3.8).toFixed(1);
  /* 조종면 각 → 뒷전 이동량 mm */
  const cAil=0.25*(W.chord(W.ail.y1)+W.chord(W.ail.y2))/2;
  const thr=(c,deg)=>c*Math.sin(deg*Math.PI/180);
  const throws=[
    {n:'보조익',c:cAil,up:20,dn:14,ex:30,note:'위 20° / 아래 14° (차동 30 %로 역요 감소)'},
    {n:'승강타',c:T.elevC,up:15,dn:12,ex:30,note:'위(기수 들기) 15° / 아래 12°'},
    {n:'방향타 ×2',c:T.rudC,up:20,dn:20,ex:20,note:'좌우 20° (두 방향타가 같은 방향)'}
  ].map(s=>Object.assign(s,{mmUp:thr(s.c,s.up),mmDn:thr(s.c,s.dn)}));
  /* CG */
  const cgLo=Math.max(A.cgFwd,A.xCG-A.cgHov), cgHi=Math.min(A.cgAft,A.xCG+A.cgHov);
  const mEst=p.items.reduce((s,q)=>s+q.g,0);
  const mVonly=p.items.filter(q=>q.c==='V').reduce((s,q)=>s+q.g,0);
  const xNose=Math.max(15,Math.round(0.03*Fu.L));
  const cgPer10Bat=10*p.mBat/mEst, cgPer10gNose=10*(A.xCG-xNose)/(mEst+10), cgPer10gTail=10*(T.xs+0.5*T.ch-A.xCG)/(mEst+10);
  /* 비행기 트림 */
  const pitchTrim=+(Math.round(A.alphaF*2)/2).toFixed(1);
  const trimThrEst=cl(Math.round(100*Math.cbrt(p.Pcr/p.PpE)*0.8),25,75);   // 전력비 추정
  const trimThr=SITL.trimThr;                                        // SITL S7: 85 (천이 중 스로틀 ↑, 만충 순항은 TECS 가 73 % 로 맞춤)
  /* 손던지기 가능 여부 */
  const handOK=Vs<=9.0&&m<=3.0;
  /* 레버(모터 배치) */
  const arms={front:L.d,side:W.yb};
  /* 테더 */
  /* 테더: 기체 CG 아래 한 점 + 땅 고정점 1개 (붐 끝 4줄 방식은 줄 걸림·뒤집힘 위험 → 감사 vtol 9) */
  const tether={h:1.0,line:Math.ceil(3*4*Tlift/10)*10,anchorKg:Math.ceil(1.2*4*Tlift/g0)};
  const sGear=Fu.gear.type==='arch'?{x1:Fu.gear.x1,x2:Fu.gear.x2,txt:'랜딩기어 아치'}:{x1:Fu.gear.legs.x[0],x2:Fu.gear.legs.x[1],txt:'붐 다리 (모터 마운트 바로 안쪽)'};
  return {FW,LM,isLM,Tlift,TliftLow,TliftFull,kVfull,thrLearn,Ct,thrStart,rcouFull,rcouLow,hovTable,headroomWorst,PhovE,PmaxE,IliftMax,rpmMaxEst,notchF,accRPdoc,
    boomR,boomOK,boomWarn,windMax,windWarn,spinMin,spinMax,
    m,mg,cells,Vb,mAh,Vs,Vcr,vMin,vMax,vTrim,vAssist,thrHover,expo,Ihov,Icr,rpmHov,fHov,gyroF,accRPfull,accRP,accY,rateP,rateD,
    Vpitch,hasModel,series,tAcc,dAcc,tCr,vReach,a0,transOK,transMs,decel,dRamp,dDec,tDec,transFail,transFailEst,r30,loiterR,fieldLen,
    mAhPerMinHov,mAhPerMinCr,lowMah,crtMah,batSmall,usable,tHovOnly,tCrOnly,tMission,vLow,vCrt,vArm,cAil,throws,
    cgLo,cgHi,mEst,mVonly,xNose,cgPer10Bat,cgPer10gNose,cgPer10gTail,pitchTrim,trimThr,trimThrEst,handOK,arms,tether,sGear,
    hovTWgo:1.7, hovThrMax:1/(1.7*kVfull)};   // 학습값 한계 = 추력/무게 1.7 (공칭 전압) 을 4.2 V/셀 기준 비로
}

/* ---------------------------------------------------------------------
   2. 파라미터 표
   --------------------------------------------------------------------- */
function paramList(G,N){
  const p=G.parts,L=G.lift,A=G.aero;
  const rows=[];   // [그룹, 이름(4.7), 값, 옛 이름(4.6 이하), 근거]
  const add=(g,n,v,old,why)=>rows.push({g,n,v,old:old||'',why:why||''});
  let gp='① 쿼드플레인 켜기·프레임';
  add(gp,'Q_ENABLE',1,'','먼저 이것만 쓰고 재부팅 → 파라미터 새로고침 (Q_ 파라미터가 나타남)');
  add(gp,'Q_FRAME_CLASS',1,'','쿼드 (리프트 모터 4개)');
  add(gp,'Q_FRAME_TYPE',1,'','X 배치 (앞오른쪽 M1 반시계). 붐 간격 '+(2*G.wing.yb)+' × 모터 간격 '+(2*L.d)+' mm 직사각형이어도 X 로 둠 (게인은 튜닝이 맞춤). X 는 모터를 바깥쪽으로 기울임 (5-9)');
  gp='② 출력 채널 (SERVOx_FUNCTION)';
  /* H2: 출력 배정은 4단계 wiring.js OUT_MAP 한 곳에서만 정함 (STM32 출력 = ArduPilot SERVOn). 여기서는 읽기만 함 */
  const OM=root.WIRING_OUT_MAP||null;
  if(OM) OM.filter(q=>q.fn>0).forEach(q=>add(gp,'SERVO'+q.o+'_FUNCTION',q.fn,'',q.dev+' ('+q.fn+' = '+q.fnN+')'+(q.rev?' — '+q.rev+(q.k==='eleL'?' → SERVO'+q.o+'_REVERSED':''):'')));
  else add(gp,'SERVOn_FUNCTION','—','','4단계 4-6 출력 표(wiring.js)가 없어 표시 못 함 — 안내서 전체(build_guide.html)에서 보세요');
  gp='③ 리프트 모터·ESC (MN501-S 6S + 40 A ESC, 양방향 DShot)';
  add(gp,'Q_M_PWM_TYPE',5,'','DShot300 (4=150, 5=300, 6=600). 양방향 DShot 은 300/600 권장 (AM32/BLHeli32 6S 40 A ESC). 공식 권장 T-MOTOR AIR 40A 의 DShot·텔레메트리 지원 여부 [확인 필요] — PWM 전용이면 0 + Q_ESC_CAL');
  add(gp,'SERVO_DSHOT_ESC',1,'','1 = BLHeli32/AM32 (2 = BLHeli_S/Bluejay). DShot 명령·텔레메트리 형식');
  { const bm=root.WIRING_BDMASK||60, mo=OM?OM.filter(q=>/^M\d$/.test(q.k)).map(q=>q.o):[3,4,5,6]; add(gp,'SERVO_BLH_BDMASK',bm,'','양방향 DShot 채널 = SERVO'+mo.join('·')+' (리프트, 4단계 4-6 표 — 비트 '+mo.map(o=>o-1).join('·')+'). 재부팅 필요. 보드가 그 출력에서 BDShot 을 지원하는지 확인'); }
  add(gp,'SERVO_BLH_POLES',28,'','모터 자석 극 수 (MN501-S: 28 로 추정 — 공식 표기 확인 못 함). 종 안쪽 자석을 세어 확인 — 틀리면 RPM·노치 주파수가 그 비율로 틀림');
  add(gp,'Q_M_SPIN_ARM',0.10,'','시동 시 공회전 (모터 시험으로 확인)');
  add(gp,'Q_M_SPIN_MIN',N.spinMin,'','비행 중 최저 (모든 모터가 확실히 도는 값 + 0.03). 붐 공진 회전수보다 위로 (5-8)');
  add(gp,'Q_M_SPIN_MAX',N.spinMax,'','튜닝 문서 값');
  add(gp,'Q_M_THST_EXPO',N.expo,'','프롭 '+L.inch+'" → 5"=0.55 · 10"=0.65 · 20"=0.75 사이 보간 (튜닝 문서)');
  add(gp,'Q_M_THST_HOVER',N.thrStart,'','시작값 (문서: 0.25 또는 예상보다 낮게) → Q_M_HOVER_LEARN 으로 학습. 예상 학습값 ≈ '+nf(N.thrLearn,2)+' = 호버 '+nf(N.mg/4,1)+' N ÷ MN501-S '+L.inch+'" 만충 '+nf(N.cells*4.2,1)+' V 최대 '+nf(N.TliftFull,1)+' N — ArduPilot 은 Q_M_BAT_VOLT_MAX(4.2 V/셀) 기준으로 학습 (공칭 '+nf(N.cells*3.7,1)+' V 기준 비 '+nf(N.thrHover,2)+' 와 다름). SITL 학습값 (9.05 kg, S7): 만충 '+nf(SITL.hovFull,2)+' / 21 V '+nf(SITL.hov21,2)+' (추정 모델, '+SITL.ref+')');
  add(gp,'Q_M_HOVER_LEARN',2,'','호버 스로틀 학습 후 저장');
  add(gp,'Q_M_BAT_VOLT_MAX',+(N.cells*4.2).toFixed(1),'',N.cells+'S × 4.2 V (전압 보상)');
  add(gp,'Q_M_BAT_VOLT_MIN',+(N.cells*3.3).toFixed(1),'',N.cells+'S × 3.3 V');
  gp='④ 호버 자세 제어 시작값 (QAutotune 전) — 4.7 이름·단위';
  add(gp,'INS_GYRO_FILTER',N.gyroF,'','프롭 '+L.inch+'": 289·D^−0.838 (문서 10"=40, 20"=20 Hz 사이)');
  ['RLL','PIT'].forEach(ax=>{ add(gp,'Q_A_RAT_'+ax+'_P',N.rateP,'','0.25 × 10"/'+L.inch+'" (큰 프롭 = 낮게 시작)'); add(gp,'Q_A_RAT_'+ax+'_I',N.rateP,'','P 와 같게'); add(gp,'Q_A_RAT_'+ax+'_D',N.rateD,'','0.004 × 10"/'+L.inch+'"');
    add(gp,'Q_A_RAT_'+ax+'_FLTD',Math.round(N.gyroF/2),'','INS_GYRO_FILTER ÷ 2'); add(gp,'Q_A_RAT_'+ax+'_FLTT',Math.round(N.gyroF/2),'','INS_GYRO_FILTER ÷ 2'); });
  add(gp,'Q_A_RAT_YAW_P',0.25,'','요는 모터 반토크 + 3° 기울임 (5-9)'); add(gp,'Q_A_RAT_YAW_I',0.025,'','P ÷ 10');
  add(gp,'Q_A_RAT_YAW_FLTE',2.5,'','문서: 일반 쿼드플레인 2.5'); add(gp,'Q_A_RAT_YAW_FLTT',Math.round(N.gyroF/2),'','INS_GYRO_FILTER ÷ 2');
  add(gp,'Q_A_ACC_R_MAX',N.accRP,'Q_A_ACCEL_R_MAX = '+N.accRP*100,'deg/s². 문서 시작값 '+N.accRPdoc+' (10"=1100, 20"=500 보간)의 50 %. 4.6 이하 centideg/s² 값(×100)을 넣으면 안 됨');
  add(gp,'Q_A_ACC_P_MAX',N.accRP,'Q_A_ACCEL_P_MAX = '+N.accRP*100,'롤과 같음');
  add(gp,'Q_A_ACC_Y_MAX',N.accY,'Q_A_ACCEL_Y_MAX = '+Math.round(N.accY*100),'deg/s². 문서 시작값 표 (10"=67.5, 20"=45) 보간');
  add(gp,'Q_A_ANGLE_MAX',25,'Q_ANGLE_MAX = 2500','호버 최대 기울기 25° (4.7 부터 단위 도)');
  add(gp,'Q_AUTOTUNE_AXES',7,'','롤+피치+요'); add(gp,'Q_AUTOTUNE_AGGR',0.1,'','기본');
  gp='⑤ 진동 필터 — ESC RPM 하모닉 노치 (양방향 DShot)';
  add(gp,'INS_HNTCH_ENABLE',1,'','켠 뒤 재부팅 → 나머지 INS_HNTCH_ 가 나타남');
  add(gp,'INS_HNTCH_MODE',3,'','3 = ESC 텔레메트리 (모터별 실제 RPM). PWM ESC 라 RPM 이 없으면 1 (스로틀) + INS_HNTCH_REF = 학습된 Q_M_THST_HOVER (예상 약 '+nf(N.thrLearn,2)+')');
  add(gp,'INS_HNTCH_REF',1,'','RPM·ESC 모드에서는 1 (스케일 없음)');
  add(gp,'INS_HNTCH_FREQ',N.notchF,'','호버 1P '+nf(N.fHov,1)+' Hz ('+nf(N.rpmHov)+' rpm) 보다 낮게 ≈ 0.8 배. 첫 호버 ESC 로그로 확인 후 수정');
  add(gp,'INS_HNTCH_BW',Math.round(N.notchF/2),'','FREQ ÷ 2');
  add(gp,'INS_HNTCH_HMNCS',3,'','1·2차 고조파 (FFT 에 3차가 크면 7)'); add(gp,'INS_HNTCH_ATT',40,'','dB');
  add(gp,'INS_HNTCH_OPTS',2,'','2 = 다중 소스: 모터 4개 RPM 마다 노치 (H7 보드면 +4 = 6, 루프 속도 갱신)');
  add(gp,'INS_LOG_BAT_MASK',1,'','FFT 용 IMU 원자료 기록 (T0~T3 동안, 튜닝 후 0)');
  add(gp,'INS_LOG_BAT_OPT',0,'','0 = 필터 전. 노치 확인 땐 4 (필터 전·후 모두)');
  gp='⑥ 대기속도·천이';
  /* 대기속도계 2개 — 양쪽 날개 피토 (CR-P1, design/cad/iface_pitot.py FC.params). Matek ASPD-DLVR DroneCAN, 왼쪽 → CAN1, 오른쪽 → CAN2.
     이름은 ArduPlane 4.7.1 목록(tools/check_params.py)으로 확인. 출처: AP_Airspeed_Params.cpp, ardupilot.org/plane/docs/common-uavcan-setup-advanced.html */
  add(gp,'CAN_P1_DRIVER',1,'','CAN1 포트 → 드라이버 1 (왼쪽 날개 대기속도계)');
  add(gp,'CAN_P2_DRIVER',1,'','CAN2 포트 → 같은 드라이버 1 (오른쪽 날개 대기속도계). 재부팅 필요');
  add(gp,'CAN_D1_PROTOCOL',1,'','1 = DroneCAN');
  add(gp,'ARSPD_ENABLE',1,'','대기속도계 기능 켬 → 재부팅 후 ARSPD_/ARSPD2_ 가 나타남');
  add(gp,'ARSPD_TYPE',8,'','8 = DroneCAN (Matek ASPD-DLVR, 1번 센서). CAN 대신 I2C 로 쓰면 9 (DLVR-10in) + ARSPD_BUS (4-12 예비안)');
  add(gp,'ARSPD2_TYPE',8,'','8 = DroneCAN (2번 센서). I2C 예비안이면 9 + ARSPD2_BUS — 같은 주소 0x28 이라 버스를 나눔');
  add(gp,'ARSPD_USE',1,'','1번 센서를 비행 제어에 씀');
  add(gp,'ARSPD2_USE',1,'','2번도 씀 — 1번이 건강 검사에서 떨어지면 2번으로 넘어감');
  add(gp,'ARSPD_PRIMARY',0,'','0 = 1번이 주 센서. DroneCAN 은 발견 순서로 번호가 붙으므로 설치 후 한쪽 피토만 불어 ARSP/ASP2 가 어느 날개인지 기록 (5-2)');
  add(gp,'ARSPD_TUBE_ORDR',2,'','2 = 자동 판별 (전압/정압 튜브를 바꿔 꽂아도 됨). 그래도 라벨은 맞춰 꽂음');
  add(gp,'ARSPD2_TUBE_ORDR',2,'','2번 센서도 자동');
  add(gp,'ARSPD_AUTOCAL',0,'','T6 비행에서만 1 → ARSPD_RATIO 학습 후 0');
  add(gp,'ARSPD2_AUTOCAL',0,'','T6 비행에서만 1 → ARSPD2_RATIO 학습 후 0');
  add(gp,'ARSPD_RATIO',2.0,'','시작값 2.0 (기본). 날개 피토는 앞전 150 mm 앞 (0.64c) — 상향류 오차는 T6 보정 비행으로');
  add(gp,'ARSPD2_RATIO',2.0,'','시작값 2.0');
  add(gp,'ARSPD_SKIP_CAL',0,'','0 = 켤 때마다 0 점 보정 (피토를 바람에서 가린 채 켬)');
  add(gp,'ARSPD_OPTIONS',11,'','비트 0+1+3: 대기속도−지상속도 차이가 크면 끄기, 회복 시 다시 켜기, EKF3 일관성 검사 — 센서 2개면 나쁜 쪽만 끄고 다른 쪽으로');
  add(gp,'ARSPD_WIND_GATE',5,'','m/s. 두 센서 중 바람 추정과 더 맞는 쪽을 고를 때의 문턱');
  add(gp,'ARSPD_WIND_MAX',N.windMax,'','m/s. 이 차이를 넘으면 센서 불량 처리. 비행 허용 풍속('+nf(0.5*N.Vs,0)+' m/s)의 약 2배');
  add(gp,'ARSPD_WIND_WARN',N.windWarn,'','m/s. 먼저 경고');
  add(gp,'AIRSPEED_MIN',N.vMin,'ARSPD_FBW_MIN','1.3 × Vs '+nf(N.Vs,2)+' = '+nf(1.3*N.Vs,1)+' → 올림 (조건 ≥ 1.25·Vs = '+nf(1.25*N.Vs,1)+')');
  add(gp,'AIRSPEED_MAX',N.vMax,'ARSPD_FBW_MAX','min(1.45 × 순항 '+N.Vcr+', 0.85 × 설계 급강하 '+G.spar.VD+') m/s');
  add(gp,'AIRSPEED_CRUISE',N.vTrim,'TRIM_ARSPD_CM = '+Math.round(N.vTrim*100),'설계 순항속도 '+nf(N.Vcr,1)+' m/s 와 AIRSPEED_MIN '+N.vMin+' + 2 중 큰 값 (옛 이름은 cm/s). SITL S7 (다리 덮개): 22 → 23 으로 MIN 과 여유 2 m/s, 21 V 천이 약 1 s 빨라짐, 순항 전류 +9 % (추정). 맨 다리로는 23 을 유지 못 함');
  add(gp,'AIRSPEED_STALL',+N.Vs.toFixed(1),'','설계 실속속도 (VTOL 무게)');
  add(gp,'Q_ASSIST_SPEED',N.vAssist,'','AIRSPEED_MIN − 3 (문서), 단 실속 '+nf(N.Vs,1)+' 보다 위. 대기속도계가 꺼지면 MIN − 5 권장. T6 실속 시험 때만 −1');
  add(gp,'Q_ASSIST_ANGLE',30,'','자세가 30° 넘게 틀어지면 도움');
  add(gp,'Q_ASSIST_ALT',25,'','고도 25 m (= Q_RTL_ALT) 아래면 도움. SITL 에서 15 m 는 큰 하강률(−10 m/s)을 멈추기에 늦었음 (SITL_REPORT 3.4, 추정)');
  add(gp,'Q_TRANSITION_MS',N.transMs,'','MIN 속도 도달 후 리프트 모터를 줄이는 시간');
  add(gp,'Q_TRAN_PIT_MAX',3,'','천이 중 기수 숙임 제한 (°)');
  add(gp,'Q_TRANS_DECEL',N.decel,'','역천이 감속 m/s² → 순항에서 정지까지 '+nf(N.dDec)+' m');
  add(gp,'Q_TRANS_FAIL',N.transFail,'','추정 가속시간 '+(N.transOK?nf(N.tAcc,1):'?')+' s × 2 + 5 = '+N.transFailEst+' s 대신 SITL 값 사용. SITL S7 최악 천이 (다리 덮개 · 21 V) '+SITL.transWorst+' s 의 약 1.5배 · 만충 11 s 의 2.3배 → 넘으면 천이 실패 → QRTL. 25 자체는 SITL 로 따로 돌리지 않음 (시간 비교로만 판단). 실패 원인은 추력이라 값을 늘려도 해결 안 됨');
  add(gp,'Q_TRANS_FAIL_ACT',1,'','1 = QRTL (문서 권장, 가시권, SITL S7 맨 다리 · 21 V 실패 때 QRTL 확인). −1 경고만 / 0 QLAND');
  gp='⑦ 고정익 비행';
  add(gp,'ROLL_LIMIT_DEG',45,'LIM_ROLL_CD = 4500','');
  add(gp,'PTCH_LIM_MAX_DEG',20,'LIM_PITCH_MAX = 2000',''); add(gp,'PTCH_LIM_MIN_DEG',-25,'LIM_PITCH_MIN = −2500','');
  add(gp,'PTCH_TRIM_DEG',N.pitchTrim,'TRIM_PITCH_CD = '+Math.round(N.pitchTrim*100),'순항 시 동체 기준선 받음각 '+nf(A.alphaF,2)+'° (수평 보정을 동체 기준선으로 했을 때)');
  add(gp,'TRIM_THROTTLE',N.trimThr,'','순항 전력 '+nf(p.Pcr)+' W / 푸셔 최대 '+nf(p.PpE)+' W 추정 '+N.trimThrEst+' % 대신 SITL S7 값 '+SITL.trimThr+' (다리 덮개 기준). 21 V 천이 17.1 → 15.6 s, 남는 가속 0.44 → 0.63 m/s². 만충 순항은 TECS 가 73 % 로 맞춤 (22/23 m/s 에서 71~85 %) → 첫 비행 로그 CTUN.ThO 로 다시 맞춤');
  add(gp,'THR_MAX',100,'',''); add(gp,'STALL_PREVENTION',1,'','');
  add(gp,'WP_LOITER_RAD',N.loiterR,'','30° 경사 선회 반경 '+nf(N.r30)+' m × 1.5');
  add(gp,'RTL_RADIUS',0,'','= WP_LOITER_RAD 사용');
  add(gp,'RTL_ALTITUDE',60,'ALT_HOLD_RTL = 6000','m (옛 이름은 cm)');
  add(gp,'AUTOTUNE_LEVEL',6,'','고정익 AUTOTUNE 기본');
  gp='⑧ 복귀·착륙 (QRTL 중심)·웨더베이닝';
  add(gp,'Q_RTL_MODE',1,'','RTL 로 집 위(RTL_RADIUS 안)에 오면 QRTL (VTOL 착륙)');
  add(gp,'Q_OPTIONS',32,'','비트 5 = VTOL 모드 중 RC 실패를 QLAND 대신 QRTL 로 (문서 권장)');
  add(gp,'Q_RTL_ALT',25,'','m'); add(gp,'Q_LAND_FINAL_SPD',0.5,'Q_LAND_SPEED = 50','m/s 마지막 하강 — 붐 다리 단단한 착지 보호: 0.5 이하로 둠 (설계 착지 '+(G.fus.gear.legs?G.fus.gear.legs.vSink:1.5)+' m/s 의 1/3, 낙하 높이 약 13 mm 와 같은 충격, 3-8c · 5-5). 4.7 에는 cm/s 이름 없음'); add(gp,'Q_LAND_FINAL_ALT',6,'','m');
  add(gp,'Q_WP_SPD',5,'Q_WP_SPEED = 500','m/s VTOL 수평 이동 (4.7: cm/s → m/s)');
  add(gp,'Q_WVANE_ENABLE',0,'','웨더베이닝: 처음엔 0. T3(QLOITER 안정) 뒤 1 = 기수를 바람 쪽으로 (VTOL 위치제어 모드: QLOITER·QLAND·QRTL·AUTO VTOL)');
  add(gp,'Q_WVANE_GAIN',1,'','문서 시작값 (범위 0.5~4). 요가 출렁이면 낮춤');
  add(gp,'Q_WVANE_HGT_MIN',3,'','m. 이 높이 아래에서는 돌지 않음 (이착륙 직전 요 회전 방지)');
  gp='⑨ 배터리·안전장치';
  add(gp,'BATT_MONITOR',4,'','전압+전류 (전원모듈 — '+N.cells+'S 지원, 연속 100 A 이상 제품. SITL 천이 중 최대 95 A, SITL_REPORT 3.2)');
  add(gp,'BATT_CAPACITY',N.mAh,'',N.cells+'S '+N.mAh+' mAh (설계 배터리)');
  add(gp,'BATT_ARM_VOLT',N.vArm,'',N.cells+' × 3.8 V 미만이면 시동 금지');
  add(gp,'BATT_LOW_VOLT',N.vLow,'',N.cells+' × 3.5 V (부하 중)'); add(gp,'BATT_CRT_VOLT',N.vCrt,'',N.cells+' × 3.35 V');
  add(gp,'BATT_FS_VOLTSRC',1,'','전압강하 보정 전압 사용');
  add(gp,'BATT_LOW_MAH',N.lowMah,'','20 % + 호버 1.5분 + 순항 2분 ('+nf(N.mAhPerMinHov)+' / '+nf(N.mAhPerMinCr)+' mAh/분)'+(N.batSmall?' — 45 % 로 제한됨 (배터리 작음)':'')+'. SITL S7: 21 V 근처에서 리프트 여유 작음 (“Potential VTOL Thrust Loss”) → 실제 운용은 25~30 % 남기고 착륙 시작');
  add(gp,'BATT_CRT_MAH',N.crtMah,'','10 % + 호버 1분');
  add(gp,'BATT_FS_LOW_ACT',1,'','1 = RTL: 고정익으로 집까지 돌아와 Q_RTL_MODE 1 로 집 위에서 QRTL 착륙. 6(Loiter to QLand)은 4.7.1 SITL 에서 집으로 오지 않고 그 자리(집에서 671 m)에 내려앉음 → 쓰지 않음. LOW 예비량은 820 m 귀환+착륙 사용량(SITL 1294 mAh)의 약 5배 (SITL_REPORT 3.3)'); add(gp,'BATT_FS_CRT_ACT',4,'','4 = QLand (그 자리 VTOL 착륙)');
  add(gp,'THR_FAILSAFE',1,'',''); add(gp,'THR_FS_VALUE',950,'','수신기 실패 시 스로틀 PWM 이 이 아래로 떨어지게 수신기 설정');
  add(gp,'FS_SHORT_ACTN',0,'',''); add(gp,'FS_LONG_ACTN',1,'','RTL (고정익 모드). VTOL 모드 중에는 Q_OPTIONS 비트 5 로 QRTL'); add(gp,'FS_LONG_TIMEOUT',5,'','s');
  add(gp,'FENCE_ENABLE',1,'',''); add(gp,'FENCE_TYPE',3,'','최대고도 + 원'); add(gp,'FENCE_ALT_MAX',120,'','m (국내 150 m 제한보다 낮게)');
  add(gp,'FENCE_RADIUS',Math.max(300,up(3*N.fieldLen,50)),'','m (시험장 길이의 3배 이상). 장거리 임무 전에는 경로에 맞게 반드시 키움 — SITL 3 km 직선 경로가 1500 m 울타리에 걸려 RTL 됨'); add(gp,'FENCE_ACTION',1,'','RTL');
  gp='⑩ 비행 모드 (6단 스위치, 채널 8) · 스위치';
  [['FLTMODE_CH',8,''],['FLTMODE1',17,'QSTABILIZE'],['FLTMODE2',18,'QHOVER'],['FLTMODE3',19,'QLOITER'],['FLTMODE4',5,'FBWA (천이 시작)'],['FLTMODE5',22,'QAUTOTUNE → 고정익 튜닝 땐 8 (AUTOTUNE)'],['FLTMODE6',11,'RTL'],['RC7_OPTION',153,'시동/정지 스위치 (채널 7)'],['RC9_OPTION',31,'모터 비상정지 (채널 9) — H1: 채널 8 은 FLTMODE_CH 라 비상정지와 겹치지 않게 9 로 옮김']].forEach(r=>add(gp,r[0],r[1],'',r[2]));
  gp='⑪ 로그';
  add(gp,'LOG_DISARMED',0,'','붐 두드림 시험(5-8) 때만 1 → 끝나면 0');
  return rows;
}

/* ---------------------------------------------------------------------
   3. 그림
   --------------------------------------------------------------------- */
/* 3-1 출력 배치도 (위에서, 기수 위쪽) */
const v0pad=W=>0.045*(W.b+140);
function drawLayout(G,N){
  const W=G.wing,Fu=G.fus,T=G.tail,B=G.boom,L=G.lift,P=G.push,A=G.aero,p=G.parts,cp=Object.assign({},Fu.comp,Fu.comp.mcu?{fc:Fu.comp.mcu}:{});   // rev3.8: 'FC' 자리 = STM32 보드 (comp.mcu)
  const OM=root.WIRING_OUT_MAP||[], so=k=>{ const q=OM.find(r=>r.k===k); return q?'S'+q.o:'S?'; };
  const v0=Math.min(-80,L.xf-L.R-40)-v0pad(W), v1=Math.max(B.x1,L.xr+L.R)+70;
  const v=new V({u0:-W.b/2-70,u1:W.b/2+70,v0,v1,vDown:true,W:1100,pad:{l:20,r:20,t:56,b:30},title:'출력 배치도 — 위에서 본 모습 (기수가 위쪽)'});
  // 동체
  const fz=[]; for(let x=0;x<=Fu.L;x+=6) fz.push([Fu.wAt(x),x]); fz.push([Fu.wAt(Fu.L),Fu.L]);
  const fusP=fz.concat(fz.slice().reverse().map(q=>[-q[0],q[1]]));
  v.pl(fusP,'fus',true);
  // 날개
  const c=y=>W.chord(y);
  v.pl([[-W.b/2,W.xLE],[W.b/2,W.xLE],[W.b/2,W.xLE+W.ct],[W.yb,W.xLE+W.cr],[-W.yb,W.xLE+W.cr],[-W.b/2,W.xLE+W.ct]],'wing',true);
  for(const s of[-1,1]) v.pl([[s*W.ail.y1,W.xLE+0.75*c(W.ail.y1)],[s*W.ail.y2,W.xLE+0.75*c(W.ail.y2)],[s*W.ail.y2,W.xLE+c(W.ail.y2)],[s*W.ail.y1,W.xLE+c(W.ail.y1)]],'ctrl',true);
  v.pl(fusP,'fusg',true);
  // 붐·꼬리
  for(const s of[-1,1]) v.rect(s*W.yb-B.r,B.x0,s*W.yb+B.r,B.x1,'boom');
  v.rect(-W.yb,T.xs,W.yb,T.xs+T.ch,'tail'); v.rect(-W.yb,T.xs+T.ch-T.elevC,W.yb,T.xs+T.ch,'tctrl');
  for(const s of[-1,1]) v.rect(s*W.yb-T.tFr/2-2,T.xFinLE,s*W.yb+T.tFr/2+2,T.xFinTE,'tail');
  // 배터리·FC·GPS·피토
  const bw=0.62*Fu.W/2;
  v.rect(-bw,Fu.bay.x1,bw,Fu.bay.x2,'bat'); v.txt(0,(Fu.bay.x1+Fu.bay.x2)/2,'배터리',{c:'lbls'});
  const fw=0.42*Fu.W/2; v.rect(-fw,cp.fc.x1,fw,cp.fc.x2,'box');
  const xm=(cp.fc.x1+cp.fc.x2)/2;
  v.add(`<path d="M${v.X(0)} ${v.Y(cp.fc.x2-6)}L${v.X(0)} ${v.Y(cp.fc.x1+10)}" stroke="#a16207" stroke-width="2.4" fill="none"/><path d="M${v.X(0)-6} ${v.Y(cp.fc.x1+16)}L${v.X(0)} ${v.Y(cp.fc.x1+4)}L${v.X(0)+6} ${v.Y(cp.fc.x1+16)}Z" fill="#a16207"/>`);
  v.note(-fw,xm,-170,-30,'STM32 보드 (해치 밑 왼쪽 벽, 화살표 = 기수 방향)');
  v.circ(0,cp.gps.x,14,'node'); v.note(-14,cp.gps.x,-150,22,'GPS·나침반 마스트 (높이 '+cp.gps.h+')');
  // 대기속도계 2개: 양쪽 날개 피토 (CR-P1) — 값은 design/cad/iface_pitot.py (build_guide.js 가 PITOT_IFACE 로 넣음)
  { const PI_=(typeof PITOT_IFACE!=='undefined')?PITOT_IFACE:null, sy=PI_?Math.abs(PI_.R.station.y):745, tx=PI_?PI_.R.station.tip_x:W.xLE-150;
    for(const s of[-1,1]) v.line(s*sy,tx,s*sy,W.xLE+30,'gear');
    v.note(sy,tx+4,40,-40,'피토 L/R (y ±'+sy+', 앞전 '+Math.round(W.xLE-tx)+' 앞) → 날개 센서 칸 → CAN1 L / CAN2 R'); }
  // 푸셔
  v.line(-P.R,P.x,P.R,P.x,'propl'); v.rect(-P.motorD/2,Fu.L,P.motorD/2,Fu.L+Fu.mount.gMot*0.8,'motor');
  v.note(P.R*0.75,P.x,90,40,so('push')+' 푸셔 '+P.inch+'" (70 Throttle)');
  v.dimH(-W.yb,L.xr,W.yb,L.xr,L.xr,'좌우 모터 '+(2*W.yb));
  // 리프트 모터: M1 앞오 CCW, M2 뒤왼 CCW, M3 앞왼 CW, M4 뒤오 CW
  const mot=[{m:1,y:W.yb,x:L.xf,ccw:true,t:'A',o:so('M1')},{m:2,y:-W.yb,x:L.xr,ccw:true,t:'C',o:so('M2')},{m:3,y:-W.yb,x:L.xf,ccw:false,t:'D',o:so('M3')},{m:4,y:W.yb,x:L.xr,ccw:false,t:'B',o:so('M4')}];
  for(const q of mot){
    v.circ(q.y,q.x,L.R,'prop'); v.circ(q.y,q.x,L.motorD/2,'motor');
    const cx=v.X(q.y), cy=v.Y(q.x), r=0.74*L.R*v.s, col=q.ccw?'#7c3aed':'#0e7490';
    const a0=q.ccw?-30:210, a1=q.ccw?-150:330;   // 화면 각도 (°, y 아래)
    const P0=[cx+r*Math.cos(a0*Math.PI/180),cy+r*Math.sin(a0*Math.PI/180)], P1=[cx+r*Math.cos(a1*Math.PI/180),cy+r*Math.sin(a1*Math.PI/180)];
    const sweep=q.ccw?0:1;
    v.add(`<path d="M${P0[0].toFixed(1)} ${P0[1].toFixed(1)}A${r.toFixed(1)} ${r.toFixed(1)} 0 0 ${sweep} ${P1[0].toFixed(1)} ${P1[1].toFixed(1)}" fill="none" stroke="${col}" stroke-width="3"/>`);
    // 화살촉: 끝점에서 접선 방향
    const ang=a1*Math.PI/180, dir=q.ccw?-1:1, tx=-Math.sin(ang)*dir, ty=Math.cos(ang)*dir, nx=-ty, ny=tx;
    v.add(`<path d="M${(P1[0]+tx*12).toFixed(1)} ${(P1[1]+ty*12).toFixed(1)}L${(P1[0]+nx*7).toFixed(1)} ${(P1[1]+ny*7).toFixed(1)}L${(P1[0]-nx*7).toFixed(1)} ${(P1[1]-ny*7).toFixed(1)}Z" fill="${col}"/>`);
    v.add(`<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="19" fill="${col}"/><text x="${cx.toFixed(1)}" y="${(cy+1).toFixed(1)}" fill="#fff" font-size="15" font-weight="700" text-anchor="middle" dominant-baseline="middle">M${q.m}</text>`);
    const front=q.x<A.xCG, lx=cx, ly=front?cy-L.R*v.s-30:cy+L.R*v.s+16;
    v.add(`<text class="lbl" x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" text-anchor="middle" style="font-weight:700;fill:${col};paint-order:stroke;stroke:#fff;stroke-width:4px;stroke-linejoin:round">${q.ccw?'반시계 CCW':'시계 CW'}</text><text class="lbls" x="${lx.toFixed(1)}" y="${(ly+16).toFixed(1)}" text-anchor="middle" style="paint-order:stroke;stroke:#fff;stroke-width:4px;stroke-linejoin:round">${q.o} · 모터시험 ${q.t}</text>`);
  }
  // 서보
  const sv=(y,x,t,dx,dy)=>{v.rect(y-12,x-8,y+12,x+8,'esc'); v.note(y+(dx>0?12:-12),x,dx,dy,t);};
  const xSvA=W.xLE+0.45*W.chord(W.ail.ym), xSvT=T.xFinLE+0.35*T.cfr;
  const ySvE=T.ySvE||root.WIRING_ELEV_SERVO_Y||154, xSvE=(T.xStabRod||T.xs+0.3*T.ch)+20;   // 승강타 서보 R/L (수평판 R/L, iface_tail.servo_sites)
  sv(-W.ail.ym,xSvA,so('ailL')+' 왼 보조익',-40,60); sv(W.ail.ym,xSvA,so('ailR')+' 오른 보조익',40,60);
  sv(-ySvE,xSvE,so('eleL')+' 왼 승강타',-60,40); sv(ySvE,xSvE,so('eleR')+' 오른 승강타',60,40);
  sv(-W.yb,xSvT,so('rudL')+' 왼 방향타',-70,4); sv(W.yb,xSvT,so('rudR')+' 오른 방향타',60,0);
  // CG·치수
  v.line(-W.b/2-40,A.xCG,W.b/2+40,A.xCG,'cl'); v.cg(0,A.xCG);
  v.dimV(W.yb,L.xf,W.yb,L.xr,W.yb+L.R+v.pv(40),'앞뒤 모터 '+(2*L.d)+' (CG ± '+L.d+')');
  v.txt(W.b/2+40,A.xCG,'CG x='+A.xCG,{a:'end',dy:-12,c:'lbls'});
  return v.svg();
}

/* 3-2 속도 띠 + 천이 그래프 */
function drawSpeeds(G,N){
  const W=1100,H=490, A=G.aero;
  const vTop=Math.ceil(Math.max(G.spar.VD,N.vMax)+2);
  const x0=60,x1=W-30, X=v=>x0+(x1-x0)*v/vTop;
  let s=`<svg class="dwg" viewBox="0 0 ${W} ${H}" style="max-width:${W}px" xmlns="http://www.w3.org/2000/svg"><text class="ttl" x="14" y="24">대기속도 띠 (m/s) — 설계에서 나온 파라미터 위치</text>`;
  const yb=50,hb=34;
  const band=(a,b,fill,t)=>{s+=`<rect x="${X(a).toFixed(1)}" y="${yb}" width="${Math.max(0,X(b)-X(a)).toFixed(1)}" height="${hb}" fill="${fill}"/>`; if(t) s+=`<text class="lbls" x="${((X(a)+X(b))/2).toFixed(1)}" y="${yb+hb/2+1}" text-anchor="middle" dominant-baseline="middle">${t}</text>`;};
  band(0,N.vAssist,'#fde68a','리프트 모터 지원 영역');
  band(N.vAssist,N.vMin,'#fef3c7','');
  band(N.vMin,N.vMax,'#dcfce7','고정익 정상 비행 범위');
  band(N.vMax,G.spar.VD,'#fee2e2','');
  band(G.spar.VD,vTop,'#fecaca','');
  for(let v=0;v<=vTop;v+=2){ s+=`<line x1="${X(v).toFixed(1)}" y1="${yb+hb}" x2="${X(v).toFixed(1)}" y2="${yb+hb+6}" stroke="#64748b"/><text class="lbls" x="${X(v).toFixed(1)}" y="${yb+hb+18}" text-anchor="middle">${v}</text>`; }
  const mk=[[N.Vs,'Vs '+nf(N.Vs,1),'#b91c1c',0],[N.vAssist,'Q_ASSIST_SPEED '+N.vAssist,'#b45309',1],[N.vMin,'AIRSPEED_MIN '+N.vMin,'#15803d',2],[A.Vtr,'천이완료 1.3Vs '+nf(A.Vtr,1),'#475569',3],[N.vTrim,'AIRSPEED_CRUISE '+N.vTrim,'#1d4ed8',0],[N.vMax,'AIRSPEED_MAX '+N.vMax,'#15803d',1],[G.spar.VD,'설계 급강하 V_D '+G.spar.VD,'#b91c1c',2]];
  mk.sort((a,b)=>a[0]-b[0]); const lvEnd=[];
  mk.forEach(q=>{ const w=[...q[1]].reduce((a,ch)=>a+(/[ᄀ-￿]/.test(ch)?12.5:7.2),0)+10, xa=X(q[0])-w/2; let lv=0; while(lvEnd[lv]!=null&&lvEnd[lv]>xa) lv++; lvEnd[lv]=xa+w; q[3]=lv; });
  mk.forEach(([v,t,col,lv])=>{ const yy=yb+hb+34+lv*17; s+=`<line x1="${X(v).toFixed(1)}" y1="${yb-4}" x2="${X(v).toFixed(1)}" y2="${yy-6}" stroke="${col}" stroke-width="1.6"/><text x="${X(v).toFixed(1)}" y="${yy+4}" text-anchor="middle" font-size="12.5" font-weight="700" fill="${col}" paint-order="stroke" stroke="#fff" stroke-width="3">${ex(t)}</text>`; });
  // 천이 그래프
  const gy0=230, gy1=H-46, gx0=70, gx1=640;
  const tEnd=Math.max(8,(isFinite(N.tCr)?N.tCr:N.series[N.series.length-1][0])+N.transMs/1000*0.3+2);
  const TX=t=>gx0+(gx1-gx0)*t/tEnd, VY=v=>gy1-(gy1-gy0)*v/(N.vMax+2);
  s+=`<text class="ttl" x="${gx0-50}" y="${gy0-14}" style="font-size:14px">① 천이 (호버 → 비행기): 시간–대기속도 추정</text>`;
  s+=`<rect x="${gx0}" y="${gy0}" width="${gx1-gx0}" height="${gy1-gy0}" fill="#f8fafc" stroke="#cbd5e1"/>`;
  for(let v=0;v<=N.vMax+2;v+=4) s+=`<line x1="${gx0}" y1="${VY(v).toFixed(1)}" x2="${gx1}" y2="${VY(v).toFixed(1)}" stroke="#e2e8f0"/><text class="lbls" x="${gx0-6}" y="${VY(v).toFixed(1)}" text-anchor="end" dominant-baseline="middle">${v}</text>`;
  const tStep=tEnd>30?10:(tEnd>12?5:2);
  for(let t=0;t<=tEnd;t+=tStep) s+=`<text class="lbls" x="${TX(t).toFixed(1)}" y="${gy1+15}" text-anchor="middle">${t}s</text>`;
  [[N.vAssist,'#b45309'],[N.vMin,'#15803d'],[N.vTrim,'#1d4ed8']].forEach(([v,c])=>{s+=`<line x1="${gx0}" y1="${VY(v).toFixed(1)}" x2="${gx1}" y2="${VY(v).toFixed(1)}" stroke="${c}" stroke-dasharray="6 4"/>`;});
  const pts=N.series.filter(q=>q[0]<=tEnd).map(q=>TX(q[0]).toFixed(1)+','+VY(q[1]).toFixed(1));
  if(isFinite(N.tCr)) pts.push(TX(tEnd).toFixed(1)+','+VY(N.vTrim).toFixed(1));
  s+=`<polyline points="${pts.join(' ')}" fill="none" stroke="#0f172a" stroke-width="2.6"/>`;
  if(N.transOK){
    const ta=N.tAcc, tb=Math.min(tEnd,ta+N.transMs/1000);
    s+=`<rect x="${TX(ta).toFixed(1)}" y="${gy0}" width="${(TX(tb)-TX(ta)).toFixed(1)}" height="${gy1-gy0}" fill="#7c3aed" fill-opacity=".08"/>`;
    s+=`<line x1="${TX(ta).toFixed(1)}" y1="${gy0}" x2="${TX(ta).toFixed(1)}" y2="${gy1}" stroke="#15803d" stroke-width="1.4"/>`;
    s+=`<text class="lbl" x="${(TX(ta)+4).toFixed(1)}" y="${gy0+16}">MIN 도달 ${nf(ta,1)} s · ${nf(N.dAcc)} m</text>`;
    s+=`<text class="lbls" x="${((TX(ta)+TX(tb))/2).toFixed(1)}" y="${gy0+36}" text-anchor="middle">리프트 모터 서서히 정지 (Q_TRANSITION_MS ${N.transMs/1000} s)</text>`;
  } else s+=`<text class="clrtr" x="${(gx0+gx1)/2}" y="${(gy0+gy1)/2}" text-anchor="middle">푸셔 추력 부족: AIRSPEED_MIN 에 도달 못 함 (최고 ${nf(N.vReach,1)} m/s)</text>`;
  s+=`<text class="lbls" x="${gx0+6}" y="${gy1-8}">처음 가속도 ≈ ${nf(N.a0,2)} m/s² (푸셔 정추력 ${nf(G.parts.Tp,1)} N, 피치속도 ${nf(N.Vpitch,1)} m/s)</text>`;
  // 역천이
  const hx0=720,hx1=W-30, tE2=N.tDec*1.25, TX2=t=>hx0+(hx1-hx0)*t/tE2;
  s+=`<text class="ttl" x="${hx0-40}" y="${gy0-14}" style="font-size:14px">② 역천이 (비행기 → 호버)</text>`;
  s+=`<rect x="${hx0}" y="${gy0}" width="${hx1-hx0}" height="${gy1-gy0}" fill="#f8fafc" stroke="#cbd5e1"/>`;
  for(let v=0;v<=N.vMax+2;v+=4) s+=`<line x1="${hx0}" y1="${VY(v).toFixed(1)}" x2="${hx1}" y2="${VY(v).toFixed(1)}" stroke="#e2e8f0"/>`;
  s+=`<polyline points="${TX2(0).toFixed(1)},${VY(N.vTrim).toFixed(1)} ${TX2(N.tDec).toFixed(1)},${VY(0).toFixed(1)} ${TX2(tE2).toFixed(1)},${VY(0).toFixed(1)}" fill="none" stroke="#0f172a" stroke-width="2.6"/>`;
  s+=`<text class="lbl" x="${(hx0+hx1)/2}" y="${gy0+18}" text-anchor="middle">Q_TRANS_DECEL ${N.decel} m/s² → ${nf(N.tDec,1)} s · ${nf(N.dDec)} m</text>`;
  for(let t=0;t<=tE2;t+=2) s+=`<text class="lbls" x="${TX2(t).toFixed(1)}" y="${gy1+15}" text-anchor="middle">${t}s</text>`;
  s+=`<text class="lbls" x="${(gx0+gx1)/2}" y="${H-10}" text-anchor="middle">점선: 주황 Q_ASSIST · 초록 MIN · 파랑 CRUISE — 실제 값은 첫 천이 로그(ARSP.Airspeed)로 확인</text>`;
  return s+'</svg>';
}

/* 3-3 시험장 배치 (m) */
function drawField(G,N){
  const W=1100,H=228, dA=N.transOK?N.dAcc:40, dR=N.transOK?N.dRamp:40, dC=100, dD=N.dDec;
  const total=dA+dR+dC+dD, x0=90, x1=W-60, sc=(x1-x0)/(total+20), X=m=>x0+m*sc, yL=86;
  let s=`<svg class="dwg" viewBox="0 0 ${W} ${H}" style="max-width:${W}px" xmlns="http://www.w3.org/2000/svg"><text class="ttl" x="14" y="24">첫 천이 비행 직선 경로 (위에서, 단위 m) — 필요한 직선 길이 ≈ ${N.fieldLen} m</text>`;
  const seg=(a,b,col,t1,t2)=>{s+=`<rect x="${X(a).toFixed(1)}" y="${yL-14}" width="${(X(b)-X(a)).toFixed(1)}" height="28" fill="${col}" stroke="#334155"/><text class="lbl" x="${((X(a)+X(b))/2).toFixed(1)}" y="${yL-26}" text-anchor="middle">${ex(t1)}</text><text class="dimt" x="${((X(a)+X(b))/2).toFixed(1)}" y="${yL+1}" text-anchor="middle" dominant-baseline="middle">${ex(t2)}</text>`;};
  seg(0,dA,'#fde68a','가속 (리프트+푸셔)',nf(dA)+' m');
  seg(dA,dA+dR,'#ede9fe','리프트 정지 중',nf(dR)+' m');
  seg(dA+dR,dA+dR+dC,'#dcfce7','고정익 직선 (FBWA)',dC+' m');
  seg(dA+dR+dC,total,'#dbeafe','역천이 감속 (QHOVER)',nf(dD)+' m');
  s+=`<circle cx="${X(0)}" cy="${yL}" r="9" fill="#0f172a"/><text class="lbl" x="${X(0)}" y="${yL+30}" text-anchor="middle">이륙·호버 30 m</text>`;
  s+=`<circle cx="${X(total).toFixed(1)}" cy="${yL}" r="9" fill="#1d4ed8"/><text class="lbl" x="${X(total).toFixed(1)}" y="${yL+30}" text-anchor="middle">정지 → QLAND</text>`;
  s+=`<path d="M${X(-4)} ${yL}l-14 -7v14z" fill="#0f172a"/><text class="lbls" x="${X(0)-24}" y="${yL-6}" text-anchor="end">바람 ←</text><text class="lbls" x="${X(0)-24}" y="${yL+10}" text-anchor="end">(맞바람 쪽)</text>`;
  const pX=X(dA+dR*0.5), pY=yL+80;
  s+=`<circle cx="${pX.toFixed(1)}" cy="${pY}" r="8" fill="#b91c1c"/><text class="lbl" x="${(pX+14).toFixed(1)}" y="${pY}" dominant-baseline="middle">조종자 (경로에서 옆으로 30 m 이상, 경로 쪽으로 비행하지 않기)</text>`;
  s+=`<line x1="${pX.toFixed(1)}" y1="${pY-10}" x2="${pX.toFixed(1)}" y2="${yL+16}" stroke="#b91c1c" stroke-dasharray="4 4"/>`;
  s+=`<text class="lbls" x="${x0}" y="${H-14}">고정익 선회 반경 (30° 경사, 순항 ${N.vTrim} m/s) ≈ ${nf(N.r30)} m → 로이터 반경 WP_LOITER_RAD ${N.loiterR} m · 펜스 반경 ${Math.max(300,up(3*N.fieldLen,50))} m</text>`;
  return s+'</svg>';
}

/* 측면 외형 (공용) */
function sideBody(v,G,opt){
  opt=opt||{}; const Fu=G.fus,W=G.wing,B=G.boom,L=G.lift,T=G.tail,P=G.push; const tr=opt.tr||(q=>q);
  const top=[],bot=[]; for(let x=0;x<=Fu.L;x+=6){top.push([x,Fu.ztAt(x)]);bot.push([x,Fu.zbAt(x)]);} top.push([Fu.L,Fu.ztAt(Fu.L)]); bot.push([Fu.L,Fu.zbAt(Fu.L)]);
  v.pl(top.concat(bot.reverse()).map(tr),'fus',true);
  v.pl(W.sec(0).pts.map(tr),'wing',true);
  v.pl([[B.x0,B.z-B.r],[B.x1,B.z-B.r],[B.x1,B.z+B.r],[B.x0,B.z+B.r]].map(tr),'boom',true);
  v.pl([[T.xFinLE,B.z+B.r],[T.xFinTE,B.z+B.r],[T.xFinTE,T.zFinTop],[T.xs,T.zFinTop]].map(tr),'tail',true);
  if(T.type==='pi') v.pl([[T.xs,T.zStabUnder],[T.xs+T.ch,T.zStabUnder],[T.xs+T.ch,T.zStabUnder+T.tS],[T.xs,T.zStabUnder+T.tS]].map(tr),'tail',true);
  for(const xm of[L.xf,L.xr]){ v.pl([[xm-L.motorD/2,B.z+B.r],[xm+L.motorD/2,B.z+B.r],[xm+L.motorD/2,L.zProp-4],[xm-L.motorD/2,L.zProp-4]].map(tr),'motor',true); v.pl([[xm-L.R,L.zProp],[xm+L.R,L.zProp]].map(tr),'propl'); }
  v.pl([[P.x,P.z-P.R],[P.x,P.z+P.R]].map(tr),'propl');
  const gr=Fu.gear;
  if(gr.type==='arch') for(const xg of[gr.x1,gr.x2]) v.pl([[xg,Fu.zbAt(xg)],[xg,gr.zG]].map(tr),'gear');
  else for(const xg of[L.xf,L.xr]) v.pl([[xg,B.z-B.r],[xg,gr.zG]].map(tr),'gear');
}

/* 3-4 테더 호버 */
function drawTether(G,N){
  const Fu=G.fus,B=G.boom,L=G.lift,A=G.aero,gr=Fu.gear;
  const h=N.tether.h*1000;                 // 줄이 팽팽해질 때 기어 바닥 높이 mm
  const lift=h;                            // 기체를 h 만큼 올린 상태로 그림
  const zGround=gr.zG, u0=Math.min(L.xf-L.R,0)-160, u1=Math.max(B.x1,L.xr+L.R)+160;
  const v=new V({u0,u1,v0:zGround-150,v1:G.zTop+lift+60,W:900,pad:{l:20,r:20,t:50,b:20},title:'호버 시험 리그 — 가운데 줄 1개 (옆에서, 줄 길이로 최대 높이 제한)'});
  v.line(u0+10,zGround,u1-10,zGround,'ground');
  sideBody(v,G,{tr:q=>[q[0],q[1]+lift]});
  const xa=A.xCG, zHook=Fu.zbAt(xa)+lift;  // 동체 바닥 CG 바로 아래 고리 (배터리 트레이 볼트/하드포인트)
  v.add(`<line x1="${v.X(xa).toFixed(1)}" y1="${v.Y(zHook).toFixed(1)}" x2="${v.X(xa).toFixed(1)}" y2="${v.Y(zGround-40).toFixed(1)}" stroke="#b91c1c" stroke-width="2.6"/>`);
  v.circ(xa,zHook,8,'node');
  v.rect(xa-90,zGround-40,xa+90,zGround-120,'box'); v.txt(xa,zGround-80,'땅 박기 말뚝 또는 추 ≥ '+N.tether.anchorKg+' kg',{c:'lbls'});
  v.note(xa,zHook,60,-30,'CG 아래 고리 (동체 바닥 하드포인트)');
  v.note(xa,(zHook+zGround)/2,-60,0,'줄 1개 (붐 끝에 묶지 않음)');
  v.dimV(L.xr+L.R+50,zGround,L.xr+L.R+50,gr.zG+lift,L.xr+L.R+80,'최대 '+nf(h)+' mm');
  v.txt((u0+u1)/2,zGround-140,'줄: 파단강도 ≥ '+N.tether.line+' N (리프트 최대추력 합 '+nf(4*N.Tlift,0)+' N × 3) · 팽팽할 때 기어 바닥 '+nf(h)+' mm · 줄은 프롭 원 밖으로 지나가게',{c:'lbls'});
  return v.svg();
}

/* 3-4b 모터 1개 추력대 (주방 저울) — 프롭을 거꾸로 달아 바람을 위로 보내면 추력이 저울을 누름 */
function drawStand(G,N){
  const L=G.lift, D=L.D, H=Math.max(D,300);
  const W=760,Hs=430, sc=Math.min(0.55,300/(H+180)), x0=230, yG=Hs-50;
  const X=u=>x0+u*sc, Y=z=>yG-z*sc;
  let s=`<svg class="dwg" viewBox="0 0 ${W} ${Hs}" style="max-width:${W}px" xmlns="http://www.w3.org/2000/svg"><text class="ttl" x="14" y="24">T0 추력대 — 모터 1개, 저울 위 (옆에서)</text>`;
  s+=`<line x1="20" y1="${yG}" x2="${W-20}" y2="${yG}" stroke="#334155" stroke-width="2"/>`;
  s+=`<rect x="${X(-140)}" y="${Y(40)}" width="${280*sc}" height="${40*sc}" fill="#e2e8f0" stroke="#334155"/><text class="lbls" x="${X(0)}" y="${Y(20)}" text-anchor="middle" dominant-baseline="middle">저울 (≥ 5 kg, 1 g)</text>`;
  s+=`<rect x="${X(-110)}" y="${Y(52)}" width="${220*sc}" height="${12*sc}" fill="#94a3b8"/>`;
  s+=`<rect x="${X(-12)}" y="${Y(52+H)}" width="${24*sc}" height="${H*sc}" fill="#cbd5e1" stroke="#334155"/>`;
  const zM=52+H; s+=`<rect x="${X(-L.motorD/2)}" y="${Y(zM+40)}" width="${L.motorD*sc}" height="${40*sc}" fill="#475569"/>`;
  s+=`<line x1="${X(-D/2)}" y1="${Y(zM+48)}" x2="${X(D/2)}" y2="${Y(zM+48)}" stroke="#7c3aed" stroke-width="4"/>`;
  for(const u of[-0.3*D,0,0.3*D]) s+=`<path d="M${X(u)} ${Y(zM+60)}v${-50}" stroke="#0ea5e9" stroke-width="2" fill="none"/><path d="M${X(u)-6} ${Y(zM+60)-44}l6 -12l6 12z" fill="#0ea5e9"/>`;
  s+=`<text class="lbls" x="${X(D/2)+10}" y="${Y(zM+90)}">바람 ↑ (프롭 거꾸로·역회전)</text>`;
  s+=`<path d="M${X(0)+40} ${Y(zM)}v40" stroke="#b91c1c" stroke-width="3"/><path d="M${X(0)+34} ${Y(zM)+34}l6 12l6 -12z" fill="#b91c1c"/><text class="lbls" x="${X(0)+52}" y="${Y(zM)+30}" fill="#b91c1c">추력 T → 저울 값 증가</text>`;
  s+=`<line x1="${X(-D/2)-30}" y1="${Y(52)}" x2="${X(-D/2)-30}" y2="${Y(zM+48)}" stroke="#64748b"/><text class="lbls" x="${X(-D/2)-36}" y="${(Y(52)+Y(zM+48))/2}" text-anchor="end">≥ ${nf(H)} mm (≥ 1 D)</text>`;
  s+=`<text class="lbls" x="14" y="${Hs-18}">저울 영점 후 스로틀별 읽기 = 추력(g). 기둥·받침은 저울에 클램프, 사람은 프롭 회전면 밖 · 보안경.</text>`;
  return s+'</svg>';
}

/* 3-5 저울 2개로 CG 측정 */
function drawCG(G,N){
  const Fu=G.fus,B=G.boom,L=G.lift,A=G.aero,W=G.wing,gr=Fu.gear,S=N.sGear;
  const u0=Math.min(L.xf-L.R,0)-60, u1=Math.max(B.x1,L.xr+L.R)+60;
  const v=new V({u0,u1,v0:gr.zG-170,v1:G.zTop+40,W:1100,pad:{l:20,r:20,t:50,b:30},title:'무게중심(CG) 측정 — 저울 2개 (옆에서, 수평)'});
  // CG 허용 띠
  v.add(`<rect x="${v.X(N.cgLo).toFixed(1)}" y="${v.Y(G.zTop+10).toFixed(1)}" width="${Math.max(2,(N.cgHi-N.cgLo)*v.s).toFixed(1)}" height="${((G.zTop+10-(gr.zG-60))*v.s).toFixed(1)}" fill="#16a34a" fill-opacity=".14"/>`);
  sideBody(v,G);
  v.line(u0+10,gr.zG-62,u1-10,gr.zG-62,'ground');
  for(const [x,lab] of[[S.x1,'저울 1 (앞) W1'],[S.x2,'저울 2 (뒤) W2']]){
    v.rect(x-70,gr.zG,x+70,gr.zG-60,'box'); v.txt(x,gr.zG-30,lab,{c:'lbl'});
    v.add(`<path d="M${v.X(x)-6} ${v.Y(gr.zG)-14}L${v.X(x)} ${v.Y(gr.zG)}L${v.X(x)+6} ${v.Y(gr.zG)-14}Z" fill="#92400e"/>`);
  }
  v.line(A.xCG,gr.zG-60,A.xCG,G.zTop+10,'cl'); v.cg(A.xCG,(Fu.zbMin+Fu.zSad)/2,'목표 CG');
  v.dimH(0,gr.zG,S.x1,gr.zG,gr.zG-95,'x1 = '+S.x1);
  v.dimH(S.x1,gr.zG,S.x2,gr.zG,gr.zG-130,'l = '+(S.x2-S.x1));
  v.dimH(0,G.zTop,A.xCG,G.zTop,G.zTop+25,'목표 '+A.xCG);
  v.note(N.cgHi,G.zTop-10,40,-14,'허용 '+nf(N.cgLo)+' ~ '+nf(N.cgHi)+' (초록 띠)');
  v.note(0,Fu.st[0].zt,24,-52,'x = 0 (코 끝)');
  return v.svg();
}

/* 3-6 기울여서 z_CG 측정 */
function drawTilt(G,N){
  const Fu=G.fus,gr=Fu.gear,S=N.sGear, l=S.x2-S.x1, th=8*Math.PI/180, hRaise=Math.round(l*Math.sin(th));
  const c=Math.cos(th), sn=Math.sin(th), x0=S.x1, z0=gr.zG;
  const tr=q=>{const dx=q[0]-x0,dz=q[1]-z0; return [x0+dx*c-dz*sn, z0+dx*sn+dz*c];};
  const legs=gr.type!=='arch', Bm=G.boom;
  const u0=-60, u1=(legs?Math.max(Fu.L,S.x2*c):Fu.L)+90;
  const zMaxT=Math.max(...Array.from({length:41},(_,i)=>tr([Fu.L*i/40,Fu.ztAt(Fu.L*i/40)])[1]),legs?tr([S.x2,Bm.z+Bm.r])[1]:-1e9);
  const v=new V({u0,u1,v0:gr.zG-90,v1:zMaxT+30,W:760,pad:{l:20,r:20,t:46,b:20},title:'수직 CG (선택) — 뒤를 들어 기울이기'});
  const top=[],bot=[]; for(let x=0;x<=Fu.L;x+=8){top.push([x,Fu.ztAt(x)]);bot.push([x,Fu.zbAt(x)]);}
  v.pl(top.concat(bot.reverse()).map(tr),'fus',true);
  if(legs) v.pl([[Bm.x0,Bm.z-Bm.r],[S.x2+30,Bm.z-Bm.r],[S.x2+30,Bm.z+Bm.r],[Bm.x0,Bm.z+Bm.r]].map(tr),'boom',true);
  const p1=tr([S.x1,gr.zG]), p2=tr([S.x2,gr.zG]);
  for(const xg of[S.x1,S.x2]) v.pl([[xg,gr.type==='arch'?Fu.zbAt(xg):G.boom.z-G.boom.r],[xg,gr.zG]].map(tr),'gear');
  v.line(u0+5,z0-50,u1-5,z0-50,'ground');
  v.rect(p1[0]-45,z0,p1[0]+45,z0-50,'box'); v.txt(p1[0],z0-25,'W1′',{c:'lbls'});
  v.rect(p2[0]-45,p2[1],p2[0]+45,z0-50,'box'); v.txt(p2[0],(p2[1]+z0-50)/2,'W2′ (받침 '+hRaise+' mm)',{c:'lbls'});
  v.line(p1[0],p1[1],p2[0],p2[1],'cl');
  v.dimV(p2[0]+70,z0,p2[0]+70,p2[1],p2[0]+90,'h');
  v.txt(p1[0]+80,z0+18,'θ = asin(h / l)',{a:'start',c:'lbls'});
  return v.svg();
}

/* ---------------------------------------------------------------------
   4. 계산기 (인라인 oninput → window.flightCalc)
   --------------------------------------------------------------------- */
function flightCalc(el){
  const R=el.closest('[data-fc]'); if(!R) return; const P=JSON.parse(R.getAttribute('data-p')); const kind=R.getAttribute('data-fc');
  const val=k=>{const e=R.querySelector('[data-k="'+k+'"]'); const x=e?parseFloat(e.value):NaN; return isFinite(x)?x:NaN;};
  const out=(k,h)=>{const e=R.querySelector('[data-o="'+k+'"]'); if(e) e.innerHTML=h;};
  const badge=(st,t)=>'<span class="st '+st+'">'+t+'</span>';
  const f=(v,d)=>isFinite(v)?Number(v).toFixed(d||0):'—';
  const vAs=(vs)=>{ const mn=Math.ceil(1.3*vs); return {mn,as:Math.min(mn-1,Math.max(Math.ceil(1.05*vs),mn-3))}; };
  if(kind==='thr'){   // T0 추력대 → 실측 최대추력으로 호버 스로틀·추력비
    const tg=val('tg'), m=val('m')||P.m, e=P.expo;
    if(!(tg>0)){ out('r','—'); return; }
    const kV=P.kV||1, T=tg/1000*9.81, fr=(m*9.81/4)/T, tw=1/fr, frL=fr/kV, lm=0.9*(1-e)+e*0.81, a=P.s0+(P.s1-P.s0)*(e>0?(-(1-e)+Math.sqrt((1-e)*(1-e)+4*e*Math.min(1,frL/lm)))/(2*e):frL);   // 저울 추력은 공칭 전압 기준 → 학습값은 4.2 V/셀 기준 (÷kV)
    out('r','모터 1개 '+f(T,1)+' N (설계 '+f(P.T,1)+' N, '+(T/P.T>=1?'+':'')+f((T/P.T-1)*100)+' %) → 추력/무게 '+f(tw,2)+' · 예상 Q_M_THST_HOVER '+f(frL,2)+' (4.2 V/셀 기준) · 호버 출력(RCOU, 셀 3.8 V) 약 '+f(100*a)+' % '+badge(tw>=2.0?'g':(tw>=1.7?'a':'r'),tw>=2.0?'GO (요구 ≥ 2.0)':(tw>=1.7?'주의: 요구 2.0 미달':'NO-GO')));
    return;
  }
  if(kind==='boom'){  // 붐 두드림 fn + 호버 1P 비교
    const a=[val('f1'),val('f2'),val('f3')].filter(x=>x>0), rpm=val('rpm'), rpmMin=val('rmin');
    if(!a.length){ out('fn','—'); out('ratio','—'); out('spin','—'); return; }
    const fn=a.reduce((s,x)=>s+x,0)/a.length, spread=a.length>1?(Math.max(...a)-Math.min(...a))/fn:0;
    out('fn','평균 '+f(fn,1)+' Hz (설계 '+f(P.fn,1)+' Hz, '+(fn/P.fn>=1?'+':'')+f((fn/P.fn-1)*100)+' %) · 산포 '+f(spread*100,1)+' % '+badge(spread<=0.05?'g':'a',spread<=0.05?'반복성 양호':'다시 측정'));
    const f1=(rpm>0?rpm:P.rpmHov)/60, r=f1/fn, ok=r>=1.4||1/r>=1.25, warn=r>=1.15||1/r>=1.1;
    out('ratio','호버 1P '+f(f1,1)+' Hz'+(rpm>0?' (실측)':' (설계 추정)')+' ÷ fn = '+f(r,2)+' '+badge(ok?'g':(warn?'a':'r'),ok?'GO (≥ 1.4 또는 ≤ 0.8)':(warn?'주의: 노치 필수·스풀업 빨리':'NO-GO: 붐 보강 (Ø25/23 이상)')));
    if(rpmMin>0){ const fs=rpmMin/60, rs=fs/fn; out('spin','Q_M_SPIN_MIN 회전 1P '+f(fs,1)+' Hz ÷ fn = '+f(rs,2)+' '+badge(rs>=1.15?'g':'a',rs>=1.15?'비행 중엔 공진 아래로 안 내려감':'비행 중 공진 통과 → SPIN_MIN 올리거나 붐 보강')); } else out('spin','—');
    return;
  }
  if(kind==='align'){ // 프롭 끝 높이 → 모터 기울기
    const D=P.D; let all=[], okAll=true;
    for(let i=1;i<=4;i++){
      const hi=val('i'+i), ho=val('o'+i), hf=val('f'+i), hr=val('r'+i);
      if(!(isFinite(hi)&&isFinite(ho))){ out('a'+i,'—'); continue; }
      const out_=Math.asin(cl((hi-ho)/D,-1,1))*180/Math.PI, fa=(isFinite(hf)&&isFinite(hr))?Math.asin(cl((hr-hf)/D,-1,1))*180/Math.PI:NaN;
      const ok1=Math.abs(out_-P.tilt)<=0.5, ok2=!isFinite(fa)||Math.abs(fa)<=0.5; okAll=okAll&&ok1&&ok2; all.push(out_);
      out('a'+i,'바깥 '+f(out_,2)+'° '+badge(ok1?'g':'r',ok1?'OK':'고침')+(isFinite(fa)?' · 앞뒤 '+f(fa,2)+'° '+badge(ok2?'g':'r',ok2?'OK':'고침'):''));
    }
    if(all.length>=2){ const sp=Math.max(...all)-Math.min(...all); out('sum','4개 바깥 기울기 차이 '+f(sp,2)+'° '+badge(sp<=0.5&&okAll?'g':'r',sp<=0.5&&okAll?'GO':'NO-GO — 지그로 다시 뚫기/심')); } else out('sum','—');
    return;
  }
  if(kind==='yaw'){   // 호버 로그 RCOU 평균 → 요·CG 치우침
    const c=[val('c5'),val('c6'),val('c7'),val('c8')], yo=val('yo');
    if(c.every(x=>x>0)){
      const ccw=(c[0]+c[1])/2, cw=(c[2]+c[3])/2, front=(c[0]+c[2])/2, rear=(c[1]+c[3])/2, right=(c[0]+c[3])/2, left=(c[1]+c[2])/2, span=P.pwmMax-P.pwmMin;
      const dy=(ccw-cw)/span*100, dp=(front-rear)/span*100, dr=(right-left)/span*100;
      out('rc','반시계(M1·M2) − 시계(M3·M4) = '+f(dy,1)+' % '+badge(Math.abs(dy)<=5?'g':(Math.abs(dy)<=10?'a':'r'),Math.abs(dy)<=5?'요 균형':(dy>0?'반시계 프롭이 더 일함 = 시계 방향 요 토크로 버티는 중 (반시계로 도는 성분: 기울기·바람 확인)':'시계 프롭이 더 일함 = 반시계 요 토크로 버티는 중 (기울기·바람 확인)'))+
        ' · 앞 − 뒤 '+f(dp,1)+' % '+badge(Math.abs(dp)<=5?'g':'a',Math.abs(dp)<=5?'CG OK':(dp>0?'CG 앞쪽':'CG 뒤쪽'))+' · 오른 − 왼 '+f(dr,1)+' % '+badge(Math.abs(dr)<=5?'g':'a',Math.abs(dr)<=5?'좌우 OK':'좌우 치우침'));
    } else out('rc','—');
    if(isFinite(yo)) out('yo','RATE.YOut 평균 '+f(yo,3)+' '+badge(Math.abs(yo)<=0.05?'g':(Math.abs(yo)<=0.1?'a':'r'),Math.abs(yo)<=0.05?'양호':(Math.abs(yo)<=0.1?'한계 근처':'문서 기준 0.1 초과 — 모터 정렬 다시'))); else out('yo','—');
    return;
  }
  if(kind==='parts'){
    let m=0,mx=0,mV=0,nMeas=0,mBat=NaN;
    P.items.forEach((q,i)=>{ const w=val('w'+i), g=isFinite(w)?w:q.g; if(isFinite(w)) nMeas++; if(q.c==='B'){mBat=g; return;} m+=g; mx+=g*q.x; if(q.c==='V') mV+=g; out('d'+i,isFinite(w)?(w-q.g>=0?'+':'')+f(w-q.g)+' g ('+(w-q.g>=0?'+':'')+f((w/q.g-1)*100)+' %)':''); });
    const tot=m+mBat, xBat=(P.xCG*tot-mx)/mBat;
    out('tot',f(tot)+' g'); out('cnt',nMeas+' / '+P.items.length);
    out('vtol',f(tot/1000,2)+' kg'); out('plane',f((tot-mV)/1000,2)+' kg');
    const okB=xBat>=P.xBatMin&&xBat<=P.xBatMax;
    out('xbat',f(xBat)+' mm '+badge(okB?'g':'r',okB?'베이 안':'베이 밖'));
    out('ratio',f(tot/P.mIn,3)+' × 입력 '+badge(Math.abs(tot/P.mIn-1)<=0.05?'g':(Math.abs(tot/P.mIn-1)<=0.15?'a':'r'),Math.abs(tot/P.mIn-1)<=0.05?'일치':'차이'));
    return;
  }
  if(kind==='cg'){
    const w1=val('w1'), w2=val('w2'), wb=val('wb');
    const m=w1+w2; if(!(m>0)){['m','x','dx','sm','bat','vs','hov','go'].forEach(k=>out(k,'—')); return;}
    const x=P.x1+w2*(P.x2-P.x1)/m, dx=x-P.xCG, sm=(P.xNP-x)/P.MAC;
    const mb=isFinite(wb)&&wb>0?wb:P.mBat;
    const inBand=x>=P.cgLo&&x<=P.cgHi;
    out('m',f(m)+' g ('+f(m/1000,2)+' kg, 입력 '+P.mIn+' kg 대비 '+(m/1000/P.mIn>=1?'+':'')+f((m/1000/P.mIn-1)*100,1)+' %)');
    out('x',f(x,1)+' mm '+badge(inBand?'g':'r',inBand?'허용 범위 안':'범위 밖'));
    out('dx',(dx>=0?'+':'')+f(dx,1)+' mm ('+(dx>0?'목표보다 뒤':'목표보다 앞')+')');
    out('sm',f(sm*100,1)+' %MAC '+badge(sm>=0.10&&sm<=0.22?'g':(sm>=0.05&&sm<=0.28?'a':'r'),sm<0.05?'불안정 위험':(sm>0.22?'기수 무거움':'양호')));
    const mv=-dx*m/mb; out('bat','배터리를 '+(Math.abs(mv)<1?'그대로':(mv<0?'앞(코 쪽)으로 ':'뒤로 ')+f(Math.abs(mv))+' mm')+' (배터리 '+f(mb)+' g 기준)');
    const vs=P.Vs*Math.sqrt(m/1000/P.mIn), q=vAs(vs); out('vs','실속 '+f(vs,2)+' m/s → AIRSPEED_MIN '+q.mn+' · Q_ASSIST_SPEED '+q.as);
    const hov=(m/1000*9.81/4)/P.Tmax; const shareW=(1+Math.abs(dx)/P.d)/4*m/1000*9.81, hw=P.Tmax/shareW;
    out('hov','호버 스로틀(추력) '+f(hov,2)+' · 가장 무거운 모터 여유 '+f(hw,2)+' 배 '+badge(hw>=1.7?'g':(hw>=1.5?'a':'r'),hw>=1.7?'충분':'부족'));
    out('go',inBand&&sm>=0.10&&sm<=0.22&&hw>=1.7?badge('g','GO — 다음 단계 진행'):badge('r','NO-GO — 아래 “고칠 것” 표 참고'));
    return;
  }
  if(kind==='tilt'){
    const w2=val('w2'), w2t=val('w2t'), h=val('h'), m=val('m');
    if(!(m>0&&h>0&&isFinite(w2)&&isFinite(w2t))){out('z','—');return;}
    const th=Math.asin(Math.min(0.99,h/P.l)), hc=P.l*(w2-w2t)/(m*Math.tan(th)), z=P.zG+hc;
    out('z','z_CG ≈ '+f(z,1)+' mm (추력선 z '+f(P.zThr,1)+', 차이 '+f(z-P.zThr,1)+' mm) '+badge(Math.abs(z-P.zThr)<=P.dzOK?'g':'a',Math.abs(z-P.zThr)<=P.dzOK?'양호':'스로틀에 피치 변화'));
    return;
  }
  if(kind==='log'){
    const h=val('h'), vs=val('vs'), mah=val('mah'), min=val('min'), m=val('m')||P.mIn;
    if(h>0){ const kV=P.kV||1, tw=1/(h*kV), Tm=m*9.81/(4*h*kV); /* 학습값은 4.2 V/셀 기준 → 공칭 전압으로 환산 */ out('tw','추력/무게 '+f(tw,2)+' · 모터 1개 최대추력 ≈ '+f(Tm,1)+' N (설계 '+f(P.Tmax,1)+') '+badge(tw>=1.7?'g':(tw>=1.5?'a':'r'),tw>=1.7?'GO':(tw>=1.5?'주의: 천이·바람 제한':'NO-GO'))); } else out('tw','—');
    if(vs>0){ const q=vAs(vs), mn=q.mn; out('vs2','AIRSPEED_MIN '+mn+' · Q_ASSIST_SPEED '+q.as+' · AIRSPEED_STALL '+f(vs,1)+' (설계 Vs '+f(P.Vs,2)+', '+(vs/P.Vs-1>=0?'+':'')+f((vs/P.Vs-1)*100)+' %)'); } else out('vs2','—');
    if(mah>0&&min>0){ const r=mah/min, tEnd=(P.mAh-P.lowMah)/r; out('end','실측 '+f(r)+' mAh/분 (설계 순항 '+f(P.mAhCr)+') → LOW 경고까지 약 '+f(tEnd,1)+' 분 '+badge(Math.abs(r/P.mAhCr-1)<=0.2?'g':'a',Math.abs(r/P.mAhCr-1)<=0.2?'±20 % 이내':'모델과 차이 큼')); } else out('end','—');
  }
}

/* ---------------------------------------------------------------------
   5. 본문
   --------------------------------------------------------------------- */
function render_flight(G,inputs){
  if(typeof V==='undefined') throw new Error('flight.js: airframe_design.html 스크립트(V 클래스)를 먼저 로드하세요');
  const N=flightNumbers(G);
  G.flight=N;      // 다른 모듈이 쓸 수 있게 붙여 둠
  const W=G.wing,A=G.aero,Fu=G.fus,L=G.lift,P=G.push,B=G.boom,T=G.tail,p=G.parts,I=G.I;
  const card=(k,v,s,cls)=>`<div class="card ${cls||''}"><div class="k">${k}</div><div class="v">${v}</div><div class="s">${s||''}</div></div>`;
  const rows=paramList(G,N);
  const css=`<style>
.fl-flow{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 14px}.fl-flow div{flex:1 1 120px;border:1px solid #c7d2fe;background:#eef2ff;border-radius:8px;padding:6px 8px;font-size:12.5px}.fl-flow b{display:block;color:#1e3a8a;font-size:14px}
.fl-gng{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:6px 0}.fl-gng>div{border-radius:8px;padding:6px 12px;font-size:13.5px}.fl-go{background:#f0fdf4;border:1px solid #86efac}.fl-ng{background:#fef2f2;border:1px solid #fca5a5}.fl-gng ul{margin:4px 0;padding-left:18px}
.fl-chk{columns:2 340px;column-gap:24px;list-style:none;padding-left:0}.fl-chk li{break-inside:avoid;margin:0 0 5px;padding-left:24px;position:relative}.fl-chk li:before{content:"";position:absolute;left:0;top:3px;width:14px;height:14px;border:1.6px solid #475569;border-radius:3px}
.fl-in{width:78px;padding:3px 5px;border:1px solid #94a3b8;border-radius:5px;font-size:13px;text-align:right}
.fl-calc{border:2px solid #6366f1;border-radius:10px;padding:10px 14px;margin:10px 0;background:#f8faff}.fl-calc .o{font-weight:700}
.fl-param td:first-child{font-family:Consolas,monospace;text-align:left}.fl-param td.v{font-family:Consolas,monospace;font-weight:700;color:#1d4ed8}
pre.fl-file{max-height:260px;overflow:auto;background:#0f172a;color:#e2e8f0;border-radius:8px;padding:10px 14px;font-size:12.5px}
@media (max-width:700px){.fl-gng{grid-template-columns:1fr}}
</style>`;
  let h=css;

  /* ===================== 5단계 ===================== */
  h+=`<h2>5단계. 비행 제어기 설정 · 시험 비행</h2>
<div class="note" style="border-left:5px solid #b91c1c;background:#fef2f2;padding:8px 12px;border-radius:6px"><b>폰+STM32 로 바뀜 (CR-E1, 2026-10-11) — 이 단계의 ArduPilot 파라미터·Mission Planner 절차는 ArduPilot 을 쓸 때만 참고.</b> 비행 제어는 폰 Samsung Galaxy S24 + STM32 보드(${ex((root.WIRING_MCU_BOARD||{}).name||'Matek H743-WING V3')} 권장)로 합니다. 자체 펌웨어 설정 절차는 [확인 필요: 펌웨어 단계]이고, 그 전에 같은 보드에 ArduPilot 을 올려 시험 비행할 때 아래 값을 씁니다. 출력 번호·조종기 채널은 4단계 4-6 표 하나를 따릅니다 (H1·H2 해결). 시험 단계(T0~T8)의 GO/NO-GO 기준, 무게·CG·추력 보정(6단계)은 펌웨어와 상관없이 그대로 씁니다.</div>
<p class="note"><b>펌웨어 기준 (ArduPilot 을 쓸 때만): ${N.FW.name} ${N.FW.ver} (${N.FW.series}.x)</b> — 파라미터 이름·단위는 <a href="${N.FW.doc}">${N.FW.ver} 공식 파라미터 목록</a>과 하나씩 대조했습니다. 4.6 이하에서는 이름·단위가 다른 항목이 있으니 표의 “옛 이름” 칸을 보고, 다른 버전이면 <a href="${N.FW.chg}">이름 변경표</a>로 다시 확인하세요. 아래 값은 이 설계(날개폭 ${W.b} mm, VTOL 무게 ${I.mVtol} kg, 리프트 ${ex(N.LM.name)} × 4, ${L.inch}" 프롭, ${N.cells}S)에서 계산한 <b>시작값</b>이고, 실측 보정(6단계)과 튜닝 뒤 바뀝니다.</p>`;
  h+=`<div class="cards">`+
    card('실속속도 Vs',nf(N.Vs,2)+' m/s','VTOL 무게 '+I.mVtol+' kg')+
    card('AIRSPEED_MIN / MAX',N.vMin+' / '+N.vMax+' m/s','순항 AIRSPEED_CRUISE '+N.vTrim)+
    card('Q_ASSIST_SPEED',N.vAssist+' m/s','이 아래면 리프트 모터 개입')+
    card('호버 추력 비 (MN501-S)',nf(N.thrHover,2),'추력/무게 '+nf(1/N.thrHover,2)+' · 최악 CG '+nf(N.headroomWorst,2),(1/N.thrHover>=2&&N.headroomWorst>=1.7)?'g':(N.headroomWorst>=1.5?'a':'r'))+
    card('천이 가속',N.transOK?nf(N.tAcc,1)+' s · '+nf(N.dAcc)+' m':'도달 불가','0 → '+N.vMin+' m/s (추정)',N.transOK?'g':'r')+
    card('역천이 거리',nf(N.dDec)+' m',nf(N.tDec,1)+' s (감속 '+N.decel+' m/s²)')+
    card('배터리',N.cells+'S '+N.mAh+' mAh','LOW '+N.vLow+' V / '+N.lowMah+' mAh')+
    card('호버만 / 순항만',nf(N.tHovOnly,1)+' / '+nf(N.tCrOnly,1)+' 분','LOW 경고까지 (추정)')+
    card('호버 1P / 붐 fn',nf(N.fHov,0)+' / '+nf(B.fn,0)+' Hz','비 '+nf(N.boomR,2)+' (≥ 1.4 또는 ≤ 0.8) · 노치 '+N.notchF+' Hz',N.boomOK?'g':(N.boomWarn?'a':'r'))+
    card('시험장 직선',N.fieldLen+' m','첫 천이 비행 필요 길이',N.fieldLen<=250?'g':'a')+
  `</div>`;
  if(!N.transOK) h+=`<p class="note" style="color:#b91c1c"><b>경고:</b> 푸셔 정추력 ${nf(p.Tp,1)} N 으로는 AIRSPEED_MIN ${N.vMin} m/s 까지 가속하지 못한다고 추정됩니다 (최고 ${nf(N.vReach,1)} m/s). 푸셔 프롭 피치를 올리거나 모터 Kv/셀 수를 바꾸세요.</p>`;
  h+=`<p class="note" style="color:#b91c1c"><b>SITL S7 결과 (${SITL.ref}, 9.05 kg, 다리 유선형 덮개 가정 — 추정 모델):</b> 호버 스로틀(Q_M_THST_HOVER 학습값)은 만충 <b>${nf(SITL.hovFull,2)}</b>, 배터리 끝 21 V 에서 <b>${nf(SITL.hov21,2)}</b> 입니다. 21 V 호버 리프트 PWM 은 1768 (범위의 약 81 %)이라 여유가 작고, 맨 다리 · 21 V 경우 QRTL 하강 중 리프트 모터 1개가 최대 PWM 에 닿아 <b>“Potential VTOL Thrust Loss”</b> 경고가 났습니다. → <b>배터리 25~30 % 이상 남기고 착륙</b>을 시작합니다 (저전압에서 VTOL 하강·바람 대응 금지). 천이 최대 전류는 97~103 A 입니다 (전원 모듈·주 배선 ≥ 110 A, 4단계). 천이 0 → 21 m/s: 덮개 · 만충 10~11 s, 덮개 · 21 V 15~17 s (Q_TRANS_FAIL ${N.transFail} s 의 근거). 다리 덮개가 없으면 21 V 에서 천이가 끝나지 않습니다.</p>`;
  if(N.batSmall) h+=`<p class="note" style="color:#b45309"><b>주의:</b> 착륙 예비 전력이 배터리 용량의 45 % 를 넘어서 BATT_LOW_MAH 를 45 % 로 제한했습니다. 배터리 용량을 키우거나 호버 시간을 줄이세요.</p>`;

  // 5-0 MN501-S 호버 스로틀 추정
  const LMx=N.LM, kgf=x=>nf(x/g0,2);
  h+=`<h3>5-0. 리프트 모터 T-MOTOR MN501-S KV360 — 호버 스로틀 추정</h3>${N.isLM?'':`<p class="note" style="color:#b91c1c"><b>경고:</b> 설계 페이지가 MN501-S 프리셋이 아닌 모터(경험식)로 계산되어 있습니다. 아래 값은 MN501-S 를 ${N.cells}S 로 돌린다고 보고 이 모듈이 따로 계산한 값이라, 설계 페이지의 배터리·ESC 값과 다를 수 있습니다.</p>`}
<div class="tw"><table><tr><th class="l">항목</th><th class="l">값</th><th class="l">근거 · 확인 상태</th></tr>
<tr><td class="l">최대추력 (모터 1개, ${L.inch}" 프롭)</td><td class="l"><b>${kgf(N.Tlift)} kgf</b> @${nf(N.cells*3.7,1)} V (4개 ${nf(4*N.Tlift/g0,1)} kgf) · 배터리 끝 ${kgf(N.TliftLow)} kgf @${nf(N.cells*3.5,1)} V</td><td class="l">공식 시험표는 17"·18"만 있음 (P17x5.8 3837 g · P18x6.1 4644 g @약 24 V, <a href="https://store.tmotor.com/product/mn501-s-kv360-motor-navigator-type.html">T-MOTOR</a>). 다른 프롭은 T-MOTOR 시험표 역산 <b>추정</b>(16" 2.95~3.03 kgf @22.2 V). <b>T0 추력대로 실측 전까지 가정</b></td></tr>
<tr><td class="l">KV · 전압</td><td class="l">KV${LMx.kv} · ${LMx.cells}S 전용</td><td class="l">공식 사양 “6S LiPo”. 4S 는 추력 약 절반, 8S 이상은 과전류(피크 40 A 초과) — 추정</td></tr>
<tr><td class="l">무게 · ESC</td><td class="l">${LMx.mass} g (공식, 케이블 포함) · ${LMx.esc?ex(LMx.esc.name)+' '+LMx.esc.A+' A':'—'}</td><td class="l">공식 피크 40 A / 180 s. 16" 최대전류 약 24 A(22.2 V) ~ 27 A(만충) — 추정. ESC 무게 [확인 필요]</td></tr>
<tr><td class="l">회전수 계산 C_T</td><td class="l">${nf(N.Ct,3)}</td><td class="l">T-MOTOR CF 프롭 시험표 역산 (16x5.4: MN5008 표, <a href="https://store.tmotor.com/product/mn5008-kv400-motor-antigravity-type.html">T-MOTOR</a>). 16x5.4 프롭 최적 4000~6000 rpm (<a href="https://store.tmotor.com/product/polish-carbon-fiber-16x5_4-prop.html">T-MOTOR</a>)</td></tr>
</table></div>`;
  h+=`<div class="cards">`+
    card('추력/무게',nf(4*N.Tlift/N.mg,2),'요구 ≥ 2.0 (REQUIREMENTS)',4*N.Tlift/N.mg>=2?'g':(4*N.Tlift/N.mg>=1.7?'a':'r'))+
    card('예상 Q_M_THST_HOVER',nf(N.thrLearn,2),'호버 추력 ÷ 만충 4.2 V/셀 최대추력 (학습값과 비교, SITL S7 만충 '+nf(SITL.hovFull,2)+' / 21 V '+nf(SITL.hov21,2)+')')+
    card('시작값 Q_M_THST_HOVER',nf(N.thrStart,2),'문서: 0.25 또는 예상보다 낮게 → 학습')+
    card('호버 출력 RCOU',nf(100*N.rcouFull)+'~'+nf(100*N.rcouLow)+' %','완충 4.2 V ~ 3.6 V/셀 (EXPO '+N.expo+', SPIN_MIN '+N.spinMin+')')+
    card('호버 전류 (4개)',nf(N.Ihov,1)+' A',nf(4*N.PhovE)+' W · 최대 '+nf(N.IliftMax,1)+' A/모터')+
    card('호버 회전수',nf(N.rpmHov)+' rpm','1P '+nf(N.fHov,1)+' Hz · 최대 약 '+nf(N.rpmMaxEst)+' rpm')+
  `</div>`;
  h+=`<div class="tw"><table><tr><th>VTOL 무게 (kg)</th><th>호버 추력 비 (공칭 3.7 V/셀)</th><th>예상 학습 THST_HOVER (4.2 V/셀)</th><th>추력/무게</th><th>호버 RCOU (3.85 V/셀)</th><th>배터리 끝 (3.5 V/셀) 추력/무게</th><th class="l">판정</th></tr>`+
    N.hovTable.map(r=>`<tr${r.me?' style="background:#eef2ff;font-weight:700"':''}><td>${nf(r.m,2)}${r.me?' (입력)':''}</td><td>${nf(r.f,2)}</td><td>${nf(r.fL,2)}</td><td>${nf(r.tw,2)}</td><td>${nf(100*r.rcou)} %</td><td>${nf(r.twLow,2)}</td><td class="l"><span class="st ${r.tw>=2?'g':(r.tw>=1.7?'a':'r')}">${r.tw>=2?'GO':(r.tw>=1.7?'주의':'부족')}</span></td></tr>`).join('')+`</table></div>`;
  h+=`<p class="note"><b>읽는 법</b>: Q_M_THST_HOVER 는 “최대추력 대비 호버 추력 비(0~1)”이고 전압 보상이 들어가서 배터리가 닳아도 거의 그대로입니다. 이때 최대추력은 <b>만충(Q_M_BAT_VOLT_MAX = 4.2 V/셀, ${nf(N.cells*4.2,1)} V) 기준</b>이라, 공칭 ${nf(N.cells*3.7,1)} V 기준 추력 비 ${nf(N.thrHover,2)} 보다 낮은 약 ${nf(N.thrLearn,2)} 로 학습됩니다 (SITL 학습값 9.05 kg: 만충 ${nf(SITL.hovFull,2)} / 21 V ${nf(SITL.hov21,2)}, design/sim/SITL_REPORT.md 6장 — 추정 모델). 시작값 ${nf(N.thrStart,2)} 는 그대로 두고 학습시킵니다. 실제 ESC 출력(RCOU)은 추력 곡선(Q_M_THST_EXPO)과 SPIN_MIN 때문에 더 높게 보이고, 전압이 내려가면 올라갑니다. 학습값이 위 예상의 ±20 % 밖이면 T0 추력대 결과(5-7 계산기)로 원인을 찾습니다.
${N.cells!==LMx.cells?` <b style="color:#b91c1c">주의 — 전압:</b> KV${LMx.kv} 는 ${LMx.cells}S 전용입니다 (지금 ${N.cells}S). 4S 면 추력이 약 절반, 8S 이상이면 피크 40 A 를 넘습니다(추정). 리프트 배터리·ESC 를 ${LMx.cells}S 로 맞추세요.`:` 배터리가 닳아 3.5 V/셀(${nf(N.cells*3.5,1)} V)이 되면 최대추력이 약 9 % 줄어 추력/무게 ${nf(4*N.TliftLow/N.mg,2)} — 표의 오른쪽 칸. 16" 기준 설계 이륙 무게는 5.5 kg 이하, 절대 한계 5.9 kg (22.2 V 에서 추력/무게 2.0, 추정).`}</p>`;

  // 5-1 배치도
  h+=`<h3>5-1. 출력 채널 · 모터 번호 · 회전 방향</h3>
<p class="note">쿼드 X 배치 (펌웨어와 상관없음): <b>M1 앞오른쪽 반시계</b>, M2 뒤왼쪽 반시계, M3 앞왼쪽 시계, M4 뒤오른쪽 시계. Mission Planner “모터 시험”의 A·B·C·D 는 앞오른쪽부터 시계 방향(A=M1, B=M4, C=M2, D=M3)입니다. CG 기준 모터 좌표: 앞뒤 ±${L.d} mm, 좌우 ±${W.yb} mm. 출력 번호는 4단계 4-6 STM32 출력 표 (ArduPilot 이면 SERVOn = Sn).</p>`;
  h+=drawLayout(G,N);
  h+=`<div class="legend"><span><i style="background:#7c3aed"></i>반시계 (CCW) 모터</span><span><i style="background:#0e7490"></i>시계 (CW) 모터</span><span><i style="background:#fee2e2"></i>서보</span><span><i style="background:#fef9c3"></i>STM32 보드</span><span><i style="background:#dcfce7"></i>배터리</span></div>`;
  { const OMt=root.WIRING_OUT_MAP||[], xA=nf(W.xLE+0.45*W.chord(W.ail.ym)), xR=nf(T.xFinLE+0.35*T.cfr), ySvE=T.ySvE||root.WIRING_ELEV_SERVO_Y||154, xE=nf((T.xStabRod||T.xs+0.3*T.ch)+20);
    const pos={push:[nf(Fu.L)+' / 0',(P.isPM?P.motor.name+' + '+P.propName+', ':P.inch+'" 프롭, ')+'ESC '+p.escPush+' A '+p.cells+'S — ESC 는 해치 밑 (rev3.8)'],
      M1:[L.xf+' / +'+W.yb,'반시계'],M2:[L.xr+' / −'+W.yb,'반시계'],M3:[L.xf+' / −'+W.yb,'시계'],M4:[L.xr+' / +'+W.yb,'시계'],
      ailL:[xA+' / −'+nf(W.ail.ym),'서보선 연장 ≈ '+nf(W.ail.ym+200)+' mm'],ailR:[xA+' / +'+nf(W.ail.ym),''],
      eleR:[xE+' / +'+ySvE,'수평판 R (rev3.8 승강타 반쪽마다 서보)'],eleL:[xE+' / −'+ySvE,'수평판 L'],rudL:[xR+' / −'+W.yb,'기운 핀 안쪽 면'],rudR:[xR+' / +'+W.yb,'기운 핀 안쪽 면']};
    h+=`<div class="tw"><table><tr><th>STM32 출력 (= ArduPilot SERVOn)</th><th class="l">연결</th><th>FUNCTION (ArduPilot 참고)</th><th>위치 x / y (mm)</th><th class="l">메모</th></tr>`+
      (OMt.length?OMt.filter(q=>q.fn>0).map(q=>`<tr><td>S${q.o} · SERVO${q.o}</td><td class="l">${q.dev}</td><td>${q.fn}</td><td>${(pos[q.k]||['',''])[0]}</td><td class="l">${[(pos[q.k]||['',''])[1],q.rev||''].filter(Boolean).join(' · ')}</td></tr>`).join(''):`<tr><td colspan="5" class="l">4단계 4-6 출력 표를 보세요</td></tr>`)+`</table></div>`;
  }
  h+=`<p class="note">출력 묶음(타이머 그룹)은 4단계 4-6 표가 보드에 맞춰 정했습니다 — 리프트 4개가 한 묶음, 서보(50 Hz)는 다른 묶음. 다른 보드를 쓰면 4-6 표 한 곳만 고칩니다.</p>`;

  // 5-2 파라미터
  h+=`<h3>5-2. 파라미터 표 (설계에서 계산한 값)</h3>`;
  let lastG='';
  h+=`<div class="tw"><table class="fl-param"><tr><th class="l">파라미터 (${N.FW.ver})</th><th>값</th><th class="l">옛 이름·값 (4.6 이하)</th><th class="l">근거 · 계산</th></tr>`+
    rows.map(r=>{ let s=''; if(r.g!==lastG){ s+=`<tr><th class="l" colspan="4" style="background:#e0e7ff">${r.g}</th></tr>`; lastG=r.g; }
      return s+`<tr><td>${r.n}</td><td class="v">${r.v}</td><td class="l">${r.old}</td><td class="l">${ex(r.why)}</td></tr>`; }).join('')+`</table></div>`;
  h+=`<p class="note">값의 근거: 페일세이프 BATT_FS_LOW_ACT 1 (RTL → Q_RTL_MODE 1 로 집 위 QRTL, SITL 4.7.1 확인 — 문서 권장 6 은 SITL 에서 그 자리 착륙) · Q_TRANS_FAIL_ACT QRTL · Q_OPTIONS 비트 5 · Q_ASSIST_SPEED = MIN − 3 (<a href="https://ardupilot.org/plane/docs/quadplane-reliability.html">QuadPlane Safe Operation</a>), AIRSPEED_MIN ≥ 1.25·Vs (<a href="https://ardupilot.org/plane/docs/airspeed-parameters-setup.html">Airspeed Parameters Setup</a>), ARSPD_OPTIONS·WIND_MAX (<a href="https://ardupilot.org/plane/docs/airspeed.html">Using an Airspeed Sensor</a>), 대기속도계 2개 ARSPD2_* · ARSPD_PRIMARY · TUBE_ORDR (<a href="https://github.com/ArduPilot/ardupilot/blob/ArduPlane-stable/libraries/AP_Airspeed/AP_Airspeed_Params.cpp">AP_Airspeed_Params.cpp</a>), DroneCAN CAN_P1/P2_DRIVER · CAN_D1_PROTOCOL (<a href="https://ardupilot.org/plane/docs/common-uavcan-setup-advanced.html">DroneCAN Setup</a>), Matek ASPD-DLVR (<a href="http://www.mateksys.com/?portfolio=aspd-dlvr">Matek</a>), Q_WVANE (<a href="https://ardupilot.org/plane/docs/quadplane-weathervaning.html">Weathervaning</a>), INS_HNTCH_MODE 3 · REF 1 · FREQ &lt; 호버 · BW = FREQ/2 · OPTS 2 (<a href="https://ardupilot.org/plane/docs/common-esc-telem-based-notch.html">ESC Telemetry Based Notch</a>), 양방향 DShot 은 BLHeli32/AM32 (+ SERVO_DSHOT_ESC 의 BLHeli_S/Bluejay 항목) — BLHeli_32 는 2024년 개발 종료라 AM32 사용 (<a href="https://ardupilot.org/plane/docs/common-dshot-escs.html">DShot ESCs</a>, <a href="https://am32.ca/">AM32</a>, <a href="https://oscarliang.com/end-of-blheli_32/">Oscar Liang</a>), 시작 게인·EXPO·THST_HOVER (<a href="https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html">VTOL Tuning Process</a>). Bluejay 는 BLHeli_S 하드웨어용이라 대부분 6S 이하 → ${N.cells}S 리프트에는 ${N.cells}S 대응 AM32 ESC 를 고릅니다 (제품 사양서에서 전압·전류·BDShot 확인).</p>`;
  const body=rows.filter(r=>typeof r.v==='number').map(r=>r.n+','+r.v).join('\n')+'\n';
  const pHash=fnv(body), dHash=fnv(JSON.stringify(inputs||{})+'|'+W.b+'|'+I.mVtol+'|'+L.inch+'|'+N.cells);
  const pName='qp_b'+W.b+'_fw'+N.FW.ver+'_'+pHash+'.param';
  const fileTxt='# '+N.FW.name+' '+N.FW.ver+' ('+N.FW.series+'.x) QuadPlane 시작 파라미터 — 설계도(flight.js) 자동 생성, 손으로 고치지 말 것\n'+
    '# 설계: 날개폭 '+W.b+' mm, VTOL '+I.mVtol+' kg, 리프트 '+N.LM.name+' x4, '+L.inch+'" 프롭, '+N.cells+'S\n'+
    '# param-hash '+pHash+' (아래 값 줄의 FNV-1a) · design-hash '+dHash+'\n'+
    '# 먼저 Q_ENABLE,1 · ARSPD_ENABLE,1 · CAN_P1_DRIVER,1 · CAN_P2_DRIVER,1 → 재부팅 → 이 파일 불러오기 → "찾을 수 없는 파라미터" 0개 확인. 대기속도계 = 날개 피토 2개 DroneCAN (CAN1 왼쪽, CAN2 오른쪽).\n'+body;
  h+=`<p><a class="mono" download="${pName}" href="data:text/plain;charset=utf-8,${encodeURIComponent(fileTxt)}">⬇ ${pName} 내려받기</a> (Mission Planner → 전체 파라미터 목록 → “파일에서 불러오기”)</p>`;
  h+=`<details><summary>파라미터 파일 내용 보기</summary><pre class="fl-file">${ex(fileTxt)}</pre></details>`;

  // 5-2b 4.7 이름·단위 변경 대조
  h+=`<h4>5-2b. ${N.FW.series} 에서 이름·단위가 바뀐 항목 (이 표에 해당하는 것)</h4>
<div class="tw"><table><tr><th class="l">4.6 이하 이름 (단위)</th><th class="l">${N.FW.series} 이름 (단위)</th><th>옛 값</th><th>새 값</th><th class="l">주의</th></tr>
<tr><td class="l">Q_A_ACCEL_R_MAX / P_MAX (centideg/s²)</td><td class="l">Q_A_ACC_R_MAX / P_MAX (deg/s²)</td><td>${N.accRP*100}</td><td><b>${N.accRP}</b></td><td class="l">100배 작아짐. ${N.accRP*100} 을 그대로 넣으면 제한이 사실상 없어짐 → 첫 호버 위험</td></tr>
<tr><td class="l">Q_A_ACCEL_Y_MAX (centideg/s²)</td><td class="l">Q_A_ACC_Y_MAX (deg/s²)</td><td>${Math.round(N.accY*100)}</td><td><b>${N.accY}</b></td><td class="l">같음</td></tr>
<tr><td class="l">Q_ANGLE_MAX (centideg)</td><td class="l">Q_A_ANGLE_MAX (deg)</td><td>2500</td><td><b>25</b></td><td class="l"></td></tr>
<tr><td class="l">Q_WP_SPEED (cm/s)</td><td class="l">Q_WP_SPD (m/s)</td><td>500</td><td><b>5</b></td><td class="l">Q_LOIT_SPEED → Q_LOIT_SPEED_MS 도 같은 방식</td></tr>
<tr><td class="l">Q_LAND_SPEED (cm/s)</td><td class="l">Q_LAND_FINAL_SPD (m/s)</td><td>50</td><td><b>0.5</b></td><td class="l"></td></tr>
<tr><td class="l">Q_A_SLEW_YAW (centideg/s)</td><td class="l">Q_A_RATE_WPY_MAX (deg/s)</td><td>—</td><td>기본값</td><td class="l">이 표에서는 안 씀</td></tr>
<tr><td class="l">ARSPD_FBW_MIN / MAX, TRIM_ARSPD_CM</td><td class="l">AIRSPEED_MIN / MAX / CRUISE (m/s)</td><td>—</td><td>${N.vMin} / ${N.vMax} / ${N.vTrim}</td><td class="l">4.5 에서 바뀜</td></tr>
</table></div>
<p class="note">출처: <a href="${N.FW.chg}">ArduPilot 파라미터 이름 변경표</a>(4.6 → 4.7: ATC/Q_A ACCEL → ACC, ANGLE_MAX → A_ANGLE_MAX, 속도 cm/s → m/s), <a href="https://discuss.ardupilot.org/t/initial-tune-parameters-with-v4-7-x/142782">4.7 초기 튜닝 토론</a>(“100X reduced”), <a href="https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html">VTOL 튜닝 문서</a>(Q_A_ACC_P_MAX 10" 1100 · 20" 500, Q_A_ACC_Y_MAX 10" 67.5 · 20" 45), <a href="${N.FW.doc}">${N.FW.ver} 파라미터 목록</a>(Q_A_ACC_R_MAX 범위 0~1800 deg/s²). 이 페이지의 모든 파라미터 이름은 ${N.FW.ver} 목록에 있는지 확인했습니다.</p>
<p class="note"><b>불러온 뒤 확인</b>: ① Mission Planner 가 “찾을 수 없음”으로 건너뛴 파라미터가 0개, ② 전체 목록에서 <code>Q_A_ACC_R_MAX</code> 가 ${N.accRP}(×100 아님), ③ 상태 메시지의 펌웨어가 “ArduPlane V${N.FW.ver}”. 다른 버전이면 이 표를 그 버전 파라미터 문서로 다시 대조합니다.</p>`;

  // 5-2c 파라미터 파일 버전 관리
  h+=`<h4>5-2c. 파라미터 파일 버전 관리</h4><ol class="steps">
<li><b>두 종류를 나눠 보관</b>: ① 설계도에서 만든 시작 파일 <code>${pName}</code> (이름에 날개폭·펌웨어·내용 해시 — 손으로 고치지 않음, 바꿀 땐 설계 입력을 바꿔 다시 생성), ② FC 에서 내려받은 실제 값 <code>fc_YYYYMMDD_T#_설명.param</code> (Mission Planner → 전체 파라미터 목록 → “파일로 저장”).</li>
<li>둘 다 git 저장소의 <code>params/</code> 폴더에 넣고 커밋합니다. 커밋 메시지: 시험 단계 · 펌웨어 버전(상태 메시지의 “ArduPlane V${N.FW.ver} (git 해시)”) · 바꾼 파라미터 · 이유. 예) <code>T2 hover: Q_A_RAT_RLL_P 0.17→0.12 (진동), fw 4.7.1</code>.</li>
<li><b>시험 날마다</b> 비행 전 저장(시작 상태)과 비행 후 저장(학습·튜닝 결과)을 남기고, <code>git diff</code> 또는 Mission Planner “파라미터 비교(Compare Params)”로 차이를 확인합니다. 차이 중 설명 못 하는 값이 있으면 다음 비행 금지.</li>
<li>한 번에 한 그룹만 바꿉니다 (예: 롤 게인만). 바꾼 값은 아래 6-4 기록과 같은 줄에 적습니다 (날짜 · 이름 · 옛 값 → 새 값 · 이유 · 결과).</li>
<li>단계 통과 때 태그: <code>git tag T0-pass</code>, <code>T1-pass</code> … 문제가 생기면 태그의 파일을 다시 불러와 되돌립니다.</li>
<li><b>펌웨어를 올릴 때</b>: 올리기 전 저장 → 올린 뒤 저장 → 비교. 이름이 바뀐 항목은 <a href="${N.FW.chg}">이름 변경표</a>로 대조하고, 특히 단위가 바뀐 Q_A_ACC_*·Q_A_ANGLE_MAX·속도 값을 다시 확인합니다. 펌웨어 바이너리(.apj) 이름도 커밋 메시지에 남깁니다.</li>
<li>로그(.bin)는 크기 때문에 git 대신 같은 이름 규칙으로 따로 보관하고, 커밋 메시지에 로그 파일 이름을 적습니다.</li></ol>`;

  // 5-3 속도 띠·천이
  h+=`<h3>5-3. 속도 설정과 천이 (계산 결과)</h3>`;
  h+=drawSpeeds(G,N);
  h+=`<p class="cap">천이 추정: ${N.hasModel?'푸셔 추력 T(V) = 설계 본문 모터·프롭 모델 ('+(P.isPM?P.motor.name+' + '+P.propName:'')+', 정추력 '+nf(p.Tp,1)+' N, '+nf(A.Vtr,1)+' m/s 에서 '+nf(p.TpTr,1)+' N), 항력 = 설계 본문 항력 극선 (순항 L/D '+nf(p.LDcr,1)+')':'푸셔 추력 T(V) = '+nf(p.Tp,1)+' N × (1 − (V/'+nf(N.Vpitch,1)+')²), 항력 ≈ 무게 × (0.02 + (V/'+N.Vcr+')²/'+p.o.LD+')'} — 모두 추정. 리프트 모터가 무게를 받치는 동안 가속 → AIRSPEED_MIN 도달 후 ${N.transMs/1000} s 동안 리프트 모터를 줄입니다. 가속이 느리면 천이 중 리프트 모터가 오래 돌아 배터리를 많이 씁니다.</p>`;
  h+=drawField(G,N);

  // 5-4 보정 절차
  h+=`<h3>5-4. 보정(캘리브레이션) 순서 — 프롭 떼고</h3><ol class="steps">
<li><b>펌웨어</b>: Mission Planner → 펌웨어 설치 → <b>ArduPlane</b> (보드 이름 확인). <code>Q_ENABLE = 1</code> → 재부팅 → 파라미터 새로고침 → 위 .param 파일 불러오기 → 재부팅.</li>
<li><b>보드 방향</b>: rev3.8 은 STM32 보드를 해치 밑 왼쪽 벽에 세워 붙이므로 (x ${(Fu.comp.mcu||Fu.comp.fc).x1}~${(Fu.comp.mcu||Fu.comp.fc).x2}) 실제 붙인 방향에 맞는 <code>AHRS_ORIENTATION</code> 을 고릅니다 (4단계 4-5). 진동 흡수 패드 위.</li>
<li><b>수평 기준</b>: 날개를 떼고 동체 윗면 평평한 부분(x ${Fu.xSad0}~${Fu.st[8].x}, z = ${Fu.zSad})에 수평계를 올려 0.0° 가 되게 받침 → <b>가속도계 보정 (6면)</b> → <b>수평 보정(Calibrate Level)</b>. 날개를 붙인 상태라면 뿌리 시위선이 ${W.inc0}° 기수 들림이어야 합니다 (뿌리 LE 가 TE 보다 ${nf(W.cr*Math.sin(W.inc0*Math.PI/180),1)} mm 낮음).</li>
<li><b>나침반</b>: GPS 마스트(높이 ${Fu.comp.gps.h} mm) 위의 외부 나침반만 사용 (<code>COMPASS_USE2/3 = 0</code> 내부 끄기) → 나침반 보정(돌리기) → 프롭 단 뒤 지상에서 <b>CompassMot</b>(리프트 전류 최대 ${nf(4*N.IliftMax)} A)로 간섭 확인, 30 % 미만이면 통과.</li>
<li><b>조종기</b>: 무선 보정 (모든 채널 끝까지). 채널 8 에 6단 모드 스위치 (FLTMODE1~6 표), 채널 7 시동/정지 (<code>RC7_OPTION = 153</code>), 채널 9 모터 비상정지 (<code>RC9_OPTION = 31</code>) — 채널 8 에 비상정지를 두지 않음 (H1).</li>
<li><b>수신기 실패 시험</b>: 조종기를 끄고 HUD 에 “Failsafe” 와 RC3 &lt; ${950} 확인.</li>
<li><b>전원 모듈</b>: 멀티미터로 배터리 전압을 재서 <code>BATT_VOLT_MULT</code> 수정. 전류는 호버 시험 뒤 충전량(mAh)과 로그 소모량을 비교해 <code>BATT_AMP_PERVLT</code> 수정 (차이 ≤ 5 %).</li>
<li><b>ESC (AM32 · 양방향 DShot)</b>: AM32 설정기(am32.ca 의 Configurator, FC 패스스루)에서 ① 회전 방향을 그림대로, ② <i>Bi-directional DShot</i> 켬(최근 AM32 는 자동), ③ 큰 프롭·낮은 KV 이므로 demag 보상 높게·타이밍 낮게~중간, ④ <i>Brake on stop</i> 켬(고정익 비행 중 리프트 프롭 헛돌기 감소). 재부팅 후 프롭 없이 모터 시험 10 % → Mission Planner 상태 탭 <code>esc1_rpm…esc4_rpm</code> 4개가 모두 0 이 아닌 값이면 BDShot 동작. 값이 KV·전압으로 예상한 무부하 rpm 과 극 수 비율(예 2배·½배)로 다르면 <code>SERVO_BLH_POLES</code> 수정. <b>PWM 전용 ESC</b>(DShot 미지원 ESC — T-MOTOR AIR 40A 지원 여부 [확인 필요])이면 <code>Q_M_PWM_TYPE = 0</code>, <code>SERVO_BLH_BDMASK = 0</code>, <code>INS_HNTCH_MODE = 1</code>, <code>INS_HNTCH_REF</code> = 학습 호버값, <code>Q_ESC_CAL = 1</code> 로 캘리브레이션.</li>
<li><b>모터 시험</b> (프롭 없이, Mission Planner → 설정 → 모터 시험): A(M1 앞오른쪽) → B(M4 뒤오른쪽) → C(M2 뒤왼쪽) → D(M3 앞왼쪽) 순서로 도는지, 회전 방향이 그림과 같은지 확인. 5 % 씩 올려 모든 모터가 확실히 도는 값 + 0.03 → <code>Q_M_SPIN_MIN</code>.</li>
<li><b>서보</b>: 조종면을 지그로 중립에 고정 → 혼 각도 맞춤 → <code>SERVOx_TRIM</code> 으로 미세 조정 → 아래 각도표대로 <code>SERVOx_MIN/MAX</code> 제한.</li>
<li><b>대기속도 (2개)</b>: 양쪽 피토 구멍을 테이프·손으로 덮고 켜서 0 점 보정 (켤 때마다 자동). Mission Planner 상태 탭에서 <code>airspeed</code>·<code>airspeed2</code> 가 둘 다 0 근처인지 → <b>왼쪽 피토만</b> 입으로 살짝 불어 오르는 쪽이 왼쪽 (ARSP 또는 ASP2) — 어느 번호가 어느 날개인지 기체 기록표에 적음 (DroneCAN 은 발견 순서로 번호가 붙음). 오른쪽도 같은 방법. 튜브 라벨(전압/정압)을 확인하고, 두 값이 바람 속에서 ±1 m/s 안으로 같은지 확인. 비행 중 <code>ARSPD_AUTOCAL</code>·<code>ARSPD2_AUTOCAL = 1</code> (T6 단계 후 0).</li>
</ol>`;
  h+=`<div class="tw"><table><tr><th class="l">조종면</th><th>조종면 폭 (mm)</th><th>위 / 아래 각</th><th>뒷전 이동 위 / 아래 (mm)</th><th>엑스포</th><th class="l">메모</th></tr>`+
    N.throws.map(s=>`<tr><td class="l">${s.n}</td><td>${nf(s.c)}</td><td>${s.up}° / ${s.dn}°</td><td><b>${nf(s.mmUp)} / ${nf(s.mmDn)}</b></td><td>${s.ex} %</td><td class="l">${s.note}</td></tr>`).join('')+`</table></div>`;
  h+=`<div class="tw"><table><tr><th class="l">FBWA 에서 조종기 입력</th><th class="l">맞는 움직임</th><th class="l">기체를 손으로 기울였을 때 (FBWA)</th></tr>
<tr><td class="l">에일러론 오른쪽</td><td class="l">오른쪽 보조익 위로, 왼쪽 아래로</td><td class="l">오른쪽 날개를 내리면 → 오른쪽 보조익 아래로 (수평 복원)</td></tr>
<tr><td class="l">엘리베이터 당김</td><td class="l">승강타 위로</td><td class="l">기수를 내리면 → 승강타 위로</td></tr>
<tr><td class="l">러더 오른쪽</td><td class="l">두 방향타 모두 오른쪽 (뒤에서 볼 때)</td><td class="l">—</td></tr>
<tr><td class="l">QSTABILIZE 시동 후 (프롭 없음)</td><td class="l">기체 오른쪽을 내리면 M1·M4(오른쪽) 소리가 커짐</td><td class="l">기수를 내리면 M1·M3(앞) 소리가 커짐</td></tr></table></div>`;

  // 5-5 비행 전 점검표
  const chk=['배터리 완충 · 셀 편차 < 0.03 V · '+N.cells+'S '+nf(N.cells*4.2,1)+' V','배터리 위치 표시선에 맞춤 (중심 x ≈ '+nf(p.xBat)+') · 벨크로+스트랩 2개',
    '무게중심 '+nf(N.cgLo)+' ~ '+nf(N.cgHi)+' mm 안 (6단계 저울 측정)','프롭 4개 + 푸셔: 금·깨짐 없음, 방향(CCW/CW) 맞음, 너트 조임',
    '모터 손으로 돌려 걸림·베어링 소리 없음, 마운트 볼트 4개 (금속끼리만 나사고정제, PLA에 흐르지 않게)','붐 클램프 나사 표시선 어긋남 없음 (첫 비행 다음 날, 그 뒤 5~10회마다 0.25~0.35 Nm 재조임 — 3-8b), 날개 고정 볼트 '+Fu.bolts.length+'개, 꼬리 조인트 확인',
    ...(Fu.gear.type==='legs'?['붐 다리 4개: 엘보 M3×20 표시선 어긋남 없음 · 엘보가 붐에서 돌지 않음 (손으로 비틀어 봄, 회전 방지 핀이 구멍에) · 소켓 홈 M3×12 조임 · 엘보·발 금 없음 · 다리 관 갈라짐·끝 깨짐 없음 · 평평한 바닥에서 4개 함께 닿음 · 다리 유선형 덮개 4개 달림, 키에 물려 돌지 않음, 뒷전이 뒤 (±2°), 금 없음 — 덮개 없이 비행 금지 (3-8c)','착륙 속도: 파라미터 Q_LAND_FINAL_SPD = 0.5 (m/s) 확인. 수동 착륙(QSTABILIZE·QHOVER)도 마지막 1 m 는 천천히 · 수평으로, 옆으로 미끄러지며 닿지 않기 (엘보 비틀림 = 핀 1개 + 마찰). 세게 닿았으면 다음 비행 전 다리·엘보·노드 클램프 표시선 전부 다시 봄']:[]),
    '조종면 방향·각도 (FBWA 손 기울이기 시험)','GPS 위성 ≥ 12, HDOP < 1.0, EKF 초록, 홈 위치 설정됨','대기속도 0 점 (바람 막고) · 바람 속에서 값이 바람 세기와 비슷',
    '나침반 방향이 실제와 ±10° 이내 (지도 기체 화살표)','모드 스위치: QSTABILIZE / QHOVER / QLOITER / FBWA / RTL 표시 확인',
    'RC 실패 → QLAND/RTL 동작 설정 확인, 지오펜스 켜짐','풍속 < '+nf(0.5*N.Vs,0)+' m/s (실속속도의 절반) · 돌풍 적음','사람·차와 30 m 이상, 조종자·관측자 2명, 소화기/LiPo 백',
    '드론원스톱 비행 승인·공역 확인 (최대이륙중량·장소에 따라)','로그 기록 켜짐 (LOG_DISARMED = 0, 마이크로SD 여유)'];
  h+=`<h3>5-5. 비행 전 점검표 (매 비행)</h3><ul class="fl-chk">${chk.map(c=>`<li>${ex(c)}</li>`).join('')}</ul>`;

  // 5-6 시험 계획
  const steps=[
    {id:'T0',t:'벤치 시험 — 프롭 없이 FC·ESC, 그다음 추력대에서 모터 1개',m:'— (모터 시험)',d:['5-4 보정 순서 1~11 모두 완료, 파라미터 파일 해시·펌웨어 버전 기록 (5-2c)','프롭 없이 모터 시험 10 %: 4개 모두 Mission Planner esc1~4_rpm 표시 (양방향 DShot·SERVO_BLH_POLES 확인). 광학 회전계나 휴대폰 소리 분석 앱과 ±3 %','시동 → 스로틀 올려 4개 모터 같은 소리, 정지 → 재시동 10회 문제 없음 · RC 끄기 → failsafe, 지오펜스·배터리 경고 메시지 확인',
      '추력대(아래 그림)에 모터 1개 + '+L.inch+'" 프롭(거꾸로) + '+N.cells+'S 완충 배터리 + 전류계: 스로틀 20·40·60·80·100 % 각 3 s, 저울 g·전류 A·RPM 기록 → 5-7 계산기','100 % 는 5 s 이하. 끝나고 모터·ESC 온도 손 확인 (< 60 °C)'],
     go:['모터 순서·방향·서보 방향 모두 맞음, PreArm 오류 없음','4개 RPM 이 모두 들어오고 서로 3 % 이내','실측 최대추력 ≥ 설계 '+nf(N.Tlift/g0,2)+' kgf × 0.9 → 추력/무게 ≥ 2.0','100 % 전류 ≤ ESC 정격의 70 %'],
     ng:['모터 하나라도 순서/방향 틀림','RPM 이 0·튐 → BDMASK, 출력 그룹(IOMCU/AUX), AM32 펌웨어 확인','추력 < 설계 × 0.9 → 셀 수(KV'+N.LM.kv+' 은 '+N.LM.cells+'S)·프롭·KV 라벨 확인','배선 냄새·열']},
    {id:'T1',t:'묶어 둔 시험 — CG · 모터 정렬 · 붐 공진 (프롭 장착, 지상 고정)',m:'QSTABILIZE',d:['6단계 저울 2개로 CG·총무게 측정 → 계산기에 입력','5-9 모터 기울기 측정 (프롭 끝 높이 4곳 × 4개) → 계산기','5-8 붐 두드림 시험 (LOG_DISARMED = 1, 붐 끝 3회) → fn 기록 후 LOG_DISARMED = 0','FBWA 손 기울이기 시험 (5-4 표)',
      '기체를 리그 바닥판에 줄 여유 0 으로 단단히 묶음 (말뚝·추 ≥ '+N.tether.anchorKg+' kg). 사람은 프롭 회전면 밖 5 m','QSTABILIZE 스로틀 0 → 호버 출력(약 '+nf(100*N.rcouFull)+' %)까지 10 s 동안 천천히 올렸다 내림 × 3 (INS_LOG_BAT_MASK = 1) → 로그 FFT 에서 1P 선이 붐 fn 을 지나가는 스로틀 기록'],
     go:['CG '+nf(N.cgLo)+'~'+nf(N.cgHi)+' 안, 정적 여유 10~22 %','모터 바깥 기울기 3 ± 0.5°, 앞뒤 0 ± 0.5°, 4개 차이 ≤ 0.5°','붐 판정 GO (5-8: 1P/fn ≥ 1.4 또는 ≤ 0.8)','올리는 동안 VIBE < 30 m/s², 클리핑 0','총무게 ≤ 입력 '+I.mVtol+' kg × 1.05'],
     ng:['CG 범위 밖 (배터리로 못 맞춤)','붐·마운트가 눈에 보이게 떨림, 또는 FFT 에서 fn 근처 피크가 1P 피크보다 큼 → 5-8 조치','기울기 허용 밖 → 드릴 지그로 다시 뚫기/심','총무게 > 입력 × 1.15 (추력 여유 재검토)']},
    {id:'T2',t:'테더 호버 — 가운데 줄 1개, 최대 1 m',m:'QSTABILIZE → QHOVER',d:['아래 리그 그림처럼 CG 아래 고리에 줄 1개 (붐 끝에 묶지 않음). 줄 길이로 기어 바닥 최대 '+nf(N.tether.h*1000)+' mm','QSTABILIZE 로 천천히 이륙 → 줄이 팽팽해지기 전 0.5~0.8 m 에서 20~30 s (지면 효과로 학습값이 조금 낮게 나옴)','롤·피치 약 5° 작은 입력, 요 좌우 입력 → 반응 확인, 착륙',
      '진동(떨림·소리)이 보이면 즉시 착륙 → Q_A_RAT_RLL/PIT_P·D 를 50 % 낮추고 다시 (문서 값)','배터리 '+nf(Math.min(3,0.3*N.tHovOnly),1)+' 분 이하 사용 → 로그: VIBE, RATE(ROut·POut·YOut), RCOU 5~8, ESC RPM, CTUN.ThO, BAT','줄 걸림 위험이 크면 대안: 줄 없이 QSTABILIZE 1 m 자유 호버 (ArduPilot 첫 이륙 방식)'],
     go:['스스로 흔들림(진동하는 소리·흔들) 없음','로그 VIBE X/Y/Z < 30 m/s², 클리핑 0','학습된 Q_M_THST_HOVER ≤ '+nf(N.hovThrMax,2)+' (예상 '+nf(N.thrLearn,2)+' ± 20 %, 4.2 V/셀 기준)','RATE.YOut 평균 ≤ 0.1, RCOU 대각·앞뒤 차이 ≤ 5 % (5-9 계산기)'],
     ng:['롤/피치 진동 → Q_A_RAT_*_P·D 50 % 낮춤','VIBE > 60 또는 클리핑 → FC 마운트·프롭 밸런스·붐 (5-8)','학습값 > '+nf(N.hovThrMax,2)+' → 추력 부족 (T0 추력대 다시, 6-6 표)','YOut > 0.1 또는 요가 한쪽으로 계속 돔 → 모터 정렬 (5-9)']},
    {id:'T3',t:'자유 호버 + 노치 확인 + 튜닝 (QAutotune)',m:'QSTABILIZE → QHOVER → QLOITER → QAUTOTUNE',d:['QSTABILIZE 로 5 m 까지 올린 뒤 QHOVER 로 바꿔 1~2 분 (문서: QHOVER 로 이륙하지 않음)','INS_LOG_BAT_OPT = 4 (필터 전·후)로 2 분 호버 → FFT: ESC RPM 노치가 1P·2P 를 따라가는지, 필터 후 피크가 −20 dB 이하인지. 실측 호버 RPM 으로 INS_HNTCH_FREQ = 0.8 × 1P 수정 (설계 '+N.notchF+' Hz)',
      '요 치우침 점검: 무풍 호버 RATE.YOut 평균, RCOU 대각 차이 (5-9)','QLOITER 위치 유지 확인 (GPS) → 안정되면 Q_WVANE_ENABLE = 1 (기수 바람 쪽)','바람 약한 날 QAUTOTUNE: 롤 → 피치 → 요 각각 (배터리 1개당 축 1개), 끝나면 그 모드로 착륙·해제해서 저장','QRTL·QLAND 시험 (낮은 고도, Q_RTL_ALT 25 m)'],
     go:['QLOITER 에서 1 m 원 안에 유지','튜닝 후 Q_A_RAT_RLL_P 가 시작값(' +N.rateP+')의 0.5~3배 범위','바람 '+nf(0.4*N.Vs,0)+' m/s 에서 자세 흔들림 ±5° 이내, 웨더베이닝으로 기수가 바람을 향함'],
     ng:['튜닝 중 진동 → 즉시 QHOVER 로 돌리고 중단, AGGR 0.075','QLOITER 에서 원을 그림(토일렛볼) → 나침반 방향/간섭 재보정','노치 후에도 피크 남음 → HMNCS 에 3차 추가(7), BW 조정','배터리 경고 전압이 호버 2분 안에 뜸']},
    {id:'T4',t:'고정익 활공 점검',m:N.handOK?'MANUAL/FBWA 손던지기':'QHOVER 30 m → FBWA',d:N.handOK?['VTOL 무게 '+I.mVtol+' kg, 실속 '+nf(N.Vs,1)+' m/s → 숙련자 1명이 달리며 수평으로 던지기 가능','FBWA, 푸셔 70 %, Q_ASSIST_SPEED '+N.vAssist+' 켬 (실속 직전 리프트 모터가 받침)','직선 10초 → 스로틀 0 활공 → 기수 숙임/들림 확인 → 푸셔로 회복','반대로 VTOL 이륙 후 5-6 T5 방식으로 해도 됨']:
      ['실속 '+nf(N.Vs,1)+' m/s · '+I.mVtol+' kg → 손던지기는 위험 (생략)','대신 첫 천이(T5) 직후 높은 고도(50 m 이상)에서 스로틀 0 활공 점검','이때 Q_ASSIST_SPEED '+N.vAssist+' 가 실속 직전 리프트 모터로 받쳐 줌'],
     go:['스로틀 0 에서 기수가 천천히 숙여지며 속도 유지 (CG 정상)','FBWA 에서 손 놓고 직진','활공 중 대기속도가 '+N.vMin+'~'+N.vTrim+' m/s'],ng:['기수가 확 들리고 실속 → CG 뒤쪽: 배터리 앞으로','기수가 급히 숙여짐 → CG 앞쪽 또는 PTCH_TRIM 확인','한쪽으로 계속 돔 → 보조익 트림·날개 비틀림']},
    {id:'T5',t:'첫 천이 · 역천이',m:'QLOITER → FBWA → QHOVER',d:['맞바람 방향 직선 '+N.fieldLen+' m 확보 (위 시험장 그림)','QLOITER 로 30 m 까지 상승, 기수를 맞바람으로','FBWA 로 전환 → 스로틀 70~80 % (푸셔). 예상: '+(N.transOK?nf(N.tAcc,1)+' 초 / '+nf(N.dAcc)+' m 에서 '+N.vMin+' m/s':'도달 불가'),'고정익 직선 100 m → QHOVER 로 전환 → '+nf(N.dDec)+' m 안에 정지 → QLAND','로그: ARSP, CTUN.ThO, QTUN, 리프트 전류'],
     go:['천이 시간 ≤ '+(N.transOK?nf(2*N.tAcc,1):'—')+' s (추정 2배 이내, SITL 만충 10~11 s · 21 V 15~17 s), 고도 손실 < 5 m','천이 후 Q_ASSIST 가 직진 중 개입하지 않음','역천이에서 기수 크게 들리지 않음 (< 20°)'],ng:['Q_TRANS_FAIL ('+N.transFail+' s) 발동 → 푸셔 추력/피치 부족','천이 중 고도가 계속 떨어짐 → 리프트 모터 너무 일찍 줄어듦 (Q_TRANSITION_MS 늘림)','대기속도 값이 GPS 속도와 크게 다름 → 피토 위치/호스']},
    {id:'T6',t:'고정익 튜닝 · 실속 · 대기속도 보정',m:'FBWA → AUTOTUNE → FBWB/CRUISE',d:['ARSPD_AUTOCAL = 1 로 넓은 원 선회 5분 → ARSPD_RATIO 저장','AUTOTUNE 모드 (FLTMODE5 = 8)에서 큰 롤·피치 입력 반복 3~5분','실속 시험 전: Q_ASSIST_SPEED = −1 (끔) 으로 바꾸고 기록 → 높은 고도 (≥ 60 m)에서 천천히 감속 실속 → 실측 Vs 기록 (6단계 계산기) → 착륙 후 Q_ASSIST_SPEED 를 새 값으로 되돌림','대기속도계 점검: ARSPD_WIND_WARN 경고 없이 비행, 로그 ARSP 와 GPS 속도 차이가 바람 세기 수준','CRUISE 모드로 TRIM_THROTTLE 확인 (로그 CTUN.ThO 평균)'],
     go:['실측 Vs 가 설계 '+nf(N.Vs,1)+' m/s 의 ±15 %','AUTOTUNE 후 롤/피치 추종 지연 < 0.3 s','순항 스로틀 CTUN.ThO 70~85 % (SITL S7 만충 73 % · 21 V 82~85 %, TRIM_THROTTLE '+N.trimThr+')'],ng:['실속 시 한쪽 날개 급히 떨어짐 → 끝 워시아웃('+W.incTip+'°) 확인, AIRSPEED_MIN 올림','순항 스로틀 > 85 % → 항력 큼/프롭 피치 작음']},
    {id:'T7',t:'자동 비행 · 안전장치 시험',m:'AUTO / RTL / QRTL',d:['VTOL_TAKEOFF → 웨이포인트 3~4개 → VTOL_LAND 미션','고정익 비행 중 RC 끄기 → RTL → 집 위(RTL_RADIUS) QRTL 착륙 (FS_LONG_ACTN 1 + Q_RTL_MODE 1)','QLOITER 호버 중 RC 끄기 → QLAND 가 아니라 QRTL 로 가는지 (Q_OPTIONS 비트 5)','배터리 경고 시험: BATT_LOW_MAH 를 임시로 높여 RTL(BATT_FS_LOW_ACT 1) → 집 위 QRTL 착륙 확인 후 되돌림','천이 실패 시험(선택, 높은 고도): Q_TRANS_FAIL 을 임시로 짧게 → QRTL 로 가는지 확인 후 되돌림'],
     go:['미션 경로 오차 < 10 m, 착륙 위치 오차 < 2 m','RC 끊김(고정익·VTOL 각각)·배터리 경고·천이 실패에서 의도대로 QRTL/QLAND'],ng:['RTL 이 집 반대로 감 → 나침반/EKF','VTOL 중 RC 끊김에 QLAND → Q_OPTIONS 확인','QRTL 강하 중 흔들림 → 호버 튜닝 재확인']},
    {id:'T8',t:'체공 시간 시험',m:'AUTO (원 선회)',d:['호버 2분 + 순항 원 선회, 5분 단위로 늘림','매 비행 후 충전기에 들어간 mAh 기록 → 계산기에 입력','목표: 호버 2분 + 순항 '+nf(N.tMission,1)+' 분 (LOW 경고 전)'],
     go:['실측 순항 소모 '+nf(N.mAhPerMinCr)+' mAh/분 ± 20 %','착륙 후 셀 전압 ≥ 3.7 V (휴지), 모터·ESC < 60 °C'],ng:['소모가 설계의 1.2배 초과 → 항력·피치 점검, 예비량 늘림','배터리 부풀음·과열']}
  ];
  h+=`<h3>5-6. 단계별 시험 비행 계획 (GO / NO-GO)</h3>
<p class="note">각 단계는 GO 조건을 <b>모두</b> 만족해야 다음으로 갑니다. NO-GO 가 하나라도 나오면 원인을 고치고 같은 단계를 반복합니다. 한 번에 한 가지만 바꾸세요.</p>
<div class="fl-flow">${steps.map(s=>`<div><b>${s.id}</b>${ex(s.t)}</div>`).join('')}</div>`;
  steps.forEach(s=>{
    h+=`<div class="part"><h3>${s.id}. ${ex(s.t)} <span class="note" style="font-weight:400">— 모드: ${ex(s.m)}</span></h3><ol class="steps">${s.d.map(x=>`<li>${ex(x)}</li>`).join('')}</ol>
<div class="fl-gng"><div class="fl-go"><b>GO (다음 단계)</b><ul>${s.go.map(x=>`<li>${ex(x)}</li>`).join('')}</ul></div><div class="fl-ng"><b>NO-GO (멈추고 고치기)</b><ul>${s.ng.map(x=>`<li>${ex(x)}</li>`).join('')}</ul></div></div></div>`;
    if(s.id==='T0') h+=drawStand(G,N);
    if(s.id==='T2') h+=drawTether(G,N);
  });
  // 5-7 호버 시험 리그 · 추력대
  const PT0={m:I.mVtol,T:+N.Tlift.toFixed(2),kV:+N.kVfull.toFixed(4),expo:N.expo,s0:N.spinMin,s1:N.spinMax};
  h+=`<h3>5-7. 호버 시험 리그 · 추력대 (T0~T2 준비물)</h3>
<div class="tw"><table><tr><th class="l">장비</th><th class="l">사양 (이 설계 기준)</th><th class="l">쓰는 단계</th></tr>
<tr><td class="l">추력대</td><td class="l">저울 ≥ 5 kg·1 g 단위, 기둥 높이 ≥ 1 D (${nf(Math.max(L.D,300))} mm), 모터판은 리프트 마운트와 같은 볼트 패턴, 저울에 클램프. 프롭은 거꾸로 달고 회전 방향을 바꿔 바람을 위로 → 추력이 저울을 누름</td><td class="l">T0</td></tr>
<tr><td class="l">전류·전압</td><td class="l">${N.cells}S 대응 와트미터(≥ 60 A) 또는 FC 전원모듈 로그</td><td class="l">T0·T2</td></tr>
<tr><td class="l">회전수</td><td class="l">ESC 텔레메트리(양방향 DShot) + 확인용 광학 회전계 또는 휴대폰 소리 스펙트럼 앱</td><td class="l">T0·T1</td></tr>
<tr><td class="l">리그 바닥 · 줄</td><td class="l">합판 ≥ 1.2 × 1.2 m (기어 4점 고정 고리) + 말뚝 또는 추 ≥ ${N.tether.anchorKg} kg. 줄 1개 파단강도 ≥ ${N.tether.line} N (예: 4 mm 다이니마), CG 아래 하드포인트 고리</td><td class="l">T1(줄 여유 0)·T2(여유 ≤ 1 m)</td></tr>
<tr><td class="l">안전</td><td class="l">보안경, 프롭 회전면 밖 5 m, LiPo 백·소화기, 시동 스위치(RCx_OPTION 153), 조종자 + 관측자</td><td class="l">모두</td></tr></table></div>`;
  h+=drawStand(G,N);
  h+=`<div class="fl-calc" data-fc="thr" data-p='${JSON.stringify(PT0)}'><b>T0 추력대 계산기</b> &nbsp; 100 % 추력 (저울) <input class="fl-in" type="number" data-k="tg" placeholder="${Math.round(N.Tlift/g0*1000)}" oninput="flightCalc(this)"> g · 기체 무게 <input class="fl-in" type="number" step="0.01" data-k="m" placeholder="${I.mVtol}" oninput="flightCalc(this)"> kg<div class="o" data-o="r" style="margin-top:6px">—</div></div>`;

  // 5-8 붐 공진
  const PB={fn:+B.fn.toFixed(1),rpmHov:Math.round(N.rpmHov)};
  h+=`<h3>5-8. 붐 공진 측정 — 두드림 시험 · 묶은 상태 FFT</h3>
<p class="note">설계 계산 붐(${B.OD}/${B.ID ?? ''} mm) 1차 굽힘 fn = <b>${nf(B.fn,1)} Hz</b>, 호버 1P = <b>${nf(N.fHov,1)} Hz</b> (${nf(N.rpmHov)} rpm) → 비 ${nf(N.boomR,2)} ${N.boomOK?'(설계 GO)':'(설계에서 이미 주의)'}. 계산은 노드블록·클램프를 완전 강체로 봐서 실제 fn 은 더 낮을 수 있습니다. 회전수가 fn 을 지나갈 때 진동이 커지므로(시동·착륙 직전), 실측으로 확인합니다 (<a href="https://iopscience.iop.org/article/10.1088/1757-899X/1009/1/012059/pdf">IOP 드론 공진 사례</a>, <a href="https://ardupilot.org/plane/docs/common-imu-batchsampling.html">ArduPilot IMU 배치 샘플링</a>).</p>
<ol class="steps">
<li><b>두드림(탭) 시험</b> — 완성 상태(모터·프롭·배터리 장착), 기어로 바닥에 세움. <code>LOG_DISARMED = 1</code>, <code>INS_LOG_BAT_MASK = 1</code>, <code>INS_LOG_BAT_OPT = 0</code> → 재부팅.</li>
<li>각 붐 끝 모터 마운트를 손가락·플라스틱 망치로 <b>위에서 아래로</b> 한 번 톡 → 5 초 기다림, 3회. 같은 방식으로 <b>옆으로</b> 3회 (좌우 굽힘 모드). 붐 4곳(앞·뒤 × 좌·우) 모두.</li>
<li>Mission Planner → 로그 내려받기 → FFT 창(Ctrl+F → FFT, IMU 배치 로그) → 10~100 Hz 에서 가장 큰 봉우리 = fn. FC 로그가 어려우면 휴대폰 소리 스펙트럼 앱을 붐 끝 가까이 대고(붙이지 않음 — 휴대폰 무게가 fn 을 낮춤) 울림 주파수를 읽습니다.</li>
<li><b>묶은 상태 스로틀 올리기</b> (T1): 스로틀 0 → 호버 출력까지 10 s 동안 천천히 × 3. FFT 스펙트로그램에서 1P(ESC RPM ÷ 60) 선이 fn 과 만나는 곳의 진동 크기와 그때 스로틀을 기록.</li>
<li>끝나면 <code>LOG_DISARMED = 0</code>. 결과(fn, 만나는 스로틀)는 파라미터 기록과 같이 커밋 (5-2c).</li></ol>
<div class="tw"><table><tr><th class="l">합격 기준</th><th class="l">GO</th><th class="l">주의 (조치 후 진행)</th><th class="l">NO-GO</th></tr>
<tr><td class="l">탭 3회 반복성</td><td class="l">산포 ≤ 5 %</td><td class="l">5~10 % → 다시</td><td class="l">봉우리가 안 보임 → 측정 방법 바꿈</td></tr>
<tr><td class="l">설계 대비 실측 fn</td><td class="l">설계의 0.8~1.2 배</td><td class="l">0.65~0.8 → 클램프·관통볼트·노드블록 볼트 조임 확인</td><td class="l">&lt; 0.65 → 결합부 헐거움, 비행 금지</td></tr>
<tr><td class="l">호버 1P ÷ fn</td><td class="l">≥ 1.4 (또는 fn 이 1P 보다 25 % 이상 높음)</td><td class="l">1.15~1.4 → ESC RPM 노치 필수, 스풀업 빠르게</td><td class="l">&lt; 1.15 → 붐 Ø25/23 이상으로 보강 또는 길이 단축</td></tr>
<tr><td class="l">SPIN_MIN 회전 1P ÷ fn</td><td class="l">≥ 1.15 (비행 중엔 공진 아래로 안 내려감)</td><td class="l">&lt; 1.15 → Q_M_SPIN_MIN 을 올릴 수 있으면 올림 (≤ 0.20)</td><td class="l">—</td></tr>
<tr><td class="l">묶은 상태 FFT · VIBE</td><td class="l">fn 봉우리 &lt; 1P 봉우리, VIBE &lt; 30 m/s², 클리핑 0</td><td class="l">VIBE 30~60 → 프롭 밸런싱, FC 방진</td><td class="l">VIBE &gt; 60 또는 클리핑 → 원인 해결 전 이륙 금지</td></tr>
<tr><td class="l">노치 효과 (T3, INS_LOG_BAT_OPT = 4)</td><td class="l">필터 후 1P·2P 봉우리 ≤ 필터 전 −20 dB</td><td class="l">−10~−20 dB → HMNCS·BW 조정</td><td class="l">—</td></tr></table></div>
<div class="fl-calc" data-fc="boom" data-p='${JSON.stringify(PB)}'><b>붐 공진 계산기</b> &nbsp; 탭 fn ① <input class="fl-in" type="number" step="0.1" data-k="f1" oninput="flightCalc(this)"> ② <input class="fl-in" type="number" step="0.1" data-k="f2" oninput="flightCalc(this)"> ③ <input class="fl-in" type="number" step="0.1" data-k="f3" oninput="flightCalc(this)"> Hz · 호버 RPM (ESC 로그) <input class="fl-in" type="number" data-k="rpm" placeholder="${Math.round(N.rpmHov)}" oninput="flightCalc(this)"> · SPIN_MIN 때 RPM <input class="fl-in" type="number" data-k="rmin" oninput="flightCalc(this)">
<div class="tw"><table><tr><td class="l">실측 fn</td><td class="l o" data-o="fn">—</td></tr><tr><td class="l">호버 1P ÷ fn</td><td class="l o" data-o="ratio">—</td></tr><tr><td class="l">SPIN_MIN 1P ÷ fn</td><td class="l o" data-o="spin">—</td></tr></table></div></div>`;

  // 5-9 모터 정렬
  const tiltMM=L.D*Math.sin(3*Math.PI/180), tolMM=L.D*Math.sin(0.5*Math.PI/180);
  const PA={D:L.D,tilt:3};
  h+=`<h3>5-9. 리프트 모터 정렬 측정 · 로그 확인</h3>
<p class="note">X 프레임은 모터를 붐 축 기준 <b>바깥쪽으로 3°</b> 기울여 요 조종력을 키웁니다 (H 프레임은 안쪽). 몇 도만 틀려도 한쪽 요가 사라질 수 있습니다 (<a href="https://ardupilot.org/plane/docs/quadplane-building.html">Building a QuadPlane</a>, <a href="https://ardupilot.org/plane/docs/quadplane-vtol-tuning-process.html">VTOL 튜닝 8단계</a>). 회전 방향을 바꾸면 기울임 방향도 반대여야 합니다.</p>
<ol class="steps">
<li>기체를 평평한 탁자에 놓고 동체 기준면을 수평계로 0 ± 0.2° 로 받침 (5-4 수평 기준과 같은 면).</li>
<li>각 모터 프롭(지름 ${nf(L.D)} mm)을 붐과 <b>직각</b>으로 돌려 바깥쪽 끝 h<sub>o</sub>, 안쪽 끝 h<sub>i</sub> 의 탁자 위 높이를 잽니다 (자·캘리퍼, 0.5 mm). 다음 붐과 <b>나란히</b> 돌려 앞 끝 h<sub>f</sub>, 뒤 끝 h<sub>r</sub>.</li>
<li>바깥 기울기 = asin((h<sub>i</sub> − h<sub>o</sub>) ÷ D) → 목표 3° = 안쪽 끝이 <b>${nf(tiltMM,1)} mm 높음</b> (허용 ± ${nf(tolMM,1)} mm = ± 0.5°). 앞뒤 기울기 = asin((h<sub>r</sub> − h<sub>f</sub>) ÷ D) → 0 ± 0.5°.</li>
<li>디지털 각도계(0.1°)를 모터 종 윗면에 올려 같은 값을 교차 확인. 허용 밖이면 관통볼트 구멍을 3° 드릴 지그로 다시 뚫거나 심으로 맞춤 (클램프를 돌려 맞추지 않음).</li>
<li><b>로그 확인</b> (T2·T3, 무풍 호버, 조종 입력 없음): RATE.YOut 평균 ≤ 0.1 (문서), RCOU 반시계 쌍(M1·M2) − 시계 쌍(M3·M4) 평균 차이 ≤ 5 %, 앞 쌍 − 뒤 쌍 ≤ 5 % (CG), 오른 − 왼 ≤ 5 %.</li></ol>
<div class="fl-calc" data-fc="align" data-p='${JSON.stringify(PA)}'><b>모터 기울기 계산기</b> (mm, 탁자 위 높이)<div class="tw"><table><tr><th>모터</th><th>안쪽 h<sub>i</sub></th><th>바깥 h<sub>o</sub></th><th>앞 h<sub>f</sub></th><th>뒤 h<sub>r</sub></th><th class="l">결과</th></tr>`+
    [['M1 앞오른쪽',1],['M2 뒤왼쪽',2],['M3 앞왼쪽',3],['M4 뒤오른쪽',4]].map(([n,i])=>`<tr><td class="l">${n}</td>`+['i','o','f','r'].map(k=>`<td><input class="fl-in" type="number" step="0.5" data-k="${k}${i}" oninput="flightCalc(this)"></td>`).join('')+`<td class="l o" data-o="a${i}">—</td></tr>`).join('')+
    `<tr><td class="l" colspan="5">4개 비교</td><td class="l o" data-o="sum">—</td></tr></table></div></div>
<div class="fl-calc" data-fc="yaw" data-p='{"pwmMin":1000,"pwmMax":2000}'><b>호버 로그 계산기</b> &nbsp; RCOU 평균 (µs): C5 M1 <input class="fl-in" type="number" data-k="c5" oninput="flightCalc(this)"> C6 M2 <input class="fl-in" type="number" data-k="c6" oninput="flightCalc(this)"> C7 M3 <input class="fl-in" type="number" data-k="c7" oninput="flightCalc(this)"> C8 M4 <input class="fl-in" type="number" data-k="c8" oninput="flightCalc(this)"> · RATE.YOut 평균 <input class="fl-in" type="number" step="0.01" data-k="yo" oninput="flightCalc(this)">
<div class="tw"><table><tr><td class="l">모터 출력 균형</td><td class="l o" data-o="rc">—</td></tr><tr><td class="l">요 출력</td><td class="l o" data-o="yo">—</td></tr></table></div></div>
<p class="note"><b>요가 여전히 약하면</b> (QAutotune 뒤에도 바람에 밀림): 바깥 기울기를 4~5° 로 늘립니다. ArduCopter 제어기 담당 Leonard Hall 은 원주 방향 3~5° 를 권하고 효율 손실은 작다고 했습니다 (<a href="https://discuss.ardupilot.org/t/circumferential-motor-tilt-for-increased-yaw-authority/83570">Discourse</a>). 그래도 부족하면 Q_WVANE 로 기수를 바람 쪽으로 두는 운용이 먼저입니다.</p>`;

  /* ===================== 6단계 ===================== */
  h+=`<h2 style="margin-top:28px">6단계. 실측 보정 — 무게 · 무게중심 · 추력 맞추기</h2>
<p class="note">설계의 무게·CG·추력은 추정치(±20 %)입니다. 부품을 저울로 재고, 조립한 기체의 CG 를 측정하고, 첫 호버 로그로 실제 추력 여유를 확인해서 설계와 비교합니다. 아래 칸에 숫자를 넣으면 바로 계산됩니다 (입력값은 저장되지 않으니 결과를 적어 두세요).</p>`;

  // 6-1 부품 무게
  const itemsP=p.items.map(q=>({n:q.n,g:q.g,x:q.x,c:q.c}));
  const PP={items:itemsP,xCG:A.xCG,xBatMin:Math.round(p.xBatMin),xBatMax:Math.round(p.xBatMax),mIn:I.mVtol*1000};
  h+=`<h3>6-1. 부품 무게 재기</h3><ol class="steps">
<li>저울 2개 준비: <b>0.1 g 단위 (최대 500 g)</b> 주방/약저울 = 서보·출력물·볼트, <b>1 g 단위 (최대 5 kg 이상)</b> = 배터리·날개·조립품.</li>
<li>영점(TARE) → 같은 물건 3번 재서 평균. 선이 달린 부품은 선까지 저울 위에 올림.</li>
<li>출력물은 <b>출력 직후</b> 서포트 제거 후 무게 (단일벽 PLA 는 유량·벽 두께에 따라 ±10~15 % 달라짐) → 설계보다 15 % 넘게 무거우면 다음 출력 유량을 낮춤.</li>
<li>아래 표의 “실측”칸에 입력 (빈칸은 추정치로 계산). 아래 결과가 조립 전에 배터리 위치와 총무게를 미리 알려줍니다.</li></ol>`;
  h+=`<div class="fl-calc" data-fc="parts" data-p='${JSON.stringify(PP).replace(/'/g,'&#39;')}'><div class="tw"><table><tr><th class="l">부품</th><th>구분</th><th>추정 (g)</th><th>x (mm)</th><th>실측 (g)</th><th class="l">차이</th></tr>`+
    itemsP.map((q,i)=>`<tr><td class="l">${ex(q.n)}</td><td>${{A:'공통',V:'VTOL',B:'배터리'}[q.c]}</td><td>${q.g}</td><td>${q.x}</td><td><input class="fl-in" type="number" step="0.1" data-k="w${i}" placeholder="${q.g}" oninput="flightCalc(this)"></td><td class="l" data-o="d${i}"></td></tr>`).join('')+
    `</table></div>
<div class="cards"><div class="card"><div class="k">총무게 (실측+추정)</div><div class="v o" data-o="tot">${nf(N.mEst)} g</div><div class="s">실측 입력 <span data-o="cnt">0 / ${itemsP.length}</span></div></div>
<div class="card"><div class="k">입력 VTOL 무게와 비교</div><div class="v o" style="font-size:16px" data-o="ratio">${nf(N.mEst/(I.mVtol*1000),3)} ×</div><div class="s">페이지 “VTOL 무게” ${I.mVtol} kg</div></div>
<div class="card"><div class="k">→ 새 VTOL 무게 / 비행기 무게</div><div class="v o" style="font-size:17px"><span data-o="vtol">${nf(N.mEst/1000,2)} kg</span> / <span data-o="plane">${nf((N.mEst-N.mVonly)/1000,2)} kg</span></div><div class="s">비행기 무게 = 총무게 − VTOL 전용 부품</div></div>
<div class="card"><div class="k">CG 맞는 배터리 중심 x</div><div class="v o" style="font-size:17px" data-o="xbat">${nf(p.xBat)} mm</div><div class="s">배터리 베이 ${Math.round(p.xBatMin)} ~ ${Math.round(p.xBatMax)}</div></div></div></div>`;

  // 6-2 CG 측정
  const S=N.sGear;
  const PC={x1:S.x1,x2:S.x2,xCG:A.xCG,cgLo:Math.round(N.cgLo),cgHi:Math.round(N.cgHi),xNP:A.xNP,MAC:W.MAC,mIn:I.mVtol,mBat:Math.round(p.mBat),Vs:A.Vs_v,Tmax:+N.Tlift.toFixed(2),d:L.d};
  h+=`<h3>6-2. 무게중심(CG) 측정 — 저울 2개 방법</h3>`;
  h+=drawCG(G,N);
  h+=`<ol class="steps">
<li>비행 상태 그대로 조립 (배터리·프롭·해치 모두 장착, 배터리는 계산한 x ${nf(p.xBat)} 에 맞춤).</li>
<li>같은 높이의 저울 2개를 ${ex(S.txt)} 아래에 놓음: 앞 접점 x1 = <b>${S.x1}</b>, 뒤 접점 x2 = <b>${S.x2}</b> (코 끝에서, 받침 접점은 뾰족한 막대로 정확히).</li>
<li>동체 윗면 평평부(x ${Fu.xSad0}~${Fu.st[8].x})가 수평인지 수평계로 확인 (±0.5°). 아니면 낮은 쪽 저울 위에 판을 끼움.</li>
<li>두 저울 W1, W2 읽기 → <b>x_CG = x1 + W2 × (x2 − x1) ÷ (W1 + W2)</b> → 아래 칸에 입력.</li>
<li>교차 확인 (손가락 방법): 날개 아래 좌우 붐 바로 바깥 (y = ±${W.yb+40})에서 LE 뒤 <b>${A.xCG-W.xLE} mm</b> (= 목표 CG, ${nf((A.xCG-W.xLE)/W.MAC*100)} % MAC) 지점을 손가락 끝으로 받쳐 수평이면 OK. 허용 LE 뒤 ${nf(N.cgLo-W.xLE)} ~ ${nf(N.cgHi-W.xLE)} mm.</li></ol>`;
  h+=`<div class="fl-calc" data-fc="cg" data-p='${JSON.stringify(PC)}'><b>CG 계산기</b> &nbsp; W1 (앞) <input class="fl-in" type="number" data-k="w1" oninput="flightCalc(this)"> g &nbsp; W2 (뒤) <input class="fl-in" type="number" data-k="w2" oninput="flightCalc(this)"> g &nbsp; 배터리 무게 <input class="fl-in" type="number" data-k="wb" placeholder="${Math.round(p.mBat)}" oninput="flightCalc(this)"> g
<div class="tw"><table><tr><td class="l">총무게</td><td class="l o" data-o="m">—</td></tr><tr><td class="l">측정 CG x (허용 ${Math.round(N.cgLo)} ~ ${Math.round(N.cgHi)})</td><td class="l o" data-o="x">—</td></tr><tr><td class="l">목표 ${A.xCG} 와 차이</td><td class="l o" data-o="dx">—</td></tr>
<tr><td class="l">정적 여유 SM (중립점 x ${nf(A.xNP)})</td><td class="l o" data-o="sm">—</td></tr><tr><td class="l">CG 를 목표로 옮기려면</td><td class="l o" data-o="bat">—</td></tr>
<tr><td class="l">이 무게의 속도 설정</td><td class="l o" data-o="vs">—</td></tr><tr><td class="l">호버 추력 여유 (MN501-S 최대추력 ${nf(N.Tlift,1)} N 기준)</td><td class="l o" data-o="hov">—</td></tr><tr><td class="l">판정</td><td class="l o" data-o="go">—</td></tr></table></div></div>`;
  h+=`<p class="note">감도 (설계 무게 ${nf(N.mEst)} g 기준): 배터리 10 mm 이동 → CG ${nf(N.cgPer10Bat,1)} mm · 코(x ${N.xNose})에 10 g → CG ${nf(N.cgPer10gNose,1)} mm 앞으로 · 꼬리에 10 g → CG ${nf(N.cgPer10gTail,1)} mm 뒤로 · CG 10 mm = 정적 여유 ${nf(10/W.MAC*100,1)} %MAC.</p>`;

  // 6-3 수직 CG (선택)
  const PT={l:S.x2-S.x1,zG:Fu.gear.zG,zThr:P.z,dzOK:Math.round(0.1*Fu.H)};
  h+=`<h3>6-3. 수직 CG (선택) — 푸셔 추력선과 비교</h3>`;
  h+=drawTilt(G,N);
  h+=`<p class="note">뒤 저울 아래에 받침 h 를 넣어 기울이면 뒤 저울 값이 W2 → W2′ 로 줄어듭니다. 받침 접점 높이 기준 CG 높이 = l × (W2 − W2′) ÷ (W × tanθ). 추력선(z ${nf(P.z,1)})과 ${PT.dzOK} mm 넘게 차이 나면 스로틀을 바꿀 때 기수가 들리거나 숙여지므로, 푸셔 마운트에 ${'1~2'}° 하향/상향 심을 넣거나 TRIM 로 보정합니다. 설계 추정 z_CG = ${nf(p.zCG,1)}.</p>`;
  h+=`<div class="fl-calc" data-fc="tilt" data-p='${JSON.stringify(PT)}'>총무게 W <input class="fl-in" type="number" data-k="m" oninput="flightCalc(this)"> g · 수평 W2 <input class="fl-in" type="number" data-k="w2" oninput="flightCalc(this)"> g · 기울인 W2′ <input class="fl-in" type="number" data-k="w2t" oninput="flightCalc(this)"> g · 받침 h <input class="fl-in" type="number" data-k="h" placeholder="${Math.round((S.x2-S.x1)*Math.sin(8*Math.PI/180))}" oninput="flightCalc(this)"> mm<div class="o" data-o="z" style="margin-top:6px">—</div></div>`;

  // 6-4 비행 로그 → 보정
  const PL={Tmax:+N.Tlift.toFixed(2),kV:+N.kVfull.toFixed(4),mIn:I.mVtol,Vs:A.Vs_v,mAh:N.mAh,lowMah:N.lowMah,mAhCr:N.mAhPerMinCr};
  h+=`<h3>6-4. 시험 비행 결과로 보정 (T2·T6·T8 뒤)</h3>
<div class="fl-calc" data-fc="log" data-p='${JSON.stringify(PL)}'><div class="tw"><table>
<tr><td class="l">실측 총무게 (kg)</td><td><input class="fl-in" type="number" step="0.01" data-k="m" placeholder="${I.mVtol}" oninput="flightCalc(this)"></td><td class="l"></td></tr>
<tr><td class="l">학습된 Q_M_THST_HOVER (T2·T3 뒤 파라미터 값)</td><td><input class="fl-in" type="number" step="0.01" data-k="h" placeholder="${nf(N.thrLearn,2)}" oninput="flightCalc(this)"></td><td class="l o" data-o="tw">—</td></tr>
<tr><td class="l">실측 실속속도 (m/s, T6 로그 ARSP)</td><td><input class="fl-in" type="number" step="0.1" data-k="vs" placeholder="${nf(A.Vs_v,1)}" oninput="flightCalc(this)"></td><td class="l o" data-o="vs2">—</td></tr>
<tr><td class="l">순항 구간 소모 mAh / 구간 시간 (분)</td><td><input class="fl-in" type="number" data-k="mah" oninput="flightCalc(this)"> / <input class="fl-in" type="number" data-k="min" oninput="flightCalc(this)" style="width:56px"></td><td class="l o" data-o="end">—</td></tr>
</table></div></div>`;

  // 6-5 페이지 입력 업데이트
  h+=`<h3>6-5. 설계 페이지 입력값 업데이트</h3><ol class="steps">
<li><b>먼저 고정</b>: 고급 입력의 “코 연장”에 지금 기체 값 <code>${Fu.ext}</code> 을 숫자로 적습니다 (자동이면 무게를 바꿀 때 동체 길이가 다시 계산됨).</li>
<li>위쪽 막대 <b>VTOL 무게</b> = 6-2 에서 잰 총무게 (kg). <b>비행기 무게</b> = 총무게 − VTOL 전용 부품 (리프트 모터·프롭·ESC·마운트·붐 앞 연장·리프트 전원선, 추정 ${nf(N.mVonly)} g → 6-1 표의 “VTOL” 행 실측 합).</li>
<li><b>주의 — 이미 만든 기체에는 치수를 다시 적용하지 마세요.</b> 무게를 바꾸면 페이지가 날개 시위·꼬리·붐까지 새로 계산합니다. 만든 기체에 쓰는 값은 실속속도, 배터리 방전율, 리프트 추력 여유, 검증표의 “동력·무게” 항목뿐입니다. 치수 변화는 다음 버전(재출력) 때 반영합니다.</li>
<li>이 5·6단계 숫자(AIRSPEED_MIN, Q_M_THST_HOVER, 배터리 경고 등)도 새 무게로 다시 계산되므로, 바뀐 파라미터만 FC 에 다시 씁니다 (6-4 계산기 값이 우선).</li>
<li>실측이 설계보다 <b>10 % 넘게</b> 무거우면 무게 예산표(8번 섹션)에서 어떤 부품이 무거운지 찾아 다음 출력에서 줄입니다.</li></ol>`;

  // 6-6 문제별 조치
  const fix=[
    ['CG 가 앞쪽 (x < '+nf(N.cgLo)+')','배터리를 뒤로 (10 mm → CG '+nf(N.cgPer10Bat,1)+' mm). 베이 끝 '+Math.round(p.xBatMax)+' 까지 가능','배터리로 안 되면 코 연장을 줄인 새 동체 앞부분 출력 (페이지에 코 연장 값 입력)'],
    ['CG 가 뒤쪽 (x > '+nf(N.cgHi)+')','배터리를 앞으로. 그래도 부족하면 코 끝(x '+N.xNose+')에 납 추: 1 mm 당 '+nf(N.mEst/(A.xCG-N.xNose),1)+' g','꼬리 쪽 무게 줄이기 (꼬리 10 g = CG '+nf(N.cgPer10gTail,1)+' mm), 코 연장 늘린 새 동체'],
    ['정적 여유 < 10 % (피치 예민, 손 놓으면 기수 들림)','CG 를 앞으로 (10 mm = '+nf(10/W.MAC*100,1)+' %MAC)','수평꼬리 시위/면적 키우기 (Vh 현재 '+nf(A.Vh,3)+')'],
    ['정적 여유 > 22 % (기수 무거움, 착륙 때 승강타 부족)','CG 를 뒤로, 승강타 위 각도 +3°','수평꼬리 설치각 −1° 심 (설계 계산 '+nf(A.itExact,1)+'°)'],
    ['호버 스로틀 > '+nf(N.hovThrMax,2)+' (추력 여유 < 1.7)','T0 추력대로 모터 1개 최대추력 재측정 (추정값 '+nf(N.Tlift/g0,2)+' kgf @'+L.inch+'"), 셀 수 확인 (KV'+N.LM.kv+' → '+N.LM.cells+'S), 무게 줄이기','프롭을 기하 상한 '+(L.geoIn||L.inch)+'" 로 (기하 한계: 좌우 디스크 간격 '+nf(G.clr.diskLR)+' mm, 디스크–동체 '+nf(G.clr.diskFus)+' mm) 또는 리프트 추진계 교체'],
    ['호버 중 한쪽 모터만 출력 높음 (로그 RCOU)','CG 가 앞/뒤로 치우침 → 6-2 다시, 모터 수직(기울기) 확인','붐 비틀림 → 클램프 볼트, 노드블록 확인'],
    ['진동 VIBE > 30','프롭 밸런스, FC 방진 패드, 하모닉 노치 주파수 FFT 로 맞춤','붐 고유진동수 '+nf(B.fn)+' Hz 가 1P '+nf(B.nHov)+' Hz 와 가까우면 붐 두께/지지 변경'],
    ['실측 실속속도가 설계보다 15 % 넘게 높음','AIRSPEED_MIN·Q_ASSIST_SPEED 를 6-4 값으로 올림','날개 표면·워시아웃 점검, 무게 감소'],
    ['천이가 Q_TRANS_FAIL 안에 안 끝남','푸셔 프롭 피치 올림 (현재 '+P.inch+'×'+p.pitchIn+'), 천이 때 스로틀 100 %','푸셔 모터/ESC 를 한 단계 큰 것으로'],
    ['순항 전류가 설계의 1.2배 초과','TRIM_THROTTLE·AIRSPEED_CRUISE 낮춤, 착륙장치·피토·틈새 항력 점검','배터리 용량 키우고 무게 예산 다시']
  ];
  h+=`<h3>6-6. 설계와 다를 때 고칠 것</h3><div class="tw"><table><tr><th class="l">증상 (측정값)</th><th class="l">먼저 할 것 (쉬움)</th><th class="l">그래도 안 되면 (설계 변경)</th></tr>`+
    fix.map(r=>`<tr><td class="l"><b>${ex(r[0])}</b></td><td class="l">${ex(r[1])}</td><td class="l">${ex(r[2])}</td></tr>`).join('')+`</table></div>`;
  h+=`<p class="note">CG 허용 띠 폭은 ${nf(N.cgHi-N.cgLo)} mm 이고, 배터리만으로 맞출 수 있는 범위는 약 ±${nf((p.xBatMax-p.xBatMin)/2*p.mBat/N.mEst)} mm 입니다 (배터리 ${nf(p.mBat)} g). 띠 폭 전체를 배터리로 옮기려면 ${nf((N.cgHi-N.cgLo)*N.mEst/p.mBat)} mm 이동 필요.</p>`;
  return h;
}

root.render_flight=render_flight; root.flightCalc=flightCalc; root.flightNumbers=flightNumbers;
if(typeof module!=='undefined'&&module&&module.exports) Object.assign(module.exports,{render_flight,flightCalc,flightNumbers});
})(typeof window!=='undefined'?window:globalThis);
