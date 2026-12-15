"""(15/12/2026 21:05) ¿Las rupturas que salen de una COMPRESIÓN (mercado estrecho y tranquilo antes) son mejores?
Idea clásica ("squeeze", contracción de volatilidad antes de la ruptura). A las 15:05 se probó la vela de la ruptura;
aquí, el contexto ANTERIOR a la señal (sin mirar el futuro):
  atrp  = ATR 20 velas / precio, en percentil de su último año (bajo = mercado tranquilo)
  canal = (máximo - mínimo de las n velas) / precio, en percentil de su último año (bajo = canal estrecho)
  nr    = rango de las últimas 6 velas / ATR de 100 velas (bajo = velas recientes estrechas)
  prev  = rendimiento de los 7 días anteriores en el sentido de la operación (¿mejor si ya venía en marcha o si no?)
Mismo método que ruptura_filtro.py: umbral (33/50/67 % alto o bajo) elegido SOLO con 2018-21, medido en 2022, 2023, 2024-25,
más permutaciones del rasgo dentro de cada año para el mejor."""
import sys, itertools, numpy as np, pandas as pd
sys.path.insert(0, '.')
from ruptura_filtro import load, REGLAS, PER, COST, SIH
D = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/academia-agentes/data'
def pct_rank(x, w):
    s = pd.Series(x)
    return s.rolling(w, min_periods=w // 2).apply(lambda v: (v[:-1] < v[-1]).mean() if len(v) > 1 else np.nan, raw=True).values
def run(df, R, bpd):
    h, l, c, vol = (df[k].values for k in ('high', 'low', 'close', 'volume'))
    n, lado = R['n'], R['lado']
    hh = pd.Series(h).rolling(n).max().shift(1).values; ll = pd.Series(l).rolling(n).min().shift(1).values
    vm = pd.Series(vol).rolling(n).mean().shift(1).values
    with np.errstate(invalid='ignore', divide='ignore'):
        sig = ((c > hh) if lado == 1 else (c < ll)) & (vol / vm > R['v'])
        atr20 = pd.Series(h - l).rolling(20).mean().shift(1).values
        atr100 = pd.Series(h - l).rolling(100).mean().shift(1).values
        Y = 365 * bpd // 4  # ~3 meses de velas en percentil (más rápido que un año en 1 h)
        Y = 365 * bpd if bpd == 6 else 90 * bpd
        atrp = atr20 / c
        canal = (hh - ll) / c
        r6 = (pd.Series(h).rolling(6).max().shift(1) - pd.Series(l).rolling(6).min().shift(1)).values
        nr = r6 / atr100
        k7 = 7 * bpd
        prev = lado * (np.r_[np.full(k7 + 1, np.nan), c[:-(k7 + 1)]])
        prev = lado * (pd.Series(c).shift(1).values / pd.Series(c).shift(k7 + 1).values - 1)
    idx = np.where(sig)[0]
    hb, stop, N = int(R['dias'] * bpd), R['stop'], len(c)
    out, busy = [], -1
    for i in idx:
        if i <= busy or i + 1 >= N: continue
        p0 = c[i]; k = min(i + hb, N - 1)
        if stop:
            hit = np.where(lado * (c[i + 1:k + 1] / p0 - 1) <= -stop)[0]
            if len(hit): k = i + 1 + hit[0]
        out.append((i, lado * (c[k] / p0 - 1) - COST - (SIH * 24 / bpd * (k - i) if lado == -1 else 0))); busy = k
    T = pd.DataFrame(out, columns=['i', 'r'])
    T['ts'] = df.index[T.i.values]; T['y'] = T.ts.dt.year
    # percentiles solo en las velas de señal (mirando hacia atrás sobre la serie completa)
    def pr(x):
        s = pd.Series(x); res = []
        for i in T.i.values:
            w = s.iloc[max(0, i - Y):i + 1].dropna()
            res.append((w.iloc[:-1] < w.iloc[-1]).mean() if len(w) > 50 else np.nan)
        return np.array(res)
    T['atrp'] = pr(atrp); T['canal'] = pr(canal); T['nr'] = nr[T.i.values]; T['prev'] = prev[T.i.values]
    return T
if __name__ == '__main__':
    rng = np.random.default_rng(2)
    for nombre, R in REGLAS.items():
        bpd = 6 if R['tf'] == '4h' else 24
        T = pd.concat([run(load(a, R['tf']), R, bpd).assign(a=a) for a in ('btc', 'eth', 'xrp', 'sol')], ignore_index=True)
        def per(p): y0, y1 = PER[p]; return T[(T.y >= y0) & (T.y <= y1)]
        print(f'\n===== {nombre}: base ' + ' | '.join(f'{p} {len(per(p))} op {100*per(p).r.mean():+.2f} %' for p in PER), flush=True)
        for f in ('atrp', 'canal', 'nr', 'prev'):
            tr = per('entreno').dropna(subset=[f])
            rho = {p: per(p).dropna(subset=[f])[[f, 'r']].corr('spearman').iloc[0, 1] for p in PER}
            best = None
            for q, d in itertools.product((0.33, 0.5, 0.67), ('alto', 'bajo')):
                th = tr[f].quantile(1 - q if d == 'alto' else q)
                keep = tr[f] >= th if d == 'alto' else tr[f] <= th
                sc = tr.r[keep].mean() * np.sqrt(keep.sum())
                if best is None or sc > best[0]: best = (sc, q, d, th)
            _, q, d, th = best
            out, gains = [], []
            for p in ('entreno', '2022', '2023', '2024-25'):
                P = per(p).dropna(subset=[f]); k = P[f] >= th if d == 'alto' else P[f] <= th
                out.append(f"{p}: {int(k.sum())} op {100*P.r[k].mean():+.2f} (resto {100*P.r[~k].mean():+.2f}, ρ {rho[p]:+.2f})")
                if p in ('2022', '2023'):
                    obs = P.r[k].mean() - P.r.mean()
                    null = []
                    for _ in range(500):
                        perm = rng.permutation(k.values); null.append(P.r.values[perm].mean() - P.r.mean())
                    gains.append((obs, (np.array(null) >= obs).mean()))
            print(f'  {f:6s} {d} {int(q*100)} % (umbral {th:.3f}) -> ' + ' | '.join(out)
                  + ' | mejora vs base 2022 {:+.2f} (p {:.2f}), 2023 {:+.2f} (p {:.2f})'.format(100*gains[0][0], gains[0][1], 100*gains[1][0], gains[1][1]), flush=True)
