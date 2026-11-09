"""Population keys an arm's VIEW cannot hold, scored as FAILURES — the maintainer's ruling of 2026-11-09, (A).

THE CASE. A6 (`pilot40m-v6-dv`) is read on the SAME per-slice populations as every v6 arm, drawn on A0's view
(`tests/fixtures/eval_populations_v6.json`). Its own view is another tokenizer's (`cst2k_v6dv`, fitted on design
A's train side only, with no `tokenizer_fit_exception`), and that tokenizer REFUSES four held-out rows A0's view
holds: each uses an OPEN-class label word fewer than `word_floor` (20) of its fit texts use (`undeclared_word`,
never spelled) — `xs` (named argument) twice, `le_antisymm` (field label), `yield` (alternative label); init 2 of
1,011 and std 2 of 1,157 (`/data/scmd/scratch/v6/science/a6-view/why_missing2.json`). The population check
(`tools/measure/dv_population_check.py`) refused the view for it, as designed.

THE RULING (relayed by the orchestrator [b86975], 2026-11-09 ~09:30Z), option (A): score them as FAILURES for A6,
stated beside each slice's row; no population change, no rebuild. A6 is read as the dynamic-vocabulary PACKAGE,
tokenizer included (ruling R5), so a target the package cannot express is the package's miss.

WHAT THIS MODULE IS. The committed record (`RECORDS`) names, per VIEW and slice, exactly the keys that view may
lack. Three readers hold it to that, and nothing else is excused:
  * `dv_population_check.py --known-refusals` and `v5e_cli._carry_by_name` accept a key missing from the view
    only when the record lists it for THIS view_id and slice — a listed key that IS a row refuses (the record is
    stale), and any other missing key refuses as before;
  * `v5e_cli._keys` does not ask the view to draw a listed key, and stamps the job (`known_refusals`);
  * `v5e_cli.load_job` re-reads the record, refuses a stamp it does not match, and gives each listed key the job's
    `n` draws, none accepted (`VERDICT`), so pass@k, the paired gain and the bootstrap count each as a miss.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

FORMAT = "scmd-known-refusals/1"
#: the verdict a synthesized draw of a known-refused target carries: never `accepted`, so it is a miss
VERDICT = "known_refused"
REPO = Path(__file__).resolve().parents[2]
#: the committed records, repo-relative
RECORDS: tuple[str, ...] = ("config/measurements/a6_population_refusals.json",)


class KnownRefusalError(ValueError):
    pass


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(path: Path) -> dict[str, Any]:
    rec = json.loads(Path(path).read_text(encoding="utf-8"))
    if rec.get("format") != FORMAT:
        raise KnownRefusalError(f"{path}: format {rec.get('format')!r} is not {FORMAT!r}")
    for k in ("view_id", "slices", "ruling"):
        if k not in rec:
            raise KnownRefusalError(f"{path}: no {k!r}")
    if len(str(rec["view_id"])) != 64:
        raise KnownRefusalError(f"{path}: view_id must be a full 64-hex view id")
    return rec


def for_view(view_id: str, slice_key: str, *, repo: Path | None = None,
             records: tuple[str, ...] | None = None) -> tuple[list[str], dict[str, Any] | None]:
    """`(keys, provenance)` the committed record lists for this VIEW and slice; `([], None)` when none does."""
    root = Path(repo) if repo is not None else REPO
    for rel in (records if records is not None else RECORDS):
        p = root / rel
        if not p.is_file():
            continue
        rec = load(p)
        if str(rec["view_id"]) != str(view_id):
            continue
        keys = [str(e["key"]) for e in (rec["slices"].get(str(slice_key)) or [])]
        if not keys:
            return [], None
        return keys, {"record": rel, "record_sha256": _sha(p), "view_id": str(view_id),
                      "slice": str(slice_key), "keys": keys, "verdict": VERDICT,
                      "ruling": str(rec["ruling"].get("answer", ""))}
    return [], None


__all__ = ["FORMAT", "KnownRefusalError", "RECORDS", "VERDICT", "for_view", "load"]
