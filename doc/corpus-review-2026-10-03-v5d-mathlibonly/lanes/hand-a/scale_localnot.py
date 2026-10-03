"""MEASURED at corpus scale (one streaming pass): `ok` rows whose STATEMENT render uses a notation that is
LOCAL to the row's source file (found by hand in row 218892: `local notation3 "z" => (2 : Fin 3)` printed
as `x₂ z`, which no row defines).

Method (stdlib only, streamed, nothing large kept):
1. every text/src/<M>.lean: the quoted tokens of each `local notation|notation3|infix|infixl|infixr|
   prefix|postfix` line (a `local` modifier, so file-scoped). Pure punctuation tokens are dropped
   (`,` `(` `)` `[` `]` `{` `}` `:` `|`), because a global notation shares them.
2. text/rows.jsonl: `ok` rows whose module has such a token -> {const_id: (row, module)}.
3. text/renders.jsonl: for those constants' `stmt` render, every span of kind `notation` whose text
   (stripped) is one of the module's local tokens. A hit is a statement that prints the file's local
   notation.
Output: scale_localnot.json (counts, per-module counts, first examples). Precision is checked by hand on
the examples printed.
"""
import collections
import json
import re
from pathlib import Path

REL = Path("/data/scmd/scratch/v5d/ml-review/release")
LOC = re.compile(r'^\s*local\s+(notation3?|infixl?|infixr|prefix|postfix)\b(.*)$')
QUOTED = re.compile(r'"((?:[^"\\]|\\.)*)"')
PUNCT = set(", ( ) [ ] { } : | ; . ⟨ ⟩".split())

tokens = {}
for f in sorted((REL / "text" / "src").iterdir()):
    toks = set()
    with open(f, encoding="utf-8") as fh:
        for ln in fh:
            if "local" not in ln:
                continue
            m = LOC.match(ln)
            if not m:
                continue
            for q in QUOTED.findall(m.group(2)):
                q = q.strip()
                if q and q not in PUNCT:
                    toks.add(q)
    if toks:
        tokens[f.name[:-5]] = toks
print("modules with local notation tokens:", len(tokens))

target = {}
n_ok = 0
with open(REL / "text" / "rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        if t["status"] != "ok":
            continue
        n_ok += 1
        if t["module"] in tokens:
            target[t["c"]] = (t["row"], t["module"])
print("ok rows:", n_ok, "ok rows in those modules:", len(target))

CPAT = re.compile(r'^\{"c":(\d+),')
hits, per_mod, per_tok = [], collections.Counter(), collections.Counter()
n_checked = 0
with open(REL / "text" / "renders.jsonl", encoding="utf-8") as fh:
    for line in fh:
        m = CPAT.match(line)
        if not m or int(m.group(1)) not in target or '"form":"stmt"' not in line:
            continue
        r = json.loads(line)
        if r["form"] != "stmt" or not r.get("text"):
            continue
        n_checked += 1
        row, mod = target[r["c"]]
        toks = tokens[mod]
        used = sorted({r["text"][s:e].strip() for s, e, kind, cid, _ in r["spans"]
                       if kind == "notation" and r["text"][s:e].strip() in toks})
        if used:
            hits.append({"row": row, "module": mod, "tokens": used, "text": r["text"][:300]})
            per_mod[mod] += 1
            per_tok[(mod, tuple(used))] += 1
out = {"n_ok_rows": n_ok, "n_modules_with_local_tokens": len(tokens), "n_ok_rows_in_those_modules": len(target),
       "n_stmt_renders_checked": n_checked, "n_rows_using_local_notation": len(hits),
       "n_modules_hit": len(per_mod), "per_module": per_mod.most_common(),
       "per_token": collections.Counter(t for h in hits for t in h["tokens"]).most_common(),
       "hits": hits}
(Path(__file__).parent / "scale_localnot.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps({k: v for k, v in out.items() if k not in ("hits", "per_module", "per_token")}, indent=1))
print("top modules:", per_mod.most_common(25))
print("per token:", out["per_token"][:40])
for h in hits[:0]:
    print(h["row"], h["module"], h["tokens"], "|", h["text"][:160].replace("\n", " "))
