"""17/12/2026 10:05: ¿las noticias de CryptoPanic (número de noticias y votos de los usuarios, historial 2017-2025 de
github.com/soheilrahsaz/cryptoNewsDataset) avisan de la dirección de las 4 cripto a 1-7 días?
Mismo método que gdelt_tema.py / news_prev.py (pasa: acierta >50 % y gana de media en 2018-21, 2022 y 2023; control barajado).
FUENTE=propio (noticias de la propia moneda) o todas (ALL). RETRASO=1 usa las noticias del día anterior.
Ojo: los votos se acumulan después de publicar (pueden llevar información del futuro); el número de noticias no."""
import sys, os, numpy as np, pandas as pd
CP = sys.argv[2]; sys.argv = sys.argv[:2]
import mapa_prev2 as M; sys.modules['mapa_prev'] = M
import mac_prev as MP
M.PER = {'ent': ('2021-03-01', '2021-12-31'), '22': ('2022-01-01', '2022-12-31'), '23': ('2023-01-01', '2023-12-31'), '2425': ('2024-01-01', '2025-11-30')}
M.H = [1, 2, 3, 4, 7]; idx = M.idx
LAG = int(os.environ.get('RETRASO', '0'))
FUENTE = os.environ.get('FUENTE', 'propio')
SOLO_N = os.environ.get('SOLO_N', '0') == '1'   # solo señales del número de noticias (sin votos)
D = pd.read_csv(CP, parse_dates=['fecha'])
def serie(mon):
    f = D[D.moneda == mon].set_index('fecha').sort_index()
    f = f.reindex(idx).fillna(0)
    return f.shift(LAG)
def zs(s, n): return (s - s.rolling(n, min_periods=n // 2).mean()) / s.rolling(n, min_periods=n // 2).std()
def sig(a):
    F = serie(a.upper() if FUENTE == 'propio' else 'ALL')
    c = M.px[a]['close'].reindex(idx); r1 = c / c.shift(1) - 1; r3 = c / c.shift(3) - 1
    base = M.signals(a)
    att = zs(np.log1p(F['n']), 60); att3 = zs(np.log1p(F['n'].rolling(3).sum()), 90)
    S = {}
    for k in (1.5, 2):
        S[f'atencion_z>{k}'] = att > k
    S['atencion_z<-1'] = att < -1
    S['atencion3d_z>1.5'] = att3 > 1.5
    S['cae_con_atencion'] = (r1 < -0.04) & (att > 1); S['cae_sin_atencion'] = (r1 < -0.04) & (att < 0)
    S['sube_con_atencion'] = (r1 > 0.04) & (att > 1); S['sube_sin_atencion'] = (r1 > 0.04) & (att < 0)
    S['cae3d_atencion_alta'] = (r3 < -0.08) & (att3 > 1.5)
    if not SOLO_N:
        pos, neg, imp = F['positive'].rolling(3).sum(), F['negative'].rolling(3).sum(), F['important'].rolling(3).sum()
        sent = (pos - neg) / (pos + neg + 5)
        sz = zs(sent, 90)
        nsh = zs(neg / (F['n'].rolling(3).sum() + 1), 90)
        iz = zs(np.log1p(imp), 90)
        for k in (1, 1.5):
            S[f'votos_z<-{k}'] = sz < -k; S[f'votos_z>{k}'] = sz > k
        S['negativos_z>1.5'] = nsh > 1.5; S['negativos_z>2'] = nsh > 2
        S['importantes_z>1.5'] = iz > 1.5
        S['importantes_y_negativos'] = (iz > 1) & (sz < -1); S['importantes_y_positivos'] = (iz > 1) & (sz > 1)
        S['cae_votos_malos'] = (r1 < -0.04) & (sz < -1); S['cae_votos_no_malos'] = (r1 < -0.04) & (sz > -0.5)
        S['bajista50_y_votos_malos'] = base['bajista50'] & (sz < -1); S['tend50_y_votos_buenos'] = base['tend50'] & (sz > 1)
    ok = pd.Series(idx >= pd.Timestamp('2021-03-01'), index=idx)  # antes de 2021 el dataset casi no tiene noticias (≈1 al día)
    return {k: v.reindex(idx).fillna(False).astype(bool) & c.notna() & ok for k, v in S.items()}
MP.mac_signals = sig
_run = MP.run
def run2(shuffle_seed=None):
    R = _run(shuffle_seed)
    R['datos'] = (R.n_ent >= 12) & (R.n_22 >= 8) & (R.n_23 >= 8) & (R.n_2425 >= 8)
    R['pasa'] = R.datos & (R.acierto_ent > .5) & (R.acierto_22 > .5) & (R.acierto_23 > .5) & (R.acierto_2425 > .5) & \
        (R.media_ent > 0) & (R.media_22 > 0) & (R.media_23 > 0) & (R.media_2425 > 0)
    R['bate'] = R.pasa & (R.media_ent > R.base_ent) & (R.media_22 > R.base_22) & (R.media_23 > R.base_23) & (R.media_2425 > R.base_2425)
    return R
MP.run = run2
R = MP.run()
print('FUENTE', FUENTE, 'RETRASO', LAG, 'SOLO_N', SOLO_N, 'combinaciones', len(R), 'con datos', int(R.datos.sum()), 'pasan', int(R.pasa.sum()),
      'baten', int(R.bate.sum()), {s: (int(R[R.lado == s].pasa.sum()), int(R[R.lado == s].bate.sum())) for s in 'LC'})
az = []
for s in range(20):
    Rs = MP.run(shuffle_seed=s)
    az.append((int(Rs.pasa.sum()), int(Rs.bate.sum()), int(Rs[Rs.lado == 'C'].pasa.sum())))
print('azar media (pasan, baten, pasan C)', np.mean(az, axis=0).round(1), 'p(pasan>=real)', np.mean([x[0] >= R.pasa.sum() for x in az]),
      'p(C>=real)', np.mean([x[2] >= R[R.lado == 'C'].pasa.sum() for x in az]))
cols = ['act', 'h', 'senal', 'lado', 'n_ent', 'acierto_ent', 'media_ent', 'n_22', 'acierto_22', 'media_22', 'n_23', 'acierto_23', 'media_23', 'n_2425', 'acierto_2425', 'media_2425', 'bate']
pd.set_option('display.width', 250); print(R[R.pasa][cols].round(4).to_string())
os.makedirs('/tmp/claude-0', exist_ok=True)
R.to_csv(f'/tmp/claude-0/cp2_{FUENTE}_lag{LAG}_n{int(SOLO_N)}.csv', index=False)
