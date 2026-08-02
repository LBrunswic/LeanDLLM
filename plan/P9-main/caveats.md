# P9 — caveats · do / don't

---

### 1. There is no branch where this runs without S17 passing

`[S18]`'s `do_not_proceed_if` is one sentence: *"S17 did not pass — the four R4 conditions pinned by
`test_the_r4_gate_encodes_all_four_conditions`. **No exceptions** — this is the 2.4-day spend."*

Not "S17 mostly passed". Not "S17 passed on the file split". The four conditions, in order, with R1
first.

---

### 2. The 43.0% line needs both qualifications or it is a misleading comparison

**It is an upper bound, not a realised score**, and **its premises are kernel-level while ours are
source-level**. R7 measures that second gap directly: a `simp` proof naming zero premises consumes
16 constants; the default simp set is 97,393 lemmas.

> **Don't** put our pass@1 beside 43.0% without both sentences in the same paragraph. The number
> travels; the caveats have to travel with it.

---

### 3. Every throughput pin in this row predates the `Lp` move

41.9 epochs/day and the VRAM cap were measured at `Lp = 32`. `Lp` is 64 as committed at S6 and the
S7b gate clears first at 128. **Re-pin against P4's re-measurement**, as a disclosed supersession.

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
