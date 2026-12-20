# Revisión a toros pasados 20/12/2026 (7 días 12→19/12; mes 19/11→19/12)
import datetime as dt, json, os, sys
S = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(S, "lab")
sys.path.insert(0, LAB); sys.path.insert(0, os.path.join(LAB, "src"))
import numpy as np
import run_daily as rd, kronos_signal, data as datamod, equipos as eq
from academia import Academia
cfg = json.load(open(os.path.join(LAB, "config.json")))
today = dt.date(2026, 12, 20); loc = os.path.join(S, "loc")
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
for s in ("btc","eth","sol","xrp","paxg"):
    d = datamod.load_csv(os.path.join(loc, f"{s}_1d.csv")); ks = sorted(d)
    c = {k.date(): d[k][3] for k in ks}; last = ks[-1].date()
    g = lambda a: c.get(a)
    print(s, last, "7d (12/12->19/12) %+.1f%%" % (100*(c[dt.date(2026,12,19)]/c[dt.date(2026,12,12)]-1)),
          "30d %+.1f%%" % (100*(c[dt.date(2026,12,19)]/c[dt.date(2026,11,19)]-1)),
          "rango semana %.1f%%" % (100*(max(d[k][1] for k in ks if dt.date(2026,12,13)<=k.date()<=dt.date(2026,12,19))/min(d[k][2] for k in ks if dt.date(2026,12,13)<=k.date()<=dt.date(2026,12,19))-1)))
cands = [a for a in st["agents"] if a["status"] == "simulado" and ac.has_market(a)]
allmem = set()
for e in st["equipos"].values():
    for p in e["periodos"][-5:]: allmem |= set(p["miembros"])
ids = list(dict.fromkeys(list(allmem) + [a["id"] for a in cands]))
ids = [i for i in ids if i in byid and ac.has_market(byid[i])]
ags = [byid[i] for i in ids]
days, R, E, P, G, L = eq.matrix(ac, ags, "2026-09-01", dt.date(2026, 12, 19))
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
shorts = [a["id"] for a in cands if a.get("lado") == "corto"]
longs = [a["id"] for a in cands if a.get("lado") != "corto"]
W0, M0 = dt.date(2026, 12, 13), dt.date(2026, 11, 20)
print("dias", days[0], days[-1], "cortos", len(shorts), "largos", len(longs))
for tn, e in st["equipos"].items():
    lun = [p for p in e["periodos"] if p["desde"] <= "2026-12-19"][-1]
    new = e["periodos"][-1]
    print("=====", tn, "real semana:", e["semanas"][-1])
    for lab, per in (("equipo vigente", lun), ("equipo de hoy", new)):
        mem = per["miembros"]; prm = dict(per["params"]); pru = prm.pop("prudencia", 2); prm.setdefault("plazo", 7)
        sh = [m for m in mem if byid[m].get("lado") == "corto"]
        print("--", lab, [nm(m) for m in mem], prm, "pru", pru)
        for a0, w in ((W0, "semana"), (M0, "mes")):
            v, f = run(mem, a0, prm, pru); print("   %s: %+.2f € (en juego %.0f %%)" % (w, v, 100*f))
            if lab == "equipo de hoy":
                for s in shorts:
                    if s in mem: continue
                    alt = [s if m in sh else m for m in mem]
                    v2, f2 = run(alt, a0, prm, pru); print("     corto %s en vez de %s: %+.2f €" % (nm(s), [nm(x) for x in sh], v2))
                v2, f2 = run(mem + [s for s in shorts if s not in mem], a0, prm, pru); print("     + TODOS los cortos: %+.2f € (%.0f %%)" % (v2, 100*f2))
                rs = [s for s in shorts if byid[s].get("estilo") == "ruptura" and s not in mem]
                v2, f2 = run(mem + rs, a0, prm, pru); print("     + todos los cortos de ruptura: %+.2f € (%.0f %%)" % (v2, 100*f2))
                v2, f2 = run(mem + [x for x in longs if x not in mem], a0, prm, pru); print("     + TODOS los largos: %+.2f € (%.0f %%)" % (v2, 100*f2))
                v2, f2 = run(mem, a0, prm, pru, sinT=True); print("     sin filtro de tendencia: %+.2f €" % v2)
                v2, f2 = run(mem, a0, dict(prm, plazo=7), pru); print("     plazo 7: %+.2f €" % v2)
                v2, f2 = run(mem, a0, dict(prm, tope=0.6, rmult=1.5), pru); print("     tope 0,6 rmult 1,5: %+.2f € (%.0f %%)" % (v2, 100*f2))
tw = days.index(W0); tm = days.index(M0)
res = [(np.prod(1 + R[idx[i], tw:]) - 1, np.prod(1 + R[idx[i], tm:]) - 1, E[idx[i], tw:].mean(), nm(i), byid[i].get("activo"), byid[i].get("tf"), byid[i].get("lado")) for i in ids]
res.sort(reverse=True)
print("mejores solos semana:"); [print("  %s %s %s %s sem %+.1f%% mes %+.1f%% en juego %.0f%%" % (n, a, tf, l, 100*r, 100*r3, 100*e)) for r, r3, e, n, a, tf, l in res[:12]]
print("peores solos semana:"); [print("  %s %s %s %s sem %+.1f%% mes %+.1f%%" % (n, a, tf, l, 100*r, 100*r3)) for r, r3, e, n, a, tf, l in res[-5:]]
print("largos con algo en juego semana:", sum(1 for i in longs if E[idx[i], tw:].sum() > 0), "de", len(longs))
print("cortos:", [(nm(i), byid[i].get("activo"), "sem %+.1f%% mes %+.1f%%" % (100*(np.prod(1+R[idx[i],tw:])-1), 100*(np.prod(1+R[idx[i],tm:])-1))) for i in shorts])
print("== diagnóstico Ruptura ETH ↓ y cortos en la semana")
for s in shorts:
    k = idx[s]
    print(nm(s), [(str(days[t])[5:], round(float(E[k,t]),2), round(float(P[k,t]),2), round(float(R[k,t])*100,2)) for t in range(tw-3, len(days)) if E[k,t]>0 or R[k,t]!=0][:14])
print("== largos de ETH (todos los aprobados/simulado) en la semana")
for i in ids:
    a = byid[i]
    if a.get("activo") not in ("ETH-EUR","SOL-EUR") or a.get("lado") == "corto": continue
    k = idx[i]
    print(nm(i), a.get("tf"), a.get("estilo"), a["status"], "sem %+.1f%%" % (100*(np.prod(1+R[k,tw:])-1)),
          [(str(days[t])[5:], round(float(E[k,t]),2), round(float(P[k,t]),2)) for t in range(tw, len(days))])

print("== miembros de los equipos: E, P por día de la semana")
for tn, e in st["equipos"].items():
    for m in e["periodos"][-1]["miembros"]:
        k = idx.get(m)
        if k is None: continue
        print(tn, nm(m), byid[m].get("activo"), byid[m].get("tf"), [(str(days[t])[5:], round(float(E[k,t]),2), round(float(P[k,t]),2), round(float(R[k,t])*100,2)) for t in range(tw-4, len(days))])
    break
