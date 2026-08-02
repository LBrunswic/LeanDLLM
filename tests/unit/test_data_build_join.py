"""GAP-M2-001's join: `build_examples` consults the hypothesis bank before dropping a block.

S6 measured the hole — 34,978 of 196,929 parsed blocks dropped because at least one resolved dep
has no declaration record in S2's extraction — and S7b's `hypo-bank` pass rendered 9,263 of the
9,328 typeless premises as VERIFIED binder types. These tests pin the join between the two, and
the one recorded design decision it must not violate: a bank type is an already-rendered binder
type, so it is routed through `render_premise(style=HYP)` and NEVER through `SOURCE`, whose
`_from_source` deletes the leading token (`∀ (a b : ℕ), …` -> `(a b : ℕ), …`).

Everything here runs on a fake tokenizer, deliberately: the properties are about WHICH text
reaches a slot and WHICH blocks are emitted, and both are decided before any real tokenisation.
"""

from __future__ import annotations

import pytest

from scmd.data.build import BuildStats, build_config_of, build_examples
from scmd.data.premise import HYP, SEP, SOURCE, premise_rest, render_premise
from scmd.data.shard import ShardGeometry
from scmd.tok.align import encode_continuation


class FakeTok:
    """Character codes. Enough for `encode` and the `_Encoder` half `gold_labels` uses, and it
    makes a slot's token list an exact record of the text that was rendered into it."""

    vocab_size = 16384

    def encode(self, text: str) -> list[int]:
        return [ord(c) % 512 for c in text]

    def encode_codec(self, codec_text: str) -> list[int]:
        return [ord(c) % 512 for c in codec_text]

    def encode_codec_with_offsets(self, codec_text: str):
        ids = self.encode_codec(codec_text)
        return ids, [(i, i + 1) for i in range(len(codec_text))]


#: The mangling shape: `_from_source` deletes up to the first whitespace or binder opener, so a
#: leading `∀` is exactly what a SOURCE-routed bank type would lose.
HYP_TYPE = "∀ (a b : Nat), a + b = b + a"

BLOCK = {"full_name": "Foo.bar", "proof_source": "by exact Foo.baz 1 2",
         "pp_type": "True", "stmt_source": "theorem bar : True"}


def _run(blocks, deps_by_name, types, hyp_types=None, stats=None):
    st = stats if stats is not None else BuildStats()
    out = list(build_examples(iter(blocks), deps_by_name=deps_by_name, types=types,
                              tokenizer=FakeTok(), geom=ShardGeometry(vocab_size=16384),
                              stats=st, hyp_types=hyp_types))
    return out, st


def test_without_a_bank_the_typeless_block_is_still_dropped():
    """The pre-join behaviour, pinned: no bank means the S6 corpus, byte for byte."""
    out, st = _run([dict(BLOCK)], {"Foo.bar": ["Foo.baz"]}, types={})
    assert out == [] and st.n_unrenderable_premise == 1
    assert st.n_recovered_via_bank == 0 and st.n_bank_premises == 0
    assert st.drop_examples[0]["why"].startswith("no type record for 'Foo.baz'")


def test_the_bank_recovers_the_block_and_the_slot_is_the_hyp_rendering():
    """The join itself, and the design decision inside it: the slot text is `name : <hyp_type>`
    (HYP), not the SOURCE rendering, whose `_from_source` would delete the leading `∀`."""
    out, st = _run([dict(BLOCK)], {"Foo.bar": ["Foo.baz"]}, types={},
                   hyp_types={"Foo.baz": HYP_TYPE})
    assert len(out) == 1 and st.n_unrenderable_premise == 0
    assert st.n_recovered_via_bank == 1 and st.n_bank_premises == 1

    want = render_premise("Foo.baz", HYP_TYPE, style=HYP)
    assert want == f"Foo.baz{SEP}{HYP_TYPE}"          # the ∀ survives
    # The shard holds the REST — the name is randomised per example and prepended at assembly
    # (S8b) — so what is stored is the rendering cut at the premise's own name.
    assert out[0].premises[0] == encode_continuation(
        FakeTok(), premise_rest("Foo.baz", HYP_TYPE, style=HYP))
    # And the road not taken really does mangle: SOURCE deletes the leading token.
    mangled = render_premise("Foo.baz", "", style=SOURCE, stmt_source=HYP_TYPE)
    assert "∀" not in mangled


def test_an_s2_record_keeps_precedence_over_the_bank():
    """`SOURCE` is the rendering the corpus was measured under; the bank fills the hole only."""
    types = {"Foo.baz": ("Nat -> Nat", "theorem baz (n : Nat) : n = n")}
    out, st = _run([dict(BLOCK)], {"Foo.bar": ["Foo.baz"]}, types=types,
                   hyp_types={"Foo.baz": HYP_TYPE})
    assert len(out) == 1
    assert st.n_bank_premises == 0 and st.n_recovered_via_bank == 0
    assert out[0].premises[0] == encode_continuation(FakeTok(), premise_rest(
        "Foo.baz", "Nat -> Nat", style=SOURCE, stmt_source="theorem baz (n : Nat) : n = n"))


def test_a_block_mixing_record_and_bank_premises_counts_as_recovered_once():
    block = dict(BLOCK, proof_source="by exact Foo.baz (Foo.qux 1)")
    types = {"Foo.qux": ("Nat -> Nat", "theorem qux (n : Nat) : n = n")}
    out, st = _run([block], {"Foo.bar": ["Foo.qux", "Foo.baz"]}, types=types,
                   hyp_types={"Foo.baz": HYP_TYPE})
    assert len(out) == 1 and len(out[0].premises) == 2
    assert st.n_recovered_via_bank == 1 and st.n_bank_premises == 1
    # Sufficiency: every gold dep is presented, whichever source rendered it.
    assert out[0].deps == ["Foo.qux", "Foo.baz"]


def test_a_dep_absent_from_both_sources_still_drops_the_block():
    """The bank narrows the drop reason; it must not abolish it. Emitting with a missing slot
    would make §3's sufficiency guarantee false, which `sufficiency_frac = 1.0` exists to catch."""
    out, st = _run([dict(BLOCK)], {"Foo.bar": ["Foo.baz", "Foo.gone"]}, types={},
                   hyp_types={"Foo.baz": HYP_TYPE})
    assert out == [] and st.n_unrenderable_premise == 1
    assert st.n_recovered_via_bank == 0


def test_a_bank_type_the_slot_renderer_refuses_drops_the_block_not_the_build():
    """`render_premise(style=HYP)` raises on `⋯` and `✝`. A verified bank should never carry one;
    if it does, the block is dropped and counted, and the generator keeps streaming."""
    good = dict(BLOCK, full_name="Foo.ok", proof_source="by exact Foo.baz 1 2")
    bad = dict(BLOCK, full_name="Foo.sad", proof_source="by exact Foo.elided")
    out, st = _run([bad, good], {"Foo.sad": ["Foo.elided"], "Foo.ok": ["Foo.baz"]}, types={},
                   hyp_types={"Foo.elided": "⟨1, ⋯⟩ = x", "Foo.baz": HYP_TYPE})
    assert [e.decl for e in out] == ["Foo.ok"]
    assert st.n_unrenderable_premise == 1 and st.n_recovered_via_bank == 1
    assert "bank type refused" in st.drop_examples[0]["why"]


def test_the_counters_reach_the_stats_dict():
    _, st = _run([dict(BLOCK)], {"Foo.bar": ["Foo.baz"]}, types={},
                 hyp_types={"Foo.baz": HYP_TYPE})
    d = st.as_dict()
    assert d["n_recovered_via_bank"] == 1 and d["n_bank_premises"] == 1


def test_the_bank_enters_the_corpus_id_and_its_absence_does_not():
    """A corpus joined against different bank bytes is a different corpus; a build with no bank
    keeps the committed S6 config byte-identical, so `corpus_id 6776fcb5c8fd4521` re-derives."""
    geom = ShardGeometry(vocab_size=16384)
    plain = build_config_of(geom)
    assert "hyp_bank_sha" not in plain
    banked = build_config_of(geom, hyp_bank_sha="ab" * 32)
    assert banked["hyp_bank_sha"] == "ab" * 32
    assert {k: v for k, v in banked.items() if k != "hyp_bank_sha"} == plain


def test_deps_over_k_max_are_rejected_before_the_bank_is_consulted():
    """The bank recovers renderability, never sufficiency: `|deps| > K` stays excluded."""
    deps = [f"Foo.d{i}" for i in range(65)]
    out, st = _run([dict(BLOCK)], {"Foo.bar": deps}, types={},
                   hyp_types={d: HYP_TYPE for d in deps})
    assert out == [] and st.n_over_kmax == 1 and st.n_recovered_via_bank == 0
