"""(31/12/2026 21:05) VIGÍA DE DESPLOMES: operaciones de la regla de rebote de multimercado.py
(«caída > t en 24 h con el cierre diario de ayer bajo la media de 50 → comprar, vender 24 h después»)
vista como la vería una tarea que mira el mercado cada hora (velas de 1 h) o cada 4 h, con retraso.
Guarda vigia_ops.pkl: {(mercados, marco, t, retraso): DataFrame(m, t_in, t_out, r)}, horas UTC reales de entrada y salida.
Solo 2018-2025 (2026 no se usa)."""
import glob, os, pickle, numpy as np, pandas as pd
D = '/home/claude/academia-agentes/data'
COST = 0.0016
def carga():
    out = {}
    for a in ('btc', 'eth', 'xrp', 'sol'):
        out[a] = pd.concat(pd.read_csv(f, parse_dates=['ts']) for f in sorted(glob.glob(f'{D}/{a}_eur_1h/*.csv'))).set_index('ts')
    for f in sorted(glob.glob(f'{D}/externo/otras_*_1h.csv')):
        out[os.path.basename(f)[6:-7]] = pd.read_csv(f, parse_dates=['ts']).set_index('ts')
    res = {}
    for a, df in out.items():
        df = df[~df.index.duplicated()].sort_index(); df = df[df.index < '2026-01-01']
        if df.index.tz is not None: df.index = df.index.tz_localize(None)
        df = df.asfreq('1h').ffill()        # huecos: último precio
        dd = df.close.resample('1D').last().dropna(); ma = dd.rolling(50).mean()
        bajo = (dd < ma).shift(1)
        df['bajo50'] = bajo.reindex(df.index.floor('1D')).values == True
        res[a] = df
    return res
def ops(DATA, mks, paso, t, delay, hold=24, cond=True):
    """paso = horas entre miradas (1 o 4); la señal se mira al cierre de cada vela de 'paso' horas;
    delay = miradas de retraso (1 = se compra en la mirada siguiente)."""
    out = []
    for a in mks:
        df = DATA[a]; c = df.close.values; ts = df.index
        cl_t = ts + pd.Timedelta(hours=1)          # hora de cierre de cada vela de 1 h
        r24 = c / pd.Series(c).shift(24).values - 1
        with np.errstate(invalid='ignore'):
            m = (r24 < -t) & (df.bajo50.values if cond else True)
        m &= (cl_t.hour % paso == 0)
        busy = -1
        for i in np.where(m)[0]:
            j0 = i + delay * paso
            if j0 <= busy or j0 + hold >= len(c): continue
            k = j0 + hold
            out.append((a, cl_t[j0], cl_t[k], c[k] / c[j0] - 1 - COST)); busy = k
    return pd.DataFrame(out, columns=['m', 't_in', 't_out', 'r'])
if __name__ == '__main__':
    DATA = carga(); M14 = list(DATA); M4 = ['btc', 'eth', 'xrp', 'sol']
    print('mercados', M14)
    R = {}
    for nm, mks in (('4', M4), ('14', M14)):
        for paso in (1, 4):
            for t in (0.12, 0.15, 0.20):
                for dl in (0, 1, 2):
                    o = ops(DATA, mks, paso, t, dl); R[(nm, paso, t, dl)] = o
                    y = o.t_in.dt.year
                    s = ' | '.join(f"{p} {len(o[q]):3d} {100*o[q].r.mean():+5.2f}%" for p, q in (('18-21', y <= 2021), ('22', y == 2022), ('23', y == 2023), ('24-25', y >= 2024)) if len(o[q]))
                    print(f'mercados {nm:2s} cada {paso} h t {t:.2f} retraso {dl}: {s}', flush=True)
    pickle.dump(R, open('vigia_ops.pkl', 'wb'))
