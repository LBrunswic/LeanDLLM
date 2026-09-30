"""verify_pointers / kinds: constant name -> kernel kind flags, from scmd-bench's flt-base olean export.

The export reads the compiled environment of /data/scmd/lean/library-v4.33.1/flt (the workspace the
v5c .ilean references came from): 1,930,042 constants with `kind`, `is_projection`, `is_instance`,
`is_class`, `is_prop_type`, `role`. Keyed here by USER name (demangled), as the atlas `ref` table is.
Writes kinds.pkl: {user_name: (kind, is_projection, is_instance, is_class, is_prop_type, role, module)}
"""
import pickle, re, sys, time
from array import array
from multiprocessing import Pool
from pathlib import Path

DB = Path("/data/scmd-bench/builds/flt-base/database-3bab3b33d38ed3fa")
OUT = Path("/data/scmd/scratch/v5c-review/tmp/verify_pointers/kinds.pkl")
FIELDS = {k: re.compile(r'"%s":("(?:[^"\\]|\\.)*"|true|false|-?\d+|null)' % k) for k in
          ("id", "kind", "is_projection", "is_instance", "is_class", "is_prop_type", "role",
           "user_name", "module", "private")}


def val(s):
    if s.startswith('"'):
        return s[1:-1]
    if s in ("true", "false"):
        return s == "true"
    if s == "null":
        return None
    return int(s)


def work(rng):
    lo, hi = rng
    out = []
    with open(DB / "constants.jsonl", "rb") as f:
        f.seek(lo)
        if lo:
            f.readline()
        while f.tell() <= hi:
            raw = f.readline()
            if not raw:
                break
            s = raw.decode("utf-8")
            rec = {}
            for k, rx in FIELDS.items():
                m = rx.search(s)
                rec[k] = val(m.group(1)) if m else None
            out.append((rec["user_name"], rec["kind"], rec["is_projection"], rec["is_instance"],
                        rec["is_class"], rec["is_prop_type"], rec["role"], rec["module"]))
    return out


if __name__ == "__main__":
    t0 = time.time()
    size = (DB / "constants.jsonl").stat().st_size
    step = size // 64 + 1
    ranges = [(i, min(i + step, size)) for i in range(0, size, step)]
    with Pool(12) as p:
        parts = p.map(work, ranges)
    consts = [x for part in parts for x in part]
    print("constants", len(consts), round(time.time() - t0, 1), flush=True)
    # names: id = line number + 1, 0 = anonymous
    parent = array("q", [0])
    part = [""]
    with open(DB / "names.jsonl", encoding="utf-8") as fh:
        for line in fh:
            # [parent, "s"|"n", part]
            p_, _sep, rest = line.partition(",")
            kind = rest[1]
            val_ = rest[4:].rstrip().rstrip("]")
            parent.append(int(p_[1:]))
            if kind == "s":
                import json as _j
                part.append(_j.loads(val_))
            else:
                part.append(val_)
    print("names", len(part), round(time.time() - t0, 1), flush=True)
    memo = {0: ""}

    def full(i):
        chain = []
        while i not in memo:
            chain.append(i)
            i = parent[i]
        s = memo[i]
        for j in reversed(chain):
            s = (s + "." + part[j]) if s else part[j]
            memo[j] = s
        return memo[chain[0]] if chain else s

    kinds = {}
    dup = 0
    for (un, kind, proj, inst, cls, prop, role, mod) in consts:
        nm = full(un)
        if nm in kinds:
            dup += 1
        kinds[nm] = (kind, bool(proj), bool(inst), bool(cls), bool(prop), role, mod)
    from collections import Counter
    print("kinds", len(kinds), "dup user names", dup, round(time.time() - t0, 1), flush=True)
    print(Counter(v[0] for v in kinds.values()).most_common())
    print(Counter(v[5] for v in kinds.values()).most_common())
    print(Counter((v[0], v[1]) for v in kinds.values()).most_common())
    with open(OUT, "wb") as fo:
        pickle.dump(kinds, fo, protocol=pickle.HIGHEST_PROTOCOL)
    for probe in ("Eq.symm", "Continuous.comp", "Nat.Prime.ne_zero", "RingHom.injective", "Subtype.val",
                  "Prod.fst", "Valued.v", "Polynomial.X", "rfl", "Equiv.toFun", "Iff.mpr", "Nat.succ"):
        print(probe, kinds.get(probe))
