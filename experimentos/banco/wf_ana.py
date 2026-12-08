# Banco (08/12/2026 15:05): media por cadencia K (todas las fases) de wf_res_*.pkl. Uso: python3 wf_ana.py wf_res_365.pkl
import sys, pickle, numpy as np
sys.path.insert(0, "lab/src"); import equipos as eq
goal = dict(semanas_en_verde_pct=50, ganancia_minima_anual_pct=10, caida_maxima_pct=25)
ok = lambda s: not eq.fails(s, goal)
YRS = [2019, 2020, 2021, 2022, 2023]
for f in sys.argv[1:]:
    T = pickle.load(open(f, "rb")); print(f)
    for K in sorted({k for k, _ in T}):
        rs = [T[(k, p)] for k, p in T if k == K]
        c = {y: np.mean([sum(ok(r[pr][0][y]) for pr in r) for r in rs]) for y in YRS}
        ret = {y: np.mean([r[pr][0][y]["ret"] for r in rs for pr in r]) * 100 for y in YRS}
        dd = {y: np.mean([r[pr][0][y]["dd"] for r in rs for pr in r]) * 100 for y in YRS}
        print(f"K={K:2d} ({len(rs)} fases) cumplen {sum(c.values()):.1f}/15 " + " ".join(f"{y}:{c[y]:.1f} {ret[y]:+.0f}% dd{dd[y]:.0f}" for y in YRS))
