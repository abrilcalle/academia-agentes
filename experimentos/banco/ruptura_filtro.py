"""(15/12/2026 15:05) ¿Se pueden separar las rupturas buenas de las FALSAS con la fuerza de la vela de la ruptura?
Pista de los toros del 14-15/12: los peores agentes de la semana fueron Ruptura BTC/ETH/XRP ↑ 4 h (−5,5 a −6,7 %, rupturas
falsas). Rasgos medidos EN la vela de la señal (sin mirar el futuro):
  clv   = dónde cierra dentro de la vela (1 = en el máximo; para el corto se usa 1 - clv)
  cuerpo= |cierre - apertura| / (máximo - mínimo)
  exceso= cuánto supera el nivel roto, en rangos medios de vela (ATR 20)
  vrel  = volumen / media (ya pasa el umbral de la regla; ¿más es mejor?)
  taker = proporción de compras agresivas (flujo de Binance, solo BTC y desde 2020; para el corto 1 - taker)
Para cada una de las 3 reglas integradas (4 h alza, 4 h corto, 1 h alza) y cada rasgo, el umbral (quedarse con el 33/50/67 %
de arriba o de abajo) se elige SOLO con 2018-21; se mide en 2022 y 2023: media por operación de las que se quedan frente a la
regla sin filtro, y z frente a entradas al azar (mismo número de operaciones). Uso: python3 ruptura_filtro.py [data]"""
import sys, glob, itertools, numpy as np, pandas as pd
D = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/academia-agentes/data'
COST, SIH = 0.0016, 0.000023
usdc = pd.read_csv(f'{D}/usdc_eur_1d.csv', parse_dates=['ts']).set_index('ts')['close']
def load(a, tf):
    df = pd.concat(pd.read_csv(f, parse_dates=['ts']) for f in sorted(glob.glob(f'{D}/{a}_eur_1h/*.csv'))).set_index('ts')
    df = df[~df.index.duplicated()].sort_index()[['open', 'high', 'low', 'close', 'volume']]
    if a == 'btc':
        fl = pd.concat(pd.read_csv(f, parse_dates=['ts']) for f in sorted(glob.glob(f'{D}/btc_eur_flujo_1h/*.csv'))).set_index('ts')
        fl = fl[~fl.index.duplicated()].sort_index()
        df['tv'] = fl.volume.reindex(df.index); df['tb'] = fl.taker_buy.reindex(df.index)
    else:
        df['tv'] = np.nan; df['tb'] = np.nan
    if tf == '4h':
        df = df.resample('4h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum',
                                    'tv': lambda x: x.sum(min_count=1), 'tb': lambda x: x.sum(min_count=1)})
    df = df.dropna(subset=['close'])
    df = df[df.index >= '2017-12-01']
    u = usdc.reindex(df.index.normalize()).ffill().bfill().values
    for k in ('open', 'high', 'low', 'close'): df[k] = df[k] / u
    return df
REGLAS = {'4h alza': dict(tf='4h', n=20, v=1.5, dias=3, stop=0.05, lado=1),
          '4h corto': dict(tf='4h', n=20, v=2.5, dias=3, stop=0.05, lado=-1),
          '1h alza': dict(tf='1h', n=168, v=3.0, dias=3, stop=0.0, lado=1)}
PER = {'entreno': (2018, 2021), '2022': (2022, 2022), '2023': (2023, 2023), '2024-25': (2024, 2025)}
def run(df, R, bpd):
    o, h, l, c, vol = (df[k].values for k in ('open', 'high', 'low', 'close', 'volume'))
    n, lado = R['n'], R['lado']
    hh = pd.Series(h).rolling(n).max().shift(1).values; ll = pd.Series(l).rolling(n).min().shift(1).values
    vm = pd.Series(vol).rolling(n).mean().shift(1).values
    atr = pd.Series(h - l).rolling(20).mean().shift(1).values
    with np.errstate(invalid='ignore', divide='ignore'):
        vr = vol / vm
        sig = ((c > hh) if lado == 1 else (c < ll)) & (vr > R['v'])
        rng_ = np.where(h > l, h - l, np.nan)
        clv = (c - l) / rng_; clv = clv if lado == 1 else 1 - clv
        cuerpo = np.abs(c - o) / rng_
        exceso = ((c - hh) if lado == 1 else (ll - c)) / atr
        tk = df.tb.values / df.tv.values; tk = tk if lado == 1 else 1 - tk
    hb, stop, N = int(R['dias'] * bpd), R['stop'], len(c)
    def trades(idx):
        out, busy = [], -1
        for i in idx:
            if i <= busy or i + 1 >= N: continue
            p0 = c[i]; k = min(i + hb, N - 1)
            if stop:
                hit = np.where(lado * (c[i + 1:k + 1] / p0 - 1) <= -stop)[0]
                if len(hit): k = i + 1 + hit[0]
            out.append((i, lado * (c[k] / p0 - 1) - COST - (SIH * 24 / bpd * (k - i) if lado == -1 else 0))); busy = k
        return out
    T = pd.DataFrame(trades(np.where(sig)[0]), columns=['i', 'r'])
    T['ts'] = df.index[T.i.values]; T['y'] = T.ts.dt.year
    for nm, x in (('clv', clv), ('cuerpo', cuerpo), ('exceso', exceso), ('vrel', vr), ('taker', tk)):
        T[nm] = x[T.i.values]
    return T, trades, c
def azar(trf, N, y, k, rng, NS=200):
    pool = np.where(y)[0]
    return np.array([np.mean([r for _, r in trf(np.sort(rng.choice(pool, k, replace=False)))] or [0]) for _ in range(NS)])
if __name__ == '__main__':
    rng = np.random.default_rng(1)
    for nombre, R in REGLAS.items():
        bpd = 6 if R['tf'] == '4h' else 24
        allT, ctx = [], {}
        for a in ('btc', 'eth', 'xrp', 'sol'):
            df = load(a, R['tf']); T, trf, c = run(df, R, bpd); T['a'] = a; allT.append(T); ctx[a] = (trf, df.index.year.values)
        T = pd.concat(allT, ignore_index=True)
        def per(p): y0, y1 = PER[p]; return T[(T.y >= y0) & (T.y <= y1)]
        base = {p: per(p).r for p in PER}
        print(f'\n===== {nombre}: base (sin filtro) ' + ' | '.join(f'{p} {len(b)} op {100*b.mean():+.2f} % acierto {100*(b>0).mean():.0f} %' for p, b in base.items()))
        for f in ('clv', 'cuerpo', 'exceso', 'vrel', 'taker'):
            tr = per('entreno').dropna(subset=[f])
            if f == 'taker': tr = tr[tr.y >= 2020]
            if len(tr) < 40: continue
            # correlación rasgo-resultado por periodo (Spearman)
            rho = {p: per(p).dropna(subset=[f])[[f, 'r']].corr('spearman').iloc[0, 1] for p in PER}
            best = None
            for q, d in itertools.product((0.33, 0.5, 0.67), ('alto', 'bajo')):
                th = tr[f].quantile(1 - q if d == 'alto' else q)
                keep = tr[f] >= th if d == 'alto' else tr[f] <= th
                sc = tr.r[keep].mean() * np.sqrt(keep.sum())
                if best is None or sc > best[0]: best = (sc, q, d, th)
            _, q, d, th = best
            out = []
            for p in ('entreno', '2022', '2023', '2024-25'):
                P = per(p).dropna(subset=[f])
                if f == 'taker' and p == 'entreno': P = P[P.y >= 2020]
                k = P[f] >= th if d == 'alto' else P[f] <= th
                out.append(f"{p}: {int(k.sum())} op {100*P.r[k].mean():+.2f} % (resto {100*P.r[~k].mean():+.2f} %, ρ {rho[p]:+.2f})")
            print(f'  {f:7s} elegido con entreno: {d} {int(q*100)} % (umbral {th:.2f}) -> ' + ' | '.join(out))
        # z frente al azar para la regla base y para el mejor filtro clv (informativo)
        for p in ('2022', '2023'):
            y0, y1 = PER[p]; zs = []
            for a in ('btc', 'eth', 'xrp', 'sol'):
                trf, yy = ctx[a]; P = per(p)[per(p).a == a]
                if len(P) == 0: continue
                rb = azar(trf, None, (yy >= y0) & (yy <= y1), len(P), rng, 100); zs.append((len(P), P.r.mean(), rb))
            w = np.array([z[0] for z in zs], float); rb = sum(z[2] * z[0] for z in zs) / w.sum(); m = sum(z[1] * z[0] for z in zs) / w.sum()
            print(f'  base {p}: media {100*m:+.2f} % azar {100*rb.mean():+.2f} % z {(m-rb.mean())/(rb.std()+1e-12):+.2f}')
