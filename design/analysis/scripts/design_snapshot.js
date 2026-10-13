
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
const TUBE_STD=[[6,4],[8,6],[10,8],[12,10],[14,12],[16,14],[18,16],[20,18],[22,20],[25,23],[25,22],[28,25],[30,27],[32,29],[35,32],[40,36]];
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
/* rev3.6 (통합 담당 2026-10-09, 공력 담당 aero_report 9절 '실속'): 직사각형 날개 손계산 실속이 AVL 임계단면법보다 1.6 % 낮음 (9.05 kg 15.51 vs 15.76 m/s)
   → 기체 CLmax (min(입력 CLmax, Re 표)) × 0.970 (= (15.51/15.76)²). 시위 산정·Vs·천이 속도 1.3 Vs 모두 이 값 */
const CL3D_AVL=0.970;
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
const MAT={ /* rho = 출력물 밀도 g/cm³, gph = 대략 출력속도 g/h.  REQUIREMENTS: 출력물은 전부 일반 PLA(1.24) — LW 는 비교용으로만 남김(무게 계산에 안 씀) */
  LW  :{n:'LW-PLA (발포)',  rho:0.60,gph:12,set:'노즐 0.4 · 230~245 °C · 유량 50~58 % (출력한 벽 두께를 캘리퍼로 재서 목표 두께에 맞춤) · 베드 55 °C · 팬 0~30 % · 리트랙션 0.5~1 mm + 와이프 · 레이어 0.25 · 벽 속도 40~60 mm/s'},
  PLA :{n:'PLA (일반)',     rho:1.24,gph:25,set:'외피: 노즐 0.4 · 210 °C · 단일벽 0.42~0.45 mm(모델링 리브) · 채움 0 % · 레이어 0.2 / 블록·보스: 벽 3 · 채움 20 % 자이로이드 + 보스 모디파이어(벽 3, 100 %)'},
  PETG:{n:'PETG',          rho:1.27,gph:22,set:'240 °C · 베드 80 °C · 벽 4 · 상하 5층 · 채움 40 % 자이로이드 · 팬 30 %'},
  ASA :{n:'ASA',           rho:1.07,gph:20,set:'255 °C · 베드 100 °C · 밀폐 챔버 · 팬 0~20 % · 벽 4 · 채움 40 %'},
  PCF :{n:'PETG-CF',       rho:1.30,gph:18,set:'250 °C · 경화강 노즐 0.4/0.6 · 벽 5 · 상하 6층 · 채움 50 % 자이로이드'},
  PACF:{n:'PA-CF (PAHT-CF)',rho:1.20,gph:15,set:'280~300 °C · 경화강 노즐 · 밀폐 · 출력 전 80 °C 8 h 건조 · 벽 5 · 채움 50 %'}
};
/* ---------- 리프트 모터 프리셋 (사용자 보유 T-MOTOR MN501-S KV360 × 4, 상품번호 QQ23356 — CHANGE_REQUESTS "사용자 정정 2", DECISIONS 2026-10-04) ----------
   출처 · 확인 상태 (근거 문서: design/research/rev3_prep/mn501s_max_weight.md 본문 + "검증" 장)
   - 공식 사양: 175 g(케이블 포함), Ø55.6 × 33.9 mm, 45 mΩ, 피크 40 A / 180 s, 최대 1000 W / 180 s, 6S 전용, 권장 프롭 17~18",
     권장 ESC T-MOTOR AIR 40A — https://store.tmotor.com/product/mn501-s-kv360-motor-navigator-type.html
     AIR 40A 무게 26 g (rev3.4b, 옛 추정 0.5·A+8 = 28 g) — https://uk.robotshop.com/products/t-motor-40a-air-multirotor-esc
   - 공식 시험표 (약 24 V, 100 %): P17x5.8 3837 g · 31.46 A · 6732 rpm / P18x6.1 4644 g · 38.43 A · 6393 rpm (주변 9.2 °C, 같은 URL)
   - 프롭 크기별 최대추력 표 (6S 22.2 V, 100 % 스로틀, 모터당 kgf) = **추정**: 13/15/16/17/18/20" 프롭 계수를 T-MOTOR 시험표에서 역산
     (MN3510 https://www.ligpower.com/product/mn3510-motor-navigator-type.html ,
      MN5008 https://store.tmotor.com/product/mn5008-kv400-motor-antigravity-type.html ,
      MN501-S KV240 https://store.tmotor.com/product/mn501-s-kv240-motor-navigator-type.html ,
      MN505-S https://store.tmotor.com/product/mn505-s-kv320-motor-navigator-type.html ) + 모터 평형 rpm = 360·(V − 0.17·I).
     두 독립 모델 값 중 작은 쪽(16" 2.95~3.03 → 2.95), 전류는 큰 쪽. 다른 전압: T ∝ V^1.75, I ∝ V^1.6 (같은 모델 4S·8S 계산에서 맞춤, 추정)
   - C_T (T = C_T·ρ·n²·D⁴): T-MOTOR CF 프롭 역산 0.059~0.075 (위 URL) — 회전수(붐 1P 진동) 계산에 사용
   - 모터 고정: M3 ×4 (동봉 M3×8, 나사 물림 ≤ 5 mm) — https://www.electricwingman.com/t-motor-mn501-s ,
     바닥 구멍 PCD [확인 필요] (T-MOTOR 도면 https://uav-en.tmotor.com/2018/navigato_0402/39.html 또는 실측) → 확정 전 마운트 CAD 금지
   - ESC 무게·구입 마운트 무게: [확인 필요] → ESC 는 경험식(0.5·A + 8 g), 마운트 30 g 가정                                        */
const LIFT_MOTORS={
  mn501s:{name:'T-MOTOR MN501-S KV360',kv:360,cells:6,cellsMax:6,mass:175,D:56,H:34,Vref:22.2,propRec:[17,18],propMax:18,propRef:16,TmaxKgf:2.95,
          thrust:{13:1.43,15:2.43,16:2.95,17:3.32,18:3.97,20:4.39},   // kgf/모터 @22.2 V 100 % (추정, 18"는 공식 4.64 kgf @24.01 V)
          amps:{13:12.1,15:19.9,16:23.9,17:27.9,18:33.6,20:37.3},      // A/모터 @22.2 V 100 % (추정)
          ct:{13:0.066,15:0.072,16:0.074,17:0.070,18:0.075,20:0.059},
          Ipeak:40,esc:{A:40,g:26,name:'T-MOTOR AIR 40A (공식 권장)'},mount:30,
          bolt:'모터 고정 M3 ×4 (동봉 M3×8, 물림 ≤ 5 mm), 바닥 구멍 PCD [확인 필요]',
          src:'T-MOTOR 공식 사양(175 g, 6S, 피크 40 A) · 프롭별 최대추력 = T-MOTOR 시험표 역산 추정 (mn501s_max_weight.md) — 추력대 실측 전 가정'},
  generic:{name:'경험식 모터 (추력비 2.0 맞춤)',kv:0,cells:0,mass:0,D:0,H:0,TmaxKgf:0,propRef:0,esc:null,mount:30,src:'모터 무게 = 최대추력(gf)/18 + 10 g'}
};
/** 프리셋 모터 성능: 프롭 inch, 배터리 전압 V(공칭) → {T 모터당 최대추력 N, A 최대전류, ct}. 표 사이는 선형 보간, 13" 미만은 D^3.5 축척 (추정) */
function liftPerf(LM,inch,V){
  const ks=Object.keys(LM.thrust).map(Number).sort((a,b)=>a-b);
  const at=(tab,x,p)=>{ if(x<=ks[0]) return tab[ks[0]]*Math.pow(x/ks[0],p); for(let i=1;i<ks.length;i++) if(x<=ks[i]){const a=ks[i-1],c=ks[i]; return tab[a]+(x-a)/(c-a)*(tab[c]-tab[a]);} return tab[ks[ks.length-1]]; };
  const v=V/LM.Vref;
  return {T:at(LM.thrust,inch,3.5)*Math.pow(v,1.75)*G, A:at(LM.amps,inch,3.5)*Math.pow(v,1.6), ct:at(LM.ct,inch,0)};
}
/* ---------- 푸셔(전진) 모터 — DECISIONS 2026-10-05 "푸셔를 6S 모터로 변경(M5020 미사용), 후보 T-MOTOR AT3520 KV550 + 12×10E, 배터리 6S 하나" ----------
   기본값 at3520 = 모터·프롭 모델(아래 pushSolve)로 속도별 최대추력·순항 전력을 그때그때 푼다. 모두 **추정** (±15 %).
   - AT3520 KV550 공식 사양 (2026-10-05 확인, https://store.tmotor.com/product/at3520-long-shaft-fixed-wing-motor.html ):
       218 g(케이블 포함), Φ43 × 65 mm, 축 Ø5, 31 mΩ, 무부하 1.1 A @10 V, 피크 50 A / 180 s, 최대 1100 W / 180 s, 4~6S, 12N14P(극 수 14).
       시험표 APC 13×6.5 100 %: 21.99 V · 34.89 A · 3575 g · 9252 rpm · 767 W / APC 14×7 100 %: 21.83 V · 44.28 A · 4116 g · 8762 rpm · 967 W.
       볼트 패턴은 페이지에 없음 [확인 필요]. 페이지의 권장 ESC 표기 "AT 115A"는 그대로 옮김 — 이 설계는 6S 60 A급 (최대 약 40 A × 1.5).
   - 유효 저항 R = 0.14 Ω (모터 + ESC + 배선): 위 두 100 % 점의 (V − rpm/KV)/I = 0.148 / 0.133 Ω 평균 (역산, 추정).
     무부하 전류 1.2 A (공식 1.1 A @10 V, 6S 회전수에서 조금 큼, 추정).
   - 프롭 APC 12×10E: 공식 성능 파일 PER3_12x10E.dat 의 9000 rpm 블록 Ct(J)·Cp(J) (https://www.apcprop.com/files/PER3_12x10E.dat ).
     추력에 ×0.92 (UIUC 실측이 APC 계산보다 0~15 % 낮음, https://m-selig.ae.illinois.edu/props/volume-1/propDB-volume-1.html ). 다른 지름은 같은 계수로 축척(추정).
     APC E 프롭 회전수 상한 150000/지름(″) rpm (https://www.apcprop.com/technical-information/rpm-limits/ ).
   - 결과 (6S 부하 21.6 V): 정지 약 26 N · 36 A, 15 m/s 21.5 N, 20 m/s 19 N, 7 N 순항 19 m/s 약 245 W (m5020_pusher.md D-12 28.4 N · 38 A 와 같은 크기).
   - M5020 KV200 (보유품, 12S) 은 비교용으로만 남김(6S 표: 순항 추력 없음, 'boost' 승압기 선택 시 12S 표). 12S 별도 팩 방식은 지움(배터리 하나 결정).    */
const APC12x10E={n:'APC 12×10E',D:12,pitch:10,J:[0,0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,0.99],
  Ct:[0.1173,0.1150,0.1118,0.1065,0.0984,0.0872,0.0738,0.0578,0.0420,0.0228,0],
  Cp:[0.0503,0.0541,0.0576,0.0611,0.0630,0.0620,0.0575,0.0500,0.0398,0.0254,0.0079],kT:0.92,
  src:'https://www.apcprop.com/files/PER3_12x10E.dat (9000 rpm 블록) × 추력 0.92'};
const PUSH_MOTORS={
  at3520:{name:'T-MOTOR AT3520 KV550',kv:550,cells:6,mass:218,massSrc:'공식 (케이블 포함)',propDef:12,model:true,R:0.14,I0:1.2,Ipeak:50,Pmax:1100,poles:14,
    D:43,L:65,prop:APC12x10E,esc:{A:60,g:60,name:'6S 60A급 (60 g 추정)'},
    src:'https://store.tmotor.com/product/at3520-long-shaft-fixed-wing-motor.html'},
  m5020:{name:'MFE M5020 KV200 (비교용, 12S 모터)',kv:200,cells:12,mass:277,massSrc:'[확인 필요] 판매 페이지 값',propDef:12,D:58,L:40,
    esc:{A:40,g:53,name:'MFE 12S 40A'},
    tab12:{ 8:{n:'8×8E',T:[5.8,4.7,3.9,2.5],I:3.1,P:133,eta:0.50},
           10:{n:'10×10E',T:[11.7,10.3,9.2,7.5],I:6.3,P:271,eta:0.53},
           12:{n:'12×12E',T:[19.9,17.9,16.6,14.5],I:11.6,P:503,eta:0.55},
           14:{n:'14×12E',T:[30.1,25.5,23.1,19.7],I:17.3,P:745,eta:0.56},
           16:{n:'16×12E',T:[42.8,33.8,30.0,25.0],I:25.0,P:1081,eta:0.55}},
    tab6:{  8:{n:'8×8E',T:[1.4,0.3,0,0],I:1.4,P:30,eta:0.50},
           10:{n:'10×10E',T:[3.0,1.4,0.3,0],I:2.3,P:49,eta:0.50},
           12:{n:'12×12E',T:[5.3,3.4,1.9,0],I:3.8,P:82,eta:0.50},
           14:{n:'14×12E',T:[8.4,4.9,2.8,0.1],I:5.6,P:120,eta:0.50},
           16:{n:'16×12E',T:[12.7,6.7,3.8,0.3],I:8.2,P:177,eta:0.50}}},
  generic:{name:'경험식 (정추력 0.5·W, 6S 공용)',cells:0,mass:0,propDef:0,esc:null}
};
/* 승압기 (M5020 비교용만): 6S → 12S DC-DC, 효율 0.94 (판매자 95 %, 추정).
   20 A 입력 242 g https://electrobes.com/product/1200w-20a-dc-converter-boost-step-up-power-supply-module-in-8-60v-out-12-83v-with-heat-sink-12v-to-24v-48v/ ,
   40 A 입력 약 434 g https://www.amazon.com/Pasotim-Converter-Supply-Adjustable-Charger/dp/B0BJ264JL3                                     */
const BOOST_MODS=[{Iin:20,g:242,n:'1200 W 20 A 입력'},{Iin:40,g:434,n:'1800 W 40 A 입력 (팬)'}], BOOST_ETA=0.94;
const lin=(xs,ys,x)=>{ if(x<=xs[0]) return ys[0]; for(let i=1;i<xs.length;i++) if(x<=xs[i]) return ys[i-1]+(x-xs[i-1])/(xs[i]-xs[i-1])*(ys[i]-ys[i-1]); return ys[ys.length-1]; };
/** 모터·프롭 평형 (모델 모터). PM: {kv,R,I0,prop}, inch: 프롭 지름, V: 대기속도 m/s.
    maxAt(V, Vb)  : 스로틀 100 %, 배터리 부하 전압 Vb → {T N, I A(모터), P W(배터리), rpm}
    powerFor(V,T) : 추력 T 를 내는 데 드는 배터리 전력 → {P W, I A, rpm, Vm, eta, ok}  (ESC 손실은 R 에 포함)
    토크: Q_prop = Cp·ρ·n²·D⁵/2π,  모터 I = (V_m − n·60/KV)/R,  Q_m = K_t·(I − I0),  K_t = 60/(2π·KV)              */
function pushSolve(PM,inch){
  const pr=PM.prop, Dm=inch*IN/1000, Kt=60/(2*Math.PI*PM.kv), Jmax=pr.J[pr.J.length-1]*0.995;
  const co=(n,V)=>{ const j=V/(n*Dm); return {ct:pr.kT*lin(pr.J,pr.Ct,j),cp:lin(pr.J,pr.Cp,j)}; };
  const thr=(n,V)=>co(n,V).ct*RHO*n*n*Dm**4, torq=(n,V)=>co(n,V).cp*RHO*n*n*Dm**5/(2*Math.PI);
  const nLo=V=>Math.max(1,V/(Jmax*Dm));
  const maxAt=(V,Vb)=>{ let lo=nLo(V), hi=Vb*PM.kv/60; if(hi<=lo) return {T:0,I:0,P:0,rpm:hi*60};
    for(let k=0;k<50;k++){ const n=(lo+hi)/2, I=(Vb-n*60/PM.kv)/PM.R; if(Kt*(I-PM.I0)>torq(n,V)) lo=n; else hi=n; }
    const n=lo, I=(Vb-n*60/PM.kv)/PM.R; return {T:Math.max(0,thr(n,V)),I,P:Vb*I,rpm:n*60}; };
  const powerFor=(V,T)=>{ let lo=nLo(V)*1.0001, hi=600; if(thr(hi,V)<T) return {P:Infinity,I:Infinity,rpm:NaN,Vm:Infinity,eta:0,ok:false};
    for(let k=0;k<50;k++){ const n=(lo+hi)/2; if(thr(n,V)<T) lo=n; else hi=n; }
    const n=hi, I=torq(n,V)/Kt+PM.I0, Vm=n*60/PM.kv+I*PM.R; return {P:Vm*I,I,rpm:n*60,Vm,eta:T*V/(Vm*I),ok:true}; };
  return {maxAt,powerFor};
}
/** 푸셔 성능 → {n, T(V) N(공칭 부하 전압), Tsag(V) N(배터리 끝), T0, I 정지 최대전류, Imax 속도 범위 최대전류, P 정지 최대전력, Pel(V,T) 순항 전력, eta, exact, inTab}
    모델 모터(at3520): cells×3.6 V(부하 공칭) / cells×3.5 V(배터리 끝). 표 모터(m5020): 표 선형 보간 + 순항 전력 = T·V/η_표           */
function pushPerf(PM,inch,cells){
  if(PM.model){
    const S=pushSolve(PM,inch), Vn=cells*3.6, Vl=cells*3.5, st=S.maxAt(0,Vn), sameD=Math.abs(inch-PM.prop.D)<1e-6;
    const memo={}, T=V=>{ const k=Math.round(Math.max(0,V)*20); return memo[k]!=null?memo[k]:(memo[k]=S.maxAt(k/20,Vn).T); };
    const Tsag=V=>S.maxAt(Math.max(0,V),Vl).T, Pel=(V,Tn)=>S.powerFor(Math.max(0.5,V),Tn);
    let Imax=st.I; for(const v of [10,15,20,25]) Imax=Math.max(Imax,S.maxAt(v,Vn).I);
    return {n:sameD?PM.prop.n:inch+'″ (APC 12×10E 계수 축척, 추정)',T,Tsag,T0:st.T,I:st.I,Imax,P:st.P,rpmMax:st.rpm,rpmLimit:150000/inch,Pel,
      eta:Pel(19,7).eta||0.5,exact:sameD,inTab:true,model:true,S};
  }
  const tab=(cells>=10?PM.tab12:PM.tab6)||PM.tab6||PM.tab12, ks=Object.keys(tab).map(Number).sort((a,b)=>a-b);
  let a=ks[0],c=ks[ks.length-1]; for(let i=1;i<ks.length;i++) if(inch<=ks[i]){a=ks[i-1];c=ks[i];break;}
  if(inch<=ks[0]){a=c=ks[0];} if(inch>=ks[ks.length-1]){a=c=ks[ks.length-1];} if(tab[inch]){a=c=inch;}
  const t=c>a?(inch-a)/(c-a):0, A=tab[a], C=tab[c], li=(x,y)=>x+t*(y-x);
  const Ts=A.T.map((v,i)=>li(v,C.T[i])), Vs=[0,15,19.6,25];
  const T0=V=>{ if(V<=0) return Ts[0]; for(let i=1;i<Vs.length;i++) if(V<=Vs[i]) return Ts[i-1]+(V-Vs[i-1])/(Vs[i]-Vs[i-1])*(Ts[i]-Ts[i-1]);
    return Math.max(0,Ts[3]+(V-25)*(Ts[3]-Ts[2])/(25-19.6)); };
  const below=inch<ks[0], kD=below?Math.pow(inch/ks[0],3.5):1;     // 표보다 작은 프롭: 추력·전력 ∝ D^3.5 축척 (추정)
  const Tk=V=>kD*T0(V), eta=li(A.eta,C.eta);
  return {n:below?inch+'″ (표 밖, '+A.n+' 값 축척 추정)':((t===0||a===c)?A.n:inch+'″ (표 '+A.n+'~'+C.n+' 보간, 추정)'),T:Tk,Tsag:V=>0.92*Tk(V),T0:kD*Ts[0],I:kD*li(A.I,C.I),Imax:kD*li(A.I,C.I),P:kD*li(A.P,C.P),
    Pel:(V,Tn)=>{ const ok=Tn<=Tk(V)+1e-9; return {P:ok?Tn*V/eta:Infinity,I:NaN,rpm:NaN,eta,ok}; },eta,exact:!below&&(t===0||a===c),inTab:inch>=ks[0]&&inch<=ks[ks.length-1],model:false};
}
/* ---------- 항력 극선 (순항·천이·비행거리) — 모두 추정 ----------
   D = q·S·cd_w(CL, Re) + q·f + q·S·CL²/(π·e·AR),  e = 0.80 (직사각 + 붐·동체 간섭, sizing C2 와 같음)
   cd_w: SD7062 XFOIL 2D 극선 (design/analysis/xfoil/polars.json, Ncrit 9, 자유 천이) — 직사각 날개라 단면 cl ≈ CL 로 씀
   f (날개 밖 항력 면적, m²) = 1.10(간섭) × [동체 Cf 0.0055·FF 1.1·S_wet + 붐 2·0.0045·1.1·π·OD·L + 꼬리 0.012·(S_h + S_v)
         + 리프트 모터·마운트 4 × 0.0015 + 멈춘 리프트 프롭 4 × 0.0008·(D/16″)² + 착륙장치 0.003·(b/1800) + 기타 0.001]
     (부품별 CdA = design/research/rev3_prep/pusher_layout.md 5.1 표, b 1800 에서 합계 약 0.019 m² = sizing C2 의 0.0195 와 같은 크기)              */
const SD7062_CD={Re:[1e5,1.5e5,2e5,3e5,4e5],CL:[0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0,1.1,1.2],
  cd:[[0.0188,0.0184,0.0178,0.0176,0.0181,0.0187,0.0196,0.0205,0.0219,0.0234,0.0253],
      [0.0141,0.0137,0.0134,0.0132,0.0134,0.0140,0.0148,0.0157,0.0168,0.0181,0.0197],
      [0.0122,0.0117,0.0115,0.0113,0.0114,0.0120,0.0127,0.0135,0.0145,0.0157,0.0172],
      [0.0105,0.0098,0.0096,0.0095,0.0095,0.0100,0.0106,0.0113,0.0122,0.0134,0.0147],
      [0.0096,0.0089,0.0087,0.0086,0.0086,0.0089,0.0095,0.0102,0.0110,0.0120,0.0132]]};
function cdSD7062(CL,Re){
  const T=SD7062_CD, c=Math.max(T.CL[0],Math.min(T.CL[T.CL.length-1],CL)), r=Math.max(T.Re[0],Math.min(T.Re[T.Re.length-1],Re));
  const rows=T.cd.map(row=>lin(T.CL,row,c)); let v=lin(T.Re,rows,r);
  if(CL>T.CL[T.CL.length-1]) v+=0.5*(CL-T.CL[T.CL.length-1])**2;   // 1.2 넘으면 실속 근처 증가 (추정)
  return v;
}
const CHORD_MAX_WING=250;   // 날개 조각만: 세워서 + 베드 대각 배치 허용 (CHANGE_REQUESTS 정정 4)
const PART_MAX=240;         // 모든 출력물: 240×240×240, 대각 배치 허용 (REQUIREMENTS rev3 · DECISIONS 2026-10-05 대각 배치 정정)
const CHORD_MAX_CENTRE=240; // 합친 중앙 조각(동체 중앙 + 날개 뿌리)을 시위 방향 = Z 로 세워 출력 → 시위 ≤ 240 (CHANGE_REQUESTS 2026-10-05)
/* ---------- rev3 기준 (REQUIREMENTS rev3, 2026-10-05) — 판정 한계는 여기 한 곳 ----------
   리프트 T/W 공칭 ≥ 1.7 · 배터리 끝(21 V) ≥ 1.55 (DECISIONS 2026-10-09 위임 결정 — 이전 1.6, rev3.1 2026-10-05 이전 1.8 / 1.7), 출력물 목표 2300 g · 관문 2550 g (DECISIONS 2026-10-09 — 이전 2500)
   (REQUIREMENTS 2026-10-08 사용자 승인, 날개 자이로이드 5 % 반영 — 이전 1500 / 1800; b 2050 기준, 다른 b 는 (b/2050)² 축척),
   실속 ≤ 15 m/s, 무게 닫힘 여유 10 %                                                                                  */
const REQ3={TW:1.7,TWsag:1.55,printTargetG:2300,printGateG:2660,printRefB:2050,Vs:15.5,margin:1.10};   // rev3.6: 출력물 관문 2.65 kg (다리 덮개). rev3.5b (DECISIONS 2026-10-09 사용자 위임): 배터리 끝 T/W 1.6 → 1.55, 출력물 관문 2.5 → 2.55 kg (FEA 보강 엘보 +65 g). rev3.3 (2026-10-08): 출력물 목표 2.3 · 관문 2.5 kg (REQUIREMENTS). 옛 wingBudgetG 620 (날개 밖 예산 880 g) 은 없앰 — CADCAL 참고
/* ---------- rev3.3 출력물 무게 보정 (통합 담당 2026-10-08, CHANGE_REQUESTS "rev3.3 묶음" 첫 줄) ----------
   문제: rev3.1 계산기 출력물 2157 g = 날개 gyroid 모델 1276 + "날개 밖 예산" 880 g. 880 은 rev3 경량 목표(1500 × (1 − 620/1500))로 정한 숫자일 뿐 측정값이 아니었다.
         날개 밖 부품의 부피 모델 합은 1418 g 인데 예산 때문에 × 0.62 로 줄여 썼고, CAD 실측(날개 밖 1159 g)은 × 0.82 였다 → CAD 2493 g 대 계산기 2157 g = +16 %.
   고침: 모듈별 보정 계수 k = CAD 모듈 무게 ÷ 같은 모듈의 부피 모델 (b 2050, 기본 입력). CAD 값 출처 = design/cad/out/manifest.json est_mass_g 모듈 합
         (= design/cad/out/mass_cg.json 2026-10-07T22:41 출력물 2493.3 g, 꼬리 스플라인 공식 빌드 뒤; 날개·블록은 cadlib.gyroid_mass 슬라이서 보정식, 셸은 부피 × ρ 1.24).
         슬라이스 대조 design/cad/out/slice_rev3_1.json (Bambu Studio 2.5.0.66, 2026-10-05): 모듈별 슬라이스/모델 날개 −2.3 · 동체 −3.0 · 노드 −3.9 · 소품 −7.7 · 꼬리 +11.7 %, 합 −1.2 %.
         계수 뜻 (왜 1 이 아닌가):
           wing  1.046 — 부피 모델에 서보 덮개 2 (10.6 g)·보조익 너클·혼 자리가 없고 modifier 53 g 은 추정값 (CAD 1334.6 / 모델 1276)
           fus   0.960 — 셸 두께 skinT 와 내부 부품 부피식이 CAD 동체 10 파트(해치·방화벽·FC 판 포함)보다 약간 큼 (492.5 / 513)
           tail  0.975 — 꼬리 스플라인 셸 + 얇은 셸 조종면 (302.2 / 310; 꼬리 관문 무게는 조종면 modifier 15.3 g 을 더한 317.5)
           nodes 0.759 — 부피 모델은 rev2 시위 전체 노드블록(길이 128), CAD 는 rev3.1 클램프 + 캡 (183.0 / 241)
           small 0.455 — 부피 모델 착륙장치는 카본판 강성 두께 ×2.43 단면 + 채움 40 %, CAD 아치는 벽 4 + 자이로이드 5 %; 'misc'(서보 덮개 등)는 CAD 에서 날개·꼬리 모듈로 셈 (181.0 / 398)
         다른 b 에서는 부피 모델이 b 에 따라 변하고 계수는 그대로 (b 2050 근처에서만 검증된 값 — 추정).
   피토 (CR-P1, rev3.3 기본 설치 — DECISIONS 2026-10-08): 출력물 날개 +36.4 · 동체 +4.8 g (design/cad/out_pitot/pitot_variant.json, 모델 g),
         구입품 70.8 g (센서 DLVR 4 · 피토 머리 16 · 연장관 3.9 · 실리콘 튜브 2 · CAN 선 9.5 g, × 2쪽 — iface_pitot.mass_items, 추정). 피토 항력(앞면 약 1.6 cm², fPar 의 1 % 미만)은 넣지 않음. */
/* rev3.3b (통합 담당 2026-10-08, DECISIONS 2026-10-08 "날개 자이로이드 5 → 3 %"): CADCAL 을 rev3.3 통합 빌드 CAD 값으로 다시 맞춤
     (출처 design/cad/out/mass_cg.json 2026-10-08T13:25:04 · manifest est_mass_g 모듈 합, 피토 포함 2600.8 g — reviews/rev3_3_integration_build.md).
     wing  = 날개 채움 % 별 표 kWing (사이는 직선 보간, 밖은 끝값): 5 % = (1371.4 − 피토 36.4) / 모델 1276 = 1335.0/1276,
             3 % = (1153.9 − 36.4) / 모델 1037 = 1117.5/1037. 1153.9 = 같은 manifest 의 날개 파트별 gyroid_mass 분해(shell_g · infill_g · modifier_g)를
             f_eff 3 % (0.0433) 로 다시 계산한 값 (빌드 아님 — 추정. 3 % 날개를 빌드하면 그 값으로 바꿀 것). 서보·피토 덮개(벽 3, 채움 0 g)는 그대로.
     fus   = (512.0 − 피토 4.8) / 513 · tail = 353.6 / 310 (꼬리 관문 무게 = 모델 338.3 + 조종면 modifier 15.3, 무게 장부 하나로 — 꼬리 리뷰 D4)
     nodes = 182.8 / 241 · small = 181.0 / 398.
     rev3.4 붐 다리 (통합 담당 2026-10-08, design/cad/out manifest 22:3x 빌드): fus = (498.8 − 피토 4.8) / 모델 468 (fus 365 + fin2 80 + fw 23, 동체 기어 보스·격벽 없음),
     small = 289.1 (붐 다리 엘보 8 반쪽 + 발 4 = 281.5 + 혼 7.5) / 모델 439 (gear 396 + misc 43). 날개·꼬리·노드는 그대로.
     rev3.4b 감량 (통합 담당 2026-10-09, out manifest small 다시 빌드): 엘보 위 반쪽 = 아치 + 나사 날개판 (M3×12) 19.8 → 13.2 g × 4 → small = 262.7 (엘보·발 255.2 + 혼 7.5) / 439.
     rev3.5 FEA 반영 (통합 담당 2026-10-09, out manifest small · nodes 다시 빌드): 엘보 아래 반쪽 보스 R16 · 보스 전체 100 % · 눕혀 출력 36.1 → 52.3 g × 4, 발 (Ø18 소켓) 14.5 → 15.4 g × 4
     → small = 331.1 / 모델 513 (gear 470 — vElbow 보스 R bossR 16 + misc 43). 노드 캡 홈 밑 다리 7 mm → nodes = 185.8 / 241.  옛 값 (2026-10-07T22:41, 2493.3 g): wing 1334.6/1276 · fus 492.5/513 · tail 302.2/310 · nodes 183.0/241. */
const CADCAL={src:'design/cad/out/mass_cg.json 2026-10-08T13:25:04 (rev3.3 통합 빌드, manifest est_mass_g 모듈 합 2600.8 g, 피토 포함), 슬라이스 대조 out/slice_rev3_1.json',b:2050,
  kWing:[[3,1117.5/1037],[5,1335.0/1276]],
  /* rev3.8 추정 보정 (통합 담당 2026-10-11, 계획서 D-1 — 4단계 통합 빌드 실측으로 다시 맞출 것, CAD 실측 아님):
     tail = 개념 CAD 부피 추정 362.5 g (concepts/gv293_tail metrics mass_est, 조종면 0.30/0.30 ±4) / 부피 모델 342 (stab 180 + fin 90 + fj 72 @ b 2050).
     fus  = (rev3.7a 동체 504.6 − 피토 4.8 − 접착 이음 약 95 (나사 혀·패드·U 링 빼고 슬리브·깃·띠 더함)) / 모델 468 = 404.8/468.
     옛 rev3.4/3.3 값: fus 494.0/468 · tail 353.6/310 */
  k:{wing:1335.0/1276,fus:404.8/468,fin2:404.8/468,fw:404.8/468,stab:362.5/342,fin:362.5/342,fj:362.5/342,node:185.8/241,gear:331.1/513,misc:331.1/513},
  est38:{src:'design/cad/REV3_8_PLAN.md D-1·D-2 (추정, 빌드 뒤 다시)',hwDeltaG:-23.2},   // 동체 이음 나사 24 + 인서트 24 (−27.8, mass_cg 0.71 + 0.45) + 걸쇠 나사·인서트 4쌍 더 (+4.6, 해치 나사 4 → 걸쇠 8)
  cad:{wing:1335.0,fuselage:494.0,tail:353.6,nodes:185.8,small:331.1,wing3:1117.5},
  hwFrac:0.055,
  legFairG:113.2,   // rev3.6 (통합 담당 2026-10-09, out manifest small 다시 빌드): 소품 444.3 − 331.1 = 덮개 4 × 17.4 (vase 벽 0.45) + 엘보 아래 반쪽 4 × (52.3 → 61.0, 보스 뒤 꼬리 + 키 + 모서리 모따기) + 발 4 × (15.4 → 17.9) + 위 반쪽 4 × (13.2 → 12.9)
  pitot:{wingG:36.4,fusG:4.8,buyG:70.8,src:'design/cad/out_pitot/pitot_variant.json · iface_pitot.mass_items (추정)'}};
/* rev3.8 (통합 담당 2026-10-11) 동체 접착 이음 (CR-B1, DECISIONS 2026-10-11, 근거 design/research/bonding/BOND_DESIGN.md — 모두 추정).
   gap·L·t·collar 는 CAD 상수 fus_common.BOND_GAP·BOND_L·BOND_T·BOND_COLLAR_L 과 같아야 함 (fus_common.bond_iface_check 가 geom 과 비교).
   접착제 무게의 원천은 여기 하나 (CR-B1, 계획서 M8): 면적 약 19 500 mm² (이음 3곳, 렌즈 구간 빼기 전) × 틈 0.15 × ρ 1.15 g/cm³ = 3.4 g, 넘침·흘림 ×2.4 → 약 8 g. x = 이음 면적 가중 평균 약 430 */
const BOND38={   // CR-B1
  gap:0.15,gapStatus:'[확인 필요 Q5] 임시 — 사용자 시편 (design/cad/coupons) 결과로 확정',L:12,t:1.2,collar:3,minT:1.0,areaMm2:19500,rhoEpoxy:1.15,spill:2.4,xMean:430,
  adhesive:'2액 에폭시 30분형 인성형 (예: Araldite 2011, 가사 시간 약 100 분)',   /* CR-B1 */surface:'슬리브 바깥 P120~P180, 외피 안쪽 P220~P320, IPA 로 닦고 5 분 말림',cure:'20 °C 이상 24 h, 한 번에 이음 하나'};
/* rev3.8 (CR-H2) 해치 토글 걸쇠 구입품 — 조사 design/research/hatch_latch/LATCH_OPTIONS.md (Savigny 40018 IB, RS 687-231). 무게 1조 약 6.5 g (추정), 돌출 6.5 (측정) */
const LATCH38={name:'Savigny 40018 IB 스테인리스 소형 토글 걸쇠 (RS 687-231) — 걸이판 포함',n:2,gEach:6.5,protrude:6.5,pitchC:31.1,src:'design/research/hatch_latch/LATCH_OPTIONS.md'};
/* rev3.8 (CR-E1) 비행 제어 = 폰 + STM32 — 조사 design/research/avionics/PHONE_STM32.md. 폰 Galaxy S24 147 × 70.6 × 7.6 mm, 167~168 g (삼성 공식), 케이스 [확인 필요: 안 씀 권장].
   홀스터 (PLA 벽 + 패드 + 벨크로 + 직각 USB-C) 포함 약 195 g (추정). 보드 Matek H743-WING V3 54 × 36 × 13, 30 g (판매처 표기) [확인 필요: 확정] */
const AVI38={phone:{name:'Samsung Galaxy S24 (케이스 없음)',L:147,W:70.6,T:7.6,g:167,pkgG:195,holster:[150,12,73]},
  mcu:{name:'Matek H743-WING V3 (STM32H743)',L:54,W:36,T:13,g:30,pwm:13},rx:{name:'ELRS 수신기 (CRSF)',g:5},needPwm:11};
const kWingCal=f=>{const T=CADCAL.kWing; if(f<=T[0][0]) return T[0][1]; for(let i=1;i<T.length;i++) if(f<=T[i][0]) return T[i-1][1]+(T[i][1]-T[i-1][1])*(f-T[i-1][0])/(T[i][0]-T[i-1][0]); return T[T.length-1][1];};
/* ---------- rev3.1 자이로이드 출력 무게 (사용자 결정 2026-10-05: 날개·블록류 = 꽉 찬 외형 + 벽 + 자이로이드 5 %) ----------
   슬라이서 보정 (Bambu Studio 2.5.0.66, X1C 0.4, 0.20 Standard, Generic PLA; tools/slice_calibrate.py → design/cad/out/slice_calibration.json, cadlib.SLICER_CAL 과 같은 값):
   질량 = ρ [ 옆넓이 · 벽줄 · tWall + 끝면넓이 · (위 5 + 아래 3) · tLayer + fEff(채움) · (부피 − 셸) ] + modifier 100 %.
   대표 날개 조각(194 mm, 꽉 찬 SD7062 75 %c) 슬라이스 108.9 g (벽 1 · 5 %) / 150.6 g (벽 2 · 5 %), 모델 오차 ±3 %.          */
const GYRO={tWall:0.349,tLayer:0.192,top:5,bottom:3,fEff:[[0,0],[3,0.0433],[4,0.0503],[5,0.0681],[10,0.1117],[15,0.1616],[100,1]],
  modJointCm3:4.0,   // 날개 이음 1곳(혀 2 + 패드 2 + 인서트 보스) modifier 100 % 부피 cm³ (추정, CAD rev3 혀·패드 치수)
  modAilCm3:1.0,     // 보조익 조각 1개 (너클 + 혼 자리) modifier cm³ (추정)
  stubY:104.2};      // 날개 출력물 시작 y = 합친 중앙 조각 날개 뿌리 끝면 (iface_wing_fus.STUB_FACE_Y, 동체 폭 150 기준 — 동체 모듈 몫)
const fEffGyro=f=>{const T=GYRO.fEff; f=Math.max(0,Math.min(100,f)); for(let i=1;i<T.length;i++) if(f<=T[i][0]) return T[i-1][1]+(T[i][1]-T[i-1][1])*(f-T[i-1][0])/(T[i][0]-T[i-1][0]); return 1;};
/** SD7062 단위시위 단면에서 x/c ∈ [x0,x1] 부분의 넓이·둘레 (잘린 면 포함) — 보조익/고정부 나눔 */
function afClip(x0,x1){
  let poly=SD7062.slice(0,-1);
  const clip=(P,xc,keepGreater)=>{const out=[]; for(let i=0;i<P.length;i++){const a=P[i],b=P[(i+1)%P.length], ina=keepGreater?a[0]>=xc:a[0]<=xc, inb=keepGreater?b[0]>=xc:b[0]<=xc;
    if(ina) out.push(a); if(ina!==inb){const t=(xc-a[0])/(b[0]-a[0]); out.push([xc,a[1]+t*(b[1]-a[1])]);}} return out;};
  poly=clip(clip(poly,x0,true),x1,false);
  let A=0,Pr=0; for(let i=0;i<poly.length;i++){const a=poly[i],b=poly[(i+1)%poly.length]; A+=a[0]*b[1]-b[0]*a[1]; Pr+=Math.hypot(b[0]-a[0],b[1]-a[1]);}
  return {area:Math.abs(A)/2,per:Pr};
}
/* ---------- 배터리 프리셋 (사용자 보유품) ----------
   gtech22000 = Tattu G-Tech 6S 22000 mAh 30C LiPo, 제조사 표기 2460 g/개 (CHANGE_REQUESTS 2026-10-05 "보유 배터리 확인", DECISIONS 2026-10-05).
   무게는 150 Wh/kg 경험식 대신 실제 무게를 쓴다. 치수 L×W×H [확인 필요] — 같은 용량 LiPo(Tattu Plus 6S 22000 213×96×69,
   https://genstattu.com/tattu-plus-25c-22000mah-6s1p-xt90-smart-lipo-battery.html) 기준 추정 215×95×65. 저울·자로 재면 바꿀 것.          */
const BATTERIES={
  gtech22000:{name:'Tattu G-Tech 6S 22000 mAh 30C (보유)',cells:6,mAh:22000,C:30,g:2460,L:215,W:95,H:65,src:'제조사 표기 2460 g (사용자 보유품), 치수 [확인 필요]'},
  auto:null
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
/** 날개 조각이 아닌 출력물: 240×240 (와 베드 − 브림) 안에 똑바로만 (대각 배치 금지) */
function fitsStraight(u,v,P,m){ m=(m==null?6:m); const L=Math.min(PART_MAX,P.X-2*m,P.Y-2*m); return (u<=L&&v<=L)?'똑바로 (≤ '+L+')':null; }
/** 시위가 베드에 안 들어가면 시위방향 분할: 첫 분할선 40 % (주스파 25 % 는 앞 조각 안), 나머지는 균등 */
function chordPieces(c,t,P){ if(fitsBed(c,t,P)) return {n:1,at:[]};
  for(let n=2;n<=5;n++){ const at=[0.40]; for(let i=1;i<n-1;i++) at.push(+(0.40+0.60*i/(n-1)).toFixed(2));
    const e=[0].concat(at,[1]); let ok=true;
    for(let i=0;i<n;i++){ const f0=e[i],f1=e[i+1]; if(!fitsBed((f1-f0)*c,t*(f0<0.45?1:0.85),P)) ok=false; }
    if(ok) return {n,at}; }
  return {n:0,at:[0.40],fail:true}; }

/* =====================================================================
   computeDesign(inputs) : 모든 치수·공식이 여기 한 곳에 있음 (테스트 가능)
   inputs = {b, mPlane, mVtol, Vs, CLmax, chord(mm, ≤ 250, 0 = 실속속도로 자동, 자동도 250 상한), taper, boomRatio, tail:'pi'|'U', printer, bedX, bedY, bedZ,
             noseExt:'auto'|mm, gear:'arch'|'legs', VD, liftMotor, liftProp, cells,
             pushMotor:'at3520'|'m5020'|'generic', pushProp(인치, 0 = 모터 기본 12), pushSupply:'shared'|'boost'(M5020 비교용), pushRule:'3d'|'2d',
             battery:'gtech22000'|'auto' (프리셋 = 실제 용량·무게·C, batMah > 0 이면 그 용량·150 Wh/kg 가 우선),
             printG(출력물 무게 예산 g @ b 2050, (b/2050)² 축척 — rev3.3 기본 0 = CAD 보정 모델(CADCAL) 그대로, 숫자면 보정 모델 비율로 그 무게에 맞춤; 목표 2300 · 관문 2550, DECISIONS 2026-10-09),
             wingBuild:'gyroid'|'shell' (rev3.1 기본 gyroid = 꽉 찬 외형 + 벽 wingWalls 줄 + 자이로이드 wingInfill %, 슬라이서 보정 무게), wingWalls 1|2, wingInfill % (기본 3 — DECISIONS 2026-10-08, 이전 5),
             pitot 1|0 (rev3.3 기본 1 = 날개 피토 2개, CR-P1: 출력물 + 구입품),
             batMah(6S 용량 mAh, 0 = 자동: 임무 + 순항 20 분), batC(팩 연속 방전율 C, 기본 25), Vcr(m/s, 0 = 최대 비행거리 속도)}
             boomRatio 0 = SHAPE.md R-B1 규칙(기본), 숫자를 주면 그 비율로 고정(옛 방식)
   스윕용: designSummary(inputs) / sweep(bs, chords, base, mAhs) — 닫힘 무게(여유 10 %)와 요약·비행거리 (파일 끝, node: tools/calc_sweep.js)
   noseExt='auto' 이면: 배터리만으로 CG(30% MAC)를 맞출 수 있을 때까지 동체 앞부분(S3~S4 사이)을 자동으로 늘림
   반환: geometry 객체 (mm, kg, m/s, °)
   ===================================================================== */
function computeDesign(inp){
  const I=Object.assign({b:2050,mPlane:7.7,mVtol:9.25,Vs:10.1,CLmax:1.25,chord:235,taper:1,boomRatio:0,tail:'pi',printer:'x1c',bedX:256,bedY:256,bedZ:256,noseExt:'auto',gear:'legs',legFair:1,VD:28,liftMotor:'mn501s',liftProp:18,cells:0,pushMotor:'at3520',pushProp:12,pushSupply:'shared',pushRule:'3d',battery:'gtech22000',batMah:0,batC:30,Vcr:0,printG:0,pitot:1,sparStepUp:1,wingBuild:'gyroid',wingWalls:1,wingInfill:3,reserve:0.20,tLand:90},inp||{});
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
  /* ---------- 0b. SHAPE.md 형상 규칙 (2026-10-04 동결, design/shape/SHAPE.md · draw_shape.py 와 같은 식) ----------
     R-F1 동체 W = max(120, 0.072b), H = max(115, 0.069b)
     R-B1 붐 반간격 yb = max(r5(b/6), ceil5(need)), need = max(① R + W/2 + max(20, 0.13·D_L), ② R + √((0.8Rp+10)² − dz²),
          ③ R + √((Rp+15)² − dz²) (순항 후류), ④ Rp + r_B + 15),  ρ = 2yb/b ≤ 0.36
     R-L1 리프트 프롭 기하 상한 = 13~18″ 중 ρ ≤ 0.36 에 들어가는 가장 큰 인치 (기본 선택 = min(모터 권장 상한 18″, 기하 상한))
     dz = z_prop − z_thr = (H/2 + r_B + 50) − 0.20·H  (R-B4 붐 축 = 날개 아랫면 = H/2, R-L3 모터 34 + 마운트 16, R-P3 추력선 0.20·H)
     r_B: R-B3 클램프 OD {20,22,25,30} 중 max(0.012b, 25) 이상 (강도 최소 25 는 SHAPE 임시값). Rp = 바라는 푸셔 프롭(기본 12″) */
  const Wf=Math.max(120,r5(0.072*b)), Hf=Math.max(115,r5(0.069*b));
  const LM=LIFT_MOTORS[I.liftMotor]||LIFT_MOTORS.generic, isLM=!!LM.thrust;
  const PM=PUSH_MOTORS[I.pushMotor]||PUSH_MOTORS.generic, isPM=!!(PM.model||PM.tab6||PM.tab12);
  const Tpush=0.5*mV*G, DLp=320;                                 // 경험식 푸셔: 정추력 ≈ 0.5·m_vtol·g, 디스크하중 320 N/m²
  const DpReq=Math.sqrt(4*Tpush/(Math.PI*DLp))*1000/IN;
  const pushReqIn=isPM?((+I.pushProp>0)?+I.pushProp:PM.propDef):nearestProp(DpReq);   // 바라는 푸셔 프롭 (프리셋: 입력 또는 모터 기본 12″)
  const RpRule=pushReqIn*IN/2;
  const ODrule=[20,22,25,30].find(t=>t>=Math.max(0.012*b,25))||30, rBrule=ODrule/2;
  const hMotRule=isLM?ceil5(LM.H+16):50, zThrRule=0.20*Hf, dzRule=Hf/2+rBrule+hMotRule-zThrRule;
  const wakeH=Math.sqrt(Math.max(0,(0.8*RpRule+10)**2-dzRule**2)), wakeC=Math.sqrt(Math.max(0,(RpRule+15)**2-dzRule**2));
  const ybNeed=Rl=>Math.max(Rl+Wf/2+Math.max(20,0.13*2*Rl), Rl+wakeH, Rl+wakeC, RpRule+rBrule+15);
  const RHO_BOOM_MAX=0.36;
  const geoFit=[13,14,15,16,17,18].filter(n=>ybNeed(n*IN/2)<=RHO_BOOM_MAX*b/2);
  const geoIn=geoFit.length?Math.max(...geoFit):13, geoFail=!geoFit.length;
  const Thov=mV*G/4, DLlift=94.5;
  const DliftReq=Math.sqrt(4*Thov/(Math.PI*DLlift))*1000/IN;
  const liftIn=(+I.liftProp>0)?+I.liftProp:(isLM?Math.min(LM.propMax,geoIn):Math.min(geoIn,nearestProp(DliftReq)));
  const R=liftIn*IN/2;
  const boomRule=!(+I.boomRatio>0), ybRule=Math.max(r5(b/6),ceil5(ybNeed(R)));
  const bc=boomRule?2*ybRule:r5(I.boomRatio*b), yb=bc/2, so=(b-bc)/2, rhoBoom=bc/b;
  const kS=bc+(b-bc)*(1+lam)/2, AR_MIN=5.5, AR_MAX=10, CT_MIN=Math.max(90,0.05*b);
  let CLe=I.CLmax*CL3D_AVL, cr=0, Sreq=0, wingLimit='';
  for(let it=0;it<5;it++){
    Sreq=2*mV*G/(RHO*I.Vs*I.Vs*CLe)*1e6;                                   // mm²
    const crVs=Sreq/kS, crARmax=b*b/(AR_MAX*kS), crARmin=b*b/(AR_MIN*kS), crCt=CT_MIN/lam;
    let crRaw=Math.max(crVs,crARmax,crCt); wingLimit='';
    if(crVs<Math.max(crARmax,crCt)) wingLimit=crARmax>=crCt?'AR_MAX':'CT_MIN';   // 가벼움 → 시위를 키움 (Vs가 목표보다 낮아짐, 좋음)
    if(crRaw>crARmin){crRaw=crARmin; wingLimit='AR_MIN';}                    // 무게에 비해 날개폭 부족 → Vs 목표 달성 불가
    cr = wingLimit==='AR_MIN'?Math.floor(crRaw/5)*5:ceil5(crRaw);
    const ctI=lam*cr, MACi=(cr*cr*yb+so*(cr*cr+cr*ctI+ctI*ctI)/3)/(cr*yb+so*(cr+ctI)/2);
    const CLn=Math.min(I.CLmax,CLmax3D(I.Vs*MACi/1000/NU))*CL3D_AVL;
    if(Math.abs(CLn-CLe)<1e-4) break; CLe=CLn;
  }
  /* 시위 고정 (REQUIREMENTS: 시위 235 mm, 감사 sizing 2: 무게가 늘어도 날개를 키우지 않음 — 실속은 상한 제약 Vs ≤ 12 m/s 로만 확인)
     I.chord > 0 이면 뿌리시위 = I.chord, CLmax 는 그 시위의 Re 로 다시 계산. 비우면(0) 위의 Vs 기준 자동 크기             */
  /* 시위 상한 250 mm (날개 조각만 — 세워서 + 대각 배치. 다른 부품 240 은 출력 분할에서 따로 지킴). 자동 모드도 250 에서 멈춤 → Vs 목표 미달은 검사표 */
  const chordFixed=+I.chord>0, chordAutoCap=!chordFixed&&cr>CHORD_MAX_WING;
  if(chordFixed||chordAutoCap){ cr=chordFixed?Math.round(+I.chord):CHORD_MAX_WING; wingLimit=chordFixed?'FIXED':'CHORD_MAX';
    for(let it=0;it<4;it++){ const ctI=lam*cr, MACi=(cr*cr*yb+so*(cr*cr+cr*ctI+ctI*ctI)/3)/(cr*yb+so*(cr+ctI)/2), Sx=2*(cr*yb+so*(cr+ctI)/2)/1e6;
      const Vsx=Math.sqrt(2*mV*G/(RHO*Sx*CLe)); CLe=Math.min(I.CLmax,CLmax3D(Vsx*MACi/1000/NU))*CL3D_AVL; } }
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
  const inc0=2.5, incTip=-1.5, dih=0;
  const incAt=y=>{const a=Math.abs(y); return a<=yb?inc0:inc0+(incTip-inc0)*(a-yb)/so;};

  /* ---------- 2. 동체 ----------
     L0 = 0.35b (단, 푸셔 프롭면 = 주익 TE + 35 가 모터면 + 스탠드오프 g 와 맞도록 최소길이 보정)
     W = 0.072b, H = 0.069b, 주익 LE x = 0.54·L0.  코 연장 ext 는 S3~S4 사이에 끼워 넣음 (S4 이후 전부 +ext)  */
  /* 동체 끝(방화벽) x_T − x_LE ≥ SHAPE R-F4 = ceil5(max(1.30c, 0.25c + 1.5·Δz_bot/tan18°, 0.30c + 1.5·Δz_top/tan15°)),
     Δz_bot = H/2 + z_thr − r_T, Δz_top = (H/2 + 0.172c) − (z_thr + r_T), r_T = max(35, 0.25H). 새들 덮개 반복(+0~20 mm)은 CAD 단계 (근사) */
  const gMot=isPM&&PM.L?PM.L:clamp(0.014*b,20,45);                // 모터 길이(그림용): 프리셋 = 공식 길이(AT3520 65), 경험식 0.014b
  const rTail=Math.max(35,0.25*Hf), dzBot=Hf/2+zThrRule-rTail, dzTop=Hf/2+0.172*cr-(zThrRule+rTail);
  const xTrule=ceil5(Math.max(1.30*cr,0.25*cr+1.5*dzBot/Math.tan(18*DEG),0.30*cr+1.5*dzTop/Math.tan(15*DEG)));
  const L0=Math.max(r5(0.35*b), ceil5(xTrule/0.46));
  const L=L0+ext;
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

  /* ---------- 5. 리프트 프롭·모터 위치 (프롭 지름은 0b 절 R-L1) ----------
     푸셔 프롭면 x_P = 동체 끝 + 스탠드오프 (SHAPE R-P2 의 40 은 M5020 가정 [확인 필요] → 모터 공식 길이 + 어댑터 8, AT3520: 65 + 8 = 73)
     앞뒤 팔 d = ceil5(max(0.25b, d_앞, d_뒤))  (SHAPE R-L2): d_앞 = x_CG − x_LE + R + 15, d_뒤 = TE + 15 + R − x_CG,
     단 순항 후류가 뒤 디스크와 겹치면(hypot(yb − R, dz) < Rp + 15) d_뒤 = x_P + 40 + R − x_CG                          */
  const pStand=isPM&&PM.L?PM.L+8:40;
  const xPP=L+pStand;
  const d0=r5(0.25*b);
  const wakeConflict=Math.hypot(yb-R,dzRule)<RpRule+15;
  const dMinRear=wakeConflict?xPP+40+R-xCG:xLE+cr+15+R-xCG, dMinFront=xCG-xLE+R+15;
  const dArm=ceil5(Math.max(0.25*b,dMinRear,dMinFront));
  const xf=xCG-dArm, xr=xCG+dArm;
  /* 리프트 최대추력 (모터당 N)
     프리셋: 프롭 크기별 표(6S 22.2 V, 100 % 스로틀, T-MOTOR 시험표 역산 추정) → 셀 수 전압으로 T ∝ V^1.75 보정 (liftPerf)
     경험식: T = 2.0 · m·g / 4 (추력비 2.0)                                                         */
  const liftCells=+I.cells||LM.cells||(liftIn<=11?4:6);
  const TreqEach=2*mV*G/4;                                       // 요구값: 추력/무게 2.0
  const lp=isLM?liftPerf(LM,liftIn,liftCells*3.7):null;          // 공칭 전압(3.7 V/셀)
  const lpLow=isLM?liftPerf(LM,liftIn,liftCells*3.5):null;       // 배터리 끝(3.5 V/셀, 6S 21 V)
  const lpFull=isLM?liftPerf(LM,liftIn,liftCells*4.0):null;      // 만충 부하 중(4.0 V/셀, 6S 24 V)
  const TmaxEach=isLM?lp.T:TreqEach, TlowEach=isLM?lpLow.T:TreqEach;
  const ImaxEach=isLM?lp.A:0, ImaxFull=isLM?lpFull.A:0;
  const ctLift=isLM?lp.ct:0.11;                                  // 회전수 계산용 C_T (프리셋: T-MOTOR 프롭 역산, 경험식: 0.11)
  const TkvEach=isLM?TmaxEach:Infinity, TratedEach=TmaxEach;     // (예전 이름 호환)

  /* ---------- 6. ∩ 꼬리 평면형 — rev3.8 GV293식 (CR-T1, DECISIONS 2026-10-11, 계획서 design/cad/REV3_8_PLAN.md A-1, 개념 design/cad/concepts/gv293_tail notes 7-1) ----------
     핀이 안쪽으로 cant 15° 기욺 (∩ 가 사다리꼴), 핀 LE 후퇴 swLE 14°, TE 후퇴 swTE 12° (Vv·cos² 가 모자라면 0.5° 씩 줄임, 0° 까지), 직사각 수평판 (후퇴 0).
     X0 = ceil5(x_r + R + max(25, 0.15R))   (핀 뿌리 LE, 붐 윗면 z_r = z_B + r_B — 뒤 디스크 뒤, rev3.7 x_s 식의 디스크 간격 항 그대로)
     고정점 반복 (c_h, h_f — 축소 계수 tan6°·tan14° ≈ 0.026 이라 4~5 번):
       z_m = z_B + h_f + t_c·c_h/2 (수평판 가운데 면),  x_s = X0 + tan(swLE)·(z_m − z_r)
       h_f = max(Rp + (z_thr − z_B) + 20 + (x_s − x_P)·tan6° + 1, 0.25·2yb)   (푸셔 후류 6° 가 수평판 아래 20, "+1" 은 rev3.8 새 항 = 메시·출력 여유)
       Bfc = 2·(yb − (z_m − z_B)·tan cant)  (기운 두 핀 위끝 사이 = 수평판 폭),  l_h = x_s + 0.25c_h − x_AC
       c_h = max(Vh_ref·S·MAC/(Bfc·l_h), Bfc/7, 120),  Vh_ref = max(0.60, Vh_old) — Vh_old = rev3.7 식 (아래 참고 계산) 이 같은 b 에서 주는 Vh (Q7)
     반올림: c_h ceil1, h_f ceil0.5 (Q8) → x_s·Bfc·l_h·z_m 다시.  h_f ≥ h_f_old 하한은 넣지 않음 (Q9).
     핀 시위: 뿌리 (z_r) c_fr = c_h + (z_m − z_r)·(tan swLE − tan swTE), 끝 = c_h.  뿌리 TE = X0 + c_fr, 위 TE = x_s + c_h.
     Vv 점검 (M7, 보수): Vv·cos²(cant) ≥ 0.045 (기운 핀 옆힘 = 면적 투영 cos × 옆미끄럼 성분 cos),  Sv = 2·h_f·(c_fr + c_h)/2,  l_v = 핀 가운데 높이의 c/4 − x_AC
     z_B·r_B 는 8절 붐 튜브가 정해지기 전이라 규칙값 (zBest, rBrule) 을 쓴다 (rev3.7 과 같음). 상수는 숫자 결과를 넣지 않고 식만 (TC B6).            */
  const VhT=0.60, VvT=0.045, zBest=zSad-rBrule-2, zThrEst=st[11].zc;
  const TAIL={cant:15,swLE:14,swTE0:12,elevFrac:0.30,rudFrac:0.30,nElevServo:2,ySvE:154,tc:0.12};   // elevFrac·rudFrac 0.30 = Q1·Q2 위임 (DECISIONS 2026-10-11). tc = 7절 lightest() 의 NACA 0012.
  //   ySvE 154 = 승강타 서보·혼 |y| (수평판 R/L 조각 안, 개념 v2 b 2050 에서 리브·혀·봉 간섭 0 — rev3.8 4단계 통합 담당이 iface_tail 상수에서 옮김). 다른 b 는 iface_tail.servo_sites assert 가 조각 안인지 검사
  const ceil1e=v=>Math.ceil(v-1e-9), ceilHe=v=>Math.ceil(2*v-1e-9)/2, ceil5e=v=>Math.ceil(v/5-1e-9)*5;
  /* (참고 계산, 지우지 않음 — 계획서 A-1 2) rev3.7 Mugin식: c_h = max(0.60·S·MAC/(2yb·l_h), 2yb/7, 120), c_fr = clamp(ceil5(0.045·S·b/(h_f·l_h) − c_h), 1.2c_h, min(1.6c_h, 230)),
     x_s = ceil5(max(x_LE + 3.30·MAC, x_r + R + max(25, 0.15R) + c_fr − c_h)), h_f = 위 식 (+1 없음), ceil5 반올림. → Vh_old, h_f_old */
  let chOld=0.6*MAC, cfrOld=0.8*MAC, hfOld=200, xsOld=0;
  const cfrOf=(hfI,lhI,chI)=>clamp(ceil5(VvT*S*b/(hfI*lhI)-chI),1.2*chI,Math.min(1.6*chI,230));
  for(let it=0;it<50;it++){
    xsOld=ceil5(Math.max(xLE+3.30*MAC, xr+R+Math.max(25,0.15*R)+cfrOld-chOld));
    const lhI=xsOld+0.25*chOld-xACw;
    const chN=Math.max(VhT*S*MAC/(bc*lhI), bc/7, 120);
    const hfN=Math.max(RpRule+(zThrEst-zBest)+20+(xsOld-xPP)*Math.tan(6*DEG), 0.25*bc);
    const cfrN=cfrOf(hfN,lhI,chN);
    const dd=Math.abs(chN-chOld)+Math.abs(cfrN-cfrOld)+Math.abs(hfN-hfOld); chOld=chN; cfrOld=cfrN; hfOld=hfN; if(dd<0.01) break;
  }
  chOld=ceil5(chOld); hfOld=ceil5(hfOld);
  for(let it=0;it<10;it++){ const lhI=xsOld+0.25*chOld-xACw; cfrOld=cfrOf(hfOld,lhI,chOld); const xsN=ceil5(Math.max(xLE+3.30*MAC, xr+R+Math.max(25,0.15*R)+cfrOld-chOld)); if(xsN===xsOld) break; xsOld=xsN; }
  const VhOld=bc*chOld*(xsOld+0.25*chOld-xACw)/(S*MAC);
  /* rev3.8 식 */
  const tanC=Math.tan(TAIL.cant*DEG), tanLE=Math.tan(TAIL.swLE*DEG), cos2C=Math.cos(TAIL.cant*DEG)**2, zrBest=zBest+rBrule;
  const X0=ceil5e(xr+R+Math.max(25,0.15*R)), VhRef=Math.max(VhT,VhOld);
  const tailAt=(chI,hfI)=>{ const zm=zBest+hfI+TAIL.tc*chI/2, xsI=X0+tanLE*(zm-zrBest), Bfc=2*(yb-(zm-zBest)*tanC); return {zm,xs:xsI,Bfc,lh:xsI+0.25*chI-xACw}; };
  let ch=120, hf=200, tailIt=0;
  for(let it=0;it<50;it++){
    const g0=tailAt(ch,hf);
    const hfN=Math.max(RpRule+(zThrEst-zBest)+20+(g0.xs-xPP)*Math.tan(6*DEG)+1, 0.25*bc);
    const BfcN=tailAt(ch,hfN).Bfc;
    const chN=Math.max(VhRef*S*MAC/(BfcN*g0.lh), BfcN/7, 120);
    const dd=Math.abs(chN-ch)+Math.abs(hfN-hf); ch=chN; hf=hfN; tailIt=it+1; if(dd<0.01) break;
  }
  ch=ceil1e(ch); hf=ceilHe(hf);
  let TG=tailAt(ch,hf);
  // 반올림 뒤 h_f 가 올라 Bfc 가 줄면 Vh 가 Vh_ref 아래로 조금 내려갈 수 있음 (b 1500: 0.8052 < 0.8053) → c_h 를 1 mm 씩 올림
  for(let k=0;k<20&&TG.Bfc*ch*TG.lh/(S*MAC)<VhRef-1e-9;k++){ ch+=1; TG=tailAt(ch,hf); }
  const xs=+TG.xs.toFixed(1), Bfc=+TG.Bfc.toFixed(1), zmEst=TG.zm;
  const cv=ch, cft=ch, xsShift=0;                                 // (호환) 핀 끝 시위 = 수평판 시위
  const Sht=Bfc*ch, lh=xs+0.25*ch-xACw, Vh=Sht*lh/(S*MAC), ARt=Bfc/ch;
  const finAt=sw=>{ const tT=Math.tan(sw*DEG), cfrI=ch+(zmEst-zrBest)*(tanLE-tT), SvI=2*hf*(cfrI+ch)/2;
    const zMid=zBest+hf/2, xl=X0+tanLE*(zMid-zrBest), xt=X0+cfrI+tT*(zMid-zrBest), lvI=xl+0.25*(xt-xl)-xACw;
    return {sw,cfr:cfrI,Sv:SvI,lv:lvI,Vv:SvI*lvI/(S*b)}; };
  let swTE=TAIL.swTE0, FIN=finAt(swTE);
  while(FIN.Vv*cos2C<VvT-1e-9&&swTE>0){ swTE=Math.max(0,+(swTE-0.5).toFixed(1)); FIN=finAt(swTE); }
  const cfr=+FIN.cfr.toFixed(1);
  const xFinLE=X0, xFinTE=+(X0+cfr).toFixed(1);                   // 뿌리 (z_r) LE·TE. 위 TE = x_s + c_h
  const finSweepDeg=TAIL.swLE;                                     // 핀 LE 후퇴각 (rev3.8 = swLE, 옛: 근사 atan)
  const Sv=FIN.Sv, lv=FIN.lv, Vv=FIN.Vv, VvCos2=Vv*cos2C;

  /* ---------- 7. 구조 사이징 (극한 6g = 4g × 1.5, V_D 급강하 속도) ----------
     주스파: 접합면에서 외피가 끊기므로 접합부·뿌리 모멘트를 튜브가 100% 부담, 허용 350 MPa
     외측 패널 양력 = n·m·g·(S_외/S), 모멘트 팔 = 사다리꼴 도심,  뿌리 모멘트 = n·m·g/2 · ȳ(반날개 면적도심)   */
  const nLim=4, SFa=1.5, nU=nLim*SFa, sigA=CF.sigTube, VD=I.VD, qD=0.5*RHO*VD*VD;
  const Lout=nU*mV*G*(so*(cr+ct)/2)/S, armOut=so*(cr+2*ct)/(3*(cr+ct));
  const Mjoin=Lout*armOut, Mroot=nU*mV*G/2*yAC;
  const yEnd=yb+0.85*so;
  const fitAt=y=>{const c=chord(y), fs=(xTube-xLE)/c; return c*sdT(fs)-4;};   // 튜브가 들어갈 수 있는 두께 (외피 2mm×2)
  // 외측 스파 최소 Ø12/10 롤랩 (감사 structure 5: Ø10/8 은 여유 4 %, 소켓 끝 응력집중·인발튜브 찌그러짐)
  // REQUIREMENTS rev3 "바깥 스파는 계산보다 한 단계 굵은 튜브": 강도로 고른 튜브 다음 표준 크기 (입력 sparStepUp, 기본 1)
  const spO0=pickBy(p=>Mjoin/p.Z<=sigA,12), iO=TUBE_STD.findIndex(q=>q[0]===spO0.D&&q[1]===spO0.d);
  const nStep=Math.max(0,Math.round(+I.sparStepUp||0)), qO=TUBE_STD[Math.min(TUBE_STD.length-1,iO+nStep)];
  const spO=(iO>=0&&nStep>0&&!spO0.over)?tubeOf(qO[0],qO[1]):spO0; spO.sig=Mjoin/spO.Z; spO.calcD=spO0.D; spO.calcd=spO0.d;
  const spC=pickBy(p=>Mroot/p.Z<=sigA,spO.D); spC.sig=Mroot/spC.Z;
  // 소켓 삽입 깊이: 출력물 지압 p = 6M/(D·ins²) ≤ 15 MPa  →  ins ≥ √(6M/(D·15))
  //   외측: ≥ 50 mm 이고 ≥ 4D (감사 structure 5: 30 mm(3D)는 짧음, 5D 근처 권장) / 중앙: ≥ 3D, ≥ 30
  const insO=Math.max(50,ceil5(4*spO.D),ceil5(Math.sqrt(6*Mjoin/(spO.D*CF.pPrint))));
  const pOsock=6*Mjoin/(spO.D*insO*insO);                         // 외측 소켓 지압 MPa (≤ 15)
  const insC=Math.max(30,3*spC.D,ceil5(Math.sqrt(6*Mjoin/(spC.D*CF.pPrint))));
  // 뒤 스파: 봉 → 카본 튜브 Ø8/6 이상 (감사 structure 4: 주스파와 짝힘으로 비틀림 분담)
  const rearT=tubeOf(...(TUBE_STD.find(q=>q[0]>=Math.max(8,0.5*spO.D))||[8,6])), rearRod=rearT.D;
  // 노드블록 = 붐 리브: 주스파~뒤스파를 한 덩어리로 (앞 모터 단독 최대추력 시 날개 비틀림을 리브가 받음)
  const wBlk=insC+insO+6, rBlk=Math.max(spC.D,rearRod)/2+10;
  const xBlk0=rnd(xTube-rBlk), xBlk1=rnd(xRear+rBlk), lBlk=xBlk1-xBlk0;
  /* rev3.5 (FEA 74b6cb5 5절 확인 · iface_wing_node.SPAR_OVERLAP): 바깥 스파는 중앙 스파 속으로 insO 겹쳐 끼움 (노드 고리 y 287~362) → 안쪽 끝 = LenC/2 − insO.
     옛 rev3 끝맞댐 길이 yEnd − (yb + wBlk/2 − insO) 는 고리 구간에 관이 없음 (모델링 오류, 길이 558 → 639 @ b 2050) */
  const LenC=rnd(2*(yb-wBlk/2+insC)), LenO=rnd(yEnd-(LenC/2-insO));
  // 붐 튜브: 호버(앞/뒤 외팔, 최대추력×1.5) + 비행(꼬리 제한하중·관성) + 강성(모터 기울어짐) + 진동(호버 1P)
  // 붐 끝 집중질량 = 리프트 모터 + 프롭 + 구매 마운트 (프리셋) / 경험식 0.045·m
  const mMot=isLM?(LM.mass+0.12*liftIn*liftIn+LM.mount)/1000:0.045*mV, mTailHalf=0.02*mV;
  const aF=xTube-xf, aR=xr-xRear, aT=xs+0.25*ch-xRear;
  const TmaxU=SFa*TmaxEach, LtLim=qD*(Sht/1e6)*0.8;                // 수평꼬리 제한하중 (CL_t 0.8, 양쪽 합) N
  const MbF=TmaxU*aF, MbR=Math.max(TmaxU*aR, nU*G*(mMot*aR+mTailHalf*aT)+SFa*(LtLim/2)*aT), Mboom=Math.max(MbF,MbR);
  const nHov=Math.sqrt(Thov/((isLM?ctLift:0.10)*RHO*(2*R/1000)**4));   // 호버 회전수 rps (프리셋: 프롭 역산 C_T, 경험식 0.10)
  const nMaxR=Math.sqrt(TmaxEach/(ctLift*RHO*(2*R/1000)**4));       // 최대추력 회전수 rps
  // 붐 앞 외팔 1차 굽힘: f = (1/2π)·√(k/m),  k = 3EI/a³,  m = 끝질량 + 0.236·보 질량. 노드블록(PLA) 유연성 → 실효 0.85·f
  const KNODE=0.85;
  const fnB=p=>{const kb=3*CF.E_tube*p.I/aF**3*1000, m=mMot+0.236*CF.rhoCF*p.A*aF/1000; return KNODE*Math.sqrt(kb/m)/(2*Math.PI);};
  const tiltB=p=>TmaxEach*aF*aF/(2*CF.E_tube*p.I)*180/Math.PI;    // 최대추력 시 모터 기울어짐 °
  /* rev3.4 붐 다리 (REQUIREMENTS 2026-10-08 착륙장치, DECISIONS 2026-10-08): 카본 다리 4개가 붐에 물린 PLA 안장 엘보(두 반쪽 클램프)에서 아래로.
     다리 위치 = 리프트 모터 마운트 '바로 안쪽' (모터 사이 쪽): 구입 마운트 윗판(정사각 motorD + 12 = partsDerive K.mot.mpl, 모터 x 가운데) 끝 + 틈 LEG.gap + 클램프 반 길이.
     (모터 바깥쪽 끝 x −78 / 1150 은 붐 응력 166–179 MPa > 150 — concepts/boom_legs. 윗판이 붐 윗면을 덮어 그 x 구간에는 클램프 위 반쪽을 둘 수 없음)
     착지 설계 하중 = struct.FfootU (4 g × 1.5 / 다리 4) 를 다리 x 에 걸고 노드 클램프(앞 = 주 노드 xTube, 뒤 = 뒤 노드 xRear) 에서 외팔보 → 붐 굽힘 ≤ 150 MPa (boomOK 에 넣음) */
  const motorD=isLM?LM.D:rnd(clamp(liftIn*IN*0.13,24,70));       // 리프트 모터 외경 (프리셋 MN501-S Ø55.6 → 56, 경험식 13" → 43)
  /* rev3.5 (통합 담당 2026-10-09, FEA design/fea/FEA_REPORT.md 74b6cb5 · CHANGE_REQUESTS 'FEA 반영 묶음' A·D): 다리 관 Ø16/14 → Ø18/16 (단단한 앞 미끄럼 267 → 212 MPa, 여유 1.31 → 1.65),
     소켓 보스 반경 bossR 12.5 → 16 (벽 4.4 → 6.9, 엘보는 소켓 축이 층 평면 안에 오게 눕혀 출력 — iface_legs). */
  const LEG={clampL:40,gap:2,sockTop:3,sock:40,footT:6,footSock:20,tube:[18,16],bossR:16,clrMin:40,vSink:1.5,muSide:0.5,
    /* rev3.6 (통합 담당 2026-10-09): 항력용 CAD 단면 값 = iface_legs (CLAMP_HALF_W·2, LOW_BELOW, SPLIT/2 + CAP_FLANGE_T, CAP_TOP, CONE_H, FOOT_D, FOOT_BOSS_R, FOOT_CONE) — iface_legs.checks 가 같은지 봄.
       덮개 (rev3.6): 바깥 두께 fairT = 관 18 + 틈 0.4 + 벽 0.8 × 2 = 20, 시위 fairC 60 (t/c 0.33, NACA 00xx 꼴, 관 축 = 0.30c), 관 CD 0.10 (덮개 앞면 기준, Hoerner 6장 · 푸셔 조사 2-2, 추정).
       엘보·발 다듬기 (rev3.6 CAD: 보스 뒤 꼬리, 클램프 몸 앞뒤 세로 모서리 45° 모따기, 발 보스 뒤 꼬리).
       rev3.6c (통합 담당 2026-10-09, aero_summary 0ffb9e0 수정 요청 1): 옛 shapeK 0.4 (엘보·발 전체에) 대신 부분별 CD (각 정면 면적 기준, Hoerner 1965 3·6·8장, 추정 —
       run_avl.LEG_CD_FAIR 중간값): 꼬리 붙은 소켓 보스 0.6, 원뿔 (꼬리 없음) 0.9, 클램프 몸 (모따기) 0.6, 발 원판 0.8, 발 원뿔·보스 (꼬리) 0.5. 덮개 면적 = fairT·(L노출 − 1) (위아래 틈 0.5) */
    clampW:45,lowBelow:6,flangeT:8.5,capTop:4,coneH:14,footD:36,footBossR:13.5,footCone:6,fairT:20,fairC:60,fairCD:0.10,
    partCD:{bossTail:0.60,cone:0.90,clamp:0.60,footDisc:0.80,footTail:0.50}};
  /* rev3.5: 단단한 착지 응력은 FEA 값 (design/fea/FEA_REPORT.md 2절, 74b6cb5, 3D 보 모델 · 시간 적분 · 관성 경감, 추정). 옛 에너지법 상한 330/435 MPa 는 너무 보수적 (붐 외팔보에만 부딪힌다고 봄) */
  const FEA={src:'design/fea/FEA_REPORT.md (74b6cb5)',vSink:1.5,boomHard:177,boomHardCase:'옆 기울임 5°',boomDesign:99,legHard:{16:267,18:212},finHard:{8:353,10:210},sparOuterHard:255};
  const legsOn=I.gear==='legs';
  const xLegF=rnd(xf+(motorD+12)/2+LEG.gap+LEG.clampL/2), xLegR=rnd(xr-(motorD+12)/2-LEG.gap-LEG.clampL/2);
  const FfootU0=SFa*4*mV*G/4;                                      // = struct.FfootU (착지 4 g × 1.5, 다리 1개)
  const MlandF=legsOn?FfootU0*(xTube-xLegF):0, MlandR=legsOn?FfootU0*(xLegR-xRear):0, Mland=Math.max(MlandF,MlandR);
  const boomOK=p=>Mboom/p.Z<=150&&Mland/p.Z<=150&&tiltB(p)<=0.75&&(nHov/fnB(p)>=1.4||fnB(p)/nHov>=1.25)&&p.D/p.t<=25;
  // SHAPE R-B3: 붐 OD ∈ {20, 22, 25, 30} (시판 튜브 클램프) 중 0.012b 이상이고 강도·진동을 통과하는 가장 작은 것. 30 으로도 안 되면 over (그 b 는 형상 규칙 밖)
  const BOOM_OD=[20,22,25,30], boomMinD=Math.max(20,0.012*b);
  const boomT=pickBy(p=>BOOM_OD.includes(p.D)&&boomOK(p),boomMinD,30); boomT.sig=Mboom/boomT.Z; boomT.sigLand=Mland/boomT.Z;
  // 꼬리 스파: 강성 지배 (수평판: 두 핀 꼭대기 사이 단순지지, 처짐 ≤ 1% 폭 / 핀: 끝 처짐 ≤ 2% 높이)
  //            스파가 두께에 안 들어가면 꼬리 익형을 NACA0009 → 0010 → 0012 로 두껍게
  const MstU=SFa*LtLim*bc/8, IreqSt=5*LtLim*bc**3/(384*CF.E_tube*0.01*bc);
  // 두께비 후보 중 처짐 기준을 만족하는 가장 가벼운 스파 (같으면 얇은 익형), 솔리드봉은 밀도 1.6 반영
  /* rev3: NACA 0012 고정 (핀↔수평판 굽힘 R 이 같은 단면, REQUIREMENTS 0010~0012) */
  const lightest=(Mu,Ireq,c)=>{ let best=null; for(const tc of [0.12]){ const sp=pickBeam(Mu,Ireq,Math.floor(tc*c-3)); const w=(sp.weak?1e6:0)+sp.A*(sp.rod?1.6/1.55:1)*(1+0.15*(tc-0.09)/0.03);
      if(!best||w<best.w-1e-9) best={tc,sp,w}; } return best; };
  const bS=lightest(MstU,IreqSt,ch), tcS=bS.tc, stabSp=bS.sp;
  const SfOne=hf*(cfr+cft)/2/1e6, FfU=SFa*qD*SfOne*0.8, MfU=FfU*0.45*hf, IreqFin=(FfU/SFa)*hf**3/(3*CF.E_tube*0.02*hf);
  /* rev3.5 (FEA 74b6cb5 D1): 핀 스파는 착지 때 꼬리 윗부분 관성으로 Ø8/6 이 353 MPa (외피 무시) → 최소 Ø10/8 (약 210 MPa, +3 g/개) */
  const FIN_SPAR_MIN_D=10;
  const bF=lightest(MfU,IreqFin,cft), tcF=bF.tc, finSp=(!bF.sp.rod&&bF.sp.D<FIN_SPAR_MIN_D&&FIN_SPAR_MIN_D<=Math.floor(tcF*cft-3))?tubeOf(10,8):bF.sp;
  const afS='NACA 00'+String(Math.round(tcS*100)).padStart(2,'0'), afF='NACA 00'+String(Math.round(tcF*100)).padStart(2,'0');

  /* ---------- 8. 붐 높이·푸셔·모터 ---------- */
  const rB=boomT.D/2;
  const zB=zSad-rB-2;
  const zThr=st[11].zc;                                          // 추력선 = 모터면 중심
  const hMot=Math.max(r5(clamp(0.022*b,25,60)),isLM?ceil5(LM.H+14):0);   // 붐 윗면→프롭면 (모터 높이 + 마운트판·프롭 어댑터 14)
  const zProp=zB+rB+hMot;
  const tS=tcS*ch, tFr=tcF*cfr, tFt=tcF*cft;
  const isPi=I.tail!=='U';
  const zStabUnder=isPi?zB+hf:zB-tS/2, zStabCL=isPi?zB+hf+tS/2:zB, zFinTop=zB+hf;   // rev3.8: zStabUnder = z_m − t_c·c_h/2 (경로식, 붐 z 확정값) = z_B + h_f
  const zm=zB+hf+tS/2, zr=zB+rB;                                 // rev3.8 수평판 가운데 면, 핀 뿌리 (붐 윗면)
  /* 푸셔 프롭 상한 (DECISIONS 2026-10-04 "푸셔 프롭 상한 약 12″로 확대", pusher_layout.md 7장 1번)
     3D 후류 규칙(기본): RpMax = min(yb − rB − 15, [∩] zStabUnder − zThr − 20, (hypot(yb − R, zProp − zThr) − 10)/0.8)
       — 푸셔 후류(축소 반지름 0.8·Rp, 운동량 이론 근사 = 추정)가 뒤 리프트 디스크 최근접점에서 10 mm 떨어짐. 프롭면 x 간격 ≥ 40 은 따로 검사
     2D 규칙(옛, pushRule:'2d'): min(yb − rB − 15, yb − R − 5) — 평면도에서 푸셔 팁이 리프트 디스크 안쪽 끝 안. b 1800 에서 약 8″ (천이 추력 부족) */
  const wakeGap=Math.hypot(yb-R,zProp-zThr);                     // 추력선 축 ↔ 뒤 리프트 디스크 최근접점 (y-z)
  const Rp2D=Math.min(yb-rB-15, yb-R-5);
  const Rp3D=Math.min(yb-rB-15, isPi?zStabUnder-zThr-20:1e9, (wakeGap-10)/0.8);
  const pushRule=I.pushRule==='2d'?'2d':'3d', RpMax=pushRule==='2d'?Rp2D:Rp3D;
  let pushIn=pushReqIn; if(pushIn*IN/2>RpMax) pushIn=floorProp(2*RpMax/IN);
  const pushCut=pushIn<pushReqIn;
  const Rp=pushIn*IN/2;
  const pMotD=isPM&&PM.D?PM.D:rnd(clamp(pushIn*IN*0.165,22,65));   // 푸셔 모터 외경 (AT3520 Φ43 공식, M5020 약 Ø58 [확인 필요], 경험식 10" → 42)
  // 푸셔 전원: 6S 배터리 하나 (DECISIONS 2026-10-05). 12S 모터(M5020 비교용)만 'boost' 승압기를 고를 수 있음
  const pushCells=isPM?(PM.cells>=10&&I.pushSupply==='boost'?12:6):0;
  const pushSupply=isPM&&PM.cells>=10&&I.pushSupply==='boost'?'boost':'shared';
  const pp=isPM?pushPerf(PM,pushIn,pushCells):null;

  /* ---------- 9. 꼬리 높이·조종면 (zStabUnder 등은 위에서 계산) ---------- */
  const zTop=Math.max(isPi?zStabUnder+tS:zFinTop, zProp, zWingTop);
  /* rev3.8 (CR-T1): 승강타 = elevFrac·c_h (가운데 2분할, 서보 nElevServo), 방향타 = rudFrac·핀 평균 시위 (힌지 = TE 와 평행, 시위 일정), 굽힘 R = r5(0.22·c_h) (Q16).
     굽힘 (y-z, 오른쪽 핀): 핀 중심선 = (yb, z_B) 에서 안쪽으로 cant 기운 직선, 수평판 = z_m 수평. 꺾임점 P = (Bfc/2, z_m), 꺾는 각 90° − cant,
     접점 거리 d = Rbend·tan((90° − cant)/2): T1 (핀 쪽) = P − d·(−sin c, cos c), T2 (수평판 쪽) = (Bfc/2 − d, z_m), 중심 C = (Bfc/2 − d, z_m − Rbend). 왼쪽은 y 부호만 반대 */
  const elevC=TAIL.elevFrac*ch, rudC=TAIL.rudFrac*(cfr+ch)/2;   // 옛 rev3.7: 0.30·c_h / 0.40·c_h
  const Rbend=r5(0.22*ch), podD=boomT.D+6, heelR=1.2*podD;      // 핀↔수평판 굽힘 중심선 R, 붐 포드 지름, 뒤꿈치 R (SHAPE R-T8)
  const sC=Math.sin(TAIL.cant*DEG), cC=Math.cos(TAIL.cant*DEG), dBend=Rbend*Math.tan((90-TAIL.cant)/2*DEG), r1=v=>+v.toFixed(1);
  const T1=[r1(Bfc/2+dBend*sC),r1(zm-dBend*cC)], T2=[r1(Bfc/2-dBend),r1(zm)], Cb=[r1(Bfc/2-dBend),r1(zm-Rbend)];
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
  /* 항력 극선 (cdSD7062 위 설명) · 순항 속도 = 최대 비행거리 속도 (V / P_배터리 최대, P = 푸셔 모터·프롭 모델 + 전장 10 W)
     탐색 범위 1.4·Vs (AIRSPEED_MIN 1.3·Vs + 돌풍 여유, sizing C1) ~ 32 m/s. 입력 Vcr > 0 이면 그 값 (DECISIONS 2026-10-05 "비행거리 최대화") */
  const ReF=(V,c)=>V*c/1000/NU;
  /* ---------- 12. 랜딩기어 ----------
     높이: 푸셔 팁 지면 여유 ≥ 30.  'arch' = 동체 배 아래 카본 아치 2개 (CG 앞뒤 대칭, 0.15·L0),
     'legs' = 붐 다리 4개 (rev3.4 기본: 리프트 모터 마운트 바로 안쪽의 PLA 안장 엘보 + 카본 관, 위 8절 LEG)                                   */
  const track=r5(0.18*b);
  const hG=Math.max(r5(0.04*b), ceil5(zbMin-(zThr-Rp-30)));
  const aG=r5(0.15*L0);
  const xg1=Math.max(st[2].x+20,r5(xCG-aG)), xg2=Math.min(st[10].x-10,r5(xCG+aG));
  /* rev3.4 붐 다리 높이: 단단한 착지(수직 1.5 m/s, 운동에너지 ½mv²)에서 붐이 휘어 동체가 내려간 뒤에도 푸셔 팁 ↔ 지면 ≥ LEG.clrMin (추정).
     스프링 = 붐 외팔보(노드 클램프 고정) k = 3EI/a³ 만 — 다리·발·PLA 눌림을 빼서 힘은 크게, 처짐은 작게 보는 쪽 (concepts/boom_legs 와 같은 방법).
     경우: 다리 4개 동시 · 뒤 2개만 · 앞 2개만 → 푸셔 x 에서 내려간 양의 최대. 땅 z = 5 mm 단위로 내림. 다리 관 길이 = 소켓 위끝(붐 아래 − sockTop) ~ 발 소켓 바닥(땅 + footT) */
  const legT=tubeOf(LEG.tube[0],LEG.tube[1]);
  const EIb=CF.E_tube*boomT.I, aLF=xTube-xLegF, aLR=xLegR-xRear, kLF=3*EIb/aLF**3, kLR=3*EIb/aLR**3;
  const Ekin=0.5*mV*LEG.vSink*LEG.vSink*1000;                       // N·mm
  const dropOf=k=>{const a=0.5*k, bq=-mV*G; return (-bq+Math.sqrt(bq*bq+4*a*Ekin))/(2*a);};
  const d4=dropOf(2*kLF+2*kLR), dR2=dropOf(2*kLR), dF2=dropOf(2*kLF), fPush=clamp((xPP-xLegF)/(xLegR-xLegF),0,1);
  const dropPush=Math.max(d4, dR2*fPush, dF2*(1-fPush));
  const FlegHard=Math.max(kLF*d4,kLR*d4,kLR*dR2,kLF*dF2);
  const zGlegs=Math.floor(((zThr-Rp)-LEG.clrMin-dropPush)/5)*5;
  const zG=legsOn?zGlegs:zbMin-hG;
  const zSockTop=zB-rB-LEG.sockTop, Lleg=rnd(zSockTop-(zG+LEG.footT)), LlegCant=(zSockTop-LEG.sock)-zG;
  /* rev3.6 (통합 담당 2026-10-09, 공력 담당 design/analysis/aero_report.html 9절 · aero_summary 'computeDesign 수정 요청 1'): 붐 다리 항력 면적 = CAD 모양 (rev3.5 엘보 보스 R16 · 클램프 몸 · 발 보스)
     f = 4·(CD관 · A관 + kS · (0.9 · A엘보 + 0.8 · A발))  (Hoerner 아임계 원기둥 Re 약 2.6e4 · 짧은 뭉툭한 물체, 추정 — 범위 0.0181~0.0262 m² @ b 2050 맨 다리)
       L노출 = 소켓 아래 외팔 길이 − (발 두께 + 발 소켓 + 2)   (발 보스 위끝 = 땅 + footT + footSock + 2)
       A엘보 = 2·bossR·(sock − coneH)  [소켓 보스]  + (bossR + clampW/2 − 1)·(coneH − (lowBelow − sockTop) + 0.5)  [원뿔]
             + clampW·(r붐 + lowBelow + flangeT) + 캡 아치 활꼴 (반경 r붐 + capTop, 현 높이 flangeT) − π·r붐²  [안장 클램프, 붐 원 제외 — 붐은 fParts.boom]
       A발 = footD·footT + ((footD − 4)/2 + footBossR)·footCone + 2·footBossR·(footSock − 4)
     legFair (rev3.6 기본 1, DECISIONS 2026-10-09 위임 결정 — SITL S7: 맨 다리는 21 V 에서 천이 못 끝냄): 관 = 덮개 (A = fairT·(L노출 − 1), CD fairCD), 엘보·발 = 부분별 CD (LEG.partCD, rev3.6c).
       0 = 맨 다리 (A = D·L노출, CD 1.0, kS 1). 무게 = printPlan 'gear' 에 CADCAL.legFairG (CAD 실측 덮개 4 + 다듬기 몫). 옛 rev3.4b 식 (소켓 벽 3 mm, 보스·클램프 몸 빠짐) 0.0190 m² 는 없앰. */
  const legFairOn=legsOn&&(I.legFair===undefined?true:(+I.legFair||0)>0);
  const legDrag=(()=>{ if(!legsOn) return null; const Lexp=Math.max(0,LlegCant-(LEG.footT+LEG.footSock+2)), D=LEG.tube[0], rb=boomT.D/2, rc=rb+LEG.capTop, h=LEG.flangeT;
    const seg=h<rc?rc*rc*Math.acos(h/rc)-h*Math.sqrt(rc*rc-h*h):0;
    const At=D*Lexp/1e6, Afair=LEG.fairT*Math.max(0,Lexp-1)/1e6;
    const Aboss=2*LEG.bossR*(LEG.sock-LEG.coneH)/1e6, Acone=(LEG.bossR+LEG.clampW/2-1)*(LEG.coneH-(LEG.lowBelow-LEG.sockTop)+0.5)/1e6,
          Aclamp=(LEG.clampW*(rb+LEG.lowBelow+LEG.flangeT)+seg-Math.PI*rb*rb)/1e6, Ae=Aboss+Acone+Aclamp;
    const AfDisc=LEG.footD*LEG.footT/1e6, AfTail=(((LEG.footD-4)/2+LEG.footBossR)*LEG.footCone+2*LEG.footBossR*(LEG.footSock-4))/1e6, Af=AfDisc+AfTail;
    const P=LEG.partCD, fParts_={fair:4*LEG.fairCD*Afair,bossTail:4*P.bossTail*Aboss,cone:4*P.cone*Acone,clamp:4*P.clamp*Aclamp,footDisc:4*P.footDisc*AfDisc,footTail:4*P.footTail*AfTail};
    const fFaired=Object.values(fParts_).reduce((s,v)=>s+v,0), fBare=4*(1.0*At+0.9*Ae+0.8*Af);   // 맨 다리: 관 CD 1.0, 엘보 0.9, 발 0.8
    return {Lexp:+Lexp.toFixed(1),At,Afair,Ae,Af,Aboss,Acone,Aclamp,AfDisc,AfTail,fair:legFairOn,f:legFairOn?fFaired:fBare,fBare,fFaired,fFairParts:fParts_,fairT:LEG.fairT,fairC:LEG.fairC,fairCD:LEG.fairCD,partCD:LEG.partCD}; })();
  const LboomEst=(xs+ch)-(xf-35), Shor=bc*ch/1e6, Sver=hf*(cfr+cft)/1e6;
  const fParts={fus:0.0055*1.1*Math.PI*(Wf+Hf)/2*L*0.8/1e6, boom:2*0.0045*1.1*Math.PI*boomT.D*LboomEst/1e6, tail:0.012*(Shor+Sver),
    liftMot:4*0.0015, liftProp:4*0.0008*(liftIn/16)**2, gear:legsOn?legDrag.f:0.003*b/1800, misc:0.001};
  const fPar=1.10*Object.values(fParts).reduce((a,v)=>a+v,0), eOsw=0.80;
  const dragAt=(V,m,clCap)=>{ const q=0.5*RHO*V*V; let CL=m*G/(q*Sm2); if(clCap) CL=Math.min(CL,clCap);
    const cdw=cdSD7062(CL,ReF(V,MAC)), Di=q*Sm2*CL*CL/(Math.PI*eOsw*AR); return {D:q*Sm2*cdw+q*fPar+Di,CL,cdw,Di,q}; };
  const P_AV=10;                                                  // 전장 평균 전력 W (FC·GPS·수신기·텔레메트리 5 W + 서보 평균, 추정)
  const ppRange=pp, etaBoostR=pushSupply==='boost'?BOOST_ETA:1;
  const pPropAt=(V,m)=>{ const Dg=dragAt(V,m||mV).D; if(ppRange){ const r=ppRange.Pel(V,Dg); return r.ok?r.P/etaBoostR:Infinity; } return Dg*V/(0.60*0.80); };
  const pTotAt=(V,m)=>pPropAt(V,m)+P_AV;
  const Vlo=Math.max(1.4*Vs_v,8), Vhi=32;                        // 하한 1.4·Vs = AIRSPEED_MIN(1.3·Vs) + 돌풍 여유 (sizing C1)
  const scan=(fn,better)=>{ let bv=NaN,bf=NaN; const look=(a,b2,st)=>{ for(let V=a;V<=b2+1e-9;V+=st){ const f=fn(V); if(isFinite(f)&&(isNaN(bf)||better(f,bf))){bf=f;bv=V;} } };
    look(Vlo,Vhi,0.5); if(isFinite(bv)) look(Math.max(Vlo,bv-0.5),Math.min(Vhi,bv+0.5),0.05); return {V:bv,f:bf}; };
  const rngS=scan(V=>V/pTotAt(V),(a,b2)=>a>b2), endS=scan(V=>pTotAt(V),(a,b2)=>a<b2), ldS=scan(V=>mV*G/dragAt(V,mV).D,(a,b2)=>a>b2);
  const Vrange=isFinite(rngS.V)?rngS.V:1.4*Vs_v, Vend=isFinite(endS.V)?endS.V:Vrange;
  const Vcr=(+I.Vcr>0)?+I.Vcr:Math.round(Vrange*10)/10, Vtr=1.3*Vs_v;        // 순항 = 최대 비행거리 속도, 천이 완료 1.3Vs
  const CLcr=2*mV*G/(RHO*Vcr*Vcr*Sm2), alphaF=CLcr/(aw*DEG)-(iEff-aL0), epsCr=deps*CLcr/(aw*DEG);
  const hCG=(xCG-xLE)/MAC, lt=xs+0.25*ch-xCG, VhC=Sht*lt/(S*MAC);
  const CLtReq=(cmW+CLcr*(hCG-(0.25-dFus)))/(etaT*VhC);
  const itExact=CLtReq/(at*DEG)-alphaF+epsCr, itStab=0;         // 도면 값 0°, 계산값은 참고 표시
  const CL0=aw*(iEff-aL0)*DEG, Vlevel=Math.sqrt(2*mV*G/(RHO*Sm2*CL0)), VlevelP=Math.sqrt(2*mP*G/(RHO*Sm2*CL0));
  const re={macVs:ReF(Vs_v,MAC),tipVs:ReF(Vs_v,ct),macCr:ReF(Vcr,MAC),stabVs:ReF(Vs_v,ch),stabCr:ReF(Vcr,ch)};
  const WCL=mV*1000/Math.pow(S/1e4,1.5);                         // 날개 큐브하중 g/dm³ (≈ oz/ft³)
  const cgFwd=xLE+(NPf-0.22)*MAC, cgAft=xLE+(NPf-0.08)*MAC, cgHov=0.05*dArm;
  // 비행 CG 목표: 30 % MAC(모터 배치 기준 xCG)가 정안정 허용 범위보다 앞이면 범위 앞끝 +3 mm 로 (호버 ±cgHov 안). 모터 배치는 xCG 그대로.
  const xCGfly=rnd(Math.min(Math.max(xCG,cgFwd+3),cgAft,xCG+cgHov));

  /* ---------- 11. 붐 길이·노드 ---------- */
  const xB0=xf-35, xB1=xFinTE, Lboom=xB1-xB0;

  /* (12. 랜딩기어 높이 계산은 rev3.4b 에서 항력 극선 앞 (10절 순항 위) 으로 옮김 — 다리 항력이 다리 길이를 씀) */
  const legs={x:[xLegF,xLegR],y:yb,h:Lleg,hBoom:rnd((zB-rB)-zG),tube:legT,clampL:LEG.clampL,gap:LEG.gap,sock:LEG.sock,sockTop:LEG.sockTop,
    footT:LEG.footT,footSock:LEG.footSock,clrMin:LEG.clrMin,vSink:LEG.vSink,mu:LEG.muSide,zSockTop,Lcant:+LlegCant.toFixed(1),
    arm:[+aLF.toFixed(1),+aLR.toFixed(1)],k:[+kLF.toFixed(2),+kLR.toFixed(2)],FfootU:+FfootU0.toFixed(1),bossR:LEG.bossR,fea:FEA,
    fair:legFairOn,fairT:LEG.fairT,fairC:LEG.fairC,drag:legDrag,cadDims:{clampW:LEG.clampW,lowBelow:LEG.lowBelow,flangeT:LEG.flangeT,capTop:LEG.capTop,coneH:LEG.coneH,footD:LEG.footD,footBossR:LEG.footBossR,footCone:LEG.footCone},
    sigLand:[+(MlandF/boomT.Z).toFixed(1),+(MlandR/boomT.Z).toFixed(1)],
    hard:{d4:+d4.toFixed(1),dRear2:+dR2.toFixed(1),dFront2:+dF2.toFixed(1),dropPush:+dropPush.toFixed(1),Fleg:+FlegHard.toFixed(0),
      sigBoom4:+(Math.max(kLF*d4*aLF,kLR*d4*aLR)/boomT.Z).toFixed(0),sigBoom:+(Math.max(kLF*d4*aLF,kLR*d4*aLR,kLR*dR2*aLR,kLF*dF2*aLF)/boomT.Z).toFixed(0),
      sigLegSide:+(LEG.muSide*FlegHard*LlegCant/legT.Z).toFixed(0),Pcr:+(Math.PI**2*CF.E_tube*legT.I/(2*LlegCant)**2).toFixed(0)}};

  /* ---------- 13. 내부 배치 (배터리 베이는 무게예산 계산 뒤에 확정) ---------- */
  const cgRange=r5(0.06*L0);
  /* rev3.8 넓은 해치 (CR-H1 · CR-H2, DECISIONS 2026-10-11) — 계산기·설명서·CAD (fus_common.hatch_span/hatch_panels/latch_sites) 의 해치 원천 (계획서 B-0).
     x1 = 기수 지붕 덧판 (x 6~12.6) 뒤 + A 앞 끼움 혀 시작 = 7 (기수 단면 비례가 날개폭과 무관해서 상수), x2 = 날개 앞전 − 25 (Mugin 비율 0.43~0.58, 앞 여유 25~70),
     옆 이음선 z 20 (어깨선 아래), 두 장 A·B 경계 cut = 코 분할선 (= iface_wing_fus.nose_cuts()[0]: 센터바디 앞끝 ≈ xLE − 0.8 를 ≤ 236 같은 길이로 — fus_common 이 CAD 값과 비교).
     개구부 (둘레 턱 안) x 30 ~ x2 − 5 (뒤 턱 x2 − 5 ~ x2 + 3). 걸쇠 2개 = B 앞쪽 좌우: x = cut + 분할선 금지 20 + 6 (보스 반경 4 + 여유 2).
     옛 rev3.7 해치 (칼선 홈 → 한 장, 나사 4) = hatchOld (호환, 그림·설명서 담당이 옮길 때까지) */
  const xC0est=xLE-0.8, nNoseSeg=Math.max(1,Math.ceil(xC0est/236)), hatchCut=Math.round(xC0est/nNoseSeg*10)/10;
  const hatch={x1:7.0,x2:rnd(xLE-25),seamZ:20,panels:['A','B'],cut:hatchCut,screwZ:20+5.5,ledge:{w:3.5,t:1.6},open:{x1:30,x2:rnd(xLE-25)-5},
    latch:{x:+(hatchCut+26).toFixed(1),n:LATCH38.n,zKeeper:20+5,zBody:+(20+5-LATCH38.pitchC).toFixed(1),product:LATCH38.name,protrude:LATCH38.protrude},
    fix:'구입 토글 걸쇠 2 (B 앞쪽 좌우) + A 앞 기수 지붕 밑 혀 + A 뒤 B 앞 가장자리 밑 겹침 혀',src:'CR-H1·CR-H2, concepts/wide_hatch'};
  const hatchOld={x1:xFr(0.13),x2:xLE-10};
  /* rev3.8 전자장비 칸 (CR-E1, Q20 위임 DECISIONS 2026-10-11) — 넓은 해치 바로 밑, 배터리 옆 벽에 세움 (조사 B안). y + = 오른쪽.
     벽 안쪽 기준 yWall = 반폭 − 9 (외피 0.45 + 걸쇠 인서트 보스 깊이 6 + 여유 2.5). 앞끝 avX0 = 걸쇠 x + 12 (보스 x ±8.25 뒤).
     폰 홀스터 = 오른쪽 벽, 개구부 뒤끝까지 (위로 뽑음), z 위끝 = 이음선 + 3. STM32 보드·수신기·푸셔 ESC = 왼쪽 벽. 수신기 z2 ≤ 이음선 − 3 (H2).
     fc = rev3.7 FC 판 자리 (날개 밑, 합친 중앙 조각) — rev3.8 에서는 비움 (호환 키, 동체 담당이 판을 지울 때까지). 무게는 mcu·phone 자리로 */
  const yWall=Wf/2-9, avX0=rnd(hatch.latch.x+12), openX2=hatch.open.x2, hs=AVI38.phone.holster;
  const comp={
    fc:{x1:rnd(xCG-0.07*L0),x2:rnd(xCG+0.07*L0),z1:rnd(0.20*Hf),z2:rnd(0.30*Hf),legacy:'rev3.7 FC 판 자리 — rev3.8 비움 (CR-E1)'},
    bat:{x1:0,x2:0,z1:0,z2:rnd(0.12*Hf)},
    phone:{x1:openX2-hs[0],x2:openX2,y1:rnd(yWall-hs[1]),y2:rnd(yWall),z1:hatch.seamZ+3-hs[2],z2:hatch.seamZ+3,side:'R (+y)',g:AVI38.phone.pkgG,name:AVI38.phone.name},
    mcu:{x1:avX0,x2:avX0+AVI38.mcu.L,y1:-rnd(yWall+3),y2:-rnd(yWall+3)+AVI38.mcu.T,z1:-25,z2:11,side:'L (−y)',g:AVI38.mcu.g,name:AVI38.mcu.name},
    rx:{x1:avX0+60,x2:avX0+90,y1:-rnd(yWall+3),y2:-rnd(yWall+3)+10,z1:-5,z2:hatch.seamZ-5,side:'L (−y)',name:AVI38.rx.name},
    esc:{x1:openX2-70,x2:openX2,y1:-rnd(yWall+4),y2:-rnd(yWall+4)+15,z1:-45,z2:-10,side:'L (−y)',note:'rev3.8: 해치 밑으로 옮김 (옛 꼬리콘 xFr 0.80~0.90) — 배터리선 짧게, 모터 3상선 연장'},
    gps:{x:rnd(xLE+0.55*cr),h:r5(clamp(0.035*b,40,90))},
    pay:{x1:rnd(0.03*L0),x2:rnd(0.13*L0)}
  };
  const bolts=[[xLE+0.12*cr,0.3*Wf],[xLE+0.70*cr,0.3*Wf]].map(p=>[rnd(p[0]),rnd(p[1])]);

  /* ---------- 14. 출력 분할 (프린터 Z − 6, 노드블록·서보·스파 끝·기어·볼트 자리를 피함) ---------- */
  const PR=I.printer==='custom'?{name:'사용자 지정',X:I.bedX,Y:I.bedY,Z:I.bedZ,enc:false,hard:false}:(PRINTERS[I.printer]||PRINTERS.x1c);
  const segMax=Math.min(PR.Z-6,PART_MAX), yA1=rnd(Math.max(0.40*b/2,yb+wBlk/2+3)), yA2=rnd(0.93*b/2), ymS=(yA1+yA2)/2;   // rev3: 보조익 안쪽 끝은 노드블록 바깥면 + 3 (iface_split)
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
    rearDiskFin:(xFinLE)-(xr+R), diskLR:2*yb-2*R, diskFR:2*dArm-2*R, pushBoom:yb-rB-Rp, pushDisk:(yb-R)-Rp, pushWake:wakeGap-0.8*Rp,
    pushGround:(zThr-Rp)-zG, pushGroundHard:(zThr-Rp)-zG-(legsOn?dropPush:0), fusGround:zbMin-zG, stabPush:zStabUnder-(zThr+Rp), standoff:xPP-L
  };

  Object.assign(D,{
    wing:{b,bc,yb,so,cr,ct,lam,S,Sdm2:S/1e4,AR,MAC,yMAC,yAC,xLE,xTE:xLE+cr,xTEtip:xLE+ct,xTube,xRear,inc0,incTip,dih,zTube0,zSad,padLE,zWingTop,chord,incAt,zTubeAt,sec,
      ail:{y1:yA1,y2:yA2,hinge:0.75,ym:ymS},cuts:{c:cutsC,o:cutsO},Sreq,CLe,wingLimit,bRec},
    fus:{L,L0,ext,W:Wf,H:Hf,st,wAt,ztAt,zbAt,zSad,xSad0,xBel0,xBel1,zbMin,hatch,hatchOld,bond:BOND38,bay:{x1:0,x2:0},cgRange,comp,bolts,cuts:cutsF,
      gear:{type:I.gear==='legs'?'legs':'arch',track,x1:xg1,x2:xg2,h:hG,zG,legs},mount:{x:L,zc:zThr,standoff:xPP-L,gMot}},
    aero:{legDrag,Vs_v,Vs_p,WL_v,WL_p,xCG,xACw,aw,at,deps,etaT,dFus,NPf,xNP,SM,Vh,Vv,VvCos2,VhRef,lh,lv,iEff,Vcr,Vtr,Vrange,Vend,VLDmax:ldS.V,LDmax:ldS.f,fPar,fParts,eOsw,dragAt,pPropAt,pTotAt,P_AV,Vlo,CLcr,alphaF,itExact,itStab,Vlevel,VlevelP,re,WCL,cgFwd,cgAft,cgHov,xCGfly},
    tail:{type:isPi?'pi':'U',xs,xsShift,xs0:ceil5(xLE+3.30*MAC),ch,cv,Rbend,podD,heelR,finSweepDeg,bs:bc,Sht,ARt,Vh,lh,hf,cfr,cft,xFinLE,xFinTE,Sv,Vv,lv,tS,tFr,tFt,tcS,tcF,afS,afF,zStabUnder,zStabCL,zFinTop,elevC,rudC,stabRod,finRod,stabSp,finSp,xStabRod,jointL,cuts:cutsS,
      /* rev3.8 GV293식 (CR-T1) 새 키 — 옛 키는 그대로 (계획서 H4). T1·T2·C = 오른쪽 굽힘 [y, z] */
      cant:TAIL.cant,swLE:TAIL.swLE,swTE,swTE0:TAIL.swTE0,X0,Bfc,zm,zr,T1,T2,C:Cb,dBend,elevFrac:TAIL.elevFrac,rudFrac:TAIL.rudFrac,nElevServo:TAIL.nElevServo,ySvE:TAIL.ySvE,
      VhRef,VhOld,VvCos2,VvT,it:tailIt,old:{xs:xsOld,ch:chOld,hf:hfOld,cfr:cfrOld,Vh:VhOld}},
    boom:{OD:boomT.D,t:boomT.t,ID:boomT.d,tube:boomT,r:rB,y:yb,z:zB,x0:xB0,x1:xB1,L:Lboom,M:Mboom,MbF,MbR,sig:boomT.sig,tilt:tiltB(boomT),fn:fnB(boomT),fn0:fnB(boomT)/KNODE,KNODE,nHov,nMax:nMaxR,mTip:mMot,aF,aR,aT,LtLim,
      nodes:[{n:'N1 앞 리프트모터 마운트',x:xf},{n:'N2 붐 리브 앞 클램프 (주스파)',x:rnd(xTube)},{n:'N3 붐 리브 뒤 클램프 (뒤스파)',x:rnd(xRear)},{n:'N4 뒤 리프트모터 마운트',x:xr},{n:'N5 붐-핀 조인트블록',x:rnd(xFinTE-jointL)}]},
    lift:{inch:liftIn,R,D:2*R,reqIn:DliftReq,geoIn,geoFail,rho:rhoBoom,rhoMax:RHO_BOOM_MAX,boomRule,ybRule,dzRule,wakeConflict,d:dArm,d0,dMinRear,dMinFront,xf,xr,zProp,hMot,motorD,Thov,Tmax:TmaxEach,Tlow:TlowEach,Imax:ImaxEach,ImaxFull,ct:ctLift,
      Treq:TreqEach,Tkv:TkvEach,Trated:TratedEach,TW:4*TmaxEach/(mV*G),TWlow:4*TlowEach/(mV*G),
      motor:LM,motorKey:LM===LIFT_MOTORS.generic?'generic':I.liftMotor,isLM,cells:liftCells,propRef:LM.propRef,propRec:LM.propRec||null,
      propCut:isLM&&liftIn<(LM.propRec?LM.propRec[0]:LM.propRef),overV:isLM&&liftCells>(LM.cellsMax||99),DL:Thov/(Math.PI*(R/1000)**2)},
    push:{inch:pushIn,R:Rp,reqIn:isPM?pushReqIn:DpReq,x:xPP,standoff:pStand,motorL:isPM&&PM.L?PM.L:null,z:zThr,T:isPM?pp.T0:Tpush,motorD:pMotD,RpMax,Rp2D,Rp3D,rule:pushRule,wakeGap,cut:pushCut,
      motor:PM,motorKey:isPM?I.pushMotor:'generic',isPM,cells:pushCells,supply:pushSupply,perf:pp,propName:isPM?pp.n:pushIn+'″'},
    spar:{nU,nLim,SF:SFa,sigA,VD,qD,Mjoin,Mroot,outer:spO,centre:spC,yEnd,LenO,LenC,insO,insC,pOsock,wBlk,lBlk,xBlk0,xBlk1,rearRod,rearT,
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
  /* ---- (a) 중앙 스파 회전 고정 + 노드 비틀림 (감사 structure 4) ----
     호버 피치 조종: 앞 모터 최대, 뒤 모터 호버 → 붐 1개 피치 모멘트 (Tmax−Thov)·d, 그 절반을 동체 포드가 스파로 받음 (가정)
     M_t = 0.5·(Tmax−Thov)·d (제한), ×1.5 극한.  스파 비틀림 τ = M_t,u·(D/2)/J ≤ 100 MPa (롤랩 ±45°)
     회전 고정 핀(M3 반경 볼트) 1개: F = M_t,u / D (튜브 두 벽에서 짝힘) → 카본 벽 지압 F/(3·t) ≤ 150 MPa, PLA 보스 지압 F/(3·L_b) ≤ 15 MPa
     노드 비틀림각 θ = M_t / [ (G·J_스파 + 0.5·GJ_외피)/L + s²·k_짝힘 ],  G 15 GPa(롤랩), 외피 Bredt GJ = 4A²G_PLA·t/둘레 (이음 유격 50 % 감소)
       L = 노드 안쪽 면 ~ 동체 스텁(y = W/2+39) 사이,  k_짝힘 = 주스파·뒤튜브 외팔 굽힘 강성 직렬 (3EI/L³)                                  */
  const Gt=15000, Gpla=1300, tSkin=skinT(W.b);
  const ML=S.centre, Jc=Math.PI*(ML.D**4-ML.d**4)/32;
  const MtN=0.5*Math.max(0,L.Tmax-L.Thov)*L.d, MtNu=SFa*MtN;
  const tauC=MtNu*(ML.D/2)/Jc;
  const Lt=Math.max(60,W.yb-S.wBlk/2-(F.W/2+39));                   // 노드 안쪽 면 ~ 동체 스텁(1.8 m: y ±104)
  const Abox=AF_AREA*W.cr*W.cr, GJskin=4*Abox*Abox*Gpla*tSkin/(AF_PER*W.cr);
  const kS=3*CF.E_tube*ML.I/Lt**3, kR=3*CF.E_tube*S.rearT.I/Lt**3, kCouple=sRib*sRib/(1/kS+1/kR);
  const kTheta=(Gt*Jc+0.5*GJskin)/Lt+kCouple, thetaN=MtN/kTheta*180/Math.PI;
  const tC=(ML.D-ML.d)/2, Fpin1=MtNu/ML.D;
  const nPinC=Math.max(1,Math.ceil(Fpin1/(150*3*tC))), FpinE=Fpin1/nPinC;
  const LbPin=Math.max(6,Math.ceil(FpinE/(3*CF.pPrint)));          // 핀 하나가 PLA 를 누르는 보스 길이 mm
  /* ---- (b) 붐 관통 볼트 클램프 (감사 structure 3: 마찰 클램프만으로는 크리프로 붐이 돎) ----
     붐 축 회전 토크 = 모터 반토크 Q = P_축/ω  (P_축 = T^1.5/√(2ρA)/FM 0.55, ω = 2π·n_max) ×2 (같은 붐 두 모터, 요 조종 시 같은 방향)
                      + 3° 바깥 기울임 추력 × 프롭면 높이 ×2.   ×1.5 극한
     관통 M3 1개: F = M/OD → 카본 벽 지압 F/(3·t) ≤ 150 MPa, 볼트 전단 F/5.03 ≤ 200 MPa(A2-70), PLA 클램프 지압 F/(3·3.5) ≤ 15 MPa  */
  const A1=Math.PI*(L.R/1000)**2, Pshaft=L.Tmax**1.5/Math.sqrt(2*RHO*A1)/0.55, Qm=Pshaft/(2*Math.PI*B.nMax)*1000;   // N·mm
  const MtBoom=SFa*2*(Qm+L.Tmax*Math.sin(3*DEG)*(L.zProp-B.z));
  const Fbb=MtBoom/B.OD, sigBrCF=Fbb/(3*B.t), tauBolt=Fbb/5.03, sigBrPLA=Fbb/(3*3.5);
  const nThru=Math.max(1,Math.ceil(Math.max(sigBrCF/150,sigBrPLA/CF.pPrint)));
  /* ---- (c) 붐 1차 굽힘 vs 회전수 (감사 structure 2) ----
     1P 가 0 → n_max 로 올라가며 f_n 을 지나는 스로틀 u_x ≈ f_n/n_max (rpm ∝ 스로틀 근사).
     u_x < Q_M_SPIN_MIN(약 0.15) 이면 지상 아이들에서만 지나감(양호). 호버 1P 와 ±25 % 이내, 2P(블레이드 통과)와 ±15 % 이내면 공진 위험 */
  const fn=B.fn, uCross=fn/B.nMax, r1=B.nHov/fn, r2=2*B.nHov/fn;
  const resOK=(r1>=1.25||r1<=0.8)&&Math.abs(r2-1)>0.15;
  return {sRib,R2,R3,MtWing,nBoltClamp,FboltWing,FfootU,armG,MgU,wG,tG,nBoltGear,tFw,sockS,sockF,
    MtN,MtNu,tauC,Lt,GJskin,kCouple,kTheta,thetaN,Fpin1,nPinC,FpinE,LbPin,tSkin,
    Pshaft,Qm,MtBoom,Fbb,sigBrCF,tauBolt,sigBrPLA,nThru,uCross,r1,r2,resOK,
    gO:g(S.outer,S.LenO),gC:g(S.centre,S.LenC),gRear:g(S.rearT,0.9*W.b),gBoom:g(B.tube,B.L),gStab:g(T.stabSp,T.bs+2*T.tFt),gFin:g(T.finSp,T.hf+sockF),
    MtBoomTail:S.FfU*(0.45*T.hf+B.r)};
}

/* =====================================================================
   3D 프린트 분할·재료·무게 계획  printPlan(D, P)
   모든 값이 b·무게에 따라 자동 계산. 무게는 추정치(±20 %), 출력시간은 대략치.
   ===================================================================== */
/** 출력 외피 두께(단일벽) mm: 노즐 0.4 → 최소 0.42, 큰 기체는 조금 두껍게 (감사 sizing 5: 최소 두께 효과) */
const KFUS=1.4;   // 동체 외피 평균 두께 / 단일벽 (단일벽 + 해치 둘레·이음부 2줄)
/* 출력물 무게 보정계수: 부피×밀도 모델에 없는 인서트 보스·나사 패드·이음 플랜지·혀를 한꺼번에 반영.
   CAD 추정 추세(2026-10-04, 일반 PLA 기준 출력물 약 1.7 kg @ b 1800)에 맞춤. 시편 저울값이 나오면 다시 맞출 것 */
const KCAL=1.11;
//   // 동체 외피 평균 두께 / 단일벽 (단일벽 + 해치 둘레·이음부 2줄)
function skinT(b){ return +Math.min(0.60,Math.max(0.42,0.42+0.10*(b-1800)/1000)).toFixed(2); }
function printPlan(D,P){
  const W=D.wing,F=D.fus,T=D.tail,B=D.boom,S=D.spar,L=D.lift,X=D.struct,b=W.b;
  const Zu=Math.min(P.Z-6,PART_MAX);                                             // 세워 출력하는 조각 최대 높이 (240 규칙)
  const tW=skinT(b);                                                             // 날개·꼬리 외피 (일반 PLA 단일벽)
  const tF=+(KFUS*tW).toFixed(2);                                                // 동체 외피 (단일벽 + 국부 2줄 → 평균 1.4배)
  const cC=W.cuts.c, cO=W.cuts.o, ym=W.ail.ym, wSv=12;
  const allO=[W.yb].concat(cO.cuts), chO=allO.map(y=>chordPieces(W.chord(y),0.14*W.chord(y),P));
  const chC=chordPieces(W.cr,0.14*W.cr,P);
  const nWingMain=cC.n*Math.max(1,chC.n)+2*chO.reduce((s,q)=>s+Math.max(1,q.n),0);
  const ailLen=W.ail.y2-W.ail.y1, cA=smartCuts(W.ail.y1,W.ail.y2,Zu,[[ym-wSv-10,ym+wSv+10]]);
  const cF=F.cuts, xb=F.bolts.map(q=>q[0]);
  const fusFit=fitsStraight(F.W,F.H,P), fusHalves=fusFit?1:2;
  const cS=T.cuts;
  const finH=T.hf-(B.r+2), cFin=smartCuts(0,finH,Zu,[]);
  const fitStab=fitsStraight(T.ch,T.tS,P), fitFin=fitsStraight(T.cfr,T.tFr,P);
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
  /* rev3: 착륙장치 아치도 일반 PLA (REQUIREMENTS "착륙장치도 PLA"). 카본판과 같은 굽힘 강성 → 두께 × (E_CF 50 / E_PLA 3.5)^(1/3) ≈ 2.43 (추정) */
  /* rev3.4 붐 다리: 출력물 = 안장 엘보 4 (두 반쪽, 길이 clampL, 폭 45, 붐 지름 + 9 높이 − 붐 구멍 + 다리 소켓 보스 R bossR (rev3.5 16, 옛 12.5)) + 발 4 (Ø36 × footT + 소켓 보스). 꽉 찬 외형 부피 → CADCAL.k.gear 로 보정 */
  const LG=F.gear.legs, rBo=B.OD/2+0.1, rSk=LG.tube.D/2+0.1;
  const rBs=LG.bossR||12.5, vElbow=LG.clampL*45*(2*B.OD/2+9)-Math.PI*rBo*rBo*LG.clampL+Math.PI*(rBs*rBs-rSk*rSk)*LG.sock+Math.PI*rBs*rBs*14;
  const vFoot=Math.PI*18*18*LG.footT+Math.PI*(12.5*12.5-rSk*rSk)*(LG.footSock+2);
  const PLA_GEAR_T=2.43, vGear=F.gear.type==='arch'?2*X.wG*(X.tG*PLA_GEAR_T)*(F.gear.track+2*F.gear.h)/1000:4*(vElbow+vFoot)/1000;
  const parts=[
    {k:'wing',n:'주익 (중앙 '+cC.n+'조각, 외측 '+cO.n+'조각×2'+(chC.n>1?', 시위방향 '+chC.n+'분할':'')+') + 보조익 '+cA.n+'조각×2',mat:'PLA',v:vWing,q:nWingMain+2*cA.n,how:'안쪽(긴 시위) 면을 베드에 세워서'},
    {k:'fus' ,n:'동체 외피 '+cF.n+'조각'+(fusHalves>1?' × 좌우 반쪽':'')+' (rev3.8: 조각끼리 접착 · 해치 A·B 따로)',mat:'PLA',v:vFus,q:cF.n*fusHalves,how:'분할면을 베드에, 코 쪽이 위'},
    {k:'stab',n:'수평꼬리 '+cS.n+'조각 + 승강타 '+cS.n+'조각',mat:'PLA',v:vStab,q:2*cS.n,how:'분할면을 베드에 세워서, 브림 8 mm'},
    {k:'fin' ,n:'수직꼬리 2장 ('+cFin.n+'조각/장) + 방향타 2',mat:'PLA',v:vFins,q:2*(cFin.n+1),how:'뿌리면을 베드에 세워서'},
    {k:'fin2',n:'동체 내부 링 프레임·배터리 트레이·기어 하드포인트·너트블록',mat:'PLA',v:vFusIn,q:cF.cuts.length+gx.length+1+2+xb.length,how:'평평하게 눕혀서'},
    {k:'node',n:'붐 리브(노드블록) ×2 (스파 소켓 + 앞·뒤 붐 클램프 일체, 길이 '+S.lBlk+')',mat:'PLA',v:vNode,q:2,how:'날개폭(y) 방향이 베드 평면에 놓이게 (구멍 위쪽 45° 티어드롭)'},
    {k:'fj'  ,n:'붐-핀 조인트블록 ×2 (붐 슬리브 '+T.jointL+' + 핀 뿌리 칼라)',mat:'PLA',v:vFinJ,q:2,how:'붐 축이 베드와 평행, 티어드롭 구멍'},
    {k:'fw'  ,n:'푸셔 방화벽 (모터판, '+X.tFw+' mm, 알루미늄 마운트 뒤)',mat:'PLA',v:vFire,q:1,how:'평평하게 눕혀서 100 % 채움'},
    {k:'misc',n:'서보 커버·혼·GPS 마스트 등',mat:'PLA',v:vMisc,q:Math.round(10+4*b/1800),how:'–'}
  ].concat(vGear>0?[F.gear.type==='arch'?{k:'gear',n:'랜딩기어 아치 ×2 (일반 PLA, 카본판과 같은 강성 두께 ×'+PLA_GEAR_T+', 추정)',mat:'PLA',v:vGear,q:2,how:'옆으로 눕혀서, 벽 4 + 채움 40 %'}
     :{k:'gear',n:'붐 다리 안장 엘보 ×4 (두 반쪽, 길이 '+LG.clampL+') + 발 ×4 (일반 PLA)',mat:'PLA',v:vGear,q:12,how:'엘보 분할면을 베드에, 발은 바닥을 베드에 — 벽 4 + 자이로이드 5 %, 소켓·인서트·핀 modifier 100 %'}]:[]);
  parts.forEach(p=>{p.gModel=Math.round(p.v*MAT[p.mat].rho*KCAL);});
  /* rev3.1: 날개 = 꽉 찬 외형 + 벽 + 자이로이드 (GYRO, 슬라이서 보정). 조각 = 합친 중앙 조각 뿌리 끝(stubY) ~ 날개 끝, 조각 ≤ 약 195 mm (CAD: C 182 · 노드 구간 N 156 · 바깥 3 × 194),
     보조익 구간은 고정부 0 ~ 0.75c − 0.6, 보조익 0.75c + 0.6 ~ 1 (힌지 틈 1.2), 스파·뒤 튜브 구멍 부피는 빼고 구멍 벽은 옆넓이에 더함. 노드 클램프 자리 부피는 빼지 않음(보수적) */
  const wingGyro=(()=>{
    if(D.I.wingBuild!=='gyroid') return null;
    const nW=Math.max(1,Math.round(+D.I.wingWalls||1)), fI=+D.I.wingInfill>=0?+D.I.wingInfill:3, fe=fEffGyro(fI), rho=MAT.PLA.rho;
    const yS=GYRO.stubY, y2=b/2, a1=W.ail.y1, a2=W.ail.y2, hg=0.6/W.cr;
    const fx=afClip(0,0.75-hg), ax=afClip(0.75+hg,1), full={area:AF_AREA,per:AF_PER};
    const nPcs=Math.max(1,Math.ceil((y2-yS)/195)), nAilP=cA.n;
    let V=0, Aside=0, Aend=0;
    const seg=(ya,yb_,sec)=>{ if(yb_<=ya) return; const c=W.chord((ya+yb_)/2), L=yb_-ya; V+=sec.area*c*c*L; Aside+=sec.per*c*L; };
    seg(yS,Math.min(a1,y2),full); seg(Math.max(a1,yS),Math.min(a2,y2),fx); seg(Math.max(a2,yS),y2,full);
    const bores=[[S.centre.D+0.2,yS,Math.min(W.yb,S.yEnd)],[S.outer.D+0.2,W.yb,S.yEnd],[S.rearRod+0.2,yS,0.9*y2]];
    bores.forEach(([d,ya,yb_])=>{ const L=Math.max(0,yb_-ya); V-=Math.PI*d*d/4*L; Aside+=Math.PI*d*L; });
    Aend=2*nPcs*AF_AREA*W.cr*W.cr;
    let Va=0, Asa=0; { const c=W.chord((a1+a2)/2), L=(a2-a1)-2*nAilP-3*(nAilP-1); Va=ax.area*c*c*L-Math.PI*1.6*1.6*L; Asa=ax.per*c*L+Math.PI*3.2*L; }
    const AendA=2*nAilP*ax.area*W.cr*W.cr;
    const one=(Vv,As,Ae)=>{ const sh=Math.min(Vv,As*nW*GYRO.tWall+Ae/2*(GYRO.top+GYRO.bottom)*GYRO.tLayer); return {sh,fill:fe*Math.max(0,Vv-sh)}; };
    const m1=one(V,Aside,Aend), m2=one(Va,Asa,AendA);
    const mod=(nPcs*GYRO.modJointCm3+nAilP*GYRO.modAilCm3)*1000*(1-fe);
    const gSide=(m1.sh+m1.fill+m2.sh+m2.fill+mod)*rho/1000;
    return {walls:nW,infill:fI,fEff:+fe.toFixed(4),pieces:nPcs,ailPieces:nAilP,
      gFixed:Math.round(2*(m1.sh+m1.fill)*rho/1000),gAil:Math.round(2*(m2.sh+m2.fill)*rho/1000),gMod:Math.round(2*mod*rho/1000),
      gShell:Math.round(2*(m1.sh+m2.sh)*rho/1000),gInfill:Math.round(2*(m1.fill+m2.fill)*rho/1000),g:Math.round(2*gSide),vSolidCm3:Math.round(2*(V+Va)/1000)};
  })();
  if(wingGyro){ const pw=parts.find(p=>p.k==='wing'); pw.gModel=wingGyro.g; pw.gyro=true; pw.n+=' — 꽉 찬 외형 + 벽 '+wingGyro.walls+'줄 + 자이로이드 '+wingGyro.infill+' % (슬라이서 보정), 노드 구간 포함';
    pw.how='날개폭 방향을 세워서 (Z), 벽 '+wingGyro.walls+' · 위 5 / 아래 3 층 · 자이로이드 '+wingGyro.infill+' %, 혀·패드·보스·너클 modifier 100 %'; }
  /* rev3.3: 출력물 무게 = 부피 모델 × CAD 보정 계수 CADCAL.k (모듈별, 출처·뜻은 CADCAL 주석) + 피토 출력물 (pitot 1).
     printG > 0 이면 그 예산(@ b 2050, 면적 축척)에 보정 모델 비율대로 맞춤 (민감도용). 보정 전 부피 모델 합은 mPrintedModel 로 남김.
     날개가 rev3 셸(wingBuild 'shell')이면 날개 계수는 1 (보정은 gyroid 날개 CAD 로만 했음) */
  const mPrintedModel=parts.reduce((s,p)=>s+p.gModel,0), kb3=(b/REQ3.printRefB)**2;
  const pitotOn=+D.I.pitot===1||D.I.pitot===true;
  parts.forEach(p=>{ const kc=(p.k==='wing')?(wingGyro?kWingCal(wingGyro.infill):1):(CADCAL.k[p.k]||1); p.kCal=+kc.toFixed(3);
    p.gCal=p.gModel*kc+(pitotOn?(p.k==='wing'?CADCAL.pitot.wingG:(p.k==='fus'?CADCAL.pitot.fusG:0)):0); });
  /* rev3.6: 붐 다리 덮개 4 + 엘보·발 다듬기 (legFair) = CAD 실측 그대로 더함 (CADCAL.legFairG, 부피 모델 없음) */
  const legFairG=(F.gear.type==='legs'&&F.gear.legs.fair)?CADCAL.legFairG:0;   // 날개폭 축척 없음 (다리 수·관 지름 같음)
  if(legFairG>0){ const pg_=parts.find(p=>p.k==='gear'); if(pg_){ pg_.gCal+=legFairG; pg_.q+=4; pg_.n+=' + 유선형 덮개 ×4 (벽 1줄 vase, 관 축 키) · 엘보·발 뒤 꼬리 (rev3.6)'; } }
  if(pitotOn){ const pw=parts.find(p=>p.k==='wing'); if(pw) pw.n+=' + 피토 소켓·센서 칸·덮개 2 (CR-P1)'; }
  const mPrintedCal=parts.reduce((s,p)=>s+p.gCal,0);
  const printBudget=+D.I.printG>0?Math.round(+D.I.printG*kb3):0, nonWingBudget=0;
  const kBud=printBudget>0?printBudget/mPrintedCal:1;
  parts.forEach(p=>{p.g=Math.round(p.gCal*kBud); p.fil=Math.round(p.g*1.08); p.h=+(p.g/MAT[p.mat].gph).toFixed(1);});
  /* ---- 카본 (구매품) : [이름, g, x, z, 구분 A=공통 V=VTOL전용] ---- */
  const rodG=(d,len)=>Math.PI*d*d/4*len/1000*1.6;
  const gxm=gx.length?(gx[0]+gx[1])/2:D.aero.xCG;
  const gearC=F.gear.type==='arch'
     ? null   // rev3: 아치는 PLA 출력물 (parts 'gear')
     : ['붐 착륙다리 '+tubeTxt(F.gear.legs.tube)+' 롤랩 ×4, 길이 '+F.gear.legs.h, 4*CF.rhoCF*F.gear.legs.tube.A*F.gear.legs.h, (F.gear.legs.x[0]+F.gear.legs.x[1])/2, F.gear.legs.zSockTop-F.gear.legs.h/2,'A'];   // rev3.4: 아치처럼 공통(A)
  const fracFront=Math.max(0,W.xLE-B.x0)/B.L;
  const carbon=[
    ['붐 '+tubeTxt(B.tube)+' ×2, 길이 '+B.L+' (주익 LE 뒤 부분)', 2*X.gBoom*(1-fracFront), (W.xLE+B.x1)/2, B.z,'A'],
    ['붐 앞 연장부 (VTOL 전용)', 2*X.gBoom*fracFront, (B.x0+W.xLE)/2, B.z,'V'],
    ['중앙 주스파 '+tubeTxt(S.centre)+', 길이 '+S.LenC, X.gC, W.xTube, W.zTube0,'A'],
    ['외측 주스파 '+tubeTxt(S.outer)+' ×2, 길이 '+S.LenO+' (소켓 '+S.insO+' 포함)', 2*X.gO, W.xTube, W.zTube0+10,'A'],
    ['뒤 스파 튜브 '+tubeTxt(S.rearT)+' (전폭의 90 %)', X.gRear, W.xRear, W.zTube0,'A'],
    ['수평꼬리 스파 '+tubeTxt(T.stabSp)+', 핀 스파 '+tubeTxt(T.finSp)+' ×2', X.gStab+2*X.gFin, T.xStabRod, (B.z+T.zFinTop)/2+20,'A'],
    ['보조익·승강타 토크봉 Ø'+(b>2000?3:2), rodG(b>2000?3:2,2*ailLen+T.bs), (W.xLE+0.8*W.cr+T.xs)/2, W.zTube0,'A'],
    gearC
  ].filter(r=>r).map(r=>({n:r[0],g:Math.round(r[1]),x:Math.round(r[2]),z:Math.round(r[3]),c:r[4]}));
  const mPrinted=parts.reduce((s,p)=>s+p.g,0), mCarbon=carbon.reduce((s,r)=>s+r.g,0);
  /* rev3.4b (통합 담당 2026-10-09): 나사·인서트 = 구조의 CADCAL.hwFrac (CAD 실측 비율). 옛 6 % 는 CAD 128 g 시절 어림값 —
     rev3.4 CAD: 나사 133 + 인서트 133 = 178.8 g (mass_cg hardware) ÷ (출력물 2493.1 + 카본 773.3) = 5.47 % → 5.5 % (올림). */
  /* rev3.8: 동체 이음 나사·인서트 24쌍 빠짐, 걸쇠 나사 +4쌍 = CADCAL.est38.hwDeltaG (추정, 빌드 뒤 hwFrac 다시). 접착제 = BOND38 (CR-B1, R.mBond, 원천 하나) */
  const mGlueHw=Math.round(CADCAL.hwFrac*(mPrinted+mCarbon)+CADCAL.est38.hwDeltaG), mStruct=mPrinted+mCarbon+mGlueHw;
  const mBond=Math.round(BOND38.areaMm2*BOND38.gap*BOND38.rhoEpoxy/1000*BOND38.spill);
  const byMat={}; parts.forEach(p=>{const m=byMat[p.mat]=byMat[p.mat]||{g:0,fil:0,h:0}; m.g+=p.g; m.fil+=p.fil; m.h+=p.h;});
  for(const k in byMat){ byMat[k].buy=Math.round(byMat[k].fil*1.10); byMat[k].h=Math.round(byMat[k].h); }
  const nParts=parts.reduce((s,p)=>s+p.q,0);
  /* ---- 출력 검사 ---- */
  const chk=[], add=(n,v,r,s)=>chk.push({name:n,val:v,rule:r,st:s});
  const fr=fitsBed(W.cr,0.14*W.cr,P);
  add('주익 뿌리 단면이 베드에 (세워서)',W.cr+' × '+fmt(0.14*W.cr),fr?fr:(chC.fail?'앞 40 % 조각('+fmt(0.4*W.cr)+')도 베드 초과 → 더 큰 프린터 필요':'불가 → 시위방향 '+chC.n+'분할 ('+chC.at.map(a=>Math.round(100*a)+' %').join(' · ')+')'),fr?'g':(chC.fail?'r':'a'));
  add('동체 최대 단면이 베드에 (세워서)',F.W+' × '+F.H,fusFit||'불가 → 좌우 반쪽 출력 (y=0 분할, 겹침 플랜지 8 mm)',fusFit?'g':'a');
  const mx=Math.max(cF.maxSeg,cO.maxSeg,cC.maxSeg,cS.maxSeg);
  add('조각 최대 높이',Math.round(mx)+' mm','≤ min(프린터 Z − 6, '+PART_MAX+') = '+Zu+' (모든 출력물 240 규칙)',mx<=Zu?'g':'r');
  add('주익 시위 (날개 조각만 250 허용)',W.cr+' mm','≤ '+CHORD_MAX_WING+' mm, 세워서 + 베드 대각 배치 (다른 부품도 '+PART_MAX+' 안이면 대각 허용)',W.cr<=CHORD_MAX_WING?'g':'r');
  add('합친 중앙 조각 시위 (동체 중앙 + 날개 뿌리, 세워 출력)',W.cr+' mm','≤ '+CHORD_MAX_CENTRE+' mm (시위 = Z, REQUIREMENTS rev3 · SHAPE R-C1)',W.cr<=CHORD_MAX_CENTRE?'g':'r');
  add('수평꼬리 단면',T.ch+' × '+fmt(T.tS),fitStab||'불가 → 시위방향 2분할',fitStab?'g':'a');
  add('수직꼬리 출력 높이',fmt(finH)+' mm',cFin.n>1?cFin.n+'조각 (각 '+fmt(finH/cFin.n)+')':'1조각 (Z 안에 들어감)',cFin.n===1?'g':'a');
  const slender=Math.max(cS.maxSeg/T.tS,cO.maxSeg/(0.14*W.ct));
  add('세워 출력 조각 넘어짐 위험 (높이/두께)',fmt(slender,1),'≤ 12 양호, 넘으면 브림 8 mm + 두 조각을 리브로 묶어 출력',slender<=12?'g':'a');
  const frac=mStruct/(1000*D.I.mVtol);
  add('구조 무게 추정 / VTOL 무게',fmt(mStruct/1000,2)+' / '+fmt(D.I.mVtol,2)+' kg',fmt(100*frac)+' % (≤ 45 % 양호, ≤ 55 % 주의)',frac<=0.45?'g':(frac<=0.55?'a':'r'));
  add('모터·ESC 주변 재료','일반 PLA (전부)','PLA는 55~60 °C에서 물러짐: 리프트 마운트 = 구매품(알루미늄), 푸셔 = 알루미늄 마운트 + PLA 방화벽, 밝은 색, 차 안 보관 금지','a');
  const mpLo=Math.round(REQ3.printTargetG*kb3), mpHi=Math.round(REQ3.printGateG*kb3);   // rev3.5b: b 2050 목표 2300 · 관문 2550 g (DECISIONS 2026-10-09, 이전 2500), 면적 비례 축척
  add('출력물 무게 (목표 '+fmt(mpLo)+' · 관문 '+fmt(mpHi)+' g)',fmt(mPrinted)+' g'+(printBudget>0?' (예산)':' (CAD 보정 모델'+(pitotOn?', 피토 포함':'')+')'),'≤ '+mpLo+' g 목표, ≤ '+mpHi+' g 필수 관문 (목표 REQUIREMENTS 2026-10-08 · 관문 DECISIONS 2026-10-09, CAD 실측으로 판정)',mPrinted<=mpLo?'g':(mPrinted<=mpHi?'a':'r'));
  add('출력물 부피 모델 (보정 전, 참고)',fmt(mPrintedModel)+' g','CAD 보정 계수 (CADCAL, b 2050 CAD 실측 ÷ 부피 모델): '+parts.filter(p=>p.kCal!==1).map(p=>p.k+' ×'+p.kCal).join(' · '),'g');
  return {P,Zu,tW,tF,cuts:{C:cC,O:cO,A:cA,F:cF,S:cS,Fin:cFin},chC,chO,fusHalves,finH,parts,carbon,mPrinted,mPrintedModel,mPrintedCal:Math.round(mPrintedCal),printBudget,nonWingBudget,wingGyro,pitot:pitotOn,printTarget:mpLo,printGate:mpHi,mCarbon,mGlueHw,mBond,mStruct,byMat,nParts,chk,ym,xFusC};
}

/* =====================================================================
   VTOL 동력·부품·무게 예산 : computeParts(D, opt)
   운동량 이론: P_ideal = T^1.5/√(2ρA), P_elec = P_ideal/(FM·η_m), FM 0.65(호버)/0.55(최대), η_m 0.80
   정추력 T = C_T·ρ·n²·D⁴ (C_T 0.11 멀티콥터, 0.12 푸셔) → rpm,  KV(최소) = rpm/(셀수·3.7·0.85)
   무게예산: 출력물·카본은 printPlan 값, 나머지 부품은 경험식. 각 항목의 x·z 로 배터리 위치·z_CG 계산
   ===================================================================== */
function computeParts(D,opt){
  const o=Object.assign({cells:0,hoverS:120,cruiseMin:20,LD:8,packWhkg:150,TW:REQ3.TW,etaM:0.80},opt||{});
  const W=D.wing,F=D.fus,L=D.lift,P=D.push,B=D.boom,T=D.tail,S=D.spar,A=D.aero,I=D.I,R=D.print,b=I.b,mV=I.mVtol,mP=I.mPlane,k=b/1800;
  const A1=Math.PI*(L.R/1000)**2, Ap=Math.PI*(P.R/1000)**2, sq=a=>Math.sqrt(2*RHO*a);
  const cells=o.cells||L.cells||(L.inch<=11?4:6), Vb=cells*3.7, Vld=cells*3.7*0.85;
  const LM=L.motor;
  /* ---- 리프트 : CG 오차 ±cgRange 일 때 앞(뒤) 모터가 더 짐 ---- */
  const dCG=F.cgRange, shareMax=(1+dCG/L.d)/4;
  // Tmax = 실제 모터 최대추력 (프리셋 MN501-S: 프롭별 표 × 전압 보정, computeDesign 5절). 요구 추력비 o.TW(rev3 1.8) 는 검사에만 사용
  const Thov=mV*G/4, ThovW=mV*G*shareMax, Tmax=L.Tmax, Treq=o.TW*mV*G/4, TWact=4*Tmax/(mV*G);
  const PhovE=Thov**1.5/sq(A1)/(0.5875*o.etaM), PmaxE=Tmax**1.5/sq(A1)/(0.55*o.etaM);
  const Dl=2*L.R/1000, rpmMax=60*Math.sqrt(Tmax/((L.ct||0.11)*RHO*Dl**4)), kvLift=rpmMax/Vld;
  // 최대전류: 프리셋은 모터 표(공칭 전압) 값, 경험식은 운동량 이론. ESC: 프리셋은 제조사 권장(MN501-S → 40 A), 만충 전류 ≤ 정격 확인
  const Ilift=(L.isLM&&L.Imax>0)?L.Imax:PmaxE/Vb, IliftFull=(L.isLM&&L.ImaxFull>0)?L.ImaxFull:Ilift*1.15, IliftHov=PhovE/Vb;
  const escLift=(L.isLM&&LM.esc)?Math.max(LM.esc.A,[20,30,40,50,60,80].find(a=>a>=IliftFull)||100):([20,30,40,50,60,80].find(a=>a>=1.5*Ilift)||100);
  const rpmKV=L.isLM?LM.kv*Vld:0;                                 // 프리셋 모터의 부하 최대 rpm
  const headroomWorst=Tmax/ThovW, thrHover=Thov/Tmax;
  /* ---- 푸셔 ----
     모델 모터(AT3520 기본): 속도별 최대추력 T(V)·순항 전력 = 모터·프롭 평형 (pushSolve, 추정). 표 모터(M5020 비교용): 표 + D·V/η.
     경험식: 정추력 0.5·W, C_T 0.12 → rpm, 순항 효율 0.60·η_m
     항력 = computeDesign 10b 항력 극선 (SD7062 + 부품 항력 면적 + 유도항력). 천이 항력은 CL ≤ CLmax 로 자름(리프트가 나머지 무게를 받침)   */
  const Tp=P.T, Dp=2*P.R/1000, pf=P.perf;
  const Vcr=A.Vcr, Vtr=A.Vtr, Dcr=A.dragAt(Vcr,mV).D, Dtr=A.dragAt(Vtr,mV,W.CLe).D, LDcr=mV*G/Dcr;
  const TtrReq=mV*1+Dtr, TtrMin=TtrReq, TtrReq2=mV*2+Dtr;         // 천이 가속 ≥ 1 m/s² + 항력 (필수, DECISIONS 2026-10-05). 2 m/s² 는 옛 기준(참고)
  const TpAt=V=>P.isPM?pf.T(V):Tp*Math.max(0,1-Math.pow(V/(1.6*Vcr),2));
  const TpCr=TpAt(Vcr), TpTr=TpAt(Vtr), Tp15=TpAt(15), TpTrSag=P.isPM&&pf.Tsag?pf.Tsag(Vtr):0.92*TpTr;
  const accTr=(TpTr-Dtr)/mV, accTrSag=(TpTrSag-Dtr)/mV;            // 천이 완료 속도에서 가속 m/s² (공칭 / 배터리 끝 21 V)
  const rpmP=P.isPM&&pf.rpmMax?pf.rpmMax:60*Math.sqrt(Tp/(0.12*RHO*Dp**4)), Vpush=P.isPM?P.cells*3.6:Vld, kvPush=P.isPM?P.motor.kv:rpmP/Vld;
  const PpE=P.isPM?pf.P:Tp**1.5/sq(Ap)/(0.55*o.etaM);            // 푸셔 최대(정지) 전기전력 W
  const sup=P.supply, etaB=sup==='boost'?BOOST_ETA:1;
  const PcrProp=A.pPropAt(Vcr), Pcr=PcrProp*etaB;                  // 순항 전력: 모터 입력 W (Pcr) / 배터리 쪽 (PcrProp, 승압기 손실 포함)
  const etaPush=Dcr*Vcr/Math.max(1e-9,Pcr);                        // 순항 추력동력 / 모터 입력 (모터·ESC·프롭)
  const pitchIn=P.isPM?(P.motor.prop?P.motor.prop.pitch*P.inch/P.motor.prop.D:(parseFloat((String(pf.n).split('×')[1]||'').replace(/[^0-9.]/g,''))||P.inch)):Math.round(Vcr*1.35/(0.85*rpmP/60)/0.0254);
  const Ipush=P.isPM?(pf.Imax||pf.I):PpE/Vb, escPush=P.isPM&&P.motor.esc?Math.max(P.motor.esc.A,[20,30,40,50,60,80].find(a=>a>=1.3*Ipush)||100):([20,30,40,50,60,80].find(a=>a>=1.5*Ipush)||100);
  const IboostIn=sup==='boost'?PpE/etaB/(cells*3.5):0;             // 승압기 입력전류 (6S 끝 전압 21 V, 최대 정추력)
  const boostMod=sup==='boost'?(BOOST_MODS.find(q=>q.Iin>=IboostIn)||Object.assign({},BOOST_MODS[BOOST_MODS.length-1],{over:true})):null;
  /* ---- 임무 에너지 · 배터리 (6S 하나, DECISIONS 2026-10-05) ----
     호버 전력 P_h = 4·P_모터 × 1.10 (자세 제어·상승 여유, 추정) + 전장 10 W. P_모터 = T^1.5/√(2ρA)/(FM·η) , FM·η = 0.5875·0.80 = 0.47 (MN501-S 공식 표 역산, sizing check_numbers 1-2)
     이륙 호버 1 분 + 착륙 호버 1.5 분 · 앞 천이 0 → 1.3Vs (푸셔 최대 + 리프트 평균 0.75·P_h, 가속 = (T(V) − D(V))/m) · 역천이 Vcr/2 m/s² 동안 0.5·P_h (추정)
     잔량 20 % (사용 가능 80 %) → 남는 에너지로 순항. 비행거리 = 순항 시간 × V_cr, 순항 전력 = 푸셔(배터리 쪽) + 전장 10 W
     배터리 용량: 입력 batMah > 0 이면 그 값, 0 이면 자동 = max(임무 + 순항 cruiseMin 분, 피크 전류 / 팩 C). 무게 = Wh / 150 Wh/kg            */
  const PhovTot=4*PhovE*1.10+A.P_AV, tTO=60, tLD=+I.tLand>0?+I.tLand:90, RES=+I.reserve>=0&&+I.reserve<0.9?+I.reserve:0.20;   // rev3.1: tLand·reserve 는 민감도용 입력 (REQUIREMENTS 기준 90 s · 20 %)
  let tTr=0, Vt=0, EtrF=0; { const dt=0.05; while(Vt<Vtr&&tTr<60){ const a=(TpAt(Vt)-A.dragAt(Math.max(Vt,0.5),mV,W.CLe).D)/mV; if(a<=0.01) { tTr=60; break; }
      const Pp=P.isPM&&pf.model?pf.S.maxAt(Vt,cells*3.6).P/etaB:PpE/etaB; EtrF+=(Pp+0.75*PhovTot)*dt; Vt+=a*dt; tTr+=dt; } }
  if(tTr>=60) EtrF=Math.max(EtrF,60*(PpE/etaB+0.75*PhovTot));    // 1.3Vs 에 못 닿음 → 60 s 로 막음 (천이 점검이 빨강)
  EtrF/=3600; const tDecB=Vcr/2.0, EtrB=0.5*PhovTot*tDecB/3600;   // Wh
  const Eto=PhovTot*tTO/3600, Eld=PhovTot*tLD/3600, Efix=Eto+Eld+EtrF+EtrB;
  const PcrTot=PcrProp+A.P_AV, PendTot=A.pTotAt(A.Vend);
  const IpushBat=sup==='boost'?IboostIn:Ipush;
  const BP=(!(+I.batMah>0)&&BATTERIES[I.battery])||null;          // 배터리 프리셋 (rev3 기본: 보유 G-Tech 6S 22000 30C, 실제 무게)
  const Ipeak=4*Ilift+0.3*IpushBat, batC=BP?BP.C:(+I.batC>0?+I.batC:25);
  const Ehov=4*PhovE*o.hoverS/3600, Ecr=PcrTot*o.cruiseMin/60;
  const Ereq=(Efix+Ecr)/(1-RES), E12=0, mAh12=0, mBat12=0, Ecr6=Ecr;    // (12S 별도 팩 방식 삭제 — 키는 호환용 0)
  const mAhE=Math.ceil(Ereq/Vb*1000/100)*100, mAhC=Math.ceil(Ipeak/batC*1000/100)*100;   // 에너지 기준 / 방전율(팩 C) 기준
  const batAuto=!BP&&!(+I.batMah>0), mAh=BP?BP.mAh:(batAuto?Math.max(mAhE,mAhC):Math.round(+I.batMah)), Creq=Ipeak/(mAh/1000);
  const mAhPack=[1300,1500,1800,2200,3000,3300,4000,4500,5000,5200,6000,6600,7000,8000,10000,12000,16000,22000].find(q=>q>=mAh)||mAh;   // 시판 팩 크기 (같거나 큰 것)
  const Ebat=mAh/1000*Vb, hoverMin=(1-RES)*Ebat/(4*PhovE)*60;        // 호버만 할 때 시간 (80 % 사용)
  const mBat=BP?BP.g:Ebat/o.packWhkg*1000;                        // 프리셋 = 제조사 무게 (G-Tech 2460 g), 그 밖 150 Wh/kg
  const batLen=BP?BP.L:20*Math.cbrt(mBat);
  const Euse=(1-RES)*Ebat, Ecruise=Math.max(0,Euse-Efix);
  const tCrMin=Ecruise/PcrTot*60, rangeKm=tCrMin/60*Vcr*3.6, tEndMaxMin=Ecruise/PendTot*60, rangeEndKm=tEndMaxMin/60*A.Vend*3.6;
  const tMissionMin=tCrMin+(tTO+tLD+tTr+tDecB)/60;
  const mission={Ebat,Euse,Ereserve:RES*Ebat,Eto,Eld,EtrF,EtrB,Efix,Ecruise,PhovTot,PcrTot,PendTot,tTr,tDecB,tCrMin,tMissionMin,tEndMaxMin,
    rangeKm,rangeEndKm,Vcr,Vend:A.Vend,Vrange:A.Vrange,LDcr,LDmax:A.LDmax,VLDmax:A.VLDmax,enough:Ecruise>0};
  /* ---- 서보 토크 (RC 경험식, 서보 40° / 조종면 25°(승강타 20°), 안전계수 2) ---- */
  const Vmax=Math.max(25,2.8*A.Vs_v), mph=Vmax*2.237;
  const torq=(cCm,lCm,dS)=>8.5e-6*cCm*cCm*mph*mph*lCm*Math.sin(dS*DEG)*Math.tan(dS*DEG)/Math.tan(40*DEG)*0.072;
  const yA1=W.ail.y1,yA2=W.ail.y2, cAil=0.25*(W.chord(yA1)+W.chord(yA2))/2;
  const tqAil=torq(cAil/10,(yA2-yA1)/10,25), tqEle=torq(T.elevC/10,(T.Bfc?T.Bfc/2:T.bs)/10,20),   /* rev3.8: 승강타 서보 2개 — 1개가 반쪽 (Bfc/2) 만 맡음 */ tqRud=torq(T.rudC/10,T.hf/10,25);
  const servoNeed=2*Math.max(tqAil,tqEle,tqRud);
  /* rev3.4b (통합 담당 2026-10-09): 서보 무게를 조종면별로 (옛: 가장 큰 보조익 토크로 5개 모두 40 g급 — CAD 서보 칸에 들어가지도 않음).
     CAD 서보 칸 = iface_ctrl 서보 칸 표: 보조익 30×12.5×30 '슬림 날개 서보 25 g급 (≥ 5 kg·cm)', 승강타·방향타 23.5×10×24 '9~13 g 슬림'.
     근거 (구입 후보, 6 V 값): KST X10 Mini 23 g · 30×10×30 · 5.5 kg·cm @6V (https://www.buddyrc.com/products/kst-x10-mini-digital-servo-8-4v-0-09s-7-5kg-cm-104oz-in),
     KST X08 Plus 9 g · 3.85 kg·cm @6V (https://servodatabase.com/servo/kst/x08-plus). 필요 토크는 안전계수 2 포함.
     계단: ≤1.8 → 9, ≤2.6 → 13, ≤3.5 → 22, ≤5.5 → 25 (X10 Mini 23 g 올림), 그 위 40 g. 꼬리 서보는 CAD 칸 상한 13 g 을 최소로 (보수적). */
  const servoClassG=need=>need<=1.8?9:need<=2.6?13:need<=3.5?22:need<=5.5?25:40;
  const servoAilG=servoClassG(2*tqAil), servoTailG=Math.max(13,servoClassG(2*Math.max(tqEle,tqRud)));
  const servoG=servoNeed<=1.8?9:servoNeed<=2.6?13:servoNeed<=3.5?22:40;   // 옛 한 등급 값 — modules/parts.js 서보 표 열쇠 (9/13/22/40) 로만 남김 (설명서 담당이 servoAilG·servoTailG 로 바꿀 때까지). 무게에는 안 씀
  /* ---- 무게 예산 (g) : {n, g, x, z, c}  c: A=공통 V=VTOL전용 B=배터리 ---- */
  const mMotor=Tn=>Tn/G*1000/18+10, mEsc=a=>0.5*a+8, mProp=inch=>0.12*inch*inch;
  const it=[]; const add=(n,g,x,z,c)=>it.push({n,g:Math.round(g),x:Math.round(x),z:Math.round(z),c});
  const pg=key=>(R.parts.find(q=>q.k===key)||{g:0}).g;
  add('주익 출력물 (PLA)',pg('wing'),W.xLE+0.45*W.MAC,W.zTube0,'A');
  add('동체 외피 출력물',pg('fus'),R.xFusC,0,'A');
  add('동체 내부 프레임·트레이·너트블록 (PLA)',pg('fin2'),R.xFusC,-0.25*F.H,'A');
  add('수평꼬리 출력물',pg('stab'),T.xs+0.45*T.ch,T.zStabCL,'A');
  add('수직꼬리 출력물 ×2',pg('fin'),T.xFinTE-0.55*(T.cfr+T.cft)/2,(B.z+T.zFinTop)/2,'A');
  add('붐 리브(노드블록) ×2',pg('node'),(S.xBlk0+S.xBlk1)/2,B.z+B.r,'A');
  add('붐-핀 조인트블록 ×2',pg('fj'),T.xFinTE-T.jointL/2,B.z,'A');
  add('푸셔 방화벽',pg('fw'),F.L-2,P.z,'A');
  add('기타 출력물 (서보커버·혼·마스트)',pg('misc'),0.5*F.L,0,'A');
  if(pg('gear')>0){ if(F.gear.type==='arch') add('랜딩기어 아치 ×2 (PLA 출력)',pg('gear'),(F.gear.x1+F.gear.x2)/2,F.zbMin-F.gear.h/2,'A');
    else add('붐 다리 엘보 ×4 + 발 ×4 (PLA 출력물)',pg('gear'),(F.gear.legs.x[0]+F.gear.legs.x[1])/2,(B.z+F.gear.zG)/2,'A'); }
  add('리프트 모터 마운트 ×4 (구매품 알루미늄 클램프, 개당 '+LM.mount+' g 가정)',4*LM.mount,A.xCG,B.z+B.r,'V');
  R.carbon.forEach(q=>add('카본: '+q.n,q.g,q.x,q.z,q.c));
  const sMass=it.reduce((s,q)=>s+q.g,0), sX=it.reduce((s,q)=>s+q.g*q.x,0)/sMass, sZ=it.reduce((s,q)=>s+q.g*q.z,0)/sMass;
  add('나사·열압입 인서트 (구조의 '+fmt(100*CADCAL.hwFrac,1)+' %, CAD 실측 비율)',R.mGlueHw,sX,sZ,'A');
  const xEsc=(F.comp.esc.x1+F.comp.esc.x2)/2, nTail0=it.length;
  add('푸셔 모터'+(P.isPM?' ('+P.motor.name+', '+P.motor.mass+' g '+P.motor.massSrc+')':''),P.isPM?P.motor.mass:mMotor(Tp),F.L+F.mount.gMot/2,P.z,'A');
  add('푸셔 프롭 '+(P.isPM?'APC '+P.perf.n:P.inch+'″')+' + 어댑터',(P.isPM?0.30*P.inch*P.inch:mProp(P.inch))+5,P.x,P.z,'A');   // APC E 프롭 ≈ 0.30·D² g (12″ ≈ 45 g, pusher_layout.md, 추정)
  add('푸셔 ESC'+(P.isPM&&P.motor.esc?' ('+P.motor.esc.name+')':'')+' — rev3.8 해치 밑',P.isPM&&P.motor.esc?P.motor.esc.g:mEsc(escPush),xEsc,(F.comp.esc.z1+F.comp.esc.z2)/2,'A');
  if(sup==='boost') add('승압기 6S→12S DC-DC ('+boostMod.n+', 효율 '+BOOST_ETA+') + 배선 20 g',boostMod.g+20,xEsc,P.z,'A');
  const tailItems=it.slice(nTail0);                                 // 동체 뒤 푸셔 계통 (CG 뒤 모멘트)
  const xSvA=W.xLE+0.45*W.chord(W.ail.ym), xSvT=T.xFinLE+0.35*T.cfr;
  add('보조익 서보 ×2 ('+servoAilG+' g급) + 링키지',2*(servoAilG+5),xSvA,W.zTube0,'A');
  const nTailSv=(T.nElevServo||1)+2;   // rev3.8: 승강타 2 (수평판 R/L) + 방향타 2
  add('승강타 '+(T.nElevServo||1)+' + 방향타 2 서보 ('+servoTailG+' g급) + 링키지',nTailSv*(servoTailG+5),xSvT,B.z+0.4*T.hf,'A');
  /* rev3.8 (CR-E1): 옛 'FC·GPS·수신기·대기속도계·전원모듈' 95 g 를 나눔 — STM32 보드 + 수신기 = 해치 밑 왼쪽 벽, 나머지 (GPS·대기속도계·전원모듈·PDB) = 옛 자리 */
  /* rev3.8 리뷰 M5 (통합 담당 2026-10-11): x 486 닫힌 동체 속에 정비할 장비를 두지 않는다. GPS = 날개 위 마스트 (M10Q-5883, x 544, 밖), 대기속도 = 날개 피토 줄 (CR-P1),
     전류 센서 = STM32 보드 (H743-WING V3) 내장, 전원 분배 (XT90 → 리프트 4·푸셔·보드) = 배터리 옆 해치 밑. 남는 것은 배선 통과·CAN 분기뿐 → 무게·위치는 옛 묶음 그대로 (보수적, 추정) */
  const cm=F.comp.mcu, cph=F.comp.phone, avG=k<0.8?70:95, mcuG=AVI38.mcu.g+AVI38.rx.g;
  add('STM32 보드 ('+AVI38.mcu.name+', '+AVI38.mcu.g+' g 판매처) + '+AVI38.rx.name+' ('+AVI38.rx.g+' g 추정)',mcuG,(cm.x1+cm.x2)/2,(cm.z1+cm.z2)/2,'A');
  add('배선 중계·CAN 분기 커넥터·GPS 마스트 케이블 (닫힌 동체 = 배선 통과만, 무게는 옛 묶음 그대로 둔 보수적 배선 추정)',avG-mcuG,(F.comp.fc.x1+F.comp.fc.x2)/2,0.25*F.H,'A');
  add('폰 '+AVI38.phone.name+' ('+AVI38.phone.g+' g 공식) + 홀스터·패드·케이블 (추정, CR-E1)',AVI38.phone.pkgG,(cph.x1+cph.x2)/2,(cph.z1+cph.z2)/2,'A');
  add('해치 토글 걸쇠 ×'+LATCH38.n+' ('+LATCH38.name+', 1조 '+LATCH38.gEach+' g 추정, CR-H2)',LATCH38.n*LATCH38.gEach,F.hatch.latch.x,F.hatch.seamZ,'A');
  add('접착제 (동체 이음 3곳, '+BOND38.adhesive.split(' (')[0]+', 추정 — CR-B1)',R.mBond,BOND38.xMean,0,'A');
  if(R.pitot) add('날개 피토 2개 구입품 (DLVR 센서·피토 머리·연장관 10×8·실리콘 튜브·CAN 선, CR-P1, 추정)',CADCAL.pitot.buyG,W.xLE-50,W.zTube0,'A');
  add('배선·커넥터·잡자재',0.04*mP*1000,0.5*F.L,0,'A');
  add('리프트 모터 ×4'+(L.isLM?' ('+LM.name+', 개당 '+LM.mass+' g)':''),4*(L.isLM?LM.mass:mMotor(Tmax)),A.xCG,L.zProp-L.hMot/2,'V');
  add('리프트 프롭 ×4',4*mProp(L.inch),A.xCG,L.zProp,'V');
  add('리프트 ESC ×4'+(L.isLM&&LM.esc?' ('+LM.esc.name+', 무게 '+(LM.esc.g?'공식':'추정 0.5·A+8 g')+')':''),4*((L.isLM&&LM.esc&&LM.esc.g)?LM.esc.g:mEsc(escLift)),A.xCG,B.z+B.r,'V');
  // 전선 g/mm (도체 1가닥): 10S 이상(모터당 약 17 A) 16 AWG 0.014, 6S(모터당 약 24 A) 12 AWG 0.035, 4S 0.03
  add('리프트 전원선 (붐 내부)',2*B.L*(cells>=10?0.014:(cells>4?0.035:0.03))*2+20,A.xCG,B.z,'V');
  add('배터리 '+(BP?BP.name:'LiPo '+cells+'S '+mAh+' mAh ('+(batAuto?'자동':'입력')+')')+', 하나로 리프트·푸셔·전장',mBat,0,F.zbMin+0.25*F.H,'B');
  const sum=c=>it.filter(q=>c.includes(q.c)).reduce((s,q)=>s+q.g,0);
  const mVest=sum('AVB')/1000, mPest=sum('AB')/1000;
  /* ---- CG 맞추기 : 배터리 중심이 어디 있어야 비행 CG 목표 xCGfly 가 되나 ----
     rev3.3 (통합 담당 2026-10-08): 목표를 A.xCG (30 % MAC, 리프트 모터 배치 기준) → A.xCGfly (REQUIREMENTS 무게중심 줄, DECISIONS 2026-10-06 "배터리로 맞춤").
     출력물 보정으로 꼬리가 +115 g 무거워져 30 % MAC 기준 배터리 x 가 263 → 230 으로 33 mm 앞으로 가던 것을, CAD mass_cg (x 494 에 배터리 257.4) 와 같은 기준으로 맞춤 */
  const nb=it.filter(q=>q.c!=='B'), mNB=nb.reduce((s,q)=>s+q.g,0), Mx=nb.reduce((s,q)=>s+q.g*q.x,0);
  const bats=it.filter(q=>q.c==='B'), mBB=bats.reduce((s,q)=>s+q.g,0); const xCGt=isFinite(A.xCGfly)?A.xCGfly:A.xCG; const xBat=(xCGt*(mNB+mBB)-Mx)/mBB; bats.forEach(q=>q.x=Math.round(xBat));   // 팩이 둘이면 같은 베이에서 함께 이동
  const pushMom=tailItems.reduce((s,q)=>s+q.g*(q.x-A.xCG),0)/1000;                 // 푸셔 계통의 CG 뒤 모멘트 kg·mm
  const dxBatPush=-pushMom*1000/mBB;                                               // 그만큼 배터리를 앞으로 (mm, 음수 = 앞)
  const xBatMin=F.st[2].x+10+batLen/2, xBatMax=F.xBel1-batLen/2;  // 코 안쪽(S2+10) ~ 평평한 바닥 끝
  const mTot=it.reduce((s,q)=>s+q.g,0), zCG=it.reduce((s,q)=>s+q.g*q.z,0)/mTot;
  const payMargin=I.mVtol*1000-mTot;   // 입력 무게 − 추정 = 페이로드 여유
  return {o,cells,Vb,Thov,ThovW,shareMax,Tmax,Treq,TWact,TWlow:4*(L.Tlow||Tmax)/(mV*G),PhovE,PmaxE,rpmMax,kvLift,rpmKV,Ilift,IliftFull,IliftHov,escLift,headroomWorst,thrHover,Ebat,hoverMin,mAhPack,
    Tp,rpmP,kvPush,PpE,Pcr,Vcr,pitchIn,Ipush,escPush,Ehov,Ecr,Ereq,mAh,Ipeak,Creq,mBat,batLen,batPreset:BP,
    Dcr,Dtr,Vtr,TpCr,TpTr,Tp15,TpTrSag,TtrReq,TtrMin,TtrReq2,accTr,accTrSag,LDcr,PcrProp,PcrTot,PendTot,batC,batAuto,mission,etaPush,Vpush,supply:sup,etaBoost:etaB,IboostIn,boostMod,Ecr6,E12,mAh12,mBat12,mAhE,mAhC,pushMom,dxBatPush,
    Vmax,tqAil,tqEle,tqRud,servoNeed,servoG,servoAilG,servoTailG,items:it,mVest,mPest,xBat,xBatMin,xBatMax,zCG,payMargin};
}

/** 무게 자동 추정: 입력 VTOL 무게 ≥ 1.10 × 무게예산 추정 이 되는 가장 작은 값 (닫힘 무게, 여유 10 %).
    무게예산이 입력 무게에 거의 1:1로 따라 커지므로(구조·배터리·코 연장이 함께 커짐) 고정점 반복(+10 %)은 발산 → 구간 탐색 + 이분법 */
function autoMass(base,margin){
  margin=margin||1.10;                                           // 설계 무게 = 무게예산 추정 × 1.10 (여유 10 %, REQUIREMENTS)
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
  if(W.wingLimit==='FIXED') add('실속속도 (VTOL 무게, 시위 '+W.cr+' 고정)',A.Vs_v.toFixed(2)+' m/s','≤ 15.5 m/s 필수 (DECISIONS 2026-10-08 완화, VTOL 은 활주 없음 · AIRSPEED_MIN ≈ 1.3 Vs). 참고: 시위 산정 기준 Vs '+I.Vs+' m/s'+(W.CLe<I.CLmax-1e-3?' · CLmax '+W.CLe.toFixed(2)+'(Re 보정 · AVL 맞춤 ×'+CL3D_AVL+')':''),A.Vs_v<=15.5?'g':'r');
  else add('실속속도 (VTOL 무게)',A.Vs_v.toFixed(2)+' m/s','목표 '+I.Vs+' m/s 이하'+(W.CLe<I.CLmax-1e-3?' (CLmax를 Re에 맞춰 '+W.CLe.toFixed(2)+' 사용)':''),A.Vs_v<=I.Vs+0.3?'g':(A.Vs_v<=I.Vs+1.5?'a':'r'));
  add('날개 하중 (VTOL 무게)',A.WL_v.toFixed(0)+' g/dm²','≤ 110 g/dm² (감사 sizing 3 상한)',A.WL_v<=110?'g':(A.WL_v<=125?'a':'r'));
  add('실속속도 (비행기 무게)',A.Vs_p.toFixed(2)+' m/s','참고값',A.Vs_p<=I.Vs+0.3?'g':'a');
  add('날개 큐브하중 WCL',A.WCL.toFixed(1)+' g/dm³','≤13 보통 · ≤20 VTOL 착륙이라 허용 · >20 과중',A.WCL<=13?'g':(A.WCL<=20?'a':'r'));
  add('가로세로비 AR',W.AR.toFixed(2),'5.5 ~ 10 (자동 제한)',rng(W.AR,6,10,5.4,10.1));
  if(W.wingLimit==='AR_MIN') add('날개폭 부족','AR '+W.AR.toFixed(2),'이 무게면 날개폭 ≥ '+W.bRec+' mm 권장 (또는 무게 감소)','r');
  if(W.wingLimit==='AR_MAX') add('날개 면적 AR 제한','AR 10','가벼워서 시위를 AR 10에 맞춤 → 실속속도가 목표보다 낮음 (좋음)','g');
  if(W.wingLimit==='CHORD_MAX') add('시위 상한 250 mm','시위 '+W.cr+' mm (자동 크기가 250 초과)','날개 조각 출력 상한 (세워서 + 대각). 실속 목표를 맞추려면 날개폭을 키우거나 무게를 줄임','a');
  if(W.wingLimit==='CT_MIN') add('끝시위 하한','끝시위 '+W.ct+' mm','레이놀즈수 확보용 끝시위 ≥ '+Math.max(90,0.05*W.b)+' mm 로 시위를 키움','g');
  add('날개끝 Re (실속속도)',(A.re.tipVs/1e3).toFixed(0)+'k','≥ 80k (미만이면 터뷸레이터·워시아웃 4° 유지)',ge(A.re.tipVs,80e3,60e3));
  add('정안정 여유 SM',(A.SM*100).toFixed(1)+' %MAC','10 ~ 22 %',rng(A.SM*100,10,22,5,28));
  add('CG 허용범위',A.cgFwd.toFixed(0)+' ~ '+A.cgAft.toFixed(0)+' (호버 '+A.xCG+' ±'+A.cgHov.toFixed(0)+')','비행 CG 목표 x '+A.xCGfly+' 가 두 범위 안',(A.xCGfly>=A.cgFwd&&A.xCGfly<=A.cgAft&&Math.abs(A.xCGfly-A.xCG)<=A.cgHov)?'g':'r');
  add('수평꼬리 용적 Vh',A.Vh.toFixed(3),'0.55 ~ 0.75 (SHAPE R-T6, 목표 0.60)',rng(A.Vh,0.55,0.75,0.45,0.85));
  add('수직꼬리 용적 Vv',A.Vv.toFixed(3),'0.035 ~ 0.055 (SHAPE R-T6, 목표 0.045)',rng(A.Vv,0.035,0.055,0.025,0.07));
  if(T.cant!==undefined){   // rev3.8 GV293식 (CR-T1, REQUIREMENTS 8행)
    add('수직꼬리 Vv·cos²(기울기 '+T.cant+'°) — 기운 핀 보수 기준',T.VvCos2.toFixed(4)+' (TE 후퇴 '+T.swTE+'°)','≥ '+T.VvT+' (REQUIREMENTS rev3.8, 모자라면 TE 후퇴를 줄임)',T.VvCos2>=T.VvT-1e-9?'g':'r');
    add('수평꼬리 Vh ≥ rev3.7 꼬리',T.Vh.toFixed(4)+' / 기준 '+T.VhRef.toFixed(4),'Vh ≥ max(0.60, rev3.7 식 Vh) (REQUIREMENTS rev3.8, Q7)',T.Vh>=T.VhRef-1e-9?'g':'r'); }
  add('수평꼬리 AR',T.ARt.toFixed(2),'3 ~ 6',rng(T.ARt,3,6,2.5,7));
  add('수평꼬리 Re (실속속도)',(A.re.stabVs/1e3).toFixed(0)+'k','≥ 60k (미만이면 3~4 mm 평판 또는 터뷸레이터)',ge(A.re.stabVs,60e3,45e3));
  add('수평꼬리 설치각 (트림 계산)',A.itExact.toFixed(1)+'° → 도면 0°','|계산값| ≤ 1.5° 이면 0° 고정 + ±1° 심',Math.abs(A.itExact)<=1.5?'g':'a');
  add('동체 수평 속도 (VTOL/비행기 무게)',A.Vlevel.toFixed(1)+' / '+A.VlevelP.toFixed(1)+' m/s','순항 '+A.Vcr+' m/s 근처 (±3)',Math.abs(A.Vlevel-A.Vcr)<=3?'g':'a');
  add('천이 완료 속도 1.3Vs',A.Vtr.toFixed(1)+' m/s','푸셔가 이 속도까지 가속 가능해야 함','g');
  if(T.xs>T.xs0) add('수평꼬리 위치 (SHAPE R-T1)',T.xs+' mm (3.30·MAC 기준 '+T.xs0+')','핀 뿌리 LE 가 뒤 리프트 디스크보다 max(25, 0.15R) 뒤가 되도록 뒤로','g');
  add('보조익 시작이 붐 바깥',W.ail.y1+' mm','≥ 붐 y + 20 ('+(W.yb+20)+')',W.ail.y1>=W.yb+20?'g':'r');
  /* 간섭 */
  const g2='간섭·VTOL';
  if(D.lift.wakeConflict) add('뒤 리프트 디스크 ↔ 푸셔 프롭면',C.rearDiskPusher.toFixed(0)+' mm','≥ 40 mm (순항 후류가 뒤 디스크와 겹침 → SHAPE R-L2 조건)',ge(C.rearDiskPusher,40,20),g2);
  else add('뒤 리프트 디스크 ↔ 푸셔 프롭면 (x)',C.rearDiskPusher.toFixed(0)+' mm (참고)','순항 후류(Rp + 15)가 뒤 디스크와 겹치지 않음 (SHAPE R-B1 ③) → x 간격 조건 없음. 후류 여유는 아래 3D 항목','g',g2);
  add('리프트 디스크 ↔ 동체 측면',C.diskFus.toFixed(0)+' mm','≥ 20 mm',ge(C.diskFus,20,10),g2);
  add('앞 리프트 디스크 ↔ 주익 LE',C.frontDiskLE.toFixed(0)+' mm','≥ 15 mm',ge(C.frontDiskLE,15,0),g2);
  add('뒤 리프트 디스크 ↔ 주익 TE',C.rearDiskTE.toFixed(0)+' mm','≥ 15 mm',ge(C.rearDiskTE,15,0),g2);
  add('뒤 리프트 디스크 ↔ 수직꼬리 LE',C.rearDiskFin.toFixed(0)+' mm','≥ 20 mm',ge(C.rearDiskFin,20,0),g2);
  add('좌우 리프트 디스크 간격',C.diskLR.toFixed(0)+' mm','≥ 20 mm',ge(C.diskLR,20,5),g2);
  add('푸셔 프롭 팁 ↔ 붐',C.pushBoom.toFixed(0)+' mm','≥ 15 mm',ge(C.pushBoom,15,5),g2);
  if(D.push.rule==='2d') add('푸셔 프롭 팁 ↔ 리프트 디스크 안쪽 끝 (y, 2D 규칙)',C.pushDisk.toFixed(0)+' mm','≥ 5 mm',ge(C.pushDisk,5,0),g2);
  else add('푸셔 후류(0.8·Rp) ↔ 뒤 리프트 디스크 최근접점 (3D 규칙)',C.pushWake.toFixed(0)+' mm (2D 값 '+C.pushDisk.toFixed(0)+' mm, 참고)','≥ 10 mm (후류 축소 0.8·Rp = 운동량 이론 근사, 추정 — 천이 로그로 확인)',ge(C.pushWake,10,0),g2);
  add('푸셔 프롭 팁 ↔ 지면',C.pushGround.toFixed(0)+' mm','≥ 30 mm',ge(C.pushGround,30,15),g2);
  if(T.type==='pi') add('수평꼬리 ↔ 푸셔 후류(팁 위)',C.stabPush.toFixed(0)+' mm','≥ 20 mm (∩ 꼬리)',ge(C.stabPush,20,0),g2);
  else add('수평꼬리 위치 (U)','붐 높이','푸셔 후류 안에 들어감 → 피치 트림 변화 주의','a',g2);
  add('푸셔 모터 스탠드오프',C.standoff.toFixed(0)+' mm'+(D.push.motorL?' (모터 길이 '+D.push.motorL+' + 어댑터 8)':''),D.push.motorL?'= 모터 공식 길이 + 8 (SHAPE R-P2 의 40 은 M5020 가정이라 바꿈). 실물·마운트로 확인 [확인 필요]':'15 ~ 50 mm (모터면→프롭면)',D.push.motorL?'g':rng(C.standoff,15,50,5,70),g2);
  const Lf=D.lift; add('붐 간격 비 ρ = 2yb/b (SHAPE R-B1)',fmt(Lf.rho,3)+(Lf.boomRule?' (규칙)':' (입력 고정)'),'≤ '+Lf.rhoMax+' (상용기 최대 0.369)',Lf.rho<=Lf.rhoMax+1e-9?'g':'r',g2);
  add('리프트 프롭 기하 상한 (SHAPE R-L1, 순항 후류 규칙)',Lf.geoIn+'″'+(Lf.geoFail?' — 13″ 도 ρ ≤ 0.36 에 안 들어감':'')+' · dz '+fmt(Lf.dzRule)+' mm','13~18″ 중 ρ ≤ 0.36 에 들어가는 가장 큰 인치. 선택 '+Lf.inch+'″',Lf.geoFail||Lf.inch>Lf.geoIn?'r':'g',g2);
  add('리프트 프롭 크기',L.inch+'" (요구 '+L.reqIn.toFixed(1)+'")','디스크하중 기준 · 기하 상한 내',L.inch>=L.reqIn-0.8?'g':(L.inch>=L.reqIn-2.5?'a':'r'),g2);
  const Pp=D.push, upTxt='상한 '+(2*Pp.RpMax/IN).toFixed(1)+'″ ('+(Pp.rule==='2d'?'2D':'3D 후류')+' 규칙; 2D '+(2*Pp.Rp2D/IN).toFixed(1)+'″ · 3D '+(2*Pp.Rp3D/IN).toFixed(1)+'″)';
  if(Pp.isPM) add('푸셔 프롭 크기',Pp.inch+'″ '+Pp.propName+' (바람 '+Pp.reqIn+'″, '+upTxt+')','모터 기본 프롭이 상한 안에 들어감 (DECISIONS: 상한 약 12″). 1″ 이내로 줄면 주의(추력표 보간), 그보다 줄면 빨강',!Pp.cut?'g':(Pp.reqIn-Pp.inch<=1?'a':'r'),g2);
  else add('푸셔 프롭 크기',Pp.inch+'" (요구 '+Pp.reqIn.toFixed(1)+'", '+upTxt+')','정추력 0.5·W 기준 · 붐/리프트 디스크 사이 상한',Pp.inch>=Pp.reqIn-1.0?'g':(Pp.inch>=Pp.reqIn-3?'a':'r'),g2);
  if(F.gear.type==='arch'){ const mf=A.xCG-F.gear.x1, mr=F.gear.x2-A.xCG;
    add('CG가 두 랜딩기어 아치 사이',F.gear.x1+' < '+A.xCG+' < '+F.gear.x2,'앞뒤 여유 모두 ≥ 0.12·L0 ('+fmt(0.12*F.L0)+'), 작으면 붐 다리 4개 권장',(Math.min(mf,mr)>=0.12*F.L0)?'g':(Math.min(mf,mr)>=0.05*F.L0?'a':'r'),g2); }
  else { const LG=F.gear.legs, mf=A.xCG-LG.x[0], mr=LG.x[1]-A.xCG;
    add('착륙 다리 지지 사각형 (붐 다리 4개)',(LG.x[1]-LG.x[0])+' × '+(2*LG.y)+' mm (다리 x '+LG.x[0]+' / '+LG.x[1]+')','CG 앞뒤 여유 모두 ≥ 0.12·L0 ('+fmt(0.12*F.L0)+') — CG '+A.xCG+': 앞 '+fmt(mf)+' · 뒤 '+fmt(mr),(Math.min(mf,mr)>=0.12*F.L0)?'g':'a',g2);
    add('푸셔 프롭 팁 ↔ 지면 (단단한 착지, 붐 처짐 뒤, 추정)',fmt(C.pushGroundHard)+' mm (정지 '+fmt(C.pushGround)+', 푸셔 자리 처짐 '+fmt(LG.hard.dropPush,1)+')','≥ '+LG.clrMin+' mm (수직 '+LG.vSink+' m/s, 붐 외팔보 스프링만)',C.pushGroundHard>=LG.clrMin?'g':'r',g2);
    add('동체 바닥 ↔ 지면',fmt(C.fusGround)+' mm','≥ '+LG.clrMin+' mm',C.fusGround>=LG.clrMin?'g':'r',g2); }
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
  if(F.gear.type==='legs'){ const LG=F.gear.legs;
    add('붐 응력 (착지, 다리 하중 4g×1.5 = '+fmt(LG.FfootU)+' N/다리)','앞 '+fmt(LG.sigLand[0])+' · 뒤 '+fmt(LG.sigLand[1])+' MPa (팔 '+fmt(LG.arm[0])+' / '+fmt(LG.arm[1])+')','≤ 150 MPa (노드 클램프에서 외팔보)',Math.max(...LG.sigLand)<=150?'g':'r',g3);
    add('붐 · 다리 응력 (단단한 착지 '+LG.fea.vSink+' m/s, FEA)','붐 최대 '+LG.fea.boomHard+' MPa ('+LG.fea.boomHardCase+') · 설계 착지 6 g '+LG.fea.boomDesign+' MPa · 다리 관 '+tubeTxt(LG.tube)+' '+(LG.fea.legHard[LG.tube.D]||'?')+' MPa','≤ 카본 '+CF.sigTube+' MPa (여유 '+fmt(CF.sigTube/LG.fea.boomHard,2)+') — 근거 '+LG.fea.src+' (3D 보 모델, 추정). 옛 에너지법 상한 '+fmt(LG.hard.sigBoom4)+' / '+fmt(LG.hard.sigBoom)+' MPa 는 참고만',(LG.fea.boomHard<=CF.sigTube&&(LG.fea.legHard[LG.tube.D]||1e9)<=CF.sigTube)?'g':'a',g3);
    add('다리 관 옆 굽힘 · 좌굴 (단단한 착지, μ '+LG.mu+')',fmt(LG.hard.sigLegSide)+' MPa · 좌굴 여유 '+fmt(LG.hard.Pcr/LG.hard.Fleg,1)+' · '+tubeTxt(LG.tube)+' × '+LG.h,'≤ '+CF.sigTube+' MPa, 좌굴 여유 ≥ 3 (롤랩 강도 판매처 값 [확인 필요])',(LG.hard.sigLegSide<=CF.sigTube&&LG.hard.Pcr/LG.hard.Fleg>=3)?'g':'r',g3); }
  add('붐 모터 기울어짐 (최대추력)',B.tilt.toFixed(2)+'°','≤ 0.75°',B.tilt<=0.75?'g':(B.tilt<=1.2?'a':'r'),g3);
  const rr=B.nHov/B.fn; add('붐 1차 굽힘 진동수 vs 호버 1P·2P',B.fn.toFixed(0)+' Hz (노드 유연성 ×'+B.KNODE+') / 1P '+B.nHov.toFixed(0)+' · 2P '+(2*B.nHov).toFixed(0)+' Hz','1P/fn ≥ 1.4 (또는 fn/1P ≥ 1.25), 2P와 ±15 % 밖',(X.resOK&&(rr>=1.4||1/rr>=1.25))?'g':(X.resOK?'a':'r'),g3);
  add('붐 공진 통과 스로틀 (스풀업)','약 '+fmt(100*X.uCross)+' % ('+fmt(60*B.fn)+' rpm)','≤ 15 % 면 아이들에서만 통과. 넘으면 Q_M_SPIN_MIN 을 그 위로 + 하모닉 노치 + 묶은 상태 FFT 실측',X.uCross<=0.15?'g':'a',g3);
  add('외측 스파 소켓 삽입',S.insO+' mm · 지압 '+fmt(S.pOsock,1)+' MPa · '+tubeTxt(S.outer)+' 롤랩','≥ 50 mm, 지압 ≤ 15 MPa, 소켓 끝 안쪽 플러그',S.insO>=50&&S.pOsock<=CF.pPrint?'g':'r',g3);
  add('중앙 스파 회전 고정 (비틀림 경로)',fmt(X.MtNu/1000,1)+' N·m 극한 · τ '+fmt(X.tauC)+' MPa','M3 반경 핀 '+X.nPinC+'개/소켓 (핀 1개 '+fmt(X.FpinE)+' N, 보스 길이 ≥ '+X.LbPin+' mm), τ ≤ 100 MPa',X.tauC<=100?'g':'r',g3);
  add('노드 비틀림각 (제한하중)',fmt(X.thetaN,2)+'°','≤ 0.5° (스파 GJ + 뒤 튜브 '+tubeTxt(S.rearT)+' 짝힘 + 외피 50 %)',X.thetaN<=0.5?'g':(X.thetaN<=0.8?'a':'r'),g3);
  add('붐 관통 볼트 (회전 방지)','M3 ×'+X.nThru+'/클램프 · 카본 지압 '+fmt(X.sigBrCF)+' · PLA '+fmt(X.sigBrPLA,1)+' MPa','토크 '+fmt(X.MtBoom/1000,2)+' N·m 극한, 카본 ≤ 150 · PLA ≤ 15 MPa, 붐 안 크러시 슬리브',(X.sigBrCF/X.nThru<=150&&X.sigBrPLA/X.nThru<=CF.pPrint)?'g':'r',g3);
  add('수평꼬리 스파',tubeTxt(T.stabSp)+' · '+T.afS+(T.stabSp.weak?' (처짐 1% 초과)':''),'제한하중 처짐 ≤ 1% 폭',T.stabSp.weak?'a':'g',g3);
  add('핀 스파',tubeTxt(T.finSp)+' · '+T.afF+(T.finSp.weak?' (처짐 2% 초과)':''),'끝 처짐 ≤ 2% 높이',T.finSp.weak?'a':'g',g3);
  add('붐 리브 클램프 반력 (극한)',X.R2.toFixed(0)+' / '+X.R3.toFixed(0)+' N','M3 '+X.nBoltClamp+'개/클램프 (인서트 1개 150 N)','g',g3);
  add('날개 고정 볼트 1개 인장 (극한)',X.FboltWing.toFixed(0)+' N','M4 나일론 ≤ 250 N',X.FboltWing<=250?'g':'a',g3);
  /* 동력·무게 */
  const g4='동력·무게';
  const rW=I.mVtol/p.mVest;
  add('입력 VTOL 무게 / 무게예산 추정',I.mVtol+' / '+p.mVest.toFixed(2)+' kg (×'+rW.toFixed(2)+')','입력 ≥ 추정 × 1.10 (여유 10 %, REQUIREMENTS) · 1.0~1.1 이면 여유 부족 · 1.0 미만이면 무게 초과 (“b에 맞춰 무게 채우기”로 닫힘 무게 확인)',rW>=1.08&&rW<=1.35?'g':(rW>=1.0&&rW<=1.5?'a':'r'),g4);
  add('리프트 추력/무게 ('+(L.isLM?L.motor.name:'경험식')+')',p.TWact.toFixed(2)+' ('+fmt(4*p.Tmax/G,1)+' kgf / '+I.mVtol+' kg)','≥ '+REQ3.TW+' 필수 (REQUIREMENTS rev3 · ArduPilot 권장 2~2.2)',p.TWact>=2.0?'g':(p.TWact>=REQ3.TW?'a':'r'),g4);
  if(L.isLM){ add('리프트 추력/무게 — 배터리 끝 (3.5 V/셀, 21 V)',fmt(L.TWlow,2)+' ('+fmt(4*L.Tlow/G,1)+' kgf)','≥ '+REQ3.TWsag+' 필수 (배터리 끝 21 V, DECISIONS 2026-10-09)',L.TWlow>=REQ3.TWsag?'g':'r',g4);
    add('리프트 모터 전압',L.cells+'S ('+L.motor.name+' 정격 '+L.motor.cellsMax+'S)','정격 셀 수 이하 (KV360 은 6S 전용, 8S 이상은 과전류)',L.overV?'r':(L.cells<L.motor.cellsMax?'a':'g'),g4);
    add('리프트 모터 최대전류 (만충 4.0 V/셀 부하)',fmt(L.ImaxFull,1)+' A ('+L.inch+'")','≤ 공식 피크 '+L.motor.Ipeak+' A / 180 s, ESC '+p.escLift+' A 이하',L.ImaxFull<=0.85*L.motor.Ipeak&&L.ImaxFull<=p.escLift?'g':(L.ImaxFull<=L.motor.Ipeak?'a':'r'),g4);
    if(L.propCut) add('리프트 프롭 크기',L.inch+'" (공식 권장 '+L.propRec.join('~')+'", 기하 상한 '+L.geoIn+'")','권장보다 작은 프롭은 T-MOTOR 시험표 밖 → 최대추력은 다른 모터 시험표 역산 추정 (±3~10 %), 추력대 실측으로 확인','a',g4); }
  const PP=D.push;
  add('푸셔 천이 가속 ('+fmt(p.Vtr,1)+' m/s, '+(PP.isPM?PP.motor.name+' '+PP.cells+'S':'경험식')+')',fmt(p.accTr,2)+' m/s² (추력 '+fmt(p.TpTr,1)+' N − 항력 '+fmt(p.Dtr,1)+' N) · 21 V '+fmt(p.accTrSag,2),'≥ 1 m/s² 필수 (DECISIONS 2026-10-05) = 추력 ≥ '+fmt(p.TtrReq,1)+' N. 옛 기준 2 m/s² 는 '+fmt(p.TtrReq2,1)+' N. 모델 ±15 % 추정',p.accTr>=1?'g':'r',g4);
  add('푸셔 순항 추력 여유 ('+fmt(p.Vcr,1)+' m/s)',fmt(p.TpCr,1)+' N / 항력 '+fmt(p.Dcr,1)+' N (×'+fmt(p.TpCr/p.Dcr,2)+')','≥ 2배 권장, ≥ 1.2배 최소 (돌풍·상승, Q_ASSIST 잦은 개입 방지)',p.TpCr>=2*p.Dcr?'g':(p.TpCr>=1.2*p.Dcr?'a':'r'),g4);
  if(PP.isPM) add('푸셔 전원',{boost:'6S→12S 승압기 (M5020 비교용)',shared:'6S 배터리 하나 (리프트와 공용)'}[p.supply]+(p.supply==='boost'?' · 입력 '+fmt(p.IboostIn,1)+' A → '+p.boostMod.n:''),
      PP.motor.cells>=10?(p.supply==='shared'?'M5020 KV200 은 6S 에서 순항 추력 없음 (m5020_pusher.md 3장) — 비교용':'승압기는 비교용 (DECISIONS 2026-10-05: 6S 푸셔, 배터리 하나)'):'6S 모터 · 전원 1계통 (DECISIONS 2026-10-05)',
      PP.motor.cells>=10?'r':'g',g4);
  if(PP.isPM&&PP.motor.Ipeak) add('푸셔 최대전류 (속도 0~25 m/s, 21.6 V)',fmt(p.Ipush,1)+' A / ESC '+p.escPush+' A','≤ 모터 피크 '+PP.motor.Ipeak+' A / 180 s (공식), ESC 연속 ≥ 1.3 × 최대',p.Ipush<=PP.motor.Ipeak&&p.escPush>=1.3*p.Ipush?'g':(p.Ipush<=PP.motor.Ipeak?'a':'r'),g4);
  const ms=p.mission; add('비행거리 (임무 뒤 남는 에너지로 순항)',fmt(ms.rangeKm,1)+' km · 순항 '+fmt(ms.tCrMin,1)+' 분 @ '+fmt(ms.Vcr,1)+' m/s','이륙 호버 1 분 + 착륙 1.5 분 + 천이 2회 + 잔량 20 % 뺀 나머지 (설계 목표 = 최대화, 추정)',ms.enough?'g':'r',g4);
  add('호버만 할 때 시간',fmt(p.hoverMin,1)+' 분 ('+p.cells+'S '+p.mAh+' mAh, 80 % 사용)','참고값 (설계 임무: 호버 '+p.o.hoverS+' s + 순항 '+p.o.cruiseMin+' 분)','g',g4);
  add('최악 CG(±'+F.cgRange+') 리프트 추력 여유',p.headroomWorst.toFixed(2)+' 배','≥ 1.7',p.headroomWorst>=1.7?'g':(p.headroomWorst>=1.5?'a':'r'),g4);
  add('CG 맞춤 배터리 중심 x',Math.round(p.xBat)+' mm','동체 안 '+Math.round(p.xBatMin)+' ~ '+Math.round(p.xBatMax)+(F.ext?' (코 '+F.ext+' mm 연장 반영)':''),
      p.xBat>=p.xBatMin-3&&p.xBat<=p.xBatMax?'g':(p.xBat>=p.xBatMin-40&&p.xBat<=p.xBatMax+40?'a':'r'),g4);
  add('배터리 방전율 ('+p.cells+'S '+p.mAh+' mAh)',p.Creq.toFixed(1)+' C (피크 '+fmt(p.Ipeak)+' A)','≤ 팩 정격 '+p.batC+' C (입력)',p.Creq<=p.batC?'g':'r',g4);
  add('서보 필요 토크',p.servoNeed.toFixed(2)+' kg·cm','보조익 '+p.servoAilG+' g급 · 꼬리 '+p.servoTailG+' g급 (CAD 칸 = iface_ctrl 서보 칸 표)',p.servoNeed<=6?'g':'a',g4);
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
   (F.gear.type==='arch'?row('랜딩기어 아치 x / 폭 / 높이',F.gear.x1+', '+F.gear.x2+' / '+F.gear.track+' / '+F.gear.h,'CG ±'+fmt(A.xCG-F.gear.x1)):row('착륙 다리 (붐 4개) x / 관 길이 / 땅 z',F.gear.legs.x.join(', ')+' / '+F.gear.legs.h+' / '+F.gear.zG,tubeTxt(F.gear.legs.tube)+' 롤랩 + PLA 안장 엘보 · 발'))+
   row('배터리 베이 x',F.bay.x1+' ~ '+F.bay.x2,'배터리 중심 '+fmt(p.xBat)+' 에서 CG 맞음')+
   row('유효 설치각 / 꼬리 설치각',fmt(A.iEff,2)+'° / 0°','결합각 뿌리 '+W.inc0+'°, 유효 '+fmt(A.iEff,2)+'° (트림 계산 꼬리 '+fmt(A.itExact,1)+'°)')+
   row('순항 / 천이 / 동체수평 속도',A.Vcr+' / '+fmt(A.Vtr,1)+' / '+fmt(A.Vlevel,1)+' m/s','순항 CL '+fmt(A.CLcr,2))+
   row('중립점 / SM / 동체보정',fmt(A.xNP)+' / '+fmt(A.SM*100,1)+' % / '+fmt(A.dFus*100,1)+' %MAC','NP=0.25+η·Vh·(a_t/a_w)(1−dε/dα)−0.526·Wf²L/(S·MAC)')+
   row('CG 허용 범위','x '+fmt(A.cgFwd)+' ~ '+fmt(A.cgAft),'비행 목표 x '+A.xCGfly+' · 호버 기준 '+A.xCG+' ±'+fmt(A.cgHov)+' mm (배터리 위치로 맞춤)')+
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
  if(T.type==='pi'){ for(const sy of[-1,1]) t.rect(sy*W.yb-T.tFr/2,T.xFinLE,sy*W.yb+T.tFr/2,T.xFinTE,'tail'); { const hb=(T.Bfc||2*W.yb)/2; t.rect(-hb-T.tFt/2,T.xs,hb+T.tFt/2,T.xs+T.ch,'tail');   // rev3.8: 수평판 폭 Bfc, 승강타 가운데 2분할
    if((T.nElevServo||1)>1){ t.rect(-hb+T.tFt/2,T.xs+T.ch-T.elevC,-1,T.xs+T.ch,'tctrl'); t.rect(1,T.xs+T.ch-T.elevC,hb-T.tFt/2,T.xs+T.ch,'tctrl'); }
    else t.rect(-W.yb+T.tFt/2,T.xs+T.ch-T.elevC,W.yb-T.tFt/2,T.xs+T.ch,'tctrl'); } }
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
  else for(const xm of F.gear.legs.x) sd.line(xm,B.z-B.r,xm,F.gear.zG,'gear');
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
    { const k=Math.tan((T.cant||0)*Math.PI/180), uT=sy*(W.yb-T.hf*k);   // rev3.8: 핀이 안쪽으로 cant 기욺
      fv.pl([[u-T.tFr/2,B.z],[u+T.tFr/2,B.z],[uT+T.tFt/2,T.zFinTop],[uT-T.tFt/2,T.zFinTop]],'tail',true); }
    fv.circ(u,B.z,B.r+3,'node'); fv.circ(u,B.z,B.r,'boom');
    fv.rect(u-L.motorD/2,B.z+B.r,u+L.motorD/2,L.zProp-4,'motor'); fv.line(u-L.R,L.zProp,u+L.R,L.zProp,'propl'); }
  if(T.type==='pi'){ const hb=(T.Bfc||2*W.yb)/2; fv.rect(-hb-T.tFt/2,T.zStabUnder,hb+T.tFt/2,T.zStabUnder+T.tS,'tail'); } else fv.rect(-W.yb,B.z-T.tS/2,W.yb,B.z+T.tS/2,'tail');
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
  sd.note(F.hatch.x1+(F.hatch.x2-F.hatch.x1)*0.45,F.ztAt(F.hatch.x1+(F.hatch.x2-F.hatch.x1)*0.45),-40,-38,'넓은 해치 A·B (옆 이음선 z '+F.hatch.seamZ+', 경계 x '+F.hatch.cut+', 토글 걸쇠 '+F.hatch.latch.n+' — rev3.8 CR-H1·H2)');
  sd.line(F.hatch.cut,F.ztAt(F.hatch.cut)+1,F.hatch.cut,F.hatch.seamZ,'hatch'); sd.line(F.hatch.x1,F.hatch.seamZ,F.hatch.x2,F.hatch.seamZ,'hatch');   // rev3.8: A·B 경계, 옆 이음선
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
   <tr><td class="l">넓은 해치 A·B (rev3.8)</td><td>${F.hatch.x1} ~ ${F.hatch.x2} (경계 ${F.hatch.cut})</td><td>윗면 + 옆 (이음선 z ${F.hatch.seamZ})</td><td class="l">Mugin 비율, 동체 폭 전체. 개구부 둘레 턱 ${F.hatch.ledge.w} × ${F.hatch.ledge.t} 에 앉아 면과 같은 높이. 고정 = 구입 토글 걸쇠 ${F.hatch.latch.n}개 (B 앞쪽 x ${F.hatch.latch.x} 좌우, M3×8 + 인서트, 겉 돌출 ${F.hatch.latch.protrude}) + A 앞 기수 지붕 밑 혀 + A 뒤 B 밑 겹침 혀. 자석 없음 (CR-H1·H2)</td></tr>
   <tr><td class="l">날개 새들</td><td>${F.xSad0} ~ ${F.L}</td><td>z = ${F.zSad}</td><td class="l">평평한 윗면. 중앙날개 아래에 쐐기 패드(앞 ${fmt(W.padLE,1)} → 뒤 0 mm) 일체 출력</td></tr>
   <tr><td class="l">날개 고정 볼트</td><td>${F.bolts.map(b=>b[0]).join(', ')}</td><td>y ±${F.bolts[0][1]}</td><td class="l">동체 안쪽에 M4 너트 매립 블록</td></tr>
   ${F.gear.type==='arch'?`<tr><td class="l">랜딩기어 하드포인트</td><td>${F.gear.x1}, ${F.gear.x2}</td><td>바닥</td><td class="l">30 × ${F.W-16} mm 합판/카본판 매립, M3 볼트 ${D.struct.nBoltGear}개씩 (CG 앞뒤 ±${fmt(A.xCG-F.gear.x1)})</td></tr>`:`<tr><td class="l">착륙 다리</td><td colspan="2">붐 다리 4개 (x ${F.gear.legs.x.join(' / ')}, 모터 마운트 바로 안쪽)</td><td class="l">동체 바닥에는 하드포인트 없음</td></tr>`}
   <tr><td class="l">방화벽 (모터판)</td><td>${F.L-D.struct.tFw} ~ ${F.L}</td><td>추력선 z = ${fmt(P.z,1)}</td><td class="l">${D.struct.tFw} mm 일반 PLA 별도 출력 + 시판 알루미늄 모터 마운트, 꼬리콘 끝(S11)은 열어 두고 6 mm 턱에 끼워 M3 인서트 4개. 다운·사이드 스러스트 0°. PLA는 55~60 °C에서 물러지므로 모터와 방화벽 사이는 알루미늄 마운트로 띄움</td></tr>
   <tr><td class="l">무게중심 높이 (추정)</td><td colspan="2">z_CG ≈ ${fmt(D.parts.zCG,1)} (추력선 ${fmt(P.z,1)})</td><td class="l">추력선이 CG보다 ${fmt(D.parts.zCG-P.z,1)} mm ${D.parts.zCG>P.z?'아래 → 스로틀을 올리면 약하게 기수 들림':'위 → 스로틀을 올리면 약하게 기수 숙임'}. 무거운 부품(배터리)을 아래쪽에 두면 줄어듭니다.</td></tr>
   <tr><td class="l">출력 분할선</td><td colspan="2">${F.cuts.cuts.join(', ')} (${F.cuts.n}조각)</td><td class="l">조각마다 10 mm 겹침 칼라(턱) 두고 CA/에폭시 접착. 분할선은 기어·날개볼트·코끝·방화벽 자리를 피해 자동 배치</td></tr></table></div>`;
  return sd.svg()+`<p class="cap">회색 세로선 = 단면 위치(S0~S11). 빨간 일점쇄선 = 출력 분할선. 초록 막대 = CG 허용 범위. 점선 = 주익 뿌리 단면(동체 위에 얹힘).</p>`+tv.svg()+`<h3>단면표 (Fusion에 그대로 입력)</h3>`+tb+cs.svg()+`<p class="cap">단면은 <b>폭 2w × 높이, 모서리 R</b>의 둥근 사각형이며 중심이 z = 중심 z 에 놓입니다. 안쪽 점선 = 벽 두께 ${D.print.tF} mm (일반 PLA 단일벽 평균, 셸).</p><h3>내부 배치</h3>`+lay;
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
   <tr><td class="l">외측 주스파 ×2</td><td>${tubeTxt(S.outer)} 카본튜브</td><td>${S.LenO}</td><td>y ${fmt(S.LenC/2-S.insO)} ~ ${fmt(S.yEnd)} (중앙 스파 속 겹침 ${S.insO}), 상반각 ${W.dih}°</td><td>${fmt(S.outer.sig)} MPa</td><td class="l">외측 패널에 접착, 붐 리브 소켓에 ${S.insO} mm 꽂고 소켓 안쪽 끝 25% 구간에서 M3 볼트로 고정 (접합면 근처에 구멍 금지)</td></tr>
   <tr><td class="l">뒤 스파 (회전 방지)</td><td>Ø${S.rearRod} 카본봉</td><td>패널별</td><td>60% 시위선</td><td>–</td><td class="l">붐 리브 뒤쪽 소켓에 끼움</td></tr>
   <tr><td class="l">붐 리브 (노드블록) ×2</td><td>${S.wBlk}(폭) × ${S.lBlk}(시위) 일반 PLA</td><td>–</td><td>y = ±${W.yb}, x ${S.xBlk0} ~ ${S.xBlk1}</td><td>–</td><td class="l">주스파 소켓(중앙 ${S.insC}, 외측 ${S.insO}, ${W.dih}° 위로) + 뒤스파 소켓 + 아래 붐 클램프 2개(N2·N3)를 한 덩어리로. 날개폭(y) 방향을 베드 평면에 두고 출력</td></tr></table></div>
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
    const k=Math.tan((T.cant||0)*Math.PI/180), uR=sy*(W.yb-(B.r+2)*k), uT=sy*(W.yb-T.hf*k);   // rev3.8: 핀이 안쪽으로 cant 기욺
    fv.pl([[uR-T.tFr/2,B.z+B.r+2],[uR+T.tFr/2,B.z+B.r+2],[uT+T.tFt/2,T.zFinTop],[uT-T.tFt/2,T.zFinTop]],'tail',true); }
  if(isPi){ const hb=(T.Bfc||2*W.yb)/2; fv.rect(-hb-T.tFt/2,T.zStabUnder,hb+T.tFt/2,T.zStabUnder+T.tS,'tail'); } else fv.rect(-W.yb,B.z-T.tS/2,W.yb,B.z+T.tS/2,'tail');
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
   <tr><td class="l">승강타 / 방향타 시위</td><td>${fmt(T.elevC,1)} / ${fmt(T.rudC,1)}</td><td class="l">승강타 ${fmt(100*(T.elevFrac||0.30))} % c_h (가운데 2분할, 서보 ${T.nElevServo||1}) · 방향타 ${fmt(100*(T.rudFrac||0.40))} % 핀 평균 시위 (일정 시위, 힌지 = TE 평행)</td></tr>
   <tr><td class="l">핀 기울기 · 후퇴 (GV293식)</td><td>${T.cant!==undefined?T.cant+'° · LE '+T.swLE+'° / TE '+T.swTE+'°':'—'}</td><td class="l">핀 뿌리 LE X0 ${T.X0!==undefined?fmt(T.X0,1):'—'}, 수평판 폭 Bfc ${T.Bfc!==undefined?fmt(T.Bfc,1):'—'}, 굽힘 R ${fmt(T.Rbend)}, Vv·cos² ${T.VvCos2!==undefined?fmt(T.VvCos2,4):'—'}</td></tr>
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
  if(F.gear.type==='legs') for(const xm of F.gear.legs.x) sv.line(xm,B.z-B.r,xm,B.z-B.r-sv.pv(30),'gear');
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
   <tr><td class="l">붐 튜브</td><td>${tubeTxt(B.tube)} (벽 ${B.t}) × ${B.L} mm, 2개</td><td class="l">극한 굽힘 앞 ${fmt(B.MbF/1000,1)} / 뒤 ${fmt(B.MbR/1000,1)} N·m → ${fmt(B.sig)} MPa (≤150), 모터 기울어짐 ${fmt(B.tilt,2)}°, 1차 진동 ${fmt(B.fn)} Hz (노드 유연성 ×${B.KNODE}) vs 호버 1P ${fmt(B.nHov)} Hz. 붐마다 관통 M3 ${D.struct.nThru}개 (크러시 슬리브)로 회전 고정</td></tr>
   <tr><td class="l">붐 중심 y / z</td><td>±${W.yb} / ${fmt(B.z,1)}</td><td class="l">날개 하면 z ${W.zSad} − r ${B.r} − 2</td></tr>
   <tr><td class="l">리프트 모터 간격 d</td><td>${L.d}</td><td class="l">기본 0.25b = ${L.d0}, 푸셔 여유 최소 ${fmt(L.dMinRear)}, LE 여유 최소 ${fmt(L.dMinFront)} 중 최대</td></tr>
   <tr><td class="l">리프트 프롭</td><td>${L.inch}" ×4</td><td class="l">호버 모터당 ${fmt(L.Thov/G*1000)} g, 최대 ${fmt(L.Tmax/G*1000)} g (${L.isLM?L.motor.name+', 추력/무게 '+fmt(L.TW,2):'추력비 2.0'}), 디스크하중 ${fmt(L.DL)} N/m²</td></tr>
   <tr><td class="l">리프트 프롭면 z</td><td>${fmt(L.zProp,1)}</td><td class="l">붐 윗면 + 모터·마운트 ${L.hMot}</td></tr>
   <tr><td class="l">푸셔 프롭</td><td>${P.inch}" (요구 ${fmt(P.reqIn,1)}", 상한 ${fmt(2*P.RpMax/IN,1)}")</td><td class="l">정추력 목표 ${fmt(P.T/G*1000)} g (VTOL 무게의 50%)</td></tr>
   <tr><td class="l">푸셔 프롭면 x / 추력선 z</td><td>${fmt(P.x)} / ${fmt(P.z,1)}</td><td class="l">max(주익 TE + 35, 동체 끝 + 20), 모터면 중심</td></tr>
   <tr><td class="l">${F.gear.type==='legs'?'착륙 다리 (사용 중)':'붐 착륙 다리 (선택)'}</td><td>${tubeTxt(F.gear.legs.tube)} × ${F.gear.legs.h} mm ×4</td><td class="l">PLA 안장 엘보(붐 x ${F.gear.legs.x.join(' / ')}, 모터 마운트 바로 안쪽) + PLA 발 Ø36. 지지 사각형 ${F.gear.legs.x[1]-F.gear.legs.x[0]} × ${2*F.gear.legs.y} mm. VTOL 착륙 때 배 아치보다 넘어짐에 강함 (고급 입력 “랜딩기어”에서 선택)</td></tr></table></div>`;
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
    `<b>셸</b> 두께 ${c(R.tF)} mm (일반 PLA 단일벽 + 해치 둘레·이음부 2줄, 평균). <b>꼬리콘 끝 S11 면(x ${c(F.L)})은 열어 둡니다</b> — 세워 출력할 때 맨 위 평평한 지붕은 채움 0 %로 실패합니다.`,
    `방화벽(모터판): 별도 바디. S11 단면 윤곽을 ${c(R.tF+0.2)} 안쪽으로 오프셋한 판, 두께 ${c(X.tFw)} mm, 앞쪽으로 6 mm 턱(꼬리콘 안에 끼움) + M3 인서트 4개 + 모터 볼트 패턴. 추력선 = (x ${c(F.L)}, z ${c(P.z)}), 다운/사이드 스러스트 0°. 일반 PLA, 모터는 시판 알루미늄 마운트로 띄움(열).`,
    `해치 (rev3.8 CR-H1): 옆 이음선 z ${c(F.hatch.seamZ)} 위, x ${c(F.hatch.x1)} ~ ${c(F.hatch.x2)} 를 동체에서 잘라 해치로. 코 분할선 x ${c(F.hatch.cut)} 에서 A·B 두 장. 개구부 둘레 턱 ${c(F.hatch.ledge.w)} × ${c(F.hatch.ledge.t)}, B 앞쪽 x ${c(F.hatch.latch.x)} 좌우에 토글 걸쇠 자리 (CAD = fus_common.latch_sites).`,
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
    `승강타: x ${c(T.xs+T.ch-T.elevC)} 수직 평면으로 분할 (${fmt(100*(T.elevFrac||0.30))} % c_h, 가운데 2분할 · 서보 ${T.nElevServo||1}). 스파 ${tubeTxt(T.stabSp)} 구멍 Ø${c(T.stabRod+0.2)} x ${c(T.xStabRod)} 관통, 양 끝은 핀 꼭대기 코너블록에 ${c(X.sockS)} 삽입.`,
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
    .concat(F.gear.type==='legs'?[`착륙 다리: 붐 x ${F.gear.legs.x.map(v=>c(v)).join(' / ')} 에 두 반쪽 안장 엘보 (길이 ${c(F.gear.legs.clampL)}, Ø${c(F.gear.legs.tube.D+0.2)} 소켓 깊이 ${c(F.gear.legs.sock)}), 다리 튜브 ${tubeTxt(F.gear.legs.tube)} 길이 ${c(F.gear.legs.h)}, 끝에 PLA 발 Ø36.`]:[])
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
  return `<p class="note">제한하중 ${S.nLim}g × 안전계수 ${S.SF} = 극한 ${S.nU}g (VTOL 무게 ${D.I.mVtol} kg 기준). 설계 최고속도 V<sub>D</sub> ${S.VD} m/s (동압 ${f0(S.qD)} Pa). 리프트 모터 최대추력 ${f1(L.Tmax)} N/개 (${L.isLM?L.motor.name+' — '+L.motor.src:'2×호버추력'}), 극한 ×1.5.
카본 튜브 허용응력 350 MPa(극한), 솔리드봉 600 MPa, E 70 GPa(튜브) / 110 GPa(봉). 출력물 지압 허용 15 MPa, 열압입 인서트 1개 인발 150 N. 질량 가정: 붐 끝 모터 1세트 ${fmt(B.mTip*1000)} g (모터+프롭+마운트), 꼬리 반쪽 0.02·m, 포드(배터리 포함) 0.5·m. 모든 카본 튜브는 <b>롤랩(±45° 층 포함)</b>, 인발은 힌지봉만.</p>
<div class="tw"><table><tr><th class="l">부재</th><th>규격</th><th>설계 하중 (극한)</th><th>응력·여유</th><th class="l">근거 / 메모</th></tr>
${row('외측 주스파 ×2',t(S.outer)+(S.outer.over?' <b>(규격 부족)</b>':''),'M<sub>접합</sub> '+f1(S.Mjoin/1e3)+' N·m',f0(S.outer.sig)+' MPa, 두께여유 '+f1(S.fitEnd-S.outer.D),'접합면에서 외피가 끊기므로 <b>튜브가 100% 부담</b>. 최소 Ø12/10 롤랩. 소켓 삽입 '+S.insO+' mm (≥ 50, 지압 '+f1(S.pOsock)+' MPa ≤ 15), 소켓 끝 안쪽 플러그. 길이 '+S.LenO+'. 무게 ≈ '+f0(X.gO)+' g/개')}
${row('중앙 주스파',t(S.centre)+(S.centre.over?' <b>(규격 부족)</b>':''),'M<sub>뿌리</sub> '+f1(S.Mroot/1e3)+' N·m',f0(S.centre.sig)+' MPa, 두께여유 '+f1(S.fitRoot-S.centre.D),'소켓 삽입 '+S.insC+' mm, 길이 '+S.LenC+'. 무게 ≈ '+f0(X.gC)+' g. <b>회전 고정</b>: 노드 소켓·센터바디마다 반경 M3 핀 '+X.nPinC+'개 (극한 비틀림 '+f1(X.MtNu/1e3)+' N·m, 핀 1개 '+f0(X.FpinE)+' N, 보스 길이 ≥ '+X.LbPin+' mm), τ '+f0(X.tauC)+' MPa')}
${row('뒤 스파 튜브',t(S.rearT),'비틀림 짝힘','노드 비틀림 '+fmt(X.thetaN,2)+'° (≤0.5°)','주스파와 '+f0(X.sRib)+' mm 간격으로 짝힘. 양 끝 M3 핀 고정. θ = M/[(G·J+0.5·GJ<sub>외피</sub>)/L + s²·k], L '+f0(X.Lt)+' mm. 무게 ≈ '+f0(X.gRear)+' g')}
${row('붐 ×2',t(B.tube)+(B.tube.over?' <b>(규격 부족)</b>':''),'앞 '+f1(B.MbF/1e3)+' / 뒤 '+f1(B.MbR/1e3)+' N·m',f0(B.sig)+' MPa (≤150)','모터 기울어짐 '+fmt(B.tilt,2)+'° (≤0.75°), 1차 진동 '+f0(B.fn)+' Hz vs 호버 '+f0(B.nHov*60)+' rpm ('+f0(B.nHov)+' Hz), 스로틀 약 '+f0(100*X.uCross)+' %에서 통과. 관통 M3 '+X.nThru+'개/클램프 (모터 반토크 '+fmt(X.Qm/1e3,2)+' N·m/개, 카본 지압 '+f0(X.sigBrCF)+' MPa). 뒤쪽은 꼬리하중('+f0(B.LtLim)+' N)+관성이 지배. 무게 ≈ '+f0(X.gBoom)+' g/개')}
${row('붐 리브 ×2 (노드블록)','폭 '+S.wBlk+' × 길이 '+S.lBlk,'앞 모터 단독 최대추력','앞 클램프 '+f0(X.R2)+' N / 뒤 클램프 '+f0(X.R3)+' N','주스파(x '+f1(W.xTube)+')~뒤스파(x '+f1(W.xRear)+')를 한 덩어리로 연결. 붐→날개 비틀림 '+f1(X.MtWing/1e3)+' N·m. 클램프마다 M3 '+X.nBoltClamp+'개 + 인서트')}
${row('수평꼬리 스파',t(T.stabSp)+' · '+T.afS,'꼬리 제한하중 '+f0(B.LtLim)+' N (C<sub>L</sub> 0.8)','처짐 ≤ 1% 폭'+(T.stabSp.weak?' <b>미달</b>':''),'두 핀 꼭대기 사이 단순지지보, 30% 시위. 핀 코너블록에 양쪽 '+X.sockS+' mm 삽입. 두께비는 가장 가벼운 스파가 들어가는 값으로 자동 선택. 무게 ≈ '+f0(X.gStab)+' g')}
${row('핀 스파 ×2',t(T.finSp)+' · '+T.afF,'핀 측력 '+f0(S.FfU)+' N',fmt(S.MfU/1e3,2)+' N·m','붐-핀 조인트블록에 '+X.sockF+' mm 소켓 (붐 관통 금지). 붐 비틀림 '+fmt(X.MtBoomTail/1e3,2)+' N·m')}
${row('날개 고정 볼트 ×4','M4 나일론','6g 포드 관성 + 호버 피치 비틀림 30%',f0(X.FboltWing)+' N/개','≤ 250 N 이면 M4 나일론 OK (추락 시 끊어지는 퓨즈 역할), 넘으면 M5 나일론')}
${F.gear.type==='arch'?row('랜딩기어 판 ×2','카본판 폭 '+X.wG+' × 두께 '+X.tG,'발 1개 '+f0(X.FfootU)+' N (착지 4g×1.5)','팔 길이 '+f0(X.armG)+' mm','t = √(6M/(w·300MPa)). 아치당 M3 '+X.nBoltGear+'개, 동체 바닥 합판/카본 매립판'):row('착륙 다리 ×4',t(F.gear.legs.tube),'발 1개 '+f0(X.FfootU)+' N (단단한 착지 추정 '+f0(F.gear.legs.hard.Fleg)+' N)','소켓 아래 '+f0(F.gear.legs.Lcant)+' mm','붐 안장 엘보 소켓, 관 길이 '+F.gear.legs.h+' mm, PLA 발 — 옆 굽힘 '+f0(F.gear.legs.hard.sigLegSide)+' MPa')}
${row('푸셔 방화벽','일반 PLA '+X.tFw+' mm + 알루미늄 마운트 + M3 인서트 4개','추력 '+f1(D.push.T)+' N','–','동체 꼬리콘 벽 ≥ 2.4 mm(6 perimeter), 방화벽에서 날개 뒤볼트 프레임까지 Ø4 카본봉 2개(롱저론) 권장')}
</table></div>
<h3>스파·붐 규격 선택 방법</h3><p class="note">시판 규격(외경×내경) ${TUBE_STD.map(q=>q[0]+'×'+q[1]).join(', ')} 중에서 조건을 만족하는 가장 가는 것을 고릅니다. 조건을 만족하는 규격이 없으면 “규격 부족”으로 표시하고 검증표에 빨강이 뜹니다. 붐은 ① 굽힘응력 ≤ 150 MPa ② 최대추력 모터 기울어짐 ≤ 0.75° ③ 1차 굽힘 진동수(PLA 노드 유연성 ×0.85)가 호버 1P와 1.4배(또는 1/1.25배) 이상, 2P와 ±15 % 밖 ④ 외경/벽 ≤ 25 를 모두 만족해야 합니다.</p>`;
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
   row('배터리 셀 수',p.cells+'S ('+fmt(p.Vb,1)+' V)',L.isLM?L.motor.name+' 정격 '+L.motor.cells+'S (KV360 = 6S 전용, 공식 사양)':'리프트 프롭 11" 이하 4S, 12" 이상 6S')+
   row('리프트 모터당 호버 추력',gf(p.Thov),'CG가 ±'+F.cgRange+' mm 틀어지면 앞(또는 뒤) 모터 '+gf(p.ThovW))+
   row('리프트 모터당 최대 추력',gf(p.Tmax)+' (4개 '+fmt(4*p.Tmax/G,1)+' kgf)','추력/무게 '+fmt(p.TWact,2)+' (요구 ≥ '+REQ3.TW+' → 모터당 '+gf(p.Treq)+'), 최악 CG 시 여유 '+fmt(p.headroomWorst,2)+'배 (≥ 1.7)'+(L.isLM?' · '+L.motor.src:''))+
   (L.isLM?row('리프트 모터 (보유)',L.motor.name+' · '+L.motor.kv+'KV · '+L.motor.mass+' g · Ø55.6×33.9','배터리 끝(3.5 V/셀) 최대 '+gf(L.Tlow)+' · 만충 전류 '+fmt(L.ImaxFull,1)+' A · '+L.motor.bolt+' — 추력 스탠드로 실측해 바꿀 것'):'')+
   row('호버 시간 (호버만)',fmt(p.hoverMin,1)+' 분','배터리 '+fmt(p.Ebat)+' Wh × 80 % ÷ 호버 '+fmt(4*p.PhovE)+' W')+
   row('리프트 프롭 / 최대 rpm',L.inch+'" / '+fmt(p.rpmMax),(L.isLM?'C_T '+fmt(L.ct,3)+' (T-MOTOR CF 프롭 역산), 기하 상한 '+L.geoIn+'" · 예: T-MOTOR 16x5.4 CF (최적 4000~6000 rpm, https://store.tmotor.com/product/polish-carbon-fiber-16x5_4-prop.html)':'C_T 0.11 가정, 피치 4~5" 멀티콥터용'))+
   row('리프트 모터 KV',fmt(p.kvLift)+' 이상'+(L.isLM?' (보유 '+L.motor.kv+'KV)':' (권장 '+fmt(p.kvLift)+'~'+fmt(1.3*p.kvLift)+')'),'KV = rpm ÷ ('+p.cells+'셀×3.7×0.85)')+
   row('리프트 전력 (모터당) 호버 / 최대',fmt(p.PhovE)+' W / '+fmt(p.PmaxE)+' W','호버 합계 '+fmt(4*p.PhovE)+' W, 호버 추력비 ≈ '+fmt(100*p.thrHover)+' %')+
   row('리프트 ESC',p.escLift+' A'+(L.isLM&&L.motor.esc?' ('+L.motor.esc.name+')':' 이상')+' ×4','최대전류 '+fmt(p.Ilift,1)+' A (만충 '+fmt(p.IliftFull,1)+' A, 호버 '+fmt(p.IliftHov,1)+' A) — 정격의 '+fmt(100*p.Ilift/p.escLift)+' %')+
   row('푸셔 모터 / 프롭',(P.isPM?P.motor.name+' · '+P.cells+'S · '+P.propName:'경험식 · '+P.inch+'×'+p.pitchIn+'"'),P.isPM?'정추력 '+fmt(p.Tp,1)+' N · '+fmt(p.Tp15,1)+' N @15 m/s · 천이 '+fmt(p.TpTr,1)+' N @'+fmt(p.Vtr,1)+' · 순항 최대 '+fmt(p.TpCr,1)+' N @'+fmt(p.Vcr,1)+' m/s ('+(P.motor.model?'APC 12×10E 공식 Ct·Cp × 0.92 + 모터 KV·R 평형, ±15 % 추정, '+P.motor.src:'표 + 모터 모델, ±15 % 추정, m5020_pusher.md')+') · 모터 무게 '+P.motor.mass+' g '+P.motor.massSrc:'순항 '+fmt(p.Vcr,1)+' m/s에서 피치속도 ≈ 1.35×순항')+
   row('푸셔 프롭 상한',fmt(2*P.RpMax/IN,1)+'″ ('+(P.rule==='2d'?'2D':'3D 후류')+' 규칙)','2D(옛) '+fmt(2*P.Rp2D/IN,1)+'″ · 3D '+fmt(2*P.Rp3D/IN,1)+'″ = min(붐 여유 15, ∩ 수평판 여유 20, 후류 0.8·Rp + 10 ≤ 디스크 최근접 '+fmt(P.wakeGap)+' mm)')+
   row('푸셔 KV / 최대 전력',(P.isPM?P.motor.kv+'KV (보유)':fmt(p.kvPush)+' 이상')+' / '+fmt(p.PpE)+' W ('+fmt(p.Ipush,1)+' A)','ESC '+p.escPush+' A'+(P.isPM&&P.motor.esc?' ('+P.motor.esc.name+')':' 이상')+' (BEC 없는 것 + 별도 5~6V BEC)')+
   row('푸셔 전원',{boost:'6S→12S 승압기 (M5020 비교용)',shared:'6S 배터리 하나 (리프트·푸셔·전장 공용)'}[p.supply],p.supply==='boost'?'효율 '+p.etaBoost+' · 입력 '+fmt(p.IboostIn,1)+' A → '+p.boostMod.n+' '+p.boostMod.g+' g (판매자 표기) · 동체 뒤 ESC 칸':'DECISIONS 2026-10-05 — 전원 모듈 하나, BATT2 없음')+
   row('푸셔 계통 CG 모멘트',fmt(p.pushMom,1)+' kg·mm (CG 뒤)','모터·프롭·ESC'+(p.supply==='boost'?'·승압기':'')+' → 배터리 중심을 약 '+fmt(-p.dxBatPush)+' mm 앞으로 두어 상쇄 (CG 맞춤 위치에 이미 반영)')+
   row('순항 속도 · 전력',fmt(p.Vcr,1)+' m/s · 푸셔 '+fmt(p.PcrProp)+' W + 전장 '+A.P_AV+' W','최대 비행거리 속도 (V/P 최대, 탐색 '+fmt(A.Vlo,1)+'~32 m/s). 항력 '+fmt(p.Dcr,1)+' N (L/D '+fmt(p.LDcr,1)+', 최대 L/D '+fmt(A.LDmax,1)+' @'+fmt(A.VLDmax,1)+' m/s) · 추진 효율 '+fmt(p.etaPush,2)+' · 최소 전력 속도 '+fmt(A.Vend,1)+' m/s ('+fmt(p.PendTot)+' W). 항력 면적 f '+fmt(A.fPar*1e4,0)+' cm² + SD7062 극선 + e '+A.eOsw+' (추정)')+
   row('배터리 용량',p.cells+'S '+p.mAh+' mAh ('+(p.batAuto?'자동':'입력')+', '+fmt(p.Ebat)+' Wh, 약 '+fmt(p.mBat)+' g, 길이 약 '+fmt(p.batLen)+' mm) → 시판 '+p.cells+'S '+p.mAhPack+' mAh',(p.batAuto?'자동 = 임무(이륙 1 + 착륙 1.5 분 호버, 천이 2회) + 순항 '+p.o.cruiseMin+' 분, 잔량 20 % ('+p.mAhE+' mAh) 와 방전율 기준('+p.mAhC+' mAh) 중 큰 쪽':'고급 입력 “배터리 용량”')+'. 순간 '+fmt(p.Ipeak)+' A → '+fmt(p.Creq,1)+' C (팩 정격 '+p.batC+' C). 150 Wh/kg 가정 = Tattu 6S 6000 mAh 35C 885 g 수준 (https://www.buddyrc.com/products/tattu-35c-22-2v-6s-6000mah-lipo-battery-pack-with-xt60-plug)')+
   row('<b>임무 에너지 예산</b>','<b>'+fmt(p.mission.Ebat)+' Wh</b>','잔량 20 % '+fmt(p.mission.Ereserve)+' · 이륙 호버 1 분 '+fmt(p.mission.Eto,1)+' · 착륙 호버 1.5 분 '+fmt(p.mission.Eld,1)+' · 앞 천이 '+fmt(p.mission.tTr,1)+' s '+fmt(p.mission.EtrF,1)+' · 역천이 '+fmt(p.mission.tDecB,1)+' s '+fmt(p.mission.EtrB,1)+' → 순항 '+fmt(p.mission.Ecruise)+' Wh (호버 전력 '+fmt(p.mission.PhovTot)+' W, 추정)')+
   row('<b>비행거리 · 비행시간</b>','<b>'+fmt(p.mission.rangeKm,1)+' km · '+fmt(p.mission.tMissionMin,1)+' 분</b>','순항 '+fmt(p.mission.tCrMin,1)+' 분 × '+fmt(p.Vcr,1)+' m/s (전체 비행시간 = 순항 + 호버 2.5 분 + 천이). 최대 체공(최소 전력 '+fmt(A.Vend,1)+' m/s)이면 순항 '+fmt(p.mission.tEndMaxMin,1)+' 분 · '+fmt(p.mission.rangeEndKm,1)+' km. 모두 추정 — 비행 로그로 보정')+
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
   row('<b>추정 VTOL 무게 / 입력</b>','<b>'+fmt(p.mVest,2)+' / '+I.mVtol+' kg</b>','입력 ≥ 추정 × 1.10 이면 여유 10 % 확보 (REQUIREMENTS). 차이 '+fmt(p.payMargin)+' g = 페이로드(카메라) 여유'+(p.payMargin<0?' → 추정이 입력보다 '+fmt(-p.payMargin)+' g 무거움 (±20 % 추정 오차 안이면 실측 후 판단, 크면 “b에 맞춰 무게 채우기”)':''))+
   row('<b>추정 비행기 무게 / 입력</b>','<b>'+fmt(p.mPest,2)+' / '+I.mPlane+' kg</b>','VTOL 전용 부품 제외, 같은 배터리')+
   row('<b>CG를 비행 목표 xCGfly 에 맞추는 배터리 중심 x</b>','<b>'+fmt(p.xBat)+'</b>','가능 범위 '+fmt(p.xBatMin)+' ~ '+fmt(p.xBatMax)+(F.ext?' (코 '+F.ext+' mm 연장으로 맞춤)':''))+
   row('<b>무게중심 높이 z_CG (추정)</b>','<b>'+fmt(p.zCG,1)+'</b>','추력선 z '+fmt(P.z,1))+
   `</table></div><p class="note">출력물·카본 무게는 섹션 9의 출력 계획 값(일반 PLA 1.24 g/cm³, 단일벽 ${D.print.tW} mm, 내부 웹 = 외피의 25 %, CAD 추세 보정 ×${KCAL})을 그대로 씁니다. 리프트 모터 = ${L.isLM?L.motor.name+' '+L.motor.mass+' g (공식, 케이블 포함 — 저울 확인)':'최대추력(gf)/18 + 10 g'}, 푸셔 모터 = ${P.isPM?P.motor.name+' '+P.motor.mass+' g ('+P.motor.massSrc+')':'최대추력(gf)/18 + 10 g'}, LiPo 150 Wh/kg, 카본 1.55 g/cm³ 가정. 부품이 모이면 저울로 잰 값으로 바꾸고 배터리를 밀어서 CG를 맞추세요. 리프트 모터 4개는 CG 앞뒤로 같은 거리에 있으므로 CG 위치에 영향이 없습니다. 페이로드 칸(x ≈ ${fmt((F.comp.pay.x1+F.comp.pay.x2)/2)}, 배터리 바로 뒤)은 CG 근처라 무게중심 변화가 작습니다. 무거운 카메라를 코 끝에 달면 CG가 앞으로 당겨져 코 연장을 줄일 수 있습니다 (고급 입력 “코 연장”에 줄인 값 입력 후 검증표 확인).</p>`;
  h+=`<h3>리프트 모터 마운트 기울임 (요 조종력) · ArduPilot 초기값</h3><p class="note">쿼드플레인은 요(방향) 조종이 약하므로 리프트 모터 마운트 윗면을 붐 축 기준 <b>바깥쪽으로 3°</b> 기울여 출력하세요 (ArduPilot 기본 Quad-X 회전방향: 오른쪽 앞 M1 CCW, 왼쪽 뒤 M2 CCW, 왼쪽 앞 M3 CW, 오른쪽 뒤 M4 CW 일 때). 회전 방향을 반대로 쓰면 안쪽으로 기울입니다. 3°면 모터당 옆힘 ${fmt(p.Thov*Math.sin(3*DEG)/G*1000)} g × 팔 ${L.d} mm로 프롭 반토크보다 큰 요 모멘트가 추가되어 요 조종력이 약 2배가 됩니다.</p>
  <div class="tw"><table><tr><th class="l">파라미터</th><th>값</th><th class="l">설명</th></tr>`+
   row('Q_ENABLE / Q_FRAME_CLASS / Q_FRAME_TYPE','1 / 1 / 1','쿼드플레인, Quad, X')+
   row('Q_M_THST_HOVER','예상 '+fmt(p.thrHover,2),'호버 추력비 = 호버 추력 ÷ 최대추력 (추정). 시작값은 문서대로 0.25 또는 예상보다 낮게 + Q_M_HOVER_LEARN 2 → 첫 호버 후 학습값 (5단계 표)')+
   row('Q_ASSIST_SPEED',fmt(1.1*A.Vs_v,1)+' m/s','이 속도 아래로 떨어지면 리프트 모터가 도움')+
   row('AIRSPEED_MIN / ARSPD_FBW_MIN',fmt(1.3*A.Vs_v,0)+' m/s','천이 완료 속도 1.3·Vs')+
   row('AIRSPEED_CRUISE / TRIM_ARSPD_CM',fmt(A.Vcr,1)+' m/s','최대 비행거리 속도 (추정)')+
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
    `<div class="card"><div class="k">출력물 무게</div><div class="v">${fmt(R.mPrinted)} g</div><div class="s">일반 PLA · 예산 (목표 ${fmt(R.printTarget)} · 관문 ${fmt(R.printGate)} g, 부피 모델 ${fmt(R.mPrintedModel)} g)</div></div>`+
    `<div class="card"><div class="k">구조 전체 (추정)</div><div class="v">${fmt(R.mStruct/1000,2)} kg</div><div class="s">출력 ${fmt(R.mPrinted)} + 카본 ${fmt(R.mCarbon)} + 나사·인서트 ${fmt(R.mGlueHw)} g</div></div>`+
    `<div class="card"><div class="k">외피 두께</div><div class="v">${R.tW} mm</div><div class="s">동체 평균 ${R.tF} mm</div></div>`+
    `<div class="card"><div class="k">대략 출력시간</div><div class="v">${fmt(Object.values(R.byMat).reduce((s,m)=>s+m.h,0))} h</div><div class="s">프린터 1대 기준</div></div></div>`;
  h+=`<h3>출력 검사</h3><div class="tw"><table><tr><th class="l">항목</th><th>값</th><th class="l">기준 / 조치</th><th>판정</th></tr>`+
    R.chk.map(c=>`<tr><td class="l">${c.name}</td><td>${c.val}</td><td class="l">${c.rule}</td><td><span class="st ${c.st}">${{g:'양호',a:'주의',r:'불량'}[c.st]}</span></td></tr>`).join('')+`</table></div>`;
  const chTxt=q=>q&&q.n>1?' (시위 '+q.at.map(a=>Math.round(a*100)+'%').join('·')+'에서 앞/뒤 분할)':'';
  h+=`<h3>분할표 (Fusion에서 이 위치로 “분할 바디”)</h3><div class="tw"><table><tr><th class="l">부위</th><th>조각 수</th><th>분할 위치</th><th>조각 길이</th><th>바닥 단면</th><th class="l">재료</th><th class="l">출력 방향</th></tr>`+
    segRow('중앙날개 (y)',R.cuts.C,W.cr+'×'+fmt(0.14*W.cr)+chTxt(R.chC),'PLA','뿌리 쪽 면을 베드에')+
    segRow('외측 패널 ×2 (y)',R.cuts.O,W.cr+'→'+W.ct+chTxt(R.chO[0]),'PLA','안쪽(긴 시위) 면을 베드에')+
    segRow('보조익 ×2 (y)',R.cuts.A,fmt(0.25*W.chord(W.ail.y1))+'×'+fmt(0.05*W.chord(W.ail.y1)),'PLA','안쪽 면을 베드에, 힌지면이 Y축과 평행')+
    segRow('동체 (x)',R.cuts.F,F.W+'×'+F.H+(R.fusHalves>1?' (좌우 반쪽)':''),'PLA','분할면을 베드에, 코 쪽이 위')+
    segRow('수평꼬리 (y)',R.cuts.S,T.ch+'×'+fmt(T.tS),'PLA','분할면을 베드에, 브림 8 mm')+
    segRow('수직꼬리 ×2 (z)',R.cuts.Fin,T.cfr+'×'+fmt(T.tFr),'PLA','뿌리면을 베드에')+
    `</table></div><p class="note">조각 경계마다: 날개·꼬리 = 접착면(끝면) 상하 3층 + 끝면 아래 3 mm만 채움 15 % (슬라이서 높이 범위 수정자). 동체 = 아래 조각 안쪽에 10 mm 겹침 칼라(바깥 지름 −2×${R.tF}−0.2 mm 틈). 주스파 튜브와 뒤 스파 봉이 모든 조각을 관통해 정렬을 잡아 주므로 별도 핀은 필요 없습니다.</p>`;
  h+=`<h3>부품별 재료 · 무게 · 출력시간</h3><div class="tw"><table><tr><th class="l">부품</th><th>개수</th><th class="l">재료</th><th>무게 g</th><th>필라멘트 g</th><th>시간 h</th><th class="l">출력 방향</th></tr>`+
    R.parts.map(p=>tr(p.n,p.q,MAT[p.mat].n,p.g,p.fil,p.h,p.how)).join('')+`</table></div>`;
  h+=`<div class="tw"><table><tr><th class="l">재료</th><th>출력물 g</th><th>필라멘트 g (지지대·브림 8 %)</th><th>구매 권장 g (실패 여유)</th><th>시간 h</th><th class="l">슬라이서 설정</th></tr>`+
    Object.entries(R.byMat).map(([k,m])=>tr(MAT[k].n,m.g,m.fil,m.buy,m.h,MAT[k].set)).join('')+`</table></div>`;
  h+=`<h3>카본 부품 (구매 · 절단)</h3><div class="tw"><table><tr><th class="l">부품</th><th>무게 g</th></tr>`+R.carbon.map(c=>tr(c.n,c.g)).join('')+tr('<b>합계</b>','<b>'+R.mCarbon+'</b>')+`</table></div>`;
  h+=`<h3>일반 PLA 외피 조각 슬라이서 설정 (그대로 입력)</h3><div class="tw"><table><tr><th class="l">항목</th><th class="l">날개·꼬리 조각</th><th class="l">동체 조각</th></tr>`+
    tr('벽(외곽선) 수','1','1 (해치 둘레·이음부는 높이 범위 수정자로 2)')+tr('목표 벽 두께',R.tW+' mm (라인 폭 '+R.tW+')',R.tF+' mm')+tr('채움','0 % (내부 웹은 CAD 0.1 mm 슬롯으로)','0 %')+tr('슬라이스 간격 닫기 반경','0.01 mm','0.01 mm')+tr('상단/하단 층','0 / 0 (접착면만 높이 범위 수정자로 3층)','0 / 3 (칼라 쪽)')+
    tr('솔기(seam) 위치','뒷전(TE) 끝','윗면 중심선 (rev3.8: 해치는 따로 출력)')+tr('브림','5 mm (꼬리 8 mm)','5 mm')+tr('Bambu Studio','“자동 유량 보정” 끔, 최대 체적속도 8 mm³/s, 스파이럴 Z 홉','같음')+tr('색','흰색/밝은색 (검정은 여름 햇볕에 60 °C 넘어 휨)','같음')+`</table></div>`;
  h+=`<h3>Fusion에서 출력용으로 준비하기</h3><ol class="steps">`+
    `<li>날개·꼬리는 <b>셸 하지 말고 꽉 찬 바디</b>로 둡니다. 슬라이서가 벽 1줄 + 채움 0 %로 속을 비웁니다.</li>`+
    `<li><b>내부 웹(지오데식)</b>: 평면도(XY) 스케치에 ±45° 대각선을 시위방향 간격 ${fmt(0.30*W.cr)} mm (끝에서 ${fmt(0.30*W.ct)} mm)로 그리고, 주스파·뒤 스파 위치에는 y방향 직선을 추가 → <b>돌출 잘라내기 두께 0.1 mm, 위아래 전체 관통</b>. 0.1 mm 틈은 노즐보다 좁아서 슬라이서가 틈 양쪽 벽을 붙여 2줄짜리 웹으로 출력하고, 외피에는 머리카락 같은 선만 남습니다. 슬라이서의 <b>“슬라이스 간격 닫기 반경(slice gap closing radius)” = 0.01</b> 로 바꾸세요 (기본 0.049면 틈이 메워져 웹이 사라짐).</li>`+
    `<li>스파 구멍(Ø${fmt(S.centre.D+0.3,1)} / Ø${fmt(S.outer.D+0.3,1)} / Ø${fmt(S.rearRod+0.3,1)})은 그대로 두면 자동으로 튜브 슬리브(벽 1줄)가 생깁니다. 서보 포켓 둘레는 0.1 mm 틈으로 감싸서 벽을 만듭니다.</li>`+
    `<li>분할표의 위치에 YZ/XZ 평면을 만들고 <b>분할 바디</b>. 각 조각을 <b>마우스 오른쪽 → 메시로 저장(3MF)</b>, 파일명은 <code>W_C1.3mf, W_O1R.3mf …</code>처럼 위치를 붙입니다. 왼쪽 패널은 미러 바디를 따로 내보냅니다.</li>`+
    `<li>동체 꼬리콘 끝(S11 면, x=${F.L})은 <b>열어 둡니다</b>. 세워 출력할 때 맨 위의 평평한 지붕은 채움 0 %로는 실패하므로, 대신 별도 PLA 방화벽(${D.struct.tFw} mm, 알루미늄 모터 마운트)이 6 mm 턱으로 끼워지고 M3 4개로 고정됩니다.</li>`+
    `<li>해치 (rev3.8): 넓은 해치 두 장 A·B (x ${F.hatch.x1} ~ ${F.hatch.x2}, 경계 ${F.hatch.cut}, 옆 이음선 z ${F.hatch.seamZ}) 를 따로 출력 (뒤끝을 베드에, 브림 8 mm). 닫기: A 앞 혀를 기수 지붕 밑에 넣고 내림 → B 앞 가장자리로 A 뒤 혀를 덮고 내림 → 토글 걸쇠 ${F.hatch.latch.n}개 잠금. 열기는 반대 순서.</li>`+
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
시위 고정  입력 “시위 고정” > 0 이면 cr = 입력값 (기본 235, REQUIREMENTS). 이때 Vs = √(2mg/(ρ·S·CLmax)) 는 결과값, 상한 12 m/s · 날개하중 ≤ 110 g/dm²
MAC        = ∫c² dy / ∫c dy ,  y_MAC = ∫c²y dy / ∫c² dy,  면적도심 ȳ = ∫c·y dy / ∫c dy (스파 하중 팔)
AR         = b²/S,   WCL = m[g] / S[dm²]^1.5
동체       L0 = max(0.35b, x_T/0.46),  x_T = SHAPE R-F4 수렴각 식,  W = max(120, 0.072b),  H = max(115, 0.069b),  주익 LE = 0.54·L0 + 코연장
코 연장    배터리 중심이 S2+10+팩길이/2 보다 앞이어야 CG가 맞으면, S3~S4 사이에 직선 구간을 넣어 자동 연장 (할선법)
CG         x = xLE + 0.30·MAC
붐 간격   yb = max(b/6, need) (SHAPE R-B1: 팁↔동체 max(20, 0.13D), 천이·순항 후류 3D, 푸셔 팁↔붐 15),  ρ = 2yb/b ≤ 0.36
수평꼬리   xs = max(xLE + 3.30·MAC, x_r + R + max(25, 0.15R) + 1.15c_v − c_h),  c_h = max(Vh 0.60·S·MAC/(2yb·lh), 2yb/7, 120),  설치각 0°
수직꼬리   hf = max(Rp + (z_thr − z_B) + 20 + (xs − x_P)·tan6°, 0.25·2yb),  c_v = max(0.045·S·b/(2.15·hf·lh), 100), 뿌리 1.15·c_v,  Vv = Sv·lv/(S·b)
양력경사   a = 2πA/(2+√((A/κ)²+4))  (Helmbold, κ 주익 0.90 / 꼬리 0.95)
중립점     NP/MAC = 0.25 + η·Vh·(a_t/a_w)·(1 − 2a_w/(πAR)) − 0.526·Wf²·L/(S·MAC),  η = 0.90(∩) / 1.0(U)
           SM = NP − 0.30  (현재 ${fmt(A.SM*100,1)} %),  CG 허용 = NP−0.22 ~ NP−0.08 MAC
트림       CL_t = (Cm + CL·(h_CG − h_ac)) / (η·Vh_CG),  i_t = CL_t/a_t − α + ε   (현재 ${fmt(A.itExact,1)}° → 도면 0°)
리프트 프롭 SHAPE R-L1 기하 상한(13~18″ 중 ρ ≤ 0.36 에 드는 가장 큰 인치), 단 ≤ 18" (MN501-S 공식 권장 17~18"). 경험식은 D = √(4·T_hover/(π·94.5))
리프트 추력 T_max = 표[프롭"] (6S 22.2 V, 100 %: 13" 1.43 · 15" 2.43 · 16" 2.95 · 17" 3.32 · 18" 3.97 kgf, 추정) × (V/22.2)^1.75,  추력/무게 = 4·T_max/(m·g) ≥ 1.7 (배터리 끝 21 V ≥ 1.55, DECISIONS 2026-10-09)
호버 시간  t = 0.8·E_bat / (4·P_hov),  P_hov = T^1.5/√(2ρA)/(FM 0.5875·η 0.80 = 0.47, MN501-S 공식 표 역산)
모터 간격  d = max(0.25b, TE+15+R−xCG (후류 겹치면 x_pusher+40+R−xCG), xCG−xLE+R+15),  앞 = xCG−d, 뒤 = xCG+d
푸셔       AT3520 KV550 + APC 12×10E (6S): T(V) = Ct(J)·ρn²D⁴·0.92, 모터 (V − n/KV)/R = I, K_t(I − I0) = Cp·ρn²D⁵/2π  (R 0.14 Ω, I0 1.2 A, 추정)
           프롭면 x = 동체 끝 + 모터 길이 65 + 8 (경험식: D = √(4·0.5·m_vtol·g/(π·320)))
           반지름 ≤ 3D 후류 규칙 min(yb − r_boom − 15, [∩] zStabUnder − z_thr − 20, (√((yb−R)²+(z_prop−z_thr)²) − 10)/0.8)   (2D 옛 규칙: min(yb − r_boom − 15, yb − R − 5))
항력       D = q·S·cd_SD7062(CL, Re) + q·f + q·S·CL²/(π·0.80·AR),  f = 1.10·Σ 부품 CdA (b 1800 약 190 cm²)
순항       V_cr = argmax V / (P_푸셔(D(V), V) + 10 W) (1.4Vs ~ 32 m/s),  천이 요구 (T(1.3Vs) − D)/m ≥ 1 m/s²,  순항 최대추력 ≥ 1.2·D
비행거리   E_순항 = 0.8·E_bat − (호버 1 + 1.5 분) − 천이 2회,  거리 = E_순항 / P_순항 × V_cr  (배터리 6S 하나, 150 Wh/kg)
시위      c ≤ 250 (날개 조각만, 세워서 + 대각), 그 밖의 출력물 240×240×240 · 대각 허용 · 합친 중앙 조각 시위 ≤ 240 · 조각 높이 ≤ min(Z − 6, 240)
주스파     극한 6g, M_join = 6g·m·g·(S_외/S)·ȳ_외,  M_root = 6g·m·g/2·ȳ,  튜브 100% 부담, σ ≤ 350 MPa
소켓 깊이  외측 ins ≥ max(50, 4D, √(6M/(D·15 MPa))), 외측 스파 ≥ Ø12/10 롤랩 / 중앙 ins ≥ max(30, 3D, √…)
스파 회전  M_t = 0.5·(T_max − T_hov)·d (×1.5),  τ = M_t·(D/2)/J ≤ 100 MPa,  핀 F = M_t/D → 카본 F/(3t) ≤ 150, PLA F/(3·L_b) ≤ 15 MPa
노드 비틀림 θ = M_t / [(G·J_스파 + 0.5·4A²G_PLA·t/둘레)/L + s²·(k_스파⁻¹ + k_뒤튜브⁻¹)⁻¹] ≤ 0.5°,  G 15 GPa, 뒤 스파 Ø8/6 튜브
붐 관통볼트 M = 1.5·2·(Q + T·sin3°·h),  Q = P_축/ω,  F = M/OD → 카본 지압 F/(3t) ≤ 150, M3 전단 F/5.03, PLA F/(3·3.5) ≤ 15 MPa
붐         M_앞 = 1.5·T_max·(x_spar − x_f),  M_뒤 = max(1.5·T_max·(x_r − x_rear), 6g·g·(m_mot·a_R + m_tail·a_T) + 1.5·L_t/2·a_T)
           σ ≤ 150 MPa, 기울어짐 θ = T_max·a²/(2EI) ≤ 0.75°, f_n = 0.85·√(3EI/a³ / m)/2π (m = 모터+프롭+마운트 + 0.236·보)
           호버 1P 와 1.4배 분리, 2P 와 ±15 % 밖, 스풀업 통과 스로틀 ≈ f_n/n_max (≤ 15 % 면 아이들에서만)
꼬리 스파  수평판 δ = 5wL⁴/(384EI) ≤ 1% 폭,  핀 δ ≤ 2% 높이,  L_t = q_D·S_h·0.8 (V_D ${D.spar.VD} m/s)
랜딩기어   높이 = max(0.04b, 바닥 − (추력선 − R_push − 30)),  아치 x = CG ± 0.15·L0, 판 t = √(6M/(w·300))
출력분할   조각 길이 ≤ 프린터 Z − 6, 부품 자리를 피해 분할 (smartCuts)</div>
<p class="note">기준 데이터: 상용 쿼드플레인 78종 중앙값 — 동체/날개폭 0.344, 붐간격/날개폭 0.322, 테이퍼 0.64, 리프트모터 앞뒤간격/날개폭 0.31, 수직꼬리높이/날개폭 0.069 (이 설계는 핀 높이를 SHAPE R-T5 푸셔 후류 규칙으로 정해 ∩ 수평판을 후류 위로 올림). 데이터셋 회귀: MTOW ≈ 5.0 kg × (b/1800)^2.51 (상용기는 날개하중이 훨씬 큼).</p>`;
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
  const ids=['in_b','in_mp','in_mv','in_tail','in_printer','in_vs','in_cl','in_chord','in_motor','in_lprop','in_cells','in_pmotor','in_pprop','in_psup','in_prule','in_battery','in_bat','in_batc','in_printg','in_pitot','in_wingb','in_wingw','in_wingf','in_vcr','in_taper','in_boom','in_bedx','in_bedy','in_bedz','in_nose','in_gear'];
  const readInputs=()=>({b:+$('in_b').value,mPlane:+$('in_mp').value,mVtol:+$('in_mv').value,tail:$('in_tail').value,printer:$('in_printer').value,Vs:+$('in_vs').value,CLmax:+$('in_cl').value,taper:+$('in_taper').value,boomRatio:+$('in_boom').value,bedX:+$('in_bedx').value,bedY:+$('in_bedy').value,bedZ:+$('in_bedz').value,noseExt:($('in_nose').value.trim()===''?'auto':+$('in_nose').value),gear:$('in_gear').value,chord:($('in_chord').value.trim()===''?0:+$('in_chord').value),liftMotor:$('in_motor').value,liftProp:($('in_lprop')?+$('in_lprop').value:0),cells:+$('in_cells').value,pushMotor:$('in_pmotor').value,pushProp:+$('in_pprop').value,pushSupply:$('in_psup').value,pushRule:$('in_prule').value,battery:$('in_battery').value,batMah:+$('in_bat').value||0,batC:+$('in_batc').value||30,printG:+$('in_printg').value||0,pitot:+$('in_pitot').value,wingBuild:$('in_wingb').value,wingWalls:+$('in_wingw').value,wingInfill:+$('in_wingf').value,Vcr:+$('in_vcr').value||0});
  const hint=()=>{ const b=+$('in_b').value; $('mhint').textContent=b>0?'설계 기준 4.4 kg(여유 10 % 포함, b 1800) · 1.5~2.5 m 데이터 1기뿐이라 축척은 참고만':''; };
  let D=null;
  function render(){
    hint();
    try{ const I=readInputs(); if(!(I.b>=600&&I.mVtol>0&&I.mPlane>0&&I.mPlane<=I.mVtol&&I.taper>0.2&&(I.boomRatio===0||I.boomRatio>0.1))) throw new Error('입력값 확인 (비행기 무게 ≤ VTOL 무게)');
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
  try{ const q=new URLSearchParams(location.search); const map={b:'in_b',mp:'in_mp',mv:'in_mv',tail:'in_tail',vs:'in_vs',taper:'in_taper',boom:'in_boom',printer:'in_printer',nose:'in_nose',gear:'in_gear',chord:'in_chord',motor:'in_motor',lprop:'in_lprop',cells:'in_cells',pmotor:'in_pmotor',pprop:'in_pprop',psup:'in_psup',prule:'in_prule',battery:'in_battery',bat:'in_bat',batc:'in_batc',printg:'in_printg',pitot:'in_pitot',wingb:'in_wingb',wingw:'in_wingw',wingf:'in_wingf',vcr:'in_vcr'}; for(const k in map) if(q.has(k)) $(map[k]).value=q.get(k);
    const P=PRINTERS[$('in_printer').value]; if(P){ $('in_bedx').value=P.X; $('in_bedy').value=P.Y; $('in_bedz').value=P.Z; } }catch(e){}
  render();
}
/* =====================================================================
   스윕 진입점 (순수 함수, DOM 없음) — 닫힘 탐색 + 비행거리 (DECISIONS 2026-10-05 "비행거리 최대화")
   designSummary({b, chord, batMah, batC, ...그 밖의 computeDesign 입력}) :
     mVtol 을 닫힘 무게(입력 ≥ 1.10 × 무게예산 추정, autoMass)로 정하고 그 무게에서 요약 숫자·필수 조건 판정·비행거리를 돌려줌.
     mVtol 을 주면 무시(닫힘 무게로 다시 구함). batMah 0 = 자동(임무 + 순항 20 분). 오류는 {error} 로.
   sweep(bs, chords, base, mAhs) : b × chord (× 배터리 mAh) 격자의 designSummary 배열
   node 에서: node tools/calc_sweep.js --b 1700:2500:100 --chord 235,250 --mah 4000:12000:1000 (사용법은 그 파일 머리말)
   ===================================================================== */
/** 필수 조건 (DECISIONS 2026-10-05 · 작업 지시): 판정 한계는 여기 한 곳 */
const HARD={TW:REQ3.TW,TWsag:REQ3.TWsag,printGate:REQ3.printGateG,Vs:REQ3.Vs,acc:1.0,crRatio:1.2,sparMPa:350,boomMPa:150,vib:1.0,pieceMax:PART_MAX,chordMax:CHORD_MAX_WING,margin:1.10,rhoMax:0.36};
const I_battery=base=>base.battery||'gtech22000';
function designSummary(inp){
  const base=Object.assign({b:2050},inp||{}); delete base.mVtol; delete base.mPlane;
  const r2=v=>Math.round(v*100)/100, r1=v=>Math.round(v*10)/10;
  try{
    const am=autoMass(base);
    let D=computeDesign(Object.assign({},base,{mVtol:am.mVtol,mPlane:am.mPlane}));
    // autoMass 는 mPlane = 0.7·m 으로 닫고 돌려줄 때 mPlane 을 바꿈(배선 추정이 mPlane 에 비례) → 마지막 확인: 닫힐 때까지 0.05 kg 씩
    for(let k=0;k<20&&am.mVtol<1.10*D.parts.mVest-1e-9;k++){ am.mVtol=+(am.mVtol+0.05).toFixed(2); D=computeDesign(Object.assign({},base,{mVtol:am.mVtol,mPlane:am.mPlane})); }
    const W=D.wing,A=D.aero,L=D.lift,P=D.push,p=D.parts,R=D.print,S=D.spar,B=D.boom,X=D.struct,T=D.tail,ms=p.mission;
    const vib1=B.nHov/B.fn, vibMargin=Math.max(vib1/1.4,(1/vib1)/1.25);   // ≥ 1 이면 기준(1P/fn ≥ 1.4 또는 fn/1P ≥ 1.25) 통과
    const red=D.checks.filter(c=>c.st==='r').map(c=>c.grp+': '+c.name);
    const printRed=D.checks.filter(c=>c.grp==='3D 프린트'&&c.st==='r').map(c=>c.name);
    const maxPiece=Math.max(R.cuts.F.maxSeg,R.cuts.O.maxSeg,R.cuts.C.maxSeg,R.cuts.S.maxSeg);
    const converged=isFinite(am.mVtol)&&am.mVtol<60&&am.mVtol>=1.10*p.mVest-1e-9;
    const pass={
      closure:converged,
      TW:p.TWact>=HARD.TW, TWsag:L.TWlow>=HARD.TWsag,
      stall:A.Vs_v<=HARD.Vs,
      transition:p.accTr>=HARD.acc,
      cruiseThrust:p.TpCr>=HARD.crRatio*p.Dcr,
      spar:!S.outer.over&&!S.centre.over&&S.outer.sig<=HARD.sparMPa&&S.centre.sig<=HARD.sparMPa,
      boom:!B.tube.over&&B.sig<=HARD.boomMPa&&vibMargin>=HARD.vib,
      battC:p.Creq<=p.batC,
      print:maxPiece<=Math.min(HARD.pieceMax,R.Zu)&&W.cr<=HARD.chordMax&&printRed.length===0,
      shape:L.rho<=HARD.rhoMax+1e-9&&!L.geoFail&&!P.cut,
      energy:ms.enough,
    };
    const fails=Object.keys(pass).filter(k=>!pass[k]);
    return {
      inputs:{b:W.b,chord:+base.chord||0,batMah:+base.batMah||0,batC:p.batC,pushMotor:P.motorKey,pushSupply:P.supply,pushRule:P.rule,liftProp:+base.liftProp||0},
      wing:{cr:W.cr,S_m2:r2(W.S/1e6),AR:r2(W.AR),wingLimit:W.wingLimit},
      shape:{rho:Math.round(L.rho*1000)/1000,bc:W.bc,liftGeoIn:L.geoIn,dArm:L.d,xs:T.xs,ch:T.ch,cv:T.cv,hf:T.hf,Vh:Math.round(T.Vh*1000)/1000,Vv:Math.round(T.Vv*1000)/1000,
        fusL:D.fus.L,pushX:P.x,boomOD:B.OD},
      closure:{mVtol:am.mVtol,mPlane:am.mPlane,mVest:r2(p.mVest),ratio:r2(am.mVtol/p.mVest),margin:1.10,converged},
      lift:{prop:L.inch,cells:L.cells,TW:r2(p.TWact),TWsag:r2(L.TWlow),sagV:L.cells*3.5,TWok:p.TWact>=HARD.TW&&L.TWlow>=HARD.TWsag,
        hoverThrottle:r2(p.thrHover),ImaxFull:r1(L.ImaxFull),Ipeak:L.motor.Ipeak||null},
      aero:{Vs:r2(A.Vs_v),VsPlane:r2(A.Vs_p),Vcr:r1(A.Vcr),Vend:r1(A.Vend),Vtr:r1(A.Vtr),WL_gdm2:Math.round(A.WL_v),SM:r2(A.SM),LDcr:r1(p.LDcr),LDmax:r1(A.LDmax),fPar_cm2:Math.round(A.fPar*1e4)},
      battery:{preset:p.batPreset?I_battery(base):null,cells:p.cells,mAh:p.mAh,auto:p.batAuto,mAhPack:p.mAhPack,g:Math.round(p.mBat),Wh:Math.round(p.Ebat),C:r1(p.Creq),Crating:p.batC,Ipeak:Math.round(p.Ipeak),hoverMin:r1(p.hoverMin)},
      range:{km:r1(ms.rangeKm),cruiseMin:r1(ms.tCrMin),flightMin:r1(ms.tMissionMin),Vcr:r1(ms.Vcr),PcrW:Math.round(ms.PcrTot),
        maxEnduranceCruiseMin:r1(ms.tEndMaxMin),VendW:Math.round(ms.PendTot),
        budgetWh:{battery:r1(ms.Ebat),reserve20:r1(ms.Ereserve),takeoff1min:r1(ms.Eto),landing1_5min:r1(ms.Eld),transFwd:r1(ms.EtrF),transBack:r1(ms.EtrB),cruise:r1(ms.Ecruise)},
        hoverW:Math.round(ms.PhovTot),transFwd_s:r1(ms.tTr)},
      printed:{g:R.mPrinted,model_g:R.mPrintedModel,budget_g:R.printBudget,carbon_g:R.mCarbon,hw_g:R.mGlueHw,nParts:R.nParts,parts:R.parts.map(q=>({k:q.k,q:q.q,g:q.g})),maxPiece,pieceLimit:R.Zu},
      struct:{sparOuter:{tube:tubeTxt(S.outer),MPa:Math.round(S.outer.sig),allow:S.sigA,over:!!S.outer.over},
        sparCentre:{tube:tubeTxt(S.centre),MPa:Math.round(S.centre.sig),allow:S.sigA,over:!!S.centre.over},
        boom:{tube:tubeTxt(B.tube),MPa:Math.round(B.sig),allow:150,tilt:r2(B.tilt),over:!!B.tube.over},
        boomVib:{fn:Math.round(B.fn),f1P:Math.round(B.nHov),ratio1P:r2(vib1),margin:r2(vibMargin),resOK:X.resOK},nodeTwistDeg:r2(X.thetaN)},
      pusher:{motor:P.isPM?P.motor.name:'경험식',cells:P.cells,supply:p.supply,prop:P.propName,inch:P.inch,limitIn:r1(2*P.RpMax/IN),limit2D:r1(2*P.Rp2D/IN),limit3D:r1(2*P.Rp3D/IN),cut:P.cut,
        Tstatic:r1(p.Tp),Ttr:r1(p.TpTr),TtrReq:r1(p.TtrReq),accTr:r2(p.accTr),accTrSag:r2(p.accTrSag),Tcr:r1(p.TpCr),Dcr:r1(p.Dcr),crRatio:r2(p.TpCr/p.Dcr),
        Pcr:Math.round(p.Pcr),Pmax:Math.round(p.PpE),Imax:r1(p.Ipush),esc:p.escPush,
        boost:p.boostMod?{module:p.boostMod.n,g:p.boostMod.g,Iin:r1(p.IboostIn)}:null,cgMoment_kgmm:r1(p.pushMom),wakeClear:Math.round(D.clr.pushWake)},
      pass,fails,feasible:fails.length===0,
      xBat:Math.round(p.xBat),noseExt:D.fus.ext,red,nRed:red.length
    };
  }catch(e){ return {inputs:base,error:String(e&&e.message||e)}; }
}
function sweep(bs,chords,base,mAhs){ const out=[]; const ms=(mAhs&&mAhs.length)?mAhs:[null];
  for(const b of bs) for(const c of chords) for(const m of ms) out.push(designSummary(Object.assign({},base||{},{b,chord:c},m!=null?{batMah:m}:{}))); return out; }
if(typeof module!=='undefined') module.exports={computeDesign,autoMass,designSummary,sweep,HARD,REQ3,BATTERIES,PUSH_MOTORS,LIFT_MOTORS,pushPerf,cdSD7062,sectionCSV,sec0,sec1,sec2,sec3,sec4,sec5,sec6,sec7,secStruct,secParts,secP};
