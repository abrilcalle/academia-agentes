"""(01/01/2027 21:05) Operaciones de la vigía CON amplitud (regla integrada a las 15:05 en src/vigia.py) en el formato de
vigia_ops.pkl para wf_vigia: caída > 15 % en 24 h, o > 10 % con >= K de las 14 cripto cayendo > 10 % a la vez; cierre
de ayer bajo la media de 50; mirada cada hora, compra en la mirada siguiente, venta 24 h después. 2018-2025."""
import pickle, numpy as np, pandas as pd
from vigia_ops import carga, ops, COST
DATA = carga(); MK = list(DATA)
idx = sorted(set().union(*[DATA[a].index for a in MK]))
R24 = pd.DataFrame({a: DATA[a].close / DATA[a].close.shift(24) - 1 for a in MK}).reindex(idx)
BR = (R24 < -.10).sum(axis=1)
def ops_amp(K, t=.15, tb=.10, delay=1, hold=24, slo=True):
    out = []
    for a in MK:
        df = DATA[a]; c = df.close.values; ts = df.index; cl_t = ts + pd.Timedelta(hours=1)
        r24 = c / pd.Series(c).shift(24).values - 1
        br = BR.reindex(ts).values
        with np.errstate(invalid='ignore'):
            m = ((r24 < -t) | ((r24 < -tb) & (br >= K))) & df.bajo50.values
        busy = -1
        for i in np.where(m)[0]:
            j0 = i + delay
            if j0 <= busy or j0 + hold >= len(c): continue
            k = j0 + hold
            out.append((a, cl_t[j0], cl_t[k], c[k] / c[j0] - 1 - COST)); busy = k
    return pd.DataFrame(out, columns=['m', 't_in', 't_out', 'r'])
R = {}
R['base'] = ops(DATA, MK, 1, .15, 1)
for K in (4, 7, 10): R[f'amp{K}'] = ops_amp(K)
R['amp7 r2'] = ops_amp(7, delay=2)
for k, o in R.items():
    y = o.t_in.dt.year
    print(k, ' | '.join(f"{p} {len(o[q]):3d} {100*o[q].r.mean():+5.2f}%" for p, q in (('18-21', y <= 2021), ('22', y == 2022), ('23', y == 2023), ('24-25', y >= 2024)) if len(o[q])), flush=True)
pickle.dump(R, open('vigia_amp_ops.pkl', 'wb'))
