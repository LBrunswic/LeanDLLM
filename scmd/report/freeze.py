"""`freeze()` is `render(live=False)` plus four files. It is not a second code path.

WHAT FREEZING IS FOR
────────────────────
A live dashboard answers "what is happening"; a frozen one answers "what happened", months later,
to someone who no longer has the store. The whole value depends on the two being the same
rendering — so this module contains no HTML, no numbers and no formatting. It calls `render()`,
writes what came back, and records a digest of it.

`verify()` RE-RENDERS AND DIFFS, WHICH IS WHY THE DIGEST IS OVER THE STABLE TEXT
───────────────────────────────────────────────────────────────────────────────
`Site.digests()` hashes each page with its one clock line blanked (`render.stable_text`), so a
re-render of an unchanged store reproduces the digest exactly and `verify` reports "unchanged"
rather than "one line moved". Two consequences that are the point of the design:

  * a committed report does not churn, so `tools/scoreboard.py verify` keeps meaning something —
    a tool whose diffs are always noisy is a tool people stop reading;
  * a report whose numbers moved DOES churn, loudly, per page, which is the signal.

`metrics-summary.csv` EXISTS FOR THE READER WHO DOES NOT WANT THE HTML
─────────────────────────────────────────────────────────────────────
One row per run, the scalars a comparison is usually started from. It is generated from the same
`RunView` objects the pages are, in the same call — a CSV assembled by a second query would be a
second claim about one run.
"""

from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

from scmd.common.schemas import REPORT_SCHEMA
from scmd.report.queries import StoreView
from scmd.report.render import Site, render
from scmd.train.metrics import utc_stamp

MANIFEST: str = "manifest.json"
CSV_NAME: str = "metrics-summary.csv"

#: The manifest's own schema. It rides on `REPORT_SCHEMA` rather than carrying a private counter,
#: because a frozen report is evidence of the same kind as `reports/*.json` and a reader should not
#: have to learn two versioning schemes.
FREEZE_SCHEMA: int = REPORT_SCHEMA


@dataclass(frozen=True)
class FreezeResult:
    out_dir: Path
    files: tuple[str, ...]
    digest: str
    page_digests: Mapping[str, str]


@dataclass(frozen=True)
class VerifyResult:
    """`ok` is not "the bytes matched" — it is "every page re-rendered to the same digest".

    `changed` names the pages that moved, so the operator is told WHICH claim changed rather than
    that something did.
    """

    ok: bool
    changed: tuple[str, ...]
    missing: tuple[str, ...]
    expected: Mapping[str, str]
    got: Mapping[str, str]

    def report(self) -> str:
        if self.ok:
            return f"unchanged: {len(self.expected)} page(s) re-render to the committed digest"
        bits = []
        if self.missing:
            bits.append(f"missing: {', '.join(self.missing)}")
        if self.changed:
            bits.append("changed: " + ", ".join(
                f"{p} ({self.expected.get(p, '—')[:12]} → {self.got.get(p, '—')[:12]})"
                for p in self.changed))
        return "; ".join(bits)


def summary_csv(view: StoreView, run_ids: Sequence[str] | None = None) -> str:
    """One row per run. `\\n` line terminator explicitly: the default is `\\r\\n`, which would make
    the file differ between platforms and break byte-stability for the least interesting reason
    imaginable."""
    ids = list(run_ids) if run_ids is not None else [r.run_id for r in view.runs()]
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["run_id", "arm", "tier", "status", "host", "n_steps", "epoch", "loss_last",
                "loss_min", "grad_norm_max", "mfu_mean", "step_ms_last", "vram_peak_gb",
                "ptr_frac_pred_last", "heartbeat_age_s", "corpus_id", "config_hash", "git_sha"])
    for rid in ids:
        rv = view.run_view(rid)
        last = rv.last_step
        w.writerow([
            rv.run.run_id, rv.run.arm, rv.run.tier, rv.run.status, rv.run.host, rv.n_steps,
            "" if last is None else last.epoch,
            "" if last is None else repr(last.loss),
            "" if rv.series["loss"].lo is None else repr(rv.series["loss"].lo),
            "" if rv.series["grad_norm_preclip"].hi is None
            else repr(rv.series["grad_norm_preclip"].hi),
            "" if rv.series["mfu"].mean is None else repr(rv.series["mfu"].mean),
            "" if last is None else repr(last.step_ms),
            "" if last is None or last.vram_peak_gb is None else repr(last.vram_peak_gb),
            "" if rv.series["ptr_frac_pred"].last is None
            else repr(rv.series["ptr_frac_pred"].last),
            "" if rv.heartbeat_age_s is None else f"{rv.heartbeat_age_s:.3f}",
            rv.run.corpus_id, rv.run.config_hash, rv.run.git_sha,
        ])
    return buf.getvalue()


def build_manifest(view: StoreView, site: Site, *, generated_at: str) -> dict[str, Any]:
    """What was frozen, and what it hashed to.

    `generated_at` is the ONE field in the whole artifact set that carries a clock, and it is
    excluded from every digest — including its own file's, which is why `verify` compares
    `pages` rather than re-hashing `manifest.json`.
    """
    return {
        "freeze_schema": FREEZE_SCHEMA,
        "generated_at": generated_at,
        "store": str(view.db_path),
        "evidence": {
            "status": view.manifest.status,
            "counts": dict(view.manifest.counts),
            "stages": [{"stage": s.stage, "module": s.module, "status": s.status,
                        "status_committed": s.status_committed,
                        "status_derived": s.status_derived, "evidence_id": s.evidence_id}
                       for s in view.manifest.stages],
        },
        "runs": [{"run_id": r.run_id, "arm": r.arm, "tier": r.tier, "status": r.status,
                  "host": r.host, "git_sha": r.git_sha, "corpus_id": r.corpus_id,
                  "config_hash": r.config_hash, "is_gate": r.is_gate}
                 for r in view.runs()],
        "pages": dict(sorted(site.digests().items())),
        "digest": site.digest(),
    }


def freeze(view: StoreView, out_dir: Path | str, *,
           run_ids: Sequence[str] | None = None,
           generated_at: str | None = None) -> FreezeResult:
    """Render with `live=False` and write the pages, the manifest and the CSV.

    The rendered HTML is written verbatim — including its one clock line — because a frozen page
    should say when it was frozen. What is stable is the DIGEST, which is taken over the text with
    that line blanked, so re-freezing an unchanged store produces the same digest and a diff that
    touches one line.
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stamp = generated_at if generated_at is not None else utc_stamp()
    site = render(view, live=False, run_ids=run_ids, generated_at=stamp)
    written: list[str] = []
    for name, text in sorted(site.pages.items()):
        (out / name).write_text(text, encoding="utf-8")
        written.append(name)
    (out / CSV_NAME).write_text(summary_csv(view, run_ids), encoding="utf-8")
    written.append(CSV_NAME)
    manifest = build_manifest(view, site, generated_at=stamp)
    (out / MANIFEST).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                                encoding="utf-8")
    written.append(MANIFEST)
    return FreezeResult(out_dir=out, files=tuple(sorted(written)), digest=site.digest(),
                        page_digests=manifest["pages"])


def verify(view: StoreView, out_dir: Path | str, *,
           run_ids: Sequence[str] | None = None) -> VerifyResult:
    """Re-render the store and compare against the frozen manifest, page by page."""
    out = Path(out_dir)
    manifest_path = out / MANIFEST
    if not manifest_path.exists():
        raise FileNotFoundError(
            f"{manifest_path} does not exist — there is nothing to verify against. "
            "`freeze()` writes it beside the pages it hashed.")
    expected = dict(json.loads(manifest_path.read_text(encoding="utf-8")).get("pages", {}))
    site = render(view, live=False, run_ids=run_ids)
    got = dict(site.digests())
    missing = tuple(sorted(set(expected) - set(got)))
    changed = tuple(sorted(p for p in expected if p in got and expected[p] != got[p]))
    return VerifyResult(ok=not missing and not changed, changed=changed, missing=missing,
                        expected=expected, got=got)


__all__ = [
    "CSV_NAME",
    "FREEZE_SCHEMA",
    "MANIFEST",
    "FreezeResult",
    "VerifyResult",
    "build_manifest",
    "freeze",
    "summary_csv",
    "verify",
]
