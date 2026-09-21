"""Per-SLOT `<sig>` marker survival over a sig shard — the number `dual_key`'s design rests on.

WHY THE EXISTING ROW DOES NOT ANSWER THIS. `tok.sig_tokens_kept_frac` is a TOKEN ratio: of all the
suffix tokens the build wanted to write, how many fitted. A readout that splits a slot at its marker
needs a different quantity — of all the SLOTS, how many still contain the marker at all — and the two
come apart exactly where it matters. d8 keeps 0.9310 of its suffix tokens, tele 0.7865, and yet both
lose the marker on the SAME 3.06% of slots, because the marker is lost for one reason only: the
premise TEXT alone reached the `lp - name_lp` budget, so the suffix never had room to begin.

WHAT THE ANSWER LICENSES, AND WHAT WOULD HAVE STOPPED THE DESIGN. Two bars, neither invented here:

  * survival >= 0.95, `sig_coverage_min`'s bar and its stated reason — "a channel that is silently
    absent on >5% of slots is an unbalanced channel", the same unit (slots) and the same rationale.
  * the no-marker SET must be family-invariant WITHIN A BUILD. Were survival driven by SUFFIX
    length rather than text length, the second half would be missing on a different slot population
    in each arm, and a d8-vs-tele comparison would be confounded by a channel that is absent at
    different rates. It is not: over the 429,666-slot build the two sets coincide EXACTLY (overlap
    1.0000, 13,163 slots), which is what `overlap` reports.

    ACROSS builds it is not reported at all, and the reason is worth keeping: the content-depth
    shards hold 429,418 slots against d8/tele's 429,666, so a slot INDEX names a different
    declaration in the two and their intersection means nothing. Reported as a number it read
    0.0708 and looked like a divergence. The mechanism still carries across — survival is 1.0000
    below budget in every family and the loss is entirely at-budget slots, which is a property of
    the premise TEXT that every family shares — but the SET identity is asserted only where it was
    measured. A cross-build version would key on declaration name, which this pass does not carry.

Had either failed, the repair was a shard rebuild that writes the suffix FIRST — never a patch in
the model, which cannot see why a marker is missing.

No Lean, no GPU, no torch; seconds per shard over the memmapped arrays.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.paths import load_host_config
from scmd.common.schemas import LP, NAME_LP

#: The families whose shards carry a suffix. `corpus_v2` has none and is not a subject here.
FAMILIES: tuple[str, ...] = ("d8", "tele", "cdepth", "cdepthground", "cdepthrand")


def survival(shard: Path, sig_id: int) -> dict[str, Any]:
    """`premise.u16` is the concatenation `premise_len.u16` slices, so the whole count is a
    `repeat`/`bincount` pair — no per-example loop, and the layout claim is CHECKED not assumed."""
    prem = np.asarray(np.memmap(shard / "premise.u16", dtype=np.uint16, mode="r"))
    lens = np.asarray(np.memmap(shard / "premise_len.u16", dtype=np.uint16, mode="r")).astype(np.int64)
    if int(lens.sum()) != prem.size:
        raise SystemExit(f"{shard}: premise_len sums to {int(lens.sum())} but premise holds "
                         f"{prem.size} ids — the arrays are not the aligned pair this reads")
    slot = np.repeat(np.arange(lens.size, dtype=np.int64), lens)
    per = np.bincount(slot[prem == sig_id], minlength=lens.size)
    real = lens > 0
    at_budget = lens == (LP - NAME_LP)
    missing = np.flatnonzero(real & (per == 0))
    return {
        "shard": shard.name,
        "slots": int(real.sum()),
        "survival": float((per[real] > 0).mean()),
        "n_missing": int(missing.size),
        "survival_at_budget": float((per[at_budget] > 0).mean()) if at_budget.any() else None,
        "survival_below_budget": float((per[real & ~at_budget] > 0).mean()),
        "n_at_budget": int(at_budget.sum()),
        "multi_marker_slots": int((per > 1).sum()),
        "_missing": missing,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", default="")
    ap.add_argument("--shards", nargs="*", default=[f"corpus_v2_ms16ks_{f}" for f in FAMILIES])
    ap.add_argument("--sig-id", type=int, default=0,
                    help="0 = resolve `▁<sig>` from the ms16ks artifact rather than trust a literal")
    ap.add_argument("--out", default="")
    args = ap.parse_args(argv)

    cfg = load_host_config(args.host or None)
    sig_id = args.sig_id
    if not sig_id:
        from scmd.tok.hf import LeanTokenizer
        from scmd.tok.sigatoms import SIG_TOKEN
        # THE METASPACE SPELLING. `premise_sig_suffix` writes " <sig> " with a leading space, which
        # is what keeps the marker one token, so the vocabulary holds `▁<sig>` and the bare form is
        # not in it at all — resolving the wrong spelling reports survival 0.0 on a healthy shard.
        tok = LeanTokenizer.from_artifact("ms16ks")
        sig_id = tok.token_to_id("▁" + SIG_TOKEN) or tok.token_to_id(SIG_TOKEN)
    if not sig_id:
        raise SystemExit("ms16ks has no <sig> row in either spelling — wrong artifact")

    per_family, seen_missing = {}, {}
    for name in args.shards:
        shard = cfg.shard_root / name
        if not (shard / "premise.u16").is_file():
            print(f"skip {name}: not built on this host")
            continue
        r = survival(shard, sig_id)
        missing = r.pop("_missing")
        # A SLOT INDEX IS ONLY MEANINGFUL WITHIN ONE BUILD, and comparing across builds is how this
        # tool first reported a real result as a divergence: the d8/tele pair holds 429,666 slots
        # and the content-depth pair 429,418 (the ms16ks re-encode drops ten over-length rows), so
        # index i is a different declaration in the two and the intersection read 0.0708 — an
        # artifact of alignment, not a fact about the channel. Compare only within a build; across
        # builds the honest comparison is by declaration NAME, which this pass does not carry.
        peer = seen_missing.get(r["slots"])
        if peer is None:
            seen_missing[r["slots"]] = (name, missing)
            r["overlap_peer"], r["overlap"] = None, None
        else:
            peer_name, peer_missing = peer
            inter = np.intersect1d(peer_missing, missing, assume_unique=True).size
            r["overlap_peer"] = peer_name
            r["overlap"] = float(inter / max(1, max(peer_missing.size, missing.size)))
        per_family[name] = r
        shown = "—" if r["overlap"] is None else f"{r['overlap']:.4f} vs {r['overlap_peer']}"
        print(f"{name:34s} slots {r['slots']:7d}  survival {r['survival']:.4f}  "
              f"missing {r['n_missing']:6d}  at-budget {r['survival_at_budget']:.4f}  "
              f"below {r['survival_below_budget']:.4f}  multi {r['multi_marker_slots']}  "
              f"overlap {shown}")

    if not per_family:
        raise SystemExit("no sig shard is built on this host")
    out = Path(args.out) if args.out else Path(cfg.data_root) / "data" / "s34_v1" / "marker_survival.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    overlaps = [r["overlap"] for r in per_family.values() if r["overlap"] is not None]
    doc = {"host": cfg.name, "sig_id": int(sig_id), "families": per_family,
           "worst_survival": min(r["survival"] for r in per_family.values()),
           # `None` when no two measured shards share a build — an absent comparison, never a 1.0.
           "worst_overlap": min(overlaps) if overlaps else None,
           "builds": {str(n): sorted(k for k, r in per_family.items() if r["slots"] == n)
                      for n in sorted({r["slots"] for r in per_family.values()})}}
    out.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
