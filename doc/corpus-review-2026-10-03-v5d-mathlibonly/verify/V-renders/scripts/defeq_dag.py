"""V-renders RND-03 / RND-06: kernel types (DAG) against render texts.

RND-06: every stmt `mismatch` refusal, with its err, and whether its kernel type carries mdata; mdata
controls over defeq_inst and a seeded sample of alpha renders.
RND-03: for every defeq_inst render (stmt + sig) and a seeded control of alpha renders:
  KC    = constants of the kernel type (DAG const nodes)
  SP    = constants with a span in the text (any kind)
  REACH = SP plus the type_refs of every SP constant (what elaborating the text can see)
  H     = KC - REACH restricted to TYPE FORMERS (class / structure / inductive, or a definition whose
          type ends in a Sort): a type the text never names and nothing it names mentions
  HEADS = the head constant of each top-level binder type and of the conclusion, not in SP
Writes out/defeq_dag.json and out/defeq_flagged.jsonl.
"""
import json, pickle, random, sys, collections
from array import array

sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/verify/V-renders/scripts")
from dag import Dag  # noqa: E402

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-renders/out"
P = pickle.load(open(f"{OUT}/consts.pkl", "rb"))
R = pickle.load(open(f"{OUT}/rscan.pkl", "rb"))
FL = P["FL"]
B = {k: 1 << i for i, k in enumerate(FL)}
ROLE, KIND, FLAGS, DISP, NAME, TYPE, PARENT = P["role"], P["kind"], P["flags"], P["disp"], P["name"], P["type"], P["parent_name"]
N = len(ROLE)
by_name = {NAME[c]: c for c in range(N)}
has_proj = set()
for c in range(N):
    if FLAGS[c] & B["is_projection"]:
        p = by_name.get(PARENT[c])
        if p is not None:
            has_proj.add(p)
del P

# type_refs as CSR
off = array("q", [0])
flat = array("i")
with open(f"{REL}/constants.jsonl", encoding="utf-8") as fh:
    for line in fh:
        c = json.loads(line)
        flat.extend(c["type_refs"])
        off.append(len(flat))
print("type_refs", len(flat), file=sys.stderr)


def trefs(c):
    return flat[off[c]:off[c + 1]]


D = Dag()
print("dag ready", file=sys.stderr)
_sort = {}


def type_former(k):
    if KIND[k] == "induct":
        return True
    if ROLE[k] == "definition":
        v = _sort.get(k)
        if v is None:
            v = _sort[k] = bool(D.ends_in_sort(TYPE[k]))
        return v
    return False


def cat(k):
    if KIND[k] == "induct":
        if FLAGS[k] & B["is_class"]:
            return "class"
        return "structure" if k in has_proj else "inductive"
    return ROLE[k]


def analyse(c, spans):
    ty = TYPE[c]
    kc = {by_name[n] for n in D.const_names(ty) if n in by_name}
    sp = {k for _, k in spans}
    reach = set(sp)
    for k in sp:
        reach.update(trefs(k))
    H = sorted(k for k in kc - reach if type_former(k))
    bs, body = D.telescope(ty)
    heads = []
    for (_, bi, bt) in bs:
        h = D.head_const(bt)
        if h is not None and h in by_name:
            heads.append(by_name[h])
    hc = D.head_const(body)
    if hc is not None and hc in by_name:
        heads.append(by_name[hc])
    om = sorted({k for k in heads if k not in sp})
    return H, om


# ---------------- RND-06
mism = []
for (c, form, lvl, st, err, ln, tries) in R["refused"]:
    if st == "mismatch":
        md = D.has_mdata(TYPE[c])
        mism.append({"c": c, "form": form, "name": DISP[c], "nodiff": "(no structural difference found)" in err,
                     "err": err[:200], "mdata": [m for _, m in md][:3], "n_mdata": len(md)})
defeq = R["defeq"]
md_defeq = collections.Counter()
md_defeq_examples = []
for (c, form, lvl, text, spans) in defeq:
    if form != "stmt":
        continue
    md = D.has_mdata(TYPE[c])
    md_defeq[bool(md)] += 1
    if md and len(md_defeq_examples) < 10:
        md_defeq_examples.append((c, DISP[c], [m for _, m in md][:2]))
random.seed(20261003)
alpha_stmt = sorted(c for (c, f), (l, s) in R["rstat"].items() if f == "stmt" and s == "alpha")
alpha_sig = sorted(c for (c, f), (l, s) in R["rstat"].items() if f == "sig" and s == "alpha")
ctrl_md = collections.Counter()
for c in random.sample(alpha_stmt, 2000):
    ctrl_md[bool(D.has_mdata(TYPE[c]))] += 1
print("rnd06 done", file=sys.stderr)

# ---------------- RND-03
served_rows = {}
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        if t["status"] == "ok":
            served_rows[(t["c"], t["stmt"])] = (t["row"], t["check"])
flag = collections.Counter()
flagged = []
for n_, (c, form, lvl, text, spans) in enumerate(defeq):
    H, om = analyse(c, spans)
    key = form
    flag[(key, "n")] += 1
    if H:
        flag[(key, "H")] += 1
    if om:
        flag[(key, "heads_omitted")] += 1
    if H or om:
        sr = served_rows.get((c, form))
        flagged.append({"c": c, "form": form, "level": lvl, "name": DISP[c], "text": text[:1500],
                        "H": [(DISP[k], cat(k)) for k in H], "heads_omitted": [(DISP[k], cat(k)) for k in om],
                        "served_row": sr[0] if sr else None, "row_check": sr[1] if sr else None})
    if n_ % 2000 == 0:
        print("defeq", n_, file=sys.stderr)
# controls: alpha renders whose spans we need -> rescan is too costly; use served alpha stmts (spans stored)
served = R["served_info"]
ctrl = collections.Counter()
rows_alpha = [(i, f) for i, f in served.items() if f["status"] == "alpha"]
random.seed(20261004)
ctrl_rows = random.sample(rows_alpha, 3000)
tc = {}
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        tc[t["row"]] = t["c"]
ctrl_examples = []
for i, f in ctrl_rows:
    c = tc[i]
    H, om = analyse(c, f["spans"])
    ctrl["n"] += 1
    ctrl["H"] += bool(H)
    ctrl["heads_omitted"] += bool(om)
    if (H or om) and len(ctrl_examples) < 40:
        ctrl_examples.append((i, DISP[c], [(DISP[k], cat(k)) for k in H], [(DISP[k], cat(k)) for k in om]))

out = {"rnd06": {"stmt_mismatch": [m for m in mism if m["form"] == "stmt"],
                 "sig_mismatch": [m for m in mism if m["form"] == "sig"],
                 "n_stmt_mismatch": sum(m["form"] == "stmt" for m in mism),
                 "n_stmt_nodiff": sum(m["form"] == "stmt" and m["nodiff"] for m in mism),
                 "n_stmt_nodiff_with_mdata": sum(m["form"] == "stmt" and m["nodiff"] and m["n_mdata"] > 0 for m in mism),
                 "n_stmt_diff_with_mdata": sum(m["form"] == "stmt" and not m["nodiff"] and m["n_mdata"] > 0 for m in mism),
                 "defeq_inst_stmt_with_mdata": dict(md_defeq), "defeq_md_examples": md_defeq_examples,
                 "alpha_stmt_sample2000_with_mdata": dict(ctrl_md)},
       "rnd03": {"flag_counts": {"|".join(k): v for k, v in flag.items()},
                 "control_alpha_served_3000": dict(ctrl), "control_examples": ctrl_examples}}
json.dump(out, open(f"{OUT}/defeq_dag.json", "w"), indent=1, ensure_ascii=False)
with open(f"{OUT}/defeq_flagged.jsonl", "w") as fh:
    for x in flagged:
        fh.write(json.dumps(x, ensure_ascii=False) + "\n")
print(json.dumps({k: v for k, v in out["rnd06"].items() if k.startswith("n_") or "with" in k}, default=str),
      file=sys.stderr)
print(json.dumps(out["rnd03"]["flag_counts"]), json.dumps(out["rnd03"]["control_alpha_served_3000"]), file=sys.stderr)
