# Banco 16/12: matriz "fix" (ENTPEND) con el retraso real de la ejecución en los días que añade el arreglo:
# el primer día de esas operaciones el equipo entra a la hora H UTC (no a las 00 h). R' = R - dir*(p_H/p_0 - 1). OUTM
import os, pickle, glob, numpy as np, datetime as dt, csv
S = os.path.dirname(os.path.abspath(__file__)); H = int(os.environ.get("H", "8"))
B = pickle.load(open("mat_b16.pkl", "rb")); F = pickle.load(open("mat_f16.pkl", "rb"))
days = F["days"]; pos = {d: k for k, d in enumerate(days)}
px = {}
for a in ("btc", "eth", "sol", "xrp", "paxg"):
    o0, oh, c = {}, {}, {}
    for f in sorted(glob.glob(f"loc/{a}_1h/*.csv")):
        for r in csv.reader(open(f)):
            try: ts = dt.datetime.fromisoformat(r[0])
            except Exception: continue
            d = ts.date()
            if ts.hour == 0: o0[d] = float(r[1])
            if ts.hour == H: oh[d] = float(r[1])
            if ts.hour == 23: c[d] = float(r[4])
    px[a] = (o0, oh, c)
R = F["R"].copy(); n = 0
for j, inf in enumerate(F["info"]):
    a = inf["activo"].split("-")[0].lower(); o0, oh, cc = px.get(a, ({}, {}, {}))
    for t in range(1, len(days)):
        if F["P"][j, t-1] > 0 and B["P"][j, t-1] <= 0 and F["E"][j, t-1] > 0.05:
            d = days[t]
            if d not in o0 or d not in oh: continue
            adj = oh[d] / o0[d] - 1
            dr = -1 if inf["short"] else inf["side"]
            if dr == 0:  # agente de los dos lados: el sentido sale de si su resultado del día va con el mercado
                m = cc.get(d, o0[d]) / o0[d] - 1
                dr = 1 if R[j, t] * m >= 0 else -1
            R[j, t] = R[j, t] - dr * adj; n += 1
F["R"] = R
pickle.dump(F, open(os.environ.get("OUTM", f"mat_f16h{H}.pkl"), "wb")); print("ajustados", n)
