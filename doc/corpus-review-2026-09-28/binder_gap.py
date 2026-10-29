"""Does a SOURCE-rendered BASE slot state the premise's full signature? Section `variable`s are not
in `stmt_source`, so a slot can omit arguments the elaborated constant takes: `abbrev XA : Scheme.{u}`
is `XA (c) (A) : Scheme` once the section's `variable (c) (A)` is applied. Measured per distinct
premise and per slot occurrence over corpus_v5c: the explicit binder NAMES of the pp_type's leading
telescope that the slot text never binds. A heuristic parse, a lower bound (only named explicit
binders, auto-names `inst`/`✝` excluded).

    cd ~/LeanDLLM/.claude/worktrees/v5c && PYTHONPATH=$PWD PYTHONNOUSERSITE=1 \
        ~/miniconda3/envs/scmd/bin/python /data/scmd/scratch/v5c-review/binder_gap.py
"""
import json, re, sys
from collections import Counter
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path.cwd()))
from scmd.data.premise import premise_rest, SOURCE
from scmd.tok.corpus import load_deps_by_module

SHARD = Path("/data/scmd/shards/corpus_v5c")
RECORDS = Path("/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl")
DEPS = Path("/data/scmd/data/v5c/deps_ilean_v5c.jsonl")
OPEN, CLOSE = "({[⦃⟨", ")}]⦄⟩"
NAME = re.compile(r"[^\W\d][\w'₀-₉!?.]*")

def telescope(s, arrow_ok, untyped_ok=False):
    """Leading binder groups of `s`: list of (bracket, names). Stops at the first token that is not a
    binder group (the type), at a top-level `:` (source signature) or `,` (∀ body)."""
    s = s.strip()
    if s.startswith("∀"):
        s = s[1:].strip()
    out, i, n = [], 0, len(s)
    while i < n:
        while i < n and s[i] == " ":
            i += 1
        if i >= n or s[i] not in "({[⦃":
            break
        depth, j = 0, i
        while j < n:
            if s[j] in OPEN: depth += 1
            elif s[j] in CLOSE:
                depth -= 1
                if depth == 0: break
            j += 1
        inner = s[i + 1:j]
        head = inner.split(":", 1)[0] if ":" in inner else (inner if (untyped_ok and s[i] == "(") else "")
        out.append((s[i], NAME.findall(head)))
        i = j + 1
        rest = s[i:].lstrip()
        if arrow_ok and rest.startswith("→"):
            i = n - len(rest) + 1
    return out

atlas = json.load(open(SHARD / "atlas.json")); z = np.load(SHARD / "atlas.npz")
mods = atlas["tables"]["module"]
decls = (SHARD / "decls.txt").read_text(encoding="utf-8").split("\n")[:-1]
deps_by_key = load_deps_by_module(DEPS)
occ = Counter()
modcol = z["module"]  # NpzFile re-reads an array on EVERY access: hoist it
for i, name in enumerate(decls):
    occ.update(deps_by_key.get((mods[modcol[i]], name), ()))
del deps_by_key
first = {}
with RECORDS.open("r", encoding="utf-8") as fh:
    for line in fh:
        for d in (json.loads(line).get("decls") or ()):
            n = d.get("full_name")
            if n in occ and n not in first and d.get("pp_type"):
                first[n] = (d.get("keyword") or "?", d.get("stmt_source") or "", d["pp_type"])
res = Counter(); occ_res = Counter(); examples = []; kw_examples = []
for n, k in occ.items():
    if n not in first:
        res["bank"] += 1; occ_res["bank"] += k; continue
    kw, src, pp = first[n]
    rest = premise_rest(n, pp, style=SOURCE, stmt_source=src)
    pp_explicit = {x for b, names in telescope(pp, True) if b == "(" for x in names
                   if not x.startswith("inst") and "✝" not in x}
    shown = {x for _, names in telescope(rest, False, untyped_ok=True) for x in names}
    # binders the slot states AFTER its top-level colon (`: ∀ a b c : G, …`) are shown too
    depth, cut = 0, None
    for q, ch in enumerate(rest):
        if ch in OPEN: depth += 1
        elif ch in CLOSE: depth -= 1
        elif ch == ":" and depth == 0 and rest[q:q + 2] != ":=":
            cut = q; break
    if cut is not None:
        after = rest[cut + 1:].lstrip()
        if after.startswith("∀"):
            body = after[1:].split(",", 1)[0]
            shown |= set(NAME.findall(body.split(":", 1)[0] if ":" in body and "(" not in body else " ".join(
                grp.split(":", 1)[0] for grp in re.findall(r"[({\[⦃]([^)}\]⦄]*)", body)) or body))
    lead = rest.lstrip()
    if re.match(r"(@\[|lemma\b|theorem\b|def\b|instance\b|abbrev\b|structure\b|class\b|inductive\b|protected\b|private\b|noncomputable\b|nonrec\b|scoped\b|local\b|opaque\b)", lead):
        res["slot_keeps_keyword"] += 1; occ_res["slot_keeps_keyword"] += k
        if len(kw_examples) < 12: kw_examples.append({"premise": n, "slot": rest[:120]})
    missing = sorted(pp_explicit - shown)
    cls = "omits_explicit" if missing else "ok"
    res[cls] += 1; occ_res[cls] += k
    if missing and (res["omits_explicit"] % 997 == 1) and len(examples) < 40:
        examples.append({"premise": n, "keyword": kw, "slot": rest[:140], "pp": pp[:160], "missing": missing})
tot_d = res["ok"] + res["omits_explicit"] + res["bank"]; tot_o = occ_res["ok"] + occ_res["omits_explicit"] + occ_res["bank"]
out = {"distinct_premises": dict(res), "slot_occurrences": dict(occ_res),
       "omits_explicit_frac_distinct": round(res["omits_explicit"] / tot_d, 4),
       "omits_explicit_frac_occurrences": round(occ_res["omits_explicit"] / tot_o, 4),
       "slot_keeps_keyword_frac_occurrences": round(occ_res["slot_keeps_keyword"] / tot_o, 4),
       "keyword_examples": kw_examples, "examples": examples}
print(json.dumps(out, indent=1, ensure_ascii=False))
json.dump(out, open("/data/scmd/scratch/v5c-review/binder_gap.json", "w"), indent=1, ensure_ascii=False)
