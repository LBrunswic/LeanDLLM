#!/usr/bin/env bash
# Start the crosstab queue once the best-epoch queue's supervisor has exited. Two `needs_gpu` queues
# draining at once would both take the GPU flock and the loser would FAIL immediately.
#
# Matches on /proc/<pid>/cmdline rather than `pgrep -f <pattern>`, because a bare `pgrep -f` matches
# THIS script's own command line (it contains the pattern) and the wait would never start — the same
# self-match that killed a monitor loop earlier tonight.
cd ~/LeanDLLM
source ~/miniconda3/etc/profile.d/conda.sh && conda activate scmd && export PYTHONNOUSERSITE=1
while pgrep -f "best-epoch" | while read -r p; do tr '\0' ' ' < "/proc/$p/cmdline" 2>/dev/null; done \
      | grep -q "supervisor run"; do
    sleep 120
done
echo "[$(date -u +%H:%M:%SZ)] best-epoch finished; starting crosstab queue"
exec python -m scmd.pm.supervisor run --queue plan/queue/2026-08-09-node1-crosstab.toml
