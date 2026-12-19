# 19/12/2026 15:05: copia de wf_form.py con ORO=N (los N mejores de oro entran siempre en la lista de candidatos)
# Banco (08/12/2026 15:05): ¿cuánto cuesta rehacer los equipos cada lunes? Paso 1: formar equipos "a fecha" cada lunes
# (como m2pool: bolsa integrada, plazo 7, las que ganan siguen, topes 30/45/60 %, 1 corto) con una ventana que termina
# el domingo anterior: WIN=365 (último año) o WIN=0 (todo desde 2018). Para cada prudencia se guarda el mejor equipo.
# Uso: MAT=mat18.pkl WIN=365 PART=0/2 OUT=wf_365_0.pkl python3 wf_form.py
import os, sys, pickle, datetime as dt
os.environ.setdefault("KEEPW", "0"); os.environ.setdefault("TOPES", "0.30,0.45,0.60")
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S); sys.path.insert(0, os.path.join(S, "lab", "src"))
import numpy as np, pool, equipos as eq, data as datamod
eq.PARAMS = pool.PARAMS
M = pickle.load(open(os.environ.get("MAT", "mat18.pkl"), "rb"))
days, R, E, P, G, L, info = M["days"], M["R"], M["E"], M["P"], M["G"], M["L"], M["info"]
fxd = {d.date(): v[3] for d, v in datamod.load_csv(os.path.join(S, "loc", "usdc_eur_1d.csv")).items()}
last = fxd[min(fxd)]; lv = []
for d in days: last = fxd.get(d, last); lv.append(last)
lv = np.array(lv); FXR = np.r_[0.0, lv[1:] / lv[:-1] - 1]
SD = np.array([i['side'] if not i['short'] else -1 for i in info])
goal = dict(semanas_en_verde_pct=50, ganancia_minima_anual_pct=10, caida_maxima_pct=25)
WIN = int(os.environ.get("WIN", "365"))
D = np.array([d.toordinal() for d in days])


def sim(team, s, pr, prm):
    v, _ = pool.simulate_pool(R[team, s], E[team, s], P[team, s], G[team, s], pr, prm, L=L[team, s], fx=FXR[s], maxd=int(os.environ.get('MAXD','7')), sd=SD[team])
    return eq.stats(days[s], v)


def form(s):
    n = len(info)
    keep = [j for j in range(n) if np.prod(1 + R[j, s]) - 1 > 0 or info[j]["short"]]
    with np.errstate(invalid="ignore", divide="ignore"):
        sh = np.nan_to_num(R[:, s].mean(1) / R[:, s].std(1))
    chosen = []
    for j in sorted(keep, key=lambda j: -sh[j]):
        if len(chosen) >= 24: break
        if info[j]["short"] or R[j, s].std() == 0 or R[j, s].sum() <= 0: continue
        if any(np.corrcoef(R[j, s], R[i, s])[0, 1] > 0.9 for i in chosen): continue
        chosen.append(j)
    NORO = int(os.environ.get("ORO", "0"))  # (19/12 15:05) reservar sitio en la lista para los N mejores agentes de oro
    if NORO:
        golds = sorted([j for j in keep if info[j]["activo"] == "PAXG-EUR" and not info[j]["short"] and R[j, s].std() > 0 and R[j, s].sum() > 0], key=lambda j: -sh[j])
        for j in golds[:NORO]:
            if j not in chosen: chosen.append(j)
    shorts = sorted([j for j in keep if info[j]["short"] and R[j, s].std() > 0], key=lambda j: -sh[j])
    for j in shorts:
        if sum(info[i]["short"] for i in chosen) >= 8: break
        if any(np.corrcoef(R[j, s], R[i, s])[0, 1] > 0.9 for i in chosen): continue
        chosen.append(j)
    best = {}
    for pr in eq.PRUDENCIAS:
        for prm in eq.PARAMS:
            team, cur = [], -1e9
            b = None
            for j in [c for c in chosen if info[c]["short"]]:
                sc = eq.objective(sim([j], s, pr, prm), goal)
                if b is None or sc > b[0]: b = (sc, j)
            if b: team = [b[1]]
            while len(team) < eq.MAX_MIEMBROS:
                add = None
                for j in chosen:
                    if j in team: continue
                    if sum(info[i]["activo"] == info[j]["activo"] for i in team) >= eq.MAX_POR_ACTIVO: continue
                    sc = eq.objective(sim(team + [j], s, pr, prm), goal)
                    if add is None or sc > add[0]: add = (sc, j)
                if add is None or (len(team) >= eq.MIN_MIEMBROS and add[0] <= cur + 1e-4): break
                cur, team = add[0], team + [add[1]]
            if len(team) >= eq.MIN_MIEMBROS and (pr not in best or cur > best[pr]["sc"]):
                best[pr] = dict(team=sorted(team), pr=pr, prm=prm, sc=cur)
    return best


mons = [k for k, d in enumerate(days) if d.weekday() == 0 and dt.date(2019, 1, 1) <= d <= dt.date(2023, 12, 31)]
part, nparts = [int(x) for x in os.environ.get("PART", "0/1").split("/")]
mons = mons[::int(os.environ.get("CADA","1"))][part::nparts]
out = {}
import time
for k in mons:
    t0 = time.time()
    lo = int(np.searchsorted(D, D[k] - WIN)) if WIN else 0
    out[k] = form(slice(lo, k))
    print(days[k], {p: (len(v["team"]), round(v["sc"], 3)) for p, v in out[k].items()}, f"{time.time() - t0:.0f}s", flush=True)
    pickle.dump(out, open(os.environ["OUT"], "wb"))
