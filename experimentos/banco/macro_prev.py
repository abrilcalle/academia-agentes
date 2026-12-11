"""Laboratorio (11/12/2026), paso 1 del orden de Abril REPETIDO con los datos que faltaban: Nasdaq (Nasdaq.com), dólar
(BCE, EUR/USD invertido), bono a 2 y 10 años (Tesoro de EE. UU.) y volatilidad del Nasdaq (VXN, CBOE), todos sin clave.
El 09/12 solo había VIX y oro. Mismas señales y método que mac_prev.py (entrar al cierre, 1-7 días, alza y corto,
0,10 % + interés de corto; pasa si acierta > 50 % y gana en 2018-21 Y 2022 Y 2023; control: señales barajadas por
bloques de 20 días, 10 veces), más curva de tipos (10 años - 2 años) y VXN. RETRASO=1: dato del día anterior.
Uso: python3 macro_prev.py <carpeta data> <carpeta data/externo>
"""
import sys, os, numpy as np, pandas as pd
import mac_prev as MP
M = MP.M
NAS, _ = MP.serie('macro_nasdaq')
EUR, _ = MP.serie('macro_eurusd')
B10, _ = MP.serie('macro_bono10')
B2, _ = MP.serie('macro_bono2')
VXN, _ = MP.serie('macro_vxn')
MP.NAS, MP.SPX, MP.USD, MP.B10 = NAS, None, 1 / EUR, B10
base_signals = MP.mac_signals

def macro_signals(a):
    S = base_signals(a)
    c = M.px[a]['close'].reindex(M.idx)
    b = M.signals(a)
    curva = B10 - B2
    S['curva_inv'] = curva < 0
    S['curva_sube25pb_20d'] = (curva - curva.shift(20)) > 0.25
    S['curva_cae25pb_20d'] = (curva - curva.shift(20)) < -0.25
    S['bono2_sube25pb_20d'] = (B2 - B2.shift(20)) > 0.25
    S['bono2_cae25pb_20d'] = (B2 - B2.shift(20)) < -0.25
    S['vxn>30'] = VXN > 30
    S['vxn_sube20%_5d'] = MP.ret(VXN, 5) > 0.20
    S['vxn_cae20%_5d'] = MP.ret(VXN, 5) < -0.20
    S['bajista50_y_vxn_sube'] = b['bajista50'] & (MP.ret(VXN, 5) > 0.15)
    S['nas_cae1d>1.5_y_bajista50'] = b['bajista50'] & (MP.ret(NAS, 1) < -0.015)
    S['nas_sube1d>1.5_y_tend50'] = b['tend50'] & (MP.ret(NAS, 1) > 0.015)
    return {k: v.reindex(M.idx).fillna(False).astype(bool) & c.notna() for k, v in S.items()}

MP.mac_signals = macro_signals

if __name__ == '__main__':
    for nm, s in (('nasdaq', NAS), ('eurusd', EUR), ('bono10', B10), ('bono2', B2), ('vxn', VXN), ('vix', MP.VIX), ('oro', MP.ORO)):
        print(nm, None if s is None else (s.first_valid_index(), int(s.notna().sum())))
    print('señales por activo', len(macro_signals('btc')))
    R = MP.run()
    R.to_csv(os.environ.get('OUT', 'macro_prev.csv'), index=False)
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
