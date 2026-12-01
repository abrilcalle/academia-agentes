"""Fase 4b(1), 2ª parte: el modelo de árboles de la fase 1 (mapa_modelo.py) con y sin las señales externas
(miedo/codicia desde 2018; financiación de futuros desde 2020, que los árboles aceptan como hueco antes).
Mismo entreno (2018-03 -> 2021-12 con hueco de 5 días), medido en 2022 y 2023 por separado; par a par.
Control: las señales externas desplazadas 1 año (misma forma, sin relación con el precio de ese día).
Uso: python3 ext_modelo.py <carpeta data> <carpeta data/externo>
"""
import sys, numpy as np, pandas as pd
import ext_prev as E
M = E.M
from sklearn.ensemble import HistGradientBoostingClassifier

def ext_feats(a, shift=0):
    X = pd.DataFrame(index=M.idx)
    g = E.FNG
    X['fng'] = g; X['fng_d3'] = g - g.shift(3); X['fng_z30'] = E.zs(g, 30)
    fa = E.daily_funding(a)
    for name, f in (('fa', fa), ('fm', E.FB)):
        if f is None:
            continue
        X[name] = f; X[f'{name}_z30'] = E.zs(f, 30); X[f'{name}_d3'] = f.rolling(3).mean() - f.rolling(3).mean().shift(3)
    if shift:
        X = X.shift(shift)
    return X

rows = []
for a in M.ACT:
    S = M.signals(a)
    X0 = pd.DataFrame(S).astype(float)
    c = M.px[a]['close'].reindex(M.idx); r = c.pct_change()
    for n in [1, 3, 7, 14, 28]:
        X0[f'r{n}'] = c.pct_change(n) / (r.rolling(20).std() * np.sqrt(n))
    variants = {'base': X0, 'ext': pd.concat([X0, ext_feats(a)], axis=1),
                'ext_azar': pd.concat([X0, ext_feats(a, shift=365)], axis=1)}
    for h in [1, 2, 3, 4]:
        f = M.fwd(a, h)
        yL = (f - M.COST > 0).astype(int); yC = (-f - M.COST - M.SHORT_INT * h > 0).astype(int)
        ok = f.notna() & X0.notna().all(axis=1)
        tr = ok & (M.idx >= '2018-03-01') & (M.idx <= pd.Timestamp('2021-12-31') - pd.Timedelta(days=5))
        if tr.sum() < 300:
            continue
        for vn, X in variants.items():
            mk = lambda: HistGradientBoostingClassifier(max_depth=3, max_iter=150, learning_rate=0.05, min_samples_leaf=40, random_state=0)
            mL = mk().fit(X[tr], yL[tr]); mC = mk().fit(X[tr], yC[tr])
            for y in ['2022', '2023']:
                te = ok & (M.idx.year == int(y))
                pL = mL.predict_proba(X[te])[:, 1]; pC = mC.predict_proba(X[te])[:, 1]
                ft = f[te].values
                for th in [0.5, 0.55, 0.6]:
                    for side, p, net in [('L', pL, ft - M.COST), ('C', pC, -ft - M.COST - M.SHORT_INT * h)]:
                        pos = np.flatnonzero(p > th); keep = []; nxt = -1
                        for q in pos:
                            if q >= nxt: keep.append(q); nxt = q + h
                        x = net[keep]
                        rows.append(dict(var=vn, act=a, h=h, año=y, umbral=th, lado=side, n=len(x),
                                         acierto=(x > 0).mean() if len(x) else np.nan,
                                         media=x.mean() if len(x) else np.nan))
R = pd.DataFrame(rows)
R.to_csv('ext_modelo.csv', index=False)
W = R.pivot_table(index=['var', 'act', 'h', 'umbral', 'lado'], columns='año', values=['n', 'acierto', 'media'])
W.columns = [f'{a}_{b}' for a, b in W.columns]; W = W.reset_index()
W['pasa'] = (W.n_2022 >= 8) & (W.n_2023 >= 8) & (W.acierto_2022 > .5) & (W.acierto_2023 > .5) & (W.media_2022 > 0) & (W.media_2023 > 0)
pd.set_option('display.width', 220)
print('pasan (acierto >50 % y ganan en 2022 y 2023, de', len(W) // 3, 'por variante):')
print(W.groupby('var').pasa.sum())
V = W[(W.n_2022 >= 8) & (W.n_2023 >= 8)]
print(V.groupby(['var', 'umbral', 'lado'])[['acierto_2022', 'acierto_2023', 'media_2022', 'media_2023']].median().round(4).to_string())
# par a par ext vs base
k = ['act', 'h', 'umbral', 'lado']
P = W[W['var'] == 'ext'].merge(W[W['var'] == 'base'], on=k, suffixes=('', '_b'))
for y in ['2022', '2023']:
    m = (P[f'n_{y}'] >= 8) & (P[f'n_{y}_b'] >= 8)
    d = (P[f'media_{y}'] - P[f'media_{y}_b'])[m]
    print(y, 'ext mejor', int((d > 0).sum()), 'peor', int((d < 0).sum()), 'mediana dif', round(d.median(), 4))
print(W[W.pasa & (W['var'] == 'ext')].round(3).to_string())
