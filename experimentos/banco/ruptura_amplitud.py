"""(16/12/2026 21:05) ¿Una ruptura vale más si OTROS mercados rompen a la vez (amplitud de las rupturas)?
Idea: una ruptura con volumen en un solo mercado puede ser ruido de ese mercado; si BTC, ETH, SOL y XRP rompen juntos
es un movimiento de todo el cripto (flujo de dinero general) y debería seguir más. Nunca probado: el 25/11 se probó la
amplitud de las TENDENCIAS de 50 días como puerta del equipo y el 14/12 un corto «en cesta»; nunca la coincidencia de rupturas.
Rasgos en la vela de la señal (sin mirar el futuro), contando los OTROS 3 mercados:
  sigK  = cuántos tuvieron una señal de la misma regla (con volumen) en las últimas K velas (K = 1, 3, 6, 12)
  rotK  = cuántos están ahora por encima (alza) / por debajo (corto) de su propio máximo / mínimo de n velas, sin pedir volumen
  co1d  = rendimiento medio de los otros 3 en las últimas 24 h, en el sentido de la operación
Mismo método que ruptura_filtro.py / ruptura_compresion.py: umbral elegido SOLO con 2018-21, medido en 2022, 2023, 2024-25,
con permutaciones dentro de cada año."""
import sys, itertools, numpy as np, pandas as pd
sys.path.insert(0, '.')
from ruptura_filtro import load, REGLAS, PER, COST, SIH
AS = ('btc', 'eth', 'xrp', 'sol')
def señales(df, R):
    h, l, c, vol = (df[k].values for k in ('high', 'low', 'close', 'volume'))
    n, lado = R['n'], R['lado']
    hh = pd.Series(h).rolling(n).max().shift(1).values; ll = pd.Series(l).rolling(n).min().shift(1).values
    vm = pd.Series(vol).rolling(n).mean().shift(1).values
    with np.errstate(invalid='ignore', divide='ignore'):
        roto = (c > hh) if lado == 1 else (c < ll)
        sig = roto & (vol / vm > R['v'])
    return pd.Series(sig, df.index), pd.Series(roto, df.index)
def operaciones(df, sig, R, bpd):
    c = df.close.values; lado = R['lado']
    hb, stop, N = int(R['dias'] * bpd), R['stop'], len(c)
    out, busy = [], -1
    for i in np.where(sig.values)[0]:
        if i <= busy or i + 1 >= N: continue
        p0 = c[i]; k = min(i + hb, N - 1)
        if stop:
            hit = np.where(lado * (c[i + 1:k + 1] / p0 - 1) <= -stop)[0]
            if len(hit): k = i + 1 + hit[0]
        out.append((df.index[i], lado * (c[k] / p0 - 1) - COST - (SIH * 24 / bpd * (k - i) if lado == -1 else 0))); busy = k
    return pd.DataFrame(out, columns=['ts', 'r'])
if __name__ == '__main__':
    rng = np.random.default_rng(3)
    for nombre, R in REGLAS.items():
        bpd = 6 if R['tf'] == '4h' else 24
        dfs = {a: load(a, R['tf']) for a in AS}
        S = {a: señales(dfs[a], R) for a in AS}
        idx = dfs['btc'].index
        for a in AS: idx = idx.union(dfs[a].index)
        sigM = pd.DataFrame({a: S[a][0].reindex(idx).fillna(False).astype(float) for a in AS})
        rotM = pd.DataFrame({a: S[a][1].reindex(idx).fillna(False).astype(float) for a in AS})
        retM = pd.DataFrame({a: R['lado'] * dfs[a].close.reindex(idx).ffill().pct_change(bpd, fill_method=None) for a in AS})
        Ts = []
        for a in AS:
            T = operaciones(dfs[a], S[a][0], R, bpd); otros = [b for b in AS if b != a]
            for K in (1, 3, 6, 12):
                T[f'sig{K}'] = sigM[otros].rolling(K, min_periods=1).max().sum(axis=1).reindex(T.ts).values
            T['rot'] = rotM[otros].sum(axis=1).reindex(T.ts).values
            T['co1d'] = retM[otros].mean(axis=1).reindex(T.ts).values
            T['a'] = a; Ts.append(T)
        T = pd.concat(Ts, ignore_index=True); T['y'] = T.ts.dt.year
        def per(p): y0, y1 = PER[p]; return T[(T.y >= y0) & (T.y <= y1)]
        print(f'\n===== {nombre}: base ' + ' | '.join(f'{p} {len(per(p))} op {100*per(p).r.mean():+.2f} %' for p in PER), flush=True)
        for f in ('sig1', 'sig3', 'sig6', 'sig12', 'rot', 'co1d'):
            tr = per('entreno').dropna(subset=[f])
            best = None
            cands = [(t, d) for t in (1, 2, 3) for d in ('alto',)] + [(0, 'bajo')] if f != 'co1d' else \
                    [(tr[f].quantile(q), d) for q in (0.33, 0.5, 0.67) for d in ('alto', 'bajo')]
            for th, d in cands:
                keep = tr[f] >= th if d == 'alto' else tr[f] <= th
                if keep.sum() < 20: continue
                sc = tr.r[keep].mean() * np.sqrt(keep.sum())
                if best is None or sc > best[0]: best = (sc, th, d)
            if best is None: print(f'  {f}: sin casos'); continue
            _, th, d = best
            out, gains = [], []
            for p in ('entreno', '2022', '2023', '2024-25'):
                P = per(p).dropna(subset=[f]); k = P[f] >= th if d == 'alto' else P[f] <= th
                out.append(f"{p}: {int(k.sum())}/{len(P)} op {100*P.r[k].mean():+.2f} (resto {100*P.r[~k].mean():+.2f})")
                if p in ('2022', '2023', '2024-25') and 0 < k.sum() < len(P):
                    obs = P.r[k].mean() - P.r.mean()
                    null = [P.r.values[rng.permutation(k.values)].mean() - P.r.mean() for _ in range(1000)]
                    gains.append(f"{p} {100*obs:+.2f} (p {(np.array(null) >= obs).mean():.2f})")
            print(f'  {f:5s} {d} {th:.3g} -> ' + ' | '.join(out) + ' || mejora: ' + ', '.join(gains), flush=True)
