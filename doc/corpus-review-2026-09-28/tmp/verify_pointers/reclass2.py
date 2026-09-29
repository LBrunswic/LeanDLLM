"""reclass: second-pass classification of every unbacked proof pointer, with per-FILE context
(local/scoped notations, `variable` binders), case-alternative labels, tactic keywords and
never-run tactic branches. Writes out/unbacked_reclass.jsonl + reclass.json."""
import glob, json, pickle, re, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

sys.path.insert(0, "/data/scmd/scratch/v5c-review/tmp/verify_pointers")
import vplib as L

HERE = Path("/data/scmd/scratch/v5c-review/tmp/verify_pointers")
unb = []
for f in sorted(glob.glob(str(HERE / "out" / "unbacked_[0-9][0-9].jsonl"))):
    for line in open(f):
        unb.append(json.loads(line))
rows_needed = sorted({u["row"] for u in unb})
meta = json.load(open(HERE / "rows" / "prep_meta.json"))
bounds = meta["bounds"]
need = defaultdict(set)
for i in rows_needed:
    need[int(np.searchsorted(bounds, i, side="right") - 1)].add(i)
recs = {}
for c, s in need.items():
    for r in pickle.load(open(HERE / "rows" / f"chunk_{c:02d}.pkl", "rb")):
        if r["row"] in s:
            recs[r["row"]] = r

NOTATION = re.compile(r'^[ \t]*(?:@\[[^\]]*\][ \t]*)?(?:(?:local|scoped)[ \t]+)?(?:notation|notation3|prefix|postfix|infix|infixl|infixr)'
                      r'(?::\d+)?[^"\n]*"([^"]+)"[^\n]*?=>[ \t]*(.*)$', re.M)
VARIABLE = re.compile(r"^[ \t]*variable\b(.*(?:\n[ \t]+.*)*)", re.M)
file_cache = {}


def file_ctx(path):
    if path in file_cache:
        return file_cache[path]
    try:
        txt = open(path, encoding="utf-8").read()
    except Exception:
        file_cache[path] = ({}, set())
        return file_cache[path]
    notes = {}
    for m in NOTATION.finditer(txt):
        tokn = m.group(1).strip()
        notes.setdefault(tokn, []).append(m.group(2)[:200])
    vars_ = set()
    for m in VARIABLE.finditer(txt):
        L._group_binders(m.group(1), vars_)
    file_cache[path] = (notes, vars_)
    return file_cache[path]


COMBINATORS = ("with_reducible", "with_reducible_and_instances", "with_unfolding_all", "try", "repeat",
               "all_goals", "any_goals", "focus", "iterate", "first", "on_goal", "classical", "exacts")
_CLOSE = {"(": ")", "{": "}", "[": "]", "⦃": "⦄", "⟨": "⟩"}


def blank_closed_parens(seg):
    """Blank every balanced (…) group that closes inside `seg` (so `rcases (by decide : …) a with`
    keeps its head)."""
    out = list(seg)
    stack = []
    for i, ch in enumerate(seg):
        if ch == "(":
            stack.append(i)
        elif ch == ")" and stack:
            a = stack.pop()
            for k in range(a, i + 1):
                out[k] = " "
    return "".join(out)


def pattern_ctx(src, pos):
    a = L.logical_tactic_start(src, pos)
    seg = blank_closed_parens(src[a:pos])
    cut = max(seg.rfind(";"), seg.rfind("<;>"), seg.rfind("·"), seg.rfind(" by "), seg.rfind("(by "))
    if cut >= 0:
        seg = seg[cut + 1:]
    for h in reversed(list(L._HEADS.finditer(seg))):
        w = h.group(1)
        tail = seg[h.end():]
        if w == "obtain":
            return "" if L._toplevel_has(tail, (":=", ":")) else "rcases"
        if w == "rcases":
            return "rcases" if re.search(r"\bwith\b", tail) else ""
        if w in ("rintro", "rintros"):
            return "" if L._toplevel_has(tail, (":",)) else "rcases"
        if w == "ext":
            # the `ext` TACTIC takes rintro patterns; `ext` as a lemma inside a term does not
            a2, _ = L.line_of(src, pos)
            return "rcases" if re.match(r"^\s*(?:·\s*)?ext\b", src[a2:]) or seg.lstrip().startswith("ext") else ""
        if w in ("fun", "λ"):
            return "term" if not re.search(r"=>|↦", tail) else ""
        if w in ("intro", "intros", "match"):
            return "term" if not re.search(r"=>|↦|:=", tail) else ""
        if w == "with":
            continue
        return ""
    return ""


def is_case_label(src, s):
    a = src.rfind("\n", 0, s) + 1
    pre = src[a:s]
    return bool(re.fullmatch(r"\s*\|\s*@?", pre)) or bool(re.search(r"(?:^|[^|<])\|\s*@?$", pre) and "=>" in src[s:src.find("\n", s) if src.find("\n", s) > 0 else len(src)])


def is_field_label(src, s, e):
    a = src.rfind("\n", 0, s) + 1
    before = src[a:s]
    prev = before.rstrip()
    if before.strip() and not prev.endswith(("{", ",", "with", "(", ";")):
        return False
    i, n = e, len(src)
    while i < n:
        c = src[i]
        if c == "\n":
            return False
        if src.startswith(":=", i):
            return not src.startswith(":==", i)
        if c in " \t":
            i += 1
            continue
        if c in _CLOSE:
            close, depth, j = _CLOSE[c], 0, i
            while j < n:
                if src[j] == c:
                    depth += 1
                elif src[j] == close:
                    depth -= 1
                    if depth == 0:
                        break
                elif src[j] == "\n":
                    return False
                j += 1
            if j >= n:
                return False
            i = j + 1
            continue
        if c in ":=)}]⟩,":
            return False
        j = i
        while j < n and src[j] not in " \t\n:=(){}[]⟨⟩,":
            j += 1
        if j == i:
            return False
        i = j
    return False


def is_tactic_position(src, s, e):
    if e < len(src) and src[e] not in " \n":
        return False
    i = s - 1
    while i >= 0 and src[i] in " \t":
        i -= 1
    if i < 0 or src[i] == "\n":
        return True
    if src[i] in ";·":
        return True
    j = i
    while j >= 0 and (L.is_id_char(src[j]) or src[j] in "<>;"):
        j -= 1
    word = src[j + 1:i + 1]
    return word in ("<;>", "by", "then", "else", "=>") or word in COMBINATORS or src[max(0, i - 1):i + 1] == "=>"


def in_alternative_branch(src, s):
    """Heuristic for a NEVER-RUN branch: a `first | a | b` alternative after the first, or under
    `try` / `<;>` / `any_goals` on the same logical tactic (GAP-M2-034's class)."""
    a = L.logical_tactic_start(src, s)
    seg = src[a:s]
    if re.search(r"\bfirst\b", seg) and "|" in seg[seg.find("first"):]:
        return True
    return bool(re.search(r"\b(try|any_goals|all_goals)\b|<;>", seg))


KEYWORDS = {"from", "at", "using", "with", "in", "then", "else", "do", "by", "fun", "where", "show",
            "have", "let", "if", "match", "calc", "generalizing", "only", "says", "deriving", "extends"}
_SYM_BINDER = re.compile(r"(?:∀|∃!?|λ|Σ|Π)\s*([^,\n:]{0,120})")


def extra_binders(text):
    out = set()
    for m in _SYM_BINDER.finditer(text or ""):
        seg = m.group(1)
        seg = re.sub(r"[()\[\]{}⦃⦄]", " ", seg)
        out.update(t for t in L._NAME.findall(seg))
    return out


def in_by_ascription(src, s):
    """inside `(by … : T)` after the group's top-level ` : `, or inside `‹T›`."""
    # ‹…›
    a = src.rfind("‹", 0, s)
    if a >= 0 and src.find("›", a) > s and "\n" not in src[a:s]:
        return "assumption_notation"
    # walk back to the innermost unclosed '(' and check it starts with 'by '
    depth = 0
    for k in range(s - 1, max(-1, s - 4000), -1):
        c = src[k]
        if c in ")]}⟩":
            depth += 1
        elif c in "([{⟨":
            if depth == 0:
                if c == "(" and src[k + 1:].lstrip().startswith(("by ", "by\n")):
                    inner = src[k + 1:s]
                    if L._toplevel_has(inner, (" : ",)):
                        return "by_ascription"
                depth_ok = False
                # keep walking outward: an ascription may be one group further out
                continue
            depth -= 1
    return ""


def alt_arrow_before(src, s):
    """`=>` immediately before s closes a `| … =>` / `case … =>` / `next … =>` alternative?"""
    a = src.rfind("\n", 0, s) + 1
    line = src[a:s]
    return bool(re.match(r"\s*(\||case\b|next\b)", line)) and line.rstrip().endswith("=>")


def is_tactic_position2(src, s, e):
    if e < len(src) and src[e] not in " \n":
        return False
    i = s - 1
    while i >= 0 and src[i] in " \t":
        i -= 1
    if i < 0 or src[i] == "\n":
        # a line start: a tactic unless the previous non-blank line leaves a term open
        pa = src.rfind("\n", 0, max(i, 0))
        prev = src[pa + 1:i].rstrip() if i > 0 else ""
        return not re.search(r"(:=|=|→|↔|∧|∨|,|\(|\+|\*|<\||\$|fun [^=]*=>|↦|≤|<|>|≥|∈|•)$", prev)
    if src[i] in ";·":
        return True
    if src.startswith("=>", i - 1):
        return alt_arrow_before(src, s)
    j = i
    while j >= 0 and (L.is_id_char(src[j]) or src[j] in "<>;"):
        j -= 1
    word = src[j + 1:i + 1]
    return word in ("<;>", "by", "then", "else") or word in COMBINATORS


def is_field_label2(src, s, e):
    a = src.rfind("\n", 0, s) + 1
    before = src[a:s]
    prev = before.rstrip()
    if before.strip() and not prev.endswith(("{", ",", "with", ";")):
        return False
    if re.search(r"\b(have|let|set|show|∀|∃|fun|obtain)\b", before):
        return False
    i, n = e, len(src)
    while i < n:
        c = src[i]
        if c == "\n":
            return False
        if src.startswith(":=", i):
            return not src.startswith(":==", i)
        if c in " \t":
            i += 1
            continue
        if c in "({[⦃":
            close, depth, j = _CLOSE[c], 0, i
            while j < n:
                if src[j] == c:
                    depth += 1
                elif src[j] == close:
                    depth -= 1
                    if depth == 0:
                        break
                elif src[j] == "\n":
                    return False
                j += 1
            if j >= n:
                return False
            i = j + 1
            continue
        if L.is_id_char(c) or c in "_@":
            j = i
            while j < n and (L.is_id_char(src[j]) or src[j] in "_@'."):
                j += 1
            i = j
            continue
        return False
    return False


def classify(u, r):
    src = r["proof_source"]
    s, e, w, dep = u["s"], u["e"], u["w"], u["dep"]
    ctx = pattern_ctx(src, s)
    if w == "rfl" and ctx == "rcases":
        return "A_pattern_rfl"
    if is_case_label(src, s):
        return "C_case_label"
    notes, fvars = file_ctx(r["file"])
    if w in notes:
        exp = " ".join(notes[w])
        last = dep.rsplit(".", 1)[-1]
        if dep in exp or re.search(r"(?<![\w.])" + re.escape(last) + r"(?![\w'])", exp):
            return "F_local_notation_alias"
        return "D_notation_other"
    if w in KEYWORDS:
        return "E_keyword"
    if (s > 0 and src[s - 1] in "[⟦⸨" and e < len(src) and src[e] in "]⟧⸩" and s > 1 and src[s - 2] not in " \n(") \
            or (e < len(src) and src[e] in "[(⁺⁻⟮" ):
        return "D_notation_token"
    if "." not in w and w != dep and is_tactic_position2(src, s, e):
        return "E_tactic_word"
    if w == "rfl" and is_tactic_position2(src, s, e):
        return "E_tactic_word"
    if is_field_label2(src, s, e):
        return "H_field_label"
    if "." not in w and w != dep:
        stmt_b = L.binder_names(r["stmt_source"] or "", "", "") | extra_binders(r["stmt_source"])
        pp_b = set()
        L._group_binders(r.get("pp_type") or "", pp_b)
        proof_b = L.binder_names("", src, "") | extra_binders(src)
        if w in stmt_b:
            return "B_local_stmt"
        if w in pp_b or w in fvars:
            return "B_local_section"
        if w in proof_b:
            return "B_local_proof"
    asc = in_by_ascription(src, s)
    if asc:
        return "G_unrecorded_" + asc
    if in_alternative_branch(src, s):
        return "G_unrecorded_branch"
    if ctx in ("rcases", "term"):
        return "X_pattern_other"
    if "." not in w and w != dep:
        return "X_suffix_other"
    return "X_fullname_other"


out = open(HERE / "out" / "unbacked_reclass2.jsonl", "w")
cls_occ = Counter()
cls_rows = defaultdict(set)
cls_dep = defaultdict(Counter)
for u in unb:
    r = recs[u["row"]]
    c = classify(u, r)
    u["cls2"] = c
    cls_occ[c] += 1
    cls_rows[c].add(u["row"])
    cls_dep[c][u["dep"]] += 1
    out.write(json.dumps(u, ensure_ascii=False) + "\n")
out.close()
res = {"occ_total": len(unb), "rows_total": len({u['row'] for u in unb}),
       "by_class": {c: {"occ": cls_occ[c], "rows": len(cls_rows[c]), "top_deps": cls_dep[c].most_common(8)}
                    for c, _ in cls_occ.most_common()}}
# rows by "worst" class: a row counted once in a precedence order
prec = ["A_pattern_rfl", "B_local_section", "B_local_stmt", "B_local_proof", "C_case_label", "E_keyword",
        "E_tactic_word", "D_notation_token", "D_notation_other", "H_field_label", "X_pattern_other",
        "X_suffix_other", "X_fullname_other", "F_local_notation_alias", "G_unrecorded_branch",
        "G_unrecorded_by_ascription", "G_unrecorded_assumption_notation"]
row_cls = defaultdict(set)
for u in unb:
    row_cls[u["row"]].add(u["cls2"])
first = Counter()
for i, cs in row_cls.items():
    for p in prec:
        if p in cs:
            first[p] += 1
            break
res["rows_by_precedence"] = dict(first)
# the four classes the brief names
brief = {"pattern_rfl": {"A_pattern_rfl"},
         "local_by_suffix": {"B_local_section", "B_local_stmt", "B_local_proof"},
         "struct_field_label": {"H_field_label"}}
for name, cs in brief.items():
    res.setdefault("brief_classes", {})[name] = {"occ": sum(cls_occ[c] for c in cs),
                                                 "rows": len(set().union(*[cls_rows[c] for c in cs]))}
other = set(cls_occ) - set().union(*brief.values())
res["brief_classes"]["other"] = {"occ": sum(cls_occ[c] for c in other),
                                 "rows": len(set().union(*[cls_rows[c] for c in other])),
                                 "subclasses": {c: [cls_occ[c], len(cls_rows[c])] for c in other}}
# Valued.v decomposition (reviewer 04's headline)
vv = Counter(u["cls2"] for u in unb if u["dep"] == "Valued.v")
vv_rows = defaultdict(set)
for u in unb:
    if u["dep"] == "Valued.v":
        vv_rows[u["cls2"]].add(u["row"])
res["Valued.v"] = {c: [vv[c], len(vv_rows[c])] for c in vv}
for d in ("Polynomial.X", "MvPolynomial.C", "PowerSeries.X", "Real.pi"):
    cc = Counter(u["cls2"] for u in unb if u["dep"] == d)
    rr = defaultdict(set)
    for u in unb:
        if u["dep"] == d:
            rr[u["cls2"]].add(u["row"])
    res[d] = {c: [cc[c], len(rr[c])] for c in cc}
json.dump(res, open(HERE / "reclass2.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(res, indent=1, ensure_ascii=False))
