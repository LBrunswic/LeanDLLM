"""The per-epoch dataset and its collate: purity, geometry, and the mask GAP-M3-001 is about.

`__getitem__` pure in `(run_seed, epoch, example_id)` is S8's headline gate, and the two properties
it buys are asserted here rather than argued: epoch 37 built alone equals epoch 37 built in
sequence, and the number of dataloader workers cannot reach the data.

`collate`'s `premise_mask` is the other half of GAP-M3-001. `model.py` pooled premises with
`xp.mean(1)` over all 32 slots including `<pad>` and passed `kpm=None` at every call site — at
`K = 8`, 87% of pointer slots were pad noise competing for probability mass. The mask exists so
that M3 has no excuse for that; these tests pin that it marks exactly the real slots.
"""

from __future__ import annotations

import pytest

from scmd.common.schemas import K_CHOICES, K_MAX
from scmd.data.dataset import EpochSpec, ScmdDataset, build_slot_tokens, collate
from scmd.data.distractors import PremisePools
from scmd.data.names import NamePool

V = 1000
PAD = 0


class FakeGeom:
    vocab_size = V


class FakeManifest:
    geometry = FakeGeom()


class FakeReader:
    """A shard, without the shard. Same surface `ScmdDataset` uses."""

    manifest = FakeManifest()

    def __init__(self, n: int = 60):
        self.n = n

    def __len__(self) -> int:
        return self.n

    def example(self, i: int) -> dict:
        return {"decl": f"Mathlib.M0.thm_{i}", "target": [1, 2, 3],
                "proof": [5, V + 0, 6, V + 1], "premises": [[100], [101]]}


POOLS = PremisePools.build({f"Mathlib.M{m}.lemma_{i}": f"Mathlib.M{m}"
                            for m in range(30) for i in range(12)})
TOKENS = {n: [7, 8, 9] for n in POOLS.universe}

#: A synthetic pool: 128 one-token names, so a slot's tokens are `[name] + rest` and every
#: assertion below can name which half it is looking at. The real pool is generated and checked in
#: `test_data_names.py`; here the point is that assembly PREPENDS one, uniformly over slots.
NAMES = NamePool(names=tuple(f"nm{i}" for i in range(128)),
                 tokens=tuple((900 + i,) for i in range(128)), seed=0, name_lp=1)
DEPS = {f"Mathlib.M0.thm_{i}": ["Mathlib.M1.lemma_1", "Mathlib.M2.lemma_2"] for i in range(60)}


def ds(**kw) -> ScmdDataset:
    kw.setdefault("pools", POOLS)
    kw.setdefault("slot_tokens", TOKENS)
    kw.setdefault("deps_by_decl", DEPS)
    kw.setdefault("names", NAMES)
    return ScmdDataset(FakeReader(), **kw)


# ── purity ───────────────────────────────────────────────────────────────────────────────────────

def test_getitem_is_pure_in_seed_epoch_and_example_id():
    a = ds(spec=EpochSpec(run_seed=3, epoch=37))[9]
    for e in range(37):
        ds(spec=EpochSpec(run_seed=3, epoch=e))[9]
    b = ds(spec=EpochSpec(run_seed=3, epoch=37))[9]
    assert (a.k, list(a.proof), a.names, a.slot_of) == (b.k, list(b.proof), b.names, b.slot_of)


def test_reading_the_same_index_twice_gives_the_same_instance():
    d = ds(spec=EpochSpec(epoch=5))
    assert d[7].names == d[7].names
    _ = [d[i] for i in range(20)]           # iterating must not advance anything
    assert d[7].names == ds(spec=EpochSpec(epoch=5))[7].names


def test_epoch_returns_a_new_dataset_rather_than_mutating_this_one():
    """Rebinding the epoch in place would make contents depend on when a worker read it."""
    a = ds(spec=EpochSpec(epoch=2))
    b = a.epoch(9)
    assert a.spec.epoch == 2 and b.spec.epoch == 9
    assert a is not b
    assert a[3].names != b[3].names


def test_the_curriculum_point_is_the_epochs_and_the_last_epoch_is_the_end():
    assert EpochSpec(epoch=0, n_epochs=100).progress == 0.0
    assert EpochSpec(epoch=99, n_epochs=100).progress == 1.0


# ── the pre-built lookup ─────────────────────────────────────────────────────────────────────────

class FakeTok:
    """Enough of the tokenizer surface for `build_slot_tokens`, which encodes CONTINUATIONS."""

    def encode(self, s: str) -> list[int]:
        return [ord(c) % 97 for c in s]

    def encode_codec(self, codec_text: str) -> list[int]:
        return [ord(c) % 97 for c in codec_text]


def test_slot_tokens_cover_the_universe_and_truncate_to_lp():
    out = build_slot_tokens({"Mathlib.M1.lemma_1": " : a <= b",
                             "Mathlib.M2.lemma_2": " : b <= c"},
                            FakeTok(), lp=8, name_lp=2)
    assert set(out) == {"Mathlib.M1.lemma_1", "Mathlib.M2.lemma_2"}
    assert all(len(v) <= 6 for v in out.values()), "the rest is budgeted at lp - name_lp"


def test_every_slot_key_is_a_name_the_premise_universe_can_render():
    """The `bank` parameter is gone since S8b, and its absence is the assertion.

    It existed because a near-miss mutant's name is in no environment, so `premise_text` could not
    contain it and the slot had to be tokenised from the bank's own `slot_text`. That tier is
    withdrawn: every slot is now an ordinary premise, so a key `premise_text` does not carry is a
    slot nothing can render — the same failure GAP-M2-001 drops blocks to avoid.
    """
    import inspect
    assert "bank" not in inspect.signature(build_slot_tokens).parameters
    text = {"Mathlib.M1.lemma_1": " : a <= b"}
    assert set(build_slot_tokens(text, FakeTok())) == set(text)


# ── collate ──────────────────────────────────────────────────────────────────────────────────────

def test_the_batch_has_the_fixed_geometry_and_the_mask_marks_exactly_the_real_slots():
    d = ds(spec=EpochSpec(epoch=1))
    batch = [d[i] for i in range(8)]
    out = collate(batch, pad_id=PAD, lp=16, lt=32, ly=48)
    assert out["target"].shape == (8, 32)
    assert out["proof"].shape == (8, 48)
    assert out["premise"].shape == (8, K_MAX, 16)
    for b, a in enumerate(batch):
        assert out["k"][b] == a.k
        assert out["premise_mask"][b].sum() == a.k
        assert bool(out["premise_mask"][b, :a.k].all())
        assert not bool(out["premise_mask"][b, a.k:].any())


def test_padding_slots_carry_the_pad_id_and_zero_length():
    d = ds(spec=EpochSpec(epoch=2))
    batch = [d[i] for i in range(4)]
    out = collate(batch, pad_id=PAD, lp=16, lt=32, ly=48)
    for b, a in enumerate(batch):
        if a.k < K_MAX:
            assert (out["premise"][b, a.k:] == PAD).all()
            assert (out["premise_len"][b, a.k:] == 0).all()


def test_premise_len_agrees_with_the_mask_rather_than_being_recomputed_from_it():
    d = ds(spec=EpochSpec(epoch=3))
    out = collate([d[i] for i in range(6)], pad_id=PAD, lp=16, lt=32, ly=48)
    assert ((out["premise_len"] > 0) == out["premise_mask"]).all()


def test_a_premise_rest_longer_than_its_slot_is_truncated_not_overflowed():
    """`Lp` is a pre-registered BUDGET (`[S8b]`'s `lp_ladder`) and the slot records what it kept."""
    d = ds(spec=EpochSpec(epoch=0))
    out = collate([d[i] for i in range(4)], pad_id=PAD, lp=4, lt=32, ly=48)
    assert out["premise"].shape[-1] == 4 and (out["premise_len"] <= 4).all()


def test_a_proof_or_target_longer_than_its_budget_is_REFUSED_not_truncated():
    """The contract this replaces was "truncated, not overflowed", and truncation was the defect.

    `scmd/data/build.py` DROPS an over-budget example because "truncating would emit an example
    whose sufficiency guarantee is false" — and `collate` then did that exact cut one layer down,
    where no builder rule could see it. It never fired while `ly` was always the shard's own
    geometry; it fires the moment a decoder canvas moves below it, which is when a silent cut would
    manufacture the false-guarantee example. The population (`data.max_proof_tokens`) is what makes
    this unreachable on a healthy run.
    """
    class Long(FakeReader):
        def example(self, i: int) -> dict:
            return {"decl": f"Mathlib.M0.thm_{i}", "target": list(range(200)),
                    "proof": [5, V + 0, 6, V + 1] * 200, "premises": [[100], [101]]}

    d = ScmdDataset(Long(), pools=POOLS, slot_tokens=TOKENS, deps_by_decl=DEPS, names=NAMES)
    with pytest.raises(ValueError, match="sufficiency guarantee"):
        collate([d[0]], pad_id=PAD, lp=16, lt=32, ly=48)
    with pytest.raises(ValueError, match="different theorem"):
        collate([d[0]], pad_id=PAD, lp=16, lt=32, ly=1024)


def test_every_pointer_id_in_a_collated_proof_is_inside_this_examples_K():
    """A `V + slot` past `K` is a label with no slot behind it — S9 asserts `logits[V+k] == -inf`
    for `k >= K`, and this is the data side of the same statement."""
    d = ds(spec=EpochSpec(epoch=4))
    batch = [d[i] for i in range(20)]
    out = collate(batch, pad_id=PAD, lp=16, lt=32, ly=48)
    for b, a in enumerate(batch):
        ptr = [int(x) - V for x, m in zip(out["proof"][b], out["proof_mask"][b])
               if m and int(x) >= V]
        assert ptr and all(0 <= s < a.k for s in ptr), (b, a.k, ptr)


def test_k_across_a_batch_spans_the_four_choices():
    d = ds(spec=EpochSpec(epoch=0))
    ks = {d[i].k for i in range(60)}
    assert ks <= set(K_CHOICES) and len(ks) > 1


def test_an_ablation_is_applied_before_assembly_and_never_by_default():
    """§9's arms differ in the DATA and in nothing else, so the wrapper is the only place one lives.
    `DepsRemoved` must be asked for in words."""
    from scmd.data.ablate import AblationError, DepsRemoved

    assert ds().ablation is None
    with pytest.raises(AblationError):
        DepsRemoved()


# ── the M2 -> M3 dtype contract, which nothing crossed until S16 ─────────────────────────────────
def _assembled(decl: str, *, k: int = 3, lt: int = 6, ly: int = 8, lp: int = 5, v: int = 40):
    from scmd.data.assemble import Assembled

    return Assembled(
        decl=decl, k=k,
        target=[7, 8, 9, 10][:lt],
        # A pointer LABEL at position 2 — `V + slot`. Without one the augmented output space is
        # never exercised and a broken pointer half passes.
        proof=[11, 12, v + 1, 13][:ly],
        premises=[[20 + i, 21 + i] for i in range(k)],
        names=[f"Mathlib.P{i}" for i in range(k)],
        slot_names=[f"scmd_p{i}" for i in range(k)],
        tiers=["random"] * k, slot_of=list(range(k)))


def test_torch_collate_hands_torch_the_dtypes_torch_can_compute_with():
    """`collate` stores ids as `int32`; `F.cross_entropy` has no integer kernel below 64 bits.

    Nothing in the repo tested `torch_collate` at all — `ShardSource` is its only caller and no test
    runs one, while `scmd.train.run.SyntheticSource` builds torch tensors directly and hands the
    loop `int64`. So the whole M5 suite exercised a dtype the real corpus never produces, and the
    real one died 12 steps into a 7.6-hour run with "nll_loss_forward_no_reduce_cuda_kernel_index
    not implemented for 'Int'". GAP-M5-009 predicted this shape and named the cost: it surfaces at
    run launch on node1.
    """
    torch = pytest.importorskip("torch")

    from scmd.data.dataset import torch_collate

    batch = torch_collate([_assembled("A"), _assembled("B")], pad_id=0)
    for key in ("target", "proof", "premise", "premise_len", "k"):
        assert batch[key].dtype == torch.int64, f"{key} is {batch[key].dtype}, not int64"
    for key in ("target_mask", "proof_mask", "premise_mask"):
        assert batch[key].dtype == torch.bool, f"{key} is {batch[key].dtype}, not bool"
    assert batch["decls"] == ["A", "B"], "the non-array field must survive untouched"


def test_a_real_collated_batch_reaches_a_loss():
    """The contract the dtype test above is a proxy for, exercised end to end.

    Embedding lookups accept `int32`, so a forward pass runs and only the LOSS fails — which is
    precisely why a shape check could not have caught this and why the assertion has to be that a
    number comes out. `MdlmObjective` is the objective both R4 arms train under.
    """
    torch = pytest.importorskip("torch")

    from scmd.data.dataset import torch_collate
    from scmd.model.objective import MdlmObjective
    from scmd.model.scmd import Scmd, ScmdConfig

    v, k, lt, ly, lp = 40, 3, 6, 8, 5
    model = Scmd(ScmdConfig(vocab_size=v, d=16, h=2, n_enc=1, n_dec=1, lt=lt, ly=ly, lp=lp,
                            k_max=k, init_seed=0))
    batch = torch_collate([_assembled("A", k=k, v=v), _assembled("B", k=k, v=v)],
                          pad_id=0, lt=lt, ly=ly, lp=lp, k_max=k)
    terms = MdlmObjective(p_tac=0.0, seed=0)(model, batch)
    terms.check()
    assert torch.isfinite(terms.loss_sum)
    assert terms.n_masked > 0
    assert terms.ptr_pred_n is not None and terms.ptr_gold_n is not None, \
        "R9's counts must survive the real collate path too"
