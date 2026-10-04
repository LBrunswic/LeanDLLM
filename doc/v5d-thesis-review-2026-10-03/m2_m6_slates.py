"""M2 + M6 (q3-thesis, 2026-10-03): how large an example's context must be, and which names a proof writes.

SAMPLE. A cluster sample: 1,000 modules drawn with seed 20261003 from the modules that have a served
(ok) row, and every served row in them. Proof references are read exactly as the v5d view reads them:
the vendored reader's `proof_records_of` (the proof's own coordinates) and the view's
`occurrence_kind` (scmd/data/view/source.py), with a light name table instead of the reader's
whole-database loaders (which hold every constant and render in memory). A row whose proof the reader
cannot align is counted, never guessed.

M2, per row (constant ids; the target itself excluded):
  W   the proof's write-set: constants its DENOTING spans name (term, field_notation, leading_dot,
      alias) — what the model must point at to write the proof, as the view's GOLD is built;
  R1  the statement's read-set: its kernel type's references (constants.jsonl type_refs), explicit and
      implicit;
  R1e R1 without instances and projections (what a print shows, roughly);
  R1p R1 restricted to what the statement's stored print spans (head, head_abbrev);
  CONE the closure of R1 over type_refs (the whole type cone).
  Reported: sizes of W and of W ∪ R1, W ∪ R1e, W ∪ R1p, W ∪ CONE, and shares over K = 32 and 64; the
  number of distinct index tokens an example shows if W ∪ R1 is presented as term views (the target's
  and each shown row's type references), which sizes a per-example index pool; rows with an empty W.
M6, per row: the proof's NON-DENOTING spans by kind (label, option, auxlocal, notation); named
  arguments `(x := …)` in the proof text (Lean records no constant for them); label vocabulary.
Caveat (FR-10): the classifier is the view's own; a defect in it is shared by these counts.
"""
import json, random, re, statistics, sys
from array import array
from collections import Counter, defaultdict
sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
from scmd.data.vendor import scmdb_reader as R
from scmd.data.view.source import occurrence_kind, case_label_spans, DENOTING

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/q3-thesis"
N_MODULES = 1000
NAMED_ARG = re.compile(r"\(\s*([A-Za-z_][\w'!?₀-₉]*)\s*:=")

parent, kinds, parts = array("q", [0]), [""], [""]
for line in open(f"{REL}/names.jsonl"):
    p, k, s = json.loads(line)[:3]
    parent.append(p); kinds.append(k); parts.append(str(s))
def name_parts(i):
    out = []
    while i:
        out.append((kinds[i], parts[i])); i = parent[i]
    return tuple(reversed(out))
_disp = {}
toff = array("q", [0]); tflat = array("q"); name_of = array("q"); role = []
for line in open(f"{REL}/constants.jsonl"):
    o = json.loads(line)
    tflat.extend(o["type_refs"]); toff.append(len(tflat))
    name_of.append(o["name"]); role.append(o.get("role") or o["kind"])
def type_refs(c):
    return tflat[toff[c]:toff[c + 1]]
def display(c):
    s = _disp.get(c)
    if s is None:
        s = _disp[c] = R.display_parts(R.user_parts(name_parts(name_of[c])))
    return s

trows = []
for line in open(f"{REL}/text/rows.jsonl"):
    t = json.loads(line)
    if t["status"] == "ok":
        trows.append(t)
mods = sorted({t["module"] for t in trows})
rng = random.Random(20261003)
chosen = set(rng.sample(mods, N_MODULES))
sample = sorted((t for t in trows if t["module"] in chosen), key=lambda t: (t["module"], t["row"]))
want = {t["c"] for t in sample}
print("modules", len(chosen), "rows", len(sample), flush=True)

stmt_spans = {}
for line in open(f"{REL}/text/renders.jsonl"):
    if '"form":"stmt"' not in line:
        continue
    r = json.loads(line)
    if r["c"] in want:
        stmt_spans[r["c"]] = {s[3] for s in r["spans"] if s[2] in ("head", "head_abbrev") and s[3] is not None}

db = R.Database(REL)
def proof_refs(t, recs):
    text = t["proof"]
    tactics = [(o["s"], o["e"], str(o.get("kind", ""))) for o in recs if o["t"] == "tactic"]
    alts = case_label_spans(text, tactics)
    out = []
    for o in recs:
        if o["t"] == "tactic" or o.get("const") is None:
            continue
        s, e = o["s"], o["e"]
        k = occurrence_kind(o, display(int(o["const"])), text[s:e], before=text[max(0, s - 2):s],
                            after=text[e:e + 4], case_label=any(a <= s and e <= b for a, b in alts))
        if k is not None:
            out.append((int(o["const"]), k, text[s:e]))
    return out

cone_memo = {}
def cone(rs):
    seen, st = set(rs), list(rs)
    while st:
        n = st.pop()
        for a in type_refs(n):
            if a not in seen:
                seen.add(a); st.append(a)
    return seen

stats = defaultdict(list)
nd_kinds = Counter(); label_words = Counter(); rows_with = Counter(); named_args = Counter()
unaligned = 0
INST = {"instance", "projection"}
for t in sample:
    try:
        recs = db.proof_records_of(t, ("occ", "tactic"))
    except Exception:
        unaligned += 1
        continue
    if recs is None:
        unaligned += 1
        continue
    c = t["c"]
    refs = proof_refs(t, recs)
    W = {x for x, k, _ in refs if k in DENOTING} - {c}
    R1 = set(type_refs(c)) - {c}
    R1e = {x for x in R1 if role[x] not in INST}
    R1p = R1 & stmt_spans.get(c, set())
    CONE = cone(R1) - {c}
    for key, s in (("W", W), ("R1", R1), ("W|R1", W | R1), ("W|R1e", W | R1e), ("W|R1p", W | R1p),
                   ("W|CONE", W | CONE)):
        stats[key].append(len(s))
    shown = W | R1
    idx = set(R1)
    for x in shown:
        idx.add(x); idx.update(type_refs(x))
    stats["indices_W|R1_term_views"].append(len(idx - {c}))
    ks = Counter(k for _, k, _ in refs if k not in DENOTING)
    for k, v in ks.items():
        nd_kinds[k] += v
        rows_with[k] += 1
    for x, k, txt in refs:
        if k == "label":
            label_words[txt.strip("|=> \n")] += 1
    na = NAMED_ARG.findall(t["proof"])
    stats["named_args"].append(len(na))
    if na:
        rows_with["named_arg"] += 1
        named_args.update(na)
n = len(stats["W"])

def q(xs, p):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(p * len(xs)))]
out = {"modules": len(chosen), "rows_sampled": len(sample), "rows_measured": n, "rows_unaligned": unaligned}
for key, xs in stats.items():
    out[key] = {"median": q(xs, .5), "p90": q(xs, .9), "p99": q(xs, .99), "max": max(xs),
                "mean": round(statistics.fmean(xs), 2),
                "share_over_32": round(sum(1 for x in xs if x > 32) / n, 4),
                "share_over_64": round(sum(1 for x in xs if x > 64) / n, 4)}
out["empty_W_share"] = round(sum(1 for x in stats["W"] if x == 0) / n, 4)
out["non_denoting_spans"] = dict(nd_kinds)
out["rows_with_kind"] = {k: round(v / n, 4) for k, v in rows_with.items()}
tot = sum(label_words.values())
acc, cover90 = 0, None
for i, (_, v) in enumerate(label_words.most_common(), 1):
    acc += v
    if cover90 is None and acc >= 0.9 * tot:
        cover90 = i
out["label_vocabulary"] = {"distinct": len(label_words), "occurrences": tot, "words_for_90pct": cover90,
                           "top": label_words.most_common(15)}
out["named_arg_vocabulary"] = {"distinct": len(named_args), "top": named_args.most_common(15)}
json.dump(out, open(f"{OUT}/m2_m6_slates.json", "w"), indent=1, ensure_ascii=False)
for k, v in out.items():
    print(f"{k}: {v}")
