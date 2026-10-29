# V-acc v3: ACC-01 re-derived by an independent route. Every `not_written` row is classified by WHERE
# Lean's info tree binds its name (the `occ` record with binder=true): at the command's declId, at the
# `instance` keyword (anonymous instance), inside the command's `where` region, at an attribute (a
# twin), or nowhere — joined to the binding `decl` record's command kind and the constant's own flags
# (constants.jsonl: kind thm, is_instance). Also checks, over ALL modules, which command kinds carry
# check (K) records. Writes a seeded sample of authored instance rows with their full command text.
import collections, json, os, pickle, random, re, sys

R = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-acc/out"
P = pickle.load(open(f"{OUT}/proj.pkl", "rb"))
proj = P["proj"]
NAMES = [json.loads(l) for l in open(f"{R}/names.jsonl")]


def disp(nid):
    out = []
    while nid:
        p, k, part = NAMES[nid - 1][:3]
        out.append(str(part))
        nid = p
    return ".".join(reversed(out))


status, nw_by_mod = {}, collections.defaultdict(set)
for line in open(f"{R}/text/rows.jsonl"):
    t = json.loads(line)
    status[t["c"]] = (t["row"], t["status"], t["module"])
    if t["status"] == "not_written":
        nw_by_mod[t["module"]].add(t["c"])

SHORT = lambda k: k.rsplit(".", 1)[-1]
check_kinds = collections.Counter()
check_null = 0
cls = collections.Counter()
cls_inst = collections.Counter()
authored = []          # (c, kind, pos, module, decl, binder)
pos_examples = collections.defaultdict(list)
mods = sorted(p[:-6] for p in os.listdir(f"{R}/text/modules"))
for M in mods:
    nw = nw_by_mod.get(M, set())
    decls, checks, binders = [], [], collections.defaultdict(list)
    with open(f"{R}/text/modules/{M}.jsonl") as fh:
        for line in fh:
            if '"t":"decl"' in line:
                decls.append(json.loads(line))
            elif '"t":"check"' in line:
                checks.append(json.loads(line))
            elif nw and line.startswith('{"binder":true,') and '"const":' in line:
                o = json.loads(line)
                if o["const"] in nw:
                    binders[(o["cmd"], o["const"])].append(o)
    decl_of = collections.defaultdict(list)
    for d in decls:
        for c in d["consts"]:
            decl_of[c].append(d)
    for k in checks:
        if k["const"] is None:
            check_null += 1
            continue
        check_kinds[tuple(sorted({SHORT(d["kind"]) for d in decl_of.get(k["const"], [])}))] += 1
    if not nw:
        continue
    src = None
    for c in nw:
        ds = decl_of.get(c, [])
        best = None
        for d in ds:
            for b in binders.get((d["cmd"], c), []):
                rg = d["regions"]
                if b["kind"] == "Lean.Parser.Command.declId":
                    p = (0, "declId")
                elif b["kind"] == "instance":
                    p = (1, "instance_kw")
                elif "where" in rg and rg["where"][0] <= b["s"] < rg["where"][1]:
                    p = (2, "where")
                elif "attributes" in rg and rg["attributes"][0] <= b["s"] < rg["attributes"][1]:
                    p = (3, "attr:" + b["kind"])
                else:
                    p = (4, "other:" + b["kind"])
                if best is None or p[0] < best[0][0]:
                    best = (p, d, b)
        if best is None:
            key = (SHORT(ds[0]["kind"]) if ds else "NO_DECL", "no_binder")
            d = ds[0] if ds else None
            b = None
        else:
            key = (SHORT(best[1]["kind"]), best[0][1])
            d, b = best[1], best[2]
        inst = proj[c][4]
        cls[key] += 1
        if inst:
            cls_inst[key] += 1
        if len(pos_examples[key]) < 4:
            pos_examples[key].append(disp(proj[c][0]))
        if key[1] in ("declId", "instance_kw", "where"):
            if src is None:
                src = open(f"{R}/text/src/{M}.lean").read()
            vtxt = src[d["regions"]["value"][0]:d["e"]] if "value" in d["regions"] else None
            authored.append({"c": c, "row": status[c][0], "name": disp(proj[c][0]), "module": M,
                             "cmd_kind": key[0], "pos": key[1], "is_instance": inst,
                             "kernel_kind": proj[c][1], "prop": proj[c][6],
                             "line": src.count("\n", 0, d["s"]) + 1,
                             "cmd_text": src[d["s"]:d["e"]],
                             "value_text": vtxt,
                             "binder_s": b["s"] if b else None})

out = {
    "n_not_written": sum(len(v) for v in nw_by_mod.values()),
    "check_records_by_binding_command_kind": {"|".join(k): v for k, v in check_kinds.most_common()},
    "check_records_with_null_const": check_null,
    "not_written_by_cmdkind_and_binding_position": {f"{a} @ {b}": v for (a, b), v in cls.most_common()},
    "of_which_is_instance": {f"{a} @ {b}": v for (a, b), v in cls_inst.most_common()},
    "examples": {f"{a} @ {b}": v for (a, b), v in pos_examples.items()},
}
json.dump(out, open(f"{OUT}/v3_acc01.json", "w"), indent=1, ensure_ascii=False)
with open(f"{OUT}/v3_authored_candidates.jsonl", "w") as fh:
    for a in authored:
        fh.write(json.dumps(a, ensure_ascii=False) + "\n")
print(json.dumps(out, indent=1, ensure_ascii=False)[:9000])
