# Banco (05/12/2026 10:00): m1_18 + lado de cada agente (side) y tendencia de 50 d de cada activo (TR). OUTM=mat18.pkl
# Banco de pruebas del laboratorio (28/10/2026). Uso: carpeta de pruebas con 'lab/' (copia del repo) y 'loc/' (enlaces a data/:
# btc_1d.csv, btc_1h, btc_flujo_1h, eth/sol/xrp_1d.csv y _1h, usdc_eur_1d.csv); copiar m1-m3 a esa carpeta y ejecutar en orden.
# m1: matriz de agentes 2019-2023 (~6 min) · m2: equipos formados por año (~4 min) · m3: pares A->B y tríos formar->podio->juzgar.
"""Etapa 1: matriz R,E,P,G,L de todos los agentes examinados, 2019-2023 (datos cortados el 01/01/2024)."""
import datetime as dt, json, os, sys, pickle
S = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.join(S, "lab")
sys.path.insert(0, LAB); sys.path.insert(0, os.path.join(LAB, "src"))
import numpy as np
import run_daily as rd, kronos_signal, data as datamod, equipos as eq
from academia import Academia
eq.HIST = "2017-12-01"
import rupf; rupf.aplica(eq)
if os.environ.get("ASEG") is not None: eq.ASEGURAR_GANANCIA = float(os.environ["ASEG"]); eq.ASEGURAR_QUEDA = float(os.environ.get("QUEDA", eq.ASEGURAR_QUEDA))  # (07/12 21:05) asegurar con la bolsa
cfg = json.load(open(os.path.join(LAB, "config.json")))
today = dt.date(2024, 1, 1)
loc = os.path.join(S, "loc")
mk = rd.load_markets(cfg, loc, today, True)
kr = {tf: kronos_signal.load(LAB, mk[tf], cfg) for tf in cfg["kronos"]["temporalidades"] if tf in mk}
otros = rd.load_other_assets(cfg, loc, today, True)
fx = {d.date(): v[3] for d, v in datamod.load_csv(os.path.join(loc, "usdc_eur_1d.csv")).items()}
for g in [mk] + list(otros.values()):
    for m in g.values():
        m.set_fx(fx)
ac = Academia(LAB, mk, kronos=kr, today=today, otros=otros, log=lambda *a: None)
ac.cfg["cotizar_en_usdc"] = True
_SIDE = {}
_ex = ac.exposure
def _exw(ag, *a, **k):
    w = _ex(ag, *a, **k)
    ww = np.asarray(w, float)
    _SIDE[ag["id"]] = (float(np.nanmin(ww)) if len(ww) else 0.0, float(np.nanmax(ww)) if len(ww) else 0.0)
    return w
ac.exposure = _exw
cands = [a for a in ac.state["agents"] if a.get("exam") and a["status"] != "retirado" and ac.has_market(a)]
seen, uniq = set(), []
for a in cands:
    f = a.get("firma2026") or a["id"]
    if f in seen: continue
    seen.add(f); uniq.append(a)
print(len(uniq), "agentes", flush=True)
days, R, E, P, G, L = eq.matrix(ac, uniq, "2018-01-01", dt.date(2023, 12, 31))
info = [dict(id=a["id"], name=a["name"], activo=a.get("activo", "BTC-EUR"), short=(a.get("lado") == "corto" and a["status"] != "suspendido")) for a in uniq]
for a, i in zip(uniq, info):
    mn, mx = _SIDE.get(a["id"], (0.0, 0.0))
    i["side"] = 1 if mn >= -1e-9 and mx > 0 else (-1 if mx <= 1e-9 and mn < 0 else 0)
TR = {}
for act in sorted({i["activo"] for i in info}):
    tb = eq.trend_by_day(ac, dict(activo=act))
    TR[act] = np.array([tb.get(d, 0) for d in days])
pickle.dump(dict(days=days, R=R, E=E, P=P, G=G, L=L, info=info, TR=TR), open(os.path.join(S, os.environ.get("OUTM", "mat.pkl")), "wb"))
print("ok", R.shape)
