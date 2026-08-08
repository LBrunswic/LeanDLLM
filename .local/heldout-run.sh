#!/usr/bin/env bash
# Relaunch helper for the held-out curve. Lives OUTSIDE /tmp because /tmp is cleaned and this
# script has been lost to that twice. Resumes: checkpoints already in the artifact are skipped.
cd /home/maxbrain/LeanDLLM
exec python tools/measure/heldout_loss.py --run "${RUN:-s17-pilot40m-scmd}" \
  --draws "${DRAWS:-2}" --micro-batch "${MB:-32}" --steps all \
  --out "/media/maxbrain/DATA/scmd/data/heldout_loss/${RUN:-s17-pilot40m-scmd}.json"
