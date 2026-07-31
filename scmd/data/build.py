"""The once-only corpus build: records + deps -> shards, with every drop counted.

§7's frequency table is corrected here in practice rather than in prose: extraction,
canonicalisation, dependency resolution, tokenisation of every statement and proof, and the
premise renderings are all **once**. Nothing in this file runs per epoch. What runs per epoch is
the tier draw, the `K` sample, the shuffle and the pad — which is why a dep-indexed proof label
(`scmd.data.shard`) matters: the per-epoch relabel is one gather over an array that was built here.

WHAT GETS DROPPED, AND WHY A DROP IS NEVER SILENT
─────────────────────────────────────────────────
`sufficiency_frac = 1.0` is a `do_not_proceed_if` with no tolerance, and the only honest way to
reach it is to emit no example whose gold dependency set cannot be presented in full. Four reasons
an example is not emitted, each counted separately because they say different things:

  * **over K_MAX** — more premises than BASE has slots. 27 of 196,929 [m]; the other side of S3's
    K=64 coverage 0.99985, and the `|deps| > K` policy §7 asks to be pinned. Pinned here: excluded,
    never truncated. Truncating would emit an example whose sufficiency guarantee is false, which is
    the one thing §3 promises.
  * **unrenderable premise** — a dep M1 resolved to a name S2 has no declaration record for, so
    there is no type to put in a slot. 9,328 of 110,181 cited premises [m].
  * **over Ly / over Lt** — the proof or the target does not fit its budget. R6 tracks the proof
    tail; §5.2's Lt=128 covers p99=89.
  * **uncodable** — text the layout codec refuses. Zero on this corpus, kept because zero measured
    is worth more than zero assumed.

A dropped example is not a defect to hide: it is a row of `shard.n_examples` against §3.2's 182,250
and a line in the report.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterator, Mapping, Sequence

from scmd.common.ids import corpus_id as _corpus_id
from scmd.common.schemas import AMBIENT_VERSION, K_MAX, LP, LT, LY
from scmd.data.premise import SOURCE, render_premise
from scmd.data.shard import Example, Manifest, ShardGeometry
from scmd.tok.align import canonical_text, dep_occurrences, gold_labels
from scmd.tok.codec import CODEC

#: Where the build writes, under `$data_root/`. One definition — the WR-21 lesson.
SHARD_SUBDIR = "shards"
BUILD_DIR = "corpus_v1"


@dataclass
class BuildStats:
    n_blocks: int = 0
    n_emitted: int = 0
    n_over_kmax: int = 0
    n_unrenderable_premise: int = 0
    n_over_ly: int = 0
    n_over_lt: int = 0
    n_uncodable: int = 0
    n_no_deps: int = 0
    n_label_error: int = 0
    n_premise_truncated: int = 0
    n_deps_total: int = 0
    drop_examples: list[dict[str, Any]] = field(default_factory=list)

    @property
    def n_dropped(self) -> int:
        return (self.n_over_kmax + self.n_unrenderable_premise + self.n_over_ly + self.n_over_lt
                + self.n_uncodable + self.n_label_error)

    def as_dict(self) -> dict[str, Any]:
        d = dict(self.__dict__)
        d["n_dropped"] = self.n_dropped
        d["emit_frac"] = round(self.n_emitted / self.n_blocks, 6) if self.n_blocks else 0.0
        d["drop_examples"] = self.drop_examples[:20]
        return d


def target_text(decl: Mapping[str, Any]) -> str:
    """What the model conditions on: the theorem's own signature, attributes and docstring gone.

    The same rendering a premise gets, so `TARGET` and `BASE` are written in one language. A model
    shown `theorem foo ...` in one slot and `foo : ...` in another would have to learn that they are
    the same kind of thing before it could learn anything else.
    """
    return render_premise(decl["full_name"], decl.get("pp_type") or "", style=SOURCE,
                          stmt_source=decl.get("stmt_source") or "")


def build_examples(blocks: Iterator[Mapping[str, Any]], *, deps_by_name: Mapping[str, Sequence[str]],
                   types: Mapping[str, tuple[str, str]], tokenizer: Any, geom: ShardGeometry,
                   stats: BuildStats,
                   on_progress: Callable[[str], None] | None = None) -> Iterator[Example]:
    """One example per parsed block that can be presented in full. Streams; holds no corpus."""
    premise_cache: dict[str, list[int]] = {}
    for decl in blocks:
        stats.n_blocks += 1
        if on_progress and stats.n_blocks % 20000 == 0:
            on_progress(f"{stats.n_blocks} blocks, {stats.n_emitted} emitted")
        name, proof = decl["full_name"], decl["proof_source"]
        deps = list(deps_by_name.get(name, ()))
        stats.n_deps_total += len(deps)

        if len(deps) > geom.k_max:
            stats.n_over_kmax += 1
            continue
        missing = [d for d in deps if d not in types]
        if missing:
            stats.n_unrenderable_premise += 1
            _note(stats, name, f"no type record for {missing[0]!r}")
            continue
        tgt_text = target_text(decl)
        try:
            CODEC.check(proof)
            CODEC.check(tgt_text)
        except Exception as exc:
            stats.n_uncodable += 1
            _note(stats, name, f"codec: {exc}")
            continue

        target = tokenizer.encode(tgt_text)
        if len(target) > geom.lt:
            stats.n_over_lt += 1
            continue

        slots = {d: i for i, d in enumerate(deps)}
        occ = dep_occurrences(proof, deps).occurrences
        try:
            ids = gold_labels(proof, occ, slots, tokenizer, geom.vocab_size, base_names=deps)
        except Exception as exc:
            stats.n_label_error += 1
            _note(stats, name, f"labels: {exc}")
            continue
        if len(ids) > geom.ly:
            stats.n_over_ly += 1
            continue

        premises = []
        for d in deps:
            # Memoised across the whole build: 474,740 dep-set memberships over 100,853 distinct
            # premises, so four in five renderings are repeats. The slot text depends on the
            # premise alone, never on the theorem citing it — which is §5.3's rule that a slot
            # serves every occurrence, showing up here as a cache that is simply correct.
            toks = premise_cache.get(d)
            if toks is None:
                pp, src = types[d]
                toks = list(tokenizer.encode(render_premise(d, pp, style=SOURCE,
                                                            stmt_source=src)))
                premise_cache[d] = toks
            if len(toks) > geom.lp:
                # TRUNCATED, not dropped: §5.2's Lp is a budget and 7.2% of premises exceed it even
                # at 64 (§5.2's table). Dropping the example would throw away the theorem for a
                # premise it may not even need in full; counting the truncation is what the F2 gate
                # is for. `premise.under_lp_frac` is the corpus-wide version of this counter.
                toks = toks[:geom.lp]
                stats.n_premise_truncated += 1
            premises.append(toks)

        if not deps:
            stats.n_no_deps += 1
        stats.n_emitted += 1
        yield Example(decl=name, target=target, proof=ids, premises=premises, deps=deps)


def _note(stats: BuildStats, name: str, why: str) -> None:
    if len(stats.drop_examples) < 20:
        stats.drop_examples.append({"decl": name, "why": why[:200]})


def sufficiency_violations(reader: Any, deps_by_name: Mapping[str, Sequence[str]]) -> list[str]:
    """Re-read the SHARD and check every gold dependency is present as a slot.

    Not a re-statement of what the builder did: the builder holds the dep list in memory and the
    shard holds token arrays, and this reads the second. §3's sufficiency guarantee is the one
    promise the task makes, so it is verified against the artifact a trainer will actually open.
    """
    bad = []
    for i in range(len(reader)):
        ex = reader.example(i)
        want = len(deps_by_name.get(ex["decl"], ()))
        if len(ex["premises"]) != want:
            bad.append(f"{ex['decl']}: {len(ex['premises'])} slots for {want} gold deps")
    return bad


def build_manifest(*, tokenizer_id: str, mathlib_rev: str, repl_commit: str, geom: ShardGeometry,
                   split: str, seed: int, build_config: Mapping[str, Any]) -> Manifest:
    from scmd.common.schemas import SHARD_SCHEMA

    cid = _corpus_id(mathlib_rev=mathlib_rev, repl_commit=repl_commit,
                     ambient_version=AMBIENT_VERSION, tokenizer_id_=tokenizer_id,
                     build_config=dict(build_config))
    return Manifest(schema=SHARD_SCHEMA, corpus_id=cid, tokenizer_id=tokenizer_id, geometry=geom,
                    n_examples=0, split=split, seed=seed, extra=dict(build_config))


def build_config_of(geom: ShardGeometry, *, premise_style: str = SOURCE) -> dict[str, Any]:
    """Everything that can change a single example, folded into `corpus_id`.

    `premise_style` is in here because S6 chose between three renderings and the choice changes
    every premise slot in every example; a corpus built one way is not the corpus built the other.
    """
    return {"lp": geom.lp, "lt": geom.lt, "ly": geom.ly, "k_max": geom.k_max,
            "premise_style": premise_style, "labels": "dep_indexed_v1"}


def write_splits(out_dir: str | Path, splits: Sequence[Any]) -> dict[str, Any]:
    """`splits.json` beside the shard: one assignment per declaration per split.

    Written once beside the arrays rather than as three copies of the corpus. A split is a
    partition of ids; duplicating 1.7 GB of tokens three times to express it would be the expensive
    way to say the same thing.
    """
    out = Path(out_dir)
    doc: dict[str, Any] = {"splits": {}, "assignment": {}}
    for s in splits:
        doc["splits"][s.name] = s.as_dict()
        for d in s.test:
            doc["assignment"].setdefault(d, {})[s.name] = "test"
        for d in s.train:
            doc["assignment"].setdefault(d, {})[s.name] = "train"
    (out / "splits.json").write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n",
                                     encoding="utf-8")
    return doc
