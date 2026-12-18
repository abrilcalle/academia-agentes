"""(18/12/2026 10:05) ¿Dónde se mira el STOP de los agentes de ruptura? Pista de los toros del 18/12: Ruptura ETH ↓ tenía
stop del 5 % y cerró el 17/12 con −6,4 % (ETH tocó +8,5 % dentro de la vela de 4 h) porque el stop se mira al cierre de la
vela de 4 h. Variantes (mismas entradas que los agentes integrados):
  cierre4h  = como ahora (cierre de la vela de 4 h)
  cierre1h  = se mira al cierre de cada vela de 1 h (necesita ejecutar cada hora)
  orden     = orden stop puesta en el exchange (salta dentro de la vela al nivel; si la vela abre más allá, a la apertura);
              paga 0,05 % extra de deslizamiento
con stop 3/5/8/12 % (y sin stop). También para la ruptura de 1 h de alza (hoy sin stop). Se elige SOLO con 2018-21 y se mide en
2022 y 2023 (2024-25 informativo). Coste 0,16 % + interés del corto. Uso: python3 ruptura_stopint.py"""
import sys, numpy as np, pandas as pd
import ruptura_agente as RA, ruptura_1h as R1
import importlib
RA4 = importlib.reload(importlib.import_module('ruptura_agente'))
AS = ('btc', 'eth', 'xrp', 'sol')
D4 = {a: RA4.load(a) for a in AS}
D1 = {a: R1.load1h(a) for a in AS}
COST, SIH, SLIP = 0.0016, 0.000023, 0.0005
PER = {'entreno': (2018, 2021), '2022': (2022, 2022), '2023': (2023, 2023), '2024-25': (2024, 2025)}

def sim(a, tf, lado, n, v, stop, modo, dias=3):
    h1 = D1[a]; ts1 = h1.index; o, hi, lo, c = (h1[k].values for k in ('open', 'high', 'low', 'close'))
    pos = pd.Series(np.arange(len(ts1)), index=ts1)
    if tf == '4h':
        df = D4[a]; sig = np.where(RA4.signal(df, n, v, lado))[0]
        # cierre de la vela de 4 h que empieza en t = cierre de la vela de 1 h t+3h
        ends = [pos.get(t + pd.Timedelta(hours=3)) for t in df.index[sig]]
        yrs = df.index.year.values[sig]
    else:
        sig = np.where(RA4.signal(h1, n, v, lado))[0]; ends = list(sig); yrs = ts1.year.values[sig]
    out, yy, busy, N = [], [], -1, len(c)
    for e, y in zip(ends, yrs):
        if e is None or np.isnan(e): continue
        e = int(e)
        if e <= busy or e + 1 >= N: continue
        p0 = c[e]; tend = ts1[e] + pd.Timedelta(days=dias)
        k = min(int(np.searchsorted(ts1.values, tend.to_datetime64())), N - 1); px = c[k]; slip = 0
        if stop:
            lvl = p0 * (1 - lado * stop)
            for j in range(e + 1, k + 1):
                if modo == 'orden':
                    if lado == 1 and lo[j] <= lvl: px = min(o[j], lvl); k = j; slip = SLIP; break
                    if lado == -1 and hi[j] >= lvl: px = max(o[j], lvl); k = j; slip = SLIP; break
                else:
                    if modo == 'cierre4h' and tf == '4h' and (ts1[j].hour % 4) != 3: continue
                    if lado * (c[j] / p0 - 1) <= -stop: px = c[j]; k = j; break
        r = lado * (px / p0 - 1) - COST - slip - (SIH * (k - e) if lado == -1 else 0)
        out.append(r); yy.append(y); busy = k
    return np.array(out), np.array(yy)

AG = {'4h alza': ('4h', 1, 20, 1.5, 0.05), '4h corto': ('4h', -1, 20, 2.5, 0.05), '1h alza': ('1h', 1, 168, 3.0, 0.0)}
if __name__ == '__main__':
    for ag, (tf, lado, n, v, st0) in AG.items():
        rows = []
        for modo in ('cierre4h', 'cierre1h', 'orden'):
            if tf == '1h' and modo == 'cierre4h': continue
            for stop in (0.0, 0.03, 0.05, 0.08, 0.12):
                if stop == 0 and modo != 'cierre1h': continue
                R, Y = [], []
                for a in AS:
                    r, y = sim(a, tf, lado, n, v, stop, modo); R.append(r); Y.append(y)
                R, Y = np.concatenate(R), np.concatenate(Y)
                row = dict(modo=modo if stop else 'sin stop', stop=stop)
                for p, (y0, y1) in PER.items():
                    m = (Y >= y0) & (Y <= y1); x = R[m]
                    row[f'n_{p}'] = len(x); row[f'suma_{p}'] = np.log1p(x).sum(); row[f'media_{p}'] = 100 * x.mean()
                rows.append(row)
        T = pd.DataFrame(rows)
        print(f'== {ag} (actual: stop {st0}, {"cierre4h" if tf == "4h" else "sin stop"})')
        print(T[['modo', 'stop', 'n_entreno', 'suma_entreno', 'media_entreno', 'suma_2022', 'media_2022', 'suma_2023', 'media_2023', 'suma_2024-25']].round(3).to_string())
