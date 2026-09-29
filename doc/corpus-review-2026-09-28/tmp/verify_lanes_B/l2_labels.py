"""verify_lanes_B L2: structure-instance FIELD LABELS as BASE slots and pointers.

Data path (different from the labels lane, which read occurrences.jsonl + its own pass_b3 decode):
  * references: the atlas `ref` table (atlas.sqlite), statement refs in stmt_source coordinates,
    proof refs in proof_source coordinates, `first_piece` flag;
  * pointers: my own decoder/aligner's spans (t1_ptrs.npz);
  * the label test: my own detector on the SOURCE text (newlines intact, also for targets: target
    pointers are mapped back to stmt_source through from_source_with_map's inverse).

Field label := an identifier at a field position -- first token of its line, or right after `{`, `,`,
`with`, `where` -- followed on the same line by zero or more binder tokens (identifiers, `_`,
bracket groups) and then `:=`.
"""
import sys, os, json, pickle, sqlite3, time, random
import numpy as np
import multiprocessing as mp
from collections import Counter, defaultdict

sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
OUT = os.path.dirname(os.path.abspath(__file__))
SH = "/data/scmd/shards/corpus_v5c"
DEPS = "/data/scmd/data/v5c/deps_ilean_v5c.jsonl"
OPEN = {"(": ")", "[": "]", "{": "}", "⟨": "⟩", "⦃": "⦄"}


def letterlike(o):
    return ((0x3b1 <= o <= 0x3c9 and o != 0x3bb) or (0x391 <= o <= 0x3a9 and o not in (0x3a0, 0x3a3))
            or (0x3ca <= o <= 0x3fb) or (0x1f00 <= o <= 0x1ffe) or (0x2100 <= o <= 0x214f)
            or (0x1d49c <= o <= 0x1d59f))


def id_rest(c):
    o = ord(c)
    return (("a" <= c <= "z") or ("A" <= c <= "Z") or c == "_" or letterlike(o) or ("0" <= c <= "9")
            or c in "'!?." or (0x2080 <= o <= 0x2089) or (0x2090 <= o <= 0x209c) or (0x1d62 <= o <= 0x1d6a)
            or c in "«»")


def left_field_position(t, s):
    i = s - 1
    while i >= 0 and t[i] in " \t":
        i -= 1
    if i < 0 or t[i] == "\n":
        return "line_start"
    if t[i] in "{,":
        return t[i]
    for kw in ("with", "where"):
        if t.endswith(kw, 0, i + 1) and (i - len(kw) < 0 or not id_rest(t[i - len(kw)])):
            return kw
    return None


def right_assign(t, e):
    j, n = e, len(t)
    steps = 0
    while j < n and steps < 40:
        steps += 1
        while j < n and t[j] in " \t":
            j += 1
        if j >= n or t[j] == "\n":
            return False
        if t.startswith(":=", j):
            return True
        c = t[j]
        if c in OPEN:
            close, depth, k = OPEN[c], 0, j
            while k < n:
                if t[k] == c:
                    depth += 1
                elif t[k] == close:
                    depth -= 1
                    if depth == 0:
                        break
                elif t[k] == "\n" and k - j > 200:
                    return False
                k += 1
            if k >= n:
                return False
            j = k + 1
            continue
        if id_rest(c) and c != ".":
            while j < n and id_rest(t[j]):
                j += 1
            continue
        return False
    return False


def field_label(t, s, e):
    """-> position kind or None."""
    pos = left_field_position(t, s)
    if pos is None:
        return None
    return pos if right_assign(t, e) else None


def inv_map(m):
    """from_source_with_map's m: stmt index -> target index (or -1). Invert to target -> stmt."""
    inv = {}
    for si, ti in enumerate(m):
        if ti >= 0:
            inv[ti] = si
    return inv


def work(args):
    rows, ptr_rows = args
    from scmd.data.premise import from_source_with_map
    import leanlex
    con = sqlite3.connect(f"file:{SH}/atlas.sqlite?mode=ro", uri=True)
    lo = min(r[5] for r in rows)
    hi = max(r[5] for r in rows)
    refs = defaultdict(list)
    for (o, const, where, cs, ce, fp) in con.execute(
            "select decl_ord,const,\"where\",char_start,char_end,first_piece from ref "
            "where decl_ord between ? and ?", (lo, hi)):
        refs[o].append((const, where, cs, ce, fp))
    con.close()
    c = Counter()
    samples = defaultdict(list)
    label_only = []   # (row, j, dep)
    unpointed = []    # (row, j, dep, label_only?)
    for (row, name, stmt, proof, deps, o) in rows:
        tgt, m = from_source_with_map(name, stmt)
        inv = inv_map(m)
        LS = leanlex.field_label_starts(stmt, "stmt")
        LP = leanlex.field_label_starts(proof, "proof")
        ps = ptr_rows.get(row, ())
        pointed = set()
        # pointers on labels
        for (stream, j, cs, ce) in ps:
            pointed.add(j)
            if stream == 1:
                k = LP.get(cs)
                if k:
                    c["proof_ptr_on_label"] += 1
                    c[f"proof_ptr_on_label_{k}"] += 1
                    if len(samples["proof_ptr"]) < 400:
                        samples["proof_ptr"].append((row, name, deps[j], proof[max(0, cs - 60):cs] + "⟦" + proof[cs:ce] + "⟧" + proof[ce:ce + 40]))
            else:
                si = inv.get(cs)
                if si is None:
                    c["target_ptr_unmapped"] += 1
                    continue
                se = si + (ce - cs)
                k = LS.get(si)
                if k:
                    c["target_ptr_on_label"] += 1
                    c[f"target_ptr_on_label_{k}"] += 1
                    if len(samples["target_ptr"]) < 400:
                        samples["target_ptr"].append((row, name, deps[j], stmt[max(0, si - 60):si] + "⟦" + stmt[si:se] + "⟧" + stmt[se:se + 40]))
        c["ptrs_seen"] += len(ps)
        # slots justified only by labels
        dset = {d: i for i, d in enumerate(deps)}
        just = defaultdict(lambda: [0, 0])  # dep -> [n_label, n_nonlabel]
        kinds = defaultdict(set)
        for (const, where, cs, ce, fp) in refs.get(o, ()):
            if not fp or const not in dset:
                continue
            if where == "statement":
                if cs >= len(m) or m[cs] < 0:
                    continue  # dropped part (attributes, keyword, the written name)
                t = stmt
            else:
                t = proof
            kk = (LS if t is stmt else LP).get(cs)
            if kk:
                just[const][0] += 1
                kinds[const].add(("s" if t is stmt else "p") + ":" + kk)
            else:
                just[const][1] += 1
        for d, j in dset.items():
            nl, nn = just.get(d, (0, 0))
            if nl + nn == 0:
                c["slot_no_first_piece_ref"] += 1
                if len(samples["noref"]) < 50:
                    samples["noref"].append((row, name, d))
            lo_ = nl > 0 and nn == 0
            if lo_:
                c["slot_label_only"] += 1
                label_only.append((row, j))
                for kk in sorted(kinds[d]):
                    c["lo_kind_" + kk] += 1
                c["lo_combo_" + "+".join(sorted(kinds[d]))] += 1
                if len(samples["label_only"]) < 400:
                    samples["label_only"].append((row, name, d, sorted(kinds[d])))
            if j not in pointed:
                c["slot_unpointed"] += 1
                c["slot_unpointed_label_only" if lo_ else ("slot_unpointed_noref" if nl + nn == 0 else "slot_unpointed_other")] += 1
                unpointed.append((row, j, int(lo_), int(nl + nn == 0)))
                if not lo_ and len(samples["unpointed_other"]) < 60:
                    samples["unpointed_other"].append((row, name, d, nl, nn))
        c["slots"] += len(deps)
    return c, label_only, unpointed, dict(samples)


def main():
    t0 = time.time()
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    blocks = pickle.load(open(f"{OUT}/idx_blocks.pkl", "rb"))
    pa = np.fromfile(f"{SH}/prov.u16", dtype=np.uint16)
    ords = (pa[0::2].astype(np.int64) << 16) | pa[1::2].astype(np.int64)
    n = len(ords)
    assert np.all(np.diff(ords) > 0), "decl_ord not increasing with row"
    need = {(blocks[int(o)][0], blocks[int(o)][1]) for o in ords}
    deps = {}
    with open(DEPS, encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            mod = rec.get("module") or ""
            for d in rec.get("decls") or ():
                k = (d.get("module") or mod, d["full_name"])
                if k in need:
                    deps[k] = tuple(d.get("deps") or ())
    P = np.load(f"{OUT}/t1_ptrs.npz")["ptrs"]
    P = P[np.argsort(P[:, 0], kind="stable")]
    rstart = np.searchsorted(P[:, 0], np.arange(n + 1))
    print("loaded", round(time.time() - t0, 1), flush=True)

    def jobs(size=3000):
        for a in range(0, n, size):
            rows, pr = [], {}
            for r in range(a, min(n, a + size)):
                b = blocks[int(ords[r])]
                rows.append((r, b[1], b[4], b[5], deps[(b[0], b[1])], int(ords[r])))
                seg = P[rstart[r]:rstart[r + 1]]
                pr[r] = [(int(x[1]), int(x[2]), int(x[3]), int(x[4])) for x in seg]
            yield rows, pr

    tot = Counter()
    LO, UP = [], []
    samples = defaultdict(list)
    with mp.get_context("fork").Pool(nw) as pool:
        for c, lo, up, sm in pool.imap(work, jobs()):
            tot.update(c)
            LO.extend(lo)
            UP.extend(up)
            for k, v in sm.items():
                samples[k].extend(v)
    lo_rows = len({r for r, _ in LO})
    up_lo_rows = len({r for r, j, a, b in UP if a})
    res = {"counts": dict(tot), "label_only_slots": len(LO), "label_only_rows": lo_rows,
           "unpointed": len(UP), "unpointed_label_only_rows": up_lo_rows, "elapsed": round(time.time() - t0, 1)}
    print(json.dumps(res, indent=1), flush=True)
    rng = random.Random(20260928)
    out = {"res": res, "samples": {k: rng.sample(v, min(len(v), 40)) for k, v in samples.items()}}
    json.dump(out, open(f"{OUT}/l2_labels_v3.json", "w"), indent=1, ensure_ascii=False)
    np.save(f"{OUT}/l2_label_only_v3.npy", np.array(LO, dtype=np.int32))
    np.save(f"{OUT}/l2_unpointed_v3.npy", np.array(UP, dtype=np.int32))


if __name__ == "__main__":
    main()
