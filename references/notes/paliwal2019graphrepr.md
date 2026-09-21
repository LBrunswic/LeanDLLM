# paliwal2019graphrepr — Graph Representations for Higher-Order Logic and Theorem Proving

Aditya Paliwal, Sarah Loos, Markus Rabe, Kshitij Bansal, Christian Szegedy (Google Research)
AAAI 2020 · arXiv:1905.10006 · fetched 2026-08-17 · `pdf/1905.10006.pdf`

## Substantiates

- **The only controlled ablation in this tier over *representation choice alone*, and the entry that
  bounds two of the review's candidates at once.** Everything else in lanes I.1 and I.2 proposes a
  representation and reports that it works. This paper holds the architecture fixed, varies the
  graph, and measures proofs closed — which is why it is the citation for "minor changes in graph
  representations can have significant effects", and the only place the review can get an effect
  size for **subexpression sharing** (menu candidate **C5**).
- **Subexpression sharing is worth 4.3 points over an AST at 12 hops** (49.95% vs 45.67%), and it is
  the best representation in the table at every hop count from 4 upward. That is the measured
  version of `blaauwbroek2024lgarsurvey`'s remark that term graphs "allow the abstraction of the
  global term structure and better sharing". SCMD's `DiscrTree` key path is a *linearisation*, which
  by construction cannot share: an identical subterm appearing twice contributes its keys twice and
  the model is never told they are the same object.
- **And it is the counterweight the review must carry: variable blinding COSTS 12.6 points.**
  Replacing every variable name with a single symbol — Lean's `star`, and half of SCMD's
  anonymisation instinct — takes subexpression sharing from 49.95% to 37.36%. The paper's own
  reading is that human-chosen variable names carry signal that survives semantic equivalence. This
  is in tension with `jakubuv2020enigmaanon`, and the two are reconciled in
  `references/DISCREPANCIES.md` **I-1**: they anonymise different node classes.
- **Leaf sharing is a *trap*, and the trap is instructive.** It compresses the representation by
  about 40% and drops proofs closed to below the zero-hop baseline at every hop count. A compression
  that looks structurally sensible can be strictly worse than doing nothing, which is exactly the
  risk profile of a depth-truncated key path.

## Verified quotes

The headline methodological claim, §1:

> "We present and compare several graph representations for higher-order logic (Section 3) and suggest a simple, message-passing, GNN architecture (Section 4.1). We" — §1

> "demonstrate that minor changes in graph representations can have significant effects on the performance of message passing GNNs." — §1

Why sharing should help, §2:

> "the graph representation allows subexpression sharing, these embeddings can draw on context from multiple occurrences. Our experimental results clearly demonstrate the importance of subexpression sharing." — §2

The three transformations that are ablated, §3:

> "We share equal leaves of the AST (leaf sharing)." — §3

> "We replace all variable names by x (variable blinding)." — §3

What variable blinding does and does not change, §3:

> "This transformation is applied only after the graph is constructed and does not modify the graph structure. Hence, different variables still have different graph nodes and are thus distinguishable - just their names are the same." — §3

**The result, §5.2** — the sentence the review must not omit:

> "Variable blinding, which initializes every token representing a variable name to the same (trained) embedding, allows us to evaluate the importance of human-assigned variable names. Even though constant values are not altered and" — §5.2

> "the expressions remain semantically equivalent after variable blinding, removing variable names causes a significant drop in performance. This suggests that human-chosen variable names are important and should not be discarded, even when the resulting formula is semantically equivalent." — §5.2

And the leaf-sharing trap, §5.2:

> "While leaf sharing had the effect of compressing the tree representations by approximately 40%, this representation also incurred a large drop in performance. Most notably, leaf" — §5.2

> "sharing models which used message passing were well below the 0-hop baseline in all cases. This result demonstrates the huge impact the representation has on the GNN performance." — §5.2

The numbers quoted above are Table 2, "Percentage of proofs closed on the validation set", 12-hop
column: AST 45.67%, leaf sharing 30.51%, leaf sharing + variable blinding 31.00%, subexpression
sharing **49.95%**, subexpression sharing + variable blinding **37.36%**.

## Caveats

- **Scale and setting: HOList / HOL Light, 41 tactics, a message-passing GNN guiding a real prover,
  2019–2020.** The metric is proofs closed on a validation set, which is closer to SCMD's verified
  pass@k than to its mean-rank, but the prover, the logic and the search are all different.
- **The variable-blinding result is about *human-assigned* names in HOL Light.** SCMD's slot names
  are randomised *by design*, so the signal this paper says is being destroyed does not exist in
  SCMD's inputs to begin with. The correct reading is not "SCMD is losing 12.6 points" — it is that
  SCMD **pre-paid** this cost as part of the 2026-08-01 randomisation decision, and that anything
  which recovers name-like signal (typeclass structure, the telescope, the head symbol census where
  `Eq/3` is 40%) is worth more here than it would be in a named setting.
- **The two proxy metrics used for checkpoint selection are not the reported metric**, and the paper
  says the expensive evaluation is run only on the best checkpoint by proxy. Ablation comparisons
  therefore inherit whatever bias the proxy has.
- **Random edges *improve* over the plain graph in some columns**, which the paper notes without a
  full explanation. Treat single-column differences in Table 2 as noise unless they are monotone
  across hop counts; the two effects quoted above (sharing up, blinding down) are the ones that are.
