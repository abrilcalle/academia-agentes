"""Plan (10/12/2026), paso 3 del orden de Abril: ¿los datos de la cadena (Coin Metrics Community: entradas y salidas de
exchanges, saldo en exchanges, MVRV, direcciones activas, transacciones, potencia de minado) y el dinero en stablecoins
(DefiLlama) avisan de la dirección de las cripto a 1-7 días, sobre todo de las caídas?
Mismo método que mac_prev.py: entrar al cierre de t (USDC), salir al cierre de t+h, 0,10 % ida y vuelta + interés de corto;
pasa si acierta > 50 % y gana de media en 2018-21 Y 2022 Y 2023. Control: señales barajadas por bloques de 20 días.
El dato del día d de Coin Metrics se publica al acabar el día; con RETRASO=1 se usa el del día anterior (robustez).
Solo datos hasta el 31/12/2023 (2026 no se mira).
Uso: python3 cadena_prev.py <carpeta data (nombres cortos)> <carpeta data/externo>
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
STB = serie('llama_stables')

def cad_signals(a):
    S = {}
    c = M.px[a]['close'].reindex(idx)
    base = M.signals(a)
    B, T = base['bajista50'], base['tend50']
    fin, fout, sex = serie(f'cm_{a}_FlowInExNtv'), serie(f'cm_{a}_FlowOutExNtv'), serie(f'cm_{a}_SplyExNtv')
    if fin is not None and fout is not None:
        net = fin - fout
        z1, z7 = zs(net, 90), zs(net.rolling(7).sum(), 90)
        S['entrada_neta_z>2'] = z1 > 2
        S['salida_neta_z<-2'] = z1 < -2
        S['entrada_neta7_z>1.5'] = z7 > 1.5
        S['salida_neta7_z<-1.5'] = z7 < -1.5
        S['entradas_pico_z>2.5'] = zs(fin, 90) > 2.5
        S['bajista50_y_entrada_neta7'] = B & (z7 > 1)
        S['tend50_y_salida_neta7'] = T & (z7 < -1)
    if sex is not None:
        S['saldo_exch_sube7d>1%'] = ret(sex, 7) > 0.01
        S['saldo_exch_cae7d>1%'] = ret(sex, 7) < -0.01
        S['saldo_exch_cae30d>3%'] = ret(sex, 30) < -0.03
        S['bajista50_y_saldo_sube'] = B & (ret(sex, 7) > 0.005)
    mv = serie(f'cm_{a}_CapMVRVCur')
    if mv is not None:
        S['mvrv>3'] = mv > 3
        S['mvrv<1'] = mv < 1
        S['mvrv_z365>2'] = zs(mv, 365) > 2
        S['mvrv_z365<-1.5'] = zs(mv, 365) < -1.5
        S['mvrv_cruza1_abajo'] = (mv < 1) & (mv.shift(1) >= 1)
        S['bajista50_y_mvrv>1.5'] = B & (mv > 1.5)
    for nm, s in (('dir', serie(f'cm_{a}_AdrActCnt')), ('tx', serie(f'cm_{a}_TxCnt'))):
        if s is None: continue
        m7, m30 = s.rolling(7).mean(), s.rolling(30).mean()
        S[f'{nm}_z60>2'] = zs(s, 60) > 2
        S[f'{nm}_z60<-1.5'] = zs(s, 60) < -1.5
        S[f'{nm}_m7>m30+10%'] = m7 > 1.1 * m30
        S[f'{nm}_m7<m30-10%'] = m7 < 0.9 * m30
        S[f'precio_sube_{nm}_cae'] = (ret(c, 7) > 0.05) & (m7 < 0.95 * m30)
        S[f'precio_cae_{nm}_sube'] = (ret(c, 7) < -0.05) & (m7 > 1.05 * m30)
    hr = serie(f'cm_{a}_HashRate')
    if hr is not None and a == 'btc':
        h30, h60 = hr.rolling(30).mean(), hr.rolling(60).mean()
        S['hash_ribbon_compra'] = (h30 > h60) & (h30.shift(1) <= h60.shift(1)) | ((h30 > h60) & ((h30.shift(20) < h60.shift(20))))
        S['hash_capitulacion'] = h30 < h60
    if STB is not None:
        g7, g30 = ret(STB, 7), ret(STB, 30)
        S['stables_sube7d>1%'] = g7 > 0.01
        S['stables_sube30d>4%'] = g30 > 0.04
        S['stables_cae7d'] = g7 < 0
        S['stables_cae30d'] = g30 < 0
        S['tend50_y_stables_sube'] = T & (g30 > 0.02)
        S['bajista50_y_stables_cae'] = B & (g30 < 0)
    return {k: v.reindex(idx).fillna(False).astype(bool) & c.notna() for k, v in S.items()}

MP.mac_signals = cad_signals

if __name__ == '__main__':
    print('stables', STB.first_valid_index(), 'señales btc', len(cad_signals('btc')), 'eth', len(cad_signals('eth')),
          'xrp', len(cad_signals('xrp')), 'sol', len(cad_signals('sol')))
    R = MP.run()
    R.to_csv(os.environ.get('OUT', 'cadena_prev.csv'), index=False)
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
