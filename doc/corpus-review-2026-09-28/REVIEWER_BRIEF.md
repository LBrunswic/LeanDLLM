# Hand-review brief — corpus_v5c, 200 rows, 10 reviewers

You are one of ten reviewers hand-checking a stratified random sample of 200 rows of corpus_v5c.
The sample is seed 20260928, drawn per atlas role: mathlib 60 · solution_helper 60 · solution 30 ·
theorem_shim 25 · definition_support 25. Your batch has 19–21 rows. Read `CONTEXT.md` first.

## Your material
For each row index `i` in your batch file, read `/data/scmd/scratch/v5c-review/dossiers/row_<i>.md`.
The same data is in `row_<i>.json`. A dossier has five parts:
1. the TARGET the model reads;
2. the PROOF it must write. In both, `⟦Pj⟧` is a pointer to BASE slot j;
3. the same two streams with the hidden premise names filled in (`⟦Pj=Name⟧`), for your checking
   only;
4. every gold slot: its hidden premise name, what points at it, the slot text as shown (the model
   sees `<random name> <slot text>`), and the premise's own source record — or its bank type — that
   the build rendered it from;
5. the row's original source: `stmt_source`, `proof_source` and `pp_type`.

You may also:
- open the original `.lean` file (its path is in the dossier);
- grep the workspace `/data/scmd/lean/library-v4.33.1/flt`, with mathlib under
  `.lake/packages/mathlib`;
- run small Python lookups (see CONTEXT.md).

Do not run Lean. The dossier builder could itself be wrong, and it is at
`/data/scmd/scratch/v5c-review/build_dossiers.py`. If you see a deps/slot misalignment or a
decoding artefact, say so with evidence.

## What to do
Review each row BY HAND, as a Lean-literate mathematician would: read the source, read what the model
is shown, and judge. Answer every check below with a status of `ok`, `defect`, `n/a` or `unsure`.
Every defect needs a verbatim evidence quote. A claim without a quote is not a finding. Where you are
unsure, say so and why; do not guess.

- **C1 target_fidelity.** The target is exactly the declaration's statement (binders and `: type`)
  and nothing else. Record whether it begins with its own name, which every row is believed to do
  (Article 1's "target names itself"). Flag:
  - a kept keyword or written name (GAP-M2-033);
  - proof text or `:= …` (GAP-M2-032);
  - attributes, truncation, or anything else spurious.
- **C2 proof_fidelity.** The decoded proof equals `proof_source` up to pointer substitution: same
  tactics, same layout. Flag missing, extra or garbled text, layout damage and truncation.
- **C3 pointer_truth.** Every `⟦Pj⟧` sits exactly where the source writes an identifier that denotes
  `deps[j]`. Check the annotated view against the source. Flag:
  - a wrong constant;
  - a pointer placed over a local, binder, case label or field name;
  - a pointer that swallowed part of an identifier or dropped a suffix;
  - a mis-split dotted name;
  - a constant that IS in BASE but was left spelled out instead of pointed.
- **C4 spelled_constants.** Which library constants still reach the model SPELLED OUT in the target
  or proof? List them. Separate true constants from tactic names, local variables, binder names, case
  labels and notation. Field notation on a local (`v.ord`, `h.symm`) elaborates to a constant
  (`Foo.ord`, `Eq.symm`): list those too, marked as field notation, because Article 1 counts them.
- **C5 base_sufficiency.** Given BASE, tactic syntax and the declared ambient `inferInstance`, is
  everything the proof needs available? Flag:
  - a constant the proof needs that is neither pointed nor in BASE, so the model would have to recall
    it;
  - BASE entries that are clearly unused. Slots pointed at by neither target nor proof are listed in
    the dossier header.
- **C6 slot_fidelity.** Each slot text should be a faithful, well-formed rendering of its premise's
  statement. Flag:
  - truncation at Lp;
  - the wrong declaration rendered (a name carried by several records);
  - a leftover keyword or written name;
  - a slot that carries a proof or a definition BODY (`:= …`, `by …`, `where` fields);
  - comment or docstring text;
  - unreadable pretty-printer artefacts.

  Also count the constants spelled by name inside slot texts, since Article 1 covers a slot's own
  type. For rows with more than 30 slots, check at least 15 slots, and all slots the proof points at
  first. Say how many you checked.
- **C7 concept_presentation.** This is the maintainer's reason (3). For the mathematical CONCEPTS the
  statement and proof rely on (definitions, structures and classes, not lemmas), does the model get
  their internal structure (a definition body, fields), or only a name or bare type signature such as
  `(basis : Basis) : Type` or `(p : M) : Prop`? Give counts and examples.
- **C8 comments.** Any comment or docstring text in the target, the proof or any slot (Article 13).
  Quote it.
- **C9 example_value.** Is this a sensible example for "select premises from BASE and write the
  proof"? Say in one line what the model would learn from it. Flag:
  - degenerate rows: trivial `rfl`, `simp` or `exact ⟦P0⟧` with nothing to select;
  - generated boilerplate;
  - name leakage, where the target's own name or the P2M problem name gives the proof away;
  - a statement that restates a premise it cites;
  - instance boilerplate.
- **C10 other.** Anything else that is wrong or surprising: splits, duplicates, the wrong
  environment's record, provenance. Report non-canonical locals (Article 4, deferred) only when
  egregious.

Then give an overall verdict (`good`, `usable_with_defects` or `unusable`), a severity (`none`,
`minor`, `major` or `blocker`) and the single most important defect.

## Defect codes (use these so 200 reviews aggregate)
T-SELFNAME · T-KEYWORD · T-PROOFTEXT · T-COMMENT · T-TRUNC · T-OTHER ·
P-MISMATCH · P-TRUNC · P-COMMENT ·
PTR-WRONG · PTR-ON-LOCAL · PTR-SPLIT · PTR-MISSED (in BASE but spelled) ·
SPELL-CONST (spelled, outside BASE) · SPELL-FIELD (field notation on a local) ·
BASE-MISSING · BASE-UNUSED ·
SLOT-TRUNC · SLOT-BODY · SLOT-PROOF · SLOT-COMMENT · SLOT-WRONGDECL · SLOT-SPELLED · SLOT-ARTEFACT ·
CONCEPT-BY-NAME ·
VAL-DEGENERATE · VAL-BOILERPLATE · VAL-LEAK · VAL-RESTATES ·
DOSSIER-ERROR · OTHER

## Output
Append one JSON object per row, one per line, to
`/data/scmd/scratch/v5c-review/results/batch_NN.jsonl`. Append right after each row, with a small
Python snippet or `cat >> … <<'EOF'`, so partial work survives. Keys:

```json
{"row": 0, "decl": "", "role": "", "verdict": "good|usable_with_defects|unusable",
 "severity": "none|minor|major|blocker", "top_defect": "CODE: text",
 "defects": [{"code": "", "stream": "target|proof|slot j|base", "evidence": "verbatim quote", "note": ""}],
 "checks": {"C1": {"status": "ok|defect|n/a|unsure", "note": ""}, "C2": {}, "C3": {}, "C4": {}, "C5": {},
            "C6": {"status": "", "note": "", "slots_checked": 0, "slot_spelled_constants": 0},
            "C7": {}, "C8": {}, "C9": {}, "C10": {}},
 "target_begins_with_own_name": true,
 "spelled_constants": [{"token": "", "constant": "", "stream": "", "kind": "plain|field"}],
 "pointer_errors": [{"j": 0, "evidence": "", "what": ""}],
 "concepts": {"n_concepts": 0, "n_by_name_only": 0, "examples": [""]},
 "what_it_teaches": "one line", "summary": "one sentence"}
```

When you are done, reply with:
- **(a)** the counts of verdicts, and of `defect` statuses per check, over your rows;
- **(b)** the three to five most important patterns you saw, each with two row ids as evidence;
- **(c)** anything the dossiers got wrong.
