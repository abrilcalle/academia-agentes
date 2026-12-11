"""Laboratorio (11/12/2026), sustituto de las noticias GDELT (atascadas por 429): ¿la ATENCIÓN del público (visitas
diarias a Wikipedia en inglés: Bitcoin, Ethereum, XRP, Solana, Cryptocurrency) avisa de la dirección a 1-7 días,
sobre todo de las caídas? Paper de referencia (Frontiers in Blockchain 2019, 2015-19, sin prueba fuera de muestra):
si las visitas suben, vender a 2 días (contrario). Mismo método que cadena_prev.py / mac_prev.py: entrar al cierre de t,
salir al cierre de t+h, 0,10 % + interés de corto; pasa si acierta > 50 % y gana de media en 2018-21 Y 2022 Y 2023.
Control: señales barajadas por bloques de 20 días (10 veces). Wikimedia publica el día d al acabar el día (UTC), igual que
la vela: RETRASO=1 usa el del día anterior (robustez). Solo hasta el 31/12/2023.
Uso: python3 wiki_prev.py <carpeta data (nombres cortos)> <carpeta data/externo>
"""
import sys, os, numpy as np, pandas as pd
EXT = sys.argv[2] if len(sys.argv) > 2 else 'data/externo'
sys.argv = sys.argv[:2]
import mapa_prev as M
import mac_prev as MP
MP.EXT = EXT
M.H = [1, 2, 3, 4, 7]
idx = M.idx
LAG = int(os.environ.get('RETRASO', '0'))

def serie(n):
    p = f'{EXT}/{n}.csv'
    if not os.path.exists(p):
        return None
    f = pd.read_csv(p); f.columns = ['date', 'v']
    s = f.assign(date=pd.to_datetime(f['date'])).set_index('date')['v'].astype(float).sort_index()
    s = s[~s.index.duplicated()]
    return s.reindex(s.index.union(idx)).ffill(limit=3).reindex(idx).shift(LAG)

zs, ret = MP.zs, MP.ret
TEMA = {'btc': 'bitcoin', 'eth': 'ethereum', 'xrp': 'xrp', 'sol': 'solana'}
CRI = serie('wiki_cripto')

def wiki_signals(a):
    S = {}
    c = M.px[a]['close'].reindex(idx)
    base = M.signals(a)
    B, T = base['bajista50'], base['tend50']
    for nm, v in (('w', serie(f'wiki_{TEMA[a]}')), ('cri', CRI)):
        if v is None or v.dropna().empty: continue
        lv = np.log(v.clip(lower=1))
        d1 = lv.diff()
        z60, z90 = zs(lv, 60), zs(lv, 90)
        m7, m30 = v.rolling(7).mean(), v.rolling(30).mean()
        S[f'{nm}_sube1d'] = d1 > 0                       # señal del paper (contraria: corto)
        S[f'{nm}_sube1d>20%'] = d1 > np.log(1.2)
        S[f'{nm}_cae1d>15%'] = d1 < np.log(0.85)
        S[f'{nm}_z60>2'] = z60 > 2
        S[f'{nm}_z90>2.5'] = z90 > 2.5
        S[f'{nm}_z60<-1.5'] = z60 < -1.5
        S[f'{nm}_m7>m30x1.3'] = m7 > 1.3 * m30
        S[f'{nm}_m7<m30x0.8'] = m7 < 0.8 * m30
        S[f'{nm}_bajista_y_pico'] = B & (z60 > 1.5)
        S[f'{nm}_tend_y_pico'] = T & (z60 > 1.5)
        S[f'{nm}_cae7d5%_y_pico'] = (ret(c, 7) < -0.05) & (z60 > 1.5)
        S[f'{nm}_sube7d5%_y_pico'] = (ret(c, 7) > 0.05) & (z60 > 1.5)
        S[f'{nm}_sube7d_atencion_cae'] = (ret(c, 7) > 0.05) & (m7 < 0.9 * m30)
        S[f'{nm}_cae7d_atencion_cae'] = (ret(c, 7) < -0.05) & (m7 < 0.9 * m30)
    w = serie(f'wiki_{TEMA[a]}')
    if w is not None and CRI is not None and a != 'btc':
        rel = np.log(w.clip(lower=1)) - np.log(CRI.clip(lower=1))
        S['rel_z60>2'] = zs(rel, 60) > 2
        S['rel_z60<-1.5'] = zs(rel, 60) < -1.5
    return {k: v.reindex(idx).fillna(False).astype(bool) & c.notna() for k, v in S.items()}

MP.mac_signals = wiki_signals

if __name__ == '__main__':
    for a in TEMA:
        s = serie(f'wiki_{TEMA[a]}'); print(a, None if s is None else (s.first_valid_index(), int(s.notna().sum())), 'señales', len(wiki_signals(a)))
    R = MP.run()
    R.to_csv(os.environ.get('OUT', 'wiki_prev.csv'), index=False)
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
    # señal del paper, tal cual: visitas suben -> corto 2 días; bajan -> largo 2 días
    for a in TEMA:
        r = R[(R.act == a) & (R.h == 2) & (R.senal == 'w_sube1d')]
        if len(r): print('paper', a, r[cols].round(4).to_string(header=False))
