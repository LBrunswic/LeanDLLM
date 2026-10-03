"""s08b: the NC-11 hits of the view's builder, re-classified after reading s08's samples (JUDGED rules,
each checked against the hits it captures; out/spelled_refined.json lists every hit with its class).

DATABASE span gaps (a constant printed or written with no reference span):
- recorded:<shape>      compliance.UNRECORDED_SHAPES (GAP-M2-036/037/038), as the builder labels them;
- db:manifold_pct       `mfderiv%`, `HasMFDerivAt%`, `TangentSpace%`, `tangentMap%`, `MDiffAt`: the
                        GAP-M2-037 manifold notation in its `name%` elaborator form, which
                        `compliance.unrecorded_shape` does not recognise (it tests `name[` only);
- db:repeated_domain    statement: the constant repeats the previous arrow/binder domain
                        (`Set x₀ → ⟦Set⟧ x₀ → Prop`): the second copy has no span (render pass);
- db:explicit_print     statement: inside an explicit (`.{…}`) print or a pp.analyze-inferred binder
                        type (`fun (x_scmdbN : …)`): no span;
- db:other_written      any other dotted full name with no span.
CHECKER false positives (NC-11 is lexical; the token is not a term reference):
- fp:universe           a universe level (`Type w`, `max u w`, `.{w}`, `w + 1`);
- fp:open               a namespace after `open`/`open scoped`;
- fp:case_tag           `case a.b | c =>`, `| @cons … =>`, `next … =>` alternative names / tactic;
- fp:keyword            the sort keyword `Type`/`Sort` resolved to a same-named constant;
- fp:local              an uncanonical LOCAL name (`split_ifs with h`, `introv`, `wlog lt`, `where aux`)
                        that resolves to a same-named constant (also an Article 4 gap in the database).
- unclassified.
"""
from __future__ import annotations

import collections
import json
import re
from pathlib import Path

OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/view/out")
MANIFOLD = {"mfderiv", "HasMFDerivAt", "TangentSpace", "tangentMap", "MDiffAt", "mfderivWithin",
            "HasMFDerivWithinAt", "MDifferentiableAt", "MDifferentiable", "MDifferentiableOn",
            "MDifferentiableWithinAt", "tangentMapWithin", "ContMDiff", "ContMDiffAt", "ContMDiffOn",
            "ContMDiffWithinAt", "CMDiff", "CMDiffAt", "MDiff", "MDiffAt"}
UNIV_CH = re.compile(r"^[\sA-Za-z_₀-₉0-9'+(),]*$")


def is_universe(left: str, right: str, tok: str) -> bool:
    if "." in tok:
        return False
    line = left.split("\n")[-1]
    for anchor in (r"\bType\b", r"\bSort\b", r"\.\{"):
        ms = list(re.finditer(anchor, line))
        if ms:
            between = line[ms[-1].end():]
            if UNIV_CH.match(between) and "}" not in between and ":" not in between:
                return True
    if re.match(r"^\s*\+\s*\d", right) and re.search(r"(?:\.\{|\bmax\b|\bimax\b|\bType\b|\bSort\b)[^:}]*$", line):
        return True
    return False


def classify(h: dict) -> str:
    if h["shape"]:
        return "recorded:" + h["shape"]
    ctx = h["ctx"]
    i, j = ctx.index("⟦"), ctx.index("⟧")
    left, tok, right = ctx[:i], ctx[i + 1:j], ctx[j + 1:]
    line = left.split("\n")[-1]
    if tok.split(".")[-1] in MANIFOLD and (right.startswith("%") or right.startswith("[")):
        return "db:manifold_pct"
    if is_universe(left, right, tok):
        return "fp:universe"
    if re.search(r"\bopen(?:\s+scoped)?(?:\s+[\w.'₀-₉]+)*\s*$", line):
        return "fp:open"
    if (re.search(r"\bcase\s+[\w.'₀-₉|\s@]*$", line) or re.search(r"\|\s*@\s*$", line)
            or (re.match(r"^\s*$", line) and tok == "next")):
        return "fp:case_tag"
    if tok in ("Type", "Sort") and re.match(r"^\s", right):
        return "fp:keyword"
    if h["part"] == "target":
        if re.search(re.escape(tok) + r"(?:\.\{[^}]*\})?\s[^→]*→\s*(?:\(\s*x[\w₀-₉]* : )?$", left):
            return "db:repeated_domain"
        if right.startswith(".{") or re.search(r"x_scmdb\d+\s*:[^)]*$", left):
            return "db:explicit_print"
    if "." not in tok and re.match(r"^[a-z][\w'₀-₉]*$", tok) and not h["constant"].endswith(tok) is False:
        pass
    if "." not in tok and re.match(r"^[a-z][\w'₀-₉]*$", tok):
        return "fp:local"
    c = h["constant"]
    if tok == c or c.endswith("." + tok):
        return "db:other_written"
    return "unclassified"


rows_out = collections.Counter()
hits = collections.Counter()
detail = []
per_row = []
for line in open(OUT / "replay_rows.jsonl", encoding="utf-8"):
    o = json.loads(line)
    hs = o.get("spelled")
    if not hs:
        continue
    cls = [classify(h) for h in hs]
    hits.update(cls)
    for h, k in zip(hs, cls):
        detail.append({"row": o["row"], "module": o["module"], "class": k, "part": h["part"], "token": h["token"],
                       "constant": h["constant"], "ctx": h["ctx"]})
    ks = set(cls)
    db = {k for k in ks if k.startswith(("db:", "recorded:"))}
    fp = {k for k in ks if k.startswith("fp:")}
    if db:
        out = "database_gap(+maybe_fp)"
    elif fp and not (ks - fp):
        out = "checker_false_positive_only"
    else:
        out = "unclassified"
    rows_out[out] += 1
    per_row.append({"row": o["row"], "reason": o["reason"], "classes": sorted(ks), "outcome": out})
res = {"hits_by_class": dict(hits.most_common()), "rows_by_outcome": dict(rows_out),
       "fp_only_rows_by_class": dict(collections.Counter(c for r in per_row if r["outcome"] == "checker_false_positive_only" for c in r["classes"])),
       "db_rows_by_class": dict(collections.Counter(c for r in per_row if r["outcome"].startswith("database") for c in r["classes"] if not c.startswith("fp:"))),
       "rows": per_row, "hits": detail}
(OUT / "spelled_refined.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
print(json.dumps({k: res[k] for k in ("hits_by_class", "rows_by_outcome", "fp_only_rows_by_class", "db_rows_by_class")}, indent=1, ensure_ascii=False))
