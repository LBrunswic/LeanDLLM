import ScmdReal.Gpu.ObservableReplay

/-!
# Gpu.ObservableHeavy — the control bundle's kernel checks (NOT in the default build)

`readRaw_exampleControl`, `replay_discrete_control` and `replay_discrete_control_gold_refutes`, moved verbatim out of
`ScmdReal.Gpu.Observable` (section 9) on 2026-10-24. Each `decide +kernel` here walks the ~3.5 KB example ustar
bundle byte by byte through `List`-backed `ByteArray` indexing, and the kernel's reduction cache grows past 16 GB
(measured: `readRaw_exampleControl` alone is OOM-killed under a 15 GB cgroup after 28 s; the whole round-6 module
peaked above 32 GB). node1's shared-host rule caps a process at 16 GB, so this module is outside the library roots
and `Check.lean`. To check it on a host that allows it:

    cd lean/scmd-lp && systemd-run --user --scope -p MemoryMax=40G nice -n 10 lake build ScmdReal.Gpu.ObservableHeavy
-/

namespace ScmdReal.Gpu.Observable

open ScmdReal.Gpu (DataPos DrawRecord ControlRecord)

/-- It reads as a control job's two records. -/
theorem readRaw_exampleControl : readRaw [] exampleControl =
    some (.controlled 0 [⟨"Foo.bar", 3, 0, none, true⟩, ⟨"Foo.baz", 4, 0, some "by simp", false⟩]) := by
  decide +kernel


set_option maxHeartbeats 4000000 in
/-- **A control bundle, replayed by evaluation**: it corroborates the discrete link (the control is admitted and in
the domain, and its two records are the predicted keys). -/
theorem replay_discrete_control :
    replayDiscrete exampleControlDSetup 0 (.draw exampleControlLaunch 0 ["Foo.bar", "Foo.baz"]) exampleControl =
      some .corroborated := by
  decide +kernel

set_option maxHeartbeats 4000000 in
/-- The same bundle against the `--gold` job — which predicts one NON-excluded record per target — refutes. -/
theorem replay_discrete_control_gold_refutes :
    replayDiscrete exampleControlDSetup 0 (.draw { exampleControlLaunch with gold := true } 0 ["Foo.bar", "Foo.baz"])
      exampleControl = some .refuted := by
  decide +kernel

end ScmdReal.Gpu.Observable
