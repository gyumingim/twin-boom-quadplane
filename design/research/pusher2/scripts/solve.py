import json, numpy as np
from apc import Prop
G=9.81
MOT={ # kv, R_eff(motor+ESC, test-derived), I0 (6S, ~1.2x idle@10V), mass g (incl cable), peak A(180s), price, Pmax
 'AT3520 KV550':dict(kv=550,R=0.14,I0=1.2,m=218,Ipk=50,usd=79.99,Pmax=1100,D=43,L=65),
 'AT4120 KV500':dict(kv=500,R=0.095,I0=2.4,m=305,Ipk=75,usd=109.99,Pmax=1700,D=50,L=69),
 'AT4120 KV560':dict(kv=560,R=0.072,I0=2.9,m=300,Ipk=80,usd=109.99,Pmax=1800,D=50,L=69),
 'AT4125 KV540':dict(kv=540,R=0.066,I0=3.1,m=355,Ipk=85,usd=115.99,Pmax=2000,D=50,L=74),
 'AT4130 KV450':dict(kv=450,R=0.070,I0=3.0,m=408,Ipk=75,usd=119.99,Pmax=1800,D=50,L=79),
}
MODELS={'M1':dict(kt=0.92,cq=1.0,kq=1.0),  # project computeDesign convention
        'M2':dict(kt=1.10,cq=1.28,kq=1.07)} # fitted to T-Motor static bench (thrust x1.10, torque x1.28 vs APC)
PROPS={}
def prop(name,d):
    if name not in PROPS: PROPS[name]=Prop(name,d)
    return PROPS[name]
def maxAt(mot,pr,V,Vb,M):
    kv=mot['kv'];R=mot['R'];I0=mot['I0'];Kt=60/(2*np.pi*kv)*M['kq']
    lo=max(1.0, V/(0.95*pr.D)*60) ; hi=Vb*kv
    def resid(rpm):
        I=(Vb-rpm/kv)/R; T,Q,P=pr.TQ(rpm,V,kT=M['kt']); return Kt*(I-I0)-Q*M['cq']
    if resid(lo)<0: return dict(T=0,I=0,rpm=lo,P=0)
    for _ in range(60):
        mid=(lo+hi)/2
        if resid(mid)>0: lo=mid
        else: hi=mid
    rpm=lo; I=(Vb-rpm/kv)/R; T,Q,P=pr.TQ(rpm,V,kT=M['kt'])
    return dict(T=T,I=I,rpm=rpm,P=Vb*I)
def powerFor(mot,pr,V,Treq,M,Vb=21.6):
    kv=mot['kv'];R=mot['R'];I0=mot['I0'];Kt=60/(2*np.pi*kv)*M['kq']
    lo,hi=V/(0.95*pr.D)*60+1, 16000
    for _ in range(60):
        mid=(lo+hi)/2; T,Q,P=pr.TQ(mid,V,kT=M['kt'])
        if T<Treq: lo=mid
        else: hi=mid
    rpm=hi; T,Q,P=pr.TQ(rpm,V,kT=M['kt']); I=Q*M['cq']/Kt+I0; Vm=rpm/kv+I*R
    return dict(P=Vm*I,I=I*Vm/Vb,rpm=rpm)
DR=json.load(open('drag.json'))
def dragf(m,dfx=0.0):
    ks=sorted(float(k) for k in DR if k[0].isdigit()); 
    def tab(k): a=np.array(DR[str(k) if str(k) in DR else ('%g'%k)]['tab']); return a
    m=min(max(m,ks[0]),ks[-1]); i=max(1,min(np.searchsorted(ks,m),len(ks)-1)); a0=tab(ks[i-1]); a1=tab(ks[i]); w=(m-ks[i-1])/(ks[i]-ks[i-1])
    Vt=a0[:,0]; Dt=a0[:,1]*(1-w)+a1[:,1]*w; qt=a0[:,2]
    return lambda V: np.interp(V,Vt,Dt)+1.10*dfx*np.interp(V,Vt,qt)
def transition(Tf,Df,m,vmin=21.0,dt=0.01):
    V=0;x=0;t=0
    while t<120:
        a=(Tf(V)-Df(V))/m
        if a<=0.01: return None,x,V
        V+=a*dt;x+=V*dt;t+=dt
        if V>=vmin: return t,x,V
    return None,x,V
