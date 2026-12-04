"""¿El estático L/C elegido con 2018–21 es mejor que un parámetro cualquiera de la rejilla?"""
import numpy as np, pandas as pd, sys
sys.path.insert(0, 'experimentos/banco')
from adaptivetrend import GRID
from adaptivetrend_ana import R, P, A, cartera, sh, metricas
for cortos in (True, False):
    rows = []
    for k in GRID:
        g = cartera({a: R[(a, cortos, k)] for a in A}); m = metricas(g)
        expo = pd.DataFrame({a: P[(a, cortos, k)].abs() for a in A}).mean(axis=1)
        dur = []
        for a in A:
            p = P[(a, cortos, k)]['2022':'2023'].values; ch = np.sum(np.diff(p) != 0) + 1e-9
            dur.append((p != 0).sum() / ch * 2 / 4)  # días aprox por operación
        rows.append((k, sh(g['2018':'2021']), m[2022][0], m[2023][0], m[2022][2], m[2023][2], expo['2022':'2023'].mean(), np.mean(dur)))
    df = pd.DataFrame(rows, columns=['k', 'sh_tr', 'r22', 'r23', 'dd22', 'dd23', 'expo', 'dias'])
    df['q'] = df.sh_tr.rank(pct=True)
    print('cortos' if cortos else 'solo alza', 'combos:', len(df), '| ganan 2022 y 2023:', ((df.r22 > 0) & (df.r23 > 0)).sum(),
          '| corr(sharpe entreno, r22)=%.2f r23=%.2f' % (df.sh_tr.corr(df.r22, method='spearman'), df.sh_tr.corr(df.r23, method='spearman')))
    print(' mediana todos: r22 %+.0f%% r23 %+.0f%% dd22 %.0f%% dd23 %.0f%%' % (100*df.r22.median(), 100*df.r23.median(), 100*df.dd22.median(), 100*df.dd23.median()))
    top = df[df.q >= 0.8]
    print(' 20%% mejores del entreno: r22 %+.0f%% r23 %+.0f%% dd22 %.0f%% dd23 %.0f%% expo %.0f%% dias/op %.1f' % (100*top.r22.median(), 100*top.r23.median(), 100*top.dd22.median(), 100*top.dd23.median(), 100*top.expo.median(), top.dias.median()))
    print(df.sort_values('sh_tr', ascending=False).head(6).round(2).to_string(index=False))
