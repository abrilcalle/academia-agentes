# Banco (06/12/2026 15:00): gemelos en corto de TODOS los agentes examinados (también los suspendidos).
# ¿El resultado del gemelo en 2018–21 (entreno) predice el de 2022 y 2023? Guarda tw1.pkl con resultados por ventana.
import datetime as dt, json, os, sys, pickle, hashlib
S = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.join(S, "lab")
sys.path.insert(0, LAB); sys.path.insert(0, os.path.join(LAB, "src"))
import numpy as np
import run_daily as rd, kronos_signal, data as datamod, equipos as eq
from academia import Academia
from backtest import run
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
rc = ac.run_cfg()
W = dict(e18=("2018-01-01", "2018-12-31"), e19=("2019-01-01", "2019-12-31"), e20=("2020-01-01", "2020-12-31"),
         e21=("2021-01-01", "2021-12-31"), ent=("2018-01-01", "2021-12-31"), v22=("2022-01-01", "2022-12-31"),
         v23=("2023-01-01", "2023-12-31"), val=("2022-01-01", "2023-12-31"))
out = []
seen = set()
for ag in ac.state["agents"]:
    if not ag.get("exam") or ag["status"] == "retirado" or not ac.has_market(ag): continue
    if ag.get("lado") == "corto" or (ag.get("regla") or {}).get("lado") == "corto" or ag.get("estilo") == "diario": continue
    f = ag.get("firma2026") or ag.get("firma") or ag["id"]
    if str(f) in seen: continue
    seen.add(str(f))
    tw = dict(ag); tw.update(id=hashlib.sha1(f"{ag['id']}corto".encode()).hexdigest()[:10], lado="corto")
    m = ac.m(tw); w = ac.exposure(tw)
    r = dict(id=tw["id"], src=ag["id"], name=ag["name"], status=ag["status"], activo=ag.get("activo", "BTC-EUR"), tf=ag["tf"])
    for k, (a, b) in W.items():
        ia, ib = m.idx(a), min(m.end_idx(b), m.n - 1)
        if ia >= ib - 10: r[k] = None; continue
        x = run(m.I, w, ia, ib, rc)
        r[k] = (float(x.ret), float(x.maxdd), int(x.n_buys))
    out.append(r)
    if len(out) % 50 == 0: print(len(out), flush=True)
pickle.dump(out, open(os.path.join(S, "tw1.pkl"), "wb"))
print("ok", len(out))
