"""Step 4 (splits lane): the EXACT near-twin census across the train/test boundary, all three splits.

Two statement bases, both the build's own `scmd.data.splits.shingles` (3-gram, binder names dropped):
  A  the BUILD's statement dict (s1 = cli.py:2505 `target_text(d)`, first block per name), which
     BEGINS WITH THE RESOLVED FULL NAME (`premise._from_source`, premise.py:158);
  B  the same text with that leading name (and a GAP-M2-033 keyword) removed — the "statement body"
     the `shingles` docstring (splits.py:613-616) says it must be given.
Search: exact AllPairs prefix filtering at Jaccard >= 0.9 (global rarest-first order, prefix
n - ceil(0.9 n) + 1, size filter, verified), queried for every held-out name against every name.
For each train side we also flag whether the build's BLOCKING (splits.py:659-671, `common` = train
posting list > max(50, N//200)) could have found the pair, which re-derives the build's number
independently of s2 and measures that rule's false negatives.
"""
import json, math, pickle, re, resource, sys, time
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path.cwd()))
from scmd.data.splits import SPLIT_NAMES, shingles, jaccard

T = Path("/data/scmd/scratch/v5c-review/tmp/splits")
S = Path("/data/scmd/shards/corpus_v5c")
TH = Fraction("0.9")
t0 = time.time()
stmts = pickle.load((T / "s1_stmts_only.pkl").open("rb"))
asg = json.loads((S / "splits.json").read_text())["assignment"]
names = sorted(stmts)
nid = {n: i for i, n in enumerate(names)}
N = len(names)
KW = re.compile(r"^\s*(?:(?:private|protected|scoped|local|nonrec|noncomputable|partial|unsafe)\s+)*"
                r"(?:theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom)\b")


def body(name, s):
    b = s[len(name):].lstrip() if s.startswith(name) else s
    m = KW.match(b)
    return b[m.end():].lstrip() if m else b


side = {s: np.array([asg[n][s] == "train" for n in names]) for s in SPLIT_NAMES}
trainable = side["file"] & side["temporal"] & side["novel_premises"]
test_any = ~trainable
print(f"N {N} trainable names {int(trainable.sum())} held-out names {int(test_any.sum())}", flush=True)


def census(basis):
    tok = {}
    sets = []
    for n in names:
        s = stmts[n] if basis == "A" else body(n, stmts[n])
        sets.append(frozenset(tok.setdefault(t, len(tok)) for t in shingles(s)))
    ntok = len(tok); del tok
    sizes = np.fromiter((len(x) for x in sets), dtype=np.int32, count=N)
    flat = np.fromiter((t for x in sets for t in x), dtype=np.int32, count=int(sizes.sum()))
    owner = np.repeat(np.arange(N, dtype=np.int32), sizes)
    gfreq = np.bincount(flat, minlength=ntok)
    print(f"[{basis}] {ntok} shingles, {len(flat)} entries, empty sets {(sizes == 0).sum()}, "
          f"{time.time()-t0:.0f}s", flush=True)
    index = defaultdict(list)
    empties = []
    prefixes = []
    for i, x in enumerate(sets):
        n = len(x)
        if n == 0:
            empties.append(i); prefixes.append(()); continue
        p = n - math.ceil(TH * n) + 1
        pre = tuple(sorted(x, key=lambda t: (gfreq[t], t))[:p])
        prefixes.append(pre)
        for t in pre:
            index[t].append(i)
    print(f"[{basis}] index {len(index)} tokens, {sum(map(len, index.values()))} postings, "
          f"{time.time()-t0:.0f}s", flush=True)
    queries = np.flatnonzero(test_any)
    twins = {}
    for q in queries:
        x = sets[q]; n = len(x)
        if n == 0:
            cand = set(empties)
        else:
            cand = set()
            for t in prefixes[q]:
                cand.update(index[t])
        lo, hi = math.ceil(TH * n), math.floor(n / TH) if n else 0
        out = []
        for c in cand:
            if c == q:
                continue
            m = len(sets[c])
            if n and (m < lo or m > hi):
                continue
            j = jaccard(x, sets[c])
            if j >= 0.9:
                out.append((c, j))
        if out:
            twins[int(q)] = out
    print(f"[{basis}] {len(twins)} held-out names with >= 1 twin (any side), {time.time()-t0:.0f}s",
          flush=True)
    # per train side: the build-blocking discoverability of each pair
    res = {}
    sides = {**{f"{s}_own_train": side[s] for s in SPLIT_NAMES}, "trainable_3way": trainable}
    for sname, mask in sides.items():
        ntr = int(mask.sum())
        cut = max(50, ntr // 200)
        freq = np.bincount(flat[mask[owner]], minlength=ntok)
        common = freq > cut
        res[sname] = {"n_train": ntr, "common_cutoff": cut, "n_common_tokens": int(common.sum())}
        for pop in list(SPLIT_NAMES) + ["union"]:
            if sname.endswith("_own_train") and not sname.startswith(pop):
                continue
            qmask = (~side[pop]) if pop != "union" else test_any
            qs = np.flatnonzero(qmask)
            n_ex, n_bl = 0, 0
            for q in qs:
                tw = [(c, j) for c, j in twins.get(int(q), ()) if mask[c]]
                if not tw:
                    continue
                n_ex += 1
                if any(any(not common[t] for t in (sets[q] & sets[c])) for c, _ in tw):
                    n_bl += 1
            res[sname][pop] = {"n_test_names": int(len(qs)), "exact_near_dup": n_ex,
                               "exact_frac": round(n_ex / len(qs), 6) if len(qs) else 0.0,
                               "build_blocking_near_dup": n_bl,
                               "build_blocking_frac": round(n_bl / len(qs), 6) if len(qs) else 0.0,
                               "blocking_false_negatives": n_ex - n_bl}
            print(f"[{basis}] {sname:24s} {pop:15s} {res[sname][pop]}", flush=True)
    return res, twins, sets


out = {"corpus_id": json.loads((S / "manifest.json").read_text())["corpus_id"], "threshold": 0.9}
for basis in ("A", "B"):
    r, tw, sets = census(basis)
    out[basis] = r
    # keep the twin lists (trainable side only + all) for classification in s5
    with (T / f"s4_twins_{basis}.pkl").open("wb") as fh:
        pickle.dump({"names": names, "twins": tw,
                     "sizes": [len(x) for x in sets]}, fh, protocol=5)
    del sets, tw
out["wall_s"] = round(time.time() - t0, 1)
out["max_rss_gb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2)
(T / "s4_twins.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps({k: v for k, v in out.items() if k in ("wall_s", "max_rss_gb")}))
