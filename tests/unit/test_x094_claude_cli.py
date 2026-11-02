"""X-095 WP-X5: the `claude -p` driver (tools/x094/claude_cli.py), against a FAKE `claude` on PATH.

No real `claude` is called and no network is touched. The fake prints canned JSON in the shape the real CLI
printed on node1 (Claude Code 2.1.302, 2026-10-29) and logs every invocation's argv, cwd and environment, so
what is held is the call itself:
- the pre-registered flags, an empty cwd outside the home directory, and a MINIMAL environment in which the
  account is chosen by CLAUDE_CONFIG_DIR — ABSENT for "default", ~/.claude-main for "main";
- the first rate-limit signal stops the account (exit 75, a STOPPED marker with the reset time) and a later
  start is refused until the window passes; the stopped items are resumed, not counted;
- a sample served by another model is flagged and not counted; a refusal is counted and never retried;
- a call that hangs is killed as a process GROUP at its timeout.
"""
from __future__ import annotations

import datetime
import importlib.util
import json
import os
import sys
import textwrap
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod                    # dataclasses resolve postponed annotations through sys.modules
    spec.loader.exec_module(mod)
    return mod


D = _load("x094_claude_cli", "tools/x094/claude_cli.py")
C = sys.modules["x094_contract"]
PREREG = D.load_prereg()

FAKE = r'''#!{python}
import json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[1:]
if argv == ["--version"]:
    print("2.1.302 (Claude Code)"); sys.exit(0)
prompt = argv[argv.index("-p") + 1] if argv[argv.index("-p") + 1:argv.index("-p") + 2] and not argv[argv.index("-p") + 1].startswith("--") else sys.stdin.read()
alias = argv[argv.index("--model") + 1]
with open(os.path.join(HERE, "calls.jsonl"), "a") as f:
    f.write(json.dumps({"argv": argv, "cwd": os.getcwd(), "env": dict(os.environ), "prompt": prompt}) + "\n")
model = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"}[alias]
def result(**kw):
    j = {"type": "result", "subtype": "success", "is_error": False, "api_error_status": None,
         "duration_ms": 1775, "duration_api_ms": 1754, "num_turns": 1, "stop_reason": "end_turn",
         "safety_stops": 0, "total_cost_usd": 0.000154, "terminal_reason": "completed",
         "result": "```lean\ntheorem toy (a b : Nat) : a + b = b + a := by\n  exact Nat.add_comm a b\n```",
         "usage": {"input_tokens": 2, "cache_creation_input_tokens": 639, "cache_read_input_tokens": 0,
                   "output_tokens": 52, "output_tokens_details": {"thinking_tokens": 0}, "service_tier": "standard"},
         "modelUsage": {model: {"inputTokens": 2, "outputTokens": 52, "costUSD": 0.000154,
                                "maxOutputTokens": 128000, "contextWindow": 1000000, "canonicalModel": model}}}
    j.update(kw)
    print(json.dumps(j))
if "RATE429" in prompt and os.path.exists(os.path.join(HERE, "ratelimit.on")):
    result(is_error=True, api_error_status=429, subtype="error",
           result="API Error: 429 rate_limit_error. Usage limit reached, resets 2099-01-01T05:00:00Z")
    sys.exit(1)
if "CLIERR" in prompt:
    print("Claude AI usage limit reached|1761800000", file=sys.stderr); sys.exit(1)
if "BOOM" in prompt:
    print("not json at all"); sys.exit(1)
if "SLEEP" in prompt:
    p = subprocess.Popen(["sleep", "60"])
    open(os.path.join(HERE, "sleep.pid"), "w").write(str(p.pid))
    p.wait(); sys.exit(0)
if "WRONGMODEL" in prompt:
    result(modelUsage={"claude-sonnet-5-5": {"outputTokens": 9}}); sys.exit(0)
if "REFUSE" in prompt:
    result(stop_reason="refusal", safety_stops=1, result=""); sys.exit(0)
if "LONGOUT" in prompt:
    result(stop_reason="max_tokens"); sys.exit(0)
result()
'''


@pytest.fixture
def fake(tmp_path, monkeypatch):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    exe = bin_dir / "claude"
    exe.write_text(FAKE.replace("{python}", sys.executable))
    exe.chmod(0o755)
    (bin_dir / "ratelimit.on").write_text("")
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("CLAUDECODE", "1")                    # as when the driver itself runs under Claude Code
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", "/should/not/leak")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-should-not-leak")
    return bin_dir


def calls(bin_dir: Path) -> list[dict]:
    p = bin_dir / "calls.jsonl"
    return [json.loads(x) for x in p.read_text().splitlines()] if p.is_file() else []


def _rec(i: int, cond: str = "OPEN", tag: str = "") -> dict:
    base = [] if cond == "OPEN" else [{"name": "Nat.add_comm", "render": "(n m : ℕ) : n + m = m + n", "kind": "gold"}]
    r = {"pop": "v5e_test1000", "pin": "v5e", "cond": cond, "target": f"T.t{i}{tag}", "c": i, "module": "M",
         "family": "mathlib", "imports": ["Mathlib"], "preamble": "", "name": f"T.t{i}{tag}",
         "statement": f"(x₀ : ℕ) : x₀ + {i} = {i} + x₀", "base": base, "anon_map": {},
         "gold_proof": ":= Nat.add_comm _ _", "strata": {}}
    r["prompt_id"] = C.prompt_id(r)
    return r


def _prompts(tmp: Path, recs: list[dict], name: str = "p.jsonl") -> Path:
    p = tmp / name
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")
    return p


def _run(tmp: Path, prompts: Path, arm: str = "Hk", *extra: str, n_override: int | None = None) -> int:
    cwd = tmp / "cwd"
    argv = ["run", "--arm", arm, "--prompts", str(prompts), "--set-name", "s", "--out-root", str(tmp / "gen"),
            "--state-dir", str(tmp / "state"), "--cwd", str(cwd), "--home", str(tmp / "home"), *extra]
    return D.run(D.parser().parse_args(argv), prereg=PREREG, log=lambda s: None, n_override=n_override)


def _gen(tmp: Path, arm: str = "Hk") -> list[dict]:
    out = tmp / "gen" / arm / "s"
    return [r for p in sorted(out.glob("gen-*.jsonl")) for r in D.read_records(p)]


def test_the_call_is_the_preregistered_one_in_a_clean_env_and_cwd(fake, tmp_path):
    recs = [_rec(0), _rec(1, "BASE")]
    assert _run(tmp_path, _prompts(tmp_path, recs), "Hk", "--pilot", "--concurrency", "2") == 0
    cs = [c for c in calls(fake) if c["argv"] != ["--version"]]
    assert len(cs) == 2 * 4
    for c in cs:
        a = c["argv"]
        assert a[0] == "-p" and a[2:] == ["--model", "haiku", "--effort", "medium", "--system-prompt", a[7],
                                          "--tools", "", "--strict-mcp-config", "--disable-slash-commands",
                                          "--setting-sources", "", "--no-session-persistence",
                                          "--output-format", "json"]
        assert Path(c["cwd"]) == (tmp_path / "cwd").resolve()
        env = c["env"]
        assert "CLAUDE_CONFIG_DIR" not in env                   # the default account: the variable ABSENT
        assert env["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] == "32000" and env["DISABLE_AUTOUPDATER"] == "1"
        assert not {k for k in env if k.startswith(("CLAUDECODE", "ANTHROPIC"))}
        rec = recs[0] if c["prompt"] == C.render_lean_file(recs[0]) else recs[1]
        assert c["prompt"] == C.render_lean_file(rec)          # the user message IS the contract's render
        assert ("Use only the premises" in a[7]) == (rec["cond"] == "BASE")
    gen = _gen(tmp_path)
    assert len(gen) == 8 and all(tuple(r) == C.GENERATION_FIELDS for r in gen)
    r = gen[0]
    assert r["model_served"] == "claude-haiku-5-5" and r["tokens_out"] == 52 and not r["truncated"]
    assert r["meta"]["account"] == "default" and r["meta"]["duration_api_ms"] == 1754
    assert r["meta"]["template_id"] in ("claude-x095-open/1", "claude-x095-base/1")
    assert r["meta"]["claude_version"] == "2.1.302 (Claude Code)"
    out = tmp_path / "gen" / "Hk" / "s"
    assert (out / "DONE.json").is_file() and not (out / "aux" / "errors").exists()
    man = json.loads((out / "manifest.json").read_text())
    assert man["account"] == "default" and man["alias"] == "haiku" and man["n"] == 4 and man["phase"] == "pilot"


def test_the_manifest_names_the_template_each_record_was_built_with(fake, tmp_path):
    """Amendment 2: an OPEN record with a file prefix is built with claude-x095-open/2. The manifest is read as the
    run's provenance, so it lists what build() picked per record, not the condition's default."""
    plain, base = _rec(0), _rec(1, "BASE")
    filed = dict(_rec(2), file_prefix="theorem helper (n : ℕ) : n = n := rfl\n", file_prefix_truncated=False)
    filed["prompt_id"] = C.prompt_id(filed)
    assert _run(tmp_path, _prompts(tmp_path, [plain, base, filed]), "Hk", "--pilot", "--concurrency", "2") == 0
    man = json.loads((tmp_path / "gen" / "Hk" / "s" / "manifest.json").read_text())
    assert [t["id"] for t in man["templates"]["OPEN"]] == ["claude-x095-open/1", "claude-x095-open/2"]
    assert [t["id"] for t in man["templates"]["BASE"]] == ["claude-x095-base/1"]
    built = {(r["meta"]["template_id"], r["meta"]["template_sha"]) for r in _gen(tmp_path)}
    assert built == {(t["id"], t["sha"]) for ts in man["templates"].values() for t in ts}


def test_sonnet_runs_on_the_default_account_like_every_claude_arm(fake, tmp_path):
    """The maintainer, 2026-10-29: the evaluation uses the default (chopinsatie) account. The default account is
    CLAUDE_CONFIG_DIR ABSENT from the child's env, never set to ~/.claude."""
    assert _run(tmp_path, _prompts(tmp_path, [_rec(0)]), "Sn", "--max-prompts", "1") == 0
    cs = [c for c in calls(fake) if c["argv"] != ["--version"]]
    assert len(cs) == 10 and all("CLAUDE_CONFIG_DIR" not in c["env"] for c in cs)
    assert {r["model_served"] for r in _gen(tmp_path, "Sn")} == {"claude-sonnet-5-5"}
    assert not (tmp_path / "gen" / "Sn" / "s" / "DONE.json").exists()          # --max-prompts: no DONE


def test_the_first_rate_limit_stops_the_account_and_the_run_resumes_after_the_window(fake, tmp_path):
    recs = [_rec(0), _rec(1, tag="RATE429"), _rec(2), _rec(3)]
    prompts = _prompts(tmp_path, recs)
    rc = _run(tmp_path, prompts, "Hk", "--pilot", "--concurrency", "1")
    assert rc == 75
    marker = json.loads((tmp_path / "state" / "STOPPED.default.json").read_text())
    assert marker["reset_raw"] == "2099-01-01T05:00:00Z" and marker["resume_after_utc"] == "2099-01-01T05:00:00Z"
    assert (tmp_path / "gen" / "Hk" / "s" / "STOPPED.default.json").is_file()
    done = {(r["prompt_id"], r["draw"]) for r in _gen(tmp_path)}
    assert done == {(recs[0]["prompt_id"], d) for d in range(4)}              # nothing after the signal started
    n_calls = len(calls(fake))
    assert _run(tmp_path, prompts, "Hk", "--pilot") == 75                      # refused while the window holds
    assert len(calls(fake)) == n_calls
    assert _run(tmp_path, prompts, "Op", "--pilot", "--max-prompts", "1") == 75   # Op shares the account
    marker["resume_after"] = time.time() - 1
    (tmp_path / "state" / "STOPPED.default.json").write_text(json.dumps(marker))
    (fake / "ratelimit.on").unlink()
    assert _run(tmp_path, prompts, "Hk", "--pilot") == 0                       # resumed: the stopped item retried
    assert len({(r["prompt_id"], r["draw"]) for r in _gen(tmp_path)}) == 16 == len(_gen(tmp_path))
    assert list((tmp_path / "state").glob("STOPPED.default.cleared-*.json"))


def test_a_cli_usage_limit_on_stderr_is_a_rate_limit_with_its_epoch(fake, tmp_path):
    assert _run(tmp_path, _prompts(tmp_path, [_rec(0, tag="CLIERR")]), "Hk", "--max-prompts", "1") == 75
    m = json.loads((tmp_path / "state" / "STOPPED.default.json").read_text())
    assert m["reset_epoch"] == 1761800000.0                                    # in the past: 60 min applies
    assert 3500 < m["resume_after"] - m["stopped_at"] <= 3600


def test_a_wrong_model_is_flagged_not_counted_and_enough_of_them_stop_the_run(fake, tmp_path):
    prompts = _prompts(tmp_path, [_rec(0, tag="WRONGMODEL"), _rec(1)])
    assert _run(tmp_path, prompts, "Op", "--max-prompts", "2", "--concurrency", "1",
                "--max-wrong-model", "100") == 2
    gen = _gen(tmp_path, "Op")
    assert {r["prompt_id"] for r in gen} == {_rec(1)["prompt_id"]}
    flagged = [json.loads(x) for p in (tmp_path / "gen" / "Op" / "s" / "aux").glob("flagged-*.jsonl")
               for x in p.read_text().splitlines()]
    assert len(flagged) == 10 and {f["model_served"] for f in flagged} == {"claude-sonnet-5-5"}
    assert _run(tmp_path, prompts, "Op", "--max-prompts", "2", "--concurrency", "1") == 4   # default guard: 3
    assert (tmp_path / "gen" / "Op" / "s" / "WRONG_MODEL.json").is_file()


def test_a_refusal_is_counted_and_never_retried_and_max_tokens_is_truncation(fake, tmp_path):
    prompts = _prompts(tmp_path, [_rec(0, tag="REFUSE"), _rec(1, tag="LONGOUT")])
    assert _run(tmp_path, prompts, "Sn") == 0
    gen = _gen(tmp_path, "Sn")
    ref = [r for r in gen if r["prompt_id"] == _rec(0, tag="REFUSE")["prompt_id"]]
    assert len(ref) == 10 and all(r["meta"]["refusal"] and r["stop_reason"] == "refusal" for r in ref)
    assert all(r["truncated"] for r in gen if r not in ref)
    n = len(calls(fake))
    assert _run(tmp_path, prompts, "Sn") == 0 and len(calls(fake)) == n


def test_a_hanging_call_is_killed_as_a_group_and_left_to_do(fake, tmp_path):
    prompts = _prompts(tmp_path, [_rec(0, tag="SLEEP"), _rec(1, tag="BOOM")])
    assert _run(tmp_path, prompts, "Hk", "--max-prompts", "2", "--timeout-s", "2", "--concurrency", "8",
                n_override=1) == 2
    pid = int((fake / "sleep.pid").read_text())
    time.sleep(0.2)
    assert not Path(f"/proc/{pid}").exists() or "Z" in Path(f"/proc/{pid}/stat").read_text().split()[2]
    errs = [json.loads(x) for p in (tmp_path / "gen" / "Hk" / "s" / "aux").glob("errors-*.jsonl")
            for x in p.read_text().splitlines()]
    kinds = {e["kind"] for e in errs}
    assert kinds == {"timeout", "error"} and not _gen(tmp_path)


def test_the_cwd_and_the_concurrency_are_refused_when_unsafe(fake, tmp_path):
    home = tmp_path / "home"
    with pytest.raises(SystemExit, match="under"):
        D.check_cwd((home / "x").resolve() if (home / "x").mkdir(parents=True) is None else home, home)
    busy = tmp_path / "busy"
    busy.mkdir()
    (busy / "f").write_text("")
    with pytest.raises(SystemExit, match="not empty"):
        D.check_cwd(busy, home)
    (tmp_path / "up").mkdir()
    (tmp_path / "up" / "CLAUDE.md").write_text("")
    (tmp_path / "up" / "c").mkdir()
    with pytest.raises(SystemExit, match="CLAUDE.md"):
        D.check_cwd(tmp_path / "up" / "c", home)
    with pytest.raises(SystemExit, match="never above 8"):
        _run(tmp_path, _prompts(tmp_path, [_rec(0)]), "Hk", "--concurrency", "9")


def test_slots_cap_an_account_across_holders(tmp_path):
    import threading

    a, b = D.Slots(tmp_path, "default", 1), D.Slots(tmp_path, "default", 1)
    fh = a.acquire()
    stop = threading.Event()
    stop.set()
    assert b.acquire(stop) is None                                  # the one slot is held elsewhere
    D.Slots.release(fh)
    fh2 = b.acquire(stop)
    assert fh2 is not None
    D.Slots.release(fh2)


def test_long_prompts_go_on_stdin_and_reset_times_parse():
    argv, stdin, via = D.argv_for("claude", "haiku", "sys", "x" * (D.ARGV_MAX_BYTES + 1))
    assert via == "stdin" and stdin and "-p" in argv and "x" * 100 not in " ".join(argv)
    assert D.argv_for("claude", "haiku", "sys", "-- comment first")[2] == "stdin"
    assert D.parse_reset("Claude AI usage limit reached|1761800000") == ("1761800000", 1761800000.0)
    raw, ep = D.parse_reset("limit reached, resets 2026-10-30T01:00:00Z")
    assert raw == "2026-10-30T01:00:00Z"
    assert ep == datetime.datetime(2026, 10, 30, 1, tzinfo=datetime.timezone.utc).timestamp()
    assert D.parse_reset("You've hit your limit · resets 3pm (Europe/Paris)") == ("3pm (Europe/Paris)", None)


def test_every_claude_arm_resolves_to_its_settled_account_and_model():
    want = {"Hk": ("haiku", "default"), "Sn": ("sonnet", "default"), "Op": ("opus", "default"),
            "Hk-ANON": ("haiku", "default")}
    for arm, (alias, acct) in want.items():
        s = D.arm_spec(PREREG, arm)
        assert (s["alias"], s["account"], s["model"]) == (alias, acct, D.EXPECTED[alias])
    with pytest.raises(SystemExit):
        D.arm_spec(PREREG, "DSP-nc")


def test_the_self_bound_starts_no_call_and_exits_resumable(fake, tmp_path):
    prompts = _prompts(tmp_path, [_rec(0)])
    assert _run(tmp_path, prompts, "Sn", "--max-wall-s", "0.000001") == 75
    assert not [c for c in calls(fake) if c["argv"] != ["--version"]] and not _gen(tmp_path, "Sn")
    assert _run(tmp_path, prompts, "Sn") == 0 and len(_gen(tmp_path, "Sn")) == 10


def test_run_until_s_sigterm_reaches_the_calls_in_their_own_sessions(fake, tmp_path):
    """run_until kills the DRIVER's process group; each call is its own session, so only the driver's
    handler can reach it. Without the handler a killed driver leaves `claude` calls running on the account."""
    import signal
    import subprocess

    prompts = _prompts(tmp_path, [_rec(0, tag="SLEEP")])
    code = ("import sys; sys.path.insert(0, %r); import importlib.util as u; "
            "s = u.spec_from_file_location('x094_claude_cli', %r); m = u.module_from_spec(s); "
            "sys.modules['x094_claude_cli'] = m; s.loader.exec_module(m); sys.exit(m.main(sys.argv[1:]))"
            % (str(ROOT), str(ROOT / "tools/x094/claude_cli.py")))
    argv = [sys.executable, "-c", code, "run", "--arm", "Sn", "--prompts", str(prompts), "--set-name", "s",
            "--out-root", str(tmp_path / "gen"), "--state-dir", str(tmp_path / "state"), "--cwd", str(tmp_path / "cwd"),
            "--home", str(tmp_path / "home"), "--max-prompts", "1", "--concurrency", "1"]
    p = subprocess.Popen(argv, start_new_session=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    pidf = fake / "sleep.pid"
    for _ in range(200):
        if pidf.is_file() and pidf.read_text().strip():
            break
        time.sleep(0.05)
    sleep_pid = int(pidf.read_text())
    os.killpg(p.pid, signal.SIGTERM)                          # what run_until does at its deadline
    out, _ = p.communicate(timeout=30)
    assert p.returncode == 75, out
    time.sleep(0.3)
    assert not Path(f"/proc/{sleep_pid}").exists() or "Z" in Path(f"/proc/{sleep_pid}/stat").read_text().split()[2]
    assert not _gen(tmp_path, "Sn")
