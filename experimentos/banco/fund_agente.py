# Banco (02/12/2026 15:00): fase 3 con el agente "financiación negativa". Añade a mat.pkl filas de agentes que compran
# BTC/ETH al cierre del día si la financiación del perpetuo de ese día (suma Deribit horaria, media con Binance) es < 0
# y mantienen H días (se renueva si sigue). R = rentabilidad diaria de su propio dinero (coste 0,08 % por lado),
# E = exposición al cierre, P = acierto de sus operaciones pasadas ((ganadas+1)/(n+2)), G/L = ganancia/pérdida media.
# FILT=1 aplica el filtro de tendencia del equipo (P = BLOQUEADO si va contra la tendencia de 50 días); FILT=0 no.
# Uso: FILT=0 HS=1,2 ACT=btc,eth OUTM=mat_f0.pkl python fund_agente.py
import os, sys, pickle
S = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(S, "lab", "src"))
import numpy as np, pandas as pd
import equipos as eq
M = pickle.load(open(os.path.join(S, os.environ.get("MAT", "mat.pkl")), "rb"))
days = M["days"]; T = len(days)
idx = pd.DatetimeIndex(pd.to_datetime([str(d) for d in days]))
EXT = os.path.join(S, "loc", "externo")
FILT = os.environ.get("FILT", "1") == "1"
HS = [int(h) for h in os.environ.get("HS", "1,2").split(",")]
ACT = os.environ.get("ACT", "btc,eth").split(",")
SIDE = os.environ.get("SIDE", "neg")   # neg: compra si f<0 ; alta: corto si f > percentil 90 (espejo)
COST = 0.0008

def funding(a):
    out = []
    for src in ("binance", "deribit"):
        p = os.path.join(EXT, f"funding_{src}_{a}.csv")
        if os.path.exists(p):
            f = pd.read_csv(p); f["ts"] = pd.to_datetime(f["ts"], errors="coerce")
            out.append(f.dropna().set_index("ts")["rate"].astype(float).resample("1D").sum(min_count=1))
    return pd.concat(out, axis=1).mean(axis=1).reindex(idx)

def close(a):
    d = pd.read_csv(os.path.join(S, "loc", f"{a}_1d.csv")); d["ts"] = pd.to_datetime(d["ts"])
    return d.set_index("ts")["close"].reindex(idx).ffill()

rows = {k: [] for k in ("R", "E", "P", "G", "L")}; info = []
for a in ACT:
    f = funding(a); c = close(a); r = c.pct_change().fillna(0).values
    ma = c.rolling(eq.TENDENCIA_DIAS).mean().values
    tend = np.where(c.values > ma, 1, -1) * ((ma - np.r_[np.full(eq.TENDENCIA_PENDIENTE, np.nan), ma[:-eq.TENDENCIA_PENDIENTE]]) * np.where(c.values > ma, 1, -1) > 0)
    if SIDE == "neg":
        sig = (f < 0).fillna(False).values; sgn = 1
    else:
        thr = f.expanding(180).quantile(0.9).shift(1)
        sig = (f > thr).fillna(False).values; sgn = -1
    for H in HS:
        w = np.zeros(T); left = 0
        for i in range(T):
            w[i] = 1.0 if left > 0 else 0.0
            left = max(left - 1, 0)
            if sig[i]: left = H
        R = sgn * w * r - np.abs(np.diff(np.r_[0, w])) * COST
        if sgn < 0: R -= w * 0.0003   # interés del préstamo del corto (aprox. 0,03 %/día)
        E = np.r_[w[1:], 0]
        P = np.zeros(T); G = np.zeros(T); L = np.zeros(T)
        trades = []; ent = None; acc = 1.0
        for k in range(T):
            if w[k] and ent is None: ent = k; acc = 1.0
            if w[k]: acc *= 1 + R[k]
            if ent is not None and (k + 1 >= T or not w[k + 1]):
                trades.append((k, acc - 1)); ent = None
            if E[k] > 0:  # operación abierta al cierre del día k
                past = [x for (kk, x) in trades if kk < k]
                p = (sum(x > 0 for x in past) + 1) / (len(past) + 2)
                gw = [x for x in past if x > 0]; gl = [-x for x in past if x < 0]
                P[k] = p; G[k] = np.mean(gw) if gw else 0.02; L[k] = np.mean(gl) if gl else 0.02
                if FILT and tend[k] * sgn <= 0: P[k] = eq.BLOQUEADO
        for kk, v in (("R", R), ("E", E), ("P", P), ("G", G), ("L", L)): rows[kk].append(v)
        info.append(dict(id=f"fund_{SIDE}_{a}_{H}", name=f"Fin{a.upper()}{H}", activo=f"{a.upper()}-EUR", short=sgn < 0))
        yr = {y: float(np.prod(1 + R[[d.year == y for d in days]]) - 1) for y in range(2019, 2024)}
        print(info[-1]["id"], {y: round(v * 100) for y, v in yr.items()}, "en juego", round(E.mean() * 100), "% abiertas bloqueadas",
              round(100 * np.mean(P[E > 0] < 0)) if (E > 0).any() else 0, flush=True)
N = dict(M)
for kk in rows: N[kk] = np.vstack([M[kk], np.array(rows[kk])])
N["info"] = M["info"] + info
pickle.dump(N, open(os.path.join(S, os.environ.get("OUTM", "mat_f.pkl")), "wb"))
print("ok", N["R"].shape)
