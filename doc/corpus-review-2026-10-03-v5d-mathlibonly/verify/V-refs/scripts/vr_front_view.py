"""V-refs REFS-02: ok statements with an unspanned notation front (my Method B), against the lead's
NC-11 hits (nc11/hits.jsonl) and the dev view's emitted rows (view/shard/splits.json assignment_by_id,
keyed by the target const id)."""
import json, collections
B = "/data/scmd/scratch/v5d/ml-review"
OUT = f"{B}/verify/V-refs/out"
front_rows = collections.defaultdict(list)
front_occ_ok = collections.Counter()
for line in open(f"{OUT}/unspanned.jsonl", encoding="utf-8"):
    o = json.loads(line)
    if o["m"] == "B" and o["kind"] == "front" and o["cat"] == "stmt:ok":
        off = min(60, o["s"]); nxt = o["ctx"][off + o["e"] - o["s"]:][:1]
        front_rows[o["row"]].append((o["s"], o["tok"] + nxt, o["c"]))
        front_occ_ok[o["tok"] + nxt] += 1
hits = collections.defaultdict(list)
for line in open(f"{B}/nc11/hits.jsonl", encoding="utf-8"):
    h = json.loads(line)
    if h["status"] == "ok":
        hits[h["row"]].append(h)
emitted = set(int(k) for k in json.load(open(f"{B}/view/shard/splits.json"))["assignment_by_id"])
rows_c = {r: v[0][2] for r, v in front_rows.items()}
vis = {r for r in front_rows if hits.get(r)}
vis_at_front = {r for r in front_rows if any(h["part"] == "target" and any(h["start"] == s for s, _, _ in front_rows[r]) for h in hits.get(r, ()))}
invis = set(front_rows) - vis
em_invis = {r for r in invis if rows_c[r] in emitted}
em_vis = {r for r in vis if rows_c[r] in emitted}
# rows refused by spelled_outside_reference in the view = ok rows with any NC-11 hit (all 595 non-emitted?)
hit_rows = set(hits)
hit_rows_emitted = {r for r in hit_rows if any(True for _ in [0]) and False}
out = {"ok_rows_with_front": len(front_rows), "front_occ_ok": front_occ_ok.most_common(),
       "rows_with_any_nc11_hit": len(vis), "rows_with_nc11_hit_at_a_front": len(vis_at_front),
       "rows_without_nc11_hit": len(invis), "of_which_emitted_in_dev_view": len(em_invis),
       "visible_rows_emitted_in_dev_view": len(em_vis),
       "nc11_ok_hit_rows": len(hit_rows),
       "examples_invisible_emitted": sorted(em_invis)[:15]}
json.dump(out, open(f"{OUT}/front_view.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(out, ensure_ascii=False))
