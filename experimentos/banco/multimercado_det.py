"""(31/12/2026 15:05) Detalle de la mejor regla de rebote de multimercado.py («comprar tras caer > t en n velas de 4 h con
el precio bajo la media de 50 días, vender d días después»): vecinos de la rejilla (robustez), mercado a mercado,
episodios (días distintos) y solo los 4 mercados de siempre. Solo informa; 2026 no se usa."""
import numpy as np, pandas as pd, multimercado as M
DATA = M.carga(); mk = list(DATA)
def ops(n, t, d, st=0, delay=0, vv=0, cond='bajo'):
    out = []
    for a in mk:
        df = DATA[a]; c = df.close.values
        rn = c / pd.Series(c).shift(n).values - 1
        with np.errstate(invalid='ignore'):
            m = (rn < -t) & ((df.bajo50.values == True) if cond == 'bajo' else (df.bajo50.values == False) if cond == 'sobre' else df.ma50ok.values)
            if vv: m &= df.volume.values / pd.Series(df.volume.values).rolling(20).mean().shift(1).values > vv
        for j, x in M.trades(c, np.where(m)[0], d * 6, st, 1, delay):
            out.append((a, df.index[j], x))
    return pd.DataFrame(out, columns=['m', 'ts', 'r'])
def per(o):
    y = o.ts.dt.year
    g = lambda m: o[m]
    s = []
    for nm, m in (('18-21', y <= 2021), ('2022', y == 2022), ('2023', y == 2023), ('24-25', (y >= 2024) & (y <= 2025))):
        x = o[m]; s.append(f"{nm} {len(x):3d} op {100*x.r.mean():+5.2f} % ({x.ts.dt.date.nunique():2d} días)" if len(x) else f'{nm} 0')
    return ' | '.join(s)
print('VECINOS (n velas de 4 h, caída t, plazo d días; al cierre):')
for n in (3, 6, 12, 18):
    for t in (0.10, 0.12, 0.15, 0.20, 0.25):
        for d in (1, 2, 3):
            print(f'n {n:2d} t {t:.2f} d {d}: ' + per(ops(n, t, d)))
print('\nMISMA REGLA SIN la condición bajo la media (cualquier tendencia) y SOLO sobre la media:')
print('cualquiera: ' + per(ops(6, 0.15, 1, cond='todo')))
print('sobre     : ' + per(ops(6, 0.15, 1, cond='sobre')))
print('una vela tarde: ' + per(ops(6, 0.15, 1, delay=1)))
print('dos velas tarde: ' + per(ops(6, 0.15, 1, delay=2)))
print('con stop 5 %: ' + per(ops(6, 0.15, 1, st=0.05)))
o = ops(6, 0.15, 1)
print('\nPOR MERCADO (n 6, t 0.15, d 1):')
for a in mk:
    x = o[o.m == a]; y = x.ts.dt.year
    print(f"{a:5s} " + ' '.join(f"{p}:{len(x[s])}/{100*x[s].r.mean():+.1f}" for p, s in (('18-21', y <= 2021), ('22', y == 2022), ('23', y == 2023), ('24-25', (y >= 2024) & (y <= 2025))) if len(x[s])))
print('\nSOLO BTC ETH XRP SOL: ' + per(o[o.m.isin(['btc', 'eth', 'xrp', 'sol'])]))
print('\nEPISODIOS 2022-25 (por día):')
x = o[(o.ts.dt.year >= 2022) & (o.ts.dt.year <= 2025)]
for dday, g in x.groupby(x.ts.dt.date):
    print(dday, len(g), f'{100*g.r.mean():+.1f} %', ' '.join(g.m))
# media por episodio (cada día cuenta una vez)
for nm, (y0, y1) in (('18-21', (2018, 2021)), ('2022', (2022, 2022)), ('2023', (2023, 2023)), ('24-25', (2024, 2025))):
    z = o[(o.ts.dt.year >= y0) & (o.ts.dt.year <= y1)]
    e = z.groupby(z.ts.dt.date).r.mean()
    print(f'{nm}: {len(e)} días, media por día {100*e.mean():+.2f} %, días en positivo {100*(e>0).mean():.0f} %, mediana {100*e.median():+.2f} %')
