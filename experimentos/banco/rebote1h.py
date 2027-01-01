"""(01/01/2027 15:05) AGENTES DEL REBOTE CON OTRA LÓGICA, juzgados en las 14 cripto a la vez y mirando CADA HORA
(como la vigía ahora). Paso 2 de la línea del 31/12 en direccion.md.
Familias (todas con el cierre diario de ayer bajo la media de 50, compra 1 h después de la señal = retraso real de la vigía):
 caída rápida (6/12 h), caída lenta (72 h), RSI de 1 h muy bajo, amplitud (varias cripto caen a la vez), caída + vuelta
 del volumen (primera vela verde con volumen tras caída), y la regla actual de la vigía como referencia.
Se mide también SOLO LO QUE AÑADE: operaciones cuya entrada no coincide con una operación abierta de la vigía actual.
Elección con 2018-21 (peor año de la media por operación; >= 60 % de mercados en positivo; >= 80 op).
Validación fijada antes de mirar: 2022 y 2023 por separado media > 0 y z frente a 200 entradas al azar (mismas horas
bajo la media de 50) > 1. 2024-25 solo para informar. 2026 no se usa."""
import sys, itertools, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/academia-agentes/experimentos/banco')
from vigia_ops import carga
COST = 0.0016
DATA = carga(); MK = list(DATA)
def rsi(c, k):
    d = np.diff(c, prepend=c[0]); up = pd.Series(np.maximum(d, 0)).ewm(alpha=1/k).mean().values
    dn = pd.Series(np.maximum(-d, 0)).ewm(alpha=1/k).mean().values
    return 100 - 100 / (1 + up / (dn + 1e-12))
# alineado común para amplitud
idx = DATA['btc'].index
for a in MK: idx = idx.union(DATA[a].index)
R24 = pd.DataFrame({a: DATA[a].close / DATA[a].close.shift(24) - 1 for a in MK}).reindex(idx)
def señales(a):
    df = DATA[a]; c = df.close.values; v = df.volume.values; o = df.open.values; b = df.bajo50.values
    S = pd.Series; out = {}
    with np.errstate(invalid='ignore', divide='ignore'):
        r = lambda n: c / S(c).shift(n).values - 1
        out[('vigia actual', 24, .15)] = r(24) < -.15
        for n, ts in ((6, (.08, .10, .12)), (12, (.10, .12, .15)), (72, (.20, .25, .30))):
            for t in ts: out[('caida', n, t)] = r(n) < -t
        for k in (14, 24):
            rr = rsi(c, k)
            for t in (15, 20, 25): out[('rsi1h<', k, t)] = rr < t
        br = (R24.reindex(df.index) < -.10).sum(1).values
        for kk in (4, 7, 10):
            out[('amplitud', kk, .10)] = (br >= kk) & (r(24) < -.10)
        vm = S(v).rolling(48).mean().shift(1).values
        for t in (.08, .12):
            for vv in (2, 3):
                out[('caida+vela verde vol', t, vv)] = (S(r(24)).rolling(6).min().values < -t) & (c > o) & (v / vm > vv)
    return {k: m & b for k, m in out.items()}
SG = {a: señales(a) for a in MK}
def trades(a, m, hold, delay=1, yrs=None):
    c = DATA[a].close.values; ts = DATA[a].index; y = ts.year.values; out = []; busy = -1
    for i in np.where(m)[0]:
        j0 = i + delay
        if j0 <= busy or j0 + hold >= len(c): continue
        if yrs and not (yrs[0] <= y[j0] <= yrs[1]): continue
        out.append((j0, y[j0], c[j0 + hold] / c[j0] - 1 - COST)); busy = j0 + hold
    return out
# operaciones de la vigía actual (para medir lo que añade)
VIG = {}
for a in MK:
    occ = np.zeros(len(DATA[a]), bool)
    for j0, _, _ in trades(a, SG[a][('vigia actual', 24, .15)], 24): occ[j0:j0 + 25] = True
    VIG[a] = occ
filas = []
for key in SG['btc']:
    for hold in (12, 24, 48):
        for solo_nuevo in (False, True):
            if key[0] == 'vigia actual' and solo_nuevo: continue
            per = {}
            for a in MK:
                m = SG[a][key] & ((~VIG[a]) if solo_nuevo else True)
                per[a] = trades(a, m, hold)
            res = {}
            for nm, (y0, y1) in (('18', (2018, 2018)), ('19', (2019, 2019)), ('20', (2020, 2020)), ('21', (2021, 2021)),
                                 ('22', (2022, 2022)), ('23', (2023, 2023)), ('24-25', (2024, 2025))):
                r = [x for a in MK for (_, y, x) in per[a] if y0 <= y <= y1]
                res[nm] = (len(r), np.mean(r) if r else np.nan)
            ent = [x for a in MK for (_, y, x) in per[a] if y <= 2021]
            mp = [np.mean([x for (_, y, x) in per[a] if y <= 2021]) for a in MK if sum(1 for t in per[a] if t[1] <= 2021) >= 3]
            filas.append(dict(key=key, hold=hold, nuevo=solo_nuevo, res=res, n=len(ent),
                              peor=np.nanmin([res[y][1] if res[y][0] >= 10 else np.nan for y in ('18', '19', '20', '21')] + [np.inf]),
                              fpos=np.mean(np.array(mp) > 0) if mp else 0, per=per))
rng = np.random.default_rng(0)
def azar(f, y0, y1):
    """z frente a 200 juegos de entradas al azar entre las horas bajo la media de 50 del mismo año."""
    mus = []
    real = [x for a in MK for (_, y, x) in f['per'][a] if y0 <= y <= y1]
    if len(real) < 3: return np.nan
    pools = {}
    for a in MK:
        k = sum(1 for t in f['per'][a] if y0 <= t[1] <= y1)
        if k: pools[a] = (k, np.where(DATA[a].bajo50.values & (DATA[a].index.year >= y0) & (DATA[a].index.year <= y1))[0])
    c = {a: DATA[a].close.values for a in pools}
    for _ in range(200):
        xs = []
        for a, (k, pool) in pools.items():
            ii = rng.choice(pool[pool + f['hold'] < len(c[a])], k, replace=False)
            xs += list(c[a][ii + f['hold']] / c[a][ii] - 1 - COST)
        mus.append(np.mean(xs))
    return (np.mean(real) - np.mean(mus)) / (np.std(mus) + 1e-12)
fmt = lambda f: ' | '.join(f"{y} {f['res'][y][0]:3d} {100*f['res'][y][1]:+5.2f}%" for y in f['res'] if f['res'][y][0])
print('REFERENCIA:'); [print(' ', f['key'], f['hold'], 'h:', fmt(f)) for f in filas if f['key'][0] == 'vigia actual']
for nuevo in (False, True):
    cand = [f for f in filas if f['nuevo'] == nuevo and f['key'][0] != 'vigia actual' and f['n'] >= 80 and f['fpos'] >= .6]
    cand.sort(key=lambda f: -f['peor'])
    print(f"\n===== {'SOLO LO QUE AÑADE a la vigía' if nuevo else 'REGLA ENTERA'}: {len(cand)} de {sum(1 for f in filas if f['nuevo']==nuevo)} pasan el filtro del entreno; las 6 mejores por familia")
    vistos = set(); k = 0
    for f in cand:
        if f['key'][0] in vistos: continue
        vistos.add(f['key'][0]); k += 1
        z22, z23 = azar(f, 2022, 2022), azar(f, 2023, 2023)
        ok = f['res']['22'][1] > 0 and f['res']['23'][1] > 0 and z22 > 1 and z23 > 1
        print(f"  {f['key']} {f['hold']} h (mercados + {100*f['fpos']:.0f} %): {fmt(f)} | z22 {z22:+.1f} z23 {z23:+.1f} -> {'PASA' if ok else 'no'}")
        if k == 6: break
print('\n===== TODAS (mejor plazo por regla en el entreno), solo lo que añade:')
for key in SG['btc']:
    fs = [f for f in filas if f['key'] == key and f['nuevo']]
    if not fs: continue
    f = max(fs, key=lambda f: f['peor'] if np.isfinite(f['peor']) else -9)
    print(f"  {key} {f['hold']} h n {f['n']} merc+ {100*f['fpos']:.0f}%: {fmt(f)}")
