"""Fase 2b (30/11/2026 21:00): META-ETIQUETADO CON ÁRBOLES sobre las entradas de los agentes examinados.
- Regla principal: cada vez que un agente examinado abre operación (exposición al cierre pasa de 0 a >0) en un activo,
  se propone una operación CORTA en ese activo y en su lado (alza o corto): entrar al cierre de ese día (USDC),
  triple barrera (objetivo/stop = k*vol20*sqrt(h), tiempo h días; si se tocan las dos el mismo día, cuenta el stop),
  coste 0,10 % ida y vuelta (+0,0023 %/h de financiación en cortos).
- Modelo secundario (HistGradientBoosting) decide si se hace: señales del agente (P, G, L, rentab. propia 20 d, lado),
  del consenso (cuántos agentes abren / están dentro en el mismo activo y lado) y del mercado (todo "a favor" del lado).
- Elección de (h, k, umbral) SOLO con validación cruzada por años 2019/2020/2021 con purga de 10 días.
- Modelo final con 2018-21 (hasta 10 días antes de 2022); se mide en 2022 y 2023: por operación, sin solapar por activo,
  y cartera de 100 € con una ranura por activo (E/4 del saldo). Comparación con "hacer todas las propuestas" (la regla sola)
  y con un CONTROL de azar (mismo proceso con etiquetas barajadas por bloques de 30 días dentro del entreno).
Uso: python3 meta_arb.py   (en la carpeta con mat.pkl y loc/)
"""
import os, sys, pickle, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
S = os.path.dirname(os.path.abspath(__file__))
M = pickle.load(open(os.path.join(S, "mat.pkl"), "rb"))
days = pd.DatetimeIndex(pd.to_datetime(M["days"])); R, E, P, G, L, info = M["R"], M["E"], M["P"], M["G"], M["L"], M["info"]
n, T = R.shape
COST = 0.001; FUND = 0.000023 * 24
CTRL = int(os.environ.get("CTRL", "0"))
ACT = {"BTC-EUR": "btc", "ETH-EUR": "eth", "SOL-EUR": "sol", "XRP-EUR": "xrp"}

def load(f):
    df = pd.read_csv(os.path.join(S, "loc", f), parse_dates=["ts"]).set_index("ts")
    return df[~df.index.duplicated()]
fx = load("usdc_eur_1d.csv")["close"].reindex(days).ffill()
PX = {}
for a, f in ACT.items():
    d = load(f + "_1d.csv").reindex(days)
    for c in ("open", "high", "low", "close"):
        d[c] = d[c] / fx
    PX[a] = d

def mfeats(a):
    c = PX[a]["close"]; r = np.log(c).diff(); v = r.rolling(20).std()
    X = pd.DataFrame(index=days)
    for k in (1, 3, 7, 14, 30):
        X[f"r{k}"] = np.log(c).diff(k) / (v * np.sqrt(k))
    X["volrel"] = v / r.rolling(250, min_periods=120).std()
    X["d50"] = c / c.rolling(50).mean() - 1; X["d200"] = c / c.rolling(200, min_periods=120).mean() - 1
    hi = PX[a]["high"].rolling(20).max(); lo = PX[a]["low"].rolling(20).min()
    X["rng20"] = (c - lo) / (hi - lo) - 0.5
    X["dia"] = days.dayofweek
    return X, v
MF = {a: mfeats(a) for a in ACT}
BT = MF["BTC-EUR"][0]

def barrier(a, side, h, k):
    p = PX[a]; c, hi, lo = p["close"].values, p["high"].values, p["low"].values; v = MF[a][1].values
    out = np.full(T, np.nan); dur = np.full(T, np.nan)
    for t in range(T - h):
        if not (np.isfinite(c[t]) and np.isfinite(v[t])): continue
        w = k * v[t] * np.sqrt(h); res = None
        for j in range(1, h + 1):
            if not np.isfinite(lo[t + j]): break
            up, dn = hi[t + j] / c[t] - 1, lo[t + j] / c[t] - 1
            if side > 0:
                if dn <= -w: res = (-w, j); break
                if up >= w: res = (w, j); break
            else:
                if up >= w: res = (-w, j); break
                if dn <= -w: res = (w, j); break
        if res is None:
            if not np.isfinite(c[t + h]): continue
            res = (side * (c[t + h] / c[t] - 1), h)
        out[t] = res[0] - COST - (FUND * res[1] if side < 0 else 0); dur[t] = res[1]
    return out, dur

# ---- eventos: aperturas de los agentes
cumR = np.cumsum(np.log1p(np.clip(R, -0.99, None)), axis=1)
sgn = np.array([-1.0 if i["short"] else 1.0 for i in info]); act = np.array([i["activo"] for i in info])
inn = E > 0
ev = []
for j in range(n):
    if act[j] not in ACT: continue
    op = np.where(inn[j, 1:] & ~inn[j, :-1])[0] + 1
    for t in op:
        if t < 30: continue
        ev.append((j, t))
ev = np.array(ev)
print(len(ev), "aperturas de", n, "agentes", flush=True)
# consenso por (activo, lado, día)
cons_open, cons_in = {}, {}
for a in ACT:
    for s in (1.0, -1.0):
        m = (act == a) & (sgn == s)
        cons_in[(a, s)] = inn[m].sum(0)
        cons_open[(a, s)] = (inn[m, 1:] & ~inn[m, :-1]).sum(0)
        cons_open[(a, s)] = np.r_[0, cons_open[(a, s)]]
nag = {a: (act == a).sum() for a in ACT}
rows = []
for j, t in ev:
    a, s = act[j], sgn[j]; X = MF[a][0].iloc[t]
    r = dict(t=days[t], ti=t, act=a, side=s, P=P[j, t], G=G[j, t], L=L[j, t], own20=cumR[j, t] - cumR[j, t - 20],
             nopen=cons_open[(a, s)][t], nin=cons_in[(a, s)][t] / nag[a], nopp=cons_in[(a, -s)][t] / nag[a], lado=s)
    for c in ("r1", "r3", "r7", "r14", "r30", "d50", "d200", "rng20"):
        r[c] = s * X[c]
    r["volrel"] = X["volrel"]; r["dia"] = X["dia"]
    r["btc7"] = s * BT["r7"].iloc[t]; r["btc30"] = s * BT["r30"].iloc[t]; r["btcd50"] = s * BT["d50"].iloc[t]
    r["es_" + ACT[a]] = 1.0
    rows.append(r)
EV = pd.DataFrame(rows).fillna({"es_btc": 0, "es_eth": 0, "es_sol": 0, "es_xrp": 0})
FC = [c for c in EV.columns if c not in ("t", "ti", "act", "side")]
EV = EV[EV[FC].notna().all(axis=1)].reset_index(drop=True)
print("eventos con señales completas:", len(EV), "· por año:", EV.t.dt.year.value_counts().sort_index().to_dict(), flush=True)

HS = [2, 3, 4]; KS = [1.0, 1.5, 2.0]; THS = [0.5, 0.55, 0.6, 0.65]
TR_END = pd.Timestamp("2021-12-31") - pd.Timedelta(days=10)
BAR = {}
for h in HS:
    for k in KS:
        for a in ACT:
            for s in (1.0, -1.0):
                BAR[(h, k, a, s)] = barrier(a, s, h, k)

def labels(h, k):
    ret = np.array([BAR[(h, k, a, s)][0][t] for a, s, t in zip(EV.act, EV.side, EV.ti)])
    dur = np.array([BAR[(h, k, a, s)][1][t] for a, s, t in zip(EV.act, EV.side, EV.ti)])
    return ret, dur

def shuffle_blocks(y, t, seed=0):
    rng = np.random.default_rng(seed); blk = ((t - t.min()).dt.days // 30).values
    ub = np.unique(blk); perm = dict(zip(ub, rng.permutation(ub)))
    # cada bloque recibe las etiquetas de otro bloque (remuestreo con la misma longitud)
    y2 = y.copy()
    for b in ub:
        src = np.where(blk == perm[b])[0]; dst = np.where(blk == b)[0]
        y2[dst] = rng.choice(y[src], len(dst)) if len(src) else y[dst]
    return y2

def model():
    return HistGradientBoostingClassifier(max_depth=3, max_iter=150, learning_rate=0.05, min_samples_leaf=80, random_state=0)

def pick(df, p, th, dur):
    """por (activo, día) la propuesta con más nota que pase el umbral; sin solapar dentro de un activo"""
    d = df.assign(p=p, dur=dur)
    d = d[d.p > th].sort_values("p", ascending=False).drop_duplicates(["act", "ti"]).sort_values("ti")
    keep = []; nxt = {}
    for i, r in d.iterrows():
        if r.ti >= nxt.get(r.act, -1):
            keep.append(i); nxt[r.act] = r.ti + int(r.dur)
    return d.loc[keep]

res_cv = {}
for h in HS:
    for k in KS:
        ret, dur = labels(h, k); ok = np.isfinite(ret)
        y = (ret > 0).astype(int)
        out = {th: [] for th in THS}
        for yv in (2019, 2020, 2021):
            lo_, hi_ = pd.Timestamp(f"{yv}-01-01") - pd.Timedelta(days=10), pd.Timestamp(f"{yv}-12-31") + pd.Timedelta(days=10)
            fi = ok & (EV.t <= TR_END).values & ((EV.t < lo_) | (EV.t > hi_)).values
            te = ok & (EV.t.dt.year == yv).values
            yt = y[fi] if not CTRL else shuffle_blocks(y[fi], EV.t[fi], CTRL)
            m = model().fit(EV.loc[fi, FC], yt); p = m.predict_proba(EV.loc[te, FC])[:, 1]
            sub = EV[te].assign(ret=ret[te])
            for th in THS:
                out[th].append(pick(sub, p, th, dur[te]).ret.values)
        for th in THS:
            v = np.concatenate(out[th])
            res_cv[(h, k, th)] = (v.sum(), v.mean() if len(v) else np.nan, len(v), (v > 0).mean() if len(v) else np.nan)
best = max(res_cv, key=lambda q: res_cv[q][0] if res_cv[q][2] >= 150 else -9)
print("CV 2019-21 (suma / media / nº / acierto) mejores:")
for q in sorted(res_cv, key=lambda q: -res_cv[q][0])[:6]:
    sm, mn, nn, ac = res_cv[q]; print(f"  h={q[0]} k={q[1]} th={q[2]}: suma {sm*100:+.0f} % · media {mn*100:+.2f} % · {nn} · {ac*100:.1f} %")
h, k, th = best
print(f"ELEGIDO (solo con CV 2019-21): h={h} k={k} umbral={th}", flush=True)
ret, dur = labels(h, k); ok = np.isfinite(ret); y = (ret > 0).astype(int)
tr = ok & (EV.t >= "2018-03-01").values & (EV.t <= TR_END).values
yt = y[tr] if not CTRL else shuffle_blocks(y[tr], EV.t[tr], CTRL)
m = model().fit(EV.loc[tr, FC], yt)
EVo = EV.assign(ret=ret, dur=dur)

def cartera(sel, E_, y0, y1):
    dd = days[(days >= y0) & (days <= y1)]; cash = 100.0; pos = {}; curve = []
    sel = sel.set_index(["ti", "act"])
    for d in dd:
        t = days.get_loc(d)
        for a in list(pos):
            if pos[a]["fin"] <= t:
                cash += pos[a]["inv"] * (1 + pos[a]["ret"]); del pos[a]
        eqv = cash + sum(p_["inv"] * (1 + p_["side"] * (PX[a_]["close"].iloc[t] / p_["c0"] - 1)) for a_, p_ in pos.items())
        for a in ACT:
            if a in pos or (t, a) not in sel.index: continue
            r = sel.loc[(t, a)]
            if isinstance(r, pd.DataFrame): r = r.iloc[0]
            inv = min(eqv * E_ / 4, cash)
            if inv <= 0: continue
            cash -= inv; pos[a] = dict(inv=inv, ret=float(r.ret), fin=t + int(r.dur), c0=PX[a]["close"].iloc[t], side=float(r.side))
        curve.append(eqv)
    cv = pd.Series(curve, index=dd); wk = cv.resample("W").last(); wr = wk.pct_change().dropna()
    return cv.iloc[-1] / 100 - 1, (1 - cv / cv.cummax()).max(), (wr > 0).mean()

for yv in (2022, 2023):
    te = ok & (EVo.t.dt.year == yv).values
    sub = EVo[te]; p = m.predict_proba(sub[FC])[:, 1]
    sel = pick(sub.drop(columns=["dur"]), p, th, sub.dur.values)
    allp = pick(sub.drop(columns=["dur"]), np.ones(len(sub)), 0.5, sub.dur.values)  # la regla sola: todas las propuestas
    auc_ = None
    try:
        from sklearn.metrics import roc_auc_score; auc_ = roc_auc_score(y[te], p)
    except Exception: pass
    line = f"{yv}: AUC {auc_:.3f} | meta {len(sel)} ops acierto {(sel.ret>0).mean()*100:.1f} % media {sel.ret.mean()*100:+.2f} % | todas {len(allp)} ops {(allp.ret>0).mean()*100:.1f} % media {allp.ret.mean()*100:+.2f} %"
    for E_ in (0.3, 0.5, 1.0):
        g, mdd, wk = cartera(sel, E_, pd.Timestamp(f"{yv}-01-01"), pd.Timestamp(f"{yv}-12-31"))
        g2, mdd2, wk2 = cartera(allp, E_, pd.Timestamp(f"{yv}-01-01"), pd.Timestamp(f"{yv}-12-31"))
        line += f"\n    E={E_:.0%}: meta {g*100:+.1f} % (caída {mdd*100:.0f} %, semanas {wk*100:.0f} %) · todas {g2*100:+.1f} % (caída {mdd2*100:.0f} %, semanas {wk2*100:.0f} %)"
    # por lado (solo informar)
    for s, nm in ((1.0, "alza"), (-1.0, "corto")):
        ss = sel[sel.side == s]
        line += f"\n    {nm}: {len(ss)} ops, acierto {(ss.ret>0).mean()*100 if len(ss) else float('nan'):.1f} %, media {ss.ret.mean()*100 if len(ss) else float('nan'):+.2f} %"
    print(line, flush=True)
