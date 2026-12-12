import glob, numpy as np, pandas as pd
D='/home/claude/academia-agentes/data'
usdc=pd.read_csv(f'{D}/usdc_eur_1d.csv',parse_dates=['ts']).set_index('ts')['close']
for a in ('btc','eth','xrp','sol'):
    df=pd.concat(pd.read_csv(f,parse_dates=['ts']) for f in sorted(glob.glob(f'{D}/{a}_eur_1h/*.csv'))).set_index('ts')
    df=df[~df.index.duplicated()].sort_index(); df=df[(df.index>='2018-01-01')&(df.index<'2024-01-01')]
    u=usdc.reindex(df.index.normalize()).ffill().bfill().values
    df['o']=df.open/u; df['c']=df.close/u
    ny=df.index.tz_localize('UTC').tz_convert('America/New_York'); df['d']=ny.date; df['h']=ny.hour; df['wd']=ny.weekday
    out=[]
    for d,g in df[df.wd<5].groupby('d'):
        g=g.set_index('h')
        if not all(k in g.index for k in (9,10,11,15)): continue
        r1=g.c[9]/g.o[9]-1; r2=g.c[10]/g.o[10]-1
        if np.sign(r1)!=np.sign(r2) or r1==0: continue
        fut=g.c[15]/g.o[11]-1
        y=pd.Timestamp(d).year
        out.append(('entreno' if y<=2021 else str(y), np.sign(r1)*fut))
    o=pd.DataFrame(out,columns=['p','r'])
    print(a, {p:(len(x), round((x.r>0).mean(),3), round((x.r.mean()-0.001)*100,3)) for p,x in o.groupby('p')})
