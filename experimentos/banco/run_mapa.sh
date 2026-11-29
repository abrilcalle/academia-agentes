# Fase 1 (29/11/2026 21:05): mapa de previsibilidad. Ejecutar desde una carpeta de pruebas con copia de los .py
python3 mapa_prev.py ../data                 # señales sueltas + 5 barajados por bloques
python3 mapa_modelo.py ../data               # modelo que junta las señales (logit y GBM), entreno 2018-21
for k in 1 2 3 4 5; do SHIFT=$k python3 mapa_modelo_null.py ../data; done   # control: señales desplazadas en el tiempo
# Paso adelante 2021: igual que mapa_modelo.py pero entrenando 2018-20 y midiendo 2021 (mm21 en la vuelta)
