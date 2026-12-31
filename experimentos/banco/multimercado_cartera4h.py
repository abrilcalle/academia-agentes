"""(31/12/2026 15:05) Cartera simple con la regla de rebote de 4 h (caída > 15 % en 6 velas de 4 h, bajo la media de 50,
venta a 1 día) en las 14 cripto: 5 % del dinero por señal, tope 30 % abiertos el mismo día; al cierre de la vela y
1 vela (4 h) tarde. Solo informa (2026 no se usa)."""
import numpy as np, pandas as pd, multimercado_det as X
for delay in (0, 1):
    for t in (0.12, 0.15, 0.20):
        o = X.ops(6, t, 1, delay=delay); lin = []
        for y in range(2018, 2026):
            z = o[o.ts.dt.year == y]; g = z.groupby(z.ts.dt.date).r.agg(['sum', 'count'])
            pnl = [s / c * min(0.05 * c, 0.30) for s, c in zip(g['sum'], g['count'])]
            lin.append(f"{y} {100*(np.prod(1+np.array(pnl))-1 if pnl else 0):+5.1f}")
        print(f'retraso {delay} vela, t {t:.2f}: ' + ' | '.join(lin))
