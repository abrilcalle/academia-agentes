# Banco (01/12/2026): cuánto dinero tienen los equipos base dentro de operaciones cada día (usa teams_base.pkl de m2tope.py TOPE=1).
import os,sys,pickle,numpy as np
S=os.getcwd(); sys.path.insert(0,'lab/src')
import equipos as eq
ns={'__file__':os.path.join(S,'m2ens.py')}
src=open('m2ens.py').read().split('if ENS == "form"')[0]
exec(src,ns)
M=ns['M'];days=M['days'];R,E,P,G,L=M['R'],M['E'],M['P'],M['G'],M['L']
T=pickle.load(open('teams_base.pkl','rb'))
for y in (2019,2020,2021,2022,2023):
    idx=[k for k,d in enumerate(days) if d.year==y]; s=slice(idx[0],idx[-1]+1)
    xs=[]
    for t in T[y][::6]:
        tm=t['team']; _,F=ns['simulate'](R[tm,s],E[tm,s],P[tm,s],G[tm,s],t['pr'],list(eq.PARAMS),L=L[tm,s],fx=ns['FXR'][s])
        x=(F[:,1:]*E[tm,s][:,:-1]).sum(0); xs.append(x)
    x=np.concatenate(xs); print(y,"en juego mediana %.0f%%  p90 %.0f%%  dias>85%% %.0f%% >70%% %.0f%% >50%% %.0f%%"%(np.median(x)*100,np.percentile(x,90)*100,(x>.85).mean()*100,(x>.7).mean()*100,(x>.5).mean()*100))
