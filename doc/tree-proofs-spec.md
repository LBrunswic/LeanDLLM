# Tree-structured proofs — specification skeleton (X-064, M5)

**Status: SKELETON, 2026-10-11, node1.** Written before any of M0–M4 has a number. Every place a
decision depends on a measurement carries a `TODO(Mx)` marker naming the measurement. Nothing here
is adopted, nothing is a `gates.toml` row, and the guide values in §8 are **report-only**. The
measurements and their guide values are defined in the approved plan
(`~/.claude-main/plans/encapsulated-weaving-lollipop.md`) and in `plan/EXPERIMENTS.md` row X-064.
The feasibility report that will fill the TODOs is `doc/tree-proofs-feasibility-2026-10-1x.md`
(not yet written).

**What is proposed (the maintainer's proposal of 2026-10-11, restated).** Generate the proof as a
Lean **surface `Syntax`** tree (a DAG once binder back-edges are added) rather than as a flat cst2k
id stream. The pieces:

- grammar constructors instead of tokens;
- an embedding of the proof status, meaning the goal at each hole;
- subtree masking, where a mask hides a node and everything below it, decoded along a partial order;
- compiler feedback from elaborating partial proofs whose holes are written as `?_`.

**Why it is on the table.** On the 881-target floor complement of `[S43f]`, most draws fail before
Lean checks any proof content (`doc/s43f-cases-2026-10-11.html`, "How the draws fail"):

- **decode error, 41% of complement draws** (46% on never-solved targets): a hole is filled by a
  non-name, or a template is short of a filler (`scmd/tok/cst/decode.py:43`, `:71` in
  `~/LeanDLLM-v5e-train`);
- **parse error**: the text reaches Lean and stops parsing, usually because the proof ends
  mid-term;
- **name used as a tactic**: e.g. `by Ideal.absNorm_eq_one_iff`.

The plan gives these as about 41% / 20% / 6%. X-063's level-1 sampler (`doc/syntax-decoder-l1.md`
on `exp/syntax-decoder-l1`) already removes the first class at sampling time: 230/640 undecodable
off against 0/640 under l1 in its 20-target smoke. It says nothing about the other two.

**What this document is not.** It is not a design commitment, and it does not price a training run.
§6 states plainly that the proposal moves SCMD toward tree-autoregression, and §8 states what would
kill it.

---

## 1. Representation

### 1.1 The object

The proof is the `Syntax` that Lean's parser produces for the text after the declaration's value
separator. That text is a `term`, and a `by` block is a `term` whose child is a `tacticSeq`. The tree
is taken **at the declaration's own token table**, because Lean's token table is mutable inside a file
(`doc/integration-candidates.md` B3, `:165`). So the tree, and the constructor set it is written in,
are facts about the pin (mathlib at v4.33.1, library `/data/scmd/lean/library-v4.33.1`) and about the
scopes the declaration opens. They are not facts about "Lean".

Lean's `Syntax` has four shapes (`syntaxJson`, `~/scmd-bench-probe/lean/scmd-export/ScmdExport/Dag.lean:118`):
`node kind args`, `atom val`, `ident raw val preresolved`, `missing`. The existing serializer drops
`SourceInfo`, on the stated grounds that this is exactly what `BEq Syntax` (`structEq`) compares. The
tree mode M2 needs **adds positions back**: §5's error localisation maps a Lean message position to a
node, and that needs them.

### 1.2 Node kinds as constructors

- **One constructor per `SyntaxNodeKind`** that occurs in the training proofs. The output alphabet of
  the tree decoder at an expandable hole is this constructor set, plus the leaf classes of §1.4.
- **Atoms inside a node are not emitted when the kind determines them.** `by`, `:=`, `[`, `,` and
  `=>` follow from the kind and its child structure. Optional pieces such as `only`, `←`, `at h` and
  `?` are `nullKind` children with 0 or 1 entries, so they are child structure, not atoms.
- **The residue is kinds whose atom is a choice**, where two spellings share one kind. Those need an
  atom-choice leaf. `TODO(M1)`: count the kinds whose atoms are not a function of (kind, child
  shape), and the share of nodes they cover.
- **The vocabulary size is M1's first number.** The guide is ≤ ~500 kinds covering 99.9% of nodes.
  `TODO(M1)`: number of kinds; coverage curve at 90/99/99.9% of nodes; the tail policy, which is
  either refusing a row that uses a tail kind or adding an `⟨other-kind⟩` escape that renders the
  subtree as flat cst2k.

### 1.3 Variable arity

Lean's `many`, `sepBy` and `many1` produce `nullKind` nodes with a variable number of children:
tactic sequences, application argument lists, `simp [..]` lemma lists, `rcases` patterns. Three
encodings are candidates. The spec does not choose before M1.

| encoding | how | cost | fits |
|---|---|---|---|
| **(a) cons-list** | binary `cons(head, tail)` / `nil` | depth grows with list length, which gives sequential steps | tactic sequences, where the chain order (§4.2) is wanted anyway |
| **(b) arity head** | the parent's expansion predicts a count `n` (bucketed), which opens `n` sibling holes | one more classification per variadic node; a count that is wrong makes the subtree wrong | short term-argument lists, where siblings are independent (§4.2) |
| **(c) flat span** | the variadic child is emitted as a cst2k span with the existing l1 grammar | no tree benefit inside the span | the tail, e.g. long `simp` lists |

`TODO(M1)`: the distribution of child counts per variadic kind (median, p99, max) and the share of
nodes under a variadic parent. Then pick (a) or (b) per kind, with (c) as the overflow.

### 1.4 Leaves (atoms of meaning)

Every `ident` leaf is classified **exactly as v5e's proof stream already classifies a denoting
reference**. The classes come from the v5e view design (`~/LeanDLLM-v5e-train/doc/v5e-view-design-2026-10-04.md`
§2, §4) and from `scmd/data/view/assemble2.py:429` `IdLayout`:

| leaf class | id range in `IdLayout` | emitted? |
|---|---|---|
| BASE pointer, slot `j` | `[V_out, V_out + k_max)` | yes, which is where the pointer head stays |
| CORE token, one per constant of the arm's core (D7) | `[V, V_out)` | yes |
| `⟨self⟩` | in `[0, V)` | yes |
| local, a canonical `x₀…x₆₃` / `h₀…h₆₃` row (Article 4) | in `[0, V)` | yes, but see §1.5 |
| syntax word: a tactic head inside a kind, a label, a named argument, an option (D6 vocabulary) | in `[0, V)` | only where the kind does not already fix it |
| numeral | numeral characters, one per symbol | yes, as a leaf sequence |
| INDEX token `η`, `⟨c⟩` | `[index_base, overflow_id]` | **never**: read-only, target and slot views only, as in v5e |

**The l1 grammar's NAME class becomes a leaf type.** A hole that Lean's grammar marks as an
identifier position (`ident`, or `term` reduced to an identifier) can take only NAME leaves. A
tactic-position hole takes only tactic constructors. "Name used as a tactic" therefore cannot be
written. This is **unreachable rather than unlikely**, which is the `yang2019astactic` property
(§7).

**The encoder side does not change.** Target and slot views stay cst2k flat streams with index
tokens, exactly as in v5e. Only the proof stream becomes a tree. The pointer head's target set,
`[vocab; pointer]` (R9), is preserved: at an identifier hole the decoder ranks pointers, core
tokens, `⟨self⟩` and locals against each other, as it does today.

### 1.5 Binder back-edges (tree to DAG)

A local leaf refers to the node that introduced it: `fun x =>`, `intro h`, `obtain ⟨a, b⟩ := …`,
`have h : … := …`, `cases … with`, `rcases` patterns. Two representations:

- **(i) Canonical index rows (today).** The binder table names locals `x₀, x₁, …` in introduction
  order, and the leaf is the row. No edge is stored, and scope is implicit.
- **(ii) A pointer to the binder node.** The leaf is an edge to the introducing node. This is
  `kogkalidis2024quill`'s resolution of de Bruijn indices. The note quotes: *"we take the extra step
  of actually resolving the indexing instruction, substituting the de Bruijn index with a pointer to
  the node introducing the referent."* The tree becomes a DAG, and a local can only point at a
  binder that is **in scope**, which is a second structural legality rule.

Scope differs by sublanguage, and the spec has to state it rather than assume a lexical tree:

- **Term binders** scope over their subtree.
- **Tactic binders** (`intro`, `obtain`, `have` in tactic mode) scope over the **later siblings** of
  the same `tacticSeq` and their descendants. That is a chain-order scope, not a subtree scope, and
  it is one reason §4.2 chains tactic sequences.
- **Shadowing and hygiene.** Lean idents carry macro scopes. `TODO(M2)`: whether any gold proof's
  round trip depends on a macro-scoped name surviving canonical printing.

Default: **(i)** for the first build, because it is what v5e trains on and the binder table exists.
(ii) is the upgrade, and it needs a binder-node id space in the decoder. `TODO(M1)`: the number of
binder nodes per proof (median, p99) and the share of local leaves whose binder is a tactic-sequence
sibling rather than an ancestor.

### 1.6 Layout and whitespace

`Syntax` without `SourceInfo` carries no layout. The cst2k byte-exact layout guarantee (symbols
`l<n>`, `_`, `g` in `scmd/tok/cst/symbols.py`) is therefore **given up for the proof stream** and
replaced by §2's canonical form. This has a real consequence: the text that is verified is the
canonical print, not the source text. §2 is the gate on whether that is acceptable.

---

## 2. The canonical form and its bijection (gate M2)

**Definitions.**

- `parse : Text → Syntax`: Lean's parser at the declaration's token table.
- `print : Syntax → Text`: the canonical formatter (`PrettyPrinter.ppCategory`, through the
  parenthesizer and the formatter).
- **The canonical form of a gold proof `p`** is `c(p) = print(parse(p))`.

**The property training needs.** On the canonical forms, `parse` and `print` are mutually inverse up
to `SourceInfo`:

    parse(print(parse(p)))  ==_structEq  parse(p)        (round trip)
    rowcheck_kernel(print(parse(p))) = verified           (still a proof)

Both are required. The first is what lets a tree be trained and rendered without loss. The second is
what keeps the corpus's sufficiency guarantee: the proof that is verified at evaluation time is the
one the tree spells. The guide is **≥ 0.99 of gold proofs** on the 1,000 `[S43f]` test targets and
on the 20,000-row train sample. `TODO(M2)`: both rates, per population, and the breakdown of
failures.

**Failure classes to expect.** These are listed so that M2's breakdown has bins before the data
arrives. They are not claims:

- the formatter is not total on some kinds (custom syntax without a formatter, `choice` nodes);
- the parenthesizer inserts or drops parentheses, so the tree changes;
- scoped notation, or an `open … in` prefix, means the text re-parses differently outside the scope
  the print assumed. S2's `prefix_source` (`set_option … in`) has the same shape;
- macro-scoped identifiers print as names that do not resolve back;
- the print re-parses equal but elaborates differently. This is the second conjunct, and the one
  only rowcheck sees.

**If M2 < 0.99.** Either restrict the tree corpus to the bijective subset, which has a coverage cost
that must be reported against the full population, or keep a flat-span escape (§1.3 (c)) for
non-bijective subtrees. Either way `corpus_id` moves and the gold oracle is re-run on the canonical
prints.

---

## 3. Proof status: the goal at each hole

**What it is.**

- At an **expandable tactic hole**: the list of goals the next tactic faces (`TacticInfo.goalsBefore`),
  each a hypothesis context plus a target.
- At a **term hole**: the expected type, which `?_` reports as the goal of a new metavariable.
- After a tactic: `goalsAfter`, which is the next sibling's `goalsBefore`. That redundancy is a
  check, and it is not stored twice.

**Where it comes from.**

- **At training time**: from the gold proof's info tree, through the new `rowcheck --mode syntax`
  (A1, `~/scmd-bench-tree`, branch `exp/proof-syntax`, built on `checkText` at
  `~/scmd-bench-probe/lean/scmd-oracle/ScmdOracle/RowCheck.lean:133`). Nothing on the Lean side
  dumps per-tactic goals today: rowcheck returns status, refs and tactics, and accepts `sorry`
  silently.
- **At sampling time**: from Lean, through §5's loop. This **train/test asymmetry is the central
  risk of the status channel**. A partial proof that has drifted from gold has goals no training row
  ever showed. `TODO(M4)`: the agreement between a hole's goal under a random cut and M3's gold goal
  at the same node. This is an upper bound on how in-distribution the channel is at sampling time.

**Encoding.** A goal is rendered **through the v5e type view**, so that the decoder reads it in the
same vocabulary as the target and the slots:

- the L0 print where faithful, else the kernel s-expression (view design §2);
- constants become index tokens `η_π(c)` or core tokens, with the same injection π as the example's
  target and slots, so a constant in a goal is the **same id** as that constant in the BASE slot the
  pointer head would select;
- locals become their canonical rows, the same rows the proof's local leaves use.

**Attachment.** The candidates for wiring a goal into the decoder are a per-hole memory entry
(cross-attention over each open hole's goal tokens, beside the slot memory) and a goal prefix
spliced into the hole's own positions. The spec does not choose before M3's size distribution:

- `TODO(M3)`: goal size in cst2k tokens (median, p90, p99), hypotheses per goal, goals per hole;
- `TODO(M3)`: coverage, meaning the share of tactic nodes with a goal extracted. The guide is
  ≥ 0.99;
- `TODO(M3)`: **term-mode proofs**, which have no `TacticInfo`. The share of gold proofs that are
  pure terms, and whether expected types are extractable at their internal holes.

**A budget that already binds.** `[S43f]`'s gold proofs are short: the solved set's median is
**4 words** and the never-solved set's median is **15 words** (`doc/s43f-cases-2026-10-11.html`,
"Gold proof length"). A goal can easily be longer than the proof step it conditions. Whether the
status channel fits beside `Ly = 512` and the slot memory is `TODO(M3)` arithmetic, not an
assumption.

---

## 4. Masking, the forward and reverse process, and what stays "diffusion"

### 4.1 State space

A state is a tree whose nodes are either **revealed** (constructor or leaf chosen) or **masked**.
The proposal's mask semantics are that a mask hides **a node and everything below it**. So the
revealed set is always an **ancestor-closed** subtree containing the root (an order ideal of the
parent relation). The masked region is a set of **frontier holes**, each a masked node whose parent
is revealed, and below a frontier hole nothing exists yet.

**This is the structural fact that decides most of §6.** A masked subtree has no positions until its
root constructor is chosen, because the number and kinds of its children are what that constructor
says. A flat MDLM can predict position 300 before position 3. A tree decoder can predict only
frontier nodes. Generation is therefore **top-down expansion**: the number of sequential steps is at
least the depth of the tree, and parallelism is available only across the frontier, which is the
tree's width.

- `TODO(M1)`: depth distribution (median, p99) and frontier-width distribution under §4.2's order.
  These give the minimum step count and the maximum parallelism.
- Compare: v5e's sampler runs 32 steps over `Ly = 512` and, for short proofs, commits nearly
  everything in about one step (`scmd/model/sample.py:470-490`, `_quota`; the plan's exploration).

### 4.2 The partial order

The reveal order must respect this partial order `≺`:

1. **parent ≺ child.** This is forced by §4.1.
2. **Term arguments are mutually unordered.** The arguments of an application, the components of an
   anonymous constructor `⟨a, b⟩`, and the entries of a `simp [..]` list are revealed in parallel.
   Their dependence runs through the parent's type, not through each other. (Dependent arguments
   such as `@f α x` are a soft exception. The spec keeps them parallel and lets elaboration catch a
   mismatch.)
3. **Tactic sequences are chained: `t_i ≺ t_{i+1}`.** The goal `t_{i+1}` faces is `t_i`'s
   `goalsAfter`, and tactic binders scope forward (§1.5). With the status channel (§3) the chain is
   what makes goals available at all.
4. **Focus blocks are unordered.** `·` bullets and `case` alternatives after a goal split are
   siblings that each own one goal, so they are parallel.

Whether rule 3 should be strict is a choice, and M0 informs it. A relaxed variant fixes the sequence
length first (§1.3 (b)) and lets later tactics be revealed before earlier ones without goals.
`TODO(M0)`: if sequential commitment (`max_take_per_step = 1`) already removes most syntax errors
on the flat stream, a strict chain costs nothing that ordering has not already been shown to buy.

### 4.3 Forward process

Draw a **random linear extension** σ of `≺` over the gold tree's `n` nodes. Draw `t ~ U(0, 1]`.
Reveal the first `⌊(1 − t)·n⌋` nodes of σ, and mask the rest. The revealed set is an order ideal of
`≺` by construction, so it is always a legal state of §4.1. Two alternatives are recorded and not
chosen:

- independent per-node cuts with probability `q(t)`, closed downward. This is simpler, but the
  masking rate then depends on depth and `t` stops being the masked fraction;
- uniform over order ideals of a given size. This is exact but expensive to sample.

### 4.4 Loss and the analogue of `1/t`

v5e trains §6's `1/t`-weighted masked cross-entropy over `[vocab; pointer]`
(`scmd/model/objective.py`, header, `t_weight = "inv_t"`). Its correctness check is the
cancellation identity `E_t E_q[(1/t)·Σ_masked c_i] = Σ_i c_i` (`objective.py:30`). The tree analogue
proposed here:

- **Targets**: only frontier holes have defined targets, namely the constructor or leaf of the gold
  node there. Masked nodes below the frontier contribute nothing. They have no position.
- **Weight**: under §4.3's truncation of a random linear extension, the loss at a state is the sum
  over frontier holes of `−log p(gold node | revealed, goals)`. The weight that makes the expectation
  over (σ, t) an unbiased estimate of an **any-order autoregressive log-likelihood bound** replaces
  `1/t`. `TODO(derivation)`: state the weight exactly (it involves `n` and the frontier size, not
  `1/t`), and add an `[S10]`-style identity test analogous to `objective.py:30` that fails if the
  weight and the forward process disagree.
- **Status as input, not target**: goals are conditioning (§3) and are never scored.
- **The l1-style legality mask is free here**: the constructor set at a hole is restricted by the
  hole's syntactic category (§1.4). This is a mask over a **single** frontier node, and frontier
  nodes are conditionally independent given the revealed tree. So `dang2026automatadiffusion`'s
  objection to per-position masking does not apply in the same form: legality is local by
  construction. §7 quotes the objection.

### 4.5 Reverse process (sampling)

Start from the root hole. At each step, expand a subset of the current frontier holes in parallel:
choose a constructor or leaf for each, which creates that node's children as new frontier holes.
Rank by confidence, as `ConfidenceSampler` does today. Stop when the frontier is empty. Two
properties differ from the flat sampler:

- **No length to choose.** The tree is finished when no hole is open. `<pad>`, `<eos>` and their
  failure modes (R10; GAP-M3-005, "no content after the first `<pad>`") have no counterpart.
- **Every intermediate state renders as Lean text with `?_` at the holes.** This is what makes §5
  possible.

### 4.6 What remains "diffusion"

What stays diffusion-like:

1. training over **random orders** (linear extensions) rather than one fixed order;
2. **parallel commitment** across the frontier;
3. **remasking**: a revealed subtree can be returned to a hole and re-expanded (§5).

What is lost: revealing a deep or late node before its ancestors or predecessors. That is the
specifically non-autoregressive capability of a flat MDLM. §6 states the consequence.

---

## 5. The denoise and Lean feedback loop

**The loop, per draw.**

1. Render the current partial tree as text. Every frontier hole is written `?_`: a term hole as
   `?_`, a tactic hole as `refine ?_` or `exact ?_`, by category. **Never `sorry`**, because
   rowcheck accepts `sorry` silently and a hole has to be visible to the elaborator.
2. Elaborate with `rowcheck --mode syntax` (holes request kind). Read back:
   - (a) the goal at each `?_`, which feeds §3;
   - (b) every non-hole error with its position.
3. **Error localisation.** Map each error position to the smallest node whose `SourceInfo` range
   contains it. This needs the positions §1.1 restores, and the print's positions, not the
   source's. **Remask that node's subtree**, so it becomes a frontier hole again, and down-weight the
   choice that produced it.
4. Expand the frontier (§4.5) conditioned on the new goals. Repeat until the frontier is empty and
   elaboration reports no error, or the step budget is exhausted.

**What "no non-hole error" means.** A partial proof with `?_` holes elaborates with
unsolved-goal diagnostics by design. M4 counts the share of random cuts of gold trees that produce
**only** hole diagnostics. The guide is ≥ 0.95. `TODO(M4)`: that share, and the classification of
the rest. If cutting a correct proof already yields spurious errors, the loop's error signal is
noise on correct prefixes.

**Cost model.** These are placeholders, with every number pending.

    wall_feedback ≈ N_targets × k × S_fb × check_ms / W

- `N_targets = 881`, the floor complement (`/data/scmd/data/s43f_v1/score-headline/per_target.jsonl`,
  `floor = false`);
- `k = 32` draws, since verified pass@32 is the ranking key;
- `S_fb`: Lean calls per draw, at most the number of expansion steps. `TODO(M1)`: depth and frontier
  width bound it;
- `check_ms`: per partial proof, module loaded. `TODO(M4)`: median and p95;
- `W`: Lean workers within the memory cap. `TODO(M4)`: memory per worker. At X-064's own cap of
  ≤ 24 GB on CPUs 16–31, `W ≤ 6`.

Two reference points that are not M4 figures, for scale only: `[S43f]`'s verifier measured
**0.04 s/check on tactics and 0.35 s on gold proofs** (`doc/s43f-report-2026-10-10.md`, §3); a
whole-proof check of a model's automation-heavy proof can take seconds (same paragraph).

**The cheaper fallback, if per-step feedback is unaffordable**: elaborate only the completed tree,
and use step 3's localisation for **one** repair pass. This is C3's loop (§6) at k × (1 + repairs)
Lean calls per target instead of k × S_fb.

**Snapshot reuse.** All of a draw's partial proofs share the theorem's context, and every draw of a
target shares it too. `shen2026snapshotting` names the cost this attacks (§7). M4 measures with the
module already loaded, so it prices tactic execution plus body elaboration. It does not price
import loading.

---

## 6. What C1, C2 and C3 become

**The honest headline: this moves SCMD toward tree-structured autoregression.** §4.1 shows that
top-down expansion forces at least `depth` sequential steps, and §4.2 chains tactic sequences. What
remains of diffusion is listed in §4.6.

- **C1 (selection and arrangement over a presented set).** *Selection* is unchanged: identifier
  holes still rank BASE pointers through the pointer head (§1.4). *Arrangement* moves from
  "positions in a flat block" to "constructors in a tree". C1's argument for diffusion was that
  arrangement over a finite set suits any-order generation. A tree decoder keeps order freedom only
  across the frontier, so **C1 stops being an argument for diffusion over AR** and becomes an
  argument for a structured action space. It is that action space, not the noise process, that §1.4
  credits with making "name as a tactic" unreachable.
- **C2 (repetition tolerance, R_D\* ≈ 513).** C2 rests on masked diffusion's tolerance of repeated
  epochs. A model trained on random linear extensions is an **any-order AR** model over a
  constrained order family. Whether it inherits that tolerance is **unmeasured**, and the spec claims
  nothing. `du2026a3` is the relevant challenge. The note quotes A3 as *"A3 outperforms
  diffusion-based models while maintaining flexible decoding"*, and frames diffusion's single-step
  dependency as one that *"limits modeling depth and often yields lower sample quality and stability
  than autoregressive (AR) models"*. The note also records that A3 is not evaluated in the
  repeated-epoch regime C2 is about.
- **The R4 history binds the reading.** On the matched pair, the AR arm beat SCMD at verified
  pass@1: **0.18125 against 0.10750, McNemar p = 0.0347** at 200 × 4 (`config/gates.toml`,
  retirement block above `[S17]`, pre-registration row 16). SCMD failed to parse at **3.15–3.86×**
  the AR arm's rate (`plan/TO-PLAN.md:455`). R4 was retired as mis-specified on 2026-08-11, but the
  paired evidence still reads against SCMD on that metric. A tree decoder that recovers syntax by
  becoming more autoregressive is **consistent with** that evidence and does not rebut it. Any
  comparison has to include a tree-AR control with a fixed order: the same tree, constructors and
  status channel, decoded in one fixed linear extension. Without it, a gain cannot be credited to
  the diffusion-like parts. `zhong2026parallelism` is a second headwind. Its note's caveat records
  the paper's finding that MDLMs still underperform comparable AR systems, attributed to *"weakened
  inter-token dependencies in parallel probabilistic modeling"*. The note is explicit that this is
  not a from-scratch, set-conditioned study.
- **C3 (localised, verifier-guided repair).** This is **the claim the proposal strengthens most**.
  Today a Lean error position has no principled map to a remask set. Under §5 it maps to a subtree,
  and remasking a subtree is a native state of §4.1. `kapur2024syntaxtrees` is the precedent for
  edit-under-validity with search (§7). Its note's caveats bound the transfer: a small graphics CFG
  and a cheap, differentiable feedback signal, against SCMD's slow binary kernel verdict.
- **Block diffusion is the in-between point.** `arriola2025blockdiffusion` (diffusion within
  blocks, AR across blocks, per the note's verified facts) is the flat analogue of §4.2's chained
  tactic sequences with parallel term arguments. Its note's caveat applies here unchanged: an error
  early in the chain invalidates what is conditioned on it. (The note records these as verified
  facts without a verbatim quote, so this paragraph claims only what the note states.)

---

## 7. Precedents (J.2 / J.3 and the diffusion notes)

Each row cites its key and quotes `references/notes/<key>.md` verbatim. A claim with no quote in the
note is not made.

| key | what it supports here | verbatim, from the note |
|---|---|---|
| `yang2019astactic` | a grammar action space for ITP, so a syntactically impossible tactic is unreachable (§1.4) | "We develop ASTactic, a deep learning-based model that generates tactics as programs in the form of abstract syntax trees (ASTs)." |
| `rabinovich2017asn` | a decoder whose structure follows the output tree; the well-formedness / well-typedness / executability ladder, which here is constructors, §3 goals and §5 verification | "The outputs are represented as abstract syntax trees (ASTs) and constructed by a decoder with a dynamically-determined modular structure paralleling the structure of the output tree." · "do not account for much richer structural constraints on outputs—including well-formedness, well-typedness, and executability." |
| `yin2018tranx` | the grammar as external knowledge that constrains the output space (§1.2) | "using information from the syntax of the target MR to constrain the output space and model the information flow" |
| `yin2017syntacticneural` | ASTs as free supervision from a parser, which is what M2 checks holds for Lean. The note's own caveat is that the "standard parsers" clause is where Lean differs (B3) | "ASTs can be deterministically generated for all well-formed programs using standard parsers provided by the PL" |
| `kogkalidis2024quill` | binder back-edges as pointers to the introducing node (§1.5); structural rather than nominal | "substituting the de Bruijn index with a pointer to the node introducing the referent." · "The baseline Transformer collapses, utterly and completely failing at capturing the task." |
| `bauer2023mlfmf` | mathlib published as syntax trees beside a reference graph; precedent for exporting per-entry trees | "Each data set represents the corresponding library in two ways: as a heterogeneous network, and as a list of s-expressions representing the syntax trees of all the entries in the library." |
| `kapur2024syntaxtrees` | edit-under-validity combined with search (§5, C3) | "iteratively edit[s] [code] while preserving syntactic validity, which makes it easy to combine this neural model with search" |
| `muendler2025constraineddiffusion` | the flat alternative: CFG-constrained diffusion by additive infilling. A tree decoder makes its question trivial, since every state is completable by construction | "reducing constrained decoding to the more general additive infilling problem, which asks whether a partial output can be completed to a valid word in the target language." |
| `dang2026automatadiffusion` | why per-position legality is unsound on a flat canvas (§4.4) | "Because constraints operate globally, masking tokens independently at each position is not enough: locally valid tokens can still combine into invalid sequences." |
| `jin2026epic` | the cost of CFG constraining on a flat diffusion sampler, which the tree pays instead in depth | "Existing methods, however, can be up to four times slower than unconstrained decoding. More importantly, they substantially diminish one of the key advantages of" |
| `zhang2026lookahead` | why prefix parsers do not port to a partially filled canvas | "Existing parsers are generally restricted to processing complete prefixes (i.e., prefixes containing no ungenerated token), which naturally aligns with the" |
| `biagiola2026alignment` | **the warning**: an incomplete constrainer is worse than none. The §1.2 tail policy is an incompleteness choice | "when the constrainer is incomplete, unconstrained decoding significantly outperforms constrained decoding in terms of functional correctness." · "only about 6% of compilation errors in generated TypeScript code are purely syntactic," |
| `park2024grammaraligned` | constraining distorts the sampled distribution, which matters because the ranking key is pass@32 | "distribution, leading to outputs that are grammatical but appear with likelihoods that are not proportional to the ones given by the LLM, and so ultimately are low-quality." |
| `xu2025minimalistproof` | the alternative: shrink the language instead | "its core design comprises only 10 proof operations, each with clear semantic distinctions." |
| `aniva2024pantograph` | before and after goals per tactic as a machine interface (§3) | "it can extract the before- and after-goal states of tactic executions, which are usually not" |
| `shen2026snapshotting` | the cost of re-elaborating a proof state per branch (§5) | "We observe that this overhead arises from a mismatch between the structure of proof search and its execution model: branching is implemented via repeated reconstruction of proof states rather than direct reuse." |
| `willsey2020egg`, `schneider2025slottedegraphs` | out of scope for this spec. They represent **sets of equivalent terms**, not one generated tree. Recorded because a later "denoise into an e-graph" idea would start there | egg: "An e-graph efficiently represents a congruence relation over many expressions." · slotted: "Our slotted e-graph represents terms that differ only by (bound or free) variable names uniquely." |

**Caveat that binds the whole table.** Every grammar-action-space entry is autoregressive. The
dossier's own C3 entry says so (`doc/integration-candidates.md:299-330`, "every entry is
autoregressive"), and whether a transition sequence can be denoised is left open there. This spec's
§4 gives one answer: denoising over linear extensions of a partial order. That answer is a design,
not a result.

---

## 8. Kill criteria

Each criterion is tied to one measurement and its guide value from the plan. All are
**report-only**: they say what the maintainer should read as a stop, not what a gate refuses. "Kill"
means: do not build the tree decoder, and route the problem to the named cheaper path.

| id | measurement | kill if | routes to |
|---|---|---|---|
| **K0** | M0: `none` e100 decode and parse error rates, default sampler vs `max_take_per_step = 1` vs `seq_prefix_frac`, within card | sequential commitment removes **most** of the parse errors and the name-as-tactic errors, with decode errors already at 0 under l1. Then the failure was one-step commitment, not linearisation. `TODO(M0)`: the rates | X-063 l1 plus a sequential schedule; no new representation |
| **K1** | M1: syntax-kind census | more than **~500 kinds** are needed for 99.9% node coverage, or the variadic tail (§1.3) cannot be bounded. `TODO(M1)` | flat cst2k with l1; a sublanguage only if a small kind set covers the solved-target population |
| **K2** | M2: canonical round trip plus re-verification | **< 0.99** of gold proofs both round-trip and still verify. `TODO(M2)` | restrict to the bijective subset only if its coverage loss is reported and accepted; otherwise kill |
| **K3** | M3: goal extraction | coverage **< 0.99**, or goal sizes that cannot sit beside `Ly` and the slot memory. `TODO(M3)` | tree decoder without the status channel (constructors only), or kill if K0 also leans that way |
| **K4** | M4: partial proofs with `?_` | **< 0.95** of gold cuts elaborate with only hole diagnostics, or the cost model of §5 at the measured median `check_ms` exceeds the eval budget. `TODO(M4)`: the share, the latency, memory per worker | completed-tree verification plus one localised repair pass (the C3 fallback in §5); no per-step feedback |
| **K5** | composite | K0 does not fire but M1's depth median is close to the proof's node count. Then the tree is effectively a chain, and §6's "tree-AR" reading is plain AR. `TODO(M1)` | the fixed-order tree-AR control of §6 is the arm; the diffusion parts carry nothing to test |

**What survives every kill.** M3's goal extraction and M4's hole goals are useful to C3's repair loop
(GAP-M7-003's missing payload, per the J.1 index row for `aniva2024pantograph`) even if no tree
decoder is built.

---

## Appendix A. Open TODO markers

| marker | section | needs |
|---|---|---|
| `TODO(M0)` | §4.2, §8 K0 | flat-stream decode/parse rates under sequential commitment |
| `TODO(M1)` | §1.2 | kinds; coverage at 90/99/99.9%; kinds with choice atoms; tail policy |
| `TODO(M1)` | §1.3 | child-count distribution per variadic kind; encoding choice per kind |
| `TODO(M1)` | §1.5 | binder nodes per proof; share of sibling-scoped locals |
| `TODO(M1)` | §4.1, §5, §8 K5 | depth and frontier width, giving the step count and parallelism |
| `TODO(M2)` | §1.5 | macro-scoped names under the canonical print |
| `TODO(M2)` | §2, §8 K2 | round trip and re-verification rates, failure breakdown |
| `TODO(M3)` | §3, §8 K3 | goal coverage; goal size in cst2k tokens; term-mode share; budget beside `Ly` |
| `TODO(M4)` | §3 | hole goal vs gold goal agreement |
| `TODO(M4)` | §5, §8 K4 | hole-only elaboration share; `check_ms`; memory per worker |
| `TODO(derivation)` | §4.4 | the exact any-order weight replacing `1/t`, and its identity test |
