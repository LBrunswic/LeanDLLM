"""The denoising-state schema: documented, acyclic-enough to create, and honest about derivation.

These tests are PURE — `scmd.db.schema` imports no driver, so the schema can be reviewed and
diffed on a machine with no Postgres. Whether the DDL actually executes is a different question and
`tools/db/init_denoise_db.py --check` answers it against a real server.

The rule being enforced is `scmd/data/corpus_db.py`'s: a column without documentation is an error
rather than a blank row. That module records what the alternative cost — `atlas.sqlite` reached 111
silent columns because nothing ever forced the question.
"""

from __future__ import annotations

import pytest

from scmd.db import schema as S

pytestmark = pytest.mark.cpu_int


def test_every_column_is_documented():
    """The guard that makes this schema different from the one it learned from."""
    missing = [(t, c) for t, tab in S.TABLES.items() for c, col in tab.cols.items()
               if not col.doc and not col.unit]
    assert not missing, f"columns with no documentation and no unit: {missing}"


def test_the_undocumented_column_guard_actually_fires():
    """A guard nobody has seen fail is a guard nobody knows works."""
    tab = S.Table(doc="x", cols={"a": S.Col("integer", "documented")})
    saved = dict(S.TABLES)
    try:
        S.TABLES["bogus"] = tab
        S.COLUMN_DOCS.pop(("bogus", "a"), None)
        with pytest.raises(S.SchemaError, match="without documentation"):
            S.ddl()
    finally:
        S.TABLES.clear()
        S.TABLES.update(saved)


def test_the_trajectory_state_cycle_is_broken_by_a_deferred_constraint():
    """`denoise_traj.parent_state_id -> denoise_state` and `denoise_state.traj_id -> denoise_traj`
    is a REAL cycle: a branch's parent is a frame, and a frame belongs to a trajectory. It is not
    flattened away; the constraint is added after both tables exist."""
    stmts = S.ddl()
    create_traj = next(i for i, s in enumerate(stmts) if s.startswith("CREATE TABLE denoise_traj"))
    create_state = next(i for i, s in enumerate(stmts) if s.startswith("CREATE TABLE denoise_state"))
    alter = next(i for i, s in enumerate(stmts) if "fk_traj_parent_state" in s)
    assert alter > create_traj and alter > create_state
    assert "REFERENCES denoise_state" not in stmts[create_traj]


def test_a_state_points_at_its_trajectory_and_a_check_points_at_a_state():
    """The four levels, in the order the plan fixed them."""
    assert "REFERENCES denoise_traj" in S.ddl()[
        next(i for i, s in enumerate(S.ddl()) if s.startswith("CREATE TABLE denoise_state"))]
    assert "REFERENCES denoise_state" in S.ddl()[
        next(i for i, s in enumerate(S.ddl()) if s.startswith("CREATE TABLE lean_check"))]


def test_frames_are_declared_DERIVED_and_trajectories_are_not():
    """The doctrine this schema rests on: `frame(s)` is a pure function of `(y, resolved_at)`, so
    the trajectory is what is STORED and the state is materialised only so a check can point at it.
    A derived column that does not say so becomes a second source of truth."""
    state = S.TABLES["denoise_state"].cols
    for c in ("n_masked", "n_resolved_live", "n_holes", "frame_sha"):
        assert state[c].derived_from, f"denoise_state.{c} is derived and does not say so"
    traj = S.TABLES["denoise_traj"].cols
    assert not traj["y"].derived_from and not traj["resolved_at"].derived_from


def test_an_example_is_keyed_POSITIONALLY_and_never_by_declaration_name():
    """corpus_v5b has 995 duplicated names over 3,100 rows, so name -> row is one-to-many."""
    cols = S.TABLES["denoise_example"].cols
    assert "corpus_row" in cols and "integer" in cols["corpus_row"].sql
    assert not any("decl" in c for c in cols), f"a name-shaped key crept in: {list(cols)}"


def test_base_is_reproduced_from_seeds_rather_than_stored():
    """`assemble()` is pure in `(seed, epoch, example_id)` and `choose_k` draws K from the same."""
    cols = S.TABLES["denoise_example"].cols
    for c in ("corpus_seed", "seed", "epoch", "assemble_example_id"):
        assert c in cols
    assert cols["base_slots"].derived_from, "base_slots is a convenience and must say so"


def test_every_check_records_what_verified_it():
    """A change to `verify.py` invalidates every row it produced. Without these columns that
    invalidation is undetectable, which is the failure GAP-RUNS-016 is made of."""
    cols = S.TABLES["lean_check"].cols
    for c in ("verifier_sha", "repl_commit", "mathlib_rev"):
        assert c in cols and "NOT NULL" in cols[c].sql


def test_the_label_columns_are_both_present_and_both_NOT_NULL():
    """`doomed` without `feedback_valid` is an assertion; the pair is a claim with its own scope."""
    cols = S.TABLES["lean_check"].cols
    for c in ("doomed", "feedback_valid", "doom_reason", "error_kind"):
        assert "NOT NULL" in cols[c].sql


def test_status_is_documented_as_UNUSABLE_as_a_partial_label():
    """`verify.py`'s ladder puts `n_sorries` above `correct`, so a frame that both errors and holds
    holes reports 'sorry' and hides the error. A reader with a psql prompt must be told."""
    doc = S.TABLES["lean_check"].cols["status"].doc
    assert "NOT a partial-state label" in doc


def test_a_run_records_the_geometry_SELECTION_not_just_the_corpus():
    """corpus_v5b is a wide superset (ly=16384) and the checkpoints trained at ly=384, so the
    selection is the population and quoting the shard instead would name the wrong one."""
    assert "geometry_json" in S.TABLES["denoise_run"].cols


def test_the_markdown_renders_every_table_and_column():
    """Every column of every table this schema OWNS. A mirrored table's generated columns are
    documented where they are defined (`doc/corpus-database.md`) and the markdown says so."""
    md = S.markdown()
    for tname, tab in S.TABLES.items():
        assert f"## `{tname}`" in md
        if tab.mirror_of:
            assert f"GENERATED from `{tab.mirror_of}`" in md
            continue
        for cname in tab.cols:
            assert f"| `{cname}` |" in md


def test_the_doc_rows_cover_exactly_the_columns_the_ddl_writes():
    rows = {(t, c) for t, c, *_ in S.column_docs_rows()}
    assert rows == set(S.COLUMN_DOCS)


def test_text_caps_agree_with_the_verifier():
    """A row and the verdict it came from must not disagree about where a goal was truncated."""
    from scmd.lean.verify import MAX_MESSAGE_CHARS
    assert S.MAX_TEXT_CHARS == MAX_MESSAGE_CHARS


def test_the_committed_markdown_matches_this_module():
    """`doc/denoise-database.md` is GENERATED. A hand-edit there is a second description of the
    schema, and the one nobody re-derives is the one that goes stale."""
    from pathlib import Path
    doc = Path(__file__).resolve().parents[2] / "doc" / "denoise-database.md"
    assert doc.read_text() == S.markdown() + "\n", (
        "doc/denoise-database.md differs from scmd.db.schema.markdown(). Regenerate it:\n"
        "  python tools/db/init_denoise_db.py --markdown > doc/denoise-database.md")
