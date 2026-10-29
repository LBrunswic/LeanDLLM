"""s6 — measure refusal mechanisms over the WHOLE refused population, with base rates from ok rows.

Features per row (refused: all 1,463; ok: a seeded sample of 20,000, seed 20261003):
- wrapper:   the theorem command carries an `attribute [...] in` wrapper (its text, before the keyword)
- root:      the source declaration text contains `_root_.`
- anon:      the source declaration's signature has an anonymous binder `(_ :`
- adapt:     the proof region holds `#adaptation_note`
- ofnat:     the source declaration's statement uses `ofNat(` / `OfNat.ofNat`
- capture:   (heuristic) some head/head_abbrev span of the stmt render prints a name `t` such that
             `P.t` is ANOTHER existing constant for a proper prefix P of the theorem's own namespace
             (its full name minus the last component, private mangling removed). Inside that
             namespace Lean resolves `t` to `P.t` (the innermost namespace wins), while the render
             was read back at the root scope.
Also: aux_proof_not_standalone's unknown constant, by kind; no_render by render status.
Writes out/s6_refusal_mechanisms.json.
"""
import collections
import json
import random
import re
from pathlib import Path

REL = Path("/data/scmd/scratch/v5d/ml-review/release")
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/accounting/out")
ACC = ("exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux", "defeq_inst")
rng = random.Random(20261003)

# all constant names, by id, from names.jsonl + constants.jsonl
parent, part = [0], [None]
with open(REL / "names.jsonl", "rb") as fh:
    for line in fh:
        p, k, s = json.loads(line)
        parent.append(p)
        part.append(str(s))


def name_str(i):
    out = []
    while i:
        out.append(part[i])
        i = parent[i]
    return ".".join(reversed(out))


cname = []
with open(REL / "constants.jsonl", "rb") as fh:
    for line in fh:
        # the name id only; avoid parsing the whole record
        i = line.index(b'"name":') + 7
        j = line.index(b",", i)
        cname.append(name_str(int(line[i:j])))
del parent, part
names = set(cname)
print("constants", len(cname))

T = {}
with open(REL / "text" / "rows.jsonl", "rb") as fh:
    for line in fh:
        t = json.loads(line)
        if t["status"] in ("refused", "ok"):
            T[t["c"]] = t
refused = [c for c, t in T.items() if t["status"] == "refused"]
oks = [c for c, t in T.items() if t["status"] == "ok"]
sample_ok = set(rng.sample(sorted(oks), 20000))
want = set(refused) | sample_ok

# source declaration text and regions per wanted row; check err
info = collections.defaultdict(dict)
by_mod = collections.defaultdict(set)
for c in want:
    by_mod[T[c]["module"]].add(c)
for m, cs in by_mod.items():
    src = (REL / "text" / "src" / f"{m}.lean").read_bytes().decode("utf-8")
    with open(REL / "text" / "modules" / f"{m}.jsonl", "rb") as fh:
        for line in fh:
            if b'"t":"decl"' in line:
                o = json.loads(line)
                if o["t"] != "decl" or o["kind"] not in ("Lean.Parser.Command.theorem", "lemma"):
                    continue
                hit = [c for c in o["consts"] if c in cs]
                for c in hit:
                    reg = o["regions"]
                    text = src[o["s"]:o["e"]]
                    kw = reg.get("declId", [o["s"], o["s"]])[0]
                    head = src[o["s"]:kw]
                    sig = src[reg["declSig"][0]:reg["declSig"][1]] if "declSig" in reg else ""
                    val = src[reg["value"][0]:o["e"]] if "value" in reg else ""
                    info[c].update(wrapper=bool(re.search(r"(?m)^\s*attribute\s*\[[^\]]*\][^\n]*\bin\b", head)),
                                   root="_root_." in text, anon=bool(re.search(r"\(_\s*:", sig)),
                                   adapt="#adaptation_note" in val,
                                   ofnat=bool(re.search(r"ofNat\(|OfNat\.ofNat", sig)))
            elif b'"t":"check"' in line:
                o = json.loads(line)
                if o["t"] == "check" and o["const"] in cs:
                    info[o["const"]]["err"] = o["err"]

# stmt renders: capture heuristic
def ns_prefixes(full):
    n = full
    if n.startswith("_private."):
        n = re.sub(r"^_private\.(?:[^.]+\.)*?0\.", "", n)
    parts = n.split(".")[:-1]
    return [".".join(parts[:k]) for k in range(len(parts), 0, -1)]


cap_examples = []
with open(REL / "text" / "renders.jsonl", "rb") as fh:
    for line in fh:
        i = line.index(b",", 5)
        c = int(line[5:i])
        if c not in want:
            continue
        o = json.loads(line)
        if o["form"] != "stmt":
            continue
        info[c]["render_status"] = o["status"]
        text = o["text"] or ""
        hits = []
        for s, e, kind, cid, _ in o["spans"] or []:
            if kind not in ("head", "head_abbrev") or cid is None:
                continue
            t = text[s:e]
            for P in ns_prefixes(cname[c]):
                cand = P + "." + t
                if cand in names and cand != cname[cid]:
                    hits.append((t, cname[cid], cand))
                    break
        info[c]["capture"] = bool(hits)
        if hits and T[c]["status"] == "refused" and len(cap_examples) < 60:
            cap_examples.append((cname[c], T[c]["check"], T[c]["raw"], hits[:3]))


def cls(c):
    t = T[c]
    if t["status"] == "ok":
        return "ok(sample)"
    if t["check"] == "elab_error":
        return "elab_error_raw_ok" if t["raw"] in ACC else "elab_error_raw_fails"
    return t["check"]


FEATS = ("wrapper", "root", "anon", "adapt", "ofnat", "capture")
table = collections.defaultdict(collections.Counter)
for c in want:
    k = cls(c)
    table[k]["n"] += 1
    for f in FEATS:
        if info[c].get(f):
            table[k][f] += 1

# elab_error_raw_fails: attribution, first match (measured features only)
attr = collections.Counter()
for c in refused:
    if cls(c) != "elab_error_raw_fails":
        continue
    i = info[c]
    err = i.get("err") or ""
    if "Adaptation notes must be followed" in err:
        k = "comment blanking of #adaptation_note"
    elif i.get("wrapper"):
        k = "attribute [...] in wrapper not replayed"
    elif i.get("capture"):
        k = "namespace capture of a root-scope render name (heuristic)"
    elif "self_recursive" in (T[c]["tags"] or []):
        k = "self_recursive (section variable in recursive call)"
    elif "uses_local_notation" in (T[c]["tags"] or []):
        k = "uses_local_notation tag"
    elif i.get("anon"):
        k = "anonymous (_ : P) binder in source signature"
    else:
        k = "other / unattributed"
    attr[k] += 1

aux = collections.Counter()
for c in refused:
    if T[c]["check"] != "aux_proof_not_standalone":
        continue
    m = re.search(r"unknown constant '([^']*)'", info[c].get("err") or "")
    u = m.group(1) if m else ""
    k = ("own _simp_N" if re.search(r"\._simp_\d+$", u) else "own _auto_N" if re.search(r"\._auto_\d+$", u)
         else "other:" + u[-40:])
    aux[k] += 1
nr = collections.Counter()
for c in refused:
    if T[c]["check"] == "no_render":
        nr[(info[c].get("render_status"), bool(info[c].get("ofnat")))] += 1

out = {"feature_table": {k: dict(v) for k, v in table.items()},
       "elab_error_raw_fails_attribution_first_match": dict(attr.most_common()),
       "aux_proof_unknown_constant": dict(aux.most_common()),
       "no_render_by_status_and_ofnat": [[k[0], k[1], v] for k, v in nr.most_common()],
       "capture_examples": cap_examples}
(OUT / "s6_refusal_mechanisms.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(json.dumps({k: v for k, v in out.items() if k != "capture_examples"}, indent=1))
for x in cap_examples[:25]:
    print(x)
