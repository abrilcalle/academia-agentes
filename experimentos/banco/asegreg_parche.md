# Parche de banco (08/12/2026 10:05) en lab/src/equipos.py, dentro de series():
# - tras `tend = trend_by_day(ac, ag)`: si ASEG_REG = maN, _ma_bear[fecha] = cierre del activo del agente < media de N días.
# - la condición de asegurar pasa a: entry in hit or (_rok and ganancia >= ASEGURAR_GANANCIA),
#   con _rok = _ma_bear[día] (maN), tend[día] < 0 (tend) o True (sin ASEG_REG).
