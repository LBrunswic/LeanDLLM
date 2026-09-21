# wang2025muontail — Muon Outperforms Adam in Tail-End Associative Memory Learning

Shuche Wang, Fengzhuo Zhang, Jiaxiang Li, Cunxiao Du, Chao Du, Tianyu Pang, Zhuoran Yang, Mingyi Hong,
Vincent Y. F. Tan (National University of Singapore · University of Minnesota · Sea AI Lab · Yale)
arXiv preprint · arXiv:2509.26030 (v2, Oct 2025) · fetched 2026-09-16 · `pdf/2509.26030.pdf`

*(Added 2026-09-16 with Tier K. Distinct from `liu2025muon`, which is the scaling/recipe paper
SCMD's `match_rms_adamw` hybrid follows; this one is the mechanism paper for why Muon helps rare
classes.)*

## Substantiates
- **P17's Muon admission rule** — "Muon on low GSNR / collapsing pointer share" (`muon_hybrid`,
  `scmd/train/optim.py`). The paper's claim is that Muon's orthogonalised update learns
  **tail classes** better than Adam on heavy-tailed data, and that the benefit concentrates in the
  associative-memory matrices (attention V/O and FFN) — the 2-D layer-stack weights the hybrid
  selects, not the embeddings or head it leaves on AdamW.
- **A number for the size of the effect on the rarest group**: first-token accuracy 0.976 ± 0.006
  (Muon) vs 0.264 ± 0.048 (Adam) on tail group 15 at 10,000 steps (App. Table 5, non-gated FFN).

## Verified quotes

> "on heavy-tailed data, it optimizes tail classes more effectively than Adam." — Abstract

> "By ablating the transformer components optimized by Muon, we reveal that the associative memory
> parameters of LLMs, namely the Value and Output (VO) attention weights and Feed-Forward Networks
> (FFNs), are the primary contributors to Muon's superiority." — Abstract

> "Our key finding, however, is that Muon substantially outperforms Adam on low-frequency (tail)
> data, achieving faster and more uniform convergence across all frequencies." — §4.3

> "Applying Muon to VO+FFN (with QK on Adam) yields strong gains on rare classes and markedly reduces
> the head–tail gap, whereas applying Muon only to QK (with VO+FFN on Adam) yields only limited
> improvement." — §4.3

## Scale validated at
A **160M NanoGPT** on a synthetic biography QA set (>200,000 individuals, frequencies drawn from a
power law), first-token accuracy; spectral measurements on LLM weights; theory on a one-layer linear
associative memory. Single-pass, AR, decoder-only.

## Relevance to SCMD P17
- The closest published analogue to SCMD's pointer class being rare, but the "classes" here are
  *facts* (individuals) rather than *output symbols*. SCMD's rare class is an output head
  (pointer logits) competing with a dominant output symbol (`<pad>`); the transfer is by mechanism,
  and the hybrid keeps `ptr.*` on AdamW, so the paper's VO/FFN localisation is what makes it
  applicable at all.
- No repeated-data study: SCMD's ~100 epochs are outside everything here, and `doc/p16-literature.md`
  §4 records that no Muon study under repetition was found.

Quotes re-derive with: `pdftotext -q references/pdf/2509.26030.pdf - | grep -n '<phrase>'`.
