from solve import *
At=0.00253; Ae=0.0011946; Af=0.000936
def legf(cdt=1.0,ke=1.0,kf=1.0): return 4*(cdt*At+0.9*ke*Ae+0.8*kf*Af)
f0=legf()
DRAGS={'bare':0,'fair(CD0.10)':legf(0.10)-f0,'fair(CD0.20)':legf(0.20)-f0,'fair+shape':legf(0.10,0.4,0.4)-f0}
FMASS={'bare':0,'fair(CD0.10)':64,'fair(CD0.20)':64,'fair+shape':64+24}
cfg=[('AT3520 KV550','12x10E',12,0,0),('AT3520 KV550','12x12E',12,0,0),('AT4120 KV500','12x10E',12,87,0),('AT4120 KV560','12x10E',12,82,19),('AT4125 KV540','12x10E',12,137,19)]
for Mn in ['M1','M2']:
  M=MODELS[Mn]
  for mot,pn,d,dmm,desc in cfg:
    mo=MOT[mot]; pr=prop(pn,d)
    for dl,dfx in DRAGS.items():
      if mot!='AT3520 KV550' and pn=='12x10E' and dl in('fair(CD0.20)',): continue
      dm=(dmm+desc+FMASS[dl])/1000; m=8.9+dm; Df=dragf(m,dfx)
      T=lambda v,Vb: maxAt(mo,pr,v,Vb,M)['T']
      a20=(T(20,21.6)-Df(20))/m; a20s=(T(20,21.0)-Df(20))/m; a21s=(T(21,21.0)-Df(21))/m
      t,x,_=transition(lambda v:T(v,21.6),Df,m,dt=0.02); ts,xs,_=transition(lambda v:T(v,21.0),Df,m,dt=0.02)
      clb=(T(21.5,21.6)-Df(21.5))*21.5/(m*G); clbs=(T(21.5,21.0)-Df(21.5))*21.5/(m*G)
      cr=T(21.5,21.6)/Df(21.5)
      print(f"{Mn} {mot:13s} {pn:6s} {dl:13s} m {m:.3f} a20 {a20:.2f} a20s {a20s:.2f} a21s {a21s:.2f} t21 {t if t is None else round(t,1)} t21s {ts if ts is None else round(ts,1)} x {xs:.0f} climb {clb:.2f}/{clbs:.2f} cr {cr:.2f} Dcr {Df(21.5):.1f}")
