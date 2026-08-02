# P0 — caveats · do / don't

Facts this phase paid for. Each names its source; numbers are snapshots — the authority is in the
right-hand column of `plan.md`'s authority table.

---

### 1. A skipped test is exactly the evidence a commit claims to carry

`skipif(not shutil.which("lake"))` makes the suite green on a machine that can test nothing, and
green is what gets committed. The whole tier system exists to invert this: an **unselected** tier is
deselected at collection and recorded as `not_run(tier-not-selected)`; a **selected** tier whose
dependency is missing is a **collection ERROR** and the report cannot be emitted.

> **Do** declare tiers up front with `SCMD_TIERS`.
> **Don't** ever write a conditional skip for a capability. If the capability is required, its
> absence is an error; if it is not required, deselect the tier.

---

### 2. A venv does not own its python; a conda env does

node1's venv was built from `/usr/bin/python3` with `--system-site-packages` and inherited torch
2.10.0+cu128 from `~/.local/lib/python3.13/site-packages`. A workstation update moved the system
python 3.13 → 3.14 and **removed 3.13**. The venv's interpreter then resolved to 3.14, its
`lib/python3.13` tree became unreachable, and 2.5 GB of torch was left serving no interpreter.

`PYTHONNOUSERSITE=1` is **mandatory** on node1 — a conda interpreter puts the user site *ahead* of
its own site-packages, and the orphaned 3.13 tree is still there. The `Makefile` exports it and
`conda activate scmd` sets it.

> **Do** run `make doctor` when anything looks wrong; it checks the interpreter, the torch build,
> and the paths before anything else runs.
> **Don't** `pip install` into node1's env without re-running the S0b attestation. `constraints.txt`
> pins `torch==2.10.0` as a **tripwire** so a transitive `torch>=2.11` fails loudly instead of
> silently downloading 2.5 GB and shadowing the measured build.

*Source: `CLAUDE.md` "Where you are, and where node1 is"; `[S0b]` in `config/gates.toml`, whose
REVISED comment records the whole sequence.*

---

### 3. Declaring a tier is not evidence it ran

Each tier emits something only the real dependency can produce:

| tier | attestation |
|---|---|
| `lean` | measured `import Mathlib` wall-clock (12–20 s), `repl rev == 0cc6026`, mathlib `fabf563a`, the elaborator's goal string for a canary theorem |
| `gpu` | device name, VRAM, measured 4096² bf16 TFLOPS — this is what distinguishes the desktop 4090 from the laptop part |
| `cpu` | sha256 of every fixture opened |
| `measure` | host **and** sha256 of every `$data_root` artifact read (added 2026-08-01, WR-30) |

> **Don't** add a tier without an attestation. A tier that cannot prove it ran is a tier that will
> eventually be claimed without running.

---

### 4. `import scmd` must stay bare

Zero non-stdlib imports at package scope. `tools/scoreboard.py` and `conftest.py` both import
`scmd.common` *before* any environment is guaranteed, and node1's torch interpreter has no
`tokenizers` at all — which is why `scmd/tok/pure.py` exists as a second implementation.

> **Do** put heavy imports inside functions or inside the submodule that needs them.
> **Don't** add a convenience re-export at `scmd/__init__.py` that pulls in numpy or torch.

---

### 5. A single-file database can lose every run at once

Not a write-contention argument — WAL has none. The durable record is **JSONL, append-only**; the
SQLite store is a **rebuildable index**. This decision is made here (schema freeze) and consumed at
P5.

---

### 6. `.gitignore` is a convention; a path outside the tree is a structure

`git add -f` defeats `.gitignore`. `$data_root` cannot be committed at all. The pre-commit hook is
the second layer, not the first.

---

### 7. Fixtures encode expected outputs, so a legitimate improvement makes them red

That is the point. `make fixtures-review` prints per-case diffs and **refuses to write without
`--accept "<reason>"`**, which appends to `fixtures/CHANGELOG.md`.

> **Don't** regenerate fixtures as a side effect of anything. If a run regenerates fixtures, the
> run cannot also be the evidence that the change was correct.

---

### 8. An unknown host must be a hard error

A fallback would silently point at the wrong mathlib, and every `[m]` figure downstream would be a
measurement of an unknown corpus. The error lists what it looked for, so the fix is obvious.

> **Don't** add a `getattr(cfg, x, default)` for a path. Defaults are how the wrong mathlib gets
> measured.
