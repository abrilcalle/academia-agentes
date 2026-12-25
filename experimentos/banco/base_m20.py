# 25/12 10:05: "parte mínima fija comprada" cuando el precio supera su media de 20 días (pendiente desde el 22/12).
# Mide el apartado SOLO (sin equipo) por año: A = largo si cierre>media20; B = solo en el hueco que deja el filtro
# del equipo (cierre>media20 y (cierre<media50 o media50 bajando 10 d)); C = A con pendiente de la media20 subiendo 5 d.
# Señal con el cierre del día anterior; variante tarde = un día más de retraso. Coste 0,08 % por cambio.
import os, sys, numpy as np, datetime as dt
sys.path.insert(0, "lab/src"); import data as datamod
C = 0.0008
def serie(s):
    d = datamod.load_csv(f"loc/{s}_1d.csv"); ks = sorted(d)
    return [k.date() for k in ks], np.array([d[k][3] for k in ks])
def ma(x, n):
    o = np.full(len(x), np.nan); cs = np.cumsum(x)
    o[n-1:] = (cs[n-1:] - np.concatenate([[0], cs[:-n]])) / n; return o
res = {}
for s in ("btc", "eth", "sol", "xrp"):
    D, P = serie(s); r = np.concatenate([[0], P[1:]/P[:-1]-1])
    m20, m50 = ma(P, 20), ma(P, 50)
    a = P > m20
    blk = (P < m50) | (m50 < np.roll(m50, 10))
    sig = {"A_m20": a, "B_hueco": a & blk, "C_m20pend": a & (m20 > np.roll(m20, 5)), "H_siempre": np.ones(len(P), bool)}
    for k, v in sig.items():
        for lag, lab in ((1, ""), (2, "_tarde")):
            pos = np.concatenate([np.zeros(lag), v[:-lag].astype(float)])
            pos[np.isnan(np.concatenate([np.full(lag, np.nan), m50[:-lag]]))] = 0
            ch = np.abs(np.diff(np.concatenate([[0], pos])))
            res[(s, k+lab)] = (D, pos*r - ch*C, pos)
yrs = [(2018,2018),(2019,2019),(2020,2020),(2021,2021),(2022,2022),(2023,2023),(2024,2025)]
for k in ["A_m20","A_m20_tarde","B_hueco","B_hueco_tarde","C_m20pend","C_m20pend_tarde","H_siempre"]:
    print("==", k)
    for y0, y1 in yrs:
        out = []
        for s in ("btc","eth","sol","xrp"):
            D, rr, pos = res[(s,k)]
            idx = [i for i,d in enumerate(D) if y0 <= d.year <= y1]
            if not idx or D[idx[0]].year > y0 and s=="sol" and y0<2021: continue
            out.append((s, rr[idx], pos[idx], [D[i] for i in idx]))
        # cartera igual de las disponibles
        dd = sorted(set().union(*[set(o[3]) for o in out]))
        port = np.zeros(len(dd)); di = {d:i for i,d in enumerate(dd)}
        for s, rr, pos, Ds in out:
            for x, d in zip(rr, Ds): port[di[d]] += x/len(out)
        eq_ = np.cumprod(1+port); mdd = (1 - eq_/np.maximum.accumulate(eq_)).max()
        wk = {}; mo = {}
        for d, x in zip(dd, port):
            wk.setdefault(d.isocalendar()[:2], []).append(x); mo.setdefault((d.year,d.month), []).append(x)
        wp = np.mean([np.prod(1+np.array(v))-1 > 0 for v in wk.values()]); mp = np.mean([np.prod(1+np.array(v))-1 > 0 for v in mo.values()])
        ex = np.mean(np.concatenate([o[2] for o in out]))
        print("  %d-%d cartera %+6.1f%%  caída %4.1f%%  sem verdes %3.0f%%  meses %3.0f%%  en juego %3.0f%%  |" % (y0,y1,100*(eq_[-1]-1),100*mdd,100*wp,100*mp,100*ex),
              " ".join("%s %+.0f%%" % (o[0], 100*(np.prod(1+o[1])-1)) for o in out))
