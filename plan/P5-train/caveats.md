# P5 — caveats · do / don't

Not yet run. These are the traps the design was built around; each is a test in the exit criteria.

---

### 1. `loss / accum_steps` is wrong, and it passes the obvious test

A mean-of-means grad-accumulation implementation matches a single batch **exactly** when the
micro-batches have equal token counts, and is off by O(1) when they do not. Under `1/t` weighting it
would **silently reweight the corpus**.

So the test uses deliberately **unequal masked-token counts (10 vs 90)** against one batch of 64.

> **Do** write the unequal-count test first. The equal-count version is worse than no test, because
> it is green.

---

### 2. `allclose` is not `equal`, and resume is the one place the difference matters

Bitwise resume: 40 steps uninterrupted against 20 + checkpoint + **a new process** + 20.
`torch.equal` on every parameter, every optimizer tensor, the integer `step`, the EMA shadow, the
RNG states, the dataloader cursor and the LR.

**A new process, not a re-instantiated object.** Half the state that breaks resume lives in
interpreter-global RNG and in dataloader workers.

---

### 3. Without `sampler_index_sha256`, resume re-draws a different epoch

The composition of epoch *N* is a function of the seed and the index. Resume without pinning it and
you get a valid-looking run whose loss curve **describes a trajectory that never happened** — and
nothing downstream detects it.

---

### 4. Stuffing RNG state into the `.pt` forces `weights_only=False`

On torch ≥ 2.6 that is a pickle-trust footgun. Tensors go in the `.pt`; everything else goes in the
sibling `.meta.json`.

---

### 5. A checkpoint is not valid because the file exists

`fsync` file → sha256 → `os.replace` → **`fsync` the directory** → `.done` marker. Valid **iff**
`.done` exists and equals `sha256(.pt)`. Skipping the directory `fsync` is the classic
survives-the-test, fails-the-power-cut bug.

---

### 6. A post-clip grad norm makes R8 undetectable

R8's detection signal is *"sustained high gradient norms well past warm-up"*. A post-clip norm is
capped at 1.0 **by construction**. Logging the wrong one does not degrade the signal; it removes it.

`grad_norm_is_preclip` is a gate key for exactly this reason.

---

### 7. A flat aggregate loss can hide a diverging model

A model fine at `t ≈ 0.5` and diverging at `t → 0.001` — where `1/t` weights 1000× — shows a flat
aggregate loss and an exploding grad norm. That is R8's exact signature, and it is **invisible
without `loss_by_t`** in 10 buckets.

> **Don't** downsample `loss_by_t` to a mean anywhere in the pipeline, including the dashboard. See
> `../P6-report/caveats.md` §2.

---

### 8. A single-file database can lose every run at once

Not a contention argument. JSONL append-only is the **record**; SQLite is a **rebuildable index**.
If you find yourself writing something only to SQLite, that thing is not durable.

---

### 9. `flock` cannot stop a lazy GPU consumer

`ollama` listens on `127.0.0.1:11434` and will take VRAM without asking. **Detection is the
achievable goal** — a 60 s intruder poll — not prevention. Design the lease to make the intrusion
*visible in the run record*, so a degraded MFU has an explanation rather than a mystery.

---

### 10. `cpuset` is not delegated on node1

`cpu memory pids` are; `cpuset` is not. Use `taskset` inside `ExecStart`, **not** `AllowedCPUs=`.
A unit that silently fails to pin is a unit whose throughput figures are not reproducible.

---

### 11. `ExecStopPost=finalize` is what makes a stale status detectable

Without it, `status='running'` on a dead unit is ambiguous. With it, it is **always** a real anomaly
— which is what lets the dashboard's heartbeat-age panel mean something.

---

### 12. A dirty tree must be refused for gate runs

Every checkpoint and every run row carries `git_sha` and `git_dirty`. A gate run from a dirty tree
produces a number that cannot be tied to a commit, and §9's whole matched-comparison argument rests
on that tie.

---

## Do / don't, condensed

| do | don't |
|---|---|
| Test accumulation with unequal token counts | Trust the equal-count test |
| `torch.equal`, across a real process boundary | `allclose`, in-process |
| Log the **pre**-clip grad norm | Log what the optimizer used |
| Keep `loss_by_t` in 10 buckets end to end | Aggregate it anywhere |
| JSONL as record, SQLite as index | Write anything only to SQLite |
| `taskset` in `ExecStart` | `AllowedCPUs=` |
| Refuse a dirty tree for gate runs | Record `git_dirty` and proceed |
| Pre-register the R4 rule with `declared_at` before the runs finish | Write the rule once the curves are visible |
