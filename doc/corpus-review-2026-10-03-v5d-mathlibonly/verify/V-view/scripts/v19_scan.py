"""VIEW-19 by my own path: every constant occurrence of every module's records, read in SOURCE
coordinates (text/src/<M>.lean, code points), never through the reader's ProofAlignment.

For each `occ` record with a constant (`prov` term/syntax, `original`, not a binder) whose source text
is shaped like a tactic configuration item (my own re-statement of the rule documented in
LeanDLLM source.py: a bare last name component right after `+`/`-` that follows a space, newline or
`([⟨`, or between `(` and `:=`), record the occurrence with its declaration, the row it serves (ok
text rows only, by the decl record's constants and its value region), the constant's role and
whether it is a projection of a `*Config*`/options structure, and the source line.

Output: out/v19_candidates.jsonl (one per occurrence) and out/v19_scan.json (summary)."""
import collections
import json
import os
import sys

R = "/data/scmd/scratch/v5d/ml-review/release"
O = "/data/scmd/scratch/v5d/ml-review/verify/V-view/out"

name, role, isproj, cparts = {}, {}, {}, {}
with open(f"{O}/consts.jsonl", encoding="utf-8") as fh:
    for line in fh:
        i, nm, ps, rl, kd, pj, mod = json.loads(line)
        name[i] = nm
        role[i] = rl
        isproj[i] = pj
print("constants", len(name), flush=True)

ok_row = {}          # const -> row index, for ok text rows
by_module = collections.defaultdict(int)
with open(f"{R}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        if t["status"] == "ok":
            ok_row[t["c"]] = t["row"]
            by_module[t["module"]] += 1
print("ok rows", len(ok_row), "modules with ok rows", len(by_module), flush=True)

OPEN, CLOSE = "([{⟨", ")]}⟩"


def opener(src, s, limit=4000):
    """The nearest unclosed bracket before s, and the 30 characters before it."""
    depth = 0
    i = s - 1
    stop = max(0, s - limit)
    while i >= stop:
        ch = src[i]
        if ch in CLOSE:
            depth += 1
        elif ch in OPEN:
            if depth == 0:
                return ch, src[max(0, i - 30):i]
            depth -= 1
        i -= 1
    return "", ""


def config_shape(text, nm, before, after):
    if not text or "." in text or not nm.endswith("." + text):
        return None
    if before[-1:] in ("+", "-") and (len(before) < 2 or before[-2] in " \n([⟨"):
        return before[-1]
    if before.rstrip().endswith("(") and after.lstrip().startswith(":="):
        return "named"
    return None


out = open(f"{O}/v19_candidates.jsonl", "w", encoding="utf-8")
stats = collections.Counter()
mods = sorted(f[:-len(".jsonl")] for f in os.listdir(f"{R}/text/modules"))
for k, m in enumerate(mods):
    srcp = f"{R}/text/src/{m}.lean"
    decls, occs, tacs = {}, [], []
    with open(f"{R}/text/modules/{m}.jsonl", encoding="utf-8") as fh:
        for line in fh:
            if '"t":"occ"' not in line and '"t":"decl"' not in line and '"t":"tactic"' not in line:
                continue
            r = json.loads(line)
            t = r["t"]
            if t == "decl":
                decls.setdefault(r["cmd"], []).append(r)
            elif t == "tactic":
                if r.get("kind") == "null":
                    tacs.append((r["s"], r["e"]))
            elif t == "occ" and r.get("const") is not None and not r.get("binder") \
                    and r.get("prov") in ("term", "syntax") and r.get("original"):
                occs.append(r)
    if not occs:
        continue
    src = open(srcp, encoding="utf-8").read()
    alts = [(a, b) for a, b in tacs if src[a:b].strip().startswith("|") and src[a:b].strip().endswith("=>")]
    for o in occs:
        stats["occ_scanned"] += 1
        s, e = o["s"], o["e"]
        text = src[s:e]
        c = o["const"]
        sh = config_shape(text, name[c], src[max(0, s - 2):s], src[e:e + 4])
        if sh is None:
            continue
        stats["shape_hits"] += 1
        in_alt = any(a <= s and e <= b for a, b in alts)
        # the declaration and the ok row this occurrence's proof belongs to
        rows = []
        for d in decls.get(o["cmd"], ()):
            v = (d.get("regions") or {}).get("value")
            if v and v[0] <= s and e <= d["e"]:
                rows += [(x, ok_row[x]) for x in d["consts"] if x in ok_row]
        op, op_before = opener(src, s)
        ls = src.rfind("\n", 0, s) + 1
        le = src.find("\n", e)
        line_txt = src[ls:le if le >= 0 else len(src)]
        struct = name[c].rpartition(".")[0]
        out.write(json.dumps({"module": m, "s": s, "e": e, "text": text, "const": c, "name": name[c],
                              "role": role[c], "is_projection": isproj[c], "struct": struct,
                              "shape": sh, "in_case_alt": in_alt, "opener": op, "opener_before": op_before,
                              "rows": rows, "line": line_txt[:240], "col": s - ls, "prov": o["prov"],
                              "kind": o.get("kind")}, ensure_ascii=False) + "\n")
    if k % 1000 == 0:
        print(k, m, dict(stats), flush=True)
out.close()
json.dump(dict(stats), open(f"{O}/v19_scan_stats.json", "w"), indent=1)
print("done", dict(stats))
