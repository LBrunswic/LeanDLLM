"""s02_analyze: items 1 and 2 from the replay (out/replay_rows.jsonl, out/replay_slots.jsonl), the shard
(lane copy, sha-verified) and streamed release files. No Lean, no reader whole-table helpers.

1. The replay is checked against the build: first-match counts and every ViewStats field equal the
   build's, the emitted rows are the shard's rows in the shard's order, and each emitted example's
   arrays hash to the shard's (target, proof, premises, gold, spans).
2. Accounting: every refusal reason, 10 seeded examples each (seed 20261003), classified as the view's
   choice (geometry, dedup) or a database property/defect; and the ORDER-INDEPENDENT cross-tab: every
   condition evaluated on every ok row, so a database defect hidden behind an earlier geometry
   refusal (and the reverse) is counted.
3. gold_unrenderable: by constant, by why, by kernel-reference status; reconciled with the
   before-after lane's 3,313 (its matched OK population, out/pairs.tsv).
4. spelled_outside_reference: hits by recorded shape, and the `unrecorded` ones listed.
5. The slot text in this dev view: names written as text (no `⟨c⟩` token), the Lp cut, and what a
   one-token anonymous constant would change (lengths, truncation, within-row collapse).
6. The audit's pointer reconciliation rows (12 references written as text) and decode-kind
   disagreements, in full.
Writes out/analysis.json and out/examples.json.
"""
from __future__ import annotations

import array
import collections
import hashlib
import json
import random
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
from scmd.data.shard import ShardReader  # noqa: E402

T0 = time.time()
REL = Path("/data/scmd/scratch/v5d/ml-review/release")
LANE = Path("/data/scmd/scratch/v5d/ml-review/lanes/view")
OUT = LANE / "out"
BA = Path("/data/scmd/scratch/v5d/ml-review/lanes/before-after/out/pairs.tsv")
SEED = 20261003
LT, LY, KMAX, LPB = 128, 384, 64, 72


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


rows = [json.loads(l) for l in open(OUT / "replay_rows.jsonl", encoding="utf-8")]
summ = json.loads((OUT / "replay_summary.json").read_text())
log("replay rows", len(rows))
A: dict = {}

# ---- 1. the replay against the build -------------------------------------------------------------
first = collections.Counter(r["reason"] for r in rows)
bs = summ["build_stats"]
A["replay_check"] = {
    "first_match": dict(first.most_common()),
    "refusals_equal_build": {k: first.get(k, 0) for k in bs["refusals"]} == bs["refusals"]
    and sum(v for k, v in first.items() if k != "emitted") == sum(bs["refusals"].values()),
    "emitted_equal_build": first["emitted"] == bs["n_emitted"],
    "every_stats_field_equal": summ["stats_equal"],
}
sh = ShardReader(LANE / "shard")
ids = [int(c) for c in sh.const_ids().tolist()]
emit = [r for r in rows if r["reason"] == "emitted"]
A["replay_check"]["emitted_order_equal_shard"] = [r["c"] for r in emit] == ids


def shard_digest(i: int) -> str:
    ex = sh.example(i)
    h = hashlib.blake2b(digest_size=12)
    for part in (ex["target"], ex["proof"], *ex["premises"]):
        h.update(np.asarray(part, dtype=np.uint16).tobytes() + b"|")
    g = sh._slice("gold", i)
    h.update(np.asarray(g, dtype=np.uint16).tobytes() + b"|")
    h.update(np.asarray(sh._slice("spans", i), dtype=np.uint16).tobytes())
    return h.hexdigest()


bad = [i for i, r in enumerate(emit) if shard_digest(i) != r["digest"]]
A["replay_check"]["emitted_digest_mismatches"] = len(bad)
A["replay_check"]["emitted_digest_mismatch_examples"] = bad[:10]
log("replay check", json.dumps(A["replay_check"])[:800])

# ---- names, for examples (streamed; only what is needed) -----------------------------------------
need = set()
rng = random.Random(SEED)
by_reason = collections.defaultdict(list)
for r in rows:
    by_reason[r["reason"]].append(r)
picks = {k: sorted(rng.sample(v, min(10, len(v))), key=lambda r: r["row"]) for k, v in sorted(by_reason.items()) if k != "emitted"}
for v in picks.values():
    for r in v:
        need.add(r["c"])
        if r.get("dup_of") is not None and r["reason"] == "duplicate":
            need.add(rows[r["dup_of"]]["c"])
n_parent = array.array("i", [0]); n_kind = bytearray(b"s"); n_part: list = [""]
for line in open(REL / "names.jsonl", encoding="utf-8"):
    p, k, x = json.loads(line)[:3]
    n_parent.append(p); n_kind.append(ord(k)); n_part.append(sys.intern(x) if isinstance(x, str) else x)
sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
from scmd.data.vendor import scmdb_reader as R  # noqa: E402


def parts_of(i):
    out = []
    while i:
        out.append((chr(n_kind[i]), n_part[i])); i = n_parent[i]
    return tuple(reversed(out))


cname = {}
cflags = {}
for line in open(REL / "constants.jsonl", encoding="utf-8"):
    c = json.loads(line)
    if c["id"] in need:
        cname[c["id"]] = R.display_parts(R.user_parts(parts_of(c["name"])))
trow = {}
stmt_level = {}
want_level = {}
for line in open(REL / "text" / "rows.jsonl", encoding="utf-8"):
    t = json.loads(line)
    if t["c"] in need:
        trow[t["c"]] = {k: t.get(k) for k in ("check", "raw", "tags", "stmt")}
    if t["status"] == "ok" and t.get("stmt"):
        want_level[(t["c"], t["stmt"])] = t["row"]
for line in open(REL / "rows.jsonl", encoding="utf-8"):
    k = json.loads(line)
    if k["const"] in need:
        cflags[k["const"]] = k.get("flags")
for line in open(REL / "text" / "renders.jsonl", encoding="utf-8"):
    r = json.loads(line)
    j = want_level.get((r["c"], r["form"]))
    if j is not None:
        stmt_level[j] = r["level"]
del want_level
log("names for examples", len(cname), "statement levels", len(stmt_level))


def brief(r):
    o = {"row": r["row"], "name": cname.get(r["c"]), "module": r["module"]}
    rs = r["reason"]
    if rs.startswith("status:"):
        t = trow.get(r["c"], {})
        o.update({"check": t.get("check"), "raw": t.get("raw"), "tags": t.get("tags"),
                  "instance_flag": (cflags.get(r["c"]) or {}).get("instance")})
    elif rs == "target_over_lt":
        o.update({"lt": r["lt"], "stmt_level": stmt_level.get(r["row"]), "stmt_chars": r["n_stmt_chars"]})
    elif rs == "proof_over_ly":
        o.update({"ly": r["ly"], "proof_chars": r["n_proof_chars"]})
    elif rs == "gold_over_k_max":
        o.update({"n_gold": r["n_gold"], "stmt_level": stmt_level.get(r["row"])})
    elif rs == "gold_unrenderable":
        o["unrenderable"] = [{k: u[k] for k in ("name", "why", "where", "in_kernel_refs", "ctx")} for u in r["unrenderable"]]
    elif rs == "spelled_outside_reference":
        o["spelled"] = [{k: h[k] for k in ("part", "token", "constant", "shape", "ctx")} for h in r["spelled"]]
    elif rs == "duplicate":
        d = rows[r["dup_of"]]
        o.update({"dup_of_row": r["dup_of"], "dup_of_name": cname.get(d["c"]), "dup_of_module": d["module"],
                  "dup_of_reason": d["reason"]})
    return o


EX = {k: [brief(r) for r in v] for k, v in picks.items()}
(OUT / "examples.json").write_text(json.dumps(EX, indent=1, ensure_ascii=False) + "\n")

# ---- 2. accounting and the order-independent cross-tab --------------------------------------------
A["accounting"] = {"n_rows": len(rows), "emitted": first["emitted"],
                   "refused": len(rows) - first["emitted"],
                   "identity_holds": len(rows) == sum(first.values())}
ok = [r for r in rows if r["status"] == "ok"]
cond_names = ("written_out", "spelled", "duplicate_any_earlier", "gold_over_k_max", "gold_unrenderable",
              "target_over_lt", "proof_over_ly", "unk", "encode_error")


def conds(r):
    s = set()
    if r.get("written_out"):
        s.add("written_out")
    if r.get("spelled"):
        s.add("spelled")
    if r.get("dup_of") is not None:
        s.add("duplicate_any_earlier")
    if r["n_gold"] > KMAX:
        s.add("gold_over_k_max")
    if r.get("unrenderable"):
        s.add("gold_unrenderable")
    if r.get("lt", 0) > LT:
        s.add("target_over_lt")
    if r.get("ly", 0) > LY:
        s.add("proof_over_ly")
    if r.get("unk"):
        s.add("unk")
    if r.get("encode_error"):
        s.add("encode_error")
    return s


C = {r["row"]: conds(r) for r in ok}
A["conditions_unconditional"] = {k: sum(1 for s in C.values() if k in s) for k in cond_names}
DB = {"spelled", "gold_unrenderable", "written_out"}
GEO = {"gold_over_k_max", "target_over_lt", "proof_over_ly"}
A["cross"] = {
    "ok_rows": len(ok),
    "any_database_condition": sum(1 for s in C.values() if s & DB),
    "any_geometry_condition": sum(1 for s in C.values() if s & GEO),
    "both": sum(1 for s in C.values() if s & DB and s & GEO),
    "database_only": sum(1 for s in C.values() if s & DB and not s & GEO),
    "geometry_only": sum(1 for s in C.values() if s & GEO and not s & DB),
    "clean_but_duplicate": sum(1 for s in C.values() if not s & (DB | GEO) and "duplicate_any_earlier" in s),
}
mask = collections.defaultdict(collections.Counter)
for r in ok:
    for k in C[r["row"]]:
        mask[r["reason"]][k] += 1
A["first_match_reason_vs_conditions"] = {k: dict(v) for k, v in mask.items()}
pair = collections.Counter()
for s in C.values():
    for a in sorted(s):
        for b in sorted(s):
            if a < b:
                pair[f"{a}&{b}"] += 1
A["condition_pairs"] = dict(pair.most_common())

# ---- 3. gold_unrenderable --------------------------------------------------------------------------
uc = collections.Counter(); uwhy = collections.Counter(); urow_why = collections.Counter(); ukern = collections.Counter()
uwhere = collections.Counter(); ucls = collections.Counter()
for r in ok:
    seen_why = set()
    for u in r.get("unrenderable", ()):
        uc[(u["name"], u["why"], u["role"], u["in_kernel_refs"])] += 1
        uwhy[u["why"]] += 1
        ukern[(u["why"].split(":")[0] if u["why"] != "no_render" else "no_render", u["in_kernel_refs"])] += 1
        uwhere[u["where"]] += 1
        nm = u["name"]
        cls = ("internal_aux" if any(x in nm for x in ("._proof_", ".match_", "._simp_", ".proof_", "._auxLemma", "._eq_", "._unary", "._sunfold"))
               else "inferInstance" if nm in ("inferInstance", "inferInstanceAs") else
               "text_only" if not u["in_kernel_refs"] else "other")
        ucls[cls] += 1
        seen_why.add(cls)
    for w in seen_why:
        urow_why[w] += 1
A["unrenderable"] = {
    "rows_unconditional": A["conditions_unconditional"]["gold_unrenderable"],
    "rows_first_match": first["gold_unrenderable"],
    "occurrences": sum(uwhy.values()), "distinct_constants": len({k[0] for k in uc}),
    "by_why": dict(uwhy.most_common()), "by_class_occurrences": dict(ucls.most_common()),
    "rows_by_class": dict(urow_why.most_common()),
    "by_where": dict(uwhere), "by_why_and_in_kernel_refs": {f"{a}|kernel={b}": v for (a, b), v in ukern.items()},
    "top_constants": [[n, w, rl, k, v] for (n, w, rl, k), v in uc.most_common(40)],
}
if BA.is_file():
    matched = set()
    for line in list(open(BA))[1:]:
        a, b = line.split("\t")[:2]
        matched.add(int(b))
    mk = [r for r in ok if r["row"] in matched]
    A["unrenderable"]["before_after_reconciliation"] = {
        "matched_ok_rows": len(mk),
        "matched_rows_unconditional": sum(1 for r in mk if r.get("unrenderable")),
        "matched_rows_first_match": sum(1 for r in mk if r["reason"] == "gold_unrenderable"),
        "unmatched_rows_unconditional": sum(1 for r in ok if r["row"] not in matched and r.get("unrenderable")),
        "matched_occurrences": sum(len(r.get("unrenderable", ())) for r in mk)}
log("unrenderable", json.dumps({k: v for k, v in A["unrenderable"].items() if k != "top_constants"})[:1500])

# ---- 4. spelled_outside_reference ------------------------------------------------------------------
hs = collections.Counter(); hrows = collections.Counter(); unrec = []
for r in ok:
    sh_ = set()
    for h in r.get("spelled", ()):
        s = h["shape"] or "unrecorded"
        hs[s] += 1
        sh_.add(s)
        if s == "unrecorded":
            unrec.append({"row": r["row"], "reason": r["reason"], "part": h["part"], "token": h["token"],
                          "constant": h["constant"], "ctx": h["ctx"]})
    for s in sh_:
        hrows[s] += 1
first_sp = [r for r in ok if r["reason"] == "spelled_outside_reference"]
A["spelled"] = {"rows_unconditional": A["conditions_unconditional"]["spelled"], "rows_first_match": len(first_sp),
                "hits_by_shape": dict(hs.most_common()), "rows_by_shape": dict(hrows.most_common()),
                "rows_with_any_unrecorded": sum(1 for r in ok if any(h["shape"] is None for h in r.get("spelled", ()))),
                "rows_only_recorded_shapes": sum(1 for r in ok if r.get("spelled") and all(h["shape"] for h in r["spelled"])),
                "unrecorded_tokens": dict(collections.Counter(u["token"] for u in unrec).most_common(40)),
                "unrecorded_constants": dict(collections.Counter(u["constant"] for u in unrec).most_common(40)),
                "unrecorded_part": dict(collections.Counter(u["part"] for u in unrec))}
random.Random(SEED).shuffle(unrec)
(OUT / "spelled_unrecorded_sample.json").write_text(json.dumps(unrec[:120], indent=1, ensure_ascii=False) + "\n")

# ---- geometry: lengths and the statement's render rung -----------------------------------------------
lt = np.array([r["lt"] for r in ok if "lt" in r]); ly = np.array([r["ly"] for r in ok if "ly" in r])
ng = np.array([r["n_gold"] for r in ok])
q = lambda a: {f"p{p}": int(np.percentile(a, p)) for p in (50, 90, 95, 99, 99.9)} | {"max": int(a.max())}  # noqa: E731
A["geometry"] = {"lt": q(lt), "ly": q(ly), "n_gold": q(ng),
                 "lt_over_128": int((lt > LT).sum()), "ly_over_384": int((ly > LY).sum()), "gold_over_64": int((ng > KMAX).sum()),
                 "lt_needed_for_99pct": int(np.percentile(lt, 99)), "lt_over_by_level": {}}
lv = collections.Counter(); lvo = collections.Counter()
for r in ok:
    L = stmt_level.get(r["row"])
    lv[L] += 1
    if r.get("lt", 0) > LT:
        lvo[L] += 1
A["geometry"]["lt_over_by_level"] = {str(k): [lvo[k], lv[k], round(lvo[k] / lv[k], 4)] for k in sorted(lv, key=str)}

# ---- 5. slots: names written as text, the Lp cut, a one-token anonymous constant ----------------------
slots = {}
for line in open(OUT / "replay_slots.jsonl", encoding="utf-8"):
    o = json.loads(line)
    slots[o["c"]] = o
go = sh._o["gold"]; gu = np.asarray(sh._a["gold"], dtype=np.int64)
occ = collections.Counter()
coll = {"dev": [], "anon": [], "full": [], "anon_full": []}
for i in range(len(ids)):
    g = gu[go[i]:go[i + 1]]
    gl = ((g[0::2] << 16) | g[1::2]).tolist()
    occ.update(gl)
    for key, field in (("dev", "h_dev"), ("anon", "h_anon"), ("full", "h_full"), ("anon_full", "h_anon_full")):
        cnt = collections.Counter(slots[c][field] for c in gl)
        coll[key].append(sum(n for n in cnt.values() if n > 1))
A["collapse"] = {k: {"mean": round(float(np.mean(v)), 6), "rows_with_any": int(sum(1 for x in v if x)),
                     "rows_with_any_frac": round(sum(1 for x in v if x) / len(v), 5)} for k, v in coll.items()}
used = [slots[c] for c in occ]
w = np.array([occ[s["c"]] for s in used], dtype=np.float64)
full = np.array([s["full"] for s in used]); anon = np.array([s["anon"] for s in used])
nden = np.array([s["n_den"] for s in used]); dch = np.array([s["den_chars"] for s in used]); ch = np.array([s["chars"] for s in used])
A["slots"] = {
    "distinct_gold_constants_in_view": len(used), "gold_slot_occurrences": int(w.sum()),
    "with_denoting_refs_frac_distinct": round(float((nden > 0).mean()), 4),
    "with_denoting_refs_frac_occurrence": round(float((w * (nden > 0)).sum() / w.sum()), 4),
    "denoting_refs_total_distinct": int(nden.sum()),
    "name_chars_share_of_slot_chars_distinct": round(float(dch.sum() / ch.sum()), 4),
    "truncated_dev_distinct": int((full > LPB).sum()), "truncated_dev_frac_distinct": round(float((full > LPB).mean()), 4),
    "truncated_dev_frac_occurrence": round(float((w * (full > LPB)).sum() / w.sum()), 4),
    "truncated_anon_distinct": int((anon > LPB).sum()), "truncated_anon_frac_distinct": round(float((anon > LPB).mean()), 4),
    "truncated_anon_frac_occurrence": round(float((w * (anon > LPB)).sum() / w.sum()), 4),
    "len_dev": {f"p{p}": int(np.percentile(full, p)) for p in (50, 90, 99)},
    "len_anon": {f"p{p}": int(np.percentile(anon, p)) for p in (50, 90, 99)},
    "tokens_saved_by_anon_occurrence_weighted_mean": round(float((w * (full - anon)).sum() / w.sum()), 3),
    "n_slot_truncated_build_stat_note": "the build's n_slot_truncated counts every constant whose rest was computed, including gold of rows refused after gold_unrenderable",
}
allc = list(slots.values())
A["slots"]["replay_slot_table"] = {"constants": len(allc), "renderable": sum(1 for s in allc if "full" in s),
                                   "truncated_dev": sum(1 for s in allc if s.get("full", 0) > LPB)}

# ---- 6. pointer reconciliation and decode-kind ------------------------------------------------------
pr = [dict(r["pointer_recon"][0], row=r["row"], c=r["c"]) if len(r["pointer_recon"]) == 1 else {"row": r["row"], "parts": r["pointer_recon"]}
      for r in emit if r.get("pointer_recon")]
A["pointer_recon"] = {"rows": len(pr), "lost_by_kind": dict(collections.Counter(l["kind"] for r in emit for x in r.get("pointer_recon", ()) for l in x["lost"])),
                      "detail": pr}
log("done")
(OUT / "analysis.json").write_text(json.dumps(A, indent=1, ensure_ascii=False) + "\n")
print(json.dumps({k: A[k] for k in ("replay_check", "accounting", "conditions_unconditional", "cross")}, indent=0)[:4000])
