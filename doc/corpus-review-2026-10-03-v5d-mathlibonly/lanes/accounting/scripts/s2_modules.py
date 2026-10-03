"""s2 — stream every text/modules/<M>.jsonl and text/src/<M>.lean (and the one unelaborated module's
source from the workspace) and project what the accounting lane needs.

Writes
- out/decls.jsonl   one line per `decl` record: module, cmd, kind, consts, s, e, declId text,
                    whether a `value` region exists, after_colon
- out/checks.jsonl  one line per `check` record: module, const, status, raw, tags, err (first 600 chars)
- out/rowrecs.jsonl one line per `row` record: module, const, proof length, n renamed, has refs
- out/grep.jsonl    per module: crude source counts of theorem/lemma declarations
                    (raw line regex; and the same after blanking Lean's own comment spans)
- out/s2_modules.json totals
Offsets in records are code points of the source (FORMAT.md), so Python str slicing applies.
"""
import collections
import json
import re
import sys
from pathlib import Path

REL = Path("/data/scmd/scratch/v5d/ml-review/release")
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/accounting/out")
WS = Path("/data/scmd/lean/library-v4.33.1/flt/.lake/packages/mathlib")

# a crude declaration-head regex: start of line, optional attributes on the same line, optional
# modifiers, then the keyword. It also counts heads inside strings and misses `... in theorem` on
# one line; it is a cross-check, nothing more.
HEAD = re.compile(r"^[ \t]*(?:@\[[^\n]*?\][ \t]*)*(?:(?:private|protected|nonrec|noncomputable|public|scoped|unsafe|partial)[ \t]+)*(theorem|lemma)\b")
# any `theorem`/`lemma` keyword followed by a name, anywhere on a line (catches `open X in theorem`)
ANY = re.compile(r"(?<![\w.'])(theorem|lemma)[ \t]+[^\s:({\[\"]")

mods = sorted(p.name[:-len(".jsonl")] for p in (REL / "text" / "modules").glob("*.jsonl"))
print("modules", len(mods), file=sys.stderr)
tot = collections.Counter()
kinds = collections.Counter()
with open(OUT / "decls.jsonl", "w") as fd, open(OUT / "checks.jsonl", "w") as fk, \
        open(OUT / "rowrecs.jsonl", "w") as fr, open(OUT / "grep.jsonl", "w") as fg:
    for mi, m in enumerate(mods):
        src = (REL / "text" / "src" / f"{m}.lean").read_bytes().decode("utf-8")
        comments = []
        with open(REL / "text" / "modules" / f"{m}.jsonl", "rb") as fh:
            for line in fh:
                if b'"t":"decl"' in line:
                    o = json.loads(line)
                    if o["t"] != "decl":
                        continue
                    reg = o["regions"]
                    did = reg.get("declId")
                    dtext = src[did[0]:did[1]] if did else None
                    kinds[o["kind"]] += 1
                    tot["decl"] += 1
                    fd.write(json.dumps({"m": m, "cmd": o["cmd"], "kind": o["kind"], "consts": o["consts"],
                                         "s": o["s"], "e": o["e"], "declId": dtext,
                                         "value": "value" in reg, "ac": o["after_colon"],
                                         "regions": reg,
                                         "attrs": (src[reg["attributes"][0]:reg["attributes"][1]][:400]
                                                   if "attributes" in reg else None)},
                                        ensure_ascii=False) + "\n")
                elif b'"t":"check"' in line:
                    o = json.loads(line)
                    if o["t"] != "check":
                        continue
                    tot["check"] += 1
                    if o["const"] is None:
                        tot["check_null_const"] += 1
                    fk.write(json.dumps({"m": m, "c": o["const"], "st": o["status"], "raw": o.get("raw"),
                                         "tags": o.get("tags"), "err": (o.get("err") or "")[:600]},
                                        ensure_ascii=False) + "\n")
                elif b'"t":"row"' in line:
                    o = json.loads(line)
                    if o["t"] != "row":
                        continue
                    tot["row"] += 1
                    fr.write(json.dumps({"m": m, "c": o["const"], "plen": len(o["proof"]),
                                         "nren": len(o["renamed"]), "refs": "refs" in o}) + "\n")
                elif b'"t":"comment"' in line:
                    o = json.loads(line)
                    if o["t"] == "comment":
                        comments.append((o["s"], o["e"]))
        # blank Lean's own comment spans (code points), keep newlines
        chars = list(src)
        for s, e in comments:
            for i in range(s, min(e, len(chars))):
                if chars[i] != "\n":
                    chars[i] = " "
        blank = "".join(chars)
        raw_head = sum(1 for l in src.split("\n") if HEAD.match(l))
        nc_head = sum(1 for l in blank.split("\n") if HEAD.match(l))
        nc_any = sum(len(ANY.findall(l)) for l in blank.split("\n"))
        fg.write(json.dumps({"m": m, "raw_head": raw_head, "nc_head": nc_head, "nc_any": nc_any,
                             "n_comments": len(comments)}) + "\n")
        if mi % 1000 == 0:
            print(mi, m, dict(tot), file=sys.stderr)
    # the one selected module that failed elaboration: its source from the workspace, no records
    m = "Mathlib.CategoryTheory.Bicategory.Product"
    src = (WS / (m.replace(".", "/") + ".lean")).read_text()
    fg.write(json.dumps({"m": m, "raw_head": sum(1 for l in src.split("\n") if HEAD.match(l)),
                         "nc_head": None, "nc_any": None, "n_comments": None, "unelaborated": True}) + "\n")

summary = {"totals": dict(tot), "decl_kinds": dict(kinds.most_common())}
(OUT / "s2_modules.json").write_text(json.dumps(summary, indent=1))
print(json.dumps(summary, indent=1))
