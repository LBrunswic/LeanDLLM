"""The gold-oracle screen — GAP-RUNS-009 option (e), the population half.

The pre-flight refuses at 0.9793 against `[S3].gold_oracle_min = 1.0` even with `FIELD_HEAD_RULE`
on: 4 targets in 193, of which three are harness mechanisms and one is a real outside-`BASE`
citation. Option (e) stops chasing them with rules — every rule added to stage 1 erodes the
asymmetry that makes it cheap — and screens the population instead, so `[S3]`'s bar becomes a
property of what SHIPS. No row of corpus_v1/v2/v3 was ever checked this way.

These tests are `unit`: the enumeration and the sharding are pure, and the Lean half is two existing
CLIs this driver only sequences.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from tools.corpus.gold_screen import repaired_names, shard_by_module  # noqa: E402


def _deps(tmp: Path, name: str, rows: list[tuple[str, list[str]]], file_of=None) -> Path:
    p = tmp / name
    by_file: dict[str, list[dict]] = {}
    for decl, deps in rows:
        f = (file_of or {}).get(decl, "M.lean")
        by_file.setdefault(f, []).append({"full_name": decl, "deps": deps})
    p.write_text("".join(json.dumps({"file": f, "decls": ds}) + "\n"
                         for f, ds in by_file.items()), encoding="utf-8")
    return p


def test_the_population_is_exactly_what_the_widening_added(tmp_path):
    """The same set `deps_population_control` calls the ADDITION SET — by construction, not by
    agreement, since both read the two artifacts the same way. Screening more would cost 186
    CPU-hours and answer a different question: most rows were never broken."""
    old = _deps(tmp_path, "old.jsonl", [("T.a", ["P.x"]), ("T.b", [])])
    new = _deps(tmp_path, "new.jsonl", [("T.a", ["P.x"]), ("T.b", []),
                                        ("I.c", ["P.y"]), ("I.d", [])])
    got = repaired_names(old, new)
    assert sorted(n for _, n in got) == ["I.c", "I.d"], "only the ADDED declarations are screened"


def test_a_declaration_that_vanished_is_not_screened_and_not_invented(tmp_path):
    """Coverage is `deps_population_control`'s job, not this one's. A row lost by the widened pass
    must not appear here as something to verify — that would hide a coverage failure inside a
    quality screen."""
    old = _deps(tmp_path, "old.jsonl", [("T.a", []), ("T.gone", [])])
    new = _deps(tmp_path, "new.jsonl", [("T.a", []), ("I.c", [])])
    assert sorted(n for _, n in repaired_names(old, new)) == ["I.c"]


def test_shards_cut_on_module_boundaries_so_a_prefix_environment_is_built_once(tmp_path):
    """A shard pays for each file's prefix environment once. Splitting a file across shards pays
    twice and buys nothing — which is S3's own lesson: elaborating a full prefix per target took
    node1 from 90 GB available to 2 and had to be killed."""
    names = {(f"M{i % 5}.lean", f"D{i}"): f"M{i % 5}.lean" for i in range(40)}
    shards = shard_by_module(names, 4)
    for sh in shards:
        for f in {names[k] for k in sh}:
            elsewhere = {k for o in shards if o is not sh for k in o if names[k] == f}
            assert not elsewhere, f"{f} is split across shards: {elsewhere}"


def test_every_name_is_assigned_exactly_once():
    """A screen that silently drops names from its own plan would let unverified rows through under
    a drop list that claims to have checked them."""
    names = {(f"M{i % 7}.lean", f"D{i}"): f"M{i % 7}.lean" for i in range(97)}
    shards = shard_by_module(names, 8)
    flat = [k for sh in shards for k in sh]
    assert sorted(flat) == sorted(names) and len(flat) == len(set(flat))


def test_sharding_balances_rather_than_round_robins():
    """Round-robin puts every big module in the same shard when the sizes are skewed, and mathlib's
    are. Largest-first into the smallest shard keeps the slowest shard from setting the wall clock."""
    names = {}
    for mod, k in (("big.lean", 100), ("mid.lean", 30), ("a.lean", 5), ("b.lean", 5), ("c.lean", 5)):
        for i in range(k):
            names[(mod, f"{mod}:{i}")] = mod
    sizes = sorted(len(s) for s in shard_by_module(names, 3))
    assert sizes[-1] == 100, "the one 100-decl module cannot be split, so it bounds the largest shard"
    assert sizes[0] >= 10, f"the rest must spread rather than pile up: {sizes}"


def test_one_shard_is_legal_and_is_the_documented_fallback():
    """`run_gold_oracle` is serial by design — 200 targets in one session reached the point where
    the REPL closed its output stream. If a sharded run shows instability the fallback is
    `--shards 1`, so it must actually work."""
    names = {(f"M{i % 3}.lean", f"D{i}"): f"M{i % 3}.lean" for i in range(10)}
    assert len(shard_by_module(names, 1)) == 1
    assert len(shard_by_module(names, 1)[0]) == 10


def test_the_driver_refuses_rather_than_emitting_a_partial_drop_list():
    """The property that matters most. A shard that died leaves its names UNSCREENED, and a drop
    list covering less than the population would admit unverified rows under a screen that claims
    to have checked them — the `EvalHarness._draw` shape, in the instrument built to prevent it."""
    import inspect

    from tools.corpus import gold_screen

    src = inspect.getsource(gold_screen.main)
    assert "failed_shards" in src
    assert "REFUSED" in src and "INCOMPLETE" in src, \
        "an incomplete screen must refuse loudly, not return a shorter list"
    assert "return 1" in src, "and it must exit non-zero so a driver cannot chain past it"


def test_a_name_added_in_a_second_module_is_not_hidden_by_the_first(tmp_path):
    """The hazard the pair key exists for, in the screen rather than in the control.

    188 names in v3d and 193 in deps_v4 are declared in more than one MODULE. Keyed by name alone, a
    declaration the widening ADDS in module B is invisible whenever the same name already existed
    in module A — so the screen would leave it unverified while reporting full coverage, which is
    the worst of the three ways this could go wrong: silent, and on the instrument whose output
    decides what gets dropped.
    """
    old = _deps(tmp_path, "old.jsonl", [("dup", ["P.x"])], file_of={"dup": "A.lean"})
    new = _deps(tmp_path, "new.jsonl", [("dup", ["P.x"]), ("dup", ["P.y"])],
                file_of={"dup": "A.lean"})
    # the same name, now also declared in B.lean
    import json as _json
    with new.open("a", encoding="utf-8") as fh:
        fh.write(_json.dumps({"file": "B.lean",
                              "decls": [{"full_name": "dup", "deps": ["P.y"]}]}) + "\n")
    got = repaired_names(old, new)
    assert list(got) == [("B.lean", "dup")], (
        "the B.lean declaration is an ADDITION and must be screened, even though a declaration of "
        f"the same name already existed in A.lean. Got {sorted(got)}")


def test_the_name_list_carries_the_file_because_gold_fixtures_keys_on_the_pair(tmp_path):
    """`gold-fixtures --names-from` reads "(file, full_name) pairs [that] FIX the draw". An earlier
    draft wrote `{"decl": n, "full_name": n}` with no file at all, which for a duplicated name
    silently verifies whichever one the re-extraction finds first."""
    import inspect

    from tools.corpus import gold_screen

    src = inspect.getsource(gold_screen.main)
    assert '"file": f' in src and '"full_name": n' in src, \
        "the shard name list must carry the FILE, or a duplicated name cannot be pinned"
