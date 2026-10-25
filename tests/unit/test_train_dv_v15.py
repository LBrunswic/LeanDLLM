"""WP-M's V15 findings against A6, re-verified on the integrated base and closed (WP-P4, item 6).

  * V15-01 (compile over `encode_dv` / `decode_dv`) and V15-05 (tests for dvwire's paths) were FIXED
    by WP-E3 (`test_model_dv_compile.py`, `test_model_dv_r9.py`, `test_train_dv_source.py`'s contract
    and objective tests, the twin test in `test_model_dv.py`) — re-verified, nothing to do here.
  * V15-02: a DV tier on `data.source = synthetic` was refused only AFTER the lease, the model and the
    store row — the refusal now runs before any of them;
  * V15-03: `collate_dv`'s `|D|` (D7's refusal) was optional — it is now a required keyword;
  * V15-04: a proof use of a TARGET declaration whose kind is not a local's (term / hyp) got a `-inf`
    gold column (an inf loss at step 1). `collate_dv` refuses it by name, and `DvSource.example` reads
    such a load as REFUSED (`target_binder_kind`), so serving, the in-loop eval, R9's real rows and the
    draw path skip and COUNT it rather than die or train on an infinite loss.

`unit` tier: CPU.
"""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

torch = pytest.importorskip("torch")

from _dv_standin import HOLE_ID, example_hand, from_allocation  # noqa: E402

from scmd.common.schemas import EOS_ID, MASK_ID, N_SPECIAL  # noqa: E402
from scmd.data.view.allocate import LocalOcc, Segment  # noqa: E402
from scmd.train.dv import DvCollateError, collate_dv, target_binder_kind_ok  # noqa: E402

REPO = Path(__file__).resolve().parents[2]


def _ex(kind: str):
    """A target binding `h` of `kind`, its proof using it once (a target pointer)."""
    s, h = N_SPECIAL, HOLE_ID
    segs = [Segment("slot:0", 3, {0: 100}, (), head=100),
            Segment("target", 4, {2: 100}, [LocalOcc(1, ("t", "h"), True, kind),
                                            LocalOcc(3, ("t", "h"), False, kind)]),
            Segment("proof", 4, {1: 100}, [LocalOcc(2, ("t", "h"), False, kind)])]
    return from_allocation(segs, [[h, s + 1, s + 2], [s + 3, h, h, h], [s + 4, h, h, EOS_ID]], ["gold"])


# ── V15-03 ───────────────────────────────────────────────────────────────────────────────────────
def test_capacity_is_not_optional():
    with pytest.raises(TypeError, match="dynamic_size"):
        collate_dv([example_hand()], v_out=2560, ly=12)
    assert collate_dv([example_hand()], v_out=2560, ly=12, dynamic_size=2048)["proof"].shape[1] == 12


# ── V15-04 ───────────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("kind", ["term", "hyp"])
def test_a_local_kind_target_binder_is_a_finite_gold(kind):
    from scmd.model.scmd import build

    m = build("small_v6_dv").eval()
    ex = _ex(kind)
    assert target_binder_kind_ok(ex)
    b = collate_dv([ex], v_out=m.cfg.v_out, ly=8, dynamic_size=2048)
    with torch.no_grad():
        lg = m.decode_dv(m.encode_dv(b), torch.full_like(b["proof"], MASK_ID))
    assert bool(torch.isfinite(lg.gather(-1, b["proof"].unsqueeze(-1))).all())


def test_every_target_declaration_kind_is_a_finite_gold_or_refused():
    ex = _ex("constant")
    assert not target_binder_kind_ok(ex)
    with pytest.raises(DvCollateError, match="target declaration .* kind"):
        collate_dv([ex], v_out=2560, ly=8, dynamic_size=2048)


def test_the_source_reads_such_a_load_as_refused_and_counts_it(tmp_path, monkeypatch):
    import test_train_dv_source as TD
    import test_train_v5e as TV

    from scmd.train import dv_source as DS

    for k, v in (("t_dv", TD.T_DV),):
        monkeypatch.setitem(__import__("scmd.model.scmd", fromlist=["TIERS"]).TIERS, k, v)
    monkeypatch.setattr(DS, "artifact_is_dynamic", lambda art: True)
    TD.add_dv_table(TV.build_view(tmp_path / "v", v6_slices=True))
    src = DS.DvSource.from_host(TV._Host(tmp_path), TD._Spec(), tokens=TD.NO_LOCALS)
    rows = list(src.universe)[:4]
    bad = _ex("constant")
    real = src.ser.example
    monkeypatch.setattr(src.ser, "example",
                        lambda row, **kw: bad if int(row) == rows[0] else real(row, **kw))
    x = src.example(rows[0])
    assert x.refused and x.reasons == ("target_binder_kind",)
    served, refused = src.serve(rows)
    assert len(served) == 3 and refused == {"refused": 1, "refused:target_binder_kind": 1}


# ── V15-02 ───────────────────────────────────────────────────────────────────────────────────────
def test_a_dv_tier_is_refused_off_its_view_before_the_lease_the_model_and_the_store_row(tmp_path,
                                                                                       monkeypatch):
    import test_train_v5e as TV

    from scmd.train import metrics as M
    from scmd.train import run as R

    cfg = TV._testbox(tmp_path, monkeypatch)
    spec = R.RunSpec.load(REPO / "configs" / "micro-v6-dv.toml",
                          ["data.source=synthetic", "run.device=cpu", "perf.flex_cross_attention=false",
                           "perf.compile_model=false"])
    built = []
    monkeypatch.setattr("scmd.model.scmd.build", lambda *a, **k: built.append(a) or SimpleNamespace())
    store = M.MetricStore.for_host(cfg)
    try:
        with pytest.raises(R.RunError, match="micro_v6_dv.*DV tier"):
            R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False)
        assert store.runs() == [] and built == [], "refused before the model and the store row"
    finally:
        store.close()
