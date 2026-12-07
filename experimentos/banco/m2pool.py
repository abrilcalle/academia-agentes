# Uso: MAXD=4 PMIN=0 MAT=mat18.pkl OUT=teams_pool4.pkl YRS=... MC=1 python m2pool.py  (forma y juzga con la bolsa común)
import os, sys
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
import numpy as np, pickle, pool
sys.path.insert(0, os.path.join(S, "lab", "src")); import equipos as eq, data as datamod
MAXD = int(os.environ.get("MAXD", "4")); PMIN = float(os.environ.get("PMIN", "0")); MC = int(os.environ.get("MC", "1"))
M = pickle.load(open(os.environ.get("MAT", "mat18.pkl"), "rb")); days = M["days"]
fxd = {d.date(): v[3] for d, v in datamod.load_csv(os.path.join(S, "loc", "usdc_eur_1d.csv")).items()}
last = fxd[min(fxd)]; lv = []
for d in days: last = fxd.get(d, last); lv.append(last)
lv = np.array(lv); FXR = np.r_[0.0, lv[1:] / lv[:-1] - 1]
eq.PARAMS = pool.PARAMS
eq.MAX_MIEMBROS = int(os.environ.get('MAXM', eq.MAX_MIEMBROS)); eq.MAX_POR_ACTIVO = int(os.environ.get('CAPA', eq.MAX_POR_ACTIVO))  # (07/12 15:05) tamaño del equipo
SD = np.array([i['side'] if not i['short'] else -1 for i in M['info']])
src = open(os.path.join(S, "m2x.py")).read()
src = src.replace("v, _ = eq.simulate(R[team, s], E[team, s], P[team, s], G[team, s], pr, prm, L=L[team, s])",
                  "v, _ = pool.simulate_pool(R[team, s], E[team, s], P[team, s], G[team, s], pr, prm, L=L[team, s], fx=FXR[s], maxd=MAXD, pmin=PMIN, sd=SD[team])")
a = 'shorts = sorted([j for j in keep if info[j]["short"] and R[j, s].std() > 0 and np.prod(1 + R[j, s]) - 1 >= 0.10],\n                    key=lambda j: -np.prod(1 + R[j, s]))'
src = src.replace(a, 'shorts = sorted([j for j in keep if info[j]["short"] and R[j, s].std() > 0], key=lambda j: -sh[j])')
a = "            team, cur = [], -1e9\n"
src = src.replace(a, a + """            for _k in range(MC):
                best = None
                for j in [c for c in chosen if info[c]["short"] and c not in team]:
                    sc = eq.objective(sim(team + [j], A, pr, prm), goal)
                    if best is None or sc > best[0]: best = (sc, j)
                if best: team = team + [best[1]]
""")
assert "simulate_pool" in src and "_k in range" in src
src = src.replace('S = os.path.dirname(os.path.abspath(__file__))', 'pass')
exec(compile(src, "m2x", "exec"))
