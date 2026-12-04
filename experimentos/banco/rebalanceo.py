"""'Demonio de Shannon' (cosechar la volatilidad rebalanceando): mantener una parte fija W en las cripto
(a partes iguales entre las disponibles) y el resto en USDC, y volver a esa parte cuando se desvía.
No adivina dirección: compra lo que ha bajado y vende lo que ha subido (entre cripto y frente a USDC).
Mide, año a año (cada año empieza de cero, como la prueba de los equipos), en EUR:
  rentabilidad, semanas en verde, caída máxima, cumple objetivo_equipo, y la 'prima de rebalanceo'
  frente a comprar las mismas partes el 1 de enero y no tocarlas.
Variantes: W, banda de desviación (relativa) o calendario, y puerta de tendencia (media 50 d que sube).
Uso: python rebalanceo.py   (lee data/*_eur_1h y data/usdc_eur_1d.csv; corta en 2024-01-01)."""
import numpy as np, pandas as pd, glob, os, itertools
D = os.environ.get('DATA', 'data')
COST = 0.0008          # 0,05 % comisión + 0,03 % deslizamiento por lado (pares USDC)
CORTE = '2024-01-01'
usdc = pd.read_csv(f'{D}/usdc_eur_1d.csv', parse_dates=['ts']).set_index('ts')['close']

def carga(a):
    fs = sorted(glob.glob(f'{D}/{a}_eur_1h/*.csv'))
    df = pd.concat(pd.read_csv(f, parse_dates=['ts']) for f in fs).drop_duplicates('ts').set_index('ts').sort_index()
    df = df[df.index < CORTE]
    return df['close'].resample('4h').last()

A = ['btc', 'eth', 'xrp', 'sol']
P = pd.concat({a: carga(a) for a in A}, axis=1)          # precios en EUR, velas de 4 h
P = P[P.index >= '2018-01-01'].ffill(limit=6)
fx = usdc.reindex(P.index.floor('D')).ffill().values     # EUR por USDC
Pu = P.div(fx, axis=0)                                    # precios en USDC
# puerta de tendencia diaria (la del equipo: cierre > media 50 d y media sube vs hace 10 d), en USDC, conocida al cierre del día anterior
Dd = Pu.resample('1D').last()
m50 = Dd.rolling(50).mean()
gate_d = ((Dd > m50) & (m50 > m50.shift(10))).shift(1)
gate = pd.DataFrame(gate_d.reindex(P.index.floor('D')).fillna(False).values.astype(bool), index=P.index, columns=A)

def sim(year, W, banda=None, cada=None, puerta=False, solo_cambios=False):
    """Simula un año. banda: desviación relativa de la parte de cada cripto que dispara el rebalanceo.
    cada: rebalanceo por calendario cada N velas de 4 h. Devuelve serie de valor en EUR (empieza en 1)."""
    idx = (P.index >= f'{year}-01-01') & (P.index < f'{year+1}-01-01')
    pu = Pu.values[idx]; f = fx[idx]; g = gate.values[idx]; ts = P.index[idx]
    n = len(pu)
    hold = np.zeros(4); cash = 1.0 / f[0]       # en USDC
    vals = np.zeros(n); turnover = 0.0
    for i in range(n):
        px = pu[i]; ok = ~np.isnan(px)
        if puerta: act = ok & g[i]
        else: act = ok
        tot = cash + np.nansum(hold * np.where(ok, px, 0))
        k = act.sum()
        tgt = np.zeros(4)
        if k: tgt[act] = W / ok.sum() if puerta else W / k   # con puerta: cada cripto su parte fija, si su puerta está cerrada esa parte va a USDC
        cur = np.where(ok, hold * np.nan_to_num(px) / tot, 0)
        do = False
        if i == 0: do = True
        elif cada and i % cada == 0: do = True
        elif banda is not None:
            for j in range(4):
                if not ok[j]: continue
                if tgt[j] == 0 and cur[j] > 1e-9: do = True
                elif tgt[j] > 0 and abs(cur[j] / tgt[j] - 1) > banda: do = True
        if cada is None and banda is None and i > 0: do = False
        if do:
            for j in range(4):
                if not ok[j]: continue
                if solo_cambios and i > 0 and not ((tgt[j] == 0) != (cur[j] < 1e-9)): continue
                dv = (tgt[j] - cur[j]) * tot
                if abs(dv) < 1e-12: continue
                cost = abs(dv) * COST; turnover += abs(dv) / tot
                hold[j] += dv / px[j]; cash -= dv + cost
        vals[i] = (cash + np.nansum(hold * np.where(ok, px, 0))) * f[i]
    s = pd.Series(vals, index=ts)
    return s, turnover

def met(s):
    s = s / s.iloc[0]
    wk = s.resample('W').last(); wr = wk.pct_change().dropna()
    ret = s.iloc[-1] - 1
    dd = (1 - s / s.cummax()).max()
    win = (wr > 0).mean()
    ok = win > 0.5 and ret >= 0.10 and dd <= 0.25
    return ret, win, dd, ok

YS = [2018, 2019, 2020, 2021, 2022, 2023]
Ws = [0.2, 0.35, 0.5, 0.7, 1.0]
modos = [('hold', None, None), ('banda5', 0.05, None), ('banda10', 0.10, None), ('banda20', 0.20, None),
         ('banda40', 0.40, None), ('diario', None, 6), ('semanal', None, 42)]
rows = []
for puerta in [False, True]:
    for W in Ws:
        for nm, b, c in modos:
            for y in YS:
                s, to = sim(y, W, b, c, puerta)
                r, w, d, ok = met(s)
                rows.append(dict(puerta=puerta, W=W, modo=nm, y=y, ret=r, win=w, dd=d, ok=ok, rot=to))
    for W in Ws:   # control: misma puerta sin rebalancear (entra con W/n al abrirse la puerta, sale al cerrarse, deja correr)
        for y in YS:
            s, to = sim(y, W, 0.99, None, True, True)
            r, w, d, ok = met(s)
            rows.append(dict(puerta=True, W=W, modo='sin_rebal', y=y, ret=r, win=w, dd=d, ok=ok, rot=to))
R = pd.DataFrame(rows).drop_duplicates(['puerta', 'W', 'modo', 'y'])
R.to_csv(os.environ.get('OUT', 'rebalanceo_res.csv'), index=False)
pd.set_option('display.width', 250)
for puerta in [False, True]:
    print(f'\n=== puerta de tendencia: {puerta} ===  (ret % · semanas en verde % · caída %; * = cumple)')
    for W in Ws:
        for nm, b, c in modos + ([('sin_rebal', 0, 0)] if puerta else []):
            sub = R[(R.puerta == puerta) & (R.W == W) & (R.modo == nm)].set_index('y')
            cel = ' | '.join(f"{sub.ret[y]*100:+5.0f} {sub.win[y]*100:3.0f} {sub.dd[y]*100:3.0f}{'*' if sub.ok[y] else ' '}" for y in YS)
            print(f'W{W:<4} {nm:8} rot{sub.rot.mean():5.1f} | {cel}')
    # prima de rebalanceo frente a hold, por año (mediana sobre W)
    base = R[(R.puerta == puerta) & (R.modo == 'hold')].set_index(['W', 'y']).ret
    print('prima frente a hold (puntos %, media sobre W):')
    for nm, _, _ in modos[1:]:
        sub = R[(R.puerta == puerta) & (R.modo == nm)].set_index(['W', 'y']).ret
        pr = ((1 + sub) / (1 + base) - 1).groupby(level=1).mean() * 100
        print(f'  {nm:8}', ' '.join(f'{y}:{pr[y]:+5.1f}' for y in YS))
