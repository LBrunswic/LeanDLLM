#!/bin/bash
# The review dev view of v5d-mathlibonly (ms16k, Lt 128, Ly 384, Lp 80, K <= 64), with splits and the audit.
set -u
D=/home/jiaming/scmd/v5d-ml
cd $D/LeanDLLM
export PYTHONNOUSERSITE=1 PYTHONPATH=$D/LeanDLLM
date -u +%FT%TZ > $D/review/view/build.started
/usr/bin/time -v nice -n 10 $D/venv/bin/python -u -m scmd.data.view.cli build --spec $D/review/view/view.toml \
  --database $D/releases/v5d-mathlibonly-258bae4d0f4e1d05 --out $D/review/view/shard > $D/review/view/build.log 2>&1
echo "build rc $?" >> $D/review/view/build.log
date -u +%FT%TZ > $D/review/view/build.finished
