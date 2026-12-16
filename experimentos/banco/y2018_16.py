# 16/12: equipos formados a fecha (ventana de 3 años, sin 2018) simulados en 2018 con la bolsa: base frente a arreglo
import os, sys, pickle, numpy as np, datetime as dt
os.environ.setdefault("KEEPW", "0"); os.environ.setdefault("TOPES", "0.30,0.45,0.60")
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S); sys.path.insert(0, os.path.join(S, "lab", "src"))
import pool, equipos as eq, data as datamod
goal = dict(semanas_en_verde_pct=50, ganancia_minima_anual_pct=10, caida_maxima_pct=25)
for v in sys.argv[1:]:
    M = pickle.load(open(f"mat_{v}.pkl", "rb")); F = pickle.load(open(f"wf_{v}_0.pkl", "rb"))
    days = M["days"]; s = slice(0, [k for k, d in enumerate(days) if d.year == 2019][0])
    fxd = {d.date(): x[3] for d, x in datamod.load_csv(os.path.join(S, "loc", "usdc_eur_1d.csv")).items()}
    last = fxd[min(fxd)]; lv = []
    for d in days: last = fxd.get(d, last); lv.append(last)
    lv = np.array(lv); FXR = np.r_[0.0, lv[1:] / lv[:-1] - 1]
    SD = np.array([i['side'] if not i['short'] else -1 for i in M["info"]])
    res = []
    for k in sorted(F):
        if days[k].year < 2022: continue
        for pr, t in F[k].items():
            tm = t["team"]
            val, _ = pool.simulate_pool(M["R"][tm, s], M["E"][tm, s], M["P"][tm, s], M["G"][tm, s], pr, t["prm"], L=M["L"][tm, s], fx=FXR[s], maxd=4, sd=SD[tm])
            st = eq.stats(days[s], val); res.append(st)
    print(v, "2018 (equipos formados 2022–23):", len(res), "cumplen", sum(not eq.fails(x, goal) for x in res),
          "rent media %+.1f%%" % (100*np.mean([x["ret"] for x in res])), "semanas verdes %.0f%%" % (100*np.mean([x["verde"] for x in res])), "caída %.0f%%" % (100*np.mean([x["dd"] for x in res])))
