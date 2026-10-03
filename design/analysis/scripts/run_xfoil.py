"""Run XFOIL (headless) for SD7062 and NACA 0009 polars. Output: ../xfoil/*.pol and polars.json"""
import subprocess, os, json, re
HERE=os.path.dirname(os.path.abspath(__file__)); XD=os.path.join(HERE,'..','xfoil')
EXE=os.path.join(HERE,'..','tools','xfoil699','xfoil.exe')
def run(load, tag, Re, a0, a1, da, ncrit=9):
    out=[]
    for seg,(s,e) in enumerate([(0,a1),(0,a0)]):
        pol=f'{tag}_Re{int(Re/1000)}k_{seg}.pol'
        p=os.path.join(XD,pol)
        if os.path.exists(p): os.remove(p)
        step=da if e>s else -da
        cmd=f"PLOP\nG F\n\n{load}\nPANE\nOPER\nVPAR\nN {ncrit}\n\nVISC {Re}\nITER 200\nPACC\n{pol}\n\nASEQ {s} {e} {step}\nPACC\n\nQUIT\n"
        subprocess.run([EXE],input=cmd,text=True,cwd=XD,capture_output=True,timeout=600)
        for line in open(p):
            t=line.split()
            if len(t)==7:
                try: out.append([float(x) for x in t])
                except ValueError: pass
    out=sorted({round(r[0],3):r for r in out}.values())
    return out
res={}
for Re in [60e3,100e3,150e3,200e3,300e3]:
    res[f'SD7062_{int(Re)}']=run('LOAD sd7062.dat','sd7062',Re,-6,18,0.5)
for Re in [60e3,100e3,160e3,250e3]:
    res[f'N0009_{int(Re)}']=run('NACA 0009','n0009',Re,-14,14,0.5)
json.dump(res,open(os.path.join(XD,'polars.json'),'w'))
for k,v in res.items():
    cl=max(v,key=lambda r:r[1]); cdmin=min(v,key=lambda r:r[2])
    print(k,'n',len(v),'CLmax %.3f @%.1f'%(cl[1],cl[0]),'CDmin %.4f @CL %.2f'%(cdmin[2],cdmin[1]))
