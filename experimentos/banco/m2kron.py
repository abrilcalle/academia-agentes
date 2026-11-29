# Banco (29/11/2026 10:00): "puerta de Kronos" en el filtro de tendencia del equipo. Parte de mat.pkl (m1_18.py).
# Las operaciones que pasan el filtro van a favor de la tendencia de su mercado. Además se pide que la previsión diaria
# de Kronos para BTC (7 días, 8 caminos; up = parte de caminos que suben, med = mediana) no vaya en contra:
#  base -> como el código · kb -> solo operaciones de BTC, bloquear si up va en contra (< 0,5 compra, > 0,5 corto)
#  ka -> igual con la previsión de BTC para todos los mercados · km -> solo BTC, con el signo de med
#  kf -> solo BTC, bloquear solo si Kronos va claramente en contra (up <= 0,25 compra, >= 0,75 corto)
# Uso: G=kb python3 m2kron.py (escribe mat_kb.pkl); luego MAT=mat_kb.pkl COSTE=0.0008 ENS=post OUT=teams_kb.pkl python3 m2cost.py
import os, sys, pickle, datetime as dt, csv
S = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(S, "lab", "src"))
import numpy as np
import data as datamod
M = pickle.load(open(os.path.join(S, os.environ.get("MAT", "mat.pkl")), "rb"))
days = M["days"]
G = os.environ.get("G", "base")

def closes(a):
    c = datamod.load_csv(os.path.join(S, "loc", a.split("-")[0].lower() + "_1d.csv"))
    ks = sorted(k for k in c if k < dt.datetime(2024, 1, 1))
    return [k.date() for k in ks], np.array([c[k][3] for k in ks], float)

TR = {}
for a in ("BTC-EUR", "ETH-EUR", "XRP-EUR", "SOL-EUR"):
    ds, c = closes(a)
    ma = np.convolve(c, np.ones(50) / 50, "full")[:len(c)]
    t = {}
    for i in range(59, len(c)):
        v = 1 if c[i] > ma[i] else -1
        if (ma[i] - ma[i - 10]) * v <= 0: v = 0
        t[ds[i]] = v
    TR[a] = t

KR = {}
for r in csv.DictReader(open(os.path.join(S, "lab", "data", "kronos_1d_kronos-small_c120_h7.csv"))):
    try: KR[dt.date.fromisoformat(r["ts"][:10])] = (float(r["med"]), float(r["up"]))
    except Exception: pass

P = M["P"].copy(); nb = nbl = nbs = 0
for j, inf in enumerate(M["info"]):
    if G == "base": break
    if G != "ka" and inf["activo"] != "BTC-EUR": continue
    tr = TR[inf["activo"]]
    for k_, d in enumerate(days):
        if P[j, k_] <= 0: continue
        s = tr.get(d); kv = KR.get(d)   # previsión del propio día (cierre): se usa al día siguiente, como el filtro
        if not s or kv is None: continue
        med, up = kv
        if G in ("kb", "ka"): bad = (up < 0.5) if s > 0 else (up > 0.5)
        elif G == "km": bad = (med < 0) if s > 0 else (med > 0)
        elif G == "kf": bad = (up <= 0.25) if s > 0 else (up >= 0.75)
        else: raise SystemExit(G)
        if bad:
            P[j, k_] = -1.0; nb += 1
            if s > 0: nbl += 1
            else: nbs += 1
print(G, "bloqueadas de más", nb, "(compras", nbl, "cortos", nbs, ") de", int((M["P"] > 0).sum()), "con dinero", flush=True)
M = dict(M); M["P"] = P
pickle.dump(M, open(os.path.join(S, f"mat_{G}.pkl"), "wb"))
