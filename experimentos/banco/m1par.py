# Banco (22/12/2026 10:05): añade a la matriz del banco agentes sintéticos «PAREJA RUPTURA 4h» (ruptura del cociente A/B en
# velas de 4 h con volumen de A > V × su media de N velas → comprar A con la mitad y vender B en corto con la otra mitad
# H días; regla elegida SOLO con 2018-21 el 21/12 21:05: N 90, V 3, H 5, sin stop). Entrada una vela (4 h) tarde.
# GROUP=uno  → un solo agente con hasta K operaciones a la vez (cada una 1/K de su dinero), las 12 parejas.
# GROUP=lado → 4 agentes, uno por cripto comprada (A), una operación a la vez, frente a cualquiera de las otras 3.
# P = acierto histórico (Laplace) de sus operaciones cerradas; G = ganancia media; L = pérdida media (para el tamaño).
# Nunca bloqueado por el filtro de tendencia (neutral al mercado). Mercado propio «PAR-…» (no ocupa sitio de BTC/ETH…).
# Uso: MAT=mat22b.pkl OUTM=mat22p.pkl GROUP=uno K=3 python3 m1par.py
import os, sys, pickle, datetime as dt, itertools
import numpy as np, pandas as pd
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
import ruptura_agente as RA
N, V, H = int(os.environ.get("N", "90")), float(os.environ.get("V", "3")), int(os.environ.get("H", "5"))
DELAY, K, GROUP = int(os.environ.get("DELAY", "1")), int(os.environ.get("K", "3")), os.environ.get("GROUP", "uno")
A4 = ('btc', 'eth', 'xrp', 'sol')
ix = RA.DATA['btc'].index
for a in A4: ix = ix.union(RA.DATA[a].index)
C = {a: RA.DATA[a].close.reindex(ix).ffill().values for a in A4}
VOL = {a: (RA.DATA[a].volume * RA.DATA[a].close).reindex(ix).fillna(0).values for a in A4}
OK = {a: RA.DATA[a].close.reindex(ix).notna().values for a in A4}
SIG = {}
for a, b in itertools.permutations(A4, 2):
    r = C[a] / C[b]
    lvl = pd.Series(r).rolling(N).max().shift(1).values
    vm = pd.Series(VOL[a]).rolling(N).mean().shift(1).values
    with np.errstate(invalid='ignore', divide='ignore'):
        s = (r > lvl) & (VOL[a] / vm > V) & OK[a] & OK[b]
    # solo desde que las dos tienen N velas de historia propia
    st = max(np.argmax(OK[a]), np.argmax(OK[b])) + N
    s[:st] = False
    SIG[(a, b)] = s
HB = H * 6
day_of = np.array([t.date() for t in ix])  # la vela de las 20 h cierra el día


def agente(pairs, k_slots):
    """Simula el agente vela a vela. Devuelve por vela: valor, parte en juego; y la lista de operaciones (vela fin, resultado)."""
    T = len(ix); cash = 1.0; opn = []  # (pareja, j0, s0, fin)
    val, inv, trs = np.empty(T), np.empty(T), []
    busy = {p: -1 for p in pairs}
    pend = []  # (vela de entrada, pareja)
    for t in range(T):
        # cierres
        keep = []
        for (p, j0, s0, fin) in opn:
            if t >= fin:
                a, b = p; x = s0 * (1 + 0.5 * (C[a][t] / C[a][j0] - 1) - 0.5 * (C[b][t] / C[b][j0] - 1)) - s0 * 0.5 * RA.SIH * 4 * (t - j0)
                cash += x; trs.append((t, x / s0 - 1))
            else: keep.append((p, j0, s0, fin))
        opn = keep
        eqv = cash + sum(s0 * (1 + 0.5 * (C[p[0]][t] / C[p[0]][j0] - 1) - 0.5 * (C[p[1]][t] / C[p[1]][j0] - 1)) for (p, j0, s0, fin) in opn)
        # entradas pendientes (señal hace DELAY velas)
        for (te, p) in [x for x in pend if x[0] == t]:
            if len(opn) >= k_slots or busy[p] >= t: continue
            s0 = min(eqv / k_slots, cash)
            if s0 <= 1e-9: continue
            cash -= s0; s0 *= 1 - RA.COST
            opn.append((p, t, s0, min(t + HB, T - 1))); busy[p] = t + HB
        pend = [x for x in pend if x[0] > t]
        for p in pairs:
            if SIG[p][t] and busy[p] < t + DELAY and not any(q == p for _, q in pend): pend.append((t + DELAY, p))
        eqv = cash + sum(s0 * (1 + 0.5 * (C[p[0]][t] / C[p[0]][j0] - 1) - 0.5 * (C[p[1]][t] / C[p[1]][j0] - 1)) for (p, j0, s0, fin) in opn)
        val[t] = eqv; inv[t] = (eqv - cash) / eqv if eqv > 0 else 0
    return val, inv, trs


def a_dias(val, inv, trs, days):
    dmap = {}
    for t, d in enumerate(day_of): dmap[d] = t  # última vela de cada día
    ld = [dmap.get(d) for d in days]
    v, e = np.full(len(days), np.nan), np.zeros(len(days))
    for k, t in enumerate(ld):
        if t is not None: v[k], e[k] = val[t], inv[t]
    v = pd.Series(v).ffill().fillna(1.0).values
    R = np.r_[0.0, v[1:] / v[:-1] - 1]
    P, G, L = np.zeros(len(days)), np.zeros(len(days)), np.zeros(len(days))
    tend = np.array([day_of[t] for t, _ in trs]) if trs else np.array([])
    rs = np.array([r for _, r in trs])
    for k, d in enumerate(days):
        if e[k] <= 0.05: continue
        past = rs[tend < d] if len(rs) else rs
        P[k] = (np.sum(past > 0) + 1) / (len(past) + 2)
        w, l = past[past > 0], -past[past < 0]
        G[k] = w.mean() if len(w) else 0.03
        L[k] = l.mean() if len(l) else 0.05
    return R, e, P, G, L


M = pickle.load(open(os.path.join(S, os.environ.get("MAT", "mat22b.pkl")), "rb"))
days = list(M["days"])
groups = {"Pareja ruptura 4h": list(SIG)} if GROUP == "uno" else {f"Pareja {a.upper()} ↑ (4h)": [p for p in SIG if p[0] == a] for a in A4}
rows, info = [], []
for nm, pairs in groups.items():
    val, inv, trs = agente(pairs, K if GROUP == "uno" else 1)
    R, E, P, G, L = a_dias(val, inv, trs, days)
    rows.append((R, E, P, G, L))
    info.append(dict(id="par_" + nm.split()[1].lower(), name=nm, activo="PAR-" + (nm.split()[1] if GROUP != "uno" else "4"), short=False, side=1))
    rr = np.array([r for _, r in trs]); yy = np.array([day_of[t].year for t, _ in trs])
    print(nm, "operaciones", len(trs), " | ".join(f"{y}: rent {100 * (np.prod(1 + R[[i for i, d in enumerate(days) if d.year == y]]) - 1):+.1f} % op {np.sum(yy == y)} acierto {100 * np.mean(rr[yy == y] > 0):.0f} %" for y in range(2018, 2024)), flush=True)
for kk, X in zip("REPGL", zip(*rows)):
    M[kk] = np.vstack([M[kk], np.array(X)])
M["info"] = M["info"] + info
if "TR" in M:
    for i in info: M["TR"][i["activo"]] = np.zeros(len(days))
pickle.dump(M, open(os.path.join(S, os.environ.get("OUTM", "mat22p.pkl")), "wb"))
print("ok", M["R"].shape)
