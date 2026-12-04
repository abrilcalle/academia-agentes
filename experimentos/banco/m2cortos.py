# Banco (04/12/2026 21:00): MIN_CORTOS (equipos que empiezan con 0/1/2 agentes en corto), como build() de equipos.py.
# Uso: MC=0|1|2 SH=build|m2x OUT=teams_X.pkl python m2cortos.py  (reparto medio y dinero en USDC como m2ens ENS=post)
import os, sys
S = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("ENS", "post")
MC = int(os.environ.get("MC", "1")); SH = os.environ.get("SH", "build")
src = open(os.path.join(S, "m2ens.py")).read()
m2x = open(os.path.join(S, "m2x.py")).read()
if SH == "build":  # cortos como build(): por Sharpe, sin exigir +10 %
    a = 'shorts = sorted([j for j in keep if info[j]["short"] and R[j, s].std() > 0 and np.prod(1 + R[j, s]) - 1 >= 0.10],\n                    key=lambda j: -np.prod(1 + R[j, s]))'
    assert a in m2x
    m2x = m2x.replace(a, 'shorts = sorted([j for j in keep if info[j]["short"] and R[j, s].std() > 0], key=lambda j: -sh[j])')
a = "            team, cur = [], -1e9\n"
assert a in m2x
m2x = m2x.replace(a, a + """            for _k in range(MC):
                best = None
                for j in [c for c in chosen if info[c]["short"] and c not in team]:
                    sc = eq.objective(sim(team + [j], A, pr, prm), goal)
                    if best is None or sc > best[0]: best = (sc, j)
                if best: team = team + [best[1]]
""")
open(os.path.join(S, "m2x_mc.py"), "w").write(m2x)  # m2ens lee m2x.py: lo redirigimos
src = src.replace('open(os.path.join(S, "m2x.py"))', 'open(os.path.join(S, "m2x_mc_%d_%s.py" % (MC, SH)))')
os.rename(os.path.join(S, "m2x_mc.py"), os.path.join(S, "m2x_mc_%d_%s.py" % (MC, SH)))
exec(compile(src, "m2ens", "exec"))
