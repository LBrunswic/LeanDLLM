"""verify_slots — CLAIM 4: slot text that carries a body or proof, or stops mid-declaration.

Three reviewer definitions, each re-implemented from its stated rule (not by running their code), and
measured on TWO texts per premise: `rest` (the untruncated rendering — what the reviewers measured)
and `shown` (the shard's actual tokens decoded — what the model sees after the 248-token cut):
  A_R03   a `:=` at bracket depth 0, or a standalone `where` at depth 0, anywhere in the text
  B_R06   a `:=` at bracket depth 0 BEFORE the first standalone `where`
  C_R06   the text ends (right-stripped) with `:`, `<|`, `deriving`, `,` or `|`
A is also split by what the `where` belongs to (a class/structure's field list vs a def/instance body),
and a stricter body/proof reading D is added: a depth-0 `:=` or `where` followed by at least one
tactic/term token (`by`, `calc`, `fun`, `⟨`, a field `x :=`), which is what "carries a proof" means.
Depth counts (), [], {}, ⟨⟩, ⦃⦄ and skips string literals.
"""
import json, pickle, random, re, sys
from collections import Counter
from pathlib import Path
import numpy as np

OUT = Path("/data/scmd/scratch/v5c-review/tmp/verify_slots")
names = pickle.load(open(OUT / "names.pkl", "rb"))["names"]
idx = np.load(OUT / "idx.npz"); occ = idx["occ"]; name_id = idx["name_id"]; row_of_slot = idx["row_of_slot"]
ren = np.load(OUT / "render.npz"); srcs = ren["srcs"]; shard_len = ren["shard_len"]; full_len = ren["full_len"]
tx = pickle.load(open(OUT / "render_txt.pkl", "rb")); shard_txt, rest_txt = tx["shard_txt"], tx["rest_txt"]
rx = pickle.load(open(OUT / "records_extract.pkl", "rb")); prem = rx["prem"]; del rx
N = len(names); R = int(row_of_slot.max()) + 1
OPEN, CLOSE = "([{⟨⦃", ")]}⟩⦄"
WORDCH = re.compile(r"[\w'.!?]")


def scan(t):
    """(first depth-0 ':=' index or -1, first depth-0 standalone 'where' index or -1)."""
    depth, i, n = 0, 0, len(t)
    a = w = -1
    while i < n:
        c = t[i]
        if c == '"':
            j = i + 1
            while j < n and t[j] != '"':
                j += 2 if t[j] == "\\" else 1
            i = j + 1; continue
        if c in OPEN:
            depth += 1
        elif c in CLOSE:
            depth = max(0, depth - 1)
        elif depth == 0:
            if a < 0 and t.startswith(":=", i):
                a = i
            elif w < 0 and t.startswith("where", i) and (i == 0 or not WORDCH.match(t[i - 1])) \
                    and (i + 5 >= n or not WORDCH.match(t[i + 5])):
                w = i
        i += 1
    return a, w


DANGLE = re.compile(r"(:|<\||\bderiving|,|\|)\s*$")
PROOFY = re.compile(r"^\s*(by\b|calc\b|fun\b|⟨|\.\w|\(|[\w'.₀-₉]+(\s+[\w'.{}()]+)*\s*:=|_\s*:=|__\s*:=|[\w.]+\s)")

flags = {k: np.zeros(N, dtype=bool) for k in ("A_rest", "A_shown", "B_rest", "B_shown", "C_rest", "C_shown",
                                                "A_where_typedecl_shown", "A_where_other_shown", "A_assign_shown",
                                                "D_shown")}
for nid in range(N):
    for lab, t in (("rest", rest_txt[nid] or ""), ("shown", shard_txt[nid] or "")):
        a, w = scan(t)
        flags[f"A_{lab}"][nid] = a >= 0 or w >= 0
        flags[f"B_{lab}"][nid] = a >= 0 and (w < 0 or a < w)
        flags[f"C_{lab}"][nid] = bool(DANGLE.search(t.rstrip())) if t.strip() else False
        if lab == "shown":
            kw = (prem.get(names[nid]) or {}).get("keyword") if srcs[nid] == 0 else "bank"
            if w >= 0 and kw in ("structure", "class", "inductive"):
                flags["A_where_typedecl_shown"][nid] = True
            elif w >= 0:
                flags["A_where_other_shown"][nid] = True
            if a >= 0:
                flags["A_assign_shown"][nid] = True
            # D: something is actually written after the depth-0 `:=` / `where`
            cut = min(x for x in (a, w) if x >= 0) if (a >= 0 or w >= 0) else -1
            if cut >= 0:
                after = t[cut + (2 if cut == a else 5):]
                flags["D_shown"][nid] = bool(after.strip())


def tally(m):
    o = int(occ[m].sum())
    rows = int(len(np.unique(row_of_slot[m[name_id]])))
    return {"premises": int(m.sum()), "occ": o, "rows": rows, "rows_frac": round(rows / R, 4),
            "by_source": {"record": int(occ[m & (srcs == 0)].sum()), "bank": int(occ[m & (srcs == 1)].sum())}}


res = {k: tally(v) for k, v in flags.items()}
capped = (shard_len == 248) & (full_len > 248)
res["C_shown_and_capped"] = tally(flags["C_shown"] & capped)
res["C_rest_not_capped"] = tally(flags["C_rest"] & ~capped)
end_tok = Counter()
for nid in np.flatnonzero(flags["C_rest"]):
    m = DANGLE.search((rest_txt[nid] or "").rstrip()); end_tok[m.group(1)] += int(occ[nid])
res["C_rest_by_end_token"] = end_tok.most_common()
kwc = Counter()
for nid in np.flatnonzero(flags["B_shown"]):
    kwc[(prem.get(names[nid]) or {}).get("keyword") if srcs[nid] == 0 else "bank"] += int(occ[nid])
res["B_shown_by_keyword_occ"] = kwc.most_common()
print(json.dumps(res, indent=1))

rng = np.random.default_rng(20260928)
samples = {}
for k in ("A_shown", "B_shown", "C_rest", "A_where_typedecl_shown"):
    pool = np.flatnonzero(flags[k][name_id])
    pick = rng.choice(pool, size=20, replace=False)
    out = []
    for s in pick:
        nid = int(name_id[s]); rec = prem.get(names[nid]) or {}
        out.append({"premise": names[nid], "occ": int(occ[nid]), "keyword": rec.get("keyword"),
                    "file": rec.get("file"), "line": (rec.get("decl_start") or [0])[0],
                    "value_sep": rec.get("value_sep"), "shown": shard_txt[nid][:700],
                    "rest_tail": (rest_txt[nid] or "")[-160:], "capped": bool(capped[nid]),
                    "stmt_tail": (rec.get("stmt_source") or "")[-200:]})
    samples[k] = out
np.savez(OUT / "claim4_flags.npz", **flags)
json.dump({"res": res, "samples": samples}, open(OUT / "claim4.json", "w"), indent=1, ensure_ascii=False)
