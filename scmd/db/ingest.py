"""Load trajectories, Lean checks and branches into the denoising database. One transaction each.

THREE LOADS, ONE SHAPE. Each writes COPY-text staging files, then runs a single `psql -1` script:
`\\copy` into TEMP tables keyed by what the PRODUCER knows, then `INSERT … SELECT` joins those keys
to the surrogate ids the database assigns — because `COPY` cannot hand a `bigserial` back, and a
producer on another host never sees one.

  * a TRAJECTORY DUMP (`sampler_screen.py --record-trajectories`): `checkpoint` (upserted, and
    refused if the same `(run, step)` was recorded with a different arm, vocab or objective),
    `denoise_run`, `denoise_example`, root `denoise_traj`, and `denoise_state` DERIVED here from
    `scmd.db.frames.frames_of` -> `render_partial`. Keyed `(run_uuid, corpus_row, draw)`.
  * LEAN CHECKS (`tools/measure/partial_verify.py`): `lean_check`, keyed to a state by
    `(run_uuid, corpus_row, draw, step)` for a root trajectory and `(parent_state_id, seed, step)`
    for a branch. A check that matches no state REFUSES THE LOAD — the two sides derived frames
    differently, which is a bug, not a row to drop.
  * BRANCHES (`tools/measure/branch_resample.py`): a `denoise_traj` whose `parent_state_id` is set,
    `branch_round`/`depth` computed from the parent IN SQL (never trusted from the file), and its
    NEW frames only — those after the parent's step, since the earlier ones ARE the parent's.

THE WITNESS. A dump names each target by POSITIONAL `corpus_row` and also carries `decl`; before
anything is inserted, every staged row's `decl` is compared with `corpus_row.decl` in the mirror.
A disagreement — a row index from a different corpus, an off-by-one, a stale mirror — raises inside
the transaction, so nothing lands.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from scmd.db.frames import Frame, frames_of, pack_i16, pack_i32, state_fields
from scmd.db.psql import q, run_script, sql_text, tsv_line

PROVENANCE_SCHEMA = "screen-provenance-v1"
TRAJ_KEYS = ("corpus_row", "ids", "resolved_at", "draw_seed", "steps_taken", "k")


class IngestRefused(ValueError):
    """The input cannot be loaded as it stands. Nothing was written."""


@dataclass
class Counts:
    trajectories: int = 0
    states: int = 0
    refused: dict[str, int] = field(default_factory=dict)

    def refuse(self, why: str) -> None:
        self.refused[why] = self.refused.get(why, 0) + 1


# ── derived state rows, shared by the dump and branch loads ──────────────────────────────────────

def _state_cols(frame: Frame, row: dict[str, Any], *, vocab_size: int, tokenizer: Any,
                counts: Counts) -> tuple | None:
    from scmd.tok.render import EmptyFrame, PointerError

    try:
        f = state_fields(frame, live=_live(row), base_names=row["base_names"],
                         vocab_size=vocab_size, tokenizer=tokenizer)
    except EmptyFrame:
        counts.refuse("empty-frame")
        return None
    except PointerError:
        counts.refuse("pointer")
        return None
    return (f["step"], f["n_masked"], f["n_resolved_live"], f["n_holes"], f["first_hole_char"],
            f["prefix_end"], f["trailing_hole"], f["frame_sha"])


def _live(row: dict[str, Any]) -> int:
    from scmd.db.frames import live_len
    return int(row["n_live"]) if row.get("n_live") is not None else live_len(row["ids"])


_STATE_DERIVED = ("n_masked", "n_resolved_live", "n_holes", "first_hole_char", "prefix_end",
                  "trailing_hole", "frame_sha")


# ── trajectory dumps ─────────────────────────────────────────────────────────────────────────────

def load_provenance(path: Path) -> dict[str, Any]:
    prov = json.loads(Path(path).read_text(encoding="utf-8"))
    if prov.get("schema") != PROVENANCE_SCHEMA:
        raise IngestRefused(f"{path} is not a {PROVENANCE_SCHEMA} provenance file "
                            f"(schema {prov.get('schema')!r})")
    return prov


def variant_of(prov: dict[str, Any], jsonl: Path, variant: str | None) -> str:
    if variant:
        if variant not in prov["variants"]:
            raise IngestRefused(f"variant {variant!r} is not in the provenance "
                                f"({sorted(prov['variants'])})")
        return variant
    hits = [v for v, d in prov["variants"].items() if d.get("jsonl") == Path(jsonl).name]
    if len(hits) != 1:
        raise IngestRefused(f"cannot tell which variant {Path(jsonl).name} is; pass --variant")
    return hits[0]


def write_dump_files(prov: dict[str, Any], variant: str, rows: Iterable[dict[str, Any]],
                     workdir: Path, *, tokenizer: Any) -> Counts:
    run_uuid = prov["variants"][variant]["run_uuid"]
    vocab = int(prov["checkpoint"]["vocab_size"])
    c = Counts()
    with (workdir / "traj.tsv").open("w", encoding="utf-8") as ft, \
            (workdir / "state.tsv").open("w", encoding="utf-8") as fs:
        for row in rows:
            missing = [k for k in TRAJ_KEYS if k not in row]
            if missing:
                raise IngestRefused(f"a row carries no {missing}: this dump was not written with "
                                    "--record-trajectories, so its frames cannot be derived")
            if row.get("variant", variant) != variant:
                raise IngestRefused(f"a {row.get('variant')!r} row in the {variant!r} file")
            key = (run_uuid, int(row["corpus_row"]), int(row["draw"]))
            ft.write(tsv_line((*key, row["decl"], int(row["draw_seed"]), pack_i32(row["ids"]),
                               pack_i16(row["resolved_at"]), int(row["steps_taken"]),
                               int(row["k"]))))
            c.trajectories += 1
            for fr in frames_of(row["ids"], row["resolved_at"], _live(row)):
                cols = _state_cols(fr, row, vocab_size=vocab, tokenizer=tokenizer, counts=c)
                if cols is not None:
                    fs.write(tsv_line((*key, *cols)))
                    c.states += 1
    return c


def dump_script(prov: dict[str, Any], variant: str, workdir: Path) -> str:
    ck, corpus, asm = prov["checkpoint"], prov["corpus"], prov["assembly"]
    v = prov["variants"][variant]
    cid = q(corpus["corpus_id"])
    ck_where = f"run_id = {q(ck['run'])} AND step = {int(ck['step'])}"
    sampler = {"sampler": v["sampler"], "sampling": prov["sampling"], "assembly": asm}
    return f"""
INSERT INTO checkpoint (run_id, step, config_path, arm, objective_json, vocab_size, params)
VALUES ({q(ck['run'])}, {int(ck['step'])}, {q(ck['config_path'])}, {q(ck['arm'])},
        {q(json.dumps(ck['objective'], sort_keys=True))}::jsonb, {int(ck['vocab_size'])},
        {int(ck['params']) if ck.get('params') is not None else 'NULL'})
ON CONFLICT (run_id, step) DO NOTHING;
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM checkpoint WHERE {ck_where} AND arm = {q(ck['arm'])}
                 AND vocab_size = {int(ck['vocab_size'])}
                 AND objective_json = {q(json.dumps(ck['objective'], sort_keys=True))}::jsonb) THEN
    RAISE EXCEPTION 'checkpoint (%, %) is already recorded with another arm, vocab or objective',
      {q(ck['run'])}, {int(ck['step'])};
  END IF; END $$;
INSERT INTO denoise_run (run_uuid, checkpoint_id, corpus_id, geometry_json, sampler_json, variant,
                         host, git_head, git_dirty, finished_at)
SELECT {q(v['run_uuid'])}, checkpoint_id, {cid},
       {q(json.dumps(prov['geometry'], sort_keys=True))}::jsonb,
       {q(json.dumps(sampler, sort_keys=True))}::jsonb, {q(variant)}, {q(prov['host'])},
       {q(prov['git_head'])}, {'true' if prov['git_dirty'] else 'false'}, now()
FROM checkpoint WHERE {ck_where};
CREATE TEMP TABLE st_traj (run_uuid uuid, corpus_row integer, draw integer, decl text,
  seed bigint, y bytea, resolved_at bytea, steps_taken integer, k integer);
\\copy st_traj FROM '{workdir / "traj.tsv"}'
DO $$ DECLARE bad bigint; ex text; BEGIN
  SELECT count(*), min(s.corpus_row || ':' || s.decl || ' vs ' || coalesce(c.decl, '<no row>'))
    INTO bad, ex
    FROM st_traj s LEFT JOIN corpus_row c ON c.corpus_id = {cid} AND c."row" = s.corpus_row
   WHERE c.decl IS DISTINCT FROM s.decl;
  IF bad > 0 THEN
    RAISE EXCEPTION '% row(s) name a declaration the mirror does not have at that corpus_row, '
                    'e.g. %', bad, ex;
  END IF; END $$;
INSERT INTO denoise_example (run_uuid, corpus_row, draw, corpus_seed, seed, epoch,
                             assemble_example_id, k)
SELECT run_uuid, corpus_row, draw, {int(corpus['seed'])}, {int(asm['seed'])}, {int(asm['epoch'])},
       corpus_row, k FROM st_traj;
INSERT INTO denoise_traj (example_id, seed, y, resolved_at, steps_taken)
SELECT e.example_id, s.seed, s.y, s.resolved_at, s.steps_taken
FROM st_traj s JOIN denoise_example e
  ON e.run_uuid = s.run_uuid AND e.corpus_row = s.corpus_row AND e.draw = s.draw;
CREATE TEMP TABLE st_state (run_uuid uuid, corpus_row integer, draw integer, step integer,
  n_masked integer, n_resolved_live integer, n_holes integer, first_hole_char integer,
  prefix_end integer, trailing_hole boolean, frame_sha bytea);
\\copy st_state FROM '{workdir / "state.tsv"}'
INSERT INTO denoise_state (traj_id, step, {", ".join(_STATE_DERIVED)})
SELECT t.traj_id, s.step, {", ".join("s." + c for c in _STATE_DERIVED)}
FROM st_state s
JOIN denoise_example e
  ON e.run_uuid = s.run_uuid AND e.corpus_row = s.corpus_row AND e.draw = s.draw
JOIN denoise_traj t ON t.example_id = e.example_id AND t.parent_state_id IS NULL;
SELECT (SELECT count(*) FROM denoise_traj t JOIN denoise_example e USING (example_id)
         WHERE e.run_uuid = {q(v['run_uuid'])}) || '|' ||
       (SELECT count(*) FROM denoise_state s JOIN denoise_traj t USING (traj_id)
         JOIN denoise_example e USING (example_id) WHERE e.run_uuid = {q(v['run_uuid'])});
"""


def ingest_dump(prov: dict[str, Any], variant: str, rows: Iterable[dict[str, Any]], *,
                port: int, dbname: str, workdir: Path, tokenizer: Any) -> dict[str, Any]:
    cid, run_uuid = prov["corpus"]["corpus_id"], prov["variants"][variant]["run_uuid"]
    if not sql_text(port, dbname, f"SELECT 1 FROM corpus WHERE corpus_id = {q(cid)};",
                    tuples=True).strip():
        raise IngestRefused(
            f"corpus {cid[:16]} ({prov['corpus'].get('shard')}) is not mirrored in {dbname}, so "
            "its "
            "states could not be joined to what their examples are. Mirror it first "
            "(tools/db/load_corpus_mirror.py) — or, if that corpus was deliberately left out, this "
            "dump is out of scope.")
    if sql_text(port, dbname, f"SELECT 1 FROM denoise_run WHERE run_uuid = {q(run_uuid)};",
                tuples=True).strip():
        raise IngestRefused(f"run {run_uuid} ({variant}) is already loaded")
    c = write_dump_files(prov, variant, rows, workdir, tokenizer=tokenizer)
    script = workdir / "ingest.sql"
    script.write_text(dump_script(prov, variant, workdir), encoding="utf-8")
    n_traj, n_state = map(int, run_script(port, dbname, script).strip().splitlines()[-1].split("|"))
    if (n_traj, n_state) != (c.trajectories, c.states):
        raise IngestRefused(f"loaded {n_traj}/{n_state} but wrote {c.trajectories}/{c.states}")
    return {"run_uuid": run_uuid, "variant": variant, "trajectories": n_traj, "states": n_state,
            "frames_refused": c.refused}


# ── Lean checks ──────────────────────────────────────────────────────────────────────────────────

#: `lean_check`'s columns a check row carries, in table order. `check_id`, `state_id` and
#: `checked_at` are the database's.
CHECK_COLUMNS: tuple[str, ...] = (
    "render_mode", "source_sha", "source", "status", "verified", "admissible", "correct",
    "axioms_ok", "n_errors", "n_holes_injected", "n_holes_reported", "first_error_char",
    "diagnostics", "holes", "tactic_spans", "outside_base_prefix", "doomed", "feedback_valid",
    "doom_reason", "error_kind", "elapsed_ms", "decided_at", "verifier_sha", "repl_commit",
    "mathlib_rev")
ROOT_KEY = ("run_uuid", "corpus_row", "draw", "step")
BRANCH_KEY = ("parent_state_id", "seed", "step")


def check_record(verdict: Any, label: Any, *, render_mode: str, source: str,
                 verifier_sha: str, repl_commit: str, mathlib_rev: str) -> dict[str, Any]:
    """One `lean_check` row from `scmd.lean.partial.verify_partial`'s pair — THE definition of the
    row shape, so `partial_verify.py` and this loader cannot disagree about a column."""
    import hashlib

    return {
        "render_mode": render_mode,
        "source_sha": hashlib.sha256(source.encode("utf-8")).hexdigest(),
        "source": source, "status": verdict.status, "verified": verdict.verified,
        "admissible": verdict.admissible, "correct": verdict.correct,
        "axioms_ok": verdict.axioms_ok, "n_errors": verdict.n_errors,
        "n_holes_injected": label.n_holes_injected, "n_holes_reported": label.n_holes_reported,
        "first_error_char": label.first_error_char,
        "diagnostics": [d.as_dict() for d in verdict.diagnostics],
        "holes": [h.as_dict() for h in verdict.holes],
        "tactic_spans": [list(s) for s in verdict.tactic_char_spans],
        "outside_base_prefix": list(label.outside_base_prefix),
        "doomed": label.doomed, "feedback_valid": label.feedback_valid,
        "doom_reason": label.doom_reason, "error_kind": label.error_kind,
        "elapsed_ms": int(round(verdict.elapsed_s * 1000)), "decided_at": verdict.decided_at,
        "verifier_sha": verifier_sha, "repl_commit": repl_commit, "mathlib_rev": mathlib_rev,
    }


_CHECK_SQL = {"source_sha": "bytea", "verified": "boolean", "admissible": "boolean",
              "correct": "boolean", "axioms_ok": "boolean", "n_errors": "integer",
              "n_holes_injected": "integer", "n_holes_reported": "integer",
              "first_error_char": "integer", "diagnostics": "jsonb", "holes": "jsonb",
              "tactic_spans": "jsonb", "outside_base_prefix": "text[]", "doomed": "boolean",
              "feedback_valid": "boolean", "elapsed_ms": "integer"}


def _check_value(col: str, v: Any) -> Any:
    if col == "source_sha":
        return bytes.fromhex(v)
    if col in ("diagnostics", "holes", "tactic_spans"):
        return json.dumps(v, sort_keys=True)
    return v


def ingest_checks(rows: Iterable[dict[str, Any]], *, port: int, dbname: str,
                  workdir: Path) -> dict[str, Any]:
    """Rows whose `kind` is not `check` — `partial_verify.py`'s infrastructure rows (memory-bound,
    verify-error) and its soundness-control `final` rows — are NOT labels of a state and are
    counted, not loaded."""
    n = skipped = 0
    with (workdir / "check.tsv").open("w", encoding="utf-8") as fh:
        for r in rows:
            if r.get("kind", "check") != "check":
                skipped += 1
                continue
            if all(r.get(k) is not None for k in ROOT_KEY):
                key = ("root", r["run_uuid"], r["corpus_row"], r["draw"], None, None, r["step"])
            elif all(r.get(k) is not None for k in BRANCH_KEY):
                key = ("branch", None, None, None, r["parent_state_id"], r["seed"], r["step"])
            else:
                raise IngestRefused(f"a check row carries neither {ROOT_KEY} nor {BRANCH_KEY}: "
                                    "it cannot be joined to a state (a pilot dump is JSONL-only)")
            fh.write(tsv_line((*key, *(_check_value(c, r[c]) for c in CHECK_COLUMNS))))
            n += 1
    cols = ", ".join(f"{c} {_CHECK_SQL.get(c, 'text')}" for c in CHECK_COLUMNS)
    names = ", ".join(CHECK_COLUMNS)
    script = workdir / "checks.sql"
    script.write_text(f"""
CREATE TEMP TABLE st_check (key_kind text, run_uuid uuid, corpus_row integer, draw integer,
  parent_state_id bigint, seed bigint, step integer, {cols});
\\copy st_check FROM '{workdir / "check.tsv"}'
CREATE TEMP TABLE st_resolved AS
  SELECT s.state_id, c.* FROM st_check c
    JOIN denoise_example e ON c.key_kind = 'root' AND e.run_uuid = c.run_uuid
     AND e.corpus_row = c.corpus_row AND e.draw = c.draw
    JOIN denoise_traj t ON t.example_id = e.example_id AND t.parent_state_id IS NULL
    JOIN denoise_state s ON s.traj_id = t.traj_id AND s.step = c.step
  UNION ALL
  SELECT s.state_id, c.* FROM st_check c
    JOIN denoise_traj t ON c.key_kind = 'branch' AND t.parent_state_id = c.parent_state_id
     AND t.seed = c.seed
    JOIN denoise_state s ON s.traj_id = t.traj_id AND s.step = c.step;
DO $$ DECLARE got bigint; want bigint; BEGIN
  SELECT count(*) INTO got FROM st_resolved; SELECT count(*) INTO want FROM st_check;
  IF got <> want THEN
    RAISE EXCEPTION '% of % check(s) match no state: the verifier and the ingest derived '
                    'different frames', want - got, want;
  END IF; END $$;
WITH ins AS (
  INSERT INTO lean_check (state_id, {names}) SELECT state_id, {names} FROM st_resolved
  ON CONFLICT (state_id, render_mode, verifier_sha) DO NOTHING RETURNING 1)
SELECT count(*) FROM ins;
""", encoding="utf-8")
    inserted = int(run_script(port, dbname, script).strip().splitlines()[-1])
    out = {"checks": n, "inserted": inserted, "already_present": n - inserted}
    if skipped:
        out["skipped_non_check_rows"] = skipped
    return out


# ── branches ─────────────────────────────────────────────────────────────────────────────────────

BRANCH_ROW_KEYS = ("parent_state_id", "parent_step", "seed", "ids", "resolved_at", "steps_taken",
                   "base_names")


def ingest_branches(rows: Iterable[dict[str, Any]], *, vocab_size: int, tokenizer: Any,
                    port: int, dbname: str, workdir: Path) -> dict[str, Any]:
    """`resolved_at` in a branch row is ABSOLUTE — inherited positions keep the parent
    trajectory's steps, new ones are offset by the parent's step — so `frames_of` over it yields
    the parent's frames first; only those after `parent_step` are the branch's own."""
    c = Counts()
    with (workdir / "branch.tsv").open("w", encoding="utf-8") as fb, \
            (workdir / "bstate.tsv").open("w", encoding="utf-8") as fs:
        for row in rows:
            missing = [k for k in BRANCH_ROW_KEYS if k not in row]
            if missing:
                raise IngestRefused(f"a branch row carries no {missing}")
            key = (int(row["parent_state_id"]), int(row["seed"]))
            fb.write(tsv_line((*key, int(row["parent_step"]), pack_i32(row["ids"]),
                               pack_i16(row["resolved_at"]), int(row["steps_taken"]))))
            c.trajectories += 1
            for fr in frames_of(row["ids"], row["resolved_at"], _live(row)):
                if fr.step <= int(row["parent_step"]):
                    continue
                cols = _state_cols(fr, row, vocab_size=vocab_size, tokenizer=tokenizer, counts=c)
                if cols is not None:
                    fs.write(tsv_line((*key, *cols)))
                    c.states += 1
    script = workdir / "branches.sql"
    script.write_text(f"""
CREATE TEMP TABLE st_branch (parent_state_id bigint, seed bigint, parent_step integer, y bytea,
  resolved_at bytea, steps_taken integer);
\\copy st_branch FROM '{workdir / "branch.tsv"}'
DO $$ DECLARE bad bigint; BEGIN
  SELECT count(*) INTO bad FROM st_branch b LEFT JOIN denoise_state ps
    ON ps.state_id = b.parent_state_id AND ps.step = b.parent_step WHERE ps.state_id IS NULL;
  IF bad > 0 THEN
    RAISE EXCEPTION '% branch(es) name a parent state that does not exist at that step', bad;
  END IF;
  SELECT count(*) INTO bad FROM st_branch b JOIN denoise_traj t
    ON t.parent_state_id = b.parent_state_id AND t.seed = b.seed;
  IF bad > 0 THEN
    RAISE EXCEPTION '% branch(es) are already loaded: (parent_state_id, seed) names one '
                    'trajectory', bad;
  END IF; END $$;
INSERT INTO denoise_traj (example_id, parent_state_id, branch_round, depth, seed, y, resolved_at,
                          steps_taken)
SELECT pt.example_id, b.parent_state_id, pt.branch_round + 1, pt.depth + 1, b.seed, b.y,
       b.resolved_at, b.steps_taken
FROM st_branch b JOIN denoise_state ps ON ps.state_id = b.parent_state_id
JOIN denoise_traj pt ON pt.traj_id = ps.traj_id;
CREATE TEMP TABLE st_bstate (parent_state_id bigint, seed bigint, step integer,
  n_masked integer, n_resolved_live integer, n_holes integer, first_hole_char integer,
  prefix_end integer, trailing_hole boolean, frame_sha bytea);
\\copy st_bstate FROM '{workdir / "bstate.tsv"}'
INSERT INTO denoise_state (traj_id, step, {", ".join(_STATE_DERIVED)})
SELECT t.traj_id, s.step, {", ".join("s." + c for c in _STATE_DERIVED)}
FROM st_bstate s JOIN denoise_traj t ON t.parent_state_id = s.parent_state_id AND t.seed = s.seed;
SELECT (SELECT count(*) FROM st_branch) || '|' || (SELECT count(*) FROM st_bstate);
""", encoding="utf-8")
    n_traj, n_state = map(int, run_script(port, dbname, script).strip().splitlines()[-1].split("|"))
    return {"branches": n_traj, "states": n_state, "frames_refused": c.refused}
