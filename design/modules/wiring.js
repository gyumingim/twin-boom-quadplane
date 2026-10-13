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

/* ---------------- 리프트 모터 (사용자 보유품) ----------------
   T-MOTOR MN501-S KV360 ×4 (상품번호 QQ23356), 6S 전용. 공식: 175 g, 피크 40 A / 180 s, 권장 프롭 17~18", 권장 ESC T-MOTOR AIR 40A
     https://store.tmotor.com/product/mn501-s-kv360-motor-navigator-type.html
   설계 프롭(b=1800 → 16")의 최대추력·전류는 T-MOTOR 시험표 역산 추정(16" 2.95 kgf · 23.9 A @22.2 V, 만충 약 27 A)
     — design/research/rev3_prep/mn501s_max_weight.md "검증" 장. 설계 본문(computeDesign) 프리셋 값이 있으면 그것을 씀.
   모터 극 수 28 은 추정(공식 표기 확인 못 함) — 종 안쪽 자석을 세어 확인. */
const LIFT_MOTOR={name:'T-MOTOR MN501-S KV360',kv:360,cells:6,TmaxKg:2.95,Iclass:23.9,IclassFull:27.1,Ipeak:40,poles:28,propRec:17,
  stockEsc:'T-MOTOR AIR 40A (공식 권장, 40 A)'};
const COMPASS_NEED={hi:200,mid:150,mag:200};   // 나침반 최소 거리 mm: 메인선·PDB(대전류) / 리프트·푸셔 전원선 / 모터·ESC
const PACK_MAH=[2200,2600,3000,3300,4000,4500,5000,5200,6000,6600,8000,10000,12000,16000,22000];

/* ---------------- rev3.8 (CR-E1): 비행 제어 = 폰 + STM32 보드 ----------------
   사용자 결정 (2026-10-11): ArduPilot FC 를 쓰지 않고 폰(Samsung Galaxy S24) + STM32 H 시리즈 보드로 비행 제어.
   보드 권장 = Matek H743-WING V3 (STM32H743, PWM 13, IMU 2 + 기압계, 서보 BEC 8 A) — design/research/avionics/PHONE_STM32.md 2절.
   출력 묶음(같은 묶음 = 같은 주기·프로토콜): 1/2 · 3/4/5/6 · 7/8/9/10 · 11/12 · 13 (ArduPilot 보드 문서 https://ardupilot.org/plane/docs/common-matekh743-wing.html).
   ▼ 출력 배정은 이 표 한 곳에서만 정함 (H2). 배선도·커넥터 표·모터 그림·5단계 ArduPilot 참고 표가 모두 이 표를 읽음.
     리프트 4 = 묶음 3~6 (DShot/400 Hz), 서보 6 = 묶음 7~10 + 11/12 (50 Hz), 푸셔 = 묶음 1/2 → 서로 다른 주기가 한 묶음에 섞이지 않음.
     ArduPilot 을 이 보드에 올릴 때는 SERVOn = 보드 출력 Sn 이므로 fn(SERVOn_FUNCTION) 만 넣으면 같은 배선 그대로 씀.
     계획서 7절 표 A(리프트 SERVO5~8)는 이 보드에서 리프트가 묶음 3~6 / 7~10 에 걸쳐 DShot 을 못 쓰므로 따르지 않음. */
const MCU_BOARD={name:'Matek H743-WING V3',mcu:'STM32H743VIT6 (480 MHz)',pwm:13,size:'54 × 36 × 13 mm',g:30,
  groups:[[1,2],[3,4,5,6],[7,8,9,10],[11,12],[13]],src:'https://ardupilot.org/plane/docs/common-matekh743-wing.html'};
const OUT_MAP=[
  {o:1, k:'push', dev:'푸셔 ESC',             fn:70,fnN:'Throttle',side:'C',hz:'400 Hz 또는 DShot (묶음 1/2)'},
  {o:2, k:'spare',dev:'예비',                 fn:0, fnN:'—',       side:'C',hz:'묶음 1/2'},
  {o:3, k:'M1',   dev:'리프트 M1 앞 오른쪽 ESC',fn:33,fnN:'Motor1', side:'R',hz:'DShot300 (묶음 3~6)'},
  {o:4, k:'M2',   dev:'리프트 M2 뒤 왼쪽 ESC', fn:34,fnN:'Motor2', side:'L',hz:'DShot300 (묶음 3~6)'},
  {o:5, k:'M3',   dev:'리프트 M3 앞 왼쪽 ESC', fn:35,fnN:'Motor3', side:'L',hz:'DShot300 (묶음 3~6)'},
  {o:6, k:'M4',   dev:'리프트 M4 뒤 오른쪽 ESC',fn:36,fnN:'Motor4', side:'R',hz:'DShot300 (묶음 3~6)'},
  {o:7, k:'ailL', dev:'왼 보조익 서보',        fn:4, fnN:'Aileron', side:'L',hz:'50 Hz (묶음 7~10)'},
  {o:8, k:'ailR', dev:'오른 보조익 서보',      fn:4, fnN:'Aileron', side:'R',hz:'50 Hz (묶음 7~10)',rev:'방향이 반대면 반전'},
  {o:9, k:'eleR', dev:'오른 승강타 서보 (수평판 R)',fn:19,fnN:'Elevator',side:'R',hz:'50 Hz (묶음 7~10)'},
  {o:10,k:'eleL', dev:'왼 승강타 서보 (수평판 L)', fn:19,fnN:'Elevator',side:'L',hz:'50 Hz (묶음 7~10)',rev:'반전 후보 — 지상에서 두 쪽이 같은 방향인지 보고 정함 (Q11)'},
  {o:11,k:'rudL', dev:'왼 방향타 서보',        fn:21,fnN:'Rudder',  side:'L',hz:'50 Hz (묶음 11/12)'},
  {o:12,k:'rudR', dev:'오른 방향타 서보',      fn:21,fnN:'Rudder',  side:'R',hz:'50 Hz (묶음 11/12)',rev:'방향이 반대면 반전'},
  {o:13,k:'led',  dev:'LED · 예비',            fn:0, fnN:'—',       side:'C',hz:'묶음 13'}
];
/* 승강타 서보 |y| — iface_tail.ELEV_SERVO_Y (b 2050). computeDesign 에 키가 없어 여기 한 곳에 적음 (통합 담당 요청: G.tail.ySvE 로 내보내기) */
const ELEV_SERVO_Y=154;
const OUT=k=>OUT_MAP.find(q=>q.k===k)||{o:0};
const OUT_USED=OUT_MAP.filter(q=>q.fn>0).length;               // 11 = 조종면 6 + 푸셔 1 + 리프트 4
const BDMASK=OUT_MAP.filter(q=>/^M\d$/.test(q.k)).reduce((s,q)=>s+(1<<(q.o-1)),0);   // ArduPilot SERVO_BLH_BDMASK (리프트 출력 비트)
/* 조종기 채널 (H1 해결: 채널 8 = 비행 모드, 비상정지는 채널 9 로 옮김 — STM32 펌웨어와 ArduPilot 참고 표가 같은 배정) */
const rcChanMap=[[1,'보조익 (롤)'],[2,'승강타 (피치)'],[3,'스로틀'],[4,'방향타 (요)'],[7,'시동/정지 스위치'],[8,'비행 모드 6단 스위치'],[9,'모터 비상정지 스위치'],[10,'예비']];
/** comp 사본: rev3.8 은 FC 자리(comp.fc, legacy)가 비고 STM32 보드가 comp.mcu → 배선 계산의 'FC' 는 STM32 보드 자리 */
const compOf=G=>{ const c0=G.fus.comp; return Object.assign({},c0,c0.mcu?{fc:c0.mcu,fcLegacy:c0.fc}:{}); };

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
  const p=G.parts,W=G.wing,F=G.fus,B=G.boom,L=G.lift,P=G.push,T=G.tail,A=G.aero,S=G.spar,c=compOf(G);
  /* 설계 본문(computeDesign)의 리프트 모터 프리셋·셀 수·프롭별 최대추력/전류를 우선 사용 (한 곳에서만 정함). 입력 liftMotor 가 객체이면 그 값으로 덮어씀 (문자열 'mn501s' 는 프리셋 이름이라 병합하지 않음). */
  const dm=(L&&L.motor&&L.isLM)?{name:L.motor.name,kv:L.motor.kv||LIFT_MOTOR.kv,cells:L.cells||L.motor.cells||LIFT_MOTOR.cells,
    TmaxKg:+(L.Tmax/9.81).toFixed(2),Iclass:L.Imax||LIFT_MOTOR.Iclass,IclassFull:L.ImaxFull||LIFT_MOTOR.IclassFull,Ipeak:L.motor.Ipeak||LIFT_MOTOR.Ipeak,
    propRec:(L.motor.propRec?L.motor.propRec[0]:LIFT_MOTOR.propRec)}:{};
  const LM=Object.assign({},LIFT_MOTOR,dm,(G.I&&G.I.liftMotor&&typeof G.I.liftMotor==='object')?G.I.liftMotor:{});
  const b=W.b, cells=LM.cells, Vb=cells*3.7, Vfull=cells*4.2, Vmin=cells*3.3, Vld=cells*3.5;   // Vld = 최대 부하 때 처진 전압
  const nSer=cells>6?Math.ceil(cells/6):1, packS=cells/nSer;                                     // 6S 초과면 6S 팩 직렬 (MN501-S 는 6S → 팩 1개)
  /* ---- 리프트 전류 (MN501-S, 프롭별 표 기준) ----
     전력은 운동량 이론(computeParts와 같은 식, 최대 FM 0.55·η 0.80)을 지금 설계 프롭 지름으로 계산 → 전압으로 나눔(참고).
     ESC·3상선은 모터 표의 공칭 전압 최대전류(Iclass)와 비교해 큰 값으로 고르고, 만충 전류(IclassFull)가 ESC 정격 이하인지 확인. */
  const A1=Math.PI*(L.R/1000)**2, TmaxN=LM.TmaxKg*9.81;
  const PlMax=Math.pow(TmaxN,1.5)/Math.sqrt(2*1.225*A1)/(0.55*0.80);
  const IlMom=PlMax/Vld, IlMax=LM.Iclass||IlMom, IlFull=Math.max(IlMax,LM.Iclass||0), IlCharged=LM.IclassFull||1.15*IlFull;   // 표 값이 있으면 표 우선 (운동량 이론은 참고)
  const IlHov=p.PhovE/Vb, IlHovW=IlHov*Math.pow(p.ThovW/p.Thov,1.5);
  const thrHov=p.Thov/TmaxN, twLift=4*LM.TmaxKg/G.I.mVtol;
  const IpMax=(p.Ipush>0&&isFinite(p.Ipush))?p.Ipush:p.PpE/Vld, IpCr=p.Pcr/Vb;                       // 푸셔 최대전류: 설계 본문 모터·프롭 모델(속도 0~25 m/s 중 최대, AT3520 6S) 우선
  const kvPush=rnd(p.kvPush*(p.cells*3.7*0.85)/(cells*3.7*0.85)/10)*10;                        // 같은 rpm을 이 셀 수로 내는 푸셔 KV (푸셔 모델 [확인 필요])
  /* ---- ESC 정격 (연속 ≥ 1.5 × 최대전류, 감사 권장 30~40 A 6S급과 같은 여유) ---- */
  const ESC_A=[20,30,40,50,60,80,100];
  const escL=ESC_A.find(a=>a>=1.5*IlFull)||120, escP=ESC_A.find(a=>a>=1.5*IpMax)||120;
  const stockOk=40>=1.5*IlFull&&40>=IlCharged;
  const nEle=T.nElevServo||1, nServo=4+nEle, svPk=SERVO_PK[p.servoG]||1.5, Vs=p.servoG>=22?7.4:6.0;   // rev3.8: 보조익 2 + 방향타 2 + 승강타 nEle (2)
  const IsvPk=nServo*svPk, IsvAvg=0.25*IsvPk;
  const becA=[3,5,8,10,12,15,20].find(a=>a>=1.5*0.6*IsvPk)||20;     // 서보 nServo개 중 60 %가 동시에 피크 → ×1.5 여유
  const Iav5=1.0, Pav=5*Iav5;                                          // STM32 보드+GPS+RX+대기속도계+부저/LED ≈ 5 V 1 A (폰은 자체 배터리, 비행 중 충전 안 함 — PHONE_STM32.md 1-3)
  const IbrPk=(Vs*0.6*becA+Pav)/0.85/Vmin;                             // 항전장비 가지(퓨즈 뒤) 최대 입력전류
  const fuseA=[2,3,5,7.5,10,15,20].find(f=>f>=1.5*IbrPk)||20;
  /* SITL S7 (design/sim/SITL_REPORT.md 6장, 9.05 kg): 천이 최대 전류 97~103 A, 21 V 호버 67~68 A → 전원 모듈·주 배선은 순간 110 A 이상 */
  const IpkSitl=103, IpkFloor=110, IpeakEst=4*IlMax+0.3*IpMax;
  const Ipeak=Math.max(IpeakEst,IpkFloor), Ihov=4*IlHov+(Pav+Vs*IsvAvg)/0.85/Vb;
  /* ---- 배터리: 6S 팩 하나 (리프트·푸셔·전장 공용, DECISIONS 2026-10-05). 6S 초과면 nSer개 직렬.
     설계 본문 용량을 그대로 씀: 입력(batMah)이면 그 값, 자동이면 시판 크기로 올림. 방전율 기준은 설계 본문 팩 정격 C(batC) ---- */
  const Crate=p.batC||25, mAhE=p.Ereq/Vb*1000, mAhC=Ipeak/Crate*1000;
  const packAh=p.batAuto===false?p.mAh:(PACK_MAH.find(m=>m>=Math.max(mAhE,mAhC,p.mAh||0))||Math.ceil(Math.max(mAhE,mAhC)/1000)*1000);
  const nPack=nSer, mAh=packAh, Creq=Ipeak/(mAh/1000), Crec=Math.max(Crate,Math.ceil(1.3*Creq/5)*5);
  const Wh=mAh/1000*Vb, mBat=Wh/0.150;                                  // 150 Wh/kg (computeParts와 같은 가정)
  const batLimit=p.batAuto===false?'입력값':(mAhC>mAhE?'방전율':'에너지');
  /* ---- 전원 모듈: 전류가 큼(피크 110 A 이상, SITL S7) → 2~14S 200 A 급(PM08)을 기본으로, 6S 에서도 사용 ---- */
  const pmA=Math.max(IpkFloor,up10(1.2*Ipeak)), pmOk=cells<=14;   // pmA 하한 110 A: SITL S7 천이 최대 103 A (design/sim/SITL_REPORT.md 6.2)
  /* ---- 위치 (mm) ---- */
  const xc=rnd((W.xTube+W.xRear)/2);                                   // 날개 배선 통로 x = 주스파~뒤스파 중간 (붐 리브 안)
  const xFC=rnd((c.fc.x1+c.fc.x2)/2), zFC=rnd((c.fc.z1+c.fc.z2)/2);
  const xP=rnd(c.esc.x1-60>F.bay.x2+40?clamp(Math.min(c.fc.x1-40,W.xLE+0.05*W.cr),F.bay.x2+40,c.esc.x1-60):F.bay.x2+40);   // PDB 중심 = 배터리 베이 뒤 바닥 (rev3.8: ESC·STM32 가 해치 밑 배터리 옆으로 와서 베이 뒤 고정)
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
  const ySvE=T.ySvE||ELEV_SERVO_Y, xSvE=rnd(T.xStabRod+20), zSvE=rnd(T.zm||T.zStabCL);                   // 승강타 서보 R/L (수평판 R/L 조각, y ±154 = iface_tail.ELEV_SERVO_Y, x 는 수평판 봉 바로 뒤 — CAD 값이 기준)
  const Lrud=rnd(LfcRoot+LfeedW+(xSvT-xc)+0.4*T.hf+40);                                    // STM32 → 방향타 (기운 핀 안쪽 면)
  const Lele=rnd(LfcRoot+LfeedW+(xSvE-xc)+(zSvE-B.z)+Math.max(0,W.yb-ySvE)+40);             // STM32 → 승강타 (붐 → 포드 → 기운 핀 속 → 굽힘 → 수평판 속 y ±154, iface_tail.wire_path)
  /* ---- 선 굵기 ---- */
  const wMain=pickWire(Ipeak,Lmain,Vb,0.02);
  const wPack=nPack>1?pickWire(Ipeak,120,Vb,0.02):null;                 // 팩 사이 직렬 점퍼 (전체 전류)
  const wFeed=pickWire(2*IlMax,LfeedF+LfeedW,Vb,0.025);
  const wFront=pickWire(IlFull,Lfront,Vb,0.015), wRear=pickWire(IlFull,Lrear,Vb,0.015);
  const wBr=wFront.awg<=wRear.awg?wFront:wRear;                        // 앞뒤 같은 굵기로 통일 (굵은 쪽)
  const wPh=pickWire(IlFull,Lphase,Vb,0.02);
  const wPush=pickWire(IpMax,Lpush,Vb,0.02), wPm=pickWire(IpMax,Lpmot,Vb,0.02);
  const wFuse=pickWire(fuseA,Lfuse,Vb,0.02);
  const sAil=pickServo(svPk,Lail), sRud=pickServo(svPk,Math.max(Lrud,Lele));
  /* ---- 커넥터 ---- */
  const cMain=pickConn(Ipeak,cells>=5||Ipeak>45), cPack=nPack>1?pickConn(Ipeak,true):null;
  const cFeed=pickConn(2*IlMax,false), cEscIn=pickConn(IlFull,false), cPush=pickConn(IpMax,false);
  const capV=cells<=4?35:(cells<=6?50:63);
  const capUF=(LfeedF+LfeedW+Math.max(Lfront,Lrear))>600?1000:470;
  /* ---- ESC 정격 확인 ---- */
  const escOkL=escL>=1.5*IlFull, escOkP=escP>=1.5*IpMax;
  /* ---- 붐·통로 채움률 ---- */
  const ar=d=>Math.PI*d*d/4;
  const fillF=(2*ar(wBr.od)*wBr.n+2*ar(SIG_OD))/ar(B.ID);
  const fillR=(2*ar(wBr.od)*wBr.n+2*ar(SIG_OD)+3*ar(sRud.od)*2)/ar(B.ID);   // 뒤 (좌·우 같음, rev3.8): 방향타 + 승강타 (붐마다 서보선 2개)
  const bundle=2*ar(wFeed.od)*wFeed.n+4*ar(SIG_OD)+3*ar(sRud.od)*2+3*ar(sAil.od);   // 한쪽 (rev3.8 좌·우 같음): 전원 2 + ESC 신호 2쌍 + 방향타 + 승강타 + 보조익
  const condID=CONDUIT.find(d=>bundle/ar(d)<=0.40)||CONDUIT[CONDUIT.length-1];
  const condRoom=thk.t-2*G.print.tW-3;                                  // 외피·여유 빼고 들어갈 수 있는 지름
  const holeD=Math.ceil(Math.sqrt(4*(2*ar(wBr.od)*wBr.n+4*ar(SIG_OD)+6*ar(sRud.od))/Math.PI/0.6)/2)*2;   // 붐 진입 구멍
  /* ---- 나침반 거리: 전류가 흐르는 길 (x–z 평면, y = 0) ---- */
  const zSad=F.zSad;
  const H=COMPASS_NEED.hi, M=COMPASS_NEED.mid, Mg=COMPASS_NEED.mag;
  const paths=[
    {n:'배터리 → PDB 메인선 ('+nf(Ipeak)+' A)',seg:[[F.bay.x2,zBat],[xP,zP]],need:H},
    {n:'PDB · 전원 모듈',seg:[[xP-pdbL/2,zP],[xP+pdbL/2,zP]],need:H},
    {n:'리프트 피드 (동체 안 → 뿌리)',seg:[[xP,zP],[xc,zP]],seg2:[[xc,zP],[xc,zSad]],need:M},
    {n:'리프트 피드 (날개 통로, y=0 지점)',seg:[[xc,zCond],[xc,zCond]],need:M},
    {n:'푸셔 전원선',seg:[[xP,zP],[c.esc.x1,zEscP]],need:M},
    {n:'푸셔 ESC',seg:[[c.esc.x1,zEscP],[c.esc.x2,zEscP]],need:Mg},
    {n:'푸셔 모터 (자석)',seg:[[F.L,P.z],[F.L+F.mount.gMot,P.z]],need:Mg}
  ];
  const dist=(gx,gz)=>paths.map(q=>{ let d=dSeg(gx,gz,q.seg[0][0],q.seg[0][1],q.seg[1][0],q.seg[1][1]); if(q.seg2) d=Math.min(d,dSeg(gx,gz,q.seg2[0][0],q.seg2[0][1],q.seg2[1][0],q.seg2[1][1])); return {n:q.n,d,need:q.need}; })
     .concat([{n:'리프트 모터·ESC (가장 가까운 것, 자석)',d:Math.min(...[L.xf,L.xr].map(x=>Math.hypot(gx-x,W.yb,gz-(L.zProp-L.hMot/2)))),need:Mg}]);
  const zTopAt=x=>{ const t=thickAt(sec0,x); return t.t>0?t.zt:sec0.zMax; };
  const gpsZ=(h)=>zSad+h+5;                                            // GPS 퍽 중심 (마스트 끝 + 5)
  const minRatio=ds=>Math.min(...ds.map(q=>q.d/q.need));
  const gpsDesign={x:c.gps.x,h:c.gps.h,ds:dist(c.gps.x,gpsZ(c.gps.h))};
  gpsDesign.ok=minRatio(gpsDesign.ds)>=1;
  let gpsRec=null;
  const hMax=Math.max(c.gps.h+10,rnd(3*c.gps.h),160);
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
  ].map(q=>Object.assign(q,{I:q.P/Vb,C:q.P/Vb/(mAh/1000)}));
  const Euse=mAh/1000*Vb*0.8;
  const tHov=Euse/phases[1].P*60, tCr=Euse/phases[3].P*60;
  /* ---- 배선 무게 ---- */
  const wg=(w,len,k)=>w.gpm*w.n*len/1000*k;
  const sg=(w,len,k)=>w.gpm*len/1000*k;
  const mWire={
    lift:wg(wFeed,LfeedF+LfeedW,4)+wg(wBr,Lfront+Lrear,4)+wg(wPh,Lphase,12),
    main:wg(wMain,Lmain,2)+(wPack?wg(wPack,120,2*nPack):0)+wg(wPush,Lpush,2)+wg(wPm,Lpmot,3)+wg(wFuse,Lfuse,2),
    sig:4*3/1000*(LsigF+LsigR)+sg(sAil,Lail,3*2)+sg(sRud,Lrud,3*2)+sg(sRud,Lele,3*nEle)+0.004*(Lgps+300)*6,
    conn:(cMain.max>=90?20:10)*(nPack>1?2:1)+2*(cFeed.max>=60?9:4)+4*(cEscIn.max>=60?9:4)+(capUF>600?6:4)*4+12*1.2+2*8+10
  };
  mWire.total=mWire.lift+mWire.main+mWire.sig+mWire.conn;
  const itemG=key=>{const q=(p.items||[]).find(i=>i.n.indexOf(key)===0); return q?q.g:0;};
  mWire.budget=itemG('리프트 전원선')+itemG('배선·커넥터');
  return {Crate,LM,nSer,packS,Vld,PlMax,IlFull,IlCharged,IlMom,thrHov,twLift,kvPush,escL,escP,stockOk,mAhE,mAhC,mAh,Creq,Wh,mBat,batLimit,pmA,pmOk,
    cells,Vb,Vfull,Vmin,IlMax,IlHov,IlHovW,IpMax,IpCr,nServo,svPk,Vs,IsvPk,IsvAvg,becA,Iav5,Pav,IbrPk,fuseA,Ipeak,IpeakEst,IpkSitl,IpkFloor,Ihov,nPack,packAh,Crec,
    xc,xFC,zFC,ySvE,xSvE,zSvE,nEle,xP,zP,zP0,pdbL,pdbW,xBatC,zBat,xEscP,zEscP,xRx,zRx,drop,ym,xSvA,yJ,xSvT,zSvT,thk,zCond,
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
  s.blk(20,300,170,150,'배터리'+(X.nPack>1?' '+X.packS+'S ×'+X.nPack+' 직렬':''),[`LiPo ${X.cells}S ${X.packAh} mAh`,`${nf(X.Vb,1)} V (만충 ${nf(X.Vfull,1)} V)`,`${X.Crec} C 이상`,`약 ${nf(X.mBat)} g`],'bat');
  // 전류센서
  s.blk(250,330,110,90,'전원 모듈',[`14S · ≥ ${X.pmA} A`,'→ 보드 POWER'],'wr-blk');
  s.line(190,375,250,375,'wr-pw',`stroke-width:${pw(X.wMain)}`); s.tag(220,355,X.cMain.n.split(' ')[0],'wr-tagr');
  // 아밍 플러그 & PDB
  s.blk(390,250,100,70,'아밍 플러그',['+선 차단','(ESC 전원만)'],'wr-arm');
  s.pl([[360,360],[375,360],[375,285],[390,285]],'wr-pw',false,`stroke-width:${pw(X.wMain)}`);
  s.rect(520,50,90,460,'wr-pdb',6); s.txt(565,70,'PDB','wr-bt'); s.txt(565,90,'ESC 버스','wr-bs');
  s.txt(565,480,'+/− 패드','wr-bs');
  s.pl([[490,285],[520,285]],'wr-pw',false,`stroke-width:${pw(X.wMain)}`);
  s.tag(440,230,X.wMain.txt+' · '+nf(X.Ipeak)+' A 피크','wr-tagr');
  // ESC 행
  const rows=[{m:'M3',pos:'앞 왼쪽',y:70,side:'L',sv:OUT('M3').o,rot:'CW'},{m:'M2',pos:'뒤 왼쪽',y:160,side:'L',sv:OUT('M2').o,rot:'CCW'},{m:'M1',pos:'앞 오른쪽',y:265,side:'R',sv:OUT('M1').o,rot:'CCW'},{m:'M4',pos:'뒤 오른쪽',y:355,side:'R',sv:OUT('M4').o,rot:'CW'}];   // 출력 번호 = OUT_MAP (H2)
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
    s.txt(875,y+16,'ESC '+r.m+' ('+r.pos+')','wr-bt'); s.txt(875,y+34,X.escL+' A '+X.cells+'S · 붐 '+(r.pos.indexOf('앞')===0?'N1':'N4')+' 아래','wr-bs'); s.txt(875,y+51,'신호 ← 출력 S'+r.sv,'wr-bsb');
    for(let k=-1;k<=1;k++) s.line(950,y+32+k*8,1040,y+32+k*8,'wr-ph');
    s.circ(1070,y+32,28,'motor'); s.txt(1070,y+26,r.m,'wr-bt'); s.txt(1070,y+43,r.rot,'wr-bs');
    s.txt(1125,y+32,'리프트','wr-bs','start');
  }
  s.tag(995,48,X.wPh.txt+' 3상 · '+bullet(X.IlFull),'wr-tagr');
  s.tag(772,232,X.wBr.txt,'wr-tagr');
  s.txt(783,56,'C '+X.capUF+' µF '+X.capV+' V','wr-bsr');
  // 푸셔
  const yP=440;
  s.line(610,yP+18,800,yP+18,'wr-pw',`stroke-width:${pw(X.wPush)}`); s.tag(690,yP,X.wPush.txt+' · '+nf(X.IpMax)+' A','wr-tagr');
  s.rect(800,yP,150,64,'esc',5); s.txt(875,yP+16,'푸셔 ESC','wr-bt'); s.txt(875,yP+34,X.escP+' A '+X.cells+'S · 해치 밑','wr-bs'); s.txt(875,yP+51,'신호 ← 출력 S'+OUT('push').o,'wr-bsb');
  for(let k=-1;k<=1;k++) s.line(950,yP+32+k*8,1040,yP+32+k*8,'wr-ph');
  s.circ(1070,yP+32,28,'motor'); s.txt(1070,yP+32,'푸셔','wr-bt');
  // 항전 가지: 전류센서 아래 → 퓨즈 → BEC, FC
  s.pl([[305,420],[305,560]],'wr-pw',false,'stroke-width:2');
  s.rect(280,560,50,26,'wr-fuse',4); s.txt(305,573,X.fuseA+' A','wr-bs');
  s.txt(340,573,'퓨즈','wr-bs','start');
  s.pl([[305,586],[305,620],[350,620]],'wr-pw',false,'stroke-width:2');
  s.blk(350,595,140,72,'BEC',[nf(X.Vs,1)+' V · '+X.becA+' A',X.cells+'S 입력 대응'],'wr-blk');
  s.pl([[305,620],[305,720],[560,720]],'wr-pw',false,'stroke-width:2'); s.tag(420,705,'보드 2차 전원(선택) '+X.wFuse.txt,'wr-tagr');
  // 서보
  s.blk(20,700,200,130,'서보 '+X.nServo+'개 ('+p.servoG+' g급)',['보조익 왼/오른 (S'+OUT('ailL').o+'·'+OUT('ailR').o+')','승강타 오른/왼 (S'+OUT('eleR').o+'·'+OUT('eleL').o+')','방향타 왼/오른 (S'+OUT('rudL').o+'·'+OUT('rudR').o+')','피크 '+nf(X.svPk,1)+' A/개']);
  s.pl([[420,667],[420,690],[200,690],[200,700]],'wr-sv',false); s.tag(300,680,'서보 레일 +'+nf(X.Vs,1)+' V','wr-tago');
  // FC
  s.rect(560,580,230,260,'box',8); s.txt(675,600,'STM32 보드 (CR-E1)','wr-bt'); s.txt(675,620,MCU_BOARD.name+' 권장','wr-bs');
  ['S'+OUT('push').o+' 푸셔 · S3~6 리프트 M1~M4','S7~12 : 조종면 6 (4-6 표)','UART : GPS · 수신기(CRSF)','USB-C : 폰 S24 (OTG)','I2C 나침반 · CAN 대기속도계','POWER : 전원 모듈 · 부저/LED'].forEach((t,i)=>s.txt(575,648+i*24,t,'wr-bs','start'));
  s.add(`<path d="M675 815 L675 790" stroke="#0f172a" stroke-width="2.4" marker-end="url(#wrArr)"/>`); s.txt(690,806,'앞(기수)','wr-bs','start');
  s.pl([[230,420],[230,470],[540,470],[540,600],[560,600]],'wr-sig',false); s.txt(245,484,'전류·전압 신호 (+보드 5 V)','wr-bsb','start');
  // FC → ESC 신호 버스
  s.pl([[765,580],[765,yP+56]],'wr-sig'); for(const r of rows.concat([{y:yP}])) s.pl([[765,r.y+56],[800,r.y+56]],'wr-sig');
  s.pl([[765,yP+56],[765,70+56]],'wr-sig');
  s.tag(708,545,'ESC 신호 5 (+GND 꼬음)','wr-tagb');
  // 서보 신호
  s.pl([[560,780],[240,780],[220,780]],'wr-sig'); s.tag(400,795,'서보 신호 '+X.nServo,'wr-tagb');
  // 주변기기
  const per=[['GPS · 나침반','UART + I2C',560],['수신기 (ELRS)','UART (CRSF)',620],['폰 S24 (항법·LTE)','USB-C OTG ↔ 보드 USB',680],['대기속도계 ×2 (날개)','DroneCAN · CAN1 L / CAN2 R',740],['부저 · LED','보드 패드',800]];
  per.forEach(([a,bb,y])=>{ s.rect(900,y-22,180,46,'wr-per',6); s.txt(990,y-7,a,'wr-bt'); s.txt(990,y+11,bb,'wr-bs'); s.line(790,y,900,y,'wr-sig'); });
  s.txt(1090,560,'≥ '+COMPASS_NEED.mid+'~'+COMPASS_NEED.hi+' mm','wr-bsr','start'); s.txt(1090,576,'전원선에서','wr-bsr','start');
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
  const W=G.wing,F=G.fus,B=G.boom,L=G.lift,T=G.tail,P=G.push,c=compOf(G);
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
  const yb_=q=>q&&q.y1!=null?[q.y1,q.y2]:[-F.W/2+16,F.W/2-16];   // rev3.8: 장비가 옆벽에 세워 붙음 (comp.*.y1/y2)
  const box_=(q,cls)=>{ const yy=yb_(q); s.rect(X_(Math.min(yy[0],yy[1])),Y_(q.x1),Math.max(3,Math.abs(yy[1]-yy[0]))*s0,(q.x2-q.x1)*s0,cls); };
  box_(c.fc,'box'); box_(c.esc,'esc'); box_(c.rx,'box'); if(c.phone) box_(c.phone,'box');
  s.circ(X_(0),Y_(X.gpsRec.x),Math.max(6,25*s0),'wr-gps');
  // 대기속도계: 코 피토 없음 → 양쪽 날개 피토 2개 (앞전 앞 연장관, 4-12). 값은 PITOT_IFACE (없으면 앞전 150 mm 앞 · y ±700 으로 표시)
  const PTr=pitotData(), pSt=PTr?PTr.R.station:null, pY=pSt?Math.abs(pSt.y):745, pTip=pSt?pSt.tip_x:W.xLE-150;
  for(const sy of[-1,1]) s.line(X_(sy*pY),Y_(pTip),X_(sy*pY),Y_(W.xLE+10),'wr-pit');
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
  s.tag(X_(0),Y_(P.x)+20,'푸셔 전원 '+X.wPush.txt+' · '+m2(X.Lpush)+' (ESC 해치 밑, 3상선 '+m2(X.Lpmot)+')','wr-tagr');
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
  s.tag(X_(pY)+8,Y_(pTip)+4,'날개 피토 L/R (y ±'+pY+')','wr-tag','start');
  s.tag(X_(W.yb)+14,Y_(W.xLE+W.cr)+18,'붐 진입 구멍 Ø'+X.holeD+' (x '+X.xc+')','wr-tag','start');
  return s.svg();
}

/* =====================================================================
   그림 3 : 동체 측면 배치
   ===================================================================== */
function drawSide(G,X){
  const W=G.wing,F=G.fus,P=G.push,c=compOf(G),B=G.boom;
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
  if(c.phone) R(c.phone.x1,c.phone.z1,c.phone.x2,c.phone.z2,'box','폰 (오른쪽 벽)');
  R(c.fc.x1,c.fc.z1,c.fc.x2,c.fc.z2,'box','STM32');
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
  // 대기속도계: 코 피토 없음 → 양쪽 날개 피토 2개 (4-12). CAN 선은 날개 뿌리 끝 리브 → 옆벽 클립 → FC 판 탭 → CAN1/2
  // 루트 커넥터
  s.rect(X_(X.xc)-8,Y_(F.zSad)-8,16,10,'wr-con',2);
  // GPS (설계 / 권장)
  const mast=(x,h,cls,lab,dx,dy)=>{ const zt=F.zSad+h; s.line(X_(x),Y_(F.zSad+ (W.sec(0).zMax-F.zSad)*0.6),X_(x),Y_(zt),cls); s.rect(X_(x)-20*s0-6,Y_(zt+10),40*s0+12,10*s0+4,cls==='wr-mastg'?'wr-gps':'wr-gpso'); s.txt(X_(x)+dx,Y_(zt+6)+(dy||0),lab,cls==='wr-mastg'?'wr-bsg':'lbls',dx>0?'start':'end'); };
  if(!gR.same) mast(gD.x,gD.h,'wr-masto','설계 위치 (x '+gD.x+', 높이 '+gD.h+')',gD.x>=gR.x?30:-30,gD.x>=gR.x?18:0);
  mast(gR.x,gR.h,'wr-mastg',(gR.same?'GPS 마스트 x '+gR.x+', 높이 '+gR.h:'권장 GPS x '+gR.x+', 높이 '+gR.h),(!gR.same&&gD.x>=gR.x)?-30:30);
  // 라벨
  const T=(x,z,dx,dy,t,cls)=>{ s.add(`<polyline class="lead" points="${f1(X_(x))},${f1(Y_(z))} ${f1(X_(x)+dx)},${f1(Y_(z)+dy)}"/>`); s.tag(X_(x)+dx+(dx>=0?4:-4),Y_(z)+dy,t,cls||'wr-tag',dx>=0?'start':'end'); };
  T(X.xP,X.zP0+6,-30,62,'PDB x '+X.xP+' (바닥, STM32 IMU와 '+nf(X.dFCpdb)+' mm)','wr-tagr');
  T(c.fc.x2,X.zFC,30,-52,'STM32 보드 CAN ← 날개 대기속도계 L·R (4-12, 포트 수 [확인 필요])','wr-tagb');
  T(X.xc,F.zSad,40,-30,'날개 뿌리 커넥터 (전원 '+X.cFeed.n+' ×2 + 신호 8핀 ×2)');
  T(c.bat.x2,X.zBat,30,58,X.cMain.n.split(' ')[0]+' 메인 커넥터 (선 여유 ±'+F.cgRange+')','wr-tagr');
  T(F.L,P.z-P.motorD/2,-10,46,'푸셔 3상 '+X.wPm.txt+' · '+bullet(X.IpMax));
  return s.svg();
}

/* =====================================================================
   그림 4 : 모터 번호·회전 방향 (ArduPilot Quad X) + FC 방향
   ===================================================================== */
function drawMotors(G,X){
  const W=G.wing,F=G.fus,L=G.lift,B=G.boom,P=G.push,c=compOf(G);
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
  const M=[{m:'M1',y:yb,x:L.xf,rot:'CCW',sv:OUT('M1').o,t:'A',pos:'앞 오른쪽'},{m:'M2',y:-yb,x:L.xr,rot:'CCW',sv:OUT('M2').o,t:'C',pos:'뒤 왼쪽'},{m:'M3',y:-yb,x:L.xf,rot:'CW',sv:OUT('M3').o,t:'D',pos:'앞 왼쪽'},{m:'M4',y:yb,x:L.xr,rot:'CW',sv:OUT('M4').o,t:'B',pos:'뒤 오른쪽'}];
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
    s.txt(tx,py-24,m.m+' · '+m.pos,'wr-bt',an); s.txt(tx,py-6,'출력 S'+m.sv+' (Motor'+m.m.slice(1)+')','wr-bs',an);
    s.txt(tx,py+12,'프롭: '+(cw?'CW용 (R 표시)':'CCW용 (일반)'),'wr-bs',an); s.txt(tx,py+30,'모터 테스트 '+m.t+' 순서','wr-bs',an);
    // 바깥쪽 기울임
    const ox=m.y>0?1:-1; s.add(`<line x1="${f1(px+ox*(L.motorD/2*s0+4))}" y1="${f1(py)}" x2="${f1(px+ox*(L.motorD/2*s0+26))}" y2="${f1(py)}" stroke="#15803d" stroke-width="2.4" marker-end="url(#wrArr)"/>`);
  }
  // 푸셔
  s.line(X_(-P.R),Y_(P.x),X_(P.R),Y_(P.x),'propl'); s.txt(X_(P.R)+10,Y_(P.x),'푸셔 · 출력 S'+OUT('push').o+' (Throttle)','wr-bs','start');
  // FC
  const fcx=X_(0), fcy=Y_((c.fc.x1+c.fc.x2)/2), fw=Math.max(26,(F.W-36)*s0);
  s.rect(fcx-fw/2,fcy-fw/2,fw,fw,'box',3);
  s.add(`<line x1="${f1(fcx)}" y1="${f1(fcy+fw/2-4)}" x2="${f1(fcx)}" y2="${f1(fcy-fw/2+2)}" stroke="#0f172a" stroke-width="2.6" marker-end="url(#wrArr)"/>`);
  s.txt(fcx,fcy+fw/2+14,'보드 화살표 → 기수','wr-bs');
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
/* ---------------- 대기속도계 2개 (양쪽 날개 피토, CR-P1) ----------------
   값 원천: design/cad/iface_pitot.py → design/cad/out_pitot/pitot_iface.json (+ 피토판 빌드 요약 out_pitot/pitot_variant.json).
   build_guide.js 가 PITOT_IFACE 로 넣음. 없으면(모듈 단독 시험) 이 절을 건너뜀. */
function pitotData(){
  const D=(typeof PITOT_IFACE!=='undefined')?PITOT_IFACE:null;
  if(!D||!D.R) return null;
  const it=(D.checks&&D.checks.items)||{}, tl=it['silicone_tube_len<=max'];
  const std=[1000,1200,1500], tot=D.R.cable.total_est;
  return Object.assign({},D,{cable_buy_mm:std.find(v=>v>=1.1*tot)||1500,tube_len:tl?tl.val:null});
}
function drawPitot(PT,G){
  const W=G.wing, R=PT.R, st=R.station, bay=R.bay, cv=R.cover, cd=R.conduit, fx=R.cable.fc_x;
  const y0=-30, y1=Math.max(880,W.b/2+20), x0=st.tip_x-25, x1=W.xLE+W.cr*0.62;
  const Wd=1060, s0=(Wd-60)/(y1-y0), H=Math.round((x1-x0)*s0+80);
  const s=new Svg(Wd,H,'4-12 오른쪽 반날개를 위에서 본 피토 · 센서 칸 · 배선 통로 (왼쪽 = 거울, mm)');
  const X_=y=>30+(y-y0)*s0, Y_=x=>50+(x-x0)*s0;
  const rect=(ya,yb,xa,xb,cls)=>s.rect(X_(Math.min(ya,yb)),Y_(Math.min(xa,xb)),Math.abs(yb-ya)*s0,Math.abs(xb-xa)*s0,cls,1.5);
  const ab=v=>Math.abs(v);
  // 날개 앞전 · 바깥 스파
  s.pl([[X_(0),Y_(W.xLE)],[X_(W.b/2),Y_(W.xLE)]],'wr-blk',false,'stroke-width:1.6');
  s.pl([[X_(0),Y_(W.xTube)],[X_(W.b/2),Y_(W.xTube)]],'wr-masto',false);
  s.txt(X_(W.b/2)-4,Y_(W.xTube)+14,'스파 x '+Math.round(W.xTube),'wr-bs','end');
  s.txt(X_(W.b/2)-4,Y_(W.xLE)-6,'앞전 x '+Math.round(W.xLE),'wr-bs','end');
  // 조각 이음 면
  (cd.joint_faces||[]).forEach((f,i)=>{ const yy=ab(f.y);
    s.pl([[X_(yy),Y_(W.xLE-4)],[X_(yy),Y_(x1)]],'wr-ph',false,'stroke-dasharray:4 3');
    s.txt(X_(yy)+3,Y_(x1)-6-(i%2)*14,String(f.between).replace(/wing_/g,''),'wr-bs','start'); });
  // 동체 끝 리브 + FC
  const ye=ab(cd.entry.pos[1]);
  s.pl([[X_(ye),Y_(x0+20)],[X_(ye),Y_(x1)]],'wr-pw',false,'stroke-width:2');
  s.txt(X_(ye)+4,Y_(x0+28),'동체 끝 리브 y '+ye+' (나팔 입구)','wr-bsr','start');
  rect(-20,20,fx-40,fx+40,'box'); s.txt(X_(0),Y_(fx),'FC','wr-bt');
  // 피토 + 연장관
  s.pl([[X_(ab(st.y)),Y_(st.tip_x)],[X_(ab(st.y)),Y_(st.tip_x+PT.pitot.head_exposed)]],'wr-pit',false);
  s.pl([[X_(ab(st.y)),Y_(st.tip_x+PT.pitot.head_exposed)],[X_(ab(st.y)),Y_(R.socket.x[1])]],'wr-pit',false,'stroke:#64748b;stroke-width:5');
  s.txt(X_(ab(st.y))-8,Y_(st.tip_x)+4,'피토 끝 x '+st.tip_x+' (앞전 '+Math.round(st.le_x-st.tip_x)+' 앞, '+st.tip_ahead_c+'c)','wr-bs','end');
  s.txt(X_(ab(st.y))-8,Y_(st.tip_x+PT.pitot.head_exposed+30),'연장 카본관 Ø'+PT.pitot.ext_od+'×'+PT.pitot.ext_id+' (속에 실리콘 튜브 2가닥)','wr-bs','end');
  // 센서 칸 · 덮개
  const by=bay.y.map(ab).sort((a,b)=>a-b), cy=cv.y.map(ab).sort((a,b)=>a-b), sz=bay.sensor_zone_y.map(ab).sort((a,b)=>a-b);
  rect(cy[0],cy[1],cv.x[0],cv.x[1],'wr-gpso'); rect(by[0],by[1],bay.x[0],bay.x[1],'wr-per');
  rect(sz[0],sz[1],bay.x[0]+2,bay.x[0]+25,'wr-servo');
  s.txt(X_(cy[1])+6,Y_(bay.x[1])+18,'센서 칸 (아랫면 덮개 '+cv.part+', M3×8 ×2)','wr-bsg','start');
  // 배선 통로 + 동체 안 경로
  s.pl([[X_(by[0]),Y_(cd.x)],[X_(ye),Y_(cd.x)]],'wr-sig',false,'stroke-width:3');
  s.txt(X_((by[0]+ye)/2),Y_(cd.x)-8,'배선 통로 Ø'+cd.d+' (x '+cd.x+', z '+cd.z+') — 이음마다 같은 자리','wr-bsb');
  s.pl([[X_(ye),Y_(cd.x)],[X_(ye-40),Y_(cd.x)],[X_(ye-40),Y_(fx-40)],[X_(20),Y_(fx-40)]],'wr-sig',false);
  s.txt(X_(ye-44),Y_(fx-56),'V 홈 → 옆벽 클립 → FC 판 탭 클립 → '+PT.fc.ports.R,'wr-bsb','end');
  return s.svg();
}
function pitotSection(PT,G){
  const R=PT.R, st=R.station, cd=R.conduit, c=R.cable, it=(PT.checks&&PT.checks.items)||{}, V=PT.variant||null;
  const nOk=Object.values(it).filter(q=>q.ok).length, nAll=Object.keys(it).length;
  const faces=(cd.joint_faces||[]).map(f=>String(f.between).replace(/wing_/g,'')+' (y '+Math.abs(f.y)+')').join(' · ');
  const fb=PT.fc.i2c_fallback, gap=it['prop_disc_span_gap>=0.3D'];
  const by=R.bay.y.map(Math.abs).sort((a,b)=>a-b);
  let h=`<h3 id="wr-pitot">4-12. 대기속도계 2개 — 양쪽 날개 피토 (CR-P1)</h3>
<div class="wr-tip"><b>상태: 기본 설치 (DECISIONS 2026-10-08, REQUIREMENTS 겉면 돌출 줄).</b> 피토 2개와 연장 카본관(앞전 앞 150 mm 돌출 허용)은 CAD 기본 출력(<code>design/cad/out</code>)에 들어 있습니다 (<code>iface_pitot.PITOT_DEFAULT_ON</code>, 끄려면 <code>WING_PITOT=0</code> · <code>FUS_PITOT=0</code>). <code>design/cad/out_pitot/</code> 는 옛 스위치판 결과와 요약 JSON 입니다. 산 뒤 센서·피토 실측 (바브 방향·높이, CAN 커넥터 위치) 은 첫 출력 전에 확인합니다.</div>
<p class="note">센서 <b>${PT.sensor.model}</b> × 2. 날개마다 피토 하나 → 날개 안 센서 칸 → 전용 배선 통로 → 동체 → FC <b>${PT.fc.ports.L} (왼쪽) / ${PT.fc.ports.R} (오른쪽)</b>. 날개는 꽉 찬 모델 + 벽 1줄 + 자이로이드 3 %, 블록(덮개)은 벽 3줄 + 자이로이드 5 % 로 출력하므로, 튜브·선이 지나는 길은 모두 CAD 에 모델링한 구멍입니다 (출력 뒤에 뚫지 않음). <b>rev3.8 (CR-E1):</b> 옛 FC 판(x 432~540)은 비었고 보드는 해치 밑 왼쪽 벽(x ${compOf(G).fc.x1}~${compOf(G).fc.x2})으로 옮겼으므로, CAN 선은 FC 판 탭 클립 뒤에서 바닥 배선 통로로 보드까지 이어 갑니다 (기성품 길이 다시 확인 [확인 필요]). 동체 접착 전에 넣습니다.</p>`+drawPitot(PT,G)+
`<div class="tw"><table><tr><th class="l">항목</th><th class="l">값 (오른쪽 기준, 왼쪽은 y 부호만 반대)</th></tr>
<tr><td class="l">피토 위치</td><td class="l">y ±${Math.abs(st.y)} (${R.bay.piece.replace('wing_','')} 조각), 축 z ${st.z_axis}, 동체 x 축과 평행 (±2°). 끝 x ${st.tip_x} = 앞전 ${Math.round(st.le_x-st.tip_x)} mm 앞 (${st.tip_ahead_c}c). 리프트 프롭 원판과 날개폭 방향 간격 ${gap?gap.val:'–'} mm</td></tr>
<tr><td class="l">소켓</td><td class="l">Ø${nf(R.socket.d,1)} (연장관 Ø${PT.pitot.ext_od} + 0.2), 앞전 코 → 칸, 물방울 지붕 (세워 출력). 관은 x ${PT.stop?PT.stop.x[0]:446} 멈춤 턱 Ø${PT.stop?PT.stop.d:8.4} 에서 멈춤</td></tr>
<tr><td class="l">센서 칸 · 덮개</td><td class="l">칸 x ${R.bay.x.join('–')} · |y| ${by.join('–')} (커넥터 자리 + 센서 + 관 받침), 아랫면 덮개 <b>${R.cover.part}</b> ${R.cover.t} mm, M3×8 × 2 (인서트), 배수 Ø${R.cover.drain.d}</td></tr>
<tr><td class="l">배선 통로</td><td class="l">Ø${cd.d} 직선 (x ${cd.x}, z ${cd.z}), 길이 ${cd.len} mm. 이음 면: ${faces}. 이음마다 0.8 × 45° 챔퍼</td></tr>
<tr><td class="l">동체 입구</td><td class="l">끝 리브 y ±${Math.abs(cd.entry.pos[1])} 구멍 Ø${cd.d} + PLA 나팔 → 리브 안쪽 V 홈 → 옆벽 눌러 끼우는 U 클립 2곳 → FC 판 탭 아래 U 클립 (케이블 타이 없음)</td></tr>
<tr><td class="l">CAN 선</td><td class="l">추정 ${c.total_est} mm (칸 ${c.in_bay} + 날개 ${c.wing} + 동체 ${c.fuselage} + 여유 ${c.slack}) → <b>JST-GH 4P CAN 선 ${PT.cable_buy_mm/1000} m</b> × 2 (센서 동봉 20 cm 는 짧음)</td></tr>
<tr><td class="l">점검</td><td class="l">iface_pitot ${nOk}/${nAll} 통과${V?` · 피토판 날개 ${V.wing.pitot_checks} · 조각 이음 정렬 (Ø9.6 시험봉 × ${V.align.parts} 조각 교차 ${V.align.common_mm3} mm³) · 무게 관문 ${V.wing.gate}`:''}</td></tr>
${V?`<tr><td class="l">무게 변화 (추정)</td><td class="l">출력물 +${V.mass.printed_g} g (날개 +${V.mass.wing_g}, 동체 +${V.mass.fus_g}) + 구입품 +${PT.mass_total_g} g = <b>+${nf(V.mass.printed_g+PT.mass_total_g,0)} g</b>. 날개 ${V.mass.wing_total_g} g 는 날개 관문 ${V.mass.wing_gate_g} g 초과 (rev3.3 시작 때 결정)</td></tr>`:''}
</table></div>
<h4>설치 순서</h4>
<ol class="steps">
<li><b>[출력]</b> 피토 소켓이 있는 날개 조각 OR2 · OL2 (<code>design/cad/out/stl</code>)와 덮개 <code>pitot_cover_R/L</code> 2개 (블록 프로파일). 출력 뒤 통로 Ø${cd.d} 를 조각마다 불빛에 비춰 막힘이 없는지 확인 (자이로이드가 보이면 CAD 문제 → 다시 빌드).</li>
<li><b>[날개 조각 잇기 전]</b> 통로에 당김줄(낚싯줄)을 칸 → 날개 뿌리까지 넣어 둡니다. 조각을 이을 때 통로가 이음 면마다 같은 자리에 오는지 확인.</li>
<li><b>센서</b>: 덮개 안쪽 센서 자리에 양면 폼 테이프로 붙임 — <b>CAN 커넥터가 칸 안쪽(동체 쪽)</b>을 보게. 덮개와 함께 빠지므로 칸 안에는 나사가 없습니다.</li>
<li><b>튜브</b>: 피토 뒤 바브에 실리콘 튜브 2가닥 (전압 = 끝 구멍 / 정압 = 옆 구멍, 라벨). 연장 카본관 속으로 통과 → 관을 앞전 소켓에 멈춤 턱까지 꽂음 → 튜브를 칸 안에서 수평으로 R ${PT.tube.bend_r_min} 돌려 센서 바브에. 처지거나 꺾인 곳이 없게 (물이 고이지 않게).</li>
<li><b>CAN 선</b>: FC 쪽 플러그를 당김줄에 묶어 칸 → 날개 통로 → 끝 리브 나팔 입구로 뺌 → 리브 안 V 홈에 얹음 → 옆벽 U 클립 2곳에 눌러 끼움 → FC 판 탭 아래 클립 → <b>${PT.fc.ports.L} (왼쪽) / ${PT.fc.ports.R} (오른쪽)</b>. 날개 쪽 플러그는 센서에.</li>
<li><b>덮개</b>: 덮개 안장이 연장관 아랫반원을 물게 덮고 M3×8 두 개 (관을 0.2 mm 조여 고정, 접착 없음). 배수 구멍 Ø${R.cover.drain.d} 가 열려 있는지.</li>
<li><b>시험</b>: 5단계 “대기속도 (2개)” — 한쪽 피토만 불어 ARSP/ASP2 가 어느 날개인지 기록.</li>
<li><b>바깥 날개를 뗄 때</b>: FC 쪽 플러그를 뽑고 날개 쪽에서 당기면 클립에서 선이 빠집니다 (중간 커넥터 없음).</li>
</ol>
<div class="wr-tip"><b>I2C 예비안</b> (CAN 포트가 모자랄 때만): ARSPD_TYPE = ARSPD2_TYPE = 9 (DLVR-10in). 같은 주소 0x28 두 개는 한 버스에 못 달므로 왼쪽 → ${fb.L.port} (ARSPD_BUS = ${fb.L.ARSPD_BUS}), 오른쪽 → ${fb.R.port} (ARSPD2_BUS = ${fb.R.ARSPD2_BUS}). ${fb.warn}. 근거: <a href="${fb.src}">Pixhawk6X hwdef</a>.</div>
<h4>구입 목록 (대기속도계 2개)</h4>
<div class="tw"><table><tr><th class="l">품목</th><th>수량</th><th class="l">메모 · 출처</th></tr>
<tr><td class="l">${PT.sensor.model}</td><td>2</td><td class="l">${PT.sensor.shop} · 제조사 <a href="${PT.sensor.maker}">${PT.sensor.maker}</a></td></tr>
<tr><td class="l">피토 머리</td><td>2</td><td class="l">${PT.pitot.head}</td></tr>
<tr><td class="l">카본관 ${PT.pitot.ext_od} × ${PT.pitot.ext_id} mm (연장관)</td><td>2 × ${st.ext_tube_len} mm</td><td class="l">${PT.pitot.protrusion_rule}</td></tr>
<tr><td class="l">투명 실리콘 튜브 ID ${PT.tube.id} / OD ${PT.tube.od}</td><td>4 × ${PT.tube_len?up10(PT.tube_len+20):200} mm</td><td class="l">센서 동봉 40 cm 로 모자라면 구입</td></tr>
<tr><td class="l">JST-GH 4P CAN 선 ${PT.cable_buy_mm/1000} m</td><td>2</td><td class="l">${c.buy}</td></tr>
<tr><td class="l">M3×8 나사 + 열압입 인서트</td><td>4 + 4</td><td class="l">덮개 2개 × 2</td></tr>
<tr><td class="l">양면 폼 테이프 · 수축튜브</td><td>조금</td><td class="l">센서 고정 · 끝 리브 통과 구간 케이블 보호</td></tr>
</table></div>`;
  return h;
}

function render_wiring(G,inputs){
  const X=computeWiring(G), p=G.parts, W=G.wing, F=G.fus, L=G.lift, B=G.boom, A=G.aero, T=G.tail, P=G.push;
  const PT=pitotData();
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
<p class="note">이 단계는 <b>기체 조립(3단계)이 끝난 뒤, 첫 시험비행 전</b>에 하는 전기 작업입니다. 숫자는 모두 이 설계도(날개폭 ${W.b} mm, VTOL ${G.I.mVtol} kg, ${X.cells}S)의 계산값에서 나오며, 위쪽 입력을 바꾸면 다시 계산됩니다. 단, <b>붐 안으로 지나가는 선과 당김줄은 붐을 붐 리브(노드블록)에 끼우기 전에</b> 넣어야 하므로 3단계 중에 4-10의 1~3번을 먼저 하세요.</p>
<div class="wr-warn"><b>rev3.8 바뀐 점 — 비행 제어는 폰 + STM32 (CR-E1, 2026-10-11).</b> ArduPilot 비행 제어기(FC)를 쓰지 않고 <b>폰 Samsung Galaxy S24</b>(항법·임무·LTE 통신)와 <b>STM32 보드 ${MCU_BOARD.name}</b>(자세 추정·안정화·혼합·출력·실패 대응)로 비행합니다. 이 단계의 'FC' 자리는 모두 STM32 보드이고, 출력 배정은 <b>4-6 의 STM32 출력 ${OUT_USED} 채널 표 하나</b>를 따릅니다 (조종면 6 + 푸셔 1 + 리프트 4). ArduPilot 파라미터(4-6b, 5단계)는 지우지 않았지만 <b>'ArduPilot 을 쓸 때만 참고'</b>입니다 — 자체 펌웨어가 준비되기 전 시험 비행에 이 보드에 ArduPilot 을 올리는 경우에 씁니다. 장비는 모두 <b>넓은 해치 밑</b>(x ${G.fus.hatch.open?G.fus.hatch.open.x1:''}~${G.fus.hatch.open?G.fus.hatch.open.x2:''})에 있어 동체 접착 뒤에도 손이 닿습니다.</div>
<div class="cards">
${card('배터리',X.cells+'S '+X.packAh+' mAh',(X.nPack>1?X.packS+'S 팩 '+X.nPack+'개 직렬 · ':'')+X.Crec+' C 이상 · '+nf(X.Wh)+' Wh','g')}
${card('순간 최대 전류',nf(X.Ipeak)+' A','계산 '+nf(X.IpeakEst)+' A · SITL 천이 최대 '+X.IpkSitl+' A → 하한 '+X.IpkFloor+' A · 호버 평균 '+nf(X.Ihov,1)+' A','a')}
${card('메인 커넥터',X.cMain.n.split(' ')[0],'메인선 '+X.wMain.txt,'g')}
${card('붐 피드 (한쪽)',X.wFeed.txt,nf(2*X.IlMax,1)+' A · '+X.cFeed.n+' (날개 뿌리)','g')}
${card('리프트 ESC',X.escL+' A '+X.cells+'S ×4','AM32 · 양방향 DShot, 모터 상한 '+nf(X.IlFull,1)+' A',X.escOkL?'g':'r')}
${card('리프트 모터',X.LM.name+' ×4',X.LM.cells+'S · KV'+X.LM.kv+' · 최대 '+nf(X.IlMax,1)+' A ('+X.LM.TmaxKg+' kgf, 추정)','g')}
${card('전원 모듈',X.cells+'S · 2~14S급',nf(X.pmA)+' A 이상 (예: Holybro PM08)',X.pmOk?'g':'r')}
${card('서보 BEC',nf(X.Vs,1)+' V '+X.becA+' A','서보 '+X.nServo+'개 피크 합 '+nf(X.IsvPk,1)+' A (H743-WING 내장 BEC 8 A — 4-6)','g')}
${card('항전 퓨즈',X.fuseA+' A','STM32 보드·BEC 가지만 (모터선엔 없음)','g')}
${card('비행 제어','폰 S24 + STM32',MCU_BOARD.name+' · 출력 '+OUT_USED+' / '+MCU_BOARD.pwm,'g')}
${card('GPS 마스트',(X.gpsRec.same?'설계대로':'x '+X.gpsRec.x+' · h '+X.gpsRec.h),X.gpsRec.same?'전원선과 거리 충분':'설계 위치는 전원선에 가까움',X.gpsRec.same?'g':'a')}
</div>`;
  /* ---- 4-0 리프트 모터·전원 사양 ---- */
  const lk=(u,t)=>`<a href="${u}" target="_blank" rel="noopener">${t}</a>`;
  const SRC={mot:lk('https://store.tmotor.com/product/mn501-s-kv360-motor-navigator-type.html','T-MOTOR MN501-S KV360 공식'),
    calc:'<span class="mono">design/research/rev3_prep/mn501s_max_weight.md</span>',
    prop:lk('https://store.tmotor.com/product/polish-carbon-fiber-16x5_4-prop.html','T-MOTOR 16x5.4 CF'),
    pm:lk('https://www.flyingtech.co.uk/product/holybro-pm08-analog-power-module-14s-200a/','Holybro PM08 (14S 200A)'),
    pmcan:lk('https://holybro.com/products/dronecan-pm08-power-module-14s-200a','PM08-CAN'),
    dshot:lk('https://ardupilot.org/plane/docs/common-dshot-escs.html','ArduPilot DShot'),
    tel:lk('https://ardupilot.org/plane/docs/common-esc-telemetry.html','ArduPilot ESC 텔레메트리'),
    notch:lk('https://ardupilot.org/plane/docs/common-esc-telem-based-notch.html','ESC 텔레메트리 노치'),
    mag:lk('https://ardupilot.org/copter/docs/common-magnetic-interference.html','ArduPilot 자기 간섭'),
    am32:lk('https://am32.ca/','AM32')};
  const propNote=L.inch<X.LM.propRec;
  h+=`<h3>4-0. 리프트 모터 · 전압 · ESC · 전원 모듈 (T-MOTOR MN501-S KV360 기준)</h3>
<div class="tw"><table><tr><th class="l">항목</th><th class="l">값</th><th class="l">근거</th></tr>
<tr><td class="l">리프트 모터</td><td class="l"><b>${X.LM.name} ×4</b>, ${L.inch}" 프롭 최대추력 모터당 ${X.LM.TmaxKg} kgf (합계 ${nf(4*X.LM.TmaxKg,1)} kgf, 리프트 T/W ${nf(X.twLift,2)}, 호버 추력비 ${nf(100*X.thrHov)} %) — 추정</td><td class="l">${SRC.mot} (17"·18" 시험표) + 다른 프롭은 시험표 역산 (${SRC.calc})</td></tr>
<tr><td class="l">전압 (셀 수)</td><td class="l"><b>${X.cells}S LiPo</b> (공칭 ${nf(X.Vb,1)} V, 만충 ${nf(X.Vfull,1)} V, 부하 시 약 ${nf(X.Vld,1)} V) — ${X.nPack>1?X.packS+'S 팩 '+X.nPack+'개를 직렬로':'팩 1개'}</td><td class="l">MN501-S KV360 은 공식 “6S LiPo” 전용 (${SRC.mot})</td></tr>
<tr><td class="l">모터당 최대전류</td><td class="l">100 % 스로틀 <b>${nf(X.IlMax,1)} A</b> (공칭 전압) · 만충 <b>${nf(X.IlCharged,1)} A</b> · 운동량 이론 참고값 ${nf(X.IlMom,1)} A (${nf(X.PlMax)} W)</td><td class="l">공식 피크 ${X.LM.Ipeak} A / 180 s (${SRC.mot}), 프롭별 값은 추정 (${SRC.calc})</td></tr>
<tr><td class="l">리프트 ESC</td><td class="l"><b>${X.cells}S(≥ ${nf(X.Vfull,1)} V) ${X.escL} A 이상</b> ×4, 양방향 DShot 을 쓰려면 AM32/BLHeli32 펌웨어. 공식 권장 ${X.LM.stockEsc} ${st(X.stockOk?'g':'r')} — DShot·텔레메트리 지원 여부 [확인 필요], 지원하지 않으면 PWM + 스로틀 기반 노치</td><td class="l">${SRC.dshot}: 양방향 DShot은 BLHeli32/AM32만 · ${SRC.am32}</td></tr>
<tr><td class="l">푸셔</td><td class="l">${P.isPM?P.motor.name+' + '+P.propName+' · ':''}${X.cells}S 같은 배터리에서 최대 ${nf(X.IpMax,1)} A → ESC <b>${X.escP} A ${X.cells}S</b> (BEC 없는 것). KV <b>${X.kvPush}</b>${P.isPM&&P.motor.Ipeak?' · 모터 공식 피크 '+P.motor.Ipeak+' A / 180 s':''}. 푸셔는 6S 모터 하나, 배터리·전원 모듈 하나 (DECISIONS 2026-10-05, M5020·12S 미사용)</td><td class="l">설계 본문 푸셔 정지 최대 ${nf(p.PpE)} W, 순항 ${nf(p.Pcr)} W${P.isPM&&P.motor.src?' · '+P.motor.src:''}</td></tr>
<tr><td class="l">배터리 용량</td><td class="l"><b>${X.cells}S ${X.packAh} mAh</b> (${nf(X.Wh)} Wh, 약 ${nf(X.mBat)} g @150 Wh/kg), ${X.Crec} C 이상 — ${X.batLimit} 기준으로 정해짐 (에너지 ${nf(X.mAhE)} mAh, ${X.Crate} C로 피크 ${nf(X.Ipeak)} A ${nf(X.mAhC)} mAh)</td><td class="l">설계 본문: ${p.cells}S ${p.mAh} mAh → 비행거리 약 ${nf(p.mission.rangeKm,1)} km (순항 ${nf(p.mission.tCrMin,1)} 분, 이륙 1 + 착륙 1.5 분 호버, 천이 2회, 잔량 20 %, 추정)</td></tr>
<tr><td class="l">전원 모듈</td><td class="l"><b>연속 ≥ ${X.pmA} A</b>: 예 Holybro PM08 아날로그(2~14S, 200 A) 또는 PM08-CAN. SITL S7 천이 중(리프트 + 푸셔, 9.05 kg, 푸셔 전류에 전압 처짐 반영) 최대 97~103 A, 21 V 호버 67~68 A → 전원 모듈·주 배선·메인 커넥터는 <b>순간 110 A 이상</b> (design/sim/SITL_REPORT.md 6장, 추정 모델)</td><td class="l">${SRC.pm} · ${SRC.pmcan}</td></tr>
<tr><td class="l">서보 BEC</td><td class="l">입력 ${nf(X.Vfull,1)} V 이상 견디는 UBEC ${nf(X.Vs,1)} V ${X.becA} A</td><td class="l">서보 피크 합 기준 (이 모듈 계산)</td></tr>
</table></div>
${X.cells!==p.cells?`<div class="wr-warn"><b>설계 본문과 다른 점:</b> 설계 본문(computeParts)은 ${p.cells}S ${p.mAh} mAh, 리프트 최대 ${nf(p.Ilift,1)} A / ESC ${p.escLift} A, 배터리 ${nf(p.mBat)} g로 계산합니다. 이 단계는 ${X.cells}S로 다시 계산했습니다. 무게 예산의 배터리는 약 ${nf(X.mBat)} g(${X.mBat>p.mBat?'+':''}${nf(X.mBat-p.mBat)} g)로 바뀝니다.</div>`:''}
${propNote?`<div class="wr-warn"><b>프롭 확인:</b> 지금 설계 프롭은 ${L.inch}"이고 MN501-S 공식 권장은 17~18"입니다. ${L.inch}" 값은 시험표 밖 추정이므로 첫 호버 전에 추력대(저울)로 실제 프롭의 최대추력·전류를 재고, 그 값으로 다시 계산하세요 (예: ${SRC.prop}, 최적 4000~6000 rpm).</div>`:''}
`;
  /* ---- 4-1 계통도 ---- */
  h+=`<h3>4-1. 배선 계통도</h3>`+drawSchematic(G,X)+
  `<p class="cap">빨간 굵은 선 = 전원(+/− 한 쌍, 그림 선 두께 ∝ 선 굵기), 파란 점선 = 신호, 주황 점선 = 서보 전원. 배터리 → 전류센서 → (1) <b>아밍 플러그</b> → PDB → 리프트 ESC 4개·푸셔 ESC, (2) <b>${X.fuseA} A 퓨즈</b> → STM32 보드 전원·서보 BEC. 아밍 플러그를 빼면 모터 쪽 전원만 끊기고 STM32 보드·GPS·수신기는 켜진 채로 남습니다 (폰은 자체 배터리). 권장 보드 ${MCU_BOARD.name} 는 서보 BEC(5/6/7.2 V 8 A)·전류 센서가 내장이라 그 정격이 표의 값 이상인지 확인하고 해당 블록을 보드로 대신합니다 (리프트 대전류는 보드를 거치지 않고 PDB 로).</p>`;
  /* ---- 4-2 전류·선 굵기 표 ---- */
  const seg=(no,name,I,w,len,qty,conn,note)=>`<tr><td>${no}</td><td class="l">${name}</td><td>${nf(I,1)}</td><td><b>${w.txt}</b></td><td>${len}</td><td><b>${up10(len+50)}</b></td><td>${qty}</td><td class="l">${conn}</td><td>${w.drop!=null?nf(w.drop,2)+' V ('+nf(w.dropPct!=null?w.dropPct:100*w.drop/X.Vb,1)+' %)':'–'}</td><td class="l">${note||''}</td></tr>`;
  h+=`<h3>4-2. 전류 · 선 굵기 · 커넥터 · 자를 길이</h3>
<p class="note">선 굵기는 <b>순간 최대 전류에서 허용전류(실리콘선, 튜브 안) 이상</b>이면서 <b>왕복 전압강하</b>가 메인·푸셔 ≤ 2 %, 붐 피드 ≤ 2.5 %, 붐 분기 ≤ 1.5 %가 되는 가장 가는 선입니다. “자를 길이” = 경로 길이 + 50 mm(납땜·여유), 10 mm 올림. 전원선은 +/− 두 가닥을 <b>함께 꼬아서</b>(10 cm에 3~4회) 지나가게 하세요(나침반 간섭·전압 스파이크 감소).</p>
<div class="tw"><table><tr><th>#</th><th class="l">구간</th><th>피크 A</th><th>선 굵기</th><th>경로 mm</th><th>자를 길이</th><th>가닥 수</th><th class="l">커넥터·끝 처리</th><th>전압강하</th><th class="l">메모</th></tr>`+
  (X.nPack>1?seg('0',X.packS+'S 팩 '+X.nPack+'개 직렬 점퍼 (팩1 − → 팩2 +)',X.Ipeak,X.wPack,120,X.nPack-1,X.cPack.n+' 수/암','같은 용량·같은 충전 상태 팩만 직렬. 충전은 팩마다 따로(밸런스선 각각)'):'')+
  seg(1,'배터리 → 전원 모듈 → PDB (메인)',X.Ipeak,X.wMain,X.Lmain,2,X.cMain.n+' (배터리 쪽) · PDB 납땜','배터리를 ±'+F.cgRange+' mm 밀 수 있게 여유 포함')+
  seg(2,'PDB → 날개 뿌리 커넥터 (동체 안, 좌·우)',2*X.IlMax,X.wFeed,X.LfeedF,4,'PDB 납땜 → '+X.cFeed.n+' (동체 쪽 암)','날개를 떼어낼 때 분리')+
  seg(3,'뿌리 커넥터 → 붐 진입 (날개 통로, 좌·우)',2*X.IlMax,X.wFeed,X.LfeedW,4,X.cFeed.n+' (날개 쪽 수) → 붐 안 분기 납땜','분기점은 열수축 2겹 + 붐 리브 안')+
  seg(4,'붐 안 분기 → 앞 ESC (N1)',X.IlFull,X.wBr,X.Lfront,4,'분기 납땜 → '+X.cEscIn.n+' (ESC 교체용)','ESC 입력에 콘덴서 '+X.capUF+' µF '+X.capV+' V')+
  seg(5,'붐 안 분기 → 뒤 ESC (N4)',X.IlFull,X.wBr,X.Lrear,4,'분기 납땜 → '+X.cEscIn.n,'')+
  seg(6,'리프트 ESC → 모터 3상',X.IlFull,X.wPh,X.Lphase,12,bullet(X.IlFull),'MN501-S 모터선 길이를 재서 필요한 만큼만 연장 (커넥터 규격 [확인 필요])')+
  seg(7,'PDB → 푸셔 ESC',X.IpMax,X.wPush,X.Lpush,2,'PDB 납땜 → '+X.cPush.n,'rev3.8: ESC 는 해치 밑 왼쪽 벽 (x '+compOf(G).esc.x1+'~'+compOf(G).esc.x2+') — 배터리선은 짧게')+
  seg(8,'푸셔 ESC → 모터 3상',X.IpMax,X.wPm,X.Lpmot,3,bullet(X.IpMax)+' (방화벽 관통 그로밋)','3상선을 늘림 (배터리선이 아니라). 3가닥을 꼬아 동체 바닥 배선 통로로 — <b>동체 접착 전에</b> 넣음')+
  seg(9,'전원 모듈 뒤 → 퓨즈 → 서보 BEC',X.fuseA,X.wFuse,X.Lfuse,2,'미니 블레이드 퓨즈 '+X.fuseA+' A','아밍 플러그 <b>앞</b>에서 분기')+
  `</table></div>
<div class="tw"><table><tr><th class="l">신호·서보선</th><th>경로 mm</th><th>자를 길이</th><th>선</th><th>수량</th><th class="l">메모</th></tr>
<tr><td class="l">STM32 → 앞 리프트 ESC 신호</td><td>${X.LsigF}</td><td><b>${up10(X.LsigF+50)}</b></td><td>26 AWG 2심 꼬음 (신호+GND)</td><td>2</td><td class="l">ESC 신호선은 반드시 GND와 함께 꼬아서. DShot300(양방향) 기본, 오류가 잦으면 DShot150</td></tr>
<tr><td class="l">STM32 → 뒤 리프트 ESC 신호</td><td>${X.LsigR}</td><td><b>${up10(X.LsigR+50)}</b></td><td>26 AWG 2심 꼬음</td><td>2</td><td class="l">ESC의 BEC 빨간선(+5 V)은 빼서 절연</td></tr>
<tr><td class="l">STM32 → 보조익 서보 (좌·우)</td><td>${X.Lail}</td><td><b>${up10(X.Lail+50)}</b></td><td>${X.sAil.txt} 3심</td><td>2</td><td class="l">패널 조인트(y ${X.yJ})에서 서보 커넥터 + 안전 클립, 피크 강하 ${nf(X.sAil.drop,2)} V</td></tr>
<tr><td class="l">STM32 → 방향타 서보 (기운 핀 안쪽 면, 좌·우)</td><td>${X.Lrud}</td><td><b>${up10(X.Lrud+50)}</b></td><td>${X.sRud.txt} 3심</td><td>2</td><td class="l">붐 안을 지나 포드 구멍으로 핀에 들어감</td></tr>
<tr><td class="l">STM32 → 승강타 서보 (수평판 R/L, y ±${X.ySvE})</td><td>${X.Lele}</td><td><b>${up10(X.Lele+50)}</b></td><td>${X.sRud.txt} 3심</td><td>${X.nEle}</td><td class="l">rev3.8: 승강타 반쪽마다 서보 1개. 붐 → 포드 → 기운 핀 속 Ø6 통로 → 수평판 속 (iface_tail.wire_path). 피크 강하 ${nf(X.sRud.drop,2)} V (≤ 0.3 V)</td></tr>
<tr><td class="l">STM32 → GPS·나침반 (마스트)</td><td>${X.Lgps}</td><td><b>${up10(X.Lgps+50)}</b></td><td>GPS 기본 케이블 (JST-GH 6핀)</td><td>1</td><td class="l">날개 위 마스트 → 날개 뿌리 구멍 → 보드. 모자라면 실드 연장선. <b>동체 접착 전에</b> 통로에 넣음</td></tr>
<tr><td class="l">STM32 → 수신기 (ELRS, CRSF)</td><td>${rnd(Math.abs(X.xFC-X.xRx)+60)}</td><td><b>${up10(Math.abs(X.xFC-X.xRx)+110)}</b></td><td>JST-GH 4핀</td><td>1</td><td class="l">수신기는 해치 밑 왼쪽 벽 (x ${compOf(G).rx.x1}~${compOf(G).rx.x2}). 안테나는 동체 밖, 두 안테나를 90°로</td></tr>
<tr><td class="l">폰 S24 ↔ STM32 보드 USB-C</td><td>${compOf(G).phone?rnd(Math.abs((compOf(G).phone.x1+compOf(G).phone.x2)/2-X.xFC)+Math.abs(compOf(G).phone.y1-compOf(G).fc.y2)+80):'–'}</td><td><b>≤ 300</b> (기성품)</td><td>ㄱ자(직각) USB-C ↔ USB-C, 데이터 선</td><td>1</td><td class="l">폰 = OTG 호스트, 보드 = USB CDC. 배터리 앞이나 뒤 끝을 돌아 반대쪽 벽으로, 여유 고리. 홀스터에 케이블을 묶어 커넥터에 당김이 가지 않게. 보드 VBUS 역류 보호 [확인 필요] — 없으면 VBUS 를 끊은 데이터 전용 선</td></tr>
${PT?`<tr><td class="l">날개 대기속도계 → FC CAN1 (왼쪽) / CAN2 (오른쪽)</td><td>${PT.R.cable.total_est}</td><td><b>${PT.cable_buy_mm}</b> (기성품)</td><td>JST-GH 4P CAN 선</td><td>2</td><td class="l">칸 안 ${PT.R.cable.in_bay} + 날개 통로 ${PT.R.cable.wing} + 동체 ${PT.R.cable.fuselage} + 여유 ${PT.R.cable.slack} (4-12). 중간 연결 없음</td></tr>
<tr><td class="l">날개 피토 → 대기속도 센서 (실리콘 튜브, 칸 안)</td><td>${PT.tube_len}</td><td><b>${up10(PT.tube_len+20)}</b></td><td>안지름 ${PT.tube.id} / 바깥 ${PT.tube.od} mm 투명 실리콘</td><td>4</td><td class="l">쪽마다 2가닥 (전압·정압), 연장 카본관 속을 지남. 굽힘 R ≥ ${PT.tube.bend_r_min}, 처짐 없이</td></tr>`:''}
</table></div>
<p class="note">ESC 정격 확인: 리프트 ${X.escL} A / 모터 상한 ${nf(X.IlFull,1)} A ${st(X.escOkL?'g':'r')} · 푸셔 ${X.escP} A / 최대 ${nf(X.IpMax,1)} A ${st(X.escOkP?'g':'r')} (ESC 연속 정격 ≥ 1.5 × 최대전류, ${X.cells}S = 만충 ${nf(X.Vfull,1)} V를 견디는 ESC). 커넥터 정격(순간): XT30 30 A · XT60 60 A · XT90 90 A · AS150 150 A.</p>`;
  /* ---- 4-3 경로 평면도 ---- */
  h+=`<h3>4-3. 배선 경로와 길이 (평면도)</h3>`+drawRouting(G,X)+
  `<p class="cap">왼쪽 날개에는 전원선, 오른쪽 날개에는 신호·서보선만 표시했습니다 (실제로는 양쪽 다 같은 구성 — rev3.8 은 승강타 서보도 좌·우 하나씩). 노란 사각형 = 커넥터, 흰 원 = 붐 진입 구멍, 작은 빨간 상자 = 리프트 ESC(모터 마운트 아래).</p>
<div class="tw"><table><tr><th class="l">경로 구간</th><th>위치</th><th class="l">작업 방법</th></tr>
<tr><td class="l">동체 안 (배터리 → PDB → 뿌리)</td><td>x ${F.bay.x2} → ${X.xP} → ${X.xc}</td><td class="l">PDB는 바닥판(z ≈ ${X.zP0})에 M3 나일론 스페이서로, 전원선과 신호선은 서로 ≥ 20 mm. rev3.8: 동체 조각은 <b>접착</b>되므로 해치(x ≤ ${G.fus.hatch.x2}) 밖을 지나는 선(푸셔 3상, GPS, 날개·꼬리 서보, 리프트 ESC 신호, 피토 CAN)은 모두 <b>접착 전에</b> 바닥 배선 통로에 넣고, <b>여분 당김줄 2가닥 + 여분 서보 연장선 1가닥</b>을 같이 넣어 둡니다 (PHONE_STM32.md 5-5)</td></tr>
<tr><td class="l">날개 통로 (뿌리 → 붐)</td><td>x = ${X.xc} (주스파 ${rnd(W.xTube)}와 뒤스파 ${rnd(W.xRear)} 사이), z ≈ ${X.zCond}</td><td class="l">안지름 <b>${X.condID} mm</b> 통로(빨대·PTFE 튜브) — 그 자리 날개 두께 ${nf(X.thk.t,1)} mm, 들어갈 수 있는 지름 ${nf(X.condRoom,1)} mm ${st(X.condID+1<=X.condRoom?'g':(X.condID+1<=X.condRoom+3?'a':'r'))}. 날개 출력물에 미리 구멍을 모델링(Fusion: 루트 단면에서 y 방향 원 돌출 잘라내기)</td></tr>
<tr><td class="l">붐 진입</td><td>x ${X.xc}, y ±${W.yb} (붐 리브 안)</td><td class="l">붐 옆면 위쪽에 Ø${X.holeD} 구멍 (붐 외경 ${B.OD}의 ${nf(100*X.holeD/B.OD)} %${X.holeD>0.4*B.OD?' → 크면 타원 구멍 2개로 나눔':''}), 모서리 사포 + 고무 그로밋/열수축. 구멍은 N2·N3 클램프 사이(굽힘 모멘트가 낮은 곳)</td></tr>
<tr><td class="l">붐 안 (앞·뒤)</td><td>앞 ${nf(X.xc-L.xf)} mm · 뒤 ${nf(L.xr-X.xc)} mm, 붐 안지름 ${B.ID}</td><td class="l">채움률 앞 ${nf(100*X.fillF)} % ${st(X.fillF<=0.35?'g':(X.fillF<=0.5?'a':'r'))} · 뒤(오른쪽) ${nf(100*X.fillR)} % ${st(X.fillR<=0.35?'g':(X.fillR<=0.5?'a':'r'))} (≤ 35 % 양호). 붐을 끼우기 전에 당김줄(낚싯줄 2가닥) 넣어 두기</td></tr>
<tr><td class="l">붐 → ESC → 모터</td><td>N1 x ${L.xf} · N4 x ${L.xr}</td><td class="l">마운트 바로 뒤 붐 아랫면에 구멍 Ø${Math.max(6,Math.ceil(X.wBr.od*2+2))}, ESC는 붐 아래에 케이블타이 2개 + 방진 테이프 (프롭 바람으로 냉각)</td></tr>
<tr><td class="l">붐 → 꼬리 서보</td><td>방향타 x ${X.xSvT}, z ${X.zSvT} · 승강타 x ${X.xSvE}, y ±${X.ySvE}, z ${X.zSvE}</td><td class="l">포드 위쪽 Ø6 구멍으로 기운 핀에 들어감. 승강타 선은 핀 속 Ø6 통로 → 굽힘 → 수평판 속 (iface_tail.wire_path, 이음면마다 같은 점). 꼬리 조립 전에 당김 실을 넣어 둠</td></tr>
</table></div>`;
  /* ---- 4-4 측면 ---- */
  h+=`<h3>4-4. 동체 안 배치 (측면)</h3>`+drawSide(G,X)+
  `<p class="cap">rev3.8: 폰(오른쪽 벽 세움 홀스터)·STM32 보드·수신기·푸셔 ESC(왼쪽 벽)는 배터리 옆 해치 밑, PDB는 배터리 베이 뒤 바닥(STM32 IMU와 ${nf(X.dFCpdb)} mm). 옛 FC 선반 자리(x ${compOf(G).fcLegacy?compOf(G).fcLegacy.x1+'~'+compOf(G).fcLegacy.x2:'–'})는 비움. 대기속도계는 코가 아니라 <b>양쪽 날개 피토 2개</b>이고 센서는 날개 안 칸에 있습니다 (4-12) — 동체 안에는 CAN 선 2가닥만 들어옵니다. 긴 회색 점선 = 붐 높이(z ${G.boom.z}, y = ±${W.yb}). 회색 점선 마스트 = 설계 본문의 GPS 위치, 초록 = 이 단계의 권장 위치.</p>`;
  /* ---- 4-5 모터 번호 ---- */
  h+=`<h3>4-5. 모터 번호 · 회전 방향 · 보드 방향</h3>`+drawMotors(G,X)+
  `<div class="tw"><table><tr><th>모터</th><th class="l">위치 (x, y)</th><th>회전 (위에서)</th><th>프롭</th><th>STM32 출력</th><th>SERVOn_FUNCTION (ArduPilot 참고)</th><th>모터 테스트</th><th class="l">ESC 위치</th></tr>
<tr><td><b>M1</b></td><td class="l">앞 오른쪽 (${L.xf}, +${W.yb})</td><td>반시계 CCW</td><td>CCW용</td><td>S${OUT('M1').o}</td><td>33</td><td>A</td><td class="l">오른쪽 붐 N1 아래</td></tr>
<tr><td><b>M2</b></td><td class="l">뒤 왼쪽 (${L.xr}, −${W.yb})</td><td>반시계 CCW</td><td>CCW용</td><td>S${OUT('M2').o}</td><td>34</td><td>C</td><td class="l">왼쪽 붐 N4 아래</td></tr>
<tr><td><b>M3</b></td><td class="l">앞 왼쪽 (${L.xf}, −${W.yb})</td><td>시계 CW</td><td>CW용</td><td>S${OUT('M3').o}</td><td>35</td><td>D</td><td class="l">왼쪽 붐 N1 아래</td></tr>
<tr><td><b>M4</b></td><td class="l">뒤 오른쪽 (${L.xr}, +${W.yb})</td><td>시계 CW</td><td>CW용</td><td>S${OUT('M4').o}</td><td>36</td><td>B</td><td class="l">오른쪽 붐 N4 아래</td></tr></table></div>
<p class="note">모터 번호·회전 방향은 펌웨어와 상관없이 이 그림대로입니다. STM32 자체 펌웨어의 모터 시험도 같은 A~D 순서로 만듭니다. (ArduPilot 을 쓸 때만 참고) ArduPilot 모터 테스트(Mission Planner → 설정 → 선택 하드웨어 → Motor Test)는 <b>A = 앞 오른쪽부터 시계방향</b>(A M1 → B M4 → C M2 → D M3)으로 돌립니다. 테스트 순서와 위치가 다르면 SERVOn_FUNCTION 또는 신호선을 바꾸고, 회전 방향이 반대면 <b>모터 3상 선 중 아무 2가닥을 맞바꾸거나</b> ESC 설정에서 반전합니다. 리프트 모터 간격이 앞뒤 ${2*L.d} × 좌우 ${2*W.yb} mm 직사각형이라도 Quad X(Q_FRAME_TYPE = 1)를 그대로 씁니다 (피치·롤 게인은 따로 튜닝). 마운트 바깥쪽 3° 기울임은 이 회전 방향일 때만 요 조종력을 키웁니다.</p>
<div class="wr-tip"><b>STM32 보드 방향 (rev3.8):</b> 보드는 해치 밑 <b>왼쪽 벽에 세워</b> 붙입니다 (x ${compOf(G).fc.x1}~${compOf(G).fc.x2}, z ${compOf(G).fc.z1}~${compOf(G).fc.z2}, 폼 패드). 보드 화살표는 <b>기수(−x) 쪽</b>, 부품면은 동체 안쪽(+y)을 보게 → 펌웨어에서 IMU 축을 '오른쪽으로 90° 굴림'(ArduPilot 이면 <span class="mono">AHRS_ORIENTATION = 8 (Roll90)</span> 또는 24 (Roll270) — 실제 붙인 방향으로 확인 [확인 필요])로 돌려 줍니다. USB·SD·BOOT 버튼은 <b>위(해치 쪽)</b>를 보게 (펌웨어 굽기 DFU). IMU 는 CG x ${A.xCG} 에서 ${nf(Math.abs((compOf(G).fc.x1+compOf(G).fc.x2)/2-A.xCG))} mm 앞 — 자체 펌웨어는 이 거리만큼 원심 가속도 보정(레버암)을 넣습니다. GPS 모듈 화살표는 기수 방향.</div>`;
  /* ---- 4-6 폰 + STM32 (rev3.8, CR-E1) — 칸 배치 · 출력 표 (H2 기준) · 연결 ---- */
  const cc=compOf(G), PSRC={ph:lk('https://www.gsmarena.com/samsung_galaxy_s24-12773.php','GSMArena S24'),
    mk:lk(MCU_BOARD.src,'ArduPilot: Matek H743-WING'),mkg:lk('https://www.getfpv.com/planes/electronics/mateksys-h743-wing-v3-flight-controller.html','GetFPV H743-WING V3'),
    usb:lk('https://github.com/mik3y/usb-serial-for-android','usb-serial-for-android'),esc:lk('https://foil.zone/t/distance-between-esc-and-motor/360','ESC–모터 선 길이 토론'),
    rs:'<span class="mono">design/research/avionics/PHONE_STM32.md</span>'};
  const cRow=(n,q,w,note)=>q?`<tr><td class="l">${n}</td><td>${q.x1}~${q.x2}</td><td>${q.y1!=null?q.y1+'~'+q.y2:'–'}</td><td>${q.z1}~${q.z2}</td><td>${w}</td><td class="l">${note}</td></tr>`:'';
  h+=`<h3>4-6. 폰 + STM32 — 전자장비 칸 · 출력 ${OUT_USED} 채널 · 연결 (rev3.8, CR-E1)</h3>
<p class="note">역할 나눔 (${PSRC.rs} 0·3절): <b>STM32 보드 = 내부 루프</b>(IMU 자세 추정 · 안정화 · VTOL 혼합 · 천이 · 출력 · 실패 대응, 수백 Hz) · <b>폰 = 외부 루프</b>(항법 · 임무 · LTE 통신, 10~50 Hz 목표값 전달, 추정). 폰이 멈춰도 STM32 혼자 자세 유지 · 조종기 수동 비행 · 수직 착륙이 되어야 합니다. 조종기 수신기(CRSF)는 STM32 에 직접 연결합니다.</p>
<div class="tw"><table><tr><th class="l">장비 (해치 밑, comp.*)</th><th>x</th><th>y</th><th>z</th><th>무게 g</th><th class="l">설치 · 정비</th></tr>
${cRow('폰 Samsung Galaxy S24 + 홀스터 (오른쪽 벽 세움)',cc.phone,cc.phone?cc.phone.g+' (추정, 폰 167~168 공식)':'',`147 × 70.6 × 7.6 mm (공식, ${PSRC.ph}), <b>케이스 없이</b> [확인 필요: 사용자 케이스]. PLA 홀스터(동체 담당, <span class="mono">fus_phone_holster</span>) + 구입 젤/폼 패드 2 mm + 벨크로 1줄. 윗변이 위 → 해치를 열고 위로 뽑음 (배터리와 따로). 화면 끔, 홀스터 뒤 공기 틈 2 mm`)}
${cRow('STM32 보드 '+MCU_BOARD.name+' (왼쪽 벽 세움)',cc.fc,cc.mcu?cc.mcu.g:MCU_BOARD.g,`${MCU_BOARD.size}, 폼 패드 + M3 나일론. USB·SD·BOOT 버튼이 위 (해치 쪽). 받침 <span class="mono">fus_mcu_mount</span> (동체 담당)`)}
${cRow('수신기 ELRS (CRSF, 왼쪽 벽)',cc.rx,'약 5','결속 버튼이 위. 안테나는 동체 밖/위로')}
${cRow('푸셔 ESC (왼쪽 벽, 해치 밑으로 옮김)',cc.esc,'약 60 (추정)',`배터리선은 짧게, <b>모터 3상선을 ${m2(X.Lpmot)} 로 늘림</b> — 배터리선이 길면 ESC 콘덴서가 전압 스파이크를 못 받음 (${PSRC.esc}). 해치 밑이라 접착 뒤에도 교체 가능 (방화벽 쪽 정비 창은 매끈한 겉면·강성과 충돌해 2순위)`)}
${cRow('배터리 칸',cc.bat,'','배터리 ±'+F.cgRange+' 밀어 맞춤. 뒤로 다 밀면 해치 개구부 밖 — 계획서 M6')}
</table></div>
<div class="wr-two"><div class="tw"><table><tr><th class="l">STM32 보드 후보 (H 시리즈)</th><th>PWM</th><th class="l">판단</th></tr>
<tr><td class="l"><b>${MCU_BOARD.name}</b> (${MCU_BOARD.mcu})</td><td>${MCU_BOARD.pwm}</td><td class="l"><b>권장</b> — 사용자가 생각한 H7 그대로, IMU 2 + 기압계, 서보 BEC 8 A, 입력 6S 직결, ${MCU_BOARD.g} g (${PSRC.mk}, ${PSRC.mkg})</td></tr>
<tr><td class="l">Matek H743-SLIM V3</td><td>13</td><td class="l">7 g 로 가볍지만 서보 BEC 없음 → 외부 BEC 필요</td></tr>
<tr><td class="l">Holybro Kakute H743-Wing</td><td>윙용 다수</td><td class="l">동급 대안</td></tr>
<tr><td class="l">Kakute H7 v2</td><td>9</td><td class="l">출력 부족 (9 &lt; ${OUT_USED})</td></tr>
<tr><td class="l">NUCLEO-H743ZI2 · WeAct MiniH743</td><td>많음</td><td class="l">개발용. IMU·기압계·서보 전원이 없어 따로 붙여야 함 → 비행용 비권장</td></tr>
</table></div>
<div class="tw"><table><tr><th>조종기 채널</th><th class="l">기능 (STM32 펌웨어 · ArduPilot 참고 같음)</th></tr>${rcChanMap.map(r=>`<tr><td>CH${r[0]}</td><td class="l">${r[1]}</td></tr>`).join('')}</table>
<p class="note">H1 해결: 채널 8 은 비행 모드만, 비상정지는 <b>채널 9</b> (예전 문서는 채널 8 에 둘 다 있었음).</p></div></div>
<h4>STM32 출력 ${OUT_USED} 채널 배정 — 이 표가 기준 (H2)</h4>
<div class="tw"><table><tr><th>보드 출력</th><th class="l">장치</th><th>쪽</th><th class="l">주기 · 출력 묶음</th><th>ArduPilot 참고 FUNCTION</th><th class="l">메모</th></tr>
${OUT_MAP.map(q=>`<tr><td><b>S${q.o}</b></td><td class="l">${q.dev}</td><td>${{L:'왼쪽',R:'오른쪽',C:'동체'}[q.side]}</td><td class="l">${q.hz}</td><td>${q.fn?q.fn+' '+q.fnN:'—'}</td><td class="l">${q.rev||''}</td></tr>`).join('')}
</table></div>
<p class="note">같은 묶음(1/2 · 3~6 · 7~10 · 11/12 · 13) 안에서는 주기·프로토콜이 같아야 합니다 (${PSRC.mk}). 그래서 리프트 4개를 묶음 3~6 에 모으고 서보 6개를 50 Hz 묶음 7~10 · 11/12 에, 푸셔를 묶음 1/2 에 두었습니다. <b>승강타 2개는 같은 '승강타' 명령</b>을 받고, 왼쪽(S${OUT('eleL').o})은 지상에서 두 쪽이 같은 방향·같은 각인지 보고 반전 여부를 정합니다 (Q11, 위험 R7). 이 표는 배선도(4-1), 모터 그림(4-5), 날개 뿌리 커넥터(4-7), 5단계 ArduPilot 참고 표가 모두 같이 읽습니다.</p>
<div class="tw"><table><tr><th class="l">연결</th><th class="l">STM32 보드 쪽</th><th class="l">메모</th></tr>
<tr><td class="l">폰 S24</td><td class="l">USB-C (보드 = USB CDC 장치, 폰 = OTG 호스트)</td><td class="l">Android 앱은 ${PSRC.usb} (루트 불필요). 대안: UART + USB-시리얼 변환기. 비행 중 폰 충전은 안 함. 폰 끊김(하트비트 약 0.5 s, 추정) → STM32 가 자세 유지 + 조종기 우선 → 조종기도 끊기면 호버 중 수직 착륙 / 순항 중 선회 대기 후 착륙 [확인 필요: 펌웨어 단계]</td></tr>
<tr><td class="l">수신기 ELRS</td><td class="l">UART (CRSF)</td><td class="l">폰이 죽어도 조종 가능. 단거리 텔레메트리 백업</td></tr>
<tr><td class="l">GPS 마스트 (M10Q-5883)</td><td class="l">UART + I2C (나침반)</td><td class="l">주 GNSS·나침반. 폰 GNSS 는 교차 확인용</td></tr>
<tr><td class="l">대기속도계 ×2 (날개 피토, 4-12)</td><td class="l">CAN (DroneCAN)</td><td class="l">보드 CAN 포트 수 [확인 필요] — 1개면 두 센서를 한 버스에 노드 ID 를 달리해 연결</td></tr>
<tr><td class="l">리프트 ESC ×4 · 푸셔 ESC</td><td class="l">S${OUT('push').o}, S${OUT('M1').o}~S${OUT('M4').o}</td><td class="l">ESC BEC 빨간선 절연</td></tr>
<tr><td class="l">서보 ×${X.nServo}</td><td class="l">S${OUT('ailL').o}~S${OUT('rudR').o}, 보드 서보 레일 (BEC)</td><td class="l">피크 합 ${nf(X.IsvPk,1)} A (서보 ${nf(X.svPk,1)} A/개, 경험값) — 보드 BEC 8 A 와 비교 ${st(0.6*X.IsvPk<=8?'g':'a')} (60 % 동시 피크 가정)</td></tr>
</table></div>`;
  /* ---- 4-6b ArduPilot 참고 (CR-E1 전 내용, 지우지 않음) ---- */
  h+=`<h3>4-6b. (ArduPilot 을 쓸 때만 참고) 출력 FUNCTION · 포트 · 배선 관련 ArduPilot 파라미터</h3>
<div class="wr-warn"><b>폰+STM32 로 바뀜 (CR-E1) — ArduPilot 을 쓸 때만 참고.</b> 자체 펌웨어가 준비되기 전에 같은 보드(${MCU_BOARD.name})에 ArduPilot 을 올려 시험 비행하는 경우에만 씁니다. 출력 번호는 위 4-6 표와 같아서 배선은 바꾸지 않습니다 (SERVOn = 보드 출력 Sn).</div>
<div class="wr-two"><div class="tw"><table><tr><th>출력</th><th class="l">연결</th><th>FUNCTION</th><th class="l">비고</th></tr>
${OUT_MAP.filter(q=>q.fn>0).map(q=>`<tr><td>SERVO${q.o}</td><td class="l">${q.dev}</td><td>${q.fn}</td><td class="l">${q.fnN}${q.rev?' · SERVO'+q.o+'_REVERSED '+(q.k==='eleL'?'후보 (Q11)':'필요하면'):''}</td></tr>`).join('')}
<tr><td>UART</td><td class="l">GPS · 수신기(CRSF) · (텔레메트리)</td><td colspan="2" class="l">SERIALn_PROTOCOL = 5 / 23 / 2. 폰을 MAVLink 보조 컴퓨터로 쓰면 USB 또는 UART 에 MAVLink2</td></tr>
<tr><td>I2C</td><td class="l">나침반(GPS 안)</td><td colspan="2" class="l">대기속도계는 I2C 를 쓰지 않음 (예비안만, 4-12)</td></tr>
<tr><td>CAN</td><td class="l">대기속도계 왼쪽 / 오른쪽 (날개 피토)</td><td colspan="2" class="l">CAN_P1_DRIVER = 1 (포트 2개면 CAN_P2_DRIVER = 1), CAN_D1_PROTOCOL = 1, ARSPD_TYPE = ARSPD2_TYPE = 8 (DroneCAN)</td></tr>
</table></div>
<div class="wr-param"># (ArduPilot 참고) 배선·전원 관련 (나머지는 5단계 설정에서)
Q_ENABLE = 1   Q_FRAME_CLASS = 1   Q_FRAME_TYPE = 1
Q_M_PWM_TYPE = 5     # DShot300 (양방향 DShot에 권장; 신호선 ${X.LsigR} mm, 오류 잦으면 4 = DShot150)
SERVO_BLH_BDMASK = ${BDMASK}   # 리프트 SERVO${OUT('M1').o}~${OUT('M4').o} 양방향 DShot (4-6 표, 출력 묶음 3~6)
SERVO_BLH_POLES = ${X.LM.poles}   # MN501-S 28극 추정 — 모터 자석 수를 세어 확인
SERVO_DSHOT_ESC = 1  # BLHeli32/AM32
SERVO_BLH_AUTO = 1   # 모터 출력에 ESC 설정 통과(passthrough)
INS_HNTCH_ENABLE = 1   INS_HNTCH_MODE = 3   INS_HNTCH_OPTS = 2   # ESC RPM 기반, 모터별 노치
BATT_MONITOR = 4     # 아날로그 PM08 (PM08-CAN이면 8 = DroneCAN)
BATT_CAPACITY = ${X.mAh}
BATT_LOW_VOLT = ${nf(3.5*X.cells,1)}   BATT_CRT_VOLT = ${nf(3.35*X.cells,1)}   # 5단계 표와 같음 (3.5 / 3.35 V/셀)
BATT_FS_LOW_ACT = 1  BATT_FS_CRT_ACT = 4   # RTL (집 위 QRTL) / QLAND — 6 은 SITL 에서 그 자리 착륙
BATT_AMP_PERVLT, BATT_VOLT_MULT = 전원 모듈 문서 값 → 실측 보정
AHRS_ORIENTATION = 실제 붙인 방향 (보드를 왼쪽 벽에 세움 — 4-5)   COMPASS_ORIENT = 0
ARMING_RUDDER = 0      # 러더 스틱 아밍 끔 → 스위치로만
RC7_OPTION = 153       # 아밍/디스아밍 스위치
RC9_OPTION = 31        # 모터 비상정지 (H1: 채널 8 은 FLTMODE_CH 라 채널 9 로 옮김)
BRD_SAFETY_DEFLT = 0   # 안전 버튼 없음 (아밍 플러그로 대신)
CAN_P1_DRIVER = 1   CAN_D1_PROTOCOL = 1   # 날개 대기속도계 2개 DroneCAN
ARSPD_ENABLE = 1   ARSPD_TYPE = 8   ARSPD2_TYPE = 8   # 나머지 ARSPD_* 는 5단계 ⑥</div></div>
<p class="note">PWM 출력은 몇 개씩 <b>타이머 그룹</b>으로 묶여 같은 그룹은 같은 프로토콜·주파수를 씁니다. 4-6 표가 ${MCU_BOARD.name} 의 묶음에 맞춰 리프트(SERVO${OUT('M1').o}~${OUT('M4').o})를 한 묶음에 두었습니다. 다른 보드를 쓰면 그 보드의 묶음 표를 보고 4-6 표(OUT_MAP) 한 곳만 고칩니다. ESC의 BEC 출력(빨간선)은 보드 서보 레일에 연결하지 마세요 (BEC 충돌).</p>
<div class="wr-tip"><b>양방향 DShot 체크:</b> (1) ESC 펌웨어가 AM32(또는 BLHeli32 32.7 이상)인지 — BLHeli_S 원본과 일반 PWM ESC는 RPM을 못 돌려줌 (${SRC.dshot}). (2) 리프트 4개가 DMA 가 되는 출력 묶음에 있는지 (IOMCU 보드는 MAIN 에서 안 되고 AUX 에서만 됨, ${SRC.tel}). (3) ESC RPM 4개가 0이 아니고 오류율이 1 % 미만인지. (4) 큰 프롭·낮은 KV는 동기 잃음(desync)이 생길 수 있으니 AM32 설정기에서 demag 보상을 높이고 시작 출력을 확인. 그다음 ${SRC.notch} 순서대로 노치 주파수(호버 RPM/60 아래)·대역폭(그 절반)을 정합니다 — STM32 자체 펌웨어도 같은 원리로 ESC RPM 노치를 넣습니다.</div>`;
  /* ---- 4-7 커넥터 핀·채움 ----
     rev3.8: 한쪽 날개 뿌리로 서보 3개 (보조익 + 방향타 + 승강타). 서보 + / GND 핀 수 = ceil(3 서보 × 피크 / 핀 정격 5 A) (GX16 핀 정격 약 5 A, 추정 — 제조사 표 확인).
     신호 = ESC 2 + ESC GND 1 + 서보 3. 합계 핀 수로 커넥터를 고름 (계획서 7절 '왼쪽 커넥터 핀' (가) 안, X.svPk 로 판정). */
  const PIN_A=5, svSide=3, nPwr=Math.max(1,Math.ceil(svSide*X.svPk/PIN_A)), nPins=2*nPwr+3+svSide;
  const connName=nPins<=8?'GX12 8핀 (나사 잠금) 또는 JST-SM 8P':nPins<=10?'GX16 10핀 (나사 잠금)':'GX20 12핀 (나사 잠금)';
  const pinRows=[];
  for(let i=0;i<nPwr;i++) pinRows.push(['서보 + '+nf(X.Vs,1)+' V'+(nPwr>1?' ('+(i+1)+')':''),'서보 + '+nf(X.Vs,1)+' V'+(nPwr>1?' ('+(i+1)+')':''),X.sRud.txt]);
  for(let i=0;i<nPwr;i++) pinRows.push(['서보 GND'+(nPwr>1?' ('+(i+1)+')':''),'서보 GND'+(nPwr>1?' ('+(i+1)+')':''),X.sRud.txt]);
  pinRows.push(['ESC M3 신호 (S'+OUT('M3').o+')','ESC M1 신호 (S'+OUT('M1').o+')','26 AWG'],['ESC M2 신호 (S'+OUT('M2').o+')','ESC M4 신호 (S'+OUT('M4').o+')','26 AWG'],['ESC 신호 GND','ESC 신호 GND','26 AWG'],
    ['보조익 왼쪽 (S'+OUT('ailL').o+')','보조익 오른쪽 (S'+OUT('ailR').o+')',X.sAil.txt],['방향타 왼쪽 (S'+OUT('rudL').o+')','방향타 오른쪽 (S'+OUT('rudR').o+')',X.sRud.txt],
    ['승강타 왼쪽 (S'+OUT('eleL').o+')','승강타 오른쪽 (S'+OUT('eleR').o+')',X.sRud.txt]);
  h+=`<h3>4-7. 날개 뿌리 커넥터 (날개를 떼어낼 때 분리하는 곳)</h3>
<div class="tw"><table><tr><th>핀</th><th class="l">왼쪽 (${nPins}핀)</th><th class="l">오른쪽 (${nPins}핀)</th><th>선</th></tr>
${pinRows.map((r,i)=>`<tr><td>${i+1}</td><td class="l">${r[0]}</td><td class="l">${r[1]}</td><td>${r[2]}</td></tr>`).join('')}
<tr><td>전원</td><td class="l">${X.cFeed.n} 1개</td><td class="l">${X.cFeed.n} 1개</td><td>${X.wFeed.txt}</td></tr></table></div>
<p class="note">rev3.8: 승강타 서보가 좌·우 하나씩이 되어 한쪽 뿌리로 서보 3개가 지납니다 (예전 8핀은 왼쪽에 승강타 핀이 없었음 — 계획서 7절). 서보 피크 합(한쪽 서보 3개 동시) ${nf(svSide*X.svPk,1)} A → 핀 정격 약 ${PIN_A} A(추정)로 + 와 GND 를 ${nPwr}핀씩 → <b>${nPins}핀 신호 커넥터: ${connName}</b>, 좌·우 같은 커넥터. 정격은 구입품 사양서로 확인 [확인 필요]. 전원 커넥터 수/암 방향: <b>전원이 오는 쪽(동체)이 암(구멍)</b>. 커넥터는 동체 새들 앞쪽 x ≈ ${X.xc}에 고정하고 선에 50 mm 여유 고리를 둡니다.</p>
<div class="tw"><table><tr><th class="l">채움률 검사</th><th>안지름</th><th>들어가는 선</th><th>채움률</th><th>판정</th></tr>
<tr><td class="l">붐 앞쪽 (분기 → N1)</td><td>${B.ID}</td><td class="l">${X.wBr.txt} ×2 + 신호 2심</td><td>${nf(100*X.fillF)} %</td><td>${st(X.fillF<=0.35?'g':(X.fillF<=0.5?'a':'r'))}</td></tr>
<tr><td class="l">붐 뒤쪽 (좌·우 같음, 분기 → N4 → 포드)</td><td>${B.ID}</td><td class="l">${X.wBr.txt} ×2 + 신호 2심 + 서보선 2개 (방향타 + 승강타)</td><td>${nf(100*X.fillR)} %</td><td>${st(X.fillR<=0.35?'g':(X.fillR<=0.5?'a':'r'))}</td></tr>
<tr><td class="l">날개 통로 (좌·우 같음)</td><td>${X.condID}</td><td class="l">${X.wFeed.txt} ×2 + ESC 신호 4심 + 서보선 3개</td><td>${nf(100*X.bundle/(Math.PI*X.condID*X.condID/4))} %</td><td>${st(X.condID+1<=X.condRoom?'g':'a')}</td></tr>
</table></div>
${X.fillR>0.5?`<div class="wr-warn">붐 안이 너무 꽉 찹니다 → 서보선은 붐 아랫면에 열수축 슬리브로 붙여 따로 보내세요.</div>`:''}
${X.condID+1>X.condRoom?`<div class="wr-warn">통로가 날개 두께에 안 들어갑니다 → 전원선은 날개 아랫면 홈(깊이 ${nf(X.wFeed.od+1,1)} mm)으로, 신호선만 통로로 보내세요.</div>`:''}`;
  /* ---- 4-8 전력 예산 ---- */
  h+=`<h3>4-8. 전력 예산</h3>
<div class="tw"><table><tr><th class="l">비행 상태</th><th>전력 W</th><th>전류 A</th><th>배터리 C</th><th class="l">메모</th></tr>`+
  X.phases.map((q,i)=>`<tr><td class="l">${q.n}</td><td>${nf(q.P)}</td><td>${nf(q.I,1)}</td><td>${nf(q.C,1)}</td><td class="l">${['FC·GPS·RX·텔레메트리 '+nf(X.Pav)+' W + 서보 평균 '+nf(X.Vs*X.IsvAvg,1)+' W (BEC 효율 85 %)','모터당 '+nf(p.PhovE)+' W, 최악 CG 시 앞(뒤) 모터 '+nf(X.IlHovW,1)+' A','앞 천이 약 '+nf(p.mission.tTr,0)+' 초 (추정)','L/D '+nf(p.LDcr,1)+' (항력 극선, 추정)','설계 순간 피크 → 메인선·커넥터·배터리 C 기준'][i]}</td></tr>`).join('')+
  `<tr><td class="l"><b>사용 가능 에너지 (80 %)</b></td><td colspan="4" class="l"><b>${nf(X.Euse)} Wh</b> → 호버만 ${nf(X.tHov,1)} 분 · 순항만 ${nf(X.tCr,1)} 분 · 설계 임무(이륙 1 + 착륙 1.5 분 호버, 천이 2회, 잔량 20 %) 뒤 순항 ${nf(p.mission.tCrMin,1)} 분 · ${nf(p.mission.rangeKm,1)} km</td></tr>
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
<li>나침반(GPS 퍽)은 메인선·PDB·전원 모듈·배터리에서 <b>≥ ${COMPASS_NEED.hi} mm</b>, 리프트·푸셔 전원선에서 <b>≥ ${COMPASS_NEED.mid} mm</b>, ESC·모터(자석)에서 <b>≥ ${COMPASS_NEED.mag} mm</b> (15~20 cm 규칙). 철 나사·자석·스테인리스 걸쇠 ≥ 80 mm (rev3.8 해치는 자석이 없고 걸쇠 x ${G.fus.hatch.latch?G.fus.hatch.latch.x:''}). ArduPilot도 외부 나침반을 마스트로 전원 분배부에서 위로 멀리 두라고 권장 (${SRC.mag}).</li>
<li>보드 내장 나침반은 쓰지 않고 GPS 안의 외부 나침반만 사용 (폰 지자기 센서도 배터리·대전류선 옆이라 쓰지 않음).</li>
<li>ESC 신호선은 반드시 GND선과 함께 꼬고, 전원선과는 <b>반대쪽 벽</b>으로 (교차할 때는 직각으로).</li>
<li>STM32 보드는 PDB·메인선에서 ≥ 30 mm 떨어뜨리고(현재 ${nf(X.dFCpdb)} mm ${st(X.dFCpdb>=30?'g':'a')}), 방진 패드 위에.</li>
<li>리프트 ESC 입력마다 저ESR 콘덴서 <b>${X.capUF} µF ${X.capV} V</b> (${X.cells}S 만충 ${nf(X.Vfull,1)} V보다 25 % 이상 높은 내압, 배터리선이 길어서 생기는 전압 스파이크 흡수, ESC에서 30 mm 안).</li>
<li>수신기 안테나는 카본 붐·스파와 전원선에서 ≥ 50 mm, 두 안테나를 90° 엇갈리게. 텔레메트리 안테나는 수신기 안테나에서 ≥ 100 mm.</li>
<li>I2C 선(나침반)은 30 cm 이하가 이상적 — 날개 대기속도계는 선이 약 1 m 라 I2C 대신 DroneCAN. GPS 케이블이 ${X.Lgps} mm라 길면 꼬인 실드선으로 연장하고, 문제가 생기면 DroneCAN GPS로 교체.</li>
<li>완성 후 <b>나침반 간섭 보정 (ArduPilot: COMPASS_MOT)</b>(프롭 장착, 기체 고정, 스로틀을 천천히 올림): 간섭이 30 % 이하면 양호, 60 % 이상이면 GPS를 더 멀리.</li>
</ul>`;
  /* ---- 4-10 안전 ---- */
  h+=`<h3>4-10. 안전 — 아밍 · 퓨즈 · 첫 전원</h3>
<div class="wr-warn"><b>프롭은 모든 배선·설정·모터 방향 확인이 끝날 때까지 끼우지 않습니다.</b> 리프트 프롭(${L.inch}")은 손가락을 자를 수 있습니다.</div>
<ul class="wr-chk">
<li><b>메인 커넥터 ${X.cMain.n}</b>: ${X.cells}S(${nf(X.Vfull,1)} V)에서 연결 순간 불꽃·커넥터 손상을 막음. 스파크 방지형이 아니면 쓰지 않습니다.</li>${X.nPack>1?`<li><b>${X.packS}S 팩 ${X.nPack}개 직렬</b>: 직렬 점퍼(${X.cPack.n})를 먼저 끼우고 메인 커넥터를 마지막에 연결. 두 팩은 같은 용량·같은 사이클·같은 충전 상태로, 충전은 팩마다 따로. ${X.cells}S 직류 ${nf(X.Vfull,1)} V는 감전·아크 위험이 6S보다 큼 — 단자를 항상 덮어 둡니다.</li>`:''}
<li><b>아밍 플러그</b>: 메인 + 선에 끼우는 짧은 점퍼(${X.cMain.n.split(' ')[0]} 수/암 한 쌍, ${X.wMain.txt}). 동체 옆면 x ≈ ${rnd((F.bay.x2+X.xP)/2)}에서 해치를 열지 않고 뺄 수 있게 (동체 접착 전에 자리를 정함). 빼면 ESC 5개 전원만 끊김.</li>
<li><b>퓨즈는 항전장비 가지에만</b> (${X.fuseA} A 미니 블레이드): STM32 보드·BEC 배선 합선 시 화재 방지. <b>모터 전원선에는 퓨즈를 넣지 않습니다</b> — 비행 중 끊어지면 바로 추락합니다. 대신 위 표의 선 굵기·커넥터 정격을 지킵니다.</li>
<li>조종기: 아밍 스위치(채널 7) + 모터 비상정지 스위치(<b>채널 9</b> — 채널 8 은 비행 모드, H1), 러더 스틱 아밍 끔. 페일세이프는 수신기에서 “신호 없음” 출력.</li>
<li>첫 전원은 <b>스모크 스토퍼(전류 제한기)</b> 또는 실험용 전원(전류 제한 1 A)으로. 퓨즈 대신 쓰는 1회용 점검 도구입니다.</li>
<li>배터리 경보: BATT_LOW ${nf(3.5*X.cells,1)} V(셀당 3.5 V) → RTL(BATT_FS_LOW_ACT 1, 집 위에서 QRTL), BATT_CRT ${nf(3.35*X.cells,1)} V(셀당 3.35 V) → 그 자리 수직 착륙(BATT_FS_CRT_ACT 4). 5단계 표와 같음.</li>
</ul>`;
  /* ---- 4-11 작업 순서 ---- */
  h+=`<h3>4-11. 작업 순서 (체크리스트)</h3>
<ol class="steps">
<li><b>[3단계 중에]</b> 붐을 노드 클램프에 끼우기 <b>전에</b> 붐 진입 구멍 Ø${X.holeD}(x ${X.xc}), 앞뒤 ESC 구멍(x ${L.xf}, ${L.xr}), 꼬리 쪽 구멍(x ${rnd(T.xFinTE-T.jointL)})을 뚫고 사포질, 붐마다 당김줄 2가닥을 넣어 둡니다.</li>
<li><b>[3단계 중에]</b> 날개 중앙부 출력 조각에 안지름 ${X.condID} mm 통로를 끼워 넣고, 뿌리(y = 0, x ${X.xc})와 붐 위(y = ±${W.yb})에 출구 구멍을 냅니다.</li>
<li>4-2 표대로 선을 자르고 양 끝에 번호표(예: “L-F +”)를 붙입니다. 전원선은 빨강/검정, 꼬아 둡니다.</li>
<li>붐 안 배선: 분기 납땜(피드 ${X.wFeed.txt} → 앞·뒤 ${X.wBr.txt}) 후 열수축 2겹, 당김줄로 앞·뒤 ESC 자리와 꼬리까지 당깁니다. 서보선(방향타${'·승강타'})도 같이.</li>
<li>ESC를 마운트 아래 붐에 고정, 입력에 ${X.cEscIn.n} + 콘덴서 ${X.capUF} µF ${X.capV} V 납땜, ESC BEC 빨간선 절연.</li>
<li>모터 3상 선을 ${bullet(X.IlMax)}로 연결 (순서는 아직 아무렇게나 — 9번에서 방향 확인).</li>
<li><b>[동체 접착 전 — 3단계 '전자장비 먼저']</b> 동체: PDB·전류센서·아밍 플러그·퓨즈 설치, 메인선 ${X.wMain.txt}, 날개 뿌리 커넥터(전원 ${X.cFeed.n} ×2, 신호 ${nPins}핀 ×2) 고정. 해치 밖을 지나는 선(푸셔 3상 ${m2(X.Lpmot)}, GPS, 서보 연장, ESC 신호, 피토 CAN)과 여분 당김줄 2 + 여분 서보선 1 을 바닥 통로에 넣음.</li>
<li>해치 밑: STM32 보드(왼쪽 벽, 화살표 기수 방향, USB 위)·수신기·푸셔 ESC·부저/LED, 폰 홀스터(오른쪽 벽)에 S24 + USB-C 직각 케이블. 날개 대기속도계 CAN 선 2가닥은 4-12 순서(V 홈 → 옆벽 클립 → 보드)로, GPS 마스트 x ${gR.x} 높이 ${gR.h}.</li>
<li><b>전원 점검 (프롭 없음)</b>: 멀티미터로 메인 +/− 사이 단락 없음 확인 → 스모크 스토퍼로 첫 전원 → BEC 출력 ${nf(X.Vs,1)} V, 보드 5 V 확인. <b>이 시험(모터·서보·대기속도계·폰 연결)을 다 통과한 뒤에만 동체를 접착</b>합니다 (3단계 3-9).</li>
<li>STM32 펌웨어 굽기(DFU, 보드 USB) → 폰 앱 연결 확인 → 가속도·나침반·조종기 보정 → <b>모터 시험 A~D</b>로 번호·회전 방향 확인 (4-5 그림과 같아야 함). (ArduPilot 을 쓸 때만: 4-6b 파라미터 입력 후 같은 순서)</li>
<li>조종면 방향 확인: 안정화 모드에서 기체를 오른쪽으로 기울이면 오른쪽 보조익이 내려가야 함, 기수를 내리면 <b>승강타 두 쪽이 함께 위로</b> (반대면 그 출력 반전 — 4-6 표, ArduPilot 이면 SERVOn_REVERSED).</li>
<li>전류·전압 보정: 멀티미터 전압과 비교해 전압 배율, 충전량으로 전류 배율 보정 (ArduPilot 이면 BATT_VOLT_MULT · BATT_AMP_PERVLT).</li>
<li>프롭 장착(CW/CCW 확인) → 기체를 묶고 나침반 간섭 측정(ArduPilot 이면 COMPASS_MOT) → 호버 시험(5단계).</li>
</ol>
${PT?pitotSection(PT,G):''}
<p class="note">이 단계의 추가 계산값(전류, 길이, 선 굵기, 거리)은 모두 4단계 모듈 computeWiring(G)에서 설계 객체로부터 계산합니다. 선 허용전류·무게는 실리콘 연선 일반값, 서보 피크 전류는 ${p.servoG} g급 경험값(${nf(X.svPk,1)} A)입니다.</p>
</div>`;
  return h;
}

root.render_wiring=render_wiring;
root.computeWiring=computeWiring;
root.WIRING_OUT_MAP=OUT_MAP; root.WIRING_RCCH=rcChanMap; root.WIRING_BDMASK=BDMASK; root.WIRING_MCU_BOARD=MCU_BOARD; root.WIRING_ELEV_SERVO_Y=ELEV_SERVO_Y;   /* 5단계(flight.js)·3단계가 같은 표를 읽음 (H2) */
if(typeof module!=='undefined'&&module.exports) module.exports={render_wiring,computeWiring};
})(typeof window!=='undefined'?window:globalThis);
