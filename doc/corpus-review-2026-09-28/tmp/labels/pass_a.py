"""Pass A (labels lane, v5c review): one parallel read of canon_v9/records.jsonl.

Writes /data/scmd/scratch/v5c-review/tmp/labels/pass_a.pkl:
  lines:  [(byte_offset, n_decls, module)]  in file order (so a worker can start mid-file with the
          right global declaration ordinal)
  decls:  name -> list of (ordinal, module, is_private, has_pp_type)  for every declaration
Analysis, not evidence. No Lean.
"""
import json
import multiprocessing as mp
import os
import pickle
import sys
import time
from pathlib import Path

REC = Path("/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl")
OUT = Path("/data/scmd/scratch/v5c-review/tmp/labels/pass_a.pkl")


def work(rng):
    lo, hi = rng
    out = []
    with open(REC, "rb") as f:
        f.seek(lo)
        if lo:
            f.readline()
        while True:
            off = f.tell()
            if off > hi:
                break
            raw = f.readline()
            if not raw:
                break
            r = json.loads(raw)
            ds = r.get("decls") or ()
            out.append((off, len(ds), r.get("module") or "",
                        [(d.get("full_name") or "", d.get("module") or r.get("module") or "",
                          bool(d.get("is_private")), bool(d.get("pp_type"))) for d in ds]))
    return out


def main():
    t0 = time.time()
    size = REC.stat().st_size
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    step = size // (nw * 8) + 1
    ranges = [(i, min(i + step, size)) for i in range(0, size, step)]
    lines, decls = [], {}
    ordinal = 0
    with mp.get_context("fork").Pool(nw) as pool:
        for chunk in pool.imap(work, ranges):
            for off, n, mod, ds in chunk:
                lines.append((off, n, mod))
                for name, dmod, priv, pp in ds:
                    decls.setdefault(name, []).append((ordinal, dmod, priv, pp))
                    ordinal += 1
    OUT.write_bytes(pickle.dumps({"lines": lines, "decls": decls, "n_decls": ordinal},
                                 protocol=pickle.HIGHEST_PROTOCOL))
    print(f"lines {len(lines)} decls {ordinal} names {len(decls)} in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
