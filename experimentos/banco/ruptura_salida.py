"""(13/12/2026 15:05) Salida de los agentes de RUPTURA CON VOLUMEN (idea abierta del 12/12 21:05 y 13/12 10:05: "salida por
stop móvil en vez de plazo fijo"). Entradas fijas (las integradas: 4 h alza n20 v1,5; 4 h corto n20 v2,5; 1 h alza n168 v3).
Salidas: plazo fijo (actual), stop móvil desde el mejor precio (3/5/8/12 %), salida por canal contrario (cierre bajo el mínimo
de m velas, m = 10/20/40) y stop móvil ATR (2/3/4 ATR de 14 velas), cada una con plazo máximo 3/5/7/10 días. Se elige SOLO
con 2018-21 (suma de rentabilidades = lo que gana el agente; y media por operación) y se mide en 2022, 2023 (2024-25 info)
frente a la salida actual con las MISMAS entradas (diferencia emparejada por operación, bootstrap) y contra el azar (z).
Coste 0,16 % ida y vuelta + interés del corto. Uso: python3 ruptura_salida.py [carpeta data]"""
import sys, itertools, numpy as np, pandas as pd
import ruptura_agente as RA, ruptura_1h as R1
D1H = R1.RA.DATA  # ojo: ruptura_1h reemplaza RA.DATA por velas de 1 h; recargamos 4 h aparte
import importlib
RA4 = importlib.reload(importlib.import_module('ruptura_agente'))
DATA4 = {a: RA4.load(a) for a in ('btc', 'eth', 'xrp', 'sol')}
DATA1 = {a: R1.load1h(a) for a in ('btc', 'eth', 'xrp', 'sol')}
COST, SIH = 0.0016, 0.000023
PER = {'entreno': (2018, 2021), '2022': (2022, 2022), '2023': (2023, 2023), '2024-25': (2024, 2025)}
def atr(df, n=14):
    h, l, c = df.high.values, df.low.values, df.close.values
    pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    return pd.Series(tr).rolling(n).mean().values
def trades(df, ent, lado, bpd, kind, par, dmax, delay=0):
    c, h, l = df.close.values, df.high.values, df.low.values; A = atr(df) if kind == 'atr' else None
    if kind == 'canal':
        lo = pd.Series(l).rolling(par).min().shift(1).values; hi = pd.Series(h).rolling(par).max().shift(1).values
    out, idx, busy, N = [], [], -1, len(c)
    for i in ent:
        j0 = i + delay
        if j0 <= busy or j0 + 1 >= N: continue
        p0 = c[j0]; end = min(j0 + int(dmax * bpd), N - 1); k = end
        if kind != 'plazo':
            best = p0; a0 = A[j0] if A is not None else 0
            for j in range(j0 + 1, end + 1):
                if kind == 'stop':  # stop fijo (regla actual del corto/alza 4 h)
                    if lado * (c[j] / p0 - 1) <= -par: k = j; break
                    continue
                best = max(best, c[j]) if lado == 1 else min(best, c[j])
                if kind == 'movil' and lado * (c[j] / best - 1) <= -par: k = j; break
                if kind == 'atr' and lado * (c[j] - best) <= -par * a0: k = j; break
                if kind == 'canal' and ((lado == 1 and c[j] < lo[j]) or (lado == -1 and c[j] > hi[j])): k = j; break
        r = lado * (c[k] / p0 - 1) - COST - (SIH * (24 / bpd) * (k - j0) if lado == -1 else 0)
        out.append(r); idx.append(i); busy = k
    return np.array(out), np.array(idx)
AG = {'4h alza': (DATA4, 6, 1, 20, 1.5, ('stop', 0.05, 3)), '4h corto': (DATA4, 6, -1, 20, 2.5, ('stop', 0.05, 3)),
      '1h alza': (DATA1, 24, 1, 168, 3.0, ('plazo', 0, 3))}
SAL = [('plazo', 0, d) for d in (1, 2, 3, 5, 7)] + [('stop', s, d) for s in (0.03, 0.05, 0.08) for d in (3, 5, 7)] + \
      [('movil', s, d) for s in (0.03, 0.05, 0.08, 0.12) for d in (3, 5, 7, 10)] + \
      [('canal', m, d) for m in ((10, 20, 40) ) for d in (3, 5, 7, 10)] + [('atr', k, d) for k in (2, 3, 4) for d in (3, 5, 7, 10)]
def run(ag, sal, delay=0):
    DATA, bpd, lado, n, v, _ = AG[ag]; res = {}
    for a, df in DATA.items():
        s = np.where(RA4.signal(df, n, v, lado))[0]
        r, ix = trades(df, s, lado, bpd, *sal, delay=delay); yr = df.index.year.values[ix] if len(ix) else np.array([])
        for p, (y0, y1) in PER.items():
            m = (yr >= y0) & (yr <= y1); res.setdefault(p, []).append(r[m])
    return {p: np.concatenate(x) for p, x in res.items()}
if __name__ == '__main__':
    rng = np.random.default_rng(0)
    for ag in AG:
        base = AG[ag][5]; rows = []
        for sal in SAL:
            e = run(ag, sal); rows.append(dict(kind=sal[0], par=sal[1], d=sal[2], **{f'{k}_{p}': f(e[p]) for p in PER for k, f in
                     (('n', len), ('media', lambda x: x.mean() if len(x) else np.nan), ('suma', lambda x: np.log1p(x).sum()), ('hit', lambda x: (x > 0).mean() if len(x) else np.nan))}))
        T = pd.DataFrame(rows); T.to_csv(f'/tmp/rupsal_{ag.replace(" ", "_")}.csv', index=False)
        b0 = T[(T.kind == base[0]) & (T.par == base[1]) & (T.d == base[2])].iloc[0]
        T['score'] = T.suma_entreno
        best = T.sort_values('score', ascending=False).head(6)
        print(f'== {ag} | actual {base}: suma log entreno {b0.suma_entreno:+.2f}, 2022 {b0.suma_2022:+.2f}, 2023 {b0.suma_2023:+.2f}, 2024-25 {b0["suma_2024-25"]:+.2f} | media {100*b0.media_entreno:+.2f}/{100*b0.media_2022:+.2f}/{100*b0.media_2023:+.2f}')
        print(best[['kind', 'par', 'd', 'n_entreno', 'suma_entreno', 'media_entreno', 'n_2022', 'suma_2022', 'n_2023', 'suma_2023', 'suma_2024-25']].round(3).to_string())
        # mejor por familia (elegida en entreno) para ver robustez
        print('   mejor de cada familia (entreno) -> 2022 / 2023 / 2024-25 (suma log):')
        for k, g in T.groupby('kind'):
            r = g.sort_values('score', ascending=False).iloc[0]
            print(f"     {k:6s} par={r.par} d={int(r.d)}: entreno {r.suma_entreno:+.2f} | {r.suma_2022:+.2f} / {r.suma_2023:+.2f} / {r['suma_2024-25']:+.2f}   (actual {b0.suma_2022:+.2f} / {b0.suma_2023:+.2f} / {b0['suma_2024-25']:+.2f})")
        print('   cuántas salidas ganan a la actual: entreno', int((T.suma_entreno > b0.suma_entreno).sum()), 'de', len(T),
              '| de esas, también en 2022 y 2023:', int(((T.suma_entreno > b0.suma_entreno) & (T.suma_2022 > b0.suma_2022) & (T.suma_2023 > b0.suma_2023)).sum()))
