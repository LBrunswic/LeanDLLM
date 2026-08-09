#!/usr/bin/env bash
# Start the best-epoch queue once the night queue's supervisor has exited. Two `needs_gpu` queues
# draining at once would both take the GPU flock and the loser would FAIL immediately.
cd ~/LeanDLLM
source ~/miniconda3/etc/profile.d/conda.sh && conda activate scmd && export PYTHONNOUSERSITE=1
while pgrep -f "night-d" | while read p; do tr '\0' ' ' < /proc/$p/cmdline 2>/dev/null; done | grep -q "supervisor run"; do
    sleep 120
done
echo "[$(date -u +%H:%M:%SZ)] night-d finished; starting best-epoch queue"
exec python -m scmd.pm.supervisor run --queue plan/queue/2026-08-09-node1-best-epoch.toml
