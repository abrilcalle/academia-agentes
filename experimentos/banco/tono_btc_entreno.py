import pandas as pd, numpy as np
D='/home/claude/academia-agentes/data'
p=pd.read_csv(f'{D}/btc_eur_1d.csv',parse_dates=['ts']).set_index('ts')['close']
u=pd.read_csv(f'{D}/usdc_eur_1d.csv',parse_dates=['ts']).set_index('ts')['close'].reindex(p.index).ffill()
c=(p/u).dropna()
t=pd.read_csv(f'{D}/externo/gdelt_tono_bitcoin.csv',parse_dates=['date']).set_index('date')['value']
t=t[~t.index.duplicated()].reindex(c.index)
z=(t-t.rolling(60,min_periods=30).mean())/t.rolling(60,min_periods=30).std()
z3=(t.rolling(3).mean()-t.rolling(60,min_periods=30).mean())/t.rolling(60,min_periods=30).std()
tend=c>c.rolling(50).mean()
S={'z<-2':z<-2,'z<-1':z<-1,'z>1':z>1,'z>2':z>2,'z3<-1.5':z3<-1.5,'z3>1.5':z3>1.5,'bajista&malo':(~tend)&(z<-1),'alcista&bueno':tend&(z>1)}
COST=0.001
def ev(sig,h,lado,yrs):
    out={}
    for y in yrs:
        m=(sig.index.year==y)&sig.fillna(False).values
        r=(c.shift(-h)/c-1)[m].dropna()
        # no solapar
        i=0;rs=[];dates=r.index
        last=None
        for d,v in r.items():
            if last is None or (d-last).days>=h: rs.append(v); last=d
        rs=np.array(rs)*(1 if lado=='alza' else -1)-COST
        out[y]=(len(rs),(rs>0).mean() if len(rs) else np.nan,rs.mean() if len(rs) else np.nan)
    return out
yrs=[2018,2019,2020]
rng=np.random.default_rng(0)
def count(S):
    n=0;names=[]
    for k,s in S.items():
        for h in (1,2,3,4,7):
            for lado in ('alza','corto'):
                o=ev(s,h,lado,yrs)
                if all(o[y][0]>=8 and o[y][1]>0.5 and o[y][2]>0 for y in yrs): n+=1;names.append((k,h,lado,{y:(o[y][0],round(o[y][1],2),round(o[y][2]*100,2)) for y in yrs}))
    return n,names
n,names=count(S); print('pasan',n); [print(x) for x in names]
cs=[]
for it in range(20):
    Sb={}
    for k,s in S.items():
        v=s.fillna(False).values; b=[v[i:i+20] for i in range(0,len(v),20)]; rng.shuffle(b)
        Sb[k]=pd.Series(np.concatenate(b),index=s.index)
    cs.append(count(Sb)[0])
print('azar media',np.mean(cs),'rango',min(cs),max(cs))
r1=c.shift(-1)/c-1; r3=c.shift(-3)/c-1
for y in yrs:
    m=c.index.year==y
    print(y, 'corr z,r1', round(pd.concat([z[m],r1[m]],axis=1).corr().iloc[0,1],3),'z,r3',round(pd.concat([z[m],r3[m]],axis=1).corr().iloc[0,1],3))
