"""(21/12/2026 21:05) RUPTURA DEL COCIENTE en velas de 4 h (operación de pareja neutral al mercado).
Idea: la ruptura con volumen en 4 h es lo único que gana al azar (12/12); las parejas solo se probaron en velas diarias
con vuelta a la media / tendencia (10/11). Aquí: cuando el cociente A/B (en USDC) cierra por encima del máximo de las
últimas n velas de 4 h (con volumen en euros de A > v × su media; v = 0 sin filtro), comprar A con la mitad del dinero y
vender B en corto con la otra mitad durante h días (stop sobre la pareja). Ganaría tanto si el mercado sube como si baja.
Rejilla elegida SOLO con 2018-21; medida en 2022, 2023 (2024-25 informativo) contra el azar (mismas operaciones en velas
al azar del mismo año, z), al cierre y una vela tarde. Coste: dos patas de medio dinero = 0,16 % + interés del corto (mitad).
Uso: python3 ruptura_cociente.py [carpeta data]"""
import sys, itertools, numpy as np, pandas as pd
import ruptura_agente as RA
A4 = ('btc', 'eth', 'xrp', 'sol')
PARES = list(itertools.combinations(A4, 2))
PAIRS = {}
for a, b in PARES:
    da, db = RA.DATA[a], RA.DATA[b]
    ix = da.index.intersection(db.index)
    ca, cb = da.close.reindex(ix).values, db.close.reindex(ix).values
    va, vb = (da.volume * da.close).reindex(ix).values, (db.volume * db.close).reindex(ix).values
    PAIRS[(a, b)] = dict(ix=ix, ca=ca, cb=cb, va=va, vb=vb, yr=ix.year.values)
def signal(P, n, v, lado):
    r = P['ca'] / P['cb']
    if lado == 1: lvl = pd.Series(r).rolling(n).max().shift(1).values; vol = P['va']; brk = r > lvl
    else: lvl = pd.Series(r).rolling(n).min().shift(1).values; vol = P['vb']; brk = r < lvl
    if v <= 0: return brk
    vm = pd.Series(vol).rolling(n).mean().shift(1).values
    with np.errstate(invalid='ignore', divide='ignore'): return brk & (vol / vm > v)
def trades(P, ent, hb, stop, lado, delay):
    ca, cb = P['ca'], P['cb']; L, S = (ca, cb) if lado == 1 else (cb, ca)
    out, busy, N = [], -1, len(ca)
    for i in ent:
        j0 = i + delay
        if j0 <= busy or j0 + 1 >= N: continue
        end = min(j0 + hb, N - 1)
        path = 0.5 * (L[j0 + 1:end + 1] / L[j0] - 1) - 0.5 * (S[j0 + 1:end + 1] / S[j0] - 1)
        k = len(path) - 1
        if stop:
            hit = np.where(path <= -stop)[0]
            if len(hit): k = hit[0]
        out.append(path[k] - RA.COST - 0.5 * RA.SIH * 4 * (k + 1)); busy = j0 + 1 + k
    return np.array(out)
def evalua(n, v, hd, stop, lado, delay=0, rng=None, NS=0, pares=None):
    res = {}
    for pn, (y0, y1) in RA.PER.items():
        allr, rnd = [], []
        for key in (pares or PAIRS):
            P = PAIRS[key]; m = (P['yr'] >= y0) & (P['yr'] <= y1)
            if m.sum() < 500: continue
            s = signal(P, n, v, lado) & m
            r = trades(P, np.where(s)[0], hd * 6, stop, lado, delay); allr.append(r)
            if NS:
                pool_ = np.where(m)[0]; k = max(len(r), 1)
                rnd.append([trades(P, np.sort(rng.choice(pool_, k, replace=False)), hd * 6, stop, lado, delay)[:k].mean() for _ in range(NS)])
        r = np.concatenate(allr) if allr else np.array([])
        row = dict(n=len(r), hit=(r > 0).mean() if len(r) else np.nan, media=r.mean() if len(r) else np.nan, total=r.sum() if len(r) else 0)
        if NS and len(r):
            w = np.array([len(x) for x in allr], float); rb = (np.nan_to_num(np.array(rnd)) * w[:, None]).sum(0) / w.sum()
            row['z'] = (row['media'] - rb.mean()) / (rb.std() + 1e-12); row['azar'] = rb.mean()
        res[pn] = row
    return res
if __name__ == '__main__':
    rng = np.random.default_rng(0)
    for lado in (1, -1):
        rows = []
        for n, v, hd, stop in itertools.product((20, 40, 60, 90, 180), (0, 1.5, 2.0, 3.0), (1, 2, 3, 5), (0, 0.03, 0.05)):
            e = evalua(n, v, hd, stop, lado)
            rows.append(dict(n=n, v=v, h=hd, stop=stop, **{f'{k}_{p}': e[p][k] for p in RA.PER for k in ('n', 'hit', 'media')}))
        T = pd.DataFrame(rows); T.to_csv(f'/tmp/claude-0/lab/coc_{lado}.csv', index=False)
        ok = T[T.n_entreno >= 60].copy(); ok['score'] = ok.media_entreno * np.sqrt(ok.n_entreno)
        best = ok.sort_values('score', ascending=False).head(5)
        print('== COCIENTE', 'SUBE (A↑/B↓)' if lado == 1 else 'BAJA (B↑/A↓)', '| comb.', len(T), '| media>0 entreno', int((ok.media_entreno > 0).sum()), 'de', len(ok),
              '| y >0 en 2022 y 2023:', int(((ok.media_entreno > 0) & (ok.media_2022 > 0) & (ok.media_2023 > 0)).sum()))
        print(best[['n', 'v', 'h', 'stop', 'n_entreno', 'hit_entreno', 'media_entreno', 'n_2022', 'media_2022', 'n_2023', 'media_2023', 'media_2024-25']].round(4).to_string())
        b = best.iloc[0]
        for delay in (0, 1):
            e = evalua(int(b.n), b.v, int(b.h), b.stop, lado, delay, rng, NS=200)
            print(f'   ELEGIDA (n={int(b.n)} v={b.v} dias={int(b.h)} stop={b.stop}) retraso {delay}:',
                  ' | '.join(f"{p}: {e[p]['n']} op, {100*e[p]['hit']:.0f} %, {100*e[p]['media']:+.2f} % (azar {100*e[p].get('azar',0):+.2f}, z {e[p].get('z',0):+.2f})" for p in RA.PER))
        e = evalua(int(b.n), b.v, int(b.h), b.stop, lado)
        print('   por pareja (media % entreno/2022/2023/24-25):')
        for key in PAIRS:
            e = evalua(int(b.n), b.v, int(b.h), b.stop, lado, pares=[key])
            print('    ', key, ' / '.join(f"{100*e[p]['media']:+.2f}({e[p]['n']})" if e[p]['n'] else '—' for p in RA.PER))
