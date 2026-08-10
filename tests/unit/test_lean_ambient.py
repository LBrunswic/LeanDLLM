"""The ambient theory `A` and the environment's name table.

Every number in S3 turns on where the line between `A` and the premise universe falls, so these tests
are about that line: which module a constant comes from, whether `open` can reach it, and whether a
private name is visible from outside its module. The frozen sets get a digest test for the same
reason `tests/unit/test_common_schemas.py` freezes the schemas — a silent edit to `A` changes the
task without changing `AMBIENT_VERSION`, and then two runs are compared that were never comparable.
"""

from __future__ import annotations

import pytest

from scmd.common.schemas import AMBIENT_VERSION
from scmd.lean.ambient import (AMBIENT_V1, AUTOMATION_TACTICS, NON_IDENTIFIER_TOKENS,
                               DEFAULT_PREMISE_PREFIXES, NameUniverse, iter_rows)

ROWS = [
    ("le_trans", "Mathlib.Order.Defs.PartialOrder", "."),
    ("add_comm", "Mathlib.Algebra.Group.Defs", "t"),
    ("sq", "Mathlib.Algebra.Group.Defs", "."),
    ("Set", "Mathlib.Init.Set", "."),
    ("Nat.add_comm", "Init.Data.Nat.Basic", "Pt"),
    ("Nat.le_add_right", "Init.Data.Nat.Basic", "t"),
    ("rfl", "Init.Prelude", "."),
    ("Batteries.foo", "Batteries.Data.List.Basic", "t"),
    ("MyMod.helper", "Mathlib.Secret.Thing", "pt"),
]


@pytest.fixture
def universe() -> NameUniverse:
    return NameUniverse.from_rows(ROWS)


# ══ the A / premise line ═════════════════════════════════════════════════════════════════════════
def test_the_premise_universe_is_exactly_the_mathlib_defined_names(universe):
    """§3's `A` is core plus the non-Mathlib packages; everything Mathlib declares is a candidate."""
    assert universe.is_premise("le_trans")
    assert universe.is_premise("sq")
    assert not universe.is_premise("Nat.le_add_right")     # Init.* — core, therefore ambient
    assert not universe.is_premise("rfl")                   # Init.Prelude
    assert not universe.is_premise("Batteries.foo")         # a package, not core, still not Mathlib
    assert universe.is_ambient("Nat.le_add_right")
    assert universe.is_ambient("Batteries.foo")


def test_ambient_and_premise_partition_the_known_names(universe):
    """No constant may be both, and none may be neither — otherwise `BASE` has a hole."""
    for name in universe.modules:
        assert universe.is_premise(name) != universe.is_ambient(name), name


def test_an_unknown_name_is_neither_premise_nor_ambient(universe):
    """A name the environment does not declare is not a fact about `A`, it is a resolution failure."""
    assert not universe.is_premise("hab")
    assert not universe.is_ambient("hab")
    assert "hab" not in universe


def test_the_module_prefix_is_the_whole_rule(universe):
    assert DEFAULT_PREMISE_PREFIXES == ("Mathlib.",)
    for name, module in universe.modules.items():
        assert universe.is_premise(name) == module.startswith(DEFAULT_PREMISE_PREFIXES)


def test_a_second_source_widens_the_boundary_and_nothing_else(universe):
    """The corpus_v3 hazard, as a test: a prefix that is NOT declared is silently ambient.

    No exception, no log line — the second library's declarations simply become free, and the
    corpus that results has empty `BASE` sets and plausible numbers. So the widening is asserted
    in both directions: declared names become premises, and everything else is untouched.
    """
    rows = [(n, m, "t") for n, m in universe.modules.items()] + [("PFR.thm", "PFR.Main", "t")]
    narrow = NameUniverse.from_rows(rows)
    wide = NameUniverse.from_rows(rows, premise_prefixes=("Mathlib.", "PFR."))

    assert not narrow.is_premise("PFR.thm") and narrow.is_ambient("PFR.thm")
    assert wide.is_premise("PFR.thm") and not wide.is_ambient("PFR.thm")
    assert wide.n_premises == narrow.n_premises + 1
    for name in universe.modules:
        assert wide.is_premise(name) == narrow.is_premise(name)


# ══ flags ════════════════════════════════════════════════════════════════════════════════════════
def test_protected_is_carried_because_open_cannot_reach_it(universe):
    """`Nat.add_comm` is protected, so `open Nat` does NOT make `add_comm` mean it (see deps.py)."""
    assert universe.is_protected("Nat.add_comm")
    assert not universe.is_protected("add_comm")


def test_theorems_are_distinguished_from_type_vocabulary(universe):
    """`Set` is a Mathlib declaration a proof may name, but it is not a fact. §7 needs the split."""
    assert universe.is_theorem("add_comm")
    assert not universe.is_theorem("Set")
    assert not universe.is_theorem("le_trans")     # flagged '.' in ROWS, so not a theorem here


def test_a_private_name_is_visible_only_from_its_own_module(universe):
    """A private constant cannot be cited from elsewhere, so it can never be a premise for elsewhere."""
    assert "MyMod.helper" not in universe             # not a public name
    assert universe.visible("MyMod.helper", from_module="Mathlib.Secret.Thing")
    assert not universe.visible("MyMod.helper", from_module="Mathlib.Other")
    assert not universe.visible("MyMod.helper", from_module=None)
    assert universe.visible("le_trans", from_module="Mathlib.Anything")


def test_a_public_binding_is_never_shadowed_by_a_private_one_of_the_same_name():
    """The public name is what every other module sees; a same-named private must not hide it."""
    u = NameUniverse.from_rows([("dup", "Mathlib.A", "p"), ("dup", "Mathlib.B", ".")])
    assert u.is_premise("dup")
    assert u.module_of("dup") == "Mathlib.B"


# ══ the frozen theory ════════════════════════════════════════════════════════════════════════════
def test_the_ambient_theory_matches_the_frozen_version(universe):
    assert AMBIENT_V1.version == AMBIENT_VERSION


def test_the_declared_sets_are_frozen_by_digest():
    """A changed `A` is a changed TASK (`corpus_id` folds in `AMBIENT_VERSION`).

    If this fails you have edited the automation, structural, keyword or AXIOM set. That is allowed —
    but it must come with a bump of `AMBIENT_VERSION` in `scmd/common/schemas.py` and a note saying
    which lemma moved from free to paid, because every `|deps|` figure measured under the old `A`
    stops being comparable at that moment.

    Moved once, from `ed819f8be039f4b5`, when `axioms` was added to close WORK_REVIEW WR-01 — the M1
    contract's `verify()` gate is `closed ∧ admissible ∧ axioms_ok` and the third conjunct was
    absent. `AMBIENT_VERSION` was NOT bumped, deliberately: `ambient.py` was untracked at that
    moment, so no `|deps|` figure and no `corpus_id` had ever been produced under the earlier form.
    The partition between premise and ambient is also unchanged — the axiom set narrows what counts
    as a verified PROOF, not what counts as free.
    """
    assert AMBIENT_V1.digest == "0d7206a64be4000c"


def test_section_3s_automation_set_is_present_verbatim():
    """§3 names these seven. They are the reason §3.1's zero-dependency bucket exists at all."""
    assert AUTOMATION_TACTICS == frozenset(
        {"rfl", "omega", "ring", "norm_num", "positivity", "decide", "linarith"})
    assert AUTOMATION_TACTICS <= NON_IDENTIFIER_TOKENS


def test_the_three_tactic_tokens_that_also_name_mathlib_constants_are_excluded():
    """Measured: of 95 tactic/keyword tokens, exactly these 3 name a Mathlib-defined constant.

    The other 5 collisions (`absurd`, `congr`, `funext`, `rfl`, `trivial`) are all `Init.*` and the
    module rule drops them without help. These three are `Mathlib.Tactic.*` — tactic machinery — so
    without the token set a `by positivity` proof would acquire `positivity` as a premise.
    """
    for tok in ("measurability", "norm_num", "positivity"):
        assert tok in NON_IDENTIFIER_TOKENS


# ══ the table ════════════════════════════════════════════════════════════════════════════════════
def test_loading_counts_public_private_and_protected(universe):
    d = universe.as_dict()
    assert d["n_public"] == 8            # 9 rows, one of them private
    assert d["n_private"] == 1
    assert d["n_protected"] == 1
    assert d["n_premises"] == 4          # le_trans, add_comm, sq, Set


def test_a_malformed_row_is_an_error_not_a_skip(tmp_path):
    """A truncated name table would silently make real premises unresolvable."""
    p = tmp_path / "names.tsv"
    p.write_text("good\tMathlib.A\t.\nbad-row-no-tabs\n", encoding="utf-8")
    with pytest.raises(ValueError, match="expected 3 tab-separated fields"):
        NameUniverse.load(p)


def test_an_empty_table_is_an_error(tmp_path):
    p = tmp_path / "names.tsv"
    p.write_text("\n\n", encoding="utf-8")
    with pytest.raises(ValueError, match="empty name table"):
        NameUniverse.load(p)


def test_round_trip_through_a_file(tmp_path, universe):
    p = tmp_path / "names.tsv"
    p.write_text("\n".join("\t".join(r) for r in ROWS) + "\n", encoding="utf-8")
    assert list(iter_rows(p)) == ROWS
    assert NameUniverse.load(p).as_dict() == universe.as_dict()
