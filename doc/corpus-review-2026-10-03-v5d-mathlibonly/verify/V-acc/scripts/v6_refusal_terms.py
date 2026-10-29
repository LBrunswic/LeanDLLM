# V-acc v6: the "at least 605 of 1,463 refusals are builder-caused" sum, term by term, with my own
# detectors, as SETS (not first-match), and their pairwise overlaps. Reads out/v5_refused.jsonl and a
# name set from constants.jsonl (for the namespace-capture test). Writes samples for reading.
import collections, json, pickle, random, re

R = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-acc/out"
X = [json.loads(l) for l in open(f"{OUT}/v5_refused.jsonl")]
P = pickle.load(open(f"{OUT}/proj.pkl", "rb"))
proj = P["proj"]
NAMES = [json.loads(l) for l in open(f"{R}/names.jsonl")]
memo = {0: ""}


def disp(nid):
    if nid in memo:
        return memo[nid]
    p, k, part = NAMES[nid - 1][:3]
    s = (disp(p) + "." if p else "") + str(part)
    memo[nid] = s
    return s


allnames = {disp(v[0]) for v in proj.values()}
ACC = {"exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux", "defeq_inst"}


def sig_binders(d):
    """the declaration's signature text before its top-level colon"""
    rg = d["regions"]
    if "declSig" not in rg:
        return ""
    a, b = rg["declSig"]
    txt = d["text"][a - d["s"]:b - d["s"]]
    depth = 0
    for i, ch in enumerate(txt):
        if ch in "([{⦃⟨":
            depth += 1
        elif ch in ")]}⦄⟩":
            depth -= 1
        elif ch == ":" and depth == 0 and not txt[i + 1:i + 2] == "=":
            return txt[:i]
    return txt


def prefix_text(d):
    """the command text before the theorem keyword (wrappers such as `attribute [..] in`)"""
    rg = d["regions"]
    a = rg.get("declId", [d["e"]])[0]
    return d["text"][:a - d["s"]]


S = collections.defaultdict(set)
cap_detail = {}
for x in X:
    row, err = x["row"], x["check_rec"]["err"] or ""
    if x["check"] == "aux_proof_not_standalone":
        S["aux_proof_not_standalone"].add(row)
    if x["check"] == "elab_error" and x["raw"] in ACC:
        S["rename_broken(raw accepted)"].add(row)
    if x["check"] == "mismatch":
        S["mismatch"].add(row)
    sr = x["stmt_render"]
    if x["check"] == "no_render" and sr and sr["status"] == "mismatch" and "no structural difference found" in (sr["err"] or ""):
        S["ofNat_comparator(no_render, mismatch, no diff)"].add(row)
    if "Adaptation notes must be followed by" in err:
        S["adaptation_note"].add(row)
    # namespace capture: a printed head name t such that <prefix of the theorem's namespace>.t is ANOTHER constant
    ns = x["name"].split(".")[:-1]
    hits = []
    for t, full in x["heads"]:
        for i in range(len(ns), 0, -1):
            cand = ".".join(ns[:i]) + "." + t
            if cand != full and cand in allnames:
                hits.append((t, full, cand))
                break
    if hits and x["check"] in ("elab_error", "mismatch"):
        S["capture(heuristic: head t with <ns>.t another constant)"].add(row)
        cap_detail[row] = hits
        if any(h[2] in err or h[2].split(".")[-2] + "." + h[0] in err for h in hits):
            S["capture(+ error names the capturing constant)"].add(row)
    if x["decl"] and re.search(r"[\(\[⦃{]\s*_\s*:", sig_binders(x["decl"])) and x["check"] in ("elab_error",):
        S["anon_binder(heuristic: (_ : P) before the colon)"].add(row)
    if x["decl"] and re.search(r"\battribute\s*\[[^\]]*\]\s*[^\n]*\bin\b", prefix_text(x["decl"])):
        S["wrapper(attribute [..] in)"].add(row)
    if x["tags"] and "self_recursive" in x["tags"]:
        S["self_recursive tag"].add(row)

raw_fail = {x["row"] for x in X if x["check"] == "elab_error" and x["raw"] not in ACC}
keys = list(S)
res = {"sizes": {k: len(v) for k, v in S.items()},
       "elab_error_raw_fail": len(raw_fail),
       "within_raw_fail": {k: len(v & raw_fail) for k, v in S.items()},
       "pairwise_overlaps": {f"{a} & {b}": len(S[a] & S[b]) for i, a in enumerate(keys) for b in keys[i + 1:] if S[a] & S[b]}}
# the lane's seven terms, as sets: union size
seven = ["aux_proof_not_standalone", "rename_broken(raw accepted)", "mismatch",
         "ofNat_comparator(no_render, mismatch, no diff)", "adaptation_note",
         "capture(heuristic: head t with <ns>.t another constant)", "anon_binder(heuristic: (_ : P) before the colon)"]
U = set().union(*(S[k] for k in seven))
res["union_of_seven_terms(my detectors, as sets)"] = len(U)
res["sum_of_seven_terms(my detectors)"] = sum(len(S[k]) for k in seven)
# first-match in the lane's order inside raw-fail: adaptation, wrapper, capture, self_recursive, (tag), anon, other
order = ["adaptation_note", "wrapper(attribute [..] in)", "capture(heuristic: head t with <ns>.t another constant)",
         "self_recursive tag", "anon_binder(heuristic: (_ : P) before the colon)"]
fm = collections.Counter()
fm_rows = collections.defaultdict(list)
for x in X:
    if x["row"] not in raw_fail:
        continue
    for k in order:
        if x["row"] in S[k]:
            fm[k] += 1
            fm_rows[k].append(x["row"])
            break
    else:
        fm["other"] += 1
res["first_match_in_raw_fail(lane order, my detectors)"] = dict(fm)
# aux_proof_not_standalone: what is missing
miss = collections.Counter()
for x in X:
    if x["check"] == "aux_proof_not_standalone":
        # the name runs to the message's LAST quote: names may contain a prime (`naturality'._auto_1`)
        m = re.search(r"unknown constant '(.*)'$", x["check_rec"]["err"].strip(), re.S) or re.search(r"[Uu]nknown constant `(.*)`", x["check_rec"]["err"], re.S)
        nm = m.group(1) if m else x["check_rec"]["err"][:60]
        last = re.sub(r"\d+", "N", nm.split(".")[-1])
        miss[("private " if nm.startswith("_private") else "") + last] += 1
res["aux_missing_constant_kinds"] = dict(miss.most_common())
# no_render breakdown
nr = collections.Counter((x["stmt_render"] or {}).get("status") for x in X if x["check"] == "no_render")
res["no_render_stmt_status"] = dict(nr)
json.dump(res, open(f"{OUT}/v6_refusal_terms.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(res, indent=1, ensure_ascii=False))
# samples to read: 6 per heuristic class (first-match rows), seeded
rng = random.Random(20261004)
byrow = {x["row"]: x for x in X}
with open(f"{OUT}/v6_samples.txt", "w") as fh:
    for k in ["capture(heuristic: head t with <ns>.t another constant)", "anon_binder(heuristic: (_ : P) before the colon)",
              "adaptation_note", "rename_broken(raw accepted)", "mismatch", "ofNat_comparator(no_render, mismatch, no diff)",
              "aux_proof_not_standalone"]:
        pool = fm_rows[k] if k in fm_rows else sorted(S[k])
        pick = rng.sample(pool, min(6, len(pool)))
        fh.write(f"# {k}: {len(pool)} rows in pool, {len(pick)} read\n\n")
        for r in pick:
            x = byrow[r]
            fh.write(f"## row {r} `{x['name']}` — {x['module']}:{x['decl']['line']} check={x['check']} raw={x['raw']} tags={x['tags']}\n\n")
            if r in cap_detail:
                fh.write(f"capture hits: {cap_detail[r]}\n\n")
            sr = x["stmt_render"] or {}
            fh.write(f"stmt render [{sr.get('status')}, L{sr.get('level')}]: `{(sr.get('text') or '')[:600]}`\n\nrender err: {(sr.get('err') or '')[:400]}\n\n")
            fh.write(f"check err: {x['check_rec']['err'][:900]}\n\n```lean\n{x['decl']['text'][:1600]}\n```\n\n")
print("samples written")
