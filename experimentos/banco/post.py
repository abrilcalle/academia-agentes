# Banco (05/12/2026 10:00): mismos equipos de teams_base.pkl juzgados con otra matriz (reparto medio, USDC). Uso: python post.py mat_lib.pkl teams_postlib.pkl
import os, sys, pickle, numpy as np
sys.path.insert(0,"lab/src"); import equipos as eq, data as datamod
B = pickle.load(open("teams_base.pkl","rb"))
M = pickle.load(open(sys.argv[1],"rb")); days=M["days"]; R,E,P,G,L=M["R"],M["E"],M["P"],M["G"],M["L"]
fxd = {d.date(): v[3] for d, v in datamod.load_csv("loc/usdc_eur_1d.csv").items()}
last=fxd[min(fxd)]; lv=[]
for d in days: last=fxd.get(d,last); lv.append(last)
lv=np.array(lv); FXR=np.r_[0.0, lv[1:]/lv[:-1]-1]
ALL=list(eq.PARAMS)
def simulate(R,E,P,G,pr,L,fx):
    n,T=R.shape; val=np.empty(T); v=100.0; fp=np.zeros(n)
    for t in range(T):
        f=np.mean([eq.alloc(P[:,t-1],G[:,t-1],pr,p,L[:,t-1]) for p in ALL],axis=0) if t else np.mean([eq.alloc(np.zeros(n),np.zeros(n),pr,p) for p in ALL],axis=0)
        to=float(np.sum(np.abs(f-fp)*E[:,t-1])) if t else 0.0
        v*=1+float(np.dot(f,R[:,t]))+max(0,1-f.sum())*fx[t]-to*eq.COSTE_REPARTO; val[t]=v; fp=f
    return val
YRS=[2018,2019,2020,2021,2022,2023]
sl={y:slice(min(k for k,d in enumerate(days) if d.year==y),max(k for k,d in enumerate(days) if d.year==y)+1) for y in YRS}
for A in YRS:
    for t in B[A]:
        for y in YRS:
            s=sl[y]; tm=t["team"]
            t["s"][y]=eq.stats(days[s], simulate(R[tm,s],E[tm,s],P[tm,s],G[tm,s],t["pr"],L[tm,s],FXR[s]))
pickle.dump(B,open(sys.argv[2],"wb")); print("ok")
