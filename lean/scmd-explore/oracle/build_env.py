"""One-time: write `oracle_env.json` (beside this file) and the synthesized core setups under
`/data/scmd/explorer/oracle/core-setup/`, so `resolve.py` can map a module to the argv and the
environment of a persistent `scmd-oracle serve` worker with the standard library alone.

Everything here is READ from scmd-bench's own resolution (`scmdb/lean.py`, at the oracle's checkout),
never re-derived: the workspace's `LEAN_PATH` (`Workspace.open`), the per-package `CI` decisions
(`ci_decisions`, the rule `scmdb rowcheck` applies, with the spec's `local_rebuilds`), and core's
setup files (`core_module_files`, synthesized as core's Lake build writes them). The hermetic
environment's rules are copied from `HERMETIC_*` / `elab_env` / `module_env` as constants.

    python3 -I build_env.py [--scmd-bench ~/scmd-bench-explore] [--spec corpora/v6a.toml]
                            [--release /data/scmd-bench/releases/v6a-59a84fd0825ec6e1]
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_DIR = Path("/data/scmd/explorer/oracle")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scmd-bench", default=str(Path.home() / "scmd-bench-explore"))
    ap.add_argument("--spec", default="corpora/v6a.toml")
    ap.add_argument("--release", default="/data/scmd-bench/releases/v6a-59a84fd0825ec6e1")
    ap.add_argument("--out", default=str(HERE / "oracle_env.json"))
    a = ap.parse_args()
    sb = Path(a.scmd_bench).resolve()
    sys.path.insert(0, str(sb))
    from scmdb import lean, spec as specmod   # noqa: E402  (stdlib-only package)

    t0 = time.time()
    sp = specmod.load(sb / a.spec)
    ws = lean.Workspace.open(sp.workspace, sp["source"]["expect_toolchain"])
    tc = ws.toolchain
    tcd = lean.toolchain_dir(tc)
    exe = sb / "lean" / "scmd-oracle" / ".lake" / "build" / "bin" / "scmd-oracle"
    gh = subprocess.run([str(exe), "githash"], capture_output=True, text=True, check=True).stdout.strip()
    if gh != lean.lean_githash(tc):
        raise SystemExit(f"{exe}: githash {gh} != toolchain {tc}'s")
    commit = subprocess.run(["git", "-C", str(sb), "rev-parse", "HEAD"], capture_output=True, text=True,
                            check=True).stdout.strip()
    decisions = lean.ci_decisions(ws, sp["source"]["local_rebuilds"], core=True)
    libs = lean.package_libs(ws)

    # core: one setup per Init/Std module the release serves rows of
    rel_mods = sorted(p.name[:-len(".jsonl")] for p in (Path(a.release) / "text" / "modules").glob("*.jsonl"))
    core_mods = [m for m in rel_mods if m.split(".")[0] in lean.CORE_LIBS]
    sdir = OUT_DIR / "core-setup"
    sdir.mkdir(parents=True, exist_ok=True)
    for m in core_mods:
        f = lean.core_module_files(tc, m)
        dst = sdir / f"{m}.setup.json"
        tmp = sdir / f".{m}.setup.json.tmp"
        shutil.copyfile(f["setup"], tmp)
        tmp.replace(dst)

    env_doc = {
        "format": "scmd-explore-oracle-env/1",
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "scmd_bench": {"path": str(sb), "commit": commit, "spec": str(sb / a.spec),
                       "database_release": a.release},
        "exe": str(exe),
        "exe_githash": gh,
        "toolchain": tc,
        "toolchain_dir": str(tcd),
        "workspace": str(ws.root),
        # module -> olean: the FIRST entry holding `<M>.olean`, as Lean's search path resolves it
        "lean_path": [str(p) for p in ws.lean_path],
        "packages": {n: {"lib": str(l), **decisions[n]} for n, l in libs.items() if n in decisions},
        "core": {"package": lean.CORE_PACKAGE, "lib": str(tcd / "lib" / "lean"),
                 "src_root": str(lean.core_root(tc)), "setup_dir": str(sdir),
                 "modules": len(core_mods), **lean.CORE_CI_DECISION},
        "env": {
            "drop_names": list(lean.HERMETIC_DROP) + [lean.CI_VAR],
            "drop_prefixes": list(lean.HERMETIC_DROP_PREFIXES),
            "set": dict(lean.HERMETIC_SET),
            "lean_path": str(tcd / "lib" / "lean"),
            "path_prepend": str(lean.ELAN_HOME / "bin"),
            "ci_var": lean.CI_VAR, "ci_value": "true",
            "abort_on_panic": False,
        },
        "rules": [
            "olean = first lean_path entry E with E/<M as path>.olean",
            "E under toolchain_dir -> core: setup = core.setup_dir/<M>.setup.json, src = core.src_root/<M>.lean, CI = core.built_under_ci",
            "else E = <pkg>/.lake/build/lib/lean: setup = <pkg>/.lake/build/ir/<M>.setup.json, src = <pkg>/<M>.lean, "
            "package = the packages entry whose lib is E, CI = built_under_ci and M not in local_rebuilds "
            "(and must equal the module's own trace evidence: no `inputs` = cache, a /home/runner/ log line = runner, else local)",
            "env = caller's environment minus env.drop_names and every name starting with env.drop_prefixes, plus env.set, "
            "LEAN_PATH = env.lean_path, PATH = env.path_prepend:PATH, CI = 'true' exactly when the module's CI decision is true; "
            "no LEAN_ABORT_ON_PANIC (elab_env: the build did not abort)",
            "argv = [exe, 'serve', setup, src]; one JSON header line, then one request per stdin line",
        ],
    }
    Path(a.out).write_text(json.dumps(env_doc, indent=1) + "\n")
    print(f"{a.out}: {len(libs)} packages, {len(core_mods)} core setups, {time.time() - t0:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
