# Pedido de Abril (10/12/2026): ¿los agentes (aprobados o suspendidos) que más ganan en los últimos ~3 meses siguen ganando después?
# mat18.pkl: 708 agentes examinados, 2018-2023, rentabilidad diaria R. Cada inicio de mes: ranking por los 90 días anteriores
# y rentabilidad en los 30 días siguientes de: top 5 / top 20 / todos / peores 20, por lado (alza / corto). Sin parámetros que ajustar.
import pickle, numpy as np, pandas as pd
M = pickle.load(open('mat18.pkl', 'rb')); R = M['R']; days = pd.to_datetime(M['days']); info = M['info']
lado = np.array(['corto' if (i['short'] or i['side'] < 0) else 'alza' for i in info])
cum = np.cumprod(1 + R, axis=1)
def r(i, j): return cum[:, j - 1] / cum[:, i - 1] - 1
rows = []
starts = [k for k, d in enumerate(days) if d.day == 1 and d >= pd.Timestamp('2018-05-01') and k + 30 < len(days)]
for k in starts:
    past, nxt = r(k - 90, k), r(k, k + 30)
    for L in ('alza', 'corto'):
        s = np.flatnonzero(lado == L)
        act = s[np.abs(past[s]) > 1e-6]  # que operaron algo
        if len(act) < 25: continue
        o = act[np.argsort(-past[act])]
        rows.append(dict(fecha=days[k], año=days[k].year, lado=L, n=len(act), todos=nxt[act].mean(), top5=nxt[o[:5]].mean(),
                         top20=nxt[o[:20]].mean(), peor20=nxt[o[-20:]].mean(), lado_pasado=past[act].mean(),
                         rho=pd.Series(past[act]).corr(pd.Series(nxt[act]), method='spearman')))
D = pd.DataFrame(rows)
pd.set_option('display.width', 200)
print('Media de los 30 días siguientes (%), por año y lado:')
print((D.groupby(['lado', 'año'])[['todos', 'top5', 'top20', 'peor20']].mean() * 100).round(2))
print('\nTop20 mejor que la media de su lado (% de meses):')
print(D.assign(g=D.top20 > D.todos).groupby(['lado', 'año']).g.mean().round(2).unstack())
print('\nRelación (Spearman) entre lo ganado en 90 días y en los 30 siguientes, media:')
print(D.groupby(['lado', 'año']).rho.mean().round(2).unstack())
# ¿el LADO que ganó (cortos en conjunto) sigue ganando? (régimen)
C = D[D.lado == 'corto']
print('\nCortos: si en los 90 días anteriores el corto medio ganó > 5 %, ¿qué ganan en los 30 siguientes?')
for cond, nm in ((C.lado_pasado > .05, 'ganaron >5%'), (C.lado_pasado <= .05, 'no')):
    print(nm, len(C[cond]), 'meses; media siguiente %+.2f%%; meses en verde %.0f%%' % (100 * C[cond].todos.mean(), 100 * (C[cond].todos > 0).mean()))
    print('   por año:', (C[cond].groupby('año').todos.mean() * 100).round(1).to_dict())
D.to_csv('racha.csv', index=False)
