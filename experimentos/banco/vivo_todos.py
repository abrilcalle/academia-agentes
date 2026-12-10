# Informativo (10/12/2026): rentabilidad en vivo (2026) de TODOS los agentes con mercado, aprobados o suspendidos.
import datetime as dt, json, os, sys, pickle
S = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(S, "lab2")
sys.path.insert(0, LAB); sys.path.insert(0, os.path.join(LAB, "src"))
import numpy as np
import run_daily as rd, kronos_signal, data as datamod, equipos as eq
from academia import Academia
cfg = json.load(open(os.path.join(LAB, "config.json")))
today = dt.date(2026, 12, 10); loc = os.path.join(S, "loc")
mk = rd.load_markets(cfg, loc, today, True)
kr = {tf: kronos_signal.load(LAB, mk[tf], cfg) for tf in cfg["kronos"]["temporalidades"] if tf in mk}
otros = rd.load_other_assets(cfg, loc, today, True)
fx = {d.date(): v[3] for d, v in datamod.load_csv(os.path.join(loc, "usdc_eur_1d.csv")).items()}
for g in [mk] + list(otros.values()):
    for m in g.values(): m.set_fx(fx)
ac = Academia(LAB, mk, kronos=kr, today=today, otros=otros, log=lambda *a: None)
ac.cfg["cotizar_en_usdc"] = True
ags = [a for a in ac.state["agents"] if a["status"] != "retirado" and ac.has_market(a)]
seen, uniq = set(), []
for a in ags:
    f = a.get("firma2026") or a.get("firma") or a["id"]
    k = (f, a.get("lado"), a.get("activo"), a.get("tf"))
    if k in seen: continue
    seen.add(k); uniq.append(a)
print(len(uniq), "agentes", flush=True)
days, R, E, P, G, L = eq.matrix(ac, uniq, "2026-01-01", dt.date(2026, 12, 9))
info = [dict(id=a["id"], name=a["name"], activo=a.get("activo", "BTC-EUR"), tf=a.get("tf"), lado=a.get("lado", "alza"),
             status=a["status"], desc=a.get("desc", "")[:300], motivo=a.get("motivo", "")[:120]) for a in uniq]
pickle.dump(dict(days=days, R=R, E=E, info=info), open(os.path.join(S, "vivo2026.pkl"), "wb"))
print("ok", R.shape)
