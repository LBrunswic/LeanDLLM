/-!
# Explore.Index.Schema — the explorer index's tables

One SQLite file per release (`/data/scmd/explorer/<id>.sqlite`), built once by `scmd-explore-index` and
then opened read-only by the server. Lean core has no seek/pread/mmap, so every random access into the
release's multi-GB JSONL files goes through this index: the RAW JSON line is stored, keyed by its
ordinal (`row_lines.row`, `text_rows.row`), its constant (`const_lines.c`), or `(c, form)` (`renders`).
The scalars a query filters on or shows in a list live in COMPACT tables (`consts`, `rows`, `search`,
`view_*`) apart from the multi-GB line tables, so they stay in the page cache: `/data` is spinning
disk, where one uncached random page costs ~10–20 ms. The finished file is rewritten with
`VACUUM INTO`, so every table and index is contiguous on disk (the load interleaves them).

`search` is a compact side table (lower-cased user-facing name, lower-cased last component, kind, a
flags word); `tri`/`tri_count` index its byte trigrams for the substring stage.
`search.flags`: bit 0 = the constant has a release row; bit 1 = it is a view example; bit 2 = it is in
the view universe.

The `view_*` tables exist only when the index was built with `--view`.
-/

namespace Explore.Schema

/-- Bumped whenever a table or column changes; `Explore.Db.openDb` refuses a mismatch. -/
def version : String := "scmd-explore-index/2"

def flagRow : Nat := 1
def flagViewExample : Nat := 2
def flagViewUniverse : Nat := 4

def declsTable : String :=
  "CREATE TABLE IF NOT EXISTS decls (c INTEGER NOT NULL, module TEXT NOT NULL, s INTEGER, e INTEGER, \
     kind TEXT, line TEXT NOT NULL)"

def declsIndex : String := "CREATE INDEX IF NOT EXISTS decls_c ON decls (c)"

/-- Tables, created before the load (no secondary indexes yet). -/
def tables : List String := [
  "CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)",
  "CREATE TABLE manifest_files (path TEXT PRIMARY KEY, sha256 TEXT NOT NULL)",
  -- release
  "CREATE TABLE consts (c INTEGER PRIMARY KEY, name TEXT NOT NULL, user_name TEXT, kind TEXT, \
     module TEXT, package TEXT, role TEXT, zone TEXT)",
  "CREATE TABLE const_lines (c INTEGER PRIMARY KEY, line TEXT NOT NULL)",
  "CREATE TABLE search (c INTEGER PRIMARY KEY, lname TEXT NOT NULL, llast TEXT NOT NULL, \
     kind TEXT, flags INTEGER NOT NULL DEFAULT 0)",
  "CREATE TABLE rows (row INTEGER PRIMARY KEY, c INTEGER NOT NULL, name TEXT NOT NULL, \
     module TEXT NOT NULL)",
  "CREATE TABLE row_lines (row INTEGER PRIMARY KEY, line TEXT NOT NULL)",
  -- byte trigrams of `search.lname` (`t = b0·2¹⁶ + b1·2⁸ + b2`): the substring stage of a search drives
  -- the query's rarest trigram's posting list instead of scanning every name
  "CREATE TABLE tri_raw (t INTEGER NOT NULL, c INTEGER NOT NULL)",
  "CREATE TABLE tri (t INTEGER NOT NULL, c INTEGER NOT NULL, PRIMARY KEY (t, c)) WITHOUT ROWID",
  "CREATE TABLE tri_count (t INTEGER PRIMARY KEY, n INTEGER NOT NULL)",
  "CREATE TABLE text_rows (row INTEGER PRIMARY KEY, c INTEGER, status TEXT, chk TEXT, line TEXT NOT NULL)",
  -- `k = 2 c + [form = sig]` (`Explore.Index.renderKey`): the release's two forms make the key an integer
  "CREATE TABLE renders (k INTEGER PRIMARY KEY, c INTEGER NOT NULL, form TEXT NOT NULL, status TEXT, \
     line TEXT NOT NULL)",
  "CREATE TABLE sufficiency (target TEXT PRIMARY KEY, ok INTEGER, line TEXT NOT NULL)",
  "CREATE TABLE exclusions (c INTEGER PRIMARY KEY, reason TEXT, line TEXT NOT NULL)",
  "CREATE TABLE ambient (c INTEGER PRIMARY KEY, name TEXT, kind TEXT, module TEXT, package TEXT)",
  "CREATE TABLE modules (name TEXT PRIMARY KEY, src_path TEXT, modules_jsonl_path TEXT)",
  -- the `t = decl` records of `text/modules/<M>.jsonl`, one row per constant the declaration defines
  -- (`s`, `e` and the record's `regions` are CODE-POINT offsets into `text/src/<M>.lean`)
  declsTable,
  -- view
  "CREATE TABLE view_rows (i INTEGER PRIMARY KEY, row INTEGER NOT NULL, c INTEGER NOT NULL, \
     family INTEGER NOT NULL, module TEXT)",
  "CREATE TABLE view_universe (pos INTEGER PRIMARY KEY, c INTEGER NOT NULL, role INTEGER, \
     family INTEGER, ncomp INTEGER)",
  "CREATE TABLE view_consts (c INTEGER PRIMARY KEY, name TEXT, kind TEXT, module TEXT, package TEXT, \
     role INTEGER, uid TEXT)",
  "CREATE TABLE view_splits (c INTEGER PRIMARY KEY, assignment TEXT NOT NULL)"
]

/-- Secondary indexes. Created BEFORE the load: each is over ≤ 2.2 M short keys and stays in the page
cache, whereas creating it afterwards would re-read the multi-GB table it indexes. -/
def indexes : List String := [
  "CREATE INDEX rows_c ON rows (c)",
  "CREATE INDEX rows_name ON rows (name)",
  "CREATE INDEX rows_module ON rows (module)",
  "CREATE INDEX text_rows_c ON text_rows (c)",
  "CREATE INDEX consts_name ON consts (name)",
  "CREATE INDEX search_lname ON search (lname)",
  "CREATE INDEX search_llast ON search (llast)",
  "CREATE INDEX view_rows_row ON view_rows (row)",
  "CREATE INDEX view_rows_c ON view_rows (c)",
  "CREATE INDEX view_universe_c ON view_universe (c)",
  declsIndex
]

end Explore.Schema
