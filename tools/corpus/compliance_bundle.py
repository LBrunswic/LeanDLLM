"""Assemble the compliance subset's rows from a shard, as `RowView`s the constitution's checks read.

    python tools/corpus/compliance_bundle.py \
        --subset  tests/fixtures/compliance_subset.json \
        --shard   /data/scmd/shards/corpus_v5b \
        --records /data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl \
        --deps    /data/scmd/corpus/v5_p2m_gcp/canon_v9/deps.jsonl \
        --out     /data/scmd/compliance/<corpus_id>/bundle.json

A bundle is the SUBJECT of `tests/compliance/`: every shard row whose declaration is a subset member
— positionally, every row carrying that name (Article 9; `decls.txt` repeats names by construction)
— decoded with the tokenizer the shard declares, each pointer replaced by the sentinel, plus the
scope (`opens`, `prefix_source`, module) its record carries and the deps record the build read, or
`null` where it had none. Nothing is judged here; judging is the tests' job.

The bundle names the shard's `corpus_id` and the subset's sha256, so a test can refuse a bundle
built from another subset. A member the shard does not contain is listed in `absent`, not skipped:
the build refusing a row is an outcome the constitution cares about (Article 6), so absence is data.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.data.compliance import POINTER_SENTINEL  # noqa: E402
from scmd.data.shard import ShardReader  # noqa: E402
from scmd.tok import artifacts  # noqa: E402
from scmd.tok.pure import PureTokenizer  # noqa: E402

_WANT: set[str] = set()


def _tokenizer_for(tokenizer_id: str) -> PureTokenizer:
    for key in artifacts.ARTIFACTS:
        try:
            if artifacts.tokenizer_id(key) == tokenizer_id:
                return PureTokenizer.from_file(artifacts.artifact_path(key))
        except Exception:  # noqa: BLE001 — a legacy artifact without a tokenizer file
            continue
    raise SystemExit(f"no committed tokenizer has id {tokenizer_id[:16]}")


def _decode(tok: PureTokenizer, ids: list[int], vocab: int) -> tuple[str, int]:
    parts, run, n = [], [], 0
    for x in ids:
        if x >= vocab:
            n += 1
            if run:
                parts.append(tok.decode(run))
                run = []
            parts.append(POINTER_SENTINEL)
        else:
            run.append(x)
    if run:
        parts.append(tok.decode(run))
    return "".join(parts), n


def _scan(rng: tuple[str, int, int]) -> dict[str, dict[str, Any]]:
    path, lo, hi = rng
    out: dict[str, dict[str, Any]] = {}
    with open(path, "rb") as f:
        f.seek(lo)
        if lo:
            f.readline()
        while f.tell() <= hi:
            off = f.tell()
            raw = f.readline()
            if not raw:
                break
            if not any(w.encode() in raw for w in _WANT):
                continue
            r = json.loads(raw)
            for d in r.get("decls", ()):
                if d.get("full_name") in _WANT:
                    out[d["full_name"]] = {"_off": off, "module": d.get("module", r.get("module")),
                                           "source_name": d.get("source_name", ""),
                                           "opens": d.get("opens") or [],
                                           "prefix_source": d.get("prefix_source") or ""}
    return out


def _init(want: set[str]) -> None:
    _WANT.update(want)


def _scan_file(path: str, want: set[str], workers: int) -> dict[str, dict[str, Any]]:
    size = os.path.getsize(path)
    step = size // (workers * 8) + 1
    got: dict[str, dict[str, Any]] = {}
    with mp.Pool(workers, initializer=_init, initargs=(want,)) as pool:
        for part in pool.imap_unordered(_scan, [(path, i, min(i + step, size))
                                                for i in range(0, size, step)]):
            for k, v in part.items():
                # An append log: the last line wins (WR-128).
                if k not in got or v["_off"] > got[k]["_off"]:
                    got[k] = v
    return got


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    for k in ("subset", "shard", "records", "deps", "out"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--ambient", default=None,
                    help="the corpus's declared ambient constants (Article 2(a)2): a JSON list of "
                         "exact names. REQUIRED: pass a file holding [] for a corpus that declares "
                         "none — every corpus built before amendment row 3")
    a = ap.parse_args()
    if a.ambient is None:
        raise SystemExit("--ambient is required (Article 6: a missing declaration is not an empty one)")
    declared = json.loads(Path(a.ambient).read_text(encoding="utf-8"))
    if not (isinstance(declared, list) and all(isinstance(x, str) for x in declared)):
        raise SystemExit("--ambient must hold a JSON list of exact constant names")

    subset = json.loads(Path(a.subset).read_text(encoding="utf-8"))
    member_class: dict[str, list[str]] = {}
    for cls, c in subset["classes"].items():
        for m in c["members"]:
            member_class.setdefault(m["full_name"], []).append(cls)
    want = set(member_class)

    manifest = json.loads(Path(a.shard, "manifest.json").read_text(encoding="utf-8"))
    vocab = int(manifest["geometry"]["vocab_size"])
    tok = _tokenizer_for(manifest["tokenizer_id"])
    reader = ShardReader(a.shard, check_geometry=False)

    records = _scan_file(a.records, want, a.workers)
    deps: dict[str, dict[str, Any]] = {}
    boundary_digest = None
    with open(a.deps, encoding="utf-8") as f:
        for line in f:
            if not any(w in line for w in want):
                continue
            r = json.loads(line)
            for d in r.get("decls", ()):
                if d["full_name"] in want:
                    deps[d["full_name"]] = d
                    boundary_digest = r.get("boundary_digest", boundary_digest)

    rows: list[dict[str, Any]] = []
    found: set[str] = set()
    for i, name in enumerate(reader.decls):
        if name not in want:
            continue
        found.add(name)
        ex = reader.example(i)
        proof, n_ptr = _decode(tok, [int(x) for x in ex["proof"]], vocab)
        target, _ = _decode(tok, [int(x) for x in ex["target"]], vocab)
        rec = records.get(name, {})
        d = deps.get(name)
        rows.append({
            "row": i, "name": name, "classes": member_class[name],
            "module": rec.get("module", ""), "source_name": rec.get("source_name", ""),
            "opens": rec.get("opens", []), "prefix_source": rec.get("prefix_source", ""),
            "target": target, "proof": proof, "n_pointers": n_ptr,
            "deps": None if d is None else list(d.get("deps", [])),
            "deps_boundary_digest": None if d is None else d.get("boundary_digest", boundary_digest),
        })
    body = {"subset_sha256": subset["sha256"], "corpus_id": manifest["corpus_id"],
            "shard": str(a.shard), "records": str(a.records), "deps": str(a.deps),
            "declared_ambient": sorted(set(declared)), "declared_ambient_source": str(a.ambient),
            "rows": rows, "absent": sorted(want - found),
            "no_record_found": sorted(n for n in found if n not in records)}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(body, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"rows={len(rows)} members={len(want)} absent={len(body['absent'])} "
          f"no_record={len(body['no_record_found'])} -> {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
