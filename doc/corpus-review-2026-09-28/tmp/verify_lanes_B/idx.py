"""verify_lanes_B: my own index of canon_v9/records.jsonl.

Parallel byte-range scan; each worker returns per-line (byte offset, decl tuples); the parent
orders by offset and assigns the global declaration ordinal (every decl of every line counts,
as scmd.tok.corpus.iter_blocks(with_ord=True) does).

Writes idx_blocks.pkl: {ord: (module, full_name, file, library, stmt_source, proof_source, is_thm)}
for every decl with a proof_source, and idx_types.pkl: {name: (pp_type, stmt_source)} = FIRST
record carrying the name and a non-empty pp_type (premise_universe's rule), plus idx_all.pkl
{ord: (module, full_name)} for every decl.
"""
import json, os, sys, pickle, time
import multiprocessing as mp

REC = "/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl"
OUT = "/data/scmd/scratch/v5c-review/tmp/verify_lanes_B"


def work(rng):
    lo, hi = rng
    res = []
    with open(REC, "rb") as f:
        f.seek(lo)
        if lo:
            f.readline()
        while True:
            pos = f.tell()
            if pos > hi:
                break
            raw = f.readline()
            if not raw:
                break
            rec = json.loads(raw)
            mod = rec.get("module") or ""
            lib = rec.get("library") or ""
            ds = []
            for d in rec.get("decls") or ():
                ds.append((d.get("module") or mod, d.get("full_name"), d.get("file") or "", lib,
                           d.get("stmt_source") or "", d.get("proof_source") or "",
                           bool(d.get("is_thm")), d.get("pp_type") or ""))
            res.append((pos, ds))
    return res


def main():
    t0 = time.time()
    size = os.path.getsize(REC)
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    step = size // (nw * 6) + 1
    ranges = [(i, min(i + step, size)) for i in range(0, size, step)]
    lines = []
    with mp.get_context("fork").Pool(nw) as pool:
        for r in pool.imap_unordered(work, ranges):
            lines.extend(r)
    lines.sort(key=lambda x: x[0])
    # a line straddling a boundary is read by exactly one worker (the one whose range holds its start)
    offs = [p for p, _ in lines]
    assert len(offs) == len(set(offs)), "duplicate line offsets"
    print("lines", len(lines), "t", round(time.time() - t0, 1), flush=True)
    blocks, types, allk = {}, {}, {}
    o = 0
    for _, ds in lines:
        for (mod, name, fil, lib, st, pr, isthm, pp) in ds:
            allk[o] = (mod, name)
            if pr:
                blocks[o] = (mod, name, fil, lib, st, pr, isthm)
            if pp and name not in types:
                types[name] = (pp, st)
            o += 1
    print("decls", o, "blocks(with proof)", len(blocks), "types", len(types), flush=True)
    with open(f"{OUT}/idx_blocks.pkl", "wb") as f:
        pickle.dump(blocks, f, protocol=5)
    with open(f"{OUT}/idx_types.pkl", "wb") as f:
        pickle.dump(types, f, protocol=5)
    with open(f"{OUT}/idx_all.pkl", "wb") as f:
        pickle.dump(allk, f, protocol=5)
    print("done", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
