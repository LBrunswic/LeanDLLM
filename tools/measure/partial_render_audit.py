"""THE TWO PRECONDITIONS of a partial-state Lean campaign, measured on trajectories already on disk.

    python tools/measure/partial_render_audit.py \
        --trajectories /data/scmd/data/ceiling_v1/entropy-s29.jsonl --tokenizer ms16k

NOT A GATED MEASUREMENT. It reads a trajectory JSONL (`ids` + `resolved_at` per draw, as
`tools/measure/entropy_probe.py` writes them) and reports two quantities that decide whether
`scmd.tok.render.render_partial` can carry a doom label at all. It writes no `measurements.json`
and satisfies no `required_measurement`.

WHY THESE TWO, AND WHY BEFORE ANY GPU OR LEAN TIME
──────────────────────────────────────────────────
1. **`frac_holes_containing_a_layout_token`.** A hole is one contiguous masked run collapsed to one
   `sorry`. If that run contained a `↵n` layout token, the substitution silently JOINS TWO LINES —
   and Lean is indentation-sensitive, so any parse error that follows is the renderer's artifact and
   not the model's mistake. The soundness argument already refuses evidence at or right of the first
   hole, so this cannot produce a false `doomed`; what it bounds is how much of each frame is
   *advisory* rather than informative. A rate near 1.0 would mean partial states are mostly
   unreadable past their first hole and the campaign should be re-scoped rather than run.

2. **`frames_per_draw`.** The campaign's whole cost model reads off this. The absorbing process
   makes `frame(s)` a pure function of `(y, resolved_at)`, so the states a trajectory passes through
   are the DISTINCT resolution steps in its live region — not `steps`, which is 32. If the two were
   confused, a 1M-state budget would be mis-sized by an order of magnitude in the expensive
   direction (GPU draws), because the fix is more TARGETS and not more steps.

Both are pure functions of a committed artifact: no GPU, no Lean, no model. That is the point —
they are the cheap half of de-risking a two-day spend, and they are why this file exists before
`partial_verify.py` does.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.schemas import K_MAX, MASK_ID  # noqa: E402
from scmd.tok.codec import NEWLINE_MARK  # noqa: E402
from scmd.tok.hf import LeanTokenizer  # noqa: E402
from scmd.tok.render import EmptyFrame, PointerError, render_partial  # noqa: E402


def layout_ids(tok: LeanTokenizer) -> set[int]:
    """Every id whose codec spelling carries the newline marker.

    Read off the VOCABULARY rather than by decoding each run: `↵` is impossible in mathlib source
    (`LayoutCodec.check` raises on it), so a token containing it is a layout token by construction
    and no heuristic is involved.
    """
    return {i for t, i in tok.raw.get_vocab().items() if NEWLINE_MARK in t}


def frames(ids: list[int], resolved_at: list[int],
           live: int | None = None) -> list[tuple[list[int], list[bool]]]:
    """Every distinct intermediate state, from the absorbing-process identity.

    `frame(s)[i] = y[i] if 0 < resolved_at[i] <= s else <mask>` (`scmd.model.sample`). A step at
    which nothing in the live region resolved produces the same frame as the step before it, so the
    states are the distinct values of `resolved_at` over the live region — the FINAL state excluded,
    since it is a finished proof and `render_proof` already covers it.
    """
    live = _live_len(ids) if live is None else live
    steps = sorted({r for r in resolved_at[:live] if r > 0})[:-1]
    out = []
    for s in steps:
        mask_at = [not (0 < resolved_at[i] <= s) for i in range(len(ids))]
        out.append(([MASK_ID if m else t for t, m in zip(ids, mask_at)], mask_at))
    return out


def _live_len(ids: list[int]) -> int:
    """`scmd.eval.trace._live_len` over a FINALISED sequence — the region a proof occupies."""
    from scmd.common.schemas import EOS_ID, PAD_ID
    for i, t in enumerate(ids):
        if t == EOS_ID:
            return i
    for i in range(len(ids) - 1, -1, -1):
        if ids[i] not in (PAD_ID, MASK_ID):
            return i + 1
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--trajectories", type=Path, required=True)
    ap.add_argument("--tokenizer", default="ms32k",
                    help="the tokenizer whose vocab_size is the MODEL's output layout, because "
                         "that is what puts the pointer boundary at V+k. For s29-main150m the "
                         "model is ms32k (ids reach 32831 = 32768+63) even though the SHARD is "
                         "ms16k-encoded — which is GAP-RUNS-016 itself. ms32k is a superset of "
                         "ms16k id-for-id, so shard tokens still decode correctly under it.")
    ap.add_argument("--limit", type=int, default=0, help="0 = every row")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)

    tok = LeanTokenizer.from_artifact(a.tokenizer)
    lay = layout_ids(tok)
    v = tok.vocab_size

    per = defaultdict(lambda: Counter())
    reasons: Counter[str] = Counter()
    n_rows = 0

    with a.trajectories.open() as fh:
        for line in fh:
            row = json.loads(line)
            if row.get("header"):
                continue
            if a.limit and n_rows >= a.limit:
                break
            n_rows += 1
            var = row.get("variant", "?")
            ids, ra = row["ids"], row["resolved_at"]
            c = per[var]
            c["draws"] += 1
            # Slot names are irrelevant to both quantities — neither reads a premise's spelling —
            # so a placeholder keeps this pass free of the shard. Exactly `K_MAX` of them: more
            # would not help (the renderer refuses `k >= k_max` anyway) and fewer would turn
            # pointer-bearing frames into refusals, which is how the first run of this tool lost
            # 81% of its frames and read the layout rate off the remainder.
            names = [f"P{k}" for k in range(K_MAX)]
            # `n_live` comes from the producing tool, so the live region has ONE definition here
            # rather than a local re-derivation that could disagree with the artifact it reads.
            for frame, mask_at in frames(ids, ra, row.get("n_live")):
                c["frames"] += 1
                try:
                    r = render_partial(frame, names, v, mask_at=mask_at, tokenizer=tok)
                except EmptyFrame:
                    c["refused_empty"] += 1
                    reasons["empty-frame"] += 1
                    continue
                except PointerError:
                    c["refused_pointer"] += 1
                    reasons["pointer"] += 1
                    continue
                c["rendered"] += 1
                c["holes"] += len(r.holes)
                dirty = 0
                for lo, hi in r.hole_tokens:
                    if any(t in lay for t in ids[lo:hi]):
                        dirty += 1
                c["holes_with_layout"] += dirty
                c["frames_with_a_layout_hole"] += int(dirty > 0)
                c["prefix_chars"] += r.prefix_end
                c["source_chars"] += len(r.source)
                c["trailing_hole"] += int(r.trailing_hole)

    report: dict[str, object] = {
        "_doc": "Preconditions for a partial-state Lean campaign. NOT A GATED MEASUREMENT.",
        "trajectories": str(a.trajectories),
        "tokenizer": a.tokenizer,
        "n_layout_ids": len(lay),
        "rows": n_rows,
        "refusals": dict(reasons),
        "variants": {},
    }
    for var, c in sorted(per.items()):
        d, f, r_, h = c["draws"], c["frames"], c["rendered"], c["holes"]
        report["variants"][var] = {
            "draws": d,
            "frames_per_draw": round(f / d, 4) if d else 0.0,
            "rendered": r_,
            "refused_empty": c["refused_empty"],
            "refused_pointer": c["refused_pointer"],
            "holes_per_frame": round(h / r_, 4) if r_ else 0.0,
            "frac_holes_containing_a_layout_token": round(c["holes_with_layout"] / h, 6) if h else 0.0,
            "frac_frames_with_a_layout_hole": round(c["frames_with_a_layout_hole"] / r_, 6) if r_ else 0.0,
            "frac_trailing_hole": round(c["trailing_hole"] / r_, 6) if r_ else 0.0,
            "mean_prefix_frac_of_source": (round(c["prefix_chars"] / c["source_chars"], 6)
                                           if c["source_chars"] else 0.0),
        }
    text = json.dumps(report, indent=2, sort_keys=True)
    if a.out:
        a.out.write_text(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
