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
DEPS = "/data/scmd/data/v5c/deps_ilean_v5c.jsonl"
reader = ShardReader(SHARD, check_geometry=False)
want = {int(o): r for r, o in enumerate(reader.decl_ords())}
row_key = {}
flag = {}   # premise name -> (missing_named?, missing_inst?) for its FIRST record carrying pp_type
ordinal = 0
def analyse(d):
    pp = (d.get("pp_type") or "").strip()
    src = strip_attributes(d.get("stmt_source") or "")
    pp_groups = telescope(pp[1:].lstrip(), ",") if pp.startswith("∀") else []
    pp_named, pp_inst = names_of(pp_groups)
    pp_named = {n for n in pp_named if "✝" not in n and not n.startswith("_")}
    head = src; depth = 0
    for k, ch in enumerate(head):
        if ch in OPEN: depth += 1
        elif ch in CLOSE: depth -= 1
        elif ch == ":" and depth == 0 and (k + 1 >= len(head) or head[k + 1] != "="):
            head = head[:k]; break
    src_groups, dep, st = [], 0, None
    for k, ch in enumerate(head):
        if ch in OPEN:
            if dep == 0: st = k
            dep += 1
        elif ch in CLOSE:
            dep -= 1
            if dep == 0 and st is not None:
                src_groups.append(head[st:k + 1]); st = None
    src_named, src_inst = names_of(src_groups)
    typ = src[len(head) + 1:].lstrip() if len(head) < len(src) else ""
    while typ.startswith("∀") or typ.startswith("∃"):
        seg = typ[1:]; dep = 0; cut = len(seg)
        for k, ch in enumerate(seg):
            if ch in OPEN: dep += 1
            elif ch in CLOSE: dep -= 1
            elif ch == "," and dep == 0: cut = k; break
        src_named.update(re.findall(r"[^\s()\[\]{}⦃⦄:,]+", seg[:cut]))
        typ = seg[cut + 1:].lstrip()
    return bool(pp_named - src_named), pp_inst > src_inst
with open(RECORDS, "r", encoding="utf-8") as fh:
    for line in fh:
        for d in (json.loads(line).get("decls") or ()):
            r = want.get(ordinal)
            if r is not None:
                row_key[r] = (str(d.get("module") or ""), d["full_name"])
            ordinal += 1
            n = d.get("full_name")
            if n and n not in flag and d.get("pp_type"):
                flag[n] = analyse(d)
keys = set(row_key.values())
c = Counter()
with open(DEPS, "r", encoding="utf-8") as fh:
    for line in fh:
        for d in (json.loads(line).get("decls") or ()):
            if (str(d.get("module") or ""), d["full_name"]) not in keys:
                continue
            c["rows"] += 1
            anyn = anyi = False
            for dep in d.get("deps") or ():
                c["occ"] += 1
                f = flag.get(dep)
                if f is None:
                    c["occ_bank"] += 1; continue
                c["occ_record"] += 1
                if f[0]: c["occ_missing_named"] += 1; anyn = True
                if f[1]: c["occ_missing_inst"] += 1; anyi = True
            c["rows_slot_missing_named"] += anyn
            c["rows_slot_missing_inst"] += anyi
c["distinct_premises_record"] = len(flag)
c["distinct_missing_named"] = sum(1 for v in flag.values() if v[0])
print(json.dumps(dict(c), indent=1)); print("seconds", round(time.time() - t0))
Path("/data/scmd/scratch/v5c-review/tmp/reviewer06/secvar_slot_census.json").write_text(json.dumps(dict(c), indent=1))
