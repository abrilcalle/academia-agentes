"""Plan (09/12/2026), paso 2 del orden de Abril: ¿las noticias (GDELT: tono medio y número de artículos por día, desde
2017) avisan de la dirección de las cripto a 1-7 días ("si sale una noticia mala, apostar a la baja")?
Mismo método que mac_prev.py / mapa_prev.py: entrar al cierre de t (USDC), salir al cierre de t+h, 0,10 % ida y vuelta +
interés de corto, sin solapar; pasa si acierta > 50 % y gana de media en 2018-21 Y 2022 Y 2023; bate si además gana más
que estar siempre de ese lado. Control: señales barajadas por bloques de 20 días (10 veces). El dato del día d (UTC) se
conoce al cierre de la vela de d; RETRASO=1 usa el del día anterior. Solo datos hasta el 31/12/2023.
Uso: python3 news_prev.py <carpeta data (nombres cortos)> <carpeta data/externo>
"""
import sys, os, numpy as np, pandas as pd
EXT = sys.argv[2] if len(sys.argv) > 2 else 'data/externo'
sys.argv = sys.argv[:2]
import mapa_prev as M
import mac_prev as MP
M.H = [1, 2, 3, 4, 7]
idx = M.idx
LAG = int(os.environ.get('RETRASO', '0'))
TEMA = {'btc': 'bitcoin', 'eth': 'ethereum', 'sol': 'solana', 'xrp': 'xrp'}

def serie(n):
    p = f'{EXT}/{n}.csv'
    if not os.path.exists(p):
        return None
    f = pd.read_csv(p); f.columns = ['date', 'v']
    s = f.assign(date=pd.to_datetime(f['date'])).set_index('date')['v'].astype(float).sort_index()
    s = s[~s.index.duplicated()]
    return s.reindex(idx).shift(LAG)   # sin rellenar: GDELT tiene todos los días

def zs(s, n):
    return (s - s.rolling(n, min_periods=n // 2).mean()) / s.rolling(n, min_periods=n // 2).std()

def news_signals(a):
    S = {}
    c = M.px[a]['close'].reindex(idx)
    base = M.signals(a)
    r1 = c / c.shift(1) - 1
    for nm, tema in (('prop', TEMA[a]), ('cripto', 'cripto')):
        T, V = serie(f'gdelt_tono_{tema}'), serie(f'gdelt_vol_{tema}')
        if T is None or V is None:
            continue
        lv = np.log1p(V)
        t60, t7 = zs(T, 60), zs(T.rolling(3).mean(), 60)
        v60 = zs(lv, 60)
        S[f'{nm}_tono_z<-2'] = t60 < -2
        S[f'{nm}_tono_z<-1'] = t60 < -1
        S[f'{nm}_tono_z>1'] = t60 > 1
        S[f'{nm}_tono_z>2'] = t60 > 2
        S[f'{nm}_tono3d_z<-1.5'] = t7 < -1.5
        S[f'{nm}_tono3d_z>1.5'] = t7 > 1.5
        S[f'{nm}_tono_cae1d'] = (T - T.shift(1)) < -T.diff().rolling(60).std() * 1.5
        S[f'{nm}_vol_z>2'] = v60 > 2
        S[f'{nm}_vol_z>1'] = v60 > 1
        S[f'{nm}_vol_z<-1'] = v60 < -1
        S[f'{nm}_vol_alto_tono_malo'] = (v60 > 1) & (t60 < -1)
        S[f'{nm}_vol_alto_tono_bueno'] = (v60 > 1) & (t60 > 1)
        S[f'{nm}_vol_alto_y_cae'] = (v60 > 1.5) & (r1 < -0.03)
        S[f'{nm}_vol_alto_y_sube'] = (v60 > 1.5) & (r1 > 0.03)
        S[f'{nm}_cae_tono_no_malo'] = (r1 < -0.04) & (t60 > -0.5)   # caída sin noticia mala: ¿rebote?
        S[f'bajista50_y_{nm}_tono_malo'] = base['bajista50'] & (t60 < -1)
        S[f'tend50_y_{nm}_tono_bueno'] = base['tend50'] & (t60 > 1)
        S[f'tend50_y_{nm}_tono_malo'] = base['tend50'] & (t60 < -1)
    return {k: v.reindex(idx).fillna(False).astype(bool) & c.notna() for k, v in S.items()}

if __name__ == '__main__':
    MP.mac_signals = news_signals
    R = MP.run()
    R.to_csv(os.environ.get('OUT', 'news_prev.csv'), index=False)
    print('combinaciones', len(R), 'con datos', int(R.datos.sum()), 'pasan', int(R.pasa.sum()), 'baten base', int(R.bate.sum()))
    print('por lado (pasan/baten):', {s: (int(R[R.lado == s].pasa.sum()), int(R[R.lado == s].bate.sum())) for s in 'LC'})
    az = []
    for s in range(10):
        Rs = MP.run(shuffle_seed=s)
        az.append((int(Rs.pasa.sum()), int(Rs.bate.sum()), int(Rs[Rs.lado == 'C'].pasa.sum()), int(Rs[Rs.lado == 'C'].bate.sum())))
    print('azar (pasan, baten, pasan C, baten C):', az, 'media', np.mean(az, axis=0).round(1))
    pd.set_option('display.width', 250); pd.set_option('display.max_rows', 300)
    cols = ['act', 'h', 'senal', 'lado', 'n_ent', 'acierto_ent', 'media_ent', 'n_22', 'acierto_22', 'media_22', 'n_23', 'acierto_23', 'media_23', 'bate']
    print(R[R.pasa].sort_values(['lado', 'media_22'], ascending=False)[cols].round(4).to_string())
