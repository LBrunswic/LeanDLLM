"""s4 — refine s3's classes and break the exclusions down.

(a) AUX_OF_PARENT / GENERATED exclusions by the name's last-component pattern, range presence, and
    whether the recorded parent is a constant at all (an authored `_foo` theorem's "parent" is its
    namespace).
(b) not_written rows in a theorem-kind decl: a TWIN when another constant of the same command has
    the command's check record (to_additive translating only the namespace keeps the last component).
(c) not_written rows bound by no decl: by name suffix.
(d) not_written Prop-valued instances (the instance command's own constant): body form, from the
    source text of the command's value region; and a seeded sample (seed 20261003) to read.
Writes out/s4_classes.json and out/samples/instances.md.
"""
import collections
import json
import random
import re
import sys
from pathlib import Path

REL = Path("/data/scmd/scratch/v5d/ml-review/release")
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/accounting/out")
(OUT / "samples").mkdir(exist_ok=True)
rng = random.Random(20261003)

TC = {}
names = set()
with open(OUT / "target_consts.jsonl") as fh:
    for line in fh:
        c = json.loads(line)
        TC[c["id"]] = c
        names.add(c["n"])


def last(n):
    return n.split(".")[-1]


def pattern(comp):
    s = re.sub(r"\d+", "N", comp)
    return s


# ---- (a) exclusions ---------------------------------------------------------------------------
aux_pat = collections.Counter()
gen_pat = collections.Counter()
aux_parent_missing = []
aux_examples = collections.defaultdict(list)
with open(REL / "exclusions.jsonl", "rb") as fh:
    for line in fh:
        e = json.loads(line)
        c = TC[e["const"]]
        comp = last(e["name"])
        has_range = c["r"] is not None
        if e["reason"] == "AUX_OF_PARENT":
            # the internal component: the first component starting with `_` (Name.isInternalDetail)
            parts = e["name"].split(".")
            internal = next((p for p in parts if p.startswith("_")), None)
            key = (pattern(internal) if internal else "no_underscore:" + pattern(comp), has_range)
            aux_pat[key] += 1
            if len(aux_examples[key]) < 3:
                aux_examples[key].append(e["name"])
            if e["parent"] not in names:
                aux_parent_missing.append((e["name"], e["parent"], has_range, e["module"]))
        else:
            gen_pat[pattern(comp)] += 1

# ---- checks, decls ------------------------------------------------------------------------------
checked = set()
with open(OUT / "checks.jsonl") as fh:
    for line in fh:
        checked.add(json.loads(line)["c"])
decls = []
decls_of = collections.defaultdict(list)
with open(OUT / "decls.jsonl") as fh:
    for line in fh:
        d = json.loads(line)
        decls_of_i = len(decls)
        decls.append(d)
        for c in d["consts"]:
            decls_of[c].append(decls_of_i)

# ---- not_written rows from s3's table -----------------------------------------------------------
NW = []
with open(OUT / "not_written.tsv") as fh:
    head = fh.readline().rstrip("\n").split("\t")
    for line in fh:
        NW.append(dict(zip(head, line.rstrip("\n").split("\t"))))

same_name = collections.Counter()
same_name_ex = []
nodecl_suffix = collections.Counter()
nodecl_ex = collections.defaultdict(list)
inst_rows = []
for r in NW:
    c = int(r["const"])
    cls = r["class"]
    if cls == "thm_decl/SAME_NAME_AS_WRITTEN":
        ds = [decls[i] for i in decls_of[c] if decls[i]["kind"] in ("Lean.Parser.Command.theorem", "lemma")]
        other_checked = [x for d in ds for x in d["consts"] if x in checked and x != c]
        if other_checked:
            same_name["twin_of_checked:" + ("to_additive" if "to_additive" in (ds[0]["attrs"] or "")
                                            else "to_dual" if "to_dual" in (ds[0]["attrs"] or "")
                                            else "other")] += 1
        else:
            same_name["NO_OTHER_CHECKED_CONST"] += 1
            same_name_ex.append((r["name"], r["module"], [d["declId"] for d in ds]))
    elif cls.startswith("no_decl/"):
        comp = last(r["name"])
        if comp.endswith("_assoc") or comp == "assoc":
            k = "_assoc (reassoc)"
        elif comp == "ext_iff":
            k = "ext_iff"
        elif comp == "ext":
            k = "ext"
        elif comp.endswith("_iff"):
            k = "*_iff"
        elif comp.endswith("_apply") or comp.endswith("_app"):
            k = "*_apply/_app"
        elif comp.endswith("_def"):
            k = "*_def"
        elif r["projection"] == "True":
            k = "projection"
        elif r["instance"] == "True":
            k = "instance"
        else:
            k = "other"
        nodecl_suffix[k] += 1
        if len(nodecl_ex[k]) < 400:
            nodecl_ex[k].append((r["row"], r["name"], r["module"]))
    elif cls in ("instance_decl/named_primary", "instance_decl/anon_primary(sole const)"):
        inst_rows.append(r)

# ---- (d) instance bodies --------------------------------------------------------------------------
by_mod = collections.defaultdict(list)
for r in inst_rows:
    by_mod[r["module"]].append(r)
form = collections.Counter()
body_len = []
sample_pool = []
for m, rs in by_mod.items():
    src = (REL / "text" / "src" / f"{m}.lean").read_bytes().decode("utf-8")
    for r in rs:
        c = int(r["const"])
        d = next(decls[i] for i in decls_of[c] if decls[i]["kind"] == "Lean.Parser.Command.instance")
        reg = d["regions"]
        text = src[d["s"]:d["e"]]
        if "value" in reg:
            v = src[reg["value"][0]:reg["value"][1]].lstrip()
            if v.startswith("where"):
                f = "where"
            elif v.startswith(":= by") or v.startswith(":=\n  by") or re.match(r":=\s*by\b", v):
                f = ":= by"
            elif v.startswith(":="):
                f = ":= term"
            elif v.startswith("|"):
                f = "equations"
            else:
                f = "other:" + v[:10]
            body_len.append(len(v))
        else:
            f = "no_value_region"
        form[f] += 1
        sample_pool.append((int(r["row"]), r["name"], m, f, text[:900]))
sample = rng.sample(sample_pool, 20)
with open(OUT / "samples" / "instances.md", "w") as fo:
    fo.write("# not_written Prop-valued instances: seeded sample (20 of %d, seed 20261003)\n\n" % len(sample_pool))
    for row, name, m, f, text in sorted(sample):
        fo.write(f"## row {row} `{name}` ({m}) — body form `{f}`\n\n```lean\n{text}\n```\n\n")
body_len.sort()

out = {
    "aux_of_parent_patterns": [[k[0], k[1], v, aux_examples[k]] for k, v in aux_pat.most_common()],
    "aux_parent_not_a_target_constant": aux_parent_missing[:60],
    "n_aux_parent_not_a_target_constant": len(aux_parent_missing),
    "generated_patterns": gen_pat.most_common(),
    "same_name_split": dict(same_name), "same_name_no_other_checked_examples": same_name_ex[:30],
    "nodecl_suffix": dict(nodecl_suffix.most_common()),
    "nodecl_examples": {k: rng.sample(v, min(10, len(v))) for k, v in nodecl_ex.items()},
    "instance_primary_rows": len(inst_rows), "instance_body_form": dict(form.most_common()),
    "instance_body_len_quartiles": [body_len[int(q * (len(body_len) - 1))] for q in (0, .25, .5, .75, .9, 1)]
    if body_len else None,
}
(OUT / "s4_classes.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
for k, v in out.items():
    print(k, json.dumps(v, ensure_ascii=False)[:2500])
