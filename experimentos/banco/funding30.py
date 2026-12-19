# 19/12 21:05: señal K33 (financiación media de 30 días de los perpetuos de Binance) como aviso de 7-30 días.
# Largo cuando la financiación media 30 d es negativa o está en su percentil bajo; corto cuando está en el percentil alto.
# Umbral y plazo se eligen SOLO con 2020-21; se mide 2022, 2023 y 2024-25 (informar). 2026 no se usa.
import numpy as np, pandas as pd, sys
rng=np.random.default_rng(7)
PER={'ent':('2020-07-01','2021-12-31'),'2022':('2022-01-01','2022-12-31'),'2023':('2023-01-01','2023-12-31'),'2425':('2024-01-01','2025-12-31')}
COM=0.0025*2+0.001  # Bitvavo taker ida y vuelta + deslizamiento
def carga(m):
    p=pd.read_csv(f'data/{m}_eur_1d.csv',parse_dates=['ts']).set_index('ts')['close']
    f=pd.read_csv(f'data/externo/funding_binance_{m}.csv',parse_dates=['ts'])
    fd=f.groupby(f.ts.dt.floor('D'))['rate'].sum()
    return p, fd
def trades(sig, p, H, lado, a, b):
    # entra al cierre del día con señal (decisión al cierre), mantiene H días, sin solaparse
    idx=p.index; s=sig.reindex(idx).fillna(False).values; c=p.values
    r=[]; i=0; n=len(idx)
    lo,hi=np.searchsorted(idx,pd.Timestamp(a)),np.searchsorted(idx,pd.Timestamp(b),side='right')
    i=lo
    while i<hi:
        if s[i] and i+H<n:
            g=c[i+H]/c[i]-1; r.append(lado*g-COM-(H*24*0.000023 if lado<0 else 0)); i+=H
        else: i+=1
    return np.array(r)
def nulo(p,H,lado,a,b,k,nsim=400):
    idx=p.index; lo,hi=np.searchsorted(idx,pd.Timestamp(a)),np.searchsorted(idx,pd.Timestamp(b),side='right')
    hi=min(hi,len(idx)-H-1); c=p.values; out=[]
    if k==0 or hi-lo<k*H: return None
    for _ in range(nsim):
        # k entradas al azar sin solaparse
        pos=rng.integers(lo,hi,k)
        g=lado*(c[pos+H]/c[pos]-1)-COM; out.append(g.sum())
    return np.array(out)
res=[]
for m in ['btc','eth','sol','xrp']:
    p,fd=carga(m)
    f30=fd.rolling(30,min_periods=25).mean()
    pct=f30.rolling(365,min_periods=180).rank(pct=True)  # percentil frente al último año (sin mirar al futuro)
    for (nombre,lado) in [('largo',1),('corto',-1)]:
        for q in ([0.05,0.10,0.20,'neg'] if lado>0 else [0.80,0.90,0.95]):
            # umbral fijado con 2020-21
            if q=='neg': sig=f30<0
            else: sig=(pct<=q) if lado>0 else (pct>=q)
            sig.index=sig.index+pd.Timedelta(days=0)
            for H in [7,14,30]:
                row=dict(m=m,lado=nombre,q=q,H=H)
                for k,(a,b) in PER.items():
                    r=trades(sig,p,H,lado,a,b)
                    nu=nulo(p,H,lado,a,b,len(r))
                    row[k+'_n']=len(r); row[k+'_sum']=r.sum()*100 if len(r) else 0
                    row[k+'_z']=((r.sum()-nu.mean())/nu.std()) if nu is not None and nu.std()>0 else np.nan
                res.append(row)
df=pd.DataFrame(res)
pd.set_option('display.width',250); pd.set_option('display.max_rows',500)
print(df.round(2).to_string())
df.to_csv(sys.argv[1] if len(sys.argv)>1 else '/dev/null',index=False)
