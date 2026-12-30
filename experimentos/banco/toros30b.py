# Toros 29/12 (b): añadir rupturas de alza / Marcos con y sin filtro, semana 22→28/12, mes 29/11→28/12 (las líneas de movimiento de mercado son de la versión 28, usar toros29.py)
import datetime as dt, json, os, sys
S = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(S, "lab")
sys.path.insert(0, LAB); sys.path.insert(0, os.path.join(LAB, "src"))
import numpy as np
import run_daily as rd, kronos_signal, data as datamod, equipos as eq
from academia import Academia
cfg = json.load(open(os.path.join(LAB, "config.json")))
today = dt.date(2026, 12, 30); loc = os.path.join(S, "loc")
mk = rd.load_markets(cfg, loc, today, True)
kr = {tf: kronos_signal.load(LAB, mk[tf], cfg) for tf in cfg["kronos"]["temporalidades"] if tf in mk}
otros = rd.load_other_assets(cfg, loc, today, True)
fx = {d.date(): v[3] for d, v in datamod.load_csv(os.path.join(loc, "usdc_eur_1d.csv")).items()}
for g in [mk] + list(otros.values()):
    for m in g.values(): m.set_fx(fx)
ac = Academia(LAB, mk, kronos=kr, today=today, otros=otros, log=lambda *a: None)
st = ac.state
byid = {a["id"]: a for a in st["agents"]}
nm = lambda i: byid[i]["name"]
# movimientos
cands = [a for a in st["agents"] if a["status"] == "simulado" and ac.has_market(a)]
allmem = set()
for e in st["equipos"].values():
    for p in e["periodos"][-5:]: allmem |= set(p["miembros"])
ids = list(dict.fromkeys(list(allmem) + [a["id"] for a in cands]))
ids = [i for i in ids if i in byid and ac.has_market(byid[i])]
ags = [byid[i] for i in ids]
days, R, E, P, G, L = eq.matrix(ac, ags, "2026-09-01", dt.date(2026, 12, 29))
FX = np.array([0.0] + [fx.get(days[k], 1) / fx.get(days[k - 1], 1) - 1 if fx.get(days[k]) and fx.get(days[k-1]) else 0 for k in range(1, len(days))])
idx = {i: k for k, i in enumerate(ids)}
def run(members, a0, prm, pru, sinT=False):
    k = [idx[m] for m in members if m in idx]
    t0 = days.index(a0)
    Pm = P[k].copy()
    if sinT: Pm[Pm == eq.BLOQUEADO] = 0.55
    val, F = eq.simulate_pool(R[k][:, t0:], E[k][:, t0:], Pm[:, t0:], G[k][:, t0:], pru, prm, L=L[k][:, t0:], fx=FX[t0:],
                              previo=(Pm[:, t0-1], E[k][:, t0-1], G[k][:, t0-1], L[k][:, t0-1]))
    return val[-1] - 100, F.sum(0).mean()
W0, M0 = dt.date(2026, 12, 23), dt.date(2026, 11, 30)
X = {"rup": ["rup_btc_alza", "rup_btc_alza_1h"], "marcos": ["2fb362a7a2"], "rup4": [a["id"] for a in cands if a.get("estilo") == "ruptura" and a.get("lado") == "alza"]}
for tn, e in st["equipos"].items():
    lun = [p for p in e["periodos"] if p["desde"] <= "2026-12-29"][-1]
    mem = lun["miembros"]; prm = dict(lun["params"]); pru = prm.pop("prudencia", 2); prm.setdefault("plazo", 7)
    for a0, w in ((W0, "semana"), (M0, "mes")):
        b, _ = run(mem, a0, prm, pru)
        out = [f"{tn} {w} base {b:+.2f}"]
        for kx, xs in X.items():
            v, f = run(mem + [x for x in xs if x not in mem], a0, prm, pru); out.append(f"+{kx} {v:+.2f} ({100*f:.0f}%)")
            v, f = run(mem + [x for x in xs if x not in mem], a0, prm, pru, sinT=True); out.append(f"+{kx} sinT {v:+.2f}")
        print(" | ".join(out))
for i in X["rup4"] + X["marcos"]:
    j = idx[i]; tw = days.index(W0)
    print(nm(i), "E semana", np.round(E[j, tw:], 2), "P", np.round(P[j, tw:], 2))
