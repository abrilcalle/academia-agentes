import sys, runpy, numpy as np, pandas as pd, random, os
sys.argv=["x","data"]; os.environ["NSORT"]="1"
import io, contextlib
buf=io.StringIO()
with contextlib.redirect_stdout(buf):
    g=runpy.run_path("experimentos/banco/vencimientos_prev.py")
# ampliar a 2024-25
import glob
def carga(m):
    fs=sorted(glob.glob(f"data/{m}_eur_1h/*.csv")); df=pd.concat([pd.read_csv(f) for f in fs]); df["ts"]=pd.to_datetime(df["ts"])
    s=df.drop_duplicates("ts").set_index("ts")["close"].sort_index(); s=s[(s.index>="2018-01-01")&(s.index<"2026-01-01")]
    return s.resample("1h").last().ffill()
P=g["P"]; 
for m in list(P): P[m]=carga(m)
vi=pd.date_range("2018-01-05 08:00","2025-12-26 08:00",freq="7D")
ult=set(pd.Series(vi,index=vi).groupby([vi.year,vi.month]).last())
V=sorted(ult); T=[t for t in V if t.month in (3,6,9,12)]; O=[t for t in vi if t not in ult]
rets=g["rets"]
def per(lst):
    d={}
    for y,r in lst: d.setdefault('E' if y<=2021 else str(y) if y<=2023 else '24-25',[]).append(r)
    return {k:np.mean(v)*100 for k,v in d.items()}
reglas=[("despues",48,"alza"),("despues",72,"alza"),("despues",168,"alza")]
R=rets(V); RT=rets(T)
oy={}
for t in O: oy.setdefault(t.year,[]).append(t)
rng=random.Random(3); nulls={k:[] for k in reglas}; nullsT={k:[] for k in reglas}
for i in range(300):
    ev=sorted(sum((rng.sample(v,12) for v in oy.values()),[])); evt=sorted(sum((rng.sample(v,4) for v in oy.values()),[]))
    a=rets(ev); b=rets(evt)
    for k in reglas: nulls[k].append(per(a[k])); nullsT[k].append(per(b[k]))
for nombre,RR,NN in (("todos",R,nulls),("trim",RT,nullsT)):
  for k in reglas:
    real=per(RR[k]); print(nombre,k)
    for per_ in ['E','2022','2023','24-25']:
        nv=np.array([n[per_] for n in NN[k]])
        print("   %-6s real %+.2f%%  azar media %+.2f%%  P(azar>=real) %.2f"%(per_,real[per_],nv.mean(),(nv>=real[per_]).mean()))
