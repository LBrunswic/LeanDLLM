"""Reviewer 06: how many corpus_v5c TARGETS omit binders the declaration really has (section
`variable`s, `variable … in` prefixes)? Read-only, no Lean.

For each emitted row's own record: names bound in the leading ∀-telescope of pp_type (the elaborator's
type) versus names bound in the source statement's binder groups (what `target_text` renders).
  missing_named   a pp_type binder name (not an anonymous `inst…`, not `x✝`) absent from the source binders
  missing_inst    pp_type has more instance binders than the source statement writes
Validated by hand on the reviewer-06 rows (11308 ℓ; 13300 F; 264481 F w hw; 266033/538845 none).

    cd ~/LeanDLLM/.claude/worktrees/v5c && PYTHONPATH=$PWD PYTHONNOUSERSITE=1 nice -n 10 \
      ~/miniconda3/envs/scmd/bin/python /data/scmd/scratch/v5c-review/tmp/reviewer06/secvar_census.py
"""
import json, re, sys, time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from scmd.data.shard import ShardReader
from scmd.lean.verify import strip_attributes

SHARD = "/data/scmd/shards/corpus_v5c"
RECORDS = "/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl"
OUT = Path("/data/scmd/scratch/v5c-review/tmp/reviewer06/secvar_census.json")
OPEN, CLOSE = "([{⦃", ")]}⦄"


def telescope(s, stop_at):
    """Binder groups at the head of `s` (bracketed, depth 0), until `stop_at` appears at depth 0."""
    groups, depth, start, k = [], 0, None, 0
    while k < len(s):
        ch = s[k]
        if depth == 0 and s.startswith(stop_at, k):
            break
        if ch in OPEN:
            if depth == 0:
                start = k
            depth += 1
        elif ch in CLOSE:
            depth -= 1
            if depth == 0 and start is not None:
                groups.append(s[start:k + 1])
                start = None
        elif depth == 0 and not ch.isspace() and ch not in "∀":
            # a non-binder token at depth 0 ends the telescope (for pp_type: the body; for source: name/keyword)
            if stop_at == ",":
                break
        k += 1
    return groups


def names_of(groups):
    named, n_inst = set(), 0
    for g in groups:
        inner = g[1:-1]
        if g[0] == "[":
            n_inst += 1
            if ":" in inner:
                nm = inner.split(":", 1)[0].strip()
                if nm and not nm.startswith("inst"):
                    named.add(nm)
            continue
        if ":" in inner:
            for nm in inner.split(":", 1)[0].split():
                named.add(nm)
        else:
            for nm in inner.split():
                named.add(nm)
    return named, n_inst


t0 = time.time()
reader = ShardReader(SHARD, check_geometry=False)
want = {int(o): r for r, o in enumerate(reader.decl_ords())}
res = Counter()
examples = {"missing_named": [], "missing_inst": []}
per_row = {}
ordinal = 0
with open(RECORDS, "r", encoding="utf-8") as fh:
    for line in fh:
        for d in (json.loads(line).get("decls") or ()):
            r = want.get(ordinal)
            ordinal += 1
            if r is None:
                continue
            pp = (d.get("pp_type") or "").strip()
            src = strip_attributes(d.get("stmt_source") or "")
            if not pp.startswith("∀"):
                pp_groups = []
            else:
                pp_groups = telescope(pp[1:].lstrip(), ",")
            pp_named, pp_inst = names_of(pp_groups)
            pp_named = {n for n in pp_named if "✝" not in n and not n.startswith("_")}
            # source binders: everything before the top-level ` : ` of the signature, after keyword + name
            head = src
            m = re.search(r"\s:\s|\s:$|^:\s", head)
            src_groups = []
            depth = 0
            for k, ch in enumerate(head):
                if ch in OPEN:
                    depth += 1
                elif ch in CLOSE:
                    depth -= 1
                elif ch == ":" and depth == 0 and (k + 1 >= len(head) or head[k + 1] != "="):
                    head = head[:k]
                    break
            src_groups, dep, st = [], 0, None
            for k, ch in enumerate(head):
                if ch in OPEN:
                    if dep == 0:
                        st = k
                    dep += 1
                elif ch in CLOSE:
                    dep -= 1
                    if dep == 0 and st is not None:
                        src_groups.append(head[st:k + 1]); st = None
            src_named, src_inst = names_of(src_groups)
            # names bound by a leading ∀/∃ in the TYPE part are not section variables
            typ = src[len(head) + 1:].lstrip() if len(head) < len(src) else ""
            while typ.startswith("∀") or typ.startswith("∃"):
                seg = typ[1:]
                dep = 0
                cut = len(seg)
                for k, ch in enumerate(seg):
                    if ch in OPEN: dep += 1
                    elif ch in CLOSE: dep -= 1
                    elif ch == "," and dep == 0:
                        cut = k; break
                src_named.update(re.findall(r"[^\s()\[\]{}⦃⦄:,]+", seg[:cut]))
                typ = seg[cut + 1:].lstrip()
            missing = sorted(pp_named - src_named)
            res["rows"] += 1
            if missing:
                res["rows_missing_named"] += 1
                if len(examples["missing_named"]) < 12:
                    examples["missing_named"].append((r, d["full_name"], missing[:6]))
            if pp_inst > src_inst:
                res["rows_missing_inst"] += 1
                if len(examples["missing_inst"]) < 8:
                    examples["missing_inst"].append((r, d["full_name"], pp_inst, src_inst))
            if missing or pp_inst > src_inst:
                res["rows_missing_any"] += 1
            if r in (11308, 13300, 49419, 64536, 119058, 149912, 264481, 266033, 272630, 290541, 311849,
                     322435, 511105, 538845, 607893, 659449, 666440, 669905, 670667, 675432, 693839):
                per_row[r] = {"missing_named": missing, "pp_inst": pp_inst, "src_inst": src_inst}
out = {"counts": dict(res), "frac_missing_named": round(res["rows_missing_named"] / res["rows"], 4),
       "frac_missing_inst": round(res["rows_missing_inst"] / res["rows"], 4),
       "frac_missing_any": round(res["rows_missing_any"] / res["rows"], 4),
       "reviewer06_rows": per_row, "examples": examples, "seconds": round(time.time() - t0)}
OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(json.dumps(out, indent=1, ensure_ascii=False))
