"""The three splits, and the checks that make a split evidence rather than a label.

§9's argument is that both arms saw the same data and were evaluated on data neither saw. A split
that leaks makes every number measured across it a number about memorisation, so `assert_no_leakage`
raises rather than warns and there is no tolerance to tune.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from scmd.data.splits import (SPLIT_NAMES, NearDupResult, Split, SplitError, assert_no_leakage,
                              file_creation_dates, file_split, jaccard, near_duplicate_pairs,
                              novel_premise_violations, novel_premises_split, shingles,
                              temporal_split)


def _tree(root: Path, names: list[str]) -> dict[str, str]:
    """Build a fake mathlib and return `decl id -> path`, two declarations per file."""
    out = {}
    for n in names:
        p = root / "Mathlib" / n
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"-- {n}\n", encoding="utf-8")
        out[f"{n}.a"] = str(p)
        out[f"{n}.b"] = str(p)
    return out


FILES = [f"D{i // 8}/F{i}.lean" for i in range(120)]


# ── the contract every split obeys ───────────────────────────────────────────────────────────────

def test_a_split_refuses_an_empty_side_and_an_unknown_name():
    with pytest.raises(SplitError, match="one side is empty"):
        Split(name="file", train=frozenset({"a"}), test=frozenset())
    with pytest.raises(SplitError, match="unknown split"):
        Split(name="random", train=frozenset({"a"}), test=frozenset({"b"}))
    assert set(SPLIT_NAMES) == {"file", "temporal", "novel_premises"}


def test_leakage_raises_and_names_the_offender():
    bad = Split.__new__(Split)          # bypass __post_init__: the state a bug would produce
    object.__setattr__(bad, "name", "file")
    object.__setattr__(bad, "train", frozenset({"x", "y"}))
    object.__setattr__(bad, "test", frozenset({"y", "z"}))
    object.__setattr__(bad, "basis", "")
    with pytest.raises(SplitError, match="BOTH halves"):
        assert_no_leakage([bad])
    assert bad.overlap() == {"y"}


# ── file ─────────────────────────────────────────────────────────────────────────────────────────

def test_the_file_split_is_the_tokenizers_partition_and_not_a_second_one(tmp_path):
    """Called, not reimplemented. 'Byte-identical' should be true by construction."""
    from scmd.tok.split import seed0_split

    decls = _tree(tmp_path, FILES)
    sp = file_split(decls, tmp_path)
    held = {str(p) for p in seed0_split(tmp_path).holdout}
    assert {d for d in sp.test} == {d for d, p in decls.items() if p in held}
    assert not sp.overlap()
    assert sp.n == len(decls)
    assert "seed0_split" in sp.basis and "sha" in sp.basis


def test_both_declarations_of_a_file_land_on_the_same_side(tmp_path):
    """A file is the unit: neighbours share notation, variables, `open`s and often a proof idea."""
    decls = _tree(tmp_path, FILES)
    sp = file_split(decls, tmp_path)
    for d in decls:
        stem = d.rsplit(".", 1)[0]
        assert (f"{stem}.a" in sp.test) == (f"{stem}.b" in sp.test)


# ── temporal ─────────────────────────────────────────────────────────────────────────────────────

def test_the_temporal_split_holds_out_the_newest_files(tmp_path):
    decls = _tree(tmp_path, FILES)
    dates = {f"Mathlib/{n}": f"20{10 + i // 12:02d}-01-0{1 + i % 9}T00:00:00Z"
             for i, n in enumerate(FILES)}
    sp = temporal_split(decls, tmp_path, dates=dates)
    newest = {d.rsplit(".", 1)[0] for d in sp.test}
    oldest = {d.rsplit(".", 1)[0] for d in sp.train}
    assert min(dates[f"Mathlib/{n}"] for n in newest) >= \
        max(dates[f"Mathlib/{n}"] for n in oldest)
    assert not sp.overlap()
    assert 0.03 <= sp.test_frac <= 0.07, sp.test_frac


def test_a_file_with_no_recorded_date_is_treated_as_oldest_and_counted(tmp_path):
    """Undated means 'not in the history we read'. Guessing it is NEW would put it in the holdout."""
    decls = _tree(tmp_path, FILES)
    dates = {f"Mathlib/{n}": "2020-01-01T00:00:00Z" for n in FILES[:-4]}
    sp = temporal_split(decls, tmp_path, dates=dates)
    for n in FILES[-4:]:
        assert f"{n}.a" in sp.train
    assert "4 file(s) undated" in sp.basis


def test_ties_are_broken_by_path_so_the_partition_is_deterministic(tmp_path):
    """A mathlib PR adds a dozen files in one commit; the cut must not depend on dict ordering."""
    decls = _tree(tmp_path, FILES)
    dates = {f"Mathlib/{n}": "2024-01-01T00:00:00Z" for n in FILES}
    a = temporal_split(decls, tmp_path, dates=dates)
    b = temporal_split(dict(reversed(list(decls.items()))), tmp_path, dates=dates)
    assert a.test == b.test


@pytest.mark.cpu_int
def test_file_creation_dates_come_from_one_git_pass(host_cfg):
    """The plan budgeted 0.50 s per file for 8,169 files. One pass over the history is seconds."""
    root = Path(host_cfg.lean.mathlib_root)
    if not (root / ".git").exists():
        pytest.skip("mathlib checkout has no .git here")
    dates = file_creation_dates(root)
    assert len(dates) > 7000, f"only {len(dates)} dated"
    assert all(k.startswith("Mathlib/") for k in list(dates)[:50])
    assert all(v[:2] == "20" for v in list(dates.values())[:50])


# ── novel premises ───────────────────────────────────────────────────────────────────────────────

def test_every_test_theorem_cites_a_premise_no_training_theorem_cites():
    """The property, checked against the FINAL partition rather than the greedy construction."""
    deps = {f"t{i}": [f"p{i}", "shared", f"q{i % 7}"] for i in range(200)}
    sp = novel_premises_split(deps)
    assert sp.name == "novel_premises"
    assert novel_premise_violations(sp, deps) == []
    assert not sp.overlap()
    assert 0.02 <= sp.test_frac <= 0.07, sp.test_frac


def test_a_theorem_whose_premises_are_all_common_never_reaches_the_test_side():
    deps = {f"t{i}": ["shared_a", "shared_b"] for i in range(100)}
    deps["rare"] = ["shared_a", "only_here"]
    sp = novel_premises_split(deps)
    assert "rare" in sp.test
    assert novel_premise_violations(sp, deps) == []


def test_the_split_is_deterministic_in_the_input_order():
    deps = {f"t{i}": [f"p{i % 40}", f"r{i}"] for i in range(200)}
    a = novel_premises_split(deps)
    b = novel_premises_split(dict(reversed(list(deps.items()))))
    assert a.test == b.test


def test_a_theorem_with_no_premises_is_never_held_out_here():
    """It cannot satisfy the split's own property, so putting it in test would be a free pass."""
    deps = {f"t{i}": ([f"p{i}"] if i % 2 else []) for i in range(120)}
    sp = novel_premises_split(deps)
    assert all(deps[d] for d in sp.test)


def test_the_violation_check_catches_a_hand_broken_split():
    deps = {"a": ["p1"], "b": ["p1"], "c": ["p2"]}
    broken = Split(name="novel_premises", train=frozenset({"a", "c"}), test=frozenset({"b"}))
    assert novel_premise_violations(broken, deps) == ["b"], "b's only premise is cited by a"


# ── near duplicates ──────────────────────────────────────────────────────────────────────────────

def test_binder_names_do_not_make_two_theorems_different():
    """The reason this exists beside `assert_no_leakage`: an exact-id check calls these different."""
    a = shingles("(a : Nat) : Nat.succ a + Zero.zero = a")
    b = shingles("(b : Nat) : Nat.succ b + Zero.zero = b")
    assert a == b and jaccard(a, b) == 1.0
    assert shingles("x✝ y✝") == frozenset()


def test_a_near_twin_across_the_wall_is_found_and_named():
    """Statement BODIES, not declarations: the theorem's own name is metadata and always differs."""
    stmts = {f"t{i}": f": Foo{i} bar baz = qux{i}" for i in range(60)}
    stmts["twin"] = ": Foo3 bar baz = qux3"
    sp = Split(name="file", train=frozenset(stmts) - {"twin"}, test=frozenset({"twin"}))
    res = near_duplicate_pairs(sp, stmts, threshold=0.9)
    assert res.n_near_dup == 1 and res.frac == 1.0
    assert res.offenders[0]["test"] == "twin" and res.offenders[0]["train"] == "t3"


def test_unrelated_statements_are_not_near_duplicates():
    stmts = {"a": ": Nat.succ enn = enn + One.one", "b": ": Finset.card set_s <= Three.three"}
    sp = Split(name="file", train=frozenset({"a"}), test=frozenset({"b"}))
    assert near_duplicate_pairs(sp, stmts).n_near_dup == 0


def test_blocking_never_misses_a_pair_it_should_have_found():
    """The optimisation must be a speed-up, not a filter. Checked against brute force."""
    stmts = {f"t{i}": f": Alpha{i % 9} beta gamma{i % 5} = delta" for i in range(120)}
    sp = Split(name="file", train=frozenset(f"t{i}" for i in range(100)),
               test=frozenset(f"t{i}" for i in range(100, 120)))
    blocked = near_duplicate_pairs(sp, stmts, threshold=0.9)
    brute = sum(1 for d in sp.test
                if max(jaccard(shingles(stmts[d]), shingles(stmts[c])) for c in sp.train) >= 0.9)
    assert blocked.n_near_dup == brute


def test_an_empty_result_reports_zero_rather_than_dividing_by_it():
    assert NearDupResult().frac == 0.0
    assert NearDupResult(n_test=4, n_near_dup=1).frac == 0.25


def test_vocabulary_alone_is_not_similarity():
    """The bug the first version of `shingles` had, pinned so it cannot come back.

    Same tokens, different arrangement. Unigram sets score these 1.0; over the file split that
    reported 4.1% near-duplicates against a 0.5% gate, and the top offenders were genuinely
    different theorems sharing an instance-binder preamble.
    """
    a = shingles("Alpha beta Gamma delta Epsilon zeta")
    b = shingles("Epsilon zeta Alpha beta Gamma delta")
    assert jaccard(a, b) < 0.9, jaccard(a, b)
    assert jaccard(a, shingles("Alpha beta Gamma delta Epsilon zeta")) == 1.0


def test_a_statement_shorter_than_the_gram_width_still_shingles():
    assert shingles("Foo bar") == frozenset({"Foo bar"})
    assert shingles("") == frozenset()
    assert shingles("x") == frozenset(), "a single short token normalises to nothing"


def test_operators_are_content_and_survive_normalisation():
    """The second bug in this function: dropping by LENGTH threw away every operator.

    `<=` `<` `<->` are all one character in Lean's notation, so a length filter left only the
    vocabulary and reported `a ≤ b ↔ c ≤ d` and `a < b ↔ c < d` as identical.
    """
    le = shingles("Alpha (a : T) (b : T) : a ≤ b ↔ Foo a b")
    lt = shingles("Alpha (a : T) (b : T) : a < b ↔ Foo a b")
    assert jaccard(le, lt) < 1.0, "the relation is the theorem"
    assert "≤" in " ".join(le) and "<" in " ".join(lt)
    assert shingles("Alpha (a : T) : a") == shingles("Alpha (z : T) : z"), \
        "binder names still normalise away"


# ── reading the splits back: the trainer and the eval probe share ONE definition ─────────────────
def test_split_indices_is_positional_because_decl_names_repeat():
    """`decls.txt` has 9 duplicate names over corpus_v2's 192,836 rows, and `write_splits`
    partitions `set(reader.decls)` — so name -> row is one-to-many.

    A `{name: index}` dict keeps the LAST occurrence and drops the rest, which silently removes rows
    from the training set and, worse, can put a row on the eval side of a split it was trained on.
    This is the test that says the implementation scans positions.
    """
    from scmd.data.splits import split_indices

    decls = ["A", "dup", "B", "dup", "C", "dup"]
    assignment = {"A": {"file": "train"}, "B": {"file": "test"}, "C": {"file": "train"},
                  "dup": {"file": "train"}}
    train = split_indices(decls, assignment, side="train", splits=("file",))
    assert train == (0, 1, 3, 4, 5), "every occurrence of a repeated name must be placed"
    assert split_indices(decls, assignment, side="test", splits=("file",)) == (2,)
    assert len(train) + 1 == len(decls)


def test_the_train_side_is_the_intersection_of_every_split():
    """R4 scores ONE checkpoint on all three splits, so a row is trainable only if it is train-side
    in all three. Holding out `file` alone leaves `novel_premises` test rows in training and
    `[S17]` condition 3 measures nothing."""
    from scmd.data.splits import SPLIT_NAMES, split_indices

    decls = ["a", "b", "c", "d"]
    assignment = {
        "a": {"file": "train", "temporal": "train", "novel_premises": "train"},
        "b": {"file": "train", "temporal": "train", "novel_premises": "test"},
        "c": {"file": "test", "temporal": "train", "novel_premises": "train"},
        "d": {"file": "train", "temporal": "test", "novel_premises": "train"},
    }
    assert split_indices(decls, assignment, side="train", splits=SPLIT_NAMES) == (0,)
    assert split_indices(decls, assignment, side="train", splits=("file",)) == (0, 1, 3)
    # `test` is per-split, not the complement of the intersection: an eval on `file` wants the rows
    # `file` calls test, whatever the other two say.
    assert split_indices(decls, assignment, side="test", splits=("file",)) == (2,)


def test_a_declaration_with_no_assignment_is_dropped_rather_than_guessed():
    """`write_splits` covers the decls that were emitted. A row it does not mention is not silently
    trainable — a guess here would put an unpartitioned example on both sides of the comparison."""
    from scmd.data.splits import split_indices

    decls = ["known", "stranger"]
    assignment = {"known": {"file": "train"}}
    assert split_indices(decls, assignment, side="train", splits=("file",)) == (0,)
    assert split_indices(decls, assignment, side="test", splits=("file",)) == ()


def test_an_unknown_split_name_is_refused():
    from scmd.data.splits import SplitError, split_indices

    with pytest.raises(SplitError, match="unknown split"):
        split_indices(["a"], {"a": {"file": "train"}}, splits=("holdout",))
    with pytest.raises(SplitError, match="side must be"):
        split_indices(["a"], {"a": {"file": "train"}}, side="eval", splits=("file",))


# ── GAP-M2-013: a duplicate name's SIDE is decided by its FIRST record's file ────────────────────
@pytest.mark.xfail(strict=True,
                   reason="GAP-M2-013: assignments are name-keyed and `cmd_build` maps a "
                          "duplicated name to its FIRST record's file, so a twin living in a "
                          "held-out file trains — invisibly to `assert_no_leakage`, which "
                          "compares name sets")
def test_a_duplicate_names_twin_in_a_held_out_file_must_not_train():
    """The contract the current shapes cannot express: no row whose OWN file is held out trains.

    `split_indices` is positional over `decls` precisely because 9 names duplicate — but the
    assignment it consults is name-keyed with ONE side per name, and `cmd_build` derived that side
    from the FIRST record's file (`decl_files.setdefault`). The twins live in DIFFERENT files
    (measured 2026-08-07: all 8 duplicated names, files differ; all currently all-train on every
    split, so the leak is LATENT — it fires on any re-split or rebuild that lands a twin's file
    test-side, and `assert_no_leakage` compares name sets so it cannot see it). The repair is a
    per-row assignment (or dropping duplicate-name rows at build), rides GAP-RUNS-009's Phase 2
    rebuild (option (d), decided 2026-08-07), and closes GAP-M2-013 when this flips.
    """
    from scmd.data.splits import split_indices

    decls = ["aux", "Mathlib.Other.thm", "aux"]        # rows 0 and 2 share a name
    row_files = {0: "Mathlib/A.lean", 1: "Mathlib/B.lean", 2: "Mathlib/HeldOut.lean"}
    file_side = {"Mathlib/A.lean": "train", "Mathlib/B.lean": "train",
                 "Mathlib/HeldOut.lean": "test"}
    # The assignment as `cmd_build` builds it: one entry per NAME, side from the FIRST file seen.
    assignment = {"aux": {"file": "train", "temporal": "train", "novel_premises": "train"},
                  "Mathlib.Other.thm": {"file": "train", "temporal": "train",
                                        "novel_premises": "train"}}
    train = split_indices(decls, assignment, side="train",
                          splits=("file", "temporal", "novel_premises"))
    offending = [i for i in train if file_side[row_files[i]] == "test"]
    assert not offending, (
        f"rows {offending} train although their own files are held out — the duplicate name's "
        "assignment was decided by its twin's file")
