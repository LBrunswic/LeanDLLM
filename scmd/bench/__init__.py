"""M10 — SCMD-BENCH: the fleet, the experiment object, and the promotion rule.

This module sits ABOVE the existing drivers and replaces none of them. `tools/sweep.py` remains
the arm executor and `scmd.pm.supervisor` remains the per-card executor; both carry fixes that
were paid for in GPU-days (GAP-RUNS-019's schedule-over-budget, GAP-RUNS-022's resume arithmetic,
`resumable`/`incomplete_arms`, the sequential single-lease design) and re-deriving them would be
the most expensive kind of rewrite.

WHAT IT MAY WRITE. `$data_root/bench/` and `config/shipped.toml`. It may NEVER write
`config/gates.toml`: a bench artifact is report-only by construction, and a promotion moves a
DEFAULT, never a BAR.

Nothing is imported here on purpose — `scmd.pm` does the same. A package `__init__` that pulls in
its own submodules makes `python -m scmd.bench.fleet` re-execute an already-imported module, which
Python warns about and which would make the CLI's behaviour depend on how it was invoked.

Submodules: `fleet` (the manifest and its checks), `ledger` (the append-only record of
which arm ran where). Import them directly — see the note above on why nothing is re-exported
here.
"""
