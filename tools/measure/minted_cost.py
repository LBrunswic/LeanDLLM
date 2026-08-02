#!/usr/bin/env python3
"""One-command verification cost: minted private prelude vs binder telescope, K = 59.

WHY THIS EXISTS
───────────────
The GAP-M2-008 fork's candidate substrate (`references/lean/notes/minted-globals.md`) replaces the
hypothesis telescope `theorem τ (p₁ : β₁) … : goal := π` with a prelude of fresh private
declarations, one per slot, each carrying the bank's defeq check as its witness. That is K extra
declarations per verification, and the question this script answers is whether they cost anything:
the same 59 DEFEQ-verified renderings (`tests/fixtures/hypo_sample.jsonl`, the joint gate's own
fixture) assembled both ways, elaborated as ONE command each on a warm `import Mathlib` session.

Measured 2026-08-02 on node1 (median of 3, alternating): binder telescope 0.93 s / 0 errors /
69 messages; minted prelude 0.93 s / 0 errors / 14 messages (10 `unusedVariables` warnings arising
inside rendered binder types, 4 class-type-reducibility warnings — the fixture's 4 class-typed
premises, which the `instance`-keyword rule in the note addresses). The witness checks are
elaboration the telescope also pays in kind, so the wall is a wash and the reply is quieter.

Needs a live REPL (unlike most of tools/measure/): the claim is about elaboration cost, and only
the elaborator can price it. Run from the repo root on a Lean-capable host:

    PYTHONNOUSERSITE=1 $PY tools/measure/minted_cost.py
"""

from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.paths import load_host_config, validate      # noqa: E402
from scmd.lean.hypo import joint_scope, renumber_universes    # noqa: E402
from scmd.lean.repl import LeanPaths, ReplSession             # noqa: E402

FIXTURE = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "hypo_sample.jsonl"


def assemblies() -> dict[str, str]:
    rows = [json.loads(l) for l in FIXTURE.read_text(encoding="utf-8").splitlines() if l.strip()]
    types = [r["hyp_type"] for r in rows]

    minted: list[str] = []
    for i, r in enumerate(rows):
        rty, us = renumber_universes(r["hyp_type"], i)
        ann = f".{{{', '.join(us)}}}" if us else ""
        # Uniform `private noncomputable def`: `theorem` demands a Prop the bank does not record,
        # a Prop-typed def is legal, and an unnecessary `noncomputable` is silent — all pinned in
        # notes/minted-globals.md.
        minted.append(f"private noncomputable def scmd_s{i}{ann} : {rty} := @{r['name']}")

    return {
        "binder_telescope": joint_scope(types),
        "minted_prelude": "\n".join(minted) + "\ntheorem scmd_joint_minted : True := trivial",
    }


def main() -> int:
    cfg = load_host_config(None)
    validate(cfg, require_lean=True, require_data=False)
    paths = LeanPaths.from_host(cfg)

    out: dict[str, dict] = {}
    with ReplSession(paths) as s:
        base = s.import_mathlib().env
        for label, src in assemblies().items():
            walls: list[float] = []
            last = None
            for _ in range(3):
                t0 = time.perf_counter()
                last = s.run(src, env=base, timeout_s=600)
                walls.append(round(time.perf_counter() - t0, 3))
            assert last is not None
            out[label] = {
                "k": 59,
                "wall_s": walls,
                "wall_median_s": round(statistics.median(walls), 3),
                "outcome": last.outcome.value,
                "n_errors": len(last.errors),
                "n_messages": len(last.messages or []),
            }
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
