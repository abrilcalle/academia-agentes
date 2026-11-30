# Fase 2b (30/11/2026 21:00): meta-etiquetado con árboles sobre las aperturas de los agentes examinados.
# Carpeta de pruebas con lab/ (copia del repo), loc/ (enlaces a data/) y m1_18.py -> mat.pkl (~4 min); después:
export OMP_NUM_THREADS=1
python3 meta_arb.py > meta.log; CTRL=1 python3 meta_arb.py > meta_c1.log   # CTRL=1: etiquetas barajadas por bloques de 30 días (azar)
