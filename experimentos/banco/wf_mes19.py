# 19/12/2026: rentabilidad media por mes de 2022 y 2023 (18 equipo-años) de dos matrices (MAT base vs MAT2), para ver qué meses cambian
import os, sys, pickle, glob, numpy as np
src = open('wf_run.py').read().split("TOT = {}")[0].replace("return out, cambios, coste", "return val, days[mons[0]:]")
res = {}
for tag, mat in (('b', 'mat18.pkl'), (sys.argv[1], sys.argv[2])):
    os.environ['MAT'] = mat; os.environ['MAXD'] = '4'; g = {'__file__': os.path.abspath('wf_run.py')}; exec(src, g)
    F = {}
    for f in glob.glob(f"wf_{tag}1095_*.pkl"): F.update(pickle.load(open(f, "rb")))
    out = []
    for K, ph in [(1, 0), (2, 0), (2, 1), (3, 0), (3, 1), (3, 2)]:
        for pr in (1, 2, 3):
            v, dd = g['run'](F, K, pr, ph); mm = {}
            for k, d in enumerate(dd): mm[(d.year, d.month)] = v[k]
            ks = sorted(mm); out.append({k: mm[k] / mm[ks[i - 1]] - 1 for i, k in enumerate(ks) if i})
    res[tag] = out
for y in (2022, 2023):
    for m in range(1, 13):
        a = np.array([o[(y, m)] for o in res['b']]) * 100; b = np.array([o[(y, m)] for o in res[sys.argv[1]]]) * 100
        print(y, m, f"base {a.mean():+5.1f}% ({(a>0).sum():2d} verdes)  var {b.mean():+5.1f}% ({(b>0).sum():2d} verdes)")
