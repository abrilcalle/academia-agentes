# Banco 29/12/2026 15:05: CORTO DE COBERTURA. Igual que wf_run.py, pero cuando el equipo tiene compras abiertas en un
# mercado y salta una señal de peligro al cierre del día t-1, se abre un corto de cobertura de h × lo comprado (mismo
# mercado "mkt" o BTC para todo "btc") durante el día t (o t+1 con LAG=1). Coste: 0,08 % por lado sobre el cambio del
# corto + interés 0,0023 %/h. Las operaciones de los agentes no se tocan. Uso: python3 wf_hedge.py <ventana>
import os, sys, pickle, glob, itertools
os.environ.setdefault("KEEPW", "0"); os.environ.setdefault("TOPES", "0.30,0.45,0.60")
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S); sys.path.insert(0, os.path.join(S, "lab", "src"))
import numpy as np, pool, equipos as eq, data as datamod
M = pickle.load(open(os.environ.get("MAT", "mat_h.pkl"), "rb"))
days, R, E, P, G, L, info = M["days"], M["R"], M["E"], M["P"], M["G"], M["L"], M["info"]
fxd = {d.date(): v[3] for d, v in datamod.load_csv(os.path.join(S, "loc", "usdc_eur_1d.csv")).items()}
last = fxd[min(fxd)]; lv = []
for d in days: last = fxd.get(d, last); lv.append(last)
lv = np.array(lv); FXR = np.r_[0.0, lv[1:] / lv[:-1] - 1]
SD = np.array([i.get('side', 1) if not i['short'] else -1 for i in info])
ACT = sorted({i["activo"] for i in info}); AI = np.array([ACT.index(i["activo"]) for i in info])
FN = {"BTC-EUR": "btc", "ETH-EUR": "eth", "SOL-EUR": "sol", "XRP-EUR": "xrp", "PAXG-EUR": "paxg"}
CL = np.full((len(ACT), len(days)), np.nan)
for k, a in enumerate(ACT):
    dd_ = {d.date(): v[3] for d, v in datamod.load_csv(os.path.join(S, "loc", FN[a] + "_1d.csv")).items()}
    lastp = np.nan
    for t, d in enumerate(days):
        lastp = dd_.get(d, lastp); CL[k, t] = lastp / lv[t] if a != "PAXG-EUR" else lastp
RM = np.zeros_like(CL); RM[:, 1:] = np.nan_to_num(CL[:, 1:] / CL[:, :-1] - 1)
# dirección de los agentes de los dos lados: signo deducido de su resultado frente al mercado ese día
DIR = np.where(SD[:, None] != 0, np.sign(SD)[:, None], np.sign(R) * np.sign(RM[AI]))
DIR[np.isnan(DIR)] = 0
BTC = ACT.index("BTC-EUR")


def sig_table():
    T = {}
    for k in range(len(ACT)):
        c = CL[k]; n = len(c)
        sma20 = np.array([np.nanmean(c[max(0, t - 19):t + 1]) for t in range(n)])
        lo10 = np.array([np.nanmin(c[max(0, t - 10):t]) if t >= 10 else np.nan for t in range(n)])
        r1 = np.r_[np.nan, c[1:] / c[:-1] - 1]; r3 = np.r_[[np.nan] * 3, c[3:] / c[:-3] - 1]
        T[(k, "bajo_media20")] = c < sma20
        T[(k, "minimo10")] = c < lo10
        T[(k, "cae1d_3")] = r1 < -0.03
        T[(k, "cae3d_5")] = r3 < -0.05
        T[(k, "cae1d_3_bajo20")] = (r1 < -0.03) & (c < sma20)
    return T


SIG = sig_table()
goal = dict(semanas_en_verde_pct=50, ganancia_minima_anual_pct=10, caida_maxima_pct=25)
ok = lambda s: not eq.fails(s, goal)
COSTE, MAXD = pool.COSTE, int(os.environ.get('MAXD', '4'))
INT_D = 0.000023 * 24
YRS = [2019, 2020, 2021, 2022, 2023]
LAG = int(os.environ.get("LAG", "0"))


def run(F, K, pr, ph, hed):
    sig, modo, h = hed if hed else (None, None, 0)
    mons = sorted(F)
    reb = {mons[0]} | set(mons[ph::K])
    N = R.shape[0]
    st, age, done, ent = np.zeros(N), np.zeros(N, int), np.zeros(N, bool), np.zeros(N)
    cash, cur, val = 100.0, None, []
    hpos = np.zeros(len(ACT)); vmax = []; nh = 0
    for t in range(mons[0], len(days)):
        if t in reb and pr in F[t]:
            new = F[t][pr]
            if cur is not None:
                for j in [j for j in cur["team"] if j not in new["team"]]:
                    if st[j] > 0: cash += st[j] * (1 - COSTE); st[j] = 0; age[j] = 0
                    done[j] = False
            cur = new
        team, prm = cur["team"], cur["prm"]
        cap, rm = prm.get("tope", 0.25), prm.get("rmult", 1.0)
        p, e = P[:, t - 1], E[:, t - 1]
        for j in team:
            if e[j] <= 0.05: done[j] = False
            if st[j] > 0:
                cerro, bloq, plazo = e[j] <= 0.05, p[j] < 0, bool(MAXD and age[j] >= MAXD)
                if plazo and st[j] >= ent[j]: plazo = False
                if cerro or bloq or plazo:
                    cash += st[j] * (1 - (0.0 if cerro else COSTE)); st[j] = 0.0; age[j] = 0
                    if plazo and not cerro: done[j] = True
        V = cash + st.sum()
        cand = [j for j in team if st[j] == 0 and e[j] > 0.05 and p[j] > 0 and not done[j]]
        for j in sorted(cand, key=lambda j: -p[j] ** pr * max(G[j, t - 1], 0)):
            lj = L[j, t - 1] if L[j, t - 1] > 0 else 0.05
            want = min(cap, rm * pool.RIESGO[pr] / lj) * V
            x = min(want, cash)
            if x < 0.01 * V: break
            cash -= x; st[j] = x * (1 - COSTE); age[j] = 0; ent[j] = st[j]
        # cobertura para el día t: lo comprado (neto) por mercado al cierre de t-1 y la señal de t-1-LAG
        newh = np.zeros(len(ACT))
        if h > 0:
            tt = t - 1 - LAG
            net = np.array([sum(st[j] * DIR[j, t - 1] for j in team if st[j] > 0 and AI[j] == k) for k in range(len(ACT))])
            if modo == "mkt":
                for k in range(len(ACT)):
                    if ACT[k] != "PAXG-EUR" and net[k] > 0 and SIG[(k, sig)][tt]: newh[k] = h * net[k]
            elif modo == "btc":
                tot = sum(net[k] for k in range(len(ACT)) if ACT[k] != "PAXG-EUR" and net[k] > 0)
                if tot > 0 and SIG[(BTC, sig)][tt]: newh[BTC] = h * tot
            elif modo == "equipo":  # el valor del equipo cae > 3 % desde su máximo de 10 días
                if len(vmax) >= 10 and vmax[-1 - LAG] < 0.97 * max(vmax[-10 - LAG:len(vmax) - LAG]):
                    for k in range(len(ACT)):
                        if ACT[k] != "PAXG-EUR" and net[k] > 0: newh[k] = h * net[k]
        cash -= np.abs(newh - hpos).sum() * COSTE
        hpos = newh; nh += (hpos.sum() > 0)
        cash += (-hpos * RM[:, t]).sum() - hpos.sum() * INT_D
        st *= 1 + R[:, t]
        age[st > 0] += 1
        cash *= 1 + FXR[t]
        val.append(cash + st.sum()); vmax.append(val[-1])
    val = np.array(val); dd = days[mons[0]:]
    out = {}
    for y in YRS:
        ix = [k for k, d in enumerate(dd) if d.year == y]
        base = val[ix[0] - 1] if ix[0] else 100.0
        out[y] = eq.stats(dd[ix[0]:ix[-1] + 1], val[ix] / base * 100)
        mm = {}
        for k in ix: mm[dd[k].month] = val[k]
        prev, pos = base, 0
        for m in sorted(mm): pos += mm[m] > prev; prev = mm[m]
        out[y]["meses"] = pos / len(mm)
    return out, nh


w = sys.argv[1]
F = {}
for f in glob.glob(f"wf_{w}_[0-9].pkl"): F.update(pickle.load(open(f, "rb")))
HEDS = [None] + [(s, m, h) for m in ("mkt", "btc") for s in ("bajo_media20", "minimo10", "cae1d_3", "cae3d_5", "cae1d_3_bajo20") for h in (0.5, 1.0)] \
       + [(None, "equipo", 0.5), (None, "equipo", 1.0)]
RES = {}
for hed in HEDS:
    rows = [(K, ph, pr, run(F, K, pr, ph, hed)) for K, ph in [(1, 0), (2, 0), (2, 1), (3, 0), (3, 1), (3, 2)] for pr in (1, 2, 3)]
    RES[hed] = rows
    nok = {y: sum(ok(r[3][0][y]) for r in rows) for y in YRS}
    f = lambda y, k: np.mean([r[3][0][y][k] for r in rows]) * (12 if k == "meses" else 100)
    print(f"{str(hed):40s} cumplen {sum(nok.values())}/90 dias_cob {np.mean([r[3][1] for r in rows]):.0f} " +
          " ".join(f"{y}:{nok[y]} {f(y,'ret'):+.0f}% v{f(y,'verde'):.0f} m{f(y,'meses'):.1f} dd{f(y,'dd'):.0f}" for y in YRS), flush=True)
pickle.dump(RES, open(f"hedge_{w}_lag{LAG}.pkl", "wb"))
