"""X-095 WP-X5: the `claude -p` driver for the Claude arms (Hk, Sn, Op, Hk-ANON). NOT A GATED MEASUREMENT.

    python tools/x094/claude_cli.py run   --arm Hk --prompts <prompt-set.jsonl> --set-name <name> [--pilot]
    python tools/x094/claude_cli.py smoke --arm Sn          # ONE call on a toy statement, never test data
    python tools/x094/claude_cli.py status                  # the accounts' STOPPED markers

ALWAYS UNDER `tools/run_until.py` (doc §8 X5), which kills the process GROUP on its deadline/STOP file.
Each call below is its own session again, killed as a group on its own timeout; because run_until's
killpg cannot reach those sessions, the driver's SIGTERM/SIGINT handler kills every call in flight (by its
registry of live process groups) before exiting 75:

    PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd-t211/bin/python tools/run_until.py \\
        --deadline 2026-11-01T06:00:00Z --stop-file /data/scmd/pm/x095-Hk-pilot50.STOP -- \\
        env PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd-t211/bin/python tools/x094/claude_cli.py run \\
        --arm Hk --prompts /data/scmd/data/x094/prompts/pilot50.jsonl --set-name pilot50 --pilot

THE CALL is the pre-registered one (tests/fixtures/x094_prereg.json api_block.settings; doc §5.4), one
process per sample:

    claude -p <user> --model <alias> --effort medium --system-prompt <system> --tools "" --strict-mcp-config
        --disable-slash-commands --setting-sources "" --no-session-persistence --output-format json

- cwd: an EMPTY directory outside /home/maxbrain (default /data/scmd/scratch/x094/claude-cwd): CLAUDE.md
  discovery walks up from the cwd and /home/maxbrain/CLAUDE.md exists. Refused if the directory holds
  anything or any ancestor holds a CLAUDE.md or a .claude/.
- env: a MINIMAL environment (HOME, PATH, locale, proxy/TLS variables if set) — this process may itself run
  under Claude Code, whose CLAUDE_* variables must not reach the child — plus
  CLAUDE_CODE_MAX_OUTPUT_TOKENS=32000 and DISABLE_AUTOUPDATER=1 (the CLI version must not move mid-arm;
  it is recorded). The ACCOUNT is chosen by CLAUDE_CONFIG_DIR: "default" = the variable ABSENT (setting
  it to ~/.claude makes the CLI look for ~/.claude/.claude.json and fail), "main" =
  /home/maxbrain/.claude-main. Prereg: Hk, Op, Hk-ANON on default; Sn on main.
- `--model` is always explicit (the default account's settings.json pins claude-haiku-4-5). The served
  model is read from the JSON's `modelUsage` keys; a sample served by any model other than the alias's
  (haiku -> claude-haiku-5-5, sonnet -> claude-sonnet-5-5, opus -> claude-opus-5-5) is FLAGGED and not
  counted (U-4), and stays to do; `--max-wrong-model` such samples stop the run (exit 4: the alias moved).
- User message = `contract.render_lean_file(rec)`, unchanged; system prompt = the condition's
  (`templates.CLAUDE_OPEN` / `CLAUDE_BASE`). A user text over 100 kB (argv limit 128 kB) or one starting with
  '-' goes on stdin instead, recorded as `prompt_via`.

RATE LIMITS. The account's first rate-limit signal — JSON `api_error_status` 429, or `is_error` with a
usage/rate-limit message, or the CLI failing with such text on stdout/stderr — STOPS the account: no new
call starts, in-flight calls finish and are recorded, `STOPPED.<account>.json` is written (in the state
dir, shared by every arm on that account, and copied into the set's directory) with the time and any reset
time the message reports, and the process exits 75 (run_until's "resume later"). A later start on that
account is refused (exit 75) until the reported reset, or 60 min after the stop when none was reported
(D1). Concurrency is per ACCOUNT across processes: a call holds one of `--concurrency` flock'd slot files
under the state dir (default 4, hard max 8).

OUTPUT: /data/scmd/data/x094/gen/<arm>/<set-name>/
    manifest.json        the U-4 fields; a resumed run that differs is refused
    gen-<run>.jsonl      GENERATION records, appended one per finished call (a torn last line is ignored)
    aux/errors-<run>.jsonl, aux/flagged-<run>.jsonl   failed and wrong-model calls: NOT counted, re-tried
    DONE.json            when every (prompt_id, draw) of the whole set is recorded
Resumable by (arm, prompt_id, draw). A refusal (`stop_reason` "refusal" or `safety_stops` > 0) is a
GENERATION record — a counted failure — and is never retried (U-7). Exit: 0 all done; 2 items remain
(errors to resubmit); 4 wrong-model guard; 75 rate-limited, account stopped, or `--max-wall-s` reached (no
call starts after it; in-flight calls finish; the queue's own bound below its `timeout_s`, see
make_queues.py).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import fcntl
import hashlib
import importlib.util
import json
import os
import re
import signal
import statistics
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PREREG = REPO / "tests" / "fixtures" / "x094_prereg.json"
GEN_ROOT = Path("/data/scmd/data/x094/gen")
STATE_DIR = Path("/data/scmd/scratch/x094/claude-state")
CWD = Path("/data/scmd/scratch/x094/claude-cwd")
SMOKE_ROOT = Path("/data/scmd/scratch/x094/smoke")


def _load(name: str, path: Path) -> Any:
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod                    # dataclasses resolve postponed annotations through sys.modules
    spec.loader.exec_module(mod)
    return mod


C = _load("x094_contract", HERE / "contract.py")
T = _load("x094_templates", HERE / "templates.py")

EXPECTED = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"}
ACCOUNTS: dict[str, str | None] = {"default": None, "main": "/home/maxbrain/.claude-main"}
EFFORT = "medium"
MAX_OUTPUT_TOKENS = "32000"
HARD_MAX_CONCURRENCY = 8
ARGV_MAX_BYTES = 100_000
RESUME_DEFAULT_S = 3600
EX_ALL_DONE, EX_REMAINING, EX_WRONG_MODEL, EX_STOPPED = 0, 2, 4, 75
#: variables copied from this process into the child, when set; nothing else is
ENV_PASS = ("HOME", "PATH", "USER", "LOGNAME", "LANG", "LC_ALL", "LC_CTYPE", "TZ", "TMPDIR", "SSL_CERT_FILE",
            "SSL_CERT_DIR", "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY", "https_proxy", "http_proxy", "no_proxy")

RATE_RE = re.compile(r"rate[ _-]?limit|usage limit|limit reached|hit your (?:usage |session |weekly )?limit|"
                     r"too many requests|\b429\b|weekly limit|5-hour limit|out of (?:extra )?usage", re.I)


# ══ arm, env, cwd ══════════════════════════════════════════════════════════════════════════════════
def load_prereg(path: Path = PREREG) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def arm_spec(prereg: dict[str, Any], arm: str) -> dict[str, Any]:
    arms = {a["id"]: a for a in prereg["arms"]}
    a = arms.get(arm)
    if not a or not a.get("api"):
        raise SystemExit(f"{arm!r} is not a Claude arm of the pre-registration "
                         f"({sorted(k for k, v in arms.items() if v.get('api'))})")
    alias = a["alias"]
    if EXPECTED.get(alias) != a["model"]:
        raise SystemExit(f"{arm}: alias {alias!r} expects {EXPECTED.get(alias)!r}, prereg says {a['model']!r}")
    account = a.get("account") or prereg["api_block"]["settled"]["accounts"][arm]
    if account != prereg["api_block"]["settled"]["accounts"].get(arm, account) or account not in ACCOUNTS:
        raise SystemExit(f"{arm}: account {account!r} disagrees with api_block.settled.accounts")
    return {**a, "account": account}


def child_env(account: str, base: dict[str, str] | None = None) -> dict[str, str]:
    base = dict(os.environ if base is None else base)
    env = {k: base[k] for k in ENV_PASS if k in base}
    env["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] = MAX_OUTPUT_TOKENS
    env["DISABLE_AUTOUPDATER"] = "1"
    cfg = ACCOUNTS[account]
    if cfg is not None:
        env["CLAUDE_CONFIG_DIR"] = cfg
    return env


def check_cwd(cwd: Path, home: Path | None = None) -> None:
    cwd = cwd.resolve()
    home = (home or Path.home()).resolve()
    if cwd == home or home in cwd.parents:
        raise SystemExit(f"cwd {cwd} is under {home}: CLAUDE.md discovery would read the project's files")
    if any(cwd.iterdir()):
        raise SystemExit(f"cwd {cwd} is not empty")
    for d in (cwd, *cwd.parents):
        for name in ("CLAUDE.md", "CLAUDE.local.md", ".claude"):
            if (d / name).exists():
                raise SystemExit(f"{d / name} exists above the cwd: CLAUDE.md/settings discovery would read it")


def argv_for(claude_bin: str, alias: str, system: str, user: str) -> tuple[list[str], str | None, str]:
    """(argv, stdin text or None, prompt_via)."""
    flags = ["--model", alias, "--effort", EFFORT, "--system-prompt", system, "--tools", "", "--strict-mcp-config",
             "--disable-slash-commands", "--setting-sources", "", "--no-session-persistence",
             "--output-format", "json"]
    if len(user.encode()) > ARGV_MAX_BYTES or user.startswith("-"):
        return [claude_bin, "-p", *flags], user, "stdin"
    return [claude_bin, "-p", user, *flags], None, "argv"


# ══ one call ═══════════════════════════════════════════════════════════════════════════════════════
@dataclass
class Raw:
    rc: int | None
    stdout: str
    stderr: str
    wall_s: float
    timed_out: bool
    prompt_via: str


#: process groups of the calls in flight. Each call is its own session, so run_until's killpg of THIS
#: process's group does not reach them; the SIGTERM handler `run` installs kills them by this registry.
_LIVE: set[int] = set()
_LIVE_LOCK = threading.Lock()
_TERMINATING = threading.Event()


def call_once(argv: list[str], stdin: str | None, prompt_via: str, *, cwd: Path, env: dict[str, str],
              timeout_s: float) -> Raw:
    t0 = time.time()
    p = subprocess.Popen(argv, cwd=str(cwd), env=env, stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    with _LIVE_LOCK:
        _LIVE.add(p.pid)
    if _TERMINATING.is_set():                        # started in the instant the handler ran: kill it too
        _killpg(p.pid, signal.SIGTERM)
    timed_out = False
    try:
        out, err = p.communicate(stdin, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        timed_out = True
        _killpg(p.pid, signal.SIGTERM)
        try:
            out, err = p.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            _killpg(p.pid, signal.SIGKILL)
            out, err = p.communicate()
    finally:
        with _LIVE_LOCK:
            _LIVE.discard(p.pid)
    return Raw(p.returncode, out or "", err or "", time.time() - t0, timed_out, prompt_via)


def kill_live(sig: int = signal.SIGTERM) -> int:
    with _LIVE_LOCK:
        pids = list(_LIVE)
    for pid in pids:
        _killpg(pid, sig)
    return len(pids)


class Terminated(Exception):
    """Raised by `run`'s SIGTERM/SIGINT handler (run_until's deadline or STOP file)."""


def _killpg(pid: int, sig: int) -> None:
    try:
        os.killpg(pid, sig)
    except ProcessLookupError:
        pass


def _json_result(stdout: str) -> dict[str, Any] | None:
    s = stdout.strip()
    if not s:
        return None
    try:
        j = json.loads(s)
        return j if isinstance(j, dict) else None
    except json.JSONDecodeError:
        pass
    for line in reversed(s.splitlines()):                  # tolerate a stray line before the result object
        try:
            j = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(j, dict) and j.get("type") == "result":
            return j
    return None


def parse_reset(text: str) -> tuple[str | None, float | None]:
    """A reset time from a limit message: `...|<epoch>` (older CLI), an ISO stamp, or `resets <raw>`."""
    m = re.search(r"\|\s*(\d{10})\b", text)
    if m:
        return m.group(0).strip("| "), float(m.group(1))
    m = re.search(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})", text)
    if m:
        try:
            return m.group(0), dt.datetime.fromisoformat(m.group(0).replace("Z", "+00:00")).timestamp()
        except ValueError:
            return m.group(0), None
    m = re.search(r"resets?\s+(?:at\s+)?([^\n.·|]{1,60})", text, re.I)
    if m:
        return m.group(1).strip(), None
    return None, None


def _model_ok(key: str, expected: str) -> bool:
    return re.fullmatch(re.escape(expected) + r"(?:-\d{8})?", key) is not None


@dataclass
class Outcome:
    kind: str                       # ok | refusal | wrong_model | rate_limit | error | timeout
    record: dict[str, Any] | None   # the GENERATION record (ok / refusal / wrong_model)
    detail: dict[str, Any] = field(default_factory=dict)


def classify(raw: Raw, *, arm: str, prompt_id: str, draw: int, alias: str, expected: str,
             meta_common: dict[str, Any]) -> Outcome:
    base = {"prompt_id": prompt_id, "draw": draw, "rc": raw.rc, "wall_s": round(raw.wall_s, 3),
            "stderr_tail": raw.stderr[-2000:], "stdout_tail": raw.stdout[-2000:]}
    if raw.timed_out:
        return Outcome("timeout", None, base)
    j = _json_result(raw.stdout)
    if j is None:
        text = raw.stdout + "\n" + raw.stderr
        if RATE_RE.search(text):
            reset_raw, reset_epoch = parse_reset(text)
            return Outcome("rate_limit", None, {**base, "reset_raw": reset_raw, "reset_epoch": reset_epoch})
        return Outcome("error", None, {**base, "error": "no_json"})
    status = j.get("api_error_status")
    if status == 429 or (j.get("is_error") and RATE_RE.search(str(j.get("result", "")) + raw.stderr)):
        reset_raw, reset_epoch = parse_reset(str(j.get("result", "")) + "\n" + raw.stderr)
        return Outcome("rate_limit", None, {**base, "api_error_status": status, "result": j.get("result"),
                                            "reset_raw": reset_raw, "reset_epoch": reset_epoch})
    if j.get("is_error") or j.get("type") != "result":
        return Outcome("error", None, {**base, "error": "is_error", "api_error_status": status,
                                       "subtype": j.get("subtype"), "result": str(j.get("result", ""))[:2000]})
    usage = j.get("usage") or {}
    mu = j.get("modelUsage") or {}
    keys = sorted(mu)
    served_ok = bool(keys) and all(_model_ok(k, expected) for k in keys)
    stop = j.get("stop_reason")
    safety = j.get("safety_stops") or 0
    refusal = stop == "refusal" or bool(safety)
    meta = {
        **meta_common, "alias": alias, "expected_model": expected, "served_ok": served_ok,
        "is_error": bool(j.get("is_error")), "api_error_status": status, "safety_stops": safety,
        "refusal": refusal, "subtype": j.get("subtype"), "terminal_reason": j.get("terminal_reason"),
        "num_turns": j.get("num_turns"),
        "usage": {k: usage.get(k) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens",
                                            "output_tokens", "service_tier")},
        "thinking_tokens": (usage.get("output_tokens_details") or {}).get("thinking_tokens"),
        "model_usage": {k: {f: v.get(f) for f in ("inputTokens", "outputTokens", "thinkingTokens", "costUSD",
                                                 "maxOutputTokens", "contextWindow", "canonicalModel")}
                        for k, v in mu.items()},
        "duration_ms": j.get("duration_ms"), "duration_api_ms": j.get("duration_api_ms"),
        "total_cost_usd": j.get("total_cost_usd"), "prompt_via": raw.prompt_via, "rc": raw.rc,
    }
    rec = {"arm": arm, "prompt_id": prompt_id, "draw": draw, "reply": j.get("result") or "",
           "tokens_out": int(usage.get("output_tokens") or 0), "truncated": stop == "max_tokens",
           "stop_reason": stop, "model_served": ",".join(keys), "wall_s": round(raw.wall_s, 3), "meta": meta}
    assert tuple(rec) == C.GENERATION_FIELDS
    if not served_ok:
        return Outcome("wrong_model", rec, base)
    return Outcome("refusal" if refusal else "ok", rec, base)


# ══ account state: slots and STOPPED markers ═══════════════════════════════════════════════════════
class Slots:
    """Per-ACCOUNT concurrency across processes: a call holds one flock'd slot file of the first `cap`."""

    def __init__(self, state_dir: Path, account: str, cap: int):
        self.dir = state_dir / "slots" / account
        self.dir.mkdir(parents=True, exist_ok=True)
        self.cap = cap

    def acquire(self, stop: threading.Event | None = None) -> Any:
        while True:
            for i in range(self.cap):
                fh = open(self.dir / f"slot-{i}.lock", "a+")
                try:
                    fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    return fh
                except BlockingIOError:
                    fh.close()
            if stop is not None and stop.is_set():
                return None
            time.sleep(0.5)

    @staticmethod
    def release(fh: Any) -> None:
        if fh is not None:
            fcntl.flock(fh, fcntl.LOCK_UN)
            fh.close()


def stopped_path(state_dir: Path, account: str) -> Path:
    return state_dir / f"STOPPED.{account}.json"


def account_blocked(state_dir: Path, account: str, now: float | None = None) -> dict[str, Any] | None:
    """The account's STOPPED marker if it still binds; a marker whose window has passed is retired."""
    p = stopped_path(state_dir, account)
    if not p.is_file():
        return None
    m = json.loads(p.read_text(encoding="utf-8"))
    now = time.time() if now is None else now
    if now < float(m["resume_after"]):
        return m
    p.rename(p.with_name(f"{p.stem}.cleared-{int(now)}.json"))
    return None


def write_stopped(state_dir: Path, out: Path, account: str, arm: str, det: dict[str, Any]) -> dict[str, Any]:
    now = time.time()
    reset_epoch = det.get("reset_epoch")
    resume = reset_epoch if reset_epoch and reset_epoch > now else now + RESUME_DEFAULT_S
    m = {"account": account, "arm": arm, "stopped_at": now, "stopped_at_utc": _utc(now),
         "reset_raw": det.get("reset_raw"), "reset_epoch": reset_epoch, "resume_after": resume,
         "resume_after_utc": _utc(resume), "rule": "D1: resume after the reported reset, else 60 min",
         "signal": {k: det.get(k) for k in ("api_error_status", "result", "stderr_tail", "rc")}}
    for p in (stopped_path(state_dir, account), out / f"STOPPED.{account}.json"):
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name("." + p.name + ".tmp")
        tmp.write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, p)
    return m


def _utc(t: float) -> str:
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ══ records ════════════════════════════════════════════════════════════════════════════════════════
def read_records(path: Path) -> list[dict[str, Any]]:
    """JSONL with a torn final line tolerated (an append killed mid-write); a torn line elsewhere raises."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    out = []
    for i, ln in enumerate(lines):
        if not ln.strip():
            continue
        try:
            out.append(json.loads(ln))
        except json.JSONDecodeError:
            if i == len(lines) - 1:
                break
            raise
    return out


def done_keys(out: Path) -> set[tuple[str, int]]:
    return {(r["prompt_id"], int(r["draw"])) for p in sorted(out.glob("gen-*.jsonl")) for r in read_records(p)}


class Appender:
    """One JSON line per finished call, flushed and fsync'd: a killed run loses at most the line being
    written, which `read_records` tolerates. Opened on the first write, so a clean run leaves no empty
    error file behind."""

    def __init__(self, path: Path):
        self.path = path
        self.fh: Any = None

    def write(self, rec: dict[str, Any]) -> None:
        if self.fh is None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.fh = open(self.path, "a", encoding="utf-8")
        self.fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        self.fh.flush()
        os.fsync(self.fh.fileno())

    def close(self) -> None:
        if self.fh is not None:
            self.fh.close()
            self.fh = None


def claude_version(claude_bin: str, env: dict[str, str], cwd: Path) -> str:
    try:
        r = subprocess.run([claude_bin, "--version"], cwd=str(cwd), env=env, capture_output=True, text=True,
                           timeout=60)
        return r.stdout.strip() or r.stderr.strip()
    except Exception as exc:                                    # noqa: BLE001 — recorded
        return f"unknown ({exc})"


# ══ run ════════════════════════════════════════════════════════════════════════════════════════════
U4_KEYS = ("arm", "model", "alias", "account", "effort", "n", "phase", "templates", "set", "prompts_sha256",
           "max_output_tokens_env", "flags")


def run(a: argparse.Namespace, *, prereg: dict[str, Any] | None = None, n_override: int | None = None,
        log: Callable[[str], None] | None = None) -> int:
    log = log or (lambda s: print(s, file=sys.stderr, flush=True))
    prereg = prereg if prereg is not None else load_prereg()
    arm = arm_spec(prereg, a.arm)
    alias, account, expected = arm["alias"], arm["account"], arm["model"]
    if not 1 <= a.concurrency <= HARD_MAX_CONCURRENCY:
        raise SystemExit(f"--concurrency {a.concurrency}: 1..{HARD_MAX_CONCURRENCY} (D1: never above 8)")
    n = n_override or (int(prereg["pilot"]["n"]) if a.pilot else int(arm["n"]))
    phase = "smoke" if n_override else ("pilot" if a.pilot else "main")
    state_dir, cwd = Path(a.state_dir), Path(a.cwd)
    cwd.mkdir(parents=True, exist_ok=True)
    check_cwd(cwd, Path(a.home) if a.home else None)

    blocked = account_blocked(state_dir, account)
    if blocked:
        log(f"account {account!r} is STOPPED until {blocked['resume_after_utc']} ({blocked.get('reset_raw')}); "
            "not starting")
        return EX_STOPPED

    recs, dup = _load_prompts(Path(a.prompts))
    allowed = set(arm["conditions"]) | (set(prereg["pilot"]["conditions"]) if a.pilot else set())
    off = sorted({r["cond"] for r in recs} - allowed)
    if off:
        raise SystemExit(f"{a.prompts}: conditions {off} are not drawn by {a.arm} (allowed {sorted(allowed)})")
    sel = recs[: a.max_prompts] if a.max_prompts else recs
    out = Path(a.out_root) / a.arm / a.set_name
    out.mkdir(parents=True, exist_ok=True)
    done = done_keys(out)
    todo = [(r, d) for r in sel for d in range(n) if (r["prompt_id"], d) not in done]
    log(f"{a.arm} ({alias} on {account}): {len(sel)} prompts ({dup} duplicate ids dropped) x n={n}; "
        f"{len(sel) * n - len(todo)} recorded, {len(todo)} to call at concurrency {a.concurrency}")
    if not todo:
        _maybe_done(a, out, sel, n, log)
        return EX_ALL_DONE

    env = child_env(account)
    version = claude_version(a.claude_bin, env, cwd)
    # the templates build() actually picks, per record: a condition's default is not enough, because amendment 2's
    # OPEN record with a file prefix gets claude-x095-open/2 (the 2026-10-30 re-pilot's manifest said open/1 while
    # every record it wrote said open/2)
    used: dict[str, dict[str, str]] = {}
    for r in sel:
        b = T.build(a.arm, r)
        used.setdefault(r["cond"], {})[b.template_id] = b.template_sha
    templates = {c: [{"id": i, "sha": s} for i, s in sorted(v.items())] for c, v in sorted(used.items())}
    flags = argv_for("claude", alias, "<system>", "<user>")[0][3:]
    manifest = {"arm": a.arm, "model": expected, "alias": alias, "account": account, "effort": EFFORT, "n": n,
                "phase": phase, "templates": templates, "set": a.set_name, "prompts": str(Path(a.prompts).resolve()),
                "prompts_sha256": _sha256(Path(a.prompts)), "max_output_tokens_env": MAX_OUTPUT_TOKENS,
                "flags": flags, "claude_version": version, "cwd": str(cwd.resolve()),
                "env_keys": sorted(env), "created": _utc(time.time())}
    _check_or_write_manifest(out, manifest)

    run_id = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + f"-{os.getpid()}"
    gen = Appender(out / f"gen-{run_id}.jsonl")
    errs = Appender(out / "aux" / f"errors-{run_id}.jsonl")
    flagged = Appender(out / "aux" / f"flagged-{run_id}.jsonl")
    slots = Slots(state_dir, account, a.concurrency)
    stop = threading.Event()
    meta_common = {"account": account, "effort": EFFORT, "claude_version": version, "phase": phase,
                   "set": a.set_name, "max_output_tokens_env": int(MAX_OUTPUT_TOKENS), "cwd": str(cwd.resolve())}

    def task(rec: dict[str, Any], d: int) -> Outcome | None:
        fh = slots.acquire(stop)
        if fh is None:
            return None
        try:
            if stop.is_set():
                return None
            built = T.build(a.arm, rec)
            argv, stdin, via = argv_for(a.claude_bin, alias, built.system, built.user)
            raw = call_once(argv, stdin, via, cwd=cwd, env=env, timeout_s=a.timeout_s)
            return classify(raw, arm=a.arm, prompt_id=rec["prompt_id"], draw=d, alias=alias, expected=expected,
                            meta_common={**meta_common, **built.meta(), "cond": rec["cond"]})
        finally:
            Slots.release(fh)

    def on_term(signum: int, _frame: Any) -> None:
        stop.set()                                  # no task starts a call from here on
        _TERMINATING.set()
        kill_live(signal.SIGTERM)
        raise Terminated(signum)

    prev_handlers = {}
    if threading.current_thread() is threading.main_thread():
        for sig in (signal.SIGTERM, signal.SIGINT):
            prev_handlers[sig] = signal.signal(sig, on_term)
    try:
        return _drive(a, todo, task, stop, gen, errs, flagged, out, sel, n, state_dir, account, expected, run_id,
                      log)
    except Terminated:
        log("terminated (run_until deadline/STOP): in-flight calls killed as groups; the same argv resumes")
        kill_live(signal.SIGKILL)
        return EX_STOPPED
    finally:
        _TERMINATING.clear()
        for sig, h in prev_handlers.items():
            signal.signal(sig, h)
        for ap in (gen, errs, flagged):
            ap.close()


def _drive(a: argparse.Namespace, todo: list[tuple[dict[str, Any], int]], task: Callable[..., Any],
           stop: threading.Event, gen: Appender, errs: Appender, flagged: Appender, out: Path,
           sel: list[dict[str, Any]], n: int, state_dir: Path, account: str, expected: str, run_id: str,
           log: Callable[[str], None]) -> int:
    counts: dict[str, int] = {}
    walls: list[float] = []
    served: dict[str, int] = {}
    rate: dict[str, Any] | None = None
    wrong = 0
    walled = False
    it = iter(todo)
    t0 = time.time()
    with cf.ThreadPoolExecutor(max_workers=a.concurrency) as ex:
        inflight: set[cf.Future] = set()
        while True:
            if a.max_wall_s and not stop.is_set() and time.time() - t0 > a.max_wall_s:
                log(f"--max-wall-s {a.max_wall_s:g} reached: no new calls; finishing {len(inflight)} in flight")
                stop.set()
                walled = True
            while not stop.is_set() and len(inflight) < a.concurrency:
                nxt = next(it, None)
                if nxt is None:
                    break
                inflight.add(ex.submit(task, *nxt))
            if not inflight:
                break
            fin, inflight = cf.wait(inflight, return_when=cf.FIRST_COMPLETED)
            for f in fin:
                o = f.result()
                if o is None:
                    continue
                counts[o.kind] = counts.get(o.kind, 0) + 1
                if o.record is not None:
                    served[o.record["model_served"]] = served.get(o.record["model_served"], 0) + 1
                if o.kind in ("ok", "refusal"):
                    gen.write(o.record)
                    walls.append(o.record["wall_s"])
                elif o.kind == "wrong_model":
                    flagged.write({**o.record, "flag": "wrong_model"})
                    wrong += 1
                    if wrong >= a.max_wrong_model:
                        log(f"{wrong} samples served by {o.record['model_served']!r}, not {expected!r}: "
                            "the alias has moved — stopping")
                        stop.set()
                else:
                    errs.write({"kind": o.kind, "at": _utc(time.time()), **o.detail})
                    if o.kind == "rate_limit" and rate is None:
                        rate = o.detail
                        stop.set()
                        log(f"RATE LIMIT on account {account!r} ({o.detail.get('reset_raw')}): no new calls; "
                            f"finishing {len(inflight)} in flight")
            n_done = sum(counts.get(k, 0) for k in ("ok", "refusal"))
            if n_done and n_done % 50 == 0 and fin:
                log(f"{n_done}/{len(todo)} recorded, {time.time() - t0:.0f}s")
    for ap in (gen, errs, flagged):
        ap.close()

    summary = {"counts": counts, "served": served, "wall_s_median": _q(walls, 0.5), "wall_s_p95": _q(walls, 0.95),
               "elapsed_s": round(time.time() - t0, 1), "run_id": run_id}
    log(f"{a.arm}: {json.dumps(summary)}")
    (out / "aux").mkdir(exist_ok=True)
    (out / "aux" / f"summary-{run_id}.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    if rate is not None:
        m = write_stopped(state_dir, out, account, a.arm, rate)
        log(f"STOPPED.{account}.json written; resume after {m['resume_after_utc']}")
        return EX_STOPPED
    if wrong >= a.max_wrong_model:
        (out / "WRONG_MODEL.json").write_text(json.dumps({"expected": expected, "served": served,
                                                          "at": _utc(time.time())}, indent=1) + "\n")
        return EX_WRONG_MODEL
    _maybe_done(a, out, sel, n, log)
    left = sum(1 for r in sel for d in range(n) if (r["prompt_id"], d) not in done_keys(out))
    if left and walled:
        return EX_STOPPED
    return EX_ALL_DONE if not left else EX_REMAINING


def _q(xs: list[float], q: float) -> float | None:
    if not xs:
        return None
    s = sorted(xs)
    return round(s[min(len(s) - 1, int(q * len(s)))], 3) if q != 0.5 else round(statistics.median(s), 3)


def _maybe_done(a: argparse.Namespace, out: Path, sel: list[dict[str, Any]], n: int,
                log: Callable[[str], None]) -> None:
    if a.max_prompts or (out / "DONE.json").is_file():
        return
    keys = done_keys(out)
    if all((r["prompt_id"], d) in keys for r in sel for d in range(n)):
        tmp = out / ".DONE.json.tmp"
        tmp.write_text(json.dumps({"arm": a.arm, "set": a.set_name, "n_prompts": len(sel), "n": n,
                                   "n_records": len(keys), "finished_at": _utc(time.time())}, indent=1) + "\n")
        os.replace(tmp, out / "DONE.json")
        log(f"DONE: {out / 'DONE.json'}")


def _load_prompts(path: Path) -> tuple[list[dict[str, Any]], int]:
    seen: dict[str, dict[str, Any]] = {}
    dup = 0
    for rec in C.read_jsonl(path):
        C.validate_prompt(rec)
        if rec["prompt_id"] in seen:
            dup += 1
            continue
        seen[rec["prompt_id"]] = rec
    return list(seen.values()), dup


def _sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _check_or_write_manifest(out: Path, manifest: dict[str, Any]) -> None:
    p = out / "manifest.json"
    if p.is_file():
        old = json.loads(p.read_text(encoding="utf-8"))
        diff = {k: (old.get(k), manifest.get(k)) for k in U4_KEYS if old.get(k) != manifest.get(k)}
        if diff:
            raise SystemExit(f"{p}: this run differs from the one that started the set {diff} (U-4); use a new "
                             "--set-name")
        return
    tmp = out / ".manifest.json.tmp"
    tmp.write_text(json.dumps(manifest, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, p)


# ══ smoke: a toy statement, never test data ════════════════════════════════════════════════════════
def toy_record() -> dict[str, Any]:
    r = {"pop": "v5e_test1000", "pin": "v5e", "cond": "OPEN", "target": "toy", "c": 0, "module": "Toy",
         "family": "toy", "imports": ["Mathlib"], "preamble": "", "name": "toy",
         "statement": "(a b : Nat) : a + b = b + a", "base": [], "anon_map": {},
         "gold_proof": ":= Nat.add_comm a b", "strata": {"toy": True}}
    r["prompt_id"] = C.prompt_id(r)
    return r


def cmd_smoke(a: argparse.Namespace) -> int:
    if a.calls > 2:
        raise SystemExit("a smoke is at most 2 calls per account")
    root = Path(a.out_root)
    root.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    prompts = root / f"toy-{stamp}.jsonl"
    prompts.write_text(json.dumps(toy_record(), ensure_ascii=False) + "\n", encoding="utf-8")
    ns = argparse.Namespace(**{**vars(a), "prompts": str(prompts), "set_name": f"toy-{stamp}", "pilot": False,
                               "max_prompts": 0, "concurrency": 1})
    return run(ns, n_override=a.calls)


def cmd_status(a: argparse.Namespace) -> int:
    for acct in ACCOUNTS:
        p = stopped_path(Path(a.state_dir), acct)
        m = json.loads(p.read_text()) if p.is_file() else None
        print(f"{acct}: " + (f"STOPPED until {m['resume_after_utc']} ({m.get('reset_raw')})" if m else "free"))
    return 0


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("run", "smoke"):
        p = sub.add_parser(name)
        p.add_argument("--arm", required=True)
        p.add_argument("--out-root", default=str(GEN_ROOT if name == "run" else SMOKE_ROOT))
        p.add_argument("--state-dir", default=str(STATE_DIR))
        p.add_argument("--cwd", default=str(CWD))
        p.add_argument("--claude-bin", default="claude")
        p.add_argument("--timeout-s", type=float, default=900.0)
        p.add_argument("--max-wrong-model", type=int, default=3)
        p.add_argument("--home", default="", help="tests only: the home directory the cwd must lie outside")
        p.add_argument("--max-wall-s", type=float, default=0.0,
                       help="start no call after this many seconds; finish in flight; exit 75 (resumable)")
    r = sub.choices["run"]
    r.add_argument("--prompts", required=True)
    r.add_argument("--set-name", required=True)
    r.add_argument("--pilot", action="store_true")
    r.add_argument("--max-prompts", type=int, default=0)
    r.add_argument("--concurrency", type=int, default=4)
    sub.choices["smoke"].add_argument("--calls", type=int, default=1)
    s = sub.add_parser("status")
    s.add_argument("--state-dir", default=str(STATE_DIR))
    return ap


def main(argv: list[str] | None = None) -> int:
    a = parser().parse_args(argv)
    return {"run": run, "smoke": cmd_smoke, "status": cmd_status}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
