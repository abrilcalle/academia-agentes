"""(14/12/2026 15:05) RUPTURA CON VOLUMEN en el ORO (PAXG/USDT de Binance, desde 09/2020).
A) Las 3 reglas integradas (elegidas con las cripto 2018-21) aplicadas tal cual al oro: es un examen limpio, sin ajustar nada al oro.
B) Rejilla elegida SOLO con el entreno del oro (09/2020-2021): velas 4 h y 1 h, alza y corto.
Medida en 2022, 2023 (validación) y 2024-25 (informativo) contra el azar (mismas reglas de salida, entradas al azar; z).
Coste Binance: 0,10 % + 0,05 % por lado = 0,30 % ida y vuelta (+ interés del corto). Uso: python3 ruptura_oro.py [carpeta data]"""
import sys, glob, itertools, numpy as np, pandas as pd
D = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/academia-agentes/data'
COST, SIH = 0.0030, 0.000023
raw = pd.concat(pd.read_csv(f, parse_dates=['ts']) for f in sorted(glob.glob(f'{D}/paxg_usdt_1h/*.csv'))).set_index('ts')
raw = raw[~raw.index.duplicated()].sort_index()
def tf(rule):
    return raw.resample(rule).agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'}).dropna()
DATA = {'4h': tf('4h'), '1h': raw.copy()}
BPD = {'4h': 6, '1h': 24}
PER = {'entreno': ('2020-09-01', '2021-12-31'), '2022': ('2022-01-01', '2022-12-31'), '2023': ('2023-01-01', '2023-12-31'),
       '2024-25': ('2024-01-01', '2025-12-31')}
def signal(df, n, v, lado):
    h, l, c, vol = df.high.values, df.low.values, df.close.values, df.volume.values
    hh = pd.Series(h).rolling(n).max().shift(1).values; ll = pd.Series(l).rolling(n).min().shift(1).values
    vm = pd.Series(vol).rolling(n).mean().shift(1).values
    with np.errstate(invalid='ignore', divide='ignore'):
        return ((c > hh) if lado == 1 else (c < ll)) & (vol / vm > v)
def trades(c, idx, hb, stop, lado, delay, bh):
    out, busy, N = [], -1, len(c)
    for i in idx:
        j0 = i + delay
        if j0 <= busy or j0 + 1 >= N: continue
        p0 = c[j0]; end = min(j0 + hb, N - 1); k = end
        if stop:
            hit = np.where(lado * (c[j0 + 1:end + 1] / p0 - 1) <= -stop)[0]
            if len(hit): k = j0 + 1 + hit[0]
        out.append(lado * (c[k] / p0 - 1) - COST - (SIH * bh * (k - j0) if lado == -1 else 0)); busy = k
    return np.array(out)
def evalua(t, n, v, hd, stop, lado, delay=0, rng=None, NS=0):
    df = DATA[t]; c = df.close.values; s0 = signal(df, n, v, lado); res = {}
    for pn, (a, b) in PER.items():
        m = (df.index >= a) & (df.index <= b)
        r = trades(c, np.where(s0 & m)[0], hd * BPD[t], stop, lado, delay, 24 // BPD[t])
        row = dict(n=len(r), hit=(r > 0).mean() if len(r) else np.nan, media=r.mean() if len(r) else np.nan, suma=r.sum())
        if NS and len(r):
            pool_ = np.where(m)[0]
            rb = np.array([trades(c, np.sort(rng.choice(pool_, len(r) * 3, replace=False)), hd * BPD[t], stop, lado, delay, 24 // BPD[t])[:len(r)].mean() for _ in range(NS)])
            row['azar'] = rb.mean(); row['z'] = (row['media'] - rb.mean()) / (rb.std() + 1e-12)
        res[pn] = row
    return res
def fmt(e):
    return ' | '.join(f"{p}: {e[p]['n']} op, acierto {100*e[p]['hit']:.0f} %, media {100*e[p]['media']:+.2f} % (azar {100*e[p].get('azar',np.nan):+.2f}, z {e[p].get('z',np.nan):+.2f})" for p in PER)
if __name__ == '__main__':
    rng = np.random.default_rng(0)
    print('Oro: precio', {p: f"{100*(raw.close[a:b].iloc[-1]/raw.close[a:b].iloc[0]-1):+.0f} %" for p, (a, b) in PER.items()})
    print('== A) Reglas integradas (cripto 2018-21) aplicadas al oro')
    for nom, (t, n, v, hd, st, lado) in {'4h alza': ('4h', 20, 1.5, 3, .05, 1), '4h corto': ('4h', 20, 2.5, 3, .05, -1),
                                         '1h alza': ('1h', 168, 3.0, 3, 0, 1), '1h corto (no integrado)': ('1h', 168, 3.0, 3, 0, -1)}.items():
        for d in (0, 1):
            print(f'  {nom} retraso {d} vela:', fmt(evalua(t, n, v, hd, st, lado, d, rng, 200)))
    print('== B) Rejilla elegida solo con el entreno del oro (09/2020-2021)')
    G = {'4h': (10, 20, 40, 60, 90), '1h': (24, 48, 84, 168, 336)}
    for t in ('4h', '1h'):
        for lado in (1, -1):
            rows = []
            for n, v, hd, st in itertools.product(G[t], (1.5, 2.0, 2.5, 3.0), (1, 2, 3, 5), (0, .03, .05)):
                e = evalua(t, n, v, hd, st, lado)
                rows.append(dict(n=n, v=v, h=hd, stop=st, **{f'{k}_{p}': e[p][k] for p in PER for k in ('n', 'media')}))
            T = pd.DataFrame(rows); ok = T[T.n_entreno >= 20].copy()
            ok['score'] = ok.media_entreno * np.sqrt(ok.n_entreno)
            b = ok.sort_values('score', ascending=False).iloc[0]
            print(f'  {t} {"ALZA" if lado == 1 else "CORTO"}: {len(ok)} comb.; media>0 en entreno {int((ok.media_entreno>0).sum())}; '
                  f'>0 en entreno, 2022 y 2023 {int(((ok.media_entreno>0)&(ok.media_2022>0)&(ok.media_2023>0)).sum())}')
            for d in (0, 1):
                print(f'    ELEGIDA n={int(b.n)} v={b.v} h={int(b.h)} stop={b.stop} retraso {d}:', fmt(evalua(t, int(b.n), b.v, int(b.h), b.stop, lado, d, rng, 200)))
            vec = T[(T.h == b.h) & (T.stop == b.stop)]
            print('    vecinos n×v media entreno/2022/2023 (%):', '; '.join(f"{int(r.n)}/{r.v}: {100*r.media_entreno:+.1f}/{100*r.media_2022:+.1f}/{100*r.media_2023:+.1f}" for _, r in vec.iterrows()))
