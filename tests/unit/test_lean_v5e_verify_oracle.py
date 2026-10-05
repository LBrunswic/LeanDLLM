"""The v5e verifier against the REAL oracle: scmd-bench's `scmdb rowcheck`, kernel mode, at v4.33.1.

`measure` tier: it reads the Phase B release and runs the scmd-bench checkout that built it (the view's
real-rowcheck test is tiered the same way, `test_view_oracle.py`). The subject defaults to node1's
paths and is overridden by `SCMD_V5E_VERIFY_SUBJECT=<release>:<scmd-bench checkout>:<spec>`. A
selected tier whose subject is missing FAILS rather than skips.

One row, `Bool.and_elim_left` (Mathlib.Data.Bool.Basic, a light module), whose gold proof is
`:= by decide`. What it pins, measured on node1 2026-10-04 at scmd-bench 1ca1aef:
  * the gold proof is ACCEPTED through the whole path (kernel mode, the axiom audit appended);
  * the ORACLE ALONE accepts `:= by sorry` — the hole both guards exist for. If scmd-bench ever
    refuses it itself, this line turns red and the guards' docstring is updated, not deleted;
  * the axiom audit alone refuses `sorry` (`sorryAx`) and `native_decide` (`Lean.ofReduceBool`);
  * the text guard alone refuses both before Lean;
  * a wrong proof is rejected.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

from scmd.lean import v5e_verify as VV

pytestmark = pytest.mark.measure

DEFAULT = ("/data/scmd/scratch/v5e/ml/release-b5:/home/maxbrain/scmd-bench-probe:"
           "/home/maxbrain/scmd-bench-probe/corpora/v5e-mathlibonly.toml")
DB = "0b031c70b0ae2a672cf2dfcaa2d08dba827eb858b5475e24741334b4cddaed0a"
C_AND_ELIM_LEFT = 51064


@pytest.fixture(scope="module")
def oracle():
    release, bench, spec = os.environ.get("SCMD_V5E_VERIFY_SUBJECT", DEFAULT).split(":")
    for p in (release, bench, spec):
        assert Path(p).exists(), f"{p} is missing: set SCMD_V5E_VERIFY_SUBJECT=<release>:<checkout>:<spec>"
    pins = VV.check_pins(bench, spec, release)
    from scmd.data.view.source2 import Scmdb5Layer
    layer = Scmdb5Layer(release)
    c = C_AND_ELIM_LEFT
    tgt = VV.Target("Bool.and_elim_left", c, layer.module_of(c), tuple(layer.parts(c)))
    assert tgt.module == "Mathlib.Data.Bool.Basic" and pins.database_id == DB
    check = VV.bound_rowcheck(pins, jobs=1, cap_gb=6, heavy_cap_gb=8, slice_cap_gb=12,
                              python=sys.executable, timeout_s=1800)
    return tgt, check


def _verdicts(oracle, proofs, **kw):
    tgt, check = oracle
    res = VV.verify([(tgt, p) for p in proofs], check=check, **kw)
    by = res.index()
    return {p: by[(tgt.key, VV.proof_sha(p))].verdict for p in proofs}


def test_the_real_oracle_and_both_guards_on_one_row(oracle):
    gold, sorry, native, wrong = ":= by decide", ":= by sorry", ":= by native_decide", ":= rfl"
    both = _verdicts(oracle, [gold, sorry, native, wrong])
    assert both == {gold: VV.V_ACCEPTED, sorry: VV.V_REFUSED_TEXT, native: VV.V_REFUSED_TEXT,
                    wrong: VV.V_REJECTED}
    audit_only = _verdicts(oracle, [gold, sorry, native], guard=False)
    assert audit_only == {gold: VV.V_ACCEPTED, sorry: VV.V_REFUSED_AXIOM, native: VV.V_REFUSED_AXIOM}
    neither = _verdicts(oracle, [sorry, native], guard=False, audit=False)
    assert neither == {sorry: VV.V_ACCEPTED, native: VV.V_ACCEPTED}, (
        "the oracle now refuses sorry/native_decide on its own: update the guards' docstring")


C_POLYNOMIAL_C_1 = 449474          # Mathlib.Algebra.Polynomial.Basic, which opens Finsupp


def test_the_axiom_audit_resolves_in_a_module_where_some_is_ambiguous(oracle):
    """`Polynomial.C_1`'s gold `:= rfl` is accepted with the audit appended. The audit's pattern was
    a bare `some`, which a module opening `Finsupp` reads as ambiguous (`[@Finsupp.some,
    @Option.some]`): the [S43e] oracle of 2026-10-05 lost 35 of 1,816 gold proofs to it. The pattern
    is `.some` now; without the audit the same row was always accepted."""
    from scmd.data.view.source2 import Scmdb5Layer
    _tgt, check = oracle
    release = os.environ.get("SCMD_V5E_VERIFY_SUBJECT", DEFAULT).split(":")[0]
    layer = Scmdb5Layer(release)
    c = C_POLYNOMIAL_C_1
    tgt = VV.Target("Polynomial.C_1", c, layer.module_of(c), tuple(layer.parts(c)))
    assert tgt.module == "Mathlib.Algebra.Polynomial.Basic"
    res = VV.verify([(tgt, ":=\n  _root_.rfl"), (tgt, ":=\n  rfl")], check=check)
    assert res.counts() == {VV.V_ACCEPTED: 2}, [c_.as_dict() for c_ in res.checked]
