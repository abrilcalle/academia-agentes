import sys, os, numpy as np, pandas as pd, warnings
warnings.filterwarnings('ignore')
import fund_sim as F
E=F.E; M=F.M
D='d'
def hourly(a):
    fs=sorted(os.listdir(f'{D}/{a}_eur_1h'))
    h=pd.concat([pd.read_csv(f'{D}/{a}_eur_1h/{f}',parse_dates=['ts']) for f in fs]).drop_duplicates('ts').set_index('ts')['close']
    return h
u=pd.read_csv(f'{D}/usdc_eur_1d.csv',parse_dates=['ts']).set_index('ts')['close']
for assets in (['btc','eth'],['btc','eth','xrp']):
  H={a:hourly(a) for a in assets}
  for kind,hd in (('neg',1),('neg',2),('cae3',2),('cae3',3)):
    out=[]
    for delay in (0,2,4,8,12):
        # precio de entrada/salida diaria tomado delay horas después de la medianoche UTC
        R={}
        for a in assets:
            p=H[a]; p=p[p.index.hour==((delay-1)%24)]   # cierre de la vela que termina a 'delay' h
            p.index=(p.index+pd.Timedelta(hours=1)).normalize() - (pd.Timedelta(days=1) if delay==0 else pd.Timedelta(0))
            # p[t] = precio a las 'delay' h del día t+1 (delay=0: cierre del día t)
            if delay>0: p.index=p.index-pd.Timedelta(days=1)
            uu=u.reindex(p.index).ffill(); R[a]=(p/uu).reindex(M.idx)
        S={a:F.sig(a,kind) for a in assets}
        # sim con estos precios
        r=pd.DataFrame({a:R[a].pct_change() for a in assets}).fillna(0)
        frac=1/len(assets); pos=pd.DataFrame(0.0,index=M.idx,columns=assets)
        for a in assets:
            s=S[a].values; pp=np.zeros(len(s)); left=0
            for i in range(len(s)):
                pp[i]=1.0 if left>0 else 0.0; left=max(left-1,0)
                if s[i]: left=hd
            pos[a]=pp
        w=pos*frac; ret=(w*r).sum(axis=1)-w.diff().abs().sum(axis=1).fillna(0)*F.COST/2
        row={'delay_h':delay}
        for pn,(d0,d1) in F.PER.items(): row[pn]=round(F.stats(ret,d0,d1)['ret'],3)
        out.append(row)
    print(assets,kind,hd, out)
