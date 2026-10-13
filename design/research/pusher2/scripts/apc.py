import re, numpy as np, os
D=os.path.join(os.path.dirname(__file__),'apc')
def load(name):
    txt=open(os.path.join(D,f'PER3_{name}.dat'),encoding='latin-1').read()
    blocks={}
    for m in re.finditer(r'PROP RPM =\s+(\d+)(.*?)(?=PROP RPM|\Z)',txt,re.S):
        rpm=int(m.group(1)); rows=[]
        for line in m.group(2).splitlines():
            p=line.split()
            if len(p)>=15:
                try: rows.append([float(x) for x in p[:15]])
                except: pass
        a=np.array(rows)
        if len(a): blocks[rpm]=a
    return blocks
class Prop:
    def __init__(s,name,dia_in):
        s.name=name; s.B=load(name); s.D=dia_in*0.0254; s.rpms=sorted(s.B)
    def coef(s,rpm,J):
        # interpolate Ct,Cp in J for the two nearest rpm blocks
        rs=s.rpms; rpm=min(max(rpm,rs[0]),rs[-1])
        i=np.searchsorted(rs,rpm); i=max(1,min(i,len(rs)-1)); r0,r1=rs[i-1],rs[i]; w=(rpm-r0)/(r1-r0)
        out=[]
        for r in (r0,r1):
            a=s.B[r]; Jt=a[:,1]; ct=a[:,3]; cp=a[:,4]
            if J>Jt[-1]: out.append((ct[-1]-(J-Jt[-1])*0.5, cp[-1])) # beyond table: windmill-ish
            else: out.append((np.interp(J,Jt,ct),np.interp(J,Jt,cp)))
        ct=out[0][0]*(1-w)+out[1][0]*w; cp=out[0][1]*(1-w)+out[1][1]*w
        return ct,cp
    def TQ(s,rpm,V,rho=1.2,kT=0.92):
        n=rpm/60; J=V/(n*s.D); ct,cp=s.coef(rpm,J)
        T=kT*ct*rho*n*n*s.D**4; P=cp*rho*n**3*s.D**5; return T, P/(2*np.pi*n), P
