# Banco (29/11/2026): puerta de Kronos (m2kron.py). Tras m1_18.py (mat.pkl, 2018-2023).
set -e
for g in base kb ka km kf; do G=$g python3 m2kron.py > kr_$g.log 2>&1; done
export YRS=2018,2019,2020,2021,2022,2023
for g in base kb ka; do MAT=mat_$g.pkl COSTE=0.0008 ENS=post OUT=teams_$g.pkl python3 m2cost.py > m2_$g.log 2>&1 & done
wait
for g in km kf; do MAT=mat_$g.pkl COSTE=0.0008 ENS=post OUT=teams_$g.pkl python3 m2cost.py > m2_$g.log 2>&1 & done
wait
python3 m3x.py base kb ka km kf; CS=2018,2022,2023 python3 m3c22.py base kb ka km kf; python3 pares_ab.py base kb ka km kf
YRS=2019,2020,2021,2022,2023 python3 m3x.py base kb ka km kf
