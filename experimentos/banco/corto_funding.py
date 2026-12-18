"""(18/12/2026 21:05) Datos de posicionamiento para los rebotes tras las caídas (prioridad 2 de las 10:40):
¿pierden los cortos que se abren cuando la FINANCIACIÓN de los perpetuos es negativa (muchos cortos apilados -> apretón)?
Interés abierto, liquidaciones y ratio largos/cortos no tienen historial gratis descargable aquí (ver registro); la financiación sí
(Binance 2020-, Deribit BTC/ETH 2019-). Operaciones de corto de mat18.pkl (como corto_capit.py). Rasgo en el día de la decisión:
financiación del día (suma), de 3 días, su z frente a 60 días, y combinada con la caída de 3 días del propio mercado.
Elegido SOLO con 2019-21 (lo quitado pierde en >= 2 de 3 años y la suma sube); medido en 2022 y 2023; control al azar."""
import os, sys, csv, pickle, datetime as dt, numpy as np
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(S, 'lab', 'src'))
import data as datamod
EXT = os.path.join(S, 'lab', 'data', 'externo')
M = pickle.load(open(os.path.join(S, 'mat18.pkl'), 'rb'))
days, R, E, info = M['days'], M['R'], M['E'], M['info']
SD = np.array([i['side'] if not i['short'] else -1 for i in info])
ACT = ['BTC-EUR', 'ETH-EUR', 'SOL-EUR', 'XRP-EUR']
DD = [d.date() if hasattr(d, 'date') else d for d in days]
def fund_daily(a):
    out = {}
    for src in ('deribit', 'binance'):  # binance pisa a deribit donde existen los dos
        p = os.path.join(EXT, f'funding_{src}_{a}.csv')
        if not os.path.exists(p): continue
        dd = {}
        for r in csv.DictReader(open(p)):
            d = dt.date.fromisoformat(r['ts'][:10]); dd[d] = dd.get(d, 0.0) + float(r['rate'])
        if src == 'deribit':  # escala aproximada a la de 3 pagos de 8 h: normalizar por z más abajo; el signo es lo que cuenta
            pass
        out.update({d: (v, src) for d, v in dd.items()})
    return out
F1, F3, FZ, R3 = {}, {}, {}, {}
for a in ACT:
    s = a.split('-')[0].lower(); fd = fund_daily(s)
    f = np.array([fd[d][0] if d in fd else np.nan for d in DD])
    F1[a] = f
    f3 = np.full(len(f), np.nan); f3[2:] = f[2:] + f[1:-1] + f[:-2]; F3[a] = f3
    z = np.full(len(f), np.nan)
    for t in range(60, len(f)):
        w = f[t - 60:t]; w = w[~np.isnan(w)]
        if len(w) > 40 and np.std(w) > 0 and not np.isnan(f3[t]): z[t] = (f3[t] / 3 - w.mean()) / w.std()
    FZ[a] = z
    cl = {x.date(): v[3] for x, v in datamod.load_csv(os.path.join(S, 'loc', s + '_1d.csv')).items()}
    c = np.array([cl.get(d, np.nan) for d in DD]); r3 = np.full(len(c), np.nan); r3[3:] = c[3:] / c[:-3] - 1; R3[a] = r3
T = []
for j in np.where(SD == -1)[0]:
    if info[j]['activo'] not in ACT: continue
    e = np.abs(E[j]) > 0.05; s0 = 1
    while s0 < len(days) - 1:
        if e[s0] and not e[s0 - 1]:
            s1 = s0
            while s1 + 1 < len(days) and e[s1 + 1]: s1 += 1
            T.append((j, s0, float(np.prod(1 + R[j, s0 + 1:s1 + 2]) - 1), DD[s0].year))
            s0 = s1 + 1
        else: s0 += 1
T = np.array(T, dtype=object)
J = T[:, 0].astype(int); T0 = T[:, 1].astype(int); RET = T[:, 2].astype(float); YR = T[:, 3].astype(int)
ACTJ = [info[j]['activo'] for j in J]
def g(D): return np.array([D[a][t] for a, t in zip(ACTJ, T0)])
f1, f3, fz, r3 = g(F1), g(F3), g(FZ), g(R3)
YS = range(2019, 2024); TR, VA = (2019, 2020, 2021), (2022, 2023)
print(len(T), 'operaciones de corto; con financiación:', {y: int(((YR == y) & ~np.isnan(f1)).sum()) for y in YS}, 'de', {y: int((YR == y).sum()) for y in YS})
print('media por operación:', {y: round(RET[YR == y].mean() * 100, 2) for y in YS})
ok = ~np.isnan(f1)
print('media por operación según el signo de la financiación del día (neg / pos):')
for y in YS:
    m = (YR == y) & ok
    print(' ', y, f"neg n{int((m & (f1 < 0)).sum())} {RET[m & (f1 < 0)].mean()*100:+.2f}% | pos n{int((m & (f1 >= 0)).sum())} {RET[m & (f1 >= 0)].mean()*100:+.2f}%")
reglas = []
for u in (0.0, -0.0001, -0.0003): reglas.append((f'f1<{u}', ok & (f1 < u)))
for u in (0.0, -0.0003, -0.0006): reglas.append((f'f3<{u}', ok & (f3 < u)))
for u in (-0.5, -1.0, -1.5, -2.0): reglas.append((f'z<{u}', ~np.isnan(fz) & (fz < u)))
for c in (-0.04, -0.07, -0.10):
    reglas.append((f'r3<{c}&f1<0', ok & (f1 < 0) & (r3 < c)))
    reglas.append((f'r3<{c}&z<-1', ~np.isnan(fz) & (fz < -1) & (r3 < c)))
rng = np.random.default_rng(0)
def pv(q, y):
    m = (YR == y) & ok; n = int((q & m).sum())
    if n == 0: return np.nan
    obs = RET[q & m].mean(); sims = np.array([rng.choice(RET[m], n, replace=False).mean() for _ in range(1000)])
    return (sims <= obs).mean()
print('\nquitar las operaciones que cumplen la regla: n, media de lo quitado, Δ suma (puntos %) por año; * = pasa el entreno 2019-21')
for nm, q in reglas:
    row = {y: (int((q & (YR == y)).sum()), RET[q & (YR == y)].mean() * 100 if (q & (YR == y)).any() else np.nan, -RET[q & (YR == y)].sum() * 100) for y in YS}
    ent = sum(row[y][2] for y in TR) > 0 and sum((row[y][1] < 0) for y in TR if row[y][0] >= 3) >= 2
    print('*' if ent else ' ', f'{nm:14s}', ' '.join(f"{y}: n{row[y][0]:3d} {row[y][1]:+5.1f}% Δ{row[y][2]:+6.0f}" for y in YS),
          f"| p22 {pv(q, 2022):.2f} p23 {pv(q, 2023):.2f}")
