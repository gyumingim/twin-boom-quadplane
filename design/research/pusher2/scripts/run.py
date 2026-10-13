from solve import *
import itertools, json
base_m=8.9; base_motor_g=218; base_esc_g=60
cands=[('AT3520 KV550','12x8E',12),('AT3520 KV550','12x10E',12),('AT3520 KV550','12x12E',12),('AT3520 KV550','13x8E',13),('AT3520 KV550','13x10E',13),
       ('AT4120 KV500','12x10E',12),('AT4120 KV500','12x12E',12),('AT4120 KV500','13x10E',13),
       ('AT4120 KV560','12x10E',12),('AT4120 KV560','12x12E',12),('AT4120 KV560','13x10E',13),
       ('AT4125 KV540','12x10E',12),('AT4125 KV540','12x12E',12),('AT4125 KV540','13x10E',13),
       ('AT4130 KV450','12x12E',12),('AT4130 KV450','13x10E',13),('AT4130 KV450','14x10E',14)]
res=[]
for Mn in ['M1','M2']:
  M=MODELS[Mn]
  ref=None
  for mot,pn,d in cands:
    mo=MOT[mot]; pr=prop(pn,d)
    st=maxAt(mo,pr,0,21.6,M); Imax=max(maxAt(mo,pr,v,21.6,M)['I'] for v in (0,10,15,20))
    esc_g=60 if Imax*1.3<=60 else (80 if Imax*1.3<=80 else 110)
    dm=(mo['m']-base_motor_g + esc_g-base_esc_g + (0.30*d*d-0.30*144))/1000
    m=base_m+dm
    out={'model':Mn,'motor':mot,'prop':pn,'dm_g':round(dm*1000),'esc':esc_g}
    for lab,dfx in [('bare',0.0),('fair',-0.0091),('fair+shape',-0.0091-0.0043*0.6-0.0030*0.6)]:
        Df=dragf(m,dfx)
        T20=maxAt(mo,pr,20.0,21.6,M)['T']; T20s=maxAt(mo,pr,20.0,21.0,M)['T']
        acc=(T20-Df(20.0))/m; accs=(T20s-Df(20.0))/m
        t,x,V=transition(lambda v: maxAt(mo,pr,v,21.6,M)['T'],Df,m)
        ts,xs,_=transition(lambda v: maxAt(mo,pr,v,21.0,M)['T'],Df,m)
        Tcr=maxAt(mo,pr,21.5,21.6,M)['T']; Dcr=Df(21.5)
        pc=powerFor(mo,pr,21.5,Dcr,M)
        out[lab]=dict(acc=round(acc,2),accs=round(accs,2),t21=None if t is None else round(t,1),t21s=None if ts is None else round(ts,1),x21=round(x),cr=round(Tcr/Dcr,2),Pcr=round(pc['P']),rpmcr=round(pc['rpm']),Dcr=round(Dcr,2))
    out.update(T0=round(st['T'],1),I0=round(st['I'],1),P0=round(st['P']),rpm0=round(st['rpm']),T15=round(maxAt(mo,pr,15,21.6,M)['T'],1),T20=round(maxAt(mo,pr,20,21.6,M)['T'],1),Imax=round(Imax,1),Ipk=mo['Ipk'],tipM=round(st['rpm']/60*3.1416*d*0.0254/343,2),rpmlim=round(150000/d))
    res.append(out)
json.dump(res,open('results.json','w'),indent=0)
for r in res:
    b=r['bare'];f=r['fair'];s=r['fair+shape']
    print(f"{r['model']} {r['motor']:13s} {r['prop']:6s} dm{r['dm_g']:+4d} esc{r['esc']} T0 {r['T0']:5.1f} I0 {r['I0']:5.1f} rpm0 {r['rpm0']} lim {r['rpmlim']} T15 {r['T15']:5.1f} T20 {r['T20']:5.1f} Imax {r['Imax']:5.1f}/{r['Ipk']} | bare a {b['acc']:.2f}/{b['accs']:.2f} t {b['t21']} cr {b['cr']} P {b['Pcr']} | fair a {f['acc']:.2f}/{f['accs']:.2f} t {f['t21']} cr {f['cr']} P {f['Pcr']} | shp a {s['acc']:.2f}/{s['accs']:.2f} t {s['t21']}")
