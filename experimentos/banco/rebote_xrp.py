"""17/12/2026: ¿comprar tras un día de caída fuerte (cierre a cierre < -X %) y vender 24 h después gana en todos los años?
Fase 1 (29/11) lo vio en XRP pero lo descartó como posible azar. Ahora con 2024-25 como prueba nueva y con el retraso real
(entrar a las 0/8/12 h UTC, salir 24 h después). Precios en EUR de Bitvavo (velas 1 h), coste 0,10 % ida y vuelta."""
import pandas as pd, numpy as np, glob, sys
D = '/home/claude/academia-agentes/data'
def h1(a):
    f = pd.concat([pd.read_csv(x, parse_dates=['ts']) for x in sorted(glob.glob(f'{D}/{a}_eur_1h/*.csv'))]).drop_duplicates('ts').set_index('ts').sort_index()
    return f['close']
def u(a):
    d = pd.read_csv(f'{D}/{a}_eur_1d.csv', parse_dates=['ts']).set_index('ts')['close']; return d
YRS = [('2018',), ('2019',), ('2020',), ('2021',), ('2022',), ('2023',), ('2024',), ('2025',)]
for a in ('xrp', 'btc', 'eth', 'sol'):
    c = h1(a); d = u(a); d = d[d.index < '2026-01-01']
    r1 = d.pct_change()
    for X in (0.03, 0.04, 0.05, 0.06):
        for lag in (0, 8, 12):
            res = {}
            last_exit = None
            for t in r1.index[r1 < -X]:
                t0 = t + pd.Timedelta(days=1) + pd.Timedelta(hours=lag)  # la vela diaria con ts=t cierra a t+1d 00:00
                t1 = t0 + pd.Timedelta(hours=24)
                if last_exit is not None and t0 < last_exit: continue
                try: p0 = c.asof(t0 - pd.Timedelta(hours=1)); p1 = c.asof(t1 - pd.Timedelta(hours=1))
                except Exception: continue
                if not (p0 > 0 and p1 > 0): continue
                last_exit = t1
                res.setdefault(str(t.year), []).append(p1 / p0 - 1 - 0.001)
            s = ' '.join('%s:%d/%.0f%%/%+.2f' % (y, len(v), 100*np.mean(np.array(v) > 0), 100*np.mean(v)) for y, v in sorted(res.items()))
            allv = np.concatenate([v for v in res.values()])
            print(a, 'X', X, 'h+%d' % lag, s, '| todo %.0f%% %+.2f%% t=%.1f' % (100*np.mean(allv>0), 100*allv.mean(), allv.mean()/allv.std()*np.sqrt(len(allv))))
