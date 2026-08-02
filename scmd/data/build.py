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
  * **unrenderable premise** — a dep M1 resolved to a name NEITHER S2's records NOR the hypothesis
    bank can put a type in a slot for. 9,328 of 110,181 cited premises had no S2 record [m]
    (GAP-M2-001); S7b's `hypo-bank` pass rendered 9,263 of them = 0.9930 [m] as VERIFIED binder
    types, and `build_examples` consults that bank as the fallback — so this drop reason now counts
    only the residue (the 65 `CategoryTheory` universe-metavariable failures, plus any dep of a
    block built without a bank). A bank-sourced type is routed through `premise_rest(style=HYP)`
    and NEVER through `SOURCE`: `_from_source` deletes the leading token up to the first whitespace
    or binder opener, which turns `∀ (a b : ℕ), …` into `(a b : ℕ), …` — the recorded GAP-M2-001
    design decision, pinned by `tests/unit/test_data_build_join.py`.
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
from scmd.data.premise import HYP, SOURCE, premise_rest, render_premise
from scmd.data.shard import Example, Manifest, ShardGeometry
from scmd.tok.align import canonical_text, dep_occurrences, encode_continuation, gold_labels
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
    #: GAP-M2-001's join, counted. `n_recovered_via_bank` is EMITTED examples that carry at least
    #: one bank-sourced slot — each one is a block the pre-join builder dropped as unrenderable.
    #: `n_bank_premises` is DISTINCT premises rendered from the bank (cache misses), the numerator
    #: against the bank's 9,263.
    n_recovered_via_bank: int = 0
    n_bank_premises: int = 0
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
                   stats: BuildStats, hyp_types: Mapping[str, str] | None = None,
                   on_progress: Callable[[str], None] | None = None) -> Iterator[Example]:
    """One example per parsed block that can be presented in full. Streams; holds no corpus.

    `hyp_types` is the hypothesis bank (`scmd.lean.hypo.load_bank`, reduced to `name -> hyp_type`),
    consulted only where S2's `types` has no record — GAP-M2-001's join. S2's record keeps
    precedence because `SOURCE` is the rendering the corpus was measured and gated under; the bank
    fills the 9,328-name hole, it does not re-render the premises that never had one.
    """
    premise_cache: dict[str, list[int]] = {}
    bank = hyp_types or {}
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
        missing = [d for d in deps if d not in types and d not in bank]
        if missing:
            stats.n_unrenderable_premise += 1
            _note(stats, name, f"no type record for {missing[0]!r}")
            continue
        uses_bank = any(d not in types for d in deps)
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
        # GAP-M4-001: an identifier is a premise reference only in TERM position. The lexical
        # filter inside `dep_occurrences` excludes case-alternative labels and named-argument /
        # field names; the declaration's own `usedConstants` (S2 stores it per tactic span) is the
        # weak signal that lets a constructor written in a match pattern keep its pointer — a case
        # label is never in it. Passed only where spans exist: an empty set from a spanless block
        # would claim elaborator knowledge nobody has.
        spans = decl.get("spans") or ()
        used = {c for sp in spans for c in (sp.get("used_constants") or ())} if spans else None
        occ = dep_occurrences(proof, deps, used_constants=used).occurrences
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
        bad_bank_type = False
        for d in deps:
            # Memoised across the whole build: 474,740 dep-set memberships over 100,853 distinct
            # premises, so four in five renderings are repeats. The slot text depends on the
            # premise alone, never on the theorem citing it — which is §5.3's rule that a slot
            # serves every occurrence, showing up here as a cache that is simply correct.
            toks = premise_cache.get(d)
            if toks is None:
                rec = types.get(d)
                if rec is not None:
                    pp, src = rec
                    text = premise_rest(d, pp, style=SOURCE, stmt_source=src)
                else:
                    # GAP-M2-001's join. A bank type is an ALREADY-RENDERED binder type that Lean
                    # verified re-elaborates to the premise's own type, so it goes through `HYP` —
                    # never through `SOURCE`, whose `_from_source` deletes a leading token and
                    # would mangle it (`∀ (a b : ℕ), …` -> `(a b : ℕ), …`).
                    try:
                        text = premise_rest(d, bank[d], style=HYP)
                    except ValueError as exc:
                        # A bank row the slot renderer refuses (`⋯`, `✝`, empty) should not exist —
                        # the bank is verified — but if one arrives, the block is dropped for the
                        # same reason and with the same counter an absent record earns: there is
                        # no honest slot text for it.
                        stats.n_unrenderable_premise += 1
                        _note(stats, name, f"bank type refused for {d!r}: {exc}")
                        bad_bank_type = True
                        break
                    stats.n_bank_premises += 1
                # THE REST, encoded as a CONTINUATION. The slot's name is randomised per example
                # (S8b) and prepended at assembly, so what is cacheable per premise is everything
                # after the name — and `encode_continuation` drops the codec's fragment LEAD space,
                # which belongs to the name rather than to the type.
                toks = encode_continuation(tokenizer, text)
                premise_cache[d] = toks
            if len(toks) > geom.lp - geom.name_lp:
                # TRUNCATED, not dropped: §5.2's Lp is a budget and 7.2% of premises exceed it even
                # at 64 (§5.2's table). Dropping the example would throw away the theorem for a
                # premise it may not even need in full; counting the truncation is what the F2 gate
                # is for. `premise.under_lp_frac` is the corpus-wide version of this counter.
                toks = toks[:geom.lp - geom.name_lp]
                stats.n_premise_truncated += 1
            premises.append(toks)
        if bad_bank_type:
            continue

        if not deps:
            stats.n_no_deps += 1
        if uses_bank:
            stats.n_recovered_via_bank += 1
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


def build_config_of(geom: ShardGeometry, *, premise_style: str = SOURCE,
                    hyp_bank_sha: str = "") -> dict[str, Any]:
    """Everything that can change a single example, folded into `corpus_id`.

    `premise_style` is in here because S6 chose between three renderings and the choice changes
    every premise slot in every example; a corpus built one way is not the corpus built the other.
    `hyp_bank_sha` (GAP-M2-001) is in here for the same reason, and only when a bank was joined:
    the bank decides which blocks exist and what ~9k slots say, so two builds against different
    bank bytes are different corpora — while a build with no bank keeps the S6 config
    byte-identical, which is what keeps `corpus_id 6776fcb5c8fd4521` re-derivable.
    """
    cfg: dict[str, Any] = {"lp": geom.lp, "lt": geom.lt, "ly": geom.ly, "k_max": geom.k_max,
                           "premise_style": premise_style, "labels": "dep_indexed_v1"}
    if hyp_bank_sha:
        cfg["hyp_bank_sha"] = hyp_bank_sha
    return cfg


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
