"""Dense-name candidates on a `locals_dense` release (corpus v6a; M7 brief Part 1, blocker 1).

v6a's text stage renumbers every unit's locals AFTER the build's kernel-mode row check, and the
verifier's kernel mode injects the stored type with the ORIGINAL canonical binder names. A model
trained on served text writes the served (dense) names, so a correct proof can cite `x₂` where the
header binds `x₃` and be rejected with `Unknown identifier`. The maintainer RULED the policy on
2026-10-20 (R1, `doc/v6-gen1-implementation-2026-10-19.md` §RULINGS: original text + compaction-map
inversion), so this module is `v5e-verify --dense-names`, and its DEFAULT follows the release
(`default_mode`): `derive` on a v6a release (format `scmdb/5` with `locals_dense` in its MANIFEST's
`features`), `reject` on everything else — every v5e release, whose served names ARE the kernel's.

- `reject`: nothing is rewritten; the candidate is checked exactly as drawn, which is what the
  verifier did before this flag existed (and still does, by default, on a v5e release).
- `derive`: every distinct candidate's text goes through scmd-bench's `scmdb.dense_invert` — gate 5's
  derivation of the unit's compaction map from `text/modules/<M>.jsonl`, INVERTED on the candidate's
  local tokens (a bijective rename; the module's docstring states the rule) — and the verifier checks
  the rewritten text. The verdict stays keyed by the text AS DRAWN (`proof_sha`), and what the rewrite
  did (`kind`, `n_subst`, `n_fresh`) is recorded with each verdict and summed in the meta file. A row
  whose original cannot be derived or whose re-compaction is not the served proof (`underivable`,
  `mismatch`) is checked as drawn and counted.

The rewrite runs in the `--scmd-bench` checkout as a subprocess (`python -m scmdb.dense_invert`), the
way the oracle itself does, so the checkout the verdict file pins is the one whose map was used.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any, Mapping, Sequence

from scmd.lean.v5e_verify import Target, VerifyError

DENSE_MODES: tuple[str, ...] = ("reject", "derive")
#: The release format and feature that make served names differ from the kernel header's.
DENSE_FORMAT, DENSE_FEATURE = "scmdb/5", "locals_dense"


def default_mode(release: str | Path) -> str:
    """R1's default for `--dense-names`, read off the release's `MANIFEST.json`: `derive` when the
    release is a v6a (format `scmdb/5` with `locals_dense` in `features`), `reject` otherwise. A
    release with no readable manifest is REFUSED rather than defaulted: the policy is a fact about
    the release, and a guess would silently pick the wrong one."""
    path = Path(release) / "MANIFEST.json"
    try:
        man = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise VerifyError(f"--dense-names has no default without the release's manifest ({path}): {exc}") from exc
    feats = set(man.get("features") or ())
    return "derive" if man.get("format") == DENSE_FORMAT and DENSE_FEATURE in feats else "reject"


def resolve_mode(given: str | None, release: str | Path) -> dict[str, Any]:
    """The effective policy and where it came from, as the verdicts meta records it:
    `{"effective", "given", "release_default"}` (`given` None when the flag was not passed)."""
    if given is not None and given not in DENSE_MODES:
        raise VerifyError(f"--dense-names {given}: one of {DENSE_MODES}")
    dflt = default_mode(release) if given is None else None
    return {"effective": given if given is not None else dflt, "given": given, "release_default": dflt}


def invert_candidates(cands: Sequence[tuple[Target, str]], *, scmd_bench: str | Path, release: str | Path,
                      python: str | None = None, served_check: bool = True,
                      stmt_form: str = "stmt") -> list[tuple[str, dict]]:
    """`[(text', info)]` for `cands`, in order: scmd-bench's `scmdb.dense_invert` over the release.
    `info` carries `kind`, `n_subst`, `n_fresh` (and `fresh` when any)."""
    if not cands:
        return []
    scmd_bench = Path(scmd_bench)
    if not (scmd_bench / "scmdb" / "dense_invert.py").exists():
        raise VerifyError(f"{scmd_bench}: no scmdb/dense_invert.py (an scmd-bench checkout with the inversion)")
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH",)}
    env["PYTHONNOUSERSITE"] = "1"
    with tempfile.TemporaryDirectory(prefix="v6-dense-") as d:
        inp, out = Path(d) / "candidates.jsonl", Path(d) / "inverted.jsonl"
        with open(inp, "w", encoding="utf-8") as fh:
            for i, (t, text) in enumerate(cands):
                fh.write(json.dumps({"id": i, "c": int(t.const_id), "module": t.module, "text": text,
                                     "stmt": stmt_form}, ensure_ascii=False) + "\n")
        argv = [python or sys.executable, "-m", "scmdb.dense_invert", str(Path(release).resolve()),
                "--candidates", str(inp), "--out", str(out)]
        if not served_check:
            argv.append("--no-served-check")
        p = subprocess.run(argv, cwd=str(scmd_bench), env=env, capture_output=True, text=True)
        if p.returncode != 0 or not out.exists():
            raise VerifyError(f"scmdb.dense_invert exited {p.returncode}:\n{p.stdout[-1500:]}\n{p.stderr[-3000:]}")
        res = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(res) != len(cands):
        raise VerifyError(f"dense_invert answered {len(res)} of {len(cands)} candidates")
    answers: list[tuple[str, dict]] = []
    for i, o in enumerate(res):
        if o.get("id") != i:
            raise VerifyError(f"dense_invert answered id {o.get('id')!r} for candidate {i}")
        info = {"kind": o["kind"], "n_subst": int(o.get("n_subst", 0)), "n_fresh": int(o.get("n_fresh", 0))}
        if o.get("fresh"):
            info["fresh"] = dict(o["fresh"])
        if o.get("why"):
            info["why"] = str(o["why"])
        answers.append((str(o["text"]), info))
    return answers


# ══ the FORWARD map on a tree dump (R1's tree half) ═══════════════════════════════════════════════
#: The forward rename runs in the `--scmd-bench` checkout, like `invert_candidates`: the unit's map is
#: `scmdb.dense_invert.unit_map` (gate 5's derivation: `compact_unit` over the pre-compaction records
#: of `text/modules/<M>.jsonl`), checked against the served proof in `text/rows.jsonl` exactly as
#: `dense_invert.run` checks it; the substitution is the compaction's own (`compact.scan`'s LOCAL
#: tokens in the map, `compact._apply`), and it must reproduce the compacted proof `unit_map` returned
#: — so nothing about the derivation is restated here, and a follower rename the scan cannot see
#: (`compact_unit(follow=...)`, which `unit_map` does not pass either) refuses rather than half-renames.
_FORWARD = r"""
import collections, json, sys
from pathlib import Path
from scmdb import compact
from scmdb import dense_invert as DI

release, inp, out, served_check = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4] == "1"
cands = list(DI._lines(inp))
served = {}
if served_check:
    want = {c["c"] for c in cands}
    for t in DI._lines(release / "text" / "rows.jsonl"):
        if t.get("c") in want and "proof" in t:
            served[t["c"]] = {"proof": t["proof"], "stmt": t.get("stmt")}
by_mod = collections.defaultdict(list)
for c in cands:
    by_mod[c["module"]].append(c)
res = {}
for m, cs in by_mod.items():
    rows, renders = DI.module_originals(release / "text" / "modules" / f"{m}.jsonl", {c["c"] for c in cs})
    units = {}
    for c in cs:
        key = str(c["id"])
        sv = served.get(c["c"], {})
        form = c.get("stmt") or sv.get("stmt") or DI.DEFAULT_FORM
        orig = rows.get(c["c"])
        if orig is None:
            res[key] = {"id": c["id"], "kind": "underivable", "why": "no row record"}
            continue
        st = renders.get((c["c"], form))
        uk = (c["c"], form)
        if uk not in units:
            units[uk] = DI.unit_map(orig, {k: st[k] for k in ("text", "locals", "spans")} if st else None)
        u = units[uk]
        ps = sv.get("proof") if served_check else None
        if served_check and ps is None:
            res[key] = {"id": c["id"], "kind": "underivable", "why": "no served row in text/rows.jsonl"}
            continue
        if ps is not None and u["proof"] != ps:
            res[key] = {"id": c["id"], "kind": "mismatch",
                        "why": "the re-compacted original proof is not the served one"}
            continue
        text, op = c["text"], orig["proof"]
        if not text.endswith(op):
            res[key] = {"id": c["id"], "kind": "text_mismatch",
                        "why": "the tree row's proof text does not end with the release's original proof"}
            continue
        off = len(text) - len(op)
        if not u["map"]:
            res[key] = {"id": c["id"], "kind": "identity", "repl": [], "map": {}}
            continue
        repl = [(a, b, nm, u["map"][nm]) for a, b, nm, k in compact.scan(op)
                if k == compact.LOCAL and nm in u["map"]]
        if compact._apply(op, [(a, b, new) for a, b, _o, new in repl]) != u["proof"]:
            res[key] = {"id": c["id"], "kind": "forward_mismatch",
                        "why": "the scan's substitution does not reproduce the compacted proof"}
            continue
        res[key] = {"id": c["id"], "kind": "derived" if ps is not None else "unchecked",
                    "repl": [[a + off, b + off, o, n] for a, b, o, n in repl], "map": dict(u["map"])}
with open(out, "w", encoding="utf-8") as fh:
    for c in cands:
        fh.write(json.dumps(res[str(c["id"])], ensure_ascii=False) + "\n")
"""
#: Forward kinds that refuse the row (a root escape in the tree sidecar, never a half-renamed tree).
FORWARD_REFUSED: frozenset[str] = frozenset({"mismatch", "underivable", "text_mismatch", "forward_mismatch"})


def forward_renames(rows: Sequence[Mapping[str, Any]], *, scmd_bench: str | Path, release: str | Path,
                    python: str | None = None, served_check: bool = True) -> list[dict]:
    """R1's tree half: for each `{"id", "c", "module", "text"[, "stmt"]}` — `text` a tree row's proof
    text, ORIGINAL names — the compaction's forward substitution on that text, as
    `{"id", "kind", "repl": [[start, end, old, new], ...] (code points of `text`), "map"}`.
    `kind`: `derived` (the map re-compacts the original proof to the served one, and the substitution
    reproduces it), `unchecked` (no served check), `identity` (the compaction moved nothing:
    `repl` empty), or a refusal in `FORWARD_REFUSED` with `why`. Runs `scmdb` in the checkout."""
    if not rows:
        return []
    scmd_bench = Path(scmd_bench)
    if not (scmd_bench / "scmdb" / "dense_invert.py").exists():
        raise VerifyError(f"{scmd_bench}: no scmdb/dense_invert.py (an scmd-bench checkout with the map)")
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH",)}
    env["PYTHONNOUSERSITE"] = "1"
    with tempfile.TemporaryDirectory(prefix="v6-dense-fwd-") as d:
        inp, out = Path(d) / "rows.jsonl", Path(d) / "forward.jsonl"
        with open(inp, "w", encoding="utf-8") as fh:
            for i, r in enumerate(rows):
                fh.write(json.dumps({"id": r.get("id", i), "c": int(r["c"]), "module": str(r["module"]),
                                     "text": str(r["text"]), **({"stmt": r["stmt"]} if r.get("stmt") else {})},
                                    ensure_ascii=False) + "\n")
        argv = [python or sys.executable, "-c", _FORWARD, str(Path(release).resolve()), str(inp), str(out),
                "1" if served_check else "0"]
        p = subprocess.run(argv, cwd=str(scmd_bench), env=env, capture_output=True, text=True)
        if p.returncode != 0 or not out.exists():
            raise VerifyError(f"the forward map exited {p.returncode}:\n{p.stdout[-1500:]}\n{p.stderr[-3000:]}")
        res = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(res) != len(rows):
        raise VerifyError(f"the forward map answered {len(res)} of {len(rows)} rows")
    return res


def tree_proof_text(r: Mapping[str, Any]) -> str:
    """A tree dump row's proof text: `src` from the byte offset `proof_off` (the dump's convention)."""
    return str(r["src"]).encode("utf-8")[int(r["proof_off"]):].decode("utf-8")


def write_tree_maps(trees: str | Path | Sequence[str | Path], out: str | Path, *, scmd_bench: str | Path,
                    release: str | Path, python: str | None = None, served_check: bool = True,
                    log=print) -> dict[str, Any]:
    """`<out>`: one line per tree row of `<trees>/*.jsonl`, `{"c", "module", "kind", "repl"[, "why"]}`,
    the file `scmd.data.tree.build --dense-maps` reads. Returns the counts (also `<out>.meta.json`).

    `trees` is one dump directory or several (the v6a dump's `out/` and `out-heavy/`): their files are
    listed by `scmd.data.tree.build.tree_files` — the build's own rule, one name order across the
    directories, a module file in two of them refused — so the map covers exactly the rows the build
    reads."""
    from scmd.data.tree.build import tree_files

    dirs = [trees] if isinstance(trees, (str, Path)) else list(trees)
    rows = []
    for path in tree_files(dirs):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                if "c" not in r or "id" not in r or r.get("src") is None or r.get("proof_off") is None:
                    continue
                rows.append({"id": len(rows), "c": int(r["c"]), "module": r["module"], "text": tree_proof_text(r)})
    log(f"{len(rows)} tree rows from {trees}")
    res = forward_renames(rows, scmd_bench=scmd_bench, release=release, python=python, served_check=served_check)
    kinds: Counter = Counter()
    n_changed = 0
    with open(out, "w", encoding="utf-8") as fh:
        for r, o in zip(rows, res):
            kinds[o["kind"]] += 1
            n_changed += bool(o.get("repl"))
            rec = {"c": r["c"], "module": r["module"], "kind": o["kind"], "repl": o.get("repl") or []}
            if o.get("why"):
                rec["why"] = o["why"]
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    meta = {"format": "scmd-tree-dense-maps/1",
            "trees": str(dirs[0]) if len(dirs) == 1 else [str(d) for d in dirs], "release": str(release),
            "scmd_bench": str(scmd_bench), "served_check": served_check, "n_rows": len(rows),
            "n_renamed": n_changed, "kinds": dict(sorted(kinds.items()))}
    Path(str(out) + ".meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    log(json.dumps(meta))
    return meta


def main(argv: Sequence[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python -m scmd.lean.v5e_dense",
                                 description="R1's tree half: the compaction map, forward, over a tree dump")
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("tree-maps", help="write the per-row forward substitutions for scmd.data.tree.build")
    f.add_argument("--trees", required=True, nargs="+",
                   help="the tree dump (one <module>.jsonl per module), ORIGINAL text: one directory or "
                        "several (v6a: out/ and out-heavy/), read as one source")
    f.add_argument("--release", required=True, help="the locals_dense (scmdb/5) release the view was built from")
    f.add_argument("--scmd-bench", required=True, help="an scmd-bench checkout with scmdb/dense_invert.py")
    f.add_argument("--out", required=True)
    f.add_argument("--python", default="")
    f.add_argument("--no-served-check", action="store_true")
    a = ap.parse_args(argv)
    write_tree_maps(a.trees, a.out, scmd_bench=a.scmd_bench, release=a.release, python=a.python or None,
                    served_check=not a.no_served_check, log=lambda s: print(s, file=sys.stderr, flush=True))
    return 0


def summarize(infos: Sequence[dict | None]) -> dict[str, Any]:
    """Counts for a verdict file's meta: rewrite kinds, how many texts changed, substitutions."""
    ks = Counter(str(i.get("kind")) for i in infos if i)
    return {"n": sum(1 for i in infos if i), "kinds": dict(sorted(ks.items())),
            "n_text_changed": sum(1 for i in infos if i and i.get("n_subst", 0) > 0),
            "n_subst": sum(int(i.get("n_subst", 0)) for i in infos if i),
            "n_fresh": sum(int(i.get("n_fresh", 0)) for i in infos if i)}


__all__ = ["DENSE_FEATURE", "DENSE_FORMAT", "DENSE_MODES", "FORWARD_REFUSED", "default_mode", "forward_renames",
           "invert_candidates", "resolve_mode", "summarize", "tree_proof_text", "write_tree_maps"]


if __name__ == "__main__":
    sys.exit(main())
