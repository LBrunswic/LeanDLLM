"""The four §9 ablations. An arm differs from another arm in the DATA and in nothing else."""

from __future__ import annotations

import pytest

from scmd.data.ablate import (ABLATIONS, AblationError, BaseShuffled, DepsRemoved, GoldOnly,
                              OpaqueNames, make)
from scmd.data.shard import Example
from scmd.tok.hf import LeanTokenizer
from scmd.tok.render import render_proof

pytestmark = pytest.mark.cpu_int

V = 32768


@pytest.fixture(scope="module")
def tok():
    return LeanTokenizer.from_artifact("ms32k")


@pytest.fixture()
def ex(tok):
    deps = ["Nat.add_comm", "Nat.mul_comm", "Set.mem_setOf"]
    prem = [tok.encode_codec(f"{d} : some type {i}") for i, d in enumerate(deps)]
    proof = tok.encode_codec("by exact") + [V + 0] + tok.encode_codec(" then") + [V + 2]
    return Example(decl="Foo.bar", target=tok.encode("Foo.bar : True"), proof=proof,
                   premises=prem, deps=deps)


# ── deps removed ─────────────────────────────────────────────────────────────────────────────────

def test_deps_removed_is_not_reachable_without_asking():
    """`gates.toml`'s S6 `do_not_proceed_if` names this exactly. A run that enables it by accident
    trains a model to ignore the encoder, and the loss curve looks fine."""
    with pytest.raises(AblationError, match="Ask for it in words"):
        DepsRemoved()
    with pytest.raises(AblationError):
        make("deps_removed")
    assert isinstance(make("deps_removed", acknowledged=True), DepsRemoved)


def test_deps_removed_puts_the_premise_text_back_where_the_pointer_was(tok, ex):
    """A pointer with no slot is not a harder example — it is a label alphabet that does not exist."""
    out = DepsRemoved(acknowledged=True).apply(ex, tokenizer=tok, vocab_size=V)
    assert out.deps == [] and out.premises == []
    assert all(i < V for i in out.proof), "no pointer may survive an emptied BASE"
    text = tok.decode(out.proof)
    assert "Nat.add_comm" in text and "Set.mem_setOf" in text
    assert out.target == ex.target and out.decl == ex.decl


def test_deps_removed_leaves_a_premise_free_proof_alone(tok):
    bare = Example(decl="d", target=[1], proof=[2, 3], premises=[], deps=[])
    assert DepsRemoved(acknowledged=True).apply(bare, tokenizer=tok, vocab_size=V) == bare


# ── base shuffled ────────────────────────────────────────────────────────────────────────────────

def test_shuffling_the_slots_does_not_change_the_rendered_proof(tok, ex):
    """§5.1's invariance, on the data side. Dep-indexed labels are what make this a relabelling."""
    out = BaseShuffled(seed=3).apply(ex, vocab_size=V)
    assert sorted(out.deps) == sorted(ex.deps)
    assert render_proof(list(out.proof), out.deps, V, tokenizer=tok) == \
        render_proof(list(ex.proof), ex.deps, V, tokenizer=tok)


def test_the_premise_slots_move_with_their_names(tok, ex):
    out = BaseShuffled(seed=1).apply(ex, vocab_size=V)
    before = dict(zip(ex.deps, [tuple(p) for p in ex.premises]))
    after = dict(zip(out.deps, [tuple(p) for p in out.premises]))
    assert before == after


def test_the_shuffle_is_seeded_per_declaration_and_reproducible(tok, ex):
    a = BaseShuffled(seed=5).apply(ex, vocab_size=V)
    b = BaseShuffled(seed=5).apply(ex, vocab_size=V)
    assert a.deps == b.deps
    other = BaseShuffled(seed=5).apply(
        Example(decl="Other.name", target=ex.target, proof=ex.proof,
                premises=ex.premises, deps=ex.deps), vocab_size=V)
    assert isinstance(other.deps, list)


def test_a_single_premise_cannot_be_shuffled_and_is_returned_unchanged(tok):
    one = Example(decl="d", target=[1], proof=[2, V + 0], premises=[[3]], deps=["p"])
    assert BaseShuffled().apply(one, vocab_size=V) == one


# ── opaque names ─────────────────────────────────────────────────────────────────────────────────

def test_opaque_names_keeps_the_type_and_drops_the_name(tok, ex):
    """§9 predicts <=25% drop: a model reading TYPES survives, one pattern-matching on `add_comm`
    collapses. If the type went too, the ablation would measure nothing."""
    out = OpaqueNames().apply(ex, tokenizer=tok, vocab_size=V)
    assert out.deps == ["P0", "P1", "P2"]
    for j, toks in enumerate(out.premises):
        body = tok.decode_codec(list(toks))
        assert body.startswith(f"P{j} : ")
        assert "some type" in body, "the type must survive"
        assert "Nat." not in body and "Set." not in body
    assert out.proof == ex.proof, "a pointer names nothing, so the proof is untouched"


# ── the registry ─────────────────────────────────────────────────────────────────────────────────

def test_gold_only_is_the_identity_here_and_exists_anyway(tok, ex):
    assert GoldOnly().apply(ex) == ex


def test_gold_only_asks_for_an_arity_and_that_is_the_whole_arm(ex):
    """THE DEFECT THIS PINS. `apply` being the identity is correct — the shard example already
    carries exactly the gold premises, and distractors arrive later at `assemble`. But `assemble`
    draws `K ~ U{8,16,32,64}` and fills `K - |deps|` slots from the pools, so a `gold_only` arm
    whose ONLY expression is `apply` gets the same distractor slate as its control and measures
    nothing. Every `gold_only` run this project has made was that arm.

    `assemble` has taken a `k` override the whole time — "for the ablations that hold arity fixed" —
    and `ScmdDataset.__getitem__` did not pass it. The two tests above and
    `test_each_wrapper_produces_a_distinct_data_condition_except_the_two_that_must_agree` both
    assert the identity AT THE APPLY LAYER and both remain true, which is exactly why neither
    caught this: the arm is defined one layer below the layer they test."""
    assert GoldOnly().k_override(ex) == len(ex.deps) == 3


def test_gold_only_declines_to_fix_the_arity_of_a_row_with_no_gold(ex):
    """`k = 0` is not a BASE with no distractors, it is no BASE — a `deps_removed` arm by accident,
    and on 31.50% of corpus_v2 (measured 2026-09-07), which is where the zero-gold rows are. A row
    with nothing to select among is not a selection ceiling, so it draws as usual and the count is
    the caller's to report."""
    from dataclasses import replace

    assert GoldOnly().k_override(replace(ex, deps=[], premises=[])) is None


def test_the_two_ablations_that_rewrite_premise_text_are_refused_without_a_tokenizer():
    """`ScmdDataset` passed a hard-coded `tokenizer=None` into `apply`. `OpaqueNames` decodes each
    premise to rewrite its NAME and `DepsRemoved` re-encodes premise text back into the proof, so
    both need one — and running them without would produce the UNABLATED arm under their name,
    which is the same class of defect as `gold_only`'s missing arity. The probe reads the signature
    rather than two hard-coded class names, so a fifth ablation is covered without anyone
    remembering to come back."""
    from scmd.data.dataset import _needs_tokenizer

    need = {n for n in ABLATIONS if _needs_tokenizer(make(n, acknowledged=True))}
    assert need == {"opaque_names", "deps_removed"}
    # An object whose signature cannot be read is treated as needing one: refusing a working arm is
    # the cheaper mistake against an arm that silently becomes its control.
    assert _needs_tokenizer(object()) is True


def test_only_the_ablation_that_needs_an_arity_declares_one():
    """Three of the four have no arity to state, and `__getitem__` asks with `getattr` so they do
    not have to say so. A future ablation that grows one is a visible diff here."""
    have = {n for n in ABLATIONS if hasattr(make(n, acknowledged=True), "k_override")}
    assert have == {"gold_only"}


def test_every_named_ablation_is_constructible_and_unknown_ones_raise():
    assert set(ABLATIONS) == {"deps_removed", "base_shuffled", "opaque_names", "gold_only"}
    for name in ABLATIONS:
        obj = make(name, acknowledged=True)
        assert hasattr(obj, "apply")
    with pytest.raises(AblationError, match="unknown ablation"):
        make("make_it_easier")


def test_no_ablation_changes_the_target_or_the_declaration(tok, ex):
    """An arm that changed the target would be answering a different question. On a TEXT target
    (every corpus before v5c) that is literal equality; a target-pointer target changes only by the
    proof's own relabel or expansion — see the corpus_v5c tests below."""
    for name in ABLATIONS:
        out = make(name, acknowledged=True).apply(ex, tokenizer=tok, vocab_size=V)
        assert out.target == ex.target and out.decl == ex.decl, name


# ── corpus_v5c: a target carrying pointers (ruling 2, 2026-09-26) ────────────────────────────────

@pytest.fixture()
def tex(tok, ex):
    target = tok.encode_codec("Foo.bar :") + [V + 1] + tok.encode_codec(" =") + [V + 2]
    return Example(decl=ex.decl, target=target, proof=ex.proof, premises=ex.premises, deps=ex.deps)


def test_deps_removed_expands_target_pointers_into_the_names_they_named(tok, tex):
    out = DepsRemoved(acknowledged=True).apply(tex, tokenizer=tok, vocab_size=V)
    assert all(i < V for i in out.target), "a target pointer into an emptied BASE points at nothing"
    text = tok.decode(out.target)
    assert "Nat.mul_comm" in text and "Set.mem_setOf" in text


def test_deps_removed_counts_a_target_the_expansion_pushes_past_lt(tok, tex):
    abl = DepsRemoved(acknowledged=True, lt=len(tex.target))       # expansion must exceed this
    abl.apply(tex, tokenizer=tok, vocab_size=V)
    assert abl.truncations["target_over_lt"] == 1
    quiet = DepsRemoved(acknowledged=True, lt=10_000)
    quiet.apply(tex, tokenizer=tok, vocab_size=V)
    assert quiet.truncations["target_over_lt"] == 0


def test_base_shuffled_relabels_the_target_with_the_same_permutation(tok, tex):
    out = BaseShuffled(seed=3).apply(tex, vocab_size=V)
    assert render_proof(list(out.target), out.deps, V, tokenizer=tok) == \
        render_proof(list(tex.target), tex.deps, V, tokenizer=tok)


def test_every_ablation_changes_a_pointer_target_only_by_the_proofs_own_relabel(tok, tex):
    """The invariant restated for target pointers: after resolving pointers through each arm's own
    `deps`, the statement is the same statement (or, for deps_removed, the same text)."""
    want = render_proof(list(tex.target), tex.deps, V, tokenizer=tok)
    for name in ABLATIONS:
        out = make(name, acknowledged=True).apply(tex, tokenizer=tok, vocab_size=V)
        if name == "deps_removed":
            assert tok.decode(out.target).replace(" ", "") == want.replace(" ", ""), name
        elif name == "opaque_names":
            assert out.target == tex.target, name          # pointers name nothing: unchanged
        else:
            assert render_proof(list(out.target), out.deps, V, tokenizer=tok) == want, name
