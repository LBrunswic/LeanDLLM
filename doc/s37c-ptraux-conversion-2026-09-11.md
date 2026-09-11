# `[S37c]` — does `ptr_aux`'s pointer-MRR gain convert to proofs?

**Answer: INCONCLUSIVE, and that is the third of three branches fixed before the draw.**
Measured 2026-09-11, node1-verified, drawn on ws-rtx5080-top.

## What was asked, and why it was asked cheaply

`ptr_aux_weight = 0.1` cleared `[S37]`'s promotion rule on **both** ranking keys across all three
screen seeds — held-out NELBO against its own control −0.005912 / −0.002925 / −0.000553 (all
negative, mean −0.003130) and pointer MRR +0.133502 / +0.211703 / +0.174103 (all positive, +61% to
+149% relative). On the screen's own ranking it is the best arm on MRR and a promoted arm on loss.

And that profile — a large pointer-MRR gain beside a negligible loss gain — is exactly the one this
project has measured **costing proofs three times over**. `doc/ceiling-review-2026-09.md` §3.4:
every signature arm beat its control on held-out pointer MRR, and every one was worse on the
informative complement; `cdepth-dual` at +83.6% MRR reads 0.017006 against the control's 0.054000,
3 ever-solved against 10. The screen ranks on NELBO and MRR and **neither of those is proving**.

So the arm was tested rather than promoted, and the test cost sampling rather than 1.9 GPU-days:
its 8-epoch checkpoints already existed, so verified pass@32 could be read directly against its own
control. Both arms of a seed drew on the **same card** (GAP-M7-008 voids a cross-host contrast) and
node1 verified.

## The reading, fixed before the draw

Pre-registered in `plan/queue/2026-09-11-ws5080t-gpu1-s37c-seed4.toml` (and its seed-3 twin), and
quoted here unaltered:

* `ptraux ≥ ctl` with the sign agreeing across **both** seeds → the first selection intervention in
  this project that converts, and it earns a 100-epoch arm.
* `ptraux < ctl` → the fourth time an MRR gain costs proofs, and the screen's MRR key is measuring
  something that does not survive to the objective. A finding about the **instrument**, not about
  this arm, and it should stop MRR being a promotion key.
* Inside noise → 8 epochs is too short to say, recorded as inconclusive rather than read either way.

## The numbers

Held-out complement (502 of `heldout600`, the 98 ambient-reachable removed), pass@32 over 64 draws
per target, variant `C1_quota_over_eligible`, both arms at step 21,104, **0 verdict conflicts**:

| seed | card | ctl pass@32 | ctl ever | ptraux pass@32 | ptraux ever | Δ | McNemar (b/c) | p |
|---|---|---|---|---|---|---|---|---|
| 3 | 5080-top GPU0 | 0.013610 | 11 | 0.029861 | 18 | **+0.016251** | 11 / 4 | 0.118 |
| 4 | 5080-top GPU1 | 0.020186 | 15 | 0.017096 | 12 | **−0.003090** | 8 / 11 | 0.648 |

**The signs disagree and neither seed is significant.** Branch three fires: inconclusive.

## What this does and does not say

It is **not** the "MRR costs proofs" finding — seed 3 is positive, so the second branch did not
fire, and nothing here licenses retiring MRR as a promotion key. It is **not** a promotion — there
is no sign agreement, so the first branch did not fire either, and no 100-epoch slot is owed.

What is worth carrying beside it, as an observation rather than as the pre-registered rule: a
**+61% to +149% pointer-MRR gain produced nothing this design can detect in *either* direction on
proving**. Both arms sit far below the 100-epoch pilot's own complement figure (0.070565), which is
the expected shape at 8 epochs and is the reason the third branch exists. The honest reading is that
at this horizon the design cannot see the question — a statement about the instrument's resolution,
which argues for measuring the channel at a longer horizon rather than for or against the channel.

## Re-derivation

```bash
# verdict shards, node1
ls /data/scmd/data/s37c_v1/seed{3,4}-{ctl,ptraux}/verdicts.jsonl   # 38,400 rows each
python - <<'PY'
import json, pathlib
from scmd.report.s38 import arm_per_target, complement_of, paired_ever_solved
from scmd.report.s18 import stratum_pass_at_k
names = json.loads(pathlib.Path("tests/fixtures/eval_populations.json")
                   .read_text())["populations"]["heldout600"]["names"]
reach = json.loads(pathlib.Path("/data/scmd/data/ceiling_v1/pop/"
                                "ambient-heldout600.summary.json").read_text())["reachable_decls"]
comp = complement_of(names, reach)
for seed in (3, 4):
    per = {a: arm_per_target([f"/data/scmd/data/s37c_v1/seed{seed}-{a}/verdicts.jsonl"])[0]
           for a in ("ctl", "ptraux")}
    s = {a: stratum_pass_at_k(per[a], comp, 32) for a in per}
    print(seed, {a: round(v["pass_at_k"], 6) for a, v in s.items()},
          paired_ever_solved(per["ptraux"], per["ctl"], comp))
PY
```

`arm_per_target` and `stratum_pass_at_k` are the same join and the same estimator `[S38]`'s emitter
uses, so this table and the committed `[S38]` rows cannot drift apart.
