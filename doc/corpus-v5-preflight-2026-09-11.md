# corpus_v5 pre-flight: the FLT checkout, measured before anything is built

**2026-09-11, node1.** Pre-flight for the corpus_v5 phase whose four planning documents were
written 2026-09-09 (`plan/P13-corpus-v5/`, uncommitted at the time of writing; the stage numbers
are corrected in §7 below).

Nothing here is a gated measurement — no `measurements.json` is written and no
`required_measurement` is satisfied. Everything is a lexical or filesystem measurement over the
checkout, taken so that the stage blocks are written against facts rather than against the
announcement. Where a planning document said something this contradicts, the contradiction is
named rather than quietly corrected.

## 1 · The checkout

```
repo    https://github.com/anthropics/fermats-last-theorem
HEAD    aa2d8b34692b16c70f699536de0d8e75b9a3e9ef   (committed 2026-09-03T19:12:20Z)
path    $data_root/lean/library-v4.33.1/flt        (3.4 GB on disk with .lake/packages)
```

`grounding.md`'s two figures were FLOORS, because the GitHub trees API truncated its response.
They are now measurements **[m]**:

| | grounding.md (floor) | measured |
|---|---:|---:|
| `.lean` files (excl. `.lake`) | ≥45,938 | **60,478** |
| `.lean` bytes | ≥1,018,640,905 | **1,170,622,459** |
| ratio to mathlib v4.31.0 by bytes | ≥10.75× | **12.36×** |

The announcement's **60,475 modules** is confirmed exactly and is not the same number as the file
count: 29,513 (`P2M`) + 29,511 (`Theorems`) + 1,450 (`Definitions`) + 1 (`FinalCheck`) = 60,475,
with the two `verification/` files outside any `lean_lib`.

| subtree | files | bytes |
|---|---:|---:|
| `P2M/Sol` | 29,511 | 882,277,860 |
| `P2M/Derive` | 1 | 129 |
| `P2M/Util.lean` | 1 | — |
| `Theorems` | 29,511 | 275,562,739 |
| `Definitions` | 1,450 | 12,773,212 |

**`flt.sol_targets` is 29,511, not 29,513.** `gates.md` writes "expect 29,513"; that is `P2M`'s
file count, which includes `Util.lean` and `Derive/`. Three documents carry 29,513 as the target
population and all three are off by two.

## 2 · THE COST DRIVER NOBODY PLANNED: FLT'S OWN TWO PINS DISAGREE

`caveats.md` §5 is titled *"the build cost is the one real unknown"* and its first sentence is
**"`lake exe cache get` serves mathlib's oleans."** Here it does not, and the reason is inside FLT:

```
flt/lean-toolchain                          leanprover/lean4:v4.33.1
flt/.lake/packages/mathlib/lean-toolchain   leanprover/lean4:v4.33.0
```

FLT pins mathlib `db584cd6`, and that mathlib is a **v4.33.0** mathlib. Oleans are version-locked,
so `lake exe cache get` refuses — measured: 10 oleans in the mathlib package after a successful
`cache get`, all of them the cache tool's own. **mathlib's 8,311 modules must be built from source
at v4.33.1 before a single FLT module can be built**, and that cost is upstream of every figure
§5 asks for.

This is a fork the phase has not taken, and it is recorded here rather than decided:

- **(a) build mathlib from source at v4.33.1** — faithful to FLT's declared toolchain, which is
  `[S19.thresholds]`'s *"THE PORT BECOMES A CHECKOUT"* rule applied literally. Costs the mathlib
  build. **This is what is running**, because it is the only branch that needs no decision.
- **(b) pin the workspace to v4.33.0** — mathlib's own toolchain, `cache get` works, mathlib costs
  minutes instead of hours. It is a one-patch deviation from FLT's declared pin, so it is a *port*,
  and porting is the thing fork 1 of `objective.md` refused. It also risks FLT source that needs
  4.33.1.

(a) is running as of 2026-09-11T10:32:56Z; its wall-clock and worker-fleet peak RSS are sampled to
`$data_root/lean/flt-mathlib-build.rss.csv` and become the first half of `flt.build_wall_s` /
`flt.build_peak_rss_gb`. `/usr/bin/time -v` on `lake` alone would have measured the driver's RSS and
not the fleet's, which is the same shape as the S15 verification-worker finding.

mathlib `db584cd6` is **8,311 modules** against v4.31.0's 8,169 — the `toolchain.v5_mathlib_oleans`
row's expected value, and 142 more than its v4.31 analogue.

## 3 · `caveats.md` §3's "best asset" holds for 18.6% of the population, not 100%

This is the most consequential correction, because §3 is the claim that FLT arrives as *"C1's input
format, produced by someone else, at 29,513 instances"* — a `BASE` set delimited for free by the
`import Theorems.Thm_*` lines, with a machine-checked sufficiency guarantee.

Measured over all 29,511 `P2M/Sol` files **[m]**:

| | has ≥1 `Theorems.Thm_*` import | no `Thm_` import |
|---|---:|---:|
| **imports `Mathlib`** | 15,790 | 6,750 |
| **no `Mathlib` import** | **5,491** | 1,480 |

- **22,540 of 29,511 (76.4%) import all of Mathlib.** For those, the import list does not bound
  `BASE` in any useful sense — it admits the entire ambient theory by one line.
- **5,491 (18.6%)** both cite `Thm_` premises and do *not* open Mathlib. Only for these does the
  import list delimit a presented set the way §3 describes.
- **8,230 (27.9%)** cite no `Thm_` premise at all.
- Where `Thm_` imports exist: mean **3.616**, median **2**, max **86**. (For scale, S3 measured
  mathlib's own mean `|deps|` at 2.5955 — the distributions are comparable, which is the reading
  that makes FLT a corpus rather than a different kind of object.)

**What survives.** §3's operational rule is unaffected and was already the right one: *"the dep
resolver runs anyway, and where it disagrees with the imports the disagreement is the
measurement."* What changes is the *control population*. `[S27]`'s
`extract.resolver_vs_imports_agree_frac` is specified "over 29,513 targets"; the honest control is

- **5,491 targets** for the strong form (imports bound the whole presented set), and
- **21,281 targets** for the weak form (resolved FLT-internal deps ⊆ `Thm_` imports), which says
  nothing about the mathlib half.

Both are worth measuring and they are different rows. A single global agreement fraction over
29,511 would average a real control against 22,540 targets where the import list cannot disagree
with anything.

## 4 · `caveats.md` §1 is confirmed, and it is half the corpus rather than a tail

Subtractive ambient — `attribute [-simp]` / `attribute [-instance]` at file scope **[m]**:

| subtree | `[-simp]` | `[-instance]` | any `[-…]` |
|---|---:|---:|---:|
| `P2M/Sol` (29,511) | 13,516 (45.8%) | 12,800 (43.4%) | **14,293 (48.4%)** |
| `Theorems` (29,511) | 15,430 (52.3%) | 14,428 (48.9%) | **16,090 (54.5%)** |
| `Definitions` (1,450) | 0 | 0 | 0 |

So the per-module narrowing of `A` is not an interesting corner case to model defensively: it is
the majority of `Theorems` and nearly half of `Sol`. §1's design rule (carry it in `prefix_source`
beside `set_option … in`, per-module state) is the right shape and is now load-bearing for ~30,000
examples rather than a few.

The corollary §1 draws is also sharpened: **GAP-M7-007's 0.2650 ambient floor is a v2 constant and
cannot be reused here at all.** Half of corpus_v5's modules would have a different one, and a
single `ambient_floor` over the corpus is a mean over modules with different `A`.

## 5 · `caveats.md` §2 is right about the dependency and wrong about the blast radius

| claim in §2 | measured |
|---|---|
| *"a REPL pass that does not import `P2M.Util` will fail all 29,513 of them"* | **confirmed** — `import P2M.Util` appears in 29,511 of 29,511 Sol files |
| *"`p2m_open` is custom syntax … a lexical extraction that does not know it will not parse these files"* | **31.1% of Sol files** (9,184) and **1.6% of `Theorems`** (468), not all of them |

`P2M/Util.lean` is a `import Lean` metaprogramming module defining `p2m_exact_reverting`,
`#p2m_type_eq` and the `p2m_open` command. The universal-dependency half of §2 is the one that
matters for the REPL pass, and it holds at 100%.

Two further file-scope facts the extraction must expect: `set_option` at file scope in **92.9%** of
Sol files (and the per-file `maxHeartbeats 800000` differs from the lakefile's `4000000`, so the
lakefile option is not the operative one), and `open … in` in **41.7%**.

## 6 · The sufficiency and axiom guarantees, as they actually appear

- **`sorry` occurs 0 times** in `P2M`, `Theorems` and `Definitions` — 60,473 files, lexical.
  `flt.emitted_sorry_count_max = 0` will pass, and this is the cheap lexical half of it.
- **`#print axioms` is per-file in only 5.9% of Sol files** (1,752), not universally. The global
  guarantee is `FinalCheck.lean`, which pins it with `#guard_msgs`:
  `'fermat_last_theorem' depends on axioms: [propext, Classical.choice, Quot.sound]`. So "three
  standard axioms, no omitted proofs" is a property of the *final theorem's* transitive closure,
  checked at build time by the default target — not a per-target attestation on 29,511 files.
  A per-target axiom claim, if `[S26]` wants one, has to be produced, not read off.

## 7 · Stage numbering: the planning documents collide with the live plan

`plan/P13-corpus-v5/` proposes **P13** and stages **S25–S28**. It was drafted against a tree at
`3616c91`. On the live trunk all six are taken: `plan/P13-masking/` and `plan/P14-tuning/` exist,
`config/gates.toml` carries `[S25]`…`[S28]` (masking and the ladder rungs) and reaches `[S34]`, and
S35–S39 are consumed by run-phase commits.

Corpus_v5 therefore takes **P16** (P15 is claimed by the `p15/round` and `p15/canvas-ladder`
branches) and stages **S40–S43**, preserving the document's own mapping:

| planning doc | live |
|---|---|
| P13 | **P16** |
| S25 the second toolchain | **S40** |
| S26 FLT built + audited | **S41** |
| S27 extraction | **S42** |
| S28 the freeze | **S43** |
| P14 `v5pilot` / S29 | **P17** / **S44** |

## 8 · What is unchanged

`caveats.md` §6b (disk — `/data` has 47 T free against a 3.4 GB checkout), §7 (both repos postdate
every temporal cut; the cut is a real specification question with no default), §8 (corpus_v5
contains mathlib at two revisions and the 408-file holdout sha cannot be forced to reproduce), §9
(29,511 proofs are one model's output and that is declared, not slipped in), §10 (the P4/P5 recipe
was fitted to a regime this leaves) and §11 (`AMBIENT_VERSION` computed at the call site, never
flipped) are all untouched by anything measured here.

§12's deferral of `openai/NavierStokesAndEuler` on pin grounds is if anything strengthened: FLT's
own two pins already disagree by a patch, and adding a third workspace at v4.34.0-rc2 would make
three toolchains for one corpus.
