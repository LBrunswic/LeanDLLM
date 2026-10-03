"""Classify every NC-11 PROOF hit (nc11/hits.jsonl, part == proof) from the stored proof and the
records the reader maps into it (`proof_records_of(t, ("occ", "tactic", "local"))`, one module at a
time). Classes, first match wins:
- shape:<s>          a recorded shape the instrument gave (re-checked: what the token really is)
- pct_notation       `ident%`: Mathlib's manifold elaborators (`mfderiv%`, `TangentSpace%`, ...)
- universe           inside an explicit universe instantiation `.{...}`
- local_fvar         the reader maps an `fvar` occurrence (a LOCAL) onto the token: the hit is a local
                     whose written name the canonical rename did not change
- open_namespace     the token follows `open`/`open scoped` (a namespace, not a constant)
- tactic_word        the token is a tactic keyword at a tactic head (`iterate`, `next`)
- case_tag           `case a.b =>` tag or `| @c x =>` / `| c =>` alternative name / `next x =>` binder list
- where_aux          the name a `where` clause defines, or its use (an `auxlocal` occurrence elsewhere)
- other              read by hand
Output: out/proof_hit_classes.json.
"""
import collections, json, re, sys
sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
import scmdb_reader as R

REL = "/data/scmd/scratch/v5d/ml-review/release"
LANE = "/data/scmd/scratch/v5d/ml-review/lanes/refs"
H = [h for h in map(json.loads, open("/data/scmd/scratch/v5d/ml-review/nc11/hits.jsonl", encoding="utf-8"))
     if h["part"] == "proof"]
rows = {h["row"] for h in H}
trow = {}
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for i, line in enumerate(fh):
        if i in rows:
            trow[i] = json.loads(line)
db = R.Database(REL)
out, counts = [], collections.Counter()
for h in sorted(H, key=lambda h: (trow[h["row"]]["module"], h["row"], h["start"])):
    t = trow[h["row"]]
    p = t["proof"]
    s, tok = h["start"], h["token"]
    e = s + len(tok)
    assert p[s:e] == tok, (h, p[s:e])
    recs = db.proof_records_of(t, ("occ", "tactic", "local"))
    fv = [o for o in recs if o["t"] == "occ" and o.get("prov") == "fvar" and o["s"] <= s and e <= o["e"]]
    aux = [o for o in recs if o["t"] == "occ" and o.get("prov") == "auxlocal" and o["s"] <= s and e <= o["e"]]
    anyocc = [(o.get("prov"), o.get("kind"), o.get("original"), o.get("binder")) for o in recs
              if o["t"] == "occ" and o["s"] <= s and e <= o["e"]]
    line_start = p.rfind("\n", 0, s) + 1
    line = p[line_start:p.find("\n", s) if p.find("\n", s) >= 0 else len(p)]
    before = p[line_start:s]
    nxt = p[e:e + 1]
    cls = None
    if h["shape"]:
        cls = "shape:" + h["shape"] + (":pct" if nxt == "%" else ":bracket" if nxt == "[" else "")
    elif nxt == "%":
        cls = "pct_notation"
    elif p.rfind(".{", 0, s) > p.rfind("}", 0, s):
        cls = "universe"
    elif fv:
        cls = "local_fvar"
    elif re.search(r"\bopen(?:\s+scoped)?\s+(?:[\w.']+\s+)*$", before):
        cls = "open_namespace"
    elif re.match(r"^\s*(?:[·.]\s*)?$", before) and tok in ("iterate", "next"):
        cls = "tactic_word" if tok == "iterate" or not re.match(r"\s*[\w₀-₉' ]*=>", p[e:]) else "case_tag"
    elif re.search(r"\bcase\s+(?:[\w.']+\s*\|\s*)*$", before) or re.search(r"\|\s*@?$", before):
        cls = "case_tag"
    elif aux or re.search(r"\bwhere\s*$", p[max(0, s - 20):s]):
        cls = "where_aux"
    else:
        cls = "other"
    counts[(h["shape"] or "UNRECORDED", cls)] += 1
    out.append({**{k: h[k] for k in ("row", "module", "name", "token", "constant", "start", "shape")},
                "class": cls, "line": line.strip()[:160], "occ_at": anyocc[:4]})
json.dump({"counts": {"|".join(k): v for k, v in sorted(counts.items())}, "hits": out},
          open(f"{LANE}/out/proof_hit_classes.json", "w"), ensure_ascii=False, indent=1)
for k, v in sorted(counts.items()):
    print(k, v)
for o in out:
    if o["class"] in ("other", "local_fvar", "where_aux"):
        print(o["class"], o["row"], o["token"], "->", o["constant"], "|", o["line"], "|", o["occ_at"])
