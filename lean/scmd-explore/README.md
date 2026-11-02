# scmd-explore — a web explorer for corpus v6b, the gen-1 view, sampling, draws and live Lean verification

A web explorer for node1, written as a **Lean program** (Lean v4.34.0, `Std.Http.Server`). It reads:

1. **The v6b corpus release** `/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da` (981,826 rows). For each row it
   shows the statement with linked spans, the served proof, the original source with the declaration's regions,
   premises, references, vocabulary, equations, axioms, sufficiency and exclusion. The v5e release-b5 is available
   as dataset `b5`.
2. **The gen-1 encode view** `/data/scmd/shards/corpus_v6_ml_view` (556,042 examples, `scmd-view/2`). Token streams
   are decoded in Lean by a port of `cst2k_v6` (`Explore/Tok/*`), and holes are filled from the view's `consts.jsonl`.
3. **Sampling.** Per-load assembly: BASE slots (gold, distractor or context), π, the K bucket, collated arrays, and
   the noise mask of the arm's own objective. This comes from the Python assembler (`helper/helper.py`).
4. **Recorded draws and verdicts.** 58 datasets are discovered under `/data/scmd/data/s43f_v1` (S43f, on v5e) and
   `/data/scmd/scratch/v6` (gold150/renamed50 controls and others). Each target shows its per-draw verdicts and its
   exact pass@k, computed with `Scmd.Score.passAtK?`.
5. **Live Lean feedback.** Edit a proof for a row and get back the verdict (`accepted`, `rejected`, `refused_text`,
   `refused_citation`, `unverified`, …) together with positioned errors, goals, references inside or outside BASE,
   tactics, axioms, timings, and parity against the Python verifier.

## The LeanPrince2 framing

The explorer is a **client** of the `scmd-lp` surface (`../scmd-lp`, a read-only dependency); it is not a second
verifier. Each live verify is an **Observation of the `Verify` External**:

- The request is built exactly as the verifier builds it (helper `request` op, i.e. `v5e_verify.build_request`).
- The External is the pinned oracle, `scmd-oracle serve`, one warm worker per module. Its answer line is
  byte-identical to batch `rowcheck` (150/150 on gold150).
- The answer is **classified by the surface's model**: `Scmd.Verify` `textGuardU`, `searchTacticU`,
  `classifyBased` and `citesOk`. `model.predicted`, `model.classified` and `model.blame` (via `Core.classify` and
  `Core.blame`) show where the observation falls with respect to the model.
- The **parity** column (`parity.python_verdict`, `parity.agree`) re-classifies the same oracle answer with
  Python's `classify` plus `citation_verdict`. This keeps the Lean transcription honest one request at a time.

`/api/status` also shows the surface's registers: open, evidenced, closed and refuted claims, the premises, and
the S50 headline tier. These come from `ScmdReal.Pipeline`'s snapshot (`/data/scmd/explorer/surface.json`).

## Running it

```sh
# build everything: the library (Explore.lean aggregates every module), the Smoke lib, both exes
cd /home/maxbrain/LeanDLLM-lp2/lean/scmd-explore
systemd-run --user --scope -p MemoryMax=16G nice -n 10 lake build Explore Smoke scmd-explore scmd-explore-index

# the persistent service (transient user unit; no linger change)
systemd-run --user --unit=scmd-explore --property=MemoryMax=24G --nice=5 \
  --property=StandardOutput=append:/data/scmd/explorer/logs/server-8790.log \
  --property=StandardError=append:/data/scmd/explorer/logs/server-8790.log \
  $PWD/.lake/build/bin/scmd-explore --host <HOST> --port 8790 --data /data/scmd/explorer --web $PWD/web
systemctl --user restart scmd-explore      # after a rebuild
systemctl --user stop scmd-explore         # (a transient unit is removed on stop; re-run systemd-run to start)
journalctl --user -u scmd-explore; tail -f /data/scmd/explorer/logs/server-8790.log
```

**Current state (2026-10-25): served on the LAN at `http://192.168.1.200:8790/`, no authentication — the
maintainer's decision, taken after the attack round's report** (the reviewer recommended authentication; the
maintainer chose "LAN, fully open"). The unit runs with `--host 0.0.0.0`, and two `ufw` rules, mirroring the
`imagegen` rules on 8090, admit only the LAN and ZeroTier subnets:

```sh
sudo ufw allow from 192.168.1.0/24 to any port 8790 proto tcp comment 'scmd-explore (LAN)'
sudo ufw allow from 10.224.72.0/24 to any port 8790 proto tcp comment 'scmd-explore (ZeroTier)'
```

To withdraw the exposure: restart the unit with `--host 127.0.0.1`, then
`sudo ufw delete allow from 192.168.1.0/24 to any port 8790 proto tcp` and the same for `10.224.72.0/24`.
Then use `ssh -L 8790:127.0.0.1:8790 node1` and open http://127.0.0.1:8790/.

Startup work runs in the background: the v6b view (~10 s), the in-memory name index (~3 s), the index page-cache
warm (~4.4 s), the v6 helper (~25 s until its first answer) and draw-dataset discovery. The server answers
immediately. Memory: about 8.2 GB for the unit (server plus helper). Oracle workers run in their own
`systemd-run --scope` units (each wrapping a `bwrap` jail — see Security), capped at 8 GB each
(`MemorySwapMax=0`, `CPUQuota=200%`, `TasksMax=64`), at most 4 warm (LRU) and at most 2 in flight. They
are not counted against the unit.

Server flags are listed in the header of `Explore/Main.lean`. Logs are in `/data/scmd/explorer/logs/`:
`access.log`, `server-8790.log`, `helper-<ds>.log` and `oracle-<ds>_<Module>.log`.

## Security — live verify elaborates UNTRUSTED Lean

`POST /api/verify` runs Lean on text submitted by any client. A Lean elaborator can do arbitrary IO
(`by_elab do …`), so a "proof" is hostile code. The defence is two layers; **the sandbox, not the token
guard, is the security boundary.**

**1. The bubblewrap jail (the boundary).** Every `scmd-oracle serve` worker runs inside
`bwrap --unshare-all` (new user / net / pid / ipc / uts / cgroup namespaces — so no network and no
other processes), with a cleared environment (`--clearenv`, then only the worker's own env), a tmpfs
`/tmp`, `/proc`, `/dev`, and **read-only binds of only what a worker needs**, computed by
`oracle/resolve.py`'s `sandbox` object and applied by `Explore.Oracle.Pool.bwrapArgv`: the oracle
binary, the Lean toolchain (`~/.elan/toolchains/leanprover--lean4---v4.34.0`, oleans + core sources),
the synthesized core-setup dir, the one workspace tree holding every package's oleans / `.setup.json` /
`.lean` sources (bound at both its real path and the symlinked `workspace` spelling the `.setup.json`
import paths use), and the resolver cwd. **Everything else is absent from the mount namespace** —
`$HOME`, `~/.ssh`, `/data`, the repo. Writes to unbound paths land on bwrap's ephemeral in-namespace
tmpfs root and are invisible to the host and discarded when the worker exits; every host bind is
read-only. The outer `systemd-run --user --scope` adds `MemoryMax=8G`, `MemorySwapMax=0`,
`CPUQuota=200%`, `TasksMax=64`. Verified: a submitted `by_elab` reading `~/.ssh/...` gets
`no such file or directory`, a write to `/home/maxbrain/...` never appears on the host, and there is no
network — while gold proofs still verify identically (150/150 kernel parity through this launcher; the
bwrap jail changes no oracle answer). `--die-with-parent` is deliberately NOT used: it arms
`PR_SET_PDEATHSIG`, delivered on the spawning THREAD's exit, and the pool spawns each worker from a
short-lived task thread — so it would kill the worker the instant it loaded. The pool owns lifecycle
explicitly (`killWorker` SIGKILLs the group; `Pool.shutdown` on exit) and the per-worker scope + cap
bound any orphan.

**2. The explorer-local text guard (a convenience, not the boundary).** `Explore.Oracle.explorerGuard`
refuses a candidate *before* Lean when it contains a metaprogramming entry point. It is stricter than
the committed `Scmd.Verify.textGuardU`, which splits identifiers on `.` only (Python's `_IDENT`) and so
lets `by_elab` — one token, distinct from `elab` — through. The explorer guard additionally refuses a
whole-token extras list (`by_elab`, `term_elab`, `run_meta`, …) and any token one of whose
`_`-separated components is a `forbiddenTokens` member (so `by_elab`/`…_elab` are caught). **This is
EXPLORER-LOCAL**: it does not change `Scmd.Verify`'s semantics or the committed S50 verifier in
`LeanDLLM-s50pkg`; it is a stricter explorer pre-check only. False positives (a lemma named
`foo_elab`) are acceptable because it is not the boundary — the sandbox is.

**3. Resource limits.** The 60 s per-request wall-clock limit kills a hung worker's process group and
respawns lazily, returning `unverified (timeout)`; a per-module **circuit breaker** refuses a module
for 5 min after 5 OOM/EOF/timeout respawns (`PoolConfig.maxOomRespawns`/`oomBreakerMs`), so a heavy
proof cannot churn the pool; a request body over 8 MB is a clean `413`; `pool_full` (every warm slot
busy) is now QUEUED up to `poolQueueMs` rather than refused.

**4. The HTTP server's own file reads.** The server is NOT sandboxed (only oracle workers are). The attack
round found one escape there: a `/static/` path traversal with percent-encoded slashes (`..%2f`) that read
any file the user could read. It is closed (`0f99d57`) by two independent layers: an allowlist per decoded
segment (`[A-Za-z0-9._-]`, no leading dot) and a `realPath` containment check against the web directory.
Every other attack in that round (SQL injection on search, dataset/target lookups, oversized bodies,
resolver argv, every proof-side escape) was contained.

Residual risk, accepted by the maintainer: anyone on the LAN or the ZeroTier network can browse the
corpus and submit proofs. Load is bounded by 2 in-flight verifications, 4 warm workers, the per-worker
caps and the circuit breaker. There is no per-client rate limit.

## Endpoints (all JSON; an error is `{"error": msg}` with a 4xx/5xx status)

| endpoint | what |
|---|---|
| `GET /api/status` | datasets, index readiness, oracle pool (workers, queue), helpers, draws, surface registers + headline |
| `GET /api/search?q=&limit=&kind=&in_view=&ds=` | exact, then prefix, then last-component prefix (SQLite), then in-memory substring |
| `GET /api/row/<row>?ds=v6b\|b5` | one release row: statement with spans, sig, proof, source with decl regions, premises, references, … (also warms the module's oracle worker) |
| `GET /api/const/<c>?ds=` | a constant: render, row, view universe entry with segments, split, exclusion, ambient |
| `GET /api/view/<i>`, `GET /api/view?row=` | a view example decoded in Lean: target/proof `{ids, text, tokens[{id,str,kind,hole}]}`, w, d1, spans, links |
| `GET /api/assemble?row=&seed=20261004&epoch=0&arm=pilot40m-v6` | the per-load assembly (from the helper) |
| `GET /api/noise?row=&t=&seed=&arm=&canvas=` | the arm objective's noise mask |
| `GET /api/draws/datasets` | discovered draw/verdict datasets |
| `GET /api/draws/targets?dataset=&q=&offset=&limit=&sort=` | targets with `n`, `accepted`, `pass_at{1,32,128}` |
| `GET /api/draws?dataset=&target=&limit=` | the draws joined with their verdicts, plus pass@k |
| `POST /api/verify {row, proof, mode:"syntax"\|"kernel", base:"eval"\|"none", arm?, ds?}` | live verification (add `?async=1` for 202 + `/api/verify/jobs/<id>`) |
| `GET /api/oracle/warm?module=`, `/api/helper/info`, `/api/helper/ping` | extras |
| `GET /`, `GET /static/*` | the SPA (`web/`, vanilla JS, no CDN) |

Offsets are code points throughout. Verify errors use a 1-based line and a 0-based column, relative to the
submitted proof text. A kernel-mode non-accepted answer carries no positions. The server then repeats the same
request in syntax mode on the same worker and takes the positions and goals from that answer; the verdict
stays the kernel's, and the response's `notes` record the re-check.

## Data (all under `/data/scmd/explorer/`, never in the repo)

| path | what | built by |
|---|---|---|
| `v6b.sqlite` (21.5 GB) | index of the v6b release + the v6 view (`scmd-explore-index/2`) | `scmd-explore-index <release> v6b.sqlite --view /data/scmd/shards/corpus_v6_ml_view` (18.6 min) + `scmd-explore-index decls` |
| `b5.sqlite` (3.1 GB) | index of v5e release-b5 + the v5e view | same, `--view /data/scmd/shards/corpus_v5e_ml_view` |
| `oracle/` | `oracle_env.json` resolution, the 1,136 core setups, parity evidence | `oracle/build_env.py` |
| `helper/` | the helper's cached release index | `helper/helper.py` on its first start |
| `surface.json` | the `ScmdReal.Pipeline` snapshot | `lake env lean --run Explore/Helper/Snapshot.lean > surface.json` |
| `decode-evidence/` | the Lean-vs-Python decode evidence | `tools/py_decode_dump.py` + `Smoke/Decode.lean` |
| `dev/` | test-instance scripts, e2e results, browser screenshots | — |

## Components

| path | what |
|---|---|
| `Explore/Db.lean`, `Explore/Index/*` | SQLite index: schema, streaming builder, read API (exe `scmd-explore-index`) |
| `Explore/Tok/*`, `Explore/View/*` | cst2k_v6 decoder (`Smoke/Decode.lean`: 0 mismatches against Python over 2,002 v6 + 1,002 v5e examples) and the view reader |
| `Explore/Api/*`, `Explore/Server/Http.lean`, `Explore/Main.lean` | HTTP routes, release/row/const JSON, search, verify (exe `scmd-explore`) |
| `Explore/Oracle/*` | oracle worker pool (`scmd-oracle serve`, resolved by `oracle/resolve.py`), the reference reading, the Lean verdict |
| `Explore/Helper/*` | the Python helper client, and the surface snapshot |
| `Explore/Draws/Datasets.lean` | draw/verdict discovery, join (target, proof_sha[, base]), pass@k |
| `helper/helper.py` | Python reference: assemble, noise, request, citation, verify (see `helper/README.md`) |
| `oracle/` | `resolve.py` and `build_env.py`. The `serve` binary lives on scmd-bench branch `explore/oracle-serve` (`~/scmd-bench-explore`, commit `af6c034`) |
| `web/` | the SPA. `web/mock/` holds fixtures; `web/mock/_gen/smoke.mjs` is the headless-Chrome page check (mock or live) |
| `tools/e2e_smoke.py` | end-to-end check of every endpoint on real data (stdlib Python) |

## Checks

```sh
python3 -I tools/e2e_smoke.py http://127.0.0.1:8790 --out /data/scmd/explorer/dev/e2e.json   # 31 checks
node web/mock/_gen/smoke.mjs http://127.0.0.1:8790/ /data/scmd/explorer/dev/shots            # 21 pages, live
```

Results on node1, 2026-10-24, against 127.0.0.1:8790: **31/31** e2e checks and **21/21** pages, with no JS
exceptions. Latencies, warm unless stated:

| request | latency |
|---|---|
| row | 2–300 ms (cold disk) |
| view | 1–5 ms |
| assemble | 45–75 ms |
| noise | 5 ms |
| draws | 30–110 ms |
| search | 1–50 ms warm; up to 650 ms cold before the index warm |
| first verify on a cold Mathlib module | 1.9 s (module load 1.7 s) |
| second edit on the same row | 54–91 ms (oracle request 40–60 ms) |
| refusal before Lean | 5–9 ms |

Parity with Python held on every live verify.

## Known limits

- **v5e (b5) live verification returns `unverified`.** The v4.33.1 oracle has no `serve` mode, and `resolve.py`
  covers v6 only. Every other v5e feature works: rows, views, draws, assembly.
- **The view's decoded proofs keep `_root_.` on pointer names.** Python's declaration-scope `bare` resolver is not
  ported. The text is valid Lean but differs from Python's in about 74% of pointer writes.
- **The gold-control discrepancy — investigated 2026-10-24, it is NOT an oracle pin/build difference.**
  `Array.mapFinIdx_induction` (row 27359) is recorded `rejected` in `gold150/verify-auto` but accepts
  live, by both Lean and Python. The oracle binary githash is IDENTICAL in both
  (`exe_githash 293d5d0c…` in `oracle_env.json` equals `gold150/verify-auto/…meta.json`'s
  `package_revs.lean4`); only the scmd-bench CHECKOUT differs (explorer `scmd-bench-explore @ af6c034`
  vs the gold-control's `scmd-bench-lead/v6-wpd @ ac702bad`), and the `scmd-oracle serve`/`rowcheck`
  elaborator code is the same. The real cause is the **proof TEXT**: the gold-control's recorded draw
  (`draws.jsonl` `draw 0`) for this row is a RENAMED variant whose renaming shadows a binder
  (`let rec go {… h₅} (… : ∀ x₁₁ h₅ h₈, …)`), which elaborates to `Function expected at h₁ …` and is
  correctly `rejected`; the live row shows the release's served proof, which is well-formed and
  accepts. So it is a text-dependent fact (a renamer corner case), not a verifier disagreement — the
  pins and the elaborator agree given the same text.
- **Unicode `\w`/`\d` classes in the Lean citation check are approximated** (`explorerClass`). The parity
  column is the check.
- **P2M/Definitions modules (about 60 GB) are refused up front** with `module_too_heavy`.
