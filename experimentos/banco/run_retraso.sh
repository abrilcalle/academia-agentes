# (09/12/2026 15:05) Coste de ejecutar una vez al día a la hora H (RETRASO_H) frente a al cierre / cada hora. Antes: python3 retraso_parche.py lab. Después: MAT=mat_base.pkl python3 ana.py base h0m h2 h4 h8 h12 h8d h8h
run1() { n=$1; shift; ( env "$@" OUTM=mat_$n.pkl python3 m1side.py > m1_$n.log 2>&1 && MAXD=7 KEEPW=0 TOPES=0.30,0.45,0.60 MC=1 MAT=mat_$n.pkl YRS=2018,2019,2020,2021,2022,2023 OUT=teams_$n.pkl python3 m2pool.py > m2_$n.log 2>&1 ); }
run1 base X=1 & run1 h8 RETRASO_H=8 & wait
run1 h12 RETRASO_H=12 & run1 h0m RET_MKT=1 & wait
run1() { n=$1; shift; ( env "$@" OUTM=mat_$n.pkl python3 m1side.py > m1_$n.log 2>&1 && MAXD=7 KEEPW=0 TOPES=0.30,0.45,0.60 MC=1 MAT=mat_$n.pkl YRS=2018,2019,2020,2021,2022,2023 OUT=teams_$n.pkl python3 m2pool.py > m2_$n.log 2>&1 ); }
run1 h8d RETRASO_H=8 RET_SOLO=diarios & run1 h8h RETRASO_H=8 RET_SOLO=horarios & wait
run1 h2 RETRASO_H=2 & run1 h4 RETRASO_H=4 & wait
for n in base1d h81d; do MAXD=7 KEEPW=0 TOPES=0.30,0.45,0.60 MC=1 MAT=mat_$n.pkl YRS=2018,2019,2020,2021,2022,2023 OUT=teams_$n.pkl python3 m2pool.py > m2_$n.log 2>&1 & done; wait
