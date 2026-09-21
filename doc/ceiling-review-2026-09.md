# The honest ceiling — the held-out populations, and a screen that does not transfer

**2026-09-06 · node1 · analysis, not evidence** — nothing here satisfies a `required_measurement`.
Most figures below are REDUCED FROM ARTIFACTS THAT ALREADY EXISTED; **§3.3 is the exception and is
a new measurement taken for this document** (five `pointer_mrr.py` passes on node1, ~20 s each).
Every figure names the committed tool that produced it and is re-derivable by the command in §6. Companion artifacts:
`/data/scmd/data/ceiling_v2/`. Successor to `doc/ceiling-review-2026-08.md`, whose §4 decision
rules this document reads out.

**What prompted it.** A fleet review on 2026-09-06 found every GPU idle, no queue running, and
verified campaigns on disk that no document reduces.

**What is NEW here, stated so it can be checked.** Two of the campaigns below were **already read
and committed** on the `p9g`/`p9j` lineage that node1 had not fetched, and this document does not
re-claim them: `fdad4d4` (2026-08-29) carries `s32-d8`'s aggregate pass@k *and* its McNemar
p = 1.0000 against a same-host control, and `e3452dd` (2026-08-31) carries the epoch
{1, 4, 16, 40, …} pass@k sweep with held-out loss beside it. What this document adds is three
things none of them has:

1. **The broad held-out study is reduced for the first time.** `ceiling_v1/broad/` has been scored
   by nothing since 2026-08-25; `heldout600`, `train400` and the ambient stratification of both
   appear in no committed report and in no other document (§1).
2. **The S35 arms are stratified for the first time**, and it **reverses the sign** of `fdad4d4`'s
   reading: that commit's *"deltas are positive and small"* is true of the AGGREGATE and false of
   the informative complement (§3.2).
3. **The three `s34-pilot-*` arms drew after the last commit** (2026-09-03) and had never been
   scored at all.
4. **Pointer MRR at pilot scale is measured here for the first time on any host** (§3.3) — the
   instrument `doc/ceiling-review-2026-08.md` §1.4 called owed, and the answer changes how §3.1
   should be read.

`c49dbcc`'s attribution control is quoted rather than re-derived, and it is the stronger form of
§3.1's argument.

---

## 0 · The three results, stated first

1. **On an honest held-out set the model scores what a zero-parameter tactic battery scores.**
   Held-out 600, pilot at its held-out best: aggregate pass@32 **0.163704**. A 15-tactic battery
   closes **98/600 = 0.163333** of the same set. Off those rows the model reads **0.070565**.
2. **The sampler branch of the August review is closed, negatively.** Temperature and step count
   move nothing; only held-out-best checkpoint selection moves anything, and only by +1.4 pp. The
   pre-registered third branch — *"the data/objective ceiling stands"* — is the one selected.
3. **The signature channel's 84% selection gain is mostly a micro-tier artifact, and what
   survives still makes proving worse.** Re-measured at pilot scale on 2026-09-06 the gains shrink
   ~3.5× (+83.6% → +23.5%, +78.6% → **+3.7%**), the micro ranking does not reproduce, and on the
   informative complement-147 the best-MRR arm solves **3** targets where the control solves **10**.
   **The screen, not just the channel, is implicated.**

---

## 1 · The held-out populations

`tools/measure/passk_strata.py`, strata from `ceiling_v1/pop/ambient-heldout600.summary.json`
(`reachable_decls`, the rows a one-word tactic from the 15-member battery closes). C1 sampler
(`quota_over_eligible`), 64 draws, each tier at its OWN held-out-best checkpoint — main
s29 step 177148 (ep 67), pilot s17 step 232144 (ep 88). `heldout600` is the union of the three
per-split TEST sides and is DISJOINT from the pinned 200; `train400` is the three-way train
intersection.

| population | n | pilot ep88 | main ep67 | XHOST pilot control |
|---|---:|---:|---:|---:|
| **held-out 600** aggregate pass@32 | 600 | 0.163704 (107) | 0.168307 (110) | 0.167587 (110) |
| … ambient-reachable | 98 | 0.640803 (66) | 0.657685 (68) | 0.644106 (66) |
| … **complement** | **502** | **0.070565 (41)** | **0.072771 (42)** | **0.074561 (44)** |
| **train400** aggregate pass@32 | 400 | **0.316740 (136)** | 0.285560 (124) | — |

*(parenthesis = ever-solved targets. `tools/measure/score_passk.py` for `train400`, which has no
ambient stratification.)*

**The ambient floor on this population is 0.163333** — 98 of 600, `best_of_battery` in
`ambient-heldout600.summary.json`, at a 15-tactic battery of which `by aesop` alone closes 92.
The pilot's aggregate is 0.163704. **The model's held-out headline is the floor.**

**And on the floor's own rows the model is worse than the free policy** — 0.6408 against the
battery's 1.000, the same relation the August review measured on the pinned 200 (0.68–0.71). A
model that has seen 192,836 examples 100 times is beaten, on 98 targets, by fifteen hard-coded
words.

**The memorisation gap is 1.94×** — 0.316740 on training rows against 0.163704 held out, same
checkpoint, same sampler, same draw count, populations drawn by the same seed (`20260823`) from
the same shard. **And main-150M is WORSE than pilot-40M on the training rows** (0.285560), which
is a third independent site for the August review's conclusion that 3.08× the parameters converted
into nothing.

**What is NOT claimed.** `heldout600` and `train400` are 600 and 400 draws from pools of 23,787 and
168,839; they are samples, not censuses. The gold-control on `heldout600` reads pass@1 **0.885**
(`ceiling_v1/gold-control-heldout600.json`, 600 targets, 2 draws), so ~11.5% of that population is
unwinnable in the same sense the pinned 200's 17 are, and the complement's own ceiling is bounded
below 1.0 by an amount this reduction does not separate. The two numbers are not comparable to the
pinned-200 figures below: different population, different sampler variant, different checkpoint.

---

## 2 · The sampler branch, read out against its own rule

`doc/ceiling-review-2026-08.md` §4 fixed three decision rules before these arms drew. All are now
scored (s29 main, C1, pinned 200, 64 draws except where the campaign was 256×2):

| arm | pass@32 |
|---|---:|
| ep 1 | 0.1348 |
| ep 4 | 0.1685 |
| ep 16 | 0.2190 |
| ep 40 | 0.2357 |
| **ep 67 — held-out best** | **0.2700** |
| ep 70 | 0.2667 |
| terminal, ep 100 | 0.2564 |
| T = 0.9 | 0.2436 |
| T = 1.1 | 0.2498 |
| 64 denoise steps | 0.2380 |

- **H10 (temperature) and H11 (steps) are answered NEGATIVELY.** Every arm sits at or below the
  terminal baseline. The August code review predicted the confound and it did not save them: these
  ran under C1, where the pad-leak confound does not apply.
- **Checkpoint selection is the only sampler-side lever**, worth +0.0136 over terminal — the
  terminal being 4.38% past the union-NELBO optimum on main.
- **H5 is confirmed and it is the most uncomfortable row here**: epoch 16 reads 0.2190, which is
  **81.1%** of the ep-67 figure. Eighty-four of a hundred epochs buy 18.9% of the score.
- The E family (sequential-prefix schedules E1–E4) was already flat to five decimals.

> **The rule fires on its third branch, verbatim:** *"Neither moves → the data/objective ceiling
> stands: the next round is corpus-side and config-side, not parameter scale."*

---

## 3 · The signature channel: a screen that over-promises 3.5×, and a gain that still does not convert

### 3.1 What the screen bought

S34's micro-tier screen (`/data/scmd/data/s34_v1/mrr/`, equal `--steps`, ranked on held-out
gold-premise pointer MRR):

| arm | MRR | vs control |
|---|---:|---:|
| `s34-ctl` | 0.130916 | — |
| `d8-tok` | 0.167796 | +28.2% |
| `cdepthrand-dual` | 0.214615 | +63.9% |
| `d8-dual` | 0.233869 | +78.6% |
| **`cdepth-dual`** | **0.240320** | **+83.6%** |

Paired deltas with bootstrap CIs (`s34_v1/SUMMARY.json`, `n_paired` 3,057 / 3,080, both excluding
zero): `delta_cdepthdual` **+0.114515** [0.105844, 0.123421]; `delta_d8dual` **+0.077761**
[0.070127, 0.085403].

**The attribution control settles that this is CONTENT, not architecture** — and it was already
measured, by `c49dbcc` (2026-08-30): a paired bootstrap over the 3,080 held-out declarations all
three arms share, each arm scored on its own shard.

```
null − tok    +0.001493   CI [-0.004595, +0.007504]   <- INCLUDES ZERO
dual − null   +0.105119   CI [+0.095682, +0.114905]   <- the split, carrying content
dual − tok    +0.106611   CI [+0.098548, +0.114918]
```

The dual readout with a NULL payload is indistinguishable from tokens; the same readout carrying
the real signature is worth +0.105. Adding a channel buys nothing; putting the signature in it
buys 84%. The raw screen agrees — `d8-null` reads 0.137005 / 0.128030 across two seeds against
`d8-tok`'s 0.135396 / 0.134182.

### 3.2 What the channel cost at pilot scale — and where `fdad4d4` reads the other way

Six 100-epoch pilot arms, terminal checkpoints, pinned 200, baseline variant, 64 draws, verified
in each target's true prefix environment. `tools/measure/passk_strata.py`, strata from
`tests/fixtures/ambient_baseline.json`.

| arm | agg@32 | ever | reach-53 @32 | ever | **compl-147 @32** | **ever** |
|---|---:|---:|---:|---:|---:|---:|
| `s17-control` | 0.178346 | 40 | 0.523232 | 30 | **0.054000** | **10** |
| `s32-d8` | 0.192021 | 41 | 0.640199 | 36 | 0.030432 | 5 |
| `s34-d8-dual` | 0.177877 | 40 | 0.535453 | 31 | 0.048955 | 9 |
| `s34-d8-tok-redraw` | 0.188474 | 40 | 0.621760 | 35 | 0.032255 | 5 |
| `s34-cdepth-tok` | 0.167833 | 36 | 0.586182 | 33 | 0.017000 | 3 |
| **`s34-cdepth-dual`** | 0.136149 | 29 | 0.466600 | 26 | **0.017006** | **3** |

**Every signature arm is worse than the control on the informative complement.** The arm the screen
ranked FIRST — `cdepth-dual`, +83.6% MRR — reads **0.017006 against the control's 0.054000**, a
factor of **3.18 down**, and ever-solves **3** informative targets where the control solves 10.

**This is where the committed reading needs correcting.** `fdad4d4` scored `s32-d8` against this
same control and reported *"the pass@8/32 deltas are positive and small; the discordant-pair test
says nothing"* — aggregate 0.192021 against 0.178346, exact two-sided McNemar **p = 1.0000**. Both
figures reproduce here to the digit. But that aggregate gain is **entirely on the reachable-53**
(0.640199 against the control's 0.523232), and on the informative complement the delta **inverts**:
**0.030432 against 0.054000**, five ever-solved against ten. `d8-tok-redraw` behaves the same way.
A p = 1.0000 was the right refusal to claim a win; the stratified view says something stronger and
in the opposite direction, and nothing but the strata can see it.

**It is not a verification artifact.** The `s32-d8` campaign was verified independently on node1
and on ws-rtx5080-bottom and the two hosts produced **zero conflicting verdicts** over 12,800
candidates — which is also this draw count's answer to GAP-M7-008's 11-of-200 cross-host flip.

### 3.3 The screen does not transfer — measured 2026-09-06, and it was the owed instrument

§3.3's fork asked for pointer MRR at pilot scale. It has now been run: `tools/measure/pointer_mrr.py`,
EMA, `--limit 4096` — **the same population the micro screen ranked on** (`n_rows` 4096, matched
per-arm zero-gold exclusions), terminal checkpoints, on node1.

| arm | micro MRR | vs ctl | **pilot MRR** | **vs ctl** | compl-147 pass@32 |
|---|---:|---:|---:|---:|---:|
| `s34-pilot-cdepth-dual` | 0.240320 | +83.6% | **0.190941** | **+23.5%** | 0.017006 |
| `s32-d8-screen` | 0.167796 | +28.2% | **0.190545** | **+23.3%** | 0.030432 |
| `s34-pilot-d8-dual` | 0.233869 | +78.6% | **0.160362** | **+3.7%** | 0.048955 |
| `s17-pilot40m-scmd` (ctl) | 0.130916 | — | **0.154576** | — | **0.054000** |
| `s34-pilot-cdepth-tok` | 0.135887 | +3.8% | **0.152095** | **−1.6%** | 0.017000 |

**The gains shrink by roughly 3.5× and one of them disappears.** `cdepth-dual` goes +83.6% → +23.5%;
`d8-dual` goes +78.6% → **+3.7%**, which is nothing. At micro the dual readout dominated its token
twin (`d8-dual` 0.2339 against `d8-tok` 0.1678); at pilot the order **inverts** — `d8-dual` 0.1604
sits *below* `s32-d8`'s 0.1905. **The screen that authorised these three 100-epoch arms ranks them
in an order that does not reproduce at the scale they were run at.**

**And no arm improved both.** State it categorically rather than as a correlation, because n = 5:
the two arms with the largest surviving MRR gain (`cdepth-dual` 0.1909, `s32-d8` 0.1905) are two of
the three worst provers (0.017006, 0.030432); the control has the **lowest** MRR of every arm that
beats it on proving; and the only arm that comes near the control on the complement (`d8-dual`,
0.048955) is the one whose MRR gain vanished. Spearman over the five arms reads **+0.00** for pilot
MRR against complement pass@32 and **−0.30** for micro MRR against it — neither is significant at
n = 5 and neither is offered as evidence; the ordering above is the evidence.

**What this does to §3.3's two candidate mechanisms.** It does not choose between them, but it adds
a third that must be excluded first: **the micro tier is not a valid screen for this channel.** An
11.1M-parameter model at equal `--steps` ranks representations differently from a 47M model at 100
epochs, and every promotion decision in the `[S30]`/`[S33]`/`[S34]` chain was taken on the micro
number. Before any further signature arm is trained, the screen needs a transfer control of its own
— *does micro rank predict pilot rank* — and this table is the first evidence on that question and
says no.

**What is NOT claimed.** Five arms, one seed each at pilot scale, one population. The micro figures
are two-seed and this is not; the pilot figures are terminal checkpoints while §1 argues for
held-out-best; and MRR here is measured on the held-out complement of the three-way train
intersection, which is not the 147-row pinned complement the pass@32 column scores. The columns are
adjacent, not paired. What is solid is the direction and the ordering, both of which are large.

### 3.4 The reading

C1 says proving with `BASE` given is *"selection and arrangement over a finite presented set"*. Two
things are now measured about the selection half, and they point different ways:

- **The 84% was a micro-tier number and most of it does not survive** (§3.3). At the scale the arms
  were actually trained, the best surviving gain is +23.5% and one arm's gain is +3.7%.
- **What survives still does not convert.** The two arms holding a ~23% MRR gain at pilot scale
  read 0.017006 and 0.030432 on the informative complement against the control's 0.054000. Better
  premise ranking, fewer proofs.

So the honest statement is narrower and more useful than "selection improved, proving didn't": **an
11.1M-parameter screen at equal steps over-promises a representation's value by ~3.5×, and the
residual is at best neutral and at worst negative for proving.** The instrument, not just the
channel, is implicated.

The literature had the second half on the shelf: `zhang2026graphtokeneval` measures six graph-token
LLMs whose graph tokens are present, attended across layers, and not used. This is worse than that
— the channel is not merely unused, it is *displacing* something. Three candidate mechanisms, none
measured, and they are the next question rather than this document's answer:

1. the signature suffix consumes slot budget the premise TEXT was using (`survival_at_budget` is
   0.3596 for `d8` and 0.5710 for `cdepth` — most slots are AT the budget and something was cut);
2. the pointer head optimises a selection objective the decoder cannot spend, which is R9 in a new
   costume and would be visible as a pointer/vocab logit competition;
3. the corpus's 31.5% zero-gold and 12% single-atom rows put the pointer metric and the proof
   metric on nearly disjoint subpopulations — the MRR is scored on rows that carry a gold slot and
   the pass@k on rows whose proofs are often one atom long.

**Mechanism 1 is cheap to test and should go first**: it is a shard property, already measured in
`s34_v1/SUMMARY.json`'s `marker_survival`, and it predicts that `cdepth` (survival 0.5710) should
be hurt less than `d8` (0.3596) — which is **not** what §3.2 shows, so it is probably not the whole
story either.

---

## 4 · Why 30% was never the number

`0.291383` — the pilot's pass@128 aggregate on the pinned 200 — has been the project's working
headline. It decomposes, and nothing in the decomposition is new; what is new is putting it beside
§1:

- **53/200 = 26.5% ambient-trivial**, closed at 1.000 by a zero-parameter one-word policy;
- **17/200 = 8.5% unwinnable**, the gold proof itself failing (s29: 0.0000 over 102,400 draws);
- **130/200 = 65% informative**, and the two screens are disjoint (P = 0.0041), so they compose.

So the headline is the 26.5% floor plus a few points, on a population 35% of which is pathological.
The union of the six S34 arms is 61/200 = **0.305** — six different models, and "30%" falls out of
almost any combination. It is not a capability boundary. It is the shape of the pinned 200.

**The number that measures proving is the held-out complement: 0.070565**, against a gold-control
ceiling of ~0.86 on that population. That is the number to move, and it is the one this project has
never reported.

---

## 5 · What follows

The August review's rule already chose the direction and §2 confirms it: **corpus-side and
config-side, not parameter scale and not the sampler.** Concretely, and none of these has been
tried even once:

- The objective knobs are all at defaults nobody chose: `p_tac 0.0` against §8.1's 0.5,
  `dropout 0.0` under 100-epoch repetition, `ptr_aux_weight 0.0`.
- **Every LR and warmup sweep this project has run was invalid** — `--steps` capped the run but not
  the cosine, so every arm sat at ≥99.98% of peak. `optim.schedule_total_steps`
  (`scmd/train/loop.py:295`) is the repair; it is declared in `configs/micro.toml:85` and set
  to **0** there, and appears in no other config — so no run has ever used it.
- `warmup 2000` against `β2 0.95` is inconsistent by 50× under `ma2021warmup`'s `2/(1−β2)`.
- **No run has ever had a validation signal in the loop.** `eval_metric` has **0 rows** against
  **19** run records and 1,311,488 `step_metric` rows; `MetricStore.log_eval` is tested and has
  never been called. Every held-out number in this document is post-hoc, including the checkpoint
  selection in §1.
- The corpus carries 31.5% zero-gold rows, 12% single-atom golds and ~6% BASE-incomplete rows
  (`doc/corpus-quality-criteria.md`) — 45% of the supervision is either absent, trivial or
  impossible.

The instrument that was owed — **pointer MRR on the 100-epoch checkpoints** — has been run (§3.3),
 and it adds one item to that list: **the micro-tier screen needs a transfer control before it
 authorises another arm.** Every promotion in the `[S30]`/`[S33]`/`[S34]` chain rests on a micro
 number whose magnitudes do not survive to pilot scale.

---

## 6 · Record — every figure above, re-derived

```bash
P=~/miniconda3/envs/scmd/bin/python
S=/data/scmd/data/ceiling_v1/pop/ambient-heldout600.summary.json

# §1 — held-out 600, ambient-stratified
for a in pilot-ep88-heldout600 main-ep67-heldout600 XHOST-pilot-ep88-heldout600; do
  PYTHONNOUSERSITE=1 $P tools/measure/passk_strata.py \
    --verdicts /data/scmd/data/ceiling_v1/broad/$a/verdicts.jsonl \
    --ks 1,8,32 --strata-from $S --host node1 \
    --out /data/scmd/data/ceiling_v2/strata-$a.json
done

# §1 — train400 memorisation control (no ambient strata for this population)
for a in pilot-ep88-train400 main-ep67-train400; do
  PYTHONNOUSERSITE=1 $P tools/measure/score_passk.py \
    --verdicts /data/scmd/data/ceiling_v1/broad/$a/verdicts.jsonl \
    --ks 1,8,32 --out /data/scmd/data/ceiling_v2/passk-$a.json
done

# §3.2 — the six S34/S35 arms on the pinned-200 strata
for a in s17-control s34-cdepth-tok s34-cdepth-dual s34-d8-tok-redraw s34-d8-dual; do
  PYTHONNOUSERSITE=1 $P tools/measure/passk_strata.py \
    --verdicts /data/scmd/data/s35_v1/draw-$a/verdicts-node1.jsonl \
    --ks 1,8,32 --host node1 --out /data/scmd/data/ceiling_v2/strata-s35-$a.json
done
PYTHONNOUSERSITE=1 $P tools/measure/passk_strata.py \
  --verdicts /data/scmd/data/s35_v1/draw-s32-d8/verdicts-node1.jsonl \
             /data/scmd/data/s35_v1/draw-s32-d8/verdicts-ws5080.jsonl \
  --ks 1,8,32 --host node1 --out /data/scmd/data/ceiling_v2/strata-s35-s32-d8.json
```

- §2's sweep rows read `ceiling_v1/{sweep-ep001,sweep-ep004,sweep-ep016,sweep-ep040,best-ep67,
  sweep-ep070,temp09,temp11,steps64}/verdicts*.jsonl` through the same `passk_strata` path.
```bash
# §3.3 — pilot-scale pointer MRR, same population the micro screen ranked on
for pair in s17-pilot40m-scmd:pilot40m s32-d8-screen:pilot40m-sig-d8 \
            s34-pilot-d8-dual:pilot40m-sig-d8-dual \
            s34-pilot-cdepth-tok:pilot40m-sig-cdepth \
            s34-pilot-cdepth-dual:pilot40m-sig-cdepth-dual; do
  r=${pair%%:*}; c=${pair##*:}
  PYTHONNOUSERSITE=1 $P tools/measure/pointer_mrr.py --run "$r" --config "configs/$c.toml" \
    --limit 4096 --out "/data/scmd/data/ceiling_v2/mrr-pilot/$r.json"
done
```

- §3.1's MRR figures are `s34_v1/mrr/sweep-s34_screen-*-mrr.json` and `s34_v1/null/*-mrr.json`;
  the paired deltas are `s34_v1/SUMMARY.json`.
- The ambient floor is `ceiling_v1/pop/ambient-heldout600.summary.json` `best_of_battery` 98 of
  `n_targets` 600; the gold ceiling is `ceiling_v1/gold-control-heldout600.json` `pass_at_1` 0.885.
- Cross-host verdict agreement: `strata-s35-s32-d8.json` `verdict_conflicts` is `{}` over 12,800
  candidates scored on node1 and ws-rtx5080-bottom.

**Nothing in this document moved a threshold, edited an `[m]` figure, or emitted a report.** It
reduces artifacts that existed on 2026-09-06 and states what they say — with the one exception
named at the top: **§3.3's five pilot-scale MRR passes are new GPU work**, run on node1 against
committed checkpoints with a committed tool, and their artifacts are in
`/data/scmd/data/ceiling_v2/mrr-pilot/`.
