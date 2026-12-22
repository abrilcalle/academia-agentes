# Banco 22/12/2026 10:05: pareja ruptura 4h dentro de los equipos (banco a fecha, ventana 3 años, cada 4 lunes, plazo 4)
for tag in b u l; do
  M=mat22$tag.pkl
  for p in 0 1; do MAT=$M WIN=1095 CADA=4 MAXD=4 PART=$p/2 OUT=wf_p22${tag}_$p.pkl python3 wf_form.py > form22_${tag}_$p.log 2>&1 & done; wait
  MAT=$M MAXD=4 python3 wf_run.py p22${tag} > run22_$tag.log 2>&1
  echo done $tag $(date)
done
