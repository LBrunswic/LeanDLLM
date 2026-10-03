"""Second pass over every ok row's proof (module by module, `proof_records_of`), collecting the
individual records behind the proof scan's small classes, so each can be read:

1. LOCALS THE RENAME MISSED: every `fvar` occurrence that is ORIGINAL, of syntax kind `ident`, whose
   proof text is one identifier that is not canonical (x_i / h_i) and not `this` (never renamed by
   design, Elab.lean:913-915). Counted by text, binder/use, with examples.
2. `rfl` in an rcases PATTERN, precisely: the occurrence lies in the pattern part of its innermost
   `rintro` (all of it), `obtain` (before the first top-level `:=` / ` : `) or `rcases` (after the
   first top-level ` with `). Every such constant occurrence is listed.
3. Every `syntax` occurrence (Lean recorded nothing; scmd-bench's resolver did), with its parent kind.
4. Every original term/syntax occurrence whose text is not the constant's name, a dotted suffix, a
   field piece or a leading dot (the view's `alias`).
5. Every term-kind constant occurrence whose text is a written local name of the row.
Output: out/details.json.
"""
import collections, json, pickle, re, sys, time
sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
import scmdb_reader as R
from scmd.data.view.source import occurrence_kind, case_label_spans

REL = "/data/scmd/scratch/v5d/ml-review/release"
LANE = "/data/scmd/scratch/v5d/ml-review/lanes/refs"
T = pickle.load(open(f"{LANE}/out/consts.pkl", "rb"))
NAME = T["name"]
CANON = re.compile(r"^[xh][₀₁₂₃₄₅₆₇₈₉]+$")
IDENT = re.compile(r"^[^\W\d][\w'₀-₉!?]*$")
t0 = time.time()
ok = []
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        if t["status"] == "ok":
            ok.append(t)
by_mod = collections.defaultdict(list)
for t in ok:
    by_mod[t["module"]].append(t)
db = R.Database(REL)


def top_level(s, pat):
    """Index of the first match of `pat` in `s` at bracket depth 0, or -1."""
    depth = 0
    i = 0
    while i < len(s):
        c = s[i]
        if c in "([{⟨":
            depth += 1
        elif c in ")]}⟩":
            depth -= 1
        elif depth == 0 and s.startswith(pat, i):
            return i
        i += 1
    return -1


loc = collections.Counter()
loc_binder = collections.Counter()
loc_rows = collections.defaultdict(set)
loc_ex = collections.defaultdict(list)
rfl_pat, syn, alias_, local_named = [], [], [], []
n_rfl_pattern_tokens = 0
for mod in sorted(by_mod):
    for t in by_mod[mod]:
        recs = db.proof_records_of(t, ("occ", "tactic"))
        p = t["proof"]
        tactics = [(o["s"], o["e"], str(o.get("kind", ""))) for o in recs if o["t"] == "tactic"]
        alts = case_label_spans(p, tactics)
        written = {w for w, _c in (t.get("renamed") or ())}
        for o in recs:
            if o["t"] != "occ":
                continue
            s, e = o["s"], o["e"]
            txt = p[s:e]
            if o["prov"] == "fvar":
                if (o.get("original") and o.get("kind") == "ident" and IDENT.match(txt)
                        and not CANON.match(txt) and txt != "this"):
                    loc[txt] += 1
                    loc_binder[(txt, bool(o.get("binder")))] += 1
                    loc_rows[txt].add(t["row"])
                    if len(loc_ex[txt]) < 3:
                        line0 = p.rfind("\n", 0, s) + 1
                        line1 = p.find("\n", e)
                        loc_ex[txt].append({"row": t["row"], "module": mod, "binder": o.get("binder"),
                                            "line": p[line0:line1 if line1 >= 0 else len(p)].strip()[:160]})
                continue
            c = o.get("const")
            if c is None:
                continue
            name = NAME[c]
            k = occurrence_kind(o, name, txt, before=p[max(0, s - 2):s], after=p[e:e + 4],
                                case_label=any(a <= s and e <= b for a, b in alts))
            if o["prov"] == "syntax":
                syn.append({"row": t["row"], "module": mod, "parent": o.get("parent"), "text": txt, "const": name,
                            "view": k, "ctx": p[max(0, s - 50):e + 30]})
            if k == "alias":
                alias_.append({"row": t["row"], "module": mod, "text": txt, "const": name, "prov": o["prov"],
                               "macro": o.get("macro"), "ctx": p[max(0, s - 50):e + 30]})
            if k == "term" and txt in written:
                local_named.append({"row": t["row"], "module": mod, "text": txt, "const": name,
                                    "ctx": p[max(0, s - 60):e + 40]})
            if txt == "rfl":
                cover = [tk for tk in tactics if tk[0] <= s and e <= tk[1]
                         and tk[2] in ("Lean.Parser.Tactic.rintro", "Lean.Parser.Tactic.obtain", "Lean.Parser.Tactic.rcases")]
                if cover:
                    ts, te, kind = min(cover, key=lambda x: x[1] - x[0])
                    body = p[ts:te]
                    rel = s - ts
                    if kind.endswith("rintro"):
                        tyasc = re.search(r":\s*[^)]*$", body[:rel]) is not None and body[:rel].rfind("(") > body[:rel].rfind(")")
                        inpat = not tyasc
                    elif kind.endswith("obtain"):
                        cut = min([x for x in (top_level(body, ":="), top_level(body, " : ")) if x >= 0] or [len(body)])
                        inpat = rel < cut
                    else:
                        w = top_level(body, " with ")
                        inpat = w >= 0 and rel > w
                    if inpat:
                        rfl_pat.append({"row": t["row"], "module": mod, "tactic": kind, "const": name, "prov": o["prov"],
                                        "view": k, "ctx": p[max(0, s - 60):e + 40]})
    pass
out = {"locals_missed": {"n_occurrences": sum(loc.values()), "n_rows": len(set().union(*loc_rows.values())) if loc_rows else 0,
                         "n_distinct_texts": len(loc),
                         "by_text": [(x, n, len(loc_rows[x]), loc_binder[(x, True)], loc_binder[(x, False)])
                                     for x, n in loc.most_common(150)],
                         "examples": {x: loc_ex[x] for x, _ in loc.most_common(40)}},
       "rfl_in_rcases_pattern_recorded": rfl_pat,
       "syntax_occurrences": syn,
       "alias_occurrences": alias_,
       "term_occurrence_at_written_local_name": local_named,
       "wall_s": round(time.time() - t0)}
json.dump(out, open(f"{LANE}/out/details.json", "w"), ensure_ascii=False, indent=1)
print("locals missed", out["locals_missed"]["n_occurrences"], "rows", out["locals_missed"]["n_rows"],
      "| rfl pattern recorded", len(rfl_pat), "| syntax", len(syn), "| alias", len(alias_),
      "| term at local name", len(local_named), "|", out["wall_s"], "s")
