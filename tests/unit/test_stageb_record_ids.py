"""Stage B M4 instrumentation: `v5e-draw --record-ids` (STAGE-B-SCOPE §2.5), CPU.

  * `DrawConfig.record_ids` is recorded in the manifest's `draw` block only when set;
  * each flat draw then carries `ids`, the canvas cut after its first `<eos>` (the full canvas when
    there is none), and `n_pad_interior` by `scmd.eval.smoke.structural_row`'s definition ON THAT
    CUT CANVAS — the region every consumer decodes, so the count is recomputable from `ids` and a
    position right of the first `<eos>` (which under `compact` is committed from a constant
    stand-in, not the model — found on the real checkpoint's smoke draw) never counts as a splice;
    and, only when the canvas holds an `<eos>`, `first_eos`, `n_eos`, `content_after_eos` (on the
    full canvas, by definition right of the first `<eos>`) and `eos_step`; plus `steps_taken`;
  * nothing else in a record moves;
  * the flag is refused where there is no flat canvas to record (`--sampler tree` / `dv`) and on the
    text controls.
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

torch = pytest.importorskip("torch")

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_stageb_inert as SH  # noqa: E402
import test_train_v5e as TV  # noqa: E402
from scmd.common.schemas import EOS_ID, PAD_ID  # noqa: E402
from scmd.eval import v5e_draw as D  # noqa: E402
from scmd.eval.smoke import structural_row  # noqa: E402
from scmd.model.sample import ConfidenceSampler, SamplerConfig  # noqa: E402

pytestmark = pytest.mark.cpu_int
NEW = {"ids", "n_pad_interior", "steps_taken", "first_eos", "n_eos", "content_after_eos", "eos_step"}


@pytest.fixture(autouse=True)
def _tiers(monkeypatch):
    SH.install_tiers(monkeypatch)


@pytest.fixture
def box(tmp_path):
    from scmd.model.scmd import build
    src = SH.make_source(tmp_path)
    torch.manual_seed(0)
    return src, build("t_v5e").eval()


def test_record_ids_is_in_the_manifest_only_when_set():
    assert "record_ids" not in D.DrawConfig().as_dict()
    assert D.DrawConfig(record_ids=True).as_dict()["record_ids"] is True


class Canned:
    """A sampler returning fixed canvases (and their `resolved_at`), so every field is exact."""

    def __init__(self, rows, resolved, steps):
        self.rows, self.resolved, self.steps = rows, resolved, steps

    def sample(self, model, batch, *, generator=None, **kw):
        b = int(batch["target"].shape[0])
        y = torch.tensor(self.rows[:b])
        return SimpleNamespace(y=y, resolved_at=torch.tensor(self.resolved[:b]),
                               steps_taken=self.steps, trees=None)


def test_the_fields_are_smoke_s_structural_row_and_ids_are_cut_after_eos(box):
    src, model = box
    key, row = SH.held(src)[0]
    ly = int(src.cfg.ly)
    w = 20                                            # an ordinary token id
    with_eos = [w, PAD_ID, w, EOS_ID, w, PAD_ID, EOS_ID] + [PAD_ID] * (ly - 7)
    no_eos = [w, PAD_ID, PAD_ID, w] + [PAD_ID] * (ly - 4)
    res = [list(range(1, ly + 1)), list(range(ly, 0, -1))]
    cfg = D.DrawConfig(n=2, batch=2, steps=4, temperature=1.0, record_ids=True)
    recs = D.draw_target(model, src, key, row, cfg, sampler=Canned([with_eos, no_eos], res, 7),
                         tok=TV._Tok(), name_parts=SH.NAMES, device="cpu")
    a, b = recs
    sa = structural_row(with_eos, vocab_size=src.layout.v_out)
    assert a["ids"] == with_eos[:4] and a["first_eos"] == 3 == sa["first_eos"]
    assert a["n_eos"] == 2 == sa["n_eos"] and a["content_after_eos"] == 1 == sa["content_after_eos"]
    # position 1 is a splice; position 5 lies right of the first <eos>, which nothing decodes
    assert a["n_pad_interior"] == structural_row(a["ids"], vocab_size=1)["n_pad_interior"] == 1
    assert a["eos_step"] == res[0][3] and a["steps_taken"] == 7
    sb = structural_row(no_eos, vocab_size=src.layout.v_out)
    assert b["ids"] == no_eos and len(b["ids"]) == ly
    assert b["n_pad_interior"] == sb["n_pad_interior"] == 2
    assert not {"first_eos", "n_eos", "content_after_eos", "eos_step"} & set(b)
    assert b["steps_taken"] == 7


@pytest.mark.parametrize("seq", [False, True])
def test_record_ids_moves_nothing_else_in_a_record(box, seq):
    src, model = box
    key, row = SH.held(src)[1]
    ly = int(src.cfg.ly)
    kw = dict(steps=ly, max_take_per_step=1, early_exit=True) if seq else dict(steps=4)

    def go(**extra):
        smp = ConfidenceSampler(SamplerConfig(temperature=1.0, **kw))
        cfg = D.DrawConfig(n=5, batch=2, steps=kw["steps"], temperature=1.0, draw_seed=5, **extra)
        return D.draw_target(model, src, key, row, cfg, sampler=smp, tok=TV._Tok(),
                             name_parts=SH.NAMES, device="cpu")

    off, on = go(), go(record_ids=True)
    assert [{k: v for k, v in r.items() if k not in NEW} for r in on] == off
    assert not NEW & set(off[0])
    for r in on:
        ids = r["ids"]
        assert r["n_real"] == sum(1 for x in ids if x not in (PAD_ID, EOS_ID))
        if "first_eos" in r:
            assert ids[-1] == EOS_ID and len(ids) == r["first_eos"] + 1 and 1 <= r["eos_step"]
        else:
            assert len(ids) == ly


def test_the_cli_flag_records_ids_and_the_draw_block_says_so(tmp_path, monkeypatch):
    raw, man = SH.run_job(monkeypatch, tmp_path, tmp_path / "job", SH.L1SEQ + ["--record-ids"])
    assert man["draw"]["record_ids"] is True
    recs = [__import__("json").loads(x) for x in raw.decode().splitlines()]
    assert recs and all("ids" in r and "n_pad_interior" in r for r in recs)


@pytest.mark.parametrize("extra,why", [
    (["--sampler", "tree", "--tree-sidecar", "x"], "tree"),
    (["--sampler", "dv"], "dv"),
    (["--gold"], "gold"),
    (["--gold-corrupt", "2"], "gold"),
])
def test_record_ids_is_refused_where_there_is_no_flat_canvas_to_record(extra, why, tmp_path,
                                                                       monkeypatch):
    SH.install_seams(monkeypatch, tmp_path)
    with pytest.raises(SystemExit, match="--record-ids"):
        from scmd.eval import v5e_cli as C
        C.cmd_v5e_draw(SH.parse(tmp_path / "job", extra + ["--record-ids"]))
