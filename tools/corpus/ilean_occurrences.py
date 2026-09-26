"""Write `occurrences.jsonl`: Lean's own resolved references inside every proof, from `.ilean`s.

    python tools/corpus/ilean_occurrences.py --records R --workspace WS --out DIR \
        [--keep names.txt] [--workers 16]

The M1 side of pointer rules v3 (`scmd.lean.ilean`). One line per proof-bearing declaration:
`{"mod", "n", "refs": [[start, end, const], ...]}` in proof-relative CODEPOINT offsets, constants
demangled; plus `stmt_refs_raw` (statement-relative) and `target_refs` — the same references carried
into the TARGET text the build encodes, through `scmd.data.premise.from_source_with_map` (attributes,
keyword and the written name dropped, whitespace collapsed; the declaration's own name excluded).
`proof_cont` / `proof_label` / `stmt_cont` / `target_cont` index the references that are not a written name's
first piece (field notation after a `.`, case-alternative labels) — what the deps rule excludes.
`DIR/occurrences.meta.json` records the workspace, its git pins, per-check counts and the
artifact's own sha256 — the build folds that sha into `corpus_id` (`--resolved-refs`).

THE GATE, checked per module and never papered over: the source file under WS must hash to the
record's `source_sha256`. canon_v9 was extracted on GCP and the `.ilean`s were built on node1 at
the same pins; a module whose bytes differ is REFUSED (counted, no line written), because a range
from one file's build means nothing against another file's text. Seeded 500-declaration check,
2026-09-25: 500/500 sources hash-identical, 476/476 declaration ranges equal after the line/UTF-16
shift (24 names absent: 18 privates, stored mangled, and 6 generated declarations).

Keyed by `(module, full_name)`, which is unique within one module's environment — asserted while
writing — and never joined across modules by name.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import os
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.lean import ilean  # noqa: E402

_A: argparse.Namespace | None = None
_KEEP: frozenset[str] | None = None


def lib_root(ws: Path, library: str) -> Path:
    """Where `lake` put a library's `.ilean`s: mathlib under its package, FLT's own under `.lake`."""
    if library == "mathlib":
        return ws / ".lake" / "packages" / "mathlib" / ".lake" / "build" / "lib" / "lean"
    return ws / ".lake" / "build" / "lib" / "lean"


def _work(rng: tuple[int, int]):
    a = _A
    lo, hi = rng
    lines, st = [], Counter()
    with open(a.records, "rb") as f:
        f.seek(lo)
        if lo:
            f.readline()
        while f.tell() <= hi:
            raw = f.readline()
            if not raw:
                break
            rec = json.loads(raw)
            decls = [d for d in rec.get("decls") or () if d.get("proof_source")]
            if _KEEP is not None:
                decls = [d for d in decls if d.get("full_name") in _KEEP]
            if not decls:
                continue
            st["modules"] += 1
            fpath = Path(decls[0].get("file") or "")
            if not fpath.is_file():
                st["refused:file_missing"] += 1
                continue
            text = fpath.read_text(encoding="utf-8")
            if hashlib.sha256(text.encode("utf-8")).hexdigest() != rec.get("source_sha256"):
                st["refused:sha_mismatch"] += 1
                continue
            ip = ilean.ilean_path(rec["module"], lib_root(Path(a.workspace), rec.get("library", "")))
            if not ip.is_file():
                st["refused:ilean_missing"] += 1
                continue
            _decls, usages = ilean.read_ilean(ip)
            sub = dict(rec, decls=decls)
            out, s = ilean.module_decl_refs(sub, text, usages)
            st.update(s)
            by_name = {d["full_name"]: d for d in decls}
            for dr in out:
                proof = by_name[dr.full_name]["proof_source"]
                row = {"mod": dr.module, "n": dr.full_name, "refs": dr.refs,
                       **_flags("proof", proof, dr.refs, labels=True)}
                if dr.stmt_refs is not None:
                    stmt = by_name[dr.full_name].get("stmt_source") or ""
                    row["stmt_refs_raw"] = dr.stmt_refs
                    row.update(_flags("stmt", stmt, dr.stmt_refs, labels=False))
                    tgt, trefs = _to_target(dr.full_name, stmt, dr.stmt_refs, st)
                    row["target_refs"] = trefs
                    row.update(_flags("target", tgt, trefs, labels=False))
                lines.append(row)
    return lines, st


def _flags(where: str, text: str, refs, *, labels: bool) -> dict:
    """Indices of references that are not a WRITTEN name's first piece, for the deps rule (C1).

    `<where>_cont`: the reference follows a `.` — the second piece of a dotted atom
    (`Subtype.coe_inj.symm`'s `symm` -> `Iff.symm`), i.e. field notation, which names the constant
    through a term's type rather than writing it. `proof_label`: a case-alternative label
    (`| zero =>`), the constitution's row-2 exemption — a label, not a citation. Recorded as index
    lists beside `refs` so the `refs` triples keep the shape `load_resolved_refs` reads.
    """
    from scmd.tok.align import _is_alternative_label
    cont = [i for i, (s0, _e, _c) in enumerate(refs) if s0 > 0 and text[s0 - 1] == "."]
    out = {f"{where}_cont": cont}
    if labels:
        out[f"{where}_label"] = [i for i, (s0, e0, _c) in enumerate(refs)
                                 if _is_alternative_label(text, s0, e0)]
    return out


def _to_target(name: str, stmt: str, refs, st: Counter) -> tuple[str, list]:
    """Statement references -> TARGET-relative ones, through the build's own rendering map
    (`scmd.data.premise.from_source_with_map`, which refuses to differ from `_from_source`). A
    reference in a dropped part (attributes, keyword, the written name) is not carried; a mapped
    range whose target text is not the written text is dropped and counted."""
    from scmd.data.premise import from_source_with_map
    try:
        tgt, m = from_source_with_map(name, stmt)
    except ValueError:
        st["target_map_refused"] += 1
        return "", []
    out = []
    for s0, e0, c in refs:
        a, b = m[s0], m[e0 - 1]
        if a < 0 or b < 0:
            st["target_ref_in_dropped_part"] += 1
            continue
        if tgt[a:b + 1] != stmt[s0:e0]:
            st["target_ref_text_mismatch"] += 1
            continue
        out.append((a, b + 1, c))
    st["target_refs"] += len(out)
    return tgt, out


def _git(ws: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(ws), *args], capture_output=True, text=True)
    return r.stdout.strip()


def main() -> int:
    global _A, _KEEP
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--records", type=Path, required=True)
    ap.add_argument("--workspace", type=Path, required=True, help="the lake workspace whose build wrote the .ileans")
    ap.add_argument("--keep", type=Path, help="restrict to these declaration names (a mini keep list)")
    ap.add_argument("--workers", type=int, default=min(16, os.cpu_count() or 1))
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    _A = a
    if a.keep:
        _KEEP = frozenset(x for x in a.keep.read_text(encoding="utf-8").split() if x)
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    size = a.records.stat().st_size
    step = size // (a.workers * 8) + 1
    ranges = [(i, min(i + step, size)) for i in range(0, size, step)]
    st: Counter = Counter()
    keys: set[tuple[str, str]] = set()
    path = a.out / "occurrences.jsonl"
    with path.open("w", encoding="utf-8") as fo, mp.get_context("fork").Pool(a.workers) as pool:
        for lines, s in pool.imap(_work, ranges):
            st.update(s)
            for ln in lines:
                k = (ln["mod"], ln["n"])
                if k in keys:
                    raise SystemExit(f"REFUSED: ({k[0]}, {k[1]}) twice — the key is not unique")
                keys.add(k)
                fo.write(json.dumps(ln, ensure_ascii=False) + "\n")
    meta = {"by": "tools/corpus/ilean_occurrences.py", "records": str(a.records),
            "workspace": str(a.workspace), "workspace_head": _git(a.workspace, "rev-parse", "HEAD"),
            "mathlib_head": _git(a.workspace / ".lake" / "packages" / "mathlib", "rev-parse", "HEAD"),
            "keep": str(a.keep or ""), "n_decls": len(keys), "counts": dict(st),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "elapsed_s": round(time.time() - t0, 1)}
    (a.out / "occurrences.meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
