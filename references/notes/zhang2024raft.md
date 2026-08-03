# zhang2024raft — RAFT: Adapting Language Model to Domain Specific RAG

Tianjun Zhang, Shishir G. Patil, Naman Jain, Sheng Shen, Matei Zaharia, Ion Stoica, Joseph E. Gonzalez
(UC Berkeley)
COLM 2024 · arXiv:2403.10131 (v2) · fetched 2026-08-03 · `pdf/2403.10131.pdf`

## Substantiates
- **whitepaper §7.1 — how many distractors to *train* with, and whether the gold must always be
  present.** SCMD manufactures every training instance as `BASE` = gold dependencies + distractors
  padded to `K = 64`, with the sufficiency invariant guaranteeing the gold is always there. This is
  the only entry in the library that ablates both variables — the distractor count at train time and
  the *fraction of training examples containing the gold at all* — against a downstream generation
  metric.
- **R2 (the model learns to reject rather than select) and §9's `K` ablation.** It measures the
  train-time/test-time interaction the second pass's F7 could only note as unmeasured: how a model
  trained at one distractor count behaves when evaluated at another.

## Verified quotes

> "given a question, and a set of retrieved documents, we train the model to ignore those documents
> that don't help in answering the question, which we call, distractor documents." — abstract

> "We differentiate between two types of documents: 'golden' documents … i.e. the documents from
> which the answer to the question can be deduced, and 'distractor' documents … that do not contain
> answer-relevant information." — §3

> "Then, for P fraction of the questions … in the dataset, we retain the golden document … along with
> distractor documents … For (1 − P) fraction of the questions … in the dataset, we include no golden
> document and only include distractor documents" — §3

> "By removing the golden documents in some instances, we are compelling the model to memorize
> answers instead of deriving them from the context." — §3

### The two ablations

> "what proportion (p%) of the training data should include golden documents? Intuitively, one might
> assume that for effective training in reading and extracting information from context (e.g., RAG
> tasks), the golden document should always be included during training (P = 100%). However, our
> findings challenge this assumption: incorporating a portion of the training data without the golden
> document in the context (P = 80%) appears to enhance the model's performance on RAG tasks." — §4.4

> "We find that the optimal proportion varies across datasets, with P% ranging from 40%, 60%, and
> 100%. This indicates that training your LLM without the correct corresponding context at times can
> be beneficial for the downstream task … including a certain percentage of training data without the
> golden documents in the context proves to be advantageous." — §4.4

> "In our training setup, we include four distractor documents alongside the golden document, and at
> test time, we maintain this format by providing the golden document with four distractors." — §4.4

> "our analysis revealed that training solely with golden (highly relevant) documents can
> inadvertently diminish the model's ability to discern and disregard irrelevant information. To
> address this, our algorithm, RAFT , adopts a strategy that integrates golden documents with a mix
> of irrelevant ones." — §5.1

> "The model was trained with varying numbers of distractor documents, but consistently evaluated
> using the top-3 documents obtained from the retriever … Our findings, detailed in Fig. 6, reveal
> that finetuning with only the golden document frequently results in inferior performance compared
> to configurations that include a greater number of distractor documents." — §5.1

## Caveats
- **Supervised fine-tuning of an instruction-tuned LLaMA2-7B**, with chain-of-thought answers and
  verbatim source citation. Not from-scratch pre-training, not a small model, not a masked objective,
  and the "citing sources" mechanism is a prompting artefact SCMD has no analogue for.
- `k = 5` documents at train time (1 gold + 4 distractors) and top-3 at test. **SCMD is at `K = 64`,
  an order of magnitude beyond anything measured here**, and the paper's own top-k sweep only reaches
  10. The direction transfers; the numbers do not.
- The optimal `P%` is **dataset-dependent and ranges over 40/60/100** — a spread that covers the whole
  space, so the only robust claim is "not always 100", not any particular value.
- Accuracy on open-domain QA (NQ, TriviaQA, HotpotQA) and API benchmarks; no verified-execution
  metric.

## What it settles for SCMD

1. **It supplies the missing half of F7's `K` question — the *train-time* half — and the answer is
   directionally favourable.** The literature the second pass found measures quality against the
   number of items at *inference*, with the model untrained for it (`ratner2023pcw`,
   `hsia2025ragged`, `jin2025longcontextrag`). This paper trains at a distractor count and evaluates
   across counts, and finds that **training with more distractors is better than training with
   none**, and that the trained model degrades less as the test-time count grows. SCMD trains at
   `K = 64` with distractors from step 1 and evaluates at `K = 64` — the matched condition, which is
   the best case in this paper's own grid.
2. **It raises a §7.1 question SCMD's sufficiency invariant has quietly foreclosed, and the
   foreclosure now has a cost attached.** `P = 100%`: every SCMD training instance contains the gold
   premises, by construction — the sufficiency guarantee is the project's central claim (C1). This
   paper measures that `P = 100` is *not* optimal in its setting, because a model that has never seen
   an insufficient context learns to trust the context unconditionally. **SCMD cannot adopt
   `P < 100` without breaking C1** — an instance whose `BASE` is insufficient has no correct answer
   in the pointer vocabulary, and pretraining assumes a unique preferred solution (the same argument
   that made `paraphrase` a one-slot-one-answer tier). So the honest reading is: *this is a known,
   deliberate divergence from the RAG-finetuning best practice, forced by C1, and §7.1 should record
   it as such rather than leave it unstated.* The place it could be revisited is the Lean-reward
   finetuning step, where "no proof exists from this `BASE`" is a legitimate label.
3. **It names the failure mode the withdrawn `near-miss` tier was already withdrawn for, from the
   other side.** RAFT's whole point is teaching a model to *disregard* irrelevant context. SCMD's
   `near-miss` tier was withdrawn (2026-08-01) because a false distractor trains "reject the one that
   looks wrong", a shortcut deployment never offers. RAFT confirms that training-to-reject is a real,
   learnable, and *useful* capability — which is precisely why it must be trained on the distribution
   deployment presents (true-but-irrelevant premises), and precisely why the mutation tier was the
   wrong instrument. **The withdrawal decision reads better with this citation, not worse.**
