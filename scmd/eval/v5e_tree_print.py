"""`v5e-print-trees`: a code-tree draw job's TEXT LAYER — every `ok` tree rendered and printed by Lean.

A `TreeSampler` job's `draws.jsonl` holds TREES (`v5e_draw.tree_record`: `text` null by design), and the
scorers refuse it as it stands (`v5e_score.require_text_layer`): scored raw, every draw would read
`decode_error` and the job's pass@k would be a confident 0 that measures nothing. This module is the step
between: each `ok` tree is rendered as a model's tree is (`scmd.data.tree.render`, names from the RECORD
by `v5e_draw.tree_names`, the re-assembly at the manifest's load only CHECKED against it), printed by
scmd-bench's `"mode": "tree_print"` (`scmd.lean.tree_print.print_trees`: Lean's parenthesizer, printer
v2, the parse back in scope), and the job is rewritten as a PRINTED job: each record gains `text` /
`proof_sha` (printed), or a `decode_error` (`render_error:…`, `tree_print_failed:<status>`), plus
`tree_print` and `eq_p`; the manifest gains `printed_by` (`v5e_score.TEXT_LAYER_KEY`: which tool, which
scmd-bench checkout, commit and binary) and `printed_from` (the raw job and its `draws.jsonl` sha256).
The printed job is then verified (`v5e-verify`) and scored (`v5e-score` / `tt-score`) like a flat one.

WRITE-ONCE, LIKE DRAWS. The printed job goes to a NEW directory; a target that already holds a
`draws.jsonl` or `manifest.json` is refused before any work, and the manifest is written last (it is
what `load_jobs` keys on). The raw job is never modified. A job that is not a `TreeSampler` job, or is
already a printed layer, is refused.

WHERE A CAMPAIGN PUTS THEM. `load_jobs` reads every `<campaign>/draws/**/manifest.json`, and a raw tree
job there is refused, so a tree arm is DRAWN outside `draws/` (e.g. `<campaign>/trees/<arm>/seed<s>/
epoch<e>`) and PRINTED into `draws/` (the same relative path).

Moved here from `tools/smoke/tree_micro.py` (`print_tree_jobs`), which now calls it: one code path from
a tree draw to a scorable text, for the smoke and for a campaign (V6 generation 1, WP-I, X-082).
Nothing here decides a verdict: a print is a TEXT, judged by `scmd.lean.v5e_verify`.
"""
from __future__ import annotations

import hashlib
import json
import statistics
import time
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable, Mapping, Sequence

from scmd.eval.v5e_score import TEXT_LAYER_KEY, TREE_SAMPLER

FORMAT = "scmd-v5e-printed/1"
RENDER_ERROR = "render_error:"

#: `(record, manifest) -> tree JSON` in `tree_print`'s encoding. Raises `v5e_draw.DrawError` to REFUSE
#: (a record that cannot name its pointers: the pass stops); any other exception is the tree's own
#: counted `render_error`.
RenderFn = Callable[[Mapping[str, Any], Mapping[str, Any]], Any]
#: `(population key, const id) -> v5e_verify.Target`
TargetFn = Callable[[str, int], Any]


class PrintTreesError(RuntimeError):
    pass


@dataclass(frozen=True)
class TreeJob:
    """One raw tree draw job: its name (any key the caller uses), manifest and records."""

    name: str
    manifest: Mapping[str, Any]
    records: Sequence[Mapping[str, Any]]
    source: str | None = None


def is_tree_job(manifest: Mapping[str, Any]) -> bool:
    return ((manifest or {}).get("sampler") or {}).get("class") == TREE_SAMPLER


def check_raw_job(manifest: Mapping[str, Any], where: str = "") -> None:
    """REFUSE a job this step cannot take: not a `TreeSampler` job (a flat job has text already), or
    one that already carries a printed layer (printing it again would print the printed layer's
    records, whose trees are the same: a second, identical layer is a copy, not a measurement)."""
    if not is_tree_job(manifest):
        raise PrintTreesError(f"{where or 'job'}: not a {TREE_SAMPLER} draw job "
                              f"(sampler {((manifest or {}).get('sampler') or {}).get('class')!r}); "
                              "only a tree job has a text layer to print")
    if (manifest or {}).get(TEXT_LAYER_KEY):
        raise PrintTreesError(f"{where or 'job'}: already a printed layer ({TEXT_LAYER_KEY} = "
                              f"{manifest[TEXT_LAYER_KEY]!r}); print the RAW job")


def load_job(job_dir: str | Path, name: str | None = None) -> TreeJob:
    """`<job_dir>/{manifest.json,draws.jsonl}` as a `TreeJob`, checked by `check_raw_job`."""
    from scmd.eval.v5e_draw import read_draws

    d = Path(job_dir)
    man_p, dr_p = d / "manifest.json", d / "draws.jsonl"
    if not man_p.is_file() or not dr_p.is_file():
        raise PrintTreesError(f"{d}: not a draw job (no manifest.json / draws.jsonl)")
    man = json.loads(man_p.read_text("utf-8"))
    check_raw_job(man, str(d))
    return TreeJob(name or str(d), man, list(read_draws(dr_p)), str(d))


def file_sha256(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def tree_renderer(*, va: Any, layout: Any, layer: Any, tok: Any, vocab: Any,
                  bare_of: Callable[[int], Any]) -> RenderFn:
    """The real renderer: `va` the run's view assembler (`V5eSource.asm`), `layout` its layout, `layer`
    the release's `Scmdb5Layer` (names), `tok` the view's tokenizer, `vocab` the sidecar's `TreeVocab`,
    `bare_of` `v5e_draw.bare_resolvers(layer)`. Names come from the RECORD (`v5e_draw.tree_names`); the
    re-assembly at the manifest's load only checks them (a record drawn at another load is refused)."""
    from scmd.data.tree import render
    from scmd.eval import v5e_draw as D

    def run(r: Mapping[str, Any], man: Mapping[str, Any]) -> Any:
        d = man.get("draw") or {}
        a = va.assemble(int(r["row"]), seed=int(d["load_seed"]), epoch=int(d["load_epoch"]))
        c = int(r["c"])
        names = D.tree_names(r, layout=layout, self_id=va.self_id, name_parts=layer.parts, bare=bare_of(c),
                             manifest=man, reassembled=a)
        try:
            return render.to_lean_json(render.to_plain(SimpleNamespace(**r["tree"]), vocab, tok=tok, names=names))
        except Exception as e:  # noqa: BLE001 — wrapped so `print_jobs` counts it, never a refusal
            raise _RenderFailed(e) from e
    return run


class _RenderFailed(Exception):
    def __init__(self, e: BaseException):
        super().__init__(f"{type(e).__name__}: {str(e)[:160]}")
        self.inner = e


def print_jobs(jobs: Sequence[TreeJob], *, render: RenderFn, target_of: TargetFn, check: Callable,
               sep: str | None = None, width: int | None = None, max_requests: int = 20000,
               max_per_module: int = 256,
               progress: Callable[[str], None] | None = None) -> tuple[dict[str, list[dict]], Any, dict[str, Any]]:
    """Every `ok` tree of every job rendered and printed in ONE `tree_print.print_trees` pass (a module is
    elaborated once per call; identical (target, tree) printed once). Returns `(records per job name,
    the PrintResult or None, summary)`; the records are COPIES with `text`/`proof_sha` or a
    `decode_error`, and `tree_print`/`eq_p`. A draw that is not `ok` keeps the sampler's own status and
    `decode_error` as drawn."""
    from scmd.eval.v5e_draw import DrawError
    from scmd.lean import tree_print as TP
    from scmd.lean.v5e_verify import proof_sha

    t0 = time.time()
    names = [j.name for j in jobs]
    if len(set(names)) != len(names):
        raise PrintTreesError("two jobs share a name")
    recs: dict[str, list[dict]] = {j.name: [dict(r) for r in j.records] for j in jobs}
    items: list[Any] = []
    where: list[tuple[str, int]] = []
    render_ms: list[float] = []
    n_ok = n_render_err = 0
    for j in jobs:
        check_raw_job(j.manifest, j.source or j.name)
        for i, r in enumerate(recs[j.name]):
            if r.get("tree_status") != "ok":
                continue
            n_ok += 1
            t1 = time.time()
            try:
                tree = render(r, j.manifest)
            except (DrawError, OSError):
                raise                   # OSError: a broken host, never a render failure (v5e_draw.draw_target)
            except _RenderFailed as e:
                r["decode_error"] = f"{RENDER_ERROR}{e}"
                n_render_err += 1
                continue
            except Exception as e:  # noqa: BLE001 — a renderer of another shape (tests, the smoke)
                r["decode_error"] = f"{RENDER_ERROR}{type(e).__name__}: {str(e)[:160]}"
                n_render_err += 1
                continue
            finally:
                render_ms.append((time.time() - t1) * 1000)
            items.append(TP.PrintItem((j.name, i), target_of(str(r["target"]), int(r["c"])), tree))
            where.append((j.name, i))
    kw = {k: v for k, v in (("sep", sep), ("width", width)) if v is not None}
    pres = (TP.print_trees(items, check=check, max_requests=max_requests, max_per_module=max_per_module,
                           progress=progress, **kw) if items else None)
    for k, (name, i) in enumerate(where):
        p = pres.for_item(k)
        r = recs[name][i]
        r["tree_print"] = p.status
        r["eq_p"] = p.eq_p
        r["tree_sha"] = p.tree_sha
        if p.failure:
            r["decode_error"] = p.failure
            r["text"] = None
            r["proof_sha"] = None
        else:
            r["text"] = p.printed
            r["proof_sha"] = proof_sha(p.printed)
            r["decode_error"] = None
    summary = {"format": FORMAT, "n_jobs": len(jobs), "n_records": sum(len(v) for v in recs.values()),
               "n_trees_ok": n_ok, "n_render_error": n_render_err, "n_sent": len(items),
               "render_ms_mean": round(statistics.fmean(render_ms), 2) if render_ms else None,
               "print": TP.summarize(pres) if pres is not None else None,
               "wall_s": round(time.time() - t0, 1)}
    return recs, pres, summary


def failure_class(decode_error: str) -> str:
    """`tree_print_failed:<status>` kept whole; `render_error:<type>: …` cut to `render_error`."""
    from scmd.lean.tree_print import FAIL_PREFIX
    e = str(decode_error)
    return e if e.startswith(FAIL_PREFIX) else e.split(":", 1)[0]


def job_counts(records: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """One printed job's own counts: records, ok trees, printed texts, failures by class, `eq_p`."""
    from collections import Counter
    ok = [r for r in records if r.get("tree_status") == "ok"]
    return {"n_records": len(records), "n_trees_ok": len(ok),
            "printed": sum(1 for r in ok if r.get("text") is not None),
            "eq_p_true": sum(1 for r in ok if r.get("eq_p") is True),
            "eq_p_false": sum(1 for r in ok if r.get("eq_p") is False),
            "failures": dict(sorted(Counter(failure_class(r["decode_error"])
                                            for r in ok if r.get("decode_error")).items()))}


def printed_by_entry(*, by: str, oracle: Mapping[str, Any] | None = None,
                     pins: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """The manifest's `printed_by` (`TEXT_LAYER_KEY`): which tool printed the layer, and with which
    scmd-bench checkout/commit/binary (`tree_print.oracle_binary`) and pins (`v5e_verify.check_pins`)."""
    return {"format": FORMAT, "by": by, "oracle": dict(oracle or {}), "pins": dict(pins or {}),
            "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def refuse_existing(out: str | Path) -> None:
    o = Path(out)
    for f in ("draws.jsonl", "manifest.json"):
        if (o / f).exists():
            raise PrintTreesError(f"{o / f} exists; a printed layer is write-once (print into a new directory)")


def write_printed_job(out: str | Path, job: TreeJob, records: Sequence[Mapping[str, Any]],
                      printed_by: Mapping[str, Any], *, prints: Sequence[Mapping[str, Any]] = (),
                      extra: Mapping[str, Any] | None = None, replace: bool = False) -> Path:
    """`<out>/draws.jsonl`, `<out>/prints.jsonl` (the distinct prints of this job, when given) and LAST
    `<out>/manifest.json`: the raw manifest plus `printed_by`, `printed_from` and `print_counts`;
    each with its write-time `<file>.sha256` sidecar (#23). Write-once unless `replace` (the smoke's
    re-entry)."""
    o = Path(out)
    if not replace:
        refuse_existing(o)
    o.mkdir(parents=True, exist_ok=True)
    (o / "draws.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n"
                                           for r in records), encoding="utf-8")
    if prints:
        (o / "prints.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False, sort_keys=True) + "\n"
                                                for p in prints), encoding="utf-8")
    src = Path(job.source) if job.source else None
    man = {**dict(job.manifest), TEXT_LAYER_KEY: dict(printed_by),
           "printed_from": {"job": job.source, "draws_sha256": (file_sha256(src / "draws.jsonl")
                                                                  if src is not None and (src / "draws.jsonl").is_file()
                                                                  else None)},
           "print_counts": job_counts(records), **dict(extra or {})}
    (o / "manifest.json").write_text(json.dumps(man, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    # #23: write-time sha256 sidecars (`scmd.common.sidecar`), the manifest's last, as it is written last
    from scmd.common.sidecar import write_sha256_sidecar
    for f in ("draws.jsonl", "prints.jsonl", "manifest.json"):
        if (o / f).is_file() and (f != "prints.jsonl" or prints):
            write_sha256_sidecar(o / f)
    return o


def prints_of(records: Sequence[Mapping[str, Any]], pres: Any) -> list[dict[str, Any]]:
    """The distinct prints one job's records used (by `(target, tree_sha)`), from the pass's result."""
    if pres is None:
        return []
    keys = {(str(r["target"]), str(r["tree_sha"])) for r in records if r.get("tree_sha")}
    return [p.as_dict() for p in pres.printed if (p.target, p.tree_sha) in keys]


__all__ = ["FORMAT", "PrintTreesError", "RENDER_ERROR", "TreeJob", "check_raw_job", "file_sha256", "is_tree_job",
           "failure_class", "job_counts", "load_job", "print_jobs", "printed_by_entry", "prints_of", "refuse_existing",
           "tree_renderer", "write_printed_job"]
