import comite2 as C, numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
import sklearn.linear_model as LM
# reutiliza run pero devolviendo AUC: parche sencillo
def auc(H,shift=0,use_ext=True,model='lr'):
    import types
    o={}
    X=[];R=[];A=[];T=[]
    E2=C.EXT if shift==0 else C.EXT.shift(shift)
    for i,a in enumerate(C.ASSETS):
        c,v=C.precio(a);P=C.pfeat(c,v);F=pd.concat([P,E2],axis=1) if use_ext else P
        oh=np.zeros((len(C.idx),4));oh[:,i]=1;F=pd.concat([F,pd.DataFrame(oh,index=C.idx,columns=C.ASSETS)],axis=1)
        X.append(F);R.append(np.log(c.shift(-H-1)/c.shift(-1)));T.append(C.idx)
    X=pd.concat(X);R=pd.concat(R);T=np.concatenate(T)
    ok=R.notna().values&X[['r30','d50']].notna().all(1).values;X=X[ok].values.astype(float);R=R.values[ok];yr=pd.DatetimeIndex(T[ok]).year
    tr=(yr>=2018)&(yr<=2021)
    if model=='lr':
        mu=np.nanmean(X[tr],0);sd=np.nanstd(X[tr],0)+1e-9;Xs=np.nan_to_num(np.clip((X-mu)/sd,-5,5))
        p=LM.LogisticRegression(C=0.05,max_iter=2000).fit(Xs[tr],R[tr]>0).predict_proba(Xs)[:,1]
    else:
        from sklearn.ensemble import HistGradientBoostingClassifier as HG
        p=HG(max_depth=3,max_iter=150,learning_rate=0.05,min_samples_leaf=100,random_state=0).fit(X[tr],R[tr]>0).predict_proba(X)[:,1]
    return [roc_auc_score(R[m]>0,p[m]) for m in [yr==2022,yr==2023,(yr>=2024)&(yr<=2025)]]
for mod in ['lr','hgb']:
  for H in [1,3,7]:
    a=auc(H,model=mod); b=auc(H,use_ext=False,model=mod)
    ctl=np.array([auc(H,shift=s,model=mod) for s in [150,365,540,730,900]])
    print(mod,H,'ext',np.round(a,3),'precio',np.round(b,3),'ext_desplazado',np.round(ctl.mean(0),3),'p90',np.round(np.quantile(ctl,0.9,axis=0),3),flush=True)
