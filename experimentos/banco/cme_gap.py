"""Hueco del CME (26/12/2026 21:05). Entre el cierre del viernes (≈22 h UTC) y la apertura del domingo
(≈23 h UTC) los futuros de BTC del CME no cotizan; se dice que el precio vuelve a "cerrar el hueco".
Regla: si |P_dom/P_vie-1| > umbral, operar hacia el precio del viernes (o a favor, como control),
entrar 1 h después (y 2 h), salir al tocar el precio del viernes o a las H horas. Coste 0,12 % ida+vuelta.
Control: el mismo hueco con días falsos (martes 22 h -> jueves 23 h).
Uso: python3 cme_gap.py <carpeta data>"""
import sys, glob, os, numpy as np, pandas as pd
D = sys.argv[1] if len(sys.argv) > 1 else 'data'
COST = 0.0012
def load(m):
    fs = sorted(glob.glob(f'{D}/{m}_eur_1h/*.csv'))
    df = pd.concat([pd.read_csv(f) for f in fs]); df['ts'] = pd.to_datetime(df.ts)
    return df.drop_duplicates('ts').set_index('ts').sort_index()
def periodo(t):
    y = t.year
    if y <= 2021: return 'E18-21'
    if y in (2022, 2023): return str(y)
    if y in (2024, 2025): return 'I24-25'
    return None
def trades(df, dow_a, h_a, dow_b, h_b, umbral, H, fade, delay):
    c = df.close; o = df.open; hi = df.high; lo = df.low
    idx = df.index; pos = {t: i for i, t in enumerate(idx)}
    out = []
    for t in idx[(idx.dayofweek == dow_a) & (idx.hour == h_a)]:
        tb = t + pd.Timedelta(days=(dow_b - dow_a) % 7, hours=h_b - h_a)
        if tb not in pos: continue
        pa = c[t]; ib = pos[tb]; pb = c.iloc[ib]
        g = pb / pa - 1
        if abs(g) < umbral: continue
        s = (-1 if g > 0 else 1) * (1 if fade else -1)
        ie = ib + delay
        if ie + H >= len(c): continue
        pe = o.iloc[ie]; px = c.iloc[ie + H - 1]
        if fade:
            for j in range(ie, ie + H):
                if (s > 0 and hi.iloc[j] >= pa) or (s < 0 and lo.iloc[j] <= pa):
                    px = pa if (s > 0 and pe < pa) or (s < 0 and pe > pa) else o.iloc[j]; break
        out.append((periodo(tb), s, s * (px / pe - 1) - COST))
    return out
res = []
for m in ['btc', 'eth', 'sol', 'xrp']:
    df = load(m)
    for nombre, (da, ha, db, hb) in {'CME': (4, 21, 6, 23), 'CME±1h': (4, 20, 6, 22), 'falso': (1, 21, 3, 23)}.items():
        for u in (0.01, 0.02, 0.03, 0.05):
            for H in (6, 24, 72):
                for fade in (True, False):
                    r = {}
                    for dl in (1, 2):
                        tr = pd.DataFrame(trades(df, da, ha, db, hb, u, H, fade, dl), columns=['p', 's', 'r'])
                        g = tr.groupby('p').r.agg(['count', 'mean', 'sum'])
                        r[dl] = g
                    g = r[1]
                    ok = all(p in g.index and g.loc[p, 'count'] >= 8 and g.loc[p, 'sum'] > 0 for p in ('E18-21', '2022', '2023')) \
                        and all(p in r[2].index and r[2].loc[p, 'sum'] > 0 for p in ('E18-21', '2022', '2023'))
                    fila = dict(m=m, tipo=nombre, u=u, H=H, lado='cerrar' if fade else 'seguir', pasa=ok)
                    for p in ('E18-21', '2022', '2023', 'I24-25'):
                        fila[p] = f"{int(g.loc[p,'count'])}:{100*g.loc[p,'mean']:+.2f}" if p in g.index else '-'
                    res.append(fila)
R = pd.DataFrame(res)
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 500)
print(R.groupby(['tipo', 'lado']).pasa.agg(['sum', 'count']))
print(R[R.pasa])
print(R[(R.tipo == 'CME') & (R.u == 0.02)])
