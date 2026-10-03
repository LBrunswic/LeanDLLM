# V-acc v6b: aux_proof_not_standalone (107) by the constant the kernel reports missing.
import json, re, collections
X = [json.loads(l) for l in open("/data/scmd/scratch/v5d/ml-review/verify/V-acc/out/v5_refused.jsonl")]
c = collections.Counter(); bad = []
for x in X:
    if x["check"] != "aux_proof_not_standalone": continue
    e = x["check_rec"]["err"].strip()
    m = re.search(r"unknown constant '(.*)'$", e, re.S) or re.search(r"[Uu]nknown constant `(.*)`", e, re.S)
    if not m: bad.append(e[:200]); continue
    nm = m.group(1)
    c[("private " if nm.startswith("_private") else "") + re.sub(r"\d+", "N", nm.split(".")[-1])] += 1
print("aux_proof_not_standalone missing-constant kinds:", dict(c.most_common()), "unparsed:", len(bad))
