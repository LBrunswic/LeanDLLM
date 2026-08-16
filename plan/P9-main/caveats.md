# P9 — caveats · do / don't

---

### 1. ~~There is no branch where this runs without S17 passing~~ — **SUPERSEDED 2026-08-11**

As written: `[S18]`'s `do_not_proceed_if` was one sentence — *"S17 did not pass — the four R4
conditions pinned by `test_the_r4_gate_encodes_all_four_conditions`. **No exceptions** — this is the
2.4-day spend."* Not "S17 mostly passed". Not "S17 passed on the file split".

What happened instead: R4 was **retired as mis-specified by executive decision on 2026-08-11**
(`config/gates.toml`, the retirement block above `[S17]`, pre-registration row 16), the limb was
replaced by that decision, and the run was launched on 2026-08-12 (row 18) and finished on
2026-08-16. The four R4 conditions stay pinned by the same test and gate nothing. Read the block, not
this caveat, for what binds; this entry is kept because it records what the plan believed for the
ten days before the decision (WR-109).

---

### 2. The 43.0% line needs both qualifications or it is a misleading comparison

**It is an upper bound, not a realised score**, and **its premises are kernel-level while ours are
source-level**. R7 measures that second gap directly: a `simp` proof naming zero premises consumes
16 constants; the default simp set is 97,393 lemmas.

> **Don't** put our pass@1 beside 43.0% without both sentences in the same paragraph. The number
> travels; the caveats have to travel with it.

---

### 3. Every throughput pin in this row predated the `Lp` move — **DISCHARGED at P4, 2026-08-03**

41.9 epochs/day and the VRAM cap were measured at `Lp = 32`. `Lp` went to 64 at S6 and was **resolved
at 80 at S8b** (this entry's "64 as committed at S6" was itself one move behind; the S7b gate
clearing at 128 describes the *verifier-facing* surface, not this run). P4 re-measured on node1 and
`[S18]` carried the `DEVIATION` block: **16.2 epochs/day**, **14.863 GB**. **A second `DEVIATION`
block landed 2026-08-04** when the adopted stack was defaulted ON (1.370× on this tier): both keys
are `[d]` from `[S9]`'s rows and were re-derived arithmetically rather than re-measured —
**22.13 epochs/day**, **13.870 GB**. Left alone, 22.13 against a band of [14.6, 17.8] would have
gone RED at the *tighter* 10% tolerance because the model got faster.

**Two things this row now has to carry that it did not before.** The pins were measured at
micro-batch **8**, because main-150M no longer fits at 16 — so `configs/main150m.toml`'s
`micro_batch = 16` was not merely suboptimal, it OOMs; it moved to 8 × 8 for the same 64 effective on
2026-08-04 (WORK_REVIEW WR-61), and the micro-batch is 8 on **both sides** of the adopted-stack
comparison so old and new describe the same work. And **2.39 days is no longer this tier's number**;
it is pilot-40M's at `Lp = 80`. This tier is **4.52 days** (it was 6.19 before the adopted stack).
Three figures now exist for two tiers, which is the most confusable outcome a re-pin can have, so
check the `Lp` **and** the stack on any sentence quoting any of them.

---

### 4. A multi-day run must record its own results

`origin` is a **bare repo on node1** at `/data/git/LeanDLLM.git`, so committing needs no network:
laptop sleep and ISP outage cannot stop it. Runs are annotated tags `run/<run_id>`.

`ExecStopPost=finalize` means `status='running'` on a dead unit is **always** a real anomaly — check
heartbeat age, not just status.

---

### 5. `flock` cannot stop `ollama`

It listens on `127.0.0.1:11434` and is a lazy GPU consumer. The 60 s intruder poll makes an
intrusion **visible in the run record**, which is what turns a degraded MFU into an explanation
rather than a mystery. Check the intruder log before attributing an MFU shortfall to the model.

---

### 6. A dirty tree is refused for gate runs, and this is one

Every checkpoint and run row carries `git_sha` and `git_dirty`. §9's matched-comparison argument
rests on that tie being unbroken.

---

### 7. Report the whole campaign, including the arms that were expected to be boring

Five ablations, both arms, reported as pairs. Three splits. The gold-only ceiling. The
admissibility-rejection rate beside pass@k. An arm omitted because it was expected to be flat is an
arm a later reader cannot check.

---

### 8. The run finishing is not the deliverable

A committed, re-deriving report is. `tools/scoreboard.py verify` runs in `pre-commit` and re-derives
every committed report; a run whose report does not re-derive at `EXIT=0` has not landed.

---

## Do / don't, condensed

| do | don't |
|---|---|
| Run the full preflight chain, oracle last | Start the spend on a green scoreboard alone |
| Re-pin throughput against the frozen `Lp` | Compare against a `Lp = 32` figure |
| Carry both 43.0% qualifications wherever the number appears | Quote it as a target |
| Check the intruder log before blaming the model for MFU | Assume the GPU was exclusively yours |
| Report every arm, including the flat ones | Omit an expected-boring arm |
| Land a re-deriving report | Treat the run's completion as the milestone |
