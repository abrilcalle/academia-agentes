"""Análisis de adaptivetrend.py: estático (parámetros de 2018–21) frente a re-elección mensual (walk-forward)."""
import numpy as np, pandas as pd, itertools, sys
sys.path.insert(0, 'experimentos/banco')
from adaptivetrend import GRID, COST
R, P = pd.read_pickle('/home/claude/lab/at_series.pkl')
A = ['btc', 'eth', 'xrp', 'sol']
ANU = np.sqrt(4 * 365)
def sh(x): s = x.std(); return 0 if s == 0 or np.isnan(s) else x.mean() / s * ANU
def metricas(g):  # g: serie 6 h del total
    out = {}
    for y in range(2018, 2024):
        x = g[str(y)]
        eq = (1 + x).cumprod(); dd = (1 - eq / eq.cummax()).max()
        w = (1 + x).resample('W-SUN').prod() - 1
        out[y] = (eq.iloc[-1] - 1, (w > 0).mean(), dd)
    return out
def cartera(series):  # dict activo -> serie; media de los disponibles
    df = pd.DataFrame(series)
    disp = pd.DataFrame({a: R[(a, 'bh')].reindex(df.index).notna() for a in series})
    return (df.fillna(0) * disp).sum(axis=1) / disp.sum(axis=1).clip(lower=1)
def wf(cortos, M, s, aleatorio=None, solo=None):
    rng = np.random.default_rng(aleatorio) if aleatorio is not None else None
    res = {}
    for a in A:
        RR = pd.DataFrame({k: R[(a, cortos, k)] for k in GRID})
        PP = pd.DataFrame({k: P[(a, cortos, k)] for k in GRID})
        per = RR.index.to_period('M'); meses = per.unique()
        out = pd.Series(0.0, index=RR.index); prevpos = 0.0
        for i, m in enumerate(meses):
            idx = per == m
            if i < M: continue
            hist = RR[(per >= meses[i - M]) & (per < m)]
            if rng is not None:
                k = GRID[rng.integers(len(GRID))]; ok = True
            else:
                sc = hist.mean() / hist.std().replace(0, np.nan) * ANU
                k = sc.idxmax() if sc.notna().any() else None
                ok = k is not None and sc[k] >= s
            if not ok:
                out[idx] = 0.0
                if prevpos: out.iloc[np.where(idx)[0][0]] -= COST * abs(prevpos)
                prevpos = 0.0; continue
            x = RR.loc[idx, k].copy()
            # cambio de parámetros: pagar la diferencia de posición al empezar el mes
            p0 = PP.loc[hist.index[-1], k] if len(hist) else 0
            x.iloc[0] -= COST * abs(p0 - prevpos)
            out[idx] = x.values; prevpos = PP.loc[idx, k].iloc[-1]
        res[a] = out
    return cartera(res)
def estatico(cortos):
    best = None
    for k in GRID:
        g = cartera({a: R[(a, cortos, k)] for a in A})
        tr = g['2018':'2021']; v = sh(tr)
        if best is None or v > best[0]: best = (v, k, g)
    return best
def show(nombre, g):
    m = metricas(g)
    tr = np.prod([1 + m[y][0] for y in range(2019, 2022)]) ** (1 / 3) - 1
    s = ' | '.join(f"{y}: {m[y][0]*100:+5.0f}% {m[y][1]*100:3.0f}%s dd{m[y][2]*100:3.0f}" for y in range(2018, 2024))
    cum = sum(1 for y in range(2018, 2024) if m[y][0] > .10 and m[y][1] > .5 and m[y][2] < .25)
    print(f"{nombre:28s} entreno19-21 {tr*100:+5.0f}%/año | {s} | cumple {cum}/6", flush=True)
    return m
if __name__ == '__main__':
    show('comprar y mantener (4)', cartera({a: R[(a, 'bh')] for a in A}))
    for cortos in (True, False):
        v, k, g = estatico(cortos); show(f'estatico {"L/C" if cortos else "L"} {k}', g)
    for cortos in (True, False):
        for M in (1, 3, 6, 12):
            for s in (0.0, 1.0, 1.3, 2.0):
                show(f'WF {"L/C" if cortos else "L"} M{M} s{s}', wf(cortos, M, s))
        for M in (1, 3, 6, 12):
            gs = [wf(cortos, M, 0.0, aleatorio=sd) for sd in range(5)]
            show(f'AZAR {"L/C" if cortos else "L"} M{M} (media 5)', sum(gs) / len(gs))
