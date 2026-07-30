# xin2025realprover — REAL-Prover: Retrieval Augmented Lean Prover for Mathematical Reasoning

Ziju Shen, Naohao Huang, Fanyi Yang, Yutong Wang, Guoxiong Gao, Tianyi Xu, Jiedong Jiang, Wanyi He,
Pu Yang, Mengzhou Sun, Haocheng Ju, Peihao Wu, Bryan Dai, Bin Dong
arXiv:2505.20613 · CSIAM Trans. Appl. Math. · fetched 2026-07-29 · `pdf/2505.20613.pdf`

## Substantiates
- **whitepaper §1.1** — named as prior art in "the premise-conditioned framing exists only in
  autoregressive/retrieval form (ReProver, REAL-Prover, LeanHammer)". The whitepaper gives no arXiv
  ID for it; this is it.

## Verified facts
- Stepwise Lean 4 prover: fine-tuned LLM (REAL-Prover-v1) + **LeanSearch-PS** semantic
  premise-selection engine + Jixia-interactive Lean environment.
- **23.7% Pass@64 on ProofNet** with supervised fine-tuning only.
- Retrieval ablation: ProofNet **23.7% with vs 22.6% without**; FATE-M **56.7% vs 44.7%**.

## Caveats
- The retrieval gain on ProofNet is **+1.1 points** — small. The large gain (+12) is on FATE-M, the
  authors' own college/graduate-level set. This is relevant to SCMD's thesis: it is evidence that
  premise conditioning helps *most* where the premise set is unfamiliar, and only marginally on
  standard benchmarks.
- Retrieval here is **selection to condition an AR generator**, exactly the incumbent framing SCMD
  differentiates from. It does not assume sufficiency.
