"""`v5e-ptr` on an A6 checkpoint (WP-P4, item 3): the epoch-16 stop clause's DV path.

`pointer_emission` assembled through `src.asm.assemble` and scored under `MdlmObjective`; a `DvSource`
has neither, so an A6 arm's stop clause could not be read at all. The DV branch serves each row at the
eval load (`src.serve`, refusals COUNTED, never dropped silently), collates it (`src.collate`) and
scores it under `DvObjective(p_tac=0)`'s coupled corruption (`score_positions`), counting a POINTER
AT A DECLARATION (`DvLayout.is_pointer`: an entry, a statement binder, a proof binder — never an
ALLOCATE, which is content) on masked REAL positions, overall and per DV position class (`entry` /
`binder`), so a stuck entry pointer cannot hide behind the binders (R21's lesson, GAP-M3-006). The
record keeps the fields `v5e-score` reads (`ratio`, `pred_share`, `gold_share`, `n_real_masked`,
`n_rows`; the CLI adds the checkpoint block).

`unit` tier: CPU, the hand-built A6 view of `test_train_dv_source` and `test_eval_v5e_draw_dv`'s fake
model (it scores the gold columns), so every count is known exactly.
"""
from __future__ import annotations

import contextlib
from types import SimpleNamespace

import pytest

torch = pytest.importorskip("torch")

import test_eval_v5e_draw_dv as TDD  # noqa: E402
import test_train_dv_source as TD  # noqa: E402
import test_train_v5e as TV  # noqa: E402

from scmd.eval import v5e_draw as D  # noqa: E402
from scmd.model.scmd import TIERS  # noqa: E402
from scmd.train import dv_source as DS  # noqa: E402

_dv = TDD._dv          # the autouse fixture: the test tier registered, the artifact dynamic
src = TDD.src


class NullEma:
    def average_parameters(self, model):
        return contextlib.nullcontext()


class NoEntry(TDD.FakeDv):
    """The gold columns everywhere EXCEPT an entry pointer, which it writes as a static token: the
    binder pointers are emitted, the entry pointer never — GAP-M3-006's pattern."""

    def decode_dv(self, denc, y):
        lg = super().decode_dv(denc, y)
        lay = self.dv_layout(denc, y.shape[1])
        ent = (denc.gold >= lay.entry_base) & (denc.gold < lay.target_base)
        lg[ent] = 0.0
        lg[..., 5][ent] = 20.0
        return lg


def _rows(src):
    return [r for _k, r in TDD._targets(src)]


def test_the_dv_path_counts_pointers_at_declarations_per_class_and_is_deterministic(src):
    rows = _rows(src)
    rec = D.pointer_emission(TDD.FakeDv(), NullEma(), src, rows, seed=3, micro=4)
    assert rec["arm_path"] == "dv_corruption" and rec["n_rows"] == len(rows)
    assert rec["n_rows_served"] == len(rows) and rec["n_rows_refused"] == 0 and rec["refused"] == {}
    assert rec["n_real_masked"] > 0 and rec["n_gold_pointer"] > 0
    # the fake writes the gold column: every gold pointer is emitted, and nothing else is
    assert rec["ratio"] == 1.0 and rec["pred_share"] == rec["gold_share"]
    by = rec["by_class"]
    assert set(by) == {"entry", "binder"}
    assert by["entry"]["n_gold_pointer"] > 0
    assert by["entry"]["n_gold_pointer"] + by["binder"]["n_gold_pointer"] == rec["n_gold_pointer"]
    assert by["entry"]["n_pred_pointer"] + by["binder"]["n_pred_pointer"] == rec["n_pred_pointer"]
    assert by["entry"]["ratio"] == 1.0
    assert rec == D.pointer_emission(TDD.FakeDv(), NullEma(), src, rows, seed=3, micro=4)
    assert rec["v_out"] == TD.T_DV.v_out and "DvObjective(p_tac=0)" in rec["rule"]
    # the fields `v5e-score`'s stop-clause row reads, shared with the flat and AR paths
    assert set(D.POINTER_EMISSION_FIELDS) <= set(rec)


def test_a_stuck_entry_pointer_is_its_own_class_and_does_not_hide_in_the_pool(src):
    rows = _rows(src)
    rec = D.pointer_emission(NoEntry(), NullEma(), src, rows, seed=3, micro=4)
    by = rec["by_class"]
    assert by["entry"]["n_gold_pointer"] > 0
    assert by["entry"]["n_pred_pointer"] == 0 and by["entry"]["ratio"] == 0.0
    # the pooled ratio is the binders' emission over every gold pointer (this view has no local
    # binders, so it is 0 here; the stand-in test below has both classes)
    assert rec["n_pred_pointer"] == by["binder"]["n_pred_pointer"]
    assert rec["ratio"] == pytest.approx(by["binder"]["n_gold_pointer"] / rec["n_gold_pointer"])


class StandinSource:
    """A DV source over `_dv_standin` examples (entries AND statement/proof binders), serving row `i`
    as example `i`, collated at the model's geometry — what `DvSource` exposes to `pointer_emission`."""

    is_dv = True

    def __init__(self, cfg, n=8):
        import random

        from _dv_standin import example_hand, example_random
        rng = random.Random(5)
        self.cfg = cfg
        self.exs = [example_hand()] + [example_random(rng, i=i + 1) for i in range(n - 1)]

    def serve(self, indices, *, epoch=None, seed=None):
        from collections import Counter
        return [self.exs[i] for i in indices], Counter()

    def collate(self, examples, *, sampling=False):
        from scmd.train.dv import collate_dv
        return collate_dv(examples, v_out=self.cfg.v_out, ly=12, dynamic_size=self.cfg.dynamic_size)

    def device_batch(self, out, device):
        return out


def test_on_a_real_dv_model_both_classes_are_counted_and_partition_the_pool():
    from scmd.model.scmd import build
    m = build("small_v6_dv").eval()
    src = StandinSource(m.cfg)
    rec = D.pointer_emission(m, NullEma(), src, list(range(8)), seed=2, micro=3)
    by = rec["by_class"]
    assert by["entry"]["n_gold_pointer"] > 0 and by["binder"]["n_gold_pointer"] > 0
    for k in ("n_gold_pointer", "n_pred_pointer"):
        assert by["entry"][k] + by["binder"][k] == rec[k], k
    assert rec["n_rows_served"] == 8 and rec["ratio"] is not None


def test_a_row_refused_at_the_eval_load_is_counted_by_reason_never_dropped(src):
    rows = _rows(src)
    real = src.ser.example

    def example(row, **kw):
        if int(row) == rows[0]:
            return SimpleNamespace(refused=True, reasons=("dynamic_capacity",))
        return real(row, **kw)
    src.ser.example = example
    rec = D.pointer_emission(TDD.FakeDv(), NullEma(), src, rows, seed=3, micro=4)
    assert rec["n_rows"] == len(rows) and rec["n_rows_served"] == len(rows) - 1
    assert rec["n_rows_refused"] == 1
    assert rec["refused"] == {"refused": 1, "refused:dynamic_capacity": 1}


def test_a_dv_model_on_a_flat_source_and_a_flat_model_on_a_dv_source_are_refused(src):
    rows = _rows(src)
    with pytest.raises(D.DrawError, match="DV"):
        D.pointer_emission(SimpleNamespace(cfg=TIERS["small_v6"]), NullEma(), src, rows)
    flat_src = SimpleNamespace(is_dv=False, asm=None)
    with pytest.raises(D.DrawError, match="DV"):
        D.pointer_emission(TDD.FakeDv(), NullEma(), flat_src, rows)


def test_an_a6_record_as_v5e_ptr_writes_it_is_keyed_by_its_arms_by_tier_label(src):
    """WP-P1's stop-clause keying (`v5e_score.ptr16_by_label`): the CLI wraps the DV record with
    `run_tier` (the --config's tier), `seed` and the checkpoint block, and the S50 draft's
    `arms_by_tier` names A6's tier `a6` — so A6's epoch-16 row exists under its own label."""
    import tomllib

    from scmd.eval.v5e_score import ptr16_by_label

    draft = tomllib.loads((TD.REPO / "doc" / "v6-gates-draft-2026-10-19.toml").read_text("utf-8"))
    for stage in ("S50", "S50b"):
        gate = draft[stage]["thresholds"]
        tier = next(t for t, a in gate["arms_by_tier"].items() if a == "a6")
        rec = D.pointer_emission(TDD.FakeDv(), NullEma(), src, _rows(src), seed=3, micro=4)
        rec.update({"arm": src.info.get("arm"), "seed": 1, "run_tier": tier, "run_arm": "scmd",
                    "checkpoint": {"epochs_completed": 16, "step": 16}})
        got = ptr16_by_label([("ptr/a6.seed1.json", rec)], gate)
        assert list(got) == [("a6", 1)] and got[("a6", 1)]["ratio"] == rec["ratio"]
        assert set(D.POINTER_EMISSION_FIELDS) <= set(got[("a6", 1)])
