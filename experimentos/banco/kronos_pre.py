# Comprobación previa (29/11/2026): previsión diaria de Kronos para BTC (up, med) y rentabilidad de BTC 1/3/7 días después, por año 2018-2023, también solo en días con filtro de tendencia alcista. Ejecutar desde la raíz del repo.
import csv,datetime as dt,numpy as np
px={};
for r in csv.DictReader(open('data/btc_eur_1d.csv')): px[dt.date.fromisoformat(r['ts'][:10])]=float(r['close'])
kr={}
for r in csv.DictReader(open('data/kronos_1d_kronos-small_c120_h7.csv')):
    try: kr[dt.date.fromisoformat(r['ts'][:10])]=(float(r['med']),float(r['up']))
    except: pass
ds=sorted(px)
# also trend-filter state (50d SMA rising 10d)
closes=np.array([px[d] for d in ds]); idx={d:i for i,d in enumerate(ds)}
for H in (1,3,7):
  print('H',H)
  for name,f in (('up>0.5',lambda m,u:u>0.5),('up>=0.75',lambda m,u:u>=0.75),('med>0',lambda m,u:m>0)):
    row=[]
    for y in range(2018,2024):
        a=[];b=[];at=[];bt=[]
        for d,(m,u) in kr.items():
            if d.year!=y: continue
            i=idx.get(d)
            if i is None or i+H>=len(ds) or i<60: continue
            r=closes[i+H]/closes[i]-1
            tr= closes[i]>closes[i-49:i+1].mean() and closes[i-49:i+1].mean()>closes[i-59:i-9].mean()
            (a if f(m,u) else b).append(r)
            if tr: (at if f(m,u) else bt).append(r)
        row.append(f"{y}: {np.mean(a)*100:+.2f}({len(a)}) vs {np.mean(b)*100:+.2f}({len(b)}) | tend {np.mean(at)*100 if at else 0:+.2f}({len(at)}) vs {np.mean(bt)*100 if bt else 0:+.2f}({len(bt)})")
    print(' ',name); [print('    ',x) for x in row]
