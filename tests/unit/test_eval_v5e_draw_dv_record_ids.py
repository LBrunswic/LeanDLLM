"""WP-S1 (the measurement contract, M4): `v5e-draw --record-ids` on A6's DV draws, CPU.

A6 (X-083) draws joint columns `[V_out | K | Lt | Ly | 4]` (`DvLayout`): an ENTRY pointer `V_out + j`
names entry `j` of the served example, whose constant only the example knows
(`ex.entity_const[ex.entries[j].head_dyn]`). The scorer reads a job's records and never re-serves the
example, so a DV draw under `--record-ids` records, beside the flat path's `id_fields` read off
`DvSampled` (`ids` cut after the first `<eos>`, `n_pad_interior` on them, `steps_taken`, and the four
`<eos>` keys when one exists), `ptr_consts`: the constant each ENTRY pointer in `ids` resolves to, in
canvas order (`None` for an index past the example's entries). A binder pointer (target / proof block)
names a local and an ALLOCATE a fresh declaration: neither is a premise citation, so neither appears.

Asserted here, on `test_eval_v5e_draw_dv.py`'s hand-built A6 view and its faked models:
  * a record with the flag on is the record with it off PLUS EXACTLY the new keys;
  * `ptr_consts` is the entry pointers' constants, read off the served example independently;
  * a target refused at the eval load has no canvas and its records carry nothing new;
  * the CLI admits `--sampler dv --record-ids` and the manifest's `draw` block says so.
"""
from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

import test_eval_v5e_draw_dv as DVT  # noqa: E402
import test_train_dv_source as TD  # noqa: E402
import test_train_v5e as TV  # noqa: E402

from scmd.common.schemas import EOS_ID, PAD_ID  # noqa: E402
from scmd.eval import v5e_cli as CLI  # noqa: E402
from scmd.eval import v5e_draw as D  # noqa: E402
from scmd.model.dv import DvLayout  # noqa: E402
from scmd.model.scmd import TIERS  # noqa: E402
from scmd.train import dv_source as DS  # noqa: E402

pytestmark = pytest.mark.cpu_int

ALWAYS = {"ids", "n_pad_interior", "steps_taken", "ptr_consts"}
EOS_KEYS = {"first_eos", "n_eos", "content_after_eos", "eos_step"}


@pytest.fixture(autouse=True)
def _dv(monkeypatch):
    monkeypatch.setitem(TIERS, "t_dv", TD.T_DV)
    monkeypatch.setattr(DS, "artifact_is_dynamic", lambda art: True)
    torch.set_num_threads(1)


@pytest.fixture
def src(tmp_path):
    TD.add_dv_table(TV.build_view(tmp_path / "v", v6_slices=True))
    return DS.DvSource.from_host(TV._Host(tmp_path), TD._Spec(), tokens=TD.NO_LOCALS)


def _draw(src, key, row, model, *, record_ids, n=4, temperature=0.0, steps=32):
    cfg = D.DrawConfig(n=n, batch=2, temperature=temperature, steps=steps, record_ids=record_ids)
    smp, _ = CLI.dv_sampler(cfg)
    return D.draw_target_dv(model, src, key, row, cfg, sampler=smp, tok=DVT.Tok(),
                            name_parts=DVT.name_parts, device="cpu")


def _entry_consts(src, row, cfg_load=(D.LOAD_SEED, D.LOAD_EPOCH)):
    ex = src.example(int(row), seed=cfg_load[0], epoch=cfg_load[1])
    return ex, [int(ex.entity_const[e.head_dyn]) for e in ex.entries]


@pytest.mark.parametrize("wrong", [False, True])
def test_a_dv_record_with_the_flag_is_the_record_without_it_plus_exactly_the_new_keys(src, wrong):
    for key, row in DVT._targets(src)[:2]:
        off = _draw(src, key, row, DVT.FakeDv(wrong), record_ids=False)
        on = _draw(src, key, row, DVT.FakeDv(wrong), record_ids=True)
        assert len(on) == len(off) and not (ALWAYS | EOS_KEYS) & set(off[0])
        for a, b in zip(on, off):
            assert {k: v for k, v in a.items() if k not in ALWAYS | EOS_KEYS} == b
            want = ALWAYS | (EOS_KEYS if EOS_ID in a["ids"] else set())
            assert set(a) - set(b) == want


@pytest.mark.parametrize("wrong", [False, True])
def test_ptr_consts_are_the_entry_pointers_constants_read_off_the_served_example(src, wrong):
    """Recomputed here from the example (`entity_const` of each entry's head) and the batch layout —
    not from the record: an entry pointer `V_out + j` is entry j's constant; binder pointers and
    ALLOCATE columns are not citations. The gold arm cites exactly the gold proof's entries; the
    `wrong` arm (every entry pointer moved one entry on) cites the shifted ones."""
    seen = 0
    for key, row in DVT._targets(src)[:2]:
        ex, consts = _entry_consts(src, row)
        recs = _draw(src, key, row, DVT.FakeDv(wrong), record_ids=True)
        b = src.collate([ex], sampling=True)
        lay = DvLayout(*b["dv_layout"])
        gold_cols = b["proof"][0].tolist()
        for r in recs:
            ids = r["ids"]
            ent = [x - lay.entry_base for x in ids if lay.entry_base <= x < lay.target_base]
            assert r["ptr_consts"] == [consts[j] if j < len(consts) else None for j in ent]
            assert len(r["ptr_consts"]) <= r["n_ptr"]          # n_ptr also counts binder pointers
            gold_ent = [x - lay.entry_base for x in gold_cols if lay.entry_base <= x < lay.target_base]
            if wrong:
                gold_ent = [(j + 1) % lay.k for j in gold_ent]
            assert sorted(r["ptr_consts"], key=str) == sorted(
                [consts[j] if j < len(consts) else None for j in gold_ent], key=str)
            seen += len(r["ptr_consts"])
    assert seen, "no draw pointed at an entry: the test reads nothing"


def test_the_canvas_fields_are_the_flat_definitions_on_the_dv_canvas(src):
    """`SteeredDv` writes `<eos>` at STOP on a real untrained model: `ids` is cut there, `first_eos`
    is STOP, `eos_step` the step that committed it, and `n_pad_interior` is counted on `ids`."""
    from scmd.eval.smoke import structural_row

    (key, row), = DVT._targets(src)[:1]
    recs = _draw(src, key, row, DVT.SteeredDv(), record_ids=True, n=3, temperature=0.7,
                 steps=int(TD.T_DV.ly))
    for r in recs:
        stop = DVT.SteeredDv.STOP
        assert r["first_eos"] == stop and r["ids"][-1] == EOS_ID and len(r["ids"]) == stop + 1
        assert 1 <= r["eos_step"] <= r["steps_taken"] <= int(TD.T_DV.ly)
        assert r["n_pad_interior"] == structural_row(r["ids"], vocab_size=1)["n_pad_interior"]
        assert r["n_real"] == sum(1 for x in r["ids"] if x not in (PAD_ID, EOS_ID))


def test_a_target_refused_at_the_eval_load_has_no_canvas_and_records_nothing_new(src):
    (key, row), = DVT._targets(src)[:1]
    src.capacity = 1
    on = _draw(src, key, row, DVT.FakeDv(), record_ids=True, n=3)
    off = _draw(src, key, row, DVT.FakeDv(), record_ids=False, n=3)
    assert on == off and all(r["decode_error"].startswith("dv_refused") for r in on)


def test_the_cli_admits_record_ids_on_a_dv_job_and_still_refuses_it_on_a_tree_job():
    from scmd.eval.cli import build_parser

    def ns(*extra):
        return build_parser().parse_args(["v5e-draw", "--config", "c", "--release", "r", "--out",
                                          "o", *extra])
    assert CLI.check_stageb_args(ns("--sampler", "dv", "--record-ids")) is None
    with pytest.raises(SystemExit, match="--record-ids"):
        CLI.check_stageb_args(ns("--sampler", "tree", "--tree-sidecar", "x", "--record-ids"))
    with pytest.raises(SystemExit, match="--record-ids"):
        CLI.check_stageb_args(ns("--sampler", "dv", "--gold", "--record-ids"))
    assert D.DrawConfig(record_ids=True).as_dict()["record_ids"] is True
