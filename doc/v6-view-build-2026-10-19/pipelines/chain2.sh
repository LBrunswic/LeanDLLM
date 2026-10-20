#!/bin/bash
# WP-A: relaunch of the unattended chain after the floor-20 ruling: refit (from the base view) -> encode.
set -u
L=/data/scmd/scratch/v6/view/logs; W=/data/scmd/scratch/v6/view
echo "chain2 start $(date -u +%FT%TZ) (floor-20 base 758f125b)" >> $L/pipeline.log
$W/refit_pipeline.sh || { echo "chain2: refit failed $(date -u +%FT%TZ)" >> $L/pipeline.log; exit 1; }
$W/encode_pipeline.sh || { echo "chain2: encode failed $(date -u +%FT%TZ)" >> $L/pipeline.log; exit 1; }
echo "chain2 done $(date -u +%FT%TZ)" >> $L/pipeline.log
