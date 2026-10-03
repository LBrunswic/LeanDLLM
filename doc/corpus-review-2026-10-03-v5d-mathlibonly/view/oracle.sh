#!/bin/bash
# The review gold oracle on the dev view, after build.sh: (1) the [S43d] pinned fixture, (2) the dev 999.
set -u
D=/home/jiaming/scmd/v5d-ml
V=$D/review/view
while [ ! -e $V/build.finished ]; do sleep 30; done
grep -q "build rc 0" $V/build.log || { echo "view build failed, no oracle" > $V/oracle.log; exit 1; }
cd $D/LeanDLLM
export ELAN_HOME=$D/elan PATH=$D/elan/bin:/usr/bin:/bin PYTHONNOUSERSITE=1 PYTHONPATH=$D/LeanDLLM
for p in pinned dev1000; do
  if [ $p = pinned ]; then PIN=$D/LeanDLLM/tests/fixtures/v5d_oracle_sample.json; else PIN=$V/pins-dev1000.json; fi
  date -u +%FT%TZ >> $V/oracle.log
  /usr/bin/time -v nice -n 10 $D/venv/bin/python -u -m scmd.data.view.cli oracle --view $V/shard \
    --database $D/releases/v5d-mathlibonly-258bae4d0f4e1d05 --scmd-bench $D/scmd-bench --spec $D/spec.toml \
    --pinned $PIN --out $V/oracle-$p.json --jobs 12 >> $V/oracle.log 2>&1
  echo "oracle $p rc $?" >> $V/oracle.log
done
date -u +%FT%TZ > $V/oracle.finished
