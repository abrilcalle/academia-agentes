# 29/12/2026: las dos pistas apuntadas el 28/12 (vistas en 2022) se miden SIN cambiar umbrales en 2023 y 2024-25 (no vistas), con control de señal desplazada.
import numpy as np, bfx_prev as B
PIST = [("eth", "largos bajan 7d (10% bajo)", 1), ("btc", "largos p365>0.9", -1), ("xrp", "largos p365>0.9", -1)]
rng = np.random.default_rng(5)
for a, nm, l in PIST:
    d, c, p = B.serie(a); S = B.senales(p); sg0 = np.nan_to_num(S[nm].astype(float)).astype(bool)
    for H in (1, 3, 7):
        base = B.per_year(d, B.trades(np.ones(len(c), bool), c, H, 0, l))
        def ex(sg, lag, y):
            tr = B.per_year(d, B.trades(sg, c, H, lag, l)).get(y, [])
            return (100*(np.mean(tr)-np.mean(base[y])), len(tr), 100*np.mean(np.array(tr) > 0)) if tr else (np.nan, 0, np.nan)
        out = []
        for y in ("2023", "24-25"):
            e0, k, hit = ex(sg0, 0, y); e1 = ex(sg0, 1, y)[0]
            ctl = np.array([ex(np.roll(sg0, int(rng.integers(120, 900))), 0, y)[0] for _ in range(200)]); ctl = ctl[ctl == ctl]
            out.append(f"{y}: {e0:+.2f} (+1d {e1:+.2f}, n={k}, acierto {hit:.0f}%) P(azar>=)={np.mean(ctl >= e0):.2f}")
        print(f"{a} {'alza' if l>0 else 'corto'} H{H} {nm}: " + " | ".join(out))
