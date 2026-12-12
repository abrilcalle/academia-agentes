"""(12/12/2026 10:05) Parte 2: las reglas elegidas en 2018-21 por ruptura_agente.py (alza n20 v1.5 h3 stop5 %; corto n20 v2.5
h3 stop5 %) con el FILTRO DE TENDENCIA de los equipos (media 50 d que sube/baja en 10 d, del día anterior: alza solo con +1,
corto solo con -1) y las dos juntas como un agente de dos lados. z frente a entradas al azar del mismo año (y mismo filtro)."""
import sys, numpy as np, pandas as pd
sys.argv = sys.argv[:2]
import ruptura_agente as RA
D = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/academia-agentes/data'
def trend(a):
    d = pd.read_csv(f'{D}/{a}_eur_1d.csv', parse_dates=['ts']).set_index('ts')['close']
    u = RA.usdc.reindex(d.index).ffill().bfill(); d = d / u
    ma = d.rolling(50).mean(); t = np.where(d > ma, 1, -1); t = np.where((ma - ma.shift(10)) * t <= 0, 0, t)
    return pd.Series(t, index=d.index).shift(1)  # tendencia conocida al empezar el día
TR = {a: trend(a) for a in RA.DATA}
REG = {1: (20, 1.5, 3, 0.05), -1: (20, 2.5, 3, 0.05)}
rng = np.random.default_rng(1)
def run(lados, gate, delay=0, NS=300):
    out = {}
    for pn, (y0, y1) in RA.PER.items():
        rs, rnd, w = [], [], []
        for a, df in RA.DATA.items():
            yr = df.index.year.values; m = (yr >= y0) & (yr <= y1)
            if m.sum() < 500: continue
            tr = TR[a].reindex(df.index.normalize()).values
            for lado in lados:
                n, v, hd, stop = REG[lado]
                mm = m & ((tr == lado) if gate else True)
                s = RA.signal(df, n, v, lado) & mm
                r = RA.trades(df.close.values, np.where(s)[0], hd * 6, stop, lado, delay)
                if not len(r): continue
                rs.append(r); w.append(len(r)); pool_ = np.where(mm)[0]
                rnd.append([RA.trades(df.close.values, np.sort(rng.choice(pool_, len(r), replace=False)), hd * 6, stop, lado, delay)[:len(r)].mean() for _ in range(NS)])
        r = np.concatenate(rs); w = np.array(w, float); rb = (np.array(rnd) * w[:, None]).sum(0) / w.sum()
        out[pn] = f"{len(r)} op, acierto {100*(r>0).mean():.0f} %, media {100*r.mean():+.2f} % (azar {100*rb.mean():+.2f}, z {(r.mean()-rb.mean())/(rb.std()+1e-12):+.2f}), suma {100*r.sum():+.0f} %"
    return out
for lados, nom in (((1,), 'ALZA'), ((-1,), 'CORTO'), ((1, -1), 'DOS LADOS')):
    for gate in (False, True):
        for delay in (0, 1):
            o = run(lados, gate, delay)
            print(f"{nom:9s} filtro={'sí' if gate else 'no'} retraso={4*delay}h | " + " | ".join(f"{p}: {o[p]}" for p in o), flush=True)
