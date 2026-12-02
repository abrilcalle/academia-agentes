# Banco (02/12/2026 15:00): como m2ens.py, pero los agentes "fund_*" entran siempre en la lista de candidatos del
# año de formación (si ganan en ese año), aunque no estén entre los 24 de más Sharpe. Uso: MAT=mat_f0.pkl ENS=post OUT=... python m2fz.py
import os
S = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(S, "m2ens.py")).read()
old = 'src = open(os.path.join(S, "m2x.py")).read()\n'
add = ('src = src.replace("    teams = []\\n    for pr in eq.PRUDENCIAS:", '
       '"    chosen += [j for j in range(n) if info[j][\'id\'].startswith(\'fund_\') and j not in chosen and R[j, s].sum() > 0]\\n'
       '    teams = []\\n    for pr in eq.PRUDENCIAS:")\nassert "fund_" in src\n')
assert old in src
src = src.replace(old, old + add)
__file__ = os.path.join(S, "m2ens.py")
exec(compile(src, "m2ens", "exec"))
