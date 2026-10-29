"""s03_oracle: the gold oracle's outputs (brief item 3), joined with the replay's per-row refusal reasons
(out/replay_rows.jsonl), the shard (pointer tokens per checked row) and the database's own row-check
status (text/rows.jsonl `check`). No Lean.
Writes out/oracle.json."""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
from scmd.data.shard import ShardReader  # noqa: E402

LANE = Path("/data/scmd/scratch/v5d/ml-review/lanes/view")
VIEW = Path("/data/scmd/scratch/v5d/ml-review/view")
REL = Path("/data/scmd/scratch/v5d/ml-review/release")
OUT = LANE / "out"
FIX = Path("/home/maxbrain/LeanDLLM-v5d-view/tests/fixtures/v5d_oracle_sample.json")

rep = {}
for line in open(OUT / "replay_rows.jsonl", encoding="utf-8"):
    o = json.loads(line)
    rep[o["c"]] = o
pinned = json.loads((VIEW / "oracle-pinned.json").read_text())
dev = json.loads((VIEW / "oracle-dev1000.json").read_text())
fix = {(p["module"], p["full_name"]): p for p in json.loads(FIX.read_text())["pairs"]}
devpins = {(p["module"], p["full_name"]): p for p in json.loads((VIEW / "pins-dev1000.json").read_text())["pairs"]}
res: dict = {}

# ---- the pinned fixture: what is absent, and is it exactly the non-Mathlib pins ------------------------
pp = pinned["pairs"]
absent = [p for p in pp if p["status"] == "absent_from_database"]
res["pinned_absent"] = {"n": len(absent),
                        "by_role_and_top_module": dict(collections.Counter(f"{p['role']}:{p['module'].split('.')[0]}" for p in absent)),
                        "any_mathlib_absent": sum(1 for p in absent if p["module"].startswith("Mathlib.")),
                        "any_non_mathlib_present": sum(1 for p in pp if p["status"] != "absent_from_database"
                                                       and not p["module"].startswith("Mathlib."))}
res["pinned_by_role_status"] = dict(collections.Counter(f"{p['role']}:{p['status']}" for p in pp))
rs = [p for p in pp if p["status"].startswith("row_status:")]
res["pinned_row_status"] = [{"name": p["full_name"], "module": p["module"], "status": p["status"],
                             "fixture_keyword": fix[(p["module"], p["full_name"])].get("keyword")} for p in rs]

# ---- not_in_view: the view's own refusal reason for each ---------------------------------------------
def reasons(pairs):
    out = collections.Counter()
    ex = collections.defaultdict(list)
    for p in pairs:
        if p["status"] != "not_in_view":
            continue
        o = rep[p["const_id"]]
        out[o["reason"]] += 1
        ex[o["reason"]].append(p["full_name"])
    return {"by_reason": dict(out.most_common()), "examples": {k: v[:6] for k, v in ex.items()}}


res["pinned_not_in_view"] = reasons(pp)
res["dev_not_in_view"] = reasons(dev["pairs"])
# the dev sample is ok rows only: its refusal mix against the whole view's
okr = collections.Counter(o["reason"] for o in rep.values() if o["status"] == "ok")
res["view_reason_mix_over_ok_rows"] = {k: [v, round(v / sum(okr.values()), 5)] for k, v in okr.most_common()}

# ---- checked pairs: Lean status against the database's own row check ------------------------------------
checked = [("pinned", p) for p in pp if p["status"] == "checked"] + [("dev", p) for p in dev["pairs"] if p["status"] == "checked"]
want = {p["const_id"] for _, p in checked}
check = {}
for line in open(REL / "text" / "rows.jsonl", encoding="utf-8"):
    t = json.loads(line)
    if t["c"] in want:
        check[t["c"]] = t.get("check")
agree = collections.Counter()
diffs = []
for src, p in checked:
    a, b = p.get("lean"), check.get(p["const_id"])
    agree["same" if a == b else "different"] += 1
    if a != b:
        diffs.append({"src": src, "name": p["full_name"], "oracle": a, "database_row_check": b})
res["lean_status_vs_database_row_check"] = {"counts": dict(agree), "differences": diffs[:40],
                                            "difference_pairs": dict(collections.Counter(f"{d['database_row_check']}->{d['oracle']}" for d in diffs))}
overlap = {p["const_id"] for p in pp if p["status"] == "checked"} & {p["const_id"] for p in dev["pairs"] if p["status"] == "checked"}
res["checked_overlap_pinned_dev"] = len(overlap)

# ---- how much each condition was exercised: pointer tokens per checked row ------------------------------
r = ShardReader(LANE / "shard")
V = int(r.manifest.geometry.vocab_size)
pos = {int(c): i for i, c in enumerate(r.const_ids().tolist())}
npt = {"target": 0, "proof": 0}
zero = 0
gold_sizes = []
for _, p in checked:
    ex = r.example(pos[p["const_id"]])
    a = int((np.asarray(ex["target"]) >= V).sum())
    b = int((np.asarray(ex["proof"]) >= V).sum())
    npt["target"] += a
    npt["proof"] += b
    zero += (a + b) == 0
    gold_sizes.append(len(ex["gold"]))
res["pointer_checks"] = {"n_checked_rows": len(checked), "pointer_tokens": npt, "rows_with_no_pointer": zero,
                         "gold_mean": round(sum(gold_sizes) / len(gold_sizes), 3)}

# ---- the decode-kind disagreements the audit measured: in the whole view, and among checked rows -------
dk_rows = {}
for c, o in rep.items():
    for d in o.get("decode_kind", ()):
        if "db_kind" in d:
            dk_rows.setdefault(c, []).append(d)
kinds = collections.Counter((d["db_kind"], d["decoder_field"]) for v in dk_rows.values() for d in v)
prevch = collections.Counter(d["prev"][-2:-1] for v in dk_rows.values() for d in v if d["db_kind"] == "field_notation")
res["decode_kind"] = {"n_pointers": sum(len(v) for v in dk_rows.values()), "n_rows": len(dk_rows),
                      "by_db_kind_and_decoder_field": {f"{a}|decoder_field={b}": n for (a, b), n in kinds.items()},
                      "char_before_dot_when_db_says_field": dict(prevch.most_common()),
                      "rows_written_as_root_after_dot": sum(1 for v in dk_rows.values() if any(d["db_kind"] == "field_notation" and not d["decoder_field"] for d in v)),
                      "among_checked_rows": sorted(set(dk_rows) & want),
                      "count_mismatch_rows": sum(1 for o in rep.values() for d in o.get("decode_kind", ()) if "count_mismatch" in d),
                      "examples": [dict(d, row=rep[c]["row"]) for c, v in list(dk_rows.items())[:40] for d in v[:1]]}

# ---- pass by area ---------------------------------------------------------------------------------
area = lambda m: m.split(".")[1] if m.count(".") else "?"  # noqa: E731
by = collections.defaultdict(collections.Counter)
for src, p in checked:
    a = area(p["module"])
    by[a]["checked"] += 1
    by[a]["ok"] += bool(p.get("ok"))
res["by_area"] = {a: dict(v) for a, v in sorted(by.items(), key=lambda kv: -kv[1]["checked"])}
res["defeq_inst_details"] = [{"name": p["full_name"], "detail": p.get("detail", "")[:200]} for _, p in checked if p.get("lean") == "defeq_inst"][:10]
(OUT / "oracle.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
print(json.dumps({k: v for k, v in res.items() if k not in ("decode_kind", "by_area", "defeq_inst_details")}, ensure_ascii=False)[:6000])
print(json.dumps({k: v for k, v in res["decode_kind"].items() if k != "examples"}, ensure_ascii=False))
