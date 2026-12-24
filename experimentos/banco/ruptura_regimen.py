"""(24/12/2026 21:05) ¿El corto de ruptura de 4 h gana solo en años bajistas porque el filtro del equipo (media de 50 días
bajando) es demasiado blando? Pista de las 10:05: Ruptura 4h ↓ gana claro en 2022 y pierde en 2023 y 2024-25.
Hipótesis general: exigir un régimen bajista más largo y claro (bajo la media de 100/200, media de 50 bajando 30 días,
caída de 60/90 días, BTC también bajista, la mayoría de las 4 cripto bajistas) quita los cortos de los años de subida.
Base = regla en vivo (20 velas, 2,5x volumen, 3 días, stop 5 %) CON el filtro del equipo (cierre del día anterior bajo su
media de 50 y la media bajando en 10 días). Familias fijas; se elige SOLO con 2018-21 (media x raíz de n, n >= 40 y que
supere a la base); 2022, 2023 validación; 2024-25 informativo. Azar 200 veces (z) y 4 h tarde. Uso: python3 ruptura_regimen.py"""
import sys, numpy as np, pandas as pd
sys.argv = sys.argv[:1] + ['/home/claude/academia-agentes/data']
import ruptura_agente as ra
N, V, HD, STOP, LADO = 20, 2.5, 3, 0.05, -1

def diario(df):
    d = df.close.resample('1D').last().dropna()
    out = pd.DataFrame(index=d.index)
    for k in (50, 100, 200): out[f'ma{k}'] = d.rolling(k).mean()
    out['c'] = d
    out['eq'] = (d < out.ma50) & (out.ma50 < out.ma50.shift(10))          # filtro actual del equipo (bajista)
    out['ma100'] = d < out.ma100; out['ma200'] = d < out.ma200
    out['pend30'] = out.ma50 < out.ma50.shift(30)
    out['r60'] = d / d.shift(60) - 1 < 0; out['r90'] = d / d.shift(90) - 1 < 0
    out['r60_10'] = d / d.shift(60) - 1 < -0.10
    out['ma50_200'] = out.ma50 < out.ma200
    return out.shift(1)  # dato del día anterior (sin mirar el futuro)
D1 = {a: diario(df) for a, df in ra.DATA.items()}
mayoria = sum(D1[a]['eq'].astype(float).reindex(D1['btc'].index).fillna(0) for a in D1) >= 3
FAMS = ['ma100', 'ma200', 'pend30', 'r60', 'r90', 'r60_10', 'ma50_200', 'btc_eq', 'mayoria3']
def mask(a, df, fam):
    dd = df.index.normalize()
    m = D1[a]['eq'].reindex(dd).fillna(False).values.astype(bool)
    if fam is None: return m
    if fam == 'btc_eq': g = D1['btc']['eq']
    elif fam == 'mayoria3': g = mayoria
    else: g = D1[a][fam]
    return m & g.reindex(dd).fillna(False).values.astype(bool)
def evalf(fam, delay=0, rng=None, NS=0, sin_filtro=False):
    res = {}
    for pn, (y0, y1) in ra.PER.items():
        allr, rnd = [], []
        for a, df in ra.DATA.items():
            yr = df.index.year.values; m = (yr >= y0) & (yr <= y1)
            if m.sum() < 500: continue
            s = ra.signal(df, N, V, LADO) & m
            if not sin_filtro: s = s & mask(a, df, fam)
            c = df.close.values
            r = ra.trades(c, np.where(s)[0], HD * 6, STOP, LADO, delay); allr.append(r)
            if NS and len(r):
                pool_ = np.where(m)[0]; k = len(r)
                rnd.append([ra.trades(c, np.sort(rng.choice(pool_, k, replace=False)), HD * 6, STOP, LADO, delay)[:k].mean() for _ in range(NS)])
        r = np.concatenate(allr) if allr else np.array([])
        row = dict(n=len(r), hit=(r > 0).mean() if len(r) else np.nan, media=r.mean() if len(r) else np.nan, suma=r.sum())
        if NS and rnd:
            w = np.array([len(x) for x in allr if len(x)], float); rb = (np.array(rnd) * w[:, None]).sum(0) / w.sum()
            row['z'] = (row['media'] - rb.mean()) / (rb.std() + 1e-12)
        res[pn] = row
    return res
fmt = lambda e: ' | '.join(f"{p}: n {e[p]['n']} hit {e[p]['hit']:.2f} media {100*e[p]['media']:+.2f}% suma {100*e[p]['suma']:+.0f}%" + (f" z {e[p]['z']:+.1f}" if 'z' in e[p] else '') for p in e)
rng = np.random.default_rng(0)
print('SIN FILTRO      ', fmt(evalf(None, 0, rng, 200, sin_filtro=True)))
base = evalf(None, 0, rng, 200); sb = base['entreno']['media'] * np.sqrt(base['entreno']['n'])
print(f'BASE equipo (score {sb:.3f})', fmt(base))
rows = []
for fam in FAMS:
    e = evalf(fam); t = e['entreno']; sc = t['media'] * np.sqrt(t['n']) if t['n'] >= 40 else -9
    rows.append((sc, fam)); print(f'  {sc:+.3f} {fam:10s}', fmt(e))
rows.sort(key=lambda x: -x[0]); sc, fam = rows[0]
if sc <= sb: print('NINGUNA mejora a la base en el entreno')
else:
    print('ELEGIDA (solo 2018-21):', fam)
    print('  al cierre:', fmt(evalf(fam, 0, rng, 200)))
    print('  4 h tarde:', fmt(evalf(fam, 1, rng, 200)))
print('base 4 h tarde:', fmt(evalf(None, 1, rng, 200)))
