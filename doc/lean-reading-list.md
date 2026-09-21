# Reading list — Lean's structure, from the type theory down to the token

Written 2026-08-07. Four layers, answering three questions in order:

1. **What mathematical/CS principle encodes logical reasoning at all?** (Layer 1)
2. **How is that principle implemented as a running system?** (Layer 2)
3. **What, concretely, IS a theorem's signature — and how does it become tokens?** (Layers 3 and 4)

Two conventions borrowed from `references/`: each entry says **what it gives you** and **why it
binds here**, and anything already archived in this repo is marked → so it is not re-fetched.
Pinned toolchain throughout: **Lean v4.31.0 · mathlib `fabf563a`**, source at
`~/.elan/toolchains/leanprover--lean4---v4.31.0/src/lean/`. Line numbers below were read from that
tree on 2026-08-07 and will drift on a toolchain bump.

**The honest headline: Layer 4 has no canonical source.** There is a large literature on tokenizing
*code* and none on tokenizing *Lean*. Every ML-on-Lean system (LeanDojo, PACT, ntp-toolkit,
DeepSeek-Prover) makes tokenization decisions and none of them publishes an ablation over those
decisions. S4/S5's `LayoutCodec` was invented here because nothing to copy exists. Read Layer 4 as
transfer from code, plus this repo's own measurements.

---

## Layer 0 — what is already pinned in this repo

Read these first. They are the parts of the answer that are *already version-pinned and probe-backed*,
and re-deriving them from a textbook is slower and less reliable than reading the note.

| in-repo | answers |
|---|---|
| `references/lean/INDEX.md` | the map — 16 notes, 48 probes, how a claim is pinned |
| `notes/kernel-and-axioms.md` | Lean's trusted base and its three axioms, as `verify.py` uses them |
| `notes/sufficiency-source-vs-kernel.md` | **the gap between "what the source names" and "what the kernel consumes"** — the single most important structural fact for SCMD, and it is measured |
| `notes/constantinfo.md` | the eight ways a declaration can exist in the environment |
| `notes/names-and-visibility.md` | resolution, namespaces, `protected`, private-name mangling |
| `notes/hypothesis-style.md` + `notes/minted-globals.md` | universe rigidity — the type theory reaching up and killing a design |
| `notes/pretty-printing.md` | **`ppExpr` prints for a reader, not for a parser** — the Layer 3→4 seam |
| `notes/syntax-and-parsing.md` | which written atoms are term references, and in which environment |
| `notes/infotrees.md` | the elaborator's own record of what it did, with source spans |
| `notes/binder-names.md`, `notes/naming-convention.md`, `notes/to-additive.md` | the surface conventions |
| `references/notes/carneiro2019leantt.md` → | Lean's type theory, quoted with page numbers |
| `references/lean/OPEN.md` | what this repo could not settle, incl. `type-theory` as a named coverage gap |

`references/lean/INDEX.md` names `type-theory` as one of five topics with a consumer and no note.
**This list is the input to writing that note**, not a substitute for it.

---

## Layer 1 — the principle: how a proof becomes an object

The claim to internalise: **a proof is a term, a proposition is a type, and checking a proof is
type-checking.** Everything else in Lean is machinery for making that ergonomic.

### 1.1 The core correspondence

- **Sørensen & Urzyczyn, *Lectures on the Curry–Howard Isomorphism*** (Elsevier, 2006; the 1998
  lecture-note version circulates free).
  *Gives you:* the correspondence built up carefully — implication/function, conjunction/product,
  disjunction/sum, quantifier/dependent type — with the proof-normalisation ↔ computation half,
  which is the part most informal accounts skip.
  *Binds here:* it is why `axioms_ok` is a meaningful check at all. Read Ch. 1–4 and 10.

- **Martin-Löf, *Intuitionistic Type Theory*** (Bibliopolis, 1984 — the Padova lectures).
  *Gives you:* dependent types from first principles by the man who invented them, in ~90 pages, in
  prose. The four judgement forms and the meaning explanations.
  *Binds here:* Lean's `Expr` constructors are a direct encoding of these judgements. `forallE` is
  Π; `sort` is the universe judgement. Reading `Expr.lean` after this is reading a familiar thing.

- **Pierce, *Types and Programming Languages*** (MIT, 2002), Ch. 9, 22, 29–30; then
  **Pierce (ed.), *Advanced TAPL*** (2005) Ch. 2 ("Dependent Types", Aspinall & Hofmann).
  *Gives you:* the CS-side vocabulary — judgements, contexts, substitution, progress/preservation,
  de Bruijn indices, bidirectional typing.
  *Binds here:* `Expr.bvar (deBruijnIndex : Nat)` at `Lean/Expr.lean:321` is TAPL Ch. 6, verbatim.
  Skip TAPL if you already have this; it is the longest item on the list.

### 1.2 The specific theory Lean implements

- **Coquand & Huet, "The Calculus of Constructions"** (*Information and Computation* 76(2–3), 1988)
  and **Coquand & Paulin-Mohring, "Inductively defined types"** (COLOG-88, LNCS 417, 1990).
  *Gives you:* CoC, then CIC — the impredicative-`Prop`-over-predicative-`Type` design and the
  inductive-family extension.
  *Binds here:* Lean is a CIC variant. These two papers are the "variant of *what*".

- **Carneiro, *The Type Theory of Lean*** (MS thesis, CMU, 2019) → `references/notes/carneiro2019leantt.md`.
  *Gives you:* **the definitive statement of Lean's actual theory**, 44 pages, including the four
  places it departs from Coq: definitional proof irrelevance, universe polymorphism attached to
  declarations, the `Quot` primitive, and definitional η.
  *Binds here:* already load-bearing — it is the source that killed the hypothesis-style substrate
  (universe rigidity, GAP-M2-008). If you read one item on this whole list, read this one.
  PDF: `https://github.com/digama0/lean-type-theory/releases/download/v1.0/main.pdf`

- **Gilbert, Cockx, Sozeau & Tabareau, "Definitional Proof-Irrelevance without K"** (POPL 2019).
  *Gives you:* why definitional proof irrelevance is delicate and what it costs.
  *Binds here:* Lean has it and Coq does not. It is why two proofs of the same `Prop` are
  interchangeable *to the kernel* — directly relevant to any claim about proof canonicity, and to
  why `Prop`-valued arguments can be erased.

- **Hurkens, "A simplification of Girard's paradox"** (TLCA 1995).
  *Gives you:* the two-page reason `Type : Type` is inconsistent, hence why there is a universe
  hierarchy and hence why `Level` exists as a separate syntactic category at all.
  *Binds here:* `Lean/Level.lean` (674 lines) exists because of this paper. Universe rigidity is
  downstream.

- **Diaconescu, "Axiom of choice and complementation"** (*Proc. AMS* 51, 1975).
  *Gives you:* choice ⟹ excluded middle, constructively.
  *Binds here:* Lean's three axioms are `propext`, `Quot.sound`, `Classical.choice`; the third makes
  the logic classical *by this argument*, which is why the `#print axioms` check is a three-name
  check and not a longer one.

### 1.3 Why a kernel is trustworthy

- **Carneiro, "Lean4Lean: Verifying a Typechecker for Lean, in Lean"** (arXiv `2403.14064`, 2024).
  *Gives you:* a second complete Lean-4 typechecker, 20–50% slower than the C++ reference, able to
  check all of mathlib — plus formalised metatheory.
  *Binds here:* it is the de Bruijn criterion made concrete, and the best available description of
  *what the kernel actually does*, since the C++ kernel is not shipped in the elan toolchain.

- **Abel, Öhman & Vezzosi, "Decidability of conversion for type theory in type theory"** (POPL 2018).
  *Gives you:* the algorithm behind definitional equality — the thing that decides whether two
  differently-written terms are the same term.
  *Binds here:* `defeq` is what `scmd/lean/hypo.py` checks with `noncomputable example : β := @name`.
  This paper is what that check is a use of. Optional but clarifying.

---

## Layer 2 — the implementation: Lean 4 as a system

The claim to internalise: **Lean 4 is a small kernel wrapped in a large, user-extensible frontend**,
and almost everything surprising about parsing Lean comes from the extensibility, not the kernel.

- **de Moura & Ullrich, "The Lean 4 Theorem Prover and Programming Language"** (CADE-28, 2021,
  LNCS 12699).
  *Gives you:* the 15-page architecture overview — kernel / elaborator / macro system / compiler,
  and the bootstrapping story.
  *Binds here:* the orientation document. Read it before the thesis.

- **Ullrich, *An Extensible Theorem Proving Frontend*** (PhD thesis, KIT, 2023;
  `https://doi.org/10.5445/IR/1000161074`).
  *Gives you:* **the definitive account of everything between source text and `Expr`** — the
  `Parser` combinator framework, the `Syntax` datatype, macro expansion, hygiene, the elaborator's
  structure, and the delaborator going back the other way.
  *Binds here:* this is the Layer-3-and-4 reference. S2's `set_option … in` nesting surprise, S7's
  parse-time `unknown tactic`, and every pretty-printing finding in `notes/pretty-printing.md` are
  all phenomena this thesis explains from the design. **Highest value-per-page on the list for a
  tokenizer author.**

- **Ullrich & de Moura, "Beyond Notations: Hygienic Macro Expansion for Theorem Proving Languages"**
  (IJCAR 2020; extended in LMCS 2022).
  *Gives you:* macro hygiene in a dependently-typed setting.
  *Binds here:* why identifiers carry `MacroScope`s, and hence why an identifier in `Syntax` is not
  simply a string. It is the mechanism behind the dagger-sanitised names in
  `T-pp-sanitizes-shadowed-names-with-a-dagger`.

- **Selsam, Ullrich & de Moura, "Tabled Typeclass Resolution"** (arXiv `2001.04301`, 2020).
  *Gives you:* how `[inst : Monoid α]` gets solved, and why the naive procedure diverges on mathlib.
  *Binds here:* instance binders are a large fraction of every mathlib signature. This paper is why
  they can be *omitted* from the surface and still resolve — i.e. why the printed signature and the
  elaborated one differ in a systematic, recoverable way.

- **The mathlib Community, "The Lean Mathematical Library"** (CPP 2020).
  *Gives you:* the library's own account of its design, naming and typeclass hierarchy.
  *Binds here:* the corpus. Read alongside `notes/naming-convention.md`, which measures what this
  paper prescribes (and finds 7.35% cited-name suffixing against a 5.50% declared rate).

- **"A Comprehensive Survey of the Lean 4 Theorem Prover: Architecture, Applications, and Advances"**
  (arXiv `2501.18639`, 2025).
  *Gives you:* a current map of the ecosystem and the ML-on-Lean work.
  *Binds here:* cheapest way to find out whether something has been tried. Treat as an index, not as
  a source — survey figures are not verified here.

### The three books (use as reference, not front-to-back)

- ***Theorem Proving in Lean 4*** (Avigad, de Moura, Kong, Ullrich) — the type theory as a *user*
  meets it. Ch. 2 (Dependent Type Theory), 4 (Quantifiers), 7 (Inductive Types), 8 (Structures) are
  the relevant ones.
- ***Metaprogramming in Lean 4*** (Paulino et al.) — `Expr`, `Syntax`, `MetaM`/`TermElabM`/`TacticM`,
  writing elaborators. **This is the book that makes `Lean/Expr.lean` readable.**
- ***Functional Programming in Lean*** (Christiansen) — only if the ML-family syntax itself is in the
  way.

`https://leanprover-community.github.io/papers.html` is the community's own curated paper list, kept
current.

---

## Layer 3 — what a signature actually is

This layer is best read as **source, not papers.** Below are verified pointers into the pinned
toolchain. The mental model:

```
source text  ──parse──▶  Syntax  ──elaborate──▶  Expr  ──addDecl──▶  ConstantInfo in Environment
             ◀─────────  (delaborate / pretty-print)  ◀────────────
```

Every arrow loses information, and **the return arrow loses different information than the forward
one.** That asymmetry is the whole of `notes/pretty-printing.md` and most of SCMD's M4 pain.

### 3.1 The term representation — `Lean/Expr.lean` (2,434 lines)

Thirteen constructors, and a theorem statement is built from six of them:

| line | constructor | what it is |
|---|---|---|
| `Expr.lean:321` | `bvar (deBruijnIndex : Nat)` | a bound variable, **positionally** — no name |
| `Expr.lean:336` | `fvar (fvarId : FVarId)` | a free variable (a local hypothesis) |
| `Expr.lean:344` | `mvar (mvarId : MVarId)` | a metavariable — an unsolved hole |
| `Expr.lean:352` | `sort (u : Level)` | `Prop`, `Type u`, `Sort u` |
| `Expr.lean:360` | `const (declName : Name) (us : List Level)` | **a citation of a premise** — this is the node SCMD's pointer head points at |
| `Expr.lean:372` | `app (fn arg : Expr)` | application, curried |
| `Expr.lean:383` | `lam (binderName, binderType, body, binderInfo)` | λ |
| `Expr.lean:402` | `forallE (binderName, binderType, body, binderInfo)` | **Π — the signature's spine** |
| `Expr.lean:421` | `letE (declName, type, value, body, nondep)` | `let` |
| `Expr.lean:434` | `lit` | literal |
| `Expr.lean:446` | `mdata (data : MData) (expr : Expr)` | annotation, semantically transparent |
| `Expr.lean:469` | `proj (typeName : Name) (idx : Nat) (struct : Expr)` | structure projection |

Two things to take from this table. **`binderName` is stored but carries no semantics** — the term
is de Bruijn — which is the formal reason SCMD may randomise slot names at all. And **`const` is the
only node that names a premise**, so "which premises does this statement cite" is a walk collecting
`const` heads; `notes/sufficiency-source-vs-kernel.md` is the measurement of how far that set is
from what the *source text* names.

**`BinderInfo`, `Expr.lean:71–80`** — four cases, and they are exactly the four bracket styles:

| case | surface |
|---|---|
| `default` | `(x : α)` |
| `implicit` | `{x : α}` |
| `strictImplicit` | `⦃x : α⦄` |
| `instImplicit` | `[Decidable α]` |

A signature is therefore a **telescope**: a right-nested chain of `forallE`, each rung carrying a
name, a type, and one of these four annotations, ending in the conclusion. Tokenizing a signature is
tokenizing that chain — and the bracket style is *not* decoration, it decides whether the argument
appears at a call site.

### 3.2 Universes — `Lean/Level.lean` (674 lines)

`Level` is `zero | succ | max | imax | param | mvar`. `imax` exists solely to make `Prop`
impredicative. A declaration carries a `levelParams : List Name` and every `Expr.const` carries a
`List Level` substituting them.

**This is the rigidity that ended GAP-M2-008**: the binding site is the *declaration*, and the
telescope has no universe binder to offer. `carneiro2019leantt` §2.8 and §6.1 are the citations;
`K-hypothesis-universes-are-rigid` is the probe.

### 3.3 The declaration — `Lean/Declaration.lean` (555 lines)

**`ConstantInfo`, `Declaration.lean:429–438`** — eight variants: `axiomInfo`, `defnInfo`, `thmInfo`,
`opaqueInfo`, `quotInfo`, `inductInfo`, `ctorInfo`, `recInfo`. Every premise in the universe is one
of these. `notes/constantinfo.md` has the census over mathlib, and `notes/generated-declarations.md`
covers the four kinds that have no source text — which is GAP-M2-001, the 9,328 typeless premises.

Also worth reading: `Lean/Environment.lean` (2,820) for how the constant table and its extensions
work; `Lean/LocalContext.lean` (690) and `Lean/MetavarContext.lean` (1,552) for the elaboration-time
side.

### 3.4 Ask Lean directly

Faster than any of the above for building intuition. In a REPL or scratch file with `import Mathlib`:

```lean
#check @Nat.add_comm                       -- the signature as a user sees it
#print Nat.add_comm                        -- signature + value
#print axioms Nat.add_comm                 -- the trusted base actually used
set_option pp.all true in #check @Nat.add_comm          -- nothing elided
set_option pp.explicit true in #check @Nat.add_comm     -- implicits made visible
set_option pp.universes true in #check @Nat.add_comm    -- level parameters
open Lean in #eval do
  let env ← getEnv
  IO.println (repr (env.find? `Nat.add_comm).get!.type)  -- the raw Expr
```

The gap between the first and the fourth line is precisely the information a tokenizer must decide
whether to spend budget on. This repo has already measured one instance of that decision: the
root-scope rendering pass moved standalone elaboration 0.450 → 0.807 at 70.4 tokens, while
`pp.fullNames` on top of it changed the rate by nothing and `+ pp.universes` cost 36 tokens
(`notes/pretty-printing.md`).

---

## Layer 4 — tokenization

**There is no paper on tokenizing Lean.** Confirmed by search on 2026-08-07: the ML-on-Lean systems
all tokenize, none ablates it. So this layer is (a) the code-tokenization literature, (b) the
structure-aware alternatives, (c) what the Lean systems actually did, and (d) this repo's own
measurements — which are, as far as I can tell, the most detailed public numbers on the question.

### 4.1 The general machinery

- **Sennrich, Haddow & Birch, "Neural Machine Translation of Rare Words with Subword Units"**
  (ACL 2016, arXiv `1508.07909`) — BPE. The original.
- **Kudo & Richardson, "SentencePiece"** (EMNLP 2018 demo, arXiv `1808.06226`) — the
  whitespace-as-a-character trick (`▁`/Metaspace) and language-independent segmentation.
  *Binds here:* SCMD's `LayoutCodec` is a Metaspace variant with an explicit `↵<n>` newline+indent
  token, built because Lean is whitespace-significant and `WhitespaceSplit` destroyed layout at
  encode time (GAP-TOK-001). Read this to see what the codec is a modification of.
- **Kudo, "Subword Regularization"** (ACL 2018, arXiv `1804.10959`) — unigram LM tokenization, the
  main alternative to BPE.
- **Radford et al., GPT-2 report (2019)** §2.2 — byte-level BPE.
  *Binds here:* **Lean is Unicode-dense** (`∀ ∃ → ↦ ⟨⟩ ∘ ⁻¹ 𝓝 ℝ ≫ ⊢`). Byte-level BPE spends 2–4
  bytes per glyph before any merge; a character-level alphabet does not. This is a real fork and
  `scmd/tok/`'s `CARD.json` records which side it took.
- **Xue et al., "ByT5"** (TACL 2022, arXiv `2105.13626`) — the token-free extreme, as the control
  case for "how much is the tokenizer buying".

### 4.2 The parts that transfer from code

- **Dagan, Synnaeve & Rozière, "Getting the most out of your tokenizer for pre-training and domain
  adaptation"** (arXiv `2402.01035`, 2024; code at `gautierdag/tokenizer-bench`).
  *Gives you:* the closest thing to a systematic study — vocabulary size, pre-tokenization regex and
  tokenizer training data ablated against HumanEval/MBPP, with compression *and* downstream
  measured separately.
  *Binds here:* **the most directly useful item in Layer 4.** Its finding that the pre-tokenization
  regex matters as much as vocabulary size is exactly the lesson S4 paid 3.40% of the token budget
  to learn (isolating `)` to reach 0.995 span alignment).
- **Tao et al., "Scaling Laws with Vocabulary"** → already in `references/` as `tao2024scalingvocab`.
  *Binds here:* the data-constrained vocabulary optimum moves *down* (16K → 10K), which is the
  argument for ms16k over ms32k, and it is already cited in the CLAUDE.md G.6 discussion.
- **Gong et al., "AST-T5: Structure-Aware Pretraining for Code Generation and Understanding"**
  (ICML 2024, arXiv `2401.03003`).
  *Gives you:* using the parse tree to choose *masking spans* rather than to change the vocabulary.
  *Binds here:* SCMD already does the analogous thing — tactic-granular masking, from
  `leang2026pythagoras`. AST-T5 is the general form of that move.
- **Kapur et al., "Diffusion On Syntax Trees"** → already in `references/` as `kapur2024syntaxtrees`.
  *Binds here:* the maximal version — denoise the tree, never the string. Listed in `INDEX.md` as
  scale-up, and it is the alternative Layer 4 would collapse into if token-level ever stops working.

### 4.3 What the Lean systems actually did

Read these **for their data pipelines**, not their results:

- **Han, Rute, Wu, Ayers & Polu, "Proof Artifact Co-training"** (ICLR 2022, arXiv `2102.06203`).
  *Gives you:* nine self-supervised tasks extracted from **kernel-level proof terms** — not from
  source text. 32% → 48% on held-out theorems.
  *Binds here:* the strongest published statement that the `Expr`-level representation carries
  trainable signal the surface syntax does not. Directly relevant to whether SCMD should ever encode
  premises as elaborated types rather than source (which is the `_from_source` vs
  `render_premise(style=HYP)` decision, already taken in `build.py`).
- **Yang et al., "LeanDojo"** → already in `references/` as `yang2023leandojo`; repo pinned in
  Tier D. *Binds here:* the premise-retrieval data format and the `novel_premises` split.
- **`cmu-l3/ntp-toolkit`** → already Tier D. *Binds here:* the environment-name extraction that
  GAP-M2-001 is a variant of.
- **Polu & Sutskever, "Generative Language Modeling for Automated Theorem Proving"** (arXiv
  `2009.03393`) and **Lample et al., "HyperTree Proof Search"** (NeurIPS 2022, arXiv `2205.11491`)
  — the two prior generations, for how the state/tactic serialisation evolved.
- **Azerbayev et al., "Llemma"** (ICLR 2024, arXiv `2310.10631`) — math-specific continued
  pretraining at scale. *Corrected 2026-09-13:* this line called it "a math-specific vocabulary",
  and it is not one — Llemma-7b's `tokenizer.json` is byte-identical in vocabulary and merges to
  CodeLlama-7b's (fingerprinted in `doc/lean-tokenizers-survey-2026-09-13.md`), which is what the
  paper's "initialized from Code Llama" implies. Read it for the data, not the tokenizer.

### 4.4 This repo's own results, which are the state of the art here

Not a reading list item so much as the reason the list stops: `reports/S4-M4-tokenizer.md` and
`reports/S5-*` measure, on mathlib, things nobody else has published — chars/token against a
408-file holdout for three artifacts, span↔token alignment at 0.9967, separability at 1.000000, the
ten-point masking-granularity frontier in `[S4.thresholds]`, and the 2.74%-of-corpus cost of a
leading space in the codec. **When Layer 4 and this repo disagree, this repo measured it and they
did not.**

---

## Suggested paths

**Path A — one week, understand the system.**
`references/lean/INDEX.md` → de Moura & Ullrich CADE 2021 → *Theorem Proving in Lean 4* Ch. 2, 4, 7 →
Carneiro's thesis (all 44 pp.) → *Metaprogramming in Lean 4* Ch. 1–4 → `Lean/Expr.lean` and
`Lean/Declaration.lean` with the §3.4 commands open in a REPL.

**Path B — foundations, for the `type-theory` KB note.**
Sørensen & Urzyczyn Ch. 1–4 → Martin-Löf 1984 → Coquand & Huet 1988 → Coquand & Paulin-Mohring 1990 →
Carneiro's thesis §2 (esp. §2.8) → Hurkens → Gilbert et al. POPL 2019 → Lean4Lean. Then write the
note against `notes/kernel-and-axioms.md`'s existing probes and add probes for the claims that need
them.

**Path C — tokenizer-focused, shortest.**
`notes/pretty-printing.md` and `notes/syntax-and-parsing.md` → Ullrich's thesis (parser, `Syntax`,
delaborator chapters) → `Lean/Expr.lean:298–470` and `Declaration.lean:429–438` → Dagan et al. 2024 →
PACT → `reports/S4-M4-tokenizer.md`. This is the path that would actually change a decision in
`scmd/tok/`.

---

## Provenance

Verified by search on 2026-08-07: Ullrich's thesis (title, KIT 2023, DOI
`10.5445/IR/1000161074`), `2001.04301` Tabled Typeclass Resolution, `2403.14064` Lean4Lean,
`2102.06203` PACT (ICLR 2022), `2402.01035` Dagan et al. + `gautierdag/tokenizer-bench`, and the
absence of Lean-specific tokenization literature. The Lean source line numbers were read from the
pinned v4.31.0 tree the same day. The remaining classics (Martin-Löf, Coquand–Huet,
Coquand–Paulin-Mohring, Sørensen–Urzyczyn, Pierce, Hurkens, Diaconescu, Abel et al., Gilbert et al.,
mathlib CPP 2020, Sennrich, Kudo, Xue, Polu, Lample, Azerbayev, Gong) are cited from knowledge and
are standard, but **none has been fetched into `references/pdf/` and none carries a verbatim quote**
— so nothing here is citable in `whitepaper.md` under this project's citation-hygiene rules until it
goes through the normal `references/` intake with a note file.
