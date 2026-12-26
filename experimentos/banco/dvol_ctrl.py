import numpy as np, dvol_prev as D, io, contextlib
# control: mismas señales desplazadas en el tiempo (circular, ≥ 120 días) -> ¿cuántas "pasan" por azar?
rng = np.random.default_rng(11)
def cuenta(shift):
    n = 0
    for a in ("btc","eth","sol","xrp"):
        src = a if a in D.dv else "btc"
        d, c, v, rv = D.serie(a, src); S = D.senales(d, c, v, rv)
        for H in (3,7,14):
            base = {l: D.per_year(d, D.trades(np.ones(len(c),bool), c, H, 1, l)) for l in (1,-1)}
            for nm, sg in S.items():
                sg = np.nan_to_num(sg.astype(float)).astype(bool)
                if shift: sg = np.roll(sg, shift)
                for l in (1,-1):
                    ex = {}
                    for lag in (1,2):
                        tr = D.per_year(d, D.trades(sg, c, H, lag, l))
                        ex[lag] = [(np.mean(tr[y])-np.mean(base[l].get(y,[0])) if len(tr.get(y,[])) else np.nan, len(tr.get(y,[]))) for y in D.YRS]
                    ok = all(e==e and e>0 and k>=3 for e,k in ex[1][:3]) and all(e==e and e>0 for e,k in ex[2][1:3])
                    n += ok
    return n
print("real", cuenta(0))
r = [cuenta(int(rng.integers(120, 900))) for _ in range(40)]
print("azar media %.1f, p90 %.0f, max %d, P(>=real) %.2f" % (np.mean(r), np.percentile(r,90), max(r), np.mean(np.array(r)>=cuenta(0))))
