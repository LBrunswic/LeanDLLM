"""`[S43d]`'s DATABASE rows, measured on a released v5d database through the vendored reader.

    PYTHONPATH=$PWD PYTHONNOUSERSITE=1 python tools/corpus/v5d_db_audit.py <release-dir> <out.json>

The database is scmd-bench's. This audit reads only what the release ships:
- the database files, through `scmd/data/vendor/scmdb_reader.py`;
- the build's own accounting of its text layer (`ELAB.json`, `SOURCES.json`, `RENDER.json`);
- the build's verdicts (`VALIDATE.json`, `ROUNDTRIP.json`).
It never reads a build store, and imports nothing from scmd-bench but the vendored reader.

Where a row can be re-derived, the audit re-derives it with an instrument the builder does not use:
- `db_verify_ok` runs the reader's `verify()` again here. It does not trust `VALIDATE.json`;
- `db_comment_chars` measures every render and every served proof with LeanDLLM's own comment lexer
  (`scmd.data.compliance.comment_spans`), not the reader's `has_comment`;
- `db_text_provenance_occurrences` and `db_noncanonical_locals` are recounted from the records.
The elaboration rows (`db_elab_*`, `db_env_type_agreement_frac`, `db_ilean_agreement_frac`) can
only be READ: re-elaborating 39k modules is the build. They come from `ELAB.json`/`SOURCES.json` with
their provenance.

Two definitions that are choices, and what each is:
- The row populations are the theorems the SOURCE writes, the rows whose module was elaborated
  (`ok` + `refused`). This is the definition the pre-registration's own probe used
  (scmd-bench `probes/refusal_rates.py`). `not_written` twins, `elab_failed` and `not_elaborated`
  rows are counted beside it, never inside it.
- `db_strip_fail_frac` is an UPPER BOUND. The database records no un-blanked control, so a refused
  row counts when its raw (blanked, un-renamed) row also failed AND its proof span held a comment.
  Blanking is the only change between the source and the raw row that a comment can matter to.

NOT A GATED MEASUREMENT by itself: `scmd/report/s43d.py` turns its JSON into `[S43d]` rows.
"""
from __future__ import annotations

import collections
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scmd.data.compliance import CANONICAL_LOCAL, comment_spans  # noqa: E402
from scmd.data.vendor import scmdb_reader as R  # noqa: E402

#: Provenances that are not a text match: every info-tree kind, and `syntax`. A `syntax` occurrence
#: is an identifier of the command's syntax that no info node accounts for (Lean records nothing for
#: an aesop rule name or the type of `(by tac : T)`: GAP-M2-036). scmd-bench resolves it with Lean's
#: own resolver in the declaration's scope. It is a node of the syntax tree, never a text match, so
#: `[S43d].db_text_provenance_occurrences_max` (no reference span comes from text matching) does not
#: count it. A database built before scmd-bench resolved such identifiers has none.
NOT_TEXT_PROVS = {"term", "field", "auxlocal", "fvar", "option", "docelab", "syntax"}
ACCEPTED = {"exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux", "defeq_inst"}


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def _chars(text: str) -> int:
    return sum(s.end - s.start for s in comment_spans(text))


def audit(release: Path, run_verify: bool = True, log=print) -> dict:
    db = R.Database(release)
    m = db.manifest
    out: dict = {"release": str(release), "database_id": db.database_id, "format": m.get("format"),
                 "corpus": m.get("corpus"), "has_text": db.has_text,
                 "reader_sha256": _sha256(Path(R.__file__))}
    for name in ("ELAB", "SOURCES", "RENDER", "VALIDATE", "ROUNDTRIP"):
        p = release / f"{name}.json"
        out[name.lower()] = json.loads(p.read_text()) if p.exists() else None

    # ---- the reader's verify, re-run here ----------------------------------------------------
    if run_verify:
        t0 = time.time()
        res = db.verify()
        out["verify"] = {"ok": bool(res["_summary"]["ok"]), "seconds": round(time.time() - t0, 1),
                         "failed": sorted(k for k, v in res.items() if k != "_summary" and not v["ok"]),
                         "checks": {k: v for k, v in res.items() if k != "_summary"}}
        log(f"verify {out['verify']['ok']} in {out['verify']['seconds']} s")

    # ---- text rows: the populations and the refusals -----------------------------------------
    T = list(db.text_rows())
    status = collections.Counter(t["status"] for t in T)
    refused = [t for t in T if t["status"] == "refused"]
    by_check = collections.Counter(t.get("check") for t in refused)
    written = status["ok"] + status["refused"]
    out["rows"] = {"n": len(T), "by_status": dict(sorted(status.items())), "written": written,
                   "render_fail": by_check.get("no_render", 0),
                   "row_check_refused": sum(n for c, n in by_check.items() if c != "no_render"),
                   "refused_by_check": dict(sorted((str(k), v) for k, v in by_check.items()))}

    # ---- comments: every render and every served proof, by LeanDLLM's own lexer --------------
    n_render_chars = n_render_texts = n_proof_chars = n_proof_texts = 0
    noncanon = 0
    n_renders = 0
    for r in db.renders():
        n_renders += 1
        if r.get("text"):
            c = _chars(r["text"])
            n_render_chars += c
            n_render_texts += c > 0
        if r.get("status") in ACCEPTED:
            noncanon += sum(1 for loc in r.get("locals") or ()
                            if not CANONICAL_LOCAL.match(R.display_parts(loc[3]))
                            and "_scmdb" not in R.display_parts(loc[3]))
    for t in T:
        if t.get("proof"):
            c = _chars(t["proof"])
            n_proof_chars += c
            n_proof_texts += c > 0
        noncanon += sum(1 for _, b in (t.get("renamed") or ()) if not CANONICAL_LOCAL.match(b))
    out["comments"] = {"render_chars": n_render_chars, "renders_with_comment": n_render_texts,
                       "proof_chars": n_proof_chars, "proofs_with_comment": n_proof_texts,
                       "n_renders": n_renders}
    out["noncanonical_locals"] = noncanon

    # ---- the records: provenance of every occurrence, and comments inside proof spans ---------
    provs = collections.Counter()
    commented_rows: set[int] = set()
    by_module = collections.defaultdict(list)
    for t in refused:
        by_module[t["module"]].append(t)
    for f in sorted((release / "text" / "modules").glob("*.jsonl")):
        mod = f.name[:-len(".jsonl")]
        mine = {t["c"]: t for t in by_module.get(mod, ())}
        spans, comments = {}, []
        for o in R._jsonl(f):
            if o["t"] == "occ":
                provs[o["prov"]] += 1
            elif o["t"] == "comment":
                comments.append((o["s"], o["e"]))
            elif o["t"] == "decl" and mine and "value" in o["regions"]:
                for c in o["consts"]:
                    if c in mine:
                        spans[c] = (o["regions"]["value"][0], o["e"])
        for c, (s, e) in spans.items():
            if any(b > s and a < e for a, b in comments):
                commented_rows.add(mine[c]["row"])
    out["occurrences"] = {"by_prov": dict(sorted(provs.items())),
                          "from_text": sum(n for p, n in provs.items() if p not in NOT_TEXT_PROVS)}
    strip_upper = [t["row"] for t in refused
                   if t.get("raw") not in (None, "") and t["raw"] not in ACCEPTED and t["row"] in commented_rows]
    out["strip_fail_upper"] = {"n": len(strip_upper), "rows": strip_upper[:50],
                               "refused_with_comment_in_span": len(commented_rows)}
    return out


def main() -> int:
    release, dest = Path(sys.argv[1]), Path(sys.argv[2])
    doc = audit(release, run_verify="--no-verify" not in sys.argv)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({k: doc[k] for k in ("database_id", "rows", "comments", "noncanonical_locals",
                                          "strip_fail_upper")}, ensure_ascii=False)[:2000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
