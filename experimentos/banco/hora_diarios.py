# Banco 18/12 15:05: ¿ejecutar cada hora mejora a los agentes DIARIOS?
# Cada agente diario (aprobado o en simulado) se calcula sobre velas diarias "ancladas" a cada hora h (día = 24 velas de 1 h
# que acaban a la hora h UTC) a partir de las velas de 1 h. Variantes (rentabilidad hora a hora, coste 0,08 % por cambio y
# interés del corto 0,0023 %/h):
#   A0   = vela diaria de las 0 h, ejecutada al cierre (lo que calcula hoy el sistema)
#   A0r8 = vela de las 0 h ejecutada 8 h tarde (lo real con GitHub una vez al día)
#   T24  = cada hora se decide 1/24 del dinero con la vela diaria que acaba de cerrar (24 tramos, ejecución cada hora)
#   ULT  = cada hora TODO el dinero sigue a la vela diaria que acaba de cerrar (lo más rápido)
# Salida: suma de log por periodo (entreno 2019–21, 2022, 2023, 2024–25) por agente y en cartera igual de todos.
import os, sys, glob, csv, json, pickle, datetime as dt, numpy as np
R = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(R, "src"))
from indicators import Ind
import diario, inventor
from strategies import signal

COST, BORROW = 0.0008, 0.000023


def load1h(a):
    ts, o, h, l, c, v = [], [], [], [], [], []
    for f in sorted(glob.glob(f"{R}/data/{a}_eur_1h/*.csv")):
        for r in csv.reader(open(f)):
            try: t = dt.datetime.fromisoformat(r[0])
            except Exception: continue
            ts.append(t); o.append(float(r[1])); h.append(float(r[2])); l.append(float(r[3])); c.append(float(r[4])); v.append(float(r[5]))
    ts = np.array(ts); idx = {t: i for i, t in enumerate(ts)}
    return ts, np.array(o), np.array(h), np.array(l), np.array(c), np.array(v)


def bars(H, anc):
    ts, o, h, l, c, v = H
    # vela k: horas que empiezan en anc, anc+1, ..., anc+23 (contiguas por fecha); se decide al cierre de la última
    hrs = np.array([t.hour for t in ts])
    starts = np.where(hrs == anc)[0]
    B = []
    for s in starts:
        e = s + 23
        if e >= len(ts) or (ts[e] - ts[s]).total_seconds() != 23 * 3600:
            continue
        B.append((s, e))
    s_, e_ = np.array([b[0] for b in B]), np.array([b[1] for b in B])
    O = o[s_]; C = c[e_]
    Hh = np.array([h[s:e + 1].max() for s, e in B]); Ll = np.array([l[s:e + 1].min() for s, e in B])
    V = np.array([v[s:e + 1].sum() for s, e in B])
    I = Ind(O, Hh, Ll, C, bpy=365, v=V)
    I.hour = [0] * len(B); I.dow = [ts[s].weekday() for s in s_]
    return I, e_


def expo(I, ag):
    J = diario.inverted(I) if ag.get("lado") == "corto" else I
    if ag.get("eleccion") == "propia":
        w = inventor.exposure(J, ag["regla"], None, 1)
    else:
        w = signal(J, ag["genome"], ag["params"], None)
    w = np.asarray(w, float)
    if ag.get("lado") == "corto":
        with np.errstate(invalid="ignore"):
            baj = np.nan_to_num(I.c < I.sma(200)).astype(bool)
        w = -w * baj
    return np.nan_to_num(w)


def hourly_pos(w, e, n, delay):
    dec = np.full(n, np.nan)
    dec[e] = w
    # ffill
    m = ~np.isnan(dec); idx = np.where(m, np.arange(n), 0); np.maximum.accumulate(idx, out=idx)
    f = np.where(m[idx], dec[idx], 0.0)
    p = np.zeros(n)
    k = 1 + delay
    p[k:] = f[:-k]
    return p


def pnl(p, r):
    tc = np.abs(np.diff(p, prepend=0.0)) * COST + np.where(p < 0, -p, 0) * BORROW
    return np.log1p(np.clip(p * r - tc, -0.99, None))


PER = {"entreno19_21": (dt.datetime(2019, 1, 1), dt.datetime(2022, 1, 1)), "2022": (dt.datetime(2022, 1, 1), dt.datetime(2023, 1, 1)),
       "2023": (dt.datetime(2023, 1, 1), dt.datetime(2024, 1, 1)), "2024_25": (dt.datetime(2024, 1, 1), dt.datetime(2026, 1, 1))}

if __name__ == "__main__":
    S = json.load(open(f"{R}/state/agents.json"))
    cfg = json.load(open(f"{R}/config.json"))
    D = [a for a in S["agents"] if a["status"] in ("simulado", "aprobado") and a["tf"] == "1d" and a.get("estilo") is None]
    out = {}
    for mkt in ("btc", "eth", "sol", "xrp"):
        ags = [a for a in D if (a.get("activo") or cfg["mercado"]).split("-")[0].lower() == mkt]
        if not ags: continue
        H = load1h(mkt); ts, c = H[0], H[4]; n = len(c)
        r = np.zeros(n); r[1:] = c[1:] / c[:-1] - 1
        gap = np.zeros(n, bool); gap[1:] = np.array([(ts[i] - ts[i - 1]).total_seconds() != 3600 for i in range(1, n)]); r[gap] = 0
        mask = {k: (ts >= a) & (ts < b) for k, (a, b) in PER.items()}
        anc = {hh: bars(H, hh) for hh in range(24)}
        for ag in ags:
            P = {}
            for hh in range(24):
                I, e = anc[hh]
                w = expo(I, ag)
                P[hh] = hourly_pos(w, e, n, 0)
                if hh == 0:
                    P["r8"] = hourly_pos(w, e, n, 8)
            var = {"A0": P[0], "A0r8": P["r8"], "T24": np.mean([P[h] for h in range(24)], axis=0)}
            # ULT: cada hora, la posición de la vela que acaba de cerrar
            hr = np.array([t.hour for t in ts]); ult = np.zeros(n)
            for hh in range(24):
                sel = ((hr - 1) % 24 == hh)  # la hora t sigue a la vela que cerró en la hora anterior (cuyo ancla es (hora+1)%24)
            # más simple: la vela que cierra al final de la hora t-1 es la del ancla (hora(t-1)+1)%24 = hora(t)
            for hh in range(24):
                sel = hr == hh
                ult[sel] = P[hh][sel]
            var["ULT"] = ult
            res = {k: {pk: float(pnl(p, r)[m].sum()) for pk, m in mask.items()} for k, p in var.items()}
            res["anclas"] = {hh: {pk: float(pnl(P[hh], r)[m].sum()) for pk, m in mask.items()} for hh in range(24)}
            res["meta"] = dict(name=ag["name"], mkt=mkt, lado=ag.get("lado", "alza"), status=ag["status"])
            out[ag["id"]] = res
            print(ag["name"], mkt, ag.get("lado", "alza"), {k: [round(res[k][p], 2) for p in PER] for k in ("A0", "A0r8", "T24", "ULT")}, flush=True)
    pickle.dump(out, open(os.environ.get("OUT", "hora_diarios.pkl"), "wb"))
