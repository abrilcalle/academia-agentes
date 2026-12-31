# Banco (08/12/2026 15:05): paso 2. Simula la bolsa común de forma continua 2019–23 con los equipos formados cada lunes
# (wf_form.py) y los rehace cada K semanas (1 = como ahora, 2, 4, 13, 52). Al rehacer: las operaciones de los que siguen,
# siguen; las de los que salen se cierran pagando el coste (0,08 %). Uso: python3 wf_run.py 365 0
import os, sys, pickle, glob
os.environ.setdefault("KEEPW", "0"); os.environ.setdefault("TOPES", "0.30,0.45,0.60")
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S); sys.path.insert(0, os.path.join(S, "lab", "src"))
import numpy as np, pool, equipos as eq, data as datamod
import pandas as pd
VOPS = pickle.load(open("vigia_ops.pkl", "rb"))
VAR = {"base": None}
for nm in ("14", "4"):
    for f in (0.05, 0.10):
        VAR[f"m{nm} 1h t.15 r1 f{f:.2f}"] = (VOPS[(nm, 1, 0.15, 1)], f, 0.0)
VAR["m14 1h t.15 r1 f0.05 desl0.5%"] = (VOPS[("14", 1, 0.15, 1)], 0.05, 0.005)
VAR["m14 1h t.12 r1 f0.05"] = (VOPS[("14", 1, 0.12, 1)], 0.05, 0.0)
VAR["m14 1h t.20 r1 f0.05"] = (VOPS[("14", 1, 0.20, 1)], 0.05, 0.0)
VAR["m14 1h t.15 r2 f0.05"] = (VOPS[("14", 1, 0.15, 2)], 0.05, 0.0)
VCAP = 0.30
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


def run(F, K, pr, ph=0, V_=None):
    if V_:
        o, fr, sl = V_; ENT = {}
        for r in o.itertuples(): ENT.setdefault(r.t_in.date(), []).append((r.t_out.date(), r.r - sl))
    abiertas = []
    mons = sorted(F)
    reb = {mons[0]} | set(mons[ph::K])
    N = R.shape[0]
    st, age, done, ent = np.zeros(N), np.zeros(N, int), np.zeros(N, bool), np.zeros(N)
    cash, cur, val, cambios, coste = 100.0, None, [], 0, 0.0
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
        V = cash + st.sum()
        cand = [j for j in team if st[j] == 0 and e[j] > 0.05 and p[j] > 0 and not done[j]]
        for j in sorted(cand, key=lambda j: -p[j] ** pr * max(G[j, t - 1], 0)):
            lj = L[j, t - 1] if L[j, t - 1] > 0 else 0.05
            want = min(cap, rm * pool.RIESGO[pr] / lj) * V
            x = min(want, cash)
            if x < 0.01 * V: break
            cash -= x; st[j] = x * (1 - COSTE); age[j] = 0; ent[j] = st[j]
        if V_:
            for (dout, rr) in ENT.get(days[t], []):
                Vn = cash + st.sum() + sum(a[1] for a in abiertas)
                x = min(fr * Vn, cash, max(VCAP * Vn - sum(a[1] for a in abiertas), 0))
                if x > 0.001 * Vn: cash -= x; abiertas.append((dout, x, rr))
        st *= 1 + R[:, t]
        age[st > 0] += 1
        cash *= 1 + FXR[t]
        if V_:
            sale = [a for a in abiertas if a[0] <= days[t]]; abiertas = [a for a in abiertas if a[0] > days[t]]
            for a in sale: cash += a[1] * (1 + a[2])
        val.append(cash + st.sum() + sum(a[1] for a in abiertas))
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
w = sys.argv[1]
F = {}
for f in glob.glob(f"wf_{w}_*.pkl"): F.update(pickle.load(open(f, "rb")))
print(f"== ventana {w} ({len(F)} lunes)")
K, ph = 1, 0
for nmv, V_ in VAR.items():
  agg = {}
  for K, ph in [(1, 0), (2, 0), (2, 1), (3, 0), (3, 1), (3, 2)]:
    res = {pr: run(F, K, pr, ph, V_) for pr in (1, 2, 3)}
    for pr in res:
        for y in YRS: agg.setdefault(y, []).append(res[pr][0][y])
  print(f"{nmv:32s} cumplen {sum(ok(s) for y in YRS for s in agg[y])}/90 " + " ".join(f"{y}:{sum(ok(s) for s in agg[y])} {100*np.mean([s['ret'] for s in agg[y]]):+.1f}% v{100*np.mean([s['verde'] for s in agg[y]]):.1f} m{12*np.mean([s['meses'] for s in agg[y]]):.1f} dd{100*np.mean([s['dd'] for s in agg[y]]):.1f}" for y in YRS), flush=True)
