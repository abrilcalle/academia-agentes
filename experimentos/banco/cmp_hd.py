import pickle, numpy as np, json
A=pickle.load(open('m_hs.pkl','rb')); B=pickle.load(open('m_ds.pkl','rb'))
st={a['id']:a for a in json.load(open('lab/state/agents.json'))['agents']}
days=A['days']
for tf in ('1h','4h','1d'):
  ix=[k for k,i in enumerate(A['info']) if st.get(i['id'],{}).get('tf')==tf]
  sim=[k for k in ix if st[A['info'][k]['id']]['status']=='simulado']
  for nm,S in (('todos',ix),('simulado',sim)):
    out=[]
    for y in range(2018,2024):
      c=[k for k,d in enumerate(days) if d.year==y]
      ra=np.prod(1+A['R'][np.ix_(S,c)],axis=1)-1; rb=np.prod(1+B['R'][np.ix_(S,c)],axis=1)-1
      out.append(f"{y} {100*np.median(ra):+.1f}/{100*np.median(rb):+.1f}")
    print(tf,nm,len(S),' | '.join(out))
