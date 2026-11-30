# Fase 2 (30/11/2026 10:00): agente de corto plazo de alza (árboles + triple barrera, CV con huecos en 2018-21).
# Ejecutar desde una carpeta con f2_cp.py y mapa_prev.py; D = carpeta data del repo. OMP_NUM_THREADS=1 para no saturar.
export OMP_NUM_THREADS=1
for m in pooled activo; do for c in suma media; do CRIT=$c python3 f2_cp.py $D $m 0; done; done
KS=99 python3 f2_cp.py $D pooled 0; KS=99 python3 f2_cp.py $D activo 0          # sin barreras (solo tiempo)
PUERTA=tend50 python3 f2_cp.py $D activo 0; PUERTA=tend50 CRIT=media python3 f2_cp.py $D activo 0; PUERTA=tend50 python3 f2_cp.py $D pooled 0
