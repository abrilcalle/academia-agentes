# 16/12/2026 15:05: resumen de wf_res_<TAG>1095.pkl (18 equipo-años por año)
import pickle,sys,numpy as np,os,sys
sys.path.insert(0,'lab/src'); import equipos as eq
goal=dict(semanas_en_verde_pct=50,ganancia_minima_anual_pct=10,caida_maxima_pct=25)
for tag in sys.argv[1:]:
    T=pickle.load(open(f'wf_res_{tag}1095.pkl','rb'))
    rows=[r[0] for res in T.values() for r in res.values()]
    s=f'{tag:7s} '; tot=0
    for y in [2019,2020,2021,2022,2023]:
        n=sum(not eq.fails(r[y],goal) for r in rows); tot+=n
        s+=f"{y}:{n:2d} {np.mean([r[y]['ret'] for r in rows])*100:+4.0f}% m{np.mean([r[y]['meses'] for r in rows])*12:.1f} dd{np.mean([r[y]['dd'] for r in rows])*100:.0f} | "
    print(s+f'tot {tot}/90')
