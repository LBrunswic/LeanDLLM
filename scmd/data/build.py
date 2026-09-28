"""The once-only corpus build: records + deps -> shards, with every drop counted.

§7's frequency table is corrected here in practice rather than in prose: extraction,
canonicalisation, dependency resolution, tokenisation of every statement and proof, and the
premise renderings are all **once**. Nothing in this file runs per epoch. What runs per epoch is
the tier draw, the `K` sample, the shuffle and the pad — which is why a dep-indexed proof label
(`scmd.data.shard`) matters: the per-epoch relabel is one gather over an array that was built here.

WHAT GETS DROPPED, AND WHY A DROP IS NEVER SILENT
─────────────────────────────────────────────────
`sufficiency_frac = 1.0` is a `do_not_proceed_if` with no tolerance, and the only honest way to
reach it is to emit no example whose gold dependency set cannot be presented in full. EIGHT
reasons an example is not emitted (an earlier edition of this line said four — the position filter
alone dropped 1,095), each counted separately because they say different things — and ONE reason
an example is emitted DEGRADED: a block with no `deps.jsonl` row at all gets `deps = ()` below and
ships as a zero-gold row. `n_no_deps` counts those together with genuinely-empty dep rows and
cannot distinguish them; at corpus_v2 that conflation was 14,025 no-record (GAP-RUNS-009, the
`iter_blocks`/`parsed_pairs` predicate seam) against 47,205 genuinely empty. The four originally
listed:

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
from typing import Any, Callable, Final, Iterator, Mapping, Sequence

from scmd.common.ids import corpus_id as _corpus_id
from scmd.common.schemas import AMBIENT_VERSION, K_MAX, LP, LT, LY, UNK_ID
from scmd.data.premise import HYP, SOURCE, premise_rest, render_premise
from scmd.data.shard import Example, Manifest, ShardGeometry
from scmd.tok.align import (DepOccurrence, dep_occurrences, encode_continuation, gold_labels,
                            gold_labels_with_spans)
from scmd.tok.codec import CODEC
from scmd.tok.corpus import antichain, proof_offset

#: Where the build writes, under `$data_root/`. One definition — the WR-21 lesson.
#:
#: `corpus_v2` since S8b, and the old directory is KEPT rather than overwritten. It is the artifact
#: S6's and S8's committed reports were measured against, and a `measure` run re-derives its figures
#: from the bytes on disk; overwriting it would turn two green reports into claims about a file that
#: no longer exists. The name tracks `SHARD_SCHEMA`, so a reader who finds both knows which is
#: which without opening a manifest.
SHARD_SUBDIR = "shards"
BUILD_DIR = "corpus_v2"


#: EVERY DROP REASON, ONCE: the field, and the phrase the report itemises it with. `n_dropped` sums
#: over this list and `build_measurements` renders its breakdown from the same list, so the total and
#: the itemisation CANNOT DIVERGE. That is not tidiness — it is WR-48 and WR-122, which are the same
#: defect twice:
#:
#:   * WR-48 (S8b): the hand-written breakdown summed to 2,998 of a stated 4,093, and the 1,095
#:     missing were S8b's OWN new filter — the largest new drop reason, invisible in the breakdown
#:     that exists to explain drops.
#:   * WR-122 (corpus_v3): the same string summed to 19,452 of a stated 21,489, and the missing
#:     2,037 were `n_sorry_bearing` 597 + `n_unbuilt_module` 1,351 + `n_cross_source_loser` 89 —
#:     three screens added after the string was written, whose counters reached `n_dropped` and not
#:     the prose. 597 `sorry`-bearing blocks were screened out of the frozen corpus with the number
#:     appearing ZERO times in its committed report, beside a zero-tolerance `emitted_sorry_count`
#:     the screen is what satisfies.
#:
#: Both were caught by an auditor reading the arithmetic. Adding a counter without adding it here
#: now changes `n_dropped` and the breakdown together, and `test_the_drop_itemisation_sums_to_
#: n_dropped` fails if a future author reintroduces a hand-written clause.
#: THE PHRASE RULE, because a violation of it is SILENT. The breakdown is `", ".join(f"{n} {phrase}")`
#: and `test_the_drop_breakdown_sums_to_the_total_it_states` parses it back, so a phrase must start
#: with a LETTER and contain no `(` and no `,` — otherwise the parser stops early or over-splits and
#: reads a short sum, which is indistinguishable from the defect it exists to catch. Both mistakes
#: were made while writing this list: a bracket in "position-impossible (self-citing)" truncated the
#: parse at 7 clauses of 13, and a leading backtick in "`sorry`-bearing" dropped it to 12.
#: `test_every_drop_phrase_is_parseable_by_the_guard_that_reads_them` asserts the rule.
DROP_COUNTERS: Final[tuple[tuple[str, str], ...]] = (
    ("n_over_kmax", "over K_MAX"),
    ("n_unrenderable_premise", "with a premise that has no type record"),
    ("n_over_ly", "over Ly"),
    ("n_over_lt", "over Lt"),
    ("n_uncodable", "uncodable"),
    ("n_label_error", "label errors"),
    ("n_self_cite", "position-impossible and self-citing"),
    ("n_below_target", "position-impossible and citing an own-module premise at or below them"),
    ("n_cross_source_loser", "declared by another source that owns the name"),
    ("n_unbuilt_module", "in a module with no compiled .olean"),
    ("n_sorry_bearing", "with a `sorry` proof"),
    # corpus_v4's two, INERT until their flags are passed. Registered here from the start so that
    # turning a screen on cannot be the commit that breaks the accounting identity.
    ("n_unk_refused", "carrying an <unk> the tokenizer cannot represent"),
    ("n_screen_unverifiable", "whose own gold proof the verifier could not justify"),
    # corpus_v5c's two, INERT until their flags are passed (2026-09-25).
    ("n_no_deps_record", "with no deps record at all"),
    ("n_not_selected", "outside the --only-names keep list"),
    # corpus_v5c's target pointers (ruling 2, 2026-09-26), INERT unless target refs are supplied.
    ("n_target_no_source", "with no source statement to carry target pointers"),
    ("n_target_label_error", "whose target could not be labelled"),
    # corpus_v5c, the maintainer's ruling of 2026-09-28: a row whose proof names a constant only
    # inside an `aesop`/`grind` argument that no `.ilean` reference records is REFUSED. INERT until
    # `--refuse-unrecorded-tactic-args` is passed.
    ("n_unrecorded_tactic_arg", "naming a constant only inside an aesop/grind argument no reference records"),
)


@dataclass
class BuildStats:
    n_blocks: int = 0
    n_emitted: int = 0
    n_over_kmax: int = 0
    n_unrenderable_premise: int = 0
    #: GAP-M2-023's option (a), EXECUTED: blocks whose module has no compiled `.olean` in its own
    #: source's workspace. Extraction walks `.lean` FILES and the REPL elaborates from source, so an
    #: unbuilt module extracts happily; `cmd_env_names` cannot import it, so its declarations are
    #: absent from the source's own name table, so `resolve()` answers None for them and the
    #: dependency is dropped from `deps.jsonl` SILENTLY -- and `sufficiency_violations` then compares
    #: the shard against that same truncated artifact, so `shard.sufficiency_frac` reads 1.0 over
    #: rows whose gold premises were removed. Aligning the two populations is the only option under
    #: which that row means what it says. Decided by the maintainer 2026-08-18, BEFORE any v3
    #: example count existed, which is the only window in which it is a decision rather than a fit.
    n_unbuilt_module: int = 0
    #: Blocks dropped because another source owns the name under `[S21].dup_resolution`.
    #: Counted rather than silent: a screen that deletes rows from a gated count and reports
    #: nothing is the WR-92 shape, and this one deletes them from `shard.n_examples`.
    n_cross_source_loser: int = 0
    n_over_ly: int = 0
    n_over_lt: int = 0
    n_uncodable: int = 0
    n_no_deps: int = 0
    #: `--require-deps-record` (corpus_v5c). A block whose name has NO `deps.jsonl` record is not a
    #: block with an empty BASE — it is one whose BASE nobody computed: 24,630 of v5b's rows, mostly
    #: `instance`s, shipped with zero slots while their proofs cite premises (2.8% of all rows,
    #: 5.9% of mathlib's). `n_no_deps` cannot tell the two apart, which is why this is its own count.
    n_no_deps_record: int = 0
    #: `--only-names`: blocks outside a keep list. A SELECTION, not a judgement — it exists so a
    #: mini build can be a stratified sample rather than `--limit`'s one-source prefix.
    n_not_selected: int = 0
    #: `--pointer-rules v2` (corpus_v5c): occurrences recovered from `@_root_.X` and from field
    #: notation on a constant (`scmd.tok.align.POINTER_RULES`). Zero under v1 by construction.
    n_root_prefix_pointed: int = 0
    n_projection_prefix_pointed: int = 0
    #: corpus_v5c target pointers: rows refused because the target had no source statement (a
    #: `pp_type` fallback the statement references do not index), rows whose target labelling
    #: raised, pointer tokens emitted into targets, and statement references to a constant with no
    #: slot (a declared-ambient member, or the declaration's own auxiliary).
    n_target_no_source: int = 0
    n_unrecorded_tactic_arg: int = 0
    n_target_label_error: int = 0
    n_target_pointers: int = 0
    n_target_ref_unslotted: int = 0
    #: `--pointer-rules v3`: occurrences the elaborator's `.ilean` reference decided; references to
    #: a constant that is NOT a dep (the outside-BASE residual measured with no lexer — ambient
    #: constants included, which the audit separates); and occurrences [S15]'s rule would have
    #: left written.
    n_resolved_pointed: int = 0
    n_resolved_not_in_deps: int = 0
    #: corpus_v5c C7: the two counts split by WHY a reference is not a slot (`ambient`, `self`,
    #: `label`, `other`; `scmd.tok.align.DepAlignment`). Built from the `.ilean` deps rule, every
    #: class but `other` is excluded by design, so `other` is the pre-registered zero.
    resolved_not_in_deps_by_class: dict[str, int] = field(default_factory=dict)
    target_ref_unslotted_by_class: dict[str, int] = field(default_factory=dict)
    n_resolved_overrode_uncertain: int = 0
    n_label_error: int = 0
    n_premise_truncated: int = 0
    n_deps_total: int = 0
    #: GAP-M2-001's join, counted. `n_recovered_via_bank` is EMITTED examples that carry at least
    #: one bank-sourced slot — each one is a block the pre-join builder dropped as unrenderable.
    #: `n_bank_premises` is DISTINCT premises rendered from the bank (cache misses), the numerator
    #: against the bank's 9,263.
    n_recovered_via_bank: int = 0
    n_bank_premises: int = 0
    #: S7c's byproduct, made actionable. A dep that cannot precede its target in the target's own
    #: file is a resolver defect, not a premise: `n_self_cite` counts targets citing THEMSELVES and
    #: `n_below_target` targets citing an own-module premise declared at or after them. Both are
    #: dropped as whole blocks (see `build_examples`), and `n_position_impossible_deps` is the gated
    #: figure — `[S8b].position_impossible_dep_count = 0` counts deps that SHIP, so a block that
    #: never ships contributes none.
    n_self_cite: int = 0
    n_below_target: int = 0
    n_position_impossible_deps: int = 0
    #: S30's signature channel, counted where it is rendered. `n_sig_slots` is gold slots a build
    #: with a sig map attempted; `n_sig_missing` had no row (the `shard.sig_coverage` denominator
    #: pair); `n_sig_tokens_total`/`n_sig_tokens_kept` price the pad-fill truncation — kept/total
    #: is `tok.sig_tokens_kept_frac`. Valid because the suffix starts at a Metaspace boundary, so
    #: the rest's tokenisation is a PREFIX of the suffixed tokenisation and the difference is
    #: exactly the channel.
    n_sig_slots: int = 0
    n_sig_missing: int = 0
    n_sig_tokens_total: int = 0
    n_sig_tokens_kept: int = 0
    #: The don't-rewrite-an-uncertain-resolution rule, counted — because until [S15] it was wired
    #: into the ORACLE and not into this builder, and the absence was invisible.
    #: `deps_carry_uncertain` is a property of the ARTIFACT (did the extraction emit the name
    #: lists?) and is what separates "nothing was uncertain" from "this pass could not tell";
    #: `n_uncertain_decls` counts declarations the rule had something to say about and
    #: `n_uncertain_left_as_written` the occurrences it actually left alone. A build reporting
    #: `deps_carry_uncertain = False` is shipping rewrites `gates.toml`'s
    #: `oracle_uses_the_corpus_filter_configuration` asserts the two sides agree on.
    deps_carry_uncertain: bool = False
    n_uncertain_decls: int = 0
    n_uncertain_left_as_written: int = 0
    #: S25 / GAP-M5-007: the sixth array's own accounting, over EMITTED examples. The two
    #: zero-tolerance counters are `[S25]`'s "cannot happen" claims — a tactic boundary strictly
    #: inside a premise occurrence, and a span whose mapping raised — counted here because a
    #: silent drop at build time would surface three stages later as a masking rate nobody can
    #: explain. `spans_by_source` is the per-library coverage row (a corpus_v3 source whose
    #: extraction lacked spans ships zero-span rows, counted, never silent).
    n_with_spans: int = 0
    n_spans_total: int = 0
    n_spans_exact: int = 0
    n_span_boundary_in_occurrence: int = 0
    n_span_map_error: int = 0
    spans_by_source: dict[str, list[int]] = field(default_factory=dict)
    #: GAP-M2-023's option (c), the half that option (a) cannot reach. `[in_own_table, emitted]` per
    #: source, over EMITTED declarations. Aligning on `.olean` removes the DOMINANT cause of a name
    #: being absent from its source's table (87.2% of missing names, per the entry's own measurement)
    #: and it is deliberately blind to the rest -- `flt` has 0 unbuilt modules and 243 missing names,
    #: so at least one further cause exists and is undiagnosed. This row is what makes that residue
    #: VISIBLE instead of silent, which is the doctrine `sources.excluded_count` already follows: the
    #: shard does not become sound by being measured, but a reader can now see how sound it is.
    own_name_by_source: dict[str, list[int]] = field(default_factory=dict)
    #: `[S21].emitted_sorry_count_max = 0`, ENFORCED rather than merely reported. The bound has been
    #: pre-registered since [S19] -- its `do_not_proceed_if` reads "a `sorry`-bearing declaration is
    #: emitted as an example ... its proof is the absence of a proof; training on it teaches the
    #: token" -- and until S21e NO drop path in this builder applied it. `cmd_build` re-derived the
    #: count afterwards from `records.jsonl` and the corpus_v3 probe read 450, which is the shape of
    #: a gate that reports a rule nobody executes. Counted here so the two numbers are separate: this
    #: is what the BUILD removed, `shard.emitted_sorry_count` is what an independent pass over the
    #: records can still find in the shard, and the second is the one that is gated.
    n_sorry_bearing: int = 0
    #: `<unk>` IN THE EMITTED ARRAYS, per surface. Action A4, and the reason it is a counter rather
    #: than a post-hoc scan: corpus_v2 shipped 0 `<unk>` in 21,240,825 tokens and corpus_v3 shipped
    #: 6,376 on the same tokenizer artifact -- 818 of them INSIDE PROOFS, so those gold proofs are
    #: not recoverable from their own encoding and can never verify -- under a build that was green,
    #: because nothing in this class counted anything. `[S4].unk_rate_max = 0.0` exists and states
    #: the reason (*"an `<unk>` in a proof is a character the model can never emit"*) but is scoped
    #: to a mathlib population by `scmd/tok/cli.py`, so no gate read it for corpus_v3.
    #:
    #: REPORTED, NOT ENFORCED, and deliberately so. Refusing `<unk>`-bearing rows is proposal P2 of
    #: `doc/corpus-quality-criteria.md` and needs pre-registration BEFORE a v4 shard exists; adding
    #: the counter does not. What this closes is the invisibility, which is the half that let
    #: source #80 ship unnoticed. Split by surface because the three are not equally bad: one in a
    #: PROOF makes the row unwinnable, one in a TARGET or a PREMISE degrades the conditioning.
    #: POINTER SUPERVISION, per gold slot. A gold citation with no `vocab_size + slot` label in the
    #: proof array is a premise the example presents and supervises NOTHING on, so the pointer head
    #: gets no signal for it while the row still counts as `has_gold` in every eval stratum.
    #: corpus_v2 shipped 19,748 of 429,538 (4.5975%); corpus_v3 shipped 87,926 of 616,881
    #: (14.2533%), a 3.1x regression that no gate, counter or test saw -- GAP-M4-002, whose own
    #: claim that "the fixture pin keeps the numbers from regressing silently meanwhile" was false
    #: because that fixture asserts literals and never opens a shard.
    #:
    #: Counted HERE rather than by an audit scan for the reason A4's counters are: a rate that only
    #: an instrument can see is a rate nobody reads. `tools/measure/example_quality.py` remains the
    #: independent check, and the two must agree.
    #: Emitted rows with at least one gold dependency — the rows that TEST SELECTION at all. The
    #: complement is `zero_gold`, which `doc/corpus-quality-criteria.md` C2 splits in two: rows
    #: genuinely needing no premise (legitimate corpus, capped never cut) and rows whose gold proof
    #: cites real premises the extractor never recorded (unsolvable by construction, and the
    #: deps_v4 repair's whole target). Counted at the build because `[S32]` gates on it: a size
    #: gate was only ever a proxy for "how much usable corpus is there", and this is the quantity
    #: itself.
    n_solvable: int = 0
    n_gold_slots: int = 0
    n_unpointed_gold_slots: int = 0
    #: the same count before target pointers existed: slots no PROOF pointer names (report-only)
    n_unpointed_gold_slots_proof_only: int = 0
    #: P2, and the ONLY criterion `doc/corpus-quality-criteria.md` makes a refusal rather than a cap:
    #: a row whose proof carries a character the tokenizer cannot represent is not recoverable from
    #: its own encoding and can never verify, so it has no training value at any sampling rate.
    #: corpus_v3 shipped 1,779 such rows, 818 of them with the `<unk>` inside the PROOF.
    n_unk_refused: int = 0
    #: GAP-RUNS-009's option (e): the gold-oracle screen's drop list. A repaired row whose own gold
    #: proof the verifier cannot justify against its own `BASE` is unsolvable in the same way the
    #: rows the repair fixes were — keeping it would trade one unsolvable class for a smaller one.
    n_screen_unverifiable: int = 0
    n_unk_rows: int = 0
    n_unk_in_proof: int = 0
    n_unk_in_target: int = 0
    n_unk_in_premise: int = 0
    drop_examples: list[dict[str, Any]] = field(default_factory=list)

    @property
    def n_dropped(self) -> int:
        """Blocks the build refused, summed over `DROP_COUNTERS` — the ONE list, never a second."""
        return sum(getattr(self, f) for f, _ in DROP_COUNTERS)

    def as_dict(self) -> dict[str, Any]:
        d = dict(self.__dict__)
        d["n_dropped"] = self.n_dropped
        d["emit_frac"] = round(self.n_emitted / self.n_blocks, 6) if self.n_blocks else 0.0
        d["spans_present_frac"] = (round(self.n_with_spans / self.n_emitted, 6)
                                   if self.n_emitted else 0.0)
        d["spans_exact_frac"] = (round(self.n_spans_exact / self.n_spans_total, 6)
                                 if self.n_spans_total else 1.0)
        d["unpointed_gold_frac"] = (round(self.n_unpointed_gold_slots / self.n_gold_slots, 6)
                                    if self.n_gold_slots else 0.0)
        d["unk_row_frac"] = round(self.n_unk_rows / self.n_emitted, 6) if self.n_emitted else 0.0
        d["zero_gold_frac"] = (round(1 - self.n_solvable / self.n_emitted, 6)
                               if self.n_emitted else 0.0)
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


def position_impossible(target: str, module: str, char_start: Any, deps: Sequence[str],
                        pos_of: Mapping[str, tuple[str, int]]) -> list[str]:
    """The deps that cannot have been in scope when the target's proof elaborated.

    Two shapes, both S3 resolver defects rather than facts about mathlib, and both found by S7c's
    `slot_closure.py` while it was measuring something else:

      * **self-citation** — a declaration is not in scope for its own proof. 958 targets.
      * **below-target own-module** — a later sibling is not in scope at all. 135 targets. The
        mechanism is worth keeping: `Finset.card_image_le` writes `card_map`, `Finset.card_map` is
        38 lines BELOW it, so Lean bound `Multiset.card_map` — while S3's cheap resolver, reading a
        module's names as ONE scope, recorded the Finset one.

    A position is only comparable inside its own module, so a dep in another file is never
    position-impossible here however it is ordered; and an own-module dep whose position is unknown
    is NOT flagged, because "no record" is not "below" and this filter may only reject what it can
    justify (S3's rule for the cheap verifier, applied one module over).
    """
    if char_start is None:
        return [d for d in deps if d == target]
    tp = int(char_start)
    out = []
    for d in deps:
        if d == target:
            out.append(d)
            continue
        hit = pos_of.get(d)
        if hit is not None and hit[0] == module and hit[1] >= tp:
            out.append(d)
    return out


def build_examples(blocks: Iterator[Mapping[str, Any]], *, deps_by_name: Mapping[str, Sequence[str]],
                   types: Mapping[str, tuple[str, str]], tokenizer: Any, geom: ShardGeometry,
                   stats: BuildStats, hyp_types: Mapping[str, str] | None = None,
                   pos_of: Mapping[str, tuple[str, int]] | None = None,
                   uncertain_by_name: Mapping[str, Sequence[str]] | None = None,
                   keep_files: Mapping[str, frozenset[str]] | None = None,
                   unbuilt: frozenset[str] | None = None,
                   sorry_names: frozenset[str] | None = None,
                   own_names: Mapping[str, frozenset[str]] | None = None,
                   source_of: Callable[[str], str] | None = None,
                   sig_suffix_of: Mapping[str, str] | None = None,
                   refuse_unk: bool = False,
                   drop_names: frozenset[str] | None = None,
                   require_deps_record: bool = False,
                   keep_names: frozenset[str] | None = None,
                   pointer_rules: str = "v1",
                   resolved_refs: Mapping[tuple[str, str], Mapping[tuple[int, int], str]] | None = None,
                   target_refs: Mapping[tuple[str, str], Sequence[tuple[int, int, str]]] | None = None,
                   deps_by_key: Mapping[tuple[str, str], Sequence[str]] | None = None,
                   ambient_names: frozenset[str] = frozenset(),
                   ref_flags: Mapping[tuple[str, str], Mapping[tuple[int, int], str]] | None = None,
                   refuse_unrecorded_tactic_args: bool = False,
                   referenced_constants: frozenset[str] | None = None,
                   on_progress: Callable[[str], None] | None = None) -> Iterator[Example]:
    """One example per parsed block that can be presented in full. Streams; holds no corpus.

    `hyp_types` is the hypothesis bank (`scmd.lean.hypo.load_bank`, reduced to `name -> hyp_type`),
    consulted only where S2's `types` has no record — GAP-M2-001's join. S2's record keeps
    precedence because `SOURCE` is the rendering the corpus was measured and gated under; the bank
    fills the 9,328-name hole, it does not re-render the premises that never had one.

    `uncertain_by_name` is `decl -> deps M1 resolved ambiguously and could not confirm`, from S3's
    record. Those occurrences are left as WRITTEN rather than rewritten to the resolved name: Lean
    disambiguates an overload by elaboration, not by scope rank, so the rank is a coin flip exactly
    there ([S15]; `E-open-ambiguity-is-resolved-by-elaboration`).

    IT IS `ambiguous ∩ unconfirmed`, AND AN EARLIER EDITION OF THIS LINE SAID "`ambiguous` MINUS
    `confirmed`", WHICH WOULD SILENTLY OVER-DEMOTE BY AN ORDER OF MAGNITUDE. `as_dict` emits
    `ambiguous` and **`unconfirmed`** — there is no `confirmed` key in a `deps.jsonl` row, so a
    literal implementation subtracts an ABSENT key, i.e. the empty set, and hands every ambiguous
    resolution to the rule instead of the unconfirmed ones. The two spellings are equivalent where
    it matters (`deps = confirmed ⊎ unconfirmed`, so they differ only by ambiguous AMBIENT names,
    which can never be `hits[0]` inside `dep_occurrences` because `by_suffix` is built over `deps`
    alone) — but only one of them is a key that exists. `scmd.tok.corpus.load_uncertain` is the one
    reader and it takes the intersection.

    Absent from an extraction that predates the field, under which the filter is unchanged. That is
    NOT silent: `BuildStats.deps_carry_uncertain` records whether the artifact offered the field at
    all, so a build cannot claim the rule without having run it.

    `pos_of` is `premise -> (module, char_start)` and turns on the position-impossible filter
    (S8b). A block with such a dep is DROPPED WHOLE rather than having the dep removed, and that is
    the conservative reading rather than the tidy one: the dep record is known wrong, so the
    identifier the proof wrote resolved to something the dep set does not name, and emitting the
    example minus that dep would leave the proof citing a premise with no slot — which is exactly
    the missing-slot failure §3's sufficiency guarantee exists to prevent, arriving as a silent
    label instead of a loud drop. 1,093 blocks of 160,654 is 0.68%, a rounding error against
    §7.2's ceiling, which is the trade S6 already accepted for GAP-M2-001.
    """
    premise_cache: dict[str, list[int]] = {}
    bank = hyp_types or {}
    positions = pos_of or {}
    for decl in blocks:
        stats.n_blocks += 1
        if on_progress and stats.n_blocks % 20000 == 0:
            on_progress(f"{stats.n_blocks} blocks, {stats.n_emitted} emitted")
        name, proof = decl["full_name"], decl["proof_source"]
        if keep_names is not None and name not in keep_names:
            stats.n_not_selected += 1
            continue
        # `[S21].dup_resolution = "mathlib_wins"`, EXECUTED rather than merely declared. A lemma
        # staged in a downstream `ForMathlib/` subtree and already upstreamed is two blocks with one
        # name; `attribute_sources` names the winner and this is where the loser's block is dropped.
        # Only names DECLARED BY MORE THAN ONE SOURCE appear in `keep_files`, so the common path
        # never looks anything up. Measured over the 34 sources extracted by 2026-08-15: 39 names,
        # >= 41 collision pairs, `brownianmotion` alone staging 27 `CountableSupClosed.*`.
        if keep_files is not None and name in keep_files:
            if str(decl.get("file") or "") not in keep_files[name]:
                stats.n_cross_source_loser += 1
                _note(stats, name, "declared by another source too; `mathlib_wins` keeps that block")
                continue

        # GAP-M2-023 option (a). FIRST of the drop screens after the ownership one, because it is a
        # restriction of the POPULATION rather than a judgement about a block: a block from an
        # unbuilt module is one this corpus cannot state a sufficiency guarantee for, so it should
        # not reach any counter that describes blocks we could have kept. The set is precomputed
        # once from the filesystem (`cmd_build`), so the hot path is one frozenset membership.
        if unbuilt and str(decl.get("module") or "") in unbuilt:
            stats.n_unbuilt_module += 1
            _note(stats, name, f"module {decl.get('module')!r} has no .olean; its names cannot be "
                               "in its own source's table, so its deps resolve silently short")
            continue

        # `[S21].emitted_sorry_count_max = 0`. Beside the unbuilt screen and for the same reason: a
        # declaration whose proof is `sorry` is an UNPROVED declaration, so it is not a block this
        # corpus could have kept and judged, and it must not reach a renderability counter and read
        # as a block we lost to the premise boundary.
        #
        # THE SET IS KEYED BY NAME, NOT BY BLOCK, AND THAT IS NOT AN OPTIMISATION. `cmd_build`'s
        # own re-derivation of `emitted_sorry` OR-s over EVERY block of an emitted name -- its
        # comment says the direction of safety on a zero-tolerance row is to over-report -- so a
        # declaration carrying one `sorry` block and one clean block would still turn the gate red
        # if only the `sorry` block were dropped. Measured on corpus_v3: 654 `sorry`-bearing names,
        # 277,937 clean names, intersection EMPTY, so the two screens coincide today and the test
        # is the guard rather than the observation.
        # GAP-RUNS-009 option (e), the gold-oracle screen. Beside the `sorry` screen and for the
        # same reason: both drop a block on a property of the block itself, decided before any
        # rendering work is spent on it. The list is produced by a REPL pass over the repaired
        # population (`tools/corpus/gold_screen.py`) and is an INPUT here — this builder never
        # verifies anything, which keeps M2 free of M1.
        if drop_names and name in drop_names:
            stats.n_screen_unverifiable += 1
            _note(stats, name, "the gold-oracle screen could not justify this row's own gold proof "
                               "against its own BASE (GAP-RUNS-009 option (e))")
            continue

        if sorry_names and name in sorry_names:
            stats.n_sorry_bearing += 1
            _note(stats, name, "`sorry`-bearing proof; a declaration whose proof is the absence of "
                               "a proof is not an example ([S21].emitted_sorry_count_max = 0)")
            continue

        # `deps_by_key` (corpus_v5c, `--deps-by-module`): the row's OWN record, keyed (module, name).
        # A name declared in several environments has one record per module, and `deps_by_name`
        # would hand this row whichever was read last (`scmd.tok.corpus.load_deps_by_module`).
        if deps_by_key is not None:
            dkey = (str(decl.get("module") or ""), name)
            has_record, deps = dkey in deps_by_key, list(deps_by_key.get(dkey, ()))
        else:
            has_record, deps = name in deps_by_name, list(deps_by_name.get(name, ()))
        if require_deps_record and not has_record:
            stats.n_no_deps_record += 1
            _note(stats, name, "no deps record: its BASE was never computed, so an empty one would "
                               "be a claim nobody measured (corpus_v5c, --require-deps-record)")
            continue
        if refuse_unrecorded_tactic_args and resolved_refs is not None:
            # The ruling of 2026-09-28: a constant named only inside `aesop (add ...)` or
            # `grind [...]` is resolved by the tactic, never by the elaborator, so `.ilean` holds
            # no reference, BASE holds no slot, and the model would see the name spelled out. The
            # row is refused rather than given a slot from a second source.
            from scmd.data.ilean_deps import scope_candidates, unrecorded_tactic_args
            from scmd.lean.deps import local_binders
            if "aesop" in proof or "grind" in proof:
                refs = resolved_refs.get((str(decl.get("module") or ""), name), {})
                opens = tuple(decl.get("opens") or ())
                known = referenced_constants or frozenset()
                miss = unrecorded_tactic_args(
                    proof, [(a, b) for a, b in refs],
                    local_binders(decl.get("stmt_source") or "", proof),
                    is_constant=lambda w: any(c in known for c in scope_candidates(w, name, opens)))
                if miss:
                    stats.n_unrecorded_tactic_arg += 1
                    _note(stats, name, f"names {miss[:3]} only inside an aesop/grind argument that "
                                       "no .ilean reference records (ruling 2026-09-28)")
                    continue
        stats.n_deps_total += len(deps)

        if pos_of is not None and deps:
            bad = position_impossible(name, decl.get("module") or "", decl.get("char_start"),
                                      deps, positions)
            if bad:
                stats.n_position_impossible_deps += len(bad)
                if name in bad:
                    stats.n_self_cite += 1
                else:
                    stats.n_below_target += 1
                _note(stats, name, f"position-impossible dep {bad[0]!r} (S3 resolver defect)")
                continue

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

        slots = {d: i for i, d in enumerate(deps)}
        if target_refs is not None:
            # corpus_v5c ruling 2: every constant the statement names is a pointer to its slot. The
            # references index `target_text`'s own coordinates (`scmd.data.premise.
            # from_source_with_map`), which is only true of a SOURCE-rendered statement — a
            # `pp_type` fallback is another text, so its row is refused rather than mislabelled.
            if not (decl.get("stmt_source") or "").strip():
                stats.n_target_no_source += 1
                _note(stats, name, "no source statement: target references do not index a "
                                   "pp_type rendering (corpus_v5c, target pointers)")
                continue
            tocc = []
            for s0, e0, c in target_refs.get((decl.get("module") or "", name), ()):
                if c not in slots:
                    stats.n_target_ref_unslotted += 1
                    cls = ("ambient" if c in ambient_names
                           else "self" if (c == name or c.startswith(name + ".")) else "other")
                    tub = stats.target_ref_unslotted_by_class
                    tub[cls] = tub.get(cls, 0) + 1
                    continue
                if tgt_text.startswith("_root_.", s0):
                    s0 += len("_root_.")
                tocc.append(DepOccurrence(dep=c, written=tgt_text[s0:e0], char_start=s0,
                                          char_end=e0))
            try:
                target = gold_labels(tgt_text, tocc, slots, tokenizer, geom.vocab_size,
                                     base_names=deps)
            except Exception as exc:
                stats.n_target_label_error += 1
                _note(stats, name, f"target label: {exc}")
                continue
            stats.n_target_pointers += sum(1 for t in target if t >= geom.vocab_size)
        else:
            target = tokenizer.encode(tgt_text)
        if len(target) > geom.lt:
            stats.n_over_lt += 1
            continue
        # GAP-M4-001: an identifier is a premise reference only in TERM position. The lexical
        # filter inside `dep_occurrences` excludes case-alternative labels and named-argument /
        # field names; the declaration's own `usedConstants` (S2 stores it per tactic span) is the
        # weak signal that lets a constructor written in a match pattern keep its pointer — a case
        # label is never in it. Passed only where spans exist: an empty set from a spanless block
        # would claim elaborator knowledge nobody has.
        spans = decl.get("spans") or ()
        used = {c for sp in spans for c in (sp.get("used_constants") or ())} if spans else None
        # The uncertain set arrives from S3's record via `scmd.tok.corpus.load_uncertain`. Counted
        # rather than merely applied: `(uncertain_by_name or {}).get(name)` swallows an absent
        # artifact field and an absent declaration identically, and a rule nobody can see run is a
        # rule nobody notices is off.
        unsure = (uncertain_by_name or {}).get(name)
        al = dep_occurrences(proof, deps, used_constants=used,
                             stmt_source=decl.get("stmt_source") or "", uncertain=unsure,
                             pointer_rules=pointer_rules,
                             resolved_refs=(resolved_refs.get(
                                 (decl.get("module") or "", name), {})
                                 if resolved_refs is not None else None),
                             ambient=ambient_names, own=name,
                             ref_flags=(ref_flags or {}).get((decl.get("module") or "", name)))
        occ = al.occurrences
        stats.n_root_prefix_pointed += al.n_root_prefix
        stats.n_projection_prefix_pointed += al.n_projection_prefix
        stats.n_resolved_pointed += al.n_resolved_pointed
        stats.n_resolved_not_in_deps += al.n_resolved_not_in_deps
        for cls, k in al.resolved_not_in_deps_by_class.items():
            stats.resolved_not_in_deps_by_class[cls] = \
                stats.resolved_not_in_deps_by_class.get(cls, 0) + k
        stats.n_resolved_overrode_uncertain += al.n_resolved_overrode_uncertain
        if unsure:
            stats.n_uncertain_decls += 1
            stats.n_uncertain_left_as_written += al.n_uncertain
        # S25: the labels and their tactic spans come from ONE call — the spans are mapped through
        # the same cut/shift arithmetic the labels are built with, so they index the FINAL
        # sequence (what `corrupt` masks). The raw spans are file-absolute; rebase by the proof's
        # own offset and take the antichain, which is what S5 measured and what §6's granularity
        # is defined on (nested children would only be merged away by `atomic_units` at train
        # time).
        chain = [dict(sp, char_start=int(sp["char_start"]) - proof_offset(decl),
                      char_end=int(sp["char_end"]) - proof_offset(decl))
                 for sp in antichain(list(spans))] if spans else []
        try:
            ids, lspans = gold_labels_with_spans(proof, occ, slots, tokenizer, geom.vocab_size,
                                                 base_names=deps, tactic_spans=chain)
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
                if sig_suffix_of is not None:
                    # The channel, appended INSIDE the cacheable rendering: the suffix depends on
                    # the premise alone (§5.3's rule that a slot serves every occurrence), and it
                    # begins at a Metaspace boundary so the rest's tokens are unchanged before it.
                    sfx = sig_suffix_of.get(d, "")
                    stats.n_sig_slots += 1
                    if sfx:
                        n_rest = len(encode_continuation(tokenizer, text))
                        toks = encode_continuation(tokenizer, text + sfx)
                        budget = geom.lp - geom.name_lp
                        n_sig = len(toks) - n_rest
                        stats.n_sig_tokens_total += n_sig
                        stats.n_sig_tokens_kept += max(0, min(len(toks), budget)
                                                       - min(n_rest, budget))
                    else:
                        stats.n_sig_missing += 1
                        toks = encode_continuation(tokenizer, text)
                else:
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

        # P2, AND IT MUST BE DECIDED BEFORE `n_emitted`. A refusal after the increment would make
        # `n_blocks == n_emitted + n_dropped` false, which is the identity WR-122's accounting rests
        # on — so the `<unk>` scan is hoisted here rather than left beside the counters it feeds.
        # A label id >= vocab_size is a POINTER, never a token, so `proof` is filtered before it is
        # scanned; without that a pointer into slot `UNK_ID` reads as an `<unk>`.
        n_p = sum(1 for t in ids if t < geom.vocab_size and t == UNK_ID)
        n_t = sum(1 for t in target if t == UNK_ID)
        n_m = sum(1 for toks in premises for t in toks if t == UNK_ID)
        if refuse_unk and (n_p or n_t or n_m):
            stats.n_unk_refused += 1
            _note(stats, name, f"<unk> in the emitted arrays (proof {n_p}, target {n_t}, "
                               f"premise {n_m}); a proof carrying a character the tokenizer cannot "
                               "represent is not recoverable from its own encoding")
            continue

        if not deps:
            stats.n_no_deps += 1
        if uses_bank:
            stats.n_recovered_via_bank += 1
        stats.n_emitted += 1
        # The span counters describe EMITTED examples only — every drop path has continued by
        # here, so `spans_present_frac`'s denominator is the corpus a run actually reads.
        stats.n_with_spans += bool(lspans.pairs)
        stats.n_spans_total += lspans.n
        stats.n_spans_exact += lspans.n_exact
        stats.n_span_boundary_in_occurrence += lspans.n_boundary_in_occurrence
        stats.n_span_map_error += lspans.n_map_error
        # `library` IS NOT A FIELD OF A BLOCK. `iter_blocks` yields the per-declaration dicts out of
        # `record["decls"]`, and `library` is a RECORD-level key, so `decl.get("library")` is None
        # for every block ever built and this line read `"mathlib"` for all of them -- silently, and
        # in exactly the row written to make a source's absence loud (`[S25]`: *a corpus_v3 source
        # whose extraction lacked spans ships zero-span rows, counted, never silent*). It was
        # invisible on corpus_v2, where the default was also the answer. Found 2026-08-18 by a
        # diagnostic that attributed all 254,894 emitted declarations of a 67-source probe to
        # mathlib. The block's only source signal is its FILE, and `owning_source` is what maps one.
        lib = source_of(str(decl.get("file") or "")) if source_of else "mathlib"
        per = stats.spans_by_source.setdefault(lib, [0, 0])
        per[0] += bool(lspans.pairs)
        per[1] += 1
        if own_names is not None:
            table = own_names.get(lib)
            if table is not None:
                cov = stats.own_name_by_source.setdefault(lib, [0, 0])
                cov[0] += name in table
                cov[1] += 1
        # Pointer coverage over THIS row's gold slots. A label >= vocab_size is a pointer and
        # decodes to `dep index = t - vocab_size` (`manifest.extra.labels = "dep_indexed_v1"`);
        # anything else is an ordinary token. Same definition `example_quality.py` reads off the
        # emitted arrays, so the build's number and the audit's number are comparable by
        # construction rather than by care.
        # On a target-pointer shard (corpus_v5c, ruling 2) depth 1 includes the constants only the
        # STATEMENT names, and those slots are pointed in the TARGET. Counting the proof alone read
        # 0.4375 on mini_C, where the union reads 0.0020. The union is also exact on every older
        # shard, whose target carries no pointer; the proof-only count is kept beside it.
        pointed, pointed_proof = pointed_slots(ids, target, geom.vocab_size)
        stats.n_solvable += bool(deps)
        stats.n_gold_slots += len(deps)
        stats.n_unpointed_gold_slots += sum(1 for i in range(len(deps)) if i not in pointed)
        stats.n_unpointed_gold_slots_proof_only += sum(1 for i in range(len(deps))
                                                       if i not in pointed_proof)
        stats.n_unk_in_proof += n_p
        stats.n_unk_in_target += n_t
        stats.n_unk_in_premise += n_m
        stats.n_unk_rows += bool(n_p or n_t or n_m)
        # `_decl_ord` is stamped by `iter_blocks(..., with_ord=True)` and is the block's index
        # among ALL declarations of `records.jsonl`. Read off the block rather than taken as a
        # parameter, so this function's signature does not move and every synthetic caller that
        # hands it a list of dicts keeps working and simply emits no provenance.
        _ord = decl.get("_decl_ord")
        prov = () if _ord is None else (int(_ord) >> 16, int(_ord) & 0xFFFF)
        yield Example(decl=name, target=target, proof=ids, premises=premises, deps=deps,
                      spans=lspans.pairs, prov=prov)


def pointed_slots(proof: Sequence[int], target: Sequence[int],
                  vocab_size: int) -> tuple[set[int], set[int]]:
    """`(pointed, pointed_by_the_proof)`: the dep indices a row's labels point at.

    A label `>= vocab_size` is a pointer to dep index `label - vocab_size`. On a target-pointer
    shard (corpus_v5c, ruling 2) the TARGET carries pointers too, and a slot only the statement names
    is pointed there. The first set is the union, which equals the proof's own set on every shard
    whose target carries no pointer."""
    by_proof = {t - vocab_size for t in proof if t >= vocab_size}
    return by_proof | {t - vocab_size for t in target if t >= vocab_size}, by_proof


def _note(stats: BuildStats, name: str, why: str) -> None:
    if len(stats.drop_examples) < 20:
        stats.drop_examples.append({"decl": name, "why": why[:200]})


def sufficiency_violations(reader: Any, deps_by_name: Mapping[str, Sequence[str]], *,
                           deps_by_key: Mapping[tuple[str, str], Sequence[str]] | None = None,
                           key_of_ord: Mapping[int, tuple[str, str]] | None = None) -> list[str]:
    """Re-read the SHARD and check every gold dependency is present as a slot.

    Not a re-statement of what the builder did: the builder holds the dep list in memory and the
    shard holds token arrays, and this reads the second. §3's sufficiency guarantee is the one
    promise the task makes, so it is verified against the artifact a trainer will actually open.

    `deps_by_key` + `key_of_ord` (corpus_v5c, `--deps-by-module`): a row is joined to its OWN
    record through its `decl_ord` (the shard's `prov`), because a name is not a key on this corpus.
    """
    bad = []
    for i in range(len(reader)):
        ex = reader.example(i)
        if deps_by_key is not None and key_of_ord is not None:
            key = key_of_ord.get(ex.get("decl_ord"))
            if key is None:
                bad.append(f"{ex['decl']}: no (module, name) key for decl_ord {ex.get('decl_ord')}")
                continue
            want = len(deps_by_key.get(key, ()))
        else:
            want = len(deps_by_name.get(ex["decl"], ()))
        if len(ex["premises"]) != want:
            bad.append(f"{ex['decl']}: {len(ex['premises'])} slots for {want} gold deps")
    return bad


def build_manifest(*, tokenizer_id: str, mathlib_rev: str, repl_commit: str, geom: ShardGeometry,
                   split: str, seed: int, build_config: Mapping[str, Any],
                   sources: Sequence[tuple[str, str]] | None = None,
                   ambient_version: int = AMBIENT_VERSION,
                   repl_binary_sha256: str | None = None) -> Manifest:
    """The shard's identity. `sources` is the ordered `(name, revision)` list it was built from.

    OMITTING IT, OR PASSING EXACTLY `[("mathlib", mathlib_rev)]`, HASHES WHAT THE SINGLE-LIBRARY
    FORM HASHED — `scmd/common/ids.py` drops the key entirely in that case, so `6776fcb5c8fd4521`
    and `9831f3a0501bc66a` do not move and every report keyed to them stays valid. A second source
    makes the key appear and the id change, which is correct and unavoidable: a corpus drawn from a
    different set of libraries is a different task, the same reasoning that puts `ambient_version`
    in here.

    The list also lands in `extra` so the shard states its own provenance rather than requiring the
    reader to re-derive it from a config that may since have moved.

    `ambient_version` defaults to the frozen constant — the corpus_v1/v2 path, byte-identical.
    A widened premise boundary passes `ambient_version_of(prefixes)` = 2: the constant itself can
    never move, because `AMBIENT_V1` is built from it and its digest is baked into every S15 and R4
    artifact.
    """
    from scmd.common.schemas import SHARD_SCHEMA

    cid = _corpus_id(mathlib_rev=mathlib_rev, repl_commit=repl_commit,
                     ambient_version=ambient_version, tokenizer_id_=tokenizer_id,
                     build_config=dict(build_config), sources=sources,
                     repl_binary_sha256=repl_binary_sha256)
    extra = dict(build_config)
    if sources is not None and list(sources) != [("mathlib", mathlib_rev)]:
        extra["sources"] = [[str(n), str(r)] for n, r in sources]
    if repl_binary_sha256:
        # states its own provenance, like `sources`; absent on every pre-v5 shard (WR-128)
        extra["repl_binary_sha256"] = str(repl_binary_sha256).lower()
    return Manifest(schema=SHARD_SCHEMA, corpus_id=cid, tokenizer_id=tokenizer_id, geometry=geom,
                    n_examples=0, split=split, seed=seed, extra=extra)


def corpus_input_shas(*, records: str | Path, deps: str | Path,
                      hyp_bank: str | Path | None = None) -> dict[str, str]:
    """The `$data_root` artifacts whose BYTES decide what the shard arrays contain.

    ONE definition, consumed at build time by `scmd.data.cli.cmd_build` and at run start by
    `scmd.train.run.shard_identity`. Two spellings of this set is the WR-21 failure in a new place,
    and its failure mode here is a guard that checks a subset of what the builder used.

    Named keys rather than one digest over the set (`scmd.common.ids.sha256_files`), deliberately:
    when a manifest stops matching, the operator needs to be told WHICH input moved, and a single
    collapsed hash makes that a bisection. `sha256_file` streams, which matters — `records.jsonl`
    is ~700 MB.

    The bank is the only conditional member, because its absence is a real buildable world
    (GAP-M2-001's pre-join corpus). `records.jsonl` and `deps.jsonl` are mandatory: `cmd_build`
    exits without either.
    """
    from scmd.common.ids import sha256_file

    out = {"records_sha": sha256_file(records), "deps_sha": sha256_file(deps)}
    if hyp_bank is not None and Path(hyp_bank).is_file():
        out["hyp_bank_sha"] = sha256_file(hyp_bank)
    return out


def build_config_of(geom: ShardGeometry, *, premise_style: str = SOURCE,
                    hyp_bank_sha: str = "", deps_sha: str = "",
                    records_sha: str = "",
                    sig_channel: Mapping[str, Any] | None = None,
                    require_deps_record: bool = False,
                    only_names_sha: str = "",
                    pointer_rules: str = "v1",
                    resolved_refs_sha: str = "",
                    ambient_sha: str = "",
                    target_pointers: bool = False,
                    deps_by_module: bool = False,
                    refuse_unrecorded_tactic_args: bool = False) -> dict[str, Any]:
    """Everything that can change a single example, folded into `corpus_id`.

    `premise_style` is in here because S6 chose between three renderings and the choice changes
    every premise slot in every example; a corpus built one way is not the corpus built the other.
    `hyp_bank_sha` (GAP-M2-001) is in here for the same reason, and only when a bank was joined:
    the bank decides which blocks exist and what ~9k slots say, so two builds against different
    bank bytes are different corpora — while a build with no bank keeps the S6 config
    byte-identical, which is what keeps `corpus_id 6776fcb5c8fd4521` re-derivable.

    `deps_sha` AND `records_sha` CLOSE THE HOLE THE DOCSTRING'S FIRST SENTENCE ALREADY CLAIMED WAS
    CLOSED. `deps.jsonl` decides the gold label set of every example and, with `records.jsonl`, the
    premise universe; `records.jsonl` additionally supplies every slot's TEXT, every target
    statement and the position filter. Neither was folded, so two shards built from different
    corpora shared one `corpus_id` — and `corpus_id` is what `ProvenanceDrift`, `require_same_config`
    and §9's "the two arms saw the same data" all reduce to. Folding `deps` and not `records` would
    give an id that moves when the gold set moves but not when the statements do, which is a worse
    invariant than either extreme, so both go in.

    FOLDED ONLY WHEN NON-EMPTY, mirroring `hyp_bank_sha`, and that is measured rather than
    stylistic: `sha256_obj` hashes canonical JSON, so an absent key and an empty one are different
    digests. An UNCONDITIONAL fold moves corpus_v1's published id off `6776fcb5c8fd4521` even with
    empty values, breaking the re-derivability contract this docstring states and
    `tests/unit/test_data_corpus_identity.py` now checks. `cmd_build` always passes them, so every
    future build is honest while both published ids stay re-derivable from their frozen configs.
    """
    cfg: dict[str, Any] = {"lp": geom.lp, "lt": geom.lt, "ly": geom.ly, "k_max": geom.k_max,
                           "premise_style": premise_style,
                           # The label RULE is identity: v2 points occurrences v1 left spelled.
                           # v1 keeps the literal every published config carries.
                           "labels": "dep_indexed_v1" if pointer_rules == "v1"
                           else f"dep_indexed_{pointer_rules}"}
    if hyp_bank_sha:
        cfg["hyp_bank_sha"] = hyp_bank_sha
    if deps_sha:
        cfg["deps_sha"] = deps_sha
    if records_sha:
        cfg["records_sha"] = records_sha
    if sig_channel:
        # S30: the signature channel changes every gold slot's text, so it is corpus identity —
        # family, artifact sha and caps all fold. Absent -> byte-identical config, so every
        # published corpus_id stays re-derivable (the hyp_bank_sha rule, third use).
        cfg["sig_channel"] = dict(sig_channel)
    # corpus_v5c (2026-09-25). Both decide which rows exist, so both are identity — and both are
    # folded only when on, so every published id stays re-derivable (the hyp_bank_sha rule again).
    if require_deps_record:
        cfg["require_deps_record"] = True
    if only_names_sha:
        cfg["only_names_sha"] = only_names_sha
    if resolved_refs_sha:
        # v3's labels are a function of the elaborator's references, so their bytes are identity.
        cfg["resolved_refs_sha"] = resolved_refs_sha
    if ambient_sha:
        # corpus_v5c: the declared ambient list decides which constants are BASE slots at all.
        cfg["ambient_sha"] = ambient_sha
    if refuse_unrecorded_tactic_args:
        # corpus_v5c, ruling 2026-09-28: decides which rows exist, so it is identity.
        cfg["refuse_unrecorded_tactic_args"] = True
    if deps_by_module:
        # corpus_v5c: a row's BASE is its OWN declaration's deps record, keyed (module, name),
        # not whichever same-named declaration was read last. It moves exactly the rows whose
        # name another environment also declares, so it is identity, folded only when on.
        cfg["deps_by_module"] = True
    if target_pointers:
        # corpus_v5c ruling 2: the TARGET carries pointers too — a different label scheme.
        cfg["labels"] = cfg["labels"] + "t"
    return cfg


#: THE CORPORA THAT SHIPPED, AND THE EXACT INPUT VECTORS THAT PRODUCE THEIR PUBLISHED IDS.
#:
#: Frozen literals, not calls to `build_config_of` — that function describes what THIS checkout
#: builds and these describe what was built, which is the `SPEC_* / CORPUS_V2_*` supersession shape
#: from `scmd.train.loop`. Today's builder can produce neither and must not be able to: corpus_v1
#: predates the S8b `Lp` 64 -> 80 re-pin, and both predate the input digests.
#:
#: `tests/unit/test_data_corpus_identity.py` hashes each through `scmd.common.ids.corpus_id` and
#: asserts the published 16-char id. That is the FIRST check anywhere that either id re-derives —
#: `build_config_of`'s docstring has asserted it since `27d5534` and nothing verified it, so the
#: claim was one edit away from being false at any time. It also pins the tokenizer artifact: the
#: ids only re-derive while `scmd/tok/artifacts/ms16k/tokenizer.json` holds the bytes they were
#: built with.
#:
#: corpus_v2's `hyp_bank_sha` appears in NO other committed file — it lived only in
#: `$data_root/shards/corpus_v2/manifest.json` on node1, whose own sha256 (`097cc57878f72668…`) is
#: attested in `reports/S8b-M2-dataset.json`, so this transcription is itself checkable. Recording
#: it here is what makes `9831f3a0501bc66a` re-derivable from the repo at all.
LEGACY_CORPORA: Final[dict[str, dict[str, Any]]] = {
    "6776fcb5c8fd4521": {          # corpus_v1 — reports/S6-M2-dataset.json
        "mathlib_rev": "fabf563a7c95a166b8d7b6efca11c8b4dc9d911f",
        "repl_commit": "0cc6026",
        "ambient_version": 1,
        "tokenizer_key": "ms16k",
        "build_config": {"lp": 64, "lt": 128, "ly": 384, "k_max": 64,
                         "premise_style": "source", "labels": "dep_indexed_v1"},
    },
    "9831f3a0501bc66a": {          # corpus_v2 — reports/S8b-M2-dataset.json
        "mathlib_rev": "fabf563a7c95a166b8d7b6efca11c8b4dc9d911f",
        "repl_commit": "0cc6026",
        "ambient_version": 1,
        "tokenizer_key": "ms16k",
        "build_config": {
            "hyp_bank_sha":
                "46bef4750502a0693b6272c273917ef29a86b567a3f9157e29e89bc8ce695eba",
            "k_max": 64, "labels": "dep_indexed_v1", "lp": 80, "lt": 128, "ly": 384,
            "premise_style": "source"},
    },
    "4495a6dfe922184d": {          # corpus_v3 — reports/S21-M2-dataset.json
        # THE FIRST ENTRY WITH A `sources` LIST, AND THE FIRST AT AMBIENT VERSION 2. Both are
        # load-bearing: `scmd.common.ids.corpus_id` drops the `sources` key entirely for the
        # single-library form, which is what keeps the two ids above from moving, so a 79-source
        # corpus cannot be expressed without it. And `ambient_version` is what this table now
        # ANSWERS rather than merely records: the shard manifest does not carry it -- `build_manifest`
        # sets `extra = dict(build_config)` AFTER computing the id, so adding it there would move
        # every published id the next time a rebuild round-tripped `extra` back in. The registry is
        # the only place the fact can live without that risk, and `[S22].ambient_version_required`
        # reads it here (GAP-RUNS-018).
        #
        # The 79 `(name, revision)` pairs are transcribed from the frozen manifest rather than read
        # from `config/hosts/`, for the reason corpus_v2's `hyp_bank_sha` is transcribed: the host
        # file that held them (`node1-v3.toml`) retires in this same commit, and an id is not
        # re-derivable from a config that has since moved.
        "mathlib_rev": "fabf563a7c95a166b8d7b6efca11c8b4dc9d911f",
        "repl_commit": "0cc6026",
        "ambient_version": 2,
        "tokenizer_key": "ms16k",
        "build_config": {
            "deps_sha":
                "aaf410267bbc4359b187fbf28d7f3793a3678c0d0448b67328f80f14ab61a6b4",
            "hyp_bank_sha":
                "e60abba913eead162523ca070d8f29d504a24911319720abbd89b4b83097a514",
            "records_sha":
                "d3cacad4e51ada7ff945a98291add62f484d0ad2a9146124ef244c47c8f0194e",
            "k_max": 64, "labels": "dep_indexed_v1", "lp": 80, "lt": 128, "ly": 384,
            "premise_style": "source"},
        "sources": [
            ("mathlib", "fabf563a7c95a166b8d7b6efca11c8b4dc9d911f"),
            ("batteries", "fa08db58b30eb033edcdab331bba000827f9f785"),
            ("addcombi", "068c06bc90b223b40ef2ed08d7f4de935c3eee13"),
            ("algolean", "cb6b436fc40d115bdbce4ab61ab4d9fb0bb67dc7"),
            ("algoleantests", "cb6b436fc40d115bdbce4ab61ab4d9fb0bb67dc7"),
            ("apap", "de42126c793c405647d05717e8d83dd6f778d094"),
            ("arklib", "b223d1d100af53a4651ab7592548ca046898d8c8"),
            ("bet", "0f81366708692ffc7cd7072fd3ace7cc81bb3fb1"),
            ("brauergroup", "7d97ca8f89527ca33f9b50a4eabf903d44087876"),
            ("brownianmotion", "aa944a76c94e58cb626b458b040ee270e5c187c7"),
            ("carleson", "8e93bee110628f230e2b6e11611d231ede5981ab"),
            ("certifyingdatalog", "e3d78dc0dbcdcd9f8302e0daab42e7d585b24ccf"),
            ("coinductive", "d1aeffe87ec7bd4bd13ed92fdc00ef6c5d58f800"),
            ("compfiles", "2beb53ba04c1681de593178be415f38cbaa3ecbd"),
            ("comppoly", "0ec1f6e2d9dece6315787d8b2ae0e884779829f6"),
            ("cslib", "1dbda5335e3fc06c414b84ca885a35d4c6d4ab7c"),
            ("cslibtests", "1dbda5335e3fc06c414b84ca885a35d4c6d4ab7c"),
            ("curve25519dalek", "f6c7fabd1e9ca3942ac5f91e841386799678274d"),
            ("dashboard", "2beb53ba04c1681de593178be415f38cbaa3ecbd"),
            ("existentialrules", "9a41aa9c77b8718ca5e93561e43f4a6a5a10e629"),
            ("ffi", "4bba755c0db64867c61e9a59f70dbe8fb8096ff9"),
            ("flt", "da43bbecb5dafc86686181188c69b16ef47895b5"),
            ("fltregular", "40befa0e660c6f132fade4836db9e6fd60a7b948"),
            ("flttest", "da43bbecb5dafc86686181188c69b16ef47895b5"),
            ("foam", "8eff0f142df51512fe99af129f606fcb9850c576"),
            ("foundation", "b47cf447255addf88a5d72781d0d29641948eb6e"),
            ("game", "70d0800aa829e96d31fdfe13183cdd7d480bda87"),
            ("hardernarasimhan", "20220e90b72c81d0c9008a96bf6735526cb2eaff"),
            ("hashsig", "4bba755c0db64867c61e9a59f70dbe8fb8096ff9"),
            ("heaplang", "d1aeffe87ec7bd4bd13ed92fdc00ef6c5d58f800"),
            ("huffman", "82acb4cfbe7deffbba3c110b188286a527429b63"),
            ("infinitycosmos", "7e43f1d9dad3c648c8e02ef46955426822ac706a"),
            ("interest", "84ebdc5b9e42acfce73da6e405824c2f2844e8a0"),
            ("interop", "4bba755c0db64867c61e9a59f70dbe8fb8096ff9"),
            ("itree", "d1aeffe87ec7bd4bd13ed92fdc00ef6c5d58f800"),
            ("kolmogorovmathlib", "005ac4c81eefe09642ef561057199d489cd79485"),
            ("latticecrypto", "4bba755c0db64867c61e9a59f70dbe8fb8096ff9"),
            ("latticecryptotest", "4bba755c0db64867c61e9a59f70dbe8fb8096ff9"),
            ("lean4lean", "ef849dfbd94ab5a6f3ad2793a57b8a1cbe19d923"),
            ("leanbridge", "4dffaca404780f5ec439bda834fbc90a891174c2"),
            ("leancert", "f98ba95631f7033f7e7b44852b8f02e060e42a8c"),
            ("leanmachinelearning", "3709462a297cccf9b732deba1381ccc08c6d5049"),
            ("leanmlir", "f02d3821786dd91d0ae7d37c0a936f18d05ca07f"),
            ("legendreqf", "f09d4e46276548caf9803f35f3c29f96538795ae"),
            ("lentil", "bc3bc567928c4a4d0158496b7c18412f10b3304f"),
            ("linglib", "20b1b0bdfd27268834d56d3cddcd1b5e3c7123a6"),
            ("lmltutorial", "3709462a297cccf9b732deba1381ccc08c6d5049"),
            ("manual", "60ca5644fab86671d94a16814c101d1dce463766"),
            ("mathfin", "0445ae8d6fa1d2dbb05c7274ae5f4a9fb2cfb12d"),
            ("meanfourier", "fa2462d8224fa9ce2f06454fe110dbcf42a6a8c2"),
            ("miscyd", "bb291f0cf0b2ebeb6dae6d36ea05b7ea37eb4f42"),
            ("noperthedron", "a79fcde17945ca804890b2ce41765a953661cf2d"),
            ("palamedes", "c2012b84fc4ad8ee03e3528838175b959fcc9cf8"),
            ("pfr", "01c9b666945eaf73b3f7d8b20ffe003f8640e630"),
            ("physlib", "1706ae68b63996f1d97717e672e50c9e3933d933"),
            ("physlibalpha", "1706ae68b63996f1d97717e672e50c9e3933d933"),
            ("plfl", "42b07f45b5c1d67d847c51b08597c9e33668196a"),
            ("polyfun", "f1a4c4c2e8bbd3308cecc869a20f6ddefaff4e38"),
            ("possiblyinfinitetrees", "048bd29d6bbd2638ae9d7ec4bc1755ee5d731412"),
            ("primecert", "60ed608e5c712450412e12f6a3edccd3626c3dcf"),
            ("primecerttest", "60ed608e5c712450412e12f6a3edccd3626c3dcf"),
            ("primenumbertheoremand", "6739793850d3eaa031e3543ed72d7f026f8080f5"),
            ("problems", "fd5207106c8c13c40cd4eeb0acb169c2c4e58aeb"),
            ("quantumalg", "7e80846034b9e76fdeded711775a513a7d5ba917"),
            ("quantuminfo", "1706ae68b63996f1d97717e672e50c9e3933d933"),
            ("redhill", "92fb0dd04f14188b48ba11f643e257cd85ad1a61"),
            ("regex", "8bdbc8e588330e65c5c0998b90035983270ba887"),
            ("sphereeversion", "b6615d7e4902a61dad8aa68b423f861b24e4f00d"),
            ("spherepacking", "154909fd8954556e5fd9478b0ac6719629c50790"),
            ("ssg", "2beb53ba04c1681de593178be415f38cbaa3ecbd"),
            ("tomathlib", "4bba755c0db64867c61e9a59f70dbe8fb8096ff9"),
            ("toric", "4ceb61bf094ce0346479cc10d27f8bc96f7000ae"),
            ("tutorial", "60ca5644fab86671d94a16814c101d1dce463766"),
            ("utils", "f6c7fabd1e9ca3942ac5f91e841386799678274d"),
            ("validator", "e6fa13139aa9e521e9039f56fe617d2ba8d84fb6"),
            ("vcviotest", "4bba755c0db64867c61e9a59f70dbe8fb8096ff9"),
            ("vcviowidgets", "4bba755c0db64867c61e9a59f70dbe8fb8096ff9"),
            ("vd", "37899d0489fa57b66b62ae0af9d260972e02ccce"),
            ("zflean", "72fffa84ebb48aa876fcd0b3338491a313fc7387"),
        ],
    },
}


def ambient_version_of_corpus(published_id: str) -> int | None:
    """The ambient theory a PUBLISHED corpus was built against, or `None` if the id is unknown.

    THE SHARD MANIFEST CANNOT ANSWER THIS AND MUST NOT BE TAUGHT TO. `ambient_version` is an
    argument to `scmd.common.ids.corpus_id`, not a member of `build_config`, and `build_manifest`
    sets `extra = dict(build_config)` AFTER computing the id -- so a key added to `extra` would be
    read back as part of `build_config` by any rebuild that round-tripped it, moving all three
    published ids and invalidating every report keyed to them. `LEGACY_CORPORA` is therefore the
    only place the fact can live, and it is a good one: the id already COMMITS to the ambient
    version (a corpus built at a different `A` has a different id, by construction), so the table
    is reading out something the digest already guarantees rather than asserting it separately.

    `None` rather than a default: an unregistered shard is a scratch build, and the caller decides
    whether that is allowed. `[S22]`'s preflight refuses it; a dev run does not care.
    """
    entry = LEGACY_CORPORA.get(published_id[:16])
    return int(entry["ambient_version"]) if entry else None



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
