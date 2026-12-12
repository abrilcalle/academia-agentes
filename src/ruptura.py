"""Agentes de RUPTURA CON VOLUMEN en velas de 4 horas (laboratorio, 12/12/2026).

Alza: compra cuando la vela cierra por encima del máximo de las 20 velas anteriores con un volumen mayor que 1,5 veces
la media de esas 20 velas. Corto: vende en corto cuando cierra por debajo del mínimo de las 20 velas anteriores con un
volumen mayor que 2,5 veces la media. Mantiene 3 días (18 velas) o sale antes si pierde un 5 % (stop).

Reglas elegidas SOLO con 2018-21 (experimentos/banco/ruptura_agente.py) y una misma regla para las 4 cripto. Es el
primer tipo de agente que gana a entradas al azar fuera del entreno (dos lados juntos: z +2,2 en 2022 y +1,7 en 2023)
y, dentro de los equipos (banco a fecha 2019-23), los equipos eligen sus agentes en corto como su corto: cumplen 87 de
90 equipo-años frente a 83, en 2022 16 de 18 (+45 %) frente a 13 (+23 %) y en 2023 18 de 18 (+28 %) frente a +26 %.

(12/12/2026 21:05) Alza en velas de 1 HORA: compra cuando la vela de 1 h cierra por encima del máximo de las 168 velas
anteriores (7 días) con 3 veces el volumen medio; mantiene 3 días, sin stop. Elegida solo con 2018-21
(experimentos/banco/ruptura_1h.py); fuera del entreno gana al azar (z +1,7 en 2022 y +1,5 en 2023; 1 h tarde, +2,1 y +1,6).
En el banco a fecha 2019-23 los equipos ganan más en 2022 (+45 → +55 %, caída 19 → 15 %) y 2023 (+28 → +29 %); con la
vecina (volumen 2×) 2022 +54 % y 2023 +38 %. El corto en 1 h no gana al azar y no se usa.
"""
import numpy as np

REGLAS = {
    "alza": dict(n=20, vol=1.5, dias=3, stop=0.05),
    "corto": dict(n=20, vol=2.5, dias=3, stop=0.05),
    "alza_1h": dict(n=168, vol=3.0, dias=3, stop=0.0, tf="1h"),  # (12/12/2026 21:05)
}
MERCADOS = ("BTC-EUR", "ETH-EUR", "XRP-EUR", "SOL-EUR")


def _rolling(x, n, fn):
    out = np.full(len(x), np.nan)
    if len(x) > n:
        win = np.lib.stride_tricks.sliding_window_view(x, n)  # win[k] = x[k:k+n]
        out[n:] = fn(win[:-1], axis=1)  # para la vela i: las n velas anteriores (sin la actual)
    return out


def exposure(I, bpd, regla):
    """Exposición vela a vela: +1 en alza, -1 en corto, 0 fuera. Entra al cierre de la vela de la señal."""
    lado = -1 if regla.get("lado") == "corto" else 1
    n, v, dias, stop = regla["n"], regla["vol"], regla["dias"], regla["stop"]
    h, l, c = (np.asarray(x, float) for x in (I.h, I.l, I.c))
    vol = np.asarray(I.v, float) if getattr(I, "v", None) is not None else np.ones(len(c))
    with np.errstate(invalid="ignore", divide="ignore"):
        hh, ll, vm = _rolling(h, n, np.max), _rolling(l, n, np.min), _rolling(vol, n, np.mean)
        sig = ((c > hh) if lado == 1 else (c < ll)) & (vol / vm > v)
    w = np.zeros(len(c))
    N, hb, i = len(c), int(dias * bpd), 0
    while i < N:
        if sig[i]:
            p0, k = c[i], min(i + hb, N - 1)
            for j in (range(i + 1, k + 1) if stop else ()):
                if lado * (c[j] / p0 - 1) <= -stop:
                    k = j
                    break
            w[i:k] = lado
            i = k
        i += 1
    return w


def describe(regla):
    tfl = "1 h" if regla.get("tf") == "1h" else "4 h"
    fin = (f"sale si pierde un {regla['stop'] * 100:.0f} %" if regla.get("stop") else "sin stop")
    if regla.get("tf") == "1h":
        return (f"Compra cuando la vela de {tfl} cierra por encima del máximo de las {regla['n']} anteriores con "
                f"{regla['vol']:g} veces el volumen normal; mantiene {regla['dias']} días, {fin}").replace(".", ",")
    if regla.get("lado") == "corto":
        return (f"VENDE EN CORTO cuando la vela de 4 h cierra por debajo del mínimo de las {regla['n']} anteriores con "
                f"{regla['vol']:g} veces el volumen normal; mantiene {regla['dias']} días o sale si pierde un "
                f"{regla['stop'] * 100:.0f} %").replace(".", ",")
    return (f"Compra cuando la vela de 4 h cierra por encima del máximo de las {regla['n']} anteriores con "
            f"{regla['vol']:g} veces el volumen normal; mantiene {regla['dias']} días o sale si pierde un "
            f"{regla['stop'] * 100:.0f} %").replace(".", ",")
