import numpy as np, pandas as pd, glob, sys, itertools
D='data/'
def load(m):
    fs=sorted(glob.glob(D+f'{m}_eur_1h/*.csv'))
    df=pd.concat([pd.read_csv(f) for f in fs]); df['ts']=pd.to_datetime(df.ts)
    return df.drop_duplicates('ts').set_index('ts').close
P=pd.concat({m:load(m) for m in ['btc','eth','sol','xrp']},axis=1).sort_index()
P=P[P.index<'2026-01-01']
P=P.asfreq('h').ffill(limit=3)
L=np.log(P)
FEE=0.0012
YRS={'ent':(2018,2021),'2022':(2022,2022),'2023':(2023,2023),'24-25':(2024,2025)}
yr=P.index.year.values
def run(alt,Lh,k,H,side,delay,shift=0):
    b=L.btc.shift(shift) if shift else L.btc
    rb=b-b.shift(Lh); ra=L[alt]-L[alt].shift(Lh)
    sd=rb.rolling(24*30,min_periods=24*10).std()
    z=(rb/sd).values; rbv=rb.values; rav=ra.values
    a=L[alt].values; n=len(a)
    if side>0: sig=(z>k)&(rav<0.5*rbv)
    else: sig=(z<-k)&(rav>0.5*rbv)
    sig=np.nan_to_num(sig).astype(bool)
    res={kk:[] for kk in YRS}
    i=0
    idx=np.where(sig)[0]; last=-1
    for i in idx:
        if i<=last: continue
        e=i+delay; x=e+H
        if x>=n or np.isnan(a[e]) or np.isnan(a[x]): continue
        r=side*(np.exp(a[x]-a[e])-1)-FEE
        y=yr[e]
        for kk,(y0,y1) in YRS.items():
            if y0<=y<=y1: res[kk].append(r)
        last=x
    return {kk:(len(v),float(np.mean(v)) if v else 0.0,float(np.sum(v))) for kk,v in res.items()}
grid=list(itertools.product(['eth','sol','xrp'],[1,2,4],[1.5,2,3],[1,2,4,8],[1,-1]))
def passes(r,r2):
    ok=lambda R:all(R[kk][0]>=8 and R[kk][2]>0 for kk in ['ent','2022','2023'])
    return ok(r) and ok(r2)
if sys.argv[1]=='real':
    rows=[]
    for g in grid:
        r=run(*g,1); r2=run(*g,2)
        rows.append((g,r,r2,passes(r,r2)))
    print('pasan',sum(p for *_,p in rows),'de',len(rows))
    for g,r,r2,p in rows:
        if p or (r['ent'][2]>0 and r['ent'][0]>=8):
            print(g,'P' if p else '',' | '.join(f"{kk} n{v[0]} m{v[1]*100:+.2f}% s{v[2]*100:+.0f}%" for kk,v in r.items()))
else:
    rng=np.random.default_rng(int(sys.argv[2]))
    for t in range(int(sys.argv[3])):
        sh=int(rng.integers(120,900))*24
        c=sum(passes(run(*g,1,sh),run(*g,2,sh)) for g in grid)
        print('azar',sh//24,c,flush=True)
