"""The architecture-search tier, and the guardrails that keep a sweep from producing evidence.

`MICRO` exists because neither existing tier can rank an architecture: `SMALL` is 241K parameters
and exercises structural properties that hold at any width, `PILOT` costs 33.7 h per run on node1.
What makes a ranking transferable is that everything except the architecture is held identical to
the pilot — and what makes a search tier SAFE is that nothing it produces can reach a gate.

The distortion it cannot avoid is asserted here rather than left in a docstring: `V = 16,384` is
fixed by the data contract, so shrinking `d` shrinks the body quadratically and the embedding only
linearly, and `MICRO` carries **39.0%** of its parameters in the embedding against `PILOT`'s 17.8%.
Any depth ranking from this tier has to be read against that number.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent.parent


def _emb_share(c) -> float:
    return c.d * (c.vocab_size + max(c.lt, c.lp) + c.ly + 2) / c.expected_params()


def test_micro_holds_the_pilots_data_contract_and_varies_only_the_architecture():
    """A sweep whose examples differ from the pilot's is measuring a different question.

    `Lt`, `Ly`, `Lp`, `K_MAX` and the vocabulary are what an EXAMPLE is; `d`, `h`, `n_enc`, `n_dec`
    are what the MODEL is. The tier changes only the second set, so the same shard, the same
    tokenizer and the same slot budget feed both.
    """
    from scmd.model.scmd import MICRO, PILOT

    assert (MICRO.lt, MICRO.ly, MICRO.lp, MICRO.k_max) == (PILOT.lt, PILOT.ly, PILOT.lp,
                                                           PILOT.k_max)
    assert MICRO.vocab_size == PILOT.vocab_size == 16384
    assert (MICRO.d, MICRO.h, MICRO.n_enc, MICRO.n_dec) == (256, 8, 3, 4)
    assert MICRO.d % MICRO.h == 0


def test_micro_is_cheap_enough_to_sweep_and_big_enough_to_rank():
    """The two numbers that decide whether the tier is worth having.

    23.5% of the pilot's parameters and 21.3% of its fwd+bwd FLOPs — cheap enough that a batch of
    arms fits a day on one card, and 46x `SMALL`, which is the gap between "exercises a structural
    property" and "has an opinion about depth".
    """
    from scmd.model.scmd import MICRO, PILOT, SMALL
    from scmd.train.run import flops_per_example

    assert MICRO.expected_params() == 11_086_337
    assert 0.20 < MICRO.expected_params() / PILOT.expected_params() < 0.25
    assert MICRO.expected_params() > 40 * SMALL.expected_params()
    rel = flops_per_example(MICRO).total / flops_per_example(PILOT).total
    assert 0.20 < rel < 0.22


def test_the_vocabulary_forces_an_embedding_share_the_pilot_does_not_have():
    """`zhao2026mobilellmr1`'s confound, in this project's own design, as an assertion.

    Its 15-layers-at-140M against `liu2024mobilellm`'s 30 is explained by a 128k vocabulary taking
    52.6% of the model — not by a reversal on depth. SCMD's ms16k puts 17.8% there at `PILOT`. At
    `MICRO` it is 39.0%, because `V` cannot shrink without changing `tokenizer_id` and therefore
    `corpus_id`.

    This test exists so that a depth ranking produced at this tier cannot be quoted without the
    number that qualifies it, and so that a future widening of `MICRO` shows up here as a change.
    """
    from scmd.model.scmd import MICRO, PILOT

    assert abs(_emb_share(PILOT) - 0.1832) < 0.001
    assert abs(_emb_share(MICRO) - 0.3902) < 0.001
    assert _emb_share(MICRO) > 2.0 * _emb_share(PILOT)


def test_micro_builds_and_its_matched_ar_arm_has_the_same_parameter_count():
    """§9's matched-baseline claim must hold at the search tier too, or a sweep cannot inform R4."""
    from scmd.model.scmd import MICRO, build

    m = build("micro")
    assert m.n_params() == MICRO.expected_params()
    assert build("micro", causal=True).n_params() == m.n_params()
    assert m.cfg.causal is False


def test_the_micro_config_declares_the_same_corpus_split_and_batch_as_the_pilot():
    """A sweep that held out a different set, or ran a different effective batch, ranks nothing.

    The effective batch is fixed at the pilot's 64 because peak LR is one of the axes a sweep
    varies, and an LR ranking at a different batch is a ranking of a different quantity.
    """
    micro = tomllib.loads((REPO / "configs" / "micro.toml").read_text(encoding="utf-8"))
    pilot = tomllib.loads((REPO / "configs" / "pilot40m.toml").read_text(encoding="utf-8"))
    assert micro["run"]["model_tier"] == "micro" and micro["run"]["tier"] == "micro"
    for k in ("source", "shard", "tokenizer", "split", "n_examples"):
        assert micro["data"][k] == pilot["data"][k], k
    assert (micro["optim"]["micro_batch"] * micro["optim"]["accum_steps"]
            == pilot["optim"]["micro_batch"] * pilot["optim"]["accum_steps"] == 64)
    assert micro["precision"]["autocast"] == pilot["precision"]["autocast"] == "bf16"
    assert micro["perf"]["compile_model"] == micro["perf"]["flex_cross_attention"] is True
    # Retain generously: `pilot40m.toml`'s `retain = 16` is what deleted the SCMD arm's epochs
    # 17-84 permanently, and a held-out curve over a swept run is the reason to run it at all.
    assert micro["ckpt"]["retain"] >= 32


def test_the_laptop_may_run_micro_and_still_cannot_produce_a_gated_row():
    """The guardrail. Extending `tiers_allowed` is only safe because `gpu24` is a separate refusal.

    A search tier on a 16 GB card is legitimate — ranking configurations needs neither node1's peak
    VRAM nor its clocks. What must remain impossible is a figure from this card reaching a
    `required_measurement`, and that is enforced by the tier list being orthogonal to the capability
    gate rather than by anyone remembering.
    """
    from scmd.common import paths

    laptop = paths.load_host_config("hyperlolipop")
    node1 = paths.load_host_config("node1")
    assert laptop.gpu.tiers_allowed == ("tiny", "micro")
    assert "pilot40m" not in laptop.gpu.tiers_allowed
    assert laptop.gpu.vram_gb < 23.5 <= node1.gpu.vram_gb
    micro = tomllib.loads((REPO / "configs" / "micro.toml").read_text(encoding="utf-8"))
    # No `gpu_name`, so no peak-TFLOP denominator is claimed for an MFU measured here.
    assert micro["hardware"]["gpu_name"] == ""


def test_the_sweep_plans_equal_compute_per_arm_and_refuses_an_unknown_batch():
    """`--steps` is the budget, because two architectures at equal EPOCHS are not comparable."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("sweep", REPO / "tools" / "sweep.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    plan = mod._plan("lr", 4000, "configs/micro.toml")
    assert len(plan) == 4
    assert {j["steps"] for j in plan} == {4000}
    assert len({j["run_id"] for j in plan}) == 4
    assert all(j["run_id"].startswith("sweep-lr-") for j in plan)
    with pytest.raises(SystemExit, match="unknown batch"):
        mod._plan("nope", 10, "configs/micro.toml")
    # The batches are code, not shell arguments: an arm list that can be typed is one nobody can
    # reproduce from the repo.
    assert set(mod.BATCHES) == {"lr", "warmup", "wd", "arch", "s30_screen", "s33_screen",
                                "s33_screen_s1", "s34_screen", "s34_screen_s1",
                                "s34_null", "s34_null_s1", "s30_screen_s1",
                                "s30_telebag_s2", "s30_telebag_s3",
                                # [S37], 2026-09-07: the six-card round's config screen. The
                                # FIRST batches in this dict that are not micro-tier — `--config
                                # configs/pilot40m-screen.toml`, 21,104 steps = 8 pilot epochs —
                                # because the micro screen's rankings do not transfer
                                # (`doc/ceiling-review-2026-09.md` §3.3: gains shrink ~3.5x and the
                                # order inverts between micro and pilot). FIVE seeds because there
                                # are five cards to run them on and one seed per card is what keeps
                                # every arm-vs-control contrast within a card — see `_S37_ARMS`.
                                # They are EXPANDED from one arm list rather than typed out five
                                # times, which is why this pin matters more than usual: it is the
                                # only place the expansion's result is asserted.
                                "s37_screen", "s37_screen_s1", "s37_screen_s2",
                                "s37_screen_s3", "s37_screen_s4",
                                # [S38]/P17, 2026-09-18: the pad/eos/CART screen. These four exist
                                # only once `phase1_realised` is in tests/fixtures/p17_prereg.json
                                # — `_p17_batches` returns {} without it, which is the rule that an
                                # arm cannot launch on a value nobody measured. So this pin is
                                # load-bearing in BOTH directions: it catches the block landing
                                # without this test moving (how it was caught), and it catches the
                                # block being deleted out from under four registered batches.
                                "p17_screen", "p17_screen_s1",
                                "p17_screen_s2a", "p17_screen_s2b"}

    # The tele-bag follow-up is TWO arms, not seven: the contrast is a model change on the control's
    # own shard, so `ctl` is the only companion it needs, and the other five would cost 8 h to
    # answer nothing. Both extra seeds must match the screen's arms exactly but for the seed.
    for b, sd in (("s30_telebag_s2", "2"), ("s30_telebag_s3", "3")):
        arms = dict(mod.BATCHES[b])
        assert len(arms) == 2, b
        assert all(o.get("seed") == sd for o in arms.values()), b
        assert {k: v for k, v in arms[f"s30s{sd}-tele-bag"].items() if k != "seed"} == {
            "run.model_tier": "micro_sig"}, b
        assert {k: v for k, v in arms[f"s30s{sd}-ctl"].items() if k != "seed"} == {}, b

    # [S30]'s second seed had to exist before its FIRST seed ran: the stanza has required
    # `screen_seed_confirm = 2` since 2026-08-21 while no such batch existed, so the arms that get
    # confirmation would otherwise have been picked after seeing the first ranking. Both seeds carry
    # all seven arms and differ in nothing but the seed.
    s30, s30s1 = dict(mod.BATCHES["s30_screen"]), dict(mod.BATCHES["s30_screen_s1"])
    assert len(s30) == len(s30s1) == 7
    for arm, over in s30.items():
        twin = s30s1["s30s1-" + arm[len("s30-"):]]
        assert twin.get("seed") == "1", arm
        assert {k: v for k, v in twin.items() if k != "seed"} == over, arm

    # [S34]'s attribution triple: the two screen arms re-trained beside the control ON ONE CARD, so
    # the comparison prices the switch rather than the host. All three share the d8 shard and differ
    # only in `run.model_tier` — micro / micro_dual / micro_null.
    n34 = dict(mod.BATCHES["s34_null"])
    assert len(n34) == 3
    assert {a: o.get("run.model_tier", "micro") for a, o in n34.items()} == {
        "s34n-d8-tok": "micro", "s34n-d8-dual": "micro_dual", "s34n-d8-null": "micro_null"}
    shards = {o["data.shard"] for o in n34.values()}
    assert shards == {"corpus_v2_ms16ks_d8"}, shards

    # [S34]'s screen is six arms and the ONLY axis it varies is the readout: every `*-dual` arm has
    # a `*-tok` twin on the same shard at the same steps, so the pair differs in how a slot is
    # pooled into its pointer key and in nothing else. A screen without the twins could only compare
    # a channel against no channel, which [S33]'s screen already did and which says nothing about
    # the readout.
    s34 = dict(mod.BATCHES["s34_screen"])
    assert len(s34) == 6
    for arm, over in s34.items():
        assert over.get("run.model_tier", "micro") == ("micro_dual" if arm.endswith("-dual")
                                                       else "micro"), arm
    for stem in ("d8", "cdepth"):
        tok, dual = s34[f"s34-{stem}-tok"], s34[f"s34-{stem}-dual"]
        assert {k: v for k, v in dual.items() if k != "run.model_tier"} == tok, stem

    # [S33]'s screen is five arms and a PURE DATA contrast: the control, the d8 incumbent re-run on
    # the same card (a cross-host number would be void — GAP-M7-008), and the three content-depth
    # renderings. No arm may vary the architecture, or the dose ordering would be confounded with
    # a capacity change, which is [S30]'s own H1/H2 distinction.
    s33 = dict(mod.BATCHES["s33_screen"])
    assert len(s33) == 5 and s33["s33-ctl"] == {}
    # The second seed covers EVERY arm, not the winners: a batch defined after the first ranking
    # would be choosing which arms deserve confirmation once it knew which ones won.
    s33s1 = dict(mod.BATCHES["s33_screen_s1"])
    assert len(s33s1) == 5
    assert all(v.get("seed") == "1" for v in s33s1.values())
    assert {a.replace("s33s1-", "") for a in s33s1} == {a.replace("s33-", "") for a in s33}
    for arm, sets in s33.items():
        if arm == "s33-ctl":
            continue
        assert set(sets) == {"data.shard", "data.tokenizer", "data.n_examples"}, arm
        assert sets["data.tokenizer"] == "ms16ks", arm
    # `arch` joined on 2026-08-19: the depth ladder, whose arms are `run.model_tier` names
    # rather than `[optim]` values. It reaches the architecture axes this driver's own
    # docstring said were out of reach, and it needed no mechanism here — `run.model_tier` was
    # always a config key, so a NAMED tier beside `MICRO` is reachable by `--set`.
    # `s30_screen` joined on 2026-08-21 by the same route: the WL-channel arms are `encoder_kind`
    # and `sig_bag` variants, again named tiers rather than `[optim]` values. The two batches were
    # added on separate branches and are complementary — depth/width against channels — so this pin
    # is their union rather than either side's.


def test_the_sweep_ranks_on_held_out_loss_and_says_so_in_its_own_artifact():
    """The one property that makes the ranking worth anything.

    The corpus is seen ~100 times by a full run and `eval_metric` was empty across every run this
    project had made until 2026-08-08, so a sweep ranked on training loss would rank memorisation.
    The artifact carries the statement so a reader of the JSON alone cannot mistake it.
    """
    import importlib.util

    spec = importlib.util.spec_from_file_location("sweep", REPO / "tools" / "sweep.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    doc = mod.__doc__.upper()
    assert "HELD-OUT LOSS" in doc and "NOT TRAINING LOSS" in doc
    src = (REPO / "tools" / "sweep.py").read_text(encoding="utf-8")
    assert '"ranked_on":' in src and '"not_a_measurement":' in src
    assert "scmd.eval.heldout" in src or "heldout_loss.py" in src
