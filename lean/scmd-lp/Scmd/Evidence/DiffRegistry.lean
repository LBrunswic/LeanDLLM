/-!
# Evidence.DiffRegistry — the differential evidence runs of 2026-10-24, for the integrator

One entry per claim the differential harnesses close by evidence: the claim, the link that is its premise, the
theorem turning the link into the claim, the Smoke reader that COMPUTES the link's status from the log, the log
(under `$data_root = /data/scmd` on node1) with its sha256 at the run, the sample, and the status the reader
printed at the run. The `recorded` field is a TRANSCRIPTION of the reader's output, not a computed status: the
status a headline may fold is the one `lake env lean --run <smoke>` computes (exit 0 iff `corroborated`).

**Wired** (2026-10-24): each entry is an `EvidenceClaim` of `ScmdReal.Pipeline.Evidence` (`chainEvidence`,
`depsRemovedEvidence`), whose status is `Core.status (Core.replay …)` of the log held in `Logs.ev`; the kernel's
`logsNow` holds none of these disk logs (`Evidence.disk_statuses_now`).

Python source of every External: `~/LeanDLLM-lp2`, `v6/gen1` @ `47b70ba` (the worktree the package mirrors), run
under `PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd/bin/python`, `nice -n 10`, on node1. Harnesses:
`tools/evidence/diff_*.py`. No `import Lean`, no Mathlib.
-/

namespace Scmd.Evidence.DiffRegistry

structure Entry where
  claim : String
  link : String
  transfer : String
  smoke : String
  log : String
  logSha256 : String
  sample : String
  recorded : String
  deriving Repr

def entries : List Entry :=
  [ { claim := "#22 Scmd.Verify.textGuardRefinesClaim", link := "Scmd.Evidence.DiffTextGuard.GuardLink",
      transfer := "Scmd.Evidence.DiffTextGuard.refines_of_link", smoke := "Smoke/DiffTextGuard.lean",
      log := "/data/scmd/scratch/lp2-evidence/textguard/obs.tsv",
      logSha256 := "d3124b6a15087813143144c5e9915b27e913ac372993bbc541504af2e7de630b",
      sample := "2,694,712 distinct texts: 188,754 seeded fuzz + 2,505,958 distinct drawn texts (6,117,442 draw lines of 885 draws.jsonl files)",
      recorded := "corroborated: 2,694,712 corroborating, 0 refuting; Lean-only refusals 23,454 (1 on a real draw)" },
    { claim := "#21 Scmd.Verify.DenseGuardInvariantClaim", link := "Scmd.Evidence.DiffDense.DenseLink",
      transfer := "Scmd.Evidence.DiffDense.invariant_of_link", smoke := "Smoke/DiffDense.lean",
      log := "/data/scmd/scratch/lp2-evidence/dense/inversion.tsv",
      logSha256 := "fa04d3ef91fcc391cb7fab03486cd3a945be686fa4323b2e3ca4a75babec160d",
      sample := "30,000 candidates (3,000 served v6a rows x 10 variants, forbidden tokens planted next to locals); 3,897 rewritten by the inversion; name scan 151,536 names (dense/names.tsv, cd9b736d…) through both guards",
      recorded := "corroborated: 30,000 corroborating, 0 refuting; 0 pairs differ outside a canonical local; name scan corroborated, 0 refused" },
    { claim := "#9 Scmd.Assembly.EpochBucketsSerialClaim", link := "Scmd.Evidence.DiffBuckets.BucketsLink",
      transfer := "Scmd.Evidence.DiffBuckets.claim_of_link", smoke := "Smoke/DiffBuckets.lean",
      log := "/data/scmd/scratch/lp2-evidence/buckets/{serial,pooled,digests}.tsv",
      logSha256 := "pooled f479a3bbfd3d0a1fcea49fe3d862596df8bf4283ef7a5865e56c33f75cb97554; serial de7f1a61a6ec05aed5e2f7d6dbba57de0ac9f0735d87bab0894c635028119289",
      sample := "2 full epochs of the gen-1 train universe (552,219 rows each, 1,104,438 keys): epoch 0 in the forked pool (4 workers), epoch 1 from the prefetch",
      recorded := "corroborated: 2 calls, 0 mismatching keys; both epochs' sampler_index_sha256 equal" },
    { claim := "#12 ScmdReal.Gpu.StreamIsAssemblyClaim", link := "Scmd.Assembly.External.AssemblyLink (ProbeLink)",
      transfer := "ScmdReal.Evidence.DiffAssembly.stream_of_link", smoke := "Smoke/DiffAssembly.lean",
      log := "/data/scmd/scratch/lp2-evidence/assembly/dump.tsv",
      logSha256 := "4bd28c948d0f2fabd28d1978d1b406cff51e5e269ed1d0a74b5c131f63461264",
      sample := "46 training micro-batches (368 loads) from the real bucketed order of epochs 0 and 1, run seed 0",
      recorded := "corroborated: 46/46 batches equal field for field" },
    { claim := "#17 ScmdReal.Gpu.DrawIsAssemblyClaim", link := "Scmd.Assembly.External.AssemblyLink (ProbeLink)",
      transfer := "ScmdReal.Evidence.DiffAssembly.draw_of_link", smoke := "Smoke/DiffAssembly.lean",
      log := "/data/scmd/scratch/lp2-evidence/assembly/dump.tsv",
      logSha256 := "4bd28c948d0f2fabd28d1978d1b406cff51e5e269ed1d0a74b5c131f63461264",
      sample := "200 held-out rows, one-row sampling batches at the eval load (20261004, 0); [a]*4 replicas equal",
      recorded := "corroborated: 200/200" },
    { claim := "#19 ScmdReal.Gpu.ControlIsAssemblyClaim", link := "Scmd.Evidence.DiffAssembly.LoadLink",
      transfer := "ScmdReal.Evidence.DiffAssembly.control_of_link", smoke := "Smoke/DiffAssembly.lean",
      log := "/data/scmd/scratch/lp2-evidence/assembly/dump.tsv",
      logSha256 := "4bd28c948d0f2fabd28d1978d1b406cff51e5e269ed1d0a74b5c131f63461264",
      sample := "568 assembled loads (368 training + 200 eval); example and universe inputs re-decoded from the shard bytes",
      recorded := "corroborated: 568/568 loads equal (k, target, proof, premises, roles, handles, slots, tiers)" },
    { claim := "#13 ScmdReal.Gpu.StreamDrawsPopulationClaim", link := "ScmdReal.Evidence.DiffPopulation.PopulationLink",
      transfer := "ScmdReal.Evidence.DiffPopulation.members_of_link", smoke := "Smoke/DiffPopulation.lean",
      log := "/data/scmd/scratch/lp2-evidence/checkpoint/dump.tsv",
      logSha256 := "dac1fa11c9a6144566559105b5cac03506b3d1c4b5e6b7245cb5f8ebeafdeec0",
      sample := "A0 epochs 0,1 (552,219 rows) and A1 epochs 0,1 (217,878 rows): the real stream's epoch rows vs Population.universe; the link's DOMAIN is A0's and A1's populations (DiffPopulation.observedPops), and the transfer gives the claim for the stream restricted to them (Streams.onPops) — A1b and A8 untested",
      recorded := "corroborated (A0, A1 only): 4/4 multisets equal" },
    { claim := "#10 Scmd.Assembly.External.CheckpointPositionClaim", link := "Scmd.Evidence.DiffCheckpoint.CkptLink",
      transfer := "Scmd.Evidence.DiffCheckpoint.claim_of_link (keys at finalK; positionWith_eq)",
      smoke := "Smoke/DiffCheckpoint.lean", log := "/data/scmd/scratch/lp2-evidence/checkpoint/dump.tsv",
      logSha256 := "dac1fa11c9a6144566559105b5cac03506b3d1c4b5e6b7245cb5f8ebeafdeec0",
      sample := "39 checkpoints of 5 fresh WP-L smoke runs on the encode view (micro-v6 x4, micro-v6-a1 x1; mb 4, accum 2)",
      recorded := "corroborated: 39/39 (counters, epoch seed and sampler_index_sha256; meta.json re-read 39/39 equal)" },
    { claim := "#18 ScmdReal.Gpu.DecodeIsTokClaim", link := "Scmd.Evidence.DiffDecode.DecodeLink",
      transfer := "ScmdReal.Evidence.DiffAssembly.decodeIsTok_of_link", smoke := "Smoke/DiffDecode.lean",
      log := "/data/scmd/scratch/lp2-evidence/decode/dump.tsv",
      logSha256 := "332899191913b755760b66212bfefdded3ec5e24f8805838325435357e6e035c",
      sample := "3,300 decodes over 300 held-out rows (gold, eos/junk, pad/mask, 8 seeded mutations each): 2,184 texts, 1,116 refusals",
      recorded := "corroborated: 3,300/3,300" },
    { claim := "#34 ScmdReal.Gpu.DrawDepsRemovedClaim", link := "Scmd.Evidence.DiffDepsRemoved.DepsRemovedLink",
      transfer := "ScmdReal.Evidence.DiffAssembly.depsRemoved_of_link", smoke := "Smoke/DiffDepsRemoved.lean",
      log := "/data/scmd/scratch/lp2-evidence/deps_removed/dump.tsv",
      logSha256 := "2121334e7aef490fc29aed9c185bc32dd2453ddbac7d5850519e8ae96ca34699",
      sample := "300 held-out rows, one-row deps_removed sampling batches at the eval load",
      recorded := "corroborated: 300/300 proof masks all off" } ]

theorem entries_length : entries.length = 10 := rfl

/-- Replays reported BESIDE a wired entry and folded into no register (round 9). #22's wired link is the ASCII
instance, one-sided; the verifier model reads `textGuardU W.uclass`, whose two-sided replay at Python's own classes is
here. Its `recorded` field is a transcription of `Smoke/DiffTextGuardU.lean`'s output at the run. -/
def supplementary : List Entry :=
  [ { claim := "#22′ Scmd.Evidence.DiffTextGuardU.GuardIsU (the uclass instance; not a register claim)",
      link := "Scmd.Evidence.DiffTextGuardU.GuardLinkU",
      transfer := "Scmd.Evidence.DiffTextGuardU.guard_of_link", smoke := "Smoke/DiffTextGuardU.lean",
      log := "/data/scmd/scratch/lp2-evidence/textguard/obs.tsv + textguard/uclass.tsv (tools/evidence/uclass_table.py)",
      logSha256 := "obs.tsv d3124b6a15087813143144c5e9915b27e913ac372993bbc541504af2e7de630b; uclass.tsv 335281d2bf00d651d831d848047fb65b9fe6c57ae1906054d61488efbc60b227",
      sample := "the same 2,694,712 distinct texts as #22; classes of CPython 3.13.14 / Unicode 15.1.0 (word 745 ranges, digit 63, isdigit 82, over U+0080..U+10FFFF)",
      recorded := "corroborated, two-sided: 2,694,712 corroborating, 0 refuting, 0 out of domain; 2,037,476 non-ASCII texts, on 36,724 of which the ASCII guard and the uclass guard answer differently (2,309 s, 0.8 GB)" } ]

theorem supplementary_length : supplementary.length = 1 := rfl

end Scmd.Evidence.DiffRegistry
