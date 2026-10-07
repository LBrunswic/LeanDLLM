"""M10 — the denoising-state database. Postgres, beside the shard and never in front of it.

WHY A SERVER DATABASE AT ALL, WHEN `requirements.txt` ARGUES AGAINST ONE
────────────────────────────────────────────────────────────────────────
It argues against one for the CORPUS, and that reasoning stands: corpus_v5b's `atlas.sqlite` has no
reader module anywhere in the tree, the training path reads ragged `uint16` memmaps, and 698,736
rows is nothing for stdlib sqlite3. Nothing here changes that.

What this serves is a different workload: many concurrent writers (a sampler on one host, an
eight-worker Lean pool on another), a growing append-only table with JSON payloads, and recursive
queries over a parent-pointer tree. That is the workload sqlite is worst at and Postgres is built
for.

THE SHARD REMAINS THE AUTHORITY
───────────────────────────────
`corpus_row` is a MIRROR. `corpus_id` and `decls_sha256` are recorded on every run and the load
refuses a mismatch, so the database can always be rebuilt from bytes that are themselves content-
addressed. If this database and the shard disagree, the shard is right and this is the bug. No gate
reads anything here, and no other module imports it — the `scmd/pm/` contract, for the same reason.

TRAJECTORIES ARE STORED; FRAMES ARE DERIVED
────────────────────────────────────────────
`frame(s)[i] = y[i] if 0 < resolved_at[i] <= s else <mask>` is an identity that follows from the
absorbing process, so a trajectory's frames are a pure function of `(y, resolved_at)` and storing
them as tensors would be, in this project's own words, "32x the size for zero information".

A BRANCH is the thing that genuinely needs a row: when Lean prunes a doomed path and sampling
resumes from that frame with a fresh seed, the result is a new trajectory whose parent is a
specific state. `denoise_traj.parent_state_id` is that edge. `denoise_state` is materialised
anyway — `lean_check` has to point at something, and the alternative is a composite key nobody can
join on — but it is documented as DERIVED and a test re-derives it.

NOTHING HERE IMPORTS A DRIVER AT MODULE LEVEL. `scmd.db.schema` is pure text and arithmetic, so the
schema can be reviewed, diffed and tested on a machine with no Postgres and no `psycopg`.
"""

from scmd.db.schema import (
    COLUMN_DOCS, DOC_VERSION, TABLES, column_docs_rows, ddl, markdown, table_names,
)

__all__ = ["COLUMN_DOCS", "DOC_VERSION", "TABLES", "column_docs_rows", "ddl", "markdown",
           "table_names"]
