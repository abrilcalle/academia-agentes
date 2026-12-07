# Banco (05/12/2026, pedido de Abril): BOLSA COMÚN del equipo. Nadie guarda reserva. Cuando un agente abre una
# operación (y el filtro de tendencia la deja), coge de la caja libre una parte = riesgo del equipo / distancia al stop,
# con un tope por operación; la mantiene hasta que el agente cierra, el filtro la bloquea o pasa el plazo máximo
# (MAXD días); entonces lo que haya (con ganancia o pérdida) vuelve a la caja. La caja espera en USDC.
import numpy as np, os
KEEPW = os.environ.get('KEEPW', '')   # '' = plazo para todas; x = el plazo solo corta si la ganancia es < x
HARD = int(os.environ.get('HARD', '0'))  # plazo duro aunque gane (0 = sin)
RIESGO = {1: 0.02, 2: 0.015, 3: 0.01}
_RS = float(os.environ.get('RSCALE', '1')); RIESGO = {k: v * _RS for k, v in RIESGO.items()}
MAXN = int(os.environ.get('MAXN', '0'))  # (05/12 21:05) máximo de operaciones a la vez (0 = sin); RSCALE escala el riesgo por operación (1–2 %, Britannica/Binance)
COSTE = 0.0008
RSHORT = float(os.environ.get('RSHORT', '1'))  # (07/12/2026) multiplicador del riesgo (y del tope) para las operaciones en corto
TRAIL = float(os.environ.get('TRAIL', '0'))   # (05/12/2026 21:05) stop móvil: sale si cae TRAIL desde el máximo de la operación
TRAILK = os.environ.get('TRAILK', 'all')       # all = todas · keep = solo las que siguen tras el plazo

def simulate_pool(R, E, P, G, pr, prm, L=None, fx=None, maxd=4, pmin=0.0, cap0=100.0, sd=None):
    n, T = R.shape
    cap = prm.get("tope", 0.25); rm = prm.get("rmult", 1.0)
    st = np.zeros(n)          # euros que el equipo tiene en la operación de cada agente
    age = np.zeros(n, int)    # días que lleva
    done = np.zeros(n, bool)
    pk = np.zeros(n)
    ent = np.zeros(n)  # operación ya cortada por plazo: no se vuelve a entrar hasta que el agente cierre
    cash = cap0
    val = np.empty(T)
    for t in range(T):
        if t:
            p, e = P[:, t - 1], E[:, t - 1]
            # 1) salidas: el agente cerró, la tendencia la bloquea o se pasó el plazo
            for j in range(n):
                if e[j] <= 0.05:
                    done[j] = False
                if st[j] > 0:
                    cerro, bloq, plazo = e[j] <= 0.05, p[j] < 0, bool(maxd and age[j] >= maxd)
                    if plazo and KEEPW != '' and st[j] >= ent[j] * (1 + float(KEEPW)) and not (HARD and age[j] >= HARD):
                        plazo = False
                    trail = bool(TRAIL and st[j] < pk[j] * (1 - TRAIL) and (TRAILK == 'all' or age[j] >= maxd))
                    if trail: plazo = True
                    if cerro or bloq or plazo:
                        cash += st[j] * (1 - (0.0 if cerro else COSTE)); st[j] = 0.0; age[j] = 0
                        if plazo and not cerro:
                            done[j] = True
            # 2) entradas: operaciones abiertas con probabilidad suficiente, las más seguras primero
            V = cash + st.sum()
            cand = [j for j in range(n) if st[j] == 0 and e[j] > 0.05 and p[j] > pmin and not done[j]]
            for j in sorted(cand, key=lambda j: -p[j] ** pr * max(G[j, t - 1], 0)):
                lj = L[j, t - 1] if L is not None and L[j, t - 1] > 0 else 0.05
                k = RSHORT if (sd is not None and sd[j] < 0) else 1.0
                want = min(cap * k, k * rm * RIESGO[pr] / lj) * V
                x = min(want, cash)
                if x < 0.01 * V: break
                if MAXN and (st > 0).sum() >= MAXN: break
                cash -= x; st[j] = x * (1 - COSTE); age[j] = 0; ent[j] = st[j]; pk[j] = st[j]
        st *= 1 + R[:, t]
        pk = np.maximum(pk, st)
        age[st > 0] += 1
        if fx is not None: cash *= 1 + fx[t]
        val[t] = cash + st.sum()
    return val, None
import os
_T = [float(x) for x in os.environ.get("TOPES", "0.15,0.25,0.35").split(",")]
PARAMS = [dict(tope=c, rmult=r) for c in _T for r in (0.75, 1.0, 1.5)]
