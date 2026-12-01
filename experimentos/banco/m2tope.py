# Banco (01/12/2026 21:00): fase 4b(2), TOPE TOTAL de dinero en juego en el equipo (siempre caja disponible).
# Cada día, si el dinero que el equipo tiene dentro de operaciones (suma de parte × exposición del agente al cierre anterior)
# pasa de TOPE, se reducen todas las partes en la misma proporción; el resto espera en USDC. Formación y juicio con el tope.
# Distinto de m2frac (06/11, multiplica SIEMPRE el reparto): aquí solo recorta los días con mucho en juego.
# Uso: TOPE=0.5 ENS=post OUT=teams_t50.pkl python m2tope.py
import os, sys
S = os.path.dirname(os.path.abspath(__file__))
TOPE = float(os.environ.get("TOPE", "1"))
src = open(os.path.join(S, "m2ens.py")).read()
old = "        turnover = float(np.sum(np.abs(f - f_prev) * E[:, t - 1])) if t else 0.0\n        idle"
new = ("        if t and TOPE < 1:\n"
       "            x = float(np.dot(f, E[:, t - 1]))\n"
       "            if x > TOPE: f = f * (TOPE / x)\n"
       "        turnover = float(np.sum(np.abs(f - f_prev) * E[:, t - 1])) if t else 0.0\n        idle")
assert old in src
src = src.replace(old, new)
__file__ = os.path.join(S, "m2ens.py")
exec(compile(src, "m2ens", "exec"))
