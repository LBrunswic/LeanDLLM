"""HEURISTIC count of constants spelled by name inside a row's slot texts (C6's
`slot_spelled_constants`). An identifier counts when it is not a keyword, not bound by the slot's
own binders, and resolves in a name index (corpus decl names ∪ every deps name ∪ bank names) either
exactly or as a dotted suffix of an indexed name. `x.foo` with `x` a variable counts as field
notation, reported separately. Notation (ℝ, ∑, ⁻¹, 𝓞, GL …) is not counted. Read-only."""
import json
import pickle
import re
import sys
from pathlib import Path

CACHE = Path("/data/scmd/scratch/v5c-review/tmp/reviewer08/names.pkl")
if CACHE.exists():
    names, lastc = pickle.loads(CACHE.read_bytes())
else:
    names = set(open("/data/scmd/shards/corpus_v5c/decls.txt", encoding="utf-8").read().split("\n"))
    with open("/data/scmd/data/v5c/deps_ilean_v5c.jsonl", encoding="utf-8") as fh:
        for line in fh:
            for r in (json.loads(line).get("decls") or ()):
                names.update(r.get("deps") or ())
    with open("/data/scmd/data/v5c/bank_merged_v5c.jsonl", encoding="utf-8") as fh:
        for line in fh:
            try:
                ch = json.loads(line)
            except json.JSONDecodeError:
                continue
            for r in ch.get("rows", ()):
                if r.get("name"):
                    names.add(r["name"])
    names.discard("")
    lastc = {}
    for n in names:
        parts = n.split(".")
        for k in range(len(parts)):
            lastc.setdefault(".".join(parts[k:]), 0)
            lastc[".".join(parts[k:])] += 1
    CACHE.write_bytes(pickle.dumps((names, lastc)))

KW = set("""fun by where deriving Type Prop Sort let have show from at with then else if do match
in structure class instance theorem lemma def abbrev inductive calc exact rfl_kw open namespace
end section variable universe forall exists true false u v w u_1 u_2 u_3 u' v' w' max imax""".split())
IDENT = re.compile(r"[A-Za-z_Ͱ-Ͽἀ-῿\U0001D400-\U0001D7FF][A-Za-z0-9_'!?Ͱ-Ͽ₀-ₜᵢ-ᵪ\U0001D400-\U0001D7FF]*(?:\.[A-Za-z_][A-Za-z0-9_'!?₀-ₜ]*)*")
BINDER = re.compile(r"[({\[⦃]\s*([^:(){}\[\]⦃⦄]+?)\s*:")
QUANT = re.compile(r"(?:∀|∃|∃!|fun|λ)\s+([^,:=]+?)\s*(?:,|:|=>|↦)")


def count(text: str):
    bound = set()
    for m in BINDER.finditer(text):
        bound.update(m.group(1).split())
    for m in QUANT.finditer(text):
        bound.update(x.strip("(){}[]⦃⦄") for x in m.group(1).split())
    plain, field = [], []
    for m in IDENT.finditer(text):
        tok = m.group(0)
        # an identifier glued to a preceding '.': field notation on a parenthesised term / anonymous
        # constructor counts as field; any other (e.g. inside `Foo.bar`) is part of a longer token
        if m.start() > 0 and text[m.start() - 1] == ".":
            if m.start() > 1 and text[m.start() - 2] in ")⟩]":
                field.append("." + tok)
            continue
        if tok in KW or tok in bound:
            continue
        head = tok.split(".")[0]
        if head in bound or (len(head) <= 2 and "." in tok):
            field.append(tok)
            continue
        if len(tok) <= 2 and tok not in names:
            continue
        if tok in names or tok in lastc:
            plain.append(tok)
            continue
        # generalised field notation on a constant: longest dotted prefix that is a name, rest = field
        parts = tok.split(".")
        for k in range(len(parts) - 1, 0, -1):
            pre = ".".join(parts[:k])
            if pre in names or pre in lastc:
                plain.append(pre)
                field.extend("." + x for x in parts[k:])
                break
    return plain, field


row = int(sys.argv[1])
d = json.load(open(f"/data/scmd/scratch/v5c-review/dossiers/row_{row}.json"))
tp = tf = 0
for s in d["slots"]:
    p, f = count(s["slot_text"])
    tp += len(p)
    tf += len(f)
    if "-v" in sys.argv:
        print(f"slot {s['j']:3d} plain {len(p):2d} field {len(f):2d}  {p} {f}")
print(f"row {row}: {len(d['slots'])} slots, spelled constants plain={tp} field={tf} total={tp + tf}")
