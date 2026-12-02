# Banco (02/12/2026 15:00): fase 3, "hueco de financiación". Mismos equipos que la base (teams_base.pkl, reparto medio),
# pero cada día el equipo puede poner hasta X de la cartera, SOLO del dinero que tiene parado, en el agente de
# financiación negativa (BTC y ETH a medias, mantener H días). Sin filtro de tendencia para él (es de rebote).
# Recalcula estadísticas por año y el podio formar->elegir->juzgar como m3x.py.  Uso: python m3sat.py  (mat_f0.pkl, teams_base.pkl)
import os, sys, pickle, itertools
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(S, "lab", "src"))
import numpy as np, equipos as eq, data as datamod
M = pickle.load(open(os.path.join(S, "mat_f0.pkl"), "rb"))
days, R, E, P, G, L, info = M["days"], M["R"], M["E"], M["P"], M["G"], M["L"], M["info"]
fxd = {d.date(): v[3] for d, v in datamod.load_csv(os.path.join(S, "loc", "usdc_eur_1d.csv")).items()}
last = fxd[sorted(fxd)[0]]; lv = []
for d in days:
    last = fxd.get(d, last); lv.append(last)
lv = np.array(lv); FXR = np.r_[0.0, lv[1:] / lv[:-1] - 1]
goal = dict(semanas_en_verde_pct=50, ganancia_minima_anual_pct=10, caida_maxima_pct=25)
YRS = [2019, 2020, 2021, 2022, 2023]
sl = {y: slice(*[[k for k, d in enumerate(days) if d.year == y][i] + i for i in (0, -1)]) for y in YRS}
ALL = list(eq.PARAMS)
fid = {x["id"]: j for j, x in enumerate(info)}
ok = lambda s: not eq.fails(s, goal)
rank = lambda s: s["verde"] + 2 * s["ret"]

import glob, pandas as pd
RET = int(os.environ.get("RETRASO", "0"))
def r_tarde(a):
    fs = sorted(glob.glob(os.path.join(S, "loc", f"{a}_1h", "*.csv")))
    h = pd.concat([pd.read_csv(f) for f in fs]); h["ts"] = pd.to_datetime(h["ts"]); h = h.set_index("ts")["close"]
    p = h[h.index.hour == RET]; p.index = p.index.normalize()
    p = p.reindex(pd.to_datetime([str(d) for d in days])).ffill().values
    return np.r_[p[1:] / p[:-1] - 1, 0.0]
def fondo(H, acts):
    rr = np.zeros(len(days)); ww = np.zeros(len(days))
    for a in acts:
        j = fid[f"fund_neg_{a}_{H}"]
        w = np.r_[0, E[j, :-1]]            # posición durante el día t
        Rj = R[j] if not RET else w * r_tarde(a) - np.abs(np.diff(np.r_[0, w])) * 0.0008
        rr += (Rj - w * FXR) / len(acts); ww += w / len(acts)
    return rr, ww

CACHE = {}
def comp(team, s, pr_):
    key = (tuple(team), s.start, pr_)
    if key in CACHE: return CACHE[key]
    Rt, Et, Pt, Gt, Lt = R[team, s], E[team, s], P[team, s], G[team, s], L[team, s]
    fx = FXR[s]; n, T = Rt.shape; f_prev = np.zeros(n); b = np.empty(T); pa = np.empty(T)
    for t in range(T):
        f = (np.mean([eq.alloc(Pt[:, t - 1], Gt[:, t - 1], pr_, p, Lt[:, t - 1]) for p in ALL], axis=0) if t
             else np.mean([eq.alloc(np.zeros(n), np.zeros(n), pr_, p, None) for p in ALL], axis=0))
        turnover = float(np.sum(np.abs(f - f_prev) * Et[:, t - 1])) if t else 0.0
        idle = max(0.0, 1.0 - float(f.sum()))
        # dinero realmente parado: la parte no repartida + lo repartido a agentes sin operación
        pa[t] = idle + float(np.dot(f, 1 - (Et[:, t - 1] if t else np.zeros(n))))
        b[t] = float(np.dot(f, Rt[:, t])) + idle * fx[t] - turnover * eq.COSTE_REPARTO
        f_prev = f
    CACHE[key] = (b, pa); return b, pa

def sim(team, s, X, fr, pr_):
    b, pa = comp(team, s, pr_)
    val = 100.0 * np.cumprod(1 + b + np.minimum(X, pa) * fr)
    return eq.stats(days[s], val)

base = pickle.load(open(os.path.join(S, "teams_base.pkl"), "rb"))
# H elegido solo con 2019-2021 (BTC+ETH a medias, por su cuenta)
tr = {H: np.prod(1 + fondo(H, ["btc", "eth"])[0][sl[2019].start:sl[2021].stop]) for H in (1, 2)}
H = max(tr, key=tr.get); print("H elegido en 2019-21:", H, {k: round(v, 2) for k, v in tr.items()})
VARS = [(float(x), ["btc", "eth"]) for x in os.environ.get("XS", "0,0.1,0.2,0.3,0.5").split(",")] if os.environ.get("XS") else [(0, ["btc", "eth"])] + [(X, a) for X in (0.1, 0.2, 0.3, 0.5) for a in (["btc", "eth"], ["btc"])]
for X, acts in VARS:
    fr = fondo(H, acts)[0]
    T = {}
    for A in YRS:
        T[A] = []
        for t in base[A]:
            T[A].append(dict(team=t["team"], s={y: sim(t["team"], sl[y], X, fr[sl[y]], t["pr"]) for y in YRS}))
    pares = sum(ok(t["s"][B]) for A in YRS for t in T[A] for B in YRS if B != A)
    res = []
    for A, B, C in itertools.permutations(YRS, 3):
        pod, used = [], []
        for t in sorted(T[A], key=lambda t: (ok(t["s"][B]), rank(t["s"][B])), reverse=True):
            k = sorted(t["team"])
            if k in used: continue
            used.append(k); pod.append(t)
            if len(pod) == 3: break
        res.append((C, pod))
    n_ok = sum(ok(t["s"][C]) for C, p in res for t in p)
    byC = {c: sum(ok(t["s"][c]) for C2, p in res if C2 == c for t in p) for c in YRS}
    pc = {y: sum(ok(t["s"][y]) for A in YRS for t in T[A] if A != y) for y in YRS}
    flat = {c: [t["s"][c] for C2, p in res if C2 == c for t in p] for c in YRS}
    med = lambda k, c: np.median([s[k] for s in flat[c]]) * 100
    print(f"X {X} {'+'.join(acts)}: pares {pares}/1080 | podio {n_ok}/180 {byC} pares por año {pc} | 2022 ret {med('ret',2022):+.0f} verde {med('verde',2022):.0f} caída {med('dd',2022):.0f}"
          f" | 2023 ret {med('ret',2023):+.0f} verde {med('verde',2023):.0f} caída {med('dd',2023):.0f}", flush=True)
