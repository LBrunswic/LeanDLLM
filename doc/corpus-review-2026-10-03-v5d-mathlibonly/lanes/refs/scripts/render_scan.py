"""One streaming pass over EVERY render (text/renders.jsonl, 358,070 lines), with no reader index.

1. Span kinds: every span by (group, kind, carries a const_id), where group is the render's use:
   `row:<status>` for the statement render of a row (text/rows.jsonl `stmt`), else `other:<form>`
   (a `sig` render is what a view shows as a BASE slot, `ScmdbTextLayer.signature`).
2. An independent Article-1 scan of each render's text: every identifier atom (LeanDLLM's own lexer,
   `scmd.lean.deps.lean_atoms`) that lies outside every REFERENCE span (head / head_abbrev / notation
   with a const_id: exactly what `scmd.data.view.source._render_refs` keeps) and whose text is EXACTLY
   a constant's printed name (renders print names in full, root namespace, no opens). Each is
   classified by context: universe, keyword, local, label/named-arg, name literal, dup_position (the
   same position printed twice: a head span elsewhere in the render has the same text, and the copy
   repeats across an arrow), notation_front (`ident[` / `ident%`), other.
3. Per ok row: the constants its statement DENOTES (head/head_abbrev) and those only a notation span
   names, for the kernel/text gap (out/stmt_refs.jsonl).
Outputs: out/render_scan.json (counts, examples), out/stmt_refs.jsonl, out/render_unref.jsonl (every
unreferenced constant-named atom with its class and context).
"""
import bisect, collections, json, pickle, random, re, sys
sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
from scmd.lean.deps import lean_atoms

REL = "/data/scmd/scratch/v5d/ml-review/release"
LANE = "/data/scmd/scratch/v5d/ml-review/lanes/refs"
T = pickle.load(open(f"{LANE}/out/consts.pkl", "rb"))
name_id = {}
for i, n in enumerate(T["name"]):
    name_id.setdefault(n, i)
LOCAL = re.compile(r"^(?:[xh][₀₁₂₃₄₅₆₇₈₉]+|x_scmdb\d+|h_scmdb\d+|\w*_scmdb\d+)$")
KEYWORDS = {"Type", "Sort", "Prop", "fun", "have", "let", "show", "from", "by", "at", "with", "if",
            "then", "else", "match", "do", "max", "imax", "this", "in", "where", "Π", "λ", "∀", "∃"}

rowof = {}
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        if t.get("stmt"):
            rowof[(t["c"], t["stmt"])] = (t["row"], t["status"])
print("row statements", len(rowof), file=sys.stderr)


def universe_position(text, s):
    j = text.rfind(".{", 0, s)
    if j >= 0 and "}" not in text[j:s]:
        return True
    m = None
    for m in re.finditer(r"(?<![\w.])(?:Type|Sort)\b", text[max(0, s - 400):s]):
        pass
    if m is None:
        return False
    between = text[max(0, s - 400):s][m.end():]
    if not re.fullmatch(r"[\s()+0-9,]*(?:(?:max|imax|[\w'₀-₉]+)[\s()+0-9,]*)*", between):
        return False
    depth = between.count("(") - between.count(")")
    return depth > 0 or (depth == 0 and "(" not in between and between.strip() == "")


def norm(s):
    return re.sub(r"\s+", " ", s)


def classify(text, a, e, tok, spans, refspans, heads, lps):
    nxt = text[e:e + 1]
    if nxt in ("[", "%"):
        return "notation_front" + nxt
    if a > 0 and text[a - 1] == "`":
        return "name_literal"
    if tok in KEYWORDS:
        return "keyword"
    if LOCAL.match(tok):
        return "local"
    if tok in lps and universe_position(text, a):
        return "universe"
    if any(sp[2] == "label" and sp[0] <= a and e <= sp[1] for sp in spans):
        return "field_label"
    if text[:a].rstrip().endswith("(") and text[e:].lstrip().startswith(":="):
        return "named_arg"
    twins = [h for h in heads if h[3] == tok and h[0] != a]
    for h in twins:
        if h[0] < a:
            between = norm(text[h[0]:a]).rstrip()
            if between.endswith("→"):
                copy = between[:-1].strip()
                if norm(text[a:a + 3 * len(copy) + 50]).startswith(copy):
                    return "dup_position"
    if twins:
        return "dup_text_other"
    return "other"


kinds = collections.Counter()
unref = collections.Counter()           # (group, class)
unref_tok = collections.Counter()       # (group, class, token)
renders_with = collections.Counter()    # (group, class) -> renders with at least one
n_render = collections.Counter()
n_text = collections.Counter()
examples = collections.defaultdict(list)
pre = re.compile(r'^\{"c":(\d+),')
fo = open(f"{LANE}/out/render_unref.jsonl", "w", encoding="utf-8")
fs = open(f"{LANE}/out/stmt_refs.jsonl", "w", encoding="utf-8")
with open(f"{REL}/text/renders.jsonl", encoding="utf-8") as fh:
    for line in fh:
        r = json.loads(line)
        key = (r["c"], r["form"])
        ro = rowof.get(key)
        group = f"row:{ro[1]}" if ro else f"other:{r['form']}"
        n_render[group] += 1
        spans = r.get("spans") or []
        for sp in spans:
            kinds[(group, sp[2], sp[3] is not None)] += 1
        text = r.get("text")
        if text is None:
            continue
        n_text[group] += 1
        refspans = [(sp[0], sp[1]) for sp in spans if sp[3] is not None and sp[2] in ("head", "head_abbrev", "notation")]
        heads = [(sp[0], sp[1], sp[3], text[sp[0]:sp[1]].lstrip("@").split(".{")[0]) for sp in spans
                 if sp[3] is not None and sp[2] in ("head", "head_abbrev")]
        if ro and ro[1] == "ok":
            den = sorted({sp[3] for sp in spans if sp[3] is not None and sp[2] in ("head", "head_abbrev")})
            notn = sorted({sp[3] for sp in spans if sp[3] is not None and sp[2] == "notation"} - set(den))
            fs.write(json.dumps({"row": ro[0], "c": r["c"], "den": den, "notn": notn}) + "\n")
        lps = set(T["lparams"][r["c"]])
        seen = set()
        # an atom [a, e) is covered when ONE reference span has start <= a and end >= e: over the
        # spans sorted by start, the prefix maximum of their ends answers that by bisection
        rs = sorted(refspans)
        starts = [x[0] for x in rs]
        maxend, m = [], -1
        for x in rs:
            m = max(m, x[1])
            maxend.append(m)
        for at in lean_atoms(text):
            tok, a = at.text, at.char_start
            e = a + len(tok)
            k = bisect.bisect_right(starts, a) - 1
            if k >= 0 and maxend[k] >= e:
                continue
            cid = name_id.get(tok)
            if cid is None:
                continue
            cls = classify(text, a, e, tok, spans, refspans, heads, lps)
            unref[(group, cls)] += 1
            unref_tok[(group, cls, tok)] += 1
            seen.add(cls)
            fo.write(json.dumps({"group": group, "c": r["c"], "form": r["form"], "row": ro[0] if ro else None,
                                 "level": r["level"], "status": r["status"], "token": tok, "start": a,
                                 "class": cls, "context": text[max(0, a - 80):e + 60]}, ensure_ascii=False) + "\n")
        for cls in seen:
            renders_with[(group, cls)] += 1
fo.close(); fs.close()
json.dump({"n_render": n_render, "n_text": n_text,
           "span_kinds": {"|".join(map(str, k)): v for k, v in sorted(kinds.items())},
           "unreferenced_by_class": {"|".join(k): v for k, v in sorted(unref.items())},
           "renders_with_class": {"|".join(k): v for k, v in sorted(renders_with.items())},
           "unreferenced_by_token": {"|".join(k): v for k, v in unref_tok.most_common(400)}},
          open(f"{LANE}/out/render_scan.json", "w"), ensure_ascii=False, indent=1)
for k, v in sorted(unref.items()):
    print(k, v, "renders", renders_with[k])
