"""(12/12/2026 10:05) Agente de RUPTURA CON VOLUMEN en velas de 4 h (alza) y su espejo en corto (pierde el mínimo con volumen).
Pista del 12/12 (figuras_prev.py): la ruptura con volumen en 4 h ganó al azar en 2018-21, 2022 y 2023, pero aquella criba
miró 2022-23 para quedarse con las 15 combinaciones. Aquí se hace como agente: parámetros (n velas, volumen, plazo, stop)
elegidos SOLO con 2018-21, una misma regla para las 4 cripto, y medida en 2022 y 2023 contra el azar (mismas operaciones,
misma regla de salida, entradas en velas al azar del mismo año; z). Entrada al cierre de la vela de 4 h (actuar cada hora)
o 4 h tarde. Coste 0,16 % ida y vuelta (USDC 0,05 % + 0,03 % por lado) + interés del corto. Uso: python3 ruptura_agente.py [carpeta data]"""
import sys, glob, numpy as np, pandas as pd, itertools
D = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/academia-agentes/data'
COST, SIH = 0.0016, 0.000023
usdc = pd.read_csv(f'{D}/usdc_eur_1d.csv', parse_dates=['ts']).set_index('ts')['close']
def load(a):
    df = pd.concat(pd.read_csv(f, parse_dates=['ts']) for f in sorted(glob.glob(f'{D}/{a}_eur_1h/*.csv'))).set_index('ts')
    df = df[~df.index.duplicated()].sort_index()
    df = df.resample('4h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'}).dropna()
    df = df[df.index >= '2017-12-01']
    u = usdc.reindex(df.index.normalize()).ffill().bfill().values
    for k in ('open', 'high', 'low', 'close'): df[k] = df[k] / u
    return df
DATA = {a: load(a) for a in ('btc', 'eth', 'xrp', 'sol')}
PER = {'entreno': (2018, 2021), '2022': (2022, 2022), '2023': (2023, 2023), '2024-25': (2024, 2025)}
def signal(df, n, v, lado):
    h, l, c, vol = df.high.values, df.low.values, df.close.values, df.volume.values
    hh = pd.Series(h).rolling(n).max().shift(1).values; ll = pd.Series(l).rolling(n).min().shift(1).values
    vm = pd.Series(vol).rolling(n).mean().shift(1).values
    with np.errstate(invalid='ignore', divide='ignore'):
        vr = vol / vm
        return ((c > hh) if lado == 1 else (c < ll)) & (vr > v)
def trades(c, ent_idx, hb, stop, lado, delay):
    """Devuelve rentabilidad de cada operación (una a la vez)."""
    out, busy = [], -1
    N = len(c)
    for i in ent_idx:
        j0 = i + delay
        if j0 <= busy or j0 + 1 >= N: continue
        p0 = c[j0]; end = min(j0 + hb, N - 1); k = end
        if stop:
            path = c[j0 + 1:end + 1] / p0 - 1
            hit = np.where(lado * path <= -stop)[0]
            if len(hit): k = j0 + 1 + hit[0]
        r = lado * (c[k] / p0 - 1) - COST - (SIH * 4 * (k - j0) if lado == -1 else 0)
        out.append(r); busy = k
    return np.array(out)
def evalua(n, v, hd, stop, lado, delay=0, rng=None, NS=0):
    res = {}
    for pn, (y0, y1) in PER.items():
        allr, rnd = [], []
        for a, df in DATA.items():
            yr = df.index.year.values; m = (yr >= y0) & (yr <= y1)
            if m.sum() < 500: continue
            s = signal(df, n, v, lado) & m
            c = df.close.values
            r = trades(c, np.where(s)[0], hd * 6, stop, lado, delay)
            allr.append(r)
            if NS:
                pool_ = np.where(m)[0]; k = max(len(r), 1)
                rnd.append([trades(c, np.sort(rng.choice(pool_, k, replace=False)), hd * 6, stop, lado, delay)[:k].mean() for _ in range(NS)])
        r = np.concatenate(allr) if allr else np.array([])
        row = dict(n=len(r), hit=(r > 0).mean() if len(r) else np.nan, media=r.mean() if len(r) else np.nan)
        if NS and len(r):
            # azar: media ponderada por nº de operaciones de cada cripto
            w = np.array([len(x) for x in allr], float); rb = (np.array(rnd) * w[:, None]).sum(0) / w.sum()
            row['z'] = (row['media'] - rb.mean()) / (rb.std() + 1e-12); row['azar'] = rb.mean()
        res[pn] = row
    return res
if __name__ == '__main__':
    rng = np.random.default_rng(0)
    for lado in (1, -1):
        rows = []
        for n, v, hd, stop in itertools.product((20, 40, 60, 90), (1.5, 2.0, 2.5, 3.0), (1, 2, 3), (0, 0.03, 0.05)):
            e = evalua(n, v, hd, stop, lado)
            rows.append(dict(n=n, v=v, h=hd, stop=stop, **{f'{k}_{p}': e[p][k] for p in PER for k in ('n', 'hit', 'media')}))
        T = pd.DataFrame(rows)
        T.to_csv(f'/tmp/ruptura_{lado}.csv', index=False)
        ok = T[T.n_entreno >= 60].copy()
        ok['score'] = ok.media_entreno * np.sqrt(ok.n_entreno)  # t aproximado sin varianza: favorece muestras grandes
        best = ok.sort_values('score', ascending=False).head(5)
        print('== lado', 'ALZA' if lado == 1 else 'CORTO', '| combinaciones', len(T), '| con media>0 en entreno', int((ok.media_entreno > 0).sum()), 'de', len(ok))
        print('   y también >0 en 2022 y 2023:', int(((ok.media_entreno > 0) & (ok.media_2022 > 0) & (ok.media_2023 > 0)).sum()))
        print(best[['n', 'v', 'h', 'stop', 'n_entreno', 'hit_entreno', 'media_entreno', 'n_2022', 'hit_2022', 'media_2022', 'n_2023', 'hit_2023', 'media_2023']].round(4).to_string())
        b = best.iloc[0]
        for delay in (0, 1):
            e = evalua(int(b.n), b.v, int(b.h), b.stop, lado, delay, rng, NS=300)
            print(f'   ELEGIDA (n={int(b.n)} v={b.v} h={int(b.h)} stop={b.stop}) retraso {4*delay} h:',
                  ' | '.join(f"{p}: {e[p]['n']} op, acierto {100*e[p]['hit']:.0f} %, media {100*e[p]['media']:+.2f} % (azar {100*e[p].get('azar',0):+.2f} %, z {e[p].get('z',0):+.2f})" for p in PER))
        # robustez: vecinos de la elegida (mismo h y stop, n y v cercanos)
        vec = T[(T.h == b.h) & (T.stop == b.stop)]
        print('   vecinos (n × v), media por operación entreno / 2022 / 2023 (%):')
        for _, r in vec.iterrows():
            print(f"     n={int(r.n):2d} v={r.v}: {100*r.media_entreno:+.2f} / {100*r.media_2022:+.2f} / {100*r.media_2023:+.2f}  ({int(r.n_entreno)}/{int(r.n_2022)}/{int(r.n_2023)} op)")
