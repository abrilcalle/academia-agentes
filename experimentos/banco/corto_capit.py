"""(17/12/2026 15:05) ¿Vender en corto justo después de una caída general fuerte («capitulación») pierde? Prueba en TODOS los cortos.
Idea abierta el 16/12 21:05: en la ruptura 4 h corto, no vender si los otros mercados ya cayeron > 7-8 % en 24 h mejoraba 2023 y 2024-25.
Los cortos de tendencia (Xavi, Saúl 2, Tomás 2…) pierden en los rebotes de 2019 y 2023, que es lo que impide darles más dinero.
Operaciones de cada agente de corto en la matriz mat18.pkl (2018-23; tramos seguidos con exposición). Rasgo en el día de la
decisión (t-1, lo que ve el equipo): rendimiento de 1 y 3 días del propio mercado, de los otros 3 y de los 4 (media).
Umbral elegido SOLO con 2018-21 (que las operaciones quitadas pierdan de media y que la suma total suba); medido en 2022 y 2023.
Control: quitar al azar el mismo número de operaciones de cada año (1000 veces)."""
import os, sys, pickle, numpy as np
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(S, 'lab', 'src'))
import data as datamod
M = pickle.load(open(os.path.join(S, 'mat18.pkl'), 'rb'))
days, R, E, info = M['days'], M['R'], M['E'], M['info']
SD = np.array([i['side'] if not i['short'] else -1 for i in info])
ACT = ['BTC-EUR', 'ETH-EUR', 'SOL-EUR', 'XRP-EUR']
CL = {}
for a in ACT:
    dd_ = {d.date(): v[3] for d, v in datamod.load_csv(os.path.join(S, 'loc', a.split('-')[0].lower() + '_1d.csv')).items()}
    CL[a] = np.array([dd_.get(d, np.nan) for d in days], float)
def ret(a, k):
    c = CL[a]; r = np.full(len(c), np.nan); r[k:] = c[k:] / c[:-k] - 1; return r
RT = {(a, k): ret(a, k) for a in ACT for k in (1, 3)}
def feat(act, k, modo):
    if modo == 'propio': return RT[(act, k)]
    xs = [RT[(a, k)] for a in ACT if (modo == 'todos' or a != act)]
    return np.nanmean(np.vstack(xs), axis=0)
# operaciones
T = []  # (j, t0 entrada (día con R de la operación), ret, año)
for j in np.where(SD == -1)[0]:
    if info[j]['activo'] not in ACT: continue
    e = np.abs(E[j]) > 0.05; s0 = 1
    while s0 < len(days) - 1:
        if e[s0] and not e[s0 - 1]:  # decisión al cierre de s0; la operación gana R desde s0+1
            s1 = s0
            while s1 + 1 < len(days) and e[s1 + 1]: s1 += 1
            T.append((j, s0, float(np.prod(1 + R[j, s0 + 1:s1 + 2]) - 1), days[s0].year))
            s0 = s1 + 1
        else: s0 += 1
T = np.array(T, dtype=object)
J = T[:, 0].astype(int); T0 = T[:, 1].astype(int); RET = T[:, 2].astype(float); YR = T[:, 3].astype(int)
print(len(T), 'operaciones de', len(set(J)), 'cortos;', {y: int((YR == y).sum()) for y in range(2018, 2024)})
print('media por operación por año:', {y: round(RET[YR == y].mean() * 100, 2) for y in range(2018, 2024)})
rng = np.random.default_rng(0)
TR, VA = (2018, 2019, 2020, 2021), (2022, 2023)
res = []
for modo in ('propio', 'otros', 'todos'):
    for k in (1, 3):
        F = np.array([feat(info[j]['activo'], k, modo)[t] for j, t in zip(J, T0)])  # día de la decisión: cierre t-2 -> t-1? ver nota
        for u in (-0.04, -0.05, -0.06, -0.075, -0.09, -0.11, -0.13):
            if k == 3: u = u * 1.6
            q = F < u  # quitar
            row = dict(modo=modo, k=k, u=u)
            for y in range(2018, 2024):
                m = YR == y
                row[y] = (int((q & m).sum()), RET[q & m].mean() * 100 if (q & m).any() else np.nan, -RET[q & m].sum() * 100)
            res.append(row)
def pv(q, y):
    m = YR == y; n = int((q & m).sum())
    if n == 0: return np.nan
    obs = RET[q & m].mean(); pool_ = RET[m]
    sims = np.array([rng.choice(pool_, n, replace=False).mean() for _ in range(1000)])
    return (sims <= obs).mean()  # prob. de que al azar lo quitado sea tan malo o peor
sel = [r for r in res if all(r[y][0] >= 3 for y in TR) and np.nansum([r[y][2] for y in TR]) > 0 and sum(r[y][1] < 0 for y in TR if r[y][0]) >= 3]
print('\nelegidas con 2018-21 (quitadas pierden en >= 3 de 4 años y sube la suma):', len(sel), 'de', len(res))
for r in sorted(res, key=lambda r: -np.nansum([r[y][2] for y in TR])):
    tag = '*' if r in sel else ' '
    print(tag, f"{r['modo']:6s} k{r['k']} u{r['u']*100:+.1f}% | " + ' '.join(f"{y}: n{r[y][0]:3d} {r[y][1]:+5.1f}% Δ{r[y][2]:+6.0f}" for y in range(2018, 2024)))
print('\np-valores (azar) de las elegidas en 2022 / 2023:')
for r in sel:
    F = np.array([feat(info[j]['activo'], r['k'], r['modo'])[t] for j, t in zip(J, T0)])
    q = F < r['u']
    print(f"{r['modo']:6s} k{r['k']} u{r['u']*100:+.1f}%  p2022 {pv(q, 2022):.2f}  p2023 {pv(q, 2023):.2f}")
