"""`v5e-draw --sampler dv` (A6, X-083, WP-E3): an A6 example -> `DvSampler` -> `decode_proof_dv` ->
the verifier -> a `v5e-score` row, end to end on the hand-built A6 view of `test_train_dv_source`.
No Lean and no trained model: the model is FAKED as WP-E2-model's sampler test fakes it (it scores
the example's own gold columns, or — the "wrong" arm — every entry pointer moved one entry on), and the
oracle is faked as WP-D's / WP-I's verifier tests fake it (a candidate is accepted iff it is the
target's gold text, decoded through the same path — the positive control).

Also asserted: the draw manifest's `sampler` block makes `sampler_signature` an A6 one; the CLI
refuses every pairing of `--sampler dv` with a non-A6 config or checkpoint and of a flat sampler
with an A6 one; the statement-binder names come from the database's `stmt_locals` through the
view's own target links.
"""
from __future__ import annotations

import argparse
import contextlib
import json
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

import test_train_dv_source as TD  # noqa: E402
import test_train_v5e as TV  # noqa: E402

from scmd.common.schemas import MASK_ID  # noqa: E402
from scmd.eval import v5e_cli as CLI  # noqa: E402
from scmd.eval import v5e_draw as D  # noqa: E402
from scmd.eval.cli import main  # noqa: E402
from scmd.eval.v5e_score import sampler_signature  # noqa: E402
from scmd.lean import v5e_verify as VV  # noqa: E402
from scmd.model.dv import DvLayout, proof_candidates  # noqa: E402
from scmd.model.scmd import TIERS  # noqa: E402
from scmd.report.queries import load_gates, thresholds  # noqa: E402
from scmd.train import dv_source as DS  # noqa: E402

GATE = dict(thresholds(load_gates(), "S43f"))
ARMS, SEEDS = list(GATE["arms"]), list(GATE["seeds"])
IDENT = "node1|cuda:0|NVIDIA GeForce RTX 4090"
MODULE = "Mathlib.Order.Basic"
SHA = "b" * 64
#: draws per target: pass@32 is the reading key, so the paired gain is emitted from 32 draws up
N = 40


@pytest.fixture(autouse=True)
def _dv(monkeypatch):
    monkeypatch.setitem(TIERS, "t_dv", TD.T_DV)
    monkeypatch.setattr(DS, "artifact_is_dynamic", lambda art: True)
    torch.set_num_threads(1)


@pytest.fixture
def src(tmp_path):
    TD.add_dv_table(TV.build_view(tmp_path / "v", v6_slices=True))
    return DS.DvSource.from_host(TV._Host(tmp_path), TD._Spec(), tokens=TD.NO_LOCALS)


class Tok:
    """`decode2`'s stand-in interface: `decode(ids, filled)` writes `filled[k]` at the k-th hole."""

    self_id = TV.SELF

    def decode(self, ids, filled=()):
        it = iter(filled)
        return " ".join(next(it) if i == TV.H_ else f"t{i}" for i in ids)


def name_parts(c):
    return (("s", f"C{c}"),)


class FakeDv:
    """Scores the batch's own gold columns +12 (`wrong`: every entry pointer moved to the next
    entry), under the model's training rule for the proof block and `<mask>` forbidden."""

    def __init__(self, wrong: bool = False):
        self.wrong = wrong
        self.cfg = TD.T_DV

    def encode_dv(self, batch):
        class E:
            pooled = torch.zeros(batch["premise"].shape[0], batch["premise"].shape[1], 1)
            target_states = torch.zeros(batch["target"].shape[0], batch["target"].shape[1], 1)
            gold = batch["proof"]
        return E()

    def dv_layout(self, denc, ly):
        return DvLayout(TD.T_DV.v_out, int(denc.pooled.shape[1]), int(denc.target_states.shape[1]), int(ly))

    def decode_dv(self, denc, y):
        lay = self.dv_layout(denc, y.shape[1])
        gold = denc.gold.clone()
        if self.wrong:
            k = lay.k
            ent = (gold >= lay.entry_base) & (gold < lay.target_base)
            gold = torch.where(ent, lay.entry_base + (gold - lay.entry_base + 1) % k, gold)
        lg = torch.zeros(*y.shape, lay.n_out)
        lg.scatter_(-1, gold.unsqueeze(-1), 12.0)
        lg[..., MASK_ID] = float("-inf")
        prf = lg[..., lay.proof_base:lay.alloc_base]
        prf.masked_fill_(~proof_candidates(y, lay, resolved_only=False), float("-inf"))
        return lg


class FakeOracle:
    """Kernel mode: `alpha` iff the candidate is one of `accepted`, with the audit's axioms."""

    def __init__(self, accepted):
        self.accepted = set(accepted)

    def __call__(self, reqs):
        out = []
        for r in reqs:
            o = {"id": r["id"], "module": r["module"], "detail": "",
                 "status": "alpha" if r["proof"] in self.accepted else "error"}
            if r.get("audit"):
                o["axioms"] = ["propext"]
            out.append(o)
        return out, {"n_requests": len(reqs), "n_modules": 1, "scmd_bench_commit": "c" * 40,
                     "spec": "s"}


def _targets(src):
    """The view's held-out rows, as `rows_for` resolves a population (test-side somewhere)."""
    keys = [f"C{int(c)}" for i, c in enumerate(src.shard.const.tolist()) if i % 8 in (5, 6)]
    return D.rows_for(src.shard, src.splits_doc, keys)


def test_a_dv_draw_decodes_the_gold_columns_to_the_gold_text_and_counts_its_columns(src):
    cfg = D.DrawConfig(n=4, batch=2, temperature=0.0, steps=32)
    smp, entry = CLI.dv_sampler(cfg)
    (key, row), = _targets(src)[:1]
    recs = D.draw_target_dv(FakeDv(), src, key, row, cfg, sampler=smp, tok=Tok(),
                            name_parts=name_parts, device="cpu")
    gold = D.gold_text_dv(src, row, cfg, tok=Tok(), name_parts=name_parts)
    assert [r["draw"] for r in recs] == [0, 1, 2, 3]
    assert all(r["text"] == gold and r["decode_error"] is None for r in recs), (recs[0], gold)
    assert recs[0]["n_ptr"] > 0 and recs[0]["n_core"] == 0
    assert "C" in gold and "t" in gold
    # the manifest's sampler block is an A6 signature, never the flat sampler's
    assert sampler_signature(entry).startswith("DvSampler/") and "confidence" not in sampler_signature(entry)
    # the negative control moves an entry pointer: a different text, or nothing to move
    bad = D.corrupted_gold_dv(src, row, cfg, 2, tok=Tok(), name_parts=name_parts)
    assert all(t != gold for t in bad)


def test_a_target_refused_at_the_eval_load_is_n_failures_never_dropped(src):
    cfg = D.DrawConfig(n=3, batch=3, temperature=0.0)
    smp, _ = CLI.dv_sampler(cfg)
    (key, row), = _targets(src)[:1]
    src.capacity = 1
    recs = D.draw_target_dv(FakeDv(), src, key, row, cfg, sampler=smp, tok=Tok(),
                            name_parts=name_parts, device="cpu")
    assert len(recs) == 3 and all(r["decode_error"] == "dv_refused: dynamic_capacity" for r in recs)


def test_statement_binder_names_come_from_stmt_locals_through_the_views_links():
    from scmd.data.view.dv_example import DvExample  # noqa: F401
    import _dv_standin as S
    ex = S.example_hand()                      # target `24 h 25 ⟨300⟩ h ⟨200⟩`, h at target offset 1
    t0 = ex.rank.index(1)
    names = D.dv_stmt_names(ex, [[1, 2, 7, 1], [4, 5, 7, 0], [9, 10, 8, 1]], {7: "h₀", 8: "x"})
    assert names == {ex.dyn[t0 + 1]: "h₀"}, "the binder link's id names it; a use or an out-of-range link does not"


def _ns(**kw):
    base = dict(sampler="dv", tree_sidecar="", tree_policy="sequential", tree_max_steps=0, tree_ln=0,
                syntax="off", max_take_per_step=0, seq_prefix_frac=0.0, seq_prefix_order="confidence",
                schedule_domain="block", compact=False, shared_memory=False, early_exit=False,
                ptr_first=False, ptr_temperature=None, ptr_slots_min=0, gold=False, gold_corrupt=0,
                steps=32)
    base.update(kw)
    return argparse.Namespace(**base)


def test_the_cli_pairs_the_dv_sampler_with_a6_and_nothing_else():
    from scmd.model.tree_sample import DEFAULT_POLICY
    assert CLI.check_sampler_args(_ns(tree_policy=DEFAULT_POLICY)) is False
    assert CLI.check_sampler_args(_ns(tree_policy=DEFAULT_POLICY, syntax="l1")) is False
    # WP-P6: DvSampler has its own exact early exit (`--early-exit`); every OTHER flat knob is refused
    assert CLI.check_sampler_args(_ns(tree_policy=DEFAULT_POLICY, early_exit=True)) is False
    with pytest.raises(SystemExit, match="DvSampler reads"):
        CLI.check_sampler_args(_ns(tree_policy=DEFAULT_POLICY, compact=True))
    CLI.check_sampler_arm("dv", causal=False, tree=False, where="x", dv=True)
    with pytest.raises(SystemExit, match="non-DV"):
        CLI.check_sampler_arm("dv", causal=False, tree=False, where="x", dv=False)
    with pytest.raises(SystemExit, match="--sampler dv"):
        CLI.check_sampler_arm("confidence", causal=False, tree=False, where="x", dv=True)
    CLI.check_sampler_arm("confidence", causal=False, tree=False, where="x")   # untouched


def test_an_a6_campaign_is_drawn_verified_and_scored_end_to_end(src, tmp_path):
    """Six A6 jobs (the [S43f] arms x seeds, labelled by their manifests), `none` drawn by the WRONG
    model and the others by the gold one; the texts kernel-checked by the verifier against the fake
    oracle; `v5e-score` reads the campaign and the gold-drawing arms gain."""
    targets = _targets(src)
    assert len(targets) == 12
    cfg = D.DrawConfig(n=N, batch=N, temperature=0.0, steps=32)
    smp, entry = CLI.dv_sampler(cfg)
    gold = {key: D.gold_text_dv(src, row, cfg, tok=Tok(), name_parts=name_parts) for key, row in targets}
    camp = tmp_path / "c"
    ema = type("E", (), {"average_parameters": staticmethod(lambda m: contextlib.nullcontext())})()
    for arm in ARMS:
        for s in SEEDS:
            out = camp / "draws" / arm / f"seed{s}" / "epoch100"
            man = D.run_draws(FakeDv(wrong=(arm == "none")), ema, src, targets, cfg, sampler=smp,
                              tok=Tok(), name_parts=name_parts, device="cpu", out=out,
                              manifest={"arm": arm, "seed": s, "population_sha": SHA,
                                        "view_id": TV.VID, "sampler": entry,
                                        "checkpoint": {"epochs_completed": 100, "run_epochs": 100}})
            assert man["dv_refused_targets"] == 0 and man["decode_errors"] == 0
            m = json.loads((out / "manifest.json").read_text())
            m["draw_identity"] = IDENT                       # one card for every job (GAP-M7-008)
            (out / "manifest.json").write_text(json.dumps(m))
    cands = []
    for p in sorted((camp / "draws").rglob("draws.jsonl")):
        for d in D.read_draws(p):
            cands.append((VV.Target(d["target"], d["c"], MODULE, name_parts(d["c"])), d["text"]))
    res = VV.verify(cands, check=FakeOracle(gold.values()), audit_mode="oracle")
    VV.write_verdicts(camp / "verdicts" / "dv.jsonl", res, {"scmd_bench": "bench"})
    (camp / "floor").mkdir()
    (camp / "floor" / "floor.json").write_text(json.dumps(
        {"reachable": [targets[0][0]], "battery": [], "n_unverified": 0}))
    (camp / "ptr").mkdir()
    for a in ARMS:
        for s in SEEDS:
            (camp / "ptr" / f"{a}.seed{s}.json").write_text(json.dumps(
                {"arm": a, "seed": s, "ratio": 0.8, "checkpoint": {"epochs_completed": 16}}))
    main(["v5e-score", "--campaign", str(camp), "--out", str(tmp_path / "o")])
    rows = {r["key"]: r for r in json.loads((tmp_path / "o" / "measurements.json").read_text())}
    assert rows["eval.s43f_runs_complete"]["measured"] == len(ARMS) * len(SEEDS)
    assert rows["eval.s43f_draws_min"]["measured"] == N
    assert rows["eval.s43f_verdict_conflicts"]["measured"] == 0
    assert rows["eval.s43f_paired_gain.lean_core.seed1"]["measured"] > 0
    p1 = rows["eval.s43f_pass1"]["measured"]
    assert p1["lean_core.seed1"] == 1.0 and p1["none.seed1"] < 1.0
    per = {json.loads(x)["target"]: json.loads(x)
           for x in (tmp_path / "o" / "per_target.jsonl").read_text().splitlines()}
    k = targets[1][0]
    assert per[k]["lean_core.seed1.e100"] == [N, N] and per[k]["none.seed1.e100"][1] < N


# ══ WP-P6: `v5e-draw --sampler dv --early-exit` ═══════════════════════════════════════════════════
class SteeredDv:
    """A REAL untrained `t_dv` model (the view's own tier), steered: +30 on each row's gold columns left
    of `STOP` and on `<eos>` AT `STOP` (the gold's own `<eos>`, if any, steered to `<pad>`), so every row
    is done after STOP + 1 of the canvas's 32 steps and the full loop goes on drawing the rest from the
    real model — what the exit must skip without moving a single recorded field."""

    STOP = 4

    def __init__(self):
        from scmd.model.scmd import build
        torch.manual_seed(0)
        self.m = build("t_dv").eval()
        self.calls = 0

    def encode_dv(self, batch):
        from scmd.common.schemas import EOS_ID, PAD_ID
        want = batch["proof"].clone()
        want = torch.where(want == EOS_ID, torch.full_like(want, PAD_ID), want)
        want[:, self.STOP] = EOS_ID
        self.want = want
        return self.m.encode_dv(batch)

    def dv_layout(self, denc, ly):
        return self.m.dv_layout(denc, ly)

    def decode_dv(self, denc, y):
        self.calls += 1
        lg = self.m.decode_dv(denc, y).float()
        upto = (torch.arange(y.shape[1]) <= self.STOP).view(1, -1, 1)
        return lg + torch.zeros_like(lg).scatter_(-1, self.want.unsqueeze(-1), 30.0) * upto


@pytest.mark.parametrize("temperature", [0.7, 0.0])
def test_dv_early_exit_records_are_bitwise_the_full_loops_across_batches(src, temperature):
    """Seven draws in batches of 3, 3, 1 on ONE generator per target (`draw_target_dv`): with
    `--early-exit` every record — text, sha, counts, decode error — is the full loop's, and the exit
    really fired (fewer decoder calls)."""
    (key, row), = _targets(src)[:1]
    out = {}
    for ee in (False, True):
        cfg = D.DrawConfig(n=7, batch=3, temperature=temperature, steps=int(TD.T_DV.ly))
        smp, entry = CLI.dv_sampler(cfg, early_exit=ee)
        m = SteeredDv()
        recs = D.draw_target_dv(m, src, key, row, cfg, sampler=smp, tok=Tok(), name_parts=name_parts,
                                device="cpu")
        out[ee] = (recs, m.calls, entry)
    (full, n_full, e_full), (fast, n_fast, e_fast) = out[False], out[True]
    assert fast == full and len(full) == 7
    assert all(r["n_real"] <= SteeredDv.STOP for r in full)
    assert n_fast < n_full == 3 * int(TD.T_DV.ly)
    # recorded in the manifest's sampler block, and out of the signature (a performance knob)
    assert e_fast["early_exit"] is True and "early_exit" not in e_full
    assert sampler_signature(e_fast) == sampler_signature(e_full)


def test_dv_early_exit_below_ly_at_temperature_is_refused_before_anything_loads(tmp_path):
    """`DvSampler` refuses the combination at `sample`; `v5e-draw` refuses it from the --config's model
    tier alone (a TOML parse), before the view, the checkpoint or any draw is touched."""
    cfg = str(Path(__file__).resolve().parents[2] / "configs" / "pilot40m-v6-dv.toml")
    ly = int(TIERS["pilot_v6_dv"].ly)
    ok = argparse.Namespace(sampler="dv", early_exit=True, temperature=0.7, steps=ly, config=cfg, set=[],
                            gold=False, gold_corrupt=0)
    assert CLI.check_dv_early_exit(ok) == ly
    with pytest.raises(SystemExit, match="steps >= Ly"):
        CLI.check_dv_early_exit(argparse.Namespace(**{**vars(ok), "steps": ly - 1}))
    # temperature 0 draws no randomness, and without --early-exit there is nothing to check
    assert CLI.check_dv_early_exit(argparse.Namespace(**{**vars(ok), "steps": 32, "temperature": 0.0})) == ly
    assert CLI.check_dv_early_exit(argparse.Namespace(**{**vars(ok), "early_exit": False})) is None


# ══ WP-P6: an A6 record carries its BASE, so `v5e-verify --citations on` reads it ═════════════════
def _base_of(ex):
    shown = [int(ex.entity_const[e.head_dyn]) for e in ex.entries if not e.stub]
    stubs = [int(ex.entity_const[e.head_dyn]) for e in ex.entries if e.stub]
    return shown, stubs


def test_a_dv_record_carries_its_base_the_shown_non_stub_entries(src):
    """S50 #20's BASE for A6: the target, the constant of every SHOWN entry that carries a statement
    (`slot_consts`, entry order) — R13's stubs (named, unshown) are recorded (`stub_consts`) but are
    NOT in it, as a constant a slot's statement merely names is not in A0's — no core rows (R5), and
    the release's ambient list (the verifier's, as for every arm). A refused load has no example and
    so no BASE; its records carry no text and are never sent to Lean."""
    cfg = D.DrawConfig(n=2, batch=2, temperature=0.0, steps=32)
    smp, _ = CLI.dv_sampler(cfg)
    (key, row), = _targets(src)[:1]
    ex = src.example(row, seed=cfg.load_seed, epoch=cfg.load_epoch)
    shown, stubs = _base_of(ex)
    assert shown and stubs, "the example shows entries and stubs, or this test reads nothing"
    c = int(src.shard.const[row])
    recs = D.draw_target_dv(FakeDv(), src, key, row, cfg, sampler=smp, tok=Tok(), name_parts=name_parts,
                            device="cpu")
    for r in recs:
        assert r["slot_consts"] == shown and r["stub_consts"] == stubs and r["core_consts"] == {}
        assert r["load"] == [cfg.load_seed, cfg.load_epoch] and r["base"] == VV.base_digest(c, shown, [])
    # the controls (`v5e-draw --gold` / `--gold-corrupt` on an A6 config) carry the same, through the
    # same function
    assert D.dv_record_base(src, row, cfg) == {k: recs[0][k] for k in (*D.BASE_FIELDS, "stub_consts")}
    src.capacity = 1
    assert D.dv_record_base(src, row, cfg) == {}
    refused = D.draw_target_dv(FakeDv(), src, key, row, cfg, sampler=smp, tok=Tok(),
                               name_parts=name_parts, device="cpu")
    assert all("base" not in r and r["text"] is None for r in refused)


class _Layer:
    database_id = "d" * 64

    def module_of(self, c):
        return MODULE

    def parts(self, c):
        return name_parts(int(c))


def test_v5e_verify_citations_on_checks_an_a6_job_against_its_entries(src, tmp_path, monkeypatch):
    """`v5e-verify --citations on` reads an A6 job's BASE off its records (its manifest's `core` is
    `[]`): a decoded gold draw cites its entries and itself and is accepted; a text naming a STUB's
    constant or one outside every entry is `refused_citation`; and an A6 record written without a
    BASE (before WP-P6) is refused by name — re-assembly is a flat-source path, never guessed here."""
    import test_eval_v5e_draw_base as TB

    pins = VV.OraclePins("b", "c0ffee", "s", "sha", "ws", "tc", "rev", "rel", "d" * 64)
    monkeypatch.setattr(CLI, "_oracle", lambda args: (pins, TB.RefOracle()))
    monkeypatch.setattr(CLI, "_layer", lambda release, db: _Layer())
    (tmp_path / "rel").mkdir()
    targets = _targets(src)[:2]
    cfg = D.DrawConfig(n=2, batch=2, temperature=0.0, steps=32)
    smp, entry = CLI.dv_sampler(cfg)
    ema = type("E", (), {"average_parameters": staticmethod(lambda m: contextlib.nullcontext())})()
    job = tmp_path / "a6"
    man = D.run_draws(FakeDv(), ema, src, targets, cfg, sampler=smp, tok=Tok(), name_parts=name_parts,
                      device="cpu", out=job, manifest={"arm": "none", "view_id": TV.VID, "sampler": entry})
    assert man["core"] == [] and json.loads((job / "manifest.json").read_text())["core"] == []
    recs = [json.loads(x) for x in (job / "draws.jsonl").read_text().splitlines()]
    ex = src.example(targets[0][1], seed=cfg.load_seed, epoch=cfg.load_epoch)
    shown, stubs = _base_of(ex)
    extra = []
    for d, txt in enumerate((f":= _root_.C{stubs[0]}", ":= _root_.C999", f":= _root_.C{shown[-1]}")):
        extra.append({**recs[0], "draw": 90 + d, "text": txt, "proof_sha": VV.proof_sha(txt)})
    TB._rewrite(job, recs + extra)
    assert CLI.cmd_v5e_verify(TB._args(tmp_path, [job])) == 0
    lines = {ln["proof_sha"]: ln for ln in map(json.loads, (tmp_path / "verdicts.jsonl").read_text().splitlines())}
    for r in recs:
        assert lines[r["proof_sha"]]["verdict"] == "accepted" and lines[r["proof_sha"]]["base"] == r["base"]
    v = [lines[x["proof_sha"]]["verdict"] for x in extra]
    assert v == ["refused_citation", "refused_citation", "accepted"], v
    meta = json.loads((tmp_path / "verdicts.jsonl.meta.json").read_text())
    assert meta["citations"] == "on" and meta["citation_base"]["n_reassembled"] == 0
    old = [{k: v for k, v in r.items() if k not in (*D.BASE_FIELDS, "stub_consts")} for r in recs]
    TB._rewrite(job, old)
    for kw in ({}, {"reassemble_base": True}):
        with pytest.raises(SystemExit, match="A6"):
            CLI.cmd_v5e_verify(TB._args(tmp_path, [job], out=str(tmp_path / "x.jsonl"), **kw))


def test_dv_oom_halve_redraws_the_whole_target_at_half_the_batch(src):
    """`--oom-halve` on an A6 draw (2026-11-14: its [S50] 1x headline is drawn at batch 32, fp32, on a 16 GB
    card): a CUDA out-of-memory re-draws the WHOLE target at half the batch from a fresh generator with the
    same seed, so the records are exactly a straight draw at that batch, each carrying the batch it took."""
    (key, row), = _targets(src)[:1]

    class Ooms:
        """`t_dv`, raising CUDA OOM on any batch wider than 2 rows."""
        def __init__(self):
            from scmd.model.scmd import build
            torch.manual_seed(0)
            self.m = build("t_dv").eval()
            self.widths = []

        def encode_dv(self, batch):
            self.widths.append(int(batch["premise"].shape[0]))
            if self.widths[-1] > 2:
                raise torch.OutOfMemoryError("CUDA out of memory (test)")
            return self.m.encode_dv(batch)

        def dv_layout(self, denc, ly):
            return self.m.dv_layout(denc, ly)

        def decode_dv(self, denc, y):
            return self.m.decode_dv(denc, y)

    def draw(cfg, m):
        smp, _ = CLI.dv_sampler(cfg, early_exit=False)
        return D.draw_target_dv(m, src, key, row, cfg, sampler=smp, tok=Tok(), name_parts=name_parts,
                                device="cpu")

    m = Ooms()
    got = draw(D.DrawConfig(n=5, batch=8, temperature=0.7, steps=int(TD.T_DV.ly), oom_halve=True), m)
    assert m.widths == [5, 4, 2, 2, 1], m.widths      # min(batch, n) = 5 -> OOM, 4 -> OOM, then 2, 2, 1
    assert [r["batch"] for r in got] == [2] * 5
    ref = draw(D.DrawConfig(n=5, batch=2, temperature=0.7, steps=int(TD.T_DV.ly)), Ooms())
    assert [{k: v for k, v in r.items() if k != "batch"} for r in got] == ref
    with pytest.raises(torch.OutOfMemoryError):
        draw(D.DrawConfig(n=5, batch=8, temperature=0.7, steps=int(TD.T_DV.ly)), Ooms())
