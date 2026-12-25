# (25/12 15:05) Variante del filtro de tendencia del equipo SOLO para los agentes de ruptura. RUPF = base | libre | alza | laxo
import os
def aplica(eq):
    modo = os.environ.get("RUPF", "base")
    if modo == "base": return
    orig = eq.trend_by_day
    def tb(ac, ag, *a, **k):
        d = orig(ac, ag, *a, **k)
        if not str(ag.get("id", "")).startswith("rup"): return d
        lado = -1 if ag.get("lado") == "corto" else 1
        if modo == "libre": return {}
        if modo == "alza": return {} if lado == 1 else d
        if modo == "laxo": return {x: (lado if t == 0 else t) for x, t in d.items()}  # solo bloquea si la tendencia va claramente en contra
        if modo == "laxoalza": return {x: (lado if t == 0 else t) for x, t in d.items()} if lado == 1 else d
        raise SystemExit(modo)
    eq.trend_by_day = tb
