"""V-refs: my own scan of EVERY render for constants printed with no reference span (REFS-01, REFS-02).

Two methods, neither the lane's (the lane: lex identifiers, look each up in the whole name table,
keep those outside every head/notation span):

  A (count, per constant of the TYPE): for each constant n in the rendered constant's kernel
    `type_refs` (constants.jsonl, i.e. the DAG's const nodes of the type), compare
      printed(n) = number of whole-identifier tokens equal to n's printed name, with
      heads(n)   = number of head/head_abbrev spans whose const is n.
    excess(n) = printed - heads > 0 means n is printed more often than it is referenced.
    The token(s) of n lying in no head span of n are listed (positions), for classification.

  B (name-free coverage): every identifier token not covered by any LEAF span (head, head_abbrev,
    notation, bvar, binder, label, other) and not inside a `locals` span. No name table is used to
    find them; they are classified afterwards (canonical local, universe param, keyword, constant of
    the type, constant elsewhere, notation front followed by `[`/`%`).

Writes out/render_scan.json (summary), out/unspanned.jsonl (one line per Method-A uncovered token and
per Method-B uncovered token), out/stmt_heads.pkl ({row: [head const ids]} for ok rows, for depth-1),
out/slot_flags.pkl ({c: flags of the render a slot shows}).
"""
import collections, json, pickle, re, sys, time

sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
from scmdb_reader import _idfirst, _idrest  # character classes only

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-refs/out"
CANON = re.compile(r"^[xh][₀₁₂₃₄₅₆₇₈₉]+$")
LEAF = {"head", "head_abbrev", "notation", "bvar", "binder", "label", "other"}
KW = {"fun", "let", "have", "show", "from", "if", "then", "else", "match", "with", "do", "by", "at",
      "Type", "Sort", "Prop", "max", "imax", "in", "where", "mod", "return", "decide", "open", "_",
      "nat_lit"}
ACCEPTED = {"exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux", "defeq_inst"}

import os
LIMIT = int(os.environ.get("LIMIT", "0"))
if LIMIT:
    OUT = OUT + "/test"
    os.makedirs(OUT, exist_ok=True)
t0 = time.time()
T = pickle.load(open("/data/scmd/scratch/v5d/ml-review/verify/V-refs/out/ctab.pkl", "rb"))
disp = {c: v["disp"] for c, v in T.items()}
global_names = collections.Counter(disp.values())
print("ctab", len(T), round(time.time() - t0, 1), flush=True)

# text rows: which render is which row's statement
stmt_of = {}
row_status = collections.Counter()
stmt_forms = collections.Counter()
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        row_status[t["status"]] += 1
        stmt_forms[(t["status"], t.get("stmt"))] += 1
        if t.get("stmt"):
            stmt_of[(t["c"], t["stmt"])] = (t["row"], t["status"])
print("text rows", sum(row_status.values()), dict(row_status), round(time.time() - t0, 1), flush=True)


def tokens(text):
    """Whole dotted identifiers: (start, end, string, field_piece). A token right after `.` is a
    field piece (`(f x).foo`), never a name; `x.1` stops at the digit; `Foo.{u}` stops at `.{`."""
    out = []
    i, n = 0, len(text)
    after_dot = False
    while i < n:
        ch = text[i]
        if ch == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            i = j + 1
            after_dot = False
            continue
        if ch == "«" or (_idfirst(ch) and (i == 0 or not _idrest(text[i - 1]))):
            s = i
            while True:
                if i < n and text[i] == "«":
                    j = text.find("»", i)
                    i = n if j < 0 else j + 1
                else:
                    i += 1
                    while i < n and _idrest(text[i]):
                        i += 1
                if i + 1 < n and text[i] == "." and (text[i + 1] == "«" or _idfirst(text[i + 1])):
                    i += 1
                    continue
                break
            out.append((s, i, text[s:i], after_dot))
            after_dot = False
            continue
        after_dot = ch == "."
        i += 1
    return out


summary = collections.Counter()
by_cat = collections.defaultdict(collections.Counter)
tokB = collections.Counter()          # Method B uncovered token classes
tokB_other = collections.Counter()    # Method B 'other' token strings
front_tok = collections.Counter()
stmt_heads = {}
slot_flags = {}
render_cat = {}
exists = set()
fo = open(f"{OUT}/unspanned.jsonl", "w")
n = 0
with open(f"{REL}/text/renders.jsonl", encoding="utf-8") as fh:
    for line in fh:
        r = json.loads(line)
        n += 1
        c, form, text = r["c"], r["form"], r.get("text")
        key = (c, form)
        rs = stmt_of.get(key)
        cat = f"stmt:{rs[1]}" if rs else f"other:{form}"
        summary[f"renders|{cat}"] += 1
        exists.add(key)
        if text is None:
            summary[f"no_text|{cat}"] += 1
            continue
        accepted = r["status"] in ACCEPTED
        spans = r["spans"]
        heads = collections.Counter()
        L = len(text)
        owner = {}                      # char index -> const id of the head span covering it
        cov = bytearray(L + 1)          # char covered by some LEAF span or a locals span
        for s, e, kind, cid, pos in spans:
            if kind in ("head", "head_abbrev") and cid is not None:
                heads[cid] += 1
                for i in range(s, e):
                    owner[i] = cid
            if kind in LEAF:
                cov[s:e] = b"\x01" * (e - s)
        for s, e, *_ in r["locals"]:
            cov[s:e] = b"\x01" * (e - s)
        if rs and rs[1] == "ok":
            stmt_heads[rs[0]] = sorted(heads)
        toks = tokens(text)
        tc = T.get(c)
        trefs = tc["type_refs"] if tc else ()
        lps = set(tc["lparams"]) if tc else set()
        by_name = collections.defaultdict(list)
        for x in trefs:
            by_name[disp[x]].append(x)
        # ---- Method A ----
        printed = collections.defaultdict(list)
        for s, e, w, fp in toks:
            if not fp and w in by_name:
                for x in by_name[w]:
                    printed[x].append((s, e))
        a_unspanned = []
        for x, occ in printed.items():
            exc = len(occ) - heads.get(x, 0)
            unc = [(s, e) for s, e in occ if not all(owner.get(i) == x for i in range(s, e))]
            if exc > 0:
                summary[f"A_excess_occ|{cat}"] += exc
            if unc:
                kind = "dup" if heads.get(x, 0) else (
                    "front" if all(text[e:e + 1] in ("[", "%") for s, e in unc) else "nohead")
                for s, e in unc:
                    a_unspanned.append((s, e, x, kind))
        # ---- Method B ----
        b_unspanned = []
        for s, e, w, fp in toks:
            if fp:
                continue
            if all(cov[i] for i in range(s, e)):
                continue
            nxt = text[e:e + 1]
            if text[:s].rstrip().endswith("(") and text[e:e + 4].lstrip().startswith(":="):
                k = "named_arg"
            elif w in KW:
                k = "kw"
            elif w in lps:
                k = "univ"
            elif CANON.match(w):
                k = "local"
            elif w in by_name:
                k = "const_type"
            elif nxt in ("[", "%"):
                k = "front"
            elif w in global_names:
                k = "const_global"
            else:
                k = "other"
            if nxt in ("[", "%") and k in ("const_type", "const_global", "front", "other"):
                front_tok[w + nxt] += 1
                b_unspanned.append((s, e, w, "front"))
            else:
                b_unspanned.append((s, e, w, k))
            tokB[(cat, k)] += 1
            if k == "other":
                tokB_other[w] += 1
        # ---- record ----
        a_dup = [u for u in a_unspanned if u[3] == "dup"]
        b_front = [u for u in b_unspanned if u[3] == "front"]
        if a_unspanned:
            summary[f"A_renders|{cat}"] += 1
            for kind in set(u[3] for u in a_unspanned):
                summary[f"A_renders_{kind}|{cat}"] += 1
            for u in a_unspanned:
                summary[f"A_occ_{u[3]}|{cat}"] += 1
        if b_front:
            summary[f"B_front_renders|{cat}"] += 1
            summary[f"B_front_occ|{cat}"] += len(b_front)
        flags = (bool(a_dup), bool(b_front), accepted)
        render_cat[key] = flags
        for s, e, x, kind in a_unspanned:
            fo.write(json.dumps({"m": "A", "c": c, "form": form, "row": rs[0] if rs else None, "cat": cat,
                                 "s": s, "e": e, "tok": text[s:e], "const": x, "kind": kind,
                                 "level": r["level"],
                                 "ctx": text[max(0, s - 60):e + 40]}, ensure_ascii=False) + "\n")
        for s, e, w, kind in b_unspanned:
            if kind in ("kw", "univ", "named_arg"):
                continue
            fo.write(json.dumps({"m": "B", "c": c, "form": form, "row": rs[0] if rs else None, "cat": cat,
                                 "s": s, "e": e, "tok": w, "kind": kind, "level": r["level"],
                                 "ctx": text[max(0, s - 60):e + 40]}, ensure_ascii=False) + "\n")
        if n % 50000 == 0:
            print(n, round(time.time() - t0, 1), flush=True)
        if LIMIT and n >= LIMIT:
            break
fo.close()
# the render a slot shows: sig if a sig render exists, else stmt (ScmdbTextLayer.signature)
for (c, form) in exists:
    if form == "stmt" and (c, "sig") in exists:
        continue
    fl = render_cat.get((c, form))
    slot_flags[c] = fl if (fl is not None and fl[2]) else None   # None: no accepted render, no slot
pickle.dump(stmt_heads, open(f"{OUT}/stmt_heads.pkl", "wb"))
pickle.dump(slot_flags, open(f"{OUT}/slot_flags.pkl", "wb"))
json.dump({"n_renders": n, "row_status": row_status, "stmt_forms": {f"{a}|{b}": v for (a, b), v in stmt_forms.items()},
           "summary": dict(sorted(summary.items())),
           "methodB_tokens": {f"{a}|{b}": v for (a, b), v in sorted(tokB.items())},
           "methodB_other_top": tokB_other.most_common(80),
           "front_tokens": front_tok.most_common(), "wall_s": round(time.time() - t0, 1)},
          open(f"{OUT}/render_scan.json", "w"), indent=1, ensure_ascii=False)
print("done", n, round(time.time() - t0, 1))
