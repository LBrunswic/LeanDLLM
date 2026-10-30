"""X-094 WP-X4: the LeanHammer arms' draw jobs, their gold controls, their `v5e-verify` commands, and the
"Try this" re-verification. NOT A GATED MEASUREMENT.

    python tools/x094/hammer_jobs.py build --set pilot|headline|all|<pop> --pins v5e,v6b \\
        --budget primary|paper [--arms H-OPEN,H-BASE] [--base-scope env|all] [--out /data/scmd/data/x094/jobs]
        [--jobs 4]
    python tools/x094/hammer_jobs.py trythis --job <out>/<arm>/<pop>/<cond> [--out …]
    python tools/x094/hammer_jobs.py run --max-wall-s N --stop-file F [--server v4.34.0] -- <argv…>

THE ARMS (tests/fixtures/x094_prereg.json `arms` H-OPEN / H-BASE; doc §5.2; amendment 3 for the option keys).
One candidate per target (n = 1), the text the arm IS:
- H-OPEN `:= by hammer`, citations OFF (a bare `hammer` names no constant, so the BASE rule would pass it
  while it searches the whole library: GAP-M7-007's mechanism);
- H-BASE `:= by hammer [b1, …, bK] {every premise count 0}`, citations ON, the names exactly as the BASE
  record shows them (`_root_.N` already spelled where the scope captures N), its `slot_consts` and the pin's
  `core` written by `to_job` as for every BASE job. `--base-scope env` (the default; NEEDS A RULING, it is
  not the pre-registered literal list) lists only the BASE names that exist where `rowcheck` checks the
  target (`Scope`): BASE's distractors ignore the target's imports, and Hammer v4.33.0 throws `Unknown
  constant` on the first such name before any backend runs (pilot: v5e H-BASE 0/25 under `all`). The
  citation rule still admits every BASE slot; `<job>.base_scope.jsonl` records each target's dropped names.
  `--base-scope all` is the literal list. The count keys are the TAG's: v4.34.0 has
  `duperPremisesShort`/`duperPremisesLong`, v4.33.0 one `duperPremises` (each refused by the other's parser,
  measured by scmd-bench's tools/x094_hammer_smoke.py).
Budgets: `primary` is Hammer as shipped (wallclockTimeout 5 s); `paper` is the paper's, 300 s wall and 10 s
per Zipperposition call (read here as both solver timeouts; the headline set only).

HOW A JOB IS MADE. Not a second job writer: each candidate is a synthetic GENERATION record whose reply is
one fenced `lean` block, `theorem <name> <statement> <candidate>`, through `to_job`'s own extraction and
writer; a reply whose extraction is not exactly the candidate REFUSES the build. Beside every arm job, its
GOLD CONTROL: the same targets' gold proofs (`goldpath.gold_reply`) verified in the same environment, the
same profile and the same rule (scmd-bench's review: the extra imports change the environment the module's
OWN declarations elaborate in, so the gold control is reported per run).

THE ENVIRONMENT. `v5e-verify` has no hammer flags: the oracle reads them from the profile
`SCMDB_ORACLE_PROFILE` names (scmd-bench x094/hammer-*, `scmdb/extra.py`). Each (pin, budget) gets a profile
derived from the checkout's `corpora/x094/hammer-<tc>-arm.json` with `request_limit_s` = the budget + 60 s
(so a `time_limit` is a real overrun, never the budget) and `capture_messages` on, written under the job root
and recorded with its sha256 in `commands.json`. LeanDLLM keeps the oracle's summary keys and its messages
(`v5e_verify.summary_record`, `.messages.jsonl`), so the verdict file carries its provenance.

REFUSED here: v6b's `init` and `std` slices. Every extra closure imports core Init/Std through `Lean`, so a
core module checked with Hammer imports itself (scmd-bench `Extras.imports_itself`; measured: 702 errors,
every request `no_command`). And `p2m` only with 64 GB workers at --jobs 1 (D6), which `build` sets.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Mapping, Sequence

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import importlib.util as _ilu  # noqa: E402


def _load(name: str, file: str) -> Any:
    m = sys.modules.get(name)
    if m is None:
        spec = _ilu.spec_from_file_location(name, REPO / "tools" / "x094" / file)
        m = _ilu.module_from_spec(spec)
        sys.modules[name] = m
        spec.loader.exec_module(m)
    return m


C = _load("x094_contract", "contract.py")
TJ = _load("x094_to_job", "to_job.py")
GP = _load("x094_goldpath", "goldpath.py")

PROMPTS = Path("/data/scmd/data/x094/prompts")
JOBS = Path("/data/scmd/data/x094/jobs")
TMPDIR = "/home/maxbrain/nvme/tmp/x094"
CPUS = "16-31"
PY = "/home/maxbrain/miniconda3/envs/scmd-t211/bin/python"
BENCH_PYTHON = GP.BENCH_PYTHON
SERVER_SH = REPO / "tools" / "x094" / "premise_server.sh"
#: the patched oracle checkouts (scmd-bench x094/hammer-v6b / -v5e, reviewed) and what each pin runs with
PINS: dict[str, dict[str, str]] = {
    "v6b": {"tag": "v4.34.0", "scmd_bench": "/home/maxbrain/scmd-bench-x094/v6b", "spec": "corpora/v6a.toml",
            "profile": "corpora/x094/hammer-v4.34.0-arm.json",
            "release": "/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da"},
    "v5e": {"tag": "v4.33.0", "scmd_bench": "/home/maxbrain/scmd-bench-x094/v5e",
            "spec": "corpora/v5e-mathlibonly.toml", "profile": "corpora/x094/hammer-v4.33.1-arm.json",
            "release": "/data/scmd/scratch/v5e/ml/release-b5"},
}
#: the frozen target workspaces, READ ONLY: each module's Lake setup file lists its import closure
WORKSPACES: dict[str, str] = {"v6b": "/data/scmd/lean/library-v4.34.0/v6", "v5e": "/data/scmd/lean/library-v4.33.1/flt"}
#: H-BASE's list: `env` gives Hammer the BASE names that exist where the target is checked; `all` every name
BASE_SCOPES = ("env", "all")
#: the toolchain's own library, in every closure through `Lean` (scmd-bench `scmdb/extra.py` CORE_ROOTS)
CORE_ROOTS = ("Init", "Std", "Lean", "Lake")
#: H-BASE's "no premise from the selector" keys, per Hammer TAG (pre-registration amendment 3)
ZERO: dict[str, str] = {
    "v4.34.0": "aesopPremises := 0, duperPremisesShort := 0, duperPremisesLong := 0, grindPremises := 0, "
               "smtPremises := 0",
    "v4.33.0": "aesopPremises := 0, duperPremises := 0, grindPremises := 0, smtPremises := 0"}
#: the paper's budget: 300 s wall, 10 s per Zipperposition call (both solver timeouts at the tag)
PAPER: dict[str, str] = {"v4.34.0": "wallclockTimeout := 300, solverShortTimeout := 10, solverLongTimeout := 10",
                         "v4.33.0": "wallclockTimeout := 300, solverTimeout := 10"}
BUDGETS: dict[str, dict[str, Any]] = {"primary": {"wall_s": 5, "suffix": ""},
                                      "paper": {"wall_s": 300, "suffix": "-paper"}}
LIMIT_MARGIN_S = 60
ARMS: dict[str, str] = {"H-OPEN": "OPEN", "H-BASE": "BASE"}
#: the prereg's scope: headline set (+ init/std/ns_euler at the shipped budget; p2m by D6)
REFUSED_POPS: dict[str, str] = {
    "v6b_init": "core Init: every extra closure imports it through Lean (scmd-bench Extras.imports_itself)",
    "v6b_std": "core Std: every extra closure imports it through Lean (scmd-bench Extras.imports_itself)"}
PACKING = GP.PACKING


class HammerError(RuntimeError):
    pass


def arm_label(arm: str, budget: str) -> str:
    return arm + BUDGETS[budget]["suffix"]


def candidate(arm: str, rec: Mapping[str, Any], budget: str, names: Sequence[str] | None = None) -> str:
    """The arm's text for one prompt record (H-OPEN / H-BASE at a budget, the pin's Hammer tag). H-BASE lists
    `names` (BASE order; `Scope.given`), every BASE name when None."""
    tag = PINS[rec["pin"]]["tag"]
    if arm == "H-OPEN":
        return ":= by hammer" if budget == "primary" else f":= by hammer {{{PAPER[tag]}}}"
    if arm == "H-BASE":
        if not rec["base"]:
            raise HammerError(f"{rec['target']}: an H-BASE candidate needs a BASE record")
        given = [b["name"] for b in rec["base"]] if names is None else list(names)
        if not given:
            raise HammerError(f"{rec['target']}: no BASE name is in the target's environment")
        names = ", ".join(given)
        opts = ZERO[tag] if budget == "primary" else f"{ZERO[tag]}, {PAPER[tag]}"
        return f":= by hammer [{names}] {{{opts}}}"
    raise HammerError(f"unknown arm {arm!r}")


def reply(rec: Mapping[str, Any], text: str) -> str:
    return f"```lean\ntheorem {rec['name']} {rec['statement']} {text}\n```\n"


def generation(label: str, rec: Mapping[str, Any], text: str, draw: int = 0, rule: str = "",
               check: bool = True) -> dict[str, Any]:
    """A synthetic GENERATION record whose reply is `reply(rec, text)`; with `check`, its extraction must be
    exactly `text` (the arm's candidate is never altered on its way to the verifier: refused otherwise)."""
    r = reply(rec, text)
    if check:
        ex = C.extract_proof(r, rec["name"], rec.get("statement"))
        if ex.text != text:
            raise HammerError(f"{rec['target']}: the reply extracts to {ex.text!r} ({ex.reason}), not {text!r}")
    return {"arm": label, "prompt_id": rec["prompt_id"], "draw": int(draw), "reply": r, "tokens_out": None,
            "truncated": False, "stop_reason": "synthetic", "model_served": "LeanHammer", "wall_s": 0.0,
            "meta": {"pin": rec["pin"], "rule": rule or "hammer_jobs.candidate"}}


def gold_generation(label: str, rec: Mapping[str, Any]) -> dict[str, Any]:
    """The gold control's GENERATION record: `goldpath.gold_reply`, the U-1 gold path's own reply."""
    return {"arm": label, "prompt_id": rec["prompt_id"], "draw": 0, "reply": GP.gold_reply(rec), "tokens_out": None,
            "truncated": False, "stop_reason": "synthetic", "model_served": "gold", "wall_s": 0.0,
            "meta": {"pin": rec["pin"], "rule": "goldpath.gold_reply"}}


def load_records(prompts: Path, set_name: str, conds: Sequence[str], pins: Sequence[str],
                 files: list[str] | None = None) -> list[dict]:
    """The prompt records of a set or of one population, ONE PER OCCURRENCE (pin, population, target).

    A set file (`sets/<set>-<cond>.jsonl`) holds each UNIQUE prompt once, under its first occurrence's pin, with
    every occurrence listed (headline OPEN: 1,677 records for 1,961 targets; 284 statements are identical at
    v5e and v6b). Each pin's hammer arm needs its own record of every target it checks, so a set is read
    through its occurrences into the populations' own files (`<pop>/<cond>.jsonl`), each record's prompt_id
    checked against the set's. A population key reads `<pop>/<cond>.jsonl`. `files` receives every path read."""
    out: list[dict] = []
    for cond in conds:
        sf = prompts / "sets" / f"{set_name}-{cond}.jsonl"
        if sf.exists():
            want: dict[tuple[str, str], str] = {}
            for r in C.read_jsonl(sf):
                for pop, pin, target in r.get("occurrences") or [[r["pop"], r["pin"], r["target"]]]:
                    if pin in pins:
                        if want.setdefault((pop, target), r["prompt_id"]) != r["prompt_id"]:
                            raise HammerError(f"{sf}: {pop} {target} occurs under two prompts")
            if files is not None:
                files.append(str(sf))
            for pop in sorted({p for p, _ in want}):
                pf = prompts / pop / f"{cond}.jsonl"
                if files is not None:
                    files.append(str(pf))
                for r in C.read_jsonl(pf):
                    pid = want.pop((pop, r["target"]), None)
                    if pid is None:
                        continue
                    if r["prompt_id"] != pid:
                        raise HammerError(f"{pf}: {r['target']} has prompt {r['prompt_id']}, the set says {pid}")
                    out.append(r)
            if want:
                raise HammerError(f"{sf}: {len(want)} occurrences have no record in their population's file, "
                                  f"e.g. {sorted(want)[:3]}")
        else:
            f = prompts / set_name / f"{cond}.jsonl"
            if not f.exists():
                raise HammerError(f"no prompt file for set {set_name!r} under {cond}: {sf} or {f}")
            if files is not None:
                files.append(str(f))
            out += [r for r in C.read_jsonl(f) if r["pin"] in pins]
    bad = sorted({r["pop"] for r in out if r["pop"] in REFUSED_POPS})
    if bad:
        raise HammerError(f"refused populations {bad}: " + "; ".join(REFUSED_POPS[p] for p in bad))
    return out


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def derived_profile(pin: str, budget: str, out: Path) -> tuple[Path, str]:
    """`<out>/hammer-profiles/<pin>-<budget>.json`: the checkout's arm profile, `request_limit_s` = the budget
    + LIMIT_MARGIN_S, messages captured, each cut re-run alone. Write-once (a different content refuses)."""
    base = json.loads((Path(PINS[pin]["scmd_bench"]) / PINS[pin]["profile"]).read_text("utf-8"))
    lim = BUDGETS[budget]["wall_s"] + LIMIT_MARGIN_S
    prof = {**base, "request_limit_s": lim, "capture_messages": True, "rerun_limited": True,
            "note": (f"X-094 {budget} budget at {PINS[pin]['tag']}: derived by tools/x094/hammer_jobs.py from "
                     f"{PINS[pin]['scmd_bench']}/{PINS[pin]['profile']}; request_limit_s = "
                     f"{BUDGETS[budget]['wall_s']} s + {LIMIT_MARGIN_S} s")}
    p = out / "hammer-profiles" / f"{pin}-{budget}.json"
    text = json.dumps(prof, indent=1, sort_keys=True) + "\n"
    if p.exists() and p.read_text("utf-8") != text:
        raise HammerError(f"{p} exists with another content; profiles are write-once")
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        p.write_text(text, "utf-8")
    return p, _sha(p)


# ── H-BASE's names: the ones that exist where the target is checked ──────────────────────────────────

def _setup_imports(root: Path, module: str) -> set[str]:
    """`module`'s import closure in the Lake workspace `root` (the keys of its setup file's `importArts`,
    which lists every transitive import), read from whichever package built it."""
    man = json.loads((root / "lake-manifest.json").read_text("utf-8"))
    pdir = man.get("packagesDir", ".lake/packages")
    dirs = [root / (p.get("dir") or f"{pdir}/{p['name']}") for p in man.get("packages", [])] + [root]
    rel = Path(*module.split("."))
    for d in dirs:
        f = d / ".lake" / "build" / "ir" / f"{rel}.setup.json"
        if f.exists():
            return set(json.loads(f.read_text("utf-8")).get("importArts", {}))
    raise HammerError(f"{root}: no Lake setup file for {module}")


def _const_facts(release: Path, ids: set[int]) -> dict[int, dict]:
    """`module`, `range`, `name` and `is_reserved` of the release constants `ids` (`constants.jsonl` line i
    holds constant i), and for each RESERVED one (an equation lemma or `eq_def`: realized on demand, recorded
    in the module that first asked for it, with no range) and each one with NO RANGE (an auxiliary:
    `_proof_N`, `_auto_N`, `match_N`) its `parent`, the constant named by its name's prefix (`names.jsonl`:
    `[parent, kind, part]`, id = line + 1), or None."""
    out: dict[int, dict] = {}
    with open(release / "constants.jsonl", "rb") as fh:
        for i, line in enumerate(fh):
            if i in ids:
                o = json.loads(line)
                if o["id"] != i:
                    raise HammerError(f"{release}: line {i} holds constant {o['id']}")
                out[i] = {"module": o["module"], "range": o.get("range"), "name": o.get("name"),
                          "is_reserved": bool(o.get("is_reserved"))}
    missing = ids - set(out)
    if missing:
        raise HammerError(f"{release}: no constants {sorted(missing)[:5]}")
    reserved = {c: f["name"] for c, f in out.items() if f["is_reserved"] or not f["range"]}
    if reserved:
        lines = {n - 1: c for c, n in reserved.items()}
        pname: dict[int, int] = {}
        with open(release / "names.jsonl", "rb") as fh:
            for i, line in enumerate(fh):
                if i in lines:
                    pname[lines[i]] = int(json.loads(line)[0])
        by_name: dict[int, int] = {}
        want = set(pname.values())
        nm = re.compile(rb'"name":\s*([0-9]+)\s*[,}]')
        with open(release / "constants.jsonl", "rb") as fh:
            for i, line in enumerate(fh):
                m = nm.search(line)
                if m and int(m.group(1)) in want:
                    by_name[int(m.group(1))] = i
        parents = {c: by_name.get(pn) for c, pn in pname.items()}
        more = {x for x in parents.values() if x is not None} - set(out)
        if more:
            out.update(_const_facts(release, more))
        for c in reserved:
            out[c]["parent"] = parents.get(c)
    return out


#: `Scope.why`'s answers for a name that exists where the target is checked
IN_ENV = frozenset({"closure", "extra", "core", "above", "aux_above", "reserved"})


class Scope:
    """Which BASE names exist in the environment `rowcheck` checks a target in: the target module's header
    closure (its Lake setup's `importArts`), the profile's extra imports' closure (as scmd-bench resolves it),
    the toolchain's core, and the module's own declarations ABOVE the target (`range` start before the
    target's: the check runs in the state just before the declaration).

    WHY (measured on the pilot, 2026-10-29). BASE's distractors are drawn without regard to the target's
    imports (v5e pilot: 460 of 1,601 slots outside the closure; 25 of 25 targets hold one). Hammer v4.33.0
    resolves every user premise in `autoPremiseEligible` with no `try` and throws `Unknown constant`, so an
    all-BASE call fails before any backend runs (v5e H-BASE 0/25, every message an unknown constant);
    v4.34.0 catches it there and in grind's filter, but still hands the name to Aesop. `env` gives both tags
    the names a Lean user could write at that point; `all` is the pre-registered literal list."""

    def __init__(self, pin: str, records: Sequence[Mapping[str, Any]], *, workspace: str | None = None,
                 release: str | None = None, extra_closure: set[str] | None = None):
        self.pin = pin
        ws = Path(workspace or WORKSPACES[pin])
        ids = {int(r["c"]) for r in records} | {int(b["c"]) for r in records for b in r.get("base") or ()}
        self.facts = _const_facts(Path(release or PINS[pin]["release"]), ids)
        self.extra = set(extra_closure) if extra_closure is not None else self._extra_closure(pin)
        self.closures: dict[str, set[str]] = {}
        self.ws = ws

    @staticmethod
    def _extra_closure(pin: str) -> set[str]:
        prof = json.loads((Path(PINS[pin]["scmd_bench"]) / PINS[pin]["profile"]).read_text("utf-8"))
        sib = Path(prof["extra_workspace"])
        out: set[str] = set()
        for m in prof["extra_imports"]:
            out |= _setup_imports(sib, m) | {m}
        return out

    def closure(self, module: str) -> set[str]:
        if module not in self.closures:
            self.closures[module] = _setup_imports(self.ws, module)
        return self.closures[module]

    def why(self, rec: Mapping[str, Any], b: Mapping[str, Any]) -> str:
        """`closure` / `extra` / `core` / `above` / `aux_above` / `reserved` (in the environment), `below` /
        `outside` / `reserved_out` (not). A reserved name (an equation lemma) is realized on demand wherever
        its definition is visible, and a rangeless auxiliary of the target's own module exists once its
        parent does: each is in the environment exactly when its `parent` is."""
        f = self.facts[int(b["c"])]
        if f.get("is_reserved"):
            par = f.get("parent")
            if par is None:
                return "reserved_out"
            return "reserved" if self.why(rec, {"c": par}) in IN_ENV else "reserved_out"
        m = f["module"]
        if m == rec["module"]:
            if not f["range"]:
                # an auxiliary of the module's own (`_proof_N`, `_auto_N`, `match_N`): there when its parent is
                par = f.get("parent")
                return "aux_above" if par is not None and self.why(rec, {"c": par}) in IN_ENV else "below"
            t = self.facts[int(rec["c"])]["range"]
            return "above" if t and tuple(f["range"][:2]) < tuple(t[:2]) else "below"
        if m in self.closure(rec["module"]):
            return "closure"
        if m.split(".", 1)[0] in CORE_ROOTS:
            return "core"
        if m in self.extra:
            return "extra"
        return "outside"

    def given(self, rec: Mapping[str, Any]) -> tuple[list[str], dict[str, Any]]:
        """The BASE names (BASE order) in the target's environment, and the record of what was dropped."""
        kept, dropped, why = [], [], Counter()
        for b in rec["base"]:
            w = self.why(rec, b)
            why[w] += 1
            (kept if w in IN_ENV else dropped).append(b)
        return [b["name"] for b in kept], {
            "rule": "env", "n_base": len(rec["base"]), "n_given": len(kept), "why": dict(sorted(why.items())),
            "dropped": [b["name"] for b in dropped],
            "gold_dropped": [b["name"] for b in dropped if b.get("tier") == "gold"]}


def verify_argv(pin: str, job: Path, cond: str, profile: Path, *, jobs: int = 4, python: str = PY) -> list[str]:
    """The exact `v5e-verify` command: the patched oracle checkout and its spec, the profile in the
    environment, NVMe TMPDIR, CPUs 16-31, a capped scope around the driver (the workers have their own),
    the family's caps (`FAMILY_CAPS`; p2m 64 GB at --jobs 1 by D6), the launcher's packing, the rule."""
    from scmd.lean.v5e_verify import FAMILY_CAPS
    pop = job.parent.name
    fam = pop.split("_", 1)[1] if pop.startswith("v6b_") else "mathlib"
    c, h, s = FAMILY_CAPS[fam]
    if fam == "p2m":
        jobs = 1
    p = PINS[pin]
    return ["systemd-run", "--user", "--scope", "--quiet", "-p", "MemoryMax=16G", "-p", "MemorySwapMax=0",
            "taskset", "-c", CPUS, "/usr/bin/env", "PYTHONNOUSERSITE=1", f"TMPDIR={TMPDIR}",
            f"SCMDB_ORACLE_PROFILE={profile}",
            python, "-m", "scmd.eval.cli", "v5e-verify", "--release", p["release"], "--scmd-bench", p["scmd_bench"],
            "--spec", f"{p['scmd_bench']}/{p['spec']}", "--python", BENCH_PYTHON, "--cap-gb", str(c),
            "--heavy-cap-gb", str(h), "--slice-cap-gb", str(s), "--jobs", str(jobs), *PACKING,
            "--citations", "off" if cond == "OPEN" else "on", "--draws", str(job),
            "--out", str(job) + ".verdicts.jsonl"]


def _write_jobs(records: Sequence[Mapping[str, Any]], gens: Sequence[Mapping[str, Any]], out: Path,
                pins_doc: Mapping[str, Any], inputs: Mapping[str, Any]) -> dict[tuple, dict]:
    """`to_job`'s planner and writer, ONE PIN AT A TIME: a prompt shared across pins (an OPEN statement
    identical at v5e and v6b) gets each pin's own candidate, never one pin's options at the other."""
    written: dict[tuple, dict] = {}
    by_pin: dict[str, list] = defaultdict(list)
    for r in records:
        by_pin[r["pin"]].append(r)
    for pin, recs in sorted(by_pin.items()):
        ids = {r["prompt_id"] for r in recs}
        prompts = TJ.index_prompts(recs)
        mine = [g for g in gens if g["prompt_id"] in ids and g["meta"].get("pin", pin) == pin]
        draws, extracts, _n = TJ.plan_jobs(prompts, mine, pins=pins_doc)
        for (a, pop, cond), ds in sorted(draws.items()):
            man = TJ.job_manifest(a, pop, cond, ds, extracts[(a, pop, cond)], pin=pins_doc[pin],
                                  inputs={**inputs, "pin": pin})
            TJ.write_job(out / a / pop / cond, ds, extracts[(a, pop, cond)], manifest=man)
            written[(a, pop, cond)] = {"pin": pin, "n_targets": man["n_targets"], "n_candidates": man["n_candidates"],
                                       "decode_errors": man["decode_errors"], "dir": str(out / a / pop / cond)}
    return written


def build(*, set_name: str, pins: Sequence[str], budget: str, arms: Sequence[str], prompts: Path = PROMPTS,
          out: Path = JOBS, jobs: int = 4, python: str = PY, base_scope: str = "env",
          scopes: Mapping[str, Scope] | None = None) -> dict[str, Any]:
    """Every (arm, pin, population) job of a set at a budget, its gold control, the derived profiles and the
    verify commands (`<out>/commands-<set>-<budget>.json`). H-BASE's list follows `base_scope` (`Scope`);
    under `env` each job gets `<job>.base_scope.jsonl`, one line per target: what was given, what dropped."""
    if budget not in BUDGETS:
        raise HammerError(f"budget {budget!r}: one of {sorted(BUDGETS)}")
    if base_scope not in BASE_SCOPES:
        raise HammerError(f"base_scope {base_scope!r}: one of {BASE_SCOPES}")
    if budget == "paper" and set_name not in ("headline", "pilot"):
        raise HammerError("the paper budget runs on the headline set only (pre-registration)")
    pins_doc = TJ.load_pins(prompts)
    plan: list[dict] = []
    for arm in arms:
        cond = ARMS[arm]
        files: list[str] = []
        recs = load_records(prompts, set_name, [cond], pins, files)
        label = arm_label(arm, budget)
        gens, golds, seen = [], [], set()
        scoped = arm == "H-BASE" and base_scope == "env"
        if scoped:
            scopes = dict(scopes or {})
            for pin in sorted({r["pin"] for r in recs} - set(scopes)):
                scopes[pin] = Scope(pin, [r for r in recs if r["pin"] == pin])
        scope_rows: dict[tuple[str, str], dict] = {}
        for r in recs:
            key = (r["pin"], r["prompt_id"])
            if key in seen:
                continue
            seen.add(key)
            names = None
            if scoped:
                names, info = scopes[r["pin"]].given(r)
                scope_rows[key] = {"target": r["target"], "prompt_id": r["prompt_id"], "pop": r["pop"], **info}
                if not names:
                    raise HammerError(f"{r['target']}: no BASE name is in the target's environment ({info})")
            gens.append(generation(label, r, candidate(arm, r, budget, names),
                                   rule=f"hammer_jobs.candidate {arm} {budget} base_scope={base_scope if arm == 'H-BASE' else '-'}"))
            golds.append(gold_generation(label + ".gold", r))
        inputs = {"prompt_files": {f: _sha(Path(f)) for f in sorted(set(files))}, "set": set_name, "budget": budget,
                  "hammer": {"arm": arm, "budget_wall_s": BUDGETS[budget]["wall_s"],
                             "template": candidate(arm, {"pin": "v6b", "base": [{"name": "b1"}], "target": "-"},
                                                   budget).replace("b1", "b1, …, bK"),
                             **({"base_scope": base_scope} if arm == "H-BASE" else {})}}
        arm_jobs = _write_jobs(recs, gens, out, pins_doc, inputs)
        gold_jobs = _write_jobs(recs, golds, out, pins_doc, {**inputs, "gold_control_of": label})
        for (a, pop, cnd), info in sorted(arm_jobs.items()):
            pin = info["pin"]
            prof, psha = derived_profile(pin, budget, out)
            job = Path(info["dir"])
            gjob = Path(gold_jobs[(a + ".gold", pop, cnd)]["dir"])
            scope_doc = None
            if scoped:
                rows = [v for (pn, _), v in sorted(scope_rows.items(), key=lambda kv: kv[1]["target"])
                        if pn == pin and v["pop"] == pop]
                sf = Path(str(job) + ".base_scope.jsonl")
                sf.write_text("".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in rows), "utf-8")
                why = Counter()
                for x in rows:
                    why.update(x["why"])
                scope_doc = {"rule": "env", "file": str(sf), "sha256": _sha(sf), "n_targets": len(rows),
                             "n_base": sum(x["n_base"] for x in rows), "n_given": sum(x["n_given"] for x in rows),
                             "n_targets_dropping": sum(1 for x in rows if x["dropped"]),
                             "n_gold_dropped": sum(len(x["gold_dropped"]) for x in rows), "why": dict(sorted(why.items()))}
            plan.append({"id": f"{a}-{pop}-{cnd}".replace(".", "_"), "arm": arm, "label": a, "budget": budget,
                         "pin": pin, "pop": pop, "cond": cnd, "n_targets": info["n_targets"],
                         "decode_errors": info["decode_errors"], "server": PINS[pin]["tag"] if arm == "H-OPEN" else None,
                         "base_scope": (scope_doc or {"rule": "all"}) if arm == "H-BASE" else None,
                         "profile": str(prof), "profile_sha256": psha,
                         "request_limit_s": BUDGETS[budget]["wall_s"] + LIMIT_MARGIN_S,
                         "job": str(job), "verdicts": str(job) + ".verdicts.jsonl",
                         "argv": verify_argv(pin, job, cnd, prof, jobs=jobs, python=python),
                         "gold": {"job": str(gjob), "verdicts": str(gjob) + ".verdicts.jsonl",
                                  "n_targets": gold_jobs[(a + ".gold", pop, cnd)]["n_targets"],
                                  "argv": verify_argv(pin, gjob, cnd, prof, jobs=jobs, python=python)},
                         "trythis_argv": [python, "tools/x094/hammer_jobs.py", "trythis", "--job", str(job),
                                          "--prompts", str(prompts), "--profile", str(prof), "--jobs", str(jobs),
                                          "--verify"]})
    doc = {"format": "x094-hammer-commands/1", "set": set_name, "budget": budget, "pins": list(pins),
           "arms": list(arms), "base_scope": base_scope, "prompts": str(prompts), "out": str(out), "written_at":
               time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "server_sh": str(SERVER_SH), "jobs": plan}
    cf = out / f"commands-{set_name}-{budget}.json"
    cf.parent.mkdir(parents=True, exist_ok=True)
    cf.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", "utf-8")
    return doc


# ── "Try this" ────────────────────────────────────────────────────────────────────────────────────

_TRY = re.compile(r"^Try (?:this|these):", re.M)


def try_this_scripts(text: str) -> list[str]:
    """The tactic scripts of one "Try this:" / "Try these:" message as Lean renders them (each after an
    `[apply]` marker, its further lines indented under it), dedented; [] for any other message."""
    if not _TRY.match(text or ""):
        return []
    out = []
    for block in re.split(r"\n\s*\[apply\]", "\n" + text.split(":", 1)[1])[1:]:
        lines = block.split("\n")
        rest = lines[1:]
        ind = min((len(x) - len(x.lstrip()) for x in rest if x.strip()), default=0)
        s = "\n".join([lines[0].strip()] + [x[ind:] for x in rest]).rstrip()
        if s:
            out.append(s)
    return out


def script_candidate(script: str) -> str:
    return ":= by\n" + "\n".join("  " + x if x.strip() else x for x in script.split("\n"))


def trythis(job: Path, *, prompts: Path = PROMPTS, out: Path | None = None, jobs: int = 4,
            python: str = PY, profile: Path | None = None) -> dict[str, Any]:
    """R-5's "Try this" outcome: every script the arm's verify captured (`<job>.verdicts.jsonl.messages.jsonl`)
    as an ORDINARY candidate of the same target, through `to_job`, into `<out>/<label>.trythis/<pop>/<cond>`,
    with its `v5e-verify` command (the same profile and rule). A script holding `sorry` (Hammer prints
    `grind => sorry` for a call that failed) is an extraction failure that never reaches Lean, counted."""
    man = json.loads((job / "manifest.json").read_text("utf-8"))
    x = man["x094"]
    pin, pop, cond, label = x["pin"], x["pop"], x["cond"], x["arm"]
    side = Path(str(job) + ".verdicts.jsonl.messages.jsonl")
    if not side.exists():
        raise HammerError(f"{side}: no captured messages (the arm's verify did not run with capture_messages)")
    draws = {(d["target"], d["proof_sha"]): d for d in C.read_jsonl(job / "draws.jsonl")}
    pfiles = sorted(x.get("prompt_files") or {})
    recs = [r for f in pfiles for r in C.read_jsonl(f) if r["pin"] == pin and r["pop"] == pop and r["cond"] == cond]
    by_id = {r["prompt_id"]: r for r in recs}
    gens, n_scripts, n_rows = [], Counter(), 0
    for row in C.read_jsonl(side):
        d = draws.get((row["target"], row["proof_sha"]))
        if d is None:
            continue
        n_rows += 1
        scripts = [s for m in row.get("messages") or [] if m.get("severity") == "information"
                   for s in try_this_scripts(m.get("text", ""))]
        rec = by_id[d["prompt_id"]]
        for j, s in enumerate(scripts):
            gens.append(generation(label + ".trythis", rec, script_candidate(s), draw=j,
                                   rule="hammer_jobs.try_this_scripts", check=False))
            n_scripts["sorry" if re.search(r"\bsorry\b", s) else "ok"] += 1
    out = out or job.parents[2]
    if not gens:
        return {"job": None, "n_rows": n_rows, "scripts": dict(n_scripts)}
    pins_doc = TJ.load_pins(prompts)
    w = _write_jobs([by_id[g["prompt_id"]] for g in gens if g["draw"] == 0], gens, out, pins_doc,
                    {"prompt_files": x.get("prompt_files"), "trythis_of": str(job)})
    (key, info), = w.items()
    tjob = Path(info["dir"])
    return {"job": str(tjob), "n_rows": n_rows, "scripts": dict(n_scripts), "n_targets": info["n_targets"],
            "decode_errors": info["decode_errors"],
            "argv": verify_argv(pin, tjob, cond, profile, jobs=jobs, python=python) if profile else None}


# ── the runner: a self-bounded job, optionally with the premise server around it ────────────────────

def _tree_pids(root: int) -> list[int]:
    kids: dict[int, list[int]] = {}
    for p in Path("/proc").iterdir():
        if not p.name.isdigit():
            continue
        try:
            ppid = int((p / "stat").read_text().rsplit(")", 1)[1].split()[1])
        except (OSError, IndexError, ValueError):
            continue
        kids.setdefault(ppid, []).append(int(p.name))
    out, todo = [], [root]
    while todo:
        pid = todo.pop()
        out.append(pid)
        todo.extend(kids.get(pid, []))
    return out


def run_bounded(argv: Sequence[str], *, max_wall_s: float, stop_file: str | None = None,
                grace_s: float = 60.0, poll_s: float = 5.0) -> int:
    """Run `argv` in its own session; past `max_wall_s` (or when `stop_file` appears) SIGTERM then SIGKILL its
    WHOLE process tree (the scmdb workers live in sessions of their own, so a group signal would miss them).
    Returns the child's code, or 75 when it was stopped (the supervisor-orphan rule: the job bounds itself
    below its `timeout_s`, never leaving a live tree behind the supervisor's kill)."""
    p = subprocess.Popen(list(argv), start_new_session=True)
    t0 = time.time()
    while p.poll() is None:
        if time.time() - t0 > max_wall_s or (stop_file and Path(stop_file).exists()):
            pids = _tree_pids(p.pid)
            for sig in (signal.SIGTERM, signal.SIGKILL):
                for pid in pids:
                    try:
                        os.kill(pid, sig)
                    except ProcessLookupError:
                        pass
                deadline = time.time() + (grace_s if sig == signal.SIGTERM else 5)
                while time.time() < deadline and p.poll() is None:
                    time.sleep(1)
            p.wait()
            return 75
        time.sleep(poll_s)
    return int(p.returncode)


def run(argv: Sequence[str], *, max_wall_s: float, stop_file: str | None, server: str | None) -> int:
    """`run_bounded`, with the premise server of `server` (a Hammer tag) brought up and health-checked on
    /retrieve before, and brought down after, whatever happened."""
    if server:
        up = subprocess.run(["bash", str(SERVER_SH), "up", server], check=False)
        if up.returncode != 0:
            subprocess.run(["bash", str(SERVER_SH), "down", server], check=False)
            print(f"hammer_jobs run: the premise server {server} did not come up healthy", file=sys.stderr)
            return 3
    try:
        return run_bounded(argv, max_wall_s=max_wall_s, stop_file=stop_file)
    finally:
        if server:
            subprocess.run(["bash", str(SERVER_SH), "down", server], check=False)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--set", required=True, help="pilot | headline | all | a population key")
    b.add_argument("--pins", default="v5e,v6b")
    b.add_argument("--budget", default="primary", choices=sorted(BUDGETS))
    b.add_argument("--arms", default="H-OPEN,H-BASE")
    b.add_argument("--prompts", default=str(PROMPTS))
    b.add_argument("--out", default=str(JOBS))
    b.add_argument("--jobs", type=int, default=4)
    b.add_argument("--base-scope", default="env", choices=BASE_SCOPES,
                   help="H-BASE's list: the names in the target's environment (env) or every BASE name (all)")
    t = sub.add_parser("trythis")
    t.add_argument("--job", required=True)
    t.add_argument("--prompts", default=str(PROMPTS))
    t.add_argument("--out", default="")
    t.add_argument("--jobs", type=int, default=4)
    t.add_argument("--profile", default="", help="the arm's derived profile (the same environment and limit)")
    t.add_argument("--verify", action="store_true", help="run the re-verification's v5e-verify after writing it")
    r = sub.add_parser("run")
    r.add_argument("--max-wall-s", type=float, required=True)
    r.add_argument("--stop-file", default="")
    r.add_argument("--server", default="", help="a Hammer tag (v4.34.0 / v4.33.0): its premise server around the run")
    r.add_argument("argv", nargs=argparse.REMAINDER)
    a = ap.parse_args(argv)
    if a.cmd == "build":
        if a.set == "all":
            docs = []
            for pop in C.POPULATIONS:
                if pop in REFUSED_POPS or pop.split("_", 1)[0] not in a.pins.split(","):
                    continue
                docs.append(build(set_name=pop, pins=a.pins.split(","), budget=a.budget, arms=a.arms.split(","),
                                  prompts=Path(a.prompts), out=Path(a.out), jobs=a.jobs, base_scope=a.base_scope))
            print(json.dumps([{"set": d["set"], "jobs": len(d["jobs"])} for d in docs]))
            return 0
        doc = build(set_name=a.set, pins=a.pins.split(","), budget=a.budget, arms=a.arms.split(","),
                    prompts=Path(a.prompts), out=Path(a.out), jobs=a.jobs, base_scope=a.base_scope)
        print(json.dumps([{k: j[k] for k in ("id", "pin", "pop", "cond", "n_targets", "decode_errors")}
                          for j in doc["jobs"]], indent=1))
        return 0
    if a.cmd == "trythis":
        if a.verify and not a.profile:
            raise SystemExit("trythis --verify needs --profile: the re-check runs in the arm's own environment")
        res = trythis(Path(a.job), prompts=Path(a.prompts), out=Path(a.out) if a.out else None, jobs=a.jobs,
                      profile=Path(a.profile) if a.profile else None)
        print(json.dumps({k: v for k, v in res.items() if k != "argv"}))
        if a.verify and res.get("argv"):
            return subprocess.run(res["argv"], check=False).returncode
        return 0
    cmd = a.argv[1:] if a.argv[:1] == ["--"] else a.argv
    return run(cmd, max_wall_s=a.max_wall_s, stop_file=a.stop_file or None, server=a.server or None)


if __name__ == "__main__":
    raise SystemExit(main())
