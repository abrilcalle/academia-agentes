import numpy as np, pandas as pd, sys, warnings
warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
D='data/'; E=D+'externo/'
def ser(f,col=1,dt='date'):
    x=pd.read_csv(E+f); d=pd.to_datetime(x.iloc[:,0].astype(str).str[:10])
    s=pd.to_numeric(x.iloc[:,col],errors='coerce').groupby(d.values).mean(); s.index=pd.DatetimeIndex(s.index); return s.astype(float)
idx=pd.date_range('2017-06-01','2026-12-26')
def z(s,w=90): return (s-s.rolling(w,min_periods=30).mean())/s.rolling(w,min_periods=30).std()
ext={}
for k in ['cboe_vix','macro_nasdaq','macro_vxn','macro_eurusd','macro_bono10','macro_bono2','paxg_1d']:
    s=ser(k+'.csv').reindex(idx).ffill(limit=5); ext[k+'_z']=z(s); ext[k+'_r7']=np.log(s).diff(7) if 'bono' not in k else s.diff(7)
ext['curva']=(ser('macro_bono10.csv')-ser('macro_bono2.csv')).reindex(idx).ffill(limit=5)
ext['fng']=ser('fng_1d.csv').reindex(idx); ext['fng_d3']=ext['fng'].diff(3)
ext['stab_r7']=np.log(ser('llama_stables.csv').reindex(idx)).diff(7)
for c in ['btc','eth']:
    x=pd.read_csv(E+f'cb_{c}_1h.csv',parse_dates=['ts']).set_index('ts').close; y=pd.read_csv(E+f'bn_{c}_1h.csv',parse_dates=['ts']).set_index('ts').close
    p=(x/y-1).dropna(); p=p.groupby(p.index.floor('D')).median().reindex(idx)
    ext[f'prima_{c}']=p; ext[f'prima_{c}_z']=z(p)
    d=ser(f'dvol_{c}.csv').reindex(idx); ext[f'dvol_{c}_z']=z(d); ext[f'dvol_{c}_d7']=d.diff(7)
    for m in ['CapMVRVCur','AdrActCnt','SplyExNtv']:
        s=ser(f'cm_{c}_{m}.csv').reindex(idx); ext[f'cm_{c}_{m}_z']=z(s)
    fi=ser(f'cm_{c}_FlowInExNtv.csv'); fo=ser(f'cm_{c}_FlowOutExNtv.csv'); ext[f'cm_{c}_neto_z']=z(((fi-fo)/(fi+fo)).reindex(idx).rolling(7).mean())
for c in ['btc','eth','sol','xrp']:
    f=ser(f'funding_binance_{c}.csv').reindex(idx); ext[f'fund_{c}']=f.rolling(3).mean(); ext[f'fund_{c}_z']=z(f.rolling(3).mean())
for t in ['bitcoin','cripto','ethereum','solana','xrp']:
    ext[f'gd_tono_{t}']=ser(f'gdelt_tono_{t}.csv').reindex(idx).rolling(3).mean(); ext[f'gd_vol_{t}_z']=z(np.log1p(ser(f'gdelt_vol_{t}.csv').reindex(idx)))
    ext[f'wiki_{t}_z']=z(np.log1p(ser(f'wiki_{t}.csv').reindex(idx)))
EXT=pd.DataFrame(ext,index=idx).shift(1)  # un dia de retraso
ASSETS=['btc','eth','sol','xrp']
def precio(a):
    x=pd.read_csv(D+f'{a}_eur_1d.csv',parse_dates=['ts']).set_index('ts'); x.index=x.index.floor('D')
    u=pd.read_csv(D+'usdc_eur_1d.csv',parse_dates=['ts']).set_index('ts').close; u.index=u.index.floor('D')
    c=(x.close/u.reindex(x.index).ffill().fillna(1)).reindex(idx); return c, x.volume.reindex(idx)
def pfeat(c,v):
    f={}
    for n in [1,3,7,14,30]: f[f'r{n}']=np.log(c).diff(n)
    for n in [20,50,200]: f[f'd{n}']=np.log(c/c.rolling(n).mean())
    r=np.log(c).diff(); f['vol14']=r.rolling(14).std(); f['vol_ratio']=r.rolling(7).std()/r.rolling(60).std()
    f['vz']=z(np.log1p(v),30); return pd.DataFrame(f)
def run(H, shift_ext=0, use_ext=True, model='lr', rng=None):
    X=[];Y=[];R=[];A=[];T=[]
    E2=EXT if shift_ext==0 else EXT.shift(shift_ext)
    for i,a in enumerate(ASSETS):
        c,v=precio(a); P=pfeat(c,v)
        F=pd.concat([P,E2],axis=1) if use_ext else P
        oh=np.zeros((len(idx),4)); oh[:,i]=1
        F=pd.concat([F,pd.DataFrame(oh,index=idx,columns=ASSETS)],axis=1)
        fwd0=np.log(c.shift(-H)/c)            # entra al cierre
        fwd1=np.log(c.shift(-H-1)/c.shift(-1)) # un dia tarde
        X.append(F);R.append(pd.DataFrame({'f0':fwd0,'f1':fwd1}));A+= [a]*len(idx); T.append(idx)
    X=pd.concat(X);R=pd.concat(R);A=np.array(A);T=np.concatenate(T)
    ok=R.f0.notna().values & X[['r30','d50']].notna().all(1).values
    X=X[ok];R=R[ok];A=A[ok];T=T[ok]; yr=pd.DatetimeIndex(T).year
    tr=(yr>=2018)&(yr<=2021)&(pd.DatetimeIndex(T)<=pd.Timestamp('2021-12-31')-pd.Timedelta(days=H))
    Xv=X.values.astype(float)
    if model=='lr':
        mu=np.nanmean(Xv[tr],0); sd=np.nanstd(Xv[tr],0)+1e-9; Xs=np.nan_to_num(np.clip((Xv-mu)/sd,-5,5))
        m=LogisticRegression(C=0.05,max_iter=2000).fit(Xs[tr],(R.f0.values[tr]>0)); p=m.predict_proba(Xs)[:,1]
    else:
        m=HistGradientBoostingClassifier(max_depth=3,max_iter=150,learning_rate=0.05,min_samples_leaf=100,random_state=0).fit(Xv[tr],R.f0.values[tr]>0); p=m.predict_proba(Xv)[:,1]
    hi=np.quantile(p[tr],0.8); lo=np.quantile(p[tr],0.2)
    out={}
    for per,msk in [('22',yr==2022),('23',yr==2023),('2425',(yr>=2024)&(yr<=2025)),('26',yr==2026)]:
        for side in ['L','S']:
            for e in ['f0','f1']:
                tot=0;n=0;w=0
                for a in ASSETS:
                    mm=msk&(A==a); pp=p[mm]; rr=R[e].values[mm]; j=0
                    while j<len(pp):
                        if (side=='L' and pp[j]>hi) or (side=='S' and pp[j]<lo):
                            g=rr[j] if side=='L' else -rr[j]
                            if np.isfinite(g): g-=0.001; tot+=g;n+=1;w+=g>0
                            j+=H
                        else: j+=1
                out[(per,side,e)]=(tot/max(n,1)*100,n,w/max(n,1))
    return out
if __name__=='__main__':
    for mod in ['lr','hgb']:
      for H in [1,3,7]:
        res={'ext':run(H,model=mod),'precio':run(H,use_ext=False,model=mod)}
        for k,o in res.items():
            print(mod,H,k,' '.join(f"{p}{s}{e[1]}:{o[(p,s,e)][0]:+.2f}/{o[(p,s,e)][1]}/{o[(p,s,e)][2]:.2f}" for p in ['22','23','2425'] for s in 'LS' for e in ['f0','f1']),flush=True)
