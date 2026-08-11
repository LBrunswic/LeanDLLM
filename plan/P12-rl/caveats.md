# P12 — caveats

Numbered, each with mechanism, cost and rule. Primary sources named per entry.

**1 · Preservation bias is the null hypothesis, and it is measured, not hypothetical.**
`frkovic2026remasking`'s negative control on the training-free remasking family: repair mostly
changes nothing because *the model re-proposes the same token when asked again*. SCMD has its own
instrument (`preservation_bias()` in `scmd/model/sample.py`). Consequence: a remask action whose
denoiser re-proposes the same token is a wasted step, and a policy can learn to remask forever
without the sequence changing. Rule: S24's trace reports the re-proposal rate under the trained
policy, and the trainers' rollout format records post-remask token identity so the failure is
visible in the data, not discovered in the delta.

**2 · The reward is binary, sparse, and expensive — budget it like S15 taught.**
One reward = one Lean verification. The pooled path runs ~89.7 candidates/s at 8 workers on
node1 and **16 workers OOM the box** (the S15 memory cliff — a verification worker retains every
header environment; 8 is also 2× faster). GRPO groups of n draws/target multiply the bill by n.
Rule: `verify_workers = 8` is pinned in `[S24.thresholds]`; offline reward batches route through
`verify_pool.py`, never inline per-candidate sessions.

**3 · A policy trained on the verifier's quirks is trained against the wrong oracle.**
The ambient floor (GAP-M7-007) is a code path: a one-word tactic is admissible by construction
and reaches the 97,393-lemma simp set without occupying a slot. A reward that pays for `by
aesop` teaches the policy to steer the model toward the floor — reward hacking with a Lean
accent. Rule: S24 reports the delta decomposed over the reachable/hard strata
(`ambient_crosstab` precedent), and a delta that lives entirely in the reachable stratum is
reported as floor-seeking, not improvement.

**4 · The env must be the sampler, not a re-implementation of it.**
Two implementations of the reverse process drift (the `pure.py`/HF tokenizer pair is
parity-tested for exactly this reason). `rl.env_parity_frac = 1.0` — the fixed-policy env
reproduces `ConfidenceSampler` id-for-id — is the gate form of that lesson, and it is why the
env wraps the sampler's seam rather than forking the loop. A parity break after a sampler change
is a red gate, which is the mechanism working.

**5 · GFN trajectory balance needs log-flows over an action space of size O(Ly) per step —
price it before building clever.** The trajectory is the demask/remask order; TB's loss wants
forward/backward policy probabilities per step. At `Ly = 384` and 32 steps this is small; what
is not small is materialising per-step logits for the whole trajectory if the implementation
retains them. Rule: rollouts store per-step action log-probs and the observable summary the
policy actually consumed, never the full logits tensor per step (the S2 infotree lesson in a new
coat: never RETAIN the heavy object).

**6 · Sampler-aware finetuning changes what the checkpoint means.**
S24's product is `(frozen model, trained policy)` — a pair. A later stage quoting "the pilot's
pass@32" must say which pair; the metric store rows carry the policy id. The matched-pair rule
that governed R4 is retired with it, but its mechanism survives as caveat: any figure whose
sampler differs from the anchor names the difference.

**7 · Two concurrent maintainers, one box.** S23 is CPU-concurrent with P11's GPU run by
design, but reward batches (Lean, memory-heavy) and the corpus REPL work (S21d/S21e) compete
for the same cores and RAM. The queue owns the night; reward-heavy S23 tests run in the
`lean` tier with the 8-worker cap, and S24's GPU slot is scheduled at a P11 boundary, never
alongside it (the flock refuses, it does not wait).

## Do / don't, condensed

| do | don't |
|---|---|
| wrap `ConfidenceSampler`'s seam; prove parity = 1.0 | fork the sampling loop |
| route rewards through `verify_pool` at 8 workers | inline per-candidate sessions, or 16 workers |
| decompose every delta over reachable/hard strata | report a headline delta that might be floor-seeking |
| store action log-probs per step | retain per-step logits tensors |
| name the (model, policy, trainer) triple on every figure | quote a finetuned number as the pretrained model's |
| pre-register S24's protocol before the first rollout | tune the protocol against the delta |
