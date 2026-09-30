"""T5 — what `_from_source` (scmd/data/premise.py:138-159) ships, on SLOTS as well as targets.

    cd ~/LeanDLLM/.claude/worktrees/v5c && PYTHONPATH=$PWD PYTHONNOUSERSITE=1 OMP_NUM_THREADS=4 \
      nice -n 10 ~/miniconda3/envs/scmd/bin/python /data/scmd/scratch/v5c-review/tmp/tokenization/t5_render_fidelity.py

GAP-M2-032 (statement carries proof text) and GAP-M2-033 (keyword + written name kept) are measured
on TARGETS only (/data/scmd/data/v5c/analysis/target_defects.py). The same renderer writes every
SOURCE slot (`premise_rest(style=SOURCE)`), so this applies the ledger's OWN two rules, verbatim, to
every distinct premise a corpus_v5c row cites, weighted by citation, plus three more:
  comment_lead : the stripped statement opens with a `--`/`/-` comment. `strip_attributes` removes only
                 `/--` and `@[…]`, the flatten joins the comment to the declaration, and the
                 name-dropping step then deletes the `--` token itself — so the comment ships as
                 unmarked prose, followed by the keyword and the written name.
  own_name     : the premise's own short name occurs as a whole word in its slot text (the slot names
                 are randomised per example, S8b; this is the name coming back through the text).
  assign_top   : a depth-0 `:=` in the slot text — a body or a proof, not a binder default.
Rows affected are counted over emitted rows. Analysis, not evidence.
"""
import collections, json, re, sys, time
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path.cwd()))
sys.path.insert(0, "/data/scmd/scratch/v5c-review/tmp/tokenization")
from common import SHARD, RECORDS, DEPS, BANK, OUT, ROLE
from scmd.data.shard import ShardReader
from scmd.data.build import target_text
from scmd.data.premise import premise_rest, HYP, SOURCE
from scmd.lean.verify import strip_attributes
from scmd.lean.hypo import load_bank
from scmd.tok.corpus import load_deps_by_module

T0 = time.time()
def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, file=sys.stderr, flush=True)

LEAK = re.compile(r":=\s*by\s*\n")            # GAP-M2-032's rule, on stmt_source
KW = re.compile(r"^\s*(?:(?:private|protected|scoped|local|nonrec|noncomputable|partial|unsafe)\s+)*"
                r"(?:theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom)\b")
_PRIV = re.compile(r"^_private\.(?:.*?\.)?0\.(.+)$")

def short(nm):
    m = _PRIV.match(nm)
    return (m.group(1) if m else nm).split(".")[-1]

def idchar(c):
    return c.isalnum() or c in "_'!?"

def has_word(text, w):
    if not w:
        return False
    at = text.find(w)
    while at >= 0:
        b, e = at - 1, at + len(w)
        if (b < 0 or not idchar(text[b])) and (e >= len(text) or not idchar(text[e])):
            return True
        at = text.find(w, at + 1)
    return False

def assign_top(rest):
    depth = 0
    for k, c in enumerate(rest):
        if c in "([{⦃⟨":
            depth += 1
        elif c in ")]}⦄⟩":
            depth = max(0, depth - 1)
        elif c == ":" and depth == 0 and rest.startswith(":=", k):
            return True
    return False

r = ShardReader(SHARD, check_geometry=False)
n = len(r)
z = np.load(Path(SHARD) / "atlas.npz")
role = z["role"].astype(np.int64)
ords = r.decl_ords()
ord2row = {int(o): i for i, o in enumerate(ords.tolist())}
deps_by_key = load_deps_by_module(DEPS)
log("deps", len(deps_by_key))

row_deps = [None] * n
T = {rn: collections.Counter() for rn in ROLE.values()}
tex = collections.defaultdict(list)
ordinal = 0
with open(RECORDS, "r", encoding="utf-8") as fh:
    for line in fh:
        for d in (json.loads(line).get("decls") or ()):
            i = ord2row.get(ordinal)
            ordinal += 1
            if i is None:
                continue
            nm = d["full_name"]
            row_deps[i] = deps_by_key.get((str(d.get("module") or ""), nm), ())
            rn = ROLE[int(role[i])]
            st = d.get("stmt_source") or ""
            stripped = strip_attributes(st)
            tt = target_text(d)
            c = T[rn]
            c["rows"] += 1
            if LEAK.search(st):
                c["leak_rule"] += 1
            if (KW.match(tt[len(nm) + 1:]) if tt.startswith(nm + " ") else KW.match(tt)):
                c["kw_rule"] += 1
            if stripped.lstrip().startswith(("--", "/-")):
                c["comment_lead"] += 1
                if len(tex["target_comment_lead"]) < 6:
                    tex["target_comment_lead"].append((nm, tt[:240]))
del deps_by_key
log("pass 1", ordinal)

cites = collections.Counter()
for ds in row_deps:
    cites.update(ds)
need = set(cites)
flags = {}
seen = set()

def slot_flags(nm, rest, stmt):
    f = set()
    body = rest.lstrip()
    if KW.match(body):
        f.add("kw_rule")
    if stmt is not None:
        if LEAK.search(stmt):
            f.add("leak_rule")
        if strip_attributes(stmt).lstrip().startswith(("--", "/-")):
            f.add("comment_lead")
    if has_word(rest, short(nm)):
        f.add("own_name")
    if assign_top(rest):
        f.add("assign_top")
        if ":= by" in rest or ":=by" in rest:
            f.add("assign_by")
    if re.search(r"(?:^|\s)where(?:\s|$)", rest):
        f.add("where")
    return frozenset(f)

with open(RECORDS, "r", encoding="utf-8") as fh:
    for line in fh:
        for d in (json.loads(line).get("decls") or ()):
            nm = d.get("full_name")
            if nm in need and nm not in seen and d.get("pp_type"):
                seen.add(nm)
                src = d.get("stmt_source") or ""
                rest = premise_rest(nm, d["pp_type"], style=SOURCE, stmt_source=src)
                flags[nm] = (slot_flags(nm, rest, src), rest[:200])
bank = load_bank(BANK)
for nm in need - seen:
    rest = premise_rest(nm, bank[nm].hyp_type, style=HYP)
    flags[nm] = (slot_flags(nm, rest, None), rest[:200])
log("flags", len(flags))

S = collections.Counter()
Socc = collections.Counter()
ex = collections.defaultdict(list)
for nm, (f, rest) in flags.items():
    S["distinct"] += 1
    Socc["writes"] += cites[nm]
    for k in f:
        S[k] += 1
        Socc[k] += cites[nm]
        if len(ex[k]) < 8:
            ex[k].append((nm, cites[nm], rest))
top = {k: sorted(((nm, cites[nm]) for nm, (f, _r) in flags.items() if k in f), key=lambda x: -x[1])[:15]
       for k in ("kw_rule", "comment_lead", "own_name", "leak_rule", "assign_by")}
rows_aff = {rn: collections.Counter() for rn in ROLE.values()}
for i, ds in enumerate(row_deps):
    rn = ROLE[int(role[i])]
    got = set()
    for x in ds:
        got |= flags[x][0]
    rows_aff[rn]["rows"] += 1
    for k in got:
        rows_aff[rn][k] += 1
out = {"targets": {k: dict(v) for k, v in T.items()}, "target_examples": dict(tex),
       "slots_distinct": dict(S), "slots_writes": dict(Socc),
       "rows_with_a_flagged_slot": {k: dict(v) for k, v in rows_aff.items()},
       "slot_examples": dict(ex), "top_cited": top,
       "rules": {"leak": LEAK.pattern, "kw": KW.pattern}, "elapsed_s": round(time.time() - T0, 1)}
(Path(OUT) / "t5_render_fidelity.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(json.dumps({k: out[k] for k in ("targets", "slots_distinct", "slots_writes", "rows_with_a_flagged_slot",
                                      "top_cited")}, indent=1, ensure_ascii=False))
