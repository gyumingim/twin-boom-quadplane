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

/* ---------------------------------------------------------------------
   1. 설계값 → 비행 제어기 수치
   --------------------------------------------------------------------- */
function flightNumbers(G){
  const W=G.wing,A=G.aero,Fu=G.fus,L=G.lift,P=G.push,B=G.boom,T=G.tail,p=G.parts,I=G.I,S=G.spar;
  const m=I.mVtol, mg=m*g0, cells=p.cells, Vb=p.Vb, mAh=p.mAh;
  const Vs=A.Vs_v, Vcr=A.Vcr;
  /* 속도 (m/s) */
  const vMin=Math.ceil(1.3*Vs);                                   // ARSPD_FBW_MIN = 1.3·Vs 올림
  const vMax=Math.max(vMin+6,Math.min(Math.round(1.45*Vcr),Math.floor(0.85*S.VD)));   // ≤ 0.85·V_D (구조 설계 급강하 속도)
  const vTrim=cl(rd(Vcr,0.5),vMin+1,vMax-2);                       // TRIM_ARSPD = 순항속도
  const vAssist=Math.min(vMin-1,Math.max(Math.ceil(1.05*Vs),vMin-2)); // Q_ASSIST_SPEED : 실속 바로 위, FBW_MIN 아래
  /* 호버 */
  const thrHover=p.Thov/p.Tmax;                                     // 추력 기준 호버 스로틀 (= 1 / 추력무게비)
  const expo=+interp([[5,0.5],[10,0.65],[20,0.75],[32,0.8]],L.inch).toFixed(2);
  const Ihov=4*p.PhovE/Vb, Icr=p.Pcr/Vb;                            // A
  const rpmHov=p.rpmMax*Math.sqrt(thrHover), fHov=rpmHov/60;       // 호버 회전 주파수 Hz (1P)
  const gyroF=Math.max(20,Math.round(289.22*Math.pow(L.inch,-0.838)));
  const accRPfull=Math.max(10000,rd(-2.613267*L.inch**3+343.39216*L.inch**2-15083.7121*L.inch+235771,100));
  const accRP=Math.max(10000,rd(0.5*accRPfull,1000)), accY=Math.max(8000,rd(0.25*accRPfull,1000));
  const rateP=+cl(0.25*10/L.inch,0.08,0.25).toFixed(3), rateD=+cl(0.004*10/L.inch,0.0015,0.004).toFixed(4);
  /* 천이 (푸셔 추력 T(V) = Tp(1 − (V/V_pitch)²), 항력 D(V) = mg(0.02 + (V/Vcr)²/LD)) */
  const Vpitch=Math.max(1.25*Vcr,0.85*p.rpmP/60*p.pitchIn*0.0254);
  const Tf=V=>p.Tp*Math.max(0,1-(V/Vpitch)**2), Df=V=>mg*(0.02+(V/Vcr)**2/p.o.LD);
  const series=[[0,0]]; let V=0,x=0,t=0,tAcc=NaN,dAcc=NaN,tCr=NaN; const dt=0.02;
  while(t<90){ const a=(Tf(V)-Df(V))/m; if(a<=0.02) break; V+=a*dt; x+=V*dt; t+=dt;
    if(isNaN(tAcc)&&V>=vMin){tAcc=t;dAcc=x;} if(V>=vTrim){tCr=t;break;} if(Math.abs(t/0.25-Math.round(t/0.25))<dt/0.5) series.push([t,V]); }
  series.push([t,V]);
  const vReach=V, a0=(Tf(0)-Df(0))/m;
  const transOK=!isNaN(tAcc);
  const transMs=5000, decel=2.0;
  const dRamp=transOK?(vMin+Math.min(vTrim,vMin+a0*0.5*transMs/1000))/2*transMs/1000:NaN;
  const dDec=vTrim*vTrim/(2*decel), tDec=vTrim/decel;
  const transFail=transOK?Math.max(10,up(2*tAcc+5,5)):20;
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
  const trimThr=cl(Math.round(100*Math.cbrt(p.Pcr/p.PpE)*0.8),25,75);
  /* 손던지기 가능 여부 */
  const handOK=Vs<=9.0&&m<=3.0;
  /* 레버(모터 배치) */
  const arms={front:L.d,side:W.yb};
  /* 테더 */
  const tether={h:0.5,line:Math.ceil(3*p.Tmax),anchorKg:Math.ceil(1.5*p.Tmax/g0*10)/10};
  const sGear=Fu.gear.type==='arch'?{x1:Fu.gear.x1,x2:Fu.gear.x2,txt:'랜딩기어 아치'}:{x1:L.xf,x2:L.xr,txt:'붐 다리 (앞 N1 · 뒤 N4)'};
  return {m,mg,cells,Vb,mAh,Vs,Vcr,vMin,vMax,vTrim,vAssist,thrHover,expo,Ihov,Icr,rpmHov,fHov,gyroF,accRPfull,accRP,accY,rateP,rateD,
    Vpitch,series,tAcc,dAcc,tCr,vReach,a0,transOK,transMs,decel,dRamp,dDec,tDec,transFail,r30,loiterR,fieldLen,
    mAhPerMinHov,mAhPerMinCr,lowMah,crtMah,batSmall,usable,tHovOnly,tCrOnly,tMission,vLow,vCrt,vArm,cAil,throws,
    cgLo,cgHi,mEst,mVonly,xNose,cgPer10Bat,cgPer10gNose,cgPer10gTail,pitchTrim,trimThr,handOK,arms,tether,sGear,
    hovTWgo:1.7, hovThrMax:1/1.7};
}

/* ---------------------------------------------------------------------
   2. 파라미터 표
   --------------------------------------------------------------------- */
function paramList(G,N){
  const p=G.parts,L=G.lift,A=G.aero;
  const rows=[];   // [그룹, 이름(4.5+), 값, 옛 이름, 근거]
  const add=(g,n,v,old,why)=>rows.push({g,n,v,old:old||'',why:why||''});
  let gp='① 쿼드플레인 켜기·프레임';
  add(gp,'Q_ENABLE',1,'','먼저 이것만 쓰고 재부팅 → 파라미터 새로고침 (Q_ 파라미터가 나타남)');
  add(gp,'Q_FRAME_CLASS',1,'','쿼드 (리프트 모터 4개)');
  add(gp,'Q_FRAME_TYPE',1,'','X 배치 (앞오른쪽 M1 반시계). 붐 간격 '+(2*G.wing.yb)+' × 모터 간격 '+(2*L.d)+' mm 직사각형이어도 X 로 둠 (게인은 튜닝이 맞춤)');
  gp='② 출력 채널 (SERVOx_FUNCTION)';
  [['SERVO1_FUNCTION',4,'왼쪽 보조익 (4 = Aileron)'],['SERVO2_FUNCTION',4,'오른쪽 보조익 (방향이 반대면 SERVO2_REVERSED = 1)'],
   ['SERVO3_FUNCTION',70,'푸셔 ESC (70 = Throttle)'],['SERVO4_FUNCTION',19,'승강타 (19 = Elevator, 왼쪽 핀 안 서보)'],
   ['SERVO5_FUNCTION',33,'M1 앞오른쪽 리프트 (33 = Motor1)'],['SERVO6_FUNCTION',34,'M2 뒤왼쪽 리프트 (Motor2)'],
   ['SERVO7_FUNCTION',35,'M3 앞왼쪽 리프트 (Motor3)'],['SERVO8_FUNCTION',36,'M4 뒤오른쪽 리프트 (Motor4)'],
   ['SERVO9_FUNCTION',21,'왼쪽 방향타 (21 = Rudder)'],['SERVO10_FUNCTION',21,'오른쪽 방향타 (방향이 반대면 SERVO10_REVERSED = 1)']].forEach(r=>add(gp,r[0],r[1],'',r[2]));
  gp='③ 리프트 모터 출력';
  add(gp,'Q_M_PWM_TYPE',5,'','DShot300 (BLHeli_32·AM32 ESC). 일반 PWM ESC 면 0 으로 두고 ESC 캘리브레이션');
  add(gp,'Q_M_SPIN_ARM',0.10,'','시동 시 공회전 (모터 시험으로 확인)');
  add(gp,'Q_M_SPIN_MIN',0.15,'','비행 중 최저 (모든 모터가 확실히 도는 값 + 0.03)');
  add(gp,'Q_M_THST_EXPO',N.expo,'','프롭 '+L.inch+'" → 5"=0.50 · 10"=0.65 · 20"=0.75 사이 보간');
  add(gp,'Q_M_THST_HOVER',+N.thrHover.toFixed(2),'','호버 추력 '+nf(p.Thov,2)+' N ÷ 최대추력 '+nf(p.Tmax,2)+' N (모터 1개)');
  add(gp,'Q_M_HOVER_LEARN',2,'','호버 스로틀 학습 후 저장');
  add(gp,'Q_M_BAT_VOLT_MAX',+(N.cells*4.2).toFixed(1),'',N.cells+'S × 4.2 V (전압 보상)');
  add(gp,'Q_M_BAT_VOLT_MIN',+(N.cells*3.3).toFixed(1),'',N.cells+'S × 3.3 V');
  gp='④ 호버 자세 제어 시작값 (QAutotune 전)';
  add(gp,'INS_GYRO_FILTER',N.gyroF,'','프롭 '+L.inch+'": 289·D^−0.838 (Mission Planner 초기값 도우미 공식)');
  ['RLL','PIT'].forEach(ax=>{ add(gp,'Q_A_RAT_'+ax+'_P',N.rateP,'','0.25 × 10"/'+L.inch+'" (큰 프롭 = 낮게 시작)'); add(gp,'Q_A_RAT_'+ax+'_I',N.rateP,'','P 와 같게'); add(gp,'Q_A_RAT_'+ax+'_D',N.rateD,'','0.004 × 10"/'+L.inch+'"');
    add(gp,'Q_A_RAT_'+ax+'_FLTD',Math.round(N.gyroF/2),'','INS_GYRO_FILTER ÷ 2'); add(gp,'Q_A_RAT_'+ax+'_FLTT',Math.round(N.gyroF/2),'','INS_GYRO_FILTER ÷ 2'); });
  add(gp,'Q_A_RAT_YAW_P',0.25,'','요는 모터 반토크뿐 → 약함 (아래 “요가 약할 때” 참고)'); add(gp,'Q_A_RAT_YAW_I',0.025,'','P ÷ 10');
  add(gp,'Q_A_RAT_YAW_FLTE',2,'',''); add(gp,'Q_A_RAT_YAW_FLTT',Math.round(N.gyroF/2),'','');
  add(gp,'Q_A_ACCEL_R_MAX',N.accRP,'','도우미 공식 '+N.accRPfull+' 의 50 % (보수적 시작)'); add(gp,'Q_A_ACCEL_P_MAX',N.accRP,'','같음');
  add(gp,'Q_A_ACCEL_Y_MAX',N.accY,'','공식값의 25 %');
  add(gp,'Q_ANGLE_MAX',2500,'','호버 최대 기울기 25° (첫 비행)');
  add(gp,'Q_AUTOTUNE_AXES',7,'','롤+피치+요'); add(gp,'Q_AUTOTUNE_AGGR',0.1,'','기본');
  gp='⑤ 진동 필터 (하모닉 노치)';
  add(gp,'INS_HNTCH_ENABLE',1,'','켠 뒤 재부팅'); add(gp,'INS_HNTCH_MODE',1,'','스로틀 기준 (ESC 텔레메트리가 있으면 3)');
  add(gp,'INS_HNTCH_FREQ',Math.round(N.fHov),'','호버 회전수 '+nf(N.rpmHov)+' rpm ÷ 60 (로그 FFT 로 확인 후 수정)');
  add(gp,'INS_HNTCH_BW',Math.round(N.fHov/2),'','FREQ ÷ 2'); add(gp,'INS_HNTCH_REF',+N.thrHover.toFixed(2),'','= Q_M_THST_HOVER');
  add(gp,'INS_HNTCH_HMNCS',3,'','1·2차 고조파'); add(gp,'INS_HNTCH_ATT',40,'','');
  add(gp,'INS_LOG_BAT_MASK',1,'','첫 호버에서 FFT 용 IMU 기록 (튜닝 후 0)');
  gp='⑥ 대기속도·천이';
  add(gp,'ARSPD_TYPE','센서','','MS4525=1, MS5525=3, SDP3X=6, DLVR=9 … 사용하는 센서 번호');
  add(gp,'ARSPD_USE',1,'','');
  add(gp,'AIRSPEED_MIN',N.vMin,'ARSPD_FBW_MIN','1.3 × Vs '+nf(N.Vs,2)+' = '+nf(1.3*N.Vs,1)+' → 올림');
  add(gp,'AIRSPEED_MAX',N.vMax,'ARSPD_FBW_MAX','min(1.45 × 순항 '+N.Vcr+', 0.85 × 설계 급강하 '+G.spar.VD+') m/s');
  add(gp,'AIRSPEED_CRUISE',N.vTrim,'TRIM_ARSPD_CM = '+Math.round(N.vTrim*100),'설계 순항속도 1.7·Vs (단위: 옛 이름은 cm/s)');
  add(gp,'AIRSPEED_STALL',+N.Vs.toFixed(1),'(4.5 이전엔 없음)','설계 실속속도 (VTOL 무게)');
  add(gp,'Q_ASSIST_SPEED',N.vAssist,'','이 속도 아래로 떨어지면 리프트 모터가 도와줌 (Vs×1.05 ~ MIN−1)');
  add(gp,'Q_ASSIST_ANGLE',30,'','자세가 30° 넘게 틀어지면 도움');
  add(gp,'Q_ASSIST_ALT',15,'','고도 15 m 아래면 도움');
  add(gp,'Q_TRANSITION_MS',N.transMs,'','MIN 속도 도달 후 리프트 모터를 줄이는 시간');
  add(gp,'Q_TRAN_PIT_MAX',3,'','천이 중 기수 숙임 제한 (°)');
  add(gp,'Q_TRANS_DECEL',N.decel,'','역천이 감속 m/s² → 순항에서 정지까지 '+nf(N.dDec)+' m');
  add(gp,'Q_TRANS_FAIL',N.transFail,'','추정 가속시간 '+(N.transOK?nf(N.tAcc,1):'?')+' s × 2 + 5 → 넘으면 천이 실패 처리');
  add(gp,'Q_TRANS_FAIL_ACT',0,'','실패 시 QLAND');
  gp='⑦ 고정익 비행';
  add(gp,'ROLL_LIMIT_DEG',45,'LIM_ROLL_CD = 4500','');
  add(gp,'PTCH_LIM_MAX_DEG',20,'LIM_PITCH_MAX = 2000',''); add(gp,'PTCH_LIM_MIN_DEG',-25,'LIM_PITCH_MIN = −2500','');
  add(gp,'PTCH_TRIM_DEG',N.pitchTrim,'TRIM_PITCH_CD = '+Math.round(N.pitchTrim*100),'순항 시 동체 기준선 받음각 '+nf(A.alphaF,2)+'° (수평 보정을 동체 기준선으로 했을 때)');
  add(gp,'TRIM_THROTTLE',N.trimThr,'','순항 전력 '+nf(p.Pcr)+' W / 푸셔 최대 '+nf(p.PpE)+' W 로 추정 → 로그 CTUN.ThO 로 수정');
  add(gp,'THR_MAX',100,'',''); add(gp,'STALL_PREVENTION',1,'','');
  add(gp,'WP_LOITER_RAD',N.loiterR,'','30° 경사 선회 반경 '+nf(N.r30)+' m × 1.5');
  add(gp,'RTL_RADIUS',0,'','= WP_LOITER_RAD 사용');
  add(gp,'RTL_ALTITUDE',60,'ALT_HOLD_RTL = 6000','m (옛 이름은 cm)');
  add(gp,'AUTOTUNE_LEVEL',6,'','고정익 AUTOTUNE 기본');
  gp='⑧ 복귀·착륙';
  add(gp,'Q_RTL_MODE',1,'','RTL 로 집 위에 오면 QRTL (VTOL 착륙)');
  add(gp,'Q_RTL_ALT',25,'','m'); add(gp,'Q_LAND_SPEED',50,'','cm/s 마지막 하강'); add(gp,'Q_LAND_FINAL_ALT',6,'','m');
  add(gp,'Q_WP_SPEED',500,'','cm/s VTOL 수평 이동');
  gp='⑨ 배터리·안전장치';
  add(gp,'BATT_MONITOR',4,'','전압+전류 (전원모듈)');
  add(gp,'BATT_CAPACITY',N.mAh,'',N.cells+'S '+N.mAh+' mAh (설계 배터리)');
  add(gp,'BATT_ARM_VOLT',N.vArm,'',N.cells+' × 3.8 V 미만이면 시동 금지');
  add(gp,'BATT_LOW_VOLT',N.vLow,'',N.cells+' × 3.5 V (부하 중)'); add(gp,'BATT_CRT_VOLT',N.vCrt,'',N.cells+' × 3.35 V');
  add(gp,'BATT_FS_VOLTSRC',1,'','전압강하 보정 전압 사용');
  add(gp,'BATT_LOW_MAH',N.lowMah,'','20 % + 호버 1.5분 + 순항 2분 ('+nf(N.mAhPerMinHov)+' / '+nf(N.mAhPerMinCr)+' mAh/분)'+(N.batSmall?' — 45 % 로 제한됨 (배터리 작음)':''));
  add(gp,'BATT_CRT_MAH',N.crtMah,'','10 % + 호버 1분');
  add(gp,'BATT_FS_LOW_ACT',1,'','RTL (집으로 와서 VTOL 착륙)'); add(gp,'BATT_FS_CRT_ACT',4,'','QLAND (그 자리 VTOL 착륙)');
  add(gp,'THR_FAILSAFE',1,'',''); add(gp,'THR_FS_VALUE',950,'','수신기 실패 시 스로틀 PWM 이 이 아래로 떨어지게 수신기 설정');
  add(gp,'FS_SHORT_ACTN',0,'',''); add(gp,'FS_LONG_ACTN',1,'','RTL'); add(gp,'FS_LONG_TIMEOUT',5,'','s');
  add(gp,'FENCE_ENABLE',1,'',''); add(gp,'FENCE_TYPE',3,'','최대고도 + 원'); add(gp,'FENCE_ALT_MAX',120,'','m (국내 150 m 제한보다 낮게)');
  add(gp,'FENCE_RADIUS',Math.max(300,up(3*N.fieldLen,50)),'','m (시험장 길이의 3배 이상)'); add(gp,'FENCE_ACTION',1,'','RTL');
  gp='⑩ 비행 모드 (6단 스위치, 채널 8)';
  [['FLTMODE_CH',8,''],['FLTMODE1',17,'QSTABILIZE'],['FLTMODE2',18,'QHOVER'],['FLTMODE3',19,'QLOITER'],['FLTMODE4',5,'FBWA (천이 시작)'],['FLTMODE5',22,'QAUTOTUNE → 고정익 튜닝 땐 8 (AUTOTUNE)'],['FLTMODE6',11,'RTL']].forEach(r=>add(gp,r[0],r[1],'',r[2]));
  return rows;
}

/* ---------------------------------------------------------------------
   3. 그림
   --------------------------------------------------------------------- */
/* 3-1 출력 배치도 (위에서, 기수 위쪽) */
const v0pad=W=>0.045*(W.b+140);
function drawLayout(G,N){
  const W=G.wing,Fu=G.fus,T=G.tail,B=G.boom,L=G.lift,P=G.push,A=G.aero,p=G.parts,cp=Fu.comp;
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
  v.note(-fw,xm,-170,-30,'비행 제어기 FC (화살표 = 기수 방향)');
  v.circ(0,cp.gps.x,14,'node'); v.note(-14,cp.gps.x,-150,22,'GPS·나침반 마스트 (높이 '+cp.gps.h+')');
  v.line(0,-50,0,4,'gear'); v.note(0,-45,-50,-48,'피토관 (코 앞 50)');
  // 푸셔
  v.line(-P.R,P.x,P.R,P.x,'propl'); v.rect(-P.motorD/2,Fu.L,P.motorD/2,Fu.L+Fu.mount.gMot*0.8,'motor');
  v.note(P.R*0.75,P.x,90,40,'SERVO3 푸셔 '+P.inch+'" (70 Throttle)');
  v.dimH(-W.yb,L.xr,W.yb,L.xr,L.xr,'좌우 모터 '+(2*W.yb));
  // 리프트 모터: M1 앞오 CCW, M2 뒤왼 CCW, M3 앞왼 CW, M4 뒤오 CW
  const mot=[{m:1,y:W.yb,x:L.xf,ccw:true,t:'A',o:5},{m:2,y:-W.yb,x:L.xr,ccw:true,t:'C',o:6},{m:3,y:-W.yb,x:L.xf,ccw:false,t:'D',o:7},{m:4,y:W.yb,x:L.xr,ccw:false,t:'B',o:8}];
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
    v.add(`<text class="lbl" x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" text-anchor="middle" style="font-weight:700;fill:${col};paint-order:stroke;stroke:#fff;stroke-width:4px;stroke-linejoin:round">${q.ccw?'반시계 CCW':'시계 CW'}</text><text class="lbls" x="${lx.toFixed(1)}" y="${(ly+16).toFixed(1)}" text-anchor="middle" style="paint-order:stroke;stroke:#fff;stroke-width:4px;stroke-linejoin:round">SERVO${q.o} · 모터시험 ${q.t}</text>`);
  }
  // 서보
  const sv=(y,x,t,dx,dy)=>{v.rect(y-12,x-8,y+12,x+8,'esc'); v.note(y+(dx>0?12:-12),x,dx,dy,t);};
  const xSvA=W.xLE+0.45*W.chord(W.ail.ym), xSvT=T.xFinLE+0.35*T.cfr;
  sv(-W.ail.ym,xSvA,'SERVO1 왼 보조익',-40,60); sv(W.ail.ym,xSvA,'SERVO2 오른 보조익',40,60);
  sv(-W.yb,xSvT-18,'SERVO4 승강타 (왼 핀)',-70,4); sv(-W.yb,xSvT+18,'SERVO9 왼 방향타',-70,34); sv(W.yb,xSvT,'SERVO10 오른 방향타',60,0);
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
  const h=N.tether.h*1000;                 // 호버 높이 mm (기어 바닥 기준)
  const lift=h;                            // 기체를 h 만큼 올린 상태로 그림
  const zGround=gr.zG, u0=Math.min(L.xf-L.R,0)-120, u1=Math.max(B.x1,L.xr+L.R)+120;
  const v=new V({u0,u1,v0:zGround-110,v1:G.zTop+lift+60,W:900,pad:{l:20,r:20,t:50,b:20},title:'테더 호버 — 옆에서 (줄 길이로 최대 높이 제한)'});
  v.line(u0+10,zGround,u1-10,zGround,'ground');
  sideBody(v,G,{tr:q=>[q[0],q[1]+lift]});
  const lenLine=Math.round(Math.hypot(0,(B.z+lift)-zGround));
  for(const [xm,lab] of[[L.xf,'앞'],[L.xr,'뒤']]){
    const xa=xm, za=B.z+lift;
    v.line(xa,za,xa,zGround+8,'lead');
    v.add(`<line x1="${v.X(xa).toFixed(1)}" y1="${v.Y(za).toFixed(1)}" x2="${v.X(xa).toFixed(1)}" y2="${v.Y(zGround).toFixed(1)}" stroke="#b91c1c" stroke-width="2.4"/>`);
    v.rect(xa-55,zGround,xa+55,zGround-60,'box'); v.txt(xa,zGround-30,'추 ≥ '+N.tether.anchorKg+' kg',{c:'lbls'});
    v.note(xa,(za+zGround)/2,40,0,lab+' 붐 끝 줄 (양쪽 2개씩)');
  }
  v.dimV(L.xr+L.R+40,zGround,L.xr+L.R+40,gr.zG+lift,L.xr+L.R+70,'최대 '+nf(h)+' mm');
  v.txt((u0+u1)/2,zGround-88,'줄: 파단강도 ≥ '+N.tether.line+' N (모터 1개 최대추력 '+nf(G.parts.Tmax,1)+' N × 3) · 길이 = 붐 높이 + '+nf(h)+' mm (팽팽할 때 기어 바닥이 '+nf(h)+' mm)',{c:'lbls'});
  return v.svg();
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
    const vs=P.Vs*Math.sqrt(m/1000/P.mIn); out('vs','실속 '+f(vs,2)+' m/s → AIRSPEED_MIN '+Math.ceil(1.3*vs)+' · Q_ASSIST_SPEED '+Math.min(Math.ceil(1.3*vs)-1,Math.max(Math.ceil(1.05*vs),Math.ceil(1.3*vs)-2)));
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
    if(h>0){ const tw=1/h, Tm=m*9.81/(4*h); out('tw','추력/무게 '+f(tw,2)+' · 모터 1개 최대추력 ≈ '+f(Tm,1)+' N (설계 '+f(P.Tmax,1)+') '+badge(tw>=1.7?'g':(tw>=1.5?'a':'r'),tw>=1.7?'GO':(tw>=1.5?'주의: 천이·바람 제한':'NO-GO'))); } else out('tw','—');
    if(vs>0){ const mn=Math.ceil(1.3*vs); out('vs2','AIRSPEED_MIN '+mn+' · Q_ASSIST_SPEED '+Math.min(mn-1,Math.max(Math.ceil(1.05*vs),mn-2))+' · AIRSPEED_STALL '+f(vs,1)+' (설계 Vs '+f(P.Vs,2)+', '+(vs/P.Vs-1>=0?'+':'')+f((vs/P.Vs-1)*100)+' %)'); } else out('vs2','—');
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
<p class="note">ArduPilot Plane 4.5 이상 (QuadPlane) 기준. 아래 값은 모두 이 설계(날개폭 ${W.b} mm, VTOL 무게 ${I.mVtol} kg)에서 계산했습니다. 시작값이므로 실측 보정(6단계)과 튜닝 뒤 바뀝니다. 파라미터 이름이 Mission Planner 에 없으면 표의 “옛 이름”을 쓰세요 (4.4 이하).</p>`;
  h+=`<div class="cards">`+
    card('실속속도 Vs',nf(N.Vs,2)+' m/s','VTOL 무게 '+I.mVtol+' kg')+
    card('AIRSPEED_MIN / MAX',N.vMin+' / '+N.vMax+' m/s','순항 AIRSPEED_CRUISE '+N.vTrim)+
    card('Q_ASSIST_SPEED',N.vAssist+' m/s','이 아래면 리프트 모터 개입')+
    card('호버 스로틀 (추력)',nf(N.thrHover,2),'추력/무게 '+nf(1/N.thrHover,2)+' · 최악 CG '+nf(p.headroomWorst,2),p.headroomWorst>=1.7?'g':'a')+
    card('천이 가속',N.transOK?nf(N.tAcc,1)+' s · '+nf(N.dAcc)+' m':'도달 불가','0 → '+N.vMin+' m/s (추정)',N.transOK?'g':'r')+
    card('역천이 거리',nf(N.dDec)+' m',nf(N.tDec,1)+' s (감속 '+N.decel+' m/s²)')+
    card('배터리',N.cells+'S '+N.mAh+' mAh','LOW '+N.vLow+' V / '+N.lowMah+' mAh')+
    card('호버만 / 순항만',nf(N.tHovOnly,1)+' / '+nf(N.tCrOnly,1)+' 분','LOW 경고까지 (추정)')+
    card('하모닉 노치',Math.round(N.fHov)+' Hz','호버 '+nf(N.rpmHov)+' rpm')+
    card('시험장 직선',N.fieldLen+' m','첫 천이 비행 필요 길이',N.fieldLen<=250?'g':'a')+
  `</div>`;
  if(!N.transOK) h+=`<p class="note" style="color:#b91c1c"><b>경고:</b> 푸셔 정추력 ${nf(p.Tp,1)} N 으로는 AIRSPEED_MIN ${N.vMin} m/s 까지 가속하지 못한다고 추정됩니다 (최고 ${nf(N.vReach,1)} m/s). 푸셔 프롭 피치를 올리거나 모터 Kv/셀 수를 바꾸세요.</p>`;
  if(N.batSmall) h+=`<p class="note" style="color:#b45309"><b>주의:</b> 착륙 예비 전력이 배터리 용량의 45 % 를 넘어서 BATT_LOW_MAH 를 45 % 로 제한했습니다. 배터리 용량을 키우거나 호버 시간을 줄이세요.</p>`;

  // 5-1 배치도
  h+=`<h3>5-1. 출력 채널 · 모터 번호 · 회전 방향</h3>
<p class="note">ArduPilot 쿼드 X 배치: <b>M1 앞오른쪽 반시계</b>, M2 뒤왼쪽 반시계, M3 앞왼쪽 시계, M4 뒤오른쪽 시계. Mission Planner “모터 시험”의 A·B·C·D 는 앞오른쪽부터 시계 방향(A=M1, B=M4, C=M2, D=M3)입니다. FC 위치 기준 모터 좌표: 앞뒤 ±${L.d} mm, 좌우 ±${W.yb} mm.</p>`;
  h+=drawLayout(G,N);
  h+=`<div class="legend"><span><i style="background:#7c3aed"></i>반시계 (CCW) 모터</span><span><i style="background:#0e7490"></i>시계 (CW) 모터</span><span><i style="background:#fee2e2"></i>서보</span><span><i style="background:#fef9c3"></i>FC</span><span><i style="background:#dcfce7"></i>배터리</span></div>`;
  h+=`<div class="tw"><table><tr><th>출력</th><th class="l">연결</th><th>FUNCTION</th><th>위치 x / y (mm)</th><th class="l">메모</th></tr>`+
    [['SERVO1','왼쪽 보조익 서보','4',nf(W.xLE+0.45*W.chord(W.ail.ym))+' / −'+nf(W.ail.ym),'서보선 연장 ≈ '+nf(W.ail.ym+200)+' mm'],
     ['SERVO2','오른쪽 보조익 서보','4',nf(W.xLE+0.45*W.chord(W.ail.ym))+' / +'+nf(W.ail.ym),'방향 반대면 REVERSED'],
     ['SERVO3','푸셔 ESC','70',nf(Fu.L)+' / 0',P.inch+'" 프롭, ESC '+p.escPush+' A'],
     ['SERVO4','승강타 서보 (왼 핀)','19',nf(T.xFinLE+0.35*T.cfr)+' / −'+W.yb,'붐 안 연장선 ≈ '+nf(T.xFinLE-Fu.comp.fc.x1+300)+' mm'],
     ['SERVO5','M1 앞오른쪽 ESC','33',L.xf+' / +'+W.yb,'반시계'],['SERVO6','M2 뒤왼쪽 ESC','34',L.xr+' / −'+W.yb,'반시계'],
     ['SERVO7','M3 앞왼쪽 ESC','35',L.xf+' / −'+W.yb,'시계'],['SERVO8','M4 뒤오른쪽 ESC','36',L.xr+' / +'+W.yb,'시계'],
     ['SERVO9','왼쪽 방향타 서보','21',nf(T.xFinLE+0.35*T.cfr)+' / −'+W.yb,''],['SERVO10','오른쪽 방향타 서보','21',nf(T.xFinLE+0.35*T.cfr)+' / +'+W.yb,'방향 반대면 REVERSED']
    ].map(r=>`<tr><td>${r[0]}</td><td class="l">${r[1]}</td><td>${r[2]}</td><td>${r[3]}</td><td class="l">${r[4]}</td></tr>`).join('')+`</table></div>`;
  h+=`<p class="note">리프트 모터 4개(SERVO5~8)는 FC 의 같은 타이머 그룹에 두세요 (DShot 은 그룹 단위). 비행 제어기 보드 설명서의 출력 그룹표를 확인하고, 그룹이 다르면 서보(50 Hz)와 모터가 같은 그룹에 섞이지 않게 번호를 바꿉니다.</p>`;

  // 5-2 파라미터
  h+=`<h3>5-2. 파라미터 표 (설계에서 계산한 값)</h3>`;
  let lastG='';
  h+=`<div class="tw"><table class="fl-param"><tr><th class="l">파라미터 (4.5+)</th><th>값</th><th class="l">옛 이름 (4.4 이하)</th><th class="l">근거 · 계산</th></tr>`+
    rows.map(r=>{ let s=''; if(r.g!==lastG){ s+=`<tr><th class="l" colspan="4" style="background:#e0e7ff">${r.g}</th></tr>`; lastG=r.g; }
      return s+`<tr><td>${r.n}</td><td class="v">${r.v}</td><td class="l">${r.old}</td><td class="l">${ex(r.why)}</td></tr>`; }).join('')+`</table></div>`;
  const fileTxt='# QuadPlane 시작 파라미터 — 날개폭 '+W.b+' mm, VTOL '+I.mVtol+' kg (설계도 자동 생성)\n# 먼저 Q_ENABLE,1 → 재부팅 → 이 파일 불러오기. ARSPD_TYPE 은 센서에 맞게 직접.\n'+
    rows.filter(r=>typeof r.v==='number').map(r=>r.n+','+r.v).join('\n')+'\n';
  h+=`<p><a class="mono" download="quadplane_b${W.b}.param" href="data:text/plain;charset=utf-8,${encodeURIComponent(fileTxt)}">⬇ quadplane_b${W.b}.param 내려받기</a> (Mission Planner → 전체 파라미터 목록 → “파일에서 불러오기”)</p>`;
  h+=`<details><summary>파라미터 파일 내용 보기</summary><pre class="fl-file">${ex(fileTxt)}</pre></details>`;

  // 5-3 속도 띠·천이
  h+=`<h3>5-3. 속도 설정과 천이 (계산 결과)</h3>`;
  h+=drawSpeeds(G,N);
  h+=`<p class="cap">천이 추정: 푸셔 추력 T(V) = ${nf(p.Tp,1)} N × (1 − (V/${nf(N.Vpitch,1)})²), 항력 ≈ 무게 × (0.02 + (V/${N.Vcr})²/${p.o.LD}). 리프트 모터가 무게를 받치는 동안 가속 → AIRSPEED_MIN 도달 후 ${N.transMs/1000} s 동안 리프트 모터를 줄입니다. 가속이 느리면 천이 중 리프트 모터가 오래 돌아 배터리를 많이 씁니다.</p>`;
  h+=drawField(G,N);

  // 5-4 보정 절차
  h+=`<h3>5-4. 보정(캘리브레이션) 순서 — 프롭 떼고</h3><ol class="steps">
<li><b>펌웨어</b>: Mission Planner → 펌웨어 설치 → <b>ArduPlane</b> (보드 이름 확인). <code>Q_ENABLE = 1</code> → 재부팅 → 파라미터 새로고침 → 위 .param 파일 불러오기 → 재부팅.</li>
<li><b>FC 방향</b>: FC 화살표가 기수 쪽이면 <code>AHRS_ORIENTATION = 0</code>. 다르게 붙였으면 맞는 값 선택. FC 는 x ${Fu.comp.fc.x1}~${Fu.comp.fc.x2} (CG ${A.xCG} 가까이), 진동 흡수 패드 위.</li>
<li><b>수평 기준</b>: 날개를 떼고 동체 윗면 평평한 부분(x ${Fu.xSad0}~${Fu.st[8].x}, z = ${Fu.zSad})에 수평계를 올려 0.0° 가 되게 받침 → <b>가속도계 보정 (6면)</b> → <b>수평 보정(Calibrate Level)</b>. 날개를 붙인 상태라면 뿌리 시위선이 ${W.inc0}° 기수 들림이어야 합니다 (뿌리 LE 가 TE 보다 ${nf(W.cr*Math.sin(W.inc0*Math.PI/180),1)} mm 낮음).</li>
<li><b>나침반</b>: GPS 마스트(높이 ${Fu.comp.gps.h} mm) 위의 외부 나침반만 사용 (<code>COMPASS_USE2/3 = 0</code> 내부 끄기) → 나침반 보정(돌리기) → 프롭 단 뒤 지상에서 <b>CompassMot</b>(리프트 전류 최대 ${nf(4*p.Ilift)} A)로 간섭 확인, 30 % 미만이면 통과.</li>
<li><b>조종기</b>: 무선 보정 (모든 채널 끝까지). 채널 8 에 6단 모드 스위치 (FLTMODE1~6 표). 시동은 스위치(<code>RCx_OPTION = 153</code> 시동/정지)로 두면 안전.</li>
<li><b>수신기 실패 시험</b>: 조종기를 끄고 HUD 에 “Failsafe” 와 RC3 &lt; ${950} 확인.</li>
<li><b>전원 모듈</b>: 멀티미터로 배터리 전압을 재서 <code>BATT_VOLT_MULT</code> 수정. 전류는 호버 시험 뒤 충전량(mAh)과 로그 소모량을 비교해 <code>BATT_AMP_PERVLT</code> 수정 (차이 ≤ 5 %).</li>
<li><b>ESC</b>: DShot 이면 BLHeli/AM32 설정기에서 회전 방향을 맞춤. 일반 PWM 이면 <code>Q_ESC_CAL = 1</code> 로 ESC 캘리브레이션.</li>
<li><b>모터 시험</b> (프롭 없이, Mission Planner → 설정 → 모터 시험): A(M1 앞오른쪽) → B(M4 뒤오른쪽) → C(M2 뒤왼쪽) → D(M3 앞왼쪽) 순서로 도는지, 회전 방향이 그림과 같은지 확인. 5 % 씩 올려 모든 모터가 확실히 도는 값 + 0.03 → <code>Q_M_SPIN_MIN</code>.</li>
<li><b>서보</b>: 조종면을 지그로 중립에 고정 → 혼 각도 맞춤 → <code>SERVOx_TRIM</code> 으로 미세 조정 → 아래 각도표대로 <code>SERVOx_MIN/MAX</code> 제한.</li>
<li><b>대기속도</b>: 피토 구멍을 손으로 덮고 켜서 0 점 보정 (켤 때마다 자동). 입으로 살짝 불어 값이 오르는지, 호스가 반대로 꽂혔는지 확인. 비행 중 <code>ARSPD_AUTOCAL = 1</code> (T6 단계 후 0).</li>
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
    '모터 손으로 돌려 걸림·베어링 소리 없음, 마운트 볼트 4개 나사고정제','붐 클램프·노드블록 볼트, 날개 고정 볼트 '+Fu.bolts.length+'개, 꼬리 조인트 확인',
    '조종면 방향·각도 (FBWA 손 기울이기 시험)','GPS 위성 ≥ 12, HDOP < 1.0, EKF 초록, 홈 위치 설정됨','대기속도 0 점 (바람 막고) · 바람 속에서 값이 바람 세기와 비슷',
    '나침반 방향이 실제와 ±10° 이내 (지도 기체 화살표)','모드 스위치: QSTABILIZE / QHOVER / QLOITER / FBWA / RTL 표시 확인',
    'RC 실패 → QLAND/RTL 동작 설정 확인, 지오펜스 켜짐','풍속 < '+nf(0.5*N.Vs,0)+' m/s (실속속도의 절반) · 돌풍 적음','사람·차와 30 m 이상, 조종자·관측자 2명, 소화기/LiPo 백',
    '드론원스톱 비행 승인·공역 확인 (최대이륙중량·장소에 따라)','로그 기록 켜짐 (LOG_DISARMED = 0, 마이크로SD 여유)'];
  h+=`<h3>5-5. 비행 전 점검표 (매 비행)</h3><ul class="fl-chk">${chk.map(c=>`<li>${ex(c)}</li>`).join('')}</ul>`;

  // 5-6 시험 계획
  const steps=[
    {id:'T0',t:'벤치 시험 (프롭 없음)',m:'—',d:['5-4 보정 순서 1~11 모두 완료','시동 → 스로틀 올려 4개 모터 같은 소리, 정지 → 재시동 10회 문제 없음','배터리 연결 상태 10분 방치: FC·ESC 온도, 전압 표시 정상','RC 끄기 → failsafe, 지오펜스·배터리 경고 메시지 확인'],
     go:['모터 순서·방향·서보 방향 모두 맞음','PreArm 오류 없음 (필요한 경고만)','ESC·전원선 온도 손으로 따뜻한 정도 이하'],ng:['모터 하나라도 순서/방향 틀림','PreArm 원인 모름','배선 냄새·열']},
    {id:'T1',t:'CG · 조종면 · 추력 점검 (프롭 장착, 지상 고정)',m:'QSTABILIZE',d:['6단계 저울 2개로 CG·총무게 측정 → 계산기에 입력','FBWA 손 기울이기 시험 (5-4 표)','기체를 바닥에 묶거나 (추 '+N.tether.anchorKg+' kg ×4) 붐 위에 사람 손 없이 고정','QSTABILIZE 로 스로틀 50 %까지 3초씩 → 진동·소리 확인'],
     go:['CG '+nf(N.cgLo)+'~'+nf(N.cgHi)+' 안, 정적 여유 10~22 %','모든 모터 부드럽게 회전, 붐 떨림 눈에 안 보임','총무게 ≤ 입력 '+I.mVtol+' kg × 1.05'],ng:['CG 범위 밖 (배터리로 못 맞춤)','붐·마운트가 눈에 보이게 떨림 (붐 고유진동수 '+nf(B.fn)+' Hz 와 겹침?)','총무게 > 입력 × 1.15 (추력 여유 재검토)']},
    {id:'T2',t:'테더 호버 (줄 묶고 0.5 m)',m:'QSTABILIZE → QHOVER',d:['아래 그림처럼 붐 끝 4곳에 줄 (최대 높이 '+nf(N.tether.h*1000)+' mm)','QSTABILIZE 로 천천히 이륙, 줄이 늘어지는 높이에서 20~30초','롤·피치·요 작은 입력 → 반응 확인, 착륙','배터리 '+nf(Math.min(3,0.3*N.tHovOnly),1)+' 분 이하 사용 → 로그 확인 (VIBE, RATE, CTUN.ThO, BAT)'],
     go:['스스로 흔들림(진동하는 소리·흔들) 없음','로그 VIBE X/Y/Z < 30 m/s², 클리핑 0','호버 스로틀 (Q_M_THST_HOVER 학습값) ≤ '+nf(N.hovThrMax,2)+' (설계 '+nf(N.thrHover,2)+')','요 입력에 따라 돌고, 놓으면 멈춤'],ng:['롤/피치 진동 → Q_A_RAT_*_P·D 를 30 % 낮추고 다시','VIBE > 60 또는 클리핑 → FC 마운트·프롭 밸런스','호버 스로틀 > 0.65 → 추력 부족 (6단계 표)','요가 한쪽으로 계속 돔 → 모터 수직 확인']},
    {id:'T3',t:'자유 호버 + 튜닝 (QAutotune)',m:'QHOVER → QLOITER → QAUTOTUNE',d:['줄 없이 2~3 m 호버 1분, QHOVER 에서 고도 유지 확인','INS_LOG_BAT_MASK 로그로 FFT → 실제 주파수로 INS_HNTCH_FREQ 수정 (설계 '+Math.round(N.fHov)+' Hz)','QLOITER 위치 유지 확인 (GPS)','바람 약한 날 QAUTOTUNE: 롤 → 피치 → 요 각각 (배터리 1개당 축 1개), 끝나면 그 모드로 착륙·해제해서 저장','QRTL·QLAND 시험 (낮은 고도, Q_RTL_ALT '+25+' m)'],
     go:['QLOITER 에서 1 m 원 안에 유지','튜닝 후 Q_A_RAT_RLL_P 가 시작값(' +N.rateP+')의 0.5~3배 범위','바람 '+nf(0.4*N.Vs,0)+' m/s 에서 자세 흔들림 ±5° 이내'],ng:['튜닝 중 진동 → 즉시 QHOVER 로 돌리고 중단, AGGR 0.075','QLOITER 에서 원을 그림(토일렛볼) → 나침반 방향/간섭 재보정','배터리 경고 전압이 호버 2분 안에 뜸']},
    {id:'T4',t:'고정익 활공 점검',m:N.handOK?'MANUAL/FBWA 손던지기':'QHOVER 30 m → FBWA',d:N.handOK?['VTOL 무게 '+I.mVtol+' kg, 실속 '+nf(N.Vs,1)+' m/s → 숙련자 1명이 달리며 수평으로 던지기 가능','FBWA, 푸셔 70 %, Q_ASSIST_SPEED '+N.vAssist+' 켬 (실속 직전 리프트 모터가 받침)','직선 10초 → 스로틀 0 활공 → 기수 숙임/들림 확인 → 푸셔로 회복','반대로 VTOL 이륙 후 5-6 T5 방식으로 해도 됨']:
      ['실속 '+nf(N.Vs,1)+' m/s · '+I.mVtol+' kg → 손던지기는 위험 (생략)','대신 첫 천이(T5) 직후 높은 고도(50 m 이상)에서 스로틀 0 활공 점검','이때 Q_ASSIST_SPEED '+N.vAssist+' 가 실속 직전 리프트 모터로 받쳐 줌'],
     go:['스로틀 0 에서 기수가 천천히 숙여지며 속도 유지 (CG 정상)','FBWA 에서 손 놓고 직진','활공 중 대기속도가 '+N.vMin+'~'+N.vTrim+' m/s'],ng:['기수가 확 들리고 실속 → CG 뒤쪽: 배터리 앞으로','기수가 급히 숙여짐 → CG 앞쪽 또는 PTCH_TRIM 확인','한쪽으로 계속 돔 → 보조익 트림·날개 비틀림']},
    {id:'T5',t:'첫 천이 · 역천이',m:'QLOITER → FBWA → QHOVER',d:['맞바람 방향 직선 '+N.fieldLen+' m 확보 (위 시험장 그림)','QLOITER 로 30 m 까지 상승, 기수를 맞바람으로','FBWA 로 전환 → 스로틀 70~80 % (푸셔). 예상: '+(N.transOK?nf(N.tAcc,1)+' 초 / '+nf(N.dAcc)+' m 에서 '+N.vMin+' m/s':'도달 불가'),'고정익 직선 100 m → QHOVER 로 전환 → '+nf(N.dDec)+' m 안에 정지 → QLAND','로그: ARSP, CTUN.ThO, QTUN, 리프트 전류'],
     go:['천이 시간 ≤ '+(N.transOK?nf(2*N.tAcc,1):'—')+' s (추정 2배 이내), 고도 손실 < 5 m','천이 후 Q_ASSIST 가 직진 중 개입하지 않음','역천이에서 기수 크게 들리지 않음 (< 20°)'],ng:['Q_TRANS_FAIL ('+N.transFail+' s) 발동 → 푸셔 추력/피치 부족','천이 중 고도가 계속 떨어짐 → 리프트 모터 너무 일찍 줄어듦 (Q_TRANSITION_MS 늘림)','대기속도 값이 GPS 속도와 크게 다름 → 피토 위치/호스']},
    {id:'T6',t:'고정익 튜닝 · 실속 · 대기속도 보정',m:'FBWA → AUTOTUNE → FBWB/CRUISE',d:['ARSPD_AUTOCAL = 1 로 넓은 원 선회 5분 → ARSPD_RATIO 저장','AUTOTUNE 모드 (FLTMODE5 = 8)에서 큰 롤·피치 입력 반복 3~5분','높은 고도 (≥ 60 m)에서 천천히 감속 실속 시험 → 실측 Vs 기록 (6단계 계산기)','CRUISE 모드로 TRIM_THROTTLE 확인 (로그 CTUN.ThO 평균)'],
     go:['실측 Vs 가 설계 '+nf(N.Vs,1)+' m/s 의 ±15 %','AUTOTUNE 후 롤/피치 추종 지연 < 0.3 s','순항 스로틀 '+N.trimThr+' % ± 15'],ng:['실속 시 한쪽 날개 급히 떨어짐 → 끝 워시아웃('+W.incTip+'°) 확인, AIRSPEED_MIN 올림','순항 스로틀 > 85 % → 항력 큼/프롭 피치 작음']},
    {id:'T7',t:'자동 비행 · 안전장치 시험',m:'AUTO / RTL / QRTL',d:['VTOL_TAKEOFF → 웨이포인트 3~4개 → VTOL_LAND 미션','비행 중 RC 끄기 → RTL → 집 위 QRTL 착륙 확인','배터리 경고 시험: BATT_LOW_MAH 를 임시로 높여 RTL 발동 확인 후 되돌림'],
     go:['미션 경로 오차 < 10 m, 착륙 위치 오차 < 2 m','RC 끊김·배터리 경고에서 의도대로 동작'],ng:['RTL 이 집 반대로 감 → 나침반/EKF','QRTL 강하 중 흔들림 → 호버 튜닝 재확인']},
    {id:'T8',t:'체공 시간 시험',m:'AUTO (원 선회)',d:['호버 2분 + 순항 원 선회, 5분 단위로 늘림','매 비행 후 충전기에 들어간 mAh 기록 → 계산기에 입력','목표: 호버 2분 + 순항 '+nf(N.tMission,1)+' 분 (LOW 경고 전)'],
     go:['실측 순항 소모 '+nf(N.mAhPerMinCr)+' mAh/분 ± 20 %','착륙 후 셀 전압 ≥ 3.7 V (휴지), 모터·ESC < 60 °C'],ng:['소모가 설계의 1.2배 초과 → 항력·피치 점검, 예비량 늘림','배터리 부풀음·과열']}
  ];
  h+=`<h3>5-6. 단계별 시험 비행 계획 (GO / NO-GO)</h3>
<p class="note">각 단계는 GO 조건을 <b>모두</b> 만족해야 다음으로 갑니다. NO-GO 가 하나라도 나오면 원인을 고치고 같은 단계를 반복합니다. 한 번에 한 가지만 바꾸세요.</p>
<div class="fl-flow">${steps.map(s=>`<div><b>${s.id}</b>${ex(s.t)}</div>`).join('')}</div>`;
  steps.forEach(s=>{
    h+=`<div class="part"><h3>${s.id}. ${ex(s.t)} <span class="note" style="font-weight:400">— 모드: ${ex(s.m)}</span></h3><ol class="steps">${s.d.map(x=>`<li>${ex(x)}</li>`).join('')}</ol>
<div class="fl-gng"><div class="fl-go"><b>GO (다음 단계)</b><ul>${s.go.map(x=>`<li>${ex(x)}</li>`).join('')}</ul></div><div class="fl-ng"><b>NO-GO (멈추고 고치기)</b><ul>${s.ng.map(x=>`<li>${ex(x)}</li>`).join('')}</ul></div></div></div>`;
    if(s.id==='T2') h+=drawTether(G,N);
  });
  h+=`<h3>요(yaw)가 약할 때</h3><p class="note">쿼드플레인은 꼬리 방향타가 호버 때 효과가 없고, 큰 프롭(${L.inch}")은 반토크가 작아 요가 느립니다. QAutotune 뒤에도 요가 바람에 밀리면 리프트 모터 마운트를 <b>회전 방향 반대쪽으로 3° 기울이는</b> 심(shim)을 넣으세요 (반시계 모터 M1·M2 는 시계 방향 요를 만들도록). 모터 마운트 ${G.lift.motorD} mm 바닥에 ${nf(G.lift.motorD*Math.tan(3*Math.PI/180),1)} mm 쐐기.</p>`;

  /* ===================== 6단계 ===================== */
  h+=`<h2 style="margin-top:28px">6단계. 실측 보정 — 무게 · 무게중심 · 추력 맞추기</h2>
<p class="note">설계의 무게·CG·추력은 추정치(±20 %)입니다. 부품을 저울로 재고, 조립한 기체의 CG 를 측정하고, 첫 호버 로그로 실제 추력 여유를 확인해서 설계와 비교합니다. 아래 칸에 숫자를 넣으면 바로 계산됩니다 (입력값은 저장되지 않으니 결과를 적어 두세요).</p>`;

  // 6-1 부품 무게
  const itemsP=p.items.map(q=>({n:q.n,g:q.g,x:q.x,c:q.c}));
  const PP={items:itemsP,xCG:A.xCG,xBatMin:Math.round(p.xBatMin),xBatMax:Math.round(p.xBatMax),mIn:I.mVtol*1000};
  h+=`<h3>6-1. 부품 무게 재기</h3><ol class="steps">
<li>저울 2개 준비: <b>0.1 g 단위 (최대 500 g)</b> 주방/약저울 = 서보·출력물·볼트, <b>1 g 단위 (최대 5 kg 이상)</b> = 배터리·날개·조립품.</li>
<li>영점(TARE) → 같은 물건 3번 재서 평균. 선이 달린 부품은 선까지 저울 위에 올림.</li>
<li>출력물은 <b>출력 직후</b> 서포트 제거 후 무게 (LW-PLA 는 유량에 따라 ±30 % 달라짐) → 설계보다 15 % 넘게 무거우면 다음 출력 유량을 낮춤.</li>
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
  const PC={x1:S.x1,x2:S.x2,xCG:A.xCG,cgLo:Math.round(N.cgLo),cgHi:Math.round(N.cgHi),xNP:A.xNP,MAC:W.MAC,mIn:I.mVtol,mBat:Math.round(p.mBat),Vs:A.Vs_v,Tmax:p.Tmax,d:L.d};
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
<tr><td class="l">이 무게의 속도 설정</td><td class="l o" data-o="vs">—</td></tr><tr><td class="l">호버 추력 여유 (설계 모터 추력 ${nf(p.Tmax,1)} N 기준)</td><td class="l o" data-o="hov">—</td></tr><tr><td class="l">판정</td><td class="l o" data-o="go">—</td></tr></table></div></div>`;
  h+=`<p class="note">감도 (설계 무게 ${nf(N.mEst)} g 기준): 배터리 10 mm 이동 → CG ${nf(N.cgPer10Bat,1)} mm · 코(x ${N.xNose})에 10 g → CG ${nf(N.cgPer10gNose,1)} mm 앞으로 · 꼬리에 10 g → CG ${nf(N.cgPer10gTail,1)} mm 뒤로 · CG 10 mm = 정적 여유 ${nf(10/W.MAC*100,1)} %MAC.</p>`;

  // 6-3 수직 CG (선택)
  const PT={l:S.x2-S.x1,zG:Fu.gear.zG,zThr:P.z,dzOK:Math.round(0.1*Fu.H)};
  h+=`<h3>6-3. 수직 CG (선택) — 푸셔 추력선과 비교</h3>`;
  h+=drawTilt(G,N);
  h+=`<p class="note">뒤 저울 아래에 받침 h 를 넣어 기울이면 뒤 저울 값이 W2 → W2′ 로 줄어듭니다. 받침 접점 높이 기준 CG 높이 = l × (W2 − W2′) ÷ (W × tanθ). 추력선(z ${nf(P.z,1)})과 ${PT.dzOK} mm 넘게 차이 나면 스로틀을 바꿀 때 기수가 들리거나 숙여지므로, 푸셔 마운트에 ${'1~2'}° 하향/상향 심을 넣거나 TRIM 로 보정합니다. 설계 추정 z_CG = ${nf(p.zCG,1)}.</p>`;
  h+=`<div class="fl-calc" data-fc="tilt" data-p='${JSON.stringify(PT)}'>총무게 W <input class="fl-in" type="number" data-k="m" oninput="flightCalc(this)"> g · 수평 W2 <input class="fl-in" type="number" data-k="w2" oninput="flightCalc(this)"> g · 기울인 W2′ <input class="fl-in" type="number" data-k="w2t" oninput="flightCalc(this)"> g · 받침 h <input class="fl-in" type="number" data-k="h" placeholder="${Math.round((S.x2-S.x1)*Math.sin(8*Math.PI/180))}" oninput="flightCalc(this)"> mm<div class="o" data-o="z" style="margin-top:6px">—</div></div>`;

  // 6-4 비행 로그 → 보정
  const PL={Tmax:p.Tmax,mIn:I.mVtol,Vs:A.Vs_v,mAh:N.mAh,lowMah:N.lowMah,mAhCr:N.mAhPerMinCr};
  h+=`<h3>6-4. 시험 비행 결과로 보정 (T2·T6·T8 뒤)</h3>
<div class="fl-calc" data-fc="log" data-p='${JSON.stringify(PL)}'><div class="tw"><table>
<tr><td class="l">실측 총무게 (kg)</td><td><input class="fl-in" type="number" step="0.01" data-k="m" placeholder="${I.mVtol}" oninput="flightCalc(this)"></td><td class="l"></td></tr>
<tr><td class="l">학습된 Q_M_THST_HOVER (T2·T3 뒤 파라미터 값)</td><td><input class="fl-in" type="number" step="0.01" data-k="h" placeholder="${nf(N.thrHover,2)}" oninput="flightCalc(this)"></td><td class="l o" data-o="tw">—</td></tr>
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
    ['호버 스로틀 > '+nf(N.hovThrMax,2)+' (추력 여유 < 1.7)','무게 줄이기, 셀 수 확인 ('+N.cells+'S), 프롭 피치 +0.5"','프롭 지름은 기하 한계 ('+L.inch+'" 최대, 좌우 디스크 간격 '+nf(G.clr.diskLR)+' mm) → 모터 Kv 높이기 또는 셀 수 올리기'],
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
