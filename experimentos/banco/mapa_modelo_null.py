"""Complemento de la fase 1: ¿un modelo que junta todas las señales del mapa acierta la dirección?
Entrena con 2018-21 (con hueco de 5 días al final), mide en 2022 y 2023 por separado.
Opera solo cuando la probabilidad prevista de ganar (tras comisiones) supera un umbral; alza o corto.
Uso: python3 mapa_modelo.py <carpeta data>
"""
import sys, numpy as np, pandas as pd
sys.argv = sys.argv[:2]
import mapa_prev as M
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier

import os
SH=int(os.environ.get('SHIFT','0'))
rows = []
for a in M.ACT:
    S = M.signals(a)
    X = pd.DataFrame(S).astype(float)
    c = M.px[a]['close'].reindex(M.idx); r = c.pct_change()
    for n in [1, 3, 7, 14, 28]:
        X[f'r{n}'] = c.pct_change(n) / (r.rolling(20).std() * np.sqrt(n))
    for h in [1, 2, 3, 4]:
        f = M.fwd(a, h)
        yL = (f - M.COST > 0).astype(int); yC = (-f - M.COST - M.SHORT_INT * h > 0).astype(int)
        ok = f.notna() & X.notna().all(axis=1)
        tr = ok & (M.idx >= '2018-03-01') & (M.idx <= pd.Timestamp('2021-12-31') - pd.Timedelta(days=5))
        if tr.sum() < 300:
            continue
        for mname, mk in [('logit', lambda: LogisticRegression(C=0.1, max_iter=2000)),
                          ('gbm', lambda: HistGradientBoostingClassifier(max_depth=3, max_iter=150, learning_rate=0.05, min_samples_leaf=40))]:
            Xt = X[tr]
            if SH:
                rng = np.random.default_rng(SH*100+h); k = int(rng.integers(200, len(Xt)-200))
                Xt = pd.DataFrame(np.roll(Xt.values, k, axis=0), columns=Xt.columns, index=Xt.index)
            mL = mk().fit(Xt, yL[tr]); mC = mk().fit(Xt, yC[tr])
            for y in ['2022', '2023']:
                te = ok & (M.idx.year == int(y))
                pL = mL.predict_proba(X[te])[:, 1]; pC = mC.predict_proba(X[te])[:, 1]
                ft = f[te].values
                for th in [0.5, 0.55, 0.6]:
                    for side, p, net in [('L', pL, ft - M.COST), ('C', pC, -ft - M.COST - M.SHORT_INT * h)]:
                        sel = p > th
                        # sin solapar
                        pos = np.flatnonzero(sel); keep = []; nxt = -1
                        for q in pos:
                            if q >= nxt: keep.append(q); nxt = q + h
                        x = net[keep]
                        rows.append(dict(act=a, h=h, modelo=mname, año=y, umbral=th, lado=side, n=len(x),
                                         acierto=(x > 0).mean() if len(x) else np.nan,
                                         media=x.mean() if len(x) else np.nan,
                                         base_acierto=(net > 0).mean()))
R = pd.DataFrame(rows)
R.to_csv(f'mapa_modelo_{SH}.csv', index=False)
pd.set_option('display.width', 200); pd.set_option('display.max_rows', 400)
W = R.pivot_table(index=['act', 'h', 'modelo', 'umbral', 'lado'], columns='año', values=['n', 'acierto', 'media'])
W.columns = [f'{a}_{b}' for a, b in W.columns]
W = W.reset_index()
good = W[(W.n_2022 >= 8) & (W.n_2023 >= 8) & (W.acierto_2022 > .5) & (W.acierto_2023 > .5) & (W.media_2022 > 0) & (W.media_2023 > 0)]
print('combinaciones', len(W), '· aciertan >50 % y ganan en 2022 y 2023:', len(good))
print(good.round(3).to_string())
print('\nResumen por modelo/umbral (mediana acierto 2022 / 2023, solo con n>=8):')
V = W[(W.n_2022 >= 8) & (W.n_2023 >= 8)]
print(V.groupby(['modelo', 'umbral', 'lado'])[['acierto_2022', 'acierto_2023', 'media_2022', 'media_2023']].median().round(3))
