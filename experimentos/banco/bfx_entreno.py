# Preselección SOLO con 2018-21 (mientras llega 2022-25): qué reglas de Bitfinex ganan en el entreno
import sys; sys.path.insert(0, "/home/claude/academia-agentes/experimentos/banco")
import numpy as np, datetime as dt
import bfx_prev as B
FIN = dt.date(2021, 12, 15)
def run(shift=0, verbose=False):
    sel = []
    for a in ("btc", "eth", "sol", "xrp"):
        d, c, p = B.serie(a)
        m = np.array([x <= FIN for x in d]); d = [x for x, k in zip(d, m) if k]; c = c[m]; p = p[m]
        S = B.senales(p)
        for H in (1, 3, 7):
            base = {l: np.mean([r for _, r in B.trades(np.ones(len(c), bool), c, H, 0, l)]) for l in (1, -1)}
            for nm, sg in S.items():
                sg = np.nan_to_num(sg.astype(float)).astype(bool)
                if shift: sg = np.roll(sg, shift)
                for l in (1, -1):
                    ex = []
                    for lag in (0, 1):
                        tr = B.trades(sg, c, H, lag, l)
                        ex.append((100*(np.mean([r for _, r in tr]) - base[l]) if tr else np.nan, len(tr)))
                    # también cada mitad del entreno (2018-19 y 2020-21) para no depender de un año
                    half = []
                    for lo, hi in ((2018, 2019), (2020, 2021)):
                        tr = [(i, r) for i, r in B.trades(sg, c, H, 0, l) if lo <= d[i].year <= hi]
                        half.append(100*(np.mean([r for _, r in tr]) - base[l]) if len(tr) >= 5 else np.nan)
                    ok = ex[0][1] >= 20 and all(e == e and e > 0 for e, _ in ex) and all(h == h and h > 0 for h in half)
                    if ok: sel.append((a, H, l, nm, ex, half))
    if verbose:
        for a, H, l, nm, ex, half in sel:
            print(f"{a} H{H} {'alza ' if l>0 else 'corto'} {nm:30s} cierre {ex[0][0]:+.2f} ({ex[0][1]})  +1d {ex[1][0]:+.2f}  18-19 {half[0]:+.2f} 20-21 {half[1]:+.2f}")
    return len(sel)
if __name__ == "__main__":
  real = run(0, True); print("PASAN entreno", real, "de 240")
  rng = np.random.default_rng(5); r = [run(int(rng.integers(120, 900))) for _ in range(40)]
  print("azar media %.1f p90 %.0f P(>=real) %.2f" % (np.mean(r), np.percentile(r, 90), np.mean(np.array(r) >= real)))
