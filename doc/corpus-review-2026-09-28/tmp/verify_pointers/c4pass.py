"""c4pass: does the TARGET carry text from the declaration's VALUE? (claim 4)

A statement's own text ends at the declaration's `:=` (or at `where` / the first `|` alternative for
equation-compiler definitions). `extract.py` strips a trailing `:=` from `stmt_source`, so ANY further
depth-0 `:=` that is not a `let`/`have`-binding inside the TYPE, any depth-0 `where`, and any depth-0
line-start `|` alternative means value text sits in `stmt_source`, and `target_text` keeps it.

Classes (a row may carry several):
  by_split     depth-0 value `:=` and the recorded proof starts with `by`  (extract.py:654-656 override)
  term_split   depth-0 value `:=` and the proof does not start with `by`   (extract.py:648-653 widest node)
  where_fields depth-0 `where` followed by at least one `name … :=` field    (earlier fields in the target)
  where_only   stmt ends with `where` and nothing after it                   (keyword only)
  arms         depth-0 line-start `|` alternative(s), stmt ends with `=>`   (earlier arms in the target)
Also: GAP-M2-032's rule, reviewer 03's three shapes, and whether the decoded TARGET stream shows it.
"""
import json, pickle, re, sys, time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, "/data/scmd/scratch/v5c-review/tmp/verify_pointers")
import vplib as L

HERE = Path("/data/scmd/scratch/v5c-review/tmp/verify_pointers")
GAP032 = re.compile(r":=\s*by\s*\n")
R03_DANGLE = re.compile(r"=>\s*\Z")
R03_WHEREF = re.compile(r"\bwhere\b[ \t]*\n(?:.*\n)*?[ \t]+[^\s|][^\n]*:=")
R03_TERM = re.compile(r":=\s*\S")
LETKW = re.compile(r"(?<![\w.'])(let|letI|have|haveI|set|show|obtain|suffices)(?![\w'])")
OPEN, CLOSE = "([{⟨⦃⟦", ")]}⟩⦄⟧"


def depth0_only(seg):
    """Blank bracketed content, so a keyword counts only where it stands at depth 0."""
    out, d = [], 0
    for ch in seg:
        if ch in OPEN:
            d += 1
            out.append(" ")
        elif ch in CLOSE:
            d = max(0, d - 1)
            out.append(" ")
        else:
            out.append(ch if d == 0 else " ")
    return "".join(out)


def scan(stmt):
    """-> dict of depth-0 markers over the comment/string-blanked statement."""
    s = L.strip_comments_strings(stmt)
    n = len(s)
    depth = 0
    value_assign = -1
    let_assign = 0
    where_at = -1
    bar_at = -1
    seg_start = 0          # start of the current depth-0 segment (after the last depth-0 `:=`)
    i = 0
    while i < n:
        c = s[i]
        if c in OPEN:
            depth += 1
        elif c in CLOSE:
            depth = max(0, depth - 1)
        elif depth == 0:
            if s.startswith(":=", i) and not s.startswith(":==", i):
                seg = depth0_only(s[seg_start:i])
                if LETKW.search(seg):
                    let_assign += 1            # a let/have binding inside the TYPE
                elif value_assign < 0:
                    value_assign = i
                seg_start = i + 2
                i += 2
                continue
            if s.startswith("where", i) and (i == 0 or not L.is_id_char(s[i - 1])) and \
                    (i + 5 >= n or not L.is_id_char(s[i + 5])) and where_at < 0:
                where_at = i
            if c == "|" and bar_at < 0 and not s.startswith("||", i) and (i == 0 or s[i - 1] != "|"):
                a = s.rfind("\n", 0, i) + 1
                if not s[a:i].strip():
                    bar_at = i
            if c == "\n":
                pass
        i += 1
    tail = s.rstrip()
    return {"value_assign": value_assign, "let_assign": let_assign, "where": where_at, "bar": bar_at,
            "ends_arrow": bool(re.search(r"(=>|↦)\Z", tail)), "ends_where": bool(re.search(r"\bwhere\Z", tail))}


def classify(stmt, proof):
    m = scan(stmt)
    s = L.strip_comments_strings(stmt)
    cls = []
    if m["value_assign"] >= 0 and (m["where"] < 0 or m["value_assign"] < m["where"]):
        cls.append("by_split" if (proof or "").lstrip().startswith("by") else "term_split")
    if m["where"] >= 0:
        after = s[m["where"] + 5:]
        if re.search(r"\S", after) and re.search(r":=", after):
            cls.append("where_fields")
        elif not re.search(r"\S", after):
            cls.append("where_only")
        else:
            cls.append("where_other")
    if m["bar"] >= 0 and (m["ends_arrow"] or "=>" in s[m["bar"]:]):
        cls.append("arms")
    if not cls and m["ends_arrow"]:
        cls.append("dangling_arrow")
    return cls, m


def work(k):
    rows = pickle.load(open(HERE / "rows" / f"chunk_{k:02d}.pkl", "rb"))
    rd = L.reader()
    out = []
    for r in rows:
        stmt = r["stmt_source"] or ""
        proof = r["proof_source"] or ""
        cls, m = classify(stmt, proof)
        g = bool(GAP032.search(stmt))
        r03 = [bool(R03_DANGLE.search(stmt)), bool(R03_WHEREF.search(stmt)),
               (r.get("value_sep") == " " and bool(R03_TERM.search(stmt)))]
        if not (cls or g or any(r03)):
            continue
        tgt = L.decode_marked(rd.example(r["row"])["target"])
        tview = L._MARK.sub(lambda mm: f"⟦P{mm.group(1)}⟧", tgt)
        out.append({"row": r["row"], "lib": r["lib"], "role": r["role"], "kw": r.get("keyword"),
                    "cls": cls, "gap032": g, "r03": r03, "let_assign": m["let_assign"],
                    "tgt_has_assign": ":=" in tview, "tgt_has_where": bool(re.search(r"\bwhere\b", tview)),
                    "tgt_has_arrow": "=>" in tview, "proof_len": len(proof), "stmt_len": len(stmt)})
    return out


if __name__ == "__main__":
    t0 = time.time()
    allr = []
    with Pool(12) as p:
        for o in p.imap_unordered(work, range(48)):
            allr += o
    allr.sort(key=lambda x: x["row"])
    json.dump(allr, open(HERE / "c4pass_rows.json", "w"))
    N = 697393
    c = Counter()
    lib = Counter()
    lib_not032 = Counter()
    cls_not032 = Counter()
    for x in allr:
        val = [k for k in x["cls"] if k in ("by_split", "term_split", "where_fields", "arms")]
        if val:
            c["value_text_rows"] += 1
            lib[x["lib"]] += 1
            if not x["gap032"]:
                c["value_text_rows_not032"] += 1
                lib_not032[x["lib"]] += 1
                for k in val:
                    cls_not032[k] += 1
            if x["tgt_has_assign"] or x["tgt_has_where"] or x["tgt_has_arrow"]:
                c["value_text_rows_visible_in_target"] += 1
        for k in x["cls"]:
            c["cls_" + k] += 1
        if x["gap032"]:
            c["gap032"] += 1
            if not val:
                c["gap032_without_value_text"] += 1
        r03u = any(x["r03"])
        if r03u:
            c["r03_three_shapes"] += 1
            if not x["gap032"]:
                c["r03_three_shapes_not032"] += 1
            if not val:
                c["r03_three_shapes_without_value_text"] += 1
        if x["let_assign"]:
            c["rows_with_let_in_type"] += 1
    res = {"counts": dict(c), "by_lib": dict(lib), "by_lib_not032": dict(lib_not032),
           "classes_not032": dict(cls_not032), "elapsed": round(time.time() - t0, 1)}
    json.dump(res, open(HERE / "c4pass.json", "w"), indent=1)
    print(json.dumps(res, indent=1))
