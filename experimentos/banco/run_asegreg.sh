# (08/12/2026 10:05) Asegurar la mitad solo en régimen bajista (ASEG_REG = ma200 / ma100 / tend) frente a siempre (base) y nunca (a0), con la bolsa integrada; después MAT=mat_base.pkl python3 ana.py base ma200 ma100 tend a0
for v in base:"" ma200:ma200 ma100:ma100 tend:tend a0:""; do n=${v%%:*}; r=${v#*:}; a=0.10; [ $n = a0 ] && a=0
 ( ASEG=$a ASEG_REG=$r OUTM=mat_$n.pkl python3 m1side.py > m1_$n.log 2>&1 && MAXD=7 KEEPW=0 TOPES=0.30,0.45,0.60 MC=1 MAT=mat_$n.pkl YRS=2018,2019,2020,2021,2022,2023 OUT=teams_$n.pkl python3 m2pool.py > m2_$n.log 2>&1 ) & done; wait
