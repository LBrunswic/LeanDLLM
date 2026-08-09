# Sampling defects — what the decoder does to a draw before Lean sees it

**Consumer:** `scmd/model/sample.py` · `scmd/tok/render.py`'s `render_proof` · **GAP-M3-005** ·
R5/R9 · any pass@1 reading.

**Probes:** none in this KB by design — the sampler axis is
**`plan/P8-gate/sampler-screen.md`**'s, pre-registered 2026-08-09 with its own fixture and test. This
note links it and does not restate it. **Reading:** `doc/smoke-sampling-study.md`.

## The one number this KB needs from that axis

**194 of 800 SCMD draws (24.25%) leave content alive after their first `<pad>`**, which
`render_proof` deletes — splicing two fragments. **None of the 194 succeeds.** The AR arm has
**zero** such draws, by mechanism: `ArSampler` keeps `nxt` only where `greedy != pad`.

GAP-M3-005's entry had this backwards until 2026-08-09 ("direction UNDECIDED", "every measured proxy
leans the other way") and now says so. The consequence for this KB is narrow and important: **a
pass@1 comparison between the arms is measuring the sampler as well as the model**, and
[arm-comparison](arm-comparison.md) states the counterfactual.

