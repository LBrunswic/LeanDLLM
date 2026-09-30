"""Pass F (labels lane): what does the TACTIC LANGUAGE reach without a BASE slot? (R7, per span kind)

`records.jsonl` stores, per tactic span, the elaborator's `used_constants`. Spans NEST (a `have …
:= by simp` parent carries its child's whole charge), so a span's OWN charge is taken here as its
constants minus every strictly-contained span's. Each constant charged outside the row's BASE is
attributed to the kind(s) that own it. Theorem-ness comes from the env-names tables' `t` flag.

Also re-checks `scmd/data/atlas.py:745-774`'s `n_thm_outside_base_manual`, which unions the raw
`used_constants` of every non-automation span — parents included.

    PYTHONNOUSERSITE=1 python pass_f.py N_ROWS [seed]

Analysis, not evidence. No Lean.
"""
import json
import re
import pickle
import random
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
sys.path.insert(0, str(Path(__file__).parent))
from scmd.data.atlas import AUTOMATION_KINDS  # noqa: E402
from scmd.data.shard import ShardReader  # noqa: E402

from fetch import fetch  # noqa: E402

TMP = Path("/data/scmd/scratch/v5c-review/tmp/labels")
NAMES = Path("/data/scmd/data/v5c/v5_names/env_names_v1.flt_p2m.tsv")
DEPS = Path("/data/scmd/data/v5c/deps_ilean_v5c.jsonl")


def main():
    n = int(sys.argv[1])
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 20260928
    t0 = time.time()
    flags, modof = {}, {}
    with NAMES.open(encoding="utf-8") as fh:
        for ln in fh:
            p = ln.rstrip("\n").split("\t")
            if len(p) == 3:
                flags[p[0]] = p[2]
                modof[p[0]] = p[1]
    z = np.load("/data/scmd/shards/corpus_v5c/atlas.npz")
    reader = ShardReader("/data/scmd/shards/corpus_v5c", check_geometry=False)
    ords = reader.decl_ords()
    cand = np.flatnonzero(z["charge_basis"] == 1)
    rng = random.Random(seed)
    rows = sorted(rng.sample(list(map(int, cand)), n))
    want = {int(ords[i]): i for i in rows}
    recs = fetch(set(want), keys=("full_name", "module", "spans", "proof_source"))
    idx = pickle.loads((TMP / "occ_deps_index.pkl").read_bytes())
    fd = open(DEPS, "rb")
    c = Counter()
    own_kind_thm = Counter()          # kind -> charged theorem-uses outside BASE (own charge)
    own_kind_rows = Counter()
    const_by_kind = defaultdict(Counter)
    ns_count = Counter()
    per_row_manual_raw, per_row_manual_own, per_row_auto_own = [], [], []
    for o, i in sorted(want.items()):
        d = recs[o]
        mod, name = d.get("module") or d["_line_module"], d["full_name"]
        fd.seek(idx["deps"][mod])
        deps = set(next(x["deps"] for x in json.loads(fd.readline())["decls"] if x["full_name"] == name))
        spans = d.get("spans") or []
        if not spans:
            continue
        c["rows"] += 1
        iv = [(int(s["char_start"]), int(s["char_end"]), str(s.get("kind", "")), set(s.get("used_constants") or ()))
              for s in spans]
        own = []
        for k, (a, b, kind, uc) in enumerate(iv):
            kids = set()
            for m, (a2, b2, _k2, uc2) in enumerate(iv):
                if m != k and a <= a2 and b2 <= b and (a2, b2) != (a, b):
                    kids |= uc2
            own.append((kind, uc - kids))
        # the atlas's rule: union of raw used_constants over non-automation spans
        manual_raw = set().union(*[uc for (_a, _b, kind, uc) in iv if kind not in AUTOMATION_KINDS]) if iv else set()
        manual_own = set().union(*[u for kind, u in own if kind not in AUTOMATION_KINDS]) if own else set()
        auto_own = set().union(*[u for kind, u in own if kind in AUTOMATION_KINDS]) if own else set()
        is_thm = lambda x: "t" in flags.get(x, "")
        per_row_manual_raw.append(len({x for x in manual_raw if is_thm(x)} - deps))
        per_row_manual_own.append(len({x for x in manual_own if is_thm(x)} - deps))
        per_row_auto_own.append(len({x for x in auto_own if is_thm(x)} - deps))
        seen_kind = set()
        allc = set().union(*[uc for (_a, _b, _k, uc) in iv])
        c["charged_total"] += len(allc)
        c["charged_thm"] += len({x for x in allc if is_thm(x)})
        c["charged_thm_outside_base"] += len({x for x in allc if is_thm(x)} - deps)
        c["charged_in_base"] += len(allc & deps)
        c["base_size"] += len(deps)
        c["base_uncharged"] += len(deps - allc)
        for kind, u in own:
            out = {x for x in u if is_thm(x)} - deps
            own_kind_thm[kind] += len(out)
            if out:
                seen_kind.add(kind)
            for x in out:
                const_by_kind[kind][x] += 1
                last = x.split(".")[-1]
                m0 = modof.get(x, "")
                if last.startswith("inst") or re.match(r"to[A-Z]", last) or ".inst" in x:
                    cat = "instance_like"
                elif x.startswith(("Mathlib.Tactic.", "Mathlib.Meta.", "Lean.", "Aesop.")) or m0.startswith(("Mathlib.Tactic", "Mathlib.Util", "Lean.", "Aesop")):
                    cat = "tactic_internal"
                elif m0.startswith(("Init", "Std", "Batteries")):
                    cat = "core_lemma"
                elif m0.startswith("Mathlib"):
                    cat = "mathlib_lemma"
                else:
                    cat = "flt_lemma"
                c["cat." + cat] += 1
                c[f"cat.{cat}.{'auto' if kind in AUTOMATION_KINDS else 'manual'}"] += 1
                m = modof.get(x, "")
                ns_count[m.split(".")[0] if m else "?"] += 1
        for kind in seen_kind:
            own_kind_rows[kind] += 1
    arr = lambda v: {"sum": int(np.sum(v)), "mean": round(float(np.mean(v)), 3), "rows_pos": int(np.sum(np.array(v) > 0))}
    out = {"n": n, "seed": seed, "counts": dict(c),
           "thm_outside_base_manual_ATLAS_RULE": arr(per_row_manual_raw),
           "thm_outside_base_manual_OWN_CHARGE": arr(per_row_manual_own),
           "thm_outside_base_automation_OWN_CHARGE": arr(per_row_auto_own),
           "own_kind_thm_outside_base": own_kind_thm.most_common(40),
           "own_kind_rows": own_kind_rows.most_common(40),
           "top_const_by_kind": {k: v.most_common(15) for k, v in const_by_kind.items() if sum(v.values()) > 50},
           "outside_base_thm_by_module_root": ns_count.most_common(15),
           "elapsed_s": round(time.time() - t0, 1)}
    (TMP / f"pass_f2_{n}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in out.items() if k != "top_const_by_kind"}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
