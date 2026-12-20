# Banco (20/12/2026 10:05): matriz 2018–23 como m1side.py pero SIN aplicar el filtro de tendencia (P crudo) y guardando el
# lado (+1/-1) de cada operación abierta por agente y día (SG). Con esto filtro_var.py construye variantes del filtro de tendencia.
# Uso: OUTM=mat20r.pkl python3 m1trend.py
import os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "m1side.py")).read()
patch = '''
_SG = {}
_tbd = eq.trend_by_day
class _Rec:
    def __init__(s, key): s.key = key
    def __mul__(s, o): _SG[s.key] = o; return 1
class _TD(dict):
    def __init__(s, aid): s.aid = aid
    def get(s, d, default=None): return _Rec((s.aid, d))
eq.trend_by_day = lambda ac_, ag_, *a, **k: _TD(ag_["id"])
'''
src = src.replace("_SIDE = {}", patch + "\n_SIDE = {}")
src = src.replace("pickle.dump(dict(days=days,", "SG = np.zeros(R.shape)\ndi = {d: k for k, d in enumerate(days)}\nfor j, a in enumerate(uniq):\n    pass\nii = {i['id']: k for k, i in enumerate(info)}\nfor (aid, d), o in _SG.items():\n    if d in di and aid in ii: SG[ii[aid], di[d]] = o\npickle.dump(dict(SG=SG, days=days,")
src = src.replace("    tb = eq.trend_by_day(ac, dict(activo=act))", "    tb = _tbd(ac, dict(activo=act))")
exec(compile(src, "m1trend", "exec"))
