# zhang2024tacticrules — Learning Rules Explaining Interactive Theorem Proving Tactic Prediction

Liao Zhang (University of Innsbruck), David M. Cerna (Czech Academy of Sciences), Cezary Kaliszyk
(University of Innsbruck; Czech Technical University in Prague)
2024 · arXiv:2411.01188 · fetched 2026-08-17 · `pdf/2411.01188.pdf`

## Substantiates

- **The entry that prices the *structural feature* half of lane C honestly, from inside the ITP
  community.** Its features are propositionalisations computed from the **structure of the proof
  state's AST** — for example, that a path exists between two nodes of the tree — and it says
  plainly that for complex and precise features **pre-computation is prohibitively expensive**. That
  is the cost line every candidate in lane C's C3 and round 1's C2/C3 inherits, stated by people who
  built it.
- **Its use of the learned rules is the pattern the dossier should highlight: filtering, not
  replacing.** The rules are applied to *filter the output of an existing tactic-selection approach*,
  and the gain is reported over the non-filtering baseline. That is `goertzel2021parental`'s
  cheap-code/expensive-code cascade (Tier I) in a second setting, and it is the shape SCMD's
  structural signal is most likely to be worth something in — as a screen over BM25's draw, which is
  where `scmd/data/distractors.py` actually consumes a ranking.
- **It is also the interpretability corner**, which matters for a project whose reports must be
  auditable: a learned rule can be read and named, where a depth-*k* embedding cannot.

## Verified quotes

The contributions, abstract:

> "this enriched feature space to learn rules explaining when a tactic is applicable to a given proof state, (iv) We use the learned rules to filter the output of an existing tactic selection approach and empirically show improvement over the non-filtering approaches." — abstract

**The features, and their cost**, §1:

> "propositionalisation of features, calculated based on the structure of the abstract syntax tree (AST) of a proof state" — §1

> "e.g., there is a path between nodes X and Y in tree T. For complex and precise features, pre-computation is prohibitively expensive." — §1

The framing against statistical predictors, §1:

> "Moreover, logical inference is significantly influenced by the small error margins present in the statistical inferencing mechanisms of LLMs and similar models." — §1

## Caveats

- **Scale and setting: HOL4-family tactic prediction, 2024, inductive logic programming over
  hand-designed structural features.** No neural encoder, no generation, and the improvement is
  reported over a specific tactic-selection baseline rather than as an absolute rate.
- **"Prohibitively expensive" is about *their* feature family and *their* pre-computation**, not a
  general bound. SCMD's own structural extraction is measured at **1,285.8 premises/s with no
  elaboration** (`signature_keys.json`), so the cost claim does not transfer directly — but the
  warning does: features that need path queries over a full AST are a different cost class from
  reading `mkPath`'s flattened key array.
- **Tactic applicability is not premise selection.** The lane's two halves stay separate: this is
  about which tactic fits a state, not which premise fits a hole.
- **Archived for the filtering pattern and the cost line**, not for its results.
