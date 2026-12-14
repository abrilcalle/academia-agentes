# Banco (14/12/2026 10:00): «corto de ruptura en cesta». Un solo agente en corto que opera la regla de ruptura ↓ (4 h) en
# CUALQUIERA de las 4 cripto (reparte su dinero entre las que estén disparadas ese día), en vez de un corto atado a un mercado.
# Se añade a la matriz (los 4 cortos de ruptura sueltos siguen como candidatos). LADO=corto|alza|ambos. OUTM=mat18c.pkl
import os, pickle, numpy as np
M = pickle.load(open(os.environ.get("MAT", "mat18.pkl"), "rb"))
R, E, P, G, L, info = M["R"], M["E"], M["P"], M["G"], M["L"], M["info"]
lados = {"corto": ["corto"], "alza": ["alza"], "ambos": ["corto", "alza"]}[os.environ.get("LADO", "corto")]
new = []
for lado in lados:
    ix = [k for k, i in enumerate(info) if i["id"].startswith("rup_") and i["id"].endswith("_" + lado) and "1h" not in i["id"]]
    print(lado, [info[k]["name"] for k in ix])
    act = E[ix] > 0.05
    n = np.maximum(act.sum(0), 1)
    Rc = (R[ix] * act).sum(0) / n
    Ec = E[ix].max(0)
    Pm = np.where(act, P[ix], -9).max(0); Pc = np.where(act.any(0), Pm, P[ix].max(0))
    Gc = np.where(act.any(0), (G[ix] * act).sum(0) / n, G[ix].mean(0))
    Lc = np.where(act.any(0), (L[ix] * act).sum(0) / n, L[ix].mean(0))
    for k, x in zip("REPGL", (Rc, Ec, Pc, Gc, Lc)): M[k] = np.vstack([M[k], x[None]])
    s = -1 if lado == "corto" else 1
    new.append(dict(id=f"rup_cesta_{lado}", name=f"Ruptura cesta {'↓' if s < 0 else '↑'}", activo="CESTA", short=(s < 0), side=s))
    yrs = np.array([d.year for d in M["days"]])
    for y in range(2018, 2024):
        print("  ", y, "rent %+.0f %%" % (100 * (np.prod(1 + Rc[yrs == y]) - 1)), "en juego %.0f %%" % (100 * np.mean(Ec[yrs == y] > 0.05)),
              "sueltos:", " ".join("%+.0f" % (100 * (np.prod(1 + R[k, yrs == y]) - 1)) for k in ix))
M["info"] = info + new
if "TR" in M: M["TR"]["CESTA"] = np.zeros(len(M["days"]))
pickle.dump(M, open(os.environ.get("OUTM", "mat18c.pkl"), "wb")); print("ok", M["R"].shape)
