"""(27/12/2026 21:05) ¿Funcionan mejor las rupturas cuando el mercado está en RÉGIMEN DE TENDENCIA (persistente) y peor en
régimen de vaivén (anti-persistente)? Medidas de régimen nunca usadas como filtro de las rupturas (los filtros de vela,
compresión, impulso, amplitud y hora ya se probaron; el ratio de eficiencia solo como puerta del equipo, 12/11):
  vr6_30 / vr6_90 = razón de varianzas (Lo-MacKinlay) de 6 velas de 4 h frente a 1 vela, en los últimos 30 / 90 días
                    (> 1: los movimientos se encadenan; < 1: se deshacen)
  vr24_90         = igual con 24 velas (4 días) en 90 días
  ac1_30          = autocorrelación de primer orden de los rendimientos de 4 h (o 1 h) en 30 días
  hurst_90        = exponente de Hurst (pendiente log-log de la desviación de sumas a 1..32 velas) en 90 días
  er_30           = ratio de eficiencia de Kaufman del precio diario en 30 días (|cambio neto| / suma de |cambios|)
Mismo método que ruptura_filtro / ruptura_compresion / ruptura_amplitud: umbral (33/50/67 % alto o bajo) elegido SOLO con
2018-21, medido en 2022, 2023 y 2024-25 con permutaciones dentro de cada año. 2026 no se usa."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, '.')
from ruptura_filtro import load, REGLAS, PER
from ruptura_amplitud import señales, operaciones
AS = ('btc', 'eth', 'xrp', 'sol')
def vr(r, q, w):
    v1 = r.rolling(w).var(); rq = r.rolling(q).sum(); vq = rq.rolling(w).var()
    return vq / (q * v1)
def rasgos(df, bpd):
    r = np.log(df.close).diff()
    f = pd.DataFrame(index=df.index)
    f['vr6_30'] = vr(r, 6, 30 * bpd); f['vr6_90'] = vr(r, 6, 90 * bpd); f['vr24_90'] = vr(r, 24, 90 * bpd)
    f['ac1_30'] = r.rolling(30 * bpd).corr(r.shift(1))
    # Hurst simple: var de sumas de k velas ~ k^(2H), k = 1,2,4,8,16,32, ventana 90 días
    ks = [1, 2, 4, 8, 16, 32]; lv = []
    for k in ks: lv.append(np.log(r.rolling(k).sum().rolling(90 * bpd).var()))
    L = np.vstack([x.values for x in lv]); lk = np.log(ks); lk = lk - lk.mean()
    f['hurst_90'] = (lk[:, None] * (L - L.mean(0))).sum(0) / (lk ** 2).sum() / 2
    d = df.close.resample('1D').last().dropna()
    er = (d - d.shift(30)).abs() / d.diff().abs().rolling(30).sum()
    f['er_30'] = er.shift(1).reindex(df.index.normalize()).values  # día anterior completo
    return f
if __name__ == '__main__':
    rng = np.random.default_rng(5)
    for nombre, R in REGLAS.items():
        bpd = 6 if R['tf'] == '4h' else 24
        Ts = []
        for a in AS:
            df = load(a, R['tf']); sig, _ = señales(df, R)
            T = operaciones(df, sig, R, bpd); F = rasgos(df, bpd)
            for c in F: T[c] = F[c].reindex(T.ts).values
            T['a'] = a; Ts.append(T)
        T = pd.concat(Ts, ignore_index=True); T['y'] = T.ts.dt.year
        def per(p): y0, y1 = PER[p]; return T[(T.y >= y0) & (T.y <= y1)]
        print(f'\n===== {nombre}: base ' + ' | '.join(f'{p} {len(per(p))} op {100*per(p).r.mean():+.2f} %' for p in PER), flush=True)
        for f in ('vr6_30', 'vr6_90', 'vr24_90', 'ac1_30', 'hurst_90', 'er_30'):
            tr = per('entreno').dropna(subset=[f]); best = None
            for q in (0.33, 0.5, 0.67):
                th = tr[f].quantile(q)
                for d in ('alto', 'bajo'):
                    keep = tr[f] >= th if d == 'alto' else tr[f] <= th
                    if keep.sum() < 20: continue
                    sc = tr.r[keep].mean() * np.sqrt(keep.sum())
                    if best is None or sc > best[0]: best = (sc, th, d)
            _, th, d = best; out, gains = [], []
            rho = []
            for p in ('entreno', '2022', '2023', '2024-25'):
                P = per(p).dropna(subset=[f]); k = P[f] >= th if d == 'alto' else P[f] <= th
                rho.append(f"{P[f].corr(P.r, method='spearman'):+.2f}")
                out.append(f"{p}: {int(k.sum())}/{len(P)} {100*P.r[k].mean():+.2f} (resto {100*P.r[~k].mean():+.2f}; total {100*P.r[k].sum():.0f} de {100*P.r.sum():.0f})")
                if p != 'entreno' and 0 < k.sum() < len(P):
                    obs = P.r[k].mean() - P.r.mean()
                    null = [P.r.values[rng.permutation(k.values)].mean() - P.r.mean() for _ in range(1000)]
                    gains.append(f"{p} {100*obs:+.2f} (p {(np.array(null) >= obs).mean():.2f})")
            print(f'  {f:8s} {d} {th:.3g} -> ' + ' | '.join(out) + f' || rho {"/".join(rho)} || mejora: ' + ', '.join(gains), flush=True)
