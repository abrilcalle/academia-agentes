"""(01/01/2027 10:05) ¿Cuánto pierde la vigía de desplomes si mira el mercado con los huecos reales de GitHub (≈ 7 h)?
Miradas a horas irregulares con huecos sacados de las ejecuciones programadas reales de datos-externos (10/12–01/01),
frente a cada hora. Regla de src/vigia.py: caída > 15 % en 24 h (última vela cerrada), cierre de ayer bajo la media 50,
comprar en la mirada, vender en la primera mirada ≥ 24 h después. 14 mercados. 2018–2025 (2026 no se usa)."""
import sys, datetime as dt, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/academia-agentes/experimentos/banco')
from vigia_ops import carga, COST
t = sorted(dt.datetime.fromisoformat(x.strip().replace('Z', '')) for x in open('/home/claude/b/runs.txt') if x.strip())
GAPS = np.array([(b - a).total_seconds() / 3600 for a, b in zip(t, t[1:])])
DATA = carga(); M = list(DATA)
def sim(gap_fn, seed, T=0.15, hold=24):
    rng = np.random.default_rng(seed); out = []
    start = pd.Timestamp('2018-03-01'); end = pd.Timestamp('2026-01-01')
    # horas de mirada comunes a todos los mercados (una sola tarea)
    hs = []; h = start + pd.Timedelta(minutes=int(rng.integers(0, 60)))
    while h < end:
        hs.append(h); h += pd.Timedelta(hours=float(gap_fn(rng)))
    hs = pd.DatetimeIndex(hs)
    for a in M:
        df = DATA[a]; c = df.close; b50 = df.bajo50
        idx = df.index
        # última vela cerrada en cada mirada: vela que empieza en floor(h)-1h
        last = hs.floor('1h') - pd.Timedelta(hours=1)
        ok = last.isin(idx) & (last - pd.Timedelta(hours=24)).isin(idx)
        hh = hs[ok]; ll = last[ok]
        cn = c.reindex(ll).values; cp = c.reindex(ll - pd.Timedelta(hours=24)).values; bj = b50.reindex(ll).values
        sig = (cn / cp - 1 < -T) & (bj == True)
        busy = pd.Timestamp('1900-01-01')
        for k in np.where(sig)[0]:
            if hh[k] <= busy: continue
            ex = np.searchsorted(hh.values, (hh[k] + pd.Timedelta(hours=hold)).to_datetime64())
            if ex >= len(hh): continue
            r = cn[ex] / cn[k] - 1 - COST
            out.append((a, hh[k], r)); busy = hh[ex]
    o = pd.DataFrame(out, columns=['m', 't', 'r']); return o
def resumen(o):
    y = o.t.dt.year; q = {'18-21': y <= 2021, '22': y == 2022, '23': y == 2023, '24-25': y >= 2024}
    return {p: (int(m.sum()), o[m].r.mean() * 100, o[m].r.sum() * 100 * 0.05) for p, m in q.items()}
for nom, fn, n in (('cada hora', lambda r: 1.0, 1), ('cada 2 h', lambda r: 2.0, 3), ('huecos reales GitHub (≈7 h)', lambda r: r.choice(GAPS), 20),
                   ('cada 4 h', lambda r: 4.0, 4), ('cada 6 h', lambda r: 6.0, 6)):
    rs = [resumen(sim(fn, s)) for s in range(n)]
    print(f'{nom:30s}', ' | '.join(f"{p} {np.mean([x[p][0] for x in rs]):5.0f} op {np.mean([x[p][1] for x in rs]):+5.2f}%/op cartera(5%) {np.mean([x[p][2] for x in rs]):+5.1f} pts (peor {min(x[p][2] for x in rs):+.1f})" for p in rs[0]), flush=True)
