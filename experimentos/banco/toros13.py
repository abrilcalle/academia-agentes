# Revisión a toros pasados 13/12/2026 (cierre 12/12): los 3 equipos, miembros que de verdad operaron + todos los largos
import datetime as dt, json, os, sys
S = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(S, "lab")
sys.path.insert(0, LAB); sys.path.insert(0, os.path.join(LAB, "src"))
import numpy as np
import run_daily as rd, kronos_signal, data as datamod, equipos as eq
from academia import Academia
cfg = json.load(open(os.path.join(LAB, "config.json")))
today = dt.date(2026, 12, 13); loc = os.path.join(S, "loc")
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
cands = [a for a in st["agents"] if a["status"] == "simulado" and ac.has_market(a)]
allmem = set()
for e in st["equipos"].values():
    for p in e["periodos"][-2:]: allmem |= set(p["miembros"])
ids = list(dict.fromkeys(list(allmem) + [a["id"] for a in cands]))
ids = [i for i in ids if i in byid]
ags = [byid[i] for i in ids]
days, R, E, P, G, L = eq.matrix(ac, ags, "2026-09-01", dt.date(2026, 12, 12))
FX = np.array([0.0] + [fx.get(days[k], 1) / fx.get(days[k - 1], 1) - 1 if fx.get(days[k]) and fx.get(days[k-1]) else 0 for k in range(1, len(days))])
idx = {i: k for k, i in enumerate(ids)}
def run(members, a0, prm, pru, sinT=False):
    k = [idx[m] for m in members]
    t0 = days.index(a0)
    Pm = P[k].copy()
    if sinT: Pm[Pm == eq.BLOQUEADO] = 0.55
    val, F = eq.simulate_pool(R[k][:, t0:], E[k][:, t0:], Pm[:, t0:], G[k][:, t0:], pru, prm, L=L[k][:, t0:], fx=FX[t0:],
                              previo=(Pm[:, t0-1], E[k][:, t0-1], G[k][:, t0-1], L[k][:, t0-1]))
    return val[-1] - 100, F.sum(0).mean()
shorts = [a["id"] for a in cands if a.get("lado") == "corto"]
print("dias", days[0], days[-1])
for tn, e in st["equipos"].items():
    old, new = e["periodos"][-2], e["periodos"][-1]
    mem = old["miembros"]; prmo = dict(old["params"]); pru = prmo.pop("prudencia", 2)
    prmn = dict(new["params"]); prun = prmn.pop("prudencia", 2)
    sh = [m for m in mem if byid[m].get("lado") == "corto"]
    print("=====", tn, "operó:", [nm(m) for m in mem], prmo, "pru", pru, "| nuevo:", [nm(m) for m in new["miembros"]], prmn)
    for a0, lab in ((dt.date(2026, 12, 5), "7 días (05/12–12/12)"), (dt.date(2026, 11, 12), "30 días (12/11–12/12)")):
        v, f = run(mem, a0, prmo, pru); print("==", lab, "equipo que operó: %+.2f € (en juego %.0f %%)" % (v, 100 * f))
        v, f = run(mem, a0, dict(prmo, plazo=4), pru); print("   mismo equipo con plazo 4: %+.2f € (%.0f %%)" % (v, 100 * f))
        v, f = run(new["miembros"], a0, prmn, prun); print("   equipo nuevo (hoy): %+.2f € (%.0f %%)" % (v, 100 * f))
        for s in shorts:
            alt = [s if m in sh else m for m in mem]
            v, f = run(alt, a0, prmo, pru); print("   corto %s en vez de %s: %+.2f € (%.0f %%)" % (nm(s), nm(sh[0]), v, 100 * f))
        v, f = run(mem + [s for s in shorts if s not in mem], a0, prmo, pru); print("   con TODOS los cortos: %+.2f € (%.0f %%)" % (v, 100 * f))
        v, f = run(mem, a0, prmo, pru, sinT=True); print("   sin filtro de tendencia: %+.2f € (%.0f %%)" % (v, 100 * f))
t7 = days.index(dt.date(2026, 12, 5)); t30 = days.index(dt.date(2026, 11, 12))
res = [(np.prod(1 + R[idx[i], t7:]) - 1, np.prod(1 + R[idx[i], t30:]) - 1, nm(i), byid[i].get("activo"), byid[i].get("lado")) for i in ids]
res.sort(reverse=True); print("mejores solos 7d:", [(n, a, "%+.1f%% / 30d %+.1f%%" % (100 * r, 100 * r3)) for r, r3, n, a, l in res[:12]])

longs=[a["id"] for a in cands if a.get("lado")!="corto"]
print("n largos",len(longs),"n cortos",len(shorts))
res2=[(np.prod(1 + R[idx[i], t7:]) - 1, nm(i), byid[i].get("activo"), byid[i].get("tf")) for i in longs]; res2.sort(reverse=True)
print("mejores largos 7d:", [(n,a,tf,"%+.1f%%"%(100*r)) for r,n,a,tf in res2[:10]])
print("largos con algo en juego 7d:", sum(1 for i in longs if E[idx[i],t7:].sum()>0), "de", len(longs))
for tn, e in st["equipos"].items():
    new=e["periodos"][-1]; prmn=dict(new["params"]); prun=prmn.pop("prudencia",2)
    allm=new["miembros"]+[x for x in longs if x not in new["miembros"]]
    for a0,lab in ((dt.date(2026,12,5),"7d"),(dt.date(2026,11,12),"30d")):
        v,f=run(allm,a0,prmn,prun); print(tn,lab,"equipo hoy + TODOS los largos: %+.2f € (%.0f %%)"%(v,100*f))
        v,f=run(allm,a0,prmn,prun,sinT=True); print(tn,lab,"  ... y sin filtro: %+.2f € (%.0f %%)"%(v,100*f))
rup=[a["id"] for a in cands if a.get("estilo")=="ruptura"]
print("ruptura solos 7d/30d:", [(nm(i), "%+.1f%% / %+.1f%%"%(100*(np.prod(1+R[idx[i],t7:])-1),100*(np.prod(1+R[idx[i],t30:])-1)), "en juego %.0f%%"%(100*E[idx[i],t7:].mean())) for i in rup])
for tn, e in st["equipos"].items():
    new=e["periodos"][-1]; prmn=dict(new["params"]); prun=prmn.pop("prudencia",2)
    allm=new["miembros"]+[x for x in rup if x not in new["miembros"]]
    for a0,lab in ((dt.date(2026,12,5),"7d"),(dt.date(2026,11,12),"30d")):
        v,f=run(allm,a0,prmn,prun); print(tn,lab,"equipo hoy + los 12 de ruptura: %+.2f € (%.0f %%)"%(v,100*f))
