"""(24/12/2026 10:05) ¿El corto de ruptura a la baja (4 h) pierde cuando la caída ya está AGOTADA?
Toros 17–23/12: Ruptura ETH ↓ saltó su stop en el rebote tras -20 % en un mes. Hipótesis general: no abrir el corto si
el precio ya está muy por debajo de su media (de D días) o si ya cayó mucho en los últimos K días. Umbral elegido SOLO con
2018-21; medido en 2022, 2023 (y 2024-25 informativo) frente a la regla sin filtro y frente al azar. Uso: python3 ruptura_agotada.py"""
import sys, numpy as np, pandas as pd, itertools
sys.argv = sys.argv[:1] + ['/home/claude/academia-agentes/data']
import ruptura_agente as ra
n, v, hd, stop = 20, 2.5, 3, 0.05   # regla del agente en vivo (src/ruptura.py, corto)
def evalf(feat_name, thr, keep_below, delay=0, rng=None, NS=0):
    res = {}
    for pn, (y0, y1) in ra.PER.items():
        allr, rnd = [], []
        for a, df in ra.DATA.items():
            yr = df.index.year.values; m = (yr >= y0) & (yr <= y1)
            if m.sum() < 500: continue
            s = ra.signal(df, n, v, -1) & m
            if feat_name:
                f = FEAT[feat_name][a]
                with np.errstate(invalid='ignore'):
                    ok = (f < thr) if keep_below else (f >= thr)
                s = s & ok
            c = df.close.values
            r = ra.trades(c, np.where(s)[0], hd * 6, stop, -1, delay); allr.append(r)
            if NS and len(r):
                pool_ = np.where(m)[0]; k = len(r)
                rnd.append([ra.trades(c, np.sort(rng.choice(pool_, k, replace=False)), hd * 6, stop, -1, delay)[:k].mean() for _ in range(NS)])
        r = np.concatenate(allr) if allr else np.array([])
        row = dict(n=len(r), hit=(r > 0).mean() if len(r) else np.nan, media=r.mean() if len(r) else np.nan, suma=r.sum())
        if NS and rnd:
            w = np.array([len(x) for x in allr if len(x)], float); rb = (np.array(rnd) * w[:, None]).sum(0) / w.sum()
            row['z'] = (row['media'] - rb.mean()) / (rb.std() + 1e-12)
        res[pn] = row
    return res
FEAT = {}
for D in (10, 20, 50):
    FEAT[f'dist_ma{D}'] = {a: (df.close / df.close.rolling(D * 6).mean() - 1).values for a, df in ra.DATA.items()}
for K in (3, 7, 14, 30):
    FEAT[f'ret{K}d'] = {a: (df.close / df.close.shift(K * 6) - 1).values for a, df in ra.DATA.items()}
rng = np.random.default_rng(0)
base = evalf(None, 0, True, rng=rng, NS=200)
fmt = lambda e: ' | '.join(f"{p}: n {e[p]['n']} hit {e[p]['hit']:.2f} media {100*e[p]['media']:+.2f}% suma {100*e[p]['suma']:+.0f}%" + (f" z {e[p]['z']:+.1f}" if 'z' in e[p] else '') for p in e)
print('BASE', fmt(base))
rows = []
for fn in FEAT:
    for keep_below in (False, True):   # False: abrir solo si feat >= thr (no agotada); True: solo si feat < thr
        for thr in (-0.30, -0.25, -0.20, -0.15, -0.12, -0.10, -0.08, -0.06, -0.04, -0.02, 0.0):
            e = evalf(fn, thr, keep_below)
            t = e['entreno']
            if t['n'] < 40: continue
            rows.append((t['media'] * np.sqrt(t['n']), fn, keep_below, thr, e))
rows.sort(key=lambda x: -x[0])
print('base entreno score', base['entreno']['media'] * np.sqrt(base['entreno']['n']))
for sc, fn, kb, thr, e in rows[:12]:
    print(f"{sc:.3f} {fn} {'<' if kb else '>='} {thr}", fmt(e))
sc, fn, kb, thr, e = rows[0]
print('\nELEGIDA (solo 2018-21):', fn, '<' if kb else '>=', thr)
print('  al cierre :', fmt(evalf(fn, thr, kb, 0, rng, 200)))
print('  4 h tarde :', fmt(evalf(fn, thr, kb, 1, rng, 200)))
print('  base 4 h tarde:', fmt(evalf(None, 0, True, 1, rng, 200)))
