# wang2023legoprover — LEGO-Prover: Neural Theorem Proving with Growing Libraries

Haiming Wang, Huajian Xin, et al. ICLR 2024. arXiv:2310.00656. Archived: `pdf/2310.00656.pdf`
(title page verified 2026-08-02).

**Substantiates:** §7.1's substrate fork (GAP-M2-008) — the only precedent found (survey
2026-08-02) for *reifying* conditioning premises into the artifact the checker verifies, and it
reifies them as **named file-scope global facts, never binders**.

**Verbatim:**

> "we prompt the LLM to construct the complete content of the source file in Isabelle. This may
> encompass the requisite imports, definitions, or lemmas before the elucidation of the main
> problem to be proven."

> "utilizing the retrieved skill by directly copying or using as a referee to construct the
> proof."

**How it bears on the fork:** retrieved "skills" are physically copied into the theory file
Isabelle checks — global lemmas in a prelude before the target, the same shape as the
minted-globals candidate. Three differences worth keeping straight: LEGO-Prover's lemmas carry
their own full proofs and are re-verified each time (SCMD's minted slots carry a one-token witness
against an already-verified fact or certificate); they keep model-visible real names (SCMD
randomises); and Isabelle generalises a lemma's type variables at the lemma boundary, so the
universe question never arises there. It is a directional precedent for reification-as-globals,
not a solution imported.
