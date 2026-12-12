"""¿Las dos primeras velas tras la apertura de Nueva York marcan la tercera? Velas de 1 h (USDC), BTC/ETH/XRP/SOL.
Regla: si las 2 velas van en el mismo sentido, operar ese sentido (o el contrario) en la 3.ª vela o hasta el cierre de NY.
Coste 0,10 % ida y vuelta. Control: la misma regla en cualquier otra hora del día."""
import glob, numpy as np, pandas as pd
D='/home/claude/academia-agentes/data'
usdc=pd.read_csv(f'{D}/usdc_eur_1d.csv',parse_dates=['ts']).set_index('ts')['close']
COST=0.001
rows=[]
for a in ('btc','eth','xrp','sol'):
    df=pd.concat(pd.read_csv(f,parse_dates=['ts']) for f in sorted(glob.glob(f'{D}/{a}_eur_1h/*.csv'))).set_index('ts')
    df=df[~df.index.duplicated()].sort_index(); df=df[(df.index>='2018-01-01')&(df.index<'2024-01-01')]
    u=usdc.reindex(df.index.normalize()).ffill().bfill().values
    o=(df.open/u).values; c=(df.close/u).values
    ny=df.index.tz_localize('UTC').tz_convert('America/New_York')
    r=c/o-1
    s=pd.DataFrame({'r':r,'o':o,'c':c,'h':ny.hour,'wd':ny.weekday,'y':df.index.year},index=df.index)
    s['r1']=s.r.shift(2); s['r2']=s.r.shift(1); s['r3']=s.r   # vela 3 = actual
    # hasta el cierre de NY (16 h): rentabilidad desde la apertura de la vela 3 hasta el cierre de la vela de las 15 h
    for h0 in range(24):
        m=(s.h==h0)&(s.wd<5)
        x=s[m].dropna(subset=['r1','r2','r3'])
        same=np.sign(x.r1)==np.sign(x.r2)
        x=x[same&(x.r1!=0)]
        d=np.sign(x.r1)
        for y,g in x.groupby(np.where(x.y<=2021,'entreno',x.y.astype(str))):
            dd=d.loc[g.index]
            for modo,sg in (('sigue',1),('revierte',-1)):
                ret=sg*dd*g.r3-COST
                rows.append(dict(a=a,hora_ny=h0,periodo=y,modo=modo,n=len(g),acierto=(sg*dd*g.r3>0).mean(),media_neta=ret.mean()*100,media_bruta=(sg*dd*g.r3).mean()*100))
R=pd.DataFrame(rows)
# apertura NY 9:30: vela 3 = 11-12 h si velas 1-2 son 9-10 y 10-11 (la de 9 h contiene la apertura); y 12 h (velas 10 y 11)
for h3 in (11,12):
    print(f'\n== Vela 3 a las {h3} h de Nueva York (velas 1-2: {h3-2} h y {h3-1} h), modo "sigue" ==')
    print(R[(R.hora_ny==h3)&(R.modo=='sigue')].pivot_table(index='a',columns='periodo',values=['acierto','media_bruta','n']).round(3).to_string())
# control: acierto medio "sigue" por hora (todas las cripto, todos los años)
print('\n== Acierto medio de "sigue" según la hora de NY de la vela 3 (4 cripto) ==')
t=R[R.modo=='sigue'].groupby(['hora_ny','periodo']).acierto.mean().unstack().round(3)
print(t.to_string())
print('\nmovimiento medio absoluto de 1 vela de 1 h (BTC):', round(float(np.nanmean(np.abs(r[-8760*2:])))*100,3) if False else '')
R.to_csv('/tmp/claude-0/s/ny_open_res.csv',index=False)
