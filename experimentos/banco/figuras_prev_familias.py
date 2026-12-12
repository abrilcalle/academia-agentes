import os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'figuras_prev.py')).read().split('R = run(sigs, data)')[0])
fam=lambda n:n.split('_n')[0]
R=pd.read_csv('figuras_res.csv'); R['f']=R.fig.map(fam)
real=R[R.natural&R.ok].groupby('f').size()
rng=np.random.default_rng(2); acc=[]
for it in range(20):
    sb={}
    for k,s in sigs.items():
        bpd=data[(k[0],k[1])][2];B=20*bpd
        b=[s[i:i+B] for i in range(0,len(s),B)];rng.shuffle(b);sb[k]=np.concatenate(b)
    Rb=run(sb,data);Rb['f']=Rb.fig.map(fam);acc.append(Rb[Rb.natural&Rb.ok].groupby('f').size())
A=pd.concat(acc,axis=1).fillna(0)
print(pd.DataFrame({'real':real,'azar_media':A.mean(axis=1),'azar_max':A.max(axis=1),'p':[(A.loc[f]>=real.get(f,0)).mean() if f in A.index else 0 for f in A.index.union(real.index)] if False else None}).fillna(0))
for f in A.index.union(real.index):
    r=real.get(f,0); print(f, r, 'p=',((A.loc[f] if f in A.index else pd.Series([0]*20))>=r).mean())
# base: comprar siempre en 4h a 2 dias
for a in ('btc','eth','sol','xrp'):
    c,idx,bpd=data[(a,'4h')]
    o=evaluate(np.ones(len(c),bool),c,idx,bpd,2,'alza'); print(a,'siempre alza 2d',{k:(round(v[1],3),round(v[2]*100,2)) for k,v in o.items()})
