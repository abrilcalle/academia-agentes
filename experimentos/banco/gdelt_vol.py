"""20/12/2026 21:05: ¿el NÚMERO de artículos sobre bitcoin en GDELT (volumen de noticias, completo 2017-2026 desde hoy)
avisa de la dirección de BTC/ETH/SOL/XRP a 1-7 días? Mismo método que gdelt_tema.py / news_prev.py (pasa: acierta > 50 %
y gana de media en 2018-21, 2022 y 2023; control: señales barajadas por bloques, 20 veces). RETRASO=1 usa el dato del día anterior.
Uso: python3 gdelt_vol.py <carpeta data> <carpeta externo>"""
import sys, os, numpy as np, pandas as pd
EXT = sys.argv[2]; sys.argv = sys.argv[:2]
import mapa_prev as M, mac_prev as MP
M.H = [1, 2, 3, 4, 7]; idx = M.idx
LAG = int(os.environ.get('RETRASO', '0'))
f = pd.read_csv(f'{EXT}/gdelt_vol_bitcoin.csv'); f.columns = ['date', 'v']
V = f.assign(date=pd.to_datetime(f['date'])).set_index('date')['v'].astype(float).sort_index()
V = V[~V.index.duplicated()].reindex(idx)
V = np.log1p(V).shift(LAG)
def zs(s, n): return (s - s.rolling(n, min_periods=n // 2).mean()) / s.rolling(n, min_periods=n // 2).std()
def sig(a):
    c = M.px[a]['close'].reindex(idx); base = M.signals(a); r1 = c / c.shift(1) - 1
    r3 = c / c.shift(3) - 1
    z30, z60 = zs(V, 30), zs(V, 60); z3 = zs(V.rolling(3).mean(), 60); z7 = zs(V.rolling(7).mean(), 90)
    S = {}
    for k in (1, 1.5, 2):
        S[f'vol_z60>{k}'] = z60 > k
    S['vol_z60<-1'] = z60 < -1; S['vol_z30>2'] = z30 > 2
    S['vol3d_z>1.5'] = z3 > 1.5; S['vol7d_z>1'] = z7 > 1; S['vol7d_z<-1'] = z7 < -1
    S['vol_salta1d'] = V.diff() > V.diff().rolling(60).std() * 2
    S['cae4_vol_alto'] = (r1 < -0.04) & (z60 > 1); S['cae4_vol_normal'] = (r1 < -0.04) & (z60 < 0.5)
    S['sube4_vol_alto'] = (r1 > 0.04) & (z60 > 1); S['sube4_vol_normal'] = (r1 > 0.04) & (z60 < 0.5)
    S['cae3d10_vol_alto'] = (r3 < -0.10) & (z3 > 1); S['sube3d10_vol_alto'] = (r3 > 0.10) & (z3 > 1)
    S['bajista50_vol_alto'] = base['bajista50'] & (z60 > 1); S['bajista50_vol_bajo'] = base['bajista50'] & (z60 < -1)
    S['tend50_vol_alto'] = base['tend50'] & (z60 > 1); S['tend50_vol_bajo'] = base['tend50'] & (z60 < -1)
    S['vol_baja_tras_pico'] = (z3.shift(3) > 1.5) & (z60 < 0.5)
    return {k: v.reindex(idx).fillna(False).astype(bool) & c.notna() for k, v in S.items()}
MP.mac_signals = sig
R = MP.run()
print('LAG', LAG, 'combinaciones', len(R), 'con datos', int(R.datos.sum()), 'pasan', int(R.pasa.sum()), 'baten', int(R.bate.sum()),
      {s: (int(R[R.lado == s].pasa.sum()), int(R[R.lado == s].bate.sum())) for s in 'LC'})
az = []
for s in range(20):
    Rs = MP.run(shuffle_seed=s)
    az.append((int(Rs.pasa.sum()), int(Rs.bate.sum()), int(Rs[Rs.lado == 'C'].pasa.sum())))
print('azar media (pasan, baten, pasan C)', np.mean(az, axis=0).round(1), 'p(pasan>=real)', np.mean([x[0] >= R.pasa.sum() for x in az]))
cols = ['act', 'h', 'senal', 'lado', 'n_ent', 'acierto_ent', 'media_ent', 'n_22', 'acierto_22', 'media_22', 'n_23', 'acierto_23', 'media_23', 'bate']
pd.set_option('display.width', 250); print(R[R.pasa][cols].round(4).to_string())
