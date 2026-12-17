import sys, os, numpy as np, pandas as pd
CP = sys.argv[2]; sys.argv = sys.argv[:2]
import mapa_prev2 as M
idx = M.idx
PER = {'ent': ('2021-03-01', '2021-12-31'), '22': ('2022-01-01', '2022-12-31'), '23': ('2023-01-01', '2023-12-31'), '2425': ('2024-01-01', '2025-11-30'), '18-20': ('2018-01-01','2020-12-31')}
D = pd.read_csv(CP, parse_dates=['fecha'])
def zs(s, n): return (s - s.rolling(n, min_periods=n // 2).mean()) / s.rolling(n, min_periods=n // 2).std()
for a in ('xrp','btc','eth','sol'):
  c = M.px[a]['close'].reindex(idx); r1 = c / c.shift(1) - 1
  for lag in (0,1):
    for src in (a.upper(),'ALL'):
      F = D[D.moneda == src].set_index('fecha').sort_index().reindex(idx).fillna(0).shift(lag)
      att = zs(np.log1p(F['n']), 60)
      for h in (1,3):
        f = M.fwd(a, h)
        out=[]
        for nm, s in (('cae4', r1 < -0.04), ('cae4_sin_aten', (r1 < -0.04) & (att < 0)), ('cae4_con_aten', (r1 < -0.04) & (att >= 0))):
          row=[]
          for pn,(d0,d1) in PER.items():
            sel = pd.Series((idx >= d0) & (idx <= d1), index=idx)
            n, hit, mu = M.stats(s.fillna(False) & sel, f, 'L', h)
            row.append('%s n%d %.0f%% %+.2f%%' % (pn, n, 100*hit if n else 0, 100*mu if n else 0))
          out.append(nm+': '+' | '.join(row))
        if src=='ALL' and lag==1 or src!='ALL' and lag==0:
          print(a, 'lag', lag, src, 'h', h); [print('   ', o) for o in out]
