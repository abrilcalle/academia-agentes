# Banco (12/12/2026 10:05): añade a mat18.pkl 8 agentes sintéticos de RUPTURA CON VOLUMEN en 4 h (BTC/ETH/XRP/SOL × alza/corto),
# con las reglas elegidas SOLO con 2018-21 en ruptura_agente.py (alza: cierre > máximo de 20 velas y volumen > 1,5× la media de
# 20 velas; corto: cierre < mínimo de 20 velas y volumen > 2,5×; mantener 3 días (18 velas) o stop del 5 %). Pasan por
# eq.series como cualquier agente (probabilidad por historial, filtro de tendencia del equipo). OUTM=mat18r.pkl
import datetime as dt, json, os, sys, pickle
S = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(S, "lab")
sys.path.insert(0, LAB); sys.path.insert(0, os.path.join(LAB, "src"))
import numpy as np, pandas as pd
import run_daily as rd, data as datamod, equipos as eq
from academia import Academia
eq.HIST = "2017-12-01"
cfg = json.load(open(os.path.join(LAB, "config.json")))
today = dt.date(2024, 1, 1); loc = os.path.join(S, "loc")
mk = rd.load_markets(cfg, loc, today, True)
otros = rd.load_other_assets(cfg, loc, today, True)
fx = {d.date(): v[3] for d, v in datamod.load_csv(os.path.join(loc, "usdc_eur_1d.csv")).items()}
for g in [mk] + list(otros.values()):
    for m in g.values(): m.set_fx(fx)
ac = Academia(LAB, mk, kronos={}, today=today, otros=otros, log=lambda *a: None)
ac.cfg["cotizar_en_usdc"] = True
REG = {1: (168, float(os.environ.get("V1H","3.0")), 3, 0.0)}
def expo(I, bpd, lado):
    n, v, hd, stop = REG[lado]
    h, l, c, vol = (np.asarray(x, float) for x in (I.h, I.l, I.c, I.v))
    hh = pd.Series(h).rolling(n).max().shift(1).values; ll = pd.Series(l).rolling(n).min().shift(1).values
    vm = pd.Series(vol).rolling(n).mean().shift(1).values
    with np.errstate(invalid='ignore', divide='ignore'):
        sig = ((c > hh) if lado == 1 else (c < ll)) & (vol / vm > v)
    w = np.zeros(len(c)); i = 0; N = len(c); hb = hd * bpd
    while i < N:
        if sig[i]:
            p0 = c[i]; k = min(i + hb, N - 1)
            for j in (range(i + 1, k + 1) if stop else ()):
                if lado * (c[j] / p0 - 1) <= -stop: k = j; break
            w[i:k] = lado; i = k
        i += 1
    return w
M = pickle.load(open(os.path.join(S, os.environ.get("MAT", "mat18.pkl")), "rb"))
ags, info = [], []
for act in ("BTC-EUR", "ETH-EUR", "XRP-EUR", "SOL-EUR"):
    for lado in (1,):
        ag = dict(id=f"rup1h_{act[:3]}_{'alza' if lado == 1 else 'corto'}", name=f"Ruptura1h {act[:3]} {'↑' if lado == 1 else '↓'}", activo=act, tf="1h",
                  eleccion="sintetico", lado="corto" if lado == -1 else "alza", status="simulado")
        m_ = ac.m(ag)
        ac._w[ag["id"]] = expo(m_.I, m_.bpd, lado)
        print(ag["name"], "velas", m_.n, "en juego %.1f %%" % (100 * np.mean(ac._w[ag["id"]] != 0)), flush=True)
        ags.append(ag); info.append(dict(id=ag["id"], name=ag["name"], activo=act, short=(lado == -1), side=lado))
days, R, E, P, G, L = eq.matrix(ac, ags, "2018-01-01", dt.date(2023, 12, 31))
assert list(days) == list(M["days"])
for k, X in zip("REPGL", (R, E, P, G, L)): M[k] = np.vstack([M[k], X])
M["info"] = M["info"] + info
pickle.dump(M, open(os.path.join(S, os.environ.get("OUTM", "mat18r.pkl")), "wb"))
for i, nm_ in enumerate(info):
    j = len(M["info"]) - 4 + i
    for y in (2019, 2020, 2021, 2022, 2023):
        ix = [k for k, d in enumerate(days) if d.year == y]
        print(nm_["name"], y, "rent %+.0f %%" % (100 * (np.prod(1 + M["R"][j, ix]) - 1)), "bloqueado %.0f %%" % (100 * np.mean(M["P"][j, ix] < 0)), end=" | ")
    print()
