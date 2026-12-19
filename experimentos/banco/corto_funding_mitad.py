# 19/12/2026 10:05: como corto_funding_mat.py pero en vez de bloquear, los cortos abiertos con financiación (Binance) del día < UMB
# van a FAC del tamaño (R y E de esa operación × FAC). Salida OUTM. Luego wf_form.py + wf_run.py (WIN=1095 CADA=4 MAXD=4).
import os
exec(open('corto_funding.py').read().split("YS = range")[0].replace("print(","(lambda *a,**k:None)("))
U = float(os.environ.get('UMB', '0')); FAC = float(os.environ.get('FAC', '0.5'))
M2 = dict(M); R2 = M['R'].copy(); E2 = M['E'].copy(); n = 0
for j, t, a in zip(J, T0, ACTJ):
    f = F1[a][t]
    if np.isnan(f) or f >= U: continue
    e = np.abs(E2[j]) > 0.05; s1 = t
    while s1 + 1 < len(days) and e[s1 + 1]: s1 += 1
    E2[j, t:s1 + 1] *= FAC; R2[j, t + 1:s1 + 2] *= FAC; n += 1
M2['R'], M2['E'] = R2, E2
pickle.dump(M2, open(os.environ.get('OUTM', 'mat18m.pkl'), 'wb')); print('a medio tamaño', n)
