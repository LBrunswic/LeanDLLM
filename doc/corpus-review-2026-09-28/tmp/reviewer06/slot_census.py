"""Reviewer 06: corpus-wide census of SOURCE-rendered slot defects in corpus_v5c (read-only, no Lean).

For every premise name, take the build's type record (FIRST records.jsonl declaration carrying the name
and a pp_type — scmd/data/cli.py premise_universe semantics), re-render its slot rest exactly as the
build does (scmd.data.premise.premise_rest, style SOURCE), and flag:
  empty            rest is empty or whitespace
  ws_value_sep     the record's statement/proof split is not at `:=` (value_sep is whitespace only)
  leftover_kw      rest (after the name) still begins with a declaration keyword (`def`, `lemma`, …)
  has_assign       rest contains ` := ` (a definition body / proof / default arg; autoparams included)
  has_where        rest contains ` where `
  dangling         rest ends with `:`, `<|`, `deriving`, `,` or `|`
  comment          rest contains `/-` or `--`
  no_type          rest has binders but no top-level ` : ` (typeless def/abbrev)
Then stream the deps file and count slot OCCURRENCES over the shard's emitted rows (joined by prov
ordinal -> (module, full_name)). Bank-typed premises are counted separately.

    cd ~/LeanDLLM/.claude/worktrees/v5c && PYTHONPATH=$PWD PYTHONNOUSERSITE=1 OMP_NUM_THREADS=4 nice -n 10 \
      ~/miniconda3/envs/scmd/bin/python /data/scmd/scratch/v5c-review/tmp/reviewer06/slot_census.py
"""
import json, re, sys, time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from scmd.data.shard import ShardReader
from scmd.data.premise import premise_rest, SOURCE

SHARD = "/data/scmd/shards/corpus_v5c"
RECORDS = "/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl"
DEPS = "/data/scmd/data/v5c/deps_ilean_v5c.jsonl"
BANK = "/data/scmd/data/v5c/bank_merged_v5c.jsonl"
OUT = Path("/data/scmd/scratch/v5c-review/tmp/reviewer06/slot_census2.json")
KW = re.compile(r"^(theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom|noncomputable|"
                r"protected|private|irreducible_def|nonrec|partial|unsafe|scoped|local)\b")


def top_assign(t):
    """A `:=` at bracket depth 0 (a body or proof), as opposed to an autoparam inside a binder."""
    depth = 0
    for k, ch in enumerate(t):
        if ch in "([{⦃⟨": depth += 1
        elif ch in ")]}⦄⟩": depth -= 1
        elif ch == ":" and t[k:k+2] == ":=" and depth <= 0:
            return True
    return False

t0 = time.time()
reader = ShardReader(SHARD, check_geometry=False)
ords = reader.decl_ords()
want = {int(o): r for r, o in enumerate(ords)}
print("rows", len(want), flush=True)

row_key = {}          # row -> (module, full_name)
examples = {}
first = {}            # premise name -> frozenset of flags (for the first record with pp_type)
ordinal = 0
with open(RECORDS, "r", encoding="utf-8") as fh:
    for line in fh:
        for d in (json.loads(line).get("decls") or ()):
            r = want.get(ordinal)
            if r is not None:
                row_key[r] = (str(d.get("module") or ""), d["full_name"])
            ordinal += 1
            n = d.get("full_name")
            if n and n not in first and d.get("pp_type"):
                flags = set()
                vs = d.get("value_sep") or ""
                if ":=" not in vs and "=>" not in vs and "|" not in vs and "<|" not in vs:
                    flags.add("ws_value_sep")
                try:
                    rest = premise_rest(n, d["pp_type"], style=SOURCE, stmt_source=d.get("stmt_source") or "")
                except Exception:
                    rest = None
                    flags.add("render_error")
                if rest is not None:
                    s = rest.strip()
                    kw = (d.get("keyword") or "")
                    if not s:
                        flags.add("empty")
                    else:
                        if s[0] not in "({[⦃:":
                            flags.add("bad_start")
                        head = s.split(" where ", 1)[0] if " where " in f" {s} " else s
                        if top_assign(head):
                            flags.add("top_assign_before_where")
                        if re.search(r"\bwhere\b", s):
                            flags.add("where_" + ("classlike" if kw in ("class", "structure") else "deflike"))
                        if KW.match(s):
                            flags.add("leftover_kw")
                        if " := " in f" {s} " or s.startswith(":="):
                            flags.add("has_assign")
                        if re.search(r"\bwhere\b", s):
                            flags.add("has_where")
                        if re.search(r"(:|<\||\bderiving|,|\|)\s*$", s):
                            flags.add("dangling")
                        if "/-" in s or "--" in s:
                            flags.add("comment")
                        if not s.startswith(":") and " : " not in f" {s} " and not KW.match(s):
                            flags.add("no_type")
                first[n] = frozenset(flags)
                for fl in flags:
                    if len(examples.setdefault(fl, [])) < 6:
                        examples[fl].append((n, (rest or '')[:160]))
print("records pass done", round(time.time() - t0), "s; first:", len(first), "rows keyed:", len(row_key), flush=True)

keys = {v: r for r, v in row_key.items()}
occ, rows_with = Counter(), Counter()
n_occ = n_rows = n_bank = n_missing = 0
with open(DEPS, "r", encoding="utf-8") as fh:
    for line in fh:
        for d in (json.loads(line).get("decls") or ()):
            k = (str(d.get("module") or ""), d["full_name"])
            if k not in keys:
                continue
            n_rows += 1
            seen = set()
            for dep in d.get("deps") or ():
                n_occ += 1
                f = first.get(dep)
                if f is None:
                    n_bank += 1
                    continue
                for flag in f:
                    occ[flag] += 1
                    seen.add(flag)
            for flag in seen:
                rows_with[flag] += 1
res = {"rows_joined": n_rows, "slot_occurrences": n_occ, "bank_or_no_record_occurrences": n_bank,
       "occurrences_by_flag": dict(occ), "rows_with_flag": dict(rows_with),
       "seconds": round(time.time() - t0), "distinct_premises_by_flag": dict(Counter(f for v in first.values() for f in v)), "examples": examples}
OUT.write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
