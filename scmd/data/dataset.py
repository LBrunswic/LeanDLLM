"""The per-epoch dataset: a shard plus `(run_seed, epoch)` is an epoch, and `__getitem__` is pure.

WHAT "PURE" MEANS HERE, AND WHY IT IS THE WHOLE CONTRACT
───────────────────────────────────────────────────────
`ScmdDataset[i]` is a function of `(run_seed, epoch, example_id)` and of nothing else — not worker
id, not iteration order, not wall clock. Two consequences the project depends on, both from
`scmd.common.rng`'s docstring and both easy to lose:

  * **Epoch 37 built alone equals epoch 37 built after epochs 0..36.** So a resumed run needs no
    replay, and a single ablation epoch can be rebuilt in isolation for inspection. This is true
    only because the stream is derived from the epoch NUMBER and never advanced by iterating.
  * **Changing `num_workers` cannot change the science.** The derivation is per example, so two
    workers neither collide nor overlap, and a throughput knob stays a throughput knob.

WHY THE TOKENS ARE PRE-BUILT AND NOT TOKENISED HERE
───────────────────────────────────────────────────
§7's table says steps 4–5 run every epoch, and the v1.2 amendment the plan schedules at this stage
is "tokenise once, not per epoch". `SlotTokens` is built once per run: the gold slots come from the
shard and the distractor slots from one pass over the premise universe. (A fourth source, the S7
near-miss bank, is gone with its tier: a mutant name exists in no environment, so nothing but the
bank could render it.) A BPE call on the per-epoch path would be ~60 of them per example per
epoch — 160,654 × 60 × 100 over a run, which is not a constant factor on anything.

PADDING IS THE COLLATE'S JOB AND `<pad>` IS NOT A PREMISE
────────────────────────────────────────────────────────
`collate` returns a `premise_mask` marking which of the `K_MAX` slots are real. GAP-M3-001 is
exactly what happens when that mask is not threaded through: `model.py` pooled premises with
`xp.mean(1)` over all 32 slots including `<pad>` and passed `kpm=None` at every call site, so at
K=8, 87% of pointer slots were pad noise competing for probability mass. The mask exists here so
that M3 has no excuse; S9 asserts it is honoured.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Final, Mapping, Sequence

from scmd.common.schemas import K_CHOICES, K_MAX, LP, LT, LY, NAME_LP
from scmd.data.assemble import Assembled, assemble, choose_k
from scmd.data.distractors import PremisePools, epoch_progress
from scmd.data.names import NamePool


class DatasetError(ValueError):
    """The dataset was built in a way that would produce a misleading example."""


def _needs_tokenizer(ablation: Any) -> bool:
    """Does this ablation rewrite premise TEXT? `OpaqueNames` and `DepsRemoved` do.

    Read off the signature rather than hard-coded against two class names, so a fifth ablation that
    takes a tokenizer is covered without anyone remembering to come back here. Unknown callables are
    treated as needing one: the failure this guards is an arm that silently becomes its control, and
    refusing a working arm is the cheaper mistake.
    """
    import inspect

    try:
        return "tokenizer" in inspect.signature(ablation.apply).parameters
    except (AttributeError, TypeError, ValueError):
        # `AttributeError` is the object with no `apply` at all — not an ablation, and it will fail
        # a line later anyway; the others are callables with no introspectable signature.
        return True


@dataclass
class EpochSpec:
    """Everything that makes one epoch different from another. Hashable, loggable, checkable."""

    run_seed: int = 0
    epoch: int = 0
    n_epochs: int = 100

    @property
    def progress(self) -> float:
        return epoch_progress(self.epoch, self.n_epochs)

    def as_dict(self) -> dict[str, Any]:
        return {"run_seed": self.run_seed, "epoch": self.epoch, "n_epochs": self.n_epochs,
                "progress": round(self.progress, 9)}


class ScmdDataset:
    """Map-style over a `ShardReader`. One instance per epoch; nothing mutates during it.

    Deliberately not a `torch.utils.data.Dataset` subclass: `scmd.data` must import on a host with
    no torch (the Lean-only entrypoints run there), and duck typing is all a `DataLoader` needs.
    `torch_dataset()` wraps it when torch is present.
    """

    def __init__(self, reader: Any, *, pools: PremisePools,
                 slot_tokens: Mapping[str, Sequence[int]],
                 deps_by_decl: Mapping[str, Sequence[str]],
                 names: NamePool,
                 hard_by_decl: Mapping[str, Sequence[str]] | None = None,
                 spec: EpochSpec | None = None, ablation: Any = None,
                 lp: int = LP, vocab_size: int | None = None, tokenizer: Any = None,
                 k_choices: Sequence[int] | None = None):
        self.reader = reader
        self.pools = pools
        self.slot_tokens = slot_tokens
        self.names = names
        self.deps_by_decl = deps_by_decl
        self.hard_by_decl = hard_by_decl or {}
        self.spec = spec or EpochSpec()
        self.ablation = ablation
        #: ONLY THE ABLATIONS NEED IT, AND TWO OF THE FOUR CANNOT WORK WITHOUT IT. `OpaqueNames`
        #: decodes each premise to rewrite its NAME and `DepsRemoved` re-encodes premise text back
        #: into the proof; both take `tokenizer` and this class passed a hard-coded `None`. Assembly
        #: itself is tokenizer-free — it moves ids, never text — so this is not a new dependency of
        #: the dataset, it is the argument the ablation seam always required and never received.
        self.tokenizer = tokenizer
        #: THE K DISTRIBUTION A TRAINING ARM DRAWS FROM, or None for §7.1's `U{8,16,32,64}`.
        #: A subset of `K_CHOICES`, drawn through `choose_k`'s own stream, so an arm restricted to
        #: `(8, 16)` sees the same per-example stream shape as its control and differs only in the
        #: arity. The sufficiency raise in `assemble` still reaches 32/64 for a target with more gold
        #: premises than the draw allows — the task's one promise is not a knob. Only TRAINING sets
        #: it (`scmd.train.run` passes `spec.k_choices` at the training call site alone), so every
        #: evaluation of such an arm still assembles at the headline distribution unless it asks.
        if k_choices is not None:
            bad = sorted(set(int(c) for c in k_choices) - set(K_CHOICES))
            if bad or not k_choices:
                raise DatasetError(f"k_choices {list(k_choices)} must be a non-empty subset of "
                                   f"K_CHOICES {list(K_CHOICES)}; {bad} is not")
            k_choices = tuple(sorted(set(int(c) for c in k_choices)))
        self.k_choices = k_choices
        self.lp = lp
        self.vocab_size = vocab_size if vocab_size is not None else reader.manifest.geometry.vocab_size

    def __len__(self) -> int:
        return len(self.reader)

    def epoch(self, n: int) -> ScmdDataset:
        """The same corpus at another epoch. A NEW object, because an epoch is not a mutation.

        Rebinding `self.spec.epoch` in place would make the dataset's contents depend on when a
        worker read it — the exact hazard `__getitem__`'s purity exists to remove.
        """
        return ScmdDataset(self.reader, pools=self.pools, slot_tokens=self.slot_tokens,
                           deps_by_decl=self.deps_by_decl, names=self.names,
                           hard_by_decl=self.hard_by_decl,
                           spec=EpochSpec(self.spec.run_seed, n, self.spec.n_epochs),
                           ablation=self.ablation, lp=self.lp, vocab_size=self.vocab_size,
                           tokenizer=self.tokenizer, k_choices=self.k_choices)

    def without_k_choices(self) -> ScmdDataset:
        """The same corpus and epoch at the headline `U{8,16,32,64}`. What a held-out view reads."""
        if self.k_choices is None:
            return self
        return ScmdDataset(self.reader, pools=self.pools, slot_tokens=self.slot_tokens,
                           deps_by_decl=self.deps_by_decl, names=self.names,
                           hard_by_decl=self.hard_by_decl, spec=self.spec,
                           ablation=self.ablation, lp=self.lp, vocab_size=self.vocab_size,
                           tokenizer=self.tokenizer, k_choices=None)

    def deps_of(self, ex: Mapping[str, Any]) -> list[str]:
        """An example's gold BASE, the one definition `__getitem__` and a K-bucketed stream's
        `final_k` both read (a second copy would group a stream by one `K` and pad to another).

        A v5d VIEW carries its gold BASE by database id in the shard (`gold.u16`), and its target's
        id in `prov`. Those are the keys, as strings, everywhere the name-keyed machinery meets
        them: the deps, the distractor ban set and the sibling lookup. No live artifact is joined
        by name, which is corpus_v5c's FR-1 (a duplicated name handing a row another
        declaration's deps) made impossible rather than detected."""
        if ex.get("gold") is not None:
            return [str(c) for c in ex["gold"]]
        return list(self.deps_by_decl.get(ex["decl"], ()))

    def __getitem__(self, i: int) -> Assembled:
        ex = self.reader.example(i)
        decl = ex["decl"]
        target_key = None
        ex["deps"] = self.deps_of(ex)
        if ex.get("gold") is not None:
            target_key = str(ex["const_id"])
        k: int | None = None
        if self.ablation is not None:
            from scmd.data.shard import Example
            # The reader's CAPABILITY (spans is None vs a list) must survive the round trip
            # through `Example`, whose `spans` field cannot hold None — so it is remembered here
            # and re-applied after. `DepsRemoved` returns `spans=()` (the rewrite shifts every
            # position), which correctly reads back as "capability, zero spans".
            had_spans = ex["spans"] is not None
            e = Example(decl=decl, target=ex["target"], proof=ex["proof"],
                        premises=ex["premises"], deps=ex["deps"], spans=ex["spans"] or ())
            if self.tokenizer is None and _needs_tokenizer(self.ablation):
                raise DatasetError(
                    f"{type(self.ablation).__name__} rewrites premise TEXT and this dataset was "
                    "built with tokenizer=None. Pass `tokenizer=` — `ShardSource.from_host` has "
                    "one already. Running it without would silently produce the UNABLATED arm, "
                    "which is the defect `gold_only` shipped with for the life of the project.")
            e = self.ablation.apply(e, tokenizer=self.tokenizer, vocab_size=self.vocab_size)
            ex = {"decl": e.decl, "target": e.target, "proof": e.proof,
                  "premises": e.premises, "deps": list(e.deps),
                  "spans": list(e.spans) if had_spans else None}
        if target_key is not None:
            ex["target_key"] = target_key
            # THE ARITY THE ABLATION ASKS FOR, IF IT ASKS — and it is asked of the POST-`apply`
            # example, which is what `assemble` will see. `assemble`'s `k` "overrides the draw, for
            # the ablations that hold arity fixed", and nothing here passed it: `gold_only`, whose
            # whole definition is "no distractors", drew the same K ~ U{8,16,32,64} slate as its
            # control and was indistinguishable from it in every run this project has ever made.
            # `getattr` rather than a method on the protocol, because three of the four ablations
            # have no arity to state and should not have to say so.
            over = getattr(self.ablation, "k_override", None)
            if over is not None:
                k = over(e)
        if k is None and self.k_choices is not None:
            k = choose_k(self.spec.run_seed, self.spec.epoch, i, self.k_choices)
        return assemble(ex, pools=self.pools, slot_tokens=self.slot_tokens,
                        vocab_size=self.vocab_size, names=self.names,
                        hard=self.hard_by_decl.get(decl, ()),
                        progress=self.spec.progress, seed=self.spec.run_seed,
                        epoch=self.spec.epoch, example_id=i, k=k, lp=self.lp)

    def torch_dataset(self) -> Any:
        """A `torch.utils.data.Dataset` view, for hosts that have torch."""
        from torch.utils.data import Dataset

        outer = self

        class _D(Dataset):
            def __len__(self) -> int:
                return len(outer)

            def __getitem__(self, i: int) -> Assembled:
                return outer[i]

        return _D()


def build_slot_tokens(premise_rests: Mapping[str, str], tokenizer: Any, *,
                      lp: int = LP, name_lp: int = NAME_LP) -> dict[str, list[int]]:
    """Tokenise every possible slot's REST ONCE. The §7 v1.2 amendment, as a function.

    `premise_rests` maps a premise to `scmd.data.premise.premise_rest(...)` — the slot rendering
    minus its leading name — because since S8b the name is randomised per example and is prepended
    at assembly from `scmd.data.names`. Truncation to `lp - name_lp` happens here rather than per
    epoch: it is a property of the slot, not of the instance, and reserving the name budget at this
    layer is what makes `name + rest` fit `Lp` by construction.

    Encoding is a CONTINUATION (`scmd.tok.align.encode_continuation`), not a fragment: the codec
    prepends a LEAD space to a fragment, and here that space belongs to the name.

    The `bank` parameter is gone since S8b. It tokenised near-miss mutants from their `slot_text`,
    because a mutant name is in no environment and `premise_text` could not contain it; the tier is
    withdrawn, so every slot key is now an ordinary premise name.
    """
    from scmd.tok.align import encode_continuation

    budget = lp - name_lp
    return {n: encode_continuation(tokenizer, r)[:budget] for n, r in premise_rests.items()}


def collate(batch: Sequence[Assembled], *, pad_id: int, k_max: int = K_MAX, lp: int = LP,
            lt: int = LT, ly: int = LY, dep_index: Mapping[str, Any] | None = None,
            sig_index: Mapping[str, Any] | None = None,
            vocab_size: int | None = None, k_bucket: bool = False) -> dict[str, Any]:
    """Pad a batch to the fixed geometry and mark what is real.

    Five arrays and two masks. `premise_mask` is the one GAP-M3-001 is about: slots past this
    example's `K` are padding, and a mean-pool that includes them is pooling noise — at `K = 8`,
    87% of the slots. `premise_len` is kept beside the mask because a masked mean needs the count
    and recomputing it from the mask is the kind of thing that silently disagrees.

    THE DEFAULTS ARE THE PRE-v5e SHARD GEOMETRY (`schemas.K_MAX = 64`, `LT = 128`) and they stay
    so: every pre-v5e batch is pinned by them bit for bit. A corpus v5e batch never comes through
    here — `scmd.train.v5e` collates through the view's `collate_v5e` AT THE MODEL TIER'S geometry
    (`Lt` 256, `k_max` 128), passed explicitly, never defaulted.

    `k_bucket` (ported from 13dfd81's bucketing half): the premise axis is the batch's largest
    DRAWN `K`, not `k_max`. Every slot past an example's own `K` is masked and its pointer logit is
    `-inf`, so the columns dropped carry exactly zero softmax mass — the loss is the same function
    over fewer `<pad>` slots.
    """
    import numpy as np

    n = len(batch)
    if k_bucket:
        # The two channels are indexed at `k_max + 1` and are not bucketed; refusing is cheaper than
        # a shape the GNN/sig tiers were never measured at.
        if dep_index is not None or sig_index is not None:
            raise ValueError("k_bucket is not defined for the slot_adj / slot_sig channels")
        k_max = max([int(a.k) for a in batch] + [1])
    target = np.full((n, lt), pad_id, dtype=np.int32)
    proof = np.full((n, ly), pad_id, dtype=np.int32)
    prem = np.full((n, k_max, lp), pad_id, dtype=np.int32)
    prem_len = np.zeros((n, k_max), dtype=np.int32)
    prem_mask = np.zeros((n, k_max), dtype=bool)
    tgt_mask = np.zeros((n, lt), dtype=bool)
    proof_mask = np.zeros((n, ly), dtype=bool)
    ks = np.zeros((n,), dtype=np.int32)

    for b, a in enumerate(batch):
        if vocab_size is not None:
            # corpus_v5c: a pointer must name one of THIS example's real slots. Checked here, on the
            # CPU, per example: the encoder can only see the batch's padded K, and a pointer into a
            # padded slot of a shorter example would gather a zero vector with nothing raised —
            # while a data-dependent check on the device would be a graph break (`ScmdConfig.
            # target_pointers`). The proof gets the same check because it costs nothing here.
            n_real = min(len(a.premises), k_max)
            for part, ids in (("target", a.target), ("proof", a.proof)):
                for x in ids:
                    if x >= vocab_size and x - vocab_size >= n_real:
                        raise ValueError(
                            f"{a.decl}: {part} points at slot {x - vocab_size} but this example "
                            f"has {n_real} real slots — an assembly that did not remap the "
                            f"{part} (scmd.data.assemble) or a batch built for another K")
        t, p = list(a.target)[:lt], list(a.proof)[:ly]
        target[b, :len(t)] = t
        tgt_mask[b, :len(t)] = True
        proof[b, :len(p)] = p
        proof_mask[b, :len(p)] = True
        ks[b] = a.k
        for s, toks in enumerate(a.premises[:k_max]):
            toks = list(toks)[:lp]
            prem[b, s, :len(toks)] = toks
            prem_len[b, s] = len(toks)
            prem_mask[b, s] = True
    out = {"target": target, "target_mask": tgt_mask, "proof": proof, "proof_mask": proof_mask,
           "premise": prem, "premise_len": prem_len, "premise_mask": prem_mask, "k": ks,
           "decls": [a.decl for a in batch]}
    # S25: the `spans` key is shipped on CAPABILITY, not content — every row of a spans-bearing
    # shard carries a list (possibly empty), every row of a pre-S25 shard carries None, and a
    # batch mixes the two only if someone concatenates readers, which nothing does. A key-less
    # batch is what keeps `MdlmObjective`'s `p_tac > 0` refusal live for corpus_v2; an all-empty
    # batch (`[[], …]`) is a term-proof batch `corrupt` handles row-wise. The value is plain
    # lists of pairs — exactly what `scmd.model.objective.batch_spans` consumes — and it must
    # NEVER reach torch's `default_collate`, which would zip it (the GAP-M5-011 prefetcher note
    # in `torch_collate`).
    if all(a.spans is not None for a in batch):
        out["spans"] = [[(int(s), int(e)) for s, e in a.spans] for a in batch]
    # S30: the two run-time channels, shipped on CAPABILITY exactly like `spans` — no index, no
    # key, so every pre-S30 golden stays byte-stable and a `set`-encoder run never carries a
    # channel it would be an error to receive (`Scmd.encode` refuses both ways). Computed here and
    # not in the shard because the slate is re-drawn per epoch; keyed by the REAL names, which the
    # model never sees — `slot_adj` is library structure, `slot_sig` is the statements' own
    # signatures. Node 0 is the target: edgeless in `slot_adj` (the leakage rule — see
    # `scmd.data.depgraph`), its own atoms in `slot_sig`.
    if dep_index is not None:
        from scmd.data.depgraph import slot_adjacency
        out["slot_adj"] = np.stack([
            slot_adjacency(a.decl, a.names, dep_index, k_max=k_max) for a in batch])
    if sig_index is not None:
        from scmd.data.depgraph import slot_sig_ids
        out["slot_sig"] = np.stack([
            slot_sig_ids(a.decl, a.names, sig_index, k_max=k_max) for a in batch])
    return out


#: The golden batch's coordinates. Fixed here rather than passed in, because the artifact's whole
#: value is that regenerating it is not a choice: a `batch_golden.npz` built from a different seed
#: or a different slice is a different batch that happens to have the same name.
GOLDEN_SEED: Final[int] = 0
GOLDEN_EPOCH: Final[int] = 7
GOLDEN_INDICES: Final[tuple[int, ...]] = (0, 1, 2, 3, 5, 8, 13, 21)


def golden_batch(reader: Any, **kw: Any) -> dict[str, Any]:
    """The committed batch, assembled at a pinned `(seed, epoch, indices)`.

    S8 asks for `batch_golden.npz` committed, and the reason is that every property this module has
    — the shuffle, the relabel, the padding, the mask — is a property of an ARRAY, and an array is
    the one thing a test can compare exactly. A golden file catches a change; the arithmetic tests
    beside it say whether the change was right. Neither replaces the other.

    Epoch 7 rather than 0 because epoch 0 is the curriculum's START, and a golden batch taken at an
    endpoint pins the one point every off-by-one in `epoch_progress` agrees on. (Under the v1.1
    four-tier mixture there was a second reason — epoch 0 held `near_miss` at 0.00, so it exercised
    three tiers instead of four. That tier is withdrawn; the coordinate does not move, because
    moving a pinned coordinate to match a change is what pinning it was meant to prevent.)
    """
    ds = ScmdDataset(reader, spec=EpochSpec(GOLDEN_SEED, GOLDEN_EPOCH), **kw)
    return collate([ds[i] for i in GOLDEN_INDICES], pad_id=0)


def write_golden(path: Any, batch: Mapping[str, Any]) -> Any:
    """`np.savez_compressed`, with the decl list as a string array so the file is self-describing."""
    import numpy as np

    from pathlib import Path

    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    out = dict(batch)
    # S25: a ragged `spans` key cannot go through a bare `np.asarray` (it would build an object
    # array on some shapes and crash on others). The golden reader is corpus_v2, so today the key
    # never appears and `batch_golden.npz` is byte-stable across S25; the flat-pairs + offsets
    # encoding below is for the day a spans-bearing golden is pinned, so that day is a decision
    # and not a crash.
    spans = out.pop("spans", None)
    if spans is not None:
        flat: list[int] = []
        offs: list[int] = [0]
        for row in spans:
            for s, e in row:
                flat.extend((int(s), int(e)))
            offs.append(len(flat))
        out["spans_flat"] = np.asarray(flat, dtype=np.int32)
        out["spans_off"] = np.asarray(offs, dtype=np.int64)
    np.savez_compressed(p, **{k: (np.asarray(v) if k != "decls" else np.asarray(v, dtype=object))
                              for k, v in out.items()})
    return p


def torch_collate(batch: Sequence[Assembled], **kw: Any) -> dict[str, Any]:
    """`collate` with the arrays handed to torch. Import-local so `scmd.data` stays torch-free.

    **THE ID ARRAYS ARE PROMOTED TO int64 HERE, AND THIS IS THE SEAM WHERE THAT BELONGS.** `collate`
    stores ids as `int32`, which is the right size for a 192,836 x 64 x 80 premise array and is
    `scmd.data`'s choice to make. torch is not so free: `F.cross_entropy` has no integer kernel below
    64 bits and dies with *"nll_loss_forward_no_reduce_cuda_kernel_index not implemented for
    'Int'"*. Embedding lookups accept `int32`, so a forward pass runs and only the LOSS fails —
    which is why this survived every unit test: `scmd.train.run.SyntheticSource` builds torch
    tensors directly and hands the loop `int64`, so the whole M5 suite exercises a dtype the real
    corpus never produces. GAP-M5-009 predicted exactly this shape ("a wrong keyword, a renamed
    helper, a missing artifact — but it surfaces at run launch on node1"); found at S16's pre-flight,
    12 steps into a run whose full length is 7.6 hours.

    Masks stay `bool`. Only the integer arrays move, and `int64` is what every torch op that INDEXES
    with them requires.

    The `spans` key (S25) is a plain list of pair-lists and passes through UNTOUCHED — lists lack
    `.dtype`. A future `DataLoader` prefetcher (GAP-M5-011's deferred fix) must keep it away from
    torch's `default_collate`, which would zip the rows into tensors of the wrong shape;
    `batch_spans` at the objective is the one consumer and it wants the lists.
    """
    import torch

    out = collate(batch, **kw)

    def to_torch(v: Any) -> Any:
        if not hasattr(v, "dtype"):
            return v
        t = torch.from_numpy(v)
        return t.long() if t.dtype in (torch.int8, torch.int16, torch.int32) else t

    return {k: to_torch(v) for k, v in out.items()}
