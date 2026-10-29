"""Article 5's digest as the bundle reads it: v5c's `deps_stamp` counts, a stripped or partial one
does not, and nothing older gains a digest it never recorded (NC-3, NC-8)."""
import importlib.util
from pathlib import Path

_P = Path(__file__).resolve().parents[2] / "tools" / "corpus" / "compliance_bundle.py"
_spec = importlib.util.spec_from_file_location("compliance_bundle", _P)
cb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cb)

STAMP = {"rule": "ilean_source_refs_v1", "boundary": "** minus A", "occurrences_sha": "3e6c",
         "ambient_sha": "a9a1", "code_rev": "2ed70f9"}


def test_a_complete_deps_stamp_is_a_boundary_digest():
    d = cb._boundary_digest({"deps_stamp": STAMP})
    assert d and d.startswith("deps_stamp:sha256:")
    assert d == cb._boundary_digest({"deps_stamp": dict(reversed(list(STAMP.items())))})


def test_a_stripped_or_partial_stamp_is_no_digest():
    assert cb._boundary_digest({"decls": []}) is None
    for k in STAMP:
        assert cb._boundary_digest({"deps_stamp": {x: v for x, v in STAMP.items() if x != k}}) is None
        assert cb._boundary_digest({"deps_stamp": dict(STAMP, **{k: ""})}) is None


def test_a_prefix_list_is_not_a_boundary_digest():
    assert cb._boundary_digest({"premise_prefixes": ["Mathlib."]}) is None


def test_a_row_is_joined_to_its_own_record_and_deps_by_ordinal():
    """Two FLT environments declare `Foo.bar` with different deps. A name-keyed join gives both rows
    the last one's (Article 9); the ordinal join gives each row its own."""
    by_ord = {7: {"module": "P2M.A"}, 9: {"module": "P2M.B"}}
    by_key = {("P2M.A", "Foo.bar"): {"deps": ["x"]}, ("P2M.B", "Foo.bar"): {"deps": ["y"]}}
    by_name = {"Foo.bar": {"deps": ["y"]}}
    got = cb.join_rows([(0, "Foo.bar", 7), (1, "Foo.bar", 9)], by_ord, {}, by_key, by_name)
    assert [(r, rec["module"], d["deps"]) for r, _, rec, d in got] == [
        (0, "P2M.A", ["x"]), (1, "P2M.B", ["y"])]
    old = cb.join_rows([(0, "Foo.bar", None), (1, "Foo.bar", None)], {}, {"Foo.bar": {}}, by_key,
                       by_name)
    assert [d["deps"] for *_, d in old] == [["y"], ["y"]]
