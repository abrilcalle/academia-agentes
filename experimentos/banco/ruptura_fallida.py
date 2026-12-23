"""(23/12/2026 21:05) RUPTURA FALLIDA → operar al revés (nuevo tipo de corto basado en rupturas).
Idea: las rupturas de alza con volumen en 4 h ganan al azar, pero las falsas no se reconocen en su vela (15/12). Si una ruptura
de alza FRACASA (en las W velas siguientes el cierre vuelve por debajo del nivel roto menos un margen x), los compradores
atrapados venden: corto h días con stop. Espejo: ruptura a la baja fallida → compra. Rejilla elegida SOLO con 2018-21,
medida en 2022 y 2023 (2024-25 informativo) contra el azar (mismas operaciones en velas al azar del año, z), al cierre y 1 vela tarde.
Uso: python3 ruptura_fallida.py [carpeta data]"""
import sys, itertools, numpy as np, pandas as pd
import ruptura_agente as RA
def signal(df, n, v, W, x, lado_ruptura):
    h, l, c, vol = df.high.values, df.low.values, df.close.values, df.volume.values
    hh = pd.Series(h).rolling(n).max().shift(1).values; ll = pd.Series(l).rolling(n).min().shift(1).values
    vm = pd.Series(vol).rolling(n).mean().shift(1).values
    with np.errstate(invalid='ignore', divide='ignore'):
        brk = ((c > hh) if lado_ruptura == 1 else (c < ll)) & (vol / vm > v)
    lvl = hh if lado_ruptura == 1 else ll
    out = np.zeros(len(c), bool); N = len(c)
    for i in np.where(brk)[0]:
        L = lvl[i]
        for j in range(i + 1, min(i + W + 1, N)):
            if (lado_ruptura == 1 and c[j] < L * (1 - x)) or (lado_ruptura == -1 and c[j] > L * (1 + x)):
                out[j] = True; break
    return out
def evalua(n, v, W, x, hd, stop, lado, delay=0, rng=None, NS=0):
    res = {}
    for pn, (y0, y1) in RA.PER.items():
        allr, rnd = [], []
        for a, df in RA.DATA.items():
            yr = df.index.year.values; m = (yr >= y0) & (yr <= y1)
            if m.sum() < 500: continue
            s = signal(df, n, v, W, x, -lado) & m
            c = df.close.values
            r = RA.trades(c, np.where(s)[0], hd * 6, stop, lado, delay); allr.append(r)
            if NS:
                pool_ = np.where(m)[0]; k = max(len(r), 1)
                rnd.append([RA.trades(c, np.sort(rng.choice(pool_, k, replace=False)), hd * 6, stop, lado, delay)[:k].mean() for _ in range(NS)])
        r = np.concatenate(allr) if allr else np.array([])
        row = dict(n=len(r), hit=(r > 0).mean() if len(r) else np.nan, media=r.mean() if len(r) else np.nan)
        if NS and len(r):
            w = np.array([len(q) for q in allr], float); rb = (np.nan_to_num(np.array(rnd)) * w[:, None]).sum(0) / w.sum()
            row['z'] = (row['media'] - rb.mean()) / (rb.std() + 1e-12); row['azar'] = rb.mean()
        res[pn] = row
    return res
if __name__ == '__main__':
    rng = np.random.default_rng(0)
    for lado in (-1, 1):
        rows = []
        for n, v, W, x, hd, stop in itertools.product((20, 40, 90), (1.5, 2.0, 3.0), (1, 3, 6), (0, 0.01, 0.02), (1, 2, 3), (0, 0.05)):
            e = evalua(n, v, W, x, hd, stop, lado)
            rows.append(dict(n=n, v=v, W=W, x=x, h=hd, stop=stop, **{f'{k}_{p}': e[p][k] for p in RA.PER for k in ('n', 'hit', 'media')}))
        T = pd.DataFrame(rows); T.to_csv(f'fallida_{lado}.csv', index=False)
        ok = T[T.n_entreno >= 60].copy(); ok['score'] = ok.media_entreno * np.sqrt(ok.n_entreno)
        best = ok.sort_values('score', ascending=False).head(6)
        print('== FALLIDA →', 'CORTO (ruptura de alza que fracasa)' if lado == -1 else 'ALZA (ruptura a la baja que fracasa)', '| comb.', len(T),
              '| media>0 entreno', int((ok.media_entreno > 0).sum()), 'de', len(ok),
              '| y >0 en 2022 y 2023:', int(((ok.media_entreno > 0) & (ok.media_2022 > 0) & (ok.media_2023 > 0)).sum()))
        print(best[['n', 'v', 'W', 'x', 'h', 'stop', 'n_entreno', 'hit_entreno', 'media_entreno', 'n_2022', 'media_2022', 'n_2023', 'media_2023', 'media_2024-25']].round(4).to_string())
        b = best.iloc[0]
        for delay in (0, 1):
            e = evalua(int(b.n), b.v, int(b.W), b.x, int(b.h), b.stop, lado, delay, rng, NS=200)
            print(f'   ELEGIDA retraso {delay}:', ' | '.join(f"{p}: {e[p]['n']} op, {100*e[p]['hit']:.0f} %, {100*e[p]['media']:+.2f} % (azar {100*e[p].get('azar',0):+.2f}, z {e[p].get('z',0):+.2f})" for p in RA.PER))
