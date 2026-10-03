"""Size the recoverable `uses_local_notation` refusals: for every refused row with check
`uses_local_notation`, read its declaration's value region (module records `decl`, source file) and the
file's local notations, and classify which local notations the proof region uses:
- nullary `local notation3 "T" => …` (never collected for write-out: Elab.lean:427 matches only the
  core `Lean.Parser.Command.notation`);
- nullary core `local notation "T" => …` (collected and written out; should not be refused);
- notations with arguments (documented limit).
A use is a textual occurrence of the notation's leading token in the value region (comments blanked by
the module's comment records), so this is an ESTIMATE of which notation caused the refusal.
Writes scale_uln_notation3.json."""
import collections
import json
import re

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/lanes/hand-b/scale_uln_notation3.json"
NOT = re.compile(r'^\s*local\s+(notation3?)\s*(?::\d+)?\s*"([^"]+)"\s*(.*?)=>', re.M)

want = collections.defaultdict(list)
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        if t["status"] == "refused" and t.get("check") == "uses_local_notation":
            want[t["module"]].append((t["row"], t["c"]))
cls = collections.Counter()
ex = collections.defaultdict(list)
for mod, rows in sorted(want.items()):
    src = open(f"{REL}/text/src/{mod}.lean", encoding="utf-8").read()
    nots = []
    for m in NOT.finditer(src):
        kind, tok, rest = m.group(1), m.group(2).strip(), m.group(3)
        nullary = rest.strip() == ""      # nothing between the leading token and `=>`
        nots.append((kind, tok, nullary))
    consts = {c for _, c in rows}
    decls, comments = {}, []
    with open(f"{REL}/text/modules/{mod}.jsonl", encoding="utf-8") as fh:
        for line in fh:
            o = json.loads(line)
            if o["t"] == "decl" and "value" in o["regions"]:
                for c in o["consts"]:
                    if c in consts:
                        decls[c] = o
            elif o["t"] == "comment":
                comments.append((o["s"], o["e"]))
    for r, c in rows:
        d = decls.get(c)
        if d is None:
            cls["no_decl"] += 1
            continue
        s, e = d["regions"]["value"][0], d["e"]
        body = list(src[s:e])
        for a, b in comments:
            for k in range(max(a, s), min(b, e)):
                if body[k - s] != "\n":
                    body[k - s] = " "
        body = "".join(body)
        used = sorted({(kind, tok, nullary) for kind, tok, nullary in nots if tok in body})
        kinds = {("notation3-nullary" if k == "notation3" and n else "notation-nullary" if n else "with-args")
                 for k, tok, n in used}
        key = "+".join(sorted(kinds)) or "none-found"
        cls[key] += 1
        if len(ex[key]) < 6:
            ex[key].append((r, mod, [tok for _, tok, _ in used]))
res = {"n_refused_uses_local_notation": sum(len(v) for v in want.values()), "classes": cls,
       "examples": ex}
json.dump(res, open(OUT, "w"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
