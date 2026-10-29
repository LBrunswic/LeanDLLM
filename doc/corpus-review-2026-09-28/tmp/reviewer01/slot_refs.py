"""Count the constants each slot text spells by name, for the rows of batch_01.

Source-rendered slots: the premise's record is the FIRST records.jsonl declaration carrying the name
and a pp_type (build semantics, scmd/data/cli.py premise_universe); its `.ilean` statement references
(atlas.sqlite `ref`, where='statement', any first_piece) are the constants its source statement
names — every one of them is spelled in the slot, because slots carry no pointers.
Bank slots (no record): a lexical approximation — identifiers that are dotted or capitalised, minus
the bank type's own binder names and the sorts Type/Sort/Prop.

Writes slot_refs.json: {row: {j: {"premise", "source", "n", "consts"}}}. One pass over records.jsonl.
"""
import json
import re
import sqlite3
import sys

DOSS = "/data/scmd/scratch/v5c-review/dossiers"
BATCH = "/data/scmd/scratch/v5c-review/batches/batch_01.txt"
RECORDS = "/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl"
DB = "file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro"

rows = [int(x) for x in open(BATCH).read().split()]
doss = {r: json.load(open(f"{DOSS}/row_{r}.json")) for r in rows}
names = {s["premise"] for d in doss.values() for s in d["slots"]}
import os
CACHE = "/data/scmd/scratch/v5c-review/tmp/reviewer01/first_ord.json"
first = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
ordinal = 0
with (open(RECORDS, encoding="utf-8") if not first else open(os.devnull)) as fh:
    for line in fh:
        for dcl in (json.loads(line).get("decls") or ()):
            n = dcl.get("full_name")
            if n in names and n not in first and dcl.get("pp_type"):
                first[n] = ordinal
            ordinal += 1
json.dump(first, open(CACHE, "w"))
print("records scanned", ordinal, "premises with a record", len(first), "of", len(names), file=sys.stderr)

c = sqlite3.connect(DB, uri=True)
IDENT = re.compile(r"[A-Za-z_\u00C0-\u024F\u0370-\u03FF\U0001D400-\U0001D7FF][\w.'\u2080-\u2089!?]*")
BINDER = re.compile(r"[({\[⦃]\s*([^:()\[\]{}]+?)\s*:")
SORTS = {"Type", "Sort", "Prop"}
out = {}
for r, d in doss.items():
    out[r] = {}
    for s in d["slots"]:
        n = s["premise"]
        if n in first:
            refs = [k for (k,) in c.execute('select const from ref where decl_ord=? and "where"=\'statement\'', (first[n],))]
            out[r][s["j"]] = {"premise": n, "source": "record-ilean", "n": len(refs), "consts": refs}
        else:
            text = s["slot_text"]
            bound = set()
            for m in BINDER.finditer(text):
                bound.update(m.group(1).split())
            ids = [t for t in IDENT.findall(text)
                   if t not in SORTS and t not in bound and (t[0].isupper() or "." in t) and not t.startswith("u_")]
            out[r][s["j"]] = {"premise": n, "source": "bank-lexical", "n": len(ids), "consts": ids}
json.dump(out, open("/data/scmd/scratch/v5c-review/tmp/reviewer01/slot_refs.json", "w"), ensure_ascii=False, indent=0)
for r in rows:
    tot = sum(v["n"] for v in out[r].values())
    print(r, "slots", len(out[r]), "spelled", tot)
