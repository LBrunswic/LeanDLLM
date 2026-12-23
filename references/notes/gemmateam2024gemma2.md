# gemmateam2024gemma2 — Gemma 2: Improving Open Language Models at a Practical Size

Gemma Team (Google DeepMind) · arXiv preprint, 2024 · arXiv:2408.00118 · fetched 2026-12-23 ·
`pdf/2408.00118.pdf`

## Substantiates
- **`doc/tokens-per-parameter-literature-2026-12.md`, Practice** — per-size token budgets
  (2T / 8T / 13T for 2B / 9B / 27B), and the explicit statement that the small models are trained
  **more than 50× past the Chinchilla-optimal token count**, via distillation, "to simulate training
  beyond the number of available tokens" — the over-trained band stated as a design goal.

## Verified quotes

> "We train Gemma 2 27B on 13 trillion tokens of primarily-English data, the 9B model on 8 trillion
> tokens, and the 2B on 2 trillion tokens." — §3.1 (Training Data)

> "we instead train for large quantities of tokens with distillation in order to simulate training
> beyond the number of available tokens." — §1

> "we use a large language model as a teacher to train small models, namely 2B and 9B models, on a
> quantity of tokens that is more than 50× the compute-optimal quantity predicted by the theory" — §1

> "Note that 500B is 10× more than the computeoptimal number of tokens for a 2B model." — §5
> (Ablations, Table 6)

> "the latest small models require up to 15T tokens to improve the state of the art by less than 1-2%" — §1

Parameter counts, transcribed from Table 2 (embedding / non-embedding): 2B 590,118,912 /
2,024,517,888; 9B 917,962,752 / 8,324,201,984; 27B 1,180,237,824 / 26,047,480,320.
Derived ratios **[d]** on total parameters: 2B (2.61B total) → ~770 tokens/param; 9B (9.24B) →
~870; 27B (27.2B) → ~480. On non-embedding parameters: ~990 / ~960 / ~500.

## Caveats
- The 2B and 9B are trained on a **distillation** objective (teacher distribution per token), not
  next-token prediction on one-hot targets; their ratios are not ratios for plain pretraining. The
  27B is trained from scratch.
- The report's "10× compute-optimal for 500B tokens at 2B" implies its own reference point of
  ~25 tokens/param; it does not state which Chinchilla approach it used.
- Unique vs presented tokens is not reported.
- Scale: 2B–27B, decoder-only AR, primarily English web/code/science.
