import datetime as dt, json, os, sys
S=os.path.dirname(os.path.abspath(__file__)); LAB=os.path.join(S,'lab')
sys.path.insert(0,LAB); sys.path.insert(0,os.path.join(LAB,'src'))
import numpy as np, run_daily as rd, data as datamod, inventor
from academia import Academia
exec(open(os.path.join(S,'edgefit.py')).read().split('NSH = 100')[1].split('orig = inventor.robust')[0].replace('def zrand','NSH=100\ndef zrand'))
cfgj=json.load(open(os.path.join(LAB,'config.json'))); today=dt.date(2026,1,1); loc=os.path.join(S,'loc')
mk=rd.load_markets(cfgj,loc,today,True); otros=rd.load_other_assets(cfgj,loc,today,True)
fx={d.date():v[3] for d,v in datamod.load_csv(os.path.join(loc,'usdc_eur_1d.csv')).items()}
for g in [mk]+list(otros.values()):
    for m in g.values(): m.set_fx(fx)
ac=Academia(LAB,mk,kronos={},today=today,otros=otros,log=lambda *a:None)
A=json.load(open('/home/claude/academia-agentes/state/agents.json'))['agents']
out=[];err=0
for ag in A:
    if ag['status']!='simulado': continue
    try:
        m=ac.m(ag); w=inventor.exposure(m.I, ag['regla'], None, m.bpd)
        row={'name':ag['name'],'activo':ag.get('activo','BTC-EUR'),'tf':ag['tf'],'lado':ag['regla'].get('lado','largo')}
        for nm,(a0,b0) in dict(y22=('2022-01-01','2022-12-31'),y23=('2023-01-01','2023-12-31'),ex=('2024-01-01','2025-12-31')).items():
            a,b=m.idx(a0),min(m.end_idx(b0),m.n-1); row[nm]=zrand(m,w,a,b,300,99)[0]
        out.append(row)
    except Exception as e:
        err+=1; print('error',ag['name'],repr(e)[:100])
z=lambda k:np.array([r[k] for r in out])
print(len(out),'agentes, errores',err)
for k in ('y22','y23','ex'): print(k,'z medio %.2f'%z(k).mean(),'ganan al azar (z>1,65): %d'%(z(k)>1.65).sum())
print('ganan al azar en validación (2022 y 2023, z>1) y examen (z>1,65):',sum((r['y22']>1)&(r['y23']>1)&(r['ex']>1.65) for r in out))
print('validación conjunta z>1,65 en 2022-23 sumando:', sum(((r['y22']+r['y23'])/np.sqrt(2)>1.65) and r['ex']>1.65 for r in out))
json.dump(out,open(os.path.join(S,'agentes_z.json'),'w'))
