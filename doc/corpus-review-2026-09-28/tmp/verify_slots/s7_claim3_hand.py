"""verify_slots — CLAIM 3 precision: open the .lean file and find the `variable` that binds each omitted name.

For a flagged declaration, read its .lean file up to the declaration's start line and replay the scope
structure: `section`/`namespace` push a scope, `end` pops it (dropping its variables), a `variable …`
command (continued over indented lines) adds its binder names to the current scope, and a
`variable … in` prefix binds only the declaration it wraps (read from the record's prefix_source).
An omitted name is CONFIRMED if some in-scope `variable` binds it. The printed context is what I then
read by eye — the replay is an aid to the hand check, not the verdict.
"""
import json, pickle, random, re, sys
from pathlib import Path
import numpy as np

OUT = Path("/data/scmd/scratch/v5c-review/tmp/verify_slots")
rx = pickle.load(open(OUT / "records_extract.pkl", "rb")); prem, rowrec = rx["prem"], rx["rowrec"]; del rx
names = pickle.load(open(OUT / "names.pkl", "rb"))["names"]
idx = np.load(OUT / "idx.npz"); name_id = idx["name_id"]
fl = np.load(OUT / "claim3_flags.npz")
mi = pickle.load(open(OUT / "claim3_miss.pkl", "rb")); tmiss, pmiss = mi["tmiss"], mi["pmiss"]
IDENT = re.compile(r"[^\W\d][\w'₀-₉ᵢ-ᵪ!?.]*|«[^»]*»")
CMD = re.compile(r"^(theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom|example|"
                 r"@\[|/--|/-|--|open|namespace|section|end|variable|universe|noncomputable|private|protected|"
                 r"attribute|set_option|include|omit|local|scoped|notation|macro|syntax|alias|export|#|irreducible_def|"
                 r"initialize|mutual|deriving|elab|termination_by|decreasing_by)\b")


def binder_names(text):
    """Names bound by the depth-0 bracket groups of a `variable` command (nesting-aware)."""
    out, i, n = set(), 0, len(text)
    while i < n:
        if text[i] in "({[⦃":
            depth, j = 0, i
            while j < n:
                if text[j] in "({[⦃⟨": depth += 1
                elif text[j] in ")}]⦄⟩":
                    depth -= 1
                    if depth == 0: break
                j += 1
            g = text[i + 1:j]
            d, cut = 0, None
            for k, ch in enumerate(g):
                if ch in "({[⦃⟨": d += 1
                elif ch in ")}]⦄⟩": d -= 1
                elif ch == ":" and d == 0 and g[k:k + 2] != ":=": cut = k; break
            head = g[:cut] if cut is not None else g
            out.update(IDENT.findall(head))
            i = j + 1
        else:
            i += 1
    return out


def in_scope_variables(path, line_no):
    """{name: (line, text)} of variable binders in scope at 1-based `line_no`."""
    try:
        lines = Path(path).read_text(encoding="utf-8").split("\n")
    except Exception:
        return None
    stack = [dict()]
    i = 0
    stop = max(0, line_no - 1)
    in_block_comment = 0
    while i < stop:
        ln = lines[i]
        s = ln.strip()
        if in_block_comment:
            in_block_comment += s.count("/-") - s.count("-/")
            i += 1; continue
        if s.startswith("/-") and "-/" not in s:
            in_block_comment = 1; i += 1; continue
        if re.match(r"^(section|namespace)\b", s) and ln == ln.lstrip():
            stack.append(dict())
        elif re.match(r"^end\b", s) and ln == ln.lstrip():
            if len(stack) > 1:
                stack.pop()
        elif re.match(r"^variable\b", s) and ln == ln.lstrip():
            text = s; j = i + 1
            while j < stop and lines[j].startswith((" ", "\t")) and lines[j].strip():
                text += " " + lines[j].strip(); j += 1
            if not re.search(r"\bin\s*$", text):
                for nm in binder_names(text):
                    stack[-1][nm] = (i + 1, text[:160])
            i = j; continue
        i += 1
    merged = {}
    for d in stack:
        merged.update(d)
    return merged


def check(rec, miss):
    ds = rec.get("decl_start") or [0, 0]
    vars_ = in_scope_variables(rec.get("file"), int(ds[0]))
    pre = binder_names(rec.get("prefix_source") or "") if "variable" in (rec.get("prefix_source") or "") else set()
    verdict = {}
    for m in miss:
        if vars_ is None:
            verdict[m] = "file?"
        elif m in vars_:
            verdict[m] = f"variable@L{vars_[m][0]}"
        elif m in pre:
            verdict[m] = "variable…in prefix"
        else:
            verdict[m] = "NOT-FOUND"
    return verdict, vars_


rng = random.Random(20260928)
out = {"targets": [], "slots": [], "slots_expl": [], "targets_inst_only": []}
t_named = np.flatnonzero(fl["t_NAMED"])
for r in rng.sample(sorted(t_named.tolist()), 25):
    rec = rowrec[r]; miss, ppi, sri = tmiss[r]
    v, vars_ = check(rec, miss)
    out["targets"].append({"row": r, "decl": rec["full_name"], "file": rec["file"], "line": (rec.get("decl_start") or [0])[0],
                           "keyword": rec["keyword"], "missing": v, "pp_inst": ppi, "src_inst": sri,
                           "stmt": (rec["stmt_source"] or "")[:260], "pp": " ".join((rec["pp_type"] or "").split())[:260],
                           "var_lines": sorted({x for m in miss if vars_ and m in vars_ for x in [vars_[m]]})[:4]})
# slots: sample OCCURRENCES uniformly, then read their premise
p_named = fl["p_NAMED"]
occ_idx = np.flatnonzero(p_named[name_id])
for s in np.random.default_rng(20260928).choice(occ_idx, size=25, replace=False):
    nid = int(name_id[s]); rec = prem[names[nid]]; miss, ppi, sri = pmiss[nid]
    v, vars_ = check(rec, miss)
    out["slots"].append({"premise": names[nid], "file": rec["file"], "line": (rec.get("decl_start") or [0])[0],
                         "keyword": rec["keyword"], "missing": v, "pp_inst": ppi, "src_inst": sri,
                         "stmt": (rec["stmt_source"] or "")[:260], "pp": " ".join((rec["pp_type"] or "").split())[:260],
                         "var_lines": sorted({x for m in miss if vars_ and m in vars_ for x in [vars_[m]]})[:4]})
p_expl = fl["p_EXPL"]
occ_idx = np.flatnonzero(p_expl[name_id])
for s in np.random.default_rng(7).choice(occ_idx, size=15, replace=False):
    nid = int(name_id[s]); rec = prem[names[nid]]; miss, ppi, sri = pmiss[nid]
    v, vars_ = check(rec, miss)
    out["slots_expl"].append({"premise": names[nid], "file": rec["file"], "line": (rec.get("decl_start") or [0])[0],
                              "keyword": rec["keyword"], "missing": v,
                              "stmt": (rec["stmt_source"] or "")[:260], "pp": " ".join((rec["pp_type"] or "").split())[:260],
                              "var_lines": sorted({x for m in miss if vars_ and m in vars_ for x in [vars_[m]]})[:4]})
t_inst_only = np.flatnonzero(fl["t_INST"] & ~fl["t_NAMED"])
for r in rng.sample(sorted(t_inst_only.tolist()), min(15, len(t_inst_only))):
    rec = rowrec[r]; miss, ppi, sri = tmiss[r]
    out["targets_inst_only"].append({"row": r, "decl": rec["full_name"], "file": rec["file"],
                                     "line": (rec.get("decl_start") or [0])[0], "pp_inst": ppi, "src_inst": sri,
                                     "stmt": (rec["stmt_source"] or "")[:300],
                                     "pp": " ".join((rec["pp_type"] or "").split())[:300]})
# automated replay over a larger seeded sample, as a scale estimate of the hand check
agg = {}
for lab, pool, get in (("targets", t_named, lambda r: (rowrec[r], tmiss[r][0])),
                       ("slot_premises", np.flatnonzero(p_named), lambda n: (prem[names[n]], pmiss[n][0]))):
    c = {"decls": 0, "all_missing_found": 0, "some_not_found": 0, "file_unreadable": 0}
    for x in random.Random(1).sample(sorted(pool.tolist()), 400):
        rec, miss = get(x)
        v, _ = check(rec, miss)
        c["decls"] += 1
        if any(val == "file?" for val in v.values()):
            c["file_unreadable"] += 1
        elif all(val != "NOT-FOUND" for val in v.values()):
            c["all_missing_found"] += 1
        else:
            c["some_not_found"] += 1
    agg[lab] = c
out["replay_400"] = agg
json.dump(out, open(OUT / "claim3_hand.json", "w"), indent=1, ensure_ascii=False, default=str)
print(json.dumps(agg, indent=1))
