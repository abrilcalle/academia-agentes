"""(21/12/2026 21:05) Versión simétrica de ruptura_cociente.py: las 12 parejas ordenadas (A,B), solo «A rompe al alza
frente a B con volumen de A» → comprar A / vender B. Así no se mezcla «comprar la alt» con «comprar BTC»."""
import itertools, numpy as np, pandas as pd, ruptura_cociente as RC, ruptura_agente as RA
for a, b in list(RC.PAIRS):
    P = RC.PAIRS[(a, b)]; RC.PAIRS[(b, a)] = dict(ix=P['ix'], ca=P['cb'], cb=P['ca'], va=P['vb'], vb=P['va'], yr=P['yr'])
rng = np.random.default_rng(1); rows = []
for n, v, hd, stop in itertools.product((20, 40, 60, 90, 180), (0, 1.5, 2.0, 3.0), (1, 2, 3, 5), (0, 0.03, 0.05)):
    e = RC.evalua(n, v, hd, stop, 1)
    rows.append(dict(n=n, v=v, h=hd, stop=stop, **{f'{k}_{p}': e[p][k] for p in RA.PER for k in ('n', 'hit', 'media')}))
T = pd.DataFrame(rows); ok = T[T.n_entreno >= 100].copy(); ok['score'] = ok.media_entreno * np.sqrt(ok.n_entreno)
print('comb', len(T), 'media>0 entreno', int((ok.media_entreno > 0).sum()), 'y 2022 y 2023 >0:', int(((ok.media_entreno > 0) & (ok.media_2022 > 0) & (ok.media_2023 > 0)).sum()))
best = ok.sort_values('score', ascending=False).head(6)
print(best[['n', 'v', 'h', 'stop', 'n_entreno', 'hit_entreno', 'media_entreno', 'n_2022', 'media_2022', 'n_2023', 'media_2023', 'media_2024-25']].round(4).to_string())
b = best.iloc[0]
for delay in (0, 1):
    e = RC.evalua(int(b.n), b.v, int(b.h), b.stop, 1, delay, rng, NS=200)
    print(f'ELEGIDA n={int(b.n)} v={b.v} d={int(b.h)} stop={b.stop} retraso {delay}:', ' | '.join(f"{p}: {e[p]['n']} op {100*e[p]['hit']:.0f}% {100*e[p]['media']:+.2f}% (azar {100*e[p].get('azar',0):+.2f}, z {e[p].get('z',0):+.2f})" for p in RA.PER))
print('por pareja:')
for key in RC.PAIRS:
    e = RC.evalua(int(b.n), b.v, int(b.h), b.stop, 1, pares=[key])
    print('  ', key, ' / '.join(f"{100*e[p]['media']:+.2f}({e[p]['n']})" if e[p]['n'] else '—' for p in RA.PER))
# ¿solo BTC como pata corta / larga?
for nom, ks in (('alt vs BTC (comprar alt)', [k for k in RC.PAIRS if k[1] == 'btc']), ('BTC vs alt (comprar BTC)', [k for k in RC.PAIRS if k[0] == 'btc'])):
    e = RC.evalua(int(b.n), b.v, int(b.h), b.stop, 1, 0, rng, NS=200, pares=ks)
    print(nom, ' | '.join(f"{p}: {e[p]['n']} {100*e[p]['media']:+.2f}% z {e[p].get('z',0):+.2f}" for p in RA.PER))
