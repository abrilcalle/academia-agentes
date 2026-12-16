exec(open("toros16.py").read().split("# movimientos")[0])
import numpy as np
a = next(x for x in st["agents"] if x["name"]=="Ruptura ETH ↓")
s = eq.series(ac, a, "2026-11-01")
for row in zip(*s):
    if row[2]>0: print(row[0], [round(float(v),3) for v in row[1:]])
mk = ac.m(a); w = ac.exposure(a)
for j in range(mk.n-20, mk.n): print(mk.ts[j], w[j], mk.I.c[j])
t = eq.trend_by_day(ac, a); print({str(k):v for k,v in t.items() if k>=dt.date(2026,12,8)})
