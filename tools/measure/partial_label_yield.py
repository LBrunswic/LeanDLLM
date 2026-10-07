"""WHAT DOES THE DOOM PREDICATE ACTUALLY LABEL? Measured on gold frames, where the answer is known.

    python tools/measure/partial_label_yield.py --targets 40 --frames 4

NOT A GATED MEASUREMENT. It masks real mathlib proofs, renders each frame with `render_partial`,
checks it with `verify_partial`, and reports the distribution of outcomes. No model, no GPU.

WHY IT IS WORTH ITS OWN TOOL
────────────────────────────
`tests/integration/test_int_lean_partial.py` asserts two things about the predicate: that it never
fires on a gold frame (sound) and that it CAN fire (non-trivial). Both are yes/no. Neither says how
often it fires, and a sound predicate that labels 0.1% of frames is a different instrument from one
that labels 30% — same guarantees, completely different campaign.

Every frame here is a gold frame, so `doomed` MUST be 0 and the interesting number is how much of
the population is even reachable: how many frames parse at all, how many report their holes, how
many carry an error inside a fully-resolved tactic. That last count is family A's live surface, and
on gold proofs it is the FALSE-POSITIVE surface — which is what makes this both a yield measurement
and a stronger version of the control.

READ `parse` AS "THE INSTRUMENT COULD NOT SEE THIS FRAME". After amendment 1 a parse failure
carries no claim, so a high parse rate is the honest ceiling on coverage, not a defect to tune away.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.paths import load_host_config  # noqa: E402
from scmd.common.schemas import MASK_ID  # noqa: E402
from scmd.lean.ambient import NameUniverse  # noqa: E402
from scmd.lean.corpus import SessionCycler, prepare_targets, read_fixture  # noqa: E402
from scmd.lean.partial import verify_partial  # noqa: E402
from scmd.lean.repl import LeanPaths  # noqa: E402
from scmd.lean.verify import Target  # noqa: E402
from scmd.tok.hf import LeanTokenizer  # noqa: E402
from scmd.tok.render import EmptyFrame, PointerError, render_partial  # noqa: E402

FIXTURE = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "gold_oracle.jsonl"


def _target(row: dict) -> Target:
    return Target(full_name=row["full_name"], source_name=row["source_name"],
                  module=row["module"], stmt_source=row["stmt_source"],
                  header=row["header"], prefix_source=row["prefix_source"],
                  opens=tuple(row["opens"]), value_sep=row.get("value_sep", " := "))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--targets", type=int, default=40)
    ap.add_argument("--frames", type=int, default=4)
    ap.add_argument("--tokenizer", default="ms16k")
    ap.add_argument("--plain-theorems-only", action="store_true",
                    help="keep only `value_sep == ' := '`. A structure INSTANCE appends its proof "
                         "into a `where` clause, so `by rfl` is read as a field name and every "
                         "frame of it fails to parse for reasons that are the target's, not the "
                         "model's.")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)

    cfg = load_host_config()
    tok = LeanTokenizer.from_artifact(a.tokenizer)
    universe = NameUniverse.load(Path(cfg.data_root) / "lean" / "env_names_v1.tsv")
    gold = prepare_targets(read_fixture(FIXTURE), Path(cfg.lean.mathlib_root))
    rows = [r for r in gold if r["proof_source"].lstrip().startswith("by")]
    if a.plain_theorems_only:
        rows = [r for r in rows if r.get("value_sep", " := ").strip() == ":="]
    rows = rows[:a.targets]

    reason: Counter[str] = Counter()
    kind: Counter[str] = Counter()
    shape: Counter[str] = Counter()
    doomed_examples: list[str] = []
    n = 0

    with SessionCycler(LeanPaths.from_host(cfg), rss_gb=4.0) as cyc:
        for row in rows:
            t = _target(row)
            ids = tok.encode(row["proof_source"])
            for seed in range(a.frames):
                rng = random.Random(seed)
                k = rng.randint(1, max(1, len(ids) // 2))
                masked = set(rng.sample(range(len(ids)), k))
                frame = [MASK_ID if i in masked else x for i, x in enumerate(ids)]
                mask_at = [i in masked for i in range(len(ids))]
                try:
                    r = render_partial(frame, [], tok.vocab_size, mask_at=mask_at, tokenizer=tok)
                except (EmptyFrame, PointerError) as exc:
                    shape[f"render-refused:{type(exc).__name__}"] += 1
                    continue
                cyc.fresh()
                v, lab = verify_partial(
                    r.source, r.prefix, t, row["deps"], session=cyc.session, cache=cyc.cache,
                    universe=universe, prefix_end=r.prefix_end, n_holes_injected=len(r.holes),
                    tactic_mode=r.source.lstrip().startswith("by"))
                n += 1
                reason[lab.doom_reason] += 1
                kind[lab.error_kind] += 1
                shape["holes_reported" if lab.n_holes_reported else "no_holes_reported"] += 1
                shape["has_tactic_spans" if v.tactic_char_spans else "no_tactic_spans"] += 1
                if lab.doomed:
                    doomed_examples.append(
                        f"{row['full_name']} seed={seed} {lab.doom_reason} "
                        f"err={lab.first_error_char} prefix_end={r.prefix_end} "
                        f"spans={list(v.tactic_char_spans)[:3]} prefix={r.prefix[-50:]!r}")

    out = {
        "_doc": "Doom-predicate yield on GOLD frames. Every `doomed` here is a FALSE POSITIVE. "
                "NOT A GATED MEASUREMENT.",
        "host": cfg.name, "tokenizer": a.tokenizer,
        "targets": len(rows), "frames_per_target": a.frames, "frames_checked": n,
        "plain_theorems_only": a.plain_theorems_only,
        "doom_reason": dict(reason), "error_kind": dict(kind), "shape": dict(shape),
        "false_positive_rate": round(sum(v for k, v in reason.items() if k != "none") / n, 6)
        if n else 0.0,
        "false_positives": doomed_examples[:20],
    }
    text = json.dumps(out, indent=2, sort_keys=True)
    if a.out:
        a.out.write_text(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
