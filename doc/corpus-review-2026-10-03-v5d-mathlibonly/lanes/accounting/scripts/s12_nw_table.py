"""s12 — the not_written mechanism table, from out/not_written.tsv (s3) with s4's refinements
(no-decl rows by name suffix). Reads no release file. Writes out/s12_nw_table.json."""
import collections, csv, json, re
from pathlib import Path
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/accounting/out")
def mech(x):
    c, n = x["class"], x["name"].split(".")[-1]
    if c in ("instance_decl/named_primary", "instance_decl/anon_primary(sole const)"):
        return "AUTHORED PROOF: Prop-valued `instance` command"
    if c == "other_decl/Lean.Parser.Command.mutual":
        return "AUTHORED PROOF: theorem/lemma inside `mutual ... end`"
    if c in ("thm_decl/attr:no_attr", "instance_decl/twin:no_attr", "definition_decl/no_attr", "definition_decl/other_attr"):
        return "AUTHORED PROOF: `where`-clause auxiliary declaration"
    if c.startswith("alias/"):
        return "AUTHORED STATEMENT, no proof: `alias`"
    if c in ("structure_decl/projection", "no_decl/projection") or (c.startswith("no_decl") and x["projection"] == "True" and not (n.endswith("_assoc") or n.endswith("_iff") or n == "ext")):
        return "AUTHORED STATEMENT, no proof: structure/class Prop field or parent projection"
    a = x["attrs"]
    if c == "other_decl/Lean.Elab.Command.command_Irreducible_def____": return "generated: irreducible_def `_def` lemma"
    if c == "other_decl/Lean.runCmd": return "generated: run_cmd template instance"
    if c == "other_decl/Lean.Parser.Command.attribute": return "generated: `attribute [...]` command after the fact"
    if "mk_iff" in c or c == "other_decl/Mathlib.Tactic.MkIff.mkIffOfInductiveProp" or (c.startswith("structure_decl/to_") and n.endswith("_iff")):
        return "generated: @[mk_iff]"
    if c.endswith("higher_order"): return "generated: @[higher_order]"
    if c.startswith("no_decl"):
        if n.endswith("_assoc") or n == "assoc": return "generated: @[reassoc] `_assoc`"
        if n == "ext" or n.endswith("_iff"): return "generated: @[ext] `ext`/`ext_iff`"
        if n.endswith("_apply") or n.endswith("_app"): return "generated: @[elementwise] `_apply`"
        if x["instance"] == "True": return "generated: instance with no declaring command (deriving / macro)"
        return "generated: other, no declaring command"
    if "simps" in c: return "generated: @[simps]"
    if "to_dual" in c or (c == "thm_decl/SAME_NAME_AS_WRITTEN" and "to_dual" in a and "to_additive" not in a): return "generated: @[to_dual] twin"
    if "to_additive" in c or (c == "thm_decl/SAME_NAME_AS_WRITTEN" and "to_additive" in a): return "generated: @[to_additive] twin"
    if c in ("thm_decl/attr:other_attr", "thm_decl/SAME_NAME_AS_WRITTEN"): return "generated: @[to_fun] / other attribute twin"
    return "other: " + c
cnt, ex = collections.Counter(), collections.defaultdict(list)
with open(OUT / "not_written.tsv") as fh:
    for x in csv.DictReader(fh, delimiter="\t"):
        m = mech(x); cnt[m] += 1
        if len(ex[m]) < 4: ex[m].append(x["name"])
out = {"total": sum(cnt.values()), "table": [[m, v, ex[m]] for m, v in cnt.most_common()]}
(OUT / "s12_nw_table.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(out["total"])
for m, v, e in out["table"]: print(f"{v:7d}  {m:70s} {e[:2]}")
