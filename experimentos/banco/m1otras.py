# Banco (30/12/2026 21:05): añade a m_s.pkl 20 agentes sintéticos de RUPTURA DE ALZA (1 h y 4 h, reglas integradas tal cual)
# en 10 cripto nuevas (ADA, LTC, LINK, DOGE, TRX, XLM, ETC, DOT, AVAX, ATOM; velas de 1 h de Binance USDT -> EUR con USDC/EUR),
# con comisiones de Bitvavo (pares USDC). Mismo eq.series (filtro de tendencia del equipo). OUTM=mat_otras.pkl
import datetime as dt, json, os, sys, pickle
S = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(S, "lab")
sys.path.insert(0, LAB); sys.path.insert(0, os.path.join(LAB, "src"))
import numpy as np, pandas as pd
import run_daily as rd, data as datamod, equipos as eq
from academia import Academia
eq.HIST = "2017-12-01"
cfg = json.load(open(os.path.join(LAB, "config.json")))
NEW = "ADA LTC LINK DOGE TRX XLM ETC DOT AVAX ATOM".split()
for x in NEW:
    cfg["activos"][f"{x}-EUR"] = dict(peso=0, desde="2018-01-01", fuente="binance", binance=f"{x}USDT")
today = dt.date(2024, 1, 1); loc = os.path.join(S, "loc")
mk = rd.load_markets(cfg, loc, today, True)
otros = rd.load_other_assets(cfg, loc, today, True)
fx = {d.date(): v[3] for d, v in datamod.load_csv(os.path.join(loc, "usdc_eur_1d.csv")).items()}
for g in [mk] + list(otros.values()):
    for m in g.values(): m.set_fx(fx)
ac = Academia(LAB, mk, kronos={}, today=today, otros=otros, log=lambda *a: None)
ac.cfg = cfg; ac.cfg["cotizar_en_usdc"] = True
REG = {"4h": (20, 1.5, 3, 0.05), "1h": (168, 3.0, 3, 0.0)}
def expo(I, bpd, tf):
    n, v, hd, stop = REG[tf]
    h, c, vol = (np.asarray(x, float) for x in (I.h, I.c, I.v))
    hh = pd.Series(h).rolling(n).max().shift(1).values
    vm = pd.Series(vol).rolling(n).mean().shift(1).values
    with np.errstate(invalid='ignore', divide='ignore'):
        sig = (c > hh) & (vol / vm > v)
    w = np.zeros(len(c)); i = 0; N = len(c); hb = hd * bpd
    while i < N:
        if sig[i]:
            p0 = c[i]; k = min(i + hb, N - 1)
            for j in (range(i + 1, k + 1) if stop else ()):
                if c[j] / p0 - 1 <= -stop: k = j; break
            w[i:k] = 1; i = k
        i += 1
    return w
M = pickle.load(open(os.path.join(S, os.environ.get("MAT", "m_s.pkl")), "rb"))
ags, info = [], []
for x in NEW:
    act = f"{x}-EUR"
    if act not in otros: print("falta", act); continue
    for tf in ("4h", "1h"):
        ag = dict(id=f"rupo{tf}_{x}", name=f"Ruptura {tf} {x} ↑", activo=act, tf=tf, eleccion="sintetico", lado="alza", status="simulado")
        m_ = ac.m(ag)
        ac._w[ag["id"]] = expo(m_.I, m_.bpd, tf)
        print(ag["name"], "velas", m_.n, "en juego %.1f %%" % (100 * np.mean(ac._w[ag["id"]] != 0)), flush=True)
        ags.append(ag); info.append(dict(id=ag["id"], name=ag["name"], activo=act, short=False, side=1))
days, R, E, P, G, L = eq.matrix(ac, ags, "2018-01-01", dt.date(2023, 12, 31))
assert list(days) == list(M["days"])
for k, X in zip("REPGL", (R, E, P, G, L)): M[k] = np.vstack([M[k], X])
M["info"] = M["info"] + info
pickle.dump(M, open(os.path.join(S, os.environ.get("OUTM", "mat_otras.pkl")), "wb"))
for i, nm_ in enumerate(info):
    j = len(M["info"]) - len(info) + i
    print(nm_["name"], end=": ")
    for y in (2019, 2020, 2021, 2022, 2023):
        ix = [k for k, d in enumerate(days) if d.year == y]
        print(y, "%+.0f%%" % (100 * (np.prod(1 + M["R"][j, ix]) - 1)), "bloq %.0f%%" % (100 * np.mean(M["P"][j, ix] < 0)), end=" | ")
    print()
