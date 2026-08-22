"""GAP-RUNS-009 PHASE 1 — enumerate the join-miss population and draw the pre-registered fixture.

    python tools/corpus/runs009_draw.py --n 200 --seed 0 \
        --out tests/fixtures/runs009_preflight200_names.jsonl        # ~40 s

NOT A GATED MEASUREMENT. CPU only, no Lean, no GPU. It emits a NAME LIST, not a score.

WHY IT EXISTS. GAP-RUNS-009's pre-registered rule says to draw "a seeded 200-target gold-oracle
fixture over the `elaborator` population … names committed so the draw is an INPUT — the S15 lesson".
The 2026-08-07 probe drew 67 names from that population and its script was never committed — the
ledger calls it one of "the scripts recorded in GAP-RUNS-009", and those are prose. So the
pre-registered measurement could not be taken without rewriting the enumeration. This is that
enumeration, committed, so the draw is reproducible rather than described.

WHICH POPULATION, AND WHY IT IS NOT THE ONE THE RULE'S COMMAND WOULD PRODUCE. `gold-fixtures
--population elaborator` draws from `elaborated_pairs` — 196,929 blocks, a SUPERSET of `parsed_pairs`
by 14,025. A 200-target draw from the superset contains ~14 join-miss rows and ~0.8 `where`-shaped
ones, and would re-measure S3's own oracle rather than the widening. The probe instead drew from the
join-miss set itself — the blocks `iter_blocks` yields that `deps_v3` has no record for — which is
the population the repair is about. Maintainer decision, 2026-08-21: draw from the join-miss subset.

AND AT ITS NATURAL RATE, WHICH IS THE OTHER HALF OF THE DECISION. The probe was "deliberately
STRATIFIED ~50/50 on the risk class rather than sampled at its natural 27.24%", and that
stratification is why its 0.9701 is not the pre-registered measurement. This pass does NOT stratify:
it samples uniformly from the join-miss population, so the `where` class appears at whatever rate it
occurs. Nothing here selects on the risk class at all — the risk class is not even computed, so it
cannot leak into the draw.

THE DRAW IS AN INPUT. The output is committed and consumed by `gold-fixtures --names-from`, which
re-extracts exactly those declarations with today's code. That is the S15 lesson: regenerating the
gold fixture after an extractor change once produced 200 declarations sharing ZERO rows with the
committed set, and "a regression fixture whose membership depends on the code it regresses cannot
separate the two". Re-running this script with the same `--seed`, the same records and the same deps
must reproduce the same file; `--verify` checks that against an existing one.

DETERMINISM. The sample is `random.Random(seed).sample(sorted(pop), n)` over a SORTED population, so
it depends on the seed and the population contents and on nothing else — not on dict order, not on
file order, not on the interpreter's hash seed.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def join_miss(records: Path, deps: Path, *, root_marker: str = "/mathlib/") -> list[tuple[str, str]]:
    """Every block `iter_blocks` yields that `deps.jsonl` has no record for, as `(file, name)`.

    This is GAP-RUNS-009's population predicate, computed the same way the gap measured it: the
    elaborator's `is_thm and proof_source` on one side, the deps artifact's declaration names on the
    other. `scmd/tok/corpus.py:75 iter_blocks` is the one definition of the first and is imported
    rather than reimplemented.
    """
    from scmd.tok.corpus import iter_blocks

    have: set[str] = set()
    with deps.open() as f:
        for line in f:
            for d in json.loads(line).get("decls", ()):
                fn = d.get("full_name")
                if fn is not None:
                    have.add(fn)

    out: list[tuple[str, str]] = []
    for b in iter_blocks(records):
        name = b.get("full_name")
        if name is None or name in have:
            continue
        # RELATIVE to the mathlib root, matching `runs009_preflight_names.jsonl`'s convention.
        # `records.jsonl` carries absolute paths and `build_gold_named` does `Path(root) / rel`,
        # which silently accepts an absolute `rel` — so an absolute path WORKS and pins the fixture
        # to this host's filesystem. A committed draw has to resolve on the laptop too.
        f = b.get("file") or ""
        if root_marker in f:
            f = f.split(root_marker, 1)[1]
        out.append((f, name))
    return out


def main(argv: list[str] | None = None) -> int:
    from scmd.common.paths import load_host_config
    from scmd.lean.corpus import ARTIFACT_DIRS

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--records", default="")
    ap.add_argument("--deps", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--verify", default="", help="an existing draw; assert this pass reproduces it")
    a = ap.parse_args(argv)

    cfg = load_host_config()
    root = Path(cfg.data_root) / "corpus"
    records = Path(a.records) if a.records else root / ARTIFACT_DIRS["extract"] / "records.jsonl"
    deps = Path(a.deps) if a.deps else root / ARTIFACT_DIRS["deps"] / "deps.jsonl"
    for p in (records, deps):
        if not p.is_file():
            raise SystemExit(f"missing input: {p}")

    pop = join_miss(records, deps)
    uniq = sorted(set(pop))
    print(f"join-miss population: {len(pop)} blocks, {len(uniq)} distinct (file, name)")
    print(f"  records {records}")
    print(f"  deps    {deps}")
    if len(uniq) < a.n:
        raise SystemExit(f"population {len(uniq)} smaller than the requested draw {a.n}")

    drawn = random.Random(a.seed).sample(uniq, a.n)
    drawn.sort()
    rows = [{"file": f, "full_name": n} for f, n in drawn]
    text = "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows)
    print(f"drew {len(rows)} at seed {a.seed} over {len({r['file'] for r in rows})} files")

    if a.verify:
        want = Path(a.verify).read_text(encoding="utf-8")
        same = want == text
        print(f"VERIFY against {a.verify}: {'reproduces' if same else 'DIFFERS'}")
        return 0 if same else 1
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
        print(f"wrote {a.out}")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
