# 19/12/2026 15:05: de la matriz con oro (OUTM=mat19g.pkl python3 m1side.py, con loc/paxg_1d.csv y loc/paxg_1h) saca la base sin
# los 16 agentes de oro (mat19b.pkl) y enseña lo que gana cada agente de oro por año.
import pickle, numpy as np
M = pickle.load(open('mat19g.pkl', 'rb')); info, days = M['info'], M['days']
g = [k for k, i in enumerate(info) if i['activo'] == 'PAXG-EUR']
for k in g:
    print(info[k]['name'], info[k]['side'], {y: round((np.prod(1 + M['R'][k][[d.year == y for d in days]]) - 1) * 100, 1) for y in range(2020, 2024)})
keep = [k for k in range(len(info)) if k not in set(g)]
B = {x: (M[x][keep] if x in 'REPGL' else M[x]) for x in M}; B['info'] = [info[k] for k in keep]
pickle.dump(B, open('mat19b.pkl', 'wb'))
