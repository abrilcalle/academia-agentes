# Revisión a toros pasados (09/12/2026): ¿qué habría ganado el equipo con otros miembros en los últimos 7/30 días?
import datetime as dt, json, os, sys
S = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(S, "lab")
sys.path.insert(0, LAB); sys.path.insert(0, os.path.join(LAB, "src"))
import numpy as np
import run_daily as rd, kronos_signal, data as datamod, equipos as eq
from academia import Academia
cfg = json.load(open(os.path.join(LAB, "config.json")))
today = dt.date(2026, 12, 9); loc = os.path.join(S, "loc")
mk = rd.load_markets(cfg, loc, today, True)
kr = {tf: kronos_signal.load(LAB, mk[tf], cfg) for tf in cfg["kronos"]["temporalidades"] if tf in mk}
otros = rd.load_other_assets(cfg, loc, today, True)
fx = {d.date(): v[3] for d, v in datamod.load_csv(os.path.join(loc, "usdc_eur_1d.csv")).items()}
for g in [mk] + list(otros.values()):
    for m in g.values(): m.set_fx(fx)
ac = Academia(LAB, mk, kronos=kr, today=today, otros=otros, log=lambda *a: None)
st = ac.state
byid = {a["id"]: a for a in st["agents"]}
team = st["equipos"]["halcon"]["periodos"][-1]
mem = team["miembros"]
cands = [a for a in st["agents"] if a["status"] == "simulado" and ac.has_market(a)]
ids = list(dict.fromkeys(mem + [a["id"] for a in cands]))
ags = [byid[i] for i in ids]
days, R, E, P, G, L = eq.matrix(ac, ags, "2026-09-01", dt.date(2026, 12, 8))
FX = np.array([0.0] + [fx.get(days[k], 1) / fx.get(days[k - 1], 1) - 1 if fx.get(days[k]) and fx.get(days[k-1]) else 0 for k in range(1, len(days))])
idx = {i: k for k, i in enumerate(ids)}
def run(members, a0, prm=dict(tope=0.6, rmult=0.75, bolsa=True), pru=3, sinT=False):
    k = [idx[m] for m in members]
    t0 = days.index(a0)
    Pm = P[k].copy()
    if sinT: Pm[Pm == eq.BLOQUEADO] = 0.55
    val, F = eq.simulate_pool(R[k][:, t0:], E[k][:, t0:], Pm[:, t0:], G[k][:, t0:], pru, prm, L=L[k][:, t0:], fx=FX[t0:],
                              previo=(Pm[:, t0-1], E[k][:, t0-1], G[k][:, t0-1], L[k][:, t0-1]))
    return val[-1] - 100, F.sum(0).mean()
nm = lambda i: byid[i]["name"]
print("miembros", [nm(m) for m in mem])
shorts = [a["id"] for a in cands if a.get("lado") == "corto"]
print("cortos", [(nm(s), byid[s].get("activo")) for s in shorts])
for a0, lab in ((dt.date(2026, 12, 2), "7 días (02/12–08/12)"), (dt.date(2026, 11, 9), "30 días (09/11–08/12)")):
    print("==", lab)
    print(" equipo actual: %+.2f € (en juego medio %.0f %%)" % (*[x * (1 if j == 0 else 100) for j, x in enumerate(run(mem, a0))],))
    for s in shorts:
        alt = [s if m == mem[0] else m for m in mem]
        v, f = run(alt, a0); print("  corto %s en vez de Zoe ↓: %+.2f € (en juego %.0f %%)" % (nm(s), v, 100 * f))
    v, f = run(mem + [s for s in shorts if s != mem[0]], a0); print("  con TODOS los cortos: %+.2f € (%.0f %%)" % (v, 100 * f))
    v, f = run(mem, a0, sinT=True); print("  sin filtro de tendencia: %+.2f € (%.0f %%)" % (v, 100 * f))
    for prm in (dict(tope=0.6, rmult=1.5, bolsa=True),):
        v, f = run(mem, a0, prm=prm, pru=1); print("  prudencia 1, riesgo x1,5: %+.2f € (%.0f %%)" % (v, 100 * f))
    # cada agente solo (100 €), por si hubiera operado solo
    res = []
    for i in ids:
        k = idx[i]; t0 = days.index(a0); res.append((np.prod(1 + R[k, t0:]) - 1, nm(i), byid[i].get("activo"), byid[i].get("lado")))
    res.sort(reverse=True); print("  mejores agentes solos:", [(n, a, "%+.1f%%" % (100 * r)) for r, n, a, l in res[:6]])
