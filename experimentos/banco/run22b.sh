while pgrep -f "run22.sh" > /dev/null; do sleep 10; done
for spec in "u 1" "l 4"; do
  set -- $spec; tag=$1; n=$2
  for p in 0 1; do ORO=$n MAT=mat22$tag.pkl WIN=1095 CADA=4 MAXD=4 PART=$p/2 OUT=wf_p22${tag}o_$p.pkl python3 wf_form_par.py > form22_${tag}o_$p.log 2>&1 & done; wait
  MAT=mat22$tag.pkl MAXD=4 python3 wf_run.py p22${tag}o > run22_${tag}o.log 2>&1
  echo done ${tag}o $(date)
done
