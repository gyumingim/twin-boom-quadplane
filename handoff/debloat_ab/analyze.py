import re,glob,os,csv,statistics as st,sys
OUT=r"C:\Users\a3162\Desktop\비행기\design\research\avionics\latency_runs"
RAW=r"C:\Users\a3162\AppData\Local\Temp\claude\c--Users-a3162-Desktop----\27548596-eef5-4a58-bd39-e92ba44d822c\scratchpad\debloat_ab\raw"
rows=[]
def clusters(ts,gap=10.0):
    n=0;last=None
    for t in sorted(ts):
        if last is None or t-last>gap: n+=1
        last=t
    return n
for f in sorted(glob.glob(os.path.join(OUT,"d0*_*.txt"))):
    name=os.path.basename(f)[:-4]; T=open(f,encoding='utf-8').read()
    r={'name':name,'cond':re.search(r'condition=(\w+)',T).group(1)}
    r['skin0']=re.search(r'skin_start=([\d.]+)',T).group(1); m=re.search(r'skin_end=([\d.]+)',T); r['skin1']=m.group(1) if m else '?'
    r['start']=re.search(r'start=(\S+ \S+)',T).group(1)
    r['cnt']=re.search(r'disabled-count-of-21=(\d+)',T).group(1)
    for R in ('R1','R2'):
        m=re.search(R+r' ALL\s+n=(\d+) lat_ms\[p50=([\d.]+) p99=([\d.]+) p99.9=([\d.]+) max=([\d.]+)\]',T)
        if not m: continue
        r[R]=dict(zip(['n','p50','p99','p999','max'],map(float,m.groups())))
        r[R]['gt5']=sum(int(x) for x in re.findall(R+r' (?:Accel|Gyro)\s.*>5ms=(\d+)',T))
        m=re.search(R+r' SPIKES events=(\d+) episodes=(\d+) verdict APP=(\d+) UP=(\d+) unknown=(\d+) withSYS=(\d+)',T)
        r[R].update(dict(zip(['ev','reads','APP','UP','UNK','SYS'],map(int,m.groups()))))
        sp=[(float(a)*1000,v) for a,v in re.findall(R+r' SPIKE t=([\d.]+)s.*-> (\S+)',T)]
        # cluster by t within 10ms, verdict of first
        cl=[];last=None
        for t,v in sorted(sp):
            if last is None or t-last>10: cl.append(v)
            last=t
        r[R]['clu']=len(cl); r[R]['cluAPP']=sum(v.startswith('APP') for v in cl); r[R]['cluUP']=sum(v.startswith('UP') for v in cl)
        r[R]['capped']=r[R]['reads']>40
    # raw csv: R1 rx-based clusters + excerpt
    p=os.path.join(RAW,name+'.csv')
    if os.path.exists(p):
        L=list(csv.reader(open(p)))[1:]
        for rcv in ('0','1'):
            ev=[x for x in L if x[0]==rcv]
            if not ev: continue
            t0=int(ev[0][2])+1_000_000_000
            spk=[(int(x[3])) for x in ev if int(x[2])>=t0 and int(x[3])-int(x[2])>5_000_000]
            r['csv'+rcv]=(len(spk),clusters([s/1e6 for s in spk]))
        # excerpt: rows within +-6 ms (rx) of any spike row
        T0={rc:int(next(x for x in L if x[0]==rc)[2])+1_000_000_000 for rc in set(x[0] for x in L)}
        L=[x for x in L if int(x[2])>=T0[x[0]]]
        spkrx=sorted(int(x[3]) for x in L if int(x[3])-int(x[2])>5_000_000)
        if spkrx:
            import bisect
            ex=[x for x in L if (lambda i:(i<len(spkrx) and spkrx[i]-int(x[3])<=6_000_000) or (i>0 and int(x[3])-spkrx[i-1]<=6_000_000))(bisect.bisect_left(spkrx,int(x[3])))]
            with open(os.path.join(OUT,name+'_spikes.csv'),'w',newline='') as g:
                g.write(f"# {name} raw excerpt: after 1 s warm-up skip, rows within 6 ms (rx) of any event with latency >5 ms. rcv 0=R1(AAudio cpu9),1=R2(dual cpu7); lat=rx-ts\n")
                w=csv.writer(g); w.writerow(['rcv','type','ts_ns','rx_ns','call','batch','cpu','gap_us','lat_ms'])
                for x in ex: w.writerow(x+[f"{(int(x[3])-int(x[2]))/1e6:.3f}"])
    rows.append(r)
import json;print(json.dumps(rows,indent=0))
