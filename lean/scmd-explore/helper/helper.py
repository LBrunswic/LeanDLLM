#!/usr/bin/env python3
"""scmd-explore's Python helper: a PERSISTENT JSON-lines process the Lean server spawns once.

Protocol. One request per stdin line (a JSON object with `"op"`), one response per stdout line,
flushed. Logs go to stderr only; nothing unsolicited is written to stdout. A request may carry
`"id"` (any JSON value); every response echoes it, so the slow `verify` op — the only op served from
a worker thread — may answer out of order without ambiguity. Every failure is `{"error": msg}` (plus
`"id"` and `"op"`), never a crash: a malformed line, an unknown op and an op that raised all answer.

What it loads, once (see README.md for the measured costs):
- the dataset's `V5eSource` for the default arm, exactly as `scmd.eval.v5e_cli._source` builds it
  (`Namespace(host="", config=..., set=[], ablation="")`) — the shard (`Shard2`, sha256-verified),
  the arm's core, the `V5eAssembler` at the view's own spec and the model tier's H / k_max;
- the release layer (`Scmdb5Layer`) of the VIEW's release (v6: v6a-59a84fd0825ec6e1, whose row
  ordinals and const ids are the v6b release's too), the release's ambient list, `core_list(src)`;
- the oracle pins (`v5e_verify.check_pins`) and, from the pinned scmd-bench checkout, the oracle
  binary, its workspace, the spec's caps and elab weights (`scmdb.lean`, `scmdb.stages.elab`).
- a release index cached under `--cache-dir/<database_id[:16]>/` (built once, ~25 s on v6): the
  byte offset, const id and `ok` flag of every `text/rows.jsonl` line, and blake2b-64 hashes of every
  constant's printed name — so the decoder's bare-name resolver (`v5e_draw.bare_resolvers`'
  `_root_.` rule, which otherwise loads every text row: ~20 GB / ~2 min) is built per example from
  one seek, and a release row resolves to its constant without reading rows.jsonl.

Ops: ping, info, locate, assemble, noise, citation, request, verify. Each is documented at its
`op_*` method and in README.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import socket
import sys
import threading
import time
import traceback
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

S50 = Path(os.environ.get("SCMD_REPO", "/home/maxbrain/LeanDLLM-s50pkg"))
if str(S50) not in sys.path:
    sys.path.insert(0, str(S50))

LOAD_SEED = 20261004
LOAD_EPOCH = 0

#: Each dataset: its arms (name -> config, relative to the repo), the VIEW's release, the oracle pins
#: (the checkout and spec its committed verdicts were made under) and the memory maxima. v6's caps
#: are the gold-control runs' (`/data/scmd/scratch/v6/verify/gold150/verify-auto/run.log`: --cap-gb 6
#: --heavy-cap-gb 12 --slice-cap-gb 16 --reserve-gb 8); v5e's are `bound_rowcheck`'s defaults, the
#: [S43f] verifier's.
DATASETS: dict[str, dict[str, Any]] = {
    "v6": {
        "label": "corpus v6a gen-1 encode view (cst2k_v6) on release v6a-59a84fd0825ec6e1",
        "default_arm": "pilot40m-v6",
        "arms": {"pilot40m-v6": "configs/pilot40m-v6.toml"},
        "arm_glob": "pilot40m-v6*.toml",
        "release": "/data/scmd-bench/releases/v6a-59a84fd0825ec6e1",
        "release_text_twin": "/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da",
        "scmd_bench": "/home/maxbrain/scmd-bench-lead/v6-wpd",
        "spec": "/home/maxbrain/scmd-bench-lead/v6-wpd/corpora/v6a.toml",
        "caps": (6, 12, 16), "reserve_gb": 8,
    },
    "v5e": {
        "label": "corpus v5e ML view ([S43f]) on release-b5",
        "default_arm": "none",
        "arms": {"none": "configs/pilot40m-v5e-none.toml",
                 "lean_core": "configs/pilot40m-v5e-leancore.toml",
                 "top100": "configs/pilot40m-v5e-top100.toml"},
        "arm_glob": "pilot40m-v5e*.toml",
        "release": "/data/scmd/scratch/v5e/ml/release-b5",
        "release_text_twin": None,
        "scmd_bench": "/home/maxbrain/scmd-bench-probe",
        "spec": "/home/maxbrain/scmd-bench-probe/corpora/v5e-mathlibonly.toml",
        "caps": (8, 16, 24), "reserve_gb": 12,
    },
}

#: The slice the helper's own Python-reference verifications (`verify` op) join: not the [S43f]
#: verifier's, so a live campaign's CPU accounting never counts the explorer.
EXPLORE_SLICE = "scmdexplore.slice"


def log(msg: str) -> None:
    print(f"[helper {time.strftime('%H:%M:%S')}] {msg}", file=sys.stderr, flush=True)


def _jsonable(o: Any) -> Any:
    try:
        import numpy as np
        if isinstance(o, np.integer):
            return int(o)
        if isinstance(o, np.floating):
            return float(o)
        if isinstance(o, np.bool_):
            return bool(o)
        if isinstance(o, np.ndarray):
            return o.tolist()
    except ImportError:
        pass
    if isinstance(o, (set, frozenset, tuple)):
        return list(o)
    if isinstance(o, Path):
        return str(o)
    if hasattr(o, "tolist"):
        return o.tolist()
    raise TypeError(f"not JSON serialisable: {type(o).__name__}")


def dumps(o: Any) -> str:
    return json.dumps(o, ensure_ascii=False, default=_jsonable, separators=(",", ":"))


class OpError(ValueError):
    """A request the helper refuses (bad argument, row not in the view, ...): answered as `error`."""


def ms(t0: float) -> float:
    return round((time.perf_counter() - t0) * 1000.0, 2)


# ══ the helper ═══════════════════════════════════════════════════════════════════════════════════
class Helper:
    def __init__(self, args: argparse.Namespace) -> None:
        import numpy as np  # noqa: F401  (fail early on a broken interpreter)

        self.args = args
        self.t_start = time.time()
        if args.dataset not in DATASETS:
            raise SystemExit(f"--dataset {args.dataset}: one of {sorted(DATASETS)}")
        self.ds_name = args.dataset
        self.ds = dict(DATASETS[args.dataset])
        for k in ("release", "scmd_bench", "spec"):
            if getattr(args, k, None):
                self.ds[k] = getattr(args, k)
        self.release = Path(self.ds["release"])
        self.timings: dict[str, float] = {}
        self._srcs: OrderedDict[str, Any] = OrderedDict()
        self._specs: dict[str, Any] = {}
        self._asm_cache: OrderedDict[tuple, dict] = OrderedDict()
        self._lock = threading.RLock()           # the assembler is not thread-safe (`_fill_reads`)
        self._out_lock = threading.Lock()
        self._pool = ThreadPoolExecutor(max_workers=max(1, int(args.verify_threads)))
        self._pending = 0

        from scmd.eval import v5e_draw as D
        from scmd.eval.v5e_cli import _layer, release_ambient
        from scmd.lean import v5e_dense as VD
        from scmd.lean import v5e_verify as VV
        self.D, self.VV, self.VD = D, VV, VD

        t0 = time.perf_counter()
        self.src = self.source(self.ds["default_arm"])
        self.timings["source_ms"] = ms(t0)
        self.shard = self.src.shard
        self.view_dir = str(self.shard.dir.resolve())
        self.view_id = self.shard.manifest["view"]["view_id"]
        self.database_id = str(self.shard.manifest["view"]["database_id"])
        t0 = time.perf_counter()
        self.pins = VV.check_pins(self.ds["scmd_bench"], self.ds["spec"], self.release,
                                  expect_database_id=self.database_id)
        self.timings["pins_ms"] = ms(t0)
        t0 = time.perf_counter()
        self.layer = _layer(str(self.release), self.database_id)
        self.ambient = release_ambient(self.release)
        self.timings["layer_ms"] = ms(t0)
        # the view's own tokenizer, by the eval path's resolver (the manifest's absolute artifact
        # path, else this repo's card when its re-derived tokenizer_id is the view's)
        self.tok, self.tok_where = D.view_tokenizer(self.shard)
        self.consts = self.shard.consts
        self.dense = VD.resolve_mode(None, self.release)
        cap, heavy, slc = (int(args.cap_gb or self.ds["caps"][0]), int(args.heavy_cap_gb or self.ds["caps"][1]),
                           int(args.slice_cap_gb or self.ds["caps"][2]))
        self.memory = VV.MemoryPolicy(cap_gb=cap, heavy_cap_gb=heavy, slice_cap_gb=slc)
        self.reserve_gb = int(args.reserve_gb or self.ds["reserve_gb"])
        t0 = time.perf_counter()
        self._init_oracle()
        self.timings["oracle_ms"] = ms(t0)
        t0 = time.perf_counter()
        self.layer.parts(int(self.shard.const[0]))     # constants.jsonl as columns (the ~20 s part)
        self.timings["constants_ms"] = ms(t0)
        t0 = time.perf_counter()
        self._open_index()
        self.timings["index_ms"] = ms(t0)
        log(f"ready: dataset {self.ds_name}, view {self.view_dir} ({len(self.shard)} examples), release "
            f"{self.release}, timings {self.timings}")

    # ── sources (one per arm, LRU) ───────────────────────────────────────────────────────────────
    def arm_config(self, arm: str) -> Path:
        rel = self.ds["arms"].get(arm)
        if rel is None:
            name = arm[:-5] if arm.endswith(".toml") else arm
            cand = S50 / "configs" / f"{name}.toml"
            pat = self.ds["arm_glob"]
            if not cand.is_file() or not cand.match(pat):
                raise OpError(f"arm {arm!r}: one of {sorted(self.ds['arms'])} or a configs/{pat} basename")
            return cand
        return S50 / rel

    def source(self, arm: str | None) -> Any:
        """The `V5eSource` of `arm` (default: the dataset's), built as `v5e_cli._source` builds it.
        At most `--max-arms` are kept; the default arm is never evicted."""
        from scmd.eval.v5e_cli import _source

        arm = arm or self.ds["default_arm"]
        with self._lock:
            if arm in self._srcs:
                self._srcs.move_to_end(arm)
                return self._srcs[arm]
            cfgp = self.arm_config(arm)
            t0 = time.perf_counter()
            _cfg, spec, src = _source(argparse.Namespace(host="", config=str(cfgp), set=[], ablation=""))
            if getattr(src, "is_dv", False) or not hasattr(src, "asm"):
                raise OpError(f"arm {arm!r} ({cfgp.name}) is not a slot-BASE (V5eSource) arm")
            if self._srcs:
                first = next(iter(self._srcs.values()))
                if src.shard.manifest["view"]["view_id"] != first.shard.manifest["view"]["view_id"]:
                    raise OpError(f"arm {arm!r} reads view {src.shard.manifest['view']['view_id'][:16]}, "
                                  "not this helper's view")
            log(f"source {arm} ({cfgp.name}) loaded in {ms(t0)} ms")
            self._srcs[arm] = src
            self._specs[arm] = spec
            default = self.ds["default_arm"]
            while len(self._srcs) > max(1, int(self.args.max_arms)):
                victim = next(a for a in self._srcs if a != default)
                del self._srcs[victim]
                self._specs.pop(victim, None)
                for k in [k for k in self._asm_cache if k[0] == victim]:
                    del self._asm_cache[k]
            return src

    # ── the oracle: binary, workspace, spec caps, elab weights ───────────────────────────────────
    def _init_oracle(self) -> None:
        sb = str(Path(self.ds["scmd_bench"]).resolve())
        if sb not in sys.path:
            sys.path.insert(0, sb)
        from scmdb import lean as L
        from scmdb import spec as specmod
        from scmdb.stages import elab as E
        self.L, self.E = L, E
        self.sp = specmod.load(self.ds["spec"])
        self.ws = L.Workspace.open(self.sp.workspace, self.sp["source"]["expect_toolchain"])
        self.oracle_dir = Path(sb) / "lean" / "scmd-oracle"
        self.oracle_exe = self.oracle_dir / ".lake" / "build" / "bin" / "scmd-oracle"
        if not self.oracle_exe.is_file():
            raise SystemExit(f"{self.oracle_exe}: the oracle is not built (scmdb rowcheck builds it)")
        tc_oracle = L.read_toolchain(self.oracle_dir)
        self.oracle_githash = L.run([self.oracle_exe, "githash"]).stdout.strip()
        self.lean_githash = L.lean_githash(self.ws.toolchain)
        self.oracle_ok = tc_oracle == self.ws.toolchain and self.oracle_githash == self.lean_githash
        if not self.oracle_ok:
            log(f"WARNING: oracle {self.oracle_exe} ({tc_oracle}, {self.oracle_githash}) does not match the "
                f"workspace toolchain {self.ws.toolchain} ({self.lean_githash})")
        self.base_env = L.elab_env(self.ws.toolchain)
        rs = self.sp["run"]
        self.run_cfg = {k: rs[k] for k in rs}
        self.weights = E.load_weights(rs.get("elab_weights", ""))
        self._ci: dict[str, dict] = {}
        self._mfiles: dict[str, dict] = {}

    def module_worker(self, module: str) -> dict[str, Any]:
        """How scmd-bench's `rowcheck` runs ONE module's worker (`scmdb/rowcheck.py` `check.one`):
        its files, its hermetic environment (`lean.elab_env` + `lean.module_env`: `CI` exactly as its
        build had it), its cap (light / heavy by `[run].elab_heavy_s` against its elab weight, bounded
        by this helper's memory policy for the module's family), its timeout (`3 w + 600` s) and its
        argv — with `{requests}` / `{out}` placeholders for the two files the caller writes / reads."""
        L, VV = self.L, self.VV
        if module not in self._mfiles:
            files = dict(self.ws.module_files(module))
            if hasattr(L, "ci_decisions") and "package" in files:
                pkg = files["package"]
                if pkg not in self._ci:
                    self._ci[pkg] = L.ci_decisions(self.ws, self.sp["source"]["local_rebuilds"], packages=[pkg])
                L.check_ci(module, files, self._ci[pkg])
            else:
                # an scmd-bench before the per-module CI rule (the v5e probe checkout, 9491050):
                # its rowcheck runs every worker under `elab_env` exactly, with no CI decision
                files.setdefault("package", None)
                files.setdefault("built_under_ci", None)
            self._mfiles[module] = files
        files = self._mfiles[module]
        fam = VV.family_of_module(module)
        cap, heavy_cap, slice_cap = self.memory.caps_for(fam)
        w = self.weights.get(module)
        heavy = (w or 0.0) >= float(self.run_cfg["elab_heavy_s"])
        mcap = heavy_cap if heavy else cap
        timeout = 3 * w + 600 if w is not None else float(self.run_cfg.get("elab_timeout_s", 7200))
        env = L.module_env(self.base_env, files) if hasattr(L, "module_env") else dict(self.base_env)
        bare = [str(self.oracle_exe), "rowcheck", str(files["setup"]), str(files["src"]), "{requests}", "{out}"]
        scoped = ["systemd-run", "--user", "--scope", "--quiet", "-p", f"MemoryMax={mcap}G",
                  "-p", "MemorySwapMax=0", f"--slice={EXPLORE_SLICE}", *bare]
        here = dict(os.environ)
        return {
            "module": module, "family": fam, "package": files["package"],
            "setup": str(files["setup"]), "src": str(files["src"]),
            "built_under_ci": files["built_under_ci"],
            "exe": str(self.oracle_exe), "oracle_githash": self.oracle_githash, "oracle_ok": self.oracle_ok,
            "argv": bare, "argv_scoped": scoped, "cwd": str(self.ws.root),
            "env": env,
            "env_unset": sorted(k for k in here if k not in env),
            "env_set": {k: v for k, v in env.items() if here.get(k) != v},
            "cap_gb": mcap, "heavy": heavy, "weight_s": w, "timeout_s": timeout,
            "slice": EXPLORE_SLICE, "slice_cap_gb": slice_cap,
            "too_heavy": self.memory.too_heavy(module),
            "output": ("line 1: {module, n_errors, aligned, elab_ms, check_ms}; then one line per request "
                       "{id, const, status, detail, src, stmt_off, proof_off, refs, tactics, request_ms, ...}; "
                       "rowcheck merges each as {**line, id, module, module_errors: n_errors}"),
        }

    # ── the release index (cached on disk) and the bare-name resolver ───────────────────────────
    def _index_dir(self) -> Path:
        return Path(self.args.cache_dir) / self.database_id[:16]

    def _open_index(self) -> None:
        """Four arrays per release, built once by one pass and cached under
        `--cache-dir/<database_id[:16]>/` (so a restart maps them in milliseconds):
        `text_rows.off` (int64, n+1: byte offset of each `text/rows.jsonl` line), `row_const.i64`
        (row -> const, the line's `"c"`), `row_ok.u8` (`status == "ok"`), and `display_hash.u64`
        (sorted, unique: blake2b-64 of every constant's printed name, `Scmdb5Layer.name`) — the
        membership test `bare_resolvers` makes with `layer.by_display()`, without a 2.2M-entry dict."""
        import numpy as np
        d = self._index_dir()
        need = [f for f in ("text_rows.off", "row_const.i64", "row_ok.u8", "display_hash.u64")
                if not (d / f).is_file()]
        if need:
            log(f"building the release index {d} ({need}) — one time")
            self._build_index(d)
        self.text_off = np.fromfile(d / "text_rows.off", dtype=np.int64)
        self.row_const = np.fromfile(d / "row_const.i64", dtype=np.int64)
        self.row_ok = np.fromfile(d / "row_ok.u8", dtype=np.uint8)
        self.display_hash = np.fromfile(d / "display_hash.u64", dtype=np.uint64)
        self._text_fh = open(self.release / "text" / "rows.jsonl", "rb")
        self._ns_cache: OrderedDict[int, Any] = OrderedDict()

    def _build_index(self, d: Path) -> None:
        import numpy as np
        from array import array
        d.mkdir(parents=True, exist_ok=True)
        t0 = time.perf_counter()
        src = self.release / "text" / "rows.jsonl"
        pc, ps = re.compile(rb'"c":(\d+)'), re.compile(rb'"status":"([a-z_]+)"')
        off, cs, ok = array("q", [0]), array("q"), bytearray()
        pos = 0
        with open(src, "rb") as fh:
            for line in fh:
                pos += len(line)
                off.append(pos)
                m = pc.search(line, 0, 400) or pc.search(line)
                cs.append(int(m.group(1)) if m else -1)
                st = ps.search(line)
                ok.append(1 if st and st.group(1) == b"ok" else 0)
        log(f"  text rows: {len(cs)} lines in {ms(t0)} ms")
        t1 = time.perf_counter()
        n = self.layer.consts.n
        hs = np.empty(n, dtype=np.uint64)
        for c in range(n):
            hs[c] = int.from_bytes(hashlib.blake2b(self.layer.name(c).encode("utf-8"), digest_size=8).digest(),
                                   "little")
        hs = np.unique(hs)
        self.layer._display.clear()
        log(f"  display hashes: {n} constants, {len(hs)} distinct names in {ms(t1)} ms")
        for name, arr in (("text_rows.off", np.frombuffer(off, dtype=np.int64)),
                          ("row_const.i64", np.frombuffer(cs, dtype=np.int64)),
                          ("row_ok.u8", np.frombuffer(bytes(ok), dtype=np.uint8)), ("display_hash.u64", hs)):
            tmp = d / f".{name}.tmp{os.getpid()}"
            arr.tofile(tmp)
            tmp.replace(d / name)
        (d / "INDEX.json").write_text(json.dumps({
            "release": str(self.release), "database_id": self.database_id, "n_rows": len(cs),
            "n_constants": int(n), "n_display_names": int(len(hs)), "text_rows": str(src),
            "built": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "build_ms": ms(t0),
            "hash": "blake2b(digest_size=8) of Scmdb5Layer.name(c), little-endian uint64"}, indent=1) + "\n")

    def text_row(self, r: int) -> dict[str, Any]:
        """Release row `r`'s `text/rows.jsonl` line (one seek)."""
        if not 0 <= r < len(self.row_const):
            raise OpError(f"release row {r}: the release has {len(self.row_const)} rows")
        with self._lock:
            self._text_fh.seek(int(self.text_off[r]))
            line = self._text_fh.read(int(self.text_off[r + 1] - self.text_off[r]))
        return json.loads(line)

    def has_display(self, s: str) -> bool:
        import numpy as np
        h = np.uint64(int.from_bytes(hashlib.blake2b(s.encode("utf-8"), digest_size=8).digest(), "little"))
        j = int(np.searchsorted(self.display_hash, h))
        return j < len(self.display_hash) and self.display_hash[j] == h

    def bare_of(self, c: int, row: int):
        """`decode2.bare_resolver` for constant `c`'s declaration scope, as `v5e_draw.bare_resolvers`
        builds it (`oracle2.row_namespaces` over the constant's `ok` text row, names tested against
        every printed name) — from the row the example names rather than a table of every row (a
        constant with two text rows took the LAST in that table; the view serves one per constant).
        None for a row that is not `ok`."""
        from scmd.data.view.decode2 import bare_resolver
        from scmd.data.view.oracle2 import row_namespaces
        key = int(row)
        if key in self._ns_cache:
            self._ns_cache.move_to_end(key)
            ns = self._ns_cache[key]
        else:
            t = self.text_row(int(row))
            ns = None
            if t.get("status") == "ok" and int(t["c"]) == int(c):
                ns = row_namespaces(self.layer, t)
            self._ns_cache[key] = ns
            while len(self._ns_cache) > 4096:
                self._ns_cache.popitem(last=False)
        return None if ns is None else bare_resolver(self.has_display, ns)

    # ── addressing ───────────────────────────────────────────────────────────────────────────────
    def locate(self, req: Mapping[str, Any], *, need_view: bool = False) -> dict[str, Any]:
        """`{view, row, c}` for a request naming `view` (a view example index) or `row` (a release
        row; `c` may be given). `view` is None for a release row the view does not serve."""
        import numpy as np
        s = self.shard
        if req.get("view") is not None:
            i = int(req["view"])
            if not 0 <= i < len(s):
                raise OpError(f"view {i}: the view has {len(s)} examples")
            return {"view": i, "row": int(s.row[i]), "c": int(s.const[i])}
        if req.get("row") is None:
            raise OpError("name the example: {\"view\": i} or {\"row\": r}")
        r = int(req["row"])
        j = int(np.searchsorted(s.row, r))
        if j < len(s) and int(s.row[j]) == r:
            return {"view": j, "row": r, "c": int(s.const[j])}
        if need_view:
            raise OpError(f"release row {r} is not served by the view (no example to assemble)")
        c = req.get("c")
        if c is None:
            rc = self.row_const
            if not 0 <= r < len(rc) or int(rc[r]) < 0:
                raise OpError(f"release row {r}: no such row in the release")
            c = int(rc[r])
        return {"view": None, "row": r, "c": int(c)}

    def name(self, c: int) -> str:
        o = self.consts.get(int(c))
        if o is not None:
            return str(o["name"])
        return self.layer.name(int(c))

    def target_of(self, c: int):
        c = int(c)
        return self.VV.Target(self.layer.name(c), c, self.layer.module_of(c), tuple(self.layer.parts(c)))

    # ── one load (cached) ────────────────────────────────────────────────────────────────────────
    def load(self, arm: str | None, i: int, seed: Any, epoch: int) -> dict[str, Any]:
        """The assembled example and its plan for `(arm, view i, seed, epoch)`, LRU-cached."""
        arm = arm or self.ds["default_arm"]
        key = (arm, int(i), seed, int(epoch))
        with self._lock:
            hit = self._asm_cache.get(key)
            if hit is not None:
                self._asm_cache.move_to_end(key)
                return hit
            src = self.source(arm)
            t0 = time.perf_counter()
            plan = src.asm.plan(int(i), seed=seed, epoch=int(epoch))
            a = src.asm.assemble(int(i), seed=seed, epoch=int(epoch), plan=plan)
            ent = {"arm": arm, "src": src, "plan": plan, "a": a, "assemble_ms": ms(t0)}
            self._asm_cache[key] = ent
            while len(self._asm_cache) > int(self.args.cache_loads):
                self._asm_cache.popitem(last=False)
            return ent

    def base_of(self, ent: Mapping[str, Any]):
        """`v5e_verify.Base` of one load: the target, its slots, the arm's core, the release ambient —
        what `scmd.eval.v5e_cli.BaseResolver` builds for a draw record."""
        if "base" not in ent:
            a, src = ent["a"], ent["src"]
            core = self.D.core_list(src)
            ent["core"] = core
            ent["base"] = self.VV.Base.build(int(a.const_id), [int(x) for x in a.slot_consts], core,
                                             name_parts=self.layer.parts, ambient=self.ambient)
        return ent["base"]

    @staticmethod
    def _seed(req: Mapping[str, Any], default: Any = LOAD_SEED) -> Any:
        s = req.get("seed", default)
        return int(s) if isinstance(s, (int, float)) or (isinstance(s, str) and s.lstrip("-").isdigit()) else s

    # ── text helpers ─────────────────────────────────────────────────────────────────────────────
    def _stream_text(self, ids: Sequence[int], holes: Sequence[int], family: int) -> str:
        fills = [self.name(int(x)) for x in holes]
        if int(family) == 1:
            return self.tok.term_text([int(x) for x in ids], fills)
        return self.tok.decode([int(x) for x in ids], fills)

    def slot_text(self, c: int) -> dict[str, Any]:
        """A universe constant's slot view as text, segment by segment (its own view, then each
        companion), holes filled with display names; print-family segments through `tok.decode`,
        term-family ones through `tok.term_text`."""
        from scmd.data.view.shard2 import HOLE_ID
        s = self.shard
        ids = [int(x) for x in s.u("view", c)]
        holes = [int(x) for x in s.u("view_holes", c)]
        segs = s.segments(c)
        out = []
        for (a, b, h0, fam, cc) in segs:
            seg = ids[a:b]
            nh = sum(1 for x in seg if x == HOLE_ID)
            try:
                txt = self._stream_text(seg, holes[h0:h0 + nh], fam)
                err = None
            except Exception as e:  # noqa: BLE001
                txt, err = None, f"{type(e).__name__}: {e}"[:200]
            out.append({"s": a, "e": b, "family": int(fam), "c": int(cc), "name": self.name(int(cc)),
                        "text": txt, **({"error": err} if err else {})})
        own = out[0]["text"] if out else None
        return {"text": own, "segments": out}

    # ══ ops ══════════════════════════════════════════════════════════════════════════════════════
    def op_ping(self, req: Mapping[str, Any]) -> dict[str, Any]:
        import resource
        return {"ok": True, "dataset": self.ds_name, "pid": os.getpid(), "host": socket.gethostname(),
                "uptime_s": round(time.time() - self.t_start, 1),
                "rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
                "index": {"dir": str(self._index_dir()), "n_rows": int(len(self.row_const)),
                          "n_display_names": int(len(self.display_hash))},
                "arms_loaded": list(self._srcs), "cached_loads": len(self._asm_cache),
                "verify_pending": self._pending}

    def op_info(self, req: Mapping[str, Any]) -> dict[str, Any]:
        src = self.source(req.get("arm"))
        lay = src.layout
        import subprocess
        try:
            repo_rev = subprocess.run(["git", "-C", str(S50), "rev-parse", "HEAD"], capture_output=True,
                                      text=True, timeout=10).stdout.strip()
        except Exception:  # noqa: BLE001
            repo_rev = None
        return {"dataset": self.ds_name, "label": self.ds["label"], "repo": str(S50), "repo_rev": repo_rev,
                "view": {"dir": self.view_dir, "view_id": self.view_id, "n_examples": len(self.shard),
                         "format": self.shard.manifest.get("format"),
                         "stage": (self.shard.manifest.get("view") or {}).get("stage"),
                         "n_universe": int(len(self.shard.u_ids))},
                "release": str(self.release), "release_text_twin": self.ds.get("release_text_twin"),
                "database_id": self.database_id,
                "arm": {"name": req.get("arm") or self.ds["default_arm"],
                        "config": str(self.arm_config(req.get("arm") or self.ds["default_arm"])),
                        "core_n": len(self.D.core_list(src)), "core_sha256": src.info.get("core_sha256"),
                        "core_shown": bool(getattr(src.asm, "core_shown", False)),
                        "cutoff": src.asm.cutoff, "c_max": src.asm.c_max, "k_max": src.asm.k_max,
                        "H": src.asm.H, "buckets": list(src.asm.buckets), "draw": src.asm.draw_how,
                        "model_tier": self._specs[req.get("arm") or self.ds["default_arm"]].model_tier},
                "layout": {"V_tok": lay.vocab_size, "V_out": lay.v_out, "ptr_base": lay.v_out,
                           "index_base": lay.index_base, "overflow_id": lay.overflow_id,
                           "self_id": int(self.tok.self_id), "lt": int(src.cfg.lt), "ly": int(src.cfg.ly),
                           "lp": int(src.cfg.lp)},
                "tokenizer": {"where": str(self.tok_where), "id": self.tok.tokenizer_id, "V": int(self.tok.V)},
                "ambient_n": len(self.ambient), "load": {"seed": LOAD_SEED, "epoch": LOAD_EPOCH},
                "pins": self.pins.as_dict(), "dense_names": self.dense,
                "memory": self.memory.as_dict(), "reserve_gb": self.reserve_gb,
                "oracle": {"exe": str(self.oracle_exe), "githash": self.oracle_githash, "ok": self.oracle_ok,
                           "workspace": str(self.ws.root), "toolchain": self.ws.toolchain},
                "timings_ms": self.timings, "arms_known": sorted(self.ds["arms"])}

    def op_locate(self, req: Mapping[str, Any]) -> dict[str, Any]:
        loc = self.locate(req)
        c = loc["c"]
        return {**loc, "name": self.layer.name(c), "module": self.layer.module_of(c),
                "parts": [list(p) for p in self.layer.parts(c)], "kind": self.layer.consts.kind_of(c),
                "in_universe": c in self.shard.u_pos}

    def op_assemble(self, req: Mapping[str, Any]) -> dict[str, Any]:
        """One load of one example: `{"view": i}` or `{"row": r}`, `seed` (default 20261004, the eval
        load), `epoch` (0), `arm`. Returns the plan (slots with tier gold / distractor / context /
        replacement, in SLOT order — pointer `V_out + j` is slot j), the K bucket, π, the core, the
        BASE digest and allowed set, the gold proof decoded, and the collated batch arrays."""
        from scmd.common.rng import derive
        from scmd.data.view import roles as RL
        from scmd.data.view.index import draw_injection
        import numpy as np

        t0 = time.perf_counter()
        loc = self.locate(req, need_view=True)
        seed, epoch = self._seed(req), int(req.get("epoch", LOAD_EPOCH))
        ent = self.load(req.get("arm"), loc["view"], seed, epoch)
        src, a, plan = ent["src"], ent["a"], ent["plan"]
        i = loc["view"]
        s = self.shard
        lay = src.layout
        with self._lock:
            base = self.base_of(ent)
            core = ent["core"]
            # π again, exactly as `V5eAssembler.assemble` draws it (the assembled example keeps only
            # the slots' handles): the same three arguments and the same derived seed
            t_holes = [int(x) for x in s.ex("target_holes", i)]
            asm = src.asm
            in_target = {x for x in t_holes if x not in asm.core}
            others: set[int] = set()
            for c in a.slot_consts:
                others.update(int(x) for x in s.u("view_holes", c))
            others -= set(asm.core)
            handled = [c for c in a.slot_consts if c not in asm.core]
            pi = draw_injection(handled, in_target, others, asm.H, derive("v5e/pi", seed, epoch, i))
            if [pi.handle.get(c, -1) if c not in asm.core else -1 for c in a.slot_consts] != list(a.slot_handle):
                raise OpError("π re-drawn here differs from the assembly's slot handles (assembler changed?)")
            want_coll = bool(req.get("collated", True))
            coll = src.collate([a]) if want_coll else None
            coll_s = src.collate([a], sampling=True) if want_coll else None
            own = {int(c): int(src.own_len(c)) for c in a.slot_consts}
        slots = []
        for j, c in enumerate(a.slot_consts):
            c = int(c)
            meta = self.consts.get(c) or {}
            row = {"j": j, "c": c, "name": self.name(c), "role": plan.tiers[j],
                   "kind_role": RL.NAMES[int(a.premise_role[j])], "kind": meta.get("kind"),
                   "module": meta.get("module"), "handle": int(a.slot_handle[j]),
                   "pointer_id": lay.v_out + j, "len": len(a.premises[j]), "own_len": own[c],
                   "family": int(s.u_family[s.u_pos[c]]), "core": c in asm.core}
            if req.get("texts", True):
                st = self.slot_text(c)
                row["view_text"] = st["text"]
                row["segments"] = st["segments"]
            slots.append(row)
        # the gold proof, decoded as the view's decoder writes it (with the bare-name rule)
        gold = None
        if req.get("texts", True):
            bare = self.bare_of(a.const_id, loc["row"])
            try:
                d = src.decode(a.proof, a, tok=self.tok, name_parts=self.layer.parts, bare=bare)
                gold = {"text": d.text, "proof_sha": self.VV.proof_sha(d.text),
                        "names": [list(x) for x in d.names], "bare": bare is not None}
            except Exception as e:  # noqa: BLE001
                gold = {"error": f"{type(e).__name__}: {e}"[:300]}
            try:
                tgt_text = self._stream_text(s.ex("target", i), t_holes, int(s.family[i]))
            except Exception as e:  # noqa: BLE001
                tgt_text = None
                gold["target_error"] = f"{type(e).__name__}: {e}"[:200]
        else:
            tgt_text = None

        def pclass(x: int) -> str:
            if x == self.tok.self_id:
                return "self"
            if x < lay.vocab_size:
                return "special" if x < 9 else "token"
            if x < lay.v_out:
                return "core"
            if x < lay.index_base:
                return "pointer"
            if x < lay.overflow_id:
                return "index"
            return "overflow"
        proof_cls = [pclass(int(x)) for x in a.proof]
        out: dict[str, Any] = {
            **loc, "name": self.name(a.const_id), "module": self.layer.module_of(a.const_id),
            "arm": ent["arm"], "seed": seed, "epoch": epoch, "k_bucket": int(a.k),
            "plan": {"n_gold": plan.n_gold, "n_distractors": plan.n_distractors, "n_context": plan.n_context,
                     "context_cut": plan.context_cut, "context_unshowable": plan.context_unshowable,
                     "n_context_deep": plan.n_context_deep, "draw": plan.draw, "cutoff": asm.cutoff,
                     "c_max": asm.c_max, "ablation": plan.ablation, "n_slots": len(a.slot_consts)},
            "slots": slots,
            "core": {"n": len(core), "sha": src.info.get("core_sha256"), "shown": bool(asm.core_shown),
                     "ids": core if req.get("core_ids") else None},
            "base": {"digest": base.digest, "allowed_count": len(base.allowed), "n_slots": base.n_slots,
                     "n_core": base.n_core, "n_ambient": base.n_ambient,
                     "allowed": (sorted(self.VV._display(p) for p in base.allowed)
                                 if req.get("allowed", True) else None)},
            "pi": {"H": asm.H, "n_handled": len(pi.handle), "overflow": sorted(pi.overflow),
                   "handle": {str(c): h for c, h in pi.handle.items()},
                   "target_consts": sorted(in_target), "other_consts_n": len(others),
                   "seed": f"derive('v5e/pi', {seed!r}, {epoch}, {i})"},
            "diag": a.diag,
            "target": {"ids": [int(x) for x in a.target], "text": tgt_text, "family": int(s.family[i])},
            "proof": {"ids": [int(x) for x in a.proof], "classes": proof_cls,
                      "spans": [list(x) for x in a.spans], "gold": gold},
            "layout": {"V_tok": lay.vocab_size, "V_out": lay.v_out, "index_base": lay.index_base,
                       "overflow_id": lay.overflow_id},
        }
        if coll is not None:
            out["collated"] = self._collated(coll, coll_s)
        out["timing_ms"] = {"assemble": ent["assemble_ms"], "total": ms(t0)}
        return out

    @staticmethod
    def _collated(b: Mapping[str, Any], bs: Mapping[str, Any]) -> dict[str, Any]:
        import numpy as np
        shapes = {k: list(v.shape) for k, v in b.items() if hasattr(v, "shape")}
        pl = b["premise_len"][0]
        nreal = int(b["premise_mask"][0].sum())
        tm, pm = b["target_mask"][0], b["proof_mask"][0]
        out = {
            "shapes": shapes,
            "sampling_shapes": {k: list(v.shape) for k, v in bs.items() if hasattr(v, "shape")},
            "dtypes": {k: str(v.dtype) for k, v in b.items() if hasattr(v, "dtype")},
            "target": b["target"][0][tm].tolist(), "target_len": int(tm.sum()),
            "proof": b["proof"][0][pm].tolist(), "proof_len": int(pm.sum()),
            "premise": [b["premise"][0, j, :int(pl[j])].tolist() for j in range(nreal)],
            "premise_len": pl.tolist(), "premise_mask_real": nreal,
            "premise_role": b["premise_role"][0].tolist(), "slot_handle": b["slot_handle"][0].tolist(),
            "k": int(b["k"][0]), "spans": [list(x) for x in b["spans"][0]],
            "truncated": dict(b["truncated"]),
            "target_cut": bool(b["target_cut"][0]), "proof_cut": bool(b["proof_cut"][0]),
            "premise_cut": b["premise_cut"][0].tolist(), "premise_full_len": b["premise_full_len"][0].tolist(),
            "masks": {"target_mask": "first target_len True", "proof_mask": "first proof_len True",
                      "premise_mask": "first premise_mask_real True"},
        }
        if "premise_own_len" in b:
            out["premise_own_len"] = np.asarray(b["premise_own_len"])[0].tolist()
        return out

    def op_noise(self, req: Mapping[str, Any]) -> dict[str, Any]:
        """The forward-process mask over one example's proof canvas, by the arm's own training
        objective (`scmd.train.run._objective_for(spec)` -> `MdlmObjective.draw`) with its generator
        REPLACED by a fresh CPU `torch.Generator().manual_seed(seed)`. Exactly: `y0 =
        objective.target(batch)` (the proof with `<eos>` written when `eos_terminator`); if `t` is
        omitted, `t = Schedule.sample_t(1, generator)` — one `torch.rand((1,))` — first; then
        `noise.corrupt`: `torch.rand((1,))` (the p_tac coin), `torch.rand((1, Ly))` (token
        uniforms; position j masked iff `u[j] < mask_prob(t) = t`), and, at `p_tac = 0`,
        `torch.rand((1, 1))` drawn and discarded (tactic units otherwise); `block_ar` after it only
        when the arm's `p_block > 0`. `Ly` is the batch's canvas: `canvas = "train"` (default) is
        the training collate's length-bucketed proof axis, `"full"` the model's whole `Ly`
        (a sampling batch). The load (slots, pointer ids) is the one `load_seed`/`load_epoch` name
        (default 20261004/0). Training advances ONE generator across steps, so this is the draw a
        freshly seeded objective would make for this example alone, not a replay of a training
        step."""
        import torch
        from scmd.train.run import _objective_for

        t0 = time.perf_counter()
        loc = self.locate(req, need_view=True)
        arm = req.get("arm") or self.ds["default_arm"]
        lseed, lepoch = self._seed({"seed": req.get("load_seed", LOAD_SEED)}), int(req.get("load_epoch", LOAD_EPOCH))
        ent = self.load(arm, loc["view"], lseed, lepoch)
        src = ent["src"]
        spec = self._specs[arm]
        canvas = str(req.get("canvas", "train"))
        if canvas not in ("train", "full"):
            raise OpError("canvas: train or full")
        with self._lock:
            out = src.collate([ent["a"]], sampling=(canvas == "full"))
        batch = src.device_batch(out, "cpu")
        obj = _objective_for(spec, src)
        if not hasattr(obj, "draw"):
            raise OpError(f"arm {arm}: objective {type(obj).__name__} has no MDLM forward process")
        seed = int(req.get("seed", 0))
        obj.generator = torch.Generator(device="cpu").manual_seed(seed)
        tt = req.get("t")
        if tt is not None:
            tt = float(tt)
            if not 0.0 <= tt <= 1.0:
                raise OpError("t must be in [0, 1]")
            c = obj.draw(batch, t=torch.tensor([tt], dtype=torch.float64))
        else:
            c = obj.draw(batch)
        y0 = obj.target(batch)[0]
        mask = c.masked[0].to(torch.int64).tolist()
        plen = int(batch["proof_mask"][0].sum())
        real = plen + (1 if getattr(obj, "eos_terminator", False) and plen < len(mask) else 0)
        return {**loc, "arm": arm, "seed": seed, "t": float(c.t[0]), "t_given": tt is not None,
                "canvas": canvas, "ly": len(mask), "proof_len": plen, "real_len": real,
                "mask": mask, "masked_frac": c.masked_frac,
                "masked_frac_real": (sum(mask[:real]) / real) if real else 0.0,
                "n_masked": int(c.n_masked), "tactic": bool(c.tactic[0]),
                "y0": y0.tolist(), "y_noisy": c.y_noisy[0].tolist(),
                "block": None if c.block is None else bool(c.block[0]),
                "objective": {"class": type(obj).__name__, "p_tac": obj.p_tac, "p_block": obj.p_block,
                              "eos_terminator": obj.eos_terminator, "mask_id": obj.mask_id},
                "rng": ("torch.Generator('cpu').manual_seed(seed); " +
                        ("" if tt is not None else "t = 0.001 + 0.998*rand(1); ") +
                        "coin = rand(1); u = rand(1, Ly); mask[j] = u[j] < t; " +
                        ("unit = rand(1,1) discarded" if obj.p_tac == 0 else "units = rand(1, U)")),
                "timing_ms": ms(t0)}

    # ── verification helpers ─────────────────────────────────────────────────────────────────────
    def _base_for(self, req: Mapping[str, Any], loc: Mapping[str, Any]):
        """`(Base | None, load info)` for `base = "eval"` (default when the row is in the view): the
        eval load `assemble(view, seed=load_seed, epoch=load_epoch)` of `arm`, as `BaseResolver`
        re-assembles a draw; `"none"`: no citation check (the pre-S50 accept rule)."""
        mode = str(req.get("base") or ("eval" if loc["view"] is not None else "none"))
        if mode == "none":
            return None, {"mode": "none"}
        if mode != "eval":
            raise OpError("base: eval or none")
        if loc["view"] is None:
            raise OpError(f"row {loc['row']} is not in the view: no BASE to check citations against "
                          "(pass base: none)")
        seed = self._seed({"seed": req.get("load_seed", LOAD_SEED)})
        epoch = int(req.get("load_epoch", LOAD_EPOCH))
        ent = self.load(req.get("arm"), loc["view"], seed, epoch)
        with self._lock:
            b = self.base_of(ent)
        return b, {"mode": "eval", "arm": ent["arm"], "load_seed": seed, "load_epoch": epoch,
                   "digest": b.digest, "allowed_count": len(b.allowed), "n_slots": b.n_slots,
                   "n_core": b.n_core, "n_ambient": b.n_ambient,
                   "slot_consts": [int(x) for x in ent["a"].slot_consts]}

    def _dense(self, req: Mapping[str, Any], tgt: Any, text: str, row: int | None = None) -> tuple[str, dict]:
        """The release's dense-name policy on one candidate (`v5e_dense`, ruling R1): `reject` sends
        it as written; `derive` inverts the unit's compaction map on its locals. `dense_impl =
        "inproc"` (default) calls scmd-bench's `scmdb.dense_invert.run` in this process with the
        served proof of the example's own text row as `proof_served` (one seek, instead of the
        subprocess's scan of all 981,826 text rows — the ~15 s of `v5e_dense.invert_candidates`);
        `"subprocess"` is `v5e_dense.invert_candidates` itself, the verifier's exact path."""
        mode = req.get("dense")
        if mode is None:
            mode = self.dense["effective"]
        if mode not in self.VD.DENSE_MODES:
            raise OpError(f"dense: one of {self.VD.DENSE_MODES}")
        if mode == "reject":
            return text, {"mode": "reject", "info": None}
        t0 = time.perf_counter()
        impl = str(req.get("dense_impl", "inproc"))
        if impl == "subprocess":
            (sent, info), = self.VD.invert_candidates([(tgt, text)], scmd_bench=self.pins.scmd_bench,
                                                      release=str(self.release), python=sys.executable)
            return sent, {"mode": "derive", "impl": impl, "info": info, "ms": ms(t0)}
        if impl != "inproc":
            raise OpError("dense_impl: inproc or subprocess")
        from scmdb import dense_invert as DI
        cand = {"id": 0, "c": int(tgt.const_id), "module": tgt.module, "text": text, "stmt": "stmt"}
        served_check = False
        if row is not None:
            t = self.text_row(int(row))
            if int(t.get("c", -1)) == int(tgt.const_id) and "proof" in t:
                cand["proof_served"] = t["proof"]
                served_check = True
        o, = DI.run(self.release, [cand], served_check=served_check, log=lambda _s: None)
        info = {"kind": o["kind"], "n_subst": int(o.get("n_subst", 0)), "n_fresh": int(o.get("n_fresh", 0))}
        if o.get("fresh"):
            info["fresh"] = dict(o["fresh"])
        if o.get("why"):
            info["why"] = str(o["why"])
        return str(o["text"]), {"mode": "derive", "impl": impl, "info": info, "ms": ms(t0)}

    def op_request(self, req: Mapping[str, Any]) -> dict[str, Any]:
        """The exact oracle request the verifier would send for `{row|view, text}`
        (`v5e_verify.build_request` with `audit_mode_for(family)`, after the dense-name rewrite the
        release's policy applies), the pre-Lean refusals (`text_guard`, `search_token` under a BASE,
        `MemoryPolicy.too_heavy`), the BASE, and the module's worker (argv / env / cap / timeout), so
        the Lean server can drive `scmd-oracle rowcheck` itself. `mode`: `kernel` (the verifier's) or
        `syntax` (kernel plus goals / errors / holes; `goals`, `roundtrip` (default false), `width`,
        `strip` pass through). Pass the response's `sent` back as `citation`'s `text`."""
        t0 = time.perf_counter()
        VV = self.VV
        text = req.get("text")
        if not isinstance(text, str):
            raise OpError("text: the candidate proof (with its separator, e.g. ':= by ...')")
        mode = str(req.get("mode", "kernel"))
        if mode not in ("kernel", "syntax"):
            raise OpError("mode: kernel or syntax")
        loc = self.locate(req)
        tgt = self.target_of(loc["c"])
        base, binfo = self._base_for(req, loc)
        fam = VV.family_of_module(tgt.module)
        audit_mode = VV.audit_mode_for(fam, str(req.get("audit_mode", "auto")))
        t1 = time.perf_counter()
        sent, dinfo = self._dense(req, tgt, text, loc["row"])
        dense_ms = ms(t1)
        pre = {"too_heavy": self.memory.too_heavy(tgt.module), "guard": VV.text_guard(sent),
               "search": VV.search_token(sent) if base is not None else None}
        refused = None
        if pre["too_heavy"]:
            refused = {"verdict": VV.V_MODULE_TOO_HEAVY, "reason": pre["too_heavy"]}
        elif pre["guard"]:
            refused = {"verdict": VV.V_REFUSED_TEXT, "reason": f"forbidden token {pre['guard']!r}"}
        elif pre["search"]:
            refused = {"verdict": VV.V_REFUSED_CITATION, "reason": f"search tactic token {pre['search']!r}"}
        rid = req.get("rid", 0)
        r = VV.build_request(rid, tgt, sent, sep=VV.SEP, audit=not req.get("no_audit"), audit_mode=audit_mode)
        if mode == "syntax":
            r["mode"] = "syntax"
            r["goals"] = str(req.get("goals", "orig"))
            r["roundtrip"] = bool(req.get("roundtrip", False))
            for k in ("width", "strip"):
                if k in req:
                    r[k] = req[k]
        keys = ("const", "mode", "stmt", "sep", "proof", "stmt_mode", "roundtrip", "goals", "width", "strip",
                "audit", "tree")
        try:
            worker = self.module_worker(tgt.module)
        except Exception as e:  # noqa: BLE001 — the module's inputs: rowcheck answers module_failed
            worker = {"error": f"{type(e).__name__}: {e}"[:400]}
        return {**loc, "target": {"key": tgt.key, "c": tgt.const_id, "module": tgt.module,
                                  "parts": tgt.const_json()},
                "family": fam, "audit_mode": audit_mode, "mode": mode,
                "drawn": text, "sent": sent, "proof_sha": VV.proof_sha(text), "dense": dinfo,
                "pre": pre, "refused": refused, "base": binfo,
                "request": r, "worker_request_line": {"id": rid, **{k: r[k] for k in keys if k in r}},
                "worker": worker, "timing_ms": {"dense": dense_ms, "total": ms(t0)}}

    def op_citation(self, req: Mapping[str, Any]) -> dict[str, Any]:
        """Python's verdict for one oracle result, for parity with the Lean server's verifier model:
        `classify(res, timeout_verdict, audit_mode=audit_mode_for(family))`, then — for an ACCEPTED
        result under a BASE — `citation_verdict(res, text, base)`, exactly as `v5e_verify.verify`
        composes them. `text` is the proof AS SENT (the `request` op's `sent`: after the dense
        rewrite, before the audit command). `base` eval|none as in `request`. The pre-Lean guards
        are reported too, so a caller can check its own refusals."""
        t0 = time.perf_counter()
        VV = self.VV
        res = req.get("oracle_response")
        if not isinstance(res, Mapping):
            raise OpError("oracle_response: the rowcheck result object for the request")
        text = req.get("text")
        if not isinstance(text, str):
            raise OpError("text: the proof as sent")
        loc = self.locate(req)
        tgt = self.target_of(loc["c"])
        base, binfo = self._base_for(req, loc)
        fam = VV.family_of_module(tgt.module)
        audit_mode = VV.audit_mode_for(fam, str(req.get("audit_mode", "auto")))
        tv = str(req.get("timeout_verdict", "unverified"))
        v, why = VV.classify(res, timeout_verdict=tv, audit_mode=audit_mode)
        verdict, reason, ci = v, why, None
        if base is not None and v == VV.V_ACCEPTED:
            verdict, reason, ci = VV.citation_verdict(res, text, base)
        pre = {"guard": VV.text_guard(text), "search": VV.search_token(text) if base is not None else None,
               "too_heavy": self.memory.too_heavy(tgt.module)}
        return {**loc, "verdict": verdict, "reason": reason, "status": res.get("status"),
                "classified": {"verdict": v, "reason": why}, "audit_mode": audit_mode, "family": fam,
                "citations": None if ci is None else {"cites": list(ci.cites), "outside": list(ci.outside),
                                                      "cites_outside": list(ci.outside[:VV.CITES_OUTSIDE_MAX]),
                                                      "search": ci.search, "n_refs": ci.n_refs},
                "base": binfo, "pre": pre, "timing_ms": ms(t0)}

    def op_verify(self, req: Mapping[str, Any]) -> Any:
        """The Python reference verification of ONE candidate, end to end: `v5e_verify.verify` over
        `[(target, text, base)]` with `bound_rowcheck` at the pins and this helper's memory policy
        (slice `scmdexplore.slice`), `audit_mode = auto`, the release's dense-name policy. Served from
        a worker thread (`--verify-threads`, default 1); the response may arrive after later ones.
        `mode = syntax` wraps the check so the request carries `mode: syntax` (goals / errors come
        back in `oracle`); the verdict rule is unchanged."""
        t0 = time.perf_counter()
        VV = self.VV
        text = req.get("text")
        if not isinstance(text, str):
            raise OpError("text: the candidate proof")
        mode = str(req.get("mode", "kernel"))
        if mode not in ("kernel", "syntax"):
            raise OpError("mode: kernel or syntax")
        loc = self.locate(req)
        tgt = self.target_of(loc["c"])
        base, binfo = self._base_for(req, loc)
        dense_mode = req.get("dense") or self.dense["effective"]
        dense_impl = str(req.get("dense_impl", "subprocess"))
        if dense_impl not in ("subprocess", "inproc"):
            raise OpError("dense_impl: inproc or subprocess")
        prep_ms = ms(t0)

        def run() -> dict[str, Any]:
            from functools import partial
            t1 = time.perf_counter()
            raw: list[dict] = []
            check0 = VV.bound_rowcheck(self.pins, jobs=1, reserve_gb=self.reserve_gb, python=sys.executable,
                                       memory=self.memory, slice_name=EXPLORE_SLICE)

            def check(reqs: list[dict]):
                if mode == "syntax":
                    reqs = [{**r, "mode": "syntax", "goals": str(req.get("goals", "orig")),
                             "roundtrip": bool(req.get("roundtrip", False))} for r in reqs]
                res, summary = check0(reqs)
                raw.extend(res)
                raw.append({"_summary": summary})
                return res, summary
            rewrite = None
            if dense_mode == "derive" and dense_impl == "subprocess":
                rewrite = partial(self.VD.invert_candidates, scmd_bench=self.pins.scmd_bench,
                                  release=str(self.release), python=sys.executable)
            elif dense_mode == "derive":
                def rewrite(cands):
                    out = []
                    for t, x in cands:
                        sent, d = self._dense({"dense": "derive", "dense_impl": "inproc"}, t, x, loc["row"])
                        out.append((sent, d["info"]))
                    return out
            cand = (tgt, text) if base is None else (tgt, text, base)
            vr = VV.verify([cand], check=check, audit=True, guard=True, memory=self.memory,
                           audit_mode="auto", rewrite=rewrite,
                           timeout_verdict=str(req.get("timeout_verdict", "unverified")))
            ck = vr.checked[0]
            results = [r for r in raw if "_summary" not in r]
            summaries = [r["_summary"] for r in raw if "_summary" in r]
            oracle = results[-1] if results else None
            if oracle is not None and not req.get("full_src"):
                oracle = {k: v for k, v in oracle.items() if k not in ("syntax",)}
            return {**loc, "verdict": ck.verdict, "reason": ck.reason, "status": ck.status,
                    "proof_sha": ck.proof_sha, "base": binfo,
                    "cites": None if ck.cites is None else list(ck.cites),
                    "cites_outside": None if ck.cites_outside is None else list(ck.cites_outside),
                    "rewrite": ck.rewrite, "dense": dense_mode, "mode": mode, "oracle": oracle,
                    "rowcheck": {"calls": vr.log.calls, "bisect_calls": vr.log.bisect_calls,
                                 "summaries": [{k: s.get(k) for k in ("wall_s", "status", "modules_failed",
                                                                     "module_timings", "caps_gb")}
                                               for s in summaries]},
                    "timing_ms": {"prep": prep_ms, "verify": ms(t1), "total": ms(t0)}}
        return run

    # ── dispatch ─────────────────────────────────────────────────────────────────────────────────
    OPS = ("ping", "info", "locate", "assemble", "noise", "citation", "request", "verify")

    def write(self, obj: Mapping[str, Any]) -> None:
        line = dumps(obj)
        with self._out_lock:
            sys.stdout.write(line + "\n")
            sys.stdout.flush()

    def handle(self, line: str) -> None:
        rid, op = None, None
        try:
            req = json.loads(line)
            if not isinstance(req, dict):
                raise OpError("a request is a JSON object")
            rid, op = req.get("id"), req.get("op")
            if op not in self.OPS:
                raise OpError(f"op {op!r}: one of {list(self.OPS)}")
            out = getattr(self, f"op_{op}")(req)
            if callable(out):                      # a deferred op (verify): run it on the pool
                self._pending += 1

                def job(fn=out, rid=rid, op=op):
                    try:
                        self.write({"id": rid, "op": op, **fn()})
                    except Exception as e:  # noqa: BLE001
                        log(traceback.format_exc())
                        self.write({"id": rid, "op": op, "error": f"{type(e).__name__}: {e}"[:2000]})
                    finally:
                        self._pending -= 1
                self._pool.submit(job)
                return
            self.write({"id": rid, "op": op, **out})
        except OpError as e:
            self.write({"id": rid, "op": op, "error": str(e)})
        except Exception as e:  # noqa: BLE001 — every failure answers, none kills the helper
            log(traceback.format_exc())
            self.write({"id": rid, "op": op, "error": f"{type(e).__name__}: {e}"[:2000]})

    def serve(self) -> int:
        for line in sys.stdin:
            if line.strip():
                self.handle(line)
        self._pool.shutdown(wait=True)
        return 0


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="scmd-explore helper")
    ap.add_argument("--dataset", default="v6", choices=sorted(DATASETS))
    ap.add_argument("--release", default="", help="override the dataset's (view's) release")
    ap.add_argument("--scmd-bench", default="", help="override the oracle checkout")
    ap.add_argument("--spec", default="", help="override the oracle spec")
    ap.add_argument("--cap-gb", type=int, default=0)
    ap.add_argument("--heavy-cap-gb", type=int, default=0)
    ap.add_argument("--slice-cap-gb", type=int, default=0)
    ap.add_argument("--reserve-gb", type=int, default=0)
    ap.add_argument("--max-arms", type=int, default=2, help="arm sources kept loaded (LRU; default arm pinned)")
    ap.add_argument("--cache-loads", type=int, default=512, help="assembled loads kept (LRU)")
    ap.add_argument("--verify-threads", type=int, default=1)
    ap.add_argument("--cache-dir", default="/data/scmd/explorer/helper")
    args = ap.parse_args(argv)
    try:
        h = Helper(args)
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        log(traceback.format_exc())
        print(dumps({"error": f"startup failed: {type(e).__name__}: {e}"}), flush=True)
        return 2
    return h.serve()


if __name__ == "__main__":
    sys.exit(main())
