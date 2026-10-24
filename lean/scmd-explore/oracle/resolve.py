"""Resolve a module name to the argv and environment of its `scmd-oracle serve` worker.

    python3 -I resolve.py <Module> [--env-file oracle_env.json] [--check]

`--check` also runs the worker binary's `githash` against the recorded one.
Prints ONE JSON object on stdout:
    {"module", "package", "ci", "exe", "argv": [exe, "serve", setup, src],
     "argv_independent": [..., "--independent"], "setup", "src", "cwd",
     "env": {...the whole environment the worker must see...},
     "env_delta": [[name, value | null], ...]}
`env_delta` is relative to THIS process's environment, i.e. the caller's (a Lean `IO.Process.spawn`
takes exactly that: `env := #[(k, some v) | (k, none)]` on top of the inherited environment). On a
module that cannot be resolved it prints `{"module", "error"}` and exits 2.

The rules are `oracle_env.json`'s (written by `build_env.py` from scmd-bench's own `scmdb/lean.py`):
the olean is the first `lean_path` entry holding it; a toolchain olean is core's (a synthesized
setup under `core.setup_dir`); any other is `<pkg>/.lake/build/lib/lean`, whose setup is
`<pkg>/.lake/build/ir/<M>.setup.json` and source `<pkg>/<M>.lean`. `CI` is set exactly when the
module's build ran under it (the package decision, less its `local_rebuilds`), and the module's own
Lake trace must agree, as `scmdb rowcheck`'s `check_ci` requires. Standard library only.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNNER_PATHS = ("/home/runner/",)


def trace_evidence(trace: Path) -> str:
    d = json.loads(trace.read_text())
    if not isinstance(d, dict) or "outputs" not in d:
        raise ValueError(f"{trace}: not a Lake module trace")
    if "inputs" not in d:
        return "cache"
    log = d.get("log")
    if not isinstance(log, list):
        raise ValueError(f"{trace}: a trace with build inputs but no log")
    text = "\n".join(str(m.get("message", "")) for m in log if isinstance(m, dict))
    return "runner" if any(p in text for p in RUNNER_PATHS) else "local"


def worker_env(cfg: dict, ci: bool, base: dict | None = None) -> dict:
    e = cfg["env"]
    base = dict(os.environ if base is None else base)
    env = {k: v for k, v in base.items()
           if k not in e["drop_names"] and not k.startswith(tuple(e["drop_prefixes"]))}
    env.update(e["set"])
    env["PATH"] = f"{e['path_prepend']}:{env.get('PATH', '/usr/bin:/bin')}"
    env["LEAN_PATH"] = e["lean_path"]
    if ci:
        env[e["ci_var"]] = e["ci_value"]
    return env


def resolve(module: str, cfg: dict, check: bool = False) -> dict:
    rel = Path(*module.split("."))
    olean = next((Path(p) / f"{rel}.olean" for p in cfg["lean_path"]
                  if (Path(p) / f"{rel}.olean").exists()), None)
    if olean is None:
        raise ValueError(f"no .olean for {module} on the workspace's LEAN_PATH")
    core = cfg["core"]
    if olean.resolve().is_relative_to(Path(cfg["toolchain_dir"]).resolve()):
        package, ci = core["package"], bool(core["built_under_ci"])
        setup = Path(core["setup_dir"]) / f"{module}.setup.json"
        src = Path(core["src_root"]) / f"{rel}.lean"
    else:
        lib = olean.parents[len(rel.parts) - 1]
        build = lib.parent.parent
        if lib.name != "lean" or lib.parent.name != "lib" or build.name != "build":
            raise ValueError(f"{olean}: not under a Lake build directory")
        pkg = build.parent.parent
        package = next((n for n, p in cfg["packages"].items() if Path(p["lib"]) == lib), None)
        if package is None:
            raise ValueError(f"{lib}: no package of oracle_env.json has this build library")
        d = cfg["packages"][package]
        ci = bool(d["built_under_ci"]) and module not in d["local_rebuilds"]
        setup = build / "ir" / f"{rel}.setup.json"
        src = pkg / f"{rel}.lean"
        trace = lib / f"{rel}.trace"
        # cheap, and a disagreement means the decisions in oracle_env.json are stale
        if not trace.exists():
            raise ValueError(f"{module}: no trace at {trace}")
        own = trace_evidence(trace) != "local"
        if own != ci:
            raise ValueError(f"{module}: its trace says built_under_ci={own}, the decision for "
                             f"{package!r} says {ci}: rebuild oracle_env.json")
    for k, f in (("setup", setup), ("src", src)):
        if not f.exists():
            raise ValueError(f"{module}: no {k} at {f}")
    env = worker_env(cfg, ci)
    cur = dict(os.environ)
    delta = [[k, v] for k, v in sorted(env.items()) if cur.get(k) != v]
    delta += [[k, None] for k in sorted(cur) if k not in env]
    exe = cfg["exe"]
    if check:   # the worker binary is the one oracle_env.json was written for
        import subprocess
        gh = subprocess.run([exe, "githash"], capture_output=True, text=True, timeout=60).stdout.strip()
        if gh != cfg["exe_githash"]:
            raise ValueError(f"{exe}: githash {gh!r} != {cfg['exe_githash']!r}")
    return {"module": module, "package": package, "ci": ci, "exe": exe,
            "argv": [exe, "serve", str(setup), str(src)],
            "argv_independent": [exe, "serve", str(setup), str(src), "--independent"], "setup": str(setup), "src": str(src),
            "cwd": str(HERE), "env": env, "env_delta": delta}


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    env_file = HERE / "oracle_env.json"
    if "--env-file" in argv:
        v = argv[argv.index("--env-file") + 1]
        env_file = Path(v)
        args.remove(v)
    if len(args) != 1:
        print("usage: python3 -I resolve.py <Module> [--env-file oracle_env.json] [--check]", file=sys.stderr)
        return 1
    cfg = json.loads(env_file.read_text())
    try:
        out = resolve(args[0], cfg, check="--check" in argv)
    except (ValueError, OSError) as e:
        print(json.dumps({"module": args[0], "error": str(e)}, ensure_ascii=False))
        return 2
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
