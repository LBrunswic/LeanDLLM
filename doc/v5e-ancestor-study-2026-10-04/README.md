# Evidence for `doc/v5e-ancestor-study-2026-10-04.md`

Each directory holds the script and its full output (`.json`, `.txt`, or a script's `.stdout.json`).
E1–E3b also have their timing (`.time`, from `/usr/bin/time -v`). Large outputs are gzipped (`zcat`
them). `SHA256SUMS` covers every file here.

| dir | what | ran on | inputs |
|---|---|---|---|
| `e1/` | E1, the relational cone (`e1_relational_cone.py`) | node1, 6 GB cap | the v5d-mathlibonly release (`258bae4d…`, premise rule v2) |
| `e2/` | E2, identity by colour refinement (`e2_identity_wl.py`) | node1, 6 GB cap | the same |
| `e3/` | E3, cutoff policies (`e3_cutoff_policies.py`); E3b, the symmetric budgets and distractor draws (`e3b_tell_free.py`) | node1, 6 GB cap | the same; LeanDLLM's view code (the VIEW-19 caveat is in the report) |
| `e4/` | E4, the opaque check (see below) | ws-rtx5080-third, 12 threads | the v5e-mathlibonly 4A database (stage `database-7a37d07553fbddda`, database_id `b0e240dc…`) |
| `eqns/` | `scmd-probe eqns` over the 31,096 definitions the v5e-ml rows reference (see below) | ws-rtx5080-third, 12 threads | the v5d-ml FLT workspace at v4.33.1, the workspace the v5e-ml database was built from |

What `e4/` holds:
- the pre-registered selection: `select_e4.py`, `select.jsonl` and `select_e4.stdout.json`;
- the run: `spec.toml`, and the output of `scmdb opaque` (`e4.jsonl.gz`, `e4.summary.json`, `e4.log`);
- `e4.probe_head`, the scmd-bench commit of the probe;
- the tables: `analyze_e4.py`, `e4_analysis.json`, `analyze_e4.stdout.json`;
- `candidates_vs_eqns.py` and its `.stdout.json`;
- `discarded/`, the three discarded runs (the report says why).

What `eqns/` holds:
- the input: `defs.ndjson.gz` and `imports.txt`;
- the output, `eqns.out.gz`, and the run log, `eqns.log`;
- `probe_commit.txt`, the scmd-bench commit of the probe;
- `summarise_eqns.py` and its `.stdout.json`.

All of these are scratch instruments. Nothing here is imported by the package, and no stage of the
database reads them.

Two notes on provenance:
- **`e4/spec.toml`'s header comment is stale.** It says "The paths below are node1's", but its paths
  (`/home/jiaming/...`) are ws-rtx5080-third's, where E4 ran. The file is archived exactly as it ran.
- **`eqns/probe_commit.txt` was written by hand after the run**, not captured at run time. The commit
  is pinned by what the run used. The `eqns` subcommand first exists at scmd-bench `f9ec1bd`. The
  remote probe was rebuilt at `f9ec1bd` just before the run (13:15Z) and next at `6a53094`, after
  the run had finished (13:16Z). E4's run 2, which was still running then, kept its own
  `d493f6db` process; it does not have the subcommand.
