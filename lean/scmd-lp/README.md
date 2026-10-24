# scmd-lp — LeanDLLM's surface in LeanPrince2's Core

The surface needed to rebuild LeanDLLM in Lean, written in LeanPrince2's Core language
(`Core/Core.lean`, copied from `lean/LeanPrince2/` byte for byte). It states:
- every External the pipeline acts on;
- the Actuator that reaches each one, and its pre-launch guards;
- the Observable that reads it back;
- the Model that predicts it;
- the Link relating the two, which is always a premise and never an axiom;
- the Pressures that requirements become.

| library | what | imports |
|---|---|---|
| `Core` | LeanPrince2's trusted core (269 lines) plus the sandbox and human instances | prelude only |
| `Scmd` | geometry, tokenizer and decode, assembly, view, corpus v6b, verifier, metric store, score, pressures | Core, the v6b packages; a DIRECT `import Lean` only in `*/Observable.lean` |
| `ScmdReal` | the GPU actuator, modelled as **exact real arithmetic**: tensors, gen-1 architecture, objective, optimiser, sampler, the GPU External and the pipeline registry | Mathlib |

**The GPU simplification** (maintainer, 2026-10-24, `RULINGS.md` R-LP-1): the PyTorch core is modelled over ℝ,
and floating-point error is neglected. The GPU link's tolerance is a parameter `ε`, instantiated at `ε = 0`. That
gives **two links per card**:
- **`GpuLinkIdeal`** (ε = 0) is a *premise* of the transfer theorems and is never replayed. Replaying any real fp32
  log against it would refute it, and refutation is sticky (`replay_head_refuted`). Its status is therefore
  `untested` by policy.
- **`GpuLinkDiscrete`** compares only the discrete fields: exit codes, step counts, row names and refusals. It is
  computable and is what real logs are replayed against.

Error bounds from LeanPTX's `model-real` are what would let the real-valued fields be replayed at some `ε > 0`.

**Corpus v6b** is integrated as Lean. The package requires the constitution (`scmd-spec`), `scmd-core`, `scmd-db`
and `scmd-check` from `/data/git/scmd-bench.git` @ `ed45d7f`. The corpus External's model state is the
checker's `Flat`, whose denotation is a constitution `Database`.

## Pins

- Lean `v4.34.0`
- Mathlib `5ed2965` (the v4.34.0 tag; the same pin as v6b and the v6a corpus)
- scmd-bench `ed45d7f`
- source of the Python being formalised: this worktree, `v6/gen1` @ `47b70ba`

`tools/check-pins.sh` checks:
- Core byte identity;
- the toolchain;
- every dependency revision;
- a sample of the `@mirror` constants against the Python: 9 `Geometry` numbers and 3 identity strings (tokenizer
  id, view id, trainable count). The other ~129 `@mirror` tags are transcriptions checked by review, not by script.

## Build and check

```
lake exe cache get                       # Mathlib oleans
nice -n 10 lake build                    # Core, Scmd, ScmdReal (+ the v6b packages)
lake env lean Check.lean                 # #print axioms of every theorem
tools/check-pins.sh
lake env lean --run Smoke/Corpus.lean    # both releases, the v6b certificate, D-B5 parity, a gen-1 run (exit 1 on any false)
lake env lean --run Smoke/Readbacks.lean # re-derives every recorded observation behind a corroborated status (36 checks)
```

Rules:
- no `sorry`, `axiom`, `native_decide`, `partial` or `unsafe`, and `autoImplicit` is false;
- a claim not yet proved is a named `…Claim : Prop` marked `open:`;
- every theorem depends on at most the standard three (`propext`, `Classical.choice`, `Quot.sound`); `Core`'s on
  `propext` at most. `Check.lean` is generated from the environment and lists every source theorem (885 on
  2026-10-24, after the sixth review round: 87 on no axiom, 120 on `propext`, 83 on `propext, Quot.sound`, 595 on all
  three; 40 open claims, each listed by its declaration; `Classical.choice`
  enters the pure `Scmd` lemmas through `simp`/`omega`/`decide`, so "propext only" is not claimed of them);
- **the import rule is about direct imports.** In `Scmd/`, only files named `Observable.lean` write `import Lean`,
  and nothing imports Mathlib. It is not a closure property: `ScmdReal` imports Mathlib, which transitively imports
  Lean's metaprogramming, and `ScmdReal/Pipeline.lean` (not an Observable) registers the Observables, so it
  transitively imports `Lean.Data.Json` and leansqlite, whose `SQLite/FFI.lean` carries `@[extern]`. The trusted
  base is therefore the kernel, the `read` fields, Mathlib, Lean's JSON parser and leansqlite's FFI (reached only by
  the IO helper `Scmd.Store.Observable.sqliteSteps`, never by a `read`). The configuration channels' parser
  (`ScmdReal/Pipeline/Observable.lean`) imports no Lean at all.

`doc/lean-surface-2026-10-24.md` maps every declaration to the Python `file:line` it mirrors, and keeps the
register of idealisations.
