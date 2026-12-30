# Banco 30/12/2026 15:05: matriz sin los 4 agentes de CORTO de ruptura (Ruptura X ↓), a partir de m_s.pkl (m1side.py).
# Uso: python3 sinrupc_mat.py ; después bash run30.sh (equipos a fecha 2019-23, ventana 3 años, cada 4 lunes, plazo 4).
import pickle
M = pickle.load(open('m_s.pkl', 'rb'))
keep = [j for j, i in enumerate(M['info']) if not ('Ruptura' in i['name'] and i['short'])]
N = dict(M)
for k in 'REPGL': N[k] = M[k][keep]
N['info'] = [M['info'][j] for j in keep]
pickle.dump(N, open('mat_sinrupc.pkl', 'wb'))
