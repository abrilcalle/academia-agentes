# Variante "liberar": un agente que ESPERA (sin operación) y cuyo lado va contra la tendencia de su activo
# (o no hay tendencia clara) no guarda reserva: P = -1, como las operaciones bloqueadas.
import pickle, sys, numpy as np
M = pickle.load(open("mat18.pkl", "rb"))
P = M["P"].copy(); E = M["E"]; info = M["info"]; TR = M["TR"]
MODE = sys.argv[1]  # lib (largos y cortos), libS (solo largos que esperan -> liberan para cortos), libL (solo cortos que esperan)
n = 0
for j, i in enumerate(info):
    s = -1 if i["short"] else i["side"]
    if s == 0: continue
    if MODE == "libS" and s != 1: continue
    if MODE == "libL" and s != -1: continue
    tr = TR[i["activo"]]
    m = (P[j] == 0) & (tr * s <= 0)
    P[j][m] = -1.0; n += m.sum()
M["P"] = P
pickle.dump(M, open(f"mat_{MODE}.pkl", "wb"))
from collections import Counter
print(MODE, "celdas liberadas", n, Counter(i["side"] for i in info), sum(i["short"] for i in info))
