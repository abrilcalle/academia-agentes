"""(31/12/2026 15:05) La regla de rebote de multimercado.py con lo que de verdad ve la ejecución diaria (00:20 UTC):
velas DIARIAS, caída de 1 o 2 días > t, compra al cierre del día (o al día siguiente), venta 1-3 días después.
14 cripto; 2026 no se usa. Además una cartera simple: cada señal pone el 5 % del dinero, como mucho 30 % a la vez."""
import numpy as np, pandas as pd, multimercado as M
DATA = M.carga()
DD = {}
for a, d4 in DATA.items():
    d = d4.close.resample('1D').last().dropna().to_frame('close')
    d['bajo50'] = d4.bajo50.resample('1D').first().reindex(d.index).values
    DD[a] = d
def ops(n, t, h, delay=0, cond='bajo'):
    out = []
    for a, d in DD.items():
        c = d.close.values; rn = c / pd.Series(c).shift(n).values - 1
        with np.errstate(invalid='ignore'):
            m = (rn < -t) & ((d.bajo50.values == True) if cond == 'bajo' else True)
        busy = -1
        for i in np.where(m)[0]:
            j0 = i + delay
            if j0 <= busy or j0 + h >= len(c): continue
            out.append((a, d.index[j0], c[j0 + h] / c[j0] - 1 - M.COST)); busy = j0 + h
    return pd.DataFrame(out, columns=['m', 'ts', 'r'])
def per(o):
    y = o.ts.dt.year; s = []
    for nm, m in (('18-21', y <= 2021), ('2022', y == 2022), ('2023', y == 2023), ('24-25', (y >= 2024) & (y <= 2025))):
        x = o[m]; s.append(f"{nm} {len(x):3d} op {100*x.r.mean():+5.2f} % acierto {100*(x.r>0).mean():3.0f} % ({x.ts.dt.date.nunique():2d} días)" if len(x) else f'{nm} 0')
    return ' | '.join(s)
for n in (1, 2):
    for t in (0.10, 0.12, 0.15, 0.20):
        for h in (1, 2, 3):
            for delay in (0, 1):
                print(f'caída {n} d > {t:.2f}, venta {h} d, {"al cierre" if not delay else "1 día tarde"}: ' + per(ops(n, t, h, delay)))
print('\nCARTERA (caída 1 d > 12 %, bajo la media de 50, venta a 1 día, 5 % por señal, tope 30 %):')
for t in (0.10, 0.12, 0.15):
    o = ops(1, t, 1)
    for nm, (y0, y1) in (('2018', (2018, 2018)), ('2019', (2019, 2019)), ('2020', (2020, 2020)), ('2021', (2021, 2021)), ('2022', (2022, 2022)), ('2023', (2023, 2023)), ('2024', (2024, 2024)), ('2025', (2025, 2025))):
        z = o[(o.ts.dt.year >= y0) & (o.ts.dt.year <= y1)]
        g = z.groupby(z.ts.dt.date).r.agg(['sum', 'count'])
        pnl = [s / c * min(0.05 * c, 0.30) for s, c in zip(g['sum'], g['count'])]
        print(f'  t {t:.2f} {nm}: {len(g):2d} días con señal, cartera {100*(np.prod(1+np.array(pnl))-1 if pnl else 0):+5.1f} %, peor día {100*min(pnl) if pnl else 0:+.1f} %')
