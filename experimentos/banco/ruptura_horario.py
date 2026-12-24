"""(24/12/2026 15:05) ¿Las rupturas con volumen de 4 h fallan más según CUÁNDO se dan (sesión del día o fin de semana)?
Hipótesis general: los fines de semana y las horas de Asia hay menos liquidez y las rupturas con volumen serían más falsas;
en horario de EE. UU. (apertura de la bolsa) serían más fiables. Para las dos reglas en vivo (alza 20 velas, 1,5x volumen,
3 días, stop 5 %; corto 20 velas, 2,5x, 3 días, stop 5 %) se prueban familias de filtros sencillas (sin buscar subconjuntos
a medida); se elige SOLO con 2018-21 (media x raíz de n, n >= 40 y que mejore a la base), y se mide en 2022, 2023
(2024-25 informativo) frente a la base y al azar. Uso: python3 ruptura_horario.py"""
import sys, numpy as np, pandas as pd
sys.argv = sys.argv[:1] + ['/home/claude/academia-agentes/data']
import ruptura_agente as ra
REGLAS = {'alza': (20, 1.5, 3, 0.05, 1), 'corto': (20, 2.5, 3, 0.05, -1)}
# la vela de 4 h se cierra en idx+4h; la hora de la señal = hora de cierre (UTC)
def mask_fam(df, fam):
    hc = ((df.index + pd.Timedelta(hours=4)).hour).values
    dw = (df.index + pd.Timedelta(hours=4)).dayofweek.values  # día del cierre
    fin = dw >= 5
    F = {'sin_finde': ~fin, 'solo_finde': fin,
         'eeuu(16,20h)': np.isin(hc, [16, 20]), 'no_eeuu': ~np.isin(hc, [16, 20]),
         'asia(0,4,8h)': np.isin(hc, [0, 4, 8]), 'no_asia': ~np.isin(hc, [0, 4, 8]),
         'europa(8,12,16h)': np.isin(hc, [8, 12, 16]), 'no_europa': ~np.isin(hc, [8, 12, 16]),
         'laborable_eeuu': (~fin) & np.isin(hc, [16, 20]), 'no_finde_ni_noche(0,4h)': (~fin) & ~np.isin(hc, [0, 4])}
    return F[fam]
FAMS = ['sin_finde', 'solo_finde', 'eeuu(16,20h)', 'no_eeuu', 'asia(0,4,8h)', 'no_asia', 'europa(8,12,16h)', 'no_europa', 'laborable_eeuu', 'no_finde_ni_noche(0,4h)']
def evalf(regla, fam, delay=0, rng=None, NS=0):
    n, v, hd, stop, lado = REGLAS[regla]; res = {}
    for pn, (y0, y1) in ra.PER.items():
        allr, rnd = [], []
        for a, df in ra.DATA.items():
            yr = df.index.year.values; m = (yr >= y0) & (yr <= y1)
            if m.sum() < 500: continue
            s = ra.signal(df, n, v, lado) & m
            if fam: s = s & mask_fam(df, fam)
            c = df.close.values
            r = ra.trades(c, np.where(s)[0], hd * 6, stop, lado, delay); allr.append(r)
            if NS and len(r):
                pool_ = np.where(m)[0]; k = len(r)
                rnd.append([ra.trades(c, np.sort(rng.choice(pool_, k, replace=False)), hd * 6, stop, lado, delay)[:k].mean() for _ in range(NS)])
        r = np.concatenate(allr) if allr else np.array([])
        row = dict(n=len(r), hit=(r > 0).mean() if len(r) else np.nan, media=r.mean() if len(r) else np.nan, suma=r.sum())
        if NS and rnd:
            w = np.array([len(x) for x in allr if len(x)], float); rb = (np.array(rnd) * w[:, None]).sum(0) / w.sum()
            row['z'] = (row['media'] - rb.mean()) / (rb.std() + 1e-12)
        res[pn] = row
    return res
fmt = lambda e: ' | '.join(f"{p}: n {e[p]['n']} hit {e[p]['hit']:.2f} media {100*e[p]['media']:+.2f}% suma {100*e[p]['suma']:+.0f}%" + (f" z {e[p]['z']:+.1f}" if 'z' in e[p] else '') for p in e)
rng = np.random.default_rng(0)
for regla in REGLAS:
    print(f'\n===== {regla.upper()} =====')
    base = evalf(regla, None, 0, rng, 200); sb = base['entreno']['media'] * np.sqrt(base['entreno']['n'])
    print(f'BASE (score {sb:.3f})', fmt(base))
    rows = []
    for fam in FAMS:
        e = evalf(regla, fam); t = e['entreno']
        sc = t['media'] * np.sqrt(t['n']) if t['n'] >= 40 else -9
        rows.append((sc, fam, e)); print(f'  {sc:+.3f} {fam:26s}', fmt(e))
    rows.sort(key=lambda x: -x[0])
    sc, fam, e = rows[0]
    if sc <= sb: print('NINGUNA mejora a la base en el entreno'); continue
    print(f'ELEGIDA (solo 2018-21): {fam}')
    print('  al cierre :', fmt(evalf(regla, fam, 0, rng, 200)))
    print('  4 h tarde :', fmt(evalf(regla, fam, 1, rng, 200)))
    print('  base 4 h tarde:', fmt(evalf(regla, None, 1, rng, 200)))
