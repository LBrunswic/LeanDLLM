"""S12's entrypoint — the refusals, the FLOP count, and the step that would have killed the run.

Three of these tests exist because of a specific number rather than a general principle:

  * **192,836 mod 64 = 4.** The last step of every epoch carries 4 examples, not 64, in ~4/64 of the
    wall time — so a constant `flops_per_step` reports `mfu ≈ 6.1` there, and `metrics.mfu` RAISES
    above 1.0. A 100-epoch run wired that way dies at step 3,014, and the failure is arithmetic that
    no GPU is needed to reproduce (GAP-M5-005).
  * **`4·d·(Lt² + K·Lp²)` vs `4·d·(Lt + K·Lp)²`** is 65× on the encoder-attention term, because §5.1
    folds premises into the batch. Get that wrong and the MFU is 2.1× too small and nobody notices,
    because a *low* MFU never raises anything.
  * **3,014 and 301,400**, against `[S11.thresholds]`'s pre-registered 2,848 / 284,800. The rule was
    pre-registered, not the values, so the rule is what is asserted here — and both pairs are
    asserted, so the supersession stays a fact a reader can see rather than a number that moved.

The rest are refusals, and each is tested on what it REFUSES rather than on what it accepts: a guard
that has never been seen to fire is a guard nobody knows is wired.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Final

import pytest

from scmd.common import config as config_mod
from scmd.data import build as build_mod
from scmd.model.scmd import TIERS
from scmd.train import metrics as M
from scmd.train import run as R

REPO: Final[Path] = Path(__file__).resolve().parent.parent.parent
CONFIGS: Final[Path] = REPO / "configs"

#: `shard.n_examples` in `reports/S8b-M2-dataset.json`, `corpus_id 9831f3a0501bc66a`.
CORPUS_V2_EXAMPLES: Final[int] = 192_836
#: What the two 100-epoch configs actually train on: the rows that are TRAIN-side in all three
#: splits (GAP-RUNS-004). `[S17]` scores one checkpoint on `file`, `temporal` AND `novel_premises`,
#: so a row is trainable only in the intersection — 12.46% held out, not the ~5% one split suggests.
TRAINABLE_EXAMPLES: Final[int] = 168_807

#: P4 on node1, 2026-08-02 [m]: pilot-40M at micro-batch 32 peaks at 21.95 GB and runs 341.9 ms per
#: MICRO-batch. The unit is per micro-batch and not per optimizer step, which is not an assumption —
#: it is the only reading under which the other two published figures hold:
#:   3,014 steps/epoch x 2 micro/step x 0.3419 s = 2,060.9 s/epoch -> 41.92 epochs/day -> 2.385 days
#: and it is the same unit §5.4's own table uses (2,848 x 4 x 0.1811 = 2,063 s/epoch = 41.9/day for
#: main-150M at §8.1's 16x4; 2,848 x 2 x 0.1357 = 773 s = 111.8/day = 21.5 h for the pilot at 32x2).
PILOT_MICRO32_MS: Final[float] = 341.9
PILOT_STEP64_MS: Final[float] = 2 * PILOT_MICRO32_MS
PILOT_PEAK_VRAM_GB: Final[float] = 21.95
NODE1_PEAK_TFLOPS: Final[float] = 161.4


# ══ fixtures ═════════════════════════════════════════════════════════════════════════════════════
@pytest.fixture(scope="module", autouse=True)
def _one_torch_thread():
    """ONE thread, or this module alone blows the whole `cpu` tier's budget.

    Measured on this laptop at `PERM` (d = 48): one forward+backward is **5,530 ms at torch's default
    24 threads and 21 ms at 1** — a 263x penalty, plus 2.17 s against 0.20 s to build the model. The
    work is genuinely tiny, so every op pays a full 24-thread fork-join barrier and gets nothing back,
    and on a contended box the barriers serialise against every other process. The tests below run
    ~55 optimizer steps between them; at the default that is roughly ten minutes and a hung suite,
    and at one thread it is a few seconds.

    `scmd/train/cli.py:170` and `test_train_loop.py:751` already do this for their subprocesses, for
    a stronger reason — a CPU reduction order must not differ between two runs, or bitwise resume is
    not testable. Here it is only speed, so the previous value is restored rather than assumed.

    Module-scoped and autouse rather than a decorator on each test: the pathology is a property of
    the process, and a test added later without the decorator would silently reintroduce it.
    """
    import torch

    before = torch.get_num_threads()
    torch.set_num_threads(1)
    yield
    torch.set_num_threads(before)


def _testbox(tmp_path, monkeypatch, *, tiers_allowed: str = '["tiny"]'):
    """A host config pointing entirely inside `tmp_path`, so nothing here can touch `$data_root`."""
    from scmd.common import paths as paths_mod

    d = tmp_path / "cfg" / "hosts"
    d.mkdir(parents=True, exist_ok=True)
    (d / "testbox.toml").write_text(
        '[host]\nname = "testbox"\nrole = "dev"\n'
        f'[paths]\ndata_root = "{tmp_path / "data"}"\n'
        '[lean]\nenabled = false\n'
        '[gpu]\nindex = 0\nname = "NVIDIA GeForce RTX 4090"\nvram_gb = 24\n'
        f'tiers_allowed = {tiers_allowed}\n'
        f'lock_path = "{tmp_path / "data" / "locks" / "gpu0.lock"}"\n',
        encoding="utf-8")
    (tmp_path / "data").mkdir(exist_ok=True)
    monkeypatch.setenv(paths_mod.ENV_CONFIG_DIR, str(tmp_path / "cfg"))
    monkeypatch.setenv(paths_mod.ENV_HOST, "testbox")
    return paths_mod.load_host_config()


@pytest.fixture
def host(tmp_path, monkeypatch):
    """The default testbox: `tiers_allowed = ["tiny"]` only.

    Deliberately restrictive, and most tests want it that way — the allowlist is what stops a run on
    the wrong box from producing a throughput or peak-VRAM number that looks comparable with
    node1's, and several tests assert precisely that refusal.
    """
    return _testbox(tmp_path, monkeypatch)


@pytest.fixture
def host_pilot(tmp_path, monkeypatch):
    """A testbox that allows the pilot tier. For the `gpu24` tests, and ONLY those.

    The two tests that need it measure MFU and the grad-norm signature against a REAL step at the
    shipped geometry, which is the one case where running `pilot40m` is the point rather than an
    accident. They were written against `host` and so were refused by its allowlist — a refusal that
    is correct in general and wrong for exactly these two, which is why this is a second fixture and
    not a widening of the first.
    """
    return _testbox(tmp_path, monkeypatch, tiers_allowed='["tiny", "pilot40m", "ar40m"]')


@pytest.fixture
def store(host):
    st = M.MetricStore.for_host(host)
    try:
        yield st
    finally:
        st.close()


@pytest.fixture
def store_pilot(host_pilot):
    """`store` for the `host_pilot` tests, and it exists for a reason worth stating.

    Both host fixtures write the SAME `testbox.toml` under the same `tmp_path`, so a test asking for
    `(host_pilot, store)` would get the permissive config written first and then overwritten by the
    restrictive one when `store` pulled in `host` — the pilot tier would be refused again, for a
    reason invisible in the test body. Pairing each host with its own store removes the ordering
    dependency instead of relying on it.
    """
    st = M.MetricStore.for_host(host_pilot)
    try:
        yield st
    finally:
        st.close()


def _flex_available() -> bool:
    """Whether this torch can provide a FlexAttention `BlockMask`. `scmd.model.layers` owns the
    answer; asking it here rather than re-deriving keeps one definition of "available"."""
    from scmd.model.layers import flex_attention_available
    return flex_attention_available()


def _spec(**over: Any) -> R.RunSpec:
    """A tiny synthetic spec. `PERM` — the narrowest model tier — so a step is milliseconds."""
    cfg = config_mod.resolve(CONFIGS / "smoke.toml")
    cfg["run"]["model_tier"] = "perm"
    cfg["run"]["tier"] = "tiny"
    # 44 % 8 = 4 — the SAME remainder corpus_v2 has against an effective batch of 64,
    # so the epoch's short final step is exercised at the shape it really occurs in.
    cfg["data"]["n_examples"] = 44
    cfg["optim"]["micro_batch"] = 4
    cfg["optim"]["accum_steps"] = 2
    cfg["optim"]["warmup_steps"] = 2
    cfg["run"]["epochs"] = 4
    for dotted, v in over.items():
        table, _, key = dotted.rpartition(".")
        (cfg[table] if table else cfg)[key] = v
    return R.RunSpec.from_resolved(cfg)


# ══ the shipped configs ══════════════════════════════════════════════════════════════════════════
def test_every_shipped_config_resolves_into_a_runspec():
    """A broken tier file must fail here, in seconds, and not at 03:00 when a run is launched."""
    seen = {p.stem: R.RunSpec.load(p) for p in sorted(CONFIGS.glob("*.toml"))}
    assert set(seen) >= {"base", "smoke", "tiny", "pilot40m", "ar40m", "main150m"}
    for name, spec in seen.items():
        assert spec.arm in R.ARMS, name
        assert spec.model_tier in TIERS, name
        assert spec.config_hash(), name


def test_the_two_r4_arms_differ_in_exactly_the_arm():
    """§9's comparison IS this assertion. `xue2025anyorder`: the AR/MDM comparison in the literature
    is architecturally confounded, so a baseline differing in width, batch, schedule or corpus
    measures the confound instead of the claim."""
    pilot = R.RunSpec.load(CONFIGS / "pilot40m.toml")
    ar = R.RunSpec.load(CONFIGS / "ar40m.toml")
    assert R.matched_pair_diff(pilot, ar) == {}
    assert (pilot.arm, ar.arm) == ("scmd", "ar")
    assert pilot.tier != ar.tier, "the two runs need different directories and unit instances"
    assert pilot.n_examples == ar.n_examples == TRAINABLE_EXAMPLES
    assert pilot.split == ar.split == "file,temporal,novel_premises", (
        "`split` is in MATCHED_FIELDS: two arms trained on different populations "
        "would be a comparison of corpora wearing a comparison of architectures")
    assert pilot.total_steps == ar.total_steps
    # A different `arm` must change the config hash, or the store cannot tell the two runs apart.
    assert pilot.config_hash() != ar.config_hash()


def test_the_shipped_corpus_gives_2638_steps_per_epoch_and_263800_total():
    """The RULE was pre-registered, not the pair — so the rule is asserted and all three are shown.

    `[S11.thresholds]` carries 2,848 / 284,800, derived from §3.2's v1 source-regex count of 182,250.
    `corpus_v2` ships 192,836, which gave 3,014 / 301,400 while the loop read the whole shard. It
    now reads the three-way train-side intersection (GAP-RUNS-004), so the shipped pair is
    2,638 / 263,800. `gates.toml`'s threshold is deliberately NOT edited (GAP-M5-001): moving a
    pre-registered threshold after measuring is the move WR-20 refuses, and each superseded pair is
    the record of what was predicted when.
    """
    from scmd.train.loop import steps_per_epoch

    spec = R.RunSpec.load(CONFIGS / "pilot40m.toml")
    assert spec.effective_batch == 64
    assert spec.n_examples == TRAINABLE_EXAMPLES
    assert spec.steps_per_epoch == steps_per_epoch(TRAINABLE_EXAMPLES, 64) == 2_638
    assert spec.total_steps == 2_638 * 100 == 263_800
    assert steps_per_epoch(CORPUS_V2_EXAMPLES, 64) == 3_014, "the whole-shard pair still re-derives"
    assert steps_per_epoch(182_250, 64) == 2_848, "and so does the superseded v1 one"
    # The reason the short final step exists at all, and the number every MFU test below turns on.
    assert TRAINABLE_EXAMPLES % 64 == 39


def test_the_micro_batch_split_moves_vram_and_not_a_single_step_count():
    """`configs/pilot40m.toml` cuts micro 32 -> 16. The arithmetic it claims, asserted.

    21.95 GB of 24 is 8.5% headroom on a card with a known lazy consumer (`ollama`). Resident is
    20 B/param = 0.94 GB at 47.0M, activations are the rest, and activations are LINEAR in the
    micro-batch because attention is quadratic in the SEQUENCE and the sequence does not move.
    """
    spec = R.RunSpec.load(CONFIGS / "pilot40m.toml")
    assert (spec.micro_batch, spec.accum_steps) == (16, 4), "§8.1's split"
    resident_gb = 47.0e6 * 20 / 1e9
    activations_at_32 = PILOT_PEAK_VRAM_GB - resident_gb
    peak_at_16 = resident_gb + activations_at_32 / 2
    assert peak_at_16 == pytest.approx(11.45, abs=0.05)
    assert peak_at_16 < 24.0 * 0.55, "under half the card, which is what 'headroom' has to mean"
    # And the schedule is untouched, because every count is a function of the EFFECTIVE batch.
    assert spec.effective_batch == 64 and spec.total_steps == 263_800


def test_a_config_key_nothing_reads_is_refused_rather_than_ignored():
    """An override typo is caught by `apply_overrides`; a key misspelled in the TOML itself has no
    override to catch and would silently do nothing for 2.4 days."""
    cfg = config_mod.resolve(CONFIGS / "smoke.toml")
    cfg["optim"]["lr_peak"] = 3e-4
    with pytest.raises(R.RunError, match="nothing reads"):
        R.RunSpec.from_resolved(cfg)
    cfg = config_mod.resolve(CONFIGS / "smoke.toml")
    cfg["optimiser"] = {"peak_lr": 3e-4}
    with pytest.raises(R.RunError, match="top-level"):
        R.RunSpec.from_resolved(cfg)


def test_require_cuda_turns_the_silent_cpu_fallback_into_a_refusal(monkeypatch):
    """F-17 (TO-PLAN §5): after Xid 79 took the card off the bus, `device = "auto"` resolved to CPU
    silently, and only an unrelated perf guard stopped the matched-AR arm from training R4's
    baseline on the wrong device. The refusal must fire on BOTH paths to a non-CUDA result — the
    fallback and an explicit `device = "cpu"` — and must not depend on which machine runs the test,
    so CUDA availability is forced off rather than assumed."""
    import torch

    spec = _spec(**{"run.require_cuda": True, "run.device": "auto"})
    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    with pytest.raises(R.RunError, match="require_cuda"):
        R.resolve_device(spec)
    spec = _spec(**{"run.require_cuda": True, "run.device": "cpu"})
    with pytest.raises(R.RunError, match="require_cuda"):
        R.resolve_device(spec)
    # And false keeps the fallback: smoke stays a config that runs anywhere.
    assert R.resolve_device(_spec(**{"run.device": "cpu"})) == "cpu"


def test_the_multi_day_configs_declare_require_cuda():
    """The guard only protects a run whose config declares it. The three configs whose runs are
    measured in days must; `ar40m` gets it by including `pilot40m`, which also puts it under
    `MATCHED_FIELDS` ("checked to agree" rather than "happen to agree")."""
    assert "require_cuda" in R.MATCHED_FIELDS
    for name in ("pilot40m", "ar40m", "main150m"):
        assert R.RunSpec.load(CONFIGS / f"{name}.toml").require_cuda, name
    for name in ("smoke", "tiny"):
        assert not R.RunSpec.load(CONFIGS / f"{name}.toml").require_cuda, (
            f"{name} is a run-anywhere config; require_cuda there would break the everywhere tier")


def test_a_config_that_subsets_a_table_is_refused():
    cfg = config_mod.resolve(CONFIGS / "smoke.toml")
    del cfg["optim"]["clip_norm"]
    with pytest.raises(R.RunError, match="missing"):
        R.RunSpec.from_resolved(cfg)
    cfg = config_mod.resolve(CONFIGS / "smoke.toml")
    del cfg["hardware"]
    with pytest.raises(R.RunError, match=r"no \[hardware\]"):
        R.RunSpec.from_resolved(cfg)


# ══ the module boundary ══════════════════════════════════════════════════════════════════════════
def test_scmd_train_never_imports_scmd_lean():
    """M5 -> M1 inverts the module DAG, and `ShardSource.from_host` is where it nearly happened.

    It needs the versioned corpus directory names, which live in `scmd.lean.corpus` — so it asks
    `scmd.data.cli._corpus_inputs`, the module that is allowed to know both. Checked in both
    directions, as `test_model_repair.py` checks M3: the subprocess catches a top-level import, and
    the AST catches one hidden inside a function body — which is exactly where this one would be,
    inside the classmethod nobody runs in the `unit` tier.
    """
    import ast
    import subprocess
    import sys

    root = REPO / "scmd" / "train"
    probe = subprocess.run(
        [sys.executable, "-c",
         "import importlib, sys\n"
         "for n in ('metrics','loop','ema','ckpt','cli','run','daemon'):\n"
         "    importlib.import_module('scmd.train.' + n)\n"
         "print([m for m in sys.modules if m.startswith('scmd.lean')])\n"],
        cwd=str(REPO), capture_output=True, text=True, timeout=180)
    assert probe.returncode == 0, probe.stderr[-2000:]
    assert probe.stdout.strip() == "[]", f"importing scmd.train pulled in {probe.stdout.strip()}"

    for path in sorted(root.glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            mod = node.module if isinstance(node, ast.ImportFrom) else None
            names = ([a.name for a in node.names]
                     if isinstance(node, (ast.Import, ast.ImportFrom)) else [])
            assert not (mod or "").startswith("scmd.lean"), f"{path.name} imports {mod}"
            assert not any(n.startswith("scmd.lean") for n in names), f"{path.name}: {names}"


def test_importing_scmd_stays_torch_free():
    """`import scmd` must work on a bare interpreter: node1's Lean-only entrypoints run there, and a
    package-scope tensor import would make the whole M1 interface unavailable on a box with no
    torch. `run.py` and `daemon.py` both import torch INSIDE functions for that reason."""
    import subprocess
    import sys

    probe = subprocess.run(
        [sys.executable, "-c",
         "import sys, scmd, scmd.train.daemon\n"
         "print([m for m in sys.modules if m in ('torch', 'numpy', 'tokenizers')])\n"],
        cwd=str(REPO), capture_output=True, text=True, timeout=180)
    assert probe.returncode == 0, probe.stderr[-2000:]
    assert probe.stdout.strip() == "[]", (
        f"`import scmd.train.daemon` pulled in {probe.stdout.strip()} — and `finalize` runs from "
        "`ExecStopPost` on a dying unit, where a two-second torch import is two seconds spent in "
        "the least reliable moment of the run")


# ══ the hand-written FLOP count ══════════════════════════════════════════════════════════════════
def _independent_flops(cfg: Any) -> float:
    """A second implementation, written from the parameter count rather than from layer geometry.

    Deliberately structured differently from `flops_per_example`: it starts at `2 x params applied x
    positions` — the identity a transformer FLOP count is usually quoted as — and adds the four
    attention terms separately. If both were written the same way, agreement would only say the
    expression was copied.
    """
    d, ly, lp, lt, k = cfg.d, cfg.ly, cfg.lp, cfg.lt, cfg.k_max
    mem = lt + k * lp
    per_enc_pos = 12 * d * d                       # `expected_params`'s encoder layer, per position
    per_dec_ly = 14 * d * d                        # self qkvo + cross q,o + MLP
    per_dec_mem = 2 * d * d                        # cross k,v, applied to the memory
    proj = 2 * (per_enc_pos * mem * cfg.n_enc
                + (per_dec_ly * ly + per_dec_mem * mem) * cfg.n_dec)
    attn = (2 * 2 * d * (lt ** 2 + k * lp ** 2) * cfg.n_enc      # QK^T and A·V, per block
            + 2 * 2 * d * ly ** 2 * cfg.n_dec
            + 2 * 2 * d * ly * mem * cfg.n_dec)
    head = 2 * d * cfg.vocab_size * ly + 2 * d * d * (2 * ly + k) + 2 * ly * k * d
    return float(proj + attn + head)


@pytest.mark.parametrize("tier", ["pilot", "main", "small", "perm"])
def test_the_flop_count_agrees_with_an_independent_recount(tier):
    """§2.2 wants a HAND-WRITTEN count, and a hand-written count needs a second pair of eyes."""
    cfg = TIERS[tier]
    got = R.flops_per_example(cfg)
    assert got.forward == pytest.approx(_independent_flops(cfg), rel=1e-12)
    assert got.total == pytest.approx(got.forward * 3.0, rel=1e-12)


def test_encoder_attention_is_quadratic_per_slot_not_over_the_whole_memory():
    """§5.1's reshape, priced. THE term to get wrong: the naive reading over-counts it 65x.

    Premises are folded into the batch — `(B, K, Lp) -> (B·K, Lp)` — so nothing inside the encoder
    stack can see another slot. That is what makes permutation invariance structural, and it is also
    what makes `Lp = 80` affordable: the wrong reading puts the whole forward pass 2.1x too high,
    which would report an MFU less than half the real one and never raise anything.
    """
    cfg = TIERS["pilot"]
    f = R.flops_per_example(cfg)
    mem = cfg.lt + cfg.k_max * cfg.lp
    naive = 4.0 * cfg.d * mem ** 2 * cfg.n_enc
    assert naive / f.enc_attn == pytest.approx(65.0, abs=1.0)
    assert (f.forward - f.enc_attn + naive) / f.forward == pytest.approx(2.1, abs=0.1)


def test_the_pilot_mfu_at_the_measured_step_time_is_a_plausible_ratio():
    """A sanity band, not a gate: the gate is `mfu <= 1` at every logged step.

    A count that is an order of magnitude wrong in either direction lands outside [0.1, 0.9], and a
    count wrong by 65x on the encoder-attention term (the test above) lands at 0.18 — inside a naive
    band and outside this one.
    """
    f = R.flops_per_example(TIERS["pilot"])
    got = f.total * 64 / (PILOT_STEP64_MS / 1e3) / (NODE1_PEAK_TFLOPS * 1e12)
    assert 0.10 < got < 0.90
    assert got == pytest.approx(0.381, abs=0.02)


def test_a_constant_flops_per_step_reports_mfu_above_one_on_the_epochs_short_step():
    """GAP-M5-005, as arithmetic. This is why `build_runner` passes `sink=None`.

    `IndexStream` stops at the epoch boundary, so with 192,836 examples and an effective batch of 64
    the last step of every epoch carries 4 examples in ~4/64 of the wall time. `Trainer._log` scales
    a CONSTANT `flops_per_step`, so it reports ~6.1 there — and `metrics.mfu` raises above 1.0, which
    kills the run at step 3,014. Scaling by the examples the step actually carried makes the ratio
    correct, not merely legal.
    """
    f = R.flops_per_example(TIERS["pilot"])
    peak = NODE1_PEAK_TFLOPS * 1e12
    short_examples = CORPUS_V2_EXAMPLES % 64
    short_s = (PILOT_STEP64_MS / 1e3) * short_examples / 64

    with pytest.raises(M.MfuAboveOne):
        M.mfu(model_flops_per_step=f.total * 64, step_s=short_s, peak_flops=peak)
    scaled = M.mfu(model_flops_per_step=f.total * short_examples, step_s=short_s, peak_flops=peak)
    assert scaled == pytest.approx(0.381, abs=0.02), "the short step is as efficient as any other"


# ══ `[S12]`'s declared measurements ══════════════════════════════════════════════════════════════
def test_s12_measurements_emit_the_three_declared_keys_against_the_pre_registered_thresholds(gates):
    """The rows `tools/scoreboard.py` needs, checked against `gates.toml` rather than literals.

    `scoreboard.verify` refuses `green` when a `required_measurements` key is absent from the report
    AND when any row's verdict is `fail`, so both halves matter: the key set has to be exactly the
    three `[S12]` declares, and a value outside its bound has to come back `fail` rather than being
    rounded into range. The COMMAND that produces `detail` does not exist yet (GAP-M5-008); this is
    the arithmetic and the row text, committed beside the code that will call it.
    """
    g = gates["S12"]["thresholds"]
    ok = {"host": "node1",
          "store": {"write_overhead_frac": 0.0009, "query_ms": 3.2, "n_rows": 3_000_000,
                    "n_writes": 2000, "step_ms": 683.8},
          "mfu": {"max": 0.381, "n_steps": 220, "flops": 6.569e11, "step_ms": 683.8,
                  "peak_tflops": NODE1_PEAK_TFLOPS}}
    rows = R.s12_measurements(ok, g)
    assert [r["key"] for r in rows] == list(gates["S12"]["required_measurements"])
    assert all(r["verdict"] == "pass" for r in rows)
    assert all(r["source"] and r["tol"] for r in rows), "a row with no source explains nothing"

    over = {**ok, "store": {**ok["store"], "write_overhead_frac": g["write_overhead_frac_max"] * 2,
                            "query_ms": g["query_ms_max"] + 1},
            "mfu": {**ok["mfu"], "max": 1.0001}}
    assert [r["verdict"] for r in R.s12_measurements(over, g)] == ["fail", "fail", "fail"]

    # A missing half emits no rows for it, so the report renders INCOMPLETE rather than green while
    # silent — which is what `scoreboard.verify`'s absent-measurement check is built on.
    assert [r["key"] for r in R.s12_measurements({"mfu": ok["mfu"]}, g)] == ["train.mfu_reported"]
    assert R.s12_measurements({}, g) == []


# ══ the refusals ═════════════════════════════════════════════════════════════════════════════════
def test_a_gate_run_may_not_use_synthetic_batches():
    """Both routes to the flag, because only one of them is inside the spec.

    `[run].gate` in the file is checked at parse; `--gate` on the command line is not in the resolved
    config at all — deliberately, so the same file hashes the same however it was launched — and
    would slip past a check that only looked at the spec.
    """
    with pytest.raises(R.RunError, match="synthetic"):
        _spec(**{"run.gate": True})
    with pytest.raises(R.RunError, match="synthetic"):
        _spec().check_gate(True)                       # the `--gate` route
    assert R.RunSpec.load(CONFIGS / "smoke.toml").config_hash() == \
           R.RunSpec.load(CONFIGS / "smoke.toml").config_hash(), \
        "--gate must not move config_hash, or one file becomes two experiments"


def test_a_gate_run_must_declare_the_card_its_peak_belongs_to():
    """An empty `hardware.gpu_name` is this repo's way of saying "the MFU here is not a §2.2 figure",
    which is exactly what a gate run may not say. `configs/smoke.toml` and `tiny.toml` say it."""
    for name in ("smoke", "tiny"):
        assert R.RunSpec.load(CONFIGS / f"{name}.toml").gpu_name == ""
    cfg = config_mod.resolve(CONFIGS / "pilot40m.toml")
    cfg["run"]["gate"] = True
    cfg["hardware"]["gpu_name"] = ""
    with pytest.raises(R.RunError, match="hardware.gpu_name"):
        R.RunSpec.from_resolved(cfg)


def test_a_gate_run_from_a_dirty_tree_is_refused(host, store, monkeypatch):
    """`metrics.open_run(gate=True)` is the refusal; this asserts `run.py` actually wires it.

    A non-gate run from a dirty tree is normal and is recorded honestly as `git_dirty = 1` — the
    asymmetry is the point, and testing only the refusal would leave the honest half unasserted.
    """
    monkeypatch.setattr(R, "git_dirty", lambda repo: True)
    monkeypatch.setattr(R, "git_sha", lambda repo: "a" * 40)
    spec = _spec()
    prov = R.build_provenance(spec, host)
    assert prov.git_dirty is True
    with pytest.raises(M.DirtyTreeRefused, match="GATE"):
        store.open_run(prov, gate=True)
    assert store.open_run(prov, gate=False).run_id == prov.run_id


def test_a_gate_run_whose_tree_names_no_commit_is_refused(host, store, monkeypatch):
    monkeypatch.setattr(R, "git_dirty", lambda repo: False)
    monkeypatch.setattr(R, "git_sha", lambda repo: "unknown")
    with pytest.raises(M.DirtyTreeRefused, match="unknown"):
        store.open_run(R.build_provenance(_spec(), host), gate=True)


def test_a_tier_this_host_may_not_claim_is_refused_on_cuda_and_allowed_on_cpu(host):
    """`config/hosts/hyperlolipop.toml` allows `tiny` only, and says why in the file: pilot-40M's
    peak would FIT in 16 GB, and a peak-VRAM assertion measured on a laptop part at a 150 W cap is
    not the assertion §2.2 makes. A CPU run claims nothing about a card and is exempt."""
    spec = _spec(**{"run.tier": "pilot40m"})
    with pytest.raises(R.RunError, match="does not allow tier"):
        R.check_host_allows(spec, host, "cuda")
    R.check_host_allows(spec, host, "cpu")
    R.check_host_allows(_spec(**{"run.tier": "tiny"}), host, "cuda")


def _splits_beside(shard, n=192_836, n_train=168_807):
    """`decls.txt` + `splits.json` for a fake shard, so `data.split` can be resolved.

    `configs/pilot40m.toml` declares the three-way hold-out, so `shard_identity` now partitions the
    shard to learn the TRAINABLE count — the denominator of `steps_per_epoch` once a split exists.
    The names are distinct here because these tests are about the manifest contract; the duplicate-
    name hazard has its own test in `test_data_splits.py`.
    """
    decls = [f"D{i}" for i in range(n)]
    (shard / "decls.txt").write_text("\n".join(decls) + "\n", encoding="utf-8")
    (shard / "splits.json").write_text(json.dumps({"assignment": {
        d: {s: ("train" if i < n_train else "test")
            for s in ("file", "temporal", "novel_premises")}
        for i, d in enumerate(decls)}}), encoding="utf-8")


def test_a_corpus_rebuild_that_moves_n_examples_is_refused(host):
    """`data.n_examples` is declared so it lands inside `config_hash` and therefore inside every
    checkpoint. The manifest is what actually ships. A silent disagreement is a run whose
    `steps_per_epoch` was derived from a corpus it is not training on."""
    shard = host.shard_root / "corpus_v2"
    shard.mkdir(parents=True)
    (shard / "manifest.json").write_text(
        json.dumps({"n_examples": 192_836, "corpus_id": "9831f3a0501bc66a"}), encoding="utf-8")
    _splits_beside(shard)
    spec = R.RunSpec.from_resolved({**config_mod.resolve(CONFIGS / "pilot40m.toml")})
    ident = R.shard_identity(host, spec)
    assert ident["corpus_id"] == "9831f3a0501bc66a" and len(ident["shard_manifest_sha"]) == 64
    assert ident["n_examples"] == 168_807 and ident["shard_n_examples"] == 192_836, \
        "with a split declared the identity's `n_examples` is the TRAINABLE count"
    assert len(ident["splits_sha"]) == 64, "splits.json decides what is trained on; it is hashed"

    # The rebuild that moves the count is refused whether it moves the SHARD or the PARTITION —
    # both change `steps_per_epoch`, and only the first one used to be visible.
    _splits_beside(shard, n_train=160_000)
    with pytest.raises(R.RunError, match="Refusing"):
        R.shard_identity(host, spec)
    _splits_beside(shard)
    (shard / "manifest.json").write_text(
        json.dumps({"n_examples": 182_250, "corpus_id": "6776fcb5c8fd4521"}), encoding="utf-8")
    with pytest.raises(R.RunError, match="Refusing"):
        R.shard_identity(host, spec)


def _shard_with(host, extra=None, n=192_836):
    shard = host.shard_root / "corpus_v2"
    shard.mkdir(parents=True, exist_ok=True)
    meta = {"n_examples": n, "corpus_id": "9831f3a0501bc66a"}
    if extra is not None:
        meta["extra"] = extra
    (shard / "manifest.json").write_text(json.dumps(meta), encoding="utf-8")
    _splits_beside(shard, n=n)
    return R.RunSpec.from_resolved({**config_mod.resolve(CONFIGS / "pilot40m.toml")})


def test_a_pre_contract_shard_is_recorded_for_a_scratch_run_and_refused_for_a_gate_one(host):
    """`git_dirty`'s doctrine, applied to the corpus: recorded for every run, refused for the one
    whose whole value is attributability.

    Every shard built before the input digests landed has no `deps_sha` — corpus_v2 included — so
    refusing outright would stop `configs/pilot40m.toml` from running on the day this landed, and a
    guard that blocks the shipped config on day one is a guard that gets reverted. The decision is
    taken BEFORE any artifact is hashed, so a laptop with no `$data_root` can still resolve a
    scratch run rather than being made to hash a corpus it does not have.
    """
    spec = _shard_with(host)
    assert R.shard_identity(host, spec)["corpus_inputs"] == "unrecorded"
    with pytest.raises(R.RunError, match="records no corpus input digests"):
        R.shard_identity(host, spec, gate=True)


def test_a_shard_built_from_different_deps_than_this_host_holds_is_refused(host, tmp_path,
                                                                           monkeypatch):
    """The hole `corpus_id` could not see, and the reason `n_examples` is not a proxy for it.

    `ShardSource.from_host` reads `deps.jsonl` and `records.jsonl` LIVE — `premise_universe` for
    every slot's text, `_modules_of` for the distractor pools, `load_deps` for the gold sets — so a
    `deps.jsonl` that gains one entry for one theorem and loses one from another leaves
    `n_examples` exactly fixed while moving the labels of two examples. Before `deps_sha` entered
    `corpus_id` nothing compared them: `corpus_id`, `shard_manifest_sha` and `config_hash` were all
    equal and `ProvenanceDrift` compares an id that did not move.
    """
    records, deps = tmp_path / "records.jsonl", tmp_path / "deps.jsonl"
    records.write_bytes(b"records\n")
    deps.write_bytes(b"deps\n")
    monkeypatch.setattr("scmd.data.cli._corpus_inputs", lambda a: (None, records, deps))

    live = build_mod.corpus_input_shas(records=records, deps=deps)
    assert R.shard_identity(host, _shard_with(host, extra=dict(live)))["corpus_inputs"] == "verified"

    deps.write_bytes(b"deps, regenerated\n")            # the artifact moved under the shard
    with pytest.raises(R.RunError, match="different corpus bytes"):
        R.shard_identity(host, _shard_with(host, extra=dict(live)))


def test_the_corpus_refusal_names_which_input_moved(host, tmp_path, monkeypatch):
    """Named keys rather than one collapsed digest over the set: when a manifest stops matching,
    the operator needs to be told WHICH input moved, or the fix is a bisection."""
    records, deps = tmp_path / "records.jsonl", tmp_path / "deps.jsonl"
    records.write_bytes(b"records\n")
    deps.write_bytes(b"deps\n")
    monkeypatch.setattr("scmd.data.cli._corpus_inputs", lambda a: (None, records, deps))
    stale = dict(build_mod.corpus_input_shas(records=records, deps=deps))
    stale["deps_sha"] = "0" * 64

    with pytest.raises(R.RunError) as exc:
        R.shard_identity(host, _shard_with(host, extra=stale))
    assert "deps_sha" in str(exc.value) and "records_sha" not in str(exc.value)
    assert "make shards" in str(exc.value)


def test_the_corpus_digests_are_not_config_keys_and_the_arms_stay_matched(host):
    """A declared hash is a hash the operator can edit to satisfy the check, so the comparison must
    be artifact-to-shard and never artifact-to-config. Keeping them out of `_SCHEMA` is also what
    keeps `matched_pair_diff(pilot40m, ar40m)` empty — R4's matched pair is asserted mechanically
    over `MATCHED_FIELDS`, and a new declared `data` key would join that tuple's neighbourhood and
    have to be kept equal by hand across two files."""
    assert "deps_sha" not in R._SCHEMA["data"] and "records_sha" not in R._SCHEMA["data"]
    assert "deps_sha" not in R.MATCHED_FIELDS and "records_sha" not in R.MATCHED_FIELDS
    pilot = R.RunSpec.load(CONFIGS / "pilot40m.toml")
    ar = R.RunSpec.load(CONFIGS / "ar40m.toml")
    assert R.matched_pair_diff(pilot, ar) == {}


def test_a_refusal_prints_its_reason_rather_than_a_traceback(host, capsys):
    """The reader is `journalctl -u scmd-train@pilot40m` at 3 a.m.

    Every `RunError` here already says what is wrong and what to do; a stack trace above it buries
    the message and adds nothing, because the frame that raised is never the interesting part of a
    refusal. Exit 2, not 1, so a refusal can be told apart from a training divergence.
    """
    code = R.main(["--config", str(CONFIGS / "smoke.toml"), "--set", "optim.lr_peak=1e-3"])
    assert code == 2
    err = capsys.readouterr().err
    assert "no such key" in err and "Traceback" not in err


def test_dry_run_reports_a_missing_shard_instead_of_raising(host, capsys):
    """`--dry-run` exists to inspect a config on whatever host you are on, and the laptop has no
    `$data_root/shards` at all — so the one command whose job is "resolve and print" must not be the
    one that cannot run here."""
    assert R.main(["--config", str(CONFIGS / "pilot40m.toml"), "--dry-run"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert "unavailable" in out["shard"] and "no shard manifest" in out["shard"]["unavailable"]
    assert out["spec"]["total_steps"] == 263_800
    assert out["flops_per_example"]["total"] > 0


def test_a_missing_shard_names_the_path_and_the_alternative(host):
    spec = R.RunSpec.load(CONFIGS / "pilot40m.toml")
    with pytest.raises(R.RunError, match="no shard manifest"):
        R.shard_identity(host, spec)


# ══ provenance ═══════════════════════════════════════════════════════════════════════════════════
def test_the_provenance_row_carries_everything_the_matched_comparison_needs(host):
    """"The AR baseline saw the same data" is checkable only if the identity is recorded when the
    run STARTS. Every field in `REQUIRED_PROVENANCE` is populated here, and the four the plan names
    explicitly — corpus_id, config_hash, git_sha, git_dirty — are asserted by name."""
    prov = R.build_provenance(_spec(), host)
    prov.check()
    for f in M.REQUIRED_PROVENANCE:
        assert str(getattr(prov, f)).strip(), f
    assert prov.corpus_id.startswith("synthetic:")
    assert len(prov.config_hash) == 64
    assert isinstance(prov.git_dirty, bool)
    assert prov.tokenizer_id.startswith("ms16k:")
    assert prov.clip_norm == 1.0, "the pre-clip audit needs the threshold from the store alone"


def test_the_run_id_carries_both_hashes_so_two_runs_are_distinguishable(host):
    a = R.build_provenance(_spec(), host, stamp="20260803T000000Z")
    b = R.build_provenance(_spec(**{"optim.peak_lr": 6e-4}), host, stamp="20260803T000000Z")
    assert a.run_id != b.run_id, "two runs differing only in a hyperparameter must differ in `ls`"
    assert a.run_id.startswith("tiny-scmd-20260803T000000Z-")
    assert "/" not in a.run_id


def test_the_synthetic_corpus_id_says_it_is_synthetic(host):
    """A corpus id that looked like a real one would let a synthetic run be compared with a real one
    in the `comparison` table, where nothing else records where the batches came from."""
    assert R.build_provenance(_spec(), host).corpus_id.startswith("synthetic:")


# ══ the batch source ═════════════════════════════════════════════════════════════════════════════
def test_the_synthetic_source_is_pure_in_the_example_index():
    """`IndexStream` hands out a permutation, so an example seeded per BATCH would depend on which
    batch it landed in — and S11's bitwise-resume property would stop being testable through it."""
    import torch

    src = R.SyntheticSource(TIERS["perm"], n_examples=64, seed=0)
    a = src([3, 7, 11])
    b = src([11, 3, 7])
    assert torch.equal(a["proof"][0], b["proof"][1])
    assert torch.equal(a["premise"][2], b["premise"][0])


def test_the_synthetic_source_ships_every_field_the_objective_requires():
    """`scmd.model.objective.encode_batch` names the missing key's ROLE rather than raising a
    KeyError, and GAP-M3-001's fix is that none of the three masks has a default anywhere in M3."""
    src = R.SyntheticSource(TIERS["perm"], n_examples=16, seed=0)
    batch = src([0, 1])
    for key in ("target", "target_mask", "premise", "premise_len", "premise_mask", "proof"):
        assert key in batch, key
    cfg = TIERS["perm"]
    assert batch["premise"].shape == (2, cfg.k_max, cfg.lp)
    assert batch["proof"].shape == (2, cfg.ly)
    # A pointer id must occur, or the pointer half of `[vocab ; K]` never sees a gradient.
    assert (batch["proof"] >= cfg.vocab_size).any()
    # `premise_mask` and `premise_len` must agree — a slot marked real with zero tokens pools to the
    # zero vector and is indistinguishable from padding.
    assert bool(((batch["premise_len"] > 0) == batch["premise_mask"]).all())


# ══ the loop, end to end ═════════════════════════════════════════════════════════════════════════
@pytest.mark.cpu_int
def test_every_logged_step_carries_the_pointer_rates_r9_is_read_from(host, store):
    """`[S16].required_measurements` names `run.ptr_frac_pred`, and nothing wrote it.

    The column (`metrics.py`), the chart (`render.py`), the CSV field (`freeze.py`) and the risk
    reading (`queries._r9_state`) were all built; `metrics.synthetic_run` was the only producer in
    the repo, so a real run left the series empty and R9 read "no data" for a hundred epochs. This
    asserts the number reaches the store from a real optimizer step, and that it is a RATE — R9's
    named failures are collapse to ~0 and to ~100%, so a value outside [0, 1] is not a weak signal
    but a wiring error.
    """
    spec = _spec()
    runner = R.build_runner(spec, host, store=store, take_lease=False, supervise=False)
    try:
        runner.fit(4)
        rows = list(store.step_rows(runner.run_id))
    finally:
        runner.close()

    assert rows
    assert all(r.ptr_frac_pred is not None for r in rows), \
        "every step scores positions, so every step has a pointer rate"
    assert all(0.0 <= r.ptr_frac_pred <= 1.0 for r in rows), [r.ptr_frac_pred for r in rows]
    assert all(r.ptr_frac_gold is not None for r in rows)
    assert all(0.0 <= r.ptr_frac_gold <= 1.0 for r in rows)


def test_a_short_run_logs_every_step_with_a_legal_mfu_and_a_preclip_norm(host, store):
    """The whole entrypoint on the smallest model there is. Four properties at once, on purpose:
    every optimizer step produces exactly one row, `mfu <= 1` on all of them (including the epoch's
    short final step), the logged norm is the pre-clip one, and `loss_by_t` keeps its ten buckets
    with unsampled ones NULL rather than 0.0."""
    spec = _spec()
    assert spec.n_examples % spec.effective_batch != 0, "the short final step must actually occur"
    runner = R.build_runner(spec, host, store=store, take_lease=False, supervise=False)
    try:
        runner.fit(spec.steps_per_epoch + 2)      # past at least one epoch boundary
        rows = list(store.step_rows(runner.run_id))
    finally:
        runner.close()

    assert [r.step for r in rows] == list(range(1, spec.steps_per_epoch + 3))
    assert all(0.0 <= r.mfu <= 1.0 for r in rows)
    assert all(len(r.loss_by_t) == M.N_T_BUCKETS for r in rows)
    assert any(v is None for r in rows for v in r.loss_by_t), "an unsampled bucket is NULL, not 0.0"
    assert all(r.grad_norm_postclip == pytest.approx(min(r.grad_norm_preclip, spec.clip_norm))
               for r in rows), "the store's clip check, exercised rather than assumed"
    # The short step is short in TOKENS and still legal in MFU — the two halves of GAP-M5-005.
    short = [r for r in rows if r.step == spec.steps_per_epoch][0]
    full = [r for r in rows if r.step == 1][0]
    assert short.tokens < full.tokens
    assert short.tokens == (spec.n_examples % spec.effective_batch) * runner.trainer.cfg.tokens_per_example


@pytest.mark.cpu_int
def test_set_epoch_reaches_the_source_before_any_index_is_taken(host, store, monkeypatch):
    """Ordering rule 1, wired through `IndexStream.on_epoch_start`.

    A sampler that skips it serves the same permutation every epoch and looks like a healthy run
    with an unusually good training loss. `ScmdDataset` is per-epoch by construction, so the source
    has to be TOLD; the callback is what guarantees it is told before `take()` hands out an index
    from the new permutation. The recording source is patched in before construction, because the
    first thing to check is that epoch 0 is announced too.
    """
    seen: list[tuple[str, int]] = []

    class Recording(R.SyntheticSource):
        def set_epoch(self, epoch: int) -> None:
            seen.append(("set_epoch", int(epoch)))

        def __call__(self, indices):
            seen.append(("batch", len(indices)))
            return super().__call__(indices)

    monkeypatch.setattr(R, "SyntheticSource", Recording)
    spec = _spec()
    runner = R.build_runner(spec, host, store=store, take_lease=False, supervise=False)
    try:
        runner.fit(spec.steps_per_epoch + 1)
    finally:
        runner.close()

    assert seen[0] == ("set_epoch", 0), "epoch 0 must be announced before the first batch"
    roll = [i for i, (k, _) in enumerate(seen) if k == "set_epoch"][1]
    assert seen[roll] == ("set_epoch", 1)
    assert all(k == "batch" for k, _ in seen[1:roll]), "one roll, at the boundary, and only there"
    assert seen[roll + 1][0] == "batch", "the new epoch's first index comes after its permutation"
    # Epoch 0 is `steps_per_epoch - 1` full steps of `accum_steps` micro-batches, then one short
    # step of a single micro-batch — the boundary `IndexStream` refuses to let a step straddle.
    assert roll - 1 == (spec.steps_per_epoch - 1) * spec.accum_steps + 1


@pytest.mark.cpu_int
def test_a_nonfinite_step_is_recorded_and_updates_nothing(host, store):
    """`[S12]`'s "a NaN loss aborts the step WITHOUT updating".

    `Trainer._abort` writes the event through its sink, and `build_runner` gives it none — so this
    also asserts that `Runner.fit` writes it instead. A silently-skipped step is a hole in the record
    that looks like a measurement.
    """
    import torch

    spec = _spec()
    runner = R.build_runner(spec, host, store=store, take_lease=False, supervise=False)
    try:
        runner.fit(2)
        before = [p.detach().clone() for p in runner.trainer.model.parameters()]
        step_before = runner.trainer.step
        real = runner.trainer.loss_fn

        def poisoned(model, batch):
            terms = real(model, batch)
            return type(terms)(loss_sum=terms.loss_sum * float("nan"), denom=terms.denom,
                               n_masked=terms.n_masked, bucket_sums=terms.bucket_sums,
                               bucket_denoms=terms.bucket_denoms)

        runner.trainer.loss_fn = poisoned
        out = runner.trainer.run_step()
        assert out.skipped and runner.trainer.step == step_before
        assert all(torch.equal(a, b) for a, b in zip(before,
                                                     runner.trainer.model.parameters()))
        runner.handle.event("nonfinite_step", {"step": out.step, "reason": out.reason})
        events = store.events(runner.run_id, kind="nonfinite_step")
    finally:
        runner.close()
    assert len(events) == 1 and "non-finite" in json.loads(events[0]["payload_json"])["reason"]


@pytest.mark.cpu_int
def test_resume_restores_the_step_and_rolls_the_index_back_to_it(host, store):
    """The two halves that must happen together.

    `Trainer.resume` restores tensors, RNG and data position and refuses a drifted config;
    `store.resume` deletes the INDEX rows above that step. Skip the second and the steps the crashed
    process logged after its last checkpoint sit in the index beside the ones replacing them — two
    rows per step, and a `latest()` that reads the abandoned trajectory. The JSONL keeps both, which
    is the forensic half.
    """
    spec = _spec(**{"ckpt.every_steps": 4})
    runner = R.build_runner(spec, host, store=store, take_lease=False, supervise=False)
    run_id = runner.run_id
    try:
        runner.fit(10)                     # checkpoints at 4 and 8; 9 and 10 are past the newest
        assert store.n_steps(run_id) == 10
    finally:
        runner.close()

    again = R.build_runner(spec, host, store=store, run_id=run_id, take_lease=False,
                           supervise=False)
    try:
        at = again.resume_latest()
        assert at == 8 and again.trainer.step == 8
        assert store.n_steps(run_id) == 8, "the index must be rolled back to the checkpoint"
        again.fit(2)
        assert store.n_steps(run_id) == 10
    finally:
        again.close()

    # The record keeps the superseded rows: "the run diverged after the crash" stays answerable.
    recorded = [r for r in M.read_jsonl(store.record_path(run_id)).records if r["kind"] == "step"]
    assert len(recorded) == 12
    # Two events, two facts: the store's own `resume` (how many index rows it deleted) and
    # `checkpoint_loaded` (which stem, and what it hashed to).
    assert len(store.events(run_id, kind="resume")) == 1
    loaded = store.events(run_id, kind="checkpoint_loaded")
    assert len(loaded) == 1 and json.loads(loaded[0]["payload_json"])["step"] == 8


@pytest.mark.cpu_int
def test_a_restart_continues_the_same_run_rather_than_starting_a_second_one(host, store, tmp_path):
    """`Restart=on-failure` + `--resume --run-id-file`, end to end.

    Without reading the id file back, a restart mints a NEW run id, looks for checkpoints in a NEW
    empty directory, finds none, and silently begins the 2.4-day run again from step 0 — with the
    first run's 40 hours still on disk under a different name and nothing anywhere saying so. The
    guard against reading a STALE id is the store's, not a heuristic: `config_hash` is immutable
    provenance, so reopening that id under a changed config raises `ProvenanceDrift`.
    """
    import argparse

    rid_file = tmp_path / "run" / "pilot40m.run_id"
    spec = _spec(**{"ckpt.every_steps": 4})
    first = R.build_runner(spec, host, store=store, take_lease=False, supervise=False)
    try:
        first.fit(8)
        rid_file.parent.mkdir(parents=True, exist_ok=True)
        rid_file.write_text(first.run_id + "\n", encoding="utf-8")
    finally:
        first.close()

    args = argparse.Namespace(run_id="", resume=True, run_id_file=str(rid_file))
    assert R._run_id_for(args) == first.run_id
    assert R._run_id_for(argparse.Namespace(run_id="", resume=False,
                                            run_id_file=str(rid_file))) == "", (
        "without --resume a fresh launch must mint a fresh id, or a new experiment silently "
        "inherits the previous one's identity")

    again = R.build_runner(spec, host, store=store, run_id=R._run_id_for(args), take_lease=False,
                           supervise=False)
    try:
        assert again.run_id == first.run_id
        assert again.resume_latest() == 8
        again.fit(2)
    finally:
        again.close()
    assert store.n_steps(first.run_id) == 10
    assert len(store.runs()) == 1, "a restart must not create a second run row"


@pytest.mark.cpu_int
def test_reopening_a_run_id_under_a_changed_config_is_refused(host, store):
    """The other half of the clause above: the stale-id hazard is caught by the store, loudly."""
    spec = _spec()
    runner = R.build_runner(spec, host, store=store, take_lease=False, supervise=False)
    run_id = runner.run_id
    runner.close()
    moved = _spec(**{"optim.peak_lr": 6e-4})
    with pytest.raises(M.ProvenanceDrift, match="config_hash"):
        R.build_runner(moved, host, store=store, run_id=run_id, take_lease=False, supervise=False)


# ── `--branch-from` (V6 generation 1) ────────────────────────────────────────────────────────────
#: `_spec` is 44 examples / effective batch 8 / 4 epochs = 24 steps; a WSD trunk at `decay_frac`
#: 0.25 holds its peak to step 18. The branch leaves at S = 8 and cools over D = 4.
_BR_S, _BR_D = 8, 4


def _trunk_spec(**over):
    return _spec(**{"ckpt.every_steps": 4, "optim.schedule_shape": "wsd",
                    "optim.decay_frac": 0.25, **over})


def _branch_spec(**over):
    from scmd.train.loop import cooldown_recipe

    recipe = cooldown_recipe(_BR_S, _BR_D)
    return _spec(**{"ckpt.every_steps": 4, "optim.schedule_shape": recipe["schedule_shape"],
                    "optim.decay_frac": recipe["decay_frac"],
                    "optim.schedule_total_steps": recipe["schedule_total_steps"],
                    "optim.cooldown_beta2": 0.99, **over})


@pytest.mark.cpu_int
def test_a_branch_logs_from_s_plus_one_under_its_own_id_and_the_same_argv_resumes_it(host, store):
    """`Runner.branch_from`, end to end. The branch is a NEW run id whose first logged step is
    S + 1; its checkpoints carry the lineage; and a second launch with the SAME arguments (what
    `tools/run_until.py` does after a stop) resumes the BRANCH's own newest checkpoint rather than
    re-reading the trunk — which is what makes the queue argv idempotent."""
    from scmd.train import ckpt as ckpt_mod

    trunk = R.build_runner(_trunk_spec(), host, store=store, take_lease=False, supervise=False)
    trunk_id = trunk.run_id
    try:
        trunk.fit(_BR_S)                            # checkpoints at 4 and 8
    finally:
        trunk.close()
    stem = ckpt_mod.stem_for(trunk.paths.ckpt, _BR_S)
    assert ckpt_mod.is_valid(stem)

    bid = f"{trunk_id}-cd{_BR_S}"
    first = R.build_runner(_branch_spec(), host, store=store, run_id=bid, take_lease=False,
                           supervise=False, branch_from=str(stem))
    try:
        assert first.branch_from(stem) == _BR_S
        assert first.trainer.step == _BR_S
        assert first.trainer.lineage["parent_run_id"] == trunk_id
        assert first.trainer.lineage["parent_step"] == _BR_S
        first.fit(2)
        first.checkpoint()                          # what cmd_run does at the end of its slice
    finally:
        first.close()
    assert store.n_steps(trunk_id) == _BR_S, "the trunk's rows are untouched"
    assert store.n_steps(bid) == 2
    rows = [r["step"] for r in M.read_jsonl(store.record_path(bid)).records if r["kind"] == "step"]
    assert rows == [_BR_S + 1, _BR_S + 2], "a branch logs from S + 1, never from 1"
    start = json.loads(store.events(bid, kind="start")[0]["payload_json"])
    assert start["branch"] == {"from": str(stem)}
    assert json.loads(store.events(trunk_id, kind="start")[0]["payload_json"])["branch"] is None
    branched = store.events(bid, kind="branched_from")
    assert len(branched) == 1
    payload = json.loads(branched[0]["payload_json"])
    assert payload["parent_run_id"] == trunk_id and payload["step"] == _BR_S
    assert payload["lineage"]["parent_pt_sha256"] == ckpt_mod.read_meta(stem).pt_sha256
    own = ckpt_mod.latest_valid(first.paths.ckpt)
    assert own is not None and ckpt_mod.read_meta(own).step == _BR_S + 2
    assert ckpt_mod.read_meta(own).lineage["parent_run_id"] == trunk_id

    # Same argv again: the branch has its own checkpoint now, so it is resumed, not re-branched.
    again = R.build_runner(_branch_spec(), host, store=store, run_id=bid, take_lease=False,
                           supervise=False, branch_from=str(stem))
    try:
        assert again.branch_from(stem) == _BR_S + 2
        assert again.trainer.lineage["parent_run_id"] == trunk_id, "a resumed branch keeps its lineage"
        again.fit(2)
    finally:
        again.close()
    assert store.n_steps(bid) == 4
    assert len(store.events(bid, kind="branched_from")) == 1
    assert len(store.events(bid, kind="checkpoint_loaded")) == 1
    assert len(store.events(bid, kind="branch_resumed_own")) == 1
    assert len(store.runs()) == 2, "one trunk row, one branch row"
    assert store.run(bid).config_hash != store.run(trunk_id).config_hash


@pytest.mark.cpu_int
def test_a_cosine_trunk_and_the_parents_own_id_are_refused_as_branch_points(host, store):
    from scmd.train import ckpt as ckpt_mod

    trunk = R.build_runner(_spec(**{"ckpt.every_steps": 4}), host, store=store, take_lease=False,
                           supervise=False)
    trunk_id = trunk.run_id
    try:
        trunk.fit(_BR_S)
    finally:
        trunk.close()
    stem = ckpt_mod.stem_for(trunk.paths.ckpt, _BR_S)
    br = R.build_runner(_branch_spec(), host, store=store, run_id=f"{trunk_id}-cd{_BR_S}",
                        take_lease=False, supervise=False, branch_from=str(stem))
    try:
        with pytest.raises(R.RunError, match="cosine trunk cannot be branched"):
            br.branch_from(stem)
        assert br.trainer.step == 0 and not store.events(br.run_id, kind="branched_from")
    finally:
        br.close()
    # The parent's own id: refused before anything is read, and the message names the alternative.
    same = R.build_runner(_spec(**{"ckpt.every_steps": 4}), host, store=store, run_id=trunk_id,
                          take_lease=False, supervise=False)
    try:
        with pytest.raises(R.RunError, match="own id"):
            same.branch_from(stem)
    finally:
        same.close()


def test_the_cli_refuses_a_branch_without_a_new_run_id(host, tmp_path, capsys):
    """`--branch-from` needs `--run-id` (a branch is a new run), refuses the parent's id, refuses
    an unreadable stem, and refuses two caps at once — each before a store is opened."""
    cfg = tmp_path / "br.toml"
    cfg.write_text(f'include = "{CONFIGS / "smoke.toml"}"\n[run]\ntier = "tiny"\n'
                   'model_tier = "perm"\n', encoding="utf-8")
    assert R.main(["--config", str(cfg), "--branch-from", str(tmp_path / "nowhere")]) == 2
    assert "needs an explicit --run-id" in capsys.readouterr().err
    assert R.main(["--config", str(cfg), "--run-id", "x", "--branch-from",
                   str(tmp_path / "nowhere")]) == 2
    assert "does not exist" in capsys.readouterr().err
    assert R.main(["--config", str(cfg), "--stop-at-step", "5", "--steps", "5"]) == 2
    assert "two caps" in capsys.readouterr().err
    assert R.main(["--config", str(cfg), "--stop-at-step", "-1"]) == 2
    assert ">= 0" in capsys.readouterr().err


@pytest.mark.cpu_int
def test_the_cli_branches_and_stops_at_an_absolute_step(host, store, tmp_path, capsys):
    """The queue argv, as `tools/run_until.py` would relaunch it: `--run-id`, `--branch-from`,
    `--stop-at-step`, `--resume`. Twice. The first launch branches and stops at the absolute
    step; the second finds nothing left to do and resumes the branch's own checkpoint."""
    from scmd.train import ckpt as ckpt_mod
    from scmd.train.loop import cooldown_recipe

    trunk = R.build_runner(_trunk_spec(), host, store=store, take_lease=False, supervise=False)
    trunk_id = trunk.run_id
    try:
        trunk.fit(_BR_S)
    finally:
        trunk.close()
    store.close()                                   # `main` opens the host's store itself
    stem = ckpt_mod.stem_for(trunk.paths.ckpt, _BR_S)
    recipe = cooldown_recipe(_BR_S, _BR_D)
    cfg = tmp_path / "br.toml"
    cfg.write_text(
        f'include = "{CONFIGS / "smoke.toml"}"\n'
        '[run]\ntier = "tiny"\nmodel_tier = "perm"\nepochs = 4\n'
        '[data]\nn_examples = 44\n'
        f'[optim]\nmicro_batch = 4\naccum_steps = 2\nwarmup_steps = 2\n'
        f'schedule_shape = "{recipe["schedule_shape"]}"\ndecay_frac = {recipe["decay_frac"]!r}\n'
        f'schedule_total_steps = {recipe["schedule_total_steps"]}\n'
        '[ckpt]\nevery_steps = 4\n', encoding="utf-8")
    bid = f"{trunk_id}-cd{_BR_S}"
    argv = ["--config", str(cfg), "--run-id", bid, "--branch-from", str(stem),
            "--stop-at-step", str(_BR_S + _BR_D), "--resume"]
    assert R.main(argv) == 0, capsys.readouterr().err
    err = capsys.readouterr().err
    assert f"branched at step {_BR_S}" in err and f"step {_BR_S + _BR_D}" in err
    with M.MetricStore.for_host(host) as st:
        rows = [r["step"] for r in M.read_jsonl(st.record_path(bid)).records if r["kind"] == "step"]
        assert rows == list(range(_BR_S + 1, _BR_S + _BR_D + 1))
    assert R.main(argv) == 0, capsys.readouterr().err
    err = capsys.readouterr().err
    assert f"branched at step {_BR_S + _BR_D}" in err, "same argv: the branch's own checkpoint"
    with M.MetricStore.for_host(host) as st:
        assert st.n_steps(bid) == _BR_D, "nothing left to do past the absolute stop; no over-shoot"
        assert len(st.events(bid, kind="branched_from")) == 1
        assert len(st.events(bid, kind="branch_resumed_own")) == 1
        assert st.run(bid).config_hash != st.run(trunk_id).config_hash


@pytest.mark.cpu_int
def test_a_launch_with_no_cap_ends_at_the_schedule_floor(host, tmp_path, capsys):
    """V07-02 (maintainer decision): with neither `--stop-at-step` nor `--steps`, a run whose
    `optim.schedule_total_steps` is shorter than `epochs x steps_per_epoch` stops where the schedule
    reaches its floor — the v6 trunk's epochs only COVER its 756,900-step schedule (759,352), and the
    unit's argv carries no cap, so an uncapped launch trained on at the floor LR. The `start` event
    records the cap; an explicitly capped run is unchanged."""
    cfg = tmp_path / "wsd.toml"
    cfg.write_text(
        f'include = "{CONFIGS / "smoke.toml"}"\n'
        '[run]\ntier = "tiny"\nmodel_tier = "perm"\nepochs = 4\n'
        '[data]\nn_examples = 44\n'
        '[optim]\nmicro_batch = 4\naccum_steps = 2\nwarmup_steps = 2\nschedule_shape = "wsd"\n'
        'decay_frac = 0.25\nschedule_total_steps = 12\n'
        '[ckpt]\nevery_steps = 4\n', encoding="utf-8")
    spec = R.RunSpec.load(cfg)
    assert (spec.total_steps, spec.schedule_steps) == (24, 12)
    assert R.main(["--config", str(cfg), "--run-id", "uncapped"]) == 0, capsys.readouterr().err
    assert R.main(["--config", str(cfg), "--run-id", "capped",
                   "--stop-at-step", "16"]) == 0, capsys.readouterr().err
    with M.MetricStore.for_host(host) as st:
        for rid, end, stop in (("uncapped", 12, {"by": "optim.schedule_total_steps", "at_step": 12}),
                               ("capped", 16, {"by": "--stop-at-step", "at_step": 16})):
            rows = [r["step"] for r in M.read_jsonl(st.record_path(rid)).records
                    if r["kind"] == "step"]
            assert rows[-1] == end == st.n_steps(rid), (rid, rows[-1])
            assert json.loads(st.events(rid, kind="start")[0]["payload_json"])["stop"] == stop


@pytest.mark.cpu_int
def test_resuming_into_a_rebuilt_corpus_is_refused_by_both_layers(host, store, monkeypatch):
    """Caveat 12 and the config-drift rule, on the axis that is easiest to miss — and it has TWO
    guards, which is worth knowing because they fire in a surprising order.

    `IndexStream.load_position` catches a corpus whose SIZE moved, through the epoch digest. A corpus
    rebuilt to the same size with different contents has the same digest, so `corpus_id` carries the
    difference: it is in `metrics.IMMUTABLE_PROVENANCE`, and it is folded into
    `TrainConfig.resolved()` which `ckpt.require_same_config` compares.

    The STORE fires first, and that is the better outcome than the one this test was written
    expecting: `open_run` refuses before the checkpoint is even opened, so the refusal costs nothing
    and lands before any VRAM is allocated. The checkpoint layer is the second guard and is asserted
    here directly, because it is the one that protects a resume that bypasses the store.
    """
    from scmd.train import ckpt as ckpt_mod

    spec = _spec(**{"ckpt.every_steps": 2})
    runner = R.build_runner(spec, host, store=store, take_lease=False, supervise=False)
    run_id = runner.run_id
    try:
        runner.fit(2)
        assert runner.trainer.cfg.corpus_id.startswith("synthetic:")
        stored = ckpt_mod.load(ckpt_mod.latest_valid(runner.paths.ckpt)).meta.config_resolved
        assert stored["corpus_id"] == runner.trainer.cfg.corpus_id, (
            "the checkpoint must carry the corpus identity, or the second guard has nothing to "
            "compare")
    finally:
        runner.close()

    # The same shard name, the same example count, different bytes -> a different corpus_id.
    monkeypatch.setattr(R, "shard_identity", lambda cfg, sp, gate=False: {
        "corpus_id": "deadbeefdeadbeef", "shard_manifest_sha": "sha1", "n_examples": sp.n_examples})

    # Guard 1, the store, before anything is allocated.
    with pytest.raises(M.ProvenanceDrift, match="corpus_id"):
        R.build_runner(spec, host, store=store, run_id=run_id, take_lease=False, supervise=False)

    # Guard 2, the checkpoint, for a resume that never consulted the store.
    moved = {**stored, "corpus_id": "deadbeefdeadbeef"}
    with pytest.raises(ckpt_mod.ConfigDrift, match="corpus_id"):
        ckpt_mod.require_same_config(stored, moved)


@pytest.mark.cpu_int
def test_a_restart_before_the_first_checkpoint_rolls_the_index_to_zero(host, store):
    """The crash `Restart=on-failure` actually catches, and the one that used to kill the restart.

    A restart fires within seconds, so a crash in the first epoch is a crash BEFORE the first
    checkpoint: `latest_valid` returns None, the trainer genuinely begins at step 0, and every row
    the dead process logged is superseded. Without rolling the index to 0 the very next `log_step`
    hits `AppendOnly` — "step 1 was already logged" — and the restart dies on its first step, in
    exactly the situation a restart exists for. Found by running the unit's own
    `--resume --run-id-file` sequence end to end, not by reading it.
    """
    spec = _spec(**{"ckpt.every_steps": 10_000})       # far beyond what the first run reaches
    first = R.build_runner(spec, host, store=store, take_lease=False, supervise=False)
    run_id = first.run_id
    try:
        first.fit(4)
        assert store.n_steps(run_id) == 4
    finally:
        first.close()

    again = R.build_runner(spec, host, store=store, run_id=run_id, take_lease=False,
                           supervise=False)
    try:
        assert again.resume_latest() is None, "there is no checkpoint, and that must be reported"
        assert store.n_steps(run_id) == 0, "the abandoned rows must leave the INDEX"
        again.fit(3)                                   # would raise AppendOnly without the rollback
    finally:
        again.close()

    assert [r.step for r in store.step_rows(run_id)] == [1, 2, 3]
    discarded = store.events(run_id, kind="resume_from_scratch")
    assert len(discarded) == 1
    assert json.loads(discarded[0]["payload_json"])["steps_discarded"] == 4
    # ...and the record keeps all seven, which is how "it restarted here" stays answerable.
    recorded = [r for r in M.read_jsonl(store.record_path(run_id)).records if r["kind"] == "step"]
    assert len(recorded) == 7


@pytest.mark.cpu_int
def test_the_run_does_not_mark_itself_finished(host, store):
    """`ExecStopPost=finalize` writes the terminal status. A run that finished itself would make a
    killed run and a completed one look the same, which is exactly what the unit's clause buys."""
    spec = _spec()
    runner = R.build_runner(spec, host, store=store, take_lease=False, supervise=False)
    try:
        with runner.handle:
            runner.fit(2)
    finally:
        runner.close()
    assert store.run(runner.run_id).status == "running"


@pytest.mark.cpu_int
def test_leaving_the_handle_with_an_exception_records_failed_and_the_exception(host, store):
    spec = _spec()
    runner = R.build_runner(spec, host, store=store, take_lease=False, supervise=False)
    try:
        with pytest.raises(ZeroDivisionError):
            with runner.handle:
                runner.fit(1)
                raise ZeroDivisionError("a divergence with a name")
    finally:
        runner.close()
    assert store.run(runner.run_id).status == "failed"
    assert store.events(runner.run_id, kind="exception")


@pytest.mark.cpu_int
def test_the_start_event_records_the_realised_cpu_affinity_not_the_requested_one(host, store):
    """`cpuset` is not delegated to node1's user slice, so a pin can fail with no exception. A unit
    that silently fails to pin is a unit whose throughput figures are not reproducible — so the
    REALISED set goes into the run's own record, where a report can read it."""
    spec = _spec(**{"supervise.trainer_cpus": "0-1"})
    runner = R.build_runner(spec, host, store=store, take_lease=False, supervise=False)
    try:
        payload = json.loads(store.events(runner.run_id, kind="start")[0]["payload_json"])
    finally:
        runner.close()
    assert payload["cpu_affinity_requested"] == "0-1"
    assert payload["cpu_affinity"], "an empty realised affinity would mean nothing was recorded"
    assert payload["n_params"] > 0 and payload["flops_per_example"]["total"] > 0
    assert payload["spec"]["steps_per_epoch"] == spec.steps_per_epoch


@pytest.mark.cpu_int
def test_the_training_loop_is_the_only_writer_and_it_drains_the_poll(host, store, monkeypatch):
    """`Runner.fit` calls `Supervisor.pump()` per step — the seam that keeps the store single-writer.

    `MetricStore` has one connection and `sqlite3` enforces `check_same_thread=True`, so the intruder
    poll cannot write from its own thread. It enqueues; the loop drains. Without the `pump()` call
    the queue fills silently and the whole intruder record is empty at exactly the hour it is needed.

    The poll is driven by calling `tick()` DIRECTLY rather than by waiting out its interval. Sleeping
    for a 60 s poll — or racing a shortened one — makes the test's runtime a function of the
    scheduler, which is how a suite acquires a test that passes on a quiet box and hangs on a busy
    one. What is under test is the wiring, and the wiring is exercised exactly the same way.
    """
    from scmd.train import daemon as D

    monkeypatch.setattr(D, "compute_apps",
                        lambda idx, **kw: [D.GpuProcess(999_999, "ollama", 8192.0)])
    # An interval longer than the test can run, so the thread's own timer never fires and the only
    # poll that happens is the one this test performs.
    spec = _spec(**{"supervise.heartbeat_s": 0.0, "supervise.intruder_poll_s": 1e9})
    runner = R.build_runner(spec, host, store=store, take_lease=False, supervise=True)
    try:
        assert runner.supervisor is not None and runner.supervisor.watch is not None
        runner.supervisor.watch.tick()                 # one poll, deterministically
        assert not runner.supervisor.queue.empty(), "the poll produced nothing to drain"
        assert store.events(runner.run_id, kind="intruder") == [], (
            "the poll thread must not reach the store: one connection, check_same_thread=True")
        runner.fit(1)                                  # the loop's `pump()` is the only writer
        events = store.events(runner.run_id, kind="intruder")
    finally:
        runner.close()
    assert len(events) == 1, "one row per intruder, and it must have reached the store"
    assert json.loads(events[0]["payload_json"])["vram_mb"] == 8192.0
    assert store.run(runner.run_id).heartbeat_at is not None, "the beat rides the loop"


# ══ node1 only ═══════════════════════════════════════════════════════════════════════════════════
@pytest.mark.gpu24
def test_the_pilot_at_micro_16_fits_the_card_with_room_for_an_intruder(host, store):
    """`gpu24`, node1. The claim `configs/pilot40m.toml` makes, measured rather than derived.

    §2.3's "VRAM — not binding" is FALSE at `Lp = 80`: P4 measured 21.95 GB of 24 at micro 32. The
    config cuts to 16 and predicts ~11.45 GB. What has to hold is not the prediction to two decimals
    but the property it was chosen for — enough headroom that `ollama` waking up is a recorded
    intruder event rather than an OOM at hour 40.
    """
    import torch

    spec = R.RunSpec.load(CONFIGS / "pilot40m.toml")
    assert spec.micro_batch == 16
    src = R.SyntheticSource(TIERS["pilot"], n_examples=spec.effective_batch * 4, seed=0,
                            device="cuda")
    from scmd.model.objective import MdlmObjective
    from scmd.model.scmd import build as build_model

    torch.cuda.reset_peak_memory_stats()
    model = build_model("pilot").cuda()
    obj = MdlmObjective(p_tac=0.0, seed=0)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-4)
    for micro in range(spec.accum_steps):
        with torch.autocast("cuda", dtype=torch.bfloat16):
            terms = obj(model, src(range(micro * spec.micro_batch,
                                         (micro + 1) * spec.micro_batch)))
        terms.loss_sum.backward()
    opt.step()
    peak_gb = torch.cuda.max_memory_allocated() / 1e9
    assert peak_gb < 16.0, (
        f"peak {peak_gb:.2f} GB at micro 16 leaves under 8 GB on a 24 GB card; the config's "
        "headroom argument does not survive, and the split needs re-deriving")


@pytest.mark.gpu24
def test_the_measured_mfu_is_at_most_one_and_in_the_hand_written_band(host_pilot, store_pilot):
    """`[S12].mfu_le_one` against a real step on the real card, with the hand-written numerator.

    An MFU above 1 means the FLOP count is wrong, not that the card exceeded its own peak — so this
    is a check on `flops_per_example`, run where its inputs are real.
    """
    spec = R.RunSpec.load(CONFIGS / "pilot40m.toml")
    # The warmup MUST shrink with the run. `pilot40m.toml` warms up over 2,000 steps against
    # 301,400, and 1,024 synthetic examples at an effective batch of 64 is 16 steps/epoch — so the
    # shipped warmup is longer than this probe's entire run and `RunSpec` refuses it, which is the
    # check working rather than failing. Scaled here, not disabled: an MFU measured during a
    # zero-LR warmup would be a real step doing no useful arithmetic.
    spec = R.RunSpec.from_resolved({**spec.resolved,
                                    "data": {**spec.resolved["data"], "source": "synthetic",
                                             "n_examples": 1024},
                                    "optim": {**spec.resolved["optim"], "warmup_steps": 4}})
    runner = R.build_runner(spec, host_pilot, store=store_pilot, take_lease=True,
                            supervise=False)
    try:
        runner.fit(12)
        rows = list(store_pilot.step_rows(runner.run_id))[2:]
    finally:
        runner.close()
    assert rows and all(r.mfu <= 1.0 for r in rows)
    assert 0.10 < max(r.mfu for r in rows) < 0.90
    assert all(r.vram_peak_gb is not None and r.vram_peak_gb < 24.0 for r in rows)


@pytest.mark.gpu24
def test_the_logged_grad_norm_series_reads_as_preclip(host_pilot, store_pilot):
    """`[S12].grad_norm_is_preclip` through the store's OWN audit — the live instrument the stage's
    `do_not_proceed_if` names, run against a series this entrypoint produced."""
    spec = R.RunSpec.load(CONFIGS / "pilot40m.toml")
    spec = R.RunSpec.from_resolved({**spec.resolved,
                                    "data": {**spec.resolved["data"], "source": "synthetic",
                                             "n_examples": 4096},
                                    "optim": {**spec.resolved["optim"], "warmup_steps": 20}})
    runner = R.build_runner(spec, host_pilot, store=store_pilot, take_lease=True,
                            supervise=False)
    try:
        runner.fit(220)
        audit = store_pilot.grad_norm_is_preclip(runner.run_id, min_steps=200)
    finally:
        runner.close()
    assert audit.verdict == "preclip", audit.reason


# ══ `[perf]` — the GPU knowledge base's adopted stack, O-1 and O-14 ══════════════════════════════
def test_the_perf_knobs_are_on_exactly_where_they_were_measured_and_off_everywhere_else():
    """The split that survived the 2026-08-04 flip, and the reason it is a split rather than a default.

    This test previously asserted both knobs were OFF everywhere — the inert state the port
    deliberately landed in, so that its own step time was comparable against the committed pin (it
    was: 341.906 against 341.916). That premise is spent. Both are now ON, re-pinned, and the
    invariant worth holding is narrower and more useful.

    ON in `pilot40m` and `main150m` — the two configs that run on node1, the two tiers the 1.516x and
    1.370x were measured at, and the two `[S9]`/`[S16]`/`[S18]` pin against. `ar40m` INCLUDES
    `pilot40m`, so R4's matched arm inherits both and the pair cannot disagree by omission; they are
    in `MATCHED_FIELDS` besides, which catches disagreement by commission.

    OFF in `base`, `smoke` and `tiny`, and this is the half that had to be learned. Defaulting them
    on in `base.toml` looked obviously right and broke fourteen CPU entrypoint tests at once:
    `smoke.toml` is `device = "cpu"` on purpose — "the everywhere config: 200 steps, no card, no
    `$data_root`, no corpus" — and `flex_cross_attention` REFUSES a non-CUDA device, so the one
    config designed to run anywhere would have run nowhere. **A default that is right for two
    multi-day runs is not automatically right for the schema they inherit from.**
    """
    for name in ("pilot40m", "ar40m", "main150m"):
        spec = R.RunSpec.load(CONFIGS / f"{name}.toml")
        assert spec.compile_model is True, f"{name} should carry the adopted stack"
        assert spec.flex_cross_attention is True, f"{name} should carry the adopted stack"
    for name in ("base", "smoke", "tiny"):
        spec = R.RunSpec.load(CONFIGS / f"{name}.toml")
        assert spec.compile_model is False, f"{name} must stay runnable without a card"
        assert spec.flex_cross_attention is False, f"{name} must stay runnable without a card"
    # And the arms still differ in nothing else, which is the claim §9 rests on.
    assert R.matched_pair_diff(R.RunSpec.load(CONFIGS / "pilot40m.toml"),
                               R.RunSpec.load(CONFIGS / "ar40m.toml")) == {}


def test_flex_without_compile_is_refused_because_it_has_never_been_measured():
    """FlexAttention is reached THROUGH Inductor. Uncompiled it falls back to an unfused
    implementation that materialises the full score matrix — torch says so itself — which is the
    exact cost O-14 exists to delete. §4b: "adopt the two together, not separately … there is no
    measurement of flex without compile". So the pairing is refused before anything is allocated,
    rather than producing a run that is slower than its own record and no louder about it."""
    with pytest.raises(R.RunError, match="compile_model = true"):
        _spec(**{"perf.flex_cross_attention": True})
    # The other three corners are all legal: off/off ships, compile alone is O-1 (1.20x pilot), and
    # both on is the adopted stack.
    for compile_on, flex_on in ((False, False), (True, False), (True, True)):
        spec = _spec(**{"perf.compile_model": compile_on,
                        "perf.flex_cross_attention": flex_on})
        assert (spec.compile_model, spec.flex_cross_attention) == (compile_on, flex_on)


def test_the_perf_knobs_are_matched_fields_and_an_unmatched_pair_is_visible():
    """R4 plans ONE RUN PER ARM. Neither knob changes the data, the sampling, the optimiser or a
    parameter — but fusion changes reduction order, so a compiled arm and an eager arm differ
    numerically, and `lee2024fp8` counted 18 of 188 bf16 runs diverging. Matching them costs nothing
    (`ar40m.toml` includes `pilot40m.toml`, so both arms inherit one `[perf]`) and removes a
    question a 2-point result would otherwise have to survive."""
    assert "compile_model" in R.MATCHED_FIELDS
    assert "flex_cross_attention" in R.MATCHED_FIELDS
    assert R.matched_pair_diff(R.RunSpec.load(CONFIGS / "pilot40m.toml"),
                               R.RunSpec.load(CONFIGS / "ar40m.toml")) == {}
    a = _spec(**{"perf.compile_model": True})
    b = _spec()
    assert R.matched_pair_diff(a, b) == {"compile_model": (True, False)}


def test_the_perf_table_is_schema_checked_like_every_other_table():
    """`[perf]` is not a free-form escape hatch: an unread key in it is refused exactly as one in
    `[optim]` is, because a misspelled key in a committed TOML has no override to typo."""
    assert R._SCHEMA["perf"] == ("compile_model", "flex_cross_attention")
    cfg = config_mod.resolve(CONFIGS / "smoke.toml")
    cfg["perf"]["max_autotune"] = True
    with pytest.raises(R.RunError, match="nothing reads"):
        R.RunSpec.from_resolved(cfg)
    cfg = config_mod.resolve(CONFIGS / "smoke.toml")
    del cfg["perf"]["compile_model"]
    with pytest.raises(R.RunError, match="missing"):
        R.RunSpec.from_resolved(cfg)


def test_build_runner_calls_compile_after_to_device_and_never_with_max_autotune(host, store,
                                                                                 monkeypatch):
    """The wiring, at the narrowest tier. The point is that `perf.*` reaches the MODEL and not just
    the record: a config key that lands in `config_hash` and nowhere else is the "no error, no
    speedup" failure with a paper trail.

    `compile_model` is stubbed rather than run — Inductor on a laptop CPU is ~5 s for a first call
    at this tier and this is the `unit` budget — so what is asserted is that `build_runner` calls
    it, with the default mode, on a model whose parameters are already on the run's device.
    `tests/unit/test_model_scmd.py` runs the real compile and checks the equivalence.
    """
    pytest.importorskip("torch")
    import scmd.model.scmd as S

    seen: list[Any] = []

    def stub(model, *, mode):
        seen.append((str(next(model.parameters()).device), mode))
        return model

    monkeypatch.setattr(S, "compile_model", stub)
    runner = R.build_runner(_spec(**{"perf.compile_model": True}), host, store=store,
                            take_lease=False, supervise=False)
    try:
        assert seen == [("cpu", "default")], seen
    finally:
        runner.close()


def test_flex_on_a_non_cuda_run_is_refused_by_name_rather_than_by_torch(host, store):
    """FlexAttention has no CPU backward, and Inductor has no CPU lowering for it either.

    Both are live facts about torch 2.13, pinned in `tests/unit/test_model_layers.py`. Without this
    refusal a `perf.flex_cross_attention = true` run on a CPU host dies at its first forward with
    `LoweringException: ValueError: not enough values to unpack` — an error that names neither the
    config key nor the reason. `run.py` knows both, so it says both, before anything is allocated.
    """
    pytest.importorskip("torch")
    with pytest.raises(R.RunError, match="needs a CUDA device"):
        R.build_runner(_spec(**{"perf.flex_cross_attention": True, "perf.compile_model": True,
                                "run.device": "cpu"}),
                       host, store=store, take_lease=False, supervise=False)


def test_universe_for_returns_the_intersection_and_none_without_a_split(host):
    """The seam the loop's universe comes from, tested where the loop's own test cannot reach it.

    `test_the_shard_the_runner_reads_is_the_train_side_of_a_split` asserts the config and the
    `IndexStream`; neither notices if `universe_for` simply returns `None` — the run would then
    train on the whole shard while every count in the config said otherwise. Found by perturbation:
    stubbing this function out left the entire suite green.

    A stub reader, because the function needs `reader.decls` and nothing else: building a real
    `ShardReader` here would memory-map arrays to test a partition.
    """
    class _Reader:
        # a ShardReader always carries a manifest; `universe_for` reads `extra.view` off it
        manifest = type("M", (), {"extra": {}})()

        def __init__(self, decls):
            self.decls = decls

    shard = host.shard_root / "corpus_v2"
    shard.mkdir(parents=True, exist_ok=True)
    _splits_beside(shard, n=100, n_train=70)
    spec = R.RunSpec.load(CONFIGS / "pilot40m.toml")
    decls = [f"D{i}" for i in range(100)]

    rows = R.ShardSource.universe_for(host, spec, _Reader(decls))
    assert rows == tuple(range(70)), "the train-side rows themselves, in shard order"

    # No split declared -> None, which is what makes `IndexStream` reproduce `range(n)` bitwise and
    # keeps every synthetic and smoke tier running on a host with no `splits.json`.
    cfg = config_mod.resolve(CONFIGS / "pilot40m.toml")
    whole = R.RunSpec.from_resolved({**cfg, "data": {**cfg["data"], "split": ""}})
    assert R.ShardSource.universe_for(host, whole, _Reader(decls)) is None

    # A split that selects nothing is REFUSED rather than trained on. `split_indices` returns an
    # empty tuple for a partition that names no train-side row, and an empty universe would make
    # `IndexStream` raise a `n_examples must be positive` far from the cause.
    (shard / "splits.json").write_text(json.dumps({"assignment": {
        d: {s: "test" for s in ("file", "temporal", "novel_premises")} for d in decls}}),
        encoding="utf-8")
    with pytest.raises(R.RunError, match="selects 0 of 100"):
        R.ShardSource.universe_for(host, spec, _Reader(decls))


def test_the_shard_the_runner_reads_is_the_train_side_of_a_split():
    """GAP-RUNS-004, CLOSED at S17-prep. The loop must draw from a TRAIN side, not the whole corpus.

    This was `xfail(strict=True)` from S16 until the split landed, which is the whole point of that
    marker: closing the gap turned the suite RED and forced the report to be re-emitted rather than
    letting a fixed defect sit behind a stale comment.

    §7.3 is why it matters. `novel_premises` is the sharpest split for a pointer-head model, and
    R1's action if the model is reciting is "stop; fix splits; re-run" — a model trained on its own
    eval set is exactly the case R1 exists to detect, so R1 could not detect it.

    Asserted at THREE levels, because the config alone was what the old version checked and a config
    that declares a hold-out the loop ignores is the defect wearing a fix.
    """
    from scmd.train.loop import IndexStream, steps_per_epoch

    spec = R.RunSpec.load(CONFIGS / "pilot40m.toml")
    # 1. the config commits to the intersection, and to the count that follows from it
    assert spec.split_names == ("file", "temporal", "novel_premises"), (
        "one split is not enough: `[S17]` scores ONE checkpoint on all three, so a row is trainable "
        "only in the intersection — holding out `file` alone leaves `novel_premises` test rows in "
        "training and condition 3 goes on measuring nothing")
    assert spec.n_examples == TRAINABLE_EXAMPLES < CORPUS_V2_EXAMPLES
    assert spec.steps_per_epoch == steps_per_epoch(TRAINABLE_EXAMPLES, 64) == 2_638

    # 2. the loop draws from THOSE ROWS and from no others — the half the config cannot promise.
    universe = (7, 9, 1_000, 192_835)
    stream = IndexStream(len(universe), run_seed=spec.seed, epoch=0, universe=universe)
    drawn = stream.take(len(universe))
    assert set(drawn) == set(universe), "every drawn index is a row of the universe"
    assert len(set(drawn)) == len(universe), "and each exactly once per epoch"

    # 3. the digest fingerprints WHICH rows, not just how many — so a resume across a re-partition
    #    of equal size is refused rather than silently accepted.
    other = IndexStream(len(universe), run_seed=spec.seed, epoch=0, universe=(7, 9, 1_000, 5))
    assert other.index_sha256 != stream.index_sha256
    # and with no universe the permutation is bitwise what it always was, so S11's fixtures stand
    plain = IndexStream(len(universe), run_seed=spec.seed, epoch=0)
    assert plain.index_sha256 == IndexStream(len(universe), run_seed=spec.seed,
                                             epoch=0, universe=range(len(universe))).index_sha256


# ── GAP-RUNS-016: a run and its shard must agree about the vocabulary ────────────────────────────
def _shard_dir(tmp_path, *, tokenizer_key: str, vocab_size: int, extra: dict | None = None):
    """A manifest-only shard directory: enough for the contract check, which reads nothing else."""
    from scmd.common.ids import tokenizer_id
    from scmd.data.shard import MANIFEST, SHARD_SCHEMA, ShardGeometry
    from scmd.tok.artifacts import artifact_path

    d = tmp_path / "corpus_x"
    d.mkdir()
    (d / MANIFEST).write_text(json.dumps({
        "schema": SHARD_SCHEMA, "corpus_id": "0" * 64, "n_examples": 3, "split": "all", "seed": 0,
        "tokenizer_id": tokenizer_id(artifact_path(tokenizer_key)),
        "geometry": ShardGeometry(vocab_size=vocab_size).as_dict(),
        "array_sha": {}, "extra": extra or {}}), encoding="utf-8")
    return d


def _host(tmp_path):
    import types
    return types.SimpleNamespace(shard_root=tmp_path)


def _spec_on(config_name: str, shard: str = "corpus_x") -> R.RunSpec:
    cfg = config_mod.resolve(CONFIGS / config_name)
    cfg["data"]["shard"] = shard
    return R.RunSpec.from_resolved(cfg)


def test_a_run_whose_tokenizer_and_vocab_are_the_shards_starts(tmp_path):
    from scmd.model.scmd import TIERS

    _shard_dir(tmp_path, tokenizer_key="ms16k", vocab_size=16384)
    spec = _spec_on("pilot40m.toml")
    got = R.check_shard_vocab_contract(spec, _host(tmp_path), TIERS["pilot"])
    assert got["checked"] and got["shard_vocab_size"] == got["model_vocab_size"] == 16384


def test_a_target_pointer_shard_refuses_a_model_without_the_switch(tmp_path):
    """FIRING (corpus_v5c): the manifest says the target carries `V + slot` ids and the model was
    not built to embed them — it would index its vocabulary table past its end."""
    from dataclasses import replace

    from scmd.model.scmd import TIERS

    _shard_dir(tmp_path, tokenizer_key="ms16k", vocab_size=16384,
               extra={"target_pointers": {"n_pointers": 12}})
    spec = _spec_on("pilot40m.toml")
    with pytest.raises(R.RunError, match="target_pointers=False"):
        R.check_shard_vocab_contract(spec, _host(tmp_path), TIERS["pilot"])
    got = R.check_shard_vocab_contract(spec, _host(tmp_path),
                                       replace(TIERS["pilot"], target_pointers=True))
    assert got["checked"] and got["shard_target_pointers"] is True


def test_a_switched_model_refuses_a_text_target_shard(tmp_path):
    from dataclasses import replace

    from scmd.model.scmd import TIERS

    _shard_dir(tmp_path, tokenizer_key="ms16k", vocab_size=16384)
    spec = _spec_on("pilot40m.toml")
    with pytest.raises(R.RunError, match="target_pointers=True"):
        R.check_shard_vocab_contract(spec, _host(tmp_path),
                                     replace(TIERS["pilot"], target_pointers=True))


def test_main150m_as_shipped_is_refused_against_the_shard_it_trained_on(tmp_path):
    """THE ONE THAT WOULD HAVE STOPPED THE 3.96-DAY SPEND. `configs/main150m.toml` asks for ms32k
    and the MAIN tier's 32,768-vocab model; corpus_v2 is ms16k / 16,384. Both facts must be named."""
    from scmd.model.scmd import TIERS

    _shard_dir(tmp_path, tokenizer_key="ms16k", vocab_size=16384)
    spec = _spec_on("main150m.toml")
    with pytest.raises(R.RunError, match="GAP-RUNS-016") as ei:
        R.check_shard_vocab_contract(spec, _host(tmp_path), TIERS["main"])
    msg = str(ei.value)
    assert "ms32k" in msg and "16384" in msg and "32768" in msg and "pointer" in msg


def test_the_eval_only_config_may_decode_but_never_train(tmp_path):
    """`main150m-eval-shardvocab.toml` matches the shard's tokenizer and is REFUSED anyway on the
    model half — its tier is still 32,768-vocab MAIN, so a training run under it would repeat the
    defect with a correct-looking tokenizer field."""
    from scmd.model.scmd import TIERS

    _shard_dir(tmp_path, tokenizer_key="ms16k", vocab_size=16384)
    spec = _spec_on("main150m-eval-shardvocab.toml")
    with pytest.raises(R.RunError, match="vocab_size 32768"):
        R.check_shard_vocab_contract(spec, _host(tmp_path), TIERS["main"])


def test_a_synthetic_source_has_no_shard_and_is_not_checked(tmp_path):
    from scmd.model.scmd import TIERS

    spec = _spec_on("smoke.toml")
    assert spec.source == "synthetic"
    assert R.check_shard_vocab_contract(spec, _host(tmp_path), TIERS["pilot"]) == \
        {"checked": False, "reason": "synthetic source"}


# ── GAP-RUNS-016, the eval half: every consumer reaches the shard through `from_host` ────────────
def test_the_eval_choke_point_refuses_a_mispaired_invocation_by_default(tmp_path):
    """`ShardSource.check_contract` is called by `from_host`, which is how `sampler_screen`,
    `heldout_loss` and every `scmd.eval.cli` path open a shard — the surface `046a38b` left
    explicitly uncovered, and the one the s18 gold-control read 0.30 through."""
    _shard_dir(tmp_path, tokenizer_key="ms16k", vocab_size=16384)
    spec = _spec_on("main150m-eval-shardvocab.toml")     # tokenizer matches; model tier does not
    with pytest.raises(R.RunError, match="GAP-RUNS-016"):
        R.ShardSource.check_contract(_host(tmp_path), spec)


def test_shard_vocab_mode_acknowledges_the_model_half_and_only_that(tmp_path):
    """`--decode-contract shard-vocab` is the forensic decode of a mis-trained checkpoint under
    the shard's own convention. It relaxes the MODEL half only: shard ids decoded with a different
    tokenizer are never an honest reading, so that half has no override short of `run-config`."""
    _shard_dir(tmp_path, tokenizer_key="ms16k", vocab_size=16384)
    spec = _spec_on("main150m-eval-shardvocab.toml")
    got = R.ShardSource.check_contract(_host(tmp_path), spec, decode_contract="shard-vocab")
    assert got["checked"] and got["decode_contract"] == "shard-vocab"
    assert got["shard_vocab_size"] == 16384 and got["model_vocab_size"] == 32768

    # tokenizer half: shard says ms32k, config says ms16k — still refused under shard-vocab
    (tmp_path / "t2").mkdir()
    _shard_dir(tmp_path / "t2", tokenizer_key="ms32k", vocab_size=16384)
    spec2 = _spec_on("pilot40m.toml", shard="t2/corpus_x")
    with pytest.raises(R.RunError, match="data.tokenizer"):
        R.ShardSource.check_contract(_host(tmp_path), spec2, decode_contract="shard-vocab")


def test_run_config_mode_relaxes_both_halves_loudly(tmp_path, capsys):
    """The s18 held-out forensic reads a pointer-blind run under its own broken config on purpose;
    `run-config` is that acknowledgement, and it prints what it waved through."""
    _shard_dir(tmp_path, tokenizer_key="ms16k", vocab_size=16384)
    spec = _spec_on("main150m.toml")                     # both halves mismatched
    got = R.ShardSource.check_contract(_host(tmp_path), spec, decode_contract="run-config")
    assert got["checked"] and got["decode_contract"] == "run-config"
    err = capsys.readouterr().err
    assert "DECODE CONTRACT" in err and "data.tokenizer" in err


def test_an_unknown_decode_contract_is_refused_and_synthetic_is_skipped(tmp_path):
    spec = _spec_on("smoke.toml")
    assert R.ShardSource.check_contract(_host(tmp_path), spec) == \
        {"checked": False, "reason": "synthetic source"}
    _shard_dir(tmp_path, tokenizer_key="ms16k", vocab_size=16384)
    with pytest.raises(R.RunError, match="decode_contract"):
        R.ShardSource.check_contract(_host(tmp_path), _spec_on("pilot40m.toml"),
                                     decode_contract="yes-please")


def test_training_never_reads_the_decode_contract(tmp_path):
    """`check_shard_vocab_contract` — the pre-lease training refusal — has no relaxation parameter
    at all: a forensic decode mode must not be spellable into a training launch."""
    import inspect

    assert "decode_contract" not in inspect.signature(R.check_shard_vocab_contract).parameters


def _guard_runner(events, source="shards", step=0):
    import types
    return types.SimpleNamespace(
        ptr_guard_done=False, ptr_gold_seen=0, ptr_gold_max=0.0,
        spec=types.SimpleNamespace(source=source),
        trainer=types.SimpleNamespace(step=step),
        handle=types.SimpleNamespace(event=lambda kind, payload: events.append((kind, payload))))


def test_fifty_zero_pointer_steps_on_a_real_shard_refuse_the_run():
    """The in-loop half of GAP-RUNS-016: `s18-main150m` logged `ptr_frac_gold = 0.0` from step 1
    and trained 263,800 more. Fifty consecutive zeros now cost a `RunError` instead of 3.96 days."""
    import types

    events: list = []
    r = _guard_runner(events)
    out = types.SimpleNamespace(ptr_frac_gold=0.0)
    with pytest.raises(R.RunError, match="GAP-RUNS-016"):
        for _ in range(R.PTR_GUARD_STEPS):
            R.Runner._ptr_guard(r, out)
    assert events and events[0][0] == "ptr_guard_refused"
    assert r.ptr_gold_seen == R.PTR_GUARD_STEPS and r.ptr_guard_done


def test_one_nonzero_step_in_the_window_clears_the_guard_for_the_run():
    import types

    r = _guard_runner([])
    for i in range(R.PTR_GUARD_STEPS):
        g = 0.0059 if i == 3 else 0.0     # the pilot's measured rate, once
        R.Runner._ptr_guard(r, types.SimpleNamespace(ptr_frac_gold=g))
    assert r.ptr_guard_done and r.ptr_gold_max == pytest.approx(0.0059)
    # and it never looks again
    R.Runner._ptr_guard(r, types.SimpleNamespace(ptr_frac_gold=0.0))
    assert r.ptr_gold_seen == R.PTR_GUARD_STEPS


def test_the_pointer_guard_ignores_synthetic_runs_and_uncounted_steps():
    import types

    r = _guard_runner([], source="synthetic")
    for _ in range(R.PTR_GUARD_STEPS + 1):
        R.Runner._ptr_guard(r, types.SimpleNamespace(ptr_frac_gold=0.0))
    assert r.ptr_gold_seen == 0 and not r.ptr_guard_done
    # a micro-batch whose objective did not count pointer labels is not evidence either way
    r2 = _guard_runner([])
    R.Runner._ptr_guard(r2, types.SimpleNamespace(ptr_frac_gold=None))
    assert r2.ptr_gold_seen == 0


def test_dry_run_reports_the_cuda_refusal_but_the_training_path_still_raises_it(host, capsys):
    """F-17 must stay a refusal where it matters, and stop being one where it does not.

    `resolve_device` refuses a CPU resolution under `run.require_cuda` because a matched-AR arm once
    resolved `"auto"` to `"cpu"` after the card fell off the bus and trained for days on the wrong
    device. That refusal belongs on the path that ALLOCATES. It does not belong on `--dry-run`,
    whose whole job is to resolve and print — and while it was there, node1 (the only host that
    emits reports, and cardless since 2026-08-24) could not run the command, which dragged every
    report emitted there to RED for a reason having nothing to do with the stage.

    So this asserts both halves: the dry run prints the refusal as data, and `resolve_device` — the
    function `build_runner` calls before it allocates anything — still raises.
    """
    import json as _json
    import pytest as _pytest
    from scmd.train.run import RunError, RunSpec, resolve_device

    spec = RunSpec.load(CONFIGS / "pilot40m.toml")
    assert spec.require_cuda, "the fixture depends on this config demanding the card"

    # the training path, unchanged: still a hard refusal wherever the card is absent
    import torch
    if not torch.cuda.is_available():
        with _pytest.raises(RunError, match="require_cuda"):
            resolve_device(spec)

        # the dry run, on the same host and the same config: prints it instead
        assert R.main(["--config", str(CONFIGS / "pilot40m.toml"), "--dry-run"]) == 0
        out = capsys.readouterr().out
        payload = _json.loads(out[out.index("{"):])
        assert str(payload["device"]).startswith("REFUSED:"), payload["device"]
        assert "require_cuda" in payload["device"]


def test_a_fresh_run_over_a_used_run_id_is_refused_before_the_first_step(tmp_path, monkeypatch):
    """THE GAP BETWEEN TWO CORRECT RULES, measured 2026-09-07.

    The store is append-only, so a re-logged step is refused. `Runner.resume` rolls the index to 0
    when there is no checkpoint, which is why a crash-before-first-checkpoint restart works.
    Neither is wrong. But a caller that decides whether to pass `--resume` by looking at the
    CHECKPOINT reaches between them: `tools/sweep.py:487` reads `done = _steps_done(run_id)` and
    passes `--resume` only `if done`, correctly, because `--resume` alone would hand a resumed arm
    1.76x the compute of its peers (GAP-RUNS-022).

    So when a box reboots and takes the checkpoints while the STORE survives, `done == 0`, no
    `--resume` is passed, nothing rolls back, and the arm dies on its first `log_step` with
    `AppendOnly: step 1 was already logged` — after the lease, the model and the source have all
    been paid for. It happened to two arms, and both were the control.

    The refusal names the one command that fixes it, which the `AppendOnly` message could not.
    """
    from scmd.train import metrics as metrics_mod
    from scmd.train.run import RunError

    store = metrics_mod.MetricStore(tmp_path / "m.sqlite3", runs_root=tmp_path / "runs")
    handle = metrics_mod.synthetic_run(store, run_id="arm-ctl", n_steps=8, eval_every=0)
    run_id = handle.run_id

    class _R:
        def __init__(self) -> None:
            self.store = store
            self.run_id = run_id

    from scmd.train.run import Runner

    with pytest.raises(RunError) as ei:
        Runner.refuse_stale_index(_R())
    msg = str(ei.value)
    assert "already has step rows" in msg
    assert "tools/rollback_run.py" in msg
    assert "--resume was not given" in msg


def test_a_run_id_with_no_rows_is_not_refused(tmp_path):
    """The common case must stay silent: a genuinely fresh id has nothing to roll back."""
    from scmd.train import metrics as metrics_mod
    from scmd.train.run import Runner

    store = metrics_mod.MetricStore(tmp_path / "m.sqlite3", runs_root=tmp_path / "runs")

    class _R:
        def __init__(self) -> None:
            self.store = store
            self.run_id = "never-seen"

    Runner.refuse_stale_index(_R())


# ══ V6 (WP-F, review F7): `ckpt.keep_all`, the step-keyed keep-everything switch ═════════════════
def test_keep_all_is_optional_off_by_default_and_on_every_record_the_start_event_carries():
    """Absent from every committed config (so no `config_hash` moves — `test_train_optional_schema`
    proves the frozen six declare no optional key and the tree fixture that `micro.toml` moved by
    the inert keys alone); `False` when absent; and in `as_dict()`, which is what the `start` event
    records as `spec`."""
    spec = _spec()
    assert spec.ckpt_keep_all is False
    assert "keep_all" not in spec.resolved["ckpt"]
    assert spec.as_dict()["ckpt_keep_all"] is False
    for p in sorted(CONFIGS.glob("*.toml")):
        s = R.RunSpec.load(p)
        if p.name.startswith("pilot40m-v6") or p.name.startswith("ar40m-v6"):
            # The v6 trunks and their branches DECLARE it on (r4 row 14, the maintainer's round-3
            # ruling): every checkpoint is kept for the 1x/3x reads. Declared, so `retain = 0` with it.
            assert s.ckpt_keep_all is True and s.resolved["ckpt"]["retain"] == 0, p.name
            continue
        assert s.ckpt_keep_all is False, p.name
        if p.name not in ("micro.toml",) and "micro.toml" not in p.read_text(encoding="utf-8"):
            assert "keep_all" not in s.resolved["ckpt"], f"{p.name} declares keep_all"
    on = _spec(**{"ckpt.keep_all": True, "ckpt.retain": 0, "ckpt.pin_first": 0})
    assert on.ckpt_keep_all is True and on.as_dict()["ckpt_keep_all"] is True
    assert on.config_hash() != spec.config_hash(), "a declared keep_all is a different run"


@pytest.mark.parametrize("over, msg", [
    ({"ckpt.retain": 0}, "without ckpt.keep_all"),
    ({"ckpt.keep_all": True}, "retain"),                                   # retain stays 16
    ({"ckpt.keep_all": True, "ckpt.retain": 0, "ckpt.pin_first": 2}, "pin_first"),
    ({"ckpt.keep_all": True, "ckpt.retain": 0, "ckpt.pin_first": 0, "ckpt.keep_epochs": [1],
      "ckpt.every_steps": 0}, "keep_epochs"),
])
def test_keep_all_and_retain_zero_imply_each_other_and_a_mixed_policy_is_refused(over, msg):
    with pytest.raises(R.RunError, match=msg):
        _spec(**over)


def test_keep_all_is_allowed_under_a_curriculum_because_it_is_keyed_by_step():
    """`keep_epochs` is refused under `[curriculum]` (an epoch is no fixed population there);
    `keep_all` names no epoch and is the switch the v6 arms use."""
    cfg = config_mod.resolve(CONFIGS / "micro.toml")
    cfg["ckpt"] = {**cfg["ckpt"], "every_steps": 100, "retain": 0, "pin_first": 0,
                   "keep_epochs": [], "keep_all": True}
    cfg["optim"] = {**cfg["optim"], "warmup_steps": 10}
    cfg["data"] = {**cfg["data"], "source": "shards"}
    cfg["curriculum"] = {"enabled": True, "total_steps": 1000,
                         "phases": [{"name": "a", "add": ["init"]},
                                    {"name": "b", "add": ["mathlib"], "start_frac": 0.5}]}
    spec = R.RunSpec.from_resolved(cfg)
    assert spec.ckpt_keep_all and spec.curriculum_spec.enabled and spec.ckpt_keep_steps == ()


def test_the_runner_hands_keep_all_to_prune(monkeypatch, tmp_path):
    """`Runner.checkpoint` is where the policy acts (as `test_train_v5e_configs` asserts for
    `keep_steps`); with `keep_all` every call must say so, or `prune` would refuse `keep_last = 0`."""
    from types import SimpleNamespace

    from scmd.train import ckpt as C

    seen: dict[str, Any] = {}
    monkeypatch.setattr(C, "prune", lambda d, **kw: seen.update(kw) or [])
    spec = _spec(**{"ckpt.keep_all": True, "ckpt.retain": 0, "ckpt.pin_first": 0})
    trainer = SimpleNamespace(step=7, save=lambda d, **kw: tmp_path / "step_00000007")
    runner = R.Runner(spec=spec, host=SimpleNamespace(name="h"),
                      store=SimpleNamespace(run=lambda rid: None),
                      handle=SimpleNamespace(run_id="r", event=lambda *a, **k: None),
                      trainer=trainer, source=None, paths=R.RunPaths(tmp_path), flops=None,
                      device="cpu")
    runner.checkpoint()
    assert seen == {"keep_last": 0, "keep_steps": (), "pin_first": 0, "keep_all": True}
    # and the real `prune` under that call keeps everything rather than refusing
    monkeypatch.undo()
    for step in (1, 2, 3):
        stem = C.stem_for(tmp_path, step)
        for p in C._paths(stem):
            p.write_bytes(b"x")
    assert C.prune(tmp_path, **seen) == [] and len(C.list_checkpoints(tmp_path)) == 3
