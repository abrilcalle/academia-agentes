for tag in b f m; do
  case $tag in b) M=mat18.pkl;; f) M=mat18f.pkl;; m) M=mat18m.pkl;; esac
  for p in 0 1; do MAT=$M WIN=1095 CADA=4 MAXD=4 PART=$p/2 OUT=wf_${tag}1095_$p.pkl python3 wf_form.py > form19_${tag}_$p.log 2>&1 & done; wait
  MAT=$M MAXD=4 python3 wf_run.py ${tag}1095 > run19_$tag.log 2>&1
  echo done $tag $(date)
done
