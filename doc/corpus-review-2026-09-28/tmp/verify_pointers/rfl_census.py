"""rfl_census: every lexical `rfl` in every proof, pointed or not, backed or not, by pattern context.

Answers: (a) is a pattern `rfl` EVER backed by an .ilean reference; (b) how many pattern `rfl`s stay
plain text (rows where no dep ends in `rfl`); (c) rows pointing `rfl` in the proof at all.
"""
import json, pickle, re, sys, time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, "/data/scmd/scratch/v5c-review/tmp/verify_pointers")
import vplib as L

HERE = Path("/data/scmd/scratch/v5c-review/tmp/verify_pointers")
RFL = re.compile(r"(?<![\w.'`])rfl(?![\w'!?])")


def lex_rfl_positions(src):
    """`rfl` atoms outside comments/strings."""
    s = L.strip_comments_strings(src)
    return [m.start() for m in RFL.finditer(s)]


def work(k):
    rows = pickle.load(open(HERE / "rows" / f"chunk_{k:02d}.pkl", "rb"))
    rd = L.reader()
    c = Counter()
    rows_ptr_rfl = rows_pat_ptr = rows_pat_plain = rows_pat_any = rows_pat_backed = 0
    eg_plain, eg_backed = [], []
    for r in rows:
        src = r["proof_source"] or ""
        if "rfl" not in src:
            continue
        deps = r["deps"] or []
        pos = lex_rfl_positions(src)
        if not pos:
            continue
        ex = rd.example(r["row"])
        occ, ok, _ = L.align(src, L.decode_marked(ex["proof"]), deps)
        if not ok:
            c["align_fail"] += 1
            continue
        pr, _sr = L.refs_of(r["ord"])
        ptr_at = {s: (j, e) for j, s, e, w in occ}
        ref_at = {}
        for a, b, cst, fp in pr:
            ref_at.setdefault(a, []).append(cst)
        any_ptr = pat_ptr = pat_plain = pat_any = pat_backed = False
        for p in pos:
            ctx = L.rcases_pattern_context(src, p)
            pointed = p in ptr_at
            backed = p in ref_at
            key = (ctx or "none", "ptr" if pointed else "text", "ref" if backed else "noref")
            c[key] += 1
            if pointed:
                any_ptr = True
            if ctx == "rcases":
                pat_any = True
                if pointed:
                    pat_ptr = True
                else:
                    pat_plain = True
                    if len(eg_plain) < 5:
                        eg_plain.append((r["row"], src[max(0, p - 50):p + 10]))
                if backed:
                    pat_backed = True
                    if len(eg_backed) < 5:
                        eg_backed.append((r["row"], ref_at[p], src[max(0, p - 50):p + 10]))
        rows_ptr_rfl += any_ptr
        rows_pat_ptr += pat_ptr
        rows_pat_plain += pat_plain
        rows_pat_any += pat_any
        rows_pat_backed += pat_backed
    return {"c": {"|".join(k) if isinstance(k, tuple) else k: v for k, v in c.items()},
            "rows_ptr_rfl": rows_ptr_rfl, "rows_pat_ptr": rows_pat_ptr, "rows_pat_plain": rows_pat_plain,
            "rows_pat_any": rows_pat_any, "rows_pat_backed": rows_pat_backed,
            "eg_plain": eg_plain, "eg_backed": eg_backed}


if __name__ == "__main__":
    t0 = time.time()
    tot = Counter()
    agg = Counter()
    egp, egb = [], []
    with Pool(12) as p:
        for out in p.imap_unordered(work, range(48)):
            tot.update(out["c"])
            for k in ("rows_ptr_rfl", "rows_pat_ptr", "rows_pat_plain", "rows_pat_any", "rows_pat_backed"):
                agg[k] += out[k]
            egp += out["eg_plain"]
            egb += out["eg_backed"]
    res = {"by_context_pointed_backed": dict(sorted(tot.items())), **agg,
           "eg_plain": egp[:12], "eg_backed": egb[:12], "elapsed": round(time.time() - t0, 1)}
    json.dump(res, open(HERE / "rfl_census.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(res, indent=1, ensure_ascii=False))
