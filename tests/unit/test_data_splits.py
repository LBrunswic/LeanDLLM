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


# ── [S21]: the cross-source hygiene rows ─────────────────────────────────────────────────────────
# Every test below fails on a specific defect an adversarial review reproduced in the first attempt
# at these four measurements. They are written to be able to fail: each names, in its own docstring,
# the mutation that was applied to the code it guards and the row that went red.

def _src(tmp_path: Path, name: str, subdir: str = "Lib"):
    from scmd.common.paths import CorpusSource

    root = tmp_path / name
    (root / subdir).mkdir(parents=True, exist_ok=True)
    return CorpusSource(name=name, library_root=root, package_root=root, subdir=subdir,
                        rev="0" * 40, toolchain="leanprover/lean4:v4.31.0")


def test_a_name_two_libraries_declare_is_credited_to_mathlib_not_to_the_alphabet(tmp_path):
    """`[S21].dup_resolution = "mathlib_wins"`, implemented rather than merely adjacent.

    The defect this pins: `{n: sorted(s)[0] for n, s in sources_of_name.items()}` credits a name in
    mathlib AND carleson entirely to carleson, because `'c' < 'm'` — and the row's advertised
    self-check `sum(per_source.values()) == n_examples` still holds, because the collapse conserves
    rows while moving them to the wrong library.

    The configured order is carleson-first ON PURPOSE, so this also fails a resolution that reads
    `[[lean.sources]][0]` instead of the library by name. Mutated `_owner_rank`'s key to `(name,)`
    (alphabetical) and to `(pos[name],)` (configured order): both go red at 'carleson'.
    """
    from scmd.data.splits import attribute_sources

    carleson, mathlib = _src(tmp_path, "carleson"), _src(tmp_path, "mathlib", "Mathlib")
    shared = [str(carleson.package_root / "Lib" / "ForMathlib.lean"),
              str(mathlib.package_root / "Mathlib" / "Order.lean")]
    owner, multi = attribute_sources(
        {"Both.lemma": shared, "Carleson.only": [shared[0]], "Mathlib.only": [shared[1]]},
        [carleson, mathlib])
    assert owner["Both.lemma"] == "mathlib"
    assert owner["Carleson.only"] == "carleson" and owner["Mathlib.only"] == "mathlib"
    assert multi == {"Both.lemma": ("mathlib", "carleson")}, \
        "the collision must survive attribution — it is the numerator of the gate"


def test_attribution_needs_the_whole_file_set_and_says_so_when_given_none(tmp_path):
    """A declaration with no file is refused, not silently credited to the first source."""
    from scmd.data.splits import attribute_sources

    with pytest.raises(SplitError, match="no file to attribute"):
        attribute_sources({"Ghost.thm": []}, [_src(tmp_path, "mathlib", "Mathlib")])


def test_examples_per_source_counts_rows_positionally_not_names():
    """`decls.txt` repeats 9 names in mathlib alone, so `{name: index}` is always wrong here.

    Mutated `examples_per_source` to iterate `set(decls)`: mathlib reads 2 instead of 3 and the
    row's own completeness identity `sum == len(decls)` goes red with it.
    """
    from scmd.data.splits import examples_per_source

    decls = ["m.a", "m.b", "m.a", "b.c"]
    owner = {"m.a": "mathlib", "m.b": "mathlib", "b.c": "batteries"}
    per = examples_per_source(decls, owner)
    assert per == {"mathlib": 3, "batteries": 1}
    assert sum(per.values()) == len(decls)


def test_an_emitted_row_with_no_owner_is_refused_rather_than_dropped():
    from scmd.data.splits import examples_per_source

    with pytest.raises(SplitError, match="no owning source"):
        examples_per_source(["m.a", "orphan"], {"m.a": "mathlib"})


def _xstmt(i: int) -> str:
    """A statement whose shingles are unique to `i` — `shingles` drops single-letter binders."""
    return f"(hab{i} : Nat{i}) (hcd{i} : Nat{i}) : hab{i} + hcd{i} = hcd{i} + hab{i}"


def test_the_statement_half_catches_the_upstreaming_rename_a_name_check_cannot():
    """The `ForMathlib/` vector after mathlib review renamed the lemma.

    Two libraries, two DIFFERENT names, one statement: `multi_source` is empty, so a name-only
    detector reports 0. Mutated `cross_source_duplicates` to return before the statement half:
    `count` drops to 0 AND `statement_half_ran` goes False, which is asserted separately so a
    skipped check cannot pass for a clean one.
    """
    from scmd.data.splits import cross_source_duplicates

    decls = ["Mathlib.add_comm'", "Carleson.ForMathlib.plus_comm"] + [f"m.f{i}" for i in range(30)]
    owner = {"Mathlib.add_comm'": "mathlib", "Carleson.ForMathlib.plus_comm": "carleson",
             **{f"m.f{i}": "mathlib" for i in range(30)}}
    statements = {"Mathlib.add_comm'": _xstmt(0), "Carleson.ForMathlib.plus_comm": _xstmt(0),
                  **{f"m.f{i}": _xstmt(i + 1) for i in range(30)}}
    res = cross_source_duplicates(decls, owner, {}, statements)
    assert res.statement_half_ran is True
    assert res.n_statement_pairs == 1 and res.count == 1
    assert res.near_dups[0]["a_source"] != res.near_dups[0]["b_source"]
    assert res.n_statements_read == len(decls)


def test_the_gated_fraction_counts_ROWS_and_both_halves_feed_it():
    """`shard.cross_library_dup_frac`, the row `[S21]` gates since 2026-08-18.

    TWO PROPERTIES, and the first is why the unit changed with the form. `count` is PAIRS and this
    is ROWS: one statement shared by THREE libraries is 3 pairs and 3 declarations, and only the
    second is bounded by the corpus, so only the second can be a fraction of it. `near_dup_frac` is
    `n_near_dup / n_test` — declarations over declarations — and a row meant to mirror it has to be
    the same quantity or the mirror is decorative.

    The second is that BOTH halves feed the numerator. The name half reads 0 by construction on a
    real build (`mathlib_wins` drops the loser before it is emitted), so a numerator fed only by the
    statement half would look identical on this corpus — and would silently stop counting the day
    the resolution changed. Mutated to `dup_decls.update` in `record` only: red on the name-half
    assertion below.
    """
    from scmd.data.splits import cross_source_duplicates

    # three libraries, ONE shared statement under three different names: 3 pairs, 3 rows.
    shared = ["m.up", "c.staged", "p.mine"]
    decls = shared + [f"m.f{i}" for i in range(30)]
    owner = {"m.up": "mathlib", "c.staged": "carleson", "p.mine": "pfr",
             **{f"m.f{i}": "mathlib" for i in range(30)}}
    statements = {**{d: _xstmt(0) for d in shared},
                  **{f"m.f{i}": _xstmt(i + 1) for i in range(30)}}
    res = cross_source_duplicates(decls, owner, {}, statements)
    assert res.n_statement_pairs == 3, "three unordered pairs over three declarations"
    assert res.n_dup_decls == 3, "and three ROWS — the two are not the same number"
    assert res.frac == round(3 / res.n_names, 6)

    # the NAME half alone also moves the numerator, on a corpus where nothing was resolved away.
    named = cross_source_duplicates(
        ["shared.thm", "m.other"], {"shared.thm": "mathlib", "m.other": "mathlib"},
        {"shared.thm": ["mathlib", "carleson"]},
        {"shared.thm": _xstmt(1), "m.other": _xstmt(2)})
    assert named.n_name_collision_pairs == 1 and named.n_statement_pairs == 0
    assert named.n_dup_decls == 1, "the name half must reach `frac` too"
    assert named.frac == round(1 / 2, 6)


def test_a_multi_source_corpus_with_no_statements_raises_instead_of_reporting_zero():
    """The first attempt raised `IndexError` here — a pivot indexing an empty list — on the path a
    report reads as 'no duplicates'. It must be the documented `SplitError`, and it must say why."""
    from scmd.data.splits import cross_source_duplicates

    with pytest.raises(SplitError, match="looked at nothing"):
        cross_source_duplicates(["m.a", "b.c"], {"m.a": "mathlib", "b.c": "batteries"}, {}, {})


def test_the_two_extra_row_counts_partition_the_repeated_rows():
    """A name that is BOTH cross-source and duplicated in the shard is counted once, and the two
    counts add up to the repeated rows.

    The defect: an `if len(sources) > 1: ... elif n_rows > 1: ...` chain makes the second branch
    unreachable for any cross-source name, so its extra rows are counted NOWHERE while the emitted
    prose calls the two numbers a partition. Mutated the intra count into that unreachable-elif
    form: the identity below goes red (1 + 0 != 2).
    """
    from scmd.data.splits import cross_source_duplicates

    decls = ["Both.lemma", "Both.lemma", "m.solo", "m.solo", "b.only"]
    owner = {"Both.lemma": "mathlib", "m.solo": "mathlib", "b.only": "batteries"}
    res = cross_source_duplicates(decls, owner, {"Both.lemma": ("mathlib", "batteries")},
                                  {d: _xstmt(i) for i, d in enumerate(sorted(set(decls)))})
    assert res.n_cross_source_extra_rows == 1
    assert res.n_intra_source_extra_rows == 1
    assert (res.n_cross_source_extra_rows + res.n_intra_source_extra_rows
            == res.n_rows - res.n_names)
    assert res.n_name_collision_pairs == 1, "one name in two libraries is one cross-source pair"


def test_a_name_in_three_libraries_counts_three_pairs():
    """`[S21]`'s unit is CROSS-source PAIRS, so a three-way collision is C(3,2), not 1."""
    from scmd.data.splits import cross_source_duplicates

    res = cross_source_duplicates(["Three.way", "m.other"],
                                  {"Three.way": "mathlib", "m.other": "mathlib"},
                                  {"Three.way": ("mathlib", "a", "b")},
                                  {"Three.way": _xstmt(1), "m.other": _xstmt(2)})
    assert res.n_name_collision_pairs == 3


def test_the_blocking_still_finds_a_twin_whose_every_shingle_is_common():
    """The completeness half of the search, which a zero-valued gate cannot take on faith.

    The index is built over the NON-largest sources, so mathlib is the bulk here and the thirty
    batteries declarations are what gets indexed. They share one statement, so every shingle of it
    has a posting list far above the rare cap, rare-token blocking yields NO candidate for the
    mathlib twin, and only the dense pass finds it. Mutated `cands.update(dense)` out of the loop:
    `n_statement_pairs` drops from 30 to 0 while `n_dense_indexed` still reads 30 — the shape of a
    search reporting a completeness it does not have.
    """
    from scmd.data.splits import cross_source_duplicates

    twins = [f"b.t{i}" for i in range(30)]
    filler = [f"m.f{i}" for i in range(40)]           # mathlib must be the BULK, hence not indexed
    decls = ["Mathlib.twin", *filler, *twins]
    owner = {"Mathlib.twin": "mathlib", **{f: "mathlib" for f in filler},
             **{t: "batteries" for t in twins}}
    statements = {"Mathlib.twin": _xstmt(0), **{t: _xstmt(0) for t in twins},
                  **{f: _xstmt(i + 1) for i, f in enumerate(filler)}}
    res = cross_source_duplicates(decls, owner, {}, statements)
    assert res.n_dense_indexed == 30, "every indexed statement is built from common shingles only"
    assert res.n_statement_pairs == 30, "the mathlib twin pairs with each of them"


def test_a_single_source_corpus_records_that_the_statement_half_did_not_run():
    """`0 found` and `not looked for` must not render identically. The first attempt's smoke had one
    source, returned early, and reported a zero the report presented as a passed check."""
    from scmd.data.splits import cross_source_duplicates

    res = cross_source_duplicates(["m.a", "m.b"], {"m.a": "mathlib", "m.b": "mathlib"}, {},
                                  {"m.a": _xstmt(1), "m.b": _xstmt(2)})
    assert res.count == 0 and res.n_sources == 1
    assert res.statement_half_ran is False
    assert res.as_dict()["statement_half_ran"] is False


# ── [S21]: `sorry`, and the lexer it must not depend on ──────────────────────────────────────────

def test_a_sorry_after_a_char_literal_is_counted_whatever_the_atom_lexer_sees():
    """The union's defence-in-depth property, pinned on GAP-M1-007's minimal case.

    `'"'` is the char literal that historically desynchronised `lean_atoms`' string skipper
    (GAP-M1-007) and silently dropped every later atom — a false negative on a zero-tolerance
    correctness row, which is why the raw whole-word scan runs unconditionally beside the lexer.
    The property that must hold on BOTH sides of that lexer's fix is the union's: the gate counts
    this proof because the raw scan sees the trailing `sorry` whatever the lexer's state machine
    does. Deliberately NOT asserting the atom half either way — its value is the lexer's business
    and flips when the fix lands; the gate's verdict must not move with it. Mutated
    `sorry_bearing_proof` to return `classify_sorry(...).atom` (red on the first assertion while
    the lexer is blind here — the exact silent shipment the union prevents) and `_SORRY_WORD` to
    the bare pattern `sorry` (caught by the whole-word test below).
    """
    from scmd.data.splits import classify_sorry, sorry_bearing_proof

    proof = "by\n  have hq := ('\"' : Char)\n  sorry"
    assert sorry_bearing_proof(proof) is True
    assert classify_sorry(proof).literal is True, \
        "the raw scan must see the whole-word sorry regardless of the char literal before it"


def test_a_sorry_only_inside_a_string_literal_is_counted_by_the_gate_and_not_by_the_lexer():
    """The over-report the union buys, made visible rather than argued away.

    The proof below CONTAINS the substring — a case that does not is short-circuited by the first
    line of `classify_sorry` and pins nothing, which is what the first attempt's version of this
    test did. The two rows differ here by construction, which is what makes
    `shard.emitted_sorry_atom_count` worth reporting beside the gated count.
    """
    from scmd.data.splits import classify_sorry

    proof = 'by\n  exact absurd h (msg "sorry, not today")'
    assert "sorry" in proof, "a case with no substring exercises only the early return"
    v = classify_sorry(proof)
    assert v.literal is True and v.atom is False and v.bearing is True


def test_an_identifier_that_merely_contains_sorry_is_not_a_sorry():
    """The whole-word boundary. Mutated `_SORRY_WORD` to the bare pattern `sorry`: red on both."""
    from scmd.data.splits import classify_sorry, sorry_bearing_proof

    assert sorry_bearing_proof("by exact sorry_free_lemma") is False
    assert sorry_bearing_proof("by exact Foo.notSorryAtAll") is False
    assert classify_sorry("by simp").bearing is False
    assert classify_sorry("by\n  sorry").atom is True


# ══ the temporal split's anchor ══════════════════════════════════════════════════════════════════
# `temporal_split_multi` had NO test until 2026-08-15, which is how a global pooled rank survived
# into a 79-source freeze while holding mathlib out of its own temporal split. See
# `doc/corpus-review-2026-08-15.md` §7.1 and the function's own docstring.

def _dated(monkeypatch, table):
    """Stub `file_creation_dates` — `{source_name: {rel: stamp}}`. The real one shells out to git."""
    import scmd.data.splits as sp

    def fake(package_root, *, subdir="", timeout_s=900):
        for name, rels in table.items():
            if Path(package_root).name == name:
                return dict(rels)
        return {}
    monkeypatch.setattr(sp, "file_creation_dates", fake)


def _decl_files(*pairs):
    """`{decl_name: path}` from `(source, rel, n_decls)` triples."""
    out = {}
    for src, rel, n in pairs:
        for i in range(n):
            out[f"{src.name}.{rel.replace('/', '.').replace('.lean', '')}.d{i}"] = \
                str(Path(src.package_root) / rel)
    return out


def test_the_temporal_cut_is_the_anchors_calendar_not_the_pooled_rank(tmp_path, monkeypatch):
    """THE DEFECT, at the shape that produced it: a newer library must not evict the anchor.

    20 mathlib files dated 2026-01-01..20 and 20 linglib files ALL dated 2026-06-26 — the measured
    shape, where every non-anchor file postdates every anchor file. Under the old pooled rank the
    newest 40//20 = 2 files are both linglib and mathlib holds out ZERO.
    """
    from scmd.data.splits import temporal_split_multi

    mathlib, linglib = _src(tmp_path, "mathlib", "Mathlib"), _src(tmp_path, "linglib", "Lib")
    _dated(monkeypatch, {
        "mathlib": {f"Mathlib/M{i:02d}.lean": f"2026-01-{i + 1:02d}T00:00:00Z" for i in range(20)},
        "linglib": {f"Lib/L{i:02d}.lean": "2026-06-26T00:00:00Z" for i in range(20)}})
    decls = _decl_files(*[(mathlib, f"Mathlib/M{i:02d}.lean", 1) for i in range(20)],
                        *[(linglib, f"Lib/L{i:02d}.lean", 1) for i in range(20)])

    sp = temporal_split_multi(decls, [mathlib, linglib], divisor=20)

    held_ml = {d for d in sp.test if d.startswith("mathlib.")}
    assert len(held_ml) == 1, "the anchor must hold out its own newest 1/divisor, not zero"
    assert "mathlib.Mathlib.M19.d0" in held_ml, "and it must be the anchor's NEWEST file"
    # Every linglib file postdates the cut, so all 20 are held too — that is the split's question
    # ("written at or after this date"), not a bug.
    assert len({d for d in sp.test if d.startswith("linglib.")}) == 20


def test_a_non_anchor_file_older_than_the_cut_is_not_held_out(tmp_path, monkeypatch):
    """The anchor's date is a real threshold, not a label meaning "every other library"."""
    from scmd.data.splits import temporal_split_multi

    mathlib, old = _src(tmp_path, "mathlib", "Mathlib"), _src(tmp_path, "old", "Lib")
    _dated(monkeypatch, {
        "mathlib": {f"Mathlib/M{i:02d}.lean": f"2026-01-{i + 1:02d}T00:00:00Z" for i in range(20)},
        "old": {"Lib/A.lean": "2020-01-01T00:00:00Z", "Lib/B.lean": "2026-12-01T00:00:00Z"}})
    decls = _decl_files(*[(mathlib, f"Mathlib/M{i:02d}.lean", 1) for i in range(20)],
                        (old, "Lib/A.lean", 1), (old, "Lib/B.lean", 1))

    sp = temporal_split_multi(decls, [mathlib, old], divisor=20)

    assert "old.Lib.A.d0" in sp.train, "a 2020 file is not 'written later' whatever library it is in"
    assert "old.Lib.B.d0" in sp.test


def test_a_single_source_corpus_is_unchanged_by_the_anchor_rule(tmp_path, monkeypatch):
    """THE corpus_v2 INVARIANT. `[S20]` gates `legacy_corpus_v2_id`, so this selection must stay the
    positional slice it has always been — the stamp comparison may only ever ADD non-anchor files.

    Ties at the cut stamp are the case that would betray it: a stamp-based rule holds out all four
    files dated 2026-01-05, a positional one holds out exactly one.
    """
    from scmd.data.splits import temporal_split_multi

    mathlib = _src(tmp_path, "mathlib", "Mathlib")
    stamps = {f"Mathlib/M{i:02d}.lean": "2026-01-05T00:00:00Z" for i in range(20)}
    _dated(monkeypatch, {"mathlib": stamps})
    decls = _decl_files(*[(mathlib, f"Mathlib/M{i:02d}.lean", 1) for i in range(20)])

    sp = temporal_split_multi(decls, [mathlib], divisor=20)

    assert len(sp.test) == 1, "an all-ties single source must still hold out exactly n//divisor"
    assert len(sp.train) == 19


def test_an_absent_anchor_raises_rather_than_falling_back_to_the_pooled_rank(tmp_path, monkeypatch):
    """The fallback IS the defect, so it must not exist."""
    from scmd.data.splits import SplitError, temporal_split_multi

    a = _src(tmp_path, "carleson", "Lib")
    _dated(monkeypatch, {"carleson": {"Lib/A.lean": "2026-01-01T00:00:00Z"}})

    with pytest.raises(SplitError, match="anchor source 'mathlib' contributes no file"):
        temporal_split_multi(_decl_files((a, "Lib/A.lean", 1)), [a], divisor=20)


def test_an_undated_anchor_cut_raises_rather_than_holding_out_everything(tmp_path, monkeypatch):
    """An empty cut stamp compares <= every real date, so every dated file everywhere would be held."""
    from scmd.data.splits import SplitError, temporal_split_multi

    mathlib = _src(tmp_path, "mathlib", "Mathlib")
    _dated(monkeypatch, {"mathlib": {}})            # nothing dated: every stamp is ""
    decls = _decl_files(*[(mathlib, f"Mathlib/M{i:02d}.lean", 1) for i in range(20)])

    with pytest.raises(SplitError, match="no dated file at its own cut position"):
        temporal_split_multi(decls, [mathlib], divisor=20)


def test_the_basis_records_how_much_of_the_anchor_was_actually_held(tmp_path, monkeypatch):
    """`basis` is free text nothing parses, which is half of why this went unseen. It must at least
    carry the number a reader would have needed."""
    from scmd.data.splits import temporal_split_multi

    mathlib, linglib = _src(tmp_path, "mathlib", "Mathlib"), _src(tmp_path, "linglib", "Lib")
    _dated(monkeypatch, {
        "mathlib": {f"Mathlib/M{i:02d}.lean": f"2026-01-{i + 1:02d}T00:00:00Z" for i in range(20)},
        "linglib": {"Lib/L.lean": "2026-06-26T00:00:00Z"}})
    decls = _decl_files(*[(mathlib, f"Mathlib/M{i:02d}.lean", 1) for i in range(20)],
                        (linglib, "Lib/L.lean", 1))

    sp = temporal_split_multi(decls, [mathlib, linglib], divisor=20)

    assert "1 of 20 mathlib files held" in sp.basis
    assert "2026-01-20T00:00:00Z" in sp.basis


def test_the_anchor_the_code_uses_is_the_anchor_gates_toml_pins():
    """A pinned value nothing reads is WR-79's shape, and this one decides a split.

    `[S21.thresholds].temporal_anchor` and `scmd.data.splits.TEMPORAL_ANCHOR` must be one value, or
    the pre-registration documents a rule the build does not run.
    """
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
    from scoreboard import load_gates                                    # noqa: PLC0415

    from scmd.data.splits import TEMPORAL_ANCHOR

    pinned = load_gates()["S21"]["thresholds"]["temporal_anchor"]
    assert pinned == TEMPORAL_ANCHOR, (
        f"gates.toml pins temporal_anchor={pinned!r} and splits.py uses {TEMPORAL_ANCHOR!r}; the "
        "temporal split would be cut at a calendar the pre-registration does not name")


# ══ [S43]'s per-source temporal rule ════════════════════════════════════════════════════════════
def test_the_per_source_rule_declares_a_single_date_source_unavailable(tmp_path, monkeypatch):
    """corpus_v5's shape: FLT is one commit, so every file carries one date. Under the anchor rule
    all of it postdates mathlib's cut and is held out (degenerate); under `[S43]`'s rule it is
    declared UNAVAILABLE and every FLT file stays train-side, while mathlib keeps its own cut."""
    from scmd.data.splits import temporal_split_multi, temporal_split_per_source

    mathlib, flt = _src(tmp_path, "mathlib", "Mathlib"), _src(tmp_path, "flt", "P2M")
    _dated(monkeypatch, {
        "mathlib": {f"Mathlib/M{i:02d}.lean": f"2026-01-{i + 1:02d}T00:00:00Z" for i in range(20)},
        "flt": {f"P2M/F{i:02d}.lean": "2026-09-03T19:12:20Z" for i in range(20)}})
    decls = _decl_files(*[(mathlib, f"Mathlib/M{i:02d}.lean", 1) for i in range(20)],
                        *[(flt, f"P2M/F{i:02d}.lean", 1) for i in range(20)])

    degenerate = temporal_split_multi(decls, [mathlib, flt], divisor=20)
    assert len({d for d in degenerate.test if d.startswith("flt.")}) == 20, "the anchor rule's shape"

    sp, info = temporal_split_per_source(decls, [mathlib, flt], divisor=20)
    assert info["per_source"]["flt"]["status"] == "unavailable"
    assert "one date" in info["per_source"]["flt"]["reason"]
    assert not {d for d in sp.test if d.startswith("flt.")}, "unavailable means train-side, not held"
    assert {d for d in sp.test if d.startswith("mathlib.")} == {d for d in degenerate.test
                                                                if d.startswith("mathlib.")}, \
        "the anchor's own selection is the positional slice, byte-identical to the anchor rule"
    assert info["per_source"]["mathlib"]["status"] == "cut"


def test_the_per_source_rule_cuts_a_dated_source_on_its_own_calendar_inside_the_band(tmp_path, monkeypatch):
    """A second library with a real history is cut at ITS newest 1/divisor, not at mathlib's date —
    and a cut whose ties push the held fraction out of the band is refused, not widened."""
    from scmd.data.splits import temporal_split_per_source

    mathlib, lib = _src(tmp_path, "mathlib", "Mathlib"), _src(tmp_path, "lib", "Lib")
    _dated(monkeypatch, {
        "mathlib": {f"Mathlib/M{i:02d}.lean": f"2026-01-{i + 1:02d}T00:00:00Z" for i in range(20)},
        "lib": {f"Lib/L{i:02d}.lean": f"2020-01-{i + 1:02d}T00:00:00Z" for i in range(20)}})
    decls = _decl_files(*[(mathlib, f"Mathlib/M{i:02d}.lean", 1) for i in range(20)],
                        *[(lib, f"Lib/L{i:02d}.lean", 1) for i in range(20)])
    sp, info = temporal_split_per_source(decls, [mathlib, lib], divisor=20)
    assert info["per_source"]["lib"]["status"] == "cut"
    assert "lib.Lib.L19.d0" in sp.test, "a 2020 library is cut on its OWN newest file"
    assert info["per_source"]["lib"]["held_frac"] == 0.05

    # ties at the cut stamp: 10 of 20 files share the newest date -> 0.5, outside [0.03, 0.12]
    _dated(monkeypatch, {
        "mathlib": {f"Mathlib/M{i:02d}.lean": f"2026-01-{i + 1:02d}T00:00:00Z" for i in range(20)},
        "lib": {f"Lib/L{i:02d}.lean": ("2020-02-01T00:00:00Z" if i >= 10 else f"2020-01-{i + 1:02d}T00:00:00Z")
                for i in range(20)}})
    sp2, info2 = temporal_split_per_source(decls, [mathlib, lib], divisor=20)
    assert info2["per_source"]["lib"]["status"] == "unavailable"
    assert "outside" in info2["per_source"]["lib"]["reason"]
    assert not {d for d in sp2.test if d.startswith("lib.")}


def _three(names_by_split):
    from scmd.data.splits import Split
    return [Split(name=n, train=frozenset(tr), test=frozenset(te), basis="b")
            for n, (tr, te) in names_by_split.items()]


def test_force_holdout_disturbs_only_the_file_split_and_that_is_enough_to_exclude_a_name():
    """[S43]: the frozen eval populations cannot be trainable on a corpus that did not construct
    them — corpus_v5's probe had 186 of heldout600 trainable. TRAINABLE means train-side in ALL
    THREE, so one split suffices, and only `file` may be disturbed: its membership is a seeded
    random partition, while `temporal` and `novel_premises` membership is a PROPERTY."""
    from scmd.data.splits import assert_no_leakage, force_holdout

    sp = _three({"file": ({"x", "y", "z"}, {"w"}),
                 "temporal": ({"x", "w", "z"}, {"y"}),
                 "novel_premises": ({"y", "w", "z"}, {"x"})})
    out, info = force_holdout(sp, ["x", "y", "ghost"])
    assert_no_leakage(out)
    byname = {s.name: s for s in out}
    assert {"x", "y"} <= byname["file"].test, "the file split holds them out"
    assert byname["temporal"].train == {"x", "w", "z"}, "temporal is untouched — its membership is a date"
    assert byname["novel_premises"].train == {"y", "w", "z"}, "novel_premises is untouched — a property"
    trainable = set.intersection(*[set(s.train) for s in out])
    assert not ({"x", "y"} & trainable), "and one split is enough: the trainable set is the intersection"
    assert "z" in trainable, "an unrelated name still trains"
    assert info["n_present"] == 2 and info["n_absent"] == 1 and info["absent_names"] == ["ghost"]
    assert info["moved_per_split"] == {"file": 2, "temporal": 0, "novel_premises": 0}
    assert info["forced_into"] == "file"
    assert "forced test-side" in byname["file"].basis
    assert "forced test-side" not in byname["novel_premises"].basis


def test_forcing_into_novel_premises_is_what_broke_the_first_build_and_is_still_expressible():
    """The regression this restraint exists for: forcing a name into a property-defined split made
    `shard.novel_premise_violations` read 20 on corpus_v5 where the probe read 0. `into` stays a
    parameter so the wrong thing is SAYABLE and therefore testable, never the default."""
    from scmd.data.splits import force_holdout

    sp = _three({"file": ({"x", "q"}, {"w"}), "temporal": ({"x", "q"}, {"w"}),
                 "novel_premises": ({"x", "q"}, {"w"})})
    out, info = force_holdout(sp, ["x"], into="novel_premises")
    byname = {s.name: s for s in out}
    assert "x" in byname["novel_premises"].test and "x" in byname["file"].train
    assert info["moved_per_split"] == {"file": 0, "temporal": 0, "novel_premises": 1}


def test_force_holdout_refuses_a_split_name_that_is_not_there():
    """A typo would silently hold out nothing and the leak row would read the number it was
    supposed to make zero."""
    import pytest as _pytest

    from scmd.data.splits import SplitError, force_holdout

    sp = _three({"file": ({"x", "q"}, {"w"})})
    with _pytest.raises(SplitError, match="no split named"):
        force_holdout(sp, ["x"], into="flie")


# ── corpus_v5c: the prefix-filtering statement half must find exactly the rare/dense pairs ──────

def _pairs(res):
    return {(p["a"], p["b"]) for p in res.near_dups}


def _both(decls, owner, statements, **kw):
    from scmd.data.splits import cross_source_duplicates

    old = cross_source_duplicates(decls, owner, {}, statements, max_offenders=10**9, **kw)
    new = cross_source_duplicates(decls, owner, {}, statements, max_offenders=10**9,
                                  method="prefix", **kw)
    return old, new


def test_the_prefix_search_finds_the_twin_the_dense_pass_exists_for():
    """The completeness fixture above, re-run through the prefix search: the same 30 pairs."""
    twins = [f"b.t{i}" for i in range(30)]
    filler = [f"m.f{i}" for i in range(40)]
    decls = ["Mathlib.twin", *filler, *twins]
    owner = {"Mathlib.twin": "mathlib", **{f: "mathlib" for f in filler},
             **{t: "batteries" for t in twins}}
    statements = {"Mathlib.twin": _xstmt(0), **{t: _xstmt(0) for t in twins},
                  **{f: _xstmt(i + 1) for i, f in enumerate(filler)}}
    old, new = _both(decls, owner, statements)
    assert old.n_statement_pairs == new.n_statement_pairs == 30
    assert _pairs(old) == _pairs(new)
    assert new.as_dict()["method"] == "prefix" and "method" not in old.as_dict()


def test_the_prefix_search_agrees_pair_for_pair_on_random_corpora():
    """Randomised near-duplicates across three libraries, including exact twins, one-token edits and
    statements too short to shingle. Any pair one search finds and the other misses fails the test."""
    import random

    words = [f"w{i}" for i in range(40)] + ["→", "=", "∀", "(", ")", ":", "≤", "+"]
    for seed in range(12):
        rng = random.Random(seed)
        base = [" ".join(rng.choice(words) for _ in range(rng.choice([1, 2, 6, 12, 20])))
                for _ in range(60)]
        decls, owner, statements = [], {}, {}
        for i in range(240):
            src = rng.choice(["mathlib", "mathlib", "flt", "defs"])
            text = rng.choice(base)
            if rng.random() < 0.5:
                toks = text.split()
                if toks:
                    toks[rng.randrange(len(toks))] = rng.choice(words)
                text = " ".join(toks)
            d = f"{src}.d{i}"
            decls.append(d)
            owner[d] = src
            statements[d] = f"theorem x : {text}"
        old, new = _both(decls, owner, statements)
        assert _pairs(old) == _pairs(new), f"seed {seed}"
        assert old.n_dup_decls == new.n_dup_decls and old.n_statements_read == new.n_statements_read


def test_the_prefix_length_is_computed_exactly_at_the_threshold():
    """A pair AT the threshold: 9 shared shingles of 10. `0.9 * n` in floats can land a hair above
    an integer, so a float `ceil` would drop one prefix shingle, and it may be the only shared one."""
    from scmd.data.splits import shingles

    a = " ".join(f"t{i}" for i in range(21))                 # 19 shingles
    b = " ".join(f"t{i}" for i in range(20)) + " zz"         # 19 shingles, 18 shared
    sa, sb = shingles(a), shingles(b)
    assert (len(sa & sb), len(sa | sb)) == (18, 20)           # jaccard exactly 0.9
    decls = ["m.a", "f.b"] + [f"m.f{i}" for i in range(10)]
    owner = {"m.a": "mathlib", "f.b": "flt", **{f"m.f{i}": "mathlib" for i in range(10)}}
    statements = {"m.a": a, "f.b": b, **{f"m.f{i}": _xstmt(i + 1) for i in range(10)}}
    old, new = _both(decls, owner, statements)
    assert _pairs(old) == _pairs(new) == {("f.b", "m.a")}
