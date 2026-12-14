"""14/12/2026 21:05: repite gdelt_btc.py con el tono de 'cripto' (GDELT, completo 2017-hoy) para las 4 cripto
(TEMA=cripto) o con el tono propio (TEMA=propio: ETH con 'ethereum', completo 2017-2024; el resto con 'cripto').
Antes (12/12 15:05): ¿el tono de las noticias de bitcoin (GDELT, diario desde 2017) avisa de la dirección de las 4 cripto
a 1-7 días? Mismo método que news_prev.py (pasa: acierta>50 % y gana de media en 2018-21, 2022 y 2023; control barajado).
Solo hay tono (no número de artículos) de bitcoin con 2018-23; se usa para las 4 cripto."""
import sys, os, numpy as np, pandas as pd
EXT = sys.argv[2]; sys.argv = sys.argv[:2]
import mapa_prev as M, mac_prev as MP
M.H = [1, 2, 3, 4, 7]; idx = M.idx
LAG = int(os.environ.get('RETRASO', '0'))
TEMA = os.environ.get('TEMA', 'cripto')
def tono(t):
    f = pd.read_csv(f'{EXT}/gdelt_tono_{t}.csv'); f.columns = ['date', 'v']
    T = f.assign(date=pd.to_datetime(f['date'])).set_index('date')['v'].astype(float).sort_index()
    return T[~T.index.duplicated()].reindex(idx).shift(LAG)
TT = {t: tono(t) for t in ('cripto', 'ethereum')}
def zs(s, n): return (s - s.rolling(n, min_periods=n // 2).mean()) / s.rolling(n, min_periods=n // 2).std()
def sig(a):
    T = TT['ethereum'] if (TEMA == 'propio' and a == 'eth') else TT['cripto']
    c = M.px[a]['close'].reindex(idx); base = M.signals(a); r1 = c / c.shift(1) - 1
    t60, t3 = zs(T, 60), zs(T.rolling(3).mean(), 60); t7 = zs(T.rolling(7).mean(), 90)
    d = T.diff(); S = {}
    for k in (1, 1.5, 2):
        S[f'tono_z<-{k}'] = t60 < -k; S[f'tono_z>{k}'] = t60 > k
    S['tono3d_z<-1.5'] = t3 < -1.5; S['tono3d_z>1.5'] = t3 > 1.5
    S['tono7d_z<-1'] = t7 < -1; S['tono7d_z>1'] = t7 > 1
    S['tono_cae1d'] = d < -d.rolling(60).std() * 1.5; S['tono_sube1d'] = d > d.rolling(60).std() * 1.5
    S['tono_mejora7d'] = T.rolling(7).mean() > T.rolling(30).mean() + T.rolling(60).std() * 0.5
    S['tono_empeora7d'] = T.rolling(7).mean() < T.rolling(30).mean() - T.rolling(60).std() * 0.5
    S['cae_tono_no_malo'] = (r1 < -0.04) & (t60 > -0.5); S['cae_tono_malo'] = (r1 < -0.04) & (t60 < -1)
    S['sube_tono_bueno'] = (r1 > 0.04) & (t60 > 1); S['sube_tono_no_bueno'] = (r1 > 0.04) & (t60 < 0.5)
    S['bajista50_y_tono_malo'] = base['bajista50'] & (t60 < -1); S['bajista50_y_tono_bueno'] = base['bajista50'] & (t60 > 1)
    S['tend50_y_tono_bueno'] = base['tend50'] & (t60 > 1); S['tend50_y_tono_malo'] = base['tend50'] & (t60 < -1)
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
R.to_csv(f'/tmp/claude-0/gdelt_{TEMA}_lag{LAG}.csv', index=False)
