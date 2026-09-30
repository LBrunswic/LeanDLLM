"""Fetch records.jsonl declarations by global ordinal, in parallel, using pass_a's line index.

    from fetch import fetch
    got = fetch({ordinals}, keys=("full_name", "module", "stmt_source", "pp_type", "proof_source"))

Analysis helper for the labels lane. No Lean.
"""
import bisect
import json
import multiprocessing as mp
import pickle
from pathlib import Path

REC = Path("/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl")
TMP = Path("/data/scmd/scratch/v5c-review/tmp/labels")
_A = None


def _index():
    global _A
    if _A is None:
        A = pickle.loads((TMP / "pass_a.pkl").read_bytes())
        offs, firsts = [], []
        o = 0
        for off, n, _m in A["lines"]:
            offs.append(off)
            firsts.append(o)
            o += n
        _A = (offs, firsts)
    return _A


_JOB = None


def _work(args):
    line_ids, want, keys = args
    offs, firsts = _JOB
    out = {}
    with open(REC, "rb") as f:
        for li in line_ids:
            f.seek(offs[li])
            r = json.loads(f.readline())
            base = firsts[li]
            for k, d in enumerate(r.get("decls") or ()):
                o = base + k
                if o in want:
                    rec = {kk: d.get(kk) for kk in keys}
                    if "module" in keys and not rec.get("module"):
                        rec["module"] = r.get("module")
                    rec["_line_module"] = r.get("module")
                    out[o] = rec
    return out


def fetch(ordinals, keys=("full_name", "module", "stmt_source", "pp_type", "proof_source"),
          workers=8):
    global _JOB
    offs, firsts = _index()
    _JOB = (offs, firsts)
    want = set(int(x) for x in ordinals)
    lines = sorted({bisect.bisect_right(firsts, o) - 1 for o in want})
    n = max(1, len(lines) // (workers * 4) + 1)
    chunks = [lines[i:i + n] for i in range(0, len(lines), n)]
    out = {}
    with mp.get_context("fork").Pool(workers) as pool:
        for part in pool.imap_unordered(_work, [(c, want, keys) for c in chunks]):
            out.update(part)
    return out
