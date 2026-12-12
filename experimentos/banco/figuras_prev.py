"""¿Las figuras de chartismo (M, W, triple suelo, HCH, triángulo, bandera, zona de demanda, pérdida de soporte,
ruptura con volumen) avisan de la dirección a 1-7 días? Entrar al cierre de la vela de la figura, salir h días después,
0,10 % ida y vuelta (+ interés de corto). Pasa si acierta > 50 % y gana de media en 2018-21 Y 2022 Y 2023.
Control: las mismas señales barajadas por bloques (20 días). Solo datos hasta 31/12/2023."""
import sys, os, glob, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/academia-agentes/src')
from indicators import Ind
import patterns as P
D = '/home/claude/academia-agentes/data'
COST, SI = 0.001, 0.000023 * 24
usdc = pd.read_csv(f'{D}/usdc_eur_1d.csv', parse_dates=['ts']).set_index('ts')['close']
def load(a, tf):
    if tf == '1d':
        df = pd.read_csv(f'{D}/{a}_eur_1d.csv', parse_dates=['ts']).set_index('ts')
    else:
        df = pd.concat(pd.read_csv(f, parse_dates=['ts']) for f in sorted(glob.glob(f'{D}/{a}_eur_1h/*.csv'))).set_index('ts')
        df = df[~df.index.duplicated()].resample('4h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'}).dropna()
    df = df[(df.index >= '2017-06-01') & (df.index < '2024-01-01')]
    u = usdc.reindex(df.index.normalize()).ffill().bfill().values
    for k in ('open', 'high', 'low', 'close'):
        df[k] = df[k] / u
    return df
FIG = {}
for n in (20, 40, 60):
    for tol in (0.02, 0.04):
        FIG[f'W_n{n}_t{tol}'] = (lambda I, n=n, t=tol: P.double_bottom(I, n, t), 'alza')
        FIG[f'M_n{n}_t{tol}'] = (lambda I, n=n, t=tol: P.double_top(I, n, t), 'corto')
        FIG[f'triple_suelo_n{n}_t{tol}'] = (lambda I, n=n, t=tol: P.triple_bottom(I, n, t), 'alza')
        FIG[f'HCH_inv_n{n}_t{tol}'] = (lambda I, n=n, t=tol: P.inv_head_shoulders(I, n, t), 'alza')
        FIG[f'HCH_n{n}_t{tol}'] = (lambda I, n=n, t=tol: P.head_shoulders(I, n, t), 'corto')
        FIG[f'triangulo_asc_n{n}_t{tol}'] = (lambda I, n=n, t=tol: P.asc_triangle(I, n, t), 'alza')
        FIG[f'zona_demanda_n{n}_t{tol}'] = (lambda I, n=n, t=tol: P.support_bounce(I, n, t), 'alza')
        FIG[f'pierde_soporte_n{n}_t{tol}'] = (lambda I, n=n, t=tol: P.support_break(I, n, t), 'corto')
    for imp in (0.08, 0.15):
        FIG[f'bandera_n{n}_i{imp}'] = (lambda I, n=n, i=imp: P.bull_flag(I, n, i), 'alza')
    for vol in (1.5, 2.5):
        FIG[f'ruptura_vol_n{n}_v{vol}'] = (lambda I, n=n, v=vol: P.resistance_break_volume(I, n, v), 'alza')
H = (1, 2, 3, 4, 7)
YRS = {'entreno': (2018, 2021), '2022': (2022, 2022), '2023': (2023, 2023)}
def evaluate(sig, c, idx, bpd, h, lado):
    hb = h * bpd
    fut = np.full(len(c), np.nan); fut[:-hb] = c[hb:] / c[:-hb] - 1
    out = {}
    yr = idx.year
    for k, (y0, y1) in YRS.items():
        rs = []; last = -10**9
        for i in np.where(sig & (yr >= y0) & (yr <= y1))[0]:
            if i - last >= hb and not np.isnan(fut[i]):
                r = fut[i] if lado == 'alza' else -fut[i] - SI * h
                rs.append(r - COST); last = i
        rs = np.array(rs)
        out[k] = (len(rs), (rs > 0).mean() if len(rs) else np.nan, rs.mean() if len(rs) else np.nan)
    return out
def run(sigs, data):
    res = []
    for (a, tf, name), sig in sigs.items():
        c, idx, bpd = data[(a, tf)]
        lado = FIG[name][1]
        for h in H:
            for l in (lado, 'corto' if lado == 'alza' else 'alza'):
                o = evaluate(sig, c, idx, bpd, h, l)
                ok = all(o[k][0] >= 8 and o[k][1] > 0.5 and o[k][2] > 0 for k in YRS)
                res.append(dict(a=a, tf=tf, fig=name, h=h, lado=l, natural=(l == lado), ok=ok,
                                **{f'n_{k}': o[k][0] for k in YRS}, **{f'acierto_{k}': o[k][1] for k in YRS},
                                **{f'media_{k}': o[k][2] for k in YRS}))
    return pd.DataFrame(res)
data, sigs = {}, {}
for a in ('btc', 'eth', 'xrp', 'sol'):
    for tf, bpd in (('1d', 1), ('4h', 6)):
        df = load(a, tf)
        I = Ind(df.open, df.high, df.low, df.close, bpy=365 * bpd, v=df.volume)
        data[(a, tf)] = (df.close.values, df.index, bpd)
        for name, (fn, _) in FIG.items():
            s = np.asarray(fn(I), bool)
            if s.sum() >= 5:
                sigs[(a, tf, name)] = s
R = run(sigs, data)
R.to_csv('/tmp/claude-0/s/figuras_res.csv', index=False)
val = R[(R.n_entreno >= 8) & (R.n_2022 >= 8) & (R.n_2023 >= 8)]
print('combinaciones', len(R), 'con datos', len(val), 'pasan', int(R.ok.sum()), '(en su sentido natural', int(R[R.natural].ok.sum()), ')')
print(R[R.ok][['a', 'tf', 'fig', 'h', 'lado', 'n_entreno', 'n_2022', 'n_2023', 'acierto_entreno', 'acierto_2022', 'acierto_2023']].to_string())
# acierto medio por figura (sentido natural, 3 días, todas las variantes y mercados)
R['familia'] = R.fig.str.split('_n').str[0]
g = R[R.natural & (R.h == 3)].groupby(['familia', 'tf'])[['acierto_entreno', 'acierto_2022', 'acierto_2023', 'media_entreno', 'media_2022', 'media_2023', 'n_entreno', 'n_2022', 'n_2023']].mean()
print(g.round(3).to_string())
# control
rng = np.random.default_rng(1); cs = []; csn = []
for it in range(10):
    sb = {}
    for k, s in sigs.items():
        bpd = data[(k[0], k[1])][2]; B = 20 * bpd
        b = [s[i:i + B] for i in range(0, len(s), B)]; rng.shuffle(b); sb[k] = np.concatenate(b)
    Rb = run(sb, data); cs.append(int(Rb.ok.sum())); csn.append(int(Rb[Rb.natural].ok.sum()))
print('azar: pasan media', np.mean(cs), 'rango', min(cs), max(cs), '| sentido natural', np.mean(csn))
