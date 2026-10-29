"""THE SCHEMA, AND ITS DOCUMENTATION, FROM ONE DEFINITION.

`scmd/data/corpus_db.py`'s discipline, applied to a database that does not exist yet: a column
without an entry in `COLUMN_DOCS` is an ERROR at DDL time, not a blank row in a reference table.
That module records why — `atlas.sqlite` reached 111 silent columns because nothing forced the
question, and a `SELECT` returned integer codes with no way to learn what they meant from inside
the file. This schema starts with the rule already on.

`ddl()` is pure text. No driver is imported here and none is needed to review, diff or test it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

#: Bumped when a documented MEANING changes, not when a column is added. Written into `_meta`.
#: 2: `denoise_run.corpus_id` became a foreign key into the corpus mirror — "must be refused at
#: load" stopped being a sentence and became a constraint.
DOC_VERSION: Final[int] = 2

#: Cap on a stored Lean goal or message body, in characters.
#:
#: Goal strings in a mathlib context are routinely kilobytes. At a million checks and ~2.4 reported
#: holes each, uncapped goals are ~2.4 GB of JSON before anything else. 2000 keeps `unsolved goals`
#: whole — the message that actually carries information — and matches
#: `scmd.lean.verify.MAX_MESSAGE_CHARS` so a row and its verdict cannot disagree about truncation.
MAX_TEXT_CHARS: Final[int] = 2000


class SchemaError(ValueError):
    """A column with no documentation, or a DDL request for a table that does not exist."""


@dataclass(frozen=True)
class Col:
    sql: str
    doc: str
    unit: str = ""
    #: Set when the column is DERIVED from another column in this schema. A derived column is
    #: allowed — a join needs something to point at — but it must say so and a test must re-derive
    #: it, or the derivation quietly becomes a second source of truth.
    derived_from: str = ""


@dataclass(frozen=True)
class Table:
    doc: str
    cols: dict[str, Col]
    extra: tuple[str, ...] = ()      # table-level constraints
    indexes: tuple[str, ...] = ()    # (name, definition) rendered as CREATE INDEX
    after: tuple[str, ...] = field(default=())
    #: Set on a table whose columns are GENERATED from another module's definitions. The markdown
    #: then points at that module instead of restating ~110 rows it does not own.
    mirror_of: str = ""


# ── the corpus mirror ────────────────────────────────────────────────────────────────────────────
#
# A MIRROR of an atlas-bearing shard's `atlas.sqlite` `rows` table, so a state can be joined to what
# its example IS — library, subject, role, proof length, |deps| — without leaving the database. The
# shard stays the authority: `tools/db/load_corpus_mirror.py` refuses a load whose `corpus_id`,
# `decls.txt` hash, row count or ANY row's declaration name disagrees with the shard's own bytes.
# Keyed by `corpus_id` rather than assumed to be one corpus, because the arch-family plan rebuilds
# corpus_v5b as `corpus_v5b_fam` and that is a different corpus with a different id.

_CORPUS = Table(
    doc=("One mirrored corpus. A `denoise_run` can only name a corpus that is here — the foreign "
         "key is what refuses an unmirrored one, rather than a join that silently returns nothing."),
    cols={
        "corpus_id": Col("text PRIMARY KEY", "the shard manifest's `corpus_id`, in full"),
        "shard_name": Col("text NOT NULL", "the shard directory's name, e.g. `corpus_v5b`"),
        "n_rows": Col("integer NOT NULL", "`manifest.n_examples`; the load asserts the mirror "
                                          "holds exactly this many rows", "rows"),
        "decls_sha256": Col("text NOT NULL",
                            "sha256 of `decls.txt`, COMPUTED at load — the manifest does not carry "
                            "it — and compared with the atlas's own `_meta.decls_sha256`"),
        "manifest_json": Col("jsonb NOT NULL", "the shard's `manifest.json`, verbatim"),
        "atlas_meta": Col("jsonb NOT NULL",
                          "`atlas.sqlite`'s `_meta`: the join witness, records/deps hashes, the "
                          "commit that exported it"),
        "loaded_by": Col("text NOT NULL", "commit of the loader that wrote this mirror"),
        "loaded_at": Col("timestamptz NOT NULL DEFAULT now()", "", "utc"),
    },
)

#: SQL type per atlas dtype. `i1`/`i2` fit `smallint` WITH the -1 sentinel; the `u16` metrics do
#: not (65535 overflows it), which is why they are listed separately rather than mapped by width.
_DTYPE_SQL: Final[dict[str, str]] = {"i1": "smallint", "i2": "smallint", "i4": "integer",
                                     "i8": "bigint"}
#: The columns `shard_metrics.py` adds beside the atlas's own, with the dtype it writes them in.
_JOIN_SQL: Final[dict[str, str]] = {
    "row": "integer NOT NULL", "decl": "text NOT NULL", "join_mode": "smallint",
    "atlas_row": "bigint", "row_dup_rank": "integer", "n_rows_same_name": "integer",
    "split_file": "smallint", "split_temporal": "smallint", "split_novel_premises": "smallint",
    "n_literal_outside_base": "integer",
}


def _corpus_row_table() -> Table:
    """`corpus_row`, GENERATED from `scmd.data.corpus_db` — the definitions that write
    `atlas.sqlite` — so the mirror cannot drift from what it mirrors. A column the export writes
    with no documentation or no SQL type is a `SchemaError` here, which carries `corpus_db`'s own
    undocumented-column refusal over rather than restating it."""
    from scmd.data import corpus_db
    from scmd.data.atlas import COLUMNS, METRICS_U16_COLUMNS

    dtype = dict(COLUMNS)
    cols: dict[str, Col] = {"corpus_id": Col("text NOT NULL REFERENCES corpus",
                                             "which mirrored corpus this row belongs to")}
    for name in corpus_db.exported_columns():
        doc = corpus_db.COLUMN_DOCS.get(name)
        if doc is None:
            raise SchemaError(f"corpus_row.{name}: exported by shard_metrics.py and documented "
                              "nowhere in scmd.data.corpus_db.COLUMN_DOCS")
        if name in _JOIN_SQL:
            sql = _JOIN_SQL[name]
        elif name in dtype:
            sql = _DTYPE_SQL[dtype[name]]
        elif name in METRICS_U16_COLUMNS:
            sql = "integer"
        elif name.endswith("_s") and doc.unit == "text":
            sql = "text"
        else:
            raise SchemaError(f"corpus_row.{name}: no SQL type — add it to _JOIN_SQL")
        text = doc.doc + (f" `-1`: {doc.missing}." if doc.missing else "")
        cols[name] = Col(sql, text, doc.unit)
    return Table(
        doc=("One row of a mirrored corpus, in `decls.txt` order — a copy of `atlas.sqlite`'s "
             "`rows`. `row` is the POSITIONAL key `denoise_example.corpus_row` joins on; quote it "
             "(`\"row\"`), it is an SQL keyword."),
        cols=cols,
        extra=('PRIMARY KEY (corpus_id, "row")',),
        indexes=("CREATE INDEX ix_corpus_row_decl ON corpus_row (corpus_id, decl)",),
        mirror_of="scmd.data.corpus_db",
    )


_CORPUS_CODE = Table(
    doc=("Every integer code in `corpus_row` that is not a dictionary index — role, subject_kind, "
         "charge_basis, join_mode, the splits, every bool. Written from `scmd.data.corpus_db.CODES`, "
         "which reads the codes from `scmd.data.atlas`, the module that computes them."),
    cols={
        "column_name": Col("text NOT NULL", "the `corpus_row` column"),
        "code": Col("integer NOT NULL", "the stored value"),
        "label": Col("text NOT NULL", "what it means"),
    },
    extra=("PRIMARY KEY (column_name, code)",),
)

_CORPUS_LOOKUP = Table(
    doc=("Every dictionary-coded `corpus_row` column decoded: library, module, keyword, theory, "
         "topic, subject, solution_key. PER CORPUS, because a dictionary index means nothing "
         "outside the atlas that assigned it."),
    cols={
        "corpus_id": Col("text NOT NULL REFERENCES corpus", "which corpus's dictionary"),
        "column_name": Col("text NOT NULL", "the `corpus_row` column"),
        "code": Col("integer NOT NULL", "the stored index"),
        "value": Col("text NOT NULL", "the string it stands for"),
    },
    extra=("PRIMARY KEY (corpus_id, column_name, code)",),
)

# ── the dimensions ───────────────────────────────────────────────────────────────────────────────

_CHECKPOINT = Table(
    doc=("One trained checkpoint. The dimension the failure study slices on: `objective_json` is "
         "the `[objective]` block a run was trained under, which is what 'the complex objectives' "
         "names."),
    cols={
        "checkpoint_id": Col("bigserial PRIMARY KEY", "surrogate key"),
        "run_id": Col("text NOT NULL", "as it appears in `MetricStore`'s `run` table — the join "
                                       "back to the training-side store"),
        "step": Col("integer NOT NULL", "optimiser step of this checkpoint", "steps"),
        "config_path": Col("text NOT NULL", "the config the run resolved, repo-relative"),
        "arm": Col("text NOT NULL", "`scmd` or `ar` — §9's matched pair"),
        "objective_json": Col("jsonb NOT NULL",
                              "the resolved `[objective]` block: pad_weight, t_weight, cart_p, "
                              "eos_terminator, p_tac, ptr_aux_weight. The slicing key."),
        "vocab_size": Col("integer NOT NULL",
                          "the MODEL's output vocabulary. Recorded because GAP-RUNS-016 is what "
                          "happens when a run's vocab and its shard's are never compared — s18 "
                          "read every pointer label as an ordinary token for 263,800 steps."),
        "params": Col("bigint", "parameter count, if known", "parameters"),
    },
    extra=("UNIQUE (run_id, step)",),
)

_DENOISE_RUN = Table(
    doc=("One campaign arm: a checkpoint, a sampler configuration and a corpus selection. Every "
         "state in the database descends from exactly one of these."),
    cols={
        "run_uuid": Col("uuid PRIMARY KEY", "chosen by the producer, so a shipped JSONL names its "
                                            "own run before the database has seen it"),
        "checkpoint_id": Col("bigint NOT NULL REFERENCES checkpoint", "which model sampled"),
        "corpus_id": Col("text NOT NULL REFERENCES corpus",
                         "the shard's own `corpus_id`. A FOREIGN KEY into the mirror: a run over a "
                         "corpus nobody mirrored cannot be joined to what its examples are, so the "
                         "load refuses it instead of storing states that answer no question."),
        "geometry_json": Col("jsonb NOT NULL",
                             "the lt/ly/lp/k_max SELECTION this run sampled over. corpus_v5b is a "
                             "WIDE superset (ly=16384) and the checkpoints were trained at "
                             "ly=384, so the selection — not the shard — is the population."),
        "sampler_json": Col("jsonb NOT NULL", "the frozen `SamplerConfig`"),
        "variant": Col("text", "a name from `scmd.eval.variants.VARIANTS`, when one applies"),
        "host": Col("text NOT NULL", "the machine that sampled. Not a throughput claim — see "
                                     "GAP-M7-008: the same checkpoint flips solved status across "
                                     "hosts, so sampling host is part of a state's identity."),
        "git_head": Col("text NOT NULL", "commit the sampler ran from"),
        "git_dirty": Col("boolean NOT NULL",
                         "whether that tree was clean. WR-123: a run-stage report that records "
                         "nothing about this scores runs nobody can reproduce."),
        "started_at": Col("timestamptz NOT NULL DEFAULT now()", "", "utc"),
        "finished_at": Col("timestamptz", "NULL while the arm is live", "utc"),
    },
)

# ── the example, the trajectory, the state ───────────────────────────────────────────────────────

_DENOISE_EXAMPLE = Table(
    doc=("One (run, corpus row, draw). Carries the SEEDS that reproduce BASE rather than BASE "
         "itself: `scmd.data.assemble.assemble` is pure in `(seed, epoch, example_id)` and "
         "`choose_k` draws K from the same, so four integers reconstruct the slot assignment "
         "exactly. Storing K premise names per row instead would be ~2.5 GB of duplicated text."),
    cols={
        "example_id": Col("bigserial PRIMARY KEY", "surrogate key"),
        "run_uuid": Col("uuid NOT NULL REFERENCES denoise_run", "the arm this example belongs to"),
        "corpus_row": Col("integer NOT NULL",
                          "POSITIONAL index into the shard, never the declaration name. "
                          "`decls.txt` carries 995 duplicated names over 3,100 rows on corpus_v5b, "
                          "so name -> row is one-to-many and `{name: index}` is always wrong."),
        "draw": Col("integer NOT NULL", "which of the arm's n draws for this row"),
        "corpus_seed": Col("bigint NOT NULL", "the shard's own seed"),
        "seed": Col("bigint NOT NULL", "assembly seed"),
        "epoch": Col("integer NOT NULL", "assembly epoch — the slot shuffle is per-epoch"),
        "assemble_example_id": Col("bigint NOT NULL",
                                   "the `example_id` `assemble()` takes. NOT this table's "
                                   "`example_id`: one is a surrogate key, the other is an argument "
                                   "to a pure function, and conflating them would silently "
                                   "reconstruct the wrong BASE."),
        "k": Col("integer NOT NULL", "slots this example presents", "slots"),
        "base_slots": Col("integer[]",
                          "interned premise ids in slot order, for querying without re-running "
                          "assembly.",
                          derived_from="the four seeds + the shard's premise pools"),
    },
    extra=("UNIQUE (run_uuid, corpus_row, draw)",),
    indexes=("CREATE INDEX ix_example_corpus_row ON denoise_example (corpus_row)",),
)

_DENOISE_TRAJ = Table(
    doc=("One sampled trajectory. THE TREE EDGE lives here: `parent_state_id` is NULL for a root "
         "and names a frame for a branch resumed after Lean pruned a path. Frames are not stored "
         "— `y` and `resolved_at` reconstruct every one of them exactly."),
    cols={
        "traj_id": Col("bigserial PRIMARY KEY", "surrogate key"),
        "example_id": Col("bigint NOT NULL REFERENCES denoise_example",
                          "the (run, corpus row, draw) this trajectory is a sample of"),
        "parent_state_id": Col("bigint REFERENCES denoise_state",
                               "the frame this trajectory resumed from. NULL = a root draw."),
        "branch_round": Col("integer NOT NULL DEFAULT 0", "0 for a root; incremented per resample"),
        "depth": Col("integer NOT NULL DEFAULT 0",
                     "distance from the root, so an ancestor query has a bound without a "
                     "recursive CTE.",
                     derived_from="parent_state_id chain"),
        "seed": Col("bigint NOT NULL", "the draw's generator seed"),
        "y": Col("bytea NOT NULL",
                 "final token ids, little-endian int32. `bytea` and not `integer[]` because Ly "
                 "reaches 16,384 on corpus_v5b and a Postgres array carries per-element overhead."),
        "resolved_at": Col("bytea NOT NULL",
                           "step each position was finalised at, little-endian int16. With `y` "
                           "this IS every frame."),
        "steps_taken": Col("integer NOT NULL", "", "steps"),
        "verified": Col("boolean",
                        "did the FINAL state verify. NULL until it has been checked."),
        "created_at": Col("timestamptz NOT NULL DEFAULT now()", "", "utc"),
    },
    indexes=("CREATE INDEX ix_traj_example ON denoise_traj (example_id)",
             "CREATE INDEX ix_traj_parent ON denoise_traj (parent_state_id) "
             "WHERE parent_state_id IS NOT NULL"),
)

_DENOISE_STATE = Table(
    doc=("One intermediate frame. DERIVED from its trajectory and materialised only because "
         "`lean_check` must point at something joinable. Measured: the shipped sampler passes "
         "through ~2.6 of these per draw, not 31 — the states are the DISTINCT resolution steps "
         "in the live region, so there is nothing to subsample."),
    cols={
        "state_id": Col("bigserial PRIMARY KEY", "surrogate key"),
        "traj_id": Col("bigint NOT NULL REFERENCES denoise_traj",
                       "the trajectory this frame is a pure function of"),
        "step": Col("integer NOT NULL", "the resolution step this frame stands at", "steps"),
        "n_masked": Col("integer NOT NULL", "masked positions in the live region", "tokens",
                        derived_from="traj.resolved_at at `step`"),
        "n_resolved_live": Col("integer NOT NULL", "resolved non-pad positions", "tokens",
                               derived_from="traj.y + traj.resolved_at at `step`"),
        "n_holes": Col("integer NOT NULL",
                       "CONTIGUOUS masked runs — what the renderer turns into `sorry`s, which is "
                       "not the same as `n_masked`.", "holes",
                       derived_from="traj.resolved_at at `step`"),
        "first_hole_char": Col("integer",
                               "offset of the first hole in the rendered source; NULL if none"),
        "prefix_end": Col("integer NOT NULL",
                          "end of the COMPLETION-INVARIANT prefix. Strictly <= "
                          "`first_hole_char`: the renderer injects a separator space in front of "
                          "each hole and that character is in no completion. This — not "
                          "`first_hole_char` — is the boundary the doom predicate compares "
                          "against."),
        "trailing_hole": Col("boolean NOT NULL",
                             "the last hole reaches the live end. True on essentially every real "
                             "frame, because the pad tail is undecided until the final step."),
        "frame_sha": Col("bytea NOT NULL",
                         "sha256 of the frame's ids. Dedup key within a trajectory.",
                         derived_from="traj.y + traj.resolved_at at `step`"),
    },
    extra=("UNIQUE (traj_id, step)",),
)

_LEAN_CHECK = Table(
    doc=("One Lean check of one state. Separate from `denoise_state` because a state may be "
         "checked more than once — under the truncation fallback, or again after `verify.py` "
         "changes."),
    cols={
        "check_id": Col("bigserial PRIMARY KEY", "surrogate key"),
        "state_id": Col("bigint NOT NULL REFERENCES denoise_state",
                        "the frame that was rendered and checked"),
        "render_mode": Col("text NOT NULL",
                           "`sorry` or `truncated-fallback`. The fallback is entered when the "
                           "elaborator reported fewer holes than were injected, i.e. it never "
                           "reached them."),
        "source_sha": Col("bytea NOT NULL", "sha256 of the Lean text. The memo key, with decl."),
        "source": Col("text NOT NULL", "the Lean the REPL actually saw"),
        "status": Col("text NOT NULL",
                      "`scmd.lean.verify`'s status. NOT a partial-state label: that ladder puts "
                      "`n_sorries` above `correct`, so a frame that BOTH errors and holds holes "
                      "reports 'sorry' and hides the error. Read `doomed`/`feedback_valid`."),
        "verified": Col("boolean NOT NULL", "closed AND admissible AND axioms_ok"),
        "admissible": Col("boolean NOT NULL",
                          "every library name the candidate writes is in BASE u ambient. Read over "
                          "the WHOLE render, which contains our injected `sorry` — family C's "
                          "`outside_base_prefix` is the sound one."),
        "correct": Col("boolean NOT NULL",
                       "the elaborator accepted it with no errors and no `sorry`. Essentially "
                       "always False on a partial state, which has holes by definition."),
        "axioms_ok": Col("boolean NOT NULL",
                         "`#print axioms` stayed inside AMBIENT_V1. Defaults True on a partial "
                         "check: the round trip is unreachable while `n_sorries > 0`."),
        "n_errors": Col("integer NOT NULL", "error-severity diagnostics", "messages"),
        "n_holes_injected": Col("integer NOT NULL", "holes the renderer wrote", "holes"),
        "n_holes_reported": Col("integer NOT NULL",
                                "holes the elaborator reached. A LOWER BOUND on those rendered: "
                                "the pinned REPL drops a term `sorry` with no expected type.",
                                "holes"),
        "first_error_char": Col("integer",
                                "proof-relative offset of the first PLACEABLE error; NULL when "
                                "there is none or Lean's position could not be resolved. Never 0 "
                                "as a stand-in for 'unknown' — that would read as 'before every "
                                "hole' and label the row doomed."),
        "diagnostics": Col("jsonb NOT NULL DEFAULT '[]'::jsonb",
                           "every message with severity and position, bodies capped. GAP-M7-003: "
                           "`verify()` used to truncate these to three 300-char strings with the "
                           "positions dropped."),
        "holes": Col("jsonb NOT NULL DEFAULT '[]'::jsonb",
                     "per reached hole: position, GOAL STATE, and the REPL's `proofState` handle. "
                     "The richest signal here and it costs no extra round trip."),
        "tactic_spans": Col("jsonb NOT NULL DEFAULT '[]'::jsonb",
                            "proof-relative `(start, end)` per tactic"),
        "outside_base_prefix": Col("text[] NOT NULL DEFAULT '{}'",
                                   "names in the PREFIX outside BASE u ambient — family C's "
                                   "evidence"),
        "doomed": Col("boolean NOT NULL",
                      "no completion of this state verifies. Asserted ONLY when "
                      "`feedback_valid`; False never means 'will complete'."),
        "feedback_valid": Col("boolean NOT NULL",
                              "a pre-registered sound family fired. False marks a row that is "
                              "informative but claims nothing — every error at or right of the "
                              "first hole lands here, because a `sorry` CLOSES the current goal "
                              "and everything after it runs on a different one."),
        "doom_reason": Col("text NOT NULL",
                           "`parse-before-hole`, `elab-before-hole`, `inadmissible-prefix` or "
                           "`none`"),
        "error_kind": Col("text NOT NULL",
                          "`parse` / `elab` / `none`, derived from POSITION AND REPLY SHAPE and "
                          "never from message prose — Lean's text changes between toolchains."),
        "elapsed_ms": Col("integer NOT NULL", "", "ms"),
        "decided_at": Col("text NOT NULL", "`stage1` or `stage2`"),
        "verifier_sha": Col("text NOT NULL",
                            "sha256 of `scmd/lean/verify.py` + `scmd/lean/partial.py`. Not "
                            "decoration: a change to either invalidates every row it produced, "
                            "and without this column that invalidation is undetectable."),
        "repl_commit": Col("text NOT NULL", "the pinned REPL revision"),
        "mathlib_rev": Col("text NOT NULL", "the pinned mathlib revision"),
        "checked_at": Col("timestamptz NOT NULL DEFAULT now()", "", "utc"),
    },
    extra=("UNIQUE (state_id, render_mode, verifier_sha)",),
    indexes=("CREATE INDEX ix_check_state ON lean_check (state_id)",
             "CREATE INDEX ix_check_doomed ON lean_check (doomed) WHERE feedback_valid",
             "CREATE INDEX ix_check_reason ON lean_check (doom_reason)"),
)

TABLES: Final[dict[str, Table]] = {
    "corpus": _CORPUS,
    "corpus_row": _corpus_row_table(),
    "corpus_code": _CORPUS_CODE,
    "corpus_lookup": _CORPUS_LOOKUP,
    "checkpoint": _CHECKPOINT,
    "denoise_run": _DENOISE_RUN,
    "denoise_example": _DENOISE_EXAMPLE,
    "denoise_traj": _DENOISE_TRAJ,
    "denoise_state": _DENOISE_STATE,
    "lean_check": _LEAN_CHECK,
}

#: Flattened `(table, column) -> Col`, which is what the undocumented-column guard reads.
COLUMN_DOCS: Final[dict[tuple[str, str], Col]] = {
    (t, c): col for t, tab in TABLES.items() for c, col in tab.cols.items()
}


def table_names() -> tuple[str, ...]:
    """Creation order. `denoise_traj` references `denoise_state` and vice versa, so one of the two
    foreign keys is added AFTER both tables exist — see `ddl`."""
    return tuple(TABLES)


def ddl() -> list[str]:
    """Every statement, in an order Postgres will accept.

    `denoise_traj.parent_state_id -> denoise_state` and `denoise_state.traj_id -> denoise_traj` are
    a genuine cycle: a branch's parent is a frame, and a frame belongs to a trajectory. The cycle is
    real and not an artifact of the modelling, so the `parent_state_id` constraint is added last
    rather than the relationship being flattened into something less honest.
    """
    undocumented = [(t, c) for t, tab in TABLES.items() for c in tab.cols
                    if (t, c) not in COLUMN_DOCS]
    if undocumented:  # unreachable by construction; kept so a refactor cannot make it reachable
        raise SchemaError(f"columns written without documentation: {undocumented}")

    out: list[str] = []
    deferred: list[str] = []
    for name, tab in TABLES.items():
        lines = []
        for col, spec in tab.cols.items():
            sql = spec.sql
            # Break the cycle: declare the column, add the reference once both tables exist.
            if name == "denoise_traj" and col == "parent_state_id":
                sql = "bigint"
                deferred.append(
                    "ALTER TABLE denoise_traj ADD CONSTRAINT fk_traj_parent_state "
                    "FOREIGN KEY (parent_state_id) REFERENCES denoise_state (state_id)")
            lines.append(f'  "{col}" {sql}')
        lines.extend(f"  {x}" for x in tab.extra)
        out.append(f"CREATE TABLE {name} (\n" + ",\n".join(lines) + "\n)")
    out.extend(deferred)
    for tab in TABLES.values():
        out.extend(tab.indexes)
    out.extend([
        "CREATE TABLE _meta (key text PRIMARY KEY, value text)",
        "CREATE TABLE _tables (name text PRIMARY KEY, position integer, description text)",
        'CREATE TABLE _columns (table_name text, name text, position integer, sql_type text, '
        'unit text, description text, derived_from text, PRIMARY KEY (table_name, name))',
    ])
    return out


def column_docs_rows() -> list[tuple[str, str, int, str, str, str, str]]:
    """`_columns`' contents: one row per column, written INTO the database.

    The same reason `scmd/data/corpus_db.py` does it — a reader with a psql prompt and no repo can
    learn what a column means from the database itself.
    """
    rows = []
    for tname, tab in TABLES.items():
        for i, (cname, col) in enumerate(tab.cols.items()):
            rows.append((tname, cname, i, col.sql, col.unit, col.doc, col.derived_from))
    return rows


def markdown() -> str:
    """`doc/denoise-database.md`, rendered from this module. Host- and campaign-independent."""
    out = ["# The denoising-state database", "",
           "Generated from `scmd/db/schema.py`. Do not edit — a test compares the two.", "",
           f"Doc version {DOC_VERSION}. Text columns are capped at {MAX_TEXT_CHARS} characters.",
           ""]
    for tname, tab in TABLES.items():
        out += [f"## `{tname}`", "", tab.doc, "",
                "| column | type | unit | derived from | meaning |", "|---|---|---|---|---|"]
        shown = tab.cols.items()
        if tab.mirror_of:
            # The generated columns are documented where they are defined, and in `_columns`.
            shown = [(c, col) for c, col in tab.cols.items() if c in ("corpus_id", "row", "decl")]
        for cname, col in shown:
            doc = col.doc.replace("\n", " ").replace("|", "\\|")
            out.append(f"| `{cname}` | `{col.sql}` | {col.unit or '—'} | "
                       f"{('`' + col.derived_from + '`') if col.derived_from else '—'} | {doc} |")
        if tab.mirror_of:
            out += ["", f"…plus {len(tab.cols) - 3} columns GENERATED from `{tab.mirror_of}` — "
                    "documented in `doc/corpus-database.md` and, inside the database, in "
                    f"`_columns WHERE table_name = '{tname}'`."]
        out.append("")
    return "\n".join(out)
