# LeanPrince2

LeanPrince restarted on the Core language (`Core/Core.lean`, a mirror of `~/lp-core-spike`): a surface of
instructions and observables, an external that is only ever a premise, models with a tolerance, a link, an
append-only log of observations, a status computed from it, pressures and certificates.

The first external is the RTX 4090 Laptop GPU of hyperlolipop, at the granularity of one certified LeanPTX kernel
launch. Report: Claude Doc `3afbaee5-09a6-407d-ac43-bbfaf82e7186`.

```
Core/Core.lean            the Core, byte-identical to ~/lp-core-spike (tools/check-pins.sh)
LP2/Ptx/Surface.lean      Input, Obs, Geo, Meas, Timing; the plan-file grammar
LP2/Ptx/Stems.lean        the three certified stems as data (shas from ~/LeanPTX/certified/HASHES)
LP2/Ptx/Actuator.lean     admits: the host contract on the geometry
LP2/Ptx/Observable.lean   one JSONL line → Obs (the only `import Lean`)
LP2/Model/Memory.lean     the memory table
LP2/Model/Bit.lean        the bit model: a launch is LeanPTX.Flash.flashAtB; control exact
LP2/Model/Time.lean       the time model: the same values plus a cycle law; control bounded
LP2/Calib.lean            the measurement protocol and the declared parameters, with provenance
LP2/Pressure/Attention.lean  the attention objective; `resolves` and `tolerant`
LP2/Pressure/Budget.lean     a cycle budget; `sound` through the link
LP2/Log.lean              the observation log as the models read it
Main.lean                 lake exe lp2: plan-gen | roundtrip | predict | cycles | calib | calib-fit | replay
Check.lean                #print axioms of every theorem
model-real/               the ℝ meaning (Mathlib through ~/LeanPTX/real)
tools/lp2-run/            the harness: actuator and instrument, Rust, std only
tools/check-pins.sh       pins against LeanPTX, the Core spike, the vendored modules
plans/, logs/, calib/     generated; logs are append-only
```

## Build and run

```
lake build && lake env lean Check.lean && tools/check-pins.sh
(cd tools && cargo build --release --offline && cargo test --offline)
lake exe lp2 plan-gen plans/t0                       # d64, bh=1, nq=nk=64
lake exe lp2 predict plans/t0                        # the bit model's download (slow: the exact spec)
flock ~/wt/ptx-gpu.lock nice -n 10 tools/target/release/lp2-run plans/t0 --out logs/t0
lake exe lp2 replay plans/t0 logs/t0/obs.jsonl       # classes, status
lake exe lp2 replay plans/c1 logs/c1/obs.jsonl --model time
(cd model-real && lake build && lake env lean Check.lean)
```

Every GPU command runs under `flock ~/wt/ptx-gpu.lock`. Nothing in `~/LeanPTX`, `~/LeanML` or `~/LeanPrince` is
modified by this project; LeanPTX is a read-only path dependency pinned by `LEANPTX_REV`.
