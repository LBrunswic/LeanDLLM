"""V-renders RND-03: hunt for subject-losing defeq_inst statements OUTSIDE the lane's `↑⊤/⊥/∅/0/1` pattern.

For every defeq_inst stmt render, and a control of 3,000 seeded alpha served statements:
  H        hidden, unreachable type formers (see defeq_dag.py)
  heads    binder-type / conclusion heads with no span
  srcnamed H constants whose LAST name component the SOURCE declaration's signature spells as an
           identifier while the render text does not contain it: the author named a type the render
           dropped and nothing in the render reaches.
Packets for hand review are written to out/hunt_packets.md (source signature, render, kernel print).
"""
import json, pickle, random, re, sys, collections, gc
from array import array
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/verify/V-renders/scripts")
from dag import Dag  # noqa: E402

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-renders/out"
P = pickle.load(open(f"{OUT}/consts.pkl", "rb"))
FL = P["FL"]
B = {k: 1 << i for i, k in enumerate(FL)}
ROLE, KIND, FLAGS, DISP, NAME, TYPE, PARENT, MOD, MODS, PLAIN = (P["role"], P["kind"], P["flags"], P["disp"], P["name"],
                                                               P["type"], P["parent_name"], P["module"], P["modules"], P["plain"])
N = len(ROLE)
del P
R = pickle.load(open(f"{OUT}/rscan.pkl", "rb"))
defeq = [(c, lvl, text, spans) for (c, form, lvl, text, spans) in R["defeq"] if form == "stmt"]
served = R["served_info"]
alpha_rows = sorted(i for i, f in served.items() if f["status"] == "alpha")
random.seed(20261004)
ctrl_rows = random.sample(alpha_rows, 3000)
ctrl_spans = {i: served[i]["spans"] for i in ctrl_rows}
del R, served
gc.collect()
tc, trow = {}, {}
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        tc[t["row"]] = t["c"]
        if t["status"] == "ok":
            trow[t["c"]] = (t["row"], t["check"])
ctrl = []
for i in ctrl_rows:
    c = tc[i]
    ctrl.append((c, None, None, ctrl_spans[i]))
del tc
by_name = {NAME[c]: c for c in range(N)}
has_proj = set()
for c in range(N):
    if FLAGS[c] & B["is_projection"]:
        p = by_name.get(PARENT[c])
        if p is not None:
            has_proj.add(p)
off = array("q", [0])
flat = array("i")
with open(f"{REL}/constants.jsonl", encoding="utf-8") as fh:
    for line in fh:
        flat.extend(json.loads(line)["type_refs"])
        off.append(len(flat))
D = Dag()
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
        reach.update(flat[off[k]:off[k + 1]])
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
    return H, sorted({k for k in heads if k not in sp})


# the source signature of each candidate: the decl record carrying it, from its declId to the value
want = collections.defaultdict(set)
for c, *_ in defeq + ctrl:
    want[MODS[MOD[c]]].add(c)
sig_src = {}
COMMENT = re.compile(r"/-.*?-/|--[^\n]*", re.S)
for m, cs in want.items():
    try:
        src = open(f"{REL}/text/src/{m}.lean", encoding="utf-8").read()
    except FileNotFoundError:
        continue
    with open(f"{REL}/text/modules/{m}.jsonl", encoding="utf-8") as fh:
        for line in fh:
            if '"t":"decl"' not in line:
                continue
            o = json.loads(line)
            hit = [c for c in o["consts"] if c in cs]
            if not hit:
                continue
            rg = o["regions"]
            a = rg.get("declId", [o["s"]])[0]
            b = rg.get("value", [o["e"]])[0]
            seg = COMMENT.sub(" ", src[a:b])
            for c in hit:
                sig_src.setdefault(c, seg[:1500])
print("sources", len(sig_src), file=sys.stderr)
IDENT = re.compile(r"[A-Za-z_Ͱ-Ͽἀ-῿℀-⅏][\w'!?₀-ₜ.]*")


def src_named(k, srctxt, text):
    last = PLAIN[k].rsplit(".", 1)[-1]
    if not last or last in text:
        return False
    toks = set()
    for t in IDENT.findall(srctxt):
        toks.add(t)
        toks.update(t.split("."))
    return last in toks


res = {"defeq": collections.Counter(), "ctrl": collections.Counter()}
recs = []
for label, pop in (("defeq", defeq), ("ctrl", ctrl)):
    for c, lvl, text, spans in pop:
        if label == "ctrl":
            text = None
        H, om = analyse(c, spans)
        s = sig_src.get(c)
        res[label]["n"] += 1
        res[label]["has_source"] += s is not None
        res[label]["H"] += bool(H)
        res[label]["heads_omitted"] += bool(om)
        if label == "defeq":
            sn = [k for k in H if s is not None and src_named(k, s, text)]
            res[label]["srcnamed"] += bool(sn)
            recs.append({"c": c, "name": DISP[c], "level": lvl, "row": trow.get(c, (None, None))[0],
                         "check": trow.get(c, (None, None))[1], "text": text[:900], "src": (s or "")[:900],
                         "H": [(DISP[k], cat(k)) for k in H], "heads_omitted": [(DISP[k], cat(k)) for k in om],
                         "srcnamed": [(DISP[k], cat(k)) for k in sn]})
        else:
            res[label]["H_types"] = 0
# control srcnamed needs the control render texts: re-stream renders for the control constants only
ctrl_c = {c for c, *_ in ctrl}
ctext = {}
with open(f"{REL}/text/renders.jsonl", encoding="utf-8") as fh:
    for line in fh:
        if not line.startswith('{"c":'):
            continue
        j = line.find(',', 5)
        c = int(line[5:j])
        if c in ctrl_c and '"form":"stmt"' in line:
            r = json.loads(line)
            if r["form"] == "stmt":
                ctext[c] = r["text"]
for c, lvl, text, spans in ctrl:
    H, om = analyse(c, spans)
    s = sig_src.get(c)
    t = ctext.get(c, "")
    if any(s is not None and src_named(k, s, t) for k in H):
        res["ctrl"]["srcnamed"] += 1
json.dump({k: dict(v) for k, v in res.items()}, open(f"{OUT}/hunt_counts.json", "w"), indent=1)
with open(f"{OUT}/hunt_records.jsonl", "w") as fh:
    for x in recs:
        fh.write(json.dumps(x, ensure_ascii=False) + "\n")
print(json.dumps({k: dict(v) for k, v in res.items()}), file=sys.stderr)
