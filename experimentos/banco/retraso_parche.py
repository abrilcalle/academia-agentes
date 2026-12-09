# Banco (09/12/2026 15:05): ejecución con retraso. RETRASO_H=H (horas UTC tras el cierre en que arranca la ejecución diaria).
# Agentes diarios: la señal del cierre se ejecuta al precio de la hora H del día siguiente (a mercado, taker + deslizamiento).
# Agentes de 1 h / 4 h: solo pueden cambiar de posición una vez al día, a la hora H (con lo que saben a esa hora).
# RET_SOLO=diarios|horarios aplica el retraso solo a ese grupo. Sin RETRASO_H, igual que el código (al cierre / cada hora).
# RET_MKT=1 (sin retraso): agentes diarios a mercado en vez de orden limitada (control del coste).
import sys
L = sys.argv[1]
p = L + "/src/equipos.py"; s = open(p).read()
old = """    elif variante == "vela_tarde":
        w = np.r_[0.0, np.asarray(w)[:-1]]
    r = run(mk.I, w, h, mk.n - 1, cfg)"""
new = """    elif variante == "vela_tarde":
        w = np.r_[0.0, np.asarray(w)[:-1]]
    import os as _os, types as _ty
    _RH, _solo = _os.environ.get("RETRASO_H"), _os.environ.get("RET_SOLO", "")
    I_run = mk.I
    if _RH is None and _os.environ.get("RET_MKT") and mk.bpd == 1:
        cfg = dict(cfg, limit=False)
    if _RH is not None:
        H = int(_RH)
        if mk.bpd == 1 and _solo != "horarios":
            m1 = ac.m(dict(ag, tf="1h"))
            po = {t: float(o) for t, o in zip(m1.ts, m1.I.o)}
            PH = np.array([po.get(t + dt.timedelta(hours=H), float(o)) for t, o in zip(mk.ts, mk.I.o)])
            I0 = mk.I
            _fx = getattr(I0, "fx", None)
            I_run = _ty.SimpleNamespace(o=PH, h=I0.h, l=I0.l, c=I0.c, bpy=I0.bpy, fx=_fx)
            if _fx is not None:
                I_run.o_u, I_run.h_u, I_run.l_u, I_run.c_u = PH / _fx, I0.h_u, I0.l_u, I0.c_u
            cfg = dict(cfg, limit=False)
        elif mk.bpd > 1 and _solo != "diarios":
            step = 24 // mk.bpd
            hrs = mk.I.hour
            w = np.asarray(w, float); w2 = np.zeros_like(w); last = 0.0
            for i in range(len(w)):
                if (hrs[i] + step) % 24 == H % 24:
                    last = w[i]
                w2[i] = last
            w = w2
    r = run(I_run, w, h, mk.n - 1, cfg)"""
assert old in s
s = s.replace(old, new, 1)
open(p, "w").write(s)
print("parcheado")
