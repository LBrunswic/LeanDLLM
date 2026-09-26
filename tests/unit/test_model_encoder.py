"""§5.1's invariance and GAP-M3-001's padding, measured rather than argued.

`plan/P4-model/caveats.md` §2: "Permutation invariance is structural, so measuring it is cheap — and
that is exactly why it must be measured. If it holds, the test is nearly free; if it does not, the
implementation is not what the paper describes and every downstream comparison is about a different
model."

The 200-permutation sweep runs at `scmd.model.scmd.PERM` — structurally identical, width-reduced —
because the property is a property of the SHAPES and holds at any width, and 201 examples of
`Lt + K·Lp` memory then fit one fp64 forward pass in under a second. `SMALL` runs the same
assertions at full `Lp = 80` and full `K_MAX = 64` with fewer permutations, so neither of the two
axes the property is actually about is ever the reduced one, and `scmd.model.cli invariance --tier
pilot` measures it at the shipped tier for the report.
"""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import K_MAX, LP  # noqa: E402
from scmd.model.cli import permutation_invariance, synthetic_batch  # noqa: E402
from scmd.model.scmd import PERM, SMALL, Scmd, build  # noqa: E402

#: `[S9]`'s exit criterion: "CPU fp64 < 1e-12, GPU fp32 < 1e-5 over 200 seeded permutations".
PERMS = 200


def _encode(model, batch):
    return model.encode(batch["target"], batch["premise"], target_mask=batch["target_mask"],
                        premise_len=batch["premise_len"], premise_mask=batch["premise_mask"])


# ── §5.1, the structural claim ───────────────────────────────────────────────────────────────────
def test_permutation_invariance_at_fp64_over_200_seeded_permutations():
    """The real claim, at the precision that makes it a claim about the architecture.

    fp64 < 1e-12 is five orders below anything a genuine break produces: adding a premise-INDEX
    positional embedding — the natural thing to add if one forgets what the module is for — gives
    O(1) relative error. So the tolerance's only content is reduction order in the decoder's
    cross-attention sum, which is why it is not simply `== 0`.
    """
    r = permutation_invariance(build("perm"), perms=PERMS, dtype="fp64", device="cpu", chunk=64)
    assert r["rel_err"] < 1e-12, r
    assert r["argmax_agree"] == 1.0, r


def test_permutation_invariance_at_fp32_which_is_what_training_sees():
    """fp32 < 1e-5. Reported separately from fp64 because a model that trains in fp32 and is exact
    only in fp64 is exact in a regime nothing runs in."""
    r = permutation_invariance(build("perm"), perms=PERMS, dtype="fp32", device="cpu", chunk=64)
    assert r["rel_err"] < 1e-5, r


def test_bf16_cannot_meet_an_fp32_bound_so_the_claim_becomes_argmax_stability():
    """`plan/P4-model/caveats.md` §2 restates rather than drops. This test asserts BOTH halves —
    that the relative error really is orders worse (so the restatement is necessary and not a
    convenience) and that the argmax nonetheless agrees, which is the form sampling reads."""
    r = permutation_invariance(build("perm"), perms=PERMS, dtype="bf16", device="cpu", chunk=64)
    assert r["rel_err"] > 1e-4, ("bf16 met an fp32-scale bound, so the per-dtype restatement is "
                                 "measuring nothing", r)
    assert r["argmax_agree"] == 1.0, r


def test_invariance_holds_at_full_Lp_and_full_K_MAX_too():
    """The reduced config reduces `Lp` and `K`; those are the two axes the property is ABOUT, so
    they get their own run. Fewer permutations, same assertion."""
    assert SMALL.lp == LP and SMALL.k_max == K_MAX
    r = permutation_invariance(build("small"), perms=16, dtype="fp64", device="cpu", chunk=8)
    assert r["rel_err"] < 1e-12, r


def test_a_premise_index_embedding_would_be_caught_by_this_tolerance():
    """The negative control, and the reason the fp64 bound is meaningful rather than merely met.

    A tolerance that no realistic defect exceeds tests nothing. Here the defect is injected — a
    per-slot bias added to the pooled vectors, which is what a premise-index positional embedding
    reduces to — and it must produce a relative error the bound rejects by orders.
    """
    model = build("perm")
    k, d = model.cfg.k_max, model.cfg.d
    bias = torch.randn(k, d, dtype=torch.float64) * 0.1
    real_encode = model.encode

    def leaky(*a, **kw):
        enc = real_encode(*a, **kw)
        return type(enc)(mem=enc.mem, mem_mask=enc.mem_mask,
                         pooled=enc.pooled + bias.to(enc.pooled.dtype),
                         slot_mask=enc.slot_mask)

    model.encode = leaky                                        # type: ignore[method-assign]
    r = permutation_invariance(model, perms=8, dtype="fp64", device="cpu", chunk=8)
    assert r["rel_err"] > 1e-3, ("a K-indexed bias on the pooled vectors did NOT break permutation "
                                 "invariance, which means the measurement is not measuring it", r)


# ── GAP-M3-001: padding ──────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("k_eff", [8, 16, 32])
def test_pad_slots_are_structurally_inert(k_eff):
    """GAP-M3-001 itself: `K_eff` real slots padded to `K_MAX` must equal `K_eff` slots alone.

    "at K=8, 87% of pointer slots were pad noise competing for probability mass". If the two differ,
    `K ~ U{8, 16, 32, 64}` is not a curriculum over `BASE` sizes but a curriculum over how much
    padding to ignore, and every arity-conditioned number downstream is about the padding.
    """
    model = build("small").double()
    padded = synthetic_batch(model.cfg, examples=1, seed=3, k=k_eff)
    tight = dict(padded)
    tight["premise"] = padded["premise"][:, :k_eff]
    tight["premise_len"] = padded["premise_len"][:, :k_eff]
    tight["premise_mask"] = padded["premise_mask"][:, :k_eff]
    with torch.no_grad():
        a, b = model(**_args(padded)), model(**_args(tight))
    v = model.cfg.vocab_size
    keep = torch.cat([a[..., :v], a[..., v:v + k_eff]], dim=-1)
    fin = torch.isfinite(keep) & torch.isfinite(b)
    # fp64, and the bound is the same 1e-12 §5.1 is gated at: the two calls differ ONLY in how many
    # <pad> slots trail the real ones, so anything above reduction-order noise is the gap itself.
    rel = float((keep[fin] - b[fin]).abs().max()) / float(b[fin].abs().max())
    assert rel < 1e-12, (k_eff, rel)
    assert torch.isneginf(a[..., v + k_eff:]).all(), "an absent slot must be -inf, not merely small"


def _args(batch):
    return {"target": batch["target"], "premise": batch["premise"], "y_noisy": batch["y_noisy"],
            "target_mask": batch["target_mask"], "premise_len": batch["premise_len"],
            "premise_mask": batch["premise_mask"]}


def test_tokens_past_a_premises_length_are_inert():
    """Within-premise padding, the sibling of the slot-level property.

    A 31-token premise in an 80-wide slot carries 49 `<pad>`, and they must not reach the pooled
    vector or the cross-attention memory. Scribbling arbitrary ids into them is the strongest form
    of the check — a mask that merely zeroes the embedding would pass a weaker one.
    """
    model = build("small")
    batch = synthetic_batch(model.cfg, examples=2, seed=4)
    scribbled = dict(batch)
    scribbled["premise"] = batch["premise"].clone()
    lens = batch["premise_len"]
    pos = torch.arange(model.cfg.lp)
    fill = pos[None, None, :] >= lens[..., None]
    scribbled["premise"] = torch.where(
        fill, torch.randint(8, model.cfg.vocab_size, batch["premise"].shape), batch["premise"])
    assert bool(fill.any()), "the fixture has no within-premise padding, so this test is empty"
    with torch.no_grad():
        a, b = model(**_args(batch)), model(**_args(scribbled))
    # Bitwise here, unlike the permutation tests: nothing MOVED, so no reduction order changed. A
    # masked-out token that reached the output would be a mask that is not applied at all.
    assert torch.equal(a, b), "tokens past `premise_len` changed the output"


def test_an_empty_slot_pools_to_exactly_zero():
    """Fix 2's first half, at the level of the encoder's own output.

    Exactly zero rather than small: the pointer head's `-inf` is what makes a zero-pooled slot
    unselectable, and the two halves of the fix are only jointly sufficient. A slot pooled to a
    small-but-nonzero vector would still be a plausible bilinear key.
    """
    model = build("small")
    batch = synthetic_batch(model.cfg, examples=1, seed=5, k=8)
    with torch.no_grad():
        enc = _encode(model, batch)
    assert torch.equal(enc.pooled[0, 8:], torch.zeros_like(enc.pooled[0, 8:]))
    assert not torch.equal(enc.pooled[0, :8], torch.zeros_like(enc.pooled[0, :8]))
    assert not enc.mem_mask[0, model.cfg.lt + 8 * model.cfg.lp:].any(), (
        "a padded slot's tokens are still live memory keys"
    )


def test_pooled_is_permutation_equivariant():
    """The pooled keys must permute, and to fp64 tolerance rather than approximately.

    NOT asserted bitwise, and the reason is worth recording: a GEMM's tiling depends on a row's
    POSITION in the batch, so moving slot 7 to position 3 can change the order its `d`-reduction
    accumulates in. That is the same effect §5.1's tolerance exists for — it is arithmetic, not a
    cross-slot operation — and the bound here is the same 1e-12 the gate uses. What WOULD show up is
    a real coupling between slots, which is orders larger.
    """
    model = build("small").double()
    batch = synthetic_batch(model.cfg, examples=1, seed=6)
    p = torch.randperm(model.cfg.k_max, generator=torch.Generator().manual_seed(0))
    other = dict(batch)
    other["premise"] = batch["premise"][:, p]
    other["premise_len"] = batch["premise_len"][:, p]
    other["premise_mask"] = batch["premise_mask"][:, p]
    with torch.no_grad():
        a, b = _encode(model, batch), _encode(model, other)
    want = a.pooled[0][p]
    assert float((b.pooled[0] - want).abs().max()) / float(want.abs().max()) < 1e-12


# ── the invariant that has to hold for either of the above to mean anything ──────────────────────
def test_a_real_slot_with_no_tokens_is_refused():
    """A slot marked real with zero tokens pools to the zero vector — which is what a PADDED slot
    pools to — so the two become indistinguishable and the pointer head is asked to select between a
    premise and an absence. `scmd.data.assemble` raises on a distractor with no tokens for the same
    reason; this is the same invariant checked where the tensors are, because a hand-built batch
    never goes through `assemble`."""
    model = build("small")
    batch = synthetic_batch(model.cfg, examples=1, seed=7, k=4)
    batch["premise_mask"][0, 4] = True                # real slot, still zero-length
    with pytest.raises(ValueError, match="premise_mask disagrees"):
        _encode(model, batch)


def test_the_shared_positional_table_is_shared_and_sized_from_both_slots():
    """Fix 5. A separate premise position table would be a second `max(Lt, Lp) x d` block and would
    invite a per-SLOT one next to it; sharing is what keeps the invariance structural."""
    model = Scmd(PERM)
    names = dict(model.named_parameters())
    assert "encoder.pos_enc.weight" in names
    assert names["encoder.pos_enc.weight"].shape[0] == max(PERM.lt, PERM.lp)
    assert not [n for n in names if "pos_prem" in n or "slot_emb" in n]


# ── corpus_v5c: pointers in the TARGET (ruling 2, 2026-09-26) ────────────────────────────────────

def test_permutation_invariance_holds_with_target_pointers_at_fp64():
    """A target pointer is embedded from the premise it names (a gather over pooled slots), so a
    slot permutation that remaps the target with the premises must leave every output invariant —
    the same fp64 bound as the text-target claim."""
    r = permutation_invariance(build("perm", target_pointers=True), perms=32, dtype="fp64",
                               device="cpu", chunk=16, target_pointers=4)
    assert r["rel_err"] < 1e-12, r
    assert r["argmax_agree"] == 1.0, r


def test_a_target_pointer_is_read_through_the_premise_it_names():
    """FIRING: the same target pointing at a different slot encodes differently — the pointer is
    embedded from that slot, not as a constant token."""
    model = build("perm", target_pointers=True).double().eval()
    cfg = model.cfg
    b = synthetic_batch(cfg, examples=1, seed=0, target_pointers=1)
    b["target"] = b["target"].clone()
    b["target"][0, 0] = cfg.vocab_size + 0
    with torch.no_grad():
        a0 = _encode(model, b).mem[:, : cfg.lt]
        b["target"][0, 0] = cfg.vocab_size + 1
        a1 = _encode(model, b).mem[:, : cfg.lt]
    assert float((a0 - a1).abs().max()) > 1e-6


def test_the_target_pointer_path_is_static_no_sync_in_encode():
    """QUIET + structural: with the switch on, a text-only target takes the pointer path and gives
    the same memory as the text path (every `is_ptr` is 0), and `encode` contains no `.item()` /
    `int(tensor)` sync a compiled graph would break on — the value checks live in `collate`."""
    import inspect

    from scmd.model import encoder as enc_mod
    on = build("perm", target_pointers=True).double().eval()
    off = build("perm").double().eval()
    off.load_state_dict(on.state_dict())
    b = synthetic_batch(on.cfg, examples=2, seed=0)
    with torch.no_grad():
        d = (_encode(on, b).mem - _encode(off, b).mem).abs().max()
    assert float(d) == 0.0
    src = inspect.getsource(enc_mod.SetEncoder.forward)
    assert "target.max()" not in src and ".item()" not in src


def test_a_model_without_the_switch_refuses_a_target_pointer_benchmark():
    with pytest.raises(ValueError, match="target_pointers=True"):
        permutation_invariance(build("perm"), perms=2, dtype="fp64", device="cpu", chunk=2,
                               target_pointers=1)


def test_a_target_pointer_with_no_embedding_to_take_is_refused():
    model = build("perm", target_pointers=True).eval()
    cfg = model.cfg
    b = synthetic_batch(cfg, examples=1, seed=0, target_pointers=1)
    with pytest.raises(ValueError, match="no target_ptr_embed"):
        model.encoder(b["target"], b["target_mask"], b["premise"], b["premise_len"],
                      b["premise_mask"])
