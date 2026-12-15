"""15/12/2026 10:05: SEÑALES DE ALERTA TEMPRANA («ralentización crítica») como aviso de caídas.
Idea (preprint de Garcia Seuma, arXiv, 29/07/2026, siete cascadas de liquidación de BTC 2022-25): antes de muchas caídas
suben la varianza y la autocorrelación de orden 1 de los rendimientos de alta frecuencia, y la varianza del flujo comprador
(taker) baja. Nunca probado aquí. Se mide con el mismo método que mapa_prev / mac_prev / gdelt_tema:
entrar al cierre de t, salir al cierre de t+h (h = 1,2,3,4,7), 0,10 % ida y vuelta + interés de corto, sin solapar;
pasa si acierta > 50 % y gana de media en 2018-21 Y 2022 Y 2023; control: señales barajadas por bloques de 20 días (20 veces).
Señales calculadas con las velas de 1 h de cada cripto hasta las 23 h del día t (se conocen al cierre de t) y con el flujo
de órdenes de Binance BTC/EUR (desde 2020; se aplica a las 4). RETRASO=1: dato del día anterior. 2026 no se mira.
Uso: python3 alerta_prev.py <data (nombres largos)> <data/externo>
"""
import sys, os, numpy as np, pandas as pd
D = sys.argv[1]
EXT = sys.argv[2]; sys.argv = sys.argv[:2]
import mapa_prev as M, mac_prev as MP
M.H = [1, 2, 3, 4, 7]; idx = M.idx
LAG = int(os.environ.get('RETRASO', '0'))

def load_1h(a):
    fd = f'{D}/{a}_eur_1h'
    df = pd.concat([pd.read_csv(f'{fd}/{f}', parse_dates=['ts']) for f in sorted(os.listdir(fd)) if f < '2024'])
    df = df.drop_duplicates('ts').set_index('ts').sort_index()
    return df['close']

def daily_feats(r, W):
    """varianza y autocorrelación de orden 1 de los rendimientos horarios en W días, con fecha del día de cierre"""
    n = 24 * W
    rv = r.rolling(n, min_periods=n * 2 // 3).var()
    ac = r.rolling(n, min_periods=n * 2 // 3).corr(r.shift(1))
    d = pd.DataFrame({'rv': rv, 'ac': ac}).resample('1D').last()
    return d.reindex(idx).shift(LAG)

def zs(s, n=180): return (s - s.rolling(n, min_periods=60).mean()) / s.rolling(n, min_periods=60).std()

FE = {}
for a in M.ACT:
    c = load_1h(a); r = np.log(c).diff().clip(-0.2, 0.2)
    FE[a] = {W: daily_feats(r, W) for W in (3, 7, 14)}
# flujo de BTC: proporción de compras agresivas por hora
fd = f'{D}/btc_eur_flujo_1h'
fl = pd.concat([pd.read_csv(f'{fd}/{f}', parse_dates=['ts']) for f in sorted(os.listdir(fd)) if f < '2024']).drop_duplicates('ts').set_index('ts').sort_index()
q = (fl['taker_buy'] / fl['volume']).where(fl['volume'] > 0)
FV = {}
for W in (3, 7):
    n = 24 * W
    v = q.rolling(n, min_periods=n // 2).var().resample('1D').last().reindex(idx).shift(LAG)
    FV[W] = v

def sig(a):
    c = M.px[a]['close'].reindex(idx); base = M.signals(a)
    S = {}
    for W in (3, 7, 14):
        f = FE[a][W]; rv, ac = f['rv'], f['ac']
        zr, za = zs(rv), zs(ac)
        S[f'ac{W}_z>1'] = za > 1; S[f'ac{W}_z>1.5'] = za > 1.5; S[f'ac{W}_z<-1'] = za < -1
        S[f'rv{W}_z>1'] = zr > 1; S[f'rv{W}_z<-1'] = zr < -1
        # ralentización crítica: suben a la vez varianza y autocorrelación respecto a la ventana anterior
        csd = (rv > rv.shift(W) * 1.2) & (ac > ac.shift(W) + 0.05)
        S[f'csd{W}'] = csd
        S[f'csd{W}_y_bajista50'] = csd & base['bajista50']
        S[f'csd{W}_y_tend50'] = csd & base['tend50']
    # vuelta a la calma: varianza baja y autocorrelación negativa (mercado que corrige solo)
    S['ac7<-0.05_rv7_bajo'] = (FE[a][7]['ac'] < -0.05) & (zs(FE[a][7]['rv']) < 0)
    for W in (3, 7):
        z = zs(FV[W])
        S[f'flujo_var{W}_z<-1'] = z < -1; S[f'flujo_var{W}_z<-1.5'] = z < -1.5; S[f'flujo_var{W}_z>1'] = z > 1
        S[f'flujo_var{W}_cae30%'] = FV[W] < FV[W].shift(W) * 0.7
        S[f'flujo_var{W}_cae_y_bajista50'] = (FV[W] < FV[W].shift(W) * 0.7) & base['bajista50']
    return {k: v.reindex(idx).fillna(False).astype(bool) & c.notna() for k, v in S.items()}

MP.mac_signals = sig
R = MP.run()
print('RETRASO', LAG, 'combinaciones', len(R), 'con datos', int(R.datos.sum()), 'pasan', int(R.pasa.sum()), 'baten', int(R.bate.sum()),
      {s: (int(R[R.lado == s].pasa.sum()), int(R[R.lado == s].bate.sum())) for s in 'LC'})
az = []
for s in range(20):
    Rs = MP.run(shuffle_seed=s)
    az.append((int(Rs.pasa.sum()), int(Rs.bate.sum()), int(Rs[Rs.lado == 'C'].pasa.sum())))
print('azar media (pasan, baten, pasan C)', np.mean(az, axis=0).round(1), 'p(pasan>=real)', np.mean([x[0] >= R.pasa.sum() for x in az]))
cols = ['act', 'h', 'senal', 'lado', 'n_ent', 'acierto_ent', 'media_ent', 'n_22', 'acierto_22', 'media_22', 'n_23', 'acierto_23', 'media_23', 'bate']
pd.set_option('display.width', 250); print(R[R.pasa][cols].round(4).to_string())
# resumen por familia y lado (cuántas pasan)
R['fam'] = R.senal.str.replace(r'[0-9.]+', '', regex=True)
print(R[R.pasa].groupby(['fam', 'lado']).size().to_string())
R.to_csv(f'/tmp/claude-0/alerta_lag{LAG}.csv', index=False)
