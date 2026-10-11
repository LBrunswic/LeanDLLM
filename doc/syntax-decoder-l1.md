# Syntax-aware decoder, level 1 (X-063)

**What it is.** A training-free sampler constraint for the `[S43f]` v5e pilot. The view decoder's
hole grammar is applied as logit masks inside `ConfidenceSampler`, so the decoder's three error
classes cannot occur. No retraining, no change to any checkpoint. **Default OFF.** It is reached
through `DrawConfig(syntax="l1")` or `v5e-draw --syntax l1`. With `"off"`, every existing draw is
bitwise what it was; that was re-checked on node1 (below).

Code: `scmd/model/syntax.py` (the grammar, the scans and `settle`), the `grammar=` hook in
`scmd/model/sample.py` (`ConfidenceSampler.sample`), `view_grammar` and `DrawConfig.syntax` in
`scmd/eval/v5e_draw.py`, and `--syntax` in `scmd/eval/v5e_cli.py`. Branch
`exp/syntax-decoder-l1`, cut from `4e68c2c`, the code the `[S43f]` draws ran.

## The problem it removes

`[S43f]` drew 160 proofs per target. **56,439 of the 160,000** draws of `none` seed 1 at epoch 100
(35.3%) never became Lean text, because `decode2.decode_proof` → `cst.decode.ids_to_symbols`
raised:

| error | count |
|---|---|
| `id N at N fills a hole but is not a name` | 51,939 |
| `template N is short of a filler at the end` | 4,495 |
| `special id N at N inside a text` | 5 |

All three are violations of one grammar, read left to right after the stream is cut at the first
`<eos>` and `<pad>`/`<mask>` are dropped:

- **NAME.** A local's row, `⟨self⟩`, a core id whose constant the arm has, or a pointer to one of
  the example's real slots. A NAME stands as a unit by itself, or fills an open hole.
- **TEMPLATE of arity `a`.** Every other id in `[n_special, V)`. Its arity `a` is the number of
  `P`s in its merge view; an ordinary token has arity 0. It is legal only when no hole is open,
  and it then opens `a` holes. The next `a` non-dropped ids fill them, and each of those ids must
  be a NAME.
- **`<pad>`.** Transparent: dropped before the parse.
- **`<eos>`.** The end. It is legal only when no hole is open.
- **BAD.** Never legal: every other special, `<mask>`, a core id the arm does not have, or a
  pointer past the real slots. `<mask>` is the one place where l1 is stricter than the decoder,
  which drops it. A committed `<mask>` would read as still masked to `carry_over_unmask`, so
  forbidding it changes nothing a real model does.

## The design question: constraints on a partially filled canvas

Masked diffusion fills positions in any order. So whether position i is a hole depends on ids to
its left that may still be masked. **The scheme chosen is exact** (option (b) of the brief): a
feasibility check on the partial canvas, made cheap by two facts.

The parse state is one integer, `s`, the number of open holes.

1. **Monotonicity.** Suppose a suffix can be completed legally from state `s`. Then it can also be
   completed from `s-1`. Run the same suffix: in the `s-1` run, the `s`-th name is a unit at state
   0, and from there on both runs are in state 0. So the set of states from which a suffix
   completes is downward-closed: `{0..b_j}`.
2. **A NAME at a masked position is the most permissive choice for the prefix.** It takes `s` to
   `max(s-1, 0)`, the smallest successor any id can produce.

So each row needs two scalar scans (`ViewGrammar.scan`). Both have closed forms (cumulative sums,
a running index of the last template, and a running index of the next stop), so they are a handful
of `(B, Ly)` tensor ops with no Python loop over positions:

- **`m_i`** is the smallest open-hole count reachable at i over the masked prefix, reading masks
  as names.
- **`b_i`** is the largest state from which positions i.. complete. It starts at `b_L = 0`. A name
  or a mask adds 1, `<pad>` adds nothing, and a committed template or `<eos>` resets it to 0.

Write `bn = b_{i+1}`. An id is legal at masked position i iff some completion of the other masks
decodes with that id at i:

| class | legal iff |
|---|---|
| NAME | `max(m_i − 1, 0) ≤ bn` |
| `<pad>` | `m_i ≤ bn` |
| `<eos>` | `m_i = 0` |
| TEMPLATE `a` | `m_i = 0` and `a ≤ bn` |
| BAD | never |

Positions to the right of the first committed `<eos>` are cut by the decoder, so they are left
unconstrained.

**Exactness argument.**

- **The invariant.** Call a canvas *good* when its forward min-path parses: masks read as names,
  every committed template sits at `m = 0`, and the stream ends, or reaches its first committed
  `<eos>`, at `m = 0`.
- **It holds from the start and is preserved.** The all-mask canvas is good. Committing one legal
  id keeps the canvas good: the witness completion uses no masked `<eos>` left of i, and by (1)
  and (2) the min-path dominates any witness.
- **No position is ever stuck.** In a good canvas a NAME is legal at every masked position, so no
  support is empty. Locals and `⟨self⟩` always exist.
- **The end state is a decodable stream.** A complete good canvas is exactly a stream the decoder
  accepts.
- **Simultaneous commits.** A step commits several positions, and two ids that are each legal can
  be illegal together. `settle` handles this:
  - It commits NAMEs first, all at once. A mask already reads as a name in both scans, so a name
    commit moves neither `m` nor `b`, and the order cannot matter.
  - It then commits every other take one per row per round, in rank order, re-scanning before
    each one.
  - If an earlier commit in the same step made a take illegal, `settle` re-draws it. The re-draw
    uses the same tempered and truncated distribution restricted to what is now legal, and takes
    the argmax where the sampler committed the argmax.
  - The post-loop fill goes through the same path.

**What remains possible.** None of the three observed errors, and none of `decode_proof.named`'s
`PointerError`s. l1 says nothing about anything past the hole grammar: unbalanced brackets, a name
in the wrong namespace, a tactic that does not exist. Those would be level 2 and up. They reach
Lean as text and fail there, which is a verification failure, not a decode error.

## Tests

`tests/unit/test_model_syntax_l1.py` uses a synthetic cst layout: a real `Alphabet` and real merge
views, templates of arity 0–3, locals, `⟨self⟩`, a core list with a missing constant, and 3 real
slots on a 5-wide slot axis. It checks five things:

- **`accepts` agrees with the decoder's own `ids_to_symbols` plus the name check** on 6,000 random
  streams, both ways.
- **Every l1 draw from a random-logit model decodes** at 1, 4 and 24 steps, where the same model
  unconstrained fails more than half its draws. At one step `settle`'s re-draw path is exercised.
  The same holds for greedy, `top_k`, `top_p` and `pad_draw_policy="greedy"`.
- **Holes only ever receive NAME ids.**
- **`<eos>` cannot close a proof with a hole open**, even when the model is near-certain of a
  3-hole template at 0 and `<eos>` at 2.
- **`grammar=None` and `DrawConfig(syntax="off")` are bitwise no-ops.**

An ad-hoc stress run, not committed, drew 19,200 l1 rows over 5 step counts × 40 seeds × 3 sampler
settings. **0** failed to decode, and 15,162 takes were re-drawn by `settle`.

`tests/unit/test_eval_v5e_draw.py` gains one test: `syntax="off"` gives the default draw, and every
`"l1"` draw decodes.

Run: `PYTHONNOUSERSITE=1 SCMD_TIERS=unit pytest` over the new file, the eval/v5e files, and the
sampler and v5e model/train files. The result was **217 passed, 2 xfailed** (the pre-existing
GAP-M3-005 strict xfails) and 22 deselected. The full unit tier was **4912 passed, 0 failed, 5 xfailed, 2 skipped,
518 deselected**.

## Smoke on node1 (GPU idle, torch 2.11 in `scmd-t211`)

Checkpoint `s43f-none-s1` at step 252300 (epoch 100), EMA weights, T = 0.7, 32 steps, batch 32,
draw seed 1. The 20 targets are the first 20 of the population, 32 draws each, written to
`/data/scmd/data/syndec_smoke/` (scratch; nothing under `s43f_v1` was touched).

**"off" reproduces the campaign.** Re-drawing 2 targets × 32 gave text, `proof_sha` and
`decode_error` identical on **64/64** against `s43f_v1/draws/none/seed1/epoch100/draws.jsonl`.
The off run on 20 targets × 32 was identical on **640/640**, including all 230 decode errors.

| 20 targets × 32, same card, back to back | off | l1 |
|---|---|---|
| undecodable | 230 / 640 (35.9%) | **0 / 640** |
| distinct decoded proofs | 340 | 566 |
| emitted pointer share | 0.0351 | 0.0415 |
| wall time, s per candidate (incl. load/compile) | 0.2116 | 0.2273 (+7.4%) |

The campaign job's own average was 0.151 s per candidate over 1,000 targets. The smoke figures
include model load and compile over only 20 targets, so compare the two smoke columns with each
other, not with 0.151.

Of the l1 draws, 212 are identical to the off draw with the same index. Of the 340 distinct
proofs off decoded, 142 also appear among l1's.

l1 changes the trajectory, not only the failures. Masking renormalises the confidences, which
re-orders the takes. An l1 job is therefore **a different draw**, never a repair of an off job,
and pass@k comparisons must pair l1 against l1.

Two sample proofs show that decodable does not mean sensible. Level 1 removes decode failures
only:

```
:=by
  UniformSpace.Completion.induction_on x₂
  [UniformSpace.Completion.coe_zero, UniformSpace.Completion.coe_zero, …
```
```
:=
  have congr_arg Algebra.lift_rank_eq_of_equiv_equiv x₄ x₃ x₄..x₄.x₄ congr_arg
```

No Lean verification was run.

## Launching a full paired group

From `~/LeanDLLM-syndec` on node1, into a NEW campaign directory (draws are write-once and
`s43f_v1` is the off campaign):

```
PYTHONNOUSERSITE=1 SCMD_HOST=node1 CUDA_VISIBLE_DEVICES=0 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
  tools/v5e_draw_group.sh 100 1 --campaign /data/scmd/data/s43f_l1_v1 \
  --python /home/maxbrain/miniconda3/envs/scmd-t211/bin/python -- --batch 32 --syntax l1
```

Repeat for seed 2. Under GAP-M7-008 each (epoch, seed) group stays on one card. The manifest
records `draw.syntax = "l1"` and `sampler.syntax = "l1"`; an off manifest carries neither key, so
its shape is unchanged.
