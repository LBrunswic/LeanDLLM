"""Within-row collisions: an ok row whose references include two DISTINCT constants with the same
render text (stmt before sig), so a view that shows each as a slot shows two identical slots.
Measured over all references except role `instance`, and over concept roles (class, inductive,
definition) only. Also: the share of concept-role citations that land on a text shared with
another constant anywhere in the database."""
import collections, hashlib, json, random, sys
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import ACCEPTED, OUT, REL, Names, constproj, jsonl, renders, text_rows, rss_mb
N = Names(); C = constproj(); rng = random.Random(20261003)
H = {}
for r in renders():
    if r["status"] in ACCEPTED and (r["c"] not in H or r["form"] == "stmt"):
        H[r["c"]] = hashlib.blake2b(r["text"].encode(), digest_size=10).digest()
gsize = collections.Counter(H.values())
n = 0; rows_any = 0; rows_concept = 0; ex = []
cites = collections.Counter(); cites_shared = collections.Counter()
for t, row in zip(text_rows(), jsonl(REL / "rows.jsonl")):
    if t["status"] != "ok":
        continue
    n += 1
    seen_any = collections.defaultdict(list); seen_con = collections.defaultdict(list)
    for x, role, side in row["references"]:
        h = H.get(x)
        if h is None:
            continue
        if role != "instance":
            seen_any[h].append(x)
        if role in ("class", "inductive", "definition"):
            seen_con[h].append(x)
            cites[role] += 1
            if gsize[h] > 1:
                cites_shared[role] += 1
    a = [v for v in seen_any.values() if len(v) > 1]
    b = [v for v in seen_con.values() if len(v) > 1]
    rows_any += bool(a); rows_concept += bool(b)
    if b and len(ex) < 25 and rng.random() < 0.01:
        ex.append((t["row"], N.user_joined(C["name"][t["c"]]), [[N.user_joined(C["name"][x]) for x in v] for v in b][:3]))
out = {"ok_rows": n, "rows_with_identical_slot_texts_noninstance": rows_any,
       "rows_with_identical_slot_texts_concept_roles": rows_concept,
       "concept_citations": dict(cites), "concept_citations_on_shared_text": dict(cites_shared),
       "examples": ex, "peak_rss_mb": rss_mb()}
json.dump(out, open(OUT / "row_collisions.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "examples"}, indent=1))
for e in ex[:12]: print(e)
