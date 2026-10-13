"""Run XFOIL (headless) for SD7062 and NACA 0009/0010/0012 polars. Output: ../xfoil/*.pol and polars.json
   python run_xfoil.py            # all sets
   python run_xfoil.py N0012      # only the named set(s), merged into the existing polars.json"""
import subprocess, os, json, re, sys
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
        try:
            subprocess.run([EXE],input=cmd,text=True,cwd=XD,capture_output=True,timeout=90)
        except subprocess.TimeoutExpired:   # XFOIL sometimes stalls at high alpha / low Re: keep the points already written
            print('  timeout', pol)
        if not os.path.exists(p): continue
        for line in open(p):
            t=line.split()
            if len(t)==7:
                try: out.append([float(x) for x in t])
                except ValueError: pass
    out=sorted({round(r[0],3):r for r in out}.values())
    return out
SETS={
 'SD7062':('LOAD sd7062.dat','sd7062',[60e3,100e3,150e3,200e3,300e3,400e3],-6,18),   # 400k: cruise/VD at chord 235 (audit item 8)
 'N0009':('NACA 0009','n0009',[60e3,100e3,160e3,250e3],-14,14),
 'N0010':('NACA 0010','n0010',[100e3,160e3,250e3],-14,14),
 'N0012':('NACA 0012','n0012',[100e3,160e3,250e3],-14,14),   # rev3 Mugin tail: stab + fins NACA 0012 (computeDesign tcS/tcF 0.12)
}
only=[a for a in sys.argv[1:] if a in SETS]
PJ=os.path.join(XD,'polars.json')
res=json.load(open(PJ)) if (only and os.path.exists(PJ)) else {}
for name,(load,tag,Res,a0,a1) in SETS.items():
    if only and name not in only: continue
    for Re in Res:
        res[f'{name}_{int(Re)}']=run(load,tag,Re,a0,a1,0.5)
json.dump(res,open(PJ,'w'))
for k,v in res.items():
    cl=max(v,key=lambda r:r[1]); cdmin=min(v,key=lambda r:r[2])
    print(k,'n',len(v),'CLmax %.3f @%.1f'%(cl[1],cl[0]),'CDmin %.4f @CL %.2f'%(cdmin[2],cdmin[1]))
