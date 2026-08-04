# P2 — caveats · do / don't

Six things S4/S5 learned. Each cost a measurement; none is recoverable by reading a library's docs.

---

### 1. A destructive pre-tokenizer cannot be fixed by adding a decoder

`WhitespaceSplit` throws the separators away at **encode** time. No decoder can put back information
that was never in the token sequence.

The layout has to **become tokens**: `↵<n>` for a newline plus its indent, Metaspace for the rest.
Both markers occur 0 times in mathlib, and `LayoutCodec.check` raises rather than producing an
ambiguous string.

> **Do** test round-trip at the level that matters — `REPL(detokenize(encode(p)))` clean, not
> `decode(encode(s)) == s` on a happy-path string.
> **Don't** assume a decoder is a post-processing concern.

---

### 2. Metaspace maps *any* whitespace to a space on decode

A tab would round-trip to a space with nothing raised — GAP-TOK-001 one layer down. The codec
accepts `' '` and `'\n'` **only**, and raises on anything else.

> **Don't** widen the accepted whitespace set for convenience. The narrowness is the guarantee.

---

### 3. A leading space in the codec is worth 2.74% of the corpus's tokens

Every statement and every proof is a **fragment starting at position 0**, so without a leading space
each one pays the unmerged bare form of its first word.

**The 408-file holdout cannot see this** — one file is one fragment, so the effect is 1/N there and
2.74% in the corpus. And HF's `prepend_scheme="always"` is **not** a fix: it adds conditionally and
strips unconditionally.

> **Do** measure fertility on the population you will actually encode.
> **Don't** trust a holdout whose unit differs from the production unit.

---

### 4. `sorted(glob.glob(...))` is not `sorted(Path.rglob(...))`

`'.'` sorts before `'/'` as a character and after it as a boundary, so the two orders diverge from
index 12 of mathlib. Same 8,169 files, same 7,761 / 408 split sizes — and **34 of 408 holdout files
different** once the seed-0 shuffle turns order into membership.

`scmd.tok.split.seed0_split` is **the one definition**. `scmd.data.splits.file` *calls* it rather
than reimplementing it, so "byte-identical" is true by construction rather than by test.

> **Don't** re-derive a split anywhere. Call the one function.

---

### 5. Masking granularity cost 3.40% of the token budget, deliberately

A tactic ends immediately before `;`, `)` or `⟩` often enough that BPE merged the two, and alignment
was 0.9609. Nothing reaches the pre-registered 0.995 without isolating `)`. Isolating it
*everywhere* costs 5.00%; isolating a **pre-token-final** one costs 3.40%. The whole ten-point
frontier is in `[S4.thresholds]`.

**Note what this did *not* buy.** `span_separable_frac` was **1.000000 before and after** — no
tactic ever shared a token with another tactic, so §6's masking was never at risk. The 3.40% buys
boundary exactness, not correctness.

> **Do** state what a cost bought and what it did not. This one is easy to over-claim.

---

### 6. A pointer label cannot be made by substituting into a tokenisation

`simp only [Set.mem_setOf]` tokenises as `▁[Set.mem` + `_setOf]`: the premise shares tokens with
**both** brackets.

Labels are built by **cutting the codec string at the occurrence and encoding the pieces** — which
is also what makes the render exact by construction rather than by check.

---

## Carried in from elsewhere

**`dep_occurrences` matches by TEXT.** It therefore also matches an identifier that is not a term
reference, and expanding a case-alternative label to its full name breaks the proof — `| one =>`
becomes `| Submonoid.one =>` and Lean answers `Invalid alternative name`. Measured
`tok.repl_clean_canonical_frac` 196/200 (later 197/200 on the node1 four-tier re-emit). The string
property is unaffected. This is **GAP-M4-001**, and the fix belongs to P3 because P3 builds the
labels — see `references/SOLUTIONS.md` #2: `ident_atoms` in `scmd/lean/deps.py` already selects on
`kind == "TermInfo"` (a case-alternative label produces no `TermInfo` node) while `dep_occurrences`
calls the pure lexer `lean_atoms` instead. It is a call-site change, not a search.

---

## Do / don't, condensed

| do | don't |
|---|---|
| Assert pure ↔ HF parity id-for-id on every committed fixture | Assume a second implementation agrees because it was written from the same spec |
| Keep the legacy artifact pinned by a **negative** test in both directions | Delete a defective artifact — a deleted defect becomes a paragraph |
| Cut the codec string at the occurrence to build a label | Substitute into a tokenisation |
| Re-measure fertility when the *distribution* changes (rendered premises ≠ source text) — **not done at P4; discharged instead, WR-55**: `<unk>` is 0 in 21,240,825 corpus_v2 tokens and structurally so, and `[S8b]`'s `lp_ladder` measured what fertility proxies for | Carry an S4 figure into a stage that encodes something else — S4's **3.8206** chars/token is the 408-file **source** holdout and is still the only fertility figure in the repo |
| Raise on an ambiguous layout | Round-trip silently through a lossy normalisation |
