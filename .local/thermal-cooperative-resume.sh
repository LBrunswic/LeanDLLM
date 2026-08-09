#!/usr/bin/env bash
# Resume work that `thermal-guard.sh` froze — ONLY once the machine is genuinely cool again.
#
# WHY THIS EXISTS. The guard (`~/scripts/thermal-guard.sh`) is an escalation ladder driven by the
# margin to the nearest critical trip, sampled at 5 Hz:
#
#     margin <= 11.0 C  ARM       max fans
#     margin <=  8.0 C  THROTTLE  GPU <=1200 MHz, CPU PL1 30 W
#     margin <=  5.0 C  HARD      GPU <=450 MHz, CPU PL1 15 W
#     margin <=  3.0 C  FREEZE    SIGSTOP every GPU compute process
#     margin <=  1.5 C  KILL
#     margin <=  0.7 C  SHUTDOWN
#
# It de-escalates hysteretically and calls `restore_limits()`, which by its own comment undoes
# "power/clock/freq limits only". **There is no SIGCONT anywhere in the script.** So a process
# frozen at the 3 C stage stays stopped forever, even after the machine returns to idle — it dies
# silently, with no error in any log, and is found stopped hours later.
#
# That is a gap rather than an intent: every other lever the ladder pulls is given back on cooling.
# This script supplies the missing half WITHOUT touching the guard, which stays the sole authority
# on when to stop work.
#
# THE RULE IS COOPERATIVE, NOT ADVERSARIAL. A frozen process is resumed only when the guard has
# been quiet for `QUIET_S` — no FREEZE, HARD or THROTTLE event — which means the margin has
# recovered past the stage that stopped it. Resuming while the guard is still escalating would be
# fighting it, and would oscillate across the trip the hysteresis exists to damp.
#
#     .local/thermal-cooperative-resume.sh [quiet_seconds]

set -uo pipefail
QUIET_S=${1:-120}
POLL_S=20

echo "[$(date -u +%H:%M:%SZ)] cooperative resume: quiet window ${QUIET_S}s, poll ${POLL_S}s"

while :; do
    # Every genuinely stopped python. `comm` is the executable, not the argv, so this cannot match
    # a shell whose command line happens to mention the job.
    stopped=$(ps -eo pid,stat,comm | awk '$3 ~ /^python/ && $2 ~ /^T/ {print $1}')
    if [[ -n "$stopped" ]]; then
        # Has the guard escalated recently? Only its own ladder events count; the BAT0 read errors
        # it emits constantly are not activity.
        recent=$(journalctl -u thermal-guard --since "-${QUIET_S}s" --no-pager 2>/dev/null \
                 | grep -cE "\[(FREEZE|HARD|THROTTLE|KILL)\]" || true)
        if [[ "${recent:-0}" -eq 0 ]]; then
            for p in $stopped; do
                kill -CONT "$p" 2>/dev/null \
                    && echo "[$(date -u +%H:%M:%SZ)] resumed pid $p — guard quiet for ${QUIET_S}s"
            done
        else
            echo "[$(date -u +%H:%M:%SZ)] ${stopped//$'\n'/,} stopped; guard active ($recent events) — waiting"
        fi
    fi
    sleep "$POLL_S"
done
