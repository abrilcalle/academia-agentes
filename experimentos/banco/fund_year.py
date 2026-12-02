import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
import fund_sim as F
Y={'2019':('2019-05-01','2019-12-31'),'2020':('2020-01-01','2020-12-31'),'2021':('2021-01-01','2021-12-31'),'2022':('2022-01-01','2022-12-31'),'2023':('2023-01-01','2023-12-31')}
for assets in (['btc','eth'],['btc','eth','xrp']):
    frac=1/len(assets)
    S1={a:pd.Series(True,index=F.idx) for a in assets}; ret,_=F.sim(S1,1,assets,frac)
    print(assets,'comprar siempre',{y:round(F.stats(ret,*p)['ret'],2) for y,p in Y.items()})
    for kind in ('neg','cae3'):
        S={a:F.sig(a,kind) for a in assets}
        for h in (1,2,3,4):
            ret,_=F.sim(S,h,assets,frac)
            rng=np.random.default_rng(1); az=[]
            for i in range(300):
                Ss={a:F.shuffle(S[a],rng) for a in assets}; r2,_=F.sim(Ss,h,assets,frac)
                az.append([F.stats(r2,*p)['ret'] for p in Y.values()])
            az=np.array(az); real=[F.stats(ret,*p)['ret'] for p in Y.values()]
            pv=[(az[:,j]>=real[j]).mean() for j in range(5)]
            print(kind,h,' '.join(f'{y}:{real[j]:+.2f}(p{pv[j]:.2f})' for j,y in enumerate(Y)))
