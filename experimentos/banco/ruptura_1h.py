"""(12/12/2026 21:05) Ruptura con volumen en velas de 1 h (idea abierta del 12/12 10:05: "lo mismo en velas de 1 h").
Misma metodología que ruptura_agente.py (4 h): rejilla elegida SOLO con 2018-21, una regla para las 4 cripto, medida en 2022,
2023 (y 2024-25 informativo) contra el azar (mismas operaciones y salida en velas al azar del mismo año; z), entrando al cierre
de la vela o 1 h tarde. Coste 0,16 % ida y vuelta + interés del corto por hora. Uso: python3 ruptura_1h.py [carpeta data]"""
import sys, itertools, numpy as np, pandas as pd
import ruptura_agente as RA
D = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/academia-agentes/data'
def load1h(a):
    import glob
    df = pd.concat(pd.read_csv(f, parse_dates=['ts']) for f in sorted(glob.glob(f'{D}/{a}_eur_1h/*.csv'))).set_index('ts')
    df = df[~df.index.duplicated()].sort_index()[['open', 'high', 'low', 'close', 'volume']].dropna()
    df = df[df.index >= '2017-12-01']
    u = RA.usdc.reindex(df.index.normalize()).ffill().bfill().values
    for k in ('open', 'high', 'low', 'close'): df[k] = df[k] / u
    return df
RA.DATA = {a: load1h(a) for a in ('btc', 'eth', 'xrp', 'sol')}
def trades1h(c, ent_idx, hb, stop, lado, delay):
    out, busy, N = [], -1, len(c)
    for i in ent_idx:
        j0 = i + delay
        if j0 <= busy or j0 + 1 >= N: continue
        p0 = c[j0]; end = min(j0 + hb, N - 1); k = end
        if stop:
            hit = np.where(lado * (c[j0 + 1:end + 1] / p0 - 1) <= -stop)[0]
            if len(hit): k = j0 + 1 + hit[0]
        out.append(lado * (c[k] / p0 - 1) - RA.COST - (RA.SIH * (k - j0) if lado == -1 else 0)); busy = k
    return np.array(out)
RA.trades = trades1h
def evalua(n, v, hh, stop, lado, delay=0, rng=None, NS=0):
    # RA.evalua multiplica el plazo por 6 (velas de 4 h por día): pasamos horas/6 no sirve con enteros -> reimplementación mínima
    res = {}
    for pn, (y0, y1) in RA.PER.items():
        allr, rnd = [], []
        for a, df in RA.DATA.items():
            yr = df.index.year.values; m = (yr >= y0) & (yr <= y1)
            if m.sum() < 2000: continue
            s = RA.signal(df, n, v, lado) & m; c = df.close.values
            r = trades1h(c, np.where(s)[0], hh, stop, lado, delay); allr.append(r)
            if NS:
                pool_ = np.where(m)[0]; k = max(len(r), 1)
                rnd.append([trades1h(c, np.sort(rng.choice(pool_, k, replace=False)), hh, stop, lado, delay)[:k].mean() for _ in range(NS)])
        r = np.concatenate(allr) if allr else np.array([])
        row = dict(n=len(r), hit=(r > 0).mean() if len(r) else np.nan, media=r.mean() if len(r) else np.nan)
        if NS and len(r):
            w = np.array([len(x) for x in allr], float); rb = (np.array(rnd) * w[:, None]).sum(0) / w.sum()
            row['z'] = (row['media'] - rb.mean()) / (rb.std() + 1e-12); row['azar'] = rb.mean()
        res[pn] = row
    return res
if __name__ == '__main__':
    rng = np.random.default_rng(0); PER = RA.PER
    for lado in (1, -1):
        rows = []
        for n, v, hh, stop in itertools.product((24, 48, 96, 168), (1.5, 2.0, 2.5, 3.0), (6, 12, 24, 48, 72), (0, 0.02, 0.03, 0.05)):
            e = evalua(n, v, hh, stop, lado)
            rows.append(dict(n=n, v=v, h=hh, stop=stop, **{f'{k}_{p}': e[p][k] for p in PER for k in ('n', 'hit', 'media')}))
        T = pd.DataFrame(rows); T.to_csv(f'/tmp/rup1h_{lado}.csv', index=False)
        ok = T[T.n_entreno >= 100].copy(); ok['score'] = ok.media_entreno * np.sqrt(ok.n_entreno)
        best = ok.sort_values('score', ascending=False).head(5)
        print('== lado', 'ALZA' if lado == 1 else 'CORTO', '| comb.', len(T), '| media>0 entreno', int((ok.media_entreno > 0).sum()), 'de', len(ok),
              '| y >0 en 2022 y 2023:', int(((ok.media_entreno > 0) & (ok.media_2022 > 0) & (ok.media_2023 > 0)).sum()))
        print(best[['n', 'v', 'h', 'stop', 'n_entreno', 'hit_entreno', 'media_entreno', 'n_2022', 'media_2022', 'n_2023', 'media_2023', 'media_2024-25']].round(4).to_string())
        b = best.iloc[0]
        for delay in (0, 1):
            e = evalua(int(b.n), b.v, int(b.h), b.stop, lado, delay, rng, NS=200)
            print(f'   ELEGIDA (n={int(b.n)} v={b.v} h={int(b.h)} stop={b.stop}) retraso {delay} h:',
                  ' | '.join(f"{p}: {e[p]['n']} op, {100*e[p]['hit']:.0f} %, {100*e[p]['media']:+.2f} % (azar {100*e[p].get('azar',0):+.2f}, z {e[p].get('z',0):+.2f})" for p in PER))
        vec = T[(T.h == b.h) & (T.stop == b.stop)]
        print('   vecinos n×v media entreno/2022/2023 (%):')
        for _, r in vec.iterrows():
            print(f"     n={int(r.n):3d} v={r.v}: {100*r.media_entreno:+.2f} / {100*r.media_2022:+.2f} / {100*r.media_2023:+.2f} ({int(r.n_entreno)}/{int(r.n_2022)}/{int(r.n_2023)})")
