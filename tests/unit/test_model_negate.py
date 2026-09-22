"""The negation algebra — that the arms which are SUPPOSED to be no-ops are, and the rest are not.

WHY THIS TEST IS THE POINT OF THE MODULE
────────────────────────────────────────
`scmd.model.negate` exists to run `khalil2025not`'s perturbation on this architecture, and the way
that goes wrong is silent: in a bias-free transformer, negating a whole attention sublayer is an
EXACT identity (q and k cancel inside `QKᵀ`; v and o cancel along the value path). An arm built
that way trains for a day and a half, recovers instantly, and reports "negation is harmless" —
which is true of the arithmetic and says nothing about the hypothesis.

So the contract under test is not "negation works". It is that **`algebra()`'s prediction and the
measured output delta agree on every catalogue arm**, in both directions. The algebra is a
statement about the arithmetic and holds at any tier in any precision; the delta is a forward pass.
Two independent routes to the same answer, which is what makes agreement evidence rather than one
expression compared to a rearrangement of itself.

The tier is `small` throughout: these are structural properties and they hold at any width, so
paying `pilot`'s 47M parameters to check a sign flip would buy nothing. The one thing measured here
that is NOT structural — how STRONG a non-identity arm is — is deliberately not asserted on, because
at random initialisation attention logits are near-uniform and a q-flip barely moves the output.
Ranking arms by strength is `tools/measure/negation_probe.py --from-run`'s job, against trained
weights.
"""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from scmd.model.negate import (  # noqa: E402
    CATALOGUE,
    apply_to_tensors_,
    equivalence_classes,
    signature,
    IDENTITY_TOL,
    NegationError,
    NegationSpec,
    Site,
    algebra,
    antichain,
    apply_,
    catalogue_for,
    output_delta,
    probe_batch,
    resolve,
)
from scmd.model.scmd import build  # noqa: E402

ATT0 = "encoder.layers.0.att"
FF0 = "encoder.layers.0.ff"


@pytest.fixture(scope="module")
def model():
    m = build("small")
    m.eval()
    return m


# ══ the two cancellation rules, stated as algebra and measured as a forward pass ══════════════════
@pytest.mark.parametrize("parts", [("q", "k"), ("v", "o"), ("q", "k", "v", "o")])
def test_cancelling_sets_are_exact_identities(model, parts):
    """`{q,k}`, `{v,o}` and their union move the logits by EXACTLY zero.

    `== 0.0`, not `< tol`: two sign flips in a product is bit-for-bit reversible in IEEE-754, so a
    tolerance here would hide the difference between "cancels" and "nearly cancels", which is the
    only interesting failure this test could have.
    """
    spec = NegationSpec(name="t", sites=tuple(Site(ATT0, p) for p in parts), expect="identity",
                        rationale="test")
    assert algebra(spec).exact_identity is True
    delta = output_delta(model, spec, seed=3)
    assert delta["rel_l2_all"] == 0.0
    assert delta["max_abs_all"] == 0.0


@pytest.mark.parametrize("parts", [("q",), ("k",), ("v",), ("o",), ("q", "v"), ("k", "v"),
                                   ("q", "k", "v")])
def test_uncancelled_sets_are_not_identities(model, parts):
    """A leftover part breaks the cancellation — `{q,k,v}` is not `{q,k}` plus a free v."""
    spec = NegationSpec(name="t", sites=tuple(Site(ATT0, p) for p in parts), expect="effective",
                        rationale="test")
    assert algebra(spec).exact_identity is False
    assert output_delta(model, spec, seed=3)["rel_l2_all"] > IDENTITY_TOL


def test_algebra_and_measurement_agree_on_every_catalogue_arm(model):
    """The whole catalogue, both directions. THE regression this module exists to prevent."""
    for name, spec in sorted(catalogue_for(model).items()):
        predicted = algebra(spec).exact_identity
        measured = output_delta(model, spec, seed=5)["rel_l2_all"] <= IDENTITY_TOL
        assert predicted == measured, (
            f"{name}: algebra says exact_identity={predicted} and the forward pass says "
            f"{measured}. One of the two is wrong and neither may be adjusted to match the other "
            "without saying which.")


def test_every_arm_declared_identity_measures_null(model):
    """`expect` is a pre-registration: an arm that predicted `identity` must come back null."""
    for name, spec in sorted(catalogue_for(model).items()):
        if spec.expect != "identity":
            continue
        assert output_delta(model, spec, seed=7)["rel_l2_all"] == 0.0, (
            f"{name} declared expect='identity' and moved the logits")


# ══ the fused `kv` weight ════════════════════════════════════════════════════════════════════════
def test_k_and_v_address_disjoint_row_blocks_of_the_fused_weight(model):
    """`k` and `v` are row halves of ONE parameter, and addressing them apart is the whole point."""
    k = resolve(model, NegationSpec(name="k", sites=(Site(ATT0, "k"),), rationale="t"))[0]
    v = resolve(model, NegationSpec(name="v", sites=(Site(ATT0, "v"),), rationale="t"))[0]
    assert k.param == v.param == f"{ATT0}.kv.weight"
    assert k.rows is not None and v.rows is not None
    assert k.rows[1] == v.rows[0] and k.rows[0] == 0
    assert k.numel == v.numel

    whole = dict(model.named_parameters())[k.param]
    assert v.rows[1] == whole.shape[0], "the two blocks must cover the fused weight exactly"


def test_negating_k_alone_leaves_v_rows_untouched(model):
    before = dict(model.named_parameters())[f"{ATT0}.kv.weight"].detach().clone()
    apply_(model, NegationSpec(name="k", sites=(Site(ATT0, "k"),), rationale="t"))
    after = dict(model.named_parameters())[f"{ATT0}.kv.weight"]
    d = before.shape[0] // 2
    assert torch.equal(after[:d], -before[:d])
    assert torch.equal(after[d:], before[d:])
    apply_(model, NegationSpec(name="k", sites=(Site(ATT0, "k"),), rationale="t"))
    assert torch.equal(dict(model.named_parameters())[f"{ATT0}.kv.weight"], before)


# ══ the involution, which is what lets one loaded checkpoint serve every arm ══════════════════════
def test_apply_twice_restores_bitwise(model):
    """Not `allclose`. A sign flip is exact, so anything but `torch.equal` would mean the probe is
    scoring arm N+1 against weights arm N left behind."""
    spec = CATALOGUE["enc0-ff-f1"]
    before = {n: p.detach().clone() for n, p in model.named_parameters()}
    apply_(model, spec)
    assert not torch.equal(dict(model.named_parameters())[f"{FF0}.f1.weight"],
                           before[f"{FF0}.f1.weight"])
    apply_(model, spec)
    for n, p in model.named_parameters():
        assert torch.equal(p, before[n]), f"{n} did not come back bitwise"


def test_output_delta_leaves_the_model_unchanged(model):
    """`output_delta` negates and un-negates internally; a leak would corrupt the next arm."""
    before = {n: p.detach().clone() for n, p in model.named_parameters()}
    output_delta(model, CATALOGUE["enc0-att-q"], seed=11)
    for n, p in model.named_parameters():
        assert torch.equal(p, before[n]), f"{n} was left modified by a probe"


# ══ the poset conditions Theorem 3 asks for ══════════════════════════════════════════════════════
def test_antichain_is_only_satisfied_within_one_attention_module(model):
    """SCMD's graph is a chain outside a module, so this is the sharp form of Thm 3's hypothesis."""
    assert antichain(NegationSpec(name="a", sites=(Site(ATT0, "q"),), rationale="t"))
    assert antichain(NegationSpec(name="b", sites=(Site(ATT0, "q"), Site(ATT0, "v")),
                                  rationale="t"))
    # `o` is downstream of q/k/v inside the same module.
    assert not antichain(NegationSpec(name="c", sites=(Site(ATT0, "q"), Site(ATT0, "o")),
                                      rationale="t"))
    # different modules are always comparable
    assert not antichain(NegationSpec(name="d", sites=(Site(ATT0, "q"), Site(FF0, "f1")),
                                      rationale="t"))


def test_tied_embedding_is_a_maximal_element(model):
    """`encoder.emb` is the vocab head (`scmd.py`'s `F.linear(x, encoder.emb.weight)`), so Thm 3's
    'no maximal element' clause excludes it — which is why it is a control and not a candidate."""
    v = algebra(CATALOGUE["emb-tied"])
    assert v.contains_maximal is True
    assert v.thm3_applicable is False
    assert CATALOGUE["emb-tied"].expect == "weak"


def test_primary_arm_satisfies_the_poset_conditions():
    v = algebra(CATALOGUE["enc0-ff-f1"])
    assert v.exact_identity is False
    assert v.antichain is True
    assert v.contains_maximal is False
    assert v.thm3_applicable is True


def test_all_layer_arm_is_declared_not_an_antichain(model):
    """The arm that violates Thm 3 must SAY so — §5.3's slow-recovery prediction hangs on it."""
    spec = catalogue_for(model)["enc-all-ff-f1"]
    assert len(spec.sites) > 1
    assert algebra(spec).antichain is False


# ══ refusals ═════════════════════════════════════════════════════════════════════════════════════
def test_unknown_site_raises_rather_than_negating_nothing(model):
    """An arm that silently negated nothing would be reported as a measured null."""
    with pytest.raises(NegationError, match="has not got"):
        resolve(model, NegationSpec(name="x", sites=(Site("encoder.layers.99.ff", "f1"),),
                                    rationale="t"))


def test_unknown_part_raises_at_construction():
    with pytest.raises(NegationError, match="unknown part"):
        Site(ATT0, "wq")


def test_empty_spec_raises():
    with pytest.raises(NegationError, match="names no sites"):
        NegationSpec(name="x", sites=(), rationale="t")


def test_probe_batch_shapes_match_the_tier(model):
    cfg = model.cfg
    b = probe_batch(cfg, n=2, seed=0)
    assert b["target"].shape == (2, cfg.lt)
    assert b["premise"].shape == (2, cfg.k_max, cfg.lp)
    assert b["proof"].shape == (2, cfg.ly)
    assert b["premise_mask"].any() and not b["premise_mask"].all(), (
        "some slots must be padded: the pooled-premise route to the pointer head is what an "
        "encoder-side negation reaches, and a fully-packed batch would not exercise the mask")


# ══ the two-bit characterisation of an attention negation ════════════════════════════════════════
def _spec(*parts, module=ATT0):
    return NegationSpec(name="t", sites=tuple(Site(module, p) for p in parts), rationale="t")


@pytest.mark.parametrize(("a", "b"), [
    (("q",), ("k",)),                   # both flip the sign of QKᵀ and nothing else
    (("v",), ("o",)),                   # both flip the value path and nothing else
    (("q", "v"), ("k", "v")),           # the duplicate class the screen surfaced
    (("q", "v"), ("q", "o")),
    (("q", "k", "v"), ("v",)),          # q and k cancel, leaving v
])
def test_equal_signatures_are_the_same_perturbation(model, a, b):
    """Equal signature must mean equal OUTPUT, or the canonicalisation is lying and `c1` would drop
    an arm that is not the arm it kept."""
    assert signature(_spec(*a)) == signature(_spec(*b))
    da = output_delta(model, _spec(*a), seed=13)
    db = output_delta(model, _spec(*b), seed=13)
    assert da["rel_l2_all"] == db["rel_l2_all"]
    assert da["max_abs_all"] == db["max_abs_all"]


@pytest.mark.parametrize(("a", "b"), [(("q",), ("v",)), (("q",), ("q", "v")),
                                      (("v",), ("q", "v"))])
def test_different_signatures_are_different_perturbations(model, a, b):
    assert signature(_spec(*a)) != signature(_spec(*b))
    assert output_delta(model, _spec(*a), seed=13)["rel_l2_all"] != \
        output_delta(model, _spec(*b), seed=13)["rel_l2_all"]


def test_exactly_four_distinct_perturbations_per_attention_module(model):
    """Sixteen subsets of {q,k,v,o}; two bits; four classes, one of which is the identity."""
    import itertools

    sigs = set()
    for r in range(5):
        for parts in itertools.combinations(("q", "k", "v", "o"), r):
            sigs.add(signature(_spec(*parts)) if parts else ((), ()))
    assert len(sigs) == 4
    assert ((), ()) in sigs


def test_the_empty_signature_is_exactly_the_identity_set(model):
    """`{}`, `{q,k}`, `{v,o}`, `{q,k,v,o}` and nothing else."""
    import itertools

    null = {parts for r in range(1, 5)
            for parts in itertools.combinations(("q", "k", "v", "o"), r)
            if signature(_spec(*parts)) == ((), ())}
    assert null == {("q", "k"), ("v", "o"), ("q", "k", "v", "o")}


def test_f1_and_f2_do_not_cancel_because_gelu_is_not_odd(model):
    """The parity rule is per (module, part) and must NOT collapse f1 against f2."""
    spec = NegationSpec(name="t", sites=(Site(FF0, "f1"), Site(FF0, "f2")), rationale="t")
    assert signature(spec) != ((), ())
    assert output_delta(model, spec, seed=17)["rel_l2_all"] > IDENTITY_TOL


def test_catalogue_duplicate_classes_are_declared_not_accidental(model):
    """Two catalogue arms may share a signature — `enc0-att-kv` and `enc0-att-qv` do — but the
    rest must be distinct, so a new arm silently duplicating an old one shows up here."""
    classes = equivalence_classes(catalogue_for(model))
    multi = {tuple(v) for v in classes.values() if len(v) > 1}
    assert multi == {("enc0-att-full", "enc0-att-qk", "enc0-att-vo"),
                     ("enc0-att-kv", "enc0-att-qv")}


# ══ the flip against a bare mapping — the EMA shadow's route ══════════════════════════════════════
def test_apply_to_tensors_flips_the_same_slices_as_apply(model):
    """One implementation of the flip, reached two ways. This is what makes "the parameters and the
    shadow are in the same sign frame" a fact rather than two functions that agree today."""
    spec = CATALOGUE["enc0-att-kv"]
    slices = resolve(model, spec)
    shadow = {n: p.detach().clone() for n, p in model.named_parameters()}   # an EMA-shaped mapping
    before = {n: t.clone() for n, t in shadow.items()}

    n_elements = apply_to_tensors_(shadow, slices)
    assert n_elements == sum(sl.numel for sl in slices)

    apply_(model, spec)
    for name, p in model.named_parameters():
        assert torch.equal(p, shadow[name]), (
            f"{name}: the model and the mapping ended in different frames")
    # and only the named rows moved
    d = dict(model.named_parameters())["encoder.layers.0.att.kv.weight"].shape[0] // 2
    assert not torch.equal(shadow["encoder.layers.0.att.kv.weight"],
                           before["encoder.layers.0.att.kv.weight"])
    assert torch.equal(shadow["encoder.layers.0.att.q.weight"],
                       before["encoder.layers.0.att.q.weight"])
    assert d > 0
    apply_(model, spec)                                       # leave the module fixture clean


def test_a_missing_key_raises_rather_than_flipping_half_the_frame(model):
    slices = resolve(model, CATALOGUE["enc0-ff-f1"])
    with pytest.raises(NegationError, match="absent from this mapping"):
        apply_to_tensors_({}, slices)


def test_the_flip_preserves_tensor_storage(model):
    """`neg_()` in place, never `p.data = -p.data`. Under `torch.compile`'s `reduce-overhead` mode
    parameters are static CUDA-graph inputs keyed by ADDRESS, so a reassignment would keep the graph
    replaying against the old buffer while every tensor a reader inspects looks correct."""
    ptrs = {n: p.data_ptr() for n, p in model.named_parameters()}
    apply_(model, CATALOGUE["enc0-ff-f1"])
    try:
        for n, p in model.named_parameters():
            assert p.data_ptr() == ptrs[n], f"{n} changed storage across a flip"
    finally:
        apply_(model, CATALOGUE["enc0-ff-f1"])


def test_the_flip_consumes_no_rng(model):
    """A perturbation that drew would make its own replay on resume a different perturbation."""
    state = torch.get_rng_state()
    apply_(model, CATALOGUE["enc0-att-q"])
    apply_(model, CATALOGUE["enc0-att-q"])
    assert torch.equal(torch.get_rng_state(), state)
