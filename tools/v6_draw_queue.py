"""The v6 read, as queue files: ONE arm endpoint's draw -> verify -> score jobs on ONE host (MC-13).

    python tools/v6_draw_queue.py --config configs/pilot40m-v6-none.toml --run v6-a0-s1 --endpoint 3x \\
        --host node1 --release /data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da \\
        --scmd-bench ~/scmd-bench-lead/v6-wpd --spec ~/scmd-bench-lead/v6-wpd/corpora/v6a.toml \\
        [--seed 1] [--stage S50b] [--draw-stage S43f] [--campaign DIR] [--out-dir plan/queue]

writes two schema-2 queue files (`scmd.pm.queue`), the live pattern of the Stage B pair
(`plan/queue/2026-10-28-node1-stageb-{draws,verify}.toml`): `<date>-<host>-v6-<arm>-s<seed>-<endpoint>-
draws.toml`, the GPU jobs in priority order, and `...-verify.toml`, the CPU jobs (Lean), each verify
guarded on its own draw's `manifest.json` (v5e-draw writes it last), so verification runs while the
card draws the next job. Nothing is launched; a supervisor runs each file (the launch lines are in the
file's header). The queue files are write-once.

WHAT ONE ENDPOINT IS (R19, `scmd.train.loop.epoch_schedule` over the arm config's `data.n_examples` and
`micro_batch x accum_steps`): 1x is the `<run>-cd1x` branch's last checkpoint, step `E1·spe`, drawn
under the branch's own overrides (`branch_overrides()`, so its config IS the branch's); 3x is the
trunk's last, step `E3·spe`. Every draw is guarded on that checkpoint's `.done` (the write that vouches
for it), so a queue may be launched before the run reaches its endpoint. A config whose own schedule is
not R19's (checkpoint every `spe`, `run.epochs = E3`, `schedule_total_steps = E3·spe`, `decay_frac =
c1/E1`) is REFUSED: its endpoint checkpoint would never exist and every job would wait to the horizon.

WHAT IS DRAWN (the stanza — `--gates`, default the S50 draft — decides every count and pin):
  * the headline per slice: the primary slice (`primary_slice`) at both endpoints with
    `draws_per_target`; at 3x the other four slices with `draws_per_target_other_slices` (the draft's
    64 — the register's row says 32, which is below the draft's own `draws_min` 33, so the draft wins);
  * per arm sampler, derived from the config, never chosen: a flat diffusion arm draws l1seq (the
    stanza's `sampler_syntax`/`sampler_max_take_per_step`/`sampler_early_exit`/`sampler_temperature`,
    `--steps` = the model's `Ly` — R22 / V10-02 A — and the stanza's `sampler_steps` must agree); a TREE
    arm (`ScmdConfig.tree`) draws `--sampler tree --tree-policy sequential` (R22 / V13-02: the launcher
    pins it; a stanza `tree_sampler_policy` that disagrees is refused) into `trees/`, OUTSIDE `draws/`,
    and `v5e-print-trees` prints it INTO `draws/` (the scorer refuses an unprinted tree job); an AR arm
    (`run.arm = "ar"`) draws `--sampler ar` on all five slices at `draws_per_target` (X-085: AR is
    cheap), at 1x the primary slice only, as the arms it is read against; a DV arm (`ScmdConfig.dv`,
    A6) draws `--sampler dv --syntax l1 --steps Ly --early-exit` (DvSampler commits ceil(remaining /
    steps_left), so `steps = Ly` is one position a step — the regime in which its early exit, WP-P6,
    is exact; it has no take cap) into the SAME campaign as every other arm (the scorer pairs a6 with
    a0 there), and an A6 config whose view is still a placeholder is refused;
  * beside the headline (flat diffusion arms): the PARALLEL-confidence companion the register asks
    for ("parallel confidence beside it"): [S43f]'s headline sampler (`--steps 32`, T 0.7) on the
    primary slice at both endpoints, `draws_per_target` — in `aux/parallel/`, a campaign-shaped
    subtree OUTSIDE `draws/`, because a second job at the same checkpoint and tier would be "two
    headline jobs" to the scorer;
  * X-087 on the CONTROL arm only (`control_tier`'s label, a0), at each endpoint on the primary slice,
    `draws_per_target_minval` draws each (> 32, so pass@32 is defined): the `--ablation deps_removed`
    control in `draws/<arm>+deps_removed/` (the scorer reads it as its own label and emits
    `deps_removed_ratio`), and the three pointer-knob jobs (`--ptr-first`, `--ptr-temperature T`,
    `--ptr-slots-min K` — WP-J's example values 1.5 and 1, none pre-registered) on the headline sampler
    plus one knob each, in `aux/<knob>/`;
  * the epoch-16 `v5e-ptr` (the stop clause) on the TRUNK's `stop16` checkpoint, once per arm;
  * per (view, slice) controls and per population floors (`v5e-floor`), once: emitted only when
    absent on disk AND not already queued by a queue file in `--out-dir` (`--controls/--floor
    yes|no` overrides). Each arm emits its OWN view's controls (R11, `CONTROL_DIRS`): the text view's
    (`--gold`, `--gold-corrupt 4`, CPU) into `controls/<slice>/{gold,corrupt}/`; A6's (WP-P6: the same
    two `v5e-draw --sampler dv` modes on A6's config) into `controls/<slice>/dv_{gold,corrupt}/`; a
    tree arm's — `tree_control_jobs`, WP-P3's `tools/measure/tree_gold_control.py --source sidecar`,
    gold and `--corrupt CORRUPT_K` — into `controls/<slice>/tree_{gold,corrupt}/`. The slice's score
    waits for them, and the scorer leaves an arm UNREAD on a slice without both of its view's. A
    control already on disk is skipped only when it records THIS arm's view; another view's is refused
    by name, never skipped;
  * verification (`v5e-verify --citations on`, `--dense-names` left to the release: derive on a
    `locals_dense` scmdb/5, ruling R1) at each slice's family caps (`v5e_verify.FAMILY_CAPS`: P2M at
    24/64/64, R22 / V11-03 B — it needs a quiet node1), and one `v5e-score` per slice drawn here
    (`--stage`, default S50 for 1x and S50b for 3x — WP-P1's stanza; refused when the gates file
    lacks it; `--gates` the draft), after this queue's verifications, writing `score-<stage>/<slice>/`.
    The bridge reference (`--bridge-reference`, default the WP-H l1seq file) rides on the primary
    slice's score.

THE MEASUREMENT CONTRACT (WP-S1, scmd-science-audit-2026-10-24 §3.1) is turned on here:
  * every model draw but a tree's carries `--record-ids` (M4 reads non-termination, <eos> and pointer
    recall off the raw ids; a tree draw records its tree, and the text controls sample nothing);
  * one `v5e-strata` job per VIEW (the arm's `data.shard` under the host's shard root; `--prefix dv_`
    for A6's view, R11's control prefix), once per campaign, writing `strata/<prefix><slice>.json` for
    every slice of the fixture — gold length, D0/NEAR1 twins, module, gold citations;
  * one REFRESHED floor per slice (`v5e-floor --battery refresh` into `floor/<slice>/refresh/`, M6),
    once, beside the default floor;
  * M2's second sampler: `--m2-companion {parallel,c1,both}` (default `c1`): C1 = the parallel
    companion's ConfidenceSampler at `--steps 32` with `--schedule-domain eligible`
    (`scmd.eval.variants` C1), on the primary slice at both endpoints, into `aux/c1/` — read by
    v5e-score's M2 row; `parallel` is [S43f]'s block@32 into `aux/parallel/` (which nothing reads);
  * every score job waits on its slice's strata and refreshed floor, as on its controls.

THE RULES IT ENFORCES AT EMISSION, each a named refusal:
  * GAP-M7-008, one card per (checkpoint epoch, seed) group: every GPU job of the file is for the one
    card `--host` names (fleet `config/fleet.toml`: its `CUDA_VISIBLE_DEVICES`, written into the
    file's `host_id`/`cuda_visible_devices` and checked by the supervisor); a group already drawn in
    the campaign on another card (a manifest's `draw_identity`) or already queued in `--out-dir` for
    another card is refused. The card is recorded in the note. At each read the group spans every
    arm of the campaign, so every arm's queue for that endpoint names the same card.
  * One run per (arm, epoch, seed): the scorer's per-target column is `<arm>.seed<s>.e<epoch>`, and the
    trunk's own epoch-E1 checkpoint is `e29` exactly as the 1x branch's is — a draw of either beside the
    other (on disk, or queued in `--out-dir`) is refused (WP-P1, 2026-10-25).
  * V10-g01: a v6 draw needs more than 16 GB of host RAM (the release's `bare_resolvers` pass); a host
    whose config says 16 GB or less is refused.
  * `draw_hosts`: v5e-draw/v5e-ptr read `[<--draw-stage>.thresholds].draw_hosts` from the SIGNED
    `config/gates.toml` under `--cwd` (every v5e-draw, CPU controls included, reads it), so a
    draw-stage that file lacks, or whose `draw_hosts` omit the machine, is refused here instead of at
    the first job. Until [S50] is signed into config/gates.toml the draw stage is `--draw-stage S43f`
    (its draw_hosts carry node1), recorded in the note; the stanza's own `draw_hosts` must carry it too.
  * X-043: every job declares `expected_minutes` from a MEASURED rate (`RATES`, each naming the
    manifest/log it came from and its card class) and `timeout_s` is `TIMEOUT_MARGIN` (3) x that,
    never below `queue.TIMEOUT_FACTOR` (2). A card class with no measured rate is refused.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import socket
import sys
import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, NamedTuple

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from scmd.common.paths import load_host_config  # noqa: E402

DEFAULT_GATES = "doc/v6-gates-draft-2026-10-19.toml"
DEFAULT_POPULATION = "tests/fixtures/eval_populations_v6.json"
#: R19: the 1x read is [S50] (the primary read, r4) and the 3x read [S50b] (WP-P1's stanza)
DEFAULT_STAGE = {"1x": "S50", "3x": "S50b"}
CAMPAIGN_DIR = "s50_v1"
#: WP-H's like-for-like bridge reference for an l1seq a1 (`tools/measure/bridge_reference.py`)
BRIDGE_REFERENCE = "/data/scmd/scratch/v6/bridge-ref/none-l1seq-s1-e100.per_target.jsonl"
#: perf/draw-speed: the SAME reference job (v5e `none` seed 1, epoch 100, the 1,000) re-drawn under [S50b]'s
#: pins (bf16 + cap 256) — Leo's ruling of 2026-11-04 (re-draw, not --no-bridge). The bridge pairs like with
#: like by sampler signature, so a stanza pinning the speed knobs defaults to this file (`_bridge_default`).
BRIDGE_REFERENCE_FAST = "/data/scmd/scratch/v6/bridge-ref/none-l1seq-bf16cap256-s1-e100.per_target.jsonl"
#: V10-g01 (WP-M, filed): a v6a draw holds every ok text row of the release (`bare_resolvers`); a
#: 4-target `--gold` job was OOM-killed at 14 GB, so a host must have MORE than this
MIN_HOST_RAM_GB = 16.0
TIMEOUT_MARGIN = 3.0
MIN_TIMEOUT_S = 1800
#: [S43f]'s negative control: four near misses per target (s43f_v1/controls/*/corrupt manifests)
CORRUPT_K = 4
#: R11: each VIEW's controls under `controls/<slice>/`: the sub-directory prefix and the file each
#: control job writes last (`v5e-draw`'s manifest.json; `tree_gold_control.py`'s control.json). The text
#: view serves the flat diffusion and AR arms; A6 (WP-P6, `v5e_score.DV_CONTROL_PREFIX`) and A4 have their own.
CONTROL_DIRS: Mapping[str, tuple[str, str]] = {"l1seq": ("", "manifest.json"), "ar": ("", "manifest.json"),
                                               "dv": ("dv_", "manifest.json"), "tree": ("tree_", "control.json")}
#: WP-J's example pointer-knob values (doc/v6-gen1-implementation-2026-10-19.md §WP-J); NOT
#: pre-registered, recorded per job and in the note
PTR_TEMPERATURE = 1.5
PTR_SLOTS_MIN = 1
#: [S43f]'s headline parallel-confidence step budget (the bridge's `confidence/steps=32/T=0.7`)
PARALLEL_STEPS = 32
#: performance knobs outside the sampler signature (`v5e_score.SAMPLER_PERF_KNOBS`); the l1seq rate
#: below was measured with all three, so the jobs carry them
PERF_FLAGS = ("--compact", "--shared-memory", "--oom-halve")
GPU_ENV = ("PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True",)


@dataclass(frozen=True)
class Rate:
    """A MEASURED rate (X-043): `seconds` per `unit`, plus a fixed `load_s`, and where it came from."""

    seconds: float
    unit: str
    source: str
    load_s: float = 0.0

    def minutes(self, units: float, factor: float = 1.0) -> float:
        return round((self.seconds * units * factor + self.load_s) / 60.0, 1)


#: Measured on node1 (RTX 4090, card class ada-24g). The v6 pilot tier keeps v5e's geometry (Lt 1,024 /
#: Ly 512 / Lp 256 / H 1,024, rulings R16/R17), so the v5e checkpoints' rates are the measured source.
RATES: Mapping[str, Rate] = {
    "l1seq": Rate(0.6112, "candidate", "/data/scmd/data/tt_v1/draws/flat_ctl/seed1/epoch100/manifest.json "
                  "s_per_candidate 0.6112 (x066-ctl-s1, l1seq steps 512 + early exit, 1,000 x 160, wall "
                  "97,786 s; node1, ada-24g)", 120.0),
    # perf/draw-speed (doc/draw-speed-2026-11-02.md; queue 2026-11-03-node1-perf-draw-check, cc6e919): the
    # [S50b] pins' rates, each MEASURED on the same 40 stratified mathlib targets x 32 of A1's 1x checkpoint
    # (node1, torch 2.11). That sample read 0.8522 s/cand at the OLD code (tput-old) against l1seq's
    # campaign-scale 0.6112, so these rates are CONSERVATIVE for a full read (one batch per target there).
    "l1seq_bf16": Rate(0.2836, "candidate", "/data/scmd/scratch/v6/perf-draw/tput-new-bf16/manifest.json "
                       "s_per_candidate 0.2836 (l1seq --precision bf16, A1 1x, 40 stratified mathlib x 32, "
                       "torch 2.11, node1, ada-24g; the old code read 0.8522 on the same sample)", 120.0),
    "l1seq_abort": Rate(0.4774, "candidate", "/data/scmd/scratch/v6/perf-draw/tput-new-cap/manifest.json "
                        "s_per_candidate 0.4774 (l1seq --abort-after-step 256, fp32, A1 1x, 40 stratified "
                        "mathlib x 32, torch 2.11, node1, ada-24g; the old code read 0.8522 on the same "
                        "sample)", 120.0),
    "l1seq_bf16_abort": Rate(0.1807, "candidate", "/data/scmd/scratch/v6/perf-draw/tput-new-bf16-cap/"
                             "manifest.json s_per_candidate 0.1807 (l1seq bf16 + --abort-after-step 256, "
                             "[S50b]'s pins; A1 1x, 40 stratified mathlib x 32, torch 2.11, node1, ada-24g; "
                             "the old code read 0.8522 on the same sample)", 120.0),
    "parallel": Rate(0.151, "candidate", "/data/scmd/data/s43f_v1/draws/none/seed1/epoch100/manifest.json "
                     "s_per_candidate 0.151 (confidence steps 32, 1,000 x 160; node1, ada-24g)", 120.0),
    "tree": Rate(0.5689, "candidate", "/data/scmd/data/tt_v1/draws/tree/seed1/epoch100/manifest.json "
                 "s_per_candidate 0.5689 (x067-tree-s1, TreeSampler sequential, 1,000 x 160; node1, "
                 "ada-24g)", 120.0),
    # no ArSampler draw has been measured on a 40M checkpoint: ArSampler runs one decoder pass per
    # position with an exact <eos> exit, the loop l1seq runs, so l1seq's measured rate is the bound
    "ar": Rate(0.6112, "candidate", "l1seq's /data/scmd/data/tt_v1/draws/flat_ctl/seed1/epoch100 "
               "0.6112 s/cand (node1, ada-24g) as the bound: no ArSampler draw is measured, and it runs "
               "the same one-pass-per-position loop with an exact <eos> exit", 120.0),
    # DvSampler at steps = Ly commits one position a step. WP-P6 gave it an exact early exit (passed for
    # every A6 draw), but no DvSampler draw is measured at pilot scale with or without it: the measured
    # sequential draw WITHOUT early exit stays the source, as the UPPER BOUND it now is (on l1seq the
    # exit took 2.7737 to 0.6112 s/cand; the timeout is 3x the bound)
    "dv": Rate(2.7737, "candidate", "UPPER BOUND, no early exit: /data/scmd/data/x064_draws/m0-l1seq/seed1/"
               "manifest.json s_per_candidate 2.7737 (steps 512, one take a step, no early exit; 200 x 32; "
               "node1, ada-24g). A6 draws with --early-exit (WP-P6, exact), which stops each batch at its "
               "longest proof; no DvSampler draw is measured at pilot scale", 120.0),
    "verify": Rate(0.1576, "drawn candidate", "/data/scmd/pm/orch-s43h-verify-all.log: [S43h] init_shown "
                   "seed 2 epoch 100, 160,000 draws in 25,213 s, the slowest [S43h] verify (6 REPL "
                   "workers; node1)"),
    "print": Rate(0.115, "tree", "WP-I's v6a gold tree print + re-parse + verify, 1,502 trees in 172 s "
                  "(node1, 2026-10-20; doc/v6-gen1-implementation-2026-10-19.md §WP-I)", 60.0),
    "floor": Rate(0.6154, "target", "/data/scmd/data/s43f_v1/floor/floor.json wall_s 615.4 for 1,000 "
                  "targets x 15 tactics (node1)", 60.0),
    # WP-S1: the strata pass, measured on the v6b view (556,042 rows, five slices): 20.0 s compute,
    # max RSS 4.25 GB (node1, 2026-10-26, /data/scmd/scratch/v6/science/wp-s1/logs/strata_v6b.log)
    "strata": Rate(22.0, "job", "/data/scmd/scratch/v6/science/wp-s1/logs/strata_v6b.log: v5e-strata on "
                   "corpus_v6b_ml_view, five slices, 22.0 s wall, 4.25 GB max RSS (node1)", 60.0),
    # WP-S1 M6: four tactics where the default floor runs fifteen — [d] the default floor's measured
    # per-target rate scaled by 4/15 (per check), the same verifier and module loads
    "floor_refresh": Rate(0.6154 * 4 / 15, "target", "[d] /data/scmd/data/s43f_v1/floor/floor.json wall_s "
                          "615.4 for 1,000 targets x 15 tactics, scaled to the refreshed floor's 4 (node1)", 60.0),
    "control_draw": Rate(0.058, "target", "/data/scmd/data/s43f_v1/controls/none/gold/manifest.json "
                         "58 s for 1,000 targets (CPU, node1) + 120 s for the v6a release's bare_resolvers "
                         "pass (WP-M V10-batch: 102 s on a 3-target v6 control, node1)", 120.0),
    "control_verify": Rate(0.3622, "target", "/data/scmd/data/s43f_v1/controls/none/corrupt.verdicts.jsonl"
                           ".meta.json wall_s 362.2 for 1,000 targets x 4 near misses (node1)", 60.0),
    "ptr": Rate(34.0, "job", "/data/scmd/pm/orch-s43h-e16-ptr.log: s43h-init-shown-s1 v5e-ptr in 34 s "
                "(1,000 held-out rows; node1, ada-24g) + model load", 240.0),
    "score": Rate(6.0, "job", "/data/scmd/pm/orch-s43h-score.log: v5e-score [S43h] score-headline in 6 s "
                  "(node1, 2026-10-17)", 240.0),
}
#: The card classes a draw rate is known for, and the factor that carries an ada-24g rate there:
#: blackwell-16g measured 0.2427 s/cand on [S43f]'s parallel draws (s43f_v1/draws/top100/seed1/epoch50,
#: ws-rtx5080-top) against node1's 0.151 (s43f_v1/draws/none/seed1/epoch100), 1.61x [d].
CARD_FACTOR: Mapping[str, tuple[float, str]] = {
    "ada-24g": (1.0, "measured on this class"),
    "blackwell-16g": (1.61, "x 1.61 [d]: s43f_v1/draws/top100/seed1/epoch50 0.2427 s/cand (ws-rtx5080-top) "
                            "over s43f_v1/draws/none/seed1/epoch100 0.151 (node1), the parallel sampler"),
}
GPU_RATES = ("l1seq", "l1seq_bf16", "l1seq_abort", "l1seq_bf16_abort", "parallel", "tree", "ar", "dv",
             "ptr")


def _die(msg: str) -> SystemExit:
    return SystemExit(f"v6_draw_queue: {msg}")


@dataclass
class Plan:
    """Every resolved input; `build_jobs` reads nothing else."""

    label: str
    control: str
    tier: str
    kind: str                     # l1seq | tree | ar | dv
    seed: int
    endpoint: str
    stage: str
    draw_stage: str
    th: Mapping[str, Any]
    gates_arg: str
    config_arg: str
    sets: list[str]
    branch_sets: list[str]
    sched: Any
    epoch: int
    step: int
    run_id: str
    trunk_run: str
    ly: int
    host_id: str
    card: Any
    machine: Any
    runs_root: Path
    data_root: Path
    campaign: Path
    population_arg: str
    population: Mapping[str, Any]
    slices: list[tuple[str, int]]
    python: str
    bench_python: str
    cwd: str
    oracle: list[str]
    release: str
    ram_gb: float
    tree_sidecar: str
    x087: bool
    parallel: bool
    ptr16: bool
    #: `(slice, kind)` of the controls to emit (kind `gold` | `corrupt`), once per (VIEW, slice) — R11:
    #: the text view's (`controls/<slice>/{gold,corrupt}/`), A6's (WP-P6, `dv_{gold,corrupt}/`) and the
    #: tree view's (WP-P3, `tree_{gold,corrupt}/control.json`); an arm emits its own view's only
    text_controls: list[tuple[str, str]]
    dv_controls: list[tuple[str, str]]
    tree_controls: list[tuple[str, str]]
    floor_slices: list[str]
    #: WP-S1: the slices whose REFRESHED floor (M6) this queue emits, once each
    refresh_slices: list[str]
    #: WP-S1: the view's strata job (`(view dir, prefix)`), once per (campaign, view); None when on disk
    #: or already queued
    strata: tuple[str, str] | None
    #: WP-S1 M2: draw the C1 companion (`aux/c1/`)
    c1: bool
    bridge: tuple[str, str] | None
    r9: str
    verify_jobs: int
    draws_only: bool
    card_factor: tuple[float, str]
    ptr_temperature: float
    ptr_slots_min: int
    notes: list[str] = field(default_factory=list)
    #: WP-S3: `v5e-verify --packing` for the read's verify jobs. `heavy` is the default since 2026-10-27
    #: (E1 and E2: verdict-identical to the campaigns' verifications, byte-identical files, no rise in
    #: timeouts; 1.88x / 1.48x faster); `module`, the old plan, adds no flag
    verify_packing: str = "heavy"
    #: WP-S4: `v5e-verify --bisect`. `shared` is the default since 2026-10-27 (E3: verdict-identical to the
    #: campaign on a hang, a cumulative timeout and a signal-9 kill, byte-identical files, no rise in
    #: unverified or timeouts); `sequential`, the old narrowing, adds no flag
    verify_bisect: str = "shared"
    #: WP-S4 (ii): `v5e-verify --bisect-arity`, 16 by default with `shared` (E3: 1.83x; shared at arity 2
    #: pays two failing calls per level and ran 0.93x); 2 adds no flag
    verify_bisect_arity: int = 16
    #: one queue file per GPU job (`--split-jobs`): under `draw_card_unit = "job"` each can go to its
    #: own rented card (the maintainer, 2026-11-01)
    split_jobs: bool = False
    #: `--batch`: the draws' batch when it overrides the stanza's `draw_batch` (0 = the stanza's). A
    #: PERFORMANCE knob (`v5e_score.SAMPLER_PERF_KNOBS`): the distribution a draw samples does not depend
    #: on it, the draws themselves do (the generator is consumed per batch shape), so a re-draw at
    #: another batch is another draw, never a reproduction. The maintainer, 2026-11-01: "the general
    #: precision of our experiment is not at the byte for byte scale".
    batch: int = 0

    @property
    def identity(self) -> str:
        """The `draw_identity` a v5e-draw on this card records (`v5e_draw.draw_identity`)."""
        return f"{self.machine.hostname}|cuda|{self.card.gpu_name}"

    def branch_flags(self) -> list[str]:
        """`--set` pairs of the 1x branch's overrides (empty at 3x): its config IS the branch's."""
        return [x for s in self.branch_sets for x in ("--set", s)]


# ══ resolution ═══════════════════════════════════════════════════════════════════════════════════
def _arg_path(p: str | Path, cwd: str) -> str:
    """A path as the job's argv carries it: relative to the job's `cwd` when under it (a frozen
    checkout re-runs it byte for byte), absolute otherwise."""
    q = Path(p)
    if not q.is_absolute():
        return str(q)
    try:
        return str(q.relative_to(cwd))
    except ValueError:
        pass
    # a REMOTE --cwd (another machine's frozen checkout, absent here): `_local` found the file in THIS
    # checkout, so the job reads it at the same place in its own (2026-10-31: ws-rtx4090's queues carried
    # node1's /home/maxbrain/... config paths, which do not exist there)
    if not Path(cwd).exists():
        try:
            return str(q.relative_to(REPO))
        except ValueError:
            pass
    return str(q)


def _local(p: str | Path, cwd: str) -> Path:
    q = Path(p)
    if q.is_absolute():
        return q
    for base in (Path(cwd), REPO):
        if (base / q).exists():
            return base / q
    return Path(cwd) / q


def sampler_kind(spec: Any, model_cfg: Any) -> str:
    """The arm's sampler, from what the checkpoint IS — never a flag (`v5e_cli.check_sampler_arm`
    refuses a mismatch a load later; this refuses nothing, it derives)."""
    if str(spec.arm) == "ar":
        return "ar"
    if bool(getattr(model_cfg, "dv", False)):
        return "dv"
    if bool(getattr(model_cfg, "tree", False)):
        return "tree"
    return "l1seq"


def check_r19(spec: Any, sched: Any, where: str) -> None:
    """The config's own schedule is R19's, or its endpoint checkpoints never exist."""
    opt = spec.resolved.get("optim") or {}
    have = {"ckpt.every_steps": spec.ckpt_every_steps, "run.epochs": spec.epochs,
            "optim.schedule_total_steps": opt.get("schedule_total_steps"),
            "optim.decay_frac": opt.get("decay_frac")}
    want = {"ckpt.every_steps": sched.spe, "run.epochs": sched.e3,
            "optim.schedule_total_steps": sched.read_3x, "optim.decay_frac": sched.decay_frac}
    bad = [f"{k} {have[k]} (R19: {want[k]})" for k in want
           if not (have[k] is not None and math.isclose(float(have[k]), float(want[k]), rel_tol=1e-12))]
    if bad:
        raise _die(f"{where} is not on R19's whole-epoch schedule (epoch_schedule({sched.n_examples}, "
                   f"{sched.batch}): spe {sched.spe}, E1 {sched.e1}, E3 {sched.e3}): " + ", ".join(bad)
                   + " — its endpoint checkpoints would never be written (WP-P1 moves the v6 configs)")


def _gates(path: Path, stage: str) -> Mapping[str, Any]:
    from scmd.report.queries import load_gates, thresholds
    if not path.is_file():
        raise _die(f"--gates {path}: no such file")
    th = thresholds(load_gates(path), stage)
    if not th:
        raise _die(f"no [{stage}.thresholds] in {path}: name the stanza this endpoint is scored "
                   "against with --stage (the 3x read is WP-P1's [S50b])")
    return th


def _check_draw_stage(cwd: str, draw_stage: str, machine: Any) -> Path:
    from scmd.report.queries import load_gates, thresholds
    gp = Path(cwd) / "config" / "gates.toml"
    if not gp.is_file():
        gp = REPO / "config" / "gates.toml"
    th = thresholds(load_gates(gp), draw_stage)
    if not th:
        raise _die(f"no [{draw_stage}.thresholds] in config/gates.toml ({gp}): v5e-draw and v5e-ptr read "
                   f"`draw_hosts` from the SIGNED file's --stage stanza and refuse without one. Until "
                   f"the stanza is signed into config/gates.toml, pass --draw-stage S43f (its draw_hosts "
                   f"carry node1) — the note records it")
    # `v5e_cli._device`'s rule: a stanza with no draw_hosts means node1 alone
    hosts = [str(h) for h in (th.get("draw_hosts") or ("node1",))]
    if machine.hostname not in hosts:
        raise _die(f"[{draw_stage}.thresholds].draw_hosts {hosts} (config/gates.toml) does not carry "
                   f"{machine.hostname!r}: v5e-draw would refuse CUDA there (GAP-M7-008)")
    return gp


class Queued(NamedTuple):
    """One job already written to a queue file in `--out-dir`: its file's card and its `--out`/`--run`
    (a `v5e-strata` job, which names no `--out`, is recorded by its `strata_out` key instead)."""

    host: str
    cvd: str
    out: str
    run: str


def strata_out(campaign: str | Path, prefix: str) -> str:
    """The key a view's strata job is queued under (`v5e-strata --campaign C --prefix P`): what it
    writes, `<campaign>/strata/<prefix>*.json`."""
    return f"{campaign}/strata/{prefix}*"


def _queued(out_dir: Path) -> list[Queued]:
    """Every job of every queue file in `out_dir` that names an `--out` (or is a `v5e-strata` job)."""
    got = []
    for p in sorted(out_dir.glob("*.toml")) if out_dir.is_dir() else []:
        try:
            q = tomllib.loads(p.read_text("utf-8"))
        except (tomllib.TOMLDecodeError, OSError):
            continue
        for j in q.get("job", []):
            a = [str(x) for x in j.get("argv", [])]
            flag = {x: a[i + 1] for i, x in enumerate(a[:-1]) if x in ("--out", "--run", "--campaign", "--prefix")}
            if "v5e-strata" in a and "--campaign" in flag:
                flag["--out"] = strata_out(flag["--campaign"], flag.get("--prefix", ""))
            if "--out" in flag:
                got.append(Queued(str(q.get("host_id", "")), str(q.get("cuda_visible_devices", "")),
                                  flag["--out"], flag.get("--run", "")))
    return got


def _group_label(rel: str) -> str:
    """The arm label a draw directory belongs to: its first path component, before any `+<ablation>`."""
    return rel.split("/", 1)[0].split("+", 1)[0]


def card_unit(th: Mapping[str, Any]) -> str:
    """The stanza's `draw_card_unit` ("group" when absent; v5e_score.CARD_UNITS), refused when unknown."""
    unit = str(th.get("draw_card_unit") or "group")
    if unit not in ("group", "arm", "job"):
        raise _die(f"draw_card_unit {unit!r} is not 'group', 'arm' or 'job' (v5e_score.CARD_UNITS)")
    return unit


def check_job_outs(plan: Plan, gpu: Sequence[Mapping[str, Any]], out_dir: Path) -> None:
    """`draw_card_unit = "job"`: a GPU job's `--out` already queued in `out_dir` for ANOTHER card is
    refused — the same job on two cards is GAP-M7-008's case, a new sample and not a replication."""
    if card_unit(plan.th) != "job":
        return
    outs = {j["argv"][j["argv"].index("--out") + 1] for j in gpu if "--out" in j["argv"]}
    for o in sorted(outs):
        m = Path(o) / "manifest.json"
        if m.is_file():
            try:
                ident = json.loads(m.read_text("utf-8")).get("draw_identity")
            except (OSError, json.JSONDecodeError):
                ident = None
            raise _die(f"GAP-M7-008: {o} is already drawn (on {ident}); a draw job is written once, and "
                       "re-drawing it on another card is a new sample, not a replication")
    mine = plan.card.cuda_visible_devices
    for q in _queued(out_dir):
        if q.out in outs and (q.host != plan.host_id or q.cvd != mine):
            raise _die(f"GAP-M7-008: {q.out} is already queued in {out_dir} for host_id {q.host!r}; a draw "
                       f"job is one card's, and this queue would draw it on {plan.host_id!r}")


def _out_label(out: str, camp: str) -> str:
    """The arm label a queued job's `--out` draws for: under `draws/` or `trees/`, or an aux
    companion's `aux/<name>/draws/`; '' for anything else (controls, floors, strata, scores)."""
    rel = out[len(camp) + 1:] if out.startswith(camp + "/") else ""
    for pre in ("draws/", "trees/"):
        if rel.startswith(pre):
            return _group_label(rel[len(pre):])
    parts = rel.split("/")
    if len(parts) > 3 and parts[0] == "aux" and parts[2] == "draws":
        return _group_label("/".join(parts[3:]))
    return ""


def check_one_card(plan: Plan, out_dir: Path) -> None:
    """Two things a (checkpoint epoch, seed) group must be, checked against the campaign's existing
    manifests and the queue files already in `out_dir`:
      * ONE card's (GAP-M7-008) — under `draw_card_unit = "group"` (absent: every stanza before
        2026-10-31) the group spans every arm of the campaign; under `"arm"` (the maintainer,
        2026-10-31, read under the 2026-09-23 ruling, doc/fleet.md) only THIS arm's draws at the
        group — headline, ablations, aux companions — must be one card's, since GAP-M7-008 measured
        one model at one seed; other arms may sit on other cards, and v5e-score states the host term;
      * ONE run's per arm label: the scorer's per-target column is `<label>.seed<s>.e<epoch>`, so the
        trunk's own epoch-E1 checkpoint drawn beside the 1x branch's (both `e29`) is a collision the
        scorer refuses (WP-P1, 2026-10-25) — refused here, before a card-day is spent on it."""
    group = f"/seed{plan.seed}/epoch{plan.epoch}/"
    camp = str(plan.campaign)
    unit = card_unit(plan.th)
    per_arm = unit == "arm"
    # "job" (the maintainer, 2026-11-01): no card check here — one draw job is one card's, checked
    # against the BUILT jobs' `--out`s in `check_job_outs`; the one-run-per-(arm, epoch, seed) check
    # below still binds, whatever the unit
    per_job = unit == "job"
    roots = [p for p in (plan.campaign / "draws", plan.campaign / "trees") if p.is_dir()]
    roots += sorted(p for p in (plan.campaign / "aux").glob("*/draws")) if (plan.campaign / "aux").is_dir() else []

    def collide(where: str, run: str) -> SystemExit:
        return _die(f"{where} draws arm {plan.label} seed {plan.seed} at epoch {plan.epoch} from run {run!r}; this "
                    f"endpoint reads run {plan.run_id!r} at the same epoch. The per-target column "
                    f"{plan.label}.seed{plan.seed}.e{plan.epoch} is one checkpoint's: the trunk's own epoch-"
                    f"{plan.sched.e1} checkpoint is never drawn beside the 1x branch's")

    for root in roots:
        for m in sorted(root.rglob("manifest.json")):
            rel = m.relative_to(root).as_posix()
            if group not in f"/{rel}":
                continue
            try:
                man = json.loads(m.read_text("utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            ident = man.get("draw_identity")
            if ident and str(ident) != plan.identity and not per_job and \
                    (not per_arm or _group_label(rel) == plan.label):
                raise _die(f"GAP-M7-008: {m.parent} (seed {plan.seed}, epoch {plan.epoch}) was drawn on "
                           f"{ident}; this queue draws the same {'arm at the same ' if per_arm else ''}group on "
                           f"{plan.identity}. A (checkpoint epoch, seed) group's draws "
                           f"{'of one arm ' if per_arm else ''}are one card's: emit for that card")
            run = str((man.get("checkpoint") or {}).get("run") or "")
            if _group_label(rel) == plan.label and run and run != plan.run_id:
                raise collide(str(m.parent), run)
    mine = plan.card.cuda_visible_devices
    prefixes = [str(r) + "/" for r in (plan.campaign / "draws", plan.campaign / "trees")]
    for q in _queued(out_dir):
        if not (q.out.startswith(camp + "/") and group in q.out and "/controls/" not in q.out):
            continue
        if (q.host != plan.host_id or q.cvd != mine) and not per_job and \
                (not per_arm or _out_label(q.out, camp) == plan.label):
            raise _die(f"GAP-M7-008: {q.out} (seed {plan.seed}, epoch {plan.epoch}) is already queued in "
                       f"{out_dir} for host_id {q.host!r} / CUDA_VISIBLE_DEVICES {q.cvd!r}; this queue is for "
                       f"{plan.host_id!r} / {mine!r}. A (checkpoint epoch, seed) group"
                       + ("'s arm is one card's" if per_arm else " is one card's"))
        for pre in prefixes:
            if q.out.startswith(pre) and _group_label(q.out[len(pre):]) == plan.label and \
                    q.run and q.run != plan.run_id:
                raise collide(f"a queued job ({q.out})", q.run)


def _absent(marker: Path, out: Path, out_dir: Path) -> bool:
    """Neither written (`marker`, the file its job writes last) nor queued (a job in `out_dir` whose
    `--out` is `out`): the once-per-view / once-per-population jobs are emitted only then."""
    if marker.exists():
        return False
    return not any(q.out == str(out) for q in _queued(out_dir))


#: The `machine.hostname` of a rented card: never a real hostname (a rented container's is a random
#: id), and exactly the `draw_hosts` entry that admits the role — so every draw_hosts check below admits
#: a rented card iff the stanza names `role:rented-gpu` (the maintainer, 2026-11-01).
RENTED_HOSTNAME = "role:rented-gpu"


def _rented_card(host: str, exc: Exception) -> tuple[Any, Any]:
    """A card the fleet does not list: admitted only if its host config is `role = "rented-gpu"`
    (ephemeral; `scmd.common.paths.HostConfig.is_gpu_host`). Its class comes from the config's
    card name, the same mapping v5e-score states a host term by (`v5e_score.card_class`)."""
    from types import SimpleNamespace

    from scmd.eval.v5e_score import card_class

    try:
        hcfg = load_host_config(host)
    except Exception:  # noqa: BLE001 — the fleet's refusal is the one worth showing
        raise _die(f"--host {host}: {exc}") from exc
    if hcfg.role != "rented-gpu":
        raise _die(f"--host {host}: {exc}")
    cls = card_class(f"{host}|cuda|{hcfg.gpu.name}")
    if cls not in CARD_FACTOR:
        raise _die(f"--host {host}: rented card {hcfg.gpu.name!r} is class {cls!r}, which has no measured "
                   f"draw rate (known: {sorted(CARD_FACTOR)})")
    card = SimpleNamespace(host_id=host, perf_class=cls, cuda_visible_devices="", gpu_name=hcfg.gpu.name)
    machine = SimpleNamespace(name=host, hostname=RENTED_HOSTNAME, repo_dir="", remote_python="",
                              lean=False)
    return card, machine


def resolve(a: argparse.Namespace) -> Plan:
    from scmd.bench.fleet import FleetError, load_fleet
    from scmd.common.schemas import V6_SLICES
    from scmd.model.scmd import TIERS
    from scmd.train.loop import epoch_schedule
    from scmd.train.run import RunSpec

    try:
        fleet = load_fleet()
        card = fleet.card(a.host)
        machine = fleet.machine_of(a.host)
    except FleetError as exc:
        card, machine = _rented_card(a.host, exc)
    try:
        hcfg = load_host_config(a.host)
    except Exception as exc:  # HostConfigMissing and friends: a named refusal either way
        raise _die(f"--host {a.host}: {exc}") from exc
    if not float(hcfg.ram_gb or 0.0) > MIN_HOST_RAM_GB:
        raise _die(f"--host {a.host}: config/hosts/{a.host}.toml says ram_gb = {hcfg.ram_gb}; a v6 draw needs "
                   f"more than {MIN_HOST_RAM_GB:g} GB of host RAM (WP-M V10-g01: the release's "
                   "bare_resolvers pass holds every ok text row; a 4-target --gold job died at 14 GB)")
    factor = CARD_FACTOR.get(card.perf_class)
    if factor is None:
        raise _die(f"--host {a.host}: card class {card.perf_class!r} has no measured draw rate "
                   f"(known: {sorted(CARD_FACTOR)}); its expected_minutes would be a design estimate (X-043)")
    if machine.hostname == RENTED_HOSTNAME and not (a.cwd and a.python):
        raise _die(f"--host {a.host} is a rented card (no fleet entry): name the checkout the jobs run "
                   "from on that box (--cwd) and its interpreter (--python)")
    here = socket.gethostname() == machine.hostname
    cwd = str(Path(a.cwd).resolve()) if a.cwd else (str(REPO) if here else machine.repo_dir)
    python = a.python or machine.remote_python
    bench_python = a.bench_python or machine.remote_python

    cfg_path = Path(a.config)
    sets = [f"seed={int(a.seed)}", *a.set]
    spec = RunSpec.load(_local(cfg_path, cwd), sets)
    model_cfg = TIERS.get(spec.model_tier)
    if model_cfg is None:
        raise _die(f"--config {a.config}: model tier {spec.model_tier!r} is not in scmd.model.scmd.TIERS")
    kind = sampler_kind(spec, model_cfg)
    view_id = str((spec.resolved.get("data") or {}).get("view_id") or "")
    if view_id.startswith("placeholder"):
        raise _die(f"--config {a.config}: data.view_id is {view_id!r} — the arm's view is not built "
                   "(A6: the cst2k_v6dv fit and its view build), so there is nothing to draw on")
    sched = epoch_schedule(int(spec.n_examples), int(spec.micro_batch) * int(spec.accum_steps))
    check_r19(spec, sched, f"--config {a.config}")

    stage = a.stage or DEFAULT_STAGE[a.endpoint]
    gates_path = _local(a.gates, cwd)
    th = _gates(gates_path, stage)
    abt = {str(k): str(v) for k, v in (th.get("arms_by_tier") or {}).items()}
    label = abt.get(spec.tier)
    notes: list[str] = []
    if a.label:
        if label is not None and label != a.label:
            raise _die(f"--label {a.label}: [{stage}].arms_by_tier names run tier {spec.tier!r} {label!r}")
        if label is None:
            notes.append(f"run tier {spec.tier!r} is NOT in [{stage}].arms_by_tier; drawn as {a.label!r}, but "
                         "v5e-score's label_jobs refuses its jobs until the stanza names the tier")
        label = a.label
    if label is None:
        raise _die(f"run tier {spec.tier!r} is not in [{stage}].arms_by_tier {sorted(abt)}: the scorer would "
                   "refuse its jobs (label_jobs). Pass --label to draw it anyway (recorded in the note)")
    control = abt.get(str(th.get("control_tier") or ""), "")
    tree_sidecar = ""
    if kind == "tree":
        # the sidecar the run TRAINED with (`data.tree_sidecar`, resolved as training resolves it); a
        # different `--tree-sidecar` is refused, since v5e-draw would then grow another vocabulary
        from scmd.train.tree import TreeError, sidecar_dir
        try:
            trained = str(sidecar_dir(hcfg, spec))
        except TreeError as exc:
            raise _die(f"--config {a.config}: {exc}") from exc
        if a.tree_sidecar and str(Path(a.tree_sidecar)) != trained:
            raise _die(f"--tree-sidecar {a.tree_sidecar} is not the sidecar the run trained with "
                       f"({trained}, data.tree_sidecar): a tree is drawn and printed with its run's vocabulary")
        tree_sidecar = trained
        pol = th.get("tree_sampler_policy")
        if pol is not None and str(pol) != "sequential":
            raise _die(f"[{stage}].tree_sampler_policy is {pol!r}; R22 / V13-02 pins the launcher's to "
                       "'sequential' and the scorer refuses another, so the two must agree")
    elif a.tree_sidecar:
        raise _die(f"--tree-sidecar on a {kind} arm: only a tree arm reads a sidecar")
    ly = int(model_cfg.ly)
    if kind in ("l1seq", "dv") and th.get("sampler_steps") is not None and int(th["sampler_steps"]) != ly:
        raise _die(f"[{stage}].sampler_steps {th['sampler_steps']} is not the model's Ly {ly}: an l1seq "
                   "draw is sequential only at steps >= Ly (R22 / V10-02 A)")
    hosts = [str(h) for h in (th.get("draw_hosts") or ())]
    if hosts and machine.hostname not in hosts:
        raise _die(f"[{stage}].draw_hosts {hosts} does not carry {machine.hostname!r}: the scorer's "
                   "draw_host row would leave every arm UNREAD")
    draw_stage = a.draw_stage or stage
    gp = _check_draw_stage(cwd, draw_stage, machine)
    if draw_stage != stage:
        notes.append(f"draws and v5e-ptr run under --stage {draw_stage} ({gp}): its draw_hosts gate CUDA; "
                     f"[{stage}] is scored from --gates {a.gates}")

    pop_path = _local(a.population, cwd)
    pop = json.loads(pop_path.read_text("utf-8"))
    entries = pop.get("populations") or {}
    shas = {str(k): str(v) for k, v in (th.get("populations_sha") or {}).items()}
    for sl in V6_SLICES:
        e = entries.get(sl)
        if e is None:
            raise _die(f"--population {a.population} has no {sl!r} entry (v5e-population --slices)")
        if shas.get(sl) and shas[sl] != e.get("names_sha256"):
            raise _die(f"--population {a.population}: {sl} names_sha256 {str(e.get('names_sha256'))[:16]} is "
                       f"not [{stage}].populations_sha.{sl} {shas[sl][:16]}: the scorer reads only the pinned one")
        if view_id and e.get("view_id") and e["view_id"] != view_id:
            notes.append(f"population {sl} was drawn on view {str(e['view_id'])[:12]}, the arm's view is "
                         f"{view_id[:12]}: v5e-draw carries it only if the rule re-draws the same names")
    primary = str(th.get("primary_slice") or "mathlib")
    n_head = int(th["draws_per_target"])
    n_other = int(th.get("draws_per_target_other_slices", n_head))
    if a.endpoint == "1x":
        slices = [(primary, n_head)]
    else:
        slices = [(primary, n_head)] + [(s, n_head if kind == "ar" else n_other)
                                         for s in V6_SLICES if s != primary]

    x087 = {"auto": label == control, "yes": True, "no": False}[a.x087]
    if x087 and label != control:
        raise _die(f"X-087 reads the CONTROL arm's checkpoints ({control!r}, [{stage}].control_tier); "
                   f"this arm is {label!r}")
    if x087 and kind != "l1seq":
        raise _die(f"X-087's draws are the flat headline sampler plus one knob; a {kind} arm has none")
    # WP-P6: every arm draws into ONE campaign — the scorer pairs arms inside one, and a6 is in the S50
    # Holm family. R11's per-(view, slice) controls live side by side in it: the text view's in
    # `controls/<slice>/{gold,corrupt}/`, A6's in `dv_{gold,corrupt}/`, the tree view's in
    # `tree_{gold,corrupt}/` (WP-P5 had put A6 in a campaign of its own, where nothing could pair it)
    campaign = Path(a.campaign) if a.campaign else Path(hcfg.data_root) / "data" / CAMPAIGN_DIR
    out_dir = Path(a.out_dir)
    trunk = str(a.run)
    run_id = (a.run_1x or f"{trunk}-cd1x") if a.endpoint == "1x" else trunk
    epoch, step = (sched.e1, sched.read_1x) if a.endpoint == "1x" else (sched.e3, sched.read_3x)

    def once(flag: str, marker: Path, out: Path) -> bool:
        return flag == "yes" or (flag == "auto" and _absent(marker, out, out_dir))

    drawn = [s for s, _n in slices]
    # R11: controls are per (VIEW, slice) and each view's sit in their own sub-directory of
    # `controls/<slice>/` (`CONTROL_DIRS`); an arm emits its OWN view's, once per (slice, kind). One
    # already on disk is skipped only when it IS this arm's view's: a control recorded on another view
    # is refused by name (the text controls did this for `gold/` alone; WP-P6 checks both kinds, A6's
    # and — WP-P3's note — the tree view's, which the launcher used to skip and leave to the scorer)
    cdir, marker = CONTROL_DIRS[kind]
    for s in drawn:
        for k in ("gold", "corrupt"):
            m = campaign / "controls" / s / f"{cdir}{k}" / marker
            if not m.is_file():
                continue
            try:
                have = json.loads(m.read_text("utf-8")).get("view_id")
            except (OSError, json.JSONDecodeError) as exc:
                raise _die(f"R11: {m} cannot be read ({exc}); a control on disk is skipped only once its "
                           "view is known to be this arm's") from exc
            if have and view_id and have != view_id:
                raise _die(f"R11: {m.parent} holds view {str(have)[:12]}'s {cdir}{k} control; this arm's "
                           f"view is {view_id[:12]} — controls are per (view, slice), and another view's "
                           "never stands in: remove it, or draw into another --campaign")
    controls = [(s, k) for s in drawn for k in ("gold", "corrupt") if once(
        a.controls, campaign / "controls" / s / f"{cdir}{k}" / marker, campaign / "controls" / s / f"{cdir}{k}")]
    text_controls = controls if kind in ("l1seq", "ar") else []
    dv_controls = controls if kind == "dv" else []
    tree_controls = controls if kind == "tree" else []
    floor_slices = [s for s in drawn if once(a.floor, campaign / "floor" / s / "floor.json",
                                             campaign / "floor" / s)]
    # WP-S1 (the measurement contract): M6's refreshed floor per drawn slice, and the VIEW's strata
    # (one pass writes every slice of the fixture), each once — on disk or queued, it is not re-emitted
    from scmd.eval.strata import strata_path
    refresh_slices = [s for s in drawn if once(a.floor, campaign / "floor" / s / "refresh" / "floor.json",
                                               campaign / "floor" / s / "refresh")]
    sprefix = "dv_" if kind == "dv" else ""
    view_dir = Path(hcfg.shard_root) / str(spec.shard)
    strata = None
    if once(a.strata, strata_path(campaign, primary, sprefix), Path(strata_out(campaign, sprefix))):
        strata = (str(view_dir), sprefix)
    notes.append(f"MEASUREMENT CONTRACT (WP-S1): --record-ids on every {kind} draw"
                 + (" (a tree records its tree)" if kind == "tree" else "")
                 + f"; strata of view {view_dir.name} ({'strata/' + sprefix + '<slice>.json'}) "
                 + ("emitted" if strata else "already on disk or queued")
                 + f"; refreshed floors (floor/<slice>/refresh/) for {refresh_slices or 'none (on disk or queued)'}"
                 + f"; M2 companion {a.m2_companion!r}"
                 + ("" if kind == "l1seq" else f" (none: a {kind} arm has no ConfidenceSampler companion)"))
    if kind == "l1seq" and _speed_flags(th):
        notes.append(f"perf/draw-speed (Leo's ruling 2026-11-02): the stanza pins "
                     f"{' '.join(_speed_flags(th))} on the l1seq jobs — a capped draw's aborted rows "
                     "are counted failures (decode_error aborted_at_step_P, never verified), and M4 "
                     f"reports them as `aborted`; durations use the measured `{_l1seq_rate(th)}` rate")
    ptr_out = campaign / "ptr" / f"{label}.seed{int(a.seed)}.json"
    ptr16 = once(a.ptr16, ptr_out, ptr_out)
    bridge = None
    if not a.no_bridge:
        bp = Path(a.bridge_reference or _bridge_default(th))
        if not bp.is_file():
            raise _die(f"--bridge-reference {bp}: no such file (pass --no-bridge to score without the "
                       "bridge rows, which leaves every arm UNREAD under the stanza's bridge rule)")
        sig = a.bridge_reference_sampler
        meta = Path(str(bp) + ".meta.json")
        if not sig and meta.is_file():
            sig = str(json.loads(meta.read_text("utf-8")).get("sampler") or "")
        if not sig:
            raise _die(f"--bridge-reference {bp}: name its sampler (--bridge-reference-sampler)")
        bridge = (str(bp), sig)
    else:
        notes.append("NO BRIDGE: the scores carry no --bridge-reference, so under the stanza's bridge "
                     "rule every arm is UNREAD until a re-score names one")
    if a.draws_only:
        notes.append("--draws-only: no verify queue; verification (and print, floor, score) is owed on a "
                     "Lean host after the draws are pulled")
    elif not machine.lean:
        raise _die(f"--host {a.host}: machine {machine.name} has no Lean (fleet lean = false), so its "
                   "verify queue cannot run there; pass --draws-only and verify on a Lean host")
    oracle = ["--release", a.release, *(["--database-id", a.database_id] if a.database_id else []),
              "--scmd-bench", a.scmd_bench, "--spec", a.spec, "--python", bench_python]
    return Plan(label=label, control=control, tier=spec.tier, kind=kind, seed=int(a.seed),
                endpoint=a.endpoint, stage=stage, draw_stage=draw_stage, th=th,
                gates_arg=_arg_path(gates_path, cwd), config_arg=_arg_path(_local(cfg_path, cwd), cwd),
                sets=sets, branch_sets=sched.branch_overrides() if a.endpoint == "1x" else [],
                sched=sched, epoch=epoch, step=step, run_id=run_id, trunk_run=trunk, ly=ly,
                host_id=a.host, card=card, machine=machine, runs_root=Path(hcfg.data_root) / "runs",
                data_root=Path(hcfg.data_root),
                release=a.release, ram_gb=float(hcfg.ram_gb),
                campaign=campaign, population_arg=_arg_path(pop_path, cwd), population=pop,
                slices=slices, python=python, bench_python=bench_python, cwd=cwd, oracle=oracle,
                tree_sidecar=tree_sidecar, x087=x087,
                parallel=(kind == "l1seq" and a.parallel_companion == "yes"
                          and a.m2_companion in ("parallel", "both")), ptr16=ptr16,
                text_controls=text_controls, dv_controls=dv_controls, tree_controls=tree_controls,
                floor_slices=floor_slices, refresh_slices=refresh_slices, strata=strata,
                c1=(kind == "l1seq" and a.m2_companion in ("c1", "both")),
                bridge=bridge, r9=a.r9,
                verify_jobs=int(a.verify_jobs), draws_only=bool(a.draws_only), card_factor=factor,
                ptr_temperature=float(a.ptr_temperature), ptr_slots_min=int(a.ptr_slots_min), notes=notes,
                verify_packing=str(a.verify_packing), verify_bisect=str(a.verify_bisect),
                verify_bisect_arity=int(a.verify_bisect_arity), split_jobs=bool(a.split_jobs),
                batch=int(a.batch or 0))


# ══ jobs ═════════════════════════════════════════════════════════════════════════════════════════
def _packing(p: Plan) -> list[str]:
    """WP-S3/WP-S4: `--packing` / `--bisect` / `--bisect-arity` on a verify job, each omitted when it is
    `v5e-verify`'s own default (`module`, `sequential`, 2). The launcher's packing default is `heavy`
    since 2026-10-27, so its jobs carry `--packing heavy`."""
    return (([] if p.verify_packing == "module" else ["--packing", p.verify_packing])
            + ([] if p.verify_bisect == "sequential" else ["--bisect", p.verify_bisect])
            + ([] if p.verify_bisect_arity == 2 else ["--bisect-arity", str(p.verify_bisect_arity)]))


def _job(p: Plan, jid: str, title: str, argv: list[str], *, gpu: bool, rate: str, units: float,
         guard: str = "", after: Sequence[str] = (), note: str = "") -> dict[str, Any]:
    r = RATES[rate]
    f, why = p.card_factor if rate in GPU_RATES else (1.0, "")
    mins = max(0.1, r.minutes(units, f))
    src = f"{r.source}; {units:g} {r.unit}(s) x {r.seconds:g} s" + (f" {why}" if f != 1.0 else "") + \
        (f" + {r.load_s:g} s load" if r.load_s else "")
    if rate == "l1seq" and ("--precision" in argv or "--abort-after-step" in argv):
        # X-043: a bf16 / capped job on the plain l1seq rate (its stanza's pins were not read): that rate
        # is an UPPER BOUND, since both knobs only shorten a draw
        src += " — UPPER BOUND: the fp32 uncapped l1seq rate; this job draws bf16 and/or capped"
    env = ("/usr/bin/env", "PYTHONNOUSERSITE=1", *(GPU_ENV if gpu else ()),
           # a rented card's hostname resolves no config: the job names its host config itself
           *((f"SCMD_HOST={p.host_id}",) if p.machine.hostname == RENTED_HOSTNAME else ()))
    j = {"id": jid, "title": title, "needs_gpu": gpu, "on_fail": "continue", "cwd": p.cwd,
         "expected_minutes": mins, "expected_minutes_source": src,
         "timeout_s": int(max(MIN_TIMEOUT_S, math.ceil(TIMEOUT_MARGIN * mins * 60))),
         "argv": [*env, *argv]}
    if guard:
        j["guard"] = guard
    if after:
        j["after"] = list(after)
    if note:
        j["note"] = note
    return j


def _ckpt_done(p: Plan, run: str, step: int) -> str:
    from scmd.train import ckpt as ckpt_mod
    return "file_exists:" + str(ckpt_mod.stem_for(p.runs_root / run / "ckpt", step)) + ckpt_mod.DONE_SUFFIX


def _n_targets(p: Plan, sl: str) -> int:
    return len(p.population["populations"][sl]["names"])


def _caps(sl: str) -> list[str]:
    from scmd.lean.v5e_verify import FAMILY_CAPS
    c, h, s = FAMILY_CAPS[sl]
    return ["--cap-gb", str(c), "--heavy-cap-gb", str(h), "--slice-cap-gb", str(s)]


def _sampler_flags(p: Plan, variant: str) -> list[str]:
    th = p.th
    if variant == "parallel":
        return ["--sampler", "confidence", "--steps", str(PARALLEL_STEPS),
                "--temperature", f"{float(th['sampler_temperature']):g}"]
    if variant == "c1":
        # WP-S1 M2: C1 (`scmd.eval.variants` C1_quota_over_eligible) — the parallel companion's sampler
        # with the quota over the eligible domain
        return ["--sampler", "confidence", "--steps", str(PARALLEL_STEPS),
                "--temperature", f"{float(th['sampler_temperature']):g}", "--schedule-domain", "eligible"]
    t = ["--temperature", f"{float(th['sampler_temperature']):g}"]
    if p.kind == "tree":
        return ["--sampler", "tree", "--tree-sidecar", p.tree_sidecar, "--tree-policy", "sequential", *t,
                "--oom-halve"]
    if p.kind == "ar":
        return ["--sampler", "ar", *t, "--oom-halve"]
    if p.kind == "dv":
        # WP-P6: DvSampler's exact early exit (`DvSamplerConfig.early_exit`, exact at steps >= Ly)
        # --oom-halve as every other arm draws (the DV path's rule since 2026-11-14, `draw_target_dv`)
        return ["--sampler", "dv", "--syntax", str(th.get("sampler_syntax", "l1")), "--steps", str(p.ly), *t,
                "--early-exit", "--oom-halve"]
    flags = ["--sampler", "confidence", "--syntax", str(th["sampler_syntax"]),
             "--max-take-per-step", str(int(th["sampler_max_take_per_step"])), "--steps", str(p.ly), *t]
    if bool(th.get("sampler_early_exit")):
        flags.append("--early-exit")
    return [*flags, *_speed_flags(th), *PERF_FLAGS]


def _bridge_default(th: dict[str, Any]) -> str:
    """The bridge reference a stanza reads by default: the one drawn under its own l1seq pins."""
    return BRIDGE_REFERENCE_FAST if _speed_flags(th) else BRIDGE_REFERENCE


def _l1seq_rate(th: dict[str, Any]) -> str:
    """The `RATES` key of an l1seq job under the stanza's speed pins (`_speed_flags`): `l1seq` without
    either, else the measured `l1seq_bf16` / `l1seq_abort` / `l1seq_bf16_abort`."""
    bf16 = str(th.get("draw_precision") or "fp32") == "bf16"
    cap = bool(int(th.get("sampler_abort_after_step") or 0))
    return "l1seq" + ("_bf16" if bf16 else "") + ("_abort" if cap else "")


def _speed_flags(th: dict[str, Any]) -> list[str]:
    """perf/draw-speed's two protocol pins, read from the STANZA (Leo's ruling 2026-11-02: bf16 and
    the step-256 cap are the default for new reads, [S50b] on): `draw_precision` -> `--precision`,
    `sampler_abort_after_step` -> `--abort-after-step`. A stanza declaring neither ([S50]) emits
    exactly the argv it always did. The l1seq family only (headline, deps_removed, the pointer-knob
    jobs): the parallel / C1 companions, tree, AR and DV arms are drawn as before."""
    out: list[str] = []
    cap = int(th.get("sampler_abort_after_step") or 0)
    if cap:
        if not bool(th.get("sampler_early_exit")):
            raise _die("the stanza pins sampler_abort_after_step without sampler_early_exit: the cap "
                       "exits through early exit (SamplerConfig.abort_after_step)")
        out += ["--abort-after-step", str(cap)]
    prec = str(th.get("draw_precision") or "fp32")
    if prec != "fp32":
        out += ["--precision", prec]
    return out


class DrawSpec(NamedTuple):
    """One draw job of the endpoint: its id suffix, where it lands under the campaign (`root/label/
    seed<s>/epoch<E>/<slice>`), where its verdicts go, its sampler variant (`head` = the arm's own,
    `parallel` = [S43f]'s), extra flags, the per-target count, the rate key, and whether the
    campaign's scorer reads it (aux jobs are not)."""

    jid: str
    root: str
    label: str
    vroot: str
    variant: str
    extra: list
    n: int
    slice: str
    rate: str
    scored: bool


def _draw_dir(p: Plan, root: str, label: str, sl: str) -> Path:
    return p.campaign / root / label / f"seed{p.seed}" / f"epoch{p.epoch}" / sl


def build_jobs(p: Plan) -> tuple[list[dict], list[dict]]:
    """`(GPU jobs, CPU jobs)`, each list in file (= priority) order."""
    py = [p.python, "-m", "scmd.eval.cli"]
    base = ["--config", p.config_arg, *[x for s in p.sets for x in ("--set", s)]]
    pop = ["--population", p.population_arg]
    gpu: list[dict] = []
    cpu: list[dict] = []
    ep = p.endpoint
    batch = str(int(p.batch or p.th.get("draw_batch", 32)))
    tag = f"{p.label}-s{p.seed}-{ep}"

    if p.ptr16:
        primary = p.slices[0][0]
        argv = [*py, "v5e-ptr", *base, *pop, "--population-key", primary, "--run", p.trunk_run,
                "--step", str(p.sched.stop16), "--device", "cuda", "--stage", p.draw_stage,
                *(["--tree-sidecar", p.tree_sidecar] if p.kind == "tree" else []),
                "--out", str(p.campaign / "ptr" / f"{p.label}.seed{p.seed}.json")]
        gpu.append(_job(p, f"ptr16-{p.label}-s{p.seed}", f"epoch-16 stop clause: v5e-ptr {p.label} seed "
                        f"{p.seed}, trunk {p.trunk_run} step {p.sched.stop16:,} ({primary} held-out rows)",
                        argv, gpu=True, rate="ptr", units=1, guard=_ckpt_done(p, p.trunk_run, p.sched.stop16)))

    draws: list[DrawSpec] = []
    rate = {"l1seq": _l1seq_rate(p.th), "tree": "tree", "ar": "ar", "dv": "dv"}[p.kind]
    root = "trees" if p.kind == "tree" else "draws"
    for sl, n in p.slices:
        draws.append(DrawSpec(f"{tag}-{sl}", root, p.label, "verdicts", "head", [], n, sl, rate, True))
    primary, _n = p.slices[0]
    nx = int(p.th.get("draws_per_target_minval", 64))
    if p.x087:
        draws.append(DrawSpec(f"{tag}-{primary}-deps_removed", "draws", f"{p.label}+deps_removed", "verdicts",
                              "head", ["--ablation", "deps_removed"], nx, primary, rate, True))
    if p.parallel:
        draws.append(DrawSpec(f"{tag}-{primary}-parallel", "aux/parallel/draws", p.label,
                              "aux/parallel/verdicts", "parallel", [], int(p.th["draws_per_target"]),
                              primary, "parallel", False))
    if p.c1:
        # WP-S1 M2: the second sampler, scored by v5e-score's M2 row (aux/c1/, never draws/)
        draws.append(DrawSpec(f"{tag}-{primary}-c1", "aux/c1/draws", p.label, "aux/c1/verdicts", "c1", [],
                              int(p.th["draws_per_target"]), primary, "parallel", False))
    if p.x087:
        for knob, flags in (("ptr_first", ["--ptr-first"]),
                            ("ptr_temperature", ["--ptr-temperature", f"{p.ptr_temperature:g}"]),
                            ("ptr_slots_min", ["--ptr-slots-min", str(p.ptr_slots_min)])):
            draws.append(DrawSpec(f"{tag}-{primary}-{knob}", f"aux/{knob}/draws", p.label,
                                  f"aux/{knob}/verdicts", "head", flags, nx, primary, rate, False))

    verify_after: dict[str, list[str]] = {}
    for jid, droot, dlabel, vroot, variant, extra, n, sl, r, scored in draws:  # DrawSpec
        out = _draw_dir(p, droot, dlabel, sl)
        nt = _n_targets(p, sl)
        # WP-S1 (M4): every model draw records its canvas — a tree draw records its tree instead
        rec_ids = [] if p.kind == "tree" and variant == "head" else ["--record-ids"]
        argv = [*py, "v5e-draw", *base, *p.branch_flags(), "--run", p.run_id, "--step", str(p.step),
                *pop, "--population-key", sl, "--release", p.release, "--n", str(n), "--batch", batch,
                "--device", "cuda", "--stage", p.draw_stage, *_sampler_flags(p, variant), *extra,
                *rec_ids, "--out", str(out)]
        what = {"head": "headline" if not extra else " ".join(extra), "parallel": "parallel companion",
                "c1": "M2 companion C1 (eligible, steps 32)"}[variant]
        sk = {"parallel": "confidence/steps=32", "c1": "confidence/steps=32/eligible"}.get(variant, p.kind)
        gpu.append(_job(p, f"draw-{jid}", f"{p.label} seed {p.seed} {ep} (epoch {p.epoch}, step {p.step:,}) "
                        f"{sl} x {n}: {what} [{sk}]",
                        argv, gpu=True, rate=r, units=nt * n, guard=_ckpt_done(p, p.run_id, p.step)))
        vsrc = out
        guard = f"file_exists:{out}/manifest.json"
        after: list[str] = []
        if p.kind == "tree" and droot == "trees":
            printed = _draw_dir(p, "draws", dlabel, sl)
            cpu.append(_job(p, f"print-{jid}", f"print {p.label} {ep} {sl}: render -> tree_print into draws/",
                            [*py, "v5e-print-trees", *p.oracle, *_caps(sl), "--jobs", str(p.verify_jobs),
                             "--draws", str(out), "--out", str(printed), *base, *p.branch_flags(),
                             "--tree-sidecar", p.tree_sidecar],
                            gpu=False, rate="print", units=nt * n, guard=guard))
            vsrc, guard, after = printed, "", [f"print-{jid}"]
        vout = p.campaign / vroot / dlabel / f"seed{p.seed}" / f"epoch{p.epoch}" / f"{sl}.jsonl"
        cpu.append(_job(p, f"verify-{jid}", f"verify {jid} ({sl}{', needs 64 GB free' if sl == 'p2m' else ''})",
                        [*py, "v5e-verify", *p.oracle, *_caps(sl), "--jobs", str(p.verify_jobs),
                         *_packing(p), "--citations", "on", "--draws", str(vsrc), "--out", str(vout)],
                        gpu=False, rate="verify", units=nt * n, guard=guard, after=after))
        if scored or variant == "c1":
            # the C1 companion is read by the score's M2 row, so the score waits for its verdicts too
            verify_after.setdefault(sl, []).append(f"verify-{jid}")

    ctl: list[dict] = []
    # R11: the text view's controls, and A6's (WP-P6) — the same two `v5e-draw` modes on the arm's own
    # config (an A6 config decodes A6's gold, `v5e_draw.gold_text_dv`), each into its view's directory
    flags_of = {"gold": ["--gold"], "corrupt": ["--gold-corrupt", str(CORRUPT_K)]}
    for jp, cdir, what, todo, extra in (("ctl", "", "text", p.text_controls, []),
                                        ("dv-ctl", CONTROL_DIRS["dv"][0], "A6 (DV view)", p.dv_controls,
                                         ["--sampler", "dv"])):
        for sl, kind in todo:
            nt = _n_targets(p, sl)
            d = p.campaign / "controls" / sl / f"{cdir}{kind}"
            ctl.append(_job(p, f"{jp}-{kind}-{sl}", f"R11 {what} control ({kind}) for {sl}, view of {p.tier}",
                            [*py, "v5e-draw", *base, *pop, "--population-key", sl, "--release", p.release,
                             *extra, *flags_of[kind], "--device", "cpu", "--stage", p.draw_stage,
                             "--out", str(d)],
                            gpu=False, rate="control_draw", units=nt))
            ctl.append(_job(p, f"verify-{jp}-{kind}-{sl}", f"verify the {what} {kind} control of {sl}",
                            [*py, "v5e-verify", *p.oracle, *_caps(sl), "--jobs", str(p.verify_jobs),
                             *_packing(p), "--citations", "on", "--draws", str(d),
                             "--out", str(p.campaign / "controls" / sl / f"{cdir}{kind}.verdicts.jsonl")],
                            gpu=False, rate="control_verify", units=nt, after=[f"{jp}-{kind}-{sl}"]))
            verify_after.setdefault(sl, []).append(f"verify-{jp}-{kind}-{sl}")
    if p.kind == "dv":
        have = sorted({sl for sl, _k in p.dv_controls})
        p.notes.append("A6's controls (R11, WP-P6): v5e-draw --sampler dv --gold / --gold-corrupt "
                       f"{CORRUPT_K} on its own config per slice -> controls/<slice>/dv_gold/ and dv_corrupt/ "
                       "of THIS campaign, beside the text view's"
                       + (f", emitted for {have}" if have else ", none emitted (already on disk or queued)")
                       + f"; without both the scorer leaves {p.label} UNREAD on that slice")
    for sl, job in tree_control_jobs(p):
        ctl.append(job)
        verify_after.setdefault(sl, []).append(job["id"])
    floors = []
    for sl in p.floor_slices:
        floors.append(_job(p, f"floor-{sl}", f"the ambient floor of the {sl} population (once)",
                           [*py, "v5e-floor", *p.oracle, *_caps(sl), "--jobs", str(p.verify_jobs),
                            *pop, "--population-key", sl, "--out", str(p.campaign / "floor" / sl)],
                           gpu=False, rate="floor", units=_n_targets(p, sl)))
        verify_after.setdefault(sl, []).append(f"floor-{sl}")
    for sl in p.refresh_slices:
        floors.append(_job(p, f"floor-refresh-{sl}", f"WP-S1 M6: the REFRESHED floor of the {sl} population "
                           "(grind, cat_disch, fun_prop, lia; report-only, once)",
                           [*py, "v5e-floor", *p.oracle, *_caps(sl), "--jobs", str(p.verify_jobs),
                            *pop, "--population-key", sl, "--battery", "refresh",
                            "--out", str(p.campaign / "floor" / sl / "refresh")],
                           gpu=False, rate="floor_refresh", units=_n_targets(p, sl)))
        verify_after.setdefault(sl, []).append(f"floor-refresh-{sl}")
    if p.strata is not None:
        vdir, prefix = p.strata
        sid = f"strata-{prefix or 'text_'}view"
        floors.append(_job(p, sid, f"WP-S1: the strata of view {Path(vdir).name} (every slice of the fixture; "
                           "gold length, D0/NEAR1 twins, module, gold citations; once)",
                           [*py, "v5e-strata", "--view", vdir, *pop, "--campaign", str(p.campaign),
                            *(["--prefix", prefix] if prefix else [])],
                           gpu=False, rate="strata", units=1))
        for sl, _n in p.slices:
            verify_after.setdefault(sl, []).append(sid)
    scores = []
    for sl, _n in p.slices:
        bridge = (["--bridge-reference", p.bridge[0], "--bridge-reference-sampler", p.bridge[1]]
                  if p.bridge and sl == str(p.th.get("bridge_slice", primary)) else [])
        scores.append(_job(p, f"score-{p.stage}-{sl}", f"v5e-score [{p.stage}] on {sl} (every arm drawn so far)",
                           [*py, "v5e-score", "--campaign", str(p.campaign), *pop, "--population-key", sl,
                            "--gates", p.gates_arg, "--stage", p.stage, *bridge,
                            *(["--r9", p.r9] if p.r9 else []),
                            "--out", str(p.campaign / f"score-{p.stage.lower()}" / sl)],
                           gpu=False, rate="score", units=1, after=verify_after.get(sl, [])))
    if p.draws_only:
        return gpu, []
    return gpu, ctl + floors + cpu + scores


def tree_control_jobs(p: Plan) -> list[tuple[str, dict]]:
    """`(slice, job)` for the tree view's controls (R11: A4's gold/corrupt controls are its own, through
    the renderer -> tree_print -> kernel-mode verify path; WP-P3 wired this hook). Each is
    `tools/measure/tree_gold_control.py --source sidecar` on the run's OWN sidecar (`p.tree_sidecar`,
    the one it trained with) and config (its view assembler and arm: A4's view is A0's), over the slice's
    population, at the slice's family caps (`_caps`: P2M 24/64/64, R22) with at most the tool's
    `MAX_JOBS` workers, the dense-name policy left to the release (R1, the tool's default); the gold
    control writes `controls/<slice>/tree_gold/control.json`, the corrupt one (`--corrupt CORRUPT_K`, the
    flat corrupt control's K) `controls/<slice>/tree_corrupt/control.json`, where v5e-score reads them.
    CPU jobs (Lean); the rate is WP-I's measured gold-tree print + re-parse + verify (`RATES["print"]`)."""
    if p.kind != "tree":
        return []
    from tools.measure.tree_gold_control import MAX_JOBS

    out: list[tuple[str, dict]] = []
    sets = [x for s in p.sets for x in ("--set", s)]
    for sl, kind in p.tree_controls:
        nt = _n_targets(p, sl)
        k = CORRUPT_K if kind == "corrupt" else 1
        argv = [p.python, "tools/measure/tree_gold_control.py", "--source", "sidecar", "--sidecar",
                p.tree_sidecar, "--config", p.config_arg, *sets, "--population", p.population_arg,
                "--population-key", sl, *p.oracle, *_caps(sl), "--jobs", str(min(MAX_JOBS, p.verify_jobs)),
                *(["--corrupt", str(CORRUPT_K)] if kind == "corrupt" else []),
                "--out", str(p.campaign / "controls" / sl / f"tree_{kind}")]
        out.append((sl, _job(p, f"tree-ctl-{kind}-{sl}", f"R11 TREE control ({kind}) for {sl}, view of {p.tier}"
                             f"{' — needs 64 GB free' if sl == 'p2m' else ''}",
                             argv, gpu=False, rate="print", units=nt * k)))
    have = sorted({sl for sl, _k in p.tree_controls})
    p.notes.append("tree controls (R11, WP-P3): tools/measure/tree_gold_control.py --source sidecar per slice "
                   f"-> controls/<slice>/tree_gold/ and --corrupt {CORRUPT_K} -> controls/<slice>/tree_corrupt/"
                   + (f", emitted for {have}" if have else ", none emitted (already on disk or queued)")
                   + f"; without both the scorer leaves {p.label} UNREAD on that slice")
    return out


# ══ rendering ════════════════════════════════════════════════════════════════════════════════════
def _q(s: Any) -> str:
    return json.dumps(s, ensure_ascii=False)


def render(*, name: str, created: str, until: str, host_id: str, cvd: str | None, header: list[str],
           note: str, jobs: list[dict]) -> str:
    out = [f"# {h}" if h else "#" for h in header]
    out += ["schema = 2", f"name = {_q(name)}", f"created_at = {_q(created)}", f"until = {_q(until)}",
            f"host_id = {_q(host_id)}"]
    if cvd is not None:
        out.append(f"cuda_visible_devices = {_q(cvd)}")
    if '"""' in note or "\\" in note:
        raise _die("a queue note may not contain a backslash or a triple quote")
    out += ["", f'note = """\n{note}\n"""', ""]
    keys = ("id", "title", "needs_gpu", "timeout_s", "expected_minutes", "expected_minutes_source",
            "on_fail", "cwd", "guard", "after", "note")
    for j in jobs:
        out.append("[[job]]")
        for k in keys:
            if k not in j:
                continue
            v = j[k]
            if isinstance(v, bool):
                out.append(f"{k} = {str(v).lower()}")
            elif isinstance(v, (int, float)):
                out.append(f"{k} = {v}")
            elif isinstance(v, list):
                out.append(f"{k} = [" + ", ".join(_q(x) for x in v) + "]")
            else:
                out.append(f"{k} = {_q(v)}")
        out.append("argv = [" + ", ".join(_q(x) for x in j["argv"]) + "]")
        out.append("")
    return "\n".join(out)


def _summary(p: Plan, gpu: list[dict], cpu: list[dict]) -> str:
    s = p.sched
    lines = [
        f"V6 READ (tools/v6_draw_queue.py, MC-13): arm {p.label} (run tier {p.tier}, {p.kind}), seed {p.seed}, "
        f"{p.endpoint} endpoint = run {p.run_id} step {p.step:,} (epoch {p.epoch}).",
        f"R19 epoch_schedule({s.n_examples:,}, {s.batch}): spe {s.spe:,}, E1 {s.e1}, E3 {s.e3}, c1 {s.c1}; "
        f"1x {s.read_1x:,} (branch from {s.branch_source:,}), 3x {s.read_3x:,}, epoch 16 = {s.stop16:,}.",
        f"Scored as [{p.stage}] from {p.gates_arg}; draws under --stage {p.draw_stage}. Campaign {p.campaign}.",
        f"ONE CARD (GAP-M7-008): every draw of this file is {p.identity} (host_id {p.host_id}, "
        f"CUDA_VISIBLE_DEVICES {p.card.cuda_visible_devices or '(unmasked)'}, {p.card.perf_class}); "
        + (f"arm {p.label}'s (epoch {p.epoch}, seed {p.seed}) draws are this card's; other arms may be "
           f"drawn on other cards and v5e-score states each cross-card pair's host term "
           f"(draw_card_unit = 'arm', the maintainer 2026-10-31 under the 2026-09-23 ruling)."
           if card_unit(p.th) == "arm" else
           (f"ONE JOB per card (draw_card_unit = 'job', the maintainer 2026-11-01): each job may run on its "
            f"own card; v5e-score states every cross-card pair's host term."
            if card_unit(p.th) == "job" else
            f"every arm's (epoch {p.epoch}, seed {p.seed}) group must be drawn on this card.")),
        f"Host RAM {p.ram_gb:g} GB (> {MIN_HOST_RAM_GB:g} GB, WP-M V10-g01).",
        "Slices: " + ", ".join(f"{sl} x {n}" for sl, n in p.slices) + f"; l1seq --steps = Ly {p.ly}.",
        f"{len(gpu)} GPU job(s), {sum(j['expected_minutes'] for j in gpu) / 60:.1f} card-h expected; "
        f"{len(cpu)} CPU job(s), {sum(j['expected_minutes'] for j in cpu) / 60:.1f} h expected.",
        "Timeouts are 3x each job's expected minutes from a measured rate (X-043); on_fail = continue "
        "everywhere (one failed job must not stop the read).",
    ]
    if p.batch and int(p.batch) != int(p.th.get("draw_batch", 32)):
        lines.append(f"BATCH {int(p.batch)} (--batch; the stanza's draw_batch is {int(p.th.get('draw_batch', 32))}): a "
                     "performance knob the scorer does not read (SAMPLER_PERF_KNOBS). The draws differ from a "
                     "re-draw at another batch, their distribution does not (the maintainer, 2026-11-01).")
    if p.x087:
        lines.append(f"X-087 on the control arm: deps_removed + pointer knobs (--ptr-temperature "
                     f"{p.ptr_temperature:g}, --ptr-slots-min {p.ptr_slots_min}: WP-J's example values, NOT "
                     "pre-registered); knob jobs and the parallel companion live in aux/, outside draws/.")
    lines += [f"NOTE: {n}" for n in p.notes]
    return "\n".join(lines)


def write(p: Plan, gpu: list[dict], cpu: list[dict], *, out_dir: Path, date: str, created: str,
          until: str) -> list[Path]:
    stem = f"{date}-{p.host_id}-v6-{p.label}-s{p.seed}-{p.endpoint}"
    if p.split_jobs:
        if card_unit(p.th) != "job":
            raise _die("--split-jobs puts each GPU job on its own card, which only draw_card_unit = 'job' "
                       f"allows (the stanza says {card_unit(p.th)!r})")
        if any(j.get("after") for j in gpu):
            raise _die("--split-jobs: a GPU job depends on another (`after`), so they cannot be split")
        names = [(f"{stem}-draws-{j['id']}", [j], p.card.cuda_visible_devices) for j in gpu]
    else:
        names = [(f"{stem}-draws", gpu, p.card.cuda_visible_devices)]
    if not p.draws_only:
        names.append((f"{stem}-verify", cpu, None))
    paths = [out_dir / f"{n}.toml" for n, _j, _c in names]
    for path in paths:
        if path.exists():
            raise _die(f"{path} exists; a queue file is write-once (name a new date or remove it)")
    note = _summary(p, gpu, cpu)
    out_dir.mkdir(parents=True, exist_ok=True)
    env = f"SCMD_HOST={p.host_id}" + (f" CUDA_VISIBLE_DEVICES={p.card.cuda_visible_devices}"
                                       if p.card.cuda_visible_devices else "")
    for (name, jobs, cvd), path in zip(names, paths):
        header = [f"{name} — generated by tools/v6_draw_queue.py; do not edit by hand, re-emit.",
                  f"from {p.cwd}:",
                  f"launch: {env} {p.python} -m scmd.pm.supervisor run --queue {path} "
                  f"--log {p.data_root / 'pm' / ('queue-log-' + name + '.jsonl')}",
                  f"check:  {env} {p.python} -m scmd.pm.supervisor check --live --queue {path}"]
        path.write_text(render(name=name, created=created, until=until, host_id=p.host_id, cvd=cvd,
                               header=header, note=note, jobs=jobs) + "\n", "utf-8")
    return paths


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="tools/v6_draw_queue.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True, help="the ARM's config (configs/pilot40m-v6-*.toml)")
    ap.add_argument("--set", action="append", default=[], help="config override k=v (beside seed=)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--run", required=True, help="the arm's TRUNK run id (the 1x branch is <run>-cd1x)")
    ap.add_argument("--run-1x", default="", help="the 1x branch's run id (default <run>-cd1x)")
    ap.add_argument("--endpoint", required=True, choices=("1x", "3x"))
    ap.add_argument("--host", default=os.environ.get("SCMD_HOST") or socket.gethostname(),
                    help="the CARD's host id (config/fleet.toml); every GPU job of the file is its")
    ap.add_argument("--label", default="", help="the arm label when the stanza's arms_by_tier lacks the tier")
    ap.add_argument("--stage", default="", help="the stanza scored against (default S50 for 1x, S50b for 3x)")
    ap.add_argument("--gates", default=DEFAULT_GATES)
    ap.add_argument("--draw-stage", default="", help="v5e-draw/v5e-ptr --stage (default --stage); must be in "
                                                       "the signed config/gates.toml")
    ap.add_argument("--population", default=DEFAULT_POPULATION)
    ap.add_argument("--campaign", default="", help=f"default <host data_root>/data/{CAMPAIGN_DIR}")
    ap.add_argument("--release", required=True)
    ap.add_argument("--database-id", default="")
    ap.add_argument("--scmd-bench", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--tree-sidecar", default="")
    ap.add_argument("--controls", choices=("auto", "yes", "no"), default="auto")
    ap.add_argument("--floor", choices=("auto", "yes", "no"), default="auto")
    ap.add_argument("--ptr16", choices=("auto", "yes", "no"), default="auto")
    ap.add_argument("--x087", choices=("auto", "yes", "no"), default="auto")
    ap.add_argument("--parallel-companion", choices=("yes", "no"), default="yes",
                    help="allow [S43f]'s block@32 companion (drawn only when --m2-companion asks for it)")
    ap.add_argument("--m2-companion", choices=("parallel", "c1", "both"), default="c1",
                    help="WP-S1 M2: the second sampler on the primary slice — c1 (eligible, steps 32, aux/c1/; "
                         "v5e-score reads it), parallel ([S43f]'s block@32, aux/parallel/; nothing reads it), or both")
    ap.add_argument("--strata", choices=("auto", "yes", "no"), default="auto",
                    help="WP-S1: the view's v5e-strata job (auto: once per campaign and view)")
    ap.add_argument("--ptr-temperature", type=float, default=PTR_TEMPERATURE)
    ap.add_argument("--ptr-slots-min", type=int, default=PTR_SLOTS_MIN)
    ap.add_argument("--bridge-reference", default="",
                    help="default: the stanza's like-for-like reference (_bridge_default) — the fp32 l1seq "
                         "file, or its bf16 + cap re-draw for a stanza pinning those knobs ([S50b])")
    ap.add_argument("--bridge-reference-sampler", default="")
    ap.add_argument("--no-bridge", action="store_true")
    ap.add_argument("--r9", default="", help="v5e-score --r9 {arm: bool} (R9 at construction)")
    ap.add_argument("--verify-jobs", type=int, default=6)
    ap.add_argument("--verify-packing", choices=("module", "heavy"), default="heavy",
                    help="WP-S3: the verify jobs' `v5e-verify --packing`. `heavy` (the default since "
                         "2026-10-27, after E1/E2 showed it verdict-identical with no timeout rise) packs big "
                         "module chunks together; `module` is the old plan and adds no flag")
    ap.add_argument("--verify-bisect", choices=("sequential", "shared"), default="shared",
                    help="WP-S4: the verify jobs' `v5e-verify --bisect`. `shared` (the default since 2026-10-27, "
                         "after E3 showed it verdict-identical with no timeout rise) narrows failed modules side "
                         "by side; `sequential` is the old narrowing and adds no flag")
    ap.add_argument("--verify-bisect-arity", type=int, default=16,
                    help="WP-S4 (ii): the verify jobs' `v5e-verify --bisect-arity` (16 by default since E3; 2 "
                         "adds no flag, and shared at 2 alone is slower than sequential)")
    ap.add_argument("--draws-only", action="store_true")
    ap.add_argument("--batch", type=int, default=0,
                    help="the draws' --batch, overriding the stanza's draw_batch (a performance knob, recorded "
                         "in the note; 0 = the stanza's)")
    ap.add_argument("--split-jobs", action="store_true",
                    help="one draws queue file per GPU job (draw_card_unit = 'job': each may run on its own "
                         "card, e.g. a rented 4090)")
    ap.add_argument("--python", default="", help="the interpreter jobs run under (default: fleet remote_python)")
    ap.add_argument("--bench-python", default="", help="scmd-bench's interpreter (default: fleet remote_python)")
    ap.add_argument("--cwd", default="", help="the checkout jobs run from (default: this one, on its own machine)")
    ap.add_argument("--out-dir", default=str(REPO / "plan" / "queue"))
    ap.add_argument("--date", default="")
    ap.add_argument("--created-at", default="")
    ap.add_argument("--until", default="", help="the horizon (default created + 21 days)")
    return ap


def main(argv: Sequence[str] | None = None) -> list[Path]:
    from scmd.train.metrics import utc_epoch, utc_stamp

    a = build_parser().parse_args(list(argv) if argv is not None else None)
    created = a.created_at or utc_stamp()
    until = a.until or utc_stamp(utc_epoch(created) + 21 * 86400)
    date = a.date or created[:10]
    plan = resolve(a)
    out_dir = Path(a.out_dir)
    check_one_card(plan, out_dir)
    gpu, cpu = build_jobs(plan)
    check_job_outs(plan, gpu, out_dir)
    paths = write(plan, gpu, cpu, out_dir=out_dir, date=date, created=created, until=until)
    for p in paths:
        print(p)
    return paths


if __name__ == "__main__":
    main()
