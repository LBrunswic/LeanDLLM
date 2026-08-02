# P2 — grounding

## Whitepaper sections that bind

| § | what it constrains |
|---|---|
| §4 | the compression figures and the 19-token / 66-char example — **amended at S4**: the headline becomes ~+48% over cl100k, not +68% |
| §5.3 | "the only route to the right slot is through the type" — which is what makes truncation (`Lp`) an attack on the architecture rather than a budget question |
| §6 | tactic-granular masking; why span ↔ token alignment has a pre-registered floor |
| §11 P1 | **corrected at S4** — "P1 done" was false while `decode()` destroyed whitespace |

## External references

| key | binds | local |
|---|---|---|
| `leang2026pythagoras` | §6's tactic masking: *"a whole tactic is therefore either masked in full or kept intact"* — the source of `tactic_atomic_frac`, consumed at P4/S10 | [notes](../../references/notes/leang2026pythagoras.md) · [pdf](../../references/pdf/2606.12594.pdf) |
| `vinyals2015pointer` | §5.3's pointer head; the output space `V + K_max` | [notes](../../references/notes/vinyals2015pointer.md) · [pdf](../../references/pdf/1506.03134.pdf) |
| `see2017pointergen`, `merity2017pointersentinel` | **R9** — the precedent for a copy/generate gate. Both are autoregressive, one pointer per step; **parallel emission under a `1/t` masked objective has no precedent**, re-checked 2026-08-01. | [see](../../references/notes/see2017pointergen.md) · [merity](../../references/notes/merity2017pointersentinel.md) |

## Lean knowledge base

| note | why it matters here |
|---|---|
| [pretty-printing](../../references/lean/notes/pretty-printing.md) | `ppExpr` prints for a reader, not for a parser. The premise surface this phase encodes is *printed*, so its token statistics are the printer's, not mathlib source's. |
| [infotrees](../../references/lean/notes/infotrees.md) | where the spans being aligned come from |
| [binder-names](../../references/lean/notes/binder-names.md) | the randomiser's alphabet must stay inside this phase's 456 codepoints, or round-trip is a hard `AlignError` |

## Gap ledger

`reports/gaps/S4.json`, `reports/gaps/S5.json`.

| gap | state | note |
|---|---|---|
| **GAP-TOK-001** | **closed at S4** | evidence in `reports/S4-M4-tokenizer.md`; the legacy artifact stays vendored read-only and pinned by a negative test in both directions |
| **GAP-F2-001** | superseded | `Lp = 32` sized from the mean (28.9), the wrong statistic for a truncation budget. S4 invalidated its 66.8% figure by retraining the artifact it was measured on; S6 re-measured it at 0.611. |
| **GAP-M4-001** | open, lands in P3 | `dep_occurrences` matches by text. `references/SOLUTIONS.md` #2: the filter already exists in-repo (`ident_atoms` selects on `kind == "TermInfo"`); it is a call-site change. The one real decision is that `ident_atoms` needs an infotree and `DepResolution.as_dict()` emits no offsets — so either S3's pass re-runs emitting per-atom rows, or a new pass does. `used_constants` in `records.jsonl` is a usable weak signal meanwhile: a case label is never in it. |

## Re-derivation

```bash
make tok-holdout      # 408-file holdout; no Lean toolchain
make tok-roundtrip    # node1 — reads S2's records.jsonl
make tok-align        # node1 — same
make tok-repl         # a live REPL
python -m scmd.tok.cli verify --holdout
python tools/scoreboard.py emit --module M4 --stage S5
```

## Reuse provenance

- `research/scmd/lean_ws32k.json` → `scmd/tok/artifacts/legacy/`, read-only, pinned at 4.8094 plus a
  **negative** test documenting GAP-TOK-001.
- `research/scmd/measure/{final_budget,train_tok2}.py` → the seed-0 sorted-glob holdout definition
  that S4 and S6 must reproduce byte-for-byte. De-hardcode `ROOT`/`OUT`; they are the `[m]`
  provenance and become the Appendix-A regression suite. **Their regex extractor is the floor M1
  must beat and is never imported from `scmd/`.**
