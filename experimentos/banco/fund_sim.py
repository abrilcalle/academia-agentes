"""Fase 4b(1) BTC: agente 'financiación negativa' (contrarian). Compra BTC/ETH (y XRP) al cierre si la financiación
del perpetuo (Deribit+Binance, suma del día) es < 0 (o cae a la mitad en 3 días), mantiene h días (se renueva si sigue).
Cartera 100 con una ranura por activo (frac). Coste 0,10 % ida y vuelta + 0,03 % deslizamiento por lado.
Elección (señal, h) solo con 2019-05..2021. Medido 2022, 2023. Control: señal barajada por bloques de 20 días (200x).
"""
import sys, numpy as np, pandas as pd, warnings
warnings.filterwarnings('ignore')
sys.argv=[sys.argv[0],'d','d/externo']
import ext_prev as E
M=E.M; idx=M.idx
COST=0.0016
LAG=int(__import__('os').environ.get('LAG','0'))
PER={'ent':('2019-05-01','2021-12-31'),'22':('2022-01-01','2022-12-31'),'23':('2023-01-01','2023-12-31')}
def sig(a,kind):
    f=E.daily_funding(a)
    if kind=='neg': s=f<0
    elif kind=='cae3':
        f3=f.rolling(3).mean(); s=f3<f3.shift(3)*.5
    elif kind=='neg_o_cae3':
        f3=f.rolling(3).mean(); s=(f<0)|(f3<f3.shift(3)*.5)
    s=s.fillna(False)
    return s.shift(LAG).fillna(False).astype(bool)
def sim(sigs,h,assets,frac):
    # posición por activo: 1 desde cierre t si sig[t], durante h días (se extiende)
    r=pd.DataFrame({a:M.px[a]['close'].pct_change() for a in assets}).reindex(idx).fillna(0)
    pos=pd.DataFrame(0.0,index=idx,columns=assets)
    for a in assets:
        s=sigs[a].values; p=np.zeros(len(s)); left=0
        for i in range(len(s)):
            p[i]=1.0 if left>0 else 0.0   # posición durante el día i (entró en cierre anterior)
            left=max(left-1,0)
            if s[i]: left=h
        pos[a]=p
    w=pos*frac
    gross=(w*r).sum(axis=1)
    turn=w.diff().abs().sum(axis=1).fillna(0)
    ret=gross-turn*COST/2
    return ret,pos
def stats(ret,d0,d1):
    x=ret[(ret.index>=d0)&(ret.index<=d1)]
    eq=(1+x).cumprod()
    wk=(1+x).resample('W').prod()-1
    yrs=len(x)/365
    return dict(ret=eq.iloc[-1]**(1/yrs)-1, sem=(wk>0).mean(), dd=(1-eq/eq.cummax()).max())
def shuffle(s,rng,B=20):
    v=s.values.copy(); bl=[v[i:i+B] for i in range(0,len(v),B)]; rng.shuffle(bl)
    return pd.Series(np.concatenate(bl)[:len(v)],index=s.index)
if __name__=='__main__':
    for assets in (['btc','eth'],['btc','eth','xrp']):
        frac=1/len(assets)
        res=[]
        for kind in ('neg','cae3','neg_o_cae3'):
            S={a:sig(a,kind) for a in assets}
            for h in (1,2,3,4):
                ret,pos=sim(S,h,assets,frac)
                row={'kind':kind,'h':h,'enjuego':float(pos.loc['2019-05-01':'2023-12-31'].mean().mean())}
                for pn,(d0,d1) in PER.items():
                    st=stats(ret,d0,d1); row.update({f'{k}_{pn}':v for k,v in st.items()})
                res.append(row)
        R=pd.DataFrame(res); print(assets); print(R.round(3).to_string())
        best=R.sort_values('ret_ent',ascending=False).iloc[0]; print('elegido en entreno:',best.kind,best.h)
        # comprar siempre
        S1={a:pd.Series(True,index=idx) for a in assets}; ret,_=sim(S1,1,assets,frac)
        print('comprar siempre', {pn:{k:round(v,3) for k,v in stats(ret,*p).items()} for pn,p in PER.items()})
        # control azar para el elegido
        rng=np.random.default_rng(0); az=[]
        S={a:sig(a,best.kind) for a in assets}
        for i in range(200):
            Ss={a:shuffle(S[a],rng) for a in assets}
            ret,_=sim(Ss,int(best.h),assets,frac)
            az.append([stats(ret,*PER[p])['ret'] for p in ('ent','22','23')])
        az=np.array(az)
        for j,p in enumerate(('ent','22','23')):
            print(f'azar {p}: media {az[:,j].mean():.3f}  p(azar>=real) {np.mean(az[:,j]>=best[f"ret_{p}"]):.3f}')
        print('p conjunto 22 y 23:', np.mean((az[:,1]>=best.ret_22)|(az[:,2]>=best.ret_23)) , 'ambos', np.mean((az[:,1]>=best.ret_22)&(az[:,2]>=best.ret_23)))
