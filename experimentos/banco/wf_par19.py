# 19/12/2026: compara equipo a equipo wf_res_<A>1095 frente a wf_res_<B>1095 (rentabilidad y meses en verde por año)
import pickle, sys, numpy as np
A, B = sys.argv[1], sys.argv[2]
TA = pickle.load(open(f'wf_res_{A}1095.pkl','rb')); TB = pickle.load(open(f'wf_res_{B}1095.pkl','rb'))
for y in [2019,2020,2021,2022,2023]:
    d = []; dm = []
    for k in TA:
        for pr in TA[k]:
            a, b = TA[k][pr][0][y], TB[k][pr][0][y]
            d.append((b['ret']-a['ret'])*100); dm.append((b['meses']-a['meses'])*12)
    d = np.array(d); dm = np.array(dm)
    print(y, f"mejoran {np.sum(d>0.5)} empeoran {np.sum(d<-0.5)} media {d.mean():+.1f} peor {d.min():+.1f} | meses verde {dm.mean():+.2f}")
