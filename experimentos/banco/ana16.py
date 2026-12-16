import pickle, numpy as np, sys
sys.path.insert(0,"lab/src"); import equipos as eq
goal = dict(semanas_en_verde_pct=50, ganancia_minima_anual_pct=10, caida_maxima_pct=25)
for v in sys.argv[1:]:
    T = pickle.load(open(f"wf_res_{v}.pkl","rb"))
    line = []
    for y in (2019,2020,2021,2022,2023):
        rs = [T[k][pr][0][y] for k in T for pr in (1,2,3)]
        line.append(f"{y}: {sum(not eq.fails(s,goal) for s in rs)}/18 {np.mean([s['ret'] for s in rs])*100:+.0f}% m{np.mean([s['meses'] for s in rs])*12:.1f} v{np.mean([s['verde'] for s in rs])*100:.0f} dd{np.mean([s['dd'] for s in rs])*100:.0f}")
    print(v, " | ".join(line))
