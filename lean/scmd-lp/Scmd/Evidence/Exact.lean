import Core.Core

/-!
# Evidence.Exact — the shape the replay harnesses share (#2 #3 #5 #6 #7 #11 #26 #30 #31)

An evidence harness turns an open `…Claim` into a `Core.Link` whose status is COMPUTED from a replay log
(LeanPrince2's principle 2: the observable is the stimulus actually received). Each harness under
`Scmd/Evidence/` has:

* a `Core.Surface`: the input names what was read (paths, the instrument), the observable is a plain Lean value;
* a `Core.Actuator`: the instrument that produced the bytes — a dump script under `tools/evidence/` (run with
  `PYTHONNOUSERSITE=1 PYTHONPATH=<the v6/gen1 worktree>`), or a Lean re-derivation in `Smoke/Evidence.lean`;
* a stateless `Core.Model` that predicts the pinned figures exactly (`Scmd.Evidence.Exact.model`), or the existing model of the
  External when the link already exists (`SidecarLink`, `GoldLink`);
* the link (a premise, never an axiom), a log whose entries are recorded LITERALLY (never by reference to the
  prediction), its computed status, and the transfer theorem from the link to the claim;
* a reader in `Smoke/Evidence.lean` that fetches the bytes each entry names, parses them through the harness's
  `Observable.read` (`Scmd/Evidence/Observable.lean`), compares with the logged value and exits 1 on any mismatch.

No `import Lean`, no Mathlib.
-/

namespace Scmd.Evidence.Exact

/-- A stateless model that predicts `p i` for input `i`, equality as its tolerance. -/
def model {S : Core.Surface} [DecidableEq S.Obs] (p : S.Input → S.Obs) : Core.Model S where
  MState := Unit
  predict := fun _ i => p i
  next := fun _ _ => ()
  near := fun _ a b => decide (a = b)

theorem model_exact {S : Core.Surface} [DecidableEq S.Obs] (p : S.Input → S.Obs) (i : S.Input) :
    (model p).exactOn i := fun _ _ h => of_decide_eq_true h

/-- Under a link to an exact model, an in-domain step observes the prediction. -/
theorem observed_eq {S : Core.Surface} [DecidableEq S.Obs] {p : S.Input → S.Obs} {E : Core.External S}
    {D : Core.Domain S} (hL : Core.Link E (model p) D (fun _ _ => True)) {s s' : E.State} {i : S.Input}
    {o : S.Obs} (hD : D i = true) (hstep : E.step s i o s') : o = p i := by
  have ⟨hn, _⟩ := hL s () i o s' hD trivial hstep
  exact (model_exact p i _ _ hn).symm

end Scmd.Evidence.Exact
