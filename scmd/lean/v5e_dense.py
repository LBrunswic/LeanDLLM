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
from typing import Any, Sequence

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


def summarize(infos: Sequence[dict | None]) -> dict[str, Any]:
    """Counts for a verdict file's meta: rewrite kinds, how many texts changed, substitutions."""
    ks = Counter(str(i.get("kind")) for i in infos if i)
    return {"n": sum(1 for i in infos if i), "kinds": dict(sorted(ks.items())),
            "n_text_changed": sum(1 for i in infos if i and i.get("n_subst", 0) > 0),
            "n_subst": sum(int(i.get("n_subst", 0)) for i in infos if i),
            "n_fresh": sum(int(i.get("n_fresh", 0)) for i in infos if i)}


__all__ = ["DENSE_FEATURE", "DENSE_FORMAT", "DENSE_MODES", "default_mode", "invert_candidates", "resolve_mode",
           "summarize"]
