# Round 3 plan — the maintainer's regime

**Requested 2026-09-25.** Deepen for a 50–100M model with a vocabulary of ~2k. Deepen the rules for
tokenizing Lean in de Bruijn/constant form. Treat SCMD as an **action LM**: a toolbox of BASE
premises plus Ambient, used to solve a target combinatorial problem. Ask whether training on
minimised code helps.

"Minimised code" is read two ways, and both are searched: (a) **minified/anonymised** code, with
names stripped or normalised; (b) **minimised proofs**, shortest or golfed. Four new research
questions were added to `KB.json` (Q5–Q8).

**Not re-read.** The curated `references/` library already holds the grammar-as-action-space lane:
`yang2019astactic`, `yin2018tranx`, `rabinovich2017asn`, `bansal2019holist`,
`sanchezstern2019proverbot`, `guo2019hoogleplus`. It also holds the variable-representation lane:
`paliwal2019graphrepr`, `maziarz2021hashingalpha`, `kaliszyk2012flyspeck`,
`ivanov2018anonymouswalk`, `kogkalidis2024quill`, and `li2025tokdrift` / `dong2024xgrammar`. Readers
are pointed at those notes (`references/notes/<key>.md`) for cross-links.

| # | derived from | strategy | keys | what would change our view |
|---|---|---|---|---|
| A1 | round-2 lead (ByT5 §6.2: tiny vocab needs depth) | named-work | `wies2021which` | A theory tying V to optimal depth/width would size a 2k-vocab model's shape (d vs L) |
| A2 | Q3 geometry at d≤768; round-1 lead (softmax bottleneck) | gap filling | `godey2024why`, `godey2026lost` | If d<1000 saturates because of the head, then V=2k (V/d≈3–4) relieves or removes that bottleneck |
| A3 | round-2 lead: 0–4K vocabularies win in MT | named-work | `ding2019call` | Transformer-specific evidence that tiny V is optimal on small data |
| A4 | tiny-vocab extreme | adversarial | `alrfou2018character` | What a character-level LM needs (depth, auxiliary losses) — the cost side of V→small |
| B1 | Gap 4 (diffusion × V) | gap filling | `schiff2024simple` | If uniform noise matches masking at small V, a 2k vocabulary opens the sampler/noise design space |
| B2 | small models × small vocab | gap filling | `bunzeck2024small` | Direct small-LM evidence for grapheme/character-level units |
| B3 | code vocabulary explosion; round-2 lead | named-work | `karampatsis2020big` | Whether identifier explosion (absent under de Bruijn) was the main reason code needs large V |
| C1 | Q6: formal-term LM on S-expressions | gap filling | `rabe2020mathematical` | How a formal-term LM tokenizes and masks (subtree masking vs token masking) |
| C2 | Q6 + Q8: Metamath LM, proof shortening | gap filling | `polu2020generative` | Tokenization of a formal language; shorter proofs as a by-product and training signal |
| C3 | Q6/Q7: grammar-constrained merges | terminology (AST BPE) | `muller2019byte` | Whether merges restricted to AST siblings beat plain BPE on small data |
| C4 | Q6: index/digit tokens; KB round-1 candidate | named-work | `singh2024tokenization` | Direction and granularity of number tokenization, which binds de Bruijn index tokens |
| D1 | Q7: BPE over actions | cross-domain | `yunis2023subwords` | BPE as macro-action (skill) discovery — the action-LM view of a tokenizer |
| D2 | Q7: abstraction discovery by compression | named-work | `bowers2022top` | Library learning as *learned vocabulary* over λ-terms (Stitch works on de Bruijn-indexed programs) |
| D3 | Q7 adversarial | adversarial | `berlotattwell2024library` | If learned libraries are not reused, then "compression = useful abstraction" fails for math |
| D4 | Q7: set-valued action context (BASE is a set) | cross-domain | `hou2025actionpiece` | Tokenizing unordered feature sets, with permutation regularisation — SCMD's set-conditioned shape |
| E1 | Q8(a): training on obfuscated code | named-work | `roziere2021dobf` | Whether anonymised code is a better or worse *pretraining* signal |
| E2 | Q8(a): what code models use | gap filling | `troshin2022probing` | Whether identifiers or syntax (punctuation) carry the signal |
| E3 | Q8(b): Lean proof minimisation | gap filling | `gu2025proofoptimizer` | Whether shorter Lean proofs as training data improve a prover |
| E4 | Q8(b): shorter certificates → data efficiency | cross-domain | `ghanem2024learning` | Whether iteratively shortened targets improve learning |

Deferred (relevant, over budget): `wang2023treepiece`, `grand2023lilo`, `yuan2026discrete`,
`miranda2023transformer`.
