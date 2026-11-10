"""The SCMD model: TARGET + `BASE` -> a joint distribution over `[vocab ; K pointers]` per proof slot.

WHAT THIS ASSEMBLES, AND WHERE EACH PIECE'S ARGUMENT LIVES
──────────────────────────────────────────────────────────
`layers.py` holds the attention that respects padding, `encoder.py` the weight-shared set encoder,
`heads.py` the pointer head and the two hard rules on the output logits. This file is the wiring, the
frozen configuration of the two tiers §5.4 names, and the three properties that are *about the whole
model* rather than about any part of it:

  * **`causal` is the only structural difference between the arms** (`plan/P4-model/caveats.md` §5).
    Not a different class, not a subclass, not a flag that also switches an embedding: one boolean
    that reaches exactly one place — `DecoderLayer`'s self-attention mask. `xue2025anyorder`'s
    finding is that the AR/MDM comparison is *architecturally confounded* unless the arms are matched
    this tightly, so §9's entire result rests on `scmd.n_params() == ar.n_params()` being checkable.
  * **No parameter may have a `K`-sized axis** (fix 5). `k_axis_offenders` walks
    `named_parameters()` and `named_buffers()` reflectively. A `K`-indexed parameter trains fine at
    `K = 64` and silently breaks at `K = 8`, and it is invisible in a forward pass — the shapes still
    broadcast, the loss still falls, and padding invariance is simply gone.
  * **R9's init is measured, not assumed** (fix 6). See below.

THE PARAMETER COUNTS MOVED, AND THE PLAN SAID THEY WOULD
────────────────────────────────────────────────────────
The skeleton measured 46.95 M / 144.76 M; `[S9.thresholds]` pre-registers 47.0 / 144.8 ± 1.5 and
says of fix 4: "`ptr_in` adds d²; the delta must be explained in the report". Two things were added,
both disclosed:

    pilot-40M   46,952,448 -> 47,215,616   (+263,168)   ptr_in 262,144 + enc final norm 1,024
    main-150M  144,761,856 -> 145,353,216  (+591,360)   ptr_in 589,824 + enc final norm 1,536

`ptr_in` is fix 4 and was priced in advance. The encoder's final `LayerNorm` was NOT in the six
fixes: it is `2·d` parameters, it is the standard completion of a pre-norm stack, and the reason it
is here is fix 6 — without it the pooled premise vector's scale is a function of `n_enc`, so the R9
init band would be a property of encoder depth rather than of the head. It is called out as a
seventh, smaller deviation in the report rather than folded into fix 4's delta, and
`ScmdConfig.enc_final_norm` can turn it off so the skeleton's exact geometry stays reachable.
`ScmdConfig.expected_params()` states the whole count as a formula, so an accidental parameter shows
up as a mismatch rather than as a number nobody recomputes.

R9: WHY THE POINTER INIT IS SOLVED ON A FORWARD PASS, AND WHAT THE SOLVE COST TO GET RIGHT
──────────────────────────────────────────────────────────────────────────────────────────
Nothing balances `V` tied-embedding logits against `K` bilinear pointer logits at init, and
`[S9.thresholds]` bands BOTH the resulting mass (`[0.5, 2.0] x K/(V+K)`) and the argmax rate
(`[2e-4, 0.30]`). Neither can be read off the layer shapes, so construction runs ONE forward pass on
a seeded synthetic batch and solves for two knobs — a scale on `ptr_q` and the scalar
`PointerHead.balance` — against both bands at once (`heads.r9_calibrate`). Two constructions of the
same config give bitwise identical parameters, and `Scmd.r9_calibration` records what the solve did,
including whether it bracketed at all.

**"Bitwise" holds only at a fixed intra-op thread configuration.** The solve reads a float32 forward
pass whose reductions follow the PROCESS's intra-op pool (`torch.set_num_threads`, or the lazily
initialised default). So the solved knobs, and every init built on them, depend on that pool as well
as on `init_seed`. The same `init_seed` is therefore not bitwise across hosts with different core
counts, or across thread settings on one host. Measured for `pilot_v5e` on node1 2026-10-12
(`taskset -c 20-23`, one process, the same seeded build): `balance` -0.0314660191 on the default
pool, -0.0314660319 / -0.0314658652 / -0.0314659754 on 4 / 3 / 2 threads, and -0.0314659216 on one
thread every time **[m]**. That spread is rel ~1e-5, the size of `[S9]`'s fp32 tolerance. This is
why `tests/unit/test_model_tree_inert.py` builds both fingerprints on one thread (`ab3e272`). Its
`pilot_v5e` golden was captured on a multi-thread pool, so the test spends rel 3.5e-6 of its 1e-5
tolerance permanently. A cross-host comparison of a fresh init must pin the thread count on both
sides.

`heads.py` carries the two measurements that shaped it. This file carries the third, which is about
the calibration BATCH rather than about the head: **the argmax rate is an example-level property at
init.** Over 32 fresh pilot examples, the per-example rate has median 0.0000 and maximum 0.1198
**[m]** — the rank-1 common term shifts a whole example's pointer logits together, so an example is
either competitive at most of its positions or at none of them. A one-example calibration therefore
solves against a sample with no across-example variation, and its realised pooled rate lands
anywhere in `[0.0, 0.31]` depending on which example it drew. Four examples cost 1.5 s (pilot) and
4.2 s (main) of CPU per construction and bring the realised pooled rate to 0.00545 and 0.02498, both
inside the band. That is `ScmdConfig.r9_cal_examples`, and it is the one number in this file that
was chosen by measuring the alternatives.

WHAT S10 SHOULD CALL
────────────────────
`encode()` once per example and `decode()` per denoising step. `forward()` is `encode`+`decode` and
exists for the single-shot case; a repair loop that calls it four times re-encodes `BASE` four times
for nothing, and `BASE` is 5,120 of the 5,248 memory positions.

THE TWO SPEED KNOBS, WHY THEY ARE NOT `ScmdConfig` FIELDS, AND WHAT THEY COST
────────────────────────────────────────────────────────────────────────────
`use_flex_cross_attention()` and `compile_model()` are the GPU knowledge base's adopted stack —
`references/gpu/notes/optimizations.md` rows **O-14** and **O-1**, measured together at both tiers
on node1 **[m]**:

                        pilot (micro-32)      main-150M (micro-8)
    baseline            342.27 ms · 0.374     222.70 ms · 0.444
    + compile           287.95   · 0.445      193.52   · 0.511
    + compile + flex    229.09   · 0.559      164.34   · 0.602
    total               1.494x                1.355x

plus **1.66 GB of peak VRAM back** at the pilot tier (21.95 -> 20.29), against a
`peak_vram_gb_max = 24.141` with 8.5% headroom. Both are OFF by default here and off in
`configs/base.toml`; turning them on is `perf.flex_cross_attention` / `perf.compile_model`.

**Neither is a `ScmdConfig` field, deliberately.** `ScmdConfig` is "everything that defines a
model" — it decides the parameter count, the R9 calibration and, through `matched_ar()`, the ONE
field §9's two arms are permitted to differ in. A kernel choice defines no parameter and no value
the model is supposed to compute; putting it in the frozen config would make two runs of the same
architecture look like two architectures, and would put a non-model field next to `causal` in the
dataclass whose whole job is that `causal` is alone there. They are runtime attributes on the
built module instead, set by `scmd.train.run.build_runner` from the resolved config, and matched
across the arms by `MATCHED_FIELDS` rather than by `ScmdConfig` equality.

**They are not free of numerics, and the register says so.** Fusion changes reduction order, so
neither is bitwise-equal to eager and S11's resume test has to be re-run under them. What they do
not change is the data, the sampling, the optimiser or any parameter — which is why
`optimizations.md` §6 puts them first and settles them on `[S16]`'s 20-epoch smoke run rather than
by a bespoke check.

**R9's calibration runs on the DENSE path**, because it happens inside `__init__` and both knobs are
turned on afterwards. That is correct rather than merely convenient: the two paths agree to better
than `[S9]`'s own `perm_rel_err_fp32_max = 1e-5`, and a calibration that depended on which kernel
was compiled would make `test_two_constructions_of_the_same_config_are_bitwise_identical` a
statement about Inductor.

THE TREE DECODER (`ScmdConfig.tree`; `doc/tree-train/workload-2026-10-12.md` D9, D15-D18)
─────────────────────────────────────────────────────────────────────────────────────────
Code-tree training reads the proof as a node CANVAS (`scmd.data.tree.types`'s `TREE_BATCH_KEYS`)
instead of a token block, through `Scmd.decode_tree`. It is a minimal delta on this model, and it is
inert in the strong sense: with `tree = False` (the default) no tree module exists, no RNG is drawn
for one, and `tests/unit/test_model_tree_inert.py` pins `micro_v5e`/`pilot_v5e` against a golden
taken before any of it existed. With it on:

  * `tree_cons` is ONE table, the constructor input row and its tied output row (D16);
    `[V_out + K, V_out + K + n_cons)` are its logits. The structural PE (D17, `tree_pe = "struct"`)
    is `tree_depth` + `tree_child` + the parent's constructor row read through `tree_cons` (0
    parameters) + `tree_slot` + `tree_path`; the comparator `"preorder"` is `pos_dec` at the node's
    pre-order index, clamped at `ly - 1` (D9). `anc_bias` adds a zero-initialised per-layer,
    per-head bias over ancestor-relation buckets.
  * **Every shared parameter is the flat model's, bit for bit, at the same `init_seed`** (D15).
    The tree modules are BUILT after `_init_parameters` and its R9 solve have run, so the sorted-
    name draw and the calibration batch never see them, and they are drawn from their own
    generator, `derive(init_seed, "tree")`. `pos_dec` is always built (D9): it sorts between `nf.*`
    and `ptr.*`, so dropping it would shift every pointer draw. R9 is solved on the flat path as
    before; D18 states R9 for the tree as a report-only figure at legal global-leaf positions,
    which is the objective's measurement and not a construction-time solve.
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Any, Final

import torch
import torch.nn.functional as F
from torch import Tensor, nn

from scmd.common.schemas import K_MAX, LP, LT, LY, MASK_ID, N_SPECIAL, out_dim
from scmd.model.encoder import ANCHORS, ROLE_FIRST_KIND, Encoded, SetEncoder
from scmd.model.heads import (
    PointerHead,
    apply_output_constraints,
    exchangeable_pointer_mass,
    gated_output,
    pointer_argmax_rate,
    pointer_mass,
    r9_calibrate,
    split_ptr_in_ids,
    tree_output,
)
from scmd.model.layers import DecoderLayer, cross_attention_block_mask, flex_attention_ops
from scmd.model.premise_graph import R9_CAL_EDGE_DENSITY, SigBag, resolve as resolve_encoder

#: The smallest role table: the pad row, the target row, and one slot row kind.
_MIN_ROLES: Final[int] = ROLE_FIRST_KIND + 1
#: The R9 calibration batch's index-token shares under `index_pool > 0` — ASSUMED [x], not measured:
#: no v5e view exists yet. A quarter of the non-handle positions of the target and of every slot
#: carry an index token, half naming another slot's constant (anchored) and half one no slot shows
#: (unanchored), plus a rare `<c>`. R9's rule is that the solve must see a state real batches visit
#: (`R9_CAL_EDGE_DENSITY`'s); these put every index path in the batch, and the bands are re-derived
#: on the cst2k view before any run anyway (the tokenizer proposal's Q24).
#: MEASURED 2026-10-07 on view 545a1e67 (RV-03, `tools/measure/v5e_r9_shares.py`, 4,000 train rows per
#: arm): index share 0.176 / 0.142 / 0.171 (none / lean_core / top100), anchored:unanchored ~1:2,
#: `<c>` 0.0. KEPT at 0.25: re-solving R9 at the measured shares moves `scale` 1-2% and `balance`
#: by < 0.007 and lands every arm on the same targets (mass and argmax at the exchangeable point,
#: bracketed) — review §12. Changing it would re-seed every v5e init for no change in the bands.
_CAL_INDEX_SHARE: Final[float] = 0.25
_CAL_OVERFLOW_SHARE: Final[float] = 0.005


#: ══ the tree decoder's constants (workload D2, D8, D17) ═════════════════════════════════════
#: `MAX_DEPTH`, `MAX_CHILD` and `PATH_LEN` are `scmd.data.tree.types`' — the batch is clamped to
#: them — restated as literals because M3 does not import M2 (the `SIG_ATOMS_MAX` rule above);
#: `tests/unit/test_model_tree.py` pins the two copies equal.
TREE_MAX_DEPTH: Final[int] = 64
TREE_MAX_CHILD: Final[int] = 80
TREE_PATH_LEN: Final[int] = 16
#: The path code's per-level alphabet: child index 0…6 each its own code and 7+ one overflow code
#: (a path entry of 0 is "no ancestor at this level" and contributes nothing). A DESIGN CHOICE, not
#: a measurement: `tree_child` already carries the node's own index exactly up to 79, and the path
#: is the coarse shape of the route from the root (`shiv2019treepe`'s stacked branch choices,
#: proposal-arch §1's `8·16 -> d` budget). Stored as a `(PATH_LEN, CODES, d)` table and summed over
#: levels, which IS a bias-free `Linear` over the 16 stacked one-hots, without materialising them —
#: and without a `16·8 = 128`-wide axis, which would equal the v5e `k_max` and trip fix 5.
TREE_PATH_CODES: Final[int] = 8
#: The two decoder PEs of D17: the structural one, and the pre-order comparator.
TREE_PE: Final[tuple[str, ...]] = ("struct", "preorder")
#: `anc_bias`'s relation buckets, computable from the batch's `parent_pos` and `child`:
#: 0 other · 1 self · 2..9 ancestor at distance 1..8 (2 = parent) · 10 ancestor > 8 ·
#: 11..18 descendant at distance 1..8 (11 = child) · 19 descendant > 8 · 20 earlier sibling ·
#: 21 later sibling. proposal-graph §1 lists a 24th, the tactic-chain predecessor, which needs
#: `TreeExample.after` — not in `TREE_BATCH_KEYS`, so not here (reported, not invented).
TREE_N_REL: Final[int] = 22
#: The batch keys `decode_tree` reads (`TREE_BATCH_KEYS` minus the objective's `target_id`/`weight`).
TREE_INPUT_KEYS: Final[tuple[str, ...]] = ("canvas", "canvas_mask", "depth", "child", "parent_cons",
                                           "slot", "path", "parent_pos")
#: The parameters `ScmdConfig.cross_att_init_std` draws: the decoder's cross-attention matrices
#: (`dec.<i>.cross_att.{q,kv,o}.weight`), named by the pattern GAP-M3-006's localisation control
#: scaled (`tests/unit/test_model_dv_smoke.py`). Read in the shared draw (`Scmd._init_parameters`).
CROSS_ATT_PARAM: Final[re.Pattern[str]] = re.compile(r"^dec\.\d+\.cross_att\.")


@dataclass(frozen=True)
class ScmdConfig:
    """Everything that defines a model. Frozen and hashable, so a run config can carry it verbatim.

    `causal` is the AR arm. It is last in the field order and it is the only field §9's matched
    baseline is permitted to differ in — `matched_ar()` is the only supported way to build the other
    arm, and it does exactly `replace(self, causal=True)`.
    """

    vocab_size: int
    d: int
    h: int
    n_enc: int
    n_dec: int
    lt: int = LT
    ly: int = LY
    lp: int = LP
    k_max: int = K_MAX
    #: Truncated-normal-free `N(0, init_std)` on every `Embedding` and bias-free `Linear`. 0.02 is
    #: GPT-2's value and is what the skeleton's counts were produced under; it is named here because
    #: R9's calibration is relative to the vocab logits' scale, which this sets.
    init_std: float = 0.02
    #: The std of the decoder CROSS-ATTENTION matrices (`CROSS_ATT_PARAM`); `None` is `init_std`, which
    #: is every tier but A6's, so their draw is the one it always was. R21 (maintainer, 2026-10-25):
    #: 0.1 on the DV tiers only (`_dv_tier`), closing GAP-M3-006 — at 0.02 the DV toy never learns the
    #: ENTRY (content) pointer, and the block is the cross-attention routing the target's anchor to the
    #: query, a path R9's `(ptr_q, balance)` cannot reach (that control at x5 learned 0.84; a global
    #: init 0.1 learned 0.67). Applied INSIDE the shared sorted-name draw: `normal_` scales one
    #: standard-normal draw, so the generator stream, every other tensor and the global RNG are the
    #: `None` model's bit for bit, and only the values of those matrices (and R9's solve after) move.
    cross_att_init_std: float | None = None
    #: Disclosed deviation from the skeleton — see the module docstring. `False` reproduces its exact
    #: geometry, at the cost of making the R9 band depend on `n_enc`.
    enc_final_norm: bool = True
    #: R9 (fix 6). `False` leaves both knobs neutral and still reports the realised figures.
    r9_calibrate: bool = True
    #: Target pointer MASS as a multiple of `K/(V+K)`. `1.0` is the exchangeable point and the
    #: centre of `[S9.thresholds]`'s `[0.5, 2.0]` band.
    r9_target_ratio: float = 1.0
    #: Target pointer ARGMAX rate as a multiple of `K/(V+K)`, the second pre-registered band. Also
    #: the exchangeable point: at init the pointer half should hold the mass it would hold if the
    #: `V + K` logits were interchangeable, AND win at the rate it would win at.
    r9_target_argmax_ratio: float = 1.0
    #: EXAMPLES in the calibration batch, not positions. 4 rather than 1, and the reason is measured:
    #: at init the argmax rate is an EXAMPLE-level property, because the rank-1 common term shifts a
    #: whole example's pointer logits at once. Over 32 fresh pilot examples the per-example rate has
    #: median 0.0000 and max 0.1198 **[m]** — so a one-example calibration solves against a sample
    #: that has no across-example variation at all, and the realised pooled rate then lands anywhere
    #: from 0.0 to 0.31. 4 examples costs 1.5 s (pilot) / 4.2 s (main) of CPU per construction and
    #: brings the realised pooled rate to 0.00545 / 0.02498, both inside `[2e-4, 0.30]`.
    r9_cal_examples: int = 4
    #: S30's architecture seam. `"set"` is the shipped model, bit-for-bit — every pre-S30 config
    #: hashes and resumes unchanged, which is why these four fields are defaulted rather than
    #: required. `"gnn_mp"` adds `scmd.model.premise_graph.SlotGraphRefiner` between the encoder
    #: and the pointer head; the legal kinds are `premise_graph.ENCODERS`, pinned by fixture.
    encoder_kind: str = "set"
    #: Message-passing rounds (`gnn_mp` only; a non-zero value under `"set"` is refused — a knob
    #: that silently does nothing is how a mislabeled arm gets into a comparison).
    mp_rounds: int = 0
    #: One weight set reused per round (True) vs per-round weights. Shared is the default: 2 rounds
    #: at pilot width cost +0.79M parameters, +1.67% — "matched to <2%" is the stated contract.
    mp_shared: bool = True
    #: The bag-of-key-symbols channel (`premise_graph.SigBag`) added to the pointer keys.
    sig_bag: bool = False
    #: Rows in the sig-atom embedding, row 0 the pad. Must match the `load_sig_index` vocab the
    #: run resolves, and `check_shard_vocab_contract`'s sibling check at run start enforces it.
    sig_vocab: int = 4096
    #: S34's READOUT seam, and it is a different axis from `sig_bag` above. A sig shard writes the
    #: structural channel as a SUFFIX inside the slot's own `Lp` budget, and `SetEncoder` then pools
    #: the whole slot with one masked mean — so the channel is averaged into the text rather than
    #: read beside it. Measured from the shipped shards, the suffix is 28.9% of a d8 slot's tokens
    #: and 47.0% of a tele slot's. `dual_key` splits the slot at `sig_split_id`, pools each half
    #: separately and CONCATENATES, so the pointer key is `2d` wide and neither half dilutes the
    #: other. `doc/graph-tokenizer-wl.md`'s successor campaign measured the difference on the proxy
    #: task: appended-and-pooled LOSES (-0.0085 MRR), the same symbols read as their own vector WIN
    #: (+0.028 to +0.034, three seeds, both folds, against a null-channel arm).
    dual_key: bool = False
    #: The vocabulary id of the `<sig>` separator; `0` means "not splitting". A CONFIG FIELD and
    #: never an import: `scmd.tok.sigatoms` is M4 and M3 does not import M2/M4 (the `SIG_ATOMS_MAX`
    #: literal in `_calibration_batch` is the same rule), and the id is TOKENIZER-SPECIFIC — 15848
    #: is `▁<sig>` in `ms16ks` and an ordinary unrelated token in `ms16k`/`ms32k`. A literal here
    #: would split every slot at an arbitrary token under another artifact and call it a channel.
    sig_split_id: int = 0
    #: THE ATTRIBUTION CONTROL, and it is a control rather than an arm. Under `null_channel` the
    #: encoder IGNORES the marker: stream A becomes exactly the single-stream arm's flat masked mean
    #: and stream B the learned `no_sig` constant on every slot. Same shard, same tokens, same
    #: steps, same parameter count — `null_channel` deliberately does NOT appear in
    #: `expected_params`, and that absence is the contract — and the init draw is BIT-IDENTICAL to
    #: the real dual arm's, because the shapes and therefore the RNG stream are the same.
    #:
    #: WHAT IT PRICES, stated precisely because it is easy to overclaim. A constant second half
    #: CANCELS in a slot ranking: `ptr_k([text_i ; c])` adds `W_B·c` to every slot's logit alike, so
    #: it cannot move an MRR. `null - tok` is therefore a PLACEBO whose expectation is ~0 under both
    #: hypotheses, not a capacity measurement, and the decision contrast is `dual - null` — same
    #: parameters, same init, differing only in whether the readout splits.
    null_channel: bool = False
    #: corpus_v5c's TARGET POINTERS (maintainer ruling 2, 2026-09-26): the target may carry
    #: `V + slot` ids, embedded through the pointer head's input embedding. A STATIC switch rather than
    #: a data-dependent branch: under the adopted `torch.compile` a `.item()` sync plus a branch on it
    #: is a graph break (or a recompile per branch), and the compile win exists because control flow
    #: is static (GPU KB). No parameter depends on it — the pointer embedding already exists — so
    #: `expected_params` is unchanged. The run guard (`scmd.train.run.check_shard_vocab_contract`)
    #: refuses a model whose flag disagrees with the shard manifest's `extra.target_pointers`.
    target_pointers: bool = False
    #: Seeds parameter init AND the calibration batch, so construction is reproducible end to end.
    init_seed: int = 0
    causal: bool = False
    #: Residual dropout inside each DECODER layer. §8.1 specifies 0.0 encoder / 0.1 decoder; the
    #: decoder half had no implementation at all until 2026-08-09 while `A-provenance.tex` recorded
    #: 0.1 as shipped. Default 0.0 keeps every committed figure and every existing checkpoint exact —
    #: `nn.Dropout(0.0)` is bitwise identity and draws no RNG, so `[S11]`'s bitwise resume holds, and
    #: it carries no parameters, so the count and the `state_dict` keys do not move.
    #:
    #: IT IS A MATCHED FIELD IN SPIRIT AND R4 CANNOT VARY IT PER ARM: `xu2026dataconstrained`
    #: measures the AR-vs-diffusion verdict INVERTING when regularisation is tuned per arm — a sweep
    #: here can price the axis, and adopting a per-arm value is a pre-registration question, not a
    #: tuning one. It is NOT in `scmd.train.run.MATCHED_FIELDS` today, so `matched_pair_diff`
    #: does not catch two arms differing in `optim.dropout_dec`; whether it joins is the
    #: maintainer's call.
    dropout_dec: float = 0.0
    # ── corpus v5e (Phase 6 of the v5e plan; `doc/v5e-model-2026-10-04.md`) ─────────────────────
    #: The four fields below are ADDITIVE: at their defaults every model built before them is built
    #: again bit for bit — the same keys, the same seeded draw, the same R9 solve, the same logits —
    #: and `tests/unit/test_model_v5e_defaults.py` checks that against a golden taken from the code
    #: before they existed, not against itself.
    #:
    #: THE ID LAYOUT THEY DEFINE, static per model (`k_max` slots, `H = index_pool`):
    #:
    #:     [0, V_tok)                    the tokenizer's vocabulary (`vocab_size`)    written, read
    #:     [V_tok, V_out)                core tokens (`n_core`), tied output rows     written, read
    #:     [V_out, V_out + k_max)        pointers, slot j = V_out + j                 the proof only
    #:     [V_out + k_max, … + H)        index tokens η_0 … η_{H-1}                   read only
    #:     V_out + k_max + H             `<c>`, the overflow index                    read only
    #:
    #: The output is a joint softmax over `[0, V_out + K)`. Index tokens and `<c>` live in their own
    #: input table, so no output row can ever name one.
    #:
    #: `n_core`: constants of the D7 arm's named core, each one vocabulary row placed AFTER the
    #: tokenizer's `V_tok` rows inside the tied table. `vocab_size` stays the tokenizer's size — the
    #: three pilot arms differ in this field alone — and `v_out = vocab_size + n_core` is the first
    #: pointer id. Every consumer that reads "the pointer offset" must read `v_out`.
    n_core: int = 0
    #: `H`: index tokens, the per-load handles of constants (D1). 0 is off — no index table, no
    #: `<c>`, no `slot_handle` in the batch (refused if present: a mislabeled arm is worse than a
    #: refused one). At least `k_max`, because every slot carries its own handle.
    index_pool: int = 0
    #: Rows of the ROLE table that replaces the 2-row segment embedding: `ROLE_PAD = 0`,
    #: `ROLE_TARGET = 1`, and the slot row kinds from `ROLE_FIRST_KIND = 2` (`scmd.model.encoder`).
    #: 0 keeps today's `seg` (target / premise) and refuses a `premise_role` in the batch.
    n_roles: int = 0
    #: How an index token is told WHICH slot, if any, shows its constant. `"none"`: `IDX[h]` only.
    #: `"late"`: after the slot pass, the handle table `T[b, h] = ptr_in(pooled[b, j])` (or the
    #: learned `U` for a handle no slot carries) is added at every index-token position of the slot
    #: memory and embedded into the target. See `scmd.model.encoder.SetEncoder`.
    anchor: str = "none"
    # ── corpus v5e geometry (doc/v5e-review-2026-10-05.md §5–§8; maintainer rulings 2026-10-05) ──
    #: Three ADDITIVE switches, each off by default so every model built before them is built again
    #: bit for bit. None changes a parameter shape except `ptr_gate` (one `d -> 1` linear).
    #:
    #: `slot_pack`: the encoder runs each slot only over its REAL tokens, grouped by power-of-two
    #: length (16 … Lp), and the decoder's cross-attention memory keeps only real slot tokens
    #: (`[target ; packed slots]`, padded to the batch's longest). The function is the padded
    #: path's up to float reordering: a key-padded slot's real positions never read its padding.
    #: On the encode-stage view only 40.8% of a padded `K x Lp80` memory is real (§5 [m]), and at
    #: `Lp = 256` it would be ~15%; this is what makes `Lp = 256` affordable.
    slot_pack: bool = False
    #: `pool_own`: the pointer key (`pooled`) is the masked mean over the slot's OWN statement —
    #: its handle and own view — and not over its companions (equation lemmas, constructors), which
    #: still enter the decoder's memory. S34's measurement is the reason: a channel appended inside
    #: the slot and pooled with it LOSES, read on its own it wins. Needs `premise_own_len` in the
    #: batch (`scmd.train.v5e.V5eSource.collate`); refused without it.
    pool_own: bool = False
    #: `ptr_gate`: the factorised output head of review RV-07(c). A per-position gate
    #: `g = sigmoid(w . x + b)` splits the output into `(1 - g) * softmax(vocab)` and
    #: `g * softmax(slots)`, so the pointer half no longer competes logit-for-logit with every
    #: vocabulary row through one scalar `balance` (RV-08). The output is returned as LOG-PROBS
    #: over the same `[0, V_out + K)` space, so the objective's cross-entropy and every sampler's
    #: softmax read it unchanged (`log_softmax` of a log-prob vector is itself). R9 calibrates the
    #: gate's bias to the exchangeable mass instead of solving `balance`.
    ptr_gate: bool = False
    # ── code-tree training (`doc/tree-train/workload-2026-10-12.md` D9, D15-D18) ────────────────
    #: All OFF by default, and at the defaults every model is built again bit for bit — no module,
    #: no draw, no RNG advance (`tests/unit/test_model_tree_inert.py`, a golden taken before them).
    #: `tree`: the decoder can run over a node canvas (`Scmd.decode_tree`). Needs the v5e id layout
    #: (`index_pool > 0`), because the constructor input ids sit after `<c>` (`TreeLayout.cons_base`).
    tree: bool = False
    #: Constructor rows: the sidecar's `TreeVocab.n_cons` (D2 counted 586 = 500 kinds + `null/k`
    #: buckets + `⟨other/L⟩` + `⟨dotted/k⟩` + `⟨num/k⟩`; the built sidecar has 587). One tied table,
    #: input row = output row (D16). Refused without `tree`. D25: SUPPLIED, never a constant — a
    #: registered tree tier carries 0 here and `Scmd` refuses to build until the caller passes
    #: `build(tier, n_cons=vocab.n_cons, n_slots=vocab.n_slots)`.
    n_cons: int = 0
    #: Slot ids in the batch's `slot` key (`TreeVocab.n_slots`; 4,674 in the built sidecar);
    #: `tree_slot` has `n_slots + 1` rows, row 0 for a position with no slot (pad). Supplied from
    #: the sidecar's vocabulary with `n_cons` (D25).
    n_slots: int = 0
    #: The node-canvas cap; 0 means `ly`. D8 rules 1,024 (0 rows over, p99 387).
    ln: int = 0
    #: D17: `"struct"` (depth, child, parent kind, slot, path code) or `"preorder"` (`pos_dec` at the
    #: pre-order index, clamped at `ly - 1` — D9: 651 rows have a node at index >= 512). Read only
    #: under `tree`; another value without it is refused.
    tree_pe: str = "struct"
    #: A per-layer, per-head bias over `TREE_N_REL` ancestor relations on the decoder's
    #: SELF-attention, zero-initialised (so the model at init is the no-bias model's function).
    anc_bias: bool = False
    #: `core_shown`: the maintainer's fix for D7 (2026-10-13; `doc/v5e-d7-arms-2026-10-13.md`).
    #: Under a named core as [S43f] shipped it, a core constant is a core token everywhere and a
    #: slot NOWHERE, so the model never reads what `Iff.mp` states and writes it from its row alone.
    #: With `core_shown`, the ambient theory is PRESENTED the way every other constant is — a core
    #: constant is gold, distractor and context like any other (the data side,
    #: `V5eAssembler(core_shown=True)`), and its slot opens with its CORE TOKEN where another slot
    #: opens with its handle — while its id stays STATIC in the vocabulary. The model side is the
    #: anchoring an index token already gets: a core-token position (target, slot memory, decoder
    #: input) whose constant a real slot shows adds that slot's `ptr_in(pooled)`, exactly the vector
    #: `anchor = "late"` adds at an index token. A core token whose constant is not shown keeps its
    #: row alone (no `U`: an unshown core constant is still named). No parameter is added; off, the
    #: model is the pre-switch one bit for bit. Needs `n_core > 0` and `anchor = "late"`.
    core_shown: bool = False
    # ── A6's dynamic vocabulary (X-083 phase 2; rulings R5–R7, R13, R14; `scmd.model.dv`) ──────
    #: All OFF by default, and at the defaults every model is built again bit for bit — no module,
    #: no draw, no global-RNG advance (`tests/unit/test_model_dv_inert.py`, a golden taken at the
    #: branch point before these fields existed).
    #: `dv`: every entity occurrence is a D-id read through its ANCHOR (R6 = Q2 (b)): no per-id row,
    #: the output is a pointer over the example's declarations plus ALLOCATE (`scmd.model.dv`). The
    #: model is driven through `encode_dv` / `decode_dv`; `encode` / `decode` refuse it. Needs the
    #: plain set encoder with no η, no core rows (R5: the core takes D-ids too), no target pointers,
    #: no anchoring, no gate and no tree.
    dv: bool = False
    #: `|D|` (R7: the smallest power of two with `dynamic_capacity` refusals <= 0.1%; 2,048
    #: provisionally, `config/views/dv_capacity.json`). A DATA contract — `scmd.train.dv.collate_dv`
    #: refuses an example with `k > |D|` (D7) — that shapes NO parameter (R6: no per-id row).
    dynamic_size: int = 0
    #: The decoder layer at whose input a proof use copies its binder's contextual state
    #: (`scmd.model.dv.DvModule`'s docstring: why `n_dec // 2`). 0: no copy (identity only).
    dv_bind_layer: int = 0
    # ── V-C3a, the premise–premise mention graph (WP-S2, 2026-10-26; `scmd.model.slot_graph`) ────
    #: `"none"` (the default) builds NOTHING — no module, no draw, no global-RNG advance, no op in
    #: the forward — so every model built before it is built again bit for bit
    #: (`tests/unit/test_model_mgraph_inert.py`, a golden taken at the branch point before it existed).
    #: `"mention_bias"`: one attention block over the pooled slot vectors, after slot pooling and
    #: before late anchoring, its logits biased by the mention graph the encoder reads off its own
    #: index-token (and, under `core_shown`, core-token) match — no batch channel. `"attend"`: the
    #: GRAPH-BLIND TWIN, the same block with no bias, which prices the added cross-slot capacity.
    #: Needs index tokens and late anchoring; refused beside `dv`, `tree`, `dual_key`, `sig_bag`,
    #: `gnn_mp` and target pointers.
    slot_graph: str = "none"

    def __post_init__(self) -> None:
        if self.d % self.h:
            raise ValueError(f"d ({self.d}) must be divisible by h ({self.h})")
        if self.k_max < 1:
            raise ValueError(f"k_max must be >= 1, got {self.k_max}")
        if self.r9_cal_examples < 1:
            raise ValueError(f"r9_cal_examples must be >= 1, got {self.r9_cal_examples}")
        if self.vocab_size <= N_SPECIAL:
            raise ValueError(f"vocab_size {self.vocab_size} must exceed the {N_SPECIAL} specials")
        if not 0.0 <= self.dropout_dec < 1.0:
            raise ValueError(f"dropout_dec must be in [0, 1), got {self.dropout_dec}")
        if self.cross_att_init_std is not None and not self.cross_att_init_std > 0.0:
            raise ValueError(f"cross_att_init_std must be > 0 (None = init_std), got "
                             f"{self.cross_att_init_std!r}")
        from scmd.model.premise_graph import resolve
        resolve(self.encoder_kind)          # loud on an unknown kind, naming the legal ones
        if self.encoder_kind == "set" and self.mp_rounds:
            raise ValueError(f"mp_rounds={self.mp_rounds} under encoder_kind='set' would be a knob "
                             "that does nothing; a mislabeled arm is worse than a refused one")
        if self.encoder_kind == "gnn_mp" and self.mp_rounds < 1:
            raise ValueError("encoder_kind='gnn_mp' needs mp_rounds >= 1")
        if self.sig_bag and self.sig_vocab < 2:
            raise ValueError(f"sig_bag with sig_vocab={self.sig_vocab} has no room for real atoms")
        if self.sig_bag and self.sig_vocab == self.k_max:
            raise ValueError(
                f"sig_vocab == k_max ({self.k_max}) would give the bag embedding a K-sized axis "
                "and `k_axis_offenders` would rightly flag it — SMALL's d=48 lesson, same rule")
        # ── the dual-key readout's four refusals, all of them the `mp_rounds` rule restated ──────
        if self.dual_key and not N_SPECIAL <= self.sig_split_id < self.vocab_size:
            raise ValueError(
                f"dual_key with sig_split_id={self.sig_split_id} would split every slot at a "
                f"special or at nothing. The id is tokenizer-specific (15848 is <sig> in ms16ks "
                "ONLY) and there is no default to take — an unset one makes every slot's second "
                "half the fallback constant, which is the arm landing inert and reporting a win")
        if not self.dual_key and self.sig_split_id:
            raise ValueError(
                f"sig_split_id={self.sig_split_id} without dual_key is a knob that does nothing; "
                "a mislabeled arm is worse than a refused one (the mp_rounds rule)")
        if self.dual_key and 2 * self.d == self.k_max:
            raise ValueError(
                f"2*d == k_max ({self.k_max}): the concatenated pointer key would carry a K-sized "
                "axis and `k_axis_offenders` would rightly flag it — the sig_vocab rule, restated "
                "for the doubled key")
        if self.dual_key and self.sig_bag:
            raise ValueError(
                "dual_key and sig_bag are two routes to ONE hypothesis — that structure belongs at "
                "the pointer key rather than in the token stream — and both write `Encoded.pooled`, "
                "one at 2d and one at d. A combined arm could attribute nothing; run them apart")
        if self.null_channel and not self.dual_key:
            raise ValueError(
                "null_channel without dual_key is a knob that does nothing: the single-stream "
                "readout has no second half to blank (the mp_rounds rule)")
        if self.dual_key and self.encoder_kind != "set":
            raise ValueError(
                f"dual_key under encoder_kind={self.encoder_kind!r} is a shape error rather than a "
                "combination: SlotGraphRefiner concatenates a d-wide target summary with the pooled "
                "slots and every Linear inside it is sized on d. Widening it is a second design")
        # ── V-C3a's slot graph (WP-S2): the same rules — no knob that does nothing, no K axis ──────
        from scmd.model.slot_graph import D_ATTN, N_EDGE_TYPES, N_HEADS, check_mode
        check_mode(self.slot_graph)
        if self.slot_graph != "none":
            clash = [f"{f}={getattr(self, f)!r}" for f, off in
                     (("dv", False), ("tree", False), ("dual_key", False), ("sig_bag", False),
                      ("encoder_kind", "set"), ("target_pointers", False))
                     if getattr(self, f) != off]
            if clash:
                raise ValueError(
                    f"slot_graph={self.slot_graph!r} with {', '.join(clash)}: V-C3a is A0 with ONE "
                    "change. dv drops the index tokens the graph is read from; the tree decoder, the "
                    "dual-key / sig-bag readouts and the gnn_mp refiner each rewrite the same pooled "
                    "keys another way; a target pointer embeds the PRE-refine key. A combined arm "
                    "could attribute nothing — each is a second design, not a combination")
            if not self.index_pool or self.anchor != "late":
                raise ValueError(
                    f"slot_graph={self.slot_graph!r} with index_pool={self.index_pool}, "
                    f"anchor={self.anchor!r}: the mention graph is read off late anchoring's own "
                    "index-token match and reaches the memory through its anchors, so it needs index "
                    "tokens (index_pool > 0) and anchor='late' (the mp_rounds rule)")
            hit = [n for n, v in (("d_attn", D_ATTN), ("heads", N_HEADS),
                                  ("edge types", N_EDGE_TYPES)) if v == self.k_max]
            if hit:
                raise ValueError(
                    f"the slot-graph block's {hit} == k_max ({self.k_max}) would give it a K-sized "
                    "axis and `k_axis_offenders` would rightly flag it — SMALL's d=48 lesson, same rule")
        # ── corpus v5e: the same rules again — no knob that does nothing, no K-sized axis ──────
        for f in ("n_core", "index_pool", "n_roles"):
            if getattr(self, f) < 0:
                raise ValueError(f"{f} must be >= 0, got {getattr(self, f)}")
        if self.anchor not in ANCHORS:
            raise ValueError(f"anchor {self.anchor!r} must be one of {ANCHORS}")
        if self.anchor != "none" and not self.index_pool:
            raise ValueError(
                f"anchor={self.anchor!r} with index_pool=0 is a knob that does nothing: there are "
                "no index tokens to anchor (the mp_rounds rule)")
        if self.index_pool and self.index_pool < self.k_max:
            raise ValueError(
                f"index_pool={self.index_pool} < k_max={self.k_max}: every slot carries its OWN "
                "handle, so a K-slot example needs K distinct handles out of H")
        if self.n_roles and self.n_roles < _MIN_ROLES:
            raise ValueError(
                f"n_roles={self.n_roles}: the role table needs the pad row, the target row and at "
                f"least one slot row kind ({_MIN_ROLES}); 0 keeps today's 2-row segment embedding")
        if (self.slot_pack or self.pool_own) and (self.dual_key or self.sig_bag
                                                  or self.encoder_kind != "set"):
            raise ValueError(
                "slot_pack / pool_own are defined for the plain set encoder's single pooled key; "
                "dual_key, sig_bag and gnn_mp read the padded (B·K, Lp) layout and are not v5e arms")
        if self.pool_own and not self.index_pool:
            raise ValueError(
                "pool_own needs the v5e batch's per-slot own-statement length (premise_own_len), "
                "which only an index-token (v5e) model is fed; off a v5e model it would do nothing")
        if self.core_shown and not (self.n_core and self.anchor == "late"):
            raise ValueError(
                f"core_shown with n_core={self.n_core}, anchor={self.anchor!r} is a knob that does "
                "nothing: it anchors CORE tokens to the slots showing their constants, so it needs a "
                "named core (n_core > 0) and the late handle table (anchor = 'late') to read from")
        if self.n_roles == self.k_max:
            raise ValueError(
                f"n_roles == k_max ({self.k_max}) would give the role table a K-sized axis and "
                "`k_axis_offenders` would rightly flag it — SMALL's d=48 lesson, same rule")
        # ── A6's dynamic vocabulary: the same rules — no knob that does nothing ──────────────────
        if not self.dv:
            idle = [f"{f}={getattr(self, f)!r}" for f in ("dynamic_size", "dv_bind_layer")
                    if getattr(self, f)]
            if idle:
                raise ValueError(f"{', '.join(idle)} without dv=True is a knob that does nothing; a "
                                 "mislabeled arm is worse than a refused one (the mp_rounds rule)")
        else:
            if self.dynamic_size < 1:
                raise ValueError("dv=True needs dynamic_size = |D| >= 1 (R7; the collate refuses "
                                 "k > |D|, D7)")
            if not 0 <= self.dv_bind_layer < self.n_dec:
                raise ValueError(f"dv_bind_layer={self.dv_bind_layer} must name a decoder layer "
                                 f"in [0, n_dec = {self.n_dec}) (0: no binder copy)")
            clash = [f"{f}={getattr(self, f)!r}" for f, off in
                     (("n_core", 0), ("index_pool", 0), ("anchor", "none"), ("core_shown", False),
                      ("target_pointers", False), ("dual_key", False), ("sig_bag", False),
                      ("encoder_kind", "set"), ("ptr_gate", False), ("tree", False),
                      ("pool_own", False), ("causal", False))
                     if getattr(self, f) != off]
            if clash:
                raise ValueError(
                    f"dv=True with {', '.join(clash)}: A6 drops the η / pointer / ⟨c⟩ families and "
                    "the static core rows (D1, R5), so an id-layout switch has nothing to act on; "
                    "the gated, graph, tree and AR forms of A6 are second designs, not combinations "
                    "(R9 is restated over the declaration count: `scmd.model.dv.dv_r9_calibrate`)")
        # ── the tree decoder: the same three rules once more ─────────────────────────────────────
        for f in ("n_cons", "n_slots", "ln"):
            if getattr(self, f) < 0:
                raise ValueError(f"{f} must be >= 0, got {getattr(self, f)}")
        if self.tree_pe not in TREE_PE:
            raise ValueError(f"tree_pe {self.tree_pe!r} must be one of {TREE_PE}")
        if not self.tree:
            idle = [f"{f}={getattr(self, f)!r}" for f, off in
                    (("n_cons", 0), ("n_slots", 0), ("ln", 0), ("anc_bias", False),
                     ("tree_pe", "struct")) if getattr(self, f) != off]
            if idle:
                raise ValueError(
                    f"{', '.join(idle)} without tree=True is a knob that does nothing; a mislabeled "
                    "arm is worse than a refused one (the mp_rounds rule)")
        else:
            # D25: `(0, 0)` is the registered tier's "not yet supplied" — a config that names the
            # tree geometry and leaves the vocabulary to the sidecar. It is a valid CONFIG and an
            # unbuildable MODEL (`Scmd.__init__`, `expected_params`). One supplied and not the other
            # is neither: half a vocabulary is a typo, not a template.
            if (self.n_cons < 1) != (self.n_slots < 1):
                raise ValueError(
                    f"tree=True with n_cons={self.n_cons}, n_slots={self.n_slots}: both come from "
                    "the sidecar's TreeVocab and are supplied together (D25), or both left 0 in a "
                    "registered tier")
            if not self.index_pool:
                raise ValueError(
                    "tree=True needs the v5e id layout (index_pool > 0): constructor input ids sit "
                    "at cons_base = <c> + 1 (scmd.data.tree.types.TreeLayout), and a global leaf is "
                    "resolved per load by the v5e assembler")
            if self.ptr_gate:
                raise ValueError(
                    "tree with ptr_gate: the gated head returns LOG-PROBS over [V_out + K], and a raw "
                    "constructor block concatenated to them is not one distribution. The tree's "
                    "output is raw logits; a gated tree head is a second design")
            # `core_shown` is ADMITTED (maintainer ruling R20, 2026-10-25: A4 = A0 + tree): the
            # tree decoder applies `core_input` to a core leaf exactly as the flat `decoder_input`
            # applies it to a core token (`tree_decoder_input`). WP-M V13-01 refused the pair while
            # the tree decoder skipped it — the switch half-applied — and the question was open.
            axes = {"tree_depth rows (MAX_DEPTH)": TREE_MAX_DEPTH,
                    "tree_child rows (MAX_CHILD)": TREE_MAX_CHILD,
                    "tree_cons rows (n_cons)": self.n_cons,
                    "tree_slot rows (n_slots + 1)": self.n_slots + 1,
                    "tree_path levels (PATH_LEN)": TREE_PATH_LEN,
                    "tree_path codes": TREE_PATH_CODES}
            if self.anc_bias:
                axes.update({"tree_anc relations": TREE_N_REL, "tree_anc layers": self.n_dec,
                             "tree_anc heads": self.h})
            hit = [n for n, v in axes.items() if v == self.k_max]
            if hit:
                raise ValueError(
                    f"{hit} == k_max ({self.k_max}) would give a tree table a K-sized axis and "
                    "`k_axis_offenders` would rightly flag it — SMALL's d=48 lesson, same rule")

    @property
    def v_out(self) -> int:
        """`V_out = V_tok + n_core`: the rows the model WRITES from its vocabulary half, and so the
        first pointer id. `vocab_size` when there is no named core, which is every pre-v5e model."""
        return self.vocab_size + self.n_core

    @property
    def out_dim(self) -> int:
        """`V_out + K` — §5.3's augmented output space. One definition, in `scmd.common.schemas`."""
        return out_dim(self.v_out, self.k_max)

    @property
    def index_base(self) -> int:
        """The first index-token id, `η_0 = V_out + k_max`. Static per model, whatever a batch's
        `K` is, so an index id never moves with K-bucketing."""
        return self.v_out + self.k_max

    @property
    def overflow_id(self) -> int:
        """`<c>`, the overflow index: `index_base + H`. Meaningful only when `index_pool > 0`."""
        return self.index_base + self.index_pool

    @property
    def in_dim(self) -> int:
        """The size of the whole INPUT id space: `out_dim`, plus `H + 1` read-only ids when the
        index tokens are on."""
        return self.overflow_id + 1 if self.index_pool else self.out_dim

    @property
    def mem_len(self) -> int:
        """`Lt + K·Lp` cross-attention keys per example. 5,248 at the shipped geometry."""
        return self.lt + self.k_max * self.lp

    @property
    def tree_ln(self) -> int:
        """The node-canvas cap: `ln`, or `ly` when `ln` is 0."""
        return self.ln or self.ly

    @property
    def tree_vocab_supplied(self) -> bool:
        """D25: has this tree config been given the sidecar's `n_cons` / `n_slots`? A registered
        tree tier has not (`MICRO_TREE`, `PILOT_TREE`, …); `build(tier, n_cons=…, n_slots=…)`
        supplies them. Meaningless (False) without `tree`."""
        return bool(self.tree) and self.n_cons >= 1 and self.n_slots >= 1

    def require_tree_supplied(self) -> None:
        """Refuse a tree config whose vocabulary was never supplied (D25) — before a parameter is
        counted or allocated, because a table sized from a stale constant embeds every slot id at an
        unrelated row and nothing downstream raises."""
        if self.tree and not self.tree_vocab_supplied:
            raise ValueError(
                "a tree tier's n_cons and n_slots MUST BE SUPPLIED from the sidecar's TreeVocab "
                "(D25): build it with `build(tier, n_cons=vocab.n_cons, n_slots=vocab.n_slots)`, "
                "or, from a checkpoint, `tree_shapes_of(state_dict)` checked against the vocab. "
                "There is no default: the stage-1 constants (586 / 2,024) did not match the built "
                "sidecar (587 / 4,674)")

    @property
    def cons_base(self) -> int:
        """The first constructor INPUT id, `<c> + 1` — `scmd.data.tree.types.TreeLayout.cons_base`
        for this model's `(vocab_size, n_core, k_max, H)`. Meaningful only under `tree`."""
        return self.overflow_id + 1

    def require_tree_vocab(self, *, n_cons: int, n_slots: int) -> None:
        """Refuse a tree model whose constructor or slot tables do not match the sidecar's
        `TreeVocab` (`.n_cons`, `.n_slots`). The run wiring calls this before a step (D25): a model
        trained against the wrong table embeds every slot id at an unrelated row with nothing
        raised. An unsupplied config (`tree_vocab_supplied` False) is refused here too."""
        if not self.tree:
            raise ValueError("require_tree_vocab on a model with tree=False")
        self.require_tree_supplied()
        if (self.n_cons, self.n_slots) != (int(n_cons), int(n_slots)):
            raise ValueError(
                f"the model's tree tables are n_cons={self.n_cons}, n_slots={self.n_slots}; the "
                f"sidecar's vocabulary is n_cons={n_cons}, n_slots={n_slots}. Build the tier with "
                "`build(tier, n_cons=vocab.n_cons, n_slots=vocab.n_slots)`")

    def matched_ar(self) -> ScmdConfig:
        """§9's baseline: the same model with a causal decoder. The ONLY permitted difference."""
        return replace(self, causal=True)

    def expected_params(self) -> int:
        """The parameter count as a formula, checked against the built module.

        Stated rather than measured so that an accidental extra parameter — a bias someone re-enabled,
        a second positional table — fails a test instead of quietly widening the model that §9's
        "same parameter count" claim is about.
        """
        self.require_tree_supplied()
        d, dd = self.d, self.d * self.d
        # The tied table holds the core rows after the tokenizer's; `seg` is the role table when
        # `n_roles > 0` and today's 2-row segment embedding otherwise.
        emb = d * (self.vocab_size + self.n_core + max(self.lt, self.lp) + self.ly
                   + (self.n_roles or 2))
        enc = self.n_enc * (4 * d + 12 * dd)
        dec = self.n_dec * (6 * d + 16 * dd)
        norms = (2 * d if self.enc_final_norm else 0) + 2 * d
        from scmd.model.premise_graph import SigBag, SlotGraphRefiner
        extra = 0
        if self.encoder_kind == "gnn_mp":
            extra += SlotGraphRefiner.expected_params(d, rounds=self.mp_rounds,
                                                      shared=self.mp_shared)
        if self.sig_bag:
            extra += SigBag.expected_params(d, sig_vocab=self.sig_vocab)
        if self.dual_key:
            #: `SetEncoder.no_sig`, the learned second half for a slot whose suffix was truncated
            #: away. One `d`-vector, not a table: see the class docstring for why zero is wrong.
            extra += d
        if self.index_pool:
            #: `SetEncoder.index`: `IDX[0..H-1]` and `<c>`, read-only rows outside the tied table.
            extra += d * (self.index_pool + 1)
        if self.anchor == "late":
            #: `SetEncoder.unanchored`, `U` — the anchor of a handle no slot carries.
            extra += d
        #: `ptr_q` is always `d x d`; `ptr_k` and `ptr_in` read the POOLED key, which `dual_key`
        #: doubles. `+ 1` is `PointerHead.balance`, R9's scalar vocab-vs-pointer balance term.
        key_d = 2 * d if self.dual_key else d
        if self.ptr_gate:
            #: `PointerHead.gate`: `d -> 1` with a bias, the RV-07(c) pointer gate.
            extra += d + 1
        if self.tree:
            #: `tree_cons`, tied input/output (D16); the parent-kind term reads it (0 parameters).
            extra += d * self.n_cons
            if self.tree_pe == "struct":
                #: `tree_depth`, `tree_child`, `tree_slot` (+1: the no-slot row), `tree_path`.
                extra += d * (TREE_MAX_DEPTH + TREE_MAX_CHILD + self.n_slots + 1
                              + TREE_PATH_LEN * TREE_PATH_CODES)
            if self.anc_bias:
                extra += self.n_dec * self.h * TREE_N_REL
        if self.dv:
            #: `Scmd.dv` (`scmd.model.dv.DvModule`): the kind table, the is-declaration flag, the
            #: unknown anchor, the allocate head, the proof-binder key and (when `dv_bind_layer`)
            #: the binder copy. Nothing with a `|D|` axis (R6).
            from scmd.model.dv import DvModule
            extra += DvModule.expected_params(d, bind=self.dv_bind_layer > 0)
        if self.slot_graph != "none":
            #: `Scmd.mgraph` (`scmd.model.slot_graph.SlotMentionBias`): LayerNorm, Q/K/V/out at
            #: `d_attn = 64`, and in the arm the edge table and `b_T`. Nothing with a K axis.
            from scmd.model.slot_graph import SlotMentionBias
            extra += SlotMentionBias.expected_params(d, mode=self.slot_graph)
        return emb + enc + dec + norms + dd + 2 * (d * key_d) + 1 + extra


#: §5.4's two tiers. `V` differs because §8.2 pairs the pilot with ms16k and §8.1 the main run with
#: ms32k; everything else is width and depth.
PILOT: Final[ScmdConfig] = ScmdConfig(vocab_size=16384, d=512, h=8, n_enc=4, n_dec=6)
MAIN: Final[ScmdConfig] = ScmdConfig(vocab_size=32768, d=768, h=12, n_enc=6, n_dec=8)
#: Structurally identical, width-reduced. Every property this stage gates — invariance, padding,
#: the `-inf` rules, the `K` axis — is structural and holds at any width, so the fast tier exercises
#: them here and the `cpu`/`gpu` tiers confirm at `PILOT`. Full `Lp` and full `K_MAX` deliberately:
#: those two are the axes the properties are ABOUT, so they are the two that are never reduced.
#:
#: `d = 48` rather than 64 is not arbitrary: `d == K_MAX` makes `k_axis_offenders` report every
#: parameter in the model, because a `d x d` matrix genuinely does have an axis of length `K`. The
#: check is right and the config was wrong — a reduced config must not collide with the constant the
#: reduced config exists to test.
SMALL: Final[ScmdConfig] = ScmdConfig(vocab_size=2048, d=48, h=4, n_enc=2, n_dec=2,
                                      lt=20, ly=36, lp=LP, k_max=K_MAX)
#: The 200-permutation sweep's config: `SMALL` with narrow slots, so 201 examples of `Lt + K·Lp`
#: memory fit one fp64 forward pass. Invariance does not depend on `Lp` or on `K` — `SMALL` runs the
#: same assertions at full `Lp` and full `K_MAX`, with fewer permutations. `lt`, `ly` and `lp` are
#: all chosen away from `k_max = 16` for the same reason `SMALL`'s `d` is chosen away from 64.
PERM: Final[ScmdConfig] = replace(SMALL, lt=12, ly=36, lp=14, k_max=16)

#: The architecture-search tier: a MINIATURE of `PILOT`, not a reduction of it to nothing.
#:
#: `SMALL` is 241K parameters and exists to exercise structural properties — invariance, padding,
#: the `-inf` rules — which hold at any width. It cannot rank an architecture, because at `d = 48`
#: nothing about depth, head count or FFN width behaves the way it does at 512. `MICRO` is the
#: smallest config for which a ranking has a reason to transfer: the SAME data contract
#: (`lt`, `ly`, `lp`, `k_max` and the ms16k vocabulary are all `PILOT`'s), 23.5% of the parameters,
#: **21.3% of the fwd+bwd FLOPs** [d].
#:
#: THE VOCABULARY IS WHY IT IS NOT SMALLER, AND THIS IS A REAL DISTORTION RATHER THAN A DETAIL.
#: `V = 16,384` is fixed by the data contract — a smaller one changes `tokenizer_id` and therefore
#: `corpus_id`. So the embedding is `d x (V + max(lt,lp) + ly + 2)` and shrinking `d` shrinks the
#: BODY quadratically while shrinking the embedding only linearly. Measured over the candidates:
#:
#:     PILOT  d=512  47.2M params   embedding 17.8%
#:            d=320  18.8M          embedding ~29%
#:     MICRO  d=256  11.1M          embedding 39.0%
#:            d=192   7.0M          embedding ~46%
#:
#: That is `zhao2026mobilellmr1`'s confound (Tier G.6) arriving in this project's own design: its
#: 15-layers-at-140M against `liu2024mobilellm`'s 30 is explained by a 128k vocabulary taking 52.6%
#: of the model, not by a reversal on depth. A depth-vs-width sweep run at `MICRO` is therefore run
#: with more than twice the pilot's share of parameters outside the body, and **any depth ranking it
#: produces has to be read against that** — which is why the number is stated here rather than left
#: for someone to rediscover from `expected_params`.
MICRO: Final[ScmdConfig] = ScmdConfig(vocab_size=16384, d=256, h=8, n_enc=3, n_dec=4)

#: THE DEPTH LADDER — `MICRO` at three other depths, matched on BODY parameters rather than total.
#:
#: WHY BODY AND NOT TOTAL, WHICH IS THE WHOLE POINT OF THE LADDER. The paragraph above measures the
#: distortion: `V = 16,384` is fixed by the data contract, so the embedding is a flat tax that
#: shrinks only linearly in `d` while the body shrinks quadratically. Matching arms on TOTAL
#: parameters would therefore hand the deep, narrow arm a systematically larger body — it would pay
#: less embedding tax and spend the difference on layers — and the ladder would measure that
#: bookkeeping rather than depth. Matching on `total - emb` is what makes "same capacity, different
#: shape" true. The four bodies span 6.740M-6.940M, a 3.0% spread, against a 4x span in depth.
#:
#: THE ENCODER:DECODER RATIO IS HELD, because it is a second axis and not the one being swept.
#: `MICRO` is 3:4 = 0.75; every rung sits in [0.67, 0.75] and `MICRO_L14` is exactly 6:8.
#:
#: WHAT IS NOT CONTROLLED, STATED HERE SO NO RANKING IS READ WITHOUT IT. The embedding share moves
#: 27.6% -> 42.5% across the ladder and CANNOT be held while the body is: that is the same
#: `zhao2026mobilellmr1` confound above, now quantified per rung instead of named once. It is the
#: reason `plan/laptop-architecture-track.md` §1 says to distrust a depth ranking from this tier
#: specifically. Read the ladder as "depth at equal body capacity, with embedding share varying as
#: the stated function of width", never as "depth".
#:
#:     name         d    enc dec  depth  total     emb     body      d(body)
#:     MICRO_L5   304     2   3     5    12.077M  42.5%   6.940M     +2.66%
#:     MICRO      256     3   4     7    11.086M  39.0%   6.760M      0.00%   <- the control
#:     MICRO_L14  184     6   8    14     9.996M  31.1%   6.887M     +1.87%
#:     MICRO_L20  152     8  12    20     9.308M  27.6%   6.740M     -0.31%
#:
#: `h = 8` throughout, and `lt`/`ly`/`lp`/`k_max`/`vocab_size` stay `PILOT`'s on every rung, so a
#: sweep over these names varies depth-and-width and nothing else about what the model sees.
#: `d` is a multiple of `h` on every rung, so the head dimension stays integral (38, 32, 23, 19).
MICRO_L5: Final[ScmdConfig] = ScmdConfig(vocab_size=16384, d=304, h=8, n_enc=2, n_dec=3)
MICRO_L14: Final[ScmdConfig] = ScmdConfig(vocab_size=16384, d=184, h=8, n_enc=6, n_dec=8)
MICRO_L20: Final[ScmdConfig] = ScmdConfig(vocab_size=16384, d=152, h=8, n_enc=8, n_dec=12)
#: S30's variant tiers — `replace()` off the frozen bases, so width/depth/vocab can never drift
#: from the arm they are compared against. `*_gnn` is the library-graph refiner (2 shared rounds:
#: the dependency graph's useful radius at K=64 slots is short, and 2 is the smallest count that
#: composes information across an intermediate premise); `*_sig` is the bag-of-key-symbols pointer
#: channel; `*_gnnsig` is the [S31] combo arm. `SMALL_GNN`/`PERM_GNN` exist for the structural
#: gates exactly as `SMALL`/`PERM` do — same widths, same reasons.
#: `▁<sig>` in the `ms16ks` vocabulary, and a plain integer HERE because M3 does not import M4.
#: The spelling carries the Metaspace prefix — `premise_sig_suffix` writes the marker with a leading
#: space, which is what keeps it one token — and the bare form is not in the vocabulary at all.
#: `ShardSource.from_host` re-resolves it against the run's own artifact and refuses a mismatch.
MS16KS_SIG_ID: Final[int] = 15848
PILOT_GNN: Final[ScmdConfig] = replace(PILOT, encoder_kind="gnn_mp", mp_rounds=2)
MICRO_GNN: Final[ScmdConfig] = replace(MICRO, encoder_kind="gnn_mp", mp_rounds=2)
#: Sig vocabularies are PER TIER, sized so a variant stays a miniature of its base rather than a
#: new embedding wearing its name: pilot 1024 atoms (+524,288 params, +1.11%), micro 512
#: (+131,072, +1.18%). The atom frequency census (`sigkeys_v1/summary.json`) is heavily
#: top-concentrated — Eq/3 alone heads 90,427 of 216,608 conclusions — so the truncation drops
#: tail mass, not signal; `load_sig_index` DROPS out-of-vocab atoms rather than aliasing them.
#: The measured ratios per variant tier: gnn +1.67%/+1.78% (pilot/micro), sig +1.11%/+1.18%,
#: combo +2.78%/+2.96% — the combo arm exceeds the single-channel ~2% and that is disclosed here
#: and in the [S31] report rather than squeezed.
PILOT_SIG: Final[ScmdConfig] = replace(PILOT, sig_bag=True, sig_vocab=1024)
MICRO_SIG: Final[ScmdConfig] = replace(MICRO, sig_bag=True, sig_vocab=512)
PILOT_GNNSIG: Final[ScmdConfig] = replace(PILOT, encoder_kind="gnn_mp", mp_rounds=2,
                                          sig_bag=True, sig_vocab=1024)
MICRO_GNNSIG: Final[ScmdConfig] = replace(MICRO, encoder_kind="gnn_mp", mp_rounds=2,
                                          sig_bag=True, sig_vocab=512)
#: S34's READOUT arms — the ONLY axis that moves is how a slot is pooled into its pointer key, so
#: they are `replace()` off the same bases their single-stream twins run at and every geometry field
#: is identical by construction. `sig_split_id = 15848` is `▁<sig>` in `ms16ks`, the tokenizer both
#: sig shard families are built with; `run.py` refuses the pairing if the artifact disagrees, and
#: there is no `SMALL_DUAL` because SMALL's 2,048-row vocabulary cannot hold that id (the unit tests
#: build their own at an id SMALL does have, which is the point of the field being a config).
PILOT_DUAL: Final[ScmdConfig] = replace(PILOT, dual_key=True, sig_split_id=MS16KS_SIG_ID)
MICRO_DUAL: Final[ScmdConfig] = replace(MICRO, dual_key=True, sig_split_id=MS16KS_SIG_ID)
#: The attribution control, micro only — it exists to be screened against `MICRO_DUAL` and
#: `MICRO`, never to be promoted. Identical to `MICRO_DUAL` in every field but the one.
MICRO_NULL: Final[ScmdConfig] = replace(MICRO_DUAL, null_channel=True)
SMALL_GNN: Final[ScmdConfig] = replace(SMALL, encoder_kind="gnn_mp", mp_rounds=2)
PERM_GNN: Final[ScmdConfig] = replace(PERM, encoder_kind="gnn_mp", mp_rounds=2)

#: The two variant families were added on separate branches — S9b's depth ladder above, S30's
#: channel arms below it — and are complementary axes, so `TIERS` is their union rather than either
#: side's. `tier_of_checkpoint` cannot separate `pilot` from `pilot_gnn` on geometry alone (they ARE
#: the same geometry, deliberately), so its key reads the channels off the weights; see
#: `scmd/eval/smoke.py`.
#: ══ P16's variant-ladder geometries, added 2026-09-11. INERT: no config names them. ═══════════
#:
#: WHY THEY EXIST BEFORE THE CORPUS DOES. `scmd.model.cli throughput` builds a model from a TIER and
#: times a step; it needs the geometry, not a shard. So the ladder can be PRICED before corpus_v5 is
#: extracted, which is the difference between choosing arms on arithmetic and choosing them on a
#: measurement. `doc/corpus-v5-variants-2026-09-11.md` §5 said the pin was owed; these are what it
#: is owed against.
#:
#: `PILOT_K32` — arm b. `[S38b]`/`[S38c]` measured verified pass@32 falling monotonically with the
#: number of BASE slots and saturating by ~32, with a 3.08x larger model saturating in the same
#: place, which points at the `K_MAX x Lp` encoder geometry rather than at capacity. Those were
#: EVAL-time draws against a model trained at 64; this tier is the training-time question, and it
#: cuts the encoder from `128 + 64*80 = 5,248` to `128 + 32*80 = 2,688`.
#:
#: `PILOT_V5` — arms c, d and e, which share one geometry because the helper rules change the
#: CORPUS and not the tensor shapes. `LT` 128 -> 384 because only 0.245 of FLT's `theorem solution`
#: targets fit at 128 against 0.638 at 384/1024 [m], and `LY` 384 -> 1024 because their proofs mean
#: 1,075 ms16k tokens. Encoder `384 + 32*80 = 2,944`, still 44% BELOW today's 5,248 — the `K`
#: reduction more than pays for the statement budget, and only the decoder canvas costs more.
#:
#: Both keep `PILOT`'s width, depth and vocabulary, so a throughput ratio against `pilot` is a
#: ratio in geometry alone. Parameter count moves slightly with both `k_max` (the pointer head's
#: output dim) and `ly` (`pos_dec` is `d x ly`); that is disclosed rather than corrected, because
#: matching it would need width to move and that is a second axis.
#: ── PILOT_K32 IS DEFINED AND DELIBERATELY NOT REGISTERED, and the reason is a finding ─────────
#: `K_MAX` MATERIALISES NO PARAMETER, so a checkpoint cannot record how many `BASE` slots it was
#: trained with. Measured 2026-09-11: `Scmd(PILOT)` and `Scmd(replace(PILOT, k_max=32))` have the
#: same key set, NO tensor whose shape differs, and byte-identical parameter counts (47,215,617),
#: even though `out_dim` differs (16,448 against 16,416). That is not an oversight in `tier_key` —
#: it is `[S9]`'s `k_axis_params = 0` invariant seen from the other side. The pointer head scores
#: against the encoded slots (`vinyals2015pointer`), so `K` is a shape of the INPUT and never of a
#: weight.
#:
#: The consequence is a provenance one and it bites a K-varying ladder specifically. Registering
#: this tier makes it collide with `pilot`, and `UNDECIDABLE_FROM_WEIGHTS`'s own rule is that BOTH
#: names must then be excluded — "excluding only `micro_null` would leave its key matching
#: `micro_dual` uniquely, so a NULL checkpoint would be recovered as a DUAL one". So registering a
#: K-only variant would put the PRODUCTION `pilot` tier on the undecidable list and silently
#: degrade `tier_of_checkpoint` for every pilot checkpoint that exists. That is far too high a
#: price for a benchmark geometry, and it is a cost rather than a blocker: the arm's `k_max` lives
#: in its run config and its attribution in the checkpoint's own `config_resolved`, which is what
#: `load_eval_model` falls back to anyway.
#:
#: Kept as a constant rather than deleted because the ladder's arm b needs the geometry, and
#: because the next person to reach for a K-only tier should find the reason here rather than
#: rediscover it through four red tests.
PILOT_K32: Final[ScmdConfig] = replace(PILOT, k_max=32)
#: `PILOT_V5` IS registered: `lt` and `ly` both move, so `pos_enc` and `pos_dec` differ in shape and
#: the tier is recoverable from its own weights like every other.
PILOT_V5: Final[ScmdConfig] = replace(PILOT, k_max=32, lt=384, ly=1024)

#: ══ corpus v5e (Phase 6): the first v5e pilot and its three D7 arms ════════════════════════════
#:
#: THE GEOMETRY, AS THE v5e PLAN STATES IT: `V = V_tok + N_core`, `Lt` 256, `k_max` 128, `H` 512,
#: late anchoring and a role table — at `PILOT`'s width and depth, so a v5e arm differs from the
#: pilot in what an EXAMPLE is and not in what the model is. `Ly` (384) and `Lp` (80) are
#: `PILOT`'s: the plan does not move them, and cst2k's stream-length census, which may, does not
#: exist yet.
#:
#: THE ROLE TABLE IS 11 ROWS, agreed with the view side on 2026-10-04 (the plan said "10 roles"
#: before the view counted its kinds; `doc/v5e-view-design-2026-10-04.md` §5 carries the same
#: table). The model fixes rows 0 and 1 (`scmd.model.encoder.ROLE_PAD`, `ROLE_TARGET`); the view's
#: nine slot ROW KINDS take 2..10, and none of them is gold / distractor / context status:
#:
#:     0 pad          3 definition               6 constructor   9 axiom or opaque
#:     1 target       4 structure or inductive   7 projection   10 other
#:     2 theorem      5 class                    8 instance
#:
#: NO PLACEHOLDER LEFT (2026-10-05); the history is kept below. Replacing it moves the
#: tied table's row count, so a checkpoint trained on a placeholder can never load into the
#: corrected tier — which is the point of a placeholder that is honest about itself.
#:   * `V5E_V_TOK` is 2,560, NO LONGER A PLACEHOLDER (2026-10-04, the pipeline half of Phase 6):
#:     cst2k's pre-registered rule is 2,048, or 2,560 if its base exceeds 1,536 rows, and the base
#:     measured 1,846 rows on the 4A release (`doc/v5e-cst2k-adaptation-2026-10-04.md`; the
#:     artifact's `CARD.json`, `V = 2560`). It was 2,048 before; no checkpoint was trained at it.
#:   * `V5E_LEAN_CORE_N_CORE` is 164, NO LONGER A PLACEHOLDER (2026-10-05): the list committed at
#:     `config/views/cores/lean_core.json` was rebuilt from the training view's `file` train split
#:     (views 22d64a79… and the final 545a1e67…). It stood at 256 before; `scmd.train.v5e.resolve_arm` refuses a list of
#:     any other length, so no run could launch on the placeholder.
#:
#: The three arms differ in `n_core` ALONE (`vocab_size` is the tokenizer's in all three), so the
#: D7 comparison varies the named core and nothing else; their exchangeable pointer mass at
#: `k_max = 128` is `128 / (V_out + 128)`: 0.04762 (none, V_out 2,560), 0.04591 (top100, 2,660),
#: 0.04488 (Lean core, 2,724). R9's band is `[0.5, 2.0]` times each arm's OWN figure.
V5E_V_TOK: Final[int] = 2560
V5E_TOP100_N_CORE: Final[int] = 100
V5E_LEAN_CORE_N_CORE: Final[int] = 164
#: X-062 (`doc/v5e-foundation-pilot-2026-10-10.md`): the `foundation` arm's static core. 401, NO
#: LONGER A PLACEHOLDER (2026-10-11): the list frozen by the v5e program session at
#: `config/views/cores/foundation.json` (sha256 75d181d1be4346c4…, 5410604) is the v6a ambient list
#: ambient-v3-lean4 (500 lean4 non-theorem constants) restricted to the 401 this view knows.
#: `resolve_arm` refuses a list of any other length (it stood at a placeholder of 500 until then).
V5E_FOUNDATION_N_CORE: Final[int] = 401
#: [S43h] arm 2 (`init_shown`, maintainer ruling 2026-10-13): `lean_core`'s 164 constants first, then
#: the next 1,000 Init/Std constants by train-row reference frequency (`config/views/cores/
#: init_core.json`, `scmd.data.view.core.build_init_list`).
V5E_INIT_N_CORE: Final[int] = 1164
#: `ROLE_PAD`, `ROLE_TARGET` and the view's nine slot row kinds (the table above).
V5E_N_ROLES: Final[int] = 11
#: `H`, the per-load index-token pool, is the training view's (`config/views/
#: v5e-mathlibonly-b5-cst2k-encode.toml`, view `a2f70ec`): D1's rule takes the smallest power of two
#: >= 400 whose overflow is <= 0.1%, and build 5's stand-in view overflows 5.2% of examples at 512
#: and none at 1,024. The 512 this tier carried was the design's placeholder. `scmd.train.v5e.contract`
#: refuses a model pool SMALLER than the view's audited `index_pool`; a larger one overflows no
#: more often than audited and is admitted and recorded as `model_index_pool` (R9, kept under
#: R16), so the two cannot drift apart silently.
V5E_INDEX_POOL: Final[int] = 1024
#: THE GEOMETRY, RULED 2026-10-05 (`doc/v5e-review-2026-10-05.md` §5–§8). The vocabulary fell 6.4x
#: from ms16k and a constant became one token, so the ms16k pilot's canvases no longer fit v5e:
#:   * `Lt = 1,024`: fitted term-family targets are 147 / 622 / 1,732 tokens (p50/p90/p99); Lt 256
#:     refused 11,171 of them (31%), 1,024 keeps ~96%. Batches are length-bucketed, so the cap
#:     costs only the rows that use it (`scmd.train.v5e.V5eSource.collate`).
#:   * `Ly = 512`: fitted proofs are 14 / 80 / 353; 99.55% fit, and a fixed canvas would be ~93%
#:     padding — buckets again.
#:   * `Lp = 256` with `slot_pack`: a slot is its own statement then its companions; 99.7% of own
#:     statements and 93.9% of companion sets fit whole at 256, against 97.1% / 73.1% at Lp 80.
#:   * `n_enc = 2, n_dec = 9`: the decoder gets the depth (maintainer: Lean CODE, ITERATIVE
#:     decoding, REASONING; `literature/enc-dec-depth/SYNTHESIS.md`). 47,488,513 parameters [m]:
#:     47,029,761 for the 2+9 body at V 2,560 and H 1,024 — iso with every earlier pilot — plus
#:     458,752 for the position tables at Lt 1,024 / Ly 512. A decoder layer costs ~5.2x less than
#:     an encoder layer once proofs are bucketed (§6).
PILOT_V5E: Final[ScmdConfig] = replace(PILOT, vocab_size=V5E_V_TOK, lt=1024, ly=512, lp=256,
                                       k_max=128, n_enc=2, n_dec=9,
                                       index_pool=V5E_INDEX_POOL, n_roles=V5E_N_ROLES,
                                       anchor="late", slot_pack=True, pool_own=True)
PILOT_V5E_LEANCORE: Final[ScmdConfig] = replace(PILOT_V5E,
                                                n_core=V5E_LEAN_CORE_N_CORE)
PILOT_V5E_TOP100: Final[ScmdConfig] = replace(PILOT_V5E, n_core=V5E_TOP100_N_CORE)
#: X-075's encoder/decoder ladder (`doc/tree-train/proposal-arch.md` §2; workload §4): PILOT_V5E's
#: whole data contract and width, depth moved from the decoder to the encoder. NOT iso-parameter:
#: 4+7 is 45,389,313 [d] (4.4% under 2+9) and 3+4 is 29,649,409 [d], the iso-COMPUTE rung (274.2
#: against 270.9 GFLOP/example [d], proposal-arch §2). The sequential sampler pays per DECODER layer,
#: so a draw costs ~n_dec/9 of 2+9's [est]. The `none` arm (n_core = 0). 6+5 (43,290,113 [d], 8.8%
#: under 2+9; 506.1 GFLOP/example, 1.87x) contradicted the 2026-10-05 ruling ("encoder-heavy shapes
#: are out"); the maintainer REOPENED that ruling on 2026-10-13 and ordered 6+5 run now, beside 4+7
#: and 3+4 rather than gated on 4+7's reading.
PILOT_V5E_E4D7: Final[ScmdConfig] = replace(PILOT_V5E, n_enc=4, n_dec=7)
PILOT_V5E_E3D4: Final[ScmdConfig] = replace(PILOT_V5E, n_enc=3, n_dec=4)
PILOT_V5E_E6D5: Final[ScmdConfig] = replace(PILOT_V5E, n_enc=6, n_dec=5)
#: X-062's arm: differs from `PILOT_V5E` in `n_core` alone, like the three [S43f] arms.
PILOT_V5E_FOUNDATION: Final[ScmdConfig] = replace(PILOT_V5E, n_core=V5E_FOUNDATION_N_CORE)
#: [S43h] arms 1 and 2 (`doc/v5e-d7-arms-2026-10-13.md`; maintainer rulings 2026-10-13): a named core
#: PRESENTED like every other constant (gold, distractor and context slots, with its statement) and
#: kept STATIC in the vocabulary — `core_shown`. Each differs from its hidden-core twin in that one
#: switch, and from `PILOT_V5E` in `n_core` and `core_shown` alone. No parameter is added by the switch.
PILOT_V5E_LEANCORE_SHOWN: Final[ScmdConfig] = replace(PILOT_V5E_LEANCORE, core_shown=True)
PILOT_V5E_INIT_SHOWN: Final[ScmdConfig] = replace(PILOT_V5E, n_core=V5E_INIT_N_CORE, core_shown=True)
#: [S43h] arm 3 (`none_deep`): the `none` MODEL, unchanged — the arm differs in its VIEW (the deep view
#: b47d6f49…). A tier of its own only so that every record (the run, the draw manifest, the score)
#: carries the arm's name: under `pilot_v5e` it would read `none` and be scored AS its own comparator.
#: Shape-identical to `PILOT_V5E`, so both are in `UNDECIDABLE_FROM_WEIGHTS` (declared, never inferred).
PILOT_V5E_DEEP: Final[ScmdConfig] = replace(PILOT_V5E)
#: The smoke rungs: `PILOT_V5E`'s whole data contract (`V`, `Lt`, `Ly`, `Lp`, `k_max`, `H`, roles,
#: anchoring) at `MICRO`'s and `SMALL`'s width and depth, so `micro-v5e` and `tiny-v5e` read the
#: same view the pilot reads. `n_core = 0`: a smoke test of the `none` arm's path.
#: The micro rung keeps the pilot's decoder-heavy proportion (1 + 5 at MICRO's width) rather than
#: MICRO's 3 + 4, because it is the rung the pointer-emission probe (RV-07) runs on.
MICRO_V5E: Final[ScmdConfig] = replace(PILOT_V5E, d=MICRO.d, h=MICRO.h, n_enc=1, n_dec=5)
#: RV-07(c)'s arm of the emission probe: MICRO_V5E with the factorised pointer gate.
MICRO_V5E_GATE: Final[ScmdConfig] = replace(MICRO_V5E, ptr_gate=True)
SMALL_V5E: Final[ScmdConfig] = replace(PILOT_V5E, d=SMALL.d, h=SMALL.h, n_enc=SMALL.n_enc,
                                       n_dec=SMALL.n_dec)

#: ══ corpus v6a (option C, `doc/v6-gen1-briefs/M2-view-port.md` §5): the v6 tiers ═════════════
#:
#: Every v6 arm reads the SAME shown static core: the release's 500 ambient constants
#: (`config/views/cores/ambient500.json`, arm `ambient500`, in AMBIENT order), presented like every
#: other constant and kept static in the vocabulary (`core_shown`, [S43h]'s switch). So a v6 tier is
#: its v5e twin with `n_core = 500`, `core_shown = True` and nothing else moved (H: R16, below): `V_out =
#: 2,560 + 500 = 3,060`, core ids `[2560, 3060)`, exchangeable pointer mass at `k_max = 128` is
#: `128 / (3060 + 128) = 0.04015` [d]. The geometry (Lt 1,024 / Ly 512 / Lp 256 / H 1,024) is the v5e
#: training view's, kept for v6 by ruling R17 (Lt / Ly) and R16 (H) on the ENCODE view's measurement
#: (`doc/v6-view-build-2026-10-19.md` §6). `scmd.train.v5e.contract` / `resolve_arm` refuse a v6 tier
#: without `core_shown` (the ambient would then be hidden, which no v6 arm is).
#:
#: `H = index_pool = 1,024` — MAINTAINER RULING R16 (2026-10-20, `doc/v6-gen1-implementation-2026-10-19.md`
#: §RULINGS), which REVERTS R9's 2,048. D1's rule (the smallest power of two >= 400 whose overflow is
#: <= 0.1%) on the encode view's FITTED ids measured 0.08% of loads overflowing at 1,024 (0.0% within
#: Lt / Lp), under the bar, so it returns 1,024; R9's 2,048 rested on the stand-in view's base-symbol
#: count (0.34%). The parameter counts are back to pilot 47,744,513 / micro 7,677,697 / small 407,473
#: [d], `<c>` = 4,212 and the input id space 4,213. `scmd.train.v5e.contract`'s relaxation (a tier pool
#: >= the view's audited H is admitted) stays: it is harmless at equality, which is what every v6 tier
#: now is. (`test_model_dv_inert.py`'s golden was captured while R9 stood; it builds the three v6
#: tiers at the golden's H, and the H move itself is pinned by `test_model_v6_tiers.py`.)
V6_N_CORE: Final[int] = 500
V6_INDEX_POOL: Final[int] = 1024
PILOT_V6: Final[ScmdConfig] = replace(PILOT_V5E, n_core=V6_N_CORE, core_shown=True,
                                      index_pool=V6_INDEX_POOL)
MICRO_V6: Final[ScmdConfig] = replace(MICRO_V5E, n_core=V6_N_CORE, core_shown=True,
                                      index_pool=V6_INDEX_POOL)
SMALL_V6: Final[ScmdConfig] = replace(SMALL_V5E, n_core=V6_N_CORE, core_shown=True,
                                      index_pool=V6_INDEX_POOL)

#: ══ A6, the dynamic vocabulary (X-083 phase 2; `scmd.model.dv`): the DV tiers ══════════════════
#:
#: `PILOT_V6` with `dv` on and what the switch makes meaningless switched off, each for its ruling:
#:   * `n_core = 0`, `core_shown = False` — R5: the 500 ambient core constants take D-ids too, so
#:     there are no static core rows (`V_out = V_tok = 2,560`) and nothing for `core_shown` to anchor;
#:   * `index_pool = 0`, `anchor = "none"` — D1 drops the η / pointer / ⟨c⟩ families: every constant
#:     is a D-id read through its declaration's anchor (R6), so there is no handle table to anchor;
#:   * `pool_own = False` — under A6 a slot's `%eqn` / `%ctor` companions are their OWN entries
#:     (design note P-2), so an entry's pooled key is already its own statement;
#:   * `n_roles = 0` — `scmd.data.view.dv_example` (`scmd-dv-example/1`) carries no row kind per
#:     entry; the entry head's KIND (constant / type) is the DV kind embedding. Restoring the role
#:     table is one field in the contract and `V5E_N_ROLES` here;
#:   * `r9_calibrate` stays ON, RESTATED over the declaration count (WP-E3): the pointer block's
#:     mass and argmax rate at t = 1 are solved to `D / (V_out + D + 4)` (`dv.dv_r9_calibrate`) —
#:     at construction on a synthetic DV batch, and again on REAL examples before a run trains
#:     (`scmd.train.run.build_runner`). WP-E2-model shipped it off; its smoke then needed
#:     `init_std = 0.1` to leave the small-init pointer saddle, which the shipped 0.02 + R9 now does
#:     for the BINDER pointers — not for the ENTRY (content) pointer (GAP-M3-006, below);
#:   * `cross_att_init_std = 0.1` — R21: the decoder cross-attention drawn 5x the shipped 0.02, the
#:     one block GAP-M3-006 localised the content saddle to (`V6_DV_CROSS_ATT_INIT_STD`);
#:   * `dynamic_size = 2,048` — R7, PROVISIONAL (`config/views/dv_capacity.json`, re-measured on the
#:     built encode view); `dv_bind_layer = n_dec // 2` (`scmd.model.dv.DvModule`).
#: `k_max` keeps its v6 value and caps NOTHING under `dv`: the encoder takes the batch's own entry
#: count (entries <= k <= |D|), and no parameter has a K axis (`k_axis_offenders`).
V6_DV_DYNAMIC_SIZE: Final[int] = 2048
#: R21 (maintainer, 2026-10-25; GAP-M3-006 closed): the DV tiers draw the decoder cross-attention at
#: 0.1 (`ScmdConfig.cross_att_init_std`); `init_std` stays 0.02 and R9 still solves `(ptr_q, balance)`
#: over the declaration count after it. A DV tier's init draw is therefore not its pre-R21 draw (the
#: cross-attention matrices x5, R9's solve with them); its `tier_key` does not move (an init is not
#: geometry, `scmd.eval.smoke.tier_key`). No other tier moves.
V6_DV_CROSS_ATT_INIT_STD: Final[float] = 0.1


def _dv_tier(c: ScmdConfig) -> ScmdConfig:
    return replace(c, n_core=0, core_shown=False, index_pool=0, anchor="none", pool_own=False,
                   n_roles=0, dv=True, dynamic_size=V6_DV_DYNAMIC_SIZE,
                   dv_bind_layer=c.n_dec // 2, cross_att_init_std=V6_DV_CROSS_ATT_INIT_STD)


PILOT_V6_DV: Final[ScmdConfig] = _dv_tier(PILOT_V6)
MICRO_V6_DV: Final[ScmdConfig] = _dv_tier(MICRO_V6)
SMALL_V6_DV: Final[ScmdConfig] = _dv_tier(SMALL_V6)

#: ══ code-tree training (`doc/tree-train/workload-2026-10-12.md`): the tree tiers ══════════════
#:
#: `MICRO_V5E` / `PILOT_V5E` with the tree decoder on, and nothing else moved: the same encoder, the
#: same decoder stack, the same `ly = 512` `pos_dec` (D9), so a tree arm and its flat control share
#: every common parameter bitwise at one `init_seed` (D15) and differ in what the decoder READS.
#:
#: `ln = 1,024` is D8.
#:
#: **`n_cons` AND `n_slots` ARE NOT HERE, ON PURPOSE (D25).** Stage 1 registered the tiers at
#: D2's 586 constructors and the vocab probe's 2,024 slots; the built sidecar has 587 and 4,674
#: (`/data/scmd/scratch/tree-train/sidecar`, vocab_sha f88228ea…), so a constant was already wrong
#: once and would be wrong again at the next vocabulary rebuild. A registered tree tier carries
#: `(0, 0)` — "not supplied" — and `Scmd` refuses to build it (`ScmdConfig.require_tree_supplied`).
#: Every builder supplies the sidecar's numbers: `build(tier, n_cons=vocab.n_cons,
#: n_slots=vocab.n_slots)` in the run wiring (`scmd.train.tree`), the checkpoint's own shapes
#: (`tree_shapes_of`) checked against the vocab at a checkpoint load, explicit overrides in tests.
TREE_LN: Final[int] = 1024
MICRO_TREE: Final[ScmdConfig] = replace(MICRO_V5E, tree=True, ln=TREE_LN)
PILOT_TREE: Final[ScmdConfig] = replace(PILOT_V5E, tree=True, ln=TREE_LN)
#: X-070's two PE arms (workload §4, D17): (a) the comparator `tree_pe = "preorder"` (`pos_dec` at
#: the node's pre-order index, clamped at `ly - 1`, D9), and (b) the struct PE plus the zero-init
#: ancestor-relation bias. Each is `PILOT_TREE` with ONE field moved, so `matched_pair_diff`
#: against X-067 reads the model tier alone. A tier rather than a config key because `[run]` has no
#: `[model]` table and a tier is what `tier_of_checkpoint` reads back off the weights (`tier_key`).
PILOT_TREE_PE: Final[ScmdConfig] = replace(PILOT_TREE, tree_pe="preorder")
PILOT_TREE_ANC: Final[ScmdConfig] = replace(PILOT_TREE, anc_bias=True)
#: A4 on corpus v6 (X-082; maintainer ruling R20, 2026-10-25: A4 = A0 + tree): `PILOT_V6` /
#: `MICRO_V6` — the shown ambient500 core (`n_core = 500`, `core_shown`), H = 1,024 — with the tree
#: decoder on (`ln = 1,024`, D8) and nothing else moved, exactly as `PILOT_TREE` is `PILOT_V5E` plus
#: the tree. The tree decoder reads a core leaf through `core_input` (`tree_decoder_input`), so the
#: ambient core reaches the decoder as it does in A0. `n_cons` / `n_slots` are the v6 sidecar's,
#: supplied at build (D25), as for every tree tier.
PILOT_V6_TREE: Final[ScmdConfig] = replace(PILOT_V6, tree=True, ln=TREE_LN)
MICRO_V6_TREE: Final[ScmdConfig] = replace(MICRO_V6, tree=True, ln=TREE_LN)
#: V-C3a on corpus v6 (WP-S2, 2026-10-26; `scmd.model.slot_graph`): A0's tiers with the mention-graph
#: block and NOTHING else moved, so `matched_pair_diff` against A0 reads the model tier alone. The arm
#: (`"mention_bias"`) is +132,144 parameters at the pilot (0.277% of 47,744,513 -> 47,876,657) and
#: +66,096 at the micro; the graph-blind twin (`"attend"`) builds no edge table and no `b_T`, 48
#: fewer. Every shared tensor is A0's at one `init_seed` (the block is drawn from
#: `derive(init_seed, "mgraph")` after R9), and the block's `out` is zero, so step 0 is A0. The
#: small rung exists for the structural tests; it has no twin.
PILOT_V6_MGRAPH: Final[ScmdConfig] = replace(PILOT_V6, slot_graph="mention_bias")
PILOT_V6_MGRAPH_ATTEND: Final[ScmdConfig] = replace(PILOT_V6, slot_graph="attend")
MICRO_V6_MGRAPH: Final[ScmdConfig] = replace(MICRO_V6, slot_graph="mention_bias")
MICRO_V6_MGRAPH_ATTEND: Final[ScmdConfig] = replace(MICRO_V6, slot_graph="attend")
SMALL_V6_MGRAPH: Final[ScmdConfig] = replace(SMALL_V6, slot_graph="mention_bias")

TIERS: Final[Mapping[str, ScmdConfig]] = {"pilot": PILOT, "main": MAIN, "micro": MICRO,
                                          "small": SMALL, "perm": PERM,
                                          "micro_l5": MICRO_L5, "micro_l14": MICRO_L14,
                                          "micro_l20": MICRO_L20,
                                          "pilot_v5": PILOT_V5,
                                          "pilot_gnn": PILOT_GNN, "micro_gnn": MICRO_GNN,
                                          "pilot_dual": PILOT_DUAL, "micro_dual": MICRO_DUAL,
                                          "micro_null": MICRO_NULL,
                                          "pilot_sig": PILOT_SIG, "micro_sig": MICRO_SIG,
                                          "pilot_gnnsig": PILOT_GNNSIG,
                                          "micro_gnnsig": MICRO_GNNSIG,
                                          "small_gnn": SMALL_GNN, "perm_gnn": PERM_GNN,
                                          "pilot_v5e": PILOT_V5E,
                                          "pilot_v5e_leancore": PILOT_V5E_LEANCORE,
                                          "pilot_v5e_top100": PILOT_V5E_TOP100,
                                          "pilot_v5e_e4d7": PILOT_V5E_E4D7,
                                          "pilot_v5e_e3d4": PILOT_V5E_E3D4,
                                          "pilot_v5e_e6d5": PILOT_V5E_E6D5,
                                          "pilot_v5e_foundation": PILOT_V5E_FOUNDATION,
                                          "pilot_v5e_leancore_shown": PILOT_V5E_LEANCORE_SHOWN,
                                          "pilot_v5e_init_shown": PILOT_V5E_INIT_SHOWN,
                                          "pilot_v5e_deep": PILOT_V5E_DEEP,
                                          "micro_v5e": MICRO_V5E, "small_v5e": SMALL_V5E,
                                          "micro_v5e_gate": MICRO_V5E_GATE,
                                          "pilot_v6": PILOT_V6, "micro_v6": MICRO_V6,
                                          "small_v6": SMALL_V6,
                                          "pilot_v6_dv": PILOT_V6_DV, "micro_v6_dv": MICRO_V6_DV,
                                          "small_v6_dv": SMALL_V6_DV,
                                          "micro_tree": MICRO_TREE, "pilot_tree": PILOT_TREE,
                                          "pilot_tree_pe": PILOT_TREE_PE,
                                          "pilot_tree_anc": PILOT_TREE_ANC,
                                          "pilot_v6_tree": PILOT_V6_TREE,
                                          "micro_v6_tree": MICRO_V6_TREE,
                                          "pilot_v6_mgraph": PILOT_V6_MGRAPH,
                                          "pilot_v6_mgraph_attend": PILOT_V6_MGRAPH_ATTEND,
                                          "micro_v6_mgraph": MICRO_V6_MGRAPH,
                                          "micro_v6_mgraph_attend": MICRO_V6_MGRAPH_ATTEND,
                                          "small_v6_mgraph": SMALL_V6_MGRAPH}


def tree_structure(parent_pos: Tensor, child: Tensor, canvas_mask: Tensor, *, rank: bool = False,
                   relations: bool = False) -> dict[str, Tensor]:
    """The canvas's tree, read off `parent_pos` and `child` alone: pre-order ranks and relations.

    `parent_pos` `(B, L)` is each position's parent's canvas position (-1 for the root), `child` its
    index among its siblings, `canvas_mask` True at real positions. Pad positions are treated as
    absent whatever they hold.

    WHY NOTHING HERE READS THE STORAGE ORDER. `scmd.data.tree.canvas.features` writes the canvas in
    pre-order, so `arange(L)` would be the pre-order index today; computing it from the structure
    instead makes `decode_tree` EQUIVARIANT to how the canvas is stored under both PEs (the property
    `test_model_tree.py` checks), so a collate that reorders, buckets or packs a canvas cannot move
    a logit. The cost is `O(L²)` booleans and one ancestor walk of the tree's depth, paid only when
    an arm needs it (`tree_pe = "preorder"` or `anc_bias`).

    * `rank` `(B, L)`: the node's index in a pre-order walk of the canvas's (partial) tree — a hole
      is one node. `rank(v) = Σ_{w anc-or-self of v} (1 + Σ_{s earlier sibling of w} |subtree(s)|)
      - 1`. Sibling order is `child`, which the batch clamps at `MAX_CHILD - 1`: siblings beyond
      index 79 tie and their ranks are then not a permutation (a contract limit, reported).
    * `rel` `(B, L, L)`: `TREE_N_REL` buckets of key `j` relative to query `i` (see `TREE_N_REL`).

    Integer sums are taken in float32 with autocast disabled, and are then exact: every partial
    sum is at most `L²` <= 2^20 < 2^24. (Under bf16 autocast they were not — ranks above 256
    rounded; `test_model_tree.py` pins the 300+-node canvas under autocast.)
    """
    b, n = parent_pos.shape
    if child.shape != (b, n) or canvas_mask.shape != (b, n):
        raise ValueError(f"parent_pos {tuple(parent_pos.shape)}, child {tuple(child.shape)} and "
                         f"canvas_mask {tuple(canvas_mask.shape)} must all be (B, L)")
    real = canvas_mask
    neg = torch.full_like(parent_pos, -1)
    par = torch.where(real, parent_pos, neg)
    # dist[b, i, j] = k iff j is the k-th ancestor of i; column `n` absorbs finished walks.
    dist = torch.zeros(b, n, n + 1, dtype=torch.int32, device=parent_pos.device)
    cur, k = par, 0
    while bool((cur >= 0).any()):
        k += 1
        if k > n:
            raise ValueError("parent_pos contains a cycle: an ancestor walk exceeded the canvas")
        has = cur >= 0
        idx = torch.where(has, cur, torch.full_like(cur, n))
        dist.scatter_(2, idx.unsqueeze(-1), torch.full_like(idx, k, dtype=torch.int32).unsqueeze(-1))
        cur = torch.where(has, par.gather(1, cur.clamp(min=0)), neg)
    dist = dist[..., :n]
    eye = torch.eye(n, dtype=torch.bool, device=parent_pos.device).unsqueeze(0) & real.unsqueeze(-1)
    pair = real.unsqueeze(-1) & real.unsqueeze(-2)
    sib = (par.unsqueeze(-1) == par.unsqueeze(-2)) & (par.unsqueeze(-1) >= 0) & pair
    earlier = sib & (child.unsqueeze(-2) < child.unsqueeze(-1))     # [i, j]: j is an earlier sibling
    out: dict[str, Tensor] = {}
    if rank:
        anc_self = (dist > 0) | eye
        size = anc_self.sum(dim=1).to(torch.float32)                 # |subtree(j)| on the canvas
        # Autocast OFF: under the training/eval bf16 autocast (§8.1) `bmm` is a lower-precision op
        # on CPU and CUDA alike, and bf16's 8-bit mantissa rounds every rank above 256 — a deep
        # node would read another node's `pos_dec` row with nothing raised.
        with torch.autocast(device_type=parent_pos.device.type, enabled=False):
            before = torch.bmm(earlier.to(torch.float32), size.unsqueeze(-1)).squeeze(-1)
            r = torch.bmm(anc_self.to(torch.float32),
                          (before + 1.0).unsqueeze(-1)).squeeze(-1) - 1.0
        out["rank"] = torch.where(real, r.round().to(torch.long), torch.zeros_like(parent_pos))
    if relations:
        later = sib & (child.unsqueeze(-2) > child.unsqueeze(-1))
        up, down = dist.to(torch.long), dist.transpose(1, 2).to(torch.long)
        rel = torch.zeros(b, n, n, dtype=torch.long, device=parent_pos.device)
        rel = torch.where((up >= 1) & (up <= 8), 1 + up, rel)
        rel = torch.where(up > 8, torch.full_like(rel, 10), rel)
        rel = torch.where((down >= 1) & (down <= 8), 10 + down, rel)
        rel = torch.where(down > 8, torch.full_like(rel, 19), rel)
        rel = torch.where(earlier, torch.full_like(rel, 20), rel)
        rel = torch.where(later, torch.full_like(rel, 21), rel)
        rel = torch.where(eye, torch.ones_like(rel), rel)
        out["rel"] = torch.where(pair, rel, torch.zeros_like(rel))
    return out


def _identity_refine(pooled: Tensor, slot_mask: Tensor, adj: Tensor, tmen: Tensor) -> Tensor:
    """V-C3a's block as it is at init, for R9's solve only (`Scmd._slot_refine`): its `out`
    projection is zero, so `pooled + Δ` IS `pooled` (Δ is ±0.0 exactly). The solve runs inside
    `_init_parameters`, before `_build_mgraph` draws the block (D15's rule), and is therefore taken
    on A0's function — which is this model's function at step 0."""
    return pooled


class Scmd(nn.Module):
    """§5's architecture. `forward` returns `(B, Ly, V + K)` logits over the augmented output space.

    Masks are REQUIRED keyword arguments throughout. GAP-M3-001 was not a missing capability — the
    skeleton's attention already accepted a key-padding mask — it was four call sites taking a
    default, so there is no default here to take.
    """

    def __init__(self, cfg: ScmdConfig) -> None:
        super().__init__()
        # D25, before anything is allocated or drawn: a tree tier is built from the sidecar's
        # vocabulary, never from a registered constant.
        cfg.require_tree_supplied()
        self.cfg = cfg
        self.encoder = SetEncoder(vocab_size=cfg.vocab_size, d=cfg.d, h=cfg.h,
                                  n_layers=cfg.n_enc, lt=cfg.lt, lp=cfg.lp,
                                  final_norm=cfg.enc_final_norm,
                                  sig_split_id=cfg.sig_split_id if cfg.dual_key else None,
                                  null_channel=cfg.null_channel,
                                  target_pointers=cfg.target_pointers,
                                  n_core=cfg.n_core, k_max=cfg.k_max,
                                  index_pool=cfg.index_pool, n_roles=cfg.n_roles,
                                  anchor=cfg.anchor, slot_pack=cfg.slot_pack,
                                  pool_own=cfg.pool_own, core_shown=cfg.core_shown,
                                  slot_graph=cfg.slot_graph)
        self.pos_dec = nn.Embedding(cfg.ly, cfg.d)
        self.dec = nn.ModuleList([DecoderLayer(cfg.d, cfg.h, causal=cfg.causal,
                                               dropout=cfg.dropout_dec)
                                  for _ in range(cfg.n_dec)])
        self.nf = nn.LayerNorm(cfg.d)
        self.ptr = PointerHead(cfg.d, key_dim=2 * cfg.d if cfg.dual_key else cfg.d,
                               gate=cfg.ptr_gate)
        #: S30's two refinement channels, or None — `"set"` builds neither and is bit-for-bit the
        #: pre-S30 model. Both refine `Encoded.pooled` only; `mem` is never touched.
        builder = resolve_encoder(cfg.encoder_kind)
        self.refiner = builder(cfg) if builder is not None else None
        self.sigbag = SigBag(cfg.d, sig_vocab=cfg.sig_vocab) if cfg.sig_bag else None
        #: What the R9 calibration did. Populated by `_init_parameters`; read by the report.
        self.r9_calibration: dict[str, float] = {}
        #: O-14, off by default. A plain attribute rather than a `ScmdConfig` field — see the module
        #: docstring — and set only through `use_flex_cross_attention`, which checks that this torch
        #: can actually provide the kernel before it says yes.
        self.flex_cross_attention: bool = False
        if cfg.slot_graph != "none":
            #: V-C3a: True until `_build_mgraph` has run. R9's solve (inside `_init_parameters`)
            #: encodes BEFORE the block exists, and `_slot_refine` hands it the identity then — the
            #: block's `out` is zero at init, so the model IS that function at that point.
            self._mgraph_pending = True
        self._init_parameters()
        if cfg.tree:
            # AFTER `_init_parameters` and its R9 solve, deliberately (D15): built earlier, the
            # tree tables would join the sorted-name draw — `tree_*` sorts last, so the existing
            # draws would survive, but the calibration batch is drawn from the SAME generator next
            # and it, and with it `ptr.balance`, would not. Built here, every shared parameter is
            # the flat model's bit for bit (`test_model_tree.py`'s pairing test).
            self._build_tree()
        if cfg.dv:
            # After the shared init, like the tree tables and for the same reason (D15's rule): the
            # DV parameters are drawn from `derive(init_seed, "dv")` alone, so a DV model's shared
            # parameters are its non-DV twin's draw and no extra global RNG is consumed.
            self._build_dv()
            if cfg.r9_calibrate:
                # R9 restated over the declaration count (WP-E3), AFTER the DV module exists (the
                # solve reads its ALLOCATE head and anchors), off its own derived generator: no
                # global RNG, and every shared parameter but `ptr_q` / `balance` is the twin's.
                self.r9_calibration = self._calibrate_dv_pointer()
        if cfg.slot_graph != "none":
            # V-C3a (WP-S2), after the shared init AND its R9 solve, as the tree and DV modules are
            # (D15's rule): the block draws from `derive(init_seed, "mgraph")` alone, so every
            # shared parameter — `ptr_q` and `balance` included — is the knob-off twin's bit for
            # bit, and its `out` is zero, so the solve taken on A0's function is this model's too.
            self._build_mgraph()

    # ── construction ─────────────────────────────────────────────────────────────────────────────
    def _init_parameters(self) -> None:
        """`N(0, init_std)` on every weight matrix and embedding, off a seeded CPU generator.

        LayerNorm keeps torch's `(1, 0)`. The generator is explicit rather than a global
        `manual_seed` because a model built inside a training script must not depend on how many
        random numbers the script drew before it — §9's two arms are supposed to differ in one flag,
        and "the AR arm was constructed second" is not that flag.
        """
        gen = torch.Generator(device="cpu").manual_seed(int(self.cfg.init_seed))
        std = self.cfg.init_std
        # R21: the cross-attention's own std, in the SAME stream (one standard-normal draw scaled),
        # so at `None` this loop is the one it always was, and set, nothing else moves.
        cross = std if self.cfg.cross_att_init_std is None else self.cfg.cross_att_init_std
        for name, p in sorted(self.named_parameters(), key=lambda kv: kv[0]):
            if p.dim() >= 2:
                with torch.no_grad():
                    p.normal_(0.0, cross if CROSS_ATT_PARAM.match(name) else std, generator=gen)
        if self.sigbag is not None:
            # The global init just wrote noise over the pad row; `padding_idx` keeps its GRADIENT
            # zero but not its value. A non-zero pad row would make every padded atom position a
            # constant bias on every bag — re-zeroed here, once, before calibration reads it.
            with torch.no_grad():
                self.sigbag.emb.weight[0].zero_()
        self.r9_calibration = self._calibrate_pointer(gen)

    def _build_tree(self) -> None:
        """The tree tables (D15-D17), built and drawn AFTER the shared init and its R9 solve.

        `skip_init` constructs each table without running torch's default init, which would draw
        from the GLOBAL generator — every value is then written from `derive(init_seed, "tree")`
        alone, so building a tree model consumes no global RNG beyond what its flat twin does, and
        two constructions are bitwise identical. N(0, `init_std`) on every table, the shared rule,
        in sorted-name order; `tree_anc` is zero, so at init the biased model computes the
        unbiased one's function.
        """
        from scmd.common.rng import derive

        cfg, d = self.cfg, self.cfg.d
        skip = torch.nn.utils.skip_init
        self.tree_cons = skip(nn.Embedding, cfg.n_cons, d)
        if cfg.tree_pe == "struct":
            self.tree_depth = skip(nn.Embedding, TREE_MAX_DEPTH, d)
            self.tree_child = skip(nn.Embedding, TREE_MAX_CHILD, d)
            self.tree_slot = skip(nn.Embedding, cfg.n_slots + 1, d)
            self.tree_path = nn.Parameter(torch.empty(TREE_PATH_LEN, TREE_PATH_CODES, d))
        if cfg.anc_bias:
            self.tree_anc = nn.Parameter(torch.zeros(cfg.n_dec, cfg.h, TREE_N_REL))
        gen = torch.Generator(device="cpu").manual_seed(derive(int(cfg.init_seed), "tree"))
        with torch.no_grad():
            for name, p in sorted(self.named_parameters(), key=lambda kv: kv[0]):
                if name.startswith("tree_") and name != "tree_anc":
                    p.normal_(0.0, cfg.init_std, generator=gen)

    def _build_dv(self) -> None:
        """`scmd.model.dv.DvModule`, built without torch's default init (no global RNG) and drawn
        N(0, `init_std`) from `derive(init_seed, "dv")` (`bind` and the allocate bias at zero)."""
        from scmd.common.rng import derive
        from scmd.model.dv import DvModule

        cfg = self.cfg
        # torch's default init of the new Linear/Embedding draws from the GLOBAL generator; the fork
        # restores its state, so building a DV model consumes exactly what its non-DV twin does.
        with torch.random.fork_rng(devices=[]):
            self.dv = DvModule(cfg.d, bind=cfg.dv_bind_layer > 0)
        gen = torch.Generator(device="cpu").manual_seed(derive(int(cfg.init_seed), "dv"))
        self.dv.init_(gen, cfg.init_std)

    def _build_mgraph(self) -> None:
        """`scmd.model.slot_graph.SlotMentionBias` as `Scmd.mgraph`, in `cfg.slot_graph`'s mode.

        Its constructor skips torch's default init (no global RNG) and draws Q, K, V N(0,
        `init_std`) in sorted-name order from the generator handed to it — here
        `derive(init_seed, "mgraph")` — with `out`, the edge table and `b_T` at zero. So two
        constructions are bitwise identical, the arm and its graph-blind twin share Q/K/V/out at one
        seed, and building either consumes exactly the global RNG its knob-off twin does."""
        from scmd.common.rng import derive
        from scmd.model.slot_graph import SlotMentionBias

        cfg = self.cfg
        gen = torch.Generator(device="cpu").manual_seed(derive(int(cfg.init_seed), "mgraph"))
        self.mgraph = SlotMentionBias(cfg.d, mode=cfg.slot_graph, generator=gen,
                                      init_std=cfg.init_std)
        self._mgraph_pending = False

    def _slot_refine(self) -> Any:
        """What `Scmd.encode` hands the encoder as `slot_refine`: None with the knob off, the block
        with it on — and, only during construction (R9's solve runs before `_build_mgraph`), the
        identity, which is the block's exact function at init (its `out` is zero)."""
        if self.cfg.slot_graph == "none":
            return None
        if self._mgraph_pending:
            return _identity_refine
        return self.mgraph

    def _calibrate_dv_pointer(self) -> dict[str, float]:
        """R9 for a DV model (`scmd.model.dv.dv_r9_calibrate`) on a seeded synthetic DV batch
        (`dv_calibration_batch`, `derive(init_seed, "dv/r9")`), canvas `ceil(Ly / b)` positions
        as the non-DV solve sizes it."""
        from scmd.common.rng import derive
        from scmd.model.dv import dv_calibration_batch, dv_r9_calibrate

        cfg = self.cfg
        gen = torch.Generator(device="cpu").manual_seed(derive(int(cfg.init_seed), "dv/r9"))
        batch = dv_calibration_batch(cfg, gen)
        b = int(batch["premise"].shape[0])
        ly = max(1, min(cfg.ly, -(-cfg.ly // b)))
        return dv_r9_calibrate(self, batch, ly=ly, source="synthetic")

    def _calibration_batch(self, gen: torch.Generator) -> dict[str, Tensor]:
        """A seeded synthetic batch at the SHIPPED `K`, `Lt` and `Lp`, over `r9_cal_examples`.

        THREE SIZING DECISIONS, ALL MEASURED RATHER THAN CHOSEN:

        * **Full `K` and full `Lp`.** An earlier version reduced `K` to 8 to save a second, and the
          reduction did not transfer: the argmax rate it produced at `K = 64` was 0 over 12,288
          positions at the main tier. Pointer logits are correlated across slots (cosine 0.97), so
          `max` over 64 depends on `K` in a way their standard deviation does not show.
        * **Several EXAMPLES, `Ly` reduced to keep the position count.** The argmax rate is an
          example-level property at init — per-example median 0.0000, max 0.1198 over 32 fresh pilot
          examples **[m]** — so one example gives a sample with no across-example variation and a
          realised rate anywhere in `[0.0, 0.31]`. `r9_cal_examples` carries the numbers.
        * **Every slot real.** Absent slots are `-inf`, so including them would make the solved
          balance depend on how much padding the calibration batch happened to carry.

        `y_noisy` is entirely `<mask>` — the `t = 1` endpoint, where every reverse trajectory starts
        and where the pointer head's competitiveness actually matters.
        """
        cfg = self.cfg
        b, k = cfg.r9_cal_examples, cfg.k_max
        ly = max(1, min(cfg.ly, -(-cfg.ly // b)))       # ceil-divide: b·ly ≈ Ly positions in total
        # `v_out`: a core arm's core rows are read like any other token. `vocab_size` without one.
        lo, hi = N_SPECIAL, cfg.v_out

        def ids(*shape: int) -> Tensor:
            return torch.randint(lo, hi, shape, generator=gen, dtype=torch.long)

        lens = torch.randint(max(1, cfg.lp // 2), cfg.lp + 1, (b, k), generator=gen)
        out = {
            "target": ids(b, cfg.lt),
            "target_mask": torch.ones(b, cfg.lt, dtype=torch.bool),
            "premise": ids(b, k, cfg.lp),
            "premise_len": lens.to(torch.long),
            "premise_mask": torch.ones(b, k, dtype=torch.bool),
            "y_noisy": torch.full((b, ly), MASK_ID, dtype=torch.long),
        }
        if cfg.pool_own:
            # A synthetic slot has no companions, so its own statement is the whole slot.
            out["premise_own_len"] = lens.to(torch.long)
        if cfg.encoder_kind == "gnn_mp":
            # Seeded Erdős–Rényi at `R9_CAL_EDGE_DENSITY` — R9 must calibrate against a refiner
            # state real batches visit, and an empty graph calibrates a model that never runs. The
            # leakage rule holds even synthetically: node 0 edgeless, no self-edges.
            adj = torch.rand(b, k + 1, k + 1, generator=gen) < R9_CAL_EDGE_DENSITY
            adj[:, 0, :] = False
            adj[:, :, 0] = False
            diag = torch.arange(k + 1)
            adj[:, diag, diag] = False
            out["slot_adj"] = adj
        if cfg.sig_bag:
            # 24 atoms/slot = the export caps (conclusion 8 + 4 binders x 4, see
            # `scmd.data.depgraph.SIG_ATOMS_MAX` — a literal here because M3 does not import M2).
            out["slot_sig"] = torch.randint(1, cfg.sig_vocab, (b, k + 1, 24), generator=gen,
                                            dtype=torch.long)
        if cfg.dual_key:
            # R9 MUST CALIBRATE AGAINST A STATE REAL BATCHES VISIT — `R9_CAL_EDGE_DENSITY`'s rule,
            # and the failure mode here is the same shape as an empty graph. Uniform ids carry the
            # marker only by accident (~1/V per token), so without this the whole batch takes the
            # `no_sig` fallback and the balance is solved against a model whose second half is one
            # constant on every slot.
            prem, lens_l = out["premise"], out["premise_len"]
            # An ACCIDENTAL marker moves the split, because the split takes the FIRST occurrence.
            # Clear them before planting, or the planted position is not the one that fires.
            other = cfg.sig_split_id + 1 if cfg.sig_split_id + 1 < hi else cfg.sig_split_id - 1
            prem = torch.where(prem == cfg.sig_split_id, torch.full_like(prem, other), prem)
            # The measured shares: the suffix is 28.9% of a d8 slot's tokens, and 0.9694 of slots
            # carry a marker at all (`doc/` — the S34 producer re-derives both from the shards).
            at = torch.clamp((lens_l.to(torch.float32) * (1.0 - 0.289)).long(), min=1)
            at = torch.minimum(at, lens_l - 2)
            has = (torch.rand(b, k, generator=gen) < 0.9694) & (lens_l >= 3)
            plant = torch.zeros_like(prem, dtype=torch.bool)
            plant.scatter_(2, torch.clamp(at, min=0).unsqueeze(-1), has.unsqueeze(-1))
            out["premise"] = torch.where(plant, torch.full_like(prem, cfg.sig_split_id), prem)
            out["cal_sig_frac"] = has.to(torch.float32).mean()
        # corpus v5e. Drawn AFTER everything above, so a pre-v5e config consumes exactly the
        # generator stream it always did and its solve is bit-identical (the defaults golden).
        if cfg.index_pool:
            out.update(self._calibration_indices(gen, out["target"], out["premise"]))
        if cfg.n_roles:
            out["premise_role"] = torch.randint(ROLE_FIRST_KIND, cfg.n_roles, (b, k),
                                                generator=gen, dtype=torch.long)
        return out

    def _calibration_indices(self, gen: torch.Generator, target: Tensor,
                             premise: Tensor) -> dict[str, Tensor]:
        """The v5e slot format, synthetically, written into `target`/`premise` IN PLACE.

        Each example's `K` slots take `K` distinct handles out of `H` (the per-load injection) and
        every slot view opens with its own handle token. Elsewhere `_CAL_INDEX_SHARE` of positions
        carry an index token — half another slot's handle, half a handle no slot carries — and
        `_CAL_OVERFLOW_SHARE` carry `<c>`. Returns the `slot_handle` the batch needs.
        """
        cfg = self.cfg
        b, k, h = premise.shape[0], premise.shape[1], cfg.index_pool
        perm = torch.argsort(torch.rand(b, h, generator=gen), dim=1)
        shown, free = perm[:, :k], perm[:, k:]

        def plant(ids: Tensor) -> Tensor:
            flat = ids.reshape(b, -1)
            n = flat.shape[1]
            u = torch.rand(b, n, generator=gen)
            anchored = cfg.index_base + shown.gather(
                1, torch.randint(0, k, (b, n), generator=gen))
            unanchored = anchored if free.shape[1] == 0 else cfg.index_base + free.gather(
                1, torch.randint(0, free.shape[1], (b, n), generator=gen))
            half = _CAL_INDEX_SHARE / 2
            flat = torch.where(u < half, anchored, torch.where(u < 2 * half, unanchored, flat))
            over = (u >= 2 * half) & (u < 2 * half + _CAL_OVERFLOW_SHARE)
            return torch.where(over, torch.full_like(flat, cfg.overflow_id), flat).view_as(ids)

        target.copy_(plant(target))
        premise.copy_(plant(premise))
        premise[:, :, 0] = cfg.index_base + shown
        return {"slot_handle": shown.contiguous()}

    def _calibrate_pointer(self, gen: torch.Generator) -> dict[str, float]:
        """Fix 6: solve `(ptr_q` scale, `balance)` against BOTH pre-registered R9 bands at once.

        ONE encoder pass and one decoder pass. The decoder hidden state is cached across the two
        logit evaluations (before and after) because only the pointer head's output changes —
        re-running the decoder to observe a change in `ptr_q` would re-derive a quantity that did not
        move.

        Returns the record the report reads. `r9_calibrate = False` records the same fields with both
        knobs neutral, so "did not calibrate" and "calibrated to no change" are distinguishable in
        committed evidence rather than only in the config.
        """
        cfg = self.cfg
        if cfg.dv:
            # R9's band is `K/(V+K)` over a static K; under A6 the output is a pointer over each
            # example's declarations, so the solve is RESTATED over the declaration count and runs
            # once the DV module exists (`_calibrate_dv_pointer`, WP-E3). This placeholder record
            # stands only when `r9_calibrate` is off: it says the solve was skipped, not that it held.
            return {"scale": 1.0, "balance": 0.0, "bracketed": 0.0, "cal_edge_density": 0.0,
                    "cal_sig_frac": 0.0, "mass_before": float("nan"), "mass_after": float("nan"),
                    "argmax_rate": float("nan"), "target_mass": float("nan"),
                    "target_argmax": float("nan"), "cal_k": 0.0, "cal_positions": 0.0,
                    "exchangeable_mass": float("nan"), "dv_skipped": 1.0}
        batch = self._calibration_batch(gen)
        with torch.no_grad():
            enc = self.encode(batch["target"], batch["premise"],
                              target_mask=batch["target_mask"],
                              premise_len=batch["premise_len"],
                              premise_mask=batch["premise_mask"],
                              slot_adj=batch.get("slot_adj"),
                              slot_sig=batch.get("slot_sig"),
                              slot_handle=batch.get("slot_handle"),
                              premise_role=batch.get("premise_role"),
                              premise_own_len=batch.get("premise_own_len"))
            x = self._decoder_hidden(enc, batch["y_noisy"])
            vocab_logits = F.linear(x, self.encoder.emb.weight)
            ptr_logits = self.ptr.logits(x, enc.pooled, enc.slot_mask)
            k = int(enc.pooled.shape[1])
            # `v_out`, not `vocab_size`: a core arm's exchangeable point counts its core rows,
            # which is what makes R9's band a property of each arm's own output space.
            exch = exchangeable_pointer_mass(cfg.v_out, k)
            before = float(pointer_mass(apply_output_constraints(vocab_logits, ptr_logits),
                                        cfg.v_out).mean())
            scale, balance, bracketed = 1.0, 0.0, False
            if cfg.r9_calibrate and self.ptr.gate is not None:
                # RV-07(c): the gate IS the pointer mass, so R9 sets its bias to the exchangeable
                # point (times the pre-registered ratio) and leaves `ptr_q` and `balance` alone —
                # `balance` cancels inside the slot softmax and is inert under the gate.
                m = min(max(cfg.r9_target_ratio * exch, 1e-6), 1.0 - 1e-6)
                self.ptr.gate.weight.zero_()
                self.ptr.gate.bias.fill_(math.log(m / (1.0 - m)))
                bracketed = True
            elif cfg.r9_calibrate:
                sol = r9_calibrate(vocab_logits, ptr_logits,
                                   target_mass=cfg.r9_target_ratio * exch,
                                   target_argmax=cfg.r9_target_argmax_ratio * exch)
                scale, balance, bracketed = sol.spread_scale, sol.balance, sol.bracketed
                self.ptr.ptr_q.weight.mul_(scale)
                self.ptr.balance.fill_(balance)
                ptr_logits = self.ptr.logits(x, enc.pooled, enc.slot_mask)
            if self.ptr.gate is not None:
                joint = gated_output(vocab_logits, ptr_logits, self.ptr.gate(x))
            else:
                joint = apply_output_constraints(vocab_logits, ptr_logits)
            after = float(pointer_mass(joint, cfg.v_out).mean())
            argmax = float(pointer_argmax_rate(joint, cfg.v_out))
        rec_density = R9_CAL_EDGE_DENSITY if cfg.encoder_kind == "gnn_mp" else 0.0
        # The dual arm's analogue of `cal_edge_density`: what fraction of the synthetic slots
        # actually carried the split marker, so no committed R9 number rests on it silently.
        rec_sig = float(batch["cal_sig_frac"]) if "cal_sig_frac" in batch else 0.0
        return {"scale": scale, "balance": balance, "bracketed": float(bracketed),
                "cal_edge_density": rec_density, "cal_sig_frac": rec_sig,
                "mass_before": before, "mass_after": after, "argmax_rate": argmax,
                "target_mass": cfg.r9_target_ratio * exch,
                "target_argmax": cfg.r9_target_argmax_ratio * exch,
                "cal_k": float(k), "cal_positions": float(batch["y_noisy"].numel()),
                "exchangeable_mass": exch}

    # ── the speed knobs (see the module docstring) ───────────────────────────────────────────────
    def use_flex_cross_attention(self, enabled: bool = True) -> Scmd:
        """O-14: route the decoder's cross-attention through a FlexAttention `BlockMask`.

        Returns `self`, so a construction site reads as one expression. Checks availability EAGERLY
        rather than at the first forward pass: `flex_attention_ops()` raises
        `FlexAttentionUnavailable` naming the torch version, and finding that out at step 1 of a
        six-day run — or, worse, not finding it out because something caught it into a dense
        fall-back — is the failure this whole path is written against.

        Changes no parameter and no shape, so `n_params()`, `state_dict()` and the `matched_ar()`
        relationship are all untouched. Cross-attention is never causal in either arm, so the two
        arms take the identical code path here; `MATCHED_FIELDS` nonetheless keeps the setting equal
        between them, because a kill gate should not have to argue that a kernel difference was
        harmless.
        """
        if enabled:
            flex_attention_ops()            # raises here, or not at all
        self.flex_cross_attention = bool(enabled)
        return self

    # ── the forward path ─────────────────────────────────────────────────────────────────────────
    def encode(self, target: Tensor, premise: Tensor, *, target_mask: Tensor,
               premise_len: Tensor, premise_mask: Tensor, slot_adj: Tensor | None = None,
               slot_sig: Tensor | None = None, slot_handle: Tensor | None = None,
               premise_role: Tensor | None = None, premise_own_len: Tensor | None = None,
               q_len: int | None = None) -> Encoded:
        """The half that does not change between denoising steps. Call it once per repair loop.

        corpus v5e geometry: `premise_own_len` is each slot's own-statement length, read only by a
        `pool_own` model (and refused by any other); `q_len` is the proof canvas the decoder will
        run at, so a length-bucketed batch builds its `BlockMask` once at its own length rather than
        at `Ly` and again in the decoder.

        The `BlockMask` is built HERE, once, and reaches every one of the `n_dec` decoder layers as
        the same object. That is what `tools/measure/arch_bench.py` measured — it builds one per
        step and shares it — and building one per layer instead would price `n_dec` constructions
        against a measurement that priced one.

        S30: `slot_adj`/`slot_sig` are the run-time channels `scmd.data.depgraph` computes, and the
        refusals run BOTH WAYS — a graph model without its graph is GAP-M3-001's shape again, and a
        set model handed a graph is a mislabeled arm in a comparison. The GAP-M3-001 rule ("no
        defaults to take") is met by construction: `collate` only ships a key when the run wired
        the index, and `build_runner` wires the index exactly when the tier declares the channel.

        corpus v5e: `slot_handle` and `premise_role` are the same kind of channel and are refused
        the same way, both ways, by `SetEncoder.forward` (presence and shape, never a device value).
        """
        if self.cfg.dv:
            raise ValueError("a dv=True model is driven through encode_dv(batch) / decode_dv: its "
                             "entities are D-ids read through their anchors (R6), and a static-id "
                             "batch has none")
        if self.refiner is None and slot_adj is not None:
            raise ValueError("this model is encoder_kind='set' and received slot_adj — the batch "
                             "was collated for a graph arm; a set model that silently ignores the "
                             "channel is a mislabeled arm in a comparison")
        if self.refiner is not None and slot_adj is None:
            raise ValueError("encoder_kind='gnn_mp' requires slot_adj; a graph model without its "
                             "graph trains and is not the pre-registered arm (GAP-M3-001's rule: "
                             "nothing here takes a default)")
        if self.sigbag is None and slot_sig is not None:
            raise ValueError("this model has sig_bag=False and received slot_sig — the batch was "
                             "collated for a signature arm")
        if self.sigbag is not None and slot_sig is None:
            raise ValueError("sig_bag=True requires slot_sig; the bag channel has no default")
        # The pointer head's input embedding is handed to the encoder so a TARGET pointer
        # (corpus_v5c, ruling 2) is embedded exactly as a proof pointer is; a model built with
        # `target_pointers = False` never calls it.
        enc = self.encoder(target, target_mask, premise, premise_len, premise_mask,
                           target_ptr_embed=self.ptr.input_embedding,
                           slot_handle=slot_handle, premise_role=premise_role,
                           slot_in=self.ptr.ptr_in, premise_own_len=premise_own_len,
                           slot_refine=self._slot_refine())
        if self.refiner is not None or self.sigbag is not None:
            pooled = enc.pooled
            # The target summary: masked mean over the target's own encoder states — arithmetic on
            # `mem`, zero new parameters. Node 0's seat in the graph, and the bag's row 0 consumer.
            tmask = target_mask.unsqueeze(-1).to(pooled.dtype)
            tsum = (enc.mem[:, : target.shape[1]] * tmask).sum(1) / tmask.sum(1).clamp(min=1.0)
            if self.sigbag is not None:
                bag = self.sigbag(slot_sig)
                # Pad slots stay EXACTLY zero: their `slot_sig` rows are all-pad by collate, so
                # their bags are exactly zero; the mask multiply is belt on braces.
                pooled = pooled + bag[:, 1:, :] * enc.slot_mask.unsqueeze(-1).to(pooled.dtype)
                tsum = tsum + bag[:, 0, :]
            if self.refiner is not None:
                pooled, tsum = self.refiner(pooled, enc.slot_mask, tsum, slot_adj)
            enc = replace(enc, pooled=pooled)
        if self.flex_cross_attention:
            enc = replace(enc, mem_block_mask=cross_attention_block_mask(
                enc.mem_mask, q_len=self.cfg.ly if q_len is None else int(q_len)))
        return enc

    def decoder_input(self, enc: Encoded, y_noisy: Tensor) -> Tensor:
        """Fix 4, made explicit: what the decoder reads at each of the `Ly` proof positions.

        A vocab id embeds normally. A RESOLVED POINTER id `V + k` embeds as
        `emb(PREMISE_ID) + ptr_in(pooled[k])` — §5.3 states the output space and never states this,
        and every alternative fails a property the rest of the module has: a per-slot input table is
        a `K`-indexed parameter, the raw premise text is the wrong length, and a bare `<premise>`
        token loses which premise, so a repair round cannot read its own previous choice.

        corpus v5e: the pointer offset is `V_out` (a core arm's core rows are vocabulary, written
        and read like any token), and with index tokens a pointer also adds its slot's handle row —
        `pointer_input`. An index id is never a proof token, so it is kept OUT of the pointer range
        and reaches `emb` out of range, which raises; the clamp in `split_ptr_in_ids` would
        otherwise read it as slot `k_max - 1`.
        """
        cfg = self.cfg
        if y_noisy.shape[1] > cfg.ly:
            raise ValueError(f"proof block is {y_noisy.shape[1]} positions but Ly is {cfg.ly}")
        tok, slot, is_ptr = split_ptr_in_ids(y_noisy, cfg.v_out, cfg.k_max)
        if cfg.index_pool:
            is_ptr = is_ptr & (y_noisy < cfg.index_base)
            tok = torch.where(is_ptr, tok, y_noisy)
        pos = torch.arange(y_noisy.shape[1], device=y_noisy.device)
        x = self.encoder.emb(tok) + self.pos_dec(pos)
        if bool(is_ptr.any()):
            x = x + is_ptr.unsqueeze(-1).to(x.dtype) * self.pointer_input(enc, slot)
        if cfg.core_shown:
            x = self.core_input(enc, y_noisy, x)
        return x

    def core_input(self, enc: Encoded, y_noisy: Tensor, x: Tensor) -> Tensor:
        """`core_shown`: a CORE id the decoder reads adds `ptr_in(pooled[j])` for the slot `j` showing
        its constant — the content term a pointer to that slot adds — and nothing where no slot shows
        it. The id itself stays the static row (`emb`). A one-hot match against `enc.slot_core` and a
        `bmm`, as the encoder's `_anchor_core`: no data-dependent shape, `x` kept bit for bit off the
        matched positions."""
        if enc.slot_core is None:
            raise ValueError("a core_shown model's Encoded carries slot_core; this one has none — "
                             "it was not produced by this model's encode()")
        vec = self.ptr.ptr_in(enc.pooled)
        return self.encoder._anchor_core(x, y_noisy, enc.slot_core, vec)

    def pointer_input(self, enc: Encoded, slot: Tensor) -> Tensor:
        """What a resolved pointer to `slot` adds to `emb(<premise>)`, `(B, T, d)`.

        `ptr_in(pooled[slot])` (fix 4), plus — with index tokens — `IDX[slot_handle[slot]]`, the
        slot's own handle row, so the decoder reads a pointer and an index token for the same
        constant through a shared vector. Both terms are gathers, so slot-permutation-safe.
        """
        e = self.ptr.input_embedding(enc.pooled, slot)
        if self.cfg.index_pool:
            if enc.slot_handle is None:
                raise ValueError("a v5e model's Encoded carries slot_handle; this one has none — "
                                 "it was not produced by this model's encode()")
            e = e + self.encoder.handle_embedding(enc.slot_handle, slot)
        return e

    def _decoder_hidden(self, enc: Encoded, y_noisy: Tensor,
                        y_perturb: Tensor | None = None) -> Tensor:
        """The decoder stack's normalised output, `(B, Ly, d)` — everything before either head."""
        x = self.decoder_input(enc, y_noisy)
        if y_perturb is not None:
            # A diagnostic seam, not a modelling feature: it is how the causality test takes
            # d(logits)/d(input) and shows the AR arm's Jacobian is strictly lower-triangular.
            # `plan/P4-model/objective.md` asks for causality "by gradient, not just by behaviour",
            # and behaviour alone cannot distinguish "position 7 does not affect position 3" from
            # "position 7 happened not to change the argmax".
            x = x + y_perturb
        bm = enc.mem_block_mask
        if bm is not None and int(bm.shape[-2]) != x.shape[1]:
            # A `BlockMask` is keyed by QUERY length, and `encode` built the one for the full `Ly`
            # because that is the only length any real path uses: training masks all `Ly` proof
            # slots and the sampler predicts all of them, `<pad>` included. A short proof block
            # comes only from `_calibrate_pointer` (which runs before either knob is on) and from
            # tests. Rebuilding is the graceful degradation; falling through to the dense kernel
            # here would be the silent one, and this file does not do those.
            bm = cross_attention_block_mask(enc.mem_mask, q_len=x.shape[1])
        for layer in self.dec:
            x = layer(x, mem=enc.mem, mem_mask=enc.mem_mask, mem_block_mask=bm)
        return self.nf(x)

    def decode(self, enc: Encoded, y_noisy: Tensor, *,
               y_perturb: Tensor | None = None) -> Tensor:
        """`Encoded` + `(B, Ly)` noisy proof -> `(B, Ly, V + K)` constrained logits."""
        if self.cfg.dv:
            raise ValueError("a dv=True model decodes through decode_dv (joint DV columns)")
        x = self._decoder_hidden(enc, y_noisy, y_perturb)
        # Tied: `F.linear` against the embedding table rather than a second `nn.Linear` whose weight
        # is reassigned. Reassignment works and `parameters()` dedups it, but it leaves a
        # `head.weight` in `named_parameters()` that a reader has to know is not really there.
        vocab_logits = F.linear(x, self.encoder.emb.weight)
        ptr_logits = self.ptr.logits(x, enc.pooled, enc.slot_mask)
        if self.ptr.gate is not None:
            return gated_output(vocab_logits, ptr_logits, self.ptr.gate(x))
        return apply_output_constraints(vocab_logits, ptr_logits)

    # ── A6's dynamic vocabulary (`ScmdConfig.dv`, `scmd.model.dv`) ──────────────────────────────
    def _require_dv(self) -> None:
        if not self.cfg.dv:
            raise ValueError("encode_dv / decode_dv need a dv=True model")

    def encode_dv(self, batch: Mapping[str, Tensor]) -> Any:
        """A DV batch (`scmd.model.dv`'s docstring) -> `DvEncoded`. Once per repair loop.

        ONLY THE BATCH'S TENSORS REACH THE COMPILED FUNCTION (`_encode_dv_tensors`, what
        `compile_model` compiles). A collated A6 batch also carries Python values — `spans`, a list
        of per-example proof spans; `dv_layout` — that the encoder never reads, and handed the whole
        dict dynamo guarded on them (`not batch['spans'][0]`) and recompiled whenever one changed:
        A6's third pre-flight (ws-rtx5080-top, 2026-11-10) spent `encode_dv`'s 64 recompiles and fell
        back to eager. The flat path never passed a dict (`objective.encode_batch` hands `encode`
        its tensors)."""
        self._require_dv()
        return self._encode_dv_tensors({k: v for k, v in batch.items() if isinstance(v, Tensor)})

    def _encode_dv_tensors(self, batch: Mapping[str, Tensor]) -> Any:
        """`encode_dv` over the batch's tensors alone — the entry point `compile_model` compiles."""
        from scmd.model.dv import dv_encode

        denc = dv_encode(self, batch)
        if self.flex_cross_attention:
            # AT THE BATCH'S OWN PROOF CANVAS, as `objective.encode_batch` gives the flat path
            # (`q_len`). A6's training and in-loop eval batches are LENGTH-BUCKETED (`len_bucket`,
            # 16…Ly), so a mask built at `Ly` made `dv_hidden` rebuild it inside the COMPILED decode,
            # where Inductor fused the mask's construction into the flex kernel and that kernel
            # touched illegal memory on the card: A6's second pre-flight (ws-rtx5080-top, 2026-11-10)
            # and the bisect that localised it — compile AND flex together, eager flex and compiled
            # dense both clean (`/data/scmd/scratch/v6/science/a6-gpu-diag/top-gpu0/`). A batch with
            # no `proof` (none today) is built at `Ly`, the length every sampling canvas has.
            q_len = int(batch["proof"].shape[1]) if "proof" in batch else int(self.cfg.ly)
            enc = replace(denc.enc, mem_block_mask=cross_attention_block_mask(
                denc.enc.mem_mask, q_len=q_len))
            denc = replace(denc, enc=enc)
        return denc

    def decode_dv(self, denc: Any, y: Tensor) -> Tensor:
        """`DvEncoded` + `(B, Ly)` canvas in joint DV columns -> `(B, Ly, n_out)` logits over
        `dv_layout(denc, Ly)`'s `[V_out | K | Lt | Ly | 4]`."""
        from scmd.model.dv import dv_decode

        self._require_dv()
        return dv_decode(self, denc, y)

    def dv_layout(self, denc: Any, ly: int) -> Any:
        """The joint output columns of a batch encoded as `denc` with a proof canvas of `ly`."""
        from scmd.model.dv import DvLayout

        self._require_dv()
        return DvLayout(self.cfg.v_out, int(denc.pooled.shape[1]),
                        int(denc.target_states.shape[1]), int(ly))

    # ── the tree decoder (`ScmdConfig.tree`) ─────────────────────────────────────────────────────
    def _check_tree_batch(self, tb: Mapping[str, Tensor]) -> None:
        """Presence, dtype and shape — never a device value, so no sync and no graph break."""
        if not self.cfg.tree:
            raise ValueError("decode_tree on a model built with tree=False: there are no "
                             "constructor rows to read a canvas with")
        missing = [k for k in TREE_INPUT_KEYS if k not in tb]
        if missing:
            raise ValueError(f"the tree batch is missing {missing}; `collate_tree` ships every "
                             "key in TREE_BATCH_KEYS and nothing here takes a default (GAP-M3-001)")
        canvas, real = tb["canvas"], tb["canvas_mask"]
        if real.dtype != torch.bool:
            raise TypeError(f"canvas_mask must be bool (True == real position), got {real.dtype}")
        if canvas.dim() != 2 or real.shape != canvas.shape:
            raise ValueError(f"canvas {tuple(canvas.shape)} and canvas_mask {tuple(real.shape)} "
                             "must both be (B, Ln)")
        b, n = canvas.shape
        if n > self.cfg.tree_ln:
            raise ValueError(f"the canvas is {n} positions but the model's cap is "
                             f"{self.cfg.tree_ln}")
        for k in ("depth", "child", "parent_cons", "slot", "parent_pos"):
            if tb[k].shape != canvas.shape:
                raise ValueError(f"{k} is {tuple(tb[k].shape)}, the canvas is {tuple(canvas.shape)}")
        if tb["path"].shape != (b, n, TREE_PATH_LEN):
            raise ValueError(f"path is {tuple(tb['path'].shape)}, expected {(b, n, TREE_PATH_LEN)}")

    def tree_decoder_input(self, enc: Encoded, tb: Mapping[str, Tensor], *,
                           rank: Tensor | None = None) -> Tensor:
        """What the decoder reads at each canvas position, `(B, Ln, d)`.

        The INPUT id is read by range (`scmd.data.tree.types`, `canvas`): `[0, V_out)` a token or
        core row (`<mask>` at a hole, `⟨self⟩`, `<pad>` past the tree — all `encoder.emb`, tied),
        `[V_out, V_out + k_max)` a resolved pointer (`emb(<premise>) + pointer_input`, exactly the
        flat path's), `[cons_base, cons_base + n_cons)` a constructor (`tree_cons`, the row its
        logit is read against). An index id is not a canvas id and reaches `emb` out of range,
        which raises, as in `decoder_input`.

        Plus the decoder PE (D17): `"struct"` adds depth + child + the parent's constructor row +
        slot + path code; `"preorder"` adds `pos_dec` at the node's pre-order index, clamped at
        `ly - 1` (D9) — computed from the structure, never from where the node is stored.
        `rank` lets `decode_tree` pass the ranks it already computed alongside the relations.

        `core_shown` (R20, 2026-10-25: A4 = A0 + tree): a CORE leaf — an id in `[V_tok, V_out)` —
        adds `core_input`'s `ptr_in(pooled[j])` for the slot `j` showing its constant, exactly the
        content term the flat `decoder_input` adds to a core token, and at the same point (after the
        id's row and the pointer term, before the PE); a constructor, a token, a pointer, a pad or a
        core leaf no slot shows keeps `x` bit for bit (`Encoder._anchor_core`'s `torch.where`).
        """
        cfg = self.cfg
        self._check_tree_batch(tb)
        canvas, real = tb["canvas"], tb["canvas_mask"]
        zero = torch.zeros_like(canvas)
        is_cons = canvas >= cfg.cons_base
        leaf = torch.where(is_cons, zero, canvas)
        tok, slot, is_ptr = split_ptr_in_ids(leaf, cfg.v_out, cfg.k_max)
        is_ptr = is_ptr & (leaf < cfg.index_base)
        tok = torch.where(is_ptr, tok, leaf)
        x = self.encoder.emb(tok)
        cons = self.tree_cons(torch.where(is_cons, canvas - cfg.cons_base, zero))
        x = torch.where(is_cons.unsqueeze(-1), cons, x)
        if bool(is_ptr.any()):
            x = x + is_ptr.unsqueeze(-1).to(x.dtype) * self.pointer_input(enc, slot)
        if cfg.core_shown:
            # `leaf`, not `canvas`: a constructor position reads id 0 there, which is no core id
            x = self.core_input(enc, leaf, x)
        if cfg.tree_pe == "struct":
            # Pad positions read row 0 of every table, whatever the collate left there: they are
            # hidden as keys and never scored, so only an index error could come from them.
            def at(key: str) -> Tensor:
                return torch.where(real, tb[key], zero)

            pc = at("parent_cons")
            pe = (self.tree_depth(at("depth")) + self.tree_child(at("child"))
                  + (pc > 0).unsqueeze(-1).to(x.dtype) * self.tree_cons((pc - 1).clamp(min=0))
                  + self.tree_slot(torch.where(real, tb["slot"] + 1, zero)))
            code = torch.where(real.unsqueeze(-1), tb["path"], 0).clamp(max=TREE_PATH_CODES)
            lvl = torch.arange(TREE_PATH_LEN, device=canvas.device) * TREE_PATH_CODES
            rows = F.embedding(lvl + (code - 1).clamp(min=0),
                               self.tree_path.reshape(-1, cfg.d))      # (B, Ln, PATH_LEN, d)
            pe = pe + ((code > 0).unsqueeze(-1).to(x.dtype) * rows).sum(dim=-2)
            x = x + pe
        else:
            if rank is None:
                rank = tree_structure(tb["parent_pos"], tb["child"], real, rank=True)["rank"]
            x = x + self.pos_dec(rank.clamp(max=cfg.ly - 1))
        return x

    def decode_tree(self, enc: Encoded, tb: Mapping[str, Tensor]) -> Tensor:
        """`Encoded` + a tree batch (`TREE_INPUT_KEYS`) -> `(B, Ln, V_out + K + n_cons)` logits.

        The flat path's decoder stack, run over the node canvas: the SELF-attention hides pad rows
        through `canvas_mask` (tree mode only — `DecoderLayer.forward` says why the flat path keeps
        `None`), optionally adds the ancestor-relation bias, and cross-attends to the encoded
        TARGET and `BASE` exactly as `decode` does. `causal` (the TreeAr control) masks by storage
        order, which `collate_tree` makes pre-order.

        RAW logits in `[vocab | pointers | constructors]` (`heads.tree_output`): fix 3 and the absent
        slots' `-inf` as on the flat path, and NO legality mask — that is
        `scmd.data.tree.canvas.legal_mask`'s, applied by the objective and the sampler (D10).
        """
        cfg = self.cfg
        self._check_tree_batch(tb)
        st: dict[str, Tensor] = {}
        if cfg.anc_bias:
            # Once per call, shared by the PE (ranks) and every layer's bias (relations).
            st = tree_structure(tb["parent_pos"], tb["child"], tb["canvas_mask"],
                                rank=cfg.tree_pe == "preorder", relations=True)
        x = self.tree_decoder_input(enc, tb, rank=st.get("rank"))
        real = tb["canvas_mask"]
        rel = st.get("rel")
        bm = enc.mem_block_mask
        if bm is not None and int(bm.shape[-2]) != x.shape[1]:
            # As in `_decoder_hidden`: the BlockMask is keyed by query length, and a canvas is
            # length-bucketed on its own axis. Rebuild rather than fall through to dense silently.
            bm = cross_attention_block_mask(enc.mem_mask, q_len=x.shape[1])
        if (bm is not None and enc.mem.is_cuda and torch.is_grad_enabled()
                and not torch.compiler.is_compiling()):
            # A1: an EAGER `flex_attention` under autograd on CUDA is torch's unfused reference —
            # its backward materialises `B x h x Ln x S` fp32 scores several times per layer, which
            # is what OOMed the first X-067 smoke at step 32. `compile_model` compiles this method;
            # reaching here uncompiled means it was not called, or dynamo fell back to eager (e.g.
            # its recompile limit). Refused by name rather than left to OOM minutes later. Placed
            # beside the loop so it sits in the same compiled region as the flex calls it guards.
            # Inference (`no_grad`, the sampler) is not refused: its forward frees per layer.
            raise RuntimeError(
                "decode_tree is running EAGER with the flex cross-attention BlockMask under "
                "autograd on CUDA: torch's unfused flex backward materialises the full score "
                "matrix per layer. Training needs `compile_model` (perf.compile_model = true), "
                "and a dynamo fall-back to eager here (recompile limit?) must be fixed, not run.")
        for i, layer in enumerate(self.dec):
            bias = (None if rel is None
                    else F.embedding(rel, self.tree_anc[i].t()).permute(0, 3, 1, 2))
            x = layer(x, mem=enc.mem, mem_mask=enc.mem_mask, mem_block_mask=bm, self_mask=real,
                      self_bias=bias)
        x = self.nf(x)
        return tree_output(F.linear(x, self.encoder.emb.weight),
                           self.ptr.logits(x, enc.pooled, enc.slot_mask),
                           F.linear(x, self.tree_cons.weight))

    def forward(self, target: Tensor, premise: Tensor, y_noisy: Tensor, *,
                target_mask: Tensor, premise_len: Tensor, premise_mask: Tensor,
                y_perturb: Tensor | None = None, slot_adj: Tensor | None = None,
                slot_sig: Tensor | None = None, slot_handle: Tensor | None = None,
                premise_role: Tensor | None = None) -> Tensor:
        """`encode` then `decode`. The three masks have no defaults — that IS GAP-M3-001's fix."""
        enc = self.encode(target, premise, target_mask=target_mask,
                          premise_len=premise_len, premise_mask=premise_mask,
                          slot_adj=slot_adj, slot_sig=slot_sig, slot_handle=slot_handle,
                          premise_role=premise_role)
        return self.decode(enc, y_noisy, y_perturb=y_perturb)

    # ── the properties the stage gates ───────────────────────────────────────────────────────────
    def n_params(self) -> int:
        """Trainable parameters, tied weights counted once (torch's `named_parameters` dedups).

        `assert scmd.n_params() == ar.n_params()` is §9's matched-baseline claim reduced to one
        line, and it holds because `causal` reaches a mask and never a shape.
        """
        return sum(p.numel() for p in self.parameters())

    def param_breakdown(self) -> dict[str, int]:
        """Parameter count by top-level submodule, plus `total`.

        `[S9]`'s exit criterion asks for the counts "with a per-submodule breakdown" — because the
        headline moving by 0.6 M means nothing on its own, and moving by 0.6 M *in `ptr`* is fix 4
        arriving exactly where it was predicted to.
        """
        out: dict[str, int] = {}
        for name, p in self.named_parameters():
            out[name.split(".")[0]] = out.get(name.split(".")[0], 0) + p.numel()
        out["total"] = sum(out.values())
        return out

    def k_axis_offenders(self) -> list[str]:
        """Fix 5, reflectively: every parameter or buffer with an axis of length `K`.

        Not "every parameter I remembered to check". A `K`-indexed table is invisible in a forward
        pass — the shapes broadcast, the loss falls — and only shows up as padding invariance
        quietly not holding, which is the property this whole stage exists to establish.

        `d`, `4d` and `max(Lt, Lp)` are all far from `K_MAX = 64` at both shipped tiers; if a future
        config made one of them equal, this would fire, and the right response is to look at the
        parameter rather than to add an exemption.
        """
        k = self.cfg.k_max
        named = list(self.named_parameters()) + list(self.named_buffers())
        return [f"{n}{tuple(t.shape)}" for n, t in named if k in tuple(t.shape)]

    def assert_no_k_axis(self) -> None:
        bad = self.k_axis_offenders()
        if bad:
            raise AssertionError(
                f"parameters with a K={self.cfg.k_max} axis: {bad}. Fix 5 forbids these: a "
                "K-indexed parameter trains at K=64 and silently breaks padding invariance at K=8."
            )

    def summary(self) -> dict[str, Any]:
        """Everything a report row needs about a constructed model, in one JSON-able dict."""
        return {
            "params": self.n_params(),
            "params_m": round(self.n_params() / 1e6, 4),
            "expected_params": self.cfg.expected_params(),
            "breakdown": self.param_breakdown(),
            "k_axis_offenders": self.k_axis_offenders(),
            "mem_len": self.cfg.mem_len,
            "out_dim": self.cfg.out_dim,
            # corpus v5e: the written vocabulary (tokens + core) and the whole input id space.
            "v_out": self.cfg.v_out,
            "in_dim": self.cfg.in_dim,
            "causal": self.cfg.causal,
            "r9": dict(self.r9_calibration),
            # Not config, but a report that quotes a step time has to be able to say which kernels
            # produced it — `optimizations.md` §4b moves the pilot 342.27 -> 229.09 ms and every
            # throughput pin in `gates.toml` with it.
            "flex_cross_attention": bool(self.flex_cross_attention),
            "compiled": bool(getattr(self, "_compiled_mode", "")),
            "compile_mode": str(getattr(self, "_compiled_mode", "")),
            # Present only on a tree model, so a flat model's summary is the dict it always was.
            **({"tree": {"n_cons": self.cfg.n_cons, "n_slots": self.cfg.n_slots,
                         "ln": self.cfg.tree_ln, "tree_pe": self.cfg.tree_pe,
                         "anc_bias": self.cfg.anc_bias, "cons_base": self.cfg.cons_base}}
               if self.cfg.tree else {}),
            **({"dv": {"dynamic_size": self.cfg.dynamic_size,
                       "dv_bind_layer": self.cfg.dv_bind_layer,
                       "cross_att_init_std": self.cfg.cross_att_init_std}} if self.cfg.dv else {}),
        }


def tree_shapes_of(state: Mapping[str, Any], *, prefix: str = "") -> dict[str, int]:
    """D25 at a checkpoint load: `n_cons` and `n_slots` read off a tree model's OWN tensors.

    `tree_cons.weight` has `n_cons` rows (every tree model has it, D16); `tree_slot.weight` has
    `n_slots + 1` (the struct PE only — a `tree_pe = "preorder"` model has no slot table, and its
    `n_slots` is then absent from the result and must come from the sidecar's vocabulary, which the
    caller checks it against anyway). `prefix` is the key prefix (`"model/"` in a checkpoint's
    flattened tensors). Returns `{}` for a flat model.
    """
    cons = state.get(prefix + "tree_cons.weight")
    if cons is None:
        return {}
    out = {"n_cons": int(cons.shape[0])}
    slot = state.get(prefix + "tree_slot.weight")
    if slot is not None:
        out["n_slots"] = int(slot.shape[0]) - 1
    return out


def build(tier: str, *, causal: bool = False, **overrides: Any) -> Scmd:
    """`build("pilot")` / `build("pilot", causal=True)` — the two arms, from one name.

    A tree tier needs `n_cons=` and `n_slots=` from the sidecar's `TreeVocab` (D25); without them
    `Scmd` refuses (`ScmdConfig.require_tree_supplied`).

    The AR arm goes through `ScmdConfig.matched_ar()` rather than through a keyword on the
    constructor, so "the arms differ in exactly one field" is expressed by the code that builds them
    and not only by a comment.
    """
    if tier not in TIERS:
        raise KeyError(f"unknown tier {tier!r}; known: {sorted(TIERS)}")
    cfg = TIERS[tier]
    if overrides:
        cfg = replace(cfg, **overrides)
    return Scmd(cfg.matched_ar() if causal else cfg)


#: `torch.compile` modes this repo will use. `max-autotune` is NOT here and its absence is a
#: decision: it buys **1.02x** over default and selects kernels by BENCHMARKING them at compile
#: time, so a cold Inductor cache after a restart can select differently — a bitwise-resume hazard
#: against a guarantee P5 committed to and S11/S12 already demonstrated (bitwise resume across a
#: process, MFU 0.366032 from a real step). `references/gpu/notes/optimizations.md` §4: "take
#: `compile` default (1.20x) and leave `max-autotune` (1.02x on top) alone until someone has shown
#: resume is bitwise under it. That is not a large sacrifice: 2%."
COMPILE_MODES: Final[tuple[str, ...]] = ("default", "reduce-overhead")


#: dynamo's per-frame (`recompile_limit`) and per-process (`accumulated_recompile_limit`) budgets while a
#: model is compiled — raised from torch's 8 / 256 (2026-10-28). A compiled frame keeps one entry per
#: shape variant AND per grad mode (a dynamo global-state guard), and v6 training alone overflowed 8 on the
#: encoder layer's frame (K buckets x canvas lengths x stride variants); the step-0 held-out eval under
#: `no_grad` then doubled the decoder frames' entries and tipped the flex cross-attention frame over, which
#: ran torch's UNFUSED flex reference for the rest of the run: the first two v6 trunks, 21% / 38% slower
#: and +4 GB (the V6b specialist's FINDING, /data/scmd/scratch/v6/place-top/trunk-watch/FINDING.md). 64
#: per frame is 8x torch's default and covers {4 K buckets} x {grad, no_grad} with room for the length and
#: stride variants; whether it suffices on the card is what the pre-flight now measures —
#: `scmd.train.compile_watch` records any further limit hit as a run event and `read-preflight` fails on
#: it. Raising a budget changes no value and no state_dict; it only lets dynamo keep compiled entries.
DYNAMO_RECOMPILE_LIMIT = 64
DYNAMO_ACCUMULATED_RECOMPILE_LIMIT = 1024


def _raise_dynamo_budgets() -> None:
    """Never lowers a budget a caller already raised further."""
    import torch._dynamo

    c = torch._dynamo.config
    c.recompile_limit = max(int(c.recompile_limit), DYNAMO_RECOMPILE_LIMIT)
    c.accumulated_recompile_limit = max(int(c.accumulated_recompile_limit),
                                        DYNAMO_ACCUMULATED_RECOMPILE_LIMIT)


def compile_model(model: Scmd, *, mode: str = "default") -> Scmd:
    """O-1: `torch.compile` the entry points (`encode`, `decode`, and `decode_tree` on a tree model),
    returning the SAME `Scmd` instance.

    **`torch.compile(model)` is the obvious call and it would compile nothing that runs.** The
    training path never enters `forward()`: `scmd.model.objective.encode_batch` calls
    `model.encode(...)` and every objective then calls `model.decode(...)`, and
    `torch._dynamo.eval_frame.OptimizedModule.__getattr__` forwards attribute access straight to
    `_orig_mod` — so `compiled.encode` is the plain eager bound method. The run would be wrapped,
    unchanged in speed, and its record would say `compile = true`. That is the "no error, no
    speedup" shape `references/gpu/notes/optimizations.md` §3 refuses for FP8 on Ada, arriving
    through a different door. Asserted rather than believed, in
    `test_torch_compile_of_the_module_would_not_reach_the_training_path`, so that "compile the
    module" cannot come back as a simplification.

    **And `OptimizedModule` renames every checkpoint key.** Its `state_dict()` is prefixed
    `_orig_mod.`, so a compiled run's checkpoints would not load into an uncompiled process and
    `ckpt.require_same_config`'s neighbour — the tensors — would fail for a reason that has nothing
    to do with the run. Compiling the two METHODS leaves `state_dict()` byte-identical, which keeps
    P5's resume interchangeable across the flag.

    Compiling `encode` and `decode` separately rather than `forward` costs the fusion across the
    encode/decode seam (a `cat` and the decoder's input embedding) and buys three things: the
    training path is actually compiled, the repair loop's `encode`-once/`decode`-many split stays
    compiled on both halves, and `forward()` — which calls both — is compiled by composition.

    TWO THINGS SEEN ON THE LAPTOP THAT NODE1 SHOULD EXPECT. (1) `SetEncoder.forward` carries a
    data-dependent `bool(...)` guard — the "a real slot with no tokens is refused" check — and
    dynamo **graph-breaks** there. It was already a stream sync in the eager path, so the cost is
    newly visible rather than newly incurred, and the guard is kept; the note is at the line itself.
    (2) `flex_attention` under Inductor's **CPU** backend raises `LoweringException: ValueError: not
    enough values to unpack` on torch 2.13, so O-1 and O-14 cannot be composed on a CPU at all. The
    fused flex path is a CUDA path; the uncompiled one is arithmetic-equivalent and is what the unit
    tests check.

    ONE KNOWN DIVERGENCE FROM WHAT WAS MEASURED, AND IT IS UNSETTLED ON THIS HOST. `encode` is
    compiled as a whole, so `create_block_mask` runs INSIDE its graph, where
    `tools/measure/arch_bench.py` built it outside in the step function — and outside is the
    arrangement 229.09 ms was taken in. A standalone probe compiles `create_block_mask` +
    `flex_attention` together on CPU and agrees with eager to 2.3e-07, so the construct is not
    hostile to dynamo; but the MODEL-level composition cannot be checked here at all, because
    Inductor's CPU backend does not lower `flex_attention` (see (2) above). **So this is the one
    thing about the port that only node1 can answer.** If `[S16]` shows a graph break or a
    recompile storm at that call, the fix is one line — compile `model.encoder.forward` instead of
    `model.encode`, which puts the `BlockMask` build back outside every compiled region and leaves
    the encoder stack inside it.
    """
    import torch

    if mode not in COMPILE_MODES:
        raise ValueError(
            f"compile mode {mode!r} is not one of {COMPILE_MODES}. 'max-autotune' is excluded on "
            "purpose: 1.02x, bought with compile-time kernel benchmarking that makes kernel "
            "selection a function of machine timing and therefore a bitwise-resume hazard.")
    _raise_dynamo_budgets()     # 2026-10-28: see DYNAMO_RECOMPILE_LIMIT
    if model.cfg.dv:
        # A6 (WP-E3): a DV model never enters `encode` / `decode` (both refuse it); its training,
        # in-loop eval and sampling paths are `encode_dv` / `decode_dv` (`DvObjective`,
        # `DvSampler`), so THOSE are the entry points compiled — the same reason the tree decoder is
        # compiled below. Measured on CPU (Inductor, default mode, `micro_v6_dv`): both lower, the
        # data-dependent refusals in `dv_encode` graph-break as `SetEncoder`'s guard does, and the
        # compiled loss and gradients agree with eager at fp32 (`test_model_dv_compile.py`).
        # the TENSOR entry, never `encode_dv` itself: `encode_dv` filters the batch to its tensors
        # first, so no Python value in a collated batch becomes a guard (A6's third pre-flight)
        model._encode_dv_tensors = torch.compile(model._encode_dv_tensors,  # type: ignore[method-assign]
                                                 mode=mode)
        model.decode_dv = torch.compile(model.decode_dv, mode=mode)   # type: ignore[method-assign]
        model._compiled_mode = mode                                   # type: ignore[attr-defined]
        return model
    model.encode = torch.compile(model.encode, mode=mode)       # type: ignore[method-assign]
    model.decode = torch.compile(model.decode, mode=mode)       # type: ignore[method-assign]
    if model.cfg.tree:
        # THE TREE DECODER IS THE THIRD ENTRY POINT, and until A1 it was not compiled. The tree
        # objectives call `encode` and then `decode_tree`, never `decode`, so a tree run recorded
        # `compile = true` while its whole decoder stack ran eager — and under
        # `perf.flex_cross_attention` that is worse than slow: an EAGER `flex_attention` call is
        # torch's unfused reference (`sdpa_dense_backward`), which materialises the full
        # `B x h x Ln x S` fp32 score matrix several times per layer in backward. The X-067 GPU
        # smoke (`tt-gpusmoke-tree`, 2026-10-13) died there at step 32 asking for 3.44 GiB with
        # 19.90 GiB allocated, at 1.4-2.3 s/step against the flat pilot's ~0.7. Compiling the
        # method reaches the fused FlexAttention kernel the flat `decode` already uses; the
        # parameters, `state_dict()` keys and the arithmetic are unchanged (fusion moves reduction
        # order only — `test_model_tree.py`'s compile-equivalence test holds it to [S9]'s bar).
        # Guarded by `cfg.tree` so a flat model's compiled surface is exactly what it was.
        model.decode_tree = torch.compile(model.decode_tree,    # type: ignore[method-assign]
                                          mode=mode)
    #: Read by `summary()`, so a throughput row can name the kernels that produced it.
    model._compiled_mode = mode                                 # type: ignore[attr-defined]
    return model


__all__ = ["COMPILE_MODES", "DYNAMO_ACCUMULATED_RECOMPILE_LIMIT", "DYNAMO_RECOMPILE_LIMIT", "Encoded", "MAIN", "MICRO_DUAL", "MICRO_TREE", "MICRO_V5E",
           "MICRO_V6_MGRAPH", "MICRO_V6_MGRAPH_ATTEND", "MICRO_V6_TREE", "PERM",
           "PILOT_V6_MGRAPH", "PILOT_V6_MGRAPH_ATTEND", "SMALL_V6_MGRAPH", "PILOT", "PILOT_DUAL", "PILOT_TREE", "PILOT_TREE_ANC",
           "PILOT_TREE_PE", "PILOT_V5E", "PILOT_V6_TREE",
           "PILOT_V5E_DEEP", "PILOT_V5E_E3D4", "PILOT_V5E_E4D7", "PILOT_V5E_E6D5",
           "PILOT_V5E_FOUNDATION", "PILOT_V5E_INIT_SHOWN", "PILOT_V5E_LEANCORE",
           "PILOT_V5E_LEANCORE_SHOWN", "PILOT_V5E_TOP100", "SMALL", "SMALL_V5E", "Scmd",
           "ScmdConfig", "TIERS", "TREE_INPUT_KEYS", "TREE_LN", "TREE_N_REL", "TREE_PE",
           "V5E_N_ROLES", "build", "compile_model", "tree_shapes_of", "tree_structure"]
