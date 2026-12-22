# Banco (22/12/2026 15:05) PAREJA COMO APARTADO: wf_run.py + la pareja ruptura 4h fuera de la bolsa común con SLV del valor (MODO parado = solo caja que sobra tras las entradas del equipo; fijo = antes). Base: (08/12/2026 15:05): paso 2. Simula la bolsa común de forma continua 2019–23 con los equipos formados cada lunes
# (wf_form.py) y los rehace cada K semanas (1 = como ahora, 2, 4, 13, 52). Al rehacer: las operaciones de los que siguen,
# siguen; las de los que salen se cierran pagando el coste (0,08 %). Uso: python3 wf_run.py 365 0
import os, sys, pickle, glob
os.environ.setdefault("KEEPW", "0"); os.environ.setdefault("TOPES", "0.30,0.45,0.60")
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S); sys.path.insert(0, os.path.join(S, "lab", "src"))
import numpy as np, pool, equipos as eq, data as datamod
M = pickle.load(open(os.environ.get("MAT", "mat18.pkl"), "rb"))
days, R, E, P, G, L, info = M["days"], M["R"], M["E"], M["P"], M["G"], M["L"], M["info"]
fxd = {d.date(): v[3] for d, v in datamod.load_csv(os.path.join(S, "loc", "usdc_eur_1d.csv")).items()}
last = fxd[min(fxd)]; lv = []
for d in days: last = fxd.get(d, last); lv.append(last)
lv = np.array(lv); FXR = np.r_[0.0, lv[1:] / lv[:-1] - 1]
SD = np.array([i['side'] if not i['short'] else -1 for i in info])
goal = dict(semanas_en_verde_pct=50, ganancia_minima_anual_pct=10, caida_maxima_pct=25)
ok = lambda s: not eq.fails(s, goal)
COSTE, MAXD = pool.COSTE, int(os.environ.get('MAXD','7'))
YRS = [2019, 2020, 2021, 2022, 2023]


JP = [k for k, i in enumerate(info) if i["id"].startswith("par_")][0]
SLV, MODO = float(os.environ.get("SLV", "0")), os.environ.get("MODO", "parado")
WK = {}
def run(F, K, pr, ph=0):
    mons = sorted(F)
    reb = {mons[0]} | set(mons[ph::K])
    N = R.shape[0]
    st, age, done, ent = np.zeros(N), np.zeros(N, int), np.zeros(N, bool), np.zeros(N)
    cash, cur, val, cambios, coste = 100.0, None, [], 0, 0.0
    sp = 0.0
    for t in range(mons[0], len(days)):
        if t in reb and pr in F[t]:
            new = F[t][pr]
            if cur is not None:
                out = [j for j in cur["team"] if j not in new["team"]]
                cambios += len(out)
                for j in out:
                    if st[j] > 0:
                        coste += st[j] * COSTE; cash += st[j] * (1 - COSTE); st[j] = 0; age[j] = 0
                    done[j] = False
            cur = new
        team, prm = cur["team"], cur["prm"]
        cap, rm = prm.get("tope", 0.25), prm.get("rmult", 1.0)
        p, e = P[:, t - 1], E[:, t - 1]
        for j in team:
            if e[j] <= 0.05: done[j] = False
            if st[j] > 0:
                cerro, bloq, plazo = e[j] <= 0.05, p[j] < 0, bool(MAXD and age[j] >= MAXD)
                if plazo and st[j] >= ent[j]: plazo = False  # las que ganan siguen
                if cerro or bloq or plazo:
                    cash += st[j] * (1 - (0.0 if cerro else COSTE)); st[j] = 0.0; age[j] = 0
                    if plazo and not cerro: done[j] = True
        if sp > 0 and E[JP, t - 1] <= 0.05: cash += sp; sp = 0.0
        V = cash + st.sum() + sp
        if SLV > 0 and MODO == "fijo" and sp == 0 and E[JP, t - 1] > 0.05:
            x = min(SLV * V, cash); cash -= x; sp = x
        cand = [j for j in team if st[j] == 0 and e[j] > 0.05 and p[j] > 0 and not done[j]]
        for j in sorted(cand, key=lambda j: -p[j] ** pr * max(G[j, t - 1], 0)):
            lj = L[j, t - 1] if L[j, t - 1] > 0 else 0.05
            want = min(cap, rm * pool.RIESGO[pr] / lj) * V
            x = min(want, cash)
            if x < 0.01 * V: break
            cash -= x; st[j] = x * (1 - COSTE); age[j] = 0; ent[j] = st[j]
        if SLV > 0 and MODO == "parado" and sp == 0 and E[JP, t - 1] > 0.05:
            x = min(SLV * V, cash)
            if x >= 0.01 * V: cash -= x; sp = x
        st *= 1 + R[:, t]
        sp *= 1 + R[JP, t]
        age[st > 0] += 1
        cash *= 1 + FXR[t]
        val.append(cash + st.sum() + sp)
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
    return out, cambios, coste


TOT = {}
for w in sys.argv[1:]:
    F = {}
    for f in glob.glob(f"wf_{w}_*.pkl"): F.update(pickle.load(open(f, "rb")))
    for K, ph in [(1, 0)]:
        res = {pr: run(F, K, pr, ph) for pr in (1, 2, 3)}
        nok = {y: sum(ok(res[pr][0][y]) for pr in res) for y in YRS}
        ret = {y: np.mean([res[pr][0][y]["ret"] for pr in res]) * 100 for y in YRS}
        dd = {y: np.mean([res[pr][0][y]["dd"] for pr in res]) * 100 for y in YRS}
        vd = {y: np.mean([res[pr][0][y]["verde"] for pr in res]) * 100 for y in YRS}
        ms = {y: np.mean([res[pr][0][y]["meses"] for pr in res]) * 12 for y in YRS}
        print(f"{w} SLV={SLV} {MODO} K={K} cumplen {sum(nok.values())}/15 " + " ".join(f"{y}:{nok[y]} {ret[y]:+.1f}% v{vd[y]:.0f} m{ms[y]:.1f} dd{dd[y]:.1f}" for y in YRS), flush=True)
