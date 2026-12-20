# Banco (20/12/2026 10:05): variantes del filtro de tendencia del equipo sobre la matriz cruda mat20r.pkl (m1trend.py).
# base: bloquea si la media de 50 (con pendiente 10) va contra la operación o no hay tendencia clara (como el código).
# h0: sin tendencia clara -> medio tamaño (en contra -> bloqueo). hall: en contra o sin tendencia -> medio tamaño (nunca bloquea).
# mNNh / mNNf: si la tendencia de 50 bloquea pero la tendencia corta (precio sobre la media de NN y esa media a favor en K días)
# va con la operación -> medio tamaño (h) o tamaño entero (f). Uso: VAR=m20h OUTM=mat20_m20h.pkl python3 filtro_var.py
import os, pickle, numpy as np, sys
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(S, "lab", "src"))
import data as datamod
M = pickle.load(open(os.path.join(S, "mat20r.pkl"), "rb"))
days, R, E, P, SG, info, TR = M["days"], M["R"].copy(), M["E"].copy(), M["P"].copy(), M["SG"], M["info"], M["TR"]
fxd = {d.date(): v[3] for d, v in datamod.load_csv(os.path.join(S, "loc", "usdc_eur_1d.csv")).items()}
last = fxd[min(fxd)]; lv = []
for d in days: last = fxd.get(d, last); lv.append(last)
lv = np.array(lv); FXR = np.r_[0.0, lv[1:] / lv[:-1] - 1]
V = os.environ.get("VAR", "base")
FN = {"BTC-EUR": "btc", "ETH-EUR": "eth", "SOL-EUR": "sol", "XRP-EUR": "xrp", "PAXG-EUR": "paxg"}
def short_trend(act, n, k):
    d = datamod.load_csv(os.path.join(S, "loc", FN[act] + "_1d.csv")); ks = sorted(d)
    c = np.array([d[x][3] for x in ks]); ma = np.convolve(c, np.ones(n) / n, "full")[:len(c)]
    out = {}
    for i in range(n - 1 + k, len(c)):
        t = 1 if c[i] > ma[i] else -1
        if (ma[i] - ma[i - k]) * t <= 0: t = 0
        out[ks[i].date()] = t
    return np.array([out.get(x, 0) for x in days])
ST = {}
if V[0] == "m":
    n = int(V[1:-1]); k = {10: 3, 20: 5, 30: 5}[n]
    ST = {a: short_trend(a, n, k) for a in TR}
nb = nh = 0
for j, i in enumerate(info):
    tr = TR[i["activo"]]
    op = (E[j] > 0.05) & (SG[j] != 0)
    against = op & (tr * SG[j] <= 0)
    if V == "base": blk, half = against, np.zeros_like(op)
    elif V == "h0": blk, half = op & (tr * SG[j] < 0), op & (tr == 0)
    elif V == "hall": blk, half = np.zeros_like(op), against
    elif V[0] == "m":
        rel = against & (ST[i["activo"]] * SG[j] > 0)
        blk = against & ~rel
        half = rel if V.endswith("h") else np.zeros_like(op)
    P[j, blk] = -1.0
    if half.any():
        t = np.where(half)[0]; E[j, t] *= 0.5
        t1 = t[t + 1 < len(days)] + 1
        R[j, t1] = 0.5 * R[j, t1] + 0.5 * FXR[t1]
    nb += blk.sum(); nh += half.sum()
M2 = dict(M, R=R, E=E, P=P); M2.pop("SG")
pickle.dump(M2, open(os.environ["OUTM"], "wb")); print(V, "bloqueados", nb, "medio", nh, "relajados f" if V.endswith("f") else "")
