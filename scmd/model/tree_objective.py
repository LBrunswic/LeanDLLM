"""The code-tree objectives: frontier-weighted masked cross-entropy over a node canvas, and its causal
pre-order control (`doc/tree-train/workload-2026-10-12.md` §3, D13, D14).

WHAT IS COMPUTED, AND WHERE THE RANDOMNESS LIVES
────────────────────────────────────────────────
The training state — an order ideal S of the gold tree, drawn by running a frontier policy π for
m ~ U{0…n−1} steps — is drawn in the COLLATE, per example, by `scmd.data.tree.canvas.draw_arrays`
under `canvas.state_rng(seed, epoch, i)` (a `derive` stream, like assemble2's `v5e/*`). The batch
therefore arrives with its canvas, its scored holes (`target_id`) and their weights `n·π(v|S)`
(`weight`) already fixed, and `TreeMdlmObjective.terms` draws NOTHING: it is a pure function of
`(model, batch)`. That is what makes `[S11]`'s bitwise resume a property of the data path alone,
and it is why `seed` here is only carried (`state_rng` reads it) — never a generator this module
advances. MdlmObjective draws its corruption itself (objective.py:474) because a flat mask needs
no gold structure; a tree state does, and the gold tree exists only in the data worker.

    E_S[ Σ_{v∈A(S)} n·π(v|S)·ℓ_v ]  =  Σ_v ℓ_v        for a context-independent ℓ, ANY π

`tests/unit/test_tree_canvas.py` checks this exactly by enumeration and by Monte Carlo, with three
negative controls that must fail; `tests/unit/test_tree_objective.py` checks it through THIS class
on a stub model, so the identity is on the shipped path, not on a re-derivation of it.

THE CONTRACT WITH `objective.py`
────────────────────────────────
`terms(model, batch) -> objective.LossTerms`, the type M5's loop consumes unchanged:

* `loss_sum = Σ w·ce` over the scored holes, GATHERED before the cross-entropy (objective.py's
  module docstring: a multiply would let a non-finite unscored row reach the sum);
* `denom = Σ w`, which is Σ_examples n exactly (the weights of one state sum to n) — so
  `loss_sum / denom` is the per-DECISION NELBO and accumulation over unequal micro-batches is exact;
* `bucket_sums` by the example's masked fraction `tree_t = (n − m)/n` when the collate ships it
  (`draw_arrays` does), zeros otherwise;
* `ptr_pred_n` / `ptr_gold_n` over the scored rows AFTER the legality mask (D18: the unmasked argmax
  is ~5× wrong in tree mode, because most scored holes are constructor or local slots where a
  pointer is illegal). Both counts are taken on the same rows, so R9's pred/gold ratio is the ratio
  at pointer-legal holes, as D18 states it; their denominator `n_masked` is all scored holes.

The legality mask (D10, `canvas.legal_mask`) is applied to the gathered rows only. A scored gold the
mask forbids is REFUSED by default: D10 forbids gold in 0 train rows by construction, so one arriving
here is a data bug, and a silent `-inf` would make the loss infinite or — with the gold unmasked
quietly — hide the bug. `illegal_gold="unmask"` exists for held-out scoring (0.14% of the pool, D10).
With render-safe tables (`canvas.legal_tables(leaf_cats=…)`, D27 — what `scmd.train.tree.TreeSource`
builds, the sampler's own) the leaf-category keys are carried to the mask with the D10 ones, so the
loss is normalised over the ids the sampler may draw.

THE TWO ARMS
────────────
* `TreeMdlmObjective` — bidirectional decoder (`causal=False`); π ∈ {`frontier`, `extension`}.
  `preorder` is refused here (proposal-arch §1: "A non-causal `preorder` is refused, so that K8
  means one thing") — it is `TreeArObjective`.
* `TreeArObjective` — the K8 control: `causal=True`, the FULLY revealed gold canvas in pre-order
  (`canvas.ar_arrays`), every decision scored once at weight 1. The canvas ids are shifted right by
  one (`bos_id` at position 0), exactly as `ArObjective` builds `y_in` (objective.py:628), while the
  structural features stay at their own positions: position v reads its own node's structure and the
  content of every node before it in pre-order — which is precisely the `preorder` state in which v
  is the next decision, so the sampler's `preorder` policy mirrors it by building the same shifted
  canvas over its partial tree.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

import torch
from torch import Tensor

from scmd.common.schemas import MASK_ID, PROOF_ID
from scmd.data.tree import canvas as _canvas
from scmd.data.tree.types import POLICIES, TREE_BATCH_KEYS, TreeLayout
from scmd.model.objective import (LossTerms, ObjectiveError, _ce_from_gathered,
                                  _terms_from_positions, encode_batch, require_arm)

#: What `illegal_gold` may say: refuse the batch, or lift the mask at the gold column (held-out).
ILLEGAL_GOLD: Final[tuple[str, ...]] = ("raise", "unmask")


def encode_tree_batch(model: Any, batch: Mapping[str, Any]) -> Any:
    """`objective.encode_batch` on a tree batch: the SAME encoder call, with the node canvas standing
    in for `proof` — which `encode_batch` reads only for its presence check and, under `slot_pack`,
    for the cross-attention query length, which in tree mode is `Ln` (proposal-graph §1)."""
    view = dict(batch)
    view["proof"] = batch["canvas"]
    return encode_batch(model, view)


def _require_tree_keys(batch: Mapping[str, Any]) -> None:
    missing = [k for k in TREE_BATCH_KEYS if k not in batch]
    if missing:
        raise ObjectiveError(f"tree batch is missing {missing}; `canvas.draw_arrays` / "
                             "`canvas.ar_arrays` produce every one of `types.TREE_BATCH_KEYS`")


#: `canvas.legal_tables`' D10 keys, and the render-safe leaf-category keys it adds with `leaf_cats`
#: (`canvas.legal_mask` reads the latter when present). The objective carries both (D27).
D10_KEYS: Final[tuple[str, ...]] = ("allowed_cons", "allowed_leaf", "token_class", "const_class")
LEAF_CAT_KEYS: Final[tuple[str, ...]] = ("leaf_cat", "cat_token", "cat_const")


class _TreeBase:
    def __init__(self, *, layout: TreeLayout, tables: Mapping[str, Any], mask_id: int,
                 illegal_gold: str) -> None:
        if illegal_gold not in ILLEGAL_GOLD:
            raise ObjectiveError(f"illegal_gold {illegal_gold!r} must be one of {ILLEGAL_GOLD}")
        for key in D10_KEYS:
            if key not in tables:
                raise ObjectiveError(f"legality tables are missing {key!r} (`canvas.legal_tables`)")
        have = [key for key in LEAF_CAT_KEYS if key in tables]
        if have and len(have) != len(LEAF_CAT_KEYS):
            raise ObjectiveError(f"legality tables carry leaf-category keys {have} but not all of "
                                 f"{LEAF_CAT_KEYS} (`canvas.legal_tables(leaf_cats=…)`)")
        self.layout = layout
        self.tables = tables
        self.mask_id = int(mask_id)
        self.illegal_gold = str(illegal_gold)

    def _scored(self, model: Any, batch: Mapping[str, Any], logits: Tensor,
                weight: Tensor) -> tuple[Tensor, Tensor, Tensor, Tensor, tuple[int, int]]:
        """The one gather: `(losses, weights, scored mask, flat index, ptr counts)` over the
        positions with weight > 0, after the legality mask."""
        k = int(batch["premise"].shape[1])
        lay = self.layout
        width = lay.v_out + k + lay.n_cons
        if logits.dim() != 3 or int(logits.shape[-1]) != width:
            raise ObjectiveError(
                f"decode_tree returned {tuple(logits.shape)}; the tree output space is "
                f"(B, Ln, V_out + K + n_cons) = (…, {lay.v_out} + {k} + {lay.n_cons} = {width})")
        target = batch["target_id"].to(logits.device)
        if tuple(target.shape) != tuple(logits.shape[:2]):
            raise ObjectiveError(f"target_id {tuple(target.shape)} does not match the logits' "
                                 f"canvas {tuple(logits.shape[:2])}")
        w = weight.to(logits.device)
        scored = w > 0
        if bool(((target >= 0) != scored).any()):
            raise ObjectiveError("target_id and weight disagree on which positions are scored: a "
                                 "scored position needs both a gold and a positive weight")
        sel = scored.reshape(-1)
        flat = logits.reshape(-1, width)[sel]
        gold = target.reshape(-1)[sel]
        ws = w.reshape(-1)[sel].to(torch.float32)
        slot = batch["slot"].to(logits.device).reshape(-1)[sel]
        # D27: the leaf-category keys travel with the D10 ones. Filtering to the four D10 keys (as
        # this did before D27) silently trained a render-safe source under D10's WIDE mask.
        tables = {key: val.to(logits.device) for key, val in self.tables.items()
                  if key in D10_KEYS + LEAF_CAT_KEYS}
        legal = _canvas.legal_mask(slot, tables, lay, k)
        if flat.shape[0]:
            rows = torch.arange(flat.shape[0], device=flat.device)
            ok = legal[rows, gold]
            if not bool(ok.all()):
                bad = int((~ok).sum())
                if self.illegal_gold == "raise":
                    raise ObjectiveError(
                        f"{bad} scored gold id(s) are forbidden by the legality mask at their slot "
                        "(D10 forbids gold in 0 train rows by construction — this is a data or "
                        "vocabulary bug; pass illegal_gold='unmask' only for held-out scoring)")
                legal = legal.clone()
                legal[rows, gold] = True
        masked = flat.float().masked_fill(~legal, float("-inf"))
        losses = _ce_from_gathered(masked, gold)
        ptr = (0, 0)
        if flat.shape[0]:
            pred = masked.argmax(-1)
            lo, hi = lay.v_out, lay.v_out + k
            counts = torch.stack([((pred >= lo) & (pred < hi)).sum(),
                                  ((gold >= lo) & (gold < hi)).sum()]).detach().tolist()
            ptr = (int(counts[0]), int(counts[1]))
        return losses, ws, scored, sel, ptr


class TreeMdlmObjective(_TreeBase):
    """Frontier-weighted masked CE over the node canvas (D14). Pure function of `(model, batch)`."""

    def __init__(self, *, layout: TreeLayout, tables: Mapping[str, Any], policy: str = "frontier",
                 seed: int = 0, mask_id: int = MASK_ID, illegal_gold: str = "raise") -> None:
        super().__init__(layout=layout, tables=tables, mask_id=mask_id, illegal_gold=illegal_gold)
        if policy not in POLICIES:
            raise ObjectiveError(f"policy {policy!r} must be one of {POLICIES}")
        if policy == "preorder":
            raise ObjectiveError(
                "policy 'preorder' is the TreeAr control and is trained causally in one pass by "
                "TreeArObjective; a non-causal 'preorder' arm is refused so K8 means one thing "
                "(proposal-arch §1)")
        self.policy = str(policy)
        #: the run seed `canvas.state_rng(seed, epoch, i)` derives each example's state from. Carried,
        #: never drawn from here (module docstring).
        self.seed = int(seed)

    def state_rng(self, epoch: int, i: int):
        """The stream the collate must draw example `i`'s state from at `epoch`."""
        return _canvas.state_rng(self.seed, epoch, i)

    def terms(self, model: Any, batch: Mapping[str, Any]) -> LossTerms:
        require_arm(model, causal=False, who="TreeMdlmObjective")
        _require_tree_keys(batch)
        if "tree_policy" in batch:
            got = torch.as_tensor(batch["tree_policy"]).reshape(-1)
            want = POLICIES.index(self.policy)
            if bool((got != want).any()):
                raise ObjectiveError(
                    f"the batch was drawn under policy {[POLICIES[int(g)] for g in got.unique()]} "
                    f"and this objective weights by {self.policy!r}: forward π ≠ weight π is "
                    "exactly the estimator's first negative control — the loss would be biased")
        canvas = batch["canvas"]
        weight = batch["weight"]
        hole = canvas == self.mask_id
        leak = (weight.to(hole.device) > 0) & ~hole
        if bool(leak.any()):
            raise ObjectiveError(
                f"{int(leak.sum())} scored position(s) are not holes (canvas != mask_id): the model "
                "would read the gold it is scored on")
        enc = encode_tree_batch(model, batch)
        logits = model.decode_tree(enc, batch)
        losses, ws, scored, sel, ptr = self._scored(model, batch, logits, weight)
        t_pos = None
        if "tree_t" in batch:
            t_ex = torch.as_tensor(batch["tree_t"], dtype=torch.float32, device=logits.device)
            # (n−m)/n ∈ (0, 1]; nudge the m = 0 row from 1.0 into the last bucket's half-open range
            t_pos = t_ex.clamp(max=1.0 - 1e-6).unsqueeze(1).expand(scored.shape).reshape(-1)[sel]
        return _terms_from_positions(losses, ws, t_pos, ptr_counts=ptr,
                                     n_examples=int(canvas.shape[0]))

    __call__ = terms


class TreeArObjective(_TreeBase):
    """The K8 control: causal, one pass over the full gold canvas in pre-order, each decision once."""

    def __init__(self, *, layout: TreeLayout, tables: Mapping[str, Any], bos_id: int = PROOF_ID,
                 mask_id: int = MASK_ID, illegal_gold: str = "raise") -> None:
        super().__init__(layout=layout, tables=tables, mask_id=mask_id, illegal_gold=illegal_gold)
        self.bos_id = int(bos_id)
        self.policy = "preorder"

    def shifted(self, batch: Mapping[str, Any]) -> dict[str, Any]:
        """The batch the causal decoder reads: `canvas` shifted right by one, `bos_id` first; every
        structural key unchanged. Position p's input id is then node (p−1)'s content, so under a
        causal mask no position reads its own gold."""
        canvas = batch["canvas"]
        bos = torch.full((canvas.shape[0], 1), self.bos_id, dtype=canvas.dtype,
                         device=canvas.device)
        out = dict(batch)
        out["canvas"] = torch.cat([bos, canvas[:, :-1]], dim=1)
        return out

    def terms(self, model: Any, batch: Mapping[str, Any]) -> LossTerms:
        require_arm(model, causal=True, who="TreeArObjective")
        _require_tree_keys(batch)
        canvas = batch["canvas"]
        holes = (canvas == self.mask_id) & batch["canvas_mask"].to(canvas.device)
        if bool(holes.any()):
            raise ObjectiveError(
                f"TreeArObjective reads the FULLY revealed gold canvas (`canvas.ar_arrays`) and this "
                f"batch has {int(holes.sum())} hole(s) — an MDLM state handed to the AR arm")
        weight = batch["weight"]
        w = weight.to(torch.float32)
        if bool(((w != 0) & (w != 1)).any()):
            raise ObjectiveError("TreeAr scores every decision once at weight 1; this batch carries "
                                 "other weights (an MDLM state?)")
        shifted = self.shifted(batch)
        enc = encode_tree_batch(model, shifted)
        logits = model.decode_tree(enc, shifted)
        losses, ws, _scored, _sel, ptr = self._scored(model, batch, logits, weight)
        return _terms_from_positions(losses, ws, None, ptr_counts=ptr,
                                     n_examples=int(canvas.shape[0]))

    __call__ = terms


__all__ = ["ILLEGAL_GOLD", "TreeArObjective", "TreeMdlmObjective", "encode_tree_batch"]
