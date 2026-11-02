import Lake
open Lake DSL

/-! `scmd-explore`: a LAN web explorer for the v6b corpus release, its gen-1 encode view, recorded
draws/verdicts and live Lean feedback — a LeanPrince2 client over the `scmd-lp` surface.

Dependencies are SHARED with `scmd-lp`: `packagesDir` points at its `.lake/packages`, so Mathlib,
leansqlite and the scmd-bench packages are the same checkouts (and the same builds) at the same pins —
no second clone. `lake-manifest.json` is written by hand to mirror `scmd-lp`'s, so no `lake update`
(and no Mathlib `post_update` cache fetch) is ever triggered by a build here.

* `Explore.Db`       — the read API over an explorer SQLite index.
* `Explore.Index.*`  — the streaming index builder (`scmd-explore-index`).
* `Explore.Main`     — the HTTP server (`scmd-explore`). -/

package «scmd-explore» where
  packagesDir := "../scmd-lp/.lake/packages"
  leanOptions := #[⟨`autoImplicit, false⟩]
  moreLinkArgs := #["-O3"]

require «scmd-lp» from ".." / "scmd-lp"

lean_lib Explore where
  -- `Explore.lean` is the aggregator: it imports every module, so the root alone builds them all.
  globs := #[.andSubmodules `Explore]

/-- The decode smoke (`lake env lean --run Smoke/Decode.lean …`), also built as a library module so
`lake build Smoke` type-checks it. -/
lean_lib Smoke where
  globs := #[.submodules `Smoke]

lean_exe «scmd-explore-index» where
  root := `Explore.Index.Main

@[default_target]
lean_exe «scmd-explore» where
  root := `Explore.Main
