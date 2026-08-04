# P2 — tokenizer · M4 `scmd.tok`

> **Objective.** Lean **survives the round trip**. `decode(encode(p))` is byte-exact and
> re-elaborates clean in the REPL; tactic spans align to token boundaries so §6's masking is
> well-defined; and a pointer label renders back the source it was cut from.
>
> **Stages:** S4, S5 · **Depends on:** P1 · **State:** green

The phase exists because the shipped legacy artifact could not do any of this. `lean_ws32k.json`
had `decoder: null` and a `WhitespaceSplit` pre-tokenizer, so `decode()` was `tokens.join(" ")`:
word boundaries unrecoverable, **all newlines and indentation destroyed**. Lean 4 is
indentation-sensitive, so that artifact cannot emit compilable multi-line Lean and verified pass@k
is unmeasurable on it. §4's *compression* numbers stood; §11's "P1 done" did not. (GAP-TOK-001,
closed at S4.)

---

## Module contract — M4 `scmd.tok`

**Owns** artifacts, the layout codec, encode/decode, pointer rendering, and token ↔ char ↔
(line, col) alignment.

**Must not decide *what* text to tokenise.** That is M2's.

**Two implementations, deliberately.** `LeanTokenizer` is HF-backed (laptop, offline).
`PureTokenizer` is a stdlib-only decode+encode for node1, whose torch interpreter has no
`tokenizers` at all. `pure.py` is **parity-tested id-for-id against the HF path on every committed
fixture** — a second implementation is only safe if the parity is asserted, not assumed.

**Output space.** Specials stay at **ids 0–7 inside `V`**; there is **no `<ptr:*>` in the vocab**.
The output dimension is `V + K_max`. `render_proof(ids, base_names, V)` maps `id ≥ V` to
`base_names[id - V]` and then layout-decodes.

---

## S4 — layout codec, ms32k + ms16k retrained, legacy pinned

**Builds.** `LayoutCodec`, `train_bpe.py`, both retrained artifacts, the vendored legacy artifact,
`PureTokenizer`, `render_proof`.

**The fix.** Metaspace (`▁`) for ordinary whitespace plus a layout codec that turns structure into
tokens: `↵<n>` for a newline plus its indent. **Both markers occur 0 times in mathlib**, and
`LayoutCodec.check` raises rather than producing an ambiguous string.

**Artifacts.** `scmd/tok/artifacts/{ms32k,ms16k}/tokenizer.json`, each beside a `CARD.json`
recording the split, the alphabet and the holdout figures. `legacy/` is the read-only exhibit,
pinned by a **negative** test in both directions — 4.8094 chars/token *and* 0 of 408 holdout files
recovered — so the defect stays measurable instead of becoming a paragraph.

**Exit criteria.** Legacy at 4.8094 plus the negative test; ms32k and ms16k within tolerance;
alphabet 456 at ≥ 20 occurrences; vocab exactly 32,768 / 16,384; specials 0–7; no `<ptr:*>`; §4's
example exactly 19 tokens / 66 chars; **round-trip 100.000%** on every proof and statement; `<unk>`
rate 0; the 16k artifact trained on train files only, with holdout disjointness asserted.

**Measured, all `[m]`:**

| | legacy | ms32k | ms16k |
|---|---|---|---|
| chars/token, 408-file holdout | **4.8094** | **4.0888** | **3.8206** |
| holdout files recovered | **0 / 408** | 408 / 408 | 408 / 408 |
| corpus texts recovered | — | 393,857 / 393,857 | 393,857 / 393,857 |
| `<unk>` | — | 0 | 0 |
| proofs above `Ly` = 384 | — | 0.58% | 0.69% |

*(Snapshot. `reports/S4-M4-tokenizer.json` is the authority. §4's headline becomes ~+48% over
cl100k, not +68%.)*

---

## S5 — alignment, pointer rendering, corpus verification

**Builds.** `align_spans`, `align_deps`, the pure ↔ HF parity suite, the corpus verification pass.

**The load-bearing test** — `REPL(detokenize(encode(p)))` is `clean()` for 200 real proofs. This is
the test that would have caught GAP-TOK-001, and it is the reason it is expressed end-to-end rather
than as a string comparison.

**Exit criteria.** Tactic-span ↔ token-boundary alignment ≥ 0.995, with the residue falling back to
token masking and **counted**; `render_proof` on gold labels reproducing the canonicalised source
for every block that carries a premise; pointer adversarial cases raising rather than rendering
empty; the 16k `> Ly` drop rate < 2% or `Ly` is re-derived for the pilot.

**Measured:** span ↔ token alignment **0.9967**; separability **1.000000**; gold-label render
**1.0** over the 135,672 blocks that carry a premise, of 196,929 parsed; 200/200 gold proofs still
verify after `decode(encode(p))`. *(Snapshot; `reports/S5-M4-tokenizer.json` is the authority.)*

---

## What re-enters this phase later

- ~~**P4/S9 entry criterion** — tokenizer fertility and `<unk>` are re-measured over the **rendered
  premise surface**.~~ **DISCHARGED 2026-08-04 (WR-55), not executed.** P4 ran without it. The
  `<unk>` half is answered exactly by the shipped corpus — **0 in 21,240,825 tokens** across
  `premise`/`proof`/`target`, and structurally so, because `NamePool.build` rejects a candidate name
  over `max_name_tokens`. The fertility half is subsumed by `[S8b]`'s `lp_ladder`, which measured
  the quantity fertility would have been a proxy for, on the mixed population, against a
  pre-registered rule. Full reasoning and the one thing still unmeasured (no chars/token figure
  exists for the rendered surface, so S4's 3.8206 describes source text only) are at
  `plan/P4-model/objective.md`.
- **`Lp`** is not this phase's to freeze, but this phase's tokenizer is what it is measured in. See
  `../P3-dataset/objective.md` and `../P4-model/gates.md`.
- **GAP-M4-001** — `dep_occurrences` matches a premise by TEXT, so it also matches an identifier
  that is not a term reference. The fix belongs to P3 (S6 builds the labels), and
  `references/SOLUTIONS.md` #2 shows the filter already exists in-repo. See
  `../P3-dataset/caveats.md`.
