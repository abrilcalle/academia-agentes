# Banco (05/12/2026 10:00): podio y pares por año C (6 años 2018–23). Uso: python ana.py base lib
import sys, pickle, itertools, numpy as np
sys.path.insert(0,"lab/src"); import equipos as eq
goal = dict(semanas_en_verde_pct=50, ganancia_minima_anual_pct=10, caida_maxima_pct=25)
ok = lambda s: not eq.fails(s, goal)
YRS=[2018,2019,2020,2021,2022,2023]

INFO = pickle.load(open(__import__("os").environ.get("MAT","mat18.pkl"),"rb"))["info"]
from m3x_pod import podio
for v in sys.argv[1:]:
    T = pickle.load(open(f"teams_{v}.pkl","rb"))
    row=[]
    for C in YRS:
        pr=[t["s"][C] for A in YRS if A!=C for t in T[A]]
        res=[t["s"][C] for A,B in itertools.permutations([y for y in YRS if y!=C],2) for t in podio(T[A],B)]
        row.append(f"{C}: pares {sum(map(ok,pr))}/{len(pr)} ret {np.median([s['ret'] for s in pr])*100:+.0f}% | podio ok {sum(map(ok,res))} ret {np.mean([s['ret'] for s in res])*100:+.0f}% dd {np.mean([s['dd'] for s in res])*100:.0f}%")
    print(v); print("\n".join(row))
