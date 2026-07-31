# S5 · M4 (tokenizer) — Span/dep alignment, pointer rendering, corpus verification

**Status: green** · evidence_id `d7da33d61c08c379` · git `8b91f1bb6291` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

Plan item: Span/dep alignment, pointer rendering, corpus verification

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 466 | 0 | 0 | 0 | 1.2 |
| cpu | 91 | 0 | 0 | 0 | 0.6 |
| lean | 45 | 0 | 0 | 0 | 548.4 |
| measure | 4 | 0 | 0 | 0 | 5.4 |
| **total** | **606** | **0** | 0 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu', 'lean', 'measure']`

### Attested on `hyperlolipop`

- tiers executed: `['unit', 'cpu', 'lean', 'measure']` (declared `['unit', 'cpu', 'lean', 'measure']`)
- python 3.12.13 · Linux-7.0.0-28-generic-x86_64-inconnu-with-glibc2.43
- pytest -q · 575.0s
- lean: repl `0cc6026` · mathlib `fabf563a7c95` · `import Mathlib` 2.64s · canary goal `x : ℝ
⊢ 0 ≤ |x|`
- cpu: 10 fixture(s) hashed

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `tok.canonicalised_proof_frac` | 0.691064 | — | report-only | proofs whose text the canonicalisation changes. §5.3 gives a premise one slot serving every occurrence, so a pointer renders one string and an abbreviated occurrence must be expanded to the resolved name. Fully-qualified names always resolve in TERM position — and `tok.repl_clean_canonical_frac` measures where that is not enough: expanding a case-alternative label breaks the proof (GAP-M4-001) | pass |
| `tok.dep_ambiguous_atoms` | 1280 | — | report-only | written atoms matching two or more of this theorem's own deps. Not resolved here: which atom named which premise is M1's judgement against the real environment, and a second resolver could disagree with the first | pass |
| `tok.dep_unwritten` | 20695 | — | report-only | deps named by no atom in the proof, of 474740 total. Expected non-zero — canonicalisation adds premises to a `simp only [...]` list and `usedConstants` can confirm a dep the lexer never saw as an identifier | pass |
| `tok.dep_written_full_frac` | 0.514843 | — | report-only | 523956 premise occurrences [node1]: how often the source writes the RESOLVED full name rather than a namespace-abbreviated form. §5.3 presents BASE slots by full name, so this is the size of S6's choice between emitting the written form and the resolved one | pass |
| `tok.mean_proof_tokens_ms16k` | 31.76 | — | report-only | against §3.2's 39.197 under the legacy tokenizer | pass |
| `tok.ms16k_over_ly_frac` | 0.006901 | 0.02 | <= | proofs longer than Ly=384 tokens at 16k, over 196929. Above this, R6 says Ly is re-derived for the pilot rather than the tail silently dropped | pass |
| `tok.ms32k_over_ly_frac` | 0.005814 | — | report-only | the same tail at 32k, for the §5.2 budget table | pass |
| `tok.over_kmax_frac` | 0.000137 | — | report-only | theorems with more than K_MAX=64 premises, so no pointer label exists for the tail: 27 of 196929. The other side of S3's K=64 coverage 0.99985, and the `|deps| > K` policy S6 has to pin. Excluded from the render population — a sequence that cannot be built is not a sequence that renders wrong | pass |
| `tok.render_exact_frac` | 1.0 | 1.0 | >= | 135672 proofs with >=1 premise [node1]: gold pointer labels, rendered, compared to the source byte for byte. 0 error(s) | pass |
| `tok.repl_clean_canonical_frac` | 0.98 | — | report-only | 196/200 with every premise occurrence rewritten to its resolved full name — the text a pointer label renders back to. 98 of 200 proofs are changed by that rewrite. The residue is not a tokenizer defect: an identifier in a NON-TERM position (a case label, a structure field, a named argument) is not a premise reference, and expanding it is what breaks. S6's label builder needs the position filter | pass |
| `tok.repl_clean_frac` | 1.0 | 1.0 | >= | 200/200 gold proofs, decode(encode(p)), re-elaborated against their own BASE in their own declaration context [hyperlolipop]. On the legacy artifact this is 0/200 by construction — every newline is gone | pass |
| `tok.span_alignment_frac` | 0.996722 | 0.995 | >= | 330350 outermost tactic spans over 105933 proofs [node1]; both ends on token boundaries, a leading Metaspace counted as the boundary it is | pass |
| `tok.span_separable_frac` | 1.0 | 1.0 | >= | no tactic in the antichain shares a token with another tactic — the property §6's 'masked in full or kept intact' rests on. Where it and the row above differ, the cause is a trailing `;`, `)` or `⟩` glued to the tactic's last token — which S5's pre-tokenizer now isolates, at 3.40% of the token budget | pass |

## Open gaps

- **GAP-M4-001** (medium) blocks ['S6'] — dep_occurrences matches a premise by TEXT, so it also matches an identifier that is not a term reference. §5.3 gives a premise one slot rendering one string, so an abbreviated occurrence must be expanded to the resolved full name — and expanding a case-alternative label breaks the proof: `induction hx using Submonoid.closure_induction with | one => ...` becomes `| Submonoid.one =>` and Lean answers `Invalid alternative name`. Structure-instance fields and named arguments have the same shape. Measured as tok.repl_clean_canonical_frac over the 200 gold proofs; tok.render_exact_frac (the string property) is unaffected at 1.0 over all 196,929 blocks.

## Do not proceed if

> Detokenised proofs do not elaborate cleanly — that is the same blocker as S4, caught end to end.

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
