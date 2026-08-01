# mikula2024magnushammer — Magnushammer: A Transformer-Based Approach to Premise Selection

Maciej Mikuła, Szymon Tworkowski, Szymon Antoniak, Bartosz Piotrowski, Albert Qiaochu Jiang, Jin Peng Zhou, Christian Szegedy, Łukasz Kuciński, Piotr Miłoś, Yuhuai Wu · ICLR 2024
arXiv:2303.04488 · fetched 2026-08-01 · `pdf/2303.04488.pdf`

## Substantiates
- **whitepaper §7.1 — the `retrieval-hard` tier, and `DISCREPANCIES.md` risk (e).** §7.1 already
  cautions that BM25 over Lean statements *"may be **easier** than intended rather than harder"* and
  says "If the tier proves weak, add a dense-retrieval tier". Risk (e) says the same. This is the
  reference implementation of that dense tier: contrastive transformer retrieval over premises, with
  a two-stage SELECT→RERANK design.
- **§9 — calibration.** A second external premise-selection bar beside `zhu2025premise`'s 43.0%,
  measured on Isabelle rather than Lean.

## Verified quotes
> "this work demonstrates that contrastive training with the transformer architecture" — abstract

can achieve high-quality retrieval without hand-engineered features.

> "On the PISA and miniF2F benchmarks Magnushammer achieves 59.5% (against
> 38.3%) and 34.0% (against 20.9%) success rates, respectively. By combining Magnushammer with a
> language-model-based automated theorem prover, we further
> improve the state-of-the-art proof success rate from 57.0% to 71.0% on the PISA" — abstract

> "Magnushammer can prove 59.5% of the theorems on the PISA benchmark (Jiang et al., 2021),
> a substantial improvement over Sledgehammer's 38.3%." — §1

The two-stage architecture, which is the part §7.1 would reuse:

> "from tens of thousands (the database contains 433K premises in total and typically 30K–50K are" — §1

relevant candidates, cut by **SELECT** (§3) to a shortlist and then re-ordered by **RERANK** (§3)
with proof-state-aware scores.

> "It consists of 4.4M premise selection examples and 433K unique premises." — §1

**Scale comparison, for §7.1.** Magnushammer's universe is 433K Isabelle premises; SCMD's is 110,181
cited premises over a 186,442-name environment **[m]**, and its `bm25_top` is computed over 100,853
premises that carry a type. Same order of magnitude, so the SELECT→RERANK shape is affordable here.

## Caveats
- **Isabelle, not Lean.** Sledgehammer and PISA, not `zhu2025premise`'s Lean hammer, so the 59.5% and
  the 38.3% baseline do not transfer to §9's 43.0% line. Two different libraries, two different
  automation backends. Use it for the *method*, not the number.
- **It would make the `retrieval-hard` tier harder, which is the point and also the risk.** §7.1's
  tier exists to produce distractors that *look* applicable. A dense retriever produces better ones —
  and R2 is *"distractors trivially separable"*, whose detection is "near-100% premise precision with
  low pass@1". Strengthening the tier moves the experiment toward R2's opposite failure, where
  distractors are so good that pass@1 collapses for reasons unrelated to synthesis. S7's
  `discriminability_gap` is the instrument that would show it, and it is report-only by design.
- **Adopting it costs a trained model SCMD does not have and cannot cheaply get.** Contrastive
  training needs a GPU pass over the premise universe and a checkpoint to serve, which is outside
  M2's contract ("must not spawn Lean or import torch modules") and outside S7's scope. This is a
  documented option for later, not a change to S7. `xin2025realprover`'s LeanSearch-PS is the Lean
  analogue and is already cited at §7.1 for the same purpose.
