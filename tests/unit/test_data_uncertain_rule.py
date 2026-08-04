"""The don't-rewrite-an-uncertain-resolution rule, wired from the artifact to the shard.

Lean resolves an overload by ELABORATING the alternatives and keeping what typechecks, not by
ranking scopes (`E-open-ambiguity-is-resolved-by-elaboration`). So where M1 resolved a token
ambiguously and `usedConstants` settled nothing, the winner came from a coin flip and the
occurrence must be left as the source wrote it — text that already elaborated.

[S15] wired that into the ORACLE and not into the corpus builder, which inverts what
`[S15].oracle_uses_the_corpus_filter_configuration` asserts: an oracle applying a filter the corpus
does not makes `eval.gold_oracle_pass1` an UPPER bound on the corpus's own rate where the gate's
comment reasons it is a lower one. These tests pin the three links that were missing — the reader,
the counter, and the artifact-capability flag — plus the one spelling that would silently
over-demote by an order of magnitude.
"""

from __future__ import annotations

import json

from scmd.data.build import BuildStats, build_examples
from scmd.data.shard import ShardGeometry
from scmd.tok.align import dep_occurrences
from scmd.tok.corpus import deps_carry_uncertainty, load_uncertain

from tests.unit.test_data_build_join import FakeTok


def _deps_file(tmp_path, rows, name="deps.jsonl"):
    """One module's worth of `deps.jsonl`, in the shape `DepResolution.as_dict` emits."""
    p = tmp_path / name
    p.write_text(json.dumps({"module": "Mathlib.M", "decls": rows}) + "\n", encoding="utf-8")
    return p


# ── the reader ───────────────────────────────────────────────────────────────────────────────────

def test_the_uncertain_set_is_the_intersection_and_not_ambiguous_minus_confirmed(tmp_path):
    """THE LANDMINE. A row carries `ambiguous` and `unconfirmed`; there is NO `confirmed` key.

    `build_examples`' docstring said "`ambiguous` minus `confirmed`" for one edition. Implemented
    literally that subtracts an ABSENT key — the empty set — and hands the rule every ambiguous
    resolution instead of the unsettled ones. Here `A.x` is ambiguous AND unconfirmed (genuinely
    uncertain) while `A.y` is ambiguous but confirmed (the elaborator settled it, so the rewrite is
    safe and must still happen). The wrong spelling returns both; the right one returns `A.x`.
    """
    p = _deps_file(tmp_path, [{"full_name": "Foo.bar", "deps": ["A.x", "A.y"],
                               "ambiguous": ["A.x", "A.y"], "unconfirmed": ["A.x"]}])
    assert load_uncertain(p) == {"Foo.bar": ("A.x",)}


def test_a_dep_that_is_unconfirmed_but_unambiguous_is_not_uncertain(tmp_path):
    """Unconfirmed alone is the ordinary case — `usedConstants` confirms 84.4% of tactic-mode deps,
    so treating the rest as uncertain would demote most of the corpus. The rule is about a token
    that named TWO real constants, which is the `ambiguous` half."""
    p = _deps_file(tmp_path, [{"full_name": "Foo.bar", "deps": ["A.x"],
                               "ambiguous": [], "unconfirmed": ["A.x"]}])
    assert load_uncertain(p) == {}


def test_a_row_from_an_extraction_that_predates_the_field_yields_nothing(tmp_path):
    """`deps_v3` emits `n_ambiguous`/`n_unconfirmed` COUNTS and no name lists. The reader must not
    invent a set from a count, and must not raise on the older shape either."""
    p = _deps_file(tmp_path, [{"full_name": "Foo.bar", "deps": ["A.x"],
                               "n_ambiguous": 1, "n_unconfirmed": 1}])
    assert load_uncertain(p) == {}


# ── the artifact-capability flag ─────────────────────────────────────────────────────────────────

def test_an_artifact_that_cannot_express_uncertainty_is_distinguished_from_one_with_none(tmp_path):
    """The whole reason for a second function. Both artifacts make `load_uncertain` return `{}`,
    and only one of them means the build is shipping rewrites the oracle would have refused.

    Inferring it from the count is what made the gap invisible for a whole corpus: an empty dict
    read as "nothing was uncertain" is indistinguishable from "this pass could not tell".
    """
    old = _deps_file(tmp_path, [{"full_name": "Foo.bar", "deps": ["A.x"], "n_ambiguous": 0}],
                     name="old.jsonl")
    new = _deps_file(tmp_path, [{"full_name": "Foo.bar", "deps": ["A.x"],
                                 "ambiguous": [], "unconfirmed": []}], name="new.jsonl")
    assert load_uncertain(old) == load_uncertain(new) == {}
    assert deps_carry_uncertainty(old) is False
    assert deps_carry_uncertainty(new) is True


# ── the counter ──────────────────────────────────────────────────────────────────────────────────

def test_the_alignment_counts_only_what_the_uncertain_rule_demoted(tmp_path):
    """`non_term` mixes three causes and only one of them is uncertainty.

    `induction` heading a tactic is demoted by the POSITION guard, which runs first — so even
    though its dep is in the uncertain set, uncertainty did not decide it. A caller counting "what
    uncertainty cost" by filtering `non_term` on the dep name would collect this one too, and the
    corpus figure would be an over-count with no way to see it.
    """
    proof = "by induction n with\n  | zero => simp"
    al = dep_occurrences(proof, ("Finset.induction",), uncertain=["Finset.induction"])
    assert len(al.non_term) == 1, "the keyword-at-a-head guard fired"
    assert al.n_uncertain == 0, "and it was not the uncertain rule that fired"


def test_an_abbreviated_uncertain_occurrence_is_counted_and_a_fully_written_one_is_not():
    """Only the ABBREVIATED occurrence is demoted: a fully-written name is what it says, so
    rewriting it is the identity and cannot change the proof's meaning. The counter has to agree
    with that carve-out or it reports a cost the rule never paid."""
    short = dep_occurrences("by exact sub_right_inj h", ("ENNReal.sub_right_inj",),
                            uncertain=["ENNReal.sub_right_inj"])
    assert short.n_uncertain == 1 and short.occurrences == []

    full = dep_occurrences("by exact ENNReal.sub_right_inj h", ("ENNReal.sub_right_inj",),
                           uncertain=["ENNReal.sub_right_inj"])
    assert full.n_uncertain == 0 and len(full.occurrences) == 1


def test_the_build_reports_whether_the_rule_ran_and_how_often_it_fired():
    """A rule nobody can see run is a rule nobody notices is off — which is exactly how this one
    stayed unwired through a whole corpus build. `deps_carry_uncertain` is set by the caller from
    the artifact; the two counters come from the pass itself."""
    block = {"full_name": "Foo.bar", "proof_source": "by exact sub_right_inj h",
             "pp_type": "True", "stmt_source": "theorem bar : True"}
    st = BuildStats()
    out = list(build_examples(
        iter([block]), deps_by_name={"Foo.bar": ["ENNReal.sub_right_inj"]},
        types={"ENNReal.sub_right_inj": ("a = b", "theorem sub_right_inj : a = b")},
        tokenizer=FakeTok(), geom=ShardGeometry(vocab_size=16384), stats=st,
        uncertain_by_name={"Foo.bar": ("ENNReal.sub_right_inj",)}))
    assert len(out) == 1
    assert st.n_uncertain_decls == 1
    assert st.n_uncertain_left_as_written == 1


def test_without_the_uncertain_set_the_build_is_unchanged_and_says_so():
    """The pre-field configuration, pinned in both directions: the same block emits the same
    example, and the counters stay at zero rather than reporting a rule that did not run."""
    block = {"full_name": "Foo.bar", "proof_source": "by exact sub_right_inj h",
             "pp_type": "True", "stmt_source": "theorem bar : True"}
    kw = dict(deps_by_name={"Foo.bar": ["ENNReal.sub_right_inj"]},
              types={"ENNReal.sub_right_inj": ("a = b", "theorem sub_right_inj : a = b")},
              tokenizer=FakeTok(), geom=ShardGeometry(vocab_size=16384))
    off = BuildStats()
    a = list(build_examples(iter([block]), stats=off, **kw))
    on = BuildStats()
    b = list(build_examples(iter([block]), stats=on,
                            uncertain_by_name={"Foo.bar": ("ENNReal.sub_right_inj",)}, **kw))

    assert off.n_uncertain_decls == off.n_uncertain_left_as_written == 0
    assert off.deps_carry_uncertain is False
    # The rule changes the LABELS, which is the whole point: with it on, the occurrence keeps its
    # written text and loses its pointer.
    assert a[0].proof != b[0].proof
