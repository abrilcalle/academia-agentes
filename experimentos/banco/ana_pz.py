# (10/12/2026 21:05) Plazo de la bolsa con la ventana de 3 años: media por plazo de wf_res_p<plazo>.pkl. Uso: python3 ana_pz.py 3 4 7
import pickle, sys, numpy as np
sys.path.insert(0,"lab/src"); import equipos as eq
goal = dict(semanas_en_verde_pct=50, ganancia_minima_anual_pct=10, caida_maxima_pct=25)
ok = lambda s: not eq.fails(s, goal)
Y=[2019,2020,2021,2022,2023]
for m in sys.argv[1:]:
    T=pickle.load(open(f"wf_res_p{m}.pkl","rb")); rs=list(T.values())
    c={y:sum(ok(r[pr][0][y]) for r in rs for pr in r) for y in Y}
    f=lambda k,y: np.mean([r[pr][0][y][k] for r in rs for pr in r])
    print(f"plazo {m:>2}: cumplen {sum(c.values())}/{15*len(rs)} | "+" ".join(f"{y}:{c[y]:2d} {f('ret',y)*100:+3.0f}% m{f('meses',y)*12:.1f} v{f('verde',y)*100:.0f} dd{f('dd',y)*100:.0f}" for y in Y)
          + f" | x2019-23 {np.mean([np.prod([1+r[pr][0][y]['ret'] for y in Y]) for r in rs for pr in r]):.2f}")
