"""Vigía de desplomes mirando de verdad cada hora (01/01/2027, laboratorio).

GitHub salta la mayoría de las ejecuciones programadas «cada hora»: del 10/12 al 01/01 la vigía solo miró cada ≈ 7 h
de media (huecos de hasta 27 h). Medido con 2018–25 (experimentos/banco/vigia_hueco.py): con esos huecos la cartera de
la vigía gana en 2022 +5 puntos en vez de +22 (peor sorteo −10) y en 2018–21 +29 en vez de +60.

Arreglo: una sola tarea larga (.github/workflows/vigia.yml) que se queda ~5 h 35 min mirando a las :07 de cada hora,
guarda state/vigia.json cuando abre o cierra algo (y cada 3 h), y al terminar se vuelve a lanzar a sí misma. El
repositorio es público, así que los minutos de GitHub Actions no cuestan nada.

Uso: python3 scripts/vigia_bucle.py [--minutos 335] [--sin-git]
"""
import argparse
import datetime as dt
import importlib
import json
import os
import subprocess
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))
import vigia  # noqa: E402
import libro  # noqa: E402  (02/01/2027: graba el libro de órdenes de Bitvavo en cada mirada)

MINUTO = 7  # las velas de 1 h de Bitvavo cierran a las :00; a las :07 ya están


def git(*args, check=False):
    return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True, check=check)


def guardar(msg):
    git("add", "state/vigia.json", "data/libro")
    if git("diff", "--cached", "--quiet").returncode == 0:
        return True
    git("commit", "-q", "-m", msg)
    for _ in range(4):
        if git("pull", "-q", "--rebase", "--autostash", "-X", "theirs", "origin", "main").returncode == 0 and git("push", "-q").returncode == 0:
            return True
        git("rebase", "--abort")
        time.sleep(20)
    print("Vigía: no se pudo subir el estado (se reintenta en la próxima mirada)", flush=True)
    return False


def huella(path):
    try:
        st = json.load(open(path))
        return json.dumps([st.get("abiertas"), len(st.get("cerradas", []))])
    except Exception:  # noqa: BLE001
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutos", type=float, default=335)
    ap.add_argument("--sin-git", action="store_true")
    a = ap.parse_args()
    fin = time.time() + 60 * a.minutos
    path = os.path.join(RAIZ, "state", "vigia.json")
    ultimo_guardado = time.time()
    while True:
        if not a.sin_git:
            git("pull", "-q", "--rebase", "--autostash", "origin", "main")  # estado fresco (la diaria y el laboratorio también suben)
        antes = huella(path)
        try:
            importlib.reload(vigia)  # (01/01 21:05) el código nuevo que suba el laboratorio cuenta desde la mirada siguiente
            vigia.run(RAIZ)
        except Exception as ex:  # noqa: BLE001
            print(f"Vigía: error en la mirada ({ex}); sigue en la próxima", flush=True)
        try:
            importlib.reload(libro)
            libro.grabar(RAIZ)
        except Exception as ex:  # noqa: BLE001
            print(f"Libro de órdenes: error ({ex}); sigue en la próxima", flush=True)
        cambio = huella(path) != antes
        if not a.sin_git and (cambio or time.time() - ultimo_guardado > 3 * 3600):
            if guardar("Vigía de desplomes" + (" (operación)" if cambio else "")):
                ultimo_guardado = time.time()
        ahora = dt.datetime.now(dt.timezone.utc)
        prox = (ahora + dt.timedelta(hours=1)).replace(minute=MINUTO, second=0, microsecond=0)
        if ahora.minute < MINUTO:
            prox = ahora.replace(minute=MINUTO, second=0, microsecond=0)
        espera = (prox - ahora).total_seconds()
        if time.time() + espera > fin:
            break
        time.sleep(max(espera, 1))
    if not a.sin_git:
        guardar("Vigía de desplomes")


if __name__ == "__main__":
    main()
